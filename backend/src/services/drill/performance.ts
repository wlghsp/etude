import { about, big, block, choice, clean, fmt, int, josa, number, pick, rounded, shuffle, step, type Question, type Rng, type Skill } from './types.js'

// 성능 수치 갈래의 유형과 문제 생성기. docs/specs/spec_drill.md
// 백분위는 최근접 순위법(작은 것부터 세워 N × p% 번째, 나누어떨어지지 않으면 올림)으로 센다. 문제는 나누어떨어지는 크기만 쓴다.

/** 최근접 순위 백분위. p 는 % 값 */
export const percentile = (values: number[], p: number) => [...values].sort((a, b) => a - b)[Math.ceil(values.length * p / 100 - 1e-9) - 1]!

/** 서로 다른 응답 시간 n개. 대부분 빠르고 끝의 몇 개만 느리다 */
function latencies(rng: Rng, n: number): number[] {
    const out = new Set<number>()
    const slow = n === 10 ? 1 : 2
    while (out.size < n - slow) out.add(int(rng, 20, 99))
    while (out.size < n) out.add(int(rng, 300, 1900))
    return shuffle(rng, [...out])
}

// 섞인 뒤의 백분위를 되묻는 문제: 숫자만 바뀌고 이유는 같다
const cannotMerge = (rng: Rng): Question => {
    const a = int(rng, 8, 20) * 10, b = int(rng, 6, 15) * 100, p = pick(rng, ['p95', 'p99'])
    const mid = fmt((a + b) / 2, 0)
    if (rng() < 0.5) return choice(rng, `서버 A 의 ${p} 는 **${a}ms**, 서버 B 의 ${p} 는 **${b}ms** 입니다. 두 서버의 요청을 모두 합친 ${p} 는 얼마일까요?`,
        '이 두 값만으로는 알 수 없다', [`평균인 ${mid}ms`, `큰 쪽인 ${b}ms`, `더한 ${a + b}ms`],
        `백분위는 요청을 한 줄로 세워 뽑은 값이라 평균 내거나 더할 수 없습니다. B 로 가는 요청이 아주 적으면 ${a}ms 에 가깝고 많으면 ${b}ms 에 가깝습니다. 두 서버의 요청 시간(또는 히스토그램)을 합친 뒤 다시 구해야 합니다.`)
    return choice(rng, `1분마다 구한 ${p} 가 60개 있습니다. 이것으로 **1시간 전체의 ${p}** 를 바르게 구하려면 어떻게 해야 할까요?`,
        '요청 시간이나 히스토그램을 합쳐 다시 구한다', ['60개의 평균을 낸다', '60개 가운데 가장 큰 값을 쓴다', '60개를 요청 수로 가중 평균한다'],
        `백분위는 평균도 가중 평균도 낼 수 없습니다. 가장 큰 값은 "가장 나빴던 1분"이지 1시간의 ${p} 가 아닙니다. 그래서 관측 도구는 구간별 개수(히스토그램)를 저장해 두고 합쳐서 다시 구합니다.`)
}

const PEOPLE = ['접속자', '사용자'] as const

