import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1135: 도커 단원 32(컨테이너 다루기) 실습 6 — 1114 뒤에 둔다. 실습 4개(퀴즈 없음).
# 근거: 2026-12-15 Jiho "작업 계속 진행하자" / "병렬로 에이전트 돌려서 작업량을 늘려줘"(코디네이터 전달). 단원 32 는 실습 21.3%.
# 비교한 세트(단원 32 전부): 퀴즈 171·244(상태·종료 신호), 191·249(rename·update·재시작 정책·OOM·wait·top, Config.Tty 객관식),
#   195·250(run 옵션 모음, --cpuset-cpus·--cpu-shares 객관식), 199·251(exec·attach·ps 필터), 203·252(cp·restart·kill·diff·commit·prune),
#   실습 743(cp 규칙·stdout/stderr 나눠 받기·ps since·OOMKilled·update --cpus/--pids-limit·rm -v), 488(exec -u/-w/-e·--init·--ulimit 등),
#   1055(로그가 디스크를 채움·디버그 컨테이너·레이어 비밀·재시작 반복), 1100(stop -t·pause·update 재시작 정책/--cpus·HUP·라벨 정리·종료 코드),
#   1101(--init 좀비·wait·events 신호·stats·포트 주인·created 정리), 1102(--add-host·read-only/tmpfs·cap-drop·env-file·entrypoint·on-failure:N),
#   1114(health start period·마운트 감사·설정 하나만 바꿔 다시 만들기·format table). 다른 단원: 554(log-opt·stats·events·ps -s), 1056(compose).
#   겹치지 않게: (1) 파일에만 쓰는 로그를 /dev/stdout 링크로 docker logs 에 보이게(공식 nginx 이미지 방식) — 기존은 로그 크기·스트림 나누기뿐,
#   (2) docker exec 로 본 환경 변수(Config.Env)와 엔트리포인트가 export 한 PID 1 의 실제 값(/proc/1/environ)이 다름 — 기존에 /proc/1/environ 을 쓰는 도커 실습 없음,
#   (3) --cpus(쿼터)로는 nproc 이 그대로라 워커 수가 안 줄고 --cpuset-cpus 를 줘야 줄어든다 — 743·1100 의 update 는 --cpus·--pids-limit 값 바꾸기만,
#   (4) -t 로 띄운 컨테이너는 stdout/stderr 가 합쳐지고 줄 끝에 \r 이 붙어 stderr 수집이 0줄 — 743 퀴즈 해설에 한 줄 있을 뿐 실습 없음.
#   1114 의 "다시 만들기" 와 기법은 같지만 여기서는 원인(-t)을 찾는 것이 핵심이다.
# 샌드박스 docker(dind, docker 29.x, busybox 셸, jq·bash·curl 없음, alpine:3.19 만 씀).
# 2026-12-15 클라우드 dind 에서 확인: /var/log/... -> /dev/stdout 링크에 >> 로 쓴 줄이 docker logs 에 나온다(-u 1000 이어도),
#   --cpus 1 이어도 컨테이너 안 nproc 은 4, docker update --cpuset-cpus 1 뒤 nproc 1·Cpus_allowed_list 1(이 dind 는 /sys/fs/cgroup/cpuset.cpus.effective 가 없다),
#   -t 컨테이너는 docker logs 의 stderr 가 비고 stdout 에 "ok\r\nERR bad\r\n" 이 섞여 나온다. 정답 값은 /tmp/work/.* (위협 모델 안).

def put(path, text):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"

PRE = ("docker rm -f -v $(docker ps -aq) >/dev/null 2>&1; docker rmi -f nightly-worker:1.0 nightly-worker:1.1 billing:2.3 >/dev/null 2>&1; "
       "rm -rf /tmp/work; mkdir -p /tmp/work; docker image inspect alpine:3.19 >/dev/null 2>&1 || docker pull -q alpine:3.19 >/dev/null 2>&1; true\n")

def setup(body):
    return PRE + put('/tmp/work/.s.sh', 'set -e\ncd /tmp/work\n' + body) + ' && sh /tmp/work/.s.sh; rc=$?; rm -f /tmp/work/.s.sh; exit $rc'

