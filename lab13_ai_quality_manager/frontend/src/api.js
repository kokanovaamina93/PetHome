async function req(method, url, body) {
  const r = await fetch(url, {
    method,
    headers: body ? { 'Content-Type': 'application/json' } : undefined,
    body: body ? JSON.stringify(body) : undefined,
  })
  if (!r.ok) {
    let msg = `${r.status}`
    try { const j = await r.json(); msg = j.detail ? (typeof j.detail === 'string' ? j.detail : JSON.stringify(j.detail)) : msg } catch { /* noop */ }
    throw new Error(msg)
  }
  return r.json()
}

export const api = {
  get: (u) => req('GET', u),
  post: (u, b) => req('POST', u, b ?? {}),
  put: (u, b) => req('PUT', u, b),
  del: (u) => req('DELETE', u),
}

export async function pollJob(jobId, onTick) {
  for (;;) {
    const j = await api.get(`/api/jobs/${jobId}`)
    onTick?.(j)
    if (j.state !== 'running') return j
    await new Promise((r) => setTimeout(r, 1500))
  }
}

export const fmt = (v, d = 3) => (v === null || v === undefined || v === '' ? '—' : typeof v === 'number' ? (Number.isInteger(v) ? String(v) : v.toFixed(d)) : String(v))

// Палитра (тёмная тема): категориальные слоты и статусы — см. skill dataviz
export const C = {
  s1: '#3987e5', s2: '#d95926', s3: '#199e70', s4: '#c98500',
  good: '#0ca30c', bad: '#e66767', warn: '#c98500',
  grid: '#1e293b', axis: '#94a3b8',
}
