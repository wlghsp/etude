import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1285: 도커 단원 33(이미지와 Dockerfile) 실습 8 — 1273 뒤에 둔다. 실습 4개(퀴즈 없음).
# 근거: 2026-12-15 Jiho "작업 계속 진행하자" / "병렬로 에이전트 돌려서 작업량을 늘려줘"(코디네이터 전달). 단원 33 은 실습 29.2%.
# 비교한 세트: 11, 485(멀티 스테이지·--target·build-arg·ARG→ENV·.dockerignore·캐시·RUN 합치기·-f), 490(COPY 경로·FROM 앞 ARG),
#   501(--target·STOPSIGNAL·ONBUILD·COPY --chmod·ADD tar·EXPOSE·commit --change·빌드 시크릿), 553(크기·history·같은 RUN 에서 캐시 지우기·
#   멀티 스테이지로 도구 빼기·비루트 chown), 744(캐시 순서·*.log 하위 폴더·ENTRYPOINT·빌드 인자 비밀·save/load·digest·라벨 정리),
#   755(최종 설정 읽기), 1055(레이어에 남은 비밀·공유 레이어 세기), 1105(셸 형식 CMD·build -o·COPY --from 이미지·RootFS 레이어로 베이스 가리기·
#   exec "$@"·FROM 앞 ARG), 1124(build --check·캐시 마운트·Dockerfile 별 ignore·SHELL pipefail), 1125(레지스트리 빌드 캐시), 1139(heredoc·
#   --build-context·--no-cache-filter·BUILDPLATFORM), 1145(SOURCE_DATE_EPOCH·COPY --exclude 로 테스트 파일 빼기·ARG 위치·--iidfile),
#   1255(bake·COPY --parents·ADD --checksum·zstd OCI), 1273(한 줄 ENV·ENTRYPOINT 가 지운 CMD·HEALTHCHECK·빌드 프록시), 1263·1264(실행 쪽 권한·마운트),
#   퀴즈 167·243·218·257·183·247·221·258(.dockerignore 의 ! 는 개념 문항뿐). new_sets·migrations·02_content_snapshot 를 grep 한 결과
#   'COPY --link'·'type=bind'(RUN 마운트)·'!app' 처럼 *·! 로 쓰는 허용 목록 .dockerignore·"기본 빌드가 건너뛰는 테스트 단계" 는 어디에도 없었다.
#   그래서 (1) .dockerignore 를 * 와 ! 로 쓰는 허용 목록으로 바꾸고 줄 순서 함정을 고치기, (2) BuildKit 이 최종 단계가 쓰지 않는 test 단계를
#   건너뛰어 기본 빌드가 테스트 없이 통과하는 것 고치기(1145 는 --target test 로 직접 돌림), (3) 설치 압축 파일을 COPY 하지 않고
#   RUN --mount=type=bind 로 써서 어느 레이어에도 남기지 않기(1145 는 COPY --exclude, 553 은 같은 RUN 에서 지우기 — 이 문항은 압축을
#   COPY 한 레이어 자체가 문제라 같은 RUN 에서 지워도 안 된다), (4) 베이스가 다시 빌드돼도 큰 COPY 레이어가 그대로이게 COPY --link 를 다룬다.
#   brief 의 다른 후보는 뺐다: 캐시 순서(744), 캐시 마운트(1124), 시크릿 마운트(501·744), COPY --chown/--chmod(501·553), 셸·exec 형식과 PID 1(1105),
#   save/load·digest(744), 지운 파일이 남는 레이어(553·1145·1055).
# 샌드박스 docker(dind, docker 29.10, containerd 이미지 저장소, buildx 0.39, busybox 셸). dt-c 에서 확인한 것(2026-12-15):
#   .dockerignore 의 "!app" 을 "*" 앞에 두면 뒤의 "*" 가 다 덮어 COPY . 에 아무것도 안 들어갔다. "*" 뒤 "!app" 다음의 "**/*_test.sh" 는 테스트 파일을
#   뺐고, 같은 줄을 "!app" 앞에 두면 다시 들어왔다. "*" 아래에서도 "!config/app.conf" 처럼 폴더 안 파일 하나만 되살릴 수 있었다.
#   기본 빌드(대상 없음)는 최종 단계가 COPY --from 하지 않는 test 단계를 돌리지 않았고(테스트가 실패해도 rc=0), COPY --from=test 로 바꾸자 rc=1.
#   COPY 한 25MB 압축을 다음 RUN 에서 지운 이미지는 64MB, RUN --mount=type=bind 로 쓴 이미지는 13.6MB(docker image inspect .Size).
#   베이스를 다시 빌드한 뒤 COPY(링크 없음) 레이어의 diffID 는 바뀌었고 COPY --link 레이어는 그대로였다.
#   이미지는 alpine:3.19 만 쓴다. 정답·기준값은 /tmp/work/.* (위협 모델 안).

