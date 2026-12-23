import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1106: 도커 단원 35(Compose와 운영) 실습 3 — 1056 뒤에 둔다. 실습 6개(퀴즈 없음).
# 근거: 2026-12-07 Jiho "좋습니다. 진행"(약한 단원부터 실습 채우기). 단원 35 는 실습 22%(실습 237·552·745·1056).
# 비교한 세트: 237(쓰고 올리기·ps·logs·exec·.env·볼륨·-p·depends_on), 552(네트워크 분리·healthcheck·up --build·-f 병합·제한),
#   745(프로파일·변수 우선순위·스케일·run --rm·completed_successfully·죽은 서비스 하나만·프로젝트 이름), 531(시작 실패: YAML·필수 변수·포트·이름·고아),
#   1056(compose port·설정 다시 읽기·restart 와 up·포트 주인 스택·secrets·top).
#   겹치지 않게: x- 확장 필드와 YAML 앵커로 중복 줄이기, include 로 다른 팀 파일 가져오기(상대 경로 기준),
#   stop_grace_period, 관리 포트를 127.0.0.1 에만 열기, 네트워크 별칭(aliases), 서비스별 로그 크기 제한만 다룬다.
#   exec -T 백업 스크립트는 뺐다: compose v5 는 TTY 가 없으면 알아서 끄므로 -T 없이도 된다(2026-12-07 dind 에서 확인).
# 샌드박스 docker(dind, Compose v5.8). 이미지는 alpine:3.19 만 쓴다. 값은 실행마다 무작위이고 정답은 /tmp/work/.* 에 남긴다.

def put(path, text):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"

PRE = ("docker rm -f -v $(docker ps -aq) >/dev/null 2>&1; docker network prune -f >/dev/null 2>&1; docker volume prune -af >/dev/null 2>&1; "
       "rm -rf /tmp/work /tmp/*.txt; mkdir -p /tmp/work; "
       "docker image inspect alpine:3.19 >/dev/null 2>&1 || docker pull -q alpine:3.19 >/dev/null 2>&1; true\n")

def setup(body):
    return PRE + put('/tmp/work/.s.sh', 'set -e\ncd /tmp/work\n' + body) + ' && sh /tmp/work/.s.sh; rc=$?; rm -f /tmp/work/.s.sh; exit $rc'

def cid(d, svc):
    return f'$(cd {d} && docker compose ps -aq {svc} 2>/dev/null | head -1)'

