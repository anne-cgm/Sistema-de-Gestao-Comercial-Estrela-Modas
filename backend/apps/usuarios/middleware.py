"""Registra acessos a páginas e operações concluídas na requisição HTTP."""


class AuditoriaMiddleware:
    ROTAS_EXPLICITAS = {
        'nova_venda',
        'api_usuarios',
        'api_usuario_detalhe',
        'trocas',
    }
    PAGINAS = {
        'dashboard': 'Dashboard',
        'relatorios': 'Relatórios',
        'trocas': 'Trocas',
        'nova_venda': 'Vendas',
        'usuarios': 'Usuários',
        'clientes': 'Clientes',
        'cliente_detalhes': 'Detalhes do cliente',
        'novo_cliente': 'Cadastro de cliente',
        'debitos': 'Débitos',
        'estoque': 'Estoque',
        'compras': 'Compras',
        'produtos': 'Produtos',
        'novo_produto': 'Cadastro de produto',
        'produto_detalhes': 'Detalhes do produto',
        'despesas': 'Despesas',
        'mais_opcoes': 'Mais opções',
        'cupom_credito': 'Cupom de crédito',
    }

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        response = self.get_response(request)
        self._registrar_se_aplicavel(request, response)
        return response

    def _registrar_se_aplicavel(self, request, response):
        usuario = getattr(request, 'user', None)
        rota = getattr(request, 'resolver_match', None)
        if not usuario or not usuario.is_authenticated or not rota:
            return
        if response.status_code >= 400 or rota.namespace == 'admin':
            return
        if request.path.startswith(('/api/', '/static/', '/media/')):
            return
        if rota.url_name in {'login', 'logout', 'recuperar_senha', 'redefinir_senha'}:
            return

        if request.method in {'GET', 'HEAD'}:
            if rota.url_name.startswith('api_') or rota.url_name == 'consultar_peca_qr':
                return
            pagina = self.PAGINAS.get(rota.url_name)
            if not pagina:
                pagina = (rota.url_name or 'pagina').replace('_', ' ').capitalize()
            if response.status_code >= 300:
                return
            self._registrar(
                request,
                'acesso_pagina',
                f'Acessou a página {pagina}.',
                entidade='pagina',
                entidade_id=rota.url_name,
                detalhes={'pagina': pagina, 'caminho': request.path},
            )
            return

        if request.method not in {'POST', 'PUT', 'PATCH', 'DELETE'}:
            return
        if rota.url_name in self.ROTAS_EXPLICITAS:
            return

        # Formulários HTML inválidos voltam com HTTP 200; só contam redirects
        # concluídos. APIs JSON confirmam sucesso com status 2xx.
        tipo_conteudo = response.get('Content-Type', '')
        sucesso = (
            response.status_code in {200, 201, 202, 204}
            if 'application/json' in tipo_conteudo
            else 300 <= response.status_code < 400
        )
        if not sucesso:
            return

        caminho = request.path
        verbo = request.method
        nome_rota = rota.url_name.replace('_', ' ') if rota.url_name else caminho
        self._registrar(
            request,
            'movimentacao_registrada',
            f'Registrou uma movimentação em {nome_rota}.',
            entidade=rota.url_name or 'operacao',
            entidade_id='',
            detalhes={'metodo': verbo, 'caminho': caminho},
        )

    @staticmethod
    def _registrar(request, *args, **kwargs):
        try:
            from .models import registrar_auditoria

            registrar_auditoria(request, *args, **kwargs)
        except Exception:
            # Falha na auditoria não deve derrubar a operação original.
            import logging

            logging.getLogger(__name__).exception('Falha ao registrar evento de auditoria.')