export const PERFORMANCE: Skill[] = [
    { key: 'tps', title: '요청 수를 TPS 로', tip: 'TPS 는 **1초에 처리한 건수**입니다. 건수를 초로 나눕니다. 1분 60초, 1시간 3,600초, 하루 86,400초입니다. 구한 TPS 에 초를 다시 곱해 처음 건수가 나오면 맞게 나눈 것입니다.',
        make: (rng) => {
            if (rng() < 0.35) {
                const n = pick(rng, [1e6, 3e6, 5e6, 1e7, 5e7, 1e8])
                return number(`하루에 요청이 **${big(n)} 건** 들어옵니다. 하루 평균 TPS 는 얼마인가요?`, [
                    step('하루는 몇 초인가요?', '초', 86_400, '24 × 60 × 60 = 86,400'),
                    rounded('건수를 초로 나누면 얼마인가요?', 'TPS', n / 86_400, 0, `${fmt(n)} ÷ 86,400 은 ${about(n / 86_400)}, 반올림해서 ${fmt(n / 86_400, 0)}`),
                ], `검산: 하루를 10만 초로 치면 ${fmt(n / 1e5)} 이 나옵니다. 정확한 값은 그보다 조금 큽니다. 자릿수가 틀렸는지 볼 때 씁니다.`)
            }
            const [label, sec, m] = pick(rng, [['1분', 60, 1], ['5분', 300, 5], ['10분', 600, 10], ['30분', 1800, 30], ['1시간', 3600, 60]] as const), tps = int(rng, 2, 60) * 5
            return number(`**${label}** 동안 요청을 **${fmt(tps * sec)}건** 처리했습니다. 평균 TPS 는 얼마인가요?`, [
                step(`${label}은 몇 초인가요?`, '초', sec, `${m} × 60 = ${fmt(sec)}`),
                step('건수를 초로 나누면 얼마인가요?', 'TPS', tps, `${fmt(tps * sec)} ÷ ${fmt(sec)} = ${tps}`),
            ], `검산: ${tps} × ${fmt(sec)} = ${fmt(tps * sec)} 으로 처음 건수가 다시 나옵니다.`)
        } },
    { key: 'percentile', title: '백분위 직접 구하기', tip: '응답 시간을 **작은 것부터** 세우고 N × p% 번째를 읽습니다. 20개의 p95 는 19번째, 10개의 p50 은 5번째입니다. "p95 = 300ms" 는 "95% 가 300ms 안에 끝났다"는 뜻입니다.',
        make: (rng) => {
            const n = pick(rng, [10, 20]), p = pick(rng, n === 10 ? [50, 90] : [50, 90, 95])
            const v = latencies(rng, n), sorted = [...v].sort((a, b) => a - b), rank = n * p / 100, answer = percentile(v, p)
            const show = n === 10 ? v : sorted
            const lines = Array.from({ length: n / 5 }, (_, i) => show.slice(i * 5, i * 5 + 5).map((x) => String(x).padStart(4)).join(' ')).join('\n')
            return number(`요청 ${n}개의 응답 시간(ms)${n === 10 ? '입니다. 작은 것부터 세워' : '을 작은 것부터 세웠습니다.'} **개수 × ${p}% 번째 값**을 ${josa(`p${p}`, '으로/로')} 읽으면 몇 ms 인가요?${block(lines)}`, [
                step(`작은 것부터 몇 번째 값을 읽어야 하나요?`, '번째', rank, `${n} × ${p}% = ${rank}`),
                step('그 자리의 값은 얼마인가요?', 'ms', answer, `작은 것부터 세우면 ${sorted.join(', ')}. ${rank}번째는 ${answer}`),
            ], `요청의 ${p}% 가 ${answer}ms 안에 끝났다는 뜻입니다. 도구에 따라 앞뒤 값 사이를 이어 조금 다른 값이 나오기도 합니다.`)
        } },
    { key: 'tailcount', title: 'p99 뒤에 있는 사람들', tip: 'p99 는 **100번에 1번은 그보다 느리다**는 뜻입니다. 요청 수에 남은 비율을 곱하면 느린 요청의 수가 나옵니다. p95 는 5%, p99 는 1%, p99.9 는 0.1% 입니다.',
        make: (rng) => {
            const [p, rest] = pick(rng, [['p95', 0.05], ['p99', 0.01], ['p99.9', 0.001]] as const), n = pick(rng, [2, 5, 10, 30, 80, 100, 200]) * 10_000, ms = int(rng, 4, 30) * 100
            const a = Math.round(n * rest)
            return number(`하루 요청이 **${fmt(n / 10_000)}만 건**이고 ${p} 가 **${fmt(ms)}ms** 입니다. ${fmt(ms)}ms 이상 걸린, 가장 느린 쪽 ${fmt(rest * 100)}% 는 하루에 몇 건인가요?`, [
                step('전체의 1% 는 몇 건인가요?', '건', n / 100, `${fmt(n)} ÷ 100 = ${fmt(n / 100)}`),
                step(`${p} 뒤에 남는 ${fmt(rest * 100)}% 는 몇 건인가요?`, '건', a, `${fmt(n / 100)} × ${fmt(rest * 100)} = ${fmt(a)}`),
            ], '비율은 작아 보여도 건수로 바꾸면 크기가 느껴집니다.')
        } },
    { key: 'average', title: '평균이 숨기는 것', tip: '평균은 **비율 × 시간**을 더한 값입니다. 느린 요청이 섞이면 빠른 쪽도 느린 쪽도 겪지 않은 중간 숫자가 나옵니다. 느린 요청의 비율이 s% 면 p(100-s) 보다 높은 백분위에서 비로소 보입니다.',
        make: (rng) => {
            const fast = int(rng, 3, 9) * 10, slow = int(rng, 2, 6) * 1000
            if (rng() < 0.4) {
                const s = pick(rng, [1, 2, 5, 10]), a = (fast * (100 - s) + slow * s) / 100
                const f = fast * (100 - s) / 100, g = slow * s / 100
                return number(`요청의 ${100 - s}% 는 **${fast}ms**, ${s}% 는 **${fmt(slow)}ms** 걸립니다. 평균 응답 시간은 몇 ms 인가요?`, [
                    step(`빠른 쪽의 몫: ${fast} 의 ${100 - s}% 는 얼마인가요?`, 'ms', f, `${fast} × ${100 - s} ÷ 100 = ${fmt(f)}`),
                    step(`느린 쪽의 몫: ${fmt(slow)} 의 ${s}% 는 얼마인가요?`, 'ms', g, `${fmt(slow)} × ${s} ÷ 100 = ${fmt(g)}`),
                    step('더하면 평균은 얼마인가요?', 'ms', a, `${fmt(f)} + ${fmt(g)} = ${fmt(a)}`),
                ], `실제로 ${fmt(a)}ms 걸린 요청은 하나도 없습니다. 그래서 평균과 백분위를 함께 봅니다.`)
            }
            const [s, answer] = pick(rng, [[20, 'p95'], [8, 'p95'], [7, 'p95'], [3, 'p99'], [2, 'p99'], [4, 'p99'], [0.5, 'p99.9'], [0.3, 'p99.9']] as const)
            const all = ['p50', 'p95', 'p99', 'p99.9'], q = Number(answer.slice(1))
            return { kind: 'choice', prompt: `요청의 **${s}%** 만 ${fmt(slow)}ms 로 느리고 나머지는 모두 ${fast}ms 입니다. p50 → p95 → p99 → p99.9 순서로 볼 때, 느린 요청이 **처음으로 드러나는** 지표는 무엇인가요?`, choices: all, answerIndex: all.indexOf(answer),
                explanation: `작은 것부터 세우면 앞의 ${100 - s}% 가 ${fast}ms 입니다. ${answer} 는 ${fmt(q)}% 자리라 그 뒤에 있어 ${fmt(slow)}ms 로 보이고, 그보다 낮은 지표는 ${fast}ms 로 멀쩡해 보입니다.` }
        } },
    { key: 'combine', title: '여러 서버의 수치 합치기', tip: 'TPS 와 요청 수는 **더할 수 있고**, 평균은 요청 수로 **가중**해서 합칠 수 있습니다. 백분위(p50·p95·p99)는 더하지도 평균 내지도 못합니다. 원래 시간이나 히스토그램을 합쳐 다시 구합니다.',
        make: (rng) => {
            const r = rng()
            if (r < 0.5) return cannotMerge(rng)
            if (r < 0.65) return choice(rng, '서버 여러 대의 값을 **그대로 더하면** 전체의 값이 되는 지표는 무엇일까요?', 'TPS', ['p99 응답 시간', '평균 응답 시간', '오류율(%)'],
                '서버마다 1초에 처리한 건수를 더하면 전체가 1초에 처리한 건수입니다. 평균과 오류율은 요청 수로 가중해야 하고, p99 는 원래 시간을 합쳐 다시 구해야 합니다.')
            const w = pick(rng, [[1, 9], [2, 8], [1, 4], [1, 3]] as const), a = int(rng, 3, 9) * 100, b = int(rng, 2, 9) * 10, unit = pick(rng, [100, 1000])
            const avg = (w[0] * a + w[1] * b) / (w[0] + w[1])
            const na = w[0] * unit, nb = w[1] * unit
            return number(`서버 A 는 요청 **${fmt(na)}건**에 평균 **${a}ms**, 서버 B 는 **${fmt(nb)}건**에 평균 **${b}ms** 입니다. 전체 요청의 평균은 몇 ms 인가요?`, [
                step('A 의 요청에 걸린 시간을 모두 더하면 얼마인가요?', 'ms', na * a, `${fmt(na)} × ${a} = ${fmt(na * a)}`),
                step('B 의 요청에 걸린 시간을 모두 더하면 얼마인가요?', 'ms', nb * b, `${fmt(nb)} × ${b} = ${fmt(nb * b)}`),
                step('둘을 더해 전체 건수로 나누면 얼마인가요?', 'ms', avg, `(${fmt(na * a)} + ${fmt(nb * b)}) ÷ ${fmt(na + nb)} = ${fmt(avg)}`),
            ], `두 평균을 그냥 평균 낸 ${fmt((a + b) / 2)}ms 와 다릅니다. 요청이 많은 쪽으로 끌려갑니다.`)
        } },
    { key: 'peak', title: '붐비는 시간의 TPS', tip: '서버는 평균이 아니라 **붐비는 시간**에 맞춥니다. 그 한 시간에 몰리는 건수를 구해 3,600초로 나눕니다. 평균의 몇 배가 흔합니다.',
        make: (rng) => {
            const share = pick(rng, [10, 20, 25]), tps = int(rng, 2, 30) * 10, day = tps * 3600 * 100 / share
            const hour = day * share / 100
            return number(`하루 요청 **${fmt(day)}건** 가운데 **${share}%** 가 점심 한 시간에 몰립니다. 그 한 시간의 평균 TPS 는 얼마인가요?`, [
                step('한 시간에 몰리는 것은 몇 건인가요?', '건', hour, `${fmt(day)} × ${share} ÷ 100 = ${fmt(hour)}`),
                step('한 시간은 몇 초인가요?', '초', 3600, '60 × 60 = 3,600'),
                step('그 한 시간의 TPS 는 얼마인가요?', 'TPS', tps, `${fmt(hour)} ÷ 3,600 = ${tps}`),
            ], `하루 평균은 ${about(day / 86_400, 1)} TPS 이고, 붐빌 때는 그 ${fmt(share * 24 / 100, 1)}배(24시간 × ${share}%)입니다. 평균에 맞춰 준비하면 점심에 무너집니다.`)
        } },
    { key: 'little', title: '동시에 처리 중인 수', tip: '**동시에 처리 중인 수 = TPS × 응답 시간(초)** 입니다(리틀의 법칙). 200 TPS 에 0.5초면 늘 100개가 처리 중입니다. ms 는 1,000으로 나눠 초로 바꾼 뒤 곱합니다.',
        make: (rng) => {
            const n = int(rng, 1, 20) * 5, ms = pick(rng, [20, 50, 100, 200, 250, 500, 2000]), tps = n * 1000 / ms
            const [what, unit] = pick(rng, [['어느 순간에 처리 중인 요청은 평균 몇 개인가요?', '개'], ['요청마다 스레드 하나를 쓴다면, 평균 몇 개의 스레드가 일하고 있나요?', '개'], ['요청이 처리되는 내내 DB 연결 하나를 쥔다면, 평균 몇 개의 연결을 쓰나요?', '개']] as const)
            return number(`**${fmt(tps)} TPS** 이고 응답 시간은 평균 **${fmt(ms)}ms** 입니다. ${what}`, [
                step('응답 시간은 몇 초인가요?', '초', ms / 1000, `${fmt(ms)} ÷ 1,000 = ${ms / 1000}`),
                step('TPS 에 곱하면 얼마인가요?', unit, n, `${fmt(tps)} × ${ms / 1000} = ${n}`),
            ], `응답이 두 배로 느려지면 같은 TPS 에서도 ${n * 2}개가 필요합니다. 느려진 DB 하나가 연결을 바닥내는 까닭입니다.`)
        } },
    { key: 'capacity', title: '일꾼 수가 정하는 최대 TPS', tip: '일꾼(스레드·연결) 하나는 1초에 **1 ÷ 응답 시간(초)** 건을 합니다. 여기에 일꾼 수를 곱하면 넘을 수 없는 최대 TPS 입니다.',
        make: (rng) => {
            const w = int(rng, 1, 20) * 10, ms = pick(rng, [10, 20, 50, 100, 200, 250, 500]), tps = w * 1000 / ms
            const thing = pick(rng, ['작업 스레드가', 'DB 연결이', '워커 프로세스가'])
            return number(`${thing} **${w}개** 있고, 요청 하나가 그것을 **${ms}ms** 동안 붙잡습니다. 이론상 최대 TPS 는 얼마인가요?`, [
                step('하나가 1초(1,000ms)에 몇 건을 하나요?', '건', 1000 / ms, `1,000 ÷ ${ms} = ${fmt(1000 / ms)}`),
                step(`${w}개가 함께 하면 1초에 몇 건인가요?`, 'TPS', tps, `${fmt(1000 / ms)} × ${w} = ${fmt(tps)}`),
            ], '붙잡는 시간을 절반으로 줄이면 같은 수로 두 배를 처리합니다.')
        } },
    { key: 'servers', title: '서버 몇 대가 필요할까', tip: '서버 한 대를 한계까지 쓰지 않습니다. **한 대의 TPS × 목표 사용률**로 필요한 TPS 를 나누고 **올림**합니다. 한 대가 죽어도 버티려면 한 대를 더합니다.',
        make: (rng) => {
            const one = pick(rng, [100, 200, 300, 500, 1000]), use = pick(rng, [50, 60, 70, 80]), safe = one * use / 100, count = int(rng, 2, 11), spare = rng() < 0.4
            const peak = safe * count + Math.round(safe * pick(rng, [0.2, 0.5, 0.8])), need = count + 1
            const steps = [
                step('한 대에 맡길 양은 몇 TPS 인가요?', 'TPS', safe, `${fmt(one)} × ${use} ÷ 100 = ${fmt(safe)}`),
                step('그것으로 나누고 올림하면 몇 대인가요?', '대', need, `${fmt(peak)} ÷ ${josa(fmt(safe), '은/는')} ${about(peak / safe)}, 올림해서 ${need}`),
            ]
            if (spare) steps.push(step('한 대가 죽어도 그만큼 남으려면 몇 대인가요?', '대', need + 1, `${need} + 1 = ${need + 1}`))
            return number(`가장 붐빌 때 **${fmt(peak)} TPS** 를 받아야 합니다. 서버 한 대는 최대 ${fmt(one)} TPS 이고, 평소에 그 **${use}%** 까지만 쓰려고 합니다.${spare ? ' **한 대가 죽어도** 이 기준을 지키려고 합니다.' : ''} 서버는 최소 몇 대가 필요한가요?`, steps,
                `${need - 1}대로는 ${fmt(safe * (need - 1))} TPS 까지라 모자랍니다. 나머지가 조금이라도 있으면 늘 올립니다.`)
        } },
    { key: 'saturation', title: '포화점 찾기', tip: '부하를 올리면 처음에는 TPS 가 함께 오르고 응답 시간은 그대로입니다. 한계에 닿으면 **TPS 는 멈추고 응답 시간만** 늘어납니다. TPS 가 **마지막으로 제대로 오른 자리**가 포화점이고, 그 뒤로는 늘려도 오르지 않습니다.',
        make: (rng) => {
            const base = pick(rng, [50, 100, 200]), k = int(rng, 1, 3), start = pick(rng, [5, 10, 20]), who = pick(rng, PEOPLE)
            const conc = [0, 1, 2, 3, 4].map((i) => start * 2 ** i), cap = conc[k]! * 1000 / base
            const rows = conc.map((c, i) => {
                const tps = i <= k ? c * 1000 / base : Math.round(cap * (1 - (i - k) * 0.01))
                return `${fmt(c).padStart(3)}명  ${fmt(tps).padStart(5)} TPS  ${fmt(c / tps * 1000, 0).padStart(5)} ms`
            })
            const at = conc[k]!
            return { kind: 'choice', prompt: `동시 ${who}를 두 배씩 늘리며 부하 시험을 했습니다(차례로 사람 수, TPS, 평균 응답 시간). **더 늘려도 처리량이 늘지 않는 한계**에 처음 닿은 것은 몇 명일 때인가요?${block(rows.join('\n'))}`,
                choices: conc.slice(0, 4).map((c) => `${c}명`), answerIndex: k,
                explanation: `${at}명까지는 사람이 두 배면 TPS 도 두 배이고 응답은 ${base}ms 그대로입니다. ${at * 2}명부터는 TPS 가 ${fmt(cap)} 근처에 머물고 응답 시간만 두 배로 늡니다. 줄을 서기 시작한 것입니다. 이 서버의 한계는 약 ${fmt(cap)} TPS 입니다.` }
        } },
    { key: 'fanout', title: '여러 곳을 부르면 커지는 꼬리', tip: '한 화면이 서비스 k곳을 함께 부르면 **가장 느린 곳**을 기다립니다. 한 곳이 빠를 확률을 k번 곱하면 **모두 빠를 확률**이고, 1 에서 그것을 빼면 **하나라도 느릴 확률**입니다.',
        make: (rng) => {
            if (rng() < 0.6) {
                const good = pick(rng, [90, 80, 95]) / 100, k = pick(rng, good === 0.95 ? [2] : [2, 3]), all = good ** k
                return number(`한 화면을 그리려고 서비스 **${k}곳**을 동시에 부르고 모두 기다립니다. 서비스마다 **${fmt(100 - good * 100)}%** 의 요청이 느립니다(서로 상관없이). 화면이 느려질 확률은 몇 % 인가요?`, [
                    step('한 곳이 빠를 확률을 소수로 쓰면 얼마인가요?', '', good, `1 - ${fmt(1 - good)} = ${good}`),
                    step(`${k}곳이 모두 빠를 확률은 얼마인가요?`, '', all, `${Array(k).fill(good).join(' × ')} = ${fmt(all, 4)}`),
                    step('하나라도 느릴 확률은 몇 % 인가요?', '%', (1 - all) * 100, `(1 - ${fmt(all, 4)}) × 100 = ${fmt((1 - all) * 100)}`),
                ], `한 곳은 ${fmt(100 - good * 100)}% 인데 화면은 ${fmt((1 - all) * 100)}% 입니다. "하나라도 느릴" 확률을 물으면 "모두 빠를" 확률을 구해 1 에서 뺍니다.`)
            }
            const [k, all] = pick(rng, [[10, 0.904], [20, 0.818], [50, 0.605], [100, 0.366]] as const) // 0.99 ** k 를 소수 셋째 자리까지
            return number(`한 화면을 그리려고 서비스 **${k}곳**을 동시에 부르고 모두 기다립니다. 서비스마다 **1%** 의 요청이 느립니다(서로 상관없이). 0.99 를 ${k}번 곱한 값은 소수 셋째 자리까지 반올림하면 **${all}** 입니다. **이 값으로 계산하면** 화면이 느려질 확률은 몇 % 인가요?`, [
                step(`${k}곳이 모두 빠를 확률은 얼마인가요?`, '', all, `한 곳이 0.99 이니 0.99 를 ${k}번 곱한 값, 문제에 적힌 ${all}`),
                step('하나라도 느릴 확률은 몇 % 인가요?', '%', (1 - all) * 100, `(1 - ${all}) × 100 = ${fmt((1 - all) * 100)}`),
            ], `서비스 하나에서는 100번에 1번인데 화면에서는 약 ${fmt((1 - all) * 100)}% 입니다. 그래서 많이 불리는 서비스는 p99.9 까지 봅니다.`)
        } },
    { key: 'availability', title: '가용성과 허용 시간', tip: '30일은 43,200분입니다. 99% 는 그 1% 인 432분(7시간 남짓), 99.9% 는 43.2분, 99.99% 는 4.32분입니다. 9 가 하나 늘 때마다 10분의 1 이 됩니다.',
        make: (rng) => {
            const goal = pick(rng, [99, 99.5, 99.9, 99.95, 99.99]), rest = clean(100 - goal)
            if (rng() < 0.5) return number(`가용성 목표가 **${goal}%** 입니다. 30일 동안 멈춰도 되는 시간은 모두 몇 분인가요?`, [
                step('30일은 몇 분인가요?', '분', 43_200, '30 × 24 × 60 = 43,200'),
                step('멈춰도 되는 비율은 몇 % 인가요?', '%', rest, `100 - ${goal} = ${rest}`),
                step('멈춰도 되는 시간은 몇 분인가요?', '분', 432 * rest, `43,200 ÷ 100 = 432(1%), 432 × ${rest} = ${fmt(432 * rest)}`),
            ], `9 가 하나 늘 때마다 10분의 1 이 됩니다.`)
            const n = pick(rng, [100, 200, 500, 1000]), all = clean(n * 10_000 * rest / 100), used = pick(rng, [20, 40, 50, 75]), left = all * (100 - used) / 100
            return number(`성공률 목표가 **${goal}%** 이고 이번 달 요청은 **${fmt(n)}만 건**입니다. 허용된 실패(오류 예산)의 **${used}%** 를 이미 썼습니다. 앞으로 몇 건까지 더 실패해도 될까요?`, [
                step('실패해도 되는 비율은 몇 % 인가요?', '%', rest, `100 - ${goal} = ${rest}`),
                step('실패해도 되는 것은 모두 몇 건인가요?', '건', all, `${fmt(n * 100)}건(1%) × ${rest} = ${fmt(all)}`),
                step(`${used}% 를 쓰고 남은 것은 몇 건인가요?`, '건', left, `${fmt(all)} × ${100 - used} ÷ 100 = ${fmt(left)}`),
            ], '남은 예산이 있으면 배포를 이어 가고, 바닥나면 안정에 힘을 씁니다.')
        } },
    { key: 'bandwidth', title: 'TPS 에서 네트워크 양으로', tip: '초당 보내는 양은 **TPS × 응답 크기**입니다. 회선은 비트로 말하니 바이트에 **8** 을 곱합니다. 100MB/s 는 800Mbps 입니다.',
        make: (rng) => {
            const tps = pick(rng, [100, 200, 500, 1000, 2000]), kb = pick(rng, [10, 20, 50, 100, 200]), mb = tps * kb / 1000, bits = rng() < 0.6
            const steps = [
                step('1초에 몇 KB 를 보내나요?', 'KB', tps * kb, `${fmt(tps)} × ${kb} = ${fmt(tps * kb)}`),
                step('MB 로 바꾸면 얼마인가요?', 'MB/s', mb, `${fmt(tps * kb)} ÷ 1,000 = ${fmt(mb)}`),
            ]
            if (bits) steps.push(step('비트로 바꾸면 얼마인가요?', 'Mbps', mb * 8, `${fmt(mb)} × 8 = ${fmt(mb * 8)}`))
            return number(`응답 하나가 평균 **${kb}KB** 이고 **${fmt(tps)} TPS** 를 처리합니다. 나가는 양은 초당 몇 ${bits ? 'Mb(메가비트, Mbps)' : 'MB(메가바이트)'}인가요? (1MB = 1,000KB)`, steps,
                `1Gbps 회선은 초당 125MB 까지입니다. ${mb > 125 ? '이 양은 회선 하나로는 모자랍니다.' : `이 양은 그 ${fmt(mb * 100 / 125, 1)}% 입니다.`}`)
        } },
    { key: 'path', title: '이어 부르기와 함께 부르기', tip: '차례로 부르면 시간을 **더하고**, 동시에 부르고 모두 기다리면 **가장 긴 것**만 남습니다. 먼저 함께 부르는 묶음을 한 숫자로 바꾸고, 그다음에 더합니다.',
        make: (rng) => {
            const first = int(rng, 1, 6) * 10, [b, c, d] = shuffle(rng, [2, 3, 4, 5, 6, 8, 9, 12, 15, 20]).slice(0, 3).map((x) => x * 10) as [number, number, number], last = int(rng, 1, 4) * 10
            const top = Math.max(b, c, d), total = first + top + last
            return number(`서버가 요청을 받으면 **인증(${first}ms)** 을 먼저 하고, 끝나면 **재고(${b}ms)·가격(${c}ms)·추천(${d}ms)** 을 동시에 부릅니다. 셋이 모두 끝나면 **화면 만들기(${last}ms)** 를 합니다. 전체는 몇 ms 인가요?`, [
                step('동시에 부른 셋은 몇 ms 만에 모두 끝나나요?', 'ms', top, `${b}, ${c}, ${d} 가운데 가장 긴 ${top}`),
                step('차례로 하는 것을 모두 더하면 몇 ms 인가요?', 'ms', total, `${first} + ${top} + ${last} = ${total}`),
            ], `셋도 차례로 불렀다면 ${first + b + c + d + last}ms 입니다. 셋 가운데서는 가장 긴 것을 줄여야 전체가 빨라지고, 나머지 둘은 줄여도 그대로입니다.`)
        } },
    { key: 'cache', title: '캐시 적중률의 힘', tip: '원본으로 가는 것은 적중률이 아니라 **빗나간 비율**입니다. 적중률이 95% 에서 90% 로 떨어지면 5% 가 10% 가 되어 DB 가 받는 요청은 **두 배**입니다. 거꾸로 DB 가 견딜 수 있는 비율을 100 에서 빼면 필요한 적중률입니다.',
        make: (rng) => {
            if (rng() < 0.5) {
                const [h1, h2] = pick(rng, [[95, 90], [99, 95], [98, 90], [90, 80], [99, 90], [98, 96], [90, 70], [95, 80]] as const), tps = pick(rng, [1000, 2000, 5000, 10_000, 20_000]), a = tps * (100 - h1) / 100, b = tps * (100 - h2) / 100
                return number(`**${fmt(tps)} TPS** 를 캐시가 먼저 받고, 빗나간 것만 DB 로 갑니다. 적중률이 **${h1}%** 에서 **${h2}%** 로 떨어졌습니다. DB 가 받는 요청은 몇 배가 되나요?`, [
                    step(`적중률 ${h1}% 일 때 DB 로 가는 것은 몇 TPS 인가요?`, 'TPS', a, `${fmt(tps)} × ${100 - h1} ÷ 100 = ${fmt(a)}`),
                    step(`적중률 ${h2}% 일 때는 몇 TPS 인가요?`, 'TPS', b, `${fmt(tps)} × ${100 - h2} ÷ 100 = ${fmt(b)}`),
                    step('몇 배가 됐나요?', '배', b / a, `${fmt(b)} ÷ ${fmt(a)} = ${fmt(b / a)}`),
                ], `적중률은 ${h1 - h2}%p 떨어졌을 뿐인데 DB 는 ${fmt(b / a)}배를 받습니다. 캐시를 비우거나 새로 띄울 때 DB 가 무너지는 까닭입니다.`)
            }
            const miss = pick(rng, [1, 2, 4, 5, 10, 20, 25]), tps = pick(rng, [2000, 5000, 10_000, 20_000]), db = tps * miss / 100
            return number(`**${fmt(tps)} TPS** 를 캐시가 먼저 받고, 빗나간 것만 DB 로 갑니다. DB 는 **${fmt(db)} TPS** 까지만 견딥니다. 적중률은 적어도 몇 % 여야 하나요?`, [
                step('DB 로 보내도 되는 것은 전체의 몇 % 인가요?', '%', miss, `${fmt(db)} ÷ ${fmt(tps)} × 100 = ${miss}`),
                step('나머지는 캐시가 받아야 합니다. 적중률은 몇 % 인가요?', '%', 100 - miss, `100 - ${miss} = ${100 - miss}`),
            ], `적중률이 여기서 ${miss}%p 만 더 떨어져도 DB 는 견딜 수 있는 양의 두 배를 받습니다.`)
        } },
    { key: 'backlog', title: '밀린 일은 언제 다 끝날까', tip: '1초에 **들어온 수 - 처리한 수**만큼 쌓입니다. 들어오는 것이 줄면 **처리하는 수 - 들어오는 수**만큼 줄어듭니다. 쌓인 양을 줄어드는 속도로 나누면 다 끝나는 시간입니다.',
        make: (rng) => {
            const pile = pick(rng, [20, 50, 100]), ratio = pick(rng, [0.5, 1, 2]), drain = pile * ratio, does = pick(rng, [300, 400, 500, 800]), m = pick(rng, [5, 10, 20, 30])
            const comes = does + pile, after = does - drain, stock = pile * m * 60, sec = stock / drain
            return number(`큐에서 1초에 **${does}건**씩 꺼내 처리합니다. 1초에 **${comes}건**씩 **${m}분** 동안 들어왔고, 그 뒤로는 1초에 **${after}건**으로 줄었습니다. 줄어든 때부터 몇 분 뒤에 밀린 일이 다 끝나나요? (처음에는 밀린 일이 없었습니다)`, [
                step('몰리는 동안 1초에 몇 건씩 쌓이나요?', '건', pile, `${comes} - ${does} = ${pile}`),
                step(`${m}분 동안 모두 몇 건이 쌓이나요?`, '건', stock, `${pile} × ${m} × 60 = ${fmt(stock)}`),
                step('줄어든 뒤에는 1초에 몇 건씩 없어지나요?', '건', drain, `${does} - ${after} = ${drain}`),
                step('다 없애는 데 몇 분 걸리나요?', '분', sec / 60, `${fmt(stock)} ÷ ${drain} ÷ 60 = ${fmt(sec / 60)}`),
            ], `몰린 것은 ${m}분인데 ${fmt(sec / 60)}분이 더 지나야 제자리로 돌아옵니다. 처리량에 남는 힘이 적을수록 오래 끌립니다.`)
        } },
    { key: 'retention', title: '로그는 얼마나 쌓일까', tip: '**1초 → 하루 → 보관 기간** 차례로 곱합니다. 초당 1MB 면 하루에 86,400MB, 곧 86.4GB 입니다. 하루치를 먼저 GB 로 바꿔 두면 0 이 줄어 편합니다.',
        make: (rng) => {
            const tps = pick(rng, [100, 200, 500, 1000, 2000]), kb = pick(rng, [0.5, 1, 2, 5]), days = pick(rng, [7, 10, 14, 30]), mb = tps * kb / 1000, day = mb * 86.4
            return number(`요청마다 로그를 **${kb}KB** 씩 남기고 하루 내내 평균 **${fmt(tps)} TPS** 입니다. **${days}일**치를 보관하려면 몇 GB 가 필요한가요? (1MB = 1,000KB, 1GB = 1,000MB)`, [
                step('1초에 몇 MB 가 쌓이나요?', 'MB', mb, `${fmt(tps)} × ${kb} ÷ 1,000 = ${fmt(mb)}`),
                step('하루(86,400초)면 몇 GB 인가요?', 'GB', day, `${fmt(mb)} × 86,400 ÷ 1,000 = ${fmt(day)}`),
                step(`${days}일이면 몇 GB 인가요?`, 'GB', day * days, `${fmt(day)} × ${days} = ${fmt(day * days)}`),
            ], '복제본을 두면 그 수만큼 곱하고, 압축하면 줄어듭니다. 디스크를 끝까지 채우지 않으니 실제로는 여유를 더 둡니다.')
        } },
    { key: 'retry', title: '재시도가 불리는 수', tip: '층마다 저마다 재시도하면 시도 횟수가 **곱해집니다**. 3번씩 시도하는 층이 셋이면 맨 아래는 27번입니다. 모두 실패할 확률도 곱합니다. 10% 로 실패하는 일을 3번 해서 다 실패할 확률은 0.1 × 0.1 × 0.1 입니다.',
        make: (rng) => {
            if (rng() < 0.5) {
                const [r, l] = pick(rng, [[2, 3], [2, 4], [3, 2], [3, 3], [3, 4], [4, 2], [4, 3], [5, 2], [5, 3]] as const), names = ['앱', '게이트웨이', '주문 서비스', '결제 서비스'].slice(0, l)
                return number(`**${names.join(' → ')} → DB** 차례로 부릅니다. DB 앞의 ${l}개 층은 저마다 실패하면 다시 불러 **모두 ${r}번**(첫 시도 포함)까지 시도합니다. DB 가 계속 실패하면 요청 하나에 DB 는 몇 번 불리나요?`,
                    Array.from({ length: l - 1 }, (_, i) => step(`층이 ${i + 2}개면 몇 번인가요?`, '번', r ** (i + 2), `${r ** (i + 1)} × ${r} = ${r ** (i + 2)}`)),
                    `이미 힘든 DB 가 ${r ** l}배의 요청을 받습니다. 그래서 재시도는 한 층에서만 하고, 간격을 점점 늘립니다.`)
            }
            const [p, t] = pick(rng, [[5, 2], [10, 2], [10, 3], [20, 2], [20, 3], [30, 2], [40, 2], [50, 2], [50, 3], [50, 4]] as const), d = p / 100, all = clean(d ** t)
            return number(`한 번 부르면 **${p}%** 의 확률로 실패합니다(부를 때마다 서로 상관없이). 실패하면 다시 불러 **모두 ${t}번**까지 시도합니다. 끝내 실패할 확률은 몇 % 인가요?`, [
                step('한 번 실패할 확률을 소수로 쓰면 얼마인가요?', '', d, `${p} ÷ 100 = ${d}`),
                step(`${t}번 모두 실패할 확률은 얼마인가요?`, '', all, `${Array(t).fill(d).join(' × ')} = ${fmt(all, 6)}`),
                step('% 로 바꾸면 얼마인가요?', '%', all * 100, `${fmt(all, 6)} × 100 = ${fmt(all * 100, 4)}`),
            ], `${p}% 가 ${fmt(all * 100, 4)}% 로 줄었습니다. 다만 서로 상관없이 실패할 때의 이야기입니다. 서버가 죽어 있으면 몇 번을 불러도 실패합니다.`)
        } },
    { key: 'speedup', title: '일꾼을 늘려도 남는 시간', tip: '나눌 수 있는 일만 일꾼 수로 나누고, **나눌 수 없는 일은 그대로 더합니다**(암달의 법칙). 100초 가운데 20초를 나눌 수 없으면 일꾼이 아무리 많아도 20초보다 빨라질 수 없습니다.',
        make: (rng) => {
            const t = pick(rng, [60, 100, 200, 300, 400]), p = pick(rng, [50, 60, 75, 80, 90, 95]), k = pick(rng, [2, 4, 5, 10]), serial = t * (100 - p) / 100, par = t * p / 100, now = serial + par / k
            return number(`혼자 하면 **${t}초** 걸리는 배치가 있습니다. 그 가운데 **${p}%** 는 여러 일꾼이 똑같이 나눌 수 있고 나머지는 나눌 수 없습니다. 일꾼이 **${k}명**이면 몇 초 걸리나요?`, [
                step('나눌 수 없는 일은 몇 초인가요?', '초', serial, `${t} × ${100 - p} ÷ 100 = ${fmt(serial)}`),
                step(`나눌 수 있는 일을 ${k}명이 하면 몇 초인가요?`, '초', par / k, `${t} × ${p} ÷ 100 ÷ ${k} = ${fmt(par / k)}`),
                step('더하면 몇 초인가요?', '초', now, `${fmt(serial)} + ${fmt(par / k)} = ${fmt(now)}`),
            ], `일꾼은 ${k}배인데 ${about(t / now, 1)}배만 빨라졌습니다. 일꾼을 끝없이 늘려도 ${fmt(serial)}초는 남으니 ${fmt(t / serial)}배를 넘을 수 없습니다.`)
        } },
    { key: 'burn', title: '오류 예산이 바닥나는 날', tip: '목표가 99.9% 면 허용된 실패는 0.1% 입니다. 지금 실패율이 그 **몇 배**인지가 소진 속도이고, 30일을 그 배수로 나누면 예산이 바닥나는 날이 나옵니다.',
        make: (rng) => {
            const goal = pick(rng, [99, 99.5, 99.9]), k = pick(rng, [2, 3, 4, 5, 6, 10, 15]), rest = clean(100 - goal), now = clean(rest * k)
            return number(`30일 동안의 성공률 목표가 **${goal}%** 입니다. 30일이 막 시작됐고 요청 수는 늘 일정합니다. 실패율이 계속 **${now}%** 라면 허용된 실패(오류 예산)를 며칠 만에 다 쓰나요?`, [
                step('허용된 실패율은 몇 % 인가요?', '%', rest, `100 - ${goal} = ${rest}`),
                step('지금 실패율은 그 몇 배인가요?', '배', k, `${now} ÷ ${rest} = ${k}`),
                step('30일치를 그 속도로 쓰면 며칠 만에 바닥나나요?', '일', 30 / k, `30 ÷ ${k} = ${fmt(30 / k)}`),
            ], `이 배수(${k})를 소진 속도라고 합니다. 1 이면 30일에 딱 맞게 쓰고, 크면 그만큼 빨리 알려야 합니다.`)
        } },
]
