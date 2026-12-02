from decimal import Decimal

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.shortcuts import redirect, render

from apps.clientes.forms import ClienteForm
from apps.clientes.models import Cliente, MovimentacaoCredito
from apps.estoque.models import MovimentacaoEstoque
from apps.produtos.models import Produto
from apps.vendas.models import Venda, ItemVenda
from apps.usuarios.permissoes import exigir_permissao
<<<<<<< Updated upstream
=======
from apps.usuarios.models import registrar_auditoria
from apps.vendas.models import ItemVenda, Venda
>>>>>>> Stashed changes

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

<<<<<<< Updated upstream
        # Se a venda não tiver cliente, exige o cadastro.
        if not venda_selecionada.cliente and not cliente_form.is_valid():
=======
        if not venda_selecionada.cliente and not request.user.is_superuser:
            form.add_error(
                'venda',
                'Para registrar esta troca, a venda precisa estar vinculada a um cliente já cadastrado.',
            )
        elif not venda_selecionada.cliente and not cliente_form.is_valid():
>>>>>>> Stashed changes
            pass
        else:
            try:
                with transaction.atomic():

                    # Bloqueia a venda durante o registro da troca.
                    venda = Venda.objects.select_for_update().get(
                        pk=venda_selecionada.pk
                    )

                    # Recupera ou cadastra o cliente.
                    if venda.cliente_id:
                        cliente = Cliente.objects.select_for_update().get(
                            pk=venda.cliente_id
                        )
                    else:
                        cliente = cliente_form.save()
                        venda.cliente = cliente
                        venda.save(update_fields=['cliente'])

                    # Bloqueia os produtos durante a operação.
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
                                'O produto entregue deve ser diferente '
                                'do produto devolvido.'
                            )

                        if entregue.quantidade_estoque < 1:
                            raise ValueError(
                                'Não há estoque disponível do produto escolhido.'
                            )

                    # Recupera o preço histórico do produto na venda.
                    item_venda = ItemVenda.objects.select_for_update().filter(
                        venda=venda,
                        produto=devolvido,
                    ).first()

                    if not item_venda:
                        raise ValueError(
                            'O produto devolvido não pertence à venda informada.'
                        )

                    # Impede devolver mais unidades do que foram compradas.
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
                        entregue.preco_venda
                        if entregue else Decimal('0.00')
                    )

                    diferenca = preco_devolvido - preco_entregue

                    credito_utilizado = dados['credito_utilizado'] or Decimal('0.00')
                    saldo_credito = cliente.saldo_credito

                    # Calcula quanto o cliente ainda precisa pagar.
                    valor_a_pagar = max(-diferenca, Decimal('0.00'))

                    if diferenca >= 0 and credito_utilizado > 0:
                        raise ValueError(
                            'Não é possível utilizar crédito quando a troca '
                            'gera crédito para o cliente.'
                        )

                    if credito_utilizado > valor_a_pagar:
                        raise ValueError(
                            'O crédito utilizado não pode ser maior que '
                            'a diferença da troca.'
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
                    
                    # Cria o registro da troca com os valores calculados
                    troca = form.save(commit=False)

                    troca.venda = venda
                    troca.cliente = cliente
                    troca.preco_produto_devolvido = preco_devolvido
                    troca.preco_produto_entregue = preco_entregue
                    troca.cupom_credito = max(diferenca, Decimal('0.00'))
                    troca.credito_utilizado = credito_utilizado 
                    troca.valor_pago = valor_pago
                    troca.forma_pagamento = (
                        forma_pagamento if valor_pago > 0 else ''
                    )

                    troca.save()

                    # Registra crédito gerado
                    if diferenca > 0:
                        MovimentacaoCredito.objects.create(
                            cliente=cliente,
                            venda=venda,
                            troca=troca,
                            tipo=MovimentacaoCredito.Tipo.GERADO,
                            valor=diferenca,
                            saldo_apos=saldo_credito + diferenca,
                        )

                    # Registra crédito utilizado
                    elif credito_utilizado > 0:
                        MovimentacaoCredito.objects.create(
                            cliente=cliente,
                            venda=venda,
                            troca=troca,
                            tipo=MovimentacaoCredito.Tipo.UTILIZADO,
                            valor=credito_utilizado,
                            saldo_apos=saldo_credito - credito_utilizado,
                        )

                    # Atualiza o estoque do produto devolvido
                    devolvido.quantidade_estoque += 1
                    devolvido.save(update_fields=['quantidade_estoque'])

                    MovimentacaoEstoque.objects.create(
                        produto=devolvido,
                        tipo=MovimentacaoEstoque.Tipo.ENTRADA,
                        quantidade=1,
                        motivo=f'Devolução da troca #{troca.pk}',
                    )

                    # Atualiza o estoque do produto entregue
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
                messages.success(
                    request,
                    'Troca registrada e estoque atualizado.'
                )
                return redirect('trocas')

    return render(request, 'estrela_modas/trocas.html', {
        'form': form,
        'cliente_form': cliente_form,
        'registros': Troca.objects.select_related(
            'cliente',
            'venda',
            'produto_devolvido',
            'produto_entregue',
        )[:8],
    })




<<<<<<< Updated upstream
       
=======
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
>>>>>>> Stashed changes
