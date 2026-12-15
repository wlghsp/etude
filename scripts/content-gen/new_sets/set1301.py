import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from algo_lab import Lab, quest
# 세트 1301: 알고리즘 단원 131(해시와 집합) 응용 — 1191(display 48, 심화)과 같은 display 48, id 순으로 그 뒤. 객관식 2 + 빈칸 1 + 순서 1 + 코드 편집기 실습 3(퀴즈 먼저). 심화 아님.
# 근거: 2026-12-15 Jiho 작업량 늘리기(알고리즘 세트 추가, 5묶음 1300~1307). 명세 docs/specs/spec_algorithm_category.md, 편집기 문제 글 형식 docs/specs/spec_code_editor_quests.md.
# 샌드박스 linux(python3 3.10). 학습자는 빈 뼈대에서 처음부터 쓰고, 채점은 algo_lab.Lab 이 숨은 입력·큰 입력(3초)으로 돌린다.
# 응용: "무엇을 키로 삼을까" 를 문자열·숫자 하나가 아닌 것(방향 없는 쌍, 2차원 좌표)으로 넓히고, 양쪽에서 찾아야 하는 표를 사전 두 개로 맞춰 둔다.
# 겹침: 1152(대조·세기·묶기 퀴즈), 1153(설정 비교·첫 중복·합 쌍·같은 패키지 묶기·경로별 최다 IP), 1169(LRU·요청 응답 짝·합 K 구간·중복 없는 구간),
#   1175(일관된 해싱·두 단계 조인·최근 N 개 고유 수), 1183(세션 나누기·표기 정규화 키·도메인 뒤쪽부터 찾기·멱등 키 TTL), 1191(라벨 역색인·주문 청구 다중집합 대조·한 번만 울린 경보)와 다른 기법:
#   - conv_pairs: 방향 없는 쌍을 (작은 쪽, 큰 쪽) 튜플로 정규화한 키. 1183 key_collision 은 문자열 하나를 정규화했고, 여기는 두 값의 순서를 없앤 묶음 키와 방향별 표시.
#   - hot_tiles: 10⁹×10⁹ 바닥이라 2차원 배열을 못 만들 때 (x, y) 좌표 집합으로 이웃 확인, 빈 이웃 칸을 사전으로 세기(희소 격자).
#     1168 dead_zones·rack_maze 는 작은 격자 BFS, 1174 grid_sum 은 2차원 누적 합. 여기는 좌표 범위가 커서 집합이 곧 지도다.
#   - arp_table: MAC→IP 와 IP→MAC 사전 두 개를 늘 맞게 고치기(양방향 사전). 값으로 키를 찾는 `in d.values()` 를 없앤다.
#     1169 req_join·1175 dept_cost 는 한 방향 조인, 1183 idempotency 는 키 하나의 상태. 여기는 한쪽이 바뀌면 다른 쪽 기록도 지워야 하는 일관성이 핵심이다.
# 퀴즈: 양방향을 한 키로(set 은 키가 못 됨), 순회 중 사전 크기 변경 오류, pop(키, None), 사전에서 키를 찾는 과정(해시 → 칸 → 비교). 1152 의 "왜 in 이 빠를까" 는 결론만 고르고,
#   여기 순서 문제는 해시·칸·== 비교의 절차(해시가 같아도 == 로 확인하는 이유)를 놓는다. 1152 의 "키가 될 수 없는 것" 은 리스트, 여기는 set 과 순서 정규화다.
# 큰 입력 실측(2026-12-15, etude-linux·docker --cpus=1·python 3.10, 한도 3초, 느린 풀이는 timeout 30)은 각 Lab 주석.

