import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1120: 도커 단원 35(Compose와 운영) 실습 4 — 1106 뒤에 둔다. 실습 4개(퀴즈 없음).
# 근거: 2026-12-07 Jiho "좋습니다. 진행"(약한 단원부터) + 결정 카드 "계속 (겹침 피해 천천히)". 단원 35 는 실습 25.4%.
# 비교한 세트: 237·552·745·1056·1106(단원 35 실습 전부), 531(시작 실패), 532·1102(docker run 으로 읽기 전용·cap-drop·비루트·재시작 정책),
#   1106 Q3(stop_grace_period: TERM 을 받고 오래 정리하는 서비스). 겹치지 않게: 앱이 TERM 이 아닌 다른 신호로만 깔끔히 끝날 때 stop_signal,
#   파일 열기 한도(ulimits nofile), 프로세스 수 한도(pids_limit), 볼륨 없는 컨테이너 안 파일을 compose cp 로 꺼내기를 다룬다.
# 샌드박스 docker(dind, Compose v5). 이미지는 alpine:3.19 만 쓴다. 값은 실행마다 무작위이고 정답은 /tmp/work/.* 에 남긴다.

def put(path, text):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"

PRE = ("docker rm -f -v $(docker ps -aq) >/dev/null 2>&1; docker network prune -f >/dev/null 2>&1; docker volume prune -af >/dev/null 2>&1; "
       "rm -rf /tmp/work /tmp/*.txt; mkdir -p /tmp/work; "
       "docker image inspect alpine:3.19 >/dev/null 2>&1 || docker pull -q alpine:3.19 >/dev/null 2>&1; true\n")

def setup(body):
    return PRE + put('/tmp/work/.s.sh', 'set -e\ncd /tmp/work\n' + body) + ' && sh /tmp/work/.s.sh; rc=$?; rm -f /tmp/work/.s.sh; exit $rc'

def cid(d, svc):
    return f'$(cd {d} && docker compose ps -aq {svc} 2>/dev/null | head -1)'

def insp(d, svc, fmt):
    return f'"$(docker inspect -f \'{fmt}\' {cid(d, svc)} 2>/dev/null)"'

# 1: QUIT 를 받아야 버퍼를 비우고 끝나는 수집기
S1 = setup(r'''mkdir -p q1 && cd q1
cat > README <<'EOF'
collector 운영 메모
- 받은 이벤트를 메모리 버퍼에 모아 둡니다.
- SIGQUIT 를 받으면 버퍼를 /data/spool 에 비우고 "flushed" 를 남긴 뒤 바로 끝납니다.
- SIGTERM 에는 아무것도 하지 않습니다(옛 버전 호환). 컨테이너를 멈추면 10초 뒤 강제 종료되고 버퍼가 사라집니다.
EOF
cat > compose.yaml <<'EOF'
services:
  collector:
    image: alpine:3.19
    volumes:
      - spool:/data
    command: ["sh", "-c", "trap 'echo flushed $$(date +%s) >> /data/spool; exit 0' QUIT; trap '' TERM; echo started; while :; do sleep 1; done"]
volumes:
  spool:
EOF
docker compose up -d >/dev/null 2>&1
''')
# 2: 파일 열기 한도를 옛 템플릿에서 1024 로 복사해 왔다
S2 = setup(r'''mkdir -p q2 && cd q2
cat > compose.yaml <<'EOF'
services:
  gateway:
    image: alpine:3.19
    init: true
    ulimits:
      nofile:
        soft: 1024
        hard: 1024
    command: ["sh", "-c", "n=$$(ulimit -n); if [ $$n -lt 8192 ]; then echo \"FATAL: open files limit $$n is below 8192 (too many open files under load)\"; exit 1; fi; echo \"gateway ready, nofile=$$n\"; sleep 3600"]
EOF
docker compose up -d >/dev/null 2>&1 || true
''')
# 3: 버그로 프로세스를 끝없이 만드는 worker
S3 = setup(r'''mkdir -p q3 && cd q3
cat > compose.yaml <<'EOF'
services:
  worker:
    image: alpine:3.19
    init: true
    command: ["sh", "-c", "echo worker up; (i=0; while [ $$i -lt 150 ]; do i=$$((i+1)); sleep 3600 & sleep 0.2; done) & exec sleep 3600"]
  api:
    image: alpine:3.19
    init: true
    command: ["sleep", "3600"]
EOF
docker compose up -d >/dev/null 2>&1
''')
# 4: 볼륨 없이 컨테이너 안에만 만든 리포트
S4 = setup(r'''tag=$(tr -dc a-z0-9 </dev/urandom | head -c 8)
mkdir -p q4 && cd q4
cat > compose.yaml <<EOF
services:
  report:
    image: alpine:3.19
    init: true
    command: ["sh", "-c", "mkdir -p /out; i=0; while [ \$\$i -lt 200 ]; do i=\$\$((i+1)); echo \"\$\$i,$tag,\$\$((i * 37 % 1000))\"; done > /out/daily-$tag.csv; echo report written; sleep 3600"]
EOF
docker compose up -d >/dev/null 2>&1
i=0; until docker compose exec report test -s /out/daily-$tag.csv 2>/dev/null || [ $i -ge 30 ]; do i=$((i+1)); sleep 0.3; done
docker compose exec report cat /out/daily-$tag.csv | md5sum | cut -d' ' -f1 > /tmp/work/.md5_4
docker inspect -f '{{.State.StartedAt}}' $(docker compose ps -q report) > /tmp/work/.start4
''')

