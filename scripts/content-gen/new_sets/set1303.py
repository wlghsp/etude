import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from algo_lab import Lab, quest
# 세트 1303: 알고리즘 단원 133(이진 탐색) 응용 — display_order 88(1193 심화와 같은 값, id 순으로 그 뒤). 객관식 2 + 빈칸 1 + 순서 1 + 코드 편집기 실습 3 (퀴즈 먼저, 실습 뒤).
# 근거: 2026-12-15 Jiho 작업량 늘리기(알고리즘 세트 추가, 5묶음 1300~1307). 명세 docs/specs/spec_algorithm_category.md, 편집기 문제 docs/specs/spec_code_editor_quests.md.
# 샌드박스 linux(python3 3.10). 실습은 algo_lab.Lab 이 숨은 입력·큰 입력으로 채점한다. b.advanced = False.
# 겹침: 1156 은 이진 탐색 조건·bisect_left·같은 값 세기·처음 깨진 빌드, 1157 은 range_count·min_capacity·ip_owner·last_release·bisect_right,
#   1171 은 min_rate·tier_bill·ring_log·fair_cap, 1177 은 실수 답·값으로 K 번째·fill_level·kth_latency·window_overlap,
#   1185 는 snapshot_get·cache_size·log_slice·version_policy, 1193 은 free_uid·replica_spread·cheapest_type(정렬 + 앞쪽 최솟값 + bisect).
#   기존 세트는 "정렬된 목록에서 찾기" 와 "답을 이진 탐색(판정 함수)" 이 대부분이다. 여기서는 그 둘이 아닌 쓰임 세 가지를 다룬다:
#   (1) 계속 커지는 가장 긴 부분열의 길이(끝값 목록을 bisect 로 고쳐 가며 O(N log N), 퀴즈 2 + 실습),
#   (2) 바뀌는 정렬 목록 — 작업마다 남은 메모리가 넉넉한 가장 작은 서버를 bisect 로 찾고 pop·insort 로 고치는 best fit 배치(퀴즈·순서 + 실습),
#   (3) 정렬돼 있지 않은 시계열을 누적 최댓값으로 단조롭게 만든 뒤 bisect 로 "처음 x 이상이 된 시각" 찾기(빈칸 + 실습).
#   1193 cheapest_type 은 값(가격)으로 정렬한 뒤 앞쪽 최솟값을 두지만, 여기 first_reach 는 정렬하지 않고 시각 순서를 그대로 둔 채 누적 최댓값의 단조성만 쓴다.
#   1184 backup_split 은 가장 덜 실린 서버(힙, worst fit), 여기 mem_place 는 넉넉한 서버 중 가장 빠듯한 서버(정렬 목록 + bisect, best fit)다.
# 큰 입력 실측(2026-12-15, etude-linux·docker --cpus=1·python 3.10, 한도 3초)은 각 Lab 주석.

# 실측: 바른 풀이 큰 입력 0.15초, 기록마다 앞의 모든 기록을 보는 O(N²) 풀이는 timeout 30
LIS = Lab('no_rollback', r'''
import random, bisect
def solve(inp):
    tails = []
    for x in inp.split('\n'):
        if not x.strip(): continue
        v = int(x)
        i = bisect.bisect_left(tails, v)
        if i == len(tails): tails.append(v)
        else: tails[i] = v
    return str(len(tails))
def cases():
    r = random.Random(13031)
    cs = ['', '7\n', '5\n5\n5\n', '1\n2\n3\n4\n', '9\n7\n5\n3\n', '3\n4\n1\n5\n2\n', '10\n20\n10\n30\n20\n40\n', '2\n9\n3\n4\n5\n1\n6\n']
    cs += [''.join(f'{r.randint(1, 10)}\n' for _ in range(15)), ''.join(f'{r.randint(1, 200)}\n' for _ in range(100)),
           ''.join(f'{i // 3 + r.randint(1, 40)}\n' for i in range(3000))]
    for c in cs:
        assert all(int(x) >= 1 for x in c.split('\n') if x.strip())
    return cs
def big():
    r = random.Random(13032)
    return ''.join(f'{r.randint(1, 10 ** 6)}\n' for _ in range(200000))
''', '105\n101\n108\n103\n104\n110\n102\n112\n', big_limit=3)

