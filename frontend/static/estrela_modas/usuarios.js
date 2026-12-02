import { iniciarTela } from './shared.js'

// Inicializa a navegação e conecta o checklist de páginas à API do Django.
iniciarTela('mais')

const listaPermissoes = document.querySelector('[data-lista-permissoes-funcionarios]')
const botaoSalvarPermissoes = document.querySelector('[data-salvar-permissoes-funcionarios]')
const feedbackPermissoes = document.querySelector('[data-feedback-permissoes]')
const formularioUsuario = document.querySelector('[data-formulario-usuario]')
const listaUsuarios = document.querySelector('[data-lista-usuarios]')
const listaAuditoria = document.querySelector('[data-lista-auditoria]')
const botoesAtualizarAuditoria = document.querySelectorAll('[data-atualizar-auditoria]')
const filtroMesAuditoria = document.querySelector('[data-filtro-auditoria-mes]')
const filtroUsuarioAuditoria = document.querySelector('[data-filtro-auditoria-usuario]')
const botaoAplicarFiltrosAuditoria = document.querySelector('[data-aplicar-filtros-auditoria]')
const botaoLimparFiltrosAuditoria = document.querySelector('[data-limpar-filtros-auditoria]')
const botaoMaisAuditoria = document.querySelector('[data-carregar-mais-auditoria]')
const controlePaginacaoAuditoria = document.querySelector('[data-controle-paginacao-auditoria]')
const totalAuditoria = document.querySelector('[data-total-auditoria]')
const mensagemUsuario = document.querySelector('[data-mensagem-usuario]')
const botaoNovoUsuario = document.querySelector('[data-novo-usuario]')
const botaoCancelarUsuario = document.querySelector('[data-cancelar-usuario]')
const botaoExcluirUsuario = document.querySelector('[data-excluir-usuario]')
const tituloFormularioUsuario = document.querySelector('[data-titulo-perfil-usuario]')
let usuariosCarregados = []

if (listaPermissoes && botaoSalvarPermissoes && feedbackPermissoes) {
  carregarPermissoes()
  botaoSalvarPermissoes.addEventListener('click', salvarPermissoes)
}

if (formularioUsuario && listaUsuarios) {
  carregarUsuarios()
  botaoNovoUsuario?.addEventListener('click', abrirCadastroUsuario)
  botaoCancelarUsuario?.addEventListener('click', fecharFormularioUsuario)
  botaoExcluirUsuario?.addEventListener('click', excluirUsuario)
  formularioUsuario.addEventListener('submit', salvarUsuario)
  listaUsuarios.addEventListener('click', interagirComUsuario)
}

async function carregarPermissoes() {
  listaPermissoes.setAttribute('aria-busy', 'true')

  try {
    const resposta = await fetch(listaPermissoes.dataset.url, {
      credentials: 'same-origin',
      headers: { Accept: 'application/json' },
    })
    const dados = await resposta.json()
    if (!resposta.ok) throw new Error(dados.erro || 'Não foi possível carregar as permissões.')

    desenharChecklistPermissoes(dados.opcoes, dados.permissoes)
    mostrarFeedbackPermissoes('Marque as páginas que os funcionários poderão acessar.')
  } catch (erro) {
    mostrarFeedbackPermissoes(erro.message, 'erro')
  } finally {
    listaPermissoes.removeAttribute('aria-busy')
  }
}

function desenharChecklistPermissoes(opcoes, permissoesSalvas) {
  const selecionadas = new Set(Array.isArray(permissoesSalvas) ? permissoesSalvas : [])
  listaPermissoes.replaceChildren()

  opcoes.forEach(opcao => {
    const identificador = `permissao-${opcao.chave}`
    const rotulo = document.createElement('label')
    rotulo.className = 'permission-option'
    rotulo.htmlFor = identificador

    const checkbox = document.createElement('input')
    checkbox.type = 'checkbox'
    checkbox.id = identificador
    checkbox.name = 'permissoes'
    checkbox.value = opcao.chave
    checkbox.checked = selecionadas.has(opcao.chave)

    const texto = document.createElement('span')
    texto.textContent = opcao.nome
    rotulo.append(checkbox, texto)
    listaPermissoes.append(rotulo)
  })
}

