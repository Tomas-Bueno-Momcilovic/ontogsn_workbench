# Comments of the SPARQL queries of the example

The SPARQL files of the example (`*.rq`) contain no comments. This file keeps
the comments that they held until 2026-11-10 in the Assurance Case Hub, one
section per file, grouped by folder.

Each block gives the original line numbers and the code line that followed the
comment, so you can find the place in the current file. A comment that stood
at the end of a code line names that code line. A command in a comment is the
command of the Hub at that time: `tools/builder/README.md` gives the current
commands.

When you add or change a query, write its explanation here, not in the query.

The load and play reads under `process/` are copies of reads of the Hub
(`world/process/` there). `docs/QUERY-COMMENTS.md` of the Hub holds their
notes.

## `data/examples/rsc/assurance/connections/`

### `data/examples/rsc/assurance/connections/RQ-RSC-batch_runs_incident_closed.rq`

Lines 1-3, before `PREFIX ops: <https://w3id.org/OntoGSN/example/n-financials/operations#>`:

```text
# Each failed month-end close of Ledgerline in 2025 has an incident ticket
# that was closed. A run that succeeded passes. One row per run; ?outcome
# is the verdict.
```

### `data/examples/rsc/assurance/connections/RQ-RSC-batch_runs_loads.rq`

Lines 1-3, before `PREFIX ops: <https://w3id.org/OntoGSN/example/n-financials/operations#>`:

```text
# The month-end closes of Ledgerline in 2025: one row per run, with its date,
# its status and the incident ticket of a failed run. Each run is one part
# of the artefact.
```

### `data/examples/rsc/assurance/connections/RQ-RSC-context_summaries_audit_matrix.rq`

Lines 1-4, before `PREFIX nf: <https://w3id.org/OntoGSN/example/n-financials/nf#>`:

```text
# Context RSC.<cycle>.C1.1 (RSC <cycle> description and metadata): the
# matrix of software versus controls for the cycle, with completeness as the
# value: the share of the control's procedures for the software that are
# grounded by at least one file, written "grounded / procedures".
```

### `data/examples/rsc/assurance/connections/RQ-RSC-context_summaries_audits.rq`

Lines 1-6, before `PREFIX nf: <https://w3id.org/OntoGSN/example/n-financials/nf#>`:

```text
# Context C1.1.RSC (Summary of all RSC cycles): the RSC audit statements per
# year, status and reviewer. Before the audit, a Compliance Officer reviews
# each procedure's evidence in the GRC tool and records the status on the
# statement (nf:Status, nf:validatedBy). One row per year, status and
# reviewer, with the number of statements and of procedures, and the members
# of the external audit team, who review everything and form the opinion.
```

### `data/examples/rsc/assurance/connections/RQ-RSC-context_summaries_control.rq`

Lines 1-5, before `PREFIX nf: <https://w3id.org/OntoGSN/example/n-financials/nf#>`:

```text
# Context <a>.<cy>.C1.1.<ct>.<control> (<control> requirement description and
# metadata): the control's title and id, its nf:description, and what it
# can be grounded by (nf:canBeGroundedBy), one row each: first the
# documents behind its design and implementation, then the system reports
# behind its test of effectiveness.
```

### `data/examples/rsc/assurance/connections/RQ-RSC-context_summaries_controls.rq`

Lines 1-2, before `PREFIX nf: <https://w3id.org/OntoGSN/example/n-financials/nf#>`:

```text
# Context C1.RSC (RSC description and metadata): every nf:Control, one row
# per control with its id, its title and its area.
```

### `data/examples/rsc/assurance/connections/RQ-RSC-context_summaries_issues.rq`

Lines 1-3, before `PREFIX nf: <https://w3id.org/OntoGSN/example/n-financials/nf#>`:

```text
# Context <a>.<cy>.C1.1.0 (Summary of all issues and responses): every issue
# raised in the RSC audit, what it was raised against, who raised it, the
# response, who made it, and the compliance officer who accepted it.
```

### `data/examples/rsc/assurance/connections/RQ-RSC-context_summaries_software_controls.rq`

Lines 1-5, before `PREFIX nf: <https://w3id.org/OntoGSN/example/n-financials/nf#>`:

```text
# Context <a>.<cy>.C1.1.<s>.2.<software> (Summary of all controls relevant to
# <software>): one row per control a procedure for the software implements,
# with its title, its area, the tests its procedures are for, and how many
# files ground them. Every row also carries ?control_ids, the ids of all the
# software's controls, which name the artefact.
```

### `data/examples/rsc/assurance/connections/RQ-RSC-context_summaries_software_products.rq`

Lines 1-2, before `PREFIX nf: <https://w3id.org/OntoGSN/example/n-financials/nf#>`:

```text
# Context <a>.C1 ([Organization]'s IT system description): every
# nf:SoftwareProduct, one row per product with its label and its owner.
```

