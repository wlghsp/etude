import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1286: 도커 단원 32(컨테이너 다루기) 실습 10 — 1263 뒤에 둔다. 실습 4개(퀴즈 없음).
# 근거: 2026-12-15 Jiho "작업 계속 진행하자" / "병렬로 에이전트 돌려서 작업량을 늘려줘"(코디네이터 전달). 단원 32 는 실습 26.9%.
#   같은 단원의 1284(다른 에이전트)는 수명주기·자원(재시작 정책·멈춤 신호·update·OOM·wait·--init·ulimit·cp·rename/라벨)을 맡아, 여기서는 "도는 컨테이너 들여다보기·디버깅" 만 다룬다.
# 비교한 세트(new_sets·migrations·02_content_snapshot 을 명령과 한국어 표현으로 grep): 단원 32 전부(퀴즈 171·244·191·249·195·250·199·251·203·252,
#   실습 743·488·1055·1100·1101·1102·1114·1135·1140·1146·1263), 225(inspect -f·range·index 기초), 231(logs·stats·cp·diff 기초), 554(log-opt·events 로 재시작 흔적·stats·ps -s),
#   498(--log-opt), 519(네트워크 문제), 1264(쓰기 레이어 데이터를 볼륨으로), 551(commit 은 객관식 오답 보기로만).
#   겹치지 않게: (1) 방화벽 경보의 출발지 IP 로 어느 컨테이너인지 찾고(두 번째 네트워크의 주소라 bridge 만 보면 없다) 지우지 않은 채 모든 네트워크에서 떼기
#   — 1284 Q4 가 호스트 PID→컨테이너(NSpid)를 맡아 PID 방향은 뺐다(리뷰 지적), 1274 는 두 네트워크의 기본 경로(gw-priority)·예약 주소, 533 은 bridge IP 읽기, 519 는 network rm 전에 떼기,
#   (2) --rm 으로 사라진 작업 컨테이너의 종료 코드를 events 의 라벨 필터로, 같은 이름의 재실행은 마지막 결과로 — 554 는 남아 있는 컨테이너 하나의 die 코드, 1100 은 ps -a 의 종료 코드,
#   (3) docker diff 로 앱이 쓰는 경로를 찾아(나중에만 쓰는 경로 포함) 그 경로만 tmpfs 로 열고 --read-only — 1102 는 쓰는 곳(/tmp)을 알려 주고 띄우기만, 1263 은 tmpfs noexec,
#   (4) 운영 중 손으로 고친 컨테이너의 변경을 docker diff 로 찾아 이미지 소스로 옮겨 다시 빌드(commit 하면 셸 기록·덤프가 이미지에 들어감) — 1140 은 원본으로 되돌리기, 1264 는 데이터를 볼륨으로.
#   검토했지만 뺀 것: logs --since/--until(1140), log-opt 회전(554·498), exec -u/-w/-e(488), stats 읽기(1101·554), 포트 주인(1101), inspect 로 다시 만들기(1114).
# 샌드박스 docker(dind, docker 29.x, containerd 저장소, busybox 셸, alpine:3.19 만 씀). 2026-12-15 클라우드 dind(dt-d)에서 확인:
#   docker 29 에는 옛 .NetworkSettings.IPAddress 칸이 없어(템플릿 오류) 네트워크별 .NetworkSettings.Networks·network inspect 의 IPv4Address 를 쓴다,
#   network disconnect 로 모든 네트워크를 떼도 컨테이너는 running 그대로다, gateway:2 를 docker commit 으로 만들면 history 에 Comment 가 buildkit.dockerfile.v0 이 아닌 줄이 생긴다
#   (commit 줄은 CreatedBy=컨테이너 명령, Comment=빈칸 또는 -m 값. 옛 빌더 DOCKER_BUILDKIT=0 은 CreatedBy 가 '/bin/sh -c ' 로 시작),
#   --rm 컨테이너는 ps -a 에서 사라져도 docker events 에 die(exitCode·name·라벨) 가 남고 --filter label=키=값 이 통한다,
#   --until 은 초 단위라 지금 이 초에 생긴 사건은 빠질 수 있다, events 는 최근 256개만 돌려준다(setup 은 60개 안쪽), docker diff 는 나중에 쓴 파일까지 실행 중에 보여 준다. 정답 값은 /tmp/work/.* (위협 모델 안).

def put(path, text):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"

PRE = ("docker rm -f -v $(docker ps -aq) >/dev/null 2>&1; docker rmi -f ledger:1 gateway:1 gateway:2 >/dev/null 2>&1; docker network rm render-back >/dev/null 2>&1; "
       "rm -rf /tmp/work; mkdir -p /tmp/work; "
       "docker image inspect alpine:3.19 >/dev/null 2>&1 || docker pull -q alpine:3.19 >/dev/null 2>&1; true\n")

