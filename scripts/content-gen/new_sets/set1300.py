import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from algo_lab import Lab, quest
# 세트 1300: 알고리즘 단원 130(복잡도 감각) 응용 — 1190(display 29, 심화)과 같은 display 29, id 순으로 그 뒤. 객관식 2 + 빈칸 1 + 순서 1 + 코드 편집기 실습 3(퀴즈 먼저). 심화 아님.
# 근거: 2026-12-15 Jiho 작업량 늘리기(알고리즘 세트 추가, 5묶음 1300~1307). 명세 docs/specs/spec_algorithm_category.md, 편집기 문제 글 형식 docs/specs/spec_code_editor_quests.md.
# 샌드박스 linux(python3 3.10). 학습자는 빈 뼈대에서 처음부터 쓰고, 채점은 algo_lab.Lab 이 숨은 입력·큰 입력(3초)으로 돌린다.
# 응용: "흔히 처음 떠올리는 풀이(1분씩 돌리기·모든 쌍·모두에게 하나씩 더하기)" 가 왜 안 되는지 크기로 어림하고, 같은 답을 내는 다른 계산으로 바꾼다.
# 겹침: 1150(복잡도 읽기 퀴즈·cProfile·n 두 배 실측), 1151(중복 제거·대조·세기·대기열·백분위), 1170(두 번 나온 ID·정렬 명단 병합·1차원 구간 합·한 대 뺀 합),
#   1174(메모리·상각 퀴즈, 캐시 재귀·경로 앞부분·2차원 누적 합), 1182(로그 유형 열쇠·와일드카드 열쇠·정렬 한 번·위치로 읽기), 1190(차분 배열·바뀐 팀만 고치기·묶음 크기로 쌍 세기)와 다른 기법:
#   - disk_fill: 1분씩 시뮬레이션하지 않고 다음 사건(정리 작업)까지 올림 나눗셈으로 건너뛰기(사건 중심 시뮬레이션). 같은 분의 정리가 가득 참을 막는 경계 규칙.
#   - clock_skew: 모든 쌍의 |차이| 합을, 정렬한 뒤 값마다 "앞의 i 개와 만드는 차이 합 = x×i − 앞 값들의 합" 으로 더하는 기여도 세기.
#     1190 fault_pairs 는 쌍의 "개수" 를 묶음 크기 c(c−1)/2 로 셌고, 여기는 쌍마다 다른 "값" 의 합을 정렬 순서로 모은다.
#   - credit_grant: 모든 고객에게 한꺼번에 더하기를 하나씩 하지 않고 전역 offset 하나에 더해 두기(저장값 = 잔액 − 그때 offset). 삭제 후 다시 생긴 고객이 옛 지급을 받지 않는 규칙.
#     1190 team_quota 는 바뀐 팀 하나의 몫만 고치는 증분 갱신이고, 여기는 "전체에 같은 값" 을 O(1) 에 적용하는 게으른 갱신이다.
# 퀴즈: 1분씩 돌릴 때의 시간 어림, offset 방식의 저장값, 올림 나눗셈 빈칸, 시간 어림 순서. 1150 의 "100만 건 1초"·"두 배 네 배"·"중첩 반복" 은 크기에서 시간을 고르는 것이고,
#   여기 순서 문제는 코드에서 반복 식을 세워 한도와 비교하는 절차, 객관식은 10¹² 단계라는 특정 상황의 어림이다.
# 큰 입력 실측(2026-12-15, etude-linux·docker --cpus=1·python 3.10, 한도 3초, 느린 풀이는 timeout 30)은 각 Lab 주석.

