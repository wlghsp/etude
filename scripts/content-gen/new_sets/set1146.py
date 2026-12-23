import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1146: 도커 단원 32(컨테이너 다루기) 실습 8 — 1140 뒤에 둔다. 실습 4개(퀴즈 없음).
# 근거: 2026-12-15 Jiho "작업 계속 진행하자" / "병렬로 에이전트 돌려서 작업량을 늘려줘"(코디네이터 전달). 단원 32 는 실습 22.7%.
# 비교한 세트(new_sets·migrations·02_content_snapshot 을 명령과 한국어 표현으로 grep): 단원 32 전부(퀴즈 171·244·191·249·195·250·199·251·203·252,
#   실습 743·488·1055·1100·1101·1102·1114·1135·1140), 1105(셸 형식 CMD 로 stop 10초), 552(compose 의 Health.Log), 187·248 퀴즈(unhealthy 여도 계속 실행),
#   1101(wait 로 작업 결과 받기·호스트 포트 주인), 796·1114(volume= 필터), 215 퀴즈(ancestor 필터), 1114(설정 하나만 바꿔 다시 만들기).
#   겹치지 않게: (1) 재시작 직후에도 이번 실행의 준비 줄만 보고 끝나는 대기 스크립트 — docker logs 는 재시작 전 줄도 보여 주고, logs -f | grep -m1 은
#   앱이 조용해지면 끝나지 않는다(기존에 logs --since StartedAt·준비 대기 실습 없음), (2) 정비 뒤 docker start 가 실패하는 컨테이너 두 개(--mount 원본 폴더 없음,
#   지웠다 같은 이름으로 다시 만든 네트워크는 ID 가 달라 못 찾음)를 다시 만들지 않고 살리기 — 기존은 bind 원본 없음을 만들 때의 퀴즈뿐, State.Error·network disconnect -f 없음,
#   (3) restart 정책이 있어도 unhealthy 는 재시작되지 않으니 health 필터로 골라 그것만 재시작 — 기존은 퀴즈 개념과 compose 의 Health.Log 읽기뿐,
#   (4) 이미지를 같은 태그로 다시 빌드해도 도는 컨테이너는 옛 이미지 그대로 → .Image(ID)로 옛 것만 찾아 같은 설정으로 다시 만들기.
#   검토했지만 뺀 것: OOMKilled(743), stats 로 메모리 큰 것(1101), export/import(퀴즈·실습 있음), label prune(1100), log-opt 회전(554), attach 분리 키(퀴즈, 손 입력이라 채점 어려움).
# 샌드박스 docker(dind, docker 29.x, busybox 셸, alpine:3.19 만 씀). 2026-12-15 클라우드 dind(dt-c)에서 확인:
#   restart -t 0 뒤 docker logs 에 옛 실행의 줄이 그대로 있고 --since "$(StartedAt)"(나노초 RFC3339)로 이번 실행 줄만 나온다,
#   docker logs -f | grep -m1 은 일치 뒤 앱이 더 찍지 않으면 끝나지 않는다(timeout 3 에 143),
#   멈춘 컨테이너의 -v 원본 폴더를 지우고 start 하면 rc 0 으로 빈 폴더를 만들어 뜨고, --mount type=bind 는 "bind source path does not exist" 로 실패(State.Error 는 빈 값),
#   네트워크를 지웠다 같은 이름으로 다시 만들면 start 가 "network <옛 ID> not found" 로 실패하고 State.Error 에 남는다. network disconnect -f 뒤 connect 하면 산다,
#   --restart always 여도 unhealthy 컨테이너는 그대로 Up(unhealthy), restart 하면 --tmpfs 는 비워진다(RestartCount 는 0 그대로),
#   같은 태그로 다시 빌드하면 옛 이미지로 도는 컨테이너는 docker ps IMAGE 칸이 짧은 ID 로 바뀌고 Config.Image 는 태그 그대로다
#   (이 containerd 저장소에서는 옛 이미지가 docker images 에서 바로 사라지고 ID 로 inspect 해도 없다고 나온다). 정답 값은 /tmp/work/.* (위협 모델 안).

def put(path, text):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"

PRE = ("docker rm -f -v $(docker ps -aq) >/dev/null 2>&1; docker network rm backend >/dev/null 2>&1; "
       "docker rmi -f shop-api:latest sidecar:1 >/dev/null 2>&1; docker image prune -f >/dev/null 2>&1; rm -rf /tmp/work /srv/report; mkdir -p /tmp/work; "
       "docker image inspect alpine:3.19 >/dev/null 2>&1 || docker pull -q alpine:3.19 >/dev/null 2>&1; true\n")

