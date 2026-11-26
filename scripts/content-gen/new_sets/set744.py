import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 744 도커 이미지와 Dockerfile 실전: 캐시 순서·.dockerignore 함정·ENTRYPOINT 스크립트·빌드 인자 노출·digest 고정·이미지 옮기기·라벨 정리.
# 단원 33(이미지와 Dockerfile)의 퀴즈 주제(빌드 컨텍스트·.dockerignore, 레이어 캐시 순서, CMD/ENTRYPOINT, ARG/ENV, 태그·digest, history/inspect, save/load)를 실습으로 옮긴다.
# 이미지는 alpine:3.19 만 쓴다(빌드는 COPY/RUN 의 busybox 도구만 사용, 네트워크 불필요).
#
# 비교한 세트와 겹치지 않는 이유 (모두 전체를 읽고 확인):
#  - 553(작게·안전하게: 크기 비교·history 큰 레이어·RUN 캐시 정리·멀티 스테이지·비루트·latest 고정 태그, fill digests): 크기·보안 위주. 이 세트는 캐시 "순서", digest 로 FROM 고정(553 은 태그 고정과 digest 열 보기까지만), 비밀 빌드 인자의 history 노출.
#  - 485(멀티 스테이지·--target·--build-arg·ARG→ENV·.dockerignore 기본·CACHED/--no-cache·RUN 합치기·-f·-t 여러 개), 346(첫 이미지·CMD 갈아끼우기·ENV·ARG→ENV·캐시 재빌드·.dockerignore 예외·비루트):
  #   캐시 순서 고치기(소스만 바꾼 재빌드에서 설치 단계가 재사용되게), .dockerignore 의 *.log 가 하위 폴더에는 안 먹는 함정은 새 각도.
#  - 490(ENTRYPOINT 두고 CMD 바꾸기, exec 형식 $변수), 234(ENTRYPOINT 와 실행 인자): ENTRYPOINT 스크립트가 받은 명령을 exec 로 넘기게 고치기는 새 각도.
#  - 8·337(save/load 한 이미지), 501(build secret): 여러 이미지를 gzip 한 파일로 묶기, ID 로 save 한 파일을 load 하면 이름이 없다는 함정, ARG 값이 history 에 남는 것을 찾아 지우기는 새 각도.
#  - 247·257(라벨 필터 fill/order), 337(dangling 정리): 라벨 값으로 골라 지우되 이름 둘 달린 이미지·실행 중 컨테이너가 쓰는 이미지·비슷한 라벨 값을 구분하는 터미널 실습은 새 각도.
#  - 532(ENV 로 넣은 비밀번호가 history 에 보임, inspect 로 env 읽기): 532 는 ENV 값이 실행 중 env 에도 보이는 경우다. 744:4 는 ARG 라서 실행 중 env 에는 없는데 history 에는 남는다는 반직관적 사실을 찾아내고(값을 직접 읽음), 값이 안 남는 이미지로 다시 만든다.
#  - 352(라벨로 prune --filter 는 컨테이너 대상, image prune -a, dangling 정리): 744:8 은 이미지를 lifecycle 라벨 값으로 고르되 이름이 둘 달린 이미지·라벨 값이 비슷한(scratch-old)·라벨이 없는·실행 중 컨테이너가 쓰는 이미지를 구분하는 선별이 핵심이다(352 는 범위 지정 없이 "쓰지 않는 것 전부"를 지웠다).
#  - 521(.dockerignore 가 COPY 파일을 숨김, 컨텍스트 밖 COPY, --no-cache), 519~520(네트워크·볼륨), 528~529(레지스트리) 와 겹치지 않는다.
#  - 퀴즈: 221 의 ! 예외(올바른 순서만), 167·243 의 캐시 순서와 달리 "! 를 *.log 앞에 쓰면" 은 새 질문. fill 은 build --pull, order 는 digest 로 고정하는 순서(기존 order 에 없음).

PRE = ("docker rm -f $(docker ps -aq) >/dev/null 2>&1; "
       "docker rmi -f shop:1 shop:2 t2 t3 portal:1 portal:2 svc/api:1.0 svc/worker:1.0 svc/report:3.1 pinned:1 "
       "reports/export:4 reports/export:latest billing/api:2 billing/cron:2 billing/web:2 billing/worker:2 tools/lint:1 tools/fmt:1 >/dev/null 2>&1; "
       "rm -rf /tmp/work /tmp/q*.txt /tmp/transfer /tmp/incoming /root/.q2.md5 /root/.q4.md5 /root/.q6.md5 /root/.q6.id; mkdir -p /tmp/work; "
       "docker image inspect alpine:3.19 >/dev/null 2>&1 || docker pull -q alpine:3.19 >/dev/null 2>&1; true\n")


def F(path, body):
    return f"mkdir -p $(dirname {path}); cat > {path} <<'EOF'\n{body}\nEOF\n"