def put(path, text):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"

PRE = ("docker rm -f -v $(docker ps -aq) >/dev/null 2>&1; rm -rf /tmp/work /tmp/chk; mkdir -p /tmp/work; "
       "docker image inspect alpine:3.19 >/dev/null 2>&1 || docker pull -q alpine:3.19 >/dev/null 2>&1; true\n")

def setup(body):
    return PRE + put('/tmp/work/.s.sh', 'set -e\numask 022\ncd /tmp/work\nrnd() { od -An -N4 -tu4 /dev/urandom | tr -d " "; }\n' + body) + ' && sh /tmp/work/.s.sh; rc=$?; rm -f /tmp/work/.s.sh; exit $rc'

RID = 'r=$(od -An -N4 -tu4 /dev/urandom | tr -d " ")'

b = SetBuilder(1285, '이미지와 Dockerfile 손연습 8: 허용 목록 .dockerignore, 기본 빌드가 건너뛴 테스트 단계, 이미지에 남지 않는 설치 파일, 베이스가 바뀌어도 그대로인 레이어',
               'BuildKit 이 빌드 컨텍스트와 단계, 레이어를 다루는 방식을 손으로 확인합니다. 넣을 파일만 고르는 .dockerignore 의 줄 순서를 바로잡고, '
               '기본 빌드에서 조용히 빠진 테스트 단계를 다시 돌게 하고, 설치용 압축 파일을 레이어에 남기지 않고 쓰고, '
               '베이스 이미지가 다시 빌드돼도 큰 파일 레이어가 바뀌지 않게 합니다.',
               'docker', '도커', 33, 0, '🧰',
               [{"title": "Docker: .dockerignore files (exceptions with !)", "url": "https://docs.docker.com/build/concepts/context/#dockerignore-files"},
                {"title": "Docker: Multi-stage builds (stages BuildKit skips)", "url": "https://docs.docker.com/build/building/multi-stage/#differences-between-legacy-builder-and-buildkit"},
                {"title": "Dockerfile reference: RUN --mount=type=bind", "url": "https://docs.docker.com/reference/dockerfile/#run---mounttypebind"},
                {"title": "Dockerfile reference: COPY --link", "url": "https://docs.docker.com/reference/dockerfile/#copy---link"}], 1285)
b.use_case = '빌드 컨텍스트에 넣을 파일만 고르고, 기본 빌드가 테스트를 꼭 거치게 하고, 설치 파일을 이미지에 남기지 않고, 베이스 패치 때 큰 레이어를 다시 올리지 않게 할 수 있어요.'

