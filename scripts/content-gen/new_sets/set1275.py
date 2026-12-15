import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1275: 도커 단원 35(Compose와 운영) 실습 7 — 1254 뒤에 둔다. 실습 4개(퀴즈 없음).
# 근거: 2026-12-15 Jiho "작업 계속 진행하자" / "병렬로 에이전트 돌려서 작업량을 늘려줘".
# 비교한 세트: 단원 35 전부(206·253·148·240·175·245 퀴즈, 237·552·745·1056·1106·1120·1127·1254 실습), 755(run --rm·.env 위치), 531(포트 충돌·고아),
#   1114(docker run --health-start-period). 겹침 grep(new_sets·migrations·02_content_snapshot): start_interval·start_period·service-ports·
#   compose run·configs:·Swarm mode·required: false·undefined service·profiles·wait-timeout·oneoff.
#   - 552 Q3 은 healthcheck 를 처음 쓰기, 1127 Q2 는 up --wait 로 기다리기, 1114 는 docker run 의 시작 유예(실패를 세지 않기)다.
#     여기 1번은 운영 점검 간격(30s)은 그대로 두고 시작 구간만 촘촘히 점검하는 start_interval 이라 healthy 까지 걸리는 시간이 주제다.
#   - 1056 Q5 는 환경 변수 비밀번호를 secrets 로 옮기기다. 여기 2번은 configs 의 file: 소스가 바인드 마운트라 uid·gid·mode 가 무시되는 문제다.
#   - 745 Q1 은 프로파일 서비스를 켜기, 1254 Q3 은 env_file 의 required: false 다. 여기 3번은 프로파일로 꺼 둔 서비스에 걸린 depends_on 의 required: false 다.
#   - 745·755·1127·1254 의 compose run 은 모두 --rm 일회성 작업이다. 여기 4번은 떠 있는 서비스 옆에 포트를 따로 연 디버그 인스턴스(run -d -p)다.
# 샌드박스 docker(dind, docker 29.10, Compose v5.8, busybox sh). 이미지는 alpine:3.19 만 쓴다. 값은 실행마다 무작위이고 정답은 /tmp/work/.* 에 남긴다.
# dt-d 에서 확인(2026-12-15): interval 30s 만 있으면 up --wait 가 첫 점검까지 30초 걸리고, start_period 60s + start_interval 1s 면 약 4초에 healthy.
#   configs 의 file: 소스에 uid/gid/mode 를 적으면 "... is not supported outside Swarm mode and will be ignored" 경고가 나오고 읽기 전용 바인드 마운트로
#   호스트 파일 권한이 그대로 보인다. content:·environment: 소스는 파일을 복사해 넣고 uid/mode 가 적용된다. 단 file: 에서 content: 로 바꾼 뒤
#   up -d 만 하면 옛 컨테이너를 다시 쓰려다 'RemoveAll etc/app/app.conf: device or resource busy' 로 실패했고 --force-recreate 로는 됐다.
#   프로파일로 꺼진 서비스에 depends_on 이 걸리면 up 이 'depends on undefined service' 로 멈추고, required: false 면 같은 문구를 남기고 rc=0 으로 앱만 올린다.
#   compose run 은 서비스의 ports 를 공개하지 않고, --service-ports 는 떠 있는 서비스와 같은 호스트 포트라 'port is already allocated' 로 실패하며
#   created 상태 컨테이너가 남는다. run -d -p 호스트:8080 은 원래 서비스와 나란히 뜬다.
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
RANDP = 'p=chk$(od -An -N4 -tu4 /dev/urandom | tr -d " ")'

