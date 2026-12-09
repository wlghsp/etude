import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from algo_lab import Lab
# 세트 1165: 알고리즘 단원 137(구간과 탐욕) 코드 실습 — 1164(퀴즈) 뒤. 코드 실습 4 + 객관식 1 + 빈칸 1.
# 근거: 2026-12-09 Jiho "진행"(남은 6단원). 명세 docs/specs/spec_algorithm_category.md.
# 샌드박스 linux(python3 3.10). 학습자는 /root/algo/<이름>.py 를 처음부터 쓰고(뼈대만), 채점은 algo_lab.Lab 이 숨은 입력·큰 입력으로 돌린다.
# 네 문제 모두 구간 쌍을 모두 비교하거나 시각마다 전체를 확인하는 풀이(O(N²) 또는 O(N·T))가 큰 입력에서 떨어지게 했다.
# 큰 입력 실측(2026-12-09, etude-linux·1 CPU, 한도 3초)은 각 Lab 주석.
# 겹침: 1164 는 파일 하나를 한 번 처리하는 터미널 실습, 722 는 SQL 로 겹치는 예약 쌍. 이 세트는 경계 규칙(맞닿음)과 탐욕 선택을 숨은 입력으로 본다.

# 실측: 바른 풀이 큰 입력 조건 전체 약 1.3초, 겹치는 쌍을 찾아 되풀이해 합치는 풀이는 timeout 30
MERGE = Lab('merge_windows', r'''
import random
def solve(inp):
    iv = sorted(tuple(map(int, x.split())) for x in inp.split('\n') if x.strip())
    out = []
    for s, e in iv:
        if out and s <= out[-1][1]:
            out[-1][1] = max(out[-1][1], e)
        else:
            out.append([s, e])
    return '\n'.join(f'{s} {e}' for s, e in out)
def gen(r, n, span, maxlen):
    rows = []
    for _ in range(n):
        s = r.randint(0, span); rows.append(f'{s} {s + r.randint(0, maxlen)}')
    return '\n'.join(rows) + '\n'
def cases():
    r = random.Random(11651)
    cs = ['', '5 9\n', '1 3\n3 5\n', '1 10\n2 3\n4 5\n', '6 8\n1 2\n3 4\n', '4 4\n4 4\n2 4\n', '0 5\n6 7\n']
    cs += [gen(r, 30, 100, 10), gen(r, 3000, 10 ** 6, 500)]
    return cs
def big():
    return gen(random.Random(11652), 200000, 10 ** 9, 4000)
''', '9 12\n1 3\n2 6\n8 9\n15 18\n12 13\n', big_limit=3)

# 실측: 바른 풀이 큰 입력 조건 전체 약 1.4초, 회의마다 다른 회의와 겹치는지 모두 보는 풀이는 timeout 30
ROOMS = Lab('min_rooms', r'''
import random
def solve(inp):
    ev = []
    for x in inp.split('\n'):
        if x.strip():
            s, e = map(int, x.split())
            ev.append((s, 1)); ev.append((e, -1))
    ev.sort()
    cur = best = 0
    for _, d in ev:
        cur += d; best = max(best, cur)
    return str(best)
def gen(r, n, span, maxlen):
    rows = []
    for _ in range(n):
        s = r.randint(0, span); rows.append(f'{s} {s + r.randint(1, maxlen)}')
    return '\n'.join(rows) + '\n'
def cases():
    r = random.Random(11653)
    cs = ['', '1 2\n', '1 5\n5 9\n', '1 5\n4 9\n', '1 10\n2 3\n4 5\n6 7\n', '1 4\n1 4\n1 4\n4 8\n']
    cs += [gen(r, 40, 100, 20), gen(r, 3000, 10 ** 5, 300)]
    return cs
def big():
    return gen(random.Random(11654), 200000, 10 ** 8, 50000)
''', '900 1000\n930 1030\n1000 1100\n1030 1130\n1100 1200\n', big_limit=3)

# 실측: 바른 풀이 큰 입력 조건 전체 약 0.9초, 작업마다 앞의 모든 작업을 보는 풀이(O(N²) 동적 계획)는 timeout 30
JOBS = Lab('max_jobs', r'''
import random
def solve(inp):
    iv = [tuple(map(int, x.split())) for x in inp.split('\n') if x.strip()]
    iv.sort(key=lambda t: t[1])
    cnt, end = 0, None
    for s, e in iv:
        if end is None or s >= end:
            cnt += 1; end = e
    return str(cnt)
def gen(r, n, span, maxlen):
    rows = []
    for _ in range(n):
        s = r.randint(0, span); rows.append(f'{s} {s + r.randint(1, maxlen)}')
    return '\n'.join(rows) + '\n'
def cases():
    r = random.Random(11655)
    cs = ['', '3 7\n', '1 3\n3 5\n5 7\n', '0 100\n1 2\n3 4\n5 6\n', '1 4\n3 6\n5 8\n', '2 5\n2 5\n2 5\n', '1 10\n2 3\n9 12\n', '1 5\n5 9\n4 6\n']
    cs += [gen(r, 40, 100, 15), gen(r, 3000, 10 ** 5, 200)]
    return cs
def big():
    return gen(random.Random(11656), 200000, 10 ** 8, 3000)
''', '1 4\n3 5\n0 6\n5 7\n3 9\n5 9\n6 10\n8 11\n8 12\n2 14\n12 16\n', big_limit=3)

