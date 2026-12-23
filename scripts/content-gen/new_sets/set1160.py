import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
from algo_fn import fn
# 세트 1160: 알고리즘 단원 135(스택과 큐) 첫 세트. 객관식 5 + 빈칸 2 + 순서 1 + 실습 2.
# 근거: 2026-12-09 Jiho "진행"(남은 6단원). 명세 docs/specs/spec_algorithm_category.md.
# 샌드박스 linux(python3 3.10). 실습 두 개:
#   1) nginx 꼴 설정 파일(중첩 블록, 주석 안 괄호 포함)에서 짝이 안 맞는 중괄호의 줄 번호를 스택으로 찾는다.
#   2) 함수 호출 추적 로그(enter/exit)에서 가장 깊은 호출 경로를 스택으로 복원한다.
#   값은 setup 마다 무작위이고 기대값은 /var/tmp/.lab_* 에 남긴다(학습자가 root 라 읽을 수 있지만 위협 모델 안이다, 1115 와 같음).
# 겹침: 미들웨어·웹 서버 세트는 nginx -t 로 문법을 확인한다. 여기서는 도구 없이 짝을 맞추는 원리(스택)를 다룬다.
#   큐 쪽은 1151(round_robin, deque)과 1159(윈도의 덱)가 프로그램으로 다뤘고, 이 세트는 개념 퀴즈로만 묻는다. 같은 단원 1161 은 코드 실습이다.


b = SetBuilder(1160, '스택과 큐: 짝 맞추기, 되돌리기, 순서대로 처리하기, 깊은 재귀를 반복문으로',
               '나중에 넣은 것을 먼저 꺼내는 스택과 먼저 넣은 것을 먼저 꺼내는 큐를 언제 쓰는지 익힙니다. 괄호 짝 맞추기, 뒤로·앞으로 가기, 스레드 사이의 작업 큐, '
               '재귀 깊이 한계를 스택으로 바꾸는 법을 다루고, 실습에서는 설정 파일의 짝이 안 맞는 중괄호와 호출 추적 로그의 가장 깊은 호출 경로를 찾습니다.',
               'linux', '알고리즘', 135, 110, '📚',
               [{"title": "Python 문서: 리스트를 스택으로 쓰기", "url": "https://docs.python.org/3/tutorial/datastructures.html#using-lists-as-stacks"},
                {"title": "Python 문서: queue", "url": "https://docs.python.org/3/library/queue.html"}], 1160)
b.use_case = '설정 파일의 어긋난 괄호, 호출 추적에서 어디까지 들어갔는지, 작업을 들어온 순서대로 처리하기를 도구 없이도 정확히 다룰 수 있어요.'

b.choice('스택일까 큐일까',
         '다음 중 **큐(먼저 들어온 것을 먼저 처리)** 가 알맞은 것은 무엇일까요?',
         '들어온 순서를 지켜야 공정한 것은 무엇일까요?',
         ['배포 요청을 들어온 순서대로 하나씩 처리하는 작업 대기열', '편집기에서 마지막에 한 작업부터 되돌리는 실행 취소', '설정 파일에서 가장 최근에 연 블록부터 닫히는지 확인하기', '함수가 끝나면 자기를 부른 함수로 돌아가기'], 0,
         '대기열은 먼저 온 요청을 먼저 처리해야 하니 큐입니다. 실행 취소, 괄호 짝, 함수 호출은 모두 "가장 최근 것부터" 처리하는 스택입니다. 파이썬에서 큐는 `collections.deque`(또는 스레드 사이라면 `queue.Queue`), 스택은 리스트의 `append`·`pop` 입니다.')

b.choice('뒤로 가기와 앞으로 가기',
         '브라우저 기록을 "뒤로" 스택과 "앞으로" 스택 두 개로 관리합니다. A → B → C 를 연 뒤 **뒤로 두 번** 가서 A 에 있다가 **새 페이지 D** 를 열었습니다. 이제 "앞으로" 스택은 어떻게 돼야 할까요?',
         '새 페이지를 연 뒤에도 C 로 "앞으로" 갈 수 있다면 이상하지 않을까요?',
         ['비운다', '그대로 [C, B] 를 둔다', 'D 를 넣는다', 'A 를 넣는다'], 0,
         '뒤로 가면 지금 페이지를 "앞으로" 스택에 넣고, 새 페이지를 열면 갈라진 미래가 사라지므로 "앞으로" 스택을 비웁니다. 지금 페이지 A 는 "뒤로" 스택에 들어가고 D 가 지금 페이지가 됩니다. '
         '편집기의 실행 취소/다시 실행도 같은 규칙이라, 되돌린 뒤 새로 고치면 다시 실행할 것이 사라집니다.')

