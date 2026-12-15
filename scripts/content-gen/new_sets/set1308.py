import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from algo_lab import Lab, quest
# 세트 1308: 알고리즘 단원 130(복잡도 감각) 코드 실습 4 — display_order 29(1190 심화·1300 과 같은 값, id 순으로 그 뒤). 코드 편집기 실습만 4개(쉬움→보통), 퀴즈 없음. 심화 아님.
# 근거: 2026-12-15 Jiho 작업량 늘리기(알고리즘 세트 추가, 6묶음 1308~1315). 명세 docs/specs/spec_algorithm_category.md, 편집기 문제 글 형식 docs/specs/spec_code_editor_quests.md.
# 샌드박스 linux(python3 3.10). 학습자는 빈 뼈대에서 처음부터 쓰고, 채점은 algo_lab.Lab 이 숨은 입력·큰 입력(3초)으로 돌린다.
# 실습만 있는 세트라 emit 은 --rewrite 로 만든다(1166 과 같음).
# 겹침 대조: 1150(복잡도 읽기 퀴즈·cProfile·n 두 배 실측), 1151(중복 제거·대조·세기·대기열·백분위), 1170(두 번 나온 ID·정렬 명단 병합·1차원 구간 합·한 대 뺀 합과 상위 둘),
#   1174(캐시 재귀·경로 앞부분 세기·2차원 누적 합), 1182(로그 유형 열쇠·와일드카드 열쇠·정렬 한 번·위치로 읽기), 1190(차분 배열·바뀐 팀만 고치기·묶음 크기로 쌍 세기),
#   1300(disk_fill 사건 사이 건너뛰기·clock_skew 정렬 뒤 기여도로 차이 합·credit_grant 전역 offset), 1301(conv_pairs·hot_tiles·arp_table), 1302(disk_match·slot_swaps·cache_spot),
#   1303(no_rollback·mem_place·first_reach), 1304(match_alloc·deploy_bundle·mixed_tenants), 1305(deadline_ctx·loop_count·topic_offsets), 1306(ecmp_paths·replica_gap·wide_route),
#   1307(scale_timeline·restart_cooldown·covered_silence), 다른 단원(1161 단조 스택, 1180 순환 짚기)과 다른 기법:
#   - mem_rise: '앞에서 본 것 중 가장 작은 값' 하나만 들고 가며 뒤값 − 앞값의 최댓값(모든 앞·뒤 쌍 대신). 최대 − 최소(순서 무시)·끝 − 처음은 숨은 입력에서 틀린다.
#     1161 days_until_higher 는 단조 스택으로 다음 큰 값, 1300 clock_skew 는 모든 쌍 |차이| 의 합. 여기는 순서가 있는 쌍의 최댓값 하나라 값 하나로 충분하다.
#   - split_nodes: 앞에서 한 번·뒤에서 한 번 훑어 '앞 k 개의 고유 수'·'뒤쪽 고유 수' 표를 만들어 두고 모든 경계를 O(1) 에 비교(앞뒤 두 번 훑기).
#     1170 n_minus_one 은 전체 합 − 자기·상위 둘, 1170 range_traffic 은 더하기 누적 합. 고유 수는 빼기로 구할 수 없어 양쪽 표가 따로 필요하다.
#   - cron_pileup: 주기가 같은 작업을 묶고 주기 p 의 배수만 찾아가 더하면 전체가 T(1 + 1/2 + … ) ≈ T ln T(조화급수). 분마다 모든 작업을 보거나 작업마다 배수를 도는 풀이는 안 된다.
#     1182 cron_gaps 는 하루 작업 시각을 정렬해 간격을 본 것이고, 1190 mem_ranges 는 구간 끝에 ±. 배수 반복의 비용 합을 어림하는 기법은 처음이다.
#   - slot_shuffle: 같은 재배치를 K 번(10¹⁵ 까지) 반복할 때 자리 이동을 사이클로 나눠 K mod 사이클 길이만큼만 돌리기. 1180 cycle_path 는 의존 그래프에서 순환을 '짚는' 것,
#     1300 disk_fill 은 사건 사이를 계산식으로 건너뛰기. 여기는 순열의 사이클 분해로 반복 횟수를 줄인다. 원소마다 K mod L 칸을 한 칸씩 걷는 풀이(사이클 길이²)도 큰 입력에서 막는다.
#     가장 가까운 것은 1302 slot_swaps(랙 슬롯 서버를 시리얼 순으로 맞바꾸기): 같은 '사이클로 나누기'지만 거기는 정렬로 목표 자리를 만들어 사이클마다 L − 1 번(최소 맞바꾸기 수)을 세고,
#     여기는 주어진 이동표를 K 번 거듭 적용한 결과(K mod L 만큼 돌린 배치)를 구한다. 소재도 랙 슬롯이 아니라 DB 클러스터의 샤드 순환 재배치로 바꿨다(독립 리뷰 권고).
# 같은 묶음(1309 해시: seq_runs·slo_combo·team_merge·dup_dirs)과도 기법이 다르다. 손으로 쓴 숨은 입력은 cases() 의 assert 로 형식·조건을 검사한다.
# 큰 입력 실측(2026-12-15, etude-linux·docker --cpus=1·python 3.10, 한도 3초, 느린 풀이는 timeout 30)은 각 Lab 주석.


