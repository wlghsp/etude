import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1102: 도커 단원 32(컨테이너 다루기) 실습 — 1101 뒤에 둔다. 실습 6개(퀴즈 없음).
# 근거: 2026-12-07 Jiho "좋습니다. 진행"(약한 단원부터 실습 채우기, 도커 단원 32 는 12%).
# 샌드박스 docker(dind, docker 29.x, busybox 셸, jq·bash 없음). 단원 퀴즈 195·250(docker run 옵션 모음)을 손으로 한다.
# 비교한 세트: 743, 488(exec·rename·--volumes-from·--network container:), 1055, 1100(stop -t·pause·update·HUP·prune·종료 코드),
#   1101(--init·wait·events·stats·포트 주인·created 정리), 343(헬스체크·재시작 정책 퀴즈+실습).
#   겹치지 않게: --add-host, --read-only + --tmpfs, --user·--cap-drop, --env-file, --entrypoint 로 덮어 이미지 들여다보기, --restart on-failure:N 만 다룬다.
# 채점은 docker inspect 로 옵션을 확인한다. 정답은 /tmp/work/.* 에 남긴다(위협 모델 안).

def put(path, text):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"

PRE = ("docker rm -f -v $(docker ps -aq) >/dev/null 2>&1; docker rmi -f badapp >/dev/null 2>&1; rm -rf /tmp/work /tmp/*.txt; mkdir -p /tmp/work; "
       "docker image inspect alpine:3.19 >/dev/null 2>&1 || docker pull -q alpine:3.19 >/dev/null 2>&1; true\n")

def setup(body):
    return PRE + put('/tmp/work/.s.sh', 'set -e\ncd /tmp/work\n' + body) + ' && sh /tmp/work/.s.sh; rc=$?; rm -f /tmp/work/.s.sh; exit $rc'

LOOP = "while :; do sleep 1; done"

S1 = setup(r'''ip=10.$(( RANDOM % 200 + 20 )).$(( RANDOM % 250 + 1 )).$(( RANDOM % 250 + 2 ))
echo "$ip" > /tmp/work/.ip
echo "legacy-db 의 사내 주소: $ip" > /tmp/work/ticket.txt
''')
S2 = setup(r'''true
''')
S3 = setup(r'''true
''')
S4 = setup(r'''v=$(tr -dc a-z0-9 </dev/urandom | head -c 8)
printf 'APP_ENV=staging\nAPP_PORT=%s\nFEATURE_FLAGS=search,export\nAPP_TOKEN=%s\n' $(( RANDOM % 1000 + 8000 )) "$v" > /tmp/work/app.env
cp /tmp/work/app.env /tmp/work/.env
''')
S5 = setup(r'''p=$(printf '/srv/data\n/var/lib/app\n/opt/app/state\n' | shuf | head -1)-$(tr -dc a-z0-9 </dev/urandom | head -c 5)
mkdir -p /tmp/work/img && cd /tmp/work/img
cat > Dockerfile <<EOF
FROM alpine:3.19
RUN mkdir -p /etc/app && printf 'data_dir=$p\nlog_level=info\n' > /etc/app/app.conf
ENTRYPOINT ["sh", "-c", "echo 'fatal: cannot open data dir' >&2; exit 1"]
EOF
docker build -q -t badapp . >/dev/null
cd /tmp/work && rm -rf /tmp/work/img
echo $p > /tmp/work/.p
''')
S6 = setup(r'''true
''')

b = SetBuilder(1102, '도커 run 옵션 손연습: 이름에 주소 붙이기, 읽기 전용 루트와 tmpfs, 일반 사용자와 권한 빼기, 환경 변수 파일, 엔트리포인트 바꿔 들여다보기, 실패하면 N번만 다시',
               '퀴즈로 본 docker run 옵션을 진짜 도커로 씁니다. 컨테이너 안에서 이름을 주소로 풀게 하고, 루트 파일 시스템을 읽기 전용으로 두고 쓸 곳만 tmpfs 로 열고, '
               'root 가 아닌 사용자로 권한을 빼고 돌리고, 환경 변수를 파일로 넘기고, 바로 죽는 이미지의 엔트리포인트를 바꿔 속을 보고, 실패할 때만 정해진 횟수까지 다시 시작하게 합니다.',
               'docker', '도커', 32, 0, '🎛️',
               [{"title": "docker container run", "url": "https://docs.docker.com/reference/cli/docker/container/run/"},
                {"title": "Restart policies", "url": "https://docs.docker.com/engine/containers/start-containers-automatically/"},
                {"title": "Runtime privilege and Linux capabilities", "url": "https://docs.docker.com/engine/containers/run/#runtime-privilege-and-linux-capabilities"}], 1102)
