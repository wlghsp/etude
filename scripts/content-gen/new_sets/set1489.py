import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1489: 배포 파이프라인 단원 156(레지스트리 운영) 실습 5 — 세트 1468 뒤에 둔다. 실습 5개 + 퀴즈 2개(실습 71%).
# 근거: 2026-12-18 4차 보강. 단원 155(CI/CD 기초)는 세트 8개, 156 은 1041·1109·1125·1224·1468 다섯 개라 156 이 더 얇다.
# 샌드박스 docker(dind, busybox 셸, curl·jq 없음, nc·wget 있음): 진짜 registry:2 와 docker build·push·pull. 이미지는 quest-images.txt 안의 alpine:3.19·3.20·registry:2 만 쓴다.
# 비교한 세트: 1041(커밋 해시 태그·재빌드 없는 승격·compose digest 고정·운영 빌드 찾기·보존 목록), 1109(DR 복제·테스트 통과해야 push·덮어쓰인 태그 찾기·이동 태그·config.json·읽기 전용),
#   1125(멀티 아키텍처·빌드 캐시), 1468(htpasswd·GC·가장 무거운 이미지·빠진 blob·멀티스테이지 크기), 744:7(FROM 을 digest 로), 1285·234·346·485(.dockerignore), 528·529(기본·오류).
#   새 각도: pull-through 캐시 미러(중앙이 멈춰도 받기, 진짜 프록시인지는 중앙에만 새로 올린 이미지로 채점),
#   릴리스 태그 덮어쓰기를 막는 push 스크립트(Accept 없는 HEAD 가 OCI index 에 404 를 주는 함정, rc 까지 막는 glob 함정),
#   QA 통과 rc 와 digest 가 다른 prod 태그 감사(다시 빌드·엉뚱한 rc 승격)와 바로잡기, 취약 베이스 층(alpine 3.19)을 물려받은 태그 찾기(간접 상속 포함),
#   레이어에 남은 .env 를 blob 으로 찾기(RUN rm 으로는 안 지워짐)와 깨끗한 태그 올리기.
#   멀티스테이지로 줄이기는 1468:5 에 있어 뺐다. 태그 불변성과 digest 고정은 퀴즈로(1041:3 이 compose digest 고정 실습).
# 2026-12-18 dind(docker 29, registry 2.8)에서 확인: Accept 없이 GET/HEAD 하면 기본 빌드(OCI index)는 404, 프록시 미러는 중앙을 kill 해도 캐시한 태그를 pull 할 수 있고
#   캐시하지 않은 태그는 not found, 베이스를 push 한 뒤 그 위에 빌드한 이미지의 첫 층 digest 는 베이스 층 digest 와 같다. 정답 기준값은 /var/tmp/.lab_* (위협 모델 안).

def put(path, text):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"

ACCEPT = 'Accept: application/vnd.oci.image.index.v1+json, application/vnd.oci.image.manifest.v1+json, application/vnd.docker.distribution.manifest.list.v2+json, application/vnd.docker.distribution.manifest.v2+json'

# 셸 도우미(setup·체크 공용)
FN = r'''A='ACCEPT'
U=${U:-http://localhost:5000}
dig() { wget -S -q --header "$A" -O /dev/null "$U/v2/$1/manifests/$2" 2>&1 | tr -d '\r' | awk '/Docker-Content-Digest/ {print $2}'; }
man() { m=$(wget -qO- --header "$A" "$U/v2/$1/manifests/$2" 2>/dev/null | tr -d '\n')
  case "$m" in *'"manifests"'*) d=$(echo "$m" | grep -o 'sha256:[0-9a-f]*' | head -1); m=$(wget -qO- --header "$A" "$U/v2/$1/manifests/$d" 2>/dev/null | tr -d '\n');; esac; echo "$m"; }
layers() { man "$1" "$2" | sed 's/.*"layers"//' | grep -o 'sha256:[0-9a-f]*'; }
tags() { wget -qO- "$U/v2/$1/tags/list" 2>/dev/null | sed 's/.*"tags":\[//; s/\].*//; s/"//g' | tr ',' '\n' | grep . | sort; }
'''.replace('ACCEPT', ACCEPT)

COMMON = r'''set -e
docker rm -f -v $(docker ps -aq) >/dev/null 2>&1 || true
docker network rm regnet >/dev/null 2>&1 || true
docker images --format '{{.Repository}}:{{.Tag}}' | grep -E '^(localhost:500[0-9]/|shop-build)' | xargs -r docker rmi -f >/dev/null 2>&1 || true
rm -rf /srv/ci /srv/web /tmp/*.txt /var/tmp/.lab_*; mkdir -p /srv
for i in alpine:3.20 alpine:3.19 registry:2; do docker image inspect $i >/dev/null 2>&1 || docker pull -q $i >/dev/null; done
up5000() { for i in $(seq 1 60); do wget -qO- -T 1 http://localhost:5000/v2/ >/dev/null 2>&1 && return 0; sleep 0.5; done; return 1; }
reg() { docker run -d --name reg -p 5000:5000 registry:2 >/dev/null; up5000; }
rn() { echo $(( $(od -An -N1 -tu1 /dev/urandom) % $1 )); }
# img 저장소:태그 무작위바이트 [FROM]: 단일 manifest 이미지(--provenance=false)를 만들어 localhost:5000 에 올린다
img() { d=$(mktemp -d); printf 'FROM %s\nRUN head -c %s /dev/urandom > /data.bin\nCMD ["ls", "-l", "/data.bin"]\n' "${3:-alpine:3.20}" "$2" > "$d/Dockerfile"
  docker build -q --no-cache --provenance=false -t "localhost:5000/$1" "$d" >/dev/null; rm -rf "$d"; docker push -q "localhost:5000/$1" >/dev/null; }
rmlocal() { docker images --format '{{.Repository}}:{{.Tag}}' | grep '^localhost:500[0-9]/' | xargs -r docker rmi -f >/dev/null 2>&1 || true; }
''' + FN

