# users/views.py
import uuid
import openpyxl
from datetime import timedelta
from django.utils import timezone
from django.core.mail import EmailMessage
from django.conf import settings
from django.db import transaction
from django.contrib.auth import get_user_model
from django.db.models import Q

from rest_framework import status, generics
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.permissions import IsAuthenticated
from rest_framework.parsers import MultiPartParser, FormParser

from .models import EntregaBeneficio, NominaUpload, Sucursal, Beneficio
from .serializers import EntregaBeneficioSerializer
from core.permissions import IsEmpleado, IsGuardia, IsAdministrador

User = get_user_model()

# ... (Vistas de Empleado y QR siguen igual, las incluyo para que copies todo junto) ...

class EmpleadoBeneficiosView(generics.GenericAPIView):
    permission_classes = [IsAuthenticated, IsEmpleado]
    serializer_class = EntregaBeneficioSerializer
    def get(self, request, *args, **kwargs):
        user = request.user
        pendientes = self.serializer_class(EntregaBeneficio.objects.filter(empleado=user, estado='pendiente').select_related('beneficio'), many=True).data
        historial = self.serializer_class(EntregaBeneficio.objects.filter(empleado=user, estado='entregado').select_related('beneficio'), many=True).data
        return Response({"beneficios_pendientes": pendientes, "historial_entregados": historial})

class GenerarQRView(APIView):
    permission_classes = [IsAuthenticated, IsEmpleado]
    def post(self, request, *args, **kwargs):
        user = request.user
        beneficio = EntregaBeneficio.objects.filter(empleado=user, estado='pendiente').first()
        if not beneficio: return Response({"detail": "No tienes beneficios pendientes."}, status=404)
        qr_value = str(uuid.uuid4())
        beneficio.qr_code = qr_value
        beneficio.fecha_generacion_qr = timezone.now()
        beneficio.save()
        return Response({"qr_code": qr_value, "beneficio_id": beneficio.id, "generado_en": beneficio.fecha_generacion_qr, "validez_minutos": 5}, status=200)

# ---------------------------------------------------------
# 3. SUBIR NÓMINA (LÓGICA CONTRATOS) 🚨
# ---------------------------------------------------------
# users/views.py (Copia y reemplaza solo la clase UploadNominaView)

# users/views.py (Reemplaza solo la clase UploadNominaView)

