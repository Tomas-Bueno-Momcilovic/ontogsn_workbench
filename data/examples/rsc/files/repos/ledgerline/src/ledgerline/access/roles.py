"""Ledgerline: the role and permission concept, in code.

This file is part of a fictional example. N Financials and every name in it
are invented.

Control IAM-01 grants access rights by these roles; control IAM-03
recertifies against them; control IAM-02 watches the privileged ones. The
Access Rights Policy (POL-ACCESS 3.0, section 3) requires that no person
holds two conflicting permissions: SOD_CONFLICTS below is that rule.

A change to this file is a change to the role concept. It needs a pull
request that a second person approves (CHG-01), and the owner of
Ledgerline, Mara Lindqvist, approves its work item.
"""

from __future__ import annotations

from enum import Enum


class Permission(str, Enum):
    VIEW_CONTRACTS = "view_contracts"
    EDIT_CONTRACTS = "edit_contracts"
    POST_ENTRIES = "post_entries"
    CHANGE_MASTER_DATA = "change_master_data"
    APPROVE_PAYMENT_PLAN = "approve_payment_plan"
    RUN_MONTH_END = "run_month_end"
    ADMINISTER_USERS = "administer_users"


P = Permission

#: The roles of Ledgerline and the permissions each one grants.
ROLES: dict[str, frozenset[Permission]] = {
    "contract_clerk": frozenset({P.VIEW_CONTRACTS, P.EDIT_CONTRACTS}),
    "accountant": frozenset({P.VIEW_CONTRACTS, P.POST_ENTRIES}),
    "master_data_officer": frozenset({P.VIEW_CONTRACTS, P.CHANGE_MASTER_DATA}),
    "finance_team_lead": frozenset({P.VIEW_CONTRACTS, P.APPROVE_PAYMENT_PLAN}),
    "operations": frozenset({P.RUN_MONTH_END}),
    "ledgerline_admin": frozenset({P.ADMINISTER_USERS}),
}

#: Roles with privileged access (Privileged Access Standard, STD-PRIVILEGED 1.4).
PRIVILEGED_ROLES = frozenset({"ledgerline_admin"})

#: Rights that are recertified every six months (Recertification procedure 1.2).
CRITICAL_PERMISSIONS = frozenset({P.POST_ENTRIES, P.CHANGE_MASTER_DATA, P.ADMINISTER_USERS})

#: Segregation of duties: no person may hold both permissions of a pair.
SOD_CONFLICTS: tuple[tuple[Permission, Permission], ...] = (
    (P.POST_ENTRIES, P.CHANGE_MASTER_DATA),
    (P.EDIT_CONTRACTS, P.APPROVE_PAYMENT_PLAN),
    (P.ADMINISTER_USERS, P.POST_ENTRIES),
)


class SegregationOfDutiesError(ValueError):
    """A set of roles that would give one person two conflicting permissions."""


def permissions_of(roles: set[str]) -> frozenset[Permission]:
    """Every permission the roles grant together."""
    unknown = set(roles) - set(ROLES)
    if unknown:
        raise KeyError("unknown role(s): %s" % ", ".join(sorted(unknown)))
    granted: set[Permission] = set()
    for role in roles:
        granted |= ROLES[role]
    return frozenset(granted)


def conflicts(roles: set[str]) -> list[tuple[Permission, Permission]]:
    """The pairs of SOD_CONFLICTS that the roles would grant together."""
    granted = permissions_of(roles)
    return [(a, b) for a, b in SOD_CONFLICTS if a in granted and b in granted]


def check_assignment(current: set[str], added: str) -> set[str]:
    """The roles of a person after `added` is assigned, or an error when the
    result breaks the segregation of duties. Gatekeep calls this before it
    provisions a role."""
    after = set(current) | {added}
    found = conflicts(after)
    if found:
        raise SegregationOfDutiesError(
            "role %s would grant %s" % (added, "; ".join("%s and %s" % (a.value, b.value) for a, b in found)))
    return after


def can(roles: set[str], permission: Permission) -> bool:
    """Whether a person with these roles may use the permission."""
    return permission in permissions_of(roles)
