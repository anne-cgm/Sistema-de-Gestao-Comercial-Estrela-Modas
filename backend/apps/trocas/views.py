import json
from decimal import Decimal

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.db.models import Q
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render

from apps.clientes.forms import ClienteForm
from apps.clientes.models import Cliente, MovimentacaoCredito
from apps.estoque.models import MovimentacaoEstoque
from apps.produtos.models import Produto
from apps.usuarios.models import registrar_auditoria
from apps.usuarios.permissoes import exigir_permissao
from apps.vendas.models import ItemVenda, Venda

from .forms import TrocaForm
from .models import Troca


@login_required
@exigir_permissao('trocas', acoes_por_metodo={'GET': 'ler', 'POST': 'editar'})
def trocas(request):
    form = TrocaForm(request.POST or None)
    cliente_form = ClienteForm(
        request.POST or None,
        prefix='cliente',
    )

    if request.method == 'POST' and form.is_valid():
        dados = form.cleaned_data
        venda_selecionada = dados['venda']

        # Se a venda não tiver cliente, exige o cadastro.
        if not venda_selecionada.cliente and not cliente_form.is_valid():
            pass
        else:
            try:
                with transaction.atomic():
                    venda = Venda.objects.select_for_update().get(
                        pk=venda_selecionada.pk
                    )

                    if venda.cliente_id:
                        cliente = Cliente.objects.select_for_update().get(
                            pk=venda.cliente_id
                        )
                    else:
                        cliente = cliente_form.save()
                        venda.cliente = cliente
                        venda.save(update_fields=['cliente'])

                    devolvido = Produto.objects.select_for_update().get(
                        pk=dados['produto_devolvido'].pk
                    )

                    entregue = None
                    if dados['produto_entregue']:
                        entregue = Produto.objects.select_for_update().get(
                            pk=dados['produto_entregue'].pk
                        )

                        if entregue.pk == devolvido.pk:
                            raise ValueError(
                                'O produto entregue deve ser diferente do produto devolvido.'
                            )

                        if entregue.quantidade_estoque < 1:
                            raise ValueError(
                                'Não há estoque disponível do produto escolhido.'
                            )

                    item_venda = ItemVenda.objects.select_for_update().filter(
                        venda=venda,
                        produto=devolvido,
                    ).first()

                    if not item_venda:
                        raise ValueError(
                            'O produto devolvido não pertence à venda informada.'
                        )

                    trocas_anteriores = Troca.objects.filter(
                        venda=venda,
                        produto_devolvido=devolvido,
                    ).count()

                    if trocas_anteriores >= item_venda.quantidade:
                        raise ValueError(
                            'Todas as unidades desse produto já foram devolvidas.'
                        )

                    preco_devolvido = item_venda.preco_unitario
                    preco_entregue = (
                        entregue.preco_venda if entregue else Decimal('0.00')
                    )

                    diferenca = preco_devolvido - preco_entregue
                    credito_utilizado = dados['credito_utilizado'] or Decimal('0.00')
                    saldo_credito = cliente.saldo_credito
                    valor_a_pagar = max(-diferenca, Decimal('0.00'))

                    if diferenca >= 0 and credito_utilizado > 0:
                        raise ValueError(
                            'Não é possível utilizar crédito quando a troca gera crédito para o cliente.'
                        )

                    if credito_utilizado > valor_a_pagar:
                        raise ValueError(
                            'O crédito utilizado não pode ser maior que a diferença da troca.'
                        )

                    if credito_utilizado > saldo_credito:
                        raise ValueError(
                            'O cliente não possui saldo de crédito suficiente.'
                        )

                    valor_pago = valor_a_pagar - credito_utilizado
                    forma_pagamento = dados['forma_pagamento']

                    if valor_pago > 0 and not forma_pagamento:
                        raise ValueError(
                            'Selecione a forma de pagamento da diferença.'
                        )

                    troca = form.save(commit=False)
                    troca.venda = venda
                    troca.cliente = cliente
                    troca.preco_produto_devolvido = preco_devolvido
                    troca.preco_produto_entregue = preco_entregue
                    troca.cupom_credito = max(diferenca, Decimal('0.00'))
                    troca.credito_utilizado = credito_utilizado
                    troca.valor_pago = valor_pago
                    troca.forma_pagamento = forma_pagamento if valor_pago > 0 else ''
                    troca.save()

                    if diferenca > 0:
                        MovimentacaoCredito.objects.create(
                            cliente=cliente,
                            venda=venda,
                            troca=troca,
                            tipo=MovimentacaoCredito.Tipo.GERADO,
                            valor=diferenca,
                            saldo_apos=saldo_credito + diferenca,
                        )
                    elif credito_utilizado > 0:
                        MovimentacaoCredito.objects.create(
                            cliente=cliente,
                            venda=venda,
                            troca=troca,
                            tipo=MovimentacaoCredito.Tipo.UTILIZADO,
                            valor=credito_utilizado,
                            saldo_apos=saldo_credito - credito_utilizado,
                        )

                    devolvido.quantidade_estoque += 1
                    devolvido.save(update_fields=['quantidade_estoque'])

                    MovimentacaoEstoque.objects.create(
                        produto=devolvido,
                        tipo=MovimentacaoEstoque.Tipo.ENTRADA,
                        quantidade=1,
                        motivo=f'Devolução da troca #{troca.pk}',
                    )

                    if entregue:
                        entregue.quantidade_estoque -= 1
                        entregue.save(update_fields=['quantidade_estoque'])

                        MovimentacaoEstoque.objects.create(
                            produto=entregue,
                            tipo=MovimentacaoEstoque.Tipo.SAIDA,
                            quantidade=1,
                            motivo=f'Produto entregue na troca #{troca.pk}',
                        )
                    registrar_auditoria(
                        request,
                        'troca_registrada',
                        f'Registrou a troca #{troca.pk}.',
                        entidade='troca',
                        entidade_id=troca.pk,
                        detalhes={
                            'cliente': cliente.nome_cliente,
                            'produto_devolvido': devolvido.nome_produto,
                            'produto_entregue': entregue.nome_produto if entregue else None,
                            'credito_gerado': str(troca.cupom_credito),
                            'credito_utilizado': str(troca.credito_utilizado),
                            'valor_pago': str(troca.valor_pago),
                            'forma_pagamento': troca.get_forma_pagamento_display() if troca.forma_pagamento else None,
                        },
                    )
            except ValueError as erro:
                form.add_error(None, str(erro))
            else:
                if troca.cupom_credito > 0:
                    messages.success(
                        request,
                        f'Troca #{troca.pk} registrada! Cupom de crédito de R$ {troca.cupom_credito:.2f} emitido.',
                    )
                    return redirect('cupom_credito', troca_id=troca.pk)

                messages.success(request, 'Troca registrada e estoque atualizado.')
                return redirect('trocas')

    # Dados auxiliares para simulação em tempo real e consulta rápida no front-end
    produtos_map = {
        p.id: {
            'id': p.id,
            'nome': p.nome_produto,
            'sku': p.sku,
            'tamanho': p.tamanho,
            'cor': p.cor,
            'preco': float(p.preco_venda),
            'estoque': p.quantidade_estoque,
        }
        for p in Produto.objects.filter(ativo=True)
    }

    vendas_map = {}
    for v in Venda.objects.select_related('cliente').prefetch_related('itens__produto'):
        vendas_map[v.id] = {
            'cliente_nome': v.cliente.nome_cliente if v.cliente else '',
            'saldo_credito': float(v.cliente.saldo_credito) if v.cliente else 0.0,
            'itens': {
                item.produto_id: float(item.preco_unitario)
                for item in v.itens.all()
            },
        }

    return render(request, 'estrela_modas/trocas.html', {
        'form': form,
        'cliente_form': cliente_form,
        'registros': Troca.objects.select_related(
            'cliente',
            'venda',
            'produto_devolvido',
            'produto_entregue',
        )[:10],
        'produtos_json': json.dumps(produtos_map),
        'vendas_json': json.dumps(vendas_map),
    })


