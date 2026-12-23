import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1284: 도커 단원 32(컨테이너 다루기) 실습 10 — 1263 뒤에 둔다. 실습 4개(퀴즈 없음).
# 근거: 2026-12-15 Jiho "작업 계속 진행하자" / "병렬로 에이전트 돌려서 작업량을 늘려줘"(코디네이터 전달). 단원 32 는 실습 26.9%로 도커 단원 중 가장 낮다.
#   같은 시각에 다른 에이전트가 1286(같은 단원)을 쓴다. 이 세트는 컨테이너 수명주기·자원 쪽을 맡았다.
# 비교한 세트(new_sets·migrations·02_content_snapshot 을 명령과 한국어 표현으로 grep): 단원 32 전부(퀴즈 171·244·191·249·195·250·199·251·203·252,
#   실습 743·488·1055·1100·1101·1102·1114·1135·1140·1146·1263), 1120(compose 의 stop_signal·ulimits nofile·pids_limit·PIDS 칸), 498(--stop-signal·--stop-timeout),
#   231·554(재시작 횟수·events), 729·806·813(리눅스·k8s 에서 cgroup memory.events·cpu.stat 표본 읽기), 725(k8s cpu.stat).
#   맡은 목록에서 이미 있는 것: on-failure:N(1102), stop-signal/stop-timeout(498·1120·1100), update --cpus/--pids-limit 값 바꾸기(743·1100), OOMKilled 로 죽은 컨테이너(743),
#   wait(1101), --init·좀비(1101·488), ulimits nofile(488·1120), docker cp 주인(1263), rename·라벨(488·1100·1114). 그래서 같은 주제를 새 각도로만 다룬다:
#   (1) 컨테이너는 Up 인데 자식 작업만 OOM 으로 죽는다 — oom 이벤트와 실행 중 OOMKilled 로 가려내고, 시간 제한에 걸린 137 과 구분해 update(--memory 와 --memory-swap 같이)
#       — 743 은 이미 끝난 컨테이너의 OOMKilled 읽기, 메모리 이벤트(event=oom)를 쓰는 곳 없음,
#   (2) 프로세스 한도에 붙어 fork 가 실패하는 컨테이너를 docker stats PIDS 와 PidsLimit 으로 찾아 제자리에서 올리기 — 743 은 이름이 정해진 컨테이너의 값만 바꾸고,
#       1120 은 compose 로 한도를 거는 쪽,
#   (3) 재시작 정책이 정말 살리는지 시험: docker kill·stop·restart 는 RestartCount 를 올리지 않으니 호스트에서 State.Pid 를 SIGKILL — 정책 설정(1102)이나 반복 멈추기(1055)와 다름,
#   (4) 경보에 찍힌 호스트 PID 가 어느 컨테이너의 어느 프로세스(안쪽 PID)인지 찾아 그 프로세스만 끝내기 — 1135 는 State.Pid 로 environ 읽기뿐, NSpid·/proc/PID/cgroup 을 쓰는 도커 실습 없음.
# 샌드박스 docker(dind, docker 29.x, busybox 셸, alpine:3.19 만 씀). 2026-12-15 클라우드 dind(dt-b, cgroup v1)에서 확인:
#   -m 48m --memory-swap 48m 컨테이너에서 자식 서브셸이 70MB 를 잡으면 그 자식만 Killed(rc 137)되고 컨테이너는 Up, 그런데도 State.OOMKilled 가 true 가 되고
#   docker events 에 oom 이 남는다. 시간 제한으로 kill -9 된 작업도 로그는 똑같이 "Killed"·137 이고 OOMKilled 는 false.
#   docker update -m 256m 만 주면 "Memory limit should be smaller than already set memoryswap limit" 로 거절, --memory-swap 256m 를 같이 주면 되고 ID·StartedAt 은 그대로.
#   --pids-limit 에 닿으면 busybox sh 는 fork 실패로 셸이 끝나 버려서, 앱은 awk 의 system() 으로 만들었다(fork 가 실패해도 awk 는 살아 있음, 박자는 ping -i 2 줄).
#   한도에 닿은 뒤에도 이 dind 에서는 docker exec 가 됐다(그래서 "exec 도 안 된다" 고 쓰지 않는다). docker update --pids-limit 64 뒤 다음 작업이 바로 성공.
#   docker kill(신호 무관, USR1 도)은 수동 멈춤으로 쳐서 always·on-failure 여도 다시 뜨지 않는다. 컨테이너 안에서 kill -9 1·kill -SEGV 1 은 무시되고,
#   TERM 을 trap 해 0 으로 끝나는 앱은 on-failure 가 살리지 않는다. 호스트에서 kill -9 <State.Pid> 하면 RestartCount 1 로 다시 뜬다.
#   /proc/<호스트PID>/status 의 NSpid 둘째 값이 컨테이너 안 PID, /proc/<호스트PID>/cgroup 에 컨테이너 전체 ID 가 보인다(v1 경로 /docker/.../docker/<ID>).
#   운영 서버는 cgroup v2 라 cgroup 파일 이름이 다르다(미검증): 채점은 cgroup 파일을 읽지 않고 docker inspect·/proc 만 본다.
# 정답 값은 /tmp/work/.* 에 남긴다(학습자가 root 라 읽을 수 있지만 위협 모델 안이다).

