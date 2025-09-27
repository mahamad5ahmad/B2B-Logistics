from rest_framework import permissions
from .models import Profile


class IsProfileOwner(permissions.BasePermission):
    """
    Custom permission to only allow owners of an object to edit it.
    """
    def has_object_permission(self, request, view, obj):
        # Check if the user is the owner
        if hasattr(obj, 'created_by'):
            return obj.created_by.user == request.user
        return False


class IsCompanyMember(permissions.BasePermission):
    """
    Custom permission to only allow company members to access.
    """
    def has_permission(self, request, view):
        try:
            profile = Profile.objects.get(user=request.user)
            return not profile.is_blocked and profile.company == request.company
        except Profile.DoesNotExist:
            return False


class IsAdminOrOperator(permissions.BasePermission):
    """
    Custom permission for admin or operator roles.
    """
    def has_permission(self, request, view):
        try:
            profile = Profile.objects.get(user=request.user)
            return profile.role in ['admin', 'operator'] and not profile.is_blocked and profile.company == request.company
        except Profile.DoesNotExist:
            return False


class IsAdmin(permissions.BasePermission):
    """
    Custom permission for admin role.
    """
    def has_permission(self, request, view):
        try:
            profile = Profile.objects.get(user=request.user)
            return profile.role == 'admin' and not profile.is_blocked and profile.company == request.company
        except Profile.DoesNotExist:
            return False