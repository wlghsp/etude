import sys, os, random, textwrap; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from design_kit import *
from skel_sol import skel
# 세트 1952: 시스템 설계 단원 250(응답 시간과 부하) 실습 2. 1951 에서 식으로 본 줄을 짧은 파이썬 모형으로 직접 돌려 본다. docs/specs/spec_system_design_category.md "단원 추가 3".
# 겹침: 788(느린 의존 서비스로 앱이 멈춤)은 진짜 서버, 1670(헤지 요청)은 하지 않는다. 채점은 숨은 도착 기록으로 학습자 스크립트와 기준 셈을 견준다.
rnd = random.Random(1952)
SEED = {50: 4, 80: 194, 90: 116, 95: 94}   # 3,000건 평균이 식의 값(20·50·100·200ms)에 가까운 씨앗
def arrivals(tps, work, n=3000, seed=0):
    # 도착 간격과 처리 시간이 모두 지수 분포(M/M/1, 1951 의 식과 맞게). 처리 시간이 늘 같으면 차례대로 나눠도 한 줄 서기와 같아져 2번이 뜻을 잃는다
    q, t, out = random.Random(seed or SEED.get(tps, 7)), 0.0, []
    for _ in range(n):
        t += q.expovariate(tps / 1000); out.append(f'{t:.0f} {q.expovariate(1 / work):.1f}\n')
    return ''.join(out)
def mixed(n=6000, tps=40):
    t, out = 0.0, []
    for i in range(n):
        t += rnd.expovariate(tps / 1000); out.append(f'{t:.1f} {600 if rnd.random() < 0.03 else 10}\n')
    return ''.join(out)
def tool():
    t, out = 0.0, []
    for i in range(1000):
        ms = 4000 if i == 300 else rnd.randint(20, 40)
        start = max(t, i * 100.0)
        out.append(f'{i} {start:.0f} {ms}\n'); t = start + ms
    return ''.join(out)

LINE = '''
# 사용: python3 /srv/lab/line.py 도착기록     (도착 시각, 처리에 걸리는 시간. 단위 ms)
import sys, math
free = 0.0         # 일꾼이 비는 시각
took = []
for line in open(sys.argv[1]):
    arrive, work = map(float, line.split())
    #[ 이 요청을 시작하는 시각 start 를 정한다. 일꾼이 비어 있으면 arrive, 일하는 중이면 free 다. max() 를 쓴다
    #> 도착한 시각과 일꾼이 비는 시각 가운데 늦은 쪽에 시작한다. 이 한 줄이 "기다림" 이다
    #| start = arrive
    start = max(arrive, free)
    #]
    free = start + work
    took.append(free - arrive)
took.sort()
p99 = took[math.ceil(len(took) * 0.99) - 1]
print(f'평균 {sum(took) / len(took):.0f}ms  p99 {p99:.0f}ms')
'''
POOL = '''
# 사용: python3 /srv/lab/pool.py 도착기록     일꾼 네 개가 나눠 처리한다 (도착 시각, 처리에 걸리는 시간. 단위 ms)
import sys, math
free = [0.0] * 4   # 일꾼마다 비는 시각
took = []
for i, line in enumerate(open(sys.argv[1])):
    arrive, work = map(float, line.split())
    #[ 이 요청을 맡을 일꾼 번호 w 를 고른다. 차례대로가 아니라 가장 먼저 비는 일꾼이다. free.index(min(free)) 로 찾는다
    #> 가장 먼저 비는 일꾼에게 주면 모두 한 줄로 서서 빈 창구로 가는 것과 같다
    #| w = i % 4
    w = free.index(min(free))
    #]
    start = max(arrive, free[w])
    free[w] = start + work
    took.append(free[w] - arrive)
took.sort()
p99 = took[math.ceil(len(took) * 0.99) - 1]
print(f'평균 {sum(took) / len(took):.0f}ms  p99 {p99:.0f}ms')
'''
FIX = '''
# 사용: python3 /srv/lab/tail.py 시험기록     (번호, 실제로 보낸 시각, 걸린 시간. 단위 ms)
import sys, math
EVERY = 100        # 100ms 마다 하나씩 보내기로 했다. 0번은 0ms, 1번은 100ms, 2번은 200ms ...
took = []
for line in open(sys.argv[1]):
    i, sent, ms = map(float, line.split())
    done = sent + ms
    #[ 이 요청을 기다린 시간을 넣는다. 실제로 보낸 시각이 아니라 보내기로 했던 시각(i * EVERY)부터 끝난 시각 done 까지다
    #> 사용자는 앞 요청이 끝났는지 모르고 제때 눌렀다. 그래서 보내기로 했던 시각부터 잰다
    #| took.append(ms)
    took.append(done - i * EVERY)
    #]
took.sort()
def p(q): return took[math.ceil(len(took) * q / 100) - 1]
print(f'p50 {p(50):.0f}ms  p95 {p(95):.0f}ms  p99 {p(99):.0f}ms')
'''
SPLIT = '''
# 사용: python3 /srv/lab/split.py 도착기록     (도착 시각, 처리에 걸리는 시간. 단위 ms)
import sys, math
free = [0.0] * 2
short, long = [], []
for line in open(sys.argv[1]):
    arrive, work = map(float, line.split())
    #[ 긴 일(work > 100)은 1번 일꾼만, 짧은 일은 0번 일꾼만 맡게 mine 을 정한다
    #> 긴 일이 몇 건 겹쳐도 짧은 일을 맡는 0번 일꾼은 막히지 않는다
    #| mine = [0, 1]
    mine = [1] if work > 100 else [0]
    #]
    w = min(mine, key=lambda n: free[n])
    start = max(arrive, free[w])
    free[w] = start + work
    (long if work > 100 else short).append(free[w] - arrive)
def p99(xs): return sorted(xs)[math.ceil(len(xs) * 0.99) - 1]
print(f'짧은 일 p99 {p99(short):.0f}ms  긴 일 p99 {p99(long):.0f}ms')
'''
b = SetBuilder(1952, '줄 서기를 돌려 보는 실습: 사용률 90% 의 줄, 한 줄로 서기, 부하 시험이 숨긴 4초, 긴 일 떼어 놓기',
               '응답이 느려지는 일의 대부분은 **줄**에서 생깁니다. 줄 서기를 흉내 내는 짧은 스크립트에서 한 줄씩만 고쳐 돌려 보며, 숫자가 어떻게 뒤집히는지 눈으로 확인합니다.',
               'linux', '시스템 설계', 250, 0, '🚶',
               [{"title": "Python 자습서: 리스트", "url": "https://docs.python.org/ko/3/tutorial/datastructures.html"},
                {"title": "Google SRE Book: Handling Overload", "url": "https://sre.google/sre-book/handling-overload/"}], 1952)
