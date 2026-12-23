import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1416: 도커 단원 32(컨테이너 다루기) 실습 — 컨테이너가 호스트·다른 컨테이너와 나누는 자원과 공간. 실습 5개(퀴즈 없음).
# 근거: 2026-12-22 공개 분야 실습 빈틈 채우기(리드 배정 1415·1416). 뒤에 둘 세트는 250(docker run 옵션 모음 2/2: --network·--volumes-from·--cpus 등 퀴즈, display_order 103).
# 비교한 세트(로컬 DB 의 도커 분야 실습 제목 450개 전부, 단원 32 는 문제 설명까지): 단원 32 실습 743·488·1055·1100·1101·1102·1114·1135·1140·1146·1263·1284·1286,
#   퀴즈 191·249(update·재시작)·195·250(run 옵션), 340(--cpus·--memory 걸기·update), 554·1101(docker stats 로 CPU·메모리 큰 컨테이너), 1135(--cpus 1 인데 nproc 이 그대로 → cpuset),
#   1120(too many open files 를 ulimit 로 고치기, compose), 488(--ulimit·--network container:·--volumes-from), 1055(--network·--pid container: 로 디버그 컨테이너), 349·1102(--add-host 고정 IP),
#   533·519·748·1274(네트워크 단원), 1284(호스트 PID → 컨테이너), 1286(IP → 컨테이너).
#   겹치지 않게: (1) docker stats 의 CPU% 로는 안 보이는 CFS 스로틀을 cpu.stat 의 nr_throttled 로 찾고 update 로 풀기 — 554·1101 은 사용량이 큰 것 찾기, 340·743 은 한도 걸기·바꾸기,
#   (2) --ipc shareable 컨테이너의 /dev/shm 을 --ipc container: 로 함께 쓰게 다시 만들기 — 단원 1055 의 빈칸 오답 보기에만 있었고 실습 없음,
#   (3) 한 컨테이너 안에서 CPU 를 붙잡는 백업 프로세스만 docker top 의 호스트 PID 로 renice(재시작 없이) — 1284 는 호스트 PID 로 컨테이너 찾기, 1101·554 는 stats, 340·743 은 컨테이너 단위 한도,
#       (처음 고른 host.docker.internal:host-gateway 는 같은 회차 형제 세트 1420:1 과 349 가 다뤄서 뺐다)
#   (4) 지우기 전에 gateway 와 네트워크 네임스페이스를 함께 쓰는 컨테이너를 모두 찾기(연쇄 공유는 NetworkMode 에 중간 컨테이너 ID 로만 보임, ns inode 로 확인) — 488·1055 는 공유해서 띄우기,
#   (5) 열린 파일이 한도에 가까운 컨테이너를 /proc/PID/fd 와 limits 로 찾기(docker stats 에 안 보임) — 1120 은 이미 터진 오류를 ulimit 로 고치기.
#   검토했지만 뺀 것: --cpuset-cpus(1135), 메모리 한도 근접(1101·1284 와 같은 도구), nsenter 로 셸 없는 컨테이너 들여다보기(1055:2 와 같은 상황), tmpfs 파일을 /proc/PID/root 로 읽기(1140 과 같은 상황).
# 샌드박스 docker(dind, docker 29.x, busybox 셸, alpine:3.19 만 씀). 2026-12-22 클라우드 dind(cgroup v1 호스트)에서 확인: --cpus 0.1 컨테이너는 nr_throttled 가 거의 매 주기 늘고
#   CPU% 는 제한 없는 컨테이너보다 낮다, --ipc container:X 는 X 가 shareable 일 때 /dev/shm 이 보인다, NetworkMode 는 이름으로 줘도 container:<전체 ID> 로 저장되고 연쇄(container:중간)는
#   중간 컨테이너 ID 로 남는다, docker top -o pid,nice,args 가 호스트 PID·nice 를 보이고 dind 호스트의 renice 로 바꿀 수 있다, dind 호스트에서 /proc/<PID>/fd 와 limits 를 읽을 수 있다.
#   cgroup v2 운영 호스트에서는 cpu.stat 경로만 다르다(/sys/fs/cgroup/cpu.stat, 미검증). 정답 값은 /var/tmp/.lab1416 에 둔다(학습자가 root 라 읽을 수 있지만 위협 모델 안).

