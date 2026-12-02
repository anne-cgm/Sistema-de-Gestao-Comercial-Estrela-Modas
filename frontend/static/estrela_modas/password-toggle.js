const icon = `
  <svg viewBox="0 0 24 24" fill="none" stroke="currentColor"
    stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"
    aria-hidden="true">
    <path d="M2 12s3.6-7 10-7 10 7 10 7-3.6 7-10 7-10-7-10-7Z" />
    <circle cx="12" cy="12" r="3" />
    <path class="password-toggle-slash" d="m3 3 18 18" />
  </svg>
`

export default function iniciarAlternanciaSenha() {
  document.querySelectorAll('input[type="password"]').forEach(input => {
    const wrapper = document.createElement('span')
    wrapper.className = 'password-field'
    input.before(wrapper)
    wrapper.append(input)

    const toggle = document.createElement('button')
    toggle.className = 'password-toggle'
    toggle.type = 'button'
    toggle.setAttribute('aria-label', 'Mostrar senha')
    toggle.setAttribute('aria-pressed', 'false')
    toggle.innerHTML = icon
    wrapper.append(toggle)

    toggle.addEventListener('click', () => {
      const mostrar = input.type === 'password'
      input.type = mostrar ? 'text' : 'password'
      toggle.setAttribute('aria-label', mostrar ? 'Ocultar senha' : 'Mostrar senha')
      toggle.setAttribute('aria-pressed', String(mostrar))
      toggle.dataset.visible = String(mostrar)
      input.focus()
    })
  })
}

if (typeof document !== 'undefined') iniciarAlternanciaSenha()