b = SetBuilder(1135, '도커 컨테이너 다루기 손연습 6: 파일에만 쓰는 로그를 docker logs 로, exec 로는 안 보이는 실제 환경 변수, CPU 수를 보고 워커를 띄우는 앱, -t 때문에 섞인 에러 로그',
               '진짜 도커로 컨테이너를 운영합니다. 파일에만 로그를 쓰는 앱을 고치지 않고 docker logs 로 보이게 하고, 엔트리포인트가 정한 실제 환경 변수를 찾고, '
               'CPU 수를 보고 워커를 띄우는 앱이 CPU 하나만 보게 하고, -t 로 띄워 에러 줄이 섞인 컨테이너를 바로잡습니다.',
               'docker', '도커', 32, 0, '🧰',
               [{"title": "Docker: View container logs", "url": "https://docs.docker.com/engine/logging/"},
                {"title": "docker container exec", "url": "https://docs.docker.com/reference/cli/docker/container/exec/"},
                {"title": "docker container update", "url": "https://docs.docker.com/reference/cli/docker/container/update/"},
                {"title": "Docker: Resource constraints (CPU)", "url": "https://docs.docker.com/engine/containers/resource_constraints/#cpu"}], 1135)
b.use_case = '로그가 안 보이거나, exec 로 본 설정과 앱 동작이 다르거나, CPU 를 줄였는데 워커가 그대로이거나, 에러 로그가 섞일 때 원인을 찾아 컨테이너를 바로잡을 수 있어요.'

# 1 파일 로그를 stdout 으로
RUN1 = '''#!/bin/sh
# 야간 배치 워커: 로그를 파일에만 쓴다 (이 파일은 고치지 않는다)
mkdir -p /var/log/worker
n=0
while :; do
  n=$((n+1))
  echo "$(date +%T) batch-__B__ job $n done" >> /var/log/worker/worker.log
  sleep 1
done
'''
S1 = setup(r'''B=$(od -An -N2 -tu2 /dev/urandom | tr -d ' '); echo "$B" > /tmp/work/.b1
mkdir -p q1 && cd q1
''' + put('run.sh', RUN1) + r'''
sed -i "s/__B__/$B/" run.sh
printf 'FROM alpine:3.19\nCOPY run.sh /app/run.sh\nRUN chmod +x /app/run.sh\nCMD ["/app/run.sh"]\n' > Dockerfile
docker build -q -t nightly-worker:1.0 . >/dev/null
md5sum < run.sh | cut -d' ' -f1 > /tmp/work/.m1
docker run -d --name worker --restart unless-stopped nightly-worker:1.0 >/dev/null''')

