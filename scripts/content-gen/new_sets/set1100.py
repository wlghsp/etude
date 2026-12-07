import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1100: 도커 단원 32(컨테이너 다루기) 실습 — 1055 뒤에 둔다. 실습 6개(퀴즈 없음).
# 근거: 2026-12-07 Jiho "좋습니다. 진행"(약한 단원부터 실습 채우기, 도커 단원 32 는 12%: 퀴즈 10세트, 실습 743·488·1055).
#   번호 1100~1149 는 이 작업용(코디네이터 2026-12-07).
# 샌드박스 docker(dind, docker 29.x, busybox 셸, jq·bash 없음): 단원 퀴즈 171·244(상태·종료 신호), 191·249(rename·update·재시작 정책), 203·252(cp·restart·kill·rm)를 손으로 한다.
# 비교한 세트: 743(cp·logs 스트림·ps since·OOM·update 메모리·rm -v), 488(exec -u·-w·-e·rename·--volumes-from·--network container:),
#   1055(로그 파일 비우기·디버그 컨테이너·레이어 비밀·공유 레이어·재시작 반복 멈추기), 478(수명주기 퀴즈+실습).
#   겹치지 않게: 종료 유예 시간(stop -t), pause·unpause, 실행 중 update(재시작 정책·CPU·pids), SIGHUP 으로 설정 다시 읽기,
#   라벨로 고른 정리(prune --filter), 종료 코드로 실패한 작업 찾기만 다룬다.
# 이미지는 alpine:3.19 만 쓴다. 정답은 /tmp/work/.* 에 남긴다(학습자가 root 라 읽을 수 있지만 위협 모델 안이다).

def put(path, text):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"

PRE = ("docker rm -f -v $(docker ps -aq) >/dev/null 2>&1; rm -rf /tmp/work /tmp/*.txt; mkdir -p /tmp/work; "
       "docker image inspect alpine:3.19 >/dev/null 2>&1 || docker pull -q alpine:3.19 >/dev/null 2>&1; true\n")

def setup(body):
    return PRE + put('/tmp/work/.s.sh', 'set -e\ncd /tmp/work\n' + body) + ' && sh /tmp/work/.s.sh; rc=$?; rm -f /tmp/work/.s.sh; exit $rc'

# 1: TERM 을 받으면 정리에 12~14초 걸리는 컨테이너
S1 = setup(r'''t=$(( 12 + RANDOM % 3 ))
docker run -d --name writer alpine:3.19 sh -c "trap 'echo flushing; sleep $t; echo flush done; exit 0' TERM; echo started; while :; do sleep 1; done" >/dev/null
docker inspect -f '{{.Id}}' writer > /tmp/work/.id
sleep 1
''')
# 2: CPU 를 쓰는 encoder(돌고 있음), 잠시 얼려 둔 transcoder(paused)
S2 = setup(r'''docker run -d --name encoder alpine:3.19 sh -c 'while :; do :; done' >/dev/null
docker run -d --name transcoder alpine:3.19 sh -c 'while :; do sleep 1; done' >/dev/null
docker pause transcoder >/dev/null
for c in encoder transcoder; do docker inspect -f '{{.Id}} {{.State.StartedAt}}' $c; done > /tmp/work/.ids
''')
# 3: 재시작 정책 없이 뜬 api
S3 = setup(r'''docker run -d --name api alpine:3.19 sh -c 'while :; do sleep 1; done' >/dev/null
docker inspect -f '{{.Id}} {{.State.StartedAt}}' api > /tmp/work/.id
''')
# 4: SIGHUP 을 받으면 /etc/app.conf 를 다시 읽는 web
S4 = setup(r'''want=$(printf 'debug\nwarn\nerror\n' | shuf | head -1)
echo $want > /tmp/work/.want; echo $want > /tmp/work/want
cat > /tmp/work/run.sh <<'EOF'
load() { . /etc/app.conf; echo "loaded level=$level"; }
reload() { . /etc/app.conf; echo "reloaded level=$level"; }
trap reload HUP
load
while :; do sleep 1 & wait $!; done
EOF
docker create --name web alpine:3.19 sh /run.sh >/dev/null
echo 'level=info' > /tmp/work/app.conf
docker cp /tmp/work/run.sh web:/run.sh
docker cp /tmp/work/app.conf web:/etc/app.conf
rm -f /tmp/work/run.sh /tmp/work/app.conf
docker start web >/dev/null
sleep 1
docker inspect -f '{{.Id}} {{.State.StartedAt}}' web > /tmp/work/.id
''')
# 5: 라벨이 붙은 끝난 컨테이너들
S5 = setup(r'''for i in 1 2 3; do docker run --name qa-job$i --label team=qa alpine:3.19 true; done
for i in 1 2; do docker run --name dev-job$i --label team=dev alpine:3.19 true; done
docker run --name scratch1 alpine:3.19 true
docker run -d --name qa-live --label team=qa alpine:3.19 sh -c 'while :; do sleep 1; done' >/dev/null
for c in dev-job1 dev-job2 scratch1 qa-live; do docker inspect -f '{{.Id}}' $c; done > /tmp/work/.keep
''')
# 6: 일곱 작업 중 몇 개가 0 이 아닌 코드로 끝났다
S6 = setup(r'''set -- 0 0 1 2 3 137 0 4
names="extract load notify report resize thumb sync"
: > /tmp/work/.fail
for n in $names; do
  i=$(( RANDOM % 8 + 1 )); eval "c=\${$i}"
  docker run --name job-$n alpine:3.19 sh -c "echo run $n; exit $c" >/dev/null 2>&1 || true
  [ "$c" != 0 ] && echo "job-$n $c" >> /tmp/work/.fail || true
done
[ -s /tmp/work/.fail ] || { docker run --name job-retry alpine:3.19 sh -c 'echo run retry; exit 5' >/dev/null 2>&1 || true; echo "job-retry 5" >> /tmp/work/.fail; }
sort /tmp/work/.fail -o /tmp/work/.fail
''')