# 1: 점검 간격 30초 때문에 배포가 healthy 를 못 기다린다
S1 = setup(r'''w=$(( $(od -An -N1 -tu1 /dev/urandom) % 3 + 2 ))
echo $w > /tmp/work/.w1
mkdir -p q1 && cd q1
cat > compose.yaml <<EOF
services:
  api:
    image: alpine:3.19
    init: true
    command: ["sh", "-c", "rm -f /tmp/ready; echo loading cache; sleep $w; touch /tmp/ready; echo api ready; sleep 3600"]
    healthcheck:
      test: ["CMD", "test", "-f", "/tmp/ready"]
      # 운영 중 점검은 30초마다(점검 자체가 부하라서 더 자주 하지 않는다)
      interval: 30s
      retries: 3
EOF
cat > deploy.sh <<'EOF'
#!/bin/sh
set -e
cd /tmp/work/q1
docker compose up -d --wait --wait-timeout 15
echo "deploy ok"
EOF
chmod +x deploy.sh
''')
# 2: configs 에 mode·uid 를 적었는데 앱이 권한이 틀렸다고 멈춘다
S2 = setup(r'''tok=$(tr -dc a-z0-9 </dev/urandom | head -c 12)
echo $tok > /tmp/work/.tok2
mkdir -p q2 && cd q2
printf 'api_token=%s\n' "$tok" > app.conf
chmod 644 app.conf
cat > compose.yaml <<'EOF'
services:
  app:
    image: alpine:3.19
    init: true
    user: "1000:1000"
    configs:
      - source: appconf
        target: /etc/app/app.conf
        uid: "1000"
        gid: "1000"
        mode: 0400
    command: ["sh", "-c", "f=/etc/app/app.conf; m=$$(stat -c %a $$f); o=$$(stat -c %u $$f); if [ \"$$m\" != 400 ] || [ \"$$o\" != 1000 ]; then echo \"FATAL: $$f must be mode 400 owned by uid 1000 (got mode $$m uid $$o)\"; exit 1; fi; echo \"app ready ($$(cut -d= -f1 $$f))\"; sleep 3600"]
configs:
  appconf:
    file: ./app.conf
EOF
docker compose up -d >/dev/null 2>&1
sleep 1
docker inspect -f '{{json .Config.Cmd}}' $(docker compose ps -aq app) | md5sum > /tmp/work/.cmd2
''')
# 3: 캐시를 안 쓰는 서버에서 up 이 멈춘다
S3 = setup(r'''c=$(printf 'cache\nkv\nmemo\n' | shuf | head -1)
echo $c > /tmp/work/.c3
mkdir -p q3 && cd q3
cat > compose.yaml <<EOF
services:
  app:
    image: alpine:3.19
    init: true
    depends_on:
      $c:
        condition: service_started
    command: ["sh", "-c", "if nslookup $c >/dev/null 2>&1; then echo 'using $c'; else echo '$c disabled, using local memory'; fi; sleep 3600"]
  $c:
    image: alpine:3.19
    init: true
    # 캐시는 큰 서버에서만 켠다: docker compose --profile cache up -d
    profiles: ["cache"]
    command: ["sleep", "3600"]
EOF
''')
# 4: 떠 있는 web 옆에 디버그 인스턴스를 하나 더 띄운다
S4 = setup(r'''p=$(( $(od -An -N1 -tu1 /dev/urandom) % 100 + 18100 ))
echo $p > /tmp/work/.p4
mkdir -p q4 && cd q4
cat > compose.yaml <<'EOF'
services:
  web:
    image: alpine:3.19
    init: true
    environment:
      LOG_LEVEL: info
    ports:
      - "18080:8080"
    command: ["sh", "-c", "while :; do printf 'HTTP/1.0 200 OK\r\n\r\nlog_level=%s host=%s\n' \"$$LOG_LEVEL\" \"$$(hostname)\" | nc -l -p 8080 >/dev/null; done"]
EOF
cat > TICKET <<EOF
[운영 요청] web 응답이 가끔 이상합니다.
- 운영 중인 web(호스트 18080)은 그대로 둬야 합니다. 재시작·설정 변경 금지.
- 같은 서비스 설정으로 LOG_LEVEL=debug 인 인스턴스를 하나 더 띄워 호스트 $p 포트로 열어 주세요.
- compose.yaml 은 고치지 않습니다(운영 파일).
EOF
docker compose up -d >/dev/null 2>&1
md5sum compose.yaml > /tmp/work/.md4
docker compose ps -q web > /tmp/work/.id4
''')

