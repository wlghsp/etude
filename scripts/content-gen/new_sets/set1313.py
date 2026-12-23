import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from algo_fn import fn
# 세트 1313: 알고리즘 단원 135(스택과 큐) 코드 실습 4 — display_order 128(1195 심화·1305 와 같은 값, id 순으로 그 뒤). 코드 편집기 실습만 4개(쉬움→보통), 퀴즈 없음. 심화 아님.
# 근거: 2026-12-15 Jiho 작업량 늘리기(알고리즘 세트 추가, 6묶음 1308~1315). 명세 docs/specs/spec_algorithm_category.md, 편집기 문제 글 형식 docs/specs/spec_code_editor_quests.md.
# 샌드박스 linux(python3 3.10). 학습자는 solution 함수만 쓰고, 채점은 algo_fn 이 숨은 테스트·큰 입력으로 돌린다.
# 실습만 있는 세트라 emit 은 --rewrite 로 만든다(1166 과 같음).
# 겹침 대조: 같은 단원 1160(퀴즈·설정 중괄호·가장 깊은 호출), 1161(괄호 짝과 첫 오류 위치·더 높은 날(단조 스택)·창 최댓값(단조 덱)·경로 정리),
#   1167(곱셈 먼저 계산기·가장 큰 직사각형·작업자 K 명 대기열·실행 취소), 1179(들여쓰기 설정 펼치기·함수별 자기 시간·우선순위 스케줄러(힙)),
#   1187(태그 짝과 첫 오류 줄·중첩 트랜잭션·테넌트 공정 대기열·가시성 타임아웃), 1195(include 한 번씩·토큰 버킷·더 높은 경보로 접기),
#   1305(최솟값을 함께 쌓는 스택·반복 배수를 쌓는 스택·소비자별 오프셋 로그, 퀴즈: 스택 둘로 큐·거꾸로 넣기·LifoQueue·후위 표기).
#   다른 단원: 1151 round_robin(덱 돌리기), 1300 credit_grant(전역 offset), 1303 no_rollback(증가 부분열), 같은 묶음 1308(mem_rise 등)·1312(투 포인터)·1314(그래프).
#   여기서는
#   - uninstall_order(쉬움): 정해진 넣는 순서로 관찰된 꺼낸 순서가 가능한지(필요한 만큼만 넣고 맨 위와 비교하는 스택 흉내). 1167 undo_redo 는 명령을 그대로 실행, 여기는 가능 여부 판정.
#   - gpu_hours: 오래된 묶음부터 '나눠서' 깎고, 기한이 지난 묶음은 앞에서 버리는 큐 + 잔액 합 들고 다니기. 1187 vis_queue 는 메시지를 통째로 꺼내고 다시 보이게 하는 큐,
#     1305 topic_offsets 는 지우지 않고 위치만 옮기는 로그, 1300 credit_grant 는 모두에게 더하는 offset 이라 맨 앞 묶음을 부분 소비하는 것은 처음이다.
#   - span_intact: 짝이 온전한 가장 긴 연속 구간. 스택에 위치를 쌓고 바닥에 '마지막으로 깨진 위치'를 둔다(이름이 안 맞으면 스택을 비우고 바닥을 옮김).
#     1161 check_brackets·1187 tag_check 는 첫 오류 위치를 찾고 멈추며, 1187 tx_log 는 트랜잭션 결과를 계산한다. 깨진 뒤에도 계속 가장 긴 온전한 구간을 재는 것은 처음이다.
#   - overload_retry: 개수 단계마다 스택을 하나씩 두는 '빈도 스택'(가장 많이 밀린 서비스의 가장 최근 작업을 O(1) 에 꺼냄). 1179 prio_sched 는 고정 우선순위 힙,
#     1187 fair_queue 는 돌아가며 꺼내기, 1161 window_max 는 단조 덱이다. 개수가 바뀌는 대로 우선순위가 바뀌는 꺼내기는 처음이다(힙을 늦게 지우는 풀이도 효율적이면 인정).
# 손으로 쓴 숨은 입력은 cases() 의 assert 로 형식·조건을 검사한다.
# 큰 입력 실측(2026-12-15, etude-linux·docker --cpus=1·python 3.10, 한도 3초, 느린 풀이는 timeout 30)은 각 Lab 주석.


