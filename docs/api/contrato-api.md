# Contrato Inicial da API

## 1. Objetivo

Este documento apresenta o contrato inicial das APIs previstas para o Sistema de Gestão Comercial da loja.

Nesta fase, está prevista a utilização da **QR Server API** para a geração dos QR Codes utilizados na identificação interna dos produtos.

A API será utilizada para gerar a imagem do QR Code a partir de uma URL ou identificador definido pelo sistema. A leitura do QR Code e o controle de acesso à ficha do produto serão realizados pela própria aplicação.

---

## 2. API externa — QR Server

### 2.1 Finalidade

A QR Server API será utilizada para gerar os QR Codes associados às variações dos produtos cadastrados no sistema.

Cada QR Code deverá conter um identificador ou URL capaz de direcionar o usuário para a ficha correspondente ao produto.

A API disponibiliza um endpoint de geração de QR Code que utiliza requisição HTTP e recebe o conteúdo a ser armazenado no código por meio do parâmetro `data`.

### 2.2 Documentação oficial

Documentação da API:

https://goqr.me/api/doc/create-qr-code/

Endpoint utilizado:

```text
https://api.qrserver.com/v1/create-qr-code/
```

---

## 3. Endpoint de geração de QR Code

### Endpoint

```http
GET https://api.qrserver.com/v1/create-qr-code/
```

### Parâmetros

| Parâmetro | Obrigatório | Descrição                               |
| --------- | ----------- | --------------------------------------- |
| `data`    | Sim         | Conteúdo que será armazenado no QR Code |
| `size`    | Não         | Dimensão da imagem gerada               |
| `format`  | Não         | Formato da imagem, como PNG ou SVG      |

O parâmetro `data` será utilizado para armazenar a URL ou identificador utilizado pelo sistema para localizar a variação do produto.

A API permite a geração da imagem do QR Code por meio de uma requisição HTTP GET.

### Exemplo de requisição

```http
GET https://api.qrserver.com/v1/create-qr-code/?data=https%3A%2F%2Fsistema.exemplo%2Fproduto%2F123&size=200x200
```

### Exemplo de utilização no sistema

Para uma variação de produto identificada internamente pelo código `123`, o sistema poderá gerar um QR Code contendo uma URL semelhante a:

```text
https://sistema.exemplo/produto/123
```

A URL será codificada no QR Code pela API.

---

## 4. Fluxo de utilização

O fluxo previsto para utilização dos QR Codes é:

```text
Cadastro do produto
        ↓
Criação da variação do produto
        ↓
Geração do identificador da variação
        ↓
Sistema solicita geração do QR Code
        ↓
QR Server API gera a imagem
        ↓
QR Code é associado à variação do produto
        ↓
QR Code é disponibilizado para identificação interna
        ↓
Usuário realiza a leitura do QR Code
        ↓
Sistema identifica o produto
        ↓
Sistema verifica autenticação
        ↓
Ficha do produto é apresentada
        ↓
Usuário autorizado pode adicionar o produto ao carrinho
```

---

## 5. Controle de acesso

A QR Server API não será responsável pelo controle de acesso aos produtos.

O QR Code apenas direcionará o usuário para o recurso correspondente dentro da aplicação.

Ao acessar a ficha do produto, o sistema deverá verificar se o usuário está autenticado.

Somente usuários autenticados e com permissão para utilizar o sistema poderão visualizar a ficha destinada ao uso interno e adicionar o produto ao carrinho do PDV.

Usuários não autenticados deverão ser direcionados para a tela de autenticação.

O controle de permissões será realizado pelo backend da aplicação.

---

## 6. Leitura do QR Code

A leitura do QR Code não será realizada pela QR Server API.

A API será utilizada para **gerar a imagem do QR Code**. A leitura será realizada pelo dispositivo utilizado pelo funcionário ou administrador, utilizando recurso compatível de leitura de QR Code.

Após a leitura, o dispositivo deverá acessar a URL ou identificador armazenado no código e encaminhar a solicitação para a aplicação.

---

## 7. Dados envolvidos

O QR Code deverá armazenar somente o identificador necessário para localizar a variação do produto ou uma URL que contenha esse identificador.

Exemplo:

```text
https://sistema.exemplo/produto/123
```

As informações completas do produto não deverão ser armazenadas diretamente no QR Code.

As informações apresentadas na ficha serão recuperadas pelo sistema a partir do identificador correspondente no banco de dados.

---

## 8. Resposta da API externa

A QR Server API retorna uma imagem correspondente ao QR Code solicitado.

Exemplo conceitual:

```text
Requisição
    ↓
QR Server API
    ↓
Imagem do QR Code
```

O formato padrão da imagem gerada é PNG, podendo outros formatos, como SVG, ser especificados quando necessário.

