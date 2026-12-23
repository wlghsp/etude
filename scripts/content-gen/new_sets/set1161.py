import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from algo_fn import fn
# 세트 1161: 알고리즘 단원 135(스택과 큐) 코드 실습 — 1160(퀴즈) 뒤. 코드 실습 4 + 객관식 1 + 빈칸 1.
# 근거: 2026-12-09 Jiho "진행"(남은 6단원). 명세 docs/specs/spec_algorithm_category.md.
# 샌드박스 linux(python3 3.10). 학습자는 solution 함수만 쓰고, 채점은 algo_fn 이 숨은 테스트·큰 입력으로 돌린다.
# 괄호 검사·다음 높은 날·윈도 최댓값은 되풀이 치환이나 구간마다 다시 보는 풀이(O(N²)·O(N·K))가 큰 입력에서 떨어지게 했다.
# 경로 정리는 큰 입력 없이 경계(.., ., //, 루트 위로 올라가기)를 숨은 입력으로 본다.
# 큰 입력 실측(2026-12-09, etude-linux·1 CPU, 한도 3초)은 각 Lab 주석.
# 겹침: 1160 은 설정 파일·추적 로그를 한 번 훑는 터미널 실습, 1151 round_robin 은 덱으로 도는 큐다. 이 세트는 단조 스택·단조 덱을 새로 다룬다.

# 실측: 바른 풀이 큰 입력 조건 전체 약 0.5초, 짝 "()" 을 되풀이해 지우는 풀이는 timeout 30


b = SetBuilder(1161, '스택과 큐로 풀기: 괄호 검사, 더 높은 날까지, 윈도 최댓값, 경로 정리',
               '파이썬 solution 함수를 써서 스택과 덱으로 문제를 풉니다. 괄호 짝과 오류 위치, 디스크 사용량이 더 높아지는 날까지 며칠인지(단조 스택), '
               '연속 K 개의 최댓값(단조 덱), `..`·`.` 가 섞인 경로 정리를 합니다.',
               'linux', '알고리즘', 135, 120, '🗂️',
               [{"title": "Python 문서: 리스트를 스택으로 쓰기", "url": "https://docs.python.org/3/tutorial/datastructures.html#using-lists-as-stacks"},
                {"title": "Python 문서: collections.deque", "url": "https://docs.python.org/3/library/collections.html#collections.deque"}], 1161)
b.use_case = '"다음에 더 커지는 때", "최근 K 개 중 최댓값"처럼 매번 뒤나 앞을 다시 훑기 쉬운 계산을 스택과 덱으로 한 번에 끝낼 수 있어요.'


fn(b, 'check_brackets', '괄호 짝과 오류 위치', 'code',
    r'''
설정 파일 한 줄 `code` 에서 괄호 `()`, `[]`, `{}` 의 짝이 맞는지 검사합니다. 다른 글자는 무시합니다. 위치는 1부터 센 글자 위치입니다.

- 짝이 모두 맞으면 `0`
- 짝이 없거나 종류가 다른 **닫는 괄호**가 나오면 그 위치(처음 나온 것)
- 끝까지 문제가 없었는데 닫히지 않은 여는 괄호가 남으면, 그중 **가장 먼저 연 괄호**의 위치

를 반환하세요.
''', r'''
1 ≤ `code` 의 길이 ≤ 300,001
''',
    [('{[}]',),
     ('((())',),
     ('a(b[c]{d}e)f',)],
    ['`{`, `[` 를 연 뒤 세 번째 글자 `}` 가 왔습니다. 가장 최근에 연 것은 `[` 라 종류가 다릅니다. 답은 **3** 입니다.',
     '두 번 닫혀 두 번째, 세 번째 여는 괄호의 짝은 맞습니다. 맨 처음 연 괄호가 남으니 답은 **1** 입니다.',
     '글자를 빼면 `([]{})` 로 짝이 모두 맞습니다. 답은 **0** 입니다.'],
    '여는 괄호의 **위치**를 스택에 넣고, 닫는 괄호가 오면 맨 위 위치의 글자가 짝인지 보세요. 짝 `"()"` 를 `replace` 로 되풀이해 지우는 방법은 깊게 중첩된 큰 입력(30만 글자)에서 O(N²) 이 되고 위치도 알 수 없습니다.',
    r'''
PAIR = {')': '(', ']': '[', '}': '{'}

def solution(code):
    stack = []                          # 아직 닫히지 않은 여는 괄호의 위치
    for i, c in enumerate(code, 1):
        if c in '([{':
            stack.append(i)
        elif c in PAIR:
            if not stack or code[stack[-1] - 1] != PAIR[c]:
                return i
            stack.pop()
    return stack[0] if stack else 0
''', r'''
글자마다 넣고 빼기 O(1), 줄 하나 O(N). 위치를 넣어 두면 '어디서 열었는지'를 함께 알려 줄 수 있다
문자열 안의 괄호("(")까지 제대로 다루려면 따옴표 안인지를 상태로 함께 들고 간다
''',
    gen=r'''
def broken(r, n):
    s, st = [], []
    for _ in range(n):
        k = r.random()
        if k < 0.45 or not st:
            c = r.choice('([{'); s.append(c); st.append({'(': ')', '[': ']', '{': '}'}[c])
        elif k < 0.95: s.append(st.pop())
        else: s.append(r.choice('abc =,'))
    s += reversed(st)
    if r.random() < 0.6: s[r.randrange(len(s))] = r.choice(')]}([{')
    return ''.join(s)
def cases():
    r = random.Random(11611)
    return ['()\n', ')\n', '(\n', '{[}]\n', '())(\n', '([)]\n', 'key = [1, (2, 3)]\n', 'no brackets\n'] + [broken(r, n) + '\n' for n in (5, 9, 20, 40, 100, 300, 2000)]
def big():
    return '(' * 150000 + 'x' + ')' * 150000 + '\n'
''',
    read='(L[0],)', show='"OK" if r == 0 else "ERR %d" % r',
    brute=r'''
PAIR = {')': '(', ']': '[', '}': '{'}
def check(s):
    st = []
    for i, c in enumerate(s, 1):
        if c in '([{':
            st.append(i)
        elif c in PAIR:
            if not st or s[st[-1] - 1] != PAIR[c]:
                return f'ERR {i}'
            st.pop()
    return f'ERR {st[0]}' if st else 'OK'
def solve(inp):
    return '\n'.join(check(x) for x in inp.split('\n') if x.strip())
''')

