import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 919: 장애 감지와 주 서버 전환 심화 실습 (시스템 설계 단원 96, 2026-12-03 사용자: "하나하나 추가", "깊지만 실습이 없다면 ... 실습을 추가").
# 범위: docs/specs/spec_system_design_category.md "단원 추가 2 (2026-12-03)" 5번 행. 심화 실습: 스크립트의 판단을 고치고, 채점이 경우를 바꿔 가며 돌린다.
# 주 서버 6412, 복제본 6413·6414 (Redis 6.0). 샌드박스 etude-linux: sh=dash, redis-server 있음, python3·jq 없음.
# 비교한 세트:
#  - 917:1(어느 복제본을 올릴까 퀴즈)·917:2·8(돌아온 옛 주인의 남은 쓰기)·916:4(오락가락하는 전환): 1·2·3번에서 그 판단을 스크립트로 한다. 퀴즈 보기 문장은 다시 쓰지 않는다.
#  - 918(첫 실습): 1 연속 실패 판정 2 돌아온 옛 주인을 복제본으로 붙이기 3 WAIT. 이번 2번은 붙이기 전에 옛 주인에만 있는 키를 뽑아 두는 것이 중심이다.
#  - 564·810(손으로 승격·GTID 비교): 1번은 복제 위치(master_repl_offset)를 비교해 스크립트가 고르게 한다.
# 새 각도: 1 가장 많이 따라잡은 복제본을 골라 올리기 2 옛 주인에만 있는 키 뽑아 두기 3 자동 전환 쉬는 시간
# 학습자는 root. 경로는 모두 절대 경로. 채점은 어느 복제본이 뒤처질지, 키 이름과 값을 매번 바꾼다.

def put(path, text):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"

P0, PA, PB = 6412, 6413, 6414

def start(port):
    return (f"redis-server --port {port} --bind 127.0.0.1 --save '' --appendonly no --dir /tmp --daemonize yes >/dev/null; "
            f"i=0; while ! redis-cli -p {port} ping >/dev/null 2>&1 && [ $i -lt 100 ]; do sleep 0.1; i=$((i+1)); done; ")

def stop(port):
    return f"redis-cli -p {port} shutdown nosave >/dev/null 2>&1; i=0; while redis-cli -p {port} ping >/dev/null 2>&1 && [ $i -lt 50 ]; do sleep 0.1; i=$((i+1)); done; "

def link(rep, to):
    return (f"redis-cli -p {rep} replicaof 127.0.0.1 {to} >/dev/null; i=0; until redis-cli -p {rep} info replication | grep -q 'master_link_status:up' || [ $i -gt 100 ]; do sleep 0.1; i=$((i+1)); done; ")

ALL = stop(P0) + stop(PA) + stop(PB)

def up(t, files, extra=''):
    D = f'/srv/lab/{t}'
    return (ALL + f"rm -rf {D}; mkdir -p {D}; "
            + '; '.join(put(f'{D}/{n}', x) for n, x in files)
            + '; chmod +x ' + ' '.join(f'{D}/{n}' for n, _ in files) + (('; ' + extra) if extra else ''))

b = SetBuilder(919, '장애 감지와 주 서버 전환 심화 실습: 늘 같은 복제본을 올리는 전환, 붙이면 사라지는 옛 주인의 쓰기, 쉬지 않는 자동 전환',
               '복제본 둘 중 늘 같은 것을 올려 쓰기를 잃는 전환 스크립트, 돌아온 옛 주인을 붙이는 순간 그쪽에만 있던 쓰기가 사라지는 절차, 몇 분마다 다시 넘기는 자동 전환을 직접 고칩니다. '
               '복제 위치를 비교해 가장 많이 따라잡은 복제본을 고르고, 붙이기 전에 옛 주인에만 있는 키를 뽑아 두고, 한 번 넘긴 뒤에는 쉬면서 사람을 부르게 합니다.',
               'linux', '시스템 설계', 96, 861, '🚨',
               [{"title": "Designing Data-Intensive Applications 5장: 복제 - 리더 장애 처리 (Kleppmann)", "url": "https://dataintensive.net/"},
                {"title": "Redis 복제 (replication offset)", "url": "https://redis.io/docs/latest/operate/oss_and_stack/management/replication/"}], 919)