def setup(body):
    return PRE + put('/tmp/work/.s.sh', 'set -e\ncd /tmp/work\n' + body) + ' && sh /tmp/work/.s.sh; rc=$?; rm -f /tmp/work/.s.sh; exit $rc'

def rnd(v):
    return f"{v}=$(od -An -N4 -tu4 /dev/urandom | tr -d ' ')"

b = SetBuilder(1146, '도커 컨테이너 다루기 손연습 8: 재시작 뒤 준비될 때까지 기다리기, 정비 뒤 안 뜨는 컨테이너, 재시작되지 않는 unhealthy, 옛 이미지로 도는 컨테이너',
               '진짜 도커로 컨테이너를 운영합니다. 재시작한 컨테이너가 정말 준비될 때까지 기다리는 스크립트를 만들고, 정비 뒤 시작되지 않는 컨테이너를 다시 만들지 않고 살리고, '
               'unhealthy 인 것만 골라 재시작하고, 이미지를 다시 빌드한 뒤에도 옛 이미지로 도는 컨테이너를 찾아 바꿉니다.',
               'docker', '도커', 32, 0, '🩺',
               [{"title": "docker container logs", "url": "https://docs.docker.com/reference/cli/docker/container/logs/"},
                {"title": "docker network disconnect", "url": "https://docs.docker.com/reference/cli/docker/network/disconnect/"},
                {"title": "docker container ls (filtering)", "url": "https://docs.docker.com/reference/cli/docker/container/ls/#filter"},
                {"title": "Dockerfile HEALTHCHECK", "url": "https://docs.docker.com/reference/dockerfile/#healthcheck"}], 1146)
b.use_case = '배포 스크립트가 컨테이너 준비를 제대로 기다리게 하거나, 정비 뒤 안 뜨는 컨테이너를 살리거나, unhealthy 인 것만 재시작하거나, 옛 이미지로 도는 컨테이너를 찾아 바꿀 때 직접 할 수 있어요.'

# 1 재시작 뒤 이번 실행이 준비될 때까지 기다리기
DRAFT1 = '''#!/bin/sh
# 사용법: sh wait-ready.sh 컨테이너 제한초
# 동료가 만든 초안: 가끔 영영 안 끝나고, 재시작 직후에는 너무 일찍 끝난다
docker logs -f "$1" 2>&1 | grep -m1 -q 'status=ready'
'''
S1 = setup(r'''mkdir -p q1
''' + put('q1/wait-ready.sh', DRAFT1) + r'''
D=$(( $(od -An -N1 -tu1 /dev/urandom | tr -d ' ') % 3 + 2 ))
docker run -d --name shop alpine:3.19 sh -c "i=0; while [ \$i -lt $((D*2)) ]; do echo status=starting; i=\$((i+1)); sleep 0.5; done; echo status=ready >&2; exec sleep 100000" >/dev/null
i=0; until docker logs shop 2>&1 | grep -q status=ready; do i=$((i+1)); [ $i -lt 60 ]; sleep 0.2; done
docker restart -t 0 shop >/dev/null''')

CHK1_COMMON = 's=/tmp/work/q1/wait-ready.sh; [ -f $s ] || exit 1; n=wr$(od -An -N4 -tu4 /dev/urandom | tr -d " "); '

