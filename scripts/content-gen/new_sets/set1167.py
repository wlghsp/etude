import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from algo_lab import Lab
# 세트 1167: 알고리즘 단원 135(스택과 큐) 코드 실습 2 — 1161 뒤. 코드 실습만 4개.
# 근거: 2026-12-13 Jiho "진행"(알고리즘 실습 비율 38.9% → 45% 이상, 코드 실습 세트 4개 1166~1169). 명세 docs/specs/spec_algorithm_category.md.
# 샌드박스 linux(python3 3.10). 학습자는 /root/algo/<이름>.py 를 처음부터 쓰고(뼈대만), 채점은 algo_lab.Lab 이 숨은 입력·큰 입력으로 돌린다.
# 실습만 있는 세트라 emit 은 --rewrite 로 만든다.
# 겹침: 1161 은 괄호 검사·다음 높은 날(단조 스택)·윈도 최댓값(단조 덱)·경로 정리, 1151 round_robin 은 덱 큐. 여기서는 연산자 우선순위가 있는 계산(스택 둘),
#   가장 큰 직사각형(단조 스택으로 넓이), 작업자 K 명의 대기열(큐 + 힙), 실행 취소·다시 실행(스택 둘)을 다룬다.
# calc 의 큰 입력은 괄호가 5000 겹이라 eval()·재귀 하강 파서가 깊이 한계로 떨어진다(1160 의 깊은 재귀와 이어짐).
# 큰 입력 실측(2026-12-13, etude-linux·1 CPU, 한도 3초)은 각 Lab 주석.

# 실측: 바른 풀이 큰 입력 조건 전체 약 0.4초, eval() 은 괄호 깊이 한계로 오류, 재귀 파서는 RecursionError
CALC = Lab('calc', r'''
import random, re
PREC = {'+': 1, '-': 1, '*': 2, '/': 2}
def ap(nums, op):
    b = nums.pop(); a = nums.pop()
    if op == '+': nums.append(a + b)
    elif op == '-': nums.append(a - b)
    elif op == '*': nums.append(a * b)
    else:
        q = abs(a) // abs(b)
        nums.append(q if (a >= 0) == (b > 0) else -q)
def ev(s):
    nums, ops = [], []
    for t in re.findall(r'\d+|[-+*/()]', s):
        if t.isdigit(): nums.append(int(t))
        elif t == '(': ops.append(t)
        elif t == ')':
            while ops[-1] != '(': ap(nums, ops.pop())
            ops.pop()
        else:
            while ops and ops[-1] != '(' and PREC[ops[-1]] >= PREC[t]: ap(nums, ops.pop())
            ops.append(t)
    while ops: ap(nums, ops.pop())
    return nums[0]
def solve(inp):
    return '\n'.join(str(ev(x)) for x in inp.split('\n') if x.strip())
def expr(r, depth):
    if depth <= 0 or r.random() < 0.3: return str(r.randint(1, 50))
    k = r.random()
    a, b = expr(r, depth - 1), expr(r, depth - 1)
    op = r.choice('+-*/')
    return f'({a} {op} {b})' if k < 0.5 else f'{a} {op} {b}'
def cases():
    r = random.Random(11671)
    cs = ['7\n', '1 + 2 * 3\n', '(1 + 2) * 3\n', '10 - 4 - 3\n', '100 / 10 / 5\n', '7 / 2\n3 - 10 / 3\n(3 - 10) / 3\n', '2*(3+(4-1))*2\n', '  8 /  3 *3\n']
    ok = []
    while len(ok) < 100:
        e = expr(r, 4)
        try:
            ev(e); ok.append(e)
        except ZeroDivisionError:
            pass
    cs.append(''.join(e + '\n' for e in ok))
    return cs
def big():
    r = random.Random(11672)
    d = 5000
    s = '(' * d + '1' + ''.join(f' {r.choice("+-*")} {r.randint(1, 9)})' for _ in range(d))
    flat = ' + '.join(f'{r.randint(1, 99)} * {r.randint(1, 99)} - {r.randint(1, 99)} / {r.randint(1, 9)}' for _ in range(40000))
    return s + '\n' + flat + '\n'
''', '2 + 3 * 4\n(2 + 3) * 4\n20 / 6 - 1\n18 - (4 - 1) * 5\n(1 + 2) * (3 + 4) - 5\n', big_limit=3)

