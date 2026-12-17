#!/usr/bin/env python3
"""The audit pattern, for the Template view of the Assurance case page.

The pattern is `process/audit-pattern.ttl`: the "Audit Pattern" sheet of the
user's drawing. The audits of a case (RSC in the example) are versions of it
with other audit names, so the Template view draws the pattern alone and not
the templates of the case file.

The pattern is not part of the case. Its elements carry no status and do
not reach the built TTL, the worklist or the roll-up. They are read and wired by the same reader and model as the case,
so the page draws them with the code it draws the case with, and the builder
writes the result beside the case in `window.AC_CASE.pattern`.
"""

from __future__ import annotations

import os

from builder import layout as paths

from builder import source
from builder.model import build
from builder.writers import strip


def read(hub_root=None):
    """The pattern as the page draws it: `root`, `nodes` and `meta`. None when
    the hub has no pattern file (a selftest fixture). A pattern that cannot be
    read or wired raises `SourceError` or `ValueError`, like the case does."""
    path = paths.at(paths.PATTERN, hub_root)
    if not os.path.isfile(path):
        return None
    rdflib = source._rdflib()
    g = rdflib.Graph()
    try:
        g.parse(path, format='turtle')
    except Exception as exc:                 # rdflib raises a zoo of these
        raise source.SourceError('%s: not readable as Turtle (%s)' % (paths.PATTERN, exc))
    declared = source.read_case([(path, g)])
    templates = [a for a in declared.arguments.values() if a.get('template')]
    if len(templates) != 1:
        raise source.SourceError('%s: wants one gsn:Template argument, found %d'
                                 % (paths.PATTERN, len(templates)))
    c = build(declared)
    # A pattern is not argued: it has no status, so the page names none.
    for n in c.nodes.values():
        n['status'] = ''
    arg = templates[0]
    return {
        'meta': {
            'pattern': {
                'id': arg['id'], 'label': arg['label'], 'statement': arg['statement'],
                'desc': arg['desc'], 'intent': arg['intent'],
                'applicability': arg['applicability'], 'source': paths.PATTERN,
            },
            'notes': list(declared.notes),
        },
        'root': c.root,
        'nodes': {nid: strip(n) for nid, n in c.nodes.items()},
    }
