// 로그인 오류 안내 테스트. 서버가 배포 중이거나 꺼져 있을 때 영문 JSON 오류 대신 안내를 보여 준다 (2026-12-01):
//   backend/node_modules/.bin/tsx --test frontend/src/api/serverDown.test.ts
import test from 'node:test'
import assert from 'node:assert/strict'
import { requestJson, SERVER_DOWN_MESSAGE } from './serverDown.ts'

const respond = (body: string, status: number) => () => Promise.resolve(new Response(body, { status }))

test('서버가 HTML 오류 페이지(502)를 주면 연결 안내를 보인다', async () => {
    await assert.rejects(requestJson(respond('<html><head></head></html>', 502)), { message: SERVER_DOWN_MESSAGE })
})

test('서버에 닿지 못하면 연결 안내를 보인다', async () => {
    await assert.rejects(requestJson(() => Promise.reject(new TypeError('Failed to fetch'))), { message: SERVER_DOWN_MESSAGE })
})

test('비밀번호가 틀리면 서버가 준 문구를 그대로 보인다', async () => {
    await assert.rejects(requestJson(respond(JSON.stringify({ error: '이메일 또는 비밀번호가 맞지 않아요' }), 401)), { message: '이메일 또는 비밀번호가 맞지 않아요' })
})

test('정상 응답이면 JSON 을 돌려준다', async () => {
    assert.deepEqual(await requestJson(respond(JSON.stringify({ token: 't' }), 200)), { token: 't' })
})
