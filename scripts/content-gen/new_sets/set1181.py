import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from algo_lab import Lab, quest
# 세트 1181: 알고리즘 단원 137(구간과 탐욕) 심화. 객관식 2 + 빈칸 1 + 순서 1 + 코드 실습 3 (퀴즈 먼저, 실습 뒤).
# 근거: 2026-12-15 Jiho 작업량 늘리기(알고리즘 세트 추가). 명세 docs/specs/spec_algorithm_category.md, 편집기 문제 docs/specs/spec_code_editor_quests.md.
# 샌드박스 linux(python3 3.10). 학습자는 /root/algo/<이름>.py 를 처음부터 쓰고(뼈대만), 채점은 algo_lab.Lab 이 숨은 입력·큰 입력으로 돌린다.
# 겹침: 1164 는 합치기·동시 접속 최대·끝순 탐욕·동전 단위 탐욕 반례(퀴즈), 1165 는 시간대 합치기·필요한 회의실 "수"·작업 최대로 넣기·첫 빈 시간,
#   1173 은 점검 시각 최소·당번으로 덮기·마감 있는 배포 이익(단위 시간, 힙)·정족수 미달 시간.
#   여기서는 회의마다 "어느 방"인지 번호까지 배정(쓰는 방 힙 + 빈 방 번호 힙), 구간을 더하고 잘라 내는 명령이 이어질 때 덮인 길이(정렬된 구간 목록을 bisect 로 유지),
#   최대 지연을 가장 작게 하는 처리 순서(마감순, 짧은 것 먼저·여유 순은 틀림)를 실습하고, 퀴즈는 두 사람의 공통 빈 시간(두 포인터)과 방 배정의 경계를 묻는다.
#   1165 의 min_rooms 는 방 수만 내므로 사건 스위프로 되지만, 여기서는 번호가 가장 작은 빈 방을 줘야 해서 힙이 둘 필요하다.
# 큰 입력 실측(2026-12-15, 작성 컨테이너 python 3.13, 한도 3초)은 각 Lab 주석. 운영 이미지(3.10·1 CPU)는 더 느릴 수 있어 바른 풀이를 0.6초 안쪽으로 맞췄다.

# 실측: 바른 풀이 큰 입력 약 0.45초(회의 10만, 방 1만 남짓), 회의마다 방 목록을 앞에서부터 훑어 빈 방을 찾는 풀이는 약 28초.
#   쓰는 중 힙 하나에서 가장 먼저 빈 방을 주는 풀이는 예시와 숨은 입력에서 틀린다
ROOM = Lab('room_assign', r'''
import random, heapq
def solve(inp):
    ms = [x.split() for x in inp.split('\n') if x.strip()]
    order = sorted(range(len(ms)), key=lambda i: (int(ms[i][1]), i))
    busy, free, used, room = [], [], 0, [0] * len(ms)
    for i in order:
        s, e = int(ms[i][1]), int(ms[i][2])
        while busy and busy[0][0] <= s:
            heapq.heappush(free, heapq.heappop(busy)[1])
        if free: r = heapq.heappop(free)
        else: used += 1; r = used
        heapq.heappush(busy, (e, r)); room[i] = r
    return '\n'.join(f'{ms[i][0]} {room[i]}' for i in range(len(ms)))
def gen(r, n, T, D):
    out = []
    for i in range(n):
        s = r.randint(0, T); out.append(f'm{i:05d} {s} {s + r.randint(1, D)}')
    return '\n'.join(out) + '\n'
def cases():
    r = random.Random(11811)
    cs = ['', 'a 0 5\n', 'a 0 5\nb 5 9\n', 'a 0 5\nb 4 9\n', 'b 3 9\na 3 4\nc 4 6\n', 'a 0 10\nb 1 2\nc 2 3\nd 3 4\n',
          'a 0 3\nb 0 2\nc 0 1\nd 1 5\ne 2 5\nf 3 5\n', 'a 0 9\nb 1 4\nc 2 3\nd 3 8\ne 4 9\n']
    cs += [gen(r, 20, 30, 10), gen(r, 300, 500, 60), gen(r, 3000, 10000, 2000)]
    return cs
def big():
    return gen(random.Random(11812), 100000, 1000000, 200000)
''', 'm1 9 11\nm2 10 12\nm3 11 13\nm4 9 10\nm5 12 14\nm6 10 11\n', big_limit=3)

