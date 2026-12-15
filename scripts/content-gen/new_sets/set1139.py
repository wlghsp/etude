import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1139: 도커 단원 33(이미지와 Dockerfile) 실습 4 — 1124 뒤에 둔다. 실습 4개(퀴즈 없음).
# 근거: 2026-12-15 Jiho "작업 계속 진행하자" / "병렬로 에이전트 돌려서 작업량을 늘려줘"(코디네이터 전달). 단원 33 은 실습 22.7%.
# 비교한 세트: 485(멀티 스테이지·--target·build-arg·.dockerignore·캐시·--no-cache·-f), 490(COPY 경로·exec 형식 변수), 501(STOPSIGNAL·ONBUILD·COPY --chmod·빌드 시크릿·ADD tar),
#   553(크기·history·같은 RUN 에서 지우기·비루트), 744(캐시 순서·ENTRYPOINT·digest·save/load·builder prune), 1055(레이어에 남은 비밀),
#   1105(셸 형식 CMD·build -o·COPY --from 이미지·진입 스크립트·FROM 앞 ARG), 1124(build --check·캐시 마운트·Dockerfile 별 ignore·SHELL pipefail),
#   1125(imagetools 인덱스 묶기·--platform 단일 빌드), 221·258 퀴즈(COPY --chown). grep: 'RUN <<', 'COPY <<', build-context, no-cache-filter,
#   TARGETARCH, BUILDPLATFORM 은 어디에도 없었다. 겹치지 않게: Dockerfile heredoc 의 두 함정(set -e 없음, 따옴표 없는 구분자의 변수 치환),
#   컨텍스트 밖 폴더를 이름 붙은 빌드 컨텍스트(--build-context)로 넣기, 한 단계만 캐시 없이 다시 돌리기(--no-cache-filter),
#   에뮬레이터 없이 멀티 플랫폼 이미지 만들기(FROM --platform=$BUILDPLATFORM + ARG TARGETARCH)를 다룬다.
# 샌드박스 docker(dind, docker 29.x, containerd 이미지 저장소, BuildKit·buildx 내장, busybox 셸, QEMU/binfmt 없음 — arm64 RUN 은 exec format error).
# 이미지는 alpine:3.19 와 scratch 만 쓴다. 정답은 /tmp/work/.* (위협 모델 안).

def put(path, text):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"

PRE = ("docker rm -f -v $(docker ps -aq) >/dev/null 2>&1; rm -rf /tmp/work /tmp/chk; mkdir -p /tmp/work; "
       "docker image inspect alpine:3.19 >/dev/null 2>&1 || docker pull -q alpine:3.19 >/dev/null 2>&1; true\n")

def setup(body):
    return PRE + put('/tmp/work/.s.sh', 'set -e\ncd /tmp/work\nrnd() { od -An -N4 -tu4 /dev/urandom | tr -d " "; }\n' + body) + ' && sh /tmp/work/.s.sh; rc=$?; rm -f /tmp/work/.s.sh; exit $rc'

b = SetBuilder(1139, '이미지와 Dockerfile 손연습 4: heredoc RUN 의 함정, 컨텍스트 밖 폴더 넣기, 한 단계만 캐시 없이, 에뮬레이터 없는 멀티 플랫폼 빌드',
               'BuildKit 의 Dockerfile 기능을 더 다룹니다. 여러 줄 RUN(heredoc)이 실패를 놓치고 변수를 지워 버리는 것을 고치고, 빌드 컨텍스트 밖 공용 폴더를 이름 붙은 컨텍스트로 넣고, '
               '보안 패치 단계만 캐시 없이 다시 돌리고, ARM 에뮬레이터가 없는 빌드 서버에서 amd64·arm64 이미지를 함께 만듭니다.',
               'docker', '도커', 33, 0, '🧰',
               [{"title": "Dockerfile reference: Here-Documents", "url": "https://docs.docker.com/reference/dockerfile/#here-documents"},
                {"title": "docker buildx build --build-context", "url": "https://docs.docker.com/reference/cli/docker/buildx/build/#build-context"},
                {"title": "docker buildx build --no-cache-filter", "url": "https://docs.docker.com/reference/cli/docker/buildx/build/#no-cache-filter"},
                {"title": "Docker: Multi-platform builds (cross-compilation)", "url": "https://docs.docker.com/build/building/multi-platform/#cross-compilation"}], 1139)
