import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1101: 도커 단원 32(컨테이너 다루기) 실습 — 1100 뒤에 둔다. 실습 6개(퀴즈 없음).
# 근거: 2026-12-07 Jiho "좋습니다. 진행"(약한 단원부터 실습 채우기, 도커 단원 32 는 12%).
# 샌드박스 docker(dind, docker 29.x, busybox 셸, jq·bash 없음).
# 2026-12-07 클라우드 dind 에서 확인: PID 1 이 sleep 이면 고아가 된 자식이 좀비(Z)로 남고, --init(docker-init) 이면 거둬진다.
#   /dev/shm 에 쓴 바이트는 컨테이너 메모리 사용량(docker stats MemUsage)에 잡힌다(45MB → 43.3MiB).
#   trap 없는 PID 1 은 SIGKILL 말고는 무시하므로 신호 실습 앱은 trap 으로 끝나게 만든다.
# 비교한 세트: 743(cp·logs 스트림·ps since·OOM·update 메모리·rm -v), 488(exec·rename·--volumes-from), 1055(로그·디버그 컨테이너·레이어),
#   1100(stop -t·pause·update·SIGHUP·prune 라벨·종료 코드). 겹치지 않게: --init 과 좀비, docker wait 로 작업 결과 받기, events 로 누가 어떤 신호를 보냈나,
#   stats 로 메모리 큰 컨테이너, 호스트 포트 주인 찾기, created 상태 정리만 다룬다.

def put(path, text):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"

PRE = ("docker rm -f -v $(docker ps -aq) >/dev/null 2>&1; rm -rf /tmp/work /tmp/*.txt /root/run-job.sh; mkdir -p /tmp/work; "
       "docker image inspect alpine:3.19 >/dev/null 2>&1 || docker pull -q alpine:3.19 >/dev/null 2>&1; true\n")

def setup(body):
    return PRE + put('/tmp/work/.s.sh', 'set -e\ncd /tmp/work\n' + body) + ' && sh /tmp/work/.s.sh; rc=$?; rm -f /tmp/work/.s.sh; exit $rc'

SPAWN = 'while :; do for i in 1 2 3; do (sleep 0.2 &); done; sleep 5; done & exec sleep 100000'

S1 = setup(r'''docker run -d --name spawner --label app=spawner alpine:3.19 sh -c '%s' >/dev/null
sleep 2
''' % SPAWN)
S2 = setup(r'''docker create --name job-ok alpine:3.19 sh -c 'echo copying; sleep 1; echo done' >/dev/null
c=$(( 2 + RANDOM % 5 ))
docker create --name job-bad alpine:3.19 sh -c "echo copying; sleep 1; echo 'disk full' >&2; exit $c" >/dev/null
echo $c > /tmp/work/.code
''')
S3 = setup(r'''set -- HUP INT USR1 TERM KILL
i=$(( RANDOM % 5 + 1 )); eval "s=\${$i}"
j=$(( i % 5 + 1 )); eval "o=\${$j}"
for n in cache queue; do docker run -d --name $n alpine:3.19 sh -c 'trap "exit 1" HUP INT USR1 TERM; while :; do sleep 1; done' >/dev/null; done
sleep 1
docker kill -s $s cache >/dev/null
docker kill -s $o queue >/dev/null
case $s in HUP) echo 1;; INT) echo 2;; USR1) echo 10;; TERM) echo 15;; KILL) echo 9;; esac > /tmp/work/.sig
sleep 1
''')
S4 = setup(r'''set -- $(printf '8\n16\n28\n44\n' | shuf)
for n in api worker indexer cache; do m=$1; shift
  docker run -d --name $n alpine:3.19 sh -c "head -c ${m}000000 /dev/zero > /dev/shm/buf; exec sleep 100000" >/dev/null
  [ $m = 44 ] && echo $n > /tmp/work/.big || true
done
sleep 3
''')
S5 = setup(r'''ports=$(shuf -i 30000-39999 -n 4 | tr '\n' ' ')
k=0
for n in grafana loki tempo mimir; do k=$((k+1)); p=$(echo $ports | cut -d' ' -f$k)
  docker run -d --name $n -p $p:80 alpine:3.19 sh -c 'while :; do sleep 1; done' >/dev/null
done
t=$(printf 'grafana\nloki\ntempo\nmimir\n' | shuf | head -1)
docker port $t 80/tcp | head -1 | sed 's/.*://' > /tmp/work/port
echo $t > /tmp/work/.owner
''')
S6 = setup(r'''for i in 1 2 3; do docker create --name deploy-$i alpine:3.19 sh -c 'echo hi' >/dev/null; done
docker run --name migrate alpine:3.19 true
docker run -d --name web alpine:3.19 sh -c 'while :; do sleep 1; done' >/dev/null
docker create --name keep-template --label keep=yes alpine:3.19 true >/dev/null
for c in migrate web keep-template; do docker inspect -f '{{.Id}} {{.State.Status}}' $c; done > /tmp/work/.keep
''')

