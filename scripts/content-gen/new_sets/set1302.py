import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from algo_lab import Lab, quest
# 세트 1302: 알고리즘 단원 132(정렬과 Top-K) 응용 — display_order 68(1192 심화와 같은 값, id 순으로 그 뒤). 객관식 2 + 빈칸 1 + 순서 1 + 코드 편집기 실습 3 (퀴즈 먼저, 실습 뒤).
# 근거: 2026-12-15 Jiho 작업량 늘리기(알고리즘 세트 추가, 5묶음 1300~1307). 명세 docs/specs/spec_algorithm_category.md, 편집기 문제 docs/specs/spec_code_editor_quests.md.
# 샌드박스 linux(python3 3.10). 실습은 algo_lab.Lab 이 숨은 입력·큰 입력으로 채점한다. b.advanced = False.
# 겹침: 1154 는 튜플 키·nlargest·안정 정렬·힙 Top-K, 1155 는 slowest·merge_logs·rank·top_per_team·sort_versions, 1166 은 running_median·natural_sort·topk_frequent·rank_change,
#   1176 은 p95 고르기(quickselect)·cmp_to_key·외부 정렬 순서·incident_sort·hist_percentile·latest_top, 1184 는 ticket_queue(지연 삭제)·alert_digest·mixed_time_sort(장식-정렬-해제)·backup_split,
#   1192 는 late_events·rollout_batches·pareto_configs.
#   여기서는 퀴즈로 key 함수가 불리는 횟수(원소마다 한 번), 서버마다 Top-K 만 받아 합치면 틀리는 경우, 병합 정렬로 역전 쌍 세기, 값 범위가 작을 때의 개수 세기 정렬을,
#   실습으로 두 목록을 각각 정렬해 1:1 짝짓기(차이 합 최소), 정렬된 자리로 가는 순환을 따라 최소 교환 횟수, 가중 중앙값으로 비용 합이 가장 작은 위치를 다룬다.
#   다른 단원과도 겹치지 않는다: 1186 vm_pack 은 한 목록 안에서 둘씩 묶는 투 포인터, 1197 restore_order 는 처리 순서 탐욕, 1166 running_median 은 가중치 없는 흐르는 중앙값.
#   1184 mixed_time_sort 가 장식-정렬-해제를 실습으로 했으므로 여기 퀴즈는 "key 가 몇 번 불리나" 라는 비용 질문만 묻는다.
# 큰 입력 실측(2026-12-15, etude-linux·docker --cpus=1·python 3.10, 한도 3초)은 각 Lab 주석.

PAIR = Lab('disk_match', r'''
import random
def solve(inp):
    v, d = [], []
    for x in inp.split('\n'):
        if not x.strip(): continue
        k, s = x.split()
        (v if k == 'v' else d).append(int(s))
    assert len(v) == len(d)
    v.sort(); d.sort()
    return str(sum(abs(a - b) for a, b in zip(v, d)))
def gen(r, n, hi):
    rows = [f'v {r.randint(1, hi)}' for _ in range(n)] + [f'd {r.randint(1, hi)}' for _ in range(n)]
    r.shuffle(rows)
    return ''.join(x + '\n' for x in rows)
def cases():
    r = random.Random(13021)
    cs = ['', 'v 500\nd 500\n', 'd 100\nv 300\n', 'v 20\nv 10\nd 15\nd 30\n', 'v 50\nv 50\nd 40\nd 60\n',
          'v 1\nv 2\nv 3\nd 3\nd 2\nd 1\n', 'v 100\nd 1\nv 2\nd 99\n']
    cs += [gen(r, 6, 20), gen(r, 40, 1000), gen(r, 3000, 10 ** 6)]
    for c in cs:
        ls = [x.split() for x in c.split('\n') if x.strip()]
        assert all(len(t) == 2 and t[0] in 'vd' and int(t[1]) >= 1 for t in ls)
        assert sum(t[0] == 'v' for t in ls) == sum(t[0] == 'd' for t in ls)
    return cs
''', 'v 500\nd 480\nv 120\nd 1000\nv 256\nd 128\nv 1000\nd 250\n')

