import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1255: 도커 단원 33(이미지와 Dockerfile) 실습 6 — 1145 뒤에 둔다. 실습 4개(퀴즈 없음).
# 근거: 2026-12-15 Jiho "작업 계속 진행하자" / "병렬로 에이전트 돌려서 작업량을 늘려줘"(코디네이터 전달). 단원 33 은 실습 26%.
# 비교한 세트: 11, 485(멀티 스테이지·--target·build-arg·.dockerignore·캐시), 490(COPY 경로·FROM 앞 ARG), 501(STOPSIGNAL·ONBUILD·COPY --chmod·
#   빌드 시크릿·ADD tar), 553(크기·history), 744(캐시 순서·ENTRYPOINT·digest·save/load), 1055(레이어 비밀), 1105(CMD·build -o·COPY --from),
#   1124(build --check·캐시 마운트·Dockerfile 별 ignore·SHELL), 1125(imagetools·--platform), 1139(heredoc·--build-context·--no-cache-filter·
#   BUILDPLATFORM), 1145(SOURCE_DATE_EPOCH·COPY --exclude·ARG 위치·--iidfile), 퀴즈 167·243·218·257·183·247·221·258·187(VOLUME·HEALTHCHECK·ONBUILD).
#   new_sets·migrations·02_content_snapshot 를 grep: buildx bake·docker-bake·ADD --checksum·COPY --parents(cp/mkdir --parents 말고)·type=oci·
#   zstd·force-compression·--annotation·oci-layout 은 어디에도 없다. 겹치지 않게: 빌드 스크립트를 bake 파일로 옮기기, 모노레포에서
#   COPY --parents 로 의존성 목록만 먼저 넣어 캐시 살리기, 내려받는 파일을 ADD --checksum 으로 고정하기, zstd OCI 레이아웃 tar 와
#   manifest annotation 으로 납품하기를 다룬다. (빌드 캐시 크기 줄이기는 containerd 저장소에서 캐시가 이미지와 공유돼 결과가 흐려 뺐다.)
# 샌드박스 docker(dind, docker 29.x, containerd 이미지 저장소, buildx 0.39·bake 내장, Dockerfile 프런트엔드 1.29, busybox 셸·nc, httpd 없음).
# dt-b 에서 확인한 것(2026-12-15): COPY --parents 는 # syntax 줄 없이 됐다. ADD http://… 는 BuildKit 이 dind 의 망에서 받아 127.0.0.1 의
#   nc 서버에 닿았다(RUN 안에서는 그 주소가 컨테이너 자신이라 못 닿는다). ADD 로 받은 파일 권한은 600 이었다. --checksum 을 준 ADD 는
#   서버 파일이 바뀌어도 캐시가 있으면(--no-cache 로도) 예전 내용으로 성공했고, docker builder prune -af 뒤에 digest mismatch 로 실패했다.
#   type=oci 출력에 compression=zstd 만 주면 이미 있던 레이어(알파인 등)는 gzip 그대로였고 force-compression=true 를 더해야 전부 zstd 였다.
#   단일 플랫폼 출력에 index: annotation 을 주면 "index annotations not supported for single platform export" 로 실패, 기본(manifest)은 됐다.
#   그 tar 는 docker load 로 다시 읽혔다. 정답·기준값은 /tmp/work/.* (위협 모델 안).

def put(path, text):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"

PRE = ("docker rm -f -v $(docker ps -aq) >/dev/null 2>&1; rm -rf /tmp/work /tmp/chk; mkdir -p /tmp/work; "
       "docker image inspect alpine:3.19 >/dev/null 2>&1 || docker pull -q alpine:3.19 >/dev/null 2>&1; true\n")

def setup(body):
    return PRE + put('/tmp/work/.s.sh', 'set -e\ncd /tmp/work\nrnd() { od -An -N4 -tu4 /dev/urandom | tr -d " "; }\n' + body) + ' && sh /tmp/work/.s.sh; rc=$?; rm -f /tmp/work/.s.sh; exit $rc'

RID = 't=c$(od -An -N4 -tu4 /dev/urandom | tr -d " ")'

b = SetBuilder(1255, '이미지와 Dockerfile 손연습 6: 빌드 스크립트를 bake 파일로, 모노레포 의존성 캐시(COPY --parents), 내려받는 파일 고정(ADD --checksum), zstd OCI 이미지 납품',
               '빌드를 정리하고 지키는 BuildKit 기능을 더 연습합니다. docker build 를 여러 번 부르던 스크립트를 docker-bake.hcl 로 옮기고, 모노레포에서 소스만 바뀐 빌드가 '
               '의존성 설치를 다시 돌지 않게 하고, 빌드 중에 내려받는 파일이 바뀌면 빌드가 멈추게 하고, 이미지를 zstd 레이어의 OCI 파일로 만들어 넘깁니다.',
               'docker', '도커', 33, 0, '🧰',
               [{"title": "Docker: Bake", "url": "https://docs.docker.com/build/bake/"},
                {"title": "Dockerfile reference: COPY --parents", "url": "https://docs.docker.com/reference/dockerfile/#copy---parents"},
                {"title": "Dockerfile reference: ADD --checksum", "url": "https://docs.docker.com/reference/dockerfile/#add---checksum"},
                {"title": "Docker: Exporters (OCI, compression)", "url": "https://docs.docker.com/build/exporters/oci-docker/"}], 1255)