def setup(body):
    return put('/var/tmp/.s.sh', COMMON + body) + ' && sh /var/tmp/.s.sh; rc=$?; rm -f /var/tmp/.s.sh; exit $rc'

def C(body):
    return FN + body

RAND = 'R=$(od -An -N2 -tu2 /dev/urandom | tr -d " ")'

# 채점 전에 중앙(up)이 떠 있게 한다(앞 채점이 끊겨 멈춘 채 남았어도). 이미 떠 있으면 아무 일도 하지 않는다
UPWAIT = 'docker start up >/dev/null 2>&1; for i in $(seq 1 20); do wget -qO- -T 1 http://localhost:5000/v2/ >/dev/null 2>&1 && break; sleep 0.25; done; '

# 1: 중앙 레지스트리 up (regnet 안에서 http://up:5000, 호스트 포트 5000)
IMGS1 = 'team/app:1.0 team/worker:1.0 team/web:2.1'
S1 = setup(r'''docker network create regnet >/dev/null
docker run -d --name up --network regnet -p 5000:5000 registry:2 >/dev/null; up5000
for x in ''' + IMGS1 + r'''; do img $x 4000; done
rmlocal
''')

# 2: 덮어쓰기를 못 막는 릴리스 스크립트. 로컬 빌드 이미지 둘(a, b)
REL2 = '''#!/bin/sh
# 사용: release.sh <로컬 이미지> <태그>   예) release.sh shop-build:a 1.2.0
# 정식 릴리스 태그(숫자.숫자.숫자)는 한 번 올리면 덮어쓰지 않는다. -rc.N 같은 시험 태그는 다시 올려도 된다.
set -e
IMG=$1; TAG=$2; REPO=localhost:5000/shop
case "$TAG" in
  [0-9]*.[0-9]*.[0-9]*)
    if wget -q --spider "http://localhost:5000/v2/shop/manifests/$TAG" 2>/dev/null; then
      echo "이미 있는 릴리스 태그입니다: $TAG" >&2; exit 1
    fi;;
esac
docker tag "$IMG" "$REPO:$TAG"
docker push -q "$REPO:$TAG"
'''
S2 = setup(r'''reg
mkdir -p /srv/ci
''' + put('/srv/ci/release.sh', REL2) + r'''
chmod +x /srv/ci/release.sh
for v in a b; do d=$(mktemp -d); printf 'FROM alpine:3.20\nRUN echo %s > /build && head -c 2000 /dev/urandom > /data.bin\n' $v > $d/Dockerfile
  docker build -q --no-cache -t shop-build:$v $d >/dev/null; rm -rf $d; done
for t in 1.0.0 1.1.0; do docker tag shop-build:a localhost:5000/shop:$t; docker push -q localhost:5000/shop:$t >/dev/null; done
for t in 1.0.0 1.1.0; do dig shop $t > /var/tmp/.lab_d$t; [ -s /var/tmp/.lab_d$t ]; done
docker tag shop-build:a localhost:5000/shop:1.2.0-rc.1; docker push -q localhost:5000/shop:1.2.0-rc.1 >/dev/null
rmlocal
''')

# 3: dev/shop 의 rc 들, QA 통과 목록, prod/shop. 두 버전이 잘못 승격돼 있다(다시 빌드 1, 엉뚱한 rc 1)
S3 = setup(r'''reg
mkdir -p /srv/ci; : > /srv/ci/qa-passed.txt
a=$(rn 5); b=$(( (a + 1 + $(rn 4)) % 5 )); i=0; : > /var/tmp/.lab_bad
for v in 1.0.0 1.1.0 1.2.0 1.3.0 1.4.0; do
  n=$(( 2 + $(rn 2) )); for r in $(seq 1 $n); do img dev/shop:$v-rc$r 1500; done
  q=$(( 1 + $(rn $n) )); echo "$v $v-rc$q" >> /srv/ci/qa-passed.txt
  if [ $i = $a ]; then img prod/shop:$v 1500; echo $v >> /var/tmp/.lab_bad
  else
    if [ $i = $b ]; then w=$(( q % n + 1 )); echo $v >> /var/tmp/.lab_bad; else w=$q; fi
    docker tag localhost:5000/dev/shop:$v-rc$w localhost:5000/prod/shop:$v; docker push -q localhost:5000/prod/shop:$v >/dev/null
  fi
  i=$((i+1))
done
img dev/shop:1.5.0-rc1 1500
while read v t; do d=$(dig dev/shop $t); [ -n "$d" ]; echo "$v $d"; done < /srv/ci/qa-passed.txt > /var/tmp/.lab_qa
sort -o /var/tmp/.lab_bad /var/tmp/.lab_bad
rmlocal
''')

# 4: base/alpine 3.19(취약)·3.20, 앱 이미지 여섯 개 + api:1.0 위에 만든 tools:1
APPS4 = 'api:1.0 api:1.1 worker:2.0 worker:2.1 web:5.0 batch:0.9'
S4 = setup(r'''reg
for b in 3.19 3.20; do docker tag alpine:$b localhost:5000/base/alpine:$b; docker push -q localhost:5000/base/alpine:$b >/dev/null; done
set -- ''' + APPS4 + r'''
k=$(rn 6); : > /var/tmp/.lab_old; i=0
for t in "$@"; do
  if [ $i = $k ]; then b=3.20; elif [ $(( i % 3 )) = 0 ]; then b=3.19; else b=3.$(( 19 + $(rn 2) )); fi
  img $t $(( 500 + i * 100 )) localhost:5000/base/alpine:$b; [ $b = 3.19 ] && echo $t >> /var/tmp/.lab_old; i=$((i+1))
done
img tools:1 300 localhost:5000/api:1.0
grep -qx 'api:1.0' /var/tmp/.lab_old && echo tools:1 >> /var/tmp/.lab_old
sort -o /var/tmp/.lab_old /var/tmp/.lab_old
rmlocal
''')

