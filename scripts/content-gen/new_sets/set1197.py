import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from algo_lab import Lab, quest
# 세트 1197: 알고리즘 단원 137(구간과 탐욕) 실전 심화 실습 — 1181(심화, display 167) 뒤(display 170, 168·169 는 다른 세트가 씀). 코드 편집기 실습만 3개(퀴즈 없음), 심화.
# 근거: 2026-12-15 Jiho 작업량 늘리기(알고리즘 세트 추가). 명세 docs/specs/spec_algorithm_category.md, 편집기 문제 docs/specs/spec_code_editor_quests.md.
# 샌드박스 linux(python3 3.10). 학습자는 /root/algo/<이름>.py 를 처음부터 쓰고(뼈대만), 채점은 algo_lab.Lab 이 숨은 입력·큰 입력으로 돌린다.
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
RESTORE = Lab('restore_order', r'''
import random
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
''', 'fix api 30\nfix db 60\nfix search 20\nfix batch 10\nhit api kr 300\nhit api jp 100\nhit db kr 600\nhit search kr 100\nhit api kr 200\nhit mail kr 50\n', big_limit=3)

# 실측(etude-linux, python 3.10, --cpus=1, 부하 0.3): 바른 풀이 0.37초(답 ALL 20208064). 매번 남은 DB 중 min(덤프, 전송)이 가장 작은 것을 훑어 고르는 풀이(존슨의 원래 설명 그대로)는
#   두 가지(인덱스 훑기, min+remove) 모두 timeout 30. 덤프순·전송 긴 순·(덤프-전송)순·입력순·쉬운 하한 max(덤프합+최소전송, 최소덤프+전송합)은 숨은 입력 4~11개와 큰 입력에서 틀린다.
#   n ≤ 7 무작위 4000개에서 순열 전수 탐색과 solve 가 모두 일치(2026-12-15)
SHIP = Lab('dump_ship', r'''
import random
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
''', 'seoul users 4 5\nseoul orders 6 2\nseoul logs 2 7\nbusan pay 5 1\nbusan auth 1 4\nseoul users 3 6\nbusan files 4 4\n', big_limit=3)

# 실측(etude-linux, python 3.10, --cpus=1, 부하 약 3): 바른 풀이 0.54초(답 292565 개). 넘칠 때마다 고른 목록에서 가장 긴 요청을 훑어 빼는 풀이는 timeout 30,
#   정렬된 목록에 bisect.insort 로 끼우고 끝에서 빼는 풀이는 15.9초(목록 밀기 O(N²)). 넘친 이번 요청만 버리는 풀이는 숨은·큰 입력에서 틀린다
#   요청 0~10개(같은 이름 다시 보냄 포함) 무작위 5000개에서 부분집합 전수 탐색(가장 많이, 그중 합 최소)과 solve 가 모두 일치(2026-12-15)
ONTIME = Lab('on_time', r'''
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
''', 'deploy-1 2 3\nreview 4 5\nhotfix 1 5\nreport 3 8\nbackup 2 9\nreview 3 5\naudit 6 6\n', big_limit=3)

b = SetBuilder(1197, '구간과 탐욕 실전 심화: 장애 복구 순서, 백업 덤프와 전송 순서, 마감 안에 가장 많이 끝내기',
               '편집기에 파이썬 코드를 써서 실무 규칙이 얹힌 탐욕 프로그램을 처음부터 씁니다. 지역별 영향 보고를 모아 사용자가 기다린 시간 합이 가장 작은 장애 복구 순서, '
               '덤프 서버와 전송 회선을 차례로 거치는 백업이 가장 빨리 끝나는 순서, 걸리는 시간과 마감이 있는 요청을 마감 안에 가장 많이 끝내는 수와 그때의 가장 짧은 총시간을 구하고, '
               '숨은 입력과 큰 입력(3초 한도)으로 채점합니다.',
               'linux', '알고리즘', 137, 170, '🧭',
               [{"title": "Python 문서: heapq", "url": "https://docs.python.org/3/library/heapq.html"},
                {"title": "Python 문서: 정렬 HOW TO", "url": "https://docs.python.org/3/howto/sorting.html"}], 1197)
