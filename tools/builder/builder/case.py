#!/usr/bin/env python3
"""Readers for what `tools/ac_build.py` generated: the case and the worklist.

Three readers over `assurance/built/`. They parse, they never write, and they never raise
on absence: a hub whose case has not been built yet still has to run.
"""

from __future__ import annotations

import json
from pathlib import Path

from app import hublib
from builder import layout as paths


def path(rel, root=None):
    """One of the files or folders of the layout (`builder/layout.py`), under `root`."""
    return Path(paths.at(rel, root or hublib.ROOT))


def load_case_file(path):
    """The window.AC_CASE payload out of a generated assurance-case.js, or None.

    The one parser for the generated case file: the selftests call this
    instead of keeping their own three-line slicer,
    so a change to the file's shape is a change in exactly one place.
    """
    try:
        text = Path(path).read_text(encoding='utf-8')
    except OSError:
        return None
    marker = 'window.AC_CASE = '
    at = text.find(marker)
    if at < 0:
        return None
    try:
        return json.loads(text[at + len(marker):].rstrip().rstrip(';'))
    except ValueError:
        return None


def load_case(root=None):
    """window.AC_CASE for a hub checkout, or None when there is no build yet."""
    return load_case_file(path(paths.BUILT, root) / 'assurance-case.js')


def _load_attention(root):
    target = path(paths.BUILT, root) / 'attention.json'
    try:
        return json.loads(target.read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return None
