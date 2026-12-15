import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from algo_lab import Lab, quest
# 세트 1305: 알고리즘 단원 135(스택과 큐) 응용 — display 128(같은 값의 1195 뒤, id 순). 객관식 2 + 빈칸 1 + 순서 1 + 코드 편집기 실습 3 (퀴즈 먼저).
# 근거: 2026-12-15 Jiho 작업량 늘리기(알고리즘 세트 추가). 명세 docs/specs/spec_algorithm_category.md, 문제 글 형식 docs/specs/spec_code_editor_quests.md.
# 샌드박스 linux(python3 3.10). 학습자는 편집기에서 코드를 처음부터 쓰고(뼈대만), 채점은 algo_lab.Lab 이 숨은 입력·큰 입력으로 돌린다.
# 겹침: 1160 퀴즈는 스택/큐 고르기·뒤로/앞으로·개수만 세기·깊은 재귀·스레드 작업 큐·peek·get(timeout)·재귀 없는 디렉터리 크기 순서,
#   1161 은 단조 스택이 O(N)·덱 pop, 1179 는 자기 시간·같은 우선순위·들여쓰기 닫기·우선순위 스케줄러 순서.
#   실습은 1161 괄호·더 높은 날·창 최댓값·경로 정리, 1167 계산기(중위)·가장 큰 직사각형·작업자 K 명·실행 취소, 1179 설정 평탄화·자기 시간·우선순위 대기열,
#   1187 태그 짝·중첩 트랜잭션·공정 대기열·가시성 타임아웃, 1195 include 한 번씩·토큰 버킷·더 높은 경보로 접기, 1151 round_robin.
#   여기서는
#   - 퀴즈: 스택 두 개로 만든 큐의 상각 비용, 재귀를 스택으로 바꿀 때 방문 순서(거꾸로 넣기), 스레드 안전한 LIFO(queue.LifoQueue), 후위 표기 계산의 스택 모습 순서.
#   - deadline_ctx: 스택의 칸마다 '여기까지의 최솟값'을 함께 쌓아 맨 위만 보고 답하기(최솟값 스택). 1179 self_time 은 시간 빼기, 1187 tx_log 는 키-값 되돌리기.
#   - loop_count: 중첩 반복 블록에서 칸마다 '바깥 반복 수의 곱'을 쌓아 명령마다 실행 횟수 더하기(펼치지 않고). 1179 flat_config 는 이름 잇기, 1195 include_once 는 파일 펼치기.
#   - topic_offsets: 메시지를 한 번만 저장한 로그 + 소비자별 오프셋으로 여러 소비자가 같은 큐를 따로 읽기, 보존 개수를 넘어 지워진 메시지는 건너뛰고 수를 알리기.
#     1187 vis_queue·fair_queue 는 메시지를 꺼내 가는 큐(한 소비자), 여기는 지우지 않고 위치만 옮기는 로그형 큐.
# 큰 입력 실측(etude-linux·python 3.10·--cpus=1, 한도 3초)은 각 Lab 주석.