b.use_case = '서버를 늘리기 전에, 줄을 서는 방법만 바꿔도 되는 문제인지 가려낼 수 있어요.'
RUN1 = 'cd /srv/lab; for t in 50 80 90 95; do echo "$t TPS: $(python3 line.py tps$t.txt)"; done'
b.nt('사용률 50, 80, 90, 95% 의 줄',
     '일꾼 하나가 한 건을 **평균 10ms** 에 처리합니다(짧은 것도 긴 것도 있음). `/srv/lab/tps50.txt`, `tps80.txt`, `tps90.txt`, `tps95.txt` 는 요청마다 `도착시각 처리시간`(ms)입니다.\n\n'
     '`/srv/lab/line.py` 는 이 기록으로 응답 시간을 셈하는데, 지금은 **줄을 서지 않는** 것처럼 셈해 트래픽과 상관없이 평균 10ms 가 나옵니다. 앞 요청이 끝나야 다음 요청을 시작하도록 고치세요.\n\n'
     '고친 뒤 네 기록을 모두 돌려 보세요. 트래픽이 90 에서 95 로 조금 늘 때 응답은 얼마나 늘어나나요?',
     '일꾼이 비는 시각은 `free` 에 있습니다. 도착한 시각보다 늦게 빈다면 그때까지 기다립니다.',
     '\n\n# 50 TPS 는 약 20ms, 90 은 약 100ms, 95 는 그 두 배쯤이다. 처리는 평균 10ms 뿐이고 나머지는 모두 기다린 시간이다.\n# 앞에서 본 식 10 ÷ (1 − 사용률)  과 거의 같다. 그리고 p99 는 평균의 네 배쯤이다\n',
     setup(*[(f'/srv/lab/tps{t}.txt', arrivals(t, 10)) for t in (50, 80, 90, 95)]),
     [same('/srv/lab/line.py', LINE, '''
t, rows = 0.0, []
for _ in range(3000):
    t += r.expovariate(0.085); rows.append(f'{t:.1f} {r.expovariate(0.1):.1f}\\n')
''')])
b.nt('줄을 따로 서지 말고 한 줄로',
     '일꾼 네 개가 한 건을 평균 40ms 에 처리합니다(짧은 것도 긴 것도 있음). `/srv/lab/in.txt` 는 85 TPS 로 들어온 요청의 `도착시각 처리시간` 입니다. 지금 `/srv/lab/pool.py` 는 요청을 일꾼 0, 1, 2, 3 에게 **차례대로** 나눠 줍니다. 그 일꾼이 바쁘면 옆 일꾼이 놀아도 기다립니다.\n\n'
     '먼저 그대로 한 번 돌려 p99 를 적어 두세요. 그다음 **가장 먼저 비는 일꾼**에게 주도록 고쳐 다시 돌려 견줘 보세요. 일꾼 수도 처리 시간도 그대로입니다.',
     '`free` 는 일꾼마다 비는 시각입니다. 가장 작은 값이 있는 자리를 찾으면 됩니다.',
     '\n\n# 일꾼 수를 늘리지 않았는데 기다림이 크게 준다. 노는 일꾼이 있는데 기다리는 요청이 없어졌기 때문이다.\n# 로드밸런서의 roundrobin 을 leastconn 으로 바꾸는 일이 이것과 닮았다\n',
     setup(('/srv/lab/in.txt', arrivals(85, 40))),
     [same('/srv/lab/pool.py', POOL, '''
t, rows = 0.0, []
for _ in range(3000):
    t += r.expovariate(0.085); rows.append(f'{t:.1f} {r.expovariate(0.025):.1f}\\n')
''')])
b.nt('부하 시험이 숨긴 4초',
     '부하 도구가 **100ms 마다 하나씩** 보내기로 하고 1,000건을 보냈습니다. 그런데 이 도구는 앞 요청의 답을 받아야 다음 것을 보냅니다. 서버가 한 번 **4초** 멈추자, 도구도 4초 동안 아무것도 보내지 않았습니다.\n\n'
     '기록 `/srv/lab/test.txt` 는 `번호 실제로보낸시각 걸린시간` 입니다. `/srv/lab/tail.py` 를 그대로 돌리면 p99 가 아주 좋게 나옵니다. 진짜 사용자였다면 그 4초 동안에도 100ms 마다 눌렀을 것입니다.\n\n'
     '**보내기로 했던 시각**부터 기다린 시간을 재도록 고치고, p99 가 어떻게 달라지는지 보세요.',
     '`번호 × 100ms` 가 보내기로 했던 시각입니다. 끝난 시각 `done` 에서 그 시각을 뺍니다.',
     '\n\n# 고치기 전 p99 는 40ms 쯤, 고친 뒤에는 3초가 넘는다. 같은 기록, 같은 서버다.\n# 멈춘 동안 보내지 못한 요청이 기록에서 사라져 느린 요청이 "한 건" 으로 보였다. 이렇게 도구가 서버의 사정에 맞춰 덜 보내는 함정을 coordinated omission 이라고 부른다.\n# 시험 도구를 고를 때는 "답이 늦어도 정한 속도로 계속 보내는가" 를 확인한다\n',
     setup(('/srv/lab/test.txt', tool())),
     [same('/srv/lab/tail.py', FIX, '''
t, rows, bad = 0.0, [], r.randint(100, 500)
for i in range(800):
    ms = r.randint(3000, 6000) if i == bad else r.randint(20, 40)
    s = max(t, i * 100.0); rows.append(f'{i} {s:.0f} {ms}\\n'); t = s + ms
''')])
b.nt('짧은 일이 긴 일 뒤에 서지 않게',
     '일꾼 두 개가 모든 요청을 함께 처리합니다. 97% 는 10ms 짜리 조회이고 3% 는 600ms 짜리 엑셀 내려받기입니다. 엑셀 두 건이 겹치면 조회는 모두 그 뒤에서 기다립니다.\n\n'
     '`/srv/lab/mix.txt` 는 `도착시각 처리시간` 입니다. `/srv/lab/split.py` 를 그대로 돌려 짧은 일의 p99 를 보고, 긴 일은 **1번 일꾼만**, 짧은 일은 **0번 일꾼만** 맡도록 고쳐 견줘 보세요. 긴 일의 p99 는 어떻게 되었나요?',
     '`mine` 은 이 요청을 맡을 수 있는 일꾼 번호의 목록입니다. `work > 100` 이면 긴 일입니다.',
     '\n\n# 짧은 일의 p99 는 뚝 떨어지고 긴 일은 오래 기다린다. 공짜가 아니라 97% 를 위해 3% 가 값을 치른 것이다.\n# 엑셀은 "다 되면 알려 드릴게요" 로 바꿀 수 있지만 조회는 그럴 수 없다. 누가 기다려도 되는지가 나누는 기준이다\n',
     setup(('/srv/lab/mix.txt', mixed())),
     [same('/srv/lab/split.py', SPLIT, '''
t, rows = 0.0, []
for i in range(4000):
    t += r.expovariate(0.04); rows.append(f'{t:.1f} {600 if i % 33 == 7 else 10}\\n')
''')])
b.choice('부하 시험은 통과했는데',
         '가상 사용자 100명이 "요청을 보내고 답을 받으면 바로 다시 보내기" 를 되풀이하는 시험을 했습니다. 서버가 느려져도 오류 하나 없이 끝났습니다. 그런데 출시한 날에는 서버가 느려지자 요청이 쌓여 무너졌습니다. 시험이 놓친 것은 무엇일까요?',
         '서버가 두 배 느려지면, 이 시험은 1초에 보내는 요청이 어떻게 되나요? 진짜 사용자들은요?',
         ['가상 사용자의 수가 모자랐다. 같은 방식으로 1,000명을 썼다면 요청이 끝없이 쌓이는 것까지 보였다', '서버가 느려지면 시험도 덜 보내, 처리보다 많이 들어오는 상황이 생기지 않았다', '사용자마다 생각하는 시간을 두지 않아 실제보다 너무 많이 보냈다', '시험 시간이 짧아 메모리가 새는 문제가 드러나지 않았다'], 1,
         '답을 받아야 다시 보내는 방식에서는 응답이 두 배 느려지면 **1초에 보내는 수가 절반**이 됩니다. 시험이 저절로 서버를 봐줍니다. 동시에 서버 안에 있는 요청은 언제나 100건을 넘지 못하니 줄이 끝없이 길어지는 일도 없습니다.\n\n'
         '진짜 사용자는 서로의 사정을 모릅니다. 서버가 느려도 새 사람이 계속 들어옵니다. 그래서 "1초에 N 건" 으로 도착을 정해 놓고 보내는 시험이 필요합니다.\n\n'
         '- 1,000명으로 늘려도 서버 안의 요청이 1,000건에서 멈출 뿐, 느려지면 덜 보내는 성질은 그대로입니다. 직원 100명만 쓰는 사내 도구라면 오히려 이 시험이 현실과 같습니다.\n- 생각하는 시간이 없다면 더 세게 보낸 것이라, 무너지지 않은 까닭이 될 수 없습니다.')
