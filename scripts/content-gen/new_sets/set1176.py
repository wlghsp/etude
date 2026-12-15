import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from algo_lab import Lab, quest
# 세트 1176: 알고리즘 단원 132(정렬과 Top-K) 심화 — 1154·1155·1166 뒤. 객관식 2 + 빈칸 1 + 순서 1 + 코드 편집기 실습 3 (퀴즈 먼저, 실습 뒤).
# 근거: 2026-12-15 Jiho 작업량 늘리기(알고리즘 세트 추가). 명세 docs/specs/spec_algorithm_category.md, 편집기 문제 docs/specs/spec_code_editor_quests.md.
# 샌드박스 linux(python3 3.10). 실습은 algo_lab.Lab 이 숨은 입력·큰 입력으로 채점한다.
# 겹침: 1154 는 튜플 키·숫자 문자열 정렬·nlargest·10억 줄 Top-100(힙)·안정 정렬 두 번(서비스·시각, 둘 다 오름차순)·힙 Top-K 순서,
#   1155 는 slowest·merge_logs(k 개 병합)·rank·top_per_team·sort_versions, 1166 은 running_median·natural_sort·topk_frequent·rank_change,
#   1151 percentile 은 펼친 값 목록에서 백분위 여러 개.
#   여기서는 한 단계 깊게: 뒤집을 수 없는 문자열 키가 섞인 방향(안정 정렬 두 번·cmp_to_key), 퀵셀렉트로 순위 하나만 찾기,
#   k 가 n 에 가까울 때 힙이 손해인 경우, 메모리 밖 정렬(런 만들기 + k-way 병합 전체 흐름), 펼치면 메모리가 터지는 (값, 개수) 분포의 백분위,
#   사용자별 최신 기록(같은 시각은 나중 줄)만 남긴 뒤 Top-K 를 다룬다.
# 큰 입력 실측(2026-12-15, 이 컨테이너 python 3.13, 한도 3초)은 각 Lab 주석.

# 큰 입력 없음(정렬 규칙을 맞히는 문제). 예시만 맞추는 풀이·방향을 통째로 뒤집는 풀이는 숨은 입력에서 실패.
INC = Lab('incident_sort', r'''
import random
def solve(inp):
    rows = [l.rstrip() for l in inp.split('\n') if l.strip()]
    rows.sort(key=lambda l: l.split()[2], reverse=True)
    rows.sort(key=lambda l: (-int(l.split()[0]), l.split()[1]))
    return '\n'.join(rows)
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
''', '2 web 2026-12-14T09:00:00 latency\n3 pay 2026-12-14T08:30:00 error_rate\n2 api 2026-12-14T10:15:00 restart\n'
     '3 pay 2026-12-14T11:00:00 disk full\n2 web 2026-12-14T09:00:00 latency again\n1 db 2026-12-14T12:00:00 slow query\n2 api 2026-12-13T23:45:00 error_rate\n')

# 실측: 바른 풀이 큰 입력 약 0.15초(20만 줄), (값, 개수) 를 값 목록으로 펼치는 풀이는 메모리 512MiB 에서 MemoryError(ulimit -v 524288, 1초 안에 실패)
HIST = Lab('hist_percentile', r'''
import random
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
''', '50 95 99\n120 30\n80 50\n300 4\n120 10\n95 0\n200 4\n1500 2\n', big_limit=3)

# 실측: 바른 풀이 큰 입력 약 0.25초(20만 줄·7만 명), 사용자마다 전체 줄을 다시 훑는 풀이는 timeout 40 에서도 끝나지 않음
LATEST = Lab('latest_top', r'''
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
''', '3\n1700000300 kim 80\n1700000100 lee 95\n1700000200 kim 60\n1700000500 park 70\n1700000400 lee 50\n1700000500 park 90\n1700000050 choi 85\n',
    big_limit=3)