# 실측(45만 줄, 최대 깊이 약 20만, check 8.7만 번): 바른 풀이 0.26초, check 마다 스택 전체의 min 을 구하는 풀이 timeout 30,
#   최솟값 변수 하나를 들고 그 호출이 빠질 때만 min(스택) 을 다시 구하는 반쯤 맞는 풀이도 timeout 40(마감이 안쪽일수록 이르게 만들어 최솟값이 자주 빠짐)
DL = Lab('deadline_ctx', r'''
import random
def solve(inp):
    st, out = [], []
    for l in inp.split('\n'):
        p = l.split()
        if not p:
            continue
        if p[0] == 'enter':
            d = int(p[2])
            st.append(st[-1] if st and st[-1][0] <= d else (d, p[1]))
        elif p[0] == 'exit':
            st.pop()
        else:
            out.append(f'{st[-1][0]} {st[-1][1]}' if st else 'NONE')
    return '\n'.join(out)
def ok(c):
    depth = 0
    for l in c.split('\n'):
        p = l.split()
        if not p:
            continue
        assert (p[0] == 'enter' and len(p) == 3 and 0 <= int(p[2]) <= 10 ** 12) or (p in (['exit'], ['check']))
        depth += {'enter': 1, 'exit': -1}.get(p[0], 0)
        assert depth >= 0
    return c
def gen(r, n, pre, spread):
    rows, depth, base = [], 0, 10 ** 9
    for i in range(n):
        x = r.random()
        if i < pre or (x < 0.35) or depth == 0:
            rows.append(f'enter f{r.randint(0, 999)} {base - depth * 10 + r.randint(-spread, spread)}'); depth += 1
        elif x < 0.65:
            rows.append('exit'); depth -= 1
        else:
            rows.append('check')
    return ''.join(x + '\n' for x in rows)
def cases():
    r = random.Random(13051)
    cs = ['', 'check\n', 'enter api 500\ncheck\nexit\ncheck\n', 'enter a 100\nenter b 100\ncheck\nexit\ncheck\n',
          'enter a 100\nenter b 300\ncheck\nenter c 50\ncheck\nexit\ncheck\nexit\nexit\ncheck\n',
          'enter a 0\nenter a 0\nenter b 1000000000000\ncheck\n', 'enter x 9\nexit\nenter y 7\ncheck\n']
    cs += [gen(r, 40, 3, 30), gen(r, 3000, 100, 200), gen(r, 3000, 1500, 5000)]
    return [ok(c) for c in cs]
def big():
    return gen(random.Random(13052), 450000, 200000, 500)
''', 'enter api 1000\ncheck\nenter auth 1300\ncheck\nenter db 800\nenter cache 800\ncheck\nexit\nexit\ncheck\nexit\nexit\ncheck\n', big_limit=3)

# 실측(30만 줄, 최대 깊이 약 6만, 실행 횟수 합 약 3.6×10^15): 바른 풀이 0.20~0.26초, 블록을 실제로 펼쳐 세는 풀이와 곱을 인자로 넘기는 재귀 풀이(setrecursionlimit 를 올려도)는
#   깊이 6만에서 세그폴트(종료 코드 139)
LOOP = Lab('loop_count', r'''
import random
def solve(inp):
    mult, cnt = [1], {}
    for l in inp.split('\n'):
        p = l.split()
        if not p:
            continue
        if p[0] == 'repeat' and len(p) == 2:
            mult.append(mult[-1] * int(p[1]))
        elif p == ['end']:
            mult.pop()
        else:
            cnt[p[0]] = cnt.get(p[0], 0) + mult[-1]
    return '\n'.join(f'{k} {cnt[k]}' for k in sorted(cnt))
def ok(c):
    depth = 0
    mult = [1]
    for l in c.split('\n'):
        p = l.split()
        if not p:
            continue
        if p[0] == 'repeat':
            assert len(p) == 2 and 0 <= int(p[1]) <= 1000; depth += 1; mult.append(mult[-1] * int(p[1]))
        elif p[0] == 'end':
            assert p == ['end']; depth -= 1; mult.pop(); assert depth >= 0
        assert mult[-1] <= 10 ** 12
    assert depth == 0
    return c
CMDS = ['pull', 'restart', 'check', 'notify', 'migrate', 'warm', 'drain', 'rollback', 'tag', 'sync']
def gen(r, n, deep, names, hi):
    rows, mult = [], [1]
    for i in range(n):
        x = r.random()
        if i < deep or x < 0.15:
            k = r.choice([1, 1, 1, 2, 3, 0, hi]) if i >= deep else r.choice([1] * 30 + [2])
            if mult[-1] * max(k, 1) > 10 ** 12:
                k = 1
            rows.append('  ' * min(len(mult) - 1, 6) + f'repeat {k}'); mult.append(mult[-1] * k)
        elif x < 0.3 and len(mult) > 1:
            mult.pop(); rows.append('  ' * min(len(mult) - 1, 6) + 'end')
        else:
            rows.append('  ' * min(len(mult) - 1, 6) + f'{r.choice(names)} {r.choice(["web", "db", "-v", "now"])}')
    while len(mult) > 1:
        mult.pop(); rows.append('  ' * min(len(mult) - 1, 6) + 'end')
    return ''.join(x + '\n' for x in rows)
def cases():
    r = random.Random(13053)
    cs = ['', 'pull\n', 'repeat 0\nrestart web\nend\n', 'repeat 2\nrepeat 3\ncheck\nend\nend\ncheck\n', 'repeat 5\nend\nnotify\n',
          'tag a\ntag b\n\n  tag c\n', 'repeat 1000\nrepeat 1000\nrepeat 1000\nsync\nend\nend\nend\n', 'repeat 2\nrepeat 0\npull\nend\nwarm\nend\n']
    cs += [gen(r, 40, 0, CMDS[:4], 5), gen(r, 3000, 0, CMDS, 10), gen(r, 3000, 1200, CMDS, 4)]
    return [ok(c) for c in cs]
def big():
    r = random.Random(13054)
    return gen(r, 300000, 60000, [f'{c}{i}' for c in CMDS for i in range(30)], 7)
''', 'pull web\nrepeat 3\n  restart web\n  repeat 2\n    check health\n  end\nend\nrepeat 0\n  rollback web\nend\nnotify slack\n', big_limit=3)

