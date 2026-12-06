import { iniciarTela } from './shared.js'

export default function iniciarRelatorios() {
  iniciarTela('mais')

  document.querySelectorAll('[data-abrir-relatorio]').forEach((botao) => {
    botao.addEventListener('click', () => {
      document.getElementById(botao.dataset.abrirRelatorio)?.showModal()
    })
  })

  document.querySelectorAll('[data-fechar-relatorio]').forEach((botao) => {
    botao.addEventListener('click', () => botao.closest('dialog')?.close())
  })

  const formulario = document.querySelector('[data-periodo-form]')
  const seletor = document.querySelector('[data-periodo-select]')

  if (formulario && seletor) {
    // Garante que o seletor mostra o período da URL, mesmo se o navegador restaurar o formulário
    const periodoUrl = new URLSearchParams(window.location.search).get('periodo')
    if (periodoUrl && [...seletor.options].some((opcao) => opcao.value === periodoUrl)) {
      seletor.value = periodoUrl
    }

    seletor.addEventListener('change', () => formulario.submit())
  }
}

if (typeof document !== 'undefined') iniciarRelatorios()