const API_BASE = import.meta.env.VITE_API_BASE || 'http://localhost:8000/api'
const TOKEN_KEY = 'cognitohazard.authToken'

export class ApiError extends Error {
  constructor(message, status) {
    super(message)
    this.name = 'ApiError'
    this.status = status
  }
}

export function getStoredToken() { return localStorage.getItem(TOKEN_KEY) }
export function setStoredToken(token) { token ? localStorage.setItem(TOKEN_KEY, token) : localStorage.removeItem(TOKEN_KEY) }

async function request(path, { method = 'POST', payload, token, auth = true } = {}) {
  const headers = { 'Content-Type': 'application/json' }
  const effectiveToken = token || getStoredToken()
  if (auth && effectiveToken) headers.Authorization = `Token ${effectiveToken}`
  let response
  try {
    response = await fetch(`${API_BASE}${path}`, { method, headers, body: payload ? JSON.stringify(payload) : undefined })
  } catch {
    throw new ApiError('Backend unavailable. The brain mines are offline.', 0)
  }
  const data = await response.json().catch(() => ({}))
  if (!response.ok) {
    const detail = data.detail || Object.values(data)[0]?.[0] || `Request failed with status ${response.status}`
    throw new ApiError(detail, response.status)
  }
  return data
}

export const api = {
  register(payload) { return request('/auth/register/', { payload, auth: false }) },
  login(payload) { return request('/auth/login/', { payload, auth: false }) },
  logout() { return request('/auth/logout/', { payload: {} }) },
  me() { return request('/auth/me/', { method: 'GET' }) },
  state() { return request('/game/state/', { method: 'GET' }) },
  tick() { return request('/game/tick/', { payload: {} }) },
  convertHosts() { return request('/game/convert-hosts/', { payload: {} }) },
  upgradeHostConversion() { return request('/game/host-conversion/upgrade/', { payload: {} }) },
  upgradeHostEfficiency() { return request('/game/host-efficiency/upgrade/', { payload: {} }) },
  upgrade(code) { return request('/upgrade/', { payload: { code } }) },
  mutate(mutation) { return request('/mutate/', { payload: { mutation } }) },
  buy(sku) { return request('/buy/', { payload: { sku } }) },
  rename(handle, strainName) { return request('/rename/', { payload: { handle, strain_name: strainName } }) },
  async leaderboard() {
    const response = await fetch(`${API_BASE}/leaderboard/`)
    return response.json()
  }
}
