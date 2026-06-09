from django.contrib import admin

from .models import Sala, Rack, Device


@admin.register(Sala)
class SalaAdmin(admin.ModelAdmin):
    list_display = ['nome', 'localizacao', 'criado_em']
    search_fields = ['nome', 'localizacao']

@admin.register(Rack)
class RackAdmin(admin.ModelAdmin):
    list_display = ['nome', 'sala', 'criado_em']
    search_fields = ['nome']
    list_filter = ['sala']

@admin.register(Device)
class DeviceAdmin(admin.ModelAdmin):
    list_display = ('serial_id', 'apelido', 'rack', 'processador', 'ram', 'armazenamento_total_gb', 'criado_em')
    
    list_filter = ('rack', 'ram', 'criado_em')
    
    search_fields = ('serial_id', 'apelido', 'processador')
    
    fieldsets = (
        ('Identificação', {
            'fields': ('serial_id', 'apelido')
        }),
        ('Vínculo de Infraestrutura', {
            'fields': ('rack',)
        }),
        ('Especificações de Hardware', {
            'fields': ('processador', 'ram', 'armazenamento_total_gb')
        }),
    )