# 실측: 바른 풀이 큰 입력 약 0.45초(명령 15만, 덮인 구간 최대 3천 남짓), 명령마다 구간 목록 전체를 훑어 새로 만드는 풀이는 timeout 40
COVER = Lab('cover_ops', r'''
import random, bisect
def solve(inp):
    S, E, tot, out = [], [], 0, []
    for x in inp.split('\n'):
        p = x.split()
        if not p: continue
        s, e = int(p[1]), int(p[2])
        if p[0] == 'add':
            i = bisect.bisect_left(E, s); j = bisect.bisect_right(S, e)
            if i < j:
                s = min(s, S[i]); e = max(e, E[j - 1])
                tot -= sum(E[k] - S[k] for k in range(i, j))
            S[i:j] = [s]; E[i:j] = [e]; tot += e - s
        else:
            i = bisect.bisect_right(E, s); j = bisect.bisect_left(S, e)
            if i < j:
                ns, ne = [], []
                if S[i] < s: ns.append(S[i]); ne.append(s)
                if E[j - 1] > e: ns.append(e); ne.append(E[j - 1])
                tot -= sum(E[k] - S[k] for k in range(i, j))
                tot += sum(b - a for a, b in zip(ns, ne))
                S[i:j] = ns; E[i:j] = ne
        out.append(str(tot))
    return '\n'.join(out)
def gen(r, n, T, D, pc):
    out = []
    for _ in range(n):
        s = r.randint(0, T); op = 'cut' if r.random() < pc else 'add'
        out.append(f'{op} {s} {s + r.randint(1, D)}')
    return '\n'.join(out) + '\n'
def cases():
    r = random.Random(11813)
    cs = ['', 'add 3 7\n', 'cut 0 10\n', 'add 0 5\nadd 5 10\n', 'add 0 10\ncut 3 4\ncut 4 5\nadd 4 5\n', 'add 0 10\ncut 0 10\nadd 2 3\n',
          'add 10 20\nadd 0 5\nadd 4 11\ncut 5 10\n', 'add 0 4\nadd 6 9\ncut 3 7\ncut 8 100\nadd 0 1\n', 'add 5 6\nadd 1 2\nadd 3 4\nadd 0 10\n']
    cs += [gen(r, 30, 50, 10, 0.35), gen(r, 500, 1000, 50, 0.4), gen(r, 5000, 10 ** 6, 5000, 0.4)]
    return cs
def big():
    return gen(random.Random(11814), 150000, 10 ** 9, 300000, 0.3)
''', 'add 10 20\nadd 30 40\nadd 15 35\ncut 18 22\nadd 20 21\ncut 0 100\nadd 5 6\n', big_limit=3)

# 큰 입력 없음(정렬 한 번이라 느린 풀이가 따로 없다). 숨은 입력의 무작위 경우는 짧은 것부터·여유순·긴 것부터·입력 순서의 답이 모두 바른 답과 다르게 만들었다
#   (짧은 것부터는 예시에서, 여유순은 숨은 입력 3개에서 틀린다)
LATE = Lab('min_lateness', r'''
import random
def solve(inp):
    js = sorted((int(d), int(p)) for _, p, d in (x.split() for x in inp.split('\n') if x.strip()))
    t = worst = 0
    for d, p in js:
        t += p; worst = max(worst, t - d)
    return str(worst)
def worst_of(js):
    t = w = 0
    for p, d in js:
        t += p; w = max(w, t - d)
    return w
def gen(r, n, P, D):
    while True:
        js = [(r.randint(1, P), r.randint(1, D)) for _ in range(n)]
        best = worst_of(sorted(js, key=lambda j: j[1]))
        wrong = [worst_of(sorted(js, key=k)) for k in (lambda j: j[0], lambda j: j[1] - j[0], lambda j: -j[0])] + [worst_of(js)]
        if best > 0 and all(w != best for w in wrong):
            return ''.join(f'job{i:03d} {p} {d}\n' for i, (p, d) in enumerate(js))
def cases():
    r = random.Random(11815)
    cs = ['', 'a 5 10\n', 'a 5 3\n', 'a 1 100\nb 10 10\n', 'a 1 2\nb 5 5\n', 'a 3 5\nb 3 5\nc 3 5\n', 'x 4 4\ny 4 8\nz 4 12\n']
    cs += [gen(r, 6, 10, 30), gen(r, 8, 20, 60), gen(r, 50, 30, 600), gen(r, 2000, 100, 80000)]
    return cs
''', 'hotfix 50 50\nlogs 5 100\nreport 10 60\nbackup 40 90\n')

