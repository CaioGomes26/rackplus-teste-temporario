from django import forms
from django.contrib.auth.decorators import login_required
from django.db.models import Q
from django.contrib import messages
from django.shortcuts import render, get_object_or_404, redirect
from django.views.decorators.http import require_POST
from .models import Sala, Rack, Device
from .realtime import broadcast_global_update


from .forms import SalaForm, RackForm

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
        broadcast_global_update({
            'event': 'app.updated',
            'scope': 'global',
            'resource': 'sala',
            'action': 'deleted',
            'object_id': sala.pk,
            'label': sala.nome,
            'localizacao': sala.localizacao,
        })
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


@login_required
def rack_criar(request):
    sala_id = request.GET.get('sala')
    
    # Caso 1: Veio com sala_id na URL (criar rack para sala específica)
    if sala_id:
        sala = get_object_or_404(Sala, pk=sala_id)

        if request.method == 'POST':
            form = RackForm(request.POST)
            if form.is_valid():
                rack = form.save(commit=False)
                rack.sala = sala
                rack.save()
                messages.success(request, f'Rack "{rack.nome}" criado com sucesso!')
                return redirect('gestao:sala_detalhe', pk=sala.pk)
            else:
                for campo, erros in form.errors.items():
                    for erro in erros:
                        if campo == '__all__':
                            messages.error(request, erro)
                        else:
                            messages.error(request, f'Erro no campo {campo.title()}: {erro}')
        else:
            form = RackForm()
            form.fields['sala'].widget = forms.HiddenInput()
            form.fields['sala'].initial = sala.pk

        return render(request, 'form/generic_form.html', {
            'form': form,
            'sala': sala,
            'titulo': f'Adicionar Rack à {sala.nome}'
        })
    
    # Caso 2: Não veio sala_id (criar rack livre, escolhendo a sala no formulário)
    if request.method == 'POST':
        form = RackForm(request.POST)
        if form.is_valid():
            rack = form.save()  
            messages.success(request, f'Rack "{rack.nome}" criado com sucesso!')
            return redirect('gestao:sala_detalhe', pk=rack.sala.pk)
        else:
            for campo, erros in form.errors.items():
                for erro in erros:
                    if campo == '__all__':
                        messages.error(request, erro)
                    else:
                        messages.error(request, f'Erro no campo {campo.title()}: {erro}')
    else:
        form = RackForm()
    
    return render(request, 'form/generic_form.html', {
        'form': form,
        'titulo': 'Adicionar Novo Rack'
    })

@login_required
def rack_editar(request, pk):
    rack = get_object_or_404(Rack, pk=pk)
    sala = rack.sala

    if request.method == 'POST':
        form = RackForm(request.POST, instance=rack)  # ✅ Correto
        if form.is_valid():
            if not form.has_changed():
                messages.warning(
                    request,
                    f'Nenhuma alteracao foi feita no rack "{rack.nome}".',
                )
                return redirect('gestao:sala_detalhe', pk=sala.pk)

            rack_atualizado = form.save()
            messages.info(
                request,
                f'As alteracoes no rack "{rack_atualizado.nome}" foram salvas com sucesso!',
            )
            return redirect('gestao:sala_detalhe', pk=sala.pk)
        else:
            for campo, erros in form.errors.items():
                for erro in erros:
                    if campo == '__all__':
                        messages.error(request, erro)
                    else:
                        messages.error(
                            request, f'Erro no campo {campo.title()}: {erro}'
                        )
    else:
        form = RackForm(instance=rack)

    return render(
        request,
        'form/generic_form.html',
        {'form': form, 'titulo': f'Editar {rack.nome}'},
    )

@login_required
def rack_deletar(request, pk):
    rack = get_object_or_404(Rack, pk=pk)
    sala = rack.sala

    if request.method == 'POST':
        rack.delete()
        broadcast_global_update({
            'event': 'app.updated',
            'scope': 'global',
            'resource': 'rack',
            'action': 'deleted',
            'object_id': rack.pk,
            'label': rack.nome,
            'sala_id': sala.pk,
            'sala_nome': sala.nome,
        })
        messages.success(request, 'Rack removido com sucesso!')
        return redirect('gestao:sala_detalhe', pk=sala.pk)

    return render(
        request,
        'form/confirmar_exclusao.html',
        {'objeto': rack, 'tipo': 'Rack', 'titulo': f'Excluir {rack.nome}'},
    )

@login_required
def rack_detalhe(request, pk):
    rack = get_object_or_404(Rack, pk=pk)

    search = request.GET.get('search', '').strip()
    devices = rack.devices.all()

    if search:
        devices = devices.filter(
            serial_id__icontains=search
        ) | devices.filter(
            apelido__icontains=search
        )

    return render(request, 'rack_detalhe.html', {
        'rack': rack,
        'devices': devices,
    })

        
