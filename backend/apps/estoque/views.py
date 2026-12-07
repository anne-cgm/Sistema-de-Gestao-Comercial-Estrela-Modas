from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.db.models import F, Q
from django.shortcuts import redirect, render

from apps.produtos.models import Produto
from apps.usuarios.permissoes import exigir_permissao
from .forms import CompraEntradaForm, CompraLoteForm
from .models import Compra, ItemCompra, MovimentacaoEstoque


@login_required
@exigir_permissao('estoque')
def estoque(request):
    """Controla entradas/saídas manuais, exibe alertas de nível mínimo e histórico."""
    if request.method == 'POST':
        produto_id = request.POST.get('produto_id')
        tipo_form = request.POST.get('tipo', '').strip().upper()
        motivo = request.POST.get('motivo', '').strip()

        try:
            quantidade = int(request.POST.get('quantidade', 0))
        except (TypeError, ValueError):
            quantidade = 0

        if not produto_id or tipo_form not in ('ENTRADA', 'SAIDA'):
            messages.error(request, 'Selecione um produto e um tipo de movimentação válido.')
            return redirect('estoque')

        if quantidade <= 0:
            messages.error(request, 'A quantidade deve ser maior que zero.')
            return redirect('estoque')

        tipo_model = (
            MovimentacaoEstoque.Tipo.ENTRADA
            if tipo_form == 'ENTRADA'
            else MovimentacaoEstoque.Tipo.SAIDA
        )

        try:
            with transaction.atomic():
                produto = Produto.objects.select_for_update().get(pk=produto_id, ativo=True)

                if tipo_form == 'SAIDA' and produto.quantidade_estoque < quantidade:
                    messages.error(
                        request,
                        f'Estoque insuficiente para {produto.nome_produto} (disponível: {produto.quantidade_estoque} un.).'
                    )
                    return redirect('estoque')

                if tipo_form == 'ENTRADA':
                    produto.quantidade_estoque += quantidade
                else:
                    produto.quantidade_estoque -= quantidade

                produto.save(update_fields=['quantidade_estoque'])

                MovimentacaoEstoque.objects.create(
                    produto=produto,
                    tipo=tipo_model,
                    quantidade=quantidade,
                    motivo=motivo or ('Entrada manual no estoque' if tipo_form == 'ENTRADA' else 'Saída manual no estoque'),
                )
        except Produto.DoesNotExist:
            messages.error(request, 'Produto não encontrado ou inativo.')
            return redirect('estoque')

        acao = 'Entrada' if tipo_form == 'ENTRADA' else 'Saída'
        messages.success(request, f'{acao} de {quantidade} un. registrada para {produto.nome_produto}.')
        return redirect('estoque')

    busca = request.GET.get('q', '').strip()
    filtro = request.GET.get('filtro', '').strip()

    produtos_qs = Produto.objects.filter(ativo=True).order_by('nome_produto')
    if busca:
        produtos_qs = produtos_qs.filter(
            Q(nome_produto__icontains=busca) | Q(sku__icontains=busca)
        )
    if filtro == 'baixo':
        produtos_qs = produtos_qs.filter(quantidade_estoque__lte=F('estoque_minimo'))
    elif filtro == 'ok':
        produtos_qs = produtos_qs.filter(quantidade_estoque__gt=F('estoque_minimo'))

    todos_ativos = Produto.objects.filter(ativo=True).order_by('nome_produto')
    produtos_baixo = todos_ativos.filter(quantidade_estoque__lte=F('estoque_minimo'))
    movimentacoes = MovimentacaoEstoque.objects.select_related('produto').order_by('-id')[:10]

    return render(request, 'estrela_modas/estoque.html', {
        'produtos': produtos_qs,
        'todos_produtos': todos_ativos,
        'produtos_baixo': produtos_baixo,
        'movimentacoes': movimentacoes,
        'termo_busca': busca,
        'filtro_selecionado': filtro,
    })


