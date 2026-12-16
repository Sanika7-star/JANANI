import { useCallback, useEffect, useRef, useState } from 'react'
import { Bot, PhoneCall, Send, Trash2, User } from 'lucide-react'
import { request } from '../api'
import { useI18n } from '../i18n'
import { FormattedText, MicButton, SpeakButton } from './ui'

export default function Chatbot({ token, onNotice }) {
  const { t, lang } = useI18n()
  const [messages, setMessages] = useState([])
  const [input, setInput] = useState('')
  const [busy, setBusy] = useState(false)
  const [topics, setTopics] = useState([])
  const endRef = useRef(null)

  useEffect(() => {
    let alive = true
    request(`/api/chat/topics?lang=${lang}`, { token }).then(d => alive && setTopics(d)).catch(() => {})
    return () => { alive = false }
  }, [lang, token])

  useEffect(() => { endRef.current?.scrollIntoView({ behavior: 'smooth', block: 'end' }) }, [messages, busy])

  const send = useCallback(async raw => {
    const text = (raw ?? '').trim()
    if (!text || busy) return
    setMessages(m => [...m, { role: 'user', text }])
    setInput('')
    setBusy(true)
    try {
      const res = await request('/api/chat', { method: 'POST', token, body: JSON.stringify({ message: text, lang }) })
      setMessages(m => [...m, { role: 'bot', ...res }])
    } catch {
      setMessages(m => [...m, { role: 'bot', type: 'error', text: t('chat.error') }])
    } finally { setBusy(false) }
  }, [busy, lang, t, token])

  return <section className="panel chat-panel">
    <div className="chat-head">
      <div className="chat-avatar"><Bot size={22} /></div>
      <div><strong>{t('head.assistant')}</strong><small>{t('chat.sub')}</small></div>
      {messages.length > 0 && <button type="button" className="text-button" onClick={() => setMessages([])}><Trash2 size={14} /> {t('chat.clear')}</button>}
    </div>

    <div className="chat-log" aria-live="polite">
      <div className="bubble bot"><div className="bubble-avatar"><Bot size={16} /></div>
        <div className="bubble-body"><p>{t('chat.welcome')}</p></div></div>
      {messages.map((m, i) => m.role === 'user'
        ? <div key={i} className="bubble user"><div className="bubble-body"><p>{m.text}</p></div><div className="bubble-avatar"><User size={16} /></div></div>
        : <div key={i} className={`bubble bot ${m.type === 'urgent' ? 'urgent' : ''}`}>
          <div className="bubble-avatar"><Bot size={16} /></div>
          <div className="bubble-body">
            {m.title && <strong className="bubble-title">{m.title}</strong>}
            <FormattedText text={m.text} />
            {m.type === 'urgent' && <div className="triage-calls">
              <a className="btn danger small" href="tel:108"><PhoneCall size={15} /> {t('triage.call108')}</a>
              <a className="btn ghost small" href="tel:112"><PhoneCall size={15} /> {t('triage.call112')}</a>
            </div>}
            {m.type === 'answer' && m.triage?.signs?.length > 0 && <p className="bubble-mild">{t('chat.mild')}</p>}
            <div className="bubble-tools"><SpeakButton text={m.text} /></div>
            {m.related?.length > 0 && <div className="chips related"><span>{t('chat.related')}</span>{m.related.map(r => <button type="button" key={r.id} className="chip" onClick={() => send(r.question)}>{r.title}</button>)}</div>}
          </div>
        </div>)}
      {busy && <div className="bubble bot"><div className="bubble-avatar"><Bot size={16} /></div><div className="bubble-body typing" aria-label={t('chat.thinking')}><i /><i /><i /></div></div>}
      <div ref={endRef} />
    </div>

    {topics.length > 0 && <div className="chat-topics"><small>{t('chat.topics')}</small><div className="chips">
      {topics.map(tp => <button type="button" key={tp.id} className="chip" onClick={() => send(tp.question)} disabled={busy}>{tp.title}</button>)}
    </div></div>}

    <form className="chat-input" onSubmit={e => { e.preventDefault(); send(input) }}>
      <input value={input} onChange={e => setInput(e.target.value)} placeholder={t('chat.placeholder')} aria-label={t('chat.placeholder')} maxLength={600} />
      <MicButton onNotice={onNotice} onText={text => send(text)} />
      <button className="btn primary send" disabled={busy || !input.trim()} aria-label={t('chat.send')}><Send size={17} /><span>{t('chat.send')}</span></button>
    </form>
    <p className="disclaimer">{t('chat.disclaimer')}</p>
  </section>
}