b.nt('파일에만 쓰는 로그를 docker logs 로 보이게 하기',
     '`worker` 컨테이너(이미지 `nightly-worker:1.0`, 빌드 폴더 `/tmp/work/q1`)는 잘 돌고 있지만 `docker logs worker` 는 아무것도 보여 주지 않습니다. '
     '앱이 로그를 컨테이너 안의 파일 `/var/log/worker/worker.log` 에만 쓰기 때문입니다. 그래서 로그 수집기도 이 워커의 로그를 못 받고, 파일은 쓰기 레이어에서 끝없이 커집니다.\n\n'
     '앱 스크립트 `/app/run.sh` 는 **고치지 않고**, `worker` 라는 이름의 컨테이너가 계속 돌면서 작업 줄(`batch-... job N done`)이 **`docker logs worker` 로 보이게** 하세요. '
     '로그가 컨테이너 안 파일에 쌓이지 않아야 합니다.',
     '`docker logs` 는 컨테이너 PID 1 의 표준 출력·표준 에러만 모읍니다. 컨테이너 안의 `/dev/stdout` 은 그 표준 출력을 가리키므로, '
     '로그 파일 자리에 `/dev/stdout` 을 가리키는 심볼릭 링크(`ln -sf /dev/stdout 파일`)를 두면 앱이 파일에 쓴 줄이 docker logs 로 갑니다. '
     '`FROM nightly-worker:1.0` 으로 이미지를 하나 더 만들거나, 컨테이너 명령에서 링크를 만든 뒤 `exec /app/run.sh` 해도 됩니다. 떠 있는 컨테이너에 `docker exec` 로 링크만 걸면 지금은 보이지만, 컨테이너를 다시 만들면 사라집니다.',
     "cd /tmp/work/q1\n"
     "docker exec worker ls -l /var/log/worker    # 일반 파일이 계속 커진다\n"
     "printf 'FROM nightly-worker:1.0\\nRUN mkdir -p /var/log/worker && ln -sf /dev/stdout /var/log/worker/worker.log\\n' > Dockerfile.logs\n"
     "docker build -q -f Dockerfile.logs -t nightly-worker:1.1 .\n"
     "docker rm -f worker\n"
     "docker run -d --name worker --restart unless-stopped nightly-worker:1.1\n"
     "sleep 2; docker logs worker\n"
     "docker exec worker ls -l /var/log/worker    # worker.log -> /dev/stdout\n\n"
     "# 공식 nginx 이미지도 같은 방법을 쓴다: /var/log/nginx/access.log -> /dev/stdout, error.log -> /dev/stderr\n"
     "# 에러 로그라면 /dev/stderr 로 링크한다. 이미지를 새로 만들지 않으려면:\n"
     "#   docker run -d --name worker nightly-worker:1.0 sh -c 'mkdir -p /var/log/worker && ln -sf /dev/stdout /var/log/worker/worker.log && exec /app/run.sh'",
     S1,
     [chk('docker logs worker 에 작업 줄이 나온다',
          'B=$(cat /tmp/work/.b1); [ "$(docker inspect -f "{{.State.Running}}" worker 2>/dev/null)" = true ] || exit 1; '
          'for i in $(seq 1 20); do docker logs worker 2>&1 | grep -q "batch-$B job [0-9]* done" && exit 0; sleep 0.25; done; exit 1'),
      chk('앱 스크립트는 그대로이고 로그가 컨테이너 안 파일에 쌓이지 않는다',
          '[ "$(docker exec worker cat /app/run.sh 2>/dev/null | md5sum | cut -d" " -f1)" = "$(cat /tmp/work/.m1)" ] && '
          '! docker exec worker test -f /var/log/worker/worker.log')])

# 2 exec 로는 안 보이는 실제 환경 변수
ENT2 = '''#!/bin/sh
# 시작할 때 부트스트랩 파일을 한 번 읽어 환경 변수로 넘기고 지운다
if [ -f /bootstrap/site.env ]; then
  . /bootstrap/site.env
  export DB_HOST POOL_SIZE
  rm -f /bootstrap/site.env
fi
exec /app/app.sh
'''
APP2 = '''#!/bin/sh
# 결제 앱(흉내): 시작할 때 받은 DB_HOST, POOL_SIZE 로 접속한다
trap 'exit 0' TERM
while :; do sleep 1; done
'''
S2 = setup(r'''mkdir -p q2/bootstrap && cd q2
''' + put('entrypoint.sh', ENT2) + '\n' + put('app.sh', APP2) + r'''
chmod +x entrypoint.sh app.sh
printf 'FROM alpine:3.19\nENV DB_HOST=db.local POOL_SIZE=5\nCOPY entrypoint.sh app.sh /app/\nENTRYPOINT ["/app/entrypoint.sh"]\n' > Dockerfile
docker build -q -t billing:2.3 . >/dev/null
H="db-$(od -An -N2 -tu2 /dev/urandom | tr -d ' ').prod.internal"; P=$(( $(od -An -N1 -tu1 /dev/urandom | tr -d ' ') % 50 + 11 ))
printf 'DB_HOST=%s\nPOOL_SIZE=%s\n' "$H" "$P" > bootstrap/site.env
printf 'DB_HOST=%s\nPOOL_SIZE=%s\n' "$H" "$P" > /tmp/work/.ans2
docker run -d --name billing -v /tmp/work/q2/bootstrap:/bootstrap billing:2.3 >/dev/null
for i in $(seq 1 40); do [ -f bootstrap/site.env ] || break; sleep 0.25; done''')

