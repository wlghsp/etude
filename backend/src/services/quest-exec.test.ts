import { describe, it, expect } from 'vitest'
import type Docker from 'dockerode'
import { execCheck } from './quest.js'

// exec.inspect 가 차례로 돌려줄 상태를 받아 가짜 컨테이너를 만든다. 마지막 상태는 계속 반복한다.
function fakeContainer(states: { Running: boolean; ExitCode: number | null }[]) {
  let i = 0
  const exec = {
    start: async () => undefined,
    inspect: async () => states[Math.min(i++, states.length - 1)],
  }
  return { exec: async () => exec } as unknown as Docker.Container
}

describe('execCheck', () => {
  it('시작 직후 아직 실행 전(Running=false, ExitCode=null)이면 실패로 보지 않고 끝날 때까지 기다린다', async () => {
    const c = fakeContainer([
      { Running: false, ExitCode: null },
      { Running: true, ExitCode: null },
      { Running: false, ExitCode: 0 },
    ])
    expect(await execCheck(c, ['true'])).toBe(true)
  })

  it('종료 코드가 0 이 아니면 실패', async () => {
    const c = fakeContainer([{ Running: true, ExitCode: null }, { Running: false, ExitCode: 1 }])
    expect(await execCheck(c, ['false'])).toBe(false)
  })

  it('끝내 시작하지 않으면 제한 시간 뒤 실패', async () => {
    const c = fakeContainer([{ Running: false, ExitCode: null }])
    const t0 = Date.now()
    expect(await execCheck(c, ['true'], 300)).toBe(false)
    expect(Date.now() - t0).toBeGreaterThanOrEqual(300) // 첫 조회에서 바로 실패하지 않고 제한 시간까지 기다렸다
  })
})
