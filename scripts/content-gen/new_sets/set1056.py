import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1056: 도커 단원 35(Compose와 운영) 실습 2 — 단원 마지막 실습 745 뒤에 둔다.
# 근거: 2026-12-05 실습 비율 보강. 도커 분야(공개) 실습 문항 비율 28.9%로 기준 29% 바로 아래, 단원 35 는 19%.
#   번호 1050~1059 는 2026-12-05 실습 비율 보강용.
# 비교한 세트(도커 Compose 실습 전부): 237(쓰고 올리기·ps·logs·exec·.env·볼륨·-p·depends_on), 552(네트워크 분리·healthcheck·up --build·-f 병합·제한),
#   745(프로파일·변수 우선순위·스케일·run --rm·completed_successfully·죽은 서비스 하나만·프로젝트 이름), 531(시작 실패: YAML·필수 변수·포트·이름·고아),
#   490·755(포트 치환·-f 와 .env), 532(docker run -v 로 시크릿 파일), 554(stats·events), 743(OOM).
#   겹치지 않게: 무작위로 잡힌 호스트 포트 찾기(compose port), 바인드한 설정 파일을 고쳤는데 앱은 옛 값(restart),
#   compose.yaml 을 고치고 restart 만 해서 반영 안 됨(up -d), 포트를 잡은 컨테이너의 compose 파일을 레이블로 찾아 그 스택만 내리기,
#   환경 변수 비밀번호를 compose secrets 로 옮기기, compose top 으로 수상한 프로세스가 도는 서비스 찾아 멈추기만 다룬다.
# 샌드박스 docker(dind). 이미지는 alpine:3.19 만 쓴다(busybox 에 httpd 가 없어 웹은 nc 로 흉내). 값은 실행마다 무작위이고 정답은 /tmp/work/.* 에 남긴다.

def put(path, text):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"

PRE = ("docker rm -f -v $(docker ps -aq) >/dev/null 2>&1; docker network prune -f >/dev/null 2>&1; docker volume prune -af >/dev/null 2>&1; "
       "rm -rf /tmp/work /srv/apps /tmp/*.txt; mkdir -p /tmp/work; "
       "docker image inspect alpine:3.19 >/dev/null 2>&1 || docker pull -q alpine:3.19 >/dev/null 2>&1; true\n")

def setup(body):
    return PRE + put('/tmp/work/.s.sh', 'set -e\ncd /tmp/work\n' + body) + ' && sh /tmp/work/.s.sh; rc=$?; rm -f /tmp/work/.s.sh; exit $rc'

def cid(d, svc):
    return f'$(cd {d} && docker compose ps -aq {svc} 2>/dev/null | head -1)'

b = SetBuilder(1056, 'Compose 운영 실습 2: 무작위 포트·설정 다시 읽히기·restart 와 up·포트 주인 스택·secrets·수상한 프로세스',
               '떠 있는 Compose 스택을 운영하며 자주 헷갈리는 것을 직접 해 봅니다. 무작위로 잡힌 호스트 포트를 찾고, 바인드한 설정 파일을 고쳤는데 앱이 옛 값을 쓰는 이유를 보고, compose.yaml 을 고친 뒤 restart 만으로는 반영되지 않는 것을 up -d 로 고칩니다. 8080 을 잡고 있는 컨테이너가 어느 폴더의 compose 파일에서 왔는지 레이블로 찾아 그 스택만 내리고, 환경 변수로 넘기던 비밀번호를 secrets 로 옮기고, compose top 으로 수상한 프로세스가 도는 서비스를 찾아 멈춥니다.',
               'docker', '도커', 35, 0, '🧰',
               [{"title": "docker compose port", "url": "https://docs.docker.com/reference/cli/docker/compose/port/"},
                {"title": "docker compose restart", "url": "https://docs.docker.com/reference/cli/docker/compose/restart/"},
                {"title": "docker compose up", "url": "https://docs.docker.com/reference/cli/docker/compose/up/"},
                {"title": "Compose secrets", "url": "https://docs.docker.com/compose/how-tos/use-secrets/"},
                {"title": "docker compose top", "url": "https://docs.docker.com/reference/cli/docker/compose/top/"}], 1056)
