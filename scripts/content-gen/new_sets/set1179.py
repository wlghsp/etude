import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from algo_fn import fn
# 세트 1179: 알고리즘 단원 135(스택과 큐) 심화. 객관식 2 + 빈칸 1 + 순서 1 + 코드 편집기 실습 3(퀴즈 먼저, 실습 뒤).
# 근거: 2026-12-15 Jiho 작업량 늘리기(알고리즘 세트 추가). 명세 docs/specs/spec_algorithm_category.md, 문제 글 형식 docs/specs/spec_code_editor_quests.md.
# 샌드박스 linux(python3 3.10). 학습자는 solution 함수만 쓰고, 채점은 algo_fn 이 숨은 테스트·큰 입력으로 돌린다.
# 겹침: 1160 은 스택·큐 개념과 호출 추적 로그의 가장 깊은 곳(터미널), 1161 은 괄호 검사·다음 높은 날·윈도 최댓값·경로 정리, 1167 은 계산기·가장 큰 직사각형·
#   작업자 K 명 대기열(도착 순서 그대로의 큐 + 비는 시각 힙)·실행 취소. 1119(다른 분야)는 부모 id 가 있는 span 트리의 자기 시간.
#   여기서는 한 단계 깊게: 들여쓰기 설정 블록을 스택으로 경로 평탄화(들여쓰기가 줄면 여러 단계를 한 번에 닫기), enter/exit 호출 로그에서 함수별 자기 시간
#   (스택 프레임에 자식 시간 쌓기, 재귀 깊이 수천이라 재귀 풀이는 멈춤), 도착 시각과 우선순위가 있는 작업을 작업자 한 명이 고르는 스케줄러(도착한 것만 힙에 넣고 쉬는 시간 건너뛰기)를 다룬다.
# 큰 입력 실측(2026-12-15, 이 컨테이너 python 3.13, 한도 3초)은 각 Lab 주석.

# 실측: 바른 풀이 큰 입력 약 0.21초(값 줄 15만, 형제 3만 개 블록 5개), 줄마다 위로 거슬러 올라가 부모를 찾는 풀이는 timeout 30(40초에도 안 끝남)


b = SetBuilder(1179, '스택과 큐 심화: 설정 블록 평탄화, 함수별 자기 시간, 우선순위 작업 스케줄러',
               '파이썬 solution 함수를 써서 스택과 우선순위 큐를 한 단계 깊게 씁니다. 들여쓰기로 중첩된 설정 블록을 `a.b.c=값` 으로 펼치기, '
               'enter/exit 호출 로그에서 함수마다 자기 시간(자식 호출을 뺀 시간) 구하기, 도착 시각과 우선순위가 있는 작업을 작업자 한 명이 고르는 순서를 흉내 냅니다.'
               ' 퀴즈로 자기 시간 계산과 힙에 넣는 튜플의 함정을 먼저 짚습니다.',
               'linux', '알고리즘', 135, 127, '📚',
               [{"title": "Python 문서: 리스트를 스택으로 쓰기", "url": "https://docs.python.org/3/tutorial/datastructures.html#using-lists-as-stacks"},
                {"title": "Python 문서: heapq", "url": "https://docs.python.org/3/library/heapq.html"}], 1179)
b.advanced = True
b.use_case = '중첩 설정을 한 줄 키로 펼쳐 비교하기, 프로파일 로그에서 진짜 느린 함수 찾기, 우선순위 대기열이 실제로 어떤 순서로 돌지 미리 계산하기를 직접 할 수 있어요.'

