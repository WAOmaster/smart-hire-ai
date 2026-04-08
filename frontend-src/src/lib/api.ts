export async function apiFetch(base: string, path: string, options?: RequestInit) {
  const res = await fetch(`${base}${path}`, {
    headers: { 'Content-Type': 'application/json' },
    ...options,
  })
  if (!res.ok) throw new Error(`API ${path} failed: ${res.status}`)
  return res.json()
}

export const api = {
  get: (base: string, path: string) => apiFetch(base, path),
  post: (base: string, path: string, body?: object) =>
    apiFetch(base, path, { method: 'POST', body: JSON.stringify(body) }),
}