def setup(body):
    return PRE + put('/tmp/work/.s.sh', 'set -e\ncd /tmp/work\numask 022\n' + body) + ' && sh /tmp/work/.s.sh; rc=$?; rm -f /tmp/work/.s.sh; exit $rc'

R = "$(od -An -N4 -tu4 /dev/urandom | tr -d ' ')"

b = SetBuilder(1286, '도커 컨테이너 다루기 손연습 10: 경보의 IP 로 컨테이너 찾아 격리하기, --rm 으로 사라진 작업의 종료 코드, docker diff 로 찾은 쓰기 경로만 열기, 손으로 고친 컨테이너를 이미지 소스로',
               '도는 컨테이너를 들여다보고 디버깅합니다. 방화벽 경보의 출발지 IP 로 컨테이너를 찾아 지우지 않고 격리하고, 이미 사라진 작업 컨테이너의 결과를 이벤트에서 찾고, '
               '앱이 실제로 쓰는 경로를 docker diff 로 찾아 읽기 전용 컨테이너로 바꾸고, 운영 중 손으로 고친 내용을 이미지 소스로 옮깁니다.',
               'docker', '도커', 32, 0, '🔎',
               [{"title": "docker network inspect", "url": "https://docs.docker.com/reference/cli/docker/network/inspect/"},
                {"title": "docker system events", "url": "https://docs.docker.com/reference/cli/docker/system/events/"},
                {"title": "docker container diff", "url": "https://docs.docker.com/reference/cli/docker/container/diff/"},
                {"title": "docker network disconnect", "url": "https://docs.docker.com/reference/cli/docker/network/disconnect/"}], 1286)
b.use_case = '방화벽 경보의 IP 로 컨테이너를 찾아 격리하거나, --rm 으로 사라진 작업의 실패를 찾거나, 앱이 쓰는 경로를 찾아 읽기 전용으로 바꾸거나, 손으로 고친 컨테이너를 제대로 고칠 때 써요.'

# 1 경보의 출발지 IP 로 컨테이너 찾아 네트워크만 끊기
S1 = setup(r'''set -- amber birch cedar delta ember
r() { echo $(( $(od -An -N2 -tu2 /dev/urandom | tr -d ' ') % $1 )); }
n=$(( $(r 5) + 1 ))
eval "BAD=\${$n}"
NET="10.$(( $(r 200) + 20 )).$(( $(r 250) + 1 ))"
docker network create --subnet $NET.0/24 render-back >/dev/null
for t in "$@"; do
  docker run -d --name render-$t --label team=render alpine:3.19 sh -c "trap 'exit 0' TERM; while :; do sleep 1; done" >/dev/null
done
# 뒷단 네트워크에는 이름 순이 아닌 순서로, 띄엄띄엄한 주소로 붙인다
OFF=$(r 5); BASE=$(( $(r 150) + 20 )); STEP=$(( $(r 7) + 3 ))
i=0; while [ $i -lt 5 ]; do
  k=$(( (i + OFF) % 5 + 1 )); eval "t=\${$k}"
  docker network connect --ip $NET.$(( BASE + i * STEP )) render-back render-$t
  i=$((i+1))
done
IP=$(docker inspect -f '{{(index .NetworkSettings.Networks "render-back").IPAddress}}' render-$BAD)
[ -n "$IP" ]
echo "render-$BAD" > /tmp/work/.bad1
docker inspect -f '{{.Id}}' render-$BAD > /tmp/work/.id1
mkdir -p /tmp/work/q1
echo "$(date -u +%Y-%m-%dT%H:%M:%SZ) egress-guard: 허용되지 않은 연결 시도 proto=tcp src=$IP:$(( $(r 20000) + 40000 )) dst=203.0.113.77:4444 action=drop" > /tmp/work/q1/alert.log''')

