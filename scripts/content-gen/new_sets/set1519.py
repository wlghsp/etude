import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1519: 관측 단원 145 — SLI·SLO·오류 예산 첫걸음. 1218(소진 속도 알림 손연습) 바로 앞에 둔다.
# 근거: 2026-12-23 학습자 눈 점검. 1218 이 SLO·오류 예산을 처음부터 히스토그램·여러 창 알림으로 다루고, 뜻을 소개하는 문항이 없었다.
# 샌드박스 linux: 접근 로그와 일별 집계 파일을 awk 로 계산한다.
# 비교한 세트: 1218(지연 SLI·소진 속도 알림·30일 창 회복일·평균의 함정), 1463(오류율 분모 함정), 1516(초당 수·오류 비율).
#   여기서는 용어, 99.9% 가 허락하는 시간, 가용성 SLI 하나, 지난 실적으로 목표 고르기, 남은 예산까지만 한다.


def put(path, text):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"


GEN = r'''import json, random, sys
r = random.SystemRandom(); mode = sys.argv[1]
if mode == 'sli':
    while True:
        ok, cl, bad, hc = r.randint(3600, 4200), r.randint(120, 260), r.randint(4, 40), r.randint(900, 1300)
        n = ok + cl + bad; v = 100 * (ok + cl) / n
        if abs(v - 99.5) > 0.06 and abs(100 * (ok + cl + hc) / (n + hc) - v) > 0.03: break
    L = [('GET', r.choice(['/', '/cart', '/items/%d' % r.randint(1, 99)]), 200) for _ in range(ok)] + [('GET', '/items/%d' % r.randint(1000, 9999), 404) for _ in range(cl)]
    L += [('POST', '/checkout', r.choice([500, 502, 503])) for _ in range(bad)] + [('GET', '/healthz', 200)] * hc
    r.shuffle(L)
    open('/srv/lab/access.log', 'w').write(''.join('10.0.%d.%d - - [22/Dec/2026:%02d:%02d:%02d +0900] "%s %s HTTP/1.1" %d %d\n' % (r.randint(0, 9), r.randint(1, 250), i * 24 // len(L), r.randint(0, 59), r.randint(0, 59), m, p, c, r.randint(90, 9000)) for i, (m, p, c) in enumerate(L)))
    ans = [v, 'yes' if v >= 99.5 else 'no']
elif mode == 'pick':
    C = [99.0, 99.5, 99.9, 99.95, 99.99]; w = r.choice([1, 2, 3])
    lo, hi = C[w], C[w + 1]
    rows = []
    worst = r.randrange(3)
    for i, m in enumerate(('2026-09', '2026-10', '2026-11')):
        t = r.randint(4000000, 6000000)
        a = lo + (hi - lo) * r.uniform(.25, .75) if i == worst else hi + (100 - hi) * r.uniform(.3, .8)
        rows.append((m, t, round(t * (100 - a) / 100)))
    open('/srv/lab/months.txt', 'w').write('# 달 전체요청 실패요청\n' + ''.join('%s %d %d\n' % x for x in rows))
    ans = [lo]
else:
    while True:
        rows = [(d, r.randint(90000, 140000), r.randint(10, 90)) for d in range(1, 23)]
        k = r.randrange(5, 20); rows[k] = (rows[k][0], rows[k][1], r.randint(300, 1900))
        budget = 3000; used = sum(x[2] for x in rows); p = 100 * used / budget
        if 40 < p < 160 and abs(p - 100) > 4: break
    open('/srv/lab/december.txt', 'w').write('# 날 전체요청 실패요청\n' + ''.join('2026-12-%02d %d %d\n' % x for x in rows))
    ans = [budget - used, 'go' if used < budget else 'stop']
json.dump(ans, open('/var/tmp/.lab_answer.json', 'w'))
'''


def setup(mode):
    return ("cd /; rm -rf /srv/lab /tmp/*.txt /var/tmp/.lab_*; mkdir -p /srv/lab; " + put('/var/tmp/.lab_gen.py', GEN)
            + f"; python3 /var/tmp/.lab_gen.py {mode} || exit 1; rm -f /var/tmp/.lab_gen.py; true")


