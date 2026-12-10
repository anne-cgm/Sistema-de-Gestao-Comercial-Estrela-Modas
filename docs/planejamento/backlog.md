# Backlog de documentação e evolução

> **Atualizado em:** 09/12/2026. Os prazos e responsáveis do backlog original (setembro/outubro, sem ano) foram retirados da fila ativa por estarem vencidos. As tarefas abaixo são o retrato documental atual; prioridades podem ser ajustadas pela equipe.

## Situação do produto

O README atualizado marca Produtos, Estoque, Compras, Vendas, Dashboard, Clientes, Débitos, Trocas e Despesas como concluídos; Relatórios está em andamento. O sistema está publicado no Render segundo a equipe.

## Itens em aberto

| Prioridade | Item | Situação / resultado esperado |
| --- | --- | --- |
| Alta | Diagrama UML de sequência | Pendente; representar um fluxo de negócio completo que exista no sistema, conforme UML 2 e os exemplos da disciplina. |
| Alta | Modelo de dados editável | Atualizar `modelo-er.mwb` e exportação visual com os models Django atuais. O Markdown foi alinhado; o diagrama visual pode divergir. |
| Alta | Mídia na hospedagem | Confirmar persistência do `MEDIA_ROOT` no Render ou implementar o storage decidido. O backend do repositório ainda usa `FileSystemStorage`; R2 não está configurado. |
| Alta | Backup e restauração | Confirmar política no Neon, responsável, retenção e evidência de teste de restauração. |
| Média | Publicar URL do serviço | Registrar hostname HTTPS real do Render no inventário/contrato OpenAPI. O hostname não foi encontrado no README nem nos documentos revisados. |
| Média | Finalizar Relatórios | Atualizar o status quando a equipe confirmar que os relatórios previstos estão concluídos e validados. |
| Média | Validação de regras | Confirmar descontos, fórmulas financeiras, trocas, categorias de despesa e matriz de permissões com a loja. |
| Média | Casos de uso e diagrama | Revisar descrições de variações de produto, estoque, QR no PDV e demais comportamentos frente aos models e telas atuais. |
| Baixa | Consistência dos documentos | Manter arquitetura, requisitos, casos de uso, OpenAPI e README coerentes a cada nova versão. |

## Histórico

O backlog anterior continha atividades de análise e desenvolvimento com datas limites entre 12/09 e 08/10, mas sem ano consistente nem atualização de andamento. Essas datas não são mantidas como prazos atuais. A divisão de responsabilidades do planejamento inicial deve ser consultada no histórico/gestão da equipe, não inferida a partir desta lista.
