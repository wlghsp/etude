import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from algo_fn import fn
# 세트 1157: 알고리즘 단원 133(이진 탐색) 코드 실습 — 1156(퀴즈) 뒤. 코드 실습 4 + 객관식 1 + 빈칸 1.
# 근거: 2026-12-09 Jiho "진행"(남은 6단원). 명세 docs/specs/spec_algorithm_category.md.
# 샌드박스 linux(python3 3.10). 학습자는 solution 함수만 쓰고, 채점은 algo_fn 이 숨은 테스트·큰 입력으로 돌린다.
# 네 문제 모두 질문마다 처음부터 훑는 풀이(O(N·Q))나 답을 하나씩 올려 보는 풀이가 큰 입력에서 떨어지게 했다.
# 큰 입력 실측(2026-12-09, etude-linux·1 CPU, 한도 3초)은 각 Lab 주석.
# 겹침: 1156 은 bisect 의 뜻과 한 번 쓰는 구간 세기, 이 세트는 질문이 많은 입력을 프로그램으로 처리한다.

# 실측: 바른 풀이 큰 입력 조건 전체 약 1.2초, 질문마다 전체를 훑는 풀이는 timeout 30


b = SetBuilder(1157, '이진 탐색으로 풀기: 시간 구간 세기, 최소 용량, IP 주인 찾기, 직전 배포',
               '파이썬 solution 함수를 써서 정렬된 데이터와 이진 탐색으로 질문이 많은 입력을 처리합니다. 시간 구간마다 개수 세기, 작업을 정해진 창에 나눠 넣을 최소 용량(답을 이진 탐색), '
               'IP 가 어느 대역 소유인지, 장애 시각 직전의 배포를 구합니다.',
               'linux', '알고리즘', 133, 80, '🎯',
               [{"title": "Python 문서: bisect", "url": "https://docs.python.org/3/library/bisect.html"}], 1157)
b.use_case = '정렬해 둔 표에 질문이 수십만 개 몰려도 질문마다 몇 번 비교로 답하고, "최소 얼마면 되나"를 계산으로 찾아낼 수 있어요.'


fn(b, 'range_count', '시간 구간마다 이벤트 수 세기', 'times, queries',
    r'''
이벤트가 일어난 시각 `times` 가 **오름차순으로 정렬**돼 있습니다. `queries` 의 각 질문은 `[a, b]` 입니다. 질문마다 **a 이상 b 이하**인 시각이 몇 개인지 세어 차례로 반환하세요.
''', r'''
0 ≤ `times`, `queries` 의 길이 ≤ 150,000
a ≤ b
''',
    [([100, 105, 105, 230, 300, 301], [[100, 105], [106, 300], [0, 99]]),
     ([5, 5, 5], [[5, 5], [6, 9]])],
    ['- `[100, 105]`: 100, 105, 105 → **3**\n- `[106, 300]`: 230, 300 → **2** (양 끝을 포함하므로 300 도 셉니다)\n- `[0, 99]`: 없음 → **0**',
     '`[5, 5]` 에는 5 가 세 번 있어 **3**, `[6, 9]` 에는 없어 **0** 입니다.'],
    '질문마다 N 개를 다 훑으면 N×Q 입니다. 정렬돼 있으니 "처음으로 a 이상"과 "처음으로 b 보다 큰" 위치를 각각 찾아 빼세요. `bisect` 모듈의 두 함수가 그 위치를 줍니다. 양 끝 포함에 주의하세요.',
    r'''
from bisect import bisect_left, bisect_right

def solution(times, queries):
    return [bisect_right(times, b) - bisect_left(times, a) for a, b in queries]
''', r'''
[a, b] 의 개수 = (처음으로 b 보다 큰 위치) - (처음으로 a 이상인 위치). 질문마다 O(log N)
경계 포함을 바꾸려면 함수만 바꾼다: [a, b) 면 bisect_left(ts, b) - bisect_left(ts, a)
''',
    gen=r'''
import random, bisect
def gen(r, n, q, span):
    ts = sorted(r.randint(0, span) for _ in range(n))
    qs = []
    for _ in range(q):
        a = r.randint(-5, span + 5); b = a + r.randint(0, span // 4)
        qs.append(f'{a} {b}')
    return f'{n} {q}\n' + ''.join(f'{t}\n' for t in ts) + '\n'.join(qs) + '\n'
def cases():
    r = random.Random(11571)
    cs = ['0 0\n', '0 2\n1 5\n0 0\n', '1 3\n5\n5 5\n6 9\n0 4\n', '4 2\n3\n3\n3\n8\n3 3\n4 7\n']
    cs += [gen(r, 20, 10, 50), gen(r, 500, 200, 10000)]
    return cs
def big():
    return gen(random.Random(11572), 150000, 150000, 86400 * 10)
''',
    read='(I(t[2:2+int(t[0])]), [I(x.split()) for x in L[1+int(t[0]):] if x.strip()])', show='"\\n".join(map(str, r))',
    brute=r'''
import random, bisect
def solve(inp):
    ls = inp.split('\n')
    if not ls[0].strip(): return ''
    n, q = map(int, ls[0].split())
    ts = [int(x) for x in ls[1:1 + n]]
    out = []
    for x in ls[1 + n:1 + n + q]:
        a, b = map(int, x.split())
        out.append(str(bisect.bisect_right(ts, b) - bisect.bisect_left(ts, a)))
    return '\n'.join(out)
''')

