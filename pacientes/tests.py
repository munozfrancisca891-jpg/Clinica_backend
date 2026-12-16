from datetime import timedelta
from unittest.mock import patch

from django.conf import settings
from django.contrib.sessions.models import Session
from django.core.management import call_command
from django.test import Client, TestCase
from django.utils import timezone

from .forms import PacienteForm, primera_fecha_permitida
from .models import Paciente, SesionWeb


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

    def test_login_con_formulario_antiguo(self):
        navegador = Client(enforce_csrf_checks=True)
        anterior = navegador.get("/login/").context["csrf_token"]
        navegador.cookies.clear()
        navegador.get("/login/")
        respuesta = navegador.post("/login/", {
            **self.datos, "csrfmiddlewaretoken": str(anterior),
        }, follow=True)
        self.assertContains(respuesta, "Actualizamos el formulario")
        self.assertFalse(SesionWeb.objects.exists())
        nuevo = respuesta.context["csrf_token"]
        respuesta = navegador.post("/login/", {
            **self.datos, "csrfmiddlewaretoken": str(nuevo),
        })
        self.assertRedirects(respuesta, "/")
        self.assertEqual(navegador.post("/salir/").status_code, 403)

    def test_sesion_expirada(self):
        self.client.post("/login/", self.datos)
        Session.objects.update(expire_date=timezone.now() - timedelta(seconds=1))
        self.assertRedirects(self.client.get("/"), "/login/?next=/")

    def test_validaciones_al_crear_y_editar(self):
        self.client.post("/login/", self.datos)
        datos = {
            "nombre": "Ana María Flor Luz Paz",
            "apellidos": "De la Fuente De la Cruz",
            "fecha_nacimiento": primera_fecha_permitida(timezone.localdate()),
            "telefono": "912345678",
            "correo": "ana@example.com",
        }
        self.assertTrue(PacienteForm(datos).is_valid())
        for campo in ("nombre", "apellidos"):
            self.assertTrue(PacienteForm({**datos, campo: "ab" * 15}).is_valid())
            self.assertIn(campo, PacienteForm({**datos, campo: "ab" * 15 + "a"}).errors)
        paciente = Paciente.objects.create(**datos)
        for ruta in ("/pacientes/nuevo/", f"/pacientes/{paciente.pk}/editar/"):
            ejemplo = {
                "nombre": "Franciscaaaaaa", "apellidos": "aaaaaaa",
                "fecha_nacimiento": "1110-01-01", "telefono": "", "correo": "lukkkkk",
            }
            respuesta = self.client.post(ruta, ejemplo)
            self.assertEqual(set(respuesta.context["form"].errors), set(ejemplo))
            respuesta = self.client.post(ruta, {**datos, "nombre": "a" * 100})
            self.assertContains(respuesta, "Cada palabra puede tener hasta 30 caracteres.")
        invalidos = {
            **datos,
            "nombre": datos["nombre"] + " Sol",
            "apellidos": datos["apellidos"] + " Soto",
            "fecha_nacimiento": datos["fecha_nacimiento"] - timedelta(days=1),
            "telefono": "1" * 1000,
            "correo": "ana@",
        }
        for ruta in ("/pacientes/nuevo/", f"/pacientes/{paciente.pk}/editar/"):
            respuesta = self.client.post(ruta, invalidos)
            self.assertEqual(set(respuesta.context["form"].errors), set(datos))
        paciente.refresh_from_db()
        self.assertEqual(paciente.nombre, datos["nombre"])
        self.assertEqual(Paciente.objects.count(), 1)

        correctos = {**datos, "nombre": "Ana", "apellidos": "Soto", "fecha_nacimiento": "2006-01-01"}
        self.assertRedirects(self.client.post("/pacientes/nuevo/", correctos), "/pacientes/")
        nueva = Paciente.objects.get(nombre="Ana")
        correctos["telefono"] = "987654321"
        self.assertRedirects(
            self.client.post(f"/pacientes/{nueva.pk}/editar/", correctos), "/pacientes/"
        )
        nueva.refresh_from_db()
        self.assertEqual(nueva.telefono, "987654321")
        self.assertEqual(Paciente.objects.count(), 2)
