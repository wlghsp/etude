import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1145: 도커 단원 33(이미지와 Dockerfile) 실습 5 — 1139 뒤에 둔다. 실습 4개(퀴즈 없음).
# 근거: 2026-12-15 Jiho "작업 계속 진행하자" / "병렬로 에이전트 돌려서 작업량을 늘려줘"(코디네이터 전달). 단원 33 은 실습 22.7%.
# 비교한 세트: 11, 485(멀티 스테이지·--target·build-arg·.dockerignore·캐시·--no-cache·-f), 490(COPY 경로·exec 형식 변수·FROM 앞 ARG),
#   501(STOPSIGNAL·ONBUILD·COPY --chmod·빌드 시크릿·ADD tar), 553(크기·history·같은 RUN 에서 지우기·멀티 스테이지·비루트),
#   744(COPY 순서 캐시·ENTRYPOINT·digest·save/load), 1055(레이어에 남은 비밀·save tar 열기), 1105(셸 형식 CMD·build -o·COPY --from 이미지·FROM 앞 ARG),
#   1124(build --check·캐시 마운트·Dockerfile 별 ignore·SHELL pipefail), 1125(imagetools·--platform), 1139(heredoc RUN·--build-context·
#   --no-cache-filter·BUILDPLATFORM/TARGETARCH), 퀴즈 167·243·218·257·183·247·221·258. new_sets·migrations·02_content_snapshot 를 grep:
#   SOURCE_DATE_EPOCH·rewrite-timestamp·--exclude(COPY)·iidfile·metadata-file 은 어디에도 없고, "ARG 선언 위치가 캐시를 깬다"도 없다
#   (744 의 캐시 순서는 COPY 순서, 485 는 --no-cache). 겹치지 않게: 재현 가능한 이미지(SOURCE_DATE_EPOCH + rewrite-timestamp + 출처 증명 끄기),
#   COPY --exclude 로 테스트·문서를 어떤 레이어에도 넣지 않기(.dockerignore 는 test 단계가 필요해 못 씀), ARG 선언 위치 때문에 매번 다시 도는
#   의존성 단계, BuildKit 에서 사라진 "Successfully built" 대신 --iidfile 로 이미지 ID 받기를 다룬다.
# 샌드박스 docker(dind, docker 29.x, containerd 이미지 저장소, BuildKit·buildx 내장, Dockerfile 프런트엔드 1.29, busybox 셸, date 에 %N 없음).
# dt-b 에서 확인한 것(2026-12-15): 캐시 없이 두 번 빌드하면 SOURCE_DATE_EPOCH + rewrite-timestamp=true 만으로는 이미지 ID 가 달랐고
#   (기본으로 붙는 출처 증명 manifest 때문), --provenance=false 를 더해야 같았다. rewrite-timestamp 없이 SOURCE_DATE_EPOCH 만 주면 달랐다.
#   COPY --exclude=*.md 는 원본 폴더 맨 위만, **/*.md 는 하위 폴더까지 뺐다. ARG 를 무거운 RUN 앞에 선언하면 그 RUN 이 인자를 쓰지 않아도
#   값이 바뀔 때마다 다시 돌았다. docker save 의 레이어 블롭은 gzip 이다. 이미지는 alpine:3.19 만 쓴다. 정답은 /tmp/work/.* (위협 모델 안).

def put(path, text):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"

PRE = ("docker rm -f -v $(docker ps -aq) >/dev/null 2>&1; rm -rf /tmp/work /tmp/chk; mkdir -p /tmp/work; "
       "docker image inspect alpine:3.19 >/dev/null 2>&1 || docker pull -q alpine:3.19 >/dev/null 2>&1; true\n")

def setup(body):
    return PRE + put('/tmp/work/.s.sh', 'set -e\ncd /tmp/work\nrnd() { od -An -N4 -tu4 /dev/urandom | tr -d " "; }\n' + body) + ' && sh /tmp/work/.s.sh; rc=$?; rm -f /tmp/work/.s.sh; exit $rc'

