from decimal import Decimal, ROUND_HALF_UP

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import Q
from django.http import JsonResponse
from django.shortcuts import redirect, render
from django.views.decorators.http import require_GET

from apps.clientes.models import Cliente
from apps.estoque.models import MovimentacaoEstoque
from apps.produtos.models import Produto
from apps.usuarios.models import registrar_auditoria
from apps.usuarios.permissoes import exigir_permissao
from .forms import ItemVendaFormSet, VendaForm
from .models import ItemVenda, Venda


DESCONTO_PERCENTUAL = Decimal('0.05')


def registrar_venda(request, linhas, cliente, forma_pagamento, aplicar_desconto=False, desconto_valor=None):
    """Grava Venda, ItemVenda, MovimentacaoEstoque e auditoria em uma única transação."""
    with transaction.atomic():
        ids_produtos = {linha['produto'].pk for linha in linhas}
        produtos = {
            produto.pk: produto
            for produto in Produto.objects.select_for_update()
            .filter(pk__in=ids_produtos)
            .order_by('pk')
        }

        quantidades = {}
        for linha in linhas:
            produto_id = linha['produto'].pk
            quantidades[produto_id] = quantidades.get(produto_id, 0) + linha['quantidade']

        subtotal = Decimal('0.00')
        for produto_id, quantidade in quantidades.items():
            produto = produtos[produto_id]
            if produto.quantidade_estoque < quantidade:
                raise ValidationError(f'Estoque insuficiente para {produto.nome_produto}.')
            subtotal += produto.preco_venda * quantidade

        if aplicar_desconto and desconto_valor:
            raise ValidationError('Use o desconto de 5% ou um valor em reais, não os dois.')

        desconto = Decimal('0.00')
        if desconto_valor:
            if desconto_valor < 0:
                raise ValidationError('O desconto não pode ser negativo.')
            if desconto_valor > subtotal:
                raise ValidationError('O desconto não pode ser maior que o total da venda.')
            desconto = desconto_valor
        elif aplicar_desconto:
            desconto = (subtotal * DESCONTO_PERCENTUAL).quantize(
                Decimal('0.01'), rounding=ROUND_HALF_UP,
            )

        venda = Venda.objects.create(
            funcionario=request.user,
            cliente=cliente,
            forma_pagamento=forma_pagamento,
            desconto_aplicado=desconto,
            valor_total=subtotal - desconto,
        )

        for produto_id, quantidade in quantidades.items():
            produto = produtos[produto_id]
            ItemVenda.objects.create(
                venda=venda,
                produto=produto,
                quantidade=quantidade,
                preco_unitario=produto.preco_venda,
            )
            produto.quantidade_estoque -= quantidade
            produto.save(update_fields=['quantidade_estoque'])
            MovimentacaoEstoque.objects.create(
                produto=produto,
                tipo=MovimentacaoEstoque.Tipo.SAIDA,
                quantidade=quantidade,
                motivo=f'Saída da venda #{venda.pk}',
            )

        registrar_auditoria(
            request, 'venda_criada', f'Registrou a venda #{venda.pk}.',
            entidade='venda', entidade_id=venda.pk,
            detalhes={
                'valor_total': str(venda.valor_total),
                'desconto': str(desconto),
                'forma_pagamento': venda.get_forma_pagamento_display(),
                'quantidade_itens': sum(quantidades.values()),
                'cliente': cliente.nome_cliente if cliente else None,
            },
        )

    return venda