b.choice('개수만 세면 안 되는 이유',
         '괄호 문자열이 맞는지 보려고 여는 괄호와 닫는 괄호의 **개수만** 비교했습니다. 이 방법이 맞다고 잘못 판단하는 입력은 무엇일까요?',
         '개수는 같지만 순서나 종류가 어긋난 경우를 찾으세요.',
         ['`{[}]`', '`{[]}`', '`{[]`', '`[]}`'], 0,
         '`{[}]` 는 여는 것 둘, 닫는 것 둘로 개수는 같지만 `[` 가 닫히기 전에 `}` 가 와서 틀린 문자열입니다. 스택에 여는 괄호를 넣고 닫는 괄호가 오면 맨 위와 종류가 맞는지 확인해야 잡힙니다. '
         '`{[]}` 는 맞는 문자열이고, `{[]` 와 `[]}` 는 개수가 달라 개수 비교로도 틀렸다고 나옵니다.')

b.choice('깊은 재귀가 멈춘다',
         '디렉터리 크기를 재귀 함수로 더하는 스크립트가 하위 폴더가 수천 단계로 깊은 곳에서 `RecursionError` 로 멈춥니다. 가장 알맞은 고침은 무엇일까요?',
         '함수 호출도 결국 스택에 쌓입니다. 그 스택을 직접 들고 있으면?',
         ['직접 만든 리스트 스택에 디렉터리를 넣고 꺼내는 반복문으로 바꾼다', '`sys.setrecursionlimit(10**9)` 로 한도를 크게 올린다', '재귀 함수를 두 개로 나눠 번갈아 부른다', '`try` 로 `RecursionError` 를 잡고 무시한다'], 0,
         '파이썬은 호출 깊이를 기본 약 1000 으로 막습니다. 할 일을 리스트 스택에 넣고 `while stack:` 으로 꺼내면 깊이 제한이 없고 메모리만 씁니다. '
         '한도를 무작정 올리면 C 스택이 넘쳐 프로세스가 죽을 수 있고, 함수를 나눠도 깊이는 같으며, 오류를 무시하면 크기가 틀립니다.')

b.choice('스레드 사이의 작업 큐',
         '수집 스레드가 작업을 넣고 처리 스레드 4개가 꺼내 갑니다. 큐가 비면 처리 스레드는 기다려야 합니다. 가장 알맞은 것은 무엇일까요?',
         '여러 스레드가 동시에 넣고 빼도 안전하고, 빌 때 기다려 주는 것이 필요합니다.',
         ['`queue.Queue` 의 `put`·`get` (비면 `get` 이 기다림)', '전역 리스트에 `append`·`pop(0)` 하고 비면 `sleep(1)` 후 다시 본다', '`collections.deque` 를 쓰고 비면 바로 다시 `popleft` 를 시도한다', '작업마다 파일을 하나씩 만들고 처리 스레드가 디렉터리를 훑는다'], 0,
         '`queue.Queue` 는 안에 잠금이 있어 스레드 사이에 안전하고, `get()` 은 빌 때 깨어날 때까지 기다리며 `maxsize` 로 넣는 쪽을 늦출 수도 있습니다. '
         '리스트와 `sleep` 은 지연과 경쟁 조건이 생기고, 덱만으로는 기다리기가 없어 빈 덱에서 계속 도는 바쁜 대기가 되며, 파일은 같은 작업을 두 스레드가 집을 수 있습니다.')

b.fill('맨 위를 보기만 하기',
       '리스트 `stack` 을 스택으로 씁니다. 꺼내지 않고 **맨 위 값만 확인**하려고 합니다. 빈칸을 고르세요.',
       '리스트의 끝에 넣고 끝에서 꺼냅니다. 끝을 가리키는 위치는?',
       'if stack and stack[{0}] == "{{":\n    stack.pop()',
       ['-1', '0', 'len(stack)', '1'], [0],
       '`append`·`pop` 이 리스트 끝에서 일어나므로 맨 위는 `stack[-1]` 입니다. `stack[0]` 은 가장 먼저 넣은 바닥, `stack[len(stack)]` 은 범위 밖이라 IndexError, `stack[1]` 은 아래서 두 번째입니다. '
       '`stack and` 로 빈 스택을 먼저 걸러야 IndexError 가 나지 않습니다.')

