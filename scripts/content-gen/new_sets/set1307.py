import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from algo_fn import fn
# 세트 1307: 알고리즘 단원 137(구간과 탐욕) 응용. 객관식 2 + 빈칸 1 + 순서 1 + 코드 편집기 실습 3 (퀴즈 먼저, 실습 뒤). 심화 아님.
# 근거: 2026-12-15 Jiho 작업량 늘리기(알고리즘 세트 추가). 명세 docs/specs/spec_algorithm_category.md, 편집기 문제 docs/specs/spec_code_editor_quests.md.
# 샌드박스 linux(python3 3.10). 학습자는 solution 함수만 쓰고, 채점은 algo_fn 이 숨은 테스트·큰 입력으로 돌린다.
# 겹침: 1164·1165(구간 합치기·회의실 수·작업 최대로 넣기·첫 빈 시간), 1173(probe_times·oncall_cover·deploy_deadline·quorum_lost),
#   1181(room_assign·cover_ops·min_lateness, 공통 빈 시간 순서), 1189(sla_breach·maint_slots·cidr_merge·ess_cost),
#   1197(restore_order·dump_ship·on_time), 1199(gpu_booking), 1186(fw_allow 구간 빼기·vm_pack 두 개씩 싣기).
#   여기서는 아직 없던 기법을 다룬다: 겹친 구간 중 **우선순위가 가장 높은 것**의 타임라인(시각 순 훑기 + 끝난 항목을 꺼낼 때 버리는 힙),
#   쉬는 간격이 있는 반복 작업의 최소 시간(가장 많은 작업이 뼈대를 정하는 셈), 다른 구간에 **완전히 들어가는** 구간 찾기(시작 오름·끝 내림 정렬 + 지금까지 가장 늦은 끝).
#   퀴즈는 두 리전 반씩 나누기(차이로 정렬하는 교환 논증), 힙에서 끝난 항목 지우기, 예약이 겹치는지 이분 탐색으로 보는 비교, 작은 것부터 합치는 병합 비용(허프만 방식).
#   같은 묶음 1300~1305(1303 mem_place 의 가장 빠듯한 서버 고르기, 1304 mixed_tenants 등)와도 기법이 다르다: 지연 삭제 힙 타임라인·쉬는 간격 세기·덮임 찾기는 이 묶음에 없다.
# 큰 입력 실측(2026-12-15, etude-linux python 3.10·--cpus=1, 한도 3초)은 각 Lab 주석.

# 실측: 바른 풀이 큰 입력 0.28초. 켜진 일정 목록을 구간마다 다시 거르고 최댓값을 찾는 풀이는 timeout 40(일정 4만 개, 동시에 켜진 일정 약 8천 개)


b = SetBuilder(1307, '구간과 탐욕 응용: 우선순위가 겹치는 일정, 쉬는 간격이 있는 재시작, 다른 규칙에 덮인 규칙',
               '구간과 탐욕을 한 단계 응용합니다. 두 리전에 반씩 나눌 때의 정렬 기준, 힙에서 끝난 항목을 지우는 법, 새 예약이 겹치는지 보는 비교, 작은 것부터 합치는 병합 비용을 퀴즈로 익히고, '
               '파이썬 solution 함수를 써서 겹친 스케일 일정 중 실제로 적용되는 일정의 타임라인, 같은 호스트 사이에 쉬는 간격이 필요한 재시작의 최소 시간, '
               '다른 무음 규칙에 완전히 덮인 규칙을 구합니다.',
               'linux', '알고리즘', 137, 170, '⏱️',
               [{"title": "Python 문서: heapq", "url": "https://docs.python.org/3/library/heapq.html"},
                {"title": "Python 문서: bisect", "url": "https://docs.python.org/3/library/bisect.html"}], 1307)
b.use_case = '겹치는 정책·일정이 실제로 언제 무엇으로 적용되는지, 쉬는 간격을 지키는 작업이 얼마나 걸리는지, 쓸모없이 겹친 규칙이 무엇인지를 큰 목록에서도 바로 낼 수 있어요.'

