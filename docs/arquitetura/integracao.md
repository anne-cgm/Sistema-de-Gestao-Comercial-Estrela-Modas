# Integrações do sistema

> Estado conferido no repositório em 09/12/2026. A implantação pública no Render foi confirmada pela equipe. O endereço público não foi informado nos documentos consultados.

## Integrações em uso

| Integração | Finalidade | Situação |
| --- | --- | --- |
| Render | Hospedar a aplicação Django e servir a interface | Aplicação publicada, conforme informado pela equipe; domínio e configuração operacional devem ser mantidos no inventário da equipe |
| PostgreSQL no Neon | Persistir dados relacionais de produção | Configuração por `DATABASE_URL`; Django exige variável no ambiente Render e usa SSL para PostgreSQL |
| Djo / OpenAPI | Exibir documentação Swagger | Integrado ao Django; especificação manual em `docs/api/openapi.yaml` |
| CDN `unpkg.com` | Disponibilizar `html5-qrcode` para o leitor na tela de trocas | Carregada pelo navegador |
| E-mail | Apoiar recuperação de senha | O código contém fluxo e configuração por variáveis SMTP; entrega real depende de credenciais e configuração ativa no ambiente. Não presumir envio validado sem teste operacional. |

As páginas são renderizadas por Django Templates. Algumas ações do navegador usam requisições JSON para o próprio Django. A API não usa Django REST Framework; detalhes das rotas, payloads e autenticação estão na [especificação OpenAPI](../api/openapi.yaml) e no [contrato da API](../api/contrato-api.md).

## Banco de dados

O backend usa Django ORM e lê `DATABASE_URL`. Em execução no Render, a variável é obrigatória; se a conexão aponta para PostgreSQL, o código exige SSL. Para execução local, SQLite é usado quando não há `DATABASE_URL`. Nunca registrar valores da URL nem credenciais nesta documentação.

As migrations estão organizadas por aplicação Django em `backend/apps/*/migrations/`. Os comandos administrativos são executados pelo `manage.py` da raiz do projeto, conforme o [README](../../README.md). A equipe deve confirmar que os comandos de migração e administração no Render usam o mesmo banco/schema da aplicação publicada.

## Arquivos de produto

O model `Produto` contém `ImageField`s para foto e QR Code. O storage versionado está configurado como `FileSystemStorage` local em `MEDIA_ROOT`. Como o filesystem padrão do Render é efêmero, confirmar se o serviço usa disk persistente ou outra solução. Não há backend R2 configurado nos settings atuais; Cloudflare R2 permanece decisão futura até que dependência, credenciais protegidas, storage backend e fluxo de migração sejam efetivamente implementados.

O QR Code é gerado localmente com a biblioteca `qrcode`, usando o SKU do produto. A leitura na tela é feita pelo navegador com `html5-qrcode`; não há uso do QR Server.

## Segurança e configurações externas

- Segredos (`SECRET_KEY`, `DATABASE_URL` e credenciais de e-mail) devem ficar nas variáveis protegidas do Render, sem serem copiados para o repositório.
- Autenticação de páginas e API usa sessão Django; operações protegidas por CSRF precisam do token.
- O Render encerra TLS na entrada; Django considera o proxy HTTPS usando `X-Forwarded-Proto` quando a variável `RENDER` está presente.
- Backup, retenção e restauração do PostgreSQL precisam ser documentados após confirmação das configurações efetivas do plano Neon/Render.

## Fluxo simplificado

```mermaid
flowchart LR
    U[Navegador] -->|HTTPS| R[Render Web Service]
    R --> D[Django: templates, views, API e Swagger]
    D -->|PostgreSQL com TLS| N[(Neon)]
    U -->|Biblioteca de leitura QR| CDN[unpkg.com]
    D -->|Storage atual: MEDIA_ROOT| M[Filesystem do serviço]
```
