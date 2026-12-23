import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from algo_fn import fn
# 세트 1159: 알고리즘 단원 134(투 포인터와 윈도우) 코드 실습 — 1158(퀴즈) 뒤. 코드 실습 4 + 객관식 1 + 빈칸 1.
# 근거: 2026-12-09 Jiho "진행"(남은 6단원). 명세 docs/specs/spec_algorithm_category.md.
# 샌드박스 linux(python3 3.10). 학습자는 solution 함수만 쓰고, 채점은 algo_fn 이 숨은 테스트·큰 입력으로 돌린다.
# 네 문제 모두 구간마다 처음부터 다시 세는 풀이(O(N·K) 또는 O(N²))가 큰 입력에서 떨어지게 했다.
# 큰 입력 실측(2026-12-09, etude-linux·1 CPU, 한도 3초)은 각 Lab 주석.
# 겹침: 1158 은 로그 한 개를 한 번 훑는 터미널 실습, 이 세트는 숨은 입력(경계 포함)으로 채점하는 프로그램이다. 728 의 IP 별 실패 윈도는 awk 한 번 쓰기.

# 실측: 바른 풀이 큰 입력 조건 전체 약 0.7초, 구간마다 K 개를 더하는 풀이는 timeout 30


b = SetBuilder(1159, '윈도우로 풀기: 가장 바쁜 K 분, 사용자별 처리율 제한, 모든 노드가 보고한 최단 구간, 가까운 값 쌍',
               '파이썬 solution 함수를 써서 구간을 밀며 한 번에 훑는 문제를 풉니다. 연속 K 분 합의 최대, 사용자별 "W 초에 L 번" 제한 판정, 모든 노드가 한 번씩 보고한 가장 짧은 구간, '
               '차이가 D 이하인 값 쌍의 수를 구합니다.',
               'linux', '알고리즘', 134, 100, '🧮',
               [{"title": "Python 문서: collections.deque", "url": "https://docs.python.org/3/library/collections.html#collections.deque"}], 1159)
b.use_case = '연속 구간을 묻는 계산을 구간마다 다시 세지 않고 밀고 가서, 데이터가 수십만 줄이어도 한 번 훑는 시간에 끝낼 수 있어요.'


