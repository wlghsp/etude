import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1119: 시스템 설계 단원 81(운영을 위한 설계) 실습 3 — 1075 뒤에 둔다. 실습 4개(퀴즈 없음).
# 근거: 2026-12-07 Jiho "좋습니다. 진행"(약한 단원부터) + 결정 카드 "계속 (겹침 피해 천천히)". 단원 81 은 실습 26.7%(837·1075 의 8문제).
# 비교한 세트: 837(p95·오류율·에러 예산·오류 많은 경로), 1075(킬 스위치·비율 출시·소진 속도 알림·배포와 오류 급증 맞추기),
#   908·910(단원 94: 배치가 아예 안 돌 때 울리는 마지막 성공 시각 검사 — 그래서 여기서는 다루지 않는다),
#   795(여러 서비스 로그에서 요청이 멈춘 곳·새 오류), 57(관측 개념 퀴즈: trace·span). 겹치지 않게:
#   trace 의 span 트리에서 자기 시간(self time)이 가장 큰 서비스 찾기, 디스크 사용량 추세로 가득 찰 때까지 남은 시간 계산,
#   로그가 끊겨 요청 0건을 오류율 0% 로 보는 감시 고치기(데이터 없음·최소 건수), 깜빡이는 알림을 지속 시간·해제 조건으로 줄였을 때 호출 수를 다룬다.
# 샌드박스 linux(etude-linux, python3 있음, jq 없음). 학습자는 root. 값은 실행마다 무작위이고 기대값은 /srv/.lab* 에 남긴다(위협 모델 안). 채점은 dash.

def put(path, text):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"

def setup(py, post=''):
    return ("rm -rf /srv/obs /srv/.lab* /tmp/slow.txt /tmp/full_hours.txt /tmp/pages.txt; mkdir -p /srv/obs && "
            + put('/srv/.lab_g.py', py) + " && python3 /srv/.lab_g.py; rc=$?; rm -f /srv/.lab_g.py; " + (post + "; " if post else "") + "exit $rc")

def first_line(f):
    return f'"$(head -1 {f} 2>/dev/null | tr -s " \\t" "  " | sed "s/^ //; s/ $//")"'

b = SetBuilder(1119, '느린 요청 추적과 믿을 수 있는 감시 실습: 느린 요청의 진짜 범인 span, 디스크가 찰 때까지 남은 시간, 로그가 끊겼는데 OK 인 감시, 깜빡이는 알림 줄이기',
               '운영 데이터를 직접 계산해 판단합니다. trace 의 span 트리에서 자기 시간이 가장 긴 서비스를 찾고, 디스크 사용량 추세로 가득 찰 때까지 남은 시간을 구하고, '
               '로그가 끊겨도 정상이라고 하는 감시를 고치고, 깜빡이는 알림에 지속 시간과 해제 조건을 넣으면 호출이 몇 번으로 줄어드는지 셉니다.',
               'linux', '시스템 설계', 81, 0, '🛠️',
               [{"title": "OpenTelemetry: Traces", "url": "https://opentelemetry.io/docs/concepts/signals/traces/"},
                {"title": "Prometheus: predict_linear()", "url": "https://prometheus.io/docs/prometheus/latest/querying/functions/#predict_linear"},
                {"title": "Prometheus alerting rules: for, keep_firing_for", "url": "https://prometheus.io/docs/prometheus/latest/configuration/alerting_rules/"},
                {"title": "Google SRE Workbook: Alerting on SLOs", "url": "https://sre.google/workbook/alerting-on-slos/"}], 1119)
b.use_case = '느린 요청의 원인 서비스를 trace 로 짚고, 디스크가 언제 찰지 미리 알고, 끊긴 로그와 깜빡이는 알림을 운영 전에 잡을 수 있어요.'