b.advanced = True
b.use_case = '주 서버 전환 스크립트가 어느 복제본을 올릴지, 돌아온 옛 서버를 어떻게 정리할지, 자동 전환을 언제 멈출지를 직접 고칠 수 있어요.'

# ---------------------------------------------------------------- 1 가장 많이 따라잡은 복제본 고르기
FAIL1 = ("#!/bin/sh\n# 주 서버(6412)가 죽었을 때 복제본 하나를 주인으로 올리고, 다른 복제본은 새 주인을 따라가게 한다. 복제본: 6413 6414. 사용: failover.sh\n"
         "# 결과: 새 주인의 포트를 primary 파일에 남긴다.\n"
         "D=/srv/lab/g1\n"
         f"new={PA}\n"
         "redis-cli -p $new replicaof no one >/dev/null\n"
         f"for p in {PA} {PB}; do [ $p = $new ] || redis-cli -p $p replicaof 127.0.0.1 $new >/dev/null; done\n"
         "echo $new > $D/primary\n")
W1 = '/srv/lab/g1/failover.sh'
G1 = '/srv/lab/g1'

def lagstate(lag):
    # 두 복제본이 주 서버를 따라가다가, lag 쪽만 먼저 끊긴 뒤 쓰기가 더 들어오고 주 서버가 죽는다
    return (ALL + start(P0) + start(PA) + start(PB) + link(PA, P0) + link(PB, P0)
            + f"k=$(date +%N); for i in 1 2 3 4 5; do redis-cli -p {P0} set base$i $k >/dev/null; done; "
            + f"redis-cli -p {lag} replicaof 127.0.0.1 9 >/dev/null; "
            + f"{{ for i in $(seq 1 $((20 + 1$k % 30))); do echo \"SET late$i $k\"; done; echo \"WAIT 1 2000\"; }} | redis-cli -p {P0} >/dev/null; " + stop(P0) + f"rm -f {G1}/primary; ")

def won(win, lose):
    return (f'[ "$(cat {G1}/primary)" = {win} ] && redis-cli -p {win} role | head -1 | grep -qx master && [ "$(redis-cli -p {win} get late20)" = "$k" ] && '
            f'redis-cli -p {lose} role | head -1 | grep -qx slave && redis-cli -p {lose} role | sed -n 3p | grep -qx {win}')

S1 = up('g1', [('failover.sh', FAIL1)], lagstate(PA))
b.nt('전환 스크립트가 늘 같은 복제본을 올려 쓰기를 잃는다',
     f'`{W1}` 를 고쳐서 **두 복제본 중 복제를 더 많이 따라잡은 쪽을 새 주인으로 올리게** 하세요. 다른 복제본은 새 주인을 따라가게 하고, 새 주인의 포트를 `primary` 에 남기는 것은 지금과 같습니다.\n\n'
     f'- 지금 상태 확인: `for p in {PA} {PB}; do redis-cli -p $p dbsize; redis-cli -p $p info replication | grep master_repl_offset; done; grep ^new= {W1}` ({PB} 가 더 많이 받았는데 스크립트는 늘 {PA} 를 올립니다. 고치기 전에 스크립트를 돌리면 이 상태가 바뀌니 먼저 고치세요)\n'
     '- 채점은 어느 복제본이 먼저 끊길지 바꿔 가며 주 서버를 죽이고 스크립트를 돌립니다.',
     '각 복제본의 `INFO replication` 에 있는 `master_repl_offset` 이 그 복제본이 받은 복제 위치입니다. 같은 주 서버를 따라가던 복제본끼리(같은 복제 이력)만 이 숫자를 비교할 수 있습니다. 줄 끝의 `\\r` 을 지운 뒤(`tr -d \'\\r\'`) 숫자를 비교해 `new` 를 정하세요.',
     f"sed -i 's/^new={PA}$/best=-1; for p in {PA} {PB}; do o=$(redis-cli -p $p info replication | tr -d \"\\\\r\" | grep \"^master_repl_offset:\" | cut -d: -f2); [ \"$o\" -gt $best ] \\&\\& {{ best=$o; new=$p; }}; done/' {W1}\n"
     f"cat {W1}; {W1}; cat {G1}/primary\n\n"
     "# 새 주인은 복제를 가장 많이 따라잡은 복제본이어야 잃는 쓰기가 가장 적다. 복제본마다 받은 위치(master_repl_offset)를 비교하면 고를 수 있다",
     S1, [chk(f'{PA} 가 먼저 끊겼으면 {PB} 를 올리고 {PA} 는 {PB} 를 따라간다',
              lagstate(PA) + f'{W1} >/dev/null 2>&1; i=0; sleep 0.5; ' + won(PB, PA)),
          chk(f'{PB} 가 먼저 끊겼으면 {PA} 를 올리고 {PB} 는 {PA} 를 따라간다',
              lagstate(PB) + f'{W1} >/dev/null 2>&1; i=0; sleep 0.5; ' + won(PA, PB))])

