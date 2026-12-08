import { exibirMensagem, iniciarTela } from './shared.js'

export default function iniciarCompras() {
  iniciarTela('mais')

  const formularioCompra = document.querySelector('[data-formulario-compra]')
  const seletorProduto = document.querySelector('[data-seletor-produto]')
  const botaoAdicionar = document.querySelector('[data-adicionar-item-compra]')
  const listaItens = document.querySelector('[data-lista-itens-compra]')
  const campoItens = formularioCompra?.querySelector('[name="itens_compra_json"]')
  let loteCompras = []

  try {
    const itensEnviados = JSON.parse(campoItens?.value || '[]')
    if (Array.isArray(itensEnviados)) {
      itensEnviados.forEach(item => {
        const opcao = seletorProduto?.querySelector(`option[value="${CSS.escape(String(item.produtoId))}"]`)
        const quantidadeRecebida = Number(item.quantidadeRecebida)
        const precoCusto = Number(item.precoCusto)
        if (quantidadeRecebida > 0 && Number.isFinite(precoCusto) && precoCusto >= 0) {
          loteCompras = adicionarItemAoLoteCompra(loteCompras, {
            produtoId: String(item.produtoId),
            nomeProduto: opcao?.dataset.nomeProduto ?? opcao?.textContent.trim() ?? 'Produto indisponível',
            quantidadeRecebida,
            precoCusto,
          })
        }
      })
    }
  } catch {
    // Uma lista inválida é exibida como erro pelo servidor; não a reaplicamos no navegador.
  }

  function obterQuantidadeNoLote(produtoId) {
    return loteCompras
      .filter(item => item.produtoId === produtoId)
      .reduce((soma, item) => soma + item.quantidadeRecebida, 0)
  }

  function selecionarProduto(evento) {
    const produtoSelecionado = evento.currentTarget.selectedOptions[0]
    const campoPrecoCusto = formularioCompra?.querySelector('[name="precoCusto"]')
    if (campoPrecoCusto) campoPrecoCusto.value = produtoSelecionado?.dataset.precoCusto ?? ''
    atualizarResumoCompra()
  }

  function validarCamposAtuais() {
    const produtoSelecionado = obterProdutoSelecionado()
    const campoQuantidade = formularioCompra?.querySelector('[name="quantidadeRecebida"]')
    const campoPreco = formularioCompra?.querySelector('[name="precoCusto"]')

    if (!produtoSelecionado) {
      exibirMensagem('Selecione um produto para adicionar à compra.')
      return null
    }
    if (!campoQuantidade?.value) {
      exibirMensagem('Informe a quantidade recebida do produto.')
      return null
    }
    if (!campoQuantidade.checkValidity()) {
      campoQuantidade?.reportValidity()
      return null
    }
    if (!campoPreco?.value) {
      exibirMensagem('Informe o custo unitário do produto.')
      return null
    }
    if (!campoPreco.checkValidity()) {
      campoPreco?.reportValidity()
      return null
    }

    return {
      produtoId: produtoSelecionado.value,
      nomeProduto: produtoSelecionado.dataset.nomeProduto ?? produtoSelecionado.textContent.trim(),
      quantidadeRecebida: Number(campoQuantidade.value),
      precoCusto: Number(campoPreco.value),
    }
  }

  function limparCamposItem() {
    if (seletorProduto) seletorProduto.value = ''
    const campoQuantidade = formularioCompra?.querySelector('[name="quantidadeRecebida"]')
    const campoPreco = formularioCompra?.querySelector('[name="precoCusto"]')
    if (campoQuantidade) campoQuantidade.value = '1'
    if (campoPreco) campoPreco.value = ''
  }

  function renderizarLote() {
    const secaoLote = document.querySelector('[data-secao-lote-compras]')
    const contadorItens = document.querySelector('[data-quantidade-itens-compra]')
    const contadorUnidades = document.querySelector('[data-unidades-lote-compra]')
    const botaoRegistrar = document.querySelector('[data-botao-registrar-compra]')
    const possuiLote = loteCompras.length > 0

    if (secaoLote) secaoLote.hidden = !possuiLote
    if (seletorProduto) seletorProduto.required = !possuiLote

    const campoPreco = formularioCompra?.querySelector('[name="precoCusto"]')
    const campoQuantidade = formularioCompra?.querySelector('[name="quantidadeRecebida"]')
    if (campoPreco) campoPreco.required = !possuiLote
    if (campoQuantidade) campoQuantidade.required = !possuiLote

    const resumo = resumirLoteCompras(loteCompras)
    if (contadorItens) contadorItens.textContent = String(resumo.totalItens)
    if (contadorUnidades) contadorUnidades.textContent = String(resumo.totalUnidades)
    if (botaoRegistrar) {
      botaoRegistrar.textContent = possuiLote
        ? `Registrar compra com ${resumo.totalItens} ${resumo.totalItens === 1 ? 'item' : 'itens'}`
        : 'Registrar compra'
    }

    if (listaItens) {
      listaItens.innerHTML = loteCompras.map((item, indice) => `
        <article class="card row purchase-item-card">
          <div class="row-main">
            <p class="row-title">${escaparHtml(item.nomeProduto)}</p>
            <p class="row-sub">${item.quantidadeRecebida} un. × ${formatarMoeda(item.precoCusto)}</p>
          </div>
          <div class="purchase-item-side">
            <p class="row-value">${formatarMoeda(calcularValorCompra(item.precoCusto, item.quantidadeRecebida))}</p>
            <button class="purchase-remove" type="button" data-remover-item-compra="${indice}">Remover</button>
          </div>
        </article>
      `).join('')
    }
  }

  function atualizarResumoCompra() {
    const produtoSelecionado = obterProdutoSelecionado()
    const campoPreco = formularioCompra?.querySelector('[name="precoCusto"]')
    const campoQuantidade = formularioCompra?.querySelector('[name="quantidadeRecebida"]')
    const precoCusto = Number(campoPreco?.value) || 0
    const quantidadeRecebida = Number(campoQuantidade?.value) || 0
    const estoqueBase = Number(produtoSelecionado?.dataset.quantidadeEstoque ?? 0)
    const estoqueAtual = estoqueBase + (produtoSelecionado ? obterQuantidadeNoLote(produtoSelecionado.value) : 0)
    const estoquePrevisto = produtoSelecionado ? calcularNovoEstoque(estoqueAtual, quantidadeRecebida) : 0
    const resumo = resumirLoteCompras(loteCompras)
    const totalAtual = produtoSelecionado ? calcularValorCompra(precoCusto, quantidadeRecebida) : 0
    const total = Number((resumo.valorTotal + totalAtual).toFixed(2))

    const valorTotal = document.querySelector('[data-valor-total-compra]')
    const elementoEstoqueAtual = document.querySelector('[data-estoque-atual]')
    const elementoNovoEstoque = document.querySelector('[data-novo-estoque]')
    const elementoNomeProduto = document.querySelector('[data-nome-produto-selecionado]')
    const legendaTotal = document.querySelector('[data-legenda-total-compra]')

    if (valorTotal) valorTotal.textContent = formatarMoeda(total)
    if (elementoEstoqueAtual) elementoEstoqueAtual.textContent = String(estoqueAtual)
    if (elementoNovoEstoque) elementoNovoEstoque.textContent = String(estoquePrevisto)
    if (elementoNomeProduto) elementoNomeProduto.textContent = produtoSelecionado?.dataset.nomeProduto ?? 'Nenhum produto selecionado'
    if (legendaTotal) {
      legendaTotal.textContent = loteCompras.length
        ? (produtoSelecionado ? 'Soma da lista + item selecionado acima' : `Soma de ${resumo.totalItens} ${resumo.totalItens === 1 ? 'item' : 'itens'} na lista`)
        : 'Custo unitário × quantidade recebida'
    }
  }

  botaoAdicionar?.addEventListener('click', () => {
    const item = validarCamposAtuais()
    if (!item) return
    loteCompras = adicionarItemAoLoteCompra(loteCompras, item)
    limparCamposItem()
    renderizarLote()
    atualizarResumoCompra()
  })

  listaItens?.addEventListener('click', evento => {
    const botaoRemover = evento.target.closest('[data-remover-item-compra]')
    if (!botaoRemover) return
    loteCompras = loteCompras.filter((_, indice) => indice !== Number(botaoRemover.dataset.removerItemCompra))
    renderizarLote()
    atualizarResumoCompra()
  })

  formularioCompra?.addEventListener('input', atualizarResumoCompra)
  seletorProduto?.addEventListener('change', selecionarProduto)
  formularioCompra?.addEventListener('submit', evento => {
    evento.preventDefault()
    let itens = [...loteCompras]
    const produtoAtual = obterProdutoSelecionado()

    if (produtoAtual || itens.length === 0) {
      const itemAtual = validarCamposAtuais()
      if (!itemAtual) return
      itens = adicionarItemAoLoteCompra(itens, itemAtual)
    }

    if (!itens.length || !campoItens) {
      exibirMensagem('Adicione pelo menos um produto à compra.')
      return
    }

    campoItens.value = JSON.stringify(itens.map(item => ({
      produtoId: item.produtoId,
      quantidadeRecebida: item.quantidadeRecebida,
      precoCusto: item.precoCusto.toFixed(2),
    })))
    HTMLFormElement.prototype.submit.call(formularioCompra)
  })

  renderizarLote()
  atualizarResumoCompra()
}

