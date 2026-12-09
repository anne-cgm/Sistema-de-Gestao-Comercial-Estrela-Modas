import { iniciarTela } from "./shared.js"

const LIMITE_ITENS = 12
const moeda = new Intl.NumberFormat("pt-BR", { style: "currency", currency: "BRL" })

export function formatarMoeda(valor) {
  return moeda.format(Number(valor) || 0)
}

// Desconto em reais, igual ao campo desconto_aplicado do VendaForm
export function calcularTotalVenda(itensVenda, descontoEmReais = 0) {
  const subtotal = itensVenda.reduce(
    (total, item) => total + (Number(item.precoVenda) || 0) * (Number(item.quantidade) || 0),
    0,
  )
  const desconto = Math.min(Math.max(Number(descontoEmReais) || 0, 0), subtotal)
  return Number((subtotal - desconto).toFixed(2))
}

export default function iniciarNovaVenda() {
  // "venda" é o valor do data-tab do link no menu
  iniciarTela("venda")

  const form = document.querySelector("[data-form-venda]")
  if (!form) return

  iniciarCampoCliente(form)
  iniciarPopupProduto()

  // Cada item: { produtoId, nome, preco, quantidade }
  const itens = []

  const listaEl = form.querySelector("[data-lista-itens]")
  const vazioEl = form.querySelector("[data-vazio]")
  const hiddenEl = form.querySelector("[data-hidden]")
  const botaoAbrirPopup = form.querySelector("[data-abrir-popup]")
  const formaInput = form.querySelector("[data-forma-input]")
  const botoesForma = form.querySelectorAll("[data-forma]")

  const popup = document.querySelector("[data-popup-produto]")

  // Cria os campos do formset (prefixo "itens") que a view espera
  function sincronizarFormulario() {
    hiddenEl.replaceChildren()

    const campo = (nome, valor) => {
      const input = document.createElement("input")
      input.type = "hidden"
      input.name = nome
      input.value = valor
      hiddenEl.append(input)
    }

    campo("itens-TOTAL_FORMS", itens.length)
    campo("itens-INITIAL_FORMS", 0)
    campo("itens-MIN_NUM_FORMS", 0)
    campo("itens-MAX_NUM_FORMS", LIMITE_ITENS)
    itens.forEach((item, indice) => {
      campo(`itens-${indice}-produto`, item.produtoId)
      campo(`itens-${indice}-quantidade`, item.quantidade)
    })
  }

  function renderizarLista() {
    listaEl.replaceChildren()

    itens.forEach((item, indice) => {
      const li = document.createElement("li")
      li.className = "item"

      const info = document.createElement("div")
      info.className = "item-info"
      const nome = document.createElement("strong")
      nome.textContent = item.nome // textContent evita injeção de HTML
      const detalhe = document.createElement("span")
      detalhe.textContent = `${item.quantidade}x`
      info.append(nome, detalhe)

      const valor = document.createElement("div")
      valor.className = "item-valor"
      valor.textContent = formatarMoeda(item.preco * item.quantidade)

      const remover = document.createElement("button")
      remover.type = "button"
      remover.className = "item-remover"
      remover.dataset.removerItem = indice
      remover.setAttribute("aria-label", `Remover ${item.nome}`)
      remover.textContent = "×"

      li.append(info, valor, remover)
      listaEl.append(li)
    })

    vazioEl.hidden = itens.length > 0
  }

  // Desconto de 5% só quando o checkbox estiver marcado, igual ao servidor
  const DESCONTO_PERCENTUAL = 0.05
  const descontoCheckbox = form.querySelector('[name="aplicar_desconto"]')
  const campoDescontoReais = form.querySelector('[name="desconto_valor"]')

  function atualizarResumo() {
    const subtotal = itens.reduce((soma, item) => soma + item.preco * item.quantidade, 0)
    const aplicarPercentual = Boolean(descontoCheckbox?.checked)

    let desconto = 0
    if (aplicarPercentual) {
      desconto = Math.round(subtotal * DESCONTO_PERCENTUAL * 100) / 100
    } else if (campoDescontoReais) {
      const valorDigitado = Number(String(campoDescontoReais.value).replace(",", ".")) || 0
      desconto = Math.min(Math.max(valorDigitado, 0), subtotal)
    }

    const total = Math.max(subtotal - desconto, 0)
    form.querySelector("[data-subtotal]").textContent = formatarMoeda(subtotal)
    form.querySelector("[data-desconto]").textContent = formatarMoeda(desconto)
    form.querySelector("[data-valor-total]").textContent = formatarMoeda(total)
    // Nenhum pagamento foi registrado ainda, então o restante é o total
    form.querySelector("[data-restante]").textContent = formatarMoeda(total)
    botaoAbrirPopup.disabled = itens.length >= LIMITE_ITENS
  }

  function atualizarTudo() {
    atualizarResumo()
    renderizarLista()
    sincronizarFormulario()
  }

  // Se o produto já estiver na lista, soma a quantidade e salva na sessão do Django
  function adicionarItem(novo, salvarNaSessao = true) {
    const existente = itens.find((item) => item.produtoId === novo.produtoId)
    if (existente) {
      existente.quantidade += novo.quantidade
    } else {
      if (itens.length >= LIMITE_ITENS) return
      itens.push({ ...novo })
    }

    if (salvarNaSessao && novo.produtoId) {
      fetch(`${window.location.pathname}?produto=${novo.produtoId}&qtd=${novo.quantidade}`, {
        credentials: "same-origin",
        headers: { "X-Requested-With": "XMLHttpRequest" },
      }).catch(() => {})
    }

    atualizarTudo()
  }

  function removerItem(indice) {
    const removido = itens[indice]
    if (removido?.produtoId) {
      fetch(`${window.location.pathname}?remover=${removido.produtoId}`, {
        credentials: "same-origin",
        headers: { "X-Requested-With": "XMLHttpRequest" },
      }).catch(() => {})
    }
    itens.splice(indice, 1)
    atualizarTudo()
  }

  function sincronizarBotoesForma() {
    botoesForma.forEach((botao) => {
      botao.setAttribute("aria-pressed", String(botao.dataset.forma === formaInput.value))
    })
  }

  function selecionarForma(valor) {
    formaInput.value = valor
    sincronizarBotoesForma()
  }

  // Eventos do formulário
  form.addEventListener("input", atualizarResumo)
  form.addEventListener("change", atualizarResumo)

  form.addEventListener("click", (evento) => {
    const remover = evento.target.closest("[data-remover-item]")
    if (remover) {
      removerItem(Number(remover.dataset.removerItem))
      return
    }
    const forma = evento.target.closest("[data-forma]")
    if (forma) selecionarForma(forma.dataset.forma)
  })

  botaoAbrirPopup?.addEventListener("click", () => popup?.showModal())

  popup?.querySelectorAll("[data-fechar-popup]").forEach((botao) => {
    botao.addEventListener("click", () => popup.close())
  })

  document.addEventListener("venda:adicionar-item", (evento) => adicionarItem(evento.detail, true))

  // Carrega eventuais itens salvos na sessão (passa false para não duplicar no servidor)
  const itensIniciaisEl = document.getElementById("itens-iniciais-venda")
  if (itensIniciaisEl) {
    try {
      const iniciais = JSON.parse(itensIniciaisEl.textContent || "[]")
      iniciais.forEach((item) => adicionarItem(item, false))
    } catch {
      // ignora caso não haja JSON válido
    }
  }

  // Estado inicial
  selecionarForma(formaInput.value || "pix")
  atualizarTudo()
}

