import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1127: 도커 단원 35(Compose와 운영) 실습 5 — 1120 뒤에 둔다. 실습 4개(퀴즈 없음).
# 근거: 2026-12-15 Jiho "작업 계속 진행하자" / "병렬로 에이전트 돌려서 작업량을 늘려줘". 단원 35 는 실습 27.4%.
# 비교한 세트: 단원 35 전부(206·253·148·240·175·245 퀴즈, 237·552·745·1056·1106·1120 실습), 531(시작 실패), 488·1055(docker run --network container:),
#   1102(extra_hosts·tmpfs), 532(비루트·읽기 전용). 겹침 grep: post_start·pre_stop·shm_size·up --wait·restart: true·depends_on·healthcheck·
#   service_healthy·공유 메모리 를 new_sets·migrations·02_content_snapshot 에서 찾았다. healthcheck·depends_on 조건(552·175·245)은
#   compose.yaml 쪽 대기만 다룬다. 겹치지 않게: 볼륨 권한을 맞추는 post_start 훅(root 로 chown), 배포 스크립트가 healthy 를 기다리게 하기(up --wait),
#   /dev/shm 크기(shm_size), DB 를 Compose 로 재시작할 때 의존 서비스도 따라 재시작(depends_on 의 restart: true)만 다룬다.
# 샌드박스 docker(dind, docker 29.10, Compose v5.8). 이미지는 alpine:3.19 만 쓴다. 값은 실행마다 무작위이고 정답은 /tmp/work/.* 에 남긴다.
# dt-b 에서 확인(2026-12-15): post_start 의 user: root 가 user 1000 서비스의 볼륨을 chown 한다. 기본 /dev/shm 은 64MB, shm_size: 256m 이면 268435456.
#   restart: true 는 `docker compose restart db` 때 app 도 다시 시작하고, `docker kill` 로 db 를 죽였을 때는 app 을 건드리지 않는다.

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

# 1: user 1000 으로 도는 앱이 새 볼륨(root 소유)에 못 쓴다
S1 = setup(r'''mkdir -p q1 && cd q1
cat > compose.yaml <<'EOF'
services:
  uploader:
    image: alpine:3.19
    init: true
    user: "1000:1000"
    volumes:
      - uploads:/data
    command: ["sh", "-c", "i=0; until touch /data/.probe 2>/dev/null; do i=$$((i+1)); if [ $$i -ge 16 ]; then echo \"FATAL: /data is not writable by uid $$(id -u)\"; exit 1; fi; sleep 0.5; done; echo uploader ready; sleep 3600"]
volumes:
  uploads:
EOF
docker compose up -d >/dev/null 2>&1
''')
# 2: 배포 스크립트가 DB 가 준비되기 전에 마이그레이션을 돌린다
S2 = setup(r'''w=$(( $(od -An -N1 -tu1 /dev/urandom) % 3 + 2 ))
echo $w > /tmp/work/.w2
mkdir -p q2 && cd q2
cat > compose.yaml <<EOF
services:
  db:
    image: alpine:3.19
    init: true
    volumes:
      - dbdata:/var/lib/db
    command: ["sh", "-c", "rm -f /var/lib/db/ready; echo warming up; sleep $w; touch /var/lib/db/ready; echo db ready; sleep 3600"]
    healthcheck:
      test: ["CMD", "test", "-f", "/var/lib/db/ready"]
      interval: 1s
      retries: 30
  migrate:
    image: alpine:3.19
    volumes:
      - dbdata:/var/lib/db
    profiles: ["tools"]
    command: ["sh", "-c", "test -f /var/lib/db/ready || { echo 'migrate: database is not ready'; exit 1; }; echo \"migrated \$\$(date +%s)\" >> /var/lib/db/migrations; echo migrate ok"]
volumes:
  dbdata:
EOF
cat > deploy.sh <<'EOF'
#!/bin/sh
set -e
cd /tmp/work/q2
docker compose up -d
docker compose run --rm migrate
echo "deploy ok"
EOF
chmod +x deploy.sh
''')
# 3: /dev/shm 에 큰 버퍼를 잡는 렌더러
S3 = setup(r'''n=$(( $(od -An -N1 -tu1 /dev/urandom) % 50 + 90 ))
mkdir -p q3 && cd q3
cat > compose.yaml <<EOF
services:
  renderer:
    image: alpine:3.19
    init: true
    command: ["sh", "-c", "dd if=/dev/zero of=/dev/shm/frames bs=1M count=$n 2>/dev/null || { echo 'FATAL: cannot allocate ${n}MB shared frame buffer in /dev/shm'; df -h /dev/shm; exit 1; }; echo renderer ready; sleep 3600"]
  web:
    image: alpine:3.19
    init: true
    command: ["sleep", "3600"]
EOF
docker compose up -d >/dev/null 2>&1 || true
''')
# 4: DB 를 재시작하면 app 이 옛 세션을 붙잡고 있다
S4 = setup(r'''mkdir -p q4 && cd q4
cat > compose.yaml <<'EOF'
services:
  db:
    image: alpine:3.19
    init: true
    volumes:
      - shared:/shared
    command: ["sh", "-c", "tr -dc a-z0-9 </dev/urandom | head -c 8 > /shared/session; echo db session $$(cat /shared/session); sleep 3600"]
  app:
    image: alpine:3.19
    init: true
    volumes:
      - shared:/shared
    depends_on:
      db:
        condition: service_started
    command: ["sh", "-c", "sleep 0.5; s=$$(cat /shared/session); echo $$s > /shared/app_session; echo connected to db session $$s; while :; do [ \"$$(cat /shared/session)\" = \"$$s\" ] || echo 'lost connection to db (session gone), not reconnecting'; sleep 2; done"]
volumes:
  shared:
EOF
docker compose up -d >/dev/null 2>&1
sleep 1
docker inspect -f '{{json .Config.Cmd}}' $(docker compose ps -q app) | md5sum > /tmp/work/.cmd4
''')