b.use_case = '여러 이미지 빌드를 파일 하나로 관리하고, 모노레포 빌드를 빠르게 하고, 빌드 중 내려받는 파일이 몰래 바뀌는 것을 막고, 이미지를 정해진 규격의 파일로 납품할 수 있어요.'

# 1 bake
S1 = setup(r'''mkdir -p shop/tools && cd shop
R="kr$(( $(rnd) % 8 + 1 ))"; Q="orders-$(( $(rnd) % 90 + 10 ))"
cat > Dockerfile <<'EOF'
FROM alpine:3.19 AS base
ARG REGION
ARG RELEASE=dev
RUN echo "region=$REGION release=$RELEASE" > /etc/shop.conf

FROM base AS api
CMD ["sh", "-c", "echo api; cat /etc/shop.conf"]

FROM base AS worker
ARG QUEUE
RUN echo "queue=$QUEUE" >> /etc/shop.conf
CMD ["sh", "-c", "echo worker; cat /etc/shop.conf"]
EOF
cat > tools/migrate.Dockerfile <<'EOF'
FROM alpine:3.19
ARG REGION
COPY schema.sql /schema.sql
RUN echo "migrate region=$REGION" > /etc/migrate.conf
CMD ["sh", "-c", "cat /etc/migrate.conf /schema.sql"]
EOF
printf 'CREATE TABLE orders_%s (id INT);\n' "$(rnd)" > tools/schema.sql
cat > build.sh <<EOF
#!/bin/sh
# 사용법: TAG=1.2.3 sh build.sh          -> shop-api, shop-worker 이미지
#         TAG=1.2.3 sh build.sh migrate  -> shop-migrate 이미지(DB 를 바꿀 때만)
cd "\$(dirname "\$0")"
TAG=\${TAG:-dev}
if [ "\$1" = migrate ]; then
  docker build -f tools/migrate.Dockerfile --build-arg REGION=$R -t shop-migrate:\$TAG tools
  exit
fi
docker build --target api --build-arg REGION=$R --build-arg RELEASE=\$TAG -t shop-api:\$TAG .
docker build --target worker --build-arg REGION=$R --build-arg RELEASE=\$TAG --build-arg QUEUE=$Q -t shop-worker:\$TAG .
EOF
TAG=ref0 sh build.sh >/dev/null 2>&1 && TAG=ref0 sh build.sh migrate >/dev/null 2>&1
for i in api worker migrate; do docker run --rm shop-$i:ref0 > /tmp/work/.o1_$i; done
docker rmi shop-api:ref0 shop-worker:ref0 shop-migrate:ref0 >/dev/null
echo "$R" > /tmp/work/.r1
md5sum build.sh Dockerfile tools/migrate.Dockerfile tools/schema.sql > /tmp/work/.md5_1''')

# 출력에서 태그와 지역을 기준값으로 바꿔 비교한다: same <이미지> <기준 파일> <지역>
SAME1 = ('same() { [ "$(docker run --rm "$1" 2>/dev/null | sed "s/$t/ref0/g; s/region=$3/region=$(cat /tmp/work/.r1)/")" = "$(cat /tmp/work/.o1_$2)" ]; }; ')
CLEAN1 = 'r=$?; docker rmi shop-api:$t shop-worker:$t shop-migrate:$t >/dev/null 2>&1; exit $r'