# 실측(30만 줄, C=5만, 소비자 3020명, READ 10만 번): 바른 풀이 0.30~0.52초(부하에 따라), 소비자마다 덱을 두고 PUB 마다 모두에 복사하는 풀이 timeout 30,
#   maxlen 덱에 두고 READ 마다 list(덱) 으로 바꾸는 풀이 timeout 30
TOPIC = Lab('topic_offsets', r'''
import random
def solve(inp):
    ls = [l for l in inp.split('\n') if l.strip()]
    if not ls:
        return ''
    C = int(ls[0])
    log, pos, out = [], {}, []
    for l in ls[1:]:
        p = l.split()
        if p[0] == 'PUB':
            log.append(p[1])
        else:
            c, k = p[1], int(p[2])
            oldest = max(0, len(log) - C)
            at = pos.get(c, 0)
            lost = max(0, oldest - at)
            at = max(at, oldest)
            got = log[at:at + k]
            pos[c] = at + len(got)
            out.append(f'{c} lost={lost} ' + (' '.join(got) if got else 'EMPTY'))
    return '\n'.join(out)
def ok(c):
    ls = [l for l in c.split('\n') if l.strip()]
    if ls:
        assert int(ls[0]) >= 1
        for l in ls[1:]:
            p = l.split()
            assert (p[0] == 'PUB' and len(p) == 2 and p[1] != 'EMPTY') or (p[0] == 'READ' and len(p) == 3 and int(p[2]) >= 1)
    return c
def gen(r, n, C, active, idle, kmax, pub):
    rows, t = [f'{C}'], 0
    for _ in range(n):
        x = r.random()
        if x < pub:
            rows.append(f'PUB m{t}'); t += 1
        elif x < pub + (1 - pub) * 0.3:
            rows.append(f'READ {r.choice(active)} {r.randint(1, kmax)}')
        else:
            rows.append(f'READ {r.choice(idle)} {r.randint(1, 3)}')
    return ''.join(x + '\n' for x in rows)
def cases():
    r = random.Random(13055)
    cs = ['', '5\n', '1\nREAD a 3\n', '1\nPUB x\nPUB y\nREAD a 5\nREAD a 1\n', '3\nPUB a\nREAD c 1\nPUB b\nPUB c\nPUB d\nPUB e\nREAD c 10\n',
          '2\nPUB a\nPUB b\nREAD x 2\nPUB c\nPUB d\nPUB e\nREAD x 1\nREAD y 1\n', '100\nPUB a\nREAD p 1\nREAD p 1\nPUB b\nREAD p 3\n']
    cs += [gen(r, 60, 4, ['a', 'b'], ['c', 'd', 'e'], 3, 0.5), gen(r, 3000, 50, ['a', 'b', 'c'], [f'g{i}' for i in range(40)], 10, 0.6),
           gen(r, 3000, 1, ['a'], ['b', 'c'], 2, 0.4)]
    return [ok(c) for c in cs]
def big():
    r = random.Random(13056)
    return gen(r, 300000, 50000, [f'svc{i}' for i in range(20)], [f'batch{i}' for i in range(3000)], 40, 0.66)
''', '3\nPUB m1\nPUB m2\nREAD a 1\nPUB m3\nPUB m4\nPUB m5\nREAD a 2\nREAD b 5\nREAD a 4\nREAD b 1\n', big_limit=3)