b = SetBuilder(1313, '스택과 큐로 풀기 4: 가능한 제거 순서, 기한 있는 사용권 차감, 짝이 온전한 가장 긴 구간, 가장 밀린 서비스의 최신 작업',
               '파이썬 solution 함수를 써서 정해진 설치 순서로 기록된 제거 순서가 가능했는지, 기한이 지나면 사라지는 GPU 사용권을 오래된 것부터 깎은 결과, '
               '수집이 끊겨 짝이 깨진 추적 로그에서 짝이 온전한 가장 긴 구간, 과부하 때 가장 많이 밀린 서비스의 가장 최근 작업부터 꺼내는 순서를 구합니다. '
               '맨 위·맨 앞만 보고 답하는 연습입니다.',
               'linux', '알고리즘', 135, 128, '🧱',
               [{"title": "Python 문서: collections.deque", "url": "https://docs.python.org/3/library/collections.html#collections.deque"},
                {"title": "Python 문서: 리스트를 스택으로 사용하기", "url": "https://docs.python.org/3/tutorial/datastructures.html#using-lists-as-stacks"}], 1313)
b.use_case = '패키지 제거 기록 검증, 기한 있는 사용권 차감, 깨진 추적 로그 살리기, 과부하 때 재시도 순서를 맨 위·맨 앞 한 칸만 보며 수십만 줄에서도 바로 처리할 수 있어요.'
b.advanced = False