# 1: 세 서비스가 같은 설정 덩어리를 복사해 쓴다
S1 = setup(r'''team=$(printf 'pay\nshop\nauth\n' | shuf | head -1)
mkdir -p q1 && cd q1
for s in api worker scheduler; do
cat <<EOF
  $s:
    image: alpine:3.19
    init: true
    restart: unless-stopped
    environment:
      TZ: Asia/Seoul
      LOG_FORMAT: json
    labels:
      team: $team
    command: ["sh", "-c", "echo $s up; sleep 3600"]
EOF
done > .body
{ echo 'services:'; cat .body; } > compose.yaml; rm .body
docker compose config | awk '/^[^ ]/{skip=/^x-/} !skip' | md5sum > /tmp/work/.cfg1
wc -l < compose.yaml > /tmp/work/.lines1
''')
# 2: 플랫폼 팀이 관리하는 수집기 파일을 가져와 같이 띄운다
S2 = setup(r'''tok=$(tr -dc a-z0-9 </dev/urandom | head -c 10)
mkdir -p q2/platform q2/app
echo "endpoint=collector-$tok" > q2/platform/agent.conf
echo "endpoint=WRONG" > q2/app/agent.conf
echo "endpoint=collector-$tok" > /tmp/work/.conf2
cat > q2/platform/observability.yaml <<'EOF'
services:
  agent:
    image: alpine:3.19
    init: true
    volumes:
      - ./agent.conf:/etc/agent.conf:ro
    command: ["sleep", "3600"]
EOF
cat > q2/app/compose.yaml <<'EOF'
services:
  web:
    image: alpine:3.19
    init: true
    command: ["sleep", "3600"]
EOF
''')
# 3: TERM 을 받으면 12~14초 동안 정리하는 writer
S3 = setup(r'''t=$(( 12 + RANDOM % 3 ))
mkdir -p q3 && cd q3
cat > compose.yaml <<EOF
services:
  writer:
    image: alpine:3.19
    command: ["sh", "-c", "trap 'echo flushing; sleep $t; echo flush done; exit 0' TERM; echo started; while :; do sleep 1; done"]
EOF
docker compose up -d >/dev/null 2>&1
''')
# 4: 관리용 포트까지 모든 주소에 열려 있다
S4 = setup(r'''mkdir -p q4 && cd q4
cat > compose.yaml <<'EOF'
services:
  web:
    image: alpine:3.19
    init: true
    command: ["nc", "-lk", "-p", "80", "-e", "echo", "web"]
    ports:
      - "8080:80"
  admin:
    image: alpine:3.19
    init: true
    command: ["nc", "-lk", "-p", "9000", "-e", "echo", "admin"]
    ports:
      - "9000:9000"
  db:
    image: alpine:3.19
    init: true
    command: ["nc", "-lk", "-p", "5432", "-e", "echo", "db"]
    ports:
      - "5432:5432"
EOF
docker compose up -d >/dev/null 2>&1
''')
# 5: 옛 설정이 db.internal 로 접속하는데 서비스 이름은 postgres 다
S5 = setup(r'''mkdir -p q5 && cd q5
cat > compose.yaml <<'EOF'
services:
  app:
    image: alpine:3.19
    init: true
    environment:
      DB_HOST: db.internal
    command: ["sh", "-c", "while :; do if nc -z -w 1 $$DB_HOST 5432; then echo connected; else echo cannot reach $$DB_HOST; fi; sleep 2; done"]
  postgres:
    image: alpine:3.19
    init: true
    command: ["nc", "-lk", "-p", "5432", "-e", "echo", "pg"]
EOF
docker compose up -d >/dev/null 2>&1
''')
# 6: 로그를 마구 쓰는 chatty
S6 = setup(r'''mkdir -p q6 && cd q6
cat > compose.yaml <<'EOF'
services:
  chatty:
    image: alpine:3.19
    init: true
    command: ["sh", "-c", "i=0; while :; do i=$$((i+1)); echo \"debug line $$i payload xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx\"; sleep 0.01; done"]
  quiet:
    image: alpine:3.19
    init: true
    command: ["sleep", "3600"]
EOF
docker compose up -d >/dev/null 2>&1
docker compose ps -q quiet > /tmp/work/.quiet6
''')

b = SetBuilder(1106, 'Compose 운영 실습 3: 앵커로 중복 줄이기, include, 정리 시간 주기, 관리 포트 숨기기, 네트워크 별칭, 로그 크기 제한',
               'Compose 파일을 운영하기 좋게 다듬습니다. 서비스마다 복사한 설정을 x- 필드와 YAML 앵커로 줄이고, 다른 팀 파일을 include 로 가져오고, '
               '정리에 오래 걸리는 서비스에 stop_grace_period 를 주고, 관리 포트를 127.0.0.1 에만 열고, 옛 호스트 이름을 네트워크 별칭으로 살리고, 로그가 디스크를 채우지 않게 크기를 제한합니다.',
               'docker', '도커', 35, 0, '🧩',
               [{"title": "Compose: Extensions (x-) and fragments", "url": "https://docs.docker.com/reference/compose-file/extension/"},
                {"title": "Compose: include", "url": "https://docs.docker.com/reference/compose-file/include/"},
                {"title": "Compose services: stop_grace_period, ports, networks.aliases, logging", "url": "https://docs.docker.com/reference/compose-file/services/"},
                {"title": "JSON File logging driver", "url": "https://docs.docker.com/engine/logging/drivers/json-file/"}], 1106)
b.use_case = 'Compose 파일이 길고 복잡해질 때 중복을 줄이고, 포트·이름·로그·종료 시간처럼 운영에서 사고 나기 쉬운 설정을 직접 고칠 수 있어요.'

