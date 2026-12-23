import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from algo_fn import fn
# 세트 1187: 알고리즘 단원 135(스택과 큐) 실습 세트 3 — 1167 뒤(display 126). 코드 편집기 실습만 4개(퀴즈 없음).
# 근거: 2026-12-15 Jiho 작업량 늘리기(알고리즘 세트 추가). 명세 docs/specs/spec_algorithm_category.md, 문제 글 형식 docs/specs/spec_code_editor_quests.md.
# 샌드박스 linux(python3 3.10). 학습자는 solution 함수만 쓰고, 채점은 algo_fn 이 숨은 테스트·큰 입력으로 돌린다.
# 겹침: 1160 은 스택·큐 개념(터미널), 1161 은 괄호 한 줄 검사(글자 위치)·다음 높은 날·윈도 최댓값·경로 정리, 1167 은 계산기·가장 큰 직사각형·작업자 K 명 대기열·
#   실행 취소, 1179 는 들여쓰기 설정 평탄화·함수별 자기 시간·우선순위 스케줄러, 1151 round_robin 은 작업 하나짜리 큐 돌리기(pop(0) 고치기).
#   여기서는 실무 맥락을 한 단계 늘린다: 여러 파일의 태그 짝 검사(이름이 있는 짝, 자기 닫힘·여러 줄 주석 무시, 세 가지 오류 종류와 줄 번호),
#   중첩 트랜잭션(단계마다 되돌림 기록 스택, COMMIT 은 전부 확정, 값별 개수 유지), 테넌트별 공정 대기열(큐의 큐: 테넌트 링 + 테넌트마다 FIFO),
#   가시성 타임아웃이 있는 메시지 큐(처리 중 큐가 마감 순서 그대로라 힙 없이 덱, 늦은 ACK·DLQ). 단조 스택·힙 Top-K·구간 합은 쓰지 않는다.
# 큰 입력 실측(2026-12-15, etude-linux·python 3.10·--cpus=1, 한도 3초)은 각 Lab 주석. 규칙을 하나씩 바꾼 풀이(주석·자기 닫힘 무시 안 함, 가장 바깥 unclosed, COMMIT 을 안쪽 하나만,
#   끝에서 되돌리지 않음, 처리한 테넌트를 끝난 뒤 줄 세움, 마감 < 비교, DLQ 기준 >, 돌아온 메시지를 맨 앞에)는 모두 예시나 숨은 입력에서 틀린다.

# 실측: 바른 풀이 0.37초(10만 겹 파일 + 파일 40개), 닫을 때마다 앞 목록을 거슬러 올라가 안 닫힌 태그를 찾는 풀이는 timeout 30


b = SetBuilder(1187, '스택과 큐로 풀기 3: 태그 짝 검사, 중첩 트랜잭션, 테넌트별 공정 대기열, 가시성 타임아웃 메시지 큐',
               '파이썬 solution 함수를 써서 실무 로그·설정에 가까운 스택·큐 문제를 풉니다. 여러 파일의 태그 짝과 첫 오류 줄(자기 닫힘·주석 무시), '
               'BEGIN/ROLLBACK/COMMIT 이 중첩된 명령 로그의 값과 개수(되돌림 기록 스택), 테넌트마다 한 건씩 돌아가며 처리하는 공정 대기열(큐의 큐), '
               '처리 중 메시지가 시간이 지나면 다시 나타나는 메시지 큐(늦은 ACK·DLQ)를 흉내 냅니다.',
               'linux', '알고리즘', 135, 126, '🧱',
               [{"title": "Python 문서: collections.deque", "url": "https://docs.python.org/3/library/collections.html#collections.deque"},
                {"title": "Python 문서: 리스트를 스택으로 쓰기", "url": "https://docs.python.org/3/tutorial/datastructures.html#using-lists-as-stacks"}], 1187)
b.use_case = '템플릿 린트, 트랜잭션 되돌리기, 여러 팀이 나눠 쓰는 작업 대기열, 메시지 큐의 재전달처럼 운영 도구 속 스택·큐 규칙을 직접 흉내 내고 확인할 수 있어요.'


