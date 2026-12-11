import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1124: 도커 단원 33(이미지와 Dockerfile) 실습 3 — 1105 뒤에 둔다. 실습 4개(퀴즈 없음).
# 근거: 2026-12-11 Jiho "실습 보강 작업 시작할래?"(코디네이터 전달), 2026-12-09 "추가 실습 세트 생성도 병행 진행". 단원 33 은 실습 21%.
# 비교한 세트: 485(멀티 스테이지·build-arg·.dockerignore·캐시·-f), 490(COPY 경로·exec 형식 변수), 501(STOPSIGNAL·ONBUILD·COPY --chmod·빌드 시크릿),
#   553(크기·history·비루트), 744(캐시 순서·ENTRYPOINT·digest), 1055(레이어에 남은 비밀), 1105(셸 형식 CMD·build -o·COPY --from·진입 스크립트·FROM 앞 ARG),
#   343·552·783(HEALTHCHECK), 648 등(리눅스 셸 pipefail). 겹치지 않게: docker build --check 로 Dockerfile 경고 없애기, RUN --mount=type=cache 로
#   의존성이 바뀌어도 받은 것은 다시 받지 않기, Dockerfile 마다 다른 .dockerignore(Dockerfile.dev.dockerignore), SHELL 로 모든 RUN 에 pipefail 을 다룬다.
# 샌드박스 docker(dind, docker 29.x, BuildKit·buildx 내장, busybox 셸). 이미지는 alpine:3.19 만 쓴다. 정답은 /tmp/work/.* (위협 모델 안).

def put(path, text):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"

PRE = ("docker rm -f -v $(docker ps -aq) >/dev/null 2>&1; rm -rf /tmp/work /tmp/chk; mkdir -p /tmp/work; "
       "docker image inspect alpine:3.19 >/dev/null 2>&1 || docker pull -q alpine:3.19 >/dev/null 2>&1; true\n")

def setup(body):
    return PRE + put('/tmp/work/.s.sh', 'set -e\ncd /tmp/work\n' + body) + ' && sh /tmp/work/.s.sh; rc=$?; rm -f /tmp/work/.s.sh; exit $rc'

b = SetBuilder(1124, '이미지와 Dockerfile 손연습 3: 빌드 검사 경고 없애기, 의존성 캐시 마운트, Dockerfile 마다 다른 .dockerignore, 파이프 실패를 놓치지 않는 RUN',
               'BuildKit 이 주는 기능으로 Dockerfile 을 다듬습니다. docker build --check 경고를 없애고, 의존성이 바뀌어도 이미 받은 것은 다시 받지 않게 하고, '
               '개발용·운영용 Dockerfile 에 다른 제외 목록을 주고, 파이프 앞쪽 명령이 실패하면 빌드도 실패하게 합니다.',
               'docker', '도커', 33, 0, '🧰',
               [{"title": "Docker: Build checks", "url": "https://docs.docker.com/build/checks/"},
                {"title": "Docker: Optimize cache usage (cache mounts)", "url": "https://docs.docker.com/build/cache/optimize/#use-cache-mounts"},
                {"title": "Docker: .dockerignore (Dockerfile 별 ignore 파일)", "url": "https://docs.docker.com/build/concepts/context/#filename-and-location"},
                {"title": "Dockerfile reference: SHELL", "url": "https://docs.docker.com/reference/dockerfile/#shell"}], 1124)
b.use_case = 'Dockerfile 을 빌드 검사에 통과시키고, 의존성 빌드를 빠르게, 개발·운영 이미지에 들어갈 파일을 따로 정하고, 조용히 실패하는 빌드를 막을 수 있어요.'

# 1 docker build --check
S1 = setup(r'''mkdir -p lint && cd lint
printf '#!/bin/sh\necho "$GREETING $APP_VERSION $(pwd)"\n' > run.sh
cat > Dockerfile <<'EOF'
from alpine:3.19 as Base
ENV GREETING hello
ARG VERSION=1.4.2
ENV APP_VERSION $VERSION
WORKDIR app
COPY run.sh .
CMD sh run.sh
EOF
docker build -q -t lint:0 . >/dev/null
docker run --rm lint:0 > /tmp/work/.out1''')