fn(b, 'uninstall_order', '기록된 패키지 제거 순서가 가능했나', 'installs, removals',
    r'''
패키지를 `installs` 에 적힌 순서대로 설치합니다. 설치와 제거는 섞어서 할 수 있지만, 의존 관계 때문에 **설치돼 있는 것 중 가장 나중에 설치한 패키지만** 지울 수 있습니다. 지운 패키지는 다시 설치하지 않습니다.

`removals` 는 서버에 남은 제거 순서 기록입니다. 그 순서로 지우는 것이 가능하면 `0` 을, 불가능하면 처음으로 막히는 패키지가 기록에서 **몇 번째인지**(1부터) 반환하세요.
''', r'''
1 ≤ `installs` 의 길이 ≤ 200,000 (이름은 서로 다름)
`removals` 에는 `installs` 의 모든 패키지가 한 번씩 나옵니다
''',
    [(['libc', 'openssl', 'curl', 'nginx'], ['curl', 'openssl', 'nginx', 'libc']),
     (['libc', 'openssl', 'curl', 'nginx'], ['curl', 'libc', 'openssl', 'nginx'])],
    ['- libc, openssl, curl 까지 설치하고 curl, openssl 을 차례로 제거\n- nginx 를 설치하고 nginx, libc 를 차례로 제거\n\n모두 지울 수 있으니 답은 **0** 입니다.',
     'curl 을 지우고 나면 맨 위에 있는 것은 openssl 입니다. 그 아래의 libc 는 아직 지울 수 없어 **2** 번째에서 막힙니다.'],
    '지울 패키지가 아직 설치 전이면 **그 패키지까지만** 설치해 두면 됩니다(더 설치하면 지울 수 있는 것만 줄어듭니다). 설치된 것을 쌓아 두면, 지울 패키지가 맨 위인지만 보면 됩니다. "지울 패키지가 설치돼 있나" 를 쌓아 둔 목록 전체에서 찾으면 패키지가 20만 개일 때 시간이 모자랍니다. 설치 순번을 미리 매겨 두고 "다음에 설치할 순번" 하나와 비교하세요.',
    r'''
def solution(installs, removals):
    order = {name: i for i, name in enumerate(installs)}   # 설치 순번
    stack = []              # 설치돼 있는 패키지의 순번(맨 위가 가장 나중 설치)
    installed = 0           # 다음에 설치할 순번
    for k, name in enumerate(removals, 1):
        p = order[name]
        while installed <= p:       # 아직 설치 전이면 거기까지만 설치
            stack.append(installed)
            installed += 1
        if stack[-1] != p:          # 나중에 설치한 것이 아직 남아 있다
            return k
        stack.pop()
    return 0
''', r'''
지울 패키지가 아직 설치 전이면 그 패키지까지만 설치해 둔다(더 설치하면 선택지만 줄어든다). 그다음엔 맨 위와만 비교하면 된다
패키지마다 한 번 넣고 한 번 빼서 줄마다 O(N). `name in stack` 처럼 리스트를 뒤지면 O(N²) 이 된다
''',
    gen=r'''
def ok(c):
    ls = [l.split() for l in c.split('\n') if l.strip()]
    if ls:
        assert len(set(ls[0])) == len(ls[0])
        assert all(sorted(q) == sorted(ls[0]) for q in ls[1:])
    return c
def valid(r, n, push_p):
    st, nxt, out = [], 0, []
    while len(out) < n:
        if nxt < n and (not st or r.random() < push_p):
            st.append(nxt); nxt += 1
        else:
            out.append(st.pop())
    return out
def spoil(r, q, lo):
    q = q[:]
    i = r.randrange(int(len(q) * lo), len(q) - 1)
    j = r.randrange(i + 1, len(q))
    q[i], q[j] = q[j], q[i]
    return q
def gen(r, names, qs):
    return ' '.join(names) + '\n' + ''.join(' '.join(names[i] for i in q) + '\n' for q in qs)
def cases():
    r = random.Random(13131)
    cs = ['', 'nginx\n', 'nginx\nnginx\n', 'a b\nb a\na b\n', 'a b c\nc a b\nc b a\na c b\n',
          'a b c d\nb c a d\nb d c a\nd a b c\n', 'libc ssl curl\nlibc ssl curl\ncurl ssl libc\nssl curl libc\n']
    names = [f'pkg{i}' for i in range(12)]
    qs = [valid(r, 12, 0.5) for _ in range(6)]
    qs += [spoil(r, q, 0) for q in qs[:4]] + [r.sample(range(12), 12) for _ in range(4)]
    r.shuffle(qs)
    cs.append(gen(r, names, qs))
    names = [f'lib{i:04d}' for i in range(3000)]
    qs = [valid(r, 3000, 0.6), valid(r, 3000, 0.3)]
    qs += [spoil(r, qs[0], 0.5), spoil(r, qs[1], 0.9), valid(r, 3000, 0.9)]
    cs.append(gen(r, names, qs))
    return [ok(c) for c in cs]
def big():
    r = random.Random(13132)
    n = 200000
    names = [f'pkg-{i:06d}' for i in range(n)]
    a = valid(r, n, 0.6)
    return gen(r, names, [a, spoil(r, valid(r, n, 0.6), 0.97)])
_c = cases
def cases(): return [c.split("\n")[0] + "\n" + x + "\n" for c in _c() for x in c.split("\n")[1:] if x.strip()][:40]
''',
    read='(L[0].split(), L[1].split()) if len(L) > 1 else None', show='str(r)',
    brute=r'''
def solve(inp):
    ls = [l.split() for l in inp.split('\n') if l.strip()]
    if not ls:
        return ''
    pos = {p: i for i, p in enumerate(ls[0])}
    out = []
    for q in ls[1:]:
        st, nxt, res = [], 0, 'OK'
        for k, x in enumerate(q, 1):
            p = pos[x]
            if p >= nxt:
                st.extend(range(nxt, p + 1))
                nxt = p + 1
            if st[-1] == p:
                st.pop()
            else:
                res = f'NO {k}'
                break
        out.append(res)
    return '\n'.join(out)
_s = solve
def solve(x):
    y = _s(x).split('\n')[0].split()
    return '0' if y[0] == 'OK' else y[1]
''')