async function salvarPermissoes() {
  const tokenCsrf = document.querySelector('[name="csrfmiddlewaretoken"]')?.value
  const permissoes = [...listaPermissoes.querySelectorAll('input[name="permissoes"]:checked')]
    .map(checkbox => checkbox.value)

  botaoSalvarPermissoes.disabled = true
  mostrarFeedbackPermissoes('Salvando permissões…')

  try {
    const resposta = await fetch(listaPermissoes.dataset.url, {
      method: 'PUT',
      credentials: 'same-origin',
      headers: {
        Accept: 'application/json',
        'Content-Type': 'application/json',
        'X-CSRFToken': tokenCsrf,
      },
      body: JSON.stringify({ permissoes }),
    })
    const dados = await resposta.json()
    if (!resposta.ok) throw new Error(dados.erro || 'Não foi possível salvar as permissões.')

    mostrarFeedbackPermissoes('Permissões dos funcionários salvas com sucesso.')
  } catch (erro) {
    mostrarFeedbackPermissoes(erro.message, 'erro')
  } finally {
    botaoSalvarPermissoes.disabled = false
  }
}

function mostrarFeedbackPermissoes(mensagem, tipo = 'info') {
  feedbackPermissoes.textContent = mensagem
  feedbackPermissoes.dataset.tipo = tipo
  feedbackPermissoes.hidden = false
}

let offsetAuditoria = 0
let carregandoAuditoria = false
let atualizarAuditoriaPendente = false

if (listaAuditoria) {
  carregarAuditoria()
  filtroMesAuditoria?.addEventListener('change', solicitarAtualizacaoAuditoria)
  filtroUsuarioAuditoria?.addEventListener('change', solicitarAtualizacaoAuditoria)
  botaoAplicarFiltrosAuditoria?.addEventListener('click', solicitarAtualizacaoAuditoria)
  botaoLimparFiltrosAuditoria?.addEventListener('click', () => {
    if (filtroMesAuditoria) filtroMesAuditoria.value = ''
    if (filtroUsuarioAuditoria) filtroUsuarioAuditoria.value = ''
    solicitarAtualizacaoAuditoria()
  })
  botoesAtualizarAuditoria.forEach(botao => botao.addEventListener('click', () => {
    solicitarAtualizacaoAuditoria()
  }))
  botaoMaisAuditoria?.addEventListener('click', () => carregarAuditoria({ anexar: true }))
}

function solicitarAtualizacaoAuditoria() {
  if (carregandoAuditoria) {
    atualizarAuditoriaPendente = true
    return
  }
  carregarAuditoria()
}

async function carregarAuditoria({ anexar = false } = {}) {
  if (carregandoAuditoria) return
  carregandoAuditoria = true
  botoesAtualizarAuditoria.forEach(botao => {
    botao.disabled = true
    botao.setAttribute('aria-busy', 'true')
  })
  if (botaoMaisAuditoria) botaoMaisAuditoria.disabled = true
  try {
    const offset = anexar ? offsetAuditoria : 0
    const url = new URL(listaAuditoria.dataset.url, window.location.href)
    url.searchParams.set('offset', String(offset))
    url.searchParams.set('limite', '100')
    if (filtroMesAuditoria?.value) url.searchParams.set('mes', filtroMesAuditoria.value)
    if (filtroUsuarioAuditoria?.value) url.searchParams.set('usuario', filtroUsuarioAuditoria.value)
    const resposta = await fetch(url, {
      credentials: 'same-origin', headers: { Accept: 'application/json' },
    })
    const dados = await resposta.json()
    if (!resposta.ok) throw new Error(dados.erro || 'Não foi possível carregar as movimentações.')
    atualizarOpcoesUsuariosAuditoria(dados.usuarios || [])
    if (!anexar) listaAuditoria.replaceChildren()
    totalAuditoria.textContent = `${dados.total} ${dados.total === 1 ? 'registro' : 'registros'}`
    if (!dados.registros.length && !anexar) {
      const vazio = document.createElement('div')
      vazio.className = 'audit-empty'
      vazio.append(criarTextoAuditoria('span', 'audit-empty-icon', '◷'))
      vazio.append(criarTextoAuditoria('strong', '', 'Nenhuma movimentação por enquanto'))
      vazio.append(criarTextoAuditoria('span', '', 'As próximas ações registradas no sistema aparecerão aqui.'))
      listaAuditoria.append(vazio)
    } else {
      dados.registros.forEach(registro => listaAuditoria.append(criarCartaoAuditoria(registro)))
    }
    offsetAuditoria = dados.proximo_offset
    controlePaginacaoAuditoria.hidden = !dados.tem_mais
  } catch (erro) {
    if (!anexar) {
      listaAuditoria.replaceChildren()
      const aviso = document.createElement('div')
      aviso.className = 'audit-empty'
      aviso.append(criarTextoAuditoria('strong', '', 'Não foi possível carregar o histórico'))
      aviso.append(criarTextoAuditoria('span', '', erro.message))
      listaAuditoria.append(aviso)
    } else {
      mostrarMensagemAuditoria(erro.message)
    }
  } finally {
    carregandoAuditoria = false
    botoesAtualizarAuditoria.forEach(botao => {
      botao.disabled = false
      botao.removeAttribute('aria-busy')
    })
    if (botaoMaisAuditoria) botaoMaisAuditoria.disabled = false
    if (atualizarAuditoriaPendente) {
      atualizarAuditoriaPendente = false
      carregarAuditoria()
    }
  }
}

