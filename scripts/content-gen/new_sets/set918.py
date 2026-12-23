import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 918: 장애 감지와 주 서버 전환 첫 실습 (시스템 설계 단원 96, 2026-12-03 사용자: "하나하나 추가", "깊지만 실습이 없다면 ... 실습을 추가").
# 범위: docs/specs/spec_system_design_category.md "단원 추가 2 (2026-12-03)" 5번 행. 쉬운 실습 규칙(26회차): 과제 하나에 개념 하나, 첫 문장이 할 일, 힌트가 명령을 짚음, 풀이 1~3줄(1번은 짧은 스크립트).
# 주 서버 6410, 복제본 6411 (Redis 6.0). 샌드박스 etude-linux: sh=dash, redis-server 있음, python3·jq 없음.
# 비교한 세트:
#  - 916·917(판단 퀴즈): 1 연달아 실패할 때만 판정(916:1), 2 돌아온 옛 주인을 복제본으로(917:2·8), 3 쓰기 하나를 복제본에 확인받기(917:6·7)를 손으로 한다. 퀴즈 보기 문장은 다시 쓰지 않는다.
#  - 564(Redis 수동 승격 실습, 564:6 은 돌아온 옛 서버를 REPLICAOF 로 붙임): 5번 빈칸도 REPLICAOF 를 묻지 않고 감시의 시간 한도(timeout)를 묻는다(Codex 재검토 3). 2번은 켠 뒤 붙이는 사이 주인으로 쓰기를 받는 틈을 없애, 켜는 순간부터 복제본이게 하는 것이 중심이다(Codex 재검토 1: 564:6 과 겹침).
#  - 968(Sentinel 실습): Sentinel 설정·투표는 다루지 않는다. 1번은 판정 스크립트의 연속 실패 수만 다룬다.
# 새 각도: 1 연속 실패 수로 판정 2 돌아온 옛 주인을 새 주인의 복제본으로 3 WAIT 로 쓰기 하나 확인
# 학습자는 root. 경로는 모두 절대 경로.

def put(path, text):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"

P1, P2 = 6410, 6411
R1, R2 = f'redis-cli -p {P1}', f'redis-cli -p {P2}'

def start(port):
    return (f"redis-server --port {port} --bind 127.0.0.1 --save '' --appendonly no --dir /tmp --daemonize yes >/dev/null; "
            f"i=0; while ! redis-cli -p {port} ping >/dev/null 2>&1 && [ $i -lt 100 ]; do sleep 0.1; i=$((i+1)); done; ")

def stop(port):
    return f"redis-cli -p {port} shutdown nosave >/dev/null 2>&1; i=0; while redis-cli -p {port} ping >/dev/null 2>&1 && [ $i -lt 50 ]; do sleep 0.1; i=$((i+1)); done; "

# 복제본(6411)이 주 서버(6410)를 따라가게 하고 연결될 때까지 기다린다
LINK = (f"{R2} replicaof 127.0.0.1 {P1} >/dev/null; i=0; until {R2} info replication | grep -q 'master_link_status:up' || [ $i -gt 100 ]; do sleep 0.1; i=$((i+1)); done; ")

def up(t, files, extra=''):
    D = f'/srv/lab/{t}'
    return (stop(P1) + stop(P2) + f"rm -rf {D}; mkdir -p {D}; " + start(P1) + start(P2) + LINK
            + '; '.join(put(f'{D}/{n}', x) for n, x in files)
            + '; chmod +x ' + ' '.join(f'{D}/{n}' for n, _ in files) + (('; ' + extra) if extra else ''))

b = SetBuilder(918, '장애 감지와 주 서버 전환 첫 실습: 한 번 끊겨도 죽었다는 감시, 주인으로 돌아온 옛 서버, 복제본이 받았는지 모르는 승인',
               'Redis 주 서버와 복제본을 두고, 한 번만 응답이 없어도 죽었다고 판정하는 감시, 전환 뒤 다시 켜면 주인으로 돌아오는 옛 서버, 복제본이 받았는지 확인하지 않고 끝내는 결제 승인을 직접 겪습니다. '
               '연달아 실패할 때만 판정하게 하고, 옛 서버를 새 주인의 복제본으로 붙이고, 승인 쓰기를 WAIT 로 확인하게 고칩니다.',
               'linux', '시스템 설계', 96, 860, '🚨',
               [{"title": "Designing Data-Intensive Applications 5장: 복제 - 리더 장애 처리 (Kleppmann)", "url": "https://dataintensive.net/"},
                {"title": "Redis 명령: REPLICAOF", "url": "https://redis.io/docs/latest/commands/replicaof/"},
                {"title": "Redis 명령: WAIT", "url": "https://redis.io/docs/latest/commands/wait/"}], 918)
