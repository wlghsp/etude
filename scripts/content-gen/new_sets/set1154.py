import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
from algo_fn import fn
# 세트 1154: 알고리즘 단원 132(정렬과 Top-K) 첫 세트. 객관식 5 + 빈칸 2 + 순서 1 + 실습 2.
# 근거: 2026-12-09 Jiho "진행"(남은 6단원). 명세 docs/specs/spec_algorithm_category.md.
# 샌드박스 linux(python3 3.10). 실습 두 개는 python3 를 짧게 써서 가장 느린 요청 N 개를 뽑고, 여러 키로 정렬한다.
#   값은 setup 마다 무작위이고 기대값은 /var/tmp/.lab_* 에 남긴다(학습자가 root 라 읽을 수 있지만 위협 모델 안이다, 1115 와 같음).
# 겹침: 리눅스 세트의 sort -k·-n·-r 는 셸 정렬이다. 여기서는 정렬 키·안정 정렬·힙을 다루고 풀이에 셸 방법을 함께 적는다.
#   같은 단원 1155(코드 실습)는 숨은 입력으로 채점하는 프로그램이고, 이 세트는 키 고르기와 한 번 쓰는 정렬을 다룬다.


b = SetBuilder(1154, '정렬과 Top-K: 무엇으로 정렬할지 정하고, 다 정렬하지 않고 위 N 개만 뽑기',
               '정렬 키를 여러 개 두는 법, 숫자를 글자로 정렬할 때의 함정, 안정 정렬, 다 정렬하지 않고 힙으로 위 N 개만 뽑는 법과 그 비용을 익힙니다. '
               '실습에서는 접속 로그에서 가장 느렸던 경로를 뽑고, 점수표를 팀·점수·이름 순으로 정렬합니다.',
               'linux', '알고리즘', 132, 50, '🏆',
               [{"title": "Python 문서: Sorting HOW TO", "url": "https://docs.python.org/3/howto/sorting.html"},
                {"title": "Python 문서: heapq", "url": "https://docs.python.org/3/library/heapq.html"}], 1154)
b.use_case = '가장 느린 요청, 가장 큰 파일, 팀별 순위처럼 "위에서 몇 개"를 뽑을 때 정렬 기준을 정확히 세우고 큰 데이터에서도 빠르게 뽑을 수 있어요.'

b.choice('두 가지 기준으로 정렬하기',
         '장애 목록 `incidents` 의 각 항목은 `(severity, started_at, title)` 입니다. **심각도가 높은 것부터**(숫자가 클수록 심각), 같으면 **먼저 시작한 것부터** 보려고 합니다. 알맞은 코드는 무엇일까요?',
         '두 기준의 방향이 서로 다릅니다. 하나만 뒤집으려면 숫자에 무엇을 하면 될까요?',
         ['`sorted(incidents, key=lambda x: (-x[0], x[1]))`', '`sorted(incidents, key=lambda x: (x[0], x[1]), reverse=True)`',
          '`sorted(incidents, key=lambda x: (x[1], -x[0]))`', '`sorted(incidents, key=lambda x: x[0], reverse=True)`'], 0,
         '튜플 키는 앞 값부터 비교합니다. 심각도에 `-` 를 붙이면 큰 것이 앞에 오고 시작 시각은 그대로 오름차순입니다. `reverse=True` 는 두 기준을 모두 뒤집어 늦게 시작한 것이 먼저 오고, '
         '키 순서를 바꾸면 시각이 먼저 기준이 되며, 심각도만 쓰면 같은 심각도 안의 순서가 정해지지 않습니다(안정 정렬이라 원래 순서가 남을 뿐입니다).')

