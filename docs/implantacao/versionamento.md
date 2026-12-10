# Versionamento e publicação

## 1. Aplicação publicada

A aplicação está hospedada em um Render Web Service, conforme informado pela equipe. O endereço público e a branch conectada devem ser registrados no painel operacional da equipe; não foram encontrados no README/documentos consultados. Render pode publicar a partir do repositório conectado, portanto o fluxo ativo não deve ser descrito como dependente de execução manual de uma imagem Docker no runner local.

## 2. Versões do produto

O README identifica a versão do projeto como `0.3.0`. A equipe deve manter esse número alinhado ao histórico de releases e tags. Recomenda-se SemVer (`MAJOR.MINOR.PATCH`): MAJOR para incompatibilidade, MINOR para funcionalidade compatível e PATCH para correções compatíveis.

## 3. Imagens Docker

O repositório também contém Dockerfile e workflow de publicação de imagem. Tags de imagem GHCR podem ser usadas para releases ou rollback quando esse fluxo for mantido pela equipe, mas não são evidência de que o serviço público do Render esteja executando a imagem. Registrar separadamente o commit/release implantado no Render e a tag de imagem, se aplicável.

## 4. Rollback e recuperação

Rollback no Render e restauração do banco são procedimentos diferentes. Documentar e validar a operação de rollback do serviço no Render. Para dados, confirmar backup e restauração do Neon; uma versão antiga da aplicação não substitui uma cópia de segurança do banco.

## 5. Histórico

As capturas de evidência em `docs/evidencias/` podem representar o fluxo Docker/GHCR anterior. Conferir a data e o contexto antes de usá-las como evidência da implantação atual no Render.