b.choice('main 의 자기 시간',
         '호출 로그가 아래와 같습니다(왼쪽은 ms). `main` 의 **자기 시간**(자기 구간에서 직접 부른 함수의 시간을 뺀 것)은 얼마일까요?\n\n'
         '```\n0 enter main\n10 enter db\n40 exit db\n45 enter log\n50 exit log\n100 exit main\n```',
         '`main` 이 직접 부른 함수는 몇 개이고 각각 얼마나 걸렸나요?',
         ['65ms', '100ms', '70ms', '95ms'], 0,
         '`main` 은 0~100 으로 100ms, 직접 부른 `db` 30ms 와 `log` 5ms 를 빼면 100 − 30 − 5 = 65ms 입니다. 100ms 는 자식을 뺀 적 없는 전체 시간, '
         '70ms 는 첫 자식만 뺀 값, 95ms 는 자식 시간을 **더하지 않고 덮어써서** 마지막 자식(`log`)만 뺀 값입니다. 스택 프레임마다 자식 시간을 `+=` 로 쌓아야 합니다.')

b.choice('같은 우선순위 두 작업',
         '작업 사전을 힙에 `heapq.heappush(pq, (우선순위, job))` 로 넣습니다(`job` 은 `dict`). **우선순위가 같은** 작업 두 개를 넣으면 어떻게 될까요?',
         '튜플은 첫 칸이 같으면 다음 칸을 비교합니다. 사전끼리 `<` 가 될까요?',
         ['TypeError 가 난다', '먼저 넣은 작업이 먼저 나온다', '나중에 넣은 작업이 먼저 나온다', '둘 중 아무거나 하나가 먼저 나온다'], 0,
         '첫 칸이 같으면 파이썬은 둘째 칸 `dict < dict` 를 비교하려다 `TypeError: \'<\' not supported` 를 냅니다. 힙은 넣은 순서를 지키지 않으므로 "먼저 넣은 것이 먼저"도 보장되지 않습니다. '
         '`(우선순위, 도착시각, 일련번호, job)` 처럼 비교가 끝까지 정해지는 칸을 앞에 두면 오류도 없고 동점 순서도 정해집니다.')

b.fill('들여쓰기가 줄었을 때 닫기',
       '설정 줄을 읽으며 `stack` 에 `(들여쓰기, 블록 이름)` 을 쌓습니다. 지금 줄의 들여쓰기가 `indent` 일 때, 지금 줄의 부모가 아닌 블록을 모두 닫도록 빈칸을 고르세요.',
       '지금 줄과 들여쓰기가 **같은** 블록은 부모일까요, 형제일까요?',
       'while stack and stack[-1][0] {0} indent:\n    stack.pop()',
       ['>=', '>', '<', '!='], [0],
       '들여쓰기가 지금 줄보다 크거나 **같은** 블록은 이미 끝난 형제나 그 아래라 닫아야 합니다. `>` 면 같은 들여쓰기의 앞 형제 블록이 남아 `a.b.c` 가 `a.b.b2.c` 처럼 잘못 이어지고, '
       '`<`·`!=` 는 부모까지 꺼내 버립니다. `while` 이라 들여쓰기가 여러 단계 줄어도 한 번에 닫힙니다.')

b.order('작업자 한 명의 우선순위 스케줄러 한 바퀴',
        '도착 시각순 작업 목록에서, 작업자 한 명이 일이 끝날 때마다 도착한 작업 중 우선순위가 가장 높은 것을 고릅니다. 작업 하나를 처리하는 한 바퀴를 순서대로 놓으세요(맨 처음엔 힙이 비어 있고 지금 시각은 0).',
        '힙에서 꺼내려면 무언가 들어 있어야 하고, 넣을 작업이 도착해 있어야 합니다.',
        ['지금 시각까지 도착한 작업을 모두 힙에 넣는다', '지금 시각에 소요 시간을 더한다(그 작업이 끝난 시각)',
         '힙이 비어 있으면 지금 시각을 다음 작업의 도착 시각으로 당긴다', '힙에서 우선순위가 가장 높은 작업을 꺼내 지금 시각에 시작한다'],
        [2, 0, 3, 1],
        '쉬는 시간이면 다음 도착으로 건너뛰고 → 도착한 것을 모두 넣고 → 가장 앞선 작업을 꺼내 시작하고 → 끝난 시각으로 옮깁니다. 넣기를 건너뛰기보다 먼저 하면 '
        '아무도 도착하지 않은 때 빈 힙에서 꺼내게 되고, 건너뛰지 않고 1ms 씩 시간을 늘리면 쉬는 시간이 긴 입력에서 느려집니다. 작업마다 넣기·꺼내기 O(log N) 이라 전체 O(N log N) 입니다.')


