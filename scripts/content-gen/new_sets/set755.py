import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 755 Dockerfile·compose 읽기 실습(단원 10 짝꿍): 파일을 읽고 "실제로 무엇이 일어나는지"를 상태로 확인하며 고친다.
# 비교한 세트와 겹치지 않는 이유:
#  - 490 (COPY 원본 경로가 틀려 빌드 실패·exec 형식 CMD 의 $변수·ENTRYPOINT 는 두고 CMD 만 바꿔 run·${PORT:-8080}·profiles·-f -f 병합·ARG 를 FROM 앞에·env_file 대 environment·오타 검증): 여기는 시작/검증 실패가 아니라 "빌드·기동은 되는데 값·위치가 읽은 것과 다르다"를 다룬다.
#     4번은 compose 의 entrypoint 를 덮어쓰면 이미지의 CMD 가 사라지는 문제(490:3 은 docker run 인자).
#  - 187 퀴즈(WORKDIR 상대 경로)·346:2(WORKDIR)·38:4(COPY . .)와 겹치는 WORKDIR/COPY 목적지 과제는 넣지 않았다. 1번은 여러 번 덮어쓴 설정의 최종값을 읽는 문제다.
#  - 745 (프로파일·쉘 변수 대 .env·scale·job·프로젝트 이름)와 531:2·3 (필수 변수·조용히 빈 값): 3번은 "-f 로 다른 폴더의 파일을 올리면 .env 도 그 폴더에서 읽는다"는 .env 의 위치 문제, 5번은 YAML 이 숫자로 읽어 값이 바뀌는 문제라 원인이 다르다.
#  - 520:1 (마운트했는데 디렉터리가 비어 있다)·237:7 (내렸다 올려도 남는 데이터)·206 퀴즈(compose 가 만드는 이름): 2번은 미리 만든 볼륨 shop-data 가 compose 에서는 프로젝트 이름이 붙은 다른 볼륨으로 만들어지는 문제.
#  - 485:3·346:5 (--build-arg, ARG → ENV): 6번은 ARG 를 쓰는 줄보다 아래에 선언해서 값이 비는 위치 문제(history 의 RUN 줄로 채점).
#  - 346:4·490:2 (ENV 기본값·exec 형식의 $변수): 7번은 ENV 값에 공백이 있을 때의 Syntax error.
#  - 744 (캐시 순서·.dockerignore·ENTRYPOINT 스크립트·빌드 인자 비밀번호·tar 옮기기·digest·라벨 정리)·749 (컨테이너 되살리기·찾기)·748 (볼륨·네트워크)·743 (컨테이너 다루기): 같은 도구·같은 상황이 없다.
#  - 객관식(COPY 폴더 내용만 복사)·빈칸(config --images)·순서(Dockerfile 없는 이미지의 설정을 읽어 다시 만들기)는 위 퀴즈 38·39·148·154·167·206·209·221·240·253 에 없는 내용이다(--services·--profiles 는 있지만 --images 는 없다).
# 샌드박스 docker(dind 29.9) + docker compose v5.7.0 + buildx. 이미지는 alpine:3.19, alpine 만 쓴다. 각 문제의 setup 은 앞 문제의 컨테이너·볼륨·네트워크·이미지·작업 폴더를 먼저 정리한다.

CLEAN = "for i in alpine:3.19 alpine; do docker image inspect $i >/dev/null 2>&1 || docker pull -q $i >/dev/null 2>&1 || true; done; docker rm -f $(docker ps -aq) >/dev/null 2>&1; docker network prune -f >/dev/null 2>&1; docker volume prune -af >/dev/null 2>&1; docker rmi -f probe:1 notify:1 welcome:1 q7-app >/dev/null 2>&1; rm -rf /tmp/work /tmp/q*.txt /tmp/.etude_q*; "
RND = "n=$(tr -dc 1-9 </dev/urandom | head -c 20); a=$(echo $n | cut -c1-4); b=$(echo $n | cut -c5-8); c=$(echo $n | cut -c9-13); d=$(echo $n | cut -c14-17); "
def FILE(path, body): return f"cat > {path} <<'EOF'\n{body}\nEOF\n"
def SUB(path, **kv): return "sed -i " + " ".join(f'-e "s/__{k}__/${v}/g"' for k, v in kv.items()) + f" {path}; "