b.nt('재시작한 컨테이너가 이번에 준비될 때까지 기다리는 스크립트',
     '배포 스크립트는 컨테이너를 재시작한 뒤 앱이 로그에 `status=ready` 를 찍을 때까지 기다렸다가 다음 단계로 넘어갑니다. '
     '앱은 준비 중에는 `status=starting` 을 찍고, 준비가 끝나면 `status=ready` 를 **표준 에러**로 한 번 찍은 뒤 조용해집니다. '
     '동료가 만든 `/tmp/work/q1/wait-ready.sh` 는 가끔 영영 끝나지 않고, 재시작 직후에는 앱이 준비되기 전에 끝나 버립니다.\n\n'
     '`sh /tmp/work/q1/wait-ready.sh 컨테이너 제한초` 로 부르면 다음처럼 동작하도록 이 파일을 고치세요.\n'
     '- 그 컨테이너가 **이번에 시작한 뒤** `status=ready` 를 찍었으면 곧바로 종료 코드 0 으로 끝난다(재시작 전 실행의 줄은 믿지 않는다).\n'
     '- 기다리는 도중 컨테이너가 멈추면(실행 중이 아니면) 2초 안에 0 이 아닌 코드로 끝난다.\n'
     '- 제한초가 지나도 준비되지 않으면 0 이 아닌 코드로 끝난다.\n\n'
     '연습용으로 `shop` 컨테이너가 방금 재시작되었습니다. 채점은 새 컨테이너를 띄워 스크립트를 직접 돌려 봅니다.',
     '`docker logs shop` 과 `docker logs -t shop` 을 보세요. 재시작해도 로그는 지워지지 않아 옛 실행의 `status=ready` 가 남아 있습니다. '
     '이번 실행이 시작된 시각은 `docker inspect -f \'{{.State.StartedAt}}\' shop` 이고, `docker logs --since 그시각` 은 그 뒤의 줄만 줍니다. '
     '`docker logs -f ... | grep -m1` 은 grep 이 끝나도 docker logs 가 다음 줄을 쓰려다 실패할 때까지 살아 있어서, 앱이 조용해지면 파이프 전체가 끝나지 않습니다. '
     '따라가기(`-f`) 대신 짧게 반복해서 확인하고, 그때마다 `{{.State.Running}}` 도 보세요. 표준 에러 줄도 보려면 `2>&1` 이 필요합니다.',
     "cat > /tmp/work/q1/wait-ready.sh <<'EOF'\n"
     "#!/bin/sh\n"
     "# 사용법: sh wait-ready.sh 컨테이너 제한초\n"
     "c=$1; end=$(( $(date +%s) + ${2:-60} ))\n"
     "while :; do\n"
     "  st=$(docker inspect -f '{{.State.Running}} {{.State.StartedAt}}' \"$c\" 2>/dev/null) || exit 1\n"
     "  set -- $st\n"
     "  [ \"$1\" = true ] || { echo \"$c 이(가) 실행 중이 아님\" >&2; exit 1; }\n"
     "  docker logs --since \"$2\" \"$c\" 2>&1 | grep -q 'status=ready' && exit 0   # 이번 실행의 줄만\n"
     "  [ \"$(date +%s)\" -lt \"$end\" ] || { echo \"시간 초과\" >&2; exit 1; }\n"
     "  sleep 0.5\n"
     "done\n"
     "EOF\n"
     "docker restart -t 0 shop; time sh /tmp/work/q1/wait-ready.sh shop 30; echo rc=$?\n"
     "docker logs -t shop | tail -3\n\n"
     "# 초안의 문제 1: docker logs 는 재시작 전 줄도 보여 주므로 옛 status=ready 에 바로 걸린다\n"
     "# 초안의 문제 2: logs -f | grep -m1 은 grep 이 끝나도 docker logs 가 다음 줄을 쓸 때까지 안 끝난다. 앱이 조용하면 영원히 기다린다\n"
     "# 헬스 체크가 있는 이미지라면 {{.State.Health.Status}} 가 healthy 가 될 때까지 기다리는 방법도 있다",
     S1,
     [chk('재시작 직후 불러도 이번 실행의 준비 줄이 나온 뒤에 0 으로 끝난다',
          CHK1_COMMON +
          'docker run -d --name $n alpine:3.19 sh -c "for i in 1 2 3; do echo status=starting; sleep 0.3; done; echo status=ready >&2; exec sleep 1000" >/dev/null || exit 1; '
          'i=0; until docker logs $n 2>&1 | grep -q status=ready; do i=$((i+1)); [ $i -gt 30 ] && break; sleep 0.2; done; '
          'docker restart -t 0 $n >/dev/null; timeout 6 sh $s $n 5 >/dev/null 2>&1; rc=$?; '
          'st=$(docker inspect -f "{{.State.StartedAt}}" $n); ok=0; '
          '[ $rc = 0 ] && docker logs --since "$st" $n 2>&1 | grep -q status=ready && ok=1; docker rm -f $n >/dev/null 2>&1; [ $ok = 1 ]'),
      chk('기다리는 도중 컨테이너가 멈추면 2초 안에 실패로 끝난다',
          CHK1_COMMON +
          'docker run -d --name $n alpine:3.19 sh -c "echo status=starting; sleep 1; exit 3" >/dev/null || exit 1; '
          't0=$(date +%s); timeout 6 sh $s $n 10 >/dev/null 2>&1; rc=$?; t=$(( $(date +%s) - t0 )); '
          'docker rm -f $n >/dev/null 2>&1; [ $rc != 0 ] && [ $rc != 124 ] && [ $rc != 143 ] && [ $t -le 4 ]'),
      chk('준비되지 않으면 제한초가 지난 뒤 실패로 끝난다',
          CHK1_COMMON +
          'docker run -d --name $n alpine:3.19 sh -c "while :; do echo status=starting; sleep 0.3; done" >/dev/null || exit 1; '
          't0=$(date +%s); timeout 5 sh $s $n 2 >/dev/null 2>&1; rc=$?; t=$(( $(date +%s) - t0 )); '
          'docker rm -f $n >/dev/null 2>&1; [ $rc != 0 ] && [ $rc != 124 ] && [ $rc != 143 ] && [ $t -ge 2 ] && [ $t -le 5 ]')])

