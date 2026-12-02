
# Testes de acesso, gestão de contas, recuperação de senha e auditoria.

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
import re
import time

from datetime import timedelta

from django.contrib.auth import get_user_model
from django.contrib.auth.hashers import make_password
from django.core import mail
from django.core.cache import cache
from django.http import HttpResponse, HttpResponseRedirect
from django.test import RequestFactory, SimpleTestCase, TestCase
from django.urls import resolve, reverse
from django.utils import timezone

from .models import (
    RegistroAuditoria,
    limite_retencao_auditoria,
)
from .middleware import AuditoriaMiddleware
from .permissoes import PERMISSOES_FIXAS_FUNCIONARIOS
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
        self.funcionario = get_user_model().objects.create_user(
            login='funcionario',
            nome='Funcionário',
            email='funcionario@example.com',
            password='senha-teste-123',
        )
        self.url = reverse('api_permissoes_funcionarios')
        self.client.force_login(self.admin)

    def test_funcionario_nao_pode_consultar_configuracao_de_permissoes(self):
        self.client.force_login(self.funcionario)
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 403)

    def test_administrador_consulta_permissoes_fixadas(self):
        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(set(response.json()['permissoes']), PERMISSOES_FIXAS_FUNCIONARIOS)
        self.assertIn('clientes', {opcao['chave'] for opcao in response.json()['opcoes']})

    def test_api_nao_permite_editar_permissoes_nem_para_administrador(self):
        response = self.client.put(
            self.url,
            data=json.dumps({'permissoes': ['clientes']}),
            content_type='application/json',
        )

        self.assertEqual(response.status_code, 405)

    def test_acesso_do_funcionario_nao_depende_de_configuracao_salva(self):
        self.client.force_login(self.funcionario)
        response = self.client.get(reverse('api_acesso_atual'))

        self.assertEqual(response.status_code, 200)
        permissoes = set(response.json()['permissoes'])
        self.assertEqual(permissoes, PERMISSOES_FIXAS_FUNCIONARIOS)
        self.assertTrue({'despesas', 'relatorios', 'usuarios'}.isdisjoint(permissoes))

    def test_administrador_mantem_acesso_a_todos_os_modulos(self):
        response = self.client.get(reverse('api_acesso_atual'))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(set(response.json()['permissoes']), {'dashboard', 'produtos', 'estoque', 'compras', 'vendas', 'clientes', 'debitos', 'trocas', 'despesas', 'relatorios'})


