from django.urls import path
from . import views

urlpatterns = [
    path("", views.Inicio.as_view(), name="inicio"),
    path("pacientes/", views.Listado.as_view(), name="listado"),
    path("pacientes/nuevo/", views.Crear.as_view(), name="crear"),
    path("pacientes/<int:pk>/editar/", views.Editar.as_view(), name="editar"),
    path("pacientes/<int:pk>/eliminar/", views.Eliminar.as_view(), name="eliminar"),
]