b = SetBuilder(744, '이미지와 Dockerfile 실전: 캐시 순서·.dockerignore 함정·ENTRYPOINT·digest 고정·이미지 옮기기',
               '소스만 고쳤는데 의존성이 매번 다시 설치되는 Dockerfile 순서 고치기, .dockerignore 의 *.log 가 하위 폴더에는 안 먹는 함정, ENTRYPOINT 스크립트가 받은 명령을 넘겨 실행하게 하기, 빌드 인자로 넣은 비밀번호가 이미지 기록에 남는 것 찾아 없애기, 이미지 둘을 파일 하나로 묶기, 이름 없이 불러와진 이미지에 이름 붙이기, 베이스 이미지를 digest 로 고정하기, 라벨로 골라 이미지 정리하기를 직접 해 봅니다.',
               'docker', '도커', 33, 90, '🧱',
               [{"title": "빌드 캐시", "url": "https://docs.docker.com/build/cache/"}, {"title": ".dockerignore", "url": "https://docs.docker.com/build/concepts/context/#dockerignore-files"}, {"title": "docker image save", "url": "https://docs.docker.com/reference/cli/docker/image/save/"}, {"title": "docker image prune", "url": "https://docs.docker.com/reference/cli/docker/image/prune/"}], 744)

# 1 ------------------------------------------------------------
b.nt('소스만 고쳤는데 설치 단계가 매번 다시 돈다',
     '**상황** — `/tmp/work/q1` 의 앱은 `main.sh`(소스)를 자주 고치고, `requirements.txt`(의존성 목록)는 거의 안 바꿉니다. 그런데 `main.sh` 한 줄만 고쳐도 의존성 설치 단계(`RUN`)가 **매번 처음부터 다시** 실행됩니다. 여기서는 설치를 "빌드할 때마다 새 번호(`/opt/deps.id`)를 적는 단계"로 흉내 냅니다. 설치 단계가 다시 돌면 번호가 바뀌고, 재사용되면 같습니다.\n\n**할 일**\n1. `Dockerfile` 을 고치세요. (베이스는 그대로 `alpine:3.19`)\n2. 지금의 `main.sh`(v1)로 `shop:1` 을 빌드하세요.\n3. `main.sh` 의 `v1` 을 `v2` 로 고치고 `shop:2` 를 빌드하세요.\n\n두 이미지의 `/opt/deps.id` 가 **같아야** 합니다(설치 단계가 두 번째 빌드에서 재사용됨). `requirements.txt` 는 고치지 마세요.',
     '레이어 캐시는 위에서 아래로 이어지다가, 한 줄이 바뀌면 그 아래 줄은 모두 다시 실행됩니다. 설치 단계가 어떤 파일에 의존하는지 보고, 그 파일만 먼저 이미지에 넣을 방법을 생각해 보세요. 빌드 출력의 `CACHED` 표시로 확인할 수 있습니다.',
     "cd /tmp/work/q1\ncat > Dockerfile <<'EOF'\nFROM alpine:3.19\nWORKDIR /app\nCOPY requirements.txt /app/\nRUN sort requirements.txt > /opt/deps.list && cat /proc/sys/kernel/random/uuid > /opt/deps.id\nCOPY . /app\nCMD [\"sh\", \"/app/main.sh\"]\nEOF\ndocker build -t shop:1 .\nsed -i 's/v1/v2/' main.sh\ndocker build -t shop:2 .\ndocker run --rm --entrypoint cat shop:1 /opt/deps.id\ndocker run --rm --entrypoint cat shop:2 /opt/deps.id\n\n# 의존성 목록만 먼저 복사해 설치하고, 소스는 그 뒤에 복사한다. main.sh 만 바뀌면 설치 단계는 CACHED 로 재사용된다",
     PRE + "docker builder prune -af >/dev/null 2>&1\n" +
     F('/tmp/work/q1/Dockerfile', 'FROM alpine:3.19\nWORKDIR /app\nCOPY . /app\nRUN sort requirements.txt > /opt/deps.list && cat /proc/sys/kernel/random/uuid > /opt/deps.id\nCMD ["sh", "/app/main.sh"]') +
     F('/tmp/work/q1/requirements.txt', 'flask\nrequests\npyyaml') + F('/tmp/work/q1/main.sh', 'echo release v1'),
     [chk('shop:1 이 v1 소스로 만들어져 있다', '[ "$(docker run --rm shop:1 2>/dev/null)" = "release v1" ]'),
      chk('shop:2 가 v2 소스로 만들어져 있다', '[ "$(docker run --rm shop:2 2>/dev/null)" = "release v2" ]'),
      chk('소스만 바뀐 두 번째 빌드에서 설치 단계가 다시 실행되지 않았다', 'A=$(docker run --rm --entrypoint cat shop:1 /opt/deps.id 2>/dev/null); B=$(docker run --rm --entrypoint cat shop:2 /opt/deps.id 2>/dev/null); [ ${#A} -eq 36 ] && [ "$A" = "$B" ] && [ "$(docker run --rm --entrypoint cat shop:2 /opt/deps.list)" = "$(sort /tmp/work/q1/requirements.txt)" ]'),
      chk('이미지가 이 폴더의 Dockerfile 로 처음부터(alpine:3.19 에서) 만들어진다', 'cd /tmp/work/q1 && grep -m1 -i "^FROM" Dockerfile | grep -q "alpine:3.19" && grep -i "^RUN" Dockerfile | grep -q "kernel/random/uuid" && awk \'toupper($1)=="RUN"{seen=1} !seen && (toupper($1)=="COPY"||toupper($1)=="ADD"){for(i=2;i<NF;i++) if($i=="."||$i=="./"||$i=="*"||$i ~ /main\\.sh/) bad=1} END{exit !(seen && !bad)}\' Dockerfile'),
      chk('설치 단계는 캐시 없이 빌드하면 매번 새 번호를 만든다', 'cd /tmp/work/q1 && docker build -q --no-cache -t chk-tmp . >/dev/null 2>&1; A=$(docker run --rm --entrypoint cat chk-tmp /opt/deps.id 2>/dev/null); docker rmi -f chk-tmp >/dev/null 2>&1; B=$(docker run --rm --entrypoint cat shop:2 /opt/deps.id 2>/dev/null); [ ${#A} -eq 36 ] && [ "$A" != "$B" ]')])