b.use_case = 'Compose 로 띄운 서버에서 포트·설정 반영·비밀번호 관리·낯선 프로세스 때문에 헤맬 때, 어느 명령으로 무엇을 확인하고 고칠지 바로 알 수 있어요.'

# 1: web 은 호스트 포트를 정하지 않고 80 만 공개한다
S1 = setup(r'''tok=$(tr -dc a-z0-9 </dev/urandom | head -c 10)
mkdir -p q1/www && echo "hello-$tok" > q1/www/index && echo "hello-$tok" > .page
cat > q1/compose.yaml <<'EOF'
services:
  web:
    image: alpine:3.19
    init: true
    volumes:
      - ./www:/www:ro
    command: ["nc", "-lk", "-p", "80", "-e", "cat", "/www/index"]
    ports:
      - "80"
  admin:
    image: alpine:3.19
    init: true
    command: ["nc", "-lk", "-p", "9000", "-e", "echo", "admin"]
    ports:
      - "9000"
EOF
cd q1 && docker compose up -d >/dev/null 2>&1
sleep 1
''')

# 2: 바인드한 설정 파일을 sed -i 로 고쳤다(새 파일로 바뀜)
S2 = setup(r'''mkdir -p q2 && cd q2
echo "mode=blue" > app.conf
cat > compose.yaml <<'EOF'
services:
  app:
    image: alpine:3.19
    init: true
    volumes:
      - ./app.conf:/etc/app.conf:ro
    command: ["sh", "-c", "cp /etc/app.conf /tmp/loaded; echo loaded $(cat /etc/app.conf); exec sleep 3600"]
  db:
    image: alpine:3.19
    init: true
    command: ["sleep", "3600"]
EOF
docker compose up -d >/dev/null 2>&1
sleep 1
new=green-$(tr -dc a-z0-9 </dev/urandom | head -c 6)
sed -i "s/^mode=.*/mode=$new/" app.conf
docker compose ps -q db > /tmp/work/.db2
docker inspect -f '{{.State.StartedAt}}' $(cat /tmp/work/.db2) > /tmp/work/.dbstart2
''')

# 3: compose.yaml 의 environment 를 고치고 restart 만 했다
S3 = setup(r'''mkdir -p q3 && cd q3
cat > compose.yaml <<'EOF'
services:
  api:
    image: alpine:3.19
    init: true
    environment:
      LOG_LEVEL: info
    command: ["sleep", "3600"]
  cache:
    image: alpine:3.19
    init: true
    command: ["sleep", "3600"]
EOF
docker compose up -d >/dev/null 2>&1
lv=debug-$(tr -dc a-z0-9 </dev/urandom | head -c 5)
sed -i "s/LOG_LEVEL: info/LOG_LEVEL: $lv/" compose.yaml
echo $lv > /tmp/work/.lv3
docker compose restart >/dev/null 2>&1
docker compose ps -q cache > /tmp/work/.cache3
''')

# 4: 세 팀의 스택. 하나만 8080 을 잡고, 프로젝트 이름은 폴더 이름과 다르다
S4 = setup(r'''own=$(printf 'shop\nblog\nwiki\n' | shuf | head -1)
for t in shop blog wiki; do
  d=/srv/apps/$t/deploy; mkdir -p $d
  p=p$(tr -dc a-z0-9 </dev/urandom | head -c 6)
  if [ $t = $own ]; then port='    ports:
      - "8080:80"'; else port=''; fi
  cat > $d/compose.yaml <<EOF
name: $p
services:
  web:
    image: alpine:3.19
    init: true
    command: ["nc", "-lk", "-p", "80", "-e", "echo", "$t"]
$port
  worker:
    image: alpine:3.19
    init: true
    command: ["sleep", "3600"]
EOF
  (cd $d && docker compose up -d >/dev/null 2>&1)
  [ $t = $own ] && echo $d/compose.yaml > /tmp/work/.own4 && echo $p > /tmp/work/.proj4
done
docker ps -q --filter label=com.docker.compose.project | sort > /tmp/work/.all4
''')

