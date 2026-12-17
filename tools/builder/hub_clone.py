#!/usr/bin/env python3
"""Where the clone of the Assurance Case Hub is.

The builder reads the parts that it shares with the runner of the Hub from a
clone of the Hub, and the Workbench holds no copy of them:

* the Python modules `app.paths`, `app.hublib`, `ac.config`, `ac.checks`,
  `ac.rules` and `ac.sparql_order`;
* the vendored OntoGSN of the Hub (`vendor/ontogsn/`): the ontology, the
  shapes and the rules;
* for the recording of the public example, the runner of the auditing
  process (`hub.py`, `ac.runner`) and the change impact analysis
  (`eval_cia`).

The clone is the folder that the environment variable `AC_HUB` names. Without
the variable, it is the folder `fincomp_ac` next to the Workbench.

Each tool of this folder imports this module before a module of the Hub. The
import puts the clone on the module path.
"""

from __future__ import annotations

import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
#: The root of the Workbench: this file is in `<root>/tools/builder/`.
WORKBENCH = os.path.dirname(os.path.dirname(HERE))


def find():
    """The root of the clone. A missing clone stops the tool with a message."""
    hub = os.environ.get('AC_HUB') or os.path.join(os.path.dirname(WORKBENCH), 'fincomp_ac')
    hub = os.path.abspath(hub)
    if not os.path.isfile(os.path.join(hub, 'app', 'paths.py')):
        print('The builder needs a clone of the Assurance Case Hub, and %s is not one.\n'
              'Set the environment variable AC_HUB to the root of the clone.' % hub,
              file=sys.stderr)
        raise SystemExit(2)
    return hub


#: The root of the clone of the Hub.
HUB = find()
for _folder in (os.path.join(HUB, 'tools'), HUB, HERE):
    if _folder in sys.path:
        sys.path.remove(_folder)
    sys.path.insert(0, _folder)