b.use_case = '주 서버 감시 스크립트와 전환 뒤 정리 절차를 고쳐, 잘못된 판정과 두 주인, 확인 안 된 쓰기를 막을 수 있어요.'

# ---------------------------------------------------------------- 1 연달아 실패할 때만 판정
CHECK1 = ("#!/bin/sh\n# 주 서버 감시. 1초마다 한 번씩 돌린다. 결과는 status 에 UP 또는 DOWN. 사용: check.sh\n"
          "D=/srv/lab/f1\n"
          f"R=\"{R1}\"\n"
          "if [ \"$($R ping 2>/dev/null)\" = PONG ]; then\n"
          "  echo UP > $D/status\n"
          "else\n"
          "  echo DOWN > $D/status\n"
          "fi\n")
S1 = up('f1', [('check.sh', CHECK1)], "echo UP > /srv/lab/f1/status; echo 0 > /srv/lab/f1/fails")
W1 = '/srv/lab/f1/check.sh'
F1 = '/srv/lab/f1'
INIT1 = f'echo UP > {F1}/status; echo 0 > {F1}/fails; ' + start(P1)
RUN1 = f'{W1} >/dev/null 2>&1; '
ST1 = f'"$(cat {F1}/status)"'
b.nt('주 서버가 한 번만 응답하지 않아도 죽었다고 판정한다',
     f'`{W1}` 를 고쳐서 **응답 없음이 3번 연달아 나올 때만 `DOWN` 으로 바꾸게** 하세요. 한 번이라도 응답하면 `UP` 이고 연속 실패 수는 0 으로 돌아갑니다.\n\n'
     f'- 연속 실패 수는 `{F1}/fails` 파일에 숫자로 둡니다(처음에는 0). 1초 안에 `PONG` 이 오지 않으면 실패로 셉니다. 서버가 연결은 받고 응답만 멈춘 경우도 있습니다.\n'
     f'- 지금 상태 확인: `{R1} shutdown nosave; {W1}; cat {F1}/status` (한 번 만에 `DOWN` 입니다. 다시 켜기: `redis-server --port {P1} --save \'\' --daemonize yes`)\n'
     '- 채점은 주 서버를 껐다 켜거나 몇 초 멈추게 하며 감시를 여러 번 돌려 봅니다.',
     '실패하면 `fails` 의 숫자에 1 을 더해 다시 쓰고(`n=$(( $(cat 파일) + 1 ))`), 3 이상일 때만 `DOWN` 을 씁니다. 성공하면 `fails` 에 0 을 씁니다. 응답을 1초만 기다리려면 `timeout 1 redis-cli ...` 처럼 앞에 `timeout` 을 붙입니다.',
     f"cat > {W1} <<'EOF'\n"
     "#!/bin/sh\n"
     "D=/srv/lab/f1\n"
     f"R=\"{R1}\"\n"
     "if [ \"$(timeout 1 $R ping 2>/dev/null)\" = PONG ]; then\n"
     "  echo 0 > $D/fails; echo UP > $D/status\n"
     "else\n"
     "  n=$(( $(cat $D/fails 2>/dev/null || echo 0) + 1 )); echo $n > $D/fails\n"
     "  [ $n -ge 3 ] && echo DOWN > $D/status\n"
     "fi\n"
     "EOF\n"
     f"{R1} shutdown nosave; for i in 1 2 3; do {W1}; cat {F1}/status; done\n\n"
     "# 한 번의 무응답은 잠깐의 멈춤일 수 있다. 연달아 실패할 때만 판정하면 오판이 줄고, 대신 판정이 그만큼 늦어진다",
     S1, [chk('두 번 연달아 응답이 없어도 아직 UP 이다',
              INIT1 + stop(P1) + RUN1 + RUN1 + f'[ {ST1} = UP ] && [ "$(cat {F1}/fails)" = 2 ]'),
          chk('세 번 연달아 응답이 없으면 DOWN 이다',
              INIT1 + stop(P1) + RUN1 + RUN1 + RUN1 + f'[ {ST1} = DOWN ]'),
          chk('연결은 되지만 응답이 멈춘 주 서버도 1초 만에 실패로 세어 세 번이면 DOWN 이다',
              INIT1 + f'{{ {R1} debug sleep 6 >/dev/null 2>&1 & }}; sleep 0.3; s=$(date +%s%N); ' + RUN1 + f'e=$(date +%s%N); f1=$(cat {F1}/fails); ' + RUN1 + RUN1 + f's3={ST1}; wait; [ "$f1" = 1 ] && [ $(( (e - s) / 1000000 )) -le 1400 ] && [ "$s3" = DOWN ]'),
          chk('중간에 한 번 응답하면 연속 실패 수를 다시 센다',
              INIT1 + stop(P1) + RUN1 + RUN1 + start(P1) + RUN1 + f's1={ST1}; z=$(cat {F1}/fails); ' + stop(P1) + RUN1 + RUN1 + f's2={ST1}; ' + RUN1 + f's3={ST1}; ' + start(P1) + RUN1
              + f'[ "$s1" = UP ] && [ "$z" = 0 ] && [ "$s2" = UP ] && [ "$s3" = DOWN ] && [ {ST1} = UP ]')])

