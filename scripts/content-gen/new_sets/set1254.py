import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1254: 도커 단원 35(Compose와 운영) 실습 6 — 1127 뒤에 둔다. 실습 4개(퀴즈 없음).
# 근거: 2026-12-15 Jiho "작업 계속 진행하자" / "병렬로 에이전트 돌려서 작업량을 늘려줘". 단원 35 는 실습 29.3%.
# 비교한 세트: 단원 35 전부(206·253·148·240·175·245 퀴즈, 237·552·745·1056·1106·1120·1127 실습), 531(시작 실패·${VAR:?}·--abort-on-container-exit 빈칸),
#   755(external 볼륨·다른 폴더 -f 와 .env). 겹침 grep(new_sets·migrations·02_content_snapshot): extends·COMPOSE_FILE·required: false·env_file·
#   exit-code-from·abort-on-container·-f 병합·compose.override·include·앵커(x-)·service_completed_successfully.
#   - 1106 Q1(앵커)·Q2(include)는 한 파일 안 중복 줄이기·다른 팀 파일 통째로 가져오기다. 여기 1번은 다른 폴더의 공통 파일에서 서비스 하나의 설정을 물려받는 extends.
#   - 552 는 -f 두 개 병합 결과 보기와 compose.override.yaml 이름 오타다. 여기 2번은 -f 없이도 늘 운영 파일이 겹치게 .env 의 COMPOSE_FILE 로 고정하기.
#   - 745 Q3 은 env_file 과 environment 의 우선순위다. 여기 3번은 서버마다 있을 수도 없을 수도 있는 env 파일(required: false)과 env_file 목록 순서.
#   - 531 은 --abort-on-container-exit 를 빈칸 퀴즈로만 묻는다. 여기 4번은 CI 스크립트가 테스트 서비스의 종료 코드를 돌려주고 뒷정리까지 하게 하기.
# 샌드박스 docker(dind, docker 29.10, Compose v5.8). 이미지는 alpine:3.19 만 쓴다. 값은 실행마다 무작위이고 정답은 /tmp/work/.* 에 남긴다.
# dt-c 에서 확인(2026-12-15): extends 로 다른 폴더 파일의 서비스를 물려받으면 environment 는 키 단위로 합쳐지고 자기 값이 이긴다.
#   .env 의 COMPOSE_FILE=compose.yaml:compose.prod.yaml 이 -f 없는 config 에 반영된다. env_file 이 없으면 "env file ... not found" 로 멈추고,
#   긴 문법 required: false 면 없을 때 건너뛰고 있을 때는 뒤 파일 값이 이긴다. up --exit-code-from tests 는 tests 의 종료 코드(5)를 돌려주고 db 를 멈춘다(지우지는 않음).

def put(path, text):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"

PRE = ("docker rm -f -v $(docker ps -aq) >/dev/null 2>&1; docker network prune -f >/dev/null 2>&1; docker volume prune -af >/dev/null 2>&1; "
       "rm -rf /tmp/work /tmp/*.txt; mkdir -p /tmp/work; "
       "docker image inspect alpine:3.19 >/dev/null 2>&1 || docker pull -q alpine:3.19 >/dev/null 2>&1; true\n")

def setup(body):
    return PRE + put('/tmp/work/.s.sh', 'set -e\ncd /tmp/work\n' + body) + ' && sh /tmp/work/.s.sh; rc=$?; rm -f /tmp/work/.s.sh; exit $rc'

def cid(d, svc):
    return f'$(cd {d} && docker compose ps -aq {svc} 2>/dev/null | head -1)'

def envhas(d, svc, kv):
    return f'docker inspect -f \'{{{{range .Config.Env}}}}{{{{println .}}}}{{{{end}}}}\' {cid(d, svc)} 2>/dev/null | grep -qx "{kv}"'

def running(d, svc):
    return f'[ "$(docker inspect -f \'{{{{.State.Running}}}}\' {cid(d, svc)} 2>/dev/null)" = true ]'