function obterProdutoSelecionado() {
  const seletor = document.querySelector('[data-seletor-produto]')
  const opcao = seletor?.selectedOptions[0]
  return opcao?.value ? opcao : null
}

export function calcularValorCompra(precoCusto, quantidadeRecebida) {
  return Number((precoCusto * quantidadeRecebida).toFixed(2))
}

export function calcularNovoEstoque(quantidadeEstoque, quantidadeRecebida) {
  return quantidadeEstoque + quantidadeRecebida
}

export function adicionarItemAoLoteCompra(loteAtual, novoItem) {
  const quantidade = Number(novoItem.quantidadeRecebida) || 0
  const precoCusto = Number(novoItem.precoCusto)
  if (!novoItem.produtoId || quantidade <= 0 || !Number.isFinite(precoCusto) || precoCusto < 0) return [...loteAtual]

  const indiceIgual = loteAtual.findIndex(item => item.produtoId === novoItem.produtoId && item.precoCusto === precoCusto)
  if (indiceIgual === -1) {
    return [...loteAtual, { ...novoItem, quantidadeRecebida: quantidade, precoCusto }]
  }
  return loteAtual.map((item, indice) => indice === indiceIgual
    ? { ...item, quantidadeRecebida: item.quantidadeRecebida + quantidade }
    : item)
}

export function resumirLoteCompras(lote) {
  const valorTotal = lote.reduce((total, item) => total + calcularValorCompra(item.precoCusto, item.quantidadeRecebida), 0)
  const totalUnidades = lote.reduce((total, item) => total + (Number(item.quantidadeRecebida) || 0), 0)
  return { totalItens: lote.length, totalUnidades, valorTotal: Number(valorTotal.toFixed(2)) }
}

function escaparHtml(valor) {
  const elemento = document.createElement('span')
  elemento.textContent = String(valor ?? '')
  return elemento.innerHTML
}

function formatarMoeda(valor) {
  return valor.toLocaleString('pt-BR', { style: 'currency', currency: 'BRL' })
}

if (typeof document !== 'undefined') iniciarCompras()