b = SetBuilder(755, 'Dockerfile·compose 읽기 실습: 파일에 적힌 것과 실제 결과가 다를 때',
               'Dockerfile 과 compose.yaml 을 읽고, 이미지와 컨테이너의 실제 상태로 확인하며 고쳐 봅니다. 여러 번 덮어쓴 USER·WORKDIR·ENV·CMD 의 최종 값이 무엇인지, 미리 만든 볼륨이 compose 에서는 왜 비어 보이는지, -f 로 다른 폴더의 파일을 올릴 때 .env 를 어디서 읽는지, entrypoint 를 덮어쓰면 이미지의 CMD 가 어떻게 되는지, YAML 이 숫자로 읽어 바꿔 버리는 값, ARG 를 선언하는 위치, ENV 값에 공백이 있을 때의 오류를 다룹니다. 파일을 눈으로만 읽지 않고 이미지·컨테이너를 열어 읽은 것과 맞는지 확인하는 연습입니다.',
               'docker', '도커', 10, 90, '🔎',
               [{"title": "Dockerfile 레퍼런스", "url": "https://docs.docker.com/reference/dockerfile/"},
                {"title": "Compose 파일 레퍼런스", "url": "https://docs.docker.com/reference/compose-file/"},
                {"title": "Compose 의 환경 변수 설정", "url": "https://docs.docker.com/compose/how-tos/environment-variables/set-environment-variables/"},
                {"title": "Compose 의 볼륨", "url": "https://docs.docker.com/reference/compose-file/volumes/"}], 755)

# 2. 여러 번 덮어쓴 설정의 최종 모습
DF2 = """FROM alpine:3.19
ENV MODE=dev
ENV APP_HOME=/srv/app__A__
USER 4__A__
WORKDIR $APP_HOME
WORKDIR releases
WORKDIR r__B__
ENV APP_HOME=/opt/old
ENV MODE=canary
USER 6__B__
CMD ["echo", "dev-__C__"]
CMD ["echo", "run-__D__"]"""
ANS2 = 'ans(){ sed -n "s/^$1=//p" /tmp/q2.txt 2>/dev/null | head -1 | sed "s/[[:space:]]*$//"; }; '
b.nt('Dockerfile 에서 여러 번 덮어쓴 값의 최종 모습 읽기: USER·WORKDIR·ENV·CMD',
     '`/tmp/work/q2/Dockerfile` 은 `USER`·`WORKDIR`·`ENV`·`CMD` 가 여러 번씩 나옵니다. 이 파일로 만든 이미지가 `probe:1` 로 이미 빌드되어 있습니다. **이 이미지로 컨테이너를 실행하면 실제로 적용되는 최종 값**을 읽어 `/tmp/q2.txt` 에 아래 네 줄 형식으로 저장하세요.\n\n```\nuser=실행 사용자\nworkdir=작업 폴더(절대 경로)\nmode=환경 변수 MODE 의 값\ncmd=기본 실행 명령(공백으로 이은 한 줄)\n```\n\n(예: 명령이 `echo hi` 라면 `cmd=echo hi`)',
     'Dockerfile 을 위에서 아래로 줄마다 따라가며 각 설정이 어떻게 바뀌는지 적어 보세요.',
     "cd /tmp/work/q2\ncat Dockerfile\ndocker image inspect -f '{{.Config.User}}' probe:1\ndocker image inspect -f '{{.Config.WorkingDir}}' probe:1\ndocker image inspect -f '{{range .Config.Env}}{{println .}}{{end}}' probe:1 | grep '^MODE='\ndocker image inspect -f '{{join .Config.Cmd \" \"}}' probe:1\n{\n  echo \"user=$(docker image inspect -f '{{.Config.User}}' probe:1)\"\n  echo \"workdir=$(docker image inspect -f '{{.Config.WorkingDir}}' probe:1)\"\n  echo \"mode=$(docker image inspect -f '{{range .Config.Env}}{{println .}}{{end}}' probe:1 | sed -n 's/^MODE=//p')\"\n  echo \"cmd=$(docker image inspect -f '{{join .Config.Cmd \" \"}}' probe:1)\"\n} > /tmp/q2.txt\ncat /tmp/q2.txt\n\n# USER·ENV·CMD 는 마지막 줄의 값이 남고(CMD 는 한 번만 효력), 상대 경로 WORKDIR 은 앞의 작업 폴더에 이어 붙는다. 뒤에서 APP_HOME 을 바꿔도 이미 정해진 WORKDIR 은 그대로다",
     CLEAN + "mkdir -p /tmp/work/q2 && cd /tmp/work/q2 && " + RND + FILE('/tmp/work/q2/Dockerfile', DF2) + SUB('/tmp/work/q2/Dockerfile', A='a', B='b', C='c', D='d') + "docker build -q -t probe:1 . >/dev/null 2>&1; ",
     [chk('기록한 실행 사용자가 이미지의 실제 값과 같다', ANS2 + 'exp=$(docker image inspect -f "{{.Config.User}}" probe:1) && [ -n "$exp" ] && [ "$(ans user)" = "$exp" ]'),
      chk('기록한 작업 폴더가 이미지의 실제 값과 같다', ANS2 + 'exp=$(docker image inspect -f "{{.Config.WorkingDir}}" probe:1) && [ -n "$exp" ] && [ "$(ans workdir)" = "$exp" ]'),
      chk('기록한 MODE 값이 이미지의 실제 값과 같다', ANS2 + 'exp=$(docker image inspect -f "{{range .Config.Env}}{{println .}}{{end}}" probe:1 | sed -n "s/^MODE=//p") && [ -n "$exp" ] && [ "$(ans mode)" = "$exp" ]'),
      chk('기록한 기본 실행 명령이 이미지의 실제 값과 같다', ANS2 + 'exp=$(docker image inspect -f "{{join .Config.Cmd \\" \\"}}" probe:1) && [ -n "$exp" ] && [ "$(ans cmd)" = "$exp" ]')])