b.nt('방화벽 경보의 출발지 IP 로 컨테이너를 찾아 지우지 않고 격리하기',
     '도커 호스트의 방화벽이 경보를 남겼습니다: `/tmp/work/q1/alert.log`. 어떤 컨테이너가 허용되지 않은 주소로 연결을 시도했는데, 경보에는 **출발지 IP(`src=`)** 만 있습니다. '
     '호스트에는 같은 이미지·같은 명령으로 도는 `render-*` 컨테이너가 다섯 개 있고, 모두 기본 `bridge` 와 뒷단 네트워크 `render-back` 두 곳에 붙어 있습니다.\n\n'
     '1. 그 IP 를 쓰는 컨테이너를 찾아 이름을 `/tmp/work/q1/culprit.txt` 에 한 줄로 쓰세요(예: `render-xxx`).\n'
     '2. 조사를 위해 그 컨테이너는 **지우지도 멈추지도 말고**, 붙어 있는 **모든 네트워크에서 떼어** 밖과 통신하지 못하게 하세요.\n'
     '- 다른 `render-*` 컨테이너는 그대로 돌고 두 네트워크에 그대로 붙어 있어야 합니다.',
     '컨테이너는 네트워크마다 주소를 하나씩 따로 받습니다. 그래서 `bridge` 만 보면 경보의 IP 가 나오지 않을 수 있습니다. '
     '`docker network ls` 로 네트워크를 보고, `docker network inspect -f \'{{range .Containers}}{{.Name}} {{.IPv4Address}}{{println}}{{end}}\' 네트워크` 로 그 네트워크의 컨테이너별 주소를 봅니다. '
     '컨테이너 쪽에서 보려면 `docker inspect -f \'{{range $k, $v := .NetworkSettings.Networks}}{{$k}}={{$v.IPAddress}} {{end}}\' 이름` 을 씁니다. '
     '떼는 것은 `docker network disconnect 네트워크 이름` 입니다.',
     "cat /tmp/work/q1/alert.log\n"
     "IP=$(sed -n 's/.*src=\\([0-9.]*\\):.*/\\1/p' /tmp/work/q1/alert.log)\n"
     "docker network ls\n"
     "# 네트워크마다 컨테이너 주소를 펼쳐 놓고 경보의 IP 를 찾는다(bridge 만 보면 없다)\n"
     "for n in $(docker network ls --format '{{.Name}}'); do\n"
     "  docker network inspect -f '{{range .Containers}}{{.Name}} {{.IPv4Address}}{{println}}{{end}}' $n\n"
     "done | grep \" $IP/\"\n"
     "c=$(for n in $(docker network ls --format '{{.Name}}'); do docker network inspect -f '{{range .Containers}}{{.Name}} {{.IPv4Address}}{{println}}{{end}}' $n; done | awk -v ip=\"$IP\" '$2 ~ \"^\" ip \"/\" {print $1}')\n"
     "echo $c > /tmp/work/q1/culprit.txt\n"
     "for n in $(docker inspect -f '{{range $k, $v := .NetworkSettings.Networks}}{{$k}} {{end}}' $c); do docker network disconnect $n $c; done\n"
     "docker inspect -f '{{.State.Status}} [{{range $k, $v := .NetworkSettings.Networks}}{{$k}} {{end}}]' $c   # running []\n\n"
     "# 이 도커 버전(29)에서는 옛 .NetworkSettings.IPAddress 칸이 없어 오류가 난다. 네트워크별 .NetworkSettings.Networks 를 본다\n"
     "# 한 네트워크(render-back)에서만 떼면 bridge 로는 여전히 밖에 나갈 수 있다. 붙은 네트워크를 모두 뗀다\n"
     "# 지우거나 멈추면 메모리 속 흔적과 열린 연결 정보를 잃는다. 네트워크만 떼면 그대로 둔 채 docker exec·docker diff 로 조사할 수 있다",
     S1,
     [chk('culprit.txt 에 경보 IP 의 컨테이너 이름을 적었다',
          '[ -f /tmp/work/q1/culprit.txt ] && [ "$(tr -d " \\r" < /tmp/work/q1/culprit.txt | grep -v "^$")" = "$(cat /tmp/work/.bad1)" ]'),
      chk('그 컨테이너는 지우지 않고 돌고 있으며 어떤 네트워크에도 붙어 있지 않다',
          'c=$(cat /tmp/work/.bad1); [ "$(docker inspect -f "{{.Id}} {{.State.Status}}" $c 2>/dev/null)" = "$(cat /tmp/work/.id1) running" ] && '
          '[ -z "$(docker inspect -f "{{range \\$k, \\$v := .NetworkSettings.Networks}}{{\\$k}}{{end}}" $c)" ]'),
      chk('다른 render 컨테이너는 그대로 돌고 bridge 와 render-back 에 붙어 있다',
          'b=$(cat /tmp/work/.bad1); n=0; for c in $(docker ps -a --filter label=team=render --format "{{.Names}}"); do [ "$c" = "$b" ] && continue; '
          '[ "$(docker inspect -f "{{.State.Status}} {{range \\$k, \\$v := .NetworkSettings.Networks}}{{\\$k}},{{end}}" $c)" = "running bridge,render-back," ] || exit 1; n=$((n+1)); done; [ $n -eq 4 ]')])

