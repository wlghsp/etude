import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from algo_lab import Lab, quest
# 세트 1187: 알고리즘 단원 135(스택과 큐) 실습 세트 3 — 1167 뒤(display 126). 코드 편집기 실습만 4개(퀴즈 없음).
# 근거: 2026-12-15 Jiho 작업량 늘리기(알고리즘 세트 추가). 명세 docs/specs/spec_algorithm_category.md, 문제 글 형식 docs/specs/spec_code_editor_quests.md.
# 샌드박스 linux(python3 3.10). 학습자는 편집기에서 코드를 처음부터 쓰고(뼈대만), 채점은 algo_lab.Lab 이 숨은 입력·큰 입력으로 돌린다.
# 겹침: 1160 은 스택·큐 개념(터미널), 1161 은 괄호 한 줄 검사(글자 위치)·다음 높은 날·윈도 최댓값·경로 정리, 1167 은 계산기·가장 큰 직사각형·작업자 K 명 대기열·
#   실행 취소, 1179 는 들여쓰기 설정 평탄화·함수별 자기 시간·우선순위 스케줄러, 1151 round_robin 은 작업 하나짜리 큐 돌리기(pop(0) 고치기).
#   여기서는 실무 맥락을 한 단계 늘린다: 여러 파일의 태그 짝 검사(이름이 있는 짝, 자기 닫힘·여러 줄 주석 무시, 세 가지 오류 종류와 줄 번호),
#   중첩 트랜잭션(단계마다 되돌림 기록 스택, COMMIT 은 전부 확정, 값별 개수 유지), 테넌트별 공정 대기열(큐의 큐: 테넌트 링 + 테넌트마다 FIFO),
#   가시성 타임아웃이 있는 메시지 큐(처리 중 큐가 마감 순서 그대로라 힙 없이 덱, 늦은 ACK·DLQ). 단조 스택·힙 Top-K·구간 합은 쓰지 않는다.
# 큰 입력 실측(2026-12-15, etude-linux·python 3.10·--cpus=1, 한도 3초)은 각 Lab 주석. 규칙을 하나씩 바꾼 풀이(주석·자기 닫힘 무시 안 함, 가장 바깥 unclosed, COMMIT 을 안쪽 하나만,
#   끝에서 되돌리지 않음, 처리한 테넌트를 끝난 뒤 줄 세움, 마감 < 비교, DLQ 기준 >, 돌아온 메시지를 맨 앞에)는 모두 예시나 숨은 입력에서 틀린다.