def line(path, n, tol=0.0001):
    return (f"""python3 -c "import json; a=json.load(open('/var/tmp/.lab_answer.json'))[{n - 1}]; """
            f"""L=[x.strip().rstrip('%').strip() for x in open('{path}') if x.strip()]; v=L[{n - 1}] if len(L) >= {n} else raise_; """
            f"""raise SystemExit(0 if (v == a if isinstance(a, str) else abs(float(v) - a) <= {tol}) else 1)" 2>/dev/null""")


b = SetBuilder(1519, 'SLO 첫걸음: 무엇을 재고 얼마를 약속할지, 99.9% 가 허락하는 시간, 로그로 가용성 구하기, 지킬 수 있는 목표 고르기, 남은 오류 예산',
               '서비스가 "충분히 잘 돌고 있는지" 를 숫자로 정하는 방법을 처음부터 익힙니다. 재는 값(SLI), 지키려는 목표(SLO), 고객과의 계약(SLA)을 나누고, 접근 로그로 가용성을 구하고, 지난 실적에 맞는 목표를 고르고, 이번 달에 더 실패해도 되는 요청이 몇 건 남았는지 계산합니다.',
               'linux', '관측', 145, 110, '🎯',
               [{"title": "Google SRE Book: Service Level Objectives", "url": "https://sre.google/sre-book/service-level-objectives/"},
                {"title": "Google SRE Workbook: Implementing SLOs", "url": "https://sre.google/workbook/implementing-slos/"},
                {"title": "Google SRE Workbook: Error Budget Policy", "url": "https://sre.google/workbook/error-budget-policy/"}], 1519)
b.use_case = '"우리 서비스 가용성이 얼마죠?" 라는 질문에 로그로 답하고, 이번 달에 배포를 더 해도 되는지 숫자로 정할 수 있어요.'

b.choice('SLI, SLO, SLA 나누기',
         '결제 서비스 팀의 문서에서 **SLO** 에 해당하는 문장은 어느 것일까요?',
         'I 는 재는 값(Indicator), O 는 지키려는 목표(Objective), A 는 고객과의 약속(Agreement)입니다.',
         ['팀은 결제 요청을 30일 동안 99.9% 넘게 성공시키기로 정했다',
          '지난 30일 동안 결제 요청 가운데 99.93% 가 성공으로 끝났다',
          '한 달 성공률이 99.5% 보다 낮으면 고객에게 요금의 10% 를 돌려준다',
          '결제 요청이 1분에 100건 넘게 실패하면 담당자에게 문자를 보낸다'], 0,
         '**SLI** 는 실제로 잰 값(99.93%), **SLO** 는 팀이 지키려는 목표(30일 동안 99.9%), **SLA** 는 어기면 보상하는 계약(99.5% 밑이면 환불)입니다. 계약을 어기기 전에 팀이 먼저 알아채도록 SLO 는 보통 SLA 보다 **더 높게** 잡습니다. 1분에 100건 규칙은 알림 조건일 뿐입니다.')

b.choice('무엇을 재야 할까',
         '쇼핑몰이 잘 돌고 있는지를 나타낼 SLI 를 하나 고릅니다. 가장 알맞은 것은?',
         '그 숫자가 나빠졌을 때 손님이 바로 불편을 느끼는지 생각해 보세요.',
         ['장바구니 요청 가운데 1초 안에 성공한 비율', '모든 서버의 CPU 가운데 쓰고 있는 비율', '이번 주 배포 가운데 되돌리지 않은 비율', '로그 저장소의 디스크 가운데 남은 비율'], 0,
         'SLI 는 **사용자가 겪는 것**을 재야 합니다. "좋은 요청 수 ÷ 전체 요청 수" 꼴이면 0~100% 로 떨어져 목표를 세우기 쉽습니다. CPU 가 90% 여도 손님은 불편이 없을 수 있고, CPU 가 10% 여도 모든 요청이 실패할 수 있습니다. CPU·디스크는 원인을 찾을 때 봅니다.')

