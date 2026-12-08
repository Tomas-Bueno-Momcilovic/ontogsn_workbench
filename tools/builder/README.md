# Builder of the assurance case

The builder writes the assurance case that the Audit pane shows. It reads the argument of a case, instantiates the templates of the argument from a knowledge graph, connects the result to that graph, and writes the built case. The builder comes from the Assurance Case Hub.

The Workbench itself has no build step. The builder is a set of Python tools that a person runs when the example case changes. The page does not need them.

## What the builder needs

The builder shares code and data with the runner of the Hub. It reads these parts from a clone of the Hub, and the Workbench holds no copy of them.

| Part | Where in the clone |
| :--- | :--- |
| The paths, the lock and the atomic write | `app/paths.py`, `app/hublib.py` |
| The namespaces, the SHACL check, the order of the rules and of a query | `tools/ac/config.py`, `checks.py`, `rules.py`, `sparql_order.py` |
| OntoGSN-Main, the OntoGSN Augmentation, their shapes and their rules | `vendor/ontogsn/` |
| The argument, the pattern, the domain ontologies, the evidence files and three label files of the example | `examples/rsc/` |

The clone is the folder that the environment variable `AC_HUB` names. Without the variable, the builder reads the folder `fincomp_ac` next to the Workbench. The module `hub_clone.py` finds the clone and stops a tool with a message if no clone is there.

The builder needs Python 3.10 or later and the packages of `requirements.txt` of the Hub.

## The example

The public example is the Regulatory Software Controls audit of the company "N Financials". All its names are invented. The Workbench holds the files that only the builder reads and writes.

| Folder or file | Content |
| :--- | :--- |
| `data/examples/rsc/assurance/instantiation/` | The spec that instantiates the audit pattern, its queries and its rows. See its `README.md`. |
| `data/examples/rsc/assurance/connections/` | The connections between the case and the knowledge graph, their queries and their results. See its `README.md`. |
| `data/examples/rsc/assurance/audits.json` | The audit runs and the reviews of the manual mechanisms. |
| `data/examples/rsc/assurance/built/` | The built case. See its `README.md`. |
| `data/examples/rsc/registry.csv` | One row for each query of the two folders, and one row for the rule of the builder. |
| `data/examples/rsc_assurance_case.json` | The built case without its JavaScript wrapper, for the Audit pane. |

The tool `example.py` joins the example of the clone and these files in a temporary root. It runs one verb on that root, copies the files of the Workbench back, and writes the data file of the Audit pane.

| Task | Command |
| :--- | :--- |
| Build the case | `python tools/builder/example.py build` |
| Build the case and check it against the shapes of OntoGSN | `python tools/builder/example.py build --check` |
| Report what the instantiation makes | `python tools/builder/example.py instantiate` |
| Read the rows from the domain ontologies again, then build | `python tools/builder/example.py instantiate --fetch` |
| Report what each connection derives | `python tools/builder/example.py connect` |
| Run the queries of the connections again, then build | `python tools/builder/example.py connect --fetch` |
| List what waits for a person | `python tools/builder/example.py worklist` |
| Record the review of a manual mechanism | `python tools/builder/example.py audit review MECHANISM ok` |

After a build, run `node tests/audit_check.mjs`. A build writes a new time into the built files, so commit a build only when its sources changed.

## A snapshot of a run

The runner of the Hub records an audit as a run with snapshots. The Hub writes one snapshot as the files of a case, and the builder draws that folder.

1. In the clone of the Hub, run `python hub.py --root examples/rsc run export 2025 --snapshot 47-end`. The command prints the folder that it wrote.
2. In the Workbench, run `python tools/builder/example.py draw FOLDER --out OUT`. The command adds the connections of the example to a copy of the folder and builds it. It writes `47-end.js` and `47-end.ttl` into `OUT`.

No pane of the Workbench reads these files at this time. The stored page "Audit" in `panes/audit/unused/` shows them.

## Another case

The three tools and `cli.py` work on each root that has the layout of the Hub: `assurance/argument/`, `assurance/instantiation/`, `assurance/connections/` and `process/audit-pattern.ttl`. Name the root with `--root`.

```
python tools/builder/ac_build.py --root PATH [--check]
python tools/builder/cli.py --root PATH instantiate --fetch
```

## Files

| File | Role |
| :--- | :--- |
| `hub_clone.py` | It finds the clone of the Hub and puts it on the module path. |
| `example.py` | The builder on the public example, and the drawing of a snapshot. |
| `ac_build.py` | The build: it writes `assurance/built/` under a root. |
| `ac_instantiate.py`, `ac_connect.py` | The report and the fetch of the instantiation and of the connections. |
| `cli.py` | The verbs `worklist`, `instantiate`, `connect` and `audit` on a root. |
| `selftest.py` | The test of the builder. |
| `builder/source.py`, `model.py`, `writers.py`, `links.py`, `pattern.py`, `inputs.py` | The reader of the case files, the model with its statuses, and the writers of the outputs. |
| `builder/instantiate.py`, `connect.py`, `kg_endpoint.py` | The instantiation, the connections, and a SPARQL endpoint over a folder of Turtle files. |
| `builder/audit.py`, `audits.py`, `case.py` | The reviews of an audit as case files, the store of the audit runs, and the readers of a built case. |

The files keep the code format of their source in the Hub: single quotes and docstrings. The folder `builder/` has no `__init__.py`, because no file name of the Workbench starts with `_`.

## Test

```
python tools/builder/selftest.py
```

The test builds a small case in a temporary folder and checks the model, the lock, the instantiation and the connections. It then joins the public example, runs its checks against the domain ontologies, and compares the committed build with a new one. It has 93 checks and needs the clone of the Hub.
