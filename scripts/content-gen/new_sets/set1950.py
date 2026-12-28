import sys, os, random; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from design_kit import *
# 세트 1950: 시스템 설계 단원 250(응답 시간과 부하) 첫 실습. docs/specs/spec_system_design_category.md "단원 추가 3".
# 겹침: 837 은 로그 하나에서 p95 를 처음 구한다. 여기서는 (1) 부하 시험 표에서 쓸 수 있는 TPS 고르기 (2) 서버별 p99 를 합치는 법 (3) 구간 표로 합치기 (4) 여러 곳을 부르는 화면의 꼬리.
rnd = random.Random(1950)
LOAD = '''보낸TPS 처리TPS 평균ms p50ms p95ms p99ms 오류%
100 100 46 42 70 95 0.0
200 200 47 43 75 110 0.0
300 300 52 45 90 150 0.0
400 400 66 52 140 260 0.0
450 450 98 70 230 480 0.1
500 482 310 180 900 1800 0.6
600 485 980 650 2400 5000 7.9
700 471 1900 1400 4800 5000 21.4
'''
A = [rnd.randint(20, 90) for _ in range(9000)]
B = [rnd.randint(20, 90) for _ in range(9000)]
C = [rnd.randint(20, 90) if rnd.random() > 0.15 else rnd.randint(600, 1400) for _ in range(2000)]
P = [rank(x, 99) for x in (A, B, C)]
ALL99 = rank(A + B + C, 99)
assert abs(sum(P) / 3 - ALL99) > 100 and ALL99 not in P
LE = [50, 100, 200, 300, 500, 1000, 2000]
def hist(xs): return [sum(1 for x in xs if x <= u) for u in LE]
S1 = [int(rnd.lognormvariate(4.2, 0.5)) for _ in range(6000)]
S2 = [int(rnd.lognormvariate(5.2, 0.55)) for _ in range(1200)]
H1, H2 = hist(S1), hist(S2)
n1, n2 = len(S1), len(S2)
H1[-1], H2[-1] = n1, n2
BUCKET = next(u for u, a, b_ in zip(LE, H1, H2) if a + b_ >= 0.95 * (n1 + n2))
b1 = next(u for u, a in zip(LE, H1) if a >= 0.95 * n1); b2 = next(u for u, a in zip(LE, H2) if a >= 0.95 * n2)
assert len({BUCKET, b1, b2}) == 3, (BUCKET, b1, b2)
def histtxt(h): return '이하ms 누적건수\n' + ''.join(f'{u} {c}\n' for u, c in zip(LE, h))
SV = ['user', 'cart', 'price', 'stock', 'review', 'coupon', 'recommend', 'delivery']
PAGES = 2000
pages, slowp = [], 0
for i in range(PAGES):
    ms = [rnd.randint(600, 1200) if rnd.random() < 0.01 else rnd.randint(15, 80) for _ in SV]
    slowp += max(ms) > 500
    pages += [f'p{i:04d} {s} {m}\n' for s, m in zip(SV, ms)]
PCT = f'{100 * slowp / PAGES:.1f}'
SLOWC = sum(int(x.split()[2]) > 500 for x in pages)
assert 6 < float(PCT) < 9.5 and slowp < SLOWC

b = SetBuilder(1950, '응답 시간 첫 실습: 부하 시험 표에서 쓸 수 있는 TPS, 서버별 p99 합치기, 여덟 곳을 부르는 화면',
               '성능 수치는 구하는 것보다 **읽고 판단하는 것**에서 틀리기 쉽습니다. 부하 시험 결과에서 정말 쓸 수 있는 TPS 를 고르고, 서버마다 따로 잰 p99 를 바르게 합치고, 느린 1% 가 화면에서는 왜 1% 가 아닌지 직접 세어 봅니다.',
               'linux', '시스템 설계', 250, 0, '⏱️',
               [{"title": "Google SRE Book: Monitoring Distributed Systems", "url": "https://sre.google/sre-book/monitoring-distributed-systems/"},
                {"title": "Prometheus: Histograms and summaries", "url": "https://prometheus.io/docs/practices/histograms/"}], 1950)
b.use_case = '"이 서버는 몇 TPS 까지 되나요?" 라는 질문에, 최대치가 아니라 약속을 지키는 값으로 근거를 들어 답할 수 있어요.'

