# 알고리즘 분야 코드 실습의 공통 setup·채점 (docs/specs/spec_algorithm_category.md "코드 실습 채점 방식").
# 학습자는 /root/algo/<이름>.py 를 쓰고, 채점은 숨은 입력으로 돌려 기준 풀이(solve)와 비교한다.
#  - 채점 스크립트(생성기·기준 풀이 포함)는 mktemp -d(700) 폴더에만 풀고 끝나면 지운다.
#  - 학습자 코드는 사본을 nobody 권한으로, 표준 입력만 받아 timeout 을 걸어 돌린다(채점 폴더를 읽지 못하게).
#  - 예시 입력·기대 출력은 학습자가 고칠 수 있는 파일이 아니라 채점 스크립트 안의 값과 비교한다.
import base64, json

HARNESS = r'''import os, sys, shutil, subprocess, tempfile, json, base64
CFG = json.loads(base64.b64decode('__CFG__'))
ns = {}
exec(CFG['code'], ns)
SOL = '/root/algo/%s.py' % CFG['name']
mode = sys.argv[1]
if not os.path.isfile(SOL) or os.path.getsize(SOL) == 0:
    print('no file', file=sys.stderr); sys.exit(1)
R = tempfile.mkdtemp(dir='/var/tmp')
os.chmod(R, 0o755)
shutil.copy(SOL, R + '/sol.py')
os.chmod(R + '/sol.py', 0o644)
def run(inp, limit):
    try:
        p = subprocess.run(['setpriv', '--reuid=65534', '--regid=65534', '--clear-groups', '--', 'python3', '-I', 'sol.py'],
                           input=inp.encode(), capture_output=True, timeout=limit, cwd=R,
                           env={'PATH': '/usr/bin:/bin', 'LANG': 'C.UTF-8', 'HOME': R})
    except subprocess.TimeoutExpired:
        print('timeout', file=sys.stderr); return None
    if p.returncode != 0:
        print('exit', p.returncode, p.stderr.decode(errors='replace')[-300:], file=sys.stderr); return None
    return p.stdout.decode(errors='replace')
def norm(s):
    ls = [l.rstrip() for l in s.replace('\r', '').split('\n')]
    while ls and ls[-1] == '': ls.pop()
    while ls and ls[0] == '': ls.pop(0)
    return ls
def same(inp, limit):
    got = run(inp, limit)
    if got is None: return False
    ok = norm(got) == norm(ns['solve'](inp))
    if not ok: print('wrong on input of', len(inp), 'bytes', file=sys.stderr)
    return ok
try:
    if mode == 'example':
        ok = same(CFG['example'], CFG['limit'])
    elif mode == 'hidden':
        ok = all(same(c, CFG['limit']) for c in ns['cases']())
    else:
        ok = same(ns['big'](), CFG['big_limit'])
finally:
    shutil.rmtree(R, ignore_errors=True)
sys.exit(0 if ok else 1)
'''


def _b64(s):
    return base64.b64encode(s.encode()).decode()


class Lab:
    """name: 파일 이름(확장자 없이). code: solve(inp)->str, cases()->[입력], (큰 입력이 있으면) big()->입력 을 정의한 python3 원본.
    example: 학습자에게 주는 예시 입력. starter: 처음 놓아 둘 코드(None 이면 입력을 읽기만 하는 뼈대).
    limit: 숨은·예시 입력 한 번의 시간(초). big_limit: 큰 입력 시간(초)."""

    def __init__(self, name, code, example, starter=None, limit=2, big_limit=None):
        self.name, self.code, self.example = name, code, example
        self.starter = starter if starter is not None else "import sys\n\ndata = sys.stdin.read().split('\\n')\n# 여기에 풀이를 쓰세요\n"
        self.limit, self.big_limit = limit, big_limit
        self.path = f'/root/algo/{name}.py'
        self.ex_path = f'/root/algo/{name}_example.txt'

    def setup(self):
        return (f"mkdir -p /root/algo && rm -f {self.path} {self.ex_path} && "
                f"echo {_b64(self.starter)} | base64 -d > {self.path} && "
                f"echo {_b64(self.example)} | base64 -d > {self.ex_path}")

    def _check(self, mode):
        cfg = dict(name=self.name, code=self.code, example=self.example, limit=self.limit, big_limit=self.big_limit)
        h = HARNESS.replace('__CFG__', _b64(json.dumps(cfg)))
        return (f'D=$(mktemp -d) && echo {_b64(h)} | base64 -d > "$D/h.py" && python3 "$D/h.py" {mode}; '
                f'rc=$?; rm -rf "$D"; exit $rc')

    def checks(self, chk, big_label=None):
        out = [chk('예시 입력에서 맞는 답을 낸다', self._check('example')),
               chk('숨은 입력(빈 입력·경계 포함)에서 모두 맞는 답을 낸다', self._check('hidden'))]
        if self.big_limit:
            out.append(chk(big_label or f'큰 입력을 {self.big_limit}초 안에 끝낸다', self._check('big')))
        return out