fn(b, 'tag_check', '여러 템플릿 파일의 태그 짝과 첫 오류 줄', 'files',
    r'''
XML 처럼 생긴 템플릿 파일들의 태그 짝을 검사합니다. `files` 의 원소 하나가 파일 하나이고, 파일은 줄 문자열의 리스트입니다(줄 번호는 1부터).

- 태그는 `<이름 ...>`(여는 태그), `</이름>`(닫는 태그), `<이름 .../>`(혼자 닫힌 태그, 짝 검사에서 무시)입니다. 이름은 영문자로 시작하고 대소문자를 구분합니다. `a < b` 의 `<` 는 태그가 아닙니다.
- `<!--` 부터 `-->` 까지는 주석이라 안의 태그를 무시합니다. 주석은 여러 줄에 걸칠 수 있고, 닫히지 않으면 파일 끝까지 주석입니다.

파일마다 짝이 모두 맞으면 `"OK"`, 아니면 **처음 만난 오류** 하나를 차례로 담아 반환하세요.

- 열린 태그가 없는데 닫으면 `"ERR 줄 unexpected </이름>"`
- 가장 안쪽에 열린 태그와 이름이 다르면 `"ERR 줄 expected </열린이름> got </이름>"`
- 파일이 끝났는데 열린 태그가 남으면, 가장 마지막에 연 태그의 줄로 `"ERR 줄 unclosed <이름>"`
''', r'''
파일들의 줄 수를 모두 더하면 270,000 이하
태그 하나는 한 줄 안에 있고, 속성 값에 `<` 와 `>` 는 없습니다
''',
    [([['<div class="box">', '  <ul>', '    <li>one</li>', '    <li>two', '  </ul>', '</div>'], ['<a>', '  <br/>', '</a>', '</a>']],),
     ([['<deploy>', '  <!-- 지난 단계', '       <step>lint -->', '  <step>test'], ['<x>if a < b</x>']],)],
    ['- 첫 파일: 4번째 줄의 `<li>` 가 열린 채 5번째 줄에서 `</ul>` 을 만남 → `ERR 5 expected </li> got </ul>`\n- 둘째 파일: 3번째 줄에서 a 가 닫혀 더 열린 것이 없는데 4번째 줄이 또 닫음 → `ERR 4 unexpected </a>`',
     '- 첫 파일: 3번째 줄의 `<step>` 은 주석 안이라 무시. deploy 와 step 이 열린 채 끝났고 마지막에 연 것은 4번째 줄 → `ERR 4 unclosed <step>`\n- 둘째 파일: 짝이 맞음 → `OK`'],
    '정규식 `<!--|<(/?)([A-Za-z][\\w.:-]*)[^<>]*?(/?)>` 로 줄 안을 앞에서부터 찾고, 주석 안이면 `-->` 를 먼저 찾으세요(주석 상태는 줄을 넘어 이어집니다). 여는 태그는 `(이름, 줄)` 을 스택에 넣고, 닫는 태그는 맨 위와 이름을 비교합니다. 닫을 때마다 앞쪽 목록을 거슬러 "아직 안 닫힌 태그"를 찾으면 10만 겹 중첩에서 시간이 모자랍니다.',
    r'''
import re

TAG = re.compile(r'<!--|<(/?)([A-Za-z][\w.:-]*)[^<>]*?(/?)>')

def check(lines):
    stack = []                          # 열려 있는 (태그 이름, 줄 번호)
    in_comment = False
    for no, s in enumerate(lines, 1):
        pos = 0
        while True:
            if in_comment:
                end = s.find('-->', pos)
                if end < 0:
                    break
                in_comment = False
                pos = end + 3
                continue
            m = TAG.search(s, pos)
            if not m:
                break
            pos = m.end()
            if m.group(0) == '<!--':
                in_comment = True
                continue
            closing, name, self_closing = m.groups()
            if closing:
                if not stack:
                    return f'ERR {no} unexpected </{name}>'
                if stack[-1][0] != name:
                    return f'ERR {no} expected </{stack[-1][0]}> got </{name}>'
                stack.pop()
            elif not self_closing:
                stack.append((name, no))
    if stack:
        name, no = stack[-1]
        return f'ERR {no} unclosed <{name}>'
    return 'OK'

def solution(files):
    return [check(lines) for lines in files]
''', r'''
태그마다 넣기·빼기 O(1), 파일 전체 O(글자 수). 줄 번호를 함께 넣어 두면 '어디서 열었는지'를 오류에 바로 쓸 수 있다
실제 HTML 은 <br> 처럼 닫지 않는 태그, 생략 가능한 </li> 가 있어 브라우저 파서는 훨씬 너그럽다. XML 은 이 문제처럼 엄격하다
''',
    gen=r'''
import random, re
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
''',
    read='([f.split("\\n")[1:] for f in ("\\n" + s).split("\\n--- ")[1:]],)', show='"\\n".join(map(str, r))',
    brute=r'''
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
_s = solve
def solve(x): return '\n'.join(y.split(' ', 1)[1] for y in _s(x).split('\n') if y)
''')