b = SetBuilder(1305, '스택과 큐 응용: 물려받는 마감, 중첩 반복의 실행 횟수, 보존 개수가 있는 토픽 읽기',
               '스택 두 개로 만든 큐의 비용, 재귀를 스택으로 바꿀 때의 방문 순서, 스레드 사이의 LIFO 대기열, 후위 표기 계산의 스택 모습을 퀴즈로 짚고, '
               '편집기에 파이썬 코드를 써서 중첩 호출에서 지금 유효한 가장 이른 마감, 중첩 반복 블록을 펼치지 않고 센 명령별 실행 횟수, '
               '보존 개수를 넘은 메시지를 건너뛰며 소비자마다 따로 읽는 토픽을 구합니다. 숨은 입력과 큰 입력(3초 한도)으로 채점합니다.',
               'linux', '알고리즘', 135, 128, '🧱',
               [{"title": "Python 문서: 리스트를 스택으로 사용하기", "url": "https://docs.python.org/3/tutorial/datastructures.html#using-lists-as-stacks"},
                {"title": "Python 문서: queue — 동기화된 큐 클래스", "url": "https://docs.python.org/3/library/queue.html"}], 1305)
b.use_case = '호출이 깊어져도 지금 지켜야 할 마감, 반복이 겹친 스크립트의 실제 실행 횟수, 여러 소비자가 나눠 읽는 메시지 로그를 맨 위 한 칸이나 위치 하나만 보고 바로 답할 수 있어요.'

b.choice('스택 두 개로 만든 큐',
         '스택 `inbox`·`outbox` 두 개로 큐를 만듭니다. 넣을 때는 `inbox` 에 push 하고, 꺼낼 때는 `outbox` 가 **비어 있을 때만** `inbox` 의 값을 모두 pop 해 `outbox` 에 push 한 뒤 '
         '`outbox` 에서 pop 합니다. 넣기와 꺼내기를 섞어 모두 N 번 할 때 전체 시간은 어떻게 될까요?',
         '값 하나는 큐에 있는 동안 `inbox` 에서 `outbox` 로 몇 번 옮겨질까요?',
         ['O(N): 값마다 한 번만 옮겨진다', 'O(N²): 꺼낼 때마다 inbox 를 다 옮긴다', 'O(N log N): 옮길 때마다 순서를 다시 맞춘다', 'O(N²): 옮긴 값이 inbox 로 되돌아가기도 한다'], 0,
         '값 하나는 `inbox` 에 한 번 push, `outbox` 로 한 번 옮겨지고(pop + push), `outbox` 에서 한 번 pop 됩니다. 옮기기는 `outbox` 가 빌 때만 하므로 같은 값을 두 번 옮기는 일이 없어 '
         '전체 O(N), 연산 하나당 상각 O(1) 입니다. 꺼내기 한 번이 O(N) 일 때도 있지만(쌓인 값을 한꺼번에 옮길 때) 그 값들은 다시 옮겨지지 않습니다. '
         '`outbox` 가 비지 않았는데도 옮기면 순서가 섞이고, 옮긴 값을 되돌리는 일은 없습니다. 파이썬에서는 `collections.deque` 를 쓰면 되지만, 스택만 있는 환경(불변 리스트 등)에서 이렇게 큐를 만듭니다.')

b.choice('스택으로 바꿨더니 순서가 거꾸로',
         '디렉터리를 재귀 함수로 돌 때는 하위 디렉터리를 `a, b, c` 순서로 방문했습니다. 재귀를 리스트 스택(`append` 로 넣고 `pop()` 으로 꺼냄)으로 바꾸고, '
         '꺼낸 디렉터리의 하위 목록을 `a, b, c` 순서로 넣었더니 `c` 부터 방문합니다. **재귀와 같은 순서**로 방문하려면 어떻게 해야 할까요?',
         '스택은 나중에 넣은 것이 먼저 나옵니다. 가장 먼저 나와야 하는 것은 몇 번째로 넣어야 할까요?',
         ['하위 목록을 거꾸로 넣는다', '`pop(0)` 으로 맨 앞에서 꺼낸다', '꺼낼 때마다 스택을 이름순으로 정렬한다', '`deque` 로 바꾸고 `popleft()` 로 꺼낸다'], 0,
         '`c, b, a` 순서로 넣으면 `a` 가 맨 위라 먼저 나오고, `a` 의 하위가 다시 그 위에 쌓여 `a` 아래를 다 돈 뒤에야 `b` 가 나옵니다. 재귀(깊이 우선)와 같은 순서입니다. '
         '`pop(0)`·`popleft()` 는 큐가 되어 `a, b, c` 를 먼저 다 돌고 그 하위로 내려가는 너비 우선 순서가 되고(`pop(0)` 은 한 번에 O(N) 이기도 함), '
         '스택 전체를 정렬하면 아직 안 돈 위쪽 형제와 하위가 섞여 깊이 우선 순서가 깨집니다.')