b = SetBuilder(1101, '도커 컨테이너 다루기 손연습 4: 좀비를 거두는 init, 작업 결과 기다려 받기, 누가 어떤 신호를 보냈나, 메모리 큰 컨테이너, 호스트 포트 주인, 만들다 만 컨테이너 정리',
               '컨테이너 수명주기를 한 번 더 손으로 다룹니다. PID 1 이 자식을 거두지 않아 쌓이는 좀비를 --init 으로 없애고, docker wait 로 작업의 종료 코드를 받는 스크립트를 쓰고, '
               'docker events 로 컨테이너에 보낸 신호를 찾고, docker stats 로 메모리를 가장 많이 쓰는 컨테이너를 찾고, 호스트 포트의 주인을 찾고, 만들기만 하고 시작하지 않은 컨테이너를 정리합니다.',
               'docker', '도커', 32, 0, '🧟',
               [{"title": "docker run --init", "url": "https://docs.docker.com/reference/cli/docker/container/run/#init"},
                {"title": "docker container wait", "url": "https://docs.docker.com/reference/cli/docker/container/wait/"},
                {"title": "docker system events", "url": "https://docs.docker.com/reference/cli/docker/system/events/"},
                {"title": "docker container stats", "url": "https://docs.docker.com/reference/cli/docker/container/stats/"}], 1101)
b.use_case = '좀비 프로세스, 작업 결과 받기, 신호 추적, 메모리·포트 주인 찾기처럼 컨테이너 수명주기 문제를 직접 풀 수 있어요.'

b.nt('좀비를 거두도록 --init 으로 다시 만들기',
     '`spawner` 컨테이너 안에 좀비 프로세스(`Z`)가 계속 쌓입니다. PID 1 이 `sleep` 이라 고아가 된 자식 프로세스를 거두지 않기 때문입니다. '
     '`spawner` 를 **같은 이름·같은 이미지·같은 명령·같은 라벨**로 다시 만들되, 도커가 넣어 주는 작은 init 이 PID 1 이 되게 하세요.',
     '`docker exec spawner ps -o pid,stat,args` 로 좀비를 봅니다. 명령은 `docker inspect -f "{{json .Config.Cmd}}" spawner` 로 확인합니다. `docker run --init` 을 쓰면 `docker-init`(tini)이 PID 1 이 되어 좀비를 거둡니다.',
     "docker exec spawner ps -o pid,stat,args\ndocker inspect -f '{{json .Config.Cmd}}' spawner\n"
     "docker rm -f spawner\n"
     "docker run -d --init --name spawner --label app=spawner alpine:3.19 sh -c '" + SPAWN + "'\n"
     "sleep 7; docker exec spawner ps -o pid,stat,args\n\n"
     "# 컨테이너의 PID 1 은 신호 처리와 좀비 거두기를 맡는다. 셸이나 앱이 그 일을 안 하면 --init(compose: init: true)을 쓴다\n"
     "# 좀비가 쌓이면 PID 한도(pids-limit)를 다 써서 새 프로세스를 못 만든다",
     S1,
     [chk('spawner 의 PID 1 이 docker-init 이고 같은 명령·라벨이다',
          '[ "$(docker inspect -f "{{.HostConfig.Init}} {{.State.Running}} {{index .Config.Labels \\"app\\"}}" spawner 2>/dev/null)" = "true true spawner" ] && '
          '[ "$(docker inspect -f "{{.Config.Image}}" spawner)" = alpine:3.19 ] && [ "$(docker inspect -f "{{index .Config.Cmd 2}}" spawner)" = "' + SPAWN + '" ]'),
      chk('좀비가 없다', 'sleep 6; [ -z "$(docker exec spawner ps -o stat | grep "^Z")" ]')])