fn(b, 'flat_config', '들여쓰기 설정을 한 줄 키로 펼치기', 'lines',
    r'''
YAML 과 비슷한 설정이 한 줄씩 `lines` 에 들어 있습니다. 안쪽 줄은 공백으로 더 들여 씁니다. 이것을 `server.tls.enabled=true` 처럼 **한 줄짜리 키**로 펼쳐 차례로 반환하세요.

- `:` 로 끝나는 줄(`server:`)은 묶음을 엽니다. 묶음 자체는 답에 담지 않습니다.
- 나머지는 `키: 값` 줄입니다. 첫 `:` 앞이 키, 뒤가 값이고 앞뒤 공백은 뗍니다.
- 어떤 줄이 든 묶음은, 그 위에서 들여쓰기가 더 작은 가장 가까운 묶음입니다.
- 빈 줄과 `#` 으로 시작하는 줄은 건너뜁니다.
''', r'''
1 ≤ `lines` 의 길이 ≤ 160,000
''',
    [(['server:', '  port: 8080', '  tls:', '    enabled: true', '  # 오래된 설정', '  timeout: 30s', 'log:', '  level: info'],),
     (['a: http://x:80', 'b:'],)],
    ['- `port` 는 server 안 → `server.port=8080`\n- `enabled` 는 server 안의 tls 안 → `server.tls.enabled=true`\n- `timeout` 은 들여쓰기가 tls 와 같으니 tls 가 닫히고 server 안 → `server.timeout=30s`\n- `level` 은 log 안 → `log.level=info`',
     '첫 `:` 에서만 나누므로 값은 `http://x:80` 이고 답은 `a=http://x:80` 하나입니다. 비어 있는 묶음 b 는 담지 않습니다.'],
    '열린 블록을 `(들여쓰기, 이름)` 으로 스택에 쌓고, 줄마다 들여쓰기가 지금 줄 이상인 블록을 맨 위에서부터 꺼낸 뒤 남은 이름들이 경로입니다. 들여쓰기가 여러 단계 줄면 여러 개를 한 번에 꺼냅니다. 줄마다 위로 거슬러 올라가 부모를 찾으면 형제 3만 개인 블록에서 줄마다 3만 줄을 되짚습니다.',
    r'''
def solution(lines):
    stack = []                          # 열려 있는 묶음 (들여쓰기, 이름)
    answer = []
    for line in lines:
        s = line.strip()
        if not s or s.startswith('#'):
            continue
        indent = len(line) - len(line.lstrip())
        while stack and stack[-1][0] >= indent:
            stack.pop()
        if s.endswith(':'):
            stack.append((indent, s[:-1].strip()))
        else:
            key, value = s.split(':', 1)
            path = [name for _, name in stack] + [key.strip()]
            answer.append('.'.join(path) + '=' + value.strip())
    return answer
''', r'''
줄마다 넣기 한 번, 꺼내기는 넣은 만큼만이라 전체 O(줄 수 × 깊이)(경로 문자열을 만드는 비용)
진짜 YAML 은 목록(-), 여러 줄 문자열, 따옴표가 있어 PyYAML 같은 파서를 쓴다. 평탄화한 키는 diff 로 두 설정을 비교하기 좋다
''',
    gen=r'''
def tree(r, depth, ind, n, lines):
    for i in range(n):
        if depth < 5 and r.random() < 0.3:
            lines.append(' ' * ind + f'blk{r.randint(0, 99)}:')
            if r.random() < 0.15: lines.append(' ' * (ind + 2) + '# 주석')
            tree(r, depth + 1, ind + 2, r.randint(0, 4), lines)
        else:
            lines.append(' ' * ind + f'key{r.randint(0, 99)}: {r.choice(["on", "10s", "a b", "x:y", "http://h:80/p"])}')
        if r.random() < 0.1: lines.append('')
def cases():
    r = random.Random(11791)
    cs = ['', 'port: 8080\n', 'a:\n  b:\n    c: 1\nd: 2\n', 'a:\n  b:\nc: 3\n', '# 주석\n\nx:\n  # 안쪽 주석\n  y:    z  \n',
          'url: http://h:80/p\nmsg: a: b\n', 'a:\n  b:\n    c:\n      d: 1\n    e: 2\n  f: 3\ng: 4\n', 'a:\n  x: 1\na:\n  y: 2\n']
    for n in (6, 40):
        lines = []; tree(r, 0, 0, n, lines); cs.append('\n'.join(lines) + '\n')
    return cs
def big():
    r = random.Random(11792)
    lines = []
    for s in range(5):
        lines.append(f'svc{s}:')
        lines.append('  env:')
        lines += [f'    VAR_{i}: {r.randint(0, 10 ** 6)}' for i in range(30000)]
        lines.append('  limits:')
        lines.append(f'    cpu: {r.randint(1, 8)}')
    return '\n'.join(lines) + '\n'
''',
    read='(L,)', show='"\\n".join(map(str, r))',
    brute=r'''
def solve(inp):
    st, out = [], []
    for line in inp.split('\n'):
        s = line.strip()
        if not s or s.startswith('#'): continue
        ind = len(line) - len(line.lstrip(' '))
        while st and st[-1][0] >= ind: st.pop()
        if s.endswith(':'):
            st.append((ind, s[:-1].strip()))
        else:
            k, v = s.split(':', 1)
            out.append('.'.join([x for _, x in st] + [k.strip()]) + '=' + v.strip())
    return '\n'.join(out)
''')