b.fill('최근 작업부터 꺼내는 스레드 대기열',
       '수집 스레드 여러 개가 작업을 넣고 처리 스레드가 꺼냅니다. 캐시가 따뜻한 **가장 최근에 넣은 작업부터** 꺼내야 하고, 여러 스레드가 함께 써도 안전하며 비었을 때 `get` 이 기다려야 합니다. 빈칸을 고르세요.',
       '`queue` 모듈에는 꺼내는 순서가 다른 클래스가 여럿 있습니다. 나중에 넣은 것이 먼저 나오는 쪽은?',
       'import queue\njobs = queue.{0}()\njobs.put(job)\nnext_job = jobs.get()',
       ['LifoQueue', 'Queue', 'PriorityQueue', 'SimpleQueue'], [0],
       '`LifoQueue` 는 스택처럼 마지막에 넣은 것을 먼저 내주면서 `Queue` 와 같은 잠금과 기다림(비었을 때 `get` 이 기다림, `timeout` 가능)을 갖습니다. '
       '`Queue`·`SimpleQueue` 는 먼저 넣은 것부터(FIFO), `PriorityQueue` 는 가장 작은 값부터 꺼냅니다. 리스트의 `append`·`pop()` 도 나중 것부터 꺼내지만 비었을 때 기다려 주지 않습니다.')

b.order('후위 표기 계산 중 스택 모습',
        '후위 표기식 `5 1 2 + 4 * + 3 -` 를 스택으로 계산합니다. 숫자는 넣고, 연산자를 만나면 두 값을 꺼내 계산한 결과를 넣습니다. 아래 스택 모습(왼쪽이 바닥)이 **나타나는 순서대로** 놓으세요.',
        '`+` 를 만나면 맨 위 두 값을 꺼냅니다. 먼저 꺼낸 값이 오른쪽 피연산자입니다.',
        ['`[5, 12]`', '`[17, 3]`', '`[5, 1, 2]`', '`[14]`', '`[5, 3, 4]`'],
        [2, 4, 0, 1, 3],
        '5, 1, 2 를 넣어 `[5, 1, 2]` → `+` 로 1+2=3, 4 를 넣어 `[5, 3, 4]` → `*` 로 3×4=12 라 `[5, 12]` → `+` 로 5+12=17, 3 을 넣어 `[17, 3]` → `-` 로 17−3=14 라 `[14]` 입니다. '
        '뺄셈·나눗셈은 먼저 꺼낸 값이 오른쪽(빼는 수)이라 `a = pop(); b = pop(); push(b - a)` 순서가 중요합니다. 괄호와 우선순위가 필요 없어 계산기와 가상 머신이 식을 이 꼴로 바꿔 계산하고, '
        '다 끝났을 때 스택에 값이 하나가 아니면 잘못된 식입니다.')


def lab(L, title, desc, hint, sol):
    quest(b, chk, L, title, desc, hint, sol)