# 1: 팀 공통 설정을 복사해 두었더니 공통 파일이 바뀐 걸 못 따라간다
S1 = setup(r'''r=ap-$(tr -dc a-z0-9 </dev/urandom | head -c 5)
echo $r > /tmp/work/.r1
mkdir -p q1/shared q1/billing
cat > q1/shared/base.yaml <<EOF
# 플랫폼 팀 공통 설정. 각 팀은 이 파일을 고치지 않고 물려받아 쓴다.
services:
  base:
    image: alpine:3.19
    init: true
    environment:
      TZ: Asia/Seoul
      REGION: $r
      LOG_LEVEL: info
    labels:
      team.platform/managed: "true"
EOF
cat > q1/billing/compose.yaml <<'EOF'
services:
  billing:
    image: alpine:3.19
    init: true
    environment:
      TZ: Asia/Seoul
      REGION: ap-old01
      LOG_LEVEL: debug
    labels:
      team.platform/managed: "true"
    command: ["sh", "-c", "echo billing up in $$REGION; sleep 3600"]
EOF
md5sum q1/shared/base.yaml | cut -d' ' -f1 > /tmp/work/.base1
cd q1/billing && docker compose up -d >/dev/null 2>&1
docker inspect -f '{{json .Config.Cmd}}' $(docker compose ps -q billing) | md5sum > /tmp/work/.cmd1
''')
# 2: 운영 서버에서 -f 를 빠뜨려 개발 설정으로 떠 있다
S2 = setup(r'''rel=$(tr -dc a-z0-9 </dev/urandom | head -c 7); w=$(( $(od -An -N1 -tu1 /dev/urandom) % 6 + 3 ))
echo $rel > /tmp/work/.rel2; echo $w > /tmp/work/.w2
mkdir -p q2 && cd q2
cat > compose.yaml <<'EOF'
services:
  api:
    image: alpine:3.19
    init: true
    environment:
      MODE: dev
      WORKERS: "1"
      RELEASE: ${RELEASE}
    command: ["sh", "-c", "echo api $$RELEASE mode=$$MODE workers=$$WORKERS; sleep 3600"]
EOF
cat > compose.prod.yaml <<EOF
# 운영 서버에서만 겹치는 설정
services:
  api:
    environment:
      MODE: prod
      WORKERS: "$w"
EOF
echo "RELEASE=$rel" > .env
md5sum compose.yaml compose.prod.yaml > /tmp/work/.md5_2
docker compose up -d >/dev/null 2>&1
''')
# 3: 서버마다 있을 수도 없을 수도 있는 local.env
S3 = setup(r'''c=$(( $(od -An -N2 -tu2 /dev/urandom) % 400 + 100 ))
echo $c > /tmp/work/.c3
mkdir -p q3 && cd q3
cat > compose.yaml <<'EOF'
services:
  app:
    image: alpine:3.19
    init: true
    env_file:
      - defaults.env
      - local.env
    command: ["sh", "-c", "echo app cache=$${CACHE_MB}MB workers=$$WORKERS; sleep 3600"]
EOF
printf 'CACHE_MB=%s\nWORKERS=2\nFEATURE_X=off\n' $c > defaults.env
cat > README <<'EOF'
- defaults.env : 모든 서버 공통 기본값 (저장소에 있음)
- local.env    : 그 서버에서만 바꿀 값 (저장소에 없음, 필요한 서버에만 운영자가 만든다)
EOF
md5sum defaults.env > /tmp/work/.md5_3
docker compose up -d >/dev/null 2>&1 || true
''')
# 4: 테스트가 실패해도 성공으로 끝나고 db 를 남기는 CI 스크립트
S4 = setup(r'''code=$(( $(od -An -N1 -tu1 /dev/urandom) % 6 + 3 ))
echo $code > /tmp/work/.code4
mkdir -p q4/cases && cd q4
touch cases/broken
cat > compose.yaml <<EOF
services:
  db:
    image: alpine:3.19
    init: true
    command: ["sh", "-c", "echo db up; sleep 3600"]
  tests:
    image: alpine:3.19
    depends_on: [db]
    volumes:
      - ./cases:/cases
    command: ["sh", "-c", "sleep 1; if [ -f /cases/broken ]; then echo 'FAIL: case broken'; exit $code; fi; echo 'all tests passed'"]
EOF
cat > ci.sh <<'EOF'
#!/bin/sh
cd /tmp/work/q4
docker compose up -d
sleep 3
docker compose logs tests
echo "CI finished"
EOF
chmod +x ci.sh
sh ./ci.sh >/dev/null 2>&1 || true
''')