# 2 정비 뒤 시작되지 않는 컨테이너 살리기
S2 = setup(rnd('TOK') + r'''
echo "$TOK" > /tmp/work/.tok2
docker network create backend >/dev/null
docker run -d --name db --network backend --restart unless-stopped alpine:3.19 sleep 100000 >/dev/null
docker run -d --name api --network backend --restart unless-stopped alpine:3.19 sh -c 'while :; do ping -c1 -W1 db >/dev/null 2>&1 && echo "db ok" || echo "db unreachable"; sleep 2; done' >/dev/null
mkdir -p /srv/report/out && chown 1000:1000 /srv/report/out
docker run -d --name report -u 1000 --restart unless-stopped -e RUN_TOKEN=$TOK --mount type=bind,src=/srv/report/out,dst=/out alpine:3.19 \
  sh -c 'while :; do echo "$RUN_TOKEN $(date +%s)" > /out/heartbeat || echo "cannot write /out/heartbeat"; sleep 1; done' >/dev/null
sleep 1
docker inspect -f '{{.Id}}' api report | tr '\n' ' ' > /tmp/work/.id2
docker inspect -f '{{.Id}}' db > /tmp/work/.db2
# 정비: 모두 멈추고, 보고서 폴더를 지우고, 네트워크를 지웠다 같은 이름으로 다시 만들고, db 만 새로 붙여 띄웠다
docker stop -t 1 api report db >/dev/null
rm -rf /srv/report
docker network disconnect -f backend db >/dev/null 2>&1 || true
docker network rm backend >/dev/null
docker network create backend >/dev/null
docker network connect backend db
docker start db >/dev/null
! docker start api >/dev/null 2>&1
! docker start report >/dev/null 2>&1''')