# ---------------------------------------------------------------- 2 돌아온 옛 주인을 복제본으로
REJOIN2 = ("#!/bin/sh\n# 전환 뒤 옛 주 서버(6410)를 다시 켠다. 지금 주인은 6411 이다. 사용: rejoin.sh\n"
           f"redis-server --port {P1} --bind 127.0.0.1 --save '' --appendonly no --dir /tmp --daemonize yes\n")
# 전환이 끝난 상태: 6411 이 주인, 6410 은 꺼져 있다
FAILED2 = (f"{R2} replicaof no one >/dev/null; " + stop(P1))
S2 = up('f2', [('rejoin.sh', REJOIN2)], FAILED2)
W2 = '/srv/lab/f2/rejoin.sh'
b.nt('전환 뒤 다시 켠 옛 주 서버가 주인으로 돌아온다',
     f'`{W2}` 를 고쳐서 **옛 주 서버(6410)가 켜지는 순간부터 새 주인(6411)의 복제본이게** 하세요. 주인으로 먼저 켜진 뒤 붙이면, 그 사이 옛 주소로 오는 쓰기를 받아 두 주인이 잠깐 생깁니다.\n\n'
     f'- 지금 상태 확인: `{W2}; {R1} role; {R2} role` (둘 다 `master` 라 두 주인이 생깁니다)\n'
     '- 채점은 6410 을 끄고 스크립트를 돌린 뒤, 6411 에 쓴 값이 6410 에 따라오는지, 6410 이 켜진 뒤 `REPLICAOF` 명령을 받은 적이 있는지(`INFO commandstats`) 봅니다.',
     '켠 뒤에 `REPLICAOF` 를 보내지 말고, 켜는 명령에 `--replicaof 주소 포트` 를 붙이면 처음부터 복제본으로 켜집니다.',
     f"sed -i 's/--daemonize yes$/--daemonize yes --replicaof 127.0.0.1 {P2}/' {W2}\n"
     f"{R1} shutdown nosave; {W2}; sleep 1; {R1} role | head -3\n\n"
     "# 전환 뒤 돌아온 옛 주인은 주인으로 켜지면 안 되고, 새 주인을 따라가는 복제본으로 붙어야 한다. 그래야 쓰기가 한 곳으로만 간다",
     S2, [chk('다시 켠 6410 이 6411 의 복제본이다',
              FAILED2 + f'{W2} >/dev/null 2>&1; i=0; until {R1} ping >/dev/null 2>&1 || [ $i -gt 50 ]; do sleep 0.1; i=$((i+1)); done; '
              f'{R1} role | head -1 | grep -qx slave && {R1} role | sed -n 3p | grep -qx {P2}'),
          chk('켜진 뒤 REPLICAOF 로 붙이지 않고 처음부터 복제본으로 켠다',
              FAILED2 + f'{W2} >/dev/null 2>&1; i=0; until {R1} ping >/dev/null 2>&1 || [ $i -gt 50 ]; do sleep 0.1; i=$((i+1)); done; sleep 0.3; '
              f'{R1} role | head -1 | grep -qx slave && ! {R1} info commandstats | grep -qE "^cmdstat_(replicaof|slaveof):"'),
          chk('6411 에 쓴 값이 6410 에 따라온다',
              FAILED2 + f'{W2} >/dev/null 2>&1; k=v$(date +%N); i=0; until {R1} info replication 2>/dev/null | grep -q "master_link_status:up" || [ $i -gt 100 ]; do sleep 0.1; i=$((i+1)); done; '
              f'{R2} set rj $k >/dev/null; i=0; until [ "$({R1} get rj)" = "$k" ] || [ $i -gt 50 ]; do sleep 0.1; i=$((i+1)); done; [ "$({R1} get rj)" = "$k" ]')])