fn(b, 'busiest_window', '요청이 가장 많은 연속 K 분', 'k, requests',
    r'''
분마다 들어온 요청 수가 `requests` 에 차례로 들어 있습니다. **연속한 `k` 분**의 요청 합이 가장 큰 구간을 찾아 `[시작 분, 합]` 을 반환하세요. 분은 1부터 셉니다. 합이 같은 구간이 여럿이면 가장 이른 것입니다.
''', r'''
1 ≤ `k` ≤ `requests` 의 길이 ≤ 200,000
0 ≤ 요청 수
''',
    [(3, [120, 80, 300, 250, 90, 310, 40, 60]),
     (2, [5, 1, 5, 1])],
    ['연속한 3분씩 더해 봅니다.\n\n- 1~3분: 120 + 80 + 300 = 500\n- 2~4분: 80 + 300 + 250 = 630\n- 3~5분: 300 + 250 + 90 = 640\n- 4~6분: 250 + 90 + 310 = **650** ← 가장 큼\n- 5~7분: 440, 6~8분: 410\n\n4분에 시작하므로 `[4, 650]` 입니다.',
     '세 구간의 합이 모두 6 입니다. 가장 이른 1분을 골라 `[1, 6]` 입니다.'],
    '첫 k 개의 합으로 시작해, 한 칸 밀 때마다 새로 들어온 값을 더하고 빠져나간 값(k 칸 앞)을 빼세요. 구간마다 k 개를 다시 더하면 k 가 5만일 때 시간이 모자랍니다. 더 클 때만 바꾸면(`>`) 이른 시작이 남습니다.',
    r'''
def solution(k, requests):
    total = sum(requests[:k])
    best, start = total, 1
    for i in range(k, len(requests)):
        total += requests[i] - requests[i - k]      # 새 값을 더하고 빠져나간 값을 뺀다
        if total > best:
            best, start = total, i - k + 2
    return [start, best]
''', r'''
합을 고치는 데 한 칸에 O(1), 전체 O(N). sum(xs[i:i+k]) 를 구간마다 부르면 O(N·K)
누적합 pre[i] 를 만들어 pre[i+k] - pre[i] 로 구해도 같다(여러 k 를 물을 때 유리)
''',
    gen=r'''
def gen(r, n, k, hi):
    return f'{n} {k}\n' + ''.join(f'{r.randint(0, hi)}\n' for _ in range(n))
def cases():
    r = random.Random(11591)
    cs = ['1 1\n7\n', '3 3\n1\n2\n3\n', '4 1\n5\n9\n9\n2\n', '5 2\n0\n0\n0\n0\n0\n', '6 2\n4\n1\n1\n4\n3\n2\n']
    cs += [gen(r, 30, 5, 20), gen(r, 1000, 60, 1000), gen(r, 500, 499, 3)]
    return cs
def big():
    return gen(random.Random(11592), 200000, 50000, 10000)
''',
    read='(int(t[1]), I(t[2:]))', show='" ".join(map(str, r))',
    brute=r'''
def solve(inp):
    ls = inp.split('\n')
    n, k = map(int, ls[0].split())
    xs = [int(x) for x in ls[1:1 + n]]
    s = sum(xs[:k]); best, start = s, 0
    for i in range(k, n):
        s += xs[i] - xs[i - k]
        if s > best:
            best, start = s, i - k + 1
    return f'{start + 1} {best}'
''')