b.nt('정비 뒤 docker start 가 실패하는 컨테이너 두 개 살리기',
     '어젯밤 정비 때 컨테이너를 모두 멈추고 몇 가지를 정리한 뒤 다시 켰는데, `db` 만 떠 있고 `api` 와 `report` 는 `docker start` 를 해도 시작되지 않습니다. '
     '두 컨테이너는 설정을 정확히 아는 사람이 없어 **다시 만들 수 없습니다**.\n\n'
     '`api` 와 `report` 를 **지금 있는 그 컨테이너 그대로**(다시 만들지 말고) 실행되게 하세요.\n'
     '- `api` 는 `backend` 네트워크에서 `db` 를 이름으로 찾을 수 있어야 합니다(`docker logs api` 에 `db ok`).\n'
     '- `report` 는 UID 1000 으로 돌며 호스트의 `/srv/report/out/heartbeat` 에 매초 기록해야 합니다.\n'
     '- `db` 컨테이너는 그대로 두세요.',
     '먼저 `docker start api` 와 `docker start report` 의 오류 문장을 그대로 읽으세요. 지난번 실패 이유는 `docker inspect -f \'{{.State.Error}}\' 이름` 에도 남습니다. '
     '`docker inspect -f \'{{json .HostConfig.Mounts}}\' report` 와 `{{json .NetworkSettings.Networks}}` 로 컨테이너가 기억하는 원본 폴더와 네트워크 ID 를 보고, '
     '`docker network ls --no-trunc` 의 ID 와 비교해 보세요. 컨테이너는 네트워크를 이름이 아니라 ID 로 기억합니다. '
     '`docker network disconnect -f 네트워크 컨테이너` 는 멈춘 컨테이너의 연결 기록을 지우고, `docker network connect` 는 멈춘 컨테이너에도 연결을 붙입니다.',
     "docker start api      # network <옛 ID> not found\n"
     "docker start report   # bind source path does not exist: /srv/report/out\n"
     "docker inspect -f '{{.State.Error}}' api\n"
     "docker inspect -f '{{json .NetworkSettings.Networks}}' api; docker network ls --no-trunc   # NetworkID 가 지금 backend 와 다르다\n"
     "docker network disconnect -f backend api   # 옛 연결 기록을 지운다\n"
     "docker network connect backend api         # 지금 있는 backend 에 다시 붙인다\n"
     "docker start api; sleep 3; docker logs --tail 1 api\n"
     "docker inspect -f '{{json .HostConfig.Mounts}} {{.Config.User}}' report\n"
     "mkdir -p /srv/report/out && chown 1000:1000 /srv/report/out   # 앱이 UID 1000 이다. 폴더가 root 의 755 로 만들어지면(보통 umask 022) 쓰지 못하니 주인을 맞춘다\n"
     "docker start report; sleep 2; ls -ln /srv/report/out; docker logs --tail 2 report\n\n"
     "# -v 호스트경로:... 로 붙였다면 원본 폴더가 없을 때 빈 root 폴더를 만들어 조용히 떠 버린다. --mount type=bind 는 실패해서 오히려 알아채기 쉽다\n"
     "# 네트워크를 지웠다 같은 이름으로 다시 만들어도 ID 가 달라서, 그 네트워크에 붙어 있던 멈춘 컨테이너는 다시 연결해야 한다",
     S2,
     [chk('api 가 같은 컨테이너로 돌고 backend 에서 db 를 찾는다',
          'set -- $(cat /tmp/work/.id2); [ "$(docker inspect -f "{{.Id}} {{.State.Running}}" api 2>/dev/null)" = "$1 true" ] || exit 1; '
          'nid=$(docker network inspect -f "{{.Id}}" backend 2>/dev/null); '
          '[ "$(docker inspect -f "{{(index .NetworkSettings.Networks \\"backend\\").NetworkID}}" api 2>/dev/null)" = "$nid" ] || exit 1; '
          'docker exec api ping -c1 -W2 db >/dev/null 2>&1'),
      chk('report 가 같은 컨테이너로 UID 1000 으로 돌며 호스트 폴더에 기록한다',
          'set -- $(cat /tmp/work/.id2); [ "$(docker inspect -f "{{.Id}} {{.State.Running}} {{.Config.User}}" report 2>/dev/null)" = "$2 true 1000" ] || exit 1; '
          'f=/srv/report/out/heartbeat; for i in 1 2 3 4 5 6 7 8 9 10 11 12; do '
          'if [ -f $f ] && [ "$(ls -ln $f | awk \'{print $3}\')" = 1000 ]; then set -- $(cat $f); '
          '[ "$1" = "$(cat /tmp/work/.tok2)" ] && [ $(( $(date +%s) - ${2:-0} )) -le 3 ] && exit 0; fi; sleep 0.5; done; exit 1'),
      chk('db 는 같은 컨테이너로 계속 돈다',
          '[ "$(docker inspect -f "{{.Id}} {{.State.Running}}" db 2>/dev/null)" = "$(cat /tmp/work/.db2) true" ]')])

# 3 restart 정책으로는 재시작되지 않는 unhealthy
RUN3 = '''#!/bin/sh
# 서비스 흉내: 매초 /run/app/heartbeat 를 갱신한다. /run/app/hang 이 생기면 멈춘 척 갱신을 멈춘다
trap 'exit 0' TERM
mkdir -p /run/app
while :; do
  [ -e /run/app/hang ] || date +%s > /run/app/heartbeat
  sleep 1
done
'''
HEALTH3 = '''#!/bin/sh
# 하트비트가 3초 넘게 갱신되지 않았으면 실패
h=$(cat /run/app/heartbeat 2>/dev/null) || exit 1
[ $(( $(date +%s) - h )) -le 3 ]
'''
S3 = setup(r'''mkdir -p q3 && cd q3
''' + put('run.sh', RUN3) + '\n' + put('health.sh', HEALTH3) + r'''
chmod +x run.sh health.sh
printf 'FROM alpine:3.19\nCOPY run.sh health.sh /app/\nHEALTHCHECK --interval=1s --timeout=2s --retries=2 CMD ["/app/health.sh"]\nCMD ["/app/run.sh"]\n' > Dockerfile
docker build -q -t sidecar:1 . >/dev/null
cd /tmp/work
for s in cart search payment notify catalog; do
  docker run -d --name $s --restart always --tmpfs /run/app sidecar:1 >/dev/null
done
docker run -d --name batch --restart always alpine:3.19 sleep 100000 >/dev/null
for s in cart search payment notify catalog; do echo "$(od -An -N2 -tu2 /dev/urandom | tr -d ' ') $s"; done | sort -n | head -2 | awk '{print $2}' | sort > /tmp/work/.bad3
for s in $(cat /tmp/work/.bad3); do docker exec $s touch /run/app/hang; done
i=0; while [ "$(docker ps -q --filter health=unhealthy | wc -l)" -lt 2 ]; do i=$((i+1)); [ $i -lt 60 ]; sleep 0.3; done
for s in cart search payment notify catalog batch; do echo "$s $(docker inspect -f '{{.Id}} {{.State.StartedAt}}' $s)"; done > /tmp/work/.st3''')

