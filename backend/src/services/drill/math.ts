import { about, big, fmt, int, josa, number, pick, rounded, step, type Skill } from './types.js'

// 계산 기초 갈래: 복잡도와 성능 수치를 구할 때 되풀이해 쓰는 셈. docs/specs/spec_drill.md
// 사용자: "수학적 계산에 약하거든 … 대충대충 이뤄지는것보다는 확실한게 자신감 있고 좋잖아" → 어림이 아니라 딱 떨어지는 값을 단계로 구한다.

const zeros = (n: number) => String(n).length - 1
const UNITS = [
    { from: 'ms', to: '초', per: 1000, down: true, values: [50, 250, 1200, 3500, 80] },
    { from: '마이크로초', to: 'ms', per: 1000, down: true, values: [200, 500, 4500, 30_000] },
    { from: 'KB', to: 'MB', note: '1MB = 1,000KB', per: 1000, down: true, values: [500, 2500, 40_000, 750] },
    { from: 'MB', to: 'GB', note: '1GB = 1,000MB', per: 1000, down: true, values: [300, 4500, 64_000, 800] },
    { from: '초', to: 'ms', per: 1000, down: false, values: [0.2, 0.05, 1.5, 0.008] },
    { from: 'GB', to: 'MB', note: '1GB = 1,000MB', per: 1000, down: false, values: [0.5, 1.2, 16, 0.25] },
    { from: '시간', to: '초', per: 3600, down: false, values: [2, 3, 5, 0.5] },
    { from: 'MB/s', to: 'Mbps', per: 8, down: false, values: [5, 12.5, 40, 125] },
    { from: 'Mbps', to: 'MB/s', per: 8, down: true, values: [80, 100, 400, 1000] },
] as const

