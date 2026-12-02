"""Permissões fixas para as contas de funcionário."""

from functools import wraps

from django.contrib import messages
from django.shortcuts import redirect


PERMISSOES_FUNCIONARIO = {
    'dashboard': frozenset({'ler'}),
    'produtos': frozenset({'ler', 'inserir', 'editar', 'excluir'}),
    'estoque': frozenset({'ler', 'inserir', 'editar', 'excluir'}),
    'compras': frozenset({'ler', 'inserir', 'editar', 'excluir'}),
    'vendas': frozenset({'ler', 'inserir', 'editar', 'excluir'}),
    'clientes': frozenset({'ler', 'inserir', 'editar', 'excluir'}),
    'debitos': frozenset({'ler', 'inserir', 'editar', 'excluir'}),
    'trocas': frozenset({'ler', 'inserir', 'editar', 'excluir'}),
}
# Catálogo mantido para compatibilidade com dados legados; não controla acessos.
PAGINAS_PERMITIDAS = tuple(
    {'chave': modulo, 'nome': modulo.title(), 'descricao': ''}
    for modulo in PERMISSOES_FUNCIONARIO
)
ACOES_POR_METODO = {
    'GET': 'ler',
    'HEAD': 'ler',
    'POST': 'inserir',
    'PUT': 'editar',
    'PATCH': 'editar',
    'DELETE': 'excluir',
}


def permissoes_ativas_do_funcionario():
    """Mantém a lista de módulos para o menu e clientes de API existentes."""
    return {
        modulo for modulo, acoes in PERMISSOES_FUNCIONARIO.items() if acoes
    }


def acoes_ativas_do_funcionario():
    """Retorna as ações fixas para que a interface oculte controles indisponíveis."""
    return {
        modulo: sorted(acoes)
        for modulo, acoes in PERMISSOES_FUNCIONARIO.items()
    }


def funcionario_tem_permissao(modulo, acao):
    return acao in PERMISSOES_FUNCIONARIO.get(modulo, ())


def exigir_permissao(chave, *, acao=None, acoes_por_metodo=None):
    """Valida módulo e ação no servidor; administradores mantêm acesso total."""
    def decorar(view):
        @wraps(view)
        def verificar_acesso(request, *args, **kwargs):
            acao_solicitada = acao
            if acao_solicitada is None:
                acao_solicitada = (acoes_por_metodo or ACOES_POR_METODO).get(
                    request.method
                )
            permitido = funcionario_tem_permissao(chave, acao_solicitada)
            if request.user.is_superuser or permitido:
                return view(request, *args, **kwargs)

            messages.error(
                request,
                'Seu perfil não tem permissão para realizar esta ação.',
            )
            return redirect('mais_opcoes')

        return verificar_acesso
    return decorar
