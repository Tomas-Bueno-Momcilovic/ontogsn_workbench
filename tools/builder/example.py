#!/usr/bin/env python3
"""
example.py: the builder on the public example, the RSC audit of N Financials.

The example is in `data/examples/rsc/` of the Workbench: the argument, the
pattern, the domain ontologies, the evidence files, the instantiation, the
connections, the reviews of the audit, the built case and the recording.
This tool runs one tool of the builder on that root, or the runner of the
clone of the Assurance Case Hub. After a build, it writes the built case as
the data file of the Audit pane.

    python tools/builder/example.py build [--check]
    python tools/builder/example.py instantiate [NAME] [--fetch]
    python tools/builder/example.py connect [NAME] [--fetch] [--times]
    python tools/builder/example.py worklist [--kind KIND]
    python tools/builder/example.py audit run|review|drop-run ...
    python tools/builder/example.py run new|load|play|status ...
    python tools/builder/example.py export RUN [--snapshot LABEL | --all] [--out FOLDER]
    python tools/builder/example.py draw FOLDER --out FOLDER [--name NAME]

`run` gives its arguments to `hub.py run` of the clone, with the root of the
example. So the clone records the example, and the recording is under
`data/examples/rsc/assurance/runs/`. `export` writes a snapshot of a run, or
the run as it is, as the files of a case (`builder/run_case.py`). `draw`
builds one such folder: it adds the connections of the example to it, builds
it, and writes `NAME.js` and `NAME.ttl` into the folder of `--out`.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import hub_clone  # noqa: E402  (the clone of the Hub, on the module path)

#: The root of the example.
CASE = os.path.join(hub_clone.WORKBENCH, 'data', 'examples', 'rsc')
#: The data file of the Audit pane: the built case without its JavaScript wrapper.
PANE_FILE = os.path.join(hub_clone.WORKBENCH, 'data', 'examples', 'rsc_assurance_case.json')
#: What a tool leaves in a root and no repository keeps.
SKIP = shutil.ignore_patterns('.hub.lock*', '__pycache__', '*.tmp')
#: The verbs of the builder.
BUILDER = ('build', 'instantiate', 'connect', 'worklist', 'audit')


def payload(js_file):
    """The case of a built `assurance-case.js`, without its wrapper."""
    with open(js_file, encoding='utf-8') as fh:
        text = fh.read()
    return json.loads(text[text.index('{'):text.rindex('}') + 1])


def write_pane_file():
    """The data file of the Audit pane, from the built case of the example."""
    data = payload(os.path.join(CASE, 'assurance', 'built', 'assurance-case.js'))
    try:
        with open(PANE_FILE, encoding='utf-8') as fh:
            if json.load(fh) == data:
                return                       # the file is current: leave its bytes
    except (OSError, ValueError):
        pass
    with open(PANE_FILE, 'w', encoding='utf-8', newline='\n') as fh:
        json.dump(data, fh, ensure_ascii=False, indent=1)
        fh.write('\n')


def tool(root, verb, rest):
    """The command of one verb on `root`."""
    if verb == 'build':
        return [sys.executable, os.path.join(HERE, 'ac_build.py'), '--root', root,
                '--js-global', 'AC_EXAMPLE'] + rest
    return [sys.executable, os.path.join(HERE, 'cli.py'), '--root', root, verb] + rest


def drop_missing_targets(folder, ids):
    """In the copy of the connections that a run is drawn with, leave out
    each target that adds to an existing solution or artefact which the case
    of the run does not hold, and a connection with no target left. The
    build of the example itself still refuses such a target."""
    for name in sorted(os.listdir(folder)):
        if not name.endswith('.json'):
            continue
        path = os.path.join(folder, name)
        with open(path, encoding='utf-8') as fh:
            spec = json.load(fh)
        targets = spec.get('targets') if isinstance(spec, dict) else None
        if not isinstance(targets, dict):
            continue
        kept = {k: t for k, t in targets.items()
                if not any(isinstance(t.get(part), dict) and t[part].get('existing')
                           and not re.search(r'[<{]', str(t[part].get('id', '')))
                           and str(t[part].get('id', '')) not in ids
                           for part in ('solution', 'artefact'))}
        if kept == targets:
            continue
        if kept:
            spec['targets'] = kept
            with open(path, 'w', encoding='utf-8', newline='\n') as fh:
                json.dump(spec, fh, indent=2, ensure_ascii=False)
        else:
            os.remove(path)


def draw(folder, out, name, js_global='AC_RUN'):
    """Build the exported snapshot of a run in `folder`, with the connections
    of the example, and write `name`.js and `name`.ttl into `out`."""
    import rdflib
    work = tempfile.mkdtemp(prefix='builder-draw-')
    try:
        shutil.copytree(folder, work, dirs_exist_ok=True)
        conn = os.path.join(work, 'assurance', 'connections')
        shutil.copytree(os.path.join(CASE, 'assurance', 'connections'), conn, ignore=SKIP)
        ids = set()
        argument = os.path.join(work, 'assurance', 'argument')
        for f in sorted(os.listdir(argument)):
            if f.endswith('.ttl'):
                g = rdflib.Graph().parse(os.path.join(argument, f))
                ids |= {str(o) for o in g.objects(None, rdflib.URIRef('http://schema.org/identifier'))}
        drop_missing_targets(conn, ids)
        proc = subprocess.run([sys.executable, os.path.join(HERE, 'ac_build.py'), '--root', work,
                               '--js-global', js_global], capture_output=True, text=True)
        if proc.returncode != 0:
            sys.stdout.write(proc.stdout[-3000:])
            sys.stderr.write(proc.stderr[-3000:])
            return proc.returncode
        os.makedirs(out, exist_ok=True)
        for ext in ('js', 'ttl'):
            shutil.copyfile(os.path.join(work, 'assurance', 'built', 'assurance-case.' + ext),
                            os.path.join(out, '%s.%s' % (name, ext)))
        print('drew %s -> %s' % (folder, os.path.join(out, name + '.js')))
        return 0
    finally:
        shutil.rmtree(work, ignore_errors=True)


def export(rest):
    """Write a snapshot of a run of the example, each snapshot, or the run
    as it is, as the files of a case."""
    ep = argparse.ArgumentParser(prog='example.py export')
    ep.add_argument('run', help='the name of the run')
    ep.add_argument('--out', help='the folder to write (default: <run>/exports/<label>)')
    group = ep.add_mutually_exclusive_group()
    group.add_argument('--snapshot', help='the label of the snapshot (default: the run as it is)')
    group.add_argument('--all', action='store_true', help='each snapshot of the run')
    e = ep.parse_args(rest)
    from ac import runner
    from builder import run_case
    try:
        run = runner.Run.load(CASE, e.run)
    except runner.RunError as exc:
        print('export refused: %s' % exc, file=sys.stderr)
        return 2
    try:
        labels = [s['label'] for s in run.state.get('snapshots') or []] if e.all else [e.snapshot]
        if e.out and len(labels) > 1:
            print('export refused: --out names the folder of one snapshot, not of --all', file=sys.stderr)
            return 2
        for label in labels:
            folder, refs = run_case.export_snapshot(run, label, e.out)
            print('exported %s -> %s (%d data references)' % (label or 'the run as it is', folder, refs))
    except (runner.RunError, ValueError, OSError) as exc:
        print('export refused: %s' % exc, file=sys.stderr)
        return 2
    finally:
        run.release()
    return 0


def main():
    ap = argparse.ArgumentParser(description='the builder on the public example')
    ap.add_argument('verb', choices=BUILDER + ('run', 'export', 'draw'))
    ap.add_argument('rest', nargs=argparse.REMAINDER, help='the arguments of the verb')
    args = ap.parse_args()

    if args.verb == 'draw':
        dp = argparse.ArgumentParser(prog='example.py draw')
        dp.add_argument('folder', help='the folder that "export" wrote')
        dp.add_argument('--out', required=True, help='the folder for the two files')
        dp.add_argument('--name', help='the name of the two files (default: the name of the folder)')
        d = dp.parse_args(args.rest)
        folder = os.path.abspath(d.folder)
        return draw(folder, os.path.abspath(d.out), d.name or os.path.basename(folder.rstrip('\\/')))
    if args.verb == 'export':
        return export(args.rest)
    if args.verb == 'run':
        # The runner of the clone, on the root of the example.
        return subprocess.run([sys.executable, os.path.join(hub_clone.HUB, 'hub.py'), '--root', CASE,
                               'run'] + args.rest).returncode

    code = subprocess.run(tool(CASE, args.verb, args.rest)).returncode
    if os.path.isfile(os.path.join(CASE, 'assurance', 'built', 'assurance-case.js')):
        write_pane_file()
    return code


if __name__ == '__main__':
    raise SystemExit(main())