class GestaoUsuariosApiTests(TestCase):
    def setUp(self):
        self.Usuario = get_user_model()
        self.admin = self.Usuario.objects.create_user(
            login='admin', nome='Administradora', email='admin@example.com',
            password='senha-teste-123', is_superuser=True, is_staff=True,
        )
        self.funcionario = self.Usuario.objects.create_user(
            login='funcionario', nome='Funcionário', email='funcionario@example.com',
            password='senha-teste-123',
        )
        self.url = reverse('api_usuarios')
        self.client.force_login(self.admin)

    @staticmethod
    def dados_usuario(**alteracoes):
        dados = {
            'login': 'vendedora',
            'nome': 'Vendedora da Loja',
            'email': 'vendedora@example.com',
            'perfil': 'funcionario',
            'ativo': 'sim',
            'novaSenha': 'NovaSenha_Forte_2026!',
            'confirmarSenha': 'NovaSenha_Forte_2026!',
        }
        dados.update(alteracoes)
        return dados

    def post_json(self, url, dados):
        return self.client.post(url, data=json.dumps(dados), content_type='application/json')

    def test_listagem_de_usuarios_exige_administrador(self):
        self.client.force_login(self.funcionario)
        self.assertEqual(self.client.get(self.url).status_code, 403)

        self.client.logout()
        self.assertEqual(self.client.get(self.url).status_code, 401)

    def test_administrador_lista_usuarios_com_perfil_e_status(self):
        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 200)
        funcionario = next(
            item for item in response.json()['usuarios']
            if item['login'] == 'funcionario'
        )
        self.assertEqual(funcionario['perfil'], 'funcionario')
        self.assertTrue(funcionario['ativo'])

    def test_administrador_cria_funcionario_com_senha_criptografada_e_auditoria(self):
        response = self.post_json(self.url, self.dados_usuario())

        self.assertEqual(response.status_code, 201)
        usuario = self.Usuario.objects.get(login='vendedora')
        self.assertTrue(usuario.check_password('NovaSenha_Forte_2026!'))
        self.assertFalse(usuario.is_superuser)
        self.assertEqual(response.json()['usuario']['perfil'], 'funcionario')
        self.assertTrue(RegistroAuditoria.objects.filter(acao='usuario_criado').exists())

    def test_rejeita_login_duplicado_sem_criar_conta(self):
        self.post_json(self.url, self.dados_usuario())
        response = self.post_json(self.url, self.dados_usuario(email='outra@example.com'))

        self.assertEqual(response.status_code, 400)
        self.assertIn('login', response.json()['erros'])
        self.assertEqual(self.Usuario.objects.filter(login='vendedora').count(), 1)

    def test_rejeita_email_duplicado_e_senhas_diferentes(self):
        dados = self.dados_usuario(email='funcionario@example.com')
        resposta_email = self.post_json(self.url, dados)
        self.assertEqual(resposta_email.status_code, 400)
        self.assertIn('email', resposta_email.json()['erros'])

        dados = self.dados_usuario(confirmarSenha='SenhaDiferente_2026!')
        resposta_senha = self.post_json(self.url, dados)
        self.assertEqual(resposta_senha.status_code, 400)
        self.assertIn('confirmarSenha', resposta_senha.json()['erros'])
        self.assertFalse(self.Usuario.objects.filter(login='vendedora').exists())

    def test_cria_administrador_com_acesso_administrativo(self):
        response = self.post_json(
            self.url,
            self.dados_usuario(
                login='gerente', email='gerente@example.com', perfil='administrador',
            ),
        )

        self.assertEqual(response.status_code, 201)
        usuario = self.Usuario.objects.get(login='gerente')
        self.assertTrue(usuario.is_superuser)
        self.assertTrue(usuario.is_staff)

    def test_administrador_edita_e_exclui_conta_com_auditoria(self):
        usuario = self.Usuario.objects.create_user(
            login='estoquista', nome='Estoque', email='estoque@example.com', password='senha-teste-123',
        )
        url_detalhe = reverse('api_usuario_detalhe', args=[usuario.pk])
        dados = self.dados_usuario(
            login='estoquista', nome='Nova pessoa do estoque', email='estoque@example.com',
            novaSenha='SenhaNova_Forte_2026!',
            confirmarSenha='SenhaNova_Forte_2026!', ativo='nao',
        )

        resposta_edicao = self.client.patch(
            url_detalhe, data=json.dumps(dados), content_type='application/json',
        )
        self.assertEqual(resposta_edicao.status_code, 200)
        usuario.refresh_from_db()
        self.assertEqual(usuario.nome, 'Nova pessoa do estoque')
        self.assertFalse(usuario.is_active)
        self.assertTrue(usuario.check_password('SenhaNova_Forte_2026!'))
        self.assertTrue(RegistroAuditoria.objects.filter(acao='usuario_atualizado').exists())

        resposta_exclusao = self.client.delete(url_detalhe)
        self.assertEqual(resposta_exclusao.status_code, 200)
        self.assertFalse(self.Usuario.objects.filter(pk=usuario.pk).exists())
        self.assertTrue(RegistroAuditoria.objects.filter(acao='usuario_excluido').exists())

    def test_impede_autodesativacao_e_autoexclusao_do_administrador(self):
        url_detalhe = reverse('api_usuario_detalhe', args=[self.admin.pk])
        dados = self.dados_usuario(
            login='admin', nome='Administradora', email='admin@example.com',
            novaSenha='', confirmarSenha='', ativo='nao', perfil='administrador',
        )

        resposta_edicao = self.client.patch(
            url_detalhe, data=json.dumps(dados), content_type='application/json',
        )
        resposta_rebaixamento = self.client.patch(
            url_detalhe,
            data=json.dumps({**dados, 'ativo': 'sim', 'perfil': 'funcionario'}),
            content_type='application/json',
        )
        resposta_exclusao = self.client.delete(url_detalhe)

        self.assertEqual(resposta_edicao.status_code, 400)
        self.assertEqual(resposta_rebaixamento.status_code, 400)
        self.assertEqual(resposta_exclusao.status_code, 400)
        self.assertTrue(self.Usuario.objects.filter(pk=self.admin.pk).exists())

    def test_funcionario_nao_pode_criar_usuario(self):
        self.client.force_login(self.funcionario)
        response = self.post_json(self.url, self.dados_usuario())

        self.assertEqual(response.status_code, 403)
        self.assertFalse(self.Usuario.objects.filter(login='vendedora').exists())

    def test_tela_usuarios_e_somente_administrativa_e_sem_editor_de_permissoes(self):
        self.client.force_login(self.funcionario)
        self.assertRedirects(
            self.client.get(reverse('usuarios')),
            reverse('mais_opcoes'),
            fetch_redirect_response=False,
        )

        self.client.force_login(self.admin)
        response = self.client.get(reverse('usuarios'))
        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response, 'Permissões dos funcionários')