b = SetBuilder(1120, 'Compose 운영 실습 4: 다른 신호로 끝나는 앱, 파일 열기 한도, 프로세스 수 한도, 컨테이너 안 파일 꺼내기',
               'Compose 서비스가 운영에서 부딪히는 한계와 끝내는 방법을 다룹니다. TERM 이 아닌 신호로만 깔끔히 끝나는 앱에 stop_signal 을 주고, 옛 템플릿에서 복사된 파일 열기 한도를 올리고, '
               '프로세스를 끝없이 만드는 서비스에 프로세스 수 한도를 걸고, 볼륨 없이 컨테이너 안에만 만든 리포트를 재시작 없이 꺼냅니다.',
               'docker', '도커', 35, 0, '🧰',
               [{"title": "Compose file: services (stop_signal, ulimits, pids_limit)", "url": "https://docs.docker.com/reference/compose-file/services/"},
                {"title": "docker compose cp", "url": "https://docs.docker.com/reference/cli/docker/compose/cp/"},
                {"title": "docker compose stop", "url": "https://docs.docker.com/reference/cli/docker/compose/stop/"}], 1120)
b.use_case = '배포 때마다 데이터가 날아가는 서비스, too many open files 로 죽는 서비스, 프로세스를 끝없이 만드는 서비스를 Compose 설정으로 막을 수 있어요.'

