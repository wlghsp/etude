# 알고리즘 분야의 함수 문제 (docs/specs/spec_code_editor_quests.md). 학습자는 class Solution 의 메서드 하나만 쓰고 값을 return 한다.
# 세트 원본에는 `def solution(인자):` 로 짧게 적는다. 화면·채점에 쓰는 리트코드 모양(class, 메서드 이름, 타입 힌트)은 여기서 만든다(Fn.leet).
# 입력 만들기·호출·비교는 모두 여기의 채점 하네스(HARNESS)가 한다. "코드 실행"(run)과 "제출"(grade)이 같은 하네스를 쓴다.
#  - 하네스와 숨은 테스트는 mktemp -d(700) 폴더에만 풀고 끝나면 지운다. 학습자 코드는 사본을 nobody 로, 시간 한도를 걸어 돌린다.
#  - 기준 답은 풀이 탭의 코드(sol)다. 접근이 다른 느린 풀이(brute)와 같은지는 scripts/content-gen/check_algo_fn.py 가 본다.
import ast, base64, gzip, json, re
from gen_pilot_sets import chk

LIMIT, BIG_LIMIT = 2, 3   # 테스트 하나의 시간(초). 큰 입력은 BIG_LIMIT

# 숨은 테스트의 원본(gen)은 글로 된 입력을 만들고, read 식이 그것을 메서드의 인자로 바꾼다
_READ = r'''
import json, random
def _args(s):
    if not s.strip(): return None
    t = s.split(); L = s.rstrip('\n').split('\n')
    I = lambda xs: [int(x) for x in xs]
    a = eval(READ, dict(globals(), s=s, t=t, L=L, I=I))
    return None if a is None else list(a)
'''

# 리트코드처럼 학습자가 import 없이 쓰는 이름들 (List, defaultdict, heappush, inf …). 끝의 두 줄은 덮인 이름을 되돌린다(math 의 pow, 함수 bisect)
PRELUDE = '''import typing, collections, heapq, bisect, math, itertools, functools, operator, random, re, string
from typing import *
from collections import *
from heapq import *
from bisect import *
from math import *
from itertools import *
from functools import *
from builtins import *
import bisect
'''

DRIVER = r'''import sys, json, os, time, linecache, traceback, collections, bisect, heapq, math, itertools, functools
res = os.fdopen(int(sys.argv[1]), 'w')
src = open('sol.py', encoding='utf-8').read()
name = 'solution.py'
linecache.cache[name] = (len(src), None, src.splitlines(True), name)
def done(**k):
    sys.stdout.flush(); res.write(json.dumps(k)); res.flush(); os._exit(0)
def fail(e):
    if isinstance(e, IndentationError) and 'after function definition' in str(e.msg):
        n = str(e.msg).rsplit(' ', 1)[-1]
        done(why='error', err=n + '번째 줄의 함수 안쪽이 비어 있어요. 그 아래에 들여 써서 코드를 쓰고, 답은 return 으로 돌려주세요.')
    tb = e.__traceback__
    while tb and tb.tb_frame.f_code.co_filename != name: tb = tb.tb_next
    ls = traceback.format_exception(type(e), e, tb)
    done(why='error', err=''.join(ls if len(ls) < 9 else ls[:4] + ['  ...\n'] + ls[-3:])[-2000:])
method, args = json.load(sys.stdin)
g = {'__name__': 'solution'}
exec(__PRELUDE__, g)
try:
    exec(compile(src, name, 'exec'), g)
except BaseException as e:
    fail(e)
S = g.get('Solution')
if not callable(getattr(S, method, None)):
    done(why='missing')
try:
    f = getattr(S(), method)
    t = time.perf_counter()
    r = f(*args)
except BaseException as e:
    fail(e)
ms = (time.perf_counter() - t) * 1000
try:
    if isinstance(r, collections.deque): r = list(r)
    json.dumps(r)
except (TypeError, ValueError, RecursionError):
    done(why='type', err='반환한 값의 형식(%s)을 비교할 수 없어요. 숫자, 문자열, 리스트로 반환하세요.' % type(r).__name__)
done(got=r, rep=repr(r)[:2000], ms=ms)
'''.replace('__PRELUDE__', repr(PRELUDE))