b = SetBuilder(1145, '이미지와 Dockerfile 손연습 5: 몇 번을 빌드해도 같은 이미지, 테스트 파일을 어느 레이어에도 넣지 않기, ARG 위치가 깨는 캐시, BuildKit 에서 이미지 ID 받기',
               '빌드 결과를 다루는 BuildKit 기능을 더 연습합니다. 같은 소스면 이미지 ID 까지 같은 재현 가능한 빌드를 만들고, 테스트·문서를 운영 이미지의 어떤 레이어에도 넣지 않고, '
               'ARG 선언 위치 때문에 매번 다시 도는 의존성 단계를 캐시에 태우고, "Successfully built" 줄을 찾던 CI 스크립트를 --iidfile 로 고칩니다.',
               'docker', '도커', 33, 0, '🧰',
               [{"title": "Docker: Reproducible builds with SOURCE_DATE_EPOCH", "url": "https://docs.docker.com/build/ci/github-actions/reproducible-builds/"},
                {"title": "Dockerfile reference: COPY --exclude", "url": "https://docs.docker.com/reference/dockerfile/#copy---exclude"},
                {"title": "Docker: Build cache invalidation (ARG)", "url": "https://docs.docker.com/build/cache/invalidation/"},
                {"title": "docker buildx build --iidfile / --metadata-file", "url": "https://docs.docker.com/reference/cli/docker/buildx/build/#iidfile"}], 1145)
b.use_case = '같은 커밋이면 같은 이미지 ID 가 나오게 하고, 운영 이미지에 테스트 파일이 숨어 남지 않게 하고, 빌드 번호 때문에 깨지는 캐시를 살리고, CI 에서 만든 이미지 ID 를 정확히 받을 수 있어요.'

# 1 재현 가능한 빌드
S1 = setup(r'''docker rmi -f rel:1 >/dev/null 2>&1 || true
mkdir -p rel/app && cd rel
echo $(( $(date +%s) - $(rnd) % 40000000 - 86400 )) > COMMIT_TIME
printf '#!/bin/sh\necho "report-tool %s built at $(cat /etc/build-date)"\n' "1.$(( $(rnd) % 20 )).$(( $(rnd) % 10 ))" > app/run.sh
cat > Dockerfile <<'EOF'
FROM alpine:3.19
COPY app/ /opt/app/
RUN date -u +%Y-%m-%dT%H:%M:%SZ > /etc/build-date && chmod 755 /opt/app/run.sh
CMD ["/opt/app/run.sh"]
EOF
cat > build.sh <<'EOF'
#!/bin/sh
# 릴리스 이미지 rel:1 을 만든다. 이 릴리스 커밋의 시각(유닉스 초)은 COMMIT_TIME 에 있다
cd "$(dirname "$0")"
docker build -t rel:1 .
EOF
cp app/run.sh /tmp/work/.run1
date -u -d @$(cat COMMIT_TIME) +%Y-%m-%dT%H:%M:%SZ > /tmp/work/.date1''')

REL = ('cd /tmp/work/rel && cmp -s app/run.sh /tmp/work/.run1 && { docker rmi -f rel:1 >/dev/null 2>&1; docker builder prune -af >/dev/null 2>&1; '
       'sh /tmp/work/rel/build.sh >/dev/null 2>&1 && docker image inspect rel:1 >/dev/null 2>&1; }')

