// Browser voice features (no server, no extra libraries):
//  - SpeechRecognition  -> speak instead of typing (Chrome / Edge / Android; en-IN, hi-IN, mr-IN)
//  - speechSynthesis    -> read answers aloud
const SR = typeof window !== 'undefined' ? (window.SpeechRecognition || window.webkitSpeechRecognition) : null
export const canListen = Boolean(SR)
export const canSpeak = typeof window !== 'undefined' && 'speechSynthesis' in window

export function startListening({ lang, onFinal, onInterim, onEnd, onError }) {
  if (!SR) { onError?.('unsupported'); return () => {} }
  const rec = new SR()
  rec.lang = lang
  rec.interimResults = true
  rec.continuous = false
  rec.maxAlternatives = 1
  let heard = false
  rec.onresult = e => {
    let interim = ''
    let final = ''
    for (let i = e.resultIndex; i < e.results.length; i += 1) {
      const piece = e.results[i][0].transcript
      if (e.results[i].isFinal) final += piece
      else interim += piece
    }
    if (interim) onInterim?.(interim.trim())
    if (final) { heard = true; onFinal?.(final.trim()) }
  }
  rec.onerror = e => onError?.(e.error === 'not-allowed' || e.error === 'service-not-allowed' ? 'denied' : e.error)
  rec.onend = () => { if (!heard) onError?.('no-speech'); onEnd?.() }
  try { rec.start() } catch { onError?.('start') }
  return () => { try { rec.stop() } catch { /* already stopped */ } }
}

function pickVoice(lang) {
  const voices = window.speechSynthesis.getVoices()
  const prefix = lang.slice(0, 2).toLowerCase()
  let voice = voices.find(v => v.lang.toLowerCase().startsWith(prefix))
  // Marathi shares the Devanagari script with Hindi; fall back to a Hindi voice if no Marathi voice is installed.
  if (!voice && prefix === 'mr') voice = voices.find(v => v.lang.toLowerCase().startsWith('hi'))
  return voice
}

export function speak(text, lang, onEnd) {
  if (!canSpeak || !text) { onEnd?.(); return false }
  window.speechSynthesis.cancel()
  const clean = text.replace(/[•⚠️]/g, ' ').replace(/\s+/g, ' ').trim()
  const utterance = new SpeechSynthesisUtterance(clean)
  const voice = pickVoice(lang)
  utterance.lang = voice ? voice.lang : lang
  if (voice) utterance.voice = voice
  utterance.rate = 0.92
  utterance.onend = () => onEnd?.()
  utterance.onerror = () => onEnd?.()
  window.speechSynthesis.speak(utterance)
  return true
}

export function stopSpeaking() {
  if (canSpeak) window.speechSynthesis.cancel()
}
