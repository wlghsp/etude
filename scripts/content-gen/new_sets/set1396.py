import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1396: 시스템 설계 단원 77(비동기와 큐) 쉬운 실습 — 1253(큐 실습 4) 뒤에 둔다. 근거 퀴즈는 779·780(전달 방식·뜨거운 파티션·DLQ 속도·소비 지연 신호).
# 근거: 2026-12-22 Jiho "계속 하자", "여러분야를 채워도 될듯". 시스템 설계는 실습 비율 37.3% 로 다른 비공개 분야(대부분 47% 이상)보다 낮다.
#   규칙(2026-12-02) "퀴즈로 배웠으면 실습을 해주는 구조": 단원 77 퀴즈(779·780)에서 손으로 해 보지 않은 것을 고름.
#   1 큐 길이 대신 가장 오래 기다린 메시지의 나이로 경보(780:7) 2 DLQ 를 본 큐가 밀리지 않게 조금씩 되돌리기(780:5)
#   3 두 번 가면 안 되는 푸시는 꺼내자마자 지우기(최대 한 번, 779:5 ㉢) 4 한 계좌에 몰린 이벤트를 묶어 한 번에 적용(779:8)
#   5 약속한 10분 안에 처리 못 할 주문은 받지 않기: 처리 속도로 예상 대기 계산(780:6, 779:3)
# 겹침 점검(2026-12-22): 분야 전체 실습 제목 300개(DB) + new_sets·migrations·02_content_snapshot 을 grep
#   (LINDEX, oldest, 가장 오래, DLQ, rpoplpush, inflight, 최대 한 번, at-most, 묶어, batch, 예상 대기, busy, 배압, appendonly, WAIT, xargs -P).
#   - 1076:2 는 큐 크기 200 고정 상한(배압), 여기 5 는 처리 속도와 약속 시간에서 상한을 계산하고 예상 대기를 알려 준다.
#   - 1076:4 는 DLQ 에서 다시 보낼 것만 고르기, 여기 2 는 다 되돌리되 본 큐 길이를 보며 조금씩.
#   - 781:2·1053:1·1203:3 은 잃지 않는 쪽(처리 중 목록·ack 를 처리 뒤에), 여기 3 은 반대로 중복이 더 나쁜 작업이라 꺼내자마자 지운다.
#   - 1253:3 은 독립 메시지 50개를 API 한 번에 묶기, 여기 4 는 같은 계좌 이벤트의 금액을 순서대로 접어 계좌마다 한 번 쓰기.
#   - 1371:3(파생 데이터 지연)·1361:4(오래 기다린 작업 버리기)·1015(Kafka lag)와 달리 1 은 큐마다 기준이 다른 나이 경보다.
#   - 형제 세트 1394:1(단원 86)도 '보낸 뒤 확인 전에 죽어 다시 받은 메시지로 문자 두 번' 이지만 사업자의 요청 키로 거른다. 여기 3 은 요청 키가 없는 사업자라
#     전달 방식 자체를 최대 한 번으로 바꾸는 대조다(779:5 ㉢). 리뷰에서 겹친다고 보면 3 을 빼거나 바꾼다.
#   - 뺀 후보: 동시 처리 수 제한(865:2 Redis INCR 과 겹침), 브로커 디스크 기록(1710:5 AOF), 복제 확인(918:3 WAIT), 멱등 키 보관(1085:2).
#   - 같은 회차 형제 세트 1395·1397·1398(단원 93·78·79)과 주제가 겹치지 않는다.
# 샌드박스 linux(etude-linux: redis 6.0, dash). 큐는 Redis 리스트(포트 6431). 데이터는 실행마다 무작위, 기대값 사본은 /var/tmp/.lab_* (위협 모델 안).
#   pkill 은 줄 맨 앞에 고정한 패턴(PAT)으로 써서 sh -c 자신을 죽이지 않게 한다. Redis 6.0 의 LPOP·RPOP 은 개수 인자가 없다.

def put(path, text):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"

P = 6431
RC = f"redis-cli -p {P}"
PAT = "'^(/bin/)?(ba)?sh (\\./|/srv/lab/)?(worker|replay|run_all)\\.sh'"
KILL = f'pkill -9 -f {PAT}'
RND = "$(od -An -N2 -tu2 /dev/urandom | tr -d ' ')"
# 리스트에 n 개를 빠르게 넣는 Lua: KEYS[1] 리스트, ARGV 접두어·개수·시작 시각·시각 폭(0 이면 시각 없이 접두어-번호)
FILL = (f"{RC} eval \"local n=tonumber(ARGV[2]) for i=1,n do local v if tonumber(ARGV[4])>0 then v=(tonumber(ARGV[3])+math.floor((i-1)*tonumber(ARGV[4])/n))..':'..ARGV[1]..i "
        "else v=ARGV[1]..'-'..i end redis.call('rpush',KEYS[1],v) end return n\" 1 ")

def setup(files=(), body=''):
    s = (KILL + f"; {RC} shutdown nosave >/dev/null 2>&1; sleep 0.2; rm -rf /srv/lab /var/tmp/.lab_*; mkdir -p /srv/lab; "
         f"redis-server --port {P} --save '' --appendonly no --daemonize yes >/dev/null; "
         f"i=0; while ! {RC} ping >/dev/null 2>&1 && [ $i -lt 30 ]; do sleep 0.1; i=$((i+1)); done")
    for n, x in files:
        s += '; ' + put(f'/srv/lab/{n}', x) + f'; chmod +x /srv/lab/{n}'
    if body:
        s += '; ' + put('/var/tmp/.lab_s.sh', 'set -e\ncd /srv/lab\n' + body) + "; sh /var/tmp/.lab_s.sh; rc=$?; rm -f /var/tmp/.lab_s.sh; [ $rc = 0 ]"
    return s

