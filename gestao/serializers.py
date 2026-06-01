from rest_framework import serializers
from .models import Sala


class SalaSerializer(serializers.ModelSerializer):

    class Meta:
        model = Sala
        fields = ['id', 'nome', 'localizacao', 'criado_em']

    def validate(self, data):
        nome = data.get('nome')
        localizacao = data.get('localizacao')

        if Sala.objects.filter(
            nome=nome,
            localizacao=localizacao
        ).exists():
            raise serializers.ValidationError(
                'Já existe uma sala com este nome nesta localização.'
            )

        return data