# 실측: 바른 풀이 큰 입력 조건 전체 약 1.4초, 분마다 모든 일정을 확인하는 풀이는 timeout 30
FREE = Lab('first_free', r'''
import random
def solve(inp):
    ls = inp.split('\n')
    day_s, day_e, need = map(int, ls[0].split())
    iv = sorted(tuple(map(int, x.split())) for x in ls[1:] if x.strip())
    t = day_s
    for s, e in iv:
        if min(s, day_e) - t >= need: return str(t)
        t = max(t, e)
    return str(t) if day_e - t >= need else 'none'
def gen(r, n, span, maxlen, need):
    rows = []
    for _ in range(n):
        s = r.randint(0, span); rows.append(f'{s} {s + r.randint(1, maxlen)}')
    return f'0 {span} {need}\n' + '\n'.join(rows) + '\n'
def cases():
    r = random.Random(11657)
    cs = ['0 100 30\n', '0 100 101\n', '0 100 30\n0 30\n', '0 100 30\n10 20\n', '0 100 30\n0 70\n', '0 100 30\n0 71\n',
          '0 100 20\n0 10\n10 30\n50 60\n', '0 100 20\n5 95\n20 30\n', '0 100 30\n80 90\n150 160\n', '0 100 30\n-50 10\n200 300\n', '0 100 30\n0 80\n200 300\n', '540 1080 60\n600 650\n640 700\n800 830\n830 900\n']
    cs += [gen(r, 30, 1000, 50, 40), gen(r, 3000, 10 ** 6, 400, 300)]
    return cs
def big():
    r = random.Random(11658)
    n, span = 200000, 10 ** 8
    rows = []
    t = 0
    for i in range(n):
        s = t + r.randint(0, 400); e = s + r.randint(1, 900)
        rows.append((s, e)); t = s + r.randint(0, 500)
    r.shuffle(rows)
    return f'0 {span} 1500\n' + ''.join(f'{s} {e}\n' for s, e in rows)
''', '540 1080 60\n600 650\n540 590\n640 700\n780 800\n700 760\n', big_limit=3)

b = SetBuilder(1165, '구간과 탐욕으로 풀기: 시간대 합치기, 필요한 회의실 수, 작업 최대로 넣기, 첫 빈 시간',
               '빈 python3 파일에서 시작해 구간 프로그램을 씁니다. 겹치거나 맞닿은 시간대 합치기, 동시에 필요한 회의실 수(스위프), 겹치지 않게 넣을 수 있는 작업의 최대 수(끝나는 시각순 탐욕), '
               '모두의 일정 사이에서 원하는 길이의 첫 빈 시간을 구하고, 숨은 입력과 큰 입력(3초 한도)으로 채점합니다.',
               'linux', '알고리즘', 137, 160, '📅',
               [{"title": "Python 문서: Sorting HOW TO", "url": "https://docs.python.org/3/howto/sorting.html"}], 1165)
b.use_case = '일정·점검·작업 시간이 수십만 개여도 정렬 한 번과 한 번 훑기로 합치고, 세고, 골라 넣을 수 있어요.'

INTRO = ('\n\n파일 `{p}` 에 입력을 읽는 뼈대만 있습니다. 예시 입력은 `{e}`, 실행은 `python3 {p} < {e}` 입니다. '
         '채점은 예시 입력, 숨은 입력 여러 개(빈 입력·맞닿은 구간 포함), **큰 입력(3초 한도)** 으로 돌립니다.')


def lab(L, title, desc, hint, sol):
    b.nt(title, desc + INTRO.format(p=L.path, e=L.ex_path), hint, sol, L.setup(), L.checks(chk))


