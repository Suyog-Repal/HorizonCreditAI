const apiBase = (import.meta.env.VITE_API_BASE_URL || '').trim().replace(/\/+$/, '')

function sessionToken(): string | undefined {
  try {
    const session = JSON.parse(sessionStorage.getItem('horizonSession') || 'null')
    return typeof session?.token === 'string' ? session.token : undefined
  } catch {
    return undefined
  }
}

export function userMessage(status: number, path: string): string {
  if (path.startsWith('/demo-login/') && status === 404) return 'This demonstration workspace is not enabled yet.'
  if (path.startsWith('/demo-login/') && status === 503) return 'The demonstration data is not ready yet. Please try again later.'
  if (status === 401) return 'Your session has expired. Sign out and choose your workspace again.'
  if (status === 403) return 'This information has not been shared with your workspace.'
  if (status === 429) return 'Too many requests. Please try again shortly.'
  if (status === 503 || status === 502 || status === 504) return 'The service is temporarily unavailable. Please try again shortly.'
  if (status === 400 || status === 422) return 'Please check your entries and try again.'
  return 'We could not complete your request. Please try again.'
}

export async function api<T>(path: string, options: RequestInit = {}): Promise<T> {
  const endpoint = `${apiBase}/api${path}`
  const token = sessionToken()
  let response: Response
  try {
    response = await fetch(endpoint, {
      ...options,
      headers: {
        'Content-Type': 'application/json',
        ...(token ? { Authorization: `Bearer ${token}` } : {}),
        ...options.headers,
      },
    })
  } catch (cause) {
    console.error('Horizon API connection failed', { endpoint, cause })
    throw new Error('We could not connect to Horizon right now. Please try again shortly.')
  }
  if (!response.ok) {
    const body = await response.json().catch(() => null)
    console.error('Horizon API request failed', { endpoint, status: response.status, detail: body?.detail })
    throw new Error(userMessage(response.status, path))
  }
  return response.json() as Promise<T>
}