# 실측: 바른 풀이 0.37초(10만 겹 파일 + 파일 40개), 닫을 때마다 앞 목록을 거슬러 올라가 안 닫힌 태그를 찾는 풀이는 timeout 30
TAG = Lab('tag_check', r'''
import random, re
TAG = re.compile(r'<!--|<(/?)([A-Za-z][\w.:-]*)[^<>]*?(/?)>')
def check(lines):
    st = []; com = False
    for no, s in enumerate(lines, 1):
        p = 0
        while True:
            if com:
                j = s.find('-->', p)
                if j < 0: break
                com = False; p = j + 3; continue
            m = TAG.search(s, p)
            if not m: break
            p = m.end()
            if m.group(0) == '<!--':
                com = True; continue
            cl, name, sc = m.group(1), m.group(2), m.group(3)
            if cl:
                if not st: return f'ERR {no} unexpected </{name}>'
                if st[-1][0] != name: return f'ERR {no} expected </{st[-1][0]}> got </{name}>'
                st.pop()
            elif not sc:
                st.append((name, no))
    if st: return f'ERR {st[-1][1]} unclosed <{st[-1][0]}>'
    return 'OK'
def solve(inp):
    files = []
    for x in inp.split('\n'):
        if x.startswith('--- '): files.append((x[4:].strip(), []))
        elif files: files[-1][1].append(x)
    return '\n'.join(f'{n} {check(ls)}' for n, ls in files)
NAMES = ['server', 'location', 'upstream', 'div', 'ul', 'li', 'section', 'item', 'step', 'env', 'config', 'table', 'tr', 'td']
def doc(r, n):
    out, st, line = [], [], ''
    while len(out) < n:
        k = r.random()
        if st and (k < 0.35 or len(st) > 12):
            line += f'</{st.pop()}>'
        elif k < 0.42:
            line += r.choice(['<br/>', '<include file="a.conf"/>', '<hr />', '<img src="x/y.png"/>'])
        elif k < 0.47:
            line += '<!-- <' + r.choice(NAMES) + '> ' + r.choice(['', '</div>', 'old <b>']) + (' -->' if r.random() < 0.6 else '\n  still -->')
        elif k < 0.52:
            line += r.choice(['a < b', 'x <= 3', 'text', '1 <2', 'if (a<5)'])
        else:
            t = r.choice(NAMES); st.append(t)
            line += f'<{t}' + (f' id="{r.randint(1, 99)}"' if r.random() < 0.4 else '') + (' path="/a/b"' if r.random() < 0.2 else '') + '>'
        if r.random() < 0.5:
            out.extend(line.split('\n')); line = '  ' * len(st)
    out.append(line)
    while st: out.append('  ' * len(st) + f'</{st.pop()}>')
    return out
def broken(r, n):
    ls = doc(r, n)
    for _ in range(50):
        i = r.randrange(len(ls)); s = ls[i]
        ms = [m for m in re.finditer(r'</?([a-z]+)[^<>]*>', s) if '!--' not in s]
        if not ms: continue
        m = r.choice(ms); k = r.random()
        if k < 0.35: s = s[:m.start(1)] + r.choice(NAMES) + s[m.end(1):]
        elif k < 0.7: s = s[:m.start()] + s[m.end():]
        else: s = s[:m.start()] + '</' + r.choice(NAMES) + '>' + s[m.start():]
        ls[i] = s; break
    return ls
def files(r, k, n):
    return ''.join(f'--- f{i}.xml\n' + '\n'.join(broken(r, n) if r.random() < 0.7 else doc(r, n)) + '\n' for i in range(k))
def cases():
    r = random.Random(11871)
    cs = ['', '--- a.xml\n', '--- a.xml\n<a></a>\n', '--- a.xml\n</a>\n', '--- a.xml\n<a>\n<b>\n', '--- a.xml\n<a><b></a></b>\n',
          '--- a.xml\n<a/><b />\n--- b.xml\n<b>\n</B>\n', '--- a.xml\n<!-- <a> -->\n<x>\n<!--\n</x>\n-->\n</x>\n', '--- a.xml\n<!-- 끝나지 않는 주석\n</a>\n',
          '--- a.xml\n<a href="/x/">ok</a>\n<p>a < b</p>\n--- b.xml\n<a>\n  <b></b><c>\n</a>\n',
          '--- a.xml\n<root>\n<x><y></y></x>\n</root>\n</root>\n--- b.xml\n<A><a></a></A>\n']
    cs += [files(r, 12, 6), files(r, 20, 30), files(r, 8, 300)]
    return cs
def big():
    r = random.Random(11872)
    d = 100000
    deep = [f'<{NAMES[i % 14]} id="{i}">' for i in range(d)] + ['<br/> <!-- 가장 안쪽 -->'] + [f'</{NAMES[i % 14]}>' for i in range(d - 1, 0, -1)] + ['</config>']
    return '--- deep.xml\n' + '\n'.join(deep) + '\n' + files(r, 40, 1500)
''', '--- nginx.xml\n<server name="web">\n  <location path="/api">\n    <proxy pass="http://app"/>\n  </location>\n  <!-- <location path="/old"> -->\n</server>\n'
     '--- page.html\n<div class="box">\n  <ul>\n    <li>one</li>\n    <li>two\n  </ul>\n</div>\n'
     '--- list.xml\n<items>\n  <item id="1"/>\n</items>\n</items>\n'
     '--- deploy.xml\n<deploy>\n  <step>build</step>\n  <!-- 지난 단계\n       <step>lint -->\n  <step>test\n</deploy>\n', big_limit=3)