HARNESS = r'''import os, sys, shutil, subprocess, tempfile, json, copy, resource, signal, time
CFG = json.loads(__CFG__)
SOL, mode = CFG['file'], sys.argv[1]
T0 = time.time()
def pretty(v):
    s = repr(v)
    if len(s) <= 70 or not isinstance(v, list): return s
    return '[\n' + ''.join('  ' + repr(x) + ',\n' for x in v) + ']'
def same(a, b):
    if isinstance(a, bool) or isinstance(b, bool): return type(a) == type(b) and a == b
    if isinstance(a, float) or isinstance(b, float):
        return isinstance(a, (int, float)) and isinstance(b, (int, float)) and abs(a - b) <= 1e-6 * max(1, abs(a), abs(b))
    if isinstance(a, list): return isinstance(b, list) and len(a) == len(b) and all(map(same, a, b))
    if isinstance(a, dict): return isinstance(b, dict) and a.keys() == b.keys() and all(same(a[k], b[k]) for k in a)
    return type(a) == type(b) and a == b
def limits():
    resource.setrlimit(resource.RLIMIT_FSIZE, (32 << 20, 32 << 20))
def text(f, n):
    f.seek(0); return f.read(n).decode('utf-8', 'replace')
def call(args, limit):
    """학습자 코드 한 번. {ok 는 아직 없음} got·rep·ms 또는 why·err, 그리고 out(print 로 찍은 글)"""
    with tempfile.TemporaryFile() as out, tempfile.TemporaryFile() as err, tempfile.TemporaryFile() as res:
        p = subprocess.Popen(['setpriv', '--reuid=65534', '--regid=65534', '--clear-groups', '--', 'python3', '-I', 'drv.py', str(res.fileno())],
                             stdin=subprocess.PIPE, stdout=out, stderr=err, pass_fds=[res.fileno()], cwd=R, start_new_session=True, preexec_fn=limits,
                             env={'PATH': '/usr/bin:/bin', 'LANG': 'C.UTF-8', 'HOME': R})
        try:
            p.communicate(json.dumps([CFG['method'], args]).encode(), timeout=limit)
            r = None
        except subprocess.TimeoutExpired:
            r = dict(why='timeout', limit=limit)
        try: os.killpg(p.pid, signal.SIGKILL)   # 학습자 코드가 남긴 자식까지
        except OSError: pass
        p.wait()
        if r is None:
            try: r = json.loads(text(res, 64 << 20))
            except ValueError: r = dict(why='error', err='메모리를 너무 많이 써서 멈췄어요.' if p.returncode in (-9, 137) else (text(err, 2000) or '실행이 도중에 끝났어요.'))
        r['out'] = text(out, 5000)
        return r
def test(group, args, want, limit):
    r = call(args, limit)
    if 'why' not in r:
        # 기준 답도 JSON 으로 한 번 바꿔 모양(튜플·리스트)을 맞춘다
        r['ok'] = same(json.loads(json.dumps(want)), r.pop('got'))
        if not r['ok']: r['why'] = 'wrong'
    else:
        r['ok'] = False
    r['group'] = group
    if 'ms' in r: r['ms'] = round(r['ms'], 2)
    return r
def reveal(r, args, want):
    """틀린 숨은 테스트의 입력과 답을 붙인다. 길면 붙이지 않는다"""
    i, w = [[n, pretty(a)] for n, a in zip(CFG['params'], args)], pretty(want)
    if sum(len(x) for _, x in i) + len(w) <= 800: r.update(input=i, want=w)
R = tempfile.mkdtemp(dir='/var/tmp')
tests = []
try:
    os.chmod(R, 0o755)
    if os.path.isfile(SOL): shutil.copy(SOL, R + '/sol.py')
    else: open(R + '/sol.py', 'w').close()
    open(R + '/drv.py', 'w').write(CFG['driver'])
    os.chmod(R + '/sol.py', 0o644); os.chmod(R + '/drv.py', 0o644)
    if mode == 'run':
        for a, w in CFG['examples']: tests.append(test('예시', a, w, CFG['limit']))
    else:
        ns, ref = {'READ': CFG['read']}, {'__name__': 'solution'}
        exec(CFG['gen'], ns); exec(CFG['prelude'] + CFG['sol'], ref)
        plan = [('예시', a, CFG['limit']) for a, _ in CFG['examples']]
        plan += [('숨은', a, CFG['limit']) for a in map(ns['_args'], ns['cases']()) if a is not None]
        if CFG['big_limit']: plan.append(('큰 입력', None, CFG['big_limit']))
        shown, stop = False, False
        for g, a, lim in plan:
            if stop or time.time() - T0 > CFG['budget']:   # 서버 한도(15초) 안에 끝낸다. 시간을 넘긴 뒤의 테스트는 돌리지 않는다
                tests.append(dict(group=g, ok=False, why='skipped')); continue
            if a is None: a = ns['_args'](ns['big']())
            want = getattr(ref['Solution'](), CFG['method'])(*copy.deepcopy(a))
            r = test(g, a, want, lim)
            if not r['ok'] and not shown:   # 처음 틀린 테스트만 입력과 답을 보여 준다
                shown = True
                reveal(r, a, want)
            else:
                for k in ('rep', 'out'): r.pop(k, None)
            stop = r.get('why') in ('timeout', 'missing')
            tests.append(r)
finally:
    shutil.rmtree(R, ignore_errors=True)
print(json.dumps({'tests': tests}, ensure_ascii=False))
sys.exit(0 if tests and all(t['ok'] for t in tests) else 1)
'''