b.nt('docker build --check 경고 없애기',
     '`/tmp/work/lint/Dockerfile` 을 CI 에서 `docker build --check` 로 검사하는데 경고가 여러 개 나와 실패합니다(경고가 있으면 종료 코드가 1).\n\n'
     'Dockerfile 을 고쳐 **경고가 하나도 없게** 하세요. 만든 이미지를 실행한 출력은 지금(`lint:0`)과 같아야 합니다. '
     '`# check=skip=...` 같은 지시어로 검사를 끄면 안 됩니다.',
     '`cd /tmp/work/lint && docker build --check .` 이 경고마다 규칙 이름과 줄을 보여 줍니다. 명령어는 대문자로 통일하고(`FROM ... AS 이름`), 단계 이름은 소문자, '
     '`ENV 키=값`, `WORKDIR` 은 절대 경로, `CMD` 는 JSON 배열 형식으로 씁니다. 지금 출력은 `docker run --rm lint:0` 로 봅니다.',
     "cd /tmp/work/lint\ndocker build --check . 2>&1 | grep WARNING\ndocker run --rm lint:0\n"
     "cat > Dockerfile <<'EOF'\nFROM alpine:3.19 AS base\nENV GREETING=hello\nARG VERSION=1.4.2\nENV APP_VERSION=$VERSION\nWORKDIR /app\nCOPY run.sh .\nCMD [\"sh\", \"run.sh\"]\nEOF\n"
     "docker build --check . && docker build -q -t lint:1 . && docker run --rm lint:1\n\n"
     "# CMD 를 셸 형식으로 쓰면 PID 1 이 sh 가 되어 SIGTERM 을 앱이 못 받는다(JSONArgsRecommended). 상대 WORKDIR 은 앞 단계 WORKDIR 에 따라 위치가 바뀐다\n"
     "# CI 에서는 docker build --check 를 빌드 앞 단계로 두거나, Dockerfile 첫머리 '# check=error=true' 로 경고가 있으면 빌드 자체를 실패시킬 수 있다",
     S1,
     [chk('docker build --check 경고가 없고 검사를 끄지 않았다',
          'cd /tmp/work/lint && ! grep -qi "check *=.*skip" Dockerfile && docker build --check . >/dev/null 2>&1'),
      chk('새로 만든 이미지의 출력이 전과 같다',
          'cd /tmp/work/lint && docker build -q -t lint:chk . >/dev/null 2>&1 && [ "$(docker run --rm lint:chk 2>&1)" = "$(cat /tmp/work/.out1)" ]')])

# 2 cache mount
S2 = setup(r'''mkdir -p deps && cd deps
cat > fetch.sh <<'EOF'
#!/bin/sh
# 패키지를 /cache 에서 찾고, 없으면 내려받는다(여기서는 1초 걸리는 흉내)
mkdir -p /cache /app/vendor
while read p; do
  [ -n "$p" ] || continue
  [ -f "/cache/$p" ] || { echo "fetching $p"; sleep 1; echo "$p-1.0" > "/cache/$p"; }
  cp "/cache/$p" "/app/vendor/$p"
done < /src/deps.txt
EOF
chmod +x fetch.sh
printf 'zlib\nopenssl\npcre\nyaml\n' > deps.txt
cat > Dockerfile <<'EOF'
FROM alpine:3.19
COPY fetch.sh deps.txt /src/
RUN /src/fetch.sh
CMD ["ls", "/app/vendor"]
EOF
md5sum fetch.sh | cut -d' ' -f1 > /tmp/work/.md5_2''')

