from datetime import datetime, timezone as datetime_timezone
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from .forms import PagamentoDebitoForm
from apps.vendas.models import Venda
from apps.usuarios.models import ConfiguracaoPermissoesFuncionarios
from .models import Cliente, PagamentoDebito, MovimentacaoCredito


class ClienteDetalhesViewTests(TestCase):
    def setUp(self):
        user = get_user_model().objects.create_user(
            login='teste',
            nome='Usuário de teste',
            email='teste@email.com',
            password='senha-teste-123',
        )
        ConfiguracaoPermissoesFuncionarios.objects.create(
            permissoes=['clientes'],
        )
        self.client.force_login(user)
        self.cliente = Cliente.objects.create(
            nome_cliente='Cliente Teste',
            telefone='11999999999',
        )

    def test_pagina_de_detalhes_carrega_em_requisicao_get(self):
        response = self.client.get(
            reverse('cliente_detalhes', kwargs={'pk': self.cliente.pk})
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Cliente Teste')
        self.assertNotContains(response, 'Informe o nome completo do cliente.')
        self.assertContains(
            response,
            f'href="{reverse("nova_venda")}?cliente={self.cliente.pk}"',
        )

    def test_pagina_de_detalhes_exibe_dialogo_de_confirmacao(self):
        response = self.client.get(
            reverse('cliente_detalhes', kwargs={'pk': self.cliente.pk})
        )

        self.assertContains(response, 'data-dialogo-excluir')
        self.assertContains(response, 'Confirmar exclusão')
        self.assertContains(
            response,
            reverse('excluir_cliente', kwargs={'pk': self.cliente.pk}),
        )
        conteudo = response.content.decode()
        posicoes_botoes = [
            conteudo.index('Salvar alterações'),
            conteudo.index('Excluir cliente'),
            conteudo.index('Nova venda'),
            conteudo.index('Consultar débitos'),
        ]
        self.assertEqual(posicoes_botoes, sorted(posicoes_botoes))

    def test_excluir_cliente_preserva_venda_e_pagamento(self):
        venda = Venda.objects.create(
            cliente=self.cliente,
            valor_total=Decimal('10.00'),
            forma_pagamento=Venda.FormaPagamento.FIADO,
        )
        pagamento = PagamentoDebito.objects.create(
            venda=venda,
            valor=Decimal('10.00'),
        )

        response = self.client.post(
            reverse('excluir_cliente', kwargs={'pk': self.cliente.pk})
        )

        self.assertRedirects(response, reverse('clientes'))
        self.assertFalse(Cliente.objects.filter(pk=self.cliente.pk).exists())
        venda.refresh_from_db()
        self.assertIsNone(venda.cliente)
        self.assertTrue(PagamentoDebito.objects.filter(pk=pagamento.pk).exists())

    def test_nao_exclui_cliente_com_debito_pendente_e_exibe_aviso(self):
        Venda.objects.create(
            cliente=self.cliente,
            valor_total=Decimal('10.00'),
            forma_pagamento=Venda.FormaPagamento.FIADO,
        )

        response = self.client.post(
            reverse('excluir_cliente', kwargs={'pk': self.cliente.pk})
        )

        self.assertEqual(response.status_code, 200)
        self.assertTrue(Cliente.objects.filter(pk=self.cliente.pk).exists())
        self.assertContains(
            response,
            'Não é possível excluir este cliente enquanto houver débitos pendentes.',
        )
        self.assertContains(response, 'data-erro-detalhes')

    def test_nao_exclui_cliente_com_credito_disponivel(self):
        MovimentacaoCredito.objects.create(
            cliente=self.cliente,
            tipo=MovimentacaoCredito.Tipo.GERADO,
            valor=Decimal('50.00'),
            saldo_apos=Decimal('50.00'),
        )

        response = self.client.post(
            reverse('excluir_cliente', kwargs={'pk': self.cliente.pk})
        )

        self.assertEqual(response.status_code, 200)
        self.assertTrue(
            Cliente.objects.filter(pk=self.cliente.pk).exists()
        )
        self.assertContains(
            response,
            'Não é possível excluir este cliente enquanto houver crédito disponível.',
        )
    def test_exclui_cliente_com_credito_zerado_preservando_historico(self):
        credito_gerado = MovimentacaoCredito.objects.create(
        cliente=self.cliente,
        tipo=MovimentacaoCredito.Tipo.GERADO,
        valor=Decimal('50.00'),
        saldo_apos=Decimal('50.00'),
    )

        credito_utilizado = MovimentacaoCredito.objects.create(
            cliente=self.cliente,
            tipo=MovimentacaoCredito.Tipo.UTILIZADO,
            valor=Decimal('50.00'),
            saldo_apos=Decimal('0.00'),
        )

        response = self.client.post(
            reverse('excluir_cliente', kwargs={'pk': self.cliente.pk})
        )

        self.assertRedirects(response, reverse('clientes'))

        self.assertFalse(
            Cliente.objects.filter(pk=self.cliente.pk).exists()
        )

        credito_gerado.refresh_from_db()
        credito_utilizado.refresh_from_db()

        self.assertIsNone(credito_gerado.cliente)
        self.assertIsNone(credito_utilizado.cliente)

        self.assertEqual(
            MovimentacaoCredito.objects.count(),
            2,
        )

    def test_exclusao_de_cliente_nao_aceita_requisicao_get(self):
        response = self.client.get(
            reverse('excluir_cliente', kwargs={'pk': self.cliente.pk})
        )

        self.assertEqual(response.status_code, 405)
        self.assertTrue(Cliente.objects.filter(pk=self.cliente.pk).exists())

    def test_rotulo_de_venda_usa_horario_local_de_sao_paulo(self):
        venda = Venda.objects.create(
            cliente=self.cliente,
            valor_total=Decimal('10.00'),
            forma_pagamento=Venda.FormaPagamento.FIADO,
        )
        Venda.objects.filter(pk=venda.pk).update(
            data_venda=datetime(2025, 3, 14, 15, tzinfo=datetime_timezone.utc)
        )
        venda.refresh_from_db()

        with timezone.override('UTC'):
            rotulo = PagamentoDebitoForm().label_from_instance(venda)

        self.assertIn('14/03/2025 12:00', rotulo)

class DebitosViewTests(TestCase):

# Testa: a view de débitos, incluindo registro de pagamentos parciais, tentativas de pagamento maior que o saldo devedor, tentativas de pagamento em dívida quitada e tentativas de pagamento para vendas sem débito.
# Esses testes verificam se a view está funcionando corretamente, se os formulários estão sendo processados corretamente e se os redirecionamentos e mensagens de erro estão sendo exibidos conforme esperado.

    def setUp(self):
        # Prepara os dados necessários antes de cada teste, criando um usuário teste para autenticação.
        self.user = get_user_model().objects.create_user(
            login='teste',
            nome='Usuário de teste',
            email='teste@email.com',
            password='senha-teste-123'
        )
        ConfiguracaoPermissoesFuncionarios.objects.create(
            permissoes=['debitos', 'vendas'],
        )

        self.client.force_login(self.user)

        self.cliente = Cliente.objects.create(
            nome_cliente='Cliente Teste',
            telefone='11999999999',
        )

        self.venda_fiada = Venda.objects.create(
            cliente=self.cliente,
            valor_total=Decimal('100.00'),
            forma_pagamento=Venda.FormaPagamento.FIADO
        )

        self.venda_pix = Venda.objects.create(
            cliente=self.cliente,
            valor_total=Decimal('100.00'),
            forma_pagamento=Venda.FormaPagamento.PIX
        )

        # Define a URL para a página de débitos, que será usada nos testes para acessar a view correspondente.
        self.url = reverse('debitos')

    def test_pagina_debitos_carrega_corretamente(self):
        response = self.client.get(self.url) # Simula um navegador acessando a URL da página de débitos, e guarda toda a resposta do Django na variável response.

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.context['total_pendente'],
            Decimal('100.00')
        )

        # Pega a lista de vendas com débito do contexto da resposta, e verifica se o tamanho da lista é 1, ou seja, se há apenas uma venda com débito (a venda fiada criada no setUp).
        self.assertEqual(
            len(response.context['vendas_com_debito']),
            1
        )

    def test_pagina_nova_venda_preseleciona_cliente_da_url(self):
        response = self.client.get(
            reverse('nova_venda'),
            {'cliente': self.cliente.pk},
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.context['form']['cliente'].value(),
            str(self.cliente.pk),
        )

    def test_registra_pagamento_parcial(self):
        # Simula o usuário preenchendo e enviando o formulário de pagamento parcial para a venda fiada. O método post envia os dados do formulário para a URL da página de débitos.
        response = self.client.post(self.url, {
            'venda': self.venda_fiada.id,
            'valor': '40.00',
            'valor_credito': '0.00',
            'forma_pagamento_restante': 'pix',
            'observacoes': 'Pagamento parcial de teste'
        })

        self.assertRedirects(response, self.url)
        self.assertEqual(PagamentoDebito.objects.count(), 1)

        pagamento = PagamentoDebito.objects.get()
        self.assertEqual(pagamento.valor, Decimal('40.00'))
        self.assertEqual(pagamento.forma_pagamento, PagamentoDebito.FormaPagamento.PIX)

        self.venda_fiada.refresh_from_db()
        self.assertEqual(self.venda_fiada.saldo_devedor, Decimal('60.00'))

    def criar_credito(self, valor):
        MovimentacaoCredito.objects.create(
            cliente=self.cliente,
            tipo=MovimentacaoCredito.Tipo.GERADO,
            valor=Decimal(valor),
            saldo_apos=Decimal(valor),
        )

    def test_registra_pagamento_integral_com_credito_disponivel(self):
        self.criar_credito('100.00')

        # Simula o envio de um formulário de pagamento integral, utilizando todo o crédito disponível do cliente. O método post envia os dados do formulário para a URL da página de débitos.
        response = self.client.post(self.url, {
            'venda': self.venda_fiada.id,
            'valor': '100.00',
            'valor_credito': '100.00',
            'forma_pagamento_restante': '',
            'observacoes': 'Pagamento integral com crédito disponível'
        })

        # Verifica se a resposta do Django foi um redirecionamento para a mesma página de débitos, indicando que o pagamento foi registrado com sucesso.
        self.assertRedirects(response, self.url)
        self.assertAlmostEqual(PagamentoDebito.objects.count(), 1)

        # Verifica se o pagamento foi registrado corretamente, garantindo que o valor do pagamento seja igual a 100.00 e que a forma de pagamento seja "Crédito da loja", indicando que o pagamento foi feito utilizando o crédito disponível do cliente.
        pagamento = PagamentoDebito.objects.get()
        self.assertEqual(pagamento.valor, Decimal('100.00'))
        self.assertEqual(
            pagamento.forma_pagamento,
            PagamentoDebito.FormaPagamento.CREDITO_LOJA,
        )

        movimentacao = MovimentacaoCredito.objects.get(
            tipo=MovimentacaoCredito.Tipo.UTILIZADO,
        )

        # Verifica se a movimentação de crédito foi registrada corretamente, garantindo que o valor utilizado seja igual a 100.00 e que o saldo após a utilização seja igual a 0.00, indicando que todo o crédito disponível do cliente foi utilizado no pagamento da dívida.
        self.assertEqual(movimentacao.valor, Decimal('100.00'))
        self.assertEqual(movimentacao.saldo_apos, Decimal('0.00'))

        # Verifica se o saldo de crédito do cliente foi atualizado corretamente após o pagamento integral, garantindo que o valor do saldo de crédito seja igual a 0.00, indicando que todo o crédito disponível do cliente foi utilizado no pagamento da dívida.
        self.assertEqual(self.cliente.saldo_credito, Decimal('0.00'))
        self.venda_fiada.refresh_from_db()
        self.assertEqual(self.venda_fiada.saldo_devedor, Decimal('0.00'))

    def test_registra_pagamento_misto_com_credito_e_pix(self):
        self.criar_credito('30.00')

        # Simula o envio de um formulário de pagamento misto, utilizando parte do crédito disponível do cliente e parte em PIX. O método post envia os dados do formulário para a URL da página de débitos.
        response = self.client.post(self.url, {
            'venda': self.venda_fiada.id,
            'valor': '100.00',
            'valor_credito': '30.00',
            'forma_pagamento_restante': 'pix',
            'observacoes': 'Pagamento misto com crédito e PIX'
        })

        # Verifica se a resposta do Django foi um redirecionamento para a mesma página de débitos, indicando que o pagamento foi registrado com sucesso.
        self.assertRedirects(response, self.url)
        self.assertEqual(PagamentoDebito.objects.count(), 2)

        # Verifica se os pagamentos foram registrados corretamente, separando o pagamento feito com crédito da loja e o pagamento feito com PIX.
        pagamento_credito = PagamentoDebito.objects.get(
            forma_pagamento=PagamentoDebito.FormaPagamento.CREDITO_LOJA
        )

        # Verifica se o valor do pagamento feito com crédito da loja é igual a 30.00, e se o valor do pagamento feito com PIX é igual a 70.00, correspondendo ao valor restante da dívida.
        pagamento_pix = PagamentoDebito.objects.get(
            forma_pagamento=PagamentoDebito.FormaPagamento.PIX,
        )

        # Verifica se os valores dos pagamentos foram registrados corretamente, garantindo que o pagamento com crédito da loja seja de 30.00 e o pagamento com PIX seja de 70.00, totalizando o valor da dívida de 100.00.
        self.assertEqual(pagamento_credito.valor, Decimal('30.00'))
        self.assertEqual(pagamento_pix.valor, Decimal('70.00'))

        movimentacao = MovimentacaoCredito.objects.get(
            tipo=MovimentacaoCredito.Tipo.UTILIZADO,
        )

        # Verifica se a movimentação de crédito foi registrada corretamente, garantindo que o valor utilizado seja de 30.00 e que o saldo após a utilização seja de 0.00, indicando que todo o crédito disponível do cliente foi utilizado no pagamento da dívida.
        self.assertEqual(movimentacao.saldo_apos, Decimal('0.00'))
        self.assertEqual(self.cliente.saldo_credito, Decimal('0.00'))

        # Verifica se o saldo devedor da venda fiada foi atualizado corretamente após o pagamento misto, garantindo que o valor do saldo devedor seja igual a 0.00, indicando que a dívida foi quitada com sucesso.
        self.venda_fiada.refresh_from_db()
        self.assertEqual(self.venda_fiada.saldo_devedor, Decimal('0.00'))

    def test_rejeita_pagamento_com_credito_insuficiente(self):
        self.criar_credito('20.00')

        # Simula o envio de um formulário de pagamento com valor total de 100.00, sendo 30.00 pagos com crédito e o restante (70.00) pagos com PIX. O cliente possui apenas 20.00 de crédito disponível, portanto, o pagamento deve ser rejeitado.
        response = self.client.post(self.url, {
            'venda': self.venda_fiada.id,
            'valor': '100.00',
            'valor_credito': '30.00',
            'forma_pagamento_restante': 'pix',
            'observacoes': 'Tentativa de pagamento com crédito insuficiente'
        })

        # Verifica se a resposta do Django foi um status code 200 (indicando que a página foi carregada corretamente), e se nenhum novo registro de pagamento foi criado no banco de dados, ou seja, o pagamento não foi registrado.
        self.assertEqual(response.status_code, 200)
        self.assertEqual(PagamentoDebito.objects.count(), 0)

        movimentacoes_utilizadas = MovimentacaoCredito.objects.filter(
            tipo=MovimentacaoCredito.Tipo.UTILIZADO,
        )

        # Verifica se não houve movimentações de crédito registradas, ou seja, se nenhum crédito foi utilizado indevidamente.
        self.assertEqual(movimentacoes_utilizadas.count(), 0)

        # Verifica se o saldo de crédito do cliente permanece inalterado após a tentativa de pagamento inválido, e se o valor do saldo de crédito é igual a 20.00 (o valor original do crédito disponível).
        self.assertEqual(self.cliente.saldo_credito, Decimal('20.00'))

        # Verifica se o saldo devedor da venda fiada permanece inalterado após a tentativa de pagamento inválido, e se o valor do saldo devedor é igual a 100.00 (o valor original da venda fiada).
        self.venda_fiada.refresh_from_db()
        self.assertEqual(self.venda_fiada.saldo_devedor, Decimal('100.00'))

    def test_historico_de_recebimentos_exibe_valores_da_divida(self):
        primeiro_pagamento = PagamentoDebito.objects.create(
            venda=self.venda_fiada,
            valor=Decimal('40.00'),
        )
        segundo_pagamento = PagamentoDebito.objects.create(
            venda=self.venda_fiada,
            valor=Decimal('10.00'),
        )
        PagamentoDebito.objects.filter(pk=primeiro_pagamento.pk).update(
            data_pagamento=datetime(2026, 1, 2, 12, tzinfo=datetime_timezone.utc),
        )
        PagamentoDebito.objects.filter(pk=segundo_pagamento.pk).update(
            data_pagamento=datetime(2026, 1, 1, 12, tzinfo=datetime_timezone.utc),
        )

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 200)
        pagamentos = response.context['pagamentos_recentes']
        self.assertEqual(len(pagamentos), 2)
        self.assertEqual(
            [pagamento.pk for pagamento in pagamentos],
            [segundo_pagamento.pk, primeiro_pagamento.pk],
        )
        pagamentos_por_id = {pagamento.pk: pagamento for pagamento in pagamentos}
        primeiro = pagamentos_por_id[primeiro_pagamento.pk]
        segundo = pagamentos_por_id[segundo_pagamento.pk]
        self.assertEqual(primeiro.venda.valor_total, Decimal('100.00'))
        self.assertEqual(primeiro.valor, Decimal('40.00'))
        self.assertEqual(primeiro.total_pago_venda, Decimal('40.00'))
        self.assertEqual(primeiro.saldo_restante, Decimal('60.00'))
        self.assertEqual(segundo.venda.valor_total, Decimal('100.00'))
        self.assertEqual(segundo.valor, Decimal('10.00'))
        self.assertEqual(segundo.total_pago_venda, Decimal('50.00'))
        self.assertEqual(segundo.saldo_restante, Decimal('50.00'))

        self.assertContains(response, 'Valor original da dívida: R$ 100,00')
        self.assertContains(response, 'Total pago até agora: R$ 40,00')
        self.assertContains(response, 'Saldo restante: R$ 60,00')
        self.assertContains(response, 'Total pago até agora: R$ 50,00')
        self.assertContains(response, 'Saldo restante: R$ 50,00')
        self.assertContains(response, 'Este recebimento: R$ 40,00')
        self.assertContains(response, 'Este recebimento: R$ 10,00')

    def test_nao_registra_pagamento_maior_que_saldo(self):
        # Simula o envio de um formulário de pagamento com valor maior que o saldo devedor da venda fiada. O método post envia os dados do formulário para a URL da página de débitos.
        response = self.client.post(self.url, {
            'venda': self.venda_fiada.id,
            'valor': '150.00',
            'observacoes': 'Tentativa de pagamento maior que o saldo'
        })

        # Verifica se a resposta do Django foi um status code 200 (indicando que a página foi carregada corretamente), e se nenhum novo registro de pagamento foi criado no banco de dados, ou seja, o pagamento não foi registrado.
        self.assertEqual(response.status_code, 200)
        self.assertEqual(PagamentoDebito.objects.count(), 0)

        # Verifica se o saldo devedor da venda fiada permanece inalterado após a tentativa de pagamento inválido, e se o valor do saldo devedor é igual a 100.00 (o valor original da venda fiada).
        self.venda_fiada.refresh_from_db()
        self.assertEqual(
            self.venda_fiada.saldo_devedor,
            Decimal('100.00')
        )

    def test_nao_registra_pagamento_em_divida_quitada(self):
    # Primeiro, quita a dívida com um pagamento integral.
        PagamentoDebito.objects.create(
            venda=self.venda_fiada,
            valor=Decimal('100.00')
        )

        # Tenta registrar outro pagamento para a mesma venda.
        response = self.client.post(self.url, {
            'venda': self.venda_fiada.id,
            'valor': '10.00',
            'observacoes': 'Tentativa de pagamento em dívida quitada'
        })

        # A página deve ser exibida novamente, sem registrar o pagamento.
        self.assertEqual(response.status_code, 200)
        self.assertEqual(PagamentoDebito.objects.count(), 1)

        # Confirma que a dívida continua quitada.
        self.venda_fiada.refresh_from_db()
        self.assertEqual(
            self.venda_fiada.saldo_devedor,
            Decimal('0.00')
        )

    def test_nao_registra_pagamento_para_venda_sem_debito(self):
        # Simula o envio de um formulário de pagamento para uma venda que não possui débito (venda_pix). O método post envia os dados do formulário para a URL da página de débitos.
        response = self.client.post(self.url, {
            'venda': self.venda_pix.id,
            'valor': '10.00',
            'observacoes': 'Tentativa de pagamento para venda sem débito'
        })

        # Verifica se a resposta do Django foi um status code 200 (indicando que a página foi carregada corretamente), e se nenhum novo registro de pagamento foi criado no banco de dados, ou seja, o pagamento não foi registrado.
        self.assertEqual(response.status_code, 200)
        self.assertEqual(PagamentoDebito.objects.count(), 0)

        # Verifica se o saldo devedor da venda_pix permanece inalterado após a tentativa de pagamento inválido, e se o valor do saldo devedor é igual a 0.00 (indicando que não há débito).
        self.venda_pix.refresh_from_db()
        self.assertEqual(
            self.venda_pix.saldo_devedor,
            Decimal('0.00')
        )
