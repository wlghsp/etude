import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from algo_fn import fn
# 세트 1304: 알고리즘 단원 134(투 포인터와 윈도우) 응용 — display 108(같은 값의 1194 뒤, id 순). 객관식 2 + 빈칸 1 + 순서 1 + 코드 편집기 실습 3 (퀴즈 먼저).
# 근거: 2026-12-15 Jiho 작업량 늘리기(알고리즘 세트 추가). 명세 docs/specs/spec_algorithm_category.md, 문제 글 형식 docs/specs/spec_code_editor_quests.md.
# 샌드박스 linux(python3 3.10). 학습자는 solution 함수만 쓰고, 채점은 algo_fn 이 숨은 테스트·큰 입력으로 돌린다.
# 겹침: 1158 퀴즈는 고정 창 합 밀기·양 끝에서 합 T 찾기·안쪽 while 이 O(N)·조건 넘으면 당기기·정렬 전제·deque maxlen·조건 지키는 최장 구간 순서,
#   1159·1172·1178·1186·1194 실습은 고정 창 합 최대·처리율 제한·모든 노드 덮는 최단 구간·차이 D 이하 쌍·이동 평균·두 목록 예산 쌍 수·합 B 이하 묶음 수·
#   합 S 이상 최단·K 명 이하 최장·두 로그 시각 짝짓기·자정 넘는 창·오류율 경보·대역 차집합·흔들림 D 이하 최장·VM 두 개씩 싣기·무차별 로그인·끼어든 줄·두 점검 창.
#   1194 trace_run 은 '가장 많은 값을 뺀 나머지 K 이하 최장(최고 개수를 줄이지 않고 들고 다님)'이라 그 기법은 여기서 쓰지 않는다.
#   1169 longest_unique·sum_k_periods(해시), 1177 의 at_most 는 이진 탐색의 '값 이하 개수'라 여기 '정확히 K = 이하 K − 이하 K−1' 과 다르다.
#   1172 fit_batches 는 합 B 이하 구간 수(조건 하나를 투 포인터로 셈)이고, 1151 dedup 은 해시로 처음 나온 것만 남기기라 정렬된 목록의 읽기·쓰기 두 포인터와 다르다.
#   1300~1307 의 다른 실습(disk_fill·clock_skew·credit_grant·conv_pairs·hot_tiles·arp_table·disk_match·slot_swaps·cache_spot·no_rollback·mem_place·first_reach·
#   deadline_ctx·loop_count·topic_offsets·ecmp_paths·replica_gap·wide_route·scale_timeline·restart_cooldown·covered_silence)과도 대조해 겹치는 기법이 없다.
#   여기서는
#   - 퀴즈: 음수가 섞이면 투 포인터 전제가 깨짐(1172 는 풀이 주석으로만 언급), while 을 if 로 바꿔도 길이는 맞는 이유,
#     정렬된 목록에서 같은 값을 두 개까지만 제자리에 남기기(읽기·쓰기 포인터, write-2 와 비교), 세 개 합(하나 고정 + 양 끝) 순서.
#   - match_alloc: 정렬 뒤 창의 '비용'(맨 오른쪽 값까지 올리는 양 = 값×길이 − 합)이 예산을 넘으면 당기기. 동점은 작은 목표값.
#   - deploy_bundle: 길이가 정해진 창에서 '종류별 개수'가 정확히 맞는지를, 어긋난 종류 수 하나로 고쳐 가며 보기(창마다 다시 세지 않음).
#   - mixed_tenants: 서로 다른 테넌트가 정확히 K 곳인 구간 수 = (K 곳 이하 구간 수) − (K−1 곳 이하 구간 수). 1178 k_users 는 K 명 이하 '최장 길이'라
#     구간 수를 세지 않고, 정확히 K 를 차로 구하는 기법은 1150~1199·1300~1307 어디에도 없다.
#     같은 5묶음 1302 disk_match(두 목록 짝짓기)와 겹치지 않게 짝짓기 문제는 넣지 않았다.
# 큰 입력 실측(etude-linux·python 3.10·--cpus=1, 한도 3초)은 각 Lab 주석.