# 3. 볼륨 이름의 접두어
COMPOSE3 = """services:
  app:
    image: alpine
    init: true
    command: ["sh", "-c", "ls /data; sleep 3600"]
    volumes:
      - shop-data:/data
volumes:
  shop-data:"""
b.nt('미리 채워 둔 볼륨을 붙였는데 compose 로 띄운 컨테이너에서는 비어 있다',
     '지난주에 `docker volume create shop-data` 로 만든 볼륨 `shop-data` 에 주문 파일 `orders.txt` 가 들어 있습니다. `/tmp/work/q3` 의 `compose.yaml` 로 `app` 을 띄웠는데 컨테이너 안의 `/data` 는 **비어 있습니다.** `app` 이 **기존 `shop-data` 볼륨**을 `/data` 에 붙여 실행 중이도록 `compose.yaml` 을 고치세요. 볼륨 안의 데이터를 지우거나 다른 볼륨으로 옮기는 방법은 쓰지 않습니다. (`image`·`command` 는 그대로)',
     '`docker volume ls` 를 보면 `shop-data` 와 비슷한 이름의 볼륨이 하나 더 있습니다. compose 가 최상위 `volumes:` 에 적힌 이름으로 볼륨을 만들 때 이름 앞에 무엇을 붙이는지, 그리고 이미 있는 볼륨을 가리키는 방법이 무엇인지 Compose 파일 레퍼런스의 `volumes` 항목에서 찾아 보세요. 설정을 고치면 `docker compose up -d` 가 컨테이너를 새로 만듭니다.',
     "cd /tmp/work/q3\ndocker volume ls\ndocker compose exec app ls /data       # 비어 있다 (q3_shop-data 라는 새 볼륨을 붙였다)\nsed -i 's/^  shop-data:$/  shop-data:\\n    external: true/' compose.yaml\ncat compose.yaml\ndocker compose up -d\ndocker compose exec app ls /data       # orders.txt\n\n# 최상위 volumes 에 이름만 적으면 compose 는 \"프로젝트이름_볼륨이름\" 으로 새 볼륨을 만든다. 이미 있는 볼륨을 그대로 쓰려면 external: true (또는 name: shop-data) 를 붙인다",
     CLEAN + "mkdir -p /tmp/work/q3 && cd /tmp/work/q3 && " + RND + "docker volume create shop-data >/dev/null; docker run --rm -v shop-data:/d alpine sh -c \"echo order-$c > /d/orders.txt\"; echo \"order-$c\" | md5sum | cut -d' ' -f1 > /tmp/.etude_q3.md5; " + FILE('/tmp/work/q3/compose.yaml', COMPOSE3) + "docker compose up -d >/dev/null 2>&1; ",
     [chk('app 이 실행 중이다', '[ "$(docker ps -q --filter label=com.docker.compose.project=q3 --filter label=com.docker.compose.service=app --filter status=running | wc -l)" = 1 ]'),
      chk('/data 에 붙은 것은 미리 만들어 둔 그 볼륨이다', 'id=$(docker ps -q --filter label=com.docker.compose.project=q3 --filter label=com.docker.compose.service=app --filter status=running | head -1) && [ -n "$id" ] && [ "$(docker inspect -f \'{{range .Mounts}}{{if eq .Destination "/data"}}{{.Name}}{{end}}{{end}}\' $id)" = shop-data ]'),
      chk('컨테이너 안에서 주문 파일이 처음 내용 그대로 보인다', 'id=$(docker ps -q --filter label=com.docker.compose.project=q3 --filter label=com.docker.compose.service=app --filter status=running | head -1) && [ -n "$id" ] && [ "$(docker exec $id cat /data/orders.txt | md5sum | cut -d" " -f1)" = "$(cat /tmp/.etude_q3.md5)" ]')])

# 4. -f 로 다른 폴더의 파일을 올리면 .env 도 그 폴더에서 읽는다
COMPOSE4 = """services:
  app:
    image: alpine
    init: true
    command: sleep 3600
    environment:
      GREETING: ${MSG:-unset}"""