b = SetBuilder(1254, 'Compose 운영 실습 6: 팀 공통 설정 물려받기, -f 없이 운영 파일 겹치기, 없어도 되는 env 파일, 테스트 결과를 돌려주는 CI',
               'Compose 파일을 여러 곳·여러 서버에서 나눠 쓸 때 생기는 문제를 다룹니다. 복사해 둔 팀 공통 설정을 extends 로 물려받게 바꾸고, '
               '운영 서버에서 -f 를 빠뜨려도 운영 파일이 겹치게 COMPOSE_FILE 로 고정하고, 서버마다 있을 수도 없을 수도 있는 env 파일을 선택 사항으로 만들고, '
               'CI 스크립트가 테스트 서비스의 종료 코드를 돌려주고 뒷정리까지 하게 합니다.',
               'docker', '도커', 35, 0, '🧰',
               [{"title": "Compose: extends", "url": "https://docs.docker.com/compose/how-tos/multiple-compose-files/extends/"},
                {"title": "Compose 환경 변수(COMPOSE_FILE)", "url": "https://docs.docker.com/compose/how-tos/environment-variables/envvars/"},
                {"title": "Compose file: services (env_file)", "url": "https://docs.docker.com/reference/compose-file/services/"},
                {"title": "docker compose up (--exit-code-from)", "url": "https://docs.docker.com/reference/cli/docker/compose/up/"}], 1254)
b.use_case = '팀 공통 설정이 복사본마다 어긋나거나, 운영 서버에서 -f 를 빠뜨려 개발 설정으로 뜨거나, 테스트가 실패해도 CI 가 초록불인 문제를 Compose 설정과 명령으로 막을 수 있어요.'