fn(b, 'tx_log', '중첩 트랜잭션 명령 로그의 결과', 'commands',
    r'''
트랜잭션이 있는 키-값 저장소를 만듭니다. 처음에는 비어 있습니다. `commands` 의 명령을 차례로 실행하세요.

- `["SET", 키, 값]`, `["DEL", 키]`: 넣거나 지웁니다. 없는 키를 지우면 아무 일도 없습니다.
- `["GET", 키]`: 값을 답합니다. 없으면 `None` 입니다.
- `["COUNT", 값]`: 지금 그 값을 가진 키의 수를 답합니다.
- `["BEGIN"]`: 트랜잭션을 엽니다. 트랜잭션 안에서 또 열 수 있습니다.
- `["ROLLBACK"]`: **가장 안쪽** 트랜잭션에서 한 변경을 모두 되돌리고 그 트랜잭션을 닫습니다.
- `["COMMIT"]`: 열린 트랜잭션을 **모두** 확정하고 닫습니다.

열린 트랜잭션이 없는데 ROLLBACK 이나 COMMIT 을 하면 `"NO TRANSACTION"` 이라고 답합니다. 나온 답을 차례로 담아 반환하세요.
''', r'''
0 ≤ `commands` 의 길이 ≤ 200,000
''',
    [([['SET', 'web', '3'], ['BEGIN'], ['SET', 'web', '5'], ['COUNT', '5'], ['BEGIN'], ['DEL', 'web'], ['GET', 'web'], ['ROLLBACK'], ['GET', 'web'], ['COMMIT'], ['ROLLBACK']],),
     ([['SET', 'a', '1'], ['BEGIN'], ['SET', 'a', '2'], ['BEGIN'], ['SET', 'a', '3'], ['COMMIT'], ['GET', 'a']],)],
    ['- COUNT 5: web 하나 → 1\n- 안쪽 트랜잭션에서 web 을 지워 GET → None\n- 안쪽만 되돌려 web 은 다시 5 → GET → `5`\n- COMMIT 으로 모두 닫혀, 다음 ROLLBACK 은 `NO TRANSACTION`',
     'COMMIT 은 열린 두 트랜잭션을 한꺼번에 확정합니다. a 는 `3` 입니다.'],
    '트랜잭션마다 딕셔너리를 하나씩 스택에 쌓고, 그 트랜잭션에서 키를 **처음** 바꿀 때만 바꾸기 전 값(없었으면 None)을 적어 두세요. ROLLBACK 은 맨 위 딕셔너리대로 되돌리고, COMMIT 은 스택을 비우면 됩니다. COUNT 는 값마다 개수를 세는 `Counter` 를 바꿀 때마다 함께 고칩니다. BEGIN 마다 저장소 전체를 복사하면 시간이 모자랍니다.',
    r'''
from collections import Counter

def solution(commands):
    db, count = {}, Counter()           # count: 값 -> 그 값을 가진 키의 수
    undo = []                           # 트랜잭션마다 {키: 바꾸기 전 값}
    answer = []

    def put(key, value):
        old = db.pop(key, None)
        if old is not None:
            count[old] -= 1
        if value is not None:
            db[key] = value
            count[value] += 1

    for op, *arg in commands:
        if op in ('SET', 'DEL'):
            key = arg[0]
            if undo and key not in undo[-1]:
                undo[-1][key] = db.get(key)     # 처음 바꿀 때만 적는다
            put(key, arg[1] if op == 'SET' else None)
        elif op == 'GET':
            answer.append(db.get(arg[0]))
        elif op == 'COUNT':
            answer.append(count[arg[0]])
        elif op == 'BEGIN':
            undo.append({})
        elif not undo:
            answer.append('NO TRANSACTION')
        elif op == 'ROLLBACK':
            for key, old in undo.pop().items():
                put(key, old)
        else:
            undo.clear()
    return answer
''', r'''
명령마다 O(1), ROLLBACK 은 그 트랜잭션에서 바꾼 키 수만큼. 스냅숏 복사 대신 '바꾸기 전 값'만 적는 것이 DB 의 undo 로그와 같은 생각이다
같은 키를 한 트랜잭션에서 여러 번 바꿔도 처음 값만 남겨야 되돌릴 때 트랜잭션 시작 때 값으로 돌아간다
''',
    gen=r'''
import random, collections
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
''',
    read='([x.split() for x in L if x.strip()],)', show='"\\n".join("NULL" if x is None else str(x) for x in r)',
    brute=r'''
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
_s = solve
def solve(x):
    y = '\n' + _s(x)
    return y[:y.rindex('\nEND ')].strip('\n')
''')

