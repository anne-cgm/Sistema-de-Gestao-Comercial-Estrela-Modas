from django import forms
from django.utils import timezone
from datetime import timedelta

from apps.produtos.models import Produto
from apps.vendas.models import Venda
from .models import Troca



class TrocaForm(forms.ModelForm):
    # Campos extras ao formulário de troca
    credito_utilizado = forms.DecimalField(
        required=False,
        initial=0,
        min_value=0,
        max_digits=10,
        decimal_places=2,
        label='Crédito da loja utilizado',
        widget=forms.NumberInput(attrs={
            'class': 'input',
            'min': '0',
            'step': '0.01',
        })
    )

    forma_pagamento = forms.ChoiceField(
        required=False,
        choices=[('', 'Selecione uma forma de pagamento')] + list(
            Troca.FormaPagamento.choices
        ),

        label='Forma de pagamento da diferença',
        widget=forms.Select(attrs={'class': 'select'}),
    )

    class Meta:
        model = Troca
        fields = [
            'venda',
            'produto_devolvido',
            'produto_entregue',
            'motivo_troca',
            'credito_utilizado',
            'forma_pagamento',
        ]

        labels = {
            'venda': 'Venda de origem',
            'produto_devolvido': 'Produto devolvido',
            'produto_entregue': 'Produto entregue',
            'motivo_troca': 'Motivo da troca',
        }
        widgets = {
            'venda': forms.Select(attrs={'class': 'select'}),
            'produto_devolvido': forms.Select(attrs={'class': 'select'}),
            'produto_entregue': forms.Select(attrs={'class': 'select'}),
            'motivo_troca': forms.Textarea(attrs={
                'class': 'input',
                'rows' : 2,
                }),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        self.fields['venda'].queryset = (
            Venda.objects.select_related('cliente').order_by('-data_venda')
        )

        # A venda será necessária para recuperar o preço histórico.
        self.fields['venda'].required = True

        # O produto devolvido pode estar inativo atualmente, mas precisa continuar disponível para registrar a troca.
        self.fields['produto_devolvido'].queryset = Produto.objects.all()
            
        # O produto entregue deve ser um produto ativo
        self.fields['produto_entregue'].queryset = Produto.objects.filter(ativo=True)

        self.fields['produto_entregue'].required = False

        self.fields['venda'].empty_label =  'Selecione uma venda'
        self.fields['produto_devolvido'].empty_label =  (
            'Selecione o produto devolvido'
        )
        self.fields['produto_entregue'].empty_label =  (
            'Selecione o produto entregue'
        )

    def clean(self):
        dados = super().clean()


        venda = dados.get('venda')
        devolvido = dados.get('produto_devolvido')
        entregue = dados.get('produto_entregue')
        credito = dados.get('credito_utilizado') or 0

        if venda:
            limite_troca = venda.data_venda + timedelta(days=30)

            if timezone.now() > limite_troca:
                self.add_error(
                    'venda',
                    'O prazo para troca é de 30 dias após a compra.'
                    'Esta venda está fora do prazo permitido.'
                )

        if venda and devolvido:
            pertence_a_venda = venda.itens.filter(
                produto=devolvido
            ).exists()

            if not pertence_a_venda:
                self.add_error(
                    'produto_devolvido',
                    'Produto selecionando não pertence à venda informada',
                )

        return dados