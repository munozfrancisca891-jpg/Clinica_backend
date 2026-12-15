from django.contrib.auth.views import LogoutView
from django.urls import path
from . import views
from .decoradores import sesion_requerida

urlpatterns = [
    path("login/", views.Ingresar.as_view(), name="login"),
    path("salir/", LogoutView.as_view(), name="salir"),
    path("", sesion_requerida(views.Inicio.as_view()), name="inicio"),
    path("pacientes/", sesion_requerida(views.Listado.as_view()), name="listado"),
    path("pacientes/nuevo/", sesion_requerida(views.Crear.as_view()), name="crear"),
    path("pacientes/<int:pk>/editar/", sesion_requerida(views.Editar.as_view()), name="editar"),
    path("pacientes/<int:pk>/eliminar/", sesion_requerida(views.Eliminar.as_view()), name="eliminar"),
]
