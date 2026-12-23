import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from algo_fn import fn
# 세트 1169: 알고리즘 단원 131(해시와 집합) 코드 실습 2 — 1153 뒤. 코드 실습만 4개.
# 근거: 2026-12-13 Jiho "진행"(알고리즘 실습 비율 38.9% → 45% 이상, 코드 실습 세트 4개 1166~1169). 명세 docs/specs/spec_algorithm_category.md.
# 샌드박스 linux(python3 3.10). 학습자는 solution 함수만 쓰고, 채점은 algo_fn 이 숨은 테스트·큰 입력으로 돌린다.
# 실습만 있는 세트라 emit 은 --rewrite 로 만든다.
# 겹침: 1153 은 설정 비교·첫 중복·합이 맞는 쌍·같은 묶음·경로별 최다 IP, 1152 는 목록 대조·인증 로그 묶기. 여기서는 LRU 캐시(순서 있는 사전),
#   요청·응답 짝 맞추기(열린 요청 사전), 합이 K 인 연속 구간 수(누적합 + Counter), 중복 없는 가장 긴 구간(마지막 위치 사전)을 다룬다.
# 큰 입력 실측(2026-12-13, etude-linux·1 CPU, 한도 3초)은 각 Lab 주석.

# 실측: 바른 풀이 큰 입력 조건 전체 약 0.7초, 리스트에서 remove·insert 하는 풀이는 timeout 30


b = SetBuilder(1169, '해시로 풀기 2: LRU 캐시, 요청과 응답 짝 맞추기, 합이 K 인 구간, 중복 없는 가장 긴 구간',
               '파이썬 solution 함수를 써서 사전·집합 문제를 더 풉니다. 용량이 정해진 LRU 캐시의 적중·실패 수, 요청과 응답을 id 로 짝지어 응답 시간 구하기, '
               '변화량의 합이 K 인 연속 구간 수(누적합과 Counter), 같은 세션 id 가 다시 나오지 않는 가장 긴 구간을 구합니다.',
               'linux', '알고리즘', 131, 45, '🗃️',
               [{"title": "Python 문서: collections.OrderedDict", "url": "https://docs.python.org/3/library/collections.html#collections.OrderedDict"},
                {"title": "Python 문서: collections.Counter", "url": "https://docs.python.org/3/library/collections.html#collections.Counter"}], 1169)
b.use_case = '캐시가 얼마나 맞는지, 응답이 오지 않은 요청이 몇 개인지, 합이 맞는 기간이 몇 번인지를 사전 하나로 한 번 훑어 답할 수 있어요.'


