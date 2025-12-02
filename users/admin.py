from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from django.contrib.auth.hashers import make_password
from import_export import resources, fields
from import_export.admin import ImportExportModelAdmin
from import_export.widgets import ForeignKeyWidget, DateWidget

from .models import User, Beneficio, EntregaBeneficio, Sucursal, NominaUpload
from .forms import CustomUserCreationForm, CustomUserChangeForm


# ---------------------------
# RESOURCE PARA USER
# ---------------------------
class UserResource(resources.ModelResource):
    class Meta:
        model = User
        import_id_fields = ('rut',)
        fields = (
            'rut', 'username', 'first_name', 'last_name',
            'email', 'cargo', 'rol', 'telefono', 'password'
        )
        skip_unchanged = True
        report_skipped = True

    def before_import_row(self, row, **kwargs):
        if row.get('rut'):
            row['rut'] = row['rut'].replace('.', '').replace('-', '').strip()
            if not row.get('username'):
                row['username'] = row['rut']

        if not row.get('rol'):
            row['rol'] = 'EMPLEADO'

        if not row.get('password') and row.get('rut'):
            row['password'] = row['rut']

        return row

    def before_save_instance(self, instance, using_transactions, dry_run):
        if instance.password and not instance.password.startswith('pbkdf2_'):
            instance.password = make_password(instance.password)
        return instance


# ---------------------------
# ADMIN PERSONALIZADO DE USER
# ---------------------------
@admin.register(User)
class CustomUserAdmin(ImportExportModelAdmin, BaseUserAdmin):
    resource_class = UserResource
    add_form = CustomUserCreationForm
    form = CustomUserChangeForm
    model = User

    list_display = (
        'username', 'rut', 'first_name', 'last_name',
        'email', 'rol', 'cargo', 'telefono', 'is_staff'
    )
    search_fields = ('username', 'rut', 'first_name', 'last_name', 'email')
    list_filter = ('rol', 'is_staff', 'is_active')

    fieldsets = (
        (None, {'fields': ('username', 'password')}),
        ('Información personal', {
            'fields': ('rut', 'first_name', 'last_name', 'email', 'cargo', 'telefono', 'rol')
        }),
        ('Permisos', {
            'fields': (
                'is_staff', 'is_active', 'is_superuser',
                'groups', 'user_permissions'
            )
        }),
        ('Fechas importantes', {'fields': ('last_login', 'date_joined')}),
    )

    add_fieldsets = (
        (None, {
            'classes': ('wide',),
            'fields': (
                'username', 'rut', 'first_name', 'last_name',
                'email', 'cargo', 'telefono', 'rol',
                'password1', 'password2',
                'is_staff', 'is_active'
            )
        }),
    )

    ordering = ('username',)


# -----------------------------------
# BENEFICIOS Y ENTREGAS
# -----------------------------------

@admin.register(Beneficio)
class BeneficioAdmin(ImportExportModelAdmin):
    list_display = ('nombre', 'fecha_vigencia', 'creado_en', 'actualizado_en')
    search_fields = ('nombre',)


@admin.register(EntregaBeneficio)
class EntregaBeneficioAdmin(ImportExportModelAdmin):
    list_display = ('empleado', 'beneficio', 'estado', 'fecha_asignacion', 'fecha_entrega', 'qr_code')
    list_filter = ('estado', 'beneficio__nombre')
    search_fields = ('empleado__rut', 'empleado__first_name', 'beneficio__nombre')

    def fecha_asignacion(self, obj):
        # Retorna la fecha de generación de QR si existe, si no "Pendiente"
        return obj.fecha_generacion_qr or "Pendiente"
    fecha_asignacion.short_description = "Fecha Asignación"

# ---------------------------
# SUCURSAL + NOMINA
# ---------------------------
@admin.register(Sucursal)
class SucursalAdmin(admin.ModelAdmin):
    list_display = ('id', 'nombre')
    search_fields = ('nombre',)


@admin.register(NominaUpload)
class NominaUploadAdmin(admin.ModelAdmin):
    list_display = ('archivo', 'sucursal')  # Quitamos fecha_subida