b.nt('복사해 둔 팀 공통 설정이 옛 값에 머문다',
     '`/tmp/work/q1/shared/base.yaml` 은 플랫폼 팀이 관리하는 공통 설정(`base` 서비스)입니다. billing 팀은 예전에 이 내용을 `billing/compose.yaml` 에 복사해 두어서, '
     '공통 파일의 `REGION` 이 바뀐 것을 따라가지 못하고 옛 값으로 떠 있습니다. **`billing` 서비스가 공통 파일의 `base` 설정을 물려받도록** 바꾸고, 복사해 둔 공통 값은 지우세요. '
     'billing 만 쓰는 `LOG_LEVEL: debug` 와 `command` 는 그대로 두고, **공통 파일(`shared/base.yaml`)은 고치지 않습니다.** 고친 뒤 billing 을 다시 올려 두세요.',
     '서비스의 `extends:` 에 `file:`(다른 Compose 파일 경로, 이 compose.yaml 기준 상대 경로)과 `service:`(물려받을 서비스 이름)를 적습니다. '
     '`docker compose config billing` 으로 합쳐진 결과를 봅니다. `environment` 는 키 단위로 합쳐지고, 같은 키는 billing 쪽 값이 이깁니다.',
     "cd /tmp/work/q1/billing\ncat ../shared/base.yaml\n"
     "cat > compose.yaml <<'EOF'\n"
     "services:\n  billing:\n    extends:\n      file: ../shared/base.yaml\n      service: base\n    environment:\n      LOG_LEVEL: debug\n"
     "    command: [\"sh\", \"-c\", \"echo billing up in $$REGION; sleep 3600\"]\nEOF\n"
     "docker compose config billing     # REGION 은 공통 파일 값, LOG_LEVEL 은 debug\n"
     "docker compose up -d\ndocker compose logs billing | tail -1\n\n"
     "# 앵커(x-)는 한 파일 안에서만, include 는 다른 파일의 서비스를 통째로 가져온다. 서비스 하나의 설정을 다른 파일에서 물려받고 일부만 바꾸려면 extends 를 쓴다\n"
     "# 공통 파일이 바뀌면 config·up 때마다 새 값을 읽는다. 이미 떠 있는 컨테이너는 up -d 로 다시 만들어야 바뀐다",
     S1,
     [chk('billing 이 공통 REGION·TZ 와 자기 LOG_LEVEL=debug 로 떠 있고 command 는 그대로다',
          running('/tmp/work/q1/billing', 'billing') + ' && ' + envhas('/tmp/work/q1/billing', 'billing', 'REGION=$(cat /tmp/work/.r1)') + ' && '
          + envhas('/tmp/work/q1/billing', 'billing', 'TZ=Asia/Seoul') + ' && ' + envhas('/tmp/work/q1/billing', 'billing', 'LOG_LEVEL=debug') + ' && '
          f'[ "$(docker inspect -f \'{{{{json .Config.Cmd}}}}\' {cid("/tmp/work/q1/billing", "billing")} 2>/dev/null | md5sum)" = "$(cat /tmp/work/.cmd1)" ]'),
      chk('공통 파일의 값을 바꾸면 billing 설정에도 바로 반영된다(복사본이 아니다)',
          't=/tmp/work/.c1x; rm -rf $t; cp -r /tmp/work/q1 $t || exit 1; n=ap-chk$(od -An -N4 -tu4 /dev/urandom | tr -d " "); '
          'sed -i "s/^      REGION: .*/      REGION: $n/; s/^      TZ: .*/      TZ: Etc\\/UTC/" $t/shared/base.yaml; '
          'out=$(cd $t/billing && docker compose -p c1x config billing 2>/dev/null); rm -rf $t; '
          'echo "$out" | grep -q "REGION: $n" && echo "$out" | grep -q "TZ: Etc/UTC" && echo "$out" | grep -q "LOG_LEVEL: debug" && echo "$out" | grep -q "image: alpine:3.19"'),
      chk('공통 파일 shared/base.yaml 은 그대로다',
          '[ "$(md5sum /tmp/work/q1/shared/base.yaml | cut -d" " -f1)" = "$(cat /tmp/work/.base1)" ]')])

b.nt('운영 서버에서 -f 를 빠뜨려 개발 설정으로 떠 있다',
     '`/tmp/work/q2` 는 운영 서버의 배포 폴더입니다. 여기서는 늘 `docker compose -f compose.yaml -f compose.prod.yaml ...` 로 써야 하는데, 누군가 `-f` 없이 `docker compose up -d` 를 해서 '
     '`api` 가 개발 설정(`MODE=dev`)으로 떠 있습니다. **이 폴더에서 `-f` 없이 `docker compose` 명령을 써도 늘 두 파일이 차례로 겹쳐지게** 해 두고, api 를 운영 설정으로 다시 올리세요. '
     '두 yaml 파일의 이름과 내용은 바꾸지 않고, `.env` 에 있던 값(`RELEASE`)은 그대로 둡니다.',
     'Compose 는 프로젝트 폴더의 `.env` 에서 `${변수}` 값뿐 아니라 `COMPOSE_` 로 시작하는 Compose 자체 설정도 읽습니다. 쓸 Compose 파일 목록을 정하는 변수를 문서에서 찾아보세요'
     '(리눅스에서 파일 사이 구분자는 `:`). `docker compose config api` 로 `-f` 없이 어떤 값이 나오는지 확인합니다.',
     "cd /tmp/work/q2\ndocker compose exec api printenv MODE        # dev\n"
     "echo 'COMPOSE_FILE=compose.yaml:compose.prod.yaml' >> .env\n"
     "docker compose config api | grep -E 'MODE|WORKERS'   # prod, 운영 값\n"
     "docker compose up -d\ndocker compose exec api printenv MODE        # prod\n\n"
     "# compose.prod.yaml 을 compose.override.yaml 로 바꾸는 방법도 있지만, 개발 PC 에서도 자동으로 겹쳐져 버린다. COMPOSE_FILE 은 이 서버의 .env 에만 둔다\n"
     "# 셸에서 export COMPOSE_FILE=... 로 해도 되지만 다른 사람이 다른 셸로 들어오면 빠진다",
     S2,
     [chk('api 가 운영 설정(MODE=prod, 운영 WORKERS)과 원래 RELEASE 로 떠 있다',
          running('/tmp/work/q2', 'api') + ' && ' + envhas('/tmp/work/q2', 'api', 'MODE=prod') + ' && '
          + envhas('/tmp/work/q2', 'api', 'WORKERS=$(cat /tmp/work/.w2)') + ' && ' + envhas('/tmp/work/q2', 'api', 'RELEASE=$(cat /tmp/work/.rel2)')),
      chk('이 폴더에서 -f 없이 config 를 해도 두 파일이 겹친 결과가 나온다',
          'out=$(cd /tmp/work/q2 && env -u COMPOSE_FILE docker compose config api 2>/dev/null) && echo "$out" | grep -q "MODE: prod" && '
          'echo "$out" | grep -q "RELEASE: $(cat /tmp/work/.rel2)" && echo "$out" | grep -q "WORKERS: \\"$(cat /tmp/work/.w2)\\""'),
      chk('compose.yaml·compose.prod.yaml 은 이름·내용 그대로다',
          'cd /tmp/work/q2 && md5sum -c /tmp/work/.md5_2 >/dev/null 2>&1 && [ ! -e compose.override.yaml ] && [ ! -e compose.override.yml ]')])