b.nt('docker build 를 여러 번 부르는 스크립트를 bake 파일로',
     '`/tmp/work/shop/build.sh` 는 `docker build` 를 인자만 바꿔 여러 번 부릅니다. 지역(`REGION`)이 줄마다 반복되고, 이미지가 늘 때마다 줄이 늘어납니다. '
     '같은 일을 `docker buildx bake` 로 하도록 `/tmp/work/shop/docker-bake.hcl` 을 만드세요.\n\n'
     '1. `TAG=1.2.3 docker buildx bake` 는 `TAG=1.2.3 sh build.sh` 처럼 `shop-api:1.2.3`, `shop-worker:1.2.3` **두 개만** 만든다(`shop-migrate` 는 만들지 않는다).\n'
     '2. `TAG=1.2.3 docker buildx bake migrate` 는 `TAG=1.2.3 sh build.sh migrate` 처럼 `shop-migrate:1.2.3` 을 만든다.\n'
     '3. 만든 이미지를 실행한 출력이 `build.sh` 로 만든 것과 같다. `TAG` 를 안 주면 `dev`.\n'
     '4. 지역은 bake 파일 **한 곳**에 두고, `REGION=kr9 docker buildx bake ...` 처럼 바꿔 줄 수 있다(기본값은 `build.sh` 에 쓰인 값).\n\n'
     '`build.sh`, Dockerfile 들, `tools/schema.sql` 은 바꾸지 않습니다.',
     'bake 파일에서 `target "이름" { ... }` 하나가 `docker build` 한 번입니다. 안에 `context`, `dockerfile`(context 기준 경로), `target`, `args = { 이름 = "값" }`, `tags = [...]` 를 씁니다. '
     '`variable "TAG" { default = "dev" }` 로 선언한 변수는 같은 이름의 환경 변수로 바뀌고 `"shop-api:${TAG}"` 처럼 씁니다. '
     '이름 없이 `docker buildx bake` 하면 `group "default" { targets = [...] }` 를 빌드합니다. 공통 값은 `target "_common"` 을 만들고 `inherits = ["_common"]` 로 물려받을 수 있습니다. '
     '`docker buildx bake --print 대상` 은 빌드하지 않고 풀어 쓴 설정을 JSON 으로 보여 줍니다.',
     "cd /tmp/work/shop\ncat build.sh\n"
     "R=$(sed -n 's/.*--build-arg REGION=\\([^ ]*\\) .*/\\1/p' build.sh | head -1); Q=$(sed -n 's/.*--build-arg QUEUE=\\([^ ]*\\) .*/\\1/p' build.sh)\n"
     "cat > docker-bake.hcl <<EOF\n"
     "variable \"TAG\" { default = \"dev\" }\nvariable \"REGION\" { default = \"$R\" }\n\n"
     "group \"default\" { targets = [\"api\", \"worker\"] }\n\n"
     "target \"_common\" { args = { REGION = \"\\${REGION}\" } }\n\n"
     "target \"api\" {\n  inherits = [\"_common\"]\n  target = \"api\"\n  args = { RELEASE = \"\\${TAG}\" }\n  tags = [\"shop-api:\\${TAG}\"]\n}\n\n"
     "target \"worker\" {\n  inherits = [\"_common\"]\n  target = \"worker\"\n  args = { RELEASE = \"\\${TAG}\", QUEUE = \"$Q\" }\n  tags = [\"shop-worker:\\${TAG}\"]\n}\n\n"
     "target \"migrate\" {\n  inherits = [\"_common\"]\n  context = \"tools\"\n  dockerfile = \"migrate.Dockerfile\"\n  tags = [\"shop-migrate:\\${TAG}\"]\n}\nEOF\n"
     "docker buildx bake --print >/dev/null && TAG=1.2.3 docker buildx bake && docker run --rm shop-worker:1.2.3\n"
     "TAG=1.2.3 docker buildx bake migrate && docker run --rm shop-migrate:1.2.3\n\n"
     "# inherits 로 물려받은 args 는 대상의 args 와 합쳐진다(api 는 _common 의 REGION 과 자기 RELEASE 를 함께 받는다)\n"
     "# REGION 변수 하나만 바꾸면 세 대상이 모두 따라온다. build.sh 처럼 줄마다 지역을 쓰면 바꿀 때 빠뜨리기 쉽다",
     S1,
     [chk('build.sh 등이 그대로이고, TAG 를 주고 bake 하면 api·worker 만 같은 출력으로 만든다',
          'cd /tmp/work/shop && md5sum -c /tmp/work/.md5_1 >/dev/null 2>&1 && [ -f docker-bake.hcl ] && ' + RID + ' && ' + SAME1 +
          'TAG=$t docker buildx bake >/dev/null 2>&1 && same shop-api:$t api "$(cat /tmp/work/.r1)" && same shop-worker:$t worker "$(cat /tmp/work/.r1)" && '
          '! docker image inspect shop-migrate:$t >/dev/null 2>&1; ' + CLEAN1),
      chk('TAG 를 주고 bake migrate 하면 shop-migrate 를 같은 출력으로 만든다',
          'cd /tmp/work/shop && ' + RID + ' && ' + SAME1 +
          'TAG=$t docker buildx bake migrate >/dev/null 2>&1 && same shop-migrate:$t migrate "$(cat /tmp/work/.r1)"; ' + CLEAN1),
      chk('REGION 을 주면 세 이미지 모두 그 지역으로 빌드된다',
          'cd /tmp/work/shop && ' + RID + ' && g="zz$(od -An -N2 -tu2 /dev/urandom | tr -d " ")" && ' + SAME1 +
          'REGION=$g TAG=$t docker buildx bake >/dev/null 2>&1 && REGION=$g TAG=$t docker buildx bake migrate >/dev/null 2>&1 && '
          'docker run --rm shop-api:$t | grep -q "region=$g " && same shop-api:$t api $g && same shop-worker:$t worker $g && same shop-migrate:$t migrate $g; ' + CLEAN1)])