b.nt('복사한 설정을 앵커로 한 번만 쓰기',
     '`/tmp/work/q1/compose.yaml` 의 서비스 셋(api·worker·scheduler)은 command 만 다르고 나머지 설정(image·init·restart·environment·labels)을 똑같이 복사해 씁니다. 공통 부분을 `x-` 로 시작하는 최상위 필드에 한 번만 적고 YAML 앵커(`&`)와 병합(`<<: *`)으로 세 서비스가 가져다 쓰게 바꾸세요. **`docker compose config` 로 본 서비스·네트워크 설정은 고치기 전과 똑같아야** 합니다.',
     'Compose 는 `x-` 로 시작하는 최상위 키를 무시하므로 공통 덩어리를 두기 좋습니다. `x-common: &common` 아래에 공통 설정을 두고, 각 서비스에서 `<<: *common` 다음에 자기 command 만 적습니다. 고치기 전에 `docker compose config > /tmp/before.yaml` 로 저장해 두고 `diff` 로 비교하세요(x- 필드 자체는 출력에 남습니다).',
     "cd /tmp/work/q1\ndocker compose config > /tmp/before.yaml\nteam=$(sed -n 's/^ *team: //p' compose.yaml | head -1)\n"
     "cat > compose.yaml <<EOF\nx-common: &common\n  image: alpine:3.19\n  init: true\n  restart: unless-stopped\n  environment:\n    TZ: Asia/Seoul\n    LOG_FORMAT: json\n  labels:\n    team: $team\n\nservices:\n"
     "  api:\n    <<: *common\n    command: [\"sh\", \"-c\", \"echo api up; sleep 3600\"]\n  worker:\n    <<: *common\n    command: [\"sh\", \"-c\", \"echo worker up; sleep 3600\"]\n"
     "  scheduler:\n    <<: *common\n    command: [\"sh\", \"-c\", \"echo scheduler up; sleep 3600\"]\nEOF\n"
     "docker compose config | diff /tmp/before.yaml - || true    # 차이는 맨 끝 x-common 블록뿐이어야 한다(Compose 가 x- 필드도 그대로 보여 준다)\n\n"
     "# << 병합은 얕다. 서비스에서 environment 를 다시 적으면 공통 environment 전체를 덮어쓴다(키 하나만 더하려면 environment 자체를 앵커로 따로 둔다)\n"
     "# 고친 뒤 docker compose config 로 최종 모습을 꼭 확인한다",
     S1,
     [chk('서비스·네트워크 설정이 고치기 전과 똑같다', '[ "$(cd /tmp/work/q1 && docker compose config 2>/dev/null | awk \'/^[^ ]/{skip=/^x-/} !skip\' | md5sum)" = "$(cat /tmp/work/.cfg1)" ]'),
      chk('x- 필드 하나에 공통 설정을 두고 세 서비스가 병합해 쓴다',
          'f=/tmp/work/q1/compose.yaml; grep -Eq "^x-[A-Za-z0-9_-]+: *&[A-Za-z0-9_-]+" $f && [ "$(grep -Ec "^ +<<: *\\*[A-Za-z0-9_-]+" $f)" = 3 ] && [ "$(grep -c "restart: unless-stopped" $f)" = 1 ] && [ "$(wc -l < $f)" -lt "$(cat /tmp/work/.lines1)" ]')])

