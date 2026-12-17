#!/usr/bin/env python3
"""
impacts.py: the change impact analysis of the public example.

    python tools/builder/impacts.py            record the six scenarios over the recording
    python tools/builder/impacts.py --check    the same, and compare with the recorded files: it writes nothing
    python tools/builder/impacts.py --run RUN  take another run of the example

The analysis is that of the Assurance Case Hub: `tools/eval_cia.py` of the
clone, with its spec `process/impact/cia/cia.json`. The spec of the example,
`process/impact/example.json` under the root of the example, names the files
with the data of the domain, one target per change, and the folder of the
files.

The tool runs each scenario once over the recorded run of the example: its
graph at the end of the play, with the audit cycle closed. A scenario runs
under `sparql`, with the target of the example for its change. The tool
writes one JSON file per scenario: the question, the change, the rules that
derived, the impact (its elements, and the triples that the analysis added
and removed) and the rows of the question and of the next cycle.

Each element of an impact is an element of the recorded run, an item of the
domain data, or a node that the attachment, the baseline, the change or the
analysis made. The file names which (`from`). A link of the graph after the
analysis must tie a node that a step made to an element of the run or to an
item of the domain data, directly or through other such nodes, so that a
view can place it. The tool fails on an element that is none of these. Two
calls write the same files.
"""

from __future__ import annotations

import argparse
import csv
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import hub_clone  # noqa: E402  (the clone of the Hub, on the module path)

import rdflib  # noqa: E402

import eval_cia as C  # noqa: E402  (tools/eval_cia.py of the clone)
from ac import runner, stores  # noqa: E402

#: The root of the example.
CASE = os.path.join(hub_clone.WORKBENCH, 'data', 'examples', 'rsc')
#: The spec of the example: the data of the domain, the targets and the folder.
SPEC = os.path.join(CASE, 'process', 'impact', 'example.json')
#: The steps that can hold an element of an impact, in their order: the
#: recorded run, the domain data, and the nodes that a step of the call made.
ORIGINS = ('run', 'domain', 'attachment', 'baseline', 'change', 'analysis')
SCHEMA_IDENTIFIER = 'http://schema.org/identifier'
RDFS_LABEL = 'http://www.w3.org/2000/01/rdf-schema#label'


def log(text):
    print(text, flush=True)


def relative(path):
    return os.path.relpath(path, hub_clone.WORKBENCH).replace(os.sep, '/')


def questions():
    """{the id of a query: its text}, from the registry of the clone."""
    with open(os.path.join(hub_clone.HUB, 'registry.csv'), encoding='utf-8', newline='') as fh:
        return {row['id']: row['text'] for row in csv.DictReader(fh)}


def names(triples):
    """{a subject: its name}: its schema:identifier, else its rdfs:label. Of
    two names, the first in the order of the alphabet."""
    found = {}
    for s, p, o in triples:
        if str(p) in (SCHEMA_IDENTIFIER, RDFS_LABEL) and isinstance(o, rdflib.Literal):
            found.setdefault(s, {}).setdefault(str(p), []).append(str(o))
    return {s: min(by.get(SCHEMA_IDENTIFIER) or by[RDFS_LABEL]) for s, by in found.items()}


def lines(triples):
    return sorted('%s %s %s .' % tuple(C.term(t) for t in triple) for triple in triples)


def links(triples):
    """{a node: the nodes that a triple links it with, in both directions},
    without the links of rdf:type to a class."""
    out = {}
    for s, p, o in triples:
        if isinstance(o, rdflib.URIRef) and str(p) != stores.RDF_TYPE:
            out.setdefault(s, set()).add(o)
            out.setdefault(o, set()).add(s)
    return out


def anchored(node, linked, made, anchors):
    """Whether the links tie a node to an anchor, directly or through nodes
    of `made`."""
    seen, todo = {node}, [node]
    while todo:
        for other in linked.get(todo.pop(), ()):
            if other in anchors:
                return True
            if other in made and other not in seen:
                seen.add(other)
                todo.append(other)
    return False