# 2 COPY --parents
S2 = setup(r'''mkdir -p mono && cd mono
for p in auth billing search; do
  mkdir -p packages/$p
  printf '%s-lib==%s.%s\ncommon-log==1.%s\n' "$p" "$(( $(rnd) % 9 + 1 ))" "$(( $(rnd) % 20 ))" "$(( $(rnd) % 5 ))" > packages/$p/deps.txt
  printf 'echo "%s service v%s"\n' "$p" "$(( $(rnd) % 50 ))" > packages/$p/main.sh
done
cat > Dockerfile <<'EOF'
FROM alpine:3.19
WORKDIR /src
COPY packages/ packages/
# 의존성 설치(오래 걸리는 흉내): 모든 패키지의 deps.txt 를 모아 잠금 파일을 만든다. 다시 돌면 build 번호가 바뀐다
RUN echo "build $(od -An -N4 -tu4 /dev/urandom | tr -d ' ')" > /opt/deps.lock && cat packages/*/deps.txt | sort -u >> /opt/deps.lock && sleep 4
CMD ["sh", "-c", "tail -n +2 /opt/deps.lock; for m in packages/*/main.sh; do sh $m; done"]
EOF
docker build -q -t mono:0 . >/dev/null
docker run --rm mono:0 > /tmp/work/.out2
grep '^RUN echo "build' Dockerfile > /tmp/work/.run2
find packages -type f | sort | xargs md5sum > /tmp/work/.md5_2''')

GUARD2 = ('cd /tmp/work/mono && md5sum -c /tmp/work/.md5_2 >/dev/null 2>&1 && [ "$(find packages -type f | wc -l)" = "$(wc -l < /tmp/work/.md5_2)" ] && '
          'grep -qxF "$(cat /tmp/work/.run2)" Dockerfile')
LOCK2 = 'docker run --rm --entrypoint cat mono:chk /opt/deps.lock'

b.nt('모노레포: 소스만 바뀌면 의존성 설치를 다시 돌지 않게',
     '`/tmp/work/mono` 는 `packages/<이름>/` 아래 `deps.txt`(의존성 목록)와 `main.sh`(소스)가 있는 모노레포입니다. Dockerfile 이 `packages/` 를 통째로 복사한 뒤 '
     '의존성 설치(`RUN echo "build ..." ... && sleep 4`)를 하므로, 어느 패키지의 `main.sh` 한 줄만 고쳐도 설치가 처음부터 다시 돕니다.\n\n'
     'Dockerfile 을 고쳐 다음을 맞추세요.\n\n'
     '1. `main.sh` 만 바뀐 빌드에서는 설치 단계가 **캐시로 넘어간다**(`/opt/deps.lock` 이 그대로). 바뀐 소스는 이미지에 들어간다.\n'
     '2. `deps.txt` 가 바뀌거나 **새 패키지 폴더**(`packages/새이름/deps.txt`)가 생기면 Dockerfile 을 고치지 않아도 설치가 다시 돌아 잠금 파일에 반영된다.\n'
     '3. 이미지를 실행한 출력은 지금(`mono:0`)과 같다.\n\n'
     '설치 `RUN` 줄과 `packages/` 는 바꾸지 않습니다.',
     '설치 전에 `deps.txt` 들만 먼저 넣으면 됩니다. 그런데 `COPY packages/*/deps.txt ./` 처럼 쓰면 폴더 구조가 사라지고 같은 이름 파일이 서로 덮어씁니다. '
     '패키지마다 COPY 줄을 쓰면 새 패키지가 생길 때 빠뜨립니다. `COPY --parents 원본패턴 대상` 은 원본 경로의 폴더 구조를 대상 아래에 그대로 살려 복사합니다. '
     '`docker build --progress=plain .` 에서 설치 단계에 `CACHED` 가 붙는지 봅니다.',
     "cd /tmp/work/mono\n"
     "cat > Dockerfile <<'EOF'\nFROM alpine:3.19\nWORKDIR /src\nCOPY --parents packages/*/deps.txt ./\n"
     "# 의존성 설치(오래 걸리는 흉내): 모든 패키지의 deps.txt 를 모아 잠금 파일을 만든다. 다시 돌면 build 번호가 바뀐다\n"
     "RUN echo \"build $(od -An -N4 -tu4 /dev/urandom | tr -d ' ')\" > /opt/deps.lock && cat packages/*/deps.txt | sort -u >> /opt/deps.lock && sleep 4\n"
     "COPY packages/ packages/\n"
     "CMD [\"sh\", \"-c\", \"tail -n +2 /opt/deps.lock; for m in packages/*/main.sh; do sh $m; done\"]\nEOF\n"
     "docker build -q -t mono:1 . && docker run --rm mono:1\n"
     "echo 'echo patched' >> packages/auth/main.sh && docker build --progress=plain -t mono:1 . 2>&1 | grep -E 'CACHED|RUN echo'    # 설치 단계가 CACHED\n"
     "sed -i '$d' packages/auth/main.sh\n\n"
     "# COPY --parents packages/*/deps.txt ./ 는 /src/packages/auth/deps.txt 처럼 경로를 살린다(없이 쓰면 /src/deps.txt 하나로 겹친다)\n"
     "# 뒤의 COPY packages/ 가 deps.txt 를 다시 넣어도 내용이 같으니 결과는 같다",
     S2,
     [chk('설치 RUN 줄과 packages/ 가 그대로이고, 출력이 전과 같다',
          GUARD2 + ' && docker build -q -t mono:chk . >/dev/null 2>&1 && [ "$(docker run --rm mono:chk)" = "$(cat /tmp/work/.out2)" ]'),
      chk('main.sh 만 바꾼 빌드는 설치를 다시 돌지 않고, 바뀐 소스는 들어간다',
          GUARD2 + ' && cp packages/billing/main.sh /tmp/work/.m2 && docker build -q -t mono:chk . >/dev/null 2>&1 && a=$(' + LOCK2 + ') && '
          'w="patched-$(od -An -N4 -tu4 /dev/urandom | tr -d " ")" && echo "echo $w" >> packages/billing/main.sh && '
          'docker build -q -t mono:chk . >/dev/null 2>&1; r=1; [ -n "$a" ] && [ "$(' + LOCK2 + ')" = "$a" ] && docker run --rm mono:chk | grep -qx "$w" && r=0; '
          'cp /tmp/work/.m2 packages/billing/main.sh; exit $r'),
      chk('새 패키지의 deps.txt 가 생기면 설치가 다시 돌아 잠금 파일에 들어간다',
          GUARD2 + ' && n="zz$(od -An -N4 -tu4 /dev/urandom | tr -d " ")" && mkdir -p packages/$n && echo "$n-lib==0.1" > packages/$n/deps.txt && '
          'echo "echo $n" > packages/$n/main.sh && docker build -q -t mono:chk . >/dev/null 2>&1; r=1; '
          + LOCK2 + ' | grep -qx "$n-lib==0.1" && r=0; rm -rf packages/$n; exit $r')])

