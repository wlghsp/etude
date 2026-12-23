import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1419: 도커 단원 35(Compose와 운영) 실습 — 퀴즈 175(compose 읽기: 변수·프로젝트 이름 등) 자리에 둔다(최종 순서는 리드가 정한다). 실습 5개(퀴즈 없음).
# 근거: 2026-12-22 공개 분야 실습 빈틈 채우기(/tmp/fill/brief.md).
# 비교한 세트: 단원 35 전부(206·253·148·240·175·245 퀴즈, 237·552·745·1056·1106·1120·1127·1254·1275 실습), 단원 10 의 490·755, 단원 26 의 531,
#   1146(옛 이미지로 도는 docker run 워커 바꾸기), 551(볼륨 백업).
#   겹치지 않게 고른 것:
#   - 1번: 745 Q8 은 폴더 이름이 같은 두 스택이 서로 덮어쓰는 문제다. 여기는 폴더 이름을 바꾸자 프로젝트 이름이 바뀌어 빈 새 볼륨으로 뜬 DB 를
#     옛 볼륨(shop_dbdata)에 다시 잇는 일이다(name:/external, 데이터 복사 없이).
#     755:2(미리 만든 shop-data 볼륨이 프로젝트 이름 접두사 때문에 안 붙는 문제)와 다른 점: 원인이 폴더 이름에서 온 프로젝트 이름의 변경이고,
#     그때 잘못 생긴 빈 볼륨(shop-v2_dbdata)을 원래 볼륨은 남긴 채 정리하는 것까지 한다.
#   - 2번: 552 는 한 스택 안의 frontend/backend 분리, 1106 은 별칭이다. 여기는 다른 프로젝트의 네트워크를 external 로 가져와 이름으로 닿기다.
#     dind 에서 확인(2026-12-22): 맨 아래 networks: 에 선언만 하고 서비스에 넣지 않은 채 docker network connect 로 손으로 붙이면 응답은 오지만,
#     Compose 는 쓰지 않는 네트워크를 config 출력에서 빼므로 두 번째 체크(config 의 external 네트워크)에서 실패한다. 그래서 services.report.networks 검사는 따로 넣지 않았다.
#   - 3번: 531 Q3·755 는 정의 안 된 변수·숫자로 읽히는 값이다. 여기는 비밀번호 안의 $ 가 변수로 치환되어 잘리는 것($$ 이스케이프)이다.
#   - 4번: 1056 Q3 은 고친 compose.yaml 을 restart 로 반영하려다 안 되는 문제를 고친다. 여기는 아무것도 다시 만들지 않고 다음 up 에서 다시 만들어질 서비스만
#     가려내는 점검(--dry-run, config-hash 라벨)이다. .env 변경과 주석만 바꾼 미끼가 섞인다.
#   - 5번: 1146 Q4 는 docker run 워커를 새 이미지로 바꾼다. 여기는 compose 의 이미지 태그 변수로 배포 기록의 직전 버전으로 한 서비스만 되돌린다.
# 샌드박스 docker(dind, docker 29.10, Compose v5.8, busybox). 이미지는 alpine:3.19 와 그것으로 만든 shop/api 만 쓴다. 값은 실행마다 무작위이고
#   기대값은 /var/tmp/.lab1419/ 에 둔다(학습자가 root 라 읽을 수 있지만 위협 모델 안).
# dind 에서 확인(2026-12-22): Compose v5.8 은 environment 와 env_file 값 모두에서 $이름 을 치환하고("variable is not set" 경고, 빈 문자열) $$ 는 $ 하나가 된다.
#   YAML 따옴표는 치환을 막지 못한다. env_file 에서 작은따옴표로 감싼 값은 치환되지 않았다(이 방법도 채점 통과). config --hash '*' 는 컨테이너 라벨 com.docker.compose.config-hash 와 같은 값을 내고, environment 를 바꾸면 달라지며,
#   up -d --dry-run 은 그 서비스에 'Recreate' 를 찍는다. 이 Compose 는 stdin 이 터미널이 아니면 exec 의 TTY 를 저절로 끄므로 exec -T 문제는 만들지 않았다.
L = '/var/tmp/.lab1419'

