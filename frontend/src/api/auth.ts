import { BASE, authHeaders } from './base'
import { requestJson } from './serverDown'

export { token } from './base'

export async function loginApi(email: string, password: string) {
  const data = await requestJson(() => fetch(`${BASE}/auth/login`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json'},
    body: JSON.stringify({ email, password })
  }))
  return data as { token: string; user: { id: number; name: string; email: string; role: string }}
}

export async function fetchMe() {
  const res = await fetch(`${BASE}/me`, { headers: authHeaders() })
  if (!res.ok) throw new Error('unauthorized')
  return res.json()
}


export async function changePassword(currentPassword: string, newPassword: string) {
  const res = await fetch(`${BASE}/me/password`, {
    method: 'PATCH',
    headers: { 'Content-Type': 'application/json', ...authHeaders() },
    body: JSON.stringify({ currentPassword, newPassword })
  })
  if (!res.ok) {
    const data = await res.json()
    throw new Error(data.error)
  }
}
// 처음 받은 비밀번호를 본인이 바꿨는지, "이대로 쓸게요"를 눌렀는지 (안내 띠 표시용)
export async function fetchPasswordStatus() {
  const res = await fetch(`${BASE}/me/password-status`, { headers: authHeaders() })
  if (!res.ok) throw new Error('password status failed')
  return res.json() as Promise<{ changed: boolean; kept: boolean }>
}

// 안내 띠의 "이대로 쓸게요"를 계정에 저장한다
export async function keepPasswordNudge() {
  const res = await fetch(`${BASE}/me/password-nudge/keep`, { method: 'PUT', headers: authHeaders() })
  if (!res.ok) throw new Error('password nudge keep failed')
}