def put(path, text):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"

PRE = ("docker rm -f -v $(docker ps -aq) >/dev/null 2>&1; "
       "rm -rf /tmp/work; rm -f /tmp/oom.txt /tmp/pids.txt /tmp/restart.txt /tmp/pidmap.txt /tmp/alert.txt; mkdir -p /tmp/work; "
       "docker image inspect alpine:3.19 >/dev/null 2>&1 || docker pull -q alpine:3.19 >/dev/null 2>&1; true\n")

def setup(body):
    return PRE + put('/tmp/work/.s.sh', 'set -e\ncd /tmp/work\numask 022\n' + body) + ' && sh /tmp/work/.s.sh; rc=$?; rm -f /tmp/work/.s.sh; exit $rc'

def rnd(v):
    return f"{v}=$(od -An -N4 -tu4 /dev/urandom | tr -d ' ')"

b = SetBuilder(1284, '도커 컨테이너 다루기 손연습 10: 살아 있는 컨테이너 안의 OOM, 프로세스 한도에 붙은 컨테이너, 재시작 정책이 정말 살리는지 시험, 호스트 PID 의 주인 찾기',
               '진짜 도커로 컨테이너의 자원과 수명주기를 다룹니다. 컨테이너는 살아 있는데 작업만 메모리 부족으로 죽는 곳을 찾아 한도를 올리고, '
               '프로세스 수 한도에 붙은 컨테이너를 찾아 제자리에서 풀고, 재시작 정책이 실제 장애에서 컨테이너를 살리는지 시험하고, '
               '경보에 찍힌 호스트 PID 가 어느 컨테이너의 어느 프로세스인지 찾아 그것만 끝냅니다.',
               'docker', '도커', 32, 0, '🧯',
               [{"title": "docker container update", "url": "https://docs.docker.com/reference/cli/docker/container/update/"},
                {"title": "Resource constraints", "url": "https://docs.docker.com/engine/containers/resource_constraints/"},
                {"title": "Start containers automatically (restart policies)", "url": "https://docs.docker.com/engine/containers/start-containers-automatically/"},
                {"title": "docker system events", "url": "https://docs.docker.com/reference/cli/docker/system/events/"}], 1284)
b.use_case = '컨테이너는 Up 인데 작업만 메모리 부족이나 fork 실패로 죽을 때, 재시작 정책이 진짜 장애에서 살리는지 시험할 때, 호스트 PID 하나가 어느 컨테이너 것인지 찾아야 할 때 직접 할 수 있어요.'

# 1 컨테이너는 살아 있는데 작업만 OOM
APP1_OOM = '''trap 'exit 0' TERM
echo "worker up"
while :; do
  ( x=$(head -c __SZ__000000 /dev/zero | tr '\\0' a); exit 0 )
  echo "job rc=$?"
  sleep 2
done'''
APP1_TO = '''trap 'exit 0' TERM
echo "worker up"
while :; do
  ( sh -c '( sleep 1; kill -9 $$ ) & exec sleep 30' )
  echo "job rc=$?"
  sleep 2
done'''
APP1_OK = '''trap 'exit 0' TERM
echo "worker up"
while :; do
  ( x=$(head -c 2000000 /dev/zero | tr '\\0' a); exit 0 )
  echo "job rc=$?"
  sleep 2
done'''
S1 = setup(rnd('R') + r'''
SZ=$(( R % 31 + 70 ))
if [ $(( R / 7 % 2 )) -eq 0 ]; then OOM=thumb; TO=resize; else OOM=resize; TO=thumb; fi
echo $OOM > /tmp/work/.ans1
''' + put('/tmp/work/.oom', APP1_OOM) + '\n' + put('/tmp/work/.to', APP1_TO) + '\n' + put('/tmp/work/.ok', APP1_OK) + r'''
sed -i "s/__SZ__/$SZ/" /tmp/work/.oom
docker run -d --name $OOM -m 48m --memory-swap 48m alpine:3.19 sh -c "$(cat /tmp/work/.oom)" >/dev/null
docker run -d --name $TO -m 48m --memory-swap 48m alpine:3.19 sh -c "$(cat /tmp/work/.to)" >/dev/null
docker run -d --name notify -m 64m alpine:3.19 sh -c "$(cat /tmp/work/.ok)" >/dev/null
rm -f /tmp/work/.oom /tmp/work/.to /tmp/work/.ok
for c in thumb resize notify; do docker inspect -f '{{.Name}} {{.Id}} {{.State.StartedAt}} {{.HostConfig.Memory}} {{.HostConfig.MemorySwap}}' $c; done > /tmp/work/.base1
i=0; until [ "$(docker logs $OOM 2>&1 | grep -c '^job rc=137')" -ge 1 ] && [ "$(docker logs $TO 2>&1 | grep -c '^job rc=137')" -ge 1 ]; do i=$((i+1)); [ $i -lt 60 ]; sleep 0.25; done''')

