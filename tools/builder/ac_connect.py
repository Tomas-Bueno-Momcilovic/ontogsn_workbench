#!/usr/bin/env python3
"""
ac_connect.py -- the connections between the case and the knowledge graph.

The build (tools/ac_build.py) already applies every connection under
connections/ from the facts and results beside it. This tool does the two
things the build does not:

    python tools/ac_connect.py                 report: what each connection
                                               derived, and the notes
    python tools/ac_connect.py --fetch         refresh the facts (rules) and
                                               run the mechanisms (evidence
                                               sets) against the knowledge
                                               graph, then rebuild
    python tools/ac_connect.py --fetch --endpoint URL
    python tools/ac_connect.py four-eyes-ledgerline --fetch  one connection

`--root PATH` redirects every path (selftest support); `--no-build` fetches
and stops. The same verbs are `python hub.py connect ...`.
"""

from __future__ import annotations

import argparse
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import hub_clone  # noqa: E402,F401  (the clone of the Hub, on the module path)

from builder import connect                             # noqa: E402
from builder import inputs                              # noqa: E402
from builder import instantiate                         # noqa: E402
from builder import source                              # noqa: E402
from app import paths                              # noqa: E402


def _specs(root, names=None):
    conn_dir = paths.at(paths.CONNECTIONS, os.path.abspath(root))
    specs = connect.load_specs(conn_dir)
    if names:
        known = {s.name for s in specs}
        missing = [n for n in names if n not in known]
        if missing:
            raise connect.ConnectError(
                'no connection named %s under %s (there: %s)'
                % (', '.join(missing), os.path.relpath(conn_dir, root),
                   ', '.join(sorted(known)) or 'none'))
        specs = [s for s in specs if s.name in names]
    return specs


def report(root, names=None):
    """Apply every connection the way the build does and return the reports.
    Writes nothing."""
    root = os.path.abspath(root)
    gathered = inputs.gather(root)
    reps = list(gathered.declared.connections)
    if names:
        reps = [r for r in reps if r['name'] in names]
    return reps


def fetch(root, names=None, endpoint=None, build=True, timeout=120):
    """Refresh the facts and results of the named connections (all with an
    endpoint, by default) from the knowledge graph, then rebuild. Returns
    {'fetched': {name: count}, 'times': {name: {mechanism: ms}},
    'build': (code, stdout, stderr) or None}."""
    root = os.path.abspath(root)
    specs = _specs(root, names)
    if not names and not endpoint:
        specs = [s for s in specs if s.endpoint]
        if not specs:
            raise connect.ConnectError(
                'no connection carries an "endpoint" -- name one and give --endpoint URL')
    fetched, times = {}, {}
    for spec in specs:
        times[spec.name] = {}
        text = connect.fetch(spec, endpoint=endpoint, timeout=timeout, times=times[spec.name])
        fetched[spec.name] = connect.write_fetched(spec, text)
    result = {'fetched': fetched, 'times': times, 'build': None}
    if build:
        proc = subprocess.run(
            [sys.executable, os.path.join(HERE, 'ac_build.py'),
             '--root', root],
            capture_output=True, text=True, cwd=root, timeout=600)
        result['build'] = (proc.returncode, proc.stdout, proc.stderr)
    return result


def _print_report(rep):
    print('%s (%s): %s' % (rep['name'], rep['kind'], rep['about'] or 'connection'))
    if rep['kind'] == 'rule':
        print('  %d fact(s) from %s%s' % (rep['facts'], rep['facts_file'],
                                          '' if rep['fetched'] else ' (not fetched yet)'))
        print('  -> %d triple(s) derived: %d owner link(s), %d issue(s), %d challenge triple(s)'
              % (rep['derived'], rep['owners'], rep['issues'], rep['challenges']))
    elif rep['kind'] == 'summary':
        print('  results from %s%s' % (rep['results_file'],
                                      (', run %s' % rep['ran']) if rep['ran'] else ' (not run yet)'))
        for sid, s in rep['summaries'].items():
            print('  summary %s: %s -> %d row(s); %d artefact(s) for %d context(s)'
                  % (sid, s['label'], s['rows'], s['artefacts'], s['contexts']))
        print('  -> %d artefact(s) for %d context(s)' % (rep['artefacts'], rep['contexts']))
    else:
        print('  results from %s%s' % (rep['results_file'],
                                      (', run %s' % rep['ran']) if rep['ran'] else ' (not run yet)'))
        for mid, m in rep['mechanisms'].items():
            line = '  %s %s: %s' % (m['kind'], mid, m['label'])
            if m.get('rows') or m['kind'] != 'retrieval' or m.get('ran'):
                line += ' -> %d row(s)' % m['rows']
            if 'true' in m:
                line += ' (%d true, %d false)' % (m['true'], m['false'])
            print(line)
        for key, t in rep['targets'].items():
            print('  target %s: %s; %d item(s), %d issue(s), %d report(s)%s'
                  % (key, ', '.join(t['goals']) or 'no claim matched', t['items'], t['issues'],
                     t.get('reports', 0),
                     (' (%d failing)' % t['failing']) if t.get('failing') else ''))
        print('  -> %d issue(s), %d report(s)%s, %d derived triple(s) from the rules'
              % (rep['issues'], rep.get('reports', 0),
                 (' (%d failing)' % rep['failing']) if rep.get('failing') else '',
                 rep['challenges']))
    for note in rep['notes']:
        print('  note: %s' % note)


def main():
    ap = argparse.ArgumentParser(description='connect the case to the knowledge graph')
    ap.add_argument('names', nargs='*', help='connection names (default: every connection)')
    ap.add_argument('--root', default=os.path.dirname(HERE), help=argparse.SUPPRESS)
    ap.add_argument('--fetch', action='store_true',
                    help='refresh the facts and run the mechanisms, then rebuild')
    ap.add_argument('--endpoint', help='a SPARQL endpoint URL (default: the connection\'s)')
    ap.add_argument('--kg', metavar='FILE.ttl|DIR',
                    help='fetch from a knowledge graph kept as a Turtle file, served on a '
                         'local port for the fetch (a Turtle file, or a folder of them; every spec reads it)')
    ap.add_argument('--no-build', action='store_true', help='fetch and stop')
    ap.add_argument('--timeout', type=int, default=120)
    args = ap.parse_args()
    if args.kg:
        args.endpoint = args.kg         # served for the fetch (ac.kg_endpoint.resolve)
    try:
        if not args.fetch:
            reps = report(args.root, args.names or None)
            if not reps:
                print('no connections under %s' % paths.at(paths.CONNECTIONS, args.root))
                return 0
            for rep in reps:
                _print_report(rep)
            return 0
        res = fetch(args.root, args.names or None, endpoint=args.endpoint,
                    build=not args.no_build, timeout=args.timeout)
    except connect.ConnectError as exc:
        print('connection refused: %s' % exc, file=sys.stderr)
        return 2
    except (source.SourceError, instantiate.InstantiationError) as exc:
        print('case refused: %s' % exc, file=sys.stderr)
        return 2
    for name, n in res['fetched'].items():
        print('%s: %d fetched' % (name, n))
    if res['build']:
        code, out, err = res['build']
        sys.stdout.write(out)
        sys.stderr.write(err)
        return code
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