# 실측: 바른 풀이 0.26초(키 6만 개 + 명령 12만 줄), BEGIN 마다 dict 복사·COUNT 마다 값 훑기는 timeout 30, 되돌림 기록은 맞고 COUNT 만 훑기도 timeout 30,
#   COUNT 는 Counter 로 하되 BEGIN 마다 dict·Counter 를 복사하는 풀이는 21.7초
TX = Lab('tx_log', r'''
import random, collections
def solve(inp):
    db, cnt, logs, out = {}, collections.Counter(), [], []
    def put(k, v):
        old = db.get(k)
        if old is not None: cnt[old] -= 1
        if v is None: db.pop(k, None)
        else: db[k] = v; cnt[v] += 1
    def change(k, v):
        if logs and k not in logs[-1]: logs[-1][k] = db.get(k)
        put(k, v)
    def undo():
        for k, v in logs.pop().items(): put(k, v)
    for x in inp.split('\n'):
        p = x.split()
        if not p: continue
        c = p[0]
        if c == 'SET': change(p[1], p[2])
        elif c == 'DEL': change(p[1], None)
        elif c == 'GET': out.append(db.get(p[1], 'NULL'))
        elif c == 'COUNT': out.append(str(cnt[p[1]]))
        elif c == 'BEGIN': logs.append({})
        elif c == 'ROLLBACK':
            if logs: undo()
            else: out.append('NO TRANSACTION')
        elif c == 'COMMIT':
            if logs: logs.clear()
            else: out.append('NO TRANSACTION')
    while logs: undo()
    out.append(f'END {len(db)}')
    out += [f'{k} {db[k]}' for k in sorted(db)]
    return '\n'.join(out)
def gen(r, init, n, keys, vals, w):
    rows = [f'SET k{i} v{r.randrange(vals)}' for i in range(init)]
    for _ in range(n):
        c = r.choices(['BEGIN', 'ROLLBACK', 'COMMIT', 'SET', 'DEL', 'GET', 'COUNT'], weights=w)[0]
        if c in ('SET', 'DEL', 'GET'):
            k = f'k{r.randrange(keys)}'
            rows.append(f'SET {k} v{r.randrange(vals)}' if c == 'SET' else f'{c} {k}')
        elif c == 'COUNT': rows.append(f'COUNT v{r.randrange(vals)}')
        else: rows.append(c)
    return '\n'.join(rows) + '\n'
def cases():
    r = random.Random(11873)
    cs = ['', 'GET a\n', 'ROLLBACK\nCOMMIT\n', 'SET a 1\nBEGIN\nSET a 2\n', 'BEGIN\nSET a 1\nCOMMIT\nROLLBACK\nGET a\n',
          'SET a 1\nBEGIN\nDEL a\nCOUNT 1\nBEGIN\nSET a 1\nSET a 2\nROLLBACK\nGET a\nCOUNT 1\nROLLBACK\nGET a\nCOUNT 1\n',
          'BEGIN\nBEGIN\nSET x 5\nCOMMIT\nROLLBACK\nGET x\n', 'SET a 1\nSET a 1\nCOUNT 1\nDEL a\nDEL a\nCOUNT 1\nBEGIN\nDEL zz\nROLLBACK\nGET zz\n']
    cs += [gen(r, 3, 40, 5, 3, [3, 2, 1, 4, 2, 3, 3]), gen(r, 50, 3000, 80, 6, [3, 2, 1, 5, 2, 3, 3])]
    return cs
def big():
    return gen(random.Random(11874), 60000, 120000, 80000, 40, [10, 4, 2, 30, 6, 18, 30])
''', 'SET web 3\nSET db 1\nBEGIN\nSET web 5\nCOUNT 5\nBEGIN\nDEL db\nGET db\nROLLBACK\nGET db\nGET web\nCOMMIT\nROLLBACK\nBEGIN\nSET cache 5\nCOUNT 5\n', big_limit=3)

# 실측: 바른 풀이 0.48~0.51초(작업 18만, 대기 작업이 끝에 수만 개), 대기 작업 한 리스트를 훑는 풀이는 timeout 30.
#   차례 줄만 list.pop(0) 으로 쓴 풀이는 0.51초로 통과(차례 줄이 수백 테넌트라 늘 통과, 환경 따라 갈리지 않음). 테넌트 목록을 고정 순서로 도는 풀이는 숨은 입력에서 틀림
FAIR = Lab('fair_queue', r'''
import random
from collections import deque
def solve(inp):
    jobs = []
    for x in inp.split('\n'):
        p = x.split()
        if p: jobs.append((int(p[0]), p[1], p[2], int(p[3])))
    qs, ring, out = {}, deque(), []
    i, n, now = 0, len(jobs), 0
    while i < n or ring:
        if not ring and jobs[i][0] > now: now = jobs[i][0]
        while i < n and jobs[i][0] <= now:
            a, t, j, d = jobs[i]; i += 1
            if not qs.get(t):
                qs[t] = deque(); ring.append(t)
            qs[t].append((j, d))
        t = ring.popleft()
        j, d = qs[t].popleft()
        out.append(f'{j} {now} {now + d}')
        now += d
        if qs[t]: ring.append(t)
    return '\n'.join(out)
def gen(r, n, tenants, gap, dur, heavy):
    t, rows = 0, []
    for i in range(n):
        t += r.randint(0, gap)
        tn = 'big' if r.random() < heavy else f't{r.randrange(tenants)}'
        rows.append(f'{t} {tn} j{i} {r.randint(1, dur)}')
    return '\n'.join(rows) + '\n'
def cases():
    r = random.Random(11875)
    cs = ['', '5 a j1 3\n', '0 a j1 2\n0 a j2 2\n0 b j3 1\n', '0 a x 5\n5 b y 1\n5 a z 1\n', '0 a x 5\n3 a y 1\n4 b z 1\n',
          '10 a x 1\n10 b y 1\n10 a z 1\n30 b w 2\n', '0 a x 2\n2 a y 2\n2 b z 2\n']
    cs += [gen(r, 40, 4, 3, 5, 0.3), gen(r, 3000, 60, 2, 6, 0.2), gen(r, 3000, 500, 5, 4, 0.0)]
    return cs
def big():
    r = random.Random(11876)
    heavy = [f'team{i}' for i in range(300)]
    rows = [f'{2 * i} {r.choice(heavy) if r.random() < 0.75 else "t" + str(r.randrange(100000))} j{i} {r.randint(1, 4)}' for i in range(180000)]
    return '\n'.join(rows) + '\n'
''', '0 team-a a1 3\n0 team-a a2 3\n0 team-a a3 3\n1 team-b b1 2\n2 team-c c1 1\n4 team-b b2 2\n20 team-c c2 1\n', big_limit=3)