# 실측: 바른 풀이 큰 입력 0.35초, 대화 키를 리스트에 두고 in·index 로 찾는 풀이는 timeout 30(흐름 15만·대화 약 3만, one-way 12085)
CONV = Lab('conv_pairs', r'''
import random
def solve(inp):
    tot, dirs = {}, {}
    for x in inp.split('\n'):
        f = x.split()
        if len(f) != 4: continue
        a, b, n = f[1], f[2], int(f[3])
        k = (a, b) if a < b else (b, a)
        tot[k] = tot.get(k, 0) + n
        dirs.setdefault(k, set()).add(a)
    out = [f'conversations {len(tot)}', f'one-way {sum(1 for k in dirs if len(dirs[k]) == 1)}']
    for (a, b), n in sorted(tot.items(), key=lambda t: (-t[1], t[0]))[:3]:
        out.append(f'{a} {b} {n}')
    return '\n'.join(out)
def ip(r, hosts):
    return f'10.{r.randint(0, 3)}.{r.randint(0, 9)}.{r.randint(1, hosts)}'
def gen(r, nconv, n, hosts, bmax):
    convs = set()
    while len(convs) < nconv:
        a, b = ip(r, hosts), ip(r, hosts)
        if a != b: convs.add((a, b))
    convs = list(convs)
    one = {c: r.random() < 0.3 for c in convs}
    out, t = [], 1000
    for _ in range(n):
        c = r.choice(convs)
        a, b = c if one[c] or r.random() < 0.5 else c[::-1]
        t += r.randint(0, 3)
        out.append(f'{t} {a} {b} {r.randint(0, bmax)}')
    return ''.join(x + '\n' for x in out)
def cases():
    r = random.Random(13011)
    cs = ['', '1 10.0.0.1 10.0.0.2 5\n', '1 10.0.0.2 10.0.0.1 5\n2 10.0.0.1 10.0.0.2 0\n',
          '1 10.0.0.9 10.0.0.10 7\n2 10.0.0.10 10.0.0.9 3\n3 10.0.0.1 10.0.0.2 10\n',          # 문자열순: 10.0.0.10 < 10.0.0.9
          '1 a1 b1 4\n2 c1 d1 4\n3 b1 a1 0\n4 e1 f1 4\n5 a2 b2 4\n',                            # 동점 넷, 위 3개만
          '1 10.0.0.1 10.0.0.2 3\n1 10.0.0.1 10.0.0.2 3\n1 10.0.0.3 10.0.0.1 9\n']
    cs += [gen(r, 12, 40, 4, 100), gen(r, 600, 3000, 30, 10 ** 6)]
    for c in cs:
        for x in c.split('\n'):
            if x:
                f = x.split(); assert len(f) == 4 and f[1] != f[2] and int(f[3]) >= 0
    return cs
def big():
    return gen(random.Random(13012), 30000, 150000, 60, 10 ** 7)
''', '100 10.0.0.5 10.0.1.9 500\n101 10.0.1.9 10.0.0.5 1200\n102 10.0.0.7 10.0.0.5 300\n103 10.0.2.1 10.0.0.5 900\n104 10.0.0.5 10.0.0.7 600\n105 10.0.0.5 10.0.2.1 100\n106 10.0.3.3 10.0.0.9 900\n', big_limit=3)

# 실측: 바른 풀이 큰 입력 0.25초, 좌표를 리스트에 두는 풀이는 timeout 30, 서버는 집합이지만 빈 칸을 리스트로 모으는 풀이는 25.2초(서버 76069·boxed 31691·gaps 8632)
TILE = Lab('hot_tiles', r'''
import random
def solve(inp):
    s = set()
    for x in inp.split('\n'):
        f = x.split()
        if len(f) == 2: s.add((int(f[0]), int(f[1])))
    boxed, empty = 0, {}
    for x, y in s:
        k = 0
        for p in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
            if p in s: k += 1
            else: empty[p] = empty.get(p, 0) + 1
        if k == 4: boxed += 1
    return f'servers {len(s)}\nboxed {boxed}\ngaps {sum(1 for v in empty.values() if v >= 3)}'
def gen(r, clusters, size, fill, dup):
    out = []
    for _ in range(clusters):
        cx, cy = r.randint(0, 10 ** 9 - size), r.randint(0, 10 ** 9 - size)
        for dx in range(size):
            for dy in range(size):
                if r.random() < fill: out.append(f'{cx + dx} {cy + dy}')
    out += r.sample(out, int(len(out) * dup)) if out else []
    r.shuffle(out)
    return ''.join(x + '\n' for x in out)
def cases():
    r = random.Random(13013)
    cs = ['', '5 5\n', '5 5\n5 5\n', '1 0\n0 1\n2 1\n1 2\n', '1 0\n0 1\n2 1\n1 2\n1 1\n',
          '0 0\n1 0\n0 1\n2 0\n0 2\n1000000000 1000000000\n', '0 5\n0 7\n1 6\n',
          '10 10\n11 10\n12 10\n10 11\n12 11\n10 12\n11 12\n12 12\n']                           # 가운데 빈 칸 하나에 이웃 넷
    cs += [gen(r, 2, 4, 0.8, 0.1), gen(r, 30, 12, 0.85, 0.05)]
    for c in cs:
        for x in c.split('\n'):
            if x:
                f = x.split(); assert len(f) == 2 and all(0 <= int(v) <= 10 ** 9 for v in f)
    return cs
def big():
    return gen(random.Random(13014), 600, 12, 0.88, 0.05)
''', '1 1\n2 1\n3 1\n1 2\n2 2\n3 2\n1 3\n3 3\n2 1\n0 2\n', big_limit=3)