# 2 --rm 으로 사라진 작업의 종료 코드
S2 = setup(r'''r() { echo $(( $(od -An -N1 -tu1 /dev/urandom | tr -d ' ') % $1 )); }
code() { if [ $(r 2) -eq 0 ]; then echo 0; else set -- 1 2 3 4 5 7 9 42 64 70; shift $(r 10); echo $1; fi; }
: > /tmp/work/.res2
set -- backup billing export index report sync thumbs
FLIP=$(( $(r 7) + 1 )); UNFLIP=$(( (FLIP + $(r 6)) % 7 + 1 ))
k=0
for j in "$@"; do
  k=$((k+1)); c=$(code)
  [ $k -eq $FLIP ] && c=0
  [ $k -eq $UNFLIP ] && c=$(set -- 3 5 9 13; shift $(r 4); echo $1)
  docker run --rm --name nightly-$j --label batch=nightly alpine:3.19 sh -c "echo run $j; exit $c" >/dev/null 2>&1 || true
  echo "nightly-$j $c" >> /tmp/work/.res2
done
# 처음엔 성공했다가 다시 돌려 실패한 작업, 처음엔 실패했다가 다시 돌려 성공한 작업
j=$(set -- "$@"; shift $((FLIP - 1)); echo $1); c=$(set -- 2 6 11; shift $(r 3); echo $1)
docker run --rm --name nightly-$j --label batch=nightly alpine:3.19 sh -c "exit $c" >/dev/null 2>&1 || true
sed -i "s/^nightly-$j .*/nightly-$j $c/" /tmp/work/.res2
j=$(set -- "$@"; shift $((UNFLIP - 1)); echo $1)
docker run --rm --name nightly-$j --label batch=nightly alpine:3.19 sh -c "exit 0" >/dev/null 2>&1 || true
sed -i "s/^nightly-$j .*/nightly-$j 0/" /tmp/work/.res2
# 같은 시간대에 끝난 다른 작업(야간 배치가 아님)
docker run --rm --name adhoc-cleanup --label batch=adhoc alpine:3.19 sh -c "exit 1" >/dev/null 2>&1 || true
docker run --name nightly-scratch alpine:3.19 sh -c "exit 8" >/dev/null 2>&1 || true
docker run -d --name nightly-queue --label batch=nightly alpine:3.19 sh -c "trap 'exit 0' TERM; while :; do sleep 1; done" >/dev/null
grep -v ' 0$' /tmp/work/.res2 | sort > /tmp/work/.ans2
[ -s /tmp/work/.ans2 ] || { echo "nightly-thumbs 4" > /tmp/work/.ans2; docker run --rm --name nightly-thumbs --label batch=nightly alpine:3.19 sh -c "exit 4" >/dev/null 2>&1 || true; }
sleep 1''')

b.nt('--rm 으로 돌아 흔적이 없는 야간 작업 중 실패한 것 찾기',
     '야간 배치는 `docker run --rm --label batch=nightly --name nightly-작업 ...` 으로 돌아서 끝나면 컨테이너가 지워집니다. 그래서 `docker ps -a` 에는 남은 것이 없는데, '
     '아침에 "어젯밤 배치 중 실패한 게 있다" 는 연락을 받았습니다. 몇 작업은 담당자가 손으로 **같은 이름으로 다시 돌렸습니다**.\n\n'
     '라벨 `batch=nightly` 로 돌았던 작업 가운데 **마지막 실행이 0 이 아닌 코드로 끝난 것**을 `/tmp/work/q2/failed.txt` 에 `이름 종료코드` 로 한 줄에 하나씩, 이름 순으로 쓰세요.\n'
     '- 다시 돌려서 성공한 작업은 넣지 않습니다. 라벨이 다른 작업, 아직 도는 컨테이너는 넣지 않습니다.',
     '지워진 컨테이너도 도커 데몬의 사건 기록(`docker events`)에는 남습니다. 지난 일을 보려면 `--since`(예: `2h`, 밤사이 일이면 더 넓게)와 `--until` 을 함께 줘야 바로 끝납니다(`--until` 이 없으면 새 사건을 계속 기다립니다). '
     '`--filter label=키=값`, `--filter event=die` 로 좁히고, `--format \'{{.Actor.Attributes.name}} {{.Actor.Attributes.exitCode}}\'` 로 필요한 값만 뽑으세요. '
     '사건은 시간 순으로 나오므로 같은 이름이 여러 번 나오면 마지막 줄이 마지막 실행입니다.',
     "mkdir -p /tmp/work/q2\n"
     "docker events --since 2h --until \"$(( $(date +%s) + 1 ))\" --filter label=batch=nightly --filter event=die \\\n"
     "  --format '{{.Actor.Attributes.name}} {{.Actor.Attributes.exitCode}}' > /tmp/work/q2/all-dies.txt\n"
     "cat /tmp/work/q2/all-dies.txt\n"
     "# 이름별 마지막 결과만 남기고, 0 이 아닌 것만\n"
     "awk '{last[$1]=$2} END {for (n in last) if (last[n] != 0) print n, last[n]}' /tmp/work/q2/all-dies.txt | sort > /tmp/work/q2/failed.txt\n"
     "cat /tmp/work/q2/failed.txt\n\n"
     "# docker events 는 데몬 메모리에 최근 사건만 들고 있고(이 샌드박스에서는 256개), 데몬을 다시 켜면 사라진다. 오래 남길 결과는 작업이 직접 남기게 하는 것이 맞다\n"
     "# --until 은 초 단위라 바로 이 초에 끝난 사건은 빠질 수 있다. 그래서 지금보다 1초 뒤를 준다\n"
     "# nightly-scratch 는 라벨이 없고, nightly-queue 는 아직 돈다(die 가 없다). 이름만 보고 고르면 틀린다",
     S2,
     [chk('failed.txt 가 마지막 실행 기준 실패한 야간 작업과 코드만 담았다',
          'f=/tmp/work/q2/failed.txt; [ -f $f ] && [ "$(sed "s/\\r//; s/[[:space:]]*$//; s/[[:space:]][[:space:]]*/ /g" $f | grep -v "^$")" = "$(cat /tmp/work/.ans2)" ]'),
      chk('아직 도는 nightly-queue 는 그대로 돈다',
          '[ "$(docker inspect -f "{{.State.Running}}" nightly-queue 2>/dev/null)" = true ]')])