fn(b, 'days_until_higher', '디스크 사용량이 더 높아지는 날까지 며칠', 'usage',
    r'''
날마다 잰 디스크 사용량이 `usage` 에 들어 있습니다. 날마다 **사용량이 그날보다 높아지는 가장 가까운 뒷날까지 며칠** 걸리는지 구해 차례로 반환하세요. 그런 날이 없으면 0 입니다. 같은 값은 높아진 것이 아닙니다.
''', r'''
1 ≤ `usage` 의 길이 ≤ 200,000
''',
    [([61, 63, 62, 60, 64, 64, 70, 58],),
     ([5, 5, 3],)],
    ['- 61 → 다음 날 63 → 1일\n- 63 → 62, 60 을 지나 64 → 3일\n- 62 → 60 을 지나 64 → 2일\n- 60 → 다음 날 64 → 1일\n- 64 → 다음 날도 64 로 같으니 지나고 70 → 2일\n- 64 → 다음 날 70 → 1일\n- 70, 58 → 뒤에 더 높은 날이 없음 → 0',
     '뒤에 더 높은 날이 하나도 없어 모두 0 입니다.'],
    '아직 답을 못 찾은 날의 번호를 스택에 쌓아 두세요. 새 날의 값이 스택 맨 위 날보다 크면 그 날의 답이 정해지니 꺼내고, 더 이상 크지 않을 때까지 되풀이한 뒤 새 날을 넣습니다. 스택 안은 늘 값이 줄어드는 순서(단조 스택)라, 날마다 뒤를 훑는 O(N²) 이 O(N) 이 됩니다. 같은 값은 "높아진 것"이 아닙니다.',
    r'''
def solution(usage):
    answer = [0] * len(usage)
    stack = []                          # 아직 더 높은 날을 못 찾은 날들
    for i, x in enumerate(usage):
        while stack and usage[stack[-1]] < x:
            j = stack.pop()
            answer[j] = i - j
        stack.append(i)
    return answer
''', r'''
날 하나는 한 번 들어가고 한 번 나가 전체 O(N). 끝까지 스택에 남은 날은 더 높은 날이 없어 0
줄곧 내려가는 입력에서 날마다 뒤를 훑으면 끝까지 가야 해 N²/2 번 비교한다(큰 입력이 그 모양)
''',
    gen=r'''
def cases():
    r = random.Random(11613)
    cs = ['5\n', '3\n3\n3\n', '1\n2\n3\n', '3\n2\n1\n', '70\n71\n69\n72\n68\n68\n90\n']
    cs += [''.join(f'{r.randint(0, 9)}\n' for _ in range(40)), ''.join(f'{r.randint(0, 1000)}\n' for _ in range(3000))]
    return cs
def big():
    r = random.Random(11614)
    n = 200000
    return ''.join(f'{1000000 - i * 4 + r.randint(0, 5)}\n' for i in range(n))
''',
    read='(I(t),)', show='"\\n".join(map(str, r))',
    brute=r'''
def solve(inp):
    xs = [int(x) for x in inp.split('\n') if x.strip()]
    ans = [0] * len(xs); st = []
    for i, x in enumerate(xs):
        while st and xs[st[-1]] < x:
            j = st.pop(); ans[j] = i - j
        st.append(i)
    return '\n'.join(map(str, ans))
''')

