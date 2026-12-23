import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from algo_fn import fn
# 세트 1197: 알고리즘 단원 137(구간과 탐욕) 실전 심화 실습 — 1181(심화, display 167) 뒤(display 170, 168·169 는 다른 세트가 씀). 코드 편집기 실습만 3개(퀴즈 없음), 심화.
# 근거: 2026-12-15 Jiho 작업량 늘리기(알고리즘 세트 추가). 명세 docs/specs/spec_algorithm_category.md, 편집기 문제 docs/specs/spec_code_editor_quests.md.
# 샌드박스 linux(python3 3.10). 학습자는 solution 함수만 쓰고, 채점은 algo_fn 이 숨은 테스트·큰 입력으로 돌린다.
# 겹침: 1164 는 합치기·동시 접속 최대·끝순 탐욕(퀴즈), 1165 는 시간대 합치기·회의실 수·작업 최대로 넣기(실행기 하나)·첫 빈 시간,
#   1173 은 점검 시각 최소·당번으로 덮기·마감 있는 배포 이익(단위 시간, 이익 힙)·정족수 미달 시간, 1181 은 방 번호 배정·덮인 길이·최대 지연 줄이기(마감순),
#   1189 는 SLA 미달·점검 슬롯 배정·CIDR 요약·축전지 요금, 1177 window_overlap 은 질의 시간대와 겹치는 점검 창 세기.
#   여기서는
#   - restore_order: 장애 복구 순서로 "사용자 × 기다린 분" 합 최소(교환 논법, 분/사용자 비율순 — 1181 은 최대 지연이라 마감순). 지역별 영향 보고를 갱신·합산하는 해시 단계를 앞에 둔다
#   - dump_ship: 사이트마다 덤프 서버 → 전송 회선 두 단계를 거치는 백업의 마지막 전송이 끝나는 시각 최소(존슨 규칙: 덤프<전송 은 덤프 짧은 순으로 앞, 나머지는 전송 긴 순으로 뒤).
#     (2026-12-15 리뷰 반영) 처음 넣었던 runner_jobs(러너 K 대에 구간 최대, 끝순 + 가장 늦게 빈 러너 bisect)는 1199 gpu_booking 과 같은 문제라 바꿨다.
#     고른 이유: 단원 137 의 기존 실습(1164·1165·1173·1181)과 1182~1199 는 구간 고르기·덮기·합치기·스위프, 한 기계의 순서(마감순·비율순·무어-호지슨)까지만 다루고
#     '두 자원이 이어 일하는 순서'는 없다. 근무 인원 미달 구간(스위프)은 1173 quorum_lost·1189 sla_breach 와, 마감에 맞춰 가장 늦게 시작하기는 1181 min_lateness(마감순 누적 합)와
#     같은 셈이라 피했다. 1165 max_jobs 의 쌍대(겹침 최소 삭제)도 아니고 DP 도 아닌 교환 논법 정렬 한 번이다. restore_order(한 기계, 가중 완료 시간)와는 규칙·비교식이 다르다
#   - on_time: 걸리는 시간과 마감이 있는 요청을 마감 안에 가장 많이 끝내기(마감순으로 넣고 넘치면 가장 긴 것을 빼는 최대 힙, 1173 은 단위 시간·이익), 그 개수에서 가장 짧은 총시간까지
# 큰 입력 실측(2026-12-15, etude-linux·python 3.10·--cpus=1, 한도 3초)은 각 Lab 주석.

# 실측(etude-linux, python 3.10, --cpus=1, 부하 약 3): 바른 풀이 0.30초(cmp_to_key 곱셈 비교 0.46초, Fraction 키 0.90초). 남은 서비스 중 비율이 가장 작은 것을 매번 훑어 고르는 풀이는 timeout 30


b = SetBuilder(1197, '구간과 탐욕 실전 심화: 장애 복구 순서, 백업 덤프와 전송 순서, 마감 안에 가장 많이 끝내기',
               '파이썬 solution 함수를 써서 실무 규칙이 얹힌 탐욕 문제를 처음부터 풉니다. 지역별 영향 보고를 모아 사용자가 기다린 시간 합이 가장 작은 장애 복구 순서, '
               '덤프 서버와 전송 회선을 차례로 거치는 백업이 가장 빨리 끝나는 순서, 걸리는 시간과 마감이 있는 요청을 마감 안에 가장 많이 끝내는 수와 그때의 가장 짧은 총시간을 구합니다.',
               'linux', '알고리즘', 137, 170, '🧭',
               [{"title": "Python 문서: heapq", "url": "https://docs.python.org/3/library/heapq.html"},
                {"title": "Python 문서: 정렬 HOW TO", "url": "https://docs.python.org/3/howto/sorting.html"}], 1197)