# 실측: 바른 풀이 큰 입력 0.36초, MAC→IP 사전 하나로 값을 훑어 주인을 찾는 풀이(for 로 훑기, in d.values()) 모두 timeout 30(관찰 20만·MAC 4만·IP 4.8만)
ARP = Lab('arp_table', r'''
import random
def solve(inp):
    ip_of, mac_of, flap, moved = {}, {}, {}, 0
    for x in inp.split('\n'):
        f = x.split()
        if len(f) != 3: continue
        m, ip = f[1], f[2]
        if mac_of.get(ip) == m: continue
        m2 = mac_of.get(ip)
        if m2 is not None:
            flap[ip] = flap.get(ip, 0) + 1
            del ip_of[m2]
        ip2 = ip_of.get(m)
        if ip2 is not None:
            moved += 1
            del mac_of[ip2]
        mac_of[ip] = m; ip_of[m] = ip
    out = [f'entries {len(mac_of)}', f'moved {moved}']
    many = sorted(((n, i) for i, n in flap.items() if n >= 2), key=lambda t: (-t[0], t[1]))
    out += [f'{i} {n}' for n, i in many] or ['no flapping']
    return '\n'.join(out)
def gen(r, n, macs, ips, sticky):
    ms = [f'02:00:00:{i // 65536 % 256:02x}:{i // 256 % 256:02x}:{i % 256:02x}' for i in range(macs)]
    ps = [f'10.{i // 65536 % 256}.{i // 256 % 256}.{i % 256}' for i in range(ips)]
    home = {m: r.choice(ps) for m in ms}
    out = []
    for t in range(n):
        m = r.choice(ms)
        if r.random() < sticky: p = home[m]
        else:
            p = r.choice(ps)
            if r.random() < 0.3: home[m] = p
        out.append(f'{1000 + t} {m} {p}')
    return ''.join(x + '\n' for x in out)
def cases():
    r = random.Random(13015)
    cs = ['', '1 m1 10.0.0.1\n', '1 m1 10.0.0.1\n2 m1 10.0.0.1\n',
          '1 m1 10.0.0.1\n2 m2 10.0.0.1\n3 m1 10.0.0.1\n',                     # 같은 IP 를 번갈아 → 두 번 넘어감
          '1 m1 10.0.0.1\n2 m2 10.0.0.2\n3 m1 10.0.0.2\n',                     # m1 은 옮기고(moved) 10.0.0.2 는 m2 에게서 넘어감
          '1 m1 10.0.0.1\n2 m1 10.0.0.2\n3 m1 10.0.0.1\n4 m1 10.0.0.2\n',       # 옮기기만, 넘어감 없음
          '1 m1 10.0.0.9\n2 m2 10.0.0.9\n3 m1 10.0.0.9\n4 m3 10.0.0.10\n5 m4 10.0.0.10\n6 m3 10.0.0.10\n7 m4 10.0.0.10\n',  # 동점과 문자열순
          '1 m1 10.0.0.1\n2 m2 10.0.0.1\n3 m2 10.0.0.5\n4 m1 10.0.0.1\n']     # m1 은 IP 를 잃은 뒤 다시 받아 moved 아님
    cs += [gen(r, 40, 6, 6, 0.5), gen(r, 3000, 300, 320, 0.7)]
    for c in cs:
        for x in c.split('\n'):
            if x: assert len(x.split()) == 3
    return cs
def big():
    return gen(random.Random(13016), 200000, 40000, 48000, 0.8)
''', '1 02:00:00:00:00:01 10.0.0.5\n2 02:00:00:00:00:02 10.0.0.6\n3 02:00:00:00:00:01 10.0.0.5\n4 02:00:00:00:00:03 10.0.0.5\n5 02:00:00:00:00:02 10.0.0.7\n6 02:00:00:00:00:01 10.0.0.5\n7 02:00:00:00:00:04 10.0.0.6\n8 02:00:00:00:00:03 10.0.0.8\n', big_limit=3)