# 1 허용 목록 .dockerignore
S1 = setup(r'''M="m$(( $(rnd) % 9000 + 1000 ))"; W="w$(( $(rnd) % 9000 + 1000 ))"; T="shop-$(rnd)"
mkdir -p shop && cd shop
mkdir -p app/lib app/web config secrets tmp
printf '#!/bin/sh\n. /srv/app/lib/%s.sh\nsay "$(cat /srv/config/app.conf)"\n' "$M" > app/main.sh
printf 'say() { echo "%s $1"; }\n' "$T" > app/lib/$M.sh
printf '. ./app/lib/%s.sh\nsay test\n' "$M" > app/lib/${M}_test.sh
printf '<h1>%s</h1>\n' "$W" > app/web/$W.html
printf 'grep -q h1 app/web/%s.html\n' "$W" > app/web/${W}_test.sh
echo "mode=prod-$(rnd)" > config/app.conf
echo "mode=dev" > config/local.conf
echo "key-$(rnd)" > secrets/deploy.key
echo "DB_PASS=$(rnd)" > .env
echo "# shop" > README.md
dd if=/dev/zero of=tmp/cache.bin bs=1k count=64 2>/dev/null
cat > Dockerfile <<'EOF'
FROM alpine:3.19
WORKDIR /srv
COPY . .
CMD ["sh", "app/main.sh"]
EOF
cat > .dockerignore <<'EOF'
# 이미지에 넣을 것만 고른다
!app
!config/app.conf
*
EOF
find . -type f ! -name .dockerignore | sort | xargs md5sum > /tmp/work/.md5_1
{ find app -type f ! -name '*_test.sh'; echo config/app.conf; } | sed 's#^#/srv/#' | sort > /tmp/work/.exp1
echo "$T $(cat config/app.conf)" > /tmp/work/.out1''')

B1 = ('cd /tmp/work/shop && md5sum -c /tmp/work/.md5_1 >/dev/null 2>&1 && '
      '[ "$(find . -type f ! -name .dockerignore | wc -l)" = "$(wc -l < /tmp/work/.md5_1)" ] && ')

b.nt('넣을 것만 고른 .dockerignore 가 아무것도 넣지 않는다',
     '`/tmp/work/shop` 은 `COPY . .` 로 빌드 컨텍스트를 통째로 이미지에 넣습니다. 지난번에 `.env` 와 `secrets/` 가 이미지에 들어간 사고가 있어서, '
     '누군가 `.dockerignore` 를 "넣을 것만 적는" 허용 목록으로 바꿨습니다. 그런데 이제 만든 이미지를 띄우면 `app/main.sh` 가 없다며 바로 끝납니다.\n\n'
     '`.dockerignore` 만 고쳐서 이미지의 `/srv` 아래에 다음 파일만 들어가게 하세요. Dockerfile 과 다른 파일은 바꾸지 않습니다.\n\n'
     '- `app/` 아래 모든 파일. 단, 이름이 `_test.sh` 로 끝나는 테스트 파일은 어느 깊이에 있든 뺀다\n'
     '- `config/app.conf` 하나(`config/` 의 다른 파일은 빼기)\n'
     '- 앞으로 맨 위나 새 폴더에 생기는 파일은 적어 두지 않아도 빠지고, `app/` 에 새로 생기는 파일은 들어가야 한다\n\n'
     '고친 뒤 `docker run --rm` 하면 한 줄이 찍혀야 합니다.',
     '`.dockerignore` 는 위에서 아래로 읽고, 한 파일에 여러 줄이 맞으면 **마지막으로 맞은 줄**이 이깁니다. `!` 는 앞 줄이 뺀 것을 다시 넣는 예외입니다. '
     '`*` 는 맨 위 이름 하나, `**/` 는 몇 단계든 아래 폴더까지 맞습니다. '
     '`docker build -q -t shop:1 . && docker run --rm shop:1 find /srv -type f` 로 실제로 들어간 파일을 보며 고치세요.',
     "cd /tmp/work/shop\ndocker build -q -t shop:1 . && docker run --rm shop:1 find /srv -type f    # 아무것도 없다: 마지막 줄 * 이 앞의 ! 를 덮었다\n"
     "cat > .dockerignore <<'EOF'\n# 먼저 전부 빼고\n*\n# 넣을 것만 다시 넣고\n!app\n!config/app.conf\n# 넣은 것 가운데 테스트는 다시 뺀다(! 줄보다 뒤에 있어야 한다)\n**/*_test.sh\nEOF\n"
     "docker build -q -t shop:1 . && docker run --rm shop:1 find /srv -type f | sort && docker run --rm shop:1\n\n"
     "# **/*_test.sh 를 !app 앞에 두면 !app 이 테스트 파일까지 다시 넣는다\n"
     "# Dockerfile 과 .dockerignore 는 * 에 맞아도 빌드에는 쓰이지만 COPY . 에는 들어가지 않는다",
     S1,
     [chk('이미지의 /srv 에 app(테스트 제외)과 config/app.conf 만 있고, 실행하면 한 줄이 찍힌다',
          B1 + 'docker build -q -t shop:chk . >/dev/null 2>&1 && '
          '[ "$(docker run --rm shop:chk find /srv -type f | sort)" = "$(cat /tmp/work/.exp1)" ] && '
          '[ "$(docker run --rm shop:chk 2>&1)" = "$(cat /tmp/work/.out1)" ]'),
      chk('새로 생긴 파일: 맨 위·새 폴더·테스트는 빠지고 app 의 새 파일은 들어간다',
          B1 + RID + ' && mkdir -p extra$r app/lib/sub$r && echo x > n$r.env && echo x > extra$r/f && echo x > app/n$r.sh && '
          'echo x > app/lib/sub$r/n${r}_test.sh && echo x > config/n$r.conf && '
          'docker build -q -t shop:chk2 . >/dev/null 2>&1 && l=$(docker run --rm shop:chk2 find /srv -type f | sort) && '
          'printf "%s\\n" "$l" | grep -qx "/srv/app/n$r.sh" && ! printf "%s\\n" "$l" | grep -Eq "n$r.env|extra$r|_test.sh|config/n$r.conf"; '
          'x=$?; rm -rf extra$r app/lib/sub$r n$r.env app/n$r.sh config/n$r.conf; exit $x')])