class AuditoriaTests(TestCase):
    def setUp(self):
        self.admin = get_user_model().objects.create_user(
            login='admin', nome='Administradora', email='admin@example.com',
            password='senha-teste-123', is_superuser=True,
        )
        self.client.force_login(self.admin)

    def test_api_auditoria_exibe_apenas_alteracoes_dentro_dos_12_meses(self):
        limite = limite_retencao_auditoria()
        expirado = RegistroAuditoria.objects.create(
            nome_usuario='Admin', login_usuario='admin', acao='produto_editado',
            descricao='Registro antigo',
        )
        RegistroAuditoria.objects.filter(pk=expirado.pk).update(
            criado_em=limite - timedelta(seconds=1),
        )
        recente = RegistroAuditoria.objects.create(
            nome_usuario='Admin', login_usuario='admin', acao='produto_editado',
            descricao='Alteração recente',
        )
        acesso = RegistroAuditoria.objects.create(
            nome_usuario='Admin', login_usuario='admin', acao='acesso_pagina',
            descricao='Acessou uma tela',
        )

        response = self.client.get(reverse('api_auditoria'))

        self.assertEqual(response.status_code, 200)
        self.assertEqual([item['id'] for item in response.json()['registros']], [recente.pk])
        self.assertEqual(response.json()['total'], 1)
        self.assertFalse(RegistroAuditoria.objects.filter(pk=expirado.pk).exists())
        self.assertTrue(RegistroAuditoria.objects.filter(pk=acesso.pk).exists())

    def test_api_auditoria_exige_administrador(self):
        funcionario = get_user_model().objects.create_user(
            login='funcionario', nome='Funcionário', email='funcionario@example.com',
            password='senha-teste-123',
        )
        self.client.force_login(funcionario)

        self.assertEqual(self.client.get(reverse('api_auditoria')).status_code, 403)


