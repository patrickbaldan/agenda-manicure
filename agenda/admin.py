
from django.contrib import admin

from .models import Agendamento, Profissional, Servico


@admin.register(Profissional)
class ProfissionalAdmin(admin.ModelAdmin):
    list_display = ("nome_salao", "slug", "whatsapp")
    prepopulated_fields = {"slug": ("nome_salao",)}



@admin.register(Servico)
class ServicoAdmin(admin.ModelAdmin):
    list_display = ("nome", "categoria", "profissional", "preco", "duracao_minutos")
    list_filter = ("categoria", "profissional")



@admin.register(Agendamento)
class AgendamentoAdmin(admin.ModelAdmin):
    list_display = ("cliente_nome", "profissional", "servico", "data", "hora_inicio", "status")
    list_filter = ("status", "data")