b = SetBuilder(1275, 'Compose 운영 실습 7: 시작 구간만 촘촘한 healthcheck, 권한이 무시되는 configs, 꺼 둔 서비스에 걸린 depends_on, 포트를 따로 연 디버그 인스턴스',
               'Compose 로 운영하다 설정이 생각대로 먹지 않는 경우를 다룹니다. 점검 간격은 그대로 둔 채 시작 직후에만 자주 점검해 배포가 빨리 healthy 를 확인하게 하고, '
               'configs 에 적은 mode·uid 가 무시되는 이유를 찾아 앱이 요구하는 권한을 맞추고, 프로파일로 꺼 둔 서비스에 걸린 depends_on 때문에 멈추는 up 을 고치고, '
               '떠 있는 서비스는 그대로 두고 다른 호스트 포트로 디버그 인스턴스를 하나 더 띄웁니다.',
               'docker', '도커', 35, 0, '🧰',
               [{"title": "Compose file: services (healthcheck, depends_on, configs)", "url": "https://docs.docker.com/reference/compose-file/services/"},
                {"title": "Compose file: configs", "url": "https://docs.docker.com/reference/compose-file/configs/"},
                {"title": "Compose 프로파일", "url": "https://docs.docker.com/compose/how-tos/profiles/"},
                {"title": "docker compose run", "url": "https://docs.docker.com/reference/cli/docker/compose/run/"}], 1275)
b.use_case = '배포가 healthy 를 못 기다리고 시간 초과되거나, configs 권한·꺼 둔 서비스 의존 때문에 앱이 안 뜨거나, 운영 서비스를 건드리지 않고 디버그 인스턴스가 필요할 때 Compose 로 바로 풀 수 있어요.'

b.nt('점검 간격 30초 때문에 시간 초과되는 배포',
     '`/tmp/work/q1/deploy.sh` 는 `docker compose up -d --wait --wait-timeout 15` 로 `api` 가 healthy 가 될 때까지 기다립니다. `api` 는 몇 초면 준비되는데도 배포가 시간 초과로 실패합니다. '
     '`healthcheck` 의 **`interval: 30s` 와 `retries`, `test` 는 그대로 두고**(운영 중 점검 부하 때문), **시작 직후 구간에서만 1초 간격으로 점검**하게 compose.yaml 을 고친 뒤 '
     '`./deploy.sh` 를 돌려 `deploy ok` 로 끝나게 하세요. 처음부터(`docker compose down` 뒤) 돌려도 몇 초 안에 끝나야 합니다.',
     '`docker compose ps` 의 STATUS 에 `(health: starting)` 이 얼마나 오래 보이는지 봅니다. 첫 점검은 `interval` 이 지나야 돌기 때문입니다. '
     '`healthcheck` 에는 시작 유예 구간(`start_period`)과 그 구간 안에서 쓸 점검 간격(`start_interval`, Docker Engine 25 이상)을 정하는 키가 있습니다.',
     "cd /tmp/work/q1\n./deploy.sh; docker compose ps   # 15초 뒤 시간 초과, api 는 (health: starting)\n"
     "sed -i 's/^      interval: 30s$/      interval: 30s\\n      start_period: 60s\\n      start_interval: 1s/' compose.yaml\n"
     "docker compose down\n./deploy.sh   # 몇 초 만에 deploy ok\n"
     "docker inspect -f '{{json .Config.Healthcheck}}' $(docker compose ps -q api)\n\n"
     "# start_period 동안은 start_interval 간격으로 점검한다. 그 안에 한 번 성공하면 바로 healthy 가 되고, 그 뒤로는 interval(30s)로 돌아간다\n"
     "# start_period 안의 실패는 retries 에 세지 않는다. 느리게 뜨는 앱이 unhealthy 로 찍히지 않게 하는 효과도 있다\n"
     "# interval 을 1s 로 내리는 것도 배포는 빨라지지만, 운영 내내 1초마다 점검 명령이 돈다",
     S1,
     [chk('q1 의 api 가 healthy 이고 interval 30s 는 그대로, 시작 구간 점검 간격이 정해져 있다',
          f'[ {insp("/tmp/work/q1", "api", "{{.State.Health.Status}}")} = healthy ] && '
          f'[ {insp("/tmp/work/q1", "api", "{{.Config.Healthcheck.Interval}}")} = 30s ] && '
          f'[ {insp("/tmp/work/q1", "api", "{{.Config.Healthcheck.Retries}}")} = 3 ] && '
          f'[ {insp("/tmp/work/q1", "api", "{{json .Config.Healthcheck.Test}}")} = \'["CMD","test","-f","/tmp/ready"]\' ] && '
          f'[ -n {insp("/tmp/work/q1", "api", "{{.Config.Healthcheck.StartInterval}}")} ] && [ {insp("/tmp/work/q1", "api", "{{.Config.Healthcheck.StartInterval}}")} != 0s ] && '
          'grep -q "sleep $(cat /tmp/work/.w1);" /tmp/work/q1/compose.yaml && grep -q "wait-timeout 15" /tmp/work/q1/deploy.sh'),
      chk('새 프로젝트로 처음 올려도 10초 안에 healthy 까지 기다려 끝난다',
          f'cd /tmp/work/q1 || exit 1; {RANDP}; t0=$(date +%s); docker compose -p $p up -d --wait --wait-timeout 10 >/dev/null 2>&1; rc=$?; t=$(( $(date +%s) - t0 )); '
          'docker compose -p $p down -t0 >/dev/null 2>&1; [ $rc = 0 ] && [ $t -le 10 ]')])