b.nt('restart 정책으로는 재시작되지 않는 unhealthy 컨테이너만 재시작하기',
     '서비스 컨테이너 다섯 개(`cart`, `search`, `payment`, `notify`, `catalog`)는 모두 `--restart always` 이고 헬스 체크가 있습니다. '
     '그중 몇 개가 멈춘 채(unhealthy) 몇 시간째 그대로입니다. 프로세스가 죽지 않았기 때문입니다. `batch` 컨테이너도 함께 돌고 있습니다.\n\n'
     '1. 지금 unhealthy 인 컨테이너의 이름을 한 줄에 하나씩 `/tmp/work/q3/unhealthy.txt` 에 쓰세요.\n'
     '2. **그 컨테이너만** 재시작해서(다시 만들지 말고) healthy 로 돌려놓으세요. 나머지 컨테이너(`batch` 포함)는 재시작하지 마세요.',
     '`docker ps` 의 STATUS 칸에 `(unhealthy)` 가 붙습니다. `docker ps --filter health=unhealthy` 로 그것만 고를 수 있고, '
     '`--format \'{{.Names}}\'` 로 이름만 뽑을 수 있습니다(`-q` 와 `--format` 을 함께 쓰면 `--format` 이 무시됩니다). '
     '왜 실패하는지는 `docker inspect -f \'{{json .State.Health}}\' 이름` 의 Log 에서 볼 수 있습니다. '
     '`--restart` 정책은 프로세스가 **끝났을 때** 동작하고, unhealthy 판정만으로는 아무 일도 하지 않습니다.',
     "docker ps --format '{{.Names}}\\t{{.Status}}'\n"
     "docker ps --filter health=unhealthy --format '{{.Names}}' | sort > /tmp/work/q3/unhealthy.txt\n"
     "cat /tmp/work/q3/unhealthy.txt\n"
     "docker restart $(cat /tmp/work/q3/unhealthy.txt)\n"
     "sleep 3; docker ps --format '{{.Names}}\\t{{.Status}}'\n\n"
     "# health 필터 값은 starting, healthy, unhealthy, none(헬스 체크 없음) 이다\n"
     "# restart 는 --tmpfs 를 비우므로 멈춤 표시(/run/app/hang)도 사라진다. 원인이 남아 있다면 다시 unhealthy 가 된다\n"
     "# 일반 docker 는 unhealthy 를 스스로 재시작하지 않는다. Swarm·쿠버네티스(liveness)·autoheal 같은 감시 도구가 그 일을 맡는다",
     S3,
     [chk('unhealthy 였던 컨테이너 이름을 정확히 적었다',
          '[ -f /tmp/work/q3/unhealthy.txt ] && [ "$(sed "s/[[:space:]]*$//" /tmp/work/q3/unhealthy.txt | grep -v "^$" | sort)" = "$(cat /tmp/work/.bad3)" ]'),
      chk('unhealthy 였던 것만 같은 컨테이너로 재시작되어 healthy 다',
          'for s in $(cat /tmp/work/.bad3); do set -- $(grep "^$s " /tmp/work/.st3); '
          '[ "$(docker inspect -f "{{.Id}}" $s 2>/dev/null)" = "$2" ] && [ "$(docker inspect -f "{{.State.StartedAt}}" $s)" != "$3" ] || exit 1; '
          'i=0; until [ "$(docker inspect -f "{{.State.Health.Status}}" $s)" = healthy ]; do i=$((i+1)); [ $i -gt 16 ] && exit 1; sleep 0.25; done; done'),
      chk('나머지 컨테이너는 재시작하지 않았다',
          'while read s id st; do grep -qx "$s" /tmp/work/.bad3 && continue; '
          '[ "$(docker inspect -f "{{.Id}} {{.State.StartedAt}} {{.State.Running}}" $s 2>/dev/null)" = "$id $st true" ] || exit 1; done < /tmp/work/.st3')])

