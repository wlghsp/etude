import bcrypt from 'bcrypt'
import { db } from '../db.js'

export async function getAllUsers() {
    const [rows] = await db.query("SELECT id, name, email, role FROM user WHERE role = 'member' ORDER BY name")
    return rows
}

export async function createUser(name: string, email: string, password: string) {
  const hashed = await bcrypt.hash(password, 10)
  const [result] = await db.query(
    'INSERT INTO user (name, email, password, role) VALUES (?, ?, ?, ?)',
    [name, email, hashed, 'member']
  ) as any[]
  return { id: result.insertId, name, email, role: 'member'}
}

export async function resetPassword(id: string, password: string) {
    const hashed = await bcrypt.hash(password, 10)
    // 관리자가 정한 비밀번호로 돌아가므로 "본인이 아직 안 바꿈"으로 되돌리고, "이대로 쓸게요"도 지워 안내를 다시 받게 한다
    await db.query('UPDATE user SET password = ?, password_changed_at = NULL, password_nudge_kept_at = NULL WHERE id = ?', [hashed, id])
}

// 손님 계정은 여럿이 함께 쓰므로 비밀번호를 바꿀 수 없다 (docs/specs/spec_guest_account.md)
export class GuestPasswordError extends Error {
  constructor() { super('손님 계정은 비밀번호를 바꿀 수 없어요.') }
}

export async function changeOwnPassword(userId: string, currentPassword: string, newPassword: string) {
  const [rows] = await db.query(
    'SELECT password, is_guest FROM user WHERE id = ?',
    [userId]
  ) as any[]
  
  const user = rows[0]
  if (!user) throw new Error('사용자를 찾을 수 없습니다.')
  if (user.is_guest) throw new GuestPasswordError()
  
  const match = await bcrypt.compare(currentPassword, user.password)
  if (!match) throw new Error('현재 비밀번호가 올바르지 않습니다.')

  const hashed = await bcrypt.hash(newPassword, 10)
    await db.query('UPDATE user SET password = ?, password_changed_at = NOW() WHERE id = ?', [hashed, userId])
}





// 처음 받은 비밀번호를 본인이 바꿨는지, 안내 띠에서 "이대로 쓸게요"를 눌렀는지, 손님 계정인지 (안내 띠·비밀번호 변경 창 표시용)
export async function getPasswordStatus(userId: string): Promise<{ changed: boolean; kept: boolean; guest: boolean }> {
  const [rows] = await db.query('SELECT password_changed_at, password_nudge_kept_at, is_guest FROM user WHERE id = ?', [userId]) as any[]
  return { changed: rows[0]?.password_changed_at != null, kept: rows[0]?.password_nudge_kept_at != null, guest: Boolean(rows[0]?.is_guest) }
}

// "이대로 쓸게요" (docs/specs/spec_password_nudge_keep.md). 이미 눌렀으면 처음 시각을 유지한다.
export async function keepPasswordNudge(userId: string) {
  await db.query('UPDATE user SET password_nudge_kept_at = COALESCE(password_nudge_kept_at, NOW()) WHERE id = ?', [userId])
}