b.use_case = '장애 복구 우선순위, 백업 덤프·전송 계획, 요청 마감 관리처럼 "무엇부터 할까"를 정해야 하는 운영 일을 정렬과 힙 한 번으로 수십만 건에서도 바로 답할 수 있어요.'
b.advanced = True


fn(b, 'restore_order', '사용자가 기다린 시간이 가장 적은 복구 순서', 'services',
    r'''
멈춘 서비스들을 한 번에 하나씩, 0분부터 쉬지 않고 복구합니다. `services` 는 `[복구에 걸리는 분, 영향받는 사용자 수]` 목록입니다.

서비스가 복구되면 그 서비스의 사용자는 모두 그때까지 기다린 것입니다. 모든 사용자가 **기다린 시간의 합**이 가장 작아지는 순서로 복구할 때, 그 합을 반환하세요.
''', r'''
0 ≤ `services` 의 길이 ≤ 50,000
1 ≤ 걸리는 분, 0 ≤ 사용자 수
''',
    [([[30, 300], [60, 600], [20, 100], [10, 0]],),
     ([[10, 1], [1, 1]],)],
    ['사용자 한 명당 걸리는 분은 30 ÷ 300 = 0.1, 60 ÷ 600 = 0.1, 20 ÷ 100 = 0.2 입니다. 작은 것부터 복구하고, 사용자가 없는 서비스는 맨 뒤로 보냅니다.\n\n- 30분에 복구: 300 × 30 = 9000\n- 90분에 복구: 600 × 90 = 54000\n- 110분에 복구: 100 × 110 = 11000\n\n합은 **74000** 입니다.',
     '1분짜리를 먼저 하면 1 + 11 = **12** 입니다. 거꾸로 하면 10 + 11 = 21 입니다.'],
    '이웃한 두 서비스 a, b 의 순서를 바꿔 보세요. `분a × 사용자b < 분b × 사용자a` 이면 a 가 앞이어야 합이 작습니다. 이 비교는 `분 ÷ 사용자 수` 로 한 번 정렬하는 것과 같습니다(사용자 0 은 나눗셈 전에 따로 뒤로). 매번 남은 서비스 전체를 훑어 다음 것을 고르면 시간이 모자랍니다.',
    r'''
def solution(services):
    # 사용자 한 명당 걸리는 분이 작은 것부터. 사용자가 없으면 맨 뒤
    order = sorted(services, key=lambda x: x[0] / x[1] if x[1] else float('inf'))
    now = total = 0
    for minutes, users in order:
        now += minutes                  # 이 서비스가 복구되는 시각
        total += users * now
    return total
''', r'''
교환 논법: 이웃한 a, b 를 바꾸면 합이 분a×사용자b − 분b×사용자a 만큼 변한다. 그래서 분/사용자 비율순이 가장 작다(가중 완료 시간, 스미스 규칙)
분과 사용자 수가 수만 이하 정수면 서로 다른 비율은 실수로도 구분되고, 같은 비율은 같은 실수가 된다. 걱정되면 fractions.Fraction 이나 곱셈 비교를 쓴다. O(N log N)
''',
    gen=r'''
def gen(r, n, h, T, U, extra):
    names = [f'{r.choice(["api", "db", "web", "mq", "auth"])}{i:05d}' for i in range(n)]
    ls = [f'fix {s} {r.randint(1, T)}' for s in names]
    regions = ['kr', 'jp', 'us', 'eu']
    for _ in range(h):
        ls.append(f'hit {r.choice(names)} {r.choice(regions)} {r.randint(0, U)}')
    for _ in range(extra):
        ls.append(f'hit ghost{r.randrange(100)} kr {r.randint(1, U)}')
        ls.append(f'fix {r.choice(names)} {r.randint(1, T)}')
    r.shuffle(ls)
    return '\n'.join(ls) + '\n'
def cases():
    r = random.Random(11971)
    cs = ['', 'fix api 10\n', 'hit api kr 5\n', 'fix api 10\nhit api kr 5\n', 'fix b 5\nfix a 5\n',
          'fix a 10\nfix b 1\nhit a kr 100\nhit b kr 1\n', 'fix a 4\nfix b 2\nhit a kr 2\nhit b jp 1\n',
          'fix x 3\nhit x kr 9\nhit x kr 1\nfix y 2\nhit y kr 5\n', 'fix a 5\nfix a 1\nhit a us 3\nfix b 2\nhit b us 4\nhit b eu 0\n',
          'fix z 6\nfix m 3\nhit z kr 4\nhit m kr 2\nfix q 1\n']
    cs += [gen(r, 6, 8, 5, 6, 1), gen(r, 12, 20, 4, 3, 2), gen(r, 300, 600, 30, 50, 20), gen(r, 3000, 5000, 100, 1000, 100)]
    return cs
def big():
    # 서비스 5만, 영향 보고 10만(같은 서비스·지역 갱신 많음), 분 1~200·사용자 0~5000 이라 비율이 같은 서비스가 많다
    return gen(random.Random(11972), 50000, 100000, 200, 5000, 2000)
''',
    read='(lambda F, H: [H.setdefault(p[1], {}).__setitem__(p[2], int(p[3])) for p in map(str.split, L) if p and p[0] == "hit"] and None or ([[m, sum(H.get(k, {}).values())] for k, m in F.items()],))({p[1]: int(p[2]) for p in map(str.split, L) if p and p[0] == "fix"}, {})', show='str(r)',
    brute=r'''
from fractions import Fraction
def solve(inp):
    fix, hit = {}, {}
    for x in inp.split('\n'):
        p = x.split()
        if not p: continue
        if p[0] == 'fix': fix[p[1]] = int(p[2])
        else: hit[(p[1], p[2])] = int(p[3])
    users = dict.fromkeys(fix, 0)
    for (s, _), u in hit.items():
        if s in users: users[s] += u
    order = sorted(fix, key=lambda s: (users[s] == 0, Fraction(fix[s], users[s]) if users[s] else 0, s))
    t = tot = 0
    for s in order:
        t += fix[s]; tot += users[s] * t
    return '\n'.join([str(tot)] + order)
_s = solve
def solve(x): return _s(x).split('\n')[0]
''')

