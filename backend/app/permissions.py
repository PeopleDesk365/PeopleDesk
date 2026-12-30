"""Account creation policy. Existing-account changes need their own target checks."""

from enum import StrEnum

from app.models import UserRole


class Permission(StrEnum):
    LIST_ROLES = "roles.list"
    CREATE_USER = "users.create"
    ASSIGN_HR_ADMIN = "users.assign_hr_admin"


_COMMON = frozenset({Permission.LIST_ROLES, Permission.CREATE_USER})
ROLE_PERMISSIONS = {
    UserRole.OWNER: _COMMON | {Permission.ASSIGN_HR_ADMIN},
    UserRole.HR_ADMIN: _COMMON,
    UserRole.EMPLOYEE: frozenset(),
}


def permissions_for(actor: UserRole) -> frozenset[Permission]:
    return ROLE_PERMISSIONS.get(actor, frozenset())


def can_assign_role(actor: UserRole, target: UserRole) -> bool:
    """Use the same rule for the dropdown and future create-user requests."""
    granted = permissions_for(actor)
    if Permission.CREATE_USER not in granted:
        return False
    if target == UserRole.HR_ADMIN:
        return Permission.ASSIGN_HR_ADMIN in granted
    return target == UserRole.EMPLOYEE