b.use_case = '장애 복구 우선순위, 백업 덤프·전송 계획, 요청 마감 관리처럼 "무엇부터 할까"를 정해야 하는 운영 일을 정렬과 힙 한 번으로 수십만 건에서도 바로 답할 수 있어요.'
b.advanced = True


def lab(L, title, desc, hint, sol):
    quest(b, chk, L, title, desc, hint, sol)


lab(RESTORE, '사용자가 기다린 시간이 가장 적은 복구 순서',
    '`restore_order.py` 의 입력은 줄마다 다음 둘 중 하나입니다.\n\n'
    '- `fix 서비스 분`: 그 서비스를 복구하는 데 걸리는 분(1 이상). 같은 서비스가 다시 나오면 나중 값으로 바꿉니다.\n'
    '- `hit 서비스 지역 사용자수`: 그 지역에서 영향받는 사용자 수(0 이상). 같은 서비스·지역이 다시 나오면 **나중 값으로 바꿉니다**(갱신 보고). `fix` 가 없는 서비스의 보고는 무시합니다.\n\n'
    '서비스의 사용자 수는 지역 값의 합입니다. 복구 팀은 한 번에 한 서비스만, 0분부터 쉬지 않고 복구합니다. 서비스가 복구되는 시각(분)에 그 사용자 수를 곱한 값의 합이 **가장 작도록** 순서를 정하세요. '
    '순서는 `분 ÷ 사용자수` 가 작은 서비스부터이고, 이 값이 같으면 이름순, 사용자가 0 인 서비스는 맨 뒤(이름순)입니다.\n\n'
    '첫 줄에 그 합, 다음 줄부터 서비스 이름을 복구 순서대로 한 줄씩 출력하세요. `fix` 가 하나도 없으면 `0` 만 출력합니다.\n\n'
    '예시 입력의 답은 `74000` 과 `api`, `db`, `search`, `batch` 입니다(api 는 kr 이 200 으로 바뀌어 300명, 30÷300 과 db 의 60÷600 이 같아 이름순. 300×30 + 600×90 + 100×110 = 74000, batch 는 사용자가 없어 맨 뒤, mail 은 fix 가 없어 무시).',
    '먼저 `(서비스, 지역)` 을 열쇠로 보고를 덮어써 모은 뒤 서비스별로 더하세요. 이웃한 두 서비스 a, b 의 순서를 바꿀 때 합이 어떻게 변하는지 보면 `분a × 사용자b < 분b × 사용자a` 일 때 a 가 앞이어야 합니다. '
    '이 비교는 비율로 한 번 정렬하는 것과 같습니다(사용자 0 은 나눗셈 전에 따로 뒤로). 매번 남은 서비스 전체를 훑어 다음 서비스를 고르면 큰 입력(서비스 5만)에서 시간이 모자랍니다.',
    "cat > /root/algo/restore_order.py <<'EOF'\nimport sys\n\nfix = {}\nhit = {}\nfor line in sys.stdin.read().split('\\n'):\n    p = line.split()\n    if not p:\n        continue\n    if p[0] == 'fix':\n        fix[p[1]] = int(p[2])\n    else:\n        hit[(p[1], p[2])] = int(p[3])\n\n"
    "users = dict.fromkeys(fix, 0)\nfor (svc, region), n in hit.items():\n    if svc in users:\n        users[svc] += n\n\n"
    "def key(s):\n    if users[s] == 0:\n        return (1, 0, s)\n    return (0, fix[s] / users[s], s)\n\norder = sorted(fix, key=key)\nnow = total = 0\nfor s in order:\n    now += fix[s]\n    total += users[s] * now\nprint(total)\nfor s in order:\n    print(s)\nEOF\n"
    "python3 /root/algo/restore_order.py < /root/algo/restore_order_example.txt\n\n"
    "# 교환 논법: 이웃한 a, b 를 바꾸면 합이 분a×사용자b − 분b×사용자a 만큼 변한다. 그래서 분/사용자 비율순이 가장 작다(가중 완료 시간, 스미스 규칙)\n"
    "# 분과 사용자 수가 수만 이하 정수면 서로 다른 비율은 실수로도 구분되고, 같은 비율은 같은 실수가 된다. 걱정되면 fractions.Fraction 이나 곱셈 비교를 쓴다. O(N log N)")