fn(b, 'window_max', '최근 K 개의 최댓값', 'k, values',
    r'''
CPU 사용량이 `values` 에 차례로 들어 있습니다. 길이가 `k` 인 연속 구간마다 **최댓값**을 구해, 앞 구간부터 차례로 반환하세요.
''', r'''
1 ≤ `k` ≤ `values` 의 길이 ≤ 200,000
''',
    [(3, [35, 80, 42, 12, 55, 91, 20, 18]),
     (1, [4, 2])],
    ['3개씩 봅니다.\n\n- 35, 80, 42 → 80\n- 80, 42, 12 → 80\n- 42, 12, 55 → 55\n- 12, 55, 91 → 91\n- 55, 91, 20 → 91\n- 91, 20, 18 → 91',
     '구간 길이가 1이라 값 그대로 4, 2 입니다.'],
    '덱에 값의 **위치**를 넣되, 새 값보다 작거나 같은 값들은 뒤에서 빼고 넣으세요(앞으로 최댓값이 될 일이 없음). 덱 맨 앞이 구간 밖으로 나가면 앞에서 뺍니다. 그러면 덱 맨 앞이 늘 구간의 최댓값입니다. 구간마다 `max()` 를 부르면 40억 번입니다.',
    r'''
from collections import deque

def solution(k, values):
    q = deque()                         # 최댓값이 될 수 있는 값들의 위치, 값이 큰 순서
    answer = []
    for i, x in enumerate(values):
        while q and values[q[-1]] <= x:
            q.pop()                     # x 보다 작은 앞의 값은 이제 최댓값이 될 일이 없다
        q.append(i)
        if q[0] <= i - k:
            q.popleft()                 # 구간 밖으로 나갔다
        if i >= k - 1:
            answer.append(values[q[0]])
    return answer
''', r'''
덱 안은 값이 줄어드는 순서(단조 덱). 번호 하나는 한 번 들어가고 한 번 나가 O(N)
값 대신 번호를 넣어야 '구간 밖으로 나갔는지'를 알 수 있다. 힙(값, 번호)으로 지연 삭제해도 O(N log N) 으로 된다
''',
    gen=r'''
import random, collections
def gen(r, n, k, hi):
    return f'{n} {k}\n' + ''.join(f'{r.randint(0, hi)}\n' for _ in range(n))
def cases():
    r = random.Random(11615)
    cs = ['1 1\n7\n', '3 3\n1\n5\n2\n', '4 1\n4\n3\n2\n1\n', '5 2\n9\n8\n7\n6\n5\n', '6 3\n1\n1\n1\n1\n1\n1\n']
    cs += [gen(r, 40, 4, 10), gen(r, 3000, 100, 100000), gen(r, 500, 499, 3)]
    return cs
def big():
    r = random.Random(11616)
    n, k = 200000, 20000
    return f'{n} {k}\n' + ''.join(f'{n - i + r.randint(0, 3)}\n' for i in range(n))
''',
    read='(int(t[1]), I(t[2:]))', show='"\\n".join(map(str, r))',
    brute=r'''
import random, collections
def solve(inp):
    ls = inp.split('\n')
    n, k = map(int, ls[0].split())
    xs = [int(x) for x in ls[1:1 + n]]
    dq = collections.deque(); out = []
    for i, x in enumerate(xs):
        while dq and xs[dq[-1]] <= x:
            dq.pop()
        dq.append(i)
        if dq[0] <= i - k:
            dq.popleft()
        if i >= k - 1:
            out.append(xs[dq[0]])
    return '\n'.join(map(str, out))
''')

