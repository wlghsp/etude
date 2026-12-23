import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1140: 도커 단원 32(컨테이너 다루기) 실습 7 — 1135 뒤에 둔다. 실습 4개(퀴즈 없음).
# 근거: 2026-12-15 Jiho "작업 계속 진행하자" / "병렬로 에이전트 돌려서 작업량을 늘려줘"(코디네이터 전달). 단원 32 는 실습 22.7%.
# 비교한 세트(new_sets·migrations·02_content_snapshot 을 명령과 한국어 표현으로 grep): 단원 32 전부(퀴즈 171·244·191·249·195·250·199·251·203·252,
#   실습 743·488·1055·1100·1101·1102·1114·1135), 도커 분야의 다른 실습 231(diff A 줄·logs -t·top·재시작 횟수), 478(logs --tail -t·events·wait·127),
#   554(events 로 재시작 흔적·die exitCode), 1101(events 의 kill 신호), 1102(read-only+tmpfs 띄우기), 743·749·1120(docker cp·exec -i), 662(리눅스 TZ=KST-9).
#   겹치지 않게: (1) 장애 시각(KST)으로 docker logs --since/--until 구간 뽑기 — 기존은 --tail·-t·--since 10m 퀴즈뿐, --until 로 로그 자르기와 시간대 함정은 없음,
#   (2) docker exec -d 로 손으로 띄운 프로세스(PPID 0)만 골라 끄기 — 기존에 exec 프로세스의 부모를 다루는 실습 없음,
#   (3) tmpfs 경로에 docker cp 하면 성공(0)하지만 앱에는 안 보인다 → docker exec -i 로 흘려 넣기 — 1102 는 tmpfs 를 띄우기만, cp 함정은 없음,
#   (4) exec_start 이벤트로 누가 설정을 바꿨는지 찾고 이미지 원본을 tar 스트림(cp ... - | cp - ...)으로 되돌리기 — 1101·554 는 kill·die 이벤트, exec_start·cp - 는 없음.
#   검토했지만 뺀 것: --oom-score-adj(이 dind 에서 음수가 Permission denied), rename·pause·update·wait·--init·restart 정책(이미 다룸).
# 샌드박스 docker(dind, docker 29.x, busybox 셸, alpine:3.19 만 씀). 2026-12-15 클라우드 dind(dt-c)에서 확인:
#   --since/--until 에 오프셋 없는 시각을 주면 UTC 로 읽혀 0줄, "2026-12-15 21:17:42"(공백) 은 invalid value, --until 시각의 줄은 빠진다(그 전까지),
#   exec 로 띄운 프로세스는 컨테이너 안 ps 에서 PPID 0, 앱이 띄운 것은 PPID 1,
#   --tmpfs 경로로 docker cp 는 rc 0 인데 컨테이너 안에서는 안 보이고 docker diff 에 A 로 남는다(--read-only 면 "container rootfs is marked read-only"),
#   exec_start 이벤트의 Action 은 "exec_start: 명령 인자..." (따옴표 없이 이어 붙임). 정답 값은 /tmp/work/.* (위협 모델 안).

def put(path, text):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"

PRE = ("docker rm -f -v $(docker ps -aq) >/dev/null 2>&1; docker rmi -f queue-worker:2.0 edge-api:3.1 pricing:1.4 >/dev/null 2>&1; "
       "rm -rf /tmp/work; mkdir -p /tmp/work; docker image inspect alpine:3.19 >/dev/null 2>&1 || docker pull -q alpine:3.19 >/dev/null 2>&1; true\n")

def setup(body):
    return PRE + put('/tmp/work/.s.sh', 'set -e\ncd /tmp/work\n' + body) + ' && sh /tmp/work/.s.sh; rc=$?; rm -f /tmp/work/.s.sh; exit $rc'