fn(b, 'self_time', '호출 로그에서 함수별 자기 시간', 'events',
    r'''
함수 호출 기록 `events` 에 `[시각(ms), "enter" 또는 "exit", 함수]` 가 시각순으로 들어 있습니다. 나중에 들어간 함수가 먼저 나오고, 같은 함수가 자기 자신을 다시 부르기도 합니다.

호출 한 번의 **자기 시간**은 걸린 시간(exit - enter)에서 그 안에서 **직접** 부른 호출들의 걸린 시간을 뺀 것입니다. 함수마다 자기 시간을 모두 더해 `[함수, 자기 시간]` 으로 묶고, 큰 것부터(같으면 이름순) 반환하세요.
''', r'''
2 ≤ `events` 의 길이 ≤ 210,000
호출은 3,000겹 넘게 겹치기도 합니다
''',
    [([[0, 'enter', 'main'], [10, 'enter', 'db'], [40, 'exit', 'db'], [60, 'enter', 'db'], [65, 'enter', 'log'], [70, 'exit', 'log'], [80, 'exit', 'db'], [100, 'exit', 'main']],),
     ([[0, 'enter', 'f'], [2, 'enter', 'f'], [5, 'exit', 'f'], [9, 'exit', 'f']],)],
    ['- main: 100 이 걸렸고 그 안에서 db 를 30, 20 썼으니 100 - 30 - 20 = 50\n- db: 첫 호출 30, 둘째 호출은 20 - log 5 = 15 → 45\n- log: 5',
     '바깥 f 는 9 - 3 = 6, 안쪽 f 는 3 입니다. 더하면 f 는 9 입니다.'],
    '`enter` 면 `[함수, 시작 시각, 자식 시간 0]` 을 쌓고, `exit` 면 꺼내서 걸린 시간에서 자식 시간을 뺀 값을 그 함수에 더한 뒤, 걸린 시간을 새 맨 위(부모)의 자식 시간에 더하세요. 호출 깊이가 수천이라 재귀로 풀면 깊이 한계에 걸리고, 호출마다 그 구간의 줄을 다시 훑으면 깊이 × 줄 수입니다.',
    r'''
def solution(events):
    stack = []                          # [함수, 들어간 시각, 안에서 부른 호출의 시간]
    total = {}
    for t, kind, name in events:
        if kind == 'enter':
            stack.append([name, t, 0])
        else:
            _, start, inner = stack.pop()
            took = t - start
            total[name] = total.get(name, 0) + took - inner
            if stack:
                stack[-1][2] += took
    return sorted(([f, ms] for f, ms in total.items()), key=lambda x: (-x[1], x[0]))
''', r'''
줄마다 O(1) 이라 O(N). 부모에게는 자식의 '자기 시간' 이 아니라 '걸린 시간 전체' 를 넘긴다(손자 시간은 자식 안에 이미 들어 있음)
재귀 호출도 프레임이 따로라 그대로 맞다. cProfile 의 tottime 이 이 자기 시간이고, cumtime 이 걸린 시간 전체다
''',
    gen=r'''
def gen(r, n, depth):
    t, out, st = 0, [], []
    names = ['parse', 'read', 'auth', 'query', 'render', 'cache', 'send']
    def enter(f):
        nonlocal t
        out.append(f'{t} enter {f}'); st.append(f)
    def leave():
        nonlocal t
        out.append(f'{t} exit {st.pop()}')
    enter('main')
    for _ in range(depth):
        t += r.randint(0, 3); enter('walk')
    while len(out) < n:
        t += r.randint(0, 5)
        if len(st) > depth + 1 and r.random() < 0.45: leave()
        elif len(st) < depth + 6: enter(r.choice(names))
        else: leave()
    while st:
        t += r.randint(0, 3); leave()
    return '\n'.join(out) + '\n'
def cases():
    r = random.Random(11793)
    cs = ['', '5 enter a\n5 exit a\n', '0 enter a\n10 exit a\n', '0 enter a\n2 enter b\n9 exit b\n10 exit a\n',
          '0 enter f\n1 enter f\n4 enter f\n5 exit f\n8 exit f\n10 exit f\n', '0 enter b\n3 exit b\n3 enter a\n6 exit a\n',
          '0 enter x\n1 enter y\n3 exit y\n3 enter y\n6 exit y\n9 exit x\n20 enter y\n21 exit y\n']
    cs += [gen(r, 40, 2), gen(r, 3000, 30)]
    return cs
def big():
    return gen(random.Random(11794), 200000, 3000)
''',
    read='([[int(x.split()[0]), *x.split()[1:]] for x in L if x.strip()],)', show='"\\n".join(" ".join(map(str, x)) for x in r)',
    brute=r'''
def solve(inp):
    st, tot = [], {}
    for line in inp.split('\n'):
        if not line.strip(): continue
        t, ev, f = line.split()
        t = int(t)
        if ev == 'enter':
            st.append([f, t, 0])
        else:
            g, t0, ch = st.pop()
            dur = t - t0
            tot[g] = tot.get(g, 0) + dur - ch
            if st: st[-1][2] += dur
    return '\n'.join(f'{f} {s}' for f, s in sorted(tot.items(), key=lambda x: (-x[1], x[0])))
''')