# ---------- 1 span 자기 시간
G1 = r'''import random, json
r = random.Random()
SV = ["gateway", "order", "inventory", "payment", "fraud", "bank", "notify"]
TREE = {"gateway": ["order"], "order": ["inventory", "payment", "notify"], "payment": ["fraud", "bank"]}
def hexid(n): return "".join(r.choice("0123456789abcdef") for _ in range(n))
out = []
def trace(culprit):
    tid = hexid(16); spans = []
    selft = {s: r.randint(5, 60) for s in SV}
    if culprit: selft[culprit] = r.randint(900, 1600)
    def build(s, parent, start):
        sid = hexid(8); t = start + selft[s] // 2 if TREE.get(s) else start
        kids = []
        for c in TREE.get(s, []):
            d, sub = build(c, sid, t); kids += sub; t += d
        dur = selft[s] + sum(x["dur_ms"] for x in kids if x["parent"] == sid)
        me = {"trace": tid, "span": sid, "parent": parent, "service": s, "start_ms": start, "dur_ms": dur}
        return dur, [me] + kids
    d, spans = build("gateway", None, r.randint(0, 50000))
    return tid, spans, selft
culprit = r.choice(SV[1:])
for i in range(40):
    _, sp, _ = trace(None); out += sp
tid, sp, selft = trace(culprit); out += sp
for i in range(40):
    _, sp, _ = trace(None); out += sp
r.shuffle(out)
with open("/srv/obs/spans.jsonl", "w") as f:
    for s in out:
        s2 = dict(s);
        if s2["parent"] is None: s2["parent"] = ""
        f.write(json.dumps(s2) + "\n")
total = [s for s in sp if s["parent"] is None][0]["dur_ms"]
open("/srv/obs/alert.txt", "w").write(f"[ALERT] checkout p99 over 1s: slow request trace={tid} took {total}ms\n")
open("/srv/.lab_slow", "w").write(f"{culprit} {selft[culprit]}\n")
'''

b.nt('느린 요청에서 진짜로 시간을 쓴 서비스 찾기',
     '결제 화면 응답이 느리다는 알림(`/srv/obs/alert.txt`)에 느린 요청의 trace 번호가 있습니다. `/srv/obs/spans.jsonl` 에는 여러 요청의 span 이 한 줄에 하나씩 JSON 으로 섞여 있습니다'
     '(`trace`, `span`, `parent`(최상위는 빈 문자열), `service`, `start_ms`, `dur_ms`).\n\n'
     '그 trace 에서 **자기 시간(self time)** 이 가장 긴 서비스를 찾아 `/tmp/slow.txt` 에 `서비스 자기시간ms` 형식으로 한 줄 쓰세요(예: `order 1234`). '
     '자기 시간은 그 span 의 `dur_ms` 에서 **바로 아래 자식 span 들의 `dur_ms` 합**을 뺀 값입니다. 이 서비스들은 자식을 차례로 부르므로 자식끼리 겹치지 않습니다.',
     '`grep trace번호 /srv/obs/spans.jsonl` 로 그 trace 의 span 만 보면 몇 줄 안 됩니다. 줄마다 `parent` 에 적힌 번호가 어느 줄의 `span` 인지 따라가며 자식의 `dur_ms` 를 빼세요. 가장 긴 `dur_ms` 는 늘 맨 위(gateway)입니다. 바깥 span 은 안쪽 시간을 모두 품으므로 길다고 범인이 아닙니다.',
     "T=$(grep -o 'trace=[0-9a-f]*' /srv/obs/alert.txt | cut -d= -f2)\n"
     "python3 - \"$T\" <<'EOF' | tee /tmp/slow.txt\nimport json, sys\nt = sys.argv[1]\n"
     "sp = [s for s in map(json.loads, open('/srv/obs/spans.jsonl')) if s['trace'] == t]\n"
     "kids = {}\nfor s in sp: kids[s['parent']] = kids.get(s['parent'], 0) + s['dur_ms']\n"
     "best = max(sp, key=lambda s: s['dur_ms'] - kids.get(s['span'], 0))\n"
     "print(best['service'], best['dur_ms'] - kids.get(best['span'], 0))\nEOF\n\n"
     "# trace 화면의 막대 길이(dur)는 바깥 span 일수록 길다. 범인은 '자식에게 넘기지 않고 스스로 쓴 시간' 이 긴 곳이다\n"
     "# 자식을 동시에 부르는 서비스라면 자식 합이 아니라 자식 구간의 합집합을 빼야 한다",
     setup(G1),
     [chk('서비스와 자기 시간을 맞게 적었다', f'[ {first_line("/tmp/slow.txt")} = "$(cat /srv/.lab_slow)" ]')])

