import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from algo_lab import Lab
# 세트 1161: 알고리즘 단원 135(스택과 큐) 코드 실습 — 1160(퀴즈) 뒤. 코드 실습 4 + 객관식 1 + 빈칸 1.
# 근거: 2026-12-09 Jiho "진행"(남은 6단원). 명세 docs/specs/spec_algorithm_category.md.
# 샌드박스 linux(python3 3.10). 학습자는 /root/algo/<이름>.py 를 처음부터 쓰고(뼈대만), 채점은 algo_lab.Lab 이 숨은 입력·큰 입력으로 돌린다.
# 괄호 검사·다음 높은 날·윈도 최댓값은 되풀이 치환이나 구간마다 다시 보는 풀이(O(N²)·O(N·K))가 큰 입력에서 떨어지게 했다.
# 경로 정리는 큰 입력 없이 경계(.., ., //, 루트 위로 올라가기)를 숨은 입력으로 본다.
# 큰 입력 실측(2026-12-09, etude-linux·1 CPU, 한도 3초)은 각 Lab 주석.
# 겹침: 1160 은 설정 파일·추적 로그를 한 번 훑는 터미널 실습, 1151 round_robin 은 덱으로 도는 큐다. 이 세트는 단조 스택·단조 덱을 새로 다룬다.

# 실측: 바른 풀이 큰 입력 조건 전체 약 0.5초, 짝 "()" 을 되풀이해 지우는 풀이는 timeout 30
BRK = Lab('check_brackets', r'''
import random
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
def nested(r, n):
    out = []; st = []
    while len(out) < n:
        if st and (r.random() < 0.45 or len(st) > n // 3):
            out.append({'(': ')', '[': ']', '{': '}'}[st.pop()])
        else:
            c = r.choice('([{'); st.append(c); out.append(c)
        if r.random() < 0.2: out.append(r.choice('ab =:;,'))
    while st: out.append({'(': ')', '[': ']', '{': '}'}[st.pop()])
    return ''.join(out)
def broken(r, n):
    s = list(nested(r, n)); k = r.random()
    i = r.randrange(len(s))
    if k < 0.4: s[i] = r.choice(')]}')
    elif k < 0.7: s.insert(i, r.choice('([{'))
    else: s.insert(i, r.choice(')]}'))
    return ''.join(s)
def cases():
    r = random.Random(11611)
    cs = ['()\n', ')\n', '(\n', 'a(b[c]{d}e)f\n', '{[}]\n', '((())\n', '())(\n', 'x = 1\n',
          '{"a": [1, 2, {"b": (3)}]}\n([)]\n[[[]]]]\n']
    cs.append(''.join((nested(r, 40) if r.random() < 0.5 else broken(r, 40)) + '\n' for _ in range(30)))
    cs.append(''.join(broken(r, 300) + '\n' for _ in range(20)))
    return cs
def big():
    r = random.Random(11612)
    deep = '(' * 150000 + 'x' + ')' * 150000
    return deep + '\n' + '[' * 100000 + '{' + ']' * 100000 + '\n' + ''.join(broken(r, 2000) + '\n' for _ in range(50))
''', 'a(b[c]{d}e)f\n{[}]\n((())\n())(\nkey = [1, (2, 3)]\n', big_limit=3)

# 실측: 바른 풀이 큰 입력 조건 전체 약 0.7초, 날마다 뒤를 훑는 풀이는 timeout 30
HIGH = Lab('days_until_higher', r'''
import random
def solve(inp):
    xs = [int(x) for x in inp.split('\n') if x.strip()]
    ans = [0] * len(xs); st = []
    for i, x in enumerate(xs):
        while st and xs[st[-1]] < x:
            j = st.pop(); ans[j] = i - j
        st.append(i)
    return '\n'.join(map(str, ans))
def cases():
    r = random.Random(11613)
    cs = ['5\n', '3\n3\n3\n', '1\n2\n3\n', '3\n2\n1\n', '70\n71\n69\n72\n68\n68\n90\n']
    cs += [''.join(f'{r.randint(0, 9)}\n' for _ in range(40)), ''.join(f'{r.randint(0, 1000)}\n' for _ in range(3000))]
    return cs
def big():
    r = random.Random(11614)
    n = 200000
    return ''.join(f'{1000000 - i * 4 + r.randint(0, 5)}\n' for i in range(n))
''', '61\n63\n62\n60\n64\n64\n70\n58\n', big_limit=3)