# 3 ADD --checksum
SRV = r'''#!/bin/sh
read -r m p v
while read -r l; do l=$(printf %s "$l" | tr -d '\r'); [ -z "$l" ] && break; done
f=/tmp/work/.srv/www/${p#/}
case "$p" in *..*) f=/nonexistent;; esac
if [ -f "$f" ]; then printf 'HTTP/1.0 200 OK\r\nContent-Length: %s\r\nContent-Type: application/octet-stream\r\n\r\n' $(wc -c < "$f"); cat "$f"
else printf 'HTTP/1.0 404 Not Found\r\nContent-Length: 0\r\n\r\n'; fi
'''
START = ('nc -z 127.0.0.1 18080 2>/dev/null || { setsid nc -lk -s 127.0.0.1 -p 18080 -e /tmp/work/.srv/srv.sh </dev/null >/dev/null 2>&1 & '
         'for i in 1 2 3 4 5 6 7 8 9 10; do nc -z 127.0.0.1 18080 2>/dev/null && break; sleep 0.3; done; }')

S3 = setup(r'''docker rmi -f tool:1 >/dev/null 2>&1 || true
mkdir -p .srv/www tool
''' + put('/tmp/work/.srv/srv.sh', SRV) + r'''
chmod 755 .srv/srv.sh
''' + START + r'''
V="1.$(( $(rnd) % 9 + 1 )).$(( $(rnd) % 10 ))"
for o in 1.0.0 "$V"; do printf '#!/bin/sh\necho "kubetool %s (build %s)"\n' "$o" "$(rnd)" > .srv/www/kubetool-$o.sh; done
( cd .srv/www && sha256sum kubetool-*.sh > SHA256SUMS )
cd tool
cat > Dockerfile <<EOF
FROM alpine:3.19
ADD http://127.0.0.1:18080/kubetool-$V.sh /usr/local/bin/kubetool
RUN chmod 755 /usr/local/bin/kubetool
CMD ["kubetool"]
EOF
docker build -q -t tool:1 . >/dev/null
docker run --rm tool:1 > /tmp/work/.out3
echo "$V" > /tmp/work/.v3
( cd /tmp/work/.srv/www && md5sum * ) > /tmp/work/.md5_3''')

