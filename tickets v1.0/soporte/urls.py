# soporte/urls.py
# soporte/urls.py
from django.urls import path
from . import views

urlpatterns = [
    # Vista del dashboard. Asegúrate de que tenga el decorador @login_required.
    path("dashboard/", views.dashboard, name="dashboard"),
    
    # Detalle de un ticket
    path("ticket/<int:ticket_id>/", views.detalle_ticket, name="detalle_ticket"),
    
    # Crear un nuevo ticket
    path("crear/", views.crear_ticket, name="crear_ticket"),
    
    # Editar un ticket existente
    path("ticket/<int:ticket_id>/editar/", views.editar_ticket, name="editar_ticket"),
    
    # Vista para imprimir un ticket específico
    path('tickets/imprimir/<int:ticket_id>/', views.imprimir_ticket, name='imprimir_ticket'),
    path("tickets/", views.home, name="home_tickets"),
    # Vista de salida
    path('salir/', views.salir, name="salir")
]