b.nt('같은 커밋이면 몇 번을 빌드해도 같은 이미지 ID',
     '`/tmp/work/rel/build.sh` 는 릴리스 이미지 `rel:1` 을 만듭니다. 감사팀은 "같은 커밋을 다시 빌드하면 **이미지 ID 가 똑같아야** 한다"고 요구하지만, '
     '지금은 빌드 캐시를 지우고(`docker builder prune -af`) 다시 빌드할 때마다 ID 가 바뀝니다.\n\n'
     '`build.sh` 와 `Dockerfile` 을 고쳐 다음을 맞추세요. `app/` 은 바꾸지 않습니다.\n\n'
     '1. 빌드 캐시를 지우고 `sh build.sh` 를 두 번 하면 두 번 다 **같은 이미지 ID** 의 `rel:1` 이 나온다(사이에 시간이 지나도).\n'
     '2. 이미지 안 `/etc/build-date` 와 이미지의 만든 시각(`docker image inspect -f \'{{.Created}}\' rel:1`)은 **빌드한 시각이 아니라 커밋 시각**(`COMMIT_TIME`)을 '
     '`2024-05-01T09:00:00Z` 꼴로 보여 준다.',
     '바뀌는 것을 하나씩 없앱니다. ① 파일 내용: `date` 가 지금 시각을 씁니다. ② 레이어 안 파일의 수정 시각과 이미지 설정의 만든 시각. '
     'BuildKit 은 `SOURCE_DATE_EPOCH` 환경 변수(유닉스 초)를 빌드 인자로 넘겨 주고 이미지 만든 시각에 씁니다. 레이어 안 파일 시각까지 그 값으로 맞추려면 '
     '`--output type=image,name=rel:1,rewrite-timestamp=true` 처럼 출력 옵션을 줍니다. ③ 그래도 다르면 `docker build --help` 에서 이미지에 **빌드 기록(출처 증명)**을 붙이는 옵션을 찾아보세요. '
     'busybox `date -u -d @초 +형식` 이 유닉스 초를 날짜로 바꿉니다.',
     "cd /tmp/work/rel\nfor i in 1 2; do docker builder prune -af >/dev/null; sh build.sh >/dev/null 2>&1; docker image inspect -f '{{.Id}}' rel:1; sleep 1; done    # 매번 다르다\n"
     "cat > Dockerfile <<'EOF'\nFROM alpine:3.19\nARG SOURCE_DATE_EPOCH\nCOPY app/ /opt/app/\n"
     "RUN date -u -d @$SOURCE_DATE_EPOCH +%Y-%m-%dT%H:%M:%SZ > /etc/build-date && chmod 755 /opt/app/run.sh\nCMD [\"/opt/app/run.sh\"]\nEOF\n"
     "cat > build.sh <<'EOF'\n#!/bin/sh\ncd \"$(dirname \"$0\")\"\nexport SOURCE_DATE_EPOCH=$(cat COMMIT_TIME)\n"
     "docker build --provenance=false --output type=image,name=rel:1,rewrite-timestamp=true .\nEOF\n"
     "for i in 1 2; do docker builder prune -af >/dev/null; sh build.sh >/dev/null 2>&1; docker image inspect -f '{{.Id}} {{.Created}}' rel:1; sleep 1; done    # 같다\n"
     "docker run --rm rel:1\n\n"
     "# SOURCE_DATE_EPOCH 만 주면 만든 시각은 맞지만 RUN 이 만든 파일의 수정 시각이 빌드 때마다 달라 레이어가 달라진다(rewrite-timestamp 가 이것을 맞춘다)\n"
     "# 이 서버에서는 기본으로 출처 증명(provenance) manifest 가 이미지에 붙고, 그 안의 빌드 기록이 매번 달라 ID 가 바뀌었다. --provenance=false 로 뺀다\n"
     "# 커밋 시각은 보통 git log -1 --pretty=%ct 로 얻는다",
     S1,
     [chk('rel:1 의 /etc/build-date 와 만든 시각이 커밋 시각이다',
          REL + ' && d=$(cat /tmp/work/.date1) && [ "$(docker run --rm --entrypoint cat rel:1 /etc/build-date)" = "$d" ] && '
          '[ "$(docker image inspect -f "{{.Created}}" rel:1)" = "$d" ]'),
      chk('캐시를 지우고 두 번 빌드해도 이미지 ID 가 같다',
          REL + ' && a=$(docker image inspect -f "{{.Id}}" rel:1) && sleep 1 && ' + REL + ' && [ "$(docker image inspect -f "{{.Id}}" rel:1)" = "$a" ]')])