# ---------- 2 디스크가 찰 때까지
G2 = r'''import random
r = random.Random()
GiB = 1024 ** 3
size = 500 * GiB
now = 1767225600 + r.randint(0, 86400 * 30)
rate_old = r.uniform(0.2, 0.5) * GiB          # 지난 정리 전 시간당 증가
rate = r.uniform(1.5, 4.0) * GiB              # 최근 12시간 시간당 증가
left_h = r.uniform(20, 60)
used_now = size - rate * left_h
rows = []
for i in range(36 * 6, -1, -1):               # 36시간, 10분 간격
    t = now - i * 600; h = (now - t) / 3600
    if h <= 12: u = used_now - rate * h
    else: u = used_now - rate * 12 - rate_old * (h - 12) + 40 * GiB   # 12시간 전에 로그 정리로 40GiB 줄었다
    u += r.uniform(-0.15, 0.15) * GiB
    rows.append(f"{t},{int(u)}")
open("/srv/obs/disk_used.csv", "w").write("epoch,used_bytes\n" + "\n".join(rows) + "\n")
open("/srv/obs/disk_info.txt", "w").write(f"/data size_bytes={size}\n")
open("/srv/.lab_full", "w").write(f"{left_h:.3f}\n")
'''

b.nt('이대로면 디스크가 몇 시간 뒤에 찰까',
     '`/srv/obs/disk_used.csv` 는 `/data` 디스크의 사용량(바이트)을 10분마다 36시간 동안 모은 것이고(`epoch,used_bytes`), 디스크 크기는 `/srv/obs/disk_info.txt` 에 있습니다. '
     '12시간 전에 오래된 로그를 지워 사용량이 한 번 뚝 떨어졌고, 그 뒤로 새 기능 때문에 빠르게 늘고 있습니다.\n\n'
     '**정리 이후(최근 12시간)의 증가 추세**가 그대로 간다면 마지막 측정 시각부터 몇 시간 뒤에 디스크가 가득 차는지 `/tmp/full_hours.txt` 에 숫자 하나로 쓰세요(소수 가능, 오차 5% 까지 인정).',
     '최근 12시간 구간만 골라 시간당 증가량을 구합니다(직선 맞춤이 가장 좋고, 측정 잡음이 작아 구간 처음과 끝을 잇는 기울기로도 충분합니다). '
     '남은 시간 = (크기 − 마지막 사용량) ÷ 시간당 증가량. 36시간 전체로 기울기를 구하면 정리로 떨어진 구간 때문에 크게 틀립니다.',
     "python3 - <<'EOF' | tee /tmp/full_hours.txt\n"
     "rows = [tuple(map(int, l.split(','))) for l in open('/srv/obs/disk_used.csv') if l[0].isdigit()]\n"
     "size = int(open('/srv/obs/disk_info.txt').read().split('size_bytes=')[1])\n"
     "last = rows[-1][0]\npts = [(t, u) for t, u in rows if last - t <= 12 * 3600]\n"
     "n = len(pts); mx = sum(t for t, _ in pts) / n; my = sum(u for _, u in pts) / n\n"
     "slope = sum((t - mx) * (u - my) for t, u in pts) / sum((t - mx) ** 2 for t, _ in pts)   # 바이트/초\n"
     "print(round((size - rows[-1][1]) / slope / 3600, 1))\nEOF\n\n"
     "# Prometheus 의 predict_linear(node_filesystem_avail_bytes[6h], 24*3600) < 0 이 같은 계산이다\n"
     "# 고정 임계값(90%)은 천천히 차는 디스크엔 너무 일찍, 빨리 차는 디스크엔 너무 늦게 울린다. '몇 시간 뒤 찬다' 로 알리면 대응할 시간이 보인다",
     setup(G2),
     [chk('남은 시간이 5% 안으로 맞다',
          'v=$(grep -o -- "-\\?[0-9.]\\+" /tmp/full_hours.txt 2>/dev/null | head -1); [ -n "$v" ] && awk -v v="$v" -v e="$(cat /srv/.lab_full)" \'BEGIN { d = v - e; if (d < 0) d = -d; exit !(d <= e * 0.05) }\'')])