# 실측(20만 대, 답 30157대): 바른 풀이 0.27초, 목표마다 왼쪽으로 한 칸씩 되짚어 비용을 더하는 풀이는 timeout 30


b = SetBuilder(1304, '투 포인터와 윈도우 응용: 할당을 올려 맞추기, 순서 없는 배포 이벤트 묶음, 테넌트가 정확히 K 곳 섞인 구간',
               '음수가 섞일 때 투 포인터가 깨지는 이유, 안쪽 while 을 if 로 바꾸면 생기는 일, 정렬된 목록에서 같은 값을 두 개까지만 제자리에 남기기, 세 값의 합을 양 끝에서 좁히는 순서를 퀴즈로 짚고, '
               '파이썬 solution 함수를 써서 예산 안에서 같은 할당으로 맞출 수 있는 최대 노드 수, 종류별 개수가 정확히 맞는 연속 배포 이벤트 구간, '
               '서로 다른 테넌트가 정확히 K 곳 섞인 연속 로그 구간의 수를 구합니다.',
               'linux', '알고리즘', 134, 108, '🪟',
               [{"title": "Python 문서: collections.Counter", "url": "https://docs.python.org/3/library/collections.html#collections.Counter"},
                {"title": "Python 문서: Sorting HOW TO", "url": "https://docs.python.org/3/howto/sorting.html"}], 1304)
b.use_case = '예산 안에서 맞출 수 있는 노드 수, 순서는 섞였지만 빠짐없이 찍힌 배포 구간, 테넌트가 정확히 K 곳 섞인 구간 수를 수십만 줄에서도 몇 번의 훑기로 셀 수 있어요.'

b.choice('음수가 섞인 변화량',
         '분마다 디스크 사용량의 **변화량**(MB, 줄면 음수) 목록에서 **합이 S 이상인 가장 짧은 연속 구간**을 찾습니다. 값이 모두 0 이상일 때 쓰던 투 포인터'
         '(오른쪽 끝을 넣고, 합이 S 이상인 동안 길이를 기록하며 왼쪽 끝을 당김)를 그대로 쓰면 어떻게 될까요?',
         '왼쪽 끝에서 음수 하나를 빼면 구간 합은 커질까요, 작아질까요?',
         ['더 짧은 답을 놓칠 수 있다', '음수 때문에 왼쪽 끝이 끝없이 돈다', '그대로 맞는다, 넣고 빼는 순서만 같으면 된다', '음수를 절댓값으로 바꾸면 그대로 맞는다'], 0,
         '투 포인터는 "왼쪽을 당기면 합이 줄어든다"는 단조성에 기대는데, 음수가 있으면 왼쪽을 빼서 합이 **커질** 수 있습니다. 예: `[4, -5, 6]`, S=6 이면 오른쪽을 넣을 때마다 합이 4, -1, 5 라 '
         '한 번도 6 이상이 되지 않아 "없음"이라 하지만, `[6]` 하나가 답입니다. 이때는 누적 합에 단조 덱을 써서 O(N) 에 풉니다. '
         '왼쪽 끝은 오른쪽 끝을 넘지 않아 끝없이 돌지 않고, 절댓값으로 바꾸면 다른 문제가 됩니다.')