# ---- 코드 편집기 문제 (docs/specs/spec_code_editor_quests.md) ----
# 화면은 터미널 대신 편집기로 푼다. 문제 글에는 파일 경로·명령을 쓰지 않고, 입력·출력 예시는 기준 풀이로 만든다.
import re as _re

_BAD = ('/root', 'python3 ', '.py`', 'cat >', '_example.txt')


def _expected(L):
    ns = {}
    exec(L.code, ns)
    return ns['solve'](L.example).rstrip('\n')


def editor(L):
    return dict(file=L.path, stdin=L.example, expected=_expected(L), starter=L.starter)


def _split_example(paras):
    """'예시 입력…의 답은 …' 문단(과 뒤따르는 코드 블록)을 빼고, 괄호 속 설명을 예시 풀이로 돌려준다."""
    out, why, i = [], [], 0
    while i < len(paras):
        p = paras[i]
        if p.startswith('예시 입력'):
            m = _re.search(r'입니다\((.*)\)\.(.*)$', p, _re.S)
            if m:
                why.append((m.group(1) + ('. ' + m.group(2).strip() if m.group(2).strip() else '')).strip())
            i += 1
            if i < len(paras) and paras[i].startswith('```'):
                i += 1
                # 코드 블록 바로 뒤의 설명 문단 (예: "`/login` 은 … 입니다.")
                if i < len(paras) and not paras[i].startswith(('-', '```', '예')) and '입니다' in paras[i] and len(paras[i]) < 200:
                    why.append(paras[i]); i += 1
            continue
        out.append(p)
        i += 1
    return out, why


def quest_text(L, desc, subject=None):
    paras = [p for p in desc.split('\n\n') if '/root/algo' not in p]
    pre = f'`{L.name}.py` '
    if paras[0].startswith(pre + '의 입력'):
        paras[0] = paras[0][len(pre + '의 '):]
    elif paras[0].startswith(pre + '는 '):
        paras[0] = (subject or '이 프로그램은 ') + paras[0][len(pre + '는 '):]
    body, why = _split_example(paras)
    ex_in = L.example if L.example.endswith('\n') else L.example + '\n'
    text = '\n\n'.join(body)
    text += f'\n\n**입력 예시**\n\n```\n{ex_in}```\n\n**출력 예시**\n\n```\n{_expected(L)}\n```'
    if why:
        text += '\n\n**예시 풀이** ' + ' '.join(why)
    big = f', **큰 입력({L.big_limit}초 안에)**' if L.big_limit else ''
    text += f'\n\n채점은 위 예시, 숨은 입력 여러 개(빈 입력·경계 포함){big}으로 합니다.'
    return text


def code_only(sol):
    """풀이 탭용: 'cat > 파일 <<EOF … EOF' + 실행 명령 + '# 설명' 에서 코드와 설명 주석만 남긴다."""
    m = _re.match(r"cat > (\S+) <<'EOF'\n(.*?)\nEOF\n(.*)$", sol, _re.S)
    assert m, '풀이가 cat > 파일 <<\'EOF\' 꼴이 아니다'
    rest = [x for x in m.group(3).split('\n') if x.strip() and not x.startswith('python3 ')]
    assert all(x.startswith('#') for x in rest), rest
    return m.group(2) + ('\n\n' + '\n'.join(rest) if rest else '')


def quest(b, chk, L, title, desc, hint, sol, subject=None):
    """편집기 문제 하나를 세트에 넣는다. sol 은 지금처럼 파일을 쓰는 셸 명령(verify:quests 가 돌린다), 화면의 풀이는 코드만."""
    text = quest_text(L, desc, subject)
    for s in (text, hint):
        bad = [w for w in _BAD if w in s]
        assert not bad, f'{L.name}: 문제 글·힌트에 파일 경로·명령이 있다 {bad}'
    b.nt(title, text, hint, code_only(sol), L.setup(), L.checks(chk))
    b.Q[-1]['verify'] = sol
    b.Q[-1]['editor'] = editor(L)