# ---------------------------------------------------------------- 2 옛 주인에만 있는 키 뽑아 두기
REJOIN2 = ("#!/bin/sh\n# 돌아온 옛 주 서버(6412)를 새 주인(6413)의 복제본으로 붙인다. 사용: rejoin.sh\n"
           "D=/srv/lab/g2\n"
           f"redis-cli -p {P0} replicaof 127.0.0.1 {PA} >/dev/null\n")
W2 = '/srv/lab/g2/rejoin.sh'
G2 = '/srv/lab/g2'

def rejoinstate(n):
    # 둘 다 주인인 상태: 6413(새 주인)에 c·o 키들, 6412(옛 주인)에 같은 키들과 6413 에 없는 키 n 개(이름 앞부분이 o·c 로 번갈아, 이름만으로 고를 수 없게)
    return (ALL + start(P0) + start(PA) + f"rm -f {G2}/orphans.txt; k=$(date +%N); "
            + f"for i in 1 2 3 4 5 6; do redis-cli -p {PA} set c$i $k >/dev/null; redis-cli -p {P0} set c$i $k >/dev/null; done; redis-cli -p {PA} set newonly $k >/dev/null; for i in 1 2; do redis-cli -p {PA} set o0$i$k s$i >/dev/null; redis-cli -p {P0} set o0$i$k s$i >/dev/null; done; "
            + f": > /tmp/g2.want; for i in $(seq 1 {n}); do o=o$i$k; [ $((i % 2)) = 0 ] && o=c$i$k; redis-cli -p {P0} set $o v$i >/dev/null; echo \"$o v$i\" >> /tmp/g2.want; done; sort -o /tmp/g2.want /tmp/g2.want; ")

S2 = up('g2', [('rejoin.sh', REJOIN2)], rejoinstate(3))
WAIT2 = f'i=0; until redis-cli -p {P0} info replication | grep -q "master_link_status:up" || [ $i -gt 100 ]; do sleep 0.1; i=$((i+1)); done; '
JOINED2 = f'redis-cli -p {P0} role | head -1 | grep -qx slave && [ "$(redis-cli -p {P0} get newonly)" = "$k" ]'
b.nt('옛 주인을 붙이는 순간 그쪽에만 있던 주문이 사라진다',
     f'`{W2}` 를 고쳐서, **붙이기 전에 옛 주인(6412)에만 있고 새 주인(6413)에는 없는 키를 `{G2}/orphans.txt` 에 남긴 뒤** 붙이게 하세요.\n\n'
     '- `orphans.txt` 에는 한 줄에 `키 값` 을 적고 `sort` 순서로 둡니다. 그런 키가 없으면 빈 파일로 둡니다. 키는 모두 문자열 값입니다.\n'
     f'- 지금 상태 확인: `redis-cli -p {P0} dbsize; redis-cli -p {PA} dbsize; cat {W2}` (옛 주인에 키가 더 있는데, 스크립트는 바로 붙여 그 키들을 지웁니다. 고치기 전에 스크립트를 돌리면 키가 사라지니 먼저 고치세요)\n'
     '- 채점은 옛 주인에만 있는 키의 이름과 수를 바꿔 가며 돌립니다.',
     '`redis-cli --scan` 으로 옛 주인의 키를 하나씩 받아, 새 주인에서 `EXISTS` 가 0 인 것만 `키 값` 으로 적으면 됩니다. 붙이는 줄보다 앞에 넣어야 합니다.',
     f"sed -i '/replicaof/i for k in $(redis-cli -p {P0} --scan); do [ \"$(redis-cli -p {PA} exists $k)\" = 0 ] \\&\\& echo \"$k $(redis-cli -p {P0} get $k)\"; done | sort > $D/orphans.txt' {W2}\n"
     f"{W2}; cat {G2}/orphans.txt\n\n"
     "# 옛 주인을 새 주인의 복제본으로 붙이면 옛 주인의 데이터는 새 주인 것으로 바뀐다. 옛 주인에만 있던 쓰기는 붙이기 전에 뽑아 두어야 나중에 확인해 넣을 수 있다",
     S2, [chk('옛 주인에만 있는 키를 남기고 새 주인을 따라간다',
              rejoinstate(3) + f'{W2} >/dev/null 2>&1; ' + WAIT2 + f'cmp -s /tmp/g2.want {G2}/orphans.txt && ' + JOINED2),
          chk('옛 주인에만 있는 키의 수가 달라도 모두 남긴다',
              rejoinstate(7) + f'{W2} >/dev/null 2>&1; ' + WAIT2 + f'cmp -s /tmp/g2.want {G2}/orphans.txt && ' + JOINED2),
          chk('옛 주인에만 있는 키가 없으면 빈 파일을 남긴다',
              rejoinstate(0) + f'{W2} >/dev/null 2>&1; ' + WAIT2 + f'[ -f {G2}/orphans.txt ] && [ ! -s {G2}/orphans.txt ] && ' + JOINED2)])

