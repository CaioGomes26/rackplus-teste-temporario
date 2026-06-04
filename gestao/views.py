from django.contrib.auth.decorators import login_required
from django.db.models import Q, Prefetch
from django.contrib import messages
from django.shortcuts import render, get_object_or_404, redirect
from .models import Sala, Rack, Device, DeviceTelemetry, TelemetryLog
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
            for campo, erros in form.errors.items():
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
            if not form.has_changed():
                messages.warning(
                    request,
                    f'Nenhuma alteração foi feita na sala "{sala.nome}".',
                )
                return redirect('gestao:home')

            sala_atualizada = form.save()
            messages.info(
                request,
                f'As alterações na sala "{sala_atualizada.nome}" foram salvas com sucesso!',
            )
            return redirect('gestao:home')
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
        messages.success(request, f'A sala "{sala.nome}" foi excluída com sucesso.')
        return redirect('gestao:home')
    return render(request, 'form/confirmar_exclusao.html', {'objeto': sala, 'tipo': 'Sala', 'titulo': f'Excluir {sala.nome}'})


@login_required
def sala_detalhe(request, pk):
    sala = get_object_or_404(Sala, pk=pk)
    query = request.GET.get('q', '').strip()
    racks = Rack.objects.filter(sala=sala)

    if query:
        racks = racks.filter(Q(nome__icontains=query)).distinct()

    return render(request, 'sala_detalhe.html', {'sala': sala, 'racks': racks})


@login_required
def rack_criar(request):
    if request.method == 'POST':
        form = RackForm(request.POST)
        if form.is_valid():
            rack = form.save()
            messages.success(
                request, f'O rack "{rack.nome}" foi cadastrado com sucesso!'
            )
            return redirect('gestao:sala_detalhe', pk=rack.sala.pk)
    else:
        sala_id = request.GET.get('sala')
        sala_inicial = get_object_or_404(Sala, pk=sala_id) if sala_id else None
        form = RackForm(initial={'sala': sala_inicial})

    return render(
        request,
        'form/generic_form.html',
        {'form': form, 'titulo': 'Adicionar Rack'},
    )


@login_required
def rack_editar(request, pk):
    rack = get_object_or_404(Rack, pk=pk)

    if request.method == 'POST':
        form = RackForm(request.POST, instance=rack)
        if form.is_valid():
            if not form.has_changed():
                messages.warning(
                    request,
                    f'Nenhuma alteração foi feita no rack "{rack.nome}".',
                )
                return redirect('gestao:sala_detalhe', pk=rack.sala.pk)

            rack_atualizado = form.save()
            messages.info(
                request,
                f'As alterações no rack "{rack_atualizado.nome}" foram salvas.',
            )
            return redirect('gestao:sala_detalhe', pk=rack_atualizado.sala.pk)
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
    sala_id = rack.sala.id
    if request.method == 'POST':
        rack.delete()
        messages.success(request, f'O rack "{rack.nome}" foi excluído com sucesso.')
        return redirect('gestao:sala_detalhe', pk=sala_id)
    return render(request, 'form/confirmar_exclusao.html', {'objeto': rack, 'tipo': 'Rack', 'titulo': f'Excluir {rack.nome}'})


@login_required
def rack_detalhe(request, pk):
    rack = get_object_or_404(Rack.objects.select_related('sala'), pk=pk)
    query = request.GET.get('q', '').strip()
    devices = Device.objects.filter(rack=rack, arquivado=False).select_related('telemetria_atual')

    if query:
        devices = devices.filter(
            Q(serial_id__icontains=query) | Q(processador__icontains=query)
        ).distinct()

    return render(request, 'rack_detalhe.html', {'rack': rack, 'devices': devices})


@login_required
def device_detalhe(request, pk):
    device = get_object_or_404(
        Device.objects.select_related('rack__sala', 'telemetria_atual').prefetch_related(
            Prefetch('logs', queryset=TelemetryLog.objects.order_by('-registrado_em'))
        ),
        pk=pk,
        arquivado=False,
    )
    telemetria = getattr(device, 'telemetria_atual', None)
    logs = list(device.logs.all()[:10])
    uso_pct = None

    if telemetria and device.armazenamento_total_gb:
        uso_pct = min(
            100,
            round((telemetria.armazenamento_usado_gb / device.armazenamento_total_gb) * 100),
        )

    context = {
        'device': device,
        'telemetria': telemetria,
        'logs': logs,
        'uso_pct': uso_pct,
    }
    return render(request, 'device_detalhe.html', context)


@login_required
def dispositivos_descobertos(request):
    devices = Device.objects.filter(rack=None, arquivado=False).select_related('telemetria_atual')
    racks = Rack.objects.all().select_related('sala')
    return render(request, 'dispositivos_descobertos.html', {'devices': devices, 'racks': racks})


@login_required
def vincular_rack(request, pk):
    device = get_object_or_404(Device, pk=pk, arquivado=False)
    if request.method == 'POST':
        rack_id = request.POST.get('rack_id')
        if rack_id:
            rack = get_object_or_404(Rack, pk=rack_id)
            device.rack = rack
            device.save()
            messages.success(
                request,
                f'Dispositivo "{device.serial_id}" vinculado ao rack "{rack.nome}" com sucesso.',
            )
            return redirect('gestao:rack_detalhe', pk=rack.id)
        else:
            messages.error(request, 'Nenhum rack de destino foi selecionado.')
    return redirect('gestao:dispositivos_descobertos')


@login_required
def device_arquivar(request, pk):
    device = get_object_or_404(Device, pk=pk)
    rack_id = device.rack.id if device.rack else None

    if request.method == 'POST':
        device.arquivado = True
        device.rack = None  # Desvincula do rack ao arquivar
        device.save()
        messages.success(
            request, f'O dispositivo "{device.serial_id}" foi arquivado com sucesso.'
        )
        if rack_id:
            return redirect('gestao:rack_detalhe', pk=rack_id)
        return redirect('gestao:dispositivos_descobertos')

    return render(
        request,
        'form/confirmar_exclusao.html',
        {
            'objeto': device,
            'tipo': 'Device',
            'titulo': f'Arquivar {device.serial_id}',
        },
    )