b.choice('숫자가 이상하게 정렬된다',
         '파일 크기를 `["9", "120", "15", "1000"]` 처럼 읽은 문자열 그대로 `sorted()` 했습니다. 결과는 무엇일까요?',
         '문자열은 앞 글자부터 하나씩 비교합니다.',
         ['`["1000", "120", "15", "9"]`', '`["9", "15", "120", "1000"]`', '`["120", "15", "1000", "9"]`', '정렬하지 못하고 오류가 난다'], 0,
         '문자열 비교는 첫 글자 `1` < `9` 라 "1000", "120", "15" 가 "9" 보다 앞에 오고, 그 안에서는 둘째 글자로 비교합니다. 숫자 크기로 정렬하려면 `sorted(xs, key=int)` 처럼 키를 숫자로 바꿉니다. '
         '셸의 `sort` 에 `-n` 을 빼먹었을 때와 같은 실수입니다.')

b.fill('위에서 N 개만 뽑기',
       '응답 시간 수백만 개 중에서 **가장 큰 10개**만 필요합니다. 전체를 정렬하지 않고 뽑는 표준 라이브러리 함수입니다. 빈칸을 고르세요.',
       '"n 개의 가장 큰 것"을 뜻하는 이름입니다.',
       'import heapq\ntop10 = heapq.{0}(10, latencies)',
       ['nlargest', 'nsmallest', 'heappush', 'heapify'], [0],
       '`heapq.nlargest(k, xs)` 는 크기 k 인 힙만 유지하며 한 번 훑어 O(n log k) 로 위 k 개를 돌려줍니다. `nsmallest` 는 가장 작은 것, `heappush` 는 하나 넣기, `heapify` 는 리스트를 힙으로 바꾸기입니다. '
       '`key=` 도 줄 수 있어 `heapq.nlargest(10, rows, key=lambda r: r[1])` 처럼 씁니다.')

b.choice('메모리에 다 못 올리는 로그',
         '로그가 **10억 줄**이라 메모리에 다 올릴 수 없습니다. 가장 느린 요청 **100개**를 뽑으려면 어떻게 하는 것이 맞을까요?',
         '필요한 것은 위 100개뿐입니다. 지금까지 본 것 중 무엇만 기억하면 될까요?',
         ['한 줄씩 읽으며 크기 100 인 최소 힙만 유지한다', '모든 줄을 리스트에 담아 정렬한다', '줄마다 지금까지의 리스트 전체를 정렬한다', '파일을 100번 읽으며 매번 최댓값을 하나씩 뽑는다'], 0,
         '최소 힙에 100개만 두고, 새 값이 힙의 가장 작은 값보다 크면 바꿔 넣습니다(`heapq.heappushpop`). 메모리 O(100), 시간 O(n log 100) 입니다. '
         '전부 담으면 메모리가 모자라고, 줄마다 정렬하면 O(n² log n), 100번 읽으면 O(100n) 이라 디스크를 100번 훑습니다.')

b.choice('안정 정렬을 쓰는 법',
         '파이썬의 `sort` 는 **안정 정렬**입니다(키가 같으면 원래 순서를 지킴). 배포 기록을 **서비스 이름순**으로, 같은 서비스 안에서는 **시각순**으로 놓으려고 두 번 정렬합니다. 어떤 순서로 정렬해야 할까요?',
         '마지막에 한 정렬이 가장 큰 기준이 됩니다.',
         ['시각으로 먼저 정렬하고, 그다음 서비스 이름으로 정렬한다', '서비스 이름으로 먼저 정렬하고, 그다음 시각으로 정렬한다', '어느 순서로 해도 결과가 같다', '안정 정렬로는 두 기준을 맞출 수 없다'], 0,
         '두 번째 정렬(서비스 이름)이 큰 기준이 되고, 같은 서비스 안에서는 첫 번째 정렬(시각) 순서가 그대로 남습니다. 반대로 하면 마지막 정렬인 시각순이 되어 서비스가 섞입니다. '
         '보통은 `key=lambda d: (d.service, d.at)` 처럼 튜플 키 한 번으로 끝내고, 방향이 섞인 복잡한 기준일 때 이 방법을 씁니다.')