# 실측: 바른 풀이 큰 입력 0.46초, 1분씩 돌리는 풀이·디스크마다 정리 목록 전체를 훑는 풀이 모두 timeout 30(디스크 2만·정리 20만, 답 0 은 943·never 1912·나머지는 수억~수천억 분)
DISK = Lab('disk_fill', r'''
import random
def solve(inp):
    disks, order, ev, sec = {}, [], {}, None
    for x in inp.split('\n'):
        x = x.strip()
        if x == '--- disks': sec = 'd'; continue
        if x == '--- cleanups': sec = 'c'; continue
        if not x or sec is None: continue
        f = x.split()
        if sec == 'd':
            disks[f[0]] = (int(f[1]), int(f[2]), int(f[3])); order.append(f[0])
        else:
            e = ev.setdefault(f[1], {}); e[int(f[0])] = e.get(int(f[0]), 0) + int(f[2])
    out = []
    for n in order:
        cap, u, r = disks[n]
        if u >= cap:
            out.append(f'{n} 0'); continue
        t0, ans, e = 0, None, ev.get(n, {})
        for te in sorted(e):
            if r > 0:
                hit = t0 + (cap - u + r - 1) // r
                if hit < te:
                    ans = hit; break
            u = max(0, u + r * (te - t0) - e[te]); t0 = te
            if u >= cap:
                ans = te; break
        if ans is None and r > 0:
            ans = t0 + (cap - u + r - 1) // r
        out.append(f'{n} {"never" if ans is None else ans}')
    return '\n'.join(out)
def gen(r, nd, nc, capmax, ratemax, tmax, extra=True):
    names = [f'disk{i:05d}' for i in range(nd)]
    ds, cs = [], []
    for nm in names:
        cap = r.randint(10, capmax)
        rate = r.choice([0] + [r.randint(1, ratemax)] * 9)
        ds.append(f'{nm} {cap} {r.randint(0, cap + cap // 20)} {rate}')
    for _ in range(nc):
        cs.append(f'{r.randint(1, tmax)} {r.choice(names)} {r.randint(1, capmax)}')
    if extra:
        cs += [f'{r.randint(1, tmax)} ghost{i} {r.randint(1, capmax)}' for i in range(3)]
    r.shuffle(cs)
    return '--- disks\n' + ''.join(x + '\n' for x in ds) + '--- cleanups\n' + ''.join(x + '\n' for x in cs)
def cases():
    r = random.Random(13001)
    cs = ['', '--- disks\n--- cleanups\n',
          '--- disks\nd1 100 100 5\n--- cleanups\n',                      # 처음부터 가득
          '--- disks\nd1 100 0 0\n--- cleanups\n3 d1 10\n',               # 늘지 않음
          '--- disks\nd1 100 90 10\n--- cleanups\n1 d1 50\n',             # 1분에 딱 100 이지만 같은 분 정리로 50
          '--- disks\nd1 100 90 10\n--- cleanups\n2 d1 50\n',             # 1분에 가득
          '--- disks\nd1 10 0 3\n--- cleanups\n2 d1 100\n2 d1 1\n5 d1 2\n',  # 같은 분 두 정리, 0 아래로 안 내려감
          '--- disks\nd1 1000 0 1\nd2 50 49 1\n--- cleanups\n1 d2 1\n1 zz 5\n100 d1 0\n',
          '--- disks\nbig 1000000000000 0 1\n--- cleanups\n999999999999 big 5\n',
          '--- disks\na 100 0 10\nb 100 0 10\n--- cleanups\n9 b 10\n10 a 1\n']
    cs += [gen(r, 6, 15, 60, 8, 30), gen(r, 40, 200, 500, 20, 200), gen(r, 300, 3000, 10 ** 6, 1000, 5000)]
    for c in cs:
        sec = None
        for x in c.split('\n'):
            if x.startswith('---'): sec = x; continue
            if not x: continue
            f = x.split(); assert len(f) == (4 if sec == '--- disks' else 3), x
            if sec == '--- disks': assert int(f[1]) >= 1 and int(f[2]) >= 0 and int(f[3]) >= 0
            else: assert int(f[0]) >= 1 and int(f[2]) >= 0
    return cs
def big():
    return gen(random.Random(13002), 20000, 200000, 10 ** 12, 1000, 10 ** 10)
''', '--- disks\ndb1 1000 400 30\nlog2 500 100 50\ntmp3 200 50 0\n--- cleanups\n10 db1 300\n15 log2 100\n8 log2 400\n20 db1 500\n5 nfs 100\n', big_limit=3)