# 3 docker diff 로 찾은 쓰기 경로만 tmpfs
APP3 = r'''#!/bin/sh
set -e
trap 'exit 0' TERM
echo $$ > /run/ledger.pid
mkdir -p /var/cache/ledger
date > /var/cache/ledger/warm.idx
echo "ledger $LEDGER_ID up"
n=0
while :; do
  n=$((n+1))
  echo "tick $n" > /tmp/ledger.tick
  if [ $((n % 4)) -eq 0 ]; then echo "batch $n" >> "$SPOOL/outbox.log"; echo "flush ok $n"; fi
  sleep 1
done
'''
S3 = setup(r'''D=q$(( $(od -An -N2 -tu2 /dev/urandom | tr -d ' ') % 900 + 100 ))
ID=''' + R + r'''
mkdir -p q3src && cd q3src
''' + put('ledger.sh', APP3) + r'''
chmod 755 ledger.sh
printf 'FROM alpine:3.19\nENV SPOOL=/var/spool/ledger-%s\nRUN mkdir -p /var/spool/ledger-%s /var/lib/ledger && echo seed > /var/lib/ledger/seed.dat\nCOPY ledger.sh /app/ledger.sh\nCMD ["/app/ledger.sh"]\n' $D $D > Dockerfile
docker build -q -t ledger:1 . >/dev/null
cd /tmp/work && rm -rf q3src
docker run -d --name ledger -e LEDGER_ID=$ID ledger:1 >/dev/null
echo "/var/spool/ledger-$D" > /tmp/work/.sp3
echo "$ID" > /tmp/work/.id3
i=0; until docker logs ledger 2>&1 | grep -q "flush ok"; do i=$((i+1)); [ $i -lt 40 ]; sleep 0.25; done''')

