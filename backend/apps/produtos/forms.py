
from io import BytesIO

from PIL import Image, ImageOps

from django import forms
from django.core.files.base import ContentFile
from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import UploadedFile

from .models import Produto


class ProdutoForm(forms.ModelForm):

    class Meta:
        model = Produto
        fields = [
            'nome_produto', 'categoria', 'tamanho', 'cor',
            'descricao', 'imagem',
            'preco_custo', 'preco_venda',
            'quantidade_estoque', 'estoque_minimo',
        ]

        labels = {
            'nome_produto': 'Nome do produto',
            'sku': 'SKU / código do QR',
            'categoria': 'Categoria',
            'tamanho': 'Tamanho',
            'cor': 'Cor',
            'descricao': 'Descrição do produto',
            'imagem': 'Foto do produto',
            'preco_custo': 'Preço de custo',
            'preco_venda': 'Preço de venda',
            'quantidade_estoque': 'Quantidade inicial',
            'estoque_minimo': 'Estoque mínimo',
        }

        widgets = {
            'nome_produto': forms.TextInput(attrs={'class': 'input'}),
            'sku': forms.TextInput(attrs={'class': 'input'}),
            'categoria': forms.TextInput(attrs={'class': 'input'}),
            'tamanho': forms.TextInput(attrs={'class': 'input'}),
            'cor': forms.TextInput(attrs={'class': 'input'}),
            'descricao': forms.Textarea(attrs={
                'class': 'input',
                'rows': 3,
                'placeholder': 'Detalhes do tecido, modelagem, caimento...'
            }),
            'imagem': forms.ClearableFileInput(attrs={
                'class': 'input',
                'accept': 'image/*'
            }),
            'preco_custo': forms.NumberInput(attrs={
                'class': 'input', 'min': '0', 'step': '0.01'
            }),
            'preco_venda': forms.NumberInput(attrs={
                'class': 'input', 'min': '0', 'step': '0.01'
            }),
            'quantidade_estoque': forms.NumberInput(attrs={
                'class': 'input', 'min': '0', 'step': '1'
            }),
            'estoque_minimo': forms.NumberInput(attrs={
                'class': 'input', 'min': '0', 'step': '1'
            }),
        }

    def clean_imagem(self):
        imagem = self.cleaned_data.get('imagem')

        if not isinstance(imagem, UploadedFile):
            return imagem

        try:
            imagem.seek(0)

            with Image.open(imagem) as original:
                original.load()

                # Corrige a orientação de fotos tiradas por celulares.
                imagem_processada = ImageOps.exif_transpose(original)

                # Redimensiona sem distorcer e sem aumentar imagens pequenas.
                imagem_processada.thumbnail(
                    (1200, 1200),
                    Image.Resampling.LANCZOS
                )

                # Preserva transparência quando existir.
                if (
                    imagem_processada.mode in ('RGBA', 'LA')
                    or 'transparency' in imagem_processada.info
                ):
                    imagem_processada = imagem_processada.convert('RGBA')
                else:
                    imagem_processada = imagem_processada.convert('RGB')

                buffer = BytesIO()

                imagem_processada.save(
                    buffer,
                    format='WEBP',
                    quality=82,
                    method=6,
                )

                conteudo = buffer.getvalue()

        except (OSError, ValueError, Image.DecompressionBombError):
            raise ValidationError(
                'Não foi possível processar essa imagem. '
                'Envie um arquivo de imagem válido.'
            )

        nome = f'{imagem.name.rsplit(".", 1)[0]}.webp'

        return ContentFile(conteudo, name=nome)
