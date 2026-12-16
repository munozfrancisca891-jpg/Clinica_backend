from functools import wraps

from django.contrib.auth.views import redirect_to_login
from django.views.decorators.cache import never_cache


def sesion_requerida(vista):
    @wraps(vista)
    def wrapper(request, *args, **kwargs):
        # Django carga al usuario solo cuando la sesión sigue vigente.
        if not request.user.is_authenticated:
            return redirect_to_login(request.get_full_path())
        return vista(request, *args, **kwargs)

    return never_cache(wrapper)