# 2 ------------------------------------------------------------
b.nt('*.log 를 적었는데 하위 폴더의 로그가 이미지에 들어간다',
     '**상황** — 배포 이미지에 개발 중 쌓인 로그 파일이 섞여 들어갔다는 지적을 받았습니다. 그래서 `/tmp/work/q2/.dockerignore` 에 `*.log` 를 적어 두었는데, 이미지를 열어 보니 **일부 로그가 아직도** 들어 있습니다.\n\n**할 일** — `.dockerignore` 만 고쳐서 `.log` 로 끝나는 파일이 이미지의 `/app` 어디에도 없게 하고, 이미지 `t2` 로 빌드하세요.\n- `Dockerfile` 은 고치지 마세요(`COPY . /app` 그대로).\n- 로그 파일 자체는 폴더에서 지우지 마세요(개발 중 계속 필요합니다).\n- 로그가 아닌 파일(이름이 비슷한 `audit.log.md`, `logs/` 안의 `README.txt` 같은 것)은 모두 이미지에 들어가야 합니다.',
     '`.dockerignore` 의 패턴은 파일 이름 맞추기 규칙으로 읽습니다. `*` 가 폴더 경계(`/`)를 넘는지, 폴더 몇 단계 아래까지 맞추는 표기가 있는지 문서에서 찾아 보세요. 고친 뒤에는 이미지를 다시 빌드해야 합니다.',
     "cd /tmp/work/q2\ncat .dockerignore\necho '**/*.log' > .dockerignore\ndocker build -t t2 .\ndocker run --rm --entrypoint find t2 /app -type f\n\n# *.log 는 빌드 폴더 바로 아래의 .log 만 맞춘다. **/ 를 붙이면 어느 깊이의 폴더에 있든 .log 파일을 제외한다",
     PRE + F('/tmp/work/q2/Dockerfile', 'FROM alpine:3.19\nCOPY . /app\nCMD ["ls", "/app"]') + F('/tmp/work/q2/.dockerignore', '*.log') + "md5sum < /tmp/work/q2/Dockerfile > /root/.q2.md5\n" +
     "cd /tmp/work/q2; mkdir -p conf logs data/export docs; tok=$(cat /proc/sys/kernel/random/uuid); echo \"echo run-$tok\" > run.sh; echo 'port=8080' > conf/app.conf; "
     "echo debug > debug.log; echo line > logs/app.log; echo keep > logs/README.txt; echo jan > data/export/jan.log; echo 'a,b' > data/export/jan.csv; echo notes > docs/changelog; echo audit > docs/audit.log.md\n",
     [chk('t2 이미지에 .log 로 끝나는 파일이 없다', 'docker image inspect t2 >/dev/null 2>&1 && [ -z "$(docker run --rm --entrypoint find t2 /app -name "*.log" 2>/dev/null)" ]'),
      chk('로그가 아닌 파일은 빠짐없이 이미지에 들어 있다', 'cd /tmp/work/q2 && H=$(find . -type f ! -name "*.log" ! -name Dockerfile ! -name .dockerignore | sort) && I=$(docker run --rm --entrypoint sh t2 -c "cd /app && find . -type f ! -name \'*.log\' ! -name Dockerfile ! -name .dockerignore | sort" 2>/dev/null) && [ -n "$H" ] && [ "$H" = "$I" ] && [ "$(docker run --rm --entrypoint cat t2 /app/run.sh)" = "$(cat run.sh)" ]'),
      chk('폴더의 로그 파일은 그대로 남아 있다', '[ "$(find /tmp/work/q2 -name "*.log" -size +0 | wc -l)" -eq 3 ]'),
      chk('Dockerfile 은 그대로다', '[ "$(md5sum < /tmp/work/q2/Dockerfile)" = "$(cat /root/.q2.md5)" ]')])

