import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from algo_lab import Lab, quest
# 세트 1172: 알고리즘 단원 134(투 포인터와 윈도우) 코드 실습 2 — 1159 뒤. 코드 실습만 4개(퀴즈 없음, 1166 과 같은 모양).
# 근거: 2026-12-15 Jiho 작업량 늘리기(알고리즘 세트 추가). 명세 docs/specs/spec_algorithm_category.md, 문제 글 형식 docs/specs/spec_code_editor_quests.md.
# 샌드박스 linux(python3 3.10). 학습자는 /root/algo/<이름>.py 를 처음부터 쓰고(뼈대만), 채점은 algo_lab.Lab 이 숨은 입력·큰 입력으로 돌린다.
# 실습만 있는 세트라 emit 은 --rewrite 로 만든다(세 종류 규칙은 새 퀴즈 세트용).
# 겹침: 1158 은 가장 몰린 5분·오류 3번 이하 최장 구간(터미널), 1159 는 연속 K 분 합의 최대·사용자별 처리율 제한·모든 노드가 보고한 최단 구간·차이가 D 이하인 쌍(한 배열),
#   1169(단원 131)는 합이 K 인 구간·중복 없는 가장 긴 구간(해시). 여기서는 이동 평균이 임계를 넘고 내려온 시점(상태 변화 출력), 두 목록에서 합이 예산 이하인 조합 수(두 배열 양 끝 포인터),
#   합이 예산 B 이하인 연속 구간의 개수(조건을 어기는 동안 왼쪽을 당기고 끝마다 길이를 더해 세기), 합이 S 이상인 가장 짧은 연속 구간(조건을 만족하는 동안 왼쪽을 당김)을 다룬다.
#   fit_batches 는 리뷰 지적으로 range_requests(정적 누적 합 질의, 1170 range_traffic 과 같은 문제이고 단원 134 와 안 맞음)를 바꾼 것이다.
#   고른 이유: 가변 윈도우로 '개수'를 세는 것은 1158·1159·1161·1169·1178 의 최장·최단·최댓값·합이 K(해시)와 다른 셈법이고, shortest_burst 와 짝(어길 때 당김 vs 만족할 때 당김)을 이룬다.
#   시각 구간 요청 수 초과 후보는 1159 rate_limit·busiest_window 와 가까워 버렸다.
# 큰 입력 실측(2026-12-15, 이 컨테이너 python 3.13, 한도 3초)은 각 Lab 주석.

# 실측: 바른 풀이 큰 입력 약 0.15초, 분마다 최근 K 분을 다시 더하는 풀이는 timeout 30(40초에도 안 끝남)
MA = Lab('ma_alert', r'''
import random
def solve(inp):
    ls = inp.split('\n')
    n, k, t = map(int, ls[0].split())
    xs = [int(x) for x in ls[1:1 + n]]
    out, on, s = [], False, 0
    for i in range(n):
        s += xs[i]
        if i >= k: s -= xs[i - k]
        if i >= k - 1:
            now = s > t * k
            if now != on:
                out.append(f'{i + 1} {"ON" if now else "OFF"}')
                on = now
    return '\n'.join(out)
def gen(r, n, k, t, hi):
    return f'{n} {k} {t}\n' + ''.join(f'{r.randint(0, hi)}\n' for _ in range(n))
def cases():
    r = random.Random(11721)
    cs = ['1 1 50\n50\n', '1 1 50\n51\n', '3 3 10\n10\n10\n10\n', '3 3 10\n10\n10\n11\n', '5 1 5\n9\n1\n9\n9\n1\n',
          '4 2 60\n90\n90\n0\n0\n', '6 2 50\n10\n90\n10\n90\n100\n100\n']
    cs += [gen(r, 30, 3, 50, 100), gen(r, 2000, 20, 50, 100), gen(r, 500, 500, 40, 100)]
    return cs
def big():
    r = random.Random(11722)
    n, k, xs, hi = 300000, 30000, [], False
    while len(xs) < n:
        lv = r.randint(80, 92) if hi else r.randint(40, 60)
        xs += [min(100, max(0, lv + r.randint(-20, 20))) for _ in range(r.randint(40000, 70000))]
        hi = not hi
    return f'{n} {k} 70\n' + ''.join(f'{x}\n' for x in xs[:n])
''', '10 3 70\n50\n60\n90\n80\n70\n40\n95\n99\n90\n30\n', big_limit=3)

