# 알고리즘 함수 문제 점검 (docs/specs/spec_code_editor_quests.md). 풀이(sol)와 접근이 다른 느린 풀이(brute)가 모든 숨은 테스트에서 같은 답을 내는지,
# 처음 코드가 통과하지 않는지, 큰 입력에서 풀이는 빠르고 느린 풀이는 한도를 크게 넘는지 본다. --fast 는 느린 풀이의 큰 입력 시간을 재지 않는다.
# 운영과 같은 환경에서 잰다: docker run --rm --cpus=1 -v "$PWD":/w -w /w etude-linux python3 scripts/content-gen/check_algo_fn.py 1750 1751
import copy, importlib.util, json, os, signal, subprocess, sys, tempfile, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
sys.path[:0] = [HERE, os.path.join(HERE, 'new_sets')]
import algo_fn
FAST = '--fast' in sys.argv
SLOW = 15  # 느린 풀이는 이 시간을 넘겨야 한다(한도 3초의 5배)
bad = 0


def _late(*_): raise TimeoutError
signal.signal(signal.SIGALRM, _late)


def norm(x):
    ls = [l.rstrip() for l in x.replace('\r', '').split('\n')]
    while ls and not ls[-1]: ls.pop()
    while ls and not ls[0]: ls.pop(0)
    return ls


def brute(F, text, limit):
    """느린 풀이는 글을 읽어 답을 찍는 프로그램이거나 solve(글) 함수다"""
    src = F.brute + ('\nimport sys\nsys.stdout.write(solve(sys.stdin.read()))\n' if 'def solve(' in F.brute else '\n')
    with tempfile.NamedTemporaryFile('w', suffix='.py') as f:
        f.write(src); f.flush()
        try:
            p = subprocess.run(['python3', '-I', f.name], input=text, capture_output=True, text=True, timeout=limit)
        except subprocess.TimeoutExpired:
            return None
    return norm(p.stdout) if p.returncode == 0 else 'ERR ' + p.stderr[-300:]


def too_slow(code, method, args):
    src = 'import json, sys\na = json.load(sys.stdin)\n' + algo_fn.PRELUDE + code + f'\nSolution().{method}(*a)\n'
    try:
        subprocess.run(['python3', '-I', '-c', src], input=json.dumps(args), capture_output=True, text=True, timeout=SLOW)
    except subprocess.TimeoutExpired:
        return True
    return False


for n in [a for a in sys.argv[1:] if not a.startswith('--')]:
    algo_fn.FNS.clear()
    spec = importlib.util.spec_from_file_location('s' + n, f'{HERE}/new_sets/set{n}.py')
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    starters = {q['editor']['file']: q['editor']['starter'] for q in m.b.Q if q.get('editor')}
    for name, F in algo_fn.FNS.items():
        diff, outs, free, cases = 0, set(), True, 0
        st = {'__name__': 'solution'}
        try: exec(algo_fn.PRELUDE + starters[F.path], st)
        except IndentationError: st = {}   # 빈 메서드
        show = lambda r, a: str(eval(F.show, {'r': r, 'a': a, 'json': json}))
        for c in F.ns['cases']():
            a = F.ns['_args'](c)
            if a is None: continue
            cases += 1
            r, b = F.call(a), brute(F, c, 20)
            outs.add(json.dumps(r))
            if norm(show(r, a)) != b:
                diff += 1
                if diff < 3: print('DIFF', name, repr(c[:200]), 'args', repr(a)[:200], '\n  sol  ', norm(show(r, a))[:8], '\n  brute', b[:8] if b else b)
            if free:   # 끝나지 않는 처음 코드(고치기 문제)도 있어 2초에 끊는다
                signal.alarm(2)
                try: free = json.loads(json.dumps(getattr(st['Solution'](), F.method)(*copy.deepcopy(a)))) == r
                except Exception: free = False
                finally: signal.alarm(0)
        ok, note = not diff and cases > 0 and free == F.slow_start, ''   # 느린 코드를 고치는 문제는 처음 코드도 답은 맞는다
        if len(outs) < 3 and outs != {'true', 'false'}: note += f' 서로 다른 답이 {len(outs)}개뿐'
        if F.big:
            text = F.ns['big'](); a = F.ns['_args'](text)
            t = time.time(); F.call(a); t = time.time() - t
            ok = ok and t < 1.2
            note += f' 큰 입력 {len(text)}B 풀이 {t:.2f}s'
            # 처음 코드가 느린 문제는 그 코드로, 아니면 느린 풀이로 잰다. solve(글) 로 된 것은 답만 맞춰 보는 다른 풀이라 재지 않는다
            if not FAST and (F.slow_start or 'def solve(' not in F.brute or '시간도 잰다' in F.brute):
                slow = (too_slow(starters[F.path], F.method, a) if F.slow_start else brute(F, text, SLOW) is None)
                ok = ok and slow
                note += ' 느린 풀이 ' + ('시간 초과' if slow else '통과해 버림')
        bad += not ok
        print('OK ' if ok else 'BAD', n, name, f'테스트 {cases}', '처음 코드가 통과한다' if free and not F.slow_start else '', note, flush=True)
sys.exit(1 if bad else 0)