class UploadNominaView(APIView):
    permission_classes = [IsAuthenticated, IsAdministrador]
    parser_classes = [MultiPartParser, FormParser]

    def post(self, request, *args, **kwargs):
        file = request.FILES.get('file')
        sucursal_id = request.data.get('sucursal_id')

        if not file or not sucursal_id:
            return Response({"error": "Falta archivo o sucursal_id"}, status=status.HTTP_400_BAD_REQUEST)

        try:
            suc = Sucursal.objects.get(id=sucursal_id)
        except Sucursal.DoesNotExist:
            return Response({"error": "Sucursal no existe"}, status=status.HTTP_400_BAD_REQUEST)

        nomina = NominaUpload.objects.create(sucursal=suc, archivo=file, cargado_por=request.user)

        try:
            wb = openpyxl.load_workbook(nomina.archivo.path, read_only=True)
            ws = wb.active
        except Exception:
            return Response({"error": "Archivo inválido"}, status=status.HTTP_400_BAD_REQUEST)

        # Leer headers
        headers_row = next(ws.iter_rows(min_row=1, max_row=1))
        headers = [str(c.value).strip().lower() for c in headers_row if c.value is not None]
        col_idx = {h: i for i, h in enumerate(headers)}
        
        if 'rut' not in col_idx and 'username' not in col_idx:
            return Response({"error": "Faltan columnas requeridas (rut/username)."}, status=status.HTTP_400_BAD_REQUEST)

        total = created = updated = beneficios_asignados = 0
        ruts_procesados = [] 
        desactivados = 0
        errors = []

        with transaction.atomic():
            for row in ws.iter_rows(min_row=2):
                total += 1
                try:
                    def get_val(k): return str(row[col_idx[k]].value).strip() if k in col_idx and row[col_idx[k]].value else ''
                    
                    rut = get_val('rut')
                    username = get_val('username') or rut or f"user_{total}_{uuid.uuid4().hex[:4]}"
                    if not rut: continue 

                    ruts_procesados.append(rut)

                    user = User.objects.filter(rut=rut).first()
                    if not user: user = User.objects.filter(username=username).first()

                    # Detectar tipo contrato
                    raw_contrato = get_val('tipo_contrato') 
                    tipo_contrato = raw_contrato if raw_contrato else 'Indefinido'

                    user_data = {
                        'first_name': get_val('first_name'),
                        'last_name': get_val('last_name'),
                        'cargo': get_val('cargo'),
                        'telefono': get_val('telefono'),
                        'sucursal': suc,
                        'rol': get_val('rol').upper() or User.ROL_EMPLEADO,
                        'rut': rut,
                        'tipo_contrato': tipo_contrato,
                        'is_active': True 
                    }
                    if get_val('email'): user_data['email'] = get_val('email')

                    if user:
                        for k, v in user_data.items(): setattr(user, k, v)
                        user.save()
                        updated += 1
                    else:
                        pwd = rut or "Tresmontes123"
                        user = User.objects.create_user(username=username, password=pwd, **user_data)
                        created += 1
                    
                    # --- LÓGICA DE BENEFICIO EXCLUYENTE ---
                    if user.rol == User.ROL_EMPLEADO:
                        # 1. Identificar cuál le corresponde y cuál NO
                        nombre_caja_correcta = "Caja Alimentos Contrato Indefinido"
                        nombre_caja_incorrecta = "Caja Alimentos Plazo Fijo"

                        if "plazo fijo" in tipo_contrato.lower():
                            nombre_caja_correcta = "Caja Alimentos Plazo Fijo"
                            nombre_caja_incorrecta = "Caja Alimentos Contrato Indefinido"
                        
                        # 2. Obtener/Crear los objetos Beneficio
                        ben_correcto, _ = Beneficio.objects.get_or_create(nombre=nombre_caja_correcta)
                        ben_incorrecto, _ = Beneficio.objects.get_or_create(nombre=nombre_caja_incorrecta)

                        # 3. LIMPIEZA: Si tiene la caja INCORRECTA pendiente, la borramos
                        EntregaBeneficio.objects.filter(
                            empleado=user,
                            beneficio=ben_incorrecto,
                            estado=EntregaBeneficio.ESTADO_PENDIENTE
                        ).delete()

                        # 4. ASIGNACIÓN: Si no tiene la correcta (ni pendiente ni entregada), se la damos
                        # Nota: Si ya retiró la correcta este mes, no le damos otra.
                        if not EntregaBeneficio.objects.filter(empleado=user, beneficio=ben_correcto).exists():
                            EntregaBeneficio.objects.create(
                                empleado=user, beneficio=ben_correcto, estado=EntregaBeneficio.ESTADO_PENDIENTE
                            )
                            beneficios_asignados += 1

                except Exception as e:
                    errors.append(f"Fila {row_idx + 2}: {str(e)}")
            
            # Desactivar empleados que no vinieron en la nómina
            empleados_a_desactivar = User.objects.filter(
                rol=User.ROL_EMPLEADO, is_active=True
            ).exclude(rut__in=ruts_procesados)
            desactivados = empleados_a_desactivar.count()
            empleados_a_desactivar.update(is_active=False)

        nomina.total_registros = total
        nomina.procesado = True
        nomina.mensaje = f"C:{created}, A:{updated}, Off:{desactivados}, Ben:{beneficios_asignados}"
        nomina.save()
        
        return Response({
            "total": total, "creados": created, "actualizados": updated, 
            "desactivados": desactivados, "beneficios_asignados": beneficios_asignados, "errores": errors
        })