b.fill('일꾼을 나눌 때 확인할 값',
       '4번 실습처럼 긴 일에 일꾼 하나를 떼어 줬습니다. 긴 일은 1초에 1.2건, 한 건에 0.6초가 걸립니다. 이 일꾼이 감당할 수 있는지 셈하세요.',
       '일꾼 하나의 사용률은 1초에 들어오는 수 × 한 건에 걸리는 시간입니다.',
       '사용률 = 1.2 × 0.6 = {0} 이므로 {1}', ['72%', '50%', '200%', '감당한다. 다만 줄은 꽤 길다', '일꾼이 거의 논다', '줄이 끝없이 길어진다'], [0, 3],
       '1초에 0.72초어치 일이 들어오니 사용률은 **72%** 입니다. 100% 보다 작아 줄이 끝없이 길어지지는 않습니다. 하지만 72% 면 처리 0.6초에 기다림이 더 붙습니다. 긴 일이 두 배로 늘면 144% 가 되어 이 일꾼의 줄은 영영 줄지 않으니, 나눈 뒤에는 **줄마다** 사용률을 따로 지켜봐야 합니다.')
def runs(*r): return list(r)
skel(b, {1: dict(file='/srv/lab/line.py', code=LINE, runs=runs(RUN1)),
         2: dict(file='/srv/lab/pool.py', code=POOL, runs=runs('python3 /srv/lab/pool.py /srv/lab/in.txt')),
         3: dict(file='/srv/lab/tail.py', code=FIX, runs=runs('python3 /srv/lab/tail.py /srv/lab/test.txt')),
         4: dict(file='/srv/lab/split.py', code=SPLIT, runs=runs('python3 /srv/lab/split.py /srv/lab/mix.txt'))})
if __name__ == '__main__':
    if '--show' in sys.argv:  # 실제 숫자를 보고 해설을 맞춘다
        import subprocess, tempfile
        from skel_sol import _parse
        r2 = random.Random(1952); d = tempfile.mkdtemp()
        rnd.seed(1952)
        F = {f'tps{t}': arrivals(t, 10) for t in (50, 80, 90, 95)}; F['in'] = arrivals(85, 40); F['test'] = tool(); F['mix'] = mixed()
        for k, v in F.items(): open(f'{d}/{k}', 'w').write(v)
        for src, ins in ((LINE, ['tps50', 'tps80', 'tps90', 'tps95']), (POOL, ['in']), (FIX, ['test']), (SPLIT, ['mix'])):
            sk, full, _ = _parse(src)
            for i in ins:
                for nm, c in (('전', sk), ('후', full)):
                    open(d + '/x.py', 'w').write('\n'.join(c)); print(i, nm, subprocess.run([sys.executable, d + '/x.py', f'{d}/{i}'], capture_output=True, text=True).stdout.strip())
    else:
        preview(b)