// Campo de cliente: pesquisa no servidor enquanto o usuário digita
function iniciarCampoCliente(form) {
  const campo = form.querySelector("[data-cliente]")
  if (!campo) return

  const busca = campo.querySelector("[data-cliente-busca]")
  const lista = campo.querySelector("[data-cliente-lista]")
  const valorId = campo.querySelector("[data-cliente-id]")
  const url = campo.dataset.url
  const padrao = { id: "", nome: "Consumidor não identificado" }

  let nomeEscolhido = busca.value.trim() || padrao.nome
  let temporizador = null
  let controle = null

  function desenhar(resultados) {
    lista.replaceChildren()
    ;[padrao, ...resultados].forEach((cliente) => {
      const item = document.createElement("li")
      item.className = "cliente-opcao"
      item.setAttribute("role", "option")
      item.dataset.id = cliente.id
      item.textContent = cliente.nome // textContent evita injeção de HTML
      item.setAttribute("aria-selected", String(String(cliente.id) === valorId.value))
      lista.append(item)
    })
  }

  function abrir() {
    lista.hidden = false
    busca.setAttribute("aria-expanded", "true")
  }

  function fechar() {
    lista.hidden = true
    busca.setAttribute("aria-expanded", "false")
    busca.value = nomeEscolhido // sem escolha nova, volta ao cliente anterior
  }

  function selecionar(item) {
    valorId.value = item.dataset.id
    nomeEscolhido = item.textContent
    fechar()
  }

  async function buscar(termo) {
    controle?.abort() // cancela a busca anterior
    controle = new AbortController()
    try {
      const resposta = await fetch(`${url}?q=${encodeURIComponent(termo)}`, {
        credentials: "same-origin",
        headers: { Accept: "application/json" },
        signal: controle.signal,
      })
      if (!resposta.ok) return
      const dados = await resposta.json()
      desenhar(dados.resultados)
      abrir()
    } catch (erro) {
      if (erro.name !== "AbortError") {
        desenhar([])
        abrir()
      }
    }
  }

  busca.addEventListener("focus", () => {
    busca.select()
    buscar("") // ao abrir, mostra os primeiros clientes
  })

  // Espera 250 ms depois da última tecla antes de consultar o servidor
  busca.addEventListener("input", () => {
    clearTimeout(temporizador)
    temporizador = setTimeout(() => buscar(busca.value.trim()), 250)
  })

  busca.addEventListener("keydown", (evento) => {
    if (evento.key === "Enter") {
      evento.preventDefault() // não envia o formulário
      const primeiro = lista.querySelector("[data-id]")
      if (primeiro && !lista.hidden) selecionar(primeiro)
    } else if (evento.key === "Escape") {
      fechar()
    }
  })

  // Mantém o foco no campo ao clicar na lista
  lista.addEventListener("pointerdown", (evento) => evento.preventDefault())

  lista.addEventListener("click", (evento) => {
    const item = evento.target.closest("[data-id]")
    if (item) selecionar(item)
  })

  busca.addEventListener("blur", fechar)

  // Estado inicial: se a página voltou com erro, o nome já aparece
  busca.value = nomeEscolhido
}