b = SetBuilder(1396, '늦은 메시지 다루기 실습: 가장 오래 기다린 메시지로 경보, DLQ 를 조금씩 되돌리기, 두 번 가면 안 되는 푸시, 한 계좌 이벤트 묶어 쓰기, 약속 못 지킬 주문 거절',
               'Redis 리스트로 만든 큐를 셸로 직접 고칩니다. 큐 길이 대신 가장 오래 기다린 메시지의 나이로 경보를 정하고, 쌓인 DLQ 를 본 큐가 밀리지 않게 조금씩 되돌리고, '
               '중복이 유실보다 나쁜 푸시는 꺼내자마자 지우고, 한 계좌에 몰린 이벤트를 순서를 지키며 묶어 한 번에 쓰고, '
               '처리 속도로 예상 대기를 계산해 약속한 시간을 넘길 주문은 처음부터 받지 않습니다.',
               'linux', '시스템 설계', 77, 0, '⏳',
               [{"title": "Redis: LINDEX", "url": "https://redis.io/docs/latest/commands/lindex/"},
                {"title": "Redis: RPOPLPUSH", "url": "https://redis.io/docs/latest/commands/rpoplpush/"},
                {"title": "Redis: LRANGE / LTRIM", "url": "https://redis.io/docs/latest/commands/ltrim/"},
                {"title": "Amazon SQS: ApproximateAgeOfOldestMessage", "url": "https://docs.aws.amazon.com/AWSSimpleQueueService/latest/SQSDeveloperGuide/sqs-available-cloudwatch-metrics.html"}], 1396)
b.use_case = '큐 경보가 엉뚱하게 울리거나, DLQ 를 되돌리다 새 메시지가 밀리거나, 푸시가 두 번 가거나, 한 키에 몰린 큐가 못 따라갈 때 직접 고칠 수 있어요.'

# ---------- 1 가장 오래 기다린 메시지의 나이로 경보
CHK1 = f"""#!/bin/sh
# 큐마다 상태를 한 줄씩 출력한다. 사용: sh /srv/lab/check_queues.sh
# 큐 이름과 경보 기준(초)은 limits.txt 에 있다. 큐는 Redis 리스트 q:이름 이다
R="{RC}"
grep -v '^#' /srv/lab/limits.txt | while read name limit; do
  [ -n "$name" ] || continue
  len=$($R llen q:$name)
  if [ "$len" -gt 1000 ]; then st=ALERT; else st=OK; fi
  echo "$name $len $st"
done
"""
LIM1 = "# 큐이름 경보기준(초) = 사용자에게 안내한 처리 시간\nemail 60\nvideo 1800\n"
S1 = setup([('check_queues.sh', CHK1), ('limits.txt', LIM1)],
           f'now=$(date +%s)\n{FILL}q:email mail 1500 $((now - 25)) 25 >/dev/null\n{FILL}q:video clip 6 $((now - 2400)) 600 >/dev/null\n')
# 채점: 큐 셋(report 는 처음 보는 큐)을 무작위 상태로 만들고, 기대 출력과 나이 ±2초로 비교한다
G1 = ('cd /srv/lab && printf "email 60\\nvideo 1800\\nreport 300\\n" > limits.txt && ' + RC + ' del q:email q:video q:report >/dev/null && now=$(date +%s) && : > /var/tmp/.lab_e1 && '
      'for q in email:60 video:1800 report:300; do n=${q%:*}; L=${q#*:}; k=$(( ' + RND + ' % 3 )); [ $n = report ] && k=$(( ' + RND + ' % 2 )); '
      'case $k in 0) a=$(( L + ' + RND + ' % 200 + 20 )); c=$(( ' + RND + ' % 4 + 2 )); st=ALERT ;; '
      '1) a=$(( L / 2 )); c=$(( ' + RND + ' % 300 + 1200 )); st=OK ;; 2) a=0; c=0; st=OK ;; esac; '
      '[ $c -gt 0 ] && ' + FILL + 'q:$n m $c $((now - a)) $((a / 2 + 1)) >/dev/null; echo "$n $a $st" >> /var/tmp/.lab_e1; done; '
      'sh check_queues.sh > /var/tmp/.lab_o1 2>/dev/null; '
      'awk \'NR==FNR{e[FNR]=$0; next} {split(e[FNR],x," "); if ($1!=x[1] || $3!=x[3] || $2+0<x[2]-2 || $2+0>x[2]+2 || $2!~/^[0-9]+$/) bad=1; n++} END{exit !(n==3 && !bad)}\' /var/tmp/.lab_e1 /var/tmp/.lab_o1')
b.nt('같은 "큐 길이 1000" 경보가 한 큐에서는 헛울리고 한 큐에서는 침묵한다',
     '`/srv/lab/check_queues.sh` 는 큐마다 길이를 보고 1000 을 넘으면 `ALERT` 를 냅니다. 그런데 **이메일 큐**는 작업자가 많아 길이가 1500 이어도 몇십 초면 빠지는데 경보가 울리고, '
     '**영상 변환 큐**는 길이가 6 뿐인데 가장 앞의 요청이 40분째 기다려도 경보가 없습니다.\n\n'
     '`check_queues.sh` 를 고쳐서 큐마다 **가장 오래 기다린 메시지의 나이(초)** 를 재고, 그 나이가 `limits.txt` 의 기준(초)을 **넘으면** `ALERT`, 아니면 `OK` 를 내게 하세요. '
     '출력은 `limits.txt` 의 순서대로 한 줄에 `이름 나이 상태` 입니다(예: `video 2400 ALERT`). 빈 큐의 나이는 `0` 입니다.\n\n'
     '- 큐는 Redis(포트 6431) 리스트 `q:이름` 입니다. 생산자는 맨 뒤에 넣고(`RPUSH`) 작업자는 맨 앞에서 꺼냅니다. 메시지는 `넣은시각(초):내용` 모양입니다(예: `1766400000:mail12`).\n'
     '- 확인: `sh /srv/lab/check_queues.sh` (채점은 처음 보는 큐를 limits.txt 에 더하고 큐 상태를 바꿔 가며 봅니다)',
     '가장 오래 기다린 메시지는 곧 꺼내질 맨 앞 메시지입니다. 리스트에서 위치 하나만 읽는 명령은 `LINDEX 키 위치` 이고, 맨 앞은 `0`, 맨 뒤는 `-1` 입니다. '
     '`${m%%:*}` 로 `:` 앞의 시각만 남기고 `$(date +%s)` 에서 빼면 나이입니다.',
     f"cat > /srv/lab/check_queues.sh <<'EOF'\n#!/bin/sh\nR=\"{RC}\"\nnow=$(date +%s)\n"
     "grep -v '^#' /srv/lab/limits.txt | while read name limit; do\n  [ -n \"$name\" ] || continue\n"
     "  m=$($R lindex q:$name 0)\n  if [ -n \"$m\" ]; then age=$((now - ${m%%:*})); else age=0; fi\n"
     "  if [ $age -gt $limit ]; then st=ALERT; else st=OK; fi\n  echo \"$name $age $st\"\ndone\nEOF\n"
     "sh /srv/lab/check_queues.sh\n\n"
     "# 같은 길이도 처리 속도에 따라 몇 초일 수도 몇십 분일 수도 있다. 사용자가 겪는 것은 '기다린 시간' 이라 "
     "가장 오래된 메시지의 나이를 안내한 처리 시간에 맞춰 경보한다(SQS 의 ApproximateAgeOfOldestMessage). 길이 상한은 메모리 보호용으로 따로 둔다",
     S1,
     [chk('큐마다 가장 오래된 메시지의 나이와 상태가 맞다(처음 보는 큐 포함)', G1)])