fn(b, 'rate_limit', '사용자마다 정해진 시간에 몇 번까지만', 'limit, window, requests',
    r'''
한 사용자가 `window` 초 동안 `limit` 번까지만 요청할 수 있게 막으려고 합니다. `requests` 에는 `[시각(초), 사용자]` 가 시각순으로 들어 있습니다.

시각 t 에 온 요청은, 그 사용자의 **통과한** 요청 가운데 시각이 `t - window` 보다 큰 것이 `limit` 개 미만이면 통과(`"OK"`), 아니면 막습니다(`"DROP"`). 막힌 요청은 세지 않습니다.

요청마다 결과를 차례로 반환하세요.
''', r'''
1 ≤ `limit`, `window`
0 ≤ `requests` 의 길이 ≤ 200,000
''',
    [(2, 10, [[0, 'alice'], [3, 'alice'], [5, 'bob'], [7, 'alice'], [10, 'alice'], [12, 'alice'], [13, 'alice']]),
     (1, 5, [[1, 'kim'], [5, 'kim'], [6, 'kim']])],
    ['10초에 2번까지입니다.\n\n- 0초, 3초 alice → `OK`, `OK` (통과 기록 0, 3)\n- 5초 bob → 첫 요청이라 `OK`\n- 7초 alice → 지난 10초에 0, 3 두 번 → `DROP`\n- 10초 alice → 0초 기록은 정확히 10초 전이라 빠짐. 3 하나뿐 → `OK`\n- 12초 alice → 3, 10 두 번 → `DROP`\n- 13초 alice → 3초 기록이 빠짐 → `OK`',
     '1초에 `OK`. 5초에는 4초 전 기록이 있어 `DROP`. 6초에는 1초 기록이 정확히 5초 전이라 빠지고, 막힌 5초 요청은 세지 않으니 `OK` 입니다.'],
    '사용자마다 통과한 시각을 `deque` 에 담고, 새 요청이 오면 앞에서 `t - window` 이하인 시각을 `popleft` 로 버린 뒤 길이를 보세요. 요청마다 그 사용자의 통과 기록 전체를 세면 사용자가 적고 요청이 많은 큰 입력에서 느립니다. 경계: 정확히 `window` 초 전 요청은 빠집니다.',
    r'''
from collections import defaultdict, deque

def solution(limit, window, requests):
    passed = defaultdict(deque)         # 사용자 -> 통과한 시각들
    answer = []
    for t, user in requests:
        q = passed[user]
        while q and q[0] <= t - window:
            q.popleft()
        if len(q) < limit:
            q.append(t)
            answer.append('OK')
        else:
            answer.append('DROP')
    return answer
''', r'''
시각은 늘기만 하니 사용자마다 덱 앞에서 버리기만 하면 된다. 시각 하나는 한 번 들어가고 한 번 나가 전체 O(N)
처리율 제한의 '슬라이딩 로그' 방식이다. 메모리가 사용자 수 × limit 이라 운영에서는 카운터 근사(슬라이딩 윈도 카운터)를 쓰기도 한다
''',
    gen=r'''
import random, collections
def gen(r, n, users, lim, w, span):
    ts = sorted(r.randint(0, span) for _ in range(n))
    us = [f'u{i}' for i in range(users)]
    return f'{lim} {w}\n' + ''.join(f'{t} {r.choice(us)}\n' for t in ts)
def cases():
    r = random.Random(11593)
    cs = ['1 10\n', '1 10\n0 a\n9 a\n10 a\n10 a\n', '2 5\n0 a\n0 a\n0 a\n0 b\n4 a\n5 a\n5 a\n5 a\n',
          '3 1\n1 x\n1 x\n1 x\n1 x\n2 x\n']
    cs += [gen(r, 40, 3, 3, 10, 60), gen(r, 2000, 20, 10, 60, 3600), gen(r, 500, 1, 50, 100, 200)]
    return cs
def big():
    return gen(random.Random(11594), 200000, 4, 100, 600, 86400)
''',
    read='(int(t[0]), int(t[1]), [[int(x.split()[0]), x.split()[1]] for x in L[1:] if x.strip()])', show='"\\n".join(map(str, r))',
    brute=r'''
import random, collections
def solve(inp):
    ls = inp.split('\n')
    if not ls[0].strip(): return ''
    lim, w = map(int, ls[0].split())
    q = collections.defaultdict(collections.deque)
    out = []
    for x in ls[1:]:
        if not x.strip(): continue
        t, u = x.split(); t = int(t)
        d = q[u]
        while d and d[0] <= t - w:
            d.popleft()
        if len(d) < lim:
            d.append(t); out.append('OK')
        else:
            out.append('DROP')
    return '\n'.join(out)
''')