b.nt('다른 팀의 Compose 파일을 include 로 가져오기',
     '플랫폼 팀이 수집기(`agent`) 서비스를 `/tmp/work/q2/platform/observability.yaml` 로 관리합니다. 이 파일은 같은 폴더의 `agent.conf` 를 `./agent.conf` 로 마운트합니다. 우리 앱 `/tmp/work/q2/app/compose.yaml` 에서 이 파일을 복사하지 말고 **가져다 써서**, app 폴더에서 `docker compose up -d` 한 번으로 web 과 agent 가 함께 뜨게 하세요. agent 는 플랫폼 팀의 `agent.conf` 를 읽어야 합니다(app 폴더에도 같은 이름의 틀린 파일이 있습니다).',
     'Compose 파일 최상위에 `include:` 로 다른 파일 경로를 적으면 그 파일의 서비스가 같은 프로젝트에 들어옵니다. include 한 파일 안의 상대 경로는 **그 파일이 있는 폴더** 기준입니다(`-f a.yaml -f b.yaml` 병합은 첫 파일 폴더 기준이라 다릅니다).',
     "cd /tmp/work/q2/app\nsed -i '1i include:\\n  - ../platform/observability.yaml\\n' compose.yaml\ncat compose.yaml\n"
     "docker compose up -d\ndocker compose ps\ndocker compose exec agent cat /etc/agent.conf\n\n"
     "# 팀마다 자기 파일을 고치고, 앱은 include 한 줄로 최신 정의를 따라간다\n"
     "# -f 로 병합하면 ./agent.conf 가 app 폴더 기준으로 풀려 틀린 파일이 마운트된다",
     S2,
     [chk('app 폴더의 compose.yaml 이 플랫폼 파일을 include 한다',
          'grep -q "^include:" /tmp/work/q2/app/compose.yaml && grep -q "observability.yaml" /tmp/work/q2/app/compose.yaml && ! grep -q "agent.conf" /tmp/work/q2/app/compose.yaml'),
      chk('같은 프로젝트에서 web 과 agent 가 돌고 agent 는 플랫폼 팀 설정을 읽는다',
          'w=' + cid('/tmp/work/q2/app', 'web') + '; a=' + cid('/tmp/work/q2/app', 'agent') + '; [ -n "$w" ] && [ -n "$a" ] && [ "$(docker inspect -f "{{.State.Running}}" $w $a | sort -u)" = true ] && '
          '[ "$(docker exec $a cat /etc/agent.conf 2>/dev/null)" = "$(cat /tmp/work/.conf2)" ]')])

b.nt('정리에 오래 걸리는 서비스에 종료 시간 주기',
     '`/tmp/work/q3` 의 writer 는 TERM 을 받으면 버퍼를 비우는 데 12~14초가 걸립니다. 그런데 `docker compose stop` 은 10초만 기다리고 강제로 죽여(137) `flush done` 이 찍히지 않습니다. compose.yaml 에 종료 대기 시간을 20초로 정해 다시 띄운 뒤 `docker compose stop` 으로 writer 를 멈추세요. writer 는 정리를 마치고 종료 코드 0 으로 끝나야 합니다.',
     '서비스의 `stop_grace_period: 20s` 가 TERM 뒤 KILL 까지 기다리는 시간입니다. 설정을 바꾼 뒤에는 `docker compose up -d` 로 다시 만들어야 적용됩니다. 한 번만 늘리려면 `docker compose stop -t 20` 도 있지만, 이 실습은 파일에 남기는 것이 목표입니다.',
     "cd /tmp/work/q3\nsed -i '/^  writer:/a\\    stop_grace_period: 20s' compose.yaml\ncat compose.yaml\n"
     "docker compose up -d\ndocker compose stop\ndocker compose logs writer\ndocker inspect -f '{{.State.ExitCode}}' $(docker compose ps -aq writer)\n\n"
     "# DB·메시지 큐·배치처럼 정리에 시간이 걸리는 서비스는 stop_grace_period 를 넉넉히 둔다\n"
     "# 기다리는 동안 배포·재시작이 그만큼 길어지므로 무한정 늘리지는 않는다",
     S3,
     [chk('writer 의 종료 대기 시간이 15초 이상이다',
          'id=' + cid('/tmp/work/q3', 'writer') + '; [ -n "$id" ] && [ "$(docker inspect -f "{{.Config.StopTimeout}}" $id 2>/dev/null)" -ge 15 ]'),
      chk('writer 가 정리를 마치고 0 으로 멈췄다',
          'id=' + cid('/tmp/work/q3', 'writer') + '; [ "$(docker inspect -f "{{.State.Status}} {{.State.ExitCode}}" $id 2>/dev/null)" = "exited 0" ] && docker logs $id 2>&1 | grep -q "flush done"')])