b.fill('빌 때까지 기다리며 꺼내기',
       '`queue.Queue` 에서 작업을 하나 꺼내되, 5초 동안 아무것도 안 오면 `queue.Empty` 예외가 나게 하려 합니다. 빈칸을 고르세요.',
       '`put` 의 짝입니다.',
       'job = q.{0}(timeout=5)',
       ['get', 'pop', 'popleft', 'take'], [0],
       '`Queue.get(timeout=5)` 은 최대 5초 기다리고 그래도 비었으면 `queue.Empty` 를 냅니다. `timeout` 없이 부르면 올 때까지 계속 기다립니다. `pop`·`popleft` 는 리스트·덱의 메서드이고 `take` 는 없습니다.')

b.order('재귀 없이 디렉터리 크기 더하기',
        '재귀 함수 대신 스택으로 디렉터리 아래 모든 파일 크기를 더합니다. 순서대로 놓으세요.',
        '시작점을 넣고, 꺼내고, 처리하고, 빌 때까지 반복합니다.',
        ['꺼낸 디렉터리의 파일 크기는 합계에 더하고, 하위 디렉터리는 스택에 넣는다', '시작 디렉터리를 스택에 넣는다', '스택이 빌 때까지 꺼내기부터 되풀이한다', '스택에서 디렉터리 하나를 꺼낸다'],
        [1, 3, 0, 2],
        '시작점을 넣고 → 하나 꺼내 → 그 안의 파일은 더하고 하위 디렉터리는 넣고 → 빌 때까지 되풀이합니다. 재귀 호출이 하던 "나중에 돌아올 곳 기억"을 스택이 대신합니다. '
        '스택 대신 큐를 쓰면 얕은 곳부터 넓게 훑는 순서(너비 우선)가 되고, 합계는 같습니다.')

fn(b, 'bad_brace', '설정 파일에서 짝이 안 맞는 중괄호 찾기', 'lines',
    r'''
설정 파일의 줄이 `lines` 에 있는데 중괄호 짝이 어긋난 곳이 있을 수 있습니다. `#` 부터 줄 끝까지는 주석이라 그 안의 괄호는 세지 않습니다.

어긋난 줄 번호(1부터)를 반환하세요. 어긋난 곳이 없으면 0 입니다.

- 짝이 없는 `}` 가 나오면, 처음 나온 그런 `}` 의 줄
- 그런 것이 없는데 닫히지 않은 `{` 가 남으면, 그중 **가장 먼저 연** `{` 의 줄
''', r'''
0 ≤ `lines` 의 길이 ≤ 50,000
''',
    [(['server {', '  # } 옛 설정', '  location / {', '  }'],),
     (['http {', '}', '}'],),
     (['a { }'],)],
    ['- 1번 줄에서 열고, 2번 줄의 `}` 는 주석이라 세지 않음\n- 3번 줄에서 열고 4번 줄에서 닫음\n\n1번 줄의 `{` 가 닫히지 않아 **1** 입니다.',
     '2번 줄까지 짝이 맞았으니 3번 줄의 `}` 는 짝이 없습니다. 답은 **3** 입니다.',
     '한 줄 안에서 열고 닫아 **0** 입니다.'],
    '줄마다 `line.split("#")[0]` 으로 주석을 떼고 한 글자씩 보세요. `{` 면 **줄 번호**를 스택에 넣고 `}` 면 꺼냅니다. 꺼낼 것이 없으면 그 줄이 답이고, 끝까지 갔는데 스택이 남았으면 바닥(`stack[0]`)이 답입니다.',
    r'''
def solution(lines):
    stack = []                                 # 아직 닫히지 않은 { 의 줄 번호
    for n, line in enumerate(lines, 1):
        for ch in line.split('#')[0]:
            if ch == '{':
                stack.append(n)
            elif ch == '}':
                if not stack:
                    return n
                stack.pop()
    return stack[0] if stack else 0
''', r'''
괄호 대신 줄 번호를 넣어 두면 어디서 열었는지 바로 안다
개수만 세면 어긋난 것은 알아도 어느 줄인지는 알 수 없다
''',
    gen=r'''
def make(r, n):
    out, d = [], 0
    for _ in range(n):
        k = r.random()
        if k < .3: out.append('  ' * d + 'server {'); d += 1
        elif k < .6 and d: d -= 1; out.append('  ' * d + '}')
        elif k < .7: out.append('# old }' if r.random() < .5 else 'listen 80; # {')
        elif k < .75: out.append('a { b { } }')
        else: out.append('root /var/www;')
    while d: d -= 1; out.append('  ' * d + '}')
    k = r.random()
    c = [i for i, x in enumerate(out) if x.strip() == '}']
    if k < .4 and c: del out[r.choice(c)]
    elif k < .8: out.insert(r.randint(0, len(out)), '}')
    return json.dumps(out)
def cases():
    r = random.Random(1)
    return ['[]', '["{"]', '["}{"]', '["{ {"]'] + [make(r, r.randint(3, 60)) for _ in range(14)]
def big(): return make(random.Random(5), 45000)
''',
    read='[json.loads(s)]', show='str(r)',
    brute=r'''
import json
def solve(x):
    L = json.loads(x); t = [(n, c) for n, l in enumerate(L, 1) for c in l.split('#')[0] if c in '{}']
    d = 0
    for n, c in t:
        d += 1 if c == '{' else -1
        if d < 0: return str(n)
    if d == 0: return '0'
    # 뒤에서부터 남는 여는 괄호 가운데 가장 앞의 것
    need, ans = 0, 0
    for n, c in reversed(t):
        if c == '}': need += 1
        elif need: need -= 1
        else: ans = n
    return str(ans)
''')

