import { useEffect, useState } from 'react'
import { CalendarCheck, CalendarClock, Check, Pill as PillIcon, Stethoscope, Syringe, TestTube, Baby, ClipboardList, Hospital as HospitalIcon, CalendarHeart } from 'lucide-react'
import { request } from '../api'
import { useI18n } from '../i18n'
import { fmtDate } from '../utils'
import { Field, Pill, SpeakButton } from './ui'

const KIND_ICON = { visit: Stethoscope, vaccine: Syringe, test: TestTube, supplement: PillIcon, plan: ClipboardList, delivery: Baby }

function Ring({ pct, children }) {
  const r = 52, c = 2 * Math.PI * r
  return <div className="ring" role="img" aria-label={`${Math.round(pct)}%`}>
    <svg viewBox="0 0 120 120"><circle cx="60" cy="60" r={r} className="ring-bg" /><circle cx="60" cy="60" r={r} className="ring-fg" strokeDasharray={c} strokeDashoffset={c * (1 - Math.min(100, pct) / 100)} transform="rotate(-90 60 60)" /></svg>
    <div className="ring-center">{children}</div>
  </div>
}

export function TimelineSummary({ tl }) {
  const { t, locale } = useI18n()
  return <div className="tl-hero">
    <Ring pct={tl.progress}><strong>{tl.weeks}</strong><span>{t('mh.week', { w: '' }).trim()}</span></Ring>
    <div className="tl-hero-copy">
      <span className="eyebrow">{t('tl.trimester', { n: tl.trimester })}</span>
      <h2>{t('tl.week_day', { w: tl.weeks, d: tl.days })}</h2>
      <p>{tl.beyond_term ? t('tl.term_passed') : t('tl.days_left', { d: Math.max(0, tl.days_left) })} · {t('tl.edd')}: <b>{fmtDate(tl.edd, locale)}</b></p>
      <small>{t(`tl.tip${tl.trimester}`)}</small>
    </div>
  </div>
}

export function TimelineView({ tl }) {
  const { t, locale } = useI18n()
  const next = tl.next
  const nextText = next ? `${t(`ms.${next.id}.title`)}. ${t(`ms.${next.id}.desc`)}` : ''
  const statusTone = { due_now: 'success', upcoming: 'neutral', past: 'neutral' }
  return <div className="timeline-view">
    <TimelineSummary tl={tl} />
    {next && <div className="tl-next">
      <div className="tl-next-icon">{(() => { const I = KIND_ICON[next.kind] || CalendarClock; return <I size={22} /> })()}</div>
      <div className="tl-next-copy">
        <span className="eyebrow">{t('tl.next')}</span>
        <strong>{t(`ms.${next.id}.title`)}</strong>
        <p>{t(`ms.${next.id}.desc`)}</p>
        <small>{t('tl.week_range', { a: next.start_week, b: next.end_week })} · {fmtDate(next.start, locale)} – {fmtDate(next.end, locale)}</small>
      </div>
      <SpeakButton text={nextText} label={t('tl.listen_next')} />
    </div>}
    {tl.pmsma?.length > 0 && <div className="tl-pmsma"><CalendarHeart size={20} />
      <div><strong>{t('tl.pmsma')}</strong><small>{t('tl.pmsma_sub')}</small></div>
      <div className="tl-pmsma-dates">{tl.pmsma.map(d => <Pill key={d} tone="success">{fmtDate(d, locale)}</Pill>)}</div></div>}
    <h3 className="tl-title">{t('tl.milestones')}</h3>
    <ol className="tl-list">
      {tl.items.map(item => {
        const Icon = KIND_ICON[item.kind] || CalendarClock
        return <li key={item.id} className={`tl-item ${item.status}`}>
          <span className="tl-dot">{item.status === 'past' ? <Check size={13} /> : <Icon size={13} />}</span>
          <div className="tl-body">
            <div className="tl-item-head"><strong>{t(`ms.${item.id}.title`)}</strong><Pill tone={statusTone[item.status]}>{t(`tl.status_${item.status}`)}</Pill></div>
            <p>{t(`ms.${item.id}.desc`)}</p>
            <small>{t('tl.week_range', { a: item.start_week, b: item.end_week })} · {fmtDate(item.start, locale)} – {fmtDate(item.end, locale)}</small>
            {item.status === 'past' && <small className="tl-past-hint">{t('tl.past_hint')}</small>}
          </div>
        </li>
      })}
    </ol>
    <p className="disclaimer">{t('tl.disclaimer')}</p>
  </div>
}