# 실측: 바른 풀이 큰 입력 0.37초, 작업마다 서버 전체를 훑어 고르는 풀이는 timeout 30, 작업마다 목록을 다시 sort 하는 풀이는 28초
PLACE = Lab('mem_place', r'''
import random, bisect
def solve(inp):
    ls = inp.split('\n')
    k = ls.index('---')
    srv = sorted((int(f), n) for n, f in (x.split() for x in ls[:k] if x.strip()))
    out = []
    for x in ls[k + 1:]:
        if not x.strip(): continue
        job, need = x.split()
        need = int(need)
        i = bisect.bisect_left(srv, (need, ''))
        if i == len(srv):
            out.append(f'{job} NONE')
            continue
        f, n = srv.pop(i)
        bisect.insort(srv, (f - need, n))
        out.append(f'{job} {n}')
    return '\n'.join(out)
def gen(r, ns, nj, fmax, nmax):
    names = r.sample([f'node-{c}{i:03d}' for c in 'abcdefgh' for i in range(1000)], ns)
    s = ''.join(f'{n} {r.randint(0, fmax)}\n' for n in names)
    j = ''.join(f'job{i:06d} {r.randint(1, nmax)}\n' for i in range(nj))
    return s + '---\n' + j
def cases():
    r = random.Random(13033)
    cs = ['---\n', 'node-a 10\n---\n', '---\njob1 4\n', 'node-a 10\n---\njob1 10\njob2 1\n',
          'node-b 8\nnode-a 8\n---\nj1 3\nj2 3\nj3 3\n', 'n1 4\nn2 16\nn3 8\n---\nj1 5\nj2 4\nj3 9\nj4 3\nj5 1\n',
          'n1 0\nn2 2\n---\nj1 1\nj2 1\nj3 1\n']
    cs += [gen(r, 5, 20, 30, 10), gen(r, 50, 300, 128, 32), gen(r, 800, 20000, 512, 64)]
    for c in cs:
        a, _, b = c.partition('---\n')
        assert all(len(x.split()) == 2 and int(x.split()[1]) >= 0 for x in a.split('\n') if x.strip())
        assert all(len(x.split()) == 2 and int(x.split()[1]) >= 1 for x in b.split('\n') if x.strip())
        assert len({x.split()[0] for x in a.split('\n') if x.strip()}) == len([x for x in a.split('\n') if x.strip()])
    return cs
def big():
    return gen(random.Random(13034), 5000, 200000, 512, 16)
''', 'db-1 64\nweb-1 16\nweb-2 32\nweb-3 16\n---\napi 12\ncache 30\nworker 16\nbatch 40\nlog 2\nml 48\n', big_limit=3)

# 실측: 바른 풀이 큰 입력 0.36초, 질문마다 처음부터 훑는 풀이는 timeout 30
REACH = Lab('first_reach', r'''
import random, bisect
def solve(inp):
    ls = inp.split('\n')
    k = ls.index('---')
    ts, peak = [], []
    for x in ls[:k]:
        if not x.strip(): continue
        t, v = map(int, x.split())
        ts.append(t)
        peak.append(v if not peak else max(peak[-1], v))
    out = []
    for x in ls[k + 1:]:
        if not x.strip(): continue
        i = bisect.bisect_left(peak, int(x))
        out.append(str(ts[i]) if i < len(ts) else 'NEVER')
    return '\n'.join(out)
def gen(r, n, q, step):
    t, v, rows = 0, 1000, []
    for _ in range(n):
        t += r.randint(1, 60)
        v = max(0, v + r.randint(-step, step + 1))
        rows.append(f'{t} {v}\n')
    top = max(int(x.split()[1]) for x in rows)
    return ''.join(rows) + '---\n' + ''.join(f'{r.randint(0, top + top // 10)}\n' for _ in range(q))
def cases():
    r = random.Random(13035)
    cs = ['---\n', '---\n5\n', '0 50\n---\n50\n51\n0\n', '10 5\n20 9\n30 9\n---\n9\n6\n',
          '0 90\n60 10\n120 95\n---\n50\n91\n100\n', '5 3\n6 8\n7 1\n8 8\n9 12\n---\n8\n2\n12\n13\n10\n']
    cs += [gen(r, 10, 10, 5), gen(r, 300, 200, 30), gen(r, 5000, 3000, 50)]
    for c in cs:
        a, _, b = c.partition('---\n')
        ts = [int(x.split()[0]) for x in a.split('\n') if x.strip()]
        assert ts == sorted(set(ts)) and all(int(x.split()[1]) >= 0 for x in a.split('\n') if x.strip())
        assert all(int(x) >= 0 for x in b.split('\n') if x.strip())
    return cs
def big():
    return gen(random.Random(13036), 200000, 200000, 40)
''', '0 40\n60 55\n120 52\n180 71\n240 68\n300 90\n---\n50\n70\n60\n95\n40\n', big_limit=3)