# 5: 비밀번호를 환경 변수로 넘기고 있다
S5 = setup(r'''mkdir -p q5 && cd q5
pw=$(tr -dc A-Za-z0-9 </dev/urandom | head -c 16)
echo "DB_PASSWORD=$pw" > .env
printf '%s' "$pw" > db_password.txt
cat > compose.yaml <<'EOF'
services:
  app:
    image: alpine:3.19
    init: true
    environment:
      DB_PASSWORD: ${DB_PASSWORD}
      DB_HOST: db.internal
    command: ["sleep", "3600"]
EOF
docker compose up -d >/dev/null 2>&1
''')

# 6: 세 서비스 중 하나에서 이름이 수상한 프로세스가 돈다
S6 = setup(r'''bad=$(printf 'api\nworker\ncache\n' | shuf | head -1)
mkdir -p q6 && cd q6
{ echo 'services:'
  for s in api worker cache; do
    if [ $s = $bad ]; then cmd='["sh", "-c", "cp /bin/busybox /tmp/kworker-xmr; /tmp/kworker-xmr sleep 3600 & exec sleep 3600"]'; else cmd='["sleep", "3600"]'; fi
    printf '  %s:\n    image: alpine:3.19\n    init: true\n    command: %s\n' $s "$cmd"
  done; } > compose.yaml
docker compose up -d >/dev/null 2>&1
echo $bad > /tmp/work/.bad6
for s in api worker cache; do echo "$s $(docker compose ps -q $s)"; done > /tmp/work/.ids6
sleep 1
''')

# 1
b.nt('무작위로 잡힌 호스트 포트 찾기',
     '`/tmp/work/q1` 의 `web` 은 `compose.yaml` 에 `ports: - "80"` 처럼 컨테이너 포트만 적어 두어, 호스트 쪽 포트는 도커가 무작위로 골랐습니다(`admin` 도 같은 방식).\n\n'
     '1. `web` 의 컨테이너 포트 80 이 연결된 **호스트 포트 번호**만 `/tmp/port.txt` 에 쓰세요.\n'
     '2. 그 호스트 포트(`127.0.0.1`)로 접속해 받은 한 줄을 `/tmp/page.txt` 에 저장하세요. (HTTP 가 아니라 접속하면 한 줄을 돌려주는 TCP 서버입니다.)',
     '`docker compose ps` 의 PORTS 칸에도 보이지만, 서비스 이름과 컨테이너 포트로 호스트 쪽 주소만 뽑아 주는 compose 하위 명령이 있습니다. 접속은 `nc 127.0.0.1 포트 </dev/null` 로 합니다.',
     "cd /tmp/work/q1\ndocker compose ps\ndocker compose port web 80              # 0.0.0.0:32768 같은 모양\n"
     "docker compose port web 80 | head -1 | awk -F: '{print $NF}' > /tmp/port.txt\nnc 127.0.0.1 $(cat /tmp/port.txt) </dev/null > /tmp/page.txt\ncat /tmp/port.txt /tmp/page.txt\n\n"
     "# 호스트 포트를 비우면 컨테이너를 다시 만들 때마다 번호가 바뀐다. 다른 서비스가 그 번호에 기대면 안 되고, 고정이 필요하면 \"8080:80\" 처럼 적는다",
     S1,
     [chk('/tmp/port.txt 가 web 의 80 이 연결된 호스트 포트다',
          'cd /tmp/work/q1 && [ "$(tr -d "[:space:]" < /tmp/port.txt)" = "$(docker compose port web 80 | head -1 | awk -F: "{print \\$NF}")" ]'),
      chk('/tmp/page.txt 가 web 의 응답이다', '[ "$(cat /tmp/page.txt 2>/dev/null)" = "$(cat /tmp/work/.page)" ]')])