b = SetBuilder(1181, '구간과 탐욕 심화: 회의실 번호 배정, 더하고 잘라 내는 덮인 길이, 최대 지연 줄이기, 공통 빈 시간',
               '편집기에 파이썬 코드를 써서 구간·탐욕 프로그램을 한 단계 깊게 씁니다. 회의마다 번호가 가장 작은 빈 방 배정(힙 두 개), 구간을 더하고 잘라 내는 명령마다 덮인 길이(정렬된 구간 목록 유지), '
               '여러 작업의 최대 지연을 가장 작게 하는 처리 순서를 구하고, 두 사람의 공통 빈 시간(두 포인터)과 방이 비는 경계를 퀴즈로 다룹니다.',
               'linux', '알고리즘', 137, 167, '⏱️',
               [{"title": "Python 문서: heapq", "url": "https://docs.python.org/3/library/heapq.html"},
                {"title": "Python 문서: bisect", "url": "https://docs.python.org/3/library/bisect.html"}], 1181)
b.use_case = '회의·작업을 어느 방(서버)에 넣을지, 점검 구간이 늘고 줄 때 덮인 시간, 마감을 가장 덜 어기는 순서를 수십만 건에서도 바로 정할 수 있어요.'
b.advanced = True

b.choice('번호가 가장 작은 빈 방',
         '회의를 시작순으로 보며 방을 배정합니다. 쓰는 중인 방은 `(끝 시각, 방 번호)` 최소 힙에 두고, 새 회의에는 **비어 있는 방 중 번호가 가장 작은 방**을 줘야 합니다. 무엇이 더 필요할까요?',
         '방 2 가 10시에, 방 3 이 9시에 비었다면 힙 맨 위는 어느 방일까요?',
         ['빈 방 번호만 담는 두 번째 최소 힙', '필요 없다, 쓰는 중 힙의 맨 위가 늘 가장 작은 번호다', '회의를 끝 시각순으로 다시 정렬하기', '방마다 끝 시각을 적은 리스트를 매번 처음부터 훑기'], 0,
         '쓰는 중 힙의 맨 위는 **가장 먼저 끝난** 방이라 번호가 가장 작다는 보장이 없습니다(방 3 이 9시, 방 2 가 10시에 비면 방 3 이 나옴). 지금 시각까지 끝난 방을 모두 꺼내 **빈 방 번호 힙**으로 옮기고 거기서 가장 작은 번호를 줍니다. '
         '끝 시각순 정렬은 시작순으로 배정한다는 규칙과 어긋나고, 방 리스트를 매번 훑으면 방이 2만 개일 때 회의마다 2만 번이라 O(N·방 수) 입니다.')

b.choice('마감을 가장 덜 어기는 순서',
         '서버 한 대가 작업을 하나씩 쉬지 않고 처리합니다. 작업마다 걸리는 시간과 마감이 있고, 지연은 `끝난 시각 - 마감`(음수면 0)입니다. **가장 큰 지연을 가장 작게** 하려면 어떤 순서로 처리해야 할까요?',
         '작업 A(1분, 마감 2분)와 B(5분, 마감 5분)로 여러 순서를 직접 계산해 보세요.',
         ['마감이 이른 것부터', '걸리는 시간이 짧은 것부터', '여유(마감 - 걸리는 시간)가 적은 것부터', '걸리는 시간이 긴 것부터'], 0,
         '마감순(EDD)이 최적입니다. 이웃한 두 작업이 마감 역순이면 바꿔도 가장 큰 지연이 늘지 않으므로, 어떤 순서든 바꿔 가며 마감순으로 만들 수 있습니다. '
         'A(1, 마감 2)·B(5, 마감 5) 에서 마감순 A→B 는 B 가 6분에 끝나 지연 1, 여유순 B→A(여유 0, 1)는 A 가 6분에 끝나 지연 4 입니다. 짧은 것부터는 **평균 완료 시각**을 줄일 뿐이라 '
         'A(1분, 마감 100)·B(10분, 마감 10) 에서 A→B 가 지연 1, 마감순 B→A 는 지연 0 입니다. 긴 것부터는 둘 다보다 나쁠 수 있습니다.')