b.nt('컨테이너는 Up 인데 작업만 메모리 부족으로 죽는 곳',
     '작업 컨테이너 세 개(`thumb`, `resize`, `notify`)가 모두 `Up` 입니다. 각 컨테이너는 2초마다 작업을 하나씩 돌리고 결과를 `job rc=숫자` 로 로그에 남깁니다. '
     '그런데 `thumb` 과 `resize` 의 작업이 계속 `Killed` / `job rc=137` 로 끝납니다. 하나는 **메모리 한도** 때문에 커널이 죽이고 있고, '
     '다른 하나는 작업 시간 제한 때문에 앱 스스로 `kill -9` 하고 있습니다. 로그와 종료 코드는 똑같습니다.\n\n'
     '1. 메모리 한도 때문에 작업이 죽는 컨테이너 이름을 `/tmp/oom.txt` 첫 줄에 쓰세요.\n'
     '2. 그 컨테이너의 메모리 한도를 **256MiB** 로 올리세요. 스왑은 지금처럼 쓰지 않게 해야 합니다(스왑을 포함한 한도도 256MiB).\n'
     '- 그 컨테이너를 다시 만들거나 재시작하지 마세요. 작업이 다음 차례부터 `job rc=0` 으로 끝나야 합니다.\n'
     '- 나머지 두 컨테이너의 메모리 설정은 그대로 두세요.',
     '컨테이너가 Up 이어도 그 안의 **자식 프로세스**가 메모리 한도에 걸리면 커널은 그 프로세스만 죽일 수 있습니다. '
     '도커는 이런 일을 이벤트로 남깁니다: `docker events --since 10m --until "$(date +%s)" --filter event=oom`. 이름으로 거르면 예전에 지운 같은 이름 컨테이너의 사건도 섞이니 컨테이너 ID 로 거르세요. '
     '`docker inspect -f \'{{.State.OOMKilled}}\'` 도 비교해 보세요(보통 컨테이너가 살아 있어도 바뀝니다. 환경에 따라 다를 수 있습니다). '
     '컨테이너 안 cgroup 의 메모리 기록(v2 는 `/sys/fs/cgroup/memory.events`, v1 은 `/sys/fs/cgroup/memory/memory.oom_control`)의 `oom_kill` 도 같은 것을 셉니다. '
     '한도는 `docker update` 로 실행 중에 바꿀 수 있는데, 스왑까지 묶어 둔 컨테이너는 메모리 한도만 올리면 거절됩니다. 오류 문장을 읽어 보세요.',
     "docker ps; docker logs --tail 4 thumb; docker logs --tail 4 resize            # 둘 다 Killed / job rc=137\n"
     "for c in thumb resize notify; do\n"
     "  id=$(docker inspect -f '{{.Id}}' $c)                # 이름으로 거르면 지운 같은 이름 컨테이너의 사건도 잡힌다\n"
     "  n=$(docker events --since 10m --until \"$(date +%s)\" --filter container=$id --filter event=oom --format x | wc -l)\n"
     "  echo \"$c oom_events=$n $(docker inspect -f 'oomkilled={{.State.OOMKilled}} mem={{.HostConfig.Memory}} swap={{.HostConfig.MemorySwap}}' $c)\"\n"
     "  [ $n -gt 0 ] && echo $c > /tmp/oom.txt\n"
     "done\n"
     "c=$(cat /tmp/oom.txt)\n"
     "docker update -m 256m $c                       # 거절: memoryswap 한도(48m)보다 클 수 없다\n"
     "docker update -m 256m --memory-swap 256m $c\n"
     "sleep 5; docker logs --tail 2 $c                # job rc=0\n\n"
     "# 작업 프로세스만 죽었으니 컨테이너는 Up 이고 종료 코드도 없다. 로그의 137 은 SIGKILL 이라는 뜻일 뿐, 누가 보냈는지는 알려 주지 않는다\n"
     "# --memory-swap 을 --memory 와 같게 두면 스왑을 쓰지 않는다. 메모리만 올리면 '스왑 포함 한도 < 메모리 한도' 가 되어 거절된다\n"
     "# docker update 는 컨테이너를 다시 만들지 않는다. ID·StartedAt 이 그대로다",
     S1,
     [chk('/tmp/oom.txt 첫 줄이 메모리 한도로 작업이 죽던 컨테이너다',
          '[ "$(sed -n 1p /tmp/oom.txt 2>/dev/null | tr -d " \\r")" = "$(cat /tmp/work/.ans1)" ]'),
      chk('그 컨테이너는 다시 만들거나 재시작하지 않은 채 메모리 256MiB, 스왑 포함 256MiB 다',
          'c=$(cat /tmp/work/.ans1); set -- $(grep "^/$c " /tmp/work/.base1); '
          '[ "$(docker inspect -f "{{.Id}} {{.State.StartedAt}} {{.State.Running}} {{.HostConfig.Memory}} {{.HostConfig.MemorySwap}}" $c 2>/dev/null)" = "$2 $3 true 268435456 268435456" ]'),
      chk('그 컨테이너의 작업이 이제 rc=0 으로 끝난다',
          'c=$(cat /tmp/work/.ans1); i=0; until docker logs --tail 3 $c 2>&1 | grep -qx "job rc=0"; do i=$((i+1)); [ $i -gt 40 ] && exit 1; sleep 0.25; done'),
      chk('나머지 두 컨테이너는 같은 컨테이너로 돌고 메모리 설정이 그대로다',
          'a=$(cat /tmp/work/.ans1); for c in thumb resize notify; do [ $c = $a ] && continue; '
          '[ "$(docker inspect -f "{{.Name}} {{.Id}} {{.State.StartedAt}} {{.HostConfig.Memory}} {{.HostConfig.MemorySwap}}" $c 2>/dev/null)" = "$(grep "^/$c " /tmp/work/.base1)" ] || exit 1; '
          '[ "$(docker inspect -f "{{.State.Running}}" $c)" = true ] || exit 1; done')])