b.nt('-f 로 다른 폴더의 compose 파일을 올렸더니 .env 의 값이 안 들어온다',
     '릴리스 스크립트는 `/tmp/work/q4` 에서 `docker compose -f deploy/compose.yaml up -d` 로 스택을 올립니다. `/tmp/work/q4/.env` 에 `MSG` 값이 있고 `deploy/compose.yaml` 의 `app` 은 그 값을 `GREETING` 으로 받도록 적혀 있는데, 실행 중인 `app` 안의 `GREETING` 은 `unset` 입니다. **스크립트의 명령은 지금 모양 그대로** 두고, 그 명령으로 올렸을 때 `GREETING` 이 `.env` 의 `MSG` 값이 되게 하세요. `/tmp/work/q4/.env` 와 `deploy/compose.yaml` 의 **원래 내용은 바꾸지 않습니다.** 고친 뒤 `app` 이 새 값으로 실행 중이어야 합니다.',
     '`docker compose -f deploy/compose.yaml config` 를 하면 `GREETING` 이 어떤 값으로 풀리는지 실행 없이 볼 수 있습니다. compose 가 `.env` 를 찾는 곳은 명령을 친 폴더가 아니라 다른 곳일 수 있습니다. Compose 문서의 환경 변수 설정(`.env` 파일) 항목을 읽어 보세요.',
     "cd /tmp/work/q4\ndocker compose -f deploy/compose.yaml config | grep GREETING     # unset\ncp .env deploy/.env\ndocker compose -f deploy/compose.yaml config | grep GREETING     # .env 의 값\ndocker compose -f deploy/compose.yaml up -d\ndocker compose -f deploy/compose.yaml exec app printenv GREETING\n\n# .env 는 명령을 친 폴더가 아니라 프로젝트 폴더(= -f 로 지정한 compose 파일이 있는 폴더)에서 읽는다. 그래서 deploy/ 안에 .env 가 있어야 한다 (심볼릭 링크도 된다)",
     CLEAN + "mkdir -p /tmp/work/q4/deploy && cd /tmp/work/q4 && " + RND + "echo \"MSG=msg-$c\" > .env; " + FILE('/tmp/work/q4/deploy/compose.yaml', COMPOSE4) + "docker compose -f deploy/compose.yaml up -d >/dev/null 2>&1; md5sum .env deploy/compose.yaml > /tmp/.etude_q4.md5; ",
     [chk('app 이 실행 중이다', 'cd /tmp/work/q4 && [ "$(docker compose -f deploy/compose.yaml ps -q --status running app | wc -l)" = 1 ]'),
      chk('실행 중인 app 의 GREETING 이 .env 의 MSG 와 같다', 'cd /tmp/work/q4 && id=$(docker compose -f deploy/compose.yaml ps -q --status running app | head -1) && [ -n "$id" ] && exp=$(sed -n "s/^MSG=//p" .env) && [ -n "$exp" ] && [ "$(docker exec $id printenv GREETING)" = "$exp" ]'),
      chk('스크립트의 명령 모양 그대로 풀어도 같은 값이 나온다', 'cd /tmp/work/q4 && exp=$(sed -n "s/^MSG=//p" .env) && [ -n "$exp" ] && [ "$(docker compose -f deploy/compose.yaml config 2>/dev/null | sed -n "s/^ *GREETING: //p" | tr -d "\'\\"")" = "$exp" ]'),
      chk('.env 와 deploy/compose.yaml 은 원래 내용 그대로다', 'cd /tmp/work/q4 && md5sum -c /tmp/.etude_q4.md5 >/dev/null 2>&1')])

# 5. entrypoint 를 덮어쓰면 이미지의 CMD 가 사라진다
DF5 = """FROM alpine:3.19
COPY run.sh wrap.sh /opt/
RUN chmod +x /opt/run.sh /opt/wrap.sh
ENTRYPOINT ["/opt/run.sh"]
CMD ["--region", "ap-__A__"]"""
RUN5 = """#!/bin/sh
echo "run args=[$*]"
exec sleep 3600"""
WRAP5 = """#!/bin/sh
echo "wrap ready"
exec /opt/run.sh "$@\""""
COMPOSE5 = """services:
  app:
    image: notify:1
    init: true
    entrypoint: ["/opt/wrap.sh"]"""
