const BASE = 'http://127.0.0.1:8000'

async function request(path: string, opts: RequestInit = {}) {
  const res = await fetch(BASE + path, { ...opts })
  if (!res.ok) {
    const text = await res.text()
    throw new Error(text || res.statusText)
  }
  return res.json()
}

export const api = {
  listIncidents: (params = '') => request(`/api/incidents?${params}`),
  createIncident: (data: any) => request('/api/incidents/', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(data) }),
  getIncident: (id: number) => request(`/api/incidents/${id}`),
  updateIncident: (id: number, data: any) => request(`/api/incidents/${id}`, { method: 'PUT', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(data) }),
  analyzeIncident: (id: number, force = false) => request(`/api/incidents/${id}/analyze${force ? '?force=true' : ''}`, { method: 'POST' }),
  listKnowledge: () => request('/api/knowledge/'),
  getKnowledge: (id: number) => request(`/api/knowledge/${id}`),
}
