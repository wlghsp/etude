import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 745 Compose 운영 실습(단원 35 짝꿍): 프로파일·변수 우선순위·스케일·재시작 정책·일회성 job·프로젝트 이름.
# 비교한 세트와 겹치지 않는 이유:
#  - 237 (compose.yaml 쓰고 올리기·ps·logs·exec·environment·.env 치환·볼륨 유지·-p 로 프로젝트 하나 더·depends_on): 여기는 -p 대신 "폴더 이름이 같아 서로 덮어쓰는" 충돌을 name:/COMPOSE_PROJECT_NAME 으로 푼다(8번).
#  - 552 (networks 분리·healthcheck/service_healthy·unhealthy·--wait·up --build·-f 병합·override 이름·mem/cpu 제한): 여기는 healthcheck·병합·제한을 다시 쓰지 않는다.
#  - 531 (YAML 들여쓰기·필수 변수·변수 오타·포트 중복·이름 충돌·depends_on 기본·고아 컨테이너), 490 (${PORT:-8080}·오타 검증): 여기는 시작 실패가 아니라 "떠 있는데 값이 틀림/죽음/늘려야 함"을 다룬다.
#  - 490 (환경 변수로 포트 바꾸기 ${PORT:-8080}·오타로 검증 실패하는 파일 고치기): 여기 1~3번은 포트 치환이나 문법 오류가 아니라 프로파일·쉘 변수 우선순위·environment 대 env_file 충돌이 주제다.
#  - 343 (on-failure:3 과 RestartCount)과 겹치지 않도록 재시작 정책 대신 depends_on 의 condition: service_completed_successfully(6번)를 다룬다. 552:3 은 service_healthy 라 다른 조건이다.
#  - 퀴즈 148·175·206·240·245·253 은 profiles·--scale·run·restart 필드·변수 우선순위·env_file 을 개념(객관식/빈칸)으로만 묻는다. 여기서는 같은 주제를 실제 스택의 상태로 채점한다.
#  - 객관식/빈칸/순서는 위 퀴즈와 달리 ".env 는 컨테이너로 전달되지 않는다"(객관식), "--env-file"(빈칸), "죽은 서비스 하나만 고치기"(순서)를 다룬다. 형제 세트 743(컨테이너)·744(이미지)와는 단원이 다르다.
# 샌드박스 docker(dind) + docker compose v5.7.0. 이미지는 alpine, nginx:alpine 만 쓴다. 각 문제의 setup 은 앞 문제의 컨테이너·네트워크·볼륨·작업 폴더를 먼저 정리한다.

CLEAN = "docker image inspect alpine >/dev/null 2>&1 || docker pull -q alpine >/dev/null 2>&1 || true; docker image inspect nginx:alpine >/dev/null 2>&1 || docker pull -q nginx:alpine >/dev/null 2>&1 || true; docker rm -f $(docker ps -aq) >/dev/null 2>&1; docker network prune -f >/dev/null 2>&1; docker volume prune -af >/dev/null 2>&1; rm -rf /tmp/work /tmp/q*.txt /tmp/.etude_q*; "
def DIR(n): return f"mkdir -p /tmp/work/q{n}; "
def FILE(path, body): return f"cat > {path} <<'EOF'\n{body}\nEOF\n"
def UP(n): return f"cd /tmp/work/q{n} && docker compose up -d >/dev/null 2>&1; "

b = SetBuilder(745, 'Compose 운영 실습: 프로파일·변수 우선순위·스케일·재시작·프로젝트 이름',
               '이미 돌고 있는 Compose 스택을 운영하며 만나는 상황을 직접 고쳐 봅니다. 평소엔 꺼 두는 점검용 서비스를 프로파일로 켜고, 파일은 그대로 둔 채 쉘 변수로 값을 바꿔 띄우고, 환경 변수가 두 곳에서 겹칠 때 이기는 쪽을 찾아 한 곳으로 정리합니다. 서비스를 3대로 늘리다 걸리는 이름·포트 문제를 풀고, 실패하는 작업에 재시도 횟수를 정하고, 한 번만 실행하는 job(run --rm)을 돌리고, 죽은 서비스 하나만 고쳐 다시 올리고, 폴더 이름이 같아 서로 덮어쓰는 두 스택에 프로젝트 이름을 붙입니다.',
               'docker', '도커', 35, 90, '🧰',
               [{"title": "Compose 프로파일", "url": "https://docs.docker.com/compose/how-tos/profiles/"},
                {"title": "환경 변수 우선순위", "url": "https://docs.docker.com/compose/how-tos/environment-variables/envvars-precedence/"},
                {"title": "프로젝트 이름 정하기", "url": "https://docs.docker.com/compose/how-tos/project-name/"},
                {"title": "docker compose run", "url": "https://docs.docker.com/reference/cli/docker/compose/run/"}], 745)