def put(path, text):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"

PRE = ("docker rm -f -v $(docker ps -aq) >/dev/null 2>&1; docker network prune -f >/dev/null 2>&1; docker volume prune -af >/dev/null 2>&1; "
       "docker rmi -f $(docker images -q shop/api) >/dev/null 2>&1; "
       f"rm -rf /tmp/work /srv/shop /srv/shop-v2 /srv/pgstack /srv/report /srv/pay /srv/portal /srv/orders /tmp/drift.txt {L}; mkdir -p /tmp/work {L}; "
       "docker image inspect alpine:3.19 >/dev/null 2>&1 || docker pull -q alpine:3.19 >/dev/null 2>&1; true\n")

def setup(body):
    return PRE + put('/tmp/work/.s.sh', 'set -e\ncd /tmp/work\numask 022\nrnd() { od -An -N4 -tu4 /dev/urandom | tr -d " "; }\n' + body) + ' && sh /tmp/work/.s.sh; rc=$?; rm -f /tmp/work/.s.sh; exit $rc'

def cid(d, svc):
    return f'$(cd {d} && docker compose ps -q {svc} 2>/dev/null | head -1)'

# 1: 폴더 이름을 바꾸자 빈 볼륨으로 뜬 DB
S1 = setup(r'''n=$(( $(rnd) % 40 + 20 ))
mkdir -p /srv/shop && cd /srv/shop
cat > compose.yaml <<'EOF'
services:
  db:
    image: alpine:3.19
    init: true
    command: ["sh", "-c", "if [ -s /data/orders.db ]; then echo \"loaded $$(wc -l < /data/orders.db) orders\"; else echo 'empty data dir: initializing new database'; touch /data/orders.db; fi; exec sleep 36000"]
    volumes:
      - dbdata:/data
volumes:
  dbdata:
EOF
docker compose up -d >/dev/null 2>&1
docker compose exec -T db sh -c "for i in \$(seq 1 $n); do echo order-\$i-\$RANDOM; done > /data/orders.db"
docker compose down >/dev/null 2>&1
cd /srv && mv shop shop-v2 && cd shop-v2
docker compose up -d >/dev/null 2>&1
echo $n > /var/tmp/.lab1419/n1
''')

# 2: 다른 스택의 db 에 이름으로 닿기
S2 = setup(r'''tok=db-$(rnd)
mkdir -p /srv/pgstack /srv/report
cat > /srv/pgstack/compose.yaml <<EOF
services:
  db:
    image: alpine:3.19
    command: ["sh", "-c", "echo $tok > /tmp/hello; exec nc -lk -p 5432 -e cat /tmp/hello"]
EOF
cat > /srv/report/compose.yaml <<'EOF'
services:
  report:
    image: alpine:3.19
    command: ["sh", "-c", "while :; do echo \"$$(date +%T) $$(nc -w2 db 5432 </dev/null 2>&1 || echo 'cannot reach db:5432')\"; sleep 2; done"]
EOF
(cd /srv/pgstack && docker compose up -d >/dev/null 2>&1)
(cd /srv/report && docker compose up -d >/dev/null 2>&1)
echo $tok > /var/tmp/.lab1419/tok2
(cd /srv/pgstack && docker compose ps -q db) > /var/tmp/.lab1419/db2
sha256sum /srv/pgstack/compose.yaml | cut -d' ' -f1 > /var/tmp/.lab1419/sha2
''')

# 3: 비밀번호의 $ 가 변수로 치환된다
S3 = setup(r'''a=$(tr -dc A-Za-z0-9 </dev/urandom | head -c 5); bb=$(tr -dc A-Za-z </dev/urandom | head -c 1)$(tr -dc a-z0-9 </dev/urandom | head -c 4); c=$(tr -dc 0-9 </dev/urandom | head -c 3)
pw="$a\$$bb#$c"
mkdir -p /srv/pay/vault && cd /srv/pay
printf '%s\n' "$pw" > vault/db_password
printf '%s\n' "$pw" > /var/tmp/.lab1419/pw3
cat > compose.yaml <<EOF
services:
  api:
    image: alpine:3.19
    init: true
    command: ["sh", "-c", "echo api started; exec sleep 36000"]
    environment:
      DB_HOST: paydb.internal
      # vault/db_password 의 값을 그대로 옮겨 적었다
      DB_PASSWORD: "$pw"
EOF
docker compose up -d >/dev/null 2>&1
''')

