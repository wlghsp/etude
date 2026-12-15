import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from algo_lab import Lab, quest
# 세트 1313: 알고리즘 단원 135(스택과 큐) 코드 실습 4 — display_order 128(1195 심화·1305 와 같은 값, id 순으로 그 뒤). 코드 편집기 실습만 4개(쉬움→보통), 퀴즈 없음. 심화 아님.
# 근거: 2026-12-15 Jiho 작업량 늘리기(알고리즘 세트 추가, 6묶음 1308~1315). 명세 docs/specs/spec_algorithm_category.md, 편집기 문제 글 형식 docs/specs/spec_code_editor_quests.md.
# 샌드박스 linux(python3 3.10). 학습자는 빈 뼈대에서 처음부터 쓰고, 채점은 algo_lab.Lab 이 숨은 입력·큰 입력(3초)으로 돌린다.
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


def sol(name, code, notes):
    return (f"cat > /root/algo/{name}.py <<'EOF'\n{code.strip()}\nEOF\n"
            f"python3 /root/algo/{name}.py < /root/algo/{name}_example.txt\n\n" + notes)


# 실측: (패키지 20만 개, 기록 두 줄: OK 와 NO 199222): 바른 풀이 0.33초, 설치됐는지를 쌓아 둔 리스트에서 `in` 으로 찾는 풀이 timeout 30
UNINST = Lab('uninstall_order', r'''
import random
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
''', 'libc openssl curl nginx certbot\ncurl openssl certbot nginx libc\nnginx openssl curl libc certbot\ncurl certbot openssl libc nginx\n', big_limit=3)

UNINST_SOL = sol('uninstall_order', r'''
import sys

lines = [l.split() for l in sys.stdin.read().split('\n') if l.strip()]
if not lines:
    sys.exit()
order = {name: i for i, name in enumerate(lines[0])}   # 설치 순번
for removals in lines[1:]:
    stack = []          # 설치돼 있는 패키지의 순번(맨 위가 가장 나중 설치)
    installed = 0       # 다음에 설치할 순번
    result = 'OK'
    for k, name in enumerate(removals, 1):
        p = order[name]
        while installed <= p:          # 아직 설치 전이면 거기까지만 설치
            stack.append(installed)
            installed += 1
        if stack[-1] == p:
            stack.pop()
        else:                          # 나중에 설치한 것이 아직 남아 있다
            result = f'NO {k}'
            break
    print(result)
''', "# 지울 패키지가 아직 설치 전이면 그 패키지까지만 설치해 둔다(더 설치하면 선택지만 줄어든다). 그다음엔 맨 위와만 비교하면 된다\n"
     "# 패키지마다 한 번 넣고 한 번 빼서 줄마다 O(N). `name in stack` 처럼 리스트를 뒤지면 O(N²) 이 된다")

# 실측: (명령 15만 줄, 쌓였다 줄었다 하는 다섯 구간, SHORT 2031번·만료 46757): 바른 풀이 0.43초,
#   USE 마다 남은 묶음을 모두 더해 잔액을 구하는 풀이 timeout 30, 다 쓴 묶음을 지우지 않고 명령마다 처음부터 훑는 풀이 timeout 30
GPU = Lab('gpu_hours', r'''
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
''', '10\n0 GRANT 5\n3 GRANT 4\n4 USE 3\n8 USE 4\n10 GRANT 6\n13 USE 3\n18 GRANT 1\n20 USE 5\n21 GRANT 2\n22 USE 1\n', big_limit=3)

GPU_SOL = sol('gpu_hours', r'''
import sys
from collections import deque

lines = [l.split() for l in sys.stdin.read().split('\n') if l.strip()]
if not lines:
    print('EXPIRED 0')
    sys.exit()
days = int(lines[0][0])
lots = deque()          # [받은 시각, 남은 양], 앞이 가장 오래된 묶음
balance = expired = 0
for t, op, amount in lines[1:]:
    t, amount = int(t), int(amount)
    while lots and lots[0][0] + days <= t:     # 기한이 지난 묶음은 맨 앞에 있다
        expired += lots[0][1]
        balance -= lots[0][1]
        lots.popleft()
    if op == 'GRANT':
        lots.append([t, amount])
        balance += amount
    elif amount > balance:
        print('SHORT', amount - balance)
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
        print('OK', balance)
print('EXPIRED', expired)
''', "# 받은 순서 = 만료 순서라 만료와 사용 모두 맨 앞에서만 일어난다. 묶음마다 한 번 들어가고 한 번 나가 전체 O(N)\n"
     "# 잔액을 합으로 들고 다녀야 USE 마다 모든 묶음을 더하지 않는다. 다 쓴 묶음을 지우지 않고 건너뛰면 그만큼 다시 지나가 O(N²)")