# 5: web 3.0~3.3. 두 태그는 빌드할 때 .env 가 함께 들어갔다
DF5 = '''FROM alpine:3.20
WORKDIR /app
COPY . .
# 비밀은 이미지에 남기지 않는다(?)
RUN rm -f .env && sh build.sh > /usr/local/bin/hello && chmod +x /usr/local/bin/hello
CMD ["hello"]
'''
BUILD5 = '''#!/bin/sh
printf '#!/bin/sh\\necho "web %s ok"\\n' "$(cat /app/VERSION)"
'''
S5 = setup(r'''reg
mkdir -p /srv/web
''' + put('/srv/web/Dockerfile', DF5) + '\n' + put('/srv/web/build.sh', BUILD5) + r'''
a=$(rn 4); b=$(( (a + 1 + $(rn 3)) % 4 )); i=0; : > /var/tmp/.lab_env
for v in 3.0 3.1 3.2 3.3; do
  d=$(mktemp -d); cp /srv/web/Dockerfile /srv/web/build.sh $d/; echo $v > $d/VERSION
  if [ $i = $a ] || [ $i = $b ]; then printf 'DB_PASSWORD=%s\nSTRIPE_KEY=sk_live_%s\n' "$(od -An -N8 -tx1 /dev/urandom | tr -d ' \n')" "$(od -An -N12 -tx1 /dev/urandom | tr -d ' \n')" > $d/.env; echo $v >> /var/tmp/.lab_env; fi
  docker build -q --no-cache --provenance=false -t localhost:5000/web:$v $d >/dev/null; docker push -q localhost:5000/web:$v >/dev/null; rm -rf $d; i=$((i+1))
done
echo 3.4 > /srv/web/VERSION
S="sk_live_$(od -An -N12 -tx1 /dev/urandom | tr -d ' \n')"; echo "$S" > /var/tmp/.lab_secret
printf 'DB_PASSWORD=%s\nSTRIPE_KEY=%s\n' "$(od -An -N8 -tx1 /dev/urandom | tr -d ' \n')" "$S" > /srv/web/.env
sha256sum < /srv/web/.env > /var/tmp/.lab_envsum
rmlocal
''')

b = SetBuilder(1489, '레지스트리 운영 실습 5: pull-through 캐시 미러, 릴리스 태그 덮어쓰기 막기, 검증 안 된 prod 태그 감사, 취약 베이스를 물려받은 이미지, 층에 남은 .env',
               '진짜 레지스트리(registry:2)로 배포 파이프라인의 신뢰를 지킵니다. 중앙이 멈춰도 받을 수 있는 pull-through 캐시 미러를 띄우고, 릴리스 태그를 덮어쓰지 못하게 push 스크립트를 고치고, '
               'QA 를 통과한 이미지와 digest 가 다른 prod 태그를 찾아 바로잡고, 취약한 베이스 층을 물려받은 이미지와 층에 .env 가 남은 이미지를 레지스트리 API 로 찾습니다.',
               'docker', '배포 파이프라인', 156, 0, '🗄️',
               [{"title": "Registry as a pull through cache", "url": "https://distribution.github.io/distribution/recipes/mirror/"},
                {"title": "Registry HTTP API V2", "url": "https://distribution.github.io/distribution/spec/api/"},
                {"title": "OCI Image Manifest (layers)", "url": "https://github.com/opencontainers/image-spec/blob/main/manifest.md"},
                {"title": "docker build: .dockerignore", "url": "https://docs.docker.com/build/concepts/context/#dockerignore-files"}], 1489)
b.use_case = '중앙 레지스트리 장애에 대비하거나, 운영 이미지가 정말 검증한 그 이미지인지, 취약한 베이스·비밀 파일이 든 이미지가 어디 있는지 레지스트리에서 바로 가려낼 때 써요.'

