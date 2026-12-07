import { iniciarTela } from './shared.js'

export default function iniciarDespesas() {
  iniciarTela('mais')
}

if (typeof document !== 'undefined') iniciarDespesas()