b.nt('configs 에 적은 mode·uid 가 먹지 않는다',
     '`/tmp/work/q2` 의 `app` 은 uid 1000 으로 돌고, 설정 파일 `/etc/app/app.conf` 가 **모드 400, 주인 uid 1000** 이 아니면 시작을 거부합니다. '
     'compose.yaml 의 `configs` 항목에 `uid`·`gid`·`mode: 0400` 을 적어 두었는데도 앱이 `FATAL` 로 끝납니다. 원인을 찾아, '
     '**같은 내용(`app.conf` 의 값)** 이 컨테이너 안 `/etc/app/app.conf` 에 모드 400·uid 1000 으로 보이게 고친 뒤 `app` 을 다시 올려 두세요. '
     '앱의 `user`(1000:1000)와 `command` 는 바꾸지 않습니다.',
     '`docker compose logs app` 으로 앱이 본 권한을, `docker compose up -d` 가 찍는 경고(warning)로 Compose 가 무엇을 무시하는지 봅니다. '
     '`docker inspect -f \'{{json .Mounts}}\'` 로 그 파일이 어떻게 붙었는지도 확인합니다. Swarm 이 아닌 Compose 에서 `file:` 소스 config 는 호스트 파일을 그대로 붙이고, '
     '`content:`·`environment:` 소스는 파일을 만들어 넣습니다.',
     "cd /tmp/work/q2\ndocker compose logs app      # FATAL ... (got mode 644 uid 0)\n"
     "docker compose up -d          # warning: configs.appconf.mode: mode is not supported outside Swarm mode and will be ignored\n"
     "docker inspect -f '{{json .Mounts}}' $(docker compose ps -aq app)   # Type bind, Source /tmp/work/q2/app.conf\n"
     "chown 1000:1000 app.conf && chmod 400 app.conf\n"
     "docker compose up -d --force-recreate\nsleep 1; docker compose logs app | tail -1   # app ready (api_token)\n"
     "docker compose exec app stat -c '%a %u' /etc/app/app.conf   # 400 1000\n\n"
     "# Swarm 이 아닌 Compose 에서 file: 소스 config 는 읽기 전용 바인드 마운트다. 그래서 uid·gid·mode 는 경고만 남기고 무시되고, 호스트 파일의 권한이 그대로 보인다\n"
     "# 다른 방법: configs 의 소스를 content:(compose.yaml 안에 내용) 또는 environment:(환경 변수 값)로 바꾸면 Compose 가 파일을 만들어 넣어 uid·mode 가 적용된다\n"
     "# 소스를 바꾼 뒤에는 up -d --force-recreate 로 컨테이너를 새로 만든다(여기서는 up -d 만 하면 device or resource busy 로 실패했다)",
     S2,
     [chk('app 이 떠 있고 시작 검사를 통과했다',
          f'[ {insp("/tmp/work/q2", "app", "{{.State.Running}}")} = true ] && sleep 1 && [ {insp("/tmp/work/q2", "app", "{{.State.Running}}")} = true ] && '
          '(cd /tmp/work/q2 && docker compose logs app 2>/dev/null | tail -1 | grep -q "app ready")'),
      chk('컨테이너 안 /etc/app/app.conf 가 모드 400·uid 1000 이고 내용은 원래 값이다',
          'cd /tmp/work/q2 && [ "$(docker compose exec app stat -c "%a %u" /etc/app/app.conf 2>/dev/null | tr -d "\\r")" = "400 1000" ] && '
          '[ "$(docker compose exec app cat /etc/app/app.conf 2>/dev/null | tr -d "\\r\\n")" = "api_token=$(cat /tmp/work/.tok2)" ]'),
      chk('app 의 user 와 command 는 그대로다',
          f'[ {insp("/tmp/work/q2", "app", "{{.Config.User}}")} = "1000:1000" ] && '
          f'[ "$(docker inspect -f \'{{{{json .Config.Cmd}}}}\' {cid("/tmp/work/q2", "app")} 2>/dev/null | md5sum)" = "$(cat /tmp/work/.cmd2)" ]')])