# 4: 다음 up 에서 다시 만들어질 서비스 가려내기
S4 = setup(r'''mkdir -p /srv/portal && cd /srv/portal
printf 'WORKER_THREADS=4\nCACHE_MB=64\n' > .env
cat > compose.yaml <<'EOF'
services:
  web:
    image: alpine:3.19
    init: true
    command: ["sleep", "36000"]
    labels:
      team: portal
  api:
    image: alpine:3.19
    init: true
    command: ["sleep", "36000"]
    environment:
      LOG_LEVEL: info
  worker:
    image: alpine:3.19
    init: true
    command: ["sleep", "36000"]
    environment:
      THREADS: ${WORKER_THREADS}
  cache:
    image: alpine:3.19
    init: true
    command: ["sleep", "36000"]
    environment:
      CACHE_MB: ${CACHE_MB}
EOF
docker compose up -d >/dev/null 2>&1
docker compose ps -q | sort > /var/tmp/.lab1419/ids4
for c in $(cat /var/tmp/.lab1419/ids4); do docker inspect -f '{{.State.StartedAt}}' $c; done > /var/tmp/.lab1419/st4
# 누군가 손댄 흔적: 실제로 바뀌는 것 2~3개와 주석만 바꾼 미끼
ch=$(printf 'web\napi\nworker\ncache\n' | shuf | head -$(( $(rnd) % 2 + 2 )))
for s in $ch; do case $s in
  web) sed -i 's/team: portal/team: portal-fe/' compose.yaml ;;
  api) sed -i 's/LOG_LEVEL: info/LOG_LEVEL: debug/' compose.yaml ;;
  worker) sed -i 's/WORKER_THREADS=4/WORKER_THREADS=8/' .env ;;
  cache) sed -i 's/CACHE_MB: ${CACHE_MB}/CACHE_MB: "256"/' compose.yaml ;;
esac; done
for s in web api worker cache; do echo "$ch" | grep -qx $s && continue; sed -i "s/^  $s:\$/  $s:\n    # 2026-12-21 점검함/" compose.yaml; break; done
docker compose config --hash '*' 2>/dev/null | while read s h; do
  [ "$h" = "$(docker inspect -f '{{index .Config.Labels "com.docker.compose.config-hash"}}' $(docker compose ps -q $s))" ] || echo $s
done | sort > /var/tmp/.lab1419/drift4
[ -s /var/tmp/.lab1419/drift4 ]
''')

# 5: 새 버전이 죽어 직전 버전으로 되돌리기
S5 = setup(r'''mkdir -p img && cd img
for v in 2.3.0 2.3.1 2.4.0; do
  if [ $v = 2.4.0 ]; then cmd='echo "api $(cat /VERSION) starting"; echo "panic: required config key payments.v2.endpoint is missing" >&2; exit 2'
  else cmd='echo "api $(cat /VERSION) listening on :8080"; exec sleep 36000'; fi
  printf 'FROM alpine:3.19\nRUN echo %s > /VERSION\nCMD ["sh", "-c", %s]\n' "$v" "$(printf '%s' "$cmd" | sed 's/\\/\\\\/g; s/"/\\"/g; s/^/"/; s/$/"/')" > Dockerfile
  docker build -q -t shop/api:$v . >/dev/null
done
cd /tmp/work && rm -rf img
if [ $(( $(rnd) % 2 )) = 0 ]; then hist="2.3.0 2.3.1 2.4.0"; prev=2.3.1; else hist="2.3.1 2.3.0 2.4.0"; prev=2.3.0; fi
mkdir -p /srv/orders && cd /srv/orders
d=10; : > deploy.log
for v in $hist; do
  note="release"; [ $v = 2.3.0 ] && [ $prev = 2.3.0 ] && note="rollback: 2.3.1 broke refunds"
  echo "2026-12-$d 14:0$((d % 7)) deployed shop/api:$v by ops ($note)" >> deploy.log; d=$((d+3))
done
echo 'API_TAG=2.4.0' > .env
cat > compose.yaml <<'EOF'
services:
  api:
    image: shop/api:${API_TAG}
    restart: unless-stopped
  worker:
    image: alpine:3.19
    init: true
    command: ["sh", "-c", "echo worker up; exec sleep 36000"]
  cache:
    image: alpine:3.19
    init: true
    command: ["sh", "-c", "echo cache up; exec sleep 36000"]
EOF
docker compose up -d >/dev/null 2>&1
echo $prev > /var/tmp/.lab1419/prev5
docker image inspect -f '{{.Id}}' shop/api:$prev > /var/tmp/.lab1419/img5
for s in worker cache; do docker compose ps -q $s; done > /var/tmp/.lab1419/ids5
''')