b.use_case = '보안·운영 요구에 맞춰 docker run 옵션을 골라 컨테이너를 띄우고, 바로 죽는 이미지도 들여다볼 수 있어요.'

b.nt('컨테이너 안에서 이름을 사내 주소로 풀게 하기',
     '레거시 DB 는 DNS 에 등록돼 있지 않습니다. `/tmp/work/ticket.txt` 에 적힌 주소를 이름 `legacy-db` 로 쓸 수 있게, 컨테이너 `report` 를 `alpine:3.19` 로 계속 돌게 띄우세요. '
     '컨테이너 안에서 `getent hosts legacy-db` 가 그 주소를 돌려줘야 합니다. 이미지나 컨테이너 안의 파일을 직접 고치지 마세요.',
     '`docker run --add-host 이름:주소` 는 컨테이너의 `/etc/hosts` 에 한 줄을 넣어 줍니다. 계속 돌게 하려면 `sh -c "' + LOOP + '"` 를 명령으로 줍니다.',
     "cat /tmp/work/ticket.txt\nip=$(sed 's/.*: //' /tmp/work/ticket.txt)\n"
     "docker run -d --name report --add-host legacy-db:$ip alpine:3.19 sh -c '" + LOOP + "'\n"
     "docker exec report getent hosts legacy-db\n\n"
     "# /etc/hosts 를 exec 로 고치면 컨테이너를 다시 만들 때 사라진다. 옵션으로 주면 설정이 컨테이너 정의에 남는다\n"
     "# compose 에서는 extra_hosts 로 쓴다",
     S1,
     [chk('report 가 --add-host 로 legacy-db 를 그 주소로 푼다',
          'ip=$(cat /tmp/work/.ip); docker inspect -f "{{range .HostConfig.ExtraHosts}}{{println .}}{{end}}" report 2>/dev/null | grep -qx "legacy-db:$ip" && '
          '[ "$(docker exec report getent hosts legacy-db | cut -d" " -f1)" = "$ip" ]')])

b.nt('루트 파일 시스템은 읽기 전용, 쓸 곳만 tmpfs 로',
     '보안 점검에서 "컨테이너가 자기 파일 시스템을 고칠 수 없어야 한다" 는 요구가 나왔습니다. 컨테이너 `worker` 를 `alpine:3.19` 로 계속 돌게 띄우되\n\n'
     '- 루트 파일 시스템은 **읽기 전용**이고\n- 앱이 임시 파일을 쓰는 `/tmp` 만 메모리(tmpfs)로 쓸 수 있게 하세요.',
     '`--read-only` 는 루트를 읽기 전용으로 마운트합니다. 쓸 곳은 `--tmpfs /tmp` 로 엽니다. 확인은 `docker exec worker touch /etc/x`(실패해야 함), `docker exec worker touch /tmp/x`(성공해야 함).',
     "docker run -d --name worker --read-only --tmpfs /tmp alpine:3.19 sh -c '" + LOOP + "'\n"
     "docker exec worker touch /etc/x; echo rc=$?\ndocker exec worker touch /tmp/x; echo rc=$?\n\n"
     "# 침입자가 바이너리를 바꿔치기하거나 도구를 내려받아 두기 어렵게 만든다\n"
     "# 쓰기가 필요한 곳(로그·캐시)은 tmpfs 나 볼륨으로 따로 연다",
     S2,
     [chk('worker 루트가 읽기 전용이고 /tmp 는 tmpfs 다',
          '[ "$(docker inspect -f "{{.HostConfig.ReadonlyRootfs}} {{.State.Running}}" worker 2>/dev/null)" = "true true" ] && docker inspect -f "{{range \\$k, \\$v := .HostConfig.Tmpfs}}{{\\$k}}{{end}}" worker | grep -qx /tmp'),
      chk('실제로 /etc 에는 못 쓰고 /tmp 에는 쓴다',
          '! docker exec worker touch /etc/probe 2>/dev/null && docker exec worker touch /tmp/probe')])