b.fill('끝난 방 돌려받기',
       '시각을 반열린 구간 `[시작, 끝)` 으로 봅니다(10시에 끝난 방에서 10시 회의를 할 수 있음). 새 회의의 시작 `s` 전에 끝난 방을 쓰는 중 힙 `busy` 에서 빈 방 힙 `free` 로 옮깁니다. 빈칸을 고르세요.',
       '끝 시각이 정확히 s 인 방은 비었나요?',
       'while busy and busy[0][0] {0} s:\n    end, room = heapq.heappop(busy)\n    heapq.heappush(free, room)',
       ['<=', '<', '>=', '=='], [0],
       '`<=` 여야 끝 시각이 s 와 같은 방도 돌려받아 맞닿은 회의가 같은 방을 쓸 수 있습니다. `<` 는 그 방을 아직 쓰는 중으로 보아 방 번호가 하나 밀리거나 새 방을 엽니다(양 끝 포함 `[시작, 끝]` 규칙이라면 `<` 가 맞습니다). '
       '`>=` 는 아직 안 끝난 방을 꺼내고, `==` 는 s 보다 일찍 끝난 방을 영영 돌려받지 못합니다. `while` 이라 끝난 방을 한 번에 모두 옮깁니다.')

b.order('두 사람의 공통 빈 시간',
        '두 사람의 빈 시간 목록이 각각 서로 겹치지 않는 구간 `[시작, 끝)` 들입니다. 둘 다 비는 시간을 모두 구하는 순서입니다. 순서대로 놓으세요.',
        '두 목록을 나란히 보며, 겹친 부분을 적고 먼저 끝나는 쪽을 넘깁니다.',
        ['먼저 끝나는 쪽의 포인터를 한 칸 옮긴다',
         '두 목록을 각각 시작 시각순으로 정렬한다',
         '위 두 단계를 어느 한쪽 목록이 끝날 때까지 되풀이한다',
         '두 포인터가 가리키는 구간의 겹친 부분(큰 시작 ~ 작은 끝)이 비어 있지 않으면 결과에 넣는다',
         '정렬된 두 목록의 맨 앞에 포인터를 하나씩 둔다'],
        [1, 4, 3, 0, 2],
        '정렬 → 포인터를 맨 앞에 → 겹친 부분 `[max(시작), min(끝))` 이 비어 있지 않으면 넣고 → 먼저 끝나는 쪽을 넘기고 → 되풀이합니다. 먼저 끝나는 구간은 상대의 다음 구간과 더 겹칠 수 없어 넘겨도 되고, '
        '늦게 끝나는 쪽은 상대의 다음 구간과 또 겹칠 수 있어 남겨 둡니다. 전체 O(N + M) 이고, 쌍을 모두 비교하면 O(N·M) 입니다. 세 사람 이상은 결과를 다음 사람과 다시 같은 방법으로 겹칩니다.')


def lab(L, title, desc, hint, sol):
    quest(b, chk, L, title, desc, hint, sol)