b = SetBuilder(1419, 'Compose 현장 작업: 폴더를 옮겨 잃은 볼륨, 다른 스택 네트워크, 비밀번호의 $, 반영 안 된 변경 찾기, 직전 버전으로 되돌리기',
               'Compose 로 서버를 운영하다 실제로 자주 마주치는 일을 진짜 Compose 로 합니다. 배포 폴더 이름을 바꿨더니 빈 데이터로 뜬 DB 를 옛 볼륨에 다시 잇고, '
               '다른 프로젝트의 DB 에 외부 네트워크로 이름으로 닿게 하고, 비밀번호 속 $ 가 변수로 사라지는 것을 고치고, 다음 up 에서 다시 만들어질 서비스만 미리 가려내고, '
               '배포 기록을 읽어 새 버전이 죽은 서비스 하나만 직전 버전으로 되돌립니다.',
               'docker', '도커', 35, 185, '🧰',
               [{"title": "Compose 프로젝트 이름", "url": "https://docs.docker.com/compose/how-tos/project-name/"},
                {"title": "Compose 볼륨 (name, external)", "url": "https://docs.docker.com/reference/compose-file/volumes/"},
                {"title": "Compose 네트워크 (external)", "url": "https://docs.docker.com/reference/compose-file/networks/"},
                {"title": "Compose 변수 치환과 $$", "url": "https://docs.docker.com/reference/compose-file/interpolation/"},
                {"title": "docker compose up (--dry-run)", "url": "https://docs.docker.com/reference/cli/docker/compose/up/"}], 1419)
b.use_case = '배포 폴더를 옮기거나, 스택끼리 이어 붙이거나, 운영 서버의 compose 파일이 손대진 채 남아 있거나, 새 버전을 급히 되돌릴 때 그대로 쓰는 작업이에요.'