# 2 프로세스 수 한도에 붙은 컨테이너
APP2 = '''awk -v n=__N__ 'BEGIN {
  for (i = 1; i < n; i++) system("sleep 100000 &")
  print "workers started"; fflush()
  t = "ping -i 2 127.0.0.1"
  while ((t | getline l) > 0) {
    if (system("exit 0") == 0) print "job ok"; else print "job failed: cannot fork"
    fflush()
  }
}' '''
S2 = setup(rnd('R') + r'''
L=$(( R % 9 + 16 ))
case $(( R / 11 % 3 )) in 0) set -- fetcher archiver mailer;; 1) set -- archiver mailer fetcher;; *) set -- mailer fetcher archiver;; esac
T=$1; U=$2; F=$3
echo "$T $L" > /tmp/work/.ans2
''' + put('/tmp/work/.app2', APP2) + r'''
sed "s/__N__/$((L - 1))/" /tmp/work/.app2 > /tmp/work/.a
docker run -d --name $T --pids-limit $L alpine:3.19 sh -c "$(cat /tmp/work/.a)" >/dev/null
sed "s/__N__/$(( L + 12 ))/" /tmp/work/.app2 > /tmp/work/.a
docker run -d --name $U alpine:3.19 sh -c "$(cat /tmp/work/.a)" >/dev/null
sed "s/__N__/4/" /tmp/work/.app2 > /tmp/work/.a
docker run -d --name $F --pids-limit 100 alpine:3.19 sh -c "$(cat /tmp/work/.a)" >/dev/null
rm -f /tmp/work/.app2 /tmp/work/.a
for c in fetcher archiver mailer; do docker inspect -f '{{.Name}} {{.Id}} {{.State.StartedAt}} {{.HostConfig.PidsLimit}}' $c; done > /tmp/work/.base2
i=0; until docker logs $T 2>&1 | grep -q '^job failed'; do i=$((i+1)); [ $i -lt 60 ]; sleep 0.25; done''')

