#!/usr/bin/env python3
"""
example.py: the builder on the public example, the RSC audit of N Financials.

The example is in two places. The clone of the Assurance Case Hub holds what
its runner needs too: the argument, the pattern, the domain ontologies, the
evidence files and three label files (`examples/rsc/` of the Hub). The
Workbench holds what only the builder reads and writes: the instantiation,
the connections, the reviews of the audit and the built case
(`data/examples/rsc/assurance/`).

This tool joins the two in a temporary root, runs one tool of the builder on
that root, and copies the files of the Workbench back. It then writes the
built case as the data file of the Audit pane.

    python tools/builder/example.py build [--check]
    python tools/builder/example.py instantiate [NAME] [--fetch]
    python tools/builder/example.py connect [NAME] [--fetch] [--times]
    python tools/builder/example.py worklist [--kind KIND]
    python tools/builder/example.py audit run|review|drop-run ...
    python tools/builder/example.py draw FOLDER --out FOLDER [--name NAME]

`draw` builds one snapshot of a run. The command `python hub.py --root
examples/rsc run export RUN --snapshot LABEL --out FOLDER` of the Hub writes
the folder of the snapshot. `draw` adds the connections of the example to
it, builds it, and writes `NAME.js` and `NAME.ttl` into the folder of
`--out`.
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

#: The example in the clone of the Hub.
SOURCE = os.path.join(hub_clone.HUB, 'examples', 'rsc')
#: The case files of the example in the Workbench.
CASE = os.path.join(hub_clone.WORKBENCH, 'data', 'examples', 'rsc')
#: The data file of the Audit pane: the built case without its JavaScript wrapper.
PANE_FILE = os.path.join(hub_clone.WORKBENCH, 'data', 'examples', 'rsc_assurance_case.json')
#: What the Workbench holds, under `assurance/` of the root.
OWN = ('instantiation', 'connections', 'built', 'audits.json')
#: What a tool leaves in a root and no repository keeps.
SKIP = shutil.ignore_patterns('.hub.lock*', '__pycache__', '*.tmp')


def assemble(root):
    """Write the root of the example into the empty folder `root`: the files
    of the Hub, without its runs, and over them the files of the Workbench."""
    shutil.copytree(SOURCE, root, dirs_exist_ok=True,
                    ignore=shutil.ignore_patterns('runs', '.hub.lock*', '__pycache__'))
    for name in OWN:
        src = os.path.join(CASE, 'assurance', name)
        dst = os.path.join(root, 'assurance', name)
        if os.path.isdir(src):
            shutil.copytree(src, dst, dirs_exist_ok=True, ignore=SKIP)
        elif os.path.isfile(src):
            shutil.copyfile(src, dst)
    return root


def keep(root):
    """Copy the files of the Workbench back from `root`. A file of the Hub
    that is in one of these folders (a label file) does not come back."""
    for name in OWN:
        src = os.path.join(root, 'assurance', name)
        dst = os.path.join(CASE, 'assurance', name)
        if os.path.isdir(src):
            hub_files = set(os.listdir(os.path.join(SOURCE, 'assurance', name))) \
                if os.path.isdir(os.path.join(SOURCE, 'assurance', name)) else set()
            own = [n for n in os.listdir(src) if n not in hub_files and n not in SKIP(src, os.listdir(src))]
            if not own and os.listdir(src):
                # The Hub holds each file of the folder, so nothing is the
                # Workbench's: do not empty the folder of the Workbench.
                raise SystemExit('the clone of the Hub holds every file of assurance/%s: '
                                 'the Workbench copy stays as it is' % name)
            if os.path.isdir(dst):
                shutil.rmtree(dst)
            shutil.copytree(src, dst, ignore=lambda d, names: [
                n for n in names if n in hub_files or n in SKIP(d, names)])
        elif os.path.isfile(src):
            shutil.copyfile(src, dst)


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


def main():
    ap = argparse.ArgumentParser(description='the builder on the public example')
    ap.add_argument('verb', choices=('build', 'instantiate', 'connect', 'worklist', 'audit', 'draw'))
    ap.add_argument('rest', nargs=argparse.REMAINDER, help='the arguments of the verb')
    args = ap.parse_args()

    if args.verb == 'draw':
        dp = argparse.ArgumentParser(prog='example.py draw')
        dp.add_argument('folder', help='the folder that "run export" of the Hub wrote')
        dp.add_argument('--out', required=True, help='the folder for the two files')
        dp.add_argument('--name', help='the name of the two files (default: the name of the folder)')
        d = dp.parse_args(args.rest)
        folder = os.path.abspath(d.folder)
        return draw(folder, os.path.abspath(d.out), d.name or os.path.basename(folder.rstrip('\\/')))

    work = tempfile.mkdtemp(prefix='builder-rsc-')
    root = os.path.join(work, 'rsc')
    try:
        assemble(root)
        proc = subprocess.run(tool(root, args.verb, args.rest), capture_output=True, text=True)
        # The paths of the output name the temporary root.
        for stream, text in ((sys.stdout, proc.stdout), (sys.stderr, proc.stderr)):
            stream.write(text.replace(os.path.relpath(root, hub_clone.HUB), 'examples/rsc')
                         .replace(root, 'examples/rsc'))
        keep(root)
    finally:
        shutil.rmtree(work, ignore_errors=True)
    if os.path.isfile(os.path.join(CASE, 'assurance', 'built', 'assurance-case.js')):
        write_pane_file()
    return proc.returncode


if __name__ == '__main__':
    raise SystemExit(main())
