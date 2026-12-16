"""Arranque de la instancia local de MySQL 8 para Clínica Oliva en Windows."""
import json
import socket
import subprocess
import time
from pathlib import Path

import MySQLdb


PROYECTO = Path(__file__).resolve().parent
INSTANCIA = PROYECTO.parent / "mysql_clinica_3310"
MYSQL = Path("C:/Program Files/MySQL/MySQL Server 8.0")
PUERTO = 3310


def argumentos():
    return [
        str(MYSQL / "bin" / "mysqld.exe"), "--no-defaults",
        f"--basedir={MYSQL}", f"--datadir={INSTANCIA / 'datos'}",
        "--bind-address=127.0.0.1", f"--port={PUERTO}", "--mysqlx=OFF",
        "--skip-log-bin", f"--log-error={INSTANCIA / 'servidor.log'}",
    ]


def disponible():
    try:
        with socket.create_connection(("127.0.0.1", PUERTO), timeout=1):
            return True
    except OSError:
        return False


def iniciar(config):
    if not disponible():
        if not (INSTANCIA / "datos" / "auto.cnf").exists():
            raise RuntimeError("Falta la carpeta de datos de la instancia de la clínica.")
        proceso = subprocess.Popen(argumentos(), creationflags=subprocess.CREATE_NO_WINDOW)
        for _ in range(60):
            if proceso.poll() is not None:
                raise RuntimeError(f"MySQL no inició. Revisa {INSTANCIA / 'servidor.log'}")
            if disponible():
                break
            time.sleep(0.5)
    with MySQLdb.connect(host="127.0.0.1", port=PUERTO, user=config["USER"],
                         passwd=config["PASSWORD"], db=config["NAME"], connect_timeout=3) as db:
        with db.cursor() as cursor:
            cursor.execute("SELECT @@datadir, VERSION()")
            carpeta, version = cursor.fetchone()
        if Path(carpeta).resolve() != (INSTANCIA / "datos").resolve():
            raise RuntimeError("El puerto 3310 pertenece a otra instancia.")
        print(f"MySQL {version} · Clínica Oliva · puerto {PUERTO}")


def iniciar_si_corresponde():
    archivo = PROYECTO / ".mysql-local.json"
    if archivo.exists():
        config = json.loads(archivo.read_text(encoding="utf-8"))
        if str(config["PORT"]) == str(PUERTO):
            iniciar(config)
