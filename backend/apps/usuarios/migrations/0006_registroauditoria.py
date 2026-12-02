from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    dependencies = [
        ('usuarios', '0005_usuario_codigo_recuperacao_expira_em_and_more'),
    ]

    operations = [
        migrations.CreateModel(
            name='RegistroAuditoria',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('nome_usuario', models.CharField(max_length=255)),
                ('login_usuario', models.CharField(max_length=100)),
                ('acao', models.CharField(max_length=80)),
                ('descricao', models.CharField(max_length=500)),
                ('entidade', models.CharField(blank=True, max_length=80)),
                ('entidade_id', models.CharField(blank=True, max_length=80)),
                ('detalhes', models.JSONField(blank=True, default=dict)),
                ('endereco_ip', models.GenericIPAddressField(blank=True, null=True)),
                ('criado_em', models.DateTimeField(auto_now_add=True, db_index=True)),
                ('usuario', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='registros_auditoria', to=settings.AUTH_USER_MODEL)),
            ],
            options={'ordering': ['-criado_em', '-pk']},
        ),
    ]