b.nt('작업 컨테이너의 결과를 기다려 받는 스크립트',
     '만들어 둔(created) 작업 컨테이너를 돌리고 끝날 때까지 기다리는 스크립트 `/root/run-job.sh 이름` 을 쓰세요. 컨테이너를 시작하고, 끝나면 그 출력(표준 출력·오류)을 보여 준 뒤 '
     '`exit=종료코드` 한 줄을 찍고, **스크립트 자신도 그 종료 코드로** 끝나야 합니다. `job-ok`, `job-bad` 로 시험해 보세요.',
     '`docker start 이름` 으로 시작하고 `docker wait 이름` 이 끝날 때까지 기다렸다 종료 코드를 찍습니다. 출력은 `docker logs 이름`. `sleep` 으로 기다리지 마세요.',
     "cat > /root/run-job.sh <<'EOF'\n#!/bin/sh\ndocker start \"$1\" >/dev/null || exit 125\ncode=$(docker wait \"$1\")\ndocker logs \"$1\"\necho \"exit=$code\"\nexit $code\nEOF\n"
     "chmod +x /root/run-job.sh\n/root/run-job.sh job-ok; echo rc=$?\n/root/run-job.sh job-bad; echo rc=$?\n\n"
     "# docker start -a 도 끝날 때까지 붙어 있지만, wait 는 출력 없이 종료 코드만 돌려줘 스크립트에서 다루기 쉽다\n"
     "# CI 에서 작업 컨테이너의 실패를 파이프라인 실패로 이어 주려면 종료 코드를 그대로 넘겨야 한다",
     S2,
     [chk('job-ok 는 exit=0 과 rc 0, job-bad 는 그 코드와 같은 rc 로 끝난다',
          'c=$(cat /tmp/work/.code); a=$(sh /root/run-job.sh job-ok 2>&1); ra=$?; f=$(sh /root/run-job.sh job-bad 2>&1); rf=$?; '
          '[ $ra -eq 0 ] && [ $rf -eq $c ] && echo "$a" | grep -qx "exit=0" && echo "$a" | grep -qx done && echo "$f" | grep -qx "exit=$c" && echo "$f" | grep -qx "disk full"'),
      chk('오래 걸리는 작업도 끝날 때까지 기다린다(채점용 작업 5초, 종료 코드 7)',
          'docker rm -f job-slow >/dev/null 2>&1; docker create --name job-slow alpine:3.19 sh -c "sleep 5; echo slow done; exit 7" >/dev/null && '
          'o=$(sh /root/run-job.sh job-slow 2>&1); r=$?; docker rm -f job-slow >/dev/null 2>&1; [ $r -eq 7 ] && echo "$o" | grep -qx "exit=7" && echo "$o" | grep -qx "slow done"')])

b.nt('컨테이너에 보낸 신호를 이벤트로 찾기',
     '방금 `cache` 와 `queue` 가 갑자기 멈췄습니다. 누군가 `docker kill` 로 신호를 보냈다고 합니다. 도커 이벤트 기록에서 **`cache` 에 보낸 신호의 번호**를 찾아 `/tmp/signal.txt` 에 숫자만 쓰세요.',
     '`docker events --since 1h --until 0s --filter container=cache --filter event=kill` 이 그동안의 kill 이벤트를 보여 줍니다. 줄 끝 속성에 `signal=번호` 가 있습니다.',
     "docker events --since 1h --until 0s --filter container=cache --filter event=kill\n"
     "docker events --since 1h --until 0s --filter container=cache --filter event=kill | grep -o 'signal=[0-9]*' | tail -1 | cut -d= -f2 > /tmp/signal.txt\ncat /tmp/signal.txt\n\n"
     "# --until 을 주지 않으면 events 는 끝나지 않고 새 이벤트를 계속 기다린다\n"
     "# 종료 코드만으로는 신호를 모를 때가 많다(앱이 신호를 받고 exit 1 하면 그냥 1). events 에는 보낸 신호가 남는다",
     S3,
     [chk('cache 에 보낸 신호 번호를 찾았다', '[ "$(tr -d "[:space:]" < /tmp/signal.txt)" = "$(cat /tmp/work/.sig)" ]')])

