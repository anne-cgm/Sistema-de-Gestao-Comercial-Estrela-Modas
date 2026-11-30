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

  // Cada item: { produtoId, nome, preco, quantidade }
  const itens = []

  const listaEl = form.querySelector("[data-lista-itens]")
  const vazioEl = form.querySelector("[data-vazio]")
  const hiddenEl = form.querySelector("[data-hidden]")
  const botaoAbrirPopup = form.querySelector("[data-abrir-popup]")
  const descontoEl = form.querySelector('[name="desconto_aplicado"]')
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

  function atualizarResumo() {
    const subtotal = itens.reduce((soma, item) => soma + item.preco * item.quantidade, 0)
    const desconto = Math.min(Math.max(Number(descontoEl.value) || 0, 0), subtotal)
    const total = subtotal - desconto

    form.querySelector("[data-subtotal]").textContent = formatarMoeda(subtotal)
    form.querySelector("[data-desconto]").textContent = formatarMoeda(desconto)
    form.querySelector("[data-valor-total]").textContent = formatarMoeda(total)
    // Nenhum pagamento foi registrado ainda, então o restante é o total
    form.querySelector("[data-restante]").textContent = formatarMoeda(total)

    botaoAbrirPopup.disabled = itens.length >= LIMITE_ITENS
  }

  function atualizarTudo() {
    renderizarLista()
    sincronizarFormulario()
    atualizarResumo()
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

  // O popup de produto (próxima etapa) deve disparar este evento ao confirmar:
  // document.dispatchEvent(new CustomEvent("venda:adicionar-item", {
  //   detail: { produtoId, nome, preco, quantidade }
  // }))
  document.addEventListener("venda:adicionar-item", (evento) => adicionarItem(evento.detail))

  // Estado inicial
  selecionarForma(formaInput.value || "pix")
  atualizarTudo()
}

if (typeof document !== "undefined") iniciarNovaVenda()