# ---------- 3 데이터가 없는데 OK 라고 하는 감시
CHECK_OLD = r"""#!/bin/sh
# 결제 API 5xx 비율 감시 (1분마다 실행). 최근 5분 요청 중 5xx 가 2% 이상이면 CRITICAL
L=/srv/obs/access.log; now=$(date +%s)
awk -v now=$now '$1 >= now - 300 { n++; if ($2 >= 500) e++ } END { r = n ? 100 * e / n : 0; printf "%s %.1f%% (%d/%d)\n", (r >= 2 ? "CRITICAL" : "OK"), r, e, n; exit (r >= 2 ? 2 : 0) }' $L 2>/dev/null
"""
# 학습자가 볼 로그: 끝에서 20분 전에 로그 수집이 멈췄다
LOGGEN = r"""now=$(date +%s); awk -v now=$now 'BEGIN { srand(); for (t = now - 3600; t < now - 1200; t += 2) { s = (rand() < 0.01) ? 502 : 200; print t, s, "/pay" } }' > /srv/obs/access.log"""
# 채점용: 시나리오 로그를 만들어 검사 스크립트를 돌린다 (시작 오프셋 초, 끝 오프셋 초, 간격 초, 5xx 비율 %)
SCEN = ("gen() { now=$(date +%s); awk -v now=$now -v a=$1 -v b=$2 -v st=$3 -v p=$4 'BEGIN { i = 0; for (t = now - a; t < now - b; t += st) { i++; print t, (i % 100 < p ? 503 : 200), \"/pay\" } }' > /srv/obs/access.log; }; "
        "run() { o=$(sh /srv/obs/check_pay.sh 2>/dev/null); c=$?; echo \"$o\" | grep -q \"^$2\" && [ $c = $1 ]; }; ")