def _pack(s):
    return base64.b64encode(gzip.compress(s.encode(), 9, mtime=0)).decode()


FNS = {}  # 이름 -> Fn. check_algo_fn.py 가 읽는다


class Fn:
    def __init__(self, name, params, examples, sol, gen, read, brute, show, big):
        self.name, self.params, self.brute, self.show = name, params, brute, show
        self.method = re.sub(r'_(\w)', lambda m: m.group(1).upper(), name)
        self.gen, self.read, self.big = _READ + gen, read, big
        self.path = f'/root/algo/{name}.py'
        ns = {'READ': read}
        exec(self.gen, ns)
        self.ns = ns
        ref = {'__name__': 'solution'}
        exec(PRELUDE + sol, ref)
        plain = lambda v: json.loads(json.dumps(v))   # 채점과 같은 모양(튜플 없음)
        self.examples = [(list(a), plain(ref['solution'](*plain(a)))) for a in examples]
        # 타입 힌트는 예시와 숨은 테스트에 실제로 나온 값으로 정한다
        seen = [a for a in map(ns['_args'], ns['cases']()) if a is not None]
        ins = [a for a, _ in self.examples] + [plain(a) for a in seen]
        outs = [w for _, w in self.examples] + [plain(ref['solution'](*plain(a))) for a in seen]
        self.head = 'self, ' + ', '.join(f'{p}: {_hint([a[i] for a in ins])}' for i, p in enumerate(params))
        self.ret = _hint(outs)
        self.sol = self.leet(sol)

    def leet(self, code):
        """`def solution(인자):` 로 쓴 코드를 class Solution 의 메서드로 바꾼다. 그 앞뒤의 import·상수·도우미 함수는 그대로 둔다"""
        d = [x for x in ast.parse(code).body if isinstance(x, ast.FunctionDef) and x.name == 'solution']
        assert len(d) == 1, f'{self.name}: solution 함수가 하나여야 한다'
        d, ls = d[0], code.strip('\n').split('\n')
        off = len(code) - len(code.lstrip('\n'))
        i, j = d.lineno - 1 - off, d.end_lineno - off
        while j < len(ls) and (not ls[j].strip() or ls[j].startswith(' ')): j += 1   # 끝에 붙은 주석까지
        outside = '\n'.join(ls[:i] + ls[j:])
        assert 'solution(' not in outside, f'{self.name}: solution 을 밖에서 부른다'
        head, n = re.subn(r'^def solution\(.*?\)\s*:', f'def {self.method}({self.head}) -> {self.ret}:', ls[i])
        assert n, f'{self.name}: def solution(…): 은 한 줄로 쓴다'
        body = [head] + [re.sub(r'\bsolution\(', f'self.{self.method}(', x) for x in ls[i + 1:j]]
        out = '\n'.join(ls[:i] + ['class Solution:'] + [('    ' + x) if x.strip() else x for x in body] + ls[j:]).rstrip() + '\n'
        compile(out, self.name, 'exec')
        return out

    def call(self, args):
        ref = {'__name__': 'solution'}
        exec(PRELUDE + self.sol, ref)
        # 인자를 JSON 으로 한 번 바꿔 채점과 같은 모양(튜플 없음)으로 부른다
        return json.loads(json.dumps(getattr(ref['Solution'](), self.method)(*json.loads(json.dumps(args)))))

    def cmd(self, mode):
        cfg = dict(file=self.path, method=self.method, params=self.params, driver=DRIVER, examples=self.examples, limit=LIMIT)
        if mode == 'grade':
            cfg.update(gen=self.gen, read=self.read, prelude=PRELUDE, sol=self.sol, big_limit=BIG_LIMIT if self.big else None, budget=10)
        h = HARNESS.replace('__CFG__', repr(json.dumps(cfg, ensure_ascii=False)))
        return (f'D=$(mktemp -d) && echo {_pack(h)} | base64 -d | gzip -dc > "$D/h.py" && python3 -I "$D/h.py" {mode}; '
                f'rc=$?; rm -rf "$D"; exit $rc')