lab(DL, '중첩 호출에 물려받는 마감',
    '`deadline_ctx.py` 의 입력은 줄마다 요청 처리 중의 사건입니다. 호출은 올바르게 중첩되고, 호출이 없을 때 `exit` 이 나오는 일은 없습니다.\n\n'
    '- `enter 이름 마감`: 호출 하나에 들어갑니다. 마감은 절대 시각(ms, 0 이상 10^12 이하 정수)입니다.\n'
    '- `exit`: 가장 안쪽 호출에서 나옵니다.\n'
    '- `check`: 지금 들어가 있는 호출들의 마감 중 **가장 이른 마감**(안쪽 호출이 더 늦은 마감을 줘도 바깥 마감을 넘길 수 없음)을 `마감 이름` 으로 출력합니다. '
    '가장 이른 마감을 준 호출이 여럿이면 **가장 바깥**(먼저 들어간) 호출의 이름입니다. 들어가 있는 호출이 없으면 `NONE` 입니다.\n\n'
    '예시 입력의 답은 `1000 api`, `1000 api`, `800 db`, `1000 api`, `NONE` 을 한 줄씩 쓴 것입니다(auth 의 1300 은 api 의 1000 을 넘지 못하고, db 와 cache 가 같은 800 이면 바깥인 db 입니다).',
    '`check` 마다 들어가 있는 호출 전체에서 가장 작은 마감을 찾으면 호출이 15만 겹일 때 시간이 모자랍니다. 호출에 들어갈 때 "나까지 포함한 가장 이른 마감과 그 이름"을 계산해 함께 쌓아 두면, '
    '나올 때 빼기만 해도 아래 칸에 그 호출 전까지의 답이 남아 있습니다. 같은 마감이면 아래 칸 것을 그대로 물려받으세요.',
    "cat > /root/algo/deadline_ctx.py <<'EOF'\nimport sys\n\nstack = []   # 칸마다 (이 깊이까지 가장 이른 마감, 그 호출 이름)\nout = []\nfor line in sys.stdin.read().split('\\n'):\n    p = line.split()\n    if not p:\n        continue\n"
    "    if p[0] == 'enter':\n        d = int(p[2])\n        if stack and stack[-1][0] <= d:\n            stack.append(stack[-1])\n        else:\n            stack.append((d, p[1]))\n"
    "    elif p[0] == 'exit':\n        stack.pop()\n    elif stack:\n        out.append(f'{stack[-1][0]} {stack[-1][1]}')\n    else:\n        out.append('NONE')\nprint('\\n'.join(out))\nEOF\n"
    "python3 /root/algo/deadline_ctx.py < /root/algo/deadline_ctx_example.txt\n\n"
    "# 칸마다 '여기까지의 최솟값'을 함께 쌓는 최솟값 스택. 넣기·빼기·질의 모두 O(1)\n"
    "# 최솟값 하나만 변수로 들고 있으면 그 호출이 끝났을 때 이전 값으로 되돌릴 수 없다")

lab(LOOP, '중첩 반복 블록의 명령별 실행 횟수',
    '`loop_count.py` 의 입력은 배포 스크립트입니다. 줄 앞뒤 공백은 무시하고 빈 줄은 건너뜁니다. 블록은 올바르게 짝이 맞고, **수만 단계로 깊게 중첩**될 수 있습니다.\n\n'
    '- `repeat N`(N 은 0 이상 1000 이하 정수): 다음 짝 `end` 까지의 블록을 N 번 실행합니다. 블록 안에 다시 `repeat` 이 있을 수 있습니다.\n'
    '- `end`: 가장 안쪽 블록을 닫습니다.\n'
    '- 그 밖의 줄은 명령이고, 줄의 **첫 낱말**이 명령 이름입니다.\n\n'
    '명령 이름마다 스크립트를 끝까지 실행했을 때의 **실행 횟수 합**을 `이름 횟수` 로 이름순(문자열 순서)으로 출력하세요. 한 번도 실행되지 않은 명령(`repeat 0` 안)도 `0` 으로 출력합니다. '
    '실행 횟수는 10^18 을 넘지 않지만, 실제로 하나씩 실행해 세기에는 너무 큽니다.\n\n'
    '예시 입력의 답은 `check 6`, `notify 1`, `pull 1`, `restart 3`, `rollback 0` 을 한 줄씩 쓴 것입니다(check 는 3번 반복 안의 2번 반복이라 3×2=6).',
    '블록에 들어갈 때마다 "바깥 반복 수를 모두 곱한 값"을 하나씩 쌓고, `end` 에서 빼세요. 명령 줄은 맨 위 값만큼 더하면 됩니다. '
    '블록을 실제로 펼치면 횟수만큼 시간이 들고, 블록마다 재귀 함수를 부르면 수만 단계에서 재귀 한도에 걸립니다.',
    "cat > /root/algo/loop_count.py <<'EOF'\nimport sys\n\nmult = [1]   # 칸마다 바깥 반복 수를 모두 곱한 값\ncount = {}\nfor line in sys.stdin.read().split('\\n'):\n    p = line.split()\n    if not p:\n        continue\n"
    "    if p[0] == 'repeat' and len(p) == 2:\n        mult.append(mult[-1] * int(p[1]))\n    elif p == ['end']:\n        mult.pop()\n    else:\n        count[p[0]] = count.get(p[0], 0) + mult[-1]\n"
    "for name in sorted(count):\n    print(name, count[name])\nEOF\n"
    "python3 /root/algo/loop_count.py < /root/algo/loop_count_example.txt\n\n"
    "# 줄마다 O(1). repeat 0 안의 명령도 0 을 더해 두므로 이름은 남는다\n"
    "# 재귀로 블록을 읽으면 호출 스택이 깊이만큼 쌓이는데, 그 스택을 리스트로 직접 들고 있는 것이 이 풀이다")