b.nt('docker diff 로 앱이 쓰는 곳을 찾아 읽기 전용 컨테이너로 바꾸기',
     '보안 점검에서 `ledger` 컨테이너의 루트 파일 시스템을 **읽기 전용**(`--read-only`)으로 바꾸라는 요구가 나왔습니다. '
     '그런데 앱이 어디에 쓰는지 아무도 모릅니다. 앞서 누군가 `--read-only` 와 `--tmpfs /tmp` 만 주고 띄웠더니 앱이 바로 죽었습니다.\n\n'
     '`ledger` 를 **같은 이미지(`ledger:1`)와 같은 환경 변수**로, 루트는 읽기 전용, **앱이 실제로 쓰는 폴더만 tmpfs** 로 열어 다시 만드세요. 앱이 계속 돌면서 주기적인 `flush ok` 까지 찍어야 합니다.\n'
     '- `/`, `/var`, `/var/spool`, `/var/cache`, `/etc`, `/app` 처럼 넓은 곳을 통째로 열면 안 됩니다. 쓰는 파일이 든 가장 가까운 폴더만 엽니다.\n'
     '- 이미지에 든 `/var/lib/ledger/seed.dat` 는 가리지 마세요.',
     '지금 도는(쓰기 가능한) `ledger` 를 지우기 **전에** `docker diff ledger` 를 보세요. `A` 는 추가, `C` 는 바뀜, `D` 는 지움입니다. 폴더에 `C` 가 붙은 것은 그 안에서 무언가 바뀌었다는 뜻일 뿐입니다. '
     '앱은 어떤 파일은 시작할 때, 어떤 파일은 몇 초에 한 번만 쓰니 앱이 충분히 돈 뒤의 diff 를 보세요. '
     '환경 변수는 `docker inspect -f \'{{range .Config.Env}}{{println .}}{{end}}\' ledger` 로 봅니다(이미지에서 온 것도 함께 보입니다).',
     "docker diff ledger\n"
     "# C /run          A /run/ledger.pid\n# C /tmp          A /tmp/ledger.tick\n# C /var  C /var/cache  A /var/cache/ledger  A /var/cache/ledger/warm.idx\n# C /var/spool/ledger-NNN  A /var/spool/ledger-NNN/outbox.log\n"
     "id=$(docker inspect -f '{{range .Config.Env}}{{println .}}{{end}}' ledger | sed -n 's/^LEDGER_ID=//p')\n"
     "sp=$(docker diff ledger | sed -n 's#^A \\(/var/spool/[^/]*\\)/outbox.log$#\\1#p')\n"
     "docker rm -f ledger\n"
     "docker run -d --name ledger -e LEDGER_ID=$id --read-only --tmpfs /run --tmpfs /tmp --tmpfs /var/cache/ledger --tmpfs $sp ledger:1\n"
     "sleep 5; docker logs ledger                  # ledger ... up, flush ok 4\n\n"
     "# /var/spool/ledger-NNN 은 4초에 한 번만 써서 시작 직후의 diff 나 시작 로그만 보면 놓친다\n"
     "# tmpfs 는 컨테이너가 멈추면 비워진다. outbox 가 재시작 뒤에도 남아야 한다면 그 폴더만 tmpfs 대신 볼륨으로 붙인다\n"
     "# 넓은 곳(/var 등)을 tmpfs 로 덮으면 이미지에 든 파일(/var/lib/ledger/seed.dat)까지 가려지고, 앱이 아무 데나 쓰는 것도 막지 못한다",
     S3,
     [chk('ledger 가 ledger:1 로, 같은 LEDGER_ID 로, 루트 읽기 전용으로 떠 있다',
          '[ "$(docker inspect -f "{{.Config.Image}} {{.HostConfig.ReadonlyRootfs}} {{.State.Running}}" ledger 2>/dev/null)" = "ledger:1 true true" ] && '
          'docker inspect -f "{{range .Config.Env}}{{println .}}{{end}}" ledger | grep -qx "LEDGER_ID=$(cat /tmp/work/.id3)"'),
      chk('넓은 곳을 통째로 열지 않았고 seed.dat 가 보인다',
          'for m in $(docker inspect -f "{{range \\$k, \\$v := .HostConfig.Tmpfs}}{{\\$k}} {{end}}{{range .Mounts}}{{.Destination}} {{end}}" ledger); do '
          'case "$m" in /|/var|/var/|/var/spool|/var/spool/|/var/cache|/var/cache/|/etc|/etc/*|/app|/app/*|/var/lib|/var/lib/*|/usr|/usr/*) exit 1;; esac; done; '
          'docker exec ledger cat /var/lib/ledger/seed.dat 2>/dev/null | grep -qx seed'),
      chk('이번 실행에서 앱이 주기적인 flush 까지 해 내고 계속 돈다',
          'sp=$(cat /tmp/work/.sp3); i=0; until docker logs ledger 2>&1 | grep -q "^flush ok"; do i=$((i+1)); [ $i -gt 28 ] && exit 1; sleep 0.25; done; '
          '[ "$(docker inspect -f "{{.State.Running}} {{.RestartCount}}" ledger)" = "true 0" ] && docker exec ledger test -s $sp/outbox.log')])

# 4 손으로 고친 컨테이너를 이미지 소스로
RUN4 = r'''#!/bin/sh
trap 'exit 0' TERM
. /etc/gateway/gateway.conf
if [ -n "$blocklist" ]; then [ -r "$blocklist" ] || { echo "blocklist $blocklist not found" >&2; exit 1; }; nb=$(grep -c . "$blocklist"); else nb=0; fi
echo "gateway up timeout=$upstream_timeout blocked=$nb"
while :; do sleep 1; done
'''
S4 = setup(r'''T=$(( $(od -An -N1 -tu1 /dev/urandom | tr -d ' ') % 40 + 20 ))
NB=$(( $(od -An -N1 -tu1 /dev/urandom | tr -d ' ') % 4 + 3 ))
TOK=''' + R + r'''
mkdir -p gw && cd gw
''' + put('run.sh', RUN4) + r'''
chmod 755 run.sh
printf 'listen=8080\nupstream=http://billing:9000\nupstream_timeout=5\n' > gateway.conf
printf 'FROM alpine:3.19\nCOPY gateway.conf /etc/gateway/gateway.conf\nCOPY run.sh /app/run.sh\nCMD ["/app/run.sh"]\n' > Dockerfile
docker build -q -t gateway:1 . >/dev/null
md5sum run.sh > /tmp/work/.md5run4
cd /tmp/work
docker run -d --name gateway -p 18080:8080 -e REGION=ap-seoul gateway:1 >/dev/null
# 당번이 밤중에 안에서 직접 고쳤다: 타임아웃을 늘리고 차단 목록을 붙였다. 디버깅하다 셸 기록과 덤프도 남겼다
docker exec gateway sh -c "sed -i 's/^upstream_timeout=.*/upstream_timeout=$T/' /etc/gateway/gateway.conf && echo blocklist=/etc/gateway/blocklist.txt >> /etc/gateway/gateway.conf && \
  i=0; while [ \$i -lt $NB ]; do i=\$((i+1)); echo 198.51.100.\$(( (\$i * 37 + $T) % 250 + 1 )); done > /etc/gateway/blocklist.txt && \
  printf 'cat /etc/gateway/gateway.conf\nexport ADMIN_TOKEN=$TOK\nwget -qO- --header \"X-Admin: \$ADMIN_TOKEN\" http://billing:9000/admin/stats\nvi /etc/gateway/gateway.conf\n' > /root/.ash_history && \
  head -c 3000000 /dev/urandom > /tmp/heap-1.dump"
docker restart -t 1 gateway >/dev/null
i=0; until docker logs gateway 2>&1 | grep -q "blocked=$NB"; do i=$((i+1)); [ $i -lt 40 ]; sleep 0.25; done
docker exec gateway md5sum /etc/gateway/gateway.conf /etc/gateway/blocklist.txt | cut -c1-32 > /tmp/work/.md5fix4
echo "gateway up timeout=$T blocked=$NB" > /tmp/work/.line4''')