b.nt('entrypoint 를 덮어썼더니 이미지의 CMD 인자가 사라졌다',
     '`app` 은 `/tmp/work/q5/compose.yaml` 에서 `entrypoint: ["/opt/wrap.sh"]` 로 시작합니다. `wrap.sh` 는 점검 메시지를 한 줄 찍은 뒤 이미지의 원래 프로그램 `/opt/run.sh` 를 이어서 실행하는 래퍼입니다. 이미지 `notify:1` 의 Dockerfile 은 `/tmp/work/q5/image` 에 있습니다. 원래 이 프로그램은 이미지에 정해 둔 인자(`--region …`)를 받아 시작해야 하는데, `docker compose logs app` 를 보면 `run args=[]` 로 **인자가 비어 있습니다.** 래퍼(`wrap.sh`)는 그대로 쓰면서 `run.sh` 가 **이미지에 정해진 인자 그대로** 받게 하고 `app` 이 실행 중이게 하세요. 이미지는 다시 빌드하지 않습니다.',
     '이미지의 `CMD` 가 무엇인지는 `image/Dockerfile` 이나 `docker image inspect notify:1` 에서 읽을 수 있습니다. compose 의 `entrypoint` 를 적으면 이미지의 `ENTRYPOINT` 만 바뀌는지, 이미지의 기본 명령(`CMD`)은 어떻게 되는지 Compose 파일 레퍼런스의 `entrypoint` 항목을 읽고, 실제로는 `docker inspect` 로 컨테이너의 `Config.Cmd` 를 확인해 보세요.',
     "cd /tmp/work/q5\ngrep CMD image/Dockerfile\ndocker compose logs app                      # run args=[]\ndocker inspect -f '{{json .Config.Cmd}}' $(docker compose ps -q app)    # null\ntok=$(docker image inspect -f '{{index .Config.Cmd 1}}' notify:1)\ncat >> compose.yaml <<EOF\n    command: [\"--region\", \"$tok\"]\nEOF\ndocker compose up -d\ndocker compose logs app                      # wrap ready / run args=[--region ...]\n\n# compose 에서 entrypoint 를 적으면 이미지의 ENTRYPOINT 를 바꿀 뿐 아니라 이미지의 CMD 도 비운다. 필요한 인자는 command: 로 다시 적어 준다",
     CLEAN + "mkdir -p /tmp/work/q5/image && cd /tmp/work/q5 && " + RND + FILE('/tmp/work/q5/image/Dockerfile', DF5) + FILE('/tmp/work/q5/image/run.sh', RUN5) + FILE('/tmp/work/q5/image/wrap.sh', WRAP5) + SUB('/tmp/work/q5/image/Dockerfile', A='c') + FILE('/tmp/work/q5/compose.yaml', COMPOSE5) + "(cd image && docker build -q -t notify:1 . >/dev/null 2>&1); docker compose up -d >/dev/null 2>&1; sleep 2; ",
     [chk('app 이 이미지 notify:1 로 실행 중이다', 'cd /tmp/work/q5 && id=$(docker compose ps -q --status running app | head -1) && [ -n "$id" ] && [ "$(docker inspect -f "{{.Image}}" $id)" = "$(docker image inspect -f "{{.Id}}" notify:1)" ]'),
      chk('래퍼가 여전히 먼저 실행된다', 'cd /tmp/work/q5 && id=$(docker compose ps -q --status running app | head -1) && [ -n "$id" ] && [ "$(docker inspect -f "{{index .Config.Entrypoint 0}}" $id)" = /opt/wrap.sh ] && docker logs $id 2>&1 | grep -qx "wrap ready"'),
      chk('run.sh 가 받은 인자가 이미지에 정해 둔 값과 같다', 'cd /tmp/work/q5 && id=$(docker compose ps -q --status running app | head -1) && [ -n "$id" ] && exp=$(docker image inspect -f "{{join .Config.Cmd \\" \\"}}" notify:1) && [ -n "$exp" ] && docker logs $id 2>&1 | grep -qxF "run args=[$exp]"')])

# 6. YAML 이 숫자로 읽어 바꾸는 값
COMPOSE6 = """services:
  app:
    image: alpine
    init: true
    command: sleep 3600
    environment:
      RELEASE: __REL__
      ZIP: __ZIP__"""