b.nt('메모리를 가장 많이 쓰는 컨테이너 찾기',
     '도커 호스트 메모리가 모자랍니다. 지금 돌고 있는 컨테이너 중 **메모리를 가장 많이 쓰는** 컨테이너의 이름을 `/tmp/biggest.txt` 에 쓰세요.',
     '`docker stats --no-stream` 은 한 번만 재고 끝납니다. `--format "{{.Name}} {{.MemUsage}}"` 로 필요한 칸만 봅니다. 단위(KiB·MiB)가 섞일 수 있으니 눈으로 확인하세요.',
     "docker stats --no-stream --format '{{.Name}} {{.MemUsage}} {{.MemPerc}}'\n"
     "docker stats --no-stream --format '{{.MemPerc}} {{.Name}}' | sort -n | tail -1 | cut -d' ' -f2 > /tmp/biggest.txt\ncat /tmp/biggest.txt\n\n"
     "# --no-stream 이 없으면 stats 는 화면을 계속 갱신한다. 스크립트에서는 꼭 붙인다\n"
     "# 컨테이너 안의 tmpfs(/dev/shm)에 쓴 파일도 그 컨테이너의 메모리로 잡힌다",
     S4,
     [chk('메모리를 가장 많이 쓰는 컨테이너를 골랐다', '[ "$(tr -d "[:space:]" < /tmp/biggest.txt)" = "$(cat /tmp/work/.big)" ]')])

b.nt('호스트 포트를 잡고 있는 컨테이너 찾기',
     '새 서비스를 띄우려는데 호스트 포트(`/tmp/work/port` 에 적힌 번호)가 이미 쓰이고 있다고 나옵니다. 이 포트를 게시(publish)한 컨테이너의 이름을 `/tmp/owner.txt` 에 쓰세요.',
     '`docker ps --filter publish=포트` 로 그 포트를 게시한 컨테이너만 고를 수 있습니다. `docker port 이름` 은 한 컨테이너의 포트 연결을 보여 줍니다.',
     "p=$(cat /tmp/work/port)\ndocker ps --filter publish=$p --format '{{.Names}} {{.Ports}}'\n"
     "docker ps --filter publish=$p --format '{{.Names}}' > /tmp/owner.txt\ncat /tmp/owner.txt\n\n"
     "# 호스트에서 ss -lntp 로 보면 프로세스가 docker-proxy 로만 보인다. 어느 컨테이너인지는 도커에 물어야 한다",
     S5,
     [chk('포트 주인을 찾았다', '[ "$(tr -d "[:space:]" < /tmp/owner.txt)" = "$(cat /tmp/work/.owner)" ]')])

b.nt('만들기만 하고 시작하지 않은 컨테이너 정리하기',
     '배포 스크립트가 중간에 실패해 `docker create` 만 되고 시작되지 않은(created) 컨테이너가 남았습니다. **created 상태인 컨테이너만** 지우세요. 단 라벨 `keep=yes` 가 붙은 것은 템플릿이라 남깁니다. '
     '끝난(exited) 컨테이너와 돌고 있는 컨테이너도 그대로 둡니다.',
     '`docker ps -a --filter status=created` 가 시작한 적 없는 컨테이너입니다. `--format "{{.Names}} {{.Labels}}"` 로 라벨을 함께 보고 고릅니다.',
     "docker ps -a --filter status=created --format '{{.Names}} {{.Labels}}'\n"
     "for c in $(docker ps -aq --filter status=created); do\n  [ \"$(docker inspect -f '{{index .Config.Labels \"keep\"}}' $c)\" = yes ] || docker rm $c\ndone\n"
     "docker ps -a --format '{{.Names}} {{.Status}}'\n\n"
     "# docker container prune 은 created 와 exited 를 모두 지운다. 상태를 골라 지우려면 --filter status=… 로 목록을 만든다",
     S6,
     [chk('keep=yes 말고 created 컨테이너가 없다',
          '[ "$(docker ps -a --filter status=created --format "{{.Names}}")" = "keep-template" ]'),
      chk('끝난 것·도는 것·템플릿은 그대로다',
          '[ "$(for c in migrate web keep-template; do docker inspect -f "{{.Id}} {{.State.Status}}" $c 2>/dev/null; done)" = "$(cat /tmp/work/.keep)" ]')])

if __name__ == '__main__':
    preview(b)