b.fill('큰 것부터 정렬하기',
       '디스크 사용량 `(경로, 바이트)` 목록을 바이트가 **큰 것부터** 정렬합니다. 빈칸을 고르세요.',
       '정렬 방향을 뒤집는 인자입니다.',
       'rows.sort(key=lambda r: r[1], {0}=True)',
       ['reverse', 'descending', 'desc', 'order'], [0],
       '`reverse=True` 가 내림차순입니다. 숫자 키라면 `key=lambda r: -r[1]` 도 같습니다. 파이썬의 `sort`·`sorted` 에 `descending`·`desc`·`order` 인자는 없습니다.')

b.order('힙으로 위 K 개 뽑기',
        '값을 하나씩 읽으며 가장 큰 K 개를 유지하는 방법입니다. 한 값을 처리하는 순서로 카드를 놓으세요(처음 K 개는 그냥 힙에 넣었다고 칩니다).',
        '힙의 맨 위(`heap[0]`)는 지금 들고 있는 K 개 중 가장 작은 값입니다.',
        ['더 크면 힙의 가장 작은 값을 새 값으로 바꾼다(아니면 버린다)', '다음 값을 읽는다', '새 값을 힙의 가장 작은 값과 비교한다', '이 값의 처리를 끝내고 다음 값으로 돌아간다'],
        [1, 2, 0, 3],
        '읽고 → 힙의 최솟값(K 개 중 꼴찌)과 비교하고 → 크면 꼴찌를 내보내고 넣고(`heapreplace`), 아니면 버린 뒤 → 다음 값으로 돌아갑니다. 힙 크기는 늘 K 라 한 값에 O(log K) 입니다. '
        '끝나면 힙에 남은 K 개를 정렬해 출력합니다.')

b.choice('가장 큰 값 하나만',
         '로그 100만 줄에서 **가장 큰 응답 시간 하나**만 알면 됩니다. 가장 알맞은 것은 무엇일까요?',
         '하나만 필요하면 순서를 다 정할 필요가 없습니다.',
         ['`max(latencies)` 로 한 번 훑는다 (O(n))', '`sorted(latencies)[-1]` 로 정렬해 맨 끝을 본다', '`heapq.nlargest(1000, latencies)[0]` 를 쓴다', '값마다 나머지 전체와 비교해 가장 큰 것을 찾는다'], 0,
         '`max` 는 한 번 훑어 O(n) 입니다. 정렬은 O(n log n) 이라 더 느리고, 1000개를 뽑을 이유도 없으며, 값마다 전체와 비교하면 O(n²) 입니다. 위 1개는 max, 위 k 개는 힙, 전체 순서가 필요할 때만 정렬합니다.')