# 3 ------------------------------------------------------------
b.nt('ENTRYPOINT 스크립트가 받은 명령을 무시한다',
     '**상황** — `/tmp/work/q3` 의 이미지는 시작할 때 `entrypoint.sh` 가 준비 메시지(`[init] ready`)를 찍고 나서 일을 합니다. 그런데 `docker run 이미지 echo hi` 처럼 명령을 넘겨도 늘 `default-job` 만 나옵니다. 스크립트가 받은 명령(`CMD` 또는 실행할 때 준 명령)을 쓰지 않기 때문입니다.\n\n`entrypoint.sh` 를 고쳐 `t3` 로 빌드하세요. 조건은 셋입니다.\n- `docker run t3` 은 준비 메시지 다음에 `CMD` 의 결과(`default-job`)가 나온다\n- `docker run t3 echo 값` 처럼 명령을 주면 준비 메시지 다음에 **그 명령**이 실행된다\n- 넘겨받은 명령이 컨테이너의 메인 프로세스(PID 1)가 된다 (`docker run t3 cat /proc/1/comm` 이 `cat`)',
     '스크립트 안에서 받은 인자 전체는 `"$@"` 로 읽습니다. 실행하는 방법은 그냥 호출하는 것과, 현재 프로세스를 그 명령으로 바꿔 버리는 쉘 내장 명령이 있습니다. 고친 뒤 이미지를 다시 빌드해야 합니다.',
     "cd /tmp/work/q3\ncat > entrypoint.sh <<'EOF'\n#!/bin/sh\necho \"[init] ready\"\nexec \"$@\"\nEOF\ndocker build -t t3 .\ndocker run --rm t3\ndocker run --rm t3 echo hi\ndocker run --rm t3 cat /proc/1/comm\n\n# exec \"$@\" 는 스크립트 프로세스를 받은 명령으로 바꾼다. 그래서 그 명령이 PID 1 이 된다",
     PRE + F('/tmp/work/q3/Dockerfile', 'FROM alpine:3.19\nCOPY entrypoint.sh /entrypoint.sh\nRUN chmod +x /entrypoint.sh\nENTRYPOINT ["/entrypoint.sh"]\nCMD ["echo", "default-job"]') +
     F('/tmp/work/q3/entrypoint.sh', '#!/bin/sh\necho "[init] ready"\necho default-job'),
     [chk('인자 없이 실행하면 준비 메시지 다음에 default-job 이 나온다', '[ "$(docker run --rm t3 2>/dev/null)" = "$(printf "[init] ready\\ndefault-job")" ]'),
      chk('실행할 때 준 명령이 준비 메시지 다음에 실행된다', 'T=$(cat /proc/sys/kernel/random/uuid); [ "$(docker run --rm t3 echo "$T" 2>/dev/null)" = "$(printf "[init] ready\\n%s" "$T")" ]'),
      chk('준 명령이 컨테이너의 PID 1 이다', '[ "$(docker run --rm t3 cat /proc/1/comm 2>/dev/null | tail -n 1)" = cat ]')])

