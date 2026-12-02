from django.core.validators import MinValueValidator
from django.db import models

class Troca(models.Model):
    class FormaPagamento(models.TextChoices):
        DINHEIRO = 'dinheiro', 'Dinheiro'
        PIX = 'pix', 'Pix'
        CARTAO = 'cartao','Cartão'

    venda = models.ForeignKey(
        'vendas.Venda',
        related_name='trocas',
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
    )

    cliente = models.ForeignKey(
    'clientes.Cliente',
    related_name='trocas',
    null=True,
    blank=True,
    on_delete=models.SET_NULL,
)

    produto_devolvido = models.ForeignKey(
        'produtos.Produto',
        related_name='trocas_devolvidas',
        on_delete=models.PROTECT,
    )

    produto_entregue = models.ForeignKey (
        'produtos.Produto',
        related_name='trocas_entregues',
        null=True,
        blank=True,
        on_delete=models.PROTECT,
    )

    # Valores registrados no momento da troca

    preco_produto_devolvido = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=0, # Ao criar uma Troca sem informar um valor, o Django preencher esse campo automaticamente com 0 ou 0.00
        validators=[MinValueValidator(0)], # Garantir que o preço não seja negativo
    )

    preco_produto_entregue = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=0,
        validators=[MinValueValidator(0)],
    )

    # Crédito gerado para o cliente
    cupom_credito = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=0,
        validators=[MinValueValidator(0)],
    )

    # Pagamento adicional feito pelo cliente
    valor_pago = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=0,
        validators=[MinValueValidator(0)],
    )

    credito_utilizado = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=0,
        validators=[MinValueValidator(0)],
    )

    forma_pagamento = models.CharField(
        max_length=16,
        choices=FormaPagamento.choices,
        blank=True,
        default='',
    )

    motivo_troca = models.TextField()
    data_troca = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'estrela_modas_troca'
        ordering = ['-data_troca']
