import uuid
from urllib.parse import urlencode
from django.core.validators import MinValueValidator
from django.db import models


class Produto(models.Model):
    nome_produto = models.CharField(max_length=160)
    sku = models.CharField(max_length=64, unique=True, blank=True)
    categoria = models.CharField(max_length=80, blank=True)
    tamanho = models.CharField(max_length=24, blank=True)
    cor = models.CharField(max_length=48, blank=True)
    preco_custo = models.DecimalField(max_digits=10, decimal_places=2, validators=[MinValueValidator(0)])
    preco_venda = models.DecimalField(max_digits=10, decimal_places=2, validators=[MinValueValidator(0)])
    quantidade_estoque = models.PositiveIntegerField(default=0)
    estoque_minimo = models.PositiveIntegerField(default=0)
    qr_code = models.ImageField(upload_to='qrcodes/', blank=True, null=True)
    descricao = models.TextField(blank=True, null=True)
    imagem = models.ImageField(upload_to='produtos/', blank=True, null=True)
    ativo = models.BooleanField(default=True)
    criado_em = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'estrela_modas_produto'
        ordering = ['nome_produto', 'sku']
        verbose_name = 'produto'
        verbose_name_plural = 'produtos'

    def __str__(self):
        return f'{self.nome_produto} ({self.sku})'

    @property
    def estoque_baixo(self):
        return self.quantidade_estoque <= self.estoque_minimo

    def gerar_sku(self):
        iniciais_nome = ''.join(c for c in self.nome_produto[:3].upper() if c.isalnum()) or 'PRD'
        tam = ''.join(c for c in self.tamanho[:3].upper() if c.isalnum())
        cor = ''.join(c for c in self.cor[:3].upper() if c.isalnum())

        partes = ['EM', iniciais_nome]
        if tam:
            partes.append(tam)
        if cor:
            partes.append(cor)

        base = '-'.join(partes)

        while True:
            sufixo = uuid.uuid4().hex[:4].upper()
            novo_sku = f'{base}-{sufixo}'
            if not Produto.objects.filter(sku=novo_sku).exists():
                return novo_sku

    @property
    def qr_code_url(self):
        if not self.sku:
            return ''

        parametros = urlencode({
            'data': self.sku,
            'size': '300x300',
            'format': 'png',
        })

        return f'https://api.qrserver.com/v1/create-qr-code/?{parametros}'

    def save(self, *args, **kwargs):
        if not self.sku:
            self.sku = self.gerar_sku()

        super().save(*args, **kwargs)