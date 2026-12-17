"""The SHACL check of a built case against the shapes of OntoGSN.

`ac_build.py --check` calls it. The shapes come from the clone of the Hub
(`ontogsn_shapes` of `ac/checks.py`): the vendored shapes of OntoGSN-Main
and of the OntoGSN Augmentation, with the copies that the Hub improved.
"""

import os

from ac.checks import ontogsn_shapes
from ac.config import ONTOGSN


def shacl_check(ttl_path):
    """Validate the generated ABox against the OntoGSN SHACL shapes, if available.

    Two warning classes are expected and are shape limitations rather than defects:
    `UnparentedGoalIsTopShape` fires on every goal reached through a strategy, and
    the context warning fires on the cluster goals, which inherit their context
    from the decomposition above them.
    """
    try:
        import rdflib
        from pyshacl import validate
    except ImportError:
        print('--check needs rdflib + pyshacl (pip install rdflib pyshacl) - skipped')
        return 0
    onto = os.path.join(ONTOGSN, 'ontology', 'ontogsn-main.ttl')
    shapes_glob = os.path.join(ONTOGSN, 'ontology', 'shapes', 'ontogsn-main-shapes.ttl')
    if not os.path.exists(onto) or not os.path.exists(shapes_glob):
        print('--check needs the OntoGSN repo at %s - skipped' % ONTOGSN)
        return 0
    data = rdflib.Graph()
    data.parse(ttl_path)
    data.parse(onto)
    shapes = ontogsn_shapes(rdflib)
    # The OntoGSN Augmentation, when vendored: its vocabulary joins the data
    # graph and its shapes the shape graph, so owners, issues and evidence
    # mechanisms are checked too.
    aug_onto = os.path.join(ONTOGSN, 'augmentation', 'ontogsn-augmentation.ttl')
    aug_shapes = os.path.join(ONTOGSN, 'augmentation', 'shapes', 'ontogsn-augmentation-shapes.ttl')
    if os.path.exists(aug_onto) and os.path.exists(aug_shapes):
        data.parse(aug_onto)
    _conforms, results, _text = validate(data, shacl_graph=shapes, advanced=True)
    sh = rdflib.Namespace('http://www.w3.org/ns/shacl#')
    tally = {}
    violations = []
    for r in results.subjects(rdflib.RDF.type, sh.ValidationResult):
        sev = str(results.value(r, sh.resultSeverity)).split('#')[-1]
        tally[sev] = tally.get(sev, 0) + 1
        if sev == 'Violation':
            violations.append('%s %s: %s' % (
                str(results.value(r, sh.focusNode) or '?').split('#')[-1],
                str(results.value(r, sh.resultPath) or '').split('#')[-1],
                results.value(r, sh.resultMessage) or
                str(results.value(r, sh.sourceShape) or '').split('#')[-1]))
    print('SHACL: ' + (', '.join('%d %s' % (v, k) for k, v in sorted(tally.items()))
                       or 'clean'))
    # A violation is a defect in the case and is named; the warnings are the
    # shapes' own expectations about a case this one does not share, and are
    # counted only.
    for line in sorted(violations):
        print('  violation: ' + line)
    return len(violations)