lab(ROOM, '회의마다 들어갈 방 번호',
    '`room_assign.py` 의 입력은 줄마다 회의 `이름 시작 끝`(정수, 시작 < 끝)입니다. 회의는 `[시작, 끝)` 이라 끝 시각에 비운 방은 같은 시각에 시작하는 회의가 쓸 수 있습니다.\n\n'
    '회의를 **시작이 이른 순**(같으면 입력에 먼저 나온 순)으로 하나씩 배정하되, 그 시각에 비어 있는 방 중 **번호가 가장 작은 방**을 주고, 빈 방이 없으면 새 방(지금까지 연 방 수 + 1)을 엽니다. 방 번호는 1 부터입니다. '
    '**입력 순서대로** `이름 방번호` 를 출력하세요.\n\n'
    '예시 입력의 답은 `m1 1`, `m2 2`, `m3 1`, `m4 2`, `m5 2`, `m6 3` 입니다(12시에 m5 가 시작할 때 방 3 은 11시부터, 방 2 는 12시부터 비어 있어 번호가 작은 방 2).',
    '쓰는 중인 방은 `(끝 시각, 방 번호)` 힙에, 빈 방 번호는 따로 최소 힙에 두세요. 회의마다 끝 시각이 시작 이하인 방을 쓰는 중 힙에서 **모두** 꺼내 빈 방 힙으로 옮긴 뒤, 빈 방 힙에서 가장 작은 번호를 꺼냅니다. '
    '쓰는 중 힙에서 하나만 꺼내 그 방을 주면 "가장 먼저 빈 방"이지 "번호가 가장 작은 방"이 아닙니다. 방마다 끝 시각을 리스트로 두고 매번 앞에서부터 훑으면 큰 입력(방 1만 개 남짓)에서 느립니다.',
    "cat > /root/algo/room_assign.py <<'EOF'\nimport sys, heapq\n\nms = [x.split() for x in sys.stdin.read().split('\\n') if x.strip()]\norder = sorted(range(len(ms)), key=lambda i: (int(ms[i][1]), i))\nbusy = []  # (끝 시각, 방)\nfree = []  # 빈 방 번호\nopened = 0\nroom = [0] * len(ms)\n"
    "for i in order:\n    s, e = int(ms[i][1]), int(ms[i][2])\n    while busy and busy[0][0] <= s:\n        heapq.heappush(free, heapq.heappop(busy)[1])\n    if free:\n        r = heapq.heappop(free)\n    else:\n        opened += 1\n        r = opened\n    heapq.heappush(busy, (e, r))\n    room[i] = r\n"
    "for i in range(len(ms)):\n    print(ms[i][0], room[i])\nEOF\n"
    "python3 /root/algo/room_assign.py < /root/algo/room_assign_example.txt\n\n"
    "# 회의마다 힙 넣기·꺼내기 O(log N), 방은 쓰는 중 힙과 빈 방 힙 사이를 오갈 뿐이라 전체 O(N log N)\n"
    "# 마지막 opened 가 1165 의 '필요한 회의실 수'와 같다. 작업을 가장 번호가 작은 빈 워커에 넣는 배치 스케줄러도 같은 구조다")

lab(COVER, '더하고 잘라 낼 때마다 덮인 길이',
    '`cover_ops.py` 의 입력은 줄마다 명령 `add 시작 끝` 또는 `cut 시작 끝`(정수, 시작 < 끝)입니다. 구간은 `[시작, 끝)` 입니다. 처음에는 아무것도 덮여 있지 않습니다.\n\n'
    '- `add` 는 그 구간을 덮습니다(이미 덮인 곳은 그대로).\n'
    '- `cut` 은 그 구간에서 덮인 부분을 모두 걷어 냅니다(덮인 구간의 가운데를 자르면 둘로 나뉨).\n\n'
    '명령마다 그 뒤에 **덮인 전체 길이**를 한 줄씩 출력하세요.\n\n'
    '예시 입력의 답은 `10 20 30 26 27 0 1` 을 한 줄씩 쓴 것입니다(세 번째 add 로 10~40 이 이어지고, cut 18 22 가 가운데 4 를 걷어 냄).',
    '서로 겹치지 않는 덮인 구간들을 시작순으로 정렬된 **두 리스트**(시작들, 끝들)로 유지하고, 전체 길이를 변수 하나로 들고 다니세요. 명령마다 `bisect` 로 영향을 받는 구간 범위 `[i, j)` 를 찾아 그 조각만 갈아 끼웁니다(`S[i:j] = [...]`). '
    '`add` 는 범위를 하나로 합치고, `cut` 은 범위의 왼쪽 끝·오른쪽 끝에 남는 조각만 남깁니다. 명령마다 지금까지의 구간을 모두 다시 합치면 15만 명령에서 시간이 모자랍니다.',
    "cat > /root/algo/cover_ops.py <<'EOF'\nimport sys, bisect\n\nS, E = [], []  # 서로 겹치지 않는 덮인 구간의 시작들, 끝들 (정렬)\ntotal = 0\nout = []\nfor line in sys.stdin.read().split('\\n'):\n    p = line.split()\n    if not p:\n        continue\n    s, e = int(p[1]), int(p[2])\n"
    "    if p[0] == 'add':\n        i = bisect.bisect_left(E, s)   # 끝이 s 이상인 첫 구간부터\n        j = bisect.bisect_right(S, e)  # 시작이 e 이하인 구간까지 합친다\n        if i < j:\n            s, e = min(s, S[i]), max(e, E[j - 1])\n            total -= sum(E[k] - S[k] for k in range(i, j))\n        S[i:j], E[i:j] = [s], [e]\n        total += e - s\n"
    "    else:\n        i = bisect.bisect_right(E, s)  # 끝이 s 보다 큰 첫 구간부터\n        j = bisect.bisect_left(S, e)   # 시작이 e 보다 작은 구간까지 걷어 낸다\n        if i < j:\n            keep = []\n            if S[i] < s:\n                keep.append((S[i], s))\n            if E[j - 1] > e:\n                keep.append((e, E[j - 1]))\n"
    "            total -= sum(E[k] - S[k] for k in range(i, j))\n            total += sum(b - a for a, b in keep)\n            S[i:j] = [a for a, b in keep]\n            E[i:j] = [b for a, b in keep]\n    out.append(str(total))\nprint('\\n'.join(out))\nEOF\n"
    "python3 /root/algo/cover_ops.py < /root/algo/cover_ops_example.txt\n\n"
    "# 구간은 add 마다 많아야 1 개, cut 마다 많아야 2 개 생기고 지울 때 한 번만 지워지므로, 합치고 걷어 내는 일의 총량이 명령 수에 비례한다\n"
    "# 리스트 조각 바꾸기는 뒤를 밀어 옮기지만(memmove) 덮인 구간 수가 적으면 빠르다. 구간이 수십만 개로 쪼개지는 경우는 정렬된 컨테이너나 구간 트리가 필요하다")

