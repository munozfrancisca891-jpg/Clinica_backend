from datetime import timedelta
from unittest.mock import patch

from django.conf import settings
from django.contrib.sessions.models import Session
from django.core.management import call_command
from django.test import Client, TestCase
from django.utils import timezone

from .models import SesionWeb


class AccesoTests(TestCase):
    datos = {"username": "recepcion", "password": "Prueba-local-72398"}

    @classmethod
    def setUpTestData(cls):
        with patch("builtins.input", return_value=cls.datos["username"]), patch(
            "pacientes.management.commands.primer_acceso.getpass",
            return_value=cls.datos["password"],
        ):
            call_command("primer_acceso")

    def test_acceso_directo_y_clave_incorrecta(self):
        for ruta in ("/", "/pacientes/", "/pacientes/nuevo/",
                     "/pacientes/1/editar/", "/pacientes/1/eliminar/"):
            self.assertRedirects(self.client.get(ruta), "/login/?next=" + ruta)
        respuesta = self.client.post("/login/", {**self.datos, "password": "incorrecta"})
        self.assertContains(respuesta, "Revisa tu usuario")
        self.assertFalse(SesionWeb.objects.exists())

    def test_sesion_persistente_y_cierre(self):
        respuesta = self.client.post("/login/", {**self.datos, "next": "/pacientes/"})
        self.assertRedirects(respuesta, "/pacientes/")
        cookie = respuesta.cookies[settings.SESSION_COOKIE_NAME]
        self.assertEqual(int(cookie["max-age"]), 604800)
        registro = SesionWeb.objects.get(sesion_id=cookie.value)
        self.assertEqual(registro.usuario.username, "recepcion")
        navegador = Client()
        navegador.cookies[settings.SESSION_COOKIE_NAME] = cookie.value
        self.assertContains(navegador.get("/"), "Cerrar sesión")
        self.assertRedirects(navegador.post("/salir/"), "/login/")
        self.assertFalse(SesionWeb.objects.exists())
        self.assertRedirects(self.client.get("/"), "/login/?next=/")

    def test_sesion_expirada(self):
        self.client.post("/login/", self.datos)
        Session.objects.update(expire_date=timezone.now() - timedelta(seconds=1))
        self.assertRedirects(self.client.get("/"), "/login/?next=/")