# ---------------------------------------------------------------- 3 WAIT 로 확인
APPROVE3 = ("#!/bin/sh\n# 결제 승인 기록. 주 서버 6410 에 쓴다. 사용: approve.sh 결제번호\n"
            f"R=\"{R1}\"\n"
            "$R hset pay:$1 state approved >/dev/null\n"
            "echo \"승인 $1\"\n")
S3 = up('f3', [('approve.sh', APPROVE3)])
W3 = '/srv/lab/f3/approve.sh'
RELINK3 = LINK
b.nt('복제본이 받았는지 모른 채 승인을 끝낸다',
     f'`{W3}` 를 고쳐서 **승인 쓰기를 복제본 하나가 200ms 안에 받았을 때만 `승인 번호` 를 출력하게** 하세요. 받지 못했으면 `확인 필요 번호` 를 출력하고 종료 코드 1 로 끝냅니다. 쓴 값은 지우지 않습니다. `HSET` 자체가 실패하면 `쓰기 실패 번호` 를 출력하고 종료 코드 2 로 끝냅니다.\n\n'
     f'- 지금 상태 확인: `{R2} debug sleep 2 & sleep 0.2; {W3} 7` (복제본이 멈춰 있어도 `승인 7` 입니다)\n'
     '- 채점은 복제본이 붙어 있을 때, 잠깐 멈췄을 때, 떨어졌을 때, 같은 이름의 키가 해시가 아닐 때 돌려 봅니다.',
     '`WAIT 1 200` 은 같은 연결에서 앞서 보낸 쓰기를 받은 복제본 수를 돌려줍니다. 두 명령을 한 연결로 보내려면 `printf \'HSET ...\\nWAIT 1 200\\n\' | redis-cli -p 6410` 처럼 이어서 보내면 첫 줄이 `HSET` 의 답(0 이나 1), 둘째 줄이 `WAIT` 의 답입니다.',
     f"cat > {W3} <<'EOF'\n"
     "#!/bin/sh\n"
     f"R=\"{R1}\"\n"
     "out=$(printf 'HSET pay:%s state approved\\nWAIT 1 200\\n' \"$1\" | $R)\n"
     "h=$(echo \"$out\" | sed -n 1p); n=$(echo \"$out\" | sed -n 2p)\n"
     "case \"$h\" in 0|1) ;; *) echo \"쓰기 실패 $1\"; exit 2;; esac\n"
     "[ \"$n\" -ge 1 ] 2>/dev/null || { echo \"확인 필요 $1\"; exit 1; }\n"
     "echo \"승인 $1\"\n"
     "EOF\n"
     f"{W3} 7; {R2} debug sleep 2 & sleep 0.2; {W3} 8; echo $?\n\n"
     "# 주 서버가 쓰기를 받았다는 것만으로는 전환 뒤에도 남는다고 할 수 없다. 꼭 남아야 하는 쓰기는 복제본이 받았는지 WAIT 로 확인하고, 못 받았으면 끝났다고 하지 않는다",
     S3, [chk('복제본이 붙어 있으면 승인을 출력하고 복제본에도 값이 있다',
              RELINK3 + f'p=$(date +%N); o=$({W3} $p 2>&1); [ $? = 0 ] && [ "$o" = "승인 $p" ] && [ "$({R2} hget pay:$p state)" = approved ]'),
          chk('복제본이 잠깐 멈춰 받지 못하면 확인 필요로 끝내고 값은 남긴다',
              RELINK3 + f'p=$(date +%N); {{ {R2} debug sleep 1 >/dev/null 2>&1 & }}; sleep 0.2; o=$({W3} $p 2>&1); c=$?; wait; [ $c = 1 ] && [ "$o" = "확인 필요 $p" ] && [ "$({R1} hget pay:$p state)" = approved ]'),
          chk('복제본이 200ms 를 조금 넘겨 답하면 확인 필요로 끝낸다',
              RELINK3 + f'p=$(date +%N); {{ {R2} debug sleep 0.45 >/dev/null 2>&1 & }}; sleep 0.05; o=$({W3} $p 2>&1); c=$?; wait; [ $c = 1 ] && [ "$o" = "확인 필요 $p" ]'),
          chk('복제본이 떨어져 있으면 확인 필요로 끝낸다',
              RELINK3 + f'{R2} replicaof no one >/dev/null; p=$(date +%N); o=$({W3} $p 2>&1); c=$?; ' + RELINK3 + f'[ $c = 1 ] && [ "$o" = "확인 필요 $p" ] && [ "$({R1} hget pay:$p state)" = approved ]'),
          chk('같은 이름의 키가 해시가 아니라 쓰기가 실패하면 승인을 출력하지 않는다',
              RELINK3 + f'p=$(date +%N); {R1} set pay:$p old >/dev/null; o=$({W3} $p 2>&1); c=$?; [ $c = 2 ] && [ "$o" = "쓰기 실패 $p" ] && [ "$({R1} get pay:$p)" = old ]')])

