# 알고리즘 분야 2차(단원 200~220, 세트 1316~1336 이론·1750~1770 실습)의 공통 도구 (docs/specs/spec_algorithm_category.md "2차 단원").
# 코드 실습은 algo_lab.Lab 그대로 채점한다. 다른 점은 기준 풀이를 따로 쓰지 않는 것이다:
#  - solve(inp) 는 풀이 탭의 코드(sol)를 그대로 돌린 결과다.
#  - 대신 문제마다 접근이 다른 느린 풀이(brute)를 두고 scripts/content-gen/check_algo_kit.py 로 모든 숨은 입력에서 답이 같은지,
#    큰 입력에서 느린 풀이가 한도를 크게 넘는지 확인한다. brute 는 마이그레이션·채점 명령에 들어가지 않는다.
import json
from algo_lab import Lab, quest

_WRAP = r'''
import io, sys, json, random
_SOL = compile(json.loads(%s), 'ref', 'exec')
def solve(inp):
    si, so = sys.stdin, sys.stdout
    sys.stdin, sys.stdout = io.StringIO(inp), io.StringIO()
    try:
        exec(_SOL, {'__name__': '__main__'})
        return sys.stdout.getvalue()
    finally:
        sys.stdin, sys.stdout = si, so
'''
LABS = {}  # 이름 -> (Lab, sol, brute). check_algo_kit.py 가 읽는다
STARTER = 'import sys\n\ndata = sys.stdin.read().split()\n# 여기에 풀이를 쓰세요\n'


def lab(b, chk, name, title, desc, hint, sol, note, example, gen, brute, why=None, starter=STARTER, big_limit=3):
    """gen: cases()->[입력], big()->입력 을 정의한 python3 원본(random·json 은 이미 있다). 빈 입력은 저절로 더해진다.
    sol·brute: 표준 입력을 읽는 프로그램 전체. 빈 입력이면 아무것도 출력하지 않아야 한다. note: 풀이 뒤 설명 줄들."""
    sol, brute = sol.strip('\n'), brute.strip('\n')
    code = _WRAP % repr(json.dumps(sol)) + gen + "\n_cases = cases\ndef cases():\n    return [''] + _cases()\n"
    L = Lab(name, code, example, starter=starter, big_limit=big_limit)
    text = desc.strip() + '\n\n입력이 비어 있으면 아무것도 출력하지 않습니다.'
    if why:
        text += f'\n\n예시 입력의 풀이입니다({why}).'
    cmd = f"cat > {L.path} <<'EOF'\n{sol}\nEOF\npython3 {L.path} < {L.ex_path}\n\n" + '\n'.join('# ' + x for x in note.strip().split('\n'))
    quest(b, chk, L, title, text, hint, cmd)
    assert name not in LABS, name
    LABS[name] = (L, sol, brute)


def steps(b, title, desc, hint, right, expl, seed=0):
    """순서 문제: right 를 정답 순서로 적으면 섞어서 넣는다."""
    import random
    r, n = random.Random(b.sid * 100 + seed), len(right)
    perm = list(range(n))
    while any(perm[i] == i for i in range(n)):  # 제자리에 남는 카드가 없게
        r.shuffle(perm)
    b.order(title, desc, hint, [right[i] for i in perm], [perm.index(i) for i in range(n)], expl)