# 실측: 바른 풀이 큰 입력 0.44초, 자리마다 list.index 로 와야 할 값을 찾아 바꾸는 풀이는 timeout 30
SWAP = Lab('slot_swaps', r'''
import random
def solve(inp):
    a = [int(x) for x in inp.split('\n') if x.strip()]
    assert len(set(a)) == len(a)
    pos = {v: i for i, v in enumerate(sorted(a))}
    seen = [False] * len(a)
    sw = 0
    for i in range(len(a)):
        j, ln = i, 0
        while not seen[j]:
            seen[j] = True
            j = pos[a[j]]
            ln += 1
        if ln: sw += ln - 1
    return str(sw)
def gen(r, n):
    return ''.join(f'{x}\n' for x in r.sample(range(1, 10 ** 9), n))
def cases():
    r = random.Random(13023)
    cs = ['', '77\n', '5\n9\n', '9\n5\n', '2\n1\n4\n3\n', '3\n1\n2\n', '10\n20\n30\n40\n', '50\n40\n30\n20\n10\n', '1000\n7\n300\n42\n5\n']
    cs += [gen(r, 8), gen(r, 60), gen(r, 5000)]
    return cs
def big():
    return gen(random.Random(13024), 200000)
''', '40\n10\n30\n20\n50\n', big_limit=3)

# 실측: 바른 풀이 큰 입력 0.41초, 랙 위치마다 비용 합을 다시 구하는 풀이는 timeout 30
SPOT = Lab('cache_spot', r'''
import random
def solve(inp):
    rs = []
    for x in inp.split('\n'):
        if not x.strip(): continue
        _, p, w = x.split()
        rs.append((int(p), int(w)))
    if not rs: return ''
    rs.sort()
    tot, c = sum(w for _, w in rs), 0
    for p, w in rs:
        c += w
        if 2 * c >= tot:
            at = p
            break
    return f'{at} {sum(w * abs(p - at) for p, w in rs)}'
def gen(r, n, hi, wmax):
    return ''.join(f'rack{i:05d} {r.randint(0, hi)} {r.randint(1, wmax)}\n' for i in r.sample(range(n * 2), n))
def cases():
    r = random.Random(13025)
    cs = ['', 'r1 70 3\n', 'r1 10 1\nr2 20 1\n', 'r2 20 1\nr1 10 1\n', 'a 0 5\nb 10 1\nc 20 1\nd 30 3\n',
          'a 0 1\nb 1 1\nc 1000 50\n', 'a 5 2\nb 5 3\nc 9 4\n', 'x 300 1\ny 100 1\nz 200 1\nw 400 1\n', 'a 0 9\nb 100 1\nc 200 1\nd 300 1\n']
    cs += [gen(r, 7, 50, 5), gen(r, 80, 1000, 100), gen(r, 4000, 10 ** 6, 1000)]
    for c in cs:
        for x in c.split('\n'):
            if x.strip():
                _, p, w = x.split()
                assert int(p) >= 0 and int(w) >= 1
    return cs
def big():
    return gen(random.Random(13026), 200000, 10 ** 6, 1000)
''', 'db1 5 4\nweb4 100 1\nweb1 0 2\nweb3 4 1\nweb2 3 1\n', big_limit=3)

b = SetBuilder(1302, '정렬과 Top-K 응용: 키 계산 비용, 나눠 센 순위, 디스크 짝짓기, 슬롯 맞바꾸기, 캐시 자리 고르기',
               '정렬을 한 단계 응용합니다. key 함수가 몇 번 불리는지, 서버마다 센 상위 목록을 합칠 때 생기는 오류, 병합하면서 순서가 뒤바뀐 쌍을 세는 법, 값 범위가 작을 때 비교 없이 정렬하는 법을 퀴즈로 익히고, '
               '편집기에 파이썬 코드를 써서 기존 볼륨과 새 디스크를 크기 차이가 가장 적게 짝짓기, 랙 슬롯의 서버를 시리얼 순으로 맞추는 최소 맞바꾸기 횟수, '
               '요청 수를 고려해 캐시 서버를 둘 가장 좋은 랙 위치를 구하고 숨은 입력과 큰 입력(3초 한도)으로 채점합니다.',
               'linux', '알고리즘', 132, 68, '🧮',
               [{"title": "Python 문서: Sorting HOW TO", "url": "https://docs.python.org/3/howto/sorting.html"},
                {"title": "Python 문서: collections.Counter", "url": "https://docs.python.org/3/library/collections.html#collections.Counter"}], 1302)
b.advanced = False
b.use_case = '정렬이 왜 맞는 답을 주는지(짝짓기·제자리 찾기·가운데 고르기)를 알고, 비싼 키나 여러 서버에 나뉜 집계에서도 순위를 틀리지 않게 낼 수 있어요.'