b.nt('서버 한 대에 몇 TPS 까지 보내도 될까',
     '서버 한 대에 부하를 단계별로 올리며 잰 표가 `/srv/lab/load.txt` 에 있습니다.\n\n'
     '이 서비스의 약속은 **p95 200ms 이하, 오류 1% 미만**입니다. 표에 있는 단계 가운데 약속을 **모두** 지키는 가장 높은 단계의 `처리TPS` 를 `/tmp/safe_tps.txt` 에 숫자만 적으세요.\n\n'
     '적기 전에 두 가지를 눈으로 찾아보세요. 보낸 만큼 처리하지 못하기 시작하는 단계는 어디인가요? 약속이 깨지는 단계는 그보다 앞인가요, 뒤인가요?',
     '`cat /srv/lab/load.txt` 로 표를 보고 `p95ms` 열과 `오류%` 열을 위에서부터 내려가며 읽습니다. `평균ms` 는 약속에 없는 값이니 속지 마세요.',
     "cat /srv/lab/load.txt\n# p95 는 400 단계에서 140ms(지킴), 450 단계에서 230ms(깨짐)\necho 400 > /tmp/safe_tps.txt\n\n"
     "# 가장 많이 처리한 값은 485 지만 그때 p95 는 2.4초다. 쓸 수 있는 TPS 는 최대치가 아니라 약속이 깨지기 직전 값이다.\n"
     "# 처리량이 멈추는 곳(500 단계)보다 약속이 깨지는 곳(450 단계)이 먼저 온다. 평균은 450 에서도 98ms 라 멀쩡해 보인다",
     setup(('/srv/lab/load.txt', LOAD), out=['/tmp/safe_tps.txt']), [chk('약속을 모두 지키는 가장 높은 단계의 처리 TPS 를 적었다', is_('/tmp/safe_tps.txt', 400))])
b.nt('서버 세 대의 p99 를 평균 내면',
     '요청을 서버 세 대가 나눠 받습니다. 서버마다 응답 시간(ms)이 한 줄에 하나씩 `/srv/lab/a.txt`, `b.txt`, `c.txt` 에 있습니다. 대시보드는 서버마다 구한 p99 세 개를 **평균 내서** "서비스 전체 p99" 라고 보여 주고 있습니다.\n\n'
     '요청을 모두 합친 **진짜 전체 p99** 를 구해 `/tmp/p99.txt` 에 숫자만 적으세요. p99 는 작은 것부터 세웠을 때 `전체 수 × 0.99` 번째(올림) 값입니다.\n\n'
     '구한 뒤에는 서버마다의 p99 도 구해, 평균 낸 값과 얼마나 다른지 견줘 보세요.',
     '`cat` 에 파일을 여러 개 주면 이어 붙여 줍니다. `wc -l` 로 전체가 몇 줄인지 세고 0.99 를 곱한 뒤, `sort -n` 한 결과에서 `sed -n \'번호p\'` 로 그 줄만 봅니다.',
     f"cd /srv/lab\ncat a.txt b.txt c.txt | wc -l                         # 20000 줄 → 20000 × 0.99 = 19800 번째\ncat a.txt b.txt c.txt | sort -n | sed -n '19800p' > /tmp/p99.txt\ncat /tmp/p99.txt\n"
     f"wc -l a.txt b.txt c.txt\nsort -n a.txt | sed -n '8910p'; sort -n b.txt | sed -n '8910p'; sort -n c.txt | sed -n '1980p'\n\n"
     f"# 서버별 p99 는 {P[0]}, {P[1]}, {P[2]} 이고 평균은 {sum(P) // 3} 이다. 진짜 값 {ALL99} 과 다르다.\n"
     "# 백분위는 줄을 세운 자리의 값이라 더하거나 평균 낼 수 없다. 요청이 적은 서버 c 도 평균에서는 똑같이 1/3 을 차지해 버린다",
     setup(('/srv/lab/a.txt', '\n'.join(map(str, A)) + '\n'), ('/srv/lab/b.txt', '\n'.join(map(str, B)) + '\n'), ('/srv/lab/c.txt', '\n'.join(map(str, C)) + '\n'), out=['/tmp/p99.txt']),
     [chk('요청을 모두 합쳐 구한 p99 를 적었다', is_('/tmp/p99.txt', ALL99))])