def put(path, text):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"

PRE = ("docker rm -f -v $(docker ps -aq) >/dev/null 2>&1; docker rmi -f reader-app >/dev/null 2>&1; docker network rm appnet >/dev/null 2>&1; "
       "rm -rf /tmp/work /var/tmp/.lab1416 /tmp/*.txt; mkdir -p /tmp/work /var/tmp/.lab1416; "
       "docker image inspect alpine:3.19 >/dev/null 2>&1 || docker pull -q alpine:3.19 >/dev/null 2>&1; true\n")

def setup(body):
    return PRE + put('/tmp/work/.s.sh', 'set -e\ncd /tmp/work\numask 022\nL=/var/tmp/.lab1416\n' + body) + ' && sh /tmp/work/.s.sh; rc=$?; rm -f /tmp/work/.s.sh; exit $rc'

# 컨테이너 안의 cpu.stat (cgroup v2 / v1)
CPUSTAT = "cat /sys/fs/cgroup/cpu.stat 2>/dev/null || cat /sys/fs/cgroup/cpu/cpu.stat"

# 1: 세 컨테이너. 하나는 CPU 0.1 로 묶여 스로틀되고, 하나는 제한 없이 더 많이 쓴다
S1 = setup(r'''set -- $(printf 'encoder\nthumbnail\nindexer\n' | shuf)
hot=$1; busy=$2; calm=$3
W='while :; do i=0; while [ $i -lt 10000 ]; do i=$((i+1)); done; sleep 0.05; done'
docker run -d --name $hot --cpus 0.1 alpine:3.19 sh -c "$W" >/dev/null
docker run -d --name $busy alpine:3.19 sh -c "$W" >/dev/null
docker run -d --name $calm --cpus 0.05 alpine:3.19 sh -c 'while :; do sleep 1; done' >/dev/null
echo $hot > $L/hot
docker inspect -f '{{.Id}}' $hot > $L/id
for c in $busy $calm; do echo "$c $(docker inspect -f '{{.HostConfig.NanoCpus}}' $c)"; done > $L/others
sleep 3
''')

# 2: producer 는 공유 메모리(/dev/shm)에 프레임을 쓰고, reader 는 자기 /dev/shm 만 봐서 기다리기만 한다
S2 = setup(r'''tok=$(tr -dc a-z0-9 </dev/urandom | head -c 12)
mkdir -p r && printf '%s\n' 'FROM alpine:3.19' 'CMD ["sh", "-c", "while :; do if [ -f /dev/shm/frames ]; then echo \"got $(cat /dev/shm/frames)\"; else echo \"waiting for /dev/shm/frames\"; fi; sleep 1; done"]' > r/Dockerfile
docker build -q -t reader-app r >/dev/null; rm -rf r
docker run -d --name producer --ipc shareable alpine:3.19 sh -c "echo frame-$tok > /dev/shm/frames; exec sleep infinity" >/dev/null
docker run -d --name reader reader-app >/dev/null
echo "got frame-$tok" > $L/got
docker inspect -f '{{.Id}}' producer > $L/pid
sleep 1
''')

# 3: shop 컨테이너 안에서 웹(serve.sh)과 백업(backup.sh)이 함께 돈다. 백업이 CPU 를 오래 쓴다
S3 = setup(r'''mkdir -p a
printf '%s\n' 'sh /app/serve.sh &' 'sh /app/backup.sh &' 'wait' > a/run.sh
printf '%s\n' 'while :; do echo "$(date +%s) served"; sleep 1; done' > a/serve.sh
printf '%s\n' 'n=0; while :; do i=0; while [ $i -lt 10000 ]; do i=$((i+1)); done; n=$((n+1)); sleep 0.05; done' > a/backup.sh
docker create --name shop alpine:3.19 sh /app/run.sh >/dev/null
docker cp a/. shop:/app/ >/dev/null; rm -rf a
docker start shop >/dev/null; sleep 1
# run.sh 는 컨테이너의 첫 프로세스다. serve.sh 의 $(date) 처럼 잠깐 갈라진 같은 이름의 셸을 피하려고 부모가 run.sh 인 것만 고르고, 하나씩 나올 때까지 다시 본다
docker inspect -f '{{.State.Pid}}' shop > $L/rn; r=$(cat $L/rn)
for i in 1 2 3 4 5 6 7 8 9 10; do
  docker top shop -o pid,ppid,args > top.txt
  awk -v r=$r '$2==r && $NF=="/app/backup.sh"{print $1}' top.txt > $L/bk
  awk -v r=$r '$2==r && $NF=="/app/serve.sh"{print $1}' top.txt > $L/sv
  [ "$(wc -w < $L/bk)" = 1 ] && [ "$(wc -w < $L/sv)" = 1 ] && break; sleep 0.5
done
rm -f top.txt
[ "$(wc -w < $L/bk)" = 1 ] && [ "$(wc -w < $L/sv)" = 1 ]
docker inspect -f '{{.Id}}' shop > $L/id
''')