fn(b, 'shortest_cover', '모든 노드가 한 번씩 보고한 가장 짧은 구간', 'beats',
    r'''
서버들이 보낸 신호가 `beats` 에 `[시각(초), 서버]` 로, 시각순으로 들어 있습니다. 목록에 나오는 **모든 서버가 한 번 이상** 신호를 보낸 시간 구간 가운데 가장 짧은 것을 찾아 그 길이(끝 시각 - 시작 시각)를 반환하세요.
''', r'''
1 ≤ `beats` 의 길이 ≤ 150,000
''',
    [([[1, 'web'], [2, 'db'], [4, 'web'], [7, 'cache'], [8, 'db'], [9, 'web'], [15, 'cache']],),
     ([[3, 'web'], [9, 'web']],)],
    ['web, db, cache 가 모두 들어 있어야 합니다.\n\n- 2초 db ~ 7초 cache (사이에 4초 web) → 길이 5\n- 7초 cache ~ 9초 web (사이에 8초 db) → 길이 2\n- 8초 db ~ 15초 cache → 길이 7\n\n가장 짧은 것은 **2** 입니다.',
     '서버가 하나뿐이라 신호 하나로 충분합니다. 길이는 **0** 입니다.'],
    '오른쪽 끝을 늘리며 서버별 개수(`Counter`)와 "들어 있는 서버 종류 수"를 세고, 종류 수가 전체와 같아지면 그 동안 왼쪽을 당기며 길이를 기록하세요. 왼쪽 끝 서버의 개수가 0 이 되는 순간 종류 수가 하나 줄어 멈춥니다.',
    r'''
from collections import Counter

def solution(beats):
    need = len({server for _, server in beats})
    count = Counter()                   # 구간 안의 서버별 신호 수
    kinds = left = 0
    best = float('inf')
    for t, server in beats:
        count[server] += 1
        if count[server] == 1:
            kinds += 1
        while kinds == need:            # 모두 들어 있는 동안 왼쪽을 당긴다
            left_time, left_server = beats[left]
            best = min(best, t - left_time)
            count[left_server] -= 1
            if count[left_server] == 0:
                kinds -= 1
            left += 1
    return best
''', r'''
조건을 만족하는 동안 왼쪽을 당기며 '가장 짧은' 것을 찾는다(조건을 넘으면 당기는 '가장 긴' 문제와 짝)
종류 수를 매번 len(set(...)) 로 세면 구간마다 O(종류) 가 더 든다. 개수가 0↔1 로 바뀔 때만 고친다
''',
    gen=r'''
import random, collections
def gen(r, n, k, span):
    svc = [f'node{i:03d}' for i in range(k)]
    ev = [(r.randint(0, span), s) for s in svc]
    ev += [(r.randint(0, span), r.choice(svc)) for _ in range(n - k)]
    ev.sort(key=lambda e: e[0])
    return ''.join(f'{t} {s}\n' for t, s in ev)
def cases():
    r = random.Random(11595)
    cs = ['5 a\n', '1 a\n4 a\n9 a\n', '0 a\n3 b\n3 a\n10 b\n', '0 a\n1 b\n2 c\n3 a\n4 b\n5 c\n6 a\n']
    cs += [gen(r, 30, 4, 100), gen(r, 3000, 50, 100000), gen(r, 200, 200, 1000)]
    return cs
def big():
    return gen(random.Random(11596), 150000, 300, 10000000)
''',
    read='([[int(x.split()[0]), x.split()[1]] for x in L if x.strip()],)', show='str(r)',
    brute=r'''
import random, collections
def solve(inp):
    ls = [x for x in inp.split('\n') if x.strip()]
    ev = [(int(t), s) for t, s in (x.split() for x in ls)]
    need = len({s for _, s in ev})
    cnt = collections.Counter()
    have = 0; best = None; left = 0
    for t, s in ev:
        cnt[s] += 1
        if cnt[s] == 1: have += 1
        while have == need:
            lt, ls_ = ev[left]
            if best is None or t - lt < best: best = t - lt
            cnt[ls_] -= 1
            if cnt[ls_] == 0: have -= 1
            left += 1
    return str(best)
''')

