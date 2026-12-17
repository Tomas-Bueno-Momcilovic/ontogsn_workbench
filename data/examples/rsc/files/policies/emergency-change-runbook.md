# Emergency Change Runbook

| | |
| --- | --- |
| Document | RB-EMERGENCY, version 1.2 |
| Owner | Asha Okonkwo, owner of the emergency change process |
| Approved | 2025-04-14, IT steering committee of N Financials |
| Applies to | A change that cannot wait for the change process, because production is down or at risk |
| Controls | CHG-02 |
| Requirements | BAIT II.8.4, BAIT II.8.5 |

This document is part of a fictional example. N Financials and every name in it are invented.

## 1 When this runbook applies

1.1 Production is down, data is at risk, or a security weakness is being exploited, and the change cannot wait for the change process.

## 2 Steps

2.1 The on-call developer opens an emergency work item and calls the owner of the system, or their deputy.

2.2 The owner approves the emergency change by phone or chat. The approval is recorded on the work item.

2.3 Two people make the change together: the on-call developer and a second developer, who watches every step.

2.4 The change is made on a hotfix branch and merged through a pull request that the second developer approves.

## 3 Afterwards

3.1 Within two working days, the developer documents the change in full on the work item: what was changed, why, how it was tested, and who took part.

3.2 The owner of the system reviews the documentation and closes the work item.

3.3 Every emergency change is reported to the next monthly change review.

## Change history

| Version | Date | Change |
| --- | --- | --- |
| 1.2 | 2025-04-14 | The hotfix is merged through a pull request (2.4) |