# ---------------------------------------------------------------- 3 자동 전환 쉬는 시간
AUTO3 = ("#!/bin/sh\n# 감시가 DOWN 이라고 하면 돌린다. 주 서버를 넘기고, 넘긴 시각(초)을 last_failover 에 남긴다. 사용: auto.sh\n"
         "D=/srv/lab/g3\n"
         "$D/failover.sh || exit 1\n"
         "date +%s > $D/last_failover\n")
STUB3 = "#!/bin/sh\necho \"전환 $(date +%s)\" >> /srv/lab/g3/failover.log\n"
W3 = '/srv/lab/g3/auto.sh'
G3 = '/srv/lab/g3'
S3 = up('g3', [('auto.sh', AUTO3), ('failover.sh', STUB3)], f"rm -f {G3}/failover.log {G3}/alert.log; echo $(( $(date +%s) - 120 )) > {G3}/last_failover")
RESET3 = f'rm -f {G3}/failover.log {G3}/alert.log; touch {G3}/failover.log; echo 이전알림 > {G3}/alert.log; '
b.nt('자동 전환이 몇 분마다 다시 주 서버를 넘긴다',
     f'`{W3}` 를 고쳐서 **마지막 전환 뒤 600초가 지나지 않았으면 넘기지 말고, `{G3}/alert.log` 에 한 줄을 더한 뒤 종료 코드 1 로 끝내게** 하세요. 600초가 지났거나 전환한 적이 없으면(`last_failover` 가 없으면) 지금처럼 넘깁니다.\n\n'
     f'- 지금 상태 확인: `cat {G3}/last_failover; date +%s; {W3}; cat {G3}/failover.log` (2분 전에 넘겼는데 또 넘깁니다)\n'
     '- 넘기지 않을 때는 `last_failover` 를 바꾸지 않습니다. `alert.log` 의 줄 내용은 자유입니다(사람을 부르는 알림이라고 생각하세요).\n'
     '- 채점은 `last_failover` 를 여러 시각으로 바꿔 가며 돌리고 `failover.log` 에 전환이 더해졌는지 봅니다.',
     '`last_failover` 를 읽고(없으면 0), `$(date +%s)` 와의 차이가 600 보다 작으면 `alert.log` 에 쓰고 `exit 1` 하는 줄을 `failover.sh` 를 부르는 줄 앞에 넣습니다.',
     f"sed -i '/failover.sh ||/i last=$(cat $D/last_failover 2>/dev/null || echo 0)\\nif [ $(( $(date +%s) - last )) -lt 600 ]; then echo \"사람 호출 $(date +%s)\" >> $D/alert.log; exit 1; fi' {W3}\n"
     f"cat {W3}; {W3}; echo $?; cat {G3}/alert.log\n\n"
     "# 짧은 시간에 거듭되는 장애는 전환으로 풀리지 않는다는 신호다. 한 번 넘긴 뒤 일정 시간은 자동으로 넘기지 않고 사람을 부른다",
     S3, [chk('마지막 전환 뒤 600초가 안 지났으면 넘기지 않고 알림을 남기고 1 로 끝낸다',
              RESET3 + f't=$(( $(date +%s) - 100 )); echo $t > {G3}/last_failover; {W3} >/dev/null 2>&1; c=$?; '
              f'[ $c = 1 ] && [ ! -s {G3}/failover.log ] && [ "$(wc -l < {G3}/alert.log)" = 2 ] && [ "$(head -1 {G3}/alert.log)" = 이전알림 ] && [ "$(cat {G3}/last_failover)" = $t ]'),
          chk('600초에 조금 못 미치면 넘기지 않고, 조금 넘으면 넘긴다',
              RESET3 + f'echo $(( $(date +%s) - 590 )) > {G3}/last_failover; {W3} >/dev/null 2>&1; c1=$?; n1=$(wc -l < {G3}/failover.log); '
              f'echo $(( $(date +%s) - 605 )) > {G3}/last_failover; {W3} >/dev/null 2>&1; c2=$?; [ $c1 = 1 ] && [ $n1 = 0 ] && [ $c2 = 0 ] && [ "$(wc -l < {G3}/failover.log)" = 1 ]'),
          chk('600초가 지났으면 넘기고 전환 시각을 새로 남긴다',
              RESET3 + f'echo $(( $(date +%s) - 700 )) > {G3}/last_failover; {W3} >/dev/null 2>&1; c=$?; n=$(date +%s); '
              f'[ $c = 0 ] && [ "$(wc -l < {G3}/failover.log)" = 1 ] && [ "$(wc -l < {G3}/alert.log)" = 1 ] && [ $(( n - $(cat {G3}/last_failover) )) -le 2 ]'),
          chk('전환한 적이 없으면 넘긴다',
              RESET3 + f'rm -f {G3}/last_failover; {W3} >/dev/null 2>&1; c=$?; [ $c = 0 ] && [ "$(wc -l < {G3}/failover.log)" = 1 ] && [ -f {G3}/last_failover ]'),
          chk('넘긴 직후 다시 돌리면 이번에는 넘기지 않는다',
              RESET3 + f'rm -f {G3}/last_failover; {W3} >/dev/null 2>&1; {W3} >/dev/null 2>&1; c=$?; [ $c = 1 ] && [ "$(wc -l < {G3}/failover.log)" = 1 ] && [ "$(wc -l < {G3}/alert.log)" = 2 ]')])

