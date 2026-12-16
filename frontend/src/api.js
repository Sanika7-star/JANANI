const API = ''

// Server error messages (English) that we can show in the reader's language.
const ERROR_KEYS = {
  'Incorrect username or password.': 'err.bad_login',
  'Session expired or invalid. Please log in again.': 'err.session',
  'Please log in.': 'err.login_needed',
  'You do not have permission to perform this action.': 'err.no_permission',
  'Case not found.': 'err.case_missing',
  'This case is not available to your account.': 'err.case_unavailable',
  'Your account already has a registration. Please edit your existing case instead of creating another.': 'err.already_reg',
  'A nurse must review the case before assigning an ASHA worker.': 'err.review_first',
  'Emergency cases must be escalated by a human; do not rely on routine assignment.': 'err.emergency_assign',
  'Add a scheduled date and venue before marking the camp as scheduled.': 'err.camp_schedule',
}

export class ApiError extends Error {
  constructor(message, status) { super(message); this.status = status; this.key = ERROR_KEYS[message] }
}

export async function request(path, { token, ...options } = {}) {
  const headers = { 'Content-Type': 'application/json', ...(options.headers || {}) }
  if (token) headers.Authorization = `Bearer ${token}`
  let response
  try { response = await fetch(`${API}${path}`, { ...options, headers }) }
  catch { throw new ApiError('Cannot reach the server.', 0) }
  const contentType = response.headers.get('content-type') || ''
  const data = contentType.includes('application/json') ? await response.json() : await response.text()
  if (!response.ok) {
    let message = 'Request failed'
    if (typeof data === 'object' && data) {
      if (Array.isArray(data.detail)) message = data.detail.map(d => (d.msg || '').replace(/^Value error, /, '')).filter(Boolean).join(' · ') || message
      else message = data.detail || message
    } else if (data) message = data
    throw new ApiError(message, response.status)
  }
  return data
}
