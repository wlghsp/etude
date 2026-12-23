import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from algo_fn import fn
# 세트 1167: 알고리즘 단원 135(스택과 큐) 코드 실습 2 — 1161 뒤. 코드 실습만 4개.
# 근거: 2026-12-13 Jiho "진행"(알고리즘 실습 비율 38.9% → 45% 이상, 코드 실습 세트 4개 1166~1169). 명세 docs/specs/spec_algorithm_category.md.
# 샌드박스 linux(python3 3.10). 학습자는 solution 함수만 쓰고, 채점은 algo_fn 이 숨은 테스트·큰 입력으로 돌린다.
# 실습만 있는 세트라 emit 은 --rewrite 로 만든다.
# 겹침: 1161 은 괄호 검사·다음 높은 날(단조 스택)·윈도 최댓값(단조 덱)·경로 정리, 1151 round_robin 은 덱 큐. 여기서는 연산자 우선순위가 있는 계산(스택 둘),
#   가장 큰 직사각형(단조 스택으로 넓이), 작업자 K 명의 대기열(큐 + 힙), 실행 취소·다시 실행(스택 둘)을 다룬다.
# calc 의 큰 입력은 괄호가 5000 겹이라 eval()·재귀 하강 파서가 깊이 한계로 떨어진다(1160 의 깊은 재귀와 이어짐).
# 큰 입력 실측(2026-12-13, etude-linux·1 CPU, 한도 3초)은 각 Lab 주석.

# 실측: 바른 풀이 큰 입력 조건 전체 약 0.4초, eval() 은 괄호 깊이 한계로 오류, 재귀 파서는 RecursionError


b = SetBuilder(1167, '스택과 큐로 풀기 2: 계산기, 가장 큰 직사각형, 작업자 대기열, 실행 취소',
               '파이썬 solution 함수를 써서 스택·큐 문제를 더 풉니다. 곱셈이 덧셈보다 먼저인 계산식(스택 두 개, 괄호 5000 겹), 사용량 막대에서 가장 큰 직사각형(단조 스택), '
               '작업자 K 명이 먼저 온 작업부터 맡는 대기열의 시작 시각(큐와 힙), 실행 취소·다시 실행(스택 두 개)을 구합니다.',
               'linux', '알고리즘', 135, 125, '🧱',
               [{"title": "Python 문서: 리스트를 스택으로 쓰기", "url": "https://docs.python.org/3/tutorial/datastructures.html#using-lists-as-stacks"},
                {"title": "Python 문서: heapq", "url": "https://docs.python.org/3/library/heapq.html"}], 1167)
b.use_case = '계산식 해석, 막대그래프의 가장 긴 고른 구간, 작업자 대기열, 되돌리기 기록처럼 도구 속에 숨은 스택·큐를 직접 만들 수 있어요.'