# 4 ------------------------------------------------------------
b.nt('빌드 인자로 넣은 비밀번호가 이미지에 남았다',
     '**상황** — 이미지 `portal:1` 은 `/tmp/work/q4/Dockerfile` 로, 빌드할 때 `--build-arg DB_PASSWORD=비밀번호` 를 넘겨 만들었습니다. "ARG 는 실행 중에 안 보이니 안전하다"고 믿었는데, 이 이미지를 받은 사람은 비밀번호를 **알 수 있다**는 제보가 들어왔습니다.\n\n**할 일**\n1. 제보가 사실인지(ARG 값은 실행 중 환경에는 안 보이지만 이미지 기록에는 남을 수 있습니다), 이미지 `portal:1` 에서 그 **비밀번호 값**을 직접 찾아 값만 `/tmp/q4.txt` 에 저장하세요. (컨테이너를 실행하지 말고 이미지에 남은 기록에서 찾습니다)\n2. 비밀번호가 이미지에 남지 않도록 Dockerfile 을 고쳐 `portal:2` 로 빌드하세요. 빌드할 때는 비밀번호를 넘기지 않습니다. 컨테이너를 `-e DB_PASSWORD=값` 으로 실행하면 `db-password=값` 이 출력돼야 합니다.',
     '이미지는 만들어진 과정(각 줄의 명령)을 기록으로 가지고 있습니다. 그 기록을 보는 명령으로 `portal:1` 을 살펴보세요. 값이 길게 잘려 보이면 자르지 않는 옵션이 있습니다. 비밀번호는 빌드가 아니라 실행할 때 환경 변수로 받으면 됩니다.',
     "docker history --no-trunc portal:1\n# ARG DB_PASSWORD=... 줄과 RUN 줄에 값이 그대로 보인다. 컨테이너를 실행해 env 를 봐도 안 보이는 값이다\ndocker history --no-trunc --format '{{.CreatedBy}}' portal:1 | sed -n 's/^ARG DB_PASSWORD=//p' > /tmp/q4.txt\ncat /tmp/q4.txt\n\ncd /tmp/work/q4\ncat > Dockerfile <<'EOF'\nFROM alpine:3.19\nRUN echo 'db user: app' > /etc/db.conf\nCMD [\"sh\", \"-c\", \"echo db-password=$DB_PASSWORD\"]\nEOF\ndocker build -t portal:2 .\ndocker run --rm -e DB_PASSWORD=abc portal:2\n\n# ARG 값은 실행 중 환경에는 없지만 docker history 에는 남는다. 비밀은 빌드 인자가 아니라 실행할 때 -e 로 넘긴다",
     PRE + F('/tmp/work/q4/Dockerfile', 'FROM alpine:3.19\nARG DB_PASSWORD\nRUN test -n "$DB_PASSWORD" && echo \'db user: app\' > /etc/db.conf\nCMD ["sh", "-c", "echo db-password=$DB_PASSWORD"]') +
     r'''tok=pw-$(cat /proc/sys/kernel/random/uuid | tr -d - | cut -c1-12); docker build -q --build-arg DB_PASSWORD=$tok -t portal:1 /tmp/work/q4 >/dev/null; printf %s "$tok" | md5sum | cut -d' ' -f1 > /root/.q4.md5; true
''',
     [chk('/tmp/q4.txt 에 portal:1 에 남아 있던 값이 적혀 있다', '[ "$(tr -d " \\r\\n" < /tmp/q4.txt 2>/dev/null | md5sum | cut -d" " -f1)" = "$(cat /root/.q4.md5)" ]'),
      chk('portal:2 가 실행할 때 준 값을 출력한다', 'T=$(cat /proc/sys/kernel/random/uuid); [ "$(docker run --rm -e DB_PASSWORD=$T portal:2 2>/dev/null)" = "db-password=$T" ]'),
      chk('portal:2 의 기록과 설정 어디에도 portal:1 의 값이 없다', 'docker image inspect portal:2 >/dev/null 2>&1 && H=$(cat /root/.q4.md5) && ! { docker history --no-trunc --format "{{.CreatedBy}}" portal:2; docker image inspect portal:2; } | tr -s " =\\"[],:{}|" "\\n" | while read -r w; do [ "$(printf %s "$w" | md5sum | cut -d" " -f1)" = "$H" ] && echo leak; done | grep -q leak')])

# 5 ------------------------------------------------------------
b.nt('이미지 둘을 파일 하나로 묶어 옮길 준비하기',
     '**상황** — 인터넷이 없는 서버로 `svc/api:1.0` 과 `svc/worker:1.0` **두 이미지를 함께** 옮기려 합니다. 파일은 하나여야 하고, 전송량을 줄이려고 **압축(gzip)** 도 해야 합니다. 받는 쪽에서 이름과 태그까지 그대로 쓸 수 있어야 합니다.\n\n`/tmp/transfer` 폴더에 두 이미지가 모두 든 **gzip 압축 파일 하나**를 만드세요. 파일 이름은 마음대로 정해도 됩니다. 두 이미지는 이 컴퓨터에 그대로 두세요.',
     '이미지를 파일로 내보내는 명령은 이름을 여러 개 받을 수 있고, 결과를 파일 대신 표준 출력으로 내보낼 수도 있습니다. 압축은 파이프로 이어 붙이면 됩니다. 이름 대신 다른 식별자로 내보내면 받는 쪽에서 이름이 사라질 수 있으니 조심하세요.',
     "mkdir -p /tmp/transfer\ndocker save svc/api:1.0 svc/worker:1.0 | gzip > /tmp/transfer/bundle.tar.gz\nls -l /tmp/transfer\ngunzip -c /tmp/transfer/bundle.tar.gz | tar -tf - | head\n\n# docker save 는 이미지 이름을 여러 개 받아 하나의 tar 로 만든다. gzip 으로 압축하면 전송량이 줄어든다",
     PRE + "mkdir -p /tmp/transfer\n" +
     r'''for n in api worker; do printf 'FROM alpine:3.19\nRUN echo %s-$(cat /proc/sys/kernel/random/uuid) > /id\nCMD ["cat", "/id"]\n' "$n" | docker build -q -t svc/$n:1.0 - >/dev/null; done; true
''',
     [chk('두 이미지가 이 컴퓨터에 그대로 있다', 'docker image inspect svc/api:1.0 >/dev/null 2>&1 && docker image inspect svc/worker:1.0 >/dev/null 2>&1'),
      chk('/tmp/transfer 에 gzip 으로 압축된 tar 파일이 있고 두 이미지의 내용이 모두 들어 있다', 'A=$(docker image inspect -f "{{.Id}}" svc/api:1.0 | sed "s/.*://"); W=$(docker image inspect -f "{{.Id}}" svc/worker:1.0 | sed "s/.*://"); for f in /tmp/transfer/*; do [ -f "$f" ] || continue; [ "$(head -c2 "$f" | od -An -tx1 | tr -d " ")" = 1f8b ] || continue; L=$(gunzip -c "$f" 2>/dev/null | tar -tf - 2>/dev/null) || continue; echo "$L" | grep -q "$A" && echo "$L" | grep -q "$W" && exit 0; done; exit 1'),
      chk('같은 파일에 이름과 태그 정보가 들어 있다', 'for f in /tmp/transfer/*; do [ -f "$f" ] || continue; M=$(gunzip -c "$f" 2>/dev/null | tar -xOf - manifest.json 2>/dev/null); echo "$M" | grep -q "svc/api:1.0" && echo "$M" | grep -q "svc/worker:1.0" && exit 0; done; exit 1')])