b.nt('원본 없이 합치기: 구간별 건수',
     '요청이 많으면 응답 시간을 하나하나 남기지 못합니다. 그래서 "50ms 이하 몇 건, 100ms 이하 몇 건" 처럼 **구간별 건수**만 남깁니다. 건수는 더할 수 있어서, 원본이 없어도 여러 서버를 합칠 수 있습니다.\n\n'
     '`/srv/lab/s1.txt` 와 `s2.txt` 에 두 서버의 표가 있습니다. `누적건수` 는 그 시간 **이하**로 끝난 요청을 모두 센 값이고, 마지막 줄의 값이 그 서버의 전체 요청 수입니다.\n\n'
     '두 서버를 합쳤을 때 p95 가 들어 있는 구간의 **위쪽 끝**(`이하ms` 값)을 `/tmp/le.txt` 에 숫자만 적으세요.',
     '두 표에서 같은 줄의 누적건수끼리 더합니다. 합친 전체 수에 0.95 를 곱한 뒤, 더한 누적건수가 **처음으로** 그 수 이상이 되는 줄을 찾습니다. `paste s1.txt s2.txt` 로 나란히 볼 수 있습니다.',
     f"cd /srv/lab\npaste s1.txt s2.txt\n# 전체 {n1} + {n2} = {n1 + n2} 건, 95% 는 {int((n1 + n2) * 0.95)} 번째\nawk 'FNR > 1 {{n[$1] += $2}} END {{for (u in n) print u, n[u]}}' s1.txt s2.txt | sort -n\n"
     f"# 누적이 처음으로 {int((n1 + n2) * 0.95)} 을 넘는 줄은 {BUCKET}\necho {BUCKET} > /tmp/le.txt\n\n"
     "# 구간 표로는 'p95 가 이 구간 안에 있다' 까지만 알 수 있다. 그래서 약속한 값(예: 200ms)을 구간의 경계로 꼭 넣어 둔다. 그러면 약속을 지킨 비율은 정확히 알 수 있다",
     setup(('/srv/lab/s1.txt', histtxt(H1)), ('/srv/lab/s2.txt', histtxt(H2)), out=['/tmp/le.txt']), [chk('합친 p95 가 들어 있는 구간의 위쪽 끝을 적었다', is_('/tmp/le.txt', BUCKET))])
b.nt('한 곳이 느릴 확률은 1%, 화면이 느릴 확률은',
     '상품 화면 하나를 그리려면 서비스 여덟 곳을 **동시에** 부르고, 모두 끝나야 화면이 뜹니다. `/srv/lab/calls.txt` 에 화면 2,000번의 호출 기록이 `화면번호 서비스 걸린ms` 로 있습니다. 어느 서비스든 500ms 를 넘는 호출은 약 1% 뿐입니다.\n\n'
     '**화면이 뜨는 데 500ms 를 넘긴** 화면은 전체의 몇 % 인가요? 소수 첫째 자리까지 구해 `/tmp/slow_pct.txt` 에 적으세요(예: `1.3`).\n\n먼저 손으로 예상해 보고 세어 보세요.',
     '화면이 뜨는 시간은 여덟 호출 가운데 **가장 느린 것**입니다. 500ms 를 넘는 호출이 하나라도 있으면 느린 화면입니다. `awk \'$3 > 500 {print $1}\'` 로 느린 호출이 든 화면 번호를 뽑고 `sort -u` 로 같은 화면을 한 번만 셉니다.',
     f"cd /srv/lab\nawk '$3 > 500 {{print $1}}' calls.txt | sort -u | wc -l        # {slowp} 화면\n# {slowp} ÷ 2000 × 100 = {PCT}\necho {PCT} > /tmp/slow_pct.txt\n\n"
     "# 여덟 곳이 모두 빠를 확률은 0.99 를 여덟 번 곱한 약 92.3% 다. 나머지 약 7.7% 가 느린 화면이 된다.\n# 부르는 곳이 늘수록 '드문 느림' 은 흔한 느림이 된다. 그래서 여러 곳을 부르는 화면은 서비스마다 p99.9 를 본다",
     setup(('/srv/lab/calls.txt', ''.join(pages)), out=['/tmp/slow_pct.txt']), [chk('500ms 를 넘긴 화면의 비율이 맞다', is_('/tmp/slow_pct.txt', PCT))])
