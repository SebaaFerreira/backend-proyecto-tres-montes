# users/models.py
from django.db import models
from django.contrib.auth.models import AbstractUser
from django.utils import timezone

class Sucursal(models.Model):
    nombre = models.CharField(max_length=100, unique=True)
    def __str__(self): return self.nombre

class User(AbstractUser):
    ROL_ADMIN = 'ADMIN'
    ROL_EMPLEADO = 'EMPLEADO'
    ROL_GUARDIA = 'GUARDIA'
    ROL_CHOICES = [
        (ROL_ADMIN, 'Administrador'),
        (ROL_EMPLEADO, 'Empleado'),
        (ROL_GUARDIA, 'Guardia'),
    ]

    rol = models.CharField(max_length=10, choices=ROL_CHOICES, default=ROL_EMPLEADO)
    rut = models.CharField(max_length=12, unique=True, null=True, blank=True)
    cargo = models.CharField(max_length=100, null=True, blank=True)
    telefono = models.CharField(max_length=15, null=True, blank=True)
    
    # NUEVO CAMPO: TIPO DE CONTRATO
    tipo_contrato = models.CharField(max_length=50, null=True, blank=True, default='Indefinido') 
    
    sucursal = models.ForeignKey(Sucursal, on_delete=models.SET_NULL, null=True, blank=True)
    
    creado_en = models.DateTimeField(auto_now_add=True)
    actualizado_en = models.DateTimeField(auto_now=True)
    email = models.EmailField(unique=True, null=True, blank=True, default='sin_email@ejemplo.com')

    def __str__(self):
        return f"{self.rut or self.username} ({self.get_rol_display()})"

# ... (El resto: NominaUpload, Beneficio, EntregaBeneficio quedan IGUAL)
class NominaUpload(models.Model):
    archivo = models.FileField(upload_to='nominas/')
    sucursal = models.ForeignKey('Sucursal', on_delete=models.CASCADE)
    fecha_subida = models.DateTimeField(auto_now_add=True)
    cargado_por = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)
    total_registros = models.IntegerField(default=0)
    procesado = models.BooleanField(default=False)
    mensaje = models.TextField(null=True, blank=True)
    def __str__(self): return f"Nomina {self.fecha_subida} - {self.sucursal}"

class Beneficio(models.Model):
    nombre = models.CharField(max_length=200)
    descripcion = models.TextField(blank=True, null=True)
    fecha_vigencia = models.DateField(blank=True, null=True)
    creado_en = models.DateTimeField(auto_now_add=True)
    actualizado_en = models.DateTimeField(auto_now=True)
    def __str__(self): return self.nombre

class EntregaBeneficio(models.Model):
    ESTADO_PENDIENTE = 'pendiente'
    ESTADO_ENTREGADO = 'entregado'
    ESTADOS = [(ESTADO_PENDIENTE, 'Pendiente'), (ESTADO_ENTREGADO, 'Entregado')]
    empleado = models.ForeignKey(User, on_delete=models.CASCADE)
    beneficio = models.ForeignKey(Beneficio, on_delete=models.CASCADE)
    estado = models.CharField(max_length=20, choices=ESTADOS, default=ESTADO_PENDIENTE)
    fecha_entrega = models.DateTimeField(null=True, blank=True)
    qr_code = models.CharField(max_length=255, null=True, blank=True)
    fecha_generacion_qr = models.DateTimeField(null=True, blank=True)
    caja_id = models.CharField(max_length=50, null=True, blank=True)
    
    def marcar_entregado(self, caja_id=None):
        self.estado = self.ESTADO_ENTREGADO
        self.fecha_entrega = timezone.now()
        if caja_id: self.caja_id = caja_id
        self.save()
    class Meta: ordering = ['-fecha_generacion_qr']
    def __str__(self): return f"{self.empleado} - {self.beneficio}"