def record(scenario, trace, design, held, texts):
    """(the content of the file of a scenario, the faults): the question,
    the change, the rules that derived, the impact with the origin of each
    element, and the rows of the question and of the next cycle. A node that
    a step made must have a link to an element of the run or to an item of
    the domain data, directly or through other nodes that a step made."""
    faults = []
    steps = dict(held, **{step: {t[0] for t in trace[step]} for step in ORIGINS[2:]})
    anchors = held['run'] | held['domain']
    new, old = trace['analysis'] - trace['change'], trace['change'] - trace['analysis']
    graph = trace['analysis'] | trace['change']
    kinds, named, linked = C.kinds_of(graph), names(graph), links(graph)
    made = {t[0] for t in graph} - anchors
    elements = []
    for subject in sorted({t[0] for t in new | old}, key=C.term):
        origin = next((step for step in ORIGINS if subject in steps[step]), None)
        if origin is None or origin not in ORIGINS[:2] and not anchored(subject, linked, made, anchors):
            faults.append('%s: the element %s of the impact is not an element of the recorded run or an item of '
                          'the domain data, and no link ties it to one' % (scenario['id'], C.term(subject)))
        elements.append({'element': C.term(subject), 'kind': kinds.get(subject, 'other'), 'from': origin,
                         'name': named.get(subject, '')})
    change = design['changes'][scenario['change']]
    _text, values = C.change_writes(scenario, trace['chosen'], design)[0]
    read_id = os.path.splitext(scenario['question'])[0]
    doc = {
        'scenario': scenario['id'],
        'category': scenario['category'],
        'question': {'read': read_id, 'text': texts.get(read_id, ''), 'columns': trace['columns'],
                     'before': [[C.term(t) for t in row] for row in trace['before']],
                     'after': [[C.term(t) for t in row] for row in trace['after']]},
        'change': {'name': scenario['change'], 'about': change['about'],
                   'write': os.path.splitext(change['query'])[0], 'target': C.term(values.pop('target')),
                   'values': {name: C.term(value) for name, value in values.items()},
                   'added': lines(trace['change'] - trace['baseline']),
                   'removed': lines(trace['baseline'] - trace['change'])},
        'rules': {'groups': list(scenario['interfaces']),
                  'derived': {rid: {'added': s['added'], 'removed': s['removed']}
                              for rid, s in trace['rules'].items() if s.get('added') or s.get('removed')}},
        'impact': {'elements': elements, 'added': lines(new), 'removed': lines(old)},
        'next_cycle': [{'item': C.term(item), 'kind': C.short(kind), 'reason': str(reason)}
                       for item, kind, reason in sorted(
                           trace['next_cycle'], key=lambda row: (C.short(row[1]), str(row[2]), C.term(row[0])))],
    }
    if trace['before']:
        faults.append('%s: the question %s gave %d rows before the change' % (scenario['id'], read_id,
                                                                             len(trace['before'])))
    if not trace['after']:
        faults.append('%s: the question %s gave no row after the analysis' % (scenario['id'], read_id))
    return doc, faults