b.nt('로그가 끊겼는데 감시는 OK 라고 한다',
     '결제 API 감시 스크립트 `/srv/obs/check_pay.sh` 는 접근 로그 `/srv/obs/access.log`(한 줄에 `유닉스초 상태코드 경로`)에서 최근 5분 요청 중 5xx 비율을 계산해 2% 이상이면 울립니다. '
     '그런데 20분 전에 로그 수집이 멈췄는데도 감시는 계속 `OK 0.0%` 라고 합니다. 요청이 0건이면 오류도 0건이라 "정상" 으로 보이기 때문입니다.\n\n'
     '`/srv/obs/check_pay.sh` 를 고쳐 다음처럼 동작하게 하세요(채점은 `sh /srv/obs/check_pay.sh` 로 실행합니다).\n'
     '- 최근 5분(300초) 요청이 **20건 미만**이거나 로그 파일이 없으면: `UNKNOWN` 으로 시작하는 한 줄, 종료 코드 3\n'
     '- 20건 이상이고 5xx 비율이 2% 이상이면: `CRITICAL` 로 시작하는 한 줄, 종료 코드 2\n'
     '- 20건 이상이고 2% 미만이면: `OK` 로 시작하는 한 줄, 종료 코드 0',
     '지금 스크립트의 `r = n ? 100 * e / n : 0` 이 "요청 없음" 을 "오류율 0%" 로 바꿔 버립니다. awk 의 END 에서 n 이 20 미만인 경우를 먼저 따로 처리하고, '
     '파일이 없을 때는 awk 를 돌리기 전에 `[ -f $L ]` 로 봅니다. 요청 몇 건 중 1건만 실패해도 비율이 크게 튀므로, 건수가 적을 때는 비율로 판단하지 않습니다.',
     "cat > /srv/obs/check_pay.sh <<'EOF'\n#!/bin/sh\n# 최근 5분 5xx 비율. 요청이 너무 적거나 로그가 없으면 '모른다(UNKNOWN)' 로 알린다\n"
     "L=/srv/obs/access.log; now=$(date +%s)\n"
     "[ -f $L ] || { echo \"UNKNOWN: no log $L\"; exit 3; }\n"
     "awk -v now=$now '$1 >= now - 300 { n++; if ($2 >= 500) e++ }\n"
     "END { if (n < 20) { printf \"UNKNOWN: only %d requests in 5m\\n\", n; exit 3 }\n"
     "      r = 100 * e / n; printf \"%s %.1f%% (%d/%d)\\n\", (r >= 2 ? \"CRITICAL\" : \"OK\"), r, e, n; exit (r >= 2 ? 2 : 0) }' $L\nEOF\n"
     "sh /srv/obs/check_pay.sh; echo $?\n\n"
     "# '나쁜 신호가 없다' 와 '좋은 신호가 있다' 는 다르다. 지표·로그가 끊기면 모든 비율 알림이 조용해지므로,\n"
     "# 데이터가 없는 것 자체를 알림으로 만든다(Prometheus 의 absent(), 최소 요청 수 조건)",
     setup("", put('/srv/obs/check_pay.sh', CHECK_OLD) + "; chmod +x /srv/obs/check_pay.sh; " + LOGGEN),
     [chk('요청이 충분하면 비율로 OK(0)·CRITICAL(2) 를 가른다',
          'cp /srv/obs/access.log /tmp/.g3 2>/dev/null; ' + SCEN + 'ok=1; '
          'gen 280 0 1 1; run 0 OK || ok=0; gen 280 0 1 5; run 2 CRITICAL || ok=0; gen 290 0 10 4; run 2 CRITICAL || ok=0; '
          'cp /tmp/.g3 /srv/obs/access.log 2>/dev/null; [ $ok = 1 ]'),
      chk('로그가 끊겼거나, 요청이 너무 적거나, 파일이 없으면 UNKNOWN(3)',
          'cp /srv/obs/access.log /tmp/.g3 2>/dev/null; ' + SCEN + 'ok=1; '
          'gen 1800 600 1 1; run 3 UNKNOWN || ok=0; gen 280 0 30 100; run 3 UNKNOWN || ok=0; '
          'rm -f /srv/obs/access.log; run 3 UNKNOWN || ok=0; '
          'cp /tmp/.g3 /srv/obs/access.log 2>/dev/null; [ $ok = 1 ]')])

# ---------- 4 깜빡이는 알림
G4 = r'''import random
r = random.Random()
v = []
level = 1.5
for m in range(720):
    if r.random() < 0.03: level = r.choice([0.6, 1.2, 1.8, 2.3, 3.5])
    x = max(0.0, level + r.uniform(-0.7, 0.7))
    v.append(round(x, 2))
open("/srv/obs/error_rate.csv", "w").write("minute,error_pct\n" + "\n".join(f"{i},{x:.2f}" for i, x in enumerate(v)) + "\n")
a = sum(1 for i, x in enumerate(v) if x > 2 and (i == 0 or v[i - 1] <= 2))
state = "ok"; hi = lo = 0; bp = 0
for x in v:
    if state == "ok":
        hi = hi + 1 if x > 2 else 0
        if hi == 5: bp += 1; state = "firing"; lo = 0
    else:
        lo = lo + 1 if x < 1 else 0
        if lo == 3: state = "ok"; hi = 0
open("/srv/.lab_pages", "w").write(f"{a} {bp}\n")
'''