b = SetBuilder(1303, '이진 탐색 응용: 계속 커지는 가장 긴 기록, 넉넉한 서버 중 가장 빠듯한 곳, 처음 넘은 시각',
               '정렬된 목록에서 찾기·답을 반씩 줄이기 말고도 이진 탐색이 쓰이는 곳을 다룹니다. 끝값 목록을 고쳐 가며 계속 커지는 가장 긴 부분열의 길이를 구하는 법, 정렬 목록에서 꺼내고 다시 끼우는 비용, '
               '오르내리는 값을 단조롭게 바꿔 bisect 를 쓰는 법을 퀴즈로 익히고, 편집기에 파이썬 코드를 써서 롤백이 섞인 배포 기록에서 빌드 번호가 계속 커지는 가장 긴 기록, '
               '작업마다 메모리가 넉넉한 서버 중 가장 빠듯한 서버에 놓기, 메트릭이 처음 기준을 넘은 시각을 구하고 숨은 입력과 큰 입력(3초 한도)으로 채점합니다.',
               'linux', '알고리즘', 133, 88, '🧭',
               [{"title": "Python 문서: bisect", "url": "https://docs.python.org/3/library/bisect.html"},
                {"title": "Python 문서: itertools.accumulate", "url": "https://docs.python.org/3/library/itertools.html#itertools.accumulate"}], 1303)
b.advanced = False
b.use_case = '목록이 정렬돼 있지 않거나 계속 바뀌어도, 단조로운 무언가를 만들어 두면 이진 탐색으로 배포 기록·서버 배치·메트릭 질문에 빠르게 답할 수 있어요.'

b.choice('끝값 목록이 말해 주는 것',
         '빌드 번호 목록에서 계속 커지는 가장 긴 부분열(순서는 지키고 건너뛰기는 허용)을 구하려고, 값마다 `tails` 에서 `bisect_left` 로 자리를 찾아 그 칸을 바꾸거나 맨 뒤에 붙입니다. '
         '입력 `3 4 1 5 2` 를 모두 처리하면 `tails` 는 `[1, 2, 5]` 입니다. 옳은 것은 무엇일까요?',
         '입력에서 2 는 5 보다 앞에 있나요, 뒤에 있나요?',
         ['길이 3 은 맞지만 1, 2, 5 는 실제 부분열이 아니다', '1, 2, 5 가 실제로 계속 커지는 가장 긴 부분열이다', '2 가 5 뒤에 나와 순서가 깨졌으니 답은 길이 2 다', '`tails` 는 입력을 정렬했을 때의 앞쪽 세 값과 같다'], 0,
         '`tails[k]` 는 "길이 k+1 인 증가 부분열들의 끝값 중 가장 작은 것" 입니다. 그래서 길이는 정확하지만 칸마다 다른 부분열에서 온 값이라 `1, 2, 5` 는 입력 순서로 이어진 부분열이 아닙니다(2 가 5 뒤). '
         '실제 가장 긴 것은 `3 4 5` 로 길이 3 이 맞습니다. 정렬한 앞쪽 세 값은 `1 2 3` 이라 다릅니다. 실제 부분열이 필요하면 값마다 "바로 앞 원소의 위치" 를 기록해 두고 끝에서 거꾸로 따라갑니다.')