fn(b, 'gpu_hours', '기한이 있는 GPU 사용권을 오래된 것부터 깎기', 'valid, commands',
    r'''
GPU 사용권은 받은 지 `valid` 시간이 지나면 만료됩니다. 시각 g 에 받은 묶음은 `g + valid` 시각부터 쓸 수 없습니다.

`commands` 에는 `[시각, 명령, 양]` 이 시각순으로 들어 있습니다.

- `"GRANT"`: 사용권 한 묶음을 받습니다.
- `"USE"`: 만료되지 않은 묶음을 **먼저 받은 것부터** 깎습니다. 한 묶음이 모자라면 다음 묶음에서 이어 깎습니다.

`"USE"` 마다 쓰고 **남은 잔액**을 리스트에 담아 반환하세요. 잔액이 모자라면 남은 것을 모두 쓰고(잔액 0), **모자란 양을 음수로** 담습니다.
''', r'''
0 ≤ `commands` 의 길이 ≤ 200,000
1 ≤ `valid`, 1 ≤ 양
''',
    [(10, [[0, 'GRANT', 5], [3, 'GRANT', 4], [4, 'USE', 3], [8, 'USE', 4], [13, 'USE', 1]]),
     (5, [[0, 'GRANT', 2], [1, 'USE', 2], [3, 'GRANT', 6], [7, 'USE', 1]])],
    ['- 4시: 0시 묶음에서 3 을 써서 2 + 4 = `6` 이 남음\n- 8시: 0시 묶음의 2 와 3시 묶음의 2 를 써서 `2` 가 남음\n- 13시: 3시 묶음도 10시간이 지나 만료. 쓸 것이 없어 1 이 모자라니 `-1`',
     '1시에 2 를 다 써서 `0` 이 남고, 7시에는 3시 묶음이 아직 살아 있어(8시에 만료) 1 을 쓰고 `5` 가 남습니다.'],
    '받은 순서가 곧 만료 순서라 만료도 사용도 **맨 앞 묶음**에서만 일어납니다. 묶음을 받은 순서대로 줄 세우고, 명령마다 먼저 맨 앞의 기한 지난 묶음을 빼고, 깎을 때는 맨 앞 묶음의 남은 양을 줄이다가 0 이 되면 빼세요. 잔액은 합 하나로 들고 다니면 USE 마다 모든 묶음을 더하지 않아도 됩니다. 다 쓴 묶음을 지우지 않고 건너뛰거나 명령마다 모든 묶음의 기한을 보면 시간이 모자랍니다.',
    r'''
from collections import deque

def solution(valid, commands):
    lots = deque()          # [받은 시각, 남은 양], 앞이 가장 오래된 묶음
    balance = 0
    answer = []
    for t, op, amount in commands:
        while lots and lots[0][0] + valid <= t:    # 기한이 지난 묶음은 맨 앞에 있다
            balance -= lots.popleft()[1]
        if op == 'GRANT':
            lots.append([t, amount])
            balance += amount
        elif amount > balance:
            answer.append(balance - amount)
            lots.clear()
            balance = 0
        else:
            balance -= amount
            while amount:
                take = min(amount, lots[0][1])
                lots[0][1] -= take
                amount -= take
                if lots[0][1] == 0:
                    lots.popleft()
            answer.append(balance)
    return answer
''', r'''
받은 순서 = 만료 순서라 만료와 사용 모두 맨 앞에서만 일어난다. 묶음마다 한 번 들어가고 한 번 나가 전체 O(N)
잔액을 합으로 들고 다녀야 USE 마다 모든 묶음을 더하지 않는다. 다 쓴 묶음을 지우지 않고 건너뛰면 그만큼 다시 지나가 O(N²)
''',
    gen=r'''
import random, collections
def ok(c):
    ls = [l.split() for l in c.split('\n') if l.strip()]
    if ls:
        assert len(ls[0]) == 1 and int(ls[0][0]) >= 1
        ts = [int(x[0]) for x in ls[1:]]
        assert ts == sorted(ts)
        assert all(len(x) == 3 and x[1] in ('GRANT', 'USE') and int(x[2]) >= 1 for x in ls[1:])
    return c
def gen(r, n, D, gap, g_p, ghi, uhi):
    t, out = 0, [f'{D}']
    for _ in range(n):
        t += r.choice(gap)
        if r.random() < g_p:
            out.append(f'{t} GRANT {r.randint(1, ghi)}')
        else:
            out.append(f'{t} USE {r.randint(1, uhi)}')
    return '\n'.join(out) + '\n'
def cases():
    r = random.Random(13133)
    cs = ['', '5\n', '5\n0 USE 3\n', '5\n0 GRANT 3\n0 USE 3\n', '5\n0 GRANT 3\n5 USE 1\n', '5\n0 GRANT 3\n4 USE 1\n9 USE 1\n',
          '10\n0 GRANT 2\n1 GRANT 2\n2 GRANT 2\n3 USE 5\n10 USE 1\n11 USE 1\n', '3\n1 GRANT 4\n1 USE 6\n1 GRANT 1\n2 USE 1\n',
          '100\n0 GRANT 1000000000\n50 USE 999999999\n99 USE 1\n99 USE 1\n', '1\n0 GRANT 5\n1 GRANT 5\n2 GRANT 5\n2 USE 2\n']
    cs += [gen(r, 40, 7, [0, 1, 2, 3], 0.5, 5, 6), gen(r, 300, 20, [0, 1, 2], 0.4, 10, 8),
           gen(r, 3000, 500, [0, 1, 2, 5], 0.5, 100, 90), gen(r, 3000, 40, [1, 3, 10], 0.3, 1000, 300)]
    return [ok(c) for c in cs]
def big():
    r = random.Random(13134)
    parts = [gen(r, 30000, 30000, [0, 1, 2, 3], g, 20, 18).split('\n', 1)[1] for g in (0.7, 0.35, 0.7, 0.2, 0.6)]
    out, t = ['30000'], 0
    for part in parts:
        for l in part.split('\n'):
            if l:
                x = l.split()
                out.append(f'{int(x[0]) + t} {x[1]} {x[2]}')
        t += int(out[-1].split()[0]) - t
    return '\n'.join(out) + '\n'
''',
    read='(int(t[0]), [[int(p[0]), p[1], int(p[2])] for p in (x.split() for x in L[1:]) if p]) if t else None', show='"\\n".join(map(str, r))',
    brute=r'''
import random, collections
def solve(inp):
    ls = [l.split() for l in inp.split('\n') if l.strip()]
    if not ls:
        return 'EXPIRED 0'
    D = int(ls[0][0])
    q = collections.deque()
    bal = lost = 0
    out = []
    for t, op, a in ls[1:]:
        t, a = int(t), int(a)
        while q and q[0][0] + D <= t:
            g, left = q.popleft()
            bal -= left
            lost += left
        if op == 'GRANT':
            q.append([t, a])
            bal += a
        elif a <= bal:
            bal -= a
            while a:
                use = min(a, q[0][1])
                q[0][1] -= use
                a -= use
                if q[0][1] == 0:
                    q.popleft()
            out.append(f'OK {bal}')
        else:
            out.append(f'SHORT {a - bal}')
            q.clear()
            bal = 0
    out.append(f'EXPIRED {lost}')
    return '\n'.join(out)
_s = solve
def solve(x):
    out = []
    for l in _s(x).split('\n'):
        p = l.split()
        if p and p[0] == 'OK': out.append(p[1])
        if p and p[0] == 'SHORT': out.append('-' + p[1])
    return '\n'.join(out)
''')

