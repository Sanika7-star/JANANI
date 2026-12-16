import { Bot, PhoneCall, ShieldAlert } from 'lucide-react'
import { useI18n } from '../i18n'
import { priorityTone } from '../utils'
import { Pill } from './ui'

export function AiChip({ ai }) {
  const { t } = useI18n()
  if (!ai || ai.priority === 'routine') return null
  return <Pill tone={priorityTone(ai.priority)}><Bot size={12} style={{ marginRight: 4 }} />{t('triage.ai_chip', { p: t(`priority.${ai.priority}`) })}</Pill>
}

// audience: 'mother' (advice she can act on) or 'staff' (suggestion for the nurse).
export default function TriageCard({ result, audience = 'mother', compact = false, onAdopt, hideWhenRoutine = false }) {
  const { t } = useI18n()
  if (!result) return null
  const { priority, score, signs = [], combos = [] } = result
  if (hideWhenRoutine && priority === 'routine' && !signs.length) return null
  const tone = priorityTone(priority)
  const advice = audience === 'mother'
    ? (priority === 'emergency' ? t('triage.adv_emergency') : priority === 'high' ? t('triage.adv_high') : priority === 'medium' ? t('triage.adv_medium') : '')
    : t(`triage.staff_${priority}`)
  return <div className={`triage-card ${tone} ${compact ? 'compact' : ''}`} role={priority === 'emergency' ? 'alert' : 'status'}>
    <div className="triage-head">
      <span className="triage-icon">{priority === 'emergency' ? <ShieldAlert size={18} /> : <Bot size={18} />}</span>
      <div><small>{t('triage.title')}</small><strong>{t('triage.suggested')}: {t(`priority.${priority}`)}</strong></div>
      <span className="triage-score" aria-label={t('triage.score', { n: score })}>{score}<i>/100</i></span>
    </div>
    <div className="triage-bar" aria-hidden="true"><span style={{ width: `${score}%` }} /></div>
    {signs.length > 0 && <ul className="triage-signs">{signs.map(s => <li key={s.id} className={s.severity}><b>{t(`sign.${s.id}`)}</b>{s.text && <em>{t('triage.matched', { text: s.text })}</em>}</li>)}</ul>}
    {!signs.length && audience === 'mother' && <p className="triage-none">{t('triage.none')}</p>}
    {combos.map(c => <p key={c} className="triage-combo">{t(`combo.${c}`)}</p>)}
    {advice && <p className="triage-advice">{advice}</p>}
    {audience === 'mother' && (priority === 'emergency' || priority === 'high') && <div className="triage-calls">
      <a className="btn danger small" href="tel:108"><PhoneCall size={15} /> {t('triage.call108')}</a>
      <a className="btn ghost small" href="tel:112"><PhoneCall size={15} /> {t('triage.call112')}</a>
    </div>}
    {audience === 'staff' && onAdopt && priority !== 'routine' && <button type="button" className="btn secondary small" onClick={onAdopt}>{t('rev.adopt')}</button>}
    {!compact && <small className="triage-disclaimer">{t('triage.disclaimer')}</small>}
  </div>
}
