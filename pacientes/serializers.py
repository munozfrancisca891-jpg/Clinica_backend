from rest_framework import serializers

from .forms import PacienteForm
from .models import Paciente


class PacienteSerializer(serializers.ModelSerializer):
    telefono = serializers.CharField(trim_whitespace=False, max_length=9)

    class Meta:
        model = Paciente
        fields = ["id", *PacienteForm.Meta.fields]
        read_only_fields = ["id"]

    def validate(self, datos):
        # El formulario y la API deben aceptar las mismas fichas.
        formulario = PacienteForm(data=datos, instance=self.instance)
        if not formulario.is_valid():
            raise serializers.ValidationError(formulario.errors)
        return formulario.cleaned_data
