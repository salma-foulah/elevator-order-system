from rest_framework.permissions import BasePermission

from accounts.models import User


class IsPilot(BasePermission):
    message = "Accès réservé aux pilotes."

    def has_permission(self, request, view):
        return (
            request.user.is_authenticated
            and request.user.role == User.Role.PILOT
        )


class IsProduction(BasePermission):
    message = "Accès réservé à la production."

    def has_permission(self, request, view):
        return (
            request.user.is_authenticated
            and request.user.role == User.Role.PRODUCTION
        )


class IsPilotOrProduction(BasePermission):
    message = "Accès réservé aux pilotes ou à la production."

    def has_permission(self, request, view):
        return (
            request.user.is_authenticated
            and request.user.role in [
                User.Role.PILOT,
                User.Role.PRODUCTION,
            ]
        )
    
class IsSeller(BasePermission):
    """
    Only authenticated sellers can create sales orders.
    """

    message = "Seuls les vendeurs sont autorisés à créer une commande."

    def has_permission(self, request, view):
        return (
            request.user.is_authenticated
            and request.user.role == "SELLER"
        )
    
