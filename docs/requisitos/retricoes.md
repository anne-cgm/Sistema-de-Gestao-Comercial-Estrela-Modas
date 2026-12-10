# Restrições

## 1. Identificação

**Projeto:** Sistema de Gestão Comercial Estrela Moda
**Instituição:** Centro Universitário de Brasília — UniCEUB
**Curso:** Ciências da Computação
**Ano:** 2026

---

## 2. Objetivo

Este documento apresenta as principais restrições identificadas para o desenvolvimento e a implantação do Sistema de Gestão Comercial Estrela Moda.

As restrições representam condições que limitam o escopo, a utilização ou a definição da solução.

---

## 3. Restrições

### RT01 — Escopo inicial

A primeira versão do sistema será destinada ao gerenciamento interno das operações da loja física.

### RT02 — Ausência de e-commerce

A primeira versão do sistema não contemplará uma loja virtual para realização de vendas pela internet.

### RT03 — Dependência do registro das informações

O funcionamento adequado dos módulos dependerá do registro correto e atualizado das informações pelos usuários responsáveis.

### RT04 — Quantidade inicial de contas

A solução deverá contemplar inicialmente:

* três contas de administrador;
* uma conta de funcionário.

### RT05 — Controle de acesso por perfil

O acesso às funcionalidades será condicionado ao perfil e às permissões atribuídas ao usuário.

### RT06 — Infraestrutura

A aplicação já está publicada no Render e utiliza PostgreSQL no Neon conforme a configuração do projeto. O endereço público, a persistência de arquivos enviados e a política de backup devem ser mantidos em documentação operacional própria e confirmados no painel da hospedagem. A configuração versionada ainda aponta os arquivos de mídia para `MEDIA_ROOT` local.

### RT07 — Requisitos de desempenho ainda não definidos

Os critérios específicos de desempenho, incluindo o tempo máximo de resposta para operações críticas, ainda dependem de definição e validação.

### RT08 — Requisitos de disponibilidade ainda não definidos

Os requisitos específicos de disponibilidade do sistema ainda dependem de definição conforme a infraestrutura e a forma de implantação escolhidas.

### RT09 — Regras financeiras pendentes

A implementação definitiva dos indicadores financeiros dependerá da definição e validação das fórmulas utilizadas pela loja.

### RT10 — Regras de troca pendentes

A implementação completa do processo de troca dependerá da definição das regras relacionadas à movimentação do estoque, diferenças de preço, categorias de produtos e tratamento de vendas realizadas no fiado.

### RT11 — Categorias de despesas pendentes

A classificação das despesas dependerá da definição e validação das categorias utilizadas pela loja.

---

## 4. Observações

RT04 (quantidade inicial de contas) e a matriz de permissões são informações do levantamento inicial, não uma contagem atual de contas em produção. Confirmar com a equipe e com a loja antes de tratá-las como limite vigente.

As restrições poderão ser atualizadas conforme novas informações forem obtidas e decisões forem tomadas durante o desenvolvimento.

As alterações deverão ser refletidas nos demais documentos do projeto quando afetarem requisitos, arquitetura, modelo de dados, API ou planejamento.