def devices_nao_vinculados(request):
    devices = Device.objects.filter(rack__isnull=True)
    salas = Sala.objects.all()
    tem_rack = Rack.objects.exists()

    if request.method == 'POST':
        device_id = request.POST.get('device_id')
        rack_id = request.POST.get('rack_id')

        if not rack_id:
            messages.error(request, 'Selecione um rack antes de confirmar a associação.')
            return redirect('gestao:devices_nao_vinculados')

        device = get_object_or_404(Device, id=device_id, rack__isnull=True)
        rack = get_object_or_404(Rack, id=rack_id)

        device.rack = rack
        device.save()
        messages.success(request, f'Device "{device.serial_id}" vinculado ao rack "{rack.nome}" com sucesso!')
        return redirect('gestao:devices_nao_vinculados')

    return render(request, 'devices_nao_vinculados.html', {
        'devices': devices,
        'salas': salas,
        'tem_rack': tem_rack,
    })

@login_required
def device_detalhe(request, pk):
    device = get_object_or_404(Device, pk=pk)
    tem_telemetria = device.tem_telemetria
    
    # Buscar telemetria atual e calcular o percentual de armazenamento usado
    telemetria = getattr(device, 'telemetria_atual', None)
    uso_pct = 0
    if telemetria and device.armazenamento_total_gb:
        uso_pct = (telemetria.armazenamento_usado_gb / device.armazenamento_total_gb) * 100

    # Buscar os logs de telemetria recentes (ultimos 10)
    logs = device.logs.all()[:10]

    # Buscar todos os racks disponiveis (para vincular)
    racks_disponiveis = Rack.objects.select_related('sala').all()

    # Usa apelido se existir, senao usa serial_id
    nome_exibicao = device.apelido if device.apelido else device.serial_id
    
    context = {
        'device': device,
        'tem_telemetria': tem_telemetria,
        'telemetria': telemetria,
        'uso_pct': uso_pct,
        'logs': logs,
        'racks_disponiveis': racks_disponiveis,
        'titulo': f'Detalhes do Device: {nome_exibicao}'
    }
    return render(request, 'device_detalhe.html', context)

@login_required
@require_POST
def device_vincular(request, pk):
    """Vincula um dispositivo a um rack"""
    device = get_object_or_404(Device, pk=pk)
    rack_id = request.POST.get('rack_id')
    
    # Verifica se o dispositivo já esta vinculado
    if device.rack:
        messages.warning(request, f'Dispositivo "{device.serial_id}" já está vinculado ao rack "{device.rack.nome}".')
        return redirect('gestao:device_detalhe', pk=device.pk)
    
    # Valida o rack_id
    if not rack_id:
        messages.error(request, 'Selecione um rack para vincular o dispositivo.')
        return redirect('gestao:device_detalhe', pk=device.pk)
    
    try:
        rack = Rack.objects.select_related('sala').get(id=rack_id)
    except Rack.DoesNotExist:
        messages.error(request, 'Rack selecionado não existe.')
        return redirect('gestao:device_detalhe', pk=device.pk)
    
    device.rack = rack
    device.save(update_fields=['rack'])
    
    messages.success(request, f'Dispositivo "{device.serial_id}" vinculado ao rack "{rack.nome}" ({rack.sala.nome}) com sucesso!')
    return redirect('gestao:device_detalhe', pk=device.pk)

@login_required
def device_desvincular(request, pk):
    """Remove o device do rack atual"""
    device = get_object_or_404(Device, pk=pk)
    
    if device.rack:
        rack_nome = device.rack.nome
        device.rack = None
        device.save(update_fields=['rack'])
        messages.success(request, f'Device "{device.serial_id}" foi desvinculado do rack "{rack_nome}" com sucesso!')
    else:
        messages.warning(request, f'Device "{device.serial_id}" já não está vinculado a nenhum rack.')
    
    # Redireciona para a pagina de dispositivos não vinculados
    return redirect('gestao:devices_nao_vinculados')

@login_required
@require_POST
def device_editar_apelido(request, pk):
    """Edita apenas o apelido do dispositivo"""
    device = get_object_or_404(Device, pk=pk)
    apelido = request.POST.get('apelido', '').strip()
    novo_apelido = apelido or None

    if apelido and len(apelido) > Device._meta.get_field('apelido').max_length:
        messages.error(request, 'O apelido deve ter no maximo 20 caracteres.')
        return redirect('gestao:device_detalhe', pk=device.pk)

    if device.apelido == novo_apelido:
        messages.warning(request, f'Nenhuma alteracao foi feita no dispositivo "{device.serial_id}".')
        return redirect('gestao:device_detalhe', pk=device.pk)

    device.apelido = novo_apelido
    device.save(update_fields=['apelido'])

    if novo_apelido:
        messages.success(request, f'Apelido "{novo_apelido}" salvo para o dispositivo "{device.serial_id}" com sucesso!')
    else:
        messages.success(request, f'Apelido removido do dispositivo "{device.serial_id}" com sucesso!')

    return redirect('gestao:device_detalhe', pk=device.pk)