# 2
b.nt('설정 파일을 고쳤는데 앱은 옛 값을 쓴다',
     '`/tmp/work/q2` 의 `app` 은 `./app.conf` 를 `/etc/app.conf` 로 바인드해 두고, **시작할 때 한 번** 읽어 `/tmp/loaded` 에 복사해 씁니다. 방금 누가 호스트의 `app.conf` 를 새 값으로 고쳤습니다.\n\n'
     '`app` 이 **지금 호스트의 `app.conf` 내용**을 읽은 상태가 되게 하세요. `compose.yaml` 은 고치지 않고, 같은 스택의 `db` 컨테이너는 건드리지 마세요. '
     '고치기 전에 `docker compose exec app cat /etc/app.conf` 도 한 번 보세요. 호스트 파일과 다르다면 이유를 풀이에서 확인하세요.',
     '`docker compose up -d` 를 다시 해도 compose 입장에서는 바뀐 설정이 없어 아무 일도 일어나지 않습니다. 컨테이너를 다시 시작하는 compose 하위 명령에 서비스 이름을 주세요.',
     "cd /tmp/work/q2\ncat app.conf\ndocker compose exec app cat /etc/app.conf /tmp/loaded   # 옛 값\ndocker compose up -d                                      # 바뀐 것 없음\n"
     "docker compose restart app\ndocker compose exec app cat /tmp/loaded\n\n"
     "# sed -i 나 많은 편집기는 파일을 새로 써서 바꿔치기한다(inode 가 바뀜). 파일 하나를 바인드하면 컨테이너는 옛 inode 를 계속 보여서\n"
     "# 컨테이너 안의 /etc/app.conf 조차 옛 내용이다. restart 때 마운트를 다시 하므로 새 파일이 보인다. 자주 바꾸는 설정은 폴더째 바인드한다",
     S2,
     [chk('app 이 실행 중이고 지금 app.conf 의 내용을 읽었다',
          'id=' + cid('/tmp/work/q2', 'app') + '; [ -n "$id" ] && [ "$(docker inspect -f "{{.State.Running}}" $id)" = true ] && [ "$(docker exec $id cat /tmp/loaded 2>/dev/null)" = "$(cat /tmp/work/q2/app.conf)" ] && [ "$(docker exec $id cat /etc/app.conf 2>/dev/null)" = "$(cat /tmp/work/q2/app.conf)" ]'),
      chk('db 컨테이너는 처음 그대로다(다시 만들거나 재시작하지 않았다)',
          'id=$(cat /tmp/work/.db2); [ "$(cd /tmp/work/q2 && docker compose ps -q db)" = "$id" ] && [ "$(docker inspect -f "{{.State.Running}} {{.State.StartedAt}}" $id)" = "true $(cat /tmp/work/.dbstart2)" ]'),
      chk('compose.yaml 에서 app.conf 를 그대로 바인드한다', 'grep -q "./app.conf:/etc/app.conf:ro" /tmp/work/q2/compose.yaml')])

# 3
b.nt('compose.yaml 을 고치고 restart 했는데 그대로다',
     '`/tmp/work/q3` 에서 동료가 `compose.yaml` 의 `api` 환경 변수 `LOG_LEVEL` 을 새 값으로 고치고 `docker compose restart` 를 했습니다. 그런데 `api` 안의 `LOG_LEVEL` 은 여전히 `info` 입니다.\n\n'
     '`api` 컨테이너의 `LOG_LEVEL` 이 **지금 `compose.yaml` 에 적힌 값**이 되게 하세요. `compose.yaml` 은 고치지 말고, `cache` 컨테이너는 다시 만들지 마세요.',
     '`restart` 는 있는 컨테이너를 껐다 켤 뿐 설정을 다시 읽지 않습니다. 환경 변수는 컨테이너를 만들 때 정해집니다. compose 가 파일과 지금 컨테이너를 비교해 다른 것만 다시 만드는 명령을 떠올려 보세요.',
     "cd /tmp/work/q3\ngrep LOG_LEVEL compose.yaml\ndocker compose exec api printenv LOG_LEVEL      # info\ndocker compose up -d                              # api 만 Recreated, cache 는 Running\n"
     "docker compose exec api printenv LOG_LEVEL\n\n"
     "# restart 는 컨테이너 설정(환경 변수·이미지·포트)을 바꾸지 않는다. compose.yaml 을 고쳤으면 up -d 로 바뀐 서비스만 다시 만든다",
     S3,
     [chk('api 의 LOG_LEVEL 이 compose.yaml 의 값이다',
          'id=' + cid('/tmp/work/q3', 'api') + '; [ -n "$id" ] && [ "$(docker exec $id printenv LOG_LEVEL 2>/dev/null)" = "$(cat /tmp/work/.lv3)" ]'),
      chk('cache 컨테이너는 다시 만들지 않았다', '[ "$(cd /tmp/work/q3 && docker compose ps -q cache)" = "$(cat /tmp/work/.cache3)" ]'),
      chk('compose.yaml 의 LOG_LEVEL 은 그대로다', 'grep -q "LOG_LEVEL: $(cat /tmp/work/.lv3)" /tmp/work/q3/compose.yaml')])