# 1
b.nt('중앙 레지스트리가 멈춰도 받을 수 있게 pull-through 캐시 미러 띄우기',
     '중앙 레지스트리 `up` 은 호스트 포트 5000 이고, 도커 네트워크 `regnet` 안에서는 `http://up:5000` 입니다. 빌드 서버들이 매번 중앙에서 받아 회선이 붐비고, 중앙을 점검하는 동안에는 배포가 멈춥니다.\n\n'
     '- 이름 `mirror`, 호스트 포트 **5001** 로 `up` 을 바라보는 **pull-through 캐시** 레지스트리를 띄우세요. 미러에 없는 이미지는 중앙에서 가져와 담아 둡니다.\n'
     f'- 이번 배포에 쓸 이미지 세 개(`{IMGS1.replace(" ", "`, `")}`)를 미러로(`localhost:5001/...`) 받아 캐시를 채우세요.\n\n'
     '채점은 중앙을 잠시 멈추고 세 이미지를 미러에서 다시 받아 봅니다. 또 중앙에만 새로 올린 이미지를 미러로 받아 봅니다.',
     'registry:2 는 환경 변수 `REGISTRY_PROXY_REMOTEURL` 하나로 프록시 모드가 됩니다. 미러 컨테이너가 `up` 이라는 이름을 풀려면 같은 네트워크(`--network regnet`)에 있어야 합니다. '
     '이미지를 미러에 직접 push 해 두는 것은 캐시가 아닙니다(프록시 모드 레지스트리는 push 를 받지 않습니다).',
     "docker run -d --name mirror --network regnet -p 5001:5000 -e REGISTRY_PROXY_REMOTEURL=http://up:5000 registry:2\nsleep 2\n"
     f"for i in {IMGS1}; do docker pull localhost:5001/$i; done\nsleep 2\n"
     "docker stop up; docker rmi localhost:5001/team/app:1.0; docker pull localhost:5001/team/app:1.0; docker start up      # 중앙이 멈춰도 받아진다\n\n"
     "# 미러는 처음 받을 때 중앙에서 가져와 담고, 다음부터는 담아 둔 것을 준다. 한 번도 받지 않은 이미지는 중앙이 멈추면 못 받는다\n"
     "# Docker Hub 미러는 dockerd 의 registry-mirrors 설정으로 붙이지만, 사설 레지스트리는 이렇게 미러 주소로 직접 받는다",
     S1,
     [chk('미러는 중앙에만 있는 새 이미지도 받아 온다',
          UPWAIT + RAND + '; docker tag alpine:3.20 localhost:5000/team/probe:$R && docker push -q localhost:5000/team/probe:$R >/dev/null 2>&1 && docker rmi -f localhost:5000/team/probe:$R >/dev/null 2>&1; '
          'timeout 8 docker pull -q localhost:5001/team/probe:$R >/dev/null 2>&1; rc=$?; docker rmi -f localhost:5001/team/probe:$R >/dev/null 2>&1; exit $rc'),
      chk('중앙이 멈춰도 세 이미지를 미러에서 받는다',
          'docker inspect up >/dev/null 2>&1 || exit 1; trap "docker start up >/dev/null 2>&1" EXIT; trap "exit 1" INT TERM HUP; docker kill up >/dev/null 2>&1; rc=0; '
          'for i in ' + IMGS1 + '; do docker rmi -f localhost:5001/$i >/dev/null 2>&1; timeout 3 docker pull -q localhost:5001/$i >/dev/null 2>&1 || rc=1; done; '
          + UPWAIT + 'exit $rc')])

# 2
REL_CALL = 'sh /srv/ci/release.sh'
b.nt('릴리스 태그를 덮어쓰지 못하게 push 스크립트 고치기',
     '`/srv/ci/release.sh <로컬 이미지> <태그>` 는 이미지를 `localhost:5000/shop:<태그>` 로 올립니다. 규칙은 이렇습니다.\n\n'
     '- 정식 릴리스 태그(`숫자.숫자.숫자`, 예: `1.0.0`)는 레지스트리에 **이미 있으면** push 하지 않고 0 이 아닌 값으로 끝난다.\n'
     '- 새 릴리스 태그와 시험 태그(예: `1.2.0-rc.1`)는 push 하고 0 으로 끝난다. 시험 태그는 같은 이름으로 다시 올려도 된다.\n\n'
     '그런데 어제 누가 실수로 `shop-build:b` 를 `1.0.0` 으로 이 스크립트에 넘겼는데 막지 못하고 올라가 버렸습니다(바로 되돌렸습니다). 위 규칙대로 동작하게 스크립트를 고치세요. '
     '로컬 이미지 `shop-build:a`·`shop-build:b` 로 시험해 봐도 되지만, `1.0.0`·`1.1.0` 을 실제로 덮어쓰면 안 됩니다.',
     '이 레지스트리의 이미지는 기본 빌드(OCI index)입니다. `wget -S --spider` 로 지금 스크립트가 보내는 요청을 그대로 보내 응답 코드를 보세요. manifest 를 물을 때는 받을 형식을 `Accept` 헤더로 알려야 합니다. '
     '`case` 의 `*` 는 "숫자들"이 아니라 "아무 글자"입니다. 정확한 모양은 `grep -Eq \'^[0-9]+\\.[0-9]+\\.[0-9]+$\'` 처럼 봅니다.',
     "wget -S --spider http://localhost:5000/v2/shop/manifests/1.0.0 2>&1 | grep HTTP/      # Accept 가 없으면 있는 태그도 404\n"
     "cat > /srv/ci/release.sh <<'EOF'\n#!/bin/sh\nset -e\nIMG=$1; TAG=$2; REPO=localhost:5000/shop\n"
     f"A='{ACCEPT}'\n"
     "if echo \"$TAG\" | grep -Eq '^[0-9]+\\.[0-9]+\\.[0-9]+$'; then\n"
     "  st=$(wget -S --spider --header \"$A\" \"http://localhost:5000/v2/shop/manifests/$TAG\" 2>&1 | awk '/^ *HTTP\\// {c=$2} END {print c}')\n"
     "  case \"$st\" in\n    404) ;;\n    200) echo \"이미 있는 릴리스 태그입니다: $TAG\" >&2; exit 1;;\n    *) echo \"레지스트리를 확인하지 못했습니다($st). 올리지 않습니다\" >&2; exit 2;;\n  esac\nfi\n"
     "docker tag \"$IMG\" \"$REPO:$TAG\"\ndocker push -q \"$REPO:$TAG\"\nEOF\n"
     "sh /srv/ci/release.sh shop-build:b 1.0.0; echo \"rc=$?\"      # 거부\nsh /srv/ci/release.sh shop-build:b 1.2.0-rc.1; echo \"rc=$?\"      # 다시 올림\n\n"
     "# Accept 없이 물으면 registry:2 는 OCI index 를 '없다'(404)로 답해, 확인이 늘 '없음'이 되어 덮어쓴다\n"
     "# 확인이 실패(레지스트리 오류·네트워크)했을 때 '없음'으로 보면 같은 사고가 난다. 200·404 가 아니면 올리지 않는다",
     S2,
     [chk('이미 있는 릴리스 태그는 덮어쓰지 않고 실패로 끝난다',
          C('d0=$(cat /var/tmp/.lab_d1.0.0); [ -n "$d0" ] || exit 1; ' + REL_CALL + ' shop-build:b 1.0.0 >/dev/null 2>&1 && exit 1; [ "$(dig shop 1.0.0)" = "$d0" ]')),
      chk('새 릴리스 태그는 올린다',
          C(RAND + '; ' + REL_CALL + ' shop-build:b 1.9.$R >/dev/null 2>&1 && [ -n "$(dig shop 1.9.$R)" ] && [ -s /var/tmp/.lab_d1.1.0 ] && [ "$(dig shop 1.1.0)" = "$(cat /var/tmp/.lab_d1.1.0)" ]')),
      chk('시험 태그는 다시 올릴 수 있다',
          C(RAND + '; ' + REL_CALL + ' shop-build:a 2.0.0-rc.$R >/dev/null 2>&1 && d1=$(dig shop 2.0.0-rc.$R) && ' + REL_CALL + ' shop-build:b 2.0.0-rc.$R >/dev/null 2>&1 && '
            'd2=$(dig shop 2.0.0-rc.$R) && [ -n "$d1" ] && [ -n "$d2" ] && [ "$d1" != "$d2" ]'))])