b.fill('99.9% 가 허락하는 시간',
       '30일 동안 가용성 99.9% 를 지키기로 했습니다. 완전히 멈춰 있어도 되는 시간은 모두 몇 분일까요? 이렇게 허락된 실패를 **오류 예산**이라고 합니다. 빈칸을 채우세요.',
       '30일은 43,200분입니다. 100% 에서 목표를 뺀 만큼이 실패해도 되는 비율입니다.',
       '실패해도 되는 비율 = 100% - 99.9% = {0}\n오류 예산 = 43200분 x (100% - 99.9%) = {1}분', ['0.1%', '43.2', '1%', '432', '0.01%', '4.32'], [0, 1],
       '99.9% 는 30일에 **43.2분**, 99.99% 는 4.32분, 99% 는 432분(7.2시간)입니다. 9 를 하나 더할 때마다 예산이 10분의 1로 줄고 드는 비용은 크게 늘어납니다. 예산이 남아 있으면 배포나 실험처럼 위험이 있는 일을 해도 되고, 다 쓰면 안정화를 먼저 합니다.')

b.nt('접근 로그로 어제의 가용성 구하기',
     '`/srv/lab/access.log` 는 어제 하루의 접근 로그입니다. 9번째 칸이 상태 코드, 7번째 칸이 경로입니다.\n\n이 서비스의 가용성 SLI 는 이렇게 정했습니다.\n\n'
     '```\n5xx 가 아닌 요청 수 ÷ 전체 요청 수   (단, 감시 도구가 보내는 /healthz 는 양쪽에서 모두 뺀다)\n```\n\n'
     '`/tmp/sli.txt` 에 쓰세요.\n- 첫 줄: 어제의 가용성(%, 소수 둘째 자리까지, 예: `99.12`)\n- 둘째 줄: 하루 목표 **99.5%** 를 지켰으면 `yes`, 못 지켰으면 `no`',
     '404 는 손님이 없는 주소를 친 것이라 이 정의에서는 실패로 세지 않습니다. `/healthz` 를 넣으면 늘 성공하는 요청이 섞여 실제보다 좋아 보입니다.',
     "awk '$7 != \"/healthz\" {n++; if ($9 < 500) ok++} END {v = 100 * ok / n; printf \"%.2f\\n%s\\n\", v, (v >= 99.5 ? \"yes\" : \"no\")}' /srv/lab/access.log > /tmp/sli.txt\ncat /tmp/sli.txt\n\n"
     '# 무엇을 좋은 요청으로 볼지, 무엇을 분모에서 뺄지를 먼저 글로 정해 두어야 사람마다 다른 숫자가 나오지 않는다',
     setup('sli'),
     [chk('첫 줄이 /healthz 를 뺀 어제의 가용성이다', line('/tmp/sli.txt', 1, 0.011)), chk('둘째 줄이 목표를 지켰는지에 대한 답이다', line('/tmp/sli.txt', 2))])

b.nt('지난 석 달의 실적으로 목표 고르기',
     '처음으로 SLO 를 정하려 합니다. `/srv/lab/months.txt` 에 지난 석 달의 `달 전체요청 실패요청` 이 있습니다.\n\n'
     '후보는 `99.0`, `99.5`, `99.9`, `99.95`, `99.99`(%) 입니다. 지난 **석 달 모두** 지켰을 목표 가운데 **가장 높은 것**을 골라 `/tmp/target.txt` 에 숫자만 쓰세요.',
     '달마다 성공률을 구한 뒤 가장 나빴던 달을 보세요. 석 달을 합친 평균으로 고르면 지키지 못한 달이 생깁니다.',
     "awk '!/^#/ {v = 100 * ($2 - $3) / $2; printf \"%s %.4f\\n\", $1, v; if (min == \"\" || v < min) min = v}\n"
     "  END {n = split(\"99.0 99.5 99.9 99.95 99.99\", c, \" \"); for (i = 1; i <= n; i++) if (min >= c[i] + 0) t = c[i]; print t > \"/tmp/target.txt\"}' /srv/lab/months.txt\ncat /tmp/target.txt\n\n"
     '# 지금 실력보다 높은 목표를 세우면 첫 달부터 예산이 바닥나고 아무도 SLO 를 보지 않게 된다. 지킬 수 있는 값으로 시작해 조금씩 올린다',
     setup('pick'),
     [chk('석 달 모두 지켰을 가장 높은 목표다', line('/tmp/target.txt', 1))])

