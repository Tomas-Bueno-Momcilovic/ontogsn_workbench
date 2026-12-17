#!/usr/bin/env python3
"""Everything `build` takes, assembled in one place.

`tools/ac_build.py` writes the case to `assurance/built/`; `tools/ac_connect.py` reads
the same inputs to report what the connections derived. One copy of the
assembly keeps the two describing the same case.

`gather` returns the inputs in `build`'s own argument order, so a caller writes
`build(*gathered)` and still reaches `gathered.declared` for what it needs after.
"""

from __future__ import annotations

import os
from typing import Any, NamedTuple

from builder import layout as paths

from ac import config
from builder import source


class BuildInputs(NamedTuple):
    """The argument of `ac.model.build`."""

    declared: Any


def gather(root=None) -> BuildInputs:
    """Read every build input of the hub root `root`. Raises what the
    readers raise.

    `ac.source.SourceError` and `ac.instantiate.InstantiationError`
    propagate on purpose. The case file and the instantiation rows are
    argument the user wrote or
    approved, so a case published without one of them would look complete
    while being quietly less than it was. `ac_build` turns that into a refusal
    that leaves the previous case standing.

    The templates are instantiated here: every spec under `instantiation/`
    is expanded against the
    declared case and the result is read as one more case file. The instances
    therefore reach the TTL, the viewer and the worklist the same way the
    author's own elements do.
    """
    # Imported here, not at module scope: tools/ is not a package, so these
    # resolve only once something has put <root>/tools on sys.path.
    from builder import audit
    from builder import connect
    from builder import instantiate

    hub_root = os.path.abspath(root or config.ROOT)
    argument_dir = paths.at(paths.ARGUMENT, hub_root)
    instantiation_dir = paths.at(paths.INSTANTIATION, hub_root)
    connections_dir = paths.at(paths.CONNECTIONS, hub_root)
    cases = source.scan(argument_dir)
    declared = source.read_case(cases)
    notes = list(declared.notes)
    instantiated = instantiate.gather(instantiation_dir, declared)
    if instantiated:
        cases += [(i.path, i.graph) for i in instantiated]
        declared = source.read_case(cases)
    # The connections join the case -- instances included -- with the
    # knowledge graph, so they are derived from the case as read so far and
    # then read in as one more case file each.
    connected = connect.gather(connections_dir, declared)
    if connected:
        # What a connection takes back (an existing solution that now refers
        # to the parts of an artefact, not to the artefact) leaves the graph
        # that said it. The graph is copied: the instantiation's own slice
        # still says what the template made.
        retract = {t for c in connected for t in c.retract}
        if retract:
            import rdflib
            kept = []
            for path, g in cases:
                if any(t in g for t in retract):
                    g2 = rdflib.Graph()
                    for prefix, ns in g.namespaces():
                        g2.bind(prefix, ns, override=True)
                    for t in g:
                        if t not in retract:
                            g2.add(t)
                    g = g2
                kept.append((path, g))
            cases = kept
        cases += [(c.path, c.graph) for c in connected]
        declared = source.read_case(cases)
    # The latest audit's reviews of the manual mechanisms: what a tester
    # found in order (checked with) and what not (an issue), as one more
    # case file.
    audited = audit.gather(hub_root, declared)
    if audited is not None:
        cases.append((audited.path, audited.graph))
        declared = source.read_case(cases)
    declared.notes = notes + [n for n in declared.notes if n not in notes]
    declared.instantiated = list(instantiated)
    declared.instantiations = [i.instantiation.report() for i in instantiated]
    declared.connected = list(connected)
    declared.connections = [c.report for c in connected]
    declared.audit = audited.report if audited is not None else None
    return BuildInputs(declared=declared)