# 실측: 바른 풀이 큰 입력 조건 전체 약 0.4초, 날마다 좌우로 넓히는 풀이는 timeout 30
RECT = Lab('largest_rect', r'''
import random
def solve(inp):
    hs = [int(x) for x in inp.split('\n') if x.strip()]
    st = []; best = 0
    for i, h in enumerate(hs + [0]):
        start = i
        while st and st[-1][1] >= h:
            j, hh = st.pop(); best = max(best, hh * (i - j)); start = j
        st.append((start, h))
    return str(best)
def cases():
    r = random.Random(11673)
    cs = ['', '5\n', '2\n2\n2\n', '1\n2\n3\n4\n5\n', '5\n4\n3\n2\n1\n', '2\n1\n5\n6\n2\n3\n', '0\n0\n3\n0\n']
    cs += [''.join(f'{r.randint(0, 10)}\n' for _ in range(40)), ''.join(f'{r.randint(0, 1000)}\n' for _ in range(3000))]
    return cs
def big():
    r = random.Random(11674)
    n = 200000
    return ''.join(f'{100000 + i // 4 + r.randint(0, 3)}\n' for i in range(n))
''', '40\n70\n65\n90\n30\n80\n85\n20\n', big_limit=3)

# 실측: 바른 풀이 큰 입력 조건 전체 약 0.7초, 작업마다 작업자 전부를 훑는 풀이는 timeout 30
POOL = Lab('worker_pool', r'''
import random, heapq
def solve(inp):
    ls = inp.split('\n')
    k = int(ls[0])
    free = [0] * k
    out = []
    for x in ls[1:]:
        if not x.strip(): continue
        a, d = map(int, x.split())
        t = heapq.heappop(free)
        s = max(a, t)
        out.append(str(s))
        heapq.heappush(free, s + d)
    return '\n'.join(out)
def gen(r, k, n, gap, dur):
    t = 0; rows = []
    for _ in range(n):
        t += r.randint(0, gap); rows.append(f'{t} {r.randint(1, dur)}')
    return f'{k}\n' + '\n'.join(rows) + '\n'
def cases():
    r = random.Random(11675)
    cs = ['3\n', '1\n0 5\n', '1\n0 5\n1 2\n10 1\n', '2\n0 5\n0 5\n0 5\n', '3\n4 1\n4 1\n4 1\n4 1\n', '2\n0 10\n1 1\n2 1\n3 1\n']
    cs += [gen(r, 3, 40, 3, 10), gen(r, 50, 3000, 2, 120)]
    return cs
def big():
    return gen(random.Random(11676), 5000, 200000, 1, 12000)
''', '2\n0 5\n1 3\n2 4\n4 1\n9 2\n', big_limit=3)

# 실측: 바른 풀이 큰 입력 조건 전체 약 0.4초, 상태마다 문서 전체를 복사해 두는 풀이는 메모리 초과(512MiB, 1초 안에 죽음)
UNDO = Lab('undo_redo', r'''
import random
def solve(inp):
    doc = []; undo = []; redo = []
    def do(op, arg):
        if op == 'type':
            doc.extend(arg); return ('del', len(arg))
        n = min(arg, len(doc)); cut = doc[len(doc) - n:]; del doc[len(doc) - n:]
        return ('type', ''.join(cut))
    for x in inp.split('\n'):
        if not x.strip(): continue
        c, _, rest = x.partition(' ')
        if c == 'type':
            undo.append(do('type', rest)); redo.clear()
        elif c == 'del':
            undo.append(do('del', int(rest))); redo.clear()
        elif c == 'undo' and undo:
            redo.append(do(*undo.pop()))
        elif c == 'redo' and redo:
            undo.append(do(*redo.pop()))
    return ''.join(doc)
def gen(r, n, w):
    rows = []
    for _ in range(n):
        k = r.random()
        if k < 0.5: rows.append('type ' + ''.join(r.choice('abcxyz_') for _ in range(r.randint(1, w))))
        elif k < 0.65: rows.append(f'del {r.randint(1, w * 2)}')
        elif k < 0.85: rows.append('undo')
        else: rows.append('redo')
    return '\n'.join(rows) + '\n'
def cases():
    r = random.Random(11677)
    cs = ['undo\nredo\n', 'type abc\n', 'type abc\nundo\n', 'type abc\nundo\nredo\n', 'type ab\ntype cd\ndel 3\nundo\n', 'type ab\ndel 9\nundo\nundo\nredo\nredo\n',
          'type a\nundo\ntype b\nredo\n', 'type x\ntype y\nundo\nundo\nundo\nredo\n', 'type a b\ntype  x\ndel 2\nundo\n', 'del 5\ntype ab\nundo\nundo\nredo\n']
    cs += [gen(r, 40, 3), gen(r, 3000, 6)]
    return cs
def big():
    r = random.Random(11678)
    rows = ['type ' + ''.join(r.choice('abcdef') for _ in range(8)) for _ in range(60000)]
    for _ in range(70000):
        rows.append(r.choice(['undo', 'redo', 'undo', 'redo', 'type zz', 'del 3']))
    return '\n'.join(rows) + '\n'
''', 'type hello\ntype _world\ndel 3\nundo\nundo\nredo\ntype !\nredo\n', big_limit=3)