b.nt('이번 달에 남은 오류 예산 계산하기',
     '주문 서비스의 SLO 는 "한 달 동안 요청의 **99.9%** 성공" 입니다. 이번 달은 모두 **3,000,000건**의 요청이 올 것으로 봅니다. `/srv/lab/december.txt` 에 22일까지의 `날 전체요청 실패요청` 이 있습니다.\n\n'
     '`/tmp/budget.txt` 에 쓰세요.\n- 첫 줄: 이번 달에 **앞으로 더 실패해도 되는 요청 수**(예산보다 많이 썼으면 음수)\n- 둘째 줄: 팀의 규칙은 "예산이 남아 있으면 배포를 계속하고, 다 썼으면 기능 배포를 멈춘다" 입니다. 계속이면 `go`, 멈추면 `stop`',
     '예산은 한 달 예상 요청 수의 0.1% 입니다. 거기서 지금까지 실패한 수를 빼세요. 22일까지 온 요청의 0.1% 가 아닙니다.',
     "awk '!/^#/ {bad += $3} END {left = 3000000 * 0.001 - bad; printf \"%d\\n%s\\n\", left, (left > 0 ? \"go\" : \"stop\")}' /srv/lab/december.txt > /tmp/budget.txt\ncat /tmp/budget.txt\n\n"
     '# 하루 크게 실패한 날이 예산의 대부분을 쓰는 일이 흔하다. 예산을 얼마나 빨리 쓰는지(소진 속도)로 알림을 거는 방법은 다음 세트에서 다룬다',
     setup('budget'),
     [chk('첫 줄이 남은 실패 허용 건수다', line('/tmp/budget.txt', 1, 0.5)), chk('둘째 줄이 배포를 계속할지에 대한 답이다', line('/tmp/budget.txt', 2))])

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    4: EX + '''cd /srv/lab
grep -v ' /healthz ' access.log | wc -l                        # 전체 3955
grep -v ' /healthz ' access.log | awk '$9 >= 500' | wc -l      # 5xx 29

python3 -c 'print(100 * (3955 - 29) / 3955)'
printf '99.27\\nno\\n' > /tmp/sli.txt

# 무엇을 좋은 요청으로 볼지, 무엇을 분모에서 뺄지를 먼저 글로 정해 두어야 사람마다 다른 숫자가 나오지 않는다''',
    5: EX + '''# 달마다 성공 비율을 구한다: 99.9794, 99.9828, 99.9306
awk '!/^#/ {print $1, 100 * ($2 - $3) / $2}' /srv/lab/months.txt

# 가장 나빴던 달(99.9306)도 지킬 수 있는 후보 가운데 가장 높은 것
echo 99.9 > /tmp/target.txt

# 지금 실력보다 높은 목표를 세우면 첫 달부터 예산이 바닥나고 아무도 SLO 를 보지 않게 된다. 지킬 수 있는 값으로 시작해 조금씩 올린다''',
    6: EX + '''# 예산: 3,000,000건의 0.1% = 3000건. 지금까지 실패한 수(셋째 칸)를 더한다
awk '!/^#/ {s += $3} END {print s}' /srv/lab/december.txt     # 1622
echo $((3000 - 1622))                                         # 1378
printf '1378\\ngo\\n' > /tmp/budget.txt

# 하루 크게 실패한 날이 예산의 대부분을 쓰는 일이 흔하다. 예산을 얼마나 빨리 쓰는지(소진 속도)로 알림을 거는 방법은 다음 세트에서 다룬다''',
})

if __name__ == '__main__':
    preview(b)