b.nt('파일에는 3.10 인데 컨테이너에는 3.1: 숫자로 읽히는 환경 변수 값',
     '`/tmp/work/q6/compose.yaml` 의 `app` 은 배포 노트(`/tmp/work/q6/notes.txt`)에 적힌 `RELEASE` 와 `ZIP` 값을 그대로 옮겨 적은 서비스이고, 지금 실행 중입니다. 그런데 컨테이너 안에서 `printenv` 로 보면 두 값이 노트와 **다릅니다.** `compose.yaml` 을 고쳐서 노트의 값이 **글자 그대로** 들어간 `app` 이 실행 중이게 하세요. `notes.txt` 는 바꾸지 않습니다.',
     '`docker compose config` 는 compose 가 파일을 읽어 해석한 결과를 보여 줍니다. 파일에 적은 글자와 해석된 값을 나란히 비교해 보세요. 값이 어떤 종류(숫자인지 글자인지)로 읽혔는지가 열쇠이고, 이를 글자로 읽게 만드는 방법이 있습니다.',
     "cd /tmp/work/q6\ncat notes.txt\ndocker compose config | grep -E 'RELEASE|ZIP'     # 3.1 / 668 처럼 바뀌어 있다\nsed -i 's/RELEASE: \\(.*\\)/RELEASE: \"\\1\"/; s/ZIP: \\(.*\\)/ZIP: \"\\1\"/' compose.yaml\ncat compose.yaml\ndocker compose up -d\ndocker compose exec app printenv RELEASE ZIP\n\n# 따옴표 없는 4.30 은 소수(4.3)로, 05123 은 8진수 숫자(2643)로 읽혀 컨테이너에는 다른 값이 들어간다. 따옴표로 글자임을 알려 주면 그대로 들어간다 (리스트 형식 - RELEASE=4.30 도 글자로 읽는다)",
     CLEAN + "mkdir -p /tmp/work/q6 && cd /tmp/work/q6 && " + RND + "rel=\"$(( $(echo $a | cut -c1) % 8 + 2 )).$(( $(echo $b | cut -c1) % 9 + 1 ))0\"; zip=\"05$(echo $c | cut -c1-3 | tr 89 45)\"; " + FILE('/tmp/work/q6/compose.yaml', COMPOSE6) + "sed -i -e \"s/__REL__/$rel/\" -e \"s/__ZIP__/$zip/\" compose.yaml; printf '배포 노트\\nRELEASE=%s\\nZIP=%s\\n' \"$rel\" \"$zip\" > notes.txt; md5sum notes.txt > /tmp/.etude_q6.md5; docker compose up -d >/dev/null 2>&1; ",
     [chk('app 이 실행 중이다', 'cd /tmp/work/q6 && [ "$(docker compose ps -q --status running app | wc -l)" = 1 ]'),
      chk('컨테이너 안의 RELEASE 가 노트의 값과 글자까지 같다', 'cd /tmp/work/q6 && id=$(docker compose ps -q --status running app | head -1) && exp=$(sed -n "s/^RELEASE=//p" notes.txt) && [ -n "$id" ] && [ -n "$exp" ] && [ "$(docker exec $id printenv RELEASE)" = "$exp" ]'),
      chk('컨테이너 안의 ZIP 이 노트의 값과 글자까지 같다', 'cd /tmp/work/q6 && id=$(docker compose ps -q --status running app | head -1) && exp=$(sed -n "s/^ZIP=//p" notes.txt) && [ -n "$id" ] && [ -n "$exp" ] && [ "$(docker exec $id printenv ZIP)" = "$exp" ]'),
      chk('노트는 그대로다', 'cd /tmp/work/q6 && md5sum -c /tmp/.etude_q6.md5 >/dev/null 2>&1')])

# 7. ARG 는 쓰는 줄보다 위에서 선언해야 한다
DF7 = """FROM alpine:3.19
RUN echo "release=$RELEASE" > /etc/release
ARG RELEASE
CMD ["cat", "/etc/release"]"""
COMPOSE7 = """services:
  app:
    build:
      context: .
      args:
        RELEASE: rel-__A__"""
b.nt('빌드 인자를 넘겼는데 이미지의 release 값이 비어 있다',
     '`/tmp/work/q7` 의 `app` 서비스는 `compose.yaml` 의 `build.args` 로 `RELEASE` 값을 넘기고, Dockerfile 은 빌드하는 동안 그 값을 `/etc/release` 파일에 적습니다. 이미 한 번 빌드되어 있는데 `docker compose run --rm app` 을 하면 `release=` 뒤가 **비어 있습니다.** `compose.yaml` 은 고치지 말고 Dockerfile 만 고친 뒤 이미지를 **다시 빌드**해서, 이미지의 `/etc/release` 에 넘긴 값이 적히게 하세요. 값을 Dockerfile 에 직접 적어 넣으면 안 됩니다.',
     '`docker history --no-trunc 이미지` 로 `RUN` 줄이 어떤 값을 받고 실행됐는지 볼 수 있습니다. 고친 뒤에는 이미지를 새로 만들어야 반영됩니다.',
     "cd /tmp/work/q7\ncat Dockerfile\ndocker compose run --rm -T app          # release= (비어 있음)\ncat > Dockerfile <<'EOF'\nFROM alpine:3.19\nARG RELEASE\nRUN echo \"release=$RELEASE\" > /etc/release\nCMD [\"cat\", \"/etc/release\"]\nEOF\ndocker compose build\ndocker compose run --rm -T app          # release=rel-...\ndocker history --no-trunc --format '{{.CreatedBy}}' q7-app | head -3\n\n# ARG 는 선언한 줄부터 그 뒤에서만 값을 가진다. RUN 보다 아래에 선언하면 RUN 은 빈 값으로 실행된다. 올바른 빌드의 RUN 줄은 history 에 RELEASE=값 이 붙어 보인다",
     CLEAN + "mkdir -p /tmp/work/q7 && cd /tmp/work/q7 && " + RND + FILE('/tmp/work/q7/Dockerfile', DF7) + FILE('/tmp/work/q7/compose.yaml', COMPOSE7) + SUB('/tmp/work/q7/compose.yaml', A='c') + "md5sum compose.yaml > /tmp/.etude_q7.md5; docker compose build >/dev/null 2>&1; ",
     [chk('다시 빌드한 이미지의 /etc/release 에 넘긴 값이 적혀 있다', 'cd /tmp/work/q7 && img=$(docker compose config --images | head -1) && [ -n "$img" ] && docker image inspect "$img" >/dev/null 2>&1 && exp=$(sed -n "s/^ *RELEASE: //p" compose.yaml) && [ -n "$exp" ] && [ "$(docker run --rm --entrypoint cat "$img" /etc/release 2>&1)" = "release=$exp" ]'),
      chk('그 값은 빌드할 때 받아서 쓴 값이다', 'cd /tmp/work/q7 && img=$(docker compose config --images | head -1) && exp=$(sed -n "s/^ *RELEASE: //p" compose.yaml) && [ -n "$img" ] && [ -n "$exp" ] && docker history --no-trunc --format "{{.CreatedBy}}" "$img" 2>/dev/null | grep RUN | grep -qF "RELEASE=$exp"'),
      chk('Dockerfile 에 값이 직접 적혀 있지 않다', 'cd /tmp/work/q7 && exp=$(sed -n "s/^ *RELEASE: //p" compose.yaml) && [ -n "$exp" ] && ! grep -qF "$exp" Dockerfile'),
      chk('compose.yaml 은 그대로다', 'cd /tmp/work/q7 && md5sum -c /tmp/.etude_q7.md5 >/dev/null 2>&1')])

