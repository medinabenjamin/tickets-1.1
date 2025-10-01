# soporte/views.py

from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib.auth import logout
from django.db.models import Count, Q
from django.core.mail import send_mail
from django.conf import settings
from django.contrib.auth.models import User
from .models import Ticket, Comment
from .forms import TicketForm, CommentForm, TechTicketForm

# Listado de tickets del usuario autenticado con filtros y búsqueda
# soporte/views.py
from django.shortcuts import render, redirect

def inicio(request):
    if request.user.is_authenticated:
        return redirect('dashboard')
    return redirect('login') # Redirige al login si no está autenticado
@login_required
def home(request):
    # Base de la consulta: todos los tickets
    tickets_list = Ticket.objects.all()

    # Si el usuario no es staff, solo ve sus tickets
    if not request.user.is_staff:
        tickets_list = tickets_list.filter(solicitante=request.user)

    # Lógica de filtrado
    estado_filter = request.GET.get('estado')
    if estado_filter:
        tickets_list = tickets_list.filter(estado=estado_filter)

    prioridad_filter = request.GET.get('prioridad')
    if prioridad_filter:
        tickets_list = tickets_list.filter(prioridad=prioridad_filter)
        
    tecnico_filter = request.GET.get('tecnico')
    if request.user.is_staff and tecnico_filter:
        tickets_list = tickets_list.filter(tecnico_asignado__username=tecnico_filter)
        
    # Lógica de búsqueda por título o descripción
    search_query = request.GET.get('q')
    if search_query:
        tickets_list = tickets_list.filter(
            Q(titulo__icontains=search_query) | Q(descripcion__icontains=search_query)
        )

    # Ordenar los tickets
    tickets = tickets_list.order_by('-fecha_creacion')

    # Obtener listas de opciones para los filtros en la plantilla
    estados = Ticket.ESTADO_CHOICES
    prioridades = Ticket.PRIORIDAD_CHOICES
    tecnicos = User.objects.filter(is_staff=True)

    context = {
        "tickets": tickets,
        "estados": estados,
        "prioridades": prioridades,
        "tecnicos": tecnicos,
        "selected_estado": estado_filter,
        "selected_prioridad": prioridad_filter,
        "selected_tecnico": tecnico_filter,
        "search_query": search_query,
    }
    return render(request, "soporte/home.html", context)


# Detalle de un ticket, sistema de comentarios y cierre de ticket
@login_required
def detalle_ticket(request, ticket_id):
    ticket = get_object_or_404(Ticket, id=ticket_id)
    
    # Verifica que el usuario es el solicitante o un miembro del staff
    if not request.user.is_staff and ticket.solicitante != request.user:
        return redirect('home')

    comments = Comment.objects.filter(ticket=ticket).order_by('created_at')
    
    # Lógica para manejar los formularios
    if request.method == "POST":
        # Maneja el formulario de edición de ticket para técnicos
        if 'tech_form_submit' in request.POST and request.user.is_staff:
            tech_form = TechTicketForm(request.POST, instance=ticket)
            if tech_form.is_valid():
                tech_form.save()
                return redirect('detalle_ticket', ticket_id=ticket.id)
        
        # Maneja la acción de cerrar ticket
        if 'cerrar_ticket_submit' in request.POST and request.user.is_staff:
            ticket.estado = 'cerrado'
            ticket.save()
            return redirect('detalle_ticket', ticket_id=ticket.id)
        
        # Maneja el formulario de comentarios
        comment_form = CommentForm(request.POST)
        if comment_form.is_valid():
            new_comment = comment_form.save(commit=False)
            new_comment.ticket = ticket
            new_comment.author = request.user
            new_comment.save()

            if ticket.solicitante != request.user:
                subject = f"Actualización en tu ticket: {ticket.titulo}"
                message = (f"Se ha añadido un nuevo comentario a tu ticket: {ticket.titulo}\n\n"
                           f"Comentario: {new_comment.text}\n\n"
                           f"Puedes verlo aquí: http://127.0.0.1:8000/tickets/{ticket.id}")
                from_email = settings.EMAIL_HOST_USER
                recipient_list = [ticket.solicitante.email]
                send_mail(subject, message, from_email, recipient_list, fail_silently=False)

            return redirect('detalle_ticket', ticket_id=ticket.id)
    else:
        comment_form = CommentForm()
        tech_form = TechTicketForm(instance=ticket)
        
    context = {
        'ticket': ticket,
        'comments': comments,
        'comment_form': comment_form,
        'tech_form': tech_form,
    }
    return render(request, "soporte/detalle_ticket.html", context)


