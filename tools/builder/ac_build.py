#!/usr/bin/env python3
"""
ac_build.py: build the assurance case of a root, from the OntoGSN case
under argument/, and emit

    case/assurance-case.ttl         the built case as an OntoGSN ABox
    case/assurance-case.js          window.AC_CASE for the Assurance case page
    case/attention.json             what is waiting on a person
    case/links.json                 what the Links page draws

    python tools/builder/ac_build.py --root data/examples/rsc
    python tools/builder/ac_build.py --root data/examples/rsc --check   # + SHACL-validate against the OntoGSN shapes

This repository holds no case at its own root, so the build needs `--root`.
The pages that draw the outputs moved to the OntoGSN Workbench.

The case is every `*.ttl` under `argument/`, read as one OntoGSN ABox:
goals, strategies, solutions, context, challenges, modules, arguments,
artefacts, instantiation data references, and the reified relationships that
carry a multiplicity. The instantiations, the connections and the latest
audit add to it.

Status is read from the file (`gsn:true`) and rolled up: a parent is as weak
as its weakest developed child, and a live challenge puts what it challenges
in doubt. A challenge that is itself `gsn:uninstantiated`: a template's
"0..N issues": casts no doubt until it is instantiated.
"""

import argparse
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import hub_clone  # noqa: E402,F401  (the clone of the Hub, on the module path)

from ac import config                              # noqa: E402
from builder import inputs                              # noqa: E402
from builder.shapes import shacl_check             # noqa: E402
from builder.connect import ConnectError                # noqa: E402
from builder.connect import serialize as serialize_connection   # noqa: E402
from builder.instantiate import InstantiationError, serialize   # noqa: E402
from builder.links import view_spec, write_links        # noqa: E402
from builder.model import build                         # noqa: E402
from builder import pattern as audit_pattern            # noqa: E402
from builder.source import SourceError                  # noqa: E402
from builder.writers import write_atomic, write_attention, write_js, write_ttl  # noqa: E402