# 6 ------------------------------------------------------------
b.nt('받은 tar 를 불러왔는데 이미지 이름이 없다',
     '**상황** — 동료가 `/tmp/incoming/report.tar` 를 보내 주었습니다. 이름 `svc/report:3.1` 의 이미지를 담은 파일이라고 합니다. 불러와서(`load`) 쓰려고 했는데 `docker images` 에 아무것도 새로 보이지 않습니다.\n\n이 파일의 이미지를 이름 **`svc/report:3.1`** 로 쓸 수 있게 만드세요. `docker run --rm svc/report:3.1` 을 실행하면 이미지에 든 `report token=...` 이 출력돼야 합니다. (이미지를 새로 빌드하지 말고 파일에 든 것을 쓰세요. Dockerfile 은 없습니다.)',
     '불러올 때 출력되는 메시지를 자세히 읽어 보세요. 목록에 안 보이면 이름 없는 이미지까지 보여 주는 옵션이 있습니다. 이름이 없는 이미지에 이름을 붙이는 명령은 `docker tag` 입니다.',
     "docker load -i /tmp/incoming/report.tar | tee /tmp/load.out\n# Loaded image ID: sha256:... (이름 없이 ID 만 불러와진다)\nID=$(sed 's/.*ID: //' /tmp/load.out)\ndocker images -a\ndocker tag $ID svc/report:3.1\ndocker run --rm svc/report:3.1\n\n# 이미지 ID 로 save 한 파일에는 이름·태그가 없다. load 하면 ID 만 생기므로 docker tag 로 이름을 붙인다",
     PRE + "mkdir -p /tmp/incoming\n" +
     r'''tok=$(cat /proc/sys/kernel/random/uuid | cut -c1-8); printf 'FROM alpine:3.19\nCMD ["echo", "report", "token=%s"]\n' "$tok" | docker build -q -t svc/report:3.1 - >/dev/null; ID=$(docker image inspect -f '{{.Id}}' svc/report:3.1); docker save -o /tmp/incoming/report.tar $ID; docker rmi -f svc/report:3.1 >/dev/null 2>&1; printf %s "report token=$tok" | md5sum | cut -d' ' -f1 > /root/.q6.md5; printf %s "$ID" | md5sum | cut -d' ' -f1 > /root/.q6.id; chmod 600 /root/.q6.md5 /root/.q6.id; true
''',
     [chk('svc/report:3.1 이름의 이미지가 있다', 'docker image inspect svc/report:3.1 >/dev/null 2>&1'),
      chk('그 이름이 파일에서 불러온 바로 그 이미지를 가리킨다', '[ "$(docker image inspect -f "{{.Id}}" svc/report:3.1 2>/dev/null | tr -d "\\r\\n" | md5sum | cut -d" " -f1)" = "$(cat /root/.q6.id)" ]'),
      chk('실행하면 파일에 들어 있던 이미지의 출력이 나온다', '[ "$(docker run --rm svc/report:3.1 2>/dev/null | tr -d "\\r\\n" | md5sum | cut -d" " -f1)" = "$(cat /root/.q6.md5)" ]')])