b = SetBuilder(1301, '해시 응용: 양방향을 한 대화로, 좌표를 키로, 두 방향 표 맞추기',
               '편집기에 파이썬 코드를 써서, 문자열 하나가 아닌 것을 키로 삼는 법을 익힙니다. 방화벽 흐름에서 오간 방향을 묶어 대화마다 바이트를 모으고, '
               '10억×10억 바닥에 흩어진 서버 좌표를 집합에 담아 사방이 막힌 서버와 거의 막힌 빈 칸을 세고, MAC→IP 와 IP→MAC 표를 함께 고쳐 IP 가 넘어간 횟수를 셉니다. '
               '퀴즈로 쌍을 키로 만드는 법, 순회 중 사전 고치기, 사전이 키를 찾는 과정을 먼저 짚고, 숨은 입력과 큰 입력(3초 한도)으로 채점합니다.',
               'linux', '알고리즘', 131, 48, '🧮',
               [{"title": "Python 문서: 매핑 형 dict", "url": "https://docs.python.org/3/library/stdtypes.html#mapping-types-dict"},
                {"title": "Python 문서: 용어집 hashable", "url": "https://docs.python.org/3/glossary.html#term-hashable"}], 1301)
b.use_case = '양방향 통신 묶기, 좌표 지도, MAC·IP 같은 두 방향 표처럼 키가 단순하지 않은 데이터도 사전 한두 개로 수십만 건을 바로 처리할 수 있어요.'
b.advanced = False

b.choice('양방향을 한 대화로 묶는 키',
         '방화벽 로그의 `출발 도착` 흐름을 사전에 모읍니다. `a → b` 와 `b → a` 를 **같은 대화**로 세려면 사전의 키를 무엇으로 만들어야 할까요?',
         '방향이 달라도 같은 키가 나와야 하고, 사전의 키는 바뀌지 않는(해시 가능한) 값이어야 합니다.',
         ['두 끝을 정렬해 만든 튜플', '(출발, 도착) 튜플 그대로', '두 IP 를 이어 붙인 문자열', '두 끝을 담은 set'], 0,
         '`(a, b) if a < b else (b, a)` 처럼 정렬한 튜플은 방향과 상관없이 같은 키가 됩니다. 튜플 그대로는 `(a, b)` 와 `(b, a)` 가 다른 키라 대화가 둘로 갈리고, '
         '이어 붙인 문자열은 방향이 남는 데다 `10.0.0.1` + `12.0.0.1` 과 `10.0.0.11` + `2.0.0.1` 처럼 구분자 없이 붙이면 다른 쌍이 같은 문자열이 될 수도 있습니다. '
         '`set` 은 바뀔 수 있는 값이라 키로 쓰면 `TypeError: unhashable type` 입니다(바뀌지 않는 `frozenset` 은 됩니다).')

b.choice('순회하면서 지웠더니',
         '만료된 항목을 지우려고 `for k in cache:` 안에서 `if cache[k] < now: del cache[k]` 를 했더니 `RuntimeError` 가 났습니다. 원인은 무엇일까요?',
         '반복이 도는 동안 사전에 무슨 일이 생겼나요?',
         ['순회하는 동안 사전의 크기가 바뀌었다', '이미 지운 키를 다시 읽으려 했다', '사전은 del 로 항목을 지울 수 없다', '값이 숫자라 비교할 수 없다'], 0,
         '사전을 순회하는 중에 항목을 넣거나 지우면 `dictionary changed size during iteration` 오류가 납니다. 내부 표가 바뀌면 순회가 어디까지 왔는지 믿을 수 없기 때문입니다. '
         '`for k in list(cache):` 로 키 목록을 먼저 복사해 돌거나, `cache = {k: v for k, v in cache.items() if v >= now}` 로 새로 만듭니다. `del` 자체는 되고, 지운 키를 다시 읽은 것이 아닙니다.')