# 실측: 바른 풀이 큰 입력 0.39초, 정렬 뒤 모든 쌍을 두 겹 반복으로 더하는 풀이는 timeout 30(서버 20만·데이터센터 4곳)
SKEW = Lab('clock_skew', r'''
import random
def pair_sum(v):
    v = sorted(v); s = t = 0
    for i, x in enumerate(v):
        t += x * i - s; s += x
    return t
def solve(inp):
    dc, allv = {}, []
    for x in inp.split('\n'):
        f = x.split()
        if len(f) != 3: continue
        dc.setdefault(f[1], []).append(int(f[2])); allv.append(int(f[2]))
    out = [f'{d} {len(v)} {pair_sum(v)}' for d, v in sorted(dc.items())]
    out.append(f'all {len(allv)} {pair_sum(allv)}')
    return '\n'.join(out)
def gen(r, n, dcs, lo, hi):
    return ''.join(f'srv{i:06d} {r.choice(dcs)} {r.randint(lo, hi)}\n' for i in range(n))
def cases():
    r = random.Random(13003)
    cs = ['', 'a1 seoul 5\n', 'a1 seoul 5\na2 seoul 5\n', 'a1 seoul -7\na2 busan 3\n',
          'a1 x -5\na2 x 5\na3 x -5\na4 x 0\n', 'a1 b 1000000\na2 b -1000000\na3 a 0\n']
    cs += [gen(r, 30, ['seoul', 'busan', 'tokyo'], -20, 20), gen(r, 3000, ['dc-a', 'dc-b', 'dc-c', 'dc-d', 'dc-e'], -500000, 500000)]
    for c in cs:
        names = [x.split()[0] for x in c.split('\n') if x]
        assert len(names) == len(set(names)) and all(len(x.split()) == 3 for x in c.split('\n') if x)
    return cs
def big():
    return gen(random.Random(13004), 200000, ['icn-a', 'icn-b', 'nrt-a', 'sin-a'], -1000000, 1000000)
''', 'web1 seoul 5\nweb2 seoul -3\ndb1 busan 12\nweb3 seoul 10\ndb2 busan 2\ncache1 tokyo 7\n', big_limit=3)

