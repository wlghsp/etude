import sys, os, random, textwrap; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from design_kit import *
# 세트 1954: 시스템 설계 단원 250(응답 시간과 부하) 심화 실습. 1953 의 판단을 설정 값 하나로 바꿔 돌려 보며 확인한다. docs/specs/spec_system_design_category.md "단원 추가 3".
# 코드를 짜지 않는다. 모형은 주어지고 학습자는 설정 두 값을 고른다. 채점은 학습자의 설정만 읽어 채점 명령 안의 같은 모형으로 다시 돌린다(모형 파일을 고쳐도 소용없다).
# 겹침: 1953 은 퀴즈. 1077·830 의 DB 연결 한도, k8s HPA 설정은 다루지 않는다.
rnd = random.Random(1954)
# 하루 저녁 3시간: 20분째부터 1분에 300 씩 올라 4,000 까지, 머물다 내려간다
T = []
for m in range(180):
    base = 1000 if m < 20 else min(4000, 1000 + 300 * (m - 19)) if m < 110 else max(1000, 4000 - 100 * (m - 109))
    T.append(base)
SCALE = r'''
import math, sys
def conf(p):
    d = {}
    for line in open(p):
        k, _, v = line.split('#')[0].partition('=')
        if k.strip(): d[k.strip()] = float(v)
    return d
def simulate(c, tps):
    target, spare = c['TARGET'], int(c['SPARE'])
    want = lambda t: math.ceil(t / (100 * target / 100)) + spare     # 필요하다고 보는 대수
    on, coming, wants, short, cost = want(tps[0]), [], [], [], 0
    for m, t in enumerate(tps):
        on += sum(n for at, n in coming if at == m)                 # 4분 전에 시킨 서버가 도착
        coming = [(at, n) for at, n in coming if at > m]
        wants = (wants + [want(t)])[-10:]
        total = on + sum(n for _, n in coming)
        if want(t) > total: coming.append((m + 4, want(t) - total))
        elif max(wants) < on: on = max(wants)                       # 줄일 때는 최근 10분의 최대까지만
        if t > on * 100: short.append(m)
        cost += on
    return short, cost
'''.strip()
SCALE_MAIN = SCALE + '''

if __name__ == '__main__':
    c = conf('/srv/lab/scale.conf')
    short, cost = simulate(c, [int(x) for x in open('/srv/lab/tps.txt')])
    print(f"TARGET={c['TARGET']:.0f}% SPARE={c['SPARE']:.0f}대")
    print(f"모자란 시간: {len(short)}분" + (f" ({short[0]}분째부터)" if short else ""))
    print(f"쓴 서버: {cost / 60:.0f} 대·시간")
'''
RECOVER = r'''
import random
def conf(p):
    d = {}
    for line in open(p):
        k, _, v = line.split('#')[0].partition('=')
        if k.strip(): d[k.strip()] = int(float(v))
    return d
def simulate(c, seed=1):
    """1초 단위. 1초에 1,000건 처리, 새 요청 800건, 60~119초에는 DB 가 멈춰 처리 0. 3초 넘게 기다린 요청은 부른 쪽이 이미 떠났다"""
    r, retry, limit = random.Random(seed), c['RETRY'], c['QUEUE']
    line, later, ok = [], {}, []                                    # line: (온 시각, 몇 번째 시도, 처음 온 시각)
    for s in range(300):
        new = [(s, 0, s)] * 800 + later.pop(s, [])
        r.shuffle(new)
        failed, good = [], 0
        for q in new:
            if len(line) < limit: line.append(q)
            else: failed.append(q)                                  # 줄이 꽉 차 바로 거절
        room = 0 if 60 <= s < 120 else 1000
        done, line = line[:room], line[room:]
        for q in done:
            if s - q[0] >= 3: failed.append(q)                      # 처리는 했지만 받을 사람이 없다
            elif r.random() < 0.02: failed.append(q)                # 가끔 있는 짧은 오류
            else: good += 1
        for at, n, first in failed:
            if n < retry: later.setdefault(s + 1, []).append((s + 1, n + 1, first))
        ok.append(good)
    return ok
def judge(ok):
    back = next((s - 120 for s in range(120, 291) if all(x >= 640 for x in ok[s:s + 10])), None)
    return back, 100 * sum(ok[10:55]) / (800 * 45)                  # 돌아오기까지 걸린 초, 평소 성공률
'''.strip()
RECOVER_MAIN = RECOVER + '''

if __name__ == '__main__':
    c = conf('/srv/lab/recover.conf')
    ok = simulate(c)
    for s in range(50, 300, 10): print(f'{s:3d}초  성공 {ok[s]:4d}건  ' + '#' * (ok[s] // 25) + ('   <- DB 멈춤' if 60 <= s < 120 else ''))
    back, usual = judge(ok)
    print(f"RETRY={c['RETRY']} QUEUE={c['QUEUE']}")
    print('DB 가 돌아온 뒤 회복: ' + ('끝까지 못 함' if back is None else f'{back}초'))
    print(f'평소 성공률: {usual:.1f}%')
'''
ns = {}; exec(SCALE, ns); scale = ns['simulate']; ns2 = {}; exec(RECOVER, ns2)
MAXCOST = 7500   # 대·분. 125대·시간 (100%+12대 118, 90%+10대 124, TARGET 만 45% 면 184)
def okscale(t, s):
    a, c = scale(dict(TARGET=t, SPARE=s), T); return not a and c <= MAXCOST