b.choice('정렬 목록에서 꺼내고 다시 끼우기',
         '서버의 남은 메모리를 정렬된 리스트로 두고, 작업마다 `bisect` 로 위치를 찾아 `pop(i)` 한 뒤 줄어든 값을 `bisect.insort` 로 다시 끼웁니다. 서버가 N 대일 때 **작업 하나**의 비용으로 옳은 것은 무엇일까요?',
         '리스트 가운데에서 하나를 빼면 그 뒤 원소들은 어떻게 될까요?',
         ['찾기는 O(log N), 꺼내고 끼우기는 O(N)', 'bisect 로 위치를 찾으니 작업 하나가 통틀어 O(log N) 이다', '끼울 때마다 리스트를 다시 정렬하므로 O(N log N) 이다', 'pop 과 insort 는 모두 리스트 끝에서 일어나므로 O(1) 이다'], 0,
         '`bisect` 는 O(log N) 이지만 파이썬 리스트는 배열이라 가운데에서 빼거나 끼우면 뒤 원소를 한 칸씩 당기거나 밀어야 해서 O(N) 입니다. `insort` 는 다시 정렬하지 않고 찾기 + 끼우기만 합니다. '
         '다만 이 옮기기는 메모리를 통째로 복사하는 일이라 N 이 수천~수만이면 아주 빠르고, 표준 라이브러리에 정렬된 집합이 없는 파이썬에서 흔히 쓰는 방법입니다. N 이 수백만이고 바뀜이 잦으면 균형 트리(예: sortedcontainers)를 씁니다.')

b.fill('오르내리는 값을 단조롭게',
       '시각순 메트릭 값 `vals`(각 값의 시각은 같은 자리의 `times`)에서 값이 **처음으로 x 이상**이 된 시각을 질문마다 `bisect` 로 찾으려 합니다. `vals` 는 오르내려 정렬돼 있지 않으니 먼저 줄지 않는 목록을 만듭니다. 빈칸을 고르세요.',
       '"지금까지 본 값 중 가장 큰 값" 은 시간이 지나도 줄지 않습니다.',
       'import bisect, itertools\npeak = list(itertools.accumulate(vals, {0}))\ni = bisect.bisect_left(peak, x)\nprint(times[i] if i < len(peak) else "NEVER")',
       ['min', 'max', 'sorted', 'operator.add'], [1],
       '`accumulate(vals, max)` 는 앞에서부터의 최댓값이라 줄지 않아 `bisect` 를 쓸 수 있고, `peak[i] >= x` 가 처음 되는 i 는 `vals[i] >= x` 가 처음 되는 i 와 같습니다(최댓값이 바뀌는 순간은 그 시각의 값이 커졌을 때뿐). '
       '`min` 은 늘지 않는 목록이라 반대 질문(처음 x 이하)에 쓰입니다. `sorted` 는 시각 순서를 잃어 찾은 위치가 시각과 맞지 않고, `operator.add` 는 누적 합이라 "누적 사용량이 x 를 넘은 때" 라는 다른 질문입니다. '
       '만드는 데 O(N), 질문마다 O(log N) 입니다.')

b.order('넉넉한 서버 중 가장 빠듯한 곳에 놓기',
        '작업마다 남은 메모리가 필요량 이상인 서버 중 **남은 메모리가 가장 적은** 서버(같으면 이름순)에 놓고, 그 서버의 남은 메모리를 줄입니다. 정렬된 리스트와 `bisect` 로 하는 순서대로 카드를 놓으세요.',
        '준비 한 번, 작업마다 찾기·꺼내기·다시 끼우기, 그리고 되풀이입니다. 꺼내기 전에 끼우면 찾아 둔 위치가 어긋납니다.',
        ['찾은 항목을 pop 으로 리스트에서 꺼낸다', '모든 작업에 대해 위 과정을 되풀이한다', '서버를 (남은 메모리, 이름) 튜플로 만들어 정렬한 리스트를 둔다',
         '남은 메모리를 필요량만큼 줄인 튜플을 insort 로 다시 끼운다', '작업마다 bisect_left 로 (필요량, "") 이상인 첫 항목을 찾고, 없으면 NONE 으로 넘어간다'],
        [2, 4, 0, 3, 1],
        '정렬해 두고 → `bisect_left(srv, (need, ""))` 로 남은 메모리가 need 이상인 첫 항목(같은 양이면 이름이 가장 앞, 빈 문자열은 어떤 이름보다 앞)을 찾고 → 꺼내고 → 줄인 값을 다시 끼우고 → 작업마다 되풀이합니다. '
        '줄인 값은 찾은 위치보다 앞에 들어가므로, 먼저 끼우면 `pop(i)` 이 다른 서버를 꺼냅니다. 이렇게 가장 빠듯한 곳에 넣는 방식(best fit)은 큰 서버를 큰 작업 몫으로 남겨 둡니다.')


