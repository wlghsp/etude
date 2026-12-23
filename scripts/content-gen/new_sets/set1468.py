import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1468: 배포 파이프라인 단원 156(레지스트리 운영) 실습 4 — 세트 1125 뒤에 둔다. 실습 5개 + 퀴즈 2개(실습 71%).
# 근거: 2026-12-17 "분야는 잘게 쪼개졌는데 아직 분야 내용이 많이 안 채워졌다" 보강. 단원 156 은 1041·1109·1125·1224 네 세트.
# 샌드박스 docker(dind, busybox 셸, curl·jq 없음, nc·wget 있음): 진짜 registry:2 와 docker build·push·pull·login.
# 비교한 세트: 1041(커밋 해시 태그·승격·digest 고정·운영 빌드 찾기·지울 태그 목록 만들기까지), 1109(DR 복제·테스트 통과해야 push·덮어쓰인 태그·이동 태그·
#   config.json 의 남은 로그인 읽고 지우기·읽기 전용 모드), 1125(멀티 아키텍처·빌드 캐시), 528·529(레지스트리 기본·오류), 116(push 오류 상황집), 64·82(퀴즈).
#   새 각도: 레지스트리에 htpasswd 인증 켜기(데이터는 그대로), 태그를 digest 로 지우고 garbage-collect 로 실제 공간 돌려받기(같은 digest 의 릴리스 태그 함정),
#   _catalog·manifest 로 가장 무거운 이미지 찾기, 데이터가 빠진 blob 을 HEAD 로 찾아 다시 push 로 고치기, 멀티스테이지로 줄인 크기를 레지스트리에서 재기.
# 1109 가 뺀 garbage-collect: docker 29 의 기본 빌드는 attestation 이 든 OCI index 로 push 되어 registry:2 GC 가 제대로 못 지운다.
#   setup 이 만드는 이미지는 --provenance=false 로 단일 manifest 로 올려 GC 가 실제로 층을 지우는 것을 2026-12-17 dind(docker 29.1, registry 2.8)에서 확인했다.
#   DELETE 는 busybox wget 이 못 보내므로 nc 로 HTTP 요청을 직접 쓴다. 태그 이름으로 DELETE 하면 registry:2(a3d8aaa63ed8, 2.8)는
#   400 DIGEST_INVALID 로 거부하고 태그가 남는 것을 2026-12-17 지우기를 켠 registry:2 에서 확인했다(1468 퀴즈 해설 근거).
#   정답 기준값은 /var/tmp/.lab_* (위협 모델 안).

def put(path, text):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"

ACCEPT = 'Accept: application/vnd.oci.image.index.v1+json, application/vnd.oci.image.manifest.v1+json, application/vnd.docker.distribution.manifest.list.v2+json, application/vnd.docker.distribution.manifest.v2+json'

# 셸 도우미(setup·체크 공용). U 는 인증 정보가 붙은 주소 앞부분(기본은 인증 없음)
FN = r'''A='ACCEPT'
U=${U:-http://localhost:5000}
dig() { wget -S -q --header "$A" -O /dev/null "$U/v2/$1/manifests/$2" 2>&1 | tr -d '\r' | awk '/Docker-Content-Digest/ {print $2}'; }
man() { m=$(wget -qO- --header "$A" "$U/v2/$1/manifests/$2" 2>/dev/null | tr -d '\n')
  case "$m" in *'"manifests"'*) d=$(echo "$m" | grep -o 'sha256:[0-9a-f]*' | head -1); m=$(wget -qO- --header "$A" "$U/v2/$1/manifests/$d" 2>/dev/null | tr -d '\n');; esac; echo "$m"; }
lsize() { man "$1" "$2" | sed 's/.*"layers"//' | grep -o '"size": *[0-9]*' | grep -o '[0-9]*$' | awk '{s+=$1} END {print s+0}'; }
blobs() { man "$1" "$2" | grep -o 'sha256:[0-9a-f]*' | sort -u; }
tags() { wget -qO- "$U/v2/$1/tags/list" 2>/dev/null | sed 's/.*"tags":\[//; s/\].*//; s/"//g' | tr ',' '\n' | grep . | sort; }
'''.replace('ACCEPT', ACCEPT)