# 2 COPY --exclude
S2 = setup(r'''docker rmi -f web:1 >/dev/null 2>&1 || true
mkdir -p web/src/lib web/src/tests web/src/docs && cd web/src
V="2.$(( $(rnd) % 30 )).$(( $(rnd) % 10 ))"
printf 'greet() { echo "hello from web %s"; }\n' "$V" > lib/util.sh
printf '#!/bin/sh\n. /app/lib/util.sh\ngreet\n' > server.sh
printf '# web\n내부 메모 %s\n' "$(rnd)" > README.md
printf '## 변경 기록\n- 내부 티켓 OPS-%s\n' "$(rnd)" > lib/CHANGES.md
printf '운영 가이드(사내용) %s\n' "$(rnd)" > docs/guide.txt
printf 'TEST_FIXTURE_TOKEN=%s\n' "$(rnd)$(rnd)" > tests/fixture.env
cat > tests/run.sh <<'EOF'
#!/bin/sh
# 단위 테스트 흉내: 함수가 버전을 말하는지, 문서가 다 있는지 본다
set -e
cd /app
. ./lib/util.sh
greet | grep -q "hello from web"
for f in README.md lib/CHANGES.md docs/guide.txt tests/fixture.env; do test -s "$f" || { echo "missing $f"; exit 1; }; done
echo "tests passed"
EOF
cd ..
cat > Dockerfile <<'EOF'
FROM alpine:3.19 AS base
WORKDIR /app
COPY src/ ./

FROM base AS test
RUN sh tests/run.sh

# 운영 이미지: 테스트와 문서를 지운다
FROM base AS runtime
RUN rm -rf tests docs *.md
CMD ["sh", "server.sh"]
EOF
docker build -q -t web:0 . >/dev/null
docker run --rm web:0 > /tmp/work/.out2
find src -type f | sort | xargs md5sum > /tmp/work/.md5_2''')

LAYERS = ('rm -rf /tmp/chk && mkdir -p /tmp/chk && docker save web:chk | tar x -C /tmp/chk && '
          'for f in /tmp/chk/blobs/sha256/*; do gzip -dc $f 2>/dev/null | tar t 2>/dev/null; done > /tmp/chk/list; ')

b.nt('테스트·문서 파일을 운영 이미지의 어떤 레이어에도 넣지 않기',
     '`/tmp/work/web/Dockerfile` 은 `src/` 를 통째로 복사하는 `base` 단계에서 `test` 단계(테스트 실행)와 `runtime` 단계(운영 이미지, 기본 빌드 대상)를 만듭니다. '
     '`runtime` 은 `RUN rm -rf tests docs *.md` 로 테스트·문서를 지우지만, 보안 점검에서 운영 이미지에 테스트 토큰(`tests/fixture.env`)과 사내 문서가 그대로 들어 있다는 지적을 받았습니다.\n\n'
     'Dockerfile 을 고쳐, 기본 대상으로 빌드한 이미지의 **어느 레이어에도** `tests/`·`docs/` 아래 파일과 `.md` 파일(하위 폴더 것 포함)이 들어가지 않게 하세요.\n\n'
     '- 그 이미지를 실행한 출력은 지금(`web:0`)과 같아야 합니다.\n'
     '- `docker build --target test .` 은 지금처럼 테스트를 돌려 통과해야 합니다. 테스트는 문서 파일도 봅니다.\n'
     '- `src/` 는 바꾸지 않습니다.',
     '이미지는 레이어를 쌓기만 합니다. 뒤 레이어에서 지운 파일도 앞 레이어(`COPY src/ ./`)에 남아 `docker save` 로 꺼낼 수 있습니다. '
     '`.dockerignore` 는 빌드 전체에서 빼 버려 `test` 단계도 그 파일을 못 봅니다. `COPY --exclude=패턴 원본 대상` 은 **그 COPY 에서만** 파일을 뺍니다. '
     '패턴은 원본 폴더 기준이고, `*.md` 는 맨 위 폴더만, `**/*.md` 는 하위 폴더까지 맞습니다. '
     '레이어 안 파일 목록: `docker save 이미지 | tar x -C 폴더` 후 `blobs/sha256/*` 를 `gzip -dc ... | tar t` 로 봅니다.',
     "cd /tmp/work/web\nmkdir -p /tmp/l && docker save web:0 | tar x -C /tmp/l\n"
     "for f in /tmp/l/blobs/sha256/*; do gzip -dc $f 2>/dev/null | tar t 2>/dev/null; done | grep -E 'tests/|docs/|\\.md$'    # 지운 파일이 앞 레이어에 있다\n"
     "cat > Dockerfile <<'EOF'\nFROM alpine:3.19 AS test\nWORKDIR /app\nCOPY src/ ./\nRUN sh tests/run.sh\n\n"
     "FROM alpine:3.19 AS runtime\nWORKDIR /app\nCOPY --exclude=tests --exclude=docs --exclude=**/*.md src/ ./\nCMD [\"sh\", \"server.sh\"]\nEOF\n"
     "docker build -q --target test . && docker build -q -t web:1 . && docker run --rm web:1\n\n"
     "# 'runtime' 이 'base' 를 딛고 있으면 base 의 COPY 레이어가 그대로 따라온다. 운영 단계는 alpine 에서 새로 시작한다\n"
     "# --exclude=*.md 만 쓰면 lib/CHANGES.md 는 남는다. 필요한 파일만 골라 COPY 하는 방법도 되지만, 새 파일이 생길 때마다 목록을 고쳐야 한다",
     S2,
     [chk('src/ 가 그대로이고, test 대상 빌드가 테스트를 통과한다',
          'cd /tmp/work/web && md5sum -c /tmp/work/.md5_2 >/dev/null 2>&1 && [ "$(find src -type f | wc -l)" = "$(wc -l < /tmp/work/.md5_2)" ] && '
          'docker build --no-cache-filter test --target test --progress=plain . 2>&1 | grep -q "tests passed"'),
      chk('기본 대상 이미지의 출력이 전과 같고, 어느 레이어에도 tests·docs·.md 가 없다',
          'cd /tmp/work/web && docker build -q -t web:chk . >/dev/null 2>&1 && [ "$(docker run --rm web:chk)" = "$(cat /tmp/work/.out2)" ] && ' + LAYERS +
          '[ -s /tmp/chk/list ] && grep -q "server.sh" /tmp/chk/list && ! grep -Eq "(^|/)(tests|docs)/.|\\.md$" /tmp/chk/list; r=$?; rm -rf /tmp/chk; exit $r')])