# 4
b.nt('8080 을 잡은 컨테이너의 스택만 내리기',
     '이 서버에는 여러 팀이 `/srv/apps/*/deploy` 에서 Compose 로 올린 스택이 섞여 있습니다. 새 서비스를 띄우려는데 호스트 포트 **8080** 을 누군가 쓰고 있습니다. 프로젝트 이름은 폴더 이름과 다르게 지어져 있습니다.\n\n'
     '1. 8080 을 공개한 컨테이너를 올린 **compose 파일의 절대 경로**를 `/tmp/owner.txt` 에 쓰세요.\n'
     '2. **그 스택만** 내리세요(그 스택의 컨테이너·네트워크가 사라져야 합니다). 다른 팀 스택의 컨테이너는 하나도 건드리면 안 됩니다.',
     '`docker ps` 의 `--filter publish=8080` 으로 컨테이너를 고를 수 있습니다. compose 가 만든 컨테이너에는 `com.docker.compose.` 로 시작하는 레이블에 프로젝트 이름·작업 폴더·compose 파일 경로가 붙어 있습니다(`docker inspect` 의 `Config.Labels`). 내릴 때는 그 폴더에서 `down` 하거나 `-p 프로젝트` 를 주세요.',
     "docker ps --filter publish=8080\nid=$(docker ps -q --filter publish=8080)\ndocker inspect -f '{{json .Config.Labels}}' $id\n"
     "docker inspect -f '{{index .Config.Labels \"com.docker.compose.project.config_files\"}}' $id > /tmp/owner.txt\ncat /tmp/owner.txt\n"
     "docker compose -f $(cat /tmp/owner.txt) down\ndocker compose ls\n\n"
     "# 레이블 com.docker.compose.project(이름)·project.working_dir(폴더)·project.config_files(파일)로 누가 어디서 띄웠는지 찾는다.\n"
     "# docker rm -f 로 컨테이너 하나만 지우면 같은 스택의 다른 서비스와 네트워크가 남고, 다음 up 때 다시 살아난다",
     S4,
     [chk('/tmp/owner.txt 가 8080 을 잡았던 스택의 compose 파일이다', '[ "$(tr -d "[:space:]" < /tmp/owner.txt)" = "$(cat /tmp/work/.own4)" ]'),
      chk('그 스택의 컨테이너와 네트워크가 없고 8080 이 비었다',
          '[ "$(docker ps -aq --filter label=com.docker.compose.project=$(cat /tmp/work/.proj4) | wc -l)" = 0 ] && [ "$(docker network ls -q --filter label=com.docker.compose.project=$(cat /tmp/work/.proj4) | wc -l)" = 0 ] && [ -z "$(docker ps -q --filter publish=8080)" ]'),
      chk('다른 스택의 컨테이너는 처음 그대로 돈다',
          'p=$(cat /tmp/work/.proj4); for id in $(cat /tmp/work/.all4); do pr=$(docker inspect -f "{{index .Config.Labels \\"com.docker.compose.project\\"}}" $id 2>/dev/null) || continue; [ "$pr" = "$p" ] && continue; echo $id; done > /tmp/work/.left4; '
          '[ "$(wc -l < /tmp/work/.left4)" = 4 ] && for id in $(cat /tmp/work/.left4); do [ "$(docker inspect -f "{{.State.Running}}" $id)" = true ] || exit 1; done')])