COMMON = r'''set -e
docker rm -f -v $(docker ps -aq) >/dev/null 2>&1 || true
docker volume rm regdata >/dev/null 2>&1 || true
docker images --format '{{.Repository}}:{{.Tag}}' | grep '^localhost:5000/' | xargs -r docker rmi -f >/dev/null 2>&1 || true
docker logout localhost:5000 >/dev/null 2>&1 || true
rm -rf /srv/auth /srv/tool /tmp/*.txt /var/tmp/.lab_* /root/.docker/config.json; mkdir -p /srv
docker image inspect alpine:3.20 >/dev/null 2>&1 || docker pull -q alpine:3.20 >/dev/null
docker image inspect registry:2 >/dev/null 2>&1 || docker pull -q registry:2 >/dev/null
reg() { docker run -d --name reg -p 5000:5000 -v regdata:/var/lib/registry "$@" registry:2 >/dev/null
  for i in $(seq 1 60); do wget -qO- -T 1 http://localhost:5000/v2/ >/dev/null 2>&1 && return 0; sleep 0.5; done; return 1; }
# img 저장소:태그 무작위KB [push 안 함=nopush]: 단일 manifest 이미지(--provenance=false)를 만든다
img() { d=$(mktemp -d); printf 'FROM alpine:3.20\nRUN head -c %s000 /dev/urandom > /data.bin\nCMD ["ls", "-l", "/data.bin"]\n' "$2" > "$d/Dockerfile"
  docker build -q --no-cache --provenance=false -t "localhost:5000/$1" "$d" >/dev/null; rm -rf "$d"; [ "$3" = nopush ] || docker push -q "localhost:5000/$1" >/dev/null; }
''' + FN

def setup(body):
    return put('/var/tmp/.s.sh', COMMON + body) + ' && sh /var/tmp/.s.sh; rc=$?; rm -f /var/tmp/.s.sh; exit $rc'

def C(body):
    """체크: 도우미 함수를 앞에 붙인다"""
    return FN + body

# 1: 인증 없는 레지스트리. 로컬에 shop:1.1 이 빌드돼 있다
HTPASSWD = 'ci:$2b$10$2/XnN8j7gVIK5PZD7JvIPeStlA3XZSFJrLEOjvAtNDHY5y/yj1Lly\n'
S1 = setup(r'''reg
img shop:1.0 20
img shop:1.1 30 nopush
mkdir -p /srv/auth; umask 077
''' + put('/srv/auth/htpasswd', HTPASSWD) + r'''
printf 'Ci-Push-2026\n' > /srv/auth/ci.pass; chmod 644 /srv/auth/htpasswd; chmod 600 /srv/auth/ci.pass
''')

# 2: 지우기가 꺼진 레지스트리. exp-b 는 릴리스 1.1 과 같은 이미지다
S2 = setup(r'''reg
img shop:1.0 20
img shop:1.1 8000; docker tag localhost:5000/shop:1.1 localhost:5000/shop:exp-b; docker push -q localhost:5000/shop:exp-b >/dev/null
img shop:exp-a 8000
img shop:exp-c 8000
for t in exp-a exp-c; do man shop $t | sed 's/.*"layers"//' | grep -o 'sha256:[0-9a-f]*' | tail -1; done > /var/tmp/.lab_gone
docker images --format '{{.Repository}}:{{.Tag}}' | grep '^localhost:5000/' | xargs -r docker rmi -f >/dev/null
''')

# 3: 여러 저장소 중 하나가 유난히 크다
REPOS3 = ['shop:1.0', 'shop:1.1', 'web:2.3', 'web:2.4', 'batch:nightly-1', 'batch:nightly-2', 'batch:nightly-3', 'tools:ci']
S3 = setup(r'''reg
set -- ''' + ' '.join(REPOS3) + r'''
k=$(( $(od -An -N1 -tu1 /dev/urandom) % 8 + 1 )); i=0
for t in "$@"; do i=$((i+1)); if [ $i = $k ]; then img $t 6000; echo $t > /var/tmp/.lab_big; else img $t $(( 100 + i * 37 )); fi; done
docker images --format '{{.Repository}}:{{.Tag}}' | grep '^localhost:5000/' | xargs -r docker rmi -f >/dev/null
''')

# 4: web 1.0~1.4 중 두 태그의 층 데이터가 저장소에서 사라졌다. CI 러너(이 docker)에는 이미지가 남아 있다
S4 = setup(r'''reg
for v in 1.0 1.1 1.2 1.3 1.4; do img web:$v 300; done
a=$(( $(od -An -N1 -tu1 /dev/urandom) % 5 )); b=$(( (a + 1 + $(od -An -N1 -tu1 /dev/urandom) % 4) % 5 ))
for n in $a $b; do v=1.$n; L=$(man web $v | sed 's/.*"layers"//' | grep -o 'sha256:[0-9a-f]*' | tail -1); h=${L#sha256:}
  docker exec reg rm -rf /var/lib/registry/docker/registry/v2/blobs/sha256/$(echo $h | cut -c1-2)/$h; echo $v; done | sort > /var/tmp/.lab_broken
docker restart reg >/dev/null; for i in $(seq 1 60); do wget -qO- -T 1 http://localhost:5000/v2/ >/dev/null 2>&1 && break; sleep 0.5; done
''')

