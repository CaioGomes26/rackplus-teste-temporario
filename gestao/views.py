from django.contrib.auth.decorators import login_required
from django.db.models import Q
from django.contrib import messages
from django.shortcuts import render, get_object_or_404, redirect
from .models import Sala


from .forms import SalaForm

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


@login_required
def sala_criar(request):
    if request.method == 'POST':
        form = SalaForm(request.POST)
        if form.is_valid():
            sala = form.save()
            messages.success(
                request, f'A sala "{sala.nome}" foi cadastrada com sucesso!'
            )
            return redirect('gestao:home')
        else:
            # Varre os erros do formulário
            for campo, erros in form.errors.items():
                # SÓ gera o alerta flutuante se o erro for global (ex: duplicidade vinda do clean)
                if campo == '__all__':
                    for erro in erros:
                        messages.error(request, erro)
    else:
        form = SalaForm()

    return render(
        request,
        'form/generic_form.html',
        {'form': form, 'titulo': 'Adicionar Sala'},
    )


@login_required
def sala_editar(request, pk):
    sala = get_object_or_404(Sala, pk=pk)

    if request.method == 'POST':
        form = SalaForm(request.POST, instance=sala)
        if form.is_valid():
            # ================= MÁGICA DE VERIFICAÇÃO AQUI =================
            if not form.has_changed():
                # Se o formulário não sofreu alterações, avisa o usuário
                messages.warning(
                    request,
                    f'Nenhuma alteração foi feita na sala "{sala.nome}".',
                )
                return redirect('gestao:home')
            # ==============================================================

            # Se mudou algo, aí sim salva no banco
            sala_atualizada = form.save()
            messages.info(
                request,
                f'As alterações na sala "{sala_atualizada.nome}" foram salvas com sucesso!',
            )
            return redirect('gestao:home')
        else:
            # Captura os erros normais (duplicidade, etc.)
            for campo, erros in form.errors.items():
                for erro in erros:
                    if campo == '__all__':
                        messages.error(request, erro)
                    else:
                        messages.error(
                            request, f'Erro no campo {campo.title()}: {erro}'
                        )
    else:
        form = SalaForm(instance=sala)

    return render(
        request,
        'form/generic_form.html',
        {'form': form, 'titulo': f'Editar {sala.nome}'},
    )


@login_required
def sala_deletar(request, pk):
    sala = get_object_or_404(Sala, pk=pk)
    if request.method == 'POST':
        sala.delete()
        return redirect('gestao:home')
    return render(request, 'form/confirmar_exclusao.html', {'objeto': sala, 'tipo': 'Sala', 'titulo': f'Excluir {sala.nome}'})


@login_required
def sala_detalhe(request, pk):
    sala = get_object_or_404(Sala, pk=pk)
    search = request.GET.get('search', '').strip()
    racks = sala.racks.all()
    if search:
        racks = racks.filter(nome__icontains=search)

    context = {
        'sala': sala,
        'racks': racks,
    }
    return render(request, 'sala_detalhe.html', context)