# 실측: 바른 풀이 큰 입력 0.44초, GRANT 마다 모든 고객에 더하는 풀이·고객을 볼 때 밀린 GRANT 목록을 합하는 풀이 모두 timeout 30(고객 10만·명령 30만, 출력 16.5만 줄)
CRED = Lab('credit_grant', r'''
import random
def solve(inp):
    st, off, out = {}, 0, []
    for x in inp.split('\n'):
        f = x.split()
        if not f: continue
        op = f[0]
        if op == 'NEW': st[f[1]] = int(f[2]) - off
        elif op == 'GRANT': off += int(f[1])
        elif op == 'DROP': st.pop(f[1], None)
        elif op == 'BAL':
            out.append(f'{f[1]} {st[f[1]] + off}' if f[1] in st else f'{f[1]} none')
        elif op == 'USE':
            c, a = f[1], int(f[2])
            if c not in st: out.append(f'DENY {c} none')
            elif st[c] + off >= a:
                st[c] -= a; out.append(f'OK {c} {st[c] + off}')
            else: out.append(f'DENY {c} {st[c] + off}')
    return '\n'.join(out)
def gen(r, nc, nops, gmax, umax):
    names = [f'c{i:05d}' for i in range(nc)]
    ops = [f'NEW {x} {r.randint(0, umax)}' for x in names]
    for _ in range(nops):
        k = r.random()
        if k < 0.3: ops.append(f'GRANT {r.randint(0, gmax)}')
        elif k < 0.6: ops.append(f'USE {r.choice(names)} {r.randint(1, umax)}')
        elif k < 0.85: ops.append(f'BAL {r.choice(names)}')
        elif k < 0.93: ops.append(f'DROP {r.choice(names)}')
        else: ops.append(f'NEW {r.choice(names)} {r.randint(0, umax)}')
    return ''.join(x + '\n' for x in ops)
def cases():
    r = random.Random(13005)
    cs = ['', 'GRANT 10\n', 'BAL kim\nUSE kim 1\n', 'NEW kim 0\nUSE kim 0\nBAL kim\n',
          'NEW kim 10\nUSE kim 10\nUSE kim 1\nBAL kim\n',
          'NEW kim 5\nGRANT 10\nDROP kim\nNEW kim 5\nBAL kim\nGRANT 1\nBAL kim\n',     # 다시 생기면 옛 지급 없음
          'NEW kim 5\nNEW kim 7\nGRANT 3\nBAL kim\nDROP lee\nDROP kim\nDROP kim\nBAL kim\n',
          'GRANT 100\nNEW a 1\nUSE a 2\nGRANT 1\nUSE a 2\nBAL a\n']
    cs += [gen(r, 5, 40, 10, 30), gen(r, 200, 3000, 50, 200)]
    for c in cs:
        for x in c.split('\n'):
            if not x: continue
            f = x.split(); n = {'NEW': 3, 'GRANT': 2, 'USE': 3, 'BAL': 2, 'DROP': 2}[f[0]]
            assert len(f) == n and all(int(v) >= 0 for v in f[2 if f[0] != 'GRANT' else 1:])
    return cs
def big():
    return gen(random.Random(13006), 100000, 300000, 1000, 100000)
''', 'NEW kim 100\nNEW lee 50\nGRANT 30\nUSE kim 120\nNEW park 10\nGRANT 20\nBAL park\nUSE lee 120\nDROP kim\nNEW kim 5\nGRANT 10\nBAL kim\nBAL lee\nBAL choi\n', big_limit=3)

b = SetBuilder(1300, '복잡도 감각 응용: 1분씩 돌리지 않기, 모든 쌍 없이 차이 합, 모두에게 한 번에 더하기',
               '편집기에 파이썬 코드를 써서, 처음 떠오르는 풀이가 왜 시간 안에 못 끝나는지 크기로 어림하고 같은 답을 내는 다른 계산으로 바꿉니다. '
               '디스크가 가득 차는 분을 1분씩 돌리지 않고 정리 작업 사이를 계산으로 건너뛰어 구하고, 데이터센터마다 서버 시계 차이의 쌍별 합을 모든 쌍을 만들지 않고 구하고, '
               '모든 고객에게 크레딧을 줄 때 하나씩 더하지 않고 잔액을 바로 답합니다. 퀴즈로 시간 어림과 올림 나눗셈을 먼저 짚고, 숨은 입력과 큰 입력(3초 한도)으로 채점합니다.',
               'linux', '알고리즘', 130, 29, '🧮',
               [{"title": "Python 위키: TimeComplexity", "url": "https://wiki.python.org/moin/TimeComplexity"},
                {"title": "Python 문서: 숫자 연산(// 와 %)", "url": "https://docs.python.org/3/library/stdtypes.html#numeric-types-int-float-complex"}], 1300)
b.use_case = '시뮬레이션·쌍 비교·일괄 지급처럼 "하나씩 다 해 보면" 수천억 번이 되는 일을, 계산식과 정렬·offset 하나로 몇 초 안에 끝내게 바꿀 수 있어요.'
b.advanced = False