class AuditoriaMiddlewareTests(TestCase):
    def setUp(self):
        self.usuario = get_user_model().objects.create_user(
            login='funcionario', nome='Funcionário', email='funcionario@example.com',
            password='senha-teste-123',
        )
        self.factory = RequestFactory()

    def test_acesso_get_nao_gera_registro_de_auditoria(self):
        request = self.factory.get('/dashboard/')
        request.user = self.usuario
        request.resolver_match = resolve(request.path)

        AuditoriaMiddleware(lambda req: HttpResponse('ok'))(request)

        self.assertFalse(RegistroAuditoria.objects.exists())

    def test_post_concluido_registra_alteracao_e_post_invalido_nao(self):
        middleware = AuditoriaMiddleware(lambda req: HttpResponseRedirect('/clientes/'))
        request = self.factory.post('/clientes/novo/')
        request.user = self.usuario
        request.resolver_match = resolve(request.path)
        middleware(request)

        self.assertEqual(RegistroAuditoria.objects.filter(acao='movimentacao_registrada').count(), 1)

        request_invalido = self.factory.post('/clientes/novo/')
        request_invalido.user = self.usuario
        request_invalido.resolver_match = resolve(request_invalido.path)
        AuditoriaMiddleware(lambda req: HttpResponse('formulário inválido'))(request_invalido)

        self.assertEqual(RegistroAuditoria.objects.filter(acao='movimentacao_registrada').count(), 1)


class PasswordRecoveryFlowTests(TestCase):
    def setUp(self):
        cache.clear()
        self.usuario = get_user_model().objects.create_user(
            login='recuperacao', nome='Usuária', email='recuperacao@example.com',
            password='SenhaAntiga_2026!',
        )

    def tearDown(self):
        cache.clear()

    def post_json(self, route_name, dados):
        return self.client.post(
            reverse(route_name), data=json.dumps(dados), content_type='application/json',
        )

    def test_solicita_valida_e_consume_codigo_uma_unica_vez(self):
        with self.settings(EMAIL_BACKEND='django.core.mail.backends.locmem.EmailBackend'):
            solicitacao = self.post_json(
                'api_solicitar_codigo_recuperacao', {'email': self.usuario.email},
            )

        self.assertEqual(solicitacao.status_code, 200)
        self.assertEqual(len(mail.outbox), 1)
        codigo = re.search(r'código de recuperação é: ([A-Z0-9-]+)', mail.outbox[0].body).group(1)

        validacao = self.post_json(
            'api_validar_codigo_recuperacao',
            {'email': self.usuario.email, 'codigo': codigo.lower()},
        )
        self.assertEqual(validacao.status_code, 200)
        self.assertTrue(validacao.json()['valido'])

        redefinicao = self.post_json(
            'api_recuperar_senha_com_codigo',
            {
                'email': self.usuario.email,
                'codigo': codigo,
                'senha': 'SenhaNova_Forte_2026!',
                'confirmacao': 'SenhaNova_Forte_2026!',
            },
        )
        self.assertEqual(redefinicao.status_code, 200)
        self.usuario.refresh_from_db()
        self.assertTrue(self.usuario.check_password('SenhaNova_Forte_2026!'))
        self.assertEqual(self.usuario.codigo_recuperacao_hash, '')

        reutilizacao = self.post_json(
            'api_recuperar_senha_com_codigo',
            {
                'email': self.usuario.email,
                'codigo': codigo,
                'senha': 'OutraSenha_Forte_2026!',
                'confirmacao': 'OutraSenha_Forte_2026!',
            },
        )
        self.assertEqual(reutilizacao.status_code, 400)

    def test_codigo_expirado_nao_pode_ser_validado(self):
        self.usuario.codigo_recuperacao_hash = make_password('CODIGO-EXPIRADO')
        self.usuario.codigo_recuperacao_expira_em = timezone.now() - timedelta(minutes=1)
        self.usuario.save(update_fields=[
            'codigo_recuperacao_hash', 'codigo_recuperacao_expira_em',
        ])

        response = self.post_json(
            'api_validar_codigo_recuperacao',
            {'email': self.usuario.email, 'codigo': 'CODIGO-EXPIRADO'},
        )

        self.assertEqual(response.status_code, 400)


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