b.choice('두 리전에 반씩 나누기',
         '사용자 **10만 명**을 서울과 도쿄 리전에 **정확히 5만 명씩** 배정합니다. 사용자마다 서울 지연 a 와 도쿄 지연 b 를 알 때, 지연 합이 가장 작아지는 방법은 무엇일까요?',
         '모두를 일단 도쿄에 두었다고 생각하고, 누구를 서울로 옮기면 가장 많이 줄어드는지 보세요.',
         ['`a - b` 가 작은 사람부터 5만 명을 서울로', '`a` 가 작은 사람부터 5만 명을 서울로', '각자 가까운 리전에 넣고, 넘친 쪽은 늦게 온 사람부터 옮긴다', '`min(a, b)` 가 작은 사람부터 가까운 리전에 넣는다'], 0,
         '모두 도쿄에 두면 합은 b 의 합이고, 한 사람을 서울로 옮길 때마다 합이 `a - b` 만큼 바뀝니다. 그러니 `a - b` 가 가장 작은(가장 많이 줄거나 덜 늘어나는) 5만 명을 옮기면 최소입니다. 정렬 한 번이라 O(n log n) 입니다. '
         '예: (서울, 도쿄) 가 A(10, 100), B(20, 25), C(30, 200), D(40, 45) 인 4명을 2명씩 나누면, `a` 순으로는 A·B 가 서울이라 10 + 20 + 200 + 45 = 275, '
         '`a - b` 순(C −170, A −90, B −5, D −5)으로는 C·A 가 서울이라 30 + 10 + 25 + 45 = 110 입니다. 넘친 쪽을 도착 순서로 옮기면 옮겨서 손해가 큰 사람도 옮겨질 수 있고, `min(a, b)` 순으로 넣으면 C(도쿄가 훨씬 나쁨)처럼 꼭 서울로 가야 할 사람이 자리가 다 찬 뒤에 남을 수 있습니다.')

b.choice('끝난 일정을 힙에서 지우기',
         '시각 순으로 훑으며 지금 켜진 일정을 우선순위 힙(`(-우선순위, 이름, 끝)`)에 넣고, 맨 위를 지금 적용되는 일정으로 씁니다. 일정 **20만 개**, 어떤 일정의 끝 시각이 되었는데 그 일정이 힙 가운데 어딘가에 있습니다. 가장 알맞은 처리는 무엇일까요?',
         '힙은 맨 위만 싸게 꺼낼 수 있습니다. 맨 위가 아닌 항목이 끝났다고 해서 지금 답이 바뀌나요?',
         ['그대로 두고, 맨 위에 올라왔을 때 끝났으면 버린다', '`list.remove` 로 찾아 지운 뒤 `heapify` 로 다시 맞춘다', '힙의 키를 끝 시각으로 바꿔 끝나는 순서로 꺼낸다', '끝난 일정은 결과에 영향이 없으니 버리지 않는다'], 0,
         '맨 위가 아닌 항목은 지금 답에 영향이 없으므로, 맨 위를 볼 때만 "끝 ≤ 지금" 인지 확인해 버리면 됩니다(지연 삭제). 항목마다 넣고 꺼내는 일이 한 번씩이라 O(n log n) 입니다. '
         '`remove` + `heapify` 는 결과는 맞지만 매번 O(n) 이라 20만 개에서 수백억 번입니다. 키를 끝 시각으로 바꾸면 맨 위가 우선순위가 가장 높은 일정이 아니게 되고, '
         '끝난 일정을 아예 버리지 않으면 이미 끝난 높은 우선순위 일정이 계속 맨 위에 남아 답이 틀립니다.')

b.fill('새 예약이 겹치는지 보기',
       '받아 둔 점검 예약은 시작 순으로 `starts`, `ends` 에 있고 서로 겹치지 않습니다. 예약은 반열린 구간 `[시작, 끝)` 이라 **한 예약의 끝과 다른 예약의 시작이 같으면 겹치지 않습니다**. '
       '새 요청 `[s, e)` 를 받아도 되는지 가리는 빈칸을 고르세요.',
       '`bisect_right` 로 찾은 i 의 바로 앞 예약은 s 이하에서 시작합니다. 그 예약이 언제 끝나야 겹치지 않나요?',
       'i = bisect.bisect_right(starts, s)\nok = (i == 0 or ends[i - 1] {0} s) and (i == len(starts) or e <= starts[i])',
       ['<=', '<', '>=', '>'], [0],
       '앞 예약 `[starts[i-1], ends[i-1])` 은 s 이하에서 시작하므로, 끝이 s 이하이면 새 요청과 겹치지 않습니다. 끝이 s 와 같으면 맞닿은 것이라 받아야 하므로 `<` 가 아니라 `<=` 입니다. '
       '뒤 예약은 s 보다 늦게 시작하므로 `e <= starts[i]` 이면 겹치지 않습니다. 같은 시각에 시작하는 예약이 있으면 `bisect_right` 가 그 뒤를 가리켜 앞 예약으로 비교되고, 그 예약의 끝은 s 보다 커서 거절됩니다. '
       '예약마다 이웃 둘만 보므로 O(log n) 입니다(받은 예약을 목록에 끼워 넣는 일은 따로 듭니다).')