b.nt('캐시를 꺼 둔 서버에서 멈추는 up',
     '`/tmp/work/q3` 의 캐시 서비스는 큰 서버에서만 쓰려고 프로파일 `cache` 에 넣어 두었습니다. `app` 은 캐시가 있으면 쓰고 없으면 메모리로 돌도록 만들어져 있습니다. '
     '그런데 캐시를 안 쓰는 서버에서 `docker compose up -d` 를 하면 아무것도 뜨지 않습니다. compose.yaml 을 고쳐 **프로파일 없이 `up -d` 하면 app 만**, '
     '**`--profile cache` 로 올리면 캐시가 먼저 뜬 뒤 app 이 뜨도록**(app 의 depends_on 은 남긴 채) 만들고, 이 서버(캐시 없음)에서 올려 두세요. '
     '캐시 서비스는 계속 프로파일 `cache` 에 둡니다.',
     '`docker compose up -d` 의 오류 문구를 읽어 봅니다. 프로파일이 꺼진 서비스는 그 실행에서는 없는 서비스로 취급됩니다. '
     '긴 문법의 `depends_on` 에는 `condition` 말고도 의존 대상이 없거나 꺼져 있을 때 멈추지 않게 하는 키가 있습니다.',
     "cd /tmp/work/q3\ndocker compose up -d   # service \"app\" depends on undefined service ...\n"
     "sed -i 's/^        condition: service_started$/        condition: service_started\\n        required: false/' compose.yaml\n"
     "docker compose up -d; docker compose ps   # app 만\n"
     "docker compose logs app   # ... disabled, using local memory\n\n"
     "# required: false 면 의존 대상이 꺼져 있거나 없어도 같은 문구만 남기고 계속한다. 켜져 있으면 condition 대로 먼저 띄우고 기다린다\n"
     "# depends_on 을 지우면 캐시를 켤 때 순서가 보장되지 않고, 프로파일을 빼면 캐시를 안 쓰는 서버에서도 캐시가 뜬다",
     S3,
     [chk('q3 에서 app 이 떠 있고 캐시는 떠 있지 않다',
          f'[ {insp("/tmp/work/q3", "app", "{{.State.Running}}")} = true ] && '
          '! docker ps --filter label=com.docker.compose.project=q3 --filter "label=com.docker.compose.service=$(cat /tmp/work/.c3)" -q | grep -q .'),
      chk('--profile cache 로 처음 올리면 캐시와 app 이 함께 뜨고 app 이 캐시를 쓴다',
          f'cd /tmp/work/q3 || exit 1; {RANDP}; c=$(cat /tmp/work/.c3); docker compose -p $p --profile cache up -d >/dev/null 2>&1; ok=1; i=0; '
          'while [ $i -lt 10 ]; do if docker compose -p $p logs app 2>/dev/null | grep -q "using $c"; then ok=0; break; fi; i=$((i+1)); sleep 0.5; done; '
          '[ "$(docker compose -p $p ps -q $c 2>/dev/null | wc -l)" = 1 ] || ok=1; docker compose -p $p --profile cache down -t0 >/dev/null 2>&1; exit $ok'),
      chk('app 의 depends_on 은 남아 있고 캐시는 프로파일 cache 에 있다',
          'cd /tmp/work/q3 && c=$(cat /tmp/work/.c3) && docker compose --profile cache config 2>/dev/null | '
          'awk -v c="$c" \'/^  [a-z]/{s=$1} s=="app:" && $0=="      "c":"{d=1} d && $0=="        required: false"{r=1} s==c":" && /^    profiles:/{p=1} s==c":" && $0=="      - cache"{q=1} END{exit !(d && r && p && q)}\'')])