def lab(L, title, desc, hint, sol):
    quest(b, chk, L, title, desc, hint, sol)


lab(LIS, '롤백이 섞인 배포 기록에서 계속 올라간 가장 긴 기록',
    '`no_rollback.py` 의 입력은 배포한 순서대로 줄마다 빌드 번호(1 이상 정수)입니다. 기록에는 더 낮은 빌드로 되돌린 롤백과 같은 빌드 재배포가 섞여 있습니다.\n\n'
    '순서는 지키고 몇 개를 골라 빌드 번호가 **매번 커지게**(같으면 안 됨) 할 때 고를 수 있는 **가장 많은 개수**를 출력하세요. 줄이 없으면 `0` 입니다.\n\n'
    '예시 입력의 답은 `5` 입니다(101 103 104 110 112).',
    '앞 기록을 모두 보며 "여기서 끝나는 가장 긴 길이" 를 구하면 20만 줄에서 O(N²) 입니다. 대신 길이마다 **그 길이로 끝날 수 있는 가장 작은 끝값**을 리스트로 두세요. 이 리스트는 늘 커지는 순서라, '
    '새 값이 들어갈 자리를 `bisect_left` 로 찾아 그 칸을 바꾸거나(더 작은 끝값) 맨 뒤에 붙이면(더 긴 길이) 됩니다. 같은 빌드를 이어 붙이면 안 되니 `bisect_right` 가 아닙니다. 답은 리스트 길이입니다.',
    "cat > /root/algo/no_rollback.py <<'EOF'\nimport sys, bisect\n\ntails = []   # tails[k]: 길이 k+1 로 끝날 수 있는 가장 작은 빌드 번호\nfor x in sys.stdin.read().split('\\n'):\n    if not x.strip():\n        continue\n    v = int(x)\n"
    "    i = bisect.bisect_left(tails, v)\n    if i == len(tails):\n        tails.append(v)\n    else:\n        tails[i] = v\nprint(len(tails))\nEOF\n"
    "python3 /root/algo/no_rollback.py < /root/algo/no_rollback_example.txt\n\n"
    "# 값마다 O(log N), 전체 O(N log N). tails 의 값들은 실제 한 부분열이 아니고 길이만 정확하다\n"
    "# 같은 빌드도 이어 붙여도 되면(줄지 않는 부분열) bisect_right 로 바꾼다")

