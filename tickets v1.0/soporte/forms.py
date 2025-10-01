from django import forms
from .models import Ticket
from .models import Ticket, Comment

class TicketForm(forms.ModelForm):
    class Meta:
        model = Ticket
        fields = ["titulo", "descripcion", "prioridad"]

class TechTicketForm(forms.ModelForm):
    class Meta:
        model = Ticket
        fields = ["estado", "prioridad"]

# Nuevo formulario para los comentarios
class CommentForm(forms.ModelForm):
    class Meta:
        model = Comment
        fields = ['text']