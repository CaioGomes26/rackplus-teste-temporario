from django.contrib.auth import logout
from django.http import HttpResponseForbidden

class BlockAgentSessionMiddleware:
    """
    Middleware para impedir que usuários pertencentes ao grupo 'Agentes de Telemetria'
    acessem a interface humana do site (CRUD web) ou o painel /admin/.
    Esses usuários atuam estritamente como contas de serviço, acessando apenas via API.
    """
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if request.user.is_authenticated:
            if request.user.groups.filter(name='Agentes de Telemetria').exists():
                # Se o caminho requisitado não for da API, bloqueia e desloga o usuário
                if not request.path.startswith('/api/'):
                    logout(request)
                    return HttpResponseForbidden(
                        "Acesso negado: Contas de serviço (agentes) não possuem acesso à interface web."
                    )
        return self.get_response(request)
