
from datetime import timedelta
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from apps.clientes.models import Cliente, MovimentacaoCredito
from apps.estoque.models import MovimentacaoEstoque
from apps.produtos.models import Produto
from apps.usuarios.models import ConfiguracaoPermissoesFuncionarios
from apps.vendas.models import Venda, ItemVenda

from .models import Troca


class TrocasViewTests(TestCase):

    def setUp(self):
        # Usuário autenticado com permissão para acessar Trocas.
        self.user = get_user_model().objects.create_user(
            login='teste',
            nome='Usuário de teste',
            email='teste@email.com',
            password='senha-teste-123',
        )

        ConfiguracaoPermissoesFuncionarios.objects.create(
            permissoes=['trocas'],
        )

        self.client.force_login(self.user)

        # Cliente da venda original.
        self.cliente = Cliente.objects.create(
            nome_cliente='Cliente Teste',
            telefone='11999999999',
        )

        # Produto que será devolvido.
        self.produto_devolvido = Produto.objects.create(
            nome_produto='Blusa Teste',
            sku='BLUSA-001',
            preco_custo=Decimal('40.00'),
            preco_venda=Decimal('100.00'),
            quantidade_estoque=5,
        )

        # Produto que poderá ser entregue na troca.
        self.produto_entregue = Produto.objects.create(
            nome_produto='Calça Teste',
            sku='CALCA-001',
            preco_custo=Decimal('60.00'),
            preco_venda=Decimal('130.00'),
            quantidade_estoque=5,
        )

        # Produto que não pertence à venda.
        self.outro_produto = Produto.objects.create(
            nome_produto='Saia Teste',
            sku='SAIA-001',
            preco_custo=Decimal('30.00'),
            preco_venda=Decimal('70.00'),
            quantidade_estoque=5,
        )

        self.venda = Venda.objects.create(
            cliente=self.cliente,
            valor_total=Decimal('100.00'),
            forma_pagamento=Venda.FormaPagamento.PIX,
        )

        ItemVenda.objects.create(
            venda=self.venda,
            produto=self.produto_devolvido,
            quantidade=1,
            preco_unitario=Decimal('100.00'),
        )

        self.url = reverse('trocas')

    def dados_troca(self, **alteracoes):
        dados = {
            'venda': self.venda.pk,
            'produto_devolvido': self.produto_devolvido.pk,
            'produto_entregue': '',
            'motivo_troca': 'Produto apresentou defeito.',
            'credito_utilizado': '0.00',
            'forma_pagamento': '',
        }

        dados.update(alteracoes)
        return dados

    def test_pagina_de_trocas_carrega_corretamente(self):
        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 200)
        self.assertIn('form', response.context)
        self.assertIn('cliente_form', response.context)
        self.assertEqual(response.context['registros'].count(), 0)

    def test_registra_troca_e_gera_credito_para_cliente(self):
        # O produto devolvido vale 100 e não haverá outro produto entregue.
        response = self.client.post(
            self.url,
            self.dados_troca(),
        )

        troca = Troca.objects.get()
        self.assertRedirects(
            response,
            reverse('cupom_credito', kwargs={'troca_id': troca.pk}),
        )

        self.assertEqual(troca.venda, self.venda)
        self.assertEqual(troca.cliente, self.cliente)
        self.assertEqual(
            troca.preco_produto_devolvido,
            Decimal('100.00'),
        )
        self.assertEqual(
            troca.preco_produto_entregue,
            Decimal('0.00'),
        )
        self.assertEqual(
            troca.cupom_credito,
            Decimal('100.00'),
        )

        # O crédito gerado precisa aparecer no histórico.
        movimentacao = MovimentacaoCredito.objects.get(
            troca=troca,
        )

        self.assertEqual(
            movimentacao.tipo,
            MovimentacaoCredito.Tipo.GERADO,
        )
        self.assertEqual(
            movimentacao.valor,
            Decimal('100.00'),
        )
        self.assertEqual(
            self.cliente.saldo_credito,
            Decimal('100.00'),
        )

        # O produto devolvido retorna ao estoque.
        self.produto_devolvido.refresh_from_db()

        self.assertEqual(
            self.produto_devolvido.quantidade_estoque,
            6,
        )

        self.assertTrue(
            MovimentacaoEstoque.objects.filter(
                produto=self.produto_devolvido,
                tipo=MovimentacaoEstoque.Tipo.ENTRADA,
                quantidade=1,
            ).exists()
        )

    def test_utiliza_preco_historico_do_produto_devolvido(self):
        # O produto foi comprado por R$ 100,00.
        # Depois da compra, a loja aumenta seu preço para R$ 150,00.
        self.produto_devolvido.preco_venda = Decimal('150.00')
        self.produto_devolvido.save(update_fields=['preco_venda'])

        response = self.client.post(
            self.url,
            self.dados_troca(),
        )

        troca = Troca.objects.get()
        self.assertRedirects(
            response,
            reverse('cupom_credito', kwargs={'troca_id': troca.pk}),
        )

        # A troca deve considerar o preço da compra, não o preço atual.
        self.assertEqual(
            troca.preco_produto_devolvido,
            Decimal('100.00'),
        )

        # O crédito gerado também deve respeitar o preço histórico.
        self.assertEqual(
            troca.cupom_credito,
            Decimal('100.00'),
        )

        self.assertEqual(
            self.cliente.saldo_credito,
            Decimal('100.00'),
        )

    def test_registra_troca_paga_integralmente_com_credito(self):
        # O cliente possui R$ 50,00 de crédito.
        MovimentacaoCredito.objects.create(
            cliente=self.cliente,
            tipo=MovimentacaoCredito.Tipo.GERADO,
            valor=Decimal('50.00'),
            saldo_apos=Decimal('50.00'),
        )

        # A diferença da troca é de R$ 30,00.
        # O crédito cobre todo o valor, sem pagamento adicional.
        response = self.client.post(
            self.url,
            self.dados_troca(
                produto_entregue=self.produto_entregue.pk,
                credito_utilizado='30.00',
                forma_pagamento='',
            ),
        )

        self.assertRedirects(response, self.url)

        troca = Troca.objects.get()

        self.assertEqual(
            troca.credito_utilizado,
            Decimal('30.00'),
        )
        self.assertEqual(
            troca.valor_pago,
            Decimal('0.00'),
        )
        self.assertEqual(troca.forma_pagamento, '')

        # O cliente deve ficar com R$ 20,00 de crédito.
        self.assertEqual(
            self.cliente.saldo_credito,
            Decimal('20.00'),
        )

        movimentacao = MovimentacaoCredito.objects.get(troca=troca)

        self.assertEqual(
            movimentacao.tipo,
            MovimentacaoCredito.Tipo.UTILIZADO,
        )
        self.assertEqual(
            movimentacao.valor,
            Decimal('30.00'),
        )
        self.assertEqual(
            movimentacao.saldo_apos,
            Decimal('20.00'),
        )

    def test_registra_troca_com_pagamento_misto(self):
        # Primeiro, o cliente recebe 20 reais de crédito.
        MovimentacaoCredito.objects.create(
            cliente=self.cliente,
            tipo=MovimentacaoCredito.Tipo.GERADO,
            valor=Decimal('20.00'),
            saldo_apos=Decimal('20.00'),
        )

        # A diferença é 30 reais: 20 de crédito e 10 via Pix.
        response = self.client.post(
            self.url,
            self.dados_troca(
                produto_entregue=self.produto_entregue.pk,
                credito_utilizado='20.00',
                forma_pagamento=Troca.FormaPagamento.PIX,
            ),
        )

        self.assertRedirects(response, self.url)

        troca = Troca.objects.get()

        self.assertEqual(
            troca.preco_produto_devolvido,
            Decimal('100.00'),
        )
        self.assertEqual(
            troca.preco_produto_entregue,
            Decimal('130.00'),
        )
        self.assertEqual(
            troca.credito_utilizado,
            Decimal('20.00'),
        )
        self.assertEqual(
            troca.valor_pago,
            Decimal('10.00'),
        )
        self.assertEqual(
            troca.forma_pagamento,
            Troca.FormaPagamento.PIX,
        )

        # O crédito disponível deve ficar zerado.
        self.assertEqual(
            self.cliente.saldo_credito,
            Decimal('0.00'),
        )

        movimentacao = MovimentacaoCredito.objects.get(
            troca=troca,
        )

        self.assertEqual(
            movimentacao.tipo,
            MovimentacaoCredito.Tipo.UTILIZADO,
        )
        self.assertEqual(
            movimentacao.valor,
            Decimal('20.00'),
        )

        # Atualização dos estoques.
        self.produto_devolvido.refresh_from_db()
        self.produto_entregue.refresh_from_db()

        self.assertEqual(self.produto_devolvido.quantidade_estoque, 6)
        self.assertEqual(self.produto_entregue.quantidade_estoque, 4)

    def test_registra_troca_sem_diferenca_financeira(self):
        # Produto devolvido e entregue possuem o mesmo valor.
        self.produto_entregue.preco_venda = Decimal('100.00')
        self.produto_entregue.save(update_fields=['preco_venda'])

        response = self.client.post(
            self.url,
            self.dados_troca(
                produto_entregue=self.produto_entregue.pk,
            ),
        )

        self.assertRedirects(response, self.url)

        troca = Troca.objects.get()

        self.assertEqual(troca.cupom_credito, Decimal('0.00'))
        self.assertEqual(troca.valor_pago, Decimal('0.00'))
        self.assertEqual(troca.credito_utilizado, Decimal('0.00'))

        self.assertFalse(
            MovimentacaoCredito.objects.filter(troca=troca).exists()
        )

    def test_nao_registra_troca_sem_forma_de_pagamento_da_diferenca(self):
        response = self.client.post(
            self.url,
            self.dados_troca(
                produto_entregue=self.produto_entregue.pk,
            ),
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(
            response,
            'Selecione a forma de pagamento da diferença.',
        )

        self.assertEqual(Troca.objects.count(), 0)

        self.produto_devolvido.refresh_from_db()
        self.produto_entregue.refresh_from_db()

        self.assertEqual(self.produto_devolvido.quantidade_estoque, 5)
        self.assertEqual(self.produto_entregue.quantidade_estoque, 5)

    def test_nao_permite_utilizar_credito_maior_que_o_saldo(self):
        response = self.client.post(
            self.url,
            self.dados_troca(
                produto_entregue=self.produto_entregue.pk,
                credito_utilizado='20.00',
                forma_pagamento=Troca.FormaPagamento.PIX,
            ),
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(
            response,
            'O cliente não possui saldo de crédito suficiente.',
        )

        self.assertEqual(Troca.objects.count(), 0)

    def test_nao_permite_utilizar_credito_maior_que_a_diferenca(self):
        MovimentacaoCredito.objects.create(
            cliente=self.cliente,
            tipo=MovimentacaoCredito.Tipo.GERADO,
            valor=Decimal('100.00'),
            saldo_apos=Decimal('100.00'),
        )

        response = self.client.post(
            self.url,
            self.dados_troca(
                produto_entregue=self.produto_entregue.pk,
                credito_utilizado='40.00',
                forma_pagamento=Troca.FormaPagamento.PIX,
            ),
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(
            response,
            'O crédito utilizado não pode ser maior que a diferença da troca.',
        )

        self.assertEqual(Troca.objects.count(), 0)

    def test_nao_permite_troca_fora_do_prazo(self):
        Venda.objects.filter(pk=self.venda.pk).update(
            data_venda=timezone.now() - timedelta(days=31),
        )

        response = self.client.post(
            self.url,
            self.dados_troca(),
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(
            response,
            'Esta venda está fora do prazo permitido.',
        )

        self.assertEqual(Troca.objects.count(), 0)

    def test_nao_permite_devolver_produto_que_nao_pertence_a_venda(self):
        response = self.client.post(
            self.url,
            self.dados_troca(
                produto_devolvido=self.outro_produto.pk,
            ),
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(
            response,
            'Produto selecionando não pertence à venda informada',
        )

        self.assertEqual(Troca.objects.count(), 0)

    def test_nao_permite_entregar_produto_sem_estoque(self):
        self.produto_entregue.quantidade_estoque = 0
        self.produto_entregue.save(update_fields=['quantidade_estoque'])

        response = self.client.post(
            self.url,
            self.dados_troca(
                produto_entregue=self.produto_entregue.pk,
                forma_pagamento=Troca.FormaPagamento.PIX,
            ),
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(
            response,
            'Não há estoque disponível do produto escolhido.',
        )

        self.assertEqual(Troca.objects.count(), 0)

        self.produto_devolvido.refresh_from_db()
        self.assertEqual(self.produto_devolvido.quantidade_estoque, 5)

    def test_nao_permite_devolver_mais_unidades_do_que_foram_compradas(self):
        Troca.objects.create(
            venda=self.venda,
            cliente=self.cliente,
            produto_devolvido=self.produto_devolvido,
            motivo_troca='Devolução anterior.',
        )

        response = self.client.post(
            self.url,
            self.dados_troca(),
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(
            response,
            'Todas as unidades desse produto já foram devolvidas.',
        )

        self.assertEqual(Troca.objects.count(), 1)

    def test_venda_sem_cliente_exige_cadastro(self):
        venda_sem_cliente = Venda.objects.create(
            valor_total=Decimal('100.00'),
            forma_pagamento=Venda.FormaPagamento.PIX,
        )

        ItemVenda.objects.create(
            venda=venda_sem_cliente,
            produto=self.produto_devolvido,
            quantidade=1,
            preco_unitario=Decimal('100.00'),
        )

        response = self.client.post(
            self.url,
            self.dados_troca(venda=venda_sem_cliente.pk),
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(Troca.objects.count(), 0)

        self.assertIn('cliente_form', response.context)
        self.assertTrue(response.context['cliente_form'].errors)

    def test_venda_sem_cliente_e_associada_ao_cliente_cadastrado_na_troca(self):
        venda_sem_cliente = Venda.objects.create(
            valor_total=Decimal('100.00'),
            forma_pagamento=Venda.FormaPagamento.PIX,
        )

        ItemVenda.objects.create(
            venda=venda_sem_cliente,
            produto=self.produto_devolvido,
            quantidade=1,
            preco_unitario=Decimal('100.00'),
        )

        response = self.client.post(
            self.url,
            self.dados_troca(
                venda=venda_sem_cliente.pk,
                **{
                    'cliente-nome_cliente': 'Novo Cliente',
                    'cliente-telefone': '11988887777',
                },
            ),
        )

        venda_sem_cliente.refresh_from_db()
        troca = Troca.objects.get()
        self.assertRedirects(
            response,
            reverse('cupom_credito', kwargs={'troca_id': troca.pk}),
        )

        self.assertIsNotNone(venda_sem_cliente.cliente)
        self.assertEqual(troca.cliente, venda_sem_cliente.cliente)
        self.assertEqual(troca.venda, venda_sem_cliente)

        self.assertEqual(
            venda_sem_cliente.cliente.nome_cliente,
            'Novo Cliente',
        )

    def test_credito_gerado_e_somado_ao_saldo_existente(self):
        # O cliente já possui R$ 50,00 de crédito.
        MovimentacaoCredito.objects.create(
            cliente=self.cliente,
            tipo=MovimentacaoCredito.Tipo.GERADO,
            valor=Decimal('50.00'),
            saldo_apos=Decimal('50.00'),
        )

        # A devolução gera mais R$ 100,00.
        response = self.client.post(
            self.url,
            self.dados_troca(),
        )

        troca = Troca.objects.get()
        self.assertRedirects(
            response,
            reverse('cupom_credito', kwargs={'troca_id': troca.pk}),
        )

        self.assertEqual(
            troca.cupom_credito,
            Decimal('100.00'),
        )

        self.assertEqual(
            self.cliente.saldo_credito,
            Decimal('150.00'),
        )

        movimentacao = MovimentacaoCredito.objects.get(troca=troca)

        self.assertEqual(
            movimentacao.tipo,
            MovimentacaoCredito.Tipo.GERADO,
        )
        self.assertEqual(
            movimentacao.valor,
            Decimal('100.00'),
        )
        self.assertEqual(
            movimentacao.saldo_apos,
            Decimal('150.00'),
        )

    def test_nao_permite_devolver_e_entregar_o_mesmo_produto(self):
        response = self.client.post(
            self.url,
            self.dados_troca(
                produto_entregue=self.produto_devolvido.pk,
            ),
        )

        self.assertEqual(response.status_code, 200)

        self.assertContains(
            response,
            'O produto entregue deve ser diferente do produto devolvido.',
        )

        self.assertEqual(Troca.objects.count(), 0)

        self.produto_devolvido.refresh_from_db()

        self.assertEqual(
            self.produto_devolvido.quantidade_estoque,
            5,
        )