b.nt('root 가 아닌 사용자로, 권한을 모두 빼고 돌리기',
     '컨테이너 `api` 를 `alpine:3.19` 로 계속 돌게 띄우되 **UID 1000, GID 1000** 으로 돌리고, 리눅스 권한(capability)을 **모두** 빼세요. 다만 낮은 포트를 열어야 해서 `NET_BIND_SERVICE` 하나만 다시 넣습니다.',
     '`--user 1000:1000`, `--cap-drop ALL`, `--cap-add NET_BIND_SERVICE`. 확인은 `docker exec api id` 와 `docker inspect -f "{{.HostConfig.CapDrop}} {{.HostConfig.CapAdd}}" api`.',
     "docker run -d --name api --user 1000:1000 --cap-drop ALL --cap-add NET_BIND_SERVICE alpine:3.19 sh -c '" + LOOP + "'\n"
     "docker exec api id\ndocker inspect -f '{{.HostConfig.CapDrop}} {{.HostConfig.CapAdd}}' api\n\n"
     "# 컨테이너의 root 는 기본으로 여러 권한(chown·net_raw 등)을 가진다. 필요 없는 것은 빼 두면 탈출·악용 범위가 줄어든다\n"
     "# 이미지가 root 로 파일을 만들어 두었다면 --user 로 바꿨을 때 쓰기 권한 문제가 날 수 있다",
     S3,
     [chk('api 가 1000:1000 으로 돈다',
          '[ "$(docker exec api id -u 2>/dev/null) $(docker exec api id -g 2>/dev/null)" = "1000 1000" ]'),
      chk('권한은 모두 빼고 NET_BIND_SERVICE 만 넣었다',
          '[ "$(docker inspect -f "{{.HostConfig.Privileged}}" api)" = false ] && docker inspect -f "{{.HostConfig.CapDrop}}" api | grep -qiE "\\[(cap_)?all\\]" && docker inspect -f "{{.HostConfig.CapAdd}}" api | grep -qiE "^\\[(cap_)?net_bind_service\\]$"')])

b.nt('환경 변수를 파일로 넘기기',
     '`/tmp/work/app.env` 에 앱 설정이 `이름=값` 으로 들어 있습니다(토큰 포함). 명령줄에 값을 하나하나 적으면 셸 기록에 토큰이 남으니, 이 **파일을 그대로 넘겨** 컨테이너 `app` 을 `alpine:3.19` 로 계속 돌게 띄우세요.',
     '`docker run --env-file 파일` 은 파일의 줄마다 환경 변수를 넣습니다. 확인은 `docker exec app env`.',
     "docker run -d --name app --env-file /tmp/work/app.env alpine:3.19 sh -c '" + LOOP + "'\n"
     "docker exec app env | grep ^APP_\n\n"
     "# -e 로 값을 적으면 셸 기록(history)과 ps 에 보인다. env-file 은 파일 권한으로 지킬 수 있다\n"
     "# 그래도 docker inspect 에는 값이 그대로 보이니 진짜 비밀은 시크릿(파일 마운트)으로 넘긴다",
     S4,
     [chk('파일의 네 변수가 모두 같은 값으로 들어갔다',
          'e=$(docker exec app env 2>/dev/null) && [ -n "$e" ] && while IFS= read -r l; do echo "$e" | grep -qxF "$l" || exit 1; done < /tmp/work/.env')])