b.choice('1분씩 돌리면 얼마나 걸릴까',
         '디스크가 가득 차는 분을 구하려고 1분씩 사용량을 더해 가며 확인합니다. 가득 차는 때가 **10¹² 분 뒤**인 디스크가 있고, 파이썬 반복은 1초에 약 **10⁷ 번** 돈다고 합시다. 이 디스크 하나만 따져도 얼마나 걸릴까요?',
         '10¹² 을 10⁷ 로 나눈 초를 시간으로 바꿔 보세요.',
         ['약 하루', '약 17분', '약 70일', '약 2시간 47분'], 0,
         '10¹² ÷ 10⁷ = 10⁵ 초 ≈ 27.8 시간, 약 하루입니다. 디스크가 2만 개면 그 2만 배라 끝나지 않습니다. 약 17분은 1초에 10⁹ 번(C 언어 반복 속도)으로 나눈 값, 약 2시간 47분은 10⁸ 번으로 나눈 값이고, '
         '약 70일은 10⁵ 를 초가 아니라 분으로 읽은 값입니다. 사건(정리 작업)이 없는 동안 사용량은 분마다 같은 만큼 늘기만 하니, 다음 사건까지는 나눗셈 한 번으로 건너뛸 수 있습니다.')

b.choice('한꺼번에 준 크레딧을 offset 으로',
         '모든 고객에게 같은 크레딧을 줄 때마다 고객을 하나씩 고치지 않고 `offset` 에만 더합니다. 고객의 잔액은 `저장값 + offset` 입니다. 지금 `offset` 이 **70** 인데 새 고객이 잔액 **100** 으로 생깁니다. 저장값은 얼마여야 할까요?',
         '저장값에 지금 offset 을 더했을 때 100 이 되어야 합니다.',
         ['30', '100', '170', '0'], 0,
         '저장값 + 70 = 100 이어야 하니 저장값은 30 입니다. 100 을 그대로 저장하면 생기기 전에 준 크레딧 70 을 받은 것처럼 170 이 되고, 170 을 저장하면 240 이 됩니다. 0 이면 잔액이 70 으로 보입니다. '
         '이후 지급은 `offset` 만 늘어나니 이 고객에게도 저절로 반영되고, 사용(빼기)은 저장값에서 바로 뺍니다. 지급 한 번이 고객 수와 상관없이 O(1) 입니다.')

b.fill('가득 찰 때까지 몇 분',
       '디스크가 가득 차려면 `need` 만큼 더 차야 하고(need ≥ 1), 1분에 `r` 씩 찹니다(r ≥ 1). 가득 차는 데 걸리는 **최소 분 수**(올림)를 정수 계산으로 구하는 빈칸을 고르세요.',
       'need 가 r 로 나눠떨어질 때와 아닐 때를 둘 다 넣어 보세요(need=60, r=30 / need=61, r=30).',
       'need = cap - used\nminutes = {0}',
       ['(need + r - 1) // r', '(need + r + 1) // r', '(need + r - 1) / r', 'need // r'], [0],
       '`(need + r − 1) // r` 는 나눠떨어지면 그 몫, 아니면 몫 + 1 입니다(60, 30 → 2, 61, 30 → 3). `(need + r + 1) // r` 는 나눠떨어질 때 하나 더 많고(60, 30 → 91 // 30 = 3), `need // r` 는 내림이라 61, 30 에서 2분으로 덜 찹니다. '
       '`/` 는 실수 나눗셈이라 `(need + r − 1) / r` 는 2.97, 3.0 처럼 소수가 나옵니다. `math.ceil(need / r)` 도 되지만 2⁵³(약 9×10¹⁵)을 넘는 큰 수에서는 실수 오차가 생겨 정수 계산이 안전합니다. `-(-need // r)` 도 같은 올림입니다.')