# 5: 빌드 도구를 지운 RUN 이 따로 있어 무거운 이미지
TOOL_DF = '''FROM alpine:3.20
WORKDIR /src
COPY . .
# 빌드 도구 흉내(20MB). 실제로는 컴파일러·SDK·node_modules 같은 것
RUN head -c 20000000 /dev/urandom > /src/toolchain.bin
RUN sh build.sh > /usr/local/bin/report && chmod +x /usr/local/bin/report
# 다 썼으니 지운다(?)
RUN rm -f /src/toolchain.bin
CMD ["/usr/local/bin/report"]
'''
TOOL_BUILD = '''#!/bin/sh
# 빌드 도구가 있어야 빌드된다
set -e
[ "$(wc -c < /src/toolchain.bin)" -ge 20000000 ] || { echo "빌드 도구가 없습니다" >&2; exit 1; }
printf '#!/bin/sh\\necho "report %s ok"\\n' "$(cat /src/VERSION)"
'''
S5 = setup(r'''reg
mkdir -p /srv/tool
''' + put('/srv/tool/Dockerfile', TOOL_DF) + '\n' + put('/srv/tool/build.sh', TOOL_BUILD) + r'''
v="7.$(( $(od -An -N1 -tu1 /dev/urandom) % 50 )).$(( $(od -An -N1 -tu1 /dev/urandom) % 10 ))"; echo "$v" > /srv/tool/VERSION; echo "report $v ok" > /var/tmp/.lab_out
docker build -q -t localhost:5000/tool:fat /srv/tool >/dev/null; docker push -q localhost:5000/tool:fat >/dev/null
''')

b = SetBuilder(1468, '레지스트리 운영 실습 4: 인증 켜기, 태그 지우고 공간 돌려받기, 가장 무거운 이미지 찾기, 빠진 층 찾아 고치기, 멀티스테이지로 줄이기',
               '진짜 레지스트리(registry:2)를 운영자 입장에서 다룹니다. 데이터는 그대로 둔 채 htpasswd 인증을 켜고, 태그를 digest 로 지운 뒤 garbage-collect 로 디스크를 실제로 돌려받고, '
               '레지스트리 API(_catalog·manifest·blob)만으로 가장 무거운 이미지와 데이터가 빠진 태그를 찾아 고치고, 멀티스테이지 빌드로 줄인 크기를 레지스트리에서 잽니다.',
               'docker', '배포 파이프라인', 156, 0, '🗄️',
               [{"title": "Distribution 레지스트리 설정(auth·delete·readonly)", "url": "https://distribution.github.io/distribution/about/configuration/"},
                {"title": "Garbage collection", "url": "https://distribution.github.io/distribution/about/garbage-collection/"},
                {"title": "Registry HTTP API V2", "url": "https://distribution.github.io/distribution/spec/api/"},
                {"title": "멀티스테이지 빌드", "url": "https://docs.docker.com/build/building/multi-stage/"}], 1468)
b.use_case = '사내 레지스트리 디스크가 차거나, 익명 push 를 막아야 하거나, 특정 태그만 pull 이 실패할 때 레지스트리 안에서 무슨 일이 일어나는지 보고 바로 고칠 수 있어요.'

# 1
b.nt('데이터는 그대로 두고 레지스트리에 인증 켜기',
     '레지스트리 `reg`(포트 5000, 데이터는 볼륨 `regdata`)는 인증 없이 누구나 push 할 수 있습니다. 보안 점검에서 지적을 받아 htpasswd 인증을 켜기로 했습니다.\n\n'
     '- 계정 파일 `/srv/auth/htpasswd` 는 준비돼 있습니다(사용자 `ci`). 비밀번호는 `/srv/auth/ci.pass` 에 있습니다.\n'
     '- `reg` 를 **같은 볼륨·같은 포트**로 다시 띄우되 htpasswd 인증을 켜세요. 이미 있는 `shop:1.0` 은 그대로 남아야 합니다.\n'
     '- 그다음 `ci` 로 로그인해 로컬에 빌드돼 있는 `localhost:5000/shop:1.1` 을 올리세요. 비밀번호는 명령줄에 쓰지 말고 표준 입력으로 넘깁니다.',
     '인증은 환경 변수 세 개로 켭니다: `REGISTRY_AUTH=htpasswd`, `REGISTRY_AUTH_HTPASSWD_REALM=아무이름`, `REGISTRY_AUTH_HTPASSWD_PATH=컨테이너 안 경로`. '
     '계정 파일 폴더는 `-v /srv/auth:/auth:ro` 처럼 붙입니다. 로그인은 `docker login --password-stdin`. 인증이 켜진 레지스트리는 `wget -qO- http://ci:비밀번호@localhost:5000/v2/_catalog` 처럼 물어봅니다.',
     "docker rm -f reg\ndocker run -d --name reg -p 5000:5000 -v regdata:/var/lib/registry -v /srv/auth:/auth:ro \\\n"
     "  -e REGISTRY_AUTH=htpasswd -e REGISTRY_AUTH_HTPASSWD_REALM=etude -e REGISTRY_AUTH_HTPASSWD_PATH=/auth/htpasswd registry:2\nsleep 2\n"
     "wget -S -O /dev/null http://localhost:5000/v2/ 2>&1 | head -2      # 401 이 나와야 한다\n"
     "docker login -u ci --password-stdin localhost:5000 < /srv/auth/ci.pass\ndocker push localhost:5000/shop:1.1\n"
     "wget -qO- http://ci:$(cat /srv/auth/ci.pass)@localhost:5000/v2/shop/tags/list; echo\n\n"
     "# 볼륨을 그대로 붙이면 컨테이너를 다시 만들어도 이미지는 남는다. -p 비밀번호는 셸 기록과 ps 에 남으니 --password-stdin 을 쓴다\n"
     "# htpasswd 는 bcrypt 만 받는다(htpasswd -B). 운영에서는 TLS 와 같이 켜야 비밀번호가 평문으로 오가지 않는다",
     S1,
     [chk('익명 요청은 401 로 거부된다', 'wget -S -q -O /dev/null http://localhost:5000/v2/ 2>&1 | grep -q " 401 "'),
      chk('ci 계정으로는 레지스트리를 읽을 수 있다', 'wget -q -O /dev/null "http://ci:$(cat /srv/auth/ci.pass)@localhost:5000/v2/_catalog"'),
      chk('같은 볼륨이라 1.0 이 남아 있고 1.1 이 올라갔다',
          '[ "$(docker inspect -f "{{range .Mounts}}{{.Name}} {{end}}" reg 2>/dev/null | grep -o regdata)" = regdata ] && ' +
          C('U="http://ci:$(cat /srv/auth/ci.pass)@localhost:5000"; [ "$(tags shop | tr "\\n" " ")" = "1.0 1.1 " ]'))])