b.nt('관리 포트는 이 서버 안에서만 열기',
     '`/tmp/work/q4` 의 web(8080)·admin(9000)·db(5432)가 모두 서버의 모든 주소(0.0.0.0)에 열려 있습니다. web 은 그대로 두고, **admin 과 db 는 같은 포트 번호로 이 서버 안(127.0.0.1)에서만** 접속되게 바꿔 다시 띄우세요.',
     '`ports` 에 `"127.0.0.1:9000:9000"` 처럼 호스트 주소를 앞에 붙이면 그 주소에만 엽니다. 바꾼 뒤 `docker compose ps` 의 PORTS 칸이나 `docker compose port admin 9000` 으로 확인하세요.',
     "cd /tmp/work/q4\nsed -i 's#\"9000:9000\"#\"127.0.0.1:9000:9000\"#; s#\"5432:5432\"#\"127.0.0.1:5432:5432\"#' compose.yaml\n"
     "docker compose up -d\ndocker compose ps\ndocker compose port admin 9000\n\n"
     "# 호스트 주소를 안 적으면 모든 네트워크 카드에 열린다. 도커가 만든 포트 규칙은 호스트 방화벽(ufw 등)보다 먼저 적용되는 경우가 많아 방화벽만 믿으면 안 된다\n"
     "# 같은 서버의 다른 컨테이너끼리는 포트를 열지 않아도 Compose 네트워크로 서비스 이름으로 접속한다",
     S4,
     [chk('admin 과 db 는 127.0.0.1 에만, web 은 모든 주소에 열려 있다',
          'p() { docker inspect -f "{{range \\$k, \\$v := .NetworkSettings.Ports}}{{\\$k}}{{range \\$v}}={{.HostIp}}:{{.HostPort}}{{end}} {{end}}" $1 2>/dev/null | tr " " "\\n" | grep . | sort -u | tr "\\n" " "; }; '
          'a=' + cid('/tmp/work/q4', 'admin') + '; d=' + cid('/tmp/work/q4', 'db') + '; w=' + cid('/tmp/work/q4', 'web') + '; '
          '[ "$(p $a)" = "9000/tcp=127.0.0.1:9000 " ] && [ "$(p $d)" = "5432/tcp=127.0.0.1:5432 " ] && p $w | grep -Eq "^80/tcp=(0\\.0\\.0\\.0|):8080"'),
      chk('세 서비스가 모두 돌고 있다',
          '[ "$(cd /tmp/work/q4 && docker compose ps --status running --services 2>/dev/null | sort | tr "\\n" " ")" = "admin db web " ]')])

b.nt('옛 호스트 이름을 네트워크 별칭으로 살리기',
     '`/tmp/work/q5` 의 app 은 옛 설정대로 `db.internal` 로 DB 에 접속하는데, Compose 의 DB 서비스 이름은 `postgres` 라 이름이 풀리지 않습니다(`docker compose logs app` 에 `cannot reach`). app 설정과 서비스 이름은 그대로 두고, postgres 가 기본 네트워크에서 `db.internal` 이라는 이름으로도 불리게 하세요.',
     '서비스의 `networks:` 아래 네트워크 이름(`default`)에 `aliases: [db.internal]` 를 주면 그 네트워크 안에서 다른 이름으로도 풀립니다. 바꾼 뒤 `docker compose up -d`, 그리고 `docker compose exec app getent hosts db.internal`.',
     "cd /tmp/work/q5\ncat >> compose.yaml <<'EOF'\n    networks:\n      default:\n        aliases: [db.internal]\nEOF\n"
     "docker compose up -d\ndocker compose exec app getent hosts db.internal\nsleep 3; docker compose logs --tail 2 app\n\n"
     "# 서비스 이름을 바꾸면 그 이름을 쓰던 다른 서비스가 모두 깨진다. 별칭은 옛 이름을 살려 두고 천천히 옮길 때 쓴다\n"
     "# 별칭은 그 네트워크 안에서만 통한다. 네트워크가 여럿이면 네트워크마다 적는다",
     S5,
     [chk('app 안에서 db.internal 이 postgres 컨테이너 주소로 풀린다',
          'a=' + cid('/tmp/work/q5', 'app') + '; p=' + cid('/tmp/work/q5', 'postgres') + '; [ -n "$a" ] && [ -n "$p" ] && ip=$(docker inspect -f "{{range .NetworkSettings.Networks}}{{.IPAddress}}{{end}}" $p) && '
          '[ -n "$ip" ] && [ "$(docker exec $a getent hosts db.internal 2>/dev/null | cut -d" " -f1)" = "$ip" ] && ! docker exec $a grep -q db.internal /etc/hosts && docker inspect -f "{{range .NetworkSettings.Networks}}{{.Aliases}}{{end}}" $p | grep -q db.internal'),
      chk('app 설정과 서비스 이름은 그대로다',
          '[ "$(cd /tmp/work/q5 && docker compose config --services 2>/dev/null | sort | tr "\\n" " ")" = "app postgres " ] && a=' + cid('/tmp/work/q5', 'app') + '; docker exec $a printenv DB_HOST 2>/dev/null | grep -qx db.internal')])