b.nt('exec 로는 안 보이는 앱의 실제 환경 변수 찾기',
     '`billing` 컨테이너의 앱이 엉뚱한 DB 에 붙는 것 같다는 제보가 왔습니다. 동료가 `docker exec billing printenv DB_HOST` 를 해 보니 `db.local` 이 나왔다고 합니다. '
     '그런데 이 이미지의 엔트리포인트(`/tmp/work/q2/entrypoint.sh`)는 시작할 때 부트스트랩 파일을 읽어 값을 바꾼 뒤 그 파일을 지웁니다.\n\n'
     '**지금 돌고 있는 앱 프로세스**가 실제로 쓰는 `DB_HOST` 와 `POOL_SIZE` 를 찾아 `/tmp/work/q2/actual.env` 에 `DB_HOST=값`, `POOL_SIZE=값` 두 줄로 쓰세요. '
     '컨테이너를 재시작하면 부트스트랩 파일이 없어 값이 기본값으로 돌아가니 재시작하지 마세요.',
     '`docker exec` 로 띄운 새 프로세스는 엔트리포인트를 거치지 않고, 이미지의 `ENV` 와 `docker run -e` 로 정한 환경(`docker inspect` 의 `Config.Env`)만 받습니다. '
     '엔트리포인트가 `export` 한 값은 그 셸과 `exec` 로 이어받은 앱(PID 1)에만 있습니다. 프로세스의 실제 환경은 `/proc/PID/environ` 에 NUL 문자로 구분되어 있습니다.',
     "docker exec billing printenv DB_HOST POOL_SIZE         # db.local 5: exec 로 띄운 새 프로세스의 환경\n"
     "docker inspect -f '{{json .Config.Env}}' billing       # 이미지 ENV 도 같은 값\n"
     "docker exec billing ps -o pid,args                     # PID 1 이 /app/app.sh (엔트리포인트가 exec 로 넘겼다)\n"
     "docker exec billing cat /proc/1/environ | tr '\\0' '\\n' | grep -E '^(DB_HOST|POOL_SIZE)='\n"
     "docker exec billing cat /proc/1/environ | tr '\\0' '\\n' | grep -E '^(DB_HOST|POOL_SIZE)=' > /tmp/work/q2/actual.env\n"
     "cat /tmp/work/q2/actual.env\n\n"
     "# 엔트리포인트가 exec 하지 않고 앱을 자식으로 띄웠다면 PID 1 은 셸이다. 그때는 ps 로 앱의 PID 를 찾아 /proc/그PID/environ 을 본다\n"
     "# 호스트에서 보려면 docker inspect -f '{{.State.Pid}}' billing 으로 호스트 PID 를 얻어 /proc/호스트PID/environ 을 읽는다",
     S2,
     [chk('앱이 실제로 쓰는 DB_HOST 와 POOL_SIZE 를 적었다',
          '[ -f /tmp/work/q2/actual.env ] && [ "$(sed "s/[[:space:]]*$//" /tmp/work/q2/actual.env | grep -v "^$" | sort)" = "$(sort /tmp/work/.ans2)" ]')])

# 3 CPU 수를 보고 워커를 띄우는 앱
S3 = setup(r'''docker run -d --name batch --cpus 1 alpine:3.19 sh -c 'trap "exit 0" TERM; n=$(nproc); echo "batch: starting $n workers"; i=0; while [ $i -lt $n ]; do sleep 86400 & i=$((i+1)); done; wait' >/dev/null
docker inspect -f '{{.Id}}' batch > /tmp/work/.id3
for i in $(seq 1 20); do docker logs batch 2>&1 | grep -q starting && break; sleep 0.25; done''')