def main():
    ap = argparse.ArgumentParser(description='build the assurance case from assurance/')
    ap.add_argument('--root', default=None,
                    help='build the case of another root with the hub\'s layout (for '
                         'the example: data/examples/rsc)')
    ap.add_argument('--js-global', default=None,
                    help='the variable the built JS sets (default AC_CASE, and '
                         'AC_EXAMPLE for the example root, so the page can load both)')
    ap.add_argument('--check', action='store_true',
                    help='also SHACL-validate the result against the OntoGSN shapes')
    args = ap.parse_args()
    from builder import layout as hub_paths
    hub_root = os.path.abspath(args.root or config.ROOT)
    if not args.root and not os.path.isdir(hub_paths.at(hub_paths.ARGUMENT, hub_root)):
        # This repository holds no case at its own root.
        print('no case at the root of this repository: name the root of a case, for example\n'
              '    python tools/builder/ac_build.py --root %s' % hub_paths.EXAMPLE, file=sys.stderr)
        raise SystemExit(2)
    if not args.js_global:
        # The example root is built by its own commands too (the fetch tools
        # rebuild after a fetch), so its variable follows from where it lands.
        example = os.path.normcase(os.path.abspath(hub_paths.at(hub_paths.EXAMPLE, hub_clone.WORKBENCH)))
        args.js_global = 'AC_EXAMPLE' if os.path.normcase(hub_root) == example else 'AC_CASE'

    paths = config.output_paths(hub_paths.at(hub_paths.BUILT, hub_root))

    # A broken case file, instantiation or connection stops the
    # build. The case is argument the user wrote or approved, and a case
    # quietly published without a piece of it would look complete.
    try:
        gathered = inputs.gather(hub_root)
        c = build(gathered.declared)
        # The Template view draws the audit pattern, not the case's templates.
        pattern = audit_pattern.read(hub_root)
    except (SourceError, InstantiationError, ConnectError, ValueError) as exc:
        print('case refused: %s' % exc, file=sys.stderr)
        print('nothing was written; the previous case still stands.', file=sys.stderr)
        raise SystemExit(2)

    declared = gathered.declared
    for note in declared.notes:
        print('note: %s' % note)

    os.makedirs(paths['case_dir'], exist_ok=True)
    sources = [os.path.relpath(p, config.ROOT).replace('\\', '/')
               if os.path.commonpath([os.path.abspath(p), config.ROOT]) == config.ROOT
               else os.path.basename(p)
               for p in declared.paths]
    write_ttl(c, declared, paths['ttl'])
    payload = write_js(c, declared, paths['js'], pattern, global_name=args.js_global)
    attention = write_attention(c, payload, paths['attention'])
    # What the Links tab draws: each control claim's branch and the
    # knowledge-graph items, mechanisms and issues bound to it.
    links_path = os.path.join(paths['case_dir'], 'links.json')
    view = view_spec(hub_root)
    # `"siblings": false` in the view: a claim has no sibling claims.
    siblings = view.get('siblings')
    siblings = False if siblings is False else (str(siblings or '') or None)
    links = write_links(c, declared, links_path, str(view.get('default') or '') or None,
                        siblings)
    # One Turtle slice per instantiated template, for reading on its own; a
    # slice whose spec is gone goes with it.
    slices = {}
    for inst in declared.instantiated:
        name = inst.instantiation.spec.name
        slices[name] = os.path.join(paths['case_dir'], 'instantiation-%s.ttl' % name)
        write_atomic(slices[name], serialize(inst.instantiation, inst.graph))
    for stale in os.listdir(paths['case_dir']):
        if stale.startswith('instantiation-') and stale.endswith('.ttl') \
                and stale[len('instantiation-'):-4] not in slices:
            os.remove(os.path.join(paths['case_dir'], stale))
    # And one per connection, the same way.
    cslices = {}
    for conn in declared.connected:
        name = conn.report['name']
        cslices[name] = os.path.join(paths['case_dir'], 'connection-%s.ttl' % name)
        write_atomic(cslices[name], serialize_connection(conn))
    for stale in os.listdir(paths['case_dir']):
        if stale.startswith('connection-') and stale.endswith('.ttl') \
                and stale[len('connection-'):-4] not in cslices:
            os.remove(os.path.join(paths['case_dir'], stale))

    goals = sum(1 for n in c.nodes.values() if n['kind'] == 'goal')
    defeaters = sum(1 for n in c.nodes.values() if n['kind'] == 'defeater')
    uninst = sum(1 for n in c.nodes.values() if n.get('uninstantiated'))
    print('assurance case: %d elements (%d goals, %d defeaters) from %s'
          % (len(c.nodes), goals, defeaters, ', '.join(sources)))
    if uninst:
        print('  uninstantiated: %d element(s) are template placeholders' % uninst)
    for rep in declared.instantiations:
        print('  instantiation %s: %d row(s) from %s -> %d element(s), %d data '
              'reference(s), %d artefact(s) under %s'
              % (rep['name'], rep['rows'], rep['rows_file'], rep['elements'],
                 rep['idrs'], rep['artefacts'], rep['anchor']))
        for note in rep['notes']:
            print('    note: %s' % note)
        print('  -> ' + os.path.relpath(slices[rep['name']], config.ROOT))
    for rep in declared.connections:
        if rep['kind'] == 'rule':
            print('  connection %s (rule): %d fact(s) -> %d triple(s): %d owner link(s), '
                  '%d issue(s), %d challenge triple(s)'
                  % (rep['name'], rep['facts'], rep['derived'], rep['owners'],
                     rep['issues'], rep['challenges']))
        elif rep['kind'] == 'summary':
            print('  connection %s (summary): %s; %d artefact(s) for %d context(s)'
                  % (rep['name'],
                     ', '.join('%s %d row(s)' % (sid, s['rows']) for sid, s in rep['summaries'].items())
                     if rep['ran'] else 'not run yet',
                     rep['artefacts'], rep['contexts']))
        else:
            mechs = ', '.join('%s %d row(s)%s' % (
                mid, m['rows'], (' (%d true, %d false)' % (m['true'], m['false']))
                if 'true' in m else '') for mid, m in rep['mechanisms'].items() if m['rows'])
            print('  connection %s (evidence): %s; %d issue(s) raised, %d report(s)%s'
                  % (rep['name'], mechs or 'not run yet', rep['issues'], rep.get('reports', 0),
                     (' (%d failing)' % rep['failing']) if rep.get('failing') else ''))
        for note in rep['notes']:
            print('    note: %s' % note)
        print('  -> ' + os.path.relpath(cslices[rep['name']], config.ROOT))
    if pattern:
        print('  pattern %s: %d element(s) from %s, drawn by the Template view'
              % (pattern['meta']['pattern']['id'], len(pattern['nodes']),
                 pattern['meta']['pattern']['source']))
        for note in pattern['meta']['notes']:
            print('    note: %s' % note)
    print('  totals: %s' % (', '.join('%d %s' % (v, k) for k, v in
                                       sorted(payload['meta']['totals'].items())) or 'none'))
    print('  -> ' + os.path.relpath(paths['ttl'], config.ROOT))
    print('  -> ' + os.path.relpath(paths['js'], config.ROOT))
    print('  -> %s (%s)' % (os.path.relpath(paths['attention'], config.ROOT),
                            ', '.join('%d %s' % (v, k) for k, v in
                                      sorted(attention['counts'].items())) or 'clear'))
    print('  -> %s (%d claim(s) for the Links tab, opening on %s)'
          % (os.path.relpath(links_path, config.ROOT), len(links['goals']),
             links['default'] or 'nothing'))

    if args.check:
        raise SystemExit(1 if shacl_check(paths['ttl']) else 0)


if __name__ == '__main__':
    main()
