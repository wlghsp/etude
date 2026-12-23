import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from algo_fn import fn
# 세트 1176: 알고리즘 단원 132(정렬과 Top-K) 심화 — 1154·1155·1166 뒤. 객관식 2 + 빈칸 1 + 순서 1 + 코드 편집기 실습 3 (퀴즈 먼저, 실습 뒤).
# 근거: 2026-12-15 Jiho 작업량 늘리기(알고리즘 세트 추가). 명세 docs/specs/spec_algorithm_category.md, 편집기 문제 docs/specs/spec_code_editor_quests.md.
# 샌드박스 linux(python3 3.10). 학습자는 solution 함수만 쓰고, 채점은 algo_fn 이 숨은 테스트·큰 입력으로 돌린다.
# 겹침: 1154 는 튜플 키·숫자 문자열 정렬·nlargest·10억 줄 Top-100(힙)·안정 정렬 두 번(서비스·시각, 둘 다 오름차순)·힙 Top-K 순서,
#   1155 는 slowest·merge_logs(k 개 병합)·rank·top_per_team·sort_versions, 1166 은 running_median·natural_sort·topk_frequent·rank_change,
#   1151 percentile 은 펼친 값 목록에서 백분위 여러 개.
#   여기서는 한 단계 깊게: 뒤집을 수 없는 문자열 키가 섞인 방향(안정 정렬 두 번·cmp_to_key), 퀵셀렉트로 순위 하나만 찾기,
#   k 가 n 에 가까울 때 힙이 손해인 경우, 메모리 밖 정렬(런 만들기 + k-way 병합 전체 흐름), 펼치면 메모리가 터지는 (값, 개수) 분포의 백분위,
#   사용자별 최신 기록(같은 시각은 나중 줄)만 남긴 뒤 Top-K 를 다룬다.
# 큰 입력 실측(2026-12-15, 이 컨테이너 python 3.13, 한도 3초)은 각 Lab 주석.

# 큰 입력 없음(정렬 규칙을 맞히는 문제). 예시만 맞추는 풀이·방향을 통째로 뒤집는 풀이는 숨은 입력에서 실패.


b = SetBuilder(1176, '정렬과 Top-K 심화: 방향이 섞인 정렬, 순위 하나만 찾기, 메모리 밖 정렬, 분포의 백분위',
               '정렬과 Top-K 를 한 단계 깊게 다룹니다. 뒤집을 수 없는 문자열 키가 섞인 정렬, 순위 하나만 필요할 때의 퀵셀렉트, 힙이 오히려 손해인 경우, '
               '메모리에 다 못 올리는 데이터를 나눠 정렬하고 합치는 흐름을 퀴즈로 익히고, 파이썬 solution 함수를 써서 장애 목록을 섞인 방향으로 정렬하고, '
               '(지연, 요청 수) 분포에서 정확한 백분위를, 사용자별 최신 점수만 남긴 Top-K 를 구합니다.',
               'linux', '알고리즘', 132, 67, '🗂️',
               [{"title": "Python 문서: Sorting HOW TO", "url": "https://docs.python.org/3/howto/sorting.html"},
                {"title": "Python 문서: functools.cmp_to_key", "url": "https://docs.python.org/3/library/functools.html#functools.cmp_to_key"}], 1176)
b.advanced = True
b.use_case = '기준 방향이 섞인 목록, 펼치면 메모리가 터지는 분포의 p95, 늦게 도착한 기록이 섞인 최신 상태처럼 정렬이 까다로워지는 실무 데이터를 정확하고 빠르게 다룰 수 있어요.'

b.choice('p95 하나만 필요할 때',
         '응답 시간 **1,000만 개**가 메모리에 있고, 정확한 p95 값 **하나만** 필요합니다. 평균 O(n) 으로 구하는 방법은 무엇일까요?',
         '전체 순서는 필요 없습니다. 기준값으로 나눈 뒤 답이 있는 쪽만 계속 보면 됩니다.',
         ['퀵셀렉트로 그 순위만 찾는다', '`sorted()` 로 정렬한 뒤 95% 위치의 값을 본다', '`heapq.nlargest(500000, xs)` 의 마지막 값을 본다', '평균에 표준편차의 두 배를 더한 값을 쓴다'], 0,
         '`heapq.nlargest(500000, xs)` 는 값은 맞지만 O(n log K) 라 조건(평균 O(n))에 맞지 않습니다. 퀵셀렉트는 기준값으로 작은 쪽·큰 쪽을 나눈 뒤 찾는 순위가 든 쪽만 다시 나눕니다. 평균 n + n/2 + n/4 + … ≈ 2n 번 비교라 O(n) 입니다(기준값을 무작위로 골라 최악 O(n²) 을 피함). '
         '정렬은 O(n log n), 위 50만 개 힙은 O(n log 50만) 이고, 평균+2σ 는 분포가 정규분포일 때의 어림이라 지연처럼 꼬리가 긴 분포에서는 틀립니다. '
         '단, 파이썬에서는 C 로 된 `sorted()` 가 순수 파이썬 퀵셀렉트보다 빠른 경우가 많아, 실제로는 `numpy.partition` 처럼 C 로 된 구현을 씁니다.')

b.choice('위 절반을 뽑을 때',
         '응답 시간 **100만 개**에서 큰 것 **50만 개**를 큰 순서대로 뽑습니다. 가장 알맞은 것은 무엇일까요?',
         '힙이 유리한 것은 K 가 n 보다 훨씬 작을 때입니다.',
         ['`sorted(xs, reverse=True)[:500000]`', '`heapq.nlargest(500000, xs)` 를 그대로 쓴다', '`heapq.nsmallest(500000, xs)` 를 뒤집어 쓴다', '`max()` 를 50만 번 부르며 매번 그 값을 지운다'], 0,
         'K 가 n 의 절반이면 크기 K 인 힙을 유지하는 비용 O(n log K) 가 정렬 O(n log n) 과 거의 같고, 힙 조작이 정렬보다 상수가 커서 더 느립니다. 파이썬 문서도 K 가 크면 `sorted()` 를 쓰라고 합니다. '
         '`nsmallest` 는 작은 쪽 50만 개라 다른 값이고, `max` 를 50만 번 부르면 O(n·K) 로 수천억 번입니다. 위 K 개는 K 가 작으면 힙, n 에 가까우면 정렬, 하나면 `max` 입니다.')

b.fill('비교 함수로 정렬하기',
       '"이 둘 중 무엇이 앞인가" 를 돌려주는 비교 함수 `compare(x, y)` (x 가 앞이면 음수, 뒤면 양수, 같으면 0)가 이미 있습니다. 이것을 `sort` 의 키로 바꾸는 표준 라이브러리 함수입니다. 빈칸을 고르세요.',
       '"비교(cmp) 를 키(key) 로" 바꾼다는 이름입니다.',
       'import functools\nrows.sort(key=functools.{0}(compare))',
       ['cmp_to_key', 'partial', 'total_ordering', 'reduce'], [0],
       '`functools.cmp_to_key` 는 비교 함수를 키 객체로 감싸, 키끼리 비교할 때 `compare` 를 부르게 합니다. 문자열처럼 `-` 를 붙여 뒤집을 수 없는 기준을 내림차순으로 섞을 때 씁니다. '
       '`partial` 은 인자 일부를 미리 채우기, `total_ordering` 은 클래스에 비교 연산자를 채워 주는 데코레이터, `reduce` 는 접기입니다. '
       '키 함수는 원소마다 한 번 계산되지만 비교 함수는 비교마다 불려서 느리므로, 안정 정렬 두 번으로 되는 경우는 그쪽이 더 빠릅니다.')

b.order('메모리보다 큰 로그 정렬하기',
        '50GB 로그를 메모리 4GB 인 서버에서 시각순으로 정렬합니다(외부 정렬). 처음부터 끝까지 순서대로 카드를 놓으세요.',
        '나눠서 정렬해 두고, 각 조각의 맨 앞끼리만 비교하며 합칩니다.',
        ['힙에서 가장 이른 줄을 꺼내 출력하고, 그 줄이 나온 런에서 다음 줄을 읽어 힙에 넣는다', '임시 런 파일을 지운다',
         '입력을 메모리에 들어가는 크기로 잘라 조각마다 정렬해 런 파일로 쓴다', '위 과정을 힙이 빌 때까지 되풀이한다', '런마다 첫 줄을 읽어 (시각, 런 번호) 로 힙에 넣는다'],
        [2, 4, 0, 3, 1],
        '조각(런)마다 정렬해 디스크에 쓰고 → 런마다 첫 줄을 힙에 넣고 → 가장 이른 줄을 꺼내 출력하며 그 런의 다음 줄을 채우고 → 힙이 빌 때까지 되풀이한 뒤 → 임시 파일을 지웁니다. '
        '2GB 씩 자르면 런 25개라 병합 중 메모리에는 런마다 한 줄(과 읽기 버퍼)만 있습니다. 파이썬에서는 `heapq.merge(*파일들)` 이 병합 부분을, 셸에서는 `sort -S 메모리 -T 임시폴더` 가 이 전체를 해 줍니다.')


fn(b, 'incident_sort', '심각도·서비스·시각 방향이 섞인 장애 목록', 'incidents',
    r'''
장애 목록 `incidents` 에 `[심각도, 서비스, 시각, 내용]` 이 들어 있습니다. 시각은 `2026-12-14T09:00:00` 모양의 문자열입니다. 다음 순서로 정렬해 반환하세요.

1. **심각도가 큰 것부터**
2. 같으면 **서비스 이름순**
3. 같으면 **시각이 늦은 것부터**
4. 셋이 모두 같으면 원래 순서 그대로
''', r'''
1 ≤ `incidents` 의 길이 ≤ 400
''',
    [([[2, 'web', '2026-12-14T09:00:00', 'latency'], [3, 'pay', '2026-12-14T08:30:00', 'error_rate'], [3, 'pay', '2026-12-14T11:00:00', 'disk full'], [2, 'api', '2026-12-13T23:45:00', 'restart']],),
     ([[1, 'db', '2026-12-14T09:00:00', 'b'], [1, 'db', '2026-12-14T09:00:00', 'a']],)],
    ['- 심각도 3: 둘 다 pay 라 늦은 시각부터 → 2026-12-14T11:00:00 의 disk full, 2026-12-14T08:30:00 의 error_rate\n- 심각도 2: 서비스 이름순 → api(2026-12-13T23:45:00, restart), web(2026-12-14T09:00:00, latency)',
     '심각도 1, 서비스 db, 시각 2026-12-14T09:00:00 이 모두 같아 원래 순서 b, a 를 지킵니다. 내용의 글자로 정렬하지 않습니다.'],
    '시각 문자열에는 `-` 를 붙여 뒤집을 수 없습니다. 파이썬 정렬은 안정 정렬이라 **덜 중요한 기준부터** 정렬하면 됩니다: 먼저 시각으로 `reverse=True` 정렬, 그다음 `(-심각도, 서비스)` 키로 정렬하세요. `reverse=True` 도 같은 키끼리는 원래 순서를 지킵니다. 키 하나에 모두 넣고 `reverse=True` 를 주면 서비스까지 뒤집힙니다.',
    r'''
def solution(incidents):
    # 정렬은 같은 값끼리 원래 순서를 지키므로, 덜 중요한 기준부터 정렬한다
    rows = sorted(incidents, key=lambda x: x[2], reverse=True)
    rows.sort(key=lambda x: (-x[0], x[1]))
    return rows
''', r'''
안정 정렬이라 두 번째 정렬에서 키가 같은 줄은 첫 정렬(시각 내림차순) 순서를 그대로 지킨다. 셋이 모두 같으면 입력 순서가 남는다
시각을 epoch 정수로 바꿔 -epoch 를 키에 넣어도 되고, functools.cmp_to_key 로 비교 함수를 써도 된다(비교마다 함수가 불려 더 느리다)
''',
    gen=r'''
def gen(r, n, svcs, stamps):
    msgs = ['latency', 'error_rate', 'disk full', 'restart loop', 'cert expiring', 'oom killed']
    return ''.join(f'{r.randint(1, 4)} {r.choice(svcs)} {r.choice(stamps)} {r.choice(msgs)} #{i}\n' for i in range(n))
def cases():
    r = random.Random(11761)
    cs = ['', '2 web 2026-12-14T09:00:00 latency\n',
          '1 a 2026-12-14T09:00:00 x\n1 b 2026-12-14T10:00:00 y\n',
          '3 pay 2026-12-14T09:00:00 alpha\n3 pay 2026-12-14T09:00:00 beta\n3 pay 2026-12-14T09:00:00 gamma\n',
          '3 pay 2026-12-14T09:00:00 zeta\n3 pay 2026-12-14T09:00:00 eta\n2 api 2026-12-13T23:59:59 late\n2 api 2026-12-14T00:00:00 early\n',
          '4 db 2026-12-01T00:00:00 a\n10 db 2026-12-01T00:00:00 b\n4 api 2026-12-02T00:00:00 c\n']
    st = [f'2026-12-{d:02d}T{h:02d}:{m:02d}:00' for d in (13, 14) for h in (0, 9, 23) for m in (0, 30)]
    cs += [gen(r, 30, ['api', 'pay', 'web', 'db'], st[:4]), gen(r, 400, ['api', 'pay', 'web', 'db', 'auth', 'cdn', 'mail'], st)]
    return cs
''',
    read='([[int(x.split(" ", 3)[0]), *(x.rstrip().split(" ", 3) + [""])[1:4]] for x in L if x.strip()],)', show='"\\n".join(" ".join(map(str, x)) for x in r)', big=False,
    brute=r'''
def solve(inp):
    rows = [l.rstrip() for l in inp.split('\n') if l.strip()]
    rows.sort(key=lambda l: l.split()[2], reverse=True)
    rows.sort(key=lambda l: (-int(l.split()[0]), l.split()[1]))
    return '\n'.join(rows)
''')

fn(b, 'hist_percentile', '요청 수가 묶인 지연 분포의 백분위', 'percents, counts',
    r'''
서버들이 지연 시간을 모아 `[지연(ms), 요청 수]` 로 보냈습니다. `counts` 에 순서 없이 들어 있고, 같은 지연이 여러 번 나오기도 합니다.

요청이 모두 T 개일 때 백분위 p 의 값은, 지연을 작은 것부터 늘어놓았을 때 **`ceil(p × T / 100)` 번째 요청의 지연**입니다. `percents` 의 백분위마다 값을 구해 차례로 반환하세요. 요청이 하나도 없으면 모두 `-1` 입니다.
''', r'''
1 ≤ `percents` 의 길이 ≤ 5, 1 ≤ 백분위 ≤ 100
0 ≤ `counts` 의 길이 ≤ 200,000
0 ≤ 요청 수 ≤ 1,000,000
''',
    [([50, 95, 99], [[120, 30], [80, 50], [300, 4], [120, 10], [200, 4], [1500, 2]]),
     ([50], [[10, 0]])],
    ['요청은 모두 100개입니다. 작은 지연부터 쌓아 봅니다.\n\n- 80ms: 50개 → 50번째까지\n- 120ms: 30 + 10 = 40개 → 90번째까지\n- 200ms: 4개 → 94번째까지\n- 300ms: 4개 → 98번째까지\n- 1500ms: 2개 → 100번째까지\n\n50번째는 80, 95번째는 300, 99번째는 1500 입니다.',
     '요청이 0개라 -1 입니다.'],
    '요청 하나하나를 리스트로 펼치면 수백억 개라 메모리가 모자랍니다. 같은 지연끼리 요청 수를 더한 뒤 **지연만 정렬**하고, 앞에서부터 요청 수를 쌓아 처음으로 `ceil(p × T / 100)` 이상이 되는 지연을 찾으세요. 올림은 정수로 `(p * T + 99) // 100` 입니다.',
    r'''
from collections import Counter

def solution(percents, counts):
    count = Counter()
    for ms, n in counts:
        count[ms] += n
    total = sum(count.values())
    answer = []
    for p in percents:
        need = (p * total + 99) // 100  # p × T / 100 을 올림
        value, seen = -1, 0
        for ms in sorted(count):
            seen += count[ms]
            if total and seen >= need:
                value = ms
                break
        answer.append(value)
    return answer
''', r'''
정렬하는 것은 서로 다른 지연 값(줄 수 이하)뿐이라 요청이 수백억 건이어도 O(줄 수 log 줄 수)
모니터링 도구의 히스토그램 버킷도 같은 방식이다. 다만 버킷 경계만 알면 그 안의 값은 모르므로 정확한 값 대신 버킷 경계(또는 보간)를 답으로 쓴다
''',
    gen=r'''
def gen(r, n, vals, hi):
    return ''.join(f'{r.randint(1, vals)} {r.randint(0, hi)}\n' for _ in range(n))
def cases():
    r = random.Random(11763)
    cs = ['50 95\n', '50 99\n120 0\n80 0\n', '1 50 100\n700 1\n', '50\n100 1\n200 1\n', '50\n100 2\n200 2\n',
          '95 99\n10 90\n20 5\n30 4\n40 1\n', '25 75\n5 1\n5 1\n3 2\n9 4\n', '1 100\n300 3\n100 0\n200 0\n50 0\n']
    cs += ['50 90 95 99\n' + gen(r, 40, 30, 5), '1 50 95 99 100\n' + gen(r, 3000, 2000, 10 ** 6)]
    return cs
def big():
    r = random.Random(11764)
    rows = []
    for _ in range(200000):
        v = int(r.lognormvariate(5, 1)) + 1
        rows.append(f'{v} {r.randint(0, 100000)}\n')
    return '50 90 95 99 100\n' + ''.join(rows)
''',
    read='(I(L[0].split()), [I(x.split()) for x in L[1:] if x.strip()])', show='"\\n".join(f"p{p} " + (str(v) if v >= 0 else "-") for p, v in zip(a[0], r))',
    brute=r'''
def solve(inp):
    ls = [x for x in inp.split('\n') if x.strip()]
    ps = [int(p) for p in ls[0].split()]
    c = {}
    for x in ls[1:]:
        v, n = x.split()
        c[int(v)] = c.get(int(v), 0) + int(n)
    keys = sorted(c)
    total = sum(c.values())
    out = []
    for p in ps:
        if total == 0:
            out.append(f'p{p} -'); continue
        need = (p * total + 99) // 100
        acc = 0
        for k in keys:
            acc += c[k]
            if acc >= need: break
        out.append(f'p{p} {k}')
    return '\n'.join(out)
''')

fn(b, 'latest_top', '사용자별 최신 점수로 위 K 명', 'k, records',
    r'''
점수 기록 `records` 에 `[시각, 사용자, 점수]` 가 들어 있습니다. 여러 서버에서 늦게 도착해 **시각순이 아닙니다**.

사용자의 현재 점수는 **시각이 가장 늦은 기록**의 점수입니다. 시각까지 같으면 목록에서 뒤에 있는 기록을 씁니다. 현재 점수가 높은 사용자 `k` 명을 `[사용자, 점수]` 로 묶어 높은 것부터 반환하세요. 점수가 같으면 이름순이고, 사용자가 `k` 명보다 적으면 있는 만큼만 담습니다.
''', r'''
1 ≤ `k`
0 ≤ `records` 의 길이 ≤ 200,000
''',
    [(2, [[300, 'kim', 80], [100, 'lee', 95], [200, 'kim', 60], [500, 'park', 70], [400, 'lee', 50], [500, 'park', 90]]),
     (5, [[1, 'a', 3]])],
    ['- kim: 200 보다 300 이 늦음 → 80\n- lee: 400 의 50. 예전의 95 가 아닙니다\n- park: 둘 다 500 이라 뒤에 있는 90\n\n높은 순서로 park 90, kim 80 입니다.',
     '한 명뿐이라 a, 3 하나만 담습니다.'],
    '한 번 훑으며 딕셔너리에 사용자마다 `(가장 늦은 시각, 점수)` 를 두고, 새 기록의 시각이 **같거나** 늦으면 바꾸세요. 그다음 `heapq.nsmallest(k, 항목들, key=(-점수, 이름))` 으로 뽑습니다. 사용자마다 전체 기록을 다시 훑으면 20만 × 7만 번입니다.',
    r'''
import heapq

def solution(k, records):
    latest = {}                         # 사용자 -> (시각, 점수)
    for t, user, score in records:
        if user not in latest or t >= latest[user][0]:
            latest[user] = (t, score)
    now = [[user, score] for user, (_, score) in latest.items()]
    return heapq.nsmallest(k, now, key=lambda x: (-x[1], x[0]))
''', r'''
한 번 훑기 O(N) + 뽑기 O(사용자 수 log K). >= 라서 같은 시각이면 나중 줄이 이긴다(> 면 먼저 줄이 남는다)
시각순으로 안정 정렬한 뒤 차례로 덮어써도 같은 결과지만 O(N log N) 이다. 실무에서는 버전 번호나 (시각, 순번) 으로 '나중' 을 정한다
''',
    gen=r'''
import random, heapq
def gen(r, n, users, k, span):
    names = [f'u{i:05d}' for i in range(users)]
    base = 1765700000
    return f'{k}\n' + ''.join(f'{base + r.randint(0, span)} {r.choice(names)} {r.randint(0, 10 ** 6)}\n' for _ in range(n))
def cases():
    r = random.Random(11765)
    cs = ['3\n', '1\n100 kim 5\n', '5\n100 kim 5\n200 lee 7\n',
          '2\n100 kim 90\n200 kim 10\n150 lee 50\n',
          '2\n300 kim 10\n300 kim 70\n300 lee 70\n',
          '1\n500 a 9\n100 a 1\n300 b 9\n',
          '3\n10 c 5\n10 b 5\n10 a 5\n10 d 5\n']
    cs += [gen(r, 40, 8, 3, 20), gen(r, 5000, 600, 15, 3000)]
    return cs
def big():
    return gen(random.Random(11766), 200000, 70000, 20, 86400)
''',
    read='(int(t[0]), [[int(x.split()[0]), x.split()[1], int(x.split()[2])] for x in L[1:] if x.strip()])', show='"\\n".join(" ".join(map(str, x)) for x in r)',
    brute=r'''
import random, heapq
def solve(inp):
    ls = [x for x in inp.split('\n') if x.strip()]
    k = int(ls[0])
    best = {}
    for x in ls[1:]:
        t, u, s = x.split()
        t = int(t)
        if u not in best or t >= best[u][0]:
            best[u] = (t, int(s))
    top = heapq.nsmallest(k, best.items(), key=lambda it: (-it[1][1], it[0]))
    return '\n'.join(f'{u} {v[1]}' for u, v in top)
''')

if __name__ == '__main__':
    preview(b)