b.nt('멈출 때마다 버퍼가 날아가는 수집기',
     '`/tmp/work/q1` 의 `collector` 는 멈출 때마다 10초를 기다리다 강제로 끝나고, 메모리에 모아 둔 이벤트가 사라집니다. `README` 를 읽고 '
     '`docker compose stop` 으로 멈출 때 **수집기가 버퍼를 비우고 스스로 바로 끝나게** compose.yaml 을 고쳐 다시 올려 두세요.',
     'Compose 는 서비스를 멈출 때 기본으로 SIGTERM 을 보내고, `stop_grace_period`(기본 10초) 안에 안 끝나면 SIGKILL 합니다. 보낼 신호는 서비스의 `stop_signal` 로 바꿉니다. '
     '고친 뒤 `docker compose up -d` 로 다시 만들어야 적용됩니다. 결과는 볼륨 안 `/data/spool` 에 남습니다.',
     "cd /tmp/work/q1\ncat README\n"
     "sed -i 's/^    image: alpine:3.19/    image: alpine:3.19\\n    stop_signal: SIGQUIT/' compose.yaml\n"
     "docker compose up -d\n"
     "time docker compose stop          # 1초 안에 끝난다\n"
     "docker compose run --rm --no-deps -T --entrypoint cat collector /data/spool   # flushed ...\n"
     "docker compose start\n\n"
     "# 앱이 TERM 을 무시하면 grace 시간 내내 기다렸다 KILL 되어 정리 코드가 돌 기회가 없다. nginx(QUIT 로 우아한 종료)처럼 신호가 다른 앱은 stop_signal 로 맞춘다\n"
     "# 셸 스크립트가 PID 1 이면 신호 처리기를 직접 달지 않는 한 TERM 이 무시된다. init: true 나 exec 로 실제 프로세스가 신호를 받게 한다",
     S1,
     [chk('collector 의 멈춤 신호가 SIGQUIT 다',
          f'[ {insp("/tmp/work/q1", "collector", "{{.Config.StopSignal}}")} = SIGQUIT ]'),
      chk('stop 하면 3초 안에 끝나고 버퍼를 비운 흔적이 남는다',
          'cd /tmp/work/q1 && c=$(docker compose ps -q collector) && [ -n "$c" ] && v=$(docker inspect -f "{{range .Mounts}}{{.Name}}{{end}}" $c) && '
          'n0=$(docker run --rm -v $v:/data alpine:3.19 sh -c "grep -c flushed /data/spool 2>/dev/null || true"); s=$(date +%s); docker compose stop -t 8 collector >/dev/null 2>&1; e=$(date +%s); '
          'n1=$(docker run --rm -v $v:/data alpine:3.19 sh -c "grep -c flushed /data/spool 2>/dev/null || true"); docker compose start collector >/dev/null 2>&1; '
          '[ $((e - s)) -le 3 ] && [ "${n1:-0}" -gt "${n0:-0}" ]')])

b.nt('too many open files 로 시작하자마자 죽는 게이트웨이',
     '`/tmp/work/q2` 의 `gateway` 가 뜨자마자 끝납니다. 로그를 보고 원인을 찾아, 이 서비스의 **파일 열기 한도(soft·hard 모두)를 8192** 으로 올려 '
     'gateway 가 계속 떠 있게 하세요. 다른 서비스나 호스트 설정은 바꾸지 않습니다.',
     '`docker compose logs gateway` 에 이유가 있습니다. 컨테이너의 한도는 서비스의 `ulimits:` 아래 `nofile:` 의 `soft`·`hard` 로 정합니다. '
     '컨테이너 안에서 `ulimit -n` 으로 확인합니다.',
     "cd /tmp/work/q2\ndocker compose logs gateway\n"
     "sed -i 's/soft: 1024/soft: 8192/; s/hard: 1024/hard: 8192/' compose.yaml\n"
     "docker compose up -d\nsleep 1; docker compose ps; docker compose exec gateway sh -c 'ulimit -n'\n\n"
     "# 실제 서버에서는 65536 이상도 흔하다. 컨테이너에 줄 수 있는 최댓값은 Docker 데몬(호스트)의 한도를 넘지 못한다\n"
     "# 연결 하나가 파일 하나(소켓)를 쓰므로 동시 연결이 많은 프록시·DB 는 1024 로는 금방 바닥난다\n"
     "# 한도는 컨테이너마다 따로라서, 템플릿에서 복사된 작은 값이 서비스 하나만 조용히 막고 있는 경우가 많다",
     S2,
     [chk('gateway 의 nofile 한도가 soft·hard 모두 8192 이다',
          f'[ {insp("/tmp/work/q2", "gateway", "{{range .HostConfig.Ulimits}}{{.Name}}={{.Soft}}/{{.Hard}};{{end}}")} = "nofile=8192/8192;" ] && '
          '[ "$(cd /tmp/work/q2 && docker compose exec gateway sh -c "ulimit -n" 2>/dev/null | tr -d "\\r")" = 8192 ]'),
      chk('gateway 가 떠 있다',
          f'[ {insp("/tmp/work/q2", "gateway", "{{.State.Running}}")} = true ]')])