b.order('고치기 전에 시간 어림하기',
        '숨은 큰 입력 한도가 3초인 문제에서, 지금 짠 코드가 시간 안에 끝날지 돌려 보기 전에 어림합니다. 순서대로 놓으세요.',
        '크기를 알아야 식에 넣을 수 있고, 연산 수가 나와야 시간으로 바꿀 수 있습니다.',
        ['반복 횟수를 1초에 약 10⁷ 번으로 나눠 걸리는 시간을 어림하고 한도와 비교한다',
         '문제 조건에서 입력 크기 N 의 최댓값(예: 서버 20만 대)을 확인한다',
         '한도를 넘으면 그 반복을 없애는 다른 계산(정렬 한 번, 사전, 계산식)을 찾는다',
         '앞 식에 확인한 N 을 넣어 전체 반복 횟수(예: 4×10¹⁰)를 구한다',
         '코드에서 가장 안쪽 반복이 도는 횟수를 위에서 최댓값을 확인한 그 N 의 식(예: N²)으로 적는다'],
        [1, 4, 3, 0, 2],
        'N 의 최댓값을 확인하고 → 가장 안쪽 반복의 횟수를 N 의 식으로 적고 → 거기에 N 을 넣어 횟수를 구하고 → 1초에 약 10⁷ 번(파이썬 기준)으로 나눠 한도와 비교한 뒤 → 넘으면 반복을 없앨 방법을 찾습니다. '
        '20만 대의 모든 쌍이면 N² = 4×10¹⁰ 번, 약 4000초라 3초 한도를 크게 넘습니다. 정렬(N log N ≈ 3.5×10⁶) 한 번으로 바꾸면 1초 안쪽입니다.')


def lab(L, title, desc, hint, sol):
    quest(b, chk, L, title, desc, hint, sol)


lab(DISK, '디스크가 가득 차는 분',
    '`disk_fill.py` 의 입력은 `--- disks` 줄 아래 디스크 `이름 용량 지금사용량 분당증가`, `--- cleanups` 줄 아래 정리 작업 `분 이름 비우는양` 입니다(모두 0 이상의 정수, 용량과 분은 1 이상, 빈 줄은 무시). '
    '정리 작업 줄은 시각순이 아니고, 없는 디스크의 정리는 무시합니다.\n\n'
    '- 0분의 사용량은 `지금사용량` 입니다. 1분부터 매분 먼저 `분당증가` 만큼 늘고, 그 분에 정리 작업이 있으면 비우는 양을 모두 뺍니다(0 아래로는 내려가지 않음).\n'
    '- 그렇게 **정리까지 마친 사용량**이 용량 이상이 되는 첫 분이 가득 차는 분입니다. 0분에 이미 용량 이상이면 0 입니다.\n'
    '- 끝내 가득 차지 않으면 `never` 입니다.\n\n'
    '디스크마다 입력 순서대로 `이름 분` 을 한 줄씩 출력하세요. 분은 10¹² 을 넘을 수 있습니다.\n\n'
    '예시 입력의 답은 `db1 47`, `log2 18`, `tmp3 never` 입니다(log2 는 8분에 딱 500 이 되지만 같은 분의 정리로 100 이 되어 18분에 차고, tmp3 는 늘지 않으며 nfs 정리는 없는 디스크라 무시합니다).',
    '정리가 없는 동안 사용량은 매분 같은 만큼 늘 뿐이라, 지금 분 t0·사용량 u 에서 가득 차는 분은 `t0 + 올림((용량 − u) / 분당증가)` 로 바로 나옵니다. '
    '디스크마다 정리 작업을 분 순으로 정렬해 두고, 다음 정리 분보다 **먼저** 차면 그 분이 답이고, 아니면 그 정리 분까지 한 번에 건너뛰어 사용량을 고친 뒤 다시 보세요. '
    '정리 분과 같은 분에 차는 경우는 정리를 먼저 빼고 판단합니다. 1분씩 돌리면 10¹² 분이 걸리는 디스크가 있습니다.',
    "cat > /root/algo/disk_fill.py <<'EOF'\nimport sys\n\ndisks, order, events, part = {}, [], {}, None\nfor x in sys.stdin.read().split('\\n'):\n    x = x.strip()\n"
    "    if x in ('--- disks', '--- cleanups'):\n        part = x\n        continue\n    if not x or part is None:\n        continue\n    f = x.split()\n"
    "    if part == '--- disks':\n        disks[f[0]] = (int(f[1]), int(f[2]), int(f[3]))\n        order.append(f[0])\n    else:\n"
    "        e = events.setdefault(f[1], {})\n        e[int(f[0])] = e.get(int(f[0]), 0) + int(f[2])\n\n"
    "def fill_minute(cap, used, rate, ev):\n    if used >= cap:\n        return 0\n    t = 0\n    for te in sorted(ev):\n"
    "        if rate > 0 and t + (cap - used + rate - 1) // rate < te:\n            return t + (cap - used + rate - 1) // rate\n"
    "        used = max(0, used + rate * (te - t) - ev[te])\n        t = te\n        if used >= cap:\n            return te\n"
    "    return t + (cap - used + rate - 1) // rate if rate > 0 else 'never'\n\n"
    "for n in order:\n    print(n, fill_minute(*disks[n], events.get(n, {})))\nEOF\n"
    "python3 /root/algo/disk_fill.py < /root/algo/disk_fill_example.txt\n\n"
    "# 사건(정리) 사이에는 사용량이 일정하게 늘 뿐이라 올림 나눗셈 한 번으로 건너뛴다. 디스크마다 O(정리 수 log 정리 수)\n"
    "# 1분씩 도는 시뮬레이션은 답(분)에 비례해 느려지고, 사건 중심으로 바꾸면 사건 수에만 비례한다")