b.nt('프로세스 수 한도에 붙어 작업을 못 띄우는 컨테이너',
     '수집 컨테이너 세 개(`fetcher`, `archiver`, `mailer`)는 시작할 때 사이트마다 워커 프로세스를 하나씩 띄워 두고, 2초마다 작업 프로세스를 하나 더 띄워 결과를 로그에 남깁니다. '
     '셋 중 하나가 컨테이너에 걸린 **프로세스 수 한도**에 닿아 새 작업을 띄우지 못하고 있습니다.\n\n'
     '1. 그 컨테이너를 찾아 `/tmp/pids.txt` 에 `이름 원래한도` 한 줄로 쓰세요(예: `fetcher 30`).\n'
     '2. 그 컨테이너의 프로세스 수 한도를 **64** 로 올려 다음 작업부터 `job ok` 가 나오게 하세요.\n'
     '- 컨테이너를 다시 만들거나 재시작하지 마세요(돌고 있는 워커가 그대로 살아 있어야 합니다).\n'
     '- 나머지 두 컨테이너의 한도는 그대로 두세요. 프로세스가 가장 많은 컨테이너가 꼭 범인은 아닙니다.',
     '`docker stats --no-stream` 의 `PIDS` 칸은 지금 컨테이너 안의 프로세스(스레드 포함) 수입니다. '
     '한도는 `docker inspect -f \'{{.HostConfig.PidsLimit}}\'` 로 봅니다(`<nil>`·0·-1 이면 한도 없음). 둘이 같은 컨테이너를 찾으세요. '
     '로그의 `cannot fork` 도 단서입니다. 프로세스 수 한도도 `docker update` 로 실행 중에 바꿀 수 있습니다.',
     "docker stats --no-stream --format 'table {{.Name}}\\t{{.PIDs}}'\n"
     "for c in fetcher archiver mailer; do echo \"$c limit=$(docker inspect -f '{{.HostConfig.PidsLimit}}' $c) now=$(docker stats --no-stream --format '{{.PIDs}}' $c)\"; done\n"
     "for c in fetcher archiver mailer; do\n"
     "  l=$(docker inspect -f '{{.HostConfig.PidsLimit}}' $c); n=$(docker stats --no-stream --format '{{.PIDs}}' $c)\n"
     "  case \"$l\" in ''|0|-1|'<nil>') continue;; esac\n"
     "  [ \"$n\" -ge \"$l\" ] && echo \"$c $l\" > /tmp/pids.txt\n"
     "done\n"
     "cat /tmp/pids.txt; c=$(cut -d' ' -f1 /tmp/pids.txt)\n"
     "docker logs --tail 2 $c                         # job failed: cannot fork\n"
     "docker update --pids-limit 64 $c\n"
     "sleep 3; docker logs --tail 1 $c                # job ok\n\n"
     "# 한도가 없는 컨테이너는 프로세스가 많아도 fork 가 실패하지 않는다. '많이 쓰는 것' 이 아니라 '한도에 닿은 것' 을 찾는다\n"
     "# 재시작하면 잠깐 풀린 듯 보여도 앱이 워커를 다시 띄우면서 같은 한도에 또 닿는다",
     S2,
     [chk('/tmp/pids.txt 가 한도에 닿은 컨테이너와 그 원래 한도다',
          '[ "$(sed -n 1p /tmp/pids.txt 2>/dev/null | tr -s " " | sed "s/^ //; s/ *\\r*$//")" = "$(cat /tmp/work/.ans2)" ]'),
      chk('그 컨테이너는 다시 만들거나 재시작하지 않은 채 프로세스 수 한도가 64 다',
          'set -- $(cat /tmp/work/.ans2); c=$1; set -- $(grep "^/$c " /tmp/work/.base2); '
          '[ "$(docker inspect -f "{{.Id}} {{.State.StartedAt}} {{.State.Running}} {{.HostConfig.PidsLimit}}" $c 2>/dev/null)" = "$2 $3 true 64" ]'),
      chk('그 컨테이너가 이제 새 작업을 띄운다(job ok)',
          'set -- $(cat /tmp/work/.ans2); i=0; until [ "$(docker logs --tail 1 $1 2>&1)" = "job ok" ]; do i=$((i+1)); [ $i -gt 24 ] && exit 1; sleep 0.25; done'),
      chk('나머지 두 컨테이너는 같은 컨테이너로 돌고 한도가 그대로다',
          'set -- $(cat /tmp/work/.ans2); a=$1; for c in fetcher archiver mailer; do [ $c = $a ] && continue; '
          '[ "$(docker inspect -f "{{.Name}} {{.Id}} {{.State.StartedAt}} {{.HostConfig.PidsLimit}}" $c 2>/dev/null)" = "$(grep "^/$c " /tmp/work/.base2)" ] || exit 1; '
          '[ "$(docker inspect -f "{{.State.Running}}" $c)" = true ] || exit 1; done')])

