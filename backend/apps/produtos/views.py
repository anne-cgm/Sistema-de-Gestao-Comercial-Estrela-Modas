from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.db.models import F, ProtectedError, Q
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from apps.estoque.models import MovimentacaoEstoque
from apps.usuarios.models import registrar_auditoria
from apps.usuarios.permissoes import exigir_permissao
from .forms import ProdutoForm
from .models import Produto

import requests

from django.http import HttpResponse


@login_required
@exigir_permissao('produtos')
def produtos(request):
    busca = request.GET.get('q', '').strip()
    categoria = request.GET.get('categoria', '').strip()
    tamanho = request.GET.get('tamanho', '').strip()
    estoque_baixo = request.GET.get('estoque_baixo', '')

    lista_produtos = Produto.objects.filter(ativo=True)

    if busca:
        lista_produtos = lista_produtos.filter(
            Q(nome_produto__icontains=busca) | Q(sku__icontains=busca)
        )
    if categoria:
        lista_produtos = lista_produtos.filter(categoria__iexact=categoria)
    if tamanho:
        lista_produtos = lista_produtos.filter(tamanho__iexact=tamanho)
    if estoque_baixo == '1':
        lista_produtos = lista_produtos.filter(quantidade_estoque__lte=F('estoque_minimo'))

    categorias = (
        Produto.objects.filter(ativo=True)
        .exclude(categoria='')
        .values_list('categoria', flat=True)
        .distinct()
        .order_by('categoria')
    )

    tamanhos = (
        Produto.objects.filter(ativo=True)
        .exclude(tamanho='')
        .values_list('tamanho', flat=True)
        .distinct()
        .order_by('tamanho')
    )

    return render(request, 'estrela_modas/produtos.html', {
        'produtos': lista_produtos,
        'termo_busca': busca,
        'categoria_selecionada': categoria,
        'tamanho_selecionado': tamanho,
        'estoque_baixo': estoque_baixo,
        'categorias': categorias,
        'tamanhos': tamanhos,
    })


@login_required
@exigir_permissao('produtos', acao='inserir')
def novo_produto(request):
    form = ProdutoForm(request.POST or None, request.FILES or None)
    if request.method == 'POST' and form.is_valid():
        with transaction.atomic():
            produto = form.save()
            if produto.quantidade_estoque:
                MovimentacaoEstoque.objects.create(
                    produto=produto,
                    tipo=MovimentacaoEstoque.Tipo.ENTRADA,
                    quantidade=produto.quantidade_estoque,
                    motivo='Estoque inicial do cadastro',
                )
        messages.success(request, 'Produto cadastrado com sucesso.')
        return redirect('produtos')
    return render(request, 'estrela_modas/novo_produto.html', {'form': form})


@login_required
@exigir_permissao('produtos')
def produto_detalhes(request, produto_id):
    produto = get_object_or_404(Produto, id=produto_id, ativo=True)
    return render(request, 'estrela_modas/produto-detalhes.html', {
        'produto': produto,
    })


@login_required
@exigir_permissao('produtos')
def visualizar_qr_code(request, produto_id):
    produto = get_object_or_404(Produto, id=produto_id, ativo=True)

    if not produto.sku:
        return HttpResponse('QR Code não disponível.', status=404)

    try:
        resposta = requests.get(
            'https://api.qrserver.com/v1/create-qr-code/',
            params={
                'data': produto.sku,
                'size': '300x300',
                'format': 'png',
            },
            timeout=10,
            allow_redirects=False,
        )
        resposta.raise_for_status()

        if 'image/png' not in resposta.headers.get('Content-Type', ''):
            return HttpResponse('Resposta inválida da API.', status=502)

        imagem = resposta.content

    except requests.RequestException:
        return HttpResponse(
            'Não foi possível carregar o QR Code.',
            status=502,
        )

    return HttpResponse(imagem, content_type='image/png')


@login_required
@exigir_permissao('produtos')
def baixar_qr_code(request, produto_id):
    produto = get_object_or_404(Produto, id=produto_id, ativo=True)

    if not produto.sku:
        return HttpResponse('QR Code não disponível.', status=404)

    try:
        resposta = requests.get(
            'https://api.qrserver.com/v1/create-qr-code/',
            params={
                'data': produto.sku,
                'size': '300x300',
                'format': 'png',
            },
            timeout=10,
            allow_redirects=False,
        )
        resposta.raise_for_status()

        if 'image/png' not in resposta.headers.get('Content-Type', ''):
            return HttpResponse('Resposta inválida da API.', status=502)

        imagem = resposta.content

    except requests.RequestException:
        return HttpResponse(
            'Não foi possível obter o QR Code agora.',
            status=502,
        )

    response = HttpResponse(imagem, content_type='image/png')
    response['Content-Disposition'] = (
        f'attachment; filename="qrcode-produto-{produto.id}.png"'
    )

    return response


@login_required
@exigir_permissao('produtos')
@require_POST
def remover_produto(request, produto_id):
    produto = get_object_or_404(Produto, id=produto_id, ativo=True)
    nome = produto.nome_produto

    try:
        produto.delete()
        acao = 'Excluiu'
    except ProtectedError:
        produto.ativo = False
        produto.save(update_fields=['ativo'])
        acao = 'Inativou'

    carrinho = request.session.get('carrinho_venda')
    if isinstance(carrinho, dict) and str(produto_id) in carrinho:
        del carrinho[str(produto_id)]
        request.session['carrinho_venda'] = carrinho
        request.session.modified = True

    registrar_auditoria(
        request,
        'produto_removido',
        f'{acao} o produto {nome}.',
        entidade='produto',
        entidade_id=produto_id,
    )
    messages.success(request, f'Produto "{nome}" removido do catálogo.')
    return redirect('produtos')