# ---------- 2 DLQ 를 본 큐가 밀리지 않게 조금씩 되돌리기
REP2 = f"""#!/bin/sh
# DLQ(q:notify:dlq)의 메시지를 본 큐(q:notify)로 모두 되돌린다. 사용: sh /srv/lab/replay.sh
# 본 큐는 생산자가 맨 앞(LPUSH)에 넣고 작업자가 맨 뒤(RPOP)에서 꺼낸다. 되돌린 메시지도 새 메시지처럼 맨 앞에 붙는다
R="{RC}"
while [ "$($R llen q:notify:dlq)" -gt 0 ]; do
  $R rpoplpush q:notify:dlq q:notify > /dev/null
done
"""
MK2 = (f'{RC} del q:notify q:notify:dlq q:done >/dev/null && N=$(( {RND} % 100 + 150 )) && r={RND} && '
       f'{FILL}q:notify new$r 30 0 0 >/dev/null && {FILL}q:notify:dlq dlq$r $N 0 0 >/dev/null && '
       f'{{ {RC} lrange q:notify 0 -1; {RC} lrange q:notify:dlq 0 -1; }} | sort > /var/tmp/.lab_all2')
S2 = setup([('replay.sh', REP2)], MK2 + '\n')
DRAIN = f'{RC} eval "for i=1,tonumber(ARGV[1]) do if not redis.call(\'rpoplpush\',KEYS[1],KEYS[2]) then break end end return 1" 2 q:notify q:done'
G2 = (KILL + '; cd /srv/lab && ' + MK2 + ' && (sh /srv/lab/replay.sh >/dev/null 2>&1 &) ; sleep 3; '
      f'm=$({RC} llen q:notify); d=$({RC} llen q:notify:dlq); '
      'ok=0; [ "$m" -le 100 ] && [ "$m" -ge 95 ] && [ "$d" = $((N - m + 30)) ] && pgrep -f ' + PAT + ' >/dev/null && ok=1; '
      'max=0; i=0; while [ $i -lt 40 ]; do i=$((i+1)); ' + DRAIN + ' 40 >/dev/null; sleep 0.3; '
      f'x=$({RC} llen q:notify); [ "$x" -gt $max ] && max=$x; '
      f'[ "$({RC} llen q:notify:dlq)" = 0 ] && ! pgrep -f ' + PAT + ' >/dev/null && break; done; '
      + DRAIN + ' 100000 >/dev/null; ' + KILL + '; '
      f'[ $ok = 1 ] && [ $max -le 100 ] && [ "$({RC} llen q:notify:dlq)" = 0 ] && [ "$({RC} lrange q:done 0 -1 | sort)" = "$(cat /var/tmp/.lab_all2)" ]')
b.nt('DLQ 를 한꺼번에 되돌리면 새 알림이 몇 분씩 밀린다: 본 큐를 보며 조금씩 되돌리기',
     '외부 서비스 장애로 실패한 알림이 DLQ `q:notify:dlq` 에 쌓였고, 장애는 끝났습니다. `/srv/lab/replay.sh` 는 DLQ 를 **한꺼번에** 본 큐 `q:notify` 로 옮기는데, '
     '그러면 그 뒤에 들어온 새 알림이 되돌린 메시지들 뒤에 줄을 서서 몇 분씩 늦게 나갑니다.\n\n'
     '`replay.sh` 를 고쳐서 **본 큐 길이가 100 미만일 때만** 메시지를 하나씩 옮기고, **100 이상이면 0.2초쯤 쉬었다가 다시 보게** 하세요. DLQ 가 비면 끝납니다. '
     '메시지를 잃거나 두 번 넣으면 안 되고, 옮기는 방법(`RPOPLPUSH`)은 지금 그대로 씁니다.\n\n'
     '- Redis 포트 6431. 본 큐에는 새 알림 30개가 있고 작업자는 지금 멈춰 있습니다. 확인: `sh /srv/lab/replay.sh &` 뒤 `redis-cli -p 6431 llen q:notify` (100 에서 멈춰 기다려야 합니다)\n'
     '- 채점은 본 큐를 꺼내 가는 작업자 흉내를 함께 돌리며, 본 큐가 100 을 넘는 순간이 있는지와 DLQ 가 끝까지 비는지 봅니다.',
     '하나 옮기기 전마다 본 큐 길이를 보고, 100 이상이면 잠깐 쉬었다가 다시 보는 반복을 안쪽에 하나 더 두면 됩니다. '
     '작업자는 본 큐를 꺼내 가므로, 기다리는 동안 새 알림이 먼저 처리되고 되돌리는 속도는 작업자의 여유만큼으로 저절로 맞춰집니다.',
     f"cat > /srv/lab/replay.sh <<'EOF'\n#!/bin/sh\nR=\"{RC}\"\nwhile [ \"$($R llen q:notify:dlq)\" -gt 0 ]; do\n"
     "  while [ \"$($R llen q:notify)\" -ge 100 ]; do sleep 0.2; done\n  $R rpoplpush q:notify:dlq q:notify > /dev/null\ndone\nEOF\n"
     f"sh /srv/lab/replay.sh & p=$!; sleep 2; {RC} llen q:notify; {RC} llen q:notify:dlq\n"
     f"# 작업자 흉내: 본 큐를 비우면 남은 DLQ 가 이어서 들어온다\n{RC} del q:notify; sleep 1; {RC} llen q:notify; kill $p 2>/dev/null || true\n\n"
     "# DLQ 를 한꺼번에 넣으면 새 메시지가 그 뒤에 줄을 선다. 본 큐 길이(또는 지연)를 보며 작업자의 남는 힘만큼만 넣으면 새 메시지의 약속을 지키면서 DLQ 도 끝난다. "
     "초당 몇 건으로 속도를 정해 두는 방법도 같은 생각이다",
     S2,
     [chk('본 큐가 100 을 넘지 않게 되돌리고, 작업자가 꺼내 가면 이어서 되돌려 DLQ 가 빈다(잃거나 겹친 메시지 없음)', G2)])