# 2
b.nt('실험 태그를 지우고 디스크를 실제로 돌려받기',
     '레지스트리 `reg`(볼륨 `regdata`)의 `shop` 저장소에 실험 빌드 `exp-a`·`exp-b`·`exp-c` 가 쌓여 디스크를 차지합니다. 다음을 지키며 정리하세요.\n\n'
     '- 릴리스 태그 `1.0`·`1.1` 은 그대로 pull 돼야 합니다.\n- 실험 태그는 지울 수 있는 것만 지우고, 그 층(blob)이 **볼륨에서 실제로 사라져야** 합니다.\n\n'
     '지금 `reg` 는 지우기 기능이 꺼져 있습니다. 레지스트리 API 는 태그가 아니라 **digest** 로 manifest 를 지웁니다(태그 이름으로 보내면 400 `DIGEST_INVALID`). 이 실습의 이미지는 단일 manifest 입니다.',
     '지우기는 환경 변수 `REGISTRY_STORAGE_DELETE_ENABLED=true` 로 켭니다(같은 볼륨으로 다시 띄우기). busybox wget 은 DELETE 를 못 보내니 `printf \'DELETE /v2/shop/manifests/<digest> HTTP/1.1\\r\\nHost: localhost:5000\\r\\nConnection: close\\r\\n\\r\\n\' | nc localhost 5000` 처럼 보냅니다. '
     'digest 가 같은 태그는 함께 사라집니다. 지운 뒤 `docker exec reg registry garbage-collect --dry-run /etc/docker/registry/config.yml` 로 먼저 보고, `--dry-run` 없이 돌립니다.',
     f"A='{ACCEPT}'\n"
     "dig() { wget -S -q --header \"$A\" -O /dev/null http://localhost:5000/v2/shop/manifests/$1 2>&1 | tr -d '\\r' | awk '/Docker-Content-Digest/ {print $2}'; }\n"
     "for t in 1.0 1.1 exp-a exp-b exp-c; do echo \"$t $(dig $t)\"; done      # exp-b 는 1.1 과 digest 가 같다 → 지우면 1.1 도 사라진다\n"
     "docker rm -f reg\ndocker run -d --name reg -p 5000:5000 -v regdata:/var/lib/registry -e REGISTRY_STORAGE_DELETE_ENABLED=true registry:2\nsleep 2\n"
     "for t in exp-a exp-c; do d=$(dig $t)\n  printf 'DELETE /v2/shop/manifests/%s HTTP/1.1\\r\\nHost: localhost:5000\\r\\nConnection: close\\r\\n\\r\\n' \"$d\" | nc localhost 5000 | head -1\ndone\n"
     "docker exec reg du -sh /var/lib/registry\ndocker exec reg registry garbage-collect --dry-run /etc/docker/registry/config.yml | tail -4\n"
     "docker exec reg registry garbage-collect /etc/docker/registry/config.yml >/dev/null\ndocker exec reg du -sh /var/lib/registry\n\n"
     "# 태그(manifest)를 지워도 층 파일은 남는다. garbage-collect 가 어떤 manifest 도 쓰지 않는 blob 만 지워야 공간이 돌아온다\n"
     "# GC 도중 push 가 들어오면 막 올린 층을 지울 수 있다. 운영에서는 읽기 전용 모드(1109)나 멈춘 상태에서 돌린다",
     S2,
     [chk('릴리스 태그는 남고 exp-a·exp-c 는 없다',
          C('t=" $(tags shop | tr "\\n" " ")"; case "$t" in *" 1.0 "*) ;; *) exit 1;; esac; case "$t" in *" 1.1 "*) ;; *) exit 1;; esac; case "$t" in *" exp-a "*|*" exp-c "*) exit 1;; esac')),
      chk('1.0·1.1 을 새로 받을 수 있다',
          'for t in 1.0 1.1; do docker rmi -f localhost:5000/shop:$t >/dev/null 2>&1; docker pull -q localhost:5000/shop:$t >/dev/null 2>&1 || exit 1; docker rmi -f localhost:5000/shop:$t >/dev/null 2>&1; done; exit 0'),
      chk('지운 태그의 층이 볼륨에서 사라졌다',
          '[ -s /var/tmp/.lab_gone ] && for L in $(cat /var/tmp/.lab_gone); do h=${L#sha256:}; docker run --rm -v regdata:/d:ro alpine:3.20 test -e /d/docker/registry/v2/blobs/sha256/$(echo $h | cut -c1-2)/$h/data && exit 1; done; exit 0')])

