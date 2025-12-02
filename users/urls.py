# users/urls.py
from django.urls import path
from .views import (
    EmpleadoBeneficiosView, 
    GenerarQRView, 
    UploadNominaView, 
    GuardValidateQRView, 
    AdminDashboardView,
    SucursalListView,
    AdminEmployeeListView # <--- NUEVO IMPORT
)

urlpatterns = [
    # Rutas Empleado
    path('empleado/beneficios/', EmpleadoBeneficiosView.as_view(), name='empleado-beneficios'),
    path('empleado/qr/generate/', GenerarQRView.as_view(), name='generar-qr'),

    # Rutas Admin
    path('admin/nomina/upload/', UploadNominaView.as_view(), name='upload-nomina'),
    path('admin/dashboard/stats/', AdminDashboardView.as_view(), name='admin-dashboard-stats'),
    path('admin/empleados/list/', AdminEmployeeListView.as_view(), name='admin-empleados-list'), # <--- NUEVA RUTA
    
    # Utilidades
    path('sucursales/', SucursalListView.as_view(), name='listar-sucursales'),

    # Rutas Guardia
    path('guard/validate_qr/', GuardValidateQRView.as_view(), name='guard-validate-qr'),
]