b.use_case = '여러 줄 RUN 을 안전하게 쓰고, 모노레포 공용 폴더를 빌드에 넣고, 필요한 단계만 다시 빌드하고, 에뮬레이션 없이 ARM 용 이미지를 함께 만들 수 있어요.'

# 1 heredoc RUN: set -e 없음 + 따옴표 없는 변수
S1 = setup(r'''mkdir -p cfg/conf && cd cfg
A=$(rnd); B=$(rnd); C=$(rnd)
printf 'workers=%s\nlog_level=info\n' "$((A % 32 + 2))" > conf/base.conf
printf 'feature.search=on\nfeature.export=%s\n' "v$B" > conf/features.conf
cat > entry.sh <<'EOF'
#!/bin/sh
# 시작할 때 템플릿의 ${DB_HOST}, ${DB_PORT} 를 환경 변수 값으로 바꾼다
sed -e "s/\${DB_HOST}/$DB_HOST/" -e "s/\${DB_PORT}/$DB_PORT/" /etc/app/db.tmpl > /tmp/db.conf
cat /etc/app/app.conf /tmp/db.conf
EOF
cat > Dockerfile <<'EOF'
FROM alpine:3.19
COPY conf/ /src/
RUN <<EOT
mkdir -p /etc/app
cp /src/base.conf /etc/app/app.conf
cat /src/feature.conf >> /etc/app/app.conf
echo "db_host=${DB_HOST}" > /etc/app/db.tmpl
echo "db_port=${DB_PORT}" >> /etc/app/db.tmpl
EOT
COPY entry.sh /entry.sh
ENTRYPOINT ["sh", "/entry.sh"]
EOF
docker build -q -t cfg:1 . >/dev/null''')

b.nt('여러 줄 RUN(heredoc)이 놓친 실패와 사라진 변수',
     '`/tmp/work/cfg` 의 Dockerfile 은 `RUN <<EOT ... EOT` 로 여러 줄 스크립트를 한 단계에서 돌립니다. 빌드는 성공하지만 `docker run --rm -e DB_HOST=db1 -e DB_PORT=3306 cfg:1` 을 해 보면 '
     '`features.conf` 내용이 빠져 있고 `db_host=`·`db_port=` 값이 비어 있습니다.\n\n'
     '1. 이 `RUN` 안의 **어느 줄이든 실패하면 빌드가 실패**하게 하세요.\n'
     '2. 버그를 고쳐, 이미지가 `base.conf`·`features.conf` 내용 뒤에 실행할 때 준 `DB_HOST`·`DB_PORT` 값으로 채운 두 줄(`db_host=...`, `db_port=...`)을 내게 하세요.\n\n'
     '`entry.sh` 와 `conf/` 는 바꾸지 않습니다.',
     'heredoc 의 줄들은 하나의 셸 스크립트로 돌고, 셸 스크립트는 기본으로 중간 명령이 실패해도 다음 줄로 넘어가 **마지막 줄의 종료 코드**만 남깁니다. '
     '`entry.sh` 는 템플릿에 글자 그대로 `${DB_HOST}` 가 들어 있다고 기대합니다. 빌드할 때 `"...${DB_HOST}"` 는 그 자리에서 (없는 값으로) 바뀌어 버립니다. '
     '`docker run --rm --entrypoint cat cfg:1 /etc/app/db.tmpl` 로 템플릿을 봅니다.',
     "cd /tmp/work/cfg\ndocker run --rm --entrypoint cat cfg:1 /etc/app/db.tmpl    # db_host= 처럼 비어 있다\nls conf/\n"
     "cat > Dockerfile <<'EOF'\nFROM alpine:3.19\nCOPY conf/ /src/\nRUN <<EOT\nset -e\nmkdir -p /etc/app\ncp /src/base.conf /etc/app/app.conf\n"
     "cat /src/features.conf >> /etc/app/app.conf\nEOT\nCOPY <<'EOT' /etc/app/db.tmpl\ndb_host=${DB_HOST}\ndb_port=${DB_PORT}\nEOT\n"
     "COPY entry.sh /entry.sh\nENTRYPOINT [\"sh\", \"/entry.sh\"]\nEOF\n"
     "docker build -q -t cfg:2 . && docker run --rm -e DB_HOST=db1 -e DB_PORT=3306 cfg:2\n\n"
     "# 'RUN <<EOT' 는 'RUN a && b && c' 와 달리 앞 명령이 실패해도 멈추지 않는다. 첫 줄에 set -e 를 둔다\n"
     "# 'COPY <<EOT 경로' 처럼 구분자에 따옴표가 없으면 ${변수} 가 빌드 ARG/ENV 값(없으면 빈 값)으로 바뀐다. <<'EOT' 로 쓰면 글자 그대로 들어간다\n"
     "# RUN 안에서 그대로 두려면 echo 'db_host=${DB_HOST}' 처럼 작은따옴표로 감싸도 된다",
     S1,
     [chk('RUN 중간 줄이 실패하면 빌드가 실패한다',
          'rm -rf /tmp/chk && cp -r /tmp/work/cfg /tmp/chk && cd /tmp/chk && docker build -q -t cfg:chk1 . >/dev/null 2>&1 && rm conf/base.conf && '
          '! docker build -q -t cfg:chk1 . >/dev/null 2>&1; r=$?; cd /; rm -rf /tmp/chk; exit $r'),
      chk('이미지가 두 설정 파일 내용과 실행 때 준 DB 값을 낸다',
          'cd /tmp/work/cfg && docker build -q -t cfg:chk2 . >/dev/null 2>&1 && h=db$(od -An -N4 -tu4 /dev/urandom | tr -d " ") && p=$(od -An -N2 -tu2 /dev/urandom | tr -d " ") && '
          '[ "$(docker run --rm -e DB_HOST=$h -e DB_PORT=$p cfg:chk2)" = "$(cat conf/base.conf conf/features.conf; printf "db_host=%s\\ndb_port=%s" $h $p)" ]')])

