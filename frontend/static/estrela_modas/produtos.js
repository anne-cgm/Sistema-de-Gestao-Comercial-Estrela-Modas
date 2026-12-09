import { iniciarTela } from './shared.js'

export default function iniciarProdutos() {
  iniciarTela('produtos')

  const campoBusca = document.querySelector('[data-busca-produto]')
  const produtos = [...document.querySelectorAll('[data-produto]')].map(elemento => ({
    nomeProduto: elemento.dataset.nomeProduto,
    elemento,
  }))

  campoBusca?.addEventListener('input', () => {
    filtrarProdutos(produtos, campoBusca.value)
  })

  iniciarAdicionarAVenda()
}

function filtrarProdutos(produtos, termoBusca) {
  const resultados = new Set(buscarProduto(produtos, termoBusca))
  produtos.forEach(produto => {
    produto.elemento.hidden = !resultados.has(produto)
  })
}

export function buscarProduto(produtos, termoBusca) {
  const buscaNormalizada = termoBusca.toLocaleLowerCase('pt-BR').trim()

  return produtos.filter(produto => {
    return produto.nomeProduto.toLocaleLowerCase('pt-BR').includes(buscaNormalizada)
  })
}

function iniciarAdicionarAVenda() {
  document.addEventListener('click', async evento => {
    const linkVender = evento.target.closest('a[href*="produto="]')
    if (!linkVender) return

    evento.preventDefault()

    if (linkVender.dataset.enviando === '1') return
    linkVender.dataset.enviando = '1'

    const textoOriginal = linkVender.textContent
    linkVender.style.pointerEvents = 'none'

    try {
      const resposta = await fetch(linkVender.href, {
        credentials: 'same-origin',
        headers: { 'X-Requested-With': 'XMLHttpRequest' },
      })

      if (!resposta.ok) throw new Error()
      const dados = await resposta.json()

      const qtdProduto = dados.qtd_produto ?? 1
      linkVender.textContent = `✓ Na venda (${qtdProduto}x)`
      mostrarAvisoVenda(
        `${dados.produto || 'Produto'} (${qtdProduto}x) · Total na venda: ${dados.total_itens} un.`,
      )

      setTimeout(() => {
        linkVender.textContent = textoOriginal
        linkVender.style.pointerEvents = ''
        delete linkVender.dataset.enviando
      }, 1500)
    } catch {
      delete linkVender.dataset.enviando
      window.location.href = linkVender.href
    }
  })
}

function mostrarAvisoVenda(mensagem) {
  let aviso = document.querySelector('[data-toast-venda]')
  if (!aviso) {
    aviso = document.createElement('div')
    aviso.dataset.toastVenda = 'true'
    Object.assign(aviso.style, {
      position: 'fixed',
      bottom: '20px',
      left: '50%',
      transform: 'translateX(-50%)',
      background: '#35583a',
      color: '#fff',
      padding: '12px 18px',
      borderRadius: '10px',
      fontSize: '13px',
      fontWeight: '600',
      boxShadow: '0 8px 24px rgba(0,0,0,0.18)',
      zIndex: '9999',
      transition: 'opacity 0.25s ease',
    })
    document.body.append(aviso)
  }

  aviso.textContent = `✓ ${mensagem}`
  aviso.style.opacity = '1'

  clearTimeout(aviso._timer)
  aviso._timer = setTimeout(() => {
    aviso.style.opacity = '0'
  }, 2500)
}

if (typeof document !== 'undefined') iniciarProdutos()