b.choice('key 함수는 몇 번 불리나',
         '파일 10만 개를 크기순으로 정렬하려고 `sorted(paths, key=os.path.getsize)` 를 씁니다. 크기를 묻는 `getsize`(파일마다 디스크 조회)는 **모두 몇 번** 불릴까요? 정렬의 비교 횟수는 약 170만 번입니다.',
         'key 는 비교할 때 쓰는 값이지, 비교할 때마다 새로 계산하는 값은 아닙니다.',
         ['10만 번, 파일마다 한 번', '약 340만 번, 비교마다 양쪽 하나씩', '약 170만 번, 비교 한 번에 한 번씩', '크기가 서로 다른 파일 수만큼만 부른다'], 0,
         '`sorted` 는 원소마다 key 를 **한 번** 계산해 (키, 원소) 로 들고 있다가 비교에는 저장한 키를 씁니다. 그래서 `getsize` 는 10만 번입니다. '
         '`functools.cmp_to_key` 로 비교 함수를 주면 그 함수는 비교마다(약 170만 번) 불리므로, 비교 함수 안에서 `getsize` 를 부르면 340만 번 디스크를 봅니다. '
         '값이 같은지는 계산해 봐야 알므로 "다른 크기 수만큼만" 부를 방법은 없습니다. 키 계산이 비싸면 key 로 넘기는 것만으로 한 번씩만 계산됩니다.')

b.choice('서버마다 센 상위 10개를 합치면',
         '웹 서버 20대가 각자 URL 별 요청 수를 셉니다. 전체에서 가장 많이 불린 URL 10개를 구하려고 **서버마다 자기 상위 10개만** 받아 같은 URL 끼리 더한 뒤 상위 10개를 골랐습니다. 무엇이 문제일까요?',
         '어떤 URL 이 모든 서버에서 11위였다면?',
         ['서버마다 10위 밖으로 잘린 횟수가 빠진다', '문제없다, 전체 상위 10개는 어느 서버든 상위 10개 안에 든다', '더하기 전에 서버 목록을 각각 횟수순으로 다시 정렬해야 한다', '받은 200개에서 고를 때 힙을 쓰지 않으면 순서가 틀린다'], 0,
         '예를 들어 `/a` 가 모든 서버에서 11위로 30번씩이면 전체 600번이지만 어느 서버의 상위 10개에도 없어 빠집니다. 각 서버 1위가 그 서버에서만 100번인 URL 이면 전체 1위는 `/a` 인데도 그렇습니다. '
         '맞게 하려면 서버마다 **전체 개수**를 보내 합친 뒤 고르거나(`Counter` 끼리 더하기), URL 해시로 서버를 나눠 한 URL 이 한 서버에서만 세지게 해야 합니다(그러면 서버별 상위 10개를 합쳐도 맞음). '
         '받은 목록을 다시 정렬하거나 힙을 쓰는 것은 빠진 개수를 되살리지 못합니다.')

b.fill('뒤바뀐 쌍을 세며 병합하기',
       '두 모니터링 도구가 매긴 서버 순서가 얼마나 다른지 보려고, 한쪽 순서를 기준으로 번호를 매긴 목록에서 **앞이 뒤보다 큰 쌍**(역전) 수를 병합 정렬로 셉니다. '
       '정렬된 `left`, `right` 를 합치다가 오른쪽 값이 먼저 내려갈 때 더할 값을 고르세요.',
       '`left[i] > right[j]` 이면 `left` 에서 아직 안 내려간 값은 모두 `right[j]` 보다 큽니다.',
       'while i < len(left) and j < len(right):\n    if left[i] <= right[j]:\n        out.append(left[i]); i += 1\n    else:\n        out.append(right[j]); j += 1\n        inv += {0}',
       ['len(right) - j', 'len(left) - i', 'i', '1'], [1],
       '`left` 는 정렬돼 있어 `left[i]` 가 `right[j]` 보다 크면 `left[i:]` 전부, 곧 `len(left) - i` 개가 `right[j]` 보다 크고 원래 목록에서 앞에 있었습니다. 이 쌍들을 한 번에 더합니다. '
       '`1` 은 `left[i]` 하나만 세어 모자라고, `i` 는 이미 내려간 작은 값의 수, `len(right) - j` 는 오른쪽끼리라 역전과 상관없습니다. `<=` 라 같은 값은 역전이 아닙니다. '
       '전체 O(N log N) 이라 모든 쌍을 보는 O(N²) 보다 빠르고, 이 수가 두 순위의 "켄달 거리" 입니다.')