b = SetBuilder(1167, '스택과 큐로 풀기 2: 계산기, 가장 큰 직사각형, 작업자 대기열, 실행 취소',
               '빈 python3 파일에서 시작해 스택·큐 프로그램을 더 씁니다. 곱셈이 덧셈보다 먼저인 계산식(스택 두 개, 괄호 5000 겹), 사용량 막대에서 가장 큰 직사각형(단조 스택), '
               '작업자 K 명이 먼저 온 작업부터 맡는 대기열의 시작 시각(큐와 힙), 실행 취소·다시 실행(스택 두 개)을 구하고, 숨은 입력과 큰 입력(3초 한도)으로 채점합니다.',
               'linux', '알고리즘', 135, 125, '🧱',
               [{"title": "Python 문서: 리스트를 스택으로 쓰기", "url": "https://docs.python.org/3/tutorial/datastructures.html#using-lists-as-stacks"},
                {"title": "Python 문서: heapq", "url": "https://docs.python.org/3/library/heapq.html"}], 1167)
b.use_case = '계산식 해석, 막대그래프의 가장 긴 고른 구간, 작업자 대기열, 되돌리기 기록처럼 도구 속에 숨은 스택·큐를 직접 만들 수 있어요.'

INTRO = ('\n\n파일 `{p}` 에 입력을 읽는 뼈대만 있습니다. 예시 입력은 `{e}`, 실행은 `python3 {p} < {e}` 입니다. '
         '채점은 예시 입력, 숨은 입력 여러 개(빈 입력·경계 포함), **큰 입력(3초 한도)** 으로 돌립니다.')


def lab(L, title, desc, hint, sol):
    b.nt(title, desc + INTRO.format(p=L.path, e=L.ex_path), hint, sol, L.setup(), L.checks(chk))


lab(CALC, '곱셈이 먼저인 계산기',
    '`calc.py` 의 입력은 줄마다 계산식입니다. 0 이상의 정수, `+ - * /`, 괄호, 공백만 나옵니다(음수 부호로 쓰는 `-` 는 없음, 0 으로 나누는 일 없음). '
    '줄마다 값을 출력하세요. `*`·`/` 가 `+`·`-` 보다 먼저이고, 같은 우선순위는 **왼쪽부터** 계산합니다. `/` 는 **0 쪽으로 버리는** 정수 나눗셈입니다(`7 / 2` 는 3, `(3 - 10) / 3` 은 -2).\n\n'
    '예시 입력의 답은 `14`, `20`, `2`, `3`, `16` 입니다.',
    '숫자 스택과 연산자 스택을 두고, 연산자를 넣기 전에 스택 맨 위 연산자의 우선순위가 **같거나 높으면** 먼저 계산하세요(같을 때도 계산해야 왼쪽부터가 됩니다). `(` 는 그냥 넣고, `)` 를 만나면 `(` 까지 계산합니다. '
    '파이썬 `//` 는 음수에서 아래로 버리므로(-7 // 3 = -3) 부호를 따로 처리합니다. `eval()` 은 큰 입력의 깊은 괄호에서 오류가 납니다.',
    "cat > /root/algo/calc.py <<'EOF'\nimport sys, re\n\nPREC = {'+': 1, '-': 1, '*': 2, '/': 2}\n\ndef apply(nums, op):\n    b = nums.pop()\n    a = nums.pop()\n    if op == '+':\n        nums.append(a + b)\n    elif op == '-':\n        nums.append(a - b)\n    elif op == '*':\n        nums.append(a * b)\n"
    "    else:\n        q = abs(a) // abs(b)\n        nums.append(q if (a >= 0) == (b > 0) else -q)\n\n"
    "def ev(s):\n    nums, ops = [], []\n    for t in re.findall(r'\\d+|[-+*/()]', s):\n        if t.isdigit():\n            nums.append(int(t))\n        elif t == '(':\n            ops.append(t)\n        elif t == ')':\n            while ops[-1] != '(':\n                apply(nums, ops.pop())\n            ops.pop()\n"
    "        else:\n            while ops and ops[-1] != '(' and PREC[ops[-1]] >= PREC[t]:\n                apply(nums, ops.pop())\n            ops.append(t)\n    while ops:\n        apply(nums, ops.pop())\n    return nums[0]\n\n"
    "for line in sys.stdin.read().split('\\n'):\n    if line.strip():\n        print(ev(line))\nEOF\n"
    "python3 /root/algo/calc.py < /root/algo/calc_example.txt\n\n"
    "# 다익스트라의 '조차장(shunting-yard)' 방식. 토큰마다 넣고 빼기라 O(N), 괄호 깊이와 상관없이 재귀가 없다\n"
    "# '>=' 를 '>' 로 쓰면 10 - 4 - 3 이 10 - (4 - 3) = 9 가 된다(왼쪽부터 계산 규칙이 깨짐)")