# ---------- 3 최대 한 번: 꺼내자마자 지우기
SEND3 = """#!/bin/sh
# 푸시 발송 흉내. 사용: sh send.sh 메시지   (고치지 않습니다)
echo "$1" >> /srv/lab/sent.log
n=$(( $(cat /srv/lab/.sends 2>/dev/null || echo 0) + 1 )); echo $n > /srv/lab/.sends
# 이 환경의 작업자는 가끔 죽는다(발송 직후, crash_at 에 적힌 번째 발송에서)
case " $(cat /srv/lab/crash_at 2>/dev/null) " in *" $n "*) kill -9 $(cat /srv/lab/worker.pid) 2>/dev/null ;; esac
"""
WORK3 = f"""#!/bin/sh
# 푸시 작업자. 메시지를 처리 중 목록으로 옮겨 두고 보낸 뒤 지운다
R="{RC}"
while :; do
  m=$($R rpoplpush q:push q:push:inflight)
  [ -n "$m" ] || break
  sh /srv/lab/send.sh "$m"
  $R lrem q:push:inflight 1 "$m" > /dev/null
done
"""
RUN3 = f"""#!/bin/sh
# 작업자를 돌리고, 작업자가 죽으면 처리 중 목록에 남은 메시지를 큐로 되돌린 뒤 다시 띄운다. 사용: sh /srv/lab/run_all.sh  (고치지 않습니다)
R="{RC}"; cd /srv/lab
i=0
while [ $i -lt 30 ]; do
  i=$((i + 1))
  while [ -n "$($R rpoplpush q:push:inflight q:push)" ]; do :; done
  [ "$($R llen q:push)" -gt 0 ] || break
  sh /srv/lab/worker.sh & echo $! > worker.pid; wait $!
done
"""
MK3 = (f'cd /srv/lab && rm -f sent.log .sends && {RC} del q:push q:push:inflight >/dev/null && N=$(( {RND} % 10 + 20 )) && '
       f'{FILL}q:push p{RND} $N 0 0 >/dev/null && {RC} lrange q:push 0 -1 | sort > /var/tmp/.lab_all3 && '
       'a=$(( ' + RND + ' % 5 + 2 )); echo "$a $((a + 5)) $((a + 11))" > crash_at')
S3 = setup([('send.sh', SEND3), ('worker.sh', WORK3), ('run_all.sh', RUN3)], MK3 + '\nmd5sum send.sh run_all.sh > /var/tmp/.lab_md5\n')
G3 = (KILL + '; ' + MK3 + ' && timeout 12 sh run_all.sh >/dev/null 2>&1; ' + KILL + '; '
      '[ -z "$(sort sent.log | uniq -d)" ] && [ "$(sort -u sent.log | comm -23 - /var/tmp/.lab_all3)" = "" ] && [ "$(sort -u sent.log | wc -l)" -ge $((N - 3)) ] && '
      f'[ "$({RC} llen q:push)" = 0 ] && [ "$({RC} llen q:push:inflight)" = 0 ]')
b.nt('같은 마케팅 푸시가 두 번 가서 항의가 온다: 꺼내자마자 지우기',
     '`/srv/lab/worker.sh` 는 마케팅 푸시를 큐 `q:push` 에서 **처리 중 목록**(`q:push:inflight`)으로 옮겨 두고, 보낸 뒤에 지웁니다. 작업자가 죽으면 `run_all.sh` 가 처리 중 목록에 남은 메시지를 큐로 되돌려 다시 보냅니다. '
     '결제처럼 잃으면 안 되는 작업에는 맞는 방식이지만, 이 환경의 작업자는 **보낸 직후에** 가끔 죽어서 같은 푸시가 두 번 갑니다. '
     '푸시는 두 번 가면 항의가 오고, 아주 드물게 못 받는 것은 괜찮습니다. 이 푸시 사업자는 요청 키(Idempotency-Key)로 중복을 걸러 주지 않습니다.\n\n'
     '`worker.sh` 만 고쳐서, 작업자가 언제 죽어도 **같은 푸시가 두 번 가지 않게** 하세요. 보내기 전에 죽어 그 푸시 하나를 잃는 것은 괜찮습니다. '
     '끝났을 때 `q:push` 와 `q:push:inflight` 는 비어 있어야 합니다. `send.sh` 와 `run_all.sh` 는 고치지 않습니다.\n\n'
     '- 해 보기: `sh /srv/lab/run_all.sh; sort /srv/lab/sent.log | uniq -d` (두 번 간 푸시가 보입니다). 다시 해 보려면 이 문제를 다시 시작하세요.',
     '처리 중 목록은 "보냈는지 모르는 메시지" 를 다시 보내기 위한 것입니다(최소 한 번). 다시 보내는 것이 더 나쁘다면, 큐에서 **꺼내는 순간 지워지는** 명령(`RPOP`)으로 가져온 뒤 보내면 됩니다(최대 한 번).',
     "cd /srv/lab\ncat > worker.sh <<'EOF'\n#!/bin/sh\nR=\"" + RC + "\"\nwhile :; do\n  m=$($R rpop q:push)\n  [ -n \"$m\" ] || break\n  sh /srv/lab/send.sh \"$m\"\ndone\nEOF\n"
     "sh run_all.sh; sort sent.log | uniq -d | wc -l; wc -l < sent.log\n\n"
     "# 최소 한 번(처리 중 목록·처리 뒤 확인)은 잃지 않는 대신 중복이 생기고, 최대 한 번(꺼내자마자 지움)은 중복이 없는 대신 드물게 잃는다. "
     "작업마다 어느 쪽이 덜 나쁜지로 고른다. 결제는 최소 한 번 + 받는 쪽 중복 제거, 마케팅 푸시나 자주 다시 오는 위치 갱신은 최대 한 번",
     S3,
     [chk('작업자가 죽어도 같은 푸시가 두 번 가지 않고, 큐와 처리 중 목록이 빈다', G3),
      chk('send.sh 와 run_all.sh 는 그대로다', 'cd /srv/lab && md5sum -c --quiet /var/tmp/.lab_md5')])