function atualizarOpcoesUsuariosAuditoria(usuarios) {
  if (!filtroUsuarioAuditoria) return
  const loginSelecionado = filtroUsuarioAuditoria.value
  filtroUsuarioAuditoria.replaceChildren()
  const todos = document.createElement('option')
  todos.value = ''
  todos.textContent = 'Todos os usuários'
  filtroUsuarioAuditoria.append(todos)
  usuarios.forEach(usuario => {
    const opcao = document.createElement('option')
    opcao.value = usuario.login
    opcao.textContent = `${usuario.nome} (@${usuario.login})`
    filtroUsuarioAuditoria.append(opcao)
  })
  filtroUsuarioAuditoria.value = loginSelecionado
}

function criarCartaoAuditoria(registro) {
  const cartao = document.createElement('article')
  cartao.className = 'audit-card'
  const data = new Date(registro.data_hora)
  const colunaData = document.createElement('time')
  colunaData.className = 'audit-date'
  colunaData.dateTime = registro.data_hora
  colunaData.append(criarTextoAuditoria('span', 'audit-date-day', data.toLocaleDateString('pt-BR', { day: '2-digit', month: 'short', year: 'numeric' })))
  colunaData.append(criarTextoAuditoria('span', 'audit-date-time', data.toLocaleTimeString('pt-BR', { hour: '2-digit', minute: '2-digit' })))

  const conteudo = document.createElement('div')
  conteudo.className = 'audit-main'
  const cabecalho = document.createElement('div')
  cabecalho.className = 'audit-card-head'
  const ehVenda = registro.acao === 'venda_criada'
  const ehTroca = registro.acao === 'troca_registrada'
  cabecalho.append(criarTextoAuditoria('span', `audit-badge${ehVenda || ehTroca ? ' audit-badge--sale' : ''}`, rotuloAcaoAuditoria(registro.acao)))
  if (registro.entidade_id) cabecalho.append(criarTextoAuditoria('span', 'row-sub', `Registro #${registro.entidade_id}`))

  const ator = document.createElement('div')
  ator.className = 'audit-actor'
  const iniciais = String(registro.usuario || registro.login || '?').trim().slice(0, 1).toLocaleUpperCase('pt-BR')
  ator.append(criarTextoAuditoria('span', 'audit-avatar', iniciais))
  const nomeAtor = document.createElement('span')
  nomeAtor.append(document.createTextNode('Por '), criarTextoAuditoria('strong', '', registro.usuario || 'Sistema'))
  nomeAtor.append(document.createTextNode(` · @${registro.login || 'sistema'}`))
  ator.append(nomeAtor)
  conteudo.append(cabecalho, criarTextoAuditoria('p', 'audit-description', registro.descricao), ator)

  const detalhes = detalhesAuditoria(registro)
  if (detalhes.length) {
    const listaDetalhes = document.createElement('div')
    listaDetalhes.className = 'audit-details'
    detalhes.forEach(item => listaDetalhes.append(criarTextoAuditoria('span', 'audit-detail', item)))
    conteudo.append(listaDetalhes)
  }
  cartao.append(colunaData, conteudo)
  return cartao
}

function mostrarMensagemAuditoria(mensagem) {
  const aviso = document.createElement('div')
  aviso.className = 'audit-empty'
  aviso.append(criarTextoAuditoria('span', '', mensagem))
  listaAuditoria.append(aviso)
}

function criarTextoAuditoria(tag, classe, texto) {
  const elemento = document.createElement(tag)
  if (classe) elemento.className = classe
  elemento.textContent = texto
  return elemento
}

