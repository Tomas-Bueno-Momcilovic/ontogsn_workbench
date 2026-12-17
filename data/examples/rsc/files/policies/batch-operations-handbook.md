# Batch Operations Handbook

| | |
| --- | --- |
| Document | HB-BATCH, version 3.1 |
| Owner | Felix Haldane, owner of the batch operations process |
| Approved | 2025-03-18, IT steering committee of N Financials |
| Applies to | Every scheduled job of every IT system, batch runs and automatic data transfers included |
| Controls | OPS-01 |
| Requirements | BAIT II.8.1, BAIT II.8.6 |

This document is part of a fictional example. N Financials and every name in it are invented.

## 1 Jobs

1.1 Every scheduled job is defined in the job repository of its system, with its schedule, its owner and what happens when it fails.

1.2 Only the people on the job administrators list of a system may set up or change its jobs. A change to a job definition is a change and follows the Software Development Policy.

## 2 Monitoring

2.1 The job scheduler monitors every run.

2.2 When a run fails, the scheduler retries it as its definition says. When the last retry fails, the scheduler opens an incident ticket and alerts the on-call operator.

2.3 IT operations checks the status of the critical jobs every working morning.

## 3 Incidents

3.1 The on-call operator analyses every failed run, corrects the cause or the data, and runs the job again.

3.2 The incident ticket records the cause, the correction and the run that succeeded, and is closed only after that run.

3.3 A failed month-end run is reported to the owner of the system on the same day.

## Change history

| Version | Date | Change |
| --- | --- | --- |
| 3.1 | 2025-03-18 | A failed month-end run is reported on the same day (3.3) |
| 3.0 | 2024-01-08 | Job definitions are kept in the job repository of each system (1.1) |