# 2 기본 빌드가 건너뛰는 test 단계
S2 = setup(r'''P=$(( $(rnd) % 21 + 105 )); A=$(( ($(rnd) % 90 + 10) * 100 )); E=$(( A * P / 100 ))
mkdir -p calc/src calc/tests && cd calc
printf '#!/bin/sh\n# 세금 포함 가격\necho $(( $1 * %s / 100 ))\n' "$P" > src/price.sh
cat > tests/test_price.sh <<EOF
#!/bin/sh
got=\$(sh src/price.sh $A)
[ "\$got" = "$E" ] || { echo "test_price: FAIL (got \$got, want $E)"; exit 1; }
echo "tests passed"
EOF
cat > Dockerfile <<'EOF'
FROM alpine:3.19 AS build
WORKDIR /src
COPY src/ ./src/
RUN sh -n src/price.sh

FROM build AS test
COPY tests/ ./tests/
RUN sh tests/test_price.sh

FROM alpine:3.19
COPY --from=build /src/src/ /app/
ENTRYPOINT ["sh", "/app/price.sh"]
EOF
printf '#!/bin/sh\n# CI 가 커밋마다 돌리는 빌드(바꾸지 않는다)\nset -e\ncd "$(dirname "$0")"\ndocker build -q -t calc:ci .\n' > ci.sh
echo "$P" > /tmp/work/.p2; echo "$A $E" > /tmp/work/.ae2
find . -type f ! -name Dockerfile | sort | xargs md5sum > /tmp/work/.md5_2''')

B2 = ('cd /tmp/work/calc && md5sum -c /tmp/work/.md5_2 >/dev/null 2>&1 && grep -q "AS test" Dockerfile && ')