# 실측: 바른 풀이 0.42초(명령 30만, 처리 중 메시지 수천~1만), 명령마다 처리 중 목록을 훑는 풀이·ACK 때 처리 중 목록에서 찾아 지우는 풀이는 timeout 30.
#   처리 중 큐만 list.pop(0) 으로 쓴 풀이는 0.60초로 통과(처리 중이 1만 안쪽이라 늘 통과)
VIS = Lab('vis_queue', r'''
import random
from collections import deque
def solve(inp):
    ls = inp.split('\n')
    if not ls[0].strip(): return ''
    V, M = map(int, ls[0].split())
    q, fl, inf, rc, out = deque(), deque(), set(), {}, []
    for x in ls[1:]:
        p = x.split()
        if not p: continue
        t, c = int(p[0]), p[1]
        while fl and fl[0][0] <= t:
            dl, m = fl.popleft()
            if m not in inf: continue
            inf.discard(m)
            if rc[m] >= M: out.append(f'{dl} DLQ {m}')
            else: q.append(m)
        if c == 'SEND':
            q.append(p[2]); rc[p[2]] = 0
        elif c == 'RECV':
            if q:
                m = q.popleft(); rc[m] += 1; inf.add(m); fl.append((t + V, m))
                out.append(f'{t} RECV {m}')
            else: out.append(f'{t} RECV EMPTY')
        elif c == 'ACK':
            if p[2] in inf: inf.discard(p[2])
            else: out.append(f'{t} ACK_FAIL {p[2]}')
    return '\n'.join(out)
def gen(r, v, m, n, gap, w, back):
    rows, t, sent, got = [f'{v} {m}'], 0, 0, []
    for _ in range(n):
        t += r.randint(0, gap)
        c = r.choices(['SEND', 'RECV', 'ACK'], weights=w)[0]
        if c == 'SEND':
            rows.append(f'{t} SEND m{sent}'); sent += 1
        elif c == 'RECV':
            rows.append(f'{t} RECV'); got.append(sent)
        elif sent:
            rows.append(f'{t} ACK m{r.randrange(max(0, sent - back), sent)}')
    return '\n'.join(rows) + '\n'
def cases():
    r = random.Random(11877)
    cs = ['', '5 1\n', '5 1\n0 RECV\n3 ACK x\n', '5 2\n0 SEND a\n1 RECV\n6 ACK a\n6 RECV\n', '5 1\n0 SEND a\n1 RECV\n6 RECV\n7 ACK a\n',
          '3 2\n0 SEND a\n0 SEND b\n0 RECV\n0 RECV\n3 RECV\n3 RECV\n3 RECV\n6 ACK b\n6 SEND c\n6 RECV\n9 RECV\n',
          '10 3\n0 SEND a\n0 RECV\n5 ACK a\n5 ACK a\n6 RECV\n', '2 1\n0 SEND a\n0 RECV\n1 ACK a\n100 RECV\n']
    cs += [gen(r, 6, 2, 60, 2, [3, 4, 2], 5), gen(r, 40, 3, 4000, 2, [3, 4, 2], 40)]
    return cs
def big():
    return gen(random.Random(11878), 12000, 3, 300000, 1, [5, 5, 2], 15000)
''', '10 2\n0 SEND m1\n0 SEND m2\n1 RECV\n2 RECV\n5 ACK m2\n11 ACK m1\n12 RECV\n13 RECV\n14 SEND m3\n22 RECV\n25 ACK m3\n26 ACK m2\n', big_limit=3)

