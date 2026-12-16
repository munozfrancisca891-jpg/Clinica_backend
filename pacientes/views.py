from django.contrib.auth.views import LoginView, LogoutView
from django.db import transaction
from django.shortcuts import redirect
from django.urls import reverse, reverse_lazy
from django.views.csrf import csrf_failure
from django.views.generic import CreateView, DeleteView, ListView, TemplateView, UpdateView

from rest_framework.authtoken.models import Token

from .forms import PacienteForm
from .models import Paciente, SesionWeb


def error_csrf(request, reason=""):
    if request.path_info == reverse("login"):
        # Descartar el envío anterior y obtener un formulario nuevo mediante GET.
        return redirect(reverse("login", query={"renovar": "1"}))
    return csrf_failure(request, reason=reason)


class Ingresar(LoginView):
    template_name = "pacientes/login.html"
    redirect_authenticated_user = True

    @transaction.atomic
    def form_valid(self, form):
        respuesta = super().form_valid(form)
        self.request.session.save()
        SesionWeb.objects.create(
            usuario=self.request.user,
            sesion_id=self.request.session.session_key,
        )
        return respuesta


class Salir(LogoutView):
    @transaction.atomic
    def post(self, request, *args, **kwargs):
        if request.user.is_authenticated:
            Token.objects.filter(user=request.user).delete()
        return super().post(request, *args, **kwargs)


class Inicio(TemplateView):
    template_name = "pacientes/inicio.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["total"] = Paciente.objects.count()
        context["recientes"] = Paciente.objects.order_by("-pk")[:3]
        return context


class Listado(ListView):
    model = Paciente
    ordering = ["apellidos", "nombre", "pk"]
    context_object_name = "pacientes"
    template_name = "pacientes/listado.html"


class Crear(CreateView):
    model = Paciente
    form_class = PacienteForm
    template_name = "pacientes/crear.html"
    success_url = reverse_lazy("listado")


class Editar(UpdateView):
    model = Paciente
    form_class = PacienteForm
    template_name = "pacientes/editar.html"
    success_url = reverse_lazy("listado")


class Eliminar(DeleteView):
    model = Paciente
    template_name = "pacientes/eliminar.html"
    success_url = reverse_lazy("listado")