SECS = [rnd.randint(3000, 4300) for _ in range(600)]
SECS[417] = 5400; SECS[418] = 5230
NEED = 21
assert max(SECS) == 5400 and -(-5400 // 400) == 14 and 14 / 2 * 3 == NEED

b = SetBuilder(1954, '용량을 정해 보는 실습: 한 구역이 빠져도 버틸 대수, 자동 확장이 늦는 4분 메우기, 스스로 돌아오는 서비스 만들기',
               '정답이 하나인 계산이 아니라 **값을 바꿔 가며 돌려 보고 고르는** 실습입니다. 코드는 짜지 않습니다. 모형이 이미 있고, 설정 두 값을 바꿔 가며 장애와 비용 사이에서 자리를 찾습니다.',
               'linux', '시스템 설계', 250, 0, '🧪',
               [{"title": "Google SRE Book: Addressing Cascading Failures", "url": "https://sre.google/sre-book/addressing-cascading-failures/"},
                {"title": "AWS Builders Library: Static stability using Availability Zones", "url": "https://aws.amazon.com/builders-library/static-stability-using-availability-zones/"}], 1954)
b.use_case = '몇 대를 둘지, 재시도를 몇 번 할지 정할 때 "이만하면 되겠지" 대신 근거가 되는 숫자를 댈 수 있어요.'
b.advanced = True

b.nt('한 구역이 통째로 빠져도 버티려면 몇 대',
     '`/srv/lab/sec.txt` 는 가장 붐빈 10분 동안 **1초마다** 들어온 요청 수입니다. 부하 시험에서 서버 한 대는 **400 TPS** 까지 약속한 p95 를 지켰습니다.\n\n'
     '서버를 **세 구역에 똑같은 수**로 나눠 둡니다. 한 구역이 통째로 빠진 순간에 가장 붐비는 1초가 와도 약속을 지키려면 모두 몇 대가 필요한가요? 가장 적은 수를 `/tmp/servers.txt` 에 숫자만 적으세요.',
     '가장 큰 값은 `sort -n /srv/lab/sec.txt | tail -1` 로 봅니다. 그 값을 **남은 두 구역**이 감당해야 합니다. 두 구역에 필요한 수를 먼저 구하고, 한 구역의 수를 정한 뒤 세 배를 합니다.',
     "sort -n /srv/lab/sec.txt | tail -1        # 5400\n# 5400 ÷ 400 = 13.5 → 14대가 남아 있어야 한다\n# 남는 것은 두 구역이므로 한 구역에 14 ÷ 2 = 7대\necho $((7 * 3)) > /tmp/servers.txt\n\n"
     "# 평소에 필요한 14대보다 7대가 많다. 이 7대가 구역 하나의 장애를 사는 값이다.\n# 구역이 빠진 뒤에 늘리려 하면 늦다. 다른 회사들도 같은 순간에 남은 구역에서 서버를 찾는다",
     setup(('/srv/lab/sec.txt', '\n'.join(map(str, SECS)) + '\n'), out=['/tmp/servers.txt']), [chk('한 구역이 빠져도 버티는 가장 적은 대수를 적었다', is_('/tmp/servers.txt', NEED))])
CONF1 = 'TARGET=80   # 서버 한 대를 최대의 몇 % 까지 쓸까 (30~100)\nSPARE=0     # 계산한 대수에 언제나 더 얹어 둘 대수 (0~30)\n'
b.nt('자동 확장이 늦는 4분을 가장 싸게 메우기',
     '서버 한 대는 100 TPS 를 처리하고, 새 서버는 시킨 지 **4분 뒤에** 도착합니다. `/srv/lab/tps.txt` 는 저녁 3시간의 1분별 트래픽인데, 20분째부터 1분에 300 TPS 씩 올라갑니다.\n\n'
     '`python3 /srv/lab/scale.py` 를 돌리면 `/srv/lab/scale.conf` 의 두 값으로 몇 분 동안 모자랐는지와 쓴 서버의 양이 나옵니다. 지금은 몇 분이나 모자랍니다.\n\n'
     f'`TARGET` 과 `SPARE` 를 고쳐 **모자란 시간 0분, 쓴 서버 {MAXCOST // 60} 대·시간 이하**를 함께 만족시키세요. 먼저 `TARGET` 만 낮춰 0분을 만들어 보고, 그때의 비용을 `SPARE` 로 만들 때와 견줘 보세요.',
     '`TARGET` 을 낮추면 하루 종일 서버가 트래픽에 비례해 늘어납니다. 오르는 4분 동안 모자라는 양은 1분에 300 TPS × 4분입니다. 그것은 몇 대인가요?',
     "cat > /srv/lab/scale.conf <<'EOF'\nTARGET=100\nSPARE=12\nEOF\npython3 /srv/lab/scale.py\n\n"
     "# 4분 동안 오르는 양은 300 × 4 = 1,200 TPS, 곧 12대다. 쓴 서버는 118대·시간이다.\n"
     "# TARGET 만으로 0분을 만들려면 45% 까지 내려야 하고 184대·시간이 든다. 트래픽이 많은 시간 내내 서버를 두 배 넘게 켜 두기 때문이다.\n"
     "# 오르는 속도가 늘 비슷하면 '몇 대 더' 가 싸고, 트래픽이 많을수록 더 가파르게 오르면 '몇 %' 가 안전하다. 실제로는 둘을 섞는다.\n"
     "# 여기서는 TARGET 100 도 통과하지만, 서버를 끝까지 쓰면 응답이 길어진다. 약속한 p95 를 지키는 TPS 를 한 대의 '100' 으로 잡았다고 본 것이다",
     setup(('/srv/lab/scale.py', SCALE_MAIN), ('/srv/lab/scale.conf', CONF1), ('/srv/lab/tps.txt', '\n'.join(map(str, T)) + '\n')),
     [py('모자란 시간이 0분이고 비용이 한도 안이다', f'''
import sys
{SCALE}
try:
    c = conf('/srv/lab/scale.conf')
    assert 30 <= c['TARGET'] <= 100 and 0 <= c['SPARE'] <= 30
    short, cost = simulate(c, {T!r})
except Exception: sys.exit(1)
sys.exit(0 if not short and cost <= {MAXCOST} else 1)
''')])
CONF2 = 'RETRY=2       # 실패하면 몇 번 더 시도할까 (0~3)\nQUEUE=8000    # 처리를 기다리는 줄에 몇 건까지 받을까 (100~20000)\n'
b.nt('DB 가 돌아왔는데 서비스가 안 돌아온다',
     '1초에 1,000건을 처리하는 서비스에 1초에 800건이 옵니다. DB 가 1분 멈췄다가 돌아옵니다. `python3 /srv/lab/recover.py` 는 그 5분을 흉내 냅니다. 설정은 `/srv/lab/recover.conf` 의 두 값이고, 부르는 쪽은 3초를 기다리면 떠납니다.\n\n'
     '그대로 돌리면 DB 가 돌아온 뒤에도 성공이 돌아오지 않습니다. 설정을 고쳐 다음을 함께 만족시키세요.\n\n- DB 가 돌아온 뒤 **30초 안에** 회복\n- 평소 성공률 **99.5% 이상** (평소에도 요청의 2% 는 짧은 오류를 만납니다)\n\n'
     '하나씩 바꿔 보세요. 재시도를 아예 끄면 무엇을 잃나요? 재시도를 그대로 두고도 회복할 수 있나요?',
     '줄 끝에 선 요청은 `QUEUE ÷ 1000` 초 뒤에 처리됩니다. 부르는 쪽이 떠나기 전에 처리되려면 줄이 얼마나 짧아야 할까요?',
     "cat > /srv/lab/recover.conf <<'EOF'\nRETRY=2\nQUEUE=2000\nEOF\npython3 /srv/lab/recover.py\n\n"
     "# 줄이 8,000 이면 줄 끝은 8초 뒤에 처리된다. 그때는 모두 떠난 뒤라 1초에 1,000건을 처리해도 성공은 0 이고, 실패했으니 재시도가 또 줄을 채운다.\n"
     "# 줄을 2,000 으로 줄이면 받은 요청은 2초 안에 처리되어 성공한다. 성공한 만큼 재시도가 줄고, 곧 800 으로 돌아온다. 늦게 답하는 것보다 빨리 거절하는 것이 회복을 만든다.\n"
     "# RETRY=0 도 회복은 하지만 평소의 짧은 오류 2% 가 그대로 손님에게 간다. 실제로는 재시도를 전체의 10% 까지만 허용하는 한도도 함께 둔다",
     setup(('/srv/lab/recover.py', RECOVER_MAIN), ('/srv/lab/recover.conf', CONF2)),
     [py('30초 안에 회복하고 평소 성공률도 지킨다', f'''
import sys
{RECOVER}
try:
    c = conf('/srv/lab/recover.conf')
    assert 0 <= c['RETRY'] <= 3 and 100 <= c['QUEUE'] <= 20000
    back, usual = judge(simulate(c))
except Exception: sys.exit(1)
sys.exit(0 if back is not None and back <= 30 and usual >= 99.5 else 1)
''')])
b.choice('모형에서 고른 값을 운영에 넣기 전에',
         '2번에서 고른 "12대 더" 를 운영에 넣으려고 합니다. 동료가 "이 숫자를 언제까지 믿어도 되나요?" 라고 묻습니다. 가장 좋은 답은 무엇일까요?',
         '12대라는 값은 어떤 두 숫자에서 나왔나요?',
         ['서버를 넉넉히 더 얹은 값이니, 트래픽이 두 배가 될 때까지는 괜찮다', '모형은 실제와 다르므로 숫자는 믿지 말고 문제가 생기면 그때 고친다', '오르는 속도나 서버가 준비되는 시간이 바뀌면 틀리므로, 둘을 지켜보다 다시 정한다', '비용 한도 안에서 가장 좋은 값을 찾은 것이니, 비용 한도가 바뀔 때만 다시 정하면 된다'], 2,
         '12대는 "**1분에 300 TPS** 씩 오르고 **4분** 뒤에 도착한다" 에서 나왔습니다. 이벤트로 1분에 600 씩 오르거나, 이미지가 커져 준비가 7분이 되면 같은 값이 모자랍니다. 숫자와 함께 **그 숫자가 기댄 조건**을 적어 두고 조건을 지켜봐야 합니다.\n\n'
         '- 전체 트래픽이 두 배가 되어도 오르는 속도가 그대로면 12대로 됩니다. 거꾸로 전체는 그대로인데 속도만 빨라지면 모자랍니다. 크기가 아니라 속도입니다.\n- 모형이 실제와 다르다는 말은 맞지만, 그래서 조건을 적어 두는 것입니다.')
b.choice('재시도를 막는 두 가지 방법',
         '재시도가 과부하를 키우지 않게 하려고 합니다. (가) 요청마다 재시도를 최대 2번으로 정한다. (나) 최근 1분에 보낸 요청 가운데 재시도가 10% 를 넘으면 더 재시도하지 않는다. 상대 서버가 **완전히 멈췄을 때**, 원래 800 TPS 이던 트래픽은 각각 얼마가 될까요?',
         '모두 실패할 때 (가)에서는 한 요청이 모두 몇 번 가나요?',
         ['(가) 2,400 TPS, (나) 약 880 TPS', '(가) 1,600 TPS, (나) 약 80 TPS', '(가) 880 TPS, (나) 2,400 TPS', '둘 다 2,400 TPS 이고 줄어드는 속도만 다르다'], 0,
         '(가)는 처음 한 번에 두 번을 더해 세 배, **2,400 TPS** 입니다. (나)는 재시도가 전체의 10% 근처에서 멈추니 800 의 약 1.1배인 **880~890 TPS** 입니다.\n\n'
         '평소처럼 실패가 1~2% 일 때는 둘 다 똑같이 잘 살려 냅니다. 차이는 **모두 실패할 때만** 드러납니다. 횟수 제한은 요청 하나를 지키고, 비율 제한은 상대 서버를 지킵니다. 둘을 함께 씁니다.')
b.fill('줄의 길이를 정하는 식',
       '3번의 서비스가 작은 서버로 옮겨 1초에 **500건**을 처리하게 되었습니다. 부르는 쪽은 여전히 3초를 기다리면 떠납니다. 처리와 전달에 1초의 여유를 남기려면 줄은 몇 건까지 받아야 할까요?',
       '줄 끝에 선 요청이 처리되기까지 걸리는 시간은 줄의 길이 ÷ 1초에 처리하는 수입니다.',
       '기다려도 되는 시간은 3 − 1 = {0}, 그동안 처리하는 수는 500 × 2 = {1}. 그보다 더 온 요청은 {2}', ['2초', '4초', '1,000건', '2,000건', '바로 거절한다', '줄 끝에 세운다'], [0, 2, 4],
       '줄은 **처리 속도 × 기다려도 되는 시간** 만큼만 받습니다. 서버가 느려졌는데 줄을 2,000건 그대로 두면 끝에 선 요청은 4초 뒤에 처리되어 이미 떠난 사람의 일을 합니다. 서버의 크기를 바꾸면 줄의 길이도 다시 셈해야 합니다.')

if __name__ == '__main__':
    if '--show' in sys.argv:
        for t in (100, 90, 80, 60, 50, 45, 40, 35, 30):
            print(t, [(s, len(scale(dict(TARGET=t, SPARE=s), T)[0]), round(scale(dict(TARGET=t, SPARE=s), T)[1] / 60)) for s in (0, 5, 10, 12, 13, 14, 15, 18)])
        for r in range(4):
            print(r, [(q, *[x if x is None else round(x, 1) for x in ns2['judge'](ns2['simulate'](dict(RETRY=r, QUEUE=q)))]) for q in (100, 500, 1000, 1500, 2000, 2500, 3000, 3500, 4000, 8000)])
    else:
        preview(b)