@login_required
@exigir_permissao('vendas')
def nova_venda(request):
    pode_descontar_valor = request.user.is_superuser

    carrinho = request.session.get('carrinho_venda', {})
    # Compatibilidade caso ainda exista formato antigo em lista na sessão
    if isinstance(carrinho, list):
        carrinho = {str(pid): 1 for pid in carrinho}

    # 1. Adiciona produto vindo pela URL (?produto=ID&qtd=1), pelo catálogo ou pelo popup
    produto_id = request.GET.get('produto')
    if produto_id and produto_id.isdigit():
        pid = int(produto_id)
        qtd_param = request.GET.get('qtd', '1')
        qtd = int(qtd_param) if qtd_param.isdigit() and int(qtd_param) > 0 else 1

        produto = Produto.objects.filter(pk=pid, ativo=True, quantidade_estoque__gt=0).first()
        if produto:
            chave = str(pid)
            atual = int(carrinho.get(chave, 0))
            nova_qtd = min(atual + qtd, produto.quantidade_estoque)
            carrinho[chave] = nova_qtd
            request.session['carrinho_venda'] = carrinho
            request.session.modified = True

        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            return JsonResponse({
                'ok': True,
                'total_itens': sum(int(v) for v in carrinho.values()),
                'qtd_produto': carrinho.get(str(pid), 0),
                'produto': produto.nome_produto if produto else '',
            })
        return redirect('nova_venda')

    # 2. Remove um produto específico do carrinho (?remover=ID)
    remover_id = request.GET.get('remover')
    if remover_id and remover_id.isdigit():
        chave = str(int(remover_id))
        if chave in carrinho:
            del carrinho[chave]
            request.session['carrinho_venda'] = carrinho
            request.session.modified = True
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            return JsonResponse({'ok': True})
        return redirect('nova_venda')

    # 3. Limpa todos os itens da sessão (?limpar=1)
    if request.GET.get('limpar') == '1':
        request.session.pop('carrinho_venda', None)
        return redirect('nova_venda')

    itens_initial = (
        [{'produto': int(pid), 'quantidade': int(qtd)} for pid, qtd in carrinho.items() if str(pid).isdigit()]
        if carrinho else None
    )

    form = VendaForm(
        request.POST or None,
        usuario=request.user,
        initial={'cliente': request.GET.get('cliente')},
    )
    itens_formset = ItemVendaFormSet(
        request.POST or None,
        prefix='itens',
        initial=None if request.method == 'POST' else itens_initial,
    )

    if request.method == 'POST' and form.is_valid() and itens_formset.is_valid():
        linhas = [
            linha.cleaned_data for linha in itens_formset.forms
            if linha.cleaned_data.get('produto') and linha.cleaned_data.get('quantidade')
        ]
        if not linhas:
            form.add_error(None, 'Adicione pelo menos um produto à venda.')
        else:
            dados = form.cleaned_data

            # Regra no servidor: o valor livre só é lido para administradores.
            desconto_valor = dados.get('desconto_valor') if pode_descontar_valor else None

            try:
                registrar_venda(
                    request,
                    linhas,
                    dados['cliente'],
                    dados['forma_pagamento'],
                    aplicar_desconto=dados.get('aplicar_desconto', False),
                    desconto_valor=desconto_valor,
                )
            except ValidationError as erro:
                form.add_error(None, erro.message)
            else:
                request.session.pop('carrinho_venda', None)
                messages.success(request, 'Venda registrada e estoque atualizado.')
                return redirect('nova_venda')

    cliente_inicial = None
    if request.method == 'POST' and request.POST.get('cliente', '').isdigit():
        cliente_inicial = Cliente.objects.filter(pk=request.POST['cliente']).first()

    ids_carrinho = [int(pid) for pid in carrinho.keys() if str(pid).isdigit()]
    produtos_carrinho = Produto.objects.filter(pk__in=ids_carrinho, ativo=True)
    mapa_produtos = {p.pk: p for p in produtos_carrinho}
    itens_carrinho = [
        {
            'produtoId': mapa_produtos[int(pid)].pk,
            'nome': mapa_produtos[int(pid)].nome_produto,
            'preco': float(mapa_produtos[int(pid)].preco_venda),
            'quantidade': min(int(qtd), mapa_produtos[int(pid)].quantidade_estoque),
        }
        for pid, qtd in carrinho.items()
        if int(pid) in mapa_produtos
    ]

    return render(request, 'estrela_modas/nova_venda.html', {
        'form': form,
        'itens_formset': itens_formset,
        'vendas_recentes': Venda.objects.select_related('cliente')[:5],
        'cliente_inicial': cliente_inicial,
        'pode_descontar_valor': pode_descontar_valor,
        'itens_carrinho': itens_carrinho,
    })


@login_required
@exigir_permissao('vendas')
@require_GET
def buscar_clientes(request):
    termo = request.GET.get('q', '').strip()
    clientes = Cliente.objects.all()
    if termo:
        clientes = clientes.filter(nome_cliente__icontains=termo)
    clientes = clientes.order_by('nome_cliente')[:20]
    return JsonResponse({
        'resultados': [{'id': cliente.pk, 'nome': cliente.nome_cliente} for cliente in clientes],
    })


@login_required
@exigir_permissao('vendas')
@require_GET
def buscar_produtos(request):
    termo = request.GET.get('q', '').strip()
    produtos = Produto.objects.filter(ativo=True)
    if termo:
        produtos = produtos.filter(Q(nome_produto__icontains=termo) | Q(sku__icontains=termo))
    produtos = produtos.order_by('nome_produto')[:20]
    return JsonResponse({
        'resultados': [
            {
                'id': produto.pk,
                'nome': produto.nome_produto,
                'sku': produto.sku,
                'preco': float(produto.preco_venda),
                'estoque': produto.quantidade_estoque,
            }
            for produto in produtos
        ],
    })