b = SetBuilder(1140, '도커 컨테이너 다루기 손연습 7: 장애 시각의 로그만 자르기, exec 로 띄워 두고 잊은 프로세스, tmpfs 에 docker cp 가 안 되는 이유, 누가 안에서 설정을 바꿨나',
               '진짜 도커로 컨테이너를 운영합니다. 서울 시각으로 받은 장애 구간의 로그만 잘라 내고, 손으로 exec 해 둔 프로세스만 골라 끄고, '
               'tmpfs 경로에 파일을 넣고, 컨테이너 안에서 설정을 바꾼 명령을 이벤트로 찾아 이미지 원본으로 되돌립니다.',
               'docker', '도커', 32, 0, '🕵️',
               [{"title": "docker container logs", "url": "https://docs.docker.com/reference/cli/docker/container/logs/"},
                {"title": "docker container exec", "url": "https://docs.docker.com/reference/cli/docker/container/exec/"},
                {"title": "docker container cp", "url": "https://docs.docker.com/reference/cli/docker/container/cp/"},
                {"title": "docker system events", "url": "https://docs.docker.com/reference/cli/docker/system/events/"}], 1140)
b.use_case = '장애 시각의 로그만 뽑아 넘기거나, 누가 exec 로 띄워 둔 프로세스를 끄거나, tmpfs 에 파일을 넣거나, 컨테이너 안에서 바뀐 설정의 범인을 찾아 되돌릴 때 직접 할 수 있어요.'

# 1 장애 시각(KST)의 로그만 자르기
S1 = setup(r'''P=$(od -An -N2 -tx2 /dev/urandom | tr -d ' ')
docker run -d --name orders alpine:3.19 sh -c "i=0; while :; do i=\$((i+1)); s=200; [ \$((i%4)) = 0 ] && s=502; echo \"rid=$P-\$i GET /api/orders/\$((i*7%100)) \$s\"; sleep 0.5; done" >/dev/null
mkdir -p q1
sleep 1
T=$(( $(date +%s) + 1 ))
while [ "$(date +%s)" -le $((T+4)) ]; do sleep 0.2; done
printf '장애 티켓 #%s\n시작: %s (KST)\n끝: %s (KST, 이 시각 전까지)\n' "$P" "$(date -u -d @$((T+32400)) '+%Y-%m-%d %H:%M:%S')" "$(date -u -d @$((T+32404)) '+%Y-%m-%d %H:%M:%S')" > q1/ticket.txt
docker logs --since $T --until $((T+4)) orders > /tmp/work/.ans1 2>/dev/null
[ "$(wc -l < /tmp/work/.ans1)" -ge 6 ]''')