b.nt('테스트가 실패하는 코드도 통과하는 CI 빌드',
     '`/tmp/work/calc` 의 Dockerfile 은 `build`·`test`·최종 세 단계입니다. CI 는 `ci.sh`(대상 없이 `docker build`)만 돌리는데, '
     '어제 세율이 틀린 `price.sh` 가 CI 를 통과해 그대로 배포됐습니다. `docker build --target test .` 로 직접 돌리면 그 코드는 테스트에서 실패합니다.\n\n'
     'Dockerfile 을 고쳐 다음이 되게 하세요. `ci.sh`·`src/`·`tests/` 는 바꾸지 않습니다.\n\n'
     '- `sh ci.sh` 는 `tests/test_price.sh` 가 실패하면 실패하고, 통과하면 성공한다\n'
     '- 최종 이미지는 지금처럼 `/app` 에 `price.sh` 하나만 있고, 테스트 파일은 이미지 어디에도 없다\n'
     '- `docker run --rm calc:ci 금액` 의 결과는 지금과 같다\n'
     '- `test` 단계는 이름 그대로 남긴다',
     '`sed -i \'s/\\* [0-9]* \\//* 100 \\//\' src/price.sh` 처럼 일부러 망가뜨린 복사본(`cp -r /tmp/work/calc /tmp/c2`)으로 `--progress=plain` 빌드를 해 보면 '
     '`test_price.sh` 를 돌리는 줄이 아예 나오지 않습니다. BuildKit 은 빌드 대상(기본은 마지막 단계)이 **필요로 하는 단계만** 돌립니다. '
     '최종 단계가 `test` 단계의 결과를 쓰게 만들면 테스트가 빌드 경로에 들어옵니다.',
     "cd /tmp/work/calc\nrm -rf /tmp/c2 && cp -r /tmp/work/calc /tmp/c2 && sed -i 's/\\* [0-9]* \\//* 100 \\//' /tmp/c2/src/price.sh\n"
     "docker build --progress=plain /tmp/c2 2>&1 | grep -c test_price    # 0: test 단계를 건너뛰었다\n"
     "# 최종 단계가 test 단계에서 파일을 가져오게 한다(테스트를 통과한 그 소스)\n"
     "sed -i 's#^COPY --from=build /src/src/ /app/#COPY --from=test /src/src/ /app/#' Dockerfile\ncat Dockerfile\n"
     "cp Dockerfile /tmp/c2/ && docker build -q /tmp/c2 >/dev/null 2>&1; echo \"broken rc=$?\"    # 1\n"
     "sh ci.sh && docker run --rm calc:ci 1000 && docker run --rm --entrypoint ls calc:ci /app\nrm -rf /tmp/c2\n\n"
     "# test 단계 /src 에는 tests/ 도 있으니 /src/src/ 만 가져온다. FROM test 로 최종 단계를 만들면 테스트 파일이 이미지에 남는다\n"
     "# 옛 빌더(DOCKER_BUILDKIT=0)는 위에서부터 모든 단계를 돌렸기 때문에, 그때 쓰던 Dockerfile 이 BuildKit 으로 바뀌며 이렇게 조용히 테스트가 빠지기도 한다",
     S2,
     [chk('테스트를 망가뜨린 코드에서는 ci.sh 가 실패한다',
          B2 + 'rm -rf /tmp/chk && cp -r /tmp/work/calc /tmp/chk && sed -i "s/\\* [0-9]* \\//* 100 \\//" /tmp/chk/src/price.sh && '
          '! grep -q "$(cat /tmp/work/.p2)" /tmp/chk/src/price.sh && sed -i "s/calc:ci/calc:broken/" /tmp/chk/ci.sh && '
          '! sh /tmp/chk/ci.sh >/dev/null 2>&1; x=$?; rm -rf /tmp/chk; docker rmi -f calc:broken >/dev/null 2>&1; exit $x'),
      chk('지금 코드로 ci.sh 가 성공하고, 결과가 같고, /app 에 price.sh 하나뿐이며 테스트 파일이 없다',
          B2 + 'sh ci.sh >/dev/null 2>&1 && set -- $(cat /tmp/work/.ae2) && [ "$(docker run --rm calc:ci $1)" = "$2" ] && '
          '[ "$(docker run --rm --entrypoint ls calc:ci /app)" = "price.sh" ] && '
          '[ -z "$(docker run --rm --entrypoint find calc:ci / -xdev -name "test_price*")" ] && '
          'docker build -q --target test . >/dev/null 2>&1')])