# 3
b.nt('QA 를 통과한 이미지와 다른 prod 태그 찾아 바로잡기',
     '`localhost:5000/dev/shop` 에는 버전마다 시험 빌드(`1.2.0-rc1`, `1.2.0-rc2` …)가 있고, QA 를 통과한 것이 `/srv/ci/qa-passed.txt` 에 `버전 dev태그` 꼴로 적혀 있습니다. '
     '`localhost:5000/prod/shop:<버전>` 은 그 QA 통과 이미지를 **다시 빌드하지 않고** 그대로 올린 것이어야 합니다.\n\n'
     '1. QA 통과 이미지와 다른 이미지를 가리키는 prod 태그(버전)를 한 줄에 하나씩 `/tmp/unverified.txt` 에 쓰세요.\n'
     '2. 그 태그들이 QA 통과 이미지를 가리키게 바로잡으세요. prod 에 새 태그를 만들지는 않습니다(`1.5.0` 은 아직 QA 전입니다).',
     '같은 이미지인지는 태그 이름이 아니라 digest 로 봅니다. 응답 헤더 `Docker-Content-Digest` 는 `wget -S -q --header "Accept: ..." -O /dev/null 주소 2>&1` 에서 보입니다. '
     '바로잡을 때는 dev 이미지를 받아 이름표만 prod 로 바꿔 올립니다(`docker pull -q`·`docker push -q` 의 `-q` 는 진행 표시를 줄입니다). `docker buildx imagetools inspect 이미지 --format \'{{.Manifest.Digest}}\'` 로도 digest 가 나옵니다.',
     f"A='{ACCEPT}'\n"
     "digest() { wget -S -q --header \"$A\" -O /dev/null http://localhost:5000/v2/$1/manifests/$2 2>&1 | tr -d '\\r' | awk '/Docker-Content-Digest/ {print $2}'; }\n"
     "while read v t; do [ \"$(digest prod/shop $v)\" = \"$(digest dev/shop $t)\" ] || echo $v; done < /srv/ci/qa-passed.txt | tee /tmp/unverified.txt\n"
     "for v in $(cat /tmp/unverified.txt); do t=$(awk -v v=$v '$1==v {print $2}' /srv/ci/qa-passed.txt)\n"
     "  docker pull -q localhost:5000/dev/shop:$t && docker tag localhost:5000/dev/shop:$t localhost:5000/prod/shop:$v && docker push -q localhost:5000/prod/shop:$v\ndone\n"
     "while read v t; do echo \"$v $(digest prod/shop $v) $(digest dev/shop $t)\"; done < /srv/ci/qa-passed.txt\n\n"
     "# prod 가 dev 의 '어느' 이미지와 같은지만 보면, QA 에서 떨어진 rc 를 올린 경우를 놓친다. QA 기록과 짝지어 비교한다\n"
     "# 다시 빌드한 이미지는 소스가 같아도 digest 가 다르다. 운영에서는 승격 도구(crane copy, skopeo copy)가 받지 않고 레지스트리끼리 복사한다",
     S3,
     [chk('바로잡을 태그를 모두, 그것만 적었다', '[ -s /var/tmp/.lab_bad ] && [ "$(grep . /tmp/unverified.txt 2>/dev/null | tr -d " \\t" | sort -u)" = "$(cat /var/tmp/.lab_bad)" ]'),
      chk('prod 태그가 모두 QA 통과 이미지와 같고 새 태그는 없다',
          C('[ "$(tags prod/shop | tr "\\n" " ")" = "1.0.0 1.1.0 1.2.0 1.3.0 1.4.0 " ] || exit 1; [ "$(grep -c . /var/tmp/.lab_qa)" = 5 ] || exit 1; while read v d; do [ -n "$d" ] && [ "$(dig prod/shop $v)" = "$d" ] || exit 1; done < /var/tmp/.lab_qa'))])