@login_required
@exigir_permissao('compras')
def compras(request):
    """Registra uma compra, cria a entrada de estoque e mostra as compras recentes."""
    lote_form = CompraLoteForm()

    if request.method == 'POST' and 'itens_compra_json' in request.POST:
        lote_form = CompraLoteForm(request.POST)
        if lote_form.is_valid():
            itens = lote_form.cleaned_data['itens_compra_json']
            ids_produtos = {item['produto'].pk for item in itens}
            try:
                with transaction.atomic():
                    produtos_bloqueados = Produto.objects.select_for_update().filter(
                        pk__in=ids_produtos,
                        ativo=True,
                    ).in_bulk()
                    if len(produtos_bloqueados) != len(ids_produtos):
                        lote_form.add_error(
                            'itens_compra_json',
                            'Um dos produtos foi desativado. Atualize a página e tente novamente.',
                        )
                    else:
                        valor_total = sum(
                            (item['custo'] * item['quantidade'] for item in itens),
                            start=0,
                        )
                        compra = Compra.objects.create(
                            fornecedor_nome='',
                            numero_nota_fiscal='',
                            valor_total=valor_total,
                        )
                        for item in itens:
                            produto = produtos_bloqueados[item['produto'].pk]
                            ItemCompra.objects.create(
                                compra=compra,
                                produto=produto,
                                quantidade=item['quantidade'],
                                preco_custo_unitario=item['custo'],
                            )
                            produto.quantidade_estoque += item['quantidade']
                            produto.preco_custo = item['custo']
                            produto.save(update_fields=['quantidade_estoque', 'preco_custo'])
                            MovimentacaoEstoque.objects.create(
                                produto=produto,
                                tipo=MovimentacaoEstoque.Tipo.ENTRADA,
                                quantidade=item['quantidade'],
                                motivo=f'Entrada da compra #{compra.pk}',
                            )
            except Produto.DoesNotExist:
                lote_form.add_error(
                    'itens_compra_json',
                    'Um dos produtos não está mais disponível. Atualize a página e tente novamente.',
                )
            else:
                if not lote_form.errors:
                    messages.success(request, 'Compra registrada e estoque atualizado.')
                    return redirect('compras')

        return render(request, 'estrela_modas/compras.html', {
            'form': CompraEntradaForm(),
            'lote_form': lote_form,
            'compras_recentes': Compra.objects.prefetch_related('itens__produto')[:5],
        })

    # Mantém o processamento do formato simples para formulários antigos e integrações existentes.
    dados_enviados = request.POST if request.method == 'POST' else None
    form = CompraEntradaForm(dados_enviados)

    if request.method == 'POST' and form.is_valid():
        dados = form.cleaned_data
        try:
            with transaction.atomic():
                produto = Produto.objects.select_for_update().get(
                    pk=dados['produto'].pk,
                    ativo=True,
                )
                quantidade = dados['quantidade']
                custo = dados['preco_custo_unitario']

                compra = Compra.objects.create(
                    fornecedor_nome=dados['fornecedor_nome'],
                    numero_nota_fiscal=dados['numero_nota_fiscal'],
                    valor_total=custo * quantidade,
                )
                ItemCompra.objects.create(
                    compra=compra,
                    produto=produto,
                    quantidade=quantidade,
                    preco_custo_unitario=custo,
                )

                produto.quantidade_estoque += quantidade
                produto.preco_custo = custo
                produto.save(update_fields=['quantidade_estoque', 'preco_custo'])

                MovimentacaoEstoque.objects.create(
                    produto=produto,
                    tipo=MovimentacaoEstoque.Tipo.ENTRADA,
                    quantidade=quantidade,
                    motivo=f'Entrada da compra #{compra.pk}',
                )
        except Produto.DoesNotExist:
            form.add_error('produto', 'Este produto não está mais ativo. Selecione outro produto.')
        else:
            messages.success(request, 'Compra registrada e estoque atualizado.')
            return redirect('compras')

    return render(request, 'estrela_modas/compras.html', {
        'form': form,
        'lote_form': lote_form,
        'compras_recentes': Compra.objects.prefetch_related('itens__produto')[:5],
    })