b.nt('의존성 하나 늘었다고 전부 다시 받지 않게: 캐시 마운트',
     '`/tmp/work/deps` 이미지는 `deps.txt` 에 적힌 패키지를 `fetch.sh` 로 받아 `/app/vendor` 에 넣습니다. `deps.txt` 에 한 줄만 더해도 `RUN` 단계의 캐시가 깨져 '
     '**이미 받았던 패키지까지 전부 다시 받습니다**.\n\n'
     '`Dockerfile` 을 고쳐, `deps.txt` 가 바뀌어 다시 빌드할 때 **새로 생긴 패키지만** 받게 하세요. `fetch.sh` 는 바꾸지 않습니다. '
     '이미지 안 `/app/vendor` 에는 여전히 모든 패키지가 있어야 합니다.',
     '`fetch.sh` 는 `/cache` 에 이미 있는 패키지는 건너뜁니다. BuildKit 의 `RUN --mount=type=cache,target=경로 ...` 는 그 경로를 빌드가 끝나도 지워지지 않는 캐시로 붙여 줍니다'
     '(이미지 레이어에는 들어가지 않습니다). `docker build --progress=plain .` 로 `fetching` 줄을 볼 수 있습니다.',
     "cd /tmp/work/deps\ndocker build --progress=plain -t deps:1 . 2>&1 | grep fetching\n"
     "sed -i 's#^RUN /src/fetch.sh#RUN --mount=type=cache,target=/cache /src/fetch.sh#' Dockerfile\ncat Dockerfile\n"
     "docker build --progress=plain -t deps:1 . 2>&1 | grep fetching\necho libxml >> deps.txt\n"
     "docker build --progress=plain -t deps:1 . 2>&1 | grep fetching    # libxml 만 받는다\ndocker run --rm deps:1\n\n"
     "# 레이어 캐시는 '이 단계 입력이 같으면 결과를 통째로 재사용'이고, 캐시 마운트는 '입력이 바뀌어 단계를 다시 돌릴 때도 남는 작업 폴더'다\n"
     "# apk·apt·pip·npm·go 모듈 캐시에 흔히 쓴다. 캐시 마운트는 그 빌더(여기서는 이 도커 데몬)에만 남고 이미지에는 들어가지 않는다",
     S2,
     [chk('deps.txt 에 하나를 더하면 새 패키지만 받고, 이미지에는 모두 들어간다',
          'rm -rf /tmp/chk && cp -r /tmp/work/deps /tmp/chk && cd /tmp/chk && [ "$(md5sum fetch.sh | cut -d" " -f1)" = "$(cat /tmp/work/.md5_2)" ] && '
          'docker build -q -t deps:chk . >/dev/null 2>&1 && n=p$(od -An -N4 -tu4 /dev/urandom | tr -d " ") && echo $n >> deps.txt && '
          'o=$(docker build --progress=plain -t deps:chk . 2>&1) && [ "$(echo "$o" | grep -o "fetching [a-z0-9]*" | sort -u)" = "fetching $n" ] && '
          '[ "$(docker run --rm deps:chk | sort | tr "\\n" " ")" = "$(sort deps.txt | tr "\\n" " ")" ]; r=$?; cd /; rm -rf /tmp/chk; exit $r')])

# 3 Dockerfile 별 dockerignore
S3 = setup(r'''mkdir -p web/src web/tests web/node_modules/left-pad && cd web
echo 'console.log("web")' > src/app.js
echo 'test("ok")' > tests/app.test.js
echo 'module.exports=1' > node_modules/left-pad/index.js
echo 'DB_PASSWORD=Prod-9f3k' > .env
printf 'tests\nnode_modules\n.env\n' > .dockerignore
printf 'FROM alpine:3.19\nWORKDIR /app\nCOPY . .\nCMD ["ls", "-A", "/app"]\n' > Dockerfile
printf 'FROM alpine:3.19\nWORKDIR /app\nCOPY . .\nCMD ["sh", "-c", "ls tests && echo dev"]\n' > Dockerfile.dev
md5sum .dockerignore Dockerfile Dockerfile.dev > /tmp/work/.md5_3''')

b.nt('개발용 이미지에만 테스트 넣기: Dockerfile 마다 다른 제외 목록',
     '`/tmp/work/web` 에는 운영용 `Dockerfile` 과 개발용 `Dockerfile.dev` 가 있고, 둘 다 같은 폴더를 빌드 컨텍스트로 씁니다. `.dockerignore` 가 `tests` 를 빼기 때문에 '
     '`docker build -f Dockerfile.dev .` 로 만든 개발 이미지에 테스트가 없어 실행하면 실패합니다.\n\n'
     '**개발 이미지에는 `tests` 가 들어가고**, 운영 이미지는 지금처럼 `tests` 없이 만들어지게 하세요. 두 이미지 모두 `.env` 와 `node_modules`(이미지 안에서 따로 설치)는 들어가면 안 됩니다. '
     '`.dockerignore`, `Dockerfile`, `Dockerfile.dev` 는 바꾸지 않습니다.',
     'BuildKit 은 `-f 경로/이름` 으로 고른 Dockerfile 옆에 **`이름.dockerignore`** 파일이 있으면 컨텍스트 맨 위의 `.dockerignore` 대신 그 파일을 씁니다. '
     '두 파일이 합쳐지지 않으니, 빼야 할 것은 새 파일에 다시 적습니다.',
     "cd /tmp/work/web\ndocker build -q -f Dockerfile.dev -t web:dev . && docker run --rm web:dev    # tests 가 없어 실패\n"
     "printf 'node_modules\\n.env\\n' > Dockerfile.dev.dockerignore\n"
     "docker build -q -f Dockerfile.dev -t web:dev . && docker run --rm web:dev\ndocker build -q -t web:prod . && docker run --rm web:prod\n\n"
     "# 'Dockerfile.dev.dockerignore' 는 'Dockerfile.dev' 를 쓸 때만 읽힌다. 레거시 빌더(DOCKER_BUILDKIT=0)는 이 파일을 모른다\n"
     "# .env 를 빼먹으면 비밀번호가 이미지 레이어에 남는다. 새 ignore 파일을 만들 때 원래 목록에서 무엇을 빼고 무엇을 남길지 하나씩 확인한다",
     S3,
     [chk('개발 이미지에는 tests 가 있고 .env·node_modules 는 없다',
          'cd /tmp/work/web && md5sum -c /tmp/work/.md5_3 >/dev/null 2>&1 && docker build -q -f Dockerfile.dev -t web:chkdev . >/dev/null 2>&1 && '
          'l=$(docker run --rm --entrypoint ls web:chkdev -A /app) && echo "$l" | grep -qx tests && ! echo "$l" | grep -qx -e .env -e node_modules'),
      chk('운영 이미지는 tests·.env·node_modules 없이 만들어진다',
          'cd /tmp/work/web && docker build -q -t web:chkprod . >/dev/null 2>&1 && l=$(docker run --rm web:chkprod) && echo "$l" | grep -qx src && '
          '! echo "$l" | grep -qx -e tests -e .env -e node_modules')])