---

## 9. Tratamento de indisponibilidade

Caso a API externa esteja indisponível no momento da geração do QR Code, o sistema deverá informar a falha ao usuário responsável pela operação.

A indisponibilidade da API não deverá comprometer os dados já cadastrados no sistema.

O produto e sua respectiva variação deverão permanecer registrados normalmente no banco de dados, mesmo que a geração do QR Code precise ser realizada posteriormente.

O comportamento definitivo para novas tentativas de geração deverá ser definido durante a implementação.

---

## 10. Segurança

O QR Code não deverá conter informações sensíveis do estabelecimento ou dos clientes.

O acesso às funcionalidades internas dependerá da autenticação realizada pela própria aplicação.

A URL ou identificador presente no QR Code não deverá ser considerado, por si só, como mecanismo de autenticação ou autorização.

A autorização para visualizar informações internas e utilizar o PDV deverá ser realizada pelo sistema.

---

## 11. API interna da aplicação

Além da integração com a QR Server API, o sistema deverá possuir uma API própria para comunicação entre o frontend e o backend.

Os endpoints internos serão definidos de acordo com os módulos e funcionalidades implementados.

Entre os recursos previstos estão:

* autenticação de usuários;
* produtos;
* variações de produtos;
* estoque;
* clientes;
* clientes com débitos;
* vendas;
* trocas;
* despesas;
* relatórios.

Os endpoints específicos, métodos HTTP, parâmetros e formatos JSON serão detalhados conforme a implementação da aplicação e a definição do backlog.

---

## 12. Status da definição

A integração com a QR Server API está definida para a geração dos QR Codes dos produtos.

Os seguintes pontos permanecem sujeitos à definição durante a implementação:

* formato definitivo do identificador armazenado no QR Code;
* estrutura da URL utilizada para acesso à ficha do produto;
* mecanismo de leitura do QR Code utilizado no frontend;
* endpoint interno responsável pela consulta da ficha do produto;
* comportamento em caso de falha na geração do QR Code;
* definição dos endpoints internos dos demais módulos, como produtos, vendas, trocas, despesas e relatórios.

## 13. API interna — Clientes, débitos e crédito

**Versão:** `1.0.0`  
**URL-base local:** `http://localhost:8000/api`  
**URL-base publicada:** `https://<domínio-publicado>/api` (substituir pelo domínio informado pelo grupo).

As rotas abaixo usam a sessão autenticada do sistema. Requisições de alteração devem enviar `Content-Type: application/json` e, por usarem autenticação por sessão, também devem enviar o token CSRF no cabeçalho `X-CSRFToken` (obtido pelo fluxo de sessão do Django). Administradores têm acesso; funcionários precisam da permissão `clientes` ou `debitos`, conforme a rota. Sem sessão, a API retorna `401`; sem permissão, retorna `403`.

A especificação importável OpenAPI 3.0 está em [`openapi.yaml`](openapi.yaml). As rotas usam o prefixo `/api`; a versão `1.0.0` identifica este contrato. Ainda não há versionamento no caminho da URL.

#### Como obter uma sessão para testar

1. Faça `GET /login/` e mantenha os cookies recebidos (`csrftoken`).
2. Envie `POST /login/` como formulário, com os campos `usuario`, `senha` e `csrfmiddlewaretoken`; mantenha o cookie `sessionid` recebido após o login.
3. Use o cookie de sessão nas chamadas à API. Para `POST`, `PATCH` e `DELETE`, envie também `X-CSRFToken` com o token CSRF associado à sessão.
4. A conta precisa ser administradora ou ter a permissão indicada na rota. Use uma conta de avaliação fornecida pelo grupo; não compartilhe credenciais reais.

Exemplo de chamada de leitura após autenticar e guardar os cookies em `cookies.txt`:

```sh
curl -b cookies.txt "http://localhost:8000/api/clientes/?q=Maria"
```

Exemplo de chamada de escrita (substitua `<csrf-token>` pelo token CSRF da sessão):

```sh
curl -b cookies.txt -H "Content-Type: application/json" -H "X-CSRFToken: <csrf-token>" \
  -d '{"nome":"Ana Silva","telefone":"11988887777"}' \
  "http://localhost:8000/api/clientes/"
```

### 13.1 Clientes

| Método | Rota | Ação |
| --- | --- | --- |
| `GET` | `/api/clientes/` | Lista clientes; aceita `?q=termo` para buscar por nome ou telefone. |
| `POST` | `/api/clientes/` | Cadastra cliente. |
| `GET` | `/api/clientes/{id}/` | Consulta cliente, incluindo saldos atuais. |
| `PATCH` | `/api/clientes/{id}/` | Atualiza nome e/ou telefone. |
| `DELETE` | `/api/clientes/{id}/` | Exclui cliente se não houver débito ou crédito disponível. |
| `GET` | `/api/clientes/{id}/credito/` | Consulta saldo e histórico de movimentações de crédito. |