lab(MERGE, '겹치거나 맞닿은 시간대 합치기',
    '`merge_windows.py` 의 입력은 줄마다 `시작 끝`(정수, 시작 ≤ 끝, 정렬 안 됨)입니다. 겹치거나, 하나가 다른 것을 품거나, **맞닿은(앞의 끝 = 뒤의 시작)** 구간은 하나로 합칩니다. '
    '합친 구간을 시작순으로 `시작 끝` 꼴로 한 줄씩 출력하세요. 입력이 비었으면 아무것도 출력하지 않습니다.\n\n'
    '예시 입력의 답은 `1 6`, `8 13`, `15 18` 입니다.',
    '시작순으로 정렬하고, 결과의 마지막 구간과 비교해 `시작 <= 마지막 끝` 이면 끝을 `max` 로 늘이고 아니면 새로 붙이세요. 정렬 없이 겹치는 쌍을 찾아 합치기를 되풀이하면 20만 개에서 끝나지 않습니다.',
    "cat > /root/algo/merge_windows.py <<'EOF'\nimport sys\n\niv = sorted(tuple(map(int, x.split())) for x in sys.stdin.read().split('\\n') if x.strip())\nout = []\nfor s, e in iv:\n    if out and s <= out[-1][1]:\n        out[-1][1] = max(out[-1][1], e)\n    else:\n        out.append([s, e])\n"
    "for s, e in out:\n    print(s, e)\nEOF\n"
    "python3 /root/algo/merge_windows.py < /root/algo/merge_windows_example.txt\n\n"
    "# 정렬 O(N log N) + 한 번 훑기 O(N). 맞닿은 것을 따로 두려면 <= 를 < 로 바꾼다\n"
    "# 품는 구간(1 10 다음 2 3)에서 끝을 e 로 덮어쓰면 1 3 으로 줄어든다. max 가 그 실수를 막는다")

lab(ROOMS, '필요한 회의실 수',
    '`min_rooms.py` 의 입력은 줄마다 회의 `시작 끝`(정수, 시작 < 끝)입니다. 회의는 [시작, 끝) 이라 **끝나는 시각에 같은 방에서 다음 회의를 시작할 수 있습니다**. '
    '모든 회의를 열려면 회의실이 최소 몇 개 필요한지 출력하세요. 입력이 비었으면 `0` 입니다.\n\n'
    '예시 입력의 답은 `2` 입니다.',
    '시작은 `(시각, +1)`, 끝은 `(시각, -1)` 로 펼쳐 정렬하고, 차례로 더한 값의 최댓값이 답입니다. 같은 시각에 -1 이 먼저 와야 "끝나는 시각에 다음 회의" 가 한 방으로 셈해집니다(튜플 정렬이 그렇게 해 줍니다). '
    '끝 시각을 힙에 넣고 가장 이른 끝과 비교하는 방법도 됩니다.',
    "cat > /root/algo/min_rooms.py <<'EOF'\nimport sys\n\nev = []\nfor x in sys.stdin.read().split('\\n'):\n    if x.strip():\n        s, e = map(int, x.split())\n        ev.append((s, 1))\n        ev.append((e, -1))\nev.sort()\ncur = best = 0\nfor _, d in ev:\n    cur += d\n    best = max(best, cur)\nprint(best)\nEOF\n"
    "python3 /root/algo/min_rooms.py < /root/algo/min_rooms_example.txt\n\n"
    "# 필요한 방 수 = 동시에 열린 회의 수의 최댓값. O(N log N)\n"
    "# 다른 풀이: 시작순으로 보며 heapq 에 끝 시각을 넣고, 가장 이른 끝 <= 지금 시작이면 heappop(방 재사용). 힙 크기의 최댓값이 답")

lab(JOBS, '겹치지 않게 작업 최대로 넣기',
    '`max_jobs.py` 의 입력은 줄마다 배치 작업 `시작 끝`(정수, 시작 < 끝)입니다. 서버 한 대에서 겹치지 않게 돌릴 수 있는 **작업 수의 최댓값**을 출력하세요. '
    '한 작업이 끝나는 시각에 다음 작업을 시작할 수 있습니다. 입력이 비었으면 `0` 입니다.\n\n'
    '예시 입력의 답은 `4` 입니다(예: 1-4, 5-7, 8-11, 12-16).',
    '**끝나는 시각순**으로 정렬하고, 마지막으로 고른 작업의 끝 이후(`시작 >= 끝`)에 시작하는 작업을 만날 때마다 고르세요. 시작순이나 길이순으로 고르면 틀리는 입력이 숨은 입력에 있습니다.',
    "cat > /root/algo/max_jobs.py <<'EOF'\nimport sys\n\niv = [tuple(map(int, x.split())) for x in sys.stdin.read().split('\\n') if x.strip()]\niv.sort(key=lambda t: t[1])\ncnt = 0\nend = None\nfor s, e in iv:\n    if end is None or s >= end:\n        cnt += 1\n        end = e\nprint(cnt)\nEOF\n"
    "python3 /root/algo/max_jobs.py < /root/algo/max_jobs_example.txt\n\n"
    "# 가장 일찍 끝나는 것을 고르면 남은 시간이 가장 많다. 어떤 최적 해의 첫 작업도 이것으로 바꿔 끼울 수 있어 탐욕이 최적이다\n"
    "# 작업마다 가치(우선순위)가 다르면 탐욕이 틀리고, 끝순 정렬 + bisect + 동적 계획법(가중 구간 스케줄링)을 쓴다")