b.nt('운영 중 손으로 고친 컨테이너를 이미지 소스로 옮기기',
     '어젯밤 당번이 `gateway` 컨테이너 안에 들어가 설정을 직접 고치고 재시작해 장애를 막았습니다. 지금 잘 돌지만, 컨테이너를 새로 만들면 고친 내용이 사라집니다. '
     '이미지 소스는 `/tmp/work/gw` 입니다. 당번은 무엇을 바꿨는지 기록을 남기지 않았습니다.\n\n'
     '1. 당번이 **설정으로 바꾼 것**을 모두 찾아 소스(`/tmp/work/gw`)에 반영하고, 그 소스로 `gateway:2` 를 빌드하세요. `run.sh` 는 고치지 않습니다.\n'
     '2. `gateway:2` 에는 당번이 디버깅하다 남긴 것(셸 기록, 덤프 파일)이 들어가면 안 됩니다. 셸 기록에는 관리자 토큰이 있습니다.\n'
     '3. `gateway` 컨테이너를 `gateway:2` 로 다시 만드세요. 포트 공개(`18080->8080`)와 환경 변수 `REGION` 은 그대로입니다.',
     '`docker diff gateway` 는 이미지와 비교해 컨테이너 안에서 바뀐(`C`)·추가된(`A`) 파일을 모두 보여 줍니다. 그중 무엇이 설정이고 무엇이 찌꺼기인지 가려야 합니다. '
     '바뀐 파일은 `docker exec gateway cat 경로` 나 `docker cp` 로 꺼내 소스와 비교하세요. '
     '`docker commit` 은 쓰기 레이어 전체를 그대로 굳히므로 diff 에 보이는 것이 모두 이미지에 들어가고, 다음 빌드 때 소스에서는 다시 사라집니다.',
     "docker diff gateway\n"
     "# C /etc/gateway/gateway.conf   A /etc/gateway/blocklist.txt   A /root/.ash_history   A /tmp/heap-1.dump\n"
     "cd /tmp/work/gw\n"
     "docker exec gateway cat /etc/gateway/gateway.conf | diff gateway.conf -     # upstream_timeout 이 바뀌고 blocklist= 줄이 늘었다\n"
     "docker exec gateway cat /etc/gateway/gateway.conf > gateway.conf\n"
     "docker exec gateway cat /etc/gateway/blocklist.txt > blocklist.txt\n"
     "sed -i 's#^COPY gateway.conf .*#&\\nCOPY blocklist.txt /etc/gateway/blocklist.txt#' Dockerfile\n"
     "docker build -t gateway:2 .\n"
     "docker rm -f gateway\n"
     "docker run -d --name gateway -p 18080:8080 -e REGION=ap-seoul gateway:2\n"
     "sleep 1; docker logs gateway; docker diff gateway       # 새 컨테이너는 아무것도 바꾸지 않았다\n\n"
     "# docker commit gateway gateway:2 로도 지금 당장은 돈다. 하지만 /root/.ash_history(토큰)와 3MB 덤프가 이미지 층에 영원히 남고,\n"
     "# 소스에는 고친 내용이 없어 다음 CI 빌드가 고친 것을 되돌린다. diff 는 '무엇을 소스로 옮길지' 찾는 데 쓰고 고친 것은 소스로 빌드한다",
     S4,
     [chk('소스의 설정이 당번이 고친 것과 같고 run.sh 는 그대로다',
          'cd /tmp/work/gw 2>/dev/null || exit 1; [ "$(md5sum gateway.conf blocklist.txt 2>/dev/null | cut -c1-32)" = "$(cat /tmp/work/.md5fix4)" ] && md5sum -c -s /tmp/work/.md5run4'),
      chk('gateway:2 가 고친 설정을 담았고 셸 기록·덤프는 없다',
          '[ "$(docker run --rm gateway:2 md5sum /etc/gateway/gateway.conf /etc/gateway/blocklist.txt 2>/dev/null | cut -c1-32)" = "$(cat /tmp/work/.md5fix4)" ] && '
          'docker run --rm gateway:2 sh -c "! ls /root/.ash_history /tmp/heap-1.dump >/dev/null 2>&1" && '
          '! docker image history --no-trunc --format "{{.Comment}}|{{.CreatedBy}}" gateway:2 | grep -v "^buildkit\\.dockerfile\\.v0|" | grep -qv "^|/bin/sh -c "'),
      chk('gateway 가 gateway:2 로, 같은 포트·REGION 으로 고친 설정을 읽고 돈다',
          '[ "$(docker inspect -f "{{.Config.Image}} {{.State.Running}} {{(index (index .HostConfig.PortBindings \\"8080/tcp\\") 0).HostPort}}" gateway 2>/dev/null)" = "gateway:2 true 18080" ] || exit 1; '
          'docker inspect -f "{{range .Config.Env}}{{println .}}{{end}}" gateway | grep -qx REGION=ap-seoul || exit 1; '
          'i=0; until docker logs gateway 2>&1 | grep -qxF "$(cat /tmp/work/.line4)"; do i=$((i+1)); [ $i -gt 20 ] && exit 1; sleep 0.25; done')])

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    1: '''# src= 뒤의 주소를 읽는다
cat /tmp/work/q1/alert.log

# 두 네트워크에 붙은 컨테이너와 주소를 본다
docker network inspect -f '{{range .Containers}}{{.Name}} {{.IPv4Address}}{{println}}{{end}}' bridge render-back

''' + EX + '''# 그 주소를 쓰는 컨테이너의 이름을 적고 두 네트워크에서 모두 뗀다
echo render-cedar > /tmp/work/q1/culprit.txt
docker network disconnect bridge render-cedar
docker network disconnect render-back render-cedar

# 돌고 있지만(running) 붙은 네트워크가 없는지 본다
docker inspect -f '{{.State.Status}} {{json .NetworkSettings.Networks}}' render-cedar

# 지우거나 멈추면 메모리와 프로세스 같은 조사 자료가 사라진다. 네트워크만 떼면 그대로 두고 살펴볼 수 있다''',
    2: '''# 컨테이너는 지워졌어도 도커가 끝난 기록(die 이벤트)을 들고 있다. 시간 순서로 나온다
docker events --since 2h --until 0s --filter label=batch=nightly --filter event=die --format '{{.Actor.Attributes.name}} {{.Actor.Attributes.exitCode}}'

''' + EX + '''# 이름마다 맨 아래(마지막) 줄만 보고, 숫자가 0 이 아닌 것을 이름 순으로 적는다
mkdir -p /tmp/work/q2
cat > /tmp/work/q2/failed.txt <<'EOF'
nightly-backup 42
nightly-billing 4
nightly-index 5
EOF

# docker events 는 데몬 메모리에 최근 사건만 들고 있고, 데몬을 다시 켜면 사라진다. 오래 남길 결과는 작업이 직접 남기게 하는 것이 맞다
# nightly-scratch 는 라벨이 없고, nightly-queue 는 아직 돈다(die 가 없다). 이름만 보고 고르면 틀린다''',
    3: '''# 앱이 만들거나 바꾼 파일을 본다 (A 는 새로 생긴 것, C 는 바뀐 폴더). 가끔 쓰는 곳도 있으니 몇 초 기다렸다 본다
sleep 5
docker diff ledger

# 다시 만들 때 쓸 환경 변수를 본다
docker inspect -f '{{.Config.Env}}' ledger

''' + EX + '''# A 로 나온 파일이 든 폴더 넷만 tmpfs 로 열고 나머지는 읽기 전용으로 띄운다
docker rm -f ledger
docker run -d --name ledger -e LEDGER_ID=2411965790 --read-only --tmpfs /run --tmpfs /tmp --tmpfs /var/cache/ledger --tmpfs /var/spool/ledger-q456 ledger:1
sleep 5
docker logs ledger

# tmpfs 는 컨테이너가 멈추면 비워진다. outbox 가 재시작 뒤에도 남아야 한다면 그 폴더만 tmpfs 대신 볼륨으로 붙인다
# 넓은 곳(/var 등)을 tmpfs 로 덮으면 이미지에 든 파일(/var/lib/ledger/seed.dat)까지 가려지고, 앱이 아무 데나 쓰는 것도 막지 못한다''',
})

if __name__ == '__main__':
    preview(b)
