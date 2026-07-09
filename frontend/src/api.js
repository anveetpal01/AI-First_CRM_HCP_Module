const BASE = '/api'

export async function sendChat(payload) {
  const res = await fetch(`${BASE}/chat`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload),
  })
  if (!res.ok) {
    let detail = `Server error (${res.status})`
    try {
      const body = await res.json()
      if (body.detail) detail = body.detail
    } catch {
      /* keep default */
    }
    throw new Error(detail)
  }
  return res.json()
}

export async function fetchLatestInteraction() {
  const res = await fetch(`${BASE}/interactions/latest`)
  if (!res.ok) return null
  return res.json()
}

export async function saveInteraction(interaction) {
  const { id, ...data } = interaction
  const url = id ? `${BASE}/interactions/${id}` : `${BASE}/interactions`
  const res = await fetch(url, {
    method: id ? 'PUT' : 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(data),
  })
  if (!res.ok) throw new Error(`Save failed (${res.status})`)
  return res.json()
}