# 실측: (30만 줄, 가운데 15만 줄이 온전, 답 161594줄): 바른 풀이 0.41초, 시작 줄마다 앞으로 짝을 맞춰 보는 풀이 timeout 30.
#   이름을 보지 않고 개수만 세는 풀이는 예시·숨은 입력 16개 중 8개에서 틀린다
SPAN = Lab('span_intact', r'''
import random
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
''', 'start req\nstart db\nend db\nend req\nend cache\nstart req\nstart auth\nend auth\nstart db\nend db\nend req\nstart cache\nend api\nstart req\nend req\n', big_limit=3)

SPAN_SOL = sol('span_intact', r'''
import sys

rows = [l.split() for l in sys.stdin.read().split('\n') if l.strip()]
broken = -1             # 마지막으로 깨진 줄(0부터), 그 뒤부터만 온전할 수 있다
stack = []              # 아직 안 닫힌 start 의 (이름, 줄)
best_len, best_start = 0, 0
for i, (op, name) in enumerate(rows):
    if op == 'start':
        stack.append((name, i))
    elif stack and stack[-1][0] == name:
        stack.pop()
        start = stack[-1][1] + 1 if stack else broken + 1   # 닫힌 짝 바로 앞 경계
        if i - start + 1 > best_len:
            best_len, best_start = i - start + 1, start
    else:                               # 짝이 없거나 이름이 다른 end
        stack.clear()
        broken = i
print(f'{best_len} {best_start + 1}' if best_len else 0)
''', "# end 하나가 짝을 찾으면, 그 end 에서 끝나는 가장 긴 온전한 구간은 '아직 열린 start 바로 뒤'(없으면 마지막으로 깨진 줄 뒤)부터다\n"
     "# 이름이 다른 end 는 그 줄을 지나는 온전한 구간을 모두 막아서 스택을 비운다. 줄마다 한 번씩 넣고 빼 O(N)\n"
     "# 시작 줄마다 앞으로 짝을 맞춰 보면 온전한 구간이 길 때 O(N²)")

# 실측: (명령 20만 줄, 서비스 4만 개): 바른 풀이 0.24초, POP 마다 모든 서비스를 훑는 풀이 timeout 30.
#   (-대기 수, -맨 위 순번) 힙에 넣고 낡은 항목을 버리는 풀이는 0.51초로 통과(효율적이면 인정)
RETRY = Lab('overload_retry', r'''
import random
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
''', 'PUSH api j1\nPUSH db j2\nPUSH api j3\nPUSH db j4\nPUSH auth j5\nPOP\nPOP\nPOP\nPUSH db j6\nPOP\nPOP\nPOP\nPOP\n', big_limit=3)

RETRY_SOL = sol('overload_retry', r'''
import sys

count = {}              # 서비스 → 밀린 작업 수
levels = [[]]           # levels[f]: 밀린 수가 f 가 된 순간의 (서비스, 작업) 을 쌓은 것
top = 0                 # 지금 가장 많이 밀린 수
for line in sys.stdin.read().split('\n'):
    p = line.split()
    if not p:
        continue
    if p[0] == 'PUSH':
        svc, job = p[1], p[2]
        f = count.get(svc, 0) + 1
        count[svc] = f
        if f == len(levels):
            levels.append([])
        levels[f].append((svc, job))
        top = max(top, f)
    elif top == 0:
        print('EMPTY')
    else:
        svc, job = levels[top].pop()   # 가장 많이 밀린 것 중 가장 최근에 그 수가 된 서비스
        count[svc] -= 1
        if not levels[top]:
            top -= 1
        print(svc, job)
''', "# 밀린 수가 f 인 서비스는 levels[1..f] 에 하나씩 있고, levels[f] 의 자리는 f 번째(= 지금 맨 위) 작업이 들어온 때다\n"
     "# 그래서 levels[top] 의 맨 위가 '가장 많이 밀리고, 같으면 맨 위 작업이 가장 최근인' 서비스의 맨 위 작업이다. 꺼내도 아래 단계는 그대로라 PUSH·POP 모두 O(1)\n"
     "# POP 마다 모든 서비스를 훑으면 서비스가 수만 개일 때 시간이 모자란다. (-밀린 수, -맨 위 작업 순번) 힙에 넣고 낡은 항목을 꺼낼 때 버리는 풀이도 O(N log N) 으로 된다")

