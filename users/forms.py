# users/forms.py
from django import forms
from django.contrib.auth.forms import UserCreationForm, UserChangeForm
from .models import User


class CustomUserCreationForm(UserCreationForm):
    """
    Formulario de creación de usuarios personalizados.
    Incluye los campos adicionales definidos en el modelo User.
    """
    class Meta:
        model = User
        fields = (
            'username',
            'first_name',
            'last_name',
            'rut',
            'email',
            'cargo',
            'telefono',
            'rol',
            'password1',
            'password2',
        )


class CustomUserChangeForm(UserChangeForm):
    """
    Formulario de modificación de usuarios personalizados.
    Incluye los campos adicionales definidos en el modelo User.
    """
    class Meta:
        model = User
        fields = (
            'username',
            'first_name',
            'last_name',
            'rut',
            'email',
            'cargo',
            'telefono',
            'rol',
            'is_active',
            'is_staff',
            'is_superuser',
            'groups',
            'user_permissions',
        )