# 5
b.nt('환경 변수로 넘기던 비밀번호를 secrets 로 옮기기',
     '`/tmp/work/q5` 의 `app` 은 DB 비밀번호를 환경 변수 `DB_PASSWORD` 로 받습니다. 그래서 `docker inspect` 만 해도 비밀번호가 보입니다. 같은 값이 `db_password.txt` 에 들어 있습니다.\n\n'
     '`compose.yaml` 을 고쳐 비밀번호가 Compose **secrets** 로 `app` 컨테이너의 `/run/secrets/db_password` 파일에 들어가게 하고, 환경 변수 `DB_PASSWORD` 는 더 이상 넘기지 마세요. `DB_HOST` 는 그대로 들어가야 하고, 반영한 `app` 이 실행 중이어야 합니다.',
     '최상위 `secrets:` 에 이름과 `file:` 을 적고, 서비스 아래 `secrets:` 에 그 이름을 적으면 컨테이너의 `/run/secrets/이름` 에 놓입니다. `environment` 에서는 `DB_PASSWORD` 줄을 지우세요. 반영은 `up -d` 로 합니다.',
     "cd /tmp/work/q5\ndocker inspect -f '{{.Config.Env}}' $(docker compose ps -q app)    # 비밀번호가 보인다\ncat > compose.yaml <<'EOF'\nservices:\n  app:\n    image: alpine:3.19\n    init: true\n    environment:\n      DB_HOST: db.internal\n    secrets:\n      - db_password\n    command: [\"sleep\", \"3600\"]\nsecrets:\n  db_password:\n    file: ./db_password.txt\nEOF\n"
     "docker compose up -d\ndocker compose exec app cat /run/secrets/db_password; echo\ndocker inspect -f '{{.Config.Env}}' $(docker compose ps -q app)\n\n"
     "# secrets 파일은 컨테이너 안에 파일로만 보이고 inspect 의 Env 에는 남지 않는다. 앱은 DB_PASSWORD_FILE=/run/secrets/db_password 처럼 파일 경로를 받게 만든다.\n"
     "# .env 와 db_password.txt 는 저장소에 올리지 않는다(.gitignore)",
     S5,
     [chk('app 이 실행 중이고 환경 변수에 DB_PASSWORD 가 없다',
          'id=' + cid('/tmp/work/q5', 'app') + '; [ -n "$id" ] && [ "$(docker inspect -f "{{.State.Running}}" $id)" = true ] && ! docker inspect -f "{{range .Config.Env}}{{println .}}{{end}}" $id | grep -q "^DB_PASSWORD="'),
      chk('/run/secrets/db_password 에 비밀번호가 들어 있다',
          'id=' + cid('/tmp/work/q5', 'app') + '; [ "$(docker exec $id cat /run/secrets/db_password 2>/dev/null)" = "$(cat /tmp/work/q5/db_password.txt)" ]'),
      chk('compose 가 app 서비스의 secrets 로 해석하고 DB_HOST 는 그대로다',
          'cd /tmp/work/q5 && docker compose config --format json 2>/dev/null | tr -d " \\n" | grep -q "\\"secrets\\":\\[{\\"source\\":\\"db_password\\"" && id=' + cid('/tmp/work/q5', 'app') + ' && [ "$(docker exec $id printenv DB_HOST)" = db.internal ]')])