# 3 재시작 정책이 실제 장애에서 살리는지 시험
APP3 = '''trap 'echo "api: graceful shutdown"; exit 0' TERM
echo "api: listening"
while :; do sleep 1 & wait $!; done'''
S3 = setup(put('/tmp/work/.app3', APP3) + r'''
docker run -d --name api --restart on-failure:5 alpine:3.19 sh -c "$(cat /tmp/work/.app3)" >/dev/null
rm -f /tmp/work/.app3
i=0; until [ "$(docker inspect -f '{{.State.Running}}' api)" = true ]; do i=$((i+1)); [ $i -lt 40 ]; sleep 0.25; done
docker inspect -f '{{.Id}} {{.State.Pid}}' api > /tmp/work/.base3''')

b.nt('재시작 정책이 진짜 장애에서 컨테이너를 살리는지 시험하기',
     '`api` 컨테이너는 `--restart on-failure:5` 로 돌고 있습니다. 장애 훈련으로 "앱 프로세스가 갑자기 죽었을 때 도커가 다시 띄우는가" 를 시험하려고 합니다. '
     '동료가 다른 서버에서 `docker kill` 로 시험했더니 컨테이너가 `Exited (137)` 로 멈춘 채 다시 뜨지 않아서, 재시작 정책이 고장 났다고 생각하고 있습니다.\n\n'
     '1. `api` 의 메인 프로세스가 **예고 없이 죽은 것과 같은 상황**을 만들어, 재시작 정책이 `api` 를 다시 띄우게 하세요. 끝나면 `api` 는 돌고 있고 재시작 횟수(`RestartCount`)가 1 이상이어야 합니다.\n'
     '2. `/tmp/restart.txt` 에 두 줄을 쓰세요: 첫 줄은 시험 **전** `api` 메인 프로세스의 호스트 PID, 둘째 줄은 다시 뜬 **뒤**의 호스트 PID.\n'
     '- 재시작 정책(`on-failure:5`)은 바꾸지 말고, `api` 를 지우거나 다시 만들지 마세요.\n'
     '- `docker restart`·`docker start` 로 직접 띄운 것은 시험이 아닙니다.',
     '`docker inspect -f \'{{.State.Pid}} {{.RestartCount}} {{.HostConfig.RestartPolicy.Name}}\' api` 로 시작하세요. '
     '도커는 `docker stop`·`docker kill` 로 멈춘 컨테이너를 "사람이 멈춘 것" 으로 보고 재시작 정책을 적용하지 않습니다. '
     '`on-failure` 는 0 이 아닌 코드로 끝날 때만 다시 띄우는데, 이 앱은 TERM 을 받으면 정리하고 0 으로 끝납니다. '
     '컨테이너 안의 PID 1 은 처리기를 달지 않은 신호를 안에서 보내면 무시합니다. 지금 터미널은 도커 호스트이니, 호스트 쪽 PID 에 바로 신호를 보낼 수 있습니다.',
     "docker inspect -f '{{.State.Pid}} {{.RestartCount}} {{.HostConfig.RestartPolicy.Name}}:{{.HostConfig.RestartPolicy.MaximumRetryCount}}' api\n"
     "old=$(docker inspect -f '{{.State.Pid}}' api); echo $old > /tmp/restart.txt\n"
     "kill -9 $old                                   # 호스트에서 메인 프로세스를 SIGKILL: 도커가 보기에는 앱이 137 로 스스로 죽은 것\n"
     "sleep 2\n"
     "docker inspect -f '{{.State.Status}} {{.RestartCount}} {{.State.Pid}}' api\n"
     "docker inspect -f '{{.State.Pid}}' api >> /tmp/restart.txt\n"
     "docker logs api                                # api: listening 이 두 번\n\n"
     "# docker kill 로 끝난 컨테이너는(이 도커에서 KILL·USR1 모두 확인) 수동 멈춤으로 기록돼 always·on-failure 여도 다시 뜨지 않는다\n"
     "# docker exec api kill -9 1 은 안쪽에서 보낸 신호라 PID 1 이 무시하고, kill 1(TERM)은 앱이 0 으로 끝나 on-failure 가 살리지 않는다\n"
     "# docker restart 는 RestartCount 를 올리지 않는다",
     S3,
     [chk('api 는 같은 컨테이너로 다시 떠 있고 재시작 횟수가 1 이상이다',
          'set -- $(cat /tmp/work/.base3); s=$(docker inspect -f "{{.Id}} {{.State.Running}} {{.RestartCount}}" api 2>/dev/null); '
          '[ "${s% *}" = "$1 true" ] && [ "${s##* }" -ge 1 ]'),
      chk('재시작 정책은 on-failure:5 그대로다',
          '[ "$(docker inspect -f "{{.HostConfig.RestartPolicy.Name}}:{{.HostConfig.RestartPolicy.MaximumRetryCount}}" api 2>/dev/null)" = "on-failure:5" ]'),
      chk('/tmp/restart.txt 가 시험 전과 다시 뜬 뒤의 호스트 PID 다',
          'set -- $(cat /tmp/work/.base3); a=$(sed -n 1p /tmp/restart.txt 2>/dev/null | tr -d " \\r"); b=$(sed -n 2p /tmp/restart.txt 2>/dev/null | tr -d " \\r"); '
          '[ "$a" = "$2" ] && [ -n "$b" ] && [ "$b" != "$a" ] && [ "$b" = "$(docker inspect -f "{{.State.Pid}}" api)" ]')])