b.nt('서울 시각으로 받은 장애 구간의 로그만 잘라 내기',
     '`orders` 컨테이너는 0.5초마다 요청 로그를 한 줄씩 찍고 있습니다. 로그 줄에는 시각이 없습니다. '
     '장애 티켓 `/tmp/work/q1/ticket.txt` 에 장애 구간이 **서울 시각(KST)** 으로 적혀 있습니다.\n\n'
     '그 구간(시작 시각부터 끝 시각 **전까지**)에 `orders` 가 찍은 로그 줄만, 시각을 붙이지 않고 찍힌 그대로 `/tmp/work/q1/incident.log` 에 저장하세요. '
     '이 샌드박스의 시계는 UTC 입니다.',
     '`docker logs` 의 `--since` 와 `--until` 은 시각을 받아 그 사이의 줄만 줍니다(`--until` 의 시각에 찍힌 줄은 빠집니다). '
     '`2026-01-02T03:04:05` 처럼 날짜와 시각 사이에 `T` 를 쓰고, 시간대를 붙이지 않으면 docker 명령을 실행한 쪽의 시간대(여기서는 UTC)로 읽힙니다. '
     '뒤에 `+09:00` 을 붙이면 서울 시각으로 읽습니다. 맞게 잘랐는지는 `docker logs -t` 로 각 줄의 UTC 시각을 보며 확인할 수 있습니다.',
     "cd /tmp/work/q1\n"
     "cat ticket.txt\n"
     "S=$(sed -n 's/^시작: \\([0-9-]*\\) \\([0-9:]*\\) .*/\\1T\\2/p' ticket.txt)\n"
     "E=$(sed -n 's/^끝: \\([0-9-]*\\) \\([0-9:]*\\) .*/\\1T\\2/p' ticket.txt)\n"
     "echo \"$S $E\"\n"
     "docker logs --since \"$S\" --until \"$E\" orders | wc -l               # 0: 시간대 없이 주면 UTC 로 읽어 9시간 뒤(아직 오지 않은 시각)\n"
     "docker logs --since \"$S+09:00\" --until \"$E+09:00\" orders > incident.log\n"
     "cat incident.log\n"
     "docker logs -t --since \"$S+09:00\" --until \"$E+09:00\" orders | head -2   # 줄 앞의 UTC 시각이 9시간 이른지 확인\n\n"
     "# --since 2026-12-15T21:00:00Z 처럼 Z 를 붙이면 UTC, +09:00 을 붙이면 KST 다. 유닉스 초(date +%s 값)도 받는다\n"
     "# '2026-12-15 21:00:00' 처럼 공백을 쓰면 invalid value 오류가 난다. --since 10m 처럼 지금부터 거꾸로 센 시간도 된다",
     S1,
     [chk('장애 구간의 줄만 시각 없이 그대로 저장했다',
          '[ -s /tmp/work/q1/incident.log ] && [ "$(sed "s/[[:space:]]*$//" /tmp/work/q1/incident.log | grep -v "^$")" = "$(cat /tmp/work/.ans1)" ]')])

# 2 exec 로 띄워 두고 잊은 프로세스
START2 = '''#!/bin/sh
# 큐 워커 앱: 워커 두 개를 띄우고 기다린다
/app/worker.sh 1 &
/app/worker.sh 2 &
wait
'''
WORKER2 = '''#!/bin/sh
trap 'exit 0' TERM
while :; do echo "worker-$1 took a job"; sleep 1; done
'''
S2 = setup(r'''mkdir -p q2 && cd q2
''' + put('start.sh', START2) + '\n' + put('worker.sh', WORKER2) + r'''
chmod +x start.sh worker.sh
printf 'FROM alpine:3.19\nCOPY start.sh worker.sh /app/\nCMD ["/app/start.sh"]\n' > Dockerfile
docker build -q -t queue-worker:2.0 . >/dev/null
docker run -d --name queue queue-worker:2.0 >/dev/null
sleep 1
docker exec -d queue /app/worker.sh 1
docker exec -d queue /app/worker.sh 2
docker exec -d queue sh -c 'while :; do sleep 1; done'
sleep 1
docker exec queue ps -o pid,ppid,args | awk '$2==1 && /worker.sh/ {print $1}' | sort > /tmp/work/.pids2
[ "$(wc -l < /tmp/work/.pids2)" = 2 ]
docker inspect -f '{{.Id}} {{.State.StartedAt}}' queue > /tmp/work/.st2''')