fn(b, 'fair_queue', '팀마다 돌아가며 처리하는 공정 대기열', 'jobs',
    r'''
서버 한 대가 여러 팀의 작업을 **팀마다 돌아가며** 하나씩 처리합니다. `jobs` 에는 `[도착 시각, 팀, 작업 id, 처리 시간]` 이 도착한 순서로 들어 있습니다.

- 기다리는 작업이 있는 팀들이 **차례 줄**에 섭니다. 기다리는 작업이 없던 팀은 작업이 도착하면 차례 줄 맨 뒤에 섭니다.
- 서버가 비면 먼저 그 시각까지 도착한 작업을 모두 받고, 차례 줄 맨 앞 팀의 가장 먼저 온 작업을 시작합니다. 그 팀에 작업이 더 남아 있으면 그 순간 차례 줄 맨 뒤로 갑니다.
- 기다리는 작업이 없으면 다음 작업이 도착할 때까지 쉽니다.

시각 0 에 서버는 비어 있습니다. 처리한 순서대로 `[작업 id, 시작 시각, 끝 시각]` 을 반환하세요.
''', r'''
0 ≤ `jobs` 의 길이 ≤ 180,000
1 ≤ 처리 시간
''',
    [([[0, 'a', 'a1', 3], [0, 'a', 'a2', 3], [0, 'a', 'a3', 3], [1, 'b', 'b1', 2], [2, 'c', 'c1', 1], [4, 'b', 'b2', 2]],),
     ([[5, 'a', 'x', 1], [9, 'a', 'y', 2]],)],
    ['- 시각 0: a1 시작. a 는 작업이 더 있어 다시 줄을 섬\n- 시각 3: 그 사이 b, c 가 와서 줄은 a, b, c. a2 처리\n- 시각 6: b1, 시각 8: c1, 시각 9: a3, 시각 12: b2 가 시작해 14 에 끝남\n\na 가 한꺼번에 셋을 보내도 b 와 c 가 사이에 끼어듭니다.',
     'x 는 5에 와서 6에 끝나고, 서버는 쉬다가 y 를 9에 시작해 11에 끝냅니다.'],
    '팀마다 `deque` 하나, 차례 줄도 팀 이름의 `deque` 하나로 두세요. `jobs` 에는 포인터를 두고 서버가 빌 때마다 그 시각까지 온 작업을 넣습니다. 팀의 줄이 비어 있다가 작업을 받을 때만 차례 줄에 넣으면 중복으로 서지 않습니다. 기다리는 작업을 리스트 하나에 모아 두고 매번 찾으면 시간이 모자랍니다.',
    r'''
from collections import deque

def solution(jobs):
    waiting = {}                        # 팀 -> 기다리는 (작업, 처리 시간)
    turns = deque()                     # 차례 줄: 기다리는 작업이 있는 팀
    answer = []
    k = now = 0
    while k < len(jobs) or turns:
        if not turns:                   # 할 일이 없으면 다음 도착까지 쉰다
            now = max(now, jobs[k][0])
        while k < len(jobs) and jobs[k][0] <= now:
            _, team, job, need = jobs[k]
            q = waiting.setdefault(team, deque())
            if not q:
                turns.append(team)
            q.append((job, need))
            k += 1
        team = turns.popleft()
        job, need = waiting[team].popleft()
        if waiting[team]:
            turns.append(team)
        answer.append([job, now, now + need])
        now += need
    return answer
''', r'''
작업마다 넣기·빼기 O(1). 한 줄짜리 FIFO 였다면 a 가 보낸 작업 3개가 끝날 때까지 b·c 가 기다린다
작업 크기가 크게 다르면 한 번에 '한 건' 대신 '처리량 한도'를 주는 deficit round robin 으로 바꾼다(네트워크 스케줄러·멀티테넌트 큐)
''',
    gen=r'''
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
''',
    read='([[int(x.split()[0]), *x.split()[1:3], int(x.split()[3])] for x in L if x.strip()],)', show='"\\n".join(" ".join(map(str, x)) for x in r)',
    brute=r'''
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
''')

