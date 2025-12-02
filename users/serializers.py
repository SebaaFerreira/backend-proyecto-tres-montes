# users/serializers.py
from rest_framework import serializers
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer
from .models import User, EntregaBeneficio, Beneficio

# -------------------------------------
# SERIALIZERS BÁSICOS / DE APOYO
# -------------------------------------

class UserBasicSerializer(serializers.ModelSerializer):
    """
    Serializer ligero para mostrar info básica del empleado en listados.
    """
    class Meta:
        model = User
        fields = ['id', 'username', 'rut', 'first_name', 'last_name']


class BeneficioSerializer(serializers.ModelSerializer):
    class Meta:
        model = Beneficio
        fields = '__all__'


# -------------------------------------
# SERIALIZERS PRINCIPALES
# -------------------------------------

class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = [
            'id',
            'username',
            'email',
            'rut',
            'rol',
            'cargo',
            'telefono',
            'first_name',
            'last_name',
        ]


class EntregaBeneficioSerializer(serializers.ModelSerializer):
    """
    Este serializer anida 'beneficio' y 'empleado'.
    Así el Frontend recibe { beneficio: { nombre: 'Caja' } } en lugar de { beneficio: 1 }.
    """
    beneficio = BeneficioSerializer(read_only=True)
    empleado = UserBasicSerializer(read_only=True)

    # Campos para escritura (si necesitas crear/actualizar enviando solo IDs)
    beneficio_id = serializers.PrimaryKeyRelatedField(
        queryset=Beneficio.objects.all(), source='beneficio', write_only=True
    )
    empleado_id = serializers.PrimaryKeyRelatedField(
        queryset=User.objects.all(), source='empleado', write_only=True
    )

    class Meta:
        model = EntregaBeneficio
        fields = '__all__'


# -------------------------------------
# AUTHENTICATION (LOGIN)
# -------------------------------------

class CustomTokenObtainPairSerializer(TokenObtainPairSerializer):
    """
    Personaliza la respuesta del Login para devolver tokens + datos de usuario (Rol, ID, etc).
    """
    @classmethod
    def get_token(cls, user):
        token = super().get_token(user)

        # Agregar datos al payload del token (encriptado)
        token['rol'] = user.rol
        token['username'] = user.username
        token['rut'] = user.rut
        return token

    def validate(self, attrs):
        # Datos que se devuelven en la respuesta JSON (lo que el frontend lee al loguearse)
        data = super().validate(attrs)
        
        data.update({
            'user_id': self.user.id,
            'username': self.user.username,
            'first_name': self.user.first_name,
            'last_name': self.user.last_name,
            'email': self.user.email,
            'rol': self.user.rol,
            'rut': self.user.rut
        })

        return data