b = SetBuilder(1100, '도커 컨테이너 다루기 손연습 3: 정리할 시간 주고 멈추기, 얼렸다 풀기, 실행 중 설정 바꾸기, 신호로 설정 다시 읽기, 라벨로 골라 정리, 실패한 작업 찾기',
               '퀴즈로 본 컨테이너 상태와 신호를 진짜 도커로 다룹니다. 종료 신호를 받고 정리하는 컨테이너에 시간을 넉넉히 주고 멈추고, 지우지 않고 얼렸다 풀고, '
               '다시 만들지 않고 재시작 정책과 자원 한도를 바꾸고, SIGHUP 으로 설정만 다시 읽히고, 라벨로 골라 끝난 컨테이너를 정리하고, 종료 코드로 실패한 작업을 찾습니다.',
               'docker', '도커', 32, 0, '🛑',
               [{"title": "docker container stop", "url": "https://docs.docker.com/reference/cli/docker/container/stop/"},
                {"title": "docker container update", "url": "https://docs.docker.com/reference/cli/docker/container/update/"},
                {"title": "docker container kill", "url": "https://docs.docker.com/reference/cli/docker/container/kill/"},
                {"title": "docker container prune", "url": "https://docs.docker.com/reference/cli/docker/container/prune/"}], 1100)
b.use_case = '컨테이너를 멈추고, 얼리고, 다시 만들지 않고 설정을 바꾸고, 실패한 작업을 종료 코드로 찾는 일을 직접 할 수 있어요.'

b.nt('정리할 시간을 주고 멈추기',
     '`writer` 컨테이너는 종료 신호(SIGTERM)를 받으면 버퍼를 디스크에 쓰느라 **10초 넘게** 걸린 뒤 `flush done` 을 찍고 스스로 끝납니다. '
     '그냥 `docker stop writer` 하면 10초 뒤 강제 종료(SIGKILL)되어 데이터가 날아갑니다. `writer` 가 정리를 끝내고 **종료 코드 0** 으로 멈추게 하세요. 지우지 마세요.',
     '`docker stop` 은 SIGTERM 을 보내고 기본 10초를 기다린 뒤 SIGKILL 을 보냅니다. 기다리는 시간은 `-t`(`--timeout`) 로 늘립니다.',
     "docker stop -t 30 writer\ndocker inspect -f '{{.State.Status}} {{.State.ExitCode}}' writer\ndocker logs writer\n\n"
     "# 기본 10초에 SIGKILL 을 받으면 종료 코드가 137(128+9)이 된다\n"
     "# 늘 오래 걸리는 앱이면 만들 때 --stop-timeout 으로 기본값을 바꿔 둔다(compose 는 stop_grace_period)",
     S1,
     [chk('같은 writer 가 정리를 끝내고 종료 코드 0 으로 멈췄다',
          '[ "$(docker inspect -f "{{.Id}}" writer 2>/dev/null)" = "$(cat /tmp/work/.id)" ] && [ "$(docker inspect -f "{{.State.Status}} {{.State.ExitCode}}" writer)" = "exited 0" ] && docker logs writer 2>&1 | grep -qx "flush done"')])