# 4
b.choice('WAIT 가 0 을 돌려준 승인 쓰기',
         '3번 실습처럼 승인을 쓴 뒤 `WAIT 1 200` 이 0 을 돌려줬습니다. 주 서버에는 "승인" 이 들어가 있고, 복제본이 나중에라도 받을지는 모릅니다. 주 서버가 지금 죽지 않는다면 결국 복제본에도 갑니다. 승인 화면은 1초 안에 답해야 하고, 복제본 확인 전에는 사용자에게 승인 완료를 알리면 안 됩니다. 이 쓰기를 어떻게 다룰까요?',
         '0 은 "아직 모른다" 는 뜻이지 "실패했다" 는 뜻이 아닙니다.',
         ['사용자에게 확인 중이라 알리고, 잠시 뒤 복제본에 값이 있는지 다시 본다',
          '승인을 보류로 되돌리고 결제사에 취소를 보낸 뒤, 사용자에게 실패를 알린다',
          '주 서버에는 들어갔으니 승인 완료로 알리고, 복제 여부는 따로 신경 쓰지 않는다',
          '`WAIT` 시간을 0(무한)으로 바꿔, 복제본이 받을 때까지 무조건 기다리게 한다'], 0,
         '`WAIT` 가 0 이면 그 시간 안에 복제본이 받았다고 답하지 않았다는 뜻일 뿐, 쓰기는 주 서버에 있고 곧 복제될 수 있습니다. 확인 중으로 두고 다시 확인하면, 복제가 늦었을 뿐인 경우와 정말 잃은 경우를 나눌 수 있습니다. '
         '보류로 되돌리고 취소하는 것은 결제사 취소가 바로 확정되고 사용자가 다시 시도해도 괜찮을 때 쓰지만, 주 서버의 승인이 곧 복제되어 되돌림과 엇갈릴 수 있고 결제사 취소도 1초 안에 확정되지 않습니다. 완료로 알리는 것은 잃어도 되는 쓰기일 때만 맞고, 무한히 기다리면 복제본이 떨어졌을 때 승인 요청이 끝나지 않아 1초 한도를 넘깁니다(사람이 기다리지 않는 배치 작업에서는 길게 기다리기도 합니다).')