b.fill('있으면 지우고 없으면 넘어가기',
       'MAC 이 새 IP 를 받으면 옛 IP 의 주인 기록을 지웁니다. 옛 IP 가 표에 **없을 수도 있을 때** 오류 없이 지우는 빈칸을 고르세요.',
       '없는 키에도 오류를 내지 않도록 기본값을 함께 주는 메서드입니다.',
       'owner = {}   # IP -> MAC\nowner.{0}(old_ip, None)',
       ['pop', 'get', 'remove', 'discard'], [0],
       '`d.pop(키, 기본값)` 은 키가 있으면 지우고 그 값을, 없으면 기본값을 돌려줍니다(기본값을 빼면 없는 키에 KeyError). `get` 은 읽기만 하고 지우지 않습니다. '
       '`remove` 는 리스트, `discard` 는 집합의 메서드라 사전에는 없습니다(AttributeError). `if old_ip in owner: del owner[old_ip]` 와 같은 일입니다.')

b.order('사전에서 키를 찾는 과정',
        '`d[key]` 를 읽을 때 파이썬 사전이 안에서 하는 일입니다. 순서대로 놓으세요.',
        '해시값이 있어야 칸을 정하고, 칸에 무엇이 있는지 봐야 비교할 수 있습니다.',
        ['빈 칸이 아니면 해시값과 키를 == 로 비교해, 같으면 값을 돌려주고 다르면 다음 후보 칸으로 옮겨 빈 칸 확인부터 되풀이한다',
         '해시값으로 표에서 들여다볼 칸(위치)을 정한다',
         '그 칸이 비어 있는지 먼저 본다. 비어 있으면 키가 없는 것이라 KeyError 를 낸다',
         'hash(key) 로 키의 해시값을 계산한다'],
        [3, 1, 2, 0],
        '해시값 계산 → 칸 정하기(표 크기에 맞춰 자른 해시값) → 빈 칸이면 없음 → 항목이 있으면 비교, 다르면 다음 칸으로 되풀이입니다. 해시값이 같아도 다른 키일 수 있어(충돌) 마지막에 `==` 로 확인합니다. '
        '그래서 키 클래스는 `__hash__` 와 `__eq__` 가 서로 맞아야 하고, 바뀌는 값(리스트·set)은 넣은 뒤 해시가 달라질 수 있어 키가 될 수 없습니다. 평균으로 몇 칸만 보므로 O(1) 입니다.')


def lab(L, title, desc, hint, sol):
    quest(b, chk, L, title, desc, hint, sol)


lab(CONV, '방화벽 흐름을 대화로 묶기',
    '`conv_pairs.py` 의 입력은 줄마다 방화벽 흐름 `시각 출발IP 도착IP 바이트` 입니다(출발과 도착은 다르고, 바이트는 0 이상의 정수, 필드가 넷이 아닌 줄은 무시).\n\n'
    '- 두 IP 사이의 흐름은 방향과 상관없이 **한 대화**입니다. 대화의 바이트는 두 방향을 모두 더한 것입니다.\n'
    '- 한 방향 흐름만 있는 대화를 **one-way** 라 합니다(같은 방향 흐름이 여러 번이어도 one-way).\n\n'
    '출력 첫 줄은 `conversations 대화수`, 둘째 줄은 `one-way 개수`, 그 뒤로 바이트가 가장 많은 대화 **3개**(적으면 있는 만큼)를 `IP1 IP2 바이트` 로 씁니다. '
    'IP1 은 두 IP 중 **문자열순**으로 앞선 것입니다. 바이트가 같으면 `(IP1, IP2)` 의 문자열순입니다.\n\n'
    '예시 입력의 답은 `conversations 4`, `one-way 1`, `10.0.0.5 10.0.1.9 1700`, `10.0.0.5 10.0.2.1 1000`, `10.0.0.5 10.0.0.7 900` 입니다(900 인 두 대화 중 10.0.0.5 가 10.0.0.9 보다 문자열순으로 앞섭니다. 10.0.3.3 → 10.0.0.9 는 한 방향뿐입니다).',
    '대화의 키는 두 IP 를 **정렬한 튜플** `(작은 쪽, 큰 쪽)` 으로 만드세요. 그러면 두 방향이 같은 칸에 모입니다. one-way 는 대화마다 "출발로 나온 IP" 를 집합에 모아 크기가 1 인지 보면 됩니다. '
    '대화 목록을 리스트에 두고 흐름마다 처음부터 찾으면 15만 흐름 × 수만 대화입니다.',
    "cat > /root/algo/conv_pairs.py <<'EOF'\nimport sys\n\ntotal, senders = {}, {}\nfor line in sys.stdin.read().split('\\n'):\n    f = line.split()\n    if len(f) != 4:\n        continue\n"
    "    a, b, n = f[1], f[2], int(f[3])\n    key = (a, b) if a < b else (b, a)\n    total[key] = total.get(key, 0) + n\n    senders.setdefault(key, set()).add(a)\n\n"
    "print('conversations', len(total))\nprint('one-way', sum(1 for k in senders if len(senders[k]) == 1))\n"
    "for (a, b), n in sorted(total.items(), key=lambda t: (-t[1], t[0]))[:3]:\n    print(a, b, n)\nEOF\n"
    "python3 /root/algo/conv_pairs.py < /root/algo/conv_pairs_example.txt\n\n"
    "# 순서를 없앤 키(정렬한 튜플)로 두 방향을 한 칸에 모은다. 흐름마다 O(1), 위 3개는 정렬 대신 heapq.nsmallest 로도 된다\n"
    "# conntrack·VPC 흐름 로그를 대화 단위로 볼 때 쓰는 방법. 방향을 남기고 싶으면 키는 그대로 두고 값에 방향별 바이트를 따로 둔다")