# 4: gateway 와 네트워크 네임스페이스를 함께 쓰는 컨테이너(직접·연쇄)와 비슷해 보이는 것들
S4 = setup(r'''set -- $(printf 'metrics\ntls-proxy\nauth\naudit\ncache\nworker\n' | shuf)
docker network create appnet >/dev/null
docker run -d --name gateway --network appnet alpine:3.19 sleep infinity >/dev/null
docker run -d --name $1 --network container:gateway alpine:3.19 sleep infinity >/dev/null
docker run -d --name $2 --network container:$1 alpine:3.19 sleep infinity >/dev/null
docker run -d --name $3 --pid container:gateway alpine:3.19 sleep infinity >/dev/null
docker run -d --name $4 --network appnet alpine:3.19 sleep infinity >/dev/null
if [ $(( $(od -An -N1 -tu1 /dev/urandom) % 2 )) = 0 ]; then
  docker run -d --name $5 --network container:$(docker inspect -f '{{.Id}}' gateway | cut -c1-12) alpine:3.19 sleep infinity >/dev/null; printf '%s\n' $1 $2 $5 | sort > $L/ans
else
  docker run -d --name $5 --ipc shareable alpine:3.19 sleep infinity >/dev/null; printf '%s\n' $1 $2 | sort > $L/ans
fi
docker run -d --name $6 alpine:3.19 sleep infinity >/dev/null
''')

# 5: 세 컨테이너 모두 nofile 한도가 다르게 걸려 있다. 하나는 한도 가까이 파일을 열었고, 다른 하나는 열린 수는 더 많지만 한도가 넉넉하다
S5 = setup(r'''set -- $(printf 'ingest\nsearch\nnotifier\n' | shuf)
# leak: 한도 중간(480~539), 여유 약 22 / many: 한도 가장 낮음(100~139), 거의 안 엶 / mid: 한도 4096, 열린 수 가장 많음(약 1000)
lim=$(( 480 + $(od -An -N1 -tu1 /dev/urandom) % 60 ))
low=$(( 100 + $(od -An -N1 -tu1 /dev/urandom) % 40 ))
printf '%s\n' 'mkdir -p /var/lib/app/seg' 'i=10' "while [ \$i -lt $((lim - 15)) ]; do eval \"exec \$i>/var/lib/app/seg/s\$i\"; i=\$((i+1)); done" 'while :; do sleep 5; done' > leak.sh
printf '%s\n' 'for i in 1 2 3 4 5 6 7 8; do sleep 3600 & done' 'while :; do sleep 5; done' > many.sh
printf '%s\n' 'i=10' 'while [ $i -lt 1010 ]; do eval "exec $i</etc/hostname"; i=$((i+1)); done' 'while :; do sleep 5; done' > mid.sh
docker create --name $1 --ulimit nofile=$lim:$lim alpine:3.19 sh /app/run.sh >/dev/null
docker create --name $2 --ulimit nofile=$low:$low alpine:3.19 sh /app/run.sh >/dev/null
docker create --name $3 --ulimit nofile=4096:4096 alpine:3.19 sh /app/run.sh >/dev/null
for p in "$1 leak" "$2 many" "$3 mid"; do set -- $p; mkdir -p a; cp $2.sh a/run.sh; docker cp a/. $1:/app/ >/dev/null; rm -rf a; docker start $1 >/dev/null; done
rm -f leak.sh many.sh mid.sh
for c in ingest search notifier; do [ "$(docker inspect -f '{{.HostConfig.Ulimits}}' $c)" = "[nofile=$lim:$lim]" ] && echo "$c $lim" > $L/ans; done
[ -s $L/ans ]
sleep 2
''')

