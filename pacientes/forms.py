import re

from django import forms
from django.utils import timezone

from .models import Paciente


class PacienteForm(forms.ModelForm):
    class Meta:
        model = Paciente
        fields = ["nombre", "apellidos", "fecha_nacimiento", "telefono", "correo"]
        labels = {"fecha_nacimiento": "Fecha de nacimiento", "telefono": "Teléfono"}
        widgets = {"fecha_nacimiento": forms.DateInput(format="%Y-%m-%d", attrs={"type": "date"})}

    def clean_fecha_nacimiento(self):
        fecha = self.cleaned_data["fecha_nacimiento"]
        if fecha > timezone.localdate():
            raise forms.ValidationError("La fecha de nacimiento debe ser hoy o anterior.")
        return fecha

    def clean_telefono(self):
        telefono = self.cleaned_data["telefono"]
        if not re.fullmatch(r"\+?[0-9 ()-]+", telefono) or not 7 <= sum(c.isdigit() for c in telefono) <= 15:
            raise forms.ValidationError("Ingresa un teléfono con entre 7 y 15 dígitos.")
        return telefono
