// XP 규칙 3판 저장·스키마 (docs/specs/spec_xp_rules_v3.md 수용 조건 3·4)
import { describe, it, expect } from 'vitest'
import fs from 'node:fs'
import path from 'node:path'
import { recColumns, toRec } from './xp.js'

const ROOT = path.resolve(__dirname, '../../..')
const read = (p: string) => fs.readFileSync(path.join(ROOT, p), 'utf8')
const code = (sql: string) => sql.replace(/--.*$/gm, '')
const flat = (s: string) => s.replace(/\s+/g, ' ')
const MIGRATION = 'backend/db/migrations/2026-12-03_xp_rules_v3.sql'

describe('XP 3판 마이그레이션과 스키마', () => {
    it('완료 기록에 객관식 수 칸을 더하고, 옛 기록은 지금 세트 구성으로(실습 뒤 남은 문제 수 이하) 채운다', () => {
        const sql = flat(code(read(MIGRATION)))
        expect(sql).toMatch(/ADD COLUMN IF NOT EXISTS choice_count INT NULL/)
        expect(sql).toMatch(/UPDATE set_completion sc SET sc\.choice_count = LEAST\(.*WHERE sc\.choice_count IS NULL AND sc\.terminal_count IS NOT NULL/)
        // 실습 수를 먼저 같은 방법으로 저장해, 두 값이 같은 시점의 세트 구성을 따른다 (Codex 재점검 권고)
        expect(sql.indexOf('SET sc.terminal_count = LEAST')).toBeGreaterThan(-1)
        expect(sql.indexOf('SET sc.terminal_count = LEAST')).toBeLessThan(sql.indexOf('SET sc.choice_count'))
    })

    it('분야 배율 표를 만들고 네트워크 1.3, k8s·데이터베이스 1.2, Git 0.8 을 넣는다 (다시 실행해도 된다)', () => {
        const sql = flat(code(read(MIGRATION)))
        expect(sql).toMatch(/CREATE TABLE IF NOT EXISTS category_xp_weight/)
        for (const [cat, w] of [['네트워크', '1.30'], ['k8s', '1.20'], ['데이터베이스', '1.20'], ['Git', '0.80']] as const)
            expect(sql).toContain(`('${cat}', ${w})`)
        expect(sql).toMatch(/ON DUPLICATE KEY UPDATE xp_weight = VALUES\(xp_weight\)/)
    })

    it('새 DB 스키마에도 같은 칸·표가 있고, 스냅샷이 분야 배율 표를 담는다', () => {
        const schema = flat(code(read('backend/db/00_schema.sql')))
        expect(schema).toMatch(/choice_count INT NULL/)
        expect(schema).toMatch(/CREATE TABLE (IF NOT EXISTS )?category_xp_weight \( category VARCHAR\(50\) PRIMARY KEY, xp_weight DECIMAL\(3,2\) NOT NULL DEFAULT 1\.00/)
        expect(read('scripts/seed-snapshot.sh')).toMatch(/quest_set quest category_xp_weight schema_migrations/)
    })
})

describe('객관식 수 추정이 세 경로에서 같다 (Codex 점검 차단 1)', () => {
    it('마이그레이션·시작 때 채우기·읽을 때 계산이 같은 식(실습 수가 비면 지금 구성으로 추정한 값을 뺀 상한)을 쓴다', async () => {
        const { choiceEstimate } = await import('./xp.js')
        const { FILL_CHOICE } = await import('./xp-backfill.js')
        const expr = flat(choiceEstimate('sc'))
        expect(expr).toContain("COALESCE(sc.terminal_count, LEAST(sc.quest_count, (SELECT COUNT(*) FROM quest tq WHERE tq.quest_set_id = sc.quest_set_id AND tq.kind = 'terminal')))")
        expect(flat(code(read(MIGRATION)))).toContain(`SET sc.choice_count = ${expr} WHERE sc.choice_count IS NULL AND sc.terminal_count IS NOT NULL`)
        expect(flat(FILL_CHOICE)).toContain(`SET sc.choice_count = ${expr} WHERE sc.choice_count IS NULL AND sc.terminal_count IS NOT NULL`)
        expect(flat(recColumns('sc'))).toContain(`COALESCE(sc.choice_count, ${expr}) AS choice_count`)
    })
})

describe('recColumns / toRec (3판)', () => {
    it('객관식 수(비면 지금 구성으로), 분야 배율(표에 없으면 1), 심화 표시를 함께 읽는다', () => {
        const cols = flat(recColumns('c'))
        expect(cols).toMatch(/COALESCE\(c\.choice_count, LEAST\(c\.quest_count - COALESCE\(c\.terminal_count, LEAST\(c\.quest_count, \(SELECT COUNT\(\*\) FROM quest tq WHERE tq\.quest_set_id = c\.quest_set_id AND tq\.kind = 'terminal'\)\)\), \(SELECT COUNT\(\*\) FROM quest cq WHERE cq\.quest_set_id = c\.quest_set_id AND cq\.kind = 'choice'\)\)\) AS choice_count/)
        expect(cols).toMatch(/category_xp_weight/)
        expect(cols).toMatch(/AS category_weight/)
        expect(cols).toMatch(/AS is_advanced/)
        expect(cols).toMatch(/COALESCE\(d\.kind, q\.kind\).*COALESCE\(d\.wrong, d\.attempts > 1\).*'x', IF\(d\.wrong IS NULL, 0, 1\).*JSON_TABLE\(IF\(JSON_VALID\(c\.detail\), c\.detail, '\[\]'\).*AS question_stats/)
    })

    it('문자열로 온 배율·0/1 심화 표시를 숫자·boolean 으로 바꾸고, 없으면 1·false', () => {
        const base = { id: 1, quest_set_id: 2, day: '2026-12-03', quest_count: 3, hint_free_count: 0, solution_free_count: 0 }
        expect(toRec({ ...base, choice_count: '2', category_weight: '1.30', is_advanced: 1 })).toMatchObject({ choiceCount: 2, categoryWeight: 1.3, advanced: true })
        expect(toRec(base)).toMatchObject({ choiceCount: 0, categoryWeight: 1, advanced: false })
        expect(toRec(base).questions).toBeUndefined()
        expect(toRec({ ...base, question_stats: '[{"k": "terminal", "w": 1, "s": 0, "x": 1}, {"k": "choice", "w": 0, "s": 1}]' }).questions)
            .toEqual([{ kind: 'terminal', wrong: true, selfSolved: false, strict: true }, { kind: 'choice', wrong: false, selfSolved: true, strict: false }])
        expect(toRec({ ...base, question_stats: [{ k: 'fill', w: 0, s: 0 }] }).questions).toEqual([{ kind: 'fill', wrong: false, selfSolved: false, strict: false }])
    })
})
