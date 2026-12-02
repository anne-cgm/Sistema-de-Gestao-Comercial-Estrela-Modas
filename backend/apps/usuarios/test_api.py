
# Esses testes cobrem os limites de taxa e a validade do código de recuperação de senha.

# Solicitação: 3 tentativas por e-mail e 10 por IP
# Validação: 5 tentativas por e-mail e 20 por IP
# Redefinição: 5 tentativas por e-mail e 20 por IP
# E-mails diferentes: Contadores independentes
# Ações diferentes: Contadores independentes
# IPs diferentes: Contadores independentes
# Expiração: Permite novas tentativas
# Solicitação bloqueada: Continua com resposta genérica
# Validação e redefinição bloqueadas: Retornam HTTP 429
# Código de recuperação: Validade de 15 minutos

import json
import time

from datetime import timedelta

from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.test import RequestFactory, SimpleTestCase, TestCase
from django.urls import reverse
from django.utils import timezone

from .models import ConfiguracaoPermissoesFuncionarios
from .api import (
    _rate_limit_excedido,
    _obter_ip_cliente,
    _criar_codigo_recuperacao,
    api_solicitar_codigo_recuperacao,
    api_validar_codigo_recuperacao,
    api_recuperar_senha_com_codigo,
)


class PermissoesFuncionariosApiTests(TestCase):

    def setUp(self):
        self.admin = get_user_model().objects.create_user(
            login='admin',
            nome='Admin',
            email='admin@example.com',
            password='senha-teste-123',
        )
        self.admin.is_superuser = True
        self.admin.save(update_fields=['is_superuser'])
        self.client.force_login(self.admin)
        self.url = reverse('api_permissoes_funcionarios')

    def test_funcionario_nao_pode_alterar_permissoes(self):
        funcionario = get_user_model().objects.create_user(
            login='funcionario',
            nome='Funcionário',
            email='funcionario@example.com',
            password='senha-teste-123',
        )
        self.client.force_login(funcionario)

        response = self.client.put(
            self.url,
            data=json.dumps({'permissoes': ['clientes']}),
            content_type='application/json',
        )

        self.assertEqual(response.status_code, 403)

    def test_administrador_pode_consultar_e_atualizar_permissoes(self):
        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 200)
        self.assertIn('clientes', {opcao['chave'] for opcao in response.json()['opcoes']})

        response = self.client.put(
            self.url,
            data=json.dumps({'permissoes': ['clientes', 'debitos']}),
            content_type='application/json',
        )

        self.assertEqual(response.status_code, 200)
        configuracao = ConfiguracaoPermissoesFuncionarios.objects.get(pk=1)
        self.assertEqual(configuracao.permissoes, ['clientes', 'debitos'])

    def test_rejeita_modulo_desconhecido_sem_alterar_configuracao(self):
        response = self.client.put(
            self.url,
            data=json.dumps({'permissoes': ['modulo-inexistente']}),
            content_type='application/json',
        )

        self.assertEqual(response.status_code, 400)
        configuracao = ConfiguracaoPermissoesFuncionarios.objects.get(pk=1)
        self.assertEqual(configuracao.permissoes, [])