b = SetBuilder(1127, 'Compose 운영 실습 5: 볼륨 권한 맞추는 시작 훅, 준비될 때까지 기다리는 배포, /dev/shm 크기, DB 재시작에 따라 움직이는 앱',
               'Compose 로 배포·재시작할 때 순서와 환경 때문에 생기는 문제를 다룹니다. 비루트 서비스가 쓸 새 볼륨의 권한을 시작 훅으로 맞추고, '
               '배포 스크립트가 DB 가 healthy 가 될 때까지 기다리게 하고, 작은 /dev/shm 때문에 죽는 서비스의 공유 메모리를 늘리고, DB 를 재시작하면 앱도 따라 재시작되게 합니다.',
               'docker', '도커', 35, 0, '🧰',
               [{"title": "Compose file: services (post_start, shm_size, depends_on)", "url": "https://docs.docker.com/reference/compose-file/services/"},
                {"title": "Compose lifecycle hooks", "url": "https://docs.docker.com/compose/how-tos/lifecycle/"},
                {"title": "docker compose up (--wait)", "url": "https://docs.docker.com/reference/cli/docker/compose/up/"}], 1127)
b.use_case = '새 서버에서 비루트 서비스가 볼륨에 못 쓰거나, 배포 스크립트가 DB 준비 전에 마이그레이션을 돌리거나, DB 재시작 뒤 앱이 끊긴 채 남는 문제를 Compose 설정으로 막을 수 있어요.'

b.nt('새 볼륨에 쓰지 못하는 비루트 업로더',
     '`/tmp/work/q1` 의 `uploader` 는 보안 정책 때문에 uid 1000 으로 돕니다. 그런데 새로 만든 볼륨 `/data` 는 root 소유라 몇 초 뒤 쓰기 실패로 끝납니다. '
     '서비스는 **계속 uid 1000 으로 돌게 두고**, 컨테이너가 **시작될 때마다 Compose 가 root 로 `/data` 의 주인을 1000 으로 바꿔 주도록** compose.yaml 을 고쳐 다시 올려 두세요. '
     '볼륨을 새로 만드는 다른 서버에서도 손대지 않고 떠야 합니다.',
     '`docker compose logs uploader` 와 `docker compose run --rm --no-deps uploader ls -ld /data` 로 상황을 봅니다. 서비스의 `post_start:` 훅은 컨테이너가 시작된 직후 그 안에서 명령을 돌리고, '
     '훅마다 `user:` 를 따로 줄 수 있습니다. 서비스 자체의 `user:` 는 바꾸지 않습니다.',
     "cd /tmp/work/q1\ndocker compose logs uploader\n"
     "cat >> compose.yaml.hook <<'EOF'\n"
     "    post_start:\n"
     "      - command: chown -R 1000:1000 /data\n"
     "        user: root\n"
     "EOF\n"
     "sed -i '/^      - uploads:\\/data/r compose.yaml.hook' compose.yaml && rm compose.yaml.hook\n"
     "docker compose up -d\nsleep 2; docker compose logs uploader | tail -1   # uploader ready\n"
     "docker compose exec uploader sh -c 'id -u; ls -ld /data'\n\n"
     "# 이미지가 만든 폴더가 아니면 새 이름 있는 볼륨은 root 소유로 생긴다. 서비스를 root 로 돌려 버리는 대신 권한 맞추기만 root 로 한다\n"
     "# 훅은 앱과 거의 같은 때에 돈다. 그래서 이 앱처럼 쓸 수 있을 때까지 잠깐 기다리는 앱에 맞다(바로 쓰고 끝나는 앱이면 이미지 단계에서 권한을 맞춘다)",
     S1,
     [chk('uploader 는 uid 1000 으로 떠 있고 /data 에 쓸 수 있다(앱 명령은 그대로)',
          f'[ {insp("/tmp/work/q1", "uploader", "{{.Config.User}}")} = "1000:1000" ] && [ {insp("/tmp/work/q1", "uploader", "{{.State.Running}}")} = true ] && '
          '[ "$(cd /tmp/work/q1 && docker compose exec uploader id -u 2>/dev/null | tr -d "\\r")" = 1000 ] && '
          '(cd /tmp/work/q1 && docker compose exec uploader touch /data/.chk >/dev/null 2>&1) && grep -q "until touch /data/.probe" /tmp/work/q1/compose.yaml'),
      chk('새 볼륨으로 처음 띄워도 몇 초 안에 쓸 수 있게 된다',
          'cd /tmp/work/q1 || exit 1; p=chk$(od -An -N4 -tu4 /dev/urandom | tr -d " "); docker compose -p $p up -d >/dev/null 2>&1; ok=1; i=0; '
          'while [ $i -lt 12 ]; do if docker compose -p $p logs uploader 2>/dev/null | grep -q "uploader ready"; then ok=0; break; fi; i=$((i+1)); sleep 0.5; done; '
          'docker compose -p $p down -v >/dev/null 2>&1; exit $ok')])