# Vista para imprimir un ticket específico
@login_required
def imprimir_ticket(request, ticket_id):
    ticket = get_object_or_404(Ticket, id=ticket_id)
    # Verifica que el usuario es el solicitante o un miembro del staff
    if not request.user.is_staff and ticket.solicitante != request.user:
        return redirect('home')

    comments = Comment.objects.filter(ticket=ticket).order_by('created_at')

    context = {
        'ticket': ticket,
        'comments': comments,
    }
    return render(request, "soporte/imprimir_ticket.html", context)


# Crear un nuevo ticket
@login_required
def crear_ticket(request):
    if request.method == "POST":
        form = TicketForm(request.POST)
        if form.is_valid():
            ticket = form.save(commit=False)
            ticket.solicitante = request.user
            ticket.estado = 'abierto'
            
            # Asignación de ticket a un técnico de forma rudimentaria (round-robin)
            tecnico_disponible = User.objects.filter(is_staff=True).order_by('?').first()
            if tecnico_disponible:
                ticket.tecnico_asignado = tecnico_disponible
                
                # Envío de notificación al técnico
                subject = f"Nuevo Ticket Asignado: {ticket.titulo}"
                message = (f"Se te ha asignado un nuevo ticket: {ticket.titulo}\n\n"
                           f"Descripción: {ticket.descripcion}\n"
                           f"Puedes verlo aquí: http://127.0.0.1:8000/tickets/{ticket.id}")
                from_email = settings.EMAIL_HOST_USER
                recipient_list = [tecnico_disponible.email]
                
                send_mail(subject, message, from_email, recipient_list, fail_silently=False)
                
            ticket.save()
            return redirect('home')
    else:
        form = TicketForm()
    
    return render(request, "soporte/crear_ticket.html", {'form': form})

# Editar un ticket existente
@login_required
def editar_ticket(request, ticket_id):
    # Asegura que solo el solicitante pueda editar su propio ticket
    ticket = get_object_or_404(Ticket, id=ticket_id, solicitante=request.user)
    
    if request.method == "POST":
        form = TicketForm(request.POST, instance=ticket)
        if form.is_valid():
            form.save()
            return redirect('detalle_ticket', ticket_id=ticket.id)
    else:
        form = TicketForm(instance=ticket)
    
    return render(request, "soporte/editar_ticket.html", {"form": form})

# Vista para el dashboard con datos analíticos y resúmenes
@login_required
def dashboard(request):
    if request.user.is_staff:
        # Para técnicos: datos globales
        total_tickets = Ticket.objects.count()
        tickets_abiertos = Ticket.objects.filter(estado='abierto').count()
        tickets_en_progreso = Ticket.objects.filter(estado='progreso').count()
        tickets_cerrados = Ticket.objects.filter(estado='cerrado').count()
        tickets_recientes = Ticket.objects.all().order_by('-fecha_creacion')[:5]

        tickets_por_estado = list(Ticket.objects.values('estado').annotate(total=Count('estado')))
        tickets_por_prioridad = list(Ticket.objects.values('prioridad').annotate(total=Count('prioridad')))
    else:
        # Para usuarios regulares: datos personales
        total_tickets = Ticket.objects.filter(solicitante=request.user).count()
        tickets_abiertos = Ticket.objects.filter(solicitante=request.user, estado='abierto').count()
        tickets_en_progreso = Ticket.objects.filter(solicitante=request.user, estado='progreso').count()
        tickets_cerrados = Ticket.objects.filter(solicitante=request.user, estado='cerrado').count()
        tickets_recientes = Ticket.objects.filter(solicitante=request.user).order_by('-fecha_creacion')[:5]

        tickets_por_estado = list(Ticket.objects.filter(solicitante=request.user).values('estado').annotate(total=Count('estado')))
        tickets_por_prioridad = list(Ticket.objects.filter(solicitante=request.user).values('prioridad').annotate(total=Count('prioridad')))

    context = {
        'total_tickets': total_tickets,
        'tickets_abiertos': tickets_abiertos,
        'tickets_en_progreso': tickets_en_progreso,
        'tickets_cerrados': tickets_cerrados,
        'tickets_recientes': tickets_recientes,
        'tickets_por_estado': tickets_por_estado,
        'tickets_por_prioridad': tickets_por_prioridad,
    }
    return render(request, 'soporte/dashboard.html', context)

def salir(request):
    logout(request)
    return redirect('/')