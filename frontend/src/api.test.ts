import { afterEach, describe, expect, it, vi } from 'vitest'
import { api, userMessage } from './api'

afterEach(() => vi.unstubAllGlobals())

describe('API request errors', () => {
  it('keeps the workspace endpoint and method for login', async () => {
    const fetchMock = vi.fn().mockResolvedValue({ ok: true, json: async () => ({ role: 'owner' }) })
    vi.stubGlobal('fetch', fetchMock)
    vi.stubGlobal('sessionStorage', { getItem: () => null })

    await expect(api('/demo-login/owner', { method: 'POST' })).resolves.toEqual({ role: 'owner' })
    expect(fetchMock).toHaveBeenCalledWith(expect.stringMatching(/\/api\/demo-login\/owner$/), expect.objectContaining({ method: 'POST' }))
  })

  it('distinguishes disabled login from missing demonstration data', () => {
    expect(userMessage(404, '/demo-login/owner')).toMatch(/not enabled/)
    expect(userMessage(503, '/demo-login/lender')).toMatch(/data is not ready/)
  })

  it('keeps authorization failures distinct from service failures', () => {
    expect(userMessage(401, '/applications/1')).toMatch(/session has expired/)
    expect(userMessage(403, '/applications/1/revenue')).toMatch(/not been shared/)
    expect(userMessage(503, '/applications/1/revenue')).toMatch(/temporarily unavailable/)
  })
})