// Popup de adicionar produto: pesquisa por nome ou código e envia o item para a venda
function iniciarPopupProduto() {
  const popup = document.querySelector("[data-popup-produto]")
  if (!popup) return

  const url = popup.dataset.url
  const busca = popup.querySelector("[data-produto-busca]")
  const lista = popup.querySelector("[data-produto-lista]")
  const erroEl = popup.querySelector("[data-produto-erro]")
  const escolhido = popup.querySelector("[data-produto-escolhido]")
  const nomeEl = popup.querySelector("[data-produto-nome]")
  const infoEl = popup.querySelector("[data-produto-info]")
  const quantidadeEl = popup.querySelector("[data-produto-quantidade]")
  const confirmar = popup.querySelector("[data-confirmar-produto]")

  let produtoAtual = null
  let temporizador = null
  let controle = null

  function mostrarErro(mensagem) {
    erroEl.textContent = mensagem
    erroEl.hidden = false
  }

  function limpar() {
    busca.value = ""
    lista.hidden = true
    lista.replaceChildren()
    escolhido.hidden = true
    erroEl.hidden = true
    produtoAtual = null
  }

  function selecionar(produto) {
    produtoAtual = produto
    nomeEl.textContent = produto.nome
    infoEl.textContent = `${produto.sku} · ${formatarMoeda(produto.preco)} · ${produto.estoque} em estoque`
    quantidadeEl.max = produto.estoque
    quantidadeEl.value = 1
    erroEl.hidden = true
    escolhido.hidden = false
    lista.hidden = true
    quantidadeEl.focus()
  }

  function desenhar(produtos) {
    lista.replaceChildren()

    if (produtos.length === 0) {
      const vazio = document.createElement("li")
      vazio.className = "produto-vazio"
      vazio.textContent = "Nenhum produto encontrado."
      lista.append(vazio)
    }

    produtos.forEach((produto) => {
      const item = document.createElement("li")
      item.className = "produto-opcao"

      const nome = document.createElement("strong")
      nome.textContent = produto.nome // textContent evita injeção de HTML

      const detalhe = document.createElement("span")
      detalhe.textContent = `${produto.sku} · ${formatarMoeda(produto.preco)} · ${produto.estoque} em estoque`

      item.append(nome, detalhe)
      item.addEventListener("click", () => selecionar(produto))
      lista.append(item)
    })

    lista.hidden = false
  }

  // Consulta o servidor para o termo informado.
  // Devolve a lista do termo, ou null se a busca foi cancelada ou falhou.
  async function buscar(termo) {
    controle?.abort() // cancela a busca anterior
    controle = new AbortController()
    try {
      const resposta = await fetch(`${url}?q=${encodeURIComponent(termo)}`, {
        credentials: "same-origin",
        headers: { Accept: "application/json" },
        signal: controle.signal,
      })
      if (!resposta.ok) {
        mostrarErro("Não foi possível buscar produtos.")
        return null
      }
      const dados = await resposta.json()
      return dados.resultados
    } catch (erro) {
      if (erro.name !== "AbortError") mostrarErro("Não foi possível buscar produtos.")
      return null
    }
  }

  // Pesquisa enquanto o usuário digita e mostra a lista
  async function pesquisar(termo) {
    const encontrados = await buscar(termo)
    if (encontrados === null) return
    desenhar(encontrados)
  }

  // Ao focar no campo, mostra os primeiros produtos
  busca.addEventListener("focus", () => pesquisar(busca.value.trim()))

  busca.addEventListener("input", () => {
    escolhido.hidden = true
    produtoAtual = null
    clearTimeout(temporizador)
    temporizador = setTimeout(() => pesquisar(busca.value.trim()), 250)
  })

  // Enter busca o termo digitado agora, sem usar a lista anterior
  busca.addEventListener("keydown", async (evento) => {
    if (evento.key !== "Enter") return
    evento.preventDefault()
    clearTimeout(temporizador)

    const termo = busca.value.trim()
    if (!termo) return

    const encontrados = await buscar(termo)
    if (encontrados === null) return
    desenhar(encontrados)

    // Só escolhe sozinho se o código bater exatamente ou se houver um único resultado
    const termoMinusculo = termo.toLowerCase()
    const exato = encontrados.find((produto) => produto.sku.toLowerCase() === termoMinusculo)
    if (exato) {
      selecionar(exato)
    } else if (encontrados.length === 1) {
      selecionar(encontrados[0])
    }
    // Com vários resultados e sem código exato, a lista fica aberta para o usuário escolher
  })

  confirmar.addEventListener("click", () => {
    if (!produtoAtual) return
    const quantidade = Number(quantidadeEl.value)
    if (!Number.isInteger(quantidade) || quantidade < 1) {
      mostrarErro("Informe uma quantidade válida.")
      return
    }
    if (quantidade > produtoAtual.estoque) {
      mostrarErro(`Só há ${produtoAtual.estoque} unidade(s) em estoque.`)
      return
    }
    document.dispatchEvent(new CustomEvent("venda:adicionar-item", {
      detail: {
        produtoId: produtoAtual.id,
        nome: produtoAtual.nome,
        preco: produtoAtual.preco,
        quantidade,
      },
    }))
    popup.close()
  })

  // Ao fechar pelo ×, pelo Esc ou pelo botão, limpa o popup para a próxima vez
  popup.addEventListener("close", limpar)
}

if (typeof document !== "undefined") iniciarNovaVenda()