# 실측: 바른 풀이 큰 입력 조건 전체 약 0.8초, 윈도마다 max() 를 부르는 풀이는 timeout 30
WMAX = Lab('window_max', r'''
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
''', '8 3\n35\n80\n42\n12\n55\n91\n20\n18\n', big_limit=3)

PATH = Lab('norm_path', r'''
import random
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
def cases():
    r = random.Random(11617)
    cs = ['/\n', '//\n', '/..\n', '/../../etc\n', '/a/./b/../c/\n', '/var//log/../lib/./mysql//\n', '/a/b/c/../../..\n', '/.../a/..b/../c\n', '/a/b/../../../../x/y/.\n']
    parts = ['etc', 'var', 'log', 'nginx', '.', '..', '', 'a.b', '...']
    cs.append(''.join('/' + '/'.join(r.choice(parts) for _ in range(r.randint(1, 12))) + '\n' for _ in range(200)))
    return cs
''', '/var/log/../lib/mysql/\n/etc/./nginx//conf.d\n/../tmp\n/home/app/releases/v2/../../current/./bin\n')

b = SetBuilder(1161, '스택과 큐로 풀기: 괄호 검사, 더 높은 날까지, 윈도 최댓값, 경로 정리',
               '빈 python3 파일에서 시작해 스택과 덱으로 프로그램을 씁니다. 괄호 짝과 오류 위치, 디스크 사용량이 더 높아지는 날까지 며칠인지(단조 스택), '
               '연속 K 개의 최댓값(단조 덱), `..`·`.` 가 섞인 경로 정리를 하고, 숨은 입력과 큰 입력(3초 한도)으로 채점합니다.',
               'linux', '알고리즘', 135, 120, '🗂️',
               [{"title": "Python 문서: 리스트를 스택으로 쓰기", "url": "https://docs.python.org/3/tutorial/datastructures.html#using-lists-as-stacks"},
                {"title": "Python 문서: collections.deque", "url": "https://docs.python.org/3/library/collections.html#collections.deque"}], 1161)
b.use_case = '"다음에 더 커지는 때", "최근 K 개 중 최댓값"처럼 매번 뒤나 앞을 다시 훑기 쉬운 계산을 스택과 덱으로 한 번에 끝낼 수 있어요.'

INTRO = ('\n\n파일 `{p}` 에 입력을 읽는 뼈대만 있습니다. 예시 입력은 `{e}`, 실행은 `python3 {p} < {e}` 입니다. '
         '채점은 예시 입력, 숨은 입력 여러 개(경계 포함){big}로 돌립니다.')


def lab(L, title, desc, hint, sol):
    big = ', **큰 입력(3초 한도)** ' if L.big_limit else ' '
    b.nt(title, desc + INTRO.format(p=L.path, e=L.ex_path, big=big), hint, sol, L.setup(), L.checks(chk))