b = SetBuilder(1313, '스택과 큐로 풀기 4: 가능한 제거 순서, 기한 있는 사용권 차감, 짝이 온전한 가장 긴 구간, 가장 밀린 서비스의 최신 작업',
               '편집기에 파이썬 코드를 써서 정해진 설치 순서로 기록된 제거 순서가 가능했는지, 기한이 지나면 사라지는 GPU 사용권을 오래된 것부터 깎은 결과, '
               '수집이 끊겨 짝이 깨진 추적 로그에서 짝이 온전한 가장 긴 구간, 과부하 때 가장 많이 밀린 서비스의 가장 최근 작업부터 꺼내는 순서를 구합니다. '
               '맨 위·맨 앞만 보고 답하는 연습입니다. 숨은 입력과 큰 입력(3초 한도)으로 채점합니다.',
               'linux', '알고리즘', 135, 128, '🧱',
               [{"title": "Python 문서: collections.deque", "url": "https://docs.python.org/3/library/collections.html#collections.deque"},
                {"title": "Python 문서: 리스트를 스택으로 사용하기", "url": "https://docs.python.org/3/tutorial/datastructures.html#using-lists-as-stacks"}], 1313)
b.use_case = '패키지 제거 기록 검증, 기한 있는 사용권 차감, 깨진 추적 로그 살리기, 과부하 때 재시도 순서를 맨 위·맨 앞 한 칸만 보며 수십만 줄에서도 바로 처리할 수 있어요.'
b.advanced = False


def lab(L, title, desc, hint, sol):
    quest(b, chk, L, title, desc, hint, sol)


lab(UNINST, '기록된 패키지 제거 순서가 가능했나',
    '`uninstall_order.py` 의 입력 첫 줄은 패키지를 **설치한 순서**(이름은 서로 다름)이고, 다음 줄부터 줄마다 서버 한 대에서 패키지를 **지운 순서** 기록입니다. 기록 한 줄에는 모든 패키지가 한 번씩 나옵니다.\n\n'
    '- 설치는 첫 줄 순서대로만 하고, 설치와 제거는 섞어서 할 수 있습니다(모두 설치하기 전에 지워도 됨).\n'
    '- 의존 관계 때문에 **설치돼 있는 것 중 가장 나중에 설치한 패키지만** 지울 수 있습니다. 지운 패키지는 다시 설치하지 않습니다.\n'
    '- 기록 줄마다, 그 순서로 지우는 것이 가능하면 `OK`, 아니면 처음으로 불가능해지는 패키지가 기록에서 몇 번째인지 `NO 위치`(1부터)를 출력하세요.\n\n'
    '예시 입력의 답은 `OK`, `NO 2`, `NO 3` 을 한 줄씩 쓴 것입니다(둘째 줄은 nginx 를 지우려고 curl 까지 설치했으니 openssl 위에 curl 이 남아 있고, '
    '셋째 줄은 curl·certbot 을 지운 뒤 libc·openssl·nginx 가 남아 openssl 위에 nginx 가 있습니다).',
    '지울 패키지가 아직 설치 전이면 **그 패키지까지만** 설치해 두면 됩니다(더 설치하면 지울 수 있는 것만 줄어듭니다). 설치된 것을 쌓아 두면, 지울 패키지가 맨 위인지만 보면 됩니다. '
    '"지울 패키지가 설치돼 있나" 를 쌓아 둔 목록 전체에서 찾으면 패키지가 20만 개일 때 시간이 모자랍니다. 설치 순번을 미리 매겨 두고 "다음에 설치할 순번" 하나와 비교하세요.',
    UNINST_SOL)

lab(GPU, '기한이 있는 GPU 사용권을 오래된 것부터 깎기',
    '`gpu_hours.py` 의 입력 첫 줄은 사용권의 유효 기간 D(시간, 1 이상 정수)이고, 다음 줄부터 시각순(같은 시각은 줄 순서대로) 명령입니다. 시각과 양은 정수이고 양은 1 이상입니다.\n\n'
    '- `시각 GRANT 양`: 그 시각에 GPU 사용권 한 묶음을 받습니다. 시각 g 에 받은 묶음은 **g + D 시각부터** 쓸 수 없고, 그때 남은 양은 만료됩니다.\n'
    '- `시각 USE 양`: 쓸 수 있는 묶음에서 **가장 먼저 받은 묶음부터** 깎습니다(한 묶음이 모자라면 다음 묶음에서 이어 깎음). 다 깎을 수 있으면 `OK 남은잔액` 을 출력합니다.\n'
    '- 잔액이 모자라면 남은 것을 모두 쓰고 `SHORT 모자란양` 을 출력합니다(잔액은 0 이 됨).\n'
    '- 마지막에 `EXPIRED 만료된양의합` 을 출력합니다. 마지막 명령 시각까지 만료된 것만 셉니다. 입력이 비어 있으면 `EXPIRED 0` 만 출력합니다.\n\n'
    '예시 입력의 답은 `OK 6`, `OK 2`, `OK 3`, `SHORT 4`, `OK 1`, `EXPIRED 5` 를 한 줄씩 쓴 것입니다(13시에 3시 묶음의 남은 2 가 만료, 20시에 10시 묶음의 남은 3 이 만료돼 18시 묶음 1 만 쓰고 4 가 모자랍니다).',
    '받은 순서가 곧 만료 순서라 만료도 사용도 **맨 앞 묶음**에서만 일어납니다. 묶음을 받은 순서대로 줄 세우고, 명령마다 먼저 맨 앞의 기한 지난 묶음을 빼고, 깎을 때는 맨 앞 묶음의 남은 양을 줄이다가 0 이 되면 빼세요. '
    '잔액은 합 하나로 들고 다니면 USE 마다 모든 묶음을 더하지 않아도 됩니다. 다 쓴 묶음을 지우지 않고 건너뛰거나 명령마다 모든 묶음의 기한을 보면 시간이 모자랍니다.',
    GPU_SOL)