lab(LATE, '마감을 가장 덜 어기는 처리 순서',
    '`min_lateness.py` 의 입력은 줄마다 작업 `이름 걸리는시간 마감`(양의 정수)입니다. 서버 한 대가 시각 0 부터 작업을 하나씩 **쉬지 않고** 처리하며, 순서는 마음대로 정할 수 있습니다. '
    '작업의 지연은 `끝난 시각 - 마감` 이고 음수면 0 입니다.\n\n'
    '순서를 가장 잘 골랐을 때의 **가장 큰 지연**을 출력하세요. 입력이 비었으면 `0` 입니다.\n\n'
    '예시 입력의 답은 `10` 입니다(hotfix 50 → report 60 → backup 100 이 마감 90 을 10 넘김 → logs 105 는 마감 100 을 5 넘김).',
    '어떤 기준으로 정렬하고 한 번 훑으면 되는지가 문제입니다. 짧은 것부터, 여유(마감 - 걸리는 시간)가 적은 것부터는 반례가 있습니다. 이웃한 두 작업을 바꿨을 때 둘 중 큰 지연이 줄어드는 쪽이 어느 순서인지 비교해 보세요. '
    '정렬한 뒤 걸리는 시간을 누적해 `누적 - 마감` 의 최댓값(0 이상)을 구합니다.',
    "cat > /root/algo/min_lateness.py <<'EOF'\nimport sys\n\njobs = []\nfor line in sys.stdin.read().split('\\n'):\n    p = line.split()\n    if p:\n        jobs.append((int(p[2]), int(p[1])))  # (마감, 걸리는 시간)\n"
    "jobs.sort()\nt = worst = 0\nfor d, need in jobs:\n    t += need\n    worst = max(worst, t - d)\nprint(worst)\nEOF\n"
    "python3 /root/algo/min_lateness.py < /root/algo/min_lateness_example.txt\n\n"
    "# 마감순(EDD): 이웃한 두 작업이 마감 역순이면 바꿔도 가장 큰 지연이 늘지 않는다(교환 논증). 정렬 O(N log N)\n"
    "# 짧은 것부터(SPT)는 평균 완료 시각을, 마감순은 최대 지연을 줄인다. 무엇을 줄일지에 따라 탐욕 기준이 바뀐다")

if __name__ == '__main__':
    preview(b)