# 4 SHELL pipefail
S4 = setup(r'''mkdir -p hosts/lists && cd hosts
printf 'db2\napi1\ndb1\napi1\ncache1\ndb2\n' > lists/hosts.txt
cat > Dockerfile <<'EOF'
FROM alpine:3.19
COPY lists/ /src/
RUN cat /src/hosts.list | sort -u > /etc/app-hosts
RUN wc -l < /etc/app-hosts
CMD ["cat", "/etc/app-hosts"]
EOF
sort -u lists/hosts.txt > /tmp/work/.ans4''')

b.nt('파이프 앞쪽이 실패하면 빌드도 실패하게',
     '`/tmp/work/hosts` 이미지는 빌드는 성공하는데 실행하면 `/etc/app-hosts` 가 비어 있습니다. `RUN` 의 파이프 앞쪽 명령이 실패해도 마지막 명령(`sort`)이 성공하면 '
     '그 `RUN` 이 성공으로 끝나기 때문입니다.\n\n'
     '1. 이 Dockerfile 의 **모든 `RUN`** 이 파이프 안 어느 명령이 실패해도 실패하도록 바꾸세요(앞으로 더할 `RUN` 도 포함).\n'
     '2. 그다음 원래 버그를 고쳐, 이미지를 실행하면 `lists/` 의 호스트 목록이 정렬·중복 제거되어 나오게 하세요.',
     '`docker build --progress=plain --no-cache .` 로 각 단계 출력을 봅니다. 셸 형식 `RUN` 은 기본으로 `/bin/sh -c` 로 돕니다. '
     '`SHELL ["/bin/ash", "-o", "pipefail", "-c"]` 처럼 쓰면 그 뒤의 셸 형식 `RUN` 이 모두 이 셸로 돕니다(busybox ash 는 pipefail 을 압니다).',
     "cd /tmp/work/hosts\ndocker build --progress=plain --no-cache -t hosts:1 . 2>&1 | grep -i 'no such\\|error'\nls lists/\n"
     "sed -i '1a SHELL [\"/bin/ash\", \"-o\", \"pipefail\", \"-c\"]' Dockerfile\n"
     "docker build -q -t hosts:1 . ; echo \"rc=$?  # 이제 빌드가 실패해 버그가 드러난다\"\n"
     "sed -i 's#/src/hosts.list#/src/hosts.txt#' Dockerfile\ncat Dockerfile\ndocker build -q -t hosts:1 . && docker run --rm hosts:1\n\n"
     "# hadolint 의 DL4006 규칙도 같은 이유로 파이프가 있는 RUN 앞에 SHELL 의 pipefail 을 권한다\n"
     "# SHELL 은 그 줄 뒤의 셸 형식 RUN·CMD·ENTRYPOINT 에 적용되고, 다음 FROM(새 단계)에서 기본값으로 돌아간다",
     S4,
     [chk('이미지가 정렬·중복 제거된 호스트 목록을 낸다',
          'cd /tmp/work/hosts && docker build -q -t hosts:chk . >/dev/null 2>&1 && [ "$(docker run --rm hosts:chk)" = "$(cat /tmp/work/.ans4)" ]'),
      chk('뒤에 더한 RUN 도 파이프 앞쪽이 실패하면 빌드가 실패한다',
          'rm -rf /tmp/chk && cp -r /tmp/work/hosts /tmp/chk && cd /tmp/chk && docker build -q -t hosts:chk2 . >/dev/null 2>&1 && '
          'echo "RUN false | true" >> Dockerfile && ! docker build -q -t hosts:chk2 . >/dev/null 2>&1; r=$?; cd /; rm -rf /tmp/chk; exit $r')])

if __name__ == '__main__':
    preview(b)
