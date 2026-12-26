// While developing, Vite serves the page and the backend runs on its own port. A built page comes from the backend itself.
export const API_BASE = import.meta.env.DEV ? import.meta.env.VITE_API_BASE_URL ?? 'http://127.0.0.1:8000' : ''

export const url = (path, params) => {
  const query = params ? `?${new URLSearchParams(Object.entries(params).filter(([, v]) => v !== null && v !== undefined))}` : ''
  return `${API_BASE}/api${path}${query}`
}

const describe = (detail) => (Array.isArray(detail) ? detail.map((d) => d.msg).join(', ') : detail)

async function request(path, { params, ...options } = {}) {
  let reply
  try {
    reply = await fetch(url(path, params), options)
  } catch {
    throw new Error("Loomflow's engine is not answering. Check that it is still running.")
  }
  const body = await reply.json().catch(() => null)
  if (!reply.ok) {
    const error = new Error(describe(body?.detail) || `The engine answered with error ${reply.status}.`)
    error.status = reply.status
    throw error
  }
  return body
}

const withBody = (method) => (path, body, params) =>
  request(path, { method, params, headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body ?? {}) })

export const api = {
  get: (path, params) => request(path, { params }),
  post: withBody('POST'),
  patch: withBody('PATCH'),
  delete: (path) => request(path, { method: 'DELETE' }),
  upload: (path, file) => {
    const form = new FormData()
    form.append('file', file)
    return request(path, { method: 'POST', body: form })
  },
}

export const reportError = (message) => {
  fetch(url('/log_error'), {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ error: String(message) }),
  }).catch(() => {})
}

export function saveFile(name, content, type) {
  const link = document.createElement('a')
  link.href = URL.createObjectURL(content instanceof Blob ? content : new Blob([content], { type }))
  link.download = name
  document.body.appendChild(link)
  link.click()
  link.remove()
  setTimeout(() => URL.revokeObjectURL(link.href), 1000)
}
