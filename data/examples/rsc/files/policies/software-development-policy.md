# Software Development Policy

| | |
| --- | --- |
| Document | POL-DEV, version 3.0 |
| Owner | Mara Lindqvist, owner of Ledgerline |
| Approved | 2025-01-20, IT steering committee of N Financials |
| Applies to | The in-house development teams of N Financials and every supplier that writes or changes code for it |
| Controls | CHG-01, CHG-02 |
| Requirements | BAIT II.7.9, BAIT II.8.4, BAIT II.8.5, MaRisk AT 7.2 Tz. 3 |

This document is part of a fictional example. N Financials and every name in it are invented. Its text exists only to simulate a real policy.

## 1 Purpose and terms

1.1 N Financials builds its lending, ledger and portal systems with small product teams. This policy sets the common ground rules for how those teams plan, write, review and ship software, so that an auditor can follow every change from the idea to production.

1.2 A change to an IT system occurs when changes are made to its basic configuration (hardware and software).

1.3 Technical changes are changes that are purely technological in nature but have no impact on the business processes depicted.

1.4 Business requirements are requirements for the software product itself. Business requirements include both functional and non-functional requirements.

1.5 Examples of technical changes are an upgrade of a library, a new server certificate, or a refactoring that leaves every screen and every calculation as it was. A new fee rule or a new field on a contract form is a business-functional change. If a team is not sure which kind a change is, the product owner decides.

## 2 Planning a change

2.1 All code changes must be traceable. For every change, there needs to be a change request that contains the relevant requirements in sufficient detail. Business-functional requirements must include test and acceptance criteria. Different rules apply to emergency changes (see below).

2.2 Teams keep their change requests on the team board in Azure DevOps. A change request is ready for work when its product owner moved it to the column "Ready" and it names the person who will accept it.

2.3 A change request that is larger than one sprint is split into smaller ones. Each of them can be released on its own.

## 3 Writing and reviewing code

3.1 Every developer works on a short-lived feature branch and merges it back through a pull request. Nobody pushes directly to the main branch.

3.2 Every pull request needs the approval of at least one reviewer who did not write it. A vote by the author does not count toward this.

3.3 If the author pushes new commits after an approval, the approval is reset, and the reviewer looks at the pull request again.

3.4 Every pull request triggers the build pipeline with the unit tests, the static code analysis and the scan of third-party libraries. A red build blocks the merge.

3.5 Every pull request names the change request it implements, through the link to the work item.

3.6 Reviewers look for correctness, readability and security. The team's review checklist in the repository wiki lists the points.

3.7 Secrets such as passwords and keys never go into the code. They are kept in the key vault of the platform team.

## 4 Approval and acceptance

4.1 Business-functional changes must be approved by a person qualified in the subject matter, usually from the requesting team.

4.2 Purely technical changes can be accepted without consulting the requestor, but this must be confirmed by an independent person at the company ("four eyes" principle).

4.3 The acceptance is recorded on the change request, with the name of the person and the date. A change without a recorded acceptance is not released.

## 5 Protecting the main branch

5.1 The repository settings enforce 3.2 to 3.5 as branch policies on the main branch. A change of these settings is itself a pull request, opened by the product owner and approved by a second person.

5.2 The platform team compares the branch policies of every repository with this policy once a quarter and reports any difference to the product owner.

## 6 Release

6.1 Only the release pipeline deploys to production. The release pipeline takes the build that passed the tests, never a new one.

6.2 Releases happen in the agreed release window, Tuesday to Thursday. The operations team is told one day before.

## 7 Emergency changes

7.1 Emergency changes are implemented outside regular processes. However, there needs to be an indication that this is an "emergency change", its implementation is logged, and they are subsequently approved by an independent person who is automatically notified of the change.

7.2 The Emergency Change Runbook describes the steps. An emergency change is followed by a regular change request within two working days, so that the fix is reviewed and tested like any other change.

## Change history

| Version | Date | Change |
| --- | --- | --- |
| 3.0 | 2025-01-20 | First version as the Software Development Policy. It replaces the Change Management Policy 2.3 |
| 2.3 | 2024-10-07 | Approvals are reset after a new push |
| 2.0 | 2023-09-18 | Pull requests and branch policies replace the change board |
