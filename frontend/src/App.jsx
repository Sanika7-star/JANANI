import { useCallback, useEffect, useMemo, useState } from 'react'
import {
  Activity, AlertTriangle, Bell, Bot, CalendarClock, CalendarDays, CalendarHeart, Check, CheckCircle2, ChevronRight,
  ClipboardCheck, ClipboardList, ExternalLink, Heart, Hospital, Landmark, LayoutDashboard, LoaderCircle, LocateFixed,
  LogOut, MapPin, Menu, Navigation, Plus, RefreshCw, Search, ShieldCheck, Stethoscope, UserRound, Users, X,
} from 'lucide-react'
import { ApiError, request } from './api'
import { hasKey, useI18n } from './i18n'
import { eddFromLmp, fmtDate, fmtDateTime, parseAi, prettyFallback, priorityTone, statusTone, timeSlug, weeksFromLmp } from './utils'
import { Brand, Empty, Field, LangSwitcher, Linkify, Pill, Skeleton, Stat, TextSizeToggle, Toast, VoiceTextarea } from './components/ui'
import TriageCard, { AiChip } from './components/TriageCard'
import { CaseTimelineBody, MotherTimelinePage, TimelineSummary } from './components/Timeline'
import Chatbot from './components/Chatbot'
import Schemes from './components/Schemes'
import SOS from './components/SOS'

const DEMO = [
  { role: 'mother', username: 'mother@janani.local', password: 'Mother123!' },
  { role: 'nurse', username: 'nurse@janani.local', password: 'Nurse123!' },
  { role: 'asha', username: 'asha@janani.local', password: 'Asha123!' },
  { role: 'asha', username: 'asha2@janani.local', password: 'Asha123!' },
]
const EMPTY_REG = { full_name: '', phone: '', village: '', address: '', latitude: '', longitude: '', lmp_date: '', pregnancy_stage: '', concern: '', preferred_contact_time: '', hospital_name: '', hospital_area: '', hospital_phone: '' }

