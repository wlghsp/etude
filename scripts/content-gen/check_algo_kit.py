# 알고리즘 2차 실습 점검: 풀이(sol)와 접근이 다른 느린 풀이(brute)가 모든 숨은 입력에서 같은 답을 내는지, 큰 입력 시간이 갈리는지 본다.
# 운영과 같은 환경에서 잰다: docker run --rm --cpus=1 -v "$PWD":/w -w /w etude-linux python3 scripts/content-gen/check_algo_kit.py 1750 1751
import importlib.util, os, subprocess, sys, tempfile, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
sys.path[:0] = [HERE, os.path.join(HERE, 'new_sets')]
import algo_kit
SLOW = 15  # 느린 풀이는 이 시간을 넘겨야 한다(한도 3초의 5배)
bad = 0


def run(path, inp, limit):
    t = time.time()
    try:
        p = subprocess.run(['python3', '-I', path], input=inp, capture_output=True, text=True, timeout=limit)
    except subprocess.TimeoutExpired:
        return None, limit
    return (p.stdout.split('\n') if p.returncode == 0 else 'ERR ' + p.stderr[-300:]), time.time() - t


def norm(x):
    return [l.rstrip() for l in '\n'.join(x).strip('\n').split('\n')] if isinstance(x, list) else x


for n in sys.argv[1:]:
    algo_kit.LABS.clear()
    spec = importlib.util.spec_from_file_location('s' + n, f'{HERE}/new_sets/set{n}.py')
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    for name, (L, sol, brute) in algo_kit.LABS.items():
        d = tempfile.mkdtemp()
        for f, s in (('sol', sol), ('brute', brute)):
            open(f'{d}/{f}.py', 'w').write(s + '\n')
        ns = {}
        exec(L.code, ns)
        cs, diff = [L.example] + ns['cases'](), 0
        outs = set()
        for c in cs:
            a, b_ = run(d + '/sol.py', c, 5)[0], run(d + '/brute.py', c, 20)[0]
            outs.add(str(norm(a)))
            if norm(a) != norm(b_) or norm(ns['solve'](c).split('\n')) != norm(a) or (not c and norm(a) != ['']):
                diff += 1; print('DIFF', name, repr(c[:200]), str(a)[:300], str(b_)[:300])
        if not L.big_limit:  # 첫 실습(algo_kit.first)은 큰 입력 검사가 없다. 처음 코드가 숨은 입력을 통과하면 안 된다
            open(d + '/start.py', 'w').write(L.starter)
            free = all(norm(run(d + '/start.py', c, 5)[0]) == norm(run(d + '/sol.py', c, 5)[0]) for c in cs)
            bad += bool(diff or free)
            print('BAD' if diff or free else 'OK ', n, name, f'cases {len(cs)} (서로 다른 답 {len(outs)})', '처음 코드가 통과한다' if free else '', flush=True)
            continue
        big = ns['big']()
        a, t = run(d + '/sol.py', big, 20)
        s, ts = run(d + '/brute.py', big, SLOW)
        ok = not diff and isinstance(a, list) and t < 1.2 and s is None
        bad += not ok
        print('OK ' if ok else 'BAD', n, name, f'cases {len(cs)} (서로 다른 답 {len(outs)})', f'big {len(big)}B 풀이 {t:.2f}s 느린 풀이', '시간 초과' if s is None else f'{ts:.1f}s {str(s)[:80]}', '| 큰 답', ' / '.join(a[:4])[:90] if isinstance(a, list) else a, flush=True)
sys.exit(1 if bad else 0)