b.order('작은 것부터 합치는 병합 비용',
        '작은 로그 파일 여러 개를 하나로 합칩니다. 한 번에 두 파일을 합치고, 그 비용은 두 파일 크기의 합입니다(합친 결과도 파일 하나). 총비용이 가장 작아지게 하는 방법을 순서대로 놓으세요.',
        '작은 파일일수록 여러 번 다시 합쳐져도 비용이 적게 듭니다.',
        ['두 크기의 합을 총비용에 더하고, 그 합을 새 파일 크기로 힙에 넣는다',
         '총비용을 출력한다',
         '모든 파일 크기를 힙에 넣는다',
         '위 과정을 힙에 파일이 하나 남을 때까지 되풀이한다',
         '힙에서 가장 작은 크기 두 개를 꺼낸다'],
        [2, 4, 0, 3, 1],
        '모두 힙에 넣고 → 가장 작은 둘을 꺼내 → 합을 비용에 더하고 다시 넣고 → 하나 남을 때까지 되풀이한 뒤 → 총비용을 냅니다. 먼저 합친 파일은 뒤에 또 합쳐질 때마다 다시 비용에 들어가므로 작은 것을 먼저 합칩니다. '
        '예: 40, 10, 30, 20 MB 를 적힌 순서대로 합치면 50 + 80 + 100 = 230 이고, 작은 것부터 합치면 10 + 20 = 30, 30 + 30 = 60, 40 + 60 = 100 으로 190 입니다. 허프만 부호를 만드는 방법과 같고 O(n log n) 입니다.')