# 3 ARG 위치와 캐시
S3 = setup(r'''docker rmi -f api:1 >/dev/null 2>&1 || true
mkdir -p api && cd api
printf '#!/bin/sh\necho "api rev $(cat /revision) deps $(cat /opt/deps.txt)"\n' > app.sh
cat > Dockerfile <<'EOF'
FROM alpine:3.19
ARG GIT_SHA=dev
# 의존성 빌드(오래 걸리는 흉내). 다시 돌면 빌드 번호가 바뀐다
RUN echo "deps-$(od -An -N4 -tu4 /dev/urandom | tr -d ' ')" > /opt/deps.txt && sleep 4
COPY app.sh /app.sh
LABEL org.opencontainers.image.revision=$GIT_SHA
RUN echo "$GIT_SHA" > /revision
CMD ["sh", "/app.sh"]
EOF
docker build -q --build-arg GIT_SHA=$(rnd | md5sum | cut -c1-12) -t api:1 . >/dev/null
grep '^RUN echo "deps-' Dockerfile > /tmp/work/.run3
md5sum app.sh > /tmp/work/.md5_3''')

API = ('s=$(od -An -N4 -tu4 /dev/urandom | tr -d " " | md5sum | cut -c1-12) && docker build -q --build-arg GIT_SHA=$s -t api:chk . >/dev/null 2>&1 && ')

