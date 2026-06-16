from rest_framework import permissions
from .models import Device, TelemetryLog

class ServiceAccountPermission(permissions.BasePermission):
    """
    Permissão DRF personalizada para limitar contas de serviço.
    Usuários pertencentes ao grupo 'Agentes de Telemetria' possuem acesso restrito:
    apenas aos endpoints de Device e TelemetryLog.
    """
    def has_permission(self, request, view):
        user = request.user
        if not user or not user.is_authenticated:
            return False
            
        # Superusuários e administradores (is_staff) têm acesso geral
        if user.is_superuser or user.is_staff:
            return True
            
        # Se pertencer ao grupo Agentes de Telemetria
        if user.groups.filter(name='Agentes de Telemetria').exists():
            # Obtém o model associado à view
            queryset = getattr(view, 'queryset', None)
            model = getattr(queryset, 'model', None) if queryset is not None else None
            
            # Permite estritamente acesso a Device e TelemetryLog
            if model in [Device, TelemetryLog]:
                return True
            return False
            
        # Usuários autenticados normais têm acesso padrão
        return True