# 4 다시 빌드한 뒤에도 옛 이미지로 도는 컨테이너
S4 = setup(r'''mkdir -p q4 && cd q4
printf 'FROM alpine:3.19\nRUN echo 2.4.0 > /VERSION\nCMD ["sh", "-c", "trap \\"exit 0\\" TERM; while :; do sleep 1; done"]\n' > Dockerfile
docker build -q -t shop-api:latest . >/dev/null
for i in 1 2 3 4 5; do echo "$(od -An -N2 -tu2 /dev/urandom | tr -d ' ') w$i"; done | sort -n | head -2 | awk '{print $2}' | sort > /tmp/work/.old4
for w in $(cat /tmp/work/.old4); do
  docker run -d --name $w --restart unless-stopped -e SHARD=${w#w} shop-api:latest >/dev/null
done
sed -i 's/2.4.0/2.5.0/' Dockerfile
docker build -q -t shop-api:latest . >/dev/null
for i in 1 2 3 4 5; do grep -qx "w$i" /tmp/work/.old4 || docker run -d --name w$i --restart unless-stopped -e SHARD=$i shop-api:latest >/dev/null; done
docker image inspect -f '{{.Id}}' shop-api:latest > /tmp/work/.newimg4
for i in 1 2 3 4 5; do echo "w$i $(docker inspect -f '{{.Id}} {{.State.StartedAt}}' w$i)"; done > /tmp/work/.st4''')