# 1
b.nt('폴더 이름을 바꿨더니 빈 데이터로 뜬 DB 를 옛 볼륨에 다시 잇기',
     '배포 폴더 `/srv/shop` 을 `/srv/shop-v2` 로 이름만 바꾸고 그 안에서 `docker compose up -d` 를 했더니, `db` 의 로그에 `empty data dir` 이 찍히고 주문 데이터가 사라진 것처럼 보입니다. '
     '데이터는 지워지지 않았습니다.\n\n'
     '1. `/srv/shop-v2` 에서 `-p` 같은 옵션 없이 `docker compose ...` 를 써도 `db` 가 **원래 쓰던 볼륨**을 쓰도록 `compose.yaml` 을 고치고, `db` 를 다시 올리세요. '
     '데이터를 다른 볼륨으로 복사하지 않습니다.\n'
     '2. 이번에 실수로 새로 생긴 빈 볼륨은 지우세요. 원래 볼륨은 지우면 안 됩니다.',
     'Compose 가 만드는 볼륨 이름은 `프로젝트이름_볼륨키` 이고, 프로젝트 이름은 따로 정하지 않으면 폴더 이름입니다. `docker volume ls` 로 두 볼륨을 보세요. '
     '파일 안에서 프로젝트 이름을 정하는 방법과, 볼륨에 실제 이름을 지정하는 방법(`name:`, `external:`) 중 하나를 쓰면 됩니다. 쓰고 있는 볼륨은 지울 수 없습니다.',
     "cd /srv/shop-v2\ndocker volume ls\ndocker compose logs db\n"
     "docker compose down\n"
     "sed -i 's/^  dbdata:$/  dbdata:\\n    name: shop_dbdata\\n    external: true/' compose.yaml\ntail -4 compose.yaml\n"
     "docker compose up -d\ndocker compose logs db | tail -1\n"
     "docker volume rm shop-v2_dbdata\ndocker volume ls\n\n"
     "# 다른 방법: 맨 위에 name: shop 을 적어 프로젝트 이름을 고정해도 볼륨이 shop_dbdata 가 된다.\n"
     "# down 은 이름 있는 볼륨을 지우지 않으므로(down -v 가 아니면) 옛 볼륨은 그대로 남아 있었다",
     S1,
     [chk('이 폴더의 compose 설정이 원래 볼륨을 가리킨다',
          "[ \"$(cd /srv/shop-v2 && docker compose config 2>/dev/null | awk '/^volumes:/{v=1;next} /^[a-z]/{v=0} v && /^  [^ ]/{d=($1==\"dbdata:\")} v && d && $1==\"name:\"{print $2}')\" = shop_dbdata ]"),
      chk('옵션 없이 본 db 가 원래 볼륨의 데이터로 떠 있다',
          f"c={cid('/srv/shop-v2', 'db')}; [ -n \"$c\" ] && [ \"$(docker inspect -f '{{{{.State.Running}}}}' $c)\" = true ] && "
          "[ \"$(docker inspect -f '{{range .Mounts}}{{if eq .Destination \"/data\"}}{{.Name}}{{end}}{{end}}' $c)\" = shop_dbdata ] && "
          f"[ \"$(docker exec $c sh -c 'wc -l < /data/orders.db' | tr -d ' ')\" = \"$(cat {L}/n1)\" ]"),
      chk('새로 생긴 빈 볼륨은 지웠고 원래 볼륨은 남아 있다',
          "! docker volume inspect shop-v2_dbdata >/dev/null 2>&1 && docker volume inspect shop_dbdata >/dev/null 2>&1")])