b.nt('docker exec 로 띄워 두고 잊은 프로세스만 끄기',
     '`queue` 컨테이너의 앱(`/app/start.sh`)은 시작할 때 워커 두 개(`/app/worker.sh 1`, `/app/worker.sh 2`)를 띄웁니다. '
     '그런데 장애 때 누군가 `docker exec -d` 로 워커와 셸 반복문을 손으로 더 띄워 두고 잊어서, 같은 작업이 두 번씩 처리되고 있습니다. '
     '손으로 띄운 워커는 앱의 워커와 명령줄까지 똑같습니다.\n\n'
     '컨테이너를 **재시작하거나 다시 만들지 말고**, 앱이 띄운 워커 두 개는 그대로 둔 채 **`docker exec` 로 띄운 프로세스만** 모두 끄세요.',
     '`docker exec` 로 띄운 프로세스는 컨테이너의 PID 1 이 낳은 것이 아니라 컨테이너 밖(containerd-shim)에서 들어온 것입니다. '
     '그래서 컨테이너 안에서 보면 부모가 없습니다. `docker exec queue ps -o pid,ppid,args` 로 PPID 칸을 보세요. '
     '`docker top` 은 호스트의 PID·PPID 를 보여 주므로 이 PPID 0 기준이 그대로 맞지 않습니다.',
     "docker exec queue ps -o pid,ppid,args\n"
     "# PID 1 = /app/start.sh, PPID 1 인 worker.sh 두 개가 앱의 워커\n"
     "# PPID 0 인 것(PID 1 과 방금 띄운 ps 자신은 빼고)이 docker exec 로 들어온 프로세스\n"
     "docker exec queue ps -o pid,ppid,args | awk '$2==0 && $1!=1 && !/ps -o/ {print $1}'\n"
     "docker exec queue kill $(docker exec queue ps -o pid,ppid,args | awk '$2==0 && $1!=1 && !/ps -o/ {print $1}')\n"
     "sleep 2; docker exec queue ps -o pid,ppid,args\n\n"
     "# pkill -f worker.sh 처럼 이름으로 죽이면 앱의 워커까지 죽는다. docker restart 는 손으로 띄운 것을 없애지만 앱도 멈췄다 다시 뜬다\n"
     "# 손으로 하는 일회성 작업은 docker exec 대신 docker run --rm 으로 따로 띄우면 이런 일이 없다",
     S2,
     [chk('docker exec 로 띄운 프로세스가 남아 있지 않다',
          'p=$(docker exec queue ps -o pid,ppid,args 2>/dev/null) || exit 1; [ -z "$(echo "$p" | awk \'$2==0 && $1!=1 && !/ps -o/\')" ]'),
      chk('같은 컨테이너에서 앱의 워커 두 개가 그대로 돈다',
          '[ "$(docker inspect -f "{{.Id}} {{.State.StartedAt}}" queue 2>/dev/null)" = "$(cat /tmp/work/.st2)" ] && '
          '[ "$(docker exec queue ps -o pid,ppid,args | awk \'$2==1 && /worker.sh/ {print $1}\' | sort)" = "$(cat /tmp/work/.pids2)" ]')])

# 3 tmpfs 경로에 docker cp
RUN3 = '''#!/bin/sh
# 엣지 API(흉내): 배포 도구가 /run/app/token 에 넣어 주는 토큰을 읽어야 일을 시작한다
while :; do
  if [ -r /run/app/token ] && [ -s /run/app/token ]; then echo "token loaded"; else echo "waiting for /run/app/token"; fi
  sleep 1
done
'''
S3 = setup(r'''mkdir -p q3 && cd q3
''' + put('run.sh', RUN3) + r'''
chmod +x run.sh
printf 'FROM alpine:3.19\nCOPY run.sh /app/run.sh\nCMD ["/app/run.sh"]\n' > Dockerfile
docker build -q -t edge-api:3.1 . >/dev/null
docker run -d --name api -u 1000 --tmpfs /run/app edge-api:3.1 >/dev/null
od -An -N16 -tx1 /dev/urandom | tr -d ' \n' > token; echo >> token
cp token /tmp/work/.tok3
docker cp token api:/run/app/token
docker inspect -f '{{.Id}} {{.State.StartedAt}}' api > /tmp/work/.st3''')