b = SetBuilder(1416, '컨테이너가 나눠 쓰는 것 다루기: 숨은 CPU 스로틀 풀기, 공유 메모리 함께 쓰기, 백업 프로세스만 뒤로 미루기, 네트워크 공간을 함께 쓰는 컨테이너 찾기, 파일 한도에 가까운 컨테이너',
               '컨테이너가 호스트와 다른 컨테이너와 나눠 쓰는 자원과 공간을 직접 다룹니다. CPU 사용률로는 안 보이는 스로틀을 cgroup 통계로 찾아 한도를 풀고, '
               '공유 메모리로 주고받는 두 컨테이너를 같은 IPC 공간에 두고, 한 컨테이너 안에서 CPU 를 붙잡는 프로세스만 우선순위를 낮추고, 지우기 전에 네트워크 공간을 함께 쓰는 컨테이너를 모두 찾고, '
               '열린 파일이 한도에 가까운 컨테이너를 호스트의 /proc 으로 찾습니다.',
               'docker', '도커', 32, 103, '🧩',
               [{"title": "docker container run (--ipc, --network, --ulimit)", "url": "https://docs.docker.com/reference/cli/docker/container/run/"},
                {"title": "docker container update", "url": "https://docs.docker.com/reference/cli/docker/container/update/"},
                {"title": "docker container top", "url": "https://docs.docker.com/reference/cli/docker/container/top/"},
                {"title": "컨테이너 자원 제한(CPU)", "url": "https://docs.docker.com/engine/containers/resource_constraints/"},
                {"title": "커널 문서: CFS 대역폭 제어", "url": "https://docs.kernel.org/scheduler/sched-bwc.html"},
                {"title": "proc(5) — /proc/PID/fd, limits", "url": "https://man7.org/linux/man-pages/man5/proc.5.html"}], 1416)
b.use_case = '느린데 CPU 는 한가해 보이는 컨테이너, 공유 메모리로 붙는 앱, 한 컨테이너 안에서 다투는 프로세스, 지우기 전 의존 확인, 파일 한도 경보를 다룰 때 써요.'