# 실측: 바른 풀이 큰 입력 약 0.12초, 모든 조합을 더해 보는 풀이는 timeout 30(40초에도 안 끝남)
BUDGET = Lab('budget_pairs', r'''
import random
def solve(inp):
    ls = inp.split('\n') + ['', '']
    budget = int(ls[0])
    a = sorted(int(x) for x in ls[1].split())
    b = sorted(int(x) for x in ls[2].split())
    total, j = 0, len(b)
    for x in a:
        while j and x + b[j - 1] > budget:
            j -= 1
        total += j
    return str(total)
def gen(r, n, m, hi, budget):
    return (f'{budget}\n' + ' '.join(str(r.randint(1, hi)) for _ in range(n)) + '\n' +
            ' '.join(str(r.randint(1, hi)) for _ in range(m)) + '\n')
def cases():
    r = random.Random(11723)
    cs = ['10\n\n\n', '10\n5\n\n', '10\n5\n5\n', '10\n5\n6\n', '100\n50 50 50\n50 50\n', '7\n1 2 3\n100 200\n', '20\n3 9 1 9\n11 2 11\n']
    cs += [gen(r, 20, 15, 50, 50), gen(r, 1500, 2000, 10000, 9000), gen(r, 1000, 1, 100, 60)]
    return cs
def big():
    return gen(random.Random(11724), 100000, 100000, 10 ** 6, 10 ** 6)
''', '100\n70 20 50 40\n30 60 10 80\n', big_limit=3)

# 실측: 바른 풀이 큰 입력 약 0.18초, 시작마다 예산을 넘을 때까지 오른쪽으로 더해 세는 풀이는 timeout 40(40초에도 안 끝남). 큰 입력 답 595122697(전체 묶음 수 약 200억의 일부)
PSUM = Lab('fit_batches', r'''
import random
def solve(inp):
    ls = inp.split('\n')
    budget = int(ls[0])
    xs = [int(x) for x in ls[1:] if x.strip()]
    total = s = left = 0
    for right, x in enumerate(xs):
        s += x
        while s > budget:
            s -= xs[left]
            left += 1
        total += right - left + 1
    return str(total)
def gen(r, n, budget, lo, hi):
    return f'{budget}\n' + ''.join(f'{r.randint(lo, hi)}\n' for _ in range(n))
def cases():
    r = random.Random(11729)
    cs = ['10\n', '10\n10\n', '10\n11\n', '5\n1\n1\n1\n1\n1\n', '6\n3\n3\n3\n', '4\n5\n1\n5\n1\n1\n9\n',
          '100\n100\n1\n100\n', '1\n2\n2\n2\n']
    cs += [gen(r, 40, 120, 1, 60), gen(r, 3000, 20000, 1, 1000), gen(r, 500, 10 ** 9, 1, 10), gen(r, 2000, 50, 40, 200)]
    return cs
def big():
    return gen(random.Random(11730), 200000, 1500000, 1, 1000)
''', '60\n20\n10\n30\n40\n5\n15\n', big_limit=3)