export const MATH: Skill[] = [
    { key: 'zeros', title: '0 이 많은 수 곱하고 나누기', tip: '3,000 = 3 × 1,000 처럼 **작은 수와 1,000·만 같은 수로 나눠** 따로 셈합니다. 곱하면 0 의 개수를 **더하고**, 나누면 **뺍니다**. 만은 0 이 4개, 백만은 6개, 억은 8개입니다.',
        make: (rng) => {
            const x = int(rng, 2, 9), y = int(rng, 2, 9)
            if (rng() < 0.5) {
                const a = 10 ** int(rng, 3, 6), b = 10 ** int(rng, 1, 4)
                return number(`**${big(x * a)} × ${big(y * b)}** = 얼마인가요?`, [
                    step(`${fmt(x * a)} = ${x} × ${fmt(a)}, ${fmt(y * b)} = ${y} × ${josa(fmt(b), '으로/로')} 나눠 봅니다. ${x} × ${josa(String(y), '은/는')} 얼마인가요?`, '', x * y, `${x} × ${y} = ${x * y}`),
                    step(`${fmt(a)} × ${fmt(b)} 에는 0 이 모두 몇 개인가요?`, '개', zeros(a) + zeros(b), `${fmt(a)} 에 ${zeros(a)}개, ${fmt(b)} 에 ${zeros(b)}개라 ${zeros(a)} + ${zeros(b)} = ${zeros(a) + zeros(b)}`),
                    step('답은 얼마인가요?', '', x * y * a * b, `${x * y} 뒤에 0 을 ${zeros(a) + zeros(b)}개 붙여 ${fmt(x * y * a * b)}`),
                ], `${big(x * y * a * b)} 입니다. 네 자리마다 만, 억으로 끊어 읽으면 자릿수를 틀리지 않습니다.`)
            }
            const b = 10 ** int(rng, 2, 5), a = b * 10 ** int(rng, 1, 3)
            return number(`**${big(x * y * a)} ÷ ${big(y * b)}** = 얼마인가요?`, [
                step(`${fmt(x * y * a)} = ${x * y} × ${fmt(a)}, ${fmt(y * b)} = ${y} × ${josa(fmt(b), '으로/로')} 나눠 봅니다. ${x * y} ÷ ${josa(String(y), '은/는')} 얼마인가요?`, '', x, `${x * y} ÷ ${y} = ${x}`),
                step(`${fmt(a)} ÷ ${fmt(b)} 에는 0 이 몇 개 남나요?`, '개', zeros(a) - zeros(b), `${fmt(a)} 에 ${zeros(a)}개, ${fmt(b)} 에 ${zeros(b)}개라 ${zeros(a)} - ${zeros(b)} = ${zeros(a) - zeros(b)}`),
                step('답은 얼마인가요?', '', x * a / b, `${x} 뒤에 0 을 ${zeros(a) - zeros(b)}개 붙여 ${fmt(x * a / b)}`),
            ], '나눗셈은 같은 개수의 0 을 양쪽에서 지우고 시작해도 됩니다.')
        } },
    { key: 'units', title: '단위 바꾸기', tip: '작은 단위에서 큰 단위로 가면 **나누고**, 큰 단위에서 작은 단위로 가면 **곱합니다**. 초↔ms, MB↔KB 는 1,000, 시간↔초는 3,600, 바이트↔비트는 8 입니다.',
        make: (rng) => {
            const u = pick(rng, UNITS), v = pick<number>(rng, u.values), a = u.down ? v / u.per : v * u.per
            const bits = u.per === 8
            return number(`**${fmt(v, 3)}${u.from}** → ${u.to}로 바꾸면 얼마인가요?${'note' in u ? ` (${u.note})` : ''}`, [
                step(bits ? '1바이트는 몇 비트인가요?' : `1${u.down ? u.to : u.from} = 몇 ${u.down ? u.from : u.to}인가요?`, bits ? '비트' : u.down ? u.from : u.to, u.per, bits ? '1바이트 = 8비트' : `1${u.down ? u.to : u.from} = ${fmt(u.per)}${u.down ? u.from : u.to}`),
                step(`${u.down ? '나누면' : '곱하면'} 얼마인가요?`, u.to, a, `${fmt(v, 3)} ${u.down ? '÷' : '×'} ${fmt(u.per)} = ${fmt(a, 4)}`),
            ], `${u.down ? '더 큰 단위로 바꾸니 숫자는 작아집니다' : '더 작은 단위로 바꾸니 숫자는 커집니다'}. 답이 반대로 나왔다면 곱하기와 나누기를 바꿔 한 것입니다.`)
        } },
    { key: 'percent', title: '퍼센트 구하기', tip: '**1% 를 먼저** 구합니다. 100 으로 나누면 됩니다. 5% 는 그 5배, 0.1% 는 그 10분의 1 입니다. 거꾸로 몇 % 인지는 부분 ÷ 전체 × 100 입니다.',
        make: (rng) => {
            const p = pick(rng, [2, 3, 5, 7, 15, 0.1, 0.5]), n = pick(rng, p < 1 ? [5000, 12_000, 30_000, 250_000, 1_000_000] : [400, 800, 2000, 5000, 12_000, 30_000, 250_000, 1_000_000]), part = n * p / 100
            if (rng() < 0.5) return number(`**${fmt(n)}건**의 **${p}%** 는 몇 건인가요?`, [
                step('1% 는 몇 건인가요?', '건', n / 100, `${fmt(n)} ÷ 100 = ${fmt(n / 100)}`),
                step(`${p}% 는 몇 건인가요?`, '건', part, `${fmt(n / 100)} × ${p} = ${fmt(part)}`),
            ], `소수로 바꿔 ${fmt(n)} × ${josa(fmt(p / 100, 4), '으로/로')} 구해도 같습니다.`)
            return number(`**${fmt(n)}건** 가운데 **${fmt(part)}건**이 실패했습니다. 실패율은 몇 % 인가요?`, [
                step('전체의 1% 는 몇 건인가요?', '건', n / 100, `${fmt(n)} ÷ 100 = ${fmt(n / 100)}`),
                step(`${fmt(part)}건은 그것의 몇 배인가요? 그 배수가 % 입니다.`, '%', p, `${fmt(part)} ÷ ${fmt(n / 100)} = ${p}`),
            ], `${fmt(part)} ÷ ${fmt(n)} × 100 으로 한 번에 구해도 같습니다.`)
        } },
    { key: 'powers', title: '2 의 거듭제곱', tip: '**2¹⁰ = 1,024** 하나를 붙들고 나눠서 셈합니다. 2¹³ 은 2¹⁰ × 2³ = 1,024 × 8 입니다. 곱할 때 위의 작은 수(지수)는 더합니다.',
        make: (rng) => {
            const e = int(rng, 12, 16), r = e - 10, v = 2 ** e
            if (rng() < 0.5) return number(`2 를 **${e}번** 곱하면 얼마인가요?`, [
                step(`2 를 10번 곱한 뒤 ${r}번 더 곱합니다. 2 를 ${r}번 곱하면 얼마인가요?`, '', 2 ** r, `${Array(r).fill(2).join(' × ')} = ${2 ** r}`),
                step(`1,024 에 곱하면 얼마인가요?`, '', v, `1,024 × ${2 ** r} = ${fmt(v)}`),
            ], `1,000 × ${2 ** r} + 24 × ${2 ** r} = ${fmt(1000 * 2 ** r)} + ${josa(fmt(24 * 2 ** r), '으로/로')} 나눠 곱하면 암산으로도 됩니다.`)
            return number(`2 를 몇 번 곱하면 **${fmt(v)}** 인가요? (log₂ ${fmt(v)})`, [
                step(`${josa(fmt(v), '을/를')} 1,024 로 나누면 얼마인가요?`, '', 2 ** r, `${fmt(v)} ÷ 1,024 = ${2 ** r}`),
                step(`${josa(String(2 ** r), '은/는')} 2 를 몇 번 곱한 수인가요?`, '번', r, `${Array(r).fill(2).join(' × ')} = ${josa(String(2 ** r), '이라/라')} ${r}번`),
                step('모두 몇 번인가요?', '번', e, `10 + ${r} = ${e}`),
            ], 'log₂ 는 "2 를 몇 번 곱했나" 를 거꾸로 묻는 말입니다.')
        } },
    { key: 'sums', title: '1 부터 n 까지 더하기', tip: '앞뒤로 짝을 지으면 짝마다 합이 n + 1 입니다. 그래서 1 + 2 + … + n = **n × (n + 1) ÷ 2** 입니다. 겹친 반복의 횟수를 셀 때 늘 나옵니다.',
        make: (rng) => {
            const n = pick(rng, [9, 10, 20, 30, 50, 99, 100, 200])
            return number(`1 + 2 + 3 + … + **${n}** 은 얼마인가요?`, [
                step('맨 앞과 맨 뒤를 더하면 얼마인가요?', '', n + 1, `1 + ${n} = ${n + 1}`),
                step(`거기에 ${josa(String(n), '을/를')} 곱하면 얼마인가요?`, '', n * (n + 1), `${n} × ${n + 1} = ${fmt(n * (n + 1))}`),
                step('두 번씩 더한 셈이니 절반은 얼마인가요?', '', n * (n + 1) / 2, `${fmt(n * (n + 1))} ÷ 2 = ${fmt(n * (n + 1) / 2)}`),
            ], `n² 의 절반쯤입니다. ${n}² ÷ 2 = ${fmt(n * n / 2)} 입니다. 두 값을 견줘 보세요.`)
        } },
    { key: 'change', title: '몇 배, 몇 % 줄었나', tip: '**몇 배 빨라졌나**는 앞 ÷ 뒤, **몇 % 줄었나**는 줄어든 양 ÷ 앞 × 100 입니다. 늘 **앞의 값**이 기준입니다. 절반이 되면 2배 빨라졌고 50% 줄었습니다.',
        make: (rng) => {
            const k = pick(rng, [2, 4, 5, 10]), after = int(rng, 2, 20) * 10, before = after * k, cut = before - after
            if (rng() < 0.4) return number(`응답 시간이 **${fmt(before)}ms** 에서 **${after}ms** 로 줄었습니다. 몇 배 빨라졌나요?`, [
                step('앞의 값을 뒤의 값으로 나누면 얼마인가요?', '배', k, `${fmt(before)} ÷ ${after} = ${k}`),
            ], `같은 일을 "${fmt(100 - 100 / k)}% 줄었다" 고도 말합니다. ${k}배와 ${fmt(100 - 100 / k)}% 는 같은 변화입니다.`)
            return number(`응답 시간이 **${fmt(before)}ms** 에서 **${after}ms** 로 줄었습니다. 몇 % 줄었나요?`, [
                step('줄어든 시간은 몇 ms 인가요?', 'ms', cut, `${fmt(before)} - ${after} = ${fmt(cut)}`),
                step('처음 값의 1% 는 몇 ms 인가요?', 'ms', before / 100, `${fmt(before)} ÷ 100 = ${fmt(before / 100)}`),
                step('줄어든 시간은 몇 % 인가요?', '%', 100 - 100 / k, `${fmt(cut)} ÷ ${fmt(before / 100)} = ${fmt(100 - 100 / k)}`),
            ], `${k}배 빨라졌다고도 말합니다. 뒤의 값 ${josa(String(after), '으로/로')} 나누면 틀립니다. 기준은 늘 바뀌기 전 값입니다.`)
        } },
    { key: 'divide', title: '나누고 반올림·올림', tip: '몇 대, 몇 묶음처럼 **모자라면 안 되는 것**은 올림합니다. 평균처럼 크기를 말하는 것은 반올림합니다. 나눈 몫과 나머지를 먼저 구하면 헷갈리지 않습니다.',
        make: (rng) => {
            const d = pick(rng, [30, 40, 60, 70, 80, 120, 150]), q = int(rng, 3, 14), r = int(rng, 1, d / 10 - 1) * 10, n = d * q + r
            if (rng() < 0.5) return number(`작업 **${fmt(n)}개**를 한 번에 **${d}개**씩 처리합니다. 모두 끝내려면 몇 번 돌려야 하나요?`, [
                step('가득 채운 것은 몇 번인가요? (몫)', '번', q, `${d} × ${q} 까지 들어가고(${fmt(d * q)}), ${d} × ${q + 1} 은 ${fmt(d * (q + 1))} 이라 넘칩니다`),
                step('몇 개가 남나요? (나머지)', '개', r, `${fmt(n)} - ${fmt(d * q)} = ${r}`),
                step('남은 것까지 하면 몇 번인가요?', '번', q + 1, `${q} + 1 = ${q + 1}`),
            ], `${fmt(n)} ÷ ${d} 의 값(${about(n / d)})을 올림한 것입니다. 나머지가 0 일 때만 몫 그대로입니다.`)
            return number(`**${fmt(n)} ÷ ${d}** = 얼마인가요?`, [
                step('몫은 얼마인가요? (정수 부분)', '', q, `${d} × ${q} 까지 들어가고(${fmt(d * q)}), ${d} × ${q + 1} 은 ${fmt(d * (q + 1))} 이라 넘칩니다`),
                step('나머지는 얼마인가요?', '', r, `${fmt(n)} - ${fmt(d * q)} = ${r}`),
                rounded('소수로 나타내면 얼마인가요?', '', n / d, 1, `${r} ÷ ${josa(String(d), '은/는')} ${about(r / d, 3)}, ${q}에 더하면 ${about(n / d, 3)}, 반올림해서 ${fmt(Number((n / d).toFixed(1)))}`),
            ], '나머지 뒤에 0 을 하나 붙여 다시 나누면 소수 첫째 자리가 나옵니다.')
        } },
]