b.nt('프로세스를 끝없이 만드는 worker 묶어 두기',
     '`/tmp/work/q3` 의 `worker` 는 버그로 0.2초마다 프로세스를 하나씩 새로 만들고 끝내지 않습니다(이 실습에서는 150개에서 멈추지만 실제로는 끝이 없습니다). 고치는 동안 이 서비스가 호스트의 프로세스 표를 다 차지하지 못하게, '
     '**worker 컨테이너 안의 프로세스 수를 최대 100개**로 묶으세요. worker 는 계속 떠 있어야 하고, `api` 는 건드리지 않습니다.',
     '서비스의 `pids_limit: 100` (또는 `deploy.resources.limits.pids`)으로 정합니다. 한도에 닿으면 새 프로세스 만들기가 실패합니다(여기서는 프로세스를 만들던 루프만 멈추고 컨테이너는 계속 뜹니다). '
     '`docker compose top worker` 나 `docker stats --no-stream` 의 PIDS 칸으로 확인합니다.',
     "cd /tmp/work/q3\ndocker compose top worker | wc -l\n"
     "sed -i '/^  worker:/a\\    pids_limit: 100' compose.yaml\n"
     "docker compose up -d worker\ndocker inspect -f '{{.HostConfig.PidsLimit}}' $(docker compose ps -q worker)\n\n"
     "# 프로세스 수 한도는 포크 폭탄·스레드 누수가 같은 호스트의 다른 컨테이너까지 멈추게 하는 것을 막는다(메모리·CPU 한도와 같은 격리)\n"
     "# 한도는 증상을 가둘 뿐이다. 진짜 원인(자식을 거두지 않는 루프)은 따로 고친다",
     S3,
     [chk('worker 의 프로세스 수 한도가 100 이고 api 는 한도가 없다',
          f'[ {insp("/tmp/work/q3", "worker", "{{.HostConfig.PidsLimit}}")} = 100 ] && p={insp("/tmp/work/q3", "api", "{{.HostConfig.PidsLimit}}")} && '
          '{ [ "$p" = "<nil>" ] || [ "$p" = 0 ] || [ "$p" = -1 ]; }'),
      chk('worker 는 떠 있고 프로세스가 100개를 넘지 않는다',
          f'[ {insp("/tmp/work/q3", "worker", "{{.State.Running}}")} = true ] && n=$(cd /tmp/work/q3 && docker compose top worker 2>/dev/null | tail -n +2 | grep -c .) && [ "$n" -ge 1 ] && [ "$n" -le 100 ]')])

b.nt('컨테이너 안에만 있는 리포트를 재시작 없이 꺼내기',
     '`/tmp/work/q4` 의 `report` 서비스가 오늘 리포트를 컨테이너 안 `/out/` 에 CSV 파일 하나로 만들었습니다. 볼륨을 안 달아서 컨테이너를 다시 만들면 사라집니다. '
     '**컨테이너를 다시 시작하거나 다시 만들지 말고** 그 파일을 `/tmp/work/q4/report.csv` 로 그대로 꺼내세요.',
     '`docker compose exec report ls /out` 으로 파일 이름을 봅니다. `docker compose cp 서비스:경로 호스트경로` 는 서비스 컨테이너와 호스트 사이에서 파일을 복사합니다(`docker cp` 와 같음). '
     '`up -d` 나 `restart` 를 하면 파일이 사라지거나 시작 시각이 바뀝니다.',
     "cd /tmp/work/q4\nf=$(docker compose exec report ls /out | tr -d '\\r')\n"
     "docker compose cp report:/out/$f ./report.csv\nmd5sum report.csv; wc -l report.csv\n\n"
     "# 컨테이너 쓰기 층의 파일은 컨테이너와 함께 사라진다. 남겨야 하는 결과물은 처음부터 볼륨이나 바인드 마운트에 쓰게 고친다",
     S4,
     [chk('리포트를 그대로 꺼냈다',
          '[ "$(md5sum < /tmp/work/q4/report.csv 2>/dev/null | cut -d" " -f1)" = "$(cat /tmp/work/.md5_4)" ]'),
      chk('report 컨테이너는 다시 시작되지 않았다',
          f'[ {insp("/tmp/work/q4", "report", "{{.State.StartedAt}}")} = "$(cat /tmp/work/.start4)" ]')])

if __name__ == '__main__':
    preview(b)