b.nt('DB 가 준비되기 전에 마이그레이션을 돌리는 배포 스크립트',
     '`/tmp/work/q2/deploy.sh` 를 돌리면 `migrate: database is not ready` 로 실패합니다. `db` 는 healthcheck 를 갖고 있고 뜨는 데 몇 초 걸립니다. '
     '**고정된 `sleep` 을 넣지 말고**, 스크립트가 db 가 healthy 가 될 때까지 기다린 뒤 마이그레이션을 돌리게 고치세요. '
     '처음부터(`docker compose down -v` 뒤) 돌려도 `deploy ok` 로 끝나야 합니다. db 설정은 바꾸지 않습니다.',
     '`docker compose ps` 의 STATUS 에 `(health: starting)` 이 보이는 동안은 준비 전입니다. `docker compose up -d` 는 컨테이너를 시작만 하고 바로 돌아옵니다. '
     '`docker compose up --help` 에서 서비스가 running/healthy 가 될 때까지 기다리는 옵션을 찾아보세요.',
     "cd /tmp/work/q2\n./deploy.sh; docker compose ps\n"
     "sed -i 's/^docker compose up -d$/docker compose up -d --wait --wait-timeout 60/' deploy.sh\n"
     "docker compose down -v\n./deploy.sh   # ... deploy ok\n\n"
     "# --wait 는 healthcheck 가 있는 서비스가 healthy 가 될 때까지 기다리고, --wait-timeout 안에 안 되면 실패 코드로 끝난다(set -e 와 잘 맞는다)\n"
     "# sleep 10 은 빠를 땐 시간을 버리고 느릴 땐 그래도 실패한다\n"
     "# migrate 에 depends_on: db: condition: service_healthy 를 주는 것도 방법이다. 이 경우 compose.yaml 쪽에서 기다린다",
     S2,
     [chk('처음부터 돌린 deploy.sh 가 deploy ok 로 끝나고 마이그레이션이 남는다',
          'cd /tmp/work/q2 || exit 1; docker compose down -v >/dev/null 2>&1; out=$(sh ./deploy.sh 2>&1) || exit 1; echo "$out" | grep -q "deploy ok" && '
          'docker compose exec db grep -q migrated /var/lib/db/migrations'),
      chk('고정 sleep 없이 고쳤고 db 설정과 migrate 의 준비 확인은 그대로다',
          '! grep -q "sleep" /tmp/work/q2/deploy.sh && grep -q "sleep $(cat /tmp/work/.w2);" /tmp/work/q2/compose.yaml && grep -q "interval: 1s" /tmp/work/q2/compose.yaml && '
          'grep -q "test -f /var/lib/db/ready ||" /tmp/work/q2/compose.yaml')])