fn(b, 'scale_timeline', '겹치는 스케일 일정 중 실제로 적용되는 일정', 'plans',
    r'''
오토스케일 일정 `plans` 는 `[시작, 끝, 우선순위, 이름]` 목록이고 끝 시각 직전까지 켜집니다(분). 같은 이름이 여러 번 나올 수 있습니다.

어느 때든 켜진 일정 중 **우선순위가 가장 큰 것**이 적용되고, 같으면 이름이 앞선 것입니다. 적용되는 일정이 바뀌지 않는 구간마다 `[시작, 끝, 이름]` 을 시각순으로 반환하세요. 같은 이름이 끊김 없이 이어지면 하나로 합치고, 켜진 일정이 없는 시간은 넣지 않습니다.
''', r'''
0 ≤ `plans` 의 길이 ≤ 40,000
시작 < 끝
''',
    [([[0, 600, 10, 'base'], [120, 300, 50, 'promo'], [200, 240, 80, 'deploy'], [280, 420, 50, 'batch'], [600, 760, 1, 'base'], [900, 960, 3, 'freeze']],),
     ([[0, 10, 1, 'a'], [5, 10, 1, 'b']],)],
    ['- 0~120: base 뿐\n- 120~200: promo 가 더 높음. 200~240: deploy 가 더 높음. 240~280: 다시 promo\n- 280~420: batch 와 promo 가 같은 50 이라 이름이 앞선 batch\n- 420~760: base 두 개가 600 에서 끊김 없이 이어짐\n- 900~960: freeze',
     '우선순위가 같으면 이름이 앞선 a 라서 0~10 이 모두 a 입니다.'],
    '시작·끝 시각을 모두 모아 정렬하고, 그 사이 구간마다 "지금 켜진 일정 중 가장 높은 것"을 구하세요. 시작한 일정은 `(-우선순위, 이름, 끝)` 으로 힙에 넣고, 맨 위가 이미 끝났으면 그때 꺼내 버립니다. 구간마다 켜진 일정을 전부 훑으면 큰 입력에서 구간 8만 개 × 켜진 일정 수천 개입니다.',
    r'''
import heapq

def solution(plans):
    plans = sorted(plans)
    times = sorted({t for p in plans for t in p[:2]})
    heap = []                           # 켜진 일정 (-우선순위, 이름, 끝)
    answer = []
    i = 0
    for now, after in zip(times, times[1:]):
        while i < len(plans) and plans[i][0] <= now:
            _, end, rank, name = plans[i]
            heapq.heappush(heap, (-rank, name, end))
            i += 1
        while heap and heap[0][2] <= now:       # 맨 위가 이미 끝났다
            heapq.heappop(heap)
        if not heap:
            continue
        name = heap[0][1]
        if answer and answer[-1][1:] == [now, name]:
            answer[-1][1] = after       # 앞 구간과 이어진다
        else:
            answer.append([now, after, name])
    return answer
''', r'''
적용 일정은 시작·끝 시각에서만 바뀌므로 그 사이 구간마다 한 번만 본다
끝난 일정은 맨 위에 올라왔을 때만 버린다(지연 삭제). 일정마다 넣고 꺼내기 한 번씩이라 O(n log n)
''',
    gen=r'''
import random, heapq
def gen(r, n, T, maxlen, pr, names):
    rows = []
    for _ in range(n):
        s = r.randrange(0, T); e = s + r.randint(1, maxlen)
        rows.append(f'{s} {e} {r.randint(1, pr)} {r.choice(names)}\n')
    return ''.join(rows)
def cases():
    r = random.Random(13071)
    cs = ['', '0 60 5 base\n', '0 60 5 base\n60 120 5 base\n', '0 60 5 base\n70 120 5 base\n', '0 100 5 b\n0 100 5 a\n',
          '0 100 1 base\n20 40 9 peak\n40 60 9 peak\n', '0 100 9 x\n10 20 1 y\n', '10 20 3 a\n10 20 3 a\n0 30 1 b\n',
          '0 50 2 low\n50 100 2 low\n25 75 1 mid\n', '0 10 5 a\n5 15 5 b\n10 20 5 a\n']
    cs += [gen(r, 8, 100, 40, 5, ['a', 'b', 'c']), gen(r, 60, 1000, 300, 10, ['web', 'batch', 'night', 'promo']),
           gen(r, 3000, 100000, 20000, 100, [f'plan{i}' for i in range(40)])]
    return cs
def big():
    r = random.Random(13072)
    return gen(r, 40000, 1000000, 400000, 10 ** 6, [f'plan-{i:04d}' for i in range(5000)])
''',
    read='([[*I(p[:3]), p[3]] for p in map(str.split, L) if p],)', show='"\\n".join(" ".join(map(str, x)) for x in r)',
    brute=r'''
import random, heapq
def solve(inp):
    ps = []
    for l in inp.split('\n'):
        if l.strip():
            s, e, p, n = l.split(); ps.append((int(s), int(e), int(p), n))
    ps.sort()
    times = sorted({x for s, e, p, n in ps for x in (s, e)})
    h, out, j = [], [], 0
    for k in range(len(times) - 1):
        t = times[k]
        while j < len(ps) and ps[j][0] <= t:
            s, e, p, n = ps[j]; heapq.heappush(h, (-p, n, e)); j += 1
        while h and h[0][2] <= t:
            heapq.heappop(h)
        if not h: continue
        n, nt = h[0][1], times[k + 1]
        if out and out[-1][2] == n and out[-1][1] == t: out[-1][1] = nt
        else: out.append([t, nt, n])
    return '\n'.join(f'{a} {b} {n}' for a, b, n in out)
''')

