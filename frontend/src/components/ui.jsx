import { useEffect, useRef, useState } from 'react'
import { Check, ClipboardList, Heart, Mic, Square, Type, Volume2, X, AlertTriangle } from 'lucide-react'
import { LANGS, useI18n } from '../i18n'
import { canListen, canSpeak, speak, startListening, stopSpeaking } from '../speech'

export function Brand() {
  const { t } = useI18n()
  return <div className="brand"><div className="brand-mark"><Heart size={21} fill="currentColor" /></div><div><strong>JANANI</strong><span>{t('app.tagline')}</span></div></div>
}

export function Pill({ children, tone = 'neutral' }) { return <span className={`pill ${tone}`}>{children}</span> }

export function Field({ label, children, hint, className = '' }) {
  return <label className={`field ${className}`}><span>{label}</span>{children}{hint && <small>{hint}</small>}</label>
}

export function Stat({ icon: Icon, label, value, tone = 'mint', caption }) {
  return <div className="stat-card"><div className={`stat-icon ${tone}`}><Icon size={19} /></div><div><span className="stat-label">{label}</span><strong>{value ?? 0}</strong>{caption && <small>{caption}</small>}</div></div>
}

export function Empty({ title, text, icon: Icon = ClipboardList }) {
  return <div className="empty"><Icon size={30} /><strong>{title}</strong><span>{text}</span></div>
}

export function Skeleton({ lines = 3 }) {
  return <div className="skeleton-block" aria-hidden="true">{Array.from({ length: lines }).map((_, i) => <div key={i} className="skeleton-line" style={{ width: `${92 - i * 14}%` }} />)}</div>
}

export function LangSwitcher({ variant = 'default' }) {
  const { lang, setLang, t } = useI18n()
  return <div className={`lang-switch ${variant}`} role="group" aria-label={t('a11y.language')}>
    {LANGS.map(l => <button type="button" key={l.code} className={lang === l.code ? 'active' : ''} aria-pressed={lang === l.code} onClick={() => setLang(l.code)} lang={l.code}>{variant === 'compact' ? l.short : l.label}</button>)}
  </div>
}

export function TextSizeToggle() {
  const { t } = useI18n()
  const [large, setLarge] = useState(() => { try { return localStorage.getItem('janani_large') === '1' } catch { return false } })
  useEffect(() => {
    document.documentElement.classList.toggle('large-text', large)
    try { localStorage.setItem('janani_large', large ? '1' : '0') } catch { /* ignore */ }
  }, [large])
  return <button type="button" className={`icon-button text-size ${large ? 'on' : ''}`} aria-pressed={large} title={t('a11y.large_text')} aria-label={t('a11y.large_text')} onClick={() => setLarge(v => !v)}><Type size={17} /></button>
}

// Mic button: speak instead of typing. Calls onText(finalTranscript).
export function MicButton({ onText, className = '', onNotice }) {
  const { t, speech } = useI18n()
  const [listening, setListening] = useState(false)
  const stopRef = useRef(null)
  useEffect(() => () => stopRef.current?.(), [])
  if (!canListen) return null
  function toggle() {
    if (listening) { stopRef.current?.(); return }
    stopSpeaking()
    setListening(true)
    stopRef.current = startListening({
      lang: speech,
      onFinal: text => onText(text),
      onEnd: () => setListening(false),
      onError: code => {
        setListening(false)
        if (code === 'denied') onNotice?.(t('voice.denied'))
        else if (code === 'no-speech') onNotice?.(t('voice.no_speech'))
      },
    })
  }
  return <button type="button" className={`mic-btn ${listening ? 'listening' : ''} ${className}`} onClick={toggle} aria-pressed={listening}
    title={listening ? t('voice.stop') : t('voice.speak')} aria-label={listening ? t('voice.stop') : t('voice.speak')}>
    {listening ? <Square size={15} fill="currentColor" /> : <Mic size={17} />}
    {listening && <span className="mic-label">{t('voice.listening')}</span>}
  </button>
}

export function SpeakButton({ text, label, className = '' }) {
  const { t, speech } = useI18n()
  const [on, setOn] = useState(false)
  useEffect(() => () => { if (on) stopSpeaking() }, [on])
  if (!canSpeak) return null
  function toggle() {
    if (on) { stopSpeaking(); setOn(false); return }
    setOn(true)
    speak(text, speech, () => setOn(false))
  }
  return <button type="button" className={`speak-btn ${on ? 'on' : ''} ${className}`} onClick={toggle} aria-pressed={on} aria-label={label || t('common.listen')}>
    {on ? <Square size={13} fill="currentColor" /> : <Volume2 size={15} />}<span>{on ? t('common.stop') : (label || t('common.listen'))}</span>
  </button>
}

// Text area / input with a built-in microphone.
export function VoiceTextarea({ value, onChange, onNotice, ...props }) {
  return <div className="voice-wrap">
    <textarea value={value} onChange={e => onChange(e.target.value)} {...props} />
    <MicButton className="voice-corner" onNotice={onNotice} onText={text => onChange(value ? `${value} ${text}` : text)} />
  </div>
}

export function Toast({ message, tone = 'success', onClose }) {
  useEffect(() => {
    if (!message) return undefined
    const id = window.setTimeout(onClose, tone === 'error' ? 8000 : 6000)
    return () => window.clearTimeout(id)
  }, [message, tone, onClose])
  if (!message) return null
  const Icon = tone === 'error' ? AlertTriangle : Check
  return <div className={`toast ${tone}`} role={tone === 'error' ? 'alert' : 'status'}><Icon size={17} /><span>{message}</span><button type="button" onClick={onClose} aria-label="Close"><X size={15} /></button></div>
}

const URL_RE = /(https?:\/\/[^\s]+)/g
export function Linkify({ text }) {
  return <>{String(text).split(URL_RE).map((part, i) => /^https?:\/\//.test(part)
    ? <a key={i} href={part} target="_blank" rel="noopener noreferrer">{part}</a> : part)}</>
}

// Renders "• bullet" lines as a list and other lines as paragraphs.
export function FormattedText({ text }) {
  const lines = String(text || '').split('\n').filter(l => l.trim())
  const blocks = []
  lines.forEach(line => {
    if (line.trim().startsWith('•')) {
      const last = blocks[blocks.length - 1]
      const item = line.replace(/^\s*•\s*/, '')
      if (last && last.type === 'ul') last.items.push(item); else blocks.push({ type: 'ul', items: [item] })
    } else blocks.push({ type: 'p', text: line })
  })
  return <>{blocks.map((b, i) => b.type === 'ul'
    ? <ul key={i}>{b.items.map((it, j) => <li key={j}>{it}</li>)}</ul> : <p key={i}>{b.text}</p>)}</>
}