b.nt('지우지 않고 얼렸다 풀기',
     '`encoder` 가 CPU 를 다 쓰고 있어 잠깐 멈춰야 합니다. 하지만 메모리에 든 작업을 잃으면 안 되니 **멈추거나(stop) 다시 시작하지 말고 얼리세요**. '
     '반대로 어제 얼려 둔 `transcoder` 는 다시 돌게 풀어 주세요.',
     '`docker pause` 는 cgroup freezer 로 프로세스를 그대로 얼리고, `docker unpause` 로 이어서 돌립니다. 상태는 `docker ps -a --format "{{.Names}} {{.Status}}"` 로 봅니다.',
     "docker pause encoder\ndocker unpause transcoder\ndocker ps -a --format '{{.Names}} {{.Status}}'\n\n"
     "# pause 는 프로세스에 신호를 보내지 않는다. 앱은 얼었다는 것을 모르고, 풀리면 그 자리에서 이어서 돈다\n"
     "# stop 은 프로세스를 끝내므로 메모리의 상태가 사라진다",
     S2,
     [chk('encoder 는 얼어 있고 transcoder 는 돌며, 둘 다 처음 시작한 그대로다',
          '[ "$(for c in encoder transcoder; do docker inspect -f "{{.Id}} {{.State.StartedAt}}" $c 2>/dev/null; done)" = "$(cat /tmp/work/.ids)" ] && '
          '[ "$(docker inspect -f "{{.State.Status}}" encoder) $(docker inspect -f "{{.State.Status}}" transcoder)" = "paused running" ]')])

b.nt('다시 만들지 않고 재시작 정책과 자원 한도 바꾸기',
     '`api` 는 재시작 정책 없이 떠 있어 서버가 재부팅되면 살아나지 않습니다. 컨테이너를 **다시 만들거나 재시작하지 말고** 다음을 바꾸세요.\n\n'
     '- 재시작 정책: `unless-stopped`\n- CPU: `0.5` 개(`--cpus` 기준)\n- 프로세스 수 한도(pids): `100`',
     '`docker update` 는 실행 중인 컨테이너의 재시작 정책과 자원 한도를 바꿉니다. `docker update --help` 에서 옵션 이름을 찾고, `docker inspect -f "{{.HostConfig.RestartPolicy.Name}} {{.HostConfig.NanoCpus}} {{.HostConfig.PidsLimit}}" api` 로 확인합니다.',
     "docker update --restart unless-stopped --cpus 0.5 --pids-limit 100 api\n"
     "docker inspect -f '{{.HostConfig.RestartPolicy.Name}} {{.HostConfig.NanoCpus}} {{.HostConfig.PidsLimit}}' api\n\n"
     "# 포트·볼륨·환경 변수·이미지는 update 로 못 바꾼다. 그런 것은 컨테이너를 다시 만들어야 한다\n"
     "# --cpus 0.5 는 NanoCpus 500000000 으로 저장된다",
     S3,
     [chk('같은 api 가 재시작 없이 돌고 있다',
          '[ "$(docker inspect -f "{{.Id}} {{.State.StartedAt}}" api 2>/dev/null)" = "$(cat /tmp/work/.id)" ] && [ "$(docker inspect -f "{{.State.Running}} {{.RestartCount}}" api)" = "true 0" ]'),
      chk('재시작 정책·CPU·pids 한도가 바뀌었다',
          '[ "$(docker inspect -f "{{.HostConfig.RestartPolicy.Name}} {{.HostConfig.NanoCpus}} {{.HostConfig.PidsLimit}}" api)" = "unless-stopped 500000000 100" ]')])

