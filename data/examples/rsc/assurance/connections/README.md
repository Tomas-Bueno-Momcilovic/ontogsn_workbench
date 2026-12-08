# How the example case connects to the knowledge graph

The OntoGSN Augmentation (`gsnaug:`) names what GSN leaves out: who stands
behind a claim, what a reviewer asked, and what fetches and checks a piece of
evidence. Each connection here derives those links with SPARQL. The build
applies the connections after the instantiation and reads the result as one
more case file. Each connection has an endpoint.
`python tools/builder/example.py connect --fetch` refreshes the facts or
runs the mechanisms, then builds again. The report is
`python tools/builder/example.py connect`. The derived triples are in
`assurance/built/connection-<name>.ttl`.

The example is in two places. The argument, the pattern (`process/audit-pattern.ttl`), the
domain ontologies (`kg/`) and the evidence files (`files/`) are in `examples/rsc/` of a
clone of the Assurance Case Hub. This folder is in the Workbench. `tools/builder/example.py`
joins the two in one root, and the paths in this file start at that root. Run the commands
from the root of the Workbench. `tools/builder/README.md` describes the builder.

## Files

| Kind | Files | What it does |
| --- | --- | --- |
| Rule | `<name>.json`, `RQ-RSC-<name>_fetch.rq`, `RL-RSC-<name>.rq`, `<name>.facts.ttl` | A CONSTRUCT against the knowledge graph fetches the facts. A CONSTRUCT at build time over the case and the facts derives the links. |
| Summary set | `<name>.json`, `RQ-RSC-<name>_<summary>.rq`, `<name>.results.json` | One query per context. Its rows become the artefact that the context refers to. |
| Evidence set | `<name>.json`, `RQ-RSC-<name>_<mech>.rq`, `<name>.results.json` | The evidence mechanisms of one control's claims, their results, and the issues that each FALSE raised. |

The file name of a query is its ID, in the form of the Hub (`RQ-RSC-<slug>` for a read,
`RL-RSC-<slug>` for a rule). In the ID,
each hyphen or dot of `<name>` becomes an underscore. A new query also needs a
row in `data/examples/rsc/registry.csv`. You write the specs and the queries by
hand. `connect --fetch` writes the facts and the results.

## Summaries (`context-summaries`)

- A summary gives a context its artefact: the result of one query, kept as a
  table in `hub:snippet`, generated with the query as its mechanism
  (`gsnaug:generableWith`, `gsnaug:generatedWith`).
- A context that the case file declares gets one artefact. A template context
  gets one per value its instances are bound to (`"by": "software"`), shared by
  the instances bound to the same value.
- It covers C1 (software products), RSC.C1 (controls), RSC.C1.1 (audit
  statements per year and status), `<a>.<cy>.C1.1` (software against controls,
  with the share of procedures grounded by a file), `<a>.<cy>.C1.1.<s>.1`
  (description of a software), `<a>.<cy>.C1.1.<s>.2` (controls of a software,
  with area, tests and files), `<a>.<cy>.C1.1.<ct>` (description of a
  control and what can ground it) and RSC.2025.C1.1.0 (the issues of the
  audit).
- `layout` is `table`, `matrix` (one column's values by another's), `list` (a
  block per row) or `none` (the artefact is its title and description only, as
  `RSC:Ev.Software.<s>`).
- `title` and `description` take `{column}` (the value of the first row) or
  `{column+}` (every distinct value).
- Every tabular result is also kept as JSON in `hub:snippetTable` (columns,
  rows, rows left out): summary tables and matrices, instantiation selections
  and generated exports.

## Rules (`ownership`, `requirements`)

- The join point of `ownership` is the data reference for `procedure`: a
  claim bound to a procedure carries `hub:dataItem <procedure>`.
- `ownership` derives `gsnaug:ownedBy` from `nf:hasResponsiblePerson`.
- `requirements` gives each control claim one context of the regulation items
  behind it, `C-REQ-<claim id>`. It joins through the data references for
  `requirement`. The context refers to one artefact part per item, and each
  part is part of its regulation (`REQ-BAIT`, `REQ-MaRisk`, `REQ-DORA`).

## Evidence sets (`four-eyes-ledgerline`, `privileged-access`, `batch-runs`, `policy-excerpts`, `emergency-changes`)

- A set attaches mechanisms to one control's claims, matched by the values of
  their data references. It never attaches to an issue goal that challenges
  the claim, although that goal carries the same references.
- It makes one solution and one artefact per claim, and hangs the mechanisms
  off the artefact (`gsnaug:retrievableWith`/`retrievedWith`,
  `checkableWith`/`checkedWith`, `storedIn`). The retrieved items become the
  artefact's parts. Each item that a check answered FALSE raises a `revise`
  issue against the claim.
- A check says what it decides (`"decides"`, written as `gsnaug:decides`):
  `truth` (read by the rules of the group `truth_from_report`), `validity`
  (read by the group `validity_from_report`), or both. The build refuses a
  check that says neither.
- A part is an artefact in its own right (`gsnaug:ArtefactPart` and
  `gsn:Artefact`, with an id). A solution refers to one artefact, or, when the
  retrieval returned items, to its parts only. The rule
  `RL-AUG-part_inherits_checkable_with` gives each part the checks of its
  artefact. Each check leaves one report per part it examined. A
  check row that names no part goes into the notes and leaves no report.
- A target's `parts` query can list the parts instead of a retrieval. It is
  not a mechanism. The fetch runs it and keeps its rows under `parts` in the
  results. With `text_var`, the column of that name gives each part its text
  (`hub:snippet`). A retrieval mechanism takes `text_var` in the same way.
- An `existing` solution can carry `drops`, the ids of the artefacts that it
  no longer refers to because the parts stand in their place, and `position`,
  its place among its siblings (`hub:position`).
- A target can carry a solution `tag`, or name an `existing` solution and
  artefact of the case. In the second case the set adds its mechanisms and
  parts to them, and the build takes back the solution's link to the whole
  artefact (`retract`, removed from a copy of the graph, so the instantiation
  slice keeps it).
- A mechanism can be a Python `program` instead of a query. The fetch runs it
  from the root with `--root`, `--endpoint` and the spec's `args`. It prints
  SPARQL JSON results. `policy-excerpts` lists the seven excerpts of the
  Software Development Policy (`nf:Excerpt`) for CHG-01 and CHG-02 on
  Ledgerline, and the program `policy-excerpts.unchanged.py` makes sure that
  each one still stands word for word in the file.
- A target can list a `generation` mechanism instead of a retrieval. Its rows
  are the artefact itself, kept as its table, and make no parts. Each check
  reads every row and leaves one report over the artefact, with one
  `sh:result` per FALSE row. Each such row raises its own issue, linked to the
  item (`gsnaug:linksTo`). `PullRequest_Export` of CHG-01 on Ledgerline is
  generated this way, by the query `RQ-RSC-four_eyes_ledgerline_pull_requests`.
- `four-eyes-ledgerline` is control CHG-01 on Ledgerline
  (`RSC.2025.G1.1.Ledgerline.CHG01`). `files/scripts/Run-AllExports.ps1`
  retrieves. Five queries check each pull request of `PullRequest_Export` (a
  reviewer, a reviewer other than the creator, a required reviewer's vote, a
  successful merge, a work item), tagged Test of Effectiveness. The design
  side retrieves the branch policies and checks them with three queries,
  tagged Design & Implementation.

## Reports and the augmentation rules

- A report is one `sh:ValidationReport` per check that ran over an artefact or
  a part: `prov:wasGeneratedBy` the mechanism, `prov:used` the artefact or
  part, `sh:conforms`, `prov:generatedAtTime`, and one `sh:result` per failed
  item. A mechanism that examined no item leaves no report.
- A tester's review of a manual mechanism (`assurance/audits.json`) is written
  the same way, over the artefact or over each part that a solution refers to.
  A part that several artefacts share is one artefact, so its review reaches
  every claim that rests on it. Nobody sets a solution's truth value by hand.
- Then the rules run, by group (`vendor/ontogsn/augmentation/registry.csv` of the Hub).
  `revise_issue_challenges`: a revise issue against a goal or solution becomes
  a true goal that challenges it. `resolve_issue_defeats`: a resolve issue
  defeats it. `RL-AUG-part_inherits_checkable_with`: a part inherits the checks
  of its artefact. `truth_from_report`: the newest unstruck report of a truth
  check sets `gsn:true` on the solution that refers to the artefact or part.
  One failing report over any artefact that the solution refers to outweighs
  every conforming one. `validity_from_report` does the same for `gsn:valid`.
  `issue_goal`: the goal that an issue becomes takes the issue's description
  as its statement, and the contexts of what it challenges, when it has none.
- The roll-up treats the challenge like any other: the target is in doubt
  until the issue is answered. An issue is a request, not a status. It is never
  written as `gsn:inDoubt`.

## What the built case holds

- In `assurance/built/assurance-case.js`, the claim carries its owners, the
  defeater its issue, and the artefact its mechanisms with their queries and
  reports.
- Where a solution refers to the parts of an artefact, the first part carries
  the entry of the whole artefact (`wholes`), with the mechanisms of the
  artefact and the reports of every part.
- The Audit pane draws the case (`panes/audit/`).