b.nt('local.env 가 없는 서버에서 올라오지 않는 앱',
     '`/tmp/work/q3` 의 `app` 은 공통 기본값 `defaults.env` 와 서버별 값 `local.env` 를 읽습니다(`README` 참고). 새 서버에는 바꿀 값이 없어 `local.env` 가 없는데, '
     '그러자 `docker compose up -d` 가 아예 실패합니다. **`local.env` 가 없으면 건너뛰고, 있는 서버에서는 그 값이 `defaults.env` 보다 우선하도록** compose.yaml 을 고치고 app 을 올려 두세요. '
     '이 서버에 `local.env` 를 만들지 않고, `defaults.env` 도 고치지 않습니다.',
     '`docker compose up -d` 의 오류 문장을 읽습니다. `env_file:` 의 각 항목은 `- path: 파일` 처럼 긴 문법으로 쓸 수 있고, 거기에 없어도 되는지 정하는 키를 줄 수 있습니다. '
     '여러 파일에 같은 변수가 있으면 목록에서 뒤에 적은 파일의 값이 이깁니다. `docker compose config app` 으로 최종 값을 봅니다.',
     "cd /tmp/work/q3\ndocker compose up -d          # env file /tmp/work/q3/local.env not found\n"
     "cat > compose.yaml <<'EOF'\n"
     "services:\n  app:\n    image: alpine:3.19\n    init: true\n    env_file:\n      - path: defaults.env\n      - path: local.env\n        required: false\n"
     "    command: [\"sh\", \"-c\", \"echo app cache=$${CACHE_MB}MB workers=$$WORKERS; sleep 3600\"]\nEOF\n"
     "docker compose up -d\ndocker compose logs app | tail -1\n\n"
     "# 빈 local.env 를 만들어 두는 것도 당장은 되지만, 서버를 새로 만들 때마다 같은 일이 생긴다. 없어도 되는 파일이라고 compose.yaml 에 적어 둔다\n"
     "# 목록 순서가 우선순위다. local.env 를 앞에 두면 defaults.env 가 다시 덮어써서 서버별 값이 안 먹는다",
     S3,
     [chk('app 이 defaults.env 값으로 떠 있고 이 서버에 local.env 는 없다',
          running('/tmp/work/q3', 'app') + ' && ' + envhas('/tmp/work/q3', 'app', 'CACHE_MB=$(cat /tmp/work/.c3)') + ' && '
          + envhas('/tmp/work/q3', 'app', 'WORKERS=2') + ' && [ ! -e /tmp/work/q3/local.env ] && cd /tmp/work/q3 && md5sum -c /tmp/work/.md5_3 >/dev/null 2>&1'),
      chk('local.env 가 있는 서버라면 그 값이 defaults.env 보다 우선한다',
          't=/tmp/work/.c3x; rm -rf $t; cp -r /tmp/work/q3 $t || exit 1; n=$(( $(od -An -N2 -tu2 /dev/urandom) % 400 + 600 )); printf "CACHE_MB=%s\\n" $n > $t/local.env; '
          'out=$(cd $t && docker compose -p c3x config app 2>/dev/null); rm -rf $t; '
          'echo "$out" | grep -q "CACHE_MB: \\"$n\\"" && echo "$out" | grep -q "WORKERS: \\"2\\"" && echo "$out" | grep -q "FEATURE_X: \\"off\\""')])