# ---------- 4 한 계좌 이벤트를 묶어 한 번에 쓰기
APPLY4 = f"""#!/bin/sh
# 원장 DB 에 한 번 쓰기(흉내). 사용: sh /srv/lab/apply.sh 계좌 금액합 마지막순번   (고치지 않습니다)
# 쓸 때마다 0.2초의 고정 비용이 든다. 계좌마다 순번이 앞으로만 가야 한다(누적 잔액 계산이라 순서가 중요)
R="{RC}"
last=$($R get last:$1); last=${{last:-0}}
if [ "$3" -le "$last" ]; then echo "순서 어긋남: $1 $3 <= $last" >> /srv/lab/error.log; exit 1; fi
sleep 0.2
$R incrby bal:$1 "$2" > /dev/null; $R set last:$1 "$3" > /dev/null
echo "$1 $2 $3" >> /srv/lab/calls.log
"""
WORK4 = f"""#!/bin/sh
# 파티션 3 의 작업자. 이벤트를 하나씩 꺼내 원장에 쓴다. 큐가 비면 끝난다. 사용: sh /srv/lab/worker.sh
# 이벤트: 순번:계좌:금액 (예: 17:acc-7:-3000). 맨 앞이 가장 먼저 들어온 이벤트다
R="{RC}"; cd /srv/lab
while :; do
  e=$($R lpop p:3)
  [ -n "$e" ] || break
  seq=${{e%%:*}}; rest=${{e#*:}}; acc=${{rest%%:*}}; amt=${{rest#*:}}
  sh apply.sh "$acc" "$amt" "$seq"
done
"""
# 이벤트 200개 안팎: 한 계좌(acc-hot)가 70% 쯤. 기대 잔액·마지막 순번도 함께 쓴다
MK4 = (f'cd /srv/lab && rm -f calls.log error.log && {RC} flushall >/dev/null && '
       "awk -v s=" + RND + " -v n=$(( " + RND + " % 40 + 180 )) 'BEGIN{srand(s); for(i=1;i<=n;i++){a=(rand()<0.7)?\"acc-hot\":\"acc-\" (1+int(rand()*4)); "
       "v=(rand()<0.6)?(1+int(rand()*50))*100:-(1+int(rand()*30))*100; print i \":\" a \":\" v > \"/var/tmp/.lab_ev4\"; b[a]+=v; l[a]=i} "
       "for(a in b) print a, b[a], l[a] > \"/var/tmp/.lab_exp4\"}' && "
       f"{RC} rpush p:3 $(cat /var/tmp/.lab_ev4) >/dev/null")
S4 = setup([('apply.sh', APPLY4), ('worker.sh', WORK4)], MK4 + '\nmd5sum apply.sh > /var/tmp/.lab_md5\n')
G4 = (KILL + '; ' + MK4 + ' && t0=$(date +%s) && timeout 12 sh worker.sh >/dev/null 2>&1; ' + KILL + '; '
      f'[ "$({RC} llen p:3)" = 0 ] && [ ! -s error.log ] && '
      'k=$(wc -l < /var/tmp/.lab_exp4) && n=$(wc -l < /var/tmp/.lab_ev4) && [ "$(wc -l < calls.log)" -le $(( (n + 49) / 50 * k )) ] && '
      f'while read a v l; do [ "$({RC} get bal:$a)" = "$v" ] && [ "$({RC} get last:$a)" = "$l" ] || exit 1; done < /var/tmp/.lab_exp4')