fn(b, 'vis_queue', '가시성 타임아웃이 있는 메시지 큐', 'v, m, commands',
    r'''
메시지 큐를 흉내 냅니다. 꺼낸 메시지는 `v` 초 안에 ACK 하지 않으면 큐로 돌아오고, `m` 번 꺼내고도 ACK 가 없으면 버립니다. 명령은 시각순입니다.

- `[t, "SEND", id]`: 메시지를 큐 맨 뒤에 넣습니다. id 는 모두 다릅니다.
- `[t, "RECV"]`: 큐 맨 앞 메시지를 꺼내 `[t, "RECV", id]` 를 답합니다. 그 메시지는 **처리 중**이 되고 마감은 t + v 입니다. 큐가 비었으면 `[t, "EMPTY"]` 입니다.
- `[t, "ACK", id]`: 처리 중인 메시지를 지웁니다. 처리 중이 아니면 `[t, "ACK_FAIL", id]` 를 답합니다.

명령마다 **먼저**, 마감이 t 이하인 처리 중 메시지를 마감 순서대로 정리합니다. 지금까지 `m` 번 꺼냈으면 `[마감, "DLQ", id]` 를 답하고 버리고, 아니면 큐 맨 뒤로 돌려놓습니다.

나온 답을 차례로 담아 반환하세요.
''', r'''
1 ≤ `v`, `m`
0 ≤ `commands` 의 길이 ≤ 200,000
''',
    [(10, 2, [[0, 'SEND', 'm1'], [1, 'RECV'], [11, 'ACK', 'm1'], [12, 'RECV'], [13, 'RECV'], [14, 'SEND', 'm3'], [22, 'RECV'], [25, 'ACK', 'm3']]),
     (5, 1, [[0, 'SEND', 'a'], [1, 'RECV'], [3, 'ACK', 'a'], [9, 'RECV']])],
    ['- 1초: m1 을 꺼내 RECV. 마감은 11초\n- 11초: 마감이 되어 m1 이 큐로 돌아간 뒤라 ACK_FAIL\n- 12초: m1 을 두 번째로 꺼내 RECV. 마감은 22초\n- 13초: 큐가 비어 EMPTY\n- 22초: 두 번 꺼낸 m1 을 DLQ 로 버리고, m3 를 꺼내 RECV\n- 25초: 제때 ACK 해서 답할 것이 없음',
     '1초에 꺼낸(RECV) a 는 마감 6초 전에 ACK 되어 지워졌습니다. 그래서 9초에는 EMPTY 입니다.'],
    'V 가 하나뿐이라 처리 중 메시지는 받은 순서가 곧 마감 순서입니다. 그래서 `(마감, id)` 를 `deque` 에 넣기만 하고 앞에서부터 마감이 지난 것만 꺼내면 됩니다. ACK 한 것은 덱에서 지우지 말고 "처리 중" 집합에서만 빼 두었다가 꺼낼 때 건너뛰세요. 명령마다 처리 중 목록 전체를 훑어 마감을 확인하면 처리 중 메시지가 수만 개인 큰 입력에서 시간이 모자랍니다.',
    r'''
from collections import deque

def solution(v, m, commands):
    queue = deque()
    flying = deque()                    # (마감, id). 꺼낸 순서 = 마감 순서
    active = set()                      # 지금 처리 중인 id
    taken = {}                          # id -> 꺼낸 횟수
    answer = []
    for t, op, *arg in commands:
        while flying and flying[0][0] <= t:
            due, x = flying.popleft()
            if x not in active:         # 이미 ACK 했다
                continue
            active.remove(x)
            if taken[x] >= m:
                answer.append([due, 'DLQ', x])
            else:
                queue.append(x)
        if op == 'SEND':
            queue.append(arg[0])
            taken[arg[0]] = 0
        elif op == 'ACK':
            if arg[0] in active:
                active.remove(arg[0])
            else:
                answer.append([t, 'ACK_FAIL', arg[0]])
        elif queue:
            x = queue.popleft()
            taken[x] += 1
            active.add(x)
            flying.append((t + v, x))
            answer.append([t, 'RECV', x])
        else:
            answer.append([t, 'EMPTY'])
    return answer
''', r'''
명령마다 상각 O(1). 마감이 제각각이면(메시지마다 V 가 다르면) 덱 대신 힙이 필요하다
실제 SQS 같은 큐도 같은 규칙이다: 처리하다 죽은 소비자의 메시지는 타임아웃 뒤 다시 보이고, 계속 실패하는 메시지는 DLQ 로 빼 둔다
''',
    gen=r'''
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
_b = big
def big(): return '\n'.join(_b().split('\n')[:200000]) + '\n' 
''',
    read='(int(t[0]), int(t[1]), [[int(x.split()[0]), *x.split()[1:]] for x in L[1:] if x.strip()])', show='"\\n".join(" ".join(map(str, x)).replace("EMPTY", "RECV EMPTY") for x in r)',
    brute=r'''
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
''')

if __name__ == '__main__':
    preview(b)