COMPOSE1 = """services:
  web:
    image: nginx:alpine
  netcheck:
    image: alpine
    init: true
    command: sleep 3600
    profiles: [diag]
  seed:
    image: alpine
    init: true
    command: sleep 3600
    profiles: [seed]"""

# 1. 프로파일
b.nt('평소엔 꺼 둔 점검용 서비스만 함께 켜기',
     '`/tmp/work/q1` 의 스택은 `docker compose up -d` 로 `web` 만 떠 있습니다. 같은 `compose.yaml` 에 점검용 서비스 `netcheck` 와 초기 데이터를 넣는 `seed` 가 더 적혀 있지만 둘 다 평소에는 켜지지 않는 서비스입니다. 지금 네트워크 장애를 보고 있어서 **`netcheck` 만** `web` 과 함께 실행 중이어야 합니다. `seed` 는 데이터를 덮어쓰므로 켜면 안 됩니다. 그리고 **`netcheck` 를 켠 상태에서 실행될 서비스 이름들**을 한 줄에 하나씩 `/tmp/q1.txt` 에 저장하세요. `compose.yaml` 은 고치지 않습니다. (프로파일은 퀴즈에서 읽기만 했던 개념을 실제 스택에서 켜 보는 연습입니다.)',
     '`compose.yaml` 을 읽고 `netcheck` 와 `seed` 에 달린 표시를 찾아 보세요. 그 표시의 이름을 켜는 방법은 명령 앞 옵션과 환경 변수 두 가지가 있습니다. 서비스 이름만 한 줄씩 출력하는 `config` 의 옵션은 앞 단원 실습에서 썼습니다.',
     "cd /tmp/work/q1\ncat compose.yaml\ndocker compose --profile diag up -d\ndocker compose --profile diag config --services > /tmp/q1.txt\ncat /tmp/q1.txt\ndocker compose ps\n\n# profiles 가 적힌 서비스는 그 프로파일을 켜야만 대상이 된다. 켜는 법: --profile 이름, 또는 COMPOSE_PROFILES=이름 (config 도 같은 규칙으로 목록을 만든다)",
     CLEAN + DIR(1) + FILE('/tmp/work/q1/compose.yaml', COMPOSE1) + UP(1) + "cd /tmp/work/q1 && md5sum compose.yaml > /tmp/.etude_q1.md5; ",
     [chk('web 이 실행 중이다', 'cd /tmp/work/q1 && [ "$(docker compose ps --status running -q web | wc -l)" = 1 ]'),
      chk('netcheck 가 web 과 함께 실행 중이다', '[ "$(docker ps -q --filter label=com.docker.compose.project=q1 --filter label=com.docker.compose.service=netcheck --filter status=running | wc -l)" = 1 ]'),
      chk('seed 는 만들어지지 않았다', '[ "$(docker ps -aq --filter label=com.docker.compose.project=q1 --filter label=com.docker.compose.service=seed | wc -l)" = 0 ]'),
      chk('저장한 목록이 netcheck 를 켠 상태의 서비스 이름이다', '[ "$(sort /tmp/q1.txt | tr "\\n" " ")" = "netcheck web " ]'),
      chk('compose.yaml 은 그대로다', 'cd /tmp/work/q1 && md5sum -c /tmp/.etude_q1.md5 >/dev/null 2>&1')])