b.nt('한 계좌에 몰린 이벤트 때문에 파티션 3 만 한참 밀린다: 묶어서 한 번에 쓰기',
     '계좌 번호를 키로 나눈 이벤트 큐에서, 법인 계좌 `acc-hot` 하나가 이벤트의 70% 를 만들어 파티션 3(`p:3`)만 계속 밀립니다. 같은 계좌의 이벤트는 순서대로 적용해야 해서(누적 잔액) 키를 쪼갤 수 없습니다. '
     '작업자 `/srv/lab/worker.sh` 는 이벤트마다 원장 쓰기(`apply.sh`, 한 번에 0.2초)를 불러 200개에 40초가 걸립니다.\n\n'
     '`worker.sh` 를 고쳐서 이벤트를 **한 번에 최대 50개씩** 가져와, **계좌마다 금액을 더해 그 묶음에서 한 번만** `apply.sh 계좌 금액합 마지막순번` 을 부르게 하세요. '
     '마지막 순번은 그 묶음에서 그 계좌의 가장 늦은 이벤트 순번입니다. 큐가 비면 끝나고, 잔액과 계좌별 마지막 순번이 하나씩 적용한 것과 같아야 합니다. `apply.sh` 는 고치지 않습니다.\n\n'
     '- Redis 포트 6431. 이벤트는 `순번:계좌:금액`(예: `17:acc-hot:-3000`)이고 맨 앞이 가장 먼저 들어온 것입니다. 이 파티션은 작업자 하나만 읽습니다.\n'
     '- 확인: `time sh /srv/lab/worker.sh; redis-cli -p 6431 mget bal:acc-hot last:acc-hot` (채점은 새 이벤트로 12초 안에 끝나는지 봅니다)',
     '앞에서 최대 50개를 꺼내지 않고 읽는 명령(`LRANGE`)과, 적용한 뒤 읽은 만큼 앞에서 잘라 내는 명령(`LTRIM`)을 함께 쓰면 됩니다(작업자가 하나라 읽기와 지우기 사이에 끼어들 것이 없습니다). '
     '계좌별 합과 마지막 순번은 awk 에서 `:` 로 나눈 칸을 계좌별 배열에 더하고 덮어쓰면 묶음마다 한 번에 구할 수 있습니다.',
     "cd /srv/lab\ncat > worker.sh <<'EOF'\n#!/bin/sh\nR=\"" + RC + "\"; cd /srv/lab\nwhile :; do\n  b=$($R lrange p:3 0 49)\n  [ -n \"$b\" ] || break\n"
     "  n=$(echo \"$b\" | wc -l)\n  echo \"$b\" | awk -F: '{s[$2]+=$3; l[$2]=$1} END{for (a in s) print a, s[a], l[a]}' | while read a s l; do sh apply.sh \"$a\" \"$s\" \"$l\"; done\n"
     "  $R ltrim p:3 $n -1 > /dev/null\ndone\nEOF\n"
     "s=$(date +%s); sh worker.sh; echo \"$(( $(date +%s) - s ))초\"; wc -l < calls.log; " + RC + " mget bal:acc-hot last:acc-hot\n\n"
     "# 한 키에 몰린 부하는 파티션을 늘려도 한 소비자에게 간다. 순서가 필요해 키를 쪼갤 수 없으면 건당 비용을 줄인다: "
     "같은 키의 이벤트를 순서대로 접어(더해) 한 번에 쓰면 쓰기 횟수가 이벤트 수가 아니라 '묶음 × 계좌 수' 가 된다. 묶음을 적용한 뒤에 지우므로 도중에 죽으면 그 묶음을 다시 읽는데, "
     "apply.sh 의 순번 검사가 이미 적용한 묶음을 걸러 준다",
     S4,
     [chk('새 이벤트 200여 개를 12초 안에 처리하고, 잔액·마지막 순번이 맞고 쓰기 횟수가 묶음 × 계좌 수 이하다', G4),
      chk('apply.sh 는 그대로다', 'cd /srv/lab && md5sum -c --quiet /var/tmp/.lab_md5')])

# ---------- 5 약속 못 지킬 주문은 받지 않기
ENQ5 = f"""#!/bin/sh
# 주문 접수. 사용: sh /srv/lab/enqueue.sh 주문번호
# 큐 q:orders 맨 뒤에 넣고 접수 응답을 낸다. 작업자의 최근 처리 속도(초당 건수)는 stat:rate 에 있다
R="{RC}"
$R rpush q:orders "$1" > /dev/null
echo "접수됨"
"""
S5 = setup([('enqueue.sh', ENQ5)], f'{RC} set stat:rate 4 >/dev/null\n{FILL}q:orders o 3100 0 0 >/dev/null\n')
# 채점: 처리 속도 r, 큐 길이를 (약속 안·딱 600초·600초 초과) 세 경우로 바꿔 본다
CASE5 = ('n={len}; {RC} del q:orders >/dev/null; {RC} set stat:rate $r >/dev/null; [ $n -gt 0 ] && {FILL}q:orders o $n 0 0 >/dev/null; '
         'id=n{RND}; out=$(sh /srv/lab/enqueue.sh $id); rc=$?; L=$({RC} llen q:orders); T=$({RC} lindex q:orders -1); ')
def case5(length, accept):
    s = CASE5.format(RC=RC, FILL=FILL, RND=RND, len=length)
    if accept:
        return s + '[ $rc = 0 ] && [ "$out" = "접수됨 예상대기 $(( (n + r - 1) / r ))초" ] && [ "$L" = $((n + 1)) ] && [ "$T" = "$id" ]'
    return s + '[ $rc = 1 ] && [ "$out" = busy ] && [ "$L" = $n ]'
G5 = 'r=$(( ' + RND + ' % 9 + 3 )); a=$(( r * (' + RND + ' % 599) + 1 + ' + RND + ' % (r - 1) )); '   # r 의 배수가 아니게(내림 나눗셈이면 1 작게 나온다)
b.nt('10분 안에 처리한다고 약속했으니, 그보다 오래 기다릴 주문은 받지 않기',
     '`/srv/lab/enqueue.sh 주문번호` 는 주문을 큐 `q:orders` 에 넣고 "접수됨" 이라고 답합니다. 사용자에게는 **접수 뒤 10분(600초) 안에 처리**된다고 안내하는데, '
     'DB 한계로 작업자의 처리 속도가 유입보다 느린 날에는 큐가 끝없이 길어져 약속을 못 지킵니다.\n\n'
     '`enqueue.sh` 를 고쳐서 넣기 전에 **예상 대기(초) = 지금 큐 길이 ÷ 처리 속도(소수점 아래 올림)** 를 계산하고,\n\n'
     '- 예상 대기가 **600 이하**면 지금처럼 맨 뒤에 넣고 `접수됨 예상대기 N초` 를 출력, 종료 코드 0\n'
     '- **600 을 넘으면** 넣지 말고 `busy` 를 출력, 종료 코드 1 (보내는 쪽은 "잠시 후 다시" 를 안내합니다)\n\n'
     '로 바꾸세요. 처리 속도(초당 건수, 정수)는 작업자가 계속 갱신하는 키 `stat:rate` 에 있습니다(Redis 포트 6431).\n\n'
     '- 확인: `sh /srv/lab/enqueue.sh 1; redis-cli -p 6431 get stat:rate; redis-cli -p 6431 llen q:orders`',
     '정수 나눗셈의 올림은 `$(( (len + rate - 1) / rate ))` 입니다. 길이 상한을 숫자로 박아 두면 처리 속도가 바뀔 때 맞지 않으니, 부를 때마다 `stat:rate` 를 읽어 계산합니다.',
     "cat > /srv/lab/enqueue.sh <<'EOF'\n#!/bin/sh\nR=\"" + RC + "\"\nlen=$($R llen q:orders); rate=$($R get stat:rate)\n"
     "wait=$(( (len + rate - 1) / rate ))\nif [ $wait -gt 600 ]; then echo busy; exit 1; fi\n"
     "$R rpush q:orders \"$1\" > /dev/null\necho \"접수됨 예상대기 ${wait}초\"\nEOF\n"
     "sh /srv/lab/enqueue.sh 1; echo $?\n\n"
     "# 들어오는 양이 처리 속도보다 많으면 큐는 줄지 않는다. '처리 속도 × 약속 시간' 을 넘는 주문은 받아 두어도 약속을 못 지키니, "
     "입구에서 바로 거절해 보내는 쪽이 늦추거나 다른 길을 찾게 한다(백프레셔). 받은 주문에는 예상 대기를 알려 주면 같은 요청을 다시 넣지 않는다",
     S5,
     [chk('약속 안이면 예상 대기를 알려 주고 맨 뒤에 넣는다', G5 + case5('$a', True)),
      chk('예상 대기가 딱 600초면 받는다', 'r=$(( ' + RND + ' % 9 + 3 )); ' + case5('$((r * 600))', True)),
      chk('600초를 넘으면 busy 와 종료 코드 1 이고 넣지 않는다', 'r=$(( ' + RND + ' % 9 + 3 )); ' + case5('$((r * 600 + 1 + ' + RND + ' % (r - 1)))', False))])