fn(b, 'restart_cooldown', '쉬는 간격이 있는 호스트 재시작에 걸리는 최소 시간', 'n, jobs',
    r'''
`jobs` 에는 재시작할 호스트 이름이 작업마다 들어 있습니다(같은 호스트가 여러 번 나올 수 있음). 1분에 재시작을 하나 하거나 쉴 수 있고, 순서는 마음대로 바꿔도 됩니다. 단, **같은 호스트의 두 재시작 사이에는 다른 작업이나 쉼이 `n` 분 이상** 있어야 합니다.

모든 작업을 끝내는 데 걸리는 **최소 시간(분)** 을 반환하세요.
''', r'''
0 ≤ `n`
0 ≤ `jobs` 의 길이 ≤ 460,000
''',
    [(2, ['web', 'db', 'web', 'cache', 'web', 'db']),
     (1, ['a', 'b', 'c'])],
    ['web, db, cache, web, db, 쉼, web 순서로 하면 **7** 분입니다. web 사이마다 2분 이상 떨어져 있습니다.',
     '같은 호스트가 없으니 쉬지 않고 **3** 분입니다.'],
    '가장 많이 나온 호스트가 뼈대를 정합니다. 그 호스트의 재시작 사이마다 n 분짜리 칸이 생기고, 다른 작업은 그 칸을 채웁니다. 가장 많이 나온 호스트가 여럿이면 마지막 줄에 그만큼 붙습니다. 칸보다 작업이 많으면 쉬는 분이 없으므로 작업 수가 답입니다. 1분씩 흉내 내면 큰 입력의 답이 2억 분이라 끝나지 않습니다.',
    r'''
from collections import Counter

def solution(n, jobs):
    if not jobs:
        return 0
    count = Counter(jobs).values()
    top = max(count)
    last = sum(c == top for c in count)         # 가장 많이 나온 호스트의 수
    # 가장 많은 호스트로 (n + 1)분짜리 칸을 top - 1 개 만들고 마지막에 last 개를 붙인다
    return max(len(jobs), (top - 1) * (n + 1) + last)
''', r'''
가장 많은 호스트 top 번을 n+1 분 간격으로 놓으면 (top-1) 개의 칸과 마지막 줄이 생긴다. 다른 작업은 칸과 마지막 줄에 나눠 들어간다
칸이 모자라면 칸을 넓혀 쉼 없이 다 놓을 수 있으므로 답은 작업 수. 세기 한 번이라 O(작업 수)
''',
    gen=r'''
def gen(r, n, hosts, jobs, skew):
    hs = [f'host-{i:04d}' for i in range(hosts)]
    w = [1 / (i + 1) ** skew for i in range(hosts)]
    js = r.choices(hs, weights=w, k=jobs)
    return f'{n}\n' + ''.join(h + '\n' for h in js)
def cases():
    r = random.Random(13073)
    cs = ['3\n', '0\na\na\n', '2\na\na\n', '2\na\na\nb\nb\n', '1\na\nb\nc\na\n', '5\nweb\n', '2\na\na\na\nb\nb\nb\nc\nc\nd\n',
          '3\na\nb\nc\nd\ne\nf\ng\nh\n', '4\nx\nx\nx\ny\n', '0\na\nb\na\nb\na\n']
    cs += [gen(r, 2, 5, 20, 1.0), gen(r, 7, 3, 30, 0.5), gen(r, 1, 50, 300, 2.0), gen(r, 30, 400, 5000, 1.2), gen(r, 3, 2000, 20000, 0.3)]
    return cs
def big():
    r = random.Random(13074)
    js = ['db-primary'] * 200000 + ['db-replica'] * 200000 + [f'web-{r.randrange(30000):05d}' for _ in range(60000)]
    r.shuffle(js)
    return '999\n' + ''.join(h + '\n' for h in js)
''',
    read='(int(t[0]), t[1:])', show='str(r)',
    brute=r'''
from collections import Counter
def solve(inp):
    ls = [l.strip() for l in inp.split('\n') if l.strip()]
    if not ls: return ''
    n = int(ls[0])
    c = Counter(ls[1:])
    if not c: return '0'
    mx = max(c.values())
    k = sum(1 for v in c.values() if v == mx)
    return str(max(len(ls) - 1, (mx - 1) * (n + 1) + k))
''')