def _hint(vals):
    """값들의 타입 힌트. 리스트는 안쪽까지, 모양이 섞여 있으면 거기서 멈춘다: List[List[int]], List[List[str | int]], List[List]"""
    kinds = {type(v) for v in vals}
    if kinds == {list}:
        inner = [x for v in vals for x in v]
        h = _hint(inner) if inner else ''
        return f'List[{h}]' if h else 'List'
    if kinds & {list, dict} and len(kinds - {type(None)}) > 1:
        return ''
    if {int, float} <= kinds:
        kinds -= {int}
    names = [n for t, n in ((str, 'str'), (int, 'int'), (float, 'float'), (bool, 'bool'), (dict, 'dict')) if t in kinds]
    if list in kinds:
        names.append(_hint([v for v in vals if v is not None]))
    h = ' | '.join(names)
    return (f'Optional[{h}]' if h else 'None') if type(None) in kinds else h


def pretty(v):
    s = repr(v)
    if len(s) <= 70 or not isinstance(v, list):
        return s
    return '[\n' + ''.join('  ' + repr(x) + ',\n' for x in v) + ']'


def _split(sol):
    """sol 의 `#< 안내 | 처음 놓아 둘 줄` … `#>` 표시로 (풀이, 그 자리만 비운 뼈대)를 만든다. 표시가 없으면 뼈대는 None."""
    full, start, inside = [], [], False
    for x in sol.strip('\n').split('\n'):
        t = x.strip()
        if t.startswith('#< '):
            pad, (say, _, keep) = x[:len(x) - len(x.lstrip())], t[3:].partition(' | ')
            start += [pad + '# 여기를 채우세요: ' + say] + ([pad + keep] if keep else [])
            inside = True
        elif t == '#>':
            inside = False
        else:
            full.append(x)
            if not inside:
                start.append(x)
    assert not inside, sol[:80]
    return '\n'.join(full), None if start == full else '\n'.join(start) + '\n'


# 함수 문제의 글에 남아 있으면 안 되는 말 (입출력·파일은 채점이 맡는다)
_BAD = ('/root', 'python3 ', '.py`', 'cat >', 'stdin', '표준 입력', '표준 출력', '출력하세요', '출력합니다', '입력 첫 줄', '첫 줄은 `')


