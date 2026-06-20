const API_BASE = import.meta.env.VITE_API_BASE || 'http://localhost:8000/api'

export class ApiError extends Error {
  constructor(message, status) {
    super(message)
    this.name = 'ApiError'
    this.status = status
  }
}

async function request(path, payload) {
  const response = await fetch(`${API_BASE}${path}`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json'
    },
    body: JSON.stringify(payload)
  })

  const data = await response.json().catch(() => ({}))
  if (!response.ok) {
    throw new ApiError(data.detail || `Request failed with status ${response.status}`, response.status)
  }
  return data
}

export const api = {
  bootstrap(payload) {
    return request('/bootstrap/', payload)
  },
  state(playerId) {
    return request('/state/', { player_id: playerId })
  },
  upgrade(playerId, code) {
    return request('/upgrade/', { player_id: playerId, code })
  },
  mutate(playerId, mutation) {
    return request('/mutate/', { player_id: playerId, mutation })
  },
  buy(playerId, sku) {
    return request('/buy/', { player_id: playerId, sku })
  },
  rename(playerId, handle, strainName) {
    return request('/rename/', { player_id: playerId, handle, strain_name: strainName })
  },
  async leaderboard() {
    const response = await fetch(`${API_BASE}/leaderboard/`)
    return response.json()
  }
}
