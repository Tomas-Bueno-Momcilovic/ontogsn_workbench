#!/usr/bin/env python3
"""assurance/audits.json: the audit runs and the tester's reviews of the manual
mechanisms.

An audit run is the hub re-running every automated mechanism (the SPARQL
queries and SHACL shapes of the evidence sets) and recording what they
answered, then handing the manual mechanisms -- an inspection, a sign-off, a
debrief, anything with gsnaug:automated false -- to a tester. The tester's
verdict on each is recorded here, against the run it was given in. The
build reads the latest run: a mechanism reviewed OK has checked its
artefact (gsnaug:checkedWith) and leaves a conforming report over it, one
reviewed Not OK leaves a failing report and raises a revise issue against
the claims that rest on the artefact. The augmentation's rule group truth_from_report reads the
report and sets the truth value of the solution that refers to the artefact.

The file is a list of runs, newest last: {ts, by, mechanisms: {id: {...}},
reviews: {mechanism id: {verdict, note, by, ts}}}. Written only here, under
the hub's lock. A run that a later run made out of date leaves the file
through drop_audit_run.
"""

from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path

from app import hublib
from builder import layout as paths

ROOT = hublib.ROOT
Lock = hublib.Lock
write_atomic = hublib.write_atomic


def path(rel, root=None):
    """One of the files or folders of the layout (`builder/layout.py`), under `root`."""
    return Path(paths.at(rel, root or ROOT))

VERDICTS = ('ok', 'not-ok')


def _path(root):
    return path(paths.AUDITS, root)


def load_audits(root=None):
    """Every run, oldest first. Unreadable or absent means none."""
    try:
        data = json.loads(_path(root).read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return []
    return [r for r in data if isinstance(r, dict)] if isinstance(data, list) else []


def latest_audit(root=None):
    runs = load_audits(root)
    return runs[-1] if runs else None


def record_audit(root, mechanisms, by='', note=''):
    """Open a new run with what the automated mechanisms answered. The
    reviews of the previous run stay with it: a new audit asks again."""
    root = Path(root or ROOT)
    run = {'ts': datetime.now().replace(microsecond=0).isoformat(), 'by': by or 'the hub',
           'note': note, 'mechanisms': dict(mechanisms or {}), 'reviews': {}}
    with Lock(root):
        runs = load_audits(root)
        runs.append(run)
        runs = runs[-50:]                      # history, not a ledger
        write_atomic(_path(root), json.dumps(runs, ensure_ascii=False, indent=1))
    return run


def set_audit_review(root, mechanism, verdict, note='', by=''):
    """The tester's verdict on one manual mechanism, in the latest run."""
    root = Path(root or ROOT)
    mechanism = str(mechanism or '').strip()
    if not mechanism:
        raise ValueError('name the mechanism reviewed')
    if verdict not in VERDICTS:
        raise ValueError('a review is "ok" or "not-ok"')
    if verdict == 'not-ok' and not str(note or '').strip():
        raise ValueError('a review that is not OK says what is wrong')
    with Lock(root):
        runs = load_audits(root)
        if not runs:
            raise ValueError('no audit run yet - run the audit first')
        run = runs[-1]
        run.setdefault('reviews', {})[mechanism] = {
            'verdict': verdict, 'note': str(note or '').strip(), 'by': str(by or 'the tester').strip(),
            'ts': datetime.now().replace(microsecond=0).isoformat()}
        write_atomic(_path(root), json.dumps(runs, ensure_ascii=False, indent=1))
    return run['reviews'][mechanism]


def drop_audit_run(root, ts):
    """Remove the run opened at `ts`, with its reviews. The other runs stay
    as they are. For a run that a later run made out of date."""
    root = Path(root or ROOT)
    ts = str(ts or '').strip()
    if not ts:
        raise ValueError('name the run by its timestamp')
    with Lock(root):
        runs = load_audits(root)
        dropped = [r for r in runs if r.get('ts') == ts]
        if not dropped:
            raise ValueError('no audit run at %s - the runs are %s'
                             % (ts, ', '.join(str(r.get('ts')) for r in runs) or 'none'))
        if len(dropped) > 1:
            raise ValueError('%d audit runs share the timestamp %s' % (len(dropped), ts))
        runs = [r for r in runs if r.get('ts') != ts]
        write_atomic(_path(root), json.dumps(runs, ensure_ascii=False, indent=1))
    return dropped[0]