lab(RECT, '사용량 막대에서 가장 큰 직사각형',
    '`largest_rect.py` 의 입력은 하루 한 줄씩 그날의 최소 여유 용량(정수, 0 이상)입니다. 막대그래프로 그렸을 때 **연속된 날들 위에 놓을 수 있는 가장 큰 직사각형의 넓이**를 출력하세요. '
    '직사각형 높이는 그 날들 중 가장 낮은 막대 높이이고, 넓이는 `높이 × 날 수` 입니다. 입력이 비었으면 `0` 입니다.\n\n'
    '예시 입력의 답은 `210` 입니다(1~7번째 날, 가장 낮은 높이 30 × 7일).',
    '스택에 `(시작 위치, 높이)` 를 높이가 늘어나는 순서로 쌓으세요. 새 막대가 맨 위보다 낮거나 같으면 꺼내며 `꺼낸 높이 × (지금 위치 - 시작 위치)` 로 넓이를 재고, 새 막대의 시작 위치를 마지막으로 꺼낸 시작으로 당깁니다. '
    '끝에 높이 0 막대를 하나 붙이면 남은 것이 모두 꺼내집니다. 날마다 좌우로 넓히면 20만 일에서 O(N²) 입니다.',
    "cat > /root/algo/largest_rect.py <<'EOF'\nimport sys\n\nhs = [int(x) for x in sys.stdin.read().split('\\n') if x.strip()]\nstack = []\nbest = 0\nfor i, h in enumerate(hs + [0]):\n    start = i\n"
    "    while stack and stack[-1][1] >= h:\n        j, hh = stack.pop()\n        best = max(best, hh * (i - j))\n        start = j\n    stack.append((start, h))\nprint(best)\nEOF\n"
    "python3 /root/algo/largest_rect.py < /root/algo/largest_rect_example.txt\n\n"
    "# 막대마다 한 번 넣고 한 번 빼서 O(N). 꺼내는 순간 '이 높이로 왼쪽·오른쪽 끝'이 정해진다\n"
    "# 1161 의 '다음 높은 날' 과 같은 단조 스택이다. 이번엔 꺼낼 때 넓이를 잰다")

