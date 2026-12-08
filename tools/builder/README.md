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
| `data/examples/rsc/QUERY-COMMENTS.md` | The comments that the query files held before. |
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

## The build, in order

`ac_build.py` runs these steps. A refusal in step 1 or 2 writes nothing, and the previous case stays. A broken case file, or a spec that the builder cannot follow, stops the build.

| Step | Module | What it does |
| :--- | :--- | :--- |
| 1 | `builder/inputs.py` `gather` | It collects the declared case, with the instantiations, the connections and the audit. |
| 1a | `builder/source.py` `read_case` | It reads every OntoGSN file under `assurance/argument/` of the root. |
| 1b | `builder/instantiate.py` `gather` | It expands each template with its rows. |
| 1c | `builder/connect.py` `gather` | It applies each connection: rules, evidence sets, summaries. |
| 1d | `builder/audit.py` `gather` | It reads what the latest audit run says. |
| 2 | `builder/model.py` `build` | It makes the set of nodes, and decides status and doubt. |
| 3 | `builder/pattern.py` `read` | It reads the audit pattern, which the build writes beside the case. |
| 4 | `builder/writers.py` | `write_ttl`, `write_js`, `write_attention`. |
| 5 | `builder/links.py` `write_links` | It writes `links.json`: each control claim with what is bound to it. |
| 6 | `ac_build.py` | It writes one Turtle slice for each instantiation and each connection, and removes old slices. |
| 7 | `checks.py` of the Hub, `shacl_check` | With `--check` only: SHACL against the shapes of OntoGSN. |

## How the builder decides a status

- `gsn:true true|false` on a goal means satisfied or not satisfied. A parent is as weak as its weakest decided child. A child without a truth value has no weight. A goal with nothing under it is undeveloped.
- The `gsn:true` of a solution counts in the same way. The rules `RL-GSN-solution_propagation_true` and `RL-GSN-solution_propagation_false` of OntoGSN lift it to its goal. The rules of the group `truth_from_report` set it from the newest report of a check. The case file declares no truth value, so each satisfied element goes back to a report.
- A goal is not satisfied while a solution under it has no truth value (the shape TrueClaimSolutionShape of OntoGSN). The built case lists those solutions on the goal (`open_evidence`).
- A goal or solution that `gsn:challenges` something and that nothing supports is a defeater. A challenger that the argument supports stays a goal.
- A defeater puts its target in doubt while it stands. It stands unless it is `gsn:uninstantiated`, judged false, or cleared: a satisfied claim challenges it or its evidence. An element that a satisfied claim challenges is in doubt.
- A challenge can target a reified relationship. While it stands, a challenged `supportedBy` or `inContextOf` link is in doubt, and so is its subject. This is the rule `RL-RSC-link_doubt` of the builder (`builder/model.py`, `link_doubt`), and no rule of OntoGSN. The built Turtle marks the relationship `gsn:inDoubt`. A challenge to a `challenges` link has no effect at this time.

## Where to start

| The work | Open first |
| :--- | :--- |
| A status, doubt or defeater rule gives a wrong result | `builder/model.py`: `resolve_status`, `clear_defeaters`, `link_doubt`, `derive_undeveloped` |
| The builder reads the case file wrong, or the build refuses it | `builder/source.py`: `read_case` |
| A template expands wrong | `builder/instantiate.py`: `Spec`, `Instantiation.expand`, `to_graph` |
| A connection derives wrong triples | `builder/connect.py`: `apply_rule`, `apply_evidence`, `apply_summary`, `apply_issue_rules` |
| A fetch from the knowledge graph fails | `builder/instantiate.py`: `fetch_rows`, `run_query`. `builder/connect.py`: `fetch`. `builder/kg_endpoint.py`: `serve` |
| The built case holds wrong or missing data | `builder/writers.py`: `write_js`. `builder/links.py`: `write_links` |
| The two parts of the example do not join | `example.py`: `assemble`, `keep` |

Each long module has section comments that start with `# ---`.

| File | Sections, in order |
| :--- | :--- |
| `builder/instantiate.py` | The spec, the rows, the expansion, the graph, the inputs, the fetch of the rows |
| `builder/connect.py` | The specs, the graphs, rules, evidence, summaries, gather, the fetch |
| `builder/source.py` | The reading, then inside `read_case`: elements, the reified relationships, edges, `gsn:refersTo`, what instantiates what, the Augmentation |
| `builder/model.py` | The roll-up, the build, the status rules |
| `selftest.py` | The build, the lock, instantiation, connections, the example |

## Query IDs

The file name of each query is its ID, in the form of the Hub and of OntoGSN: `<KIND>-RSC-<slug>.rq`, with `RQ` for a read and `RL` for a rule. In a slug, each hyphen or dot of a spec name becomes an underscore. The data files of a spec (`.rows.json`, `.facts.ttl`, `.results.json`) keep the name of the spec.

| Query | Slug | Example |
| :--- | :--- | :--- |
| The main query of an instantiation spec | `<spec>_rows` | `RQ-RSC-rsc_rows` |
| A selection of an instantiation spec | `<spec>_<selection>` | `RQ-RSC-rsc_years` |
| A query of a connection spec | `<spec>_<part>`. The rule of a connection is `RL-RSC-<spec>` | `RQ-RSC-ownership_fetch`, `RL-RSC-ownership` |

`data/examples/rsc/registry.csv` has one row for each query, with the columns of the registries of OntoGSN. A new query needs a row. No query file holds a comment: `data/examples/rsc/QUERY-COMMENTS.md` keeps the comments that the files held before.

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
