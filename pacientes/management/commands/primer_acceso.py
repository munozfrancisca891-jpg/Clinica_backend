from getpass import getpass

from django.contrib.auth import get_user_model
from django.contrib.auth.forms import UserCreationForm
from django.core.management.base import BaseCommand


class Command(BaseCommand):
    help = "Configura la primera cuenta de recepción desde la terminal local."

    def handle(self, *args, **options):
        if get_user_model().objects.exists():
            return
        self.stdout.write("Primer acceso a Clínica Oliva. La contraseña se escribe sin mostrar caracteres.")
        while True:
            form = UserCreationForm({
                "username": input("Usuario: ").strip(),
                "password1": getpass("Contraseña: "),
                "password2": getpass("Repite tu contraseña: "),
            })
            if form.is_valid():
                form.save()
                self.stdout.write(self.style.SUCCESS("Cuenta creada. Ya puedes iniciar sesión."))
                return
            for errores in form.errors.values():
                for error in errores:
                    self.stderr.write(error)