lab(FREE, '모두가 비는 첫 시간',
    '`first_free.py` 의 입력 첫 줄은 `하루시작 하루끝 필요길이`(분), 다음 줄부터 팀원들의 바쁜 일정 `시작 끝`(정렬 안 됨, 겹칠 수 있음)입니다. '
    '하루 안에서 아무 일정과도 겹치지 않는 **길이 필요길이 이상의 빈 시간 중 가장 이른 시작**을 출력하세요. 일정의 끝 시각부터는 비어 있고, 회의는 하루끝까지 끝나야 합니다. 없으면 `none` 입니다.\n\n'
    '예시 입력(09:00~18:00 을 분으로, 60분 필요)의 답은 `800` 입니다.',
    '일정을 시작순으로 정렬하고, "지금까지 바쁜 끝" `t` 를 하루시작에서 출발해 일정마다 `max(t, 끝)` 으로 늘이세요. 다음 일정의 시작(하루끝보다 늦으면 하루끝)과 `t` 사이가 필요길이 이상이면 `t` 가 답입니다. 마지막엔 하루끝과의 틈도 봅니다. '
    '분마다 모든 일정을 확인하면 하루가 1억 분인 큰 입력에서 끝나지 않습니다.',
    "cat > /root/algo/first_free.py <<'EOF'\nimport sys\n\nlines = sys.stdin.read().split('\\n')\nday_s, day_e, need = map(int, lines[0].split())\niv = sorted(tuple(map(int, x.split())) for x in lines[1:] if x.strip())\nt = day_s\nans = None\n"
    "for s, e in iv:\n    if min(s, day_e) - t >= need:\n        ans = t\n        break\n    t = max(t, e)\nif ans is None and day_e - t >= need:\n    ans = t\nprint(ans if ans is not None else 'none')\nEOF\n"
    "python3 /root/algo/first_free.py < /root/algo/first_free_example.txt\n\n"
    "# 합치기와 같은 뼈대: 시작순으로 보며 '바쁜 끝'만 들고 간다. 틈이 처음 충분해지는 곳이 답\n"
    "# 틈의 끝은 min(다음 시작, 하루끝)이다. 하루끝 뒤에 시작하는 일정 앞의 틈을 그대로 쓰면 하루를 넘는 회의를 답으로 낸다")

b.choice('작업마다 가치가 다르면',
         '배치 작업마다 **우선순위 점수**가 있고, 겹치지 않게 골라 점수 합을 가장 크게 하려 합니다. 끝나는 시각순 탐욕(작업 수 최대에 쓰던 방법)을 그대로 쓰면 어떻게 될까요?',
         '점수 100 인 긴 작업 하나와, 그 안에 든 점수 1 인 짧은 작업 셋을 떠올려 보세요.',
         ['점수가 큰 긴 작업을 놓쳐 틀릴 수 있다', '개수 때처럼 언제나 최적이다', '점수가 모두 같을 때만 틀린다', '정렬만 시작순으로 바꾸면 최적이다'], 0,
         '끝순 탐욕은 "개수"를 최대로 할 때만 증명됩니다. 짧은 작업 셋(합 3)을 고르느라 점수 100 짜리를 놓칩니다. 가치가 있으면 끝순 정렬 뒤 "이 작업을 고르면 직전에 겹치지 않는 작업까지의 최선 + 이 점수" 를 bisect 로 찾아 '
         '표를 채우는 동적 계획법을 씁니다. 시작순으로 바꿔도 탐욕은 여전히 틀립니다.')

b.fill('끝나는 시각으로 정렬',
       '작업 `(시작, 끝)` 목록에서 겹치지 않게 가장 많이 고르려고 먼저 정렬합니다. 빈칸을 고르세요.',
       '고르는 기준은 "가장 일찍 끝나는 것"입니다.',
       'jobs.sort(key=lambda j: j[{0}])',
       ['1', '0', '-2', '2'], [0],
       '`j[1]` 이 끝 시각입니다. `j[0]`·`j[-2]` 는 시작 시각이라 하루 종일 걸리는 이른 작업을 먼저 골라 틀리고, `j[2]` 는 범위 밖입니다. 끝이 같을 때의 순서는 결과 개수에 영향이 없습니다.')

if __name__ == '__main__':
    preview(b)
