import re
import unicodedata

from django import forms
from django.utils import timezone

from .models import Paciente


class PacienteForm(forms.ModelForm):
    telefono = forms.RegexField(
        label="Teléfono",
        regex=r"\A[0-9]{9}\Z",
        widget=forms.TextInput(attrs={
            "type": "tel",
            "inputmode": "numeric",
            "maxlength": "9",
            "pattern": "[0-9]{9}",
            "placeholder": "Ej. 965183440",
            "title": "Ingresa 9 dígitos sin +56 ni espacios.",
        }),
        error_messages={"invalid": "Ingresa 9 dígitos sin +56 ni espacios."},
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        telefono = self.initial.get("telefono", "")
        compacto = re.sub(r"[ ()-]", "", telefono)
        if re.fullmatch(r"(?:\+56)?[0-9]{9}", compacto):
            self.initial["telefono"] = compacto.removeprefix("+56")

    class Meta:
        model = Paciente
        fields = ["nombre", "apellidos", "fecha_nacimiento", "telefono", "correo"]
        labels = {"fecha_nacimiento": "Fecha de nacimiento", "telefono": "Teléfono"}
        widgets = {"fecha_nacimiento": forms.DateInput(format="%Y-%m-%d", attrs={"type": "date"})}

    def clean_fecha_nacimiento(self):
        fecha = self.cleaned_data["fecha_nacimiento"]
        if fecha.year < 1000:
            raise forms.ValidationError("Ingresa una fecha compatible con MySQL desde el año 1000.")
        if fecha > timezone.localdate():
            raise forms.ValidationError("La fecha de nacimiento debe ser hoy o anterior.")
        return fecha

    def _limpiar_nombre(self, campo):
        valor = unicodedata.normalize("NFC", self.cleaned_data[campo])
        partes = re.split(r"[ ’'-]", valor)
        if not all(parte.isalpha() for parte in partes):
            raise forms.ValidationError("Usa letras y separa los nombres con espacios, guiones o apóstrofes.")
        if sum(map(len, partes)) < 2:
            raise forms.ValidationError("Ingresa al menos dos letras.")
        return valor

    def clean_nombre(self):
        return self._limpiar_nombre("nombre")

    def clean_apellidos(self):
        return self._limpiar_nombre("apellidos")