fn(b, 'min_capacity', '백업 창 하나의 최소 용량', 'd, sizes',
    r'''
백업 작업의 크기(GB)가 처리할 순서대로 `sizes` 에 들어 있습니다. 백업 창은 `d` 개이고, 앞에서부터 차례로 채웁니다. 작업의 순서를 바꾸거나 하나를 쪼갤 수는 없습니다.

모든 창의 용량은 같습니다. 작업을 `d` 개 이하의 창에 다 넣을 수 있는 **가장 작은 창 용량**을 반환하세요.
''', r'''
1 ≤ `d`
1 ≤ `sizes` 의 길이 ≤ 60,000
1 ≤ 작업 크기 ≤ 100,000
''',
    [(3, [40, 10, 30, 20, 50, 10]),
     (1, [5, 7])],
    ['용량을 정하면 앞에서부터 채워 창이 몇 개 드는지 셀 수 있습니다.\n\n- 용량 50: 40+10 | 30+20 | 50 | 10 → 4개라 모자람\n- 용량 60: 40+10 | 30+20 | 50+10 → 3개로 됨\n\n51~59 도 50 과 똑같이 나뉘어 4개가 듭니다. 답은 **60** 입니다.',
     '창이 하나뿐이라 모두 한 창에 넣어야 합니다. 5 + 7 = **12**'],
    '용량이 주어지면 "앞에서부터 넘칠 때만 다음 창으로" 채워 창이 몇 개 드는지 한 번 훑어 셀 수 있습니다. 용량이 클수록 창은 줄어드니, 가장 큰 작업 크기와 전체 합 사이에서 **용량 자체를 이진 탐색**하세요. 1씩 올려 보면 시간이 모자랍니다.',
    r'''
def solution(d, sizes):
    def fits(cap):                      # 용량이 cap 일 때 창 d 개로 되는가
        used, cur = 1, 0
        for s in sizes:
            if cur + s > cap:
                used += 1
                cur = 0
            cur += s
        return used <= d

    lo, hi = max(sizes), sum(sizes)
    while lo < hi:
        mid = (lo + hi) // 2
        if fits(mid):
            hi = mid
        else:
            lo = mid + 1
    return lo
''', r'''
답의 범위(최대 작업 ~ 합계)를 절반씩 줄이며 fits 를 확인: O(N log(합계))
fits(mid) 가 참이면 mid 도 답 후보라 hi = mid(버리지 않음), 거짓이면 lo = mid + 1. 이 짝을 맞춰야 끝난다
''',
    gen=r'''
def cases():
    r = random.Random(11573)
    cs = ['1\n7\n', '3\n7\n', '2\n5\n5\n5\n5\n', '5\n1\n2\n3\n', '2\n9\n1\n1\n1\n', '3\n1\n2\n3\n4\n5\n6\n7\n8\n9\n10\n']
    for n, d in ((15, 4), (300, 17), (1000, 1)):
        cs.append(f'{d}\n' + ''.join(f'{r.randint(1, 100)}\n' for _ in range(n)))
    return cs
def big():
    r = random.Random(11574)
    return '40\n' + ''.join(f'{r.randint(1, 100000)}\n' for _ in range(60000))
''',
    read='(int(t[0]), I(t[1:]))', show='str(r)',
    brute=r'''
def fits(sizes, d, c):
    used, cur = 1, 0
    for s in sizes:
        if cur + s > c:
            used += 1; cur = 0
        cur += s
    return used <= d
def solve(inp):
    ls = [x for x in inp.split('\n') if x.strip()]
    d = int(ls[0]); sizes = [int(x) for x in ls[1:]]
    lo, hi = max(sizes), sum(sizes)
    while lo < hi:
        mid = (lo + hi) // 2
        if fits(sizes, d, mid): hi = mid
        else: lo = mid + 1
    return str(lo)
''')