# 3
b.nt('레지스트리 API 로 가장 무거운 이미지 찾기',
     '레지스트리 `localhost:5000` 디스크가 빠르게 늘고 있습니다. 화면 도구 없이 레지스트리 API 만으로, 모든 저장소의 모든 태그 중 **레이어 크기 합이 가장 큰** 이미지를 찾아 '
     '`저장소:태그` 꼴(예: `app:9.9`)로 `/tmp/biggest.txt` 에 쓰세요.',
     '저장소 목록은 `/v2/_catalog`, 태그 목록은 `/v2/<저장소>/tags/list` 입니다. manifest(`/v2/<저장소>/manifests/<태그>`, Accept 헤더 필요)의 `layers` 아래 `size` 들이 압축된 층 크기(바이트)입니다. '
     'jq 가 없으니 `grep -o \'"size": *[0-9]*\'` 와 awk 로 더합니다.',
     f"A='{ACCEPT}'\n"
     "for r in $(wget -qO- http://localhost:5000/v2/_catalog | sed 's/.*\\[//; s/\\].*//; s/\"//g' | tr ',' ' '); do\n"
     "  for t in $(wget -qO- http://localhost:5000/v2/$r/tags/list | sed 's/.*\"tags\":\\[//; s/\\].*//; s/\"//g' | tr ',' ' '); do\n"
     "    s=$(wget -qO- --header \"$A\" http://localhost:5000/v2/$r/manifests/$t | tr -d '\\n' | sed 's/.*\"layers\"//' | grep -o '\"size\": *[0-9]*' | grep -o '[0-9]*$' | awk '{s+=$1} END {print s}')\n"
     "    echo \"$s $r:$t\"\n  done\ndone | sort -n | tee /dev/stderr | tail -1 | awk '{print $2}' > /tmp/biggest.txt\ncat /tmp/biggest.txt\n\n"
     "# _catalog 는 기본 100개씩 끊어 준다(n·last 로 다음 쪽). 큰 레지스트리에서는 응답의 Link 헤더를 따라간다\n"
     "# 같은 층을 여러 이미지가 나눠 쓰므로 이미지 크기를 다 더한 값은 실제 디스크 사용량보다 크다",
     S3,
     [chk('/tmp/biggest.txt 에 저장소:태그 한 줄을 썼다', 'grep -qxE "[a-z]+:[A-Za-z0-9._-]+" /tmp/biggest.txt && [ "$(grep -c . /tmp/biggest.txt)" = 1 ]'),
      chk('가장 큰 이미지를 골랐다', '[ -s /var/tmp/.lab_big ] && [ "$(tr -d " \\t" < /tmp/biggest.txt)" = "$(cat /var/tmp/.lab_big)" ]')])