# 2 --build-context
S2 = setup(r'''docker rmi -f billing:1 >/dev/null 2>&1 || true
mkdir -p repo/services/billing repo/shared/proto && cd repo
for n in invoice payment; do printf 'syntax = "proto3";\n// rev %s\nmessage %s {}\n' "$(rnd)" "$n" > shared/proto/$n.proto; done
echo '공용 proto 정의. 서비스마다 빌드할 때 넣는다.' > shared/proto/README.md
cat > services/billing/app.sh <<'EOF'
#!/bin/sh
cd /app/proto && for f in *.proto; do echo "== $f"; cat "$f"; done
EOF
cat > services/billing/Dockerfile <<'EOF'
FROM alpine:3.19
WORKDIR /app
COPY --from=proto *.proto ./proto/
COPY app.sh .
CMD ["sh", "app.sh"]
EOF
md5sum services/billing/Dockerfile > /tmp/work/.md5_2''')

b.nt('빌드 컨텍스트 밖 공용 폴더를 이름 붙은 컨텍스트로 넣기',
     '모노레포 `/tmp/work/repo` 에서 `services/billing` 을 빌드 컨텍스트로 써서 이미지를 만듭니다. Dockerfile 은 공용 정의 파일을 `COPY --from=proto *.proto ./proto/` 로 가져오는데, '
     '`proto` 는 `services/billing` 바깥의 `shared/proto` 폴더를 뜻합니다. 그대로 빌드하면 실패합니다.\n\n'
     '`billing:1` 이미지를 만들어 실행하면 `shared/proto` 의 `.proto` 파일들이 나오게 하세요. **Dockerfile 은 바꾸지 않고**, `.proto` 파일을 `services/billing` 안으로 **복사하지도 않습니다**'
     '(공용 파일 사본이 서비스마다 생기면 어긋나기 때문입니다).',
     '`COPY --from=이름` 의 이름은 빌드 단계, 이미지, 그리고 **빌드할 때 붙인 이름 있는 컨텍스트**가 될 수 있습니다. '
     '`docker build --build-context 이름=폴더경로 ...` 로 기본 컨텍스트 말고 다른 폴더를 그 이름으로 넘깁니다.',
     "cd /tmp/work/repo/services/billing\ndocker build -t billing:1 .    # proto 이미지를 찾다가 실패한다\n"
     "docker build --build-context proto=../../shared/proto -t billing:1 .\ndocker run --rm billing:1\n\n"
     "# 'COPY ../../shared/proto' 처럼 컨텍스트 밖은 COPY 할 수 없고, 컨텍스트를 repo 전체로 넓히면 보내는 파일이 커진다\n"
     "# 같은 방법으로 '--build-context alpine:3.19=docker-image://사설레지스트리/alpine:3.19' 처럼 FROM 의 이미지를 Dockerfile 수정 없이 바꿔 끼울 수도 있다",
     S2,
     [chk('billing:1 이 shared/proto 의 .proto 파일을 그대로 낸다',
          'cd /tmp/work/repo && md5sum -c /tmp/work/.md5_2 >/dev/null 2>&1 && [ -z "$(find services/billing -name "*.proto")" ] && '
          '[ "$(docker run --rm billing:1)" = "$(cd shared/proto && for f in *.proto; do echo "== $f"; cat "$f"; done)" ]')])

