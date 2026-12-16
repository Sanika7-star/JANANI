import { createContext, useCallback, useContext, useEffect, useMemo, useState } from 'react'
import en from './en'
import hi from './hi'
import mr from './mr'

const DICTS = { en, hi, mr }

export const LANGS = [
  { code: 'en', label: 'English', short: 'EN', locale: 'en-IN-u-nu-latn', speech: 'en-IN' },
  { code: 'hi', label: 'हिन्दी', short: 'हिं', locale: 'hi-IN-u-nu-latn', speech: 'hi-IN' },
  { code: 'mr', label: 'मराठी', short: 'मरा', locale: 'mr-IN-u-nu-latn', speech: 'mr-IN' },
]

function detectLanguage() {
  try {
    const saved = localStorage.getItem('janani_lang')
    if (saved && DICTS[saved]) return saved
  } catch { /* storage may be blocked */ }
  const browser = (navigator.language || 'en').slice(0, 2).toLowerCase()
  return DICTS[browser] ? browser : 'en'
}

const I18nContext = createContext(null)

export function I18nProvider({ children }) {
  const [lang, setLangState] = useState(detectLanguage)
  const setLang = useCallback(code => {
    setLangState(code)
    try { localStorage.setItem('janani_lang', code) } catch { /* ignore */ }
  }, [])
  useEffect(() => { document.documentElement.lang = lang }, [lang])

  const t = useCallback((key, params) => {
    let text = DICTS[lang][key] ?? DICTS.en[key] ?? key
    if (params) text = text.replace(/\{(\w+)\}/g, (match, name) => (params[name] ?? match))
    return text
  }, [lang])

  const meta = LANGS.find(l => l.code === lang)
  const value = useMemo(() => ({ lang, setLang, t, locale: meta.locale, speech: meta.speech }), [lang, setLang, t, meta])
  return <I18nContext.Provider value={value}>{children}</I18nContext.Provider>
}

export const useI18n = () => useContext(I18nContext)
export const hasKey = (code, key) => Object.prototype.hasOwnProperty.call(DICTS[code] || {}, key)