fn(b, 'slow_paths', '가장 느렸던 경로 K 개', 'requests, k',
    r'''
요청 기록 `requests` 에 `[경로, 응답 시간]` 이 있습니다. 경로마다 **가장 오래 걸린 시간**을 구한 뒤, 그 시간이 긴 경로부터 `k` 개를 `[경로, 시간]` 으로 반환하세요.

시간이 같으면 경로 이름순이고, 경로가 `k` 개보다 적으면 있는 만큼만 담습니다.
''', r'''
1 ≤ `requests` 의 길이 ≤ 100,000
1 ≤ `k` ≤ 100
''',
    [([['/cart', 120], ['/pay', 900], ['/cart', 450], ['/login', 30], ['/pay', 80]], 2),
     ([['/b', 5], ['/a', 5]], 3)],
    ['- /cart: 120 과 450 중 450\n- /pay: 900 과 80 중 900\n- /login: 30\n\n긴 것부터 두 개는 `["/pay", 900]`, `["/cart", 450]` 입니다.',
     '시간이 `5` 로 같아 이름순으로 `/a`, `/b` 입니다. 경로가 둘뿐이라 둘만 담습니다.'],
    '먼저 딕셔너리에 경로마다 최댓값을 모으고, 그다음 정렬하세요. 정렬 키는 `(-시간, 경로)` 입니다. 시간에만 `-` 를 붙여 방향을 뒤집습니다.',
    r'''
def solution(requests, k):
    worst = {}
    for path, ms in requests:
        worst[path] = max(worst.get(path, 0), ms)
    rows = sorted(worst.items(), key=lambda x: (-x[1], x[0]))
    return [list(row) for row in rows[:k]]
''', r'''
동점 규칙을 정하지 않으면 돌릴 때마다 순서가 달라 보일 수 있다
경로가 아주 많고 k 가 작으면 `heapq.nsmallest(k, …, key=…)` 가 다 정렬하는 것보다 싸다
''',
    gen=r'''
def make(r, n, p, top, k):
    return json.dumps([[[f'/{r.choice(["api", "img", "v1"])}/{r.randint(1, p)}', r.randint(1, top)] for _ in range(n)], k])
def cases():
    r = random.Random(1)
    return ['[[["/a", 1]], 1]'] + [make(r, r.randint(5, 200), r.randint(2, 30), r.choice([6, 40, 9000]), r.randint(1, 8)) for _ in range(9)]
def big(): return make(random.Random(2), 100000, 1500, 9000, 100)
''',
    read='json.loads(s)', show='json.dumps(r)',
    brute=r'''
import json
def solve(x):
    rq, k = json.loads(x)
    left, out = {p for p, _ in rq}, []
    while left and len(out) < k:
        rows = [(m, p) for p, m in rq if p in left]
        m = max(rows)[0]
        p = min(p for t, p in rows if t == m)
        out.append([p, m]); left.discard(p)
    return json.dumps(out)
''')

fn(b, 'score_sheet', '점수표를 팀·점수·이름 순으로', 'rows',
    r'''
점수표 `rows` 에 `[이름, 팀, 점수]` 가 있습니다. **팀 이름순**, 같은 팀이면 **점수가 높은 것부터**, 점수도 같으면 **이름순**으로 정렬해 반환하세요.
''', r'''
0 ≤ `rows` 의 길이 ≤ 100,000
이름은 서로 다름
''',
    [([['kim', 'web', 70], ['lee', 'db', 95], ['park', 'web', 100], ['choi', 'db', 95]],),
     ([['b', 'x', 9], ['a', 'x', 10]],)],
    ['- 팀 이름순이라 db 가 먼저\n- db 의 둘은 95 점으로 같아 이름순으로 choi, lee\n- web 은 점수가 높은 park(100), kim(70)',
     '같은 x 팀에서 10 이 9 보다 크니 a, b 순서입니다.'],
    '기준이 셋이니 키를 튜플로 주면 앞 값부터 차례로 견줍니다. 점수만 내림차순이니 점수에만 `-` 를 붙이세요.',
    r'''
def solution(rows):
    return sorted(rows, key=lambda x: (x[1], -x[2], x[0]))
''', r'''
키 하나에 기준을 모두 담으면 정렬 한 번으로 끝난다. O(N log N)
숫자가 아닌 기준을 거꾸로 하려면 `-` 를 못 붙이니, 안정 정렬을 이용해 덜 중요한 기준부터 여러 번 정렬한다
''',
    gen=r'''
def make(r, n, top):
    return json.dumps([[f'n{i}', r.choice(['infra', 'data', 'app', 'net']), r.randint(0, top)] for i in r.sample(range(3 * n), n)])
def cases():
    r = random.Random(1)
    return ['[]'] + [make(r, r.randint(1, 60), r.choice([3, 12, 100])) for _ in range(9)]
def big(): return make(random.Random(2), 100000, 100)
''',
    read='[json.loads(s)]', show='json.dumps(r)',
    brute=r'''
import json
def solve(x):
    rows = json.loads(x)
    rows.sort(key=lambda x: x[0]); rows.sort(key=lambda x: x[2], reverse=True); rows.sort(key=lambda x: x[1])
    return json.dumps(rows)
''')

if __name__ == '__main__':
    preview(b)