T3 = 'cd /tmp/work/tool && ' + START + ' && v=$(cat /tmp/work/.v3) && grep -q "http://127.0.0.1:18080/kubetool-$v.sh" Dockerfile && '

b.nt('빌드 중에 내려받는 파일이 바뀌면 빌드를 멈추기',
     '`/tmp/work/tool/Dockerfile` 은 사내 배포 서버(`http://127.0.0.1:18080/`)에서 `kubetool` 을 `ADD` 로 받아 이미지에 넣습니다. 서버에는 공개된 해시 목록 '
     '`http://127.0.0.1:18080/SHA256SUMS` 도 있습니다. 누가 서버의 파일을 바꿔치기해도 지금은 아무 경고 없이 그 파일이 이미지에 들어갑니다.\n\n'
     'Dockerfile 을 고쳐, 받은 파일이 `SHA256SUMS` 에 적힌 해시와 **다르면 빌드가 실패**하게 하세요.\n\n'
     '- 같은 주소에서 받고, 이미지를 실행한 출력은 지금(`tool:1`)과 같아야 합니다.\n'
     '- 서버의 파일(`/tmp/work/.srv/`)은 바꾸지 않습니다.',
     '`ADD --checksum=sha256:<64자리> URL 대상` 은 받은 내용의 해시가 다르면 빌드를 멈춥니다. 해시는 `wget -qO- http://127.0.0.1:18080/SHA256SUMS` 에서 고릅니다. '
     'URL 로 받은 파일 권한은 실행 권한이 없으니 `--chmod=755` 를 같이 주거나 `RUN chmod` 를 둡니다. '
     '바꿔치기를 흉내 내 확인할 때는 조심하세요. 해시를 준 `ADD` 는 그 해시의 내용이 빌드 캐시에 있으면 다시 받지 않습니다(이 서버에서는 `--no-cache` 로도 그랬습니다). '
     '`docker builder prune -af` 로 캐시를 지운 뒤 빌드해야 실제로 받아 비교합니다.',
     "cd /tmp/work/tool\nV=$(sed -n 's/.*kubetool-\\(.*\\)\\.sh .*/\\1/p' Dockerfile)\n"
     "S=$(wget -qO- http://127.0.0.1:18080/SHA256SUMS | grep \" kubetool-$V.sh$\" | cut -d' ' -f1); echo $V $S\n"
     "cat > Dockerfile <<EOF\nFROM alpine:3.19\nADD --checksum=sha256:$S --chmod=755 http://127.0.0.1:18080/kubetool-$V.sh /usr/local/bin/kubetool\nCMD [\"kubetool\"]\nEOF\n"
     "docker build -q -t tool:2 . && docker run --rm tool:2\n\n"
     "# 바꿔치기 흉내(확인 후 되돌린다):\n"
     "# cp /tmp/work/.srv/www/kubetool-$V.sh /tmp/k; echo 'echo pwned' >> /tmp/work/.srv/www/kubetool-$V.sh\n"
     "# docker builder prune -af; docker build .    # digest mismatch 로 실패\n"
     "# cp /tmp/k /tmp/work/.srv/www/kubetool-$V.sh\n"
     "# 해시는 받는 쪽이 따로 믿을 수 있는 곳(릴리스 노트, 서명된 목록)에서 가져와야 의미가 있다. 같은 서버의 목록은 서버째 털리면 함께 바뀐다",
     S3,
     [chk('같은 주소에서 받고, 캐시 없이 빌드한 이미지의 출력이 전과 같으며, 서버 파일이 그대로다',
          T3 + '( cd /tmp/work/.srv/www && md5sum -c /tmp/work/.md5_3 >/dev/null 2>&1 ) && docker builder prune -af >/dev/null 2>&1 && '
          'docker build -q -t tool:chk . >/dev/null 2>&1 && [ "$(docker run --rm tool:chk)" = "$(cat /tmp/work/.out3)" ]'),
      chk('서버의 kubetool 을 바꿔치기하면 캐시 없는 빌드가 실패한다',
          T3 + 'f=/tmp/work/.srv/www/kubetool-$v.sh && cp $f /tmp/work/.k3 && echo "echo pwned" >> $f && docker builder prune -af >/dev/null 2>&1; '
          'docker build -q -t tool:bad . >/dev/null 2>&1; b=$?; cp /tmp/work/.k3 $f; docker rmi tool:bad >/dev/null 2>&1; [ $b -ne 0 ]')])