# 2. 쉘 변수가 .env 를 이긴다
b.nt('공용 파일은 그대로 두고 이번 한 번만 다른 값으로 띄우기',
     '`/tmp/work/q2` 의 `app` 은 환경 변수 `GREETING` 을 `compose.yaml` 의 `${GREETING:-hello-default}` 로 받고, 같은 폴더 `.env` 에 `GREETING=from-dotenv` 가 있어 지금은 그 값으로 떠 있습니다. 이번 한 번은 **`/tmp/work/q2/want.txt` 에 적힌 값**으로 `app` 을 띄워야 합니다. `compose.yaml` 과 `.env` 는 팀이 같이 쓰는 파일이라 **고치면 안 됩니다**. 새 값으로 `app` 컨테이너가 실행 중이게 만드세요. (변수 우선순위를 퀴즈에서 읽기만 했다면 이번에는 실제 스택에서 확인해 봅니다.)',
     '값이 들어오는 곳이 여러 군데이고 우선순위가 있습니다. 파일을 고치지 않고 이번 실행에만 값을 줄 수 있는 방법을 찾아 보세요. 새 값을 쓰려면 컨테이너가 다시 만들어져야 하고, `docker compose config` 로 어떤 값으로 풀리는지 미리 볼 수 있습니다.',
     "cd /tmp/work/q2\ncat want.txt\nGREETING=$(cat want.txt) docker compose config | grep GREETING\nGREETING=$(cat want.txt) docker compose up -d\ndocker compose exec app printenv GREETING\n\n# ${변수} 를 채울 때 쉘에 이미 있는 환경 변수가 .env 보다 우선한다. 설정이 바뀐 서비스는 up -d 때 컨테이너가 새로 만들어진다. (대안: --env-file 로 다른 파일을 읽게 해도 된다)",
     CLEAN + DIR(2) + FILE('/tmp/work/q2/compose.yaml', "services:\n  app:\n    image: alpine\n    init: true\n    command: sleep 3600\n    environment:\n      GREETING: ${GREETING:-hello-default}") + "printf 'GREETING=from-dotenv\\n' > /tmp/work/q2/.env; echo \"w$(date +%s)$$\" > /tmp/work/q2/want.txt; " + UP(2) + "cd /tmp/work/q2 && md5sum compose.yaml .env > /tmp/.etude_q2.md5; ",
     [chk('app 이 실행 중이다', 'cd /tmp/work/q2 && [ "$(docker compose ps --status running -q app | wc -l)" = 1 ]'),
      chk('app 컨테이너 안의 GREETING 이 want.txt 의 값이다', 'cd /tmp/work/q2 && [ "$(docker compose exec -T app printenv GREETING)" = "$(cat want.txt)" ]'),
      chk('compose.yaml 과 .env 는 그대로다', 'cd /tmp/work/q2 && md5sum -c /tmp/.etude_q2.md5 >/dev/null 2>&1')])

# 3. environment 가 env_file 을 이긴다
b.nt('같은 변수가 두 곳에 있어 파일의 값이 안 먹는다',
     '`/tmp/work/q3` 의 `app` 은 `env_file: app.env` 로 설정 파일을 읽고, `environment` 에도 몇 개를 적었습니다. 운영팀은 **`LEVEL` 을 `app.env` 한 곳에서만** 관리하려는데, 컨테이너 안의 `LEVEL` 이 `app.env` 의 값과 다릅니다. `app.env` 의 `LEVEL` 값이 컨테이너에 들어가도록 `compose.yaml` 을 고쳐 반영하세요. `app.env` 는 고치지 않고, `environment` 에 적힌 다른 값(`EXTRA`)은 계속 들어가 있어야 합니다. 나중에 `app.env` 의 `LEVEL` 을 바꾸고 다시 올리면 그 값이 따라와야 합니다. (퀴즈에서 읽은 environment 와 env_file 의 우선순위를 실제 스택에서 고쳐 보는 문제입니다.)',
     '`docker compose config` 는 두 곳을 합친 최종 값을 보여 줍니다. 같은 이름이 `env_file` 과 `environment` 에 모두 있을 때 어느 쪽이 이기는지 확인해 보고, 겹치는 쪽을 정리하세요.',
     "cd /tmp/work/q3\ncat app.env\ndocker compose config | grep -A4 environment\nsed -i '/LEVEL: info/d' compose.yaml\ndocker compose up -d\ndocker compose exec app sh -c 'echo $LEVEL $EXTRA'\n\n# environment 에 적은 값이 env_file 의 값보다 우선한다. 겹친 LEVEL 줄을 environment 에서 지우면 app.env 의 값이 들어온다",
     CLEAN + DIR(3) + FILE('/tmp/work/q3/compose.yaml', "services:\n  app:\n    image: alpine\n    init: true\n    command: sleep 3600\n    env_file: app.env\n    environment:\n      LEVEL: info\n      EXTRA: keepme") + "printf \"LEVEL=trace-$(date +%s)\\nREGION=ap-1\\n\" > /tmp/work/q3/app.env; " + UP(3) + "cd /tmp/work/q3 && md5sum app.env > /tmp/.etude_q3.md5; ",
     [chk('app 이 실행 중이다', 'cd /tmp/work/q3 && [ "$(docker compose ps --status running -q app | wc -l)" = 1 ]'),
      chk('컨테이너 안의 LEVEL 이 app.env 의 값이다', 'cd /tmp/work/q3 && [ "$(docker compose exec -T app printenv LEVEL)" = "$(sed -n "s/^LEVEL=//p" app.env)" ]'),
      chk('environment 의 다른 값은 그대로 들어 있다', 'cd /tmp/work/q3 && [ "$(docker compose exec -T app printenv EXTRA)" = keepme ]'),
      chk('app.env 의 값을 바꾸면 다시 올릴 때 따라온다', 'rm -rf /tmp/chk3; cp -r /tmp/work/q3 /tmp/chk3 && cd /tmp/chk3 && sed -i "s/^LEVEL=.*/LEVEL=probe-1/" app.env && timeout 10 docker compose -p chk3probe up -d >/dev/null 2>&1; r=$(docker compose -p chk3probe exec -T app printenv LEVEL 2>/dev/null); docker compose -p chk3probe down -t 0 -v >/dev/null 2>&1; rm -rf /tmp/chk3; [ "$r" = probe-1 ]'),
      chk('app.env 는 그대로다', 'cd /tmp/work/q3 && md5sum -c /tmp/.etude_q3.md5 >/dev/null 2>&1')])