# ---------- 퀴즈
b.choice('꺼내자마자 지우는 작업자가 치르는 대가',
         '3번 실습처럼 마케팅 푸시 작업자를 "꺼내자마자 지우고 보낸다" 로 바꿨습니다. 같은 방식을 결제 반영 작업자에도 쓰자는 의견이 나왔습니다. 무엇이 문제일까요?',
         '작업자가 꺼낸 직후, 보내기 전에 죽으면 그 메시지는 어디에 남는지 따라가 보세요.',
         ['꺼낸 뒤 반영하기 전에 작업자가 죽으면 그 결제는 어디에도 남지 않는다',
          '꺼내자마자 지우면 결제가 두 번 반영되는 일이 오히려 더 자주 생기게 된다',
          'RPOP 은 RPOPLPUSH 보다 훨씬 느려서 결제 처리량이 크게 떨어지게 된다',
          '작업자가 하나일 때는 문제가 없고 작업자를 여럿 띄울 때만 문제가 생긴다'], 0,
         '꺼내자마자 지우면 작업자가 처리 도중 죽었을 때 그 메시지는 큐에도 처리 중 목록에도 없어 사라집니다(최대 한 번). 결제는 누락이 매출 손실이라 '
         '처리 중 목록(또는 처리 뒤 확인)으로 최소 한 번 전달하고, 중복은 결제번호로 받는 쪽에서 거릅니다. 지우는 방식은 중복이 생기지 않는 쪽이고, '
         'RPOP 과 RPOPLPUSH 의 속도 차이는 거의 없으며, 작업자가 하나여도 죽는 순간 유실이 생깁니다.')

