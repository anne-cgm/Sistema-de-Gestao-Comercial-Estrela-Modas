"""Regras compartilhadas para o acesso dos funcionários às páginas."""

from functools import wraps

from django.contrib import messages
from django.shortcuts import redirect

from .models import ConfiguracaoPermissoesFuncionarios


PAGINAS_PERMITIDAS = (
    {'chave': 'dashboard', 'nome': 'Dashboard', 'descricao': 'Indicadores e resumo da loja.'},
    {'chave': 'produtos', 'nome': 'Produtos', 'descricao': 'Catálogo e cadastro de produtos.'},
    {'chave': 'estoque', 'nome': 'Estoque', 'descricao': 'Consulta de quantidades e reposição.'},
    {'chave': 'compras', 'nome': 'Compras', 'descricao': 'Registro de compras e entradas.'},
    {'chave': 'vendas', 'nome': 'Vendas', 'descricao': 'Registro de vendas.'},
    {'chave': 'clientes', 'nome': 'Clientes', 'descricao': 'Cadastro e consulta de clientes.'},
    {'chave': 'debitos', 'nome': 'Débitos', 'descricao': 'Consulta de débitos e pagamentos.'},
    {'chave': 'trocas', 'nome': 'Trocas', 'descricao': 'Registro e consulta de trocas.'},
    {'chave': 'despesas', 'nome': 'Despesas', 'descricao': 'Registro de despesas da loja.'},
    {'chave': 'relatorios', 'nome': 'Relatórios', 'descricao': 'Resumo e relatórios do sistema.'},
)
PERMISSOES_DISPONIVEIS = frozenset(pagina['chave'] for pagina in PAGINAS_PERMITIDAS)

PERMISSOES_FUNCIONARIO = {
    modulo: frozenset({'ler', 'inserir', 'editar', 'excluir'})
    for modulo in PERMISSOES_DISPONIVEIS
}
PERMISSOES_FUNCIONARIO['dashboard'] = frozenset({'ler'})

ACOES_POR_METODO = {
    'GET': 'ler',
    'HEAD': 'ler',
    'POST': 'inserir',
    'PUT': 'editar',
    'PATCH': 'editar',
    'DELETE': 'excluir',
}


def permissoes_ativas_do_funcionario():
    """Retorna os módulos atualmente habilitados pelo administrador."""
    permissoes = (
        ConfiguracaoPermissoesFuncionarios.objects
        .filter(pk=1)
        .values_list('permissoes', flat=True)
        .first()
    )
    return set(permissoes or [])


def acoes_ativas_do_funcionario():
    """Retorna as ações disponíveis nos módulos habilitados."""
    modulos = permissoes_ativas_do_funcionario()
    return {
        modulo: sorted(acoes)
        for modulo, acoes in PERMISSOES_FUNCIONARIO.items()
        if modulo in modulos
    }


def funcionario_tem_permissao(modulo, acao):
    return (
        modulo in permissoes_ativas_do_funcionario()
        and acao in PERMISSOES_FUNCIONARIO.get(modulo, ())
    )


def exigir_permissao(chave, *, acao=None, acoes_por_metodo=None):
    """Valida o módulo e a ação; administradores mantêm acesso total."""
    if chave not in PERMISSOES_DISPONIVEIS:
        raise ValueError(f'Permissão não cadastrada: {chave}')

    def decorar(view):
        @wraps(view)
        def verificar_acesso(request, *args, **kwargs):
            acao_solicitada = acao
            if acao_solicitada is None:
                acao_solicitada = (acoes_por_metodo or ACOES_POR_METODO).get(
                    request.method
                )
            if request.user.is_superuser or funcionario_tem_permissao(
                chave, acao_solicitada
            ):
                return view(request, *args, **kwargs)

            messages.error(
                request,
                'Seu perfil não tem permissão para realizar esta ação.',
            )
            return redirect('mais_opcoes')

        return verificar_acesso
    return decorar