b.nt('tmpfs 경로에 docker cp 했는데 앱이 파일을 못 본다',
     '`api` 컨테이너(`/run/app` 이 tmpfs)의 앱은 `/run/app/token` 에 토큰 파일이 있어야 일을 시작합니다. '
     '동료가 `docker cp /tmp/work/q3/token api:/run/app/token` 을 했고 오류 없이 끝났는데, `docker logs api` 에는 여전히 `waiting for /run/app/token` 이 찍힙니다.\n\n'
     '컨테이너를 **재시작하거나 다시 만들지 말고**, 앱이 `/tmp/work/q3/token` 의 내용을 `/run/app/token` 에서 읽게 하세요. '
     '토큰 파일은 앱 사용자(UID 1000)의 것이고 권한은 `600` 이어야 합니다.',
     '`docker exec api ls -la /run/app` 과 `docker diff api` 를 비교해 보세요. `docker cp` 는 컨테이너의 파일 시스템 레이어에 직접 쓰기 때문에, '
     '그 위에 덮인 tmpfs 안에는 넣지 못합니다. 컨테이너 안의 프로세스가 쓰게 하면 tmpfs 에 들어갑니다. '
     '`docker exec -i` 는 표준 입력을 컨테이너 안 명령으로 넘겨 줍니다.',
     "docker exec api ls -la /run/app                     # 비어 있다\n"
     "docker diff api                                     # A /run/app/token: tmpfs 아래 레이어에 들어가 가려졌다\n"
     "docker exec -i api sh -c 'umask 077; cat > /run/app/token' < /tmp/work/q3/token\n"
     "docker exec api ls -ln /run/app/token                # -rw------- 1000 0 (exec 도 컨테이너 사용자 1000 으로 돈다)\n"
     "sleep 2; docker logs --tail 1 api                   # token loaded\n\n"
     "# 컨테이너를 재시작하면 tmpfs 는 비워진다. 다시 넣거나, 시작할 때 넣어 주는 방법(볼륨·시크릿)을 쓴다\n"
     "# --read-only 컨테이너에는 docker cp 가 아예 'container rootfs is marked read-only' 로 실패한다",
     S3,
     [chk('앱이 /run/app/token 에서 같은 토큰을 읽고 일을 시작했다',
          '[ "$(docker exec api cat /run/app/token 2>/dev/null)" = "$(cat /tmp/work/.tok3)" ] || exit 1; '
          'for i in $(seq 1 12); do docker logs --tail 1 api 2>&1 | grep -q "^token loaded$" && exit 0; sleep 0.25; done; exit 1'),
      chk('토큰은 UID 1000 의 600 파일이고 같은 컨테이너가 재시작 없이 돈다',
          '[ "$(docker exec api stat -c "%u %a" /run/app/token 2>/dev/null)" = "1000 600" ] && '
          '[ "$(docker inspect -f "{{.Id}} {{.State.StartedAt}} {{.RestartCount}}" api 2>/dev/null)" = "$(cat /tmp/work/.st3) 0" ]')])

# 4 누가 안에서 설정을 바꿨나
S4 = setup(r'''mkdir -p q4 && cd q4
R=$(( $(od -An -N1 -tu1 /dev/urandom | tr -d ' ') % 9 + 3 )); X=$(( R * 10 ))
T=$(( $(od -An -N1 -tu1 /dev/urandom | tr -d ' ') % 20 + 10 ))
printf 'currency=KRW\ndiscount_rate=%s\ntax_rate=%s\nround=floor\n' "$R" "$T" > pricing.conf; chmod 644 pricing.conf
printf 'FROM alpine:3.19\nCOPY pricing.conf /etc/pricing/pricing.conf\nCMD ["sh", "-c", "trap \\"exit 0\\" TERM; while :; do sleep 1; done"]\n' > Dockerfile
docker build -q -t pricing:1.4 . >/dev/null
md5sum < pricing.conf | cut -d' ' -f1 > /tmp/work/.m4
rm -f pricing.conf Dockerfile
docker run -d --name pricing pricing:1.4 >/dev/null
docker exec pricing cat /etc/pricing/pricing.conf >/dev/null
docker exec pricing sh -c 'date > /tmp/last-check'
docker exec pricing grep -n discount_rate /etc/pricing/pricing.conf >/dev/null
docker exec pricing sed -i "s/^discount_rate=.*/discount_rate=$X/" /etc/pricing/pricing.conf
docker exec pricing sh -c 'cp /etc/pricing/pricing.conf /tmp/pricing.bak'
docker exec pricing ls /etc/pricing >/dev/null
echo "sed -i s/^discount_rate=.*/discount_rate=$X/ /etc/pricing/pricing.conf" > /tmp/work/.c4
docker inspect -f '{{.Id}} {{.State.StartedAt}}' pricing > /tmp/work/.st4''')

