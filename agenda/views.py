from django.shortcuts import render

# Create your views here.
from datetime import date, datetime, timedelta
from urllib.parse import quote, urlencode

from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from .models import Agendamento, Profissional, Servico

INTERVALO_MINUTOS = 30


# ---------------------------------------------------------------------------
# Funções auxiliares
# ---------------------------------------------------------------------------

def somente_numeros(texto):
    """Deixa só os dígitos de um telefone: '(11) 99999-0000' -> '11999990000'."""
    return "".join(c for c in (texto or "") if c.isdigit())


def ler_data(texto):
    """Converte '2026-12-20' em date. Retorna None se for inválida."""
    try:
        return date.fromisoformat(texto)
    except (TypeError, ValueError):
        return None


def buscar_servico(profissional, servico_id):
    """Busca o serviço SOMENTE entre os serviços desta profissional."""
    if servico_id and str(servico_id).isdigit():
        return profissional.servicos.filter(id=servico_id).first()
    return None


def calcular_horarios_livres(profissional, servico, dia):
    """
    Retorna uma lista de objetos time com os horários livres do dia,
    de 30 em 30 minutos, respeitando a duração do serviço escolhido.
    """
    abertura = datetime.combine(dia, profissional.hora_abertura)
    fechamento = datetime.combine(dia, profissional.hora_fechamento)
    duracao = timedelta(minutes=servico.duracao_minutos)

    # Intervalos já ocupados nesse dia (ignora cancelados)
    ocupados = []
    agendamentos_do_dia = (
        Agendamento.objects
        .filter(profissional=profissional, data=dia)
        .exclude(status="cancelado")
        .select_related("servico")
    )
    for ag in agendamentos_do_dia:
        inicio_ocupado = datetime.combine(dia, ag.hora_inicio)
        fim_ocupado = inicio_ocupado + timedelta(minutes=ag.servico.duracao_minutos)
        ocupados.append((inicio_ocupado, fim_ocupado))

    # Hora atual (sem fuso) para não oferecer horários que já passaram
    agora = timezone.localtime().replace(tzinfo=None)

    livres = []
    atual = abertura
    while atual + duracao <= fechamento:
        fim = atual + duracao

        horario_passou = (dia == agora.date() and atual <= agora)

        # Há conflito se os intervalos se sobrepõem
        tem_conflito = any(
            atual < fim_ocupado and fim > inicio_ocupado
            for inicio_ocupado, fim_ocupado in ocupados
        )

        if not horario_passou and not tem_conflito:
            livres.append(atual.time())

        atual += timedelta(minutes=INTERVALO_MINUTOS)

    return livres


def montar_link_whatsapp(profissional, agendamento):
    """Cria o link wa.me para o cliente avisar a manicure do agendamento."""
    numero = somente_numeros(profissional.whatsapp)
    if len(numero) <= 11:          # sem DDI -> assume Brasil
        numero = "55" + numero

    mensagem = (
        f"Olá, {profissional.nome_salao}! "
        f"Sou {agendamento.cliente_nome} e acabei de agendar "
        f"{agendamento.servico.nome} para o dia "
        f"{agendamento.data.strftime('%d/%m/%Y')} às "
        f"{agendamento.hora_inicio.strftime('%H:%M')}. "
        f"Posso confirmar?"
    )
    return f"https://wa.me/{numero}?text={quote(mensagem)}"


# ---------------------------------------------------------------------------
# View principal
# ---------------------------------------------------------------------------


def agendar(request, slug):
    profissional = get_object_or_404(Profissional, slug=slug)
    todos_servicos = profissional.servicos.all()
    categorias = Servico.CATEGORIA_CHOICES
    hoje = timezone.localdate()

    if request.method == "POST":
        servico_id = request.POST.get("servico", "")
        data_texto = request.POST.get("data", "")
        hora_texto = request.POST.get("hora", "")
        nome = request.POST.get("cliente_nome", "").strip()
        whatsapp = somente_numeros(request.POST.get("cliente_whatsapp", ""))

        servico = buscar_servico(profissional, servico_id)
        dia = ler_data(data_texto)

        if servico is None or dia is None or dia < hoje:
            messages.error(request, "Escolha o serviço e uma data válida para continuar.")
            return redirect("agenda:agendar", slug=slug)

        voltar = f"{request.path}?{urlencode({'categoria': servico.categoria, 'servico': servico.id, 'data': dia.isoformat()})}"

        if not nome or len(whatsapp) < 10:
            messages.error(request, "Informe seu nome e um WhatsApp válido (com DDD).")
            return redirect(voltar)

        livres = calcular_horarios_livres(profissional, servico, dia)
        livres_texto = [h.strftime("%H:%M") for h in livres]

        if hora_texto not in livres_texto:
            messages.error(
                request,
                "Esse horário não está mais disponível. Por favor, escolha outro.",
            )
            return redirect(voltar)

        hora_inicio = datetime.strptime(hora_texto, "%H:%M").time()

        agendamento = Agendamento.objects.create(
            profissional=profissional,
            servico=servico,
            cliente_nome=nome,
            cliente_whatsapp=whatsapp,
            data=dia,
            hora_inicio=hora_inicio,
        )

        request.session["ultimo_agendamento"] = agendamento.id
        return redirect("agenda:agendar", slug=slug)

    agendamento = None
    link_whatsapp = None

    agendamento_id = request.session.pop("ultimo_agendamento", None)
    if agendamento_id:
        agendamento = (
            Agendamento.objects
            .select_related("servico")
            .filter(id=agendamento_id, profissional=profissional)
            .first()
        )
        if agendamento:
            link_whatsapp = montar_link_whatsapp(profissional, agendamento)

    servico_selecionado = buscar_servico(
        profissional,
        request.GET.get("servico")
    )

    categoria_selecionada = request.GET.get("categoria", "")

    categorias_validas = [codigo for codigo, nome in categorias]

    if servico_selecionado:
        categoria_selecionada = servico_selecionado.categoria

    if categoria_selecionada not in categorias_validas:
        categoria_selecionada = ""

    servicos = todos_servicos
    if categoria_selecionada:
        servicos = servicos.filter(categoria=categoria_selecionada)
    else:
        servicos = servicos.none()

    dia = ler_data(request.GET.get("data")) or hoje

    if dia < hoje:
        messages.warning(request, "Essa data já passou. Mostrando os horários de hoje.")
        dia = hoje

    horarios = []
    if servico_selecionado:
        horarios = calcular_horarios_livres(
            profissional,
            servico_selecionado,
            dia
        )

    contexto = {
        "profissional": profissional,
        "servicos": servicos,
        "categorias": categorias,
        "categoria_selecionada": categoria_selecionada,
        "servico_selecionado": servico_selecionado,
        "data_selecionada": dia.isoformat(),
        "hoje": hoje.isoformat(),
        "horarios": horarios,
        "agendamento": agendamento,
        "link_whatsapp": link_whatsapp,
    }

    return render(request, "agenda/agendar.html", contexto)

def inicio(request):
    profissionais = Profissional.objects.all()
    return render(
        request,
        "agenda/inicio.html",
        {"profissionais": profissionais}
        "categorias": categorias,
        "categoria_selecionada": categoria_selecionada,
    )