# 1
b.nt('CPU 사용률로는 안 보이는 스로틀 찾아 풀기',
     '`encoder`, `thumbnail`, `indexer` 세 컨테이너 중 하나가 "느리다"는 신고가 왔습니다. 그런데 `docker stats` 로 보면 CPU 사용률이 가장 높은 것은 그 컨테이너가 아닙니다. '
     '느린 컨테이너는 CPU 한도에 걸려 **스로틀**(한도를 다 써서 다음 주기까지 멈춤)되고 있습니다.\n\n'
     '1. 스로틀되고 있는 컨테이너 이름을 `/tmp/throttled.txt` 에 쓰세요.\n'
     '2. 그 컨테이너를 **다시 만들지 말고** CPU 한도를 1 CPU 이상으로 올려 더는 스로틀되지 않게 하세요. 다른 두 컨테이너는 그대로 둡니다.',
     '컨테이너 안 `/sys/fs/cgroup` 아래의 `cpu.stat` 에 있는 `nr_throttled`(스로틀된 주기 수)를 시간을 두고 보세요. 돌고 있는 컨테이너의 한도는 `docker update` 로 바꿉니다.',
     "docker stats --no-stream --format '{{.Name}} {{.CPUPerc}}'\n"
     "for c in encoder thumbnail indexer; do echo \"$c $(docker exec $c sh -c '" + CPUSTAT + "' | grep nr_throttled)\"; done\n"
     "sleep 3\n"
     "for c in encoder thumbnail indexer; do echo \"$c $(docker exec $c sh -c '" + CPUSTAT + "' | grep nr_throttled)\"; done\n"
     "c=$(for c in encoder thumbnail indexer; do echo \"$(docker exec $c sh -c '" + CPUSTAT + "' | awk '$1==\"nr_throttled\"{print $2}') $c\"; done | sort -n | tail -1 | cut -d' ' -f2)\n"
     "echo $c > /tmp/throttled.txt\n"
     "docker inspect -f '{{.HostConfig.NanoCpus}}' $c\n"
     "docker update --cpus 1 $c\n"
     "sleep 3; docker exec $c sh -c '" + CPUSTAT + "' | grep nr_throttled\n\n"
     "# CPU% 는 한도 안에서 쓴 양이라 0.1 CPU 컨테이너는 10% 언저리에서 멈춘다. 일을 몰아서 하는 앱은 평균은 낮아도 주기(기본 100ms)마다 한도를 다 써 멈춘다.\n"
     "# 다시 만들 필요 없이 docker update 로 한도를 바꿀 수 있다. docker update --cpus 0 은 한도를 없애지 않는다(값이 그대로 남는다, dind 에서 확인).\n"
     "# 한도를 아예 없애려면 docker update --cpu-quota -1 이다",
     S1,
     [chk('스로틀되던 컨테이너를 골랐다', '[ "$(tr -d "[:space:]" < /tmp/throttled.txt 2>/dev/null)" = "$(cat /var/tmp/.lab1416/hot)" ]'),
      chk('같은 컨테이너가 멈추지 않고 돌며 더는 스로틀되지 않는다',
          'c=$(cat /var/tmp/.lab1416/hot); [ "$(docker inspect -f "{{.Id}} {{.State.Running}} {{.State.Paused}}" $c 2>/dev/null)" = "$(cat /var/tmp/.lab1416/id) true false" ] && '
          'a=$(docker exec $c sh -c "' + CPUSTAT + '" | awk \'$1=="nr_throttled"{print $2}\') && sleep 3 && '
          'z=$(docker exec $c sh -c "' + CPUSTAT + '" | awk \'$1=="nr_throttled"{print $2}\') && [ -n "$a" ] && [ "$a" = "$z" ]'),
      chk('그 컨테이너의 CPU 한도가 1 CPU 이상이거나 없다',
          'c=$(cat /var/tmp/.lab1416/hot); set -- $(docker inspect -f "{{.HostConfig.NanoCpus}} {{.HostConfig.CpuQuota}}" $c 2>/dev/null) && '
          '{ [ "$1" -ge 1000000000 ] || [ "$2" -lt 0 ] || { [ "$1" = 0 ] && [ "$2" -le 0 ]; }; } && '
          'docker exec $c sh -c \'if [ -f /sys/fs/cgroup/cpu.max ]; then read q p < /sys/fs/cgroup/cpu.max; else read q < /sys/fs/cgroup/cpu/cpu.cfs_quota_us; read p < /sys/fs/cgroup/cpu/cpu.cfs_period_us; fi; [ $q = max ] || [ $q -lt 0 ] || [ $q -ge $p ]\''),
      chk('다른 두 컨테이너의 CPU 한도는 처음 그대로다',
          'while read c n; do [ "$(docker inspect -f "{{.HostConfig.NanoCpus}} {{.State.Running}}" $c 2>/dev/null)" = "$n true" ] || exit 1; done < /var/tmp/.lab1416/others')])

# 2
b.nt('공유 메모리로 주고받는 두 컨테이너를 같은 IPC 공간에 두기',
     '`producer` 는 공유 메모리(`/dev/shm/frames`)에 프레임을 쓰고, `reader` 는 그 공유 메모리를 읽는 앱입니다(이미지 `reader-app`). 그런데 `docker logs reader` 에는 `waiting for /dev/shm/frames` 만 찍힙니다. '
     '컨테이너마다 IPC 공간(공유 메모리 포함)이 따로라서 `reader` 의 `/dev/shm` 은 비어 있습니다. `producer` 는 다른 컨테이너가 IPC 공간을 함께 쓸 수 있게(`shareable`) 떠 있습니다.\n\n'
     '`producer` 는 건드리지 말고, `reader` 를 같은 이름·같은 이미지로 **다시 만들어** `producer` 의 IPC 공간을 함께 쓰게 하세요. `reader` 의 로그에 `got frame-...` 이 찍혀야 합니다.',
     '두 컨테이너의 `HostConfig.IpcMode` 를 비교해 보세요. IPC 모드는 컨테이너를 만들 때 `docker run --ipc` 로 정합니다. 파일을 복사해 넣는 것으로는 안 됩니다(채점은 IPC 모드도 봅니다).',
     "docker logs --tail 2 reader\n"
     "docker inspect -f '{{.Name}} {{.HostConfig.IpcMode}}' producer reader\n"
     "docker rm -f reader\n"
     "docker run -d --name reader --ipc container:producer reader-app\n"
     "sleep 2; docker logs --tail 2 reader\n\n"
     "# 대상 컨테이너가 private 이면 함께 쓸 수 없다(shareable 이어야 한다). --ipc host 는 호스트의 공유 메모리를 통째로 열어 주므로 쓰지 않는다",
     S2,
     [chk('producer 는 처음 그대로다', '[ "$(docker inspect -f "{{.Id}} {{.State.Running}}" producer 2>/dev/null)" = "$(cat /var/tmp/.lab1416/pid) true" ]'),
      chk('reader 가 reader-app 이미지로 돌며 producer 의 IPC 공간을 함께 쓴다',
          'set -- $(docker inspect -f "{{.Config.Image}} {{.State.Running}} {{.HostConfig.IpcMode}}" reader 2>/dev/null) && { [ "$1" = reader-app ] || [ "$1" = reader-app:latest ]; } && [ "$2 $3" = "true container:$(cat /var/tmp/.lab1416/pid)" ]'),
      chk('reader 가 공유 메모리의 프레임을 읽었다', 'for i in 1 2 3 4 5; do docker logs --tail 3 reader 2>&1 | grep -qxF "$(cat /var/tmp/.lab1416/got)" && exit 0; sleep 1; done; exit 1')])