fn(b, 'calc', '곱셈이 먼저인 계산기', 'expr',
    r'''
계산식 문자열 `expr` 의 값을 구해 반환하세요. 식에는 0 이상의 정수와 `+ - * /`, 괄호, 공백만 있습니다.

- 괄호 안을 먼저, 그다음 `*` 와 `/`, 마지막으로 `+` 와 `-` 를 계산합니다. 우선순위가 같으면 **왼쪽부터** 입니다.
- 나눗셈은 소수점 아래를 버립니다. `7 / 2` 는 3, `(3 - 10) / 3` 은 -2 입니다.

`eval` 은 괄호가 깊은 식에서 오류가 나니 쓰지 않습니다.
''', r'''
1 ≤ `expr` 의 길이 ≤ 1,500,000
괄호는 5,000겹까지 겹칠 수 있습니다
음수를 뜻하는 `-` 와 0 으로 나누는 식은 없습니다
''',
    [('18 - (4 - 1) * 5',),
     ('10 - 4 - 3',),
     ('(3 - 10) / 3',)],
    ['괄호 먼저 4 - 1 = 3, 곱셈 3 * 5 = 15, 마지막으로 18 - 15 = **3** 입니다.',
     '왼쪽부터 10 - 4 = 6, 6 - 3 = **3** 입니다. 뒤를 먼저 계산해 10 - 1 = 9 로 하면 틀립니다.',
     '3 - 10 = -7, -7 을 3 으로 나누면 -2.33… 이고 소수점 아래를 버려 **-2** 입니다.'],
    '숫자 스택과 연산자 스택을 두고, 연산자를 넣기 전에 스택 맨 위 연산자의 우선순위가 **같거나 높으면** 먼저 계산하세요(같을 때도 계산해야 왼쪽부터가 됩니다). `(` 는 그냥 넣고, `)` 를 만나면 `(` 까지 계산합니다. 파이썬 `//` 는 음수에서 아래로 버리므로(-7 // 3 = -3) 부호를 따로 처리합니다.',
    r'''
import re

PRIORITY = {'+': 1, '-': 1, '*': 2, '/': 2}

def solution(expr):
    nums, ops = [], []                  # 숫자 스택, 아직 계산하지 않은 연산자 스택

    def calc():                         # 맨 위 연산자 하나를 계산한다
        op, b, a = ops.pop(), nums.pop(), nums.pop()
        if op == '+':
            nums.append(a + b)
        elif op == '-':
            nums.append(a - b)
        elif op == '*':
            nums.append(a * b)
        else:
            q = abs(a) // abs(b)
            nums.append(q if (a >= 0) == (b > 0) else -q)

    for x in re.findall(r'\d+|[-+*/()]', expr):
        if x.isdigit():
            nums.append(int(x))
        elif x == '(':
            ops.append(x)
        elif x == ')':
            while ops[-1] != '(':
                calc()
            ops.pop()
        else:
            while ops and ops[-1] != '(' and PRIORITY[ops[-1]] >= PRIORITY[x]:
                calc()
            ops.append(x)
    while ops:
        calc()
    return nums[0]
''', r'''
다익스트라의 '조차장(shunting-yard)' 방식. 토큰마다 넣고 빼기라 O(N), 괄호 깊이와 상관없이 재귀가 없다
'>=' 를 '>' 로 쓰면 10 - 4 - 3 이 10 - (4 - 3) = 9 가 된다(왼쪽부터 계산 규칙이 깨짐)
''',
    gen=r'''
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
_c = cases
def cases(): return [x + "\n" for c in _c() for x in c.split("\n") if x.strip()][:30]
_b = big
def big(): return _b().rstrip("\n").replace("\n", " + ") + "\n"
''',
    read='(L[0],)', show='str(r)',
    brute=r'''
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
''')