# 3 --no-cache-filter
S3 = setup(r'''docker rmi -f app:2 >/dev/null 2>&1 || true
mkdir -p app && cd app
cat > Dockerfile <<'EOF'
# 1) 오래 걸리는 의존성 빌드(여기서는 6초 기다리는 흉내). 다시 돌리면 결과(빌드 번호)가 바뀐다
FROM alpine:3.19 AS deps
RUN echo "deps-build-$(od -An -N4 -tu4 /dev/urandom | tr -d ' ')" > /opt/deps.txt && sleep 6

# 2) 보안 패치 적용(실제로는 apk upgrade --no-cache). 돌릴 때마다 새 패치 번호가 붙는 흉내
FROM deps AS patch
RUN echo "patch-$(od -An -N4 -tu4 /dev/urandom | tr -d ' ')" > /opt/patch.txt

FROM patch AS app
CMD ["cat", "/opt/deps.txt", "/opt/patch.txt"]
EOF
docker build -q -t app:1 . >/dev/null
docker run --rm app:1 > /tmp/work/.app1
md5sum Dockerfile > /tmp/work/.md5_3''')

b.nt('보안 패치 단계만 캐시 없이 다시 돌리기',
     '`/tmp/work/app` 의 이미지 `app:1` 은 세 단계(`deps` → `patch` → `app`)로 만듭니다. 새 보안 패치가 나와 다시 빌드했는데, 입력이 그대로라 `patch` 단계가 캐시로 넘어가 패치가 적용되지 않았습니다. '
     '`--no-cache` 로 빌드하면 패치는 되지만 오래 걸리는 `deps` 단계까지 다시 돌아 의존성 빌드 결과가 바뀝니다.\n\n'
     '**Dockerfile 을 바꾸지 않고** `app:2` 를 만드세요. `app:2` 는 `deps` 결과(`/opt/deps.txt`)가 `app:1` 과 **같고**, `patch` 단계는 **새로 돌아** `/opt/patch.txt` 가 `app:1` 과 **달라야** 합니다.',
     '`docker run --rm app:1` 이 두 파일을 보여 줍니다. `docker build --help` 에서 캐시를 쓰지 않을 단계를 **이름으로 고르는** 옵션을 찾아보세요.',
     "cd /tmp/work/app\ndocker run --rm app:1\n"
     "docker build -q --no-cache-filter patch -t app:2 .\ndocker run --rm app:2    # deps 줄은 같고 patch 줄만 바뀐다\n\n"
     "# --no-cache-filter 는 고른 단계의 명령만 캐시 없이 다시 돌리고, 그 단계가 딛는 앞 단계(deps)는 캐시를 쓴다. 뒤 단계(app)는 앞이 바뀌었으니 따라서 다시 만들어진다\n"
     "# 단계 이름을 여러 개 줄 수 있다(--no-cache-filter a,b). 이름 없는 단계는 고를 수 없으니 FROM ... AS 이름 으로 이름을 붙여 둔다",
     S3,
     [chk('Dockerfile 이 그대로이고, app:2 의 deps 결과는 app:1 과 같다',
          'cd /tmp/work/app && md5sum -c /tmp/work/.md5_3 >/dev/null 2>&1 && o=$(docker run --rm app:2) && '
          '[ "$(echo "$o" | head -1)" = "$(head -1 /tmp/work/.app1)" ]'),
      chk('app:2 는 patch 단계를 새로 돌렸다',
          'o=$(docker run --rm app:2) && n=$(echo "$o" | sed -n 2p) && [ -n "$n" ] && [ "$n" != "$(sed -n 2p /tmp/work/.app1)" ]')])