class RateLimitTestCase(SimpleTestCase):

    def setUp(self):
        cache.clear()
        self.factory = RequestFactory()

    def tearDown(self):
        cache.clear()

    def _solicitar(self, view, dados, ip='127.0.0.1'):
        request = self.factory.post(
            '/',
            data=json.dumps(dados),
            content_type='application/json',
        )
        request.META['REMOTE_ADDR'] = ip
        return view(request)

    # Testes das funções auxiliares

    def test_bloqueia_apos_ultrapassar_limite(self):
        identificador = 'teste@exemplo.com'

        for _ in range(3):
            self.assertFalse(
                _rate_limit_excedido(
                    'solicitar', identificador, limite=3
                )
            )

        self.assertTrue(
            _rate_limit_excedido(
                'solicitar', identificador, limite=3
            )
        )

    def test_limites_de_cada_acao(self):
        limites = {
            'solicitar': 3,
            'validar': 5,
            'redefinir': 5,
        }

        for acao, limite in limites.items():
            with self.subTest(acao=acao):
                identificador = f'{acao}@exemplo.com'

                for _ in range(limite):
                    self.assertFalse(
                        _rate_limit_excedido(
                            acao, identificador, limite=limite
                        )
                    )

                self.assertTrue(
                    _rate_limit_excedido(
                        acao, identificador, limite=limite
                    )
                )

    def test_emails_diferentes_possuem_contadores_independentes(self):
        self.assertFalse(
            _rate_limit_excedido('validar', 'ana@exemplo.com', 1)
        )
        self.assertTrue(
            _rate_limit_excedido('validar', 'ana@exemplo.com', 1)
        )

        self.assertFalse(
            _rate_limit_excedido('validar', 'bia@exemplo.com', 1)
        )

    def test_acoes_diferentes_possuem_contadores_independentes(self):
        identificador = 'teste@exemplo.com'

        self.assertFalse(
            _rate_limit_excedido('solicitar', identificador, 1)
        )
        self.assertTrue(
            _rate_limit_excedido('solicitar', identificador, 1)
        )

        self.assertFalse(
            _rate_limit_excedido('validar', identificador, 1)
        )

    def test_ips_diferentes_possuem_contadores_independentes(self):
        self.assertFalse(
            _rate_limit_excedido('solicitar_ip', '192.168.0.1', 1)
        )
        self.assertTrue(
            _rate_limit_excedido('solicitar_ip', '192.168.0.1', 1)
        )

        self.assertFalse(
            _rate_limit_excedido('solicitar_ip', '192.168.0.2', 1)
        )

    def test_obter_ip_cliente_utiliza_remote_addr(self):
        request = self.factory.post(
            '/',
            HTTP_X_FORWARDED_FOR='203.0.113.10',
        )
        request.META['REMOTE_ADDR'] = '192.168.0.1'

        self.assertEqual(
            _obter_ip_cliente(request),
            '192.168.0.1',
        )

    def test_codigo_de_recuperacao_tem_validade_de_15_minutos(self):
        antes = timezone.now()

        codigo, validade = _criar_codigo_recuperacao()

        depois = timezone.now()

        self.assertEqual(len(codigo), 14)
        self.assertEqual(codigo.count('-'), 2)

        diferenca = (validade - timezone.now()).total_seconds()

        self.assertAlmostEqual(
            diferenca,
            15 * 60,
            delta=1,
        )

    def test_contador_expira_apos_periodo_configurado(self):
        identificador = 'expiracao@exemplo.com'

        self.assertFalse(
            _rate_limit_excedido(
                'validar',
                identificador,
                limite=1,
                janela_segundos=1,
            )
        )

        self.assertTrue(
            _rate_limit_excedido(
                'validar',
                identificador,
                limite=1,
                janela_segundos=1,
            )
        )

        time.sleep(1.1)

        self.assertFalse(
            _rate_limit_excedido(
                'validar',
                identificador,
                limite=1,
                janela_segundos=1,
            )
        )

    # Testes dos endpoints

    def test_solicitacao_excedida_mantem_resposta_generica(self):
        email = 'teste@exemplo.com'

        for _ in range(3):
            _rate_limit_excedido('solicitar', email, limite=3)

        resposta = self._solicitar(
            api_solicitar_codigo_recuperacao,
            {'email': email},
        )

        self.assertEqual(resposta.status_code, 200)
        self.assertIn(
            'Se houver uma conta ativa',
            resposta.content.decode(),
        )
        self.assertEqual(
            resposta['Cache-Control'],
            'no-store',
        )

    def test_solicitacao_excedida_por_ip_mantem_resposta_generica(self):
        ip = '192.168.0.10'

        for _ in range(10):
            _rate_limit_excedido('solicitar_ip', ip, limite=10)

        resposta = self._solicitar(
            api_solicitar_codigo_recuperacao,
            {'email': 'teste@exemplo.com'},
            ip=ip,
        )

        self.assertEqual(resposta.status_code, 200)
        self.assertIn(
            'Se houver uma conta ativa',
            resposta.content.decode(),
        )
        self.assertEqual(
            resposta['Cache-Control'],
            'no-store',
        )

    def test_validacao_excedida_retorna_http_429(self):
        email = 'teste@exemplo.com'

        for _ in range(5):
            _rate_limit_excedido('validar', email, limite=5)

        resposta = self._solicitar(
            api_validar_codigo_recuperacao,
            {
                'email': email,
                'codigo': 'CODIGO-TESTE',
            },
        )

        self.assertEqual(resposta.status_code, 429)

    def test_validacao_excedida_por_ip_retorna_http_429(self):
        ip = '192.168.0.20'

        for _ in range(20):
            _rate_limit_excedido('validar_ip', ip, limite=20)

        resposta = self._solicitar(
            api_validar_codigo_recuperacao,
            {
                'email': 'teste@exemplo.com',
                'codigo': 'CODIGO-TESTE',
            },
            ip=ip,
        )

        self.assertEqual(resposta.status_code, 429)

    def test_redefinicao_excedida_retorna_http_429(self):
        email = 'teste@exemplo.com'

        for _ in range(5):
            _rate_limit_excedido('redefinir', email, limite=5)

        resposta = self._solicitar(
            api_recuperar_senha_com_codigo,
            {
                'email': email,
                'codigo': 'CODIGO-TESTE',
                'senha': 'SenhaTeste123!',
                'confirmacao': 'SenhaTeste123!',
            },
        )

        self.assertEqual(resposta.status_code, 429)

    def test_redefinicao_excedida_por_ip_retorna_http_429(self):
        ip = '192.168.0.30'

        for _ in range(20):
            _rate_limit_excedido('redefinir_ip', ip, limite=20)

        resposta = self._solicitar(
            api_recuperar_senha_com_codigo,
            {
                'email': 'teste@exemplo.com',
                'codigo': 'CODIGO-TESTE',
                'senha': 'SenhaTeste123!',
                'confirmacao': 'SenhaTeste123!',
            },
            ip=ip,
        )

        self.assertEqual(resposta.status_code, 429)
