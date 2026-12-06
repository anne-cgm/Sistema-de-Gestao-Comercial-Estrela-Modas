from decimal import Decimal

from dateutil.relativedelta import relativedelta
from django.contrib.auth.decorators import login_required
from django.db.models import Count, DecimalField, ExpressionWrapper, F, Sum
from django.shortcuts import render
from django.utils import timezone

from apps.estoque.models import Compra
from apps.produtos.models import Produto
from apps.usuarios.permissoes import exigir_permissao
from apps.vendas.models import ItemVenda, Venda


PERIODOS = {
    '1m': ('1 mês', 1),
    '3m': ('3 meses', 3),
    '6m': ('6 meses', 6),
    '1a': ('1 ano', 12),
}


def formatar_moeda(valor):
    valor = Decimal(str(valor or 0))
    texto = f'{valor:,.2f}'
    return 'R$ ' + texto.replace(',', 'X').replace('.', ',').replace('X', '.')


def obter_intervalo(chave):
    """Devolve a chave válida, o rótulo, a data inicial e a data final do período."""
    chave = chave if chave in PERIODOS else '1m'
    rotulo, meses = PERIODOS[chave]
    fim = timezone.now()
    inicio = fim - relativedelta(months=meses)
    return chave, rotulo, inicio, fim


@login_required
@exigir_permissao('relatorios')
def relatorios(request):
    periodo, periodo_rotulo, inicio, fim = obter_intervalo(request.GET.get('periodo'))

    vendas = Venda.objects.filter(data_venda__gte=inicio, data_venda__lte=fim)
    itens = ItemVenda.objects.filter(venda__data_venda__gte=inicio, venda__data_venda__lte=fim)
    compras = Compra.objects.filter(data_chegada__gte=inicio, data_chegada__lte=fim)

    resumo = vendas.aggregate(total=Sum('valor_total'), quantidade=Count('pk'))
    total_vendas = resumo['total'] or Decimal('0.00')
    quantidade_vendas = resumo['quantidade'] or 0
    total_compras = compras.aggregate(total=Sum('valor_total'))['total'] or Decimal('0.00')
    resultado = total_vendas - total_compras

    ranking = list(
        itens.values('produto__nome_produto')
        .annotate(
            quantidade_total=Sum('quantidade'),
            valor_total=Sum(ExpressionWrapper(
                F('quantidade') * F('preco_unitario'),
                output_field=DecimalField(max_digits=12, decimal_places=2),
            )),
        )
        .order_by('-quantidade_total')[:10]
    )
    produto_top = None
    if ranking:
        primeiro = ranking[0]
        produto_top = {
            'nome': primeiro['produto__nome_produto'],
            'quantidade': primeiro['quantidade_total'],
            'valor': formatar_moeda(primeiro['valor_total']),
        }

    estoque_baixo = Produto.objects.filter(ativo=True, quantidade_estoque=1).order_by('nome_produto')

    vendas_lista = [
        {
            'cliente': venda.cliente.nome_cliente if venda.cliente else 'Consumidor não identificado',
            'data': timezone.localtime(venda.data_venda).strftime('%d/%m/%Y %H:%M'),
            'forma': venda.get_forma_pagamento_display(),
            'desconto': formatar_moeda(venda.desconto_aplicado),
            'total': formatar_moeda(venda.valor_total),
        }
        for venda in vendas.select_related('cliente').order_by('-data_venda')[:100]
    ]

    compras_lista = [
        {
            'fornecedor': compra.fornecedor_nome or 'Fornecedor não informado',
            'nota': compra.numero_nota_fiscal,
            'data': timezone.localtime(compra.data_chegada).strftime('%d/%m/%Y'),
            'total': formatar_moeda(compra.valor_total),
        }
        for compra in compras.order_by('-data_chegada')[:50]
    ]

    contexto = {
        'periodo': periodo,
        'periodo_rotulo': periodo_rotulo,
        'total_vendas': formatar_moeda(total_vendas),
        'quantidade_vendas': quantidade_vendas,
        'produto_top': produto_top,
        'ranking': ranking,
        'estoque_baixo': estoque_baixo,
        'vendas_lista': vendas_lista,
        'ganhos': formatar_moeda(total_vendas),
        'gastos': formatar_moeda(total_compras),
        'resultado': formatar_moeda(resultado),
        'compras_lista': compras_lista,
    }
    return render(request, 'estrela_modas/relatorios.html', contexto)