# 4 zstd OCI
S4 = setup(r'''mkdir -p agent/out && cd agent
echo "3.$(( $(rnd) % 20 )).$(( $(rnd) % 10 ))" > VERSION
printf '#!/bin/sh\necho "edge-agent $(cat /VERSION) node-key %s"\n' "$(rnd)" > agent.sh
cat > Dockerfile <<'EOF'
FROM alpine:3.19
COPY VERSION /VERSION
COPY agent.sh /agent.sh
CMD ["sh", "/agent.sh"]
EOF
cat > ship.sh <<'EOF'
#!/bin/sh
# 엣지 장비로 보낼 이미지 파일을 out/agent-<버전>.tar 로 만든다
cd "$(dirname "$0")"
V=$(cat VERSION)
docker build -t edge/agent:$V .
docker save edge/agent:$V -o out/agent-$V.tar
EOF
sh ship.sh >/dev/null 2>&1
docker run --rm edge/agent:$(cat VERSION) > /tmp/work/.out4
md5sum Dockerfile agent.sh > /tmp/work/.md5_4''')

# ship.sh 를 새 버전으로 돌리고 결과 tar 를 /tmp/chk 에 푼다. 끝나면 VERSION 을 되돌린다
SHIP4 = ('cd /tmp/work/agent && md5sum -c /tmp/work/.md5_4 >/dev/null 2>&1 && cp VERSION /tmp/work/.v4 && v="7.$(od -An -N2 -tu2 /dev/urandom | tr -d " ").1" && '
         'echo $v > VERSION && rm -f out/agent-$v.tar && sh ship.sh >/dev/null 2>&1; cp /tmp/work/.v4 VERSION; '
         'rm -rf /tmp/chk && mkdir -p /tmp/chk && tar xf out/agent-$v.tar -C /tmp/chk 2>/dev/null && [ -f /tmp/chk/oci-layout ] && [ -f /tmp/chk/index.json ] && '
         'm=$(grep -o "application/vnd.oci.image.manifest.v1+json\\",\\"digest\\":\\"sha256:[0-9a-f]*" /tmp/chk/index.json | head -1 | sed "s/.*sha256://") && '
         '[ -n "$m" ] && M=/tmp/chk/blobs/sha256/$m && ')
END4 = '; r=$?; rm -rf /tmp/chk; rm -f /tmp/work/agent/out/agent-$v.tar; docker rmi edge/agent:$v >/dev/null 2>&1; exit $r'