b.nt('컨테이너 안에서 설정을 바꾼 명령을 찾아 이미지 원본으로 되돌리기',
     '`pricing` 컨테이너의 할인율이 갑자기 몇 배로 올랐습니다. 이미지 `pricing:1.4` 는 그대로인데, 누군가 컨테이너 안의 `/etc/pricing/pricing.conf` 를 `docker exec` 로 고친 것 같습니다. '
     '셸 기록은 남아 있지 않습니다.\n\n'
     '1. 이 파일을 바꾼 `docker exec` 명령을 도커가 기록한 그대로 `/tmp/work/q4/culprit.txt` 에 한 줄로 쓰세요(`exec_start: ` 뒤의 부분).\n'
     '2. 컨테이너를 **재시작하거나 다시 만들지 말고**, `pricing.conf` 를 이미지에 들어 있는 원본과 **내용·권한(644, root)** 까지 똑같이 되돌리세요.',
     '`docker diff pricing` 이 바뀐 파일을 보여 줍니다(C 는 변경). 도커는 `docker exec` 를 할 때마다 `exec_start` 이벤트를 남기고, 그 이름에 실행한 명령이 들어 있습니다: '
     '`docker events --since 1h --until $(( $(date +%s) + 1 )) --filter container=pricing --filter event=exec_start`. '
     '같은 이름으로 지웠다 다시 만든 컨테이너가 있었다면 그 이벤트도 섞이니, 컨테이너 ID(`docker inspect -f "{{.Id}}" pricing`)로 거르는 것이 정확합니다. '
     '`--until` 을 빼면 새 이벤트를 계속 기다리고, 지금 시각(`0s`)을 주면 방금 같은 초에 일어난 이벤트가 빠질 수 있어 1초 뒤로 줍니다. '
     '원본은 이미지로 만든 새 컨테이너(`docker create`)에서 꺼낼 수 있고, `docker cp 컨테이너:경로 -` 는 tar 로 표준 출력에, `docker cp - 컨테이너:폴더` 는 표준 입력의 tar 를 풀어 넣습니다(권한이 tar 에 담겨 그대로 갑니다).',
     "docker diff pricing                                 # C /etc/pricing/pricing.conf, A /tmp/...\n"
     "id=$(docker inspect -f '{{.Id}}' pricing)            # 이름으로 거르면 지운 옛 pricing 컨테이너의 이벤트도 섞인다\n"
     "docker events --since 1h --until $(( $(date +%s) + 1 )) --filter container=$id --filter event=exec_start --format '{{.Time}} {{.Action}}'\n"
     "docker events --since 1h --until $(( $(date +%s) + 1 )) --filter container=$id --filter event=exec_start --format '{{.Action}}' \\\n"
     "  | grep '^exec_start: sed .*pricing.conf' | sed 's/^exec_start: //' > /tmp/work/q4/culprit.txt\n"
     "cat /tmp/work/q4/culprit.txt\n"
     "docker create --name pricing-orig pricing:1.4\n"
     "docker cp pricing-orig:/etc/pricing/pricing.conf - | docker cp - pricing:/etc/pricing/\n"
     "docker rm pricing-orig\n"
     "docker exec pricing ls -l /etc/pricing/pricing.conf; docker exec pricing cat /etc/pricing/pricing.conf\n\n"
     "# cat 이나 cp 로 읽기만 한 exec 도 이벤트에 남는다. 파일을 바꾼 명령(sed -i)을 골라야 한다\n"
     "# 이벤트에는 누가 했는지(사용자)는 없다. 누가 docker 를 썼는지는 호스트의 감사 기록(auditd 등)이나 docker 소켓 접근 통제로 본다\n"
     "# docker run --rm pricing:1.4 cat /etc/pricing/pricing.conf | docker exec -i pricing sh -c 'cat > /etc/pricing/pricing.conf' 로도 되돌릴 수 있다",
     S4,
     [chk('설정을 바꾼 exec 명령을 찾아 적었다',
          '[ -f /tmp/work/q4/culprit.txt ] && [ "$(sed -e "s/^exec_start: //" -e "s/[[:space:]]*$//" /tmp/work/q4/culprit.txt | grep -v "^$")" = "$(cat /tmp/work/.c4)" ]'),
      chk('같은 컨테이너의 pricing.conf 가 이미지 원본과 내용·권한까지 같다',
          '[ "$(docker inspect -f "{{.Id}} {{.State.StartedAt}}" pricing 2>/dev/null)" = "$(cat /tmp/work/.st4)" ] && '
          '[ "$(docker exec pricing md5sum /etc/pricing/pricing.conf | cut -d" " -f1)" = "$(cat /tmp/work/.m4)" ] && '
          '[ "$(docker exec pricing stat -c "%a %u %g" /etc/pricing/pricing.conf)" = "644 0 0" ]')])

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    1: '''cd /tmp/work/q1

# 시작과 끝 시각을 읽는다
cat ticket.txt

''' + EX + '''# 날짜와 시각 사이에 T 를 넣고, 뒤에 한국 시간대 +09:00 을 붙여 준다
docker logs --since 2026-12-23T11:43:14+09:00 --until 2026-12-23T11:43:18+09:00 orders > incident.log
cat incident.log

# 시간대를 안 붙이면 이 샌드박스의 UTC 로 읽어 9시간 어긋난다. -t 를 주면 줄마다 UTC 시각이 붙어 나와 구간이 맞는지 확인할 수 있다
# '2026-12-15 21:00:00' 처럼 공백을 쓰면 invalid value 오류가 난다. --since 10m 처럼 지금부터 거꾸로 센 시간도 된다''',
    4: '''# 바뀐 파일을 확인한다
docker diff pricing

# 최근 한 시간 동안 이 컨테이너에 exec 한 명령을 모두 본다. 이름으로 거르면 지운 옛 pricing 의 것도 섞이므로 ID 로 거른다
# --until 에는 지금보다 1초 뒤를 준다. 방금 일어난 일까지 빠짐없이 나온다
docker events --since 1h --until $(( $(date +%s) + 1 )) --filter container=$(docker inspect -f '{{.Id}}' pricing) --filter event=exec_start --format '{{.Action}}'

''' + EX + '''# pricing.conf 를 고친 sed 줄에서 'exec_start: ' 뒤만 그대로 적는다
echo 'sed -i s/^discount_rate=.*/discount_rate=80/ /etc/pricing/pricing.conf' > /tmp/work/q4/culprit.txt

# 이미지로 컨테이너를 만들기만 해서(시작하지 않음) 원본 파일을 꺼내고, 그대로 넣는다. - 로 이어 주면 권한과 주인도 따라간다
docker create --name pricing-orig pricing:1.4
docker cp pricing-orig:/etc/pricing/pricing.conf - | docker cp - pricing:/etc/pricing/
docker rm pricing-orig
docker exec pricing ls -l /etc/pricing/pricing.conf
docker exec pricing cat /etc/pricing/pricing.conf

# docker diff 는 어떤 파일이 바뀌었는지만, docker events 는 누가 무엇을 실행했는지를 알려 준다. 이벤트는 데몬이 최근 것만 기억한다''',
})

if __name__ == '__main__':
    preview(b)
