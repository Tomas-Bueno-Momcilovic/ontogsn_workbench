"""A run of the auditing process as the files of a case.

A run keeps its audit as one graph (run.ttl, or a snapshot of it): the
pattern, the copies the boxes made, and what the Augmentation and the rules
added. The builder draws a case from a folder of case files. `export()` writes one such folder from a run's
graph:

* the root of the case the run belongs to (its assurance/argument/ files
  that declare the root, by default every *.ttl there that a connection or a
  review does not need), with the run's audit argument under the anchor
  (`anchor`, the strategy the pattern's top goal hangs from);
* the run's graph without the pattern itself (the builder reads the pattern
  on its own, for the Template view), its assurance case folded into the
  root's, each copy marked with the pattern element it instantiates
  (hub:instantiates, from its gsn:instantiationOf);
* one data reference per (placeholder, value) a copy is bound to, in the form
  the instantiation of the builder writes (hub:placeholder, hub:dataItem):
  the value is the IRI the run's domain entry came from (dom:source, written
  by the loader). A read of the spec says which copy is bound to which value
  (`domain.draw.references`, over the case and the domain together). The
  data references that give the keys of the copies (process/README.md), and
  the records they refer to, stay out of the folder: the read uses them,
  then the drawn references take their place;
* the pattern (process/audit-pattern.ttl), copied.

`export_snapshot()` writes that folder for one snapshot, or for the run as
it is. The folder holds no connection: `python tools/builder/example.py draw
FOLDER --out FOLDER` adds the connections of the example and builds the
folder into the data of a page. The runner is a module of the clone of the
Hub (`ac/runner.py`).
"""

from __future__ import annotations

import os
import re
import shutil

from ac import runner
from builder import layout as paths

GSN = 'https://w3id.org/OntoGSN/ontology#'
HUB = 'https://w3id.org/OntoGSN/hub#'
SCHEMA = 'http://schema.org/'
GSNAUG = 'https://w3id.org/OntoGSN/augmentation#'
ELEMENTS = ('Goal', 'Strategy', 'Solution', 'Context', 'Assumption', 'Justification')


def _clean(text):
    return re.sub(r'[^A-Za-z0-9.]+', '', str(text)) or '_'