lab(SKEW, '데이터센터마다 서버 시계 차이의 합',
    '`clock_skew.py` 의 입력은 줄마다 `서버 데이터센터 오프셋` 입니다. 오프셋은 기준 시계와의 차이(ms, 음수일 수 있는 정수)이고 서버 이름은 겹치지 않습니다. 필드가 셋이 아닌 줄은 무시합니다.\n\n'
    '분산 추적에서 서버끼리 시계가 어긋난 정도를 보려고, 데이터센터마다 **서버 두 대씩 짝지은 모든 쌍**의 `|오프셋 차이|` 를 더합니다(한 쌍은 한 번만).\n\n'
    '데이터센터 이름순으로 `데이터센터 서버수 차이합` 을 출력하고, 마지막 줄에 데이터센터를 가리지 않은 전체 `all 서버수 차이합` 을 출력하세요. 서버가 하나뿐이면 차이합은 0, 입력이 비어 있으면 `all 0 0` 만 출력합니다.\n\n'
    '예시 입력의 답은 `busan 2 10`, `seoul 3 26`, `tokyo 1 0`, `all 6 101` 입니다(seoul 은 −3, 5, 10 이라 8 + 13 + 5 = 26).',
    '오프셋을 **정렬**하면 i 번째 값 x(0부터)는 앞의 i 개보다 크거나 같으니, 앞의 i 개와 만드는 차이의 합은 `x × i − (앞 i 개의 합)` 입니다. 앞 값들의 합을 하나 들고 가며 한 번 훑으면 됩니다. '
    '데이터센터별 목록은 사전에 모으세요. 모든 쌍을 만들면 20만 대에서 200억 쌍입니다.',
    "cat > /root/algo/clock_skew.py <<'EOF'\nimport sys\n\ndef pair_sum(values):\n    total = before = 0\n    for i, x in enumerate(sorted(values)):\n        total += x * i - before\n        before += x\n    return total\n\n"
    "by_dc, every = {}, []\nfor line in sys.stdin.read().split('\\n'):\n    f = line.split()\n    if len(f) != 3:\n        continue\n    by_dc.setdefault(f[1], []).append(int(f[2]))\n    every.append(int(f[2]))\n"
    "for dc in sorted(by_dc):\n    print(dc, len(by_dc[dc]), pair_sum(by_dc[dc]))\nprint('all', len(every), pair_sum(every))\nEOF\n"
    "python3 /root/algo/clock_skew.py < /root/algo/clock_skew_example.txt\n\n"
    "# 쌍을 만들지 않고 값마다 '앞 값들과의 차이 합' 을 더하는 기여도 세기. 정렬 O(N log N) + 훑기 O(N)\n"
    "# 차이 합 ÷ 쌍 수(c×(c−1)/2)가 평균 쌍 차이다. 같은 방법으로 '모든 쌍의 거리 합'(1차원 좌표)도 구한다")

