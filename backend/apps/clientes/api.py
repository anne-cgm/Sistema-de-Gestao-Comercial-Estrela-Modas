"""Endpoints JSON para clientes, débitos e saldo de crédito."""

import json
from decimal import Decimal, InvalidOperation
from functools import wraps

from django.db import transaction
from django.http import JsonResponse
from django.utils import timezone
from django.views.decorators.http import require_http_methods

from apps.usuarios.permissoes import (
    ACOES_POR_METODO,
    funcionario_tem_permissao,
)
from apps.vendas.models import Venda

from .forms import ClienteForm, PagamentoDebitoForm
from .models import Cliente, MovimentacaoCredito, PagamentoDebito


def _api_com_permissao(chave, *, acoes_por_metodo=None):
    """Aplica autenticação e permissões com respostas JSON apropriadas à API."""
    def decorar(view):
        @wraps(view)
        def verificar(request, *args, **kwargs):
            if not request.user.is_authenticated:
                return JsonResponse({'erro': 'É necessário entrar no sistema.'}, status=401)
            acao = (acoes_por_metodo or ACOES_POR_METODO).get(request.method)
            if not request.user.is_superuser and not funcionario_tem_permissao(
                chave, acao
            ):
                return JsonResponse({'erro': 'Seu perfil não tem acesso a este recurso.'}, status=403)
            return view(request, *args, **kwargs)
        return verificar
    return decorar


def _ler_json(request):
    try:
        dados = json.loads(request.body or '{}')
    except (json.JSONDecodeError, UnicodeDecodeError):
        return None
    return dados if isinstance(dados, dict) else None


def _erro_json(mensagem, status=400, **detalhes):
    return JsonResponse({'erro': mensagem, **detalhes}, status=status)


def _serializar_cliente(cliente):
    return {
        'id': cliente.pk,
        'nome': cliente.nome_cliente,
        'telefone': cliente.telefone,
        'saldo_devedor': f'{cliente.saldo_devedor:.2f}',
        'saldo_credito': f'{cliente.saldo_credito:.2f}',
        'criado_em': timezone.localtime(cliente.criado_em).isoformat(),
    }


def _serializar_pagamento(pagamento):
    return {
        'id': pagamento.pk,
        'venda_id': pagamento.venda_id,
        'valor': f'{pagamento.valor:.2f}',
        'forma_pagamento': pagamento.forma_pagamento,
        'data_pagamento': timezone.localtime(pagamento.data_pagamento).isoformat(),
        'observacoes': pagamento.observacoes,
    }


def _serializar_debito(venda):
    return {
        'venda_id': venda.pk,
        'cliente': _serializar_cliente(venda.cliente) if venda.cliente_id else None,
        'data_venda': timezone.localtime(venda.data_venda).isoformat(),
        'valor_original': f'{venda.valor_total:.2f}',
        'total_pago': f'{venda.total_pago:.2f}',
        'saldo_devedor': f'{venda.saldo_devedor:.2f}',
        'situacao': venda.situacao_debito,
        'pagamentos': [_serializar_pagamento(p) for p in venda.pagamentos.all()],
    }


@require_http_methods(['GET', 'POST'])
@_api_com_permissao('clientes', acoes_por_metodo={'GET': 'ler', 'POST': 'inserir'})
def api_clientes(request):
    if request.method == 'GET':
        clientes = Cliente.objects.order_by('nome_cliente', 'pk')
        busca = request.GET.get('q', '').strip()
        if busca:
            from django.db.models import Q
            clientes = clientes.filter(Q(nome_cliente__icontains=busca) | Q(telefone__icontains=busca))
        return JsonResponse({'clientes': [_serializar_cliente(c) for c in clientes]})

    dados = _ler_json(request)
    if dados is None:
        return _erro_json('O corpo da solicitação precisa ser um JSON válido.')
    form = ClienteForm(data={
        'nome_cliente': dados.get('nome', ''),
        'telefone': dados.get('telefone', ''),
    })
    if not form.is_valid():
        return JsonResponse({'erros': form.errors.get_json_data()}, status=400)
    cliente = form.save()
    return JsonResponse({'cliente': _serializar_cliente(cliente)}, status=201)


@require_http_methods(['GET', 'PATCH', 'DELETE'])
@_api_com_permissao('clientes', acoes_por_metodo={
    'GET': 'ler', 'PATCH': 'editar', 'DELETE': 'excluir',
})
def api_cliente_detalhe(request, pk):
    try:
        cliente = Cliente.objects.get(pk=pk)
    except Cliente.DoesNotExist:
        return _erro_json('Cliente não encontrado.', status=404)

    if request.method == 'GET':
        return JsonResponse({'cliente': _serializar_cliente(cliente)})

    if request.method == 'PATCH':
        dados = _ler_json(request)
        if dados is None:
            return _erro_json('O corpo da solicitação precisa ser um JSON válido.')
        if not any(campo in dados for campo in ('nome', 'telefone')):
            return _erro_json('Informe ao menos um campo para atualizar.')
        form = ClienteForm(data={
            'nome_cliente': dados.get('nome', cliente.nome_cliente),
            'telefone': dados.get('telefone', cliente.telefone),
        }, instance=cliente)
        if not form.is_valid():
            return JsonResponse({'erros': form.errors.get_json_data()}, status=400)
        return JsonResponse({'cliente': _serializar_cliente(form.save())})

    if cliente.saldo_devedor > 0:
        return _erro_json('Não é possível excluir cliente com débitos pendentes.', status=409)
    if cliente.saldo_credito > 0:
        return _erro_json('Não é possível excluir cliente com crédito disponível.', status=409)
    cliente.delete()
    return JsonResponse({'excluido': True, 'id': pk})