# 2
b.nt('다른 Compose 스택의 db 에 이름으로 닿기',
     '`/srv/pgstack` 스택의 `db`(포트 5432)는 DB 팀이 운영하고, `/srv/report` 스택의 `report` 는 그 `db` 에 **이름 `db`** 로 접속해야 합니다. 두 스택은 따로 올려서 '
     '지금 `report` 의 로그에는 `cannot reach db:5432` 만 찍힙니다.\n\n'
     '`/srv/report/compose.yaml` 만 고쳐서, `report` 가 pgstack 이 만든 네트워크에 **외부 네트워크**로 붙어 `db` 의 응답을 받게 하세요. '
     '`/srv/pgstack` 의 파일과 `db` 컨테이너는 건드리지 않습니다(다시 만들지 않음). `docker network connect` 로 손으로 붙이면 다음 `up` 때 풀리니 파일에 적어야 합니다.',
     '`docker network ls` 로 pgstack 이 만든 네트워크 이름을 찾으세요. Compose 파일 맨 아래 `networks:` 에 `external: true` 와 실제 이름(`name:`)을 적고, '
     '서비스의 `networks:` 에 그 키를 넣습니다. 반영은 `/srv/report` 에서 `docker compose up -d`.',
     "docker network ls\ncd /srv/report\ndocker compose logs --tail 2 report\n"
     "cat > compose.yaml <<'EOF'\nservices:\n  report:\n    image: alpine:3.19\n"
     "    command: [\"sh\", \"-c\", \"while :; do echo \\\"$$(date +%T) $$(nc -w2 db 5432 </dev/null 2>&1 || echo 'cannot reach db:5432')\\\"; sleep 2; done\"]\n"
     "    networks:\n      - default\n      - pgnet\nnetworks:\n  pgnet:\n    external: true\n    name: pgstack_default\nEOF\n"
     "docker compose up -d\nsleep 3\ndocker compose logs --tail 2 report\n\n"
     "# external 네트워크는 이 프로젝트가 만들거나 지우지 않는다. 그래서 report 를 down 해도 pgstack 의 네트워크는 그대로다.\n"
     "# 운영에서는 DB 쪽 스택이 networks: 에 name: 을 정해 두면 폴더 이름과 상관없이 같은 이름을 쓸 수 있다",
     S2,
     [chk('pgstack 파일과 db 컨테이너가 그대로다',
          f"[ \"$(sha256sum /srv/pgstack/compose.yaml | cut -d' ' -f1)\" = \"$(cat {L}/sha2)\" ] && [ \"{cid('/srv/pgstack', 'db')}\" = \"$(cat {L}/db2)\" ]"),
      chk('report 설정에 pgstack 네트워크가 외부 네트워크로 적혀 있다',
          "cd /srv/report && docker compose config 2>/dev/null | awk '/^networks:/{v=1;next} /^[a-z]/{v=0} v && /^  [^ ]/{if(n!=\"\"&&e)print n; n=\"\";e=0} "
          "v && $1==\"name:\"{n=$2} v && $1==\"external:\" && $2==\"true\"{e=1} END{if(n!=\"\"&&e)print n}' | grep -qx pgstack_default"),
      chk('report 가 db 의 응답을 받는다',
          f"c={cid('/srv/report', 'report')}; [ -n \"$c\" ] || exit 1; i=0; while [ $i -lt 8 ]; do docker logs --tail 2 $c 2>&1 | grep -q \"$(cat {L}/tok2)\" && exit 0; sleep 1; i=$((i+1)); done; exit 1")])

# 3
b.nt('비밀번호 속 $ 가 변수로 사라지는 문제 고치기',
     '`/srv/pay` 의 `api` 는 DB 비밀번호를 환경 변수 `DB_PASSWORD` 로 받습니다. 금고에서 꺼낸 값(`/srv/pay/vault/db_password`)을 `compose.yaml` 에 그대로 옮겨 적었는데, '
     '`api` 가 DB 인증에 실패합니다. `docker compose up -d` 때 나오는 경고와 컨테이너 안의 실제 값을 비교해 보세요.\n\n'
     '`compose.yaml` 을 고쳐 `api` 컨테이너의 `DB_PASSWORD` 가 금고 파일의 값과 **글자 하나 다르지 않게** 들어가도록 다시 올리세요. 금고 파일은 고치지 않습니다.',
     'Compose 는 파일 안의 `$이름` 을 변수로 바꿔 넣습니다(따옴표 안이어도). 값으로 `$` 글자 자체를 넣으려면 Compose 의 이스케이프 방법을 쓰세요. '
     '확인은 `docker compose exec -T api printenv DB_PASSWORD`(`-T` 는 터미널을 붙이지 않고 실행) 와 `cat vault/db_password`.',
     "cd /srv/pay\ndocker compose up -d\ndocker compose exec -T api printenv DB_PASSWORD; cat vault/db_password\n"
     "sed -i '/DB_PASSWORD:/s/\\$/$$/g' compose.yaml\ngrep DB_PASSWORD compose.yaml\n"
     "docker compose up -d\n[ \"$(docker compose exec -T api printenv DB_PASSWORD)\" = \"$(cat vault/db_password)\" ] && echo same\n\n"
     "# $$ 는 Compose 가 $ 하나로 바꿔 넣는다. YAML 의 작은따옴표·큰따옴표는 치환을 막지 못한다.\n"
     "# env_file 도 따옴표 없는 값은 같은 규칙으로 치환된다(작은따옴표로 감싼 값은 그대로). 비밀번호는 secrets 로 파일째 넘기는 편이 안전하다",
     S3,
     [chk('api 의 DB_PASSWORD 가 금고 값과 같다',
          f"c={cid('/srv/pay', 'api')}; [ -n \"$c\" ] && [ \"$(docker inspect -f '{{{{.State.Running}}}}' $c)\" = true ] && "
          f"[ \"$(docker inspect -f '{{{{range .Config.Env}}}}{{{{println .}}}}{{{{end}}}}' $c | sed -n 's/^DB_PASSWORD=//p')\" = \"$(cat {L}/pw3)\" ]"),
      chk('금고 파일은 그대로다', f"cmp -s /srv/pay/vault/db_password {L}/pw3"),
      chk('DB_HOST 도 그대로 들어간다',
          f"c={cid('/srv/pay', 'api')}; docker inspect -f '{{{{range .Config.Env}}}}{{{{println .}}}}{{{{end}}}}' $c | grep -qx 'DB_HOST=paydb.internal'")])

