import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1160: 알고리즘 단원 135(스택과 큐) 첫 세트. 객관식 5 + 빈칸 2 + 순서 1 + 실습 2.
# 근거: 2026-12-09 Jiho "진행"(남은 6단원). 명세 docs/specs/spec_algorithm_category.md.
# 샌드박스 linux(python3 3.10). 실습 두 개:
#   1) nginx 꼴 설정 파일(중첩 블록, 주석 안 괄호 포함)에서 짝이 안 맞는 중괄호의 줄 번호를 스택으로 찾는다.
#   2) 함수 호출 추적 로그(enter/exit)에서 가장 깊은 호출 경로를 스택으로 복원한다.
#   값은 setup 마다 무작위이고 기대값은 /var/tmp/.lab_* 에 남긴다(학습자가 root 라 읽을 수 있지만 위협 모델 안이다, 1115 와 같음).
# 겹침: 미들웨어·웹 서버 세트는 nginx -t 로 문법을 확인한다. 여기서는 도구 없이 짝을 맞추는 원리(스택)를 다룬다.
#   큐 쪽은 1151(round_robin, deque)과 1159(윈도의 덱)가 프로그램으로 다뤘고, 이 세트는 개념 퀴즈로만 묻는다. 같은 단원 1161 은 코드 실습이다.

BRACE_GEN = r'''import random
r = random.Random()
lines = []
names = ['upstream', 'server', 'location', 'map', 'limit_except', 'if']
def block(depth):
    n = r.randint(2, 5)
    for _ in range(n):
        ind = '    ' * depth
        k = r.random()
        if depth < 4 and k < 0.35:
            nm = r.choice(names)
            arg = r.choice(['/api', '/static', 'backend', '$host', '($request_method = POST)', 'GET'])
            lines.append(f'{ind}{nm} {arg} {{')
            block(depth + 1)
            lines.append(f'{ind}}}')
        elif k < 0.45:
            lines.append(f'{ind}# 예전 설정: location /old {{ return 301 /new; }}' if r.random() < 0.5 else f'{ind}# TODO }} 정리')
        else:
            lines.append(f'{ind}{r.choice(["proxy_pass http://backend;", "root /var/www;", "add_header X-Id $request_id;", "keepalive 32;", "return 200;", "try_files $uri $uri/ =404;"])}')
while len(lines) < 250:
    lines.append('http {')
    block(1)
    lines.append('}')
# 하나를 망가뜨린다: 닫는 줄 하나를 지우거나(못 닫힌 여는 줄), 닫는 줄 하나를 더 넣는다(남는 닫는 줄)
opens = [i for i, l in enumerate(lines) if l.rstrip().endswith('{') and not l.lstrip().startswith('#')]
if r.random() < 0.5:
    i = r.choice(opens)
    d = 0
    for j in range(i, len(lines)):
        s = lines[j].split('#')[0]
        d += s.count('{') - s.count('}')
        if d == 0:
            break
    del lines[j]
else:
    j = r.randint(10, len(lines) - 10)
    ind = lines[j][:len(lines[j]) - len(lines[j].lstrip())]
    lines.insert(j, ind + '}')
open('/root/algo/site.conf', 'w').write('\n'.join(lines) + '\n')
# 기대값은 문제에 적은 정의 그대로 계산한다
st, ans = [], None
for n, l in enumerate(lines, 1):
    for c in l.split('#')[0]:
        if c == '{':
            st.append(n)
        elif c == '}':
            if not st:
                ans = n
                break
            st.pop()
    if ans:
        break
if ans is None:
    ans = st[0]
open('/var/tmp/.lab_brace', 'w').write(f'{ans}\n')
'''
BRACE_SETUP = (f"rm -f /root/algo/site.conf /tmp/unmatched.txt /var/tmp/.lab_brace && mkdir -p /root/algo && "
               f"echo {base64.b64encode(BRACE_GEN.encode()).decode()} | base64 -d > /var/tmp/.lab_gen.py && python3 /var/tmp/.lab_gen.py; rc=$?; rm -f /var/tmp/.lab_gen.py; exit $rc")

TRACE_GEN = r'''import random
r = random.Random()
fns = ['parse', 'load', 'validate', 'fetch', 'retry', 'decode', 'render', 'save', 'lock', 'flush', 'commit', 'notify']
lines = []
best = []
def call(name, path, depth):
    global best
    path = path + [name]
    lines.append(f'{len(lines) * 3 + 1000} enter {name}')
    if len(path) > len(best):
        best = path
    if depth < r.randint(3, 14):
        for _ in range(r.randint(0, 3)):
            call(r.choice(fns), path, depth + 1)
    lines.append(f'{len(lines) * 3 + 1000} exit {name}')
while len(lines) < 3000:
    call('main', [], 0)
open('/root/algo/trace.log', 'w').write('\n'.join(lines) + '\n')
open('/var/tmp/.lab_deep', 'w').write(' > '.join(best) + '\n')
'''
TRACE_SETUP = (f"rm -f /root/algo/trace.log /tmp/deepest.txt /var/tmp/.lab_deep && mkdir -p /root/algo && "
               f"echo {base64.b64encode(TRACE_GEN.encode()).decode()} | base64 -d > /var/tmp/.lab_gen.py && python3 /var/tmp/.lab_gen.py; rc=$?; rm -f /var/tmp/.lab_gen.py; exit $rc")