b.nt('로그가 디스크를 채우지 않게 크기 제한하기',
     '`/tmp/work/q6` 의 chatty 는 디버그 로그를 쉬지 않고 씁니다. 기본 json-file 로그는 크기 제한이 없어 디스크를 채웁니다. **chatty 만** 로그 파일 하나를 최대 `1m`, 파일 최대 `3` 개로 제한해 다시 띄우세요. quiet 는 다시 만들지 마세요.',
     '서비스의 `logging:` 에 `driver: json-file` 과 `options: {max-size: "1m", max-file: "3"}` 을 줍니다. `docker compose up -d` 는 설정이 바뀐 서비스만 다시 만듭니다. 확인은 `docker inspect -f \'{{json .HostConfig.LogConfig}}\' 컨테이너`.',
     "cd /tmp/work/q6\nsed -i '/^  chatty:/a\\    logging:\\n      driver: json-file\\n      options:\\n        max-size: \"1m\"\\n        max-file: \"3\"' compose.yaml\ncat compose.yaml\n"
     "docker compose up -d\ndocker inspect -f '{{json .HostConfig.LogConfig}}' $(docker compose ps -q chatty)\n\n"
     "# 서버 전체 기본값은 /etc/docker/daemon.json 의 log-opts 로 정한다. 이미 만든 컨테이너에는 적용되지 않아 다시 만들어야 한다\n"
     "# 로그를 지워도 컨테이너가 파일을 잡고 있으면 공간이 안 돌아온다. 처음부터 제한하는 편이 낫다",
     S6,
     [chk('chatty 의 로그가 1m × 3 개로 제한된다',
          'c=' + cid('/tmp/work/q6', 'chatty') + '; [ -n "$c" ] && [ "$(docker inspect -f "{{.State.Running}} {{.HostConfig.LogConfig.Type}} {{index .HostConfig.LogConfig.Config \\"max-size\\"}} {{index .HostConfig.LogConfig.Config \\"max-file\\"}}" $c 2>/dev/null)" = "true json-file 1m 3" ]'),
      chk('quiet 는 처음 그대로다', '[ "$(cd /tmp/work/q6 && docker compose ps -q quiet)" = "$(cat /tmp/work/.quiet6)" ] && [ "$(docker inspect -f "{{.State.Running}}" $(cat /tmp/work/.quiet6))" = true ]')])

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    1: '''cd /tmp/work/q1

# 비교하려고 고치기 전 결과를 남기고, 파일을 읽는다
docker compose config > /tmp/before.yaml
cat compose.yaml

''' + EX + '''# 공통 부분을 x-common 에 한 번만 적고(&common) 서비스마다 가져다 쓴다(<<: *common). team 값은 내 파일에 있는 것으로 쓴다
cat > compose.yaml <<'EOF'
x-common: &common
  image: alpine:3.19
  init: true
  restart: unless-stopped
  environment:
    TZ: Asia/Seoul
    LOG_FORMAT: json
  labels:
    team: shop

services:
  api:
    <<: *common
    command: ["sh", "-c", "echo api up; sleep 3600"]
  worker:
    <<: *common
    command: ["sh", "-c", "echo worker up; sleep 3600"]
  scheduler:
    <<: *common
    command: ["sh", "-c", "echo scheduler up; sleep 3600"]
EOF

# 차이가 맨 끝 x-common 블록뿐이면 맞다
docker compose config | diff /tmp/before.yaml -

# << 병합은 얕다. 서비스에서 environment 를 다시 적으면 공통 environment 전체를 덮어쓴다(키 하나만 더하려면 environment 자체를 앵커로 따로 둔다)''',
})

if __name__ == '__main__':
    preview(b)