Exemplo de criação ou atualização:

```json
{
  "nome": "Maria da Silva",
  "telefone": "11999999999"
}
```

Um cliente retornado contém `id`, `nome`, `telefone`, `saldo_devedor`, `saldo_credito` e `criado_em`. Valores monetários são enviados como strings decimais com duas casas.

Exemplo de resposta (`201`):

```json
{
  "cliente": {
    "id": 12,
    "nome": "Maria da Silva",
    "telefone": "11999999999",
    "saldo_devedor": "0.00",
    "saldo_credito": "0.00",
    "criado_em": "2026-11-30T12:00:00-03:00"
  }
}
```

### 13.2 Débitos e pagamentos

| Método | Rota | Ação |
| --- | --- | --- |
| `GET` | `/api/debitos/` | Lista dívidas fiadas ainda abertas; aceita `?cliente_id={id}`. |
| `GET` | `/api/debitos/{venda_id}/pagamentos/` | Consulta o débito e seus pagamentos. |
| `POST` | `/api/debitos/{venda_id}/pagamentos/` | Registra pagamento, podendo combinar crédito da loja com outra forma. |

Exemplo de pagamento parcial via crédito e PIX:

```json
{
  "valor": "50.00",
  "valor_credito": "20.00",
  "forma_pagamento_restante": "pix",
  "observacoes": "Pagamento parcial"
}
```

`valor` é o total aplicado ao débito. `valor_credito` é opcional e, se o restante for maior que zero, `forma_pagamento_restante` deve ser `dinheiro`, `pix` ou `cartao`. A API valida saldo devedor, crédito disponível e estado atual do débito antes de gravar. A gravação do pagamento e do consumo de crédito ocorre na mesma transação.

Exemplo de resposta do pagamento (`201`):

```json
{
  "pagamentos": [
    {"id": 31, "venda_id": 8, "valor": "20.00", "forma_pagamento": "credito_loja", "data_pagamento": "2026-11-30T12:00:00-03:00", "observacoes": "Pagamento parcial"},
    {"id": 32, "venda_id": 8, "valor": "30.00", "forma_pagamento": "pix", "data_pagamento": "2026-11-30T12:00:00-03:00", "observacoes": "Pagamento parcial"}
  ],
  "debito": {
    "venda_id": 8,
    "cliente": {"id": 12, "nome": "Maria da Silva", "telefone": "11999999999", "saldo_devedor": "50.00", "saldo_credito": "0.00", "criado_em": "2026-11-30T12:00:00-03:00"},
    "data_venda": "2026-11-29T15:30:00-03:00",
    "valor_original": "100.00",
    "total_pago": "50.00",
    "saldo_devedor": "50.00",
    "situacao": "parcial",
    "pagamentos": [
      {"id": 31, "venda_id": 8, "valor": "20.00", "forma_pagamento": "credito_loja", "data_pagamento": "2026-11-30T12:00:00-03:00", "observacoes": "Pagamento parcial"},
      {"id": 32, "venda_id": 8, "valor": "30.00", "forma_pagamento": "pix", "data_pagamento": "2026-11-30T12:00:00-03:00", "observacoes": "Pagamento parcial"}
    ]
  }
}
```

### 13.3 Respostas e erros

As rotas retornam JSON em sucesso. Códigos principais: `200` para consulta/atualização, `201` para criação de cliente ou pagamento, `400` para JSON/campos inválidos, `401` para sessão ausente, `403` para permissão insuficiente, `404` para recurso inexistente e `409` para conflito com o saldo/estado atual ou exclusão bloqueada. Método não permitido retorna `405` com o cabeçalho `Allow`. Erros de campo usam `erros`; erros gerais usam `erro`. Exemplo de erro de validação:

```json
{
  "erros": {
    "valor": [{"message": "O pagamento não pode ser maior que o saldo dessa dívida.", "code": ""}]
  }
}
```

As listagens aceitam os filtros documentados e não têm paginação nesta versão; cada resposta contém todos os registros correspondentes. O tamanho de nome é limitado a 160 caracteres, telefone a 24, observação de pagamento a 240 e valores monetários seguem os limites dos campos do sistema, com duas casas decimais. A API de crédito é somente leitura; créditos são gerados pelos fluxos de troca já existentes, e o endpoint não permite criar saldo manualmente. Pagamentos precisam corresponder a uma venda fiada em aberto; o total não pode ultrapassar o saldo e o crédito utilizado não pode superar o saldo de crédito do cliente.
