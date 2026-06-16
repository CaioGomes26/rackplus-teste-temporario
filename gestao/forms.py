from django import forms
from .models import Sala, Rack, Device

class BaseStyledForm(forms.ModelForm):
    base_class = 'form-control rounded-pill px-4'

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            # Simplificado: aplica a mesma classe base para todos
            field.widget.attrs.update({'class': self.base_class})
            
class SalaForm(BaseStyledForm):
    class Meta:
        model = Sala
        fields = ['nome', 'localizacao']
        labels = {'nome': 'Nome da Sala', 'localizacao': 'Localização / Bloco'}
        widgets = {
            'nome': forms.TextInput(attrs={'placeholder': 'Ex: CPD Principal'}),
            'localizacao': forms.TextInput(attrs={'placeholder': 'Ex: Bloco A, Sala 202'}),
        }

class RackForm(BaseStyledForm):
    class Meta:
        model = Rack
        fields = ['nome', 'sala']
        labels = {'nome': 'Identificação do Rack', 'sala': 'Sala de Destino'}
        widgets = {
            'nome': forms.TextInput(attrs={'placeholder': 'Ex: Rack-01'}),
        }

class DeviceForm(BaseStyledForm):
    class Meta:
        model = Device
        fields = ['serial_id', 'apelido', 'rack', 'processador', 'ram', 'armazenamento_total_gb']
        labels = {
            'serial_id': 'Serial ID',
            'apelido': 'Apelido',
            'rack': 'Rack',
            'processador': 'Processador',
            'ram': 'RAM',
            'armazenamento_total_gb': 'Armazenamento (GB)'
        }
        widgets = {
            'serial_id': forms.TextInput(attrs={'placeholder': 'Ex: NT-001'}),
            'apelido': forms.TextInput(attrs={'placeholder': 'Nome atribuível (opcional)'}),
            'rack': forms.Select(attrs={'class': 'form-select rounded-pill px-4'}),
            'processador': forms.TextInput(attrs={'placeholder': 'Ex: Intel Core i7'}),
            'ram': forms.TextInput(attrs={'placeholder': 'Ex: 16GB'}),
            'armazenamento_total_gb': forms.NumberInput(attrs={'placeholder': 'Ex: 512', 'min': 0}),
        }
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['rack'].queryset = Rack.objects.select_related('sala').all()
        self.fields['rack'].empty_label = '--- Sem rack (não vinculado) ---'
        self.fields['apelido'].required = False

from django.contrib.auth.forms import AuthenticationForm
from django.core.exceptions import ValidationError

class AgentBlockAuthenticationForm(AuthenticationForm):
    def confirm_login_allowed(self, user):
        super().confirm_login_allowed(user)
        if user.groups.filter(name='Agentes de Telemetria').exists():
            raise ValidationError(
                "Contas de serviço (agentes) não possuem acesso à interface web.",
                code='invalid_login',
            )