b.choice('while 을 if 로 바꿨더니',
         '"오류가 K 번 이하인 가장 긴 구간의 **길이**"를 구하는 코드에서 왼쪽 끝을 당기는 `while` 을 `if` 로 바꿨습니다. 출력하는 `best` 는 어떻게 될까요?\n\n'
         '```python\nleft = bad = best = 0\nfor right in range(n):\n    bad += err[right]\n    if bad > K:\n        bad -= err[left]\n        left += 1\n    best = max(best, right - left + 1)\n```',
         '`if` 로는 한 바퀴에 왼쪽 끝이 많아야 한 칸 움직입니다. 창 길이가 늘어나는 바퀴는 어떤 때일까요?',
         ['`best` 는 그대로 맞는다', '조건을 어긴 창까지 기록해 `best` 가 커진다', '`left` 가 `right` 를 앞질러 길이가 음수가 된다', '오류가 몰린 곳에서 창이 너무 줄어 `best` 가 작아진다'], 0,
         '`if` 로 한 칸만 당기면 오른쪽·왼쪽이 함께 한 칸씩 움직여 창 길이가 **그대로**입니다. 길이가 늘어나는 바퀴는 당기지 않은 때(`bad <= K`)뿐이라, `best` 를 늘리는 창은 늘 조건을 지킵니다. '
         '창은 줄지 않으니 지금까지 찾은 가장 긴 길이를 유지하며 밀려가고, 그래서 길이는 맞습니다. 다만 그 순간의 `[left, right]` 는 조건을 어길 수 있어 **구간 위치**까지 내야 하면 `while` 이 필요합니다. '
         '창이 줄지 않으므로 `best` 가 작아지지 않고, 한 바퀴에 많아야 한 칸이라 `left` 는 `right + 1` 을 넘지 않습니다(길이 0 이 최소).')

b.fill('같은 경보 코드를 두 개까지만',
       '**정렬된** 경보 코드 목록 `xs` 에서 같은 코드를 **두 개까지만** 남기고, 남길 것을 앞쪽으로 당겨 담습니다(새 리스트 없이 제자리에서). '
       '`read` 는 하나씩 읽는 위치, `write` 는 다음에 담을 위치입니다. 함수가 끝나면 `xs[:write]` 가 결과가 되도록 빈칸을 고르세요.',
       '이미 담은 쪽(`xs[:write]`)과 아직 그대로인 쪽 중 어느 칸이 덮어써지지 않았을까요?',
       'def keep_two(xs):\n    write = 0\n    for read in range(len(xs)):\n        if write < 2 or xs[read] != {0}:\n            xs[write] = xs[read]\n            write += 1\n    return write',
       ['xs[write - 2]', 'xs[read - 2]', 'xs[write - 1]', 'xs[read - 1]'], [0],
       '정렬돼 있으니 지금 값이 이미 담은 것 중 두 칸 앞(`xs[write - 2]`)과 같으면 그 값은 벌써 두 개 담긴 것입니다. '
       '`xs[read - 2]` 는 이미 덮어쓴 칸일 수 있습니다. 예: `[1, 1, 1, 2, 2, 2, 3]` 에서 read=3 일 때 2 를 `xs[2]` 에 담아, read=4 에서 `xs[2]` 가 2 라 둘째 2 를 버리고 `[1, 1, 2, 3]` 이 됩니다(바른 답 `[1, 1, 2, 2, 3]`). '
       '`xs[write - 1]`·`xs[read - 1]` 은 바로 앞과만 비교해 같은 값을 하나만 남깁니다(앞의 두 개는 `write < 2` 로 늘 담겨 `[1, 1, 2, 3]`). '
       '`read` 가 한 번 지나가고 `write` 는 그 뒤를 따라가 O(N), 추가 메모리 O(1) 입니다.')

b.order('합이 T 에 가장 가까운 세 작업',
        '작업 N 개(N ≤ 3000)의 처리 시간에서 **세 개를 골라 합이 T 에 가장 가까운** 조합을 O(N²) 에 찾습니다. 순서대로 놓으세요.',
        '양 끝에서 좁히려면 먼저 무엇이 되어 있어야 할까요? 기록은 옮기기 전에 해야 첫 조합도 봅니다.',
        ['합이 T 보다 작으면 `j` 를 오른쪽으로, 크면 `k` 를 왼쪽으로 한 칸 옮긴다(같으면 끝)',
         '처리 시간을 오름차순으로 정렬한다',
         '`j` 와 `k` 가 만나면 `i` 를 한 칸 옮겨 `j`·`k` 를 다시 놓는다',
         '`xs[i] + xs[j] + xs[k]` 와 T 의 차이가 지금까지보다 작으면 기록한다',
         '첫째 `i` 를 고정하고 `j = i + 1`, `k = N - 1` 로 놓는다'],
        [1, 4, 3, 0, 2],
        '정렬해야 "합이 작으면 `j` 를 키우고, 크면 `k` 를 줄인다"는 판단이 맞습니다. `i` 하나마다 `j`·`k` 가 마주 보며 한 번 훑어 O(N) 이라 전체 O(N²)(N=3000 이면 약 450만 번)입니다. '
        '기록을 옮기기보다 먼저 해야 `i` 마다 첫 조합(`j = i + 1`, `k = N - 1`)도 봅니다. 셋을 모두 고르는 방법은 약 N³/6, 45억 번입니다.')