# 4
b.choice('가장 앞선 복제본이 앱과 먼 곳에 있다',
         '주 서버가 죽었을 때 1번 실습처럼 복제 위치를 비교했더니, 가장 많이 따라잡은 복제본은 다른 지역에 있어 앱과 왕복 30ms 가 걸리고, 같은 지역의 복제본은 2초 뒤처져 있었습니다. 쓰기를 잃지 않는 것이 가장 중요하지만, 30ms 가 오래 이어지면 화면이 느려집니다. 옛 주 서버는 전원 장치가 고장 나 언제 돌아올지 모르고, 쓰기 멈춤은 10분을 넘으면 안 됩니다. 어떻게 할까요?',
         '지금 정해야 하는 것과 나중에 바꿀 수 있는 것을 나눠 보세요.',
         ['앞선 복제본을 올리고, 같은 지역 복제본이 따라잡으면 계획된 전환으로 옮긴다',
          '같은 지역 복제본을 올리고, 2초 동안의 쓰기는 앞선 복제본에서 나중에 옮겨 온다',
          '두 복제본을 함께 주인으로 올리고, 앱이 가까운 쪽에 쓰게 해서 지연을 줄인다',
          '옛 주 서버가 돌아올 때까지 기다렸다가, 옛 주 서버를 다시 주인으로 쓴다'], 0,
         '장애 때의 전환은 쓰기를 잃지 않는 쪽을 고르고, 위치나 성능은 그다음에 계획된 전환(쓰기를 잠깐 멈추고 따라잡게 한 뒤 넘기는 것)으로 맞춥니다. 계획된 전환은 잃는 것 없이 할 수 있습니다. '
         '같은 지역 복제본을 올리고 나중에 옮겨 오는 방법은 2초 사이 쓰기가 적고 겹치지 않는지 확인할 수 있을 때 쓰지만, 그 사이 새 주인이 받은 쓰기와 부딪칠 수 있습니다. 둘 다 주인으로 올리면 두 주인이 되고, 옛 주 서버를 기다리는 것은 몇 분 안에 다시 켤 수 있다는 것을 알고 그만큼의 멈춤이 괜찮을 때 쓰지만, 여기서는 언제 돌아올지 몰라 10분 한도를 넘길 수 있습니다.')
