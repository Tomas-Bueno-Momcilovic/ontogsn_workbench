# Privileged Access Standard

| | |
| --- | --- |
| Document | STD-PRIVILEGED, version 1.4 |
| Owner | Ines Carvalho, owner of Gatekeep |
| Approved | 2025-02-10, IT steering committee of N Financials |
| Applies to | Administrator, emergency and system accounts of every IT system |
| Controls | IAM-02 |
| Requirements | BAIT II.6.2, BAIT II.6.7 |

This document is part of a fictional example. N Financials and every name in it are invented.

## 1 Privileged accounts

1.1 A privileged account is an administrator account, an emergency (break-glass) account or a system account.

1.2 Only a small group holds privileged accounts. Each system has at most three administrator accounts and one emergency account.

1.3 Every privileged account has a named owner and is on the approved list of privileged access of its system. The owner of Gatekeep approves the list once a year.

## 2 Use

2.1 An administrator uses the privileged account only for administration, and a personal account for everything else.

2.2 The emergency account is used only in an emergency. Each use is reported to the owner of the system on the same day.

2.3 The default password of a system account is changed when the account is set up, or the account is locked. Passwords of system accounts are kept in the password vault.

## 3 Monitoring

3.1 Gatekeep records every session of a privileged account.

3.2 The owner of the system reviews the records of the sessions every month.

3.3 A temporary switch-off of a security setting, such as logging or debugging in production, is approved by the owner of the system before it is made, and recorded.

## Change history

| Version | Date | Change |
| --- | --- | --- |
| 1.4 | 2025-02-10 | At most three administrator accounts per system (1.2) |
| 1.3 | 2024-05-02 | Monthly review of the session records (3.2) |