def sol(name, code, notes):
    return (f"cat > /root/algo/{name}.py <<'EOF'\n{code.strip()}\nEOF\n"
            f"python3 /root/algo/{name}.py < /root/algo/{name}_example.txt\n\n" + notes)


# 실측: 바른 풀이 큰 입력 0.21초, 앞·뒤 샘플 쌍을 모두 보는 풀이·샘플마다 뒤쪽 조각의 max 를 구하는 풀이 모두 timeout 30(프로세스 3개·샘플 24만, 답 23만~31만)
RISE = Lab('mem_rise', r'''
import random
def solve(inp):
    low, best = {}, {}
    for x in inp.split('\n'):
        f = x.split()
        if len(f) != 2: continue
        p, m = f[0], int(f[1])
        if p not in low:
            low[p], best[p] = m, 0
        else:
            if m - low[p] > best[p]: best[p] = m - low[p]
            if m < low[p]: low[p] = m
    return '\n'.join(f'{p} {best[p]}' for p in sorted(best))
def gen(r, procs, n, hi, step):
    cur = {p: r.randint(0, hi) for p in procs}
    out = []
    for _ in range(n):
        p = r.choice(procs)
        cur[p] = min(hi, max(0, cur[p] + r.randint(-step, step)))
        out.append(f'{p} {cur[p]}\n')
    return ''.join(out)
def cases():
    r = random.Random(13081)
    cs = ['', 'api 5\n', 'api 5\napi 5\n', 'api 9\napi 3\n',               # 한 번·같은 값·줄기만 → 0
          'api 3\napi 9\napi 1\napi 4\n',                                     # 최대 − 최소(9−1)가 아니라 6
          'api 10\napi 1\napi 2\napi 20\napi 0\n',                            # 끝 − 처음(−10)이 아니라 19
          'b 100\na 1\nb 50\na 0\nb 70\na 1000000000\n',
          '\nw 5\n\nw 8\n']
    cs += [gen(r, ['api', 'worker', 'batch'], 30, 50, 10), gen(r, [f'p{i:02d}' for i in range(50)], 3000, 100000, 3000)]
    for c in cs:
        for x in c.split('\n'):
            if x: f = x.split(); assert len(f) == 2 and int(f[1]) >= 0, x
    return cs
def big():
    return gen(random.Random(13082), ['api-gw', 'ingest', 'report'], 240000, 10 ** 6, 2000)
''', 'api 300\nworker 120\napi 280\nworker 500\napi 350\nbatch 900\nworker 200\napi 260\nworker 650\nbatch 400\n', big_limit=3)

