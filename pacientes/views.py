from django.urls import reverse_lazy
from django.views.generic import CreateView, DeleteView, ListView, TemplateView, UpdateView

from .forms import PacienteForm
from .models import Paciente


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