# 4
b.nt('취약한 베이스 층을 물려받은 이미지 찾기',
     '`alpine 3.19` 베이스에서 보안 문제가 나왔습니다. 사내 이미지는 레지스트리의 `localhost:5000/base/alpine:3.19` 또는 `base/alpine:3.20` 위에 만들어지고, 다른 사내 이미지 위에 다시 만든 이미지도 있습니다. '
     'Dockerfile 은 남아 있지 않습니다.\n\n'
     '`base` 저장소를 뺀 모든 이미지 가운데 **3.19 베이스 층을 담고 있는** 것을 `저장소:태그` 꼴(예: `api:9.9`)로 한 줄에 하나씩 `/tmp/rebuild.txt` 에 쓰세요.',
     '이미지는 층을 쌓은 것이라, 베이스 위에 만든 이미지의 manifest `layers` 에는 베이스의 층 digest 가 **그대로** 들어 있습니다. 저장소 목록은 `/v2/_catalog`, 태그는 `/v2/<저장소>/tags/list`, '
     '층 목록은 manifest(Accept 헤더 필요)의 `layers` 아래 `digest` 들입니다.',
     f"A='{ACCEPT}'\n"
     "layers() { wget -qO- --header \"$A\" http://localhost:5000/v2/$1/manifests/$2 | tr -d '\\n' | sed 's/.*\"layers\"//' | grep -o 'sha256:[0-9a-f]*'; }\n"
     "B=$(layers base/alpine 3.19); echo \"3.19 층: $B\"\n"
     "for r in $(wget -qO- http://localhost:5000/v2/_catalog | sed 's/.*\\[//; s/\\].*//; s/\"//g' | tr ',' ' '); do\n  case $r in base/*) continue;; esac\n"
     "  for t in $(wget -qO- http://localhost:5000/v2/$r/tags/list | sed 's/.*\"tags\":\\[//; s/\\].*//; s/\"//g' | tr ',' ' '); do\n"
     "    layers $r $t | grep -qx \"$B\" && echo $r:$t\n  done\ndone | sort > /tmp/rebuild.txt\ncat /tmp/rebuild.txt\n\n"
     "# tools:1 처럼 다른 사내 이미지 위에 만든 이미지도 맨 아래 층은 같아 함께 잡힌다. 이름(FROM 줄)만 보면 놓친다\n"
     "# 같은 층은 레지스트리에 한 번만 저장되고 여러 이미지가 나눠 쓴다. 베이스를 바꾸면 그 위 이미지는 모두 다시 빌드해야 한다",
     S4,
     [chk('/tmp/rebuild.txt 에 저장소:태그 만 한 줄씩 썼다', '[ -s /tmp/rebuild.txt ] && ! grep -vqE "^[[:space:]]*[a-z/]+:[A-Za-z0-9._-]+[[:space:]]*$" /tmp/rebuild.txt'),
      chk('3.19 층을 담은 이미지를 모두, 그것만 골랐다', '[ -s /var/tmp/.lab_old ] && [ "$(grep . /tmp/rebuild.txt | tr -d " \\t" | sort -u)" = "$(cat /var/tmp/.lab_old)" ]')])

# 5
LAYER5 = ('for L in $(layers web 3.4); do wget -qO- "http://localhost:5000/v2/web/blobs/$L" 2>/dev/null > /var/tmp/.lab_blob || exit 1; '
          'tar -tzf /var/tmp/.lab_blob 2>/dev/null | grep -qE "(^|/)\\.env$" && exit 1; gunzip -c /var/tmp/.lab_blob 2>/dev/null | grep -qF "$S" && exit 1; done; rm -f /var/tmp/.lab_blob; exit 0')
b.nt('레이어에 남은 .env 찾고 깨끗한 이미지 올리기',
     '`localhost:5000/web` 의 태그 `3.0`~`3.3` 은 `/srv/web/Dockerfile` 로 빌드했습니다. Dockerfile 은 `COPY . .` 다음 `RUN rm -f .env` 로 비밀 파일을 지웁니다. 그런데 개발자 PC 에 따라 빌드 폴더에 `.env` 가 있던 때가 있었습니다.\n\n'
     '1. 레지스트리의 층(blob) 안에 `.env` 파일이 들어 있는 태그를 한 줄에 하나씩 `/tmp/env_tags.txt` 에 쓰세요.\n'
     '2. `/srv/web` 으로 `localhost:5000/web:3.4` 를 빌드해 올리되, 어느 층에도 `.env` 가 들어가지 않게 하세요. 실행하면 `web 3.4 ok` 가 나와야 하고, '
     '개발에 쓰는 `/srv/web/.env` 는 그대로 둡니다.',
     '층은 tar.gz 입니다. `wget -qO- http://localhost:5000/v2/web/blobs/<층 digest> | tar -tzf -` 로 그 층에 든 파일 목록이 보입니다. 뒤 층의 `rm` 은 앞 층의 파일을 가리는 표시(`.wh.` 파일)만 남깁니다. '
     '빌드 폴더에서 이미지로 보내지 않을 파일은 빌드 폴더의 제외 목록 파일에 적습니다.',
     f"A='{ACCEPT}'\n"
     "layers() { m=$(wget -qO- --header \"$A\" http://localhost:5000/v2/web/manifests/$1 | tr -d '\\n')\n"
     "  case \"$m\" in *'\"manifests\"'*) m=$(wget -qO- --header \"$A\" http://localhost:5000/v2/web/manifests/$(echo \"$m\" | grep -o 'sha256:[0-9a-f]*' | head -1) | tr -d '\\n');; esac\n"
     "  echo \"$m\" | sed 's/.*\"layers\"//' | grep -o 'sha256:[0-9a-f]*'; }\n"
     "for t in 3.0 3.1 3.2 3.3; do for L in $(layers $t); do\n"
     "  wget -qO- http://localhost:5000/v2/web/blobs/$L | tar -tzf - | grep -qE '(^|/)\\.env$' && { echo $t; break; }\ndone; done | tee /tmp/env_tags.txt\n"
     "cd /srv/web && printf '.env\\n.env.*\\n' > .dockerignore\n"
     "docker build -t localhost:5000/web:3.4 . && docker push localhost:5000/web:3.4\ndocker run --rm localhost:5000/web:3.4\n"
     "for L in $(layers 3.4); do wget -qO- http://localhost:5000/v2/web/blobs/$L | tar -tzf - | grep -E '(^|/)\\.?wh|\\.env' ; done; echo 확인끝\n\n"
     "# COPY 한 층에 .env 가 그대로 있고, RUN rm 은 다음 층에 '.wh..env' 가림 표시만 더한다. 이미지를 받은 사람은 앞 층을 풀어 읽을 수 있다\n"
     "# 이미 나간 3.x 태그의 비밀은 바꾸고(교체), 그 태그는 레지스트리에서 지운 뒤 GC 한다(1468 참고)",
     S5,
     [chk('.env 가 든 태그를 모두, 그것만 적었다', '[ -s /var/tmp/.lab_env ] && [ "$(grep . /tmp/env_tags.txt 2>/dev/null | tr -d " \\t" | sort -u)" = "$(sort -u /var/tmp/.lab_env)" ]'),
      chk('web:3.4 가 실행되고 개발용 .env 는 그대로다',
          'docker rmi -f localhost:5000/web:3.4 >/dev/null 2>&1; docker pull -q localhost:5000/web:3.4 >/dev/null 2>&1 && [ "$(docker run --rm localhost:5000/web:3.4 2>/dev/null)" = "web 3.4 ok" ] && '
          '[ "$(sha256sum < /srv/web/.env)" = "$(cat /var/tmp/.lab_envsum)" ]'),
      chk('web:3.4 의 어느 층에도 .env 와 그 비밀이 없다', C('S=$(cat /var/tmp/.lab_secret); [ -n "$S" ] && [ -n "$(layers web 3.4)" ] || exit 1; ' + LAYER5))])