# 7 ------------------------------------------------------------
b.nt('베이스 이미지를 태그가 아니라 내용으로 고정하기',
     '**상황** — 보안 점검에서 "베이스 이미지가 태그(`alpine:3.19`)로만 지정돼 있다. 태그는 나중에 다른 이미지를 가리키도록 바뀔 수 있으니 **내용 자체**로 고정하라"는 지적을 받았습니다. `/tmp/work/q7/Dockerfile` 의 `FROM` 줄을 고쳐서, 지금 이 컴퓨터에 받아 둔 `alpine:3.19` 와 **똑같은 내용**의 이미지만 쓰게 하세요.\n\n그리고 `pinned:1` 로 빌드해 실행되는지 확인하세요. (`LABEL` 줄은 그대로 두세요.)',
     '이미지에는 이름·태그 말고도 내용에서 계산한 지문(`sha256:...`)이 있고, `docker image inspect` 의 결과나 `docker images` 의 옵션으로 볼 수 있습니다. `FROM` 에는 `이름@지문` 꼴로 쓸 수 있습니다. 고친 뒤에는 다시 빌드해야 합니다.',
     "cd /tmp/work/q7\nD=$(docker image inspect -f '{{index .RepoDigests 0}}' alpine:3.19)\necho $D\nsed -i \"s#^FROM .*#FROM $D#\" Dockerfile\ncat Dockerfile\ndocker build -t pinned:1 .\ndocker run --rm pinned:1\n\n# FROM 이름@sha256:지문 은 태그가 옮겨 가도 같은 내용만 받는다",
     PRE + "rm -rf /tmp/work/q7; mkdir -p /tmp/work/q7; tok=$(cat /proc/sys/kernel/random/uuid | tr -d - | cut -c1-12)\n" +
     "cat > /tmp/work/q7/Dockerfile <<EOF\nFROM alpine:3.19\nLABEL build.ref=$tok\nCMD [\"cat\", \"/etc/alpine-release\"]\nEOF\n",
     [chk('Dockerfile 의 모든 FROM 이 로컬 alpine:3.19 와 같은 내용으로 고정돼 있다', 'S=$(docker image inspect -f "{{range .RepoDigests}}{{.}} {{end}}" alpine:3.19 2>/dev/null | tr " " "\\n" | sed "s/.*@//" | grep sha256); [ -n "$S" ] && N=0 && for L in $(grep -i "^FROM" /tmp/work/q7/Dockerfile | sed "s/^[Ff][Rr][Oo][Mm] *\\(--[^ ]* *\\)*//" | cut -d" " -f1); do N=$((N+1)); ok=0; for d in $S; do case "$L" in *@$d) ok=1;; esac; done; [ $ok = 1 ] || exit 1; done; [ $N -ge 1 ]'),
      chk('pinned:1 이 지금의 Dockerfile 로 빌드되어 있다', 'R=$(sed -n "s/^LABEL build.ref=//p" /tmp/work/q7/Dockerfile); [ -n "$R" ] && [ "$(docker image inspect -f \'{{index .Config.Labels "build.ref"}}\' pinned:1 2>/dev/null)" = "$R" ]'),
      chk('이미지가 Dockerfile 을 고친 뒤에 만들어졌다', 'C=$(docker image inspect -f "{{.Metadata.LastTagTime}}" pinned:1 2>/dev/null | cut -c1-19); [ -n "$C" ] && [ "$(date -u -d "$C" +%s)" -ge "$(stat -c %Y /tmp/work/q7/Dockerfile)" ]'),
      chk('pinned:1 이 실행되고 alpine 3.19 의 버전이 나온다', 'case "$(docker run --rm pinned:1 2>/dev/null)" in 3.19.*) true;; *) false;; esac')])

# 8 ------------------------------------------------------------
b.nt('라벨 값으로 골라 임시 이미지만 정리하기',
     '**상황** — 이 빌드 서버에 이미지가 쌓였습니다. 이미지에는 `lifecycle` 라벨이 붙어 있고, 값이 **`scratch`** 인 것은 임시 빌드라 지워도 됩니다. 값이 다른 것(예: `keep`)이나 라벨이 없는 것은 지우면 안 됩니다. 그리고 **컨테이너가 쓰고 있는 이미지**는 남겨야 합니다(실행 중인 `lint-runner` 를 멈추지 않습니다).\n\n`lifecycle=scratch` 인 임시 이미지를 **빠짐없이** 정리하세요. 이름이 하나뿐이 아닌 이미지도 있을 수 있습니다.',
     '`docker images` 에는 라벨로 거르는 `--filter` 옵션이 있고, 라벨 값은 정확히 일치해야 맞습니다. 지우는 명령이 일부를 거부하면 메시지를 읽어 보세요. 이미지 정리 명령(`prune`)에도 같은 필터를 쓸 수 있는지 `--help` 로 확인해 보세요.',
     "docker images --filter label=lifecycle=scratch\ndocker image prune -a -f --filter label=lifecycle=scratch\ndocker images\n\n# 라벨 필터는 값이 정확히 같은 것만 고른다 (scratch-old 는 제외). prune -a 는 컨테이너가 쓰는 이미지는 건너뛰고, 이름이 둘인 이미지도 함께 지운다",
     PRE +
     r'''mk() { printf 'FROM alpine:3.19\nLABEL %s\nRUN echo %s > /id\n' "$2" "$3" | docker build -q -t "$1" - >/dev/null; }
mk reports/export:4 lifecycle=scratch r1; docker tag reports/export:4 reports/export:latest
mk billing/api:2 lifecycle=scratch r2; mk billing/cron:2 lifecycle=scratch r3
mk tools/lint:1 lifecycle=scratch r4; docker run -d --name lint-runner tools/lint:1 sleep 3600 >/dev/null
mk billing/web:2 lifecycle=scratch-old r5; mk billing/worker:2 lifecycle=keep r6; mk tools/fmt:1 owner=infra r7
true
''',
     [chk('lifecycle=scratch 인 이미지가 모두 사라졌다', '! docker image inspect reports/export:4 >/dev/null 2>&1 && ! docker image inspect reports/export:latest >/dev/null 2>&1 && ! docker image inspect billing/api:2 >/dev/null 2>&1 && ! docker image inspect billing/cron:2 >/dev/null 2>&1'),
      chk('라벨 값이 다르거나 라벨이 없는 이미지는 남아 있다', 'docker image inspect billing/web:2 >/dev/null 2>&1 && docker image inspect billing/worker:2 >/dev/null 2>&1 && docker image inspect tools/fmt:1 >/dev/null 2>&1 && docker image inspect alpine:3.19 >/dev/null 2>&1'),
      chk('실행 중인 컨테이너와 그 이미지는 그대로다', '[ "$(docker inspect -f "{{.State.Running}}" lint-runner 2>/dev/null)" = true ] && docker image inspect tools/lint:1 >/dev/null 2>&1')])

