# Arquitetura do Sistema

> **Estado:** descrição da arquitetura lógica e da implantação alvo. A implantação no Render ainda está planejada, não concluída. O diagrama será produzido após a revisão deste texto.

## 1. Visão geral

O Estrela Modas é uma aplicação web Django organizada em camadas. A interface atual é composta por páginas HTML renderizadas pelo Django, arquivos CSS e scripts JavaScript servidos pela própria aplicação. As regras de negócio, autenticação e endpoints JSON ficam no backend Django. O PostgreSQL de produção permanece no Neon; o SQLite é usado em desenvolvimento e nos testes.

Frontend e backend não são aplicações independentes neste repositório. A proposta é hospedá-los juntos em um único Render Web Service: o serviço Django entrega as páginas e os arquivos da interface e também recebe as chamadas da API REST própria. Um serviço Render Static Site separado só seria necessário se a interface fosse transformada em um frontend independente.

## 2. Camadas do sistema

### 2.1 Apresentação

- **Tecnologias:** Django Templates, HTML, CSS e JavaScript Vanilla.
- **Responsabilidade:** apresentar as telas, receber entradas e enviar formulários ao backend. Alguns fluxos utilizam requisições assíncronas.
- **Hospedagem alvo:** junto ao backend no Render Web Service. Os arquivos estáticos deverão ser coletados com `collectstatic` e servidos por uma solução de produção, proposta inicialmente como WhiteNoise.

### 2.2 Aplicação e regras de negócio

- **Tecnologias:** Python e Django.
- **Responsabilidade:** autenticar usuários, verificar permissões, validar solicitações, executar regras comerciais, renderizar páginas e disponibilizar endpoints JSON.
- **Hospedagem alvo:** Render Web Service, iniciado por um servidor de aplicação próprio para produção e vinculado à variável de porta `PORT`.

### 2.3 Persistência

- **Desenvolvimento e testes:** SQLite.
- **Produção:** PostgreSQL gerenciado no Neon, acessado pelo backend com `DATABASE_URL` e TLS.
- **Responsabilidade:** armazenar usuários, permissões, clientes, produtos, movimentações de estoque, vendas, débitos, créditos e demais registros comerciais.

## 3. Hospedagem alvo

O navegador acessará o endereço HTTPS do Render. O Render gerencia TLS na entrada e encaminha as requisições ao Web Service Django. A aplicação se conecta ao PostgreSQL do Neon por uma conexão criptografada independente. O navegador nunca acessa o banco diretamente.

O serviço poderá usar inicialmente o subdomínio `onrender.com` fornecido pelo Render; domínio próprio pode ser associado depois. O Render oferece certificados TLS gerenciados e redireciona HTTP para HTTPS. A existência do subdomínio e HTTPS será confirmada após criar e configurar o serviço no painel.

A descrição detalhada do estado atual, dos componentes físicos, das decisões pendentes e da implantação alvo está em [Arquitetura física do sistema](arquitetura-fisica.md).

A identificação e a justificativa dos padrões que aparecem no código estão em [Padrões de projeto](padroes-de-projeto.md).

## 4. Publicação e ambientes

- **CI atual:** GitHub Actions executa testes JavaScript e a verificação de build; ainda não executa os testes Django.
- **CD atual:** publica imagem no GHCR e tenta atualizar Docker Compose em um runner auto-hospedado Windows.
- **CD alvo:** conectar o repositório e a branch aprovada ao Render para construir e publicar o Web Service. O workflow atual deverá ser adaptado para não tratar o runner Windows como o host público.
- **Configuração de produção:** definir `DEBUG=False`, `ALLOWED_HOSTS`, `CSRF_TRUSTED_ORIGINS`, `SECRET_KEY` e `DATABASE_URL` nas variáveis protegidas do serviço Render.

## 5. Arquivos de mídia e operação

As fotos de produtos e os QR Codes serão armazenados em bucket privado do Cloudflare R2. O banco guardará o caminho/chave e os metadados do objeto, não o conteúdo binário nem uma URL assinada temporária. O Django fornecerá links pré-assinados de curta duração quando o navegador precisar acessar uma mídia. O R2 será o armazenamento persistente, pois o sistema de arquivos padrão do serviço Render é efêmero.

As decisões de hospedagem e mídia estão registradas; sua implementação exige configurar os arquivos estáticos para `DEBUG=False`, servidor de aplicação de produção, migrações do banco no deploy, backup e restauração e adaptar o workflow atual de CD. Isso descreve trabalho de implantação, não decisões ainda abertas na arquitetura alvo.

## 6. Diagramas

Os dois diagramas serão inseridos após a revisão final: (1) o diagrama físico, com Render, Neon, R2 e comunicação HTTPS; (2) o diagrama UML de sequência, com um fluxo de negócio de ponta a ponta.