function rotuloAcaoAuditoria(acao) {
  const rotulos = {
    venda_criada: 'Venda registrada',
    usuario_criado: 'Usuário cadastrado',
    usuario_atualizado: 'Perfil atualizado',
    usuario_excluido: 'Usuário excluído',
    troca_registrada: 'Troca registrada',
    acesso_pagina: 'Acesso à página',
    movimentacao_registrada: 'Movimentação registrada',
  }
  return rotulos[acao] || String(acao || 'Movimentação').replaceAll('_', ' ')
}

function detalhesAuditoria(registro) {
  const dados = registro.detalhes || {}
  const itens = []
  if (dados.valor_total !== undefined) {
    itens.push(`Total: ${Number(dados.valor_total).toLocaleString('pt-BR', { style: 'currency', currency: 'BRL' })}`)
  }
  if (dados.forma_pagamento) itens.push(`Pagamento: ${dados.forma_pagamento}`)
  if (dados.quantidade_itens !== undefined) itens.push(`${dados.quantidade_itens} ${Number(dados.quantidade_itens) === 1 ? 'item' : 'itens'}`)
  if (dados.cliente) itens.push(`Cliente: ${dados.cliente}`)
  if (dados.produto_devolvido) itens.push(`Devolvido: ${dados.produto_devolvido}`)
  if (dados.produto_entregue) itens.push(`Entregue: ${dados.produto_entregue}`)
  if (dados.credito_gerado && Number(dados.credito_gerado) > 0) itens.push(`Crédito gerado: ${Number(dados.credito_gerado).toLocaleString('pt-BR', { style: 'currency', currency: 'BRL' })}`)
  if (dados.credito_utilizado && Number(dados.credito_utilizado) > 0) itens.push(`Crédito usado: ${Number(dados.credito_utilizado).toLocaleString('pt-BR', { style: 'currency', currency: 'BRL' })}`)
  if (dados.valor_pago && Number(dados.valor_pago) > 0) itens.push(`Pago: ${Number(dados.valor_pago).toLocaleString('pt-BR', { style: 'currency', currency: 'BRL' })}`)
  if (dados.perfil) itens.push(`Perfil: ${dados.perfil === 'administrador' ? 'Administrador' : 'Funcionário'}`)
  if (dados.ativo !== undefined) itens.push(`Acesso: ${dados.ativo ? 'Ativo' : 'Inativo'}`)
  if (dados.senha_alterada) itens.push('Senha alterada')
  return itens
}

// Busca os perfis de usuário já persistidos para preencher a lista e os totais.
async function carregarUsuarios() {
  try {
    const resposta = await fetch(listaUsuarios.dataset.url, {
      credentials: 'same-origin',
      headers: { Accept: 'application/json' },
    })
    const dados = await resposta.json()

    if (!resposta.ok) {
      throw new Error(dados.erro || 'Não foi possível carregar os usuários.')
    }

    usuariosCarregados = dados.usuarios
    desenharUsuarios(usuariosCarregados)
  } catch (erro) {
    listaUsuarios.replaceChildren()
    const aviso = document.createElement('p')
    aviso.className = 'card users-empty'
    aviso.textContent = erro.message
    listaUsuarios.append(aviso)
  }
}

