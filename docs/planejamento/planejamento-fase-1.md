# Revisão da documentação e do estado do projeto

> **Atualizado em:** 09/12/2026. Este documento substitui o plano de execução da primeira fase como referência de status. As datas e responsáveis do cronograma original não são um cronograma vigente.

## 1. Estado observado

O sistema possui aplicação Django modular, páginas servidas pelo próprio backend, API JSON/OpenAPI, modelos e migrations por aplicação, testes automatizados, e publicação no Render informada pela equipe. O README atualizado é a referência para o status funcional dos módulos: Relatórios ainda aparece como em andamento e backup como planejado.

| Entregável | Estado observado |
| --- | --- |
| Documento de visão e requisitos | Presentes; regras e permissões ainda exigem validação das responsáveis pela loja |
| Casos de uso e diagrama de casos de uso | Arquivos presentes; conferir aderência ao fluxo implementado e aos models atuais |
| Arquitetura lógica/física | Documentação existente; atualização feita para refletir Render/Neon e storage de mídia atual |
| Modelo de dados | Markdown atualizado com base nos models; arquivo `.mwb` e imagem ainda precisam ser regenerados |
| API REST/OpenAPI | Contrato e especificação presentes; conservar as descrições manuais ao atualizar |
| Swagger | Djo integrado ao Django |
| Diagrama UML de sequência | Pendente de criação |
| Diagrama de arquitetura editável/exportação | Arquivos existem, mas precisam ser conferidos contra o ambiente Render e mídia |
| Hospedagem | Aplicação publicada no Render, conforme informação da equipe; endereço público não consta no README/documentos consultados |
| Persistência de mídia | Código configura `FileSystemStorage`; verificar se Render usa disco persistente. R2 não está conectado nos settings atuais |
| Backup e restauração | Política operacional ainda precisa ser confirmada e documentada |

## 2. Próximas ações documentais

1. Confirmar endereço público do Render e registrá-lo na documentação operacional e na configuração `servers` do OpenAPI, sem incluir credenciais.
2. Confirmar se o serviço tem disk persistente para `MEDIA_ROOT` ou se as imagens foram migradas para outro storage.
3. Atualizar o arquivo editável e a exportação do modelo entidade-relacionamento.
4. Criar o diagrama UML de sequência conforme o fluxo real do sistema e os critérios da disciplina.
5. Revisar regras de negócio, descontos, trocas, categorias de despesas e matriz de permissões com as responsáveis pela loja.
6. Atualizar o status de Relatórios, backup, riscos e demais tarefas quando houver evidência nova.

## 3. Referências do repositório

- Visão e requisitos: `docs/visao/` e `docs/requisitos/`.
- Casos de uso: `docs/casos-de-uso/`.
- Arquitetura e padrões: `docs/arquitetura/`.
- Modelo de dados: `docs/banco-de-dados/`.
- API: `docs/api/`.
- Acompanhamento de riscos: `docs/planejamento/riscos.md`.