b = SetBuilder(1187, '스택과 큐로 풀기 3: 태그 짝 검사, 중첩 트랜잭션, 테넌트별 공정 대기열, 가시성 타임아웃 메시지 큐',
               '편집기에 파이썬 코드를 써서 실무 로그·설정에 가까운 스택·큐 프로그램을 씁니다. 여러 파일의 태그 짝과 첫 오류 줄(자기 닫힘·주석 무시), '
               'BEGIN/ROLLBACK/COMMIT 이 중첩된 명령 로그의 값과 개수(되돌림 기록 스택), 테넌트마다 한 건씩 돌아가며 처리하는 공정 대기열(큐의 큐), '
               '처리 중 메시지가 시간이 지나면 다시 나타나는 메시지 큐(늦은 ACK·DLQ)를 흉내 내고, 숨은 입력과 큰 입력(3초 한도)으로 채점합니다.',
               'linux', '알고리즘', 135, 126, '🧱',
               [{"title": "Python 문서: collections.deque", "url": "https://docs.python.org/3/library/collections.html#collections.deque"},
                {"title": "Python 문서: 리스트를 스택으로 쓰기", "url": "https://docs.python.org/3/tutorial/datastructures.html#using-lists-as-stacks"}], 1187)
b.use_case = '템플릿 린트, 트랜잭션 되돌리기, 여러 팀이 나눠 쓰는 작업 대기열, 메시지 큐의 재전달처럼 운영 도구 속 스택·큐 규칙을 직접 흉내 내고 확인할 수 있어요.'


def lab(L, title, desc, hint, sol):
    quest(b, chk, L, title, desc, hint, sol)


lab(TAG, '여러 템플릿 파일의 태그 짝과 첫 오류 줄',
    '`tag_check.py` 의 입력은 `--- 파일이름` 줄로 시작하는 파일 여러 개를 이어 붙인 것입니다(그 아래 줄이 파일 내용, 파일 안 줄 번호는 1부터). 파일마다 `파일이름 결과` 를 한 줄씩 출력하세요.\n\n'
    '- 태그는 `<이름 ...>`(여는 태그), `</이름>`(닫는 태그), `<이름 .../>`(자기 닫힘, 짝 검사에서 무시)입니다. 이름은 영문자로 시작하고 대소문자를 구분합니다. `<` 뒤가 영문자나 `/` 가 아니면(`a < b`) 태그가 아닙니다. 태그 하나는 한 줄 안에 있고 속성 값에 `<`, `>` 는 없습니다.\n'
    '- `<!--` 부터 `-->` 까지는 주석이라 안의 태그를 무시합니다. 주석은 여러 줄에 걸칠 수 있고, 닫히지 않으면 파일 끝까지 주석입니다.\n'
    '- 결과는 짝이 모두 맞으면 `OK`, 아니면 **처음 만난 오류 하나**: 열린 것 없이 닫으면 `ERR 줄 unexpected </이름>`, 가장 안쪽에 열린 태그와 이름이 다르면 `ERR 줄 expected </열린이름> got </이름>`, '
    '파일 끝에 열린 태그가 남으면 그중 **가장 안쪽(마지막에 연) 태그**의 줄로 `ERR 줄 unclosed <이름>` 입니다.\n\n'
    '예시 입력의 답은 `nginx.xml OK`, `page.html ERR 5 expected </li> got </ul>`, `list.xml ERR 4 unexpected </items>`, `deploy.xml ERR 6 expected </step> got </deploy>` 입니다(deploy.xml 의 3~4줄은 주석이라 그 안의 `<step>` 은 세지 않음).',
    '정규식 `<!--|<(/?)([A-Za-z][\\w.:-]*)[^<>]*?(/?)>` 로 줄 안을 앞에서부터 찾고, 주석 안이면 `-->` 를 먼저 찾으세요(주석 상태는 줄을 넘어 이어집니다). 여는 태그는 `(이름, 줄)` 을 스택에 넣고, 닫는 태그는 맨 위와 이름을 비교합니다. '
    '닫을 때마다 앞쪽 목록을 거슬러 올라가 "아직 안 닫힌 태그"를 찾으면 10만 겹으로 중첩된 큰 입력에서 O(N²) 입니다.',
    "cat > /root/algo/tag_check.py <<'EOF'\nimport sys, re\n\nTAG = re.compile(r'<!--|<(/?)([A-Za-z][\\w.:-]*)[^<>]*?(/?)>')\n\n"
    "def check(lines):\n    stack = []\n    in_comment = False\n    for no, s in enumerate(lines, 1):\n        pos = 0\n        while True:\n            if in_comment:\n                end = s.find('-->', pos)\n                if end < 0:\n                    break\n                in_comment = False\n                pos = end + 3\n                continue\n"
    "            m = TAG.search(s, pos)\n            if not m:\n                break\n            pos = m.end()\n            if m.group(0) == '<!--':\n                in_comment = True\n                continue\n            closing, name, self_closing = m.groups()\n"
    "            if closing:\n                if not stack:\n                    return f'ERR {no} unexpected </{name}>'\n                if stack[-1][0] != name:\n                    return f'ERR {no} expected </{stack[-1][0]}> got </{name}>'\n                stack.pop()\n"
    "            elif not self_closing:\n                stack.append((name, no))\n    if stack:\n        name, no = stack[-1]\n        return f'ERR {no} unclosed <{name}>'\n    return 'OK'\n\n"
    "name, lines = None, []\nfor line in sys.stdin.read().split('\\n'):\n    if line.startswith('--- '):\n        if name is not None:\n            print(name, check(lines))\n        name, lines = line[4:].strip(), []\n    elif name is not None:\n        lines.append(line)\n"
    "if name is not None:\n    print(name, check(lines))\nEOF\n"
    "python3 /root/algo/tag_check.py < /root/algo/tag_check_example.txt\n\n"
    "# 태그마다 넣기·빼기 O(1), 파일 전체 O(글자 수). 줄 번호를 함께 넣어 두면 '어디서 열었는지'를 오류에 바로 쓸 수 있다\n"
    "# 실제 HTML 은 <br> 처럼 닫지 않는 태그, 생략 가능한 </li> 가 있어 브라우저 파서는 훨씬 너그럽다. XML 은 이 문제처럼 엄격하다")