// Mostra apenas o login na lista; os outros dados ficam no painel recolhido.
function desenharUsuarios(usuarios) {
  listaUsuarios.replaceChildren()
  document.querySelector('[data-total-usuarios]').textContent = usuarios.length
  document.querySelector('[data-total-administradores]').textContent =
    usuarios.filter(usuario => usuario.perfil === 'administrador').length

  if (!usuarios.length) {
    const aviso = document.createElement('p')
    aviso.className = 'card users-empty'
    aviso.textContent = 'Nenhum usuário cadastrado.'
    listaUsuarios.append(aviso)
    return
  }

  usuarios.forEach(usuario => {
    const cartao = document.createElement('article')
    cartao.className = 'card user-card'

    const botao = document.createElement('button')
    botao.type = 'button'
    botao.className = 'user-profile-trigger'
    botao.dataset.toggleUsuario = String(usuario.id)
    botao.setAttribute('aria-expanded', 'false')

    const login = document.createElement('span')
    login.className = 'row-title'
    login.textContent = usuario.login

    const seta = document.createElement('span')
    seta.className = 'chevron'
    seta.textContent = '›'

    botao.append(login, seta)

    const detalhes = document.createElement('div')
    detalhes.className = 'user-profile-details'
    detalhes.hidden = true
    detalhes.append(
      criarLinhaDetalhe('Login', usuario.login),
      criarLinhaDetalhe('Nome', usuario.nome),
      criarLinhaDetalhe('E-mail', usuario.email || 'Não informado'),
      criarLinhaDetalhe('Perfil', usuario.perfil === 'administrador' ? 'Administrador' : 'Funcionário'),
      criarLinhaDetalhe('Status', usuario.ativo ? 'Ativo' : 'Inativo'),
    )

    const botaoEditar = document.createElement('button')
    botaoEditar.type = 'button'
    botaoEditar.className = 'button button--small'
    botaoEditar.dataset.editarUsuario = String(usuario.id)
    botaoEditar.textContent = 'Editar perfil'
    detalhes.append(botaoEditar)

    const loginAtual = document.querySelector('[data-login-perfil]')?.dataset.loginPerfil
    const botaoExcluirPerfil = document.createElement('button')
    botaoExcluirPerfil.type = 'button'
    botaoExcluirPerfil.className = 'button button--danger'
    botaoExcluirPerfil.dataset.excluirPerfilUsuario = String(usuario.id)
    botaoExcluirPerfil.textContent = 'Excluir perfil'
    botaoExcluirPerfil.disabled = usuario.login === loginAtual
    if (botaoExcluirPerfil.disabled) botaoExcluirPerfil.title = 'Não é possível excluir a conta conectada.'
    detalhes.append(botaoExcluirPerfil)

    cartao.append(botao, detalhes)
    listaUsuarios.append(cartao)
  })
}

// Organiza cada dado em uma linha com o rótulo pedido pela administradora.
function criarLinhaDetalhe(rotulo, valor) {
  const linha = document.createElement('div')
  linha.className = 'user-detail-row'
  const nomeCampo = document.createElement('span')
  nomeCampo.className = 'user-detail-label'
  nomeCampo.textContent = `${rotulo}:`
  const valorCampo = document.createElement('span')
  valorCampo.className = 'user-detail-value'
  valorCampo.textContent = valor
  linha.append(nomeCampo, valorCampo)
  return linha
}

// Abre um formulário limpo; senha é obrigatória somente ao criar uma conta.
function abrirCadastroUsuario() {
  formularioUsuario.reset()
  delete formularioUsuario.dataset.userId
  tituloFormularioUsuario.textContent = 'Novo usuário'
  formularioUsuario.querySelector('[data-nova-senha]').required = true
  formularioUsuario.elements.login.disabled = false
  botaoExcluirUsuario.hidden = true
  formularioUsuario.hidden = false
  formularioUsuario.scrollIntoView({ behavior: 'smooth', block: 'start' })
  formularioUsuario.elements.nome.focus()
}

// Abre os detalhes ao clicar no cartão ou leva ao formulário ao escolher editar.
function interagirComUsuario(evento) {
  const botaoExcluirPerfil = evento.target.closest('[data-excluir-perfil-usuario]')
  if (botaoExcluirPerfil) {
    excluirUsuario(botaoExcluirPerfil.dataset.excluirPerfilUsuario)
    return
  }

  const botao = evento.target.closest('[data-editar-usuario]')
  if (botao) {
    abrirEdicaoUsuario(botao.dataset.editarUsuario)
    return
  }

  const acionador = evento.target.closest('[data-toggle-usuario]')
  if (!acionador) return

  const detalhes = acionador.parentElement.querySelector('.user-profile-details')
  detalhes.hidden = !detalhes.hidden
  acionador.setAttribute('aria-expanded', String(!detalhes.hidden))
}

// Preenche o formulário de edição com os dados do perfil escolhido.
function abrirEdicaoUsuario(idUsuario) {

  const usuario = usuariosCarregados.find(item => String(item.id) === String(idUsuario))
  if (!usuario) return

  formularioUsuario.reset()
  formularioUsuario.dataset.userId = usuario.id
  formularioUsuario.elements.login.value = usuario.login
  formularioUsuario.elements.login.disabled = false
  formularioUsuario.elements.nome.value = usuario.nome
  formularioUsuario.elements.email.value = usuario.email
  formularioUsuario.elements.perfil.value = usuario.perfil
  formularioUsuario.elements.ativo.value = usuario.ativo ? 'sim' : 'nao'
  formularioUsuario.querySelector('[data-nova-senha]').required = false
  tituloFormularioUsuario.textContent = `Editar perfil: ${usuario.nome}`
  const loginAtual = document.querySelector('[data-login-perfil]')?.dataset.loginPerfil
  botaoExcluirUsuario.hidden = false
  botaoExcluirUsuario.disabled = usuario.login === loginAtual
  botaoExcluirUsuario.title = botaoExcluirUsuario.disabled
    ? 'Não é possível excluir a conta conectada.'
    : ''
  formularioUsuario.hidden = false
  formularioUsuario.scrollIntoView({ behavior: 'smooth', block: 'start' })
}

