from django.urls import path

from . import api

urlpatterns = [
    path("token/", api.IniciarSesionAPI.as_view(), name="api_token"),
    path("salir/", api.CerrarSesionAPI.as_view(), name="api_salir"),
    path("pacientes/", api.ListaPacientesAPI.as_view(), name="api_pacientes"),
    path("pacientes/<int:pk>/", api.DetallePacienteAPI.as_view(), name="api_paciente"),
]