fn(b, 'dump_ship', '백업 덤프와 전송을 가장 빨리 끝내는 순서', 'jobs',
    r'''
DB 들을 덤프해 원격지로 보냅니다. `jobs` 는 DB 마다 `[덤프에 걸리는 분, 전송에 걸리는 분]` 입니다.

- DB 마다 덤프가 끝난 **뒤에만** 전송할 수 있습니다.
- 덤프 서버와 전송 회선은 하나씩이고, 각각 한 번에 DB 하나만 다룹니다. 둘은 동시에 일할 수 있습니다.

처리 순서를 마음대로 정할 수 있을 때, **마지막 전송이 끝나는 가장 이른 시각**을 반환하세요. 0분에 시작합니다.
''', r'''
0 ≤ `jobs` 의 길이 ≤ 160,000
1 ≤ 걸리는 분
''',
    [([[3, 6], [6, 2], [2, 7]],),
     ([[5, 1], [1, 4]],)],
    ['[2, 7] → [3, 6] → [6, 2] 순서로 합니다.\n\n- 덤프가 끝나는 시각: 2, 5, 11분\n- 전송이 끝나는 시각: 2 + 7 = 9, 9 + 6 = 15, 15 + 2 = 17분\n\n답은 **17** 입니다. 적힌 순서대로 하면 18분이 걸립니다.',
     '[1, 4] 를 먼저 하면 덤프는 1, 6분에, 전송은 5, 7분에 끝납니다. 답은 **7** 입니다.'],
    '이웃한 두 DB 의 순서를 바꿔 보며 언제 앞이 나은지 따져 보세요. 덤프가 전송보다 짧은 DB 는 회선을 빨리 일하게 하므로 앞쪽에 **덤프가 짧은 순**으로, 나머지는 뒤쪽에 **전송이 긴 순**으로 두면 됩니다. 순서를 정한 뒤 두 쪽이 끝나는 시각을 한 번 따라가면 답입니다.',
    r'''
def solution(jobs):
    front = sorted((d, s) for d, s in jobs if d < s)            # 덤프가 짧은 것부터
    back = sorted(((d, s) for d, s in jobs if d >= s), key=lambda x: -x[1])     # 전송이 긴 것부터
    dumped = sent = 0
    for d, s in front + back:
        dumped += d
        sent = max(sent, dumped) + s    # 덤프도 끝나고 회선도 비어야 보낸다
    return sent
''', r'''
존슨 규칙(두 단계 작업장): 덤프 < 전송 인 DB 는 덤프가 짧은 순으로 앞에, 덤프 ≥ 전송 인 DB 는 전송이 긴 순으로 뒤에 둔다
이웃한 a, b 를 바꿔 보면 min(덤프a, 전송b) ≤ min(덤프b, 전송a) 일 때 a 가 앞이어도 손해가 없고, 위 두 묶음 정렬이 이 조건을 모든 이웃 쌍에 지킨다
덤프 순서와 전송 순서를 같게 두어도 손해가 없어(두 단계면 성립) 한 순서만 정하면 된다. 끝 시각은 전송끝 = max(전송끝, 덤프끝) + 전송. O(N log N)
덤프순으로만, 또는 (덤프-전송)순으로 정렬하면 틀린다. 덤프합 + 마지막 전송 같은 하한은 가운데 DB 가 회선을 기다리게 만들 때 실제보다 작다
''',
    gen=r'''
def pick(r, A, d):
    # 덤프와 전송이 비슷한 DB 가 대부분이고, 가끔 둘 다 크고 전송이 훨씬 긴 DB 가 섞인다(끝나는 시각이 중간 DB 에서 정해지게)
    if r.random() < 0.02:
        a = r.randint(A, 3 * A); return a, a + r.randint(A, 2 * A)
    a = r.randint(1, A); return a, max(1, a + r.randint(-d, d))
def gen(r, sites, A, d, dup):
    ls = []
    for s, n in sites:
        for i in range(n):
            ls.append('%s db%05d %d %d' % ((s, i) + pick(r, A, d)))
    for _ in range(dup):
        s, n = r.choice(sites)
        ls.append('%s db%05d %d %d' % ((s, r.randrange(n)) + pick(r, A, d)))
    r.shuffle(ls)
    return '\n'.join(ls) + '\n'
def cases():
    r = random.Random(11973)
    cs = ['', 'seoul users 3 5\n', 'seoul users 5 3\n', 'a x 2 2\na y 2 2\n', 'a x 1 9\na x 9 1\n',
          'a p 3 1\na q 1 3\n', 'a p 1 3\na q 3 1\n', 'a x 4 1\na y 1 1\na z 2 5\n',
          'b k 5 5\na k 1 1\nb j 1 9\na m 6 2\n', 'a x 3 4\na y 4 3\na z 2 6\na w 6 2\na v 5 5\n']
    for n in (3, 4, 5, 6, 7):
        cs.append(gen(r, [('s1', n), ('s2', n - 1)], 9, 3, 1))
    cs += [gen(r, [('dc-a', 300), ('dc-b', 120), ('dc-c', 5)], 60, 5, 30),
           gen(r, [(f'site{i:02d}', r.randint(1, 800)) for i in range(15)], 100, 8, 200)]
    return cs
def big():
    # main 6만·dr 2만5천·edge 20곳, 덤프 1~600분(가끔 큰 DB). 끝나는 시각이 '덤프 합 + 마지막 전송' 같은 쉬운 하한과 다른 사이트가 섞인다
    r = random.Random(11974)
    sites = [('main', 60000), ('dr', 25000)] + [(f'edge{i:02d}', r.randint(200, 3000)) for i in range(20)]
    return gen(r, sites, 600, 6, 3000)
''',
    read='([list(v) for v in {(p[0], p[1]): (int(p[2]), int(p[3])) for p in map(str.split, L) if p}.values()],)', show='str(r)',
    brute=r'''
def solve(inp):
    js = {}
    for x in inp.split('\n'):
        p = x.split()
        if not p: continue
        js.setdefault(p[0], {})[p[1]] = (int(p[2]), int(p[3]))
    out, M = [], 0
    for site in sorted(js):
        v = js[site].values()
        g1 = sorted((a, b) for a, b in v if a < b)
        g2 = sorted(((a, b) for a, b in v if a >= b), key=lambda t: -t[1])
        t1 = t2 = 0
        for a, b in g1 + g2:
            t1 += a; t2 = max(t2, t1) + b
        out.append(f'{site} {t2}'); M = max(M, t2)
    if out: out.append(f'ALL {M}')
    return '\n'.join(out)
_s = solve
def solve(x):
    y = _s('\n'.join('S %s/%s %s %s' % tuple(z.split()) for z in x.split('\n') if z.strip())).split()
    return y[1] if y else str(0)
''')

