import json
import re
import secrets
import logging
import hashlib
from django.core.mail import send_mail
from functools import wraps
from datetime import datetime, timedelta

from django.contrib.auth.hashers import check_password, make_password
from django.core.cache import cache
from django.contrib.auth.password_validation import validate_password
from django.contrib.auth.decorators import login_required
from django.core.exceptions import ValidationError
from django.core.validators import validate_email
from django.db import DatabaseError, transaction
from django.http import JsonResponse
from django.utils import timezone
from django.views.decorators.http import require_http_methods

from .models import (
    ConfiguracaoPermissoesFuncionarios,
    RegistroAuditoria,
    Usuario,
    registrar_auditoria,
)
from .permissoes import (
    PERMISSOES_FUNCIONARIO,
    PERMISSOES_DISPONIVEIS,
    PAGINAS_PERMITIDAS,
    permissoes_ativas_do_funcionario,
)

logger = logging.getLogger(__name__)

def _chave_rate_limit(acao, identificador):
    """Gera uma chave sem armazenar o e-mail diretamente no cache."""
    identificador_hash = hashlib.sha256(
        identificador.encode('utf-8')
    ).hexdigest()

    return f'estrela:rate-limit:{acao}:{identificador_hash}'


def _rate_limit_excedido(acao, identificador, limite, janela_segundos=900):
    """
    Registra uma tentativa e informa se o limite foi ultrapassado.
    O período padrão é de 15 minutos.
    """
    chave = _chave_rate_limit(acao, identificador)

    if cache.add(chave, 1, timeout=janela_segundos):
        return False

    try:
        tentativas = cache.incr(chave)
    except ValueError:
        # A chave pode ter expirado entre a consulta e o incremento.
        cache.add(chave, 1, timeout=janela_segundos)
        tentativas = 1

    return tentativas > limite

def _obter_ip_cliente(request):
    """
    Obtém o endereço IP da conexão.
    Utiliza REMOTE_ADDR para não confiar em cabeçalhos enviados pelo cliente.
    """
    return request.META.get('REMOTE_ADDR') or 'ip-indisponivel'