# ... (El resto de vistas: GuardValidate, AdminDashboard, SucursalList, AdminEmployeeList siguen igual)
class GuardValidateQRView(APIView):
    permission_classes = [IsAuthenticated, IsGuardia]
    EXPIRATION_MINUTES = 5 
    def post(self, request, *args, **kwargs):
        qr_code = request.data.get('qr_code')
        caja_id = request.data.get('caja_id')
        if not qr_code: return Response({"error": "Falta QR"}, status=400)
        try: entrega = EntregaBeneficio.objects.select_related('empleado', 'beneficio').get(qr_code=qr_code)
        except: return Response({"error": "QR no válido"}, status=404)
        if entrega.estado == 'entregado': return Response({"error": "QR ya utilizado"}, status=400)
        if not entrega.fecha_generacion_qr: return Response({"error": "QR corrupto"}, status=400)
        if timezone.now() > entrega.fecha_generacion_qr + timedelta(minutes=5): return Response({"error": "QR expirado"}, status=400)
        entrega.marcar_entregado(caja_id=caja_id)
        return Response({"ok": True, "empleado": f"{entrega.empleado.first_name} {entrega.empleado.last_name}", "beneficio": entrega.beneficio.nombre, "caja_id": entrega.caja_id})

# users/views.py (Reemplaza solo esta clase)

class AdminDashboardView(APIView):
    permission_classes = [IsAuthenticated, IsAdministrador]

    def get(self, request, *args, **kwargs):
        # 1. Total Empleados ACTIVOS (Ignora a los despedidos)
        total_empleados = User.objects.filter(rol=User.ROL_EMPLEADO, is_active=True).count()
        
        # 2. Filtramos SOLO beneficios de empleados ACTIVOS
        # Esto elimina del conteo las cajas de gente despedida
        beneficios_activos = EntregaBeneficio.objects.filter(
            empleado__is_active=True
        )

        total_entregas = beneficios_activos.count()
        entregados = beneficios_activos.filter(estado=EntregaBeneficio.ESTADO_ENTREGADO).count()
        pendientes = beneficios_activos.filter(estado=EntregaBeneficio.ESTADO_PENDIENTE).count()
        
        # Cálculo de porcentaje basado en la nómina ACTIVA
        porcentaje_entrega = 0
        if total_entregas > 0:
            porcentaje_entrega = int((entregados / total_entregas) * 100)

        return Response({
            "empleados_registrados": total_empleados,
            "beneficios_total": total_entregas,
            "beneficios_entregados": entregados,
            "beneficios_pendientes": pendientes,
            "porcentaje_completado": porcentaje_entrega
        })
class SucursalListView(APIView):
    permission_classes = [IsAuthenticated]
    def get(self, request): return Response(list(Sucursal.objects.all().values('id', 'nombre')))

class AdminEmployeeListView(generics.ListAPIView):
    permission_classes = [IsAuthenticated, IsAdministrador]
    def get(self, request):
        sucursal_id = request.query_params.get('sucursal_id')
        query = request.query_params.get('search', '').lower()
        users = User.objects.filter(rol=User.ROL_EMPLEADO).select_related('sucursal')
        if sucursal_id: users = users.filter(sucursal_id=sucursal_id)
        if query: users = users.filter(Q(first_name__icontains=query) | Q(last_name__icontains=query) | Q(rut__icontains=query))
        data = []
        for u in users:
            b = EntregaBeneficio.objects.filter(empleado=u).first()
            # Añadimos el tipo de contrato y el nombre del beneficio a la lista
            data.append({
                "id": u.id, "rut": u.rut, "nombre": f"{u.first_name} {u.last_name}",
                "cargo": u.cargo, "sucursal": u.sucursal.nombre if u.sucursal else "-", 
                "tipo_contrato": u.tipo_contrato, # NUEVO CAMPO VISIBLE
                "beneficio_asignado": b.beneficio.nombre if b else "Ninguno",
                "estado_beneficio": b.estado if b else "sin asignar"
            })
        return Response(data)