# 3 설치 압축을 레이어에 남기지 않기
S3 = setup(r'''V="$(( $(rnd) % 8 + 2 )).$(( $(rnd) % 10 ))"; T="tool-$(rnd)"
mkdir -p tool/vendor && cd tool
mkdir -p /tmp/pk/pkg/bin /tmp/pk/pkg/payload
dd if=/dev/urandom of=/tmp/pk/pkg/payload/data.bin bs=1M count=24 2>/dev/null
printf '#!/bin/sh\necho "%s ready"\n' "$T" > /tmp/pk/pkg/bin/tool; chmod 755 /tmp/pk/pkg/bin/tool
cat > /tmp/pk/pkg/install.sh <<'EOF'
#!/bin/sh
# 압축을 푼 폴더에서 실행한다. 필요한 것만 /opt/tool 에 설치한다
set -e
d=$(dirname "$0")
mkdir -p /opt/tool/bin
cp "$d/bin/tool" /opt/tool/bin/tool
head -c 1048576 "$d/payload/data.bin" > /opt/tool/model.bin
EOF
tar czf vendor/tool-$V.tar.gz -C /tmp/pk pkg
head -c 1048576 /tmp/pk/pkg/payload/data.bin | md5sum | cut -d' ' -f1 > /tmp/work/.md5m3
rm -rf /tmp/pk
cat > Dockerfile <<EOF
FROM alpine:3.19
COPY vendor/tool-$V.tar.gz /tmp/
RUN tar xzf /tmp/tool-$V.tar.gz -C /tmp && sh /tmp/pkg/install.sh && rm -rf /tmp/pkg /tmp/tool-$V.tar.gz
CMD ["/opt/tool/bin/tool"]
EOF
echo "$T ready" > /tmp/work/.out3
docker image inspect -f '{{.Size}}' alpine:3.19 > /tmp/work/.base3
md5sum vendor/* > /tmp/work/.md5_3''')

B3 = ('cd /tmp/work/tool && md5sum -c /tmp/work/.md5_3 >/dev/null 2>&1 && [ "$(ls vendor | wc -l)" = 1 ] && '
      'docker build -q -t tool:chk . >/dev/null 2>&1 && ')

b.nt('지운 설치 파일 때문에 60MB 가 넘는 이미지',
     '`/tmp/work/tool` 의 이미지는 공급사가 준 압축 `vendor/tool-*.tar.gz`(약 25MB)를 넣고 압축 안의 `install.sh` 로 `/opt/tool` 에 설치합니다. '
     '설치한 뒤 압축과 푼 폴더를 지우는데도 이미지는 alpine 보다 50MB 넘게 큽니다.\n\n'
     'Dockerfile 을 고쳐 다음이 되게 하세요.\n\n'
     '- 이미지 크기(`docker image inspect -f \'{{.Size}}\'`)가 alpine:3.19 보다 6MB 넘게 크지 않다\n'
     '- `/opt/tool` 은 지금처럼 `install.sh` 가 설치한 그대로이고, `docker run --rm` 결과도 같다\n'
     '- `vendor/` 는 지금 그대로 둔다(압축을 미리 풀어 두거나 바꾸지 않는다)',
     '`docker history 이미지` 로 어느 줄이 크기를 차지하는지 보세요. 지우는 `RUN` 은 새 레이어를 쌓을 뿐 압축을 넣은 `COPY` 레이어는 그대로 남습니다. '
     '`ADD` 로 바로 풀어 넣어도 압축 안 전체가 레이어에 들어갑니다. '
     '`RUN --mount=type=bind,source=컨텍스트경로,target=컨테이너경로 명령` 은 그 `RUN` 이 도는 동안만 컨텍스트의 파일을 보여 주고 레이어에는 남기지 않습니다(기본은 읽기 전용).',
     "cd /tmp/work/tool\ndocker build -q -t tool:1 . && docker history --format '{{.Size}}\\t{{.CreatedBy}}' tool:1 | head -3\n"
     "f=$(ls vendor)\ncat > Dockerfile <<EOF\nFROM alpine:3.19\n"
     "RUN --mount=type=bind,source=vendor/$f,target=/mnt/$f mkdir /tmp/x && tar xzf /mnt/$f -C /tmp/x && sh /tmp/x/pkg/install.sh && rm -rf /tmp/x\n"
     "CMD [\"/opt/tool/bin/tool\"]\nEOF\n"
     "docker build -q -t tool:1 . && docker image inspect -f '{{.Size}}' alpine:3.19 tool:1 && docker run --rm tool:1\n\n"
     "# 압축을 푸는 단계를 따로 두고 /opt/tool 만 COPY --from 하는 멀티 스테이지도 같은 결과다\n"
     "# 마운트된 압축은 읽기 전용이라 그 자리에서 풀지 않고 /tmp/x 에 풀었다가 같은 RUN 안에서 지운다",
     S3,
     [chk('이미지 크기가 alpine 보다 6MB 넘게 크지 않다',
          B3 + '[ "$(docker image inspect -f "{{.Size}}" tool:chk)" -le $(( $(cat /tmp/work/.base3) + 6291456 )) ]'),
      chk('/opt/tool 이 install.sh 가 설치한 그대로이고 실행 결과가 같다',
          B3 + '[ "$(docker run --rm tool:chk)" = "$(cat /tmp/work/.out3)" ] && '
          '[ "$(docker run --rm tool:chk md5sum /opt/tool/model.bin | cut -d" " -f1)" = "$(cat /tmp/work/.md5m3)" ] && '
          '[ "$(docker run --rm tool:chk find /opt/tool -type f | sort | tr "\\n" " ")" = "/opt/tool/bin/tool /opt/tool/model.bin " ]')])