# 4
b.nt('pull 이 실패하는 태그를 찾아 다시 push 로 고치기',
     '`localhost:5000/web` 의 태그 `1.0`~`1.4` 중 일부가 pull 할 때 `blob unknown` 으로 실패한다는 문의가 왔습니다. 디스크 정리 중 누군가 볼륨에서 층 파일을 지운 것 같습니다.\n\n'
     '1. manifest 가 가리키는 blob 중 레지스트리에 없는 것이 있는 태그를 찾아 한 줄에 하나씩 정렬해 `/tmp/broken.txt` 에 쓰세요.\n'
     '2. 이 CI 러너(지금 docker)에는 그 이미지들이 아직 남아 있습니다. 다시 빌드하지 말고 고쳐서 **모든 태그의 blob 이 레지스트리에 있게** 하세요.',
     'blob 이 있는지는 `wget -q --spider http://localhost:5000/v2/web/blobs/<digest>` 의 종료 코드로 봅니다(HEAD 요청). manifest 에 나오는 `sha256:...` 가 config 와 층 blob 입니다. '
     'push 는 레지스트리에 없는 blob 만 다시 올립니다.',
     f"A='{ACCEPT}'\n"
     "for v in 1.0 1.1 1.2 1.3 1.4; do\n  for d in $(wget -qO- --header \"$A\" http://localhost:5000/v2/web/manifests/$v | grep -o 'sha256:[0-9a-f]*' | sort -u); do\n"
     "    wget -q --spider http://localhost:5000/v2/web/blobs/$d || { echo $v; break; }\n  done\ndone | sort > /tmp/broken.txt\ncat /tmp/broken.txt\n"
     "for v in $(cat /tmp/broken.txt); do docker push localhost:5000/web:$v; done      # 빠진 층만 Pushed, 나머지는 already exists\n\n"
     "# manifest 는 멀쩡해서 태그 목록·digest 로는 안 보이고, 층을 받을 때에야 실패한다. HEAD 로 blob 을 하나씩 확인해야 찾는다\n"
     "# 같은 digest 의 이미지를 다시 올리면 내용이 같아 digest 도 같다. 새로 빌드하면 다른 이미지가 된다",
     S4,
     [chk('깨진 태그를 모두, 그것만 적었다', '[ -s /var/tmp/.lab_broken ] && [ "$(grep . /tmp/broken.txt 2>/dev/null | tr -d " \\t" | sort)" = "$(cat /var/tmp/.lab_broken)" ]'),
      chk('다섯 태그 모두 blob 이 빠짐없이 있다',
          C('[ "$(tags web | tr "\\n" " ")" = "1.0 1.1 1.2 1.3 1.4 " ] || exit 1; for v in 1.0 1.1 1.2 1.3 1.4; do n=0; for d in $(blobs web $v); do n=$((n+1)); wget -q --spider http://localhost:5000/v2/web/blobs/$d 2>/dev/null || exit 1; done; [ $n -ge 3 ] || exit 1; done; exit 0'))])

# 5
b.nt('멀티스테이지로 줄인 이미지 크기를 레지스트리에서 재기',
     '`/srv/tool` 의 Dockerfile 은 빌드 도구(20MB)를 받아 `report` 를 빌드하고, 다음 RUN 에서 빌드 도구를 지웁니다. 그런데 레지스트리의 `localhost:5000/tool:fat` 은 여전히 무겁습니다.\n\n'
     '1. 빌드 결과(`report`)는 같게, 빌드 도구는 최종 이미지에 남지 않게 Dockerfile 을 고쳐 `localhost:5000/tool:slim` 으로 올리세요. 레이어 크기 합이 6,000,000 바이트보다 작아야 합니다.\n'
     '2. 레지스트리에서 잰 `slim` 의 레이어 크기 합(바이트, 숫자만)을 `/tmp/slim_bytes.txt` 에 쓰세요.',
     '층은 쌓이기만 합니다. 나중 RUN 에서 지워도 앞 층에 파일이 그대로 있습니다. `FROM ... AS build` 로 빌드한 뒤 새 `FROM` 에 `COPY --from=build` 로 결과물만 가져옵니다. '
     '기본 빌드는 index 로 올라가니, manifest 가 `manifests` 목록이면 첫 번째(linux/amd64) digest 로 다시 물어 `layers` 의 size 를 더합니다.',
     "cd /srv/tool\ncat > Dockerfile <<'EOF'\nFROM alpine:3.20 AS build\nWORKDIR /src\nCOPY . .\nRUN head -c 20000000 /dev/urandom > /src/toolchain.bin\n"
     "RUN sh build.sh > /report && chmod +x /report\n\nFROM alpine:3.20\nCOPY --from=build /report /usr/local/bin/report\nCMD [\"/usr/local/bin/report\"]\nEOF\n"
     "docker build -t localhost:5000/tool:slim .\ndocker push localhost:5000/tool:slim\ndocker run --rm localhost:5000/tool:slim\n"
     f"A='{ACCEPT}'\n"
     "m=$(wget -qO- --header \"$A\" http://localhost:5000/v2/tool/manifests/slim | tr -d '\\n')\n"
     "d=$(echo \"$m\" | grep -o 'sha256:[0-9a-f]*' | head -1)      # index 면 첫 항목이 linux/amd64 manifest\n"
     "echo \"$m\" | grep -q '\"manifests\"' && m=$(wget -qO- --header \"$A\" http://localhost:5000/v2/tool/manifests/$d | tr -d '\\n')\n"
     "echo \"$m\" | sed 's/.*\"layers\"//' | grep -o '\"size\": *[0-9]*' | grep -o '[0-9]*$' | awk '{s+=$1} END {print s}' > /tmp/slim_bytes.txt\ncat /tmp/slim_bytes.txt\n\n"
     "# 빌드 도구를 받는 RUN 과 지우는 RUN 을 한 줄로 합쳐도 줄지만, 멀티스테이지가 빌드 의존성을 통째로 떼어 내 더 확실하다\n"
     "# docker images 의 크기는 압축을 푼 크기다. 받는 시간과 레지스트리 디스크는 manifest 의 압축된 size 로 본다",
     S5,
     [chk('slim 이 같은 report 를 실행한다',
          'docker rmi -f localhost:5000/tool:slim >/dev/null 2>&1; docker pull -q localhost:5000/tool:slim >/dev/null 2>&1 && [ "$(docker run --rm localhost:5000/tool:slim 2>/dev/null)" = "$(cat /var/tmp/.lab_out)" ]'),
      chk('slim 의 레이어 크기 합이 기준보다 작다', C('s=$(lsize tool slim); [ "$s" -gt 0 ] && [ "$s" -lt 6000000 ]')),
      chk('/tmp/slim_bytes.txt 가 레지스트리의 값과 같다', C('[ "$(tr -d " \\t\\n" < /tmp/slim_bytes.txt 2>/dev/null)" = "$(lsize tool slim)" ]'))])

