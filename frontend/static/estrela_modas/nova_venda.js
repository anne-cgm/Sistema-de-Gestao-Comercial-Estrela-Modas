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
  const desconto = Math.min(
    Math.max(Number(descontoAplicado) || 0, 0),
    subtotal,
  )
  return Number((subtotal - desconto).toFixed(2))
}

function atualizarTotal() {
  const itensVenda = []

  document.querySelectorAll("[data-produto-venda]").forEach((seletor) => {
    const opcao = seletor.selectedOptions[0]
    if (!opcao || !opcao.value) return

    const preco = Number(opcao.dataset.precoVenda || 0)
    const nomeQuantidade = seletor.name.replace("produto", "quantidade")
    const quantidade = Number(
      document.querySelector(`[name="${nomeQuantidade}"]`)?.value || 0,
    )
    itensVenda.push({ precoVenda: preco, quantidade })
  })

  const desconto = Number(
    document.querySelector('[name="desconto_aplicado"]')?.value || 0,
  )
  const total = calcularTotalVenda(itensVenda, desconto)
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
