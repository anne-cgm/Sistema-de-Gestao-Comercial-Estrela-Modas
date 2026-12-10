# Arquitetura física do sistema

> **Estado:** o sistema está publicado no Render, conforme informado pela equipe. O endereço público específico não está registrado neste documento. A configuração versionada comprova Render-aware settings, Gunicorn, HTTPS proxy handling e WhiteNoise; o estado do storage de mídia e do backup deve ser conferido no painel antes de ser descrito como concluído.

## 1. Componentes e localização

| Componente | Local / tecnologia | Estado documentado |
| --- | --- | --- |
| Navegador do usuário | Computador, tablet ou celular; acessa por HTTPS | Em uso |
| Aplicação web | Render Web Service executando Django | Publicada, endereço não registrado aqui; confirmar no painel o comando de start |
| Interface | Templates Django, CSS e JavaScript servidos pela aplicação | Integrada ao serviço web |
| Arquivos estáticos | `collectstatic` e WhiteNoise | Configurados no projeto |
| Banco relacional | PostgreSQL no Neon, acesso por `DATABASE_URL` com SSL | Configurado para o projeto; verificar ambiente efetivo |
| Imagens de produtos e QR Codes | `ImageField` usando `FileSystemStorage` e `MEDIA_ROOT` no código atual | Persistência na hospedagem precisa ser confirmada; R2 não aparece na configuração atual |
| Leitor de QR Code | Biblioteca `html5-qrcode` carregada no navegador a partir de CDN | Usada na interface de trocas |
| Swagger/OpenAPI | Djo com documento do repositório | Disponível no serviço Django |

## 2. Caminhos de comunicação

1. O navegador acessa a aplicação publicada por HTTPS.
2. O Render termina TLS na entrada e encaminha a requisição ao processo Gunicorn/Django.
3. Django renderiza a página ou responde à rota JSON, verificando sessão, permissões e CSRF conforme o endpoint.
4. Django consulta ou altera o PostgreSQL no Neon por conexão TLS.
5. Para ler QR Code, a interface do navegador carrega a biblioteca da CDN `unpkg.com`; a consulta do código segue para a rota Django documentada.

O navegador não recebe credenciais do banco. O host público e o fluxo de deploy devem ser registrados pela equipe quando definidos/confirmados. Não incluir tokens ou URLs de conexão com credenciais neste documento.

## 3. Execução local

O `docker-compose.yml` publica a porta 8000 e executa `python manage.py runserver`; esse fluxo é apenas para desenvolvimento. O `Dockerfile` está configurado para coletar arquivos estáticos e iniciar Gunicorn na porta `$PORT` (com fallback para 8000); confirmar que o Render publicado utiliza esse Dockerfile/comando. Fora do Render, o Django usa SQLite se `DATABASE_URL` não estiver configurada; no Render, o código exige `DATABASE_URL`.

## 4. Arquivos enviados por usuários

Os models guardam imagens e QR Codes em campos `ImageField`. O `STORAGES` atual usa `django.core.files.storage.FileSystemStorage` e o `MEDIA_ROOT` local. Como o disco padrão do Render é efêmero, confirmar no painel se há disk persistente ou storage externo ligado ao serviço. O Cloudflare R2 ainda não está apontado pelo backend no repositório analisado; não documentar URLs pré-assinadas nem bucket privado como comportamento ativo até concluir e verificar essa integração.

## 5. Segurança e operação

- `DEBUG` assume `False` quando a variável `RENDER` está presente.
- A configuração inclui o hostname fornecido pelo Render em `ALLOWED_HOSTS` e `CSRF_TRUSTED_ORIGINS`, e reconhece `X-Forwarded-Proto`.
- Cookies de sessão e CSRF são seguros por padrão no Render.
- O Render gerencia HTTPS da entrada; política de HSTS e redirecionamento adicional dependem das variáveis/configurações efetivamente ativas.
- O plano de backup e restauração do PostgreSQL ainda precisa ser confirmado; registrar frequência, retenção, responsável e teste de restauração após validação operacional.

## 6. Diagramas

O diagrama editável de arquitetura deve mostrar navegador → HTTPS/Render → Django/Gunicorn → Neon e distinguir storage de mídia local/persistente de uma futura integração R2. O diagrama UML de sequência do fluxo de negócio permanece pendente.
