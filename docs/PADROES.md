# Guia de contribuição e convenções atuais

Este arquivo resume convenções observáveis no projeto. Os exemplos são orientativos; os models existentes e migrations são a fonte de verdade para nomes persistidos. A aplicação está organizada em Django apps no diretório `backend/apps/`.

## Nomes e estruturas

- **Python/Django:** nomes de variáveis e funções em `snake_case`; classes em `PascalCase`.
- **JavaScript:** convenção `camelCase` para variáveis e funções.
- **Models:** seguir os nomes já usados nos domínios, como `Produto.sku`, `Venda.data_venda` e `Cliente.nome_cliente`. Não presumir que todo campo é obrigatório ou que existe entidade separada de variação/categoria.
- **Banco:** os nomes físicos são definidos por cada `Meta.db_table` ou pela convenção Django. Eles não são uniformemente plurais; consultar migrations antes de escrever SQL ou diagramas.
- **API:** views tradicionais Django retornam `JsonResponse`; formatos de requisição/resposta e nomes JSON devem seguir `docs/api/openapi.yaml`, não um dicionário genérico neste guia.
- **Segredos:** não versionar `.env`, tokens, senhas ou URLs de banco com credenciais. Em produção, usar variáveis protegidas do Render.

## Organização

- Configuração Django: `backend/config/`.
- Aplicações: `backend/apps/` (`core`, `usuarios`, `dashboard`, `produtos`, `clientes`, `vendas`, `estoque`, `trocas`).
- Templates e estáticos: `frontend/templates/` e `frontend/static/`.
- Documentação: `docs/`, separada por visão, requisitos, casos de uso, arquitetura, dados, API e planejamento.

## Acesso, transações e documentação

- Reutilizar os decorators de autenticação/permissão existentes e aplicar restrições de método HTTP adequadas às views.
- Proteger operações de escrita com validação no servidor, CSRF para sessão e transações quando várias alterações precisarem ser atômicas.
- Ao alterar endpoint, atualizar a especificação manual de OpenAPI sem remover descrições existentes. O comando `python manage.py atualizar_documentacao --dry-run` ajuda a identificar rotas novas; completar manualmente schemas, respostas, permissões e erros.
- Ao alterar models, gerar/avaliar migrations e atualizar `docs/banco-de-dados/modelo-dados.md` e o DER editável.

## Branches e commits

Usar a convenção de branch acordada pela equipe e abrir mudanças em branch apropriada. Mensagens de commit devem ser curtas e descrever a alteração; exemplos: `feat: adiciona busca de produtos` e `docs: atualiza contrato da API`. Os exemplos de branch antigos neste arquivo foram removidos porque já não descreviam o fluxo ativo com segurança.

## Padrões de projeto

A justificativa dos padrões observados e suas referências ficam em [Padrões de projeto](arquitetura/padroes-de-projeto.md).
