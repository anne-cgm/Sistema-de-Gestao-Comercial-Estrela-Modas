import json
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from apps.usuarios.models import ConfiguracaoPermissoesFuncionarios
from apps.vendas.models import Venda

from .models import Cliente, MovimentacaoCredito, PagamentoDebito


class ClientesApiTests(TestCase):
    def setUp(self):
        usuario = get_user_model().objects.create_user(
            login='api-teste',
            nome='Usuário API',
            email='api-teste@email.com',
            password='senha-teste-123',
        )
        self.configuracao = ConfiguracaoPermissoesFuncionarios.objects.create(
            permissoes=['clientes', 'debitos'],
        )
        self.client.force_login(usuario)
        self.cliente = Cliente.objects.create(
            nome_cliente='Maria Teste',
            telefone='11999999999',
        )
        self.venda = Venda.objects.create(
            cliente=self.cliente,
            valor_total=Decimal('100.00'),
            forma_pagamento=Venda.FormaPagamento.FIADO,
        )

    def json(self, dados):
        return json.dumps(dados)

    def test_lista_clientes_retorna_saldos_e_permite_busca(self):
        response = self.client.get(reverse('api_clientes'), {'q': 'Maria'})

        self.assertEqual(response.status_code, 200)
        dados = response.json()['clientes']
        self.assertEqual(len(dados), 1)
        self.assertEqual(dados[0]['id'], self.cliente.pk)
        self.assertEqual(dados[0]['saldo_devedor'], '100.00')
        self.assertEqual(dados[0]['saldo_credito'], '0.00')

    def test_bloqueia_api_quando_modulo_nao_esta_configurado(self):
        self.configuracao.permissoes = ['debitos']
        self.configuracao.save(update_fields=['permissoes'])

        response = self.client.get(reverse('api_clientes'))

        self.assertEqual(response.status_code, 403)

    def test_cria_cliente_com_json(self):
        response = self.client.post(
            reverse('api_clientes'),
            data=self.json({'nome': 'Ana Silva', 'telefone': '11988887777'}),
            content_type='application/json',
        )

        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.json()['cliente']['nome'], 'Ana Silva')
        self.assertTrue(Cliente.objects.filter(nome_cliente='Ana Silva').exists())

    def test_atualiza_cliente_com_patch(self):
        response = self.client.patch(
            reverse('api_cliente_detalhe', args=[self.cliente.pk]),
            data=self.json({'telefone': '11900001111'}),
            content_type='application/json',
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()['cliente']['telefone'], '11900001111')

    def test_patch_sem_campos_retorna_erro(self):
        response = self.client.patch(
            reverse('api_cliente_detalhe', args=[self.cliente.pk]),
            data=self.json({}),
            content_type='application/json',
        )

        self.assertEqual(response.status_code, 400)
        self.assertIn('erro', response.json())

    def test_exclusao_impedida_com_debito_em_aberto(self):
        response = self.client.delete(
            reverse('api_cliente_detalhe', args=[self.cliente.pk]),
        )

        self.assertEqual(response.status_code, 409)
        self.assertTrue(Cliente.objects.filter(pk=self.cliente.pk).exists())

    def test_consulta_historico_e_saldo_de_credito(self):
        MovimentacaoCredito.objects.create(
            cliente=self.cliente,
            tipo=MovimentacaoCredito.Tipo.GERADO,
            valor=Decimal('30.00'),
            saldo_apos=Decimal('30.00'),
        )

        response = self.client.get(
            reverse('api_credito_cliente', args=[self.cliente.pk]),
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()['saldo'], '30.00')
        self.assertEqual(len(response.json()['movimentacoes']), 1)


class DebitosApiTests(TestCase):
    def setUp(self):
        usuario = get_user_model().objects.create_user(
            login='api-debitos',
            nome='Usuário API',
            email='api-debitos@email.com',
            password='senha-teste-123',
        )
        ConfiguracaoPermissoesFuncionarios.objects.create(
            permissoes=['clientes', 'debitos'],
        )
        self.client.force_login(usuario)
        self.cliente = Cliente.objects.create(nome_cliente='Cliente Débito')
        self.venda = Venda.objects.create(
            cliente=self.cliente,
            valor_total=Decimal('100.00'),
            forma_pagamento=Venda.FormaPagamento.FIADO,
        )

    def json(self, dados):
        return json.dumps(dados)

    def test_lista_debitos_abertos(self):
        response = self.client.get(reverse('api_debitos'))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.json()['debitos']), 1)
        self.assertEqual(response.json()['total_pendente'], '100.00')

    def test_registra_pagamento_e_atualiza_saldo_devedor(self):
        response = self.client.post(
            reverse('api_debito_pagamentos', args=[self.venda.pk]),
            data=self.json({
                'valor': '25.00',
                'forma_pagamento_restante': 'pix',
            }),
            content_type='application/json',
        )

        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.json()['debito']['saldo_devedor'], '75.00')
        self.assertEqual(PagamentoDebito.objects.get().forma_pagamento, 'pix')

    def test_registra_pagamento_misto_e_consumo_de_credito(self):
        MovimentacaoCredito.objects.create(
            cliente=self.cliente,
            tipo=MovimentacaoCredito.Tipo.GERADO,
            valor=Decimal('20.00'),
            saldo_apos=Decimal('20.00'),
        )

        response = self.client.post(
            reverse('api_debito_pagamentos', args=[self.venda.pk]),
            data=self.json({
                'valor': '50.00',
                'valor_credito': '20.00',
                'forma_pagamento_restante': 'pix',
            }),
            content_type='application/json',
        )

        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.json()['debito']['saldo_devedor'], '50.00')
        self.assertEqual(self.cliente.saldo_credito, Decimal('0.00'))
        self.assertEqual(
            MovimentacaoCredito.objects.filter(tipo=MovimentacaoCredito.Tipo.UTILIZADO).count(),
            1,
        )

    def test_rejeita_pagamento_maior_que_saldo(self):
        response = self.client.post(
            reverse('api_debito_pagamentos', args=[self.venda.pk]),
            data=self.json({
                'valor': '150.00',
                'forma_pagamento_restante': 'pix',
            }),
            content_type='application/json',
        )

        self.assertEqual(response.status_code, 400)
        self.assertEqual(PagamentoDebito.objects.count(), 0)

    def test_api_retorna_401_sem_sessao(self):
        self.client.logout()

        response = self.client.get(reverse('api_debitos'))

        self.assertEqual(response.status_code, 401)
