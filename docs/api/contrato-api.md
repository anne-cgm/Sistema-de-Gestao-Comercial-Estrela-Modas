# API REST do Sistema Estrela Modas

## Implementação

O backend usa Django tradicional: funções de view recebem HttpRequest, processam JSON em request.body quando aplicável e retornam JsonResponse. O projeto não usa Django REST Framework.

A especificação OpenAPI 3 é mantida em [openapi.yaml](openapi.yaml). A interface Swagger do Djo fica em `/docs` no mesmo host da aplicação publicada no Render. Para desenvolvimento local, use `http://127.0.0.1:8000/docs` com o comando padrão do README. O middleware do projeto fornece o conteúdo mantido em `/openapi.json`.

A URL-base de produção é o domínio HTTPS configurado no Render. O domínio exato não foi incluído neste repositório; atualize o campo `servers` de `openapi.yaml` com o hostname real antes de distribuir o contrato a terceiros. Para desenvolvimento local, a base é `http://127.0.0.1:8000`. Os endpoints principais incluem o prefixo `/api`; algumas consultas JSON usadas diretamente pelas telas, como a consulta de QR em Trocas, mantêm rota legada fora desse prefixo. A especificação usa versão 1.0.0; não há versão incluída no caminho das URLs.

## Rotas documentadas

| Módulo | Caminho | Métodos |
| --- | --- | --- |
| Clientes | /api/clientes/ | GET, POST |
| Clientes | /api/clientes/{pk}/ | GET, PATCH, DELETE |
| Crédito | /api/clientes/{pk}/credito/ | GET |
| Débitos | /api/debitos/ | GET |
| Débitos | /api/debitos/{pk}/pagamentos/ | GET, POST |
| Usuários | /api/usuarios/ | GET, POST |
| Usuários | /api/usuarios/{pk}/ | PATCH, DELETE |
| Usuários | /api/auditoria/ | GET |
| Usuários | /api/acesso-atual/ | GET |
| Usuários | /api/usuarios/permissoes-funcionarios/ | GET |
| Recuperação de senha | /api/recuperar-senha/solicitar/ | POST |
| Recuperação de senha | /api/recuperar-senha/validar/ | POST |
| Recuperação de senha | /api/recuperar-senha/ | POST |
| Vendas | /api/clientes/buscar/ | GET |
| Vendas | /api/produtos/buscar/ | GET |
| Trocas | /trocas/consultar-qr/ | GET |

A lista descreve endpoints JSON existentes. Páginas HTML, rotas do Django Admin, arquivos de mídia e módulos sem endpoint API próprio não são adicionados como operações REST.

## Autenticação, permissões e erros

A maior parte dos recursos internos usa a sessão Django (sessionid). As operações de escrita sujeitas à proteção CSRF exigem X-CSRFToken. O Swagger obtém um cookie CSRF ao abrir /docs e o Djo encaminha seu valor nas chamadas de escrita.

As APIs de clientes retornam 401 quando a sessão não está autenticada e 403 quando falta a permissão do módulo. Algumas views tradicionais protegidas por login_required redirecionam para login (302); as buscas de vendas e a consulta de QR também aplicam as permissões dos respectivos módulos. Os endpoints de gestão de usuários exigem perfil administrador. Os endpoints de recuperação de senha são públicos, com limitação de tentativas e respostas genéricas para evitar revelar se um e-mail está cadastrado. Os detalhes de cada endpoint e seus códigos estão na especificação OpenAPI.

Valores monetários dos endpoints de Clientes, Crédito e Débitos são strings decimais com duas casas. As respostas, exemplos, filtros, parâmetros, corpos JSON, códigos de erro e esquemas ficam definidos no OpenAPI.

## QR Codes de produtos

A aplicação gera o QR Code localmente com a biblioteca Python qrcode, a partir do SKU do produto, e o armazena no campo de imagem do produto. Não há chamada ao serviço externo QR Server para gerar esses códigos.

A tela de Trocas consulta um produto por meio de /trocas/consultar-qr/?codigo=.... O leitor no navegador preenche o parâmetro codigo; a resposta JSON e os valores possíveis estão documentados na especificação OpenAPI.

## Atualização da especificação

Depois de criar ou alterar endpoints, execute:

```sh
python manage.py atualizar_documentacao
```

O comando percorre as rotas Django e atualiza apenas caminhos ou operações que ainda não existem. Ele preserva operações e descrições já escritas, lê os métodos declarados com decorators Django como @require_http_methods e mantém avisos para rotas cujo método precisa de confirmação.

Use as opções abaixo para revisar sem gravar:

```sh
python manage.py atualizar_documentacao --dry-run
python manage.py atualizar_documentacao --check
```

Operações novas são adicionadas como rascunhos com uma extensão x-documentation-pending. Complete manualmente campos, respostas, autenticação e permissões com base no código antes de considerar o contrato finalizado. Novas APIs devem preferir URLs sob /api/; uma rota JSON legada fora desse prefixo precisa ser incluída explicitamente na lista de exceções do comando.

### Notas para complementação manual

- /api/acesso-atual/ e /trocas/consultar-qr/ são chamadas com GET pelo frontend. As views não usam require_GET, então Django não rejeita explicitamente outros métodos; essa condição está indicada na especificação.
- O comando não infere informações de negócio que não estejam declaradas com segurança no código. Avisos de x-documentation-pending devem ser revisados e removidos ao completar a operação.