lab(TX, '중첩 트랜잭션 명령 로그의 결과',
    '`tx_log.py` 의 입력은 줄마다 키-값 저장소 명령입니다(처음엔 비어 있음, 키와 값은 공백 없는 낱말).\n\n'
    '- `SET 키 값`, `DEL 키`(없으면 아무 일 없음), `GET 키`(값을 출력, 없으면 `NULL`), `COUNT 값`(지금 그 값을 가진 키의 수를 출력).\n'
    '- `BEGIN` 은 트랜잭션을 엽니다. 트랜잭션 안에서 또 열 수 있습니다(중첩).\n'
    '- `ROLLBACK` 은 **가장 안쪽** 트랜잭션 하나에서 한 변경을 모두 되돌리고 그 트랜잭션을 닫습니다. `COMMIT` 은 열린 트랜잭션을 **모두** 확정하고 닫습니다. 열린 트랜잭션이 없으면 둘 다 `NO TRANSACTION` 을 출력합니다.\n'
    '- 입력이 끝났을 때 열린 트랜잭션은 모두 되돌립니다(연결이 끊긴 것). 그다음 `END 키수` 와, 남은 키를 키 문자열순으로 `키 값` 한 줄씩 출력합니다.\n\n'
    '예시 입력의 답은 `1`, `NULL`, `1`, `5`, `NO TRANSACTION`, `2`, `END 2`, `db 1`, `web 5` 입니다(마지막 BEGIN 의 `SET cache 5` 는 끝에서 되돌려짐).',
    '트랜잭션마다 사전을 하나씩 스택에 쌓고, 그 트랜잭션에서 키를 **처음** 바꿀 때만 바꾸기 전 값(없었으면 None)을 적어 두세요. ROLLBACK 은 맨 위 사전대로 되돌리고, COMMIT 은 스택을 비우면 됩니다. '
    'COUNT 는 값마다 개수를 세는 `Counter` 를 바꿀 때마다 함께 고칩니다. BEGIN 마다 저장소 전체를 복사하거나 COUNT 마다 값을 다 훑으면 키 수만 개인 큰 입력에서 시간이 모자랍니다.',
    "cat > /root/algo/tx_log.py <<'EOF'\nimport sys\nfrom collections import Counter\n\ndb = {}\ncount = Counter()\nundo_logs = []\nout = []\n\n"
    "def put(key, value):\n    old = db.get(key)\n    if old is not None:\n        count[old] -= 1\n    if value is None:\n        db.pop(key, None)\n    else:\n        db[key] = value\n        count[value] += 1\n\n"
    "def change(key, value):\n    if undo_logs and key not in undo_logs[-1]:\n        undo_logs[-1][key] = db.get(key)\n    put(key, value)\n\n"
    "def rollback():\n    for key, old in undo_logs.pop().items():\n        put(key, old)\n\n"
    "for line in sys.stdin.read().split('\\n'):\n    p = line.split()\n    if not p:\n        continue\n    cmd = p[0]\n"
    "    if cmd == 'SET':\n        change(p[1], p[2])\n    elif cmd == 'DEL':\n        change(p[1], None)\n    elif cmd == 'GET':\n        out.append(db.get(p[1], 'NULL'))\n    elif cmd == 'COUNT':\n        out.append(str(count[p[1]]))\n"
    "    elif cmd == 'BEGIN':\n        undo_logs.append({})\n    elif cmd == 'ROLLBACK':\n        if undo_logs:\n            rollback()\n        else:\n            out.append('NO TRANSACTION')\n"
    "    elif cmd == 'COMMIT':\n        if undo_logs:\n            undo_logs.clear()\n        else:\n            out.append('NO TRANSACTION')\n"
    "while undo_logs:\n    rollback()\nout.append(f'END {len(db)}')\nfor key in sorted(db):\n    out.append(f'{key} {db[key]}')\nprint('\\n'.join(out))\nEOF\n"
    "python3 /root/algo/tx_log.py < /root/algo/tx_log_example.txt\n\n"
    "# 명령마다 O(1), ROLLBACK 은 그 트랜잭션에서 바꾼 키 수만큼. 스냅숏 복사 대신 '바꾸기 전 값'만 적는 것이 DB 의 undo 로그와 같은 생각이다\n"
    "# 같은 키를 한 트랜잭션에서 여러 번 바꿔도 처음 값만 남겨야 되돌릴 때 트랜잭션 시작 때 값으로 돌아간다")