b.nt('CPU 를 하나로 줄였는데 워커는 그대로인 앱',
     '`batch` 컨테이너는 `--cpus 1` 로 CPU 한 개 분량만 쓰도록 묶여 있습니다. 그런데 이 앱은 시작할 때 `nproc` 으로 CPU 수를 세어 그만큼 워커를 띄우기 때문에, '
     '`docker logs batch` 를 보면 여전히 워커를 여러 개 띄웁니다. 워커끼리 CPU 한 개 분량을 나눠 쓰느라 서로 밀립니다.\n\n'
     '컨테이너를 **다시 만들지 말고**(같은 컨테이너 ID), `batch` 가 **CPU 0번 하나만** 쓰게 바꿔서 앱이 **워커를 1개만** 띄우게 하세요. `--cpus 1` 한도는 그대로 둡니다.',
     '`--cpus` 는 CPU 시간 쿼터라 컨테이너 안에서 보이는 CPU 개수는 그대로입니다. `nproc` 은 프로세스가 돌 수 있는 CPU 목록(affinity)을 셉니다. '
     '그 목록을 정하는 옵션은 `--cpuset-cpus` 이고, `docker update` 로 돌고 있는 컨테이너에도 줄 수 있습니다. 앱은 워커 수를 시작할 때만 정한다는 점도 생각하세요.',
     "docker logs batch                                  # batch: starting 4 workers (장비의 CPU 수)\n"
     "docker exec batch nproc                            # --cpus 1 이어도 그대로\n"
     "docker update --cpuset-cpus 0 batch\n"
     "docker exec batch nproc                            # 1\n"
     "docker restart batch                               # 워커 수는 시작할 때 정하므로 다시 시작해야 한다\n"
     "sleep 1; docker logs --tail 1 batch                # batch: starting 1 workers\n"
     "docker inspect -f '{{.HostConfig.CpusetCpus}} {{.HostConfig.NanoCpus}}' batch\n\n"
     "# Java·Go·Node 같은 런타임과 많은 앱이 CPU 수를 affinity 나 cgroup 쿼터에서 읽는다. 어느 쪽을 읽는지에 따라 --cpus 만으로는 스레드 수가 안 줄 수 있다\n"
     "# 앱이 설정으로 워커 수를 받는다면(예: WORKERS 환경 변수) 그것을 정하는 것이 가장 분명하다",
     S3,
     [chk('같은 컨테이너가 CPU 0번만 쓰고 --cpus 1 한도는 그대로다',
          '[ "$(docker inspect -f "{{.Id}} {{.HostConfig.CpusetCpus}} {{.HostConfig.NanoCpus}}" batch 2>/dev/null)" = "$(cat /tmp/work/.id3) 0 1000000000" ]'),
      chk('돌고 있는 앱이 CPU 하나를 보고 워커를 1개만 띄웠다',
          '[ "$(docker inspect -f "{{.State.Running}}" batch 2>/dev/null)" = true ] && '
          'docker exec batch grep -Eq "^Cpus_allowed_list:[[:space:]]*0$" /proc/1/status && '
          '[ "$(docker exec batch pgrep -x sleep | wc -l)" = 1 ] && docker logs --tail 1 batch 2>&1 | grep -q "starting 1 workers"')])

# 4 -t 때문에 섞인 에러 로그
S4 = setup(r'''R="r$(od -An -N2 -tu2 /dev/urandom | tr -d ' ')"
docker run -d -t --name gateway --restart unless-stopped -l team=net -e GW_MODE=edge -e GW_REGION=$R alpine:3.19 \
  sh -c 'while :; do echo "200 GET /health"; echo "ERROR upstream timeout" >&2; sleep 1; done' >/dev/null
docker inspect -f '{{json .Config.Cmd}} {{.Config.Image}} {{.HostConfig.RestartPolicy.Name}} {{index .Config.Labels "team"}}' gateway > /tmp/work/.c4
echo "$R" > /tmp/work/.r4''')

