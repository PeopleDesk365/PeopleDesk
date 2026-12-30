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

export type Permission = 'roles.list' | 'users.create' | 'users.assign_hr_admin'
export type AssignableRole = { id: string; name: 'employee' | 'hr_admin' }

export type Me = {
  permissions: Permission[]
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

// Only retry reads. A second 401 is handled by the session provider.
async function read<T>(path: string): Promise<T> {
  if (!accessToken && !(await refresh())) throw new ApiError(401, 'Please log in.')
  const token = accessToken!
  try {
    return await request<T>(path, { token })
  } catch (error) {
    if (!(error instanceof ApiError && error.status === 401)) throw error
    if (token === accessToken && !(await refresh())) throw error
    if (!accessToken) throw error
    return request<T>(path, { token: accessToken })
  }
}

export function me() {
  return read<Me>('/auth/me')
}

export function listRoles() {
  return read<AssignableRole[]>('/roles')
}

function refresh(): Promise<boolean> {
  refreshing ??= (async () => {
    const refreshToken = localStorage.getItem(REFRESH_KEY)
    if (!refreshToken) return false
    try {
      const tokens = await request<Tokens>('/auth/refresh', {
        method: 'POST', body: { refresh_token: refreshToken },
      })
      if (localStorage.getItem(REFRESH_KEY) !== refreshToken) return false
      keep(tokens)
      return true
    } catch (error) {
      // Only the server saying no ends the session; a network blip keeps the token.
      if (!(error instanceof ApiError && error.status === 401)) throw error
      if (localStorage.getItem(REFRESH_KEY) === refreshToken) forget()
      return false
    }
  })().finally(() => {
    refreshing = null
  })
  return refreshing
}