fn(b, 'lru_sim', 'LRU 캐시의 적중과 실패', 'capacity, keys',
    r'''
캐시에는 키를 `capacity` 개까지 둘 수 있고, 처음에는 비어 있습니다. `keys` 는 요청된 키를 차례로 적은 목록입니다.

- 키가 캐시에 있으면 **적중**입니다.
- 없으면 **실패**입니다. 그 키를 캐시에 넣고, 자리가 넘치면 **가장 오래전에 쓴 키**를 내보냅니다. 적중한 것도 쓴 것으로 칩니다.

`[적중 수, 실패 수]` 를 반환하세요.
''', r'''
1 ≤ `capacity` ≤ 50,000
0 ≤ `keys` 의 길이 ≤ 300,000
''',
    [(3, ['/a', '/b', '/c', '/a', '/d', '/b', '/a', '/c']),
     (1, ['x', 'x', 'y'])],
    ['캐시를 오래된 것부터 적어 봅니다.\n\n- /a, /b, /c → 모두 실패, 캐시 a b c\n- /a → **적중**, a 가 가장 최근이 되어 b c a\n- /d → 실패, 가장 오래된 b 를 내보내 c a d\n- /b → 실패, c 를 내보내 a d b\n- /a → **적중**, d b a\n- /c → 실패, d 를 내보냄\n\n적중 2, 실패 6 입니다.',
     'x 실패, x 적중, y 실패로 적중 1, 실패 2 입니다.'],
    '`collections.OrderedDict` 에 키를 넣고, 적중이면 `move_to_end(키)`, 넘치면 `popitem(last=False)` 로 가장 오래된 것을 빼세요. 둘 다 O(1) 입니다. 리스트에서 `remove` 하고 다시 붙이면 용량이 5만일 때 요청마다 5만 칸을 뒤져 느립니다.',
    r'''
from collections import OrderedDict

def solution(capacity, keys):
    cache = OrderedDict()               # 앞쪽이 가장 오래전에 쓴 키
    hit = 0
    for k in keys:
        if k in cache:
            hit += 1
            cache.move_to_end(k)
        else:
            cache[k] = True
            if len(cache) > capacity:
                cache.popitem(last=False)
    return [hit, len(keys) - hit]
''', r'''
OrderedDict 는 해시 표 + 이중 연결 리스트라 찾기·순서 바꾸기·앞에서 빼기가 모두 O(1)
함수 결과 캐시는 functools.lru_cache, nginx·Redis 의 LRU 축출(Redis 는 표본을 뽑는 근사)도 같은 생각이다
''',
    gen=r'''
import random, collections
def gen(r, cap, n, kinds):
    ks = [f'/img/{i}.png' for i in range(kinds)]
    w = [1 / (i + 1) ** 0.8 for i in range(kinds)]
    return f'{cap}\n' + ''.join(k + '\n' for k in r.choices(ks, weights=w, k=n))
def cases():
    r = random.Random(11691)
    cs = ['2\n', '1\na\na\nb\na\n', '2\na\nb\na\nc\nb\n', '3\na\nb\nc\nd\na\n', '2\nx\nx\nx\n', '5\na\nb\nc\n']
    cs += [gen(r, 4, 50, 10), gen(r, 100, 3000, 600)]
    return cs
def big():
    return gen(random.Random(11692), 50000, 300000, 200000)
''',
    read='(int(t[0]), t[1:])', show='" ".join(map(str, r))',
    brute=r'''
import random, collections
def solve(inp):
    ls = [x.strip() for x in inp.split('\n') if x.strip()]
    cap = int(ls[0]); c = collections.OrderedDict(); hit = miss = 0
    for k in ls[1:]:
        if k in c:
            hit += 1; c.move_to_end(k)
        else:
            miss += 1; c[k] = True
            if len(c) > cap: c.popitem(last=False)
    keys = list(c)[::-1][:5]
    return f'{hit} {miss}\n' + ' '.join(keys)
_s = solve
def solve(x): return _s(x).split('\n')[0]
''')

fn(b, 'req_join', '요청과 응답을 짝지어 응답 시간 구하기', 'events',
    r'''
시각순으로 적힌 기록 `events` 에 `[종류, id, 시각]` 이 들어 있습니다. 종류는 요청 `"REQ"` 와 응답 `"RES"` 입니다. 응답은 **같은 id 로 아직 응답을 못 받은 요청**과 짝이 되고, 응답 시간은 두 시각의 차이입니다.

짝이 된 것 가운데 **응답 시간이 가장 긴 5개까지** `[id, 응답 시간]` 으로 묶어 긴 것부터 반환하세요. 시간이 같으면 id 문자열순입니다. 짝이 없는 요청과 응답은 무시합니다.
''', r'''
1 ≤ `events` 의 길이 ≤ 240,000
응답을 받기 전에 같은 id 로 다시 요청하는 일은 없습니다
''',
    [([['REQ', 'r1', 100], ['REQ', 'r2', 105], ['RES', 'r1', 130], ['REQ', 'r3', 140], ['RES', 'x9', 150], ['RES', 'r3', 400]],),
     ([['RES', 'a', 5], ['REQ', 'a', 10]],)],
    ['- r1: 130 - 100 = 30\n- r3: 400 - 140 = 260\n- r2 는 응답이 없고, x9 은 요청이 없어 무시\n\n긴 것부터 r3(260), r1(30) 입니다.',
     '응답이 요청보다 먼저 왔으니 짝이 아닙니다. 빈 리스트입니다.'],
    '아직 응답을 못 받은 요청을 `딕셔너리[id] = 요청 시각` 으로 들고 가다가 응답이 오면 `pop` 해서 짝을 만드세요. 응답마다 요청 목록을 처음부터 찾으면 12만 쌍에서 O(N²) 입니다.',
    r'''
def solution(events):
    opened, done = {}, []               # opened: id -> 아직 응답을 못 받은 요청 시각
    for kind, id_, t in events:
        if kind == 'REQ':
            opened[id_] = t
        elif id_ in opened:
            done.append([id_, t - opened.pop(id_)])
    done.sort(key=lambda x: (-x[1], x[0]))
    return done[:5]
''', r'''
해시 조인: 한쪽을 사전에 담고 다른 쪽을 흘려보내며 찾는다. 분산 추적에서 span 의 시작·끝 짝 맞추기, 로그로 지연 재기가 이 모양
같은 id 의 두 번째 응답은 pop 뒤라 떠돌이로 셈해진다
''',
    gen=r'''
def gen(r, n, lost, orphan):
    ev = []
    for i in range(n):
        rid = f'r{i:06d}'; t = r.randint(0, 10 ** 7)
        ev.append((t, 'REQ', rid))
        if r.random() >= lost: ev.append((t + r.randint(1, 5000), 'RES', rid))
    for i in range(orphan):
        ev.append((r.randint(0, 10 ** 7), 'RES', f'x{i:05d}'))
    ev.sort()
    return ''.join(f'{k} {rid} {t}\n' for t, k, rid in ev)
def cases():
    r = random.Random(11693)
    cs = ['', 'REQ a 5\n', 'RES a 5\n', 'REQ a 1\nRES a 4\n', 'RES a 1\nREQ a 2\nRES a 9\n', 'REQ a 1\nRES a 4\nRES a 6\n',
          'REQ b 0\nREQ a 0\nRES a 10\nRES b 10\n']
    cs += [gen(r, 20, 0.2, 3), gen(r, 2000, 0.05, 40)]
    return cs
def big():
    return gen(random.Random(11694), 120000, 0.02, 2000)
''',
    read='([[*x.split()[:2], int(x.split()[2])] for x in L if x.strip()],)', show='"\\n".join(" ".join(map(str, x)) for x in r)',
    brute=r'''
def solve(inp):
    open_ = {}; done = []; orphan = 0
    for x in inp.split('\n'):
        if not x.strip(): continue
        kind, rid, t = x.split(); t = int(t)
        if kind == 'REQ':
            open_[rid] = t
        elif rid in open_:
            done.append((t - open_.pop(rid), rid))
        else:
            orphan += 1
    done.sort(key=lambda p: (-p[0], p[1]))
    return '\n'.join([f'{len(done)} {len(open_)} {orphan}'] + [f'{rid} {ms}' for ms, rid in done[:5]])
_s = solve
def solve(x): return '\n'.join(_s(x).split('\n')[1:])
''')

