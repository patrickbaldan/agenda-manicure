from django.db import models
from django.contrib.auth.models import User

class Profissional(models.Model):
    usuario = models.OneToOneField(User, on_delete=models.CASCADE)
    nome_salao = models.CharField(max_length=100)
    slug = models.SlugField(unique=True)
    whatsapp = models.CharField(max_length=15)
    hora_abertura = models.TimeField(default="08:00")
    hora_fechamento = models.TimeField(default="18:00")

    def __str__(self):
        return self.nome_salao


class Servico(models.Model):

    CATEGORIA_CHOICES = [
        ('unhas', 'Unhas'),
        ('cabelo', 'Cabelo'),
        ('depilacao', 'Depilação'),
        ('beleza', 'Beleza'),
        ('outros', 'Outros'),
    ]

    profissional = models.ForeignKey(Profissional, on_delete=models.CASCADE, related_name='servicos')
    categoria = models.CharField(max_length=20, choices=CATEGORIA_CHOICES, default='outros')
    nome = models.CharField(max_length=100)
    preco = models.DecimalField(max_digits=6, decimal_places=2)
    duracao_minutos = models.PositiveIntegerField(default=60)

    def __str__(self):
        return f"{self.nome} - R$ {self.preco}"


    def __str__(self):
        return f"{self.nome} - R$ {self.preco}"

class Agendamento(models.Model):
    STATUS_CHOICES = [
        ('agendado', 'Agendado'),
        ('concluido', 'Concluído'),
        ('cancelado', 'Cancelado'),
    ]

    profissional = models.ForeignKey(Profissional, on_delete=models.CASCADE, related_name='agendamentos')
    servico = models.ForeignKey(Servico, on_delete=models.CASCADE)
    cliente_nome = models.CharField(max_length=100)
    cliente_whatsapp = models.CharField(max_length=15)
    data = models.DateField()
    hora_inicio = models.TimeField()
    status = models.CharField(max_length=15, choices=STATUS_CHOICES, default='agendado')
    criado_em = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['data', 'hora_inicio']

    def __str__(self):
        return f"{self.cliente_nome} - {self.data} às {self.hora_inicio}"