fn(b, 'match_alloc', '메모리 할당을 올려 같은 크기로 맞추기', 'budget, mem',
    r'''
노드마다 할당한 메모리(GiB)가 `mem` 에 들어 있습니다. 할당을 **올리기만** 해서 노드 몇 대를 모두 **같은 할당**으로 맞추려고 합니다. 올린 양의 합은 `budget` 이하여야 합니다.

같은 할당으로 맞출 수 있는 **가장 많은 대수**를 반환하세요.
''', r'''
0 ≤ `budget` ≤ 10¹²
0 ≤ `mem` 의 길이 ≤ 200,000
1 ≤ `mem` 의 값 ≤ 100,000
''',
    [(6, [4, 8, 8, 2, 5]),
     (0, [3, 1, 3])],
    ['- 2, 4, 5 를 모두 5 로: 3 + 1 = 4 → 됨\n- 4, 5, 8, 8 을 모두 8 로: 4 + 3 = 7 → 예산을 넘음\n\n4대는 안 되고 **3** 대가 가장 많습니다.',
     '올릴 수 없으니 이미 같은 3 이 둘, 답은 **2** 입니다.'],
    '목표값은 고른 노드 중 가장 큰 할당이면 충분합니다. 할당을 정렬하고 오른쪽 끝 값을 목표로 두면, 구간을 맞추는 양은 `오른쪽 끝 값 × 길이 − 구간의 합` 입니다. 예산을 넘으면 왼쪽 끝만 당기면 됩니다. 목표마다 왼쪽으로 되짚어 더하면 20만 대에서 시간이 모자랍니다.',
    r'''
def solution(budget, mem):
    mem = sorted(mem)
    best = left = total = 0             # total: mem[left..right] 의 합
    for right, x in enumerate(mem):
        total += x
        while x * (right - left + 1) - total > budget:      # 모두 x 로 올리는 데 드는 양
            total -= mem[left]
            left += 1
        best = max(best, right - left + 1)
    return best
''', r'''
오른쪽 끝(목표)이 커지면 같은 왼쪽 끝의 비용도 커지기만 해서 왼쪽 끝은 되돌아가지 않는다. 정렬 O(N log N) + 훑기 O(N)
같은 대수는 처음 나온 오른쪽 끝(가장 작은 목표)만 남도록 '더 클 때만' 고친다
''',
    gen=r'''
def ok(c):
    ls = [l for l in c.split('\n') if l.strip()]
    if ls:
        assert 0 <= int(ls[0]) <= 10 ** 12
        for l in ls[1:]:
            n, v = l.split(); assert 1 <= int(v) <= 100000
    return c
def gen(r, n, hi, B):
    return f'{B}\n' + ''.join(f'node{i} {r.randint(1, hi)}\n' for i in range(n))
def cases():
    r = random.Random(13041)
    cs = ['', '5\n', '0\nweb1 7\n', '0\na 3\nb 3\nc 2\n', '10\na 1\nb 100\n', '3\na 5\nb 2\nc 4\nd 9\n',
          '4\na 1\nb 3\nc 3\nd 5\ne 5\n', '1000000000000\na 1\nb 100000\nc 50\n', '2\na 6\nb 6\nc 4\nd 1\ne 1\nf 1\n']
    cs += [gen(r, 12, 20, 7), gen(r, 60, 50, 40), gen(r, 3000, 100000, 2000000)]
    return [ok(c) for c in cs]
def big():
    return gen(random.Random(13042), 200000, 100000, 225000000)
''',
    read='(int(t[0]), I(t[2::2])) if t else None', show='str(r)',
    brute=r'''
def solve(inp):
    ls = [l for l in inp.split('\n') if l.strip()]
    if not ls:
        return '0 0'
    B = int(ls[0])
    xs = sorted(int(l.split()[1]) for l in ls[1:])
    best, l, s = (0, 0), 0, 0
    for r, x in enumerate(xs):
        s += x
        while x * (r - l + 1) - s > B:
            s -= xs[l]; l += 1
        if r - l + 1 > best[0]:
            best = (r - l + 1, x)
    return f'{best[0]} {best[1]}'
_s = solve
def solve(x): return _s(x).split()[0]
''')