lab(TILE, '사방이 막힌 서버와 거의 막힌 빈 칸',
    '`hot_tiles.py` 의 입력은 줄마다 서버 랙이 놓인 바닥 칸의 좌표 `x y` 입니다(0 이상 10⁹ 이하의 정수, 같은 칸이 여러 번 나올 수 있음). 칸의 이웃은 위·아래·왼쪽·오른쪽 네 칸입니다. 세 줄을 출력하세요.\n\n'
    '- `servers 개수`: 서버가 놓인 서로 다른 칸 수\n'
    '- `boxed 개수`: 이웃 네 칸이 **모두** 서버라 바람이 빠질 곳이 없는 서버 수\n'
    '- `gaps 개수`: 서버가 없는 칸 중 이웃에 서버가 **3개 이상**인 칸 수\n\n'
    '예시 입력의 답은 `servers 9`, `boxed 1`, `gaps 1` 입니다(`2 1` 은 두 번 나왔고, `1 2` 는 0 2·2 2·1 1·1 3 에 둘러싸였으며, 빈 칸 `2 3` 은 1 3·3 3·2 2 가 이웃입니다).',
    '좌표가 10억까지라 2차원 리스트는 만들 수 없습니다. `(x, y)` 튜플을 **집합**에 넣으면 그 집합이 지도이고, 이웃이 서버인지는 `(x + 1, y) in 칸들` 로 바로 압니다. '
    '서버마다 이웃 네 칸을 보면서, 서버가 아닌 이웃 칸은 사전에 "서버 이웃 수" 를 1씩 더해 두면 gaps 도 함께 나옵니다. 좌표를 리스트에 두고 `in` 으로 찾으면 수만 칸 × 수만 번입니다.',
    "cat > /root/algo/hot_tiles.py <<'EOF'\nimport sys\n\ntiles = set()\nfor line in sys.stdin.read().split('\\n'):\n    f = line.split()\n    if len(f) == 2:\n        tiles.add((int(f[0]), int(f[1])))\n\n"
    "boxed, near = 0, {}\nfor x, y in tiles:\n    around = 0\n    for p in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):\n        if p in tiles:\n            around += 1\n        else:\n            near[p] = near.get(p, 0) + 1\n"
    "    if around == 4:\n        boxed += 1\n\nprint('servers', len(tiles))\nprint('boxed', boxed)\nprint('gaps', sum(1 for v in near.values() if v >= 3))\nEOF\n"
    "python3 /root/algo/hot_tiles.py < /root/algo/hot_tiles_example.txt\n\n"
    "# 좌표 튜플 집합 = 희소 격자. 메모리는 서버 수에만 비례하고, 이웃 확인은 칸마다 O(1)\n"
    "# 빈 칸은 '서버의 이웃' 으로만 만나므로 서버에서 출발해 세면 빈 칸 전체(10¹⁸ 칸)를 훑지 않아도 된다")

