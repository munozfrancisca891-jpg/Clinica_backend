import re
import unicodedata
from datetime import date, timedelta

from django import forms
from django.utils import timezone

from .models import Paciente

MAX_PALABRAS = {"nombre": 5, "apellidos": 6}
MAX_CARACTERES_POR_PALABRA = 30
EDAD_MAXIMA = 120


def primera_fecha_permitida(hoy):
    # Una persona de 120 años sigue dentro del límite hasta su próximo cumpleaños.
    anio = hoy.year - EDAD_MAXIMA - 1
    try:
        limite = hoy.replace(year=anio)
    except ValueError:
        limite = date(anio, 2, 28)
    return limite + timedelta(days=1)


class PacienteForm(forms.ModelForm):
    telefono = forms.RegexField(
        label="Teléfono",
        strip=False,
        regex=r"\A[0-9]{9}\Z",
        widget=forms.TextInput(attrs={
            "type": "tel",
            "inputmode": "numeric",
            "pattern": "[0-9]{9}",
            "placeholder": "Ej. 965183440",
            "title": "Ingresa 9 dígitos sin +56 ni espacios.",
        }),
        error_messages={"invalid": "Ingresa 9 dígitos sin +56 ni espacios."},
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        hoy = timezone.localdate()
        fecha = self.fields["fecha_nacimiento"]
        fecha.widget.attrs.update(min=primera_fecha_permitida(hoy).isoformat(), max=hoy.isoformat())
        for campo, maximo in MAX_PALABRAS.items():
            self.fields[campo].widget.attrs.update({
                "data-palabras": maximo,
                "data-largo": MAX_CARACTERES_POR_PALABRA,
            })
            self.fields[campo].help_text = (
                f"Hasta {maximo} palabras de {MAX_CARACTERES_POR_PALABRA} caracteres cada una."
            )
        self.fields["telefono"].help_text = "9 dígitos, sin +56 ni espacios."
        self.fields["correo"].help_text = "Ejemplo: nombre@dominio.cl"
        fecha.help_text = f"Desde {primera_fecha_permitida(hoy):%d/%m/%Y} hasta hoy."
        telefono = self.initial.get("telefono", "")
        compacto = re.sub(r"[ ()-]", "", telefono)
        if re.fullmatch(r"(?:\+56)?[0-9]{9}", compacto):
            self.initial["telefono"] = compacto.removeprefix("+56")

    class Meta:
        model = Paciente
        fields = ["nombre", "apellidos", "fecha_nacimiento", "telefono", "correo"]
        labels = {"fecha_nacimiento": "Fecha de nacimiento", "telefono": "Teléfono"}
        widgets = {"fecha_nacimiento": forms.DateInput(format="%Y-%m-%d", attrs={"type": "date"})}

    def clean_telefono(self):
        telefono = self.cleaned_data["telefono"]
        if len(set(telefono)) == 1:
            raise forms.ValidationError("El teléfono no puede tener los 9 dígitos iguales.")
        return telefono

    def clean_correo(self):
        correo = self.cleaned_data["correo"]
        usuario, dominio = correo.rsplit("@", 1)
        extension = dominio.split(".")[-1]
        if len(usuario) > 64 or "." not in dominio or len(extension) < 2 or not extension.isalpha():
            raise forms.ValidationError("Ingresa un correo completo, por ejemplo nombre@dominio.cl.")
        return correo

    def clean_fecha_nacimiento(self):
        fecha = self.cleaned_data["fecha_nacimiento"]
        hoy = timezone.localdate()
        if fecha < primera_fecha_permitida(hoy):
            raise forms.ValidationError(f"La edad máxima permitida es de {EDAD_MAXIMA} años.")
        if fecha > hoy:
            raise forms.ValidationError("La fecha de nacimiento debe ser hoy o anterior.")
        return fecha

    def _limpiar_nombre(self, campo):
        valor = unicodedata.normalize("NFC", self.cleaned_data[campo])
        maximo = MAX_PALABRAS[campo]
        palabras = valor.split()
        if len(palabras) > maximo:
            raise forms.ValidationError(f"Ingresa como máximo {maximo} palabras.")
        if any(len(palabra) > MAX_CARACTERES_POR_PALABRA for palabra in palabras):
            raise forms.ValidationError(
                f"Cada palabra puede tener hasta {MAX_CARACTERES_POR_PALABRA} caracteres."
            )
        partes = re.split(r"[ ’'-]", valor)
        if not all(parte.isalpha() for parte in partes):
            raise forms.ValidationError("Usa letras y separa los nombres con espacios, guiones o apóstrofes.")
        if sum(map(len, partes)) < 2:
            raise forms.ValidationError("Ingresa al menos dos letras.")
        if re.search(r"(.)\1{3,}", valor.casefold()):
            raise forms.ValidationError("Revisa el texto: hay cuatro o más letras iguales seguidas.")
        return valor

    def clean_nombre(self):
        return self._limpiar_nombre("nombre")

    def clean_apellidos(self):
        return self._limpiar_nombre("apellidos")

