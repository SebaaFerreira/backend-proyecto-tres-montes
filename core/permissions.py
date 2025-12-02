# core/permissions.py

from rest_framework import permissions

class IsEmpleado(permissions.BasePermission):
    """
    Permiso para permitir el acceso solo a usuarios con rol 'EMPLEADO'.
    """
    def has_permission(self, request, view):
        # Verifica que el usuario esté autenticado Y que su rol sea 'EMPLEADO'
        return bool(request.user and request.user.is_authenticated and request.user.rol == 'EMPLEADO')

class IsGuardia(permissions.BasePermission):
    """
    Permiso para permitir el acceso solo a usuarios con rol 'GUARDIA'.
    """
    def has_permission(self, request, view):
        return bool(request.user and request.user.is_authenticated and request.user.rol == 'GUARDIA')

class IsAdministrador(permissions.BasePermission):
    """
    Permiso para permitir el acceso solo a usuarios con rol 'ADMIN'.
    """
    def has_permission(self, request, view):
        return bool(request.user and request.user.is_authenticated and request.user.rol == 'ADMIN')