b.nt('테스트가 실패해도 성공으로 끝나는 CI 스크립트',
     '`/tmp/work/q4/ci.sh` 는 `db` 와 통합 테스트 `tests` 를 Compose 로 띄워 테스트를 돌립니다. 지금 테스트 하나가 실패하는데도 스크립트는 늘 종료 코드 0 으로 끝나고, '
     '끝난 뒤에도 `db` 가 계속 떠 있습니다. `ci.sh` 를 고쳐 **tests 가 끝날 때까지 기다린 뒤(고정 `sleep` 없이) tests 의 종료 코드를 그대로 돌려주고**(통과면 0), '
     '**끝나면 이 프로젝트의 컨테이너를 하나도 남기지 않게** 하세요. 테스트(`compose.yaml` 의 tests `command`)와 `cases/` 는 고치지 않습니다.',
     '`docker compose up -d` 는 시작만 하고 바로 돌아옵니다. `docker compose up --help` 에서 컨테이너 하나가 끝나면 모두 멈추고 지정한 서비스의 종료 코드를 돌려주는 옵션을 찾아보세요 '
     '(`docker compose run` 도 실행한 서비스의 종료 코드를 돌려줍니다). 정리 명령을 돌린 뒤에도 앞의 종료 코드를 잃지 않게 변수에 담아 둡니다.',
     "cd /tmp/work/q4\nsh ci.sh; echo rc=$?          # 0 인데 tests 는 FAIL\n"
     "cat > ci.sh <<'EOF'\n#!/bin/sh\ncd /tmp/work/q4\ndocker compose up --exit-code-from tests\nrc=$?\ndocker compose down\nexit $rc\nEOF\n"
     "sh ci.sh; echo rc=$?          # tests 의 종료 코드\ndocker compose ps -a           # 아무것도 없다\n\n"
     "# --exit-code-from 은 --abort-on-container-exit 를 함께 켠다. tests 가 끝나면 db 도 멈추지만 컨테이너는 남으므로 down 으로 지운다\n"
     "# docker compose run --rm tests 뒤에 down 해도 같다. 어느 쪽이든 down 의 종료 코드가 테스트 결과를 덮지 않게 한다",
     S4,
     [chk('테스트가 실패하면 ci.sh 가 tests 의 종료 코드로 끝나고 컨테이너를 남기지 않는다',
          'cd /tmp/work/q4 || exit 1; touch cases/broken; timeout 14 sh ./ci.sh >/dev/null 2>&1; rc=$?; '
          '[ "$rc" = "$(cat /tmp/work/.code4)" ] && [ -z "$(docker compose ps -aq 2>/dev/null)" ]'),
      chk('테스트가 통과하면 ci.sh 가 0 으로 끝나고 컨테이너를 남기지 않는다',
          'cd /tmp/work/q4 || exit 1; rm -f cases/broken; timeout 14 sh ./ci.sh >/dev/null 2>&1; rc=$?; touch cases/broken; '
          '[ "$rc" = 0 ] && [ -z "$(docker compose ps -aq 2>/dev/null)" ]'),
      chk('고정 sleep 없이 고쳤고 테스트는 그대로다',
          '! grep -q "sleep" /tmp/work/q4/ci.sh && grep -q "exit $(cat /tmp/work/.code4); fi; echo .all tests passed." /tmp/work/q4/compose.yaml')])

if __name__ == '__main__':
    preview(b)