b.nt('운영 web 은 두고 디버그 인스턴스를 하나 더',
     '`/tmp/work/q4/TICKET` 의 요청을 처리하세요. 운영 중인 `web` 은 호스트 18080 으로 응답하고 있고 **재시작하거나 설정을 바꾸면 안 됩니다.** '
     '**같은 서비스 설정(compose.yaml 의 `web`)으로 `LOG_LEVEL=debug` 인 컨테이너를 하나 더** 띄워, 티켓에 적힌 **호스트 포트**에서 응답하게 하고 떠 있게 두세요. '
     'compose.yaml 은 고치지 않습니다.',
     '`docker compose run` 은 서비스 설정으로 컨테이너를 하나 더 만들지만, 따로 말하지 않으면 서비스의 `ports` 를 공개하지 않습니다. '
     '`docker compose run --help` 에서 서비스의 포트를 그대로 여는 옵션과 원하는 포트를 따로 여는 옵션을 비교해 보세요. 백그라운드로 띄우는 옵션도 있습니다. '
     '확인은 `wget -qO- http://127.0.0.1:<포트>/` 로 합니다.',
     "cd /tmp/work/q4\ncat TICKET\np=$(sed -n 's/.*호스트 \\([0-9]*\\) 포트.*/\\1/p' TICKET)\n"
     "docker compose run -d -p $p:8080 -e LOG_LEVEL=debug web\n"
     "sleep 1; wget -qO- http://127.0.0.1:$p/      # log_level=debug\n"
     "wget -qO- http://127.0.0.1:18080/            # log_level=info (운영 web 그대로)\n"
     "docker compose ps -a                         # q4-web-run-... 로 보인다\n\n"
     "# --service-ports 는 서비스의 ports(18080)를 그대로 열려고 해서 운영 web 과 부딪친다(port is already allocated, created 상태 컨테이너가 남는다)\n"
     "# run 으로 만든 컨테이너는 일회성(oneoff) 레이블이 붙는다. 다 쓰면 docker rm -f 로 지운다",
     S4,
     [chk('티켓의 포트에서 web 서비스의 run 컨테이너가 log_level=debug 로 응답한다',
          'p=$(cat /tmp/work/.p4); wget -qO- -T3 http://127.0.0.1:$p/ 2>/dev/null | grep -q "^log_level=debug " && '
          'id=$(docker ps -q --filter publish=$p | head -1) && [ -n "$id" ] && '
          '[ "$(docker inspect -f \'{{index .Config.Labels "com.docker.compose.project"}} {{index .Config.Labels "com.docker.compose.service"}} {{index .Config.Labels "com.docker.compose.oneoff"}}\' $id)" = "q4 web True" ]'),
      chk('운영 web 은 같은 컨테이너로 18080 에서 log_level=info 로 응답하고 compose.yaml 은 그대로다',
          'cd /tmp/work/q4 && [ "$(docker compose ps -q web)" = "$(cat /tmp/work/.id4)" ] && '
          '[ "$(docker inspect -f \'{{.State.Running}}\' $(cat /tmp/work/.id4))" = true ] && '
          'wget -qO- -T3 http://127.0.0.1:18080/ 2>/dev/null | grep -q "^log_level=info " && md5sum -c -s /tmp/work/.md4')])

if __name__ == '__main__':
    preview(b)
