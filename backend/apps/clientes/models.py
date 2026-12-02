from decimal import Decimal

from django.core.validators import MinValueValidator
from django.db import models
from django.db.models import Q, Sum

from django.apps import apps as django_apps


class Cliente(models.Model):
    nome_cliente = models.CharField(max_length=160)
    telefone = models.CharField(max_length=24, blank=True)
    criado_em = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'estrela_modas_cliente'
        ordering = ['nome_cliente']
        verbose_name = 'cliente'
        verbose_name_plural = 'clientes'

    def __str__(self):
        return self.nome_cliente

# Calcula o saldo devedor do cliente considerando apenas as vendas fiadas (forma de pagamento "fiado").
    @property
    def saldo_devedor(self):
        Venda = django_apps.get_model('vendas', 'Venda')
        vendas_fiadas = self.vendas.filter(
            forma_pagamento=Venda.FormaPagamento.FIADO
        )

        return sum(
            (venda.saldo_devedor for venda in vendas_fiadas),
            Decimal('0.00')
        )

# Calcula o saldo de crédito do cliente considerando apenas as movimentações de crédito (tipo "gerado" e "utilizado").
    @property
    def saldo_credito(self):
        movimentacoes = self.movimentacoes_credito.aggregate(
            creditos=Sum('valor', filter=models.Q(tipo='gerado')),
            utilizados=Sum('valor', filter=models.Q(tipo='utilizado')),
        )

        creditos = movimentacoes['creditos'] or Decimal('0.00')
        utilizados = movimentacoes['utilizados'] or Decimal('0.00')

        return creditos - utilizados
    
# Associa pagamentos diretamente à venda, permitindo o cálculo correto do saldo devedor e da situação do débito.
class PagamentoDebito(models.Model):
    class FormaPagamento(models.TextChoices):
        DINHEIRO = 'dinheiro', 'Dinheiro'
        PIX = 'pix', 'PIX'
        CARTAO = 'cartao', 'Cartão'
        CREDITO_LOJA = 'credito_loja', 'Crédito da loja'

    venda = models.ForeignKey(
        'vendas.Venda',
        related_name='pagamentos',
        on_delete=models.PROTECT,
    )
    valor = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(0.01)],
    )

    forma_pagamento = models.CharField(
    max_length=16,
    choices=FormaPagamento.choices,
    null=True,
    blank=True,

    )
    data_pagamento = models.DateTimeField(auto_now_add=True)
    observacoes = models.CharField(max_length=240, blank=True)

    class Meta:
        db_table = 'estrela_modas_pagamentodebito'
        verbose_name = 'Pagamento de débito'
        verbose_name_plural = 'Pagamentos de débitos'

    def __str__(self):
        return f'Pagamento da venda #{self.venda_id} - R$ {self.valor}'

# Movimentação de crédito do cliente, que pode ser gerado ou utilizado.
class MovimentacaoCredito(models.Model):
    class Tipo(models.TextChoices):
        GERADO = 'gerado', 'Gerado'
        UTILIZADO = 'utilizado', 'Crédito utilizado'

# A movimentação de crédito pode estar associada a um cliente, uma venda ou um pagamento de débito.
    cliente = models.ForeignKey(
        'clientes.Cliente',
        related_name='movimentacoes_credito',
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
    )

    venda = models.ForeignKey(
        'vendas.Venda',
        related_name='movimentacoes_credito',
        null=True,
        blank=True,
        on_delete=models.PROTECT,
    )

    troca = models.ForeignKey(
        'trocas.Troca',
        related_name='movimentacoes_credito',
        null=True,
        blank=True,
        on_delete=models.PROTECT,
    )

    pagamento = models.OneToOneField(
        'clientes.PagamentoDebito',
        related_name='movimentacao_credito',
        null=True,
        blank=True,
        on_delete=models.PROTECT,
    )

    tipo = models.CharField(
        max_length=10,
        choices=Tipo.choices,
    )

    valor = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(0)],
    )

    saldo_apos = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(0)],
    )

    data_movimentacao = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'estrela_modas_movimentacaocredito'
        ordering = ['data_movimentacao', 'id']
        verbose_name = 'movimentação de crédito'
        verbose_name_plural = 'movimentações de crédito'

    def __str__(self):
        return (
            f'{self.get_tipo_display()} - '
            f'R$ {self.valor} - Cliente #{self.cliente_id} '
        )
