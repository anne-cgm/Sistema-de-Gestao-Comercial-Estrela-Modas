"""Registra alterações concluídas em formulários HTML."""


class AuditoriaMiddleware:
    ROTAS_EXPLICITAS = {
        'nova_venda',
        'trocas',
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
            return

        if request.method not in {'POST', 'PUT', 'PATCH', 'DELETE'}:
            return
        if rota.url_name in self.ROTAS_EXPLICITAS:
            return

        # Formulários inválidos voltam com HTTP 200; só conta o redirect
        # que confirma a conclusão da alteração.
        tipo_conteudo = response.get('Content-Type', '')
        if 'application/json' in tipo_conteudo or not 300 <= response.status_code < 400:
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