b.nt('커밋마다 다시 도는 의존성 단계 — ARG 를 어디에 두었나',
     '`/tmp/work/api` 는 CI 에서 커밋마다 `docker build --build-arg GIT_SHA=<커밋> -t api:1 .` 로 빌드합니다. 의존성 단계(`RUN echo "deps-..." ... && sleep 4`)는 '
     '`GIT_SHA` 를 쓰지도 않는데, 커밋이 바뀔 때마다 캐시를 못 쓰고 다시 돌아 빌드가 느립니다.\n\n'
     'Dockerfile 을 고쳐, `GIT_SHA` 만 바뀐 빌드에서는 의존성 단계가 **캐시로 넘어가게**(결과 `/opt/deps.txt` 가 같게) 하세요. '
     '이미지의 레이블 `org.opencontainers.image.revision` 과 `/revision` 파일에는 지금처럼 빌드할 때 준 `GIT_SHA` 가 들어가야 합니다. '
     '의존성 `RUN` 줄과 `app.sh` 는 바꾸지 않습니다.',
     '`ARG` 를 선언하면 그 뒤의 모든 `RUN` 은 그 값을 환경 변수로 받으며 돕니다. 그래서 명령에 `$GIT_SHA` 가 없어도 값이 바뀌면 캐시 키가 달라집니다. '
     '`docker build --progress=plain --build-arg GIT_SHA=a1 .` 과 `GIT_SHA=b2` 로 두 번 빌드해 어느 단계에 `CACHED` 가 붙는지 봅니다.',
     "cd /tmp/work/api\nfor s in a1 b2; do docker build --progress=plain --build-arg GIT_SHA=$s . 2>&1 | grep -E '^#[0-9]+ (\\[|CACHED)'; done    # 의존성 RUN 이 두 번 다 돈다\n"
     "cat > Dockerfile <<'EOF'\nFROM alpine:3.19\n# 의존성 빌드(오래 걸리는 흉내). 다시 돌면 빌드 번호가 바뀐다\n"
     "RUN echo \"deps-$(od -An -N4 -tu4 /dev/urandom | tr -d ' ')\" > /opt/deps.txt && sleep 4\nCOPY app.sh /app.sh\n"
     "ARG GIT_SHA=dev\nLABEL org.opencontainers.image.revision=$GIT_SHA\nRUN echo \"$GIT_SHA\" > /revision\nCMD [\"sh\", \"/app.sh\"]\nEOF\n"
     "for s in a1 b2; do docker build -q --build-arg GIT_SHA=$s -t api:1 . >/dev/null && docker run --rm api:1; done    # deps 번호가 같고 rev 만 바뀐다\n"
     "docker image inspect -f '{{index .Config.Labels \"org.opencontainers.image.revision\"}}' api:1\n\n"
     "# 자주 바뀌는 빌드 인자(커밋, 빌드 번호, 날짜)는 그 값을 쓰는 단계 바로 앞에서 ARG 로 선언한다\n"
     "# 여러 단계가 있으면 ARG 는 단계마다 따로 선언해야 하니, 마지막 단계의 끝쪽에만 두면 앞 단계 캐시도 지킬 수 있다",
     S3,
     [chk('의존성 RUN 줄과 app.sh 가 그대로이고, GIT_SHA 만 바꾼 두 빌드의 의존성 결과가 같다',
          'cd /tmp/work/api && md5sum -c /tmp/work/.md5_3 >/dev/null 2>&1 && grep -qxF "$(cat /tmp/work/.run3)" Dockerfile && ' + API +
          'a=$(docker run --rm --entrypoint cat api:chk /opt/deps.txt) && ' + API +
          '[ -n "$a" ] && [ "$(docker run --rm --entrypoint cat api:chk /opt/deps.txt)" = "$a" ]'),
      chk('레이블과 /revision 이 빌드할 때 준 GIT_SHA 다',
          'cd /tmp/work/api && ' + API +
          '[ "$(docker image inspect -f "{{index .Config.Labels \\"org.opencontainers.image.revision\\"}}" api:chk)" = "$s" ] && '
          '[ "$(docker run --rm --entrypoint cat api:chk /revision)" = "$s" ]')])

# 4 --iidfile
S4 = setup(r'''mkdir -p svc && cd svc
echo "1.4.$(( $(rnd) % 9 ))" > VERSION
cat > Dockerfile <<'EOF'
FROM alpine:3.19
COPY VERSION /VERSION
CMD ["cat", "/VERSION"]
EOF
cat > ci.sh <<'EOF'
#!/bin/sh
# 이미지를 빌드하고, 만든 이미지 ID 를 배포 기록(deploy.log)에 "버전 ID" 로 남긴다.
# 태그는 붙이지 않는다(여러 작업이 동시에 돌아 같은 태그를 서로 덮어쓴다). 배포는 이 ID 로 한다.
cd /tmp/work/svc
docker build . > build.log 2>&1 || exit 1
ID=$(grep 'Successfully built' build.log | awk '{print $3}')
echo "$(cat VERSION) $ID" >> deploy.log
EOF
for v in 1.2.0 1.3.0; do printf '%s sha256:%s\n' "$v" "$(rnd | sha256sum | cut -d' ' -f1)" >> deploy.log; done
sh ci.sh
cp deploy.log /tmp/work/.deploy4''')