fn(b, 'sum_k_periods', '합이 K 인 연속 구간 세기', 'k, changes',
    r'''
분마다의 재고 변화량이 `changes` 에 차례로 들어 있습니다. 줄어든 분은 음수입니다. 연속한 구간 가운데 변화량의 합이 **정확히 `k`** 인 것이 몇 개인지 반환하세요. 구간의 길이는 1 이상입니다.
''', r'''
0 ≤ `changes` 의 길이 ≤ 250,000
''',
    [(0, [5, -3, -2, 4, -4, 1]),
     (3, [1, 2, 3])],
    ['합이 0 인 구간을 찾아봅니다.\n\n- 5, -3, -2\n- 4, -4\n- 5, -3, -2, 4, -4 (위의 둘을 이은 것)\n\n모두 **3** 개입니다.',
     '1 + 2 와 3 하나로 **2** 개입니다.'],
    '앞에서부터의 누적합을 `total` 이라 하면 구간의 합은 두 누적합의 차입니다. 그러니 지금까지 누적합이 `total - k` 였던 적이 몇 번인지를 `Counter` 로 세어 더하면 됩니다. 시작 전 누적합 0 을 한 번 넣어 두세요. 모든 구간을 더해 보면 25만 개에서 300억 개입니다.',
    r'''
from collections import Counter

def solution(k, changes):
    seen = Counter({0: 1})              # 지금까지 나온 누적합의 횟수. 시작 전 0 을 한 번 센다
    total = count = 0
    for x in changes:
        total += x
        count += seen[total - k]
        seen[total] += 1
    return count
''', r'''
누적합 + 해시로 O(N). 값이 음수일 수 있어 투 포인터(1158)는 쓸 수 없다(늘이면 합이 커진다는 단조성이 없음)
seen[s - k] 를 먼저 더하고 seen[s] 를 늘려야 길이 0 구간을 세지 않는다(K=0 일 때 중요)
''',
    gen=r'''
import random, collections
def gen(r, n, k, lo, hi):
    return f'{k}\n' + ''.join(f'{r.randint(lo, hi)}\n' for _ in range(n))
def cases():
    r = random.Random(11695)
    cs = ['0\n', '5\n5\n', '0\n0\n0\n0\n', '3\n1\n2\n3\n', '0\n2\n-2\n2\n-2\n', '-1\n1\n-2\n', '4\n1\n1\n1\n']
    cs += [gen(r, 40, 2, -3, 3), gen(r, 3000, 0, -5, 5)]
    return cs
def big():
    return gen(random.Random(11696), 250000, 0, -3, 3)
''',
    read='(int(t[0]), I(t[1:]))', show='str(r)',
    brute=r'''
import random, collections
def solve(inp):
    ls = [x for x in inp.split('\n') if x.strip()]
    k = int(ls[0]); seen = collections.Counter({0: 1}); s = cnt = 0
    for x in ls[1:]:
        s += int(x); cnt += seen[s - k]; seen[s] += 1
    return str(cnt)
''')