fn(b, 'span_intact', '수집이 끊긴 추적 로그에서 짝이 온전한 가장 긴 구간', 'logs',
    r'''
추적 로그 `logs` 의 각 원소는 `["start", 이름]` 또는 `["end", 이름]` 입니다. 원래는 괄호처럼 올바르게 겹쳐 있어야 하지만, 수집이 끊겨 중간중간 빠지거나 깨졌습니다.

연속된 구간 안의 모든 `start` 와 `end` 가 **같은 이름끼리 올바르게 짝지어지고** 남는 것이 없으면 그 구간은 온전합니다. 가장 긴 온전한 구간의 **로그 수**를 반환하세요. 없으면 0 입니다.
''', r'''
0 ≤ `logs` 의 길이 ≤ 320,000
''',
    [([['start', 'req'], ['start', 'db'], ['end', 'db'], ['end', 'req'], ['end', 'cache'], ['start', 'auth'], ['end', 'auth']],),
     ([['start', 'cache'], ['end', 'api']],)],
    ['- 1~4번째: `req` 안에 `db` 가 들어 있는 온전한 구간, 길이 4\n- 5번째: 짝이 없는 `end cache`. 이 로그를 지나는 구간은 온전할 수 없음\n- 6~7번째: 길이 2\n\n답은 **4** 입니다.',
     '이름이 서로 달라 짝이 되지 않습니다. 답은 **0** 입니다.'],
    '`start` 는 위치와 함께 쌓고, `end` 가 맨 위와 같은 이름이면 꺼냅니다. 꺼낸 뒤 그 `end` 에서 끝나는 가장 긴 온전한 구간은 **아직 열린 `start` 바로 뒤**부터이고, 열린 것이 없으면 **마지막으로 깨진 위치 바로 뒤**부터입니다. 짝이 없거나 이름이 다른 `end` 를 만나면 쌓인 것을 비우고 깨진 위치를 그곳으로 옮기세요. 시작 위치마다 새로 짝을 맞춰 보면 시간이 모자랍니다.',
    r'''
def solution(logs):
    broken = -1             # 마지막으로 깨진 위치. 그 뒤부터만 온전할 수 있다
    stack = []              # 아직 안 닫힌 start 의 (이름, 위치)
    best = 0
    for i, (op, name) in enumerate(logs):
        if op == 'start':
            stack.append((name, i))
        elif stack and stack[-1][0] == name:
            stack.pop()
            before = stack[-1][1] if stack else broken   # 온전한 구간 바로 앞
            best = max(best, i - before)
        else:                               # 짝이 없거나 이름이 다른 end
            stack.clear()
            broken = i
    return best
''', r'''
end 하나가 짝을 찾으면, 그 end 에서 끝나는 가장 긴 온전한 구간은 '아직 열린 start 바로 뒤'(없으면 마지막으로 깨진 줄 뒤)부터다
이름이 다른 end 는 그 줄을 지나는 온전한 구간을 모두 막아서 스택을 비운다. 줄마다 한 번씩 넣고 빼 O(N)
시작 줄마다 앞으로 짝을 맞춰 보면 온전한 구간이 길 때 O(N²)
''',
    gen=r'''
def ok(c):
    rows = [l.split() for l in c.split('\n') if l.strip()]
    assert all(len(x) == 2 and x[0] in ('start', 'end') for x in rows)
    return c
def healthy(r, n, names, depth):
    out, st = [], []
    while len(out) < n or st:
        if st and (len(out) >= n or len(st) >= depth or r.random() < 0.5):
            out.append(('end', st.pop()))
        else:
            x = r.choice(names); st.append(x); out.append(('start', x))
    return out
def damage(r, rows, k):
    rows = rows[:]
    for _ in range(k):
        i = r.randrange(len(rows))
        if r.random() < 0.5:
            del rows[i]
        else:
            rows[i] = (rows[i][0], rows[i][1] + 'x')
    return rows
def fmt(rows):
    return ''.join(f'{a} {b}\n' for a, b in rows)
def cases():
    r = random.Random(13135)
    cs = ['', 'start a\n', 'end a\n', 'start a\nend a\n', 'start a\nend b\n', 'start a\nstart b\nend b\n',
          'start a\nend a\nstart b\nend b\n', 'end a\nstart a\nend a\nend a\nstart a\nend a\nstart b\nend b\n',
          'start a\nstart b\nend a\nend b\nstart c\nend c\n', 'start a\nstart a\nend a\nend a\n',
          'start x\nstart a\nend a\nstart b\nend b\nend y\nstart z\nend z\n']
    names = ['req', 'db', 'auth', 'cache']
    cs += [fmt(damage(r, healthy(r, 40, names, 4), 3)), fmt(damage(r, healthy(r, 300, names, 6), 8)),
           fmt(damage(r, healthy(r, 3000, names, 12), 20)), fmt(damage(r, healthy(r, 3000, ['a', 'b'], 3), 60))]
    return [ok(c) for c in cs]
def big():
    r = random.Random(13136)
    names = [f'svc{i}' for i in range(40)]
    rows = damage(r, healthy(r, 120000, names, 8), 6) + healthy(r, 150000, names, 8) + damage(r, healthy(r, 30000, names, 8), 5)
    return fmt(rows)
''',
    read='([x.split() for x in L if x.strip()],)', show='str(r)',
    brute=r'''
def solve(inp):
    rows = [l.split() for l in inp.split('\n') if l.strip()]
    base, st = -1, []
    best = (0, 0)
    for i, (op, name) in enumerate(rows):
        if op == 'start':
            st.append((name, i))
        elif st and st[-1][0] == name:
            st.pop()
            s = st[-1][1] + 1 if st else base + 1
            if i - s + 1 > best[0]:
                best = (i - s + 1, s)
        else:
            st.clear()
            base = i
    return f'{best[0]} {best[1] + 1}' if best[0] else '0'
_s = solve
def solve(x): return _s(x).split()[0]
''')