# 4 경보에 찍힌 호스트 PID 의 주인
APP4 = '''trap 'exit 0' TERM
i=0; while [ $i -lt __R__ ]; do /bin/true; i=$((i+1)); done
k=0; while [ $k -lt __C__ ]; do sleep 86400 & k=$((k+1)); done
while :; do sleep 3600 & wait $!; done'''
S4 = setup(rnd('R') + r'''
''' + put('/tmp/work/.app4', APP4) + r'''
: > /tmp/work/.pids4
n=0
for c in feed-a feed-b feed-c feed-d; do
  n=$((n+1)); r=$(( (R / n) % 17 + n )); k=$(( (R / (n + 3)) % 3 + 2 ))
  sed "s/__R__/$r/; s/__C__/$k/" /tmp/work/.app4 > /tmp/work/.a
  docker run -d --name $c alpine:3.19 sh -c "$(cat /tmp/work/.a)" >/dev/null
  i=0; until [ "$(docker top $c -o pid,args | awk '$2=="sleep" && $3=="86400"' | wc -l)" -eq $k ]; do i=$((i+1)); [ $i -lt 40 ]; sleep 0.25; done
  docker top $c -o pid,args | awk -v c=$c '$2=="sleep" && $3=="86400" {print c, $1}' >> /tmp/work/.pids4
  docker inspect -f '{{.Name}} {{.Id}} {{.State.StartedAt}}' $c >> /tmp/work/.base4
done
rm -f /tmp/work/.app4 /tmp/work/.a
t=$(( R % $(wc -l < /tmp/work/.pids4) + 1 ))
set -- $(sed -n ${t}p /tmp/work/.pids4); TC=$1; TP=$2
NS=$(awk '/^NSpid:/ {print $NF}' /proc/$TP/status)
echo "$TC $TP $NS" > /tmp/work/.ans4
printf '[보안 경보] 호스트 PID %s (sleep) 프로세스가 알 수 없는 주소로 접속을 시도했습니다.\n' $TP > /tmp/alert.txt''')