lab(SPAN, '수집이 끊긴 추적 로그에서 짝이 온전한 가장 긴 구간',
    '`span_intact.py` 의 입력은 줄마다 추적 로그 `start 이름` 또는 `end 이름` 입니다. 원래 span 은 올바르게 중첩되지만 수집이 끊겨 줄이 빠지거나 이름이 깨진 곳이 있습니다.\n\n'
    '- 연속된 줄 구간이 **온전하다**는 것은, 구간 안의 모든 `start` 가 구간 안에서 **같은 이름의** `end` 와 올바르게 중첩되어 짝지어지고 짝 없는 줄이 하나도 없다는 뜻입니다.\n'
    '- 가장 긴(줄이 가장 많은) 온전한 구간의 `줄수 시작줄번호`(줄 번호는 1부터)를 출력하세요. 길이가 같으면 **가장 앞의 구간**이고, 온전한 구간이 없으면 `0` 입니다.\n\n'
    '예시 입력의 답은 `6 6` 입니다(1~4번 줄은 네 줄짜리 온전한 구간, 5번의 `end cache` 는 짝이 없고, 6~11번 줄이 여섯 줄로 가장 깁니다. 13번 `end api` 는 12번 `start cache` 와 이름이 달라 둘 다 쓸 수 없습니다).',
    '`start` 는 줄 번호와 함께 쌓고, `end` 가 맨 위와 같은 이름이면 꺼냅니다. 꺼낸 뒤 그 `end` 에서 끝나는 가장 긴 온전한 구간은 **아직 열린 `start` 바로 뒤**부터이고, 열린 것이 없으면 **마지막으로 깨진 줄 바로 뒤**부터입니다. '
    '짝이 없거나 이름이 다른 `end` 는 그 줄을 지나는 구간을 모두 막으니 쌓인 것을 비우고 "깨진 줄" 을 그 줄로 옮기세요. 시작 줄마다 앞으로 짝을 맞춰 보면 온전한 구간이 길 때 시간이 모자랍니다.',
    SPAN_SOL)

lab(RETRY, '과부하 때 가장 밀린 서비스의 최신 작업부터',
    '`overload_retry.py` 의 입력은 줄마다 재시도 대기열 명령입니다. 과부하 때는 오래 기다린 요청이 이미 타임아웃됐을 가능성이 커서, **가장 많이 밀린 서비스**의 **가장 최근 작업**부터 처리합니다.\n\n'
    '- `PUSH 서비스 작업id`: 작업 하나가 대기열에 들어옵니다(작업 id 는 모두 다름).\n'
    '- `POP`: 대기 작업이 가장 많은 서비스를 고르고, 그 서비스의 대기 작업 중 **가장 나중에 들어온** 작업을 꺼내 `서비스 작업id` 를 출력합니다. '
    '대기 작업 수가 같은 서비스가 여럿이면 **가장 나중에 들어온 대기 작업이 더 최근인** 서비스를 고릅니다. 대기 작업이 없으면 `EMPTY` 입니다.\n\n'
    '예시 입력의 답은 `db j4`, `api j3`, `auth j5`, `db j6`, `db j2`, `api j1`, `EMPTY` 를 한 줄씩 쓴 것입니다(처음 POP 에서 api·db 가 둘씩 같고 db 의 j4 가 api 의 j3 보다 늦게 들어왔습니다. '
    '셋째 POP 은 셋 다 하나씩이라 가장 늦은 auth 의 j5 입니다).',
    'POP 마다 모든 서비스의 대기 수를 훑으면 서비스가 수만 개일 때 시간이 모자랍니다. 대기 수 **단계마다** 쌓는 곳을 하나씩 두고, 서비스의 대기 수가 f 가 되는 PUSH 를 f 단계에 쌓아 보세요. '
    '가장 높은 단계의 맨 위가 바로 꺼낼 작업이고, 꺼낸 뒤에도 그 서비스의 아래 단계 기록은 그대로 맞습니다. 가장 높은 단계가 비면 한 단계 내려갑니다.',
    RETRY_SOL)

if __name__ == '__main__':
    preview(b)
