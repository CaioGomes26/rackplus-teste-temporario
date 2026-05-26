from rest_framework import serializers
from .models import Sala


class SalaSerializer(serializers.ModelSerializer):
    
    class Meta:
        model = Sala
        fields = ['id', 'nome', 'localizacao',  'criado_em']