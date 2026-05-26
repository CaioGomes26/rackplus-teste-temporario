from django.contrib.auth.decorators import login_required
from django.db.models import Q
from django.shortcuts import render

from .models import Sala


@login_required
def home(request):
    query = request.GET.get('q', '').strip()
    salas = Sala.objects.all()
    if query:
        salas = salas.filter(
            Q(nome__icontains=query) | Q(localizacao__icontains=query)
        )

    context = {
        'salas': salas,
        'q': query,
    }
    return render(request, 'homepage.html', context)
