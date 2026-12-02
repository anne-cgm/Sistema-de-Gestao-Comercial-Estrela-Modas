from decimal import Decimal

from django import forms
from django.db.models import DecimalField, F, Sum, Value
from django.db.models.functions import Coalesce
from django.utils import timezone

from apps.vendas.models import Venda
from .models import Cliente, PagamentoDebito


class ClienteForm(forms.ModelForm):
    class Meta:
        model = Cliente
        fields = ['nome_cliente', 'telefone']
        labels = {
            'nome_cliente': 'Nome completo',
            'telefone': 'Telefone',
        }
        widgets = {
            'nome_cliente': forms.TextInput(attrs={
                'class': 'input',
                'placeholder': 'Nome e sobrenome',
                'required': 'True'
            }),
            'telefone': forms.TextInput(attrs={
                'class': 'input',
                'placeholder': '(00) 00000 - 0000',
                'inputmode': 'tel',
                'required': 'True'
            }),
        }

# Formulário para registrar pagamentos de dívidas de clientes, incluindo a opção de utilizar crédito da loja.
class PagamentoDebitoForm(forms.ModelForm):
    valor_credito = forms.DecimalField(
        label='Valor utilizado do crédito da loja',
        required=False,
        initial=Decimal('0.00'),
        min_value=Decimal('0.00'),
        max_digits=10,
        decimal_places=2,
        widget=forms.NumberInput(attrs={
            'class': 'input',
            'min': '0.00',
            'step': '0.01',
        })
    )

    forma_pagamento_restante = forms.ChoiceField(
        label='Forma de pagamento',
        required=False,
        choices=[
            ('', 'Selecione uma forma de pagamento'),
            (PagamentoDebito.FormaPagamento.DINHEIRO, 'Dinheiro'),
            (PagamentoDebito.FormaPagamento.PIX, 'PIX'),
            (PagamentoDebito.FormaPagamento.CARTAO, 'Cartão'),
        ],
        widget=forms.Select(attrs={'class': 'select'}),
    )

    class Meta:
        model = PagamentoDebito
        fields = ['venda', 'valor', 'observacoes']
        labels = {
            'venda': 'Dívida',
            'valor': 'Valor recebido',
            'observacoes': 'Observação',
        }
        widgets = {
            'venda': forms.Select(attrs={'class': 'select'}),
            'valor': forms.NumberInput(attrs={
                'class': 'input',
                'min': '0.01',
                'step': '0.01',
            }),
            'observacoes': forms.TextInput(attrs={'class': 'input'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['venda'].queryset = (
            Venda.objects
            .filter(forma_pagamento=Venda.FormaPagamento.FIADO)
            .annotate(
                total_pago_calculado=Coalesce(
                    Sum('pagamentos__valor'),
                    Value(Decimal('0.00')),
                    output_field=DecimalField(max_digits=12, decimal_places=2),
                )
            )
            .filter(total_pago_calculado__lt=F('valor_total'))
            .select_related('cliente')
            .order_by('-data_venda')
        )
        self.fields['venda'].empty_label = 'Selecione uma dívida'

        # Define como cada venda aparecerá no campo de seleção, incluindo o nome do cliente, a data da venda e o saldo devedor.
        self.fields['venda'].label_from_instance = self.label_from_instance

    def label_from_instance(self, venda):
        cliente = venda.cliente.nome_cliente if venda.cliente else 'Cliente não informado'
        data_venda_local = timezone.localtime(
            venda.data_venda,
            timezone.get_default_timezone(),
        )
        return (
            f'Venda #{venda.id} - {cliente} - '
            f'{data_venda_local:%d/%m/%Y %H:%M} - '
            f'Saldo: R$ {venda.saldo_devedor:.2f}'
        )
    # Valida os dados do formulário, garantindo que o pagamento seja compatível com a dívida selecionada e que o crédito utilizado não exceda o saldo disponível do cliente.
    def clean(self):
        dados = super().clean()
        venda = dados.get('venda')
        valor = dados.get('valor')
        valor_credito = dados.get('valor_credito') or Decimal('0.00')
        forma_pagamento = dados.get('forma_pagamento_restante')

        if venda and valor:
            if venda.forma_pagamento != Venda.FormaPagamento.FIADO:
                self.add_error('venda', 'Selecione uma venda fiada.')
            elif venda.saldo_devedor <= 0:
                self.add_error('venda', 'Essa dívida já está quitada.')
            elif valor > venda.saldo_devedor:
                self.add_error('valor', 'O pagamento não pode ser maior que o saldo dessa dívida.')

            if valor_credito > valor:
                self.add_error(
                    'valor_credito',
                    'O crédito utilizado não pode ser maior que o pagamento total.',
                )

            if valor_credito > 0:
                if not venda.cliente:
                    self.add_error(
                        'valor_credito',
                        'Não é possível utilizar crédito sem um cliente associado à venda.',
                    )
                elif valor_credito > venda.cliente.saldo_credito:
                    self.add_error(
                        'valor_credito',
                        'O cliente não possui crédito suficiente.',
                    )

            valor_restante = valor - valor_credito

            if valor_restante > 0 and not forma_pagamento:
                self.add_error(
                    'forma_pagamento_restante',
                    'Selecione uma forma de pagamento para o valor restante.',
                )

        return dados