// Envia novos perfis por POST e salva alterações dos existentes por PATCH.
async function salvarUsuario(evento) {
  evento.preventDefault()

  const idUsuario = formularioUsuario.dataset.userId
  const urlBase = listaUsuarios.dataset.url
  const dadosUsuario = {
    login: formularioUsuario.elements.login.value,
    nome: formularioUsuario.elements.nome.value,
    email: formularioUsuario.elements.email.value,
    perfil: formularioUsuario.elements.perfil.value,
    ativo: formularioUsuario.elements.ativo.value,
    novaSenha: formularioUsuario.elements.novaSenha.value,
    confirmarSenha: formularioUsuario.elements.confirmarSenha.value,
  }
  const botaoEnviar = formularioUsuario.querySelector('[type="submit"]')

  botaoEnviar.disabled = true
  mostrarMensagemUsuario(idUsuario ? 'Salvando alterações…' : 'Salvando usuário…', 'info')

  try {
    const resposta = await fetch(idUsuario ? `${urlBase}${idUsuario}/` : urlBase, {
      method: idUsuario ? 'PATCH' : 'POST',
      credentials: 'same-origin',
      headers: {
        Accept: 'application/json',
        'Content-Type': 'application/json',
        'X-CSRFToken': formularioUsuario.querySelector('[name="csrfmiddlewaretoken"]').value,
      },
      body: JSON.stringify(dadosUsuario),
    })
    const dados = await resposta.json()

    if (!resposta.ok) {
      const erros = dados.erros
        ? Object.values(dados.erros).flat().join(' ')
        : dados.erro
      throw new Error(erros || 'Não foi possível salvar o perfil.')
    }

    fecharFormularioUsuario()
    await carregarUsuarios()

    mostrarMensagemUsuario('Perfil salvo com sucesso.', 'sucesso')
  } catch (erro) {
    mostrarMensagemUsuario(erro.message, 'erro')
  } finally {
    botaoEnviar.disabled = false
  }
}

// Exclui somente após confirmação e envia a operação protegida ao backend.
async function excluirUsuario(idSelecionado = formularioUsuario.dataset.userId) {
  const idUsuario = idSelecionado
  const usuario = usuariosCarregados.find(item => String(item.id) === String(idUsuario))
  if (!usuario) return

  const confirmar = window.confirm(`Deseja excluir o usuário "${usuario.login}"? Esta ação não pode ser desfeita.`)
  if (!confirmar) return

  botaoExcluirUsuario.disabled = true

  try {
    const resposta = await fetch(`${listaUsuarios.dataset.url}${idUsuario}/`, {
      method: 'DELETE',
      credentials: 'same-origin',
      headers: {
        Accept: 'application/json',
        'X-CSRFToken': formularioUsuario.querySelector('[name="csrfmiddlewaretoken"]').value,
      },
    })
    const dados = await resposta.json()

    if (!resposta.ok) {
      throw new Error(dados.erro || 'Não foi possível excluir este usuário.')
    }

    fecharFormularioUsuario()
    await carregarUsuarios()
    mostrarMensagemUsuario(`Usuário "${dados.login}" excluído.`, 'sucesso')
  } catch (erro) {
    mostrarMensagemUsuario(erro.message, 'erro')
  } finally {
    botaoExcluirUsuario.disabled = false
  }
}
// Esconde e limpa o formulário após cancelar ou salvar.
function fecharFormularioUsuario() {
  formularioUsuario.reset()
  delete formularioUsuario.dataset.userId
  formularioUsuario.hidden = true
  formularioUsuario.querySelector('[data-nova-senha]').required = false
  botaoExcluirUsuario.hidden = true
}

// Exibe o resultado das operações sem recarregar a página.
function mostrarMensagemUsuario(mensagem, tipo) {
  if (!mensagemUsuario) return
  mensagemUsuario.textContent = mensagem
  mensagemUsuario.dataset.tipo = tipo
  mensagemUsuario.hidden = false
}