b.nt('/dev/shm 이 모자라 시작하자마자 죽는 렌더러',
     '`/tmp/work/q3` 의 `renderer` 가 뜨자마자 끝납니다. 로그를 보고 원인을 찾아, **renderer 의 공유 메모리(`/dev/shm`) 크기를 256MB** 로 늘려 계속 떠 있게 하세요. '
     '`web` 은 건드리지 않습니다.',
     '`docker compose logs renderer` 에 이유가 있습니다. 컨테이너의 `/dev/shm` 은 따로 정하지 않으면 64MB 이고, 서비스의 `shm_size:` 로 바꿉니다. '
     '컨테이너 안에서 `df -h /dev/shm` 으로 확인합니다.',
     "cd /tmp/work/q3\ndocker compose logs renderer\n"
     "sed -i '/^  renderer:/a\\    shm_size: 256m' compose.yaml\n"
     "docker compose up -d\nsleep 1; docker compose exec renderer df -h /dev/shm\n\n"
     "# 헤드리스 브라우저(Chrome), PostgreSQL 병렬 쿼리, 일부 ML 데이터 로더가 /dev/shm 을 크게 쓴다. 64MB 기본값에서 'No space left on device' 나 알 수 없는 충돌로 죽는다\n"
     "# /dev/shm 은 메모리 위의 tmpfs 라 여기 쓴 만큼 메모리를 쓴다. 메모리 한도와 함께 잡는다",
     S3,
     [chk('renderer 의 /dev/shm 이 256MB 다',
          f'[ {insp("/tmp/work/q3", "renderer", "{{.HostConfig.ShmSize}}")} = 268435456 ] && '
          '[ "$(cd /tmp/work/q3 && docker compose exec renderer df -m /dev/shm 2>/dev/null | awk \'NR==2{print $2}\')" = 256 ]'),
      chk('renderer 가 떠 있고 web 은 기본값 그대로다',
          f'[ {insp("/tmp/work/q3", "renderer", "{{.State.Running}}")} = true ] && [ {insp("/tmp/work/q3", "web", "{{.HostConfig.ShmSize}}")} = 67108864 ]')])

b.nt('DB 를 재시작하면 끊긴 채 남는 앱',
     '`/tmp/work/q4` 의 `app` 은 시작할 때 한 번만 db 에 연결하고 다시 붙지 않습니다. 그래서 `docker compose restart db` 를 하면 app 로그에 `lost connection to db` 가 계속 찍힙니다. '
     '앱 코드(`command`)는 고칠 수 없으니, **Compose 로 db 를 재시작하면 app 도 따라 재시작되도록** compose.yaml 을 고쳐 다시 올려 두세요.',
     '`docker compose logs app` 으로 증상을 봅니다. 서비스 사이의 관계는 app 의 `depends_on:` 아래 `db:` 에 적혀 있습니다. 긴 문법의 depends_on 에는 `condition` 말고도 '
     '의존 대상이 Compose 로 재시작될 때의 동작을 정하는 키가 있습니다(Compose file 문서의 depends_on).',
     "cd /tmp/work/q4\ndocker compose restart db; sleep 3; docker compose logs app | tail -2\n"
     "sed -i 's/^        condition: service_started$/        condition: service_started\\n        restart: true/' compose.yaml\n"
     "docker compose up -d\ndocker compose restart db; sleep 2\n"
     "docker compose exec app sh -c 'cat /shared/session /shared/app_session'   # 두 값이 같다\n\n"
     "# restart: true 는 docker compose restart·up 처럼 Compose 가 db 를 다시 시작할 때만 app 도 다시 시작한다. docker kill 처럼 Compose 밖에서 db 가 죽은 경우는 따라가지 않는다\n"
     "# 근본 해결은 앱이 연결이 끊기면 다시 붙는 것이다. 이 설정은 그 전까지 운영 절차를 덜 틀리게 하는 안전장치다",
     S4,
     [chk('db 를 Compose 로 재시작하면 app 이 새 세션으로 다시 붙는다',
          'cd /tmp/work/q4 || exit 1; docker compose restart db >/dev/null 2>&1; i=0; while [ $i -lt 16 ]; do '
          'a=$(docker compose exec app cat /shared/app_session 2>/dev/null | tr -d "\\r"); s=$(docker compose exec app cat /shared/session 2>/dev/null | tr -d "\\r"); '
          '[ -n "$s" ] && [ "$a" = "$s" ] && exit 0; i=$((i+1)); sleep 0.5; done; exit 1'),
      chk('app 이 db 의 재시작을 따라가도록 적혀 있고 command 는 그대로다',
          'cd /tmp/work/q4 && docker compose config app 2>/dev/null | awk \'/^  [a-z]/{a=($1=="app:")} a && $0=="        restart: true"{f=1} END{exit !f}\' && '
          f'[ "$(docker inspect -f \'{{{{json .Config.Cmd}}}}\' {cid("/tmp/work/q4", "app")} 2>/dev/null | md5sum)" = "$(cat /tmp/work/.cmd4)" ]')])

if __name__ == '__main__':
    preview(b)
