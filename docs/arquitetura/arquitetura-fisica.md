# Arquitetura física do sistema

> **Estado da documentação:** decisões da arquitetura alvo registradas. A implantação no Render e a integração com o R2 ainda serão configuradas. Os diagramas físico e de sequência serão acrescentados ao final.

## 1. Objetivo

Descrever onde cada parte do Sistema de Gestão Comercial Estrela Modas será executada, como os componentes se comunicam e quais responsabilidades ficam em cada serviço.

## 2. Situação atual identificada no repositório

- A aplicação é um monólito Django. As páginas são renderizadas no servidor; HTML, CSS e JavaScript são entregues pela própria aplicação. As rotas REST de Clientes, Débitos e Crédito são uma interface adicional, não um frontend separado.
- A tela de trocas carrega a biblioteca `html5-qrcode` do CDN `unpkg.com` no navegador para apoiar a leitura de QR Codes. Essa dependência é acessada pelo navegador e não pelo backend.
- O `Dockerfile` usa uma imagem Linux baseada em Python 3.14 slim. O Compose local define o serviço `web` na porta 8000 e usa `runserver`, configuração de desenvolvimento.
- O PostgreSQL está hospedado no Neon. O Django lê `DATABASE_URL` e exige SSL para a conexão PostgreSQL.
- O GitHub Actions executa os testes JavaScript e uma verificação de build; atualmente não executa os testes Django em Python. O workflow de CD publica uma imagem no GHCR e tenta implantá-la por Docker Compose em um runner Windows auto-hospedado.
- O projeto ainda não está conectado a um Render Web Service. A hospedagem no Render com HTTPS é a arquitetura alvo escolhida pela equipe.
- Fotos de produtos e QR Codes ainda são gravados localmente em `MEDIA_ROOT`. O diretório `media/` está excluído da imagem Docker e não há volume persistente no Compose.
- O projeto ainda não integra o Cloudflare R2. O armazenamento externo de mídia e a atualização do caminho de deploy são etapas de implementação.

## 3. Arquitetura física alvo

Frontend e backend serão hospedados juntos em um único **Render Web Service**. O frontend atual é composto por templates Django e arquivos estáticos; não é uma aplicação independente que precise de um Render Static Site. O PostgreSQL continua separado no Neon, e fotos/QR Codes ficam em um bucket privado do Cloudflare R2.

### 3.1 Navegador e entrada HTTPS