b.fill('가장 오래 기다린 메시지 읽기',
       '생산자가 `RPUSH` 로 맨 뒤에 넣고 작업자가 `LPOP` 으로 맨 앞에서 꺼내는 큐 `q:video` 에서, 꺼내지 않고 가장 오래 기다린 메시지만 보려 합니다. 빈칸을 고르세요.',
       '다음에 꺼내질 메시지가 리스트의 어느 끝에 있는지 생각해 보세요.',
       'redis-cli LINDEX q:video {0}',
       ['0', '-1', '1', 'LLEN'], [0],
       '작업자가 맨 앞(`LPOP`)에서 꺼내므로 다음에 꺼내질, 곧 가장 오래 기다린 메시지는 위치 `0` 입니다. `-1` 은 맨 뒤, 곧 방금 들어온 가장 새 메시지입니다. '
       '`1` 은 두 번째로 오래된 메시지이고, `LLEN` 은 위치가 아니라 길이를 세는 명령입니다. 넣는 쪽이 `LPUSH`, 꺼내는 쪽이 `RPOP` 인 큐라면 반대로 `-1` 이 가장 오래된 메시지입니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import plain
plain(b, {
    1: '''# 큐의 길이 대신, 맨 앞 메시지가 들어온 시각부터 지금까지 몇 초인지(age)를 기준과 비교한다. 메시지는 "시각:..." 모양이라 ${m%%:*} 로 시각만 떼어 낸다
```edit /srv/lab/check_queues.sh
 R="redis-cli -p 6431"
+now=$(date +%s)
 grep -v '^#' /srv/lab/limits.txt | while read name limit; do
   [ -n "$name" ] || continue
-  len=$($R llen q:$name)
-  if [ "$len" -gt 1000 ]; then st=ALERT; else st=OK; fi
-  echo "$name $len $st"
+  m=$($R lindex q:$name 0)
+  if [ -n "$m" ]; then age=$((now - ${m%%:*})); else age=0; fi
+  if [ $age -gt $limit ]; then st=ALERT; else st=OK; fi
+  echo "$name $age $st"
 done
```

sh /srv/lab/check_queues.sh

# 같은 길이도 처리 속도에 따라 몇 초일 수도 몇십 분일 수도 있다. 사용자가 겪는 것은 '기다린 시간' 이라 가장 오래된 메시지의 나이를 안내한 처리 시간에 맞춰 경보한다(SQS 의 ApproximateAgeOfOldestMessage). 길이 상한은 메모리 보호용으로 따로 둔다''',
    2: '''# 하나씩 되돌리기 전에, 본 큐가 100개 아래로 내려갈 때까지 기다린다
```edit /srv/lab/replay.sh
 while [ "$($R llen q:notify:dlq)" -gt 0 ]; do
+  while [ "$($R llen q:notify)" -ge 100 ]; do sleep 0.2; done
   $R rpoplpush q:notify:dlq q:notify > /dev/null
```

sh /srv/lab/replay.sh & p=$!; sleep 2; redis-cli -p 6431 llen q:notify; redis-cli -p 6431 llen q:notify:dlq
# 작업자 흉내: 본 큐를 비우면 남은 DLQ 가 이어서 들어온다
redis-cli -p 6431 del q:notify; sleep 1; redis-cli -p 6431 llen q:notify; kill $p 2>/dev/null || true

# DLQ 를 한꺼번에 넣으면 새 메시지가 그 뒤에 줄을 선다. 본 큐 길이(또는 지연)를 보며 작업자의 남는 힘만큼만 넣으면 새 메시지의 약속을 지키면서 DLQ 도 끝난다. 초당 몇 건으로 속도를 정해 두는 방법도 같은 생각이다''',
    3: '''# 처리 중 목록(inflight)에 옮겨 두지 말고 큐에서 바로 꺼낸다(RPOP). 보낸 뒤 목록에서 지우던 줄도 뺀다. 도중에 죽으면 그 메시지는 잃지만 두 번 보내지는 않는다
```edit /srv/lab/worker.sh
 while :; do
-  m=$($R rpoplpush q:push q:push:inflight)
+  m=$($R rpop q:push)
   [ -n "$m" ] || break
   sh /srv/lab/send.sh "$m"
-  $R lrem q:push:inflight 1 "$m" > /dev/null
 done
```

cd /srv/lab && sh run_all.sh; sort sent.log | uniq -d | wc -l; wc -l < sent.log

# 최소 한 번(처리 중 목록·처리 뒤 확인)은 잃지 않는 대신 중복이 생기고, 최대 한 번(꺼내자마자 지움)은 중복이 없는 대신 드물게 잃는다. 작업마다 어느 쪽이 덜 나쁜지로 고른다. 결제는 최소 한 번 + 받는 쪽 중복 제거, 마케팅 푸시나 자주 다시 오는 위치 갱신은 최대 한 번''',
    5: '''# 큐 길이를 초당 처리 건수로 나눠 예상 대기를 구하고, 600초를 넘으면 받지 않는다. (길이 + 속도 - 1) / 속도 는 나눗셈의 올림이다
```edit /srv/lab/enqueue.sh
 R="redis-cli -p 6431"
+len=$($R llen q:orders); rate=$($R get stat:rate)
+wait=$(( (len + rate - 1) / rate ))
+if [ $wait -gt 600 ]; then echo busy; exit 1; fi
 $R rpush q:orders "$1" > /dev/null
-echo "접수됨"
+echo "접수됨 예상대기 ${wait}초"
```

sh /srv/lab/enqueue.sh 1; echo $?

# 들어오는 양이 처리 속도보다 많으면 큐는 줄지 않는다. '처리 속도 × 약속 시간' 을 넘는 주문은 받아 두어도 약속을 못 지키니, 입구에서 바로 거절해 보내는 쪽이 늦추거나 다른 길을 찾게 한다(백프레셔). 받은 주문에는 예상 대기를 알려 주면 같은 요청을 다시 넣지 않는다'''
})

# 뼈대에서 핵심 줄만 채우기 (skel_sol.py)
from skel_sol import skel
skel(b, {
    4: dict(file='/srv/lab/worker.sh', runs=['s=$(date +%s); sh /srv/lab/worker.sh; echo "$(( $(date +%s) - s ))초"; redis-cli -p 6431 mget bal:acc-hot last:acc-hot'], desc=[('- 확인: `time sh /srv/lab/worker.sh;', '- 세 곳을 모두 채운 뒤 돌리세요. 덜 채운 채 돌리면 적용하지 않은 이벤트가 큐에서 사라질 수 있습니다. 그랬다면 문제를 다시 여세요.\n- 확인: `time sh /srv/lab/worker.sh;')], buttons=['redis-cli -p 6431 llen p:3; wc -l < /srv/lab/calls.log; redis-cli -p 6431 mget bal:acc-hot last:acc-hot'], hint='`LRANGE p:3 0 49` 는 앞의 50개를 꺼내지 않고 읽고, `LTRIM p:3 50 -1` 은 앞의 50개를 잘라 냅니다. awk 에서 배열의 한 칸에 더하기는 `sum[$2] += $3`, 덮어쓰기는 `last[$2] = $1` 입니다.', code=r'''
#!/bin/sh
# 파티션 3 의 작업자. 이벤트를 묶어 원장에 쓴다. 큐가 비면 끝난다. 사용: sh /srv/lab/worker.sh
# 이벤트: 순번:계좌:금액 (예: 17:acc-7:-3000). 맨 앞이 가장 먼저 들어온 이벤트다
R="redis-cli -p 6431"; cd /srv/lab
while :; do
  #[ p:3 의 앞에서 최대 50개를 꺼내지 않고 읽어 b 에 담는다(LRANGE 키 시작 끝, 0부터 세고 끝도 들어간다)
  #| b=
  b=$($R lrange p:3 0 49)
  #]
  [ -n "$b" ] || break
  n=$(echo "$b" | wc -l)                               # 읽은 이벤트 수
  # awk 가 "계좌 금액합 마지막순번" 을 계좌마다 한 줄씩 찍고, 줄마다 apply.sh 를 한 번 부른다
  echo "$b" | awk -F: '
    {
      #[ $1 = 순번, $2 = 계좌, $3 = 금액이다. sum[계좌] 에 금액을 더하고, last[계좌] 에는 순번을 덮어쓴다
      #> 앞에서부터 읽으므로 마지막에 덮어쓴 순번이 가장 늦은 순번이다
      sum[$2] += $3; last[$2] = $1
      #]
    }
    END {for (a in sum) print a, sum[a], last[a]}' | while read a s l; do sh apply.sh "$a" "$s" "$l"; done
  #[ 적용한 n 개를 큐의 앞에서 잘라 낸다(LTRIM 키 남길시작 -1)
  #> 적용한 뒤에 지워야 중간에 죽어도 이벤트를 잃지 않는다
  #| break
  $R ltrim p:3 $n -1 > /dev/null
  #]
done
'''),
})

if __name__ == '__main__':
    preview(b)