b.nt('엣지 장비 납품: zstd 레이어의 OCI 이미지 파일과 버전 annotation',
     '`/tmp/work/agent/ship.sh` 는 이미지를 빌드해 `docker save` 로 `out/agent-<버전>.tar` 를 만듭니다. 받는 쪽 엣지 장비의 납품 규격이 바뀌었습니다.\n\n'
     '`ship.sh` 를 고쳐, 실행하면 `out/agent-<VERSION 내용>.tar` 가 다음을 만족하게 하세요.\n\n'
     '1. OCI 이미지 레이아웃 tar 다(`oci-layout`, `index.json`, `blobs/` 가 있다).\n'
     '2. 이미지의 **모든 레이어**(알파인 베이스 레이어 포함)가 zstd 로 압축돼 있다(manifest 의 레이어 mediaType 이 `...tar+zstd`).\n'
     '3. 이미지 manifest 에 annotation `org.opencontainers.image.version=<VERSION 내용>` 이 있다.\n'
     '4. 그 파일을 `docker load -i` 로 읽으면 `edge/agent:<VERSION 내용>` 이 생기고, 실행한 출력은 지금 이미지와 버전 말고는 같다.\n\n'
     '`Dockerfile` 과 `agent.sh` 는 바꾸지 않습니다.',
     '`docker build` 의 출력 대상을 `--output type=oci,dest=파일,name=이름:태그` 로 주면 이미지 저장소를 거치지 않고 OCI 레이아웃 tar 를 바로 씁니다. '
     '압축은 같은 `--output` 에 `compression=zstd` 를 더하는데, 이것만으로는 이미 있던 레이어(베이스 이미지)는 원래 압축(gzip) 그대로일 수 있습니다. '
     '`docker build --help` 와 BuildKit 출력 옵션 문서에서 **이미 있는 레이어도 다시 압축하게** 하는 옵션을 찾아보세요. '
     'manifest annotation 은 `--annotation 키=값` 입니다. 확인: `tar xf 파일 -C 폴더` 후 `index.json` 에서 manifest digest 를 찾아 `blobs/sha256/<digest>` 를 봅니다.',
     "cd /tmp/work/agent\n"
     "cat > ship.sh <<'EOF'\n#!/bin/sh\n# 엣지 장비로 보낼 이미지 파일을 out/agent-<버전>.tar 로 만든다\ncd \"$(dirname \"$0\")\"\nV=$(cat VERSION)\n"
     "docker build --annotation org.opencontainers.image.version=$V \\\n"
     "  --output type=oci,dest=out/agent-$V.tar,name=edge/agent:$V,compression=zstd,force-compression=true .\nEOF\n"
     "sh ship.sh && V=$(cat VERSION) && mkdir -p /tmp/o && tar xf out/agent-$V.tar -C /tmp/o && cat /tmp/o/index.json\n"
     "grep -o 'tar+[a-z]*' /tmp/o/blobs/sha256/* | sort | uniq -c\n"
     "docker rmi edge/agent:$V; docker load -i out/agent-$V.tar && docker run --rm edge/agent:$V\n\n"
     "# compression=zstd 만 주면 이 서버에서는 알파인 레이어가 gzip 으로 남았다. force-compression=true 가 이미 있는 레이어도 다시 압축한다\n"
     "# 이 이미지는 단일 플랫폼이라 index 수준 annotation(index:키=값)은 거부되고, 기본인 manifest 수준만 된다",
     S4,
     [chk('ship.sh 가 만든 파일이 OCI 레이아웃이고 레이어가 모두 zstd 다',
          SHIP4 + 'n=$(grep -o "application/vnd.oci.image.layer.v1.tar[+a-z]*" $M | wc -l) && [ "$n" -ge 3 ] && '
          '[ "$(grep -o "application/vnd.oci.image.layer.v1.tar+zstd\\"" $M | wc -l)" = "$n" ] && '
          'for d in $(grep -A1 "image.layer.v1.tar" $M | grep -o "sha256:[0-9a-f]*" | sed "s/sha256://"); do '
          '[ "$(head -c4 /tmp/chk/blobs/sha256/$d | od -An -tx1 | tr -d " ")" = "28b52ffd" ] || n=0; done && [ "$n" -ge 3 ]' + END4),
      chk('manifest 에 version annotation 이 있다',
          SHIP4 + 'tr -d " \\n" < $M | grep -q "\\"annotations\\":{[^}]*\\"org.opencontainers.image.version\\":\\"$v\\""' + END4),
      chk('docker load 로 읽혀 edge/agent:<버전> 이 생기고 출력이 같다',
          SHIP4 + 'docker rmi edge/agent:$v >/dev/null 2>&1; docker load -i out/agent-$v.tar >/dev/null 2>&1 && '
          '[ "$(docker run --rm edge/agent:$v | sed "s/ $v / X /")" = "$(sed "s/ $(cat /tmp/work/.v4) / X /" /tmp/work/.out4)" ]' + END4)])

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    1: '''cd /tmp/work/shop

# 이미지마다 --target, --build-arg, -t, 폴더를 본다
cat build.sh

''' + EX + '''# docker build 한 줄이 target 하나가 된다. REGION 과 QUEUE 값은 build.sh 에서 읽은 것이다
cat > docker-bake.hcl <<'EOF'
variable "TAG" { default = "dev" }
variable "REGION" { default = "kr4" }

group "default" { targets = ["api", "worker"] }

target "api" {
  target = "api"
  args = { REGION = "${REGION}", RELEASE = "${TAG}" }
  tags = ["shop-api:${TAG}"]
}

target "worker" {
  target = "worker"
  args = { REGION = "${REGION}", RELEASE = "${TAG}", QUEUE = "orders-12" }
  tags = ["shop-worker:${TAG}"]
}

target "migrate" {
  context = "tools"
  dockerfile = "migrate.Dockerfile"
  args = { REGION = "${REGION}" }
  tags = ["shop-migrate:${TAG}"]
}
EOF

# 만들어 보고 출력을 확인한다
TAG=1.2.3 docker buildx bake
docker run --rm shop-worker:1.2.3
TAG=1.2.3 docker buildx bake migrate
docker run --rm shop-migrate:1.2.3

# variable 은 같은 이름의 환경 변수가 있으면 그 값을 쓴다. REGION 하나만 바꾸면 세 이미지가 모두 따라온다. 대상이 많아지면 inherits 로 공통 부분을 묶을 수 있다''',
    3: '''cd /tmp/work/tool

# 어떤 파일을 받는지, 그 파일의 해시가 무엇인지 본다
cat Dockerfile
wget -qO- http://127.0.0.1:18080/SHA256SUMS

''' + EX + '''# ADD 에 --checksum=sha256:해시 를 더한다
cat > Dockerfile <<'EOF'
FROM alpine:3.19
ADD --checksum=sha256:d04d0c1d25efb89ff3e467c37cb4feab34c839443fd22bfcca7c945c9ad73133 http://127.0.0.1:18080/kubetool-1.3.6.sh /usr/local/bin/kubetool
RUN chmod 755 /usr/local/bin/kubetool
CMD ["kubetool"]
EOF
docker build -q -t tool:2 .
docker run --rm tool:2

# 받은 파일의 해시가 다르면 digest mismatch 로 빌드가 멈춘다
# 해시는 받는 쪽이 따로 믿을 수 있는 곳(릴리스 노트, 서명된 목록)에서 가져와야 의미가 있다. 같은 서버의 목록은 서버째 털리면 함께 바뀐다''',
})

if __name__ == '__main__':
    preview(b)