# 4 COPY --link
S4 = setup(r'''N="model-$(rnd)"
mkdir -p /tmp/work/.base4 && cd /tmp/work/.base4
cat > patch.sh <<'PEOF'
#!/bin/sh
# 사내 베이스 이미지에 보안 패치를 다시 굽는다(매주 도는 작업 흉내)
set -e
d=$(mktemp -d)
printf 'FROM alpine:3.19\nRUN echo patch-%s > /etc/corp-patch\n' "$(od -An -N4 -tu4 /dev/urandom | tr -d ' ')" > $d/Dockerfile
docker build -q -t corp/base:1 $d >/dev/null
rm -rf $d
echo "corp/base:1 rebuilt: $(docker run --rm corp/base:1 cat /etc/corp-patch)"
PEOF
cp patch.sh /tmp/work/patch-base.sh
sh patch.sh >/dev/null
cd /tmp/work && mkdir -p ml/models && cd ml
dd if=/dev/urandom of=models/$N.bin bs=1M count=20 2>/dev/null
printf '#!/bin/sh\necho "serving $(ls /srv/models) patch=$(cat /etc/corp-patch)"\n' > app.sh
cat > Dockerfile <<'EOF'
FROM corp/base:1
COPY models/ /srv/models/
COPY app.sh /srv/app.sh
CMD ["sh", "/srv/app.sh"]
EOF
echo "$N.bin" > /tmp/work/.n4
find . -type f ! -name Dockerfile | sort | xargs md5sum > /tmp/work/.md5_4''')

B4 = ('cd /tmp/work/ml && md5sum -c /tmp/work/.md5_4 >/dev/null 2>&1 && grep -q "^FROM corp/base:1" Dockerfile && ')
LAY = 'docker image inspect -f "{{range .RootFS.Layers}}{{println .}}{{end}}"'