fn(b, 'deploy_bundle', '배포 이벤트 묶음이 연속으로 찍힌 곳', 'bundle, events',
    r'''
배포 한 번에 찍히는 이벤트 이름이 `bundle` 에 들어 있습니다(같은 이름이 여러 번 있을 수 있음). `events` 는 이벤트 로그입니다.

로그에서 **연속된 `bundle` 길이만큼의 구간**이 `bundle` 과 종류별 개수까지 똑같으면(순서는 상관없음) 배포로 봅니다. 그런 구간의 **시작 인덱스**(0부터)를 작은 순서로 모두 반환하세요. 구간끼리 겹쳐도 각각 셉니다.
''', r'''
1 ≤ `bundle` 의 길이 ≤ 3,000
0 ≤ `events` 의 길이 ≤ 200,000
''',
    [(['pull', 'restart', 'restart'], ['pull', 'restart', 'restart', 'pull', 'restart', 'check', 'restart', 'restart', 'pull']),
     (['a'], ['b', 'a', 'a'])],
    ['세 개씩 봅니다. pull 1개와 restart 2개면 맞습니다.\n\n- 0~2, 1~3, 2~4: 순서만 다르고 개수가 같음 → 0, 1, 2\n- 3~5, 4~6, 5~7: check 가 끼어 있음\n- 6~8: 맞음 → 6',
     '길이가 1 이라 a 가 있는 자리 1, 2 입니다.'],
    '창 길이는 M 으로 정해져 있으니 한 칸 밀 때 들어오는 이벤트 하나와 나가는 이벤트 하나만 바뀝니다. "필요한 개수 − 창 안 개수"를 종류마다 들고, 그 값이 0 이 아닌 종류가 몇 개인지를 함께 고쳐 가면 그 수가 0 인 때가 찾은 때입니다. 창마다 개수를 새로 세면 M 이 수천일 때 시간이 모자랍니다.',
    r'''
from collections import Counter

def solution(bundle, events):
    diff = Counter(bundle)              # 필요한 개수 - 창 안의 개수
    wrong = len(diff)                   # 개수가 맞지 않는 종류의 수

    def change(name, d):
        nonlocal wrong
        wrong -= diff[name] != 0
        diff[name] += d
        wrong += diff[name] != 0

    m = len(bundle)
    answer = []
    for i, name in enumerate(events):
        change(name, -1)                # 창에 들어온다
        if i >= m:
            change(events[i - m], +1)   # 창에서 나간다
        if i >= m - 1 and wrong == 0:
            answer.append(i - m + 1)
    return answer
''', r'''
한 칸 밀 때 종류 둘만 바뀌어 O(1). 전체 O(N + M)
창마다 Counter 를 새로 만들면 O(N·M) 이다. 어긋난 종류 수를 들고 다니면 비교도 따로 할 필요가 없다
''',
    gen=r'''
import random, collections
def ok(c):
    ls = [l for l in c.split('\n') if l.strip()]
    if ls:
        assert ls[0].split()
        ts = [int(l.split()[0]) for l in ls[1:]]
        assert all(len(l.split()) == 2 for l in ls[1:]) and ts == sorted(ts)
    return c
def gen(r, n, pat, pool, plants, near):
    ev = [r.choice(pool) for _ in range(n)]
    m = len(pat)
    starts = sorted(r.sample(range(0, n - m, m + 1), plants + near))
    r.shuffle(starts)
    for k, s in enumerate(starts):
        p = pat[:]; r.shuffle(p)
        if k >= plants:
            j = r.randrange(m); p[j] = r.choice([x for x in pool if x != p[j]])
        ev[s:s + m] = p
    t = 1700000000
    out = []
    for e in ev:
        t += r.choice([0, 1, 1, 2, 5])
        out.append(f'{t} {e}\n')
    return ' '.join(pat) + '\n' + ''.join(out)
def cases():
    r = random.Random(13043)
    cs = ['', 'pull\n', 'pull\n10 pull\n', 'pull restart\n10 pull\n', 'a b\n1 a\n2 b\n3 a\n4 b\n',
          'restart restart\n1 restart\n2 restart\n3 restart\n', 'a b c\n1 c\n2 b\n3 b\n4 a\n5 c\n',
          'a a b\n1 a\n2 b\n3 b\n4 a\n5 a\n6 b\n', 'x y\n5 y\n5 x\n5 y\n7 z\n']
    pool = ['pull', 'migrate', 'restart', 'check', 'notify', 'warm']
    cs.append(gen(r, 60, ['pull', 'migrate', 'restart', 'restart'], pool, 3, 2))
    pool2 = [f'ev{i}' for i in range(30)]
    cs.append(gen(r, 4000, [r.choice(pool2[:12]) for _ in range(25)], pool2, 6, 6))
    return [ok(c) for c in cs]
def big():
    r = random.Random(13044)
    pool = [f'e{i:04d}' for i in range(3000)]
    pat = [r.choice(pool[:1500]) for _ in range(3000)]
    return gen(r, 120000, pat, pool, 15, 15)
''',
    read='(lambda P: (P[0], [p[1] for p in P[1:]]) if P else None)([x.split() for x in L if x.strip()])', show='"\\n".join(map(str, r))',
    brute=r'''
import random, collections
def solve(inp):
    ls = [l for l in inp.split('\n') if l.strip()]
    if not ls:
        return 'NONE'
    pat = ls[0].split()
    rows = [l.split() for l in ls[1:]]
    m = len(pat)
    diff = collections.Counter(pat)
    bad = len(diff)
    def add(e, d):
        nonlocal bad
        old = diff[e]; diff[e] = old - d
        bad += (diff[e] != 0) - (old != 0)
    out = []
    for i, (t, e) in enumerate(rows):
        add(e, 1)
        if i >= m:
            add(rows[i - m][1], -1)
        if i >= m - 1 and bad == 0:
            out.append(rows[i - m + 1][0])
    return '\n'.join(out) if out else 'NONE'
_s = solve
def solve(x):
    P = [y for y in x.split('\n') if y.strip()]
    y = _s('\n'.join(P[:1] + [f'{i} {p.split()[1]}' for i, p in enumerate(P[1:])]) + '\n').strip()
    return '' if y == 'NONE' else y
''')