# 4 BUILDPLATFORM + TARGETARCH
S4 = setup(r'''docker rmi -f agent:1 >/dev/null 2>&1 || true
mkdir -p tool/dist && cd tool
for a in x86_64 aarch64 armv7l; do printf '#!/bin/sh\necho "agent %s build %s"\n' "$a" "$(rnd)" > dist/agent-$a; done
chmod 755 dist/*
cat > Dockerfile <<'EOF'
FROM alpine:3.19 AS pick
COPY dist/ /dist/
RUN cp /dist/agent-x86_64 /agent && chmod 755 /agent

FROM scratch
COPY --from=pick /agent /agent
EOF
docker build -q -t agent:0 . >/dev/null''')

AG = ("c=$(docker create --platform linux/{p} agent:1 x 2>/dev/null) && o=$(docker cp $c:/agent - 2>/dev/null | tar xO); docker rm $c >/dev/null 2>&1; "
      "[ -n \"$o\" ] && [ \"$o\" = \"$(cat /tmp/work/tool/dist/agent-{f})\" ]")

b.nt('ARM 에뮬레이터 없이 amd64·arm64 이미지를 함께 만들기',
     '`/tmp/work/tool` 의 Dockerfile 은 미리 빌드된 에이전트 바이너리(`dist/agent-x86_64`, `dist/agent-aarch64`, `dist/agent-armv7l`) 중 하나를 골라 빈 이미지(`scratch`)에 넣습니다. '
     '지금은 x86_64 것만 넣으므로 ARM 서버에서는 쓸 수 없습니다.\n\n'
     '`agent:1` 을 **linux/amd64 와 linux/arm64 두 플랫폼을 가진 이미지**로 만드세요. 각 플랫폼 이미지의 `/agent` 는 그 아키텍처용 파일(amd64 → `agent-x86_64`, arm64 → `agent-aarch64`)이어야 합니다. '
     '이 빌드 서버에는 ARM 에뮬레이터(QEMU)가 없어 arm64 이미지 안에서 명령을 돌릴 수 없습니다.',
     '`docker build --platform linux/amd64,linux/arm64 ...` 이 여러 플랫폼을 한 번에 만듭니다. 이때 `RUN` 이 있는 단계는 기본으로 **만들려는 플랫폼**의 베이스 이미지로 돌아 '
     '`exec format error` 가 납니다. `FROM --platform=$BUILDPLATFORM ...` 은 그 단계를 빌드 서버 자신의 플랫폼에서 돌립니다. '
     '`TARGETARCH`(amd64, arm64) 같은 자동 빌드 인자는 단계 안에서 `ARG TARGETARCH` 로 선언해야 값이 보입니다. 결과는 `docker image ls --tree agent:1` 로 봅니다.',
     "cd /tmp/work/tool\ndocker build --platform linux/amd64,linux/arm64 -t agent:1 .    # arm64 단계의 RUN 이 exec format error 로 실패한다\n"
     "cat > Dockerfile <<'EOF'\nFROM --platform=$BUILDPLATFORM alpine:3.19 AS pick\nARG TARGETARCH\nCOPY dist/ /dist/\n"
     "RUN case \"$TARGETARCH\" in amd64) a=x86_64 ;; arm64) a=aarch64 ;; *) echo \"unsupported $TARGETARCH\"; exit 1 ;; esac \\\n    && cp /dist/agent-$a /agent && chmod 755 /agent\n\n"
     "FROM scratch\nCOPY --from=pick /agent /agent\nEOF\n"
     "docker build -q --platform linux/amd64,linux/arm64 -t agent:1 .\ndocker image ls --tree agent:1\n"
     "c=$(docker create --platform linux/arm64 agent:1 x) && docker cp $c:/agent - | tar xO; docker rm $c\n\n"
     "# --platform=$BUILDPLATFORM 없이 FROM alpine 에서 RUN 하면 arm64 alpine 을 받아 돌리려다 'exec /bin/sh: exec format error' 로 실패한다\n"
     "# ARG TARGETARCH 를 빼면 단계 안에서 빈 값이라 case 가 맞지 않는다. Go 같은 언어는 같은 방식으로 GOARCH=$TARGETARCH 를 주어 교차 컴파일한다",
     S4,
     [chk('agent:1 의 amd64 이미지에 x86_64 용 파일이 있다', AG.format(p='amd64', f='x86_64')),
      chk('agent:1 의 arm64 이미지에 aarch64 용 파일이 있다', AG.format(p='arm64', f='aarch64'))])

if __name__ == '__main__':
    preview(b)