b.nt('바로 죽는 이미지의 엔트리포인트를 바꿔 속 들여다보기',
     '`badapp` 이미지는 실행하자마자 `fatal: cannot open data dir` 을 찍고 죽습니다. 이미지 안 설정 파일 `/etc/app/app.conf` 에 적힌 데이터 디렉터리(`data_dir=` 값)를 알아내 `/tmp/datadir.txt` 에 경로만 쓰세요.',
     '엔트리포인트가 바로 끝나니 `docker run badapp cat …` 은 안 됩니다(명령이 엔트리포인트 뒤에 인자로 붙음). `docker run --rm --entrypoint cat badapp /etc/app/app.conf` 처럼 엔트리포인트를 바꿉니다.',
     "docker run --rm badapp; echo rc=$?\n"
     "docker run --rm --entrypoint cat badapp /etc/app/app.conf\n"
     "docker run --rm --entrypoint cat badapp /etc/app/app.conf | sed -n 's/^data_dir=//p' > /tmp/datadir.txt\ncat /tmp/datadir.txt\n\n"
     "# ENTRYPOINT 가 있으면 docker run 뒤의 명령은 그 인자로 붙는다. 셸로 들어가려면 --entrypoint sh 를 쓴다\n"
     "# docker create 후 docker cp 로 파일만 꺼내는 방법도 있다(컨테이너를 실행하지 않음)",
     S5,
     [chk('데이터 디렉터리를 찾았다', '[ "$(tr -d "[:space:]" < /tmp/datadir.txt)" = "$(cat /tmp/work/.p)" ]')])

b.nt('실패할 때만 정해진 횟수까지 다시 시작하기',
     '배치 작업 `sync` 는 네트워크가 흔들리면 실패(종료 코드 1)합니다. 성공하면 다시 돌 필요가 없고, 실패하면 **최대 3번까지만** 다시 시도해야 합니다. '
     '`alpine:3.19` 로 `sh -c "echo syncing; exit 1"` 을 돌리는 컨테이너 `sync` 를 그렇게 띄우세요(이 연습에서는 늘 실패합니다).',
     '재시작 정책 `--restart on-failure:3` 은 0 이 아닌 코드로 끝났을 때만, 최대 3번 다시 시작합니다. 몇 번 다시 시작했는지는 `docker inspect -f "{{.RestartCount}}" sync`.',
     "docker run -d --name sync --restart on-failure:3 alpine:3.19 sh -c 'echo syncing; exit 1'\n"
     "sleep 5; docker inspect -f '{{.HostConfig.RestartPolicy.Name}}:{{.HostConfig.RestartPolicy.MaximumRetryCount}} {{.RestartCount}} {{.State.Status}}' sync\n"
     "docker logs sync\n\n"
     "# always 는 성공해도 다시 시작하고, unless-stopped 는 사람이 멈춘 것만 존중한다. 끝나야 하는 작업에는 on-failure 가 맞다\n"
     "# 재시도 사이 간격은 100ms 부터 두 배씩 늘어난다",
     S6,
     [chk('sync 의 재시작 정책이 on-failure:3 이다',
          '[ "$(docker inspect -f "{{.HostConfig.RestartPolicy.Name}}:{{.HostConfig.RestartPolicy.MaximumRetryCount}}" sync 2>/dev/null)" = "on-failure:3" ]'),
      chk('세 번 다시 시도하고 멈췄다',
          'for i in 1 2 3 4 5 6 7 8; do [ "$(docker inspect -f "{{.RestartCount}} {{.State.Status}}" sync)" = "3 exited" ] && exit 0; sleep 1; done; exit 1')])

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    1: '''# 적힌 주소를 본다
cat /tmp/work/ticket.txt

''' + EX + '''# --add-host 이름:주소 로 띄운다. sleep 은 컨테이너를 계속 돌게 하려는 것이다
docker run -d --name report --add-host legacy-db:10.45.12.34 alpine:3.19 sleep 100000
docker exec report getent hosts legacy-db

# /etc/hosts 를 exec 로 고치면 컨테이너를 다시 만들 때 사라진다. 옵션으로 주면 설정이 컨테이너 정의에 남는다
# compose 에서는 extra_hosts 로 쓴다''',
})

if __name__ == '__main__':
    preview(b)
