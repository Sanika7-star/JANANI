import { useEffect, useState } from 'react'
import { Copy, LocateFixed, MapPin, MessageCircle, PhoneCall, Share2, Siren, X, Hospital as HospitalIcon, Send } from 'lucide-react'
import { request } from '../api'
import { useI18n } from '../i18n'
import { SpeakButton } from './ui'

export default function SOS({ token, user, myCase, onFindHospitals, onNotice, onError }) {
  const { t } = useI18n()
  const [open, setOpen] = useState(false)
  const [loc, setLoc] = useState(null)
  const [locBusy, setLocBusy] = useState(false)
  const [locErr, setLocErr] = useState(false)
  const [sending, setSending] = useState(false)
  const [sent, setSent] = useState(false)
  const [copied, setCopied] = useState(false)

  useEffect(() => {
    if (!open) return undefined
    const onKey = e => { if (e.key === 'Escape') setOpen(false) }
    document.addEventListener('keydown', onKey)
    document.body.style.overflow = 'hidden'
    return () => { document.removeEventListener('keydown', onKey); document.body.style.overflow = '' }
  }, [open])

  const link = loc ? `https://www.google.com/maps?q=${loc.lat},${loc.lng}` : ''
  const shareText = link ? t('sos.share_text', { name: user.full_name, link }) : ''

  function getLocation() {
    if (!navigator.geolocation) { setLocErr(true); return }
    setLocBusy(true); setLocErr(false)
    navigator.geolocation.getCurrentPosition(
      pos => { setLoc({ lat: +pos.coords.latitude.toFixed(6), lng: +pos.coords.longitude.toFixed(6) }); setLocBusy(false) },
      () => { setLocBusy(false); setLocErr(true) },
      { enableHighAccuracy: true, timeout: 10000 })
  }
  async function alertTeam() {
    setSending(true)
    try {
      const res = await request('/api/sos', { method: 'POST', token, body: JSON.stringify({ latitude: loc?.lat ?? null, longitude: loc?.lng ?? null }) })
      setSent(true); onNotice(res.duplicate ? t('sos.alert_dup') : t('sos.alert_sent'))
    } catch { onError(t('sos.alert_err')) } finally { setSending(false) }
  }
  async function share() {
    if (navigator.share) { try { await navigator.share({ text: shareText }) } catch { /* cancelled */ } }
  }
  async function copy() {
    try { await navigator.clipboard.writeText(shareText); setCopied(true); window.setTimeout(() => setCopied(false), 2000) } catch { /* ignore */ }
  }

  return <>
    <button type="button" className="sos-fab" onClick={() => setOpen(true)} aria-label={t('sos.title')}><Siren size={20} /><span>{t('sos.fab')}</span></button>
    {open && <div className="modal-backdrop sos-backdrop" onMouseDown={e => { if (e.target === e.currentTarget) setOpen(false) }}>
      <div className="modal sos-modal" role="dialog" aria-modal="true" aria-label={t('sos.title')}>
        <div className="sos-head">
          <span className="sos-head-icon"><Siren size={24} /></span>
          <div><h2>{t('sos.title')}</h2><p>{t('sos.sub')}</p></div>
          <button type="button" className="icon-button" onClick={() => setOpen(false)} aria-label={t('sos.close')}><X size={18} /></button>
        </div>
        <div className="sos-calls">
          <a className="sos-call primary" href="tel:112"><PhoneCall size={22} /><strong>{t('sos.call112')}</strong><small>{t('sos.call112_sub')}</small></a>
          <a className="sos-call" href="tel:108"><PhoneCall size={22} /><strong>{t('sos.call108')}</strong><small>{t('sos.call108_sub')}</small></a>
          <a className="sos-call" href="tel:102"><PhoneCall size={22} /><strong>{t('sos.call102')}</strong><small>{t('sos.call102_sub')}</small></a>
        </div>
        <SpeakButton text={t('sos.speech')} label={t('sos.read')} />

        <div className="sos-card"><h3><HospitalIcon size={16} /> {t('sos.hosp')}</h3>
          {myCase?.hospital_name
            ? <p><strong>{myCase.hospital_name}</strong>{myCase.hospital_area ? ` · ${myCase.hospital_area}` : ''}</p>
            : <p className="muted">{t('sos.hosp_none')}</p>}
          <div className="sos-row">
            {myCase?.hospital_phone && <a className="btn secondary small" href={`tel:${myCase.hospital_phone}`}><PhoneCall size={15} /> {t('sos.call_hosp')}</a>}
            <button type="button" className="btn ghost small" onClick={() => { setOpen(false); onFindHospitals() }}><MapPin size={15} /> {t('sos.find_hosp')}</button>
          </div></div>

        <div className="sos-card"><h3><LocateFixed size={16} /> {t('sos.loc_title')}</h3>
          {!loc && <button type="button" className="btn secondary small" onClick={getLocation} disabled={locBusy}><LocateFixed size={15} /> {locBusy ? t('sos.locating') : t('sos.loc_btn')}</button>}
          {locErr && <p className="sos-err">{t('sos.loc_err')}</p>}
          {loc && <>
            <p className="sos-ok">{t('sos.loc_ok')}: <a href={link} target="_blank" rel="noopener noreferrer">{loc.lat}, {loc.lng}</a></p>
            <div className="sos-row">
              <a className="btn ghost small" target="_blank" rel="noopener noreferrer" href={`https://wa.me/?text=${encodeURIComponent(shareText)}`}><MessageCircle size={15} /> {t('sos.whatsapp')}</a>
              <a className="btn ghost small" href={`sms:?&body=${encodeURIComponent(shareText)}`}><Send size={15} /> {t('sos.sms')}</a>
              {navigator.share && <button type="button" className="btn ghost small" onClick={share}><Share2 size={15} /> {t('sos.share')}</button>}
              <button type="button" className="btn ghost small" onClick={copy}><Copy size={15} /> {copied ? t('common.copied') : t('sos.copy')}</button>
            </div></>}
        </div>

        <button type="button" className="btn danger wide" onClick={alertTeam} disabled={sending || sent}><Siren size={17} /> {sending ? t('sos.alert_sending') : t('sos.alert_btn')}</button>
        <small className="muted">{t('sos.alert_note')}</small>

        <div className="sos-card tips"><h3>{t('sos.tips_title')}</h3>
          <ul>{[1, 2, 3, 4, 5].map(i => <li key={i}>{t(`sos.tip${i}`)}</li>)}</ul></div>
      </div>
    </div>}
  </>
}