# 실측: 바른 풀이 큰 입력 약 0.12초, 시작마다 S 가 될 때까지 오른쪽으로 더하는 풀이는 timeout 30(40초에도 안 끝남)
BURST = Lab('shortest_burst', r'''
import random
def solve(inp):
    ls = inp.split('\n')
    need = int(ls[0])
    xs = [int(x) for x in ls[1:] if x.strip()]
    s = left = 0
    best = None
    for right, x in enumerate(xs):
        s += x
        while s >= need:
            if best is None or right - left + 1 < best[0]:
                best = (right - left + 1, left + 1)
            s -= xs[left]
            left += 1
    return '0' if best is None else f'{best[0]} {best[1]}'
def gen(r, n, need, hi):
    return f'{need}\n' + ''.join(f'{r.randint(0, hi)}\n' for _ in range(n))
def cases():
    r = random.Random(11727)
    cs = ['5\n', '5\n5\n', '5\n4\n', '10\n3\n3\n3\n', '10\n3\n3\n3\n1\n', '6\n0\n6\n0\n6\n', '8\n5\n3\n1\n7\n4\n4\n',
          '1\n0\n0\n0\n']
    cs += [gen(r, 40, 300, 100), gen(r, 3000, 50000, 1000), gen(r, 500, 10 ** 9, 10)]
    return cs
def big():
    return gen(random.Random(11728), 200000, 2000000, 1000)
''', '1000\n200\n300\n100\n600\n50\n400\n600\n100\n900\n', big_limit=3)

b = SetBuilder(1172, '윈도우로 풀기 2: 이동 평균 경보, 예산 안의 조합 수, 점검 시간 안의 연속 묶음 수, 합이 S 이상인 가장 짧은 구간',
               '편집기에 파이썬 코드를 써서 구간을 밀거나 양 끝에서 좁히는 프로그램을 더 씁니다. 최근 K 분 평균이 임계를 넘고 내려온 시점, 두 비용 목록에서 합이 예산 이하인 조합 수, '
               '점검 시간 안에 끝나는 연속 작업 묶음의 수, 전송량 합이 S 이상인 가장 짧은 연속 구간을 구하고, 숨은 입력과 큰 입력(3초 한도)으로 채점합니다.',
               'linux', '알고리즘', 134, 105, '🧮',
               [{"title": "Python 문서: itertools.accumulate", "url": "https://docs.python.org/3/library/itertools.html#itertools.accumulate"},
                {"title": "Python 문서: bisect", "url": "https://docs.python.org/3/library/bisect.html"}], 1172)
b.use_case = '모니터링 경보, 비용 조합, 점검 시간 배치처럼 구간과 쌍을 묻는 계산을 데이터가 수십만 개여도 한 번 훑는 시간에 낼 수 있어요.'


def lab(L, title, desc, hint, sol):
    quest(b, chk, L, title, desc, hint, sol)


lab(MA, '평균 CPU 경보가 켜지고 꺼진 때',
    '`ma_alert.py` 의 입력 첫 줄은 `N K T`(1 ≤ K ≤ N), 다음 N 줄은 1분부터 N분까지 분마다의 CPU 사용률(정수)입니다. K분부터 매 분, **그 분까지 최근 K 분의 평균**이 T 보다 크면 경보가 켜진 상태, 아니면 꺼진 상태입니다. '
    '평균이 정확히 T 이면 꺼진 상태입니다.\n\n'
    '처음에는 꺼져 있다고 보고, **상태가 바뀐 분만** `분 ON` 또는 `분 OFF` 로 한 줄씩 출력하세요(바뀐 적이 없으면 아무것도 출력하지 않습니다).\n\n'
    '예시 입력(K=3, T=70)의 답은 `4 ON`, `6 OFF`, `8 ON` 입니다(4분 평균 230/3, 6분 평균 190/3, 8분 평균 234/3).',
    '최근 K 분의 합을 들고 다니며 한 분마다 새 값을 더하고 K 분 앞의 값을 빼세요. 평균을 나누지 않고 `합 > T × K` 로 비교하면 소수 걱정이 없습니다. '
    '분마다 최근 K 분을 다시 더하면 큰 입력(N=30만, K=3만)에서 시간이 모자랍니다. 지난 상태를 변수에 두고 다를 때만 출력합니다.',
    "cat > /root/algo/ma_alert.py <<'EOF'\nimport sys\n\nlines = sys.stdin.read().split('\\n')\nn, k, t = map(int, lines[0].split())\nxs = [int(x) for x in lines[1:1 + n]]\n"
    "on = False\ns = 0\nout = []\nfor i in range(n):\n    s += xs[i]\n    if i >= k:\n        s -= xs[i - k]\n    if i >= k - 1:\n        now = s > t * k\n        if now != on:\n            out.append(f'{i + 1} {\"ON\" if now else \"OFF\"}')\n            on = now\nprint('\\n'.join(out))\nEOF\n"
    "python3 /root/algo/ma_alert.py < /root/algo/ma_alert_example.txt\n\n"
    "# 한 분에 더하기 하나·빼기 하나라 전체 O(N). 평균 대신 합을 T*K 와 비교해 나눗셈을 없앴다\n"
    "# 순간값이 아니라 평균으로 경보를 내면 잠깐 튀는 값에 경보가 켜졌다 꺼지는 일(깜빡임)이 줄어든다. 켜는 기준과 끄는 기준을 다르게 두기도 한다")