fn(b, 'overload_retry', '과부하 때 가장 밀린 서비스의 최신 작업부터', 'commands',
    r'''
과부하 때는 **가장 많이 밀린 서비스**의 **가장 최근 작업**부터 다시 시도합니다. `commands` 의 명령을 차례로 처리하세요.

- `["PUSH", 서비스, 작업]`: 작업 하나가 대기열에 들어옵니다. 작업 이름은 모두 다릅니다.
- `["POP"]`: 대기 작업이 가장 많은 서비스에서 가장 나중에 들어온 작업을 꺼냅니다. 수가 같은 서비스가 여럿이면 **가장 나중에 들어온 작업**이 더 최근인 서비스를 고릅니다.

`"POP"` 마다 꺼낸 작업 이름을 차례로 담아 반환하세요. 꺼낼 작업이 없으면 `"EMPTY"` 를 담습니다.
''', r'''
0 ≤ `commands` 의 길이 ≤ 200,000
''',
    [([['PUSH', 'api', 'j1'], ['PUSH', 'db', 'j2'], ['PUSH', 'api', 'j3'], ['PUSH', 'db', 'j4'], ['PUSH', 'auth', 'j5'], ['POP'], ['POP'], ['POP']],),
     ([['PUSH', 'api', 'j1'], ['POP'], ['POP']],)],
    ['- 첫 `POP`: api 와 db 가 둘씩. 최근 작업은 db 의 `j4` 가 더 늦음\n- 둘째 `POP`: api 만 둘이라 `j3`\n- 셋째 `POP`: 셋 다 하나씩. 가장 늦은 것은 auth 의 `j5`',
     '`j1` 을 꺼내고 나면 남은 것이 없어 `EMPTY` 입니다.'],
    'POP 마다 모든 서비스의 대기 수를 훑으면 서비스가 수만 개일 때 시간이 모자랍니다. 대기 수 **단계마다** 쌓는 곳을 하나씩 두고, 서비스의 대기 수가 f 가 되는 PUSH 를 f 단계에 쌓아 보세요. 가장 높은 단계의 맨 위가 바로 꺼낼 작업이고, 꺼낸 뒤에도 그 서비스의 아래 단계 기록은 그대로 맞습니다. 가장 높은 단계가 비면 한 단계 내려갑니다.',
    r'''
def solution(commands):
    count = {}              # 서비스 -> 밀린 작업 수
    levels = [[]]           # levels[f]: 밀린 수가 f 가 된 순간의 (서비스, 작업) 을 쌓은 것
    top = 0                 # 지금 가장 많이 밀린 수
    answer = []
    for c in commands:
        if c[0] == 'PUSH':
            svc, job = c[1], c[2]
            f = count.get(svc, 0) + 1
            count[svc] = f
            if f == len(levels):
                levels.append([])
            levels[f].append((svc, job))
            top = max(top, f)
        elif top == 0:
            answer.append('EMPTY')
        else:
            svc, job = levels[top].pop()   # 가장 최근에 그 수가 된 서비스의 작업
            count[svc] -= 1
            if not levels[top]:
                top -= 1
            answer.append(job)
    return answer
''', r'''
밀린 수가 f 인 서비스는 levels[1..f] 에 하나씩 있고, levels[f] 의 자리는 f 번째(= 지금 맨 위) 작업이 들어온 때다
그래서 levels[top] 의 맨 위가 '가장 많이 밀리고, 같으면 맨 위 작업이 가장 최근인' 서비스의 맨 위 작업이다. 꺼내도 아래 단계는 그대로라 PUSH·POP 모두 O(1)
POP 마다 모든 서비스를 훑으면 서비스가 수만 개일 때 시간이 모자란다. (-밀린 수, -맨 위 작업 순번) 힙에 넣고 낡은 항목을 꺼낼 때 버리는 풀이도 O(N log N) 으로 된다
''',
    gen=r'''
def ok(c):
    ids = []
    for l in c.split('\n'):
        p = l.split()
        if p:
            assert (p[0] == 'PUSH' and len(p) == 3) or p == ['POP']
            if p[0] == 'PUSH':
                ids.append(p[2])
    assert len(ids) == len(set(ids))
    return c
def gen(r, n, svcs, push_p, wts=None):
    out = []
    for k in range(n):
        if r.random() < push_p:
            out.append(f'PUSH {r.choices(svcs, wts)[0]} job{k}')
        else:
            out.append('POP')
    return '\n'.join(out) + '\n'
def cases():
    r = random.Random(13137)
    cs = ['', 'POP\n', 'PUSH api j1\n', 'PUSH api j1\nPOP\nPOP\n', 'PUSH api j1\nPUSH db j2\nPOP\nPOP\n',
          'PUSH a j1\nPUSH a j2\nPUSH b j3\nPOP\nPOP\nPOP\n', 'PUSH a j1\nPUSH b j2\nPUSH b j3\nPUSH a j4\nPOP\nPOP\nPUSH b j5\nPOP\nPOP\nPOP\nPOP\n',
          'PUSH x 1\nPUSH x 2\nPUSH x 3\nPOP\nPUSH y 4\nPUSH y 5\nPOP\nPOP\nPOP\n']
    cs += [gen(r, 40, ['api', 'db', 'auth'], 0.6), gen(r, 300, [f's{i}' for i in range(8)], 0.55),
           gen(r, 3000, [f'svc{i}' for i in range(200)], 0.6), gen(r, 3000, ['a', 'b', 'c'], 0.5, [5, 3, 1])]
    return [ok(c) for c in cs]
def big():
    r = random.Random(13138)
    return gen(r, 200000, [f'svc-{i:05d}' for i in range(40000)], 0.62)
''',
    read='([x.split() for x in L if x.strip()],)', show='"\\n".join(map(str, r))',
    brute=r'''
def solve(inp):
    cnt, groups, top, out = {}, [[]], 0, []
    for l in inp.split('\n'):
        p = l.split()
        if not p:
            continue
        if p[0] == 'PUSH':
            f = cnt.get(p[1], 0) + 1
            cnt[p[1]] = f
            if f == len(groups):
                groups.append([])
            groups[f].append((p[1], p[2]))
            top = max(top, f)
        elif top == 0:
            out.append('EMPTY')
        else:
            s, j = groups[top].pop()
            cnt[s] -= 1
            if not groups[top]:
                top -= 1
            out.append(f'{s} {j}')
    return '\n'.join(out)
_s = solve
def solve(x): return '\n'.join(l.split()[-1] for l in _s(x).split('\n') if l.strip())
''')

if __name__ == '__main__':
    preview(b)