b.choice('노드마다 다른 이미지가 도는 이유',
         '운영 Deployment 는 `registry.corp.example/shop:1.4` 를 `imagePullPolicy: IfNotPresent` 로 씁니다. 급한 수정 이미지를 같은 `1.4` 태그로 다시 push 했더니, '
         '새로 추가한 노드의 Pod 만 수정된 동작을 하고 기존 노드의 Pod 는 예전 동작을 합니다. 가장 알맞은 설명과 대응은?',
         '노드는 "이 이름의 이미지가 이미 있는가" 만 봅니다.',
         ['기존 노드는 처음 받은 1.4 를 계속 쓴다. 배포는 digest 로 고정하고 릴리스 태그 덮어쓰기는 막는다',
          '레지스트리가 노드별로 캐시를 따로 둔다. 레지스트리를 재시작하면 모든 노드가 새 1.4 를 받는다',
          '정책을 Always 로 바꾸면 된다. 그러면 태그를 덮어써도 언제나 모든 Pod 가 같은 이미지를 쓴다',
          '새 노드의 containerd 가 더 새 버전이라 같은 manifest 의 층을 다른 순서로 풀어서 생긴 일이다'], 0,
         'IfNotPresent 는 노드에 같은 이름의 이미지가 있으면 받지 않으므로, 기존 노드에는 예전 1.4 가 남고 새 노드만 새 1.4 를 받습니다. '
         'Always 로 바꿔도 Pod 가 재시작된 시점에 따라 노드마다 다른 이미지를 받을 수 있어 근본 대책이 아닙니다. 배포 파일은 `이름@sha256:...` 로 고정하고(1041), '
         '레지스트리나 push 스크립트에서 릴리스 태그를 덮어쓰지 못하게 해야 "1.4" 가 늘 같은 이미지를 뜻합니다. 레지스트리는 노드별 캐시를 두지 않습니다.')