def fn(b, name, title, params, desc, limits, examples, why, hint, sol, note, gen, read, brute, show='str(r)', big=True, start=None, buggy=False):
    """함수 문제 하나를 세트에 넣는다.
    params: 'logs, k' / desc: 상황과 구할 것 / limits: 제약 조건 줄들 / examples: 인자 튜플 2개 이상 / why: 예시마다의 풀이 설명
    sol: solution 함수를 정의한 코드(풀이 탭이자 기준 답) / note: 풀이 뒤 설명 줄들
    gen: cases()->[글], big()->글 / read: 글을 인자 튜플로 바꾸는 식(s 글, t 낱말, L 줄, I 정수로) / brute: 글을 받아 답을 찍는 느린 풀이
    show: 값 r(인자 a)을 brute 의 출력 글로 바꾸는 식 (점검에만 쓴다)
    start: 처음 놓아 둘 코드. 느리지만 맞는 코드를 주고 고치게 하는 문제에서만 쓴다(없으면 sol 의 표시 또는 빈 메서드)
    buggy: start 가 느린 코드가 아니라 틀린 코드다. 점검에서 처음 코드가 통과하면 안 된다"""
    ps = [p.strip() for p in params.split(',')]
    assert len(examples) >= 2 and len(why) == len(examples), f'{name}: 예시와 설명은 2개 이상이고 수가 같아야 한다'
    clean, starter = _split(sol)
    F = Fn(name, ps, examples, clean, gen, read, brute, show, big)
    if start:
        starter = start.strip('\n') + '\n'
    if starter is None:
        starter = f'class Solution:\n    def {F.method}({F.head}) -> {F.ret}:\n        '   # 리트코드처럼 들여쓴 빈 줄만
    else:
        starter = F.leet(starter)
    hint, note, why = (_calls(F, x) for x in (hint, note, why))
    m = re.search(r'^def solution\((.*?)\)', clean, re.M)
    assert m and [p.split('=')[0].strip() for p in m.group(1).split(',')] == ps, f'{name}: 풀이의 인자가 {params} 와 다르다'
    text = desc.strip()
    if limits.strip():
        text += '\n\n**제약 조건**\n\n' + '\n'.join('- ' + x.strip() for x in limits.strip().split('\n'))
    for s in (text, hint, *why):
        bad = [w for w in _BAD if w in s]
        assert not bad, f'{name}: 문제 글·힌트에 입출력·파일 이야기가 있다 {bad}'
    body = F.sol.rstrip() + ('\n\n' + '\n'.join('# ' + x for x in note.strip().split('\n')) if note.strip() else '')
    # 정답 명령(verify:quests)도 화면의 풀이를 그대로 쓴다. 준비는 앞 시도의 코드만 지운다
    b.nt(title, text, hint, body, f'mkdir -p /root/algo && rm -f {F.path}', [chk('모든 테스트를 통과한다', F.cmd('grade'))])
    b.Q[-1]['verify'] = f"cat > {F.path} <<'EOF'\n{F.sol}EOF"
    b.Q[-1]['editor'] = dict(
        file=F.path, starter=starter, run=F.cmd('run'),
        examples=[dict(input=[[p, pretty(v)] for p, v in zip(ps, a)], output=pretty(w), why=y.strip()) for (a, w), y in zip(F.examples, why)])
    F.slow_start = bool(start) and not buggy
    assert name not in FNS, name
    FNS[name] = F


def jfn(b, name, title, params, desc, limits, examples, why, hint, sol, note, tests, brute, big=None, start=None, buggy=False):
    """fn 과 같되 숨은 테스트와 느린 풀이를 글이 아니라 인자로 바로 적는다.
    tests: args(r) -> [인자 튜플] (r 은 시드를 고정한 Random) / big: big_args(r) -> 인자 튜플 / brute: slow(인자) -> 답"""
    fn(b, name, title, params, desc, limits, examples, why, hint, sol, note,
       gen=tests.strip('\n') + '\n' + (big or '').strip('\n') + """
def cases(): return [json.dumps(a) for a in args(random.Random(1))]
def big(): return json.dumps(big_args(random.Random(2)))
""",
       read='json.loads(s)', show='json.dumps(r)', big=bool(big), start=start, buggy=buggy,
       brute='import sys, json\nsys.setrecursionlimit(10 ** 6)\n' + brute.strip('\n') + '\nprint(json.dumps(slow(*json.loads(sys.stdin.read()))))\n')


def _calls(F, x):
    """힌트·설명에서 `solution(…)` 을 부르는 대목을 메서드 부르기로 바꾼다"""
    if isinstance(x, str):
        return re.sub(r'\bsolution\(', f'self.{F.method}(', x)
    return [_calls(F, y) for y in x]


def steps(b, title, desc, hint, right, expl, seed=0):
    """순서 문제: right 를 정답 순서로 적으면 섞어서 넣는다."""
    import random
    r, n = random.Random(b.sid * 100 + seed), len(right)
    perm = list(range(n))
    while any(perm[i] == i for i in range(n)):  # 제자리에 남는 카드가 없게
        r.shuffle(perm)
    b.order(title, desc, hint, [right[i] for i in perm], [perm.index(i) for i in range(n)], expl)