# 3
b.nt('같은 컨테이너 안에서 백업 프로세스만 뒤로 미루기',
     '`shop` 컨테이너 안에서는 웹 응답을 맡은 `serve.sh` 와 밤새 도는 `backup.sh` 가 함께 돕니다. 백업이 CPU 를 오래 붙잡아 웹 응답이 밀린다는 신고가 왔습니다.\n\n'
     '컨테이너를 **재시작하거나 다시 만들지 말고**, 백업도 **멈추지 말고**, `backup.sh` 프로세스 하나만 CPU 우선순위를 가장 낮게(nice 값 `19`) 바꾸세요. '
     '`serve.sh` 와 나머지 프로세스의 nice 값은 그대로(`0`) 둡니다.',
     '`docker top` 은 컨테이너 안 프로세스를 호스트 PID 로 보여 주고, `-o` 로 nice 칸도 고를 수 있습니다. 실행 중인 프로세스의 우선순위는 `renice` 로 바꿉니다. 부모 프로세스(run.sh)만 바꾸면 이미 떠 있는 자식에는 적용되지 않습니다.',
     "docker top shop -o pid,nice,args\n"
     "p=$(docker top shop -o pid,args | awk '$NF==\"/app/backup.sh\"{print $1}')\n"
     "renice -n 19 -p $p\n"
     "docker top shop -o pid,nice,args\n\n"
     "# 컨테이너 안에서 하려면: docker exec shop renice -n 19 -p <컨테이너 안 PID>. 값을 높이는(우선순위를 낮추는) 것은 권한이 없어도 된다.\n"
     "# 앞으로 띄울 백업부터 낮추려면 스크립트에서 nice -n 19 sh /app/backup.sh 로 띄운다. 컨테이너 전체를 낮추려면 --cpu-shares 같은 cgroup 쪽 설정을 쓴다",
     S3,
     [chk('같은 shop 컨테이너의 같은 백업 프로세스가 계속 돈다',
          '[ "$(docker inspect -f "{{.Id}} {{.State.Running}} {{.RestartCount}}" shop 2>/dev/null)" = "$(cat /var/tmp/.lab1416/id) true 0" ] && p=$(cat /var/tmp/.lab1416/bk) && tr "\\0" " " < /proc/$p/cmdline | grep -q "/app/backup.sh"'),
      chk('백업 프로세스의 nice 값이 19 다', '[ "$(awk "{print \\$19}" /proc/$(cat /var/tmp/.lab1416/bk)/stat 2>/dev/null)" = 19 ]'),
      chk('serve.sh 와 run.sh 는 우선순위가 그대로다',
          'for f in sv rn; do p=$(cat /var/tmp/.lab1416/$f); [ "$(awk "{print \\$19}" /proc/$p/stat 2>/dev/null)" = 0 ] || exit 1; done')])

