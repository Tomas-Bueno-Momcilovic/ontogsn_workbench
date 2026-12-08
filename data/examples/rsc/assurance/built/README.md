# The built case of the example

`python tools/builder/example.py build` writes everything here from
`assurance/argument/`, `assurance/instantiation/` and
`assurance/connections/` of the example. Never edit these files. To change
them, change the sources and build again. The folder is committed, and
`python tools/builder/selftest.py` compares it with a new build.

The example is in two places. The argument, the pattern (`process/audit-pattern.ttl`), the
domain ontologies (`kg/`) and the evidence files (`files/`) are in `examples/rsc/` of a
clone of the Assurance Case Hub. This folder is in the Workbench. `tools/builder/example.py`
joins the two in one root, and the paths in this file start at that root. Run the commands
from the root of the Workbench. `tools/builder/README.md` describes the builder.

| File | What it is | Its report |
| --- | --- | --- |
| `assurance-case.js` | The built case as a script (`window.AC_EXAMPLE`), with the pattern | The Audit pane, through `data/examples/rsc_assurance_case.json`, which is this file without its wrapper |
| `assurance-case.ttl` | The built case for `--check` | `python tools/builder/example.py build --check` |
| `attention.json` | The worklist | `python tools/builder/example.py worklist` |
| `links.json` | Each control claim with its branch, and the knowledge-graph items, mechanisms and issues that are bound to it | None. The stored page "Links" reads it (`panes/audit/unused/`) |
| `instantiation-<name>.ttl` | The slice that one template expanded to | `python tools/builder/example.py instantiate` |
| `connection-<name>.ttl` | What one connection derived | `python tools/builder/example.py connect` |
