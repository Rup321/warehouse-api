"""Role-based DRF permissions, shared by the accounts and warehouse apps.

Each permission is single-purpose (SRP) and composed into views via
`permission_classes`, so adding a new role/rule later means adding a new
permission class rather than editing existing view logic (OCP).
"""

from rest_framework.permissions import BasePermission

from accounts.models import UserProfile


def role_of(request) -> str | None:
    profile = getattr(request.user, "profile", None)
    return profile.role if profile else None


class IsAdmin(BasePermission):
    message = "Only administrators may perform this action."

    def has_permission(self, request, view) -> bool:
        return bool(request.user and request.user.is_authenticated) and role_of(request) == UserProfile.Role.ADMIN


class IsAuditorOrAdmin(BasePermission):
    message = "Only auditors and administrators may view this resource."

    def has_permission(self, request, view) -> bool:
        return bool(request.user and request.user.is_authenticated) and role_of(request) in (
            UserProfile.Role.ADMIN,
            UserProfile.Role.AUDITOR,
        )


class IsTechnicianOrAdmin(BasePermission):
    message = "Only technicians and administrators may perform this action."

    def has_permission(self, request, view) -> bool:
        return bool(request.user and request.user.is_authenticated) and role_of(request) in (
            UserProfile.Role.ADMIN,
            UserProfile.Role.TECHNICIAN,
        )