# 4. 스케일
b.nt('web 을 3대로 늘리기',
     '`/tmp/work/q4` 의 `web`(nginx)이 1대로 실행 중인데 요청이 늘어 **3대**가 필요합니다. 서비스 개수를 늘려 3대가 모두 실행 중이게 하세요. 한 번에 안 되면 출력되는 경고와 오류를 읽고 `compose.yaml` 에서 걸림돌을 찾아 고치세요. 3대 모두 요청에 응답해야 합니다.',
     '`docker compose up --help` 에서 개수를 정하는 옵션을 찾을 수 있습니다(파일에 적는 방법도 있습니다). 경고 문장과 오류 문장이 각각 어느 설정을 가리키는지 읽어 보세요. 같은 호스트 쪽 자원을 여러 대가 동시에 가질 수는 없습니다.',
     "cd /tmp/work/q4\ndocker compose up -d --scale web=3     # 경고와 오류를 읽는다\nsed -i '/container_name/d' compose.yaml\nsed -i 's/8080:80/8080-8082:80/' compose.yaml\ndocker compose up -d --scale web=3\ndocker compose ps\n\n# 같은 이름·같은 호스트 포트는 컨테이너 한 개만 쓸 수 있어 늘릴 수 없다. container_name 을 지우고 호스트 포트는 범위(또는 컨테이너 쪽 포트만)로 바꾼다",
     CLEAN + DIR(4) + FILE('/tmp/work/q4/compose.yaml', "services:\n  web:\n    image: nginx:alpine\n    container_name: web\n    ports:\n      - \"8080:80\"") + UP(4),
     [chk('web 이 3대 실행 중이다', 'cd /tmp/work/q4 && [ "$(docker compose ps --status running -q web | wc -l)" = 3 ]'),
      chk('3대 모두 요청에 응답한다', 'n=0; cd /tmp/work/q4 && for id in $(docker compose ps --status running -q web); do docker exec $id wget -qO- -T 3 http://127.0.0.1/ 2>/dev/null | grep -qi nginx && n=$((n+1)); done; [ "$n" = 3 ]')])