# 실측: 바른 풀이 큰 입력 0.24초, 앞쪽은 늘려 가고 뒤쪽은 경계마다 set 으로 다시 세는 풀이 timeout 30(요청 20만, 09:00:00~20:01:35 시각순, 답 k=147782 로 가운데·끝이 아님)
SPLIT = Lab('split_nodes', r'''
import random
def solve(inp):
    us = [f[1] for f in (x.split() for x in inp.split('\n')) if len(f) == 2]
    n = len(us)
    if n < 2: return 'none'
    back, seen = [0] * (n + 1), set()
    for i in range(n - 1, -1, -1):
        seen.add(us[i]); back[i] = len(seen)
    seen, best = set(), None
    for k in range(1, n):
        seen.add(us[k - 1])
        c = max(len(seen), back[k])
        if best is None or c < best[0]: best = (c, k, len(seen), back[k])
    return f'{best[1]} {best[2]} {best[3]}'
def gen(r, segs, step=3):
    # segs: (줄 수, 사용자 수) 를 차례로 이어 만든다. 09:00:00 부터 줄마다 0~step 초(소수면 그 비율로 1초) 늘고, 같은 초에 여러 줄이 올 수 있다
    t = 9 * 3600
    out = []
    for n, nu in segs:
        for _ in range(n):
            t += r.randint(0, step) if isinstance(step, int) else (r.random() < step)
            assert t < 24 * 3600
            out.append(f'{t // 3600:02d}:{t // 60 % 60:02d}:{t % 60:02d} u{r.randint(1, nu)}\n')
    return ''.join(out)
def check(c):
    prev = ''
    for x in c.split('\n'):
        if x:
            f = x.split(); assert len(f) == 2 and len(f[0]) == 8 and f[0][2] == ':' == f[0][5] and f[0] >= prev, x
            prev = f[0]
def cases():
    r = random.Random(13083)
    cs = ['', '09:00:00 kim\n', '09:00:00 kim\n09:00:01 lee\n', '09:00:00 kim\n09:00:01 kim\n',
          '09:00:00 a\n09:00:01 b\n09:00:02 a\n09:00:03 b\n',                 # 동점: 가장 앞 경계
          '09:00:00 a\n09:00:01 a\n09:00:02 a\n09:00:03 b\n09:00:04 c\n09:00:05 d\n',
          '09:00:00 a\n09:00:01 b\n09:00:02 c\n09:00:03 a\n09:00:04 b\n09:00:05 c\n09:00:06 d\n',
          '\n09:00:00 x\n\n09:00:01 y\n09:00:02 x\n']
    cs += [gen(r, [(25, 6)]), gen(r, [(400, 40)]), gen(r, [(3000, 900)])]
    for c in cs: check(c)
    return cs
def big():
    r = random.Random(13084)
    # 앞쪽은 사용자가 적고 뒤쪽은 많게 해 균형 경계가 가운데에서 벗어나게. 한 번에 이어 만들어 시각순·하루 안(약 20시까지)
    c = gen(r, [(120000, 20000), (80000, 60000)], 0.2)
    check(c)
    return c
''', '09:00:01 kim\n09:00:03 lee\n09:00:04 kim\n09:00:09 park\n09:00:12 kim\n09:00:15 choi\n09:00:20 lee\n09:00:21 jung\n', big_limit=3)

# 실측: 바른 풀이 큰 입력 0.43~0.46초, 분마다 약수를 찾는 풀이 27초, 작업마다 배수를 도는 풀이·분마다 모든 주기를 보는 풀이 timeout 30(T 50만·작업 10만, peak 360360·over 317693·quiet 167768)
CRON = Lab('cron_pileup', r'''
import random
def solve(inp):
    ls = [x.split() for x in inp.split('\n') if x.strip()]
    if not ls: return ''
    T, L = int(ls[0][0]), int(ls[0][1])
    per = {}
    for f in ls[1:]:
        p = int(f[1])
        if p <= T: per[p] = per.get(p, 0) + 1
    cnt = [0] * (T + 1)
    for p, c in per.items():
        for t in range(p, T + 1, p): cnt[t] += c
    peak = 1
    for t in range(2, T + 1):
        if cnt[t] > cnt[peak]: peak = t
    over = sum(1 for t in range(1, T + 1) if cnt[t] > L)
    quiet = sum(1 for t in range(1, T + 1) if cnt[t] == 0)
    return f'peak {peak} {cnt[peak]}\nover {over}\nquiet {quiet}'
def gen(r, T, L, n, small, big_max):
    out = [f'{T} {L}\n']
    for i in range(n):
        p = r.choice(small) if r.random() < 0.5 else r.randint(31, big_max)
        out.append(f'job{i:06d} {p}\n')
    return ''.join(out)
def cases():
    r = random.Random(13085)
    cs = ['', '10 0\n', '1 0\nonly 1\n', '5 1\na 7\n',                   # 작업 없음·한 분·주기가 T 보다 큼
          '6 1\na 2\nb 3\n',                                                 # 6분에 둘
          '12 2\na 4\nb 4\nc 6\nd 6\ne 3\n',                                 # 같은 주기 여럿, 동점은 이른 분
          '100 0\nx 1\n',                                                    # 빈 분 없음
          '30 1\nm 5\nn 7\n']
    cs += [gen(r, 60, 2, 12, [2, 3, 4, 6, 10], 90), gen(r, 5000, 6, 800, list(range(2, 31)), 8000)]
    for c in cs:
        ls = [x.split() for x in c.split('\n') if x]
        if ls:
            assert len(ls[0]) == 2 and int(ls[0][0]) >= 1 and int(ls[0][1]) >= 0
            assert all(len(f) == 2 and int(f[1]) >= 1 for f in ls[1:])
    return cs
def big():
    return gen(random.Random(13086), 500000, 7, 100000, list(range(7, 41)), 2000000)
''', '12 2\nbackup 6\nrotate 4\nhealth 2\nping 2\nreport 12\nsync 5\ncleanup 20\n', big_limit=3)