def _administrador_api(view):
    """Restringe estas rotas a administradores e devolve erros em JSON."""
    @wraps(view)
    def wrapper(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return JsonResponse({'erro': 'É necessário entrar no sistema.'}, status=401)
        if not request.user.is_superuser:
            return JsonResponse({'erro': 'Apenas administradores podem gerenciar usuários.'}, status=403)
        return view(request, *args, **kwargs)
    return wrapper


def _ler_json(request):
    try:
        dados = json.loads(request.body or '{}')
    except (json.JSONDecodeError, UnicodeDecodeError):
        return None
    return dados if isinstance(dados, dict) else None


def _registrar_auditoria_api_seguro(request, *args, **kwargs):
    """Não falha o cadastro/edição de usuário se a tabela de auditoria estiver indisponível."""
    try:
        registrar_auditoria(request, *args, **kwargs)
    except DatabaseError:
        logger.exception('Falha ao registrar auditoria da operação de usuário.')


def _serializar_usuario(usuario):
    """Converte o perfil em dados seguros para a interface administrativa."""
    return {
        'id': usuario.pk,
        'nome': usuario.nome,
        'login': usuario.login,
        'email': usuario.email,
        'perfil': 'administrador' if usuario.is_superuser else 'funcionario',
        'ativo': usuario.is_active and usuario.ativo,
    }


def _criar_codigo_recuperacao():
    """Retorna um código legível e sua validade de 15 minutos."""
    alfabeto = 'ABCDEFGHJKLMNPQRSTUVWXYZ23456789'
    blocos = [
        ''.join(secrets.choice(alfabeto) for _ in range(4))
        for _ in range(3)
    ]
    return '-'.join(blocos), timezone.now() + timedelta(minutes=15)


def _validar_usuario(dados, usuario=None):
    erros = {}
    login = str(dados.get('login', '')).strip()
    nome = str(dados.get('nome', '')).strip()
    email = str(dados.get('email', '')).strip().lower()
    perfil = dados.get('perfil', 'funcionario')
    status = dados.get('ativo', 'sim')
    senha = str(dados.get('novaSenha', ''))
    confirmacao = str(dados.get('confirmarSenha', ''))

    # O login identifica a conta e precisa ser único, curto e sem espaços.
    if not login:
        erros['login'] = 'Informe o login.'
    elif len(login) > 100 or not re.fullmatch(r'[A-Za-z0-9._-]+', login):
        erros['login'] = 'Use até 100 caracteres: letras sem acento, números, ponto, hífen ou sublinhado.'
    else:
        login_repetido = Usuario.objects.filter(login__iexact=login)
        if usuario:
            login_repetido = login_repetido.exclude(pk=usuario.pk)
        if login_repetido.exists():
            erros['login'] = 'Este login já está cadastrado.'
    if not nome:
        erros['nome'] = 'Informe o nome.'
    if not email:
        erros['email'] = 'Informe o e-mail.'
    else:
        try:
            validate_email(email)
        except ValidationError:
            erros['email'] = 'Informe um e-mail válido.'
        else:
            repetido = Usuario.objects.filter(email__iexact=email)
            if usuario:
                repetido = repetido.exclude(pk=usuario.pk)
            if repetido.exists():
                erros['email'] = 'Este e-mail já está cadastrado.'
    if perfil not in {'administrador', 'funcionario'}:
        erros['perfil'] = 'Perfil inválido.'
    if status not in {'sim', 'nao'}:
        erros['ativo'] = 'Status inválido.'
    if not usuario and not senha:
        erros['novaSenha'] = 'Informe uma senha para o novo usuário.'
    if senha or confirmacao:
        if senha != confirmacao:
            erros['confirmarSenha'] = 'As senhas informadas não são iguais.'
        elif senha:
            try:
                validate_password(senha, usuario)
            except ValidationError as exc:
                erros['novaSenha'] = exc.messages

    return {
        'erros': erros,
        'login': login,
        'nome': nome,
        'email': email,
        'perfil': perfil,
        'ativo': status == 'sim',
        'senha': senha,
    }


@require_http_methods(['GET', 'POST'])
@_administrador_api
def api_usuarios(request):
    if request.method == 'GET':
        usuarios = Usuario.objects.order_by('nome', 'login')
        return JsonResponse({'usuarios': [_serializar_usuario(usuario) for usuario in usuarios]})

    dados = _ler_json(request)
    if dados is None:
        return JsonResponse({'erro': 'O corpo da solicitação precisa ser um JSON válido.'}, status=400)
    validacao = _validar_usuario(dados)
    if validacao['erros']:
        return JsonResponse({'erros': validacao['erros']}, status=400)

    usuario = Usuario.objects.create_user(
        login=validacao['login'],
        email=validacao['email'],
        password=validacao['senha'],
        nome=validacao['nome'],
        is_superuser=validacao['perfil'] == 'administrador',
        is_staff=validacao['perfil'] == 'administrador',
        is_active=validacao['ativo'],
        ativo=validacao['ativo'],
    )
    _registrar_auditoria_api_seguro(
        request, 'usuario_criado', f'Cadastrou o usuário {usuario.login}.',
        entidade='usuario', entidade_id=usuario.pk,
        detalhes={'login': usuario.login, 'perfil': validacao['perfil'], 'ativo': validacao['ativo']},
    )
    return JsonResponse({
        'usuario': _serializar_usuario(usuario),
        'mensagem': 'Usuário cadastrado com sucesso.',
    }, status=201)


@require_http_methods(['PATCH', 'DELETE'])
@_administrador_api
def api_usuario_detalhe(request, pk):
    try:
        usuario = Usuario.objects.get(pk=pk)
    except Usuario.DoesNotExist:
        return JsonResponse({'erro': 'Usuário não encontrado.'}, status=404)

    # Impede que a sessão administrativa atual seja removida pela própria conta.
    if request.method == 'DELETE':
        if usuario.pk == request.user.pk:
            return JsonResponse({'erro': 'Você não pode excluir o usuário conectado.'}, status=400)

        login_excluido = usuario.login
        _registrar_auditoria_api_seguro(
            request, 'usuario_excluido', f'Excluiu o usuário {usuario.login}.',
            entidade='usuario', entidade_id=usuario.pk,
            detalhes={'login': usuario.login},
        )
        usuario.delete()
        return JsonResponse({'excluido': True, 'login': login_excluido})

    dados = _ler_json(request)
    if dados is None:
        return JsonResponse({'erro': 'O corpo da solicitação precisa ser um JSON válido.'}, status=400)
    validacao = _validar_usuario(dados, usuario)
    if validacao['erros']:
        return JsonResponse({'erros': validacao['erros']}, status=400)

    if usuario.pk == request.user.pk and not validacao['ativo']:
        return JsonResponse({'erro': 'Você não pode desativar sua própria conta.'}, status=400)
    if usuario.pk == request.user.pk and validacao['perfil'] != 'administrador':
        return JsonResponse({'erro': 'Você não pode remover seu próprio acesso de administrador.'}, status=400)

    login_anterior = usuario.login
    usuario.login = validacao['login']
    usuario.nome = validacao['nome']
    usuario.email = validacao['email']
    usuario.ativo = validacao['ativo']
    usuario.is_active = validacao['ativo']
    usuario.is_superuser = validacao['perfil'] == 'administrador'
    usuario.is_staff = usuario.is_superuser
    if validacao['senha']:
        # Revalida antes de persistir para tornar explícita a proteção nesta operação.
        validate_password(validacao['senha'], usuario)
        usuario.set_password(validacao['senha'])
    usuario.save()
    _registrar_auditoria_api_seguro(
        request, 'usuario_atualizado', f'Atualizou o usuário {usuario.login}.',
        entidade='usuario', entidade_id=usuario.pk,
        detalhes={'login_anterior': login_anterior, 'login': usuario.login,
                  'perfil': validacao['perfil'], 'ativo': validacao['ativo'],
                  'senha_alterada': bool(validacao['senha'])},
    )
    return JsonResponse({'usuario': _serializar_usuario(usuario)})


@require_http_methods(['GET'])
@_administrador_api
def api_auditoria(request):
    try:
        offset = max(0, int(request.GET.get('offset', 0)))
        limite = min(100, max(1, int(request.GET.get('limite', 100))))
    except (TypeError, ValueError):
        return JsonResponse({'erro': 'A paginação informada é inválida.'}, status=400)
    todos = RegistroAuditoria.objects.all()
    mes = request.GET.get('mes', '').strip()
    login = request.GET.get('usuario', '').strip()
    if mes:
        try:
            inicio = datetime.strptime(mes, '%Y-%m')
        except ValueError:
            return JsonResponse({'erro': 'O mês informado é inválido.'}, status=400)
        if inicio.strftime('%Y-%m') != mes:
            return JsonResponse({'erro': 'O mês informado é inválido.'}, status=400)
        if inicio.month == 12:
            proximo_mes = inicio.replace(year=inicio.year + 1, month=1)
        else:
            proximo_mes = inicio.replace(month=inicio.month + 1)
        todos = todos.filter(
            criado_em__gte=timezone.make_aware(inicio),
            criado_em__lt=timezone.make_aware(proximo_mes),
        )
    if login:
        todos = todos.filter(login_usuario=login)

    usuarios = RegistroAuditoria.objects.order_by().values_list(
        'login_usuario', 'nome_usuario'
    ).distinct().order_by('nome_usuario', 'login_usuario')
    todos = todos.order_by('-criado_em', '-pk')
    total = todos.count()
    registros = todos.select_related('usuario')[offset:offset + limite]
    return JsonResponse({'registros': [{
        'id': registro.pk,
        'data_hora': registro.criado_em.isoformat(),
        'usuario': registro.nome_usuario,
        'login': registro.login_usuario,
        'acao': registro.acao,
        'descricao': registro.descricao,
        'entidade': registro.entidade,
        'entidade_id': registro.entidade_id,
        'detalhes': registro.detalhes,
    } for registro in registros], 'usuarios': [
        {'login': login_usuario, 'nome': nome_usuario}
        for login_usuario, nome_usuario in usuarios
    ], 'total': total,
        'proximo_offset': offset + len(registros),
        'tem_mais': offset + len(registros) < total,
    })


@require_http_methods(['GET', 'PUT'])
@_administrador_api
def api_permissoes_funcionarios(request):
    configuracao, _ = ConfiguracaoPermissoesFuncionarios.objects.get_or_create(pk=1)
    if request.method == 'GET':
        return JsonResponse({
            'permissoes': configuracao.permissoes,
            'opcoes': PAGINAS_PERMITIDAS,
        })

    dados = _ler_json(request)
    permissoes = dados.get('permissoes') if dados else None
    if not isinstance(permissoes, list) or any(
        not isinstance(item, str) for item in permissoes
    ):
        return JsonResponse({'erro': 'Envie uma lista de permissões válida.'}, status=400)
    desconhecidas = sorted(set(permissoes) - PERMISSOES_DISPONIVEIS)
    if desconhecidas:
        return JsonResponse({
            'erro': 'Há permissões desconhecidas.',
            'itens': desconhecidas,
        }, status=400)

    configuracao.permissoes = sorted(set(permissoes))
    configuracao.save(update_fields=['permissoes', 'atualizado_em'])
    return JsonResponse({'permissoes': configuracao.permissoes})


@login_required
def api_acesso_atual(request):
    """Fornece ao JavaScript o perfil e as permissões da sessão autenticada."""
    administrador = request.user.is_superuser
    permissoes = (
        sorted(PERMISSOES_DISPONIVEIS)
        if administrador
        else sorted(permissoes_ativas_do_funcionario())
    )
    acoes = {
        modulo: sorted(acoes_disponiveis)
        for modulo, acoes_disponiveis in PERMISSOES_FUNCIONARIO.items()
        if administrador or modulo in permissoes
    }
    return JsonResponse({
        'perfil': 'administrador' if administrador else 'funcionario',
        'permissoes': permissoes,
        'acoes': acoes,
    })


def _codigo_recuperacao_valido(usuario, codigo):
    """Confere se o código existe, corresponde ao hash e ainda está válido."""
    return bool(
        usuario
        and usuario.codigo_recuperacao_hash
        and usuario.codigo_recuperacao_expira_em
        and usuario.codigo_recuperacao_expira_em > timezone.now()
        and check_password(codigo, usuario.codigo_recuperacao_hash)
    )


@require_http_methods(['POST'])
def api_solicitar_codigo_recuperacao(request):
    """Gera e envia um código de recuperação para o e-mail cadastrado."""
    dados = _ler_json(request)

    if dados is None:
        return JsonResponse({'erro': 'Solicitação inválida.'}, status=400)

    email = str(dados.get('email', '')).strip().lower()

    if not email:
        return JsonResponse({'erro': 'Informe seu e-mail.'}, status=400)

    try:
        validate_email(email)
    except ValidationError:
        return JsonResponse({'erro': 'Informe um e-mail válido.'}, status=400)

    ip = _obter_ip_cliente(request)

    if _rate_limit_excedido('solicitar_ip', ip, limite=10):
        resposta = JsonResponse({
            'mensagem': (
                'Se houver uma conta ativa com esse e-mail, '
                'você receberá um código de recuperação.'
            )
        })
        resposta['Cache-Control'] = 'no-store'
        return resposta

    if _rate_limit_excedido('solicitar', email, limite=3):
        resposta = JsonResponse({
            'mensagem': (
                'Se houver uma conta ativa com esse e-mail, '
                'você receberá um código de recuperação.'
            )
        })
        resposta['Cache-Control'] = 'no-store'
        return resposta
    
    usuario = Usuario.objects.filter(
        email__iexact=email,
        is_active=True,
        ativo=True,
    ).first()

    if usuario:
        codigo, expiracao = _criar_codigo_recuperacao()

        usuario.codigo_recuperacao_hash = make_password(codigo)
        usuario.codigo_recuperacao_expira_em = expiracao
        usuario.save(update_fields=[
            'codigo_recuperacao_hash',
            'codigo_recuperacao_expira_em',
        ])

        try:
            send_mail(
                subject='Código de recuperação - Estrela Modas',
                message=(
                    f'Olá, {usuario.nome}!\n\n'
                    'Recebemos uma solicitação para redefinir sua senha.\n\n'
                    f'Seu código de recuperação é: {codigo}\n\n'
                    'Este código é válido por 15 minutos e pode ser utilizado apenas uma vez.\n\n'
                    'Se você não solicitou a recuperação, ignore este e-mail.'
                ),
                from_email=None,
                recipient_list=[usuario.email],
                fail_silently=False,
            )
        except Exception:
            # Não mantém um código que não foi enviado.
            usuario.codigo_recuperacao_hash = ''
            usuario.codigo_recuperacao_expira_em = None
            usuario.save(update_fields=[
                'codigo_recuperacao_hash',
                'codigo_recuperacao_expira_em',
            ])

            logger.exception('Falha ao enviar e-mail de recuperação de senha.')

    resposta = JsonResponse({
        'mensagem': (
            'Se houver uma conta ativa com esse e-mail, '
            'você receberá um código de recuperação.'
        )
    })
    resposta['Cache-Control'] = 'no-store'
    return resposta


@require_http_methods(['POST'])
def api_validar_codigo_recuperacao(request):
    """Valida o código informado sem consumi-lo."""
    dados = _ler_json(request)

    if dados is None:
        return JsonResponse({'erro': 'Solicitação inválida.'}, status=400)

    email = str(dados.get('email', '')).strip().lower()
    codigo = str(dados.get('codigo', '')).strip().upper()

    if not email or not codigo:
        return JsonResponse({'erro': 'Informe o e-mail e o código.'}, status=400)

    ip = _obter_ip_cliente(request)

    if _rate_limit_excedido('validar_ip', ip, limite=20):
        return JsonResponse({
            'erro': 'Muitas tentativas. Aguarde 15 minutos antes de tentar novamente.'
        }, status=429)

    if _rate_limit_excedido('validar', email, limite=5):
        return JsonResponse({
            'erro': 'Muitas tentativas. Aguarde 15 minutos antes de tentar novamente.'
        }, status=429)

    usuario = Usuario.objects.filter(
        email__iexact=email,
        is_active=True,
        ativo=True,
    ).first()

    if not _codigo_recuperacao_valido(usuario, codigo):
        return JsonResponse({
            'erro': 'Código inválido ou expirado.'
        }, status=400)

    resposta = JsonResponse({'valido': True})
    resposta['Cache-Control'] = 'no-store'
    return resposta


@require_http_methods(['POST'])
def api_recuperar_senha_com_codigo(request):
    """Redefine a senha com e-mail e código temporário válido de qualquer perfil ativo."""
    dados = _ler_json(request)
    if dados is None:
        return JsonResponse({'erro': 'Solicitação inválida.'}, status=400)

    email = str(dados.get('email', '')).strip().lower()
    codigo = str(dados.get('codigo', '')).strip().upper()
    senha = str(dados.get('senha', ''))
    confirmacao = str(dados.get('confirmacao', ''))

    if not email or not codigo or not senha or not confirmacao:
        return JsonResponse({'erro': 'Preencha e-mail, código e os dois campos de senha.'}, status=400)
    if senha != confirmacao:
        return JsonResponse({'erro': 'As senhas informadas não são iguais.'}, status=400)

    ip = _obter_ip_cliente(request)

    if _rate_limit_excedido('redefinir_ip', ip, limite=20):
        return JsonResponse({
            'erro': 'Muitas tentativas. Aguarde 15 minutos antes de tentar novamente.'
        }, status=429)

    if _rate_limit_excedido('redefinir', email, limite=5):
        return JsonResponse({
            'erro': 'Muitas tentativas. Aguarde 15 minutos antes de tentar novamente.'
        }, status=429)

    with transaction.atomic():
        # O bloqueio impede que duas solicitações simultâneas usem o mesmo código.
        usuario = (
            Usuario.objects.select_for_update()
            .filter(email__iexact=email, is_active=True, ativo=True)
            .first()
        )
        codigo_valido = _codigo_recuperacao_valido(usuario, codigo)

        if not codigo_valido:
            return JsonResponse({
                'erro': 'E-mail ou código inválido ou expirado.'
            }, status=400)
        try:
            validate_password(senha, usuario)
        except ValidationError as erro:
            return JsonResponse({'erro': ' '.join(erro.messages)}, status=400)

        # O código é de uso único: a redefinição apaga o hash e a data de expiração.
        usuario.set_password(senha)
        usuario.codigo_recuperacao_hash = ''
        usuario.codigo_recuperacao_expira_em = None
        usuario.save(update_fields=[
            'password', 'codigo_recuperacao_hash', 'codigo_recuperacao_expira_em',
        ])
    return JsonResponse({'mensagem': 'Senha redefinida. Entre com a nova senha.'})