# 5. run --rm 일회성 job
b.nt('한 번만 도는 job 을 실행하고 자국 남기지 않기',
     '`/tmp/work/q5/compose.yaml` 에는 상시 서비스 `web` 과, 평소에는 켜지지 않는 일회성 작업 서비스 `report` 가 있습니다. `report` 는 이름 있는 볼륨을 `/out` 에 연결해 두고 `/out/result.txt` 에 글자를 쓰는 작업입니다. 이번에는 **`/tmp/work/q5/ticket.txt` 에 적힌 값**이 `/out/result.txt` 에 들어가게 `report` 를 **한 번** 실행하세요. `compose.yaml` 은 고치지 않고, 끝난 뒤 **`report` 컨테이너가 남아 있으면 안 됩니다**. 결과는 compose 프로젝트의 볼륨에 남아야 합니다.',
     'compose 의 하위 명령 중 스택 정의를 그대로 쓰면서 서비스 하나를 일회성으로 돌리는 것이 있습니다. 서비스의 command 를 이번 실행에만 바꿀 수 있고, 끝난 컨테이너를 정리하는 옵션도 있습니다. 하위 명령 목록은 `docker compose --help` 로 볼 수 있습니다.',
     "cd /tmp/work/q5\ncat ticket.txt\ndocker compose run --rm report sh -c \"echo $(cat ticket.txt) > /out/result.txt\"\ndocker ps -a\n\n# run 은 서비스 정의(볼륨·환경 변수·네트워크)를 그대로 쓰는 새 컨테이너를 만든다. 서비스 이름 뒤에 명령을 쓰면 command 를 대체하고, --rm 이면 끝난 뒤 컨테이너가 지워진다",
     CLEAN + DIR(5) + FILE('/tmp/work/q5/compose.yaml', "services:\n  web:\n    image: nginx:alpine\n  report:\n    image: alpine\n    profiles: [jobs]\n    volumes:\n      - out:/out\n    command: [\"sh\", \"-c\", \"echo placeholder > /out/result.txt\"]\nvolumes:\n  out:") + "echo \"tk-$(date +%s)$$\" > /tmp/work/q5/ticket.txt; " + UP(5) + "cd /tmp/work/q5 && md5sum compose.yaml > /tmp/.etude_q5.md5; ",
     [chk('결과가 compose 프로젝트의 볼륨에 저장됐다', '[ "$(docker volume inspect -f \'{{index .Labels "com.docker.compose.project"}}\' q5_out 2>/dev/null)" = q5 ]'),
      chk('result.txt 에 ticket.txt 의 값이 들어 있다', '[ "$(docker volume inspect -f \'{{index .Labels "com.docker.compose.project"}}\' q5_out 2>/dev/null)" = q5 ] && [ "$(docker run --rm -v q5_out:/out alpine cat /out/result.txt)" = "$(cat /tmp/work/q5/ticket.txt)" ]'),
      chk('report 컨테이너가 남아 있지 않다', '[ "$(docker volume inspect q5_out >/dev/null 2>&1; echo $?)" = 0 ] && [ "$(docker ps -aq --filter label=com.docker.compose.project=q5 --filter label=com.docker.compose.service=report | wc -l)" = 0 ]'),
      chk('web 은 계속 실행 중이고 compose.yaml 은 그대로다', 'cd /tmp/work/q5 && [ "$(docker compose ps --status running -q web | wc -l)" = 1 ] && md5sum -c /tmp/.etude_q5.md5 >/dev/null 2>&1')])

COMPOSE6 = """services:
  migrate:
    image: alpine
    init: true
    command: sh -c "sleep 2; echo v1 > /shared/schema"
    volumes:
      - shared:/shared
  app:
    image: alpine
    init: true
    volumes:
      - shared:/shared
    depends_on:
      - migrate
    command:
      - sh
      - -c
      - |
        if [ -f /shared/schema ]; then echo "READY $$(cat /shared/schema)"; else echo "FAILED no schema"; fi
        sleep 3600
volumes:
  shared:"""

# 6. 준비 작업이 끝난 뒤에만 앱 시작
b.nt('준비 작업이 끝난 뒤에만 앱 시작하기',
     '`/tmp/work/q6` 의 `migrate` 는 2초쯤 걸려 공유 볼륨에 `/shared/schema` 를 만들고 **정상 종료**하는 일회성 준비 작업이고, `app` 은 시작할 때 그 파일이 있는지 보고 로그에 `READY` 또는 `FAILED` 를 한 번 남깁니다. `depends_on` 이 적혀 있는데도 지금 `app` 의 로그에는 `FAILED` 가 있습니다. `app` 이 **`migrate` 가 성공적으로 끝난 뒤에만** 시작되도록 `compose.yaml` 을 고쳐 반영하세요. 반영한 `app` 컨테이너의 로그에는 `READY` 만 있어야 하고, 볼륨이 비어 있는 새 환경에서 올려도 같은 결과여야 합니다.',
     '`depends_on` 을 짧게 적으면 상대 컨테이너가 시작되기만 기다립니다. 서비스 이름 아래에 `condition` 을 적는 긴 형태에서, 상대가 끝나서 성공한 것을 뜻하는 값을 Compose 문서의 depends_on 항목에서 찾아 보세요. 고친 뒤 `up -d` 만으로 떠 있던 app 이 다시 만들어지는지는 직접 로그로 확인하세요.',
     "cd /tmp/work/q6\ndocker compose logs app\nsed -i 's/^      - migrate$/      migrate:\\n        condition: service_completed_successfully/' compose.yaml\ndocker compose down -v\ndocker compose up -d\ndocker compose logs app\n\n# 짧은 depends_on 은 migrate 컨테이너가 시작되기만 기다린다. condition: service_completed_successfully 는 migrate 가 종료 코드 0 으로 끝날 때까지 app 을 기다리게 한다(실패하면 app 은 시작되지 않는다)",
     CLEAN + DIR(6) + FILE('/tmp/work/q6/compose.yaml', COMPOSE6) + UP(6) + "sleep 3; ",
     [chk('app 이 migrate 의 정상 종료를 기다리도록 compose 가 해석한다', 'cd /tmp/work/q6 && docker compose config --format json | tr -d " \\n" | grep -q "\\"depends_on\\":{\\"migrate\\":{\\"condition\\":\\"service_completed_successfully\\""'),
      chk('실행 중인 app 의 로그에 READY 만 있다', 'cd /tmp/work/q6 && [ "$(docker compose ps --status running -q app | wc -l)" = 1 ] && docker compose logs app 2>/dev/null | grep -q READY && ! docker compose logs app 2>/dev/null | grep -q FAILED'),
      chk('빈 볼륨의 새 프로젝트로 올려도 READY 가 나온다', 'rm -rf /tmp/chk6; cp -r /tmp/work/q6 /tmp/chk6 && cd /tmp/chk6 && timeout 12 docker compose -p chk6probe up -d >/dev/null 2>&1; r=$(docker compose -p chk6probe logs app 2>/dev/null); docker compose -p chk6probe down -t 0 -v >/dev/null 2>&1; rm -rf /tmp/chk6; echo "$r" | grep -q READY && ! echo "$r" | grep -q FAILED')])