def export(run, graph, out, anchor='S0'):
    """Write the case folder for `graph` (the run's, or a snapshot's) under
    `out`. Returns the number of data references written."""
    import rdflib
    R = rdflib.RDF
    g = rdflib.Graph()
    for prefix, ns in graph.namespaces():
        g.bind(prefix, ns, override=True)
    for t in graph:
        g.add(t)

    # What the spec says of a drawing (`domain.draw`): the read of the data
    # references, and the case files of the root that the export leaves out,
    # because they name elements that a run's case does not have.
    how = run.flow.domain.get('draw') or {}
    leave = tuple(how.get('leave') or ())

    # The pattern itself goes; its elements' ids stay, for the instances to name.
    pattern_file = runner.process_file(run.root, os.path.basename(paths.PATTERN))
    pattern = rdflib.Graph().parse(pattern_file)
    ids = {s: o for s, o in pattern.subject_objects(rdflib.URIRef(SCHEMA + 'identifier'))}
    for s in set(pattern.subjects()):
        for t in list(g.triples((s, None, None))):
            g.remove(t)
    for s, o in ids.items():
        g.add((s, rdflib.URIRef(SCHEMA + 'identifier'), o))
    elements = {s for s in pattern.subjects(R.type, None)
                if any((s, R.type, rdflib.URIRef(GSN + c)) in pattern for c in ELEMENTS)}

    # The root of the case: its assurance case takes in what the run's held.
    root_dir = os.path.join(run.root, 'assurance', 'argument')
    roots = [f for f in sorted(os.listdir(root_dir)) if f.endswith('.ttl') and f not in leave]
    root = rdflib.Graph()
    for f in roots:
        root.parse(os.path.join(root_dir, f))
    case = next(root.subjects(R.type, rdflib.URIRef(GSN + 'AssuranceCase')), None)
    if case is None:
        raise runner.RunError('the root of %s declares no gsn:AssuranceCase' % run.root)
    for own in list(g.subjects(R.type, rdflib.URIRef(GSN + 'AssuranceCase'))):
        for p, o in list(g.predicate_objects(own)):
            g.remove((own, p, o))
            if p not in (R.type, rdflib.URIRef(SCHEMA + 'identifier'), rdflib.RDFS.label):
                g.add((case, p, o))
        for s, p in list(g.subject_predicates(own)):
            g.remove((s, p, own))
            g.add((s, p, case))

    # Each copy names the pattern element it instantiates: its
    # gsn:instantiationOf, which becomes the builder's hub:instantiates. The
    # instantiation argument keeps its own gsn:instantiationOf.
    # A rule of the run may have typed a challenging goal a gsn:Defeater
    # too: the builder decides that itself, and an element has one kind.
    template = rdflib.URIRef(GSN + 'instantiationOf')
    copies = [s for s in set(g.subjects(R.type, None))
              if any((s, R.type, rdflib.URIRef(GSN + c)) in g for c in ELEMENTS)]
    for s in copies:
        g.remove((s, R.type, rdflib.URIRef(GSN + 'Defeater')))
    for s in copies:
        p = g.value(s, template)
        if p in elements:
            g.add((s, rdflib.URIRef(HUB + 'instantiates'), p))
        g.remove((s, template, None))

    # The run's audit argument hangs from the anchor, in the root's module.
    anchor_node = next((s for s, o in root.subject_objects(rdflib.URIRef(SCHEMA + 'identifier'))
                        if str(o) == anchor), None)
    top = [s for s in copies if (s, rdflib.URIRef(HUB + 'instantiates'), None) in g
           and (g.value(s, rdflib.URIRef(HUB + 'instantiates')), rdflib.URIRef(GSN + 'top'), rdflib.Literal(True))
           in pattern]
    if anchor_node is not None:
        for t in top:
            g.add((anchor_node, rdflib.URIRef(GSN + 'supportedBy'), t))
    module = next((m for m in root.subjects(R.type, rdflib.URIRef(GSN + 'Module'))
                   if not list(root.objects(m, rdflib.URIRef(GSN + 'contains')))), None)
    for arg in g.subjects(rdflib.URIRef(GSN + 'instantiationOf'), None):
        if module is not None:
            g.add((module, rdflib.URIRef(GSN + 'contains'), arg))

    # The data references: one per (placeholder, value). The read gives a
    # copy, the placeholder and the value in each row, in that order.
    ns = str(case).rsplit('#', 1)[0] + '#' if '#' in str(case) else str(case).rsplit('/', 1)[0] + '/'
    refs = {}
    if how.get('references'):
        known = set(copies)
        with runner._ordered():
            for row in (g + run.domain).query(run.flow.text(how['references'])):
                copy, placeholder, item = row[0], row[1], row[2]
                if copy in known:
                    refs.setdefault((str(placeholder), item), set()).add(copy)
    # The data references that give the keys of the copies, and the
    # artefacts that nothing else refers to: the drawn references below
    # stand for them.
    keys = [r for r in g.subjects(R.type, rdflib.URIRef(GSN + 'InstantiationDataReference'))
            if re.match(r'^<\w+>$', str(g.value(r, rdflib.RDFS.label) or ''))
            and (r, rdflib.URIRef(GSNAUG + 'instantiableWith'), None) not in g
            and any(a in set(copies) for a in g.objects(r, rdflib.URIRef(GSN + 'attachedTo')))]
    given = {o for r in keys for o in g.objects(r, rdflib.URIRef(GSN + 'refersTo'))}
    for r in keys:
        g.remove((r, None, None))
        g.remove((None, None, r))
    for a in given:
        if (None, rdflib.URIRef(GSN + 'refersTo'), a) not in g:
            g.remove((a, R.type, rdflib.URIRef(GSN + 'Artefact')))
            g.remove((a, rdflib.URIRef(SCHEMA + 'identifier'), None))
    for (placeholder, item), attached in refs.items():
        local = str(item).rsplit('#', 1)[-1].rsplit('/', 1)[-1]
        node = rdflib.URIRef('%sIDR_%s_%s' % (ns, placeholder, _clean(local)))
        g.add((node, R.type, rdflib.URIRef(GSN + 'InstantiationDataReference')))
        g.add((node, rdflib.URIRef(SCHEMA + 'identifier'), rdflib.Literal('IDR.%s.%s' % (placeholder, _clean(local)))))
        g.add((node, rdflib.RDFS.label, rdflib.Literal('%s = %s' % (placeholder, local))))
        g.add((node, rdflib.URIRef(HUB + 'placeholder'), rdflib.Literal(placeholder)))
        g.add((node, rdflib.URIRef(HUB + 'dataItem'), item))
        for s in attached:
            g.add((node, rdflib.URIRef(GSN + 'attachedTo'), s))

    # The folder.
    if os.path.isdir(out):
        shutil.rmtree(out)
    arg_out = os.path.join(out, 'assurance', 'argument')
    os.makedirs(arg_out)
    for f in roots:
        shutil.copyfile(os.path.join(root_dir, f), os.path.join(arg_out, f))
    g.serialize(os.path.join(arg_out, 'run.ttl'), format='turtle')
    os.makedirs(os.path.dirname(paths.at(paths.PATTERN, out)))
    shutil.copyfile(pattern_file, paths.at(paths.PATTERN, out))
    return len(refs)


def export_snapshot(run, label=None, out=None):
    """Write the case folder of a snapshot (or of the run as it stands) into
    `out`, by default <run>/exports/<label>. Returns the folder and the
    number of data references."""
    import rdflib
    if label:
        path = os.path.join(run.dir, 'snapshots', label + '.ttl')
        if not os.path.isfile(path):
            raise runner.RunError('the run %s has no snapshot %s' % (run.name, label))
        graph = rdflib.Graph().parse(path)
    else:
        graph, label = run.graph, 'now'
    out = out or os.path.join(run.dir, 'exports', label)
    return out, export(run, graph, out)