b.choice('p99 가 가장 덜 말해 주는 것',
         '어느 서비스의 p99 는 200ms 입니다. 하루 요청은 1,000만 건이고, 한 사람이 하루에 100번쯤 요청합니다. 기록을 보니 느린 요청은 사람을 가리지 않고 고르게 생깁니다. "200ms 안에 끝나지 않는 일은 거의 없다"는 말을 어떻게 고쳐야 할까요?',
         '1,000만 건의 1% 는 몇 건인가요? 100번 요청하는 사람이 느린 것을 한 번도 안 만날 확률은요?',
         ['맞는 말이다. 99% 가 200ms 안이면 느린 사람도 전체의 1% 뿐이다',
          '하루 10만 건이 200ms 를 넘고, 하루 동안 쓰는 사람 대부분이 한 번은 만난다',
          '하루 10만 건이 200ms 를 넘지만, 그 요청은 늘 같은 소수의 사람에게만 간다',
          'p99 로는 아무것도 알 수 없으므로 평균 응답 시간으로 바꿔서 말해야 한다'], 1,
         '1,000만 × 1% = **10만 건**입니다. 느린 요청이 고르게 흩어지니, 100번 요청하는 사람이 느린 것을 한 번도 안 만날 확률은 0.99¹⁰⁰ ≈ 37% 이고 **63% 는 적어도 한 번** 만납니다. "요청의 1%" 와 "사람의 1%" 는 다릅니다.\n\n'
         '- "느린 사람도 1%" 는 한 사람이 하루에 한 번만 요청할 때 맞습니다.\n- 같은 사람에게만 몰리는 서비스도 있습니다(장바구니가 유난히 큰 사람). 여기서는 고르게 생긴다고 했지만, p99 숫자만으로는 알 수 없으니 사람별로도 나눠 봐야 합니다.\n- 평균은 꼬리를 더 숨깁니다. 비용이나 전체 일의 양을 셀 때 씁니다.')
b.choice('약속은 200ms 인데 구간이 100, 500, 1000 뿐이다',
         '구간별 건수로 응답 시간을 남기고 있고, 구간의 경계는 100ms, 500ms, 1,000ms 입니다. 최근 결과는 100ms 이하 90%, 500ms 이하 99% 입니다. "p95 200ms 이하" 를 지키고 있는지 물으면 뭐라고 답해야 할까요?',
         '95% 자리는 어느 두 경계 사이에 있나요? 그 사이에서 정확히 어디인지 표에 남아 있나요?',
         ['지키고 있다. 90% 가 100ms 안이니 95% 는 200ms 안일 것이다',
          '못 지키고 있다. p95 는 구간의 위쪽 끝인 500ms 로 읽어야 한다',
          '이 표로는 알 수 없다. 200ms 를 경계로 넣고 다시 재야 한다',
          '두 경계의 한가운데인 300ms 로 보면 되므로 못 지키고 있다'], 2,
         'p95 는 100ms 와 500ms **사이**라는 것까지만 알 수 있습니다. 110ms 일 수도 480ms 일 수도 있습니다. 그래프 도구가 보여 주는 "p95 = 322ms" 같은 값도 그 사이가 고르게 찼다고 치고 어림한 숫자입니다.\n\n'
         '약속한 값을 경계로 넣으면 "200ms 이하가 몇 %" 를 **정확히** 셀 수 있습니다. 어림값이 필요 없어집니다.\n\n'
         '- 위쪽 끝으로 읽는 방법은 "적어도 이보다는 빠르다" 는 안전한 말을 할 때 씁니다. 못 지킨다는 근거는 되지 않습니다.')
b.fill('서버마다의 p99 는 평균 내지 말고',
       '서버 A 는 1초에 900건 가운데 9건이 1초를 넘고, 서버 B 는 100건 가운데 41건이 1초를 넘습니다. 둘을 합치면 1초를 넘는 요청은 몇 % 일까요?',
       '비율끼리 더해 2로 나누지 말고, 넘은 건수를 더하고 전체 건수를 더합니다.',
       '넘은 건수는 9 + 41 = {0}, 전체는 1,000건이니 {1}. 비율을 평균 내면 (1% + 41%) ÷ 2 = {2} 로 네 배 넘게 틀린다.', ['50건', '25건', '5%', '10%', '21%', '42%'], [0, 2, 4],
       '요청이 많은 A 와 적은 B 를 똑같이 한 표씩 치면 틀립니다. **건수로 돌아가서** 더하면 언제나 맞습니다. 앞에서 백분위를 구간별 건수로 합친 것도 같은 까닭입니다. 비율이나 백분위를 저장할 때는 그것을 만든 건수도 함께 남겨 두세요.')

if __name__ == '__main__':
    preview(b)
