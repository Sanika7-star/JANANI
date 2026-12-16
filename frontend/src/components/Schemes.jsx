import { useState } from 'react'
import { BadgeCheck, CircleHelp, FileCheck2, Landmark, XCircle } from 'lucide-react'
import { request } from '../api'
import { useI18n } from '../i18n'
import { Field, Pill, SpeakButton } from './ui'

const STATUS = { likely: { tone: 'success', Icon: BadgeCheck }, maybe: { tone: 'warning', Icon: CircleHelp }, not_likely: { tone: 'neutral', Icon: XCircle } }

export default function Schemes({ token, onError }) {
  const { t } = useI18n()
  const [form, setForm] = useState({ age: 24, live_births: 0, category: 'bpl', govt_employee: false, delivery_plan: 'govt' })
  const [result, setResult] = useState(null)
  const [busy, setBusy] = useState(false)

  async function check(e) {
    e.preventDefault(); setBusy(true)
    try {
      setResult(await request('/api/schemes/check', { method: 'POST', token, body: JSON.stringify({ ...form, age: Number(form.age), live_births: Number(form.live_births) }) }))
    } catch (err) { onError(err) } finally { setBusy(false) }
  }
  const set = (k, v) => setForm(f => ({ ...f, [k]: v }))

  return <>
    <section className="panel form-panel">
      <div className="panel-heading"><div><h2>{t('sch.form_title')}</h2><p>{t('sch.sub')}</p></div><Landmark size={22} /></div>
      <form className="form-grid" onSubmit={check}>
        <Field label={t('sch.age')}><input type="number" inputMode="numeric" min="10" max="60" required value={form.age} onChange={e => set('age', e.target.value)} /></Field>
        <Field label={t('sch.births')}><select value={form.live_births} onChange={e => set('live_births', e.target.value)}>
          <option value="0">0</option><option value="1">1</option><option value="2">2</option><option value="3">{t('sch.births_3')}</option></select></Field>
        <Field label={t('sch.cat')}><select value={form.category} onChange={e => set('category', e.target.value)}>
          <option value="bpl">{t('sch.cat_bpl')}</option><option value="sc_st">{t('sch.cat_sc_st')}</option><option value="general">{t('sch.cat_general')}</option></select></Field>
        <Field label={t('sch.plan')}><select value={form.delivery_plan} onChange={e => set('delivery_plan', e.target.value)}>
          <option value="govt">{t('sch.plan_govt')}</option><option value="private">{t('sch.plan_private')}</option>
          <option value="home">{t('sch.plan_home')}</option><option value="undecided">{t('sch.plan_undecided')}</option></select></Field>
        <div className="field full"><span>{t('sch.employee')}</span>
          <div className="seg" role="radiogroup">
            <button type="button" role="radio" aria-checked={!form.govt_employee} className={!form.govt_employee ? 'active' : ''} onClick={() => set('govt_employee', false)}>{t('common.no')}</button>
            <button type="button" role="radio" aria-checked={form.govt_employee} className={form.govt_employee ? 'active' : ''} onClick={() => set('govt_employee', true)}>{t('common.yes')}</button>
          </div></div>
        <div className="form-actions full"><button className="btn primary" disabled={busy}>{t('sch.check')}</button></div>
      </form>
    </section>

    {result && <section className="panel">
      <div className="panel-heading"><div><h2>{t('sch.results')}</h2></div></div>
      <div className="scheme-grid">
        {result.schemes.map(s => {
          const { tone, Icon } = STATUS[s.status]
          const speech = `${t(`scheme.${s.id}.full`)}. ${t(`sch.status_${s.status}`)}. ${t(`scheme.${s.id}.benefit`)} ${s.reasons.map(r => t(`reason.${r}`)).join(' ')}`
          return <article key={s.id} className={`scheme-card ${s.status}`}>
            <div className="scheme-top"><span className="scheme-badge"><Icon size={18} /></span><div><strong>{t(`scheme.${s.id}.name`)}</strong><small>{t(`scheme.${s.id}.full`)}</small></div><Pill tone={tone}>{t(`sch.status_${s.status}`)}</Pill></div>
            <p>{t(`scheme.${s.id}.benefit`)}</p>
            <ul>{s.reasons.map(r => <li key={r}>{t(`reason.${r}`)}</li>)}</ul>
            <SpeakButton text={speech} />
          </article>
        })}
      </div>
      <div className="scheme-docs">
        <h3><FileCheck2 size={17} /> {t('sch.docs')}</h3>
        <ul>{result.documents.map(d => <li key={d}>{t(`doc.${d}`)}</li>)}</ul>
        <h3>{t('sch.how_title')}</h3><p>{t('sch.how_text')}</p>
      </div>
      <p className="disclaimer">{t('sch.disclaimer')}</p>
    </section>}
  </>
}