# 4
b.nt('다음 up 에서 다시 만들어질 서비스만 미리 가려내기',
     '운영 서버 `/srv/portal` 의 스택(`web`, `api`, `worker`, `cache`)은 어제 올린 뒤로 누가 `compose.yaml` 이나 `.env` 를 손댄 것 같습니다. 바뀐 내용 중에는 실제 설정이 바뀐 것도 있고, '
     '컨테이너에는 아무 영향이 없는 것도 있습니다. 낮 시간이라 **아무 컨테이너도 다시 만들거나 재시작하면 안 됩니다.**\n\n'
     '지금 `docker compose up -d` 를 하면 **다시 만들어질 서비스 이름**을 한 줄에 하나씩 `/tmp/drift.txt` 에 쓰세요.',
     '`docker compose up --dry-run` 은 실제로 하지 않고 무엇을 할지만 보여 줍니다. 또는 Compose 가 컨테이너 라벨 `com.docker.compose.config-hash` 에 남긴 설정 해시를 '
     '`docker compose config --hash \'*\'` 가 내는 지금 파일의 해시와 비교해도 됩니다. 파일 diff 만 보면 `.env` 로 바뀐 값과 주석만 바꾼 줄을 잘못 판단하기 쉽습니다.',
     "cd /srv/portal\ndocker compose up -d --dry-run 2>&1 | grep Recreate\n"
     "docker compose config --hash '*' | while read s h; do\n"
     "  [ \"$h\" = \"$(docker inspect -f '{{index .Config.Labels \"com.docker.compose.config-hash\"}}' $(docker compose ps -q $s))\" ] || echo $s\n"
     "done > /tmp/drift.txt\ncat /tmp/drift.txt\n\n"
     "# 설정 해시는 변수를 채운 뒤의 서비스 설정으로 계산한다. 그래서 .env 만 바뀌어도 달라지고, 주석만 바꾼 것은 그대로다.\n"
     "# 반영할 때는 사람이 적은 시간에 docker compose up -d 로 이 서비스들만 다시 만들어진다",
     S4,
     [chk('다시 만들어질 서비스 목록이 맞다',
          f"[ \"$(grep . /tmp/drift.txt 2>/dev/null | tr -d ' \\r' | sort -u | tr '\\n' ' ')\" = \"$(tr '\\n' ' ' < {L}/drift4)\" ]"),
      chk('컨테이너를 다시 만들거나 재시작하지 않았다',
          f"[ \"$(cd /srv/portal && docker compose ps -q | sort)\" = \"$(cat {L}/ids4)\" ] && for c in $(cat {L}/ids4); do "
          "[ \"$(docker inspect -f '{{.State.Running}} {{.RestartCount}}' $c)\" = 'true 0' ] || exit 1; done && "
          f"[ \"$(for c in $(cat {L}/ids4); do docker inspect -f '{{{{.State.StartedAt}}}}' $c; done)\" = \"$(cat {L}/st4)\" ]")])