@login_required
@exigir_permissao('trocas')
def consultar_peca_qr(request):
    """Consulta uma peça pelo conteúdo do QR Code, SKU ou ID do produto."""
    codigo = request.GET.get('codigo', '').strip()
    if not codigo:
        return JsonResponse({'encontrado': False, 'erro': 'Informe ou escaneie o código QR.'}, status=400)

    # Aceita SKU direto, ID numérico ou texto formatado de etiqueta (ex: "SKU: VEST-001" ou URL /produtos/5/)
    termo = codigo
    if 'SKU:' in codigo.upper():
        for parte in codigo.splitlines():
            if 'SKU:' in parte.upper():
                termo = parte.split(':', 1)[1].strip()
                break
    elif '/produtos/' in codigo:
        partes = [p for p in codigo.strip('/').split('/') if p.isdigit()]
        if partes:
            termo = partes[-1]

    filtro = Q(sku__iexact=termo)
    if termo.isdigit():
        filtro |= Q(pk=int(termo))

    produto = Produto.objects.filter(filtro, ativo=True).first()
    if not produto:
        produto = Produto.objects.filter(
            Q(sku__icontains=termo) | Q(nome_produto__icontains=termo),
            ativo=True,
        ).first()

    if not produto:
        return JsonResponse(
            {'encontrado': False, 'erro': f'Nenhuma peça encontrada para "{codigo}".'},
            status=404,
        )

    return JsonResponse({
        'encontrado': True,
        'produto': {
            'id': produto.id,
            'nome': produto.nome_produto,
            'sku': produto.sku,
            'categoria': produto.categoria,
            'tamanho': produto.tamanho,
            'cor': produto.cor,
            'preco_venda': f'{produto.preco_venda:.2f}',
            'preco_num': float(produto.preco_venda),
            'quantidade_estoque': produto.quantidade_estoque,
            'estoque_baixo': produto.estoque_baixo,
            'imagem_url': produto.imagem.url if produto.imagem else '',
        },
    })


@login_required
@exigir_permissao('trocas')
def cupom_credito(request, troca_id):
    """Exibe o comprovante / cupom de crédito emitido na troca para impressão."""
    troca = get_object_or_404(
        Troca.objects.select_related('cliente', 'venda', 'produto_devolvido', 'produto_entregue'),
        pk=troca_id,
    )
    codigo_cupom = f'CUPOM-EM-{troca.pk:05d}'
    return render(request, 'estrela_modas/cupom_credito.html', {
        'troca': troca,
        'codigo_cupom': codigo_cupom,
    })