b.fill('registry:2 를 pull-through 캐시로 띄우는 설정',
       '사내 중앙 레지스트리 `http://up:5000` 을 바라보는 캐시 미러를 띄우려 합니다. 빈칸에 들어갈 환경 변수 이름의 끝부분은?',
       '"원격 주소" 를 영어로 붙여 쓴 말입니다.',
       'docker run -d --name mirror -p 5001:5000 -e REGISTRY_PROXY_{0}=http://up:5000 registry:2',
       ['REMOTEURL', 'UPSTREAM', 'MIRROR', 'TARGET'], [0],
       '설정 파일의 `proxy.remoteurl` 이 환경 변수로는 `REGISTRY_PROXY_REMOTEURL` 입니다(점을 밑줄로, 대문자로). 이 값이 있으면 registry:2 는 읽기 전용 프록시가 되어, '
       '없는 이미지는 원격에서 받아 담아 두고 push 는 받지 않습니다. 원격이 인증을 쓰면 `REGISTRY_PROXY_USERNAME`·`REGISTRY_PROXY_PASSWORD` 를 함께 줍니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    2: '''# 확인하려고 보낸 요청에 Accept 가 없어, 있는 태그도 404(없음)로 나온다
wget -S --spider http://localhost:5000/v2/shop/manifests/1.0.0

# imagetools inspect 는 필요한 Accept 를 붙여 묻는다. 있으면 성공하고 없으면 not found 로 실패한다.
# 그 밖의 실패(레지스트리 오류)를 "없음" 으로 여기면 또 덮어쓸 수 있으니 올리지 않고 끝낸다.
# case 의 * 는 아무 글자나 맞아 1.2.0-rc.1 도 걸린다. 정규식으로 숫자 셋일 때만 고른다
```edit /srv/ci/release.sh
-case "$TAG" in
-  [0-9]*.[0-9]*.[0-9]*)
-    if wget -q --spider "http://localhost:5000/v2/shop/manifests/$TAG" 2>/dev/null; then
-      echo "이미 있는 릴리스 태그입니다: $TAG" >&2; exit 1
-    fi;;
-esac
+if echo "$TAG" | grep -Eq '^[0-9]+\\.[0-9]+\\.[0-9]+$'; then
+  if out=$(docker buildx imagetools inspect "$REPO:$TAG" 2>&1); then
+    echo "이미 있는 릴리스 태그입니다: $TAG" >&2; exit 1
+  fi
+  if ! echo "$out" | grep -q 'not found'; then
+    echo "레지스트리를 확인하지 못해 올리지 않습니다: $out" >&2; exit 2
+  fi
+fi
 docker tag "$IMG" "$REPO:$TAG"
```

# 1.0.0 은 이미 shop-build:a 로 올린 것이라, 혹시 막지 못해도 내용이 바뀌지 않는다
sh /srv/ci/release.sh shop-build:a 1.0.0; echo "rc=$?"
sh /srv/ci/release.sh shop-build:b 1.2.0-rc.1; echo "rc=$?"

# Accept 없이 물으면 registry:2 는 OCI index 를 '없다'(404)로 답해, 확인이 늘 '없음'이 되어 덮어쓴다
# 확인이 실패(레지스트리 오류·네트워크)했을 때 '없음'으로 보면 같은 사고가 난다. not found 라고 답했을 때만 올린다''',
    3: EX + '''# QA 기록의 줄마다 prod 와 dev 의 digest 를 나란히 찍는다
while read v t; do
  echo "== $v ($t)"
  echo "prod $(docker buildx imagetools inspect localhost:5000/prod/shop:$v --format '{{.Manifest.Digest}}')"
  echo "dev  $(docker buildx imagetools inspect localhost:5000/dev/shop:$t --format '{{.Manifest.Digest}}')"
done < /srv/ci/qa-passed.txt

# 두 줄이 다른 버전을 적는다
cat > /tmp/unverified.txt <<'EOF'
1.2.0
1.3.0
EOF

# QA 를 통과한 이미지를 그대로 받아 prod 이름으로 다시 올린다
docker pull localhost:5000/dev/shop:1.2.0-rc1
docker tag localhost:5000/dev/shop:1.2.0-rc1 localhost:5000/prod/shop:1.2.0
docker push localhost:5000/prod/shop:1.2.0
docker pull localhost:5000/dev/shop:1.3.0-rc3
docker tag localhost:5000/dev/shop:1.3.0-rc3 localhost:5000/prod/shop:1.3.0
docker push localhost:5000/prod/shop:1.3.0

# prod 가 dev 의 '어느' 이미지와 같은지만 보면, QA 에서 떨어진 rc 를 올린 경우를 놓친다. QA 기록과 짝지어 비교한다
# 다시 빌드한 이미지는 소스가 같아도 digest 가 다르다. 운영에서는 승격 도구(crane copy, skopeo copy)가 받지 않고 레지스트리끼리 복사한다''',
    4: EX + '''# 3.19 베이스의 층(layers) digest 를 본다
docker buildx imagetools inspect --raw localhost:5000/base/alpine:3.19

# 저장소와 태그를 모두 본다
wget -qO- http://localhost:5000/v2/_catalog
wget -qO- http://localhost:5000/v2/api/tags/list
wget -qO- http://localhost:5000/v2/batch/tags/list
wget -qO- http://localhost:5000/v2/tools/tags/list
wget -qO- http://localhost:5000/v2/web/tags/list
wget -qO- http://localhost:5000/v2/worker/tags/list

# 이미지마다 그 digest 가 들어 있는지 찾는다. 이름 아래에 줄이 하나 더 나오면 들어 있는 것이다
for i in api:1.0 api:1.1 batch:0.9 tools:1 web:5.0 worker:2.0 worker:2.1; do
  echo "== $i"
  docker buildx imagetools inspect --raw localhost:5000/$i | grep sha256:17a39c0ba978cc27001e9c56a480f98106e1ab74bd56eb302f9fd4cf758ea43f
done

cat > /tmp/rebuild.txt <<'EOF'
api:1.0
tools:1
web:5.0
worker:2.0
worker:2.1
EOF

# tools:1 은 api:1.0 위에 만든 이미지다. api:1.0 이 3.19 위에 있으면 맨 아래 층이 같아 함께 잡힌다. 이름(FROM 줄)만 보면 놓친다
# 같은 층은 레지스트리에 한 번만 저장되고 여러 이미지가 나눠 쓴다. 베이스를 바꾸면 그 위 이미지는 모두 다시 빌드해야 한다''',
    5: EX + '''# 이미지를 파일로 풀면 blobs/sha256 아래에 층이 tar.gz 로 들어 있다. 층마다 파일 목록에서 .env 를 찾는다
for t in 3.0 3.1 3.2 3.3; do
  echo "== $t"
  docker pull -q localhost:5000/web:$t
  mkdir -p /tmp/img/$t
  docker save localhost:5000/web:$t | tar -xf - -C /tmp/img/$t
  for f in /tmp/img/$t/blobs/sha256/*; do tar -tzf $f 2>/dev/null | grep '/\\.env$'; done
done

# app/.env 가 나온 태그를 적는다. app/.wh..env 는 "지웠다" 는 표시일 뿐이다
cat > /tmp/env_tags.txt <<'EOF'
3.0
3.3
EOF

# .dockerignore 에 적은 파일은 COPY . . 에 들어가지 않는다
echo .env > /srv/web/.dockerignore
cd /srv/web
docker build -t localhost:5000/web:3.4 .
docker push localhost:5000/web:3.4
docker run --rm localhost:5000/web:3.4

# COPY 한 층에 .env 가 그대로 있고, RUN rm 은 다음 층에 '.wh..env' 가림 표시만 더한다. 이미지를 받은 사람은 앞 층을 풀어 읽을 수 있다
# 이미 나간 3.x 태그의 비밀은 바꾸고(교체), 그 태그는 레지스트리에서 지운 뒤 GC 한다(1468 참고)'''
})

if __name__ == '__main__':
    preview(b)