fn(b, 'ip_owner', 'IP 주소가 어느 대역 소유인지', 'ranges, ips',
    r'''
IP 대역표 `ranges` 에 `[시작 IP, 끝 IP, 담당]` 이 **시작 IP 순서로** 들어 있습니다. 대역은 서로 겹치지 않고 양 끝을 포함합니다.

`ips` 의 IP 마다 그 IP 가 든 대역의 담당을 찾아 차례로 반환하세요. 어느 대역에도 없으면 `"unknown"` 입니다.
''', r'''
0 ≤ `ranges` 의 길이 ≤ 50,000
0 ≤ `ips` 의 길이 ≤ 100,000
''',
    [([['10.0.0.0', '10.0.0.255', 'infra'], ['10.0.2.0', '10.0.3.255', 'data'], ['192.168.10.0', '192.168.10.127', 'office']], ['10.0.3.7', '10.0.1.20', '192.168.10.127']),
     ([['10.0.0.9', '10.0.0.10', 'db']], ['10.0.0.10', '10.0.0.8'])],
    ['- `10.0.3.7`: 10.0.2.0 ~ 10.0.3.255 안 → `data`\n- `10.0.1.20`: infra 대역은 10.0.0.255 에서 끝나고 data 대역은 10.0.2.0 부터라 빈 틈 → `unknown`\n- `192.168.10.127`: 끝 IP 도 포함 → `office`',
     '`10.0.0.10` 은 끝 IP 라 `db` 입니다. 글자로 비교하면 10.0.0.9 보다 작다고 나와 틀리니 숫자로 바꿔 비교해야 합니다. `10.0.0.8` 은 `unknown` 입니다.'],
    'IP 를 32비트 정수로 바꾸면(`a<<24 | b<<16 | c<<8 | d`) 크기 비교가 됩니다. 시작 IP 목록에서 "조회 IP 이하인 마지막 시작"을 찾고, 그 대역의 끝 IP 이하인지 확인하세요. 문자열 그대로 비교하면 `10.0.0.9` 가 `10.0.0.10` 보다 크게 나옵니다.',
    r'''
from bisect import bisect_right

def to_int(ip):
    a, b, c, d = map(int, ip.split('.'))
    return a << 24 | b << 16 | c << 8 | d

def solution(ranges, ips):
    starts = [to_int(r[0]) for r in ranges]
    ends = [to_int(r[1]) for r in ranges]
    answer = []
    for ip in ips:
        v = to_int(ip)
        i = bisect_right(starts, v) - 1     # 시작이 v 이하인 마지막 대역
        answer.append(ranges[i][2] if i >= 0 and v <= ends[i] else 'unknown')
    return answer
''', r'''
bisect_right(starts, v) - 1 = 시작이 v 이하인 마지막 대역. 그 대역의 끝을 넘으면 빈 틈이다
방화벽 규칙·GeoIP·사내 IP 대장 조회가 모두 이 모양이다. 대역이 겹치면(더 좁은 대역 우선) 다른 구조가 필요하다
''',
    gen=r'''
import random, bisect
def int2ip(v):
    return f'{v >> 24 & 255}.{v >> 16 & 255}.{v >> 8 & 255}.{v & 255}'
def gen(r, n, q):
    cuts = sorted(r.sample(range(1 << 24, 223 << 24), 2 * n))
    rows = []
    for i in range(n):
        rows.append(f'{int2ip(cuts[2 * i])} {int2ip(cuts[2 * i + 1])} team{r.randint(1, 60)}')
    qs = []
    for _ in range(q):
        if r.random() < 0.6:
            i = r.randrange(n); v = r.randint(cuts[2 * i], cuts[2 * i + 1])
        else:
            v = r.randint(0, (1 << 32) - 1)
        qs.append(int2ip(v))
    return f'{n} {q}\n' + '\n'.join(rows) + '\n' + '\n'.join(qs) + '\n'
def cases():
    r = random.Random(11575)
    cs = ['0 0\n', '0 1\n10.0.0.1\n', '1 3\n10.0.0.0 10.0.0.255 infra\n10.0.0.0\n10.0.0.255\n10.0.1.0\n',
          '2 3\n9.255.255.255 9.255.255.255 a\n10.0.0.2 10.0.0.9 b\n9.255.255.255\n10.0.0.1\n10.0.0.10\n']
    cs += [gen(r, 10, 20), gen(r, 400, 400)]
    return cs
def big():
    return gen(random.Random(11576), 50000, 100000)
''',
    read='([x.split() for x in L[1:1+int(t[0])]], [x.strip() for x in L[1+int(t[0]):] if x.strip()])', show='"\\n".join(map(str, r))',
    brute=r'''
import random, bisect
def ip2int(s):
    a, b, c, d = map(int, s.split('.'))
    return a << 24 | b << 16 | c << 8 | d
def solve(inp):
    ls = inp.split('\n')
    if not ls[0].strip(): return ''
    n, q = map(int, ls[0].split())
    starts, ends, owners = [], [], []
    for x in ls[1:1 + n]:
        s, e, o = x.split()
        starts.append(ip2int(s)); ends.append(ip2int(e)); owners.append(o)
    out = []
    for x in ls[1 + n:1 + n + q]:
        v = ip2int(x.strip())
        i = bisect.bisect_right(starts, v) - 1
        out.append(owners[i] if i >= 0 and v <= ends[i] else 'unknown')
    return '\n'.join(out)
''')