# 실측: 바른 풀이 큰 입력 0.14초, 샤드마다 K mod L 칸을 한 칸씩 걷는 풀이 timeout 30(N 10만, 가장 긴 고리 70001). 이동표를 제곱해 가는 O(N log K) 풀이는 0.65초로 통과(허용)
SHUF = Lab('slot_shuffle', r'''
import random
def solve(inp):
    ls = [x for x in inp.split('\n') if x.strip()]
    if not ls: return ''
    K = int(ls[0]); p = [int(v) - 1 for v in ls[1].split()]; names = ls[2].split()
    n = len(p); res, seen = [None] * n, [False] * n
    for i in range(n):
        if seen[i]: continue
        cyc, j = [], i
        while not seen[j]:
            seen[j] = True; cyc.append(j); j = p[j]
        s = K % len(cyc)
        for idx, j in enumerate(cyc):
            res[cyc[(idx + s) % len(cyc)]] = names[j]
    return ' '.join(res)
def perm(r, lens):
    n = sum(lens); slots = list(range(n)); r.shuffle(slots)
    p, at = [0] * n, 0
    for L in lens:
        c = slots[at:at + L]; at += L
        for i in range(L): p[c[i]] = c[(i + 1) % L]
    return p
def fmt(K, p, names):
    return f'{K}\n' + ' '.join(str(v + 1) for v in p) + '\n' + ' '.join(names) + '\n'
def rand_case(r, n, kmax):
    lens = []
    while sum(lens) < n: lens.append(r.randint(1, max(1, n - sum(lens))))
    return fmt(r.randint(0, kmax), perm(r, lens), [f'shard{i:06d}' for i in range(n)])
def cases():
    r = random.Random(13087)
    cs = ['', '0\n1\nonly\n', '7\n1\nonly\n',
          '0\n2 3 1\na b c\n',                                               # K = 0
          '3\n2 3 1\na b c\n',                                               # 한 바퀴 돌아 제자리
          '1\n2 1 3\na b c\n',
          '1000000000000000\n1 2 3 4\nw x y z\n',                            # 그대로 두는 재배치
          '999999999999999\n2 3 4 5 1 7 6\na b c d e f g\n']
    cs += [rand_case(r, 9, 50), rand_case(r, 200, 10 ** 15), rand_case(r, 5000, 10 ** 15)]
    for c in cs:
        ls = [x for x in c.split('\n') if x]
        if ls:
            n = len(ls[1].split())
            assert len(ls) == 3 and 0 <= int(ls[0]) <= 10 ** 15
            assert sorted(int(v) for v in ls[1].split()) == list(range(1, n + 1)) and len(ls[2].split()) == n
    return cs
def big():
    r = random.Random(13088)
    lens = [70001, 19997, 6007, 2003, 997, 499, 251, 127, 61, 31, 13, 7, 3, 2, 1]
    return fmt(987654321098765, perm(r, lens), [f'shard{i:06d}' for i in range(sum(lens))])
''', '5\n2 3 1 5 4 6\nusers-0 users-1 orders-0 orders-1 logs-0 audit-0\n', big_limit=3)