# 7. 죽은 서비스 하나만 고치기
COMPOSE7 = """services:
  db:
    image: alpine
    init: true
    command: sleep 3600
  api:
    image: alpine
    init: true
    environment:
      MODE: stagng
    command:
      - sh
      - -c
      - |
        case "$$MODE" in
          staging|prod) echo "api ready ($$MODE)"; sleep 3600 ;;
          *) echo "unknown MODE: $$MODE" >&2; exit EXITCODE ;;
        esac"""
b.nt('죽은 서비스 하나만 고쳐서 다시 올리기',
     '`/tmp/work/q7` 스택에는 서비스가 둘 있는데 하나가 올라오자마자 `Exited` 로 죽어 있습니다. 나머지는 정상이고, 정상인 서비스의 컨테이너 안에는 **모아 둔 임시 파일이 있어 지우거나 다시 만들면 안 됩니다**. 죽은 서비스의 **종료 코드**를 숫자만 `/tmp/q7.txt` 에 저장한 다음(컨테이너가 새로 만들어지면 기록이 사라집니다), 원인을 찾아 고쳐서 그 서비스가 실행 중이게 만드세요. 정상인 서비스의 컨테이너는 그대로여야 합니다.',
     '멈춘 컨테이너도 목록에 나오게 하면 종료 코드가 함께 보입니다. 로그는 서비스 단위로 볼 수 있고, 설정을 고친 뒤 다시 올릴 때 compose 는 설정이 바뀐 서비스만 새로 만듭니다. 전체를 내렸다 올릴 필요가 있는지 생각해 보세요.',
     "cd /tmp/work/q7\ndocker compose ps -a                                  # api 가 Exited (숫자)\ndocker compose ps -a --format '{{.ExitCode}}' --filter status=exited\ndocker compose logs api                               # unknown MODE: stagng\ndocker compose ps -a --format '{{.Service}} {{.ExitCode}}' | grep '^api ' | cut -d' ' -f2 > /tmp/q7.txt\nsed -i 's/stagng/staging/' compose.yaml\ndocker compose up -d\ndocker compose ps\n\n# up -d 는 설정이 달라진 api 만 다시 만든다. down 후 up 을 하면 db 컨테이너도 새로 만들어져 안의 파일을 잃는다",
     CLEAN + DIR(7) + FILE('/tmp/work/q7/compose.yaml', COMPOSE7) + "code=$(( $(date +%s) % 40 + 21 )); sed -i \"s/EXITCODE/$code/\" /tmp/work/q7/compose.yaml; echo $code > /tmp/.etude_q7code; " + UP(7) + "cd /tmp/work/q7 && for i in 1 2 3 4 5 6 7 8; do [ \"$(docker compose ps -a --status exited -q | wc -l)\" = 1 ] && break; sleep 1; done; docker compose exec -T db touch /tmp/alive; docker compose ps -q db > /tmp/.etude_q7db; ",
     [chk('죽은 서비스의 종료 코드를 저장했다', '[ "$(tr -d " \\n" < /tmp/q7.txt)" = "$(cat /tmp/.etude_q7code)" ]'),
      chk('고친 서비스가 실행 중이다', 'cd /tmp/work/q7 && [ "$(docker compose ps --status running -q api | wc -l)" = 1 ] && docker compose logs api 2>/dev/null | grep -q "ready"'),
      chk('정상이던 서비스의 컨테이너는 그대로다', 'cd /tmp/work/q7 && [ "$(docker compose ps -q db)" = "$(cat /tmp/.etude_q7db)" ] && docker compose exec -T db test -f /tmp/alive')])