b.nt('경보에 찍힌 호스트 PID 가 어느 컨테이너의 어느 프로세스인지 찾기',
     '보안 장비가 `/tmp/alert.txt` 에 경보를 남겼습니다. 이 도커 호스트의 PID 하나가 이상한 접속을 했다고 합니다. '
     '호스트에는 같은 이미지·같은 명령으로 도는 컨테이너 네 개(`feed-a` ~ `feed-d`)가 있고, 모두 똑같은 `sleep` 워커들을 띄워 두었습니다.\n\n'
     '1. `/tmp/pidmap.txt` 에 두 줄을 쓰세요: 첫 줄은 그 프로세스가 속한 **컨테이너 이름**, 둘째 줄은 그 프로세스가 **컨테이너 안에서 보이는 PID**.\n'
     '2. 그 **프로세스 하나만** 끝내세요.\n'
     '- 컨테이너는 지우거나 멈추거나 재시작하지 마세요. 같은 컨테이너의 다른 워커와 다른 컨테이너의 프로세스도 그대로 두세요.',
     '컨테이너 안의 프로세스도 호스트에서 보면 보통 프로세스입니다. 호스트 PID 와 컨테이너 안 PID 는 다른 번호입니다. '
     '`docker top 컨테이너` 는 호스트 PID 를 보여 줍니다. `/proc/호스트PID/cgroup` 에는 (환경에 따라) 컨테이너 ID 가, '
     '`/proc/호스트PID/status` 의 `NSpid` 줄에는 바깥부터 안쪽까지 각 PID 네임스페이스에서의 번호가 차례로 나옵니다.',
     "cat /tmp/alert.txt\n"
     "P=$(sed -n 's/.*PID \\([0-9]*\\).*/\\1/p' /tmp/alert.txt)\n"
          "for c in $(docker ps --format '{{.Names}}'); do docker top $c -o pid | grep -qx \"$P\" && name=$c; done\n"
     "grep NSpid /proc/$P/status                      # NSpid: <호스트 PID> <컨테이너 안 PID>\n"
     "inner=$(awk '/^NSpid:/ {print $NF}' /proc/$P/status)\n"
     "printf '%s\\n%s\\n' \"$name\" \"$inner\" > /tmp/pidmap.txt\n"
     "docker exec $name kill $inner                  # 안쪽 번호로 끝내기 (호스트에서 kill $P 도 같은 프로세스)\n"
     "docker top $name\n\n"
     "# 컨테이너는 따로 PID 네임스페이스를 쓰므로 안쪽 번호는 작고 바깥 번호와 다르다. docker exec 안에서는 안쪽 번호를 써야 한다\n"
     "# docker restart 로 '정리' 하면 같은 컨테이너의 다른 워커까지 모두 다시 시작된다",
     S4,
     [chk('/tmp/pidmap.txt 가 그 프로세스의 컨테이너 이름과 안쪽 PID 다',
          'set -- $(cat /tmp/work/.ans4); [ "$(sed -n 1p /tmp/pidmap.txt 2>/dev/null | tr -d " \\r")" = "$1" ] && '
          '[ "$(sed -n 2p /tmp/pidmap.txt 2>/dev/null | tr -d " \\r")" = "$3" ]'),
      chk('경보에 찍힌 프로세스가 끝났다',
          'set -- $(cat /tmp/work/.ans4); s=/proc/$2/status; [ -e $s ] || exit 0; grep -q "^State:.*Z" $s 2>/dev/null && exit 0; '
          '[ "$(awk \'/^NSpid:/ {print $NF}\' $s 2>/dev/null)" != "$3" ]'),
      chk('컨테이너 네 개는 다시 만들거나 재시작하지 않았고 다른 워커는 모두 살아 있다',
          'while read n id st; do [ "$(docker inspect -f "{{.Name}} {{.Id}} {{.State.StartedAt}} {{.State.Running}}" ${n#/} 2>/dev/null)" = "$n $id $st true" ] || exit 1; done < /tmp/work/.base4; '
          'set -- $(cat /tmp/work/.ans4); tp=$2; while read c p; do [ "$p" = "$tp" ] && continue; '
          'grep -q "^State:.*Z" /proc/$p/status 2>/dev/null && exit 1; docker top $c -o pid | grep -qx "$p" || exit 1; done < /tmp/work/.pids4')])

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    1: '''# 둘 다 똑같이 Killed / job rc=137 이라 로그로는 구분할 수 없다
docker logs --tail 4 thumb
docker logs --tail 4 resize

# 커널이 메모리 한도 때문에 죽이면 도커가 oom 이벤트를 남긴다. 최근 10분 동안의 것을 본다
docker events --since 10m --until 0s --filter event=oom --format '{{.Actor.Attributes.name}} {{.Actor.ID}}'

# 지운 옛 컨테이너의 이벤트가 섞일 수 있으니 지금 컨테이너의 ID 와 맞춰 본다
docker ps --no-trunc --format '{{.Names}} {{.ID}}'

''' + EX + '''# 이름을 적고 메모리와 스왑 포함 한도를 함께 256MiB 로 올린다 (-m 만 주면 지금의 스왑 포함 한도보다 커서 거절된다)
echo resize > /tmp/oom.txt
docker update -m 256m --memory-swap 256m resize
sleep 5
docker logs --tail 2 resize

# --memory-swap 은 메모리와 스왑을 더한 한도다. --memory 와 같은 값이면 스왑을 쓰지 않는다. docker update 는 재시작 없이 적용된다''',
    4: '''# 호스트 PID 를 읽는다
cat /tmp/alert.txt

# 컨테이너마다 프로세스의 호스트 PID 를 펼쳐 놓고 그 번호가 있는 컨테이너를 찾는다
for c in feed-a feed-b feed-c feed-d; do echo "== $c"; docker top $c -o pid,args; done

''' + EX + '''# NSpid 줄의 두 숫자는 '호스트 PID, 컨테이너 안 PID' 다
grep NSpid /proc/552/status

# 컨테이너 이름과 안쪽 PID 를 적고, 그 프로세스 하나만 끝낸다
echo feed-b > /tmp/pidmap.txt
echo 10 >> /tmp/pidmap.txt
docker exec feed-b kill 10

# 컨테이너는 따로 PID 네임스페이스를 쓰므로 안쪽 번호는 작고 바깥 번호와 다르다. docker exec 안에서는 안쪽 번호를 써야 한다
# docker restart 로 정리하면 같은 컨테이너의 다른 워커까지 모두 다시 시작된다''',
})

if __name__ == '__main__':
    preview(b)