# 5
b.fill('응답이 멈춘 서버를 1초만 기다리기', '1번 실습처럼 감시가 연결은 되지만 응답이 멈춘 주 서버를 만나도 1초 뒤 실패로 넘어가게 하려 합니다. 빈칸에 들어갈 명령을 고르세요.', '뒤에 오는 명령을 정한 시간이 지나면 끝내는 명령입니다.',
       f'{{0}} 1 {R1} ping', ['timeout', 'sleep', 'nice', 'wait'], [0],
       '`timeout 1 명령` 은 명령이 1초 안에 끝나지 않으면 끝내고 종료 코드 124 를 돌려줍니다. 감시가 멈춘 서버의 답을 끝없이 기다리면 실패를 세지도 못하니, 감시의 한 번 확인에는 늘 시간 한도를 둡니다. '
       '`sleep` 은 정한 시간만큼 쉬기만 하고, `nice` 는 명령의 CPU 우선순위를 바꾸며, `wait` 는 셸이 띄운 백그라운드 작업이 끝나기를 기다립니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import plain
plain(b, {
    1: '''# 1초 안에 답이 없으면 실패로 세고, 연속 3번 실패했을 때만 DOWN 으로 바꾼다. 한 번이라도 답하면 0 부터 다시 센다
```edit /srv/lab/f1/check.sh
 R="redis-cli -p 6410"
-if [ "$($R ping 2>/dev/null)" = PONG ]; then
-  echo UP > $D/status
+if [ "$(timeout 1 $R ping 2>/dev/null)" = PONG ]; then
+  echo 0 > $D/fails; echo UP > $D/status
 else
-  echo DOWN > $D/status
+  n=$(( $(cat $D/fails 2>/dev/null || echo 0) + 1 )); echo $n > $D/fails
+  [ $n -ge 3 ] && echo DOWN > $D/status
 fi
```

redis-cli -p 6410 shutdown nosave; for i in 1 2 3; do /srv/lab/f1/check.sh; cat /srv/lab/f1/status; done

# 한 번의 무응답은 잠깐의 멈춤일 수 있다. 연달아 실패할 때만 판정하면 오판이 줄고, 대신 판정이 그만큼 늦어진다''',
    2: '''# 옛 주 서버를 켤 때부터 지금 주인(6411)의 복제본으로 켠다
```edit /srv/lab/f2/rejoin.sh
 # 전환 뒤 옛 주 서버(6410)를 다시 켠다. 지금 주인은 6411 이다. 사용: rejoin.sh
-redis-server --port 6410 --bind 127.0.0.1 --save '' --appendonly no --dir /tmp --daemonize yes
+redis-server --port 6410 --bind 127.0.0.1 --save '' --appendonly no --dir /tmp --daemonize yes --replicaof 127.0.0.1 6411
```

redis-cli -p 6410 shutdown nosave; /srv/lab/f2/rejoin.sh; sleep 1; redis-cli -p 6410 role | head -3

# 전환 뒤 돌아온 옛 주인은 주인으로 켜지면 안 되고, 새 주인을 따라가는 복제본으로 붙어야 한다. 그래야 쓰기가 한 곳으로만 간다''',
    3: '''# 쓰기와 WAIT 를 같은 연결로 보낸다. WAIT 1 200 은 복제본 1대가 받을 때까지 200ms 를 기다리고 받은 수를 돌려준다. 1 보다 작으면 "확인 필요" 로 끝낸다
```edit /srv/lab/f3/approve.sh
 R="redis-cli -p 6410"
-$R hset pay:$1 state approved >/dev/null
+out=$(printf 'HSET pay:%s state approved\\nWAIT 1 200\\n' "$1" | $R)
+h=$(echo "$out" | sed -n 1p); n=$(echo "$out" | sed -n 2p)
+case "$h" in 0|1) ;; *) echo "쓰기 실패 $1"; exit 2;; esac
+[ "$n" -ge 1 ] 2>/dev/null || { echo "확인 필요 $1"; exit 1; }
 echo "승인 $1"
```

/srv/lab/f3/approve.sh 7; redis-cli -p 6411 debug sleep 2 & sleep 0.2; /srv/lab/f3/approve.sh 8; echo $?

# 주 서버가 쓰기를 받았다는 것만으로는 전환 뒤에도 남는다고 할 수 없다. 꼭 남아야 하는 쓰기는 복제본이 받았는지 WAIT 로 확인하고, 못 받았으면 끝났다고 하지 않는다'''
})

if __name__ == '__main__':
    preview(b)