# 5
b.fill('복제본이 받은 위치 보기', '1번 실습처럼 복제본마다 어디까지 받았는지 비교하려 합니다. `INFO replication` 에서 볼 필드를 고르세요.', '복제 흐름에서 지금까지 받은 위치(바이트 수)입니다.',
       f'redis-cli -p {PA} info replication | grep {{0}}', ['master_repl_offset', 'repl_backlog_size', 'connected_slaves', 'master_link_down_since_seconds'], [0],
       '`master_repl_offset` 은 그 서버가 복제 흐름에서 지금까지 처리한 위치이고, 같은 주 서버를 따라가던 복제본끼리(같은 복제 이력, `master_replid` 가 같거나 이어진 경우) 비교하면 큰 쪽이 더 많이 받은 것입니다. 서로 다른 주 서버의 이력을 가진 서버끼리는 숫자를 비교해도 뜻이 없습니다. '
       '`repl_backlog_size` 는 끊겼다 다시 붙을 때 이어받을 기록의 크기 설정, `connected_slaves` 는 붙어 있는 복제본 수, `master_link_down_since_seconds` 는 주 서버와 끊긴 지 몇 초인지입니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import plain
plain(b, {
    1: '''# 올릴 서버를 정해 두지 말고, 두 복제본의 복제 위치(master_repl_offset)를 비교해 더 많이 받은 쪽을 고른다
```edit /srv/lab/g1/failover.sh
 D=/srv/lab/g1
-new=6413
+best=-1; for p in 6413 6414; do o=$(redis-cli -p $p info replication | tr -d "\\r" | grep "^master_repl_offset:" | cut -d: -f2); [ "$o" -gt $best ] && { best=$o; new=$p; }; done
 redis-cli -p $new replicaof no one >/dev/null
```

cat /srv/lab/g1/failover.sh; /srv/lab/g1/failover.sh; cat /srv/lab/g1/primary

# 새 주인은 복제를 가장 많이 따라잡은 복제본이어야 잃는 쓰기가 가장 적다. 복제본마다 받은 위치(master_repl_offset)를 비교하면 고를 수 있다''',
    2: '''# 옛 주인(6412)을 붙이기 전에, 새 주인(6413)에 없는 키와 값을 orphans.txt 에 적어 둔다
```edit /srv/lab/g2/rejoin.sh
 D=/srv/lab/g2
+for k in $(redis-cli -p 6412 --scan); do [ "$(redis-cli -p 6413 exists $k)" = 0 ] && echo "$k $(redis-cli -p 6412 get $k)"; done | sort > $D/orphans.txt
 redis-cli -p 6412 replicaof 127.0.0.1 6413 >/dev/null
```

/srv/lab/g2/rejoin.sh; cat /srv/lab/g2/orphans.txt

# 옛 주인을 새 주인의 복제본으로 붙이면 옛 주인의 데이터는 새 주인 것으로 바뀐다. 옛 주인에만 있던 쓰기는 붙이기 전에 뽑아 두어야 나중에 확인해 넣을 수 있다''',
    3: '''# 마지막 전환에서 600초가 안 지났으면 넘기지 않고 사람을 부른다
```edit /srv/lab/g3/auto.sh
 D=/srv/lab/g3
+last=$(cat $D/last_failover 2>/dev/null || echo 0)
+if [ $(( $(date +%s) - last )) -lt 600 ]; then echo "사람 호출 $(date +%s)" >> $D/alert.log; exit 1; fi
 $D/failover.sh || exit 1
```

cat /srv/lab/g3/auto.sh; /srv/lab/g3/auto.sh; echo $?; cat /srv/lab/g3/alert.log

# 짧은 시간에 거듭되는 장애는 전환으로 풀리지 않는다는 신호다. 한 번 넘긴 뒤 일정 시간은 자동으로 넘기지 않고 사람을 부른다'''
}, no_run=[1,2])

if __name__ == '__main__':
    preview(b)