b.nt('이미지를 다시 빌드한 뒤에도 옛 이미지로 도는 컨테이너 바꾸기',
     '워커 컨테이너 `w1` ~ `w5` 는 모두 `shop-api:latest` 로 만들었고, 각자 `-e SHARD=번호` 와 `--restart unless-stopped` 로 돌고 있습니다. '
     '어제 `shop-api:latest` 를 2.5.0 으로 다시 빌드했는데, 워커 몇 개는 여전히 2.4.0 을 돌리고 있습니다(이미지 안의 `/VERSION`).\n\n'
     '1. 옛 이미지로 도는 워커의 이름을 한 줄에 하나씩 `/tmp/work/q4/stale.txt` 에 쓰세요.\n'
     '2. 그 워커만 지금의 `shop-api:latest` 로 **같은 이름과 같은 설정(SHARD, 재시작 정책)** 으로 다시 만드세요. 이미 새 이미지로 도는 워커는 건드리지 마세요.',
     '`docker inspect -f \'{{.Config.Image}}\' w1` 은 만들 때 적은 이름(`shop-api:latest`)일 뿐이고, 실제로 쓰는 이미지는 `{{.Image}}`(ID)입니다. '
     '지금 태그가 가리키는 ID 는 `docker image inspect -f \'{{.Id}}\' shop-api:latest` 입니다. 둘을 비교하세요. '
     '`docker ps` 의 IMAGE 칸이 이름 대신 짧은 ID 로 보이는 것도 단서입니다. `docker restart` 는 컨테이너를 같은 이미지로 다시 켤 뿐이라 새 이미지로 바뀌지 않습니다.',
     "docker ps --format '{{.Names}}\\t{{.Image}}'          # 옛 것은 IMAGE 가 짧은 ID 로 보인다\n"
     "new=$(docker image inspect -f '{{.Id}}' shop-api:latest)\n"
     "for c in w1 w2 w3 w4 w5; do [ \"$(docker inspect -f '{{.Image}}' $c)\" = \"$new\" ] || echo $c; done > /tmp/work/q4/stale.txt\n"
     "cat /tmp/work/q4/stale.txt\n"
     "for c in $(cat /tmp/work/q4/stale.txt); do\n"
     "  docker inspect -f '{{.Config.Env}} {{.HostConfig.RestartPolicy.Name}}' $c\n"
     "  s=$(docker inspect -f '{{range .Config.Env}}{{println .}}{{end}}' $c | sed -n 's/^SHARD=//p')\n"
     "  docker rm -f $c && docker run -d --name $c --restart unless-stopped -e SHARD=$s shop-api:latest\n"
     "done\n"
     "for c in w1 w2 w3 w4 w5; do echo \"$c $(docker exec $c cat /VERSION)\"; done\n\n"
     "# 같은 태그로 다시 빌드하면 태그만 새 이미지로 옮겨 간다. 이 샌드박스(containerd 이미지 저장소)에서는 옛 이미지가 목록에서 바로 사라지고,\n"
     "# 예전 저장소 방식(overlay2)이라면 보통 이름 없는 <none> 이미지로 남으니 쓰는 컨테이너가 없어진 뒤 docker image prune 으로 정리한다\n"
     "# docker ps --filter ancestor=shop-api:latest 는 지금 태그가 가리키는 이미지로 만든 컨테이너만 보여 준다",
     S4,
     [chk('옛 이미지로 돌던 워커 이름을 정확히 적었다',
          '[ -f /tmp/work/q4/stale.txt ] && [ "$(sed "s/[[:space:]]*$//" /tmp/work/q4/stale.txt | grep -v "^$" | sort)" = "$(cat /tmp/work/.old4)" ]'),
      chk('다섯 워커 모두 새 이미지로 같은 SHARD·재시작 정책으로 돈다',
          'new=$(cat /tmp/work/.newimg4); for i in 1 2 3 4 5; do '
          '[ "$(docker inspect -f "{{.Image}} {{.State.Running}} {{.HostConfig.RestartPolicy.Name}}" w$i 2>/dev/null)" = "$new true unless-stopped" ] || exit 1; '
          'docker inspect -f "{{range .Config.Env}}{{println .}}{{end}}" w$i | grep -qx "SHARD=$i" || exit 1; done'),
      chk('이미 새 이미지로 돌던 워커는 건드리지 않았다',
          'while read w id st; do grep -qx "$w" /tmp/work/.old4 && continue; '
          '[ "$(docker inspect -f "{{.Id}} {{.State.StartedAt}}" $w 2>/dev/null)" = "$id $st" ] || exit 1; done < /tmp/work/.st4')])

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    1: '''cat /tmp/work/q1/wait-ready.sh

# 1초마다 세 가지를 확인하도록 바꾼다: 이번 시작 뒤의 로그에 ready 가 있으면 성공, 컨테이너가 멈췄으면 실패, 제한초만큼 돌면 실패
cat > /tmp/work/q1/wait-ready.sh <<'EOF'
#!/bin/sh
start=$(docker inspect -f '{{.State.StartedAt}}' "$1") || exit 1
for i in $(seq "$2"); do
  docker logs --since "$start" "$1" 2>&1 | grep -q 'status=ready' && exit 0
  [ "$(docker inspect -f '{{.State.Running}}' "$1")" = true ] || exit 1
  sleep 1
done
exit 1
EOF

# 재시작하고 바로 기다려 본다
docker restart -t 0 shop
sh /tmp/work/q1/wait-ready.sh shop 30; echo $?

# 초안의 문제 1: docker logs 는 재시작 전 줄도 보여 주므로 옛 status=ready 에 바로 걸린다. 그래서 --since 시작 시각을 준다
# 초안의 문제 2: logs -f | grep -m1 은 grep 이 끝나도 docker logs 가 다음 줄을 쓸 때까지 안 끝난다. 앱이 조용하면 영원히 기다린다
# 헬스 체크가 있는 이미지라면 {{.State.Health.Status}} 가 healthy 가 될 때까지 기다리는 방법도 있다''',
    4: '''# IMAGE 칸이 이름 대신 ID 로 나오는 것이 옛 이미지로 도는 워커다
docker ps

# 워커 안의 버전으로도 확인한다
for c in w1 w2 w3 w4 w5; do echo $c; docker exec $c cat /VERSION; done

''' + EX + '''# 옛 워커의 이름을 한 줄에 하나씩 적고, SHARD 값을 본다
echo w3 > /tmp/work/q4/stale.txt
echo w4 >> /tmp/work/q4/stale.txt
docker inspect -f '{{.Name}} {{.Config.Env}}' w3 w4

# 하나씩 지우고 같은 설정으로 다시 띄운다. 이제 latest 는 새 이미지다
docker rm -f w3
docker run -d --name w3 --restart unless-stopped -e SHARD=3 shop-api:latest
docker rm -f w4
docker run -d --name w4 --restart unless-stopped -e SHARD=4 shop-api:latest

# 같은 태그로 다시 빌드하면 태그만 새 이미지로 옮겨 가고, 이미 도는 컨테이너는 옛 이미지를 계속 쓴다. docker restart 로는 바뀌지 않는다''',
})

if __name__ == '__main__':
    preview(b)
