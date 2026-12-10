# Modelo de dados implementado

Este documento resume os modelos Django atualmente definidos em `backend/apps/*/models.py`. Os tipos e relações abaixo descrevem os models da aplicação; nomes físicos de tabelas, índices e estado efetivamente aplicado em produção devem ser conferidos nas migrations e no banco Neon.

O sistema usa produtos diretamente, sem entidades separadas de categoria, variação ou estoque. A categoria, o tamanho, a cor e a quantidade de estoque são campos do próprio produto.

## Entidades

### Usuários e permissões — `apps.usuarios`

- **Usuario** (`usuario`): usuário customizado baseado em `AbstractUser`; `nome`, `login` único, `ativo`, e-mail e campos herdados de autenticação/permissões. O campo `username` padrão foi removido. O login é feito por `login`.
- **ConfiguracaoPermissoesFuncionarios**: armazena a lista JSON de permissões compartilhadas pelos funcionários e a data de atualização.
- **RegistroAuditoria**: usuário opcional, cópia do nome e login, ação, descrição, entidade e identificador opcionais, detalhes JSON, IP e data/hora. Registros antigos podem ser removidos pela rotina do próprio model após 12 meses.

### Produtos — `apps.produtos`

- **Produto** (`estrela_modas_produto`): `nome_produto`, SKU único, categoria, tamanho, cor, preço de custo, preço de venda, quantidade em estoque, estoque mínimo, imagem, QR Code, descrição, ativo e data de criação. A imagem e o QR Code são `ImageField`s armazenados pelo storage configurado no Django. No momento, a configuração padrão é armazenamento local em `MEDIA_ROOT`; o R2 ainda depende de confirmação/configuração específica.
- O QR Code é gerado localmente a partir do SKU quando o produto ainda não possui QR Code. `estoque_baixo` é calculado comparando quantidade atual com estoque mínimo.

### Compras e movimentação de estoque — `apps.estoque`

- **Compra** (`estrela_modas_compra`): nome do fornecedor e número da nota fiscal (opcionais), data/hora de chegada, valor total e observações.
- **ItemCompra** (`estrela_modas_itemcompra`): compra, produto, quantidade e custo unitário. O subtotal é calculado como propriedade, não armazenado como coluna.
- **MovimentacaoEstoque** (`estrela_modas_movimentacaoestoque`): produto, tipo (`entrada` ou `saida`), quantidade, motivo e data/hora.

### Vendas — `apps.vendas`

- **Venda** (`estrela_modas_venda`): cliente opcional, funcionário opcional, data/hora, desconto aplicado, valor total e forma de pagamento (`dinheiro`, `pix`, `cartao` ou `fiado`). Total pago, saldo devedor e situação do débito são calculados a partir dos pagamentos associados.
- **ItemVenda** (`estrela_modas_itemvenda`): venda, produto, quantidade e preço unitário. O subtotal é calculado, não persistido como campo próprio.

### Clientes, pagamentos e crédito — `apps.clientes`

- **Cliente** (`estrela_modas_cliente`): nome, telefone opcional e data de criação. Os saldos devedor e de crédito são propriedades calculadas a partir das vendas e movimentações relacionadas.
- **PagamentoDebito** (`estrela_modas_pagamentodebito`): venda, valor, forma de pagamento opcional (`dinheiro`, `pix`, `cartao` ou `credito_loja`), data/hora e observações.
- **MovimentacaoCredito** (`estrela_modas_movimentacaocredito`): tipo (`gerado` ou `utilizado`), valor, saldo após a movimentação, data/hora e referências opcionais a cliente, venda, troca e pagamento. O relacionamento com pagamento é um-para-um.

### Trocas — `apps.trocas`

- **Troca** (`estrela_modas_troca`): venda opcional, cliente opcional, produto devolvido, produto entregue opcional, preços registrados dos produtos, cupom de crédito, valor pago, crédito utilizado, forma de pagamento, motivo e data/hora.

### Despesas — `apps.core`

- **Despesa** (`estrela_modas_despesa`): descrição, categoria textual, valor, data e observações. Não possui relacionamento direto com usuário no model atual.

## Relações principais

| Relação | Cardinalidade observada |
| --- | --- |
| Cliente → vendas | Um cliente pode ter várias vendas; uma venda pode não ter cliente. |
| Usuário → vendas | Um funcionário pode registrar várias vendas; a referência pode ficar vazia. |
| Venda → itens de venda | Uma venda tem itens; cada item referencia um produto. |
| Compra → itens de compra | Uma compra tem itens; cada item referencia um produto. |
| Produto → itens de venda/compra | Um produto pode aparecer em vários itens. |
| Produto → movimentações de estoque | Um produto pode ter várias movimentações. |
| Venda → pagamentos de débito | Uma venda pode ter vários pagamentos; pagamentos protegem a referência à venda contra exclusão. |
| Cliente → movimentações de crédito | Uma movimentação pode apontar para um cliente, mas essa referência é opcional. |
| Troca → movimentações de crédito | Uma movimentação pode apontar para uma troca. |
| Usuário → auditoria | Um registro pode apontar para um usuário; se removido, os dados de identificação copiados permanecem. |

## Diagrama lógico atual

```mermaid
erDiagram
    CLIENTE o|--o{ VENDA : realiza
    USUARIO o|--o{ VENDA : registra
    VENDA ||--|{ ITEM_VENDA : contem
    PRODUTO ||--o{ ITEM_VENDA : vendido
    COMPRA ||--|{ ITEM_COMPRA : contem
    PRODUTO ||--o{ ITEM_COMPRA : adquirido
    PRODUTO ||--o{ MOVIMENTACAO_ESTOQUE : movimentado
    VENDA ||--o{ PAGAMENTO_DEBITO : recebe
    CLIENTE o|--o{ MOVIMENTACAO_CREDITO : possui
    VENDA o|--o{ MOVIMENTACAO_CREDITO : origina
    TROCA o|--o{ MOVIMENTACAO_CREDITO : origina
    PAGAMENTO_DEBITO o|--o| MOVIMENTACAO_CREDITO : consome_ou_gera
    VENDA o|--o{ TROCA : pode_originar
    CLIENTE o|--o{ TROCA : solicita
    PRODUTO ||--o{ TROCA : produto_devolvido
    PRODUTO o|--o{ TROCA : produto_entregue
    USUARIO o|--o{ REGISTRO_AUDITORIA : executa
```

## Observações para o DER

- Não representar `Categoria`, `VariacaoProduto`, `Estoque`, `Debito`, `Pagamento` ou `ItemTroca` como tabelas separadas sem antes alterar os models/migrations: esses nomes não correspondem à estrutura atual.
- `Venda.saldo_devedor`, `Venda.situacao_debito`, `Cliente.saldo_devedor`, `Cliente.saldo_credito` e subtotais de itens são propriedades calculadas, não colunas persistidas.
- O diagrama Mermaid acima é a representação editável atual no Markdown. O arquivo antigo `modelo-er.mwb` e sua exportação visual ainda precisam ser regenerados para não contradizer este documento.
- O local de armazenamento de imagens indicado aqui é o configurado no código. A decisão de arquitetura de usar Cloudflare R2 só deve ser descrita como implementada depois de confirmar o storage ativo na hospedagem.