# 8. 프로젝트 이름 충돌
b.nt('폴더 이름이 같은 두 스택이 서로 덮어쓴다',
     '`/tmp/work/q8` 에는 두 체크아웃 `blue/app` 과 `green/app` 이 있습니다. 둘 다 폴더 이름이 `app` 이라 compose 가 **같은 프로젝트로 취급**합니다. 지금은 `blue/app` 에서만 올려 둔 상태이고, `green/app` 에서도 `docker compose up -d` 를 하면 blue 의 컨테이너가 **지워지고 green 것으로 바뀝니다**. 두 스택이 동시에 실행 중이고, **각 폴더에서 `-p` 없이 `docker compose ps` 를 하면 자기 컨테이너가 보이게** 파일 쪽을 고치세요. 폴더 이름은 바꾸지 않습니다. `blue/app` 의 `web` 은 `COLOR=blue`, `green/app` 의 `web` 은 `COLOR=green` 이어야 합니다.',
     '프로젝트 이름은 기본값이 폴더 이름이지만, 명령을 칠 때마다 옵션으로 주지 않아도 파일 쪽에서 정해 둘 수 있습니다. 공식 문서의 프로젝트 이름 정하기 항목에서 우선순위와 방법을 찾아 보세요. 지금 어떤 프로젝트가 떠 있는지는 compose 의 목록 명령으로 볼 수 있습니다.',
     "cd /tmp/work/q8/blue/app\nsed -i '1i name: blue-app' compose.yaml\ndocker compose up -d\ncd /tmp/work/q8/green/app\necho 'COMPOSE_PROJECT_NAME=green-app' > .env\ndocker compose up -d\ndocker compose ls\n\n# 프로젝트 이름은 compose.yaml 의 name: 이나 .env 의 COMPOSE_PROJECT_NAME 으로 폴더 이름 대신 정할 수 있다. 이름이 다르면 컨테이너·네트워크 이름이 달라져 서로 덮어쓰지 않는다",
     CLEAN + "for c in blue green; do mkdir -p /tmp/work/q8/$c/app; printf \"services:\\n  web:\\n    image: alpine\\n    init: true\\n    command: sleep 3600\\n    environment:\\n      COLOR: $c\\n\" > /tmp/work/q8/$c/app/compose.yaml; done; cd /tmp/work/q8/blue/app && docker compose up -d >/dev/null 2>&1; ",
     [chk('blue/app 에서 -p 없이 ps 하면 blue 의 web 이 보인다', 'cd /tmp/work/q8/blue/app && id=$(docker compose ps -q web | head -1) && [ -n "$id" ] && [ "$(docker inspect -f "{{.State.Running}}" $id)" = true ] && [ "$(docker exec $id printenv COLOR)" = blue ]'),
      chk('green/app 에서 -p 없이 ps 하면 green 의 web 이 보인다', 'cd /tmp/work/q8/green/app && id=$(docker compose ps -q web | head -1) && [ -n "$id" ] && [ "$(docker inspect -f "{{.State.Running}}" $id)" = true ] && [ "$(docker exec $id printenv COLOR)" = green ]'),
      chk('두 스택은 서로 다른 프로젝트다', 'a=$(cd /tmp/work/q8/blue/app && docker compose ps -q web | head -1); c=$(cd /tmp/work/q8/green/app && docker compose ps -q web | head -1); [ -n "$a" ] && [ -n "$c" ] && [ "$a" != "$c" ] && [ "$(docker inspect -f "{{index .Config.Labels \\"com.docker.compose.project\\"}}" $a)" != "$(docker inspect -f "{{index .Config.Labels \\"com.docker.compose.project\\"}}" $c)" ]')])