lab(BRK, '괄호 짝과 오류 위치',
    '`check_brackets.py` 의 입력은 줄마다 문자열 하나입니다. `()`, `[]`, `{}` 만 괄호로 보고 다른 글자는 무시합니다. 줄마다 다음을 출력하세요(위치는 1부터 센 글자 위치).\n\n'
    '- 짝이 모두 맞으면 `OK`\n'
    '- 짝이 없거나 종류가 다른 닫는 괄호가 나오면 `ERR 그 닫는 괄호의 위치`(처음 나온 것)\n'
    '- 끝까지 문제가 없었는데 닫히지 않은 여는 괄호가 남으면 `ERR 그중 가장 먼저 연 괄호의 위치`\n\n'
    '예시 입력의 답은 `OK`, `ERR 3`, `ERR 1`, `ERR 3`, `OK` 입니다.',
    '여는 괄호의 **위치**를 스택에 넣고, 닫는 괄호가 오면 맨 위 위치의 글자가 짝인지 보세요. 짝 `"()"` 를 `replace` 로 되풀이해 지우는 방법은 깊게 중첩된 큰 입력(30만 글자)에서 O(N²) 이 되고 위치도 알 수 없습니다.',
    "cat > /root/algo/check_brackets.py <<'EOF'\nimport sys\n\nPAIR = {')': '(', ']': '[', '}': '{'}\n\ndef check(s):\n    stack = []\n    for i, c in enumerate(s, 1):\n        if c in '([{':\n            stack.append(i)\n        elif c in PAIR:\n"
    "            if not stack or s[stack[-1] - 1] != PAIR[c]:\n                return f'ERR {i}'\n            stack.pop()\n    return f'ERR {stack[0]}' if stack else 'OK'\n\n"
    "for line in sys.stdin.read().split('\\n'):\n    if line.strip():\n        print(check(line))\nEOF\n"
    "python3 /root/algo/check_brackets.py < /root/algo/check_brackets_example.txt\n\n"
    "# 글자마다 넣고 빼기 O(1), 줄 하나 O(N). 위치를 넣어 두면 '어디서 열었는지'를 함께 알려 줄 수 있다\n"
    "# 문자열 안의 괄호(\"(\")까지 제대로 다루려면 따옴표 안인지를 상태로 함께 들고 간다")

lab(HIGH, '디스크 사용량이 더 높아지는 날까지 며칠',
    '`days_until_higher.py` 의 입력은 하루 한 줄 디스크 사용량(정수)입니다. 날마다 **사용량이 그날보다 엄격히 높아지는 가장 가까운 뒷날까지 며칠**인지 한 줄씩 출력하세요. 그런 날이 없으면 `0` 입니다.\n\n'
    '예시 입력의 답은 `1 3 2 1 2 1 0 0` 을 한 줄씩 쓴 것입니다.',
    '아직 답을 못 찾은 날의 번호를 스택에 쌓아 두세요. 새 날의 값이 스택 맨 위 날보다 크면 그 날의 답이 정해지니 꺼내고, 더 이상 크지 않을 때까지 되풀이한 뒤 새 날을 넣습니다. '
    '스택 안은 늘 값이 줄어드는 순서(단조 스택)라, 날마다 뒤를 훑는 O(N²) 이 O(N) 이 됩니다. 같은 값은 "높아진 것"이 아닙니다.',
    "cat > /root/algo/days_until_higher.py <<'EOF'\nimport sys\n\nxs = [int(x) for x in sys.stdin.read().split('\\n') if x.strip()]\nans = [0] * len(xs)\nstack = []\nfor i, x in enumerate(xs):\n"
    "    while stack and xs[stack[-1]] < x:\n        j = stack.pop()\n        ans[j] = i - j\n    stack.append(i)\nprint('\\n'.join(map(str, ans)))\nEOF\n"
    "python3 /root/algo/days_until_higher.py < /root/algo/days_until_higher_example.txt\n\n"
    "# 날 하나는 한 번 들어가고 한 번 나가 전체 O(N). 끝까지 스택에 남은 날은 더 높은 날이 없어 0\n"
    "# 줄곧 내려가는 입력에서 날마다 뒤를 훑으면 끝까지 가야 해 N²/2 번 비교한다(큰 입력이 그 모양)")