fn(b, 'deepest_call', '호출 추적에서 가장 깊은 경로 찾기', 'trace',
    r'''
함수 호출 기록 `trace` 에 `"enter 이름"` 과 `"exit 이름"` 이 차례로 있습니다. 들어가고 나오는 짝은 모두 맞고, 같은 함수가 다시 불릴 수도 있습니다.

호출이 **가장 깊었던 순간의 경로**를 바깥 함수부터 리스트로 반환하세요. 그런 순간이 여럿이면 처음 것입니다.
''', r'''
2 ≤ `trace` 의 길이 ≤ 100,000
가장 깊은 호출은 1,000 단계 이하
''',
    [(['enter main', 'enter load', 'exit load', 'enter fetch', 'enter retry', 'exit retry', 'exit fetch', 'exit main'],),
     (['enter main', 'enter a', 'exit a', 'enter b', 'exit b', 'exit main'],)],
    ['- main > load 로 2단계까지 갔다가 나옴\n- main > fetch > retry 로 3단계\n\n가장 깊은 경로는 main, fetch, retry 입니다.',
     'main > a 와 main > b 가 모두 2단계라 먼저 나온 main, a 입니다.'],
    '`enter` 면 이름을 스택에 넣고 `exit` 면 꺼냅니다. 넣은 직후의 길이가 지금까지 가장 길 때 스택을 **복사**해 두세요. 복사하지 않고 그대로 담으면 나중에 꺼낼 때 함께 바뀝니다.',
    r'''
def solution(trace):
    stack, best = [], []
    for line in trace:
        kind, name = line.split()
        if kind == 'enter':
            stack.append(name)
            if len(stack) > len(best):
                best = stack[:]                # 복사해 둔다
        else:
            stack.pop()
    return best
''', r'''
스택의 지금 모습이 곧 호출 경로다. 디버거의 backtrace 도 같은 구조다
이름으로 찾아 지우면 같은 함수가 겹쳐 불렸을 때 엉뚱한 칸이 빠진다
''',
    gen=r'''
def make(r, n, deep):
    out, st = [], []
    while len(out) + len(st) < n:
        if st and (len(st) >= deep or r.random() < .48): out.append('exit ' + st.pop())
        else: st.append(r.choice(['load', 'fetch', 'retry', 'parse', 'save'])); out.append('enter ' + st[-1])
    while st: out.append('exit ' + st.pop())
    return json.dumps(out)
def cases():
    r = random.Random(1)
    return ['["enter a", "exit a"]'] + [make(r, r.randint(4, 120), r.randint(1, 9)) for _ in range(10)]
def big(): return make(random.Random(2), 99000, 400)
''',
    read='[json.loads(s)]', show='json.dumps(r)',
    brute=r'''
import json
def solve(x):
    T = json.loads(x); d = 0; best = (0, 0)
    for i, l in enumerate(T):
        if l[1] == 'n': d += 1; best = max(best, (d, -i))
        else: d -= 1
    # 그 순간에서 거꾸로 올라가며 아직 안 닫힌 함수만 모은다
    out, skip = [], 0
    for l in reversed(T[:1 - best[1]]):
        k, n = l.split()
        if k == 'exit': skip += 1
        elif skip: skip -= 1
        else: out.append(n)
    return json.dumps(out[::-1])
''')

if __name__ == '__main__':
    preview(b)
