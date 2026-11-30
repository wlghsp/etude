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
    // 관리자가 정한 비밀번호로 돌아가므로 "본인이 아직 안 바꿈"으로 되돌린다
    await db.query('UPDATE user SET password = ?, password_changed_at = NULL WHERE id = ?', [hashed, id])
}

export async function changeOwnPassword(userId: string, currentPassword: string, newPassword: string) {
  const [rows] = await db.query(
    'SELECT password FROM user WHERE id = ?',
    [userId]
  ) as any[]
  
  const user = rows[0]
  if (!user) throw new Error('사용자를 찾을 수 없습니다.')
  
  const match = await bcrypt.compare(currentPassword, user.password)
  if (!match) throw new Error('현재 비밀번호가 올바르지 않습니다.')

  const hashed = await bcrypt.hash(newPassword, 10)
    await db.query('UPDATE user SET password = ?, password_changed_at = NOW() WHERE id = ?', [hashed, userId])
}





// 처음 받은 비밀번호를 본인이 바꿨는지 (안내 띠 표시용)
export async function hasChangedOwnPassword(userId: string): Promise<boolean> {
  const [rows] = await db.query('SELECT password_changed_at FROM user WHERE id = ?', [userId]) as any[]
  return rows[0]?.password_changed_at != null
}