# 4
b.nt('지우기 전에 같은 네트워크 공간을 쓰는 컨테이너 모두 찾기',
     '`gateway` 컨테이너를 정리하려 합니다. `gateway` 와 **네트워크 네임스페이스를 함께 쓰는**(`--network container:...` 로 붙은) 컨테이너가 있으면, `gateway` 를 지우는 순간 그 컨테이너들은 네트워크를 잃습니다.\n\n'
     '`gateway` 와 같은 네트워크 네임스페이스를 쓰는 **다른** 컨테이너의 이름을 모두, 한 줄에 하나씩 `/tmp/sharers.txt` 에 쓰세요. '
     '같은 도커 네트워크(`appnet`)에 붙어 있을 뿐인 컨테이너나, 프로세스·IPC 공간만 함께 쓰는 컨테이너는 넣지 않습니다. 아무것도 지우지 마세요.',
     '`docker inspect -f \'{{.Name}} {{.HostConfig.NetworkMode}}\' $(docker ps -q)` 를 보세요. `container:` 뒤에는 이름이 아니라 컨테이너 ID 가 적히고, 다른 컨테이너를 거쳐 붙은 경우도 있습니다. '
     '확실히 하려면 호스트에서 각 컨테이너의 PID(`{{.State.Pid}}`)로 `readlink /proc/PID/ns/net` 을 비교하세요. 같은 값이면 같은 네트워크 네임스페이스입니다.',
     "docker inspect -f '{{.Name}} {{.Id}}' $(docker ps -q) | cut -c1-30\n"
     "docker inspect -f '{{.Name}} {{.HostConfig.NetworkMode}} {{.HostConfig.PidMode}}' $(docker ps -q)\n"
     "g=$(readlink /proc/$(docker inspect -f '{{.State.Pid}}' gateway)/ns/net)\n"
     "for c in $(docker ps --format '{{.Names}}'); do [ $c = gateway ] && continue; [ \"$(readlink /proc/$(docker inspect -f '{{.State.Pid}}' $c)/ns/net)\" = \"$g\" ] && echo $c; done > /tmp/sharers.txt\n"
     "cat /tmp/sharers.txt\n\n"
     "# A 가 container:gateway 이고 B 가 container:A 이면 B 의 NetworkMode 에는 A 의 ID 만 보이지만 B 도 gateway 의 네트워크를 쓴다.\n"
     "# appnet 에만 붙은 컨테이너는 자기 네트워크 공간이 따로 있어 gateway 를 지워도 영향이 없다",
     S4,
     [chk('/tmp/sharers.txt 의 이름이 정확히 그 컨테이너들이다', '[ "$(grep -v "^[[:space:]]*$" /tmp/sharers.txt 2>/dev/null | tr -d " \\t" | sed "s#^/##" | sort -u)" = "$(cat /var/tmp/.lab1416/ans)" ]'),
      chk('gateway 와 다른 컨테이너를 지우지 않았다', '[ "$(docker ps -q | wc -l)" = 7 ] && [ "$(docker inspect -f "{{.State.Running}}" gateway)" = true ]')])