export default function App() {
  const { t, lang, locale } = useI18n()
  const [token, setToken] = useState(() => { try { return localStorage.getItem('janani_token') || '' } catch { return '' } })
  const [user, setUser] = useState(null)
  const [dashboard, setDashboard] = useState(null)
  const [workers, setWorkers] = useState([])
  const [camps, setCamps] = useState([])
  const [villageSummary, setVillageSummary] = useState([])
  const [campForm, setCampForm] = useState({ village: '', reason: '', contact_phone: '', preferred_date: '', expected_mothers: 10 })
  const [campEdits, setCampEdits] = useState({})
  const [hospitalLocation, setHospitalLocation] = useState('')
  const [hospitalCoords, setHospitalCoords] = useState(null)
  const [gpsBusy, setGpsBusy] = useState(false)
  const [assignmentSelections, setAssignmentSelections] = useState({})
  const [activeTab, setActiveTab] = useState('dashboard')
  const [selected, setSelected] = useState(null)
  const [search, setSearch] = useState('')
  const [loading, setLoading] = useState(false)
  const [toast, setToast] = useState(null)
  const [loginError, setLoginError] = useState('')
  const [showRegister, setShowRegister] = useState(false)
  const [moreOpen, setMoreOpen] = useState(false)
  const [loginForm, setLoginForm] = useState({ username: DEMO[0].username, password: DEMO[0].password })
  const [registerForm, setRegisterForm] = useState(EMPTY_REG)
  const [liveTriage, setLiveTriage] = useState(null)
  const [reviewForm, setReviewForm] = useState({ priority: 'routine', assessment: '', notes: '', hospital_name: '', hospital_area: '', hospital_phone: '' })
  const [visitForm, setVisitForm] = useState({ visit_status: 'accepted', outcome: '', notes: '' })
  const [motherTl, setMotherTl] = useState(null)

  // ---- helpers -----------------------------------------------------------
  const tk = useCallback((prefix, value) => (hasKey(lang, `${prefix}.${value}`) ? t(`${prefix}.${value}`) : prettyFallback(value)), [lang, t])
  const errText = useCallback(e => {
    if (e instanceof ApiError) {
      if (e.key) return t(e.key)
      if (e.status === 0) return t('n.network')
      return e.message
    }
    return typeof e === 'string' ? e : (e?.message || t('n.request_failed'))
  }, [t])
  const flash = useCallback(message => setToast({ message, tone: 'success' }), [])
  const fail = useCallback(e => setToast({ message: errText(e), tone: 'error' }), [errText])
  const closeToast = useCallback(() => setToast(null), [])

  const clearSession = useCallback(() => {
    try { localStorage.removeItem('janani_token') } catch { /* ignore */ }
    setToken(''); setUser(null); setDashboard(null); setSelected(null); setActiveTab('dashboard'); setMotherTl(null)
  }, [])

  const refresh = useCallback(async (auth = token, silent = false) => {
    if (!auth) return
    if (!silent) setLoading(true)
    try {
      const [me, data] = await Promise.all([request('/api/auth/me', { token: auth }), request('/api/dashboard', { token: auth })])
      setUser(me); setDashboard(data)
      try { setCamps(await request('/api/camps', { token: auth })) } catch { setCamps([]) }
      if (me.role === 'asha' || me.role === 'nurse') {
        try { setVillageSummary(await request('/api/village-summary', { token: auth })) } catch { setVillageSummary([]) }
      } else setVillageSummary([])
      if (me.role === 'nurse') {
        try { setWorkers(await request('/api/workers', { token: auth })) } catch { setWorkers([]) }
      } else setWorkers([])
    } catch (e) {
      if (e.status === 401) clearSession()
      else if (!silent) fail(e)
    } finally { if (!silent) setLoading(false) }
  }, [token, clearSession, fail])

  useEffect(() => {
    if (!token) return undefined
    refresh(token)
    const timer = window.setInterval(() => refresh(token, true), 4000)
    return () => window.clearInterval(timer)
  }, [token, refresh])

  const cases = useMemo(() => dashboard?.cases || [], [dashboard])
  const notifications = dashboard?.notifications || []
  const unread = notifications.filter(n => !n.read_at).length
  const role = user?.role
  const myCase = role === 'mother' ? cases[0] : null

  // mother's timeline for the dashboard hero
  useEffect(() => {
    let alive = true
    if (role !== 'mother' || !myCase?.lmp_date) { setMotherTl(null); return undefined }
    request(`/api/mothers/${myCase.id}/timeline`, { token }).then(d => alive && setMotherTl(d)).catch(() => alive && setMotherTl(null))
    return () => { alive = false }
  }, [role, myCase?.id, myCase?.lmp_date, token, lang])

  // live AI safety check while typing the concern
  useEffect(() => {
    if (!showRegister) return undefined
    const text = registerForm.concern
    if (text.trim().length < 3) { setLiveTriage(null); return undefined }
    const id = window.setTimeout(async () => {
      try {
        setLiveTriage(await request('/api/triage', { method: 'POST', token, body: JSON.stringify({ text, pregnancy_stage: registerForm.pregnancy_stage, lmp_date: registerForm.lmp_date || null }) }))
      } catch { /* preview only */ }
    }, 500)
    return () => window.clearTimeout(id)
  }, [registerForm.concern, registerForm.pregnancy_stage, registerForm.lmp_date, showRegister, token])

  const filteredCases = useMemo(() => cases.filter(c => {
    const q = search.toLowerCase().trim()
    return !q || [c.full_name, c.village, c.concern, c.priority, c.status, c.assigned_asha_name, tk('priority', c.priority), tk('status', c.status)].some(v => (v || '').toLowerCase().includes(q))
  }), [cases, search, tk])

  // ---- actions -----------------------------------------------------------
  async function login(e) {
    e.preventDefault(); setLoading(true); setLoginError('')
    try {
      const result = await request('/api/auth/login', { method: 'POST', body: JSON.stringify(loginForm) })
      try { localStorage.setItem('janani_token', result.access_token) } catch { /* ignore */ }
      setToken(result.access_token); setUser(result.user); setActiveTab('dashboard'); flash(t('n.welcome', { name: result.user.full_name }))
    } catch (err) { setLoginError(errText(err)) } finally { setLoading(false) }
  }
  async function logout() {
    try { if (token) await request('/api/auth/logout', { method: 'POST', token }) } catch { /* ignore */ }
    clearSession(); setToast(null); setMoreOpen(false)
  }
  const regPayload = () => ({
    ...registerForm, mother_id: undefined,
    lmp_date: registerForm.lmp_date || null,
    latitude: registerForm.latitude === '' ? null : Number(registerForm.latitude),
    longitude: registerForm.longitude === '' ? null : Number(registerForm.longitude),
  })
  async function createCase(e) {
    e.preventDefault(); setLoading(true)
    try {
      const result = await request('/api/mothers', { method: 'POST', token, body: JSON.stringify(regPayload()) })
      flash(t('reg.saved', { id: result.id ?? '' }))
      setRegisterForm(EMPTY_REG); setShowRegister(false); setActiveTab('cases'); await refresh()
    } catch (err) { fail(err) } finally { setLoading(false) }
  }
  async function updateCase(e) {
    e.preventDefault(); setLoading(true)
    try {
      await request(`/api/mothers/${registerForm.mother_id}`, { method: 'PATCH', token, body: JSON.stringify(regPayload()) })
      flash(t('reg.updated')); setShowRegister(false); setActiveTab('cases'); await refresh()
    } catch (err) { fail(err) } finally { setLoading(false) }
  }
  async function saveReview(e) {
    e.preventDefault(); if (!selected) return
    setLoading(true)
    try {
      const result = await request(`/api/mothers/${selected.id}/review`, { method: 'POST', token, body: JSON.stringify(reviewForm) })
      const m = result.assignment_message
      const msg = reviewForm.priority === 'emergency' ? t('n.emergency_flagged')
        : m && /no eligible/i.test(m) ? t('n.no_worker') : m && /assigned/i.test(m) ? t('n.assigned_auto') : t('n.review_saved')
      flash(msg); setSelected(null); await refresh()
    } catch (err) { fail(err) } finally { setLoading(false) }
  }
  async function saveVisit(e) {
    e.preventDefault(); if (!selected) return
    setLoading(true)
    try {
      await request(`/api/mothers/${selected.id}/visit`, { method: 'PATCH', token, body: JSON.stringify(visitForm) })
      flash(t('visit.saved')); setSelected(null); await refresh()
    } catch (err) { fail(err) } finally { setLoading(false) }
  }
  async function saveHospital(e) {
    e.preventDefault(); if (!selected) return
    setLoading(true)
    try {
      await request(`/api/mothers/${selected.id}/hospital`, { method: 'PATCH', token, body: JSON.stringify({ hospital_name: reviewForm.hospital_name, hospital_area: reviewForm.hospital_area, hospital_phone: reviewForm.hospital_phone }) })
      flash(t('n.hospital_saved')); setSelected(null); await refresh()
    } catch (err) { fail(err) } finally { setLoading(false) }
  }
  async function markRead(id) {
    try { await request(`/api/notifications/${id}/read`, { method: 'POST', token }); await refresh(token, true) } catch (err) { fail(err) }
  }
  async function manualAssign(caseId) {
    const ashaId = assignmentSelections[caseId]
    if (!ashaId) { fail(t('n.choose_asha')); return }
    setLoading(true)
    try {
      await request(`/api/mothers/${caseId}/assign?asha_id=${encodeURIComponent(ashaId)}`, { method: 'POST', token })
      flash(t('n.assigned', { id: caseId })); setSelected(null); await refresh()
    } catch (err) { fail(err) } finally { setLoading(false) }
  }
  async function submitCampRequest(e) {
    e.preventDefault(); setLoading(true)
    try {
      const result = await request('/api/camps', { method: 'POST', token, body: JSON.stringify({ ...campForm, expected_mothers: Number(campForm.expected_mothers) }) })
      flash(t('n.camp_submitted', { id: result.id }))
      setCampForm({ village: user?.village || '', reason: '', contact_phone: user?.phone || '', preferred_date: '', expected_mothers: 10 })
      await refresh()
    } catch (err) { fail(err) } finally { setLoading(false) }
  }
  async function updateCamp(camp, status) {
    const edit = campEdits[camp.id] || {}
    setLoading(true)
    try {
      await request(`/api/camps/${camp.id}`, { method: 'PATCH', token, body: JSON.stringify({ status, review_notes: edit.review_notes ?? camp.review_notes ?? '', scheduled_date: edit.scheduled_date ?? camp.scheduled_date ?? '', venue: edit.venue ?? camp.venue ?? '' }) })
      flash(t('n.camp_updated', { id: camp.id, status: tk('status', status) })); await refresh()
    } catch (err) { fail(err) } finally { setLoading(false) }
  }
  function useHospitalGps() {
    if (!navigator.geolocation) { fail(t('hosp.err_no_gps')); return }
    setGpsBusy(true)
    navigator.geolocation.getCurrentPosition(pos => {
      const coords = { lat: pos.coords.latitude, lon: pos.coords.longitude }
      setHospitalCoords(coords); setHospitalLocation(`${coords.lat.toFixed(5)}, ${coords.lon.toFixed(5)}`); setGpsBusy(false)
    }, () => { setGpsBusy(false); fail(t('hosp.err_gps')) }, { enableHighAccuracy: true, timeout: 10000 })
  }
  function openHospitalSearch() {
    if (!hospitalLocation.trim() && !hospitalCoords) { fail(t('hosp.err_enter')); return }
    const q = hospitalCoords ? `hospitals near ${hospitalCoords.lat},${hospitalCoords.lon}` : `hospitals near ${hospitalLocation.trim()}`
    window.open(`https://www.google.com/maps/search/${encodeURIComponent(q)}`, '_blank', 'noopener,noreferrer')
  }

  function go(tab) { setActiveTab(tab); setSelected(null); setShowRegister(false); setMoreOpen(false); window.scrollTo({ top: 0 }) }
  function startRegister() {
    setRegisterForm({ ...EMPTY_REG, full_name: role === 'mother' ? user.full_name : '', phone: user.phone || '', village: user.village || '' })
    setShowRegister(true); setActiveTab('cases'); setMoreOpen(false)
  }
  function openReview(c) {
    setReviewForm({ priority: c.priority === 'pending' ? 'routine' : c.priority, assessment: c.concern || '', notes: c.nurse_notes || '', hospital_name: c.hospital_name || '', hospital_area: c.hospital_area || '', hospital_phone: c.hospital_phone || '' })
    setSelected({ ...c, modal: 'review' })
  }
  function openHospital(c) {
    setReviewForm({ priority: c.priority || 'routine', assessment: c.concern || '', notes: c.nurse_notes || '', hospital_name: c.hospital_name || '', hospital_area: c.hospital_area || '', hospital_phone: c.hospital_phone || '' })
    setSelected({ ...c, modal: 'hospital' })
  }
  function openVisit(c) {
    setVisitForm({ visit_status: c.visit_status === 'assigned' ? 'accepted' : (c.visit_status || 'accepted'), outcome: c.visit_outcome || '', notes: c.visit_notes || '' })
    setSelected({ ...c, modal: 'visit' })
  }
  function openMotherEdit(c) {
    setRegisterForm({
      full_name: c.full_name || '', phone: c.phone || '', village: c.village || '', address: c.address || '',
      latitude: c.latitude ?? '', longitude: c.longitude ?? '', lmp_date: c.lmp_date || '', pregnancy_stage: c.pregnancy_stage || '',
      concern: c.concern || '', preferred_contact_time: c.preferred_contact_time || '',
      hospital_name: c.hospital_name || '', hospital_area: c.hospital_area || '', hospital_phone: c.hospital_phone || '', mother_id: c.id,
    })
    setShowRegister(true); setSelected(null); setActiveTab('cases')
  }
  function setLmp(value) {
    setRegisterForm(f => {
      const w = value ? weeksFromLmp(value) : null
      return { ...f, lmp_date: value, pregnancy_stage: w != null ? `${w} weeks` : f.pregnancy_stage }
    })
  }

  // ---- notification text -------------------------------------------------
  function notifText(n) {
    let p = {}
    try { p = n.params ? JSON.parse(n.params) : {} } catch { p = {} }
    const base = `notif.${n.key}`
    if (!n.key || !hasKey(lang, `${base}.title`)) return { title: n.title, msg: n.message }
    const q = { ...p }
    if (q.priority) q.priority = tk('priority', q.priority)
    if (q.status) q.status = tk('status', q.status)
    if (q.date) q.date = fmtDate(q.date, locale)
    let msgKey = `${base}.msg`
    if (n.key === 'reminder') {
      msgKey = p.milestone === 'pmsma' ? `${base}.msg_pmsma` : p.stage === 'due' ? `${base}.msg_due` : `${base}.msg_soon`
      if (p.milestone && hasKey(lang, `ms.${p.milestone}.title`)) q.milestone = t(`ms.${p.milestone}.title`)
    }
    return { title: t(`${base}.title`), msg: t(msgKey, q) }
  }

  // ---- login screen ------------------------------------------------------
  if (!token || !user) {
    if (token && !user) return <div className="boot"><Brand /><Skeleton lines={3} /></div>
    return <div className="login-shell">
      <div className="login-left">
        <div className="login-top"><Brand /><Pill tone="success">{t('login.badge')}</Pill></div>
        <div className="login-hero"><div className="hero-orbit orbit-one"></div><div className="hero-orbit orbit-two"></div>
          <div className="hero-symbol"><Heart size={58} fill="currentColor" /></div>
          <span className="eyebrow">{t('login.eyebrow')}</span><h1>{t('login.hero_title')}</h1><p>{t('login.hero_text')}</p>
          <div className="login-chips"><span><ShieldCheck size={16} /> {t('login.f_roles')}</span><span><Bot size={16} /> {t('login.f_ai')}</span><span><Activity size={16} /> {t('login.f_lang')}</span></div>
        </div>
        <div className="login-foot">{t('login.foot')}</div>
      </div>
      <div className="login-right">
        <div className="login-tools"><LangSwitcher /><TextSizeToggle /></div>
        <form className="login-card" onSubmit={login}>
          <div className="small-mark"><Heart size={20} /></div><span className="eyebrow">{t('login.welcome')}</span><h2>{t('login.title')}</h2><p className="muted">{t('login.sub')}</p>
          {loginError && <div className="alert error" role="alert"><AlertTriangle size={17} />{loginError}</div>}
          <Field label={t('login.username')}><input required autoComplete="username" value={loginForm.username} onChange={e => setLoginForm({ ...loginForm, username: e.target.value })} /></Field>
          <Field label={t('login.password')}><input required type="password" autoComplete="current-password" value={loginForm.password} onChange={e => setLoginForm({ ...loginForm, password: e.target.value })} /></Field>
          <button className="btn primary wide" disabled={loading}>{loading ? <LoaderCircle className="spin" size={18} /> : null} {t('login.signin')}</button>
          <div className="demo-title">{t('login.demo_title')} <span>{t('login.demo_hint')}</span></div>
          <div className="demo-accounts">{DEMO.map(d => <button type="button" key={d.username} className={`demo-account ${loginForm.username === d.username ? 'chosen' : ''}`} onClick={() => setLoginForm({ username: d.username, password: d.password })}>
            <span className="demo-icon">{d.role === 'mother' ? <Heart size={16} /> : d.role === 'nurse' ? <Stethoscope size={16} /> : <MapPin size={16} />}</span>
            <span><strong>{d.username.startsWith('asha2') ? t('login.asha2') : t(`role.${d.role}`)}</strong><small>{d.username}</small></span></button>)}</div>
          <small className="muted login-note">{t('login.demo_note')}</small>
        </form>
      </div>
    </div>
  }

  // ---- logged-in shell ---------------------------------------------------
  const roleName = t(`role.${role}`)
  const nav = [
    { id: 'dashboard', label: t('nav.dashboard'), icon: LayoutDashboard },
    { id: 'cases', label: t(`nav.case_${role}`), icon: role === 'mother' ? Heart : ClipboardList },
    ...(role === 'mother' ? [
      { id: 'timeline', label: t('nav.timeline'), icon: CalendarHeart },
      { id: 'assistant', label: t('nav.assistant'), icon: Bot },
      { id: 'schemes', label: t('nav.schemes'), icon: Landmark },
    ] : []),
    { id: 'camps', label: t(role === 'mother' ? 'nav.camp_mother' : 'nav.camp_staff'), icon: CalendarDays },
    { id: 'hospitals', label: t('nav.hospitals'), icon: Hospital },
    ...(role !== 'mother' ? [{ id: 'village', label: t('nav.village'), icon: MapPin }] : []),
    { id: 'notifications', label: t('nav.notifications'), icon: Bell, badge: unread },
  ]
  const bottomIds = role === 'mother' ? ['dashboard', 'timeline', 'assistant', 'notifications'] : ['dashboard', 'cases', 'camps', 'notifications']
  const bottomNav = nav.filter(n => bottomIds.includes(n.id))
  const moreNav = nav.filter(n => !bottomIds.includes(n.id))
  const counts = dashboard?.counts || {}
  const attention = cases.filter(c => c.priority === 'emergency' || c.priority === 'high' || ['emergency', 'high'].includes(parseAi(c)?.priority) && c.priority === 'pending')
  const aiDist = ['routine', 'medium', 'high', 'emergency'].map(p => ({ p, n: cases.filter(c => (parseAi(c)?.priority || 'routine') === p).length }))
  const aiMax = Math.max(1, ...aiDist.map(d => d.n))
  const headTitle = activeTab === 'cases' ? t(`head.case_${role}`) : t(`head.${activeTab === 'dashboard' ? 'dashboard' : activeTab}`)
  const canRegister = role === 'nurse' || (role === 'mother' && !cases.length)
  const firstLoad = !dashboard

  return <div className="app-shell">
    <a href="#main" className="skip-link">{t('a11y.skip')}</a>
    <header className="topbar"><Brand />
      <div className="topbar-right">
        <span className="live-dot"></span><span className="topbar-label">{t('top.connected', { role: roleName })}</span>
        <LangSwitcher variant="compact" /><TextSizeToggle />
        <button className="icon-button" title={t('common.refresh')} aria-label={t('common.refresh')} onClick={() => refresh()}><RefreshCw size={17} className={loading ? 'spin' : ''} /></button>
        <button className="profile-button" onClick={logout} title={t('top.signout')} aria-label={t('top.signout')}><span className="avatar">{(user.full_name || 'J')[0]}</span><span className="profile-name"><strong>{user.full_name}</strong><small>{user.username}</small></span><LogOut size={16} /></button>
      </div>
    </header>
    <div className="app-body">
      <aside className="sidebar" aria-label={t('a11y.nav')}>
        <div className="side-user"><div className="avatar large">{(user.full_name || 'J')[0]}</div><div><strong>{t('side.dashboard_of', { role: roleName })}</strong><small>{t('side.personal')}</small></div></div>
        <div className="side-section">{t('side.workspace')}</div>
        <nav>{nav.map(n => <button key={n.id} className={`nav-item ${activeTab === n.id ? 'active' : ''}`} aria-current={activeTab === n.id ? 'page' : undefined} onClick={() => go(n.id)}><n.icon size={18} /><span>{n.label}</span>{n.badge > 0 && <i>{n.badge}</i>}</button>)}</nav>
        {(role === 'mother' || role === 'nurse') && <button className="btn primary sidebar-cta" onClick={startRegister}><Plus size={17} /> {t('side.new_reg')}</button>}
        <div className="sidebar-bottom"><div className="privacy-note"><ShieldCheck size={17} /><div><strong>{t('side.privacy_title')}</strong><small>{t('side.privacy_text')}</small></div></div></div>
      </aside>

      <main className="main-content" id="main">
        <div className="page-heading">
          <div><span className="eyebrow">{t('head.hi', { name: user.full_name.toUpperCase() })}</span><h1>{headTitle}</h1><p>{t(`head.sub_${role}`)}</p></div>
          {canRegister && <button className="btn primary" onClick={startRegister}><Plus size={17} /> {t('side.new_reg')}</button>}
        </div>
        <div className="safety-banner"><div className="safety-icon"><AlertTriangle size={18} /></div><div><strong>{t('safety.title')}</strong><p>{t('safety.text')}</p></div></div>

        {firstLoad && <section className="panel"><Skeleton lines={4} /></section>}

        {!firstLoad && activeTab === 'dashboard' && <>
          {role === 'mother' && <section className="hero-card">
            {motherTl ? <>
              <TimelineSummary tl={motherTl} />
              {motherTl.next && <button type="button" className="hero-next" onClick={() => go('timeline')}>
                <span className="eyebrow">{t('mh.next_up')}</span><strong>{t(`ms.${motherTl.next.id}.title`)}</strong><small>{t('tl.week_range', { a: motherTl.next.start_week, b: motherTl.next.end_week })}</small><ChevronRight size={16} /></button>}
            </> : <div className="hero-setup"><div className="hero-setup-icon"><CalendarHeart size={28} /></div>
              <div><h2>{t('mh.setup_title')}</h2><p>{t('mh.setup_text')}</p></div>
              <button className="btn primary" onClick={() => go('timeline')}>{t('mh.setup_cta')}</button></div>}
            {myCase && <ol className="stepper" aria-label={t('mh.journey')}>
              {[['registered', true], ['reviewed', myCase.priority && myCase.priority !== 'pending'], ['assigned', !!myCase.assigned_asha_name], ['visited', myCase.visit_status === 'completed']].map(([k, done]) =>
                <li key={k} className={done ? 'done' : ''}><span>{done ? <Check size={14} /> : ''}</span>{t(`step.${k}`)}</li>)}
            </ol>}
          </section>}
          {role === 'mother' && myCase && <TriageCard result={parseAi(myCase)} audience="mother" hideWhenRoutine />}

          <div className="stats-grid">
            {role === 'mother' ? <>
              <Stat icon={Heart} label={t('stat.my_reg')} value={counts.my_cases ? t('stat.saved') : t('stat.not_submitted')} caption={t('stat.only_own')} />
              <Stat icon={Activity} label={t('stat.care_status')} value={tk('status', cases[0]?.status || 'submitted')} tone="blue" caption={t('stat.latest_reg')} />
              <Stat icon={UserRound} label={t('stat.assigned_asha')} value={cases[0]?.assigned_asha_name || t('common.not_assigned')} tone="gold" caption={t('stat.shown_after')} />
              <Stat icon={Hospital} label={t('stat.hospital')} value={cases[0]?.hospital_name || t('stat.to_verify')} tone="rose" caption={cases[0]?.hospital_area || t('stat.nurse_update')} />
            </> : role === 'nurse' ? <>
              <Stat icon={Users} label={t('stat.total')} value={counts.total} caption={t('stat.shared_registry')} />
              <Stat icon={AlertTriangle} label={t('stat.emergency')} value={counts.emergency} tone="rose" caption={t('stat.needs_escalation')} />
              <Stat icon={CalendarClock} label={t('stat.pending')} value={counts.pending} tone="gold" caption={t('stat.awaiting')} />
              <Stat icon={MapPin} label={t('stat.assigned_cases')} value={counts.assigned} tone="blue" caption={t('stat.assigned_to_asha')} />
            </> : <>
              <Stat icon={ClipboardList} label={t('stat.assigned_cases')} value={counts.assigned} caption={t('stat.to_account')} />
              <Stat icon={Activity} label={t('stat.open')} value={counts.open} tone="gold" caption={t('stat.need_follow')} />
              <Stat icon={Check} label={t('stat.completed')} value={counts.completed} tone="blue" caption={t('stat.saved_updates')} />
              <Stat icon={Bell} label={t('stat.notifs')} value={unread} tone="rose" caption={t('stat.updates_team')} />
            </>}
          </div>

          {role === 'mother' && <section className="panel"><div className="panel-heading"><div><h2>{t('mh.quick')}</h2></div></div>
            <div className="qa-grid">
              {[['assistant', Bot, 'qa.assistant'], ['timeline', CalendarHeart, 'qa.timeline'], ['schemes', Landmark, 'qa.schemes'], ['camps', CalendarDays, 'qa.camp']].map(([id, Icon, k]) =>
                <button key={id} className="quick-action" onClick={() => go(id)}><span className="quick-icon"><Icon size={18} /></span><span><strong>{t(k)}</strong><small>{t(`${k}_sub`)}</small></span><ChevronRight size={16} /></button>)}
            </div></section>}

          {role === 'nurse' && <>
            <section className="panel"><div className="panel-heading"><div><h2>{t('dash.ai_overview')}</h2><p>{t('dash.ai_overview_sub')}</p></div><Bot size={22} /></div>
              <div className="ai-dist">{aiDist.map(d => <div key={d.p} className="ai-row"><span>{t(`triage.dist_${d.p}`)}</span><div className="ai-track"><i className={priorityTone(d.p)} style={{ width: `${(d.n / aiMax) * 100}%` }} /></div><b>{d.n}</b></div>)}</div>
              <small className="muted">{t('triage.disclaimer')}</small></section>
            <div className="two-col">
              <section className="panel"><div className="panel-heading"><div><h2>{t('dash.attention')}</h2><p>{t('dash.attention_sub')}</p></div><button className="text-button" onClick={() => go('cases')}>{t('dash.view_registry')} <ChevronRight size={15} /></button></div>
                {attention.length ? attention.slice(0, 5).map(c => <CaseRow key={c.id} c={c} role={role} onOpen={() => openReview(c)} />) : <Empty title={t('dash.no_flags')} text={t('dash.no_flags_text')} />}</section>
              <section className="panel"><div className="panel-heading"><div><h2>{t('dash.quick')}</h2><p>{t('dash.quick_sub')}</p></div></div>
                <QuickAction icon={ClipboardList} title={t('dash.review_regs')} subtitle={t('dash.waiting', { n: counts.pending || 0 })} onClick={() => go('cases')} />
                <QuickAction icon={Users} title={t('dash.asha_workers')} subtitle={t('dash.workers_avail', { n: workers.length })} onClick={() => go('cases')} />
                <QuickAction icon={Bell} title={t('nav.notifications')} subtitle={t('dash.view_updates')} onClick={() => go('notifications')} />
                <div className="capacity-note"><ShieldCheck size={16} /><span>{t('dash.capacity')}</span></div></section>
            </div></>}

          {role === 'mother' && <section className="panel"><div className="panel-heading"><div><h2>{t('dash.my_latest')}</h2><p>{t('dash.shared_nurse')}</p></div>{cases[0] && <button className="text-button" onClick={() => openMotherEdit(cases[0])}>{t('dash.edit_details')} <ChevronRight size={15} /></button>}</div>
            {cases[0] ? <CaseDetail c={cases[0]} role={role} tk={tk} /> : <Empty title={t('dash.no_reg')} text={t('dash.no_reg_text')} />}</section>}

          {role === 'asha' && <>
            <section className="panel"><div className="panel-heading"><div><h2>{t('dash.village_glance')}</h2><p>{t('dash.village_glance_sub')}</p></div><button className="text-button" onClick={() => go('village')}>{t('dash.full_overview')} <ChevronRight size={15} /></button></div>
              {villageSummary.length ? <div className="village-grid">{villageSummary.map(v => <div className="village-tile" key={v.village}><strong>{v.village}</strong><div><span><b>{v.mothers}</b> {t('vil.g_mothers')}</span><span><b>{v.followups}</b> {t('vil.g_follow')}</span><span><b>{v.camp_requests}</b> {t('vil.g_camps')}</span></div></div>)}</div> : <Empty title={t('dash.village_empty')} text={t('dash.village_empty_text')} />}</section>
            <section className="panel"><div className="panel-heading"><div><h2>{t('dash.next_visits')}</h2><p>{t('dash.next_visits_sub')}</p></div><button className="text-button" onClick={() => go('cases')}>{t('common.view_all')} <ChevronRight size={15} /></button></div>
              {cases.slice(0, 5).map(c => <CaseRow key={c.id} c={c} role={role} onOpen={() => openVisit(c)} />)}
              {!cases.length && <Empty title={t('dash.no_visits')} text={t('dash.no_visits_text')} />}</section></>}

          <section className="panel notification-panel"><div className="panel-heading"><div><h2>{t('dash.recent')}</h2><p>{t('dash.recent_sub')}</p></div><button className="text-button" onClick={() => go('notifications')}>{t('dash.all_notifs')} <ChevronRight size={15} /></button></div>
            {notifications.slice(0, 4).map(n => <NotificationRow key={n.id} n={n} text={notifText(n)} onRead={() => markRead(n.id)} />)}
            {!notifications.length && <Empty title={t('dash.uptodate')} text={t('dash.uptodate_text')} />}</section>
        </>}

        {!firstLoad && activeTab === 'cases' && !showRegister && <>
          <div className="filter-bar"><div className="searchbox"><Search size={17} /><input aria-label={t('cases.search')} placeholder={t('cases.search')} value={search} onChange={e => setSearch(e.target.value)} /></div>
            <span className="muted">{t(filteredCases.length === 1 ? 'cases.records_one' : 'cases.records_many', { n: filteredCases.length })}</span></div>
          {filteredCases.length ? <div className="case-list">{filteredCases.map(c => {
            const ai = parseAi(c)
            return <div className="case-card" key={c.id}><div className="case-avatar">{(c.full_name || 'M')[0]}</div>
              <div className="case-main">
                <div className="case-title-line"><h3>{c.full_name}</h3><Pill tone={statusTone(c.priority)}>{tk('priority', c.priority || 'pending')}</Pill><Pill>{tk('status', c.status || 'submitted')}</Pill>{role !== 'mother' && <AiChip ai={ai} />}</div>
                <p>{c.village} · {c.pregnancy_stage}</p><p className="case-concern">{c.concern}</p>
                <div className="case-meta"><span><MapPin size={14} />{c.village}</span><span><CalendarClock size={14} />{fmtDateTime(c.updated_at, locale)}</span>{c.assigned_asha_name && <span><UserRound size={14} />{c.assigned_asha_name}</span>}</div>
                <CaseDetail c={c} role={role} tk={tk} />
              </div>
              <div className="case-actions">
                {role === 'nurse' && <>
                  <button className="btn secondary small" onClick={() => openReview(c)}><Stethoscope size={15} /> {t('case.review')}</button>
                  <button className="btn ghost small" onClick={() => openHospital(c)}><Hospital size={15} /> {t('case.hospital')}</button>
                  {c.priority !== 'emergency' && c.priority !== 'pending' && <div className="assign-control">
                    <select aria-label={t('case.assign_title')} value={assignmentSelections[c.id] || ''} onChange={e => setAssignmentSelections({ ...assignmentSelections, [c.id]: e.target.value })}>
                      <option value="">{t('case.select_asha')}</option>
                      {workers.map(w => <option key={w.id} value={w.id}>{t('case.worker_opt', { name: w.full_name, open: w.open_visits, today: w.assigned_today ?? 0, cap: 5 })}</option>)}
                    </select>
                    <button className="btn ghost small" onClick={() => manualAssign(c.id)} disabled={loading || !assignmentSelections[c.id]} title={t('case.assign_title')}>{t('case.assign')}</button></div>}
                </>}
                {role === 'asha' && <button className="btn secondary small" onClick={() => openVisit(c)}><ClipboardList size={15} /> {t('case.update_visit')}</button>}
                {role === 'mother' && <button className="btn secondary small" onClick={() => openMotherEdit(c)}>{t('case.edit')}</button>}
                {role !== 'mother' && <button className="btn ghost small" onClick={() => setSelected({ ...c, modal: 'timeline' })}><CalendarHeart size={15} /> {t('case.timeline')}</button>}
              </div></div>
          })}</div> : <Empty title={t('cases.empty')} text={t(role === 'asha' ? 'cases.empty_asha' : 'cases.empty_other')} />}
        </>}

        {activeTab === 'cases' && showRegister && <section className="panel form-panel">
          <div className="panel-heading"><div><h2>{t(registerForm.mother_id ? 'reg.title_edit' : 'reg.title')}</h2><p>{t('reg.sub')}</p></div><button className="icon-button" aria-label={t('common.close')} onClick={() => setShowRegister(false)}><X size={18} /></button></div>
          <form className="form-grid" onSubmit={registerForm.mother_id ? updateCase : createCase}>
            <Field label={t('reg.name')}><input required minLength="2" maxLength="120" value={registerForm.full_name} onChange={e => setRegisterForm({ ...registerForm, full_name: e.target.value })} /></Field>
            <Field label={t('reg.phone')}><input required inputMode="tel" value={registerForm.phone} onChange={e => setRegisterForm({ ...registerForm, phone: e.target.value })} /></Field>
            <Field label={t('reg.village')}><input required value={registerForm.village} onChange={e => setRegisterForm({ ...registerForm, village: e.target.value })} /></Field>
            <Field label={t('reg.address')}><input value={registerForm.address} onChange={e => setRegisterForm({ ...registerForm, address: e.target.value })} /></Field>
            <Field label={t('reg.lmp')} hint={registerForm.lmp_date && weeksFromLmp(registerForm.lmp_date) != null ? t('reg.weeks_auto', { w: weeksFromLmp(registerForm.lmp_date), edd: fmtDate(eddFromLmp(registerForm.lmp_date), locale) }) : t('reg.lmp_hint')}>
              <input type="date" max={new Date().toISOString().slice(0, 10)} value={registerForm.lmp_date} onChange={e => setLmp(e.target.value)} /></Field>
            <Field label={t('reg.stage')}><input required placeholder={t('reg.stage_ph')} value={registerForm.pregnancy_stage} onChange={e => setRegisterForm({ ...registerForm, pregnancy_stage: e.target.value })} /></Field>
            <Field label={t('reg.contact_time')}><select value={registerForm.preferred_contact_time} onChange={e => setRegisterForm({ ...registerForm, preferred_contact_time: e.target.value })}>
              <option value="">{t('reg.select_if_known')}</option><option value="Morning">{t('time.morning')}</option><option value="Afternoon">{t('time.afternoon')}</option><option value="Evening">{t('time.evening')}</option><option value="Any time">{t('time.any')}</option></select></Field>
            <Field label={t('reg.lat')} hint={t('reg.lat_hint')}><input type="number" step="any" value={registerForm.latitude} onChange={e => setRegisterForm({ ...registerForm, latitude: e.target.value })} /></Field>
            <Field label={t('reg.lng')}><input type="number" step="any" value={registerForm.longitude} onChange={e => setRegisterForm({ ...registerForm, longitude: e.target.value })} /></Field>
            <Field label={t('reg.concern')} className="full"><VoiceTextarea required minLength={2} rows={4} placeholder={t('reg.concern_ph')} value={registerForm.concern} onChange={v => setRegisterForm(f => ({ ...f, concern: v }))} onNotice={flash} /></Field>
            {liveTriage && <div className="full"><TriageCard result={liveTriage} audience={role === 'mother' ? 'mother' : 'staff'} compact hideWhenRoutine /></div>}
            <div className="form-section-title"><Hospital size={18} /> {t('reg.hosp_title')}</div>
            <Field label={t('reg.hosp_name')}><input placeholder={t('reg.hosp_name_ph')} value={registerForm.hospital_name} onChange={e => setRegisterForm({ ...registerForm, hospital_name: e.target.value })} /></Field>
            <Field label={t('reg.hosp_area')}><input placeholder={t('reg.hosp_area_ph')} value={registerForm.hospital_area} onChange={e => setRegisterForm({ ...registerForm, hospital_area: e.target.value })} /></Field>
            <Field label={t('reg.hosp_phone')}><input placeholder={t('reg.hosp_phone_ph')} value={registerForm.hospital_phone} onChange={e => setRegisterForm({ ...registerForm, hospital_phone: e.target.value })} /></Field>
            <div className="form-note full"><ShieldCheck size={16} /> {t('reg.note')}</div>
            <div className="form-actions full"><button type="button" className="btn ghost" onClick={() => setShowRegister(false)}>{t('common.cancel')}</button><button className="btn primary" disabled={loading}>{loading ? t('common.saving') : t(registerForm.mother_id ? 'reg.save' : 'reg.submit')}</button></div>
          </form></section>}

        {activeTab === 'timeline' && role === 'mother' && <MotherTimelinePage token={token} myCase={myCase} onSaved={() => refresh(token, true)} onRegister={startRegister} onNotice={flash} onError={fail} />}
        {activeTab === 'assistant' && <Chatbot token={token} onNotice={flash} />}
        {activeTab === 'schemes' && <Schemes token={token} onError={fail} />}

        {activeTab === 'camps' && <>
          {role === 'mother' && <section className="panel form-panel"><div className="panel-heading"><div><h2>{t('camp.req_title')}</h2><p>{t('camp.req_sub')}</p></div><CalendarDays size={22} /></div>
            <form className="form-grid" onSubmit={submitCampRequest}>
              <Field label={t('camp.village')}><input required minLength="2" value={campForm.village} onChange={e => setCampForm({ ...campForm, village: e.target.value })} placeholder={t('camp.village_ph')} /></Field>
              <Field label={t('camp.phone')}><input value={campForm.contact_phone} onChange={e => setCampForm({ ...campForm, contact_phone: e.target.value })} placeholder={user?.phone || t('camp.phone_ph')} /></Field>
              <Field label={t('camp.date')}><input type="date" value={campForm.preferred_date} onChange={e => setCampForm({ ...campForm, preferred_date: e.target.value })} /></Field>
              <Field label={t('camp.expected')}><input type="number" min="1" max="1000" required value={campForm.expected_mothers} onChange={e => setCampForm({ ...campForm, expected_mothers: e.target.value })} /></Field>
              <Field label={t('camp.why')} className="full"><VoiceTextarea required minLength={5} rows={4} value={campForm.reason} onChange={v => setCampForm(f => ({ ...f, reason: v }))} placeholder={t('camp.why_ph')} onNotice={flash} /></Field>
              <div className="form-note full"><ShieldCheck size={16} /> {t('camp.note')}</div>
              <div className="form-actions full"><button className="btn primary" disabled={loading}>{loading ? t('common.submitting') : t('camp.submit')}</button></div>
            </form></section>}
          <section className="panel"><div className="panel-heading"><div><h2>{t(role === 'mother' ? 'camp.list_mother' : 'camp.list_staff')}</h2><p>{t('camp.list_sub')}</p></div><button className="icon-button" aria-label={t('common.refresh')} onClick={() => refresh()}><RefreshCw size={17} /></button></div>
            {camps.length ? <div className="camp-list">{camps.map(c => <article className="camp-card" key={c.id}>
              <div className="camp-card-head"><div><span className="eyebrow">{t('camp.request_no', { id: c.id })}</span><h3>{c.village}</h3></div><Pill tone={c.status === 'scheduled' || c.status === 'completed' ? 'success' : c.status === 'not_approved' ? 'danger' : 'warning'}>{tk('status', c.status)}</Pill></div>
              <p>{c.reason}</p>
              <div className="camp-meta"><span><Users size={14} />{t('camp.expected_n', { n: c.expected_mothers })}</span><span><CalendarDays size={14} />{t('camp.preferred', { d: c.preferred_date ? fmtDate(c.preferred_date, locale) : t('camp.flexible') })}</span><span><CalendarClock size={14} />{t('camp.requested', { d: fmtDateTime(c.created_at, locale) })}</span></div>
              {c.review_notes && <div className="camp-note"><strong>{t('camp.note_label')}</strong> {c.review_notes}</div>}
              {(c.status === 'scheduled' || c.scheduled_date || c.venue) && <div className="camp-schedule"><strong><CheckCircle2 size={16} /> {t('camp.schedule')}</strong><span>{c.scheduled_date ? fmtDate(c.scheduled_date, locale) : t('camp.date_pending')} · {c.venue || t('camp.venue_pending')}</span></div>}
              {role === 'asha' && <div className="camp-coord"><Field label={t('camp.coord_note')}><textarea rows="2" value={campEdits[c.id]?.review_notes ?? c.review_notes ?? ''} onChange={e => setCampEdits({ ...campEdits, [c.id]: { ...(campEdits[c.id] || {}), review_notes: e.target.value } })} placeholder={t('camp.coord_ph')} /></Field>
                <button className="btn secondary small" onClick={() => updateCamp(c, 'under_review')} disabled={loading}><ClipboardCheck size={15} /> {t('camp.mark_review')}</button></div>}
              {role === 'nurse' && <div className="camp-coord"><div className="form-grid">
                <Field label={t('camp.decision_note')}><textarea rows="2" value={campEdits[c.id]?.review_notes ?? c.review_notes ?? ''} onChange={e => setCampEdits({ ...campEdits, [c.id]: { ...(campEdits[c.id] || {}), review_notes: e.target.value } })} /></Field>
                <Field label={t('camp.sched_date')}><input type="date" value={campEdits[c.id]?.scheduled_date ?? c.scheduled_date ?? ''} onChange={e => setCampEdits({ ...campEdits, [c.id]: { ...(campEdits[c.id] || {}), scheduled_date: e.target.value } })} /></Field>
                <Field label={t('camp.venue')}><input value={campEdits[c.id]?.venue ?? c.venue ?? ''} onChange={e => setCampEdits({ ...campEdits, [c.id]: { ...(campEdits[c.id] || {}), venue: e.target.value } })} placeholder={t('camp.venue_ph')} /></Field></div>
                <div className="camp-actions">
                  <button className="btn ghost small" onClick={() => updateCamp(c, 'under_review')} disabled={loading}>{t('camp.btn_review')}</button>
                  <button className="btn secondary small" onClick={() => updateCamp(c, 'not_approved')} disabled={loading}>{t('camp.btn_decline')}</button>
                  <button className="btn secondary small" onClick={() => updateCamp(c, 'approved')} disabled={loading}>{t('camp.btn_approve')}</button>
                  <button className="btn primary small" onClick={() => updateCamp(c, 'scheduled')} disabled={loading}>{t('camp.btn_schedule')}</button>
                  {c.status === 'scheduled' && <button className="btn ghost small" onClick={() => updateCamp(c, 'completed')} disabled={loading}>{t('camp.btn_complete')}</button>}</div></div>}
            </article>)}</div> : <Empty title={t('camp.empty')} text={t(role === 'mother' ? 'camp.empty_mother' : 'camp.empty_staff')} />}
          </section>
        </>}

        {activeTab === 'hospitals' && <section className="panel hospital-finder"><div className="panel-heading"><div><h2>{t('hosp.title')}</h2><p>{t('hosp.sub')}</p></div><Hospital size={23} /></div>
          <div className="hospital-search-row"><Field label={t('hosp.location')}><input value={hospitalLocation} onChange={e => { setHospitalLocation(e.target.value); setHospitalCoords(null) }} placeholder={t('hosp.ph')} /></Field>
            <button className="btn secondary" onClick={useHospitalGps} disabled={gpsBusy}><LocateFixed size={16} />{gpsBusy ? t('hosp.locating') : t('hosp.gps')}</button></div>
          <button className="btn primary" onClick={openHospitalSearch}><Search size={16} /> {t('hosp.search')} <ExternalLink size={15} /></button>
          <div className="hospital-info"><div className="hospital-info-icon"><MapPin size={20} /></div><div><strong>{t('hosp.live_title')}</strong><p>{t('hosp.live_text')}</p></div></div>
          <div className="hospital-info"><div className="hospital-info-icon"><ShieldCheck size={20} /></div><div><strong>{t('hosp.safe_title')}</strong><p>{t('hosp.safe_text')}</p></div></div>
          {hospitalLocation && <button className="text-button" onClick={() => window.open(`https://www.google.com/maps/dir/?api=1&destination=${encodeURIComponent(hospitalLocation)}`, '_blank', 'noopener,noreferrer')}><Navigation size={15} /> {t('hosp.directions')}</button>}
        </section>}

        {activeTab === 'village' && <section className="panel"><div className="panel-heading"><div><h2>{t('vil.title')}</h2><p>{t(role === 'asha' ? 'vil.sub_asha' : 'vil.sub_nurse')}</p></div><button className="icon-button" aria-label={t('common.refresh')} onClick={() => refresh()}><RefreshCw size={17} /></button></div>
          {villageSummary.length ? <div className="village-grid">{villageSummary.map(v => <article className="village-tile" key={v.village}><strong>{v.village}</strong>
            <div><span><b>{v.mothers}</b> {t('vil.mothers')}</span><span><b>{v.followups}</b> {t('vil.followups')}</span><span><b>{v.camp_requests}</b> {t('vil.camps')}</span><span><b>{v.scheduled_camps}</b> {t('vil.scheduled')}</span></div>
            <button className="text-button" onClick={() => { setSearch(v.village); go('cases') }}>{t('vil.view')} <ChevronRight size={15} /></button></article>)}</div>
            : <Empty title={t('vil.empty')} text={t('vil.empty_text')} />}</section>}

        {activeTab === 'notifications' && <section className="panel"><div className="panel-heading"><div><h2>{t('notif.title', { role: roleName.toLowerCase() })}</h2><p>{t('notif.sub')}</p></div><button className="icon-button" aria-label={t('common.refresh')} onClick={() => refresh()}><RefreshCw size={17} /></button></div>
          {notifications.map(n => <NotificationRow key={n.id} n={n} text={notifText(n)} onRead={() => markRead(n.id)} />)}
          {!notifications.length && <Empty title={t('notif.empty')} text={t('notif.empty_text')} />}</section>}

        <footer className="app-footer"><span>{t('foot.left')}</span><span><ShieldCheck size={14} /> {t('foot.right')}</span></footer>
      </main>
    </div>

    <nav className="bottom-nav" aria-label={t('a11y.nav')}>
      {bottomNav.map(n => <button key={n.id} className={activeTab === n.id ? 'active' : ''} aria-current={activeTab === n.id ? 'page' : undefined} onClick={() => go(n.id)}><n.icon size={21} /><span>{n.label}</span>{n.badge > 0 && <i>{n.badge}</i>}</button>)}
      <button className={moreOpen ? 'active' : ''} onClick={() => setMoreOpen(v => !v)} aria-expanded={moreOpen}><Menu size={21} /><span>{t('common.more')}</span></button>
    </nav>
    {moreOpen && <div className="more-backdrop" onMouseDown={e => { if (e.target === e.currentTarget) setMoreOpen(false) }}><div className="more-sheet">
      {moreNav.map(n => <button key={n.id} className="nav-item" onClick={() => go(n.id)}><n.icon size={19} /><span>{n.label}</span></button>)}
      {(role === 'mother' || role === 'nurse') && <button className="nav-item" onClick={startRegister}><Plus size={19} /><span>{t('side.new_reg')}</span></button>}
      <div className="more-tools"><LangSwitcher /></div>
      <button className="nav-item" onClick={logout}><LogOut size={19} /><span>{t('top.signout')}</span></button>
    </div></div>}

    {role === 'mother' && <SOS token={token} user={user} myCase={myCase} onFindHospitals={() => go('hospitals')} onNotice={flash} onError={fail} />}
    <Toast message={toast?.message} tone={toast?.tone} onClose={closeToast} />

    {selected && <div className="modal-backdrop" onMouseDown={e => { if (e.target === e.currentTarget) setSelected(null) }}><div className="modal" role="dialog" aria-modal="true">
      <div className="modal-header"><div><span className="eyebrow">{t('case.id', { id: selected.id })}</span><h2>{selected.full_name}</h2><p>{selected.village} · {selected.pregnancy_stage}</p></div><button className="icon-button" aria-label={t('common.close')} onClick={() => setSelected(null)}><X size={18} /></button></div>

      {selected.modal === 'timeline' && <div className="modal-form"><h3>{t('case.timeline_title')}</h3><CaseTimelineBody token={token} c={selected} /></div>}

      {selected.modal === 'review' && <form onSubmit={saveReview} className="modal-form">
        <div className="detail-grid mother-contact">
          <div><small>{t('detail.phone')}</small>{selected.phone ? <strong><a href={`tel:${selected.phone}`}>{selected.phone}</a></strong> : <strong>{t('common.not_provided')}</strong>}</div>
          <div><small>{t('detail.village')}</small><strong>{selected.village || t('common.not_provided')}</strong></div>
          <div><small>{t('detail.contact_time')}</small><strong>{timeSlug(selected.preferred_contact_time) ? t(`time.${timeSlug(selected.preferred_contact_time)}`) : t('common.not_specified')}</strong></div></div>
        <TriageCard result={parseAi(selected)} audience="staff" onAdopt={() => setReviewForm(f => ({ ...f, priority: parseAi(selected).priority }))} />
        <div className="alert warning"><AlertTriangle size={17} /><span>{t('rev.warn')}</span></div>
        <Field label={t('rev.priority')}><select value={reviewForm.priority} onChange={e => setReviewForm({ ...reviewForm, priority: e.target.value })}><option value="routine">{t('priority.routine')}</option><option value="medium">{t('priority.medium')}</option><option value="high">{t('priority.high')}</option><option value="emergency">{t('rev.opt_emergency')}</option></select></Field>
        <Field label={t('rev.assessment')}><textarea required rows="3" value={reviewForm.assessment} onChange={e => setReviewForm({ ...reviewForm, assessment: e.target.value })} /></Field>
        <Field label={t('rev.notes')}><textarea rows="3" value={reviewForm.notes} onChange={e => setReviewForm({ ...reviewForm, notes: e.target.value })} /></Field>
        <div className="form-section-title"><Hospital size={17} /> {t('rev.verify_hosp')}</div>
        <div className="form-grid"><Field label={t('reg.hosp_name')}><input value={reviewForm.hospital_name} onChange={e => setReviewForm({ ...reviewForm, hospital_name: e.target.value })} /></Field><Field label={t('reg.hosp_area')}><input value={reviewForm.hospital_area} onChange={e => setReviewForm({ ...reviewForm, hospital_area: e.target.value })} /></Field><Field label={t('rev.contact')}><input value={reviewForm.hospital_phone} onChange={e => setReviewForm({ ...reviewForm, hospital_phone: e.target.value })} /></Field></div>
        {reviewForm.priority === 'emergency' && <div className="alert error"><AlertTriangle size={17} />{t('rev.emergency_alert')}</div>}
        <div className="form-actions"><button type="button" className="btn ghost" onClick={() => setSelected(null)}>{t('common.cancel')}</button><button className="btn primary" disabled={loading}>{loading ? t('common.saving') : t('rev.save')}</button></div>
      </form>}

      {selected.modal === 'hospital' && <form onSubmit={saveHospital} className="modal-form"><p className="muted">{t('rev.hospital_note')}</p>
        <Field label={t('reg.hosp_name')}><input value={reviewForm.hospital_name} onChange={e => setReviewForm({ ...reviewForm, hospital_name: e.target.value })} /></Field>
        <Field label={t('reg.hosp_area')}><input value={reviewForm.hospital_area} onChange={e => setReviewForm({ ...reviewForm, hospital_area: e.target.value })} /></Field>
        <Field label={t('reg.hosp_phone')}><input value={reviewForm.hospital_phone} onChange={e => setReviewForm({ ...reviewForm, hospital_phone: e.target.value })} /></Field>
        <div className="form-actions"><button type="button" className="btn ghost" onClick={() => setSelected(null)}>{t('common.cancel')}</button><button className="btn primary" disabled={loading}>{t('rev.hospital_save')}</button></div></form>}

      {selected.modal === 'visit' && <form onSubmit={saveVisit} className="modal-form">
        {selected.priority === 'emergency' && <div className="alert error"><AlertTriangle size={17} />{t('visit.emergency')}</div>}
        <TriageCard result={parseAi(selected)} audience="staff" compact />
        <div className="detail-grid"><div><small>{t('visit.priority')}</small><Pill tone={statusTone(selected.priority)}>{tk('priority', selected.priority)}</Pill></div>
          <div><small>{t('detail.hospital')}</small><strong>{selected.hospital_name || t('common.not_provided')}</strong><span>{selected.hospital_area || t('detail.area_na')} · {selected.hospital_phone || t('detail.contact_na')}</span></div></div>
        <Field label={t('visit.status')}><select value={visitForm.visit_status} onChange={e => setVisitForm({ ...visitForm, visit_status: e.target.value })}>
          {['accepted', 'in_progress', 'completed', 'unable_to_contact', 'reschedule_requested', 'cancelled'].map(s => <option key={s} value={s}>{tk('status', s)}</option>)}</select></Field>
        <Field label={t('visit.outcome')}><VoiceTextarea rows={3} value={visitForm.outcome} onChange={v => setVisitForm(f => ({ ...f, outcome: v }))} onNotice={flash} /></Field>
        <Field label={t('visit.notes')}><VoiceTextarea rows={3} value={visitForm.notes} onChange={v => setVisitForm(f => ({ ...f, notes: v }))} onNotice={flash} /></Field>
        <div className="form-actions"><button type="button" className="btn ghost" onClick={() => setSelected(null)}>{t('common.cancel')}</button><button className="btn primary" disabled={loading}>{loading ? t('common.saving') : t('visit.save')}</button></div>
      </form>}
    </div></div>}
  </div>
}

