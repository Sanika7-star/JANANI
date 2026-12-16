export const prettyFallback = value => (value || '').replaceAll('_', ' ').replace(/\b\w/g, c => c.toUpperCase())

export const statusTone = value => {
  const v = (value || '').toLowerCase()
  if (v.includes('emergency') || v.includes('escalation')) return 'danger'
  if (v.includes('high') || v.includes('pending') || v.includes('review')) return 'warning'
  if (v.includes('completed') || v.includes('routine') || v.includes('reviewed')) return 'success'
  return 'neutral'
}

export const priorityTone = p => ({ emergency: 'danger', high: 'warning', medium: 'gold', routine: 'success' }[p] || 'neutral')

export function fmtDateTime(value, locale) {
  if (!value) return '—'
  const d = new Date(value)
  return Number.isNaN(d.getTime()) ? '—' : d.toLocaleString(locale, { dateStyle: 'medium', timeStyle: 'short' })
}

export function fmtDate(value, locale) {
  if (!value) return '—'
  const d = new Date(String(value).length <= 10 ? `${value}T00:00:00` : value)
  return Number.isNaN(d.getTime()) ? String(value) : d.toLocaleDateString(locale, { day: 'numeric', month: 'short', year: 'numeric' })
}

export function weeksFromLmp(lmp) {
  if (!lmp) return null
  const days = Math.floor((Date.now() - new Date(`${lmp}T00:00:00`).getTime()) / 86400000)
  return days < 0 ? null : Math.floor(days / 7)
}

export function eddFromLmp(lmp) {
  const d = new Date(`${lmp}T00:00:00`)
  d.setDate(d.getDate() + 280)
  return d.toISOString().slice(0, 10)
}

export function parseAi(c) {
  if (!c || !c.ai_priority) return null
  let extra = {}
  try { extra = c.ai_signs ? JSON.parse(c.ai_signs) : {} } catch { extra = {} }
  return { priority: c.ai_priority, score: c.ai_score ?? 0, signs: extra.signs || [], combos: extra.combos || [] }
}

export const timeSlug = v => ({ 'morning': 'morning', 'afternoon': 'afternoon', 'evening': 'evening', 'any time': 'any' }[(v || '').toLowerCase()])