lab(WMAX, '최근 K 개의 최댓값',
    '`window_max.py` 의 입력 첫 줄은 `N K`(1 ≤ K ≤ N), 다음 N 줄은 CPU 사용량 값입니다. 길이 K 인 연속 구간마다(**i 번째 값으로 끝나는 구간, i = K..N**) 최댓값을 한 줄씩 출력하세요(N-K+1 줄).\n\n'
    '예시 입력(K=3)의 답은 `80 80 55 91 91 91` 을 한 줄씩 쓴 것입니다.',
    '덱에 값의 **번호**를 넣되, 새 값보다 작거나 같은 값들은 뒤에서 빼고 넣으세요(앞으로 최댓값이 될 일이 없음). 덱 맨 앞이 구간 밖으로 나가면 앞에서 뺍니다. 그러면 덱 맨 앞이 늘 구간의 최댓값입니다. '
    '구간마다 `max()` 를 부르면 N=20만, K=2만에서 40억 번입니다.',
    "cat > /root/algo/window_max.py <<'EOF'\nimport sys\nfrom collections import deque\n\nlines = sys.stdin.read().split('\\n')\nn, k = map(int, lines[0].split())\nxs = [int(x) for x in lines[1:1 + n]]\ndq = deque()\nout = []\n"
    "for i, x in enumerate(xs):\n    while dq and xs[dq[-1]] <= x:\n        dq.pop()\n    dq.append(i)\n    if dq[0] <= i - k:\n        dq.popleft()\n    if i >= k - 1:\n        out.append(xs[dq[0]])\nprint('\\n'.join(map(str, out)))\nEOF\n"
    "python3 /root/algo/window_max.py < /root/algo/window_max_example.txt\n\n"
    "# 덱 안은 값이 줄어드는 순서(단조 덱). 번호 하나는 한 번 들어가고 한 번 나가 O(N)\n"
    "# 값 대신 번호를 넣어야 '구간 밖으로 나갔는지'를 알 수 있다. 힙(값, 번호)으로 지연 삭제해도 O(N log N) 으로 된다")

lab(PATH, '경로 정리하기',
    '`norm_path.py` 의 입력은 줄마다 `/` 로 시작하는 경로입니다. 줄마다 정리한 경로를 출력하세요.\n\n'
    '- `//` 처럼 빈 칸과 `.` 은 없앱니다. `..` 은 바로 위 디렉터리로 올라가고, 루트(`/`)에서 `..` 은 루트 그대로입니다.\n'
    '- 결과는 `/` 로 시작하고 끝에 `/` 를 붙이지 않습니다(루트만 `/`). `...` 이나 `a.b` 같은 이름은 그대로 이름입니다.\n'
    '- 심볼릭 링크는 따지지 않습니다(글자만으로 정리).\n\n'
    '예시 입력의 답은 `/var/lib/mysql`, `/etc/nginx/conf.d`, `/tmp`, `/home/app/current/bin` 입니다.',
    '`/` 로 나눈 조각을 스택에 넣고, `..` 이면 꺼내고(비었으면 그대로), 빈 조각과 `.` 은 건너뛰세요. 마지막에 `"/" + "/".join(스택)` 입니다. '
    '`os.path.normpath` 는 `//` 로 시작하는 경로를 `//` 그대로 두니 이 규칙과 다릅니다.',
    "cat > /root/algo/norm_path.py <<'EOF'\nimport sys\n\ndef norm(p):\n    stack = []\n    for part in p.split('/'):\n        if part in ('', '.'):\n            continue\n        if part == '..':\n            if stack:\n                stack.pop()\n        else:\n            stack.append(part)\n    return '/' + '/'.join(stack)\n\n"
    "for line in sys.stdin.read().split('\\n'):\n    if line.strip():\n        print(norm(line.strip()))\nEOF\n"
    "python3 /root/algo/norm_path.py < /root/algo/norm_path_example.txt\n\n"
    "# 스택이 곧 지금 위치까지의 디렉터리 목록이다. '..' 은 꺼내기, 이름은 넣기\n"
    "# 실제 파일 시스템에서는 a/../b 가 a 가 심볼릭 링크일 때 다른 곳이 될 수 있다(realpath 는 링크를 따라간다)")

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
