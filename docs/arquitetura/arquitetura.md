# Arquitetura do sistema

> **Estado:** aplicação publicada em um serviço web do Render. O backend e as páginas do frontend são servidos pela mesma aplicação Django. O banco PostgreSQL é configurado por `DATABASE_URL` e hospedado no Neon. A configuração atual do repositório ainda usa armazenamento local para arquivos de mídia; a adoção do Cloudflare R2 deve ser tratada como planejada até sua configuração ser confirmada.

## 1. Visão geral

O Estrela Modas é uma aplicação web monolítica modular. O Django entrega páginas HTML renderizadas no servidor, arquivos estáticos e endpoints JSON. O navegador não executa um frontend separado. As aplicações Django em `backend/apps/` dividem responsabilidades por domínio.

## 2. Componentes

### Navegador

Apresenta os templates HTML, CSS e JavaScript servidos pelo Django. Envia formulários e chamadas assíncronas para o mesmo serviço. A autenticação usa sessão Django e as requisições protegidas contra CSRF incluem o token correspondente.

### Serviço web Django no Render

Executa as páginas, regras de negócio, autenticação, autorização, APIs JSON e documentação Swagger/OpenAPI. O Dockerfile está preparado para iniciar Gunicorn na porta `$PORT`, e WhiteNoise está configurado para servir os arquivos estáticos coletados. Confirmar no painel do Render se o serviço publicado usa esse Dockerfile/comando de start.

### PostgreSQL no Neon

Armazena os dados relacionais da aplicação. Django acessa o banco pelo ORM usando `DATABASE_URL` e conexão TLS. O navegador não acessa diretamente o banco.

### Mídia

O model de Produto possui campos de imagem e QR Code. O storage configurado no código é `FileSystemStorage`, com diretório `MEDIA_ROOT`. Render usa sistema de arquivos efêmero por padrão; portanto, a persistência de mídia entre deploys precisa de storage persistente configurado. R2 está registrado como decisão/possível destino, mas não está configurado no storage atual do repositório.

## 3. Publicação e ambientes

- **Produção:** Render Web Service, HTTPS gerenciado pela plataforma, Gunicorn e WhiteNoise; PostgreSQL no Neon.
- **Desenvolvimento local:** Django com SQLite por padrão quando `DATABASE_URL` não está definida; Docker Compose publica a porta 8000 e usa `runserver`.
- **Configuração de produção:** variáveis de ambiente como `DEBUG`, `SECRET_KEY`, `ALLOWED_HOSTS`, `CSRF_TRUSTED_ORIGINS` e `DATABASE_URL`. Não registrar valores secretos na documentação.
- **CI/CD:** consultar `.github/workflows/` para a configuração efetivamente vigente. A existência de workflows de contêiner não significa que o serviço público do Render seja implantado por eles.

## 4. APIs e documentação

A API própria usa views tradicionais do Django e `JsonResponse`; não utiliza Django REST Framework. A especificação mantida está em [OpenAPI](../api/openapi.yaml), e o contrato, autenticação e comando de atualização estão em [documentação da API](../api/contrato-api.md). O Djo disponibiliza a interface Swagger.

## 5. Diagramas

- [Diagrama de arquitetura editável](arquitetura.drawio) e sua exportação PNG devem ser revisados para refletir Render, Neon, Django e o estado real de armazenamento de mídia.
- O diagrama UML de sequência de um fluxo de negócio continua pendente de inclusão.

## 6. Documentos relacionados

- [Arquitetura física](arquitetura-fisica.md)
- [Integrações](integracao.md)
- [Padrões de projeto](padroes-de-projeto.md)