# 6
b.nt('수상한 프로세스가 도는 서비스 찾아 멈추기',
     '`/tmp/work/q6` 스택에는 `api`, `worker`, `cache` 세 서비스가 있습니다. 모니터링에 이름이 수상한 프로세스(`kworker-xmr`)가 잡혔는데 어느 컨테이너인지 모릅니다.\n\n'
     '1. 그 프로세스가 도는 **서비스 이름**을 `/tmp/rogue.txt` 에 쓰세요.\n'
     '2. 조사할 수 있게 **그 서비스만 멈추세요**(컨테이너는 지우지 않습니다). 나머지 두 서비스는 그대로 돌아야 합니다.',
     '컨테이너마다 `exec ps` 를 해도 되지만, 스택 전체의 프로세스를 서비스별로 한 번에 보여 주는 compose 하위 명령이 있습니다. 멈추기만 하는 명령과 지우는 명령을 구분하세요.',
     "cd /tmp/work/q6\ndocker compose top\n"
     "for s in api worker cache; do docker compose top $s | grep -q kworker-xmr && echo $s; done > /tmp/rogue.txt\ncat /tmp/rogue.txt\n"
     "docker compose stop $(cat /tmp/rogue.txt)\ndocker compose ps -a\n\n"
     "# stop 은 컨테이너를 남겨 두므로 docker diff·docker cp·logs 로 조사할 수 있다. down 이나 rm 은 증거를 지운다",
     S6,
     [chk('수상한 프로세스가 돌던 서비스를 찾았다', '[ "$(tr -d "[:space:]" < /tmp/rogue.txt)" = "$(cat /tmp/work/.bad6)" ]'),
      chk('그 서비스의 컨테이너는 남아 있고 멈춰 있다',
          'id=$(grep "^$(cat /tmp/work/.bad6) " /tmp/work/.ids6 | cut -d" " -f2); [ "$(docker inspect -f "{{.State.Running}}" $id 2>/dev/null)" = false ]'),
      chk('나머지 두 서비스는 처음 그대로 돈다',
          'n=0; while read s id; do [ "$s" = "$(cat /tmp/work/.bad6)" ] && continue; [ "$(cd /tmp/work/q6 && docker compose ps -q $s)" = "$id" ] && [ "$(docker inspect -f "{{.State.Running}}" $id)" = true ] && n=$((n+1)); done < /tmp/work/.ids6; [ $n = 2 ]')])

b.choice('up -d 를 다시 하면 컨테이너가 새로 만들어지는 변경',
         '떠 있는 Compose 스택에서 아래 중 하나를 바꾼 뒤 `docker compose up -d` 를 다시 했습니다. 해당 서비스의 컨테이너가 **새로 만들어지는** 것은 무엇인가요?',
         'compose 는 compose.yaml 을 풀어 만든 서비스 설정을 지금 컨테이너에 기록된 설정과 비교합니다. 바인드한 파일의 내용은 그 설정에 들어 있지 않습니다.',
         ['`compose.yaml` 의 그 서비스 `environment` 값', '바인드 마운트한 설정 파일의 내용', '`.env` 에 있지만 `compose.yaml` 어디에서도 쓰지 않는 변수', '컨테이너 안에서 `apk add` 로 설치한 패키지'], 0,
         '서비스 설정(이미지·환경 변수·포트·볼륨 정의 등)이 달라지면 up -d 가 그 서비스만 다시 만듭니다. 바인드한 파일의 내용은 설정이 아니라서 바뀌어도 그대로이고, 반영하려면 restart 가 필요합니다. 쓰이지 않는 .env 변수는 설정에 영향이 없고, 컨테이너 안에서 설치한 패키지는 compose 가 알지 못합니다(다시 만들면 오히려 사라집니다).')

b.fill('compose secrets 가 놓이는 곳',
       'Compose 에서 서비스에 `secrets: [db_password]` 를 주면 컨테이너 안 어느 경로에 파일이 생기는지 빈칸을 고르세요.',
       '도커 시크릿의 기본 경로이고, 부팅할 때마다 비워지는 런타임 파일 폴더(`/run`) 아래에 있습니다.',
       'cat {0}/db_password',
       ['/run/secrets', '/etc/secrets', '/var/lib/docker/secrets', '/secrets'], [0],
       'Compose 는 secrets 를 컨테이너의 `/run/secrets/이름` 에 읽기 전용 파일로 놓습니다. 서비스 쪽에 `target:` 을 주면 이름이나 경로를 바꿀 수 있습니다. 환경 변수와 달리 `docker inspect` 의 Env 에 값이 남지 않습니다.')

if __name__ == '__main__':
    preview(b)
