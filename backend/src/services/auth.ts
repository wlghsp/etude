import bcrypt from 'bcrypt'
import jwt, { type Jwt } from 'jsonwebtoken'
import { db } from '../db.js'


const JWT_SECRET = process.env.JWT_SECRET ?? 'dev-secret'
// 로그인 유지: 안 쓰면 2시간, 최대 12시간 (docs/specs/spec_session_expiry.md)
const IDLE_SEC = 2 * 60 * 60
const MAX_SEC = 12 * 60 * 60

export interface JwtPayload {
    userId: number
    name: string
    email: string
    role: string
    loginAt?: number // 로그인 시각(초). 연장해도 유지한다. 없는 옛 토큰은 iat 를 쓴다
    iat?: number
    exp?: number
}

function issue(user: { userId: number; name: string; email: string; role: string }, loginAt: number) {
    const now = Math.floor(Date.now() / 1000)
    const exp = Math.min(now + IDLE_SEC, loginAt + MAX_SEC)
    const payload: JwtPayload = { userId: user.userId, name: user.name, email: user.email, role: user.role, loginAt, iat: now, exp }
    return jwt.sign(payload, JWT_SECRET)
}

export async function login(email: string, password: string) {
    const [rows] = await db.query(
        'SELECT id, name, email, password, role FROM user WHERE email = ?',
        [email]
    ) as any[]

    const user = rows[0]
    if (!user) throw new Error('이메일 또는 비밀번호가 올바르지 않습니다.')
    
    const match = await bcrypt.compare(password, user.password)
    if (!match) throw new Error('이메일 또는 비밀번호가 올바르지 않습니다.')

    // 로그인 기록 (docs/specs/spec_login_record.md). 기록이 실패해도 로그인은 막지 않는다.
    await db.query('INSERT INTO login_event (user_id) VALUES (?)', [user.id])
        .catch((err) => console.error('[auth] 로그인 기록 실패', err))

    const token = issue({ userId: user.id, name: user.name, email: user.email, role: user.role }, Math.floor(Date.now() / 1000))

    return {
        token,
        user: { id: user.id, name: user.name, email: user.email, role: user.role }
    }
}

export function verifyToken(token: string): JwtPayload {
    const p = jwt.verify(token, JWT_SECRET) as JwtPayload
    const loginAt = p.loginAt ?? p.iat ?? 0
    if (Math.floor(Date.now() / 1000) >= loginAt + MAX_SEC) throw new Error('로그인 최대 유지 시간이 지났습니다.')
    return p
}

// 사용 중인 사람의 토큰을 2시간 더 연장한다. 로그인 시각은 그대로라서 12시간을 넘지 못한다.
export function refreshToken(p: JwtPayload): string {
    return issue(p, p.loginAt ?? p.iat ?? 0)
}