b.nt('깜빡이는 오류율 알림, 규칙을 바꾸면 호출이 몇 번으로 줄까',
     '`/srv/obs/error_rate.csv` 는 12시간 동안 분마다 잰 오류율(%)입니다(`minute,error_pct`). 지금 알림은 2% 근처에서 오르내릴 때마다 당직자를 깨웁니다. 두 규칙으로 **호출 횟수**를 세어 '
     '`/tmp/pages.txt` 에 `지금규칙횟수 새규칙횟수` 형식으로 한 줄 쓰세요.\n\n'
     '- **지금 규칙(A)**: 오류율이 2% 를 넘는 분이 나올 때마다, 바로 앞 분이 2% 이하였다면(또는 첫 분이면) 호출 1번.\n'
     '- **새 규칙(B)**: 처음엔 정상 상태. 정상 상태에서 2% 초과가 **5분 연속**이면 호출 1번 하고 "울리는 중" 이 됩니다. '
     '울리는 중에는 다시 호출하지 않고, 1% 미만이 **3분 연속**이면 정상 상태로 돌아갑니다. 연속 횟수는 조건이 깨지거나 상태가 바뀌면 0 부터 다시 셉니다.',
     'awk 로 한 줄씩 읽으며 상태 변수(state)와 연속 횟수(hi, lo)를 들고 다니면 됩니다. A 는 앞 분 값만 기억하면 됩니다. '
     '정상 상태에서는 1% 미만 연속 횟수를 세지 않고, 울리는 중에는 2% 초과 연속 횟수를 세지 않습니다.',
     "awk -F, 'NR > 1 { x = $2 + 0\n"
     "  if (x > 2 && (NR == 2 || p <= 2)) a++; p = x\n"
     "  if (s == 0) { hi = (x > 2) ? hi + 1 : 0; if (hi == 5) { b++; s = 1; lo = 0 } }\n"
     "  else       { lo = (x < 1) ? lo + 1 : 0; if (lo == 3) { s = 0; hi = 0 } }\n"
     "} END { print a + 0, b + 0 }' /srv/obs/error_rate.csv | tee /tmp/pages.txt\n\n"
     "# '5분 지속'(Prometheus 의 for: 5m)은 잠깐 튀는 값을 거르고, 해제 기준을 울리는 기준보다 낮게(1% < 2%) 두면(히스테리시스)\n"
     "# 경계 근처에서 울렸다 꺼졌다 반복하지 않는다. 대가는 진짜 장애도 5분 늦게 안다는 것이라, 심각한 수준은 짧은 지속 시간의 다른 규칙으로 따로 잡는다",
     setup(G4),
     [chk('두 규칙의 호출 횟수를 맞게 적었다', f'[ {first_line("/tmp/pages.txt")} = "$(cat /srv/.lab_pages)" ]')])

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    1: EX + '''cat /srv/obs/alert.txt

# 알림에 적힌 trace 의 span 만 본다
grep dd4af3b154f8f1a4 /srv/obs/spans.jsonl

# span 마다 parent 에 그 span 의 번호가 적힌 줄(바로 아래 자식)을 찾아 dur_ms 를 뺀다
# fraud(b9e4c518): 1384 = 1384. 다른 서비스의 자기 시간은 이보다 훨씬 짧다
echo 'fraud 1384' > /tmp/slow.txt

# trace 화면의 막대 길이(dur)는 바깥 span 일수록 길다. 범인은 '자식에게 넘기지 않고 스스로 쓴 시간' 이 긴 곳이다
# 자식을 동시에 부르는 서비스라면 자식 합이 아니라 자식 구간의 합집합을 빼야 한다''',
    2: EX + '''cat /srv/obs/disk_info.txt

# 10분에 한 줄이니 한 시간에 6줄이다. 마지막 줄과, 12시간 전(72줄 앞)의 줄을 본다
tail -1 /srv/obs/disk_used.csv
tail -73 /srv/obs/disk_used.csv | head -1

# 시간당 증가량 = (마지막 - 12시간 전) / 12,  남은 시간 = (디스크 크기 - 마지막) / 시간당 증가량
awk 'BEGIN { up = (373904069828 - 335115241158) / 12; print (536870912000 - 373904069828) / up }' > /tmp/full_hours.txt
cat /tmp/full_hours.txt

# Prometheus 의 predict_linear(node_filesystem_avail_bytes[6h], 24*3600) < 0 이 같은 계산이다
# 고정 임계값(90%)은 천천히 차는 디스크엔 너무 일찍, 빨리 차는 디스크엔 너무 늦게 울린다. '몇 시간 뒤 찬다' 로 알리면 대응할 시간이 보인다''',
    3: '''# 로그 파일이 없거나 5분 동안 요청이 20건 미만이면 OK 대신 UNKNOWN 과 종료 코드 3 을 낸다
```edit /srv/obs/check_pay.sh
 #!/bin/sh
-# 결제 API 5xx 비율 감시 (1분마다 실행). 최근 5분 요청 중 5xx 가 2% 이상이면 CRITICAL
+# 최근 5분 5xx 비율. 요청이 너무 적거나 로그가 없으면 '모른다(UNKNOWN)' 로 알린다
 L=/srv/obs/access.log; now=$(date +%s)
-awk -v now=$now '$1 >= now - 300 { n++; if ($2 >= 500) e++ } END { r = n ? 100 * e / n : 0; printf "%s %.1f%% (%d/%d)\\n", (r >= 2 ? "CRITICAL" : "OK"), r, e, n; exit (r >= 2 ? 2 : 0) }' $L 2>/dev/null
+[ -f $L ] || { echo "UNKNOWN: no log $L"; exit 3; }
+awk -v now=$now '$1 >= now - 300 { n++; if ($2 >= 500) e++ }
+END { if (n < 20) { printf "UNKNOWN: only %d requests in 5m\\n", n; exit 3 }
+      r = 100 * e / n; printf "%s %.1f%% (%d/%d)\\n", (r >= 2 ? "CRITICAL" : "OK"), r, e, n; exit (r >= 2 ? 2 : 0) }' $L
```

sh /srv/obs/check_pay.sh; echo $?

# '나쁜 신호가 없다' 와 '좋은 신호가 있다' 는 다르다. 지표·로그가 끊기면 모든 비율 알림이 조용해지므로,
# 데이터가 없는 것 자체를 알림으로 만든다(Prometheus 의 absent(), 최소 요청 수 조건)''',
})