# 8. ENV 값에 공백이 있을 때
DF8 = """FROM alpine:3.19
ENV TITLE=Night Shift r__A__
ENV LANG_CODE=ko
CMD ["sh", "-c", "echo \\"[$LANG_CODE] $TITLE\\""]"""
b.nt('Syntax error 로 빌드가 멈춘다: ENV 줄',
     '`/tmp/work/q8` 의 Dockerfile 로 `docker build -t welcome:1 .` 을 하면 `Syntax error - can\'t find = in ...` 오류로 **빌드가 멈춥니다.** Dockerfile 을 고쳐 `welcome:1` 을 빌드하세요. 이미지의 환경 변수 `TITLE` 은 `title.txt` 에 적힌 제목(공백 포함)이 **그대로**, `LANG_CODE` 는 `ko` 여야 하고, 컨테이너를 실행하면 `[ko] 제목` 이 출력되어야 합니다. `title.txt` 는 바꾸지 않습니다.',
     '오류 메시지가 어느 줄과 어떤 낱말을 가리키는지 읽어 보세요. `ENV` 는 `이름=값` 형식을 쓸 때 값을 어디까지로 읽는지, 공백이 든 값은 어떻게 적어야 하는지 Dockerfile 레퍼런스의 `ENV` 항목에서 확인할 수 있습니다.',
     "cd /tmp/work/q8\ndocker build -t welcome:1 .          # Syntax error - can't find = in \"Shift\". Must be of the form: name=value\nsed -i 's/^ENV TITLE=\\(.*\\)$/ENV TITLE=\"\\1\"/' Dockerfile\ncat Dockerfile\ndocker build -t welcome:1 .\ndocker run --rm welcome:1\n\n# ENV 이름=값 형식은 값이 공백에서 끝난다고 읽어서 뒤의 낱말을 새 변수 이름으로 보고 오류를 낸다. 공백이 든 값은 따옴표로 감싼다 (ENV TITLE Night Shift 처럼 이름 뒤에 공백으로 쓰는 옛 형식은 줄 끝까지가 값이지만, 이름=값 형식이 권장된다)",
     CLEAN + "mkdir -p /tmp/work/q8 && cd /tmp/work/q8 && " + RND + FILE('/tmp/work/q8/Dockerfile', DF8) + SUB('/tmp/work/q8/Dockerfile', A='c') + "echo \"Night Shift r$c\" > title.txt; md5sum title.txt > /tmp/.etude_q8.md5; ",
     [chk('welcome:1 의 TITLE 이 title.txt 의 제목 그대로다', 'docker image inspect welcome:1 >/dev/null 2>&1 && exp=$(cat /tmp/work/q8/title.txt) && [ -n "$exp" ] && docker image inspect -f "{{range .Config.Env}}{{println .}}{{end}}" welcome:1 | grep -qxF "TITLE=$exp"'),
      chk('LANG_CODE 도 이미지에 들어 있다', 'docker image inspect -f "{{range .Config.Env}}{{println .}}{{end}}" welcome:1 2>/dev/null | grep -qx "LANG_CODE=ko"'),
      chk('컨테이너를 실행하면 두 값이 함께 출력된다', 'docker image inspect welcome:1 >/dev/null 2>&1 && [ "$(docker run --rm welcome:1 2>&1)" = "[ko] $(cat /tmp/work/q8/title.txt)" ]'),
      chk('title.txt 는 그대로다', 'cd /tmp/work/q8 && md5sum -c /tmp/.etude_q8.md5 >/dev/null 2>&1')])