# 9. 객관식: .env 는 컨테이너로 넘어가지 않는다
b.choice('.env 의 변수는 컨테이너 안에서 보일까',
         '`compose.yaml` 의 `app` 서비스는 `image: alpine` 과 `command: sleep 3600` 만 있고 `environment`·`env_file` 은 없습니다. 같은 폴더의 `.env` 에는 `DB_PASSWORD=pw1` 이 적혀 있습니다. `docker compose up -d` 를 한 뒤 `docker compose exec app printenv DB_PASSWORD` 를 하면 어떻게 될까요?',
         '`.env` 가 하는 일이 "파일 안의 `${}` 를 채우는 것"인지 "컨테이너에 변수를 넣는 것"인지 떠올려 보세요.',
         ['출력이 없고 종료 코드 1 로 끝난다 (변수 없음)', '`pw1` 이 출력된다 (.env 는 서비스 전체에 전달)', '빈 줄이 출력된다 (값만 빈 변수가 생김)', '사용되지 않은 변수라며 up 이 오류로 멈춘다'], 0,
         '`.env` 는 compose 가 `compose.yaml` 안의 `${변수}` 를 채울 때 읽는 입력일 뿐이고, 컨테이너로 자동 전달되지 않습니다. 직접 실행해 보면 `printenv` 가 아무것도 출력하지 않고 종료 코드 1 로 끝납니다. 컨테이너에 넣으려면 `environment: DB_PASSWORD: ${DB_PASSWORD}` 처럼 받아서 넘기거나 `env_file` 로 파일을 연결해야 합니다. 쓰이지 않은 변수는 오류가 아니라 그냥 무시됩니다.')

# 10. 빈칸: --env-file
b.fill('.env 대신 다른 변수 파일로 채우기',
       '같은 `compose.yaml` 을 환경별로 쓰려고 `${변수}` 에 들어갈 값을 `staging.env` 와 `prod.env` 로 나눠 두었습니다. 기본 `.env` 대신 **지정한 파일에서 변수 값을 읽어** 올리는 명령의 빈칸을 채우세요. (`docker compose` 바로 뒤에 붙는 옵션입니다.)',
       '옵션 이름에는 "환경(env)"과 "파일(file)"이 모두 들어갑니다. 서비스 쪽 `env_file` 키와는 다른 것입니다.',
       'docker compose {0} staging.env up -d', ['--env-file', '--file', '--profile', '--project-directory'], [0],
       '`--env-file` 은 compose 가 `${변수}` 를 채울 때 읽는 파일을 기본 `.env` 대신 지정합니다. `--file`(`-f`)은 compose 파일 자체를 지정하는 옵션이라 변수 파일을 넣으면 YAML 로 읽으려다 실패합니다. `--profile` 은 켤 프로파일 이름, `--project-directory` 는 기준 폴더입니다. 서비스 안에서 쓰는 `env_file:` 키는 컨테이너 환경 변수를 파일에서 읽는 별개의 설정입니다.')

# 11. 순서
b.order('새 버전 이미지로 한 서비스만 교체하는 순서',
        '`web` 서비스를 `nginx:1.27-alpine` 에서 새 태그로 올리면서, 스택의 다른 서비스는 그대로 두려 합니다. 설정에 반영된 태그를 눈으로 확인하지 않은 채 이미지를 받을 수는 없고, 받는 이미지는 파일에 적힌 태그를 따릅니다. 교체 중 멈추는 시간을 줄이려고 새 이미지는 컨테이너를 바꾸기 전에 미리 받아 둡니다. 옛 이미지는 컨테이너가 쓰는 동안에는 지울 수 없습니다. 이 조건을 모두 만족하는 순서로 카드를 놓으세요.',
        '각 카드가 앞 카드의 결과에 기대는지, 아니면 앞 카드가 끝나야만 가능한지 하나씩 따져 보세요.',
        ['`docker compose up -d web` 으로 web 만 새 이미지의 컨테이너로 교체한다', '`docker compose config` 로 web 의 이미지 태그가 새 값으로 풀렸는지 확인한다', '더 이상 쓰이지 않는 옛 버전 이미지를 `docker image rm` 으로 지운다', '`docker compose pull web` 으로 새 이미지를 미리 받아 둔다', '`compose.yaml` 의 web 이미지 태그를 새 버전으로 고친다'], [4, 1, 3, 0, 2],
        '파일의 태그를 고치고, `config` 로 풀린 값을 확인한 뒤, `pull` 로 새 이미지를 받아 두고, `up -d web` 으로 web 컨테이너만 교체합니다. 옛 이미지는 교체가 끝나 더 이상 컨테이너가 쓰지 않을 때 지울 수 있습니다. `up -d web` 은 서비스 이름을 지정했으므로 다른 서비스는 건드리지 않습니다. `up` 도 이미지가 없으면 스스로 받아 오지만, 그러면 받는 동안 교체가 늦어지므로 미리 `pull` 해 둡니다.')

if __name__ == '__main__':
    preview(b)
