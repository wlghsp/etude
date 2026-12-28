"""시스템 설계 단원 250~256 실습의 공통 도구. 자료는 이 파일(생성 시점)에서 한 번 만들어 설치하고, 채점은 상수나 숨은 입력으로 한다."""
import base64, gzip, math, textwrap
from gen_pilot_sets import chk


def put(path, text, mode=''):
    """파일 하나를 만드는 셸 한 줄. 내용은 눌러 담아 따옴표 문제를 피한다."""
    z = base64.b64encode(gzip.compress(text.encode(), mtime=0)).decode()
    return f"mkdir -p {path.rsplit('/', 1)[0]}; echo {z} | base64 -d | gzip -d > {path}" + (f'; chmod {mode} {path}' if mode else '')


def setup(*files, clean='/srv/lab', out=()):
    return f'rm -rf {clean} {" ".join(out)}; mkdir -p {clean}; ' + '; '.join(put(*f) for f in files)


def is_(path, v):
    return f'[ "$(tr -d "[:space:]," < {path} 2>/dev/null)" = "{v}" ]'


def rank(xs, p):
    """작은 것부터 세워 p% 번째(올림)"""
    xs = sorted(xs)
    return xs[math.ceil(len(xs) * p / 100) - 1]


def py(label, src, args=''):
    """채점용 파이썬. 0 으로 끝나면 통과"""
    return chk(label, f"python3 -I -B - {args} <<'PY'\n{src.strip()}\nPY\n")


def same(script, ref, gen, label='다른 기록을 넣어도 바르게 셈한다', names=('in',)):
    """숨은 기록(gen 이 rows 또는 files={이름: 줄들} 을 만든다)을 넣어 학습자 스크립트와 기준 셈(ref 의 완성본)의 출력을 견준다"""
    from skel_sol import _parse
    full = '\n'.join(_parse(ref)[1])
    return py(label, f'''
import random, subprocess, sys, tempfile, os
r = random.Random()
{textwrap.dedent(gen).strip()}
files = globals().get('files') or {{'in': rows}}
d = tempfile.mkdtemp()
for k, v in files.items(): open(d + '/' + k, 'w').write(''.join(v))
open(d + '/ref.py', 'w').write({full!r})
def run(p):
    x = subprocess.run([sys.executable, p] + [d + '/' + n for n in {list(names)!r}], capture_output=True, text=True, timeout=8)
    return x.stdout.split() if x.returncode == 0 else None
a, b = run(d + '/ref.py'), run({script!r})
sys.exit(0 if b and a == b else 1)
''')