fn(b, 'last_release', '장애 시각 직전의 배포 찾기', 'releases, incidents',
    r'''
배포 기록 `releases` 에 `[시각, 버전]` 이 **시각순으로** 들어 있습니다. 시각은 모두 `2026-12-03T14:30:00` 모양의 문자열입니다.

장애 시각 `incidents` 마다, **그 시각이거나 그 전에 있었던 가장 마지막 배포의 버전**을 찾아 차례로 반환하세요. 그런 배포가 없으면 `"none"` 입니다.
''', r'''
0 ≤ `releases` 의 길이 ≤ 60,000
0 ≤ `incidents` 의 길이 ≤ 120,000
''',
    [([['2026-12-01T09:00:00', 'v2.3.0'], ['2026-12-03T14:30:00', 'v2.3.1'], ['2026-12-08T11:00:00', 'v2.4.0']], ['2026-12-03T14:30:00', '2026-12-07T23:59:59', '2026-11-30T12:00:00']),
     ([['2026-12-01T09:00:00', 'v1']], ['2026-12-01T08:59:59', '2026-12-31T00:00:00'])],
    ['- 12월 3일 14:30:00 → 바로 그 시각의 배포도 포함하니 `v2.3.1`\n- 12월 7일 → 8일 배포는 아직이라 `v2.3.1`\n- 11월 30일 → 첫 배포보다 앞이라 `none`',
     '첫 배포 1초 전이라 `none`, 그 뒤로는 새 배포가 없어 `v1` 입니다.'],
    '같은 꼴의 시각 문자열은 글자 순서가 시간 순서라 그대로 비교해도 됩니다. 배포 시각 목록에서 "장애 시각보다 큰 첫 위치"를 찾아 그 바로 앞이 답입니다. 같은 시각을 포함하는지에 주의하세요.',
    r'''
from bisect import bisect_right

def solution(releases, incidents):
    times = [r[0] for r in releases]
    answer = []
    for t in incidents:
        i = bisect_right(times, t)          # t 보다 늦은 첫 배포의 위치
        answer.append(releases[i - 1][1] if i else 'none')
    return answer
''', r'''
bisect_right 라 같은 시각의 배포도 '이전'에 들어간다(배포 직후 장애). bisect_left 면 같은 시각을 빼게 된다
시각 문자열 비교는 자릿수·시간대가 같은 형식일 때만 안전하다. 형식이 섞이면 먼저 datetime 이나 epoch 로 바꾼다
''',
    gen=r'''
import random, bisect, datetime
def stamp(v):
    return (datetime.datetime(2026, 1, 1) + datetime.timedelta(seconds=v)).strftime('%Y-%m-%dT%H:%M:%S')
def gen(r, n, q):
    vs = sorted(r.sample(range(0, 360 * 86400), n + q))
    rel = sorted(r.sample(vs, n))
    rs = set(rel)
    names = [f'v1.{i}.{r.randint(0, 9)}' for i in range(n)]
    qs = [v for v in vs if v not in rs]
    r.shuffle(qs)
    if rel and qs: qs[0] = rel[len(rel) // 2]
    return f'{n} {len(qs)}\n' + ''.join(f'{stamp(t)} {nm}\n' for t, nm in zip(rel, names)) + '\n'.join(stamp(v) for v in qs) + '\n'
def cases():
    r = random.Random(11577)
    cs = ['0 0\n', '0 1\n2026-01-01T00:00:00\n', '1 2\n2026-03-01T10:00:00 v1\n2026-03-01T10:00:00\n2026-03-01T09:59:59\n']
    cs += [gen(r, 5, 8), gen(r, 300, 300)]
    return cs
def big():
    return gen(random.Random(11578), 60000, 120000)
''',
    read='([x.split() for x in L[1:1+int(t[0])]], [x.strip() for x in L[1+int(t[0]):] if x.strip()])', show='"\\n".join(map(str, r))',
    brute=r'''
import random, bisect, datetime
def solve(inp):
    ls = inp.split('\n')
    if not ls[0].strip(): return ''
    n, q = map(int, ls[0].split())
    rel = [x.split() for x in ls[1:1 + n]]
    ts = [r[0] for r in rel]
    out = []
    for x in ls[1 + n:1 + n + q]:
        i = bisect.bisect_right(ts, x.strip()) - 1
        out.append(rel[i][1] if i >= 0 else 'none')
    return '\n'.join(out)
''')

b.choice('정렬 비용까지 따지면',
         '정렬되지 않은 IP 목록 N 개에 대해 "이 IP 가 목록에 있나?" 질문이 **딱 한 번** 옵니다. 추가 메모리 없이 가장 빠른 방법은 무엇일까요?',
         '정렬 자체에도 비용이 듭니다. 질문이 한 번뿐이면?',
         ['목록을 한 번 훑는다 (O(N))', '정렬한 뒤 이진 탐색한다 (O(N log N))', '집합으로 바꾼 뒤 확인한다 (O(N), 메모리 O(N))', '정렬한 뒤 처음부터 훑는다 (O(N log N))'], 0,
         '질문이 하나면 한 번 훑기 O(N) 가 가장 쌉니다. 정렬은 O(N log N) 이라 그 자체가 더 비싸고, 집합은 만드는 데 O(N) 이 들고 해시 표만큼 메모리를 더 씁니다. '
         '질문이 Q 개로 많아지면 정렬 한 번 + 질문마다 O(log N), 또는 집합 + 질문마다 O(1) 이 이깁니다. 이진 탐색은 "이하인 마지막"처럼 범위 질문이 필요할 때 집합보다 유리합니다.')

b.fill('같은 값 뒤에 넣는 위치',
       '정렬된 배포 시각 목록 `ts` 에서 시각 `t` **보다 큰 첫 위치**를 구합니다(같은 시각은 모두 왼쪽에 남김). 빈칸을 고르세요.',
       '같은 값들의 오른쪽 끝을 돌려주는 함수입니다.',
       'import bisect\ni = bisect.{0}(ts, t)',
       ['bisect_right', 'bisect_left', 'insort_left', 'heappush'], [0],
       '`bisect_right` 는 t 와 같은 값들 **뒤**의 위치, 곧 t 보다 큰 첫 위치입니다. 그 바로 앞(`i - 1`)이 "t 이하인 마지막"입니다. `bisect_left` 는 같은 값들 앞, `insort_left` 는 넣기, `heappush` 는 힙 넣기입니다.')

if __name__ == '__main__':
    preview(b)