fn(b, 'mixed_tenants', '테넌트가 정확히 K 곳 섞인 구간 수', 'k, tenants',
    r'''
공유 서버의 요청 로그에서 테넌트가 얼마나 섞였는지 봅니다. `tenants` 는 요청을 보낸 테넌트를 차례로 적은 목록입니다.

연속한 구간 중 **서로 다른 테넌트가 정확히 `k` 곳**인 구간의 수를 반환하세요. 시작이나 끝 위치가 다르면 다른 구간입니다.
''', r'''
1 ≤ `k`
0 ≤ `tenants` 의 길이 ≤ 200,000
''',
    [(2, ['acme', 'bolt', 'acme', 'cora', 'cora']),
     (1, ['a', 'a', 'a'])],
    ['인덱스로 봅니다.\n\n- acme 와 bolt: 0~1, 1~2, 0~2\n- acme 와 cora: 2~3, 2~4\n\n모두 **5** 개입니다.',
     '길이 1 이 셋, 길이 2 가 둘, 길이 3 이 하나라 **6** 개입니다.'],
    '"정확히 K 곳" 은 왼쪽 끝을 당길지가 한 방향으로 정해지지 않아 바로 세기 어렵습니다. "K 곳 이하" 는 투 포인터로 셀 수 있으니(오른쪽 끝마다 그 끝에서 끝나는 구간 `오른쪽 − 왼쪽 + 1` 개를 더함), "K 곳 이하인 구간 수 − K−1 곳 이하인 구간 수" 로 구하세요. 왼쪽 끝마다 오른쪽으로 넓히며 세면 2만 종·20만 줄에서 시간이 모자랍니다.',
    r'''
def at_most(limit, tenants):            # 서로 다른 테넌트가 limit 곳 이하인 구간의 수
    count = {}
    left = total = 0
    for right, x in enumerate(tenants):
        count[x] = count.get(x, 0) + 1
        while len(count) > limit:
            y = tenants[left]
            count[y] -= 1
            if count[y] == 0:
                del count[y]
            left += 1
        total += right - left + 1       # right 에서 끝나는 구간들
    return total

def solution(k, tenants):
    return at_most(k, tenants) - at_most(k - 1, tenants)
''', r'''
'K 곳 이하' 는 왼쪽 끝을 당기면 종류가 줄기만 해서 투 포인터가 맞다. 오른쪽 끝 하나에 그 끝에서 끝나는 구간이 right-left+1 개
개수가 0 이 된 테넌트는 지워야 len(count) 가 서로 다른 테넌트 수가 된다. 두 번 훑어 O(N)
''',
    gen=r'''
def ok(c):
    ls = [l for l in c.split('\n') if l.strip()]
    if ls:
        assert int(ls[0]) >= 1
        ts = [int(l.split()[0]) for l in ls[1:]]
        assert all(len(l.split()) == 2 for l in ls[1:]) and ts == sorted(ts)
    return c
def gen(r, n, K, names):
    t, out = 1700000000, [f'{K}']
    for _ in range(n):
        t += r.choice([0, 0, 1, 2])
        out.append(f'{t} {r.choice(names)}')
    return '\n'.join(out) + '\n'
def cases():
    r = random.Random(13045)
    cs = ['', '2\n', '1\n5 acme\n', '2\n5 acme\n6 acme\n', '1\n1 acme\n2 acme\n3 acme\n', '3\n1 acme\n2 bolt\n3 acme\n',
          '2\n1 a\n2 b\n3 c\n4 d\n', '2\n1 x\n1 y\n1 x\n1 y\n2 x\n', '3\n1 a\n2 b\n3 a\n4 c\n5 c\n6 b\n7 d\n8 a\n']
    cs += [gen(r, 30, 2, ['a', 'b', 'c']), gen(r, 40, 1, ['a', 'b']), gen(r, 3000, 40, [f't{i}' for i in range(60)]),
           gen(r, 3000, 7, [f't{i}' for i in range(9)])]
    return [ok(c) for c in cs]
def big():
    return gen(random.Random(13046), 200000, 8000, [f'tn-{i:05d}' for i in range(20000)])
''',
    read='(int(t[0]), t[2::2]) if t else None', show='str(r)',
    brute=r'''
def solve(inp):
    ls = [l for l in inp.split('\n') if l.strip()]
    if not ls:
        return '0'
    K = int(ls[0])
    xs = [l.split()[1] for l in ls[1:]]
    def at_most(k):
        cnt, kinds, l, tot = {}, 0, 0, 0
        for r, x in enumerate(xs):
            if cnt.get(x, 0) == 0:
                kinds += 1
            cnt[x] = cnt.get(x, 0) + 1
            while kinds > k:
                cnt[xs[l]] -= 1
                if cnt[xs[l]] == 0:
                    kinds -= 1
                l += 1
            tot += r - l + 1
        return tot
    return str(at_most(K) - at_most(K - 1))
''')

if __name__ == '__main__':
    preview(b)