lab(SHIP, '백업 덤프와 전송을 가장 빨리 끝내는 순서',
    '`dump_ship.py` 의 입력은 줄마다 `사이트 DB 덤프분 전송분`(정수, 1 이상)입니다. 같은 사이트·DB 가 다시 나오면 나중 줄로 바꿉니다.\n\n'
    '사이트마다 덤프 서버 한 대와 원격지로 가는 전송 회선 하나가 있습니다. DB 는 먼저 덤프 서버에서 덤프분 동안 덤프되고, 덤프가 끝난 **뒤에만** 회선으로 전송분 동안 보내집니다. '
    '덤프 서버와 회선은 각각 한 번에 DB 하나만 다루고, 둘은 동시에 일할 수 있습니다(한 DB 를 보내는 동안 다음 DB 를 덤프). 모두 0분에 시작할 수 있고, 처리 순서는 마음대로 정합니다.\n\n'
    '사이트마다 **마지막 전송이 끝나는 시각의 최솟값**을 구해 사이트 이름순으로 `사이트 시각` 을 출력하고, 마지막 줄에 그중 가장 큰 값을 `ALL 시각` 으로 출력하세요. 입력이 비어 있으면 아무것도 출력하지 않습니다.\n\n'
    '예시 입력의 답은 `busan 11`, `seoul 17`, `ALL 17` 입니다(seoul 의 users 는 나중 줄 3·6 으로 바뀜. logs → users → orders 순이면 덤프가 2, 5, 11 분에, 전송이 9, 15, 17 분에 끝남. 입력 순서 users → orders → logs 로 하면 18분).',
    '이웃한 두 DB 의 순서를 바꿔 보며 언제 앞이 나은지 따져 보세요. 덤프가 전송보다 짧은 DB 는 회선을 빨리 일하게 하므로 앞쪽에 덤프가 짧은 순으로, '
    '나머지(덤프 ≥ 전송)는 뒤쪽에 전송이 긴 순으로 두면 됩니다(마지막에는 전송이 짧은 DB 가 남아야 회선이 덜 늦게 끝남). 순서를 정한 뒤 두 서버가 끝나는 시각을 한 번 따라가면 답입니다. '
    '매번 남은 DB 전체를 훑어 다음 것을 고르면 큰 입력(한 사이트에 DB 6만)에서 시간이 모자랍니다.',
    "cat > /root/algo/dump_ship.py <<'EOF'\n" + "import sys\n\nsites = {}\nfor line in sys.stdin.read().split('\\n'):\n    p = line.split()\n    if not p:\n        continue\n    sites.setdefault(p[0], {})[p[1]] = (int(p[2]), int(p[3]))\n\nworst = 0\nfor site in sorted(sites):\n    jobs = sites[site].values()\n    front = sorted((d, s) for d, s in jobs if d < s)\n    back = sorted(((d, s) for d, s in jobs if d >= s), key=lambda t: -t[1])\n    dump_end = send_end = 0\n    for d, s in front + back:\n        dump_end += d\n        send_end = max(send_end, dump_end) + s\n    print(site, send_end)\n    worst = max(worst, send_end)\nif sites:\n    print('ALL', worst)\n" + "EOF\n"
    "python3 /root/algo/dump_ship.py < /root/algo/dump_ship_example.txt\n\n"
    "# 존슨 규칙(두 단계 작업장): 덤프 < 전송 인 DB 는 덤프가 짧은 순으로 앞에, 덤프 ≥ 전송 인 DB 는 전송이 긴 순으로 뒤에 둔다\n"
    "# 이웃한 a, b 를 바꿔 보면 min(덤프a, 전송b) ≤ min(덤프b, 전송a) 일 때 a 가 앞이어도 손해가 없고, 위 두 묶음 정렬이 이 조건을 모든 이웃 쌍에 지킨다\n"
    "# 덤프 순서와 전송 순서를 같게 두어도 손해가 없어(두 단계면 성립) 한 순서만 정하면 된다. 끝 시각은 전송끝 = max(전송끝, 덤프끝) + 전송. O(N log N)\n"
    "# 덤프순으로만, 또는 (덤프-전송)순으로 정렬하면 틀린다. 덤프합 + 마지막 전송 같은 하한은 가운데 DB 가 회선을 기다리게 만들 때 실제보다 작다")

