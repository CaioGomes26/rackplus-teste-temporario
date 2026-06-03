from django.contrib import admin

from .models import Sala, Rack


@admin.register(Sala)
class SalaAdmin(admin.ModelAdmin):
    list_display = ['nome', 'localizacao', 'criado_em']
    search_fields = ['nome', 'localizacao']

@admin.register(Rack)
class RackAdmin(admin.ModelAdmin):
    list_display = ['nome', 'sala', 'criado_em']
    search_fields = ['nome']
    list_filter = ['sala']