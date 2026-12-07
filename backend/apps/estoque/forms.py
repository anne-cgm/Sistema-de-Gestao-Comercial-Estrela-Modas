import json
from decimal import Decimal, InvalidOperation

from django import forms

from apps.produtos.models import Produto


class CompraEntradaForm(forms.Form):
    """Valida os dados necessários para registrar uma entrada de compra."""

    # Só permitimos selecionar produtos ativos que já estejam cadastrados.
    produto = forms.ModelChoiceField(
        queryset=Produto.objects.none(),
        empty_label='Selecione um produto cadastrado',
        widget=forms.Select(attrs={'class': 'select', 'data-seletor-produto': ''}),
    )

    # A quantidade precisa ser positiva para representar uma entrada real.
    quantidade = forms.IntegerField(min_value=1, initial=1, widget=forms.NumberInput(attrs={
        'class': 'input', 'min': '1', 'step': '1',
    }))

    # O custo unitário é recebido como Decimal para evitar arredondamento de float.
    preco_custo_unitario = forms.DecimalField(min_value=0, max_digits=10, decimal_places=2,
        widget=forms.NumberInput(attrs={'class': 'input', 'min': '0', 'step': '0.01'}))

    # Fornecedor e nota fiscal são opcionais para compras feitas pela própria dona.
    fornecedor_nome = forms.CharField(required=False, max_length=160, widget=forms.TextInput(attrs={'class': 'input'}))
    numero_nota_fiscal = forms.CharField(required=False, max_length=64, widget=forms.TextInput(attrs={'class': 'input'}))

    def __init__(self, *args, **kwargs):
        """Limita o campo de produto aos itens ativos e define os rótulos da tela."""
        super().__init__(*args, **kwargs)
        self.fields['produto'].queryset = Produto.objects.filter(ativo=True).order_by('nome_produto')
        self.fields['fornecedor_nome'].label = 'Fornecedor'
        self.fields['numero_nota_fiscal'].label = 'Nota fiscal (opcional)'
        self.fields['quantidade'].label = 'Quantidade recebida'
        self.fields['preco_custo_unitario'].label = 'Preço de custo por unidade'

    def clean_fornecedor_nome(self):
        """Remove espaços para que fornecedor vazio seja salvo como string vazia."""
        return self.cleaned_data.get('fornecedor_nome', '').strip()

    def clean_numero_nota_fiscal(self):
        """Evita guardar apenas espaços como se houvesse uma nota fiscal."""
        return self.cleaned_data.get('numero_nota_fiscal', '').strip()


class CompraLoteForm(forms.Form):
    """Valida os itens e os dados comuns de uma compra com vários produtos."""

    itens_compra_json = forms.CharField(widget=forms.HiddenInput())

    def clean_itens_compra_json(self):
        try:
            itens_recebidos = json.loads(self.cleaned_data['itens_compra_json'])
        except (json.JSONDecodeError, TypeError):
            raise forms.ValidationError('A lista de produtos está inválida. Revise os itens e tente novamente.')

        if not isinstance(itens_recebidos, list) or not 1 <= len(itens_recebidos) <= 100:
            raise forms.ValidationError('Adicione entre 1 e 100 produtos à compra.')

        ids_produtos = []
        itens_normalizados = []
        for item in itens_recebidos:
            if not isinstance(item, dict):
                raise forms.ValidationError('Há um item inválido na lista de compras.')

            try:
                produto_pk = Produto._meta.pk.to_python(item.get('produtoId'))
            except (TypeError, ValueError, forms.ValidationError):
                raise forms.ValidationError('Selecione um produto válido para cada item.')
            if produto_pk is None:
                raise forms.ValidationError('Selecione um produto válido para cada item.')
            produto_id = str(produto_pk)
            quantidade_recebida = item.get('quantidadeRecebida')
            try:
                quantidade = int(quantidade_recebida)
            except (TypeError, ValueError):
                raise forms.ValidationError('Informe uma quantidade inteira e positiva para cada produto.')
            if isinstance(quantidade_recebida, bool) or str(quantidade) != str(quantidade_recebida) or quantidade < 1:
                raise forms.ValidationError('Informe uma quantidade inteira e positiva para cada produto.')

            try:
                custo = Decimal(str(item.get('precoCusto', '')))
            except (InvalidOperation, TypeError, ValueError):
                raise forms.ValidationError('Informe um custo unitário válido para cada produto.')
            if (
                not custo.is_finite()
                or custo < 0
                or custo > Decimal('99999999.99')
                or custo.as_tuple().exponent < -2
            ):
                raise forms.ValidationError('O custo unitário deve ser positivo e ter até duas casas decimais.')

            ids_produtos.append(produto_id)
            itens_normalizados.append({
                'produto_id': produto_id,
                'quantidade': quantidade,
                'custo': custo,
            })

        produtos = Produto.objects.filter(pk__in=ids_produtos, ativo=True).in_bulk()
        if len(produtos) != len(set(ids_produtos)):
            raise forms.ValidationError('Um dos produtos não está mais ativo. Atualize a página e confira a lista.')

        for item in itens_normalizados:
            produto_pk = Produto._meta.pk.to_python(item['produto_id'])
            item['produto'] = produtos[produto_pk]
        return itens_normalizados
