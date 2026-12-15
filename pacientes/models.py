from django.conf import settings
from django.contrib.sessions.models import Session
from django.db import models

class Paciente(models.Model):
    nombre = models.CharField(max_length=100)
    apellidos = models.CharField(max_length=120)
    fecha_nacimiento = models.DateField()
    telefono = models.CharField(max_length=20)
    correo = models.EmailField()

    def __str__(self):
        return f"{self.nombre} {self.apellidos}"


class SesionWeb(models.Model):
    usuario = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    sesion = models.OneToOneField(Session, on_delete=models.CASCADE)
    inicio = models.DateTimeField(auto_now_add=True)