# 5
b.nt('열린 파일이 한도에 가까운 컨테이너 찾기',
     '`too many open files` 장애가 나기 전에 미리 찾으려 합니다. `ingest`, `search`, `notifier` 세 컨테이너는 열 수 있는 파일 수 한도(nofile)가 서로 다르게 걸려 있습니다. '
     '`docker stats` 에는 열린 파일 수가 나오지 않습니다.\n\n'
     '열린 파일 수가 자기 한도(soft)에 **가장 가까운**(남은 여유가 가장 적은) 컨테이너를 찾아, `이름 한도` 모양 한 줄로 `/tmp/fd.txt` 에 쓰세요(예: `api 1024`). 컨테이너는 그대로 둡니다.',
     '터미널이 도커 호스트라서 컨테이너 프로세스도 호스트의 `/proc` 에 보입니다. 프로세스마다 `/proc/PID/fd`(열린 파일)와 `/proc/PID/limits`(한도)를 보세요. 한도는 프로세스마다 따로 적용됩니다.',
     "for c in ingest search notifier; do for p in $(docker top $c -o pid | tail -n +2); do\n"
     "  echo \"$c pid=$p open=$(ls /proc/$p/fd | wc -l) limit=$(awk '/Max open files/{print $4}' /proc/$p/limits)\"; done; done\n"
     "# 여유(limit - open)가 가장 작은 줄의 컨테이너를 고른다\n"
     "for c in ingest search notifier; do for p in $(docker top $c -o pid | tail -n +2); do\n"
     "  l=$(awk '/Max open files/{print $4}' /proc/$p/limits); echo \"$(( l - $(ls /proc/$p/fd | wc -l) )) $c $l\"; done; done | sort -n | head -1 | cut -d' ' -f2- > /tmp/fd.txt\n"
     "cat /tmp/fd.txt\n\n"
     "# 열린 수가 가장 많은 것도, 한도가 가장 낮은 것도 아니라 한도 대비 여유로 본다. 한도는 docker inspect -f '{{.HostConfig.Ulimits}}' 로도 보이지만, 실제 프로세스에 적용된 값은 /proc/PID/limits 가 정확하다",
     S5,
     [chk('/tmp/fd.txt 가 한도에 가장 가까운 컨테이너와 그 한도다', '[ "$(tr -s " \\t" " " < /tmp/fd.txt 2>/dev/null | sed "s/^ //; s/ $//")" = "$(cat /var/tmp/.lab1416/ans)" ]'),
      chk('세 컨테이너가 그대로 돈다', 'for c in ingest search notifier; do [ "$(docker inspect -f "{{.State.Running}} {{.RestartCount}}" $c 2>/dev/null)" = "true 0" ] || exit 1; done')])

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    1: '''# 사용률만 보면 encoder 가 가장 높다
docker stats --no-stream

# 스로틀 횟수(nr_throttled)를 컨테이너마다 본다. 몇 초 뒤 한 번 더 봐서 가장 크게 느는 것이 답이다
for c in encoder thumbnail indexer; do echo $c; docker exec $c grep nr_throttled /sys/fs/cgroup/cpu.stat; done
sleep 3
for c in encoder thumbnail indexer; do echo $c; docker exec $c grep nr_throttled /sys/fs/cgroup/cpu.stat; done

''' + EX + '''# 이름을 적고 한도를 1 CPU 로 올린다
echo indexer > /tmp/throttled.txt
docker update --cpus 1 indexer
sleep 3

# 이제 숫자가 더 늘지 않는다
docker exec indexer grep nr_throttled /sys/fs/cgroup/cpu.stat

# CPU 사용률은 한도 안에서 쓴 양이라 낮게 보일 수 있다. 숫자가 조금 있어도 거의 늘지 않는 컨테이너는 가끔 한도에 닿을 뿐이다. 파일이 없다고 나오는 호스트(cgroup v1)에서는 /sys/fs/cgroup/cpu/cpu.stat 을 본다''',
    3: '''# 호스트에서 보이는 PID 와 nice 값(NI)을 본다
docker top shop -o pid,nice,args

''' + EX + '''# backup.sh 줄의 PID 하나만 우선순위를 가장 낮게 바꾼다
renice -n 19 -p 583
docker top shop -o pid,nice,args

# 컨테이너 안에서 하려면: docker exec shop renice -n 19 -p <컨테이너 안 PID>. 값을 높이는(우선순위를 낮추는) 것은 권한이 없어도 된다.
# 앞으로 띄울 백업부터 낮추려면 스크립트에서 nice -n 19 sh /app/backup.sh 로 띄운다. 컨테이너 전체를 낮추려면 --cpu-shares 같은 cgroup 쪽 설정을 쓴다''',
    5: '''# 컨테이너마다 프로세스의 호스트 PID 를 본다
docker top ingest -o pid,args
docker top search -o pid,args
docker top notifier -o pid,args

''' + EX + '''# PID 마다 열린 파일 수와 한도(Max open files 의 첫 숫자)를 견준다. ingest 부터
ls /proc/557/fd | wc -l
grep 'Max open files' /proc/557/limits

# search
ls /proc/714/fd | wc -l
grep 'Max open files' /proc/714/limits

# notifier
ls /proc/632/fd | wc -l
grep 'Max open files' /proc/632/limits

# 한도에서 열린 수를 뺀 여유가 가장 적은 컨테이너의 이름과 한도를 적는다
echo ingest 492 > /tmp/fd.txt

# 열린 수가 가장 많은 것도, 한도가 가장 낮은 것도 아니라 한도 대비 여유로 본다. 실제 프로세스에 적용된 값은 /proc/PID/limits 가 정확하다''',
})

if __name__ == '__main__':
    preview(b)
