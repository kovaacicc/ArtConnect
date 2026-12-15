from rest_framework.permissions import BasePermission

from users.models import User


class IsAdmin(BasePermission):
    message = "Only administrators can do this."

    def has_permission(self, request, view):
        user = request.user
        return user.is_authenticated and user.role == User.Role.ADMIN