# 5
b.nt('새 버전이 죽은 서비스 하나만 직전 버전으로 되돌리기',
     '`/srv/orders` 스택의 `api` 를 방금 새 버전으로 올렸더니 시작하자마자 죽고 다시 뜨기를 반복합니다. 이미지 태그는 `.env` 의 `API_TAG` 로 정하고, 지금까지의 배포 기록은 '
     '`/srv/orders/deploy.log` 에 있습니다.\n\n'
     '`api` 를 **이번 배포 바로 전에 운영에 떠 있던 버전**으로 되돌리세요. 다음에 누가 이 폴더에서 `docker compose up -d` 를 해도 그 버전으로 떠야 하고, '
     '`worker` 와 `cache` 는 다시 만들지 않습니다. 버전 번호가 가장 큰 옛 버전이 직전 버전이라고 단정하지 말고 기록을 읽으세요.',
     '`docker compose logs api` 로 죽는 이유를, `deploy.log` 의 줄 순서로 직전 버전을 확인합니다. 태그는 `compose.yaml` 이 아니라 `.env` 에서 바꾸면 되고, '
     '반영은 서비스 이름을 붙인 `docker compose up -d`. 떠 있는 이미지는 `docker compose images` 로 봅니다.',
     "cd /srv/orders\ndocker compose ps -a\ndocker compose logs --tail 3 api\ncat deploy.log\n"
     "prev=$(tail -2 deploy.log | head -1 | grep -o 'shop/api:[0-9.]*' | cut -d: -f2); echo $prev\n"
     "sed -i \"s/^API_TAG=.*/API_TAG=$prev/\" .env\ndocker compose up -d api\nsleep 2\ndocker compose images\ndocker compose logs --tail 1 api\n\n"
     "# 직전에 떠 있던 버전은 기록의 마지막 바로 앞 줄이다. 핫픽스가 문제가 되어 이미 한 번 되돌린 적이 있으면 번호가 더 작은 버전일 수 있다.\n"
     "# 되돌린 사실은 deploy.log 에도 한 줄 남겨 두자",
     S5,
     [chk('api 가 직전 버전 이미지로 떠 있다',
          f"c={cid('/srv/orders', 'api')}; [ -n \"$c\" ] && [ \"$(docker inspect -f '{{{{.Image}}}}' $c)\" = \"$(cat {L}/img5)\" ] && "
          "sleep 2 && [ \"$(docker inspect -f '{{.State.Running}} {{.State.Restarting}}' $c)\" = 'true false' ]"),
      chk('이 폴더의 설정이 직전 버전을 가리킨다',
          f"cd /srv/orders && docker compose config --images 2>/dev/null | grep -qx \"shop/api:$(cat {L}/prev5)\""),
      chk('worker 와 cache 는 다시 만들지 않았다',
          f"[ \"$(for s in worker cache; do (cd /srv/orders && docker compose ps -q $s); done)\" = \"$(cat {L}/ids5)\" ]")])

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    4: '''cd /srv/portal

# 실제로는 아무것도 하지 않고 할 일만 보여 준다. Recreate 로 나온 것이 다시 만들어질 서비스다
docker compose up -d --dry-run

''' + EX + '''# 컨테이너 이름 portal-서비스-1 에서 서비스 이름만 적는다
echo api > /tmp/drift.txt
echo cache >> /tmp/drift.txt

# compose 는 변수를 채운 뒤의 서비스 설정을 컨테이너에 남겨 둔 것과 견준다. 그래서 .env 만 바뀌어도 다시 만들고, 주석만 바꾼 것은 그대로 둔다''',
    5: '''cd /srv/orders

# api 가 왜 죽는지 보고, 배포 기록을 읽는다
docker compose logs --tail 3 api
cat deploy.log

''' + EX + '''# 기록의 마지막 줄이 이번 배포, 그 바로 앞 줄이 직전 버전이다. .env 의 태그를 바꾸고 api 만 다시 올린다
sed -i 's/^API_TAG=.*/API_TAG=2.3.1/' .env
docker compose up -d api
sleep 2
docker compose ps

# 핫픽스가 문제가 되어 이미 한 번 되돌린 적이 있으면 직전 버전의 번호가 더 작을 수도 있다. 번호가 아니라 기록의 순서로 고른다.
# 되돌린 사실은 deploy.log 에도 한 줄 남겨 두자''',
})

if __name__ == '__main__':
    preview(b)