b.nt('베이스 패치 때마다 20MB 모델 레이어를 다시 올리는 이미지',
     '`/tmp/work/ml` 의 이미지는 사내 베이스 `corp/base:1` 위에 큰 모델 파일(`models/`)과 `app.sh` 를 얹습니다. '
     '베이스는 매주 보안 패치로 다시 빌드되는데(`sh /tmp/work/patch-base.sh` 가 그 작업 흉내), 그때마다 이 이미지를 다시 빌드하면 '
     '모델 레이어의 digest 가 바뀌어 레지스트리에 20MB 를 다시 올리고 서버마다 다시 받습니다.\n\n'
     'Dockerfile 을 고쳐, 베이스가 다시 빌드된 뒤 이 이미지를 다시 빌드해도 **베이스 위에 얹은 레이어의 digest 가 하나도 바뀌지 않게** 하세요.\n\n'
     '- `FROM corp/base:1` 은 그대로 두어 새 베이스 위에 만들어져야 한다(`docker run --rm` 결과의 `patch=` 가 새 값)\n'
     '- `models/`·`app.sh` 는 바꾸지 않고, 컨테이너 안 경로도 지금과 같다',
     '`docker image inspect -f \'{{range .RootFS.Layers}}{{println .}}{{end}}\' 이미지` 로 레이어 목록을 본 뒤 `patch-base.sh` 를 돌리고 다시 빌드해 비교해 보세요. '
     '보통 `COPY` 는 앞 레이어 위에서 만들어져, 앞이 바뀌면 같은 파일이어도 새 레이어가 됩니다. '
     '`COPY --link` 는 복사할 파일을 빈 레이어에 따로 만든 뒤 얹어서, 앞 레이어와 상관없이 같은 내용이면 같은 레이어가 됩니다.',
     "cd /tmp/work/ml\nl() { docker image inspect -f '{{range .RootFS.Layers}}{{println .}}{{end}}' ml:1; }\n"
     "docker build -q -t ml:1 . >/dev/null && l > /tmp/l1 && sh /tmp/work/patch-base.sh && docker build -q -t ml:1 . >/dev/null && l > /tmp/l2\n"
     "diff /tmp/l1 /tmp/l2    # 베이스 레이어와 함께 models 레이어도 바뀐다\n"
     "sed -i 's#^COPY #COPY --link #' Dockerfile\ncat Dockerfile\n"
     "docker build -q -t ml:1 . >/dev/null && l > /tmp/l1 && sh /tmp/work/patch-base.sh && docker build -q -t ml:1 . >/dev/null && l > /tmp/l2\n"
     "diff /tmp/l1 /tmp/l2; docker run --rm ml:1\n\n"
     "# --link 레이어는 앞 레이어의 파일을 볼 수 없다. 대상 경로가 베이스의 심볼릭 링크를 따라가야 하는 경우에는 쓰지 않는다\n"
     "# models/ 만 --link 로 바꾸면 그 뒤의 COPY app.sh 레이어는 여전히 바뀐다. 얹는 COPY 마다 --link 를 붙인다",
     S4,
     [chk('베이스를 다시 빌드한 뒤에도 얹은 레이어가 그대로이고, 새 베이스 위에 만들어진다',
          B4 + 'nb=$(' + LAY + ' corp/base:1 | grep -c .) && docker build -q -t ml:chk . >/dev/null 2>&1 && ' + LAY + ' ml:chk > /tmp/work/.l1 && '
          'sh /tmp/work/.base4/patch.sh >/dev/null && docker build -q -t ml:chk . >/dev/null 2>&1 && ' + LAY + ' ml:chk > /tmp/work/.l2 && '
          '[ "$(sed -n "$nb p" /tmp/work/.l1)" != "$(sed -n "$nb p" /tmp/work/.l2)" ] && '
          '[ "$(sed -n "$nb p" /tmp/work/.l2)" = "$(' + LAY + ' corp/base:1 | sed -n "$nb p")" ] && '
          '[ "$(grep -c . /tmp/work/.l1)" -gt "$nb" ] && [ "$(sed "1,$nb d" /tmp/work/.l1)" = "$(sed "1,$nb d" /tmp/work/.l2)" ] && '
          'docker run --rm ml:chk | grep -qx "serving $(cat /tmp/work/.n4) patch=$(docker run --rm corp/base:1 cat /etc/corp-patch)"'),
      chk('컨테이너 안 모델 파일과 app.sh 가 원본과 같다',
          B4 + 'docker build -q -t ml:chk . >/dev/null 2>&1 && n=$(cat /tmp/work/.n4) && '
          '[ "$(docker run --rm ml:chk md5sum /srv/models/$n /srv/app.sh | cut -d" " -f1)" = "$(md5sum models/$n app.sh | cut -d" " -f1)" ]')])

if __name__ == '__main__':
    preview(b)