lab(CRED, '모든 고객에게 한꺼번에 주는 크레딧',
    '`credit_grant.py` 의 입력은 줄마다 명령 하나입니다(빈 줄은 무시, 금액은 0 이상의 정수).\n\n'
    '- `NEW 고객 금액`: 고객을 잔액 `금액` 으로 만듭니다. 이미 있으면 잔액을 `금액` 으로 다시 정합니다.\n'
    '- `GRANT 금액`: **지금 있는 모든 고객**의 잔액에 금액을 더합니다. 나중에 생기는 고객은 받지 않습니다.\n'
    '- `USE 고객 금액`: 잔액이 금액 이상이면 빼고 `OK 고객 남은잔액`, 모자라면 빼지 않고 `DENY 고객 잔액`, 없는 고객이면 `DENY 고객 none` 을 출력합니다.\n'
    '- `BAL 고객`: `고객 잔액`, 없는 고객이면 `고객 none` 을 출력합니다.\n'
    '- `DROP 고객`: 고객을 지웁니다(없으면 무시). 지운 뒤 다시 `NEW` 로 생기면 새 고객이라 그 전의 `GRANT` 를 받지 않습니다.\n\n'
    '예시 입력의 답은 `OK kim 10`, `park 30`, `DENY lee 100`, `kim 15`, `lee 110`, `choi none` 입니다(park 은 첫 GRANT 뒤에 생겨 20 만 받고, 다시 생긴 kim 은 마지막 GRANT 10 만 받습니다).',
    '`GRANT` 마다 모든 고객을 고치면 고객 10만 명 × 지급 10만 번입니다. 지급 총액 `offset` 하나에만 더하고, 고객에게는 `잔액 − 그때의 offset` 을 저장해 두세요. 잔액은 언제든 `저장값 + offset` 입니다. '
    '`NEW` 할 때 지금 offset 을 빼 두면 그 전 지급은 자연히 빠지고, 사용은 저장값에서 바로 빼면 됩니다.',
    "cat > /root/algo/credit_grant.py <<'EOF'\nimport sys\n\nstored, offset, out = {}, 0, []\nfor line in sys.stdin.read().split('\\n'):\n    f = line.split()\n    if not f:\n        continue\n"
    "    if f[0] == 'NEW':\n        stored[f[1]] = int(f[2]) - offset\n    elif f[0] == 'GRANT':\n        offset += int(f[1])\n    elif f[0] == 'DROP':\n        stored.pop(f[1], None)\n"
    "    elif f[0] == 'BAL':\n        out.append(f'{f[1]} {stored[f[1]] + offset}' if f[1] in stored else f'{f[1]} none')\n"
    "    elif f[0] == 'USE':\n        c, amount = f[1], int(f[2])\n        if c not in stored:\n            out.append(f'DENY {c} none')\n"
    "        elif stored[c] + offset >= amount:\n            stored[c] -= amount\n            out.append(f'OK {c} {stored[c] + offset}')\n        else:\n            out.append(f'DENY {c} {stored[c] + offset}')\n"
    "print('\\n'.join(out))\nEOF\n"
    "python3 /root/algo/credit_grant.py < /root/algo/credit_grant_example.txt\n\n"
    "# 전체에 같은 값을 더하는 일은 offset 하나로 O(1). 고객별 값은 offset 을 뺀 상대값으로 둔다(게으른 갱신)\n"
    "# 모든 캐시 항목의 나이 +1, 모든 대기 작업의 우선순위 올리기처럼 '모두에게 같은 변화' 가 잦을 때 쓰는 방법이다")

if __name__ == '__main__':
    preview(b)