function CaseRow({ c, role, onOpen }) {
  const { t, lang } = useI18n()
  const label = hasKey(lang, `priority.${c.priority}`) ? t(`priority.${c.priority}`) : prettyFallback(c.priority || 'pending')
  return <div className="compact-case"><div className="case-avatar">{(c.full_name || 'M')[0]}</div>
    <div className="compact-main"><strong>{c.full_name}</strong><span>{c.village} · {c.concern}</span></div>
    <AiChip ai={parseAi(c)} /><Pill tone={statusTone(c.priority)}>{label}</Pill>
    <button className="btn ghost small" onClick={onOpen}>{role === 'asha' ? t('case.update_visit') : t('common.open_case')} <ChevronRight size={14} /></button></div>
}

function CaseDetail({ c, role, tk }) {
  const { t, locale } = useI18n()
  return <div className="case-detail">
    {role === 'nurse' && <div><small>{t('detail.phone')}</small>{c.phone ? <strong><a href={`tel:${c.phone}`}>{c.phone}</a></strong> : <strong>{t('common.not_provided')}</strong>}</div>}
    <div><small>{t('detail.status')}</small><strong>{tk('status', c.status || 'submitted')}</strong></div>
    <div><small>{t('detail.hospital')}</small><strong>{c.hospital_name || t('common.not_provided')}</strong><span>{c.hospital_area || t('detail.area_na')}</span></div>
    <div><small>{t('detail.asha')}</small><strong>{c.assigned_asha_name || t('common.not_assigned')}</strong></div>
    {c.visit_status && <div><small>{t('detail.latest_visit')}</small><strong>{tk('status', c.visit_status)}</strong><span>{c.visit_updated_at ? fmtDateTime(c.visit_updated_at, locale) : ''}</span></div>}
    {c.visit_outcome && <div className="visit-summary"><small>{t('detail.visit_outcome')}</small><span>{c.visit_outcome}</span></div>}
    {c.nurse_assessment && <div className="visit-summary"><small>{t('detail.nurse_review')}</small><span>{c.nurse_assessment}</span></div>}
    {c.nurse_review_notes && <div className="visit-summary"><small>{t('detail.nurse_notes')}</small><span>{c.nurse_review_notes}</span></div>}
    {c.visit_notes && <div className="visit-summary"><small>{t('detail.asha_notes')}</small><span>{c.visit_notes}</span></div>}
  </div>
}

function QuickAction({ icon: Icon, title, subtitle, onClick }) {
  return <button className="quick-action" onClick={onClick}><span className="quick-icon"><Icon size={17} /></span><span><strong>{title}</strong><small>{subtitle}</small></span><ChevronRight size={16} /></button>
}

function NotificationRow({ n, text, onRead }) {
  const { t, locale } = useI18n()
  return <div className={`notification-row ${n.read_at ? 'read' : ''}`}>
    <div className={`notification-icon ${n.kind === 'emergency' ? 'danger' : ''}`}><Bell size={17} /></div>
    <div className="notification-copy"><strong>{text.title}</strong><p><Linkify text={text.msg} /></p><small>{fmtDateTime(n.created_at, locale)}</small></div>
    {!n.read_at && <button className="text-button" onClick={onRead}><Check size={15} /> {t('common.mark_read')}</button>}
  </div>
}
