# RSC: a public example of an OntoGSN assurance case

This example is inspired by a real software audit. All names of the organization, software, people, controls and files are fictional. Any similarity to real names is accidental.

The example is a complete assurance case in OntoGSN, the GSN ontology. It shows the final state of a successful audit: the yearly "Regulatory Software Controls" (RSC) audit of N Financials, cycle 2025. N Financials is a fictional large company in the financial industry that offers a wide variety of services. It is subject to regulation such as BAIT in Germany. The audit raised three issues, and each one was answered by a response that was accepted. Every claim of the case is satisfied.

The facts behind the case come from five separate domain ontologies: the organization and its audit, Azure DevOps, the regulation, the identity platform and IT operations. No ontology imports another, and no query reads two of them. Only the assurance case joins them.

This folder holds the whole example. The builder of the OntoGSN Workbench builds the case (`tools/builder/`), and the pages of the Workbench draw it. The auditing process and its runner are in the Assurance Case Hub. The builder reads them from a clone of the Hub (`tools/builder/README.md`). One command runs the checks of the case again (see "Running the checks again").

## What the case contains

| Part | Count | What it is |
| --- | --- | --- |
| Software systems | 3 | Ledgerline (contract ledger), Quillmark (contract documents), Gatekeep (identity and access management) |
| Controls | 6 | IAM-01 Granting accounts and access rights, IAM-02 Accounts with privileged access, IAM-03 Periodic recertification of accounts and rights, CHG-01 Building, testing and approving changes, CHG-02 Emergency changes, OPS-01 Automated batch processing |
| Control claims | 10 | One per control and system that the control covers |
| Requirements | 49 | 11 BAIT and MaRisk items that the controls answer, and 38 DORA items that cover the same requirements. Each control claim has one context of its items. The context refers to one artefact part per item, and each part is part of its regulation (BAIT, MaRisk or DORA) |
| Evidence tags | 2 | Design & Implementation, Test of Effectiveness, with 1 to 3 solutions per tag on each claim |
| People | 20 | 5 Process/Software Owners, 7 Developers, 4 Compliance Officers, 4 external Auditors |
| Files | 23 | 13 design and implementation files that exist in this folder (6 policies, 7 code and configuration files; see "The design files"), and 10 exports and records named by the test-of-effectiveness evidence. Each is an artefact with its creator, date, location and storage |
| Artefact parts | 69 | Of the evidence: 1 branch (Azure DevOps), 12 month-end batch runs (Ledgerline), 7 excerpts of the Software Development Policy, each with a report from each check. Of the requirements: the 49 regulation items above. Each part is an artefact in its own right |
| Generated exports | 2 | PullRequest_Export (the 10 pull requests of CHG-01 on Ledgerline) and PrivilegedAccount_Export (the 4 privileged accounts of Gatekeep). A query generates each one as a table. Each check reads every row and writes one report over the export, and each row it answers FALSE for raises its own issue |
| Automated mechanisms | 19 | 11 for control CHG-01 on Ledgerline (the Azure DevOps export script, 1 generation query, 1 retrieval query, 8 check queries), 3 for the privileged accounts of Gatekeep (1 generation query, 2 check queries), 2 for the batch runs of Ledgerline, and 3 queries that make the instantiation selections. The context summaries add one generation query each |
| Manual mechanisms | 7 | Manual review of the policy text, of the code and configuration, of samples of the access records and of samples of the change and job records, and of each issue and its response (compliance officers). Manual check of the recertification sign-offs, one per system (the system's owner) |
| Resolved issues | 3 | One against a claim (CHG-01 on Ledgerline), one against a solution (the Quillmark recertification), one against the link between a claim and its solution (the Ledgerline batch-run export) |

The mechanisms belong to the organization's roles. The external auditors review everything either way and form the audit opinion. In the case, they raised two of the issues.

## The domain ontologies

Each ontology is a folder under `kg/`, with its schema (the TBox) and its data (the ABox). The schemas of `nf`, `ado` and `regulation` copy the local names of the knowledge graph of a real audit. So that audit's queries run here with their prefixes changed. Terms that the source schema does not have are marked "added for the example".

| Folder | Prefix | Schema | Data | Read by |
| --- | --- | --- | --- | --- |
| [kg/nf/](kg/nf/) | `nf:` | The organization and its audit: audits and their yearly statements about procedures, controls, software, files, people, departments, internal policies, issues and responses | N Financials: 20 people, 3 systems, 6 controls, 20 procedures, 23 files, the statements of the GRC tool, 3 issues and responses. Each internal policy names the regulation item that requires it, by its IRI only | the instantiation, `ownership`, `context-summaries` |
| [kg/ado/](kg/ado/) | `ado:` | Azure DevOps, as an export of its REST API writes it: projects, repositories, branches, branch policies and their types, pull requests, votes, merges, commits, build definitions. Work items are added for the example | The project Core Systems with the repository `ledgerline`: its branch policies, and the pull requests of 2025 with their votes, merges, commits and work items. Modelled on one real record; every name, id, hash and address is invented | `four-eyes-ledgerline` |
| [kg/regulation/](kg/regulation/) | `reg:` | Regulations and their items, with text, reference number and structure, and the links between items of different regulations | BAIT, MaRisk and DORA, which are public, copied as they are with the links between them. Left out: notes written by people, characteristics, and every link to an organization's documents | `requirements` |
| [kg/identity/](kg/identity/) | `idm:` | Managed systems, privileged accounts, their owners, approved lists (invented) | The privileged accounts of Gatekeep | `privileged-access` |
| [kg/operations/](kg/operations/) | `ops:` | Systems, batch jobs, runs, incident tickets (invented) | The month-end closes of Ledgerline in 2025 | `batch-runs` |

## The design files

The design and implementation evidence of every control claim is a real file under [files/](files/). The policies are Markdown documents in the audit file exchange. The code and configuration files are in the Azure DevOps repositories of the systems. Each one is an `nf:File` in the `nf` ontology with its path, the folder it is kept in, and its checksum: the SHA-256 of its text with LF line endings. The instantiation carries the path, the storage and the checksum onto the artefact (`hub:location`, `gsnaug:storedIn`, `schema:sha256`).

| File | What it is | Claims it grounds |
| --- | --- | --- |
| [files/policies/access-rights-policy-v3.md](files/policies/access-rights-policy-v3.md) | Access Rights Policy | IAM-01, IAM-02 and IAM-03 on Ledgerline, IAM-01 on Gatekeep |
| [files/policies/privileged-access-standard.md](files/policies/privileged-access-standard.md) | Privileged Access Standard | IAM-02 on Ledgerline and Gatekeep |
| [files/policies/recertification-procedure.md](files/policies/recertification-procedure.md) | Recertification Procedure | IAM-03 on Ledgerline and Quillmark |
| [files/policies/software-development-policy.md](files/policies/software-development-policy.md) | Software Development Policy | CHG-01 on Ledgerline and Quillmark, CHG-02 on Ledgerline |
| [files/policies/emergency-change-runbook.md](files/policies/emergency-change-runbook.md) | Emergency Change Runbook | CHG-02 on Ledgerline |
| [files/policies/batch-operations-handbook.md](files/policies/batch-operations-handbook.md) | Batch Operations Handbook | OPS-01 on Ledgerline |
| [files/repos/ledgerline/src/ledgerline/access/roles.py](files/repos/ledgerline/src/ledgerline/access/roles.py) | The role and permission concept of Ledgerline, with its segregation-of-duties rules | IAM-01 on Ledgerline |
| [files/repos/ledgerline/.azuredevops/branch-policies.json](files/repos/ledgerline/.azuredevops/branch-policies.json) | The branch policies of `ledgerline/main`, as code; the same settings as the Azure DevOps ontology | CHG-01 on Ledgerline |
| [files/repos/ledgerline/jobs/nightly-posting.yaml](files/repos/ledgerline/jobs/nightly-posting.yaml) | The nightly posting job, and the incident it opens when it fails | OPS-01 on Ledgerline |
| [files/repos/gatekeep-config/provisioning-workflow.yaml](files/repos/gatekeep-config/provisioning-workflow.yaml) | The approval workflow for accounts and access rights | IAM-01 on Gatekeep |
| [files/repos/gatekeep-config/privileged-roles.yaml](files/repos/gatekeep-config/privileged-roles.yaml) | The privileged roles, their limits and session recording | IAM-02 on Gatekeep |
| [files/repos/gatekeep-config/recertification-campaigns.yaml](files/repos/gatekeep-config/recertification-campaigns.yaml) | The yearly and half-yearly recertification campaigns | IAM-03 on Ledgerline and Quillmark |
| [files/repos/ledgerline/jobs/month-end-close.yaml](files/repos/ledgerline/jobs/month-end-close.yaml) | The month-end close, and the incident it opens when it fails | OPS-01 on Ledgerline |

The policies are checked by "Manual review of the policy text against the control", and the code and configuration by "Manual review of the code and configuration against the policy". The checksum records the version that was reviewed.

A change of a design file shows in its checksum. For example, if someone sets `creatorVoteCounts` to `true` in `branch-policies.json`, or removes a pair from `SOD_CONFLICTS` in `roles.py`, the file no longer matches its checksum. A walk over the case starts from such a file and lists the elements that rest on it (the queries of `process/impact/` of the Hub). The change impact analysis of the Hub reads a change through the domain ontologies, and not from the files (`tools/eval_cia.py`, `process/impact/cia/cia.json` there). One of its scenarios changes the text of excerpt 1.2 of the Software Development Policy in the `nf` ontology. The excerpt then has another checksum than the one that the audit read. The analysis lists what the next audit cycle has to address.

## How the case is made

The case is built, not written by hand. Each step reads files in this folder.

1. The root of the case is [assurance/argument/rsc-assurance-case.ttl](assurance/argument/rsc-assurance-case.ttl). It holds the top goal, its context and the strategy over the audits.
2. The audit argument is an instance of the software control auditing pattern, [process/audit-pattern.ttl](process/audit-pattern.ttl). The spec `assurance/instantiation/rsc.json` says which class of the `nf` ontology fills each placeholder of the pattern. Its query `RQ-RSC-rsc_rows.rq` returns one row per combination of values. Each control claim also gets one data reference per regulation item its control answers.
3. The connections under `assurance/connections/` add what GSN leaves out. Each one reads one ontology, which its spec names as its `"endpoint"`:
   - `ownership` makes the system owner the owner of each control claim (`nf`).
   - `context-summaries` gives each context an artefact that holds the result of one query (`nf`). Most of these artefacts hold a table. The controls artefact of each system takes the control ids as its label (`"title": "{control+}"`). The artefact of a system's description holds no table (`"layout": "none"`): its label is the description, `RSC:Ev.Software.<system>`.
   - `requirements` gives each control claim one context of the regulation items behind it, `C-REQ-<claim id>` (`regulation`). The context refers to one artefact part per item: the BAIT and MaRisk items, then the DORA items they link to. Each part holds the item's text as its snippet: the English text, then the German one where the ontology has both. Each part is part of its regulation (`REQ-BAIT`, `REQ-MaRisk`, `REQ-DORA`). The rule joins through the data references that the instantiation wrote.
   - `four-eyes-ledgerline`, `privileged-access` and `batch-runs` attach automated mechanisms to the evidence and run them (`ado`, `identity`, `operations`).
   - In `batch-runs`, each month-end run of Ledgerline is a part, and each check records a report for each part it examined.
   - In `four-eyes-ledgerline` and `privileged-access`, the items are no parts. A query generates one artefact that holds one row per item: `PullRequest_Export` (the pull requests of CHG-01 on Ledgerline) and `PrivilegedAccount_Export` (the privileged accounts of IAM-02 on Gatekeep). Each check reads every row and writes one report over the artefact. Each item that a check answers FALSE for raises its own issue, which names the item.
   - `policy-excerpts` makes the existing design solution of CHG-02 on Ledgerline refer to one part per excerpt of the Software Development Policy that the control rests on (`nf:Excerpt`), in place of the policy file. The `nf` ontology records that each excerpt is part of the file, and a query lists them. That query is no mechanism. Its check is a Python program, `policy-excerpts.unchanged.py`. For each excerpt, it looks for the recorded text, word for word, in the policy file. It also makes sure that the text still has its recorded checksum. If you change the policy file where an excerpt stands, the check answers FALSE for that excerpt after the next `connect --fetch`, and the solution is no longer true (`nf`). Each excerpt names the control that it supports (`nf:supportsControl`): the CHG-02 solution refers to excerpts 2.1 and 7.1, and the CHG-01 solution on the same file refers to the other five.
   - `emergency-changes` makes CHG-02 on Ledgerline the worked example of automated evidence (`ado`). The design solution refers to one part per branch policy of `ledgerline/main` that the control rests on, in place of the runbook file. The effectiveness solution refers to one part per pull request with the tag `emergency` that was completed into `ledgerline/main` in 2025, beside the exported list. A query generates the content of that list, and the manual sample review requires it. One check asks that a member of the group Emergency Change Approvers closed the work item of each emergency pull request afterwards. A SPARQL query lists the parts, and each check is a SPARQL query that answers per part. The PowerShell scripts under `files/scripts/` are the exports that the retrieval mechanisms name.
4. The manual mechanisms are declared in [assurance/argument/manual-mechanisms.ttl](assurance/argument/manual-mechanisms.ttl). The reviews of them are in `assurance/audits.json`. The build turns each review into a report.
5. The rules of the OntoGSN Augmentation set the truth of each solution from the newest reports on its artefacts. One failing report outweighs any conforming one. The roll-up then decides the status of each claim.

## Running the checks again

The checks of control CHG-01 on Ledgerline are SPARQL queries over the Azure DevOps ontology. One command, from the root of the Workbench, runs every automated check again, records the new reports and builds the example again. The Workbench needs a clone of the Hub (`tools/builder/README.md`):

```bash
python tools/builder/example.py connect --fetch
```

To see a change move up the argument, edit [kg/ado/ado-data.ttl](kg/ado/ado-data.ttl). For example, make pull request 1427 reviewed only by its creator (`ado:reviewedBy ado:Person_PriyaNatarajan`). Run the command. The report over that pull request fails, a revise issue challenges the claim, and the claim and the goals above it become not satisfied. Undo the edit and run the command again to return to the final state.

Each call writes new reports, with new ids and dates. `git checkout -- data/examples` brings the committed files back.

## The audit as a run of the auditing process

The same audit can run through the auditing process of the Hub, box by box. The run starts from the uninstantiated pattern and ends
with the audit's case. Three steps take it there, and a fourth writes each
snapshot for the builder. Run them from the root of the Workbench. The verb
`run` gives its arguments to the runner of the clone of the Hub:

```bash
python tools/builder/example.py run new 2025 --namespace https://w3id.org/OntoGSN/example/n-financials/audit-domain/2025#
python tools/builder/example.py run load 2025
python tools/builder/example.py run play 2025
python tools/builder/example.py export 2025 --all
```

1. `load` enters the facts of the run's domain through the data entry: the
   audit, the software, the tests, the regulation items, the controls with
   the items they answer, the people, the procedures, the stores, the files
   and the manual mechanisms. [process/load.json](process/load.json) lists
   one read per ontology. The regulation items reach the controls through
   the loader, never through one query. Each entry keeps the IRI of the
   fact it came from.
2. `play` acts out the audit: every evidence item through the three checks,
   the three issues where their raisers found them (I-1 at the compliance
   officer's check, I-2 and I-3 at the auditor's), and the responses that
   answer them. [process/play.json](process/play.json) names the reads, the
   order of the boxes, the values of each box and the arrow of each choice. The
   new branch policy of Ledgerline exists only after response R-2, so it
   enters the run after Revise Controls. After each phase the run keeps a
   snapshot of its graph.
3. `export` writes each snapshot as the files of a case, under the root of
   this case, into `assurance/runs/2025/exports/`. Git ignores that folder.
   The builder adds the connections and draws a folder:
   `python tools/builder/example.py draw FOLDER --out FOLDER`.

The run makes its own ids for some elements. A context has the audit and the
cycle in its id, and a response goal has the keys of the issue it answers.
The claims, the strategies and the solutions have the ids of this case.

`python tools/builder/impacts.py` then records the change impact analysis of
the Hub over the run: each of its six scenarios once, with one target around
the control CHG-01 on Ledgerline. It writes one file per scenario into
`assurance/impact/`: the question, the change, the impact and the work of the
next audit cycle. [process/impact/example.json](process/impact/example.json)
names the targets and the data of the domain.

## Folder layout

| Path | What it is | Written by |
| --- | --- | --- |
| `kg/<name>/<name>.ttl`, `kg/<name>/<name>-data.ttl` | The schema and the data of each domain ontology | by hand, once from a script; the regulation data copied once from the source knowledge graph |
| `files/` | The design and implementation files: policies, code and configuration | by hand; after a deliberate change, update the file's `nf:hasChecksum` in `kg/nf/nf-data.ttl` and fetch the instantiation again |
| `process/audit-pattern.ttl` | A copy of the audit pattern of the Hub, with the same namespace | by hand (copy) |
| `process/load.json`, `process/play.json`, `process/load/`, `process/play/` | The load spec and the play spec of the run, with their reads | by hand |
| `process/impact/` | The spec of the change impact analysis of the example, and the facts that the analysis adds to the domain | by hand |
| `assurance/argument/` | The root of the case, and the manual mechanisms | by hand |
| `assurance/instantiation/` | The spec of the instantiation with its queries and rows, and three label files: the words of the files, issues and responses, which the play of the run reads too | the spec, the queries and the labels by hand; the rows by `tools/builder/example.py` |
| `assurance/connections/`, `assurance/audits.json`, `assurance/built/` | The connection specs with their queries, facts and results, the reviews of the manual mechanisms and the built case | the specs and queries by hand; the rest by `tools/builder/example.py` |
| `assurance/runs/<run>/` | The run of the auditing process: its graph, its log and its snapshots | `tools/builder/example.py run` |
| `assurance/impact/` | One file per scenario of the change impact analysis | `tools/builder/impacts.py` |
| `registry.csv`, `QUERY-COMMENTS.md` | One row for each query of this folder, and the notes on the queries | by hand |

## How to build it again

Run these commands from the root of the OntoGSN Workbench, with a clone of the Hub next to it. Each spec names its ontology folder as its endpoint, so the fetch needs no server.

```bash
python tools/builder/example.py instantiate --fetch    # the rows and the selections, then a build
python tools/builder/example.py connect --fetch        # the facts and the mechanism results, then a build
python tools/builder/example.py build --check          # the build alone, with SHACL
```

To record a review of a manual mechanism, open a review run first, then give one verdict per mechanism:

```bash
python tools/builder/example.py audit run --by "Clara Engström"
python tools/builder/example.py audit review M-manual-policy-read ok --by "Mateo Ruiz" --note "..."
```

The build reads the latest review run only. To remove a review run that a later run made out of date, name its timestamp (the `ts` of the run in `assurance/audits.json`):

```bash
python tools/builder/example.py audit drop-run TIMESTAMP
```

After a change to a file of this folder that the builder reads (the argument, the pattern, a domain ontology or a design file), build the example again and commit the build. The selftest of the builder compares the committed build with a new one.

## Next steps: the interactive demo

The example is the base for an interactive demo. It will have two instantiation scenarios and two reasoning use cases. The checks above are the first part of "Reasoning 1". The rest is not built yet. The demo needs pages of the Workbench.

| Demo part | What it shows | Starts from |
| --- | --- | --- |
| Instantiation 1: over an existing domain ontology | The template is instantiated in one go from the `nf` ontology, through the spec and its queries | `kg/nf/`, and `assurance/instantiation/rsc.json` |
| Instantiation 2: point by point | The user instantiates the template element by element and enters each value | the runner of the auditing process of the Hub and its data entry (`tools/ac/runner.py` there) |
| Reasoning 1: propagation | The internal validity or the truth of a solution moves up the argument when a check or a review changes (the rules of the groups `truth_from_report` and `validity_from_report`, OntoGSN's `RL-GSN-solution_propagation_true` and `RL-GSN-solution_propagation_false`, the roll-up) | `connect --fetch` over an edited ontology, and the manual reviews |
| Reasoning 2: middleware | The case links facts of separate ontologies: the requirement (`regulation`), the control and its owner (`nf`), and the evidence (`ado`) meet only in the case | the connections of the example |
| Change impact of a changed file | The demo finds the design files whose content no longer matches their checksum, and shows the change impact of each one. It also shows the six scenarios of the change impact analysis, from their recorded files | `files/`, `schema:sha256` on the artefacts, the queries in `process/impact/` of the Hub, and `assurance/impact/` |
| Directory and Azure DevOps identities | A person in `nf` and an identity in `ado` share an e-mail address. A check that every approver is a developer, and not the control owner, would join the two through the case | `nf:email`, `ado:uniqueName` |
| Audit questions | An audit question that a regulation item requires, and the evidence that can ground it, as the bridge from a requirement to the files that answer it | `nf:Question`, `nf:canBeGroundedBy` |
