import logging

from django.db import models, transaction
from django.utils import timezone
from django.contrib.auth.models import AbstractUser, BaseUserManager
from django.contrib.auth.password_validation import validate_password


class UsuarioManager(BaseUserManager):
    def create_user(self, login, email=None, password=None, **extra_fields):
        if not login:
            raise ValueError('O usuário deve ter um login.')
        
        email = self.normalize_email(email) if email else email
        user = self.model(login=login, email=email, **extra_fields)
        if password is None:
            user.set_unusable_password()
        else:
            validate_password(password, user)
            user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, login, email=None, password=None, **extra_fields):
        extra_fields.setdefault('is_staff', True)
        extra_fields.setdefault('is_superuser', True)

        if extra_fields.get('is_staff') is not True:
            raise ValueError('Superusuario deve ter is_staff=True.')
        if extra_fields.get('is_superuser') is not True:
            raise ValueError('Superusuario deve ter is_superuser=True.')

        return self.create_user(login, email, password, **extra_fields)


class Usuario(AbstractUser):
    username = None  # Remove o campo 'username' padrão do AbstractUser

    nome = models.CharField(max_length=255)
    login = models.CharField(max_length=100, unique=True)
    ativo = models.BooleanField(default=True)
    # Guarda apenas o hash do código; o texto original é exibido uma única vez ao administrador.
    codigo_recuperacao_hash = models.CharField(max_length=128, blank=True)
    codigo_recuperacao_expira_em = models.DateTimeField(blank=True, null=True)

    USERNAME_FIELD = 'login'
    REQUIRED_FIELDS = ['nome', 'email']

    objects = UsuarioManager()

    class Meta:
        db_table = 'usuario'

    def __str__(self):
        return f"{self.nome} ({self.login})"


class ConfiguracaoPermissoesFuncionarios(models.Model):
    """Permissões compartilhadas por todas as contas de funcionário."""

    permissoes = models.JSONField(default=list)
    atualizado_em = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'configuração de permissões dos funcionários'
        verbose_name_plural = 'configurações de permissões dos funcionários'


class RegistroAuditoria(models.Model):
    """Trilha persistente das operações relevantes realizadas no sistema."""

    usuario = models.ForeignKey(
        'usuarios.Usuario', null=True, blank=True, on_delete=models.SET_NULL,
        related_name='registros_auditoria',
    )
    nome_usuario = models.CharField(max_length=255)
    login_usuario = models.CharField(max_length=100)
    acao = models.CharField(max_length=80)
    descricao = models.CharField(max_length=500)
    entidade = models.CharField(max_length=80, blank=True)
    entidade_id = models.CharField(max_length=80, blank=True)
    detalhes = models.JSONField(default=dict, blank=True)
    endereco_ip = models.GenericIPAddressField(null=True, blank=True)
    criado_em = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ['-criado_em', '-pk']

    def __str__(self):
        return f'{self.criado_em} — {self.login_usuario}: {self.descricao}'


def limite_retencao_auditoria():
    """Data anterior a partir da qual os registros de auditoria expiraram."""
    agora = timezone.now()
    try:
        return agora.replace(year=agora.year - 1)
    except ValueError:
        # Um registro de 29 de fevereiro expira em 28 de fevereiro do ano seguinte.
        return agora.replace(year=agora.year - 1, day=28)


def limpar_registros_auditoria_expirados():
    """Remove registros com mais de 12 meses sem interromper a operação atual."""
    try:
        # O savepoint protege operações maiores que já estejam em uma transação.
        with transaction.atomic():
            RegistroAuditoria.objects.filter(
                criado_em__lt=limite_retencao_auditoria(),
            ).delete()
    except Exception:
        logging.getLogger(__name__).exception(
            'Falha ao remover registros de auditoria expirados.'
        )


def registrar_auditoria(request, acao, descricao, *, entidade='', entidade_id='', detalhes=None):
    usuario = request.user if getattr(request, 'user', None) and request.user.is_authenticated else None
    registro = RegistroAuditoria.objects.create(
        usuario=usuario,
        nome_usuario=usuario.nome if usuario else 'Sistema',
        login_usuario=usuario.login if usuario else 'sistema',
        acao=acao,
        descricao=descricao,
        entidade=str(entidade),
        entidade_id=str(entidade_id) if entidade_id is not None else '',
        detalhes=detalhes or {},
        endereco_ip=request.META.get('REMOTE_ADDR') or None,
    )
    limpar_registros_auditoria_expirados()
    return registro
