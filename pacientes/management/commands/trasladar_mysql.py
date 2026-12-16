import json
import secrets
from copy import deepcopy
from getpass import getpass

import MySQLdb
from django.conf import settings
from django.contrib.auth.models import Group, User
from django.core.management import call_command
from django.core.management.base import BaseCommand, CommandError
from django.db import connections, transaction

from pacientes.models import Paciente


def leer_fichas(alias):
    return {
        modelo: list(modelo.objects.using(alias).order_by("pk").values())
        for modelo in (User, Paciente)
    }


class Command(BaseCommand):
    help = "Copia las cuentas y fichas de la clínica local a MySQL 8 y verifica la copia."

    def add_arguments(self, parser):
        parser.add_argument("--comprobar", action="store_true")

    def handle(self, *args, **options):
        if settings.MYSQL_LOCAL.exists():
            self.stdout.write("Ya hay una conexión local configurada. Motor: " +
                              connections["default"].mysql_server_info)
            return
        if not connections["default"].mysql_is_mariadb:
            raise CommandError("El origen debe ser la base MariaDB de la clínica.")
        if Group.objects.exists() or User.user_permissions.through.objects.exists():
            raise CommandError("Hay permisos personalizados. Revisa la copia de permisos antes de continuar.")
        origen = leer_fichas("default")
        self.stdout.write(f"Cuentas: {len(origen[User])}. Fichas: {len(origen[Paciente])}.")
        if options["comprobar"]:
            return

        pendiente = settings.BASE_DIR / ".mysql-pendiente.json"
        if not pendiente.exists():
            self.preparar_destino(pendiente)
        config = json.loads(pendiente.read_text(encoding="utf-8"))
        destino = deepcopy(connections["default"].settings_dict)
        destino.update(config)
        connections.databases["destino"] = destino
        conexion = connections["destino"]
        if conexion.mysql_is_mariadb or conexion.mysql_version < (8, 0):
            raise CommandError("Se requiere MySQL 8 o posterior.")
        call_command("migrate", database="destino", interactive=False, verbosity=0)
        self.copiar_y_verificar(origen)
        pendiente.rename(settings.MYSQL_LOCAL)
        self.stdout.write(self.style.SUCCESS(
            f"Copia verificada en MySQL {conexion.mysql_server_info}. Reinicia Django e inicia sesión."
        ))

    def copiar_y_verificar(self, origen):
        with transaction.atomic(using="destino"):
            copia = leer_fichas("destino")
            if not any(copia.values()):
                for modelo, filas in origen.items():
                    modelo.objects.using("destino").bulk_create([modelo(**fila) for fila in filas])
            if leer_fichas("destino") != origen or leer_fichas("default") != origen:
                raise CommandError("Las fichas o cuentas difieren. Se mantiene la conexión original.")

    def preparar_destino(self, pendiente):
        usuario = input("Usuario administrador de MySQL [root]: ").strip() or "root"
        try:
            admin = MySQLdb.connect(
                host="127.0.0.1", port=3306, user=usuario,
                passwd=getpass("Contraseña de MySQL: "), connect_timeout=5,
            )
        except MySQLdb.Error as exc:
            raise CommandError(f"MySQL rechazó la conexión ({exc.args[0]}). Revisa el acceso en Workbench.") from None
        try:
            if not admin.get_server_info().startswith("8."):
                raise CommandError("El puerto 3306 debe corresponder a MySQL 8.")
            clave = secrets.token_hex(24) + "Aa1!"
            with admin.cursor() as cursor:
                cursor.execute("SHOW DATABASES LIKE 'clinicaeva04'")
                if cursor.fetchone():
                    raise CommandError("Ya existe clinicaeva04. Se canceló la copia para proteger sus datos.")
                cursor.execute("SELECT 1 FROM mysql.user WHERE User='clinicaeva04'")
                if cursor.fetchone():
                    raise CommandError("Ya existe el usuario clinicaeva04. Revisa la configuración local.")
                cursor.execute("CREATE DATABASE clinicaeva04 CHARACTER SET utf8mb4")
                cuenta_creada = False
                try:
                    cursor.execute("CREATE USER 'clinicaeva04'@'localhost' IDENTIFIED BY %s", (clave,))
                    cuenta_creada = True
                    cursor.execute("GRANT ALL ON clinicaeva04.* TO 'clinicaeva04'@'localhost'")
                    cursor.execute(r"GRANT ALL ON `test\_clinicaeva04`.* TO 'clinicaeva04'@'localhost'")
                    config = {"NAME": "clinicaeva04", "USER": "clinicaeva04", "PASSWORD": clave, "PORT": "3306"}
                    with pendiente.open("x", encoding="utf-8") as archivo:
                        json.dump(config, archivo)
                except Exception:
                    # Solo se revierte la base vacía y la cuenta creadas en este intento.
                    if cuenta_creada:
                        cursor.execute("DROP USER 'clinicaeva04'@'localhost'")
                    cursor.execute("DROP DATABASE clinicaeva04")
                    raise
        finally:
            admin.close()