fn(b, 'close_pairs', '차이가 D 이하인 값 쌍 세기', 'd, values',
    r'''
측정값 목록 `values` 에서 두 개를 고릅니다. **차이가 `d` 이하**인 쌍이 모두 몇 개인지 반환하세요. 값이 같아도 서로 다른 자리에 있으면 다른 값으로 봅니다.
''', r'''
0 ≤ `d`
0 ≤ `values` 의 길이 ≤ 200,000
''',
    [(5, [130, 100, 104, 200, 135, 98]),
     (0, [7, 7, 7])],
    ['크기순으로 놓으면 98, 100, 104, 130, 135, 200 입니다. 이웃한 것부터 재어 봅니다.\n\n- 98 과 100: 차이 2 → O\n- 100 과 104: 차이 4 → O\n- 98 과 104: 차이 6 → X\n- 130 과 135: 차이 5 → O\n\n모두 **3** 쌍입니다.',
     '셋이 모두 같으니 첫째와 둘째, 첫째와 셋째, 둘째와 셋째로 **3** 쌍입니다.'],
    '먼저 정렬하세요. 그러면 오른쪽 값마다 "차이가 d 이하인 가장 왼쪽 값"이 앞으로만 움직여, `right - left` 가 그 값과 짝이 되는 앞쪽 값의 수입니다. 모든 쌍을 비교하면 20만 개에서 200억 번입니다.',
    r'''
def solution(d, values):
    values = sorted(values)
    count = left = 0
    for right in range(len(values)):
        while values[right] - values[left] > d:
            left += 1
        count += right - left           # values[right] 와 짝이 되는 앞쪽 값의 수
    return count
''', r'''
정렬 O(N log N) + 두 포인터 O(N). 정렬하면 '쌍' 문제가 '구간' 문제로 바뀐다
bisect_left(xs, xs[right] - d) 로 왼쪽 끝을 찾아도 O(N log N) 으로 통과한다
''',
    gen=r'''
def gen(r, n, d, hi):
    return f'{n} {d}\n' + ''.join(f'{r.randint(0, hi)}\n' for _ in range(n))
def cases():
    r = random.Random(11597)
    cs = ['0 5\n', '1 0\n7\n', '3 0\n4\n4\n4\n', '4 2\n10\n1\n3\n12\n', '5 100\n1\n2\n3\n4\n5\n']
    cs += [gen(r, 50, 3, 100), gen(r, 3000, 10, 100000)]
    return cs
def big():
    return gen(random.Random(11598), 200000, 50, 10000000)
''',
    read='(int(t[1]), I(t[2:]))', show='str(r)',
    brute=r'''
def solve(inp):
    ls = inp.split('\n')
    n, d = map(int, ls[0].split())
    xs = sorted(int(x) for x in ls[1:1 + n])
    total, left = 0, 0
    for right in range(n):
        while xs[right] - xs[left] > d:
            left += 1
        total += right - left
    return str(total)
''')

b.choice('덱과 리스트',
         '윈도에서 가장 오래된 값을 빼는 일을 매번 합니다. 값이 수십만 개일 때 `list.pop(0)` 대신 `deque.popleft()` 를 쓰는 이유로 알맞은 것은 무엇일까요?',
         '리스트의 맨 앞을 빼면 뒤의 값들은 어떻게 될까요?',
         ['`pop(0)` 은 O(N), `popleft` 는 O(1) 이다', '`popleft` 는 값을 정렬된 채로 꺼낸다', '`pop(0)` 은 마지막 값을 빼서 순서가 틀린다', '덱은 값을 메모리에 두지 않는다'], 0,
         '리스트는 연속된 배열이라 맨 앞을 빼면 나머지를 모두 옮겨 O(N) 이고, 윈도를 N 번 밀면 O(N²) 이 됩니다. 덱은 양 끝 넣고 빼기가 O(1) 입니다. `popleft` 는 정렬과 상관없고, `pop(0)` 은 맨 앞을 뺍니다. '
         '반대로 덱의 가운데 접근 `d[i]` 는 O(N) 이라 가운데를 자주 읽으면 리스트가 낫습니다.')

b.fill('지난 W 초 밖의 기록 버리기',
       '통과한 요청 시각을 담은 덱 `d` 에서 시각이 `t - window` 이하인 오래된 기록을 앞에서부터 버립니다. 빈칸을 고르세요.',
       '덱의 왼쪽 끝에서 하나를 꺼내는 메서드입니다.',
       'while d and d[0] <= t - W:\n    d.{0}()',
       ['popleft', 'pop', 'clear', 'rotate'], [0],
       '`popleft` 는 가장 오래된(왼쪽) 값을 뺍니다. `pop` 은 오른쪽(가장 최근) 값을 빼서 남겨야 할 기록을 버리고, `clear` 는 지난 W 초 안의 기록까지 모두 지우며, `rotate` 는 돌리기만 합니다. '
       '`while d and` 로 빈 덱에서 멈추는 것을 잊지 마세요.')

if __name__ == '__main__':
    preview(b)