lab(FAIR, '테넌트마다 돌아가며 처리하는 공정 대기열',
    '`fair_queue.py` 의 입력은 줄마다 작업 `도착시각 테넌트 작업id 처리시간`(정수 시각, 줄은 도착 시각순이고 같은 시각은 줄 순서대로 도착)입니다. 서버 한 대가 한 번에 작업 하나를 끝까지 처리합니다.\n\n'
    '- 테넌트마다 자기 작업을 도착 순서대로 줄 세웁니다. 기다리는 작업이 있는 테넌트들은 **차례 줄**에 섭니다. 기다리는 작업이 없던 테넌트는 작업이 도착하면 차례 줄 맨 뒤에 섭니다.\n'
    '- 서버가 비면(맨 처음은 시각 0) 먼저 그 시각까지 도착한 작업을 모두 줄에 넣고, 차례 줄 맨 앞 테넌트의 맨 앞 작업을 바로 시작합니다. 그 테넌트에게 작업이 더 남아 있으면 **그 순간** 차례 줄 맨 뒤로 갑니다(처리하는 동안 새로 온 테넌트는 그 뒤).\n'
    '- 기다리는 작업이 하나도 없으면 다음 작업이 도착할 때까지 쉽니다.\n\n'
    '처리한 순서대로 `작업id 시작 끝` 을 한 줄씩 출력하세요.\n\n'
    '예시 입력의 답은 `a1 0 3`, `a2 3 6`, `b1 6 8`, `c1 8 9`, `a3 9 12`, `b2 12 14`, `c2 20 21` 입니다(시각 3 에 b·c 가 a 뒤에 섬. a 가 작업을 한꺼번에 보내도 다른 테넌트가 사이사이 끼어듦).',
    '테넌트마다 `deque` 하나, 차례 줄도 테넌트 이름의 `deque` 하나로 두세요(큐의 큐). 도착 목록에는 포인터를 두고 서버가 빌 때마다 그 시각까지 온 작업을 넣습니다. 테넌트의 줄이 비어 있다가 작업을 받을 때만 차례 줄에 넣으면 중복으로 서지 않습니다. '
    '기다리는 작업을 리스트 하나에 모아 두고 고를 때마다 그 테넌트의 첫 작업을 찾아 훑으면, 대기 작업이 수만 개로 쌓이는 큰 입력에서 시간이 모자랍니다.',
    "cat > /root/algo/fair_queue.py <<'EOF'\nimport sys\nfrom collections import deque\n\njobs = []\nfor line in sys.stdin.read().split('\\n'):\n    p = line.split()\n    if p:\n        jobs.append((int(p[0]), p[1], p[2], int(p[3])))\n\n"
    "waiting = {}      # 테넌트 -> 기다리는 (작업id, 처리시간) 큐\nturns = deque()   # 차례 줄 (기다리는 작업이 있는 테넌트)\nout = []\nk, now = 0, 0\n"
    "while k < len(jobs) or turns:\n    if not turns and jobs[k][0] > now:\n        now = jobs[k][0]\n    while k < len(jobs) and jobs[k][0] <= now:\n        _, tenant, job, dur = jobs[k]\n        k += 1\n"
    "        q = waiting.setdefault(tenant, deque())\n        if not q:\n            turns.append(tenant)\n        q.append((job, dur))\n"
    "    tenant = turns.popleft()\n    job, dur = waiting[tenant].popleft()\n    if waiting[tenant]:\n        turns.append(tenant)\n    out.append(f'{job} {now} {now + dur}')\n    now += dur\nprint('\\n'.join(out))\nEOF\n"
    "python3 /root/algo/fair_queue.py < /root/algo/fair_queue_example.txt\n\n"
    "# 작업마다 넣기·빼기 O(1). 한 줄짜리 FIFO 였다면 a 가 보낸 작업 3개가 끝날 때까지 b·c 가 기다린다\n"
    "# 작업 크기가 크게 다르면 한 번에 '한 건' 대신 '처리량 한도'를 주는 deficit round robin 으로 바꾼다(네트워크 스케줄러·멀티테넌트 큐)")

