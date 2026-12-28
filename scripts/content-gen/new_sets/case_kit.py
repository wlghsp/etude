"""테스트 쓰기 실습의 공통 도구 (세트 1848). 학습자는 /root/tests/<이름>.py 의 cases 에 [입력…, 기대하는 답] 을 적는다.

맞는 코드 하나와 틀린 코드 여럿에 그 테스트를 돌려, 맞는 코드는 모두 통과하고 틀린 코드는 저마다 하나 이상에서 틀려야 한다.
틀린 코드는 학습자에게 보이지 않게 묶어 두고 "몇 개를 잡았나" 만 알려 준다. cases 는 값으로만 읽어(ast) 학습자 코드를 실행하지 않는다.
"""
import base64, gzip, json, textwrap
from capture_kit import setup
from gen_pilot_sets import chk

JUDGE = r'''
import ast, copy, json, sys
CFG = json.loads(__CFG__)
def load(path):
    try: tree = ast.parse(open(path, encoding='utf-8').read())
    except SyntaxError as e: sys.exit('%s번째 줄의 문법이 맞지 않아요. 괄호와 쉼표를 확인하세요.' % e.lineno)
    except OSError: sys.exit('파일이 없어요: ' + path)
    v = next((n.value for n in tree.body if isinstance(n, ast.Assign) and getattr(n.targets[0], 'id', '') == 'cases'), None)
    if v is None: sys.exit('cases = [ … ] 가 없어요.')
    try: cases = ast.literal_eval(v)
    except ValueError: sys.exit('cases 에는 숫자, 글자열, True/False, None, 리스트만 적을 수 있어요.')
    n = CFG['args']
    for i, c in enumerate(cases if isinstance(cases, list) else [0], 1):
        if not isinstance(c, (list, tuple)) or len(c) != n + 1: sys.exit('%d번 테스트의 모양이 달라요. [%s, 기대하는 답] 으로 적으세요.' % (i, CFG['shape']))
    return [list(c) for c in cases]
def out(src, args):
    g = {}
    exec(src, g)
    try: return g['f'](*copy.deepcopy(args))
    except Exception as e: return 'error ' + type(e).__name__
def same(a, b): return type(a) == type(b) and a == b
def judge(path):
    cases = load(path)
    for i, c in enumerate(cases, 1):
        try: ok = CFG['legal'] == '' or eval(CFG['legal'], {}, dict(zip(CFG['names'], c)))
        except Exception: ok = False
        if not ok: sys.exit('%d번 테스트의 입력이 문제의 조건에 맞지 않아요. 목록은 [ ] 로, 수는 정수로 적었는지도 보세요.' % i)
    wrong = [i for i, c in enumerate(cases, 1) if not same(out(CFG['right'], c[:-1]), c[-1])]
    alive = sum(all(same(out(m, c[:-1]), c[-1]) for c in cases) for m in CFG['mutants'])
    return cases, wrong, len(CFG['mutants']) - alive
'''
RUN = r'''
cases, wrong, caught = judge(CFG['path'])
print('테스트 %d개 (많아야 %d개)' % (len(cases), CFG['most']))
if wrong: print('기대하는 답이 규칙과 다른 테스트: ' + ', '.join('%d번' % i for i in wrong) + '. 규칙을 다시 읽고 답을 고치세요.')
else: print('기대하는 답은 모두 규칙과 맞습니다.')
print('숨은 틀린 코드 %d개 가운데 %d개를 잡았습니다.' % (len(CFG['mutants']), caught))
'''


def lab(b, name, title, desc, hint, right, mutants, starter, cases, most, args, shape, names, legal, screen):
    """right·mutants 는 `def f(…)` 를 정의한 글. cases 는 검증용 정답(파이썬 값 목록의 글), screen 은 화면 풀이."""
    path = f'/root/tests/{name}.py'
    cfg = json.dumps(dict(path=path, right=textwrap.dedent(right), mutants=[textwrap.dedent(m) for m in mutants], most=most, args=args, shape=shape, names=names, legal=legal), ensure_ascii=False)
    core = JUDGE.replace('__CFG__', repr(cfg))
    pack = lambda s: base64.b64encode(gzip.compress(s.encode(), 9, mtime=0)).decode()
    tool = f"import base64, gzip\nexec(gzip.decompress(base64.b64decode('{pack(core + RUN)}')).decode())\n"
    ok = lambda label, cond: chk(label, f"echo {pack(core + chr(10) + 'cases, wrong, caught = judge(CFG[' + repr('path') + '])' + chr(10) + 'sys.exit(0 if ' + cond + ' else 1)' + chr(10))} | base64 -d | gzip -dc | python3 -I -B -")
    b.nt(title, desc, hint, f"cat > {path} <<'EOF'\n{starter.strip()}\nEOF".replace('cases = [\n]', 'cases = ' + cases.strip()),
         setup(f'fresh("/root/tests")\nput("/root/tests/run.py", {tool!r})\nput({path!r}, {starter.lstrip()!r})'),
         [ok(f'테스트가 1 ~ {most}개이고 기대하는 답이 모두 규칙과 맞다', f'1 <= len(cases) <= {most} and not wrong'),
          ok(f'숨은 틀린 코드 {len(mutants)}개를 모두 잡는다', f'not wrong and len(cases) <= {most} and caught == {len(mutants)}')])
    return screen + '\npython3 /root/tests/run.py'