lab(ONTIME, '마감 안에 가장 많은 요청 끝내기',
    '`on_time.py` 의 입력은 줄마다 요청 `이름 걸리는분 마감`(걸리는분 ≥ 1, 마감 ≥ 0)입니다. 같은 이름이 다시 나오면 나중 줄로 바꿉니다(요청을 고쳐 다시 보냄).\n\n'
    '담당자 한 명이 0분부터 요청을 하나씩 처리합니다. 요청을 **마감 시각까지 끝내면**(끝난 시각 ≤ 마감) 지킨 것이고, 지키지 못할 요청은 아예 하지 않습니다. '
    '지킨 요청 수가 **가장 많도록** 고르고, 그런 방법이 여럿이면 고른 요청의 걸리는분 합이 **가장 작은** 것을 고릅니다. `지킨수 걸리는분합` 을 출력하세요. 요청이 없으면 `0 0` 입니다.\n\n'
    '예시 입력의 답은 `4 8` 입니다(review 는 나중 줄 3분으로 바뀜. deploy-1·hotfix·report·backup 을 마감순으로 하면 2, 3, 6, 8 분에 끝나 모두 지킴. review 는 deploy-1·hotfix 뒤에 하면 6분에 끝나 마감 5 를 넘기고, audit 은 6분이 걸려 혼자 해야만 마감 6 을 지킴).',
    '요청을 **마감순**으로 넣어 가며 지금까지 고른 요청의 걸리는분 합을 들고 가세요. 합이 이번 요청의 마감을 넘으면, 고른 요청 중 **가장 오래 걸리는 것 하나**를 빼면 다시 지킬 수 있고 수도 가장 많이 남습니다. '
    '가장 긴 것을 빨리 꺼내려면 최대 힙(부호를 바꾼 최소 힙)을 쓰세요. 넘칠 때마다 고른 목록 전체를 훑어 가장 긴 것을 찾으면 큰 입력(요청 31만)에서 시간이 모자랍니다.',
    "cat > /root/algo/on_time.py <<'EOF'\nimport sys, heapq\n\nreq = {}\nfor line in sys.stdin.read().split('\\n'):\n    p = line.split()\n    if not p:\n        continue\n    req[p[0]] = (int(p[2]), int(p[1]))\n\n"
    "chosen = []\ntotal = 0\nfor deadline, minutes in sorted(req.values()):\n    heapq.heappush(chosen, -minutes)\n    total += minutes\n    if total > deadline:\n        total += heapq.heappop(chosen)\nprint(len(chosen), total)\nEOF\n"
    "python3 /root/algo/on_time.py < /root/algo/on_time_example.txt\n\n"
    "# 무어-호지슨: 마감순으로 넣다가 넘치면 가장 긴 요청을 뺀다. 빼는 것이 가장 길어야 남은 합이 가장 작아 뒤 요청이 들어갈 여지가 가장 크다\n"
    "# 그래서 매 순간 '지금까지 본 요청 중 가장 많이, 그중 가장 짧게'를 유지하고 두 번째 출력값도 맞는다. O(N log N)\n"
    "# 넘친 이번 요청만 버리는 풀이는 틀린다(앞의 긴 요청 하나를 빼면 짧은 둘이 들어갈 수 있음)")

if __name__ == '__main__':
    preview(b)