b.choice('태그를 지웠는데 디스크가 그대로인 이유',
         '레지스트리 API 로 오래된 태그의 manifest 를 모두 지우고 `/v2/<저장소>/tags/list` 에서도 사라진 것을 확인했습니다. 그런데 레지스트리 볼륨 사용량이 한 바이트도 줄지 않았습니다. 가장 알맞은 설명은?',
         '레지스트리 안에서 manifest 와 층 파일은 따로 저장됩니다.',
         ['manifest 만 지워졌고 층 blob 은 garbage-collect 를 돌려야 지워진다',
          '레지스트리를 재시작해야 지운 manifest 의 층이 디스크에서 지워진다',
          'DELETE 요청이 태그 이름으로 가서 manifest 대신 태그 별칭만 지워졌다',
          '지우기가 꺼진 레지스트리는 DELETE 에 202 를 주고 실제로는 무시한다'], 0,
         '레지스트리는 manifest 를 지워도 층 blob 을 그대로 둡니다. 다른 manifest 가 같은 층을 쓰고 있을 수 있기 때문입니다. `registry garbage-collect` 가 어떤 manifest 도 쓰지 않는 blob 을 찾아 지울 때 공간이 돌아옵니다. '
         '재시작만으로는 아무것도 지워지지 않고, 지우기가 꺼져 있으면 DELETE 는 405 로 거부됩니다. 태그 이름으로 DELETE 하면 registry:2 는 400 `DIGEST_INVALID` 로 거부하고 태그도 그대로 남으므로, 태그 목록에서 사라졌다면 digest 로 지운 것입니다.')