b.nt('"Successfully built" 줄이 사라진 CI 스크립트 고치기',
     '`/tmp/work/svc/ci.sh` 는 이미지를 빌드한 뒤 빌드 출력에서 `Successfully built <ID>` 줄을 찾아 배포 기록 `deploy.log` 에 `버전 ID` 를 남깁니다. '
     '빌드 서버를 BuildKit 으로 바꾼 뒤로 마지막 줄처럼 ID 가 비어 기록됩니다(`tail deploy.log`).\n\n'
     '`ci.sh` 를 고쳐, 실행할 때마다 `deploy.log` 끝에 `VERSION 내용` + 공백 + **그 실행에서 만든 이미지의 전체 ID**(`sha256:` 로 시작)를 한 줄 더하게 하세요.\n\n'
     '- 지금처럼 **태그는 붙이지 않고**, 빌드 진행 출력은 `build.log` 에 남깁니다.\n'
     '- `deploy.log` 에 이미 있는 줄은 고치지 않습니다.',
     'BuildKit 은 `Successfully built` 를 찍지 않습니다. 진행 출력을 글로 뜯는 대신 `docker build --help` 에서 **이미지 ID 를 파일에 써 주는** 옵션을 찾아보세요. '
     '`--metadata-file 파일` 도 빌드 결과를 JSON 으로 남기지만 digest 가 여러 종류라, 이미지 ID 만 필요하면 `--iidfile` 이 가장 확실합니다. `docker run --rm <ID>` 로 그 ID 가 맞는지 봅니다.',
     "cd /tmp/work/svc\ntail -2 deploy.log    # 마지막 줄에 ID 가 없다\n"
     "cat > ci.sh <<'EOF'\n#!/bin/sh\ncd /tmp/work/svc\ndocker build --iidfile .iid . > build.log 2>&1 || exit 1\n"
     "ID=$(cat .iid)\necho \"$(cat VERSION) $ID\" >> deploy.log\nEOF\n"
     "sh ci.sh && tail -1 deploy.log\ndocker run --rm $(tail -1 deploy.log | cut -d' ' -f2)\n\n"
     "# docker build -q 도 ID 를 찍지만 진행 출력이 사라져 실패 원인을 볼 수 없다\n"
     "# 태그로 다시 찾으면(docker image inspect 태그) 동시에 돈 다른 작업의 이미지를 집을 수 있다. --iidfile 은 이 빌드가 만든 것만 쓴다",
     S4,
     [chk('ci.sh 실행마다 deploy.log 에 그 빌드의 버전과 전체 이미지 ID 가 남고, 예전 줄은 그대로다',
          'cd /tmp/work/svc && cp VERSION /tmp/work/.v4 && cp deploy.log /tmp/work/.d4 && n=$(wc -l < /tmp/work/.deploy4) && '
          'v="9.$(od -An -N2 -tu2 /dev/urandom | tr -d " ").0" && echo $v > VERSION && sh ci.sh >/dev/null 2>&1; '
          'l=$(tail -1 deploy.log); id=${l#* }; '
          '[ "$(head -n $n deploy.log | md5sum)" = "$(md5sum < /tmp/work/.deploy4)" ] && [ "${l%% *}" = "$v" ] && '
          'echo "$id" | grep -Eqx "sha256:[0-9a-f]{64}" && [ "$(docker run --rm $id 2>/dev/null)" = "$v" ]; '
          'r=$?; cp /tmp/work/.v4 VERSION; cp /tmp/work/.d4 deploy.log; exit $r'),
      chk('ci.sh 가 만든 이미지에 태그가 없고, 빌드 진행 출력이 build.log 에 남는다',
          'cd /tmp/work/svc && cp deploy.log /tmp/work/.d4 && sh ci.sh >/dev/null 2>&1; l=$(tail -1 deploy.log); id=${l#* }; '
          'grep -q "COPY VERSION" build.log && [ -n "$id" ] && [ "$(docker image inspect -f "{{len .RepoTags}}" "$id" 2>/dev/null)" = "0" ]; '
          'r=$?; cp /tmp/work/.d4 deploy.log; exit $r')])

if __name__ == '__main__':
    preview(b)
