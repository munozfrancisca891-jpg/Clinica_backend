from django.contrib.auth import get_user_model
from django.utils import timezone
from rest_framework.test import APITestCase

from .models import Paciente


class PacientesAPITests(APITestCase):
    credenciales = {"username": "recepcion", "password": "prueba-local-483"}
    ficha = {
        "nombre": "Ana María",
        "apellidos": "Muñoz Soto",
        "fecha_nacimiento": "1997-02-03",
        "telefono": "912345678",
        "correo": "ana@example.com",
    }
    lista = "/api/pacientes/"

    @classmethod
    def setUpTestData(cls):
        get_user_model().objects.create_user(**cls.credenciales)

    def autenticar(self):
        respuesta = self.client.post("/api/token/", self.credenciales, format="json")
        self.assertEqual(respuesta.status_code, 200)
        self.client.credentials(HTTP_AUTHORIZATION="Token " + respuesta.json()["token"])

    def test_crud_json(self):
        self.autenticar()
        respuesta = self.client.post(self.lista, self.ficha, format="json")
        self.assertEqual(respuesta.status_code, 201, respuesta.content)
        paciente = Paciente.objects.get()
        ruta = f"{self.lista}{paciente.pk}/"
        esperado = {"id": paciente.pk, **self.ficha}
        self.assertEqual(self.client.get(ruta).json(), esperado)
        self.assertEqual(self.client.get(self.lista).json(), [esperado])
        cambio = {**self.ficha, "telefono": "987654321"}
        self.assertEqual(self.client.put(ruta, cambio, format="json").status_code, 200)
        paciente.refresh_from_db()
        self.assertEqual(paciente.telefono, cambio["telefono"])
        self.assertEqual(self.client.delete(ruta).status_code, 204)
        self.assertFalse(Paciente.objects.exists())
        self.assertEqual(self.client.get(ruta).status_code, 404)
        self.assertEqual(self.client.put(ruta, cambio, format="json").status_code, 404)
        self.assertEqual(self.client.delete(ruta).status_code, 404)

    def test_validaciones(self):
        self.autenticar()
        for campo, valor in [
            ("nombre", ""), ("nombre", "Ana2"), ("nombre", "A" * 101),
            ("nombre", "Ana María Flor Luz Paz Sol"),
            ("nombre", "Franciscaaaaaa"), ("apellidos", "aaAAa"),
            ("telefono", "000000000"), ("telefono", "9123456789"),
            ("correo", "ana@localhost"), ("correo", "ana@dominio.123"),
            ("fecha_nacimiento", "1110-01-01"),
            ("nombre", "a" * 31), ("apellidos", "Soto " + "b" * 31),
            ("apellidos", "De la Fuente De la Cruz Soto"),
            ("fecha_nacimiento", "1800-01-01"),
            ("apellidos", ","), ("correo", "incompleto@"),
            ("telefono", "9" * 1000), ("telefono", "12345678"),
            ("fecha_nacimiento", "0999-01-01"), ("fecha_nacimiento", "2025-02-30"),
            ("fecha_nacimiento", f"{timezone.localdate().year + 1}-01-01"),
        ]:
            with self.subTest(campo=campo):
                datos = {**self.ficha, campo: valor}
                respuesta = self.client.post(self.lista, datos, format="json")
                self.assertEqual(respuesta.status_code, 400)
                self.assertIn(campo, respuesta.json())
        self.assertFalse(Paciente.objects.exists())
        paciente = Paciente.objects.create(**self.ficha)
        ruta = f"{self.lista}{paciente.pk}/"
        largo = {**self.ficha, "nombre": "a" * 100}
        respuesta = self.client.put(ruta, largo, format="json")
        self.assertEqual(respuesta.status_code, 400)
        self.assertIn("nombre", respuesta.json())
        datos = {**self.ficha, "nombre": "123"}
        self.assertEqual(self.client.put(ruta, datos, format="json").status_code, 400)
        paciente.refresh_from_db()
        self.assertEqual(paciente.nombre, self.ficha["nombre"])

    def test_exige_token_incluso_con_sesion_web(self):
        self.client.post("/login/", self.credenciales)
        self.assertEqual(self.client.get(self.lista).status_code, 401)
        self.client.credentials(HTTP_AUTHORIZATION="Token invalido")
        self.assertEqual(self.client.get(self.lista).status_code, 401)
        self.assertEqual(self.client.post(self.lista, self.ficha, format="json").status_code, 401)
        self.assertFalse(Paciente.objects.exists())

    def test_credenciales_incorrectas(self):
        datos = {**self.credenciales, "password": "incorrecta"}
        respuesta = self.client.post("/api/token/", datos, format="json")
        self.assertEqual(respuesta.status_code, 400)
        self.assertNotIn("token", respuesta.json())

    def test_revocacion_api(self):
        self.autenticar()
        self.assertEqual(self.client.post("/api/salir/").status_code, 204)
        self.assertEqual(self.client.get(self.lista).status_code, 401)

    def test_revocacion_desde_web(self):
        self.client.post("/login/", self.credenciales)
        self.autenticar()
        self.client.post("/salir/")
        self.assertEqual(self.client.get(self.lista).status_code, 401)