fn(b, 'on_time', '마감 안에 가장 많은 요청 끝내기', 'requests',
    r'''
담당자 한 명이 0분부터 요청을 하나씩 처리합니다. `requests` 는 `[걸리는 분, 마감 시각]` 목록입니다. 마감 시각까지 끝내면(딱 맞춰도 됩니다) 지킨 것이고, 지키지 못할 요청은 아예 하지 않습니다.

**지킬 수 있는 요청 수의 최댓값**을 반환하세요.
''', r'''
0 ≤ `requests` 의 길이 ≤ 310,000
1 ≤ 걸리는 분
''',
    [([[2, 3], [3, 5], [1, 5], [3, 8], [2, 9], [6, 6]],),
     ([[5, 4], [3, 3], [2, 4]],)],
    ['[2, 3], [1, 5], [3, 8], [2, 9] 를 마감순으로 하면 2, 3, 6, 8분에 끝나 모두 지킵니다.\n\n- [3, 5] 는 앞의 둘 뒤에 하면 6분에 끝나 마감 5 를 넘김\n- [6, 6] 은 혼자 해야만 지킬 수 있음\n\n답은 **4** 입니다.',
     '[5, 4] 는 혼자 해도 늦습니다. 나머지 둘은 합이 5 라 하나만 지킬 수 있어 **1** 입니다.'],
    '요청을 **마감순**으로 넣어 가며 지금까지 고른 요청의 걸리는분 합을 들고 가세요. 합이 이번 요청의 마감을 넘으면, 고른 요청 중 **가장 오래 걸리는 것 하나**를 빼면 다시 지킬 수 있고 수도 가장 많이 남습니다. 가장 긴 것을 빨리 꺼내려면 최대 힙(부호를 바꾼 최소 힙)을 쓰세요. 넘칠 때마다 고른 목록 전체를 훑어 가장 긴 것을 찾으면 큰 입력(요청 31만)에서 시간이 모자랍니다.',
    r'''
import heapq

def solution(requests):
    chosen = []                         # 고른 요청의 걸리는 분(부호를 바꾼 최대 힙)
    total = 0
    for minutes, deadline in sorted(requests, key=lambda x: x[1]):
        heapq.heappush(chosen, -minutes)
        total += minutes
        if total > deadline:            # 넘치면 가장 오래 걸리는 것을 뺀다
            total += heapq.heappop(chosen)
    return len(chosen)
''', r'''
무어-호지슨: 마감순으로 넣다가 넘치면 가장 긴 요청을 뺀다. 빼는 것이 가장 길어야 남은 합이 가장 작아 뒤 요청이 들어갈 여지가 가장 크다
그래서 매 순간 '지금까지 본 요청 중 가장 많이, 그중 가장 짧게'를 유지한다. O(N log N)
넘친 이번 요청만 버리는 풀이는 틀린다(앞의 긴 요청 하나를 빼면 짧은 둘이 들어갈 수 있음)
''',
    gen=r'''
import random, heapq
def gen(r, n, Tm, slack, dup):
    ls = []
    for i in range(n):
        ls.append(f'r{i} {r.randint(1, Tm)} {r.randint(0, int(n * Tm * slack))}')
    for _ in range(dup):
        ls.append(f'r{r.randrange(n)} {r.randint(1, Tm)} {r.randint(0, int(n * Tm * slack))}')
    return '\n'.join(ls) + '\n'
def cases():
    r = random.Random(11975)
    cs = ['', 'a 5 5\n', 'a 5 4\n', 'a 3 0\nb 1 1\n', 'a 2 3\nb 2 3\n', 'a 4 4\nb 1 4\nc 1 4\nd 1 4\n',
          'big 5 6\ns1 2 7\ns2 2 7\n', 'a 3 5\nb 3 5\nc 2 5\n', 'a 1 2\na 5 9\nb 4 4\n', 'x 2 2\ny 2 4\nz 3 5\nw 1 5\n']
    cs += [gen(r, 6, 5, 0.3, 1), gen(r, 9, 6, 0.4, 2), gen(r, 300, 50, 0.4, 20), gen(r, 4000, 100, 0.3, 200)]
    return cs
def big():
    # 요청 31만(같은 요청 다시 보냄 5천), 걸리는 시간 1~100, 마감은 전체 시간의 0.45 배 안에 고르게. 정렬된 목록에 끼워 넣는 풀이도 걸러지도록 크게 잡았다
    return gen(random.Random(11976), 310000, 100, 0.45, 5000)
''',
    read='([list(v) for v in {p[0]: (int(p[1]), int(p[2])) for p in map(str.split, L) if p}.values()],)', show='str(r)',
    brute=r'''
import random, heapq
def solve(inp):
    req = {}
    for x in inp.split('\n'):
        p = x.split()
        if not p: continue
        req[p[0]] = (int(p[2]), int(p[1]))
    h, T = [], 0
    for d, t in sorted(req.values()):
        heapq.heappush(h, -t); T += t
        if T > d: T += heapq.heappop(h)
    return f'{len(h)} {T}'
_s = solve
def solve(x): return _s(x).split()[0]
''')

if __name__ == '__main__':
    preview(b)