fn(b, 'norm_path', '경로 정리하기', 'path',
    r'''
`/` 로 시작하는 경로 `path` 를 짧게 정리해 반환하세요.

- `.` 은 지금 위치라 없앱니다. `//` 처럼 `/` 가 이어지면 하나로 줄입니다.
- `..` 은 바로 위 디렉터리로 올라갑니다. 맨 위(`/`)에서는 그대로 있습니다.
- 결과 끝에는 `/` 를 붙이지 않습니다. 맨 위만 `/` 입니다.
- `...` 이나 `a.b` 는 그냥 이름입니다.
''', r'''
1 ≤ `path` 의 길이 ≤ 1,000
''',
    [('/var/log/../lib/mysql/',),
     ('/home//app/v2/../../current/./bin',),
     ('/../tmp',)],
    ['`/var` → `/var/log` → `..` 로 한 칸 올라가 `/var` → `/var/lib` → `/var/lib/mysql`. 끝의 `/` 는 뗍니다. 답은 **/var/lib/mysql** 입니다.',
     '`/home/app/v2` 에서 `..` 두 번으로 `/home` 까지 올라간 뒤 `current`, `bin` 으로 내려갑니다. 답은 **/home/current/bin** 입니다.',
     '맨 위에서 `..` 은 그대로 맨 위입니다. 답은 **/tmp** 입니다.'],
    '`/` 로 나눈 조각을 스택에 넣고, `..` 이면 꺼내고(비었으면 그대로), 빈 조각과 `.` 은 건너뛰세요. 마지막에 `"/" + "/".join(스택)` 입니다. `os.path.normpath` 는 `//` 로 시작하는 경로를 `//` 그대로 두니 이 규칙과 다릅니다.',
    r'''
def solution(path):
    stack = []                          # 지금 위치까지의 디렉터리 이름
    for part in path.split('/'):
        if part == '..':
            if stack:
                stack.pop()
        elif part not in ('', '.'):
            stack.append(part)
    return '/' + '/'.join(stack)
''', r'''
스택이 곧 지금 위치까지의 디렉터리 목록이다. '..' 은 꺼내기, 이름은 넣기
실제 파일 시스템에서는 a/../b 가 a 가 심볼릭 링크일 때 다른 곳이 될 수 있다(realpath 는 링크를 따라간다)
''',
    gen=r'''
def cases():
    r = random.Random(11617)
    f = lambda n: ''.join('/' + r.choice(['..', '.', '', 'a', 'b', 'etc', 'v1.2', '...', '..', 'usr']) for _ in range(n)) + r.choice(['', '/'])
    return [x + '\n' for x in ['/', '//', '/..', '/../..', '/a/..', '/.../a', '/a/./b//', '/etc/./nginx//conf.d'] + ['/x' + f(n) for n in (3, 5, 8, 12, 20, 60, 150)]]
''',
    read='(L[0].strip(),)', show='str(r)', big=False,
    brute=r'''
def norm(p):
    st = []
    for part in p.split('/'):
        if part in ('', '.'):
            continue
        if part == '..':
            if st: st.pop()
        else:
            st.append(part)
    return '/' + '/'.join(st)
def solve(inp):
    return '\n'.join(norm(x.strip()) for x in inp.split('\n') if x.strip())
''')

b.choice('단조 스택이 O(N) 인 이유',
         '"더 높아지는 날까지 며칠" 풀이에는 `for` 안에 `while stack and ...: stack.pop()` 이 있습니다. 전체 시간이 O(N) 인 이유로 알맞은 것은 무엇일까요?',
         '날 하나가 스택에 몇 번 들어가고 몇 번 나올 수 있을까요?',
         ['날마다 한 번 넣고 많아야 한 번 뺀다', '스택 크기가 늘 2 이하다', '`while` 이 바퀴마다 한 번만 돈다', '입력 값이 정렬돼 있다'], 0,
         '한 날의 번호는 한 번 `append` 되고, 한 번 `pop` 되면 다시 들어오지 않습니다. 그래서 모든 바퀴의 `while` 을 합쳐도 pop 은 N 번 이하입니다(분할 상환). '
         '스택은 줄곧 내려가는 입력에서 N 까지 커지고, 한 바퀴에 `while` 이 여러 번 돌 수도 있으며, 입력은 정렬돼 있지 않습니다.')

b.fill('뒤에서 빼고 앞에서 빼기',
       '윈도 최댓값 덱에서, 새 값보다 작거나 같은 값들을 **덱의 뒤쪽**에서 빼냅니다. 빈칸을 고르세요.',
       '덱의 오른쪽 끝에서 하나 꺼내는 메서드입니다.',
       'while dq and xs[dq[-1]] <= x:\n    dq.{0}()',
       ['pop', 'popleft', 'remove', 'clear'], [0],
       '`pop` 은 오른쪽(가장 최근에 넣은) 끝을 뺍니다. 뒤에서는 새 값에 밀리는 값을, 앞(`popleft`)에서는 구간 밖으로 나간 값을 뺍니다. `remove` 는 값을 찾아 지우는 O(N), `clear` 는 남겨야 할 큰 값까지 지웁니다.')

if __name__ == '__main__':
    preview(b)
