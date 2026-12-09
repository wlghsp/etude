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