### `data/examples/rsc/assurance/connections/RQ-RSC-context_summaries_software.rq`

Lines 1-2, before `PREFIX nf: <https://w3id.org/OntoGSN/example/n-financials/nf#>`:

```text
# Context <a>.<cy>.C1.1.<s>.1.<software> (<software> description and metadata): the
# software's description, which is the artefact's title; no table.
```

### `data/examples/rsc/assurance/connections/RQ-RSC-four_eyes_ledgerline_branch_policies.rq`

Lines 1-3, before `PREFIX ado:  <https://w3id.org/OntoGSN/example/n-financials/ado#>`:

```text
# The branch policies of ledgerline/main, one line per policy: whether it is
# enabled and blocking, and its main settings. The branch is the part of the
# design evidence of control CHG-01 on Ledgerline.
```

### `data/examples/rsc/assurance/connections/RQ-RSC-four_eyes_ledgerline_build_policy.rq`

Lines 1-3, before `PREFIX ado:  <https://w3id.org/OntoGSN/example/n-financials/ado#>`:

```text
# Build validation: ledgerline/main has an enabled, blocking "Build" policy
# tied to a build definition, so nothing merges without a passing build. One
# row per branch; ?outcome is the verdict.
```

### `data/examples/rsc/assurance/connections/RQ-RSC-four_eyes_ledgerline_has_reviewer.rq`

Lines 1-2, before `PREFIX ado:  <https://w3id.org/OntoGSN/example/n-financials/ado#>`:

```text
# Each completed pull request had at least one reviewer
# (ado:numReviewers > 0). One row per pull request; ?outcome is the verdict.
```

### `data/examples/rsc/assurance/connections/RQ-RSC-four_eyes_ledgerline_merged.rq`

Lines 1-4, before `PREFIX ado:  <https://w3id.org/OntoGSN/example/n-financials/ado#>`:

```text
# Each completed pull request reached main through a merge that succeeded,
# with its source, target and resulting commits. A change on main without
# such a merge did not go through a pull request. One row per pull request;
# ?outcome is the verdict.
```

### `data/examples/rsc/assurance/connections/RQ-RSC-four_eyes_ledgerline_other_reviewer.rq`

Lines 1-2, before `PREFIX ado:  <https://w3id.org/OntoGSN/example/n-financials/ado#>`:

```text
# Each completed pull request was reviewed by someone other than its creator:
# the four-eyes principle. One row per pull request; ?outcome is the verdict.
```

### `data/examples/rsc/assurance/connections/RQ-RSC-four_eyes_ledgerline_pull_requests.rq`

Lines 1-5, before `PREFIX ado:  <https://w3id.org/OntoGSN/example/n-financials/ado#>`:

```text
# PullRequest_Export: the pull requests completed into ledgerline/main in
# 2025, one row each with its number, title, date, creator and number of
# reviewers. The rows are one artefact, the test-of-effectiveness evidence of
# control CHG-01 on Ledgerline. The checks read every row. The query reads
# the Azure DevOps ontology (kg/ado).
```

### `data/examples/rsc/assurance/connections/RQ-RSC-four_eyes_ledgerline_required_vote.rq`

Lines 1-3, before `PREFIX ado:  <https://w3id.org/OntoGSN/example/n-financials/ado#>`:

```text
# Each completed pull request carries a vote by a required reviewer: one the
# required-reviewers policy added. One row per pull request; ?outcome is the
# verdict.
```

### `data/examples/rsc/assurance/connections/RQ-RSC-four_eyes_ledgerline_reviewer_policy.rq`

Lines 1-3, before `PREFIX ado:  <https://w3id.org/OntoGSN/example/n-financials/ado#>`:

```text
# ledgerline/main has an enabled, blocking "Minimum number of reviewers"
# policy with at least one approver, and the creator's own vote does not
# count. One row per branch; ?outcome is the verdict.
```

### `data/examples/rsc/assurance/connections/RQ-RSC-four_eyes_ledgerline_vote_reset.rq`

Lines 1-4, before `PREFIX ado:  <https://w3id.org/OntoGSN/example/n-financials/ado#>`:

```text
# Fresh approvals: the "Minimum number of reviewers" policy of
# ledgerline/main resets the votes when new changes are pushed, so an
# approval always covers the code that is merged. One row per branch;
# ?outcome is the verdict.
```

### `data/examples/rsc/assurance/connections/RQ-RSC-four_eyes_ledgerline_work_item.rq`

Lines 1-2, before `PREFIX ado:  <https://w3id.org/OntoGSN/example/n-financials/ado#>`:

```text
# Each completed pull request is linked to a work item: the change request or
# the bug it implements. One row per pull request; ?outcome is the verdict.
```

### `data/examples/rsc/assurance/connections/RQ-RSC-ownership_fetch.rq`

