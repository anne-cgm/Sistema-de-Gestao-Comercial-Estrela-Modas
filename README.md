# Sistema de Gestão Comercial - Estrela Modas

[![Status](https://img.shields.io/badge/status-em_desenvolvimento-yellow)]()
[![Versão](https://img.shields.io/badge/versão-0.3.0-blue)]()
[![Licença](https://img.shields.io/badge/licença-acadêmica-lightgrey)]()

<img width="132" height="132" alt="Captura de tela 2026-12-09 005702" src="https://github.com/user-attachments/assets/32a723e7-021f-4908-8f7b-ceb63b193269" />


**Instituição:** UniCEUB 
**Curso:** Ciência da Computação
**Disciplina:** Desenvolvimento Web
**Turma / Semestre:** Turma A e Turma B
**Professor(a):** Felippe Pires 
**Status do projeto:** MVP

---

## Sumário

- [1. Descrição do projeto](#1-descrição-do-projeto)
- [2. Funcionalidades](#2-funcionalidades)
- [3. Demonstração](#3-demonstração)
- [4. Tecnologias utilizadas](#4-tecnologias-utilizadas)
- [5. Arquitetura](#5-arquitetura)
- [6. Organização dos diretórios](#6-organização-dos-diretórios)
- [7. Participantes](#7-participantes)
- [8. Como executar](#8-como-executar)
- [9. Configuração](#9-configuração)
- [10. Testes](#10-testes)
- [11. Uso de inteligência artificial](#11-uso-de-inteligência-artificial)
- [12. Contribuição e fluxo de trabalho](#12-contribuição-e-fluxo-de-trabalho)
- [13. Histórico de versões](#13-histórico-de-versões)
- [14. Limitações e próximos passos](#14-limitações-e-próximos-passos)
- [15. Licença, referências e contato](#15-licença-referências-e-contato)

---

## 1. Descrição do projeto

O sistema foi desenvolvido a partir do levantamento e da análise das necessidades de uma loja de roupas e acessórios.

A solução contempla funcionalidades relacionadas ao cadastro e gerenciamento de produtos, controle de estoque, registro de compras e vendas com carrinho em sessão, gerenciamento de clientes, controle de débitos, trocas com consulta por QR Code, despesas, dashboard e relatórios.

O projeto está sendo desenvolvido seguindo uma abordagem de desenvolvimento ágil, com levantamento e validação contínua dos requisitos junto às responsáveis pelo negócio.

### Objetivos

- **Objetivo geral:** Desenvolver uma aplicação web mobile-first para um sistema de gestão comercial de uma loja de roupas.
- **Objetivos específicos:**
  - Centralizar as informações da loja em um único sistema;
  - Facilitar o controle de produtos e estoque;
  - Registrar vendas e compras de mercadorias;
  - Auxiliar no acompanhamento de clientes e débitos;
  - Registrar trocas e despesas;
  - Disponibilizar informações gerenciais para acompanhamento do negócio;
  - Reduzir a dependência de controles realizados manualmente.

### Público-alvo

- Donos/gerentes da loja — controlam vendas, estoque, despesas e funcionários.
- Funcionários/vendedores — realizam vendas, consultam produtos e atualizam informações.
- Responsáveis pelo estoque — controlam entrada, saída e quantidade de peças.
- Responsáveis pelo financeiro — acompanham vendas, despesas e faturamento.
- Administradores — gerenciam usuários, funcionários, permissões e auditoria do sistema.

---

## 2. Funcionalidades

| Funcionalidade | Descrição | Status |
|---|---|---|
| **Produtos** | Cadastro, pesquisa, filtros por categoria/tamanho/estoque baixo, adição rápida ao carrinho e remoção/inativação segura de produtos. | Concluída |
| **Estoque** | Consulta de quantidades, entradas e saídas, atualização automática e alerta de estoque baixo. | Concluída |
| **Registro de compras** | Registro de compras, produtos, quantidades e valores, com atualização do estoque após o recebimento. | Concluída |
| **Vendas** | Registro de vendas com carrinho em sessão, busca de produtos/clientes, descontos, formas de pagamento, baixa de estoque e vendas fiadas. | Concluída |
| **Dashboard** | Visualização de vendas, estoque, produtos com estoque baixo e informações gerenciais. | Concluída |
| **Clientes** | Cadastro, consulta de dados e histórico de compras. | Concluída |
| **Clientes com débitos** | Consulta de débitos, registro de pagamentos, atualização dos valores pendentes e histórico de pagamentos. | Concluída |
| **Trocas** | Registro de trocas, consulta por QR Code, emissão de cupom, atualização do estoque e aplicação das regras de troca. | Concluída |
| **Controle de despesas** | Registro, consulta e classificação das despesas da loja. | Concluída |
| **Relatórios** | Relatórios de vendas, produtos mais vendidos, estoque baixo e indicadores financeiros. | Em andamento |

### Requisitos não funcionais

| Requisito | Descrição | Status |
|---|---|---|
| **Desempenho** | As principais operações do sistema devem apresentar tempo de resposta adequado, evitando atrasos perceptíveis durante o uso. | Concluída |
| **Segurança** | O sistema protege as informações dos usuários utilizando autenticação por sessão e proteção CSRF. | Concluída |
| **Controle de acesso** | O sistema controla o acesso às funcionalidades por perfil de usuário e registra trilha de auditoria das ações. | Concluída |
| **Usabilidade** | A interface deve ser simples, intuitiva e facilitar a utilização por funcionários e responsáveis pela loja. | Concluída |
| **Responsividade** | A interface deve se adaptar a diferentes tamanhos de tela, principalmente dispositivos móveis, notebooks e computadores. | Concluída |
| **Disponibilidade** | O sistema deve estar disponível durante o período de funcionamento e utilização da loja, conforme o ambiente de implantação. | Concluída |
| **Integridade dos dados** | As operações realizadas no sistema mantêm consistência transacional, inativando registros com histórico vinculado e evitando perdas. | Concluída |
| **Manutenibilidade** | Código modularizado em aplicações Django por domínio (`apps/`), com contrato OpenAPI (`/docs`) e suíte de testes automatizados. | Concluída |
| **Escalabilidade** | A estrutura do sistema permite a inclusão de novos produtos, usuários, clientes e registros sem comprometer seu funcionamento. | Concluída |
| **Backup** | Os dados importantes do sistema devem possuir mecanismos de backup e recuperação conforme a infraestrutura utilizada. | Planejada |
---

---

## 3. Demonstração

**Sistema em produção:** [Acessar Estrela Modas](https://sistema-de-gestao-comercial-estrela-modas.onrender.com) · [Swagger/OpenAPI](https://sistema-de-gestao-comercial-estrela-modas.onrender.com/docs)

## Login
<img width="1527" height="826" alt="Captura de tela 2026-12-09 014309" src="https://github.com/user-attachments/assets/3bfe7798-1dd1-4826-8058-ccb062dcef11" />

## Relatórios
<img width="1667" height="852" alt="Captura de tela 2026-12-09 014638" src="https://github.com/user-attachments/assets/ecf66cbe-d9d0-44ad-a92f-10d95f3c7476" />


## Clientes com Débitos
<img width="1645" height="846" alt="Captura de tela 2026-12-09 014431" src="https://github.com/user-attachments/assets/fcb6a5f8-61d9-4772-b5f0-792b8645786c" />


## Novo Produto
<img width="1647" height="848" alt="Captura de tela 2026-12-09 014450" src="https://github.com/user-attachments/assets/2eb7746d-e2fa-4f64-bc4c-7b73bddc3a8e" />


## Registrar Compra
<img width="1651" height="853" alt="Captura de tela 2026-12-09 014512" src="https://github.com/user-attachments/assets/84e4e03f-0646-424b-8c4c-d1b3b7abc6f1" />


## Mais
<img width="1667" height="851" alt="Captura de tela 2026-12-09 014530" src="https://github.com/user-attachments/assets/e356a76f-2c80-443a-9a11-36dc238e8578" />

## Nova Venda
<img width="1666" height="853" alt="Captura de tela 2026-12-09 014548" src="https://github.com/user-attachments/assets/a13ac0e5-2d0e-4233-88cc-bcbe6c60376b" />


## Clientes
<img width="1667" height="851" alt="Captura de tela 2026-12-09 014601" src="https://github.com/user-attachments/assets/1f7ea594-357b-4a92-8844-b34b6ab8e4ee" />


## Produtos
<img width="1662" height="852" alt="Captura de tela 2026-12-09 014615" src="https://github.com/user-attachments/assets/a0413d1c-dd4f-43df-9114-6e81ae7f46d8" />


## Painel
<img width="1642" height="845" alt="Captura de tela 2026-12-09 014324" src="https://github.com/user-attachments/assets/de20d875-dc9a-4a6b-8f95-dbd096c13db9" />



| Tela | Descrição |
| --- | --- |
| Login | Acesso ao sistema com e-mail e senha |
| Relatórios | Vendas, estoque e financeiro |
| Clientes com Débitos | Acompanhar valores fiados e pagamentos |
| Novo Produto | Cadastra novo produto |
| Registrar Compra | Registrar mercadorias e entradas |
| Mais | Acesso aos módulos administrativos |
| Nova Venda | Registre produtos, desconto e pagamento |
| Clientes | Cadastros e histórico de compras |
| Produtos | Catálogo e variações |
| Painel | Acompanhe o movimento da loja. |

**Vídeo / protótipo:** [[https://youtu.be/5MNjWmEUNYE](https://youtu.be/ILRuS01MkTA)](https://youtu.be/ILRuS01MkTA)

---

## 4. Tecnologias utilizadas

| Camada | Tecnologia | Versão / Observação |
| --- | --- | --- |
| **Linguagem Backend** | Python | 3.14 |
| **Framework Backend** | Django | Estrutura `settings.py` / `urls.py` (versão 6.1.1, conforme `requirements.txt`) |
| **Documentação da API** | OpenAPI / Swagger UI (Djo) | Interface em `/docs`, esquema em `/openapi.json` e contrato em `docs/api/openapi.yaml` |
| **Frontend** | HTML5/CSS3/JavaScript (Vanilla) | Páginas e scripts de interface |
| **Banco de Dados** | PostgreSQL | Hospedado na plataforma Neon |
| **Acesso ao Banco** | psycopg | Driver de conexão com PostgreSQL |
| **Configuração do Banco** | dj-database-url | Leitura da URL de conexão |
| **Gerenciador de Pacotes** | npm (Node.js) | Dependências definidas em `frontend/package.json` |
| **Gerenciador de Dependências Python** | pip | `requirements.txt` |
| **Containerização** | Docker | Criação e execução de contêineres para a aplicação |
| **Orquestração de Contêineres** | Docker Compose | Configuração e gerenciamento dos serviços da aplicação |
| **CI/CD & Automação** | GitHub Actions | Workflows `ci.yml` e `cd.yml` |
| **Controle de Versão** | Git | — |

### Endpoints principais e Documentação da API

A documentação interativa da API está disponível via **Swagger UI** em `/docs` (e o esquema bruto em `/openapi.json`), centralizada no contrato [`docs/api/openapi.yaml`](docs/api/openapi.yaml).

| Método | Rota | Descrição |
| --- | --- | --- |
| `GET` | `/api/produtos/buscar/` | Busca produtos ativos para o carrinho de venda |
| `GET` | `/api/clientes/buscar/` | Busca clientes cadastrados na tela de venda |
| `GET` | `/api/clientes/` | Lista clientes cadastrados |
| `POST` | `/api/clientes/<id>/credito/` | Gerencia crédito de cliente |
| `GET` | `/api/debitos/` | Consulta débitos em aberto |
| `POST` | `/api/debitos/<id>/pagamentos/` | Registra pagamento de débito |
| `GET` | `/trocas/consultar-qr/` | Consulta item/venda por QR Code para troca |
| `GET` | `/api/acesso-atual/` | Retorna perfil e permissões do usuário autenticado |
---

## 5. Arquitetura

O sistema adota uma arquitetura em **camadas bem definidas**, garantindo o desacoplamento entre a interface de usuário, as regras de negócio e a persistência de dados. O fluxo de comunicação é síncrono e baseado no protocolo HTTP/HTTPS, onde a camada de apresentação consome uma API REST exposta pelo servidor backend.

O backend é executado em um container Docker, gerenciado pelo Docker Compose, enquanto o banco de dados PostgreSQL permanece hospedado externamente na plataforma Neon. Essa configuração permite organizar e padronizar o ambiente de execução da aplicação.

### Camadas do Sistema

1. **Camada de Apresentação (Frontend):**
   - Desenvolvida em **HTML5, CSS3 e JavaScript Vanilla**, sendo responsável por renderizar a interface e interagir com o usuário.
   - Contém telas estruturadas para fluxos específicos, como autenticação, painel principal, gerenciamento de produtos, clientes, vendas e trocas.
   - Consome as rotas do backend através de requisições HTTP (API REST e AJAX).

2. **Camada de Aplicação e Negócio (Backend):**
   - Desenvolvida em **Python** utilizando o framework **Django**, modularizada em aplicações independentes no diretório `apps/`.
   - O módulo `config` centraliza as definições do projeto (`settings.py`, `settings_test.py`) e a estrutura principal de rotas (`urls.py`).
   - Processa as requisições HTTP recebidas, executa as validações, regras de negócio, permissões e auditoria do sistema, coordenando a comunicação com o banco de dados.
   - Executada em um container Docker, cuja configuração é definida pelo `Dockerfile` e gerenciada pelo Docker Compose.

3. **Camada de Persistência (Banco de Dados):**
   - Utiliza o banco de dados relacional **PostgreSQL**, hospedado na plataforma Neon.
   - Armazena os dados do sistema, incluindo usuários, produtos, clientes, compras, vendas, débitos, trocas e despesas.
   - A conexão com o banco é realizada pelo backend por meio da variável de ambiente `DATABASE_URL`.

---

### Diagrama de Arquitetura

O diagrama detalhado da arquitetura e o modelo de entidades encontram-se disponíveis no diretório `docs/` do repositório.

#### Fluxo de Dados:

```text
[ Utilizador ]
      │
      ▼
┌─────────────────────────────────────────┐
│       Apresentação (Frontend)           │
│       HTML / CSS / JavaScript           │
│       (login, dashboard, etc.)          │
└────────────────────┬────────────────────┘
                     │  Requisições HTTP / REST API
                     ▼
┌─────────────────────────────────────────┐
│            Container Docker             │
│                                         │
│     Aplicação & Negócio (Backend)       │
│   Django (config/ + apps/* modular)     │
└────────────────────┬────────────────────┘
                     │  ORM / Consultas SQL
                     │  Conexão via DATABASE_URL
                     ▼
┌─────────────────────────────────────────┐
│       Persistência (Banco)              │
│       PostgreSQL - Neon                 │
│       (Hospedagem externa)              │
└─────────────────────────────────────────┘
```

**Decisões relevantes:**

- Uso de uma arquitetura em camadas para separar a interface, o processamento das regras de negócio e a persistência dos dados.

- Utilização de banco de dados relacional PostgreSQL, considerando os relacionamentos entre os dados do sistema.

- Hospedagem do banco de dados na plataforma Neon, mantendo a persistência separada do ambiente de execução da aplicação.

- Utilização de Docker para padronizar o ambiente de execução do backend.

- Utilização de Docker Compose para configurar e iniciar o container da aplicação, incluindo as variáveis de ambiente e o mapeamento de portas.


### Endpoints principais e Documentação da API

A documentação interativa da API está disponível via **Swagger UI** em `/docs` (e o esquema bruto em `/openapi.json`), centralizada no contrato [`docs/api/openapi.yaml`](docs/api/openapi.yaml).

| Método | Rota | Descrição |
| --- | --- | --- |
| `GET` | `/api/produtos/buscar/` | Busca produtos ativos para o carrinho de venda |
| `GET` | `/api/clientes/buscar/` | Busca clientes cadastrados na tela de venda |
| `GET` | `/api/clientes/` | Lista clientes cadastrados |
| `POST` | `/api/clientes/<id>/credito/` | Gerencia crédito de cliente |
| `GET` | `/api/debitos/` | Consulta débitos em aberto |
| `POST` | `/api/debitos/<id>/pagamentos/` | Registra pagamento de débito |
| `GET` | `/trocas/consultar-qr/` | Consulta item/venda por QR Code para troca |
| `GET` | `/api/acesso-atual/` | Retorna perfil e permissões do usuário autenticado |

---

## 6. Organização dos diretórios

A estrutura do projeto está organizada em diretórios que separam as configurações do Django, os módulos de negócio (`apps/`), a interface, os testes, a documentação e os arquivos de infraestrutura. Essa organização facilita a manutenção e o desenvolvimento do sistema.

```text
.
├── .github/
│   └── workflows/
│       ├── ci.yml
│       └── cd.yml
├── apps/
│   ├── clientes/
│   ├── core/
│   ├── dashboard/
│   ├── estoque/
│   ├── produtos/
│   ├── trocas/
│   ├── usuarios/
│   └── vendas/
├── backend/
│   └── db.sqlite3
├── config/
│   ├── __init__.py
│   ├── asgi.py
│   ├── settings.py
│   ├── settings_test.py
│   ├── urls.py
│   └── wsgi.py
├── docs/
│   ├── api/
│   │   ├── contrato-api.md
│   │   └── openapi.yaml
│   ├── arquitetura/
│   │   ├── arquitetura.drawio
│   │   ├── arquitetura.drawio.png
│   │   ├── arquitetura.md
│   │   ├── integracao.md
│   │   └── integracoes.md
│   ├── banco-de-dados/
│   │   ├── image.png
│   │   ├── modelo-dados.md
│   │   └── modelo-er.mwb
│   ├── casos-de-uso/
│   │   ├── Diagrama Caso Uso Loja.asta
│   │   ├── diagrama-casos-de-uso.png
│   │   └── especificacao-do-caso-de-uso
│   ├── planejamento/
│   │   ├── backlog.md
│   │   ├── planejamento-fase-1.md
│   │   └── riscos.md
│   ├── requisitos/
│   │   ├── levantamento.md
│   │   ├── regras-de-negocio.md
│   │   ├── requisitos-funcionais.md
│   │   ├── requisitos-nao-funcionais.md
│   │   └── retricoes.md
│   ├── visao/
│   │   └── documento-de-visao.md
│   └── PADROES.md
├── frontend/
│   ├── package.json
│   ├── static/
│   │   └── estrela_modas/
│   │       ├── novo_produto.js
│   │       ├── clientes.js
│   │       ├── compras.js
│   │       ├── dashboard.js
│   │       ├── debitos.js
│   │       ├── estoque.js
│   │       ├── login.js
│   │       ├── mais_opcoes.js
│   │       ├── nova_venda.js
│   │       ├── produtos.js
│   │       ├── relatorios.js
│   │       └── shared.js
│   └── templates/
│       └── estrela_modas/
│           ├── novo_produto.html
│           ├── clientes.html
│           ├── compras.html
│           ├── dashboard.html
│           ├── debitos.html
│           ├── estoque.html
│           ├── index.html
│           ├── login.html
│           ├── mais_opcoes.html
│           ├── nova_venda.html
│           ├── produto-detalhes.html
│           ├── produtos.html
│           ├── registro.html
│           └── relatorios.html
├── tests/
│   ├── build.js
│   └── script.test.js
├── .dockerignore
├── .gitignore
├── Dockerfile
├── docker-compose.yml
├── manage.py
├── README.md
└── requirements.txt
| Diretório / arquivo | Função |
| --- | --- |
| `.github/workflows/` | Armazena os workflows de automação do GitHub Actions. |
| `backend/` | Contém arquivos relacionados ao ambiente do backend e o banco SQLite local (`db.sqlite3`). |
| `config/` | Reúne as configurações centrais do Django, incluindo configurações gerais, rotas e interfaces WSGI e ASGI. |
| `docs/` | Armazena a documentação técnica e os artefatos de desenvolvimento do projeto. |
| `docs/api/` | Contém o contrato e a documentação da API. |
| `docs/arquitetura/` | Reúne diagramas, documentos de arquitetura e especificações de integração. |
| `docs/banco-de-dados/` | Armazena modelos e diagramas relacionados à estrutura do banco de dados. |
| `docs/casos-de-uso/` | Contém diagramas e especificações dos casos de uso do sistema. |
| `docs/planejamento/` | Reúne o backlog, o planejamento das fases e o registro de riscos do projeto. |
| `docs/requisitos/` | Armazena os documentos de levantamento, regras de negócio e requisitos funcionais e não funcionais. |
| `docs/visao/` | Contém o documento de visão do projeto. |
| `estrela_modas/` | Contém a aplicação Django, incluindo modelos, formulários, visualizações, rotas, testes e configurações administrativas. |
| `estrela_modas/migrations/` | Armazena as migrações responsáveis por registrar alterações na estrutura do banco de dados. |
| `frontend/static/estrela_modas/` | Contém os arquivos JavaScript responsáveis pelas funcionalidades e interações da interface. |
| `frontend/templates/estrela_modas/` | Armazena os templates HTML das telas do sistema. |
| `tests/` | Reúne arquivos de testes e verificações relacionadas ao projeto. |
| `.dockerignore` | Define os arquivos e diretórios que não devem ser enviados para a construção da imagem Docker. |
| `.gitignore` | Define os arquivos e diretórios que não devem ser versionados pelo Git. |
| `Dockerfile` | Define as instruções para construir a imagem Docker da aplicação. |
| `docker-compose.yml` | Configura e gerencia a inicialização do ambiente da aplicação. |
| `manage.py` | Permite executar comandos administrativos do Django. |
| `frontend/package.json` | Contém os scripts e as dependências Node.js do frontend. |
| `requirements.txt` | Lista as dependências Python necessárias para a aplicação. |
| `README.md` | Apresenta o projeto, suas tecnologias e instruções de utilização. |
---
```
 
## 7. Participantes

| Nome | Matrícula | Função no projeto |
| --- | --- | --- |
| Sciel Ramos RodriguesBuitrago | [22510054] | backend / frontend / Engenheiro de Dados |
| Kamila Gomes da Silva | [22503734] | backend / frontend / Designer UI/UX |
| Anna Nicolly da Silva | [22500860] | backend / frontend / documentação |
| Anne Caroline Gonçalves de Mesquita | [22500825] | backend / frontend / testes / Gerenciadora de Projetos |

**Professor(a) responsável:** Felippe Pires

---

## 8. Como executar

### 8.1. Pré-requisitos

Antes de executar o projeto, é necessário ter instalado:

- Git;
- Python 3.14 ou superior;
- Docker Desktop com Docker Compose (para execução com contêineres).

Também é necessário possuir o arquivo `backend/.env`, configurado com as variáveis de ambiente exigidas pela aplicação.

### 8.2. Execução com Docker Compose (recomendada)

O Docker Compose permite configurar e executar a aplicação em um ambiente padronizado, utilizando as configurações definidas no `Dockerfile` e no `docker-compose.yml`.

**1. Clone o repositório:**

```bash
git clone <https://github.com/anne-cgm/Sistema-de-Gestao-Comercial-Estrela-Modas.git>
cd <Sistema-de-Gestao-Comercial-Estrela-Modas>
```

**2. Verifique se o arquivo `backend/.env` está configurado.**

Esse arquivo contém as variáveis necessárias para a execução da aplicação e a conexão com o banco de dados PostgreSQL hospedado na Neon.

**3. Construa a imagem e inicie o contêiner:**

```bash
docker compose up --build -d
```

**4. Execute as migrações do banco de dados:**

```bash
docker compose exec web python manage.py migrate
```

**5. Verifique se o contêiner está em execução:**

```bash
docker compose ps
```

**6. Acesse a aplicação pelo navegador:**

```text
http://localhost:8000
```

#### Comandos úteis do Docker Compose

| Comando | Descrição |
|---|---|
| `docker compose up -d` | Inicia os contêineres em segundo plano |
| `docker compose up --build -d` | Reconstrói a imagem e inicia os contêineres |
| `docker compose ps` | Lista os contêineres em execução |
| `docker compose logs -f web` | Exibe os logs da aplicação em tempo real |
| `docker compose down` | Para e remove os contêineres |
| `docker compose build` | Constrói a imagem da aplicação |

### 8.3. Execução sem Docker (alternativa)

Também é possível executar a aplicação diretamente no ambiente local, utilizando Python e Django, sem a necessidade de Docker.

**1. Clone o repositório:**

```bash
git clone <https://github.com/anne-cgm/Sistema-de-Gestao-Comercial-Estrela-Modas.git>
cd <Sistema-de-Gestao-Comercial-Estrela-Modas>
```

**2. Crie um ambiente virtual Python:**

```bash
python -m venv venv
```

**3. Ative o ambiente virtual:**

No Windows (PowerShell):

```powershell
.\venv\Scripts\Activate.ps1
```

No Linux ou macOS:

```bash
source venv/bin/activate
```

**4. Instale as dependências do projeto:**

```bash
pip install -r requirements.txt
```

**5. Verifique se o arquivo `backend/.env` está configurado.**

As variáveis `SECRET_KEY`, `DEBUG`, `ALLOWED_HOSTS` e `DATABASE_URL` são necessárias para a configuração da aplicação e conexão com o banco de dados.

**6. Execute as migrações:**

```bash
python manage.py migrate
```

**7. Inicie o servidor de desenvolvimento:**

```bash
python manage.py runserver
```

**8. Acesse a aplicação pelo navegador:**

```text
http://127.0.0.1:8000
```

> **Observação:** Nas duas formas de execução, a aplicação utiliza o PostgreSQL hospedado na Neon. Portanto, é necessário ter o arquivo `backend/.env` corretamente configurado e acesso à internet para estabelecer a conexão com o banco de dados.

## 9. Configuração

O sistema utiliza variáveis de ambiente para gerenciar as configurações do framework Django e a conexão com o banco de dados PostgreSQL hospedado na plataforma Neon.

As variáveis devem ser definidas no arquivo `backend/.env`, que é utilizado pelo Docker Compose durante a inicialização da aplicação. Esse arquivo não deve ser versionado no repositório, pois contém informações sensíveis.

| Variável | Obrigatória | Descrição | Exemplo |
| --- | --- | --- | --- |
| `SECRET_KEY` | Sim | Chave secreta utilizada pelo Django para funções de segurança. | `django-insecure-chave-secreta-aqui` |
| `DEBUG` | Sim | Ativa ou desativa o modo de depuração do Django (`True` para desenvolvimento e `False` para produção). | `True` |
| `ALLOWED_HOSTS` | Sim | Lista de hosts e domínios permitidos para acessar a aplicação. | `localhost,127.0.0.1` |
| `DATABASE_URL` | Sim | String de conexão com o banco de dados PostgreSQL hospedado no Neon. | `postgresql://usuario:senha@host/banco?sslmode=require` |

### Exemplo de configuração

O arquivo `backend/.env` deve seguir o formato abaixo, substituindo os valores de exemplo pelas configurações correspondentes ao ambiente:

```env
SECRET_KEY=django-insecure-chave-secreta-aqui
DEBUG=True
ALLOWED_HOSTS=localhost,127.0.0.1
DATABASE_URL=postgresql://usuario:senha@host/banco?sslmode=require
```

**Importante:** as credenciais reais do banco de dados e a chave secreta do Django devem permanecer apenas no arquivo `.env` local. Nunca compartilhe ou versione esse arquivo no GitHub. Para ambientes de produção, utilize variáveis de ambiente configuradas diretamente na plataforma de hospedagem.

## 10. Testes

Os testes do projeto verificam as funcionalidades do backend desenvolvido em Django, a conformidade do contrato da API (OpenAPI) e os scripts do frontend. A execução dos testes do backend pode ser realizada por meio do container Docker (ou localmente com a configuração de testes `config.settings_test`), enquanto os testes do frontend utilizam as ferramentas configuradas no projeto.

### Execução dos testes

```bash
# Executar a suíte de testes do Django (via Docker)
docker compose exec web python manage.py test --settings=config.settings_test

# Validar a sincronização da documentação OpenAPI
docker compose exec web python manage.py atualizar_documentacao --check

# Instalar dependências JavaScript
cd frontend
npm install
cd ..

# Executar os testes JavaScript a partir da raiz do repositório
node --test

# Verificar os arquivos obrigatórios do projeto
node tests/build.js
```

### Tipos de testes

| Tipo | Ferramenta | O que verifica |
| --- | --- | --- |
| Backend | Django Test Runner (`config.settings_test`) | Testes das funcionalidades, regras de negócio, permissões, auditoria e validações implementadas nos módulos em `apps/`. |
| Contrato da API | `atualizar_documentacao --check` (OpenAPI) | Garante que o contrato `docs/api/openapi.yaml` esteja sincronizado com as rotas e esquemas da aplicação. |
| Frontend | Node.js Test Runner (`node --test`) e `tests/build.js` | Verificações dos scripts JavaScript, funcionalidades e arquivos obrigatórios do projeto. |
| Automação/CI | GitHub Actions (`ci.yml`) | Instala dependências Python e Node.js, verifica e testa o Django, valida o contrato da API, executa os testes do frontend e constrói a imagem Docker. |
| Manuais | Verificação local | Funcionamento da aplicação, responsividade, navegação entre páginas e interação com as funcionalidades do sistema. |

### Integração e deploy contínuos

O workflow `ci.yml` é executado em pushes e pull requests. Ele verifica a configuração do Django, valida a sincronização da documentação OpenAPI (`atualizar_documentacao --check`), executa os testes do backend com SQLite em memória (`config.settings_test`), roda os testes e a verificação de arquivos do frontend e constrói a imagem Docker. Quando o CI termina com sucesso na branch `main`, o workflow `cd.yml` publica a imagem no GitHub Container Registry (GHCR). Em seguida, o job de homologação aplica as migrações, atualiza o serviço com Docker Compose e verifica a resposta HTTP da tela de login.

O runner Windows auto-hospedado do CD deve estar na versão `2.327.1` ou posterior para suportar as actions atuais baseadas em Node.js 24.

O job de deploy exige os segredos `SECRET_KEY` e `DATABASE_URL` configurados no repositório. A variável `ALLOWED_HOSTS` pode ser definida nas variáveis do repositório quando o ambiente de homologação usa um domínio próprio; sem ela, o workflow permite `localhost` e `127.0.0.1`. A visibilidade pública da imagem é configurada nas opções do pacote no GitHub.

**Cobertura atual:** A cobertura de testes está em desenvolvimento e pode ser ampliada conforme novas funcionalidades e testes forem implementados.

---

## 11. Uso de inteligência artificial

Este repositório segue a política de uso de IA da disciplina (semáforo pedagógico):

![Política de uso de IA — semáforo](images/semaforo.png)

| Situação | Significado |
| --- | --- |
| **Vermelho — uso proibido** | Atividades de autonomia intelectual (ex.: provas presenciais sem consulta). |
| **Amarelo — uso limitado** | IA pode ser ferramenta auxiliar, desde que haja declaração de uso. |
| **Verde — uso permitido** | Uso livre ao longo da atividade acadêmica. |

### Declaração de uso

- **Houve uso de IA neste projeto?** Sim
- **Ferramentas utilizadas:** ChatGPT, GitHub Copilot, Gemini
- **Finalidade:** revisão de texto, geração de esboço de testes, esclarecimento de dúvidas de sintaxe
- **O que NÃO foi delegado à IA:** definição do problema, modelagem, implementação das regras de negócio, testes finais

---

## 12. Contribuição e fluxo de trabalho

Para manter a organização do código e o alinhamento entre os membros da equipe no repositório **Sistema-de-Gestao-Comercial-Estrela-Modas**, adotamos o seguinte fluxo de ramificação baseado no estado atual do projeto:

### Branches

- `main` — Branch principal e estável do projeto (default).
- `docs/[nome]` — Alterações relativas à documentação do sistema (ex.: `docs/fase-concepcao`).
- `feature/[nome]` — Desenvolvimento de novas funcionalidades ou scripts (ex.: `feature/Script-BD`).
- `backend/[nome]` — Configurações, rotas e módulos do servidor (ex.: `backend/configuracao-django`).
- `front/[nome]` — Ajustes de interface e telas (ex.: `front/ajustes-telas-compras`).
- `infra/[nome]` — Definições de infraestrutura, banco de dados e ambiente (ex.: `infra/setup-django-neon`).

---

### Commits

As mensagens de commit devem ser curtas, diretas e no imperativo (seguindo a convenção *Conventional Commits*):

- `feat: adiciona controle de estoque no backend`
- `fix: ajusta exibição de tabela nas telas de compras`
- `docs: adiciona diagrama de arquitetura e README`
- `infra: configura banco PostgreSQL/Neon`

---

### Passos para contribuição

1. Crie uma nova branch a partir da `main` utilizando o prefixo correspondente:
   ```bash
   git checkout -b feature/nome-da-sua-feature

2. Realize as alterações e valide o comportamento localmente.

3. Adicione os arquivos modificados e crie o commit:

   ```bash
    git add .
    git commit -m "feat: descrição objetiva da alteração"
   
4. Envie a branch para o repositório remoto:

    ```bash
    git push origin feature/nome-da-sua-feature
    Abra um Pull Request (PR) direcionado à branch main no GitHub para revisão dos demais integrantes antes de realizar o merge.
    
## 13. Histórico de versões

| Versão | Data | Descrição |
| --- | --- | --- |
| `0.3.0` | 2026-12-09 | Modularização do backend Django em `apps/`, documentação interativa OpenAPI/Swagger (`/docs`) com validação automatizada e ampliação da suíte de testes e CI/CD. |
| `0.2.0` | 2026-05-10 | Estruturação do backend em Django, integração com banco de dados e ajuste das telas de compras e frontend. |
| `0.1.0` | 2026-01-10 | MVP inicial com telas estáticas em HTML/JS (login, dashboard, clientes, produtos e vendas) e pipeline de CI via GitHub Actions. |
| `0.0.1` | 2026-09-23 | Configuração inicial da estrutura do repositório e ambiente de desenvolvimento. |

---

## 14. Limitações e próximos passos

### Problemas conhecidos

- A comunicação entre os formulários do frontend estático e as rotas da API Django ainda necessita de ajustes finos para tratamento de erros em tempo real.
- Layout responsivo pendente de ajustes em telas com largura inferior a 360 px.
- Fluxo de recuperação e redefinição de senha ainda não envia e-mails automáticos.

### Roadmap

- [ ] Finalizar a integração completa de todas as rotas do Django com os scripts de frontend (`frontend/*.js`).
- [ ] Implementar autenticação via JWT/Sessão completa para proteção das páginas do painel.
- [ ] Adicionar suporte à exportação de relatórios de vendas e estoque nos formatos PDF e CSV.
- [x] Publicar a aplicação no Render com PostgreSQL hospedado no Neon. [Acessar o sistema](https://sistema-de-gestao-comercial-estrela-modas.onrender.com).

## 15. Licença, referências e contato

**Licença:** Este projeto está sob a licença **MIT**.

### Documentação complementar

- Índice da pasta `docs/`: [`docs/README.pdf`](docs/README.pdf)
- Casos de uso (diagrama + especificações): [`docs/modelagem/casos-de-uso/especificacoes-casos-de-uso.pdf`](docs/modelagem/casos-de-uso/especificacoes-casos-de-uso.pdf)
- Diagrama de classes: [`docs/modelagem/classes/diagrama-de-classes.pdf`](docs/modelagem/classes/diagrama-de-classes.pdf)
- Modelo conceitual (ER): [`docs/modelagem/banco-de-dados/diagrama-er.pdf`](docs/modelagem/banco-de-dados/diagrama-er.pdf)
- Modelo lógico: [`docs/modelagem/banco-de-dados/modelo-logico.pdf`](docs/modelagem/banco-de-dados/modelo-logico.pdf)
- Apresentação: [`docs/apresentacao.pdf`](docs/)

### Referências

- **Django Software Foundation.** Documentação Oficial do Django (v5.x). Disponível em: <https://docs.djangoproject.com/>.
- **Python Software Foundation.** Documentação Oficial da Linguagem Python. Disponível em: <https://docs.python.org/3/>.
- **MDN Web Docs.** HTML, CSS e JavaScript para Desenvolvedores Web. Mozilla Foundation. Disponível em: <https://developer.mozilla.org/>.
- **SQLite Development Team.** SQLite Documentation. Disponível em: <https://www.sqlite.org/docs.html>.
- **GitHub.** GitHub Actions Documentation: Continuous Integration & Deployment. Disponível em: <https://docs.github.com/en/actions>.

### Contato

Dúvidas sobre o projeto: kamila.gs@sempreceub.com

**Agradecimentos:** Professor Felippe Pires e materiais da disciplina.
