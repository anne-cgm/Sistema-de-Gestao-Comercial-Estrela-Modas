import { iniciarTela } from "./shared.js"

export function formatarMoeda(valor) {
  return Number(valor || 0).toLocaleString("pt-BR", {
    style: "currency",
    currency: "BRL",
  })
}

export function calcularTotalVenda(itensVenda, descontoAplicado = 0) {
  const subtotal = itensVenda.reduce(
    (total, item) =>
      total +
      (Number(item.precoVenda) || 0) * (Number(item.quantidade) || 0),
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
    const valorDigitado = Number(String(campoDescontoReais.value).replace(',', '.')) || 0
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

  // Se o produto já estiver na lista, soma a quantidade em vez de duplicar
  function adicionarItem(novo) {
    const existente = itens.find((item) => item.produtoId === novo.produtoId)
    if (existente) {
      existente.quantidade += novo.quantidade
    } else {
      if (itens.length >= LIMITE_ITENS) return
      itens.push({ ...novo })
    }
    atualizarTudo()
  }

  function removerItem(indice) {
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

  // O popup de produto dispara este evento ao confirmar:
  // document.dispatchEvent(new CustomEvent("venda:adicionar-item", {
  //   detail: { produtoId, nome, preco, quantidade }
  // }))
  document.addEventListener("venda:adicionar-item", (evento) => adicionarItem(evento.detail))

  // Estado inicial
  selecionarForma(formaInput.value || "pix")
  atualizarTudo()
}

function atualizarTotal() {
  let subtotal = 0

  document.querySelectorAll("[data-produto-venda]").forEach((seletor) => {
    const opcao = seletor.selectedOptions[0]
    if (!opcao || !opcao.value) return

    const preco = Number(opcao.dataset.precoVenda || 0)
    const nomeQuantidade = seletor.name.replace("produto", "quantidade")
    const quantidade = Number(
      document.querySelector(`[name="${nomeQuantidade}"]`)?.value || 0,
    )
    subtotal += preco * quantidade
  })

  const desconto = Number(
    document.querySelector('[name="desconto_aplicado"]')?.value || 0,
  )
  const total = Math.max(subtotal - desconto, 0)
  const elementoTotal = document.querySelector("[data-valor-total]")
  if (elementoTotal) elementoTotal.textContent = formatarMoeda(total)
}

export default function iniciarNovaVenda() {
  iniciarTela("nova-venda")

  const formulario = document.querySelector("[data-form-venda]")
  formulario?.addEventListener("input", atualizarTotal)
  formulario?.addEventListener("change", atualizarTotal)
  atualizarTotal()
}

if (typeof document !== "undefined") iniciarNovaVenda()