Lines 1-6, before `PREFIX nf: <https://w3id.org/OntoGSN/example/n-financials/nf#>`:

```text
# Rule 1.1, the facts: who is responsible for each procedure.
#
# Run against the knowledge graph (python hub.py connect --fetch ownership);
# the result is saved as connections/ownership.facts.ttl. The person is typed
# prov:Agent here because gsnaug:ownedBy points at an agent, and the
# augmentation's shapes check that.
```

### `data/examples/rsc/assurance/connections/RL-RSC-ownership.rq`

Lines 1-8, before `PREFIX gsn:    <https://w3id.org/OntoGSN/ontology#>`:

```text
# Rule 1.1: for each nf:Procedure that is the basis of a gsn:Goal, if the
# procedure nf:hasResponsiblePerson a person, then the goal
# gsnaug:ownedBy that person.
#
# Runs at build time over the case joined with connections/ownership.facts.ttl.
# The join point is the data reference the instantiation wrote for the
# hidden placeholder "procedure": every claim bound to a procedure carries
# hub:dataItem <procedure>.
```

### `data/examples/rsc/assurance/connections/RQ-RSC-policy_excerpts_parts.rq`

Lines 1-6, before `PREFIX nf: <https://w3id.org/OntoGSN/example/n-financials/nf#>`:

```text
# The excerpts of the Software Development Policy (nf:File_678c4cbe)
# that the design of control CHG-02 on Ledgerline rests on: each
# nf:Excerpt of the file, with its label and the checksum of its text.
# Each excerpt is one part of the policy's artefact. This query is no
# mechanism: the ontology says what the file is made of, and the query
# only lists it.
```

### `data/examples/rsc/assurance/connections/RQ-RSC-privileged_access_accounts.rq`

Lines 1-4, before `PREFIX idm: <https://w3id.org/OntoGSN/example/n-financials/identity#>`:

```text
# PrivilegedAccount_Export: every idm:PrivilegedAccount on Gatekeep, one row
# each with its name, kind and owner. The rows are one artefact, the
# test-of-effectiveness evidence of control IAM-02 on Gatekeep. The checks
# read every row.
```

### `data/examples/rsc/assurance/connections/RQ-RSC-privileged_access_approved.rq`

Lines 1-3, before `PREFIX idm: <https://w3id.org/OntoGSN/example/n-financials/identity#>`:

```text
# Each privileged account of Gatekeep is on the approved privileged access
# list (idm:listedIn an idm:ApprovedList). One row per account; ?outcome
# is the verdict.
```

### `data/examples/rsc/assurance/connections/RQ-RSC-privileged_access_named_owner.rq`

Lines 1-3, before `PREFIX idm: <https://w3id.org/OntoGSN/example/n-financials/identity#>`:

```text
# Each privileged account of Gatekeep has a named owner who answers for it
# (idm:accountOwner an idm:Identity). One row per account; ?outcome is the
# verdict.
```

### `data/examples/rsc/assurance/connections/RQ-RSC-requirements_fetch.rq`

Lines 1-3, before `PREFIX reg:  <https://w3id.org/OntoGSN/example/n-financials/regulation#>`:

```text
# The items of BAIT and MaRisk, with their reference number, their text and
# their regulation, and every DORA item each one links to, with the same.
# Run against the regulation ontology (kg/regulation) alone.
```

### `data/examples/rsc/assurance/connections/RL-RSC-requirements.rq`

Lines 1-12, before `PREFIX gsn:    <https://w3id.org/OntoGSN/ontology#>`:

```text
# For every control claim whose data references name regulation items, one
# context that gathers them: "The regulation items that require <control> on
# <software>". The context refers to one artefact part per item, never to a
# whole regulation: each BAIT or MaRisk item the claim's references name, and
# each DORA item one of them links to. A part is part of its regulation
# (REQ-BAIT, REQ-MaRisk, REQ-DORA), an artefact the map does not draw. The
# regulation's hub:position orders the parts under the context: BAIT, MaRisk,
# then DORA, each by its reference number.
#
# One context per claim. A part is shared by every context that refers to
# it. An issue goal carries the claim's data references too; it is an
# objection, and gets no context.
```

Line 50, before `?cref a gsn:InstantiationDataReference ;`:

```text
# The control and the software the claim is about, for its words.
```

Lines 59-61, before `{ ?ref reg:hasRefNum ?anyNum . BIND ( ?ref AS ?item ) }`:

```text
# The item a part stands for: the referenced item itself, or a DORA item
# it links to. The left branch names ?ref itself: a BIND alone would see
# ?ref unbound inside its group, and bind ?item to nothing.
```

Lines 59-60 of the version of 4a9220a, before `BIND ( IF(BOUND(?en) && BOUND(?de), CONCAT(STR(?en), "

", STR(?de)), STR(?ptext)) AS ?snip )`:

```text
# The snippet is the item's text as the regulation ontology has it: the
# English text, then the German one where it has both.
```


## `data/examples/rsc/assurance/instantiation/`

### `data/examples/rsc/assurance/instantiation/RQ-RSC-rsc_controls.rq`

Lines 1-8, before `PREFIX rdf:   <http://www.w3.org/1999/02/22-rdf-syntax-ns#>`:

```text
# The controls per audited year: what the control claims <a>.<cy>.G1.1.<s>.<ct> are made
# from (one claim per control under each software).
#
# A control (nf:Control) is one implemented by a procedure that has an
# audit statement of that year referring to nf:RSCAudit. The title
# rides along as ?control_name. The result is the artefact RSC:Ev.controls,
# which the data reference RSC:IDR.controls on each strategy <a>.<cy>.S1.1.<s> refers
# to (instantiation/rsc.json, "references").
```

### `data/examples/rsc/assurance/instantiation/RQ-RSC-rsc_rows.rq`

Lines 1-29, before `PREFIX rdf:   <http://www.w3.org/1999/02/22-rdf-syntax-ns#>`:

```text
# The rows that instantiate the audit pattern for the RSC audit
# (instantiation/rsc.json, pattern process/audit-pattern.ttl).
#
# One row per (control, software, test, file or none, year), joined on the
# procedure that implements the control, with the issue raised against the
# procedure (and, for an issue about one file, that file) and its response:
#
#   nf:Control   nf:implementedBy  nf:Procedure ;
#                  nf:facilitates    ?area .
#   nf:Procedure nf:facilitates    nf:auditType ;          # the test
#                  nf:controls       ?software ;
#                  nf:groundedBy     nf:File .               # optional
#   rdf:Statement  rdf:subject         nf:Procedure ;
#                  nf:refersTo       nf:RSCAudit ;
#                  nf:hasYear        ?cycle .
#   nf:Issue     nf:raisedAgainst  nf:Procedure ;          # optional
#                  nf:targetKind     nf:Claim | nf:EvidenceItem | nf:SupportLink ;
#                  nf:concernsFile   nf:File .               # for an item or a link
#   nf:Response  nf:responds       nf:Issue .
#
# `issue_target` maps the kind of target to the pattern element the issue
# goal challenges: the control claim, its solution, or the reified link
# between them (the spec's "challengers"). The `<name>_creator`,
# `<name>_created` and `<name>_path` columns ride along for the artefacts.
#
# Run it against the knowledge graph and save the SPARQL JSON results as
# instantiation/rsc.rows.json, or let the hub do it:
#   python hub.py --root examples/rsc instantiate --fetch
#
```

Lines 62-65, before `OPTIONAL { ?control nf:requiredBy ?policy . ?policy a nf:Policy ;`:

```text
# The regulation items the control answers: those that require the
# internal policy the control answers (nf:Control nf:requiredBy
# nf:Policy nf:requiredBy ?requirement). Only their IRIs: the
# regulation is an ontology of its own, and the case joins the two.
```

Lines 82-83, before `OPTIONAL { ?evidence nf:hasChecksum ?evidence_checksum . }`:

```text
# Where the file is kept (an audit file exchange, a repository), and the
# SHA-256 of a real file of the example: a change to it can be found.
```

Lines 91-92, before `OPTIONAL {`:

```text
# The issue raised against the procedure: about the claim as a whole, or
# about one file (the solution, or the support it gives the claim).
```

### `data/examples/rsc/assurance/instantiation/RQ-RSC-rsc_software.rq`

Lines 1-8, before `PREFIX rdf:   <http://www.w3.org/1999/02/22-rdf-syntax-ns#>`:

```text
# The audited software: what the software claims <a>.<cy>.G1.1.<s> are made from (one
# claim per software and cycle).
#
# Per audited year, every system a procedure with an RSC audit statement of
# that year controls, with its
# label and the number of those procedures. The result is the
# artefact RSC:Ev.software, which the data reference RSC:IDR.software on
# each cycle claim <a>.<cy>.G1.1 refers to (instantiation/rsc.json, "references").
```

### `data/examples/rsc/assurance/instantiation/RQ-RSC-rsc_years.rq`

Lines 1-8, before `PREFIX rdf:   <http://www.w3.org/1999/02/22-rdf-syntax-ns#>`:

```text
# The audited cycles: what the cycle claims <a>.<cy>.G1.1 are made from (one claim
# per year).
#
# A year is the nf:hasYear of an audit statement about a procedure, and
# the audit the statement refers to is nf:RSCAudit. One row per year.
# The result is the artefact RSC:Ev.cycles, which the data reference
# RSC:IDR.cycles on the strategy <a>.S1 refers to (instantiation/rsc.json,
# "references").
```
