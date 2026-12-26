// Calls to the PeopleDesk API (through Vite's /api proxy) and the signed-in session.
// The access token lives in memory only; the refresh token in localStorage, so a reload
// or a new tab stays signed in.

export type FieldError = { field: string; message: string }

export class ApiError extends Error {
  readonly status: number
  readonly fields: FieldError[]

  constructor(status: number, message: string, fields: FieldError[] = []) {
    super(message)
    this.status = status
    this.fields = fields
  }
}

export type Me = {
  id: string
  org_id: string
  email: string
  role: 'owner' | 'hr_admin' | 'employee'
}

type Tokens = { access_token: string; refresh_token: string }

const REFRESH_KEY = 'peopledesk.refresh_token'
let accessToken: string | null = null
// One refresh at a time: the server allows each refresh token once, so a second
// parallel refresh would fail and sign the user out.
let refreshing: Promise<boolean> | null = null

async function request<T>(
  path: string,
  init: { method?: string; body?: unknown; token?: string } = {},
): Promise<T> {
  const response = await fetch(`/api${path}`, {
    method: init.method ?? 'GET',
    headers: {
      ...(init.body !== undefined && { 'Content-Type': 'application/json' }),
      ...(init.token && { Authorization: `Bearer ${init.token}` }),
    },
    body: init.body !== undefined ? JSON.stringify(init.body) : undefined,
  })
  if (response.status === 204) return undefined as T
  const data = await response.json().catch(() => null)
  if (!response.ok) {
    const detail = data?.detail
    if (Array.isArray(detail)) {
      throw new ApiError(response.status, 'Please check the highlighted fields.', detail)
    }
    throw new ApiError(response.status, typeof detail === 'string' ? detail : 'Something went wrong.')
  }
  return data as T
}

function keep(tokens: Tokens) {
  accessToken = tokens.access_token
  localStorage.setItem(REFRESH_KEY, tokens.refresh_token)
}

function forget() {
  accessToken = null
  localStorage.removeItem(REFRESH_KEY)
}

export async function signup(orgName: string, email: string, password: string): Promise<void> {
  await request('/auth/signup', { method: 'POST', body: { org_name: orgName, email, password } })
}

export async function login(email: string, password: string): Promise<void> {
  keep(await request<Tokens>('/auth/login', { method: 'POST', body: { email, password } }))
}

export async function logout(): Promise<void> {
  const refreshToken = localStorage.getItem(REFRESH_KEY)
  forget()
  if (refreshToken) {
    await request('/auth/logout', { method: 'POST', body: { refresh_token: refreshToken } })
  }
}

/** The signed-in user, or null when nobody is signed in. */
export async function me(): Promise<Me | null> {
  if (!accessToken && !(await refresh())) return null
  try {
    return await request<Me>('/auth/me', { token: accessToken! })
  } catch (error) {
    // The access token expired (15 minutes): refresh once and try again.
    if (!(error instanceof ApiError && error.status === 401) || !(await refresh())) return null
    return request<Me>('/auth/me', { token: accessToken! })
  }
}

function refresh(): Promise<boolean> {
  refreshing ??= (async () => {
    const refreshToken = localStorage.getItem(REFRESH_KEY)
    if (!refreshToken) return false
    try {
      keep(await request<Tokens>('/auth/refresh', { method: 'POST', body: { refresh_token: refreshToken } }))
      return true
    } catch (error) {
      // Only the server saying no ends the session; a network blip keeps the token.
      if (error instanceof ApiError && error.status === 401) forget()
      return false
    }
  })().finally(() => {
    refreshing = null
  })
  return refreshing
}

export type Access = Me & { permissions: string[] }

export async function protectedRequest<T>(path: string, body?: {role: 'employee' | 'hr_admin'}): Promise<T> {
  const expired = new ApiError(401, 'Please log in again.')
  if (!accessToken && !(await refresh())) throw expired
  const send = () => request<T>('/rbac' + path, {
    method: body ? 'PATCH' : 'GET', body, token: accessToken!,
  })
  try {
    return await send()
  } catch (error) {
    if (!(error instanceof ApiError && error.status === 401)) throw error
    if (!(await refresh())) throw expired
    // Never replay a role change automatically.
    if (body) throw new ApiError(409, 'Session updated. Review access before retrying.')
    return send()
  }
}