# 뼈대에서 핵심 줄만 채우기 (skel_sol.py)
from skel_sol import skel
skel(b, {
    4: dict(file='/srv/obs/pages.sh', runs=['sh /srv/obs/pages.sh > /tmp/pages.txt; cat /tmp/pages.txt'], run=True, hint='awk 의 조건문은 `if (조건) 할일; else 할일` 이고, 여러 일을 하려면 `{ }` 로 묶습니다. 1 올리기는 `hi++` 입니다. 처음 쓰는 변수는 0 으로 칩니다.', code=r'''
#!/bin/sh
# 규칙 A 와 B 로 호출이 몇 번 울리는지 센다. 출력: "A횟수 B횟수"
awk -F, 'NR > 1 {
    x = $2 + 0                        # 이번 분의 오류율(%)
    # 규칙 A: p 는 바로 앞 분의 오류율
    #[ 이번 분이 2 를 넘고 앞 분은 2 이하였으면 a 를 1 올린다
    if (x > 2 && p <= 2) a++
    #]
    p = x
    # 규칙 B: ring 이 0 이면 정상, 1 이면 울리는 중. hi 와 lo 는 연속으로 넘은(내려간) 분의 수
    if (ring == 0) {
      #[ x 가 2 를 넘으면 hi 를 1 올리고 아니면 0 으로. hi 가 5 가 되면 b 를 1 올리고 ring = 1, lo = 0
      #> 한 분이라도 2 이하로 내려오면 처음부터 다시 센다
      if (x > 2) hi++; else hi = 0
      if (hi == 5) { b++; ring = 1; lo = 0 }
      #]
    } else {
      #[ x 가 1 미만이면 lo 를 1 올리고 아니면 0 으로. lo 가 3 이 되면 ring = 0, hi = 0
      if (x < 1) lo++; else lo = 0
      if (lo == 3) { ring = 0; hi = 0 }
      #]
    }
  }
  END { print a + 0, b + 0 }' /srv/obs/error_rate.csv
'''),
})

if __name__ == '__main__':
    preview(b)