fn(b, 'longest_unique', '같은 세션이 다시 나오지 않는 가장 긴 구간', 'ids',
    r'''
요청마다의 세션 id 가 `ids` 에 차례로 들어 있습니다. **같은 id 가 두 번 들어 있지 않은** 가장 긴 연속 구간을 찾아 `[길이, 시작 위치]` 를 반환하세요. 위치는 1부터 셉니다. 길이가 같으면 가장 이른 것입니다.
''', r'''
1 ≤ `ids` 의 길이 ≤ 200,000
''',
    [(['s1', 's2', 's3', 's2', 's4', 's5', 's3'],),
     (['a', 'a', 'b'],)],
    ['- 1~3번째 s1, s2, s3 → 길이 3. 네 번째 s2 가 겹쳐 더 늘일 수 없음\n- 3~6번째 s3, s2, s4, s5 → 길이 4. 일곱 번째 s3 이 겹침\n- 4~7번째 s2, s4, s5, s3 → 길이 4\n\n길이 4 가 가장 길고, 더 이른 것은 3번째에서 시작합니다. `[4, 3]` 입니다.',
     'a 가 이어서 나오니 2~3번째 a, b 가 가장 깁니다. 길이 2, 시작 2 입니다.'],
    'id 마다 마지막으로 나온 위치를 사전에 담고, 지금 id 가 구간 안(`마지막 위치 >= 왼쪽 끝`)에 이미 있으면 왼쪽 끝을 그 다음 칸으로 옮기세요. 오른쪽 끝마다 길이를 재고 **더 길 때만** 바꿉니다. 시작마다 집합을 새로 만들어 늘이면 중복이 거의 없는 큰 입력(20만 줄)에서 O(N²) 입니다.',
    r'''
def solution(ids):
    last = {}                           # id -> 마지막으로 나온 위치
    left = 0
    best, start = 0, 0
    for i, x in enumerate(ids):
        if last.get(x, -1) >= left:     # 구간 안에 이미 있다
            left = last[x] + 1
        last[x] = i
        if i - left + 1 > best:
            best, start = i - left + 1, left
    return [best, start + 1]
''', r'''
윈도(1158) + 해시: 왼쪽 끝을 한 칸씩 당기는 대신 '마지막 위치 + 1' 로 바로 건너뛴다. O(N)
last[v] >= left 확인을 빼면 이미 구간 밖으로 나간 옛 위치 때문에 왼쪽 끝이 뒤로 돌아간다
''',
    gen=r'''
def gen(r, n, kinds):
    return ''.join(f's{r.randrange(kinds):06d}\n' for _ in range(n))
def cases():
    r = random.Random(11697)
    cs = ['', 'a\n', 'a\na\n', 'a\nb\nc\n', 'a\nb\na\nc\nd\n', 'a\nb\nc\na\nb\nc\nd\n', 'x\ny\nx\ny\n', 'a\nb\nb\na\n']
    cs += [gen(r, 40, 12), gen(r, 3000, 400)]
    return cs
def big():
    r = random.Random(11698)
    n = 200000
    ids = [f's{i:06d}' for i in range(n)]
    for _ in range(3):
        i = r.randrange(n); j = r.randrange(n); ids[j] = ids[i]
    return '\n'.join(ids) + '\n'
''',
    read='(t,)', show='" ".join(map(str, r))',
    brute=r'''
def solve(inp):
    ids = [x.strip() for x in inp.split('\n') if x.strip()]
    last = {}; left = 0; best = (0, 0)
    for i, v in enumerate(ids):
        if v in last and last[v] >= left: left = last[v] + 1
        last[v] = i
        if i - left + 1 > best[0]: best = (i - left + 1, left)
    return f'{best[0]} {best[1] + 1}' if ids else '0 0'
''')

if __name__ == '__main__':
    preview(b)
