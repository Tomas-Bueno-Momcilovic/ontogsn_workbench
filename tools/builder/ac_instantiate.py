#!/usr/bin/env python3
"""
ac_instantiate.py -- the template instantiation, on its own.

The build (tools/ac_build.py) already instantiates every template under
instantiation/ from the rows beside it. This tool does the two things the
build does not:

    python tools/ac_instantiate.py                 report: what each spec expands
                                                   to, and the notes, without
                                                   writing anything
    python tools/ac_instantiate.py --fetch         refresh the rows from the
                                                   knowledge graph (the spec's
                                                   endpoint), then rebuild
    python tools/ac_instantiate.py --fetch --endpoint URL
    python tools/ac_instantiate.py rsc --fetch     one spec only

`--root PATH` redirects every path (selftest support); `--no-build` fetches
and stops. The same verbs are `python hub.py instantiate ...`.
"""

from __future__ import annotations

import argparse
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import hub_clone  # noqa: E402,F401  (the clone of the Hub, on the module path)

from builder import instantiate                         # noqa: E402
from builder import source                              # noqa: E402
from app import paths                              # noqa: E402


def _dirs(root):
    root = os.path.abspath(root)
    return root, paths.at(paths.ARGUMENT, root), paths.at(paths.INSTANTIATION, root)


def _specs(root, names=None):
    _r, _a, inst_dir = _dirs(root)
    specs = instantiate.load_specs(inst_dir)
    if names:
        known = {s.name for s in specs}
        missing = [n for n in names if n not in known]
        if missing:
            raise instantiate.InstantiationError(
                'no spec named %s under %s (there: %s)'
                % (', '.join(missing), os.path.relpath(inst_dir, root),
                   ', '.join(sorted(known)) or 'none'))
        specs = [s for s in specs if s.name in names]
    return specs


def report(root, names=None):
    """Expand every spec against the declared case and return the reports.
    Writes nothing."""
    _r, argument_dir, _i = _dirs(root)
    specs = _specs(root, names)
    if not specs:
        return []
    declared = source.read_case(source.scan(argument_dir))
    out = []
    for spec in specs:
        rows = instantiate.load_rows(spec)
        inst = instantiate.expand(declared, spec, rows)
        instantiate.to_graph(inst)                   # the IRI checks live there
        out.append(inst.report())
    return out


def fetch(root, names=None, endpoint=None, build=True, timeout=60, what='all'):
    """Refresh the rows of the named specs (all with an endpoint, by default)
    from the knowledge graph, and the results of the template's references
    to its data, then rebuild the case. `what` is 'all', 'rows' or
    'references'. Returns {'fetched': {name: rows},
    'references': {name: {artefact id: rows}},
    'build': (code, stdout, stderr) or None}."""
    root, _a, _i = _dirs(root)
    specs = _specs(root, names)
    if not names and not endpoint:
        specs = [s for s in specs if s.endpoint]
        if not specs:
            raise instantiate.InstantiationError(
                'no spec carries an "endpoint" -- name one and give --endpoint URL')
    fetched, references = {}, {}
    for spec in specs:
        if what in ('all', 'rows'):
            text = instantiate.fetch_rows(spec, endpoint=endpoint, timeout=timeout)
            fetched[spec.name] = instantiate.write_rows(spec, text)
        if what in ('all', 'references') and spec.references:
            references[spec.name] = instantiate.fetch_references(
                spec, endpoint=endpoint, timeout=timeout)
    result = {'fetched': fetched, 'references': references, 'build': None}
    if build:
        proc = subprocess.run(
            [sys.executable, os.path.join(HERE, 'ac_build.py'),
             '--root', root],
            capture_output=True, text=True, cwd=root, timeout=300)
        result['build'] = (proc.returncode, proc.stdout, proc.stderr)
    return result


def _print_report(rep):
    print('%s: %s' % (rep['name'], rep['about'] or 'template instantiation'))
    print('  anchor %s; %d row(s) from %s' % (rep['anchor'], rep['rows'], rep['rows_file']))
    print('  -> %d element(s) (%s), %d artefact(s), %d data reference(s)'
          % (rep['elements'],
             ', '.join('%d %s' % (v, k) for k, v in sorted(rep['kinds'].items())) or 'none',
             rep['artefacts'], rep['idrs']))
    for arg in rep['arguments']:
        print('  argument %s' % arg)
    for ref in rep.get('references') or []:
        print('  reference %s: the %s selection, %s%s'
              % (ref['artefact'], ref['name'], ref['query'],
                 (' -> %d row(s), fetched %s' % (ref['rows'], ref['ran'])) if ref['fetched']
                 else ' (not fetched yet)'))
    for note in rep['notes']:
        print('  note: %s' % note)


def main():
    ap = argparse.ArgumentParser(description='instantiate the templates from knowledge-graph rows')
    ap.add_argument('names', nargs='*', help='spec names (default: every spec)')
    ap.add_argument('--root', default=os.path.dirname(HERE), help=argparse.SUPPRESS)
    ap.add_argument('--fetch', action='store_true',
                    help='refresh the rows from the knowledge graph, then rebuild')
    ap.add_argument('--endpoint', help='a SPARQL endpoint URL (default: the spec\'s)')
    ap.add_argument('--kg', metavar='FILE.ttl|DIR',
                    help='fetch from a knowledge graph kept as a Turtle file, served on a '
                         'local port for the fetch (a Turtle file, or a folder of them; every spec reads it)')
    ap.add_argument('--no-build', action='store_true', help='fetch and stop')
    ap.add_argument('--references', action='store_true',
                    help='fetch only the results of the template\'s references to its '
                         'data (the "references" of the spec), not the rows')
    ap.add_argument('--timeout', type=int, default=60)
    args = ap.parse_args()
    if args.kg:
        args.endpoint = args.kg         # served for the fetch (ac.kg_endpoint.resolve)
    try:
        if not args.fetch:
            reps = report(args.root, args.names or None)
            if not reps:
                print('no instantiation specs under %s'
                      % paths.at(paths.INSTANTIATION, args.root))
                return 0
            for rep in reps:
                _print_report(rep)
            return 0
        res = fetch(args.root, args.names or None, endpoint=args.endpoint,
                    what='references' if args.references else 'all',
                    build=not args.no_build, timeout=args.timeout)
    except instantiate.InstantiationError as exc:
        print('instantiation refused: %s' % exc, file=sys.stderr)
        return 2
    except source.SourceError as exc:
        print('case refused: %s' % exc, file=sys.stderr)
        return 2
    for name, n in res['fetched'].items():
        print('%s: %d row(s) written' % (name, n))
    for name, refs in res.get('references', {}).items():
        for aid, n in refs.items():
            print('%s: %s -> %d row(s) written' % (name, aid, n))
    if res['build']:
        code, out, err = res['build']
        sys.stdout.write(out)
        sys.stderr.write(err)
        return code
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