// Mother's own page: shows the timeline, or a calculator when no LMP date is saved yet.
export function MotherTimelinePage({ token, myCase, onSaved, onRegister, onNotice, onError }) {
  const { t, lang } = useI18n()
  const [tl, setTl] = useState(null)
  const [lmp, setLmp] = useState(myCase?.lmp_date || '')
  const [editing, setEditing] = useState(false)
  const [busy, setBusy] = useState(false)
  const lmpSaved = myCase?.lmp_date
  const today = new Date().toISOString().slice(0, 10)

  useEffect(() => {
    let alive = true
    if (!lmpSaved) { setTl(null); return undefined }
    request(`/api/mothers/${myCase.id}/timeline`, { token }).then(d => alive && setTl(d)).catch(() => alive && setTl(null))
    return () => { alive = false }
  }, [lmpSaved, myCase?.id, token, lang])

  async function calculate(e) {
    e?.preventDefault()
    if (!lmp) return
    setBusy(true)
    try { setTl(await request('/api/timeline/calc', { method: 'POST', token, body: JSON.stringify({ lmp_date: lmp }) })) }
    catch (err) { onError(err) } finally { setBusy(false) }
  }
  async function save() {
    setBusy(true)
    try {
      await request(`/api/mothers/${myCase.id}`, { method: 'PATCH', token, body: JSON.stringify({ lmp_date: lmp, pregnancy_stage: `${tl.weeks} weeks` }) })
      onNotice(t('n.lmp_saved')); setEditing(false); await onSaved()
    } catch (err) { onError(err) } finally { setBusy(false) }
  }

  const showCalculator = !lmpSaved || editing
  return <>
    {showCalculator && <section className="panel form-panel tl-calc">
      <div className="panel-heading"><div><h2>{t('tl.calc_title')}</h2><p>{t('tl.calc_text')}</p></div><CalendarCheck size={22} /></div>
      <form className="calc-row" onSubmit={calculate}>
        <Field label={t('tl.lmp')}><input type="date" required max={today} value={lmp} onChange={e => setLmp(e.target.value)} /></Field>
        <button className="btn primary" disabled={busy || !lmp}>{t('tl.calc_btn')}</button>
        {tl && myCase && lmp !== lmpSaved && <button type="button" className="btn secondary" onClick={save} disabled={busy}>{t('tl.save')}</button>}
      </form>
      {!myCase && <div className="form-note"><ClipboardList size={16} /> {t('tl.register_first')} <button type="button" className="text-button" onClick={onRegister}>{t('side.new_reg')}</button></div>}
    </section>}
    {tl && <section className="panel"><TimelineView tl={tl} />
      {lmpSaved && !editing && <button type="button" className="text-button" onClick={() => setEditing(true)}>{t('tl.change_date')}</button>}
    </section>}
  </>
}

// For nurse / ASHA: timeline of one case inside a modal.
export function CaseTimelineBody({ token, c }) {
  const { t, lang } = useI18n()
  const [tl, setTl] = useState(null)
  const [state, setState] = useState('loading')
  useEffect(() => {
    let alive = true
    if (!c.lmp_date) { setState('none'); return undefined }
    request(`/api/mothers/${c.id}/timeline`, { token }).then(d => { if (alive) { setTl(d); setState('ok') } }).catch(() => alive && setState('none'))
    return () => { alive = false }
  }, [c.id, c.lmp_date, token, lang])
  if (state === 'none') return <p className="muted">{t('case.no_lmp')}</p>
  if (!tl) return <p className="muted">{t('common.syncing')}</p>
  return <TimelineView tl={tl} />
}