lab(ARP, 'MAC 과 IP 표를 함께 고쳐 IP 가 넘어간 횟수 세기',
    '`arp_table.py` 의 입력은 시각순 ARP 관찰 `시각 MAC IP` 입니다(필드가 셋이 아닌 줄은 무시). 표에서 MAC 하나는 IP 를 하나까지, IP 하나는 주인 MAC 을 하나까지 가집니다. 줄마다 차례로 표를 고칩니다.\n\n'
    '- 이 MAC 이 이미 이 IP 의 주인이면 아무것도 바뀌지 않습니다.\n'
    '- IP 의 주인이 **다른 MAC** 이면 IP 가 넘어간 것입니다. 그 IP 의 **넘어감 횟수**를 1 늘리고, 옛 주인 MAC 은 IP 가 없는 상태가 됩니다.\n'
    '- 이 MAC 이 **다른 IP** 를 갖고 있었으면 MAC 이 옮긴 것입니다. **moved** 를 1 늘리고 그 옛 IP 는 주인 없는 상태가 됩니다(IP 를 잃은 뒤 새 IP 를 받는 것은 옮긴 것이 아닙니다).\n'
    '- 그다음 이 MAC 과 IP 를 서로의 짝으로 적습니다.\n\n'
    '끝까지 처리한 뒤 `entries 짝의수`, `moved 횟수` 를 출력하고, 넘어감이 **2번 이상**인 IP 를 `IP 횟수` 로 횟수가 많은 순(같으면 IP 문자열순)으로 출력하세요. 그런 IP 가 없으면 `no flapping` 입니다.\n\n'
    '예시 입력의 답은 `entries 4`, `moved 1`, `10.0.0.5 2` 입니다(10.0.0.5 는 …:01 → …:03 → …:01 로 두 번 넘어갔고, …:02 가 10.0.0.6 에서 10.0.0.7 로 옮겼습니다).',
    '"이 IP 의 주인" 과 "이 MAC 의 IP" 를 둘 다 바로 찾아야 하니 사전을 **두 개**(MAC→IP, IP→MAC) 두고, 한쪽을 고칠 때 다른 쪽의 옛 기록도 함께 지우세요(`pop(키, None)`). '
    'MAC→IP 사전 하나로 `IP in 사전.values()` 나 값 훑기로 주인을 찾으면 줄마다 표 전체(수만 개)를 봅니다.',
    "cat > /root/algo/arp_table.py <<'EOF'\nimport sys\n\nip_of, mac_of, flaps, moved = {}, {}, {}, 0\nfor line in sys.stdin.read().split('\\n'):\n    f = line.split()\n    if len(f) != 3:\n        continue\n"
    "    mac, ip = f[1], f[2]\n    if mac_of.get(ip) == mac:\n        continue\n    old_mac = mac_of.get(ip)\n    if old_mac is not None:\n        flaps[ip] = flaps.get(ip, 0) + 1\n        ip_of.pop(old_mac, None)\n"
    "    old_ip = ip_of.get(mac)\n    if old_ip is not None:\n        moved += 1\n        mac_of.pop(old_ip, None)\n    mac_of[ip] = mac\n    ip_of[mac] = ip\n\n"
    "print('entries', len(mac_of))\nprint('moved', moved)\nmany = sorted((ip for ip in flaps if flaps[ip] >= 2), key=lambda ip: (-flaps[ip], ip))\n"
    "for ip in many:\n    print(ip, flaps[ip])\nif not many:\n    print('no flapping')\nEOF\n"
    "python3 /root/algo/arp_table.py < /root/algo/arp_table_example.txt\n\n"
    "# 양쪽에서 찾는 일대일 표는 사전 두 개로 두고 늘 함께 고친다. 줄마다 O(1)\n"
    "# 한 IP 의 주인이 계속 바뀌면(flapping) IP 충돌이나 ARP 스푸핑을 의심한다. arpwatch 가 'flip flop' 으로 알리는 상황이다")

if __name__ == '__main__':
    preview(b)
