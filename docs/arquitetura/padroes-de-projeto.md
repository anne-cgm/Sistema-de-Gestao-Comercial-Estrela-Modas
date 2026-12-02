# Padrões de projeto no Sistema Estrela Modas

> **Escopo:** O documento registra padrões observáveis no código atual e distingue padrões de projeto da arquitetura fornecida pelo Django.

## 1. Decorator — padrão estrutural

O sistema compõe decorators para aplicar verificações transversais antes da execução de views: autenticação, permissão por módulo e restrição de método HTTP. Por exemplo, as views de vendas, produtos, estoque, compras, trocas, clientes, despesas e dashboard usam `@login_required` e `@exigir_permissao(...)`. Em operações que alteram dados, também há restrições como `@require_POST`; nas APIs de clientes, são usados decorators para limitar os métodos HTTP aceitos.

**Problema que resolve:** evita repetir as mesmas verificações dentro de cada operação e deixa explícitos os requisitos de acesso de cada rota.

**Por que é adequado:** login, autorização e método HTTP são preocupações comuns a várias funcionalidades. Os decorators permitem compor essas verificações ao redor de cada handler.

**Exemplos no código:**

- `backend/apps/vendas/views.py`: autenticação e permissão do módulo de vendas.
- `backend/apps/produtos/views.py`: autenticação e permissão de produtos.
- `backend/apps/estoque/views.py`: permissões distintas para estoque e compras.
- `backend/apps/trocas/views.py`: autenticação e permissão de trocas.
- `backend/apps/clientes/views.py` e `backend/apps/clientes/api.py`: proteção das páginas e endpoints de clientes e débitos.
- `backend/apps/core/views.py` e `backend/apps/dashboard/views.py`: proteção de despesas, dashboard e relatórios.

## 2. Active Record — acesso a dados via Django ORM

As entidades persistidas são representadas por classes que herdam de `models.Model`, e as operações de consulta e persistência são feitas pelo ORM do Django. Isso ocorre em todo o domínio: `Cliente`, `Venda`, `Produto`, `Compra`, `MovimentacaoEstoque`, `Troca`, `Despesa`, `Usuario`, entre outras. Alguns modelos também expõem comportamentos relacionados aos próprios dados, como cálculos de saldo.

**Problema que resolve:** oferece uma forma direta de representar registros do banco como objetos Python e consultar ou persistir esses objetos sem espalhar SQL manual pela aplicação.

**Por que é adequado:** o sistema possui entidades comerciais e operações CRUD que se beneficiam da integração entre modelos e banco já fornecida pelo Django.

**Limite da afirmação:** é o estilo de persistência oferecido pelo Django ORM; não há uma implementação própria de Active Record feita pelo grupo. O ORM é acessado diretamente em views e forms, sem uma camada Repository isolando as consultas.

**Exemplos no código:** `backend/apps/clientes/models.py`, `backend/apps/vendas/models.py`, `backend/apps/produtos/models.py`, `backend/apps/estoque/models.py`, `backend/apps/trocas/models.py`, `backend/apps/core/models.py` e `backend/apps/usuarios/models.py`.

## 3. Transaction Script — fluxos de operações comerciais

Várias operações são implementadas como uma sequência procedural que valida e executa os passos de um caso de uso. Exemplos importantes são registrar venda, dar entrada em compra/estoque, realizar troca e registrar pagamento de débito. Esses fluxos consultam os modelos, verificam regras de negócio e gravam as alterações necessárias. Operações críticas usam `transaction.atomic()` para manter as gravações juntas; em situações sujeitas a concorrência, também usam `select_for_update()` para bloquear registros durante a operação.

**Problema que resolve:** concentra em um fluxo compreensível as validações e etapas necessárias para concluir uma ação específica do sistema.

**Por que é adequado:** operações como venda e troca alteram várias entidades relacionadas — por exemplo, venda, itens, produtos, estoque e crédito do cliente — e precisam ser concluídas de forma consistente.

**Exemplos no código:**

- `backend/apps/vendas/views.py`: valida itens e estoque, calcula a venda, registra itens e atualiza quantidades.
- `backend/apps/estoque/views.py`: registra movimentações e entradas de compra atualizando estoque.
- `backend/apps/trocas/views.py`: coordena a devolução/entrega de produtos, estoque e eventual crédito.
- `backend/apps/clientes/views.py` e `backend/apps/clientes/api.py`: validam e registram pagamentos de débitos e movimentações de crédito.
- `backend/apps/usuarios/api.py`: protege uma operação de recuperação/alteração de usuário com transação e bloqueio de registro.

**Ponto de atenção:** parte dessas regras está nas próprias views e fluxos de API. Não foi identificada uma camada de serviços compartilhada para centralizar os casos de uso; quando a mesma operação existe em mais de uma entrada, é importante manter as regras alinhadas.

## 4. Arquitetura MTV do Django — contexto arquitetural

O projeto organiza a aplicação no estilo Model-Template-View do Django: modelos em `models.py`, lógica de requisição em `views.py` e páginas em templates. Forms e URLs complementam essa organização. MTV ajuda a explicar a estrutura geral do sistema, mas não é um padrão GoF implementado pelo grupo.

## 5. Padrões que não devem ser atribuídos ao projeto

- **Repository:** não foram encontradas classes próprias de repositório; views e forms acessam o ORM diretamente.
- **Service Layer:** não foi encontrada uma camada dedicada de serviços para os casos de uso.
- **Factory, Strategy ou Observer:** a análise do código não identificou implementações que sustentem essas classificações.
- **Unit of Work próprio:** `transaction.atomic()` delimita transações no banco, mas não representa uma implementação própria de objeto Unit of Work.

## 6. Resumo

| Padrão ou organização | Onde aparece no sistema | Justificativa |
| --- | --- | --- |
| Decorator | Views e APIs de clientes, vendas, produtos, estoque/compras, trocas, despesas, usuários e dashboard | Aplica autenticação, autorização e restrições HTTP de modo reutilizável. |
| Active Record via Django ORM | Models de todos os módulos de negócio | Integra entidades do domínio às operações de persistência do banco. |
| Transaction Script | Fluxos de venda, compra/estoque, troca, pagamento de débito e operações de usuário | Reúne as validações e alterações necessárias para concluir cada operação. |
| MTV do Django | Estrutura de models, views e templates em toda a aplicação | Descreve a organização arquitetural do sistema; não é padrão GoF. |

## Referências

- Django. [Models and databases](https://docs.djangoproject.com/en/6.1/topics/db/).
- Fowler, Martin. [Active Record](https://martinfowler.com/eaaCatalog/activeRecord.html).
- Fowler, Martin. [Transaction Script](https://martinfowler.com/eaaCatalog/transactionScript.html).