b = SetBuilder(1308, '복잡도 감각 실습 4: 가장 크게 오른 메모리, 앞뒤 두 노드로 나누기, 주기 작업이 몰리는 분, K 밤 뒤의 샤드 배치',
               '편집기에 파이썬 코드를 써서, 모든 쌍·모든 경계·모든 분·모든 밤을 하나씩 해 보지 않고 같은 답을 내는 프로그램을 씁니다. '
               '프로세스마다 메모리가 가장 크게 오른 폭을 한 번 훑어 구하고, 시간순 요청을 앞뒤 두 노드에 나눌 가장 고른 경계를 찾고, '
               '주기 작업이 가장 몰리는 분을 주기의 배수만 찾아가 세고, 같은 샤드 재배치를 10¹⁵ 번 반복한 결과를 구합니다. 숨은 입력과 큰 입력(3초 한도)으로 채점합니다.',
               'linux', '알고리즘', 130, 29, '🧮',
               [{"title": "Python 위키: TimeComplexity", "url": "https://wiki.python.org/moin/TimeComplexity"},
                {"title": "Python 문서: range", "url": "https://docs.python.org/3/library/stdtypes.html#range"}], 1308)
b.use_case = '모니터링 수치·요청 기록·크론 일정·샤드 순환 재배치처럼 "다 해 보면" 수십억 번이 되는 계산을, 값 하나 들고 가기·표 두 개·배수만 돌기·사이클로 줄여 몇 초 안에 끝낼 수 있어요.'
b.advanced = False


def lab(L, title, desc, hint, sol):
    quest(b, chk, L, title, desc, hint, sol)


lab(RISE, '메모리가 가장 크게 오른 폭',
    '`mem_rise.py` 의 입력은 줄마다 `프로세스 메모리` 입니다(메모리는 MB 단위의 0 이상 정수, 줄은 시각순, 빈 줄은 무시).\n\n'
    '메모리 누수를 의심할 만한 프로세스를 찾으려고, 프로세스마다 **앞선 샘플에서 뒤의 샘플로 가장 크게 오른 폭**(뒤값 − 앞값의 최댓값)을 구합니다. '
    '뒤의 값이 앞의 값보다 큰 적이 없거나 샘플이 하나뿐이면 0 입니다.\n\n'
    '프로세스 이름순(문자열 사전순)으로 `프로세스 폭` 을 한 줄씩 출력하세요.\n\n'
    '예시 입력의 답은 `api 70`, `batch 0`, `worker 530` 입니다(api 는 300, 280, 350, 260 이라 280 → 350 이 70 이고, 가장 큰 값 350 과 가장 작은 값 260 의 차 90 은 260 이 뒤에 와서 안 됩니다).',
    '뒤 샘플마다 "그보다 앞의 샘플 중 가장 작은 값" 만 알면 그 샘플에서 끝나는 가장 큰 폭이 나옵니다. 프로세스마다 지금까지의 가장 작은 값과 가장 큰 폭 두 개만 들고 한 번 훑으세요. '
    '앞·뒤 샘플 쌍을 모두 보면 샘플 8만 개짜리 프로세스에서 32억 쌍입니다.',
    sol('mem_rise', r'''
import sys

lowest, rise = {}, {}
for line in sys.stdin.read().split('\n'):
    f = line.split()
    if len(f) != 2:
        continue
    name, mem = f[0], int(f[1])
    if name not in lowest:
        lowest[name], rise[name] = mem, 0
        continue
    rise[name] = max(rise[name], mem - lowest[name])
    lowest[name] = min(lowest[name], mem)
for name in sorted(rise):
    print(name, rise[name])
''', "# 뒤값 − 앞값의 최댓값은 '앞에서 본 최솟값' 하나로 충분하다. 프로세스마다 O(샘플 수)\n"
    "# 순서를 무시한 최대 − 최소는 가장 작은 값이 뒤에 오면 틀린다(최솟값을 고치기 전에 폭부터 계산)"))