fn(b, 'largest_rect', '사용량 막대에서 가장 큰 직사각형', 'heights',
    r'''
날마다의 여유 용량이 `heights` 에 차례로 들어 있습니다. 하루를 폭 1인 막대로 그린 막대그래프에서, 막대들 안에 그릴 수 있는 **가장 큰 직사각형의 넓이**를 반환하세요.

연속한 며칠을 고르면 직사각형의 높이는 그중 가장 낮은 막대이고, 넓이는 `높이 × 날 수` 입니다.
''', r'''
1 ≤ `heights` 의 길이 ≤ 200,000
0 ≤ 막대 높이
''',
    [([40, 70, 65, 90, 30, 80, 85, 20],),
     ([2, 4],)],
    ['후보를 몇 개 재어 봅니다.\n\n- 2~4번째 날(70, 65, 90): 가장 낮은 65 × 3일 = 195\n- 1~7번째 날: 가장 낮은 30 × 7일 = **210**\n- 1~8번째 날: 가장 낮은 20 × 8일 = 160\n\n가장 큰 넓이는 **210** 입니다.',
     '두 막대를 함께 쓰면 2 × 2 = 4, 둘째 막대만 쓰면 4 × 1 = 4 입니다. 답은 **4** 입니다.'],
    '스택에 `(시작 위치, 높이)` 를 높이가 늘어나는 순서로 쌓으세요. 새 막대가 맨 위보다 낮거나 같으면 꺼내며 `꺼낸 높이 × (지금 위치 - 시작 위치)` 로 넓이를 재고, 새 막대의 시작 위치를 마지막으로 꺼낸 시작으로 당깁니다. 끝에 높이 0 막대를 하나 붙이면 남은 것이 모두 꺼내집니다. 날마다 좌우로 넓히면 20만 일에서 O(N²) 입니다.',
    r'''
def solution(heights):
    stack = []                          # (이 높이를 왼쪽으로 늘일 수 있는 시작 위치, 높이)
    best = 0
    for i, h in enumerate(heights + [0]):
        start = i
        while stack and stack[-1][1] >= h:
            start, tall = stack.pop()
            best = max(best, tall * (i - start))
        stack.append((start, h))
    return best
''', r'''
막대마다 한 번 넣고 한 번 빼서 O(N). 꺼내는 순간 '이 높이로 왼쪽·오른쪽 끝'이 정해진다
1161 의 '다음 높은 날' 과 같은 단조 스택이다. 이번엔 꺼낼 때 넓이를 잰다
''',
    gen=r'''
def cases():
    r = random.Random(11673)
    cs = ['', '5\n', '2\n2\n2\n', '1\n2\n3\n4\n5\n', '5\n4\n3\n2\n1\n', '2\n1\n5\n6\n2\n3\n', '0\n0\n3\n0\n']
    cs += [''.join(f'{r.randint(0, 10)}\n' for _ in range(40)), ''.join(f'{r.randint(0, 1000)}\n' for _ in range(3000))]
    return cs
def big():
    r = random.Random(11674)
    n = 200000
    return ''.join(f'{100000 + i // 4 + r.randint(0, 3)}\n' for i in range(n))
''',
    read='(I(t),)', show='str(r)',
    brute=r'''
def solve(inp):
    hs = [int(x) for x in inp.split('\n') if x.strip()]
    st = []; best = 0
    for i, h in enumerate(hs + [0]):
        start = i
        while st and st[-1][1] >= h:
            j, hh = st.pop(); best = max(best, hh * (i - j)); start = j
        st.append((start, h))
    return str(best)
''')

fn(b, 'worker_pool', '작업자 K 명의 대기열', 'k, jobs',
    r'''
작업자 `k` 명이 줄 선 작업을 차례로 맡습니다. `jobs` 에는 `[도착 시각, 걸리는 시간]` 이 **도착 순서대로** 들어 있습니다.

줄 맨 앞 작업은 작업자가 한 명이라도 비면 바로 시작합니다. 작업자는 일이 끝나는 시각에 곧바로 다음 작업을 받을 수 있습니다.

작업마다 **시작 시각**을 구해 차례로 반환하세요.
''', r'''
1 ≤ `k` ≤ 5,000
0 ≤ `jobs` 의 길이 ≤ 200,000
도착 시각은 앞 작업보다 크거나 같습니다
''',
    [(2, [[0, 5], [1, 3], [2, 4], [4, 1], [9, 2]]),
     (1, [[0, 3], [1, 1]])],
    ['작업자가 두 명입니다.\n\n- 1번 작업: 0에 시작, 5에 끝\n- 2번 작업: 1에 시작, 4에 끝\n- 3번 작업: 2에 왔지만 둘 다 바쁨 → 먼저 비는 4에 시작, 8에 끝\n- 4번 작업: 4에 왔지만 둘 다 바쁨 → 5에 시작, 6에 끝\n- 5번 작업: 9에 오니 둘 다 비어 있어 9에 시작',
     '한 명뿐이라 첫 작업은 0에 시작하고, 둘째는 첫 작업이 끝나는 3에 시작합니다.'],
    '작업자들이 비는 시각을 최소 힙에 넣어 두고, 작업마다 가장 먼저 비는 시각을 꺼내 `시작 = max(도착, 비는 시각)` 으로 정한 뒤 `시작 + 걸리는시간` 을 다시 넣으세요. 줄은 입력 순서 그대로가 큐입니다. 작업마다 작업자 K 명을 다 훑으면 작업 20만 × 작업자 5천입니다.',
    r'''
import heapq

def solution(k, jobs):
    free = [0] * k                      # 작업자들이 비는 시각(최소 힙)
    answer = []
    for arrive, took in jobs:
        start = max(arrive, heapq.heappop(free))
        answer.append(start)
        heapq.heappush(free, start + took)
    return answer
''', r'''
작업마다 O(log K). 줄(FIFO 큐)과 '가장 먼저 비는 작업자'(힙)를 함께 쓰는 시뮬레이션
처음에 모든 작업자가 0 에 비어 있다고 넣으면 빈 작업자를 따로 다루지 않아도 된다
''',
    gen=r'''
import random, heapq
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
''',
    read='(int(t[0]), [I(x.split()) for x in L[1:] if x.strip()])', show='"\\n".join(map(str, r))',
    brute=r'''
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
''')