fn(b, 'prio_sched', '우선순위가 있는 작업 대기열의 실행 순서', 'jobs',
    r'''
작업자 한 명이 작업을 하나씩 처리합니다. `jobs` 에는 `[id, 도착 시각, 걸리는 시간, 우선순위]` 가 도착 순서대로 들어 있습니다. 우선순위는 **작을수록 급합니다**.

작업자는 0에 쉬고 있고, 쉬게 될 때마다 그 시각까지 도착한 작업 가운데 우선순위가 가장 작은 것을 바로 시작합니다. 우선순위가 같으면 먼저 도착한 것, 그것도 같으면 id 가 앞서는 것입니다. 시작한 작업은 끝까지 하고, 도착한 작업이 없으면 다음 작업을 기다립니다.

처리한 순서대로 `[id, 시작, 끝]` 을 반환하세요.
''', r'''
1 ≤ `jobs` 의 길이 ≤ 150,000
''',
    [([['a', 0, 5, 2], ['b', 1, 2, 1], ['c', 2, 1, 3], ['d', 3, 2, 1], ['e', 20, 4, 2]],),
     ([['x', 3, 1, 1], ['y', 3, 1, 1]],)],
    ['- 0: 도착한 것은 a 뿐 → `a` 0~5\n- 5: b, c, d 가 와 있음. 우선순위 1 인 b, d 중 먼저 온 `b` 5~7\n- 7: `d` 7~9\n- 9: `c` 9~10\n- 10: 아무도 없어 20 까지 기다림 → `e` 20~24',
     '3 에 함께 도착했고 우선순위도 같으니 id 순서입니다. x 3~4, y 4~5 입니다.'],
    '도착 시각순 목록에 포인터를 두고, 작업자가 쉬게 될 때마다 그 시각까지 도착한 작업을 `(우선순위, 도착, id, 소요)` 튜플로 힙에 넣은 뒤 하나 꺼내세요. 힙이 비었으면 다음 도착 시각으로 건너뜁니다. 고를 때마다 대기 작업 전체를 훑으면 대기열이 수만 개로 쌓이는 큰 입력에서 시간이 모자랍니다.',
    r'''
import heapq

def solution(jobs):
    now = k = 0
    waiting = []                        # 도착한 작업 (우선순위, 도착, id, 걸리는 시간)
    answer = []
    while k < len(jobs) or waiting:
        if not waiting:
            now = max(now, jobs[k][1])
        while k < len(jobs) and jobs[k][1] <= now:
            id_, arrive, took, priority = jobs[k]
            heapq.heappush(waiting, (priority, arrive, id_, took))
            k += 1
        _, _, id_, took = heapq.heappop(waiting)
        answer.append([id_, now, now + took])
        now += took
    return answer
''', r'''
작업마다 넣기·꺼내기 한 번씩 O(N log N). 튜플 앞칸에 비교할 값을 다 두어 동점 순서가 정해지고 TypeError 도 없다
낮은 우선순위가 계속 밀리는 굶주림은 기다린 시간만큼 우선순위를 올려 주는 방식(에이징)으로 막는다
''',
    gen=r'''
import random, heapq
def gen(r, n, gap, dur, pri):
    t, out = 0, []
    for k in range(n):
        t += r.randint(0, gap)
        out.append(f'j{k:06d} {t} {r.randint(0, dur)} {r.randint(1, pri)}')
    return '\n'.join(out) + '\n'
def cases():
    r = random.Random(11795)
    cs = ['', 'a 5 3 1\n', 'a 0 2 1\nb 10 1 1\n', 'a 0 4 2\nb 1 1 2\nc 2 1 1\n', 'b 0 0 1\na 0 3 1\nc 0 1 1\n',
          'a 0 3 5\nb 3 1 1\nc 4 1 1\n', 'a 0 0 2\nb 0 0 1\nc 1 2 1\n', 'z 0 5 3\ny 1 1 3\nx 1 1 3\n']
    cs += [gen(r, 30, 3, 4, 3), gen(r, 3000, 2, 3, 10)]
    return cs
def big():
    return gen(random.Random(11796), 150000, 2, 3, 50)
''',
    read='([[x.split()[0], *I(x.split()[1:])] for x in L if x.strip()],)', show='"\\n".join(" ".join(map(str, x)) for x in r)',
    brute=r'''
import random, heapq
def solve(inp):
    jobs = []
    for line in inp.split('\n'):
        if not line.strip(): continue
        i, a, d, p = line.split()
        jobs.append((int(a), i, int(d), int(p)))
    now, k, pq, out = 0, 0, [], []
    while k < len(jobs) or pq:
        if not pq and jobs[k][0] > now: now = jobs[k][0]
        while k < len(jobs) and jobs[k][0] <= now:
            a, i, d, p = jobs[k]; heapq.heappush(pq, (p, a, i, d)); k += 1
        p, a, i, d = heapq.heappop(pq)
        out.append(f'{i} {now} {now + d}')
        now += d
    return '\n'.join(out)
''')

if __name__ == '__main__':
    preview(b)
