import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from algo_lab import Lab, quest
# 세트 1304: 알고리즘 단원 134(투 포인터와 윈도우) 응용 — display 108(같은 값의 1194 뒤, id 순). 객관식 2 + 빈칸 1 + 순서 1 + 코드 편집기 실습 3 (퀴즈 먼저).
# 근거: 2026-12-15 Jiho 작업량 늘리기(알고리즘 세트 추가). 명세 docs/specs/spec_algorithm_category.md, 문제 글 형식 docs/specs/spec_code_editor_quests.md.
# 샌드박스 linux(python3 3.10). 학습자는 편집기에서 코드를 처음부터 쓰고(뼈대만), 채점은 algo_lab.Lab 이 숨은 입력·큰 입력으로 돌린다.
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
ALLOC = Lab('match_alloc', r'''
import random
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
''', '6\nweb1 4\nweb2 8\ndb1 8\ncache1 2\nbatch1 5\n', big_limit=3)

# 실측(12만 줄, M=3000, 찾는 구간 15개): 바른 풀이 0.27초, 창마다 Counter 를 새로 세는 풀이 24초, 창마다 정렬해 비교하는 풀이 timeout 30.
#   개수를 고쳐 가며 Counter 끼리 == 로 비교하는 풀이는 0.28초로 통과한다(첫 어긋난 키에서 바로 끝나서). 개수를 고쳐 가는 것이 핵심이라 인정
BUNDLE = Lab('deploy_bundle', r'''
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
''', 'pull restart restart\n100 pull\n101 restart\n103 restart\n104 pull\n107 restart\n108 check\n110 restart\n111 restart\n112 pull\n', big_limit=3)

# 실측(20만 줄, 테넌트 2만 종, K=8000, 답 315561): 바른 풀이 0.27초, 왼쪽 끝마다 오른쪽으로 넓히며 종류를 세는 풀이 timeout 30,
#   오른쪽 끝마다 왼쪽으로 되짚는 풀이 timeout 30, K 이하 창은 투 포인터로 잡고 그 안에서 정확히 K 인 시작점을 매번 다시 세는 풀이 timeout 30.
#   '정확히 K' 를 창 하나로 바로 세려는 풀이(len==K 일 때 right-left+1 더하기)는 숨은 입력 13개 중 6개에서 틀린다
MIXED = Lab('mixed_tenants', r'''
import random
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
''', '2\n100 acme\n101 bolt\n101 acme\n103 cora\n104 cora\n', big_limit=3)