lab(POOL, '작업자 K 명의 대기열',
    '`worker_pool.py` 의 입력 첫 줄은 작업자 수 K, 다음 줄부터 **도착 순서대로** 작업 `도착시각 걸리는시간`(정수, 도착시각은 줄 순서대로 커지거나 같음)입니다. 작업은 도착 순서대로 줄을 서고, 맨 앞 작업은 작업자가 하나라도 비면(그 시각 이후) 바로 시작합니다. '
    '작업자는 일이 끝나는 시각에 바로 다음 작업을 받을 수 있습니다. 작업마다 **시작 시각**을 한 줄씩 출력하세요.\n\n'
    '예시 입력(K=2)의 답은 `0 1 4 5 9` 를 한 줄씩 쓴 것입니다.',
    '작업자들이 비는 시각을 최소 힙에 넣어 두고, 작업마다 가장 먼저 비는 시각을 꺼내 `시작 = max(도착, 비는 시각)` 으로 정한 뒤 `시작 + 걸리는시간` 을 다시 넣으세요. 줄은 입력 순서 그대로가 큐입니다. '
    '작업마다 작업자 K 명을 다 훑으면 작업 20만 × 작업자 5천입니다.',
    "cat > /root/algo/worker_pool.py <<'EOF'\nimport sys, heapq\n\nlines = sys.stdin.read().split('\\n')\nk = int(lines[0])\nfree = [0] * k\nout = []\nfor x in lines[1:]:\n    if not x.strip():\n        continue\n    a, d = map(int, x.split())\n"
    "    t = heapq.heappop(free)\n    s = max(a, t)\n    out.append(str(s))\n    heapq.heappush(free, s + d)\nprint('\\n'.join(out))\nEOF\n"
    "python3 /root/algo/worker_pool.py < /root/algo/worker_pool_example.txt\n\n"
    "# 작업마다 O(log K). 줄(FIFO 큐)과 '가장 먼저 비는 작업자'(힙)를 함께 쓰는 시뮬레이션\n"
    "# 처음에 모든 작업자가 0 에 비어 있다고 넣으면 빈 작업자를 따로 다루지 않아도 된다")

lab(UNDO, '실행 취소와 다시 실행',
    '`undo_redo.py` 의 입력은 줄마다 편집 명령입니다. 처음 문서는 비어 있습니다.\n\n'
    '- `type 글자들`: 문서 끝에 글자들을 붙입니다(공백 뒤 줄 끝까지, 공백 포함).\n'
    '- `del N`: 문서 끝에서 N 글자를 지웁니다(문서가 더 짧으면 있는 만큼). 지운 것이 없어도 명령 한 번으로 셉니다(그 undo 는 아무것도 바꾸지 않고 한 번이 소비됨).\n'
    '- `undo`: 마지막으로 한(또는 다시 실행한) `type`·`del` 을 되돌립니다. 되돌릴 것이 없으면 아무 일도 없습니다.\n'
    '- `redo`: 마지막으로 되돌린 것을 다시 합니다. 새 `type`·`del` 을 하면 다시 실행할 것은 모두 사라집니다.\n\n'
    '모든 명령이 끝난 뒤 문서를 한 줄로 출력하세요(비었으면 빈 줄).\n\n'
    '예시 입력의 답은 `hello_world!` 입니다(마지막 `redo` 는 그 앞의 `type !` 때문에 할 것이 없음).',
    '되돌리기 스택에는 **그 명령을 되돌리는 명령**(type 이면 같은 글자 수의 del, del 이면 지운 글자의 type)을 넣으세요. undo 는 꺼내서 실행하고, 그 실행을 되돌리는 명령을 다시 실행 스택에 넣습니다. redo 는 그 반대입니다. '
    '상태마다 문서 전체를 복사해 두면 문서가 길어질 때 큰 입력에서 느립니다. 문서는 글자 리스트로 두고 끝에서만 붙이고 지우세요.',
    "cat > /root/algo/undo_redo.py <<'EOF'\nimport sys\n\ndoc, undo, redo = [], [], []\n\ndef do(op, arg):\n    # op 를 실행하고, 그것을 되돌리는 명령을 돌려준다\n    if op == 'type':\n        doc.extend(arg)\n        return ('del', len(arg))\n    n = min(arg, len(doc))\n    cut = doc[len(doc) - n:]\n    del doc[len(doc) - n:]\n    return ('type', ''.join(cut))\n\n"
    "for x in sys.stdin.read().split('\\n'):\n    if not x.strip():\n        continue\n    c, _, rest = x.partition(' ')\n    if c == 'type':\n        undo.append(do('type', rest))\n        redo.clear()\n    elif c == 'del':\n        undo.append(do('del', int(rest)))\n        redo.clear()\n"
    "    elif c == 'undo' and undo:\n        redo.append(do(*undo.pop()))\n    elif c == 'redo' and redo:\n        undo.append(do(*redo.pop()))\nprint(''.join(doc))\nEOF\n"
    "python3 /root/algo/undo_redo.py < /root/algo/undo_redo_example.txt\n\n"
    "# 상태 대신 '되돌리는 명령'을 쌓으면 기록 하나가 바뀐 글자 수만큼만 든다(명령 패턴). 편집기·DB 트랜잭션 로그가 같은 생각이다\n"
    "# del 이 문서보다 길 때 실제로 지운 글자만 기록해야 undo 가 정확하다")

if __name__ == '__main__':
    preview(b)