b.nt('신호를 보내 설정만 다시 읽히기',
     '`web` 은 SIGHUP 을 받으면 `/etc/app.conf` 를 다시 읽고 `reloaded level=…` 을 찍습니다. 로그 수준을 `/tmp/work/want` 에 적힌 값으로 바꾸세요. '
     '컨테이너 안 `/etc/app.conf` 의 `level=` 줄을 고치고, **재시작하지 말고** 신호로 다시 읽히세요.',
     '`docker exec web sed -i …` 나 `docker cp` 로 파일을 고칩니다. 신호는 `docker kill -s HUP web` 으로 보냅니다(기본 신호는 SIGKILL 이니 `-s` 로 신호를 꼭 고릅니다).',
     "docker exec web sed -i \"s/^level=.*/level=$(cat /tmp/work/want)/\" /etc/app.conf\n"
     "docker kill -s HUP web\nsleep 1; docker logs web\n\n"
     "# nginx·haproxy 등 많은 데몬이 SIGHUP 으로 설정을 다시 읽는다. 연결을 끊지 않고 설정만 바꿀 때 쓴다\n"
     "# docker kill 은 기본 신호가 SIGKILL 이라 -s 를 꼭 준다",
     S4,
     [chk('재시작 없이 같은 web 이 돌고 있다',
          '[ "$(docker inspect -f "{{.Id}} {{.State.StartedAt}}" web 2>/dev/null)" = "$(cat /tmp/work/.id)" ] && [ "$(docker inspect -f "{{.State.Running}} {{.RestartCount}}" web)" = "true 0" ]'),
      chk('바꾼 수준을 신호로 다시 읽었다',
          'docker logs web 2>&1 | grep -qx "reloaded level=$(cat /tmp/work/.want)" && docker exec web grep -qx "level=$(cat /tmp/work/.want)" /etc/app.conf')])

b.nt('라벨로 골라 끝난 컨테이너만 정리하기',
     'QA 팀(`team=qa` 라벨)이 남긴 **끝난(exited)** 컨테이너만 지우세요. 다른 팀(`team=dev`)이나 라벨 없는 컨테이너, 지금 돌고 있는 QA 컨테이너(`qa-live`)는 남겨야 합니다.',
     '`docker container prune` 은 멈춘 컨테이너만 지우고 `--filter label=키=값` 으로 고를 수 있습니다. 지우기 전에 `docker ps -a --filter label=team=qa --filter status=exited` 로 대상을 확인하세요.',
     "docker ps -a --filter label=team=qa --filter status=exited --format '{{.Names}}'\n"
     "docker container prune -f --filter label=team=qa\ndocker ps -a --format '{{.Names}} {{.Status}} {{.Labels}}'\n\n"
     "# prune 은 돌고 있는 컨테이너를 지우지 않는다. 라벨 없이 prune 하면 모든 팀의 멈춘 컨테이너가 사라진다\n"
     "# 같은 일: docker rm $(docker ps -aq --filter label=team=qa --filter status=exited)",
     S5,
     [chk('team=qa 의 끝난 컨테이너가 없다', '[ -z "$(docker ps -aq --filter label=team=qa --filter status=exited)" ]'),
      chk('dev·라벨 없는·qa-live 컨테이너는 그대로다',
          '[ "$(for c in dev-job1 dev-job2 scratch1 qa-live; do docker inspect -f "{{.Id}}" $c 2>/dev/null; done)" = "$(cat /tmp/work/.keep)" ]')])

b.nt('종료 코드로 실패한 작업 찾기',
     '밤사이 `job-` 으로 시작하는 작업 컨테이너들이 돌고 끝났습니다. **0 이 아닌 종료 코드**로 끝난 작업만 `이름 종료코드` 꼴로 한 줄씩, 이름순으로 `/tmp/failed.txt` 에 쓰세요.',
     '`docker ps -a --filter name=job- --format "{{.Names}} {{.Status}}"` 의 Status 에 `Exited (코드)` 가 보입니다. 정확한 값은 `docker inspect -f "{{.State.ExitCode}}" 이름` 입니다.',
     "for c in $(docker ps -a --filter name=job- --format '{{.Names}}'); do\n"
     "  code=$(docker inspect -f '{{.State.ExitCode}}' $c); [ \"$code\" != 0 ] && echo \"$c $code\"\ndone | sort > /tmp/failed.txt\ncat /tmp/failed.txt\n\n"
     "# 137 은 SIGKILL(OOM 이나 stop 시간 초과), 143 은 SIGTERM 으로 끝난 것이다(128+신호 번호)\n"
     "# docker ps -a --filter exited=1 처럼 종료 코드 하나로 거를 수도 있다",
     S6,
     [chk('실패한 작업과 종료 코드를 모두 맞게 적었다', '[ "$(grep . /tmp/failed.txt 2>/dev/null | tr -s " ")" = "$(cat /tmp/work/.fail)" ]')])

if __name__ == '__main__':
    preview(b)