fn(b, 'covered_silence', '다른 무음 규칙에 완전히 덮인 규칙 찾기', 'rules',
    r'''
알림을 끄는 규칙 `rules` 에 `[이름, 시작, 끝]` 이 들어 있습니다. 이름은 모두 다릅니다.

규칙 A 의 시간대가 다른 규칙 B 의 시간대에 **완전히 들어가면**(시작과 끝이 맞닿아도 됩니다) A 는 쓸모없는 규칙입니다. 시간대가 똑같은 규칙이 여럿이면 가장 먼저 나온 것 말고 나머지가 쓸모없습니다.

쓸모없는 규칙의 이름을 `rules` 에 나온 순서대로 반환하세요.
''', r'''
0 ≤ `rules` 의 길이 ≤ 100,000
시작 < 끝
''',
    [([['s1', 100, 400], ['s2', 150, 300], ['s3', 400, 500], ['s4', 100, 400], ['s5', 350, 450], ['s7', 420, 480]],),
     ([['x', 1, 2], ['y', 1, 5]],)],
    ['- s2 는 s1 안에 들어감\n- s4 는 s1 과 똑같고 나중에 나옴\n- s7 은 s3 안에 들어감\n- s5 는 s1 과 s3 에 걸쳐 있어 어느 하나에 들어가지 않음',
     'x 는 y 안에 들어갑니다. 먼저 나왔어도 쓸모없는 규칙입니다.'],
    '시작 오름차순, 시작이 같으면 끝 **내림차순**(같은 구간이면 입력 순서)으로 정렬하세요. 그러면 나를 덮을 수 있는 규칙은 모두 내 앞에 오므로, 앞에서 본 끝 중 가장 늦은 것이 내 끝 이상인지만 보면 됩니다. 규칙마다 다른 규칙을 모두 훑으면 10만 개에서 100억 번입니다.',
    r'''
def solution(rules):
    # 시작이 이른 순, 같으면 끝이 늦은 순. 나를 덮는 규칙은 모두 내 앞에 온다
    order = sorted(range(len(rules)), key=lambda i: (rules[i][1], -rules[i][2]))
    useless = set()
    latest = float('-inf')              # 앞에서 본 가장 늦은 끝
    for i in order:
        end = rules[i][2]
        if end <= latest:
            useless.add(i)
        latest = max(latest, end)
    return [r[0] for i, r in enumerate(rules) if i in useless]
''', r'''
(시작, -끝, 입력 순서) 로 정렬하면 나를 덮는 규칙(시작이 같거나 이르고, 끝이 같거나 늦음)은 늘 내 앞에 있다
앞에 있는 규칙은 모두 시작이 나 이하이므로, 그중 끝이 가장 늦은 것 하나만 비교하면 된다. O(n log n)
''',
    gen=r'''
def gen(r, n, T, nest):
    rows, base = [], []
    t = 0
    for i in range(n):
        if base and r.random() < nest:
            s0, e0 = r.choice(base)
            s = r.randint(s0, e0 - 1); e = r.randint(s + 1, e0)
        else:
            t += r.randint(0, T)
            s = t; e = s + r.randint(1, 4 * T + 1)
            base.append((s, e))
        rows.append((s, e))
    r.shuffle(rows)
    return ''.join(f'sil-{i:06d} {s} {e}\n' for i, (s, e) in enumerate(rows))
def cases():
    r = random.Random(13075)
    cs = ['', 'a 0 10\n', 'a 0 10\nb 0 10\n', 'b 0 10\na 0 10\nc 0 10\n', 'a 0 10\nb 2 5\n', 'b 2 5\na 0 10\n', 'a 0 10\nb 10 20\n',
          'a 0 10\nb 0 5\nc 5 10\n', 'a 0 10\nb 5 15\n', 'a 0 100\nb 10 50\nc 20 40\nd 60 200\n', 'x 5 6\ny 0 3\nz 4 9\nw 1 2\n']
    cs += [gen(r, 10, 5, 0.3), gen(r, 80, 20, 0.2), gen(r, 3000, 50, 0.1), gen(r, 3000, 3, 0.05)]
    return cs
def big():
    return gen(random.Random(13076), 100000, 100, 0.1)
''',
    read='([[p[0], int(p[1]), int(p[2])] for p in map(str.split, L) if p],)', show='"\\n".join(map(str, r))',
    brute=r'''
def solve(inp):
    rs = []
    for l in inp.split('\n'):
        if l.strip():
            rid, s, e = l.split(); rs.append((int(s), -int(e), len(rs), rid))
    red, mx = set(), None
    for s, ne, i, rid in sorted(rs):
        if mx is not None and mx >= -ne: red.add(i)
        mx = -ne if mx is None else max(mx, -ne)
    return '\n'.join(r[3] for r in rs if r[2] in red)
''')

if __name__ == '__main__':
    preview(b)