lab(PLACE, '메모리가 넉넉한 서버 중 가장 빠듯한 곳에 작업 놓기',
    '`mem_place.py` 의 입력은 서버 줄 `이름 남은메모리`(GB, 0 이상), `---` 한 줄, 그다음 들어온 순서대로 작업 줄 `작업이름 필요메모리`(GB, 1 이상)입니다. 서버 이름은 서로 다릅니다.\n\n'
    '작업마다 남은 메모리가 필요량 **이상**인 서버 중 남은 메모리가 **가장 적은** 서버(같으면 서버 이름 문자열순으로 앞)에 놓고, 그 서버의 남은 메모리에서 필요량을 뺍니다. '
    '작업마다 `작업이름 서버이름` 을, 놓을 서버가 없으면 `작업이름 NONE` 을 한 줄씩 출력하세요.\n\n'
    '예시 입력의 답은 `api web-1`, `cache web-2`, `worker web-3`, `batch db-1`, `log web-2`, `ml NONE` 입니다(log 는 4 남은 web-1 보다 2 남은 web-2 가 더 빠듯하고, ml 때는 가장 넉넉한 db-1 도 24 뿐).',
    '서버를 `(남은 메모리, 이름)` 튜플로 정렬해 두면 "필요량 이상 중 가장 작은 것" 은 `bisect_left` 로 `(필요량, "")` 을 찾은 위치입니다. 놓은 뒤에는 그 항목을 꺼내고 줄인 값을 다시 끼워 정렬을 유지하세요. '
    '작업마다 서버 전체를 훑어 고르면 5천 대 × 20만 작업입니다.',
    "cat > /root/algo/mem_place.py <<'EOF'\nimport sys, bisect\n\nlines = sys.stdin.read().split('\\n')\nk = lines.index('---')\nsrv = []\nfor x in lines[:k]:\n    if x.strip():\n        name, free = x.split()\n        srv.append((int(free), name))\nsrv.sort()\n\n"
    "out = []\nfor x in lines[k + 1:]:\n    if not x.strip():\n        continue\n    job, need = x.split()\n    need = int(need)\n    i = bisect.bisect_left(srv, (need, ''))   # 남은 메모리 >= need 인 첫 항목\n"
    "    if i == len(srv):\n        out.append(job + ' NONE')\n        continue\n    free, name = srv.pop(i)\n    bisect.insort(srv, (free - need, name))\n    out.append(job + ' ' + name)\nprint('\\n'.join(out))\nEOF\n"
    "python3 /root/algo/mem_place.py < /root/algo/mem_place_example.txt\n\n"
    "# 찾기 O(log N) + 꺼내고 끼우기 O(N)(메모리 복사라 빠르다). '' 는 어떤 이름보다 앞이라 같은 양이면 이름이 가장 앞인 서버가 걸린다\n"
    "# 가장 넉넉한 서버에 놓는 방식(worst fit)이면 힙으로 충분하지만, '넉넉한 것 중 가장 작은 것' 은 정렬 목록 + bisect 가 필요하다")

lab(REACH, '메트릭이 처음 기준을 넘은 시각',
    '`first_reach.py` 의 입력은 샘플 줄 `시각 값`(시각은 줄마다 커지는 초 단위 정수, 값은 0 이상 정수이고 오르내림), `---` 한 줄, 그다음 질문 줄마다 기준값 x 입니다.\n\n'
    '질문마다 값이 **처음으로 x 이상**이 된 샘플의 시각을, 끝까지 x 에 닿지 않았으면 `NEVER` 를 한 줄씩 출력하세요.\n\n'
    '예시 입력의 답은 `60`, `180`, `180`, `NEVER`, `0` 입니다(기준값 60 은 120 의 52 로는 못 넘고 180 의 71 에서 처음 넘어 답이 `180`).',
    '값 목록은 오르내려 그대로는 `bisect` 를 쓸 수 없습니다. 앞에서부터 **지금까지의 최댓값** 목록을 만들면 줄지 않고, 그 목록에서 처음 x 이상인 위치가 값이 처음 x 이상이 된 위치와 같습니다. '
    '질문마다 처음부터 훑으면 20만 × 20만입니다.',
    "cat > /root/algo/first_reach.py <<'EOF'\nimport sys, bisect\n\nlines = sys.stdin.read().split('\\n')\nk = lines.index('---')\ntimes, peak = [], []\nfor x in lines[:k]:\n    if not x.strip():\n        continue\n    t, v = map(int, x.split())\n"
    "    times.append(t)\n    peak.append(v if not peak else max(peak[-1], v))   # 지금까지의 최댓값: 줄지 않는다\n\n"
    "out = []\nfor x in lines[k + 1:]:\n    if not x.strip():\n        continue\n    i = bisect.bisect_left(peak, int(x))\n    out.append(str(times[i]) if i < len(times) else 'NEVER')\nprint('\\n'.join(out))\nEOF\n"
    "python3 /root/algo/first_reach.py < /root/algo/first_reach_example.txt\n\n"
    "# 만들기 O(N) + 질문마다 O(log N). 정렬하면 시각 순서를 잃으니, 순서는 그대로 두고 누적 최댓값으로 단조성만 만든다\n"
    "# 질문을 기준값 순으로 정렬해 한 번 훑는 방법도 같은 결과다(질문을 미리 다 알 때)")

if __name__ == '__main__':
    preview(b)
