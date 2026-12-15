from django.views.decorators.cache import never_cache
from django.utils.decorators import method_decorator
from rest_framework import generics, status
from rest_framework.authtoken.views import ObtainAuthToken
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import Paciente
from .serializers import PacienteSerializer


@method_decorator(never_cache, name="dispatch")
class IniciarSesionAPI(ObtainAuthToken):
    # Las credenciales de usuario y contraseña permiten obtener el primer token.
    authentication_classes = []


class CerrarSesionAPI(APIView):
    def post(self, request):
        request.auth.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


class ListaPacientesAPI(generics.ListCreateAPIView):
    queryset = Paciente.objects.order_by("apellidos", "nombre", "pk")
    serializer_class = PacienteSerializer


class DetallePacienteAPI(generics.RetrieveUpdateDestroyAPIView):
    queryset = Paciente.objects.all()
    serializer_class = PacienteSerializer
    http_method_names = ["get", "put", "delete", "head", "options"]