# 9. 객관식: COPY 폴더는 내용만 복사된다
b.choice('COPY 로 폴더를 복사하면 폴더 이름이 따라갈까',
         '빌드 컨텍스트에 `config/app.ini` 파일이 있고, Dockerfile 에 `COPY config /app/` 한 줄이 있습니다. 이 이미지 안에서 `app.ini` 는 어디에 생길까요?',
         '`cp -r config /app/` 처럼 폴더째 넣는 명령과 `COPY` 가 같은 규칙인지 떠올려 보세요. 확인하려면 이미지를 빌드해 `find /app` 을 실행해 볼 수 있습니다.',
         ['`/app/config/app.ini` (폴더 이름이 그대로 따라 들어간다)', '`/app/app.ini` (폴더 안의 내용만 /app/ 으로 복사된다)', '`/config/app.ini` (원본 경로를 루트에서부터 되살린다)', '빌드가 실패한다 (폴더는 ADD 로만 복사할 수 있다)'], 1,
         '`COPY 폴더 대상/` 은 **폴더의 내용**을 대상 폴더 안으로 복사합니다. 폴더 이름까지 이어 붙지 않으므로 `app.ini` 는 `/app/app.ini` 에 생깁니다. 직접 빌드해 `find /app` 을 하면 `/app` 과 `/app/app.ini` 만 나옵니다. 폴더 이름을 살리려면 `COPY config /app/config/` 처럼 대상에 이름을 적습니다. `COPY` 도 폴더를 복사할 수 있어 빌드는 실패하지 않습니다.')

# 10. 빈칸: compose config --images
b.fill('스택이 쓰는 이미지 이름만 출력하기',
       '`compose.yaml` 이 변수(`${TAG}`)와 `build:` 를 섞어 쓰고 있어서, 이 스택이 **실제로 쓸 이미지 이름**을 파일을 열어 읽기가 번거롭습니다. 변수를 채우고 합친 최종 설정에서 이미지 이름만 한 줄에 하나씩 출력하는 명령의 빈칸을 채우세요.',
       '`docker compose config` 의 도움말(`--help`)에서 무엇을 출력할지 고르는 옵션들을 살펴보세요.',
       'docker compose config {0}', ['--images', '--quiet', '--volumes', '--profiles'], [0],
       '`docker compose config --images` 는 변수를 채운 최종 설정에서 서비스가 쓰는 이미지 이름만 한 줄씩 출력합니다. `build:` 만 있고 `image:` 가 없는 서비스는 compose 가 붙일 이름(`프로젝트-서비스`)으로 나옵니다. `--quiet` 은 아무것도 출력하지 않고 검증만 하고, `--volumes` 는 볼륨 이름, `--profiles` 는 프로파일 이름을 출력합니다. 서비스 이름만 뽑는 옵션은 `--services` 입니다.')

# 11. 순서: Dockerfile 없는 이미지의 설정을 읽어 같은 설정으로 다시 만들기
b.order('Dockerfile 이 사라진 이미지의 설정을 읽어 다시 만들기',
        'Dockerfile 이 사라지고 이미지 `legacy:3` 만 남았습니다. 이 이미지와 **같은 사용자·작업 폴더·실행 명령**을 가진 이미지를 새 Dockerfile 로 다시 만들려고 합니다. 새 이미지의 이름은 `legacy:rebuilt` 이고, 옛 이미지와 값이 같은지 **비교하고 나서** 지웁니다. 순서대로 카드를 놓으세요.',
        '각 카드가 앞 카드에서 나온 결과물(읽어 낸 값, 쓴 파일, 만든 이미지)을 쓰는지 따져 보세요.',
        ['`docker build -t legacy:rebuilt .` 로 새 이미지를 만든다', '`docker image inspect legacy:3` 으로 User·WorkingDir·Entrypoint·Cmd 값을 읽는다', '비교가 끝난 `legacy:rebuilt` 를 `docker rmi legacy:rebuilt` 로 지운다', '읽어 낸 값을 `USER`·`WORKDIR`·`ENTRYPOINT`·`CMD` 줄로 옮겨 Dockerfile 을 쓴다', '`docker image inspect legacy:rebuilt` 로 읽어 두었던 값과 같은지 비교한다'], [1, 3, 0, 4, 2],
        '먼저 `inspect` 로 옛 이미지의 설정 값을 읽고, 그 값으로 Dockerfile 을 쓴 다음, 빌드해서 새 이미지를 만듭니다. 새 이미지를 `inspect` 로 열어 값이 같은지 비교하고, 비교가 끝난 뒤에야 임시 이미지를 지울 수 있습니다. 값은 `docker history` 의 줄에서도 짐작할 수 있지만, 실제로 적용되는 최종 값은 `inspect` 의 `Config` 가 정확합니다.')

if __name__ == '__main__':
    preview(b)