lab(BUDGET, '예산 안에 드는 서버·스토리지 조합 수',
    '`budget_pairs.py` 의 입력 첫 줄은 월 예산, 둘째 줄은 서버 요금 목록, 셋째 줄은 스토리지 요금 목록입니다(공백으로 나뉜 양의 정수, 정렬 안 됨, 목록이 비어 있을 수 있음). '
    '서버 하나와 스토리지 하나를 고르는 조합 중 **두 요금의 합이 예산 이하인 조합의 수**를 출력하세요. 요금이 같은 항목도 서로 다른 항목으로 셉니다.\n\n'
    '예시 입력(예산 100)의 답은 `11` 입니다(서버 70 은 30·10 과, 20 은 넷 모두와, 50 은 30·10 과, 40 은 30·60·10 과).',
    '두 목록을 정렬하고, 서버 요금은 싼 것부터, 스토리지 쪽 포인터는 비싼 끝에서 시작하세요. 서버가 비싸질수록 짝이 될 수 있는 스토리지의 끝은 앞으로만 움직이니, '
    '합이 예산을 넘는 동안 포인터를 당기고 포인터 앞의 개수를 더하면 됩니다. 모든 조합을 더해 보면 10만 × 10만입니다.',
    "cat > /root/algo/budget_pairs.py <<'EOF'\nimport sys\n\nlines = sys.stdin.read().split('\\n') + ['', '']\nbudget = int(lines[0])\nservers = sorted(int(x) for x in lines[1].split())\nstorage = sorted(int(x) for x in lines[2].split())\n"
    "total = 0\nj = len(storage)\nfor x in servers:\n    while j and x + storage[j - 1] > budget:\n        j -= 1\n    total += j\nprint(total)\nEOF\n"
    "python3 /root/algo/budget_pairs.py < /root/algo/budget_pairs_example.txt\n\n"
    "# 정렬 O(N log N + M log M) + 두 포인터 O(N + M). 한 목록 안에서 쌍을 찾을 때와 달리 포인터가 두 목록에 하나씩 있다\n"
    "# 서버마다 bisect_right(storage, budget - x) 로 세어도 O(N log M) 으로 통과한다")