fn(b, 'undo_redo', '실행 취소와 다시 실행', 'commands',
    r'''
편집기가 받은 명령이 `commands` 에 차례로 들어 있습니다. 문서는 비어 있는 상태로 시작합니다.

- `"type 글자들"`: 문서 끝에 글자들을 붙입니다. 공백도 글자입니다.
- `"del N"`: 문서 끝에서 N 글자를 지웁니다. 문서가 더 짧으면 모두 지웁니다.
- `"undo"`: 마지막 type 이나 del 을 되돌립니다. 되돌릴 것이 없으면 아무 일도 없습니다.
- `"redo"`: 마지막으로 되돌린 것을 다시 합니다. undo 뒤에 새로 type 이나 del 을 했다면 다시 할 것이 없습니다.

모든 명령이 끝난 뒤의 문서를 반환하세요.
''', r'''
1 ≤ `commands` 의 길이 ≤ 130,000
''',
    [(['type hello', 'type _world', 'del 3', 'undo', 'undo', 'redo', 'type !', 'redo'],),
     (['type ab', 'del 5', 'undo', 'undo', 'undo'],)],
    ['1. hello → hello_world → 3글자 지워 hello_wo\n2. undo → 지운 것이 돌아와 hello_world\n3. undo → `_world` 를 붙인 것을 되돌려 hello\n4. redo → 다시 hello_world\n5. type ! → hello_world!\n6. redo → 새로 입력했으니 다시 할 것이 없음\n\n답은 **hello_world!** 입니다.',
     'ab 를 모두 지웠다가 undo 로 되살리고, 한 번 더 undo 하면 입력하기 전의 빈 문서입니다. 마지막 undo 는 되돌릴 것이 없습니다. 답은 빈 문자열 **""** 입니다.'],
    '되돌리기 스택에는 **그 명령을 되돌리는 명령**(type 이면 같은 글자 수의 del, del 이면 지운 글자의 type)을 넣으세요. undo 는 꺼내서 실행하고, 그 실행을 되돌리는 명령을 다시 실행 스택에 넣습니다. redo 는 그 반대입니다. 상태마다 문서 전체를 복사해 두면 문서가 길어질 때 큰 입력에서 느립니다. 문서는 글자 리스트로 두고 끝에서만 붙이고 지우세요.',
    r'''
def solution(commands):
    doc, undo, redo = [], [], []

    def run(op, arg):                   # 명령을 실행하고, 그것을 되돌리는 명령을 돌려준다
        if op == 'type':
            doc.extend(arg)
            return 'del', len(arg)
        n = min(arg, len(doc))
        cut = doc[len(doc) - n:]
        del doc[len(doc) - n:]
        return 'type', cut

    for c in commands:
        op, _, arg = c.partition(' ')
        if op in ('type', 'del'):
            undo.append(run(op, arg if op == 'type' else int(arg)))
            redo.clear()
        elif op == 'undo' and undo:
            redo.append(run(*undo.pop()))
        elif op == 'redo' and redo:
            undo.append(run(*redo.pop()))
    return ''.join(doc)
''', r'''
상태 대신 '되돌리는 명령'을 쌓으면 기록 하나가 바뀐 글자 수만큼만 든다(명령 패턴). 편집기·DB 트랜잭션 로그가 같은 생각이다
del 이 문서보다 길 때 실제로 지운 글자만 기록해야 undo 가 정확하다
''',
    gen=r'''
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
''',
    read='([x for x in L if x.strip()],)', show='str(r)',
    brute=r'''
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
''')

if __name__ == '__main__':
    preview(b)