b = SetBuilder(1304, '투 포인터와 윈도우 응용: 할당을 올려 맞추기, 순서 없는 배포 이벤트 묶음, 테넌트가 정확히 K 곳 섞인 구간',
               '음수가 섞일 때 투 포인터가 깨지는 이유, 안쪽 while 을 if 로 바꾸면 생기는 일, 정렬된 목록에서 같은 값을 두 개까지만 제자리에 남기기, 세 값의 합을 양 끝에서 좁히는 순서를 퀴즈로 짚고, '
               '편집기에 파이썬 코드를 써서 예산 안에서 같은 할당으로 맞출 수 있는 최대 노드 수, 종류별 개수가 정확히 맞는 연속 배포 이벤트 구간, '
               '서로 다른 테넌트가 정확히 K 곳 섞인 연속 로그 구간의 수를 구합니다. 숨은 입력과 큰 입력(3초 한도)으로 채점합니다.',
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


def lab(L, title, desc, hint, sol):
    quest(b, chk, L, title, desc, hint, sol)


lab(ALLOC, '메모리 할당을 올려 같은 크기로 맞추기',
    '`match_alloc.py` 의 입력 첫 줄은 추가로 줄 수 있는 메모리 예산 B(GiB, 0 이상 10^12 이하)이고, 다음 줄부터 `노드이름 할당GiB`(할당은 1 이상 100000 이하 정수)입니다. '
    '할당은 **올리기만** 할 수 있습니다. 노드 몇 대를 골라 모두 **같은 할당**(목표값)으로 맞추되, 올린 양의 합이 B 이하여야 합니다.\n\n'
    '- 같은 할당으로 맞출 수 있는 **가장 많은 대수**와 그때의 **목표값**을 `대수 목표값` 으로 출력하세요. 이미 목표값인 노드는 올리지 않아도 됩니다.\n'
    '- 대수가 같은 목표값이 여럿이면 **가장 작은 목표값**을 고릅니다. 노드가 없으면 `0 0` 입니다.\n\n'
    '예시 입력의 답은 `3 5` 입니다(2·4·5 를 5 로 맞추면 3+1=4, 5·8·8 을 8 로 맞추면 3 이라 둘 다 3대이고, 4대는 4·5·8·8 도 7 이 들어 안 됩니다. 목표값이 작은 5).',
    '목표값은 고른 노드 중 가장 큰 할당이면 충분합니다. 할당을 정렬하고 오른쪽 끝 값을 목표로 두면, 창 `[l, r]` 을 맞추는 비용은 `xs[r] × 길이 − 창의 합` 입니다. '
    '오른쪽 끝을 한 칸 늘릴 때 이 비용은 줄지 않으니, 예산을 넘으면 왼쪽 끝만 당기면 됩니다(합은 더하고 빼며 들고 다니기). 목표마다 왼쪽으로 되짚어 더하면 20만 대에서 시간이 모자랍니다.',
    "cat > /root/algo/match_alloc.py <<'EOF'\nimport sys\n\nlines = [l for l in sys.stdin.read().split('\\n') if l.strip()]\nif not lines:\n    print('0 0')\n    sys.exit()\n"
    "budget = int(lines[0])\nxs = sorted(int(l.split()[1]) for l in lines[1:])\n"
    "best_n, best_t = 0, 0\nleft = total = 0\nfor right, x in enumerate(xs):\n    total += x\n"
    "    while x * (right - left + 1) - total > budget:\n        total -= xs[left]\n        left += 1\n"
    "    if right - left + 1 > best_n:\n        best_n, best_t = right - left + 1, x\nprint(best_n, best_t)\nEOF\n"
    "python3 /root/algo/match_alloc.py < /root/algo/match_alloc_example.txt\n\n"
    "# 오른쪽 끝(목표)이 커지면 같은 왼쪽 끝의 비용도 커지기만 해서 왼쪽 끝은 되돌아가지 않는다. 정렬 O(N log N) + 훑기 O(N)\n"
    "# 같은 대수는 처음 나온 오른쪽 끝(가장 작은 목표)만 남도록 '더 클 때만' 고친다")

lab(BUNDLE, '배포 이벤트 묶음이 연속으로 찍힌 곳',
    '`deploy_bundle.py` 의 입력 첫 줄은 배포 한 번에 찍혀야 하는 이벤트 이름들(이하 **묶음**, 공백으로 구분, 같은 이름이 여러 번 나올 수 있음)입니다. 다음 줄부터 이벤트 로그 `시각 이벤트`(시각은 정수 초, 줄 순서대로 같거나 커짐)입니다.\n\n'
    '- 묶음의 이벤트 수를 M 이라 할 때, 로그에서 **연속된 M 줄**의 이벤트가 묶음과 **종류별 개수까지 똑같으면**(순서는 상관없음) 그 구간을 찾은 것입니다.\n'
    '- 찾은 구간마다 **구간 맨 앞 로그의 시각**을 시작 순서대로 한 줄씩 출력하세요. 구간끼리 겹쳐도 각각 셉니다. 하나도 없으면 `NONE` 입니다.\n\n'
    '예시 입력의 답은 `100 101 103 110` 을 한 줄씩 쓴 것입니다(M=3 이라 100·101·103 에서 시작하는 구간은 순서만 다르고 pull 1개·restart 2개로 맞습니다. 108 의 check 가 든 구간은 맞지 않고, 110 에서 다시 맞습니다).',
    '창 길이는 M 으로 정해져 있으니 한 칸 밀 때 들어오는 이벤트 하나와 나가는 이벤트 하나만 바뀝니다. "필요한 개수 − 창 안 개수"를 종류마다 들고, 그 값이 0 이 아닌 종류가 몇 개인지를 함께 고쳐 가면 '
    '그 수가 0 인 때가 찾은 때입니다. 창마다 개수를 새로 세면 M 이 수천일 때 시간이 모자랍니다.',
    "cat > /root/algo/deploy_bundle.py <<'EOF'\nimport sys\nfrom collections import Counter\n\nlines = [l for l in sys.stdin.read().split('\\n') if l.strip()]\nif not lines:\n    print('NONE')\n    sys.exit()\n"
    "need = lines[0].split()\nrows = [l.split() for l in lines[1:]]\nm = len(need)\ndiff = Counter(need)   # 필요한 개수 - 창 안 개수\nbad = len(diff)       # diff 가 0 이 아닌 종류 수\n\n"
    "def change(e, d):\n    global bad\n    if diff[e] != 0:\n        bad -= 1\n    diff[e] -= d\n    if diff[e] != 0:\n        bad += 1\n\n"
    "found = []\nfor i, (t, e) in enumerate(rows):\n    change(e, 1)\n    if i >= m:\n        change(rows[i - m][1], -1)\n    if i >= m - 1 and bad == 0:\n        found.append(rows[i - m + 1][0])\n"
    "print('\\n'.join(found) if found else 'NONE')\nEOF\n"
    "python3 /root/algo/deploy_bundle.py < /root/algo/deploy_bundle_example.txt\n\n"
    "# 한 칸 밀 때 종류 둘만 바뀌어 O(1). 전체 O(N + M)\n"
    "# 창마다 Counter 를 새로 만들면 O(N·M) 이다. 어긋난 종류 수를 들고 다니면 비교도 따로 할 필요가 없다")

lab(MIXED, '테넌트가 정확히 K 곳 섞인 구간 수',
    '`mixed_tenants.py` 의 입력 첫 줄은 K(1 이상 정수)이고, 다음 줄부터 공유 캐시 노드의 요청 로그 `시각 테넌트`(시각은 정수 초, 줄 순서대로 같거나 커짐)입니다. '
    '격리 점검에서 여러 테넌트의 요청이 섞여 들어온 정도를 보려고, **서로 다른 테넌트가 정확히 K 곳**인 연속 구간을 셉니다.\n\n'
    '- 연속된 로그 줄 하나 이상을 구간이라 합니다. 시작 줄이나 끝 줄이 다르면 다른 구간입니다.\n'
    '- 구간 안의 서로 다른 테넌트가 **정확히 K 곳**인 구간의 **수**를 출력하세요. 로그 줄이 없거나 그런 구간이 없으면 `0` 입니다.\n\n'
    '예시 입력의 답은 `5` 입니다(테넌트가 차례로 acme, bolt, acme, cora, cora 라 두 곳이 섞인 구간은 acme·bolt, bolt·acme, acme·bolt·acme, acme·cora, acme·cora·cora 다섯 개입니다).',
    '"정확히 K 곳" 은 왼쪽 끝을 당길지가 한 방향으로 정해지지 않아 바로 세기 어렵습니다. "K 곳 이하" 는 투 포인터로 셀 수 있으니(오른쪽 끝마다 그 끝에서 끝나는 구간 `오른쪽 − 왼쪽 + 1` 개를 더함), '
    '"K 곳 이하인 구간 수 − K−1 곳 이하인 구간 수" 로 구하세요. 왼쪽 끝마다 오른쪽으로 넓히며 세면 2만 종·20만 줄에서 시간이 모자랍니다.',
    "cat > /root/algo/mixed_tenants.py <<'EOF'\nimport sys\n\nlines = [l for l in sys.stdin.read().split('\\n') if l.strip()]\nif not lines:\n    print(0)\n    sys.exit()\n"
    "k = int(lines[0])\nxs = [l.split()[1] for l in lines[1:]]\n\n"
    "def at_most(limit):\n    count = {}\n    left = total = 0\n    for right, x in enumerate(xs):\n        count[x] = count.get(x, 0) + 1\n"
    "        while len(count) > limit:\n            count[xs[left]] -= 1\n            if count[xs[left]] == 0:\n                del count[xs[left]]\n            left += 1\n"
    "        total += right - left + 1\n    return total\n\nprint(at_most(k) - at_most(k - 1))\nEOF\n"
    "python3 /root/algo/mixed_tenants.py < /root/algo/mixed_tenants_example.txt\n\n"
    "# 'K 곳 이하' 는 왼쪽 끝을 당기면 종류가 줄기만 해서 투 포인터가 맞다. 오른쪽 끝 하나에 그 끝에서 끝나는 구간이 right-left+1 개\n"
    "# 개수가 0 이 된 테넌트는 지워야 len(count) 가 서로 다른 테넌트 수가 된다. 두 번 훑어 O(N)")

if __name__ == '__main__':
    preview(b)