lab(TOPIC, '보존 개수가 있는 토픽을 소비자마다 따로 읽기',
    '`topic_offsets.py` 의 입력 첫 줄은 보존 개수 C(1 이상)이고, 다음 줄부터 명령입니다. 메시지에는 들어온 순서대로 0, 1, 2, … 위치가 붙고, **가장 최근 C 개만** 남고 그 앞은 지워집니다.\n\n'
    '- `PUB 메시지`: 메시지(공백 없는 낱말, `EMPTY` 는 아님)를 맨 뒤에 붙입니다.\n'
    '- `READ 소비자 k`(k ≥ 1): 그 소비자의 읽을 위치부터 **최대 k 개**를 읽고 위치를 읽은 만큼 옮깁니다. 처음 보는 소비자의 위치는 0 입니다. '
    '소비자마다 위치가 따로라 한 소비자가 읽어도 메시지는 지워지지 않습니다.\n'
    '- 읽을 위치가 이미 지워진 곳이면 남아 있는 가장 오래된 메시지로 건너뛰고, 건너뛴 개수를 `lost` 로 알립니다.\n\n'
    '`READ` 마다 `소비자 lost=건너뛴수 읽은메시지들`(공백으로 구분)을 한 줄씩 출력하세요. 읽은 메시지가 없으면 메시지 대신 `EMPTY` 입니다.\n\n'
    '예시 입력의 답은 `a lost=0 m1`, `a lost=1 m3 m4`, `b lost=2 m3 m4 m5`, `a lost=0 m5`, `b lost=0 EMPTY` 를 한 줄씩 쓴 것입니다(m5 가 들어오면 C=3 이라 m1·m2 가 지워져, a 는 m2 를, b 는 m1·m2 를 건너뜁니다).',
    '메시지는 한 번만 저장하고 소비자마다 **위치 숫자 하나**만 들고 있으세요. 지금 남은 가장 오래된 위치는 `전체 개수 − C`(0 보다 작으면 0)라서 지운 메시지를 실제로 빼지 않아도 계산됩니다. '
    '소비자마다 메시지를 복사해 따로 줄을 세우거나, 읽을 때마다 남은 메시지 전체를 리스트로 바꾸면 소비자 수천 명·메시지 수십만 개에서 시간이 모자랍니다.',
    "cat > /root/algo/topic_offsets.py <<'EOF'\nimport sys\n\nlines = [l for l in sys.stdin.read().split('\\n') if l.strip()]\nout = []\nif lines:\n    keep = int(lines[0])\n    log = []      # 메시지는 한 번만 저장\n    pos = {}      # 소비자 -> 다음에 읽을 위치\n"
    "    for line in lines[1:]:\n        p = line.split()\n        if p[0] == 'PUB':\n            log.append(p[1])\n            continue\n"
    "        who, k = p[1], int(p[2])\n        oldest = max(0, len(log) - keep)\n        at = pos.get(who, 0)\n        lost = max(0, oldest - at)\n        at = max(at, oldest)\n"
    "        got = log[at:at + k]\n        pos[who] = at + len(got)\n        out.append(f'{who} lost={lost} ' + (' '.join(got) if got else 'EMPTY'))\nprint('\\n'.join(out))\nEOF\n"
    "python3 /root/algo/topic_offsets.py < /root/algo/topic_offsets_example.txt\n\n"
    "# 읽기 한 번은 읽은 개수만큼만 든다. 지워진 메시지는 위치 계산으로만 건너뛴다(메모리를 줄이려면 앞부분을 덱으로 잘라 내고 시작 위치를 따로 둔다)\n"
    "# Kafka 같은 로그형 큐가 소비자 그룹마다 오프셋만 기록하는 것과 같은 방식")

if __name__ == '__main__':
    preview(b)