b.order('값 범위가 작을 때 개수로 정렬하기',
        '응답 시간(0 ~ 9999 ms 정수) 1억 개를 정렬해 내보냅니다. 값의 종류가 1만 가지뿐이라 비교 정렬 대신 **개수를 세어** 정렬합니다. 순서대로 카드를 놓으세요.',
        '칸을 먼저 마련하고, 세고, 작은 칸부터 풉니다.',
        ['값을 하나씩 읽으며 그 값의 칸을 1 늘린다', '작은 값의 칸부터 센 개수만큼 그 값을 내보낸다', '값의 범위(가장 작은 값·가장 큰 값)를 정한다', '범위 크기만큼 0 으로 채운 개수 배열을 만든다'],
        [2, 3, 0, 1],
        '범위를 정하고(여기서는 0 ~ 9999) → 1만 칸 배열을 0 으로 만들고 → 한 번 훑으며 세고 → 작은 칸부터 개수만큼 내보냅니다. 시간은 O(N + 범위), 메모리는 범위만큼이라 1억 개를 한꺼번에 리스트로 올리지 않아도 됩니다. '
        '비교 정렬은 O(N log N) 보다 빨라질 수 없지만 이 방법은 비교를 하지 않아 그 한계 밖입니다. 범위가 크면(64비트 ID) 칸이 너무 많아 쓸 수 없습니다.')


def lab(L, title, desc, hint, sol):
    quest(b, chk, L, title, desc, hint, sol)


lab(PAIR, '교체 디스크를 기존 볼륨에 하나씩 배정',
    '`disk_match.py` 의 입력은 줄마다 `v 크기`(기존 볼륨) 또는 `d 크기`(새 디스크)이고 순서는 섞여 있습니다(크기는 GB, 1 이상 정수). 볼륨과 디스크의 수는 같습니다.\n\n'
    '볼륨마다 디스크를 **하나씩**(한 디스크는 한 볼륨에만) 배정할 때, 짝마다 `|볼륨 크기 - 디스크 크기|` 를 더한 값의 **최솟값**을 출력하세요. 줄이 없으면 `0` 입니다.\n\n'
    '예시 입력의 답은 `34` 입니다(120↔128, 256↔250, 500↔480, 1000↔1000 이면 8+6+20+0).',
    '볼륨마다 "남은 디스크 중 가장 가까운 것" 을 고르면 먼저 고른 볼륨이 다른 볼륨에 꼭 맞을 디스크를 가져갈 수 있습니다(볼륨 20·10, 디스크 15·30). '
    '두 목록을 **각각 크기순으로 정렬**해 같은 순번끼리 짝지으면 최소입니다. 엇갈린 두 짝(작은 볼륨↔큰 디스크, 큰 볼륨↔작은 디스크)은 서로 바꿔도 합이 늘지 않기 때문입니다.',
    "cat > /root/algo/disk_match.py <<'EOF'\nimport sys\n\nvols, disks = [], []\nfor line in sys.stdin.read().split('\\n'):\n    if not line.strip():\n        continue\n    kind, size = line.split()\n"
    "    if kind == 'v':\n        vols.append(int(size))\n    else:\n        disks.append(int(size))\n"
    "vols.sort()\ndisks.sort()\nprint(sum(abs(a - b) for a, b in zip(vols, disks)))\nEOF\n"
    "python3 /root/algo/disk_match.py < /root/algo/disk_match_example.txt\n\n"
    "# 정렬 두 번 O(N log N). 엇갈린 짝을 풀어 바꿔도 합이 늘지 않으므로(교환 논증) 순번끼리 짝짓는 것이 최소다\n"
    "# 차이의 '가장 큰 값' 을 줄이는 문제도 같은 짝짓기가 답이다. 개수가 다르면(디스크가 더 많으면) 이 방법만으로는 안 되고 DP 가 필요하다")