def same(f, h):
    """빈 줄과 줄 끝 공백을 빼고 기대값과 같은지"""
    return f'[ -s {h} ] && [ "$(sed "s/[ \\t]*$//" {f} 2>/dev/null | grep .)" = "$(grep . {h})" ]'


b = SetBuilder(1160, '스택과 큐: 짝 맞추기, 되돌리기, 순서대로 처리하기, 깊은 재귀를 반복문으로',
               '나중에 넣은 것을 먼저 꺼내는 스택과 먼저 넣은 것을 먼저 꺼내는 큐를 언제 쓰는지 익힙니다. 괄호 짝 맞추기, 뒤로·앞으로 가기, 스레드 사이의 작업 큐, '
               '재귀 깊이 한계를 스택으로 바꾸는 법을 다루고, 터미널에서는 설정 파일의 짝이 안 맞는 중괄호와 호출 추적 로그의 가장 깊은 호출 경로를 찾습니다.',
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

b.nt('설정 파일에서 짝이 안 맞는 중괄호 찾기',
     '`/root/algo/site.conf` 는 nginx 꼴로 블록이 중첩된 설정 파일인데, 중괄호 하나가 어긋나 있습니다. `#` 뒤는 주석이라 그 안의 괄호는 세지 않습니다.\n\n'
     '어긋난 줄 번호(1부터)를 `/tmp/unmatched.txt` 에 적으세요(숫자만).\n\n'
     '- 짝이 없는 `}` 가 나오면 그 `}` 의 줄\n'
     '- 끝까지 읽었는데 닫히지 않은 `{` 가 남으면 그중 **가장 먼저 연** `{` 의 줄',
     '줄마다 `#` 앞까지만 보고, `{` 면 줄 번호를 스택에 넣고 `}` 면 꺼내세요. 꺼낼 것이 없으면 그 줄이 답입니다. 끝까지 문제가 없었는데 스택이 남아 있으면 바닥(`stack[0]`)이 답입니다. '
     '`grep -c` 로 개수만 세면 어느 줄인지 알 수 없습니다.',
     "python3 - <<'EOF' > /tmp/unmatched.txt\nstack = []\nans = None\nfor n, line in enumerate(open('/root/algo/site.conf'), 1):\n    for c in line.split('#')[0]:\n        if c == '{':\n            stack.append(n)\n"
     "        elif c == '}':\n            if not stack:\n                ans = n\n                break\n            stack.pop()\n    if ans:\n        break\nif ans is None and stack:\n    ans = stack[0]\nprint(ans)\nEOF\ncat /tmp/unmatched.txt\n\n"
     "# 스택에 '여는 괄호 자체' 대신 줄 번호를 넣으면 어디서 열었는지 바로 알 수 있다\n"
     "# 닫는 줄이 빠진 경우 실제로 빠진 곳은 그 블록 끝이지만, 도구가 가리킬 수 있는 것은 닫히지 않은 여는 줄이다(nginx -t 도 파일 끝에서 오류를 낸다)",
     BRACE_SETUP,
     [chk('어긋난 중괄호의 줄 번호가 맞다', same('/tmp/unmatched.txt', '/var/tmp/.lab_brace'))])

b.nt('호출 추적에서 가장 깊은 경로 찾기',
     '`/root/algo/trace.log` 는 함수 호출 추적입니다. 줄 모양은 `1234 enter fetch`, `1240 exit fetch` 이고, 들어가고 나오는 짝이 모두 맞습니다(같은 함수가 다른 곳에서 또 불릴 수 있음).\n\n'
     '호출이 **가장 깊었던 순간의 경로**를 바깥부터 ` > ` 로 이어 `/tmp/deepest.txt` 에 적으세요. 예: `main > load > fetch > retry`. 가장 깊은 순간이 여럿이면 **처음 나온 것**입니다.',
     '`enter` 면 이름을 스택에 넣고 `exit` 면 꺼내세요. 넣은 직후 스택 길이가 지금까지의 최대보다 **크면** 그때의 스택을 복사해 둡니다(`list(stack)`). '
     '복사하지 않고 스택을 그대로 담아 두면 나중에 꺼낼 때 함께 바뀝니다.',
     "python3 - <<'EOF' > /tmp/deepest.txt\nstack, best = [], []\nfor line in open('/root/algo/trace.log'):\n    _, kind, name = line.split()\n    if kind == 'enter':\n        stack.append(name)\n        if len(stack) > len(best):\n            best = list(stack)\n"
     "    else:\n        stack.pop()\nprint(' > '.join(best))\nEOF\ncat /tmp/deepest.txt\n\n"
     "# 스택의 지금 모습이 곧 호출 경로다. 디버거의 backtrace, 분산 추적의 부모-자식 span 도 같은 구조\n"
     "# 같은 이름이 다시 불려도 스택에는 따로 쌓인다. 이름으로 찾아 지우면(remove) 엉뚱한 칸이 빠진다",
     TRACE_SETUP,
     [chk('가장 깊은 호출 경로가 맞다', same('/tmp/deepest.txt', '/var/tmp/.lab_deep'))])

if __name__ == '__main__':
    preview(b)