lab(PSUM, '점검 시간 안에 끝나는 연속 작업 묶음 수',
    '`fit_batches.py` 의 입력 첫 줄은 점검 시간 B(분, 양의 정수), 다음 줄부터 대기열 순서대로 작업마다 걸리는 분(양의 정수)입니다(작업이 없을 수도 있습니다). '
    '대기열에서 **연속한 작업 하나 이상**을 골라 한 번에 돌릴 때, **걸리는 분의 합이 B 이하인 묶음이 몇 가지인지** 출력하세요. 시작이나 끝이 다르면 다른 묶음입니다.\n\n'
    '예시 입력(B=60)의 답은 `12` 입니다(작업 하나씩 6가지, 둘씩 20+10·10+30·40+5·5+15 의 4가지, 셋씩 20+10+30·40+5+15 의 2가지).',
    '오른쪽 끝을 하나씩 늘리며 합을 더하고, 합이 B 를 넘는 **동안** 왼쪽 작업을 빼며 당기세요. 걸리는 분이 모두 양수라 왼쪽은 앞으로만 움직입니다. '
    '그러면 이 오른쪽 끝에서 끝나는 묶음은 왼쪽~오른쪽 사이에서 시작하는 것뿐이라 `오른쪽 - 왼쪽 + 1` 가지를 더하면 됩니다. '
    '시작마다 B 를 넘을 때까지 오른쪽으로 더해 세면 묶음 하나가 수천 개인 큰 입력(작업 20만 개)에서 시간이 모자랍니다.',
    "cat > /root/algo/fit_batches.py <<'EOF'\nimport sys\n\nlines = sys.stdin.read().split('\\n')\nbudget = int(lines[0])\njobs = [int(x) for x in lines[1:] if x.strip()]\n"
    "total = s = left = 0\nfor right, x in enumerate(jobs):\n    s += x\n    while s > budget:\n        s -= jobs[left]\n        left += 1\n    total += right - left + 1\nprint(total)\nEOF\n"
    "python3 /root/algo/fit_batches.py < /root/algo/fit_batches_example.txt\n\n"
    "# 작업 하나가 오른쪽으로 한 번 들어오고 왼쪽으로 한 번 나가 전체 O(N). 끝마다 '여기서 끝나는 묶음 수'를 더해 세는 것이 요점\n"
    "# 합이 B 이상인 가장 짧은 구간(다음 실습)과 달리 조건을 '어길' 때 당긴다. 음수가 섞이면 왼쪽을 당겨도 합이 줄지 않을 수 있어 틀린다(0 은 괜찮다)")

lab(BURST, '전송량이 S 바이트를 채운 가장 짧은 구간',
    '`shortest_burst.py` 의 입력 첫 줄은 S(양의 정수), 다음 줄부터 1초부터 차례로 초마다의 전송량(0 이상의 정수)입니다. **합이 S 이상인 가장 짧은 연속 구간**을 찾아 `길이 시작초` 를 출력하세요. '
    '시작초는 1부터 셉니다. 가장 짧은 구간이 여럿이면 **가장 이른 시작**, 그런 구간이 없으면 `0` 입니다.\n\n'
    '예시 입력(S=1000)의 답은 `2 6` 입니다(6~7초 400+600. 8~9초 100+900 도 길이 2 지만 더 늦다).',
    '오른쪽 끝을 늘리며 합을 더하고, 합이 S 이상인 **동안** 길이를 기록하고 왼쪽 값을 빼며 당기세요. 값이 0 이상이라 왼쪽을 당기면 합이 줄기만 해서, 왼쪽은 앞으로만 움직입니다. '
    '시작마다 S 가 될 때까지 오른쪽으로 더하면 구간이 수천 초 길이인 큰 입력에서 느립니다. 더 짧을 때만 바꾸면(`<`) 동점에서 이른 시작이 남습니다.',
    "cat > /root/algo/shortest_burst.py <<'EOF'\nimport sys\n\nlines = sys.stdin.read().split('\\n')\nneed = int(lines[0])\nxs = [int(x) for x in lines[1:] if x.strip()]\n"
    "s = left = 0\nbest = None\nfor right, x in enumerate(xs):\n    s += x\n    while s >= need:\n        if best is None or right - left + 1 < best[0]:\n            best = (right - left + 1, left + 1)\n        s -= xs[left]\n        left += 1\n"
    "print(0 if best is None else f'{best[0]} {best[1]}')\nEOF\n"
    "python3 /root/algo/shortest_burst.py < /root/algo/shortest_burst_example.txt\n\n"
    "# 값 하나가 오른쪽으로 한 번 들어오고 왼쪽으로 한 번 나가 전체 O(N)\n"
    "# 음수가 섞이면 왼쪽을 당겨도 합이 늘 수 있어 이 방법이 틀린다. 그때는 누적 합과 단조 덱을 쓴다")

if __name__ == '__main__':
    preview(b)