lab(SWAP, '랙 슬롯의 서버를 시리얼 순으로 맞바꾸기',
    '`slot_swaps.py` 의 입력은 랙 슬롯 순서대로 꽂힌 서버의 시리얼 번호(정수, 서로 다름)입니다. 서버 **두 대의 자리를 맞바꾸는** 작업만으로(이웃 슬롯이 아니어도 됨) '
    '시리얼이 작은 것부터 슬롯 순서대로 놓이게 하려 합니다. 필요한 **최소 맞바꾸기 횟수**를 출력하세요. 줄이 없으면 `0` 입니다.\n\n'
    '예시 입력의 답은 `2` 입니다(40·10·20 이 서로 자리를 돌려 가지고 있어 두 번, 30·50 은 제자리).',
    '정렬해서 시리얼마다 **가야 할 슬롯**을 사전으로 구하세요. 슬롯 i 의 서버가 가야 할 슬롯으로, 거기 있는 서버가 가야 할 슬롯으로 따라가면 처음 슬롯으로 돌아오는 고리가 생깁니다. '
    '길이 L 인 고리는 L - 1 번이면 제자리가 됩니다. 제자리가 아닌 슬롯 수나 이웃끼리 바꾸는 횟수는 답이 아닙니다. 자리마다 `index` 로 와야 할 서버를 찾으면 20만 대에서 시간이 모자랍니다.',
    "cat > /root/algo/slot_swaps.py <<'EOF'\nimport sys\n\na = [int(x) for x in sys.stdin.read().split('\\n') if x.strip()]\ntarget = {v: i for i, v in enumerate(sorted(a))}   # 시리얼 -> 가야 할 슬롯\n"
    "seen = [False] * len(a)\nswaps = 0\nfor i in range(len(a)):\n    if seen[i]:\n        continue\n    j, length = i, 0\n    while not seen[j]:          # 고리를 한 바퀴 따라간다\n        seen[j] = True\n        j = target[a[j]]\n        length += 1\n    swaps += length - 1\nprint(swaps)\nEOF\n"
    "python3 /root/algo/slot_swaps.py < /root/algo/slot_swaps_example.txt\n\n"
    "# 정렬 O(N log N) + 고리 따라가기 O(N). 맞바꾸기 한 번은 고리 하나를 둘로 쪼갤 뿐이라 L - 1 번보다 줄일 수 없다\n"
    "# 이웃끼리만 바꿀 수 있다면 답은 역전 쌍 수(병합 정렬로 센다)로 달라진다")

lab(SPOT, '캐시 서버를 둘 랙 위치',
    '`cache_spot.py` 의 입력은 줄마다 `랙이름 위치 요청수` 입니다. 위치는 통로를 따라 잰 거리(m, 0 이상 정수, 여러 랙이 같은 위치일 수 있음), 요청수는 1 이상 정수입니다.\n\n'
    '캐시 서버를 **어느 한 랙의 위치**에 두면 비용은 랙마다 `요청수 × |랙 위치 - 캐시 위치|` 를 더한 값입니다. 비용이 가장 작은 위치(같으면 **가장 작은 위치**)와 그 비용을 `위치 비용` 으로 출력하세요. 줄이 없으면 아무것도 출력하지 않습니다.\n\n'
    '예시 입력의 답은 `5 108` 입니다(요청 합 9 의 절반을 처음 넘기는 곳이 5, 가중 평균 14 근처는 비용이 더 큼).',
    '위치순으로 정렬하고 앞에서부터 요청수를 더해 가다가 **누적이 전체의 절반 이상**이 되는 첫 위치를 고르세요(가중 중앙값). 거기서 오른쪽으로 옮기면 왼쪽 요청이 더 많아 비용이 늘고, 왼쪽으로 옮기면 반대입니다. '
    '가중 평균은 멀리 떨어진 랙 하나에 끌려가 답이 아닙니다. 위치마다 비용 합을 새로 구하면 20만 × 20만입니다.',
    "cat > /root/algo/cache_spot.py <<'EOF'\nimport sys\n\nracks = []\nfor line in sys.stdin.read().split('\\n'):\n    if not line.strip():\n        continue\n    _, pos, w = line.split()\n    racks.append((int(pos), int(w)))\n"
    "if racks:\n    racks.sort()\n    total = sum(w for _, w in racks)\n    acc = 0\n    for pos, w in racks:\n        acc += w\n        if acc * 2 >= total:      # 왼쪽(포함) 요청이 절반 이상이 되는 첫 위치\n            best = pos\n            break\n"
    "    print(best, sum(w * abs(p - best) for p, w in racks))\nEOF\n"
    "python3 /root/algo/cache_spot.py < /root/algo/cache_spot_example.txt\n\n"
    "# 정렬 O(N log N) + 훑기 O(N). 위치를 오른쪽으로 1m 옮길 때 비용 변화는 (왼쪽 요청 합 - 오른쪽 요청 합) 이라, 그 값이 처음 0 이상이 되는 곳이 최소다\n"
    "# 절반과 딱 같으면 그 위치부터 다음 위치까지 비용이 같아 가장 작은 위치를 고른다. 거리의 제곱을 더하는 비용이면 답이 가중 평균으로 바뀐다")

if __name__ == '__main__':
    preview(b)