b.nt('에러 줄이 일반 출력에 섞여 들어오는 컨테이너',
     '로그 수집기는 `docker logs 컨테이너 2>&1 >/dev/null` 처럼 **표준 에러만 따로** 받아 에러 알림을 만듭니다. '
     '그런데 `gateway` 컨테이너만 에러 알림이 한 건도 없고, 일반 로그 쪽에 `ERROR` 줄이 섞여 들어오며 줄 끝마다 `\\r` 이 붙어 있습니다.\n\n'
     '원인을 찾아 `gateway` 를 다시 만들어, 에러 줄은 **표준 에러로만**, 일반 줄은 표준 출력으로만 나오게 하세요. '
     '이름·이미지·명령·환경 변수(`GW_MODE`, `GW_REGION`)·재시작 정책·라벨은 지금과 같아야 합니다.',
     '`docker inspect` 로 이 컨테이너의 `Config.Tty` 를 보세요. `-t` 로 가상 터미널을 붙이면 컨테이너의 표준 출력과 표준 에러가 같은 터미널로 가서 하나로 합쳐 저장되고, '
     '터미널이 줄바꿈을 `\\r\\n` 으로 바꿉니다. 지금 설정은 `docker inspect` 의 `Config.Cmd`·`Config.Env`·`HostConfig.RestartPolicy`·`Config.Labels` 로 볼 수 있습니다.',
     "docker logs gateway 2>&1 >/dev/null | wc -l           # 0: 표준 에러로 온 줄이 없다\n"
     "docker logs gateway 2>/dev/null | head -2 | od -c       # ERROR 줄이 섞이고 \\r\\n\n"
     "docker inspect -f '{{.Config.Tty}} {{json .Config.Cmd}} {{json .Config.Env}} {{.HostConfig.RestartPolicy.Name}} {{json .Config.Labels}}' gateway\n"
     "R=$(docker inspect -f '{{range .Config.Env}}{{println .}}{{end}}' gateway | sed -n 's/^GW_REGION=//p')\n"
     "docker rm -f gateway\n"
     "docker run -d --name gateway --restart unless-stopped -l team=net -e GW_MODE=edge -e GW_REGION=$R alpine:3.19 \\\n"
     "  sh -c 'while :; do echo \"200 GET /health\"; echo \"ERROR upstream timeout\" >&2; sleep 1; done'\n"
     "sleep 2; docker logs gateway 2>&1 >/dev/null          # ERROR 줄만\n\n"
     "# -t 는 사람이 붙어서 쓰는 대화형 셸(-it)에 쓴다. 백그라운드 서비스(-d)에 붙이면 스트림 구분이 사라지고 \\r 이 섞인다\n"
     "# compose 에서는 tty: true 가 같은 효과다",
     S4,
     [chk('에러 줄은 표준 에러로만, 일반 줄은 표준 출력으로만 나온다',
          '[ "$(docker inspect -f "{{.State.Running}} {{.Config.Tty}}" gateway 2>/dev/null)" = "true false" ] || exit 1; '
          'for i in $(seq 1 16); do docker logs gateway 2>&1 >/dev/null | grep -q "^ERROR upstream timeout$" && break; sleep 0.25; done; '
          'docker logs gateway 2>&1 >/dev/null | grep -q "^ERROR upstream timeout$" && ! docker logs gateway 2>/dev/null | grep -q ERROR && '
          'docker logs gateway 2>/dev/null | grep -q "^200 GET /health$" && ! docker logs gateway 2>&1 | grep -q "$(printf "\\r")"'),
      chk('이름·이미지·명령·환경 변수·재시작 정책·라벨은 그대로다',
          '[ "$(docker inspect -f \'{{json .Config.Cmd}} {{.Config.Image}} {{.HostConfig.RestartPolicy.Name}} {{index .Config.Labels "team"}}\' gateway 2>/dev/null)" = "$(cat /tmp/work/.c4)" ] && '
          'e=$(docker inspect -f "{{range .Config.Env}}{{println .}}{{end}}" gateway) && echo "$e" | grep -qx "GW_MODE=edge" && echo "$e" | grep -qx "GW_REGION=$(cat /tmp/work/.r4)"')])

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    4: '''# 표준 에러로는 한 줄도 오지 않는다
docker logs gateway 2>&1 >/dev/null | wc -l

# Tty 가 true 다. 터미널(-t)을 붙이면 두 출력이 하나로 합쳐지고 줄 끝에 \\r 이 붙는다. 다시 만들 때 쓸 설정도 같이 읽는다
docker inspect -f '{{.Config.Tty}} {{.HostConfig.RestartPolicy.Name}}' gateway
docker inspect -f '{{json .Config.Cmd}}' gateway
docker inspect -f '{{json .Config.Env}} {{json .Config.Labels}}' gateway

''' + EX + '''# -t 만 빼고 읽은 설정 그대로 다시 만든다. PATH 는 이미지가 정한 값이라 적지 않는다
docker rm -f gateway
docker run -d --name gateway --restart unless-stopped -l team=net -e GW_MODE=edge -e GW_REGION=r23794 alpine:3.19 sh -c 'while :; do echo "200 GET /health"; echo "ERROR upstream timeout" >&2; sleep 1; done'
sleep 2

# 이제 ERROR 줄만 표준 에러로 온다
docker logs gateway 2>&1 >/dev/null

# -t 는 사람이 붙어서 쓰는 대화형 셸(-it)에 쓴다. 백그라운드 서비스(-d)에 붙이면 스트림 구분이 사라진다
# compose 에서는 tty: true 가 같은 효과다''',
})

if __name__ == '__main__':
    preview(b)