# 9 ------------------------------------------------------------
b.choice('.dockerignore 에서 예외(!)를 쓰는 위치',
         '`.dockerignore` 를 아래처럼 `!keep.log` 를 **먼저**, `*.log` 를 **다음 줄**에 썼습니다. 폴더에 `a.log` 와 `keep.log` 가 있고 `COPY . /app` 으로 빌드하면 `keep.log` 는 이미지에 들어갈까요?\n```\n!keep.log\n*.log\n```',
         '규칙은 위에서 아래로 읽으면서 파일마다 "마지막으로 맞은 줄"이 결과를 정합니다. 두 줄 모두 `keep.log` 에 맞는지 생각해 보세요.',
         ['들어가지 않는다. 마지막에 맞은 규칙이 결과를 정한다', '들어간다. ! 로 쓴 예외는 줄 위치와 상관없이 이긴다', '들어간다. 이름을 정확히 쓴 줄이 와일드카드보다 먼저다', '빌드 오류가 난다. ! 규칙은 제외 규칙 뒤에만 쓴다'], 0,
         '`.dockerignore` 는 줄을 위에서 아래로 읽으며 파일에 맞는 **마지막 규칙**이 결과를 정합니다. `!keep.log` 가 먼저 오면 뒤의 `*.log` 가 `keep.log` 를 다시 제외합니다(실제로 빌드해 보면 이미지에 `keep.log` 가 없습니다). 예외로 살리려면 `*.log` 를 먼저, `!keep.log` 를 그 다음 줄에 씁니다. 순서가 틀려도 오류는 나지 않아 조용히 빠지므로 조심해야 합니다.')

# 10 -----------------------------------------------------------
b.fill('베이스 이미지를 항상 새로 확인하며 빌드',
       '`FROM alpine:3.19` 처럼 태그가 같아도 레지스트리에는 그 사이 다시 만든 이미지가 올라와 있을 수 있습니다. 내 컴퓨터에 이미 받아 둔 이미지를 그대로 쓰지 않고, 빌드할 때 **베이스 이미지를 항상 레지스트리에서 다시 확인해 받는** 옵션을 채우세요.',
       '`docker build --help` 에서 "Always attempt to pull" 로 시작하는 설명이 붙은 옵션입니다.',
       'docker build {0} -t app .', ['--pull', '--update', '--fetch', '--refresh'], [0],
       '`--pull` 은 빌드 때 참조하는 베이스 이미지를 항상 레지스트리에서 다시 받으려고 시도합니다(`docker build --help` 설명: Always attempt to pull all referenced images). 나머지는 `docker build` 에 없는 옵션입니다. 태그가 가리키는 이미지가 바뀐 것을 반영하고 싶을 때 쓰고, 내용을 아예 고정하고 싶으면 `@sha256:...` digest 를 씁니다.')

# 11 -----------------------------------------------------------
b.order('베이스 이미지를 digest 로 고정하고 확인하기',
        '내 컴퓨터에는 `alpine:3.19` 이미지가 **아직 없고**, 어떤 지문(digest)인지도 모릅니다. Dockerfile 의 베이스를 태그가 아니라 **지문으로 고정**하고, 그 Dockerfile 로 만든 이미지가 실행되는지 확인하려 합니다. 다섯 단계를 알맞은 순서로 놓으세요. 확인 실행은 고정한 Dockerfile 로 만든 이미지로 합니다.',
        '지문은 이미지의 메타데이터에서 읽는 값입니다. 읽으려면 이미지가 어디에 있어야 하는지, 적은 값은 언제 쓰이는지 생각해 보세요.',
        ['docker build -t pinned:1 .', 'Dockerfile 의 FROM 줄을 FROM alpine@sha256:<읽은 값> 으로 고친다', "docker image inspect -f '{{index .RepoDigests 0}}' alpine:3.19", 'docker run --rm pinned:1', 'docker pull alpine:3.19'], [4, 2, 1, 0, 3],
        '지문은 이미지가 내 컴퓨터에 있어야 읽을 수 있어서 먼저 `docker pull` 로 받고, `docker image inspect` 의 RepoDigests 에서 값을 읽습니다. 그 값을 Dockerfile 의 `FROM 이름@sha256:...` 에 적은 뒤에 빌드해야 고정된 베이스로 이미지가 만들어지고, 마지막으로 만든 이미지를 실행해 확인합니다.')

if __name__ == '__main__':
    preview(b)