lab(SPLIT, '요청 기록을 앞뒤 두 노드에 나눠 싣기',
    '`split_nodes.py` 의 입력은 시각순 요청 기록으로, 줄마다 `시각 사용자` 입니다(시각은 HH:MM:SS, 빈 줄은 무시).\n\n'
    '기록을 앞쪽 k 줄과 나머지로 나눠 두 노드에 싣습니다(1 ≤ k ≤ 줄 수 − 1, 양쪽 모두 한 줄 이상). 노드는 자기 쪽에 나온 **서로 다른 사용자 수**만큼 세션 메모리를 씁니다. '
    '두 노드 중 고유 사용자가 많은 쪽의 수가 **가장 작아지는** k 를 고르고, 그런 k 가 여럿이면 가장 작은 k 를 고르세요.\n\n'
    '`k 앞쪽고유수 뒤쪽고유수` 를 한 줄로 출력하세요. 기록이 두 줄보다 적으면 `none` 을 출력합니다.\n\n'
    '예시 입력의 답은 `5 3 3` 입니다(앞 5줄은 kim·lee·park, 뒤 3줄은 choi·lee·jung 이라 둘 다 3. k=4 면 앞 3명·뒤 4명입니다).',
    '경계를 옮길 때마다 양쪽을 다시 세면 20만 줄에서 경계 20만 개 × 20만 줄입니다. 앞쪽 고유 수는 앞에서부터 한 줄씩 넣으며 늘려 갈 수 있지만, 뒤쪽은 빼서 구할 수 없습니다. '
    '먼저 **뒤에서부터** 한 번 훑어 "i 번째 줄부터 끝까지의 고유 수" 표를 만들어 두고, 앞에서부터 훑으며 표와 비교하세요.',
    sol('split_nodes', r'''
import sys

users = [f[1] for f in (line.split() for line in sys.stdin.read().split('\n')) if len(f) == 2]
n = len(users)
if n < 2:
    print('none')
else:
    tail, seen = [0] * (n + 1), set()
    for i in range(n - 1, -1, -1):
        seen.add(users[i])
        tail[i] = len(seen)
    seen, best = set(), None
    for k in range(1, n):
        seen.add(users[k - 1])
        cost = max(len(seen), tail[k])
        if best is None or cost < best[0]:
            best = (cost, k, len(seen), tail[k])
    print(best[1], best[2], best[3])
''', "# 뒤에서 한 번 훑어 '여기부터 끝까지의 고유 수' 표, 앞에서 한 번 훑어 '앞 k 줄의 고유 수'. O(N) 두 번\n"
    "# 합처럼 빼서 구할 수 없는 값(고유 수·최댓값)은 앞쪽 표와 뒤쪽 표를 따로 만들어 경계마다 맞춰 본다"))

lab(CRON, '주기 작업이 한 분에 몰리는 때',
    '`cron_pileup.py` 의 입력 첫 줄은 `T L` 이고(T ≥ 1 은 살펴볼 분의 수, L ≥ 0 은 한 분에 허용하는 작업 수), 다음 줄부터 `작업 주기` 입니다(주기 ≥ 1 인 정수, 빈 줄은 무시). '
    '주기가 p 인 작업은 1분부터 T분 사이에서 p 의 배수인 분마다 한 번 돕니다(p 가 T 보다 크면 돌지 않음).\n\n'
    '세 줄을 출력하세요.\n\n'
    '- `peak 분 개수`: 작업이 가장 많이 도는 분과 그 개수(같으면 이른 분, 도는 작업이 하나도 없으면 `peak 1 0`)\n'
    '- `over 개수`: 도는 작업이 L 보다 많은 분의 수\n'
    '- `quiet 개수`: 도는 작업이 하나도 없는 분의 수\n\n'
    '입력이 비어 있으면 아무것도 출력하지 않습니다.\n\n'
    '예시 입력의 답은 `peak 12 5`, `over 5`, `quiet 5` 입니다(12분에 backup·rotate·health·ping·report 가 돌고, 4·6·8·10·12분이 2개를 넘으며, 1·3·7·9·11분은 비어 있습니다. cleanup 은 20분마다라 돌지 않습니다).',
    '분마다 모든 작업을 확인하면 T × 작업 수, 작업마다 배수를 돌면 작업 10만 개 중 주기가 짧은 약 5만 개가 각각 T/p 번씩 돕니다. '
    '먼저 **같은 주기의 작업 수**를 모으고, 주기 p 마다 p, 2p, 3p … 에 그 수를 한꺼번에 더하세요. 서로 다른 주기마다 T/p 번이라 다 더해도 T × (1 + 1/2 + 1/3 + …) ≈ T × ln T 입니다.',
    sol('cron_pileup', r'''
import sys

rows = [line.split() for line in sys.stdin.read().split('\n') if line.strip()]
if rows:
    T, L = int(rows[0][0]), int(rows[0][1])
    same = {}
    for f in rows[1:]:
        p = int(f[1])
        if p <= T:
            same[p] = same.get(p, 0) + 1
    count = [0] * (T + 1)
    for p, c in same.items():
        for t in range(p, T + 1, p):
            count[t] += c
    peak = 1
    for t in range(2, T + 1):
        if count[t] > count[peak]:
            peak = t
    print('peak', peak, count[peak])
    print('over', sum(1 for t in range(1, T + 1) if count[t] > L))
    print('quiet', sum(1 for t in range(1, T + 1) if count[t] == 0))
''', "# 같은 주기를 묶은 뒤 주기마다 배수만 돈다. 서로 다른 주기 p 마다 T/p 번이라 합이 T(1 + 1/2 + … + 1/T) ≈ T ln T(조화급수)\n"
    "# 분마다 약수를 찾는 풀이(T√T)나 작업마다 배수를 도는 풀이(작업 수 × T/p)는 T 50만·작업 10만에서 한도를 넘는다"))

