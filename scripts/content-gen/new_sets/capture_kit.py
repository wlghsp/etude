# 현장 출력 사본을 읽고 고치는 실습(세트 1850~1855)의 공통 도구.
#  - setup·채점 스크립트는 python3 로 쓰고 base64 로 품는다. 기대값은 /var/tmp/.lab_* 에 둔다(다른 세트와 같은 위협 모델).
#  - 채점 명령은 sh(dash)에서 돈다.
import base64, textwrap

_PRE = r'''import json, os, random, shutil, sys, glob
os.umask(0o022)
r = random.Random()
for p in glob.glob('/var/tmp/.lab_*'): os.remove(p)
def put(path, text, mode=0o644):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    open(path, 'w').write(text); os.chmod(path, mode)
def ans(name, v): put('/var/tmp/.lab_' + name, v if isinstance(v, str) else json.dumps(v, ensure_ascii=False))
def fresh(*ps):
    for p in ps:
        shutil.rmtree(p) if os.path.isdir(p) else os.path.exists(p) and os.remove(p)
'''


def _run(src, arg=''):
    return f"echo {base64.b64encode(src.encode()).decode()} | base64 -d | python3 -{arg}"


def setup(src):
    """setup 스크립트. put(경로, 내용)·ans(이름, 값)·fresh(지울 경로…)·r(난수)를 쓸 수 있다."""
    return _run(_PRE + textwrap.dedent(src))


def check(src):
    """채점 스크립트. 마지막에 ok(조건) 을 부른다. want(이름) 은 기대값(JSON), lines(파일) 은 빈 줄을 빼고 공백을 줄인 줄 목록."""
    pre = r'''import json, os, re, sys
def want(n): return json.load(open('/var/tmp/.lab_' + n))
def lines(p):
    try: return [' '.join(x.split()) for x in open(p, errors='replace') if x.strip()]
    except OSError: return []
def ok(v): sys.exit(0 if v else 1)
'''
    return _run(pre + textwrap.dedent(src))


def same_lines(path, name, ordered=False):
    s = '' if ordered else 'sorted'
    return check(f"w, g = {s}(want({name!r})), {s}(lines({path!r})); ok(w and w == g)")
