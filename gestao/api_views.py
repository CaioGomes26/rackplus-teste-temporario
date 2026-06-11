from rest_framework import viewsets, status
from rest_framework.response import Response
from .models import Sala, Rack
from .serializers import SalaSerializer, RackSerializer


class PadraoRackPlusViewSet(viewsets.ModelViewSet):
    """
    Classe base para todas as ViewSets do projeto.
    Padroniza respostas com mensagens de feedback e campo success.
    O nome do recurso é lido automaticamente via verbose_name do model.
    """

    @property
    def model_name_br(self):
        return self.queryset.model._meta.verbose_name

    def create(self, request, *args, **kwargs):
        response = super().create(request, *args, **kwargs)
        return Response({
            'success': True,
            'message': f'{self.model_name_br} cadastrado(a) com sucesso.',
            'data': response.data,
        }, status=status.HTTP_201_CREATED)

    def update(self, request, *args, **kwargs):
        response = super().update(request, *args, **kwargs)
        tipo = 'atualizado(a)' if request.method == 'PUT' else 'modificado(a)'
        return Response({
            'success': True,
            'message': f'{self.model_name_br} {tipo} com sucesso.',
            'data': response.data,
        }, status=status.HTTP_200_OK)

    def destroy(self, request, *args, **kwargs):
        instance = self.get_object()
        instance_id = instance.id
        super().destroy(request, *args, **kwargs)
        return Response({
            'success': True,
            'message': f'{self.model_name_br} removido(a) com sucesso.',
            'data': {'id': instance_id},
        }, status=status.HTTP_200_OK)


class SalaViewSet(PadraoRackPlusViewSet):
    queryset = Sala.objects.all()
    serializer_class = SalaSerializer


class RackViewSet(PadraoRackPlusViewSet):
    queryset = Rack.objects.all()
    serializer_class = RackSerializer