@require_http_methods(['GET'])
@_api_com_permissao('clientes')
def api_credito_cliente(request, pk):
    try:
        cliente = Cliente.objects.get(pk=pk)
    except Cliente.DoesNotExist:
        return _erro_json('Cliente não encontrado.', status=404)
    movimentacoes = cliente.movimentacoes_credito.select_related('venda', 'troca', 'pagamento')
    return JsonResponse({
        'cliente_id': cliente.pk,
        'saldo': f'{cliente.saldo_credito:.2f}',
        'movimentacoes': [{
            'id': m.pk,
            'tipo': m.tipo,
            'valor': f'{m.valor:.2f}',
            'saldo_apos': f'{m.saldo_apos:.2f}',
            'data': timezone.localtime(m.data_movimentacao).isoformat(),
            'venda_id': m.venda_id,
            'troca_id': m.troca_id,
            'pagamento_id': m.pagamento_id,
        } for m in movimentacoes],
    })


@require_http_methods(['GET'])
@_api_com_permissao('debitos')
def api_debitos(request):
    vendas = Venda.objects.filter(
        forma_pagamento=Venda.FormaPagamento.FIADO,
    ).select_related('cliente').prefetch_related('pagamentos').order_by('-data_venda', '-pk')
    cliente_id = request.GET.get('cliente_id')
    if cliente_id:
        if not cliente_id.isdigit():
            return _erro_json('cliente_id precisa ser um número inteiro.')
        vendas = vendas.filter(cliente_id=int(cliente_id))
    vendas = [v for v in vendas if v.saldo_devedor > 0]
    return JsonResponse({
        'debitos': [_serializar_debito(v) for v in vendas],
        'total_pendente': f'{sum((v.saldo_devedor for v in vendas), Decimal("0.00")):.2f}',
    })


@require_http_methods(['GET', 'POST'])
@_api_com_permissao('debitos', acoes_por_metodo={'GET': 'ler', 'POST': 'editar'})
def api_debito_pagamentos(request, pk):
    try:
        venda = Venda.objects.select_related('cliente').prefetch_related('pagamentos').get(pk=pk)
    except Venda.DoesNotExist:
        return _erro_json('Débito não encontrado.', status=404)

    if request.method == 'GET':
        if venda.forma_pagamento != Venda.FormaPagamento.FIADO:
            return _erro_json('A venda informada não é fiada.', status=409)
        return JsonResponse({
            'debito': _serializar_debito(venda),
            'pagamentos': [_serializar_pagamento(p) for p in venda.pagamentos.all()],
        })

    dados = _ler_json(request)
    if dados is None:
        return _erro_json('O corpo da solicitação precisa ser um JSON válido.')
    try:
        valor = Decimal(str(dados.get('valor', '')))
        valor_credito = Decimal(str(dados.get('valor_credito', '0')))
    except (InvalidOperation, TypeError, ValueError):
        return _erro_json('Informe valores monetários válidos.', campos={'valor': 'Inválido.'})
    if not valor.is_finite() or not valor_credito.is_finite():
        return _erro_json('Informe valores monetários válidos.')

    form = PagamentoDebitoForm(data={
        'venda': str(pk),
        'valor': str(valor),
        'valor_credito': str(valor_credito),
        'forma_pagamento_restante': dados.get('forma_pagamento_restante', ''),
        'observacoes': dados.get('observacoes', ''),
    })
    if not form.is_valid():
        return JsonResponse({'erros': form.errors.get_json_data()}, status=400)

    dados_form = form.cleaned_data
    with transaction.atomic():
        venda = Venda.objects.select_for_update().select_related('cliente').get(pk=pk)
        cliente = None
        if venda.cliente_id:
            cliente = Cliente.objects.select_for_update().get(pk=venda.cliente_id)
        valor_total = dados_form['valor']
        credito = dados_form['valor_credito'] or Decimal('0.00')
        if venda.forma_pagamento != Venda.FormaPagamento.FIADO or venda.saldo_devedor <= 0:
            return _erro_json('O débito não está mais em aberto.', status=409)
        if valor_total > venda.saldo_devedor:
            return _erro_json('O valor ultrapassa o saldo atual do débito.', status=409)
        if credito > 0 and (cliente is None or credito > cliente.saldo_credito):
            return _erro_json('O cliente não possui crédito suficiente.', status=409)

        pagamentos = []
        saldo_credito = cliente.saldo_credito if cliente else Decimal('0.00')
        if credito > 0:
            pagamento_credito = PagamentoDebito.objects.create(
                venda=venda,
                valor=credito,
                forma_pagamento=PagamentoDebito.FormaPagamento.CREDITO_LOJA,
                observacoes=dados_form['observacoes'],
            )
            pagamentos.append(pagamento_credito)
            MovimentacaoCredito.objects.create(
                cliente=cliente,
                venda=venda,
                pagamento=pagamento_credito,
                tipo=MovimentacaoCredito.Tipo.UTILIZADO,
                valor=credito,
                saldo_apos=saldo_credito - credito,
            )
        restante = valor_total - credito
        if restante > 0:
            pagamentos.append(PagamentoDebito.objects.create(
                venda=venda,
                valor=restante,
                forma_pagamento=dados_form['forma_pagamento_restante'],
                observacoes=dados_form['observacoes'],
            ))

    venda.refresh_from_db()
    venda = Venda.objects.select_related('cliente').prefetch_related('pagamentos').get(pk=pk)
    return JsonResponse({
        'pagamentos': [_serializar_pagamento(p) for p in pagamentos],
        'debito': _serializar_debito(venda),
    }, status=201)