b = SetBuilder(1176, '정렬과 Top-K 심화: 방향이 섞인 정렬, 순위 하나만 찾기, 메모리 밖 정렬, 분포의 백분위',
               '정렬과 Top-K 를 한 단계 깊게 다룹니다. 뒤집을 수 없는 문자열 키가 섞인 정렬, 순위 하나만 필요할 때의 퀵셀렉트, 힙이 오히려 손해인 경우, '
               '메모리에 다 못 올리는 데이터를 나눠 정렬하고 합치는 흐름을 퀴즈로 익히고, 편집기에 파이썬 코드를 써서 장애 목록을 섞인 방향으로 정렬하고, '
               '(지연, 요청 수) 분포에서 정확한 백분위를, 사용자별 최신 점수만 남긴 Top-K 를 구해 숨은 입력과 큰 입력(3초 한도)으로 채점합니다.',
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


def lab(L, title, desc, hint, sol):
    quest(b, chk, L, title, desc, hint, sol)


lab(INC, '심각도·서비스·시각 방향이 섞인 장애 목록',
    '`incident_sort.py` 의 입력은 줄마다 장애 하나 `심각도 서비스 시각 내용` 입니다. 심각도는 정수, 시각은 `2026-12-14T09:00:00` 꼴, 내용에는 공백이 있을 수 있습니다. '
    '줄을 그대로 다음 순서로 정렬해 출력하세요.\n\n'
    '- **심각도 큰 것부터**\n'
    '- 같으면 **서비스 이름순**(문자열 오름차순)\n'
    '- 같으면 **시각이 늦은 것부터**\n'
    '- 셋이 모두 같으면 **입력에 나온 순서** 그대로\n\n'
    '예시 입력의 답은 `3 pay …11:00:00`, `3 pay …08:30:00`, `2 api 2026-12-14…`, `2 api 2026-12-13…`, `2 web … latency`, `2 web … latency again`, `1 db …` 순서입니다(web 두 줄은 셋이 모두 같아 입력 순서).',
    '시각 문자열에는 `-` 를 붙여 뒤집을 수 없습니다. 파이썬 정렬은 안정 정렬이라 **덜 중요한 기준부터** 정렬하면 됩니다: 먼저 시각으로 `reverse=True` 정렬, 그다음 `(-심각도, 서비스)` 키로 정렬하세요. '
    '`reverse=True` 도 같은 키끼리는 원래 순서를 지킵니다. 키 하나에 모두 넣고 `reverse=True` 를 주면 서비스까지 뒤집힙니다.',
    "cat > /root/algo/incident_sort.py <<'EOF'\nimport sys\n\nrows = [l.rstrip() for l in sys.stdin.read().split('\\n') if l.strip()]\n\n"
    "def parts(l):\n    sev, svc, at = l.split()[:3]\n    return int(sev), svc, at\n\n"
    "rows.sort(key=lambda l: parts(l)[2], reverse=True)          # 가장 덜 중요한 기준: 시각 내림차순\n"
    "rows.sort(key=lambda l: (-parts(l)[0], parts(l)[1]))        # 심각도 내림차순, 서비스 오름차순\n"
    "print('\\n'.join(rows))\nEOF\n"
    "python3 /root/algo/incident_sort.py < /root/algo/incident_sort_example.txt\n\n"
    "# 안정 정렬이라 두 번째 정렬에서 키가 같은 줄은 첫 정렬(시각 내림차순) 순서를 그대로 지킨다. 셋이 모두 같으면 입력 순서가 남는다\n"
    "# 시각을 epoch 정수로 바꿔 -epoch 를 키에 넣어도 되고, functools.cmp_to_key 로 비교 함수를 써도 된다(비교마다 함수가 불려 더 느리다)")

lab(HIST, '요청 수가 묶인 지연 분포의 백분위',
    '`hist_percentile.py` 의 입력 첫 줄은 구할 백분위들(정수 1~100, 공백으로 구분), 다음 줄부터 서버들이 모아 보낸 `지연ms 요청수` 입니다. '
    '같은 지연이 여러 줄에 나올 수 있고(서버마다 따로 보냄) 순서는 섞여 있으며, 요청 수는 0 일 수도 있습니다.\n\n'
    '전체 요청 수를 T 라 할 때 백분위 p 의 값은 지연을 작은 것부터 늘어놓았을 때 **`ceil(p × T / 100)` 번째 요청의 지연**입니다. 백분위마다 `p50 80` 꼴로 한 줄씩, 첫 줄 순서대로 출력하세요. '
    'T 가 0 이면 값 자리에 `-` 를 씁니다. 요청 수는 한 줄에 10만까지라 T 는 수백억이 될 수 있습니다.\n\n'
    '예시 입력의 답은 `p50 80`, `p95 300`, `p99 1500` 입니다(T=100. 80ms 가 50건이라 50번째가 80, 300ms 까지 누적 98건, 99번째는 1500).',
    '요청 하나하나를 리스트로 펼치면 수백억 개라 메모리가 모자랍니다. 같은 지연끼리 요청 수를 더한 뒤 **지연만 정렬**하고, 앞에서부터 요청 수를 누적해 처음으로 `ceil(p×T/100)` 이상이 되는 지연을 찾으세요. '
    '올림은 정수로 `(p * T + 99) // 100` 입니다.',
    "cat > /root/algo/hist_percentile.py <<'EOF'\nimport sys\nfrom collections import Counter\n\nlines = [x for x in sys.stdin.read().split('\\n') if x.strip()]\n"
    "ps = [int(p) for p in lines[0].split()]\ncount = Counter()\nfor x in lines[1:]:\n    v, n = x.split()\n    count[int(v)] += int(n)\n"
    "lat = sorted(count)\ntotal = sum(count.values())\n"
    "for p in ps:\n    if total == 0:\n        print(f'p{p} -')\n        continue\n    need = (p * total + 99) // 100\n    acc = 0\n"
    "    for v in lat:\n        acc += count[v]\n        if acc >= need:\n            break\n    print(f'p{p} {v}')\nEOF\n"
    "python3 /root/algo/hist_percentile.py < /root/algo/hist_percentile_example.txt\n\n"
    "# 정렬하는 것은 서로 다른 지연 값(줄 수 이하)뿐이라 요청이 수백억 건이어도 O(줄 수 log 줄 수)\n"
    "# 모니터링 도구의 히스토그램 버킷도 같은 방식이다. 다만 버킷 경계만 알면 그 안의 값은 모르므로 정확한 값 대신 버킷 경계(또는 보간)를 답으로 쓴다")

lab(LATEST, '사용자별 최신 점수로 위 K 명',
    '`latest_top.py` 의 입력 첫 줄은 K, 다음 줄부터 `시각 사용자 점수` 입니다(시각은 정수 초). 기록은 여러 서버에서 늦게 도착해 **시각순이 아닙니다**.\n\n'
    '사용자의 현재 점수는 **시각이 가장 늦은 기록**의 점수이고, 시각까지 같으면 **입력에서 나중 줄**의 점수입니다. 현재 점수가 높은 사용자 K 명을 `사용자 점수` 로 높은 것부터 출력하세요. '
    '점수가 같으면 사용자 이름순이고, 사용자가 K 명보다 적으면 있는 만큼만 출력합니다.\n\n'
    '예시 입력(K=3)의 답은 `park 90`, `choi 85`, `kim 80` 입니다(lee 의 최신 점수는 50, park 은 같은 시각 두 줄 중 나중 줄의 90).',
    '한 번 훑으며 사전에 사용자마다 `(가장 늦은 시각, 점수)` 를 두고, 새 기록의 시각이 **같거나** 늦으면 바꾸세요(`>=` 가 "나중 줄"). 그다음 `heapq.nsmallest(K, 항목들, key=(-점수, 이름))` 으로 뽑습니다. '
    '사용자마다 전체 기록을 다시 훑으면 20만 줄 × 7만 명입니다. 가장 높았던 점수가 아니라 가장 늦은 기록의 점수입니다.',
    "cat > /root/algo/latest_top.py <<'EOF'\nimport sys, heapq\n\nlines = [x for x in sys.stdin.read().split('\\n') if x.strip()]\nk = int(lines[0])\nlatest = {}\n"
    "for x in lines[1:]:\n    t, user, score = x.split()\n    t = int(t)\n    if user not in latest or t >= latest[user][0]:\n        latest[user] = (t, int(score))\n"
    "top = heapq.nsmallest(k, latest.items(), key=lambda it: (-it[1][1], it[0]))\nfor user, (t, score) in top:\n    print(user, score)\nEOF\n"
    "python3 /root/algo/latest_top.py < /root/algo/latest_top_example.txt\n\n"
    "# 한 번 훑기 O(N) + 뽑기 O(사용자 수 log K). >= 라서 같은 시각이면 나중 줄이 이긴다(> 면 먼저 줄이 남는다)\n"
    "# 시각순으로 안정 정렬한 뒤 차례로 덮어써도 같은 결과지만 O(N log N) 이다. 실무에서는 버전 번호나 (시각, 순번) 으로 '나중' 을 정한다")

if __name__ == '__main__':
    preview(b)