O funcionário acessa o sistema pelo navegador em computador, tablet ou celular. O Render fornece um subdomínio `onrender.com`; a solução poderá usar um domínio próprio se a equipe decidir configurá-lo. O tráfego externo usa HTTPS. O Render gerencia certificados TLS e redireciona HTTP para HTTPS, terminando TLS na entrada da plataforma. [Render Web Services](https://render.com/docs/web-services) · [TLS gerenciado](https://render.com/docs/tls)

As páginas HTML e os endpoints JSON de Clientes, Débitos e Crédito compartilham a mesma origem e a sessão Django. A tela de trocas também carrega a biblioteca de leitura de QR Codes de `unpkg.com` no navegador.

### 3.2 Serviço web no Render

Um Render Web Service executa o Django a partir do repositório. Esse mesmo serviço atende as páginas renderizadas e a API. A aplicação deve iniciar com um servidor WSGI de produção e escutar em `0.0.0.0:$PORT`, usando a porta fornecida pelo Render. O `runserver` atual é somente para desenvolvimento e será substituído na configuração de produção. [Guia Django no Render](https://render.com/docs/deploy-django) · [Porta dos Web Services](https://render.com/docs/web-services)

O serviço usa `DEBUG=False`. `ALLOWED_HOSTS` inclui o hostname Render e o domínio personalizado, se configurado; `CSRF_TRUSTED_ORIGINS` inclui a origem HTTPS correspondente. `SECRET_KEY`, `DATABASE_URL` e as credenciais R2 ficam nas variáveis protegidas do ambiente Render, nunca no Git.

Os arquivos de interface CSS, JavaScript e imagens pertencentes ao código serão coletados com `collectstatic` e servidos por WhiteNoise dentro do serviço Django. O projeto ainda precisa adicionar e configurar essa solução e definir `STATIC_ROOT`.

### 3.3 Banco PostgreSQL no Neon

O Neon armazena usuários, permissões e dados comerciais relacionais, como clientes, produtos, movimentações de estoque, vendas, débitos e créditos. O Django se conecta a ele por `DATABASE_URL` com TLS. O navegador e o R2 não se conectam diretamente ao banco.

### 3.4 Arquivos no Cloudflare R2

Fotos de produtos e QR Codes gerados ficam em um bucket privado do Cloudflare R2. O Django envia, consulta e remove objetos usando a API S3 compatível do R2. As credenciais de acesso serão limitadas ao bucket da aplicação e mantidas nas variáveis protegidas do Render. O R2 oferece uma API compatível com S3, permitindo o uso de bibliotecas e clientes S3. [API S3 do R2](https://developers.cloudflare.com/r2/get-started/s3/)

O banco guarda o caminho/chave do objeto — por exemplo, `produtos/<id-ou-uuid>.jpg` ou `qrcodes/<id-ou-uuid>.png` — e os metadados necessários. Não guarda o conteúdo binário nem uma URL assinada temporária. O Django gera um link pré-assinado de curta duração quando a interface autenticada precisa exibir ou baixar um objeto. O navegador usa esse link para buscar o arquivo diretamente no R2; as credenciais permanentes nunca são enviadas ao navegador. Links pré-assinados do R2 autorizam operações específicas por tempo limitado e devem ser tratados como credenciais temporárias. [URLs pré-assinadas do R2](https://developers.cloudflare.com/r2/api/s3/presigned-urls/)

O bucket permanece privado. Não será habilitada uma URL pública `r2.dev`; caso o produto passe a exigir mídia pública, isso deverá ser uma decisão de arquitetura separada, com domínio e regras de acesso próprios. Por padrão, os serviços Render têm sistema de arquivos efêmero, por isso o R2 é o local de persistência das mídias, não o disco do container. [Discos e sistema de arquivos do Render](https://render.com/docs/disks)

### 3.5 Build e implantação

1. O GitHub Actions executa a CI após as alterações, com os testes JavaScript e a verificação de build existentes.
2. O Render fica conectado ao repositório e à branch de implantação definida pela equipe; após a validação, constrói e publica o Web Service.
3. O serviço usa suas variáveis de ambiente protegidas para acessar o Neon e o bucket R2.
4. A equipe valida o endereço HTTPS Render e os fluxos de leitura e gravação de mídia.

O workflow atual de CD usa GHCR e um runner Windows com Docker Compose. Esse fluxo será substituído ou adaptado para o Render; ele ainda não representa a implantação alvo. O processo de deploy também deverá incluir a preparação de arquivos estáticos e a aplicação controlada das migrações do banco. O Render permite deploys a partir de um repositório conectado. [Deploys no Render](https://render.com/docs/deploys)

## 4. Caminhos de comunicação

- **Navegador → Render:** HTTPS pela internet; o Render gerencia TLS e o redirecionamento de HTTP.
- **Entrada Render → Django:** encaminhamento interno da requisição para o Web Service.
- **Django → Neon:** conexão PostgreSQL com TLS para consultas e alterações relacionais.
- **Django → R2:** chamadas HTTPS à API S3 compatível para gravar, consultar ou excluir objetos.
- **Django → navegador → R2:** o Django entrega uma URL pré-assinada de curta duração; o navegador usa essa autorização limitada para buscar a mídia privada.
- **Navegador → `unpkg.com`:** download da biblioteca JavaScript usada para ler QR Codes na tela de trocas.
- **GitHub Actions/Render:** CI valida alterações e Render constrói/publica o serviço a partir da branch conectada.

O navegador não recebe credenciais do Neon ou do R2 e não acessa diretamente o PostgreSQL.

## 5. Decisões adotadas

| Tema | Decisão de arquitetura |
| --- | --- |
| Hospedagem da aplicação | Render Web Service para frontend e backend Django no mesmo serviço. |
| Protocolo externo | HTTPS gerenciado pelo Render; usar inicialmente o subdomínio Render. |
| Banco relacional | Manter PostgreSQL gerenciado no Neon, separado da aplicação. |
| Imagens e QR Codes | Cloudflare R2 em bucket privado; banco armazena caminho/chave e metadados, não o arquivo. |
| Acesso às mídias | Django gera URLs pré-assinadas de curta duração para o navegador. |
| Arquivos estáticos do código | `collectstatic` e WhiteNoise dentro do serviço Django. |
| Processo web | Servidor WSGI de produção ligado a `0.0.0.0:$PORT`; não usar `runserver` em produção. |
| Deploy | Render conectado ao repositório e à branch definida pela equipe; adaptar o CD atual de GHCR/runner Windows. |

## 6. Trabalho de implementação ainda necessário

As escolhas acima fecham a arquitetura alvo, mas ainda precisam ser implementadas antes da publicação:

- criar o Web Service e configurar variáveis de produção, hostname e origem CSRF no Render;
- configurar servidor WSGI, WhiteNoise, `STATIC_ROOT` e `collectstatic`;
- criar o bucket R2 privado, emitir credenciais restritas e adicioná-las às variáveis protegidas do Render;
- integrar o Django ao R2 para upload, leitura e remoção e armazenar as chaves dos objetos no banco;
- migrar as mídias existentes do diretório local para o bucket e definir rotina de backup/recuperação;
- adaptar o workflow de CD e validar migrações, acesso às mídias e páginas com `DEBUG=False`.

## 7. Diagramas pendentes

1. **Diagrama físico:** funcionário/navegador; HTTPS e entrada Render; Web Service Django com templates, API e estáticos; Neon; bucket privado R2; URLs pré-assinadas; GitHub Actions e Render.
2. **Diagrama UML de sequência:** um fluxo de negócio de ponta a ponta do sistema, representando os participantes e mensagens reais do código conforme UML 2 e os exemplos da disciplina.