def impacts(run_name=None, check_only=False):
    """Record the example: each scenario once over a recorded run of the
    example under the first version, with the targets of the example, and
    one JSON file per scenario. With `check_only`, it writes nothing and
    compares the files with what a call writes. A fault writes no file.
    Returns 0, 1 on a fault or a file that differs, and 2 when the call
    cannot start."""
    design = C.spec()
    with open(SPEC, encoding='utf-8') as fh:
        info = json.load(fh)
    if not info.get('world') or not info.get('folder') or not info.get('targets') or not info.get('data'):
        log('%s names no world, folder, data or targets' % relative(SPEC))
        return 2
    lacking = [s['id'] for s in design['scenarios'] if not s.get('question')]
    if lacking:
        log('a scenario of the spec of the clone names no question: %s' % ', '.join(lacking))
        return 2
    if not run_name:
        with open(os.path.join(CASE, 'process', 'play.json'), encoding='utf-8') as fh:
            run_name = json.load(fh)['run']
    folder = os.path.join(CASE, *info['folder'].split('/'))
    source = relative(runner.run_dir(CASE, run_name))
    try:
        run = runner.Run.load(CASE, run_name)
    except runner.RunError as exc:
        log('no recorded run of the example: %s' % exc)
        return 2
    try:
        recorded = set(run.case.triples()) | set(run.facts.triples())
    finally:
        run.release()
    closed, removed, rows = C.close_cycle(recorded, design)
    log('the recorded run %s: %d triples, %d triples of doubt settled at the close of its cycle'
        % (source, len(recorded), removed))
    faults = [C.open_rows(info['world'], rows)] if rows else []
    # The domain data of the example: the cell takes it in place of a file of `inputs`.
    domain = rdflib.Graph()
    for name in info['data']:
        domain.parse(os.path.join(CASE, *name.split('/')))
    C.set_domain(info['world'], domain)
    entry = {'world': info['world']}
    held = {'run': {t[0] for t in recorded}, 'domain': {t[0] for t in domain}}
    texts = questions()
    files = {}
    for scenario in design['scenarios']:
        trace = {}
        cell, _added, _gone = C.cell(entry, closed, scenario, C.VERSIONS[0], None, design, counts=True,
                                     question=True, trace=trace, fixed=info['targets'])
        if cell['status'] != 'ok':
            faults.append('%s: the cell did not end: %s' % (scenario['id'], cell['error'][:300]))
            continue
        doc, found = record(scenario, trace, design, held, texts)
        faults += found
        files[scenario['id'] + '.json'] = json.dumps(doc, indent=1, sort_keys=True, ensure_ascii=False) + '\n'
        origins = {}
        for element in doc['impact']['elements']:
            origins[element['from']] = origins.get(element['from'], 0) + 1
        log('%-16s %s: impact +%d -%d triples on %d elements (%s), %s %d rows, next cycle %d items' % (
            scenario['id'], ', '.join(cell['chosen']), len(doc['impact']['added']), len(doc['impact']['removed']),
            len(doc['impact']['elements']), ', '.join('%d %s' % (origins[o], o) for o in ORIGINS if o in origins),
            doc['question']['read'], len(doc['question']['after']), cell['next_cycle']['items']))
    if faults:
        for fault in faults:
            log('FAULT: ' + fault)
        log('no file written' if not check_only else 'nothing compared')
        return 1
    if check_only:
        differ = []
        for name, text in sorted(files.items()):
            path = os.path.join(folder, name)
            if not os.path.isfile(path):
                differ.append(name + ' (missing)')
                continue
            with open(path, encoding='utf-8', newline='') as fh:
                if fh.read().replace('\r\n', '\n') != text:
                    differ.append(name)
        log('the files of %s: %s' % (relative(folder), 'current' if not differ else
                                     'these differ from a new call: ' + ', '.join(differ)))
        return 1 if differ else 0
    os.makedirs(folder, exist_ok=True)
    for name, text in sorted(files.items()):
        with open(os.path.join(folder, name), 'w', encoding='utf-8', newline='\n') as fh:
            fh.write(text)
    log('wrote %d files into %s' % (len(files), relative(folder)))
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description='the change impact analysis of the public example: one file per '
                                             'scenario, over the recorded run')
    ap.add_argument('--run', help='the name of the run (default: the run of process/play.json of the example)')
    ap.add_argument('--check', action='store_true',
                    help='compare the recorded files with what a call writes, and write nothing')
    args = ap.parse_args(argv)
    try:
        return impacts(args.run, args.check)
    except (stores.StoreError, C.R.RuleError) as exc:
        log('refused: %s' % exc)
        return 2


if __name__ == '__main__':
    sys.exit(main())