b.fill('레지스트리에서 이미지를 지우는 요청',
       '`shop` 저장소의 이미지 하나를 레지스트리 API 로 지우려 합니다. 빈칸에 들어갈 것을 고르세요.',
       '레지스트리는 태그 이름이 아니라 내용의 해시로 지웁니다.',
       'DELETE /v2/shop/manifests/{0}',
       ['sha256:<digest>', '<태그 이름>', 'blobs/<층 digest>', 'latest'], [0],
       'registry:2 는 `manifests/<digest>` 로만 지웁니다(태그 이름을 넣으면 400 `DIGEST_INVALID` 로 거부). 그래서 같은 digest 를 가리키는 태그(예: 릴리스 태그와 실험 태그)는 함께 사라집니다. 지우기 전에 digest 가 같은 태그가 없는지 확인하고, 지운 뒤에는 garbage-collect 로 층을 정리합니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    2: EX + '''# 태그마다 digest 를 본다. exp-b 는 1.1 과 같은 이미지라, 지우면 1.1 도 함께 사라진다. 그래서 exp-a 와 exp-c 만 지운다
for t in 1.0 1.1 exp-a exp-b exp-c; do
  echo "$t $(docker buildx imagetools inspect localhost:5000/shop:$t --format '{{.Manifest.Digest}}')"
done

# 같은 볼륨으로 다시 띄우면서 지우기를 켠다
docker rm -f reg
docker run -d --name reg -p 5000:5000 -v regdata:/var/lib/registry -e REGISTRY_STORAGE_DELETE_ENABLED=true registry:2
sleep 2

# exp-a 와 exp-c 의 digest 로 DELETE 요청을 보낸다. 202 Accepted 가 나오면 된다
printf 'DELETE /v2/shop/manifests/sha256:1be8c47ac77c172abee7835e723c7d61026c5e6246e3d15f2ee2bdfe0160da22 HTTP/1.1\\r\\nHost: localhost:5000\\r\\nConnection: close\\r\\n\\r\\n' | nc localhost 5000
printf 'DELETE /v2/shop/manifests/sha256:31cc45f57c74c3d2b0fec8393ed599ec06f06c9ca771bb5f013730dc5e0837e1 HTTP/1.1\\r\\nHost: localhost:5000\\r\\nConnection: close\\r\\n\\r\\n' | nc localhost 5000

# 이제 아무도 쓰지 않는 층을 볼륨에서 지운다. 먼저 --dry-run 으로 무엇이 지워질지 본다
docker exec reg du -sh /var/lib/registry
docker exec reg registry garbage-collect --dry-run /etc/docker/registry/config.yml
docker exec reg registry garbage-collect /etc/docker/registry/config.yml
docker exec reg du -sh /var/lib/registry

# 태그(manifest)를 지워도 층 파일은 남는다. garbage-collect 가 어떤 manifest 도 쓰지 않는 blob 만 지워야 공간이 돌아온다
# GC 도중 push 가 들어오면 막 올린 층을 지울 수 있다. 운영에서는 읽기 전용 모드(1109)나 멈춘 상태에서 돌린다''',
    3: EX + '''# 저장소와 태그를 모두 본다
wget -qO- http://localhost:5000/v2/_catalog
wget -qO- http://localhost:5000/v2/batch/tags/list
wget -qO- http://localhost:5000/v2/shop/tags/list
wget -qO- http://localhost:5000/v2/tools/tags/list
wget -qO- http://localhost:5000/v2/web/tags/list

# 태그마다 manifest 의 size 를 찍는다. 첫 줄은 설정(config), 그 아래가 층의 크기다
for i in batch:nightly-1 batch:nightly-2 batch:nightly-3 shop:1.0 shop:1.1 tools:ci web:2.3 web:2.4; do
  echo "== $i"
  docker buildx imagetools inspect --raw localhost:5000/$i | grep '"size"'
done

# 층의 크기를 더해 가장 큰 것을 적는다. 맨 아래 층(베이스)은 모두 같으니 나머지 층만 견줘도 된다
echo web:2.3 > /tmp/biggest.txt

# _catalog 는 기본 100개씩 끊어 준다(n·last 로 다음 쪽). 큰 레지스트리에서는 응답의 Link 헤더를 따라간다
# 같은 층을 여러 이미지가 나눠 쓰므로 이미지 크기를 다 더한 값은 실제 디스크 사용량보다 크다''',
    4: EX + '''# 다시 올려 보면 레지스트리에 있는 층은 Layer already exists, 빠져 있던 층은 Pushed 로 나온다.
# 그래서 이 한 번으로 망가진 태그를 찾고 고치는 일이 함께 끝난다. 두 번째부터는 모두 already exists 로 나오니 첫 출력을 보고 적는다
for v in 1.0 1.1 1.2 1.3 1.4; do echo "== $v"; docker push localhost:5000/web:$v; done

# Pushed 가 나온 태그를 적는다
cat > /tmp/broken.txt <<'EOF'
1.1
1.3
EOF

# manifest 는 멀쩡해서 태그 목록과 digest 로는 안 보이고, 층을 받을 때에야 실패한다
# 같은 digest 의 이미지를 다시 올리면 내용이 같아 digest 도 같다. 새로 빌드하면 다른 이미지가 된다''',
    5: EX + '''# 첫 단계(build)에서 만들고, 새로 시작하는 둘째 단계에는 결과 파일만 옮긴다. 앞 단계의 층은 최종 이미지에 들어가지 않는다
```edit /srv/tool/Dockerfile
-FROM alpine:3.20
+FROM alpine:3.20 AS build
 WORKDIR /src
```

```edit /srv/tool/Dockerfile
-RUN sh build.sh > /usr/local/bin/report && chmod +x /usr/local/bin/report
-# 다 썼으니 지운다(?)
-RUN rm -f /src/toolchain.bin
+RUN sh build.sh > /report && chmod +x /report
+
+FROM alpine:3.20
+COPY --from=build /report /usr/local/bin/report
 CMD ["/usr/local/bin/report"]
```

# --provenance=false 를 붙이면 빌드 기록이 따로 붙지 않아 manifest 가 하나로 끝난다
cd /srv/tool && docker build --provenance=false -t localhost:5000/tool:slim .
docker push localhost:5000/tool:slim
docker run --rm localhost:5000/tool:slim
docker images localhost:5000/tool

# 첫 size 는 설정(config)이고, 그 아래 층들의 size 를 더한다
docker buildx imagetools inspect --raw localhost:5000/tool:slim | grep '"size"'
echo $((3630321 + 197)) > /tmp/slim_bytes.txt; cat /tmp/slim_bytes.txt

# 빌드 도구를 받는 RUN 과 지우는 RUN 을 한 줄로 합쳐도 줄지만, 멀티스테이지가 빌드 의존성을 통째로 떼어 내 더 확실하다
# docker images 의 크기는 압축을 푼 크기다. 받는 시간과 레지스트리 디스크는 manifest 의 압축된 size 로 본다'''
})

if __name__ == '__main__':
    preview(b)