lab(SHUF, '같은 샤드 재배치를 K 밤 반복한 뒤의 배치',
    '`slot_shuffle.py` 의 입력은 세 줄입니다. 첫 줄은 반복할 밤의 수 K(0 ≤ K ≤ 10¹⁵), 둘째 줄은 노드 이동표 `p₁ p₂ … p_N`(1 부터 N 까지 한 번씩), 셋째 줄은 처음에 1번부터 N번 노드에 있는 샤드 이름 N 개입니다. '
    '빈 줄은 무시하고, 입력이 비어 있으면 아무것도 출력하지 않습니다.\n\n'
    '노드마다 디스크 쓰기가 한쪽에 몰리지 않게, 데이터베이스 클러스터는 매일 밤 같은 규칙으로 샤드를 옮깁니다(노드마다 샤드 하나). **i 번 노드에 있던 샤드는 다음 날 p_i 번 노드로** 갑니다.\n\n'
    'K 밤이 지난 뒤 1번부터 N번 노드의 샤드 이름을 빈칸으로 이어 한 줄로 출력하세요.\n\n'
    '예시 입력의 답은 `users-1 orders-0 users-0 logs-0 orders-1 audit-0` 입니다(1→2→3→1 노드는 세 밤마다, 4↔5 노드는 두 밤마다 제자리라 5 밤은 앞쪽에서 2 밤, 뒤쪽에서 1 밤과 같고, 6번 노드는 그대로입니다).',
    '하룻밤씩 K 번 옮기면 10¹⁵ 번입니다. 노드를 이동표대로 따라가면 언젠가 처음 노드로 돌아오는 고리(사이클)로 나뉘고, 길이 L 인 고리 안의 샤드는 L 밤마다 제자리입니다. '
    '고리마다 노드 목록을 한 번 만들어 두고, 각 샤드를 목록에서 `K mod L` 칸 뒤의 노드에 바로 놓으세요. 샤드마다 K mod L 칸을 한 칸씩 걸어도 고리 길이가 7만이면 수십억 걸음입니다.',
    sol('slot_shuffle', r'''
import sys

lines = [line for line in sys.stdin.read().split('\n') if line.strip()]
if lines:
    K = int(lines[0])
    move = [int(v) - 1 for v in lines[1].split()]
    shards = lines[2].split()
    n = len(move)
    result, done = [None] * n, [False] * n
    for start in range(n):
        if done[start]:
            continue
        ring, j = [], start
        while not done[j]:
            done[j] = True
            ring.append(j)
            j = move[j]
        shift = K % len(ring)
        for idx, node in enumerate(ring):
            result[ring[(idx + shift) % len(ring)]] = shards[node]
    print(' '.join(result))
''', "# 이동표를 따라가면 노드들이 고리(사이클)로 나뉜다. 길이 L 인 고리에서는 K 밤 = K mod L 밤. 전체 O(N)\n"
    "# 전체 배치가 처음으로 돌아오는 주기는 고리 길이들의 최소공배수라 매우 클 수 있어, 배치 전체를 되풀이 감지하는 방법보다 고리마다 나누는 편이 낫다"))

if __name__ == '__main__':
    preview(b)