lab(VIS, '가시성 타임아웃이 있는 메시지 큐',
    '`vis_queue.py` 의 입력 첫 줄은 `V M`(가시성 타임아웃 초, 최대 수신 횟수), 다음 줄부터 시각순(같은 시각은 줄 순서)으로 명령 `시각 SEND id`, `시각 RECV`, `시각 ACK id` 입니다. id 는 모두 다르고, 처음 큐는 비어 있습니다.\n\n'
    '- `SEND` 는 메시지를 큐 맨 뒤에 넣습니다. `RECV` 는 큐 맨 앞 메시지를 꺼내 `시각 RECV id`(비었으면 `시각 RECV EMPTY`)를 출력하고, 그 메시지는 **처리 중**이 되어 `시각+V` 가 마감입니다.\n'
    '- `ACK id` 는 처리 중인 메시지를 지웁니다. 처리 중이 아니면(마감이 지났거나, 이미 ACK 했거나, 아직 큐에 있거나) `시각 ACK_FAIL id` 를 출력합니다.\n'
    '- 명령을 처리하기 **전에**, 마감이 그 명령 시각 이하인 처리 중 메시지를 마감 순서대로 정리합니다: 지금까지 받은 횟수가 M 이면 `마감 DLQ id` 를 출력하고 버리고, 아니면 큐 맨 뒤로 돌려놓습니다. 마지막 명령 뒤에는 아무 일도 없습니다.\n\n'
    '예시 입력(V=10, M=2)의 답은 `1 RECV m1`, `2 RECV m2`, `11 ACK_FAIL m1`, `12 RECV m1`, `13 RECV EMPTY`, `22 DLQ m1`, `22 RECV m3`, `26 ACK_FAIL m2` 입니다(m1 은 마감 11 에 돌아왔고, 두 번째 마감 22 에 받은 횟수가 2 라 DLQ).',
    'V 가 하나뿐이라 처리 중 메시지는 받은 순서가 곧 마감 순서입니다. 그래서 `(마감, id)` 를 `deque` 에 넣기만 하고 앞에서부터 마감이 지난 것만 꺼내면 됩니다. ACK 한 것은 덱에서 지우지 말고 "처리 중" 집합에서만 빼 두었다가 꺼낼 때 건너뛰세요. '
    '명령마다 처리 중 목록 전체를 훑어 마감을 확인하면 처리 중 메시지가 수만 개인 큰 입력에서 시간이 모자랍니다.',
    "cat > /root/algo/vis_queue.py <<'EOF'\nimport sys\nfrom collections import deque\n\nlines = sys.stdin.read().split('\\n')\nout = []\nif lines[0].strip():\n    V, M = map(int, lines[0].split())\n"
    "    queue = deque()\n    in_flight = deque()   # (마감, id) - 받은 순서 = 마감 순서\n    active = set()        # 지금 처리 중인 id\n    received = {}\n"
    "    for line in lines[1:]:\n        p = line.split()\n        if not p:\n            continue\n        t = int(p[0])\n"
    "        while in_flight and in_flight[0][0] <= t:\n            due, m = in_flight.popleft()\n            if m not in active:\n                continue      # 이미 ACK 함\n            active.remove(m)\n"
    "            if received[m] >= M:\n                out.append(f'{due} DLQ {m}')\n            else:\n                queue.append(m)\n"
    "        if p[1] == 'SEND':\n            queue.append(p[2])\n            received[p[2]] = 0\n        elif p[1] == 'RECV':\n            if queue:\n                m = queue.popleft()\n                received[m] += 1\n                active.add(m)\n                in_flight.append((t + V, m))\n                out.append(f'{t} RECV {m}')\n            else:\n                out.append(f'{t} RECV EMPTY')\n"
    "        elif p[1] == 'ACK':\n            if p[2] in active:\n                active.remove(p[2])\n            else:\n                out.append(f'{t} ACK_FAIL {p[2]}')\nprint('\\n'.join(out))\nEOF\n"
    "python3 /root/algo/vis_queue.py < /root/algo/vis_queue_example.txt\n\n"
    "# 명령마다 상각 O(1). 마감이 제각각이면(메시지마다 V 가 다르면) 덱 대신 힙이 필요하다\n"
    "# 실제 SQS 같은 큐도 같은 규칙이다: 처리하다 죽은 소비자의 메시지는 타임아웃 뒤 다시 보이고, 계속 실패하는 메시지는 DLQ 로 빼 둔다")

if __name__ == '__main__':
    preview(b)
