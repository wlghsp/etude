import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1513: 배포 파이프라인 단원 156(레지스트리 운영) 실습 6 — 세트 1489 뒤에 둔다. 실습 5개 + 객관식 1 + 빈칸 1(실습 71%).
# 근거: 2026-12-22 6차 보강. 단원 156 은 1041·1109·1125·1224·1468·1489 여섯 세트다.
# 샌드박스 docker(dind, busybox 셸, curl·jq 없음, nc·wget·openssl 있음): 진짜 registry:2(2.8.3)와 docker build·push·pull. 이미지는 quest-images.txt 안의 alpine:3.20·registry:2 만 쓴다.
# 비교한 세트: 1041(커밋 해시 태그·승격·digest 고정·운영 빌드 찾기·보존 목록), 1109(DR 복제·테스트 통과해야 push·덮어쓰인 태그·이동 태그·config.json·읽기 전용 모드),
#   1125(멀티 아키텍처 index 묶기·arm64 빠진 태그·index 째 DR 복사·빌드 캐시), 1468(htpasswd·태그 지우고 GC·가장 무거운 이미지·빠진 blob·멀티스테이지),
#   1489(pull-through 미러·릴리스 태그 덮어쓰기·QA digest 감사·취약 베이스 층·.env 층), 116:3(x509 상황 퀴즈), 528·529(레지스트리 기본·오류).
#   브리프 후보 중 읽기 전용 모드(1109:6), 멀티 아키텍처 index(1125), digest 목록 대조(1489:3), 보존 규칙 태그 고르기(1041:5)·같은 digest 릴리스 태그 함정(1468:2)은 이미 있어 뺐다.
#   태그 목록 페이지(n·last)는 registry 2.8.3 에서 tags/list 가 n 을 무시하고 전부(정렬 없이) 돌려줘서 재현되지 않는다 → _catalog 페이지(기본 100개, maxentries)로 바꾸고, 태그 순서는 객관식으로.
# 새 각도: _catalog 가 100개에서 끊기는 감사 스크립트(Link 따라가기, maxentries 를 넘는 n 은 400, 태그가 다 지워진 저장소의 "tags":null),
#   저장소 묶음을 지우면 실제로 돌아올 바이트(다른 저장소와 나눠 쓰는 blob 빼기, 같은 묶음 안 공유는 한 번만), 레지스트리 notifications 로 감사 서버에 push 만 보내기(pull·blob 이벤트 거르기),
#   끊긴 업로드(_uploads) 중 오래된 것만 정리(진행 중 업로드는 남기기), 레지스트리 인증서를 새 CA 로 바꾼 뒤 x509 오류를 certs.d 로 고치기(insecure 금지, 옛 CA 쓰는 다른 레지스트리는 그대로).
# 2026-12-22 dind(docker 29.10, registry 2.8.3)에서 확인: _catalog 기본 100개 + Link(last 는 %2F 로 인코딩), REGISTRY_CATALOG_MAXENTRIES=100 이면 n=101 부터 400,
#   tags/list 는 n 을 무시하고 정렬 없이 전부, 태그를 다 지운 저장소는 "tags":null 로 _catalog 에 남는다, notifications 는 blob 이벤트를 application/octet-stream 으로 보내고
#   ignoredmediatypes·ignore.actions 로 거른다, _uploads/<uuid>/startedat 은 RFC3339 글자, uploadpurging.age 가 7d·604800 이면 레지스트리가 panic 으로 뜨지 않는다,
#   certs.d/<host:port>/ca.crt 는 dockerd 재시작 없이 바로 쓰인다(127.0.0.0/8 만 기본 insecure). 정답 기준값은 /var/tmp/.lab_* (위협 모델 안).


def put(path, text):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"


ACCEPT = 'Accept: application/vnd.oci.image.index.v1+json, application/vnd.oci.image.manifest.v1+json, application/vnd.docker.distribution.manifest.list.v2+json, application/vnd.docker.distribution.manifest.v2+json'

# 셸 도우미(setup·체크 공용)
FN = r'''A='ACCEPT'
U=${U:-http://localhost:5000}
man() { wget -qO- --header "$A" "$U/v2/$1/manifests/$2" 2>/dev/null; }
# descs: manifest 의 blob 설명(digest 크기)을 한 줄씩. 필드 순서에 기대지 않게 { } 로 설명 하나씩 나눠 digest·size 를 따로 뽑는다(setup 의 set -e 아래에서도 돌게 || true)
descs() { man "$1" "$2" | tr -d ' \n' | tr '{}' '\n\n' | while IFS= read -r _l; do
  _dg=$(echo "$_l" | grep -o '"digest":"sha256:[0-9a-f]*"' | head -1 | grep -o 'sha256:[0-9a-f]*') || true; _sz=$(echo "$_l" | grep -o '"size":[0-9]*' | head -1 | cut -d: -f2) || true
  if [ -n "$_dg" ] && [ -n "$_sz" ]; then echo "$_dg $_sz"; fi; done; }
tags() { wget -qO- "$U/v2/$1/tags/list" 2>/dev/null | sed 's/.*"tags":null.*//; s/.*"tags":\[//; s/\].*//; s/"//g' | tr ',' '\n' | grep .; }
allrepos() { _nx="/v2/_catalog?n=100"; while [ -n "$_nx" ]; do
  _h=$(wget -S -qO /var/tmp/.lab_cat "$U$_nx" 2>&1 | tr -d '\r') || return 1
  sed 's/.*"repositories":\[//; s/\].*//; s/"//g' /var/tmp/.lab_cat | tr ',' '\n' | grep .
  _nx=$(echo "$_h" | sed -n 's/^ *Link: *<\([^>]*\)>.*/\1/p'); done; rm -f /var/tmp/.lab_cat; }
# clone 원본저장소 원본태그 새저장소 새태그: 층을 mount 로 이어 붙이고 manifest 만 PUT 한다(데이터를 다시 보내지 않음)
clone() { _m=$(mktemp); wget -qO $_m --header "$A" "$U/v2/$1/manifests/$2" || { rm -f $_m; return 1; }
  _ct=$(grep -o '"mediaType": *"[^"]*"' $_m | head -1 | sed 's/.*: *"//; s/"$//')
  for _d in $(grep -o 'sha256:[0-9a-f]*' $_m | sort -u); do wget -q -O /dev/null --post-data '' "$U/v2/$3/blobs/uploads/?mount=$_d&from=$1" 2>/dev/null; done
  _n=$(wc -c < $_m); _r=$({ printf 'PUT /v2/%s/manifests/%s HTTP/1.1\r\nHost: localhost\r\nContent-Type: %s\r\nContent-Length: %s\r\nConnection: close\r\n\r\n' "$3" "$4" "$_ct" "$_n"; cat $_m; } | nc localhost 5000 | head -1)
  rm -f $_m; case "$_r" in *201*) return 0;; esac; return 1; }
# img 저장소:태그 무작위바이트: 단일 manifest 이미지(--provenance=false)를 만들어 localhost:5000 에 올린다
img() { _d=$(mktemp -d); printf 'FROM alpine:3.20\nRUN head -c %s /dev/urandom > /data.bin\nCMD ["ls", "-l", "/data.bin"]\n' "$2" > "$_d/Dockerfile"
  docker build -q --no-cache --provenance=false -t "localhost:5000/$1" "$_d" >/dev/null; rm -rf "$_d"; docker push -q "localhost:5000/$1" >/dev/null; }
rn() { echo $(( $(od -An -N2 -tu2 /dev/urandom) % $1 )); }
'''.replace('ACCEPT', ACCEPT)

COMMON = r'''set -e
docker rm -f -v $(docker ps -aq) >/dev/null 2>&1 || true
docker volume rm regdata >/dev/null 2>&1 || true
docker network rm regnet >/dev/null 2>&1 || true
docker images --format '{{.Repository}}:{{.Tag}}' | grep -E '^(localhost|reg\.lab|arch\.lab):[0-9]+/' | xargs -r docker rmi -f >/dev/null 2>&1 || true
rm -rf /srv/ci /srv/registry /srv/audit /srv/pki /tmp/*.txt /var/tmp/.lab_* /etc/docker/certs.d/reg.lab:5443 /etc/docker/certs.d/arch.lab:5444; mkdir -p /srv
grep -v '\.lab$' /etc/hosts > /var/tmp/.h || true; cat /var/tmp/.h > /etc/hosts; rm -f /var/tmp/.h
for i in alpine:3.20 registry:2; do docker image inspect $i >/dev/null 2>&1 || docker pull -q $i >/dev/null; done
up5000() { for i in $(seq 1 60); do wget -qO- -T 1 http://localhost:5000/v2/ >/dev/null 2>&1 && return 0; sleep 0.5; done; return 1; }
rmlocal() { docker images --format '{{.Repository}}:{{.Tag}}' | grep -E '^(localhost|reg\.lab|arch\.lab):[0-9]+/' | xargs -r docker rmi -f >/dev/null 2>&1 || true; }
''' + FN


def setup(body):
    return put('/var/tmp/.s.sh', COMMON + body) + ' && sh /var/tmp/.s.sh; rc=$?; rm -f /var/tmp/.s.sh; exit $rc'


def C(body):
    return FN + body


RAND = 'R=$(od -An -N2 -tu2 /dev/urandom | tr -d " ")'

# ---------------------------------------------------------------- 1. _catalog 가 100개에서 끊긴다
REPORT1 = '''#!/bin/sh
# 사용: repo-report.sh — 레지스트리의 모든 저장소와 태그 수를 "저장소 태그수" 로 한 줄씩 찍는다
U=http://localhost:5000
for r in $(wget -qO- "$U/v2/_catalog" | sed 's/.*"repositories":\\[//; s/\\].*//; s/"//g' | tr ',' ' '); do
  n=$(wget -qO- "$U/v2/$r/tags/list" | sed 's/.*"tags":\\[//; s/\\].*//' | tr ',' '\\n' | grep -c .)
  echo "$r $n"
done | sort
'''
S1 = setup(r'''docker run -d --name reg -p 5000:5000 -e REGISTRY_STORAGE_DELETE_ENABLED=true -e REGISTRY_CATALOG_MAXENTRIES=100 registry:2 >/dev/null; up5000
img base/app:1 2000
N=$(( 120 + $(rn 50) )); i=1
while [ $i -le $N ]; do
  g=$(echo api web batch auth mail pay search feed | cut -d' ' -f$(( i % 8 + 1 )))
  r=team-$g/svc-$i; c=$(( 1 + $(rn 4) )); j=1
  while [ $j -le $c ]; do clone base/app 1 $r 1.$j.0; j=$((j+1)); done
  i=$((i+1))
done
# 태그를 모두 지운 저장소 두 개(카탈로그에는 남는다)
for r in team-old/legacy-a team-old/legacy-b; do clone base/app 1 $r 0.9.0; clone base/app 1 $r 0.9.1
  d=$(wget -S -q --header "$A" -O /dev/null "$U/v2/$r/manifests/0.9.0" 2>&1 | tr -d '\r' | awk '/Docker-Content-Digest/ {print $2}')
  printf 'DELETE /v2/%s/manifests/%s HTTP/1.1\r\nHost: localhost\r\nConnection: close\r\n\r\n' $r $d | nc localhost 5000 >/dev/null; done
rmlocal
mkdir -p /srv/ci
''' + put('/srv/ci/repo-report.sh', REPORT1) + r'''
chmod +x /srv/ci/repo-report.sh
''')
EXPECT1 = "for r in $(allrepos); do echo \"$r $(tags $r | grep -c .)\"; done | LC_ALL=C sort > /var/tmp/.lab_exp; "
C1A = C(RAND + "; clone base/app 1 zz-new/probe-$R 1.0.0 && clone base/app 1 zz-new/probe-$R 1.1.0 && " + EXPECT1 +
        "[ $(wc -l < /var/tmp/.lab_exp) -gt 120 ] && (cd / && sh /srv/ci/repo-report.sh 2>/dev/null) | grep . | LC_ALL=C sort > /var/tmp/.lab_got && "
        "grep -qx \"zz-new/probe-$R 2\" /var/tmp/.lab_got && cmp -s /var/tmp/.lab_exp /var/tmp/.lab_got")
C1B = C("(cd / && sh /srv/ci/repo-report.sh 2>/dev/null) > /var/tmp/.lab_got && grep -qx 'team-old/legacy-a 0' /var/tmp/.lab_got && grep -qx 'team-old/legacy-b 0' /var/tmp/.lab_got && "
        "grep -q '^team-[a-z]*/svc-1 [1-4]$' /var/tmp/.lab_got")
SOL1 = '''sh /srv/ci/repo-report.sh | wc -l
wget -S -qO /dev/null "http://localhost:5000/v2/_catalog" 2>&1 | grep -i link      # 다음 쪽이 있다
wget -S -qO- "http://localhost:5000/v2/_catalog?n=1000" 2>&1 | head -1            # 400: 한도(100)보다 큰 n 은 거부
cat > /srv/ci/repo-report.sh <<'EOF'
#!/bin/sh
# 사용: repo-report.sh — 모든 저장소와 태그 수를 "저장소 태그수" 로 찍는다(_catalog 는 쪽으로 나눠 준다)
U=http://localhost:5000
next="/v2/_catalog?n=100"
while [ -n "$next" ]; do
  hdr=$(wget -S -qO /tmp/catalog.json "$U$next" 2>&1 | tr -d '\\r') || { echo "catalog 실패" >&2; exit 1; }
  sed 's/.*"repositories":\\[//; s/\\].*//; s/"//g' /tmp/catalog.json | tr ',' '\\n' | grep .
  next=$(echo "$hdr" | sed -n 's/^ *Link: *<\\([^>]*\\)>.*/\\1/p')
done | while read r; do
  n=$(wget -qO- "$U/v2/$r/tags/list" | sed 's/.*"tags":null.*//; s/.*"tags":\\[//; s/\\].*//' | tr ',' '\\n' | grep -c .)
  echo "$r $n"
done | sort
EOF
sh /srv/ci/repo-report.sh | wc -l; sh /srv/ci/repo-report.sh | grep ' 0$'

# _catalog 는 한 번에 n 개(기본 100)까지만 주고 다음 쪽 주소를 Link 머리글에 담는다. 레지스트리 한도(maxentries)보다 큰 n 은 400 이라, Link 를 따라가야 끝까지 읽는다
# 태그를 모두 지운 저장소는 목록에 남고 tags 가 null 이다. "null" 을 태그 하나로 세지 않게 한다'''

# ---------------------------------------------------------------- 2. 지우면 돌아올 바이트
S2 = setup(r'''docker run -d --name reg -p 5000:5000 registry:2 >/dev/null; up5000
img shop:2.0 $(( 300000 + $(rn 30000) ))
img web:1.0 $(( 200000 + $(rn 30000) )); img web:1.1 $(( 200000 + $(rn 30000) ))
for t in v1 v2 v3; do img legacy/app:$t $(( 400000 + $(rn 60000) )); done
img legacy/batch:nightly $(( 500000 + $(rn 60000) ))
clone shop 2.0 legacy/app v4
clone legacy/app v2 legacy/batch v2-compat
rmlocal
for r in $(allrepos); do for t in $(tags $r); do descs $r $t | sed "s|^|$r |"; done; done > /var/tmp/.lab_all
awk '{ if ($1 ~ /^legacy\//) L[$2] = $3; else O[$2] = 1 } END { s = 0; for (d in L) if (!(d in O)) s += L[d]; printf "%.0f\n", s }' /var/tmp/.lab_all > /var/tmp/.lab_freed
rm -f /var/tmp/.lab_all
[ "$(cat /var/tmp/.lab_freed)" -gt 0 ]
''')
C2A = "[ -s /var/tmp/.lab_freed ] && [ \"$(tr -d ' \\n\\t' < /tmp/freed.txt 2>/dev/null)\" = \"$(cat /var/tmp/.lab_freed)\" ]"
SOL2 = f'''A='{ACCEPT}'
U=http://localhost:5000
# manifest 의 blob 설명을 "digest 크기" 로. 설명 하나({{...}})씩 나눠 digest 와 size 를 따로 뽑는다(필드 순서는 정해져 있지 않다)
descs() {{ wget -qO- --header "$A" "$U/v2/$1/manifests/$2" | tr -d ' \\n' | tr '{{}}' '\\n\\n' | while read -r l; do
  d=$(echo "$l" | grep -o '"digest":"sha256:[0-9a-f]*"' | grep -o 'sha256:[0-9a-f]*'); s=$(echo "$l" | grep -o '"size":[0-9]*' | cut -d: -f2)
  if [ -n "$d" ] && [ -n "$s" ]; then echo "$d $s"; fi; done; }}
for r in $(wget -qO- "$U/v2/_catalog" | sed 's/.*\\[//; s/\\].*//; s/"//g' | tr ',' ' '); do
  for t in $(wget -qO- "$U/v2/$r/tags/list" | sed 's/.*"tags":\\[//; s/\\].*//; s/"//g' | tr ',' ' '); do descs $r $t | sed "s|^|$r $t |"; done
done > /tmp/blobs.txt
cat /tmp/blobs.txt
# 4칸: 저장소 태그 digest 크기. legacy/ 가 쓰는 blob 중 다른 저장소가 쓰지 않는 것만, 같은 digest 는 한 번만 더한다
awk '{{ if ($1 ~ /^legacy\\//) L[$3] = $4; else O[$3] = 1 }} END {{ s = 0; for (d in L) if (!(d in O)) s += L[d]; printf "%.0f\\n", s }}' /tmp/blobs.txt | tee /tmp/freed.txt

# 레지스트리는 같은 blob(층·config)을 한 번만 저장하고 저장소들이 나눠 쓴다. 저장소를 지워도 다른 저장소가 쓰는 blob(베이스 층, 같은 이미지를 붙인 태그)은 GC 뒤에도 남는다
# 이미지 크기를 저장소마다 더하면 같은 blob 을 여러 번 센다. digest 로 모아 한 번씩만 센다'''

# ---------------------------------------------------------------- 3. 감사 서버로 push 알림 보내기
H3 = '''#!/bin/sh
# 감사 수신기: 요청 하나를 읽어 본문을 /log/events.log 에 덧붙이고 200 으로 답한다
len=0
while IFS= read -r l; do l=$(printf '%s' "$l" | tr -d '\\r'); [ -z "$l" ] && break
  case "$l" in [Cc]ontent-[Ll]ength:*) len=${l#*: };; esac; done
body=$(head -c "$len")
printf '%s\\n' "$body" >> /log/events.log
printf 'HTTP/1.1 200 OK\\r\\nContent-Length: 0\\r\\nConnection: close\\r\\n\\r\\n'
'''
S3 = setup(r'''docker network create regnet >/dev/null
mkdir -p /srv/audit /srv/registry; : > /srv/audit/events.log
''' + put('/srv/audit/recv.sh', H3) + r'''
chmod +x /srv/audit/recv.sh
docker run -d --name audit --network regnet -v /srv/audit:/log alpine:3.20 sh -c 'cp /log/recv.sh /recv.sh; exec nc -lk -p 8000 -e /recv.sh' >/dev/null
docker run -d --name reg --network regnet -p 5000:5000 -v regdata:/var/lib/registry registry:2 >/dev/null; up5000
docker run --rm --entrypoint cat registry:2 /etc/docker/registry/config.yml > /srv/registry/config.yml
img shop:1.0 3000; img web:2.4 3000
for t in shop:1.0 web:2.4; do man ${t%:*} ${t#*:} | grep -o 'sha256:[0-9a-f]*' | head -1; done > /var/tmp/.lab_keep
rmlocal
''')
WAIT3 = ("w=0; while [ $w -lt 30 ]; do tail -n +$((n0 + 1)) /srv/audit/events.log | grep -q \"\\\"tag\\\": \\\"$T\\\"\" && break; sleep 0.2; w=$((w+1)); done; "
         "tail -n +$((n0 + 1)) /srv/audit/events.log > /var/tmp/.lab_new; ")
KEEP3 = "[ \"$(man shop 1.0 | grep -o 'sha256:[0-9a-f]*' | head -1)\" = \"$(sed -n 1p /var/tmp/.lab_keep)\" ] && [ \"$(man web 2.4 | grep -o 'sha256:[0-9a-f]*' | head -1)\" = \"$(sed -n 2p /var/tmp/.lab_keep)\" ]"
C3A = C(RAND + "; T=e$R; [ \"$(docker inspect -f '{{.State.Running}}' audit 2>/dev/null)\" = true ] && " + KEEP3 + " && n0=$(wc -l < /srv/audit/events.log) && "
        "clone shop 1.0 shop $T && " + WAIT3 + "grep -q \"\\\"tag\\\": \\\"$T\\\"\" /var/tmp/.lab_new && grep -q '\"action\": \"push\"' /var/tmp/.lab_new && grep -q '\"repository\": \"shop\"' /var/tmp/.lab_new")
C3B = C(RAND + "; T=f$R; n0=$(wc -l < /srv/audit/events.log) && docker pull -q localhost:5000/web:2.4 >/dev/null 2>&1 && docker rmi -f localhost:5000/web:2.4 >/dev/null 2>&1; "
        "img shop:$T 2000 && docker rmi -f localhost:5000/shop:$T >/dev/null 2>&1; " + WAIT3 + "sleep 1; tail -n +$((n0 + 1)) /srv/audit/events.log > /var/tmp/.lab_new; "
        "grep -q \"\\\"tag\\\": \\\"$T\\\"\" /var/tmp/.lab_new && ! grep -q '\"action\": \"pull\"' /var/tmp/.lab_new && ! grep -q 'application/octet-stream' /var/tmp/.lab_new")
SOL3 = '''docker inspect reg --format '{{json .HostConfig.Binds}} {{json .NetworkSettings.Networks}}'
cat >> /srv/registry/config.yml <<'EOF'
notifications:
  endpoints:
    - name: audit
      url: http://audit:8000/events
      timeout: 2s
      threshold: 5
      backoff: 1s
      ignoredmediatypes:
        - application/octet-stream
      ignore:
        actions:
          - pull
EOF
docker rm -f reg
docker run -d --name reg --network regnet -p 5000:5000 -v regdata:/var/lib/registry -v /srv/registry/config.yml:/etc/docker/registry/config.yml registry:2
sleep 2; wget -qO- http://localhost:5000/v2/_catalog
docker pull -q localhost:5000/shop:1.0 && docker tag localhost:5000/shop:1.0 localhost:5000/shop:audit-test && docker push -q localhost:5000/shop:audit-test
sleep 1; grep '"action"\\|"tag"\\|"mediaType"' /srv/audit/events.log | tail

# 레지스트리는 push·pull 마다 이벤트를 만들어 notifications.endpoints 로 보낸다. 층(blob)마다 application/octet-stream 이벤트가, pull 마다 이벤트가 생기므로 감사에 필요한 것만 남기고 거른다
# 데이터는 볼륨(regdata)에 있으니 같은 볼륨으로 다시 띄우면 그대로다. 감사 서버 이름(audit)을 풀려면 같은 네트워크에 붙인다'''

# ---------------------------------------------------------------- 4. 끊긴 업로드 정리
S4 = setup(r'''docker run -d --name reg -p 5000:5000 -v regdata:/var/lib/registry registry:2 >/dev/null; up5000
img shop:1.0 3000; img web:2.0 3000; rmlocal
# mkup 저장소 바이트 몇시간전: 업로드를 시작해 일부만 보내고 멈춘 상태를 만든다(시작 시각을 몇 시간 전으로 둔다)
mkup() { loc=$(wget -S -q -O /dev/null --post-data '' "$U/v2/$1/blobs/uploads/" 2>&1 | tr -d '\r' | awk '/Location:/ {print $2}'); path=${loc#http://localhost:5000}
  f=$(mktemp); head -c $2 /dev/urandom > $f; n=$(wc -c < $f)
  { printf 'PATCH %s HTTP/1.1\r\nHost: localhost:5000\r\nContent-Type: application/octet-stream\r\nContent-Length: %s\r\nConnection: close\r\n\r\n' "$path" "$n"; cat $f; } | nc localhost 5000 >/dev/null
  uuid=$(echo "$path" | sed 's|.*/uploads/||; s|?.*||'); h=$(sha256sum < $f | cut -d' ' -f1); rm -f $f
  e=$(( $(date +%s) - $3 * 3600 - $(rn 3000) )); ts=$(date -u -d @$e +%Y-%m-%dT%H:%M:%SZ); tt=$(date -u -d @$e '+%Y-%m-%d %H:%M:%S')
  D=/var/lib/registry/docker/registry/v2/repositories/$1/_uploads/$uuid
  docker exec reg sh -c "printf %s '$ts' > $D/startedat && find $D -exec touch -d '$tt' {} +"
  echo "$1 $uuid $h"; }
mkup shop $(( 4000000 + $(rn 9000) * 100 )) $(( 60 + $(rn 50) )) > /var/tmp/.lab_stale
mkup web $(( 3000000 + $(rn 9000) * 100 )) $(( 40 + $(rn 20) )) >> /var/tmp/.lab_stale
mkup web $(( 2000000 + $(rn 9000) * 100 )) $(( 27 + $(rn 5) )) >> /var/tmp/.lab_stale
mkup shop $(( 1000000 + $(rn 9000) * 100 )) $(( 3 + $(rn 4) )) > /var/tmp/.lab_keep
mkup web $(( 500000 + $(rn 9000) * 100 )) 0 >> /var/tmp/.lab_keep
''')
UP4 = "/var/lib/registry/docker/registry/v2/repositories"
C4A = (f"[ $(grep -c . /var/tmp/.lab_stale) = 3 ] && while read r u h; do docker exec reg test -e {UP4}/$r/_uploads/$u && exit 1; done < /var/tmp/.lab_stale; "
       f"docker exec reg test -d {UP4}/shop/_uploads")
C4B = C(f"[ $(grep -c . /var/tmp/.lab_keep) = 2 ] && while read r u h; do [ \"$(docker exec reg sh -c 'sha256sum < {UP4}/'$r'/_uploads/'$u'/data' | cut -d' ' -f1)\" = \"$h\" ] || exit 1; "
        f"docker exec reg test -s {UP4}/$r/_uploads/$u/startedat || exit 1; done < /var/tmp/.lab_keep; "
        "for t in shop:1.0 web:2.0; do r=${t%:*}; for d in $(man $r ${t#*:} | grep -o 'sha256:[0-9a-f]*'); do wget -q --spider \"$U/v2/$r/blobs/$d\" || exit 1; done; done")
SOL4 = '''docker exec reg sh -c 'du -sh /var/lib/registry/docker/registry/v2/repositories/*/_uploads/* ; cat /var/lib/registry/docker/registry/v2/repositories/*/_uploads/*/startedat; echo'
now=$(date +%s)
for f in $(docker exec reg sh -c 'ls /var/lib/registry/docker/registry/v2/repositories/*/_uploads/*/startedat'); do
  t=$(docker exec reg cat $f)                                   # 예: 2026-12-19T03:12:40Z
  s=$(date -u -d "$(echo $t | sed 's/T/ /; s/Z$//')" +%s)
  if [ $(( now - s )) -gt 86400 ]; then echo "지움: ${f%/startedat} ($t)"; docker exec reg rm -rf "${f%/startedat}"; else echo "남김: $t"; fi
done
docker exec reg sh -c 'du -sh /var/lib/registry/docker/registry/v2/repositories/*/_uploads/*'

# push 가 중간에 끊기면 받던 데이터가 _uploads/<uuid>/ 에 남는다. garbage-collect 는 _uploads 를 보지 않는다(태그 없는 층만 지운다)
# 레지스트리는 uploadpurging(기본 168h 보다 오래된 것, 24h 마다)으로 스스로 지운다. 급하게 손으로 지울 때는 지금 진행 중인 업로드(최근 시작)를 남긴다'''

# ---------------------------------------------------------------- 5. 새 CA 로 바뀐 인증서
S5 = setup(r'''mkdir -p /srv/pki /var/tmp/.lab_pki && cd /var/tmp/.lab_pki
ca() { openssl req -x509 -newkey rsa:2048 -nodes -keyout $1.key -out $1.crt -days 3650 -subj "/O=Etude Lab/CN=$2" 2>/dev/null; }
leaf() { openssl req -newkey rsa:2048 -nodes -keyout $1.key -out $1.csr -subj "/CN=$1" 2>/dev/null; printf 'subjectAltName=DNS:%s\n' $1 > $1.ext
  openssl x509 -req -in $1.csr -CA $2.crt -CAkey $2.key -CAcreateserial -out $1.crt -days 825 -extfile $1.ext 2>/dev/null; }
ca root2025 "Etude Lab Root CA 2025"; ca root2027 "Etude Lab Root CA 2027"
leaf reg.lab root2027; leaf arch.lab root2025
mkdir -p /var/tmp/.lab_pki/reg /var/tmp/.lab_pki/arch; cp reg.lab.crt reg.lab.key reg/; cp arch.lab.crt arch.lab.key arch/
cp root2025.crt /srv/pki/etude-root-2025.crt; cp root2027.crt /srv/pki/etude-root-2027.crt; cp reg.lab.crt /srv/pki/reg.lab.crt
openssl x509 -in reg.lab.crt -noout -fingerprint -sha256 > /var/tmp/.lab_fp_reg; openssl x509 -in arch.lab.crt -noout -fingerprint -sha256 > /var/tmp/.lab_fp_arch
docker run -d --name reg -p 5443:5443 -v /var/tmp/.lab_pki/reg:/certs -e REGISTRY_HTTP_ADDR=:5443 -e REGISTRY_HTTP_TLS_CERTIFICATE=/certs/reg.lab.crt -e REGISTRY_HTTP_TLS_KEY=/certs/reg.lab.key registry:2 >/dev/null
docker run -d --name arch -p 5444:5444 -v /var/tmp/.lab_pki/arch:/certs -e REGISTRY_HTTP_ADDR=:5444 -e REGISTRY_HTTP_TLS_CERTIFICATE=/certs/arch.lab.crt -e REGISTRY_HTTP_TLS_KEY=/certs/arch.lab.key registry:2 >/dev/null
ip=$(ip -4 addr show docker0 | awk '/inet / {print $2}' | cut -d/ -f1); [ -n "$ip" ]
printf '%s reg.lab\n%s arch.lab\n' $ip $ip >> /etc/hosts
for p in 5443 5444; do for i in $(seq 1 60); do wget -q -O /dev/null --no-check-certificate https://localhost:$p/v2/ 2>/dev/null && break; sleep 0.5; done; done
d=$(mktemp -d); printf 'FROM alpine:3.20\nRUN head -c 3000 /dev/urandom > /data.bin\n' > $d/Dockerfile
docker build -q --no-cache --provenance=false -t localhost:5443/team/app:1.4 $d >/dev/null; rm -rf $d
docker push -q localhost:5443/team/app:1.4 >/dev/null
docker tag localhost:5443/team/app:1.4 localhost:5444/team/app:1.0; docker push -q localhost:5444/team/app:1.0 >/dev/null
for h in reg.lab:5443 arch.lab:5444; do mkdir -p /etc/docker/certs.d/$h; cp root2025.crt /etc/docker/certs.d/$h/ca.crt; done
rm -f *.csr *.ext *.srl root*.key
rmlocal
d=$(mktemp -d); printf 'FROM alpine:3.20\nRUN echo 1.5 > /VERSION\n' > $d/Dockerfile; docker build -q --provenance=false -t reg.lab:5443/team/app:1.5 $d >/dev/null; rm -rf $d
# dockerd(Go)는 /etc/hosts 를 몇 초 동안 캐시한다. 새 이름이 풀릴 때까지 기다려야 학습자의 첫 pull 이 "no such host" 로 헷갈리지 않는다
for i in $(seq 1 40); do docker pull -q arch.lab:5444/team/app:1.0 >/dev/null 2>&1 && break; sleep 0.5; done; docker rmi -f arch.lab:5444/team/app:1.0 >/dev/null 2>&1 || true
cd /
''')
SERVED5 = ("sv() { echo | openssl s_client -connect localhost:$1 -servername $2 2>/dev/null | openssl x509 -noout -fingerprint -sha256 2>/dev/null; }; "
           "[ \"$(sv 5443 reg.lab)\" = \"$(cat /var/tmp/.lab_fp_reg)\" ] && [ \"$(sv 5444 arch.lab)\" = \"$(cat /var/tmp/.lab_fp_arch)\" ]")
# 확인을 끈 레지스트리가 기본(127.0.0.0/8, ::1/128) 말고는 없어야 한다(이름이든 CIDR 이든)
NOINSEC = ("ins=$(docker info --format '{{range .RegistryConfig.InsecureRegistryCIDRs}}{{.}} {{end}}{{range $k, $v := .RegistryConfig.IndexConfigs}}{{if not $v.Secure}}{{$k}} {{end}}{{end}}' 2>/dev/null) && "
           "[ -n \"$ins\" ] && [ -z \"$(echo $ins | tr ' ' '\\n' | grep -vx -e '127.0.0.0/8' -e '::1/128')\" ]")
C5A = (RAND + "; " + SERVED5 + " && " + NOINSEC + " && docker rmi -f reg.lab:5443/team/app:1.4 >/dev/null 2>&1; timeout 10 docker pull -q reg.lab:5443/team/app:1.4 >/dev/null 2>&1 && "
       "docker tag reg.lab:5443/team/app:1.4 reg.lab:5443/team/app:c$R && timeout 10 docker push -q reg.lab:5443/team/app:c$R >/dev/null 2>&1 && docker rmi -f reg.lab:5443/team/app:c$R >/dev/null 2>&1")
C5B = (SERVED5 + " && " + NOINSEC + " && docker rmi -f arch.lab:5444/team/app:1.0 >/dev/null 2>&1; timeout 10 docker pull -q arch.lab:5444/team/app:1.0 >/dev/null 2>&1")
SOL5 = '''docker push reg.lab:5443/team/app:1.5                 # x509: certificate signed by unknown authority
echo | openssl s_client -connect reg.lab:5443 -servername reg.lab 2>/dev/null | openssl x509 -noout -subject -issuer
for c in /srv/pki/etude-root-*.crt; do echo "$c: $(openssl x509 -in $c -noout -subject)"; done
openssl verify -CAfile /srv/pki/etude-root-2027.crt /srv/pki/reg.lab.crt
cp /srv/pki/etude-root-2027.crt /etc/docker/certs.d/reg.lab:5443/ca.crt
docker push reg.lab:5443/team/app:1.5 && docker pull reg.lab:5443/team/app:1.4
docker pull arch.lab:5444/team/app:1.0                  # 옛 CA 를 쓰는 레지스트리는 그대로 된다

# 도커는 레지스트리마다 /etc/docker/certs.d/<호스트:포트>/ 의 *.crt 를 믿을 CA 로 쓴다(재시작 필요 없음). 인증서를 새 CA 로 다시 발급하면 그 레지스트리 폴더의 CA 만 바꾼다
# insecure-registries 로 넘기면 확인을 아예 끄는 것이라 중간자에게 열린다. 서버가 보여 주는 인증서의 issuer 와 가진 CA 의 subject 를 맞춰 보고 고른다'''

b = SetBuilder(1513, '레지스트리 운영 실습 6: 100개에서 끊기는 저장소 목록, 지우면 돌아올 용량, push 감사 알림, 끊긴 업로드 정리, 새 CA 로 바뀐 인증서',
               '진짜 레지스트리(registry:2)를 오래 운영하며 생기는 일을 다룹니다. 저장소가 100개를 넘자 감사 스크립트가 일부만 보던 것을 쪽 나누기(Link)로 고치고, '
               '저장소 묶음을 지우면 실제로 돌아올 용량을 blob 공유를 따져 계산하고, push 만 감사 서버로 보내는 알림을 켜고, 끊긴 업로드 중 오래된 것만 치우고, '
               '새 CA 로 바뀐 레지스트리 인증서를 그 레지스트리만 믿게 고칩니다.',
               'docker', '배포 파이프라인', 156, 0, '🗄️',
               [{"title": "Registry HTTP API V2: 카탈로그 쪽 나누기", "url": "https://distribution.github.io/distribution/spec/api/#pagination"},
                {"title": "Distribution 레지스트리 설정(notifications·maintenance·catalog)", "url": "https://distribution.github.io/distribution/about/configuration/"},
                {"title": "Registry notifications", "url": "https://distribution.github.io/distribution/about/notifications/"},
                {"title": "Docker: 레지스트리 인증서 믿게 하기(certs.d)", "url": "https://docs.docker.com/engine/security/certificates/"}], 1513)
b.use_case = '사내 레지스트리가 커지면서 생기는 감사 누락, 용량 계획, push 기록, 쌓이는 업로드 찌꺼기, 인증서 교체 장애를 레지스트리 안을 보며 직접 처리할 수 있어요.'

# 1
b.nt('저장소가 100개를 넘자 감사 스크립트가 일부만 본다',
     '`/srv/ci/repo-report.sh` 는 레지스트리(`localhost:5000`)의 모든 저장소와 태그 수를 `저장소 태그수` 꼴로 한 줄씩 찍어 감사 보고서를 만듭니다. 그런데 저장소가 늘자 보고서에 빠진 팀이 생겼고, '
     '태그를 모두 지운 저장소의 태그 수도 틀리게 나옵니다.\n\n'
     '스크립트를 고쳐 다음을 지키게 하세요.\n\n'
     '- 레지스트리의 저장소를 **하나도 빠짐없이** 한 번씩 찍는다(저장소는 앞으로도 늘어난다)\n'
     '- 태그 수가 맞는다. 태그가 하나도 없는 저장소는 `0` 이다\n\n'
     '레지스트리 설정은 바꾸지 마세요. 채점은 저장소를 새로 더한 뒤 `sh /srv/ci/repo-report.sh` 의 출력을 레지스트리 내용과 비교합니다(줄 순서는 보지 않습니다).',
     '`wget -S` 로 `/v2/_catalog` 의 응답 머리글을 보세요. 한 번에 더 많이 달라고(`?n=`) 하면 어떻게 되는지도 확인해 봅니다. 태그를 다 지운 저장소의 `tags/list` 응답도 직접 읽어 보세요.',
     SOL1, S1,
     [chk('모든 저장소를 빠짐없이 맞는 태그 수로 찍는다', C1A),
      chk('태그가 없는 저장소는 0 으로 찍는다', C1B)])

# 2
b.nt('legacy 저장소들을 지우면 실제로 얼마가 돌아오나',
     '레지스트리(`localhost:5000`) 디스크가 부족해 `legacy/` 로 시작하는 저장소를 모두 정리하려 합니다. 지우기 전에, 정리하고 GC 를 돌리면 **실제로 돌아올 바이트**를 알고 싶습니다.\n\n'
     '`legacy/` 저장소들의 태그가 가리키는 이미지의 층(layers)과 설정(config) blob 가운데 **다른 저장소가 쓰지 않는 것**의 크기를 모두 더해, 바이트 숫자 하나를 `/tmp/freed.txt` 에 쓰세요. '
     '같은 blob 은 한 번만 셉니다(manifest 자체의 크기는 빼고 셉니다).\n\n'
     '아직 아무것도 지우지는 마세요.',
     'manifest 의 `config` 와 `layers` 에 blob 마다 `digest` 와 `size` 가 있습니다. 저장소마다 이미지 크기를 더하면 같은 blob 을 여러 번 세게 됩니다. 먼저 모든 저장소·태그의 blob 목록을 한 파일에 모아 보세요.',
     SOL2, S2,
     [chk('돌아올 바이트를 맞게 적었다', C2A)])

# 3
b.nt('push 만 감사 서버로 보내는 레지스트리 알림 켜기',
     '보안팀이 "누가 언제 어떤 태그를 올렸는지" 기록을 요청했습니다. 감사 수신기 `audit` 컨테이너가 도커 네트워크 `regnet` 안에서 `http://audit:8000/events` 로 받아, 받은 본문을 `/srv/audit/events.log` 에 남깁니다. '
     '레지스트리는 `reg` 컨테이너(호스트 포트 5000, 데이터는 볼륨 `regdata`)이고, 기본 설정 파일을 `/srv/registry/config.yml` 에 꺼내 두었습니다.\n\n'
     '- 레지스트리가 이미지 push 이벤트를 감사 수신기로 보낸다\n'
     '- 감사 수신기가 넘치지 않게 pull 이벤트와 층(blob) 이벤트는 보내지 않는다. 태그가 붙는 manifest 의 push 만 간다\n'
     '- 레지스트리에 있던 이미지(`shop:1.0`, `web:2.4`)는 그대로 남고, 주소(`localhost:5000`)도 그대로다',
     '레지스트리 설정 문서의 알림(notifications) 부분을 보세요. 받을 곳뿐 아니라 무엇을 거를지도 받을 곳마다 정할 수 있습니다. 설정 파일은 컨테이너의 `/etc/docker/registry/config.yml` 자리에 붙여 다시 띄웁니다. '
     '층 이벤트의 `mediaType` 이 무엇인지는 거르기 전에 한 번 받아 보면 압니다. `docker inspect --format` 은 컨테이너 설정에서 원하는 값만 뽑고, `docker pull -q`·`docker push -q` 의 `-q` 는 진행 표시를 줄입니다.',
     SOL3, S3,
     [chk('태그를 올리면 그 push 가 감사 수신기에 기록된다', C3A),
      chk('pull 과 층 이벤트는 기록되지 않는다', C3B)])

# 4
b.nt('끊긴 업로드가 쌓인 레지스트리 디스크 정리하기',
     '레지스트리(`reg` 컨테이너, 저장 위치 `/var/lib/registry`) 디스크가 빠르게 차고 있습니다. 태그도 지우고 GC 도 돌렸지만 줄지 않았습니다. CI 러너가 push 하다 끊긴 업로드가 남은 것으로 보입니다.\n\n'
     '- 시작한 지 **24시간이 넘은** 업로드 찌꺼기를 모두 지운다\n'
     '- 24시간이 안 된 업로드는 지금 진행 중일 수 있으니 그대로 둔다\n'
     '- 올라가 있는 이미지(`shop:1.0`, `web:2.0`)의 데이터는 건드리지 않는다',
     '업로드는 저장소 폴더 아래 `_uploads/<업로드 id>/` 에 쌓입니다. 업로드마다 시작한 시각을 적어 둔 파일이 그 안에 있습니다. `docker exec reg ...` 로 컨테이너 안을 볼 수 있습니다.',
     SOL4, S4,
     [chk('24시간이 넘은 업로드 찌꺼기가 모두 지워졌다', C4A),
      chk('진행 중일 수 있는 업로드와 이미지 데이터는 그대로다', C4B)])

# 5
b.nt('레지스트리 인증서를 새 CA 로 바꾼 뒤 push 가 x509 로 실패한다',
     '사내 레지스트리 `reg.lab:5443` 의 인증서를 어제 새 사내 CA 로 다시 발급했습니다. 그 뒤로 이 CI 러너(지금 터미널의 docker)에서 `docker push reg.lab:5443/team/app:1.5` 가 '
     '`x509: certificate signed by unknown authority` 로 실패합니다. 보관용 레지스트리 `arch.lab:5444` 는 아직 옛 CA 인증서를 씁니다. 사내 CA 인증서는 `/srv/pki/` 에 있습니다.\n\n'
     '- `reg.lab:5443` 에 push·pull 이 인증서 확인을 거쳐 된다(`insecure-registries` 로 확인을 끄지 않는다)\n'
     '- `arch.lab:5444` 에서도 계속 pull 이 된다\n'
     '- 두 레지스트리의 인증서는 바꾸지 않는다',
     '서버가 보여 주는 인증서는 `openssl s_client -connect 호스트:포트 -servername 호스트` 로 받고, `openssl x509 -noout -subject -issuer` 로 주인과 발급자(issuer)를 봅니다. 도커가 레지스트리마다 어떤 CA 를 믿는지는 이 러너의 도커 설정 폴더(`/etc/docker`) 아래를 찾아보세요.',
     SOL5, S5,
     [chk('reg.lab:5443 에 인증서 확인을 거쳐 push·pull 이 된다', C5A),
      chk('arch.lab:5444 는 그대로 되고 두 인증서는 바뀌지 않았다', C5B)])

b.choice('태그 목록의 마지막 태그를 최신으로 쓰면',
         '배포 스크립트가 registry:2 의 `GET /v2/shop/tags/list` 응답에서 **마지막 태그**를 가장 최근 릴리스로 골라 배포합니다. 그런데 가끔 한참 옛 버전이 배포됩니다. 원인과 고치는 방법으로 가장 알맞은 것은?',
         '태그 목록 API 가 어떤 순서를 약속하는지 생각해 보세요.',
         ['목록 순서는 약속된 것이 없으니, 정식 릴리스 태그만 골라 버전 규칙으로 정렬(sort -V)한 뒤 마지막을 고른다',
          '목록은 이름의 사전순이라 1.10.0 이 1.9.0 보다 앞에 오니, 목록을 뒤집은(tac) 뒤 첫 태그를 고른다',
          '목록은 올린 순서인데 레지스트리가 몇 분 늦게 갱신하므로, push 하고 1분쯤 기다렸다가 다시 받은 마지막 태그를 쓴다',
          '목록은 최근에 pull 된 순서라서, 고르기 전에 모든 태그를 한 번씩 pull 해 두면 올린 순서와 같아진다'], 0,
         'registry:2(2.8)의 tags/list 는 올린 순서도 버전 순서도 약속하지 않습니다(registry 2.8.3 에 태그 150개를 올려 보면 정렬되지 않은 채 나옵니다). '
         '사전순도 아니므로 뒤집어도 답이 안 되고, 갱신 지연이나 pull 순서와도 관계가 없습니다. "가장 최근" 은 태그 이름의 버전 규칙(`grep -E "^[0-9]+\\.[0-9]+\\.[0-9]+$" | sort -V | tail -1`)으로 정하거나, '
         '배포 기록에 digest 를 남겨 그것을 씁니다.')

b.fill('7일 넘은 끊긴 업로드를 레지스트리가 스스로 지우게',
       '레지스트리 설정에 끊긴 업로드 자동 정리를 켜려 합니다. 7일이 넘은 업로드를 지우게 하려면 빈칸에 무엇을 써야 레지스트리가 제대로 뜰까요?',
       '이 값은 Go 언어의 시간 길이 글자로 읽힙니다. Go 가 아는 가장 큰 단위가 무엇인지 생각해 보세요.',
       'storage:\n  maintenance:\n    uploadpurging:\n      enabled: true\n      age: {0}\n      interval: 24h\n      dryrun: false',
       ['168h', '7d', '604800', '1w'], [0],
       'age·interval 은 Go 의 시간 길이(`time.ParseDuration`)로 읽혀 단위가 ns·us·ms·s·m·h 까지만 있습니다. 7일은 `168h` 로 씁니다. '
       '`7d`·`1w` 는 "unknown unit" 으로, 단위 없는 `604800` 은 "age is not a string" 으로 레지스트리가 panic 하며 뜨지 않습니다(registry 2.8.3 에서 확인). '
       '첫 정리는 레지스트리가 뜬 바로 그때가 아니라 조금 지나서 돌 수 있고, 그 뒤로는 interval 마다 돕니다. 진행 중인 업로드를 지우지 않게 age 는 가장 긴 push 시간보다 넉넉히 둡니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    2: EX + '''# 저장소와 태그를 모두 본다
wget -qO- http://localhost:5000/v2/_catalog
wget -qO- http://localhost:5000/v2/legacy/app/tags/list
wget -qO- http://localhost:5000/v2/legacy/batch/tags/list
wget -qO- http://localhost:5000/v2/shop/tags/list
wget -qO- http://localhost:5000/v2/web/tags/list

# 이미지마다 설정(config)과 층(layers)의 digest 와 size 를 찍는다
for i in legacy/app:v1 legacy/app:v2 legacy/app:v3 legacy/app:v4 legacy/batch:nightly legacy/batch:v2-compat shop:2.0 web:1.0 web:1.1; do
  echo "== $i"
  docker buildx imagetools inspect --raw localhost:5000/$i | grep -E '"(digest|size)"'
done

# legacy/ 에 나온 digest 가운데 다른 저장소에도 나오는 것(베이스 층, 같은 이미지)은 빼고,
# legacy/ 안에서 겹치는 것은 한 번만 세어 size 를 더한다
echo $((402932 + 450743 + 1031 + 503202 + 1031 + 1031 + 433940 + 1031)) > /tmp/freed.txt; cat /tmp/freed.txt

# 레지스트리는 같은 blob(층·config)을 한 번만 저장하고 저장소들이 나눠 쓴다. 저장소를 지워도 다른 저장소가 쓰는 blob(베이스 층, 같은 이미지를 붙인 태그)은 GC 뒤에도 남는다
# 이미지 크기를 저장소마다 더하면 같은 blob 을 여러 번 센다. digest 로 모아 한 번씩만 센다''',
    3: '''# audit 과 같은 네트워크에 있어야 이름으로 찾는다. 지금 reg 가 어느 네트워크와 볼륨을 쓰는지 본다
docker inspect reg --format '{{json .HostConfig.Binds}} {{json .NetworkSettings.Networks}}'

# 층(blob)의 이벤트는 mediaType 이 application/octet-stream 이라 그것과 pull 을 거른다
```edit /srv/registry/config.yml
     interval: 10s
     threshold: 3
+notifications:
+  endpoints:
+    - name: audit
+      url: http://audit:8000/events
+      timeout: 2s
+      threshold: 5
+      backoff: 1s
+      ignoredmediatypes:
+        - application/octet-stream
+      ignore:
+        actions:
+          - pull
```

# 같은 볼륨과 포트로, 고친 설정을 끼워 다시 띄운다
docker rm -f reg; docker run -d --name reg --network regnet -p 5000:5000 -v regdata:/var/lib/registry -v /srv/registry/config.yml:/etc/docker/registry/config.yml registry:2
docker pull localhost:5000/shop:1.0; docker tag localhost:5000/shop:1.0 localhost:5000/shop:audit-test; docker push localhost:5000/shop:audit-test
sleep 1; grep -E '"(action|tag|mediaType)"' /srv/audit/events.log

# 레지스트리는 push·pull 마다 이벤트를 만들어 notifications.endpoints 로 보낸다. 층(blob)마다 application/octet-stream 이벤트가, pull 마다 이벤트가 생기므로 감사에 필요한 것만 남기고 거른다
# 데이터는 볼륨(regdata)에 있으니 같은 볼륨으로 다시 띄우면 그대로다. 감사 서버 이름(audit)을 풀려면 같은 네트워크에 붙인다''',
    4: EX + '''# 업로드마다 시작한 시각(startedat)을 경로와 함께 찍고, 지금 시각(UTC)과 견준다
docker exec reg sh -c 'grep "" /var/lib/registry/docker/registry/v2/repositories/*/_uploads/*/startedat'
date -u

# 하루가 넘은 업로드의 폴더만 지운다
docker exec reg rm -rf /var/lib/registry/docker/registry/v2/repositories/shop/_uploads/f55bf476-f10c-491c-8a39-ed490403fbec
docker exec reg rm -rf /var/lib/registry/docker/registry/v2/repositories/web/_uploads/ad2115fb-d477-4622-a3cb-148ff129d940
docker exec reg rm -rf /var/lib/registry/docker/registry/v2/repositories/web/_uploads/fc1fe67a-5840-4558-ba46-bf6d1a84edaf

docker exec reg sh -c 'ls -d /var/lib/registry/docker/registry/v2/repositories/*/_uploads/*' 

# push 가 중간에 끊기면 받던 데이터가 _uploads/<uuid>/ 에 남는다. garbage-collect 는 _uploads 를 보지 않는다(태그 없는 층만 지운다)
# 레지스트리는 uploadpurging(기본 168h 보다 오래된 것, 24h 마다)으로 스스로 지운다. 급하게 손으로 지울 때는 지금 진행 중인 업로드(최근 시작)를 남긴다'''
})

# 뼈대에서 핵심 줄만 채우기 (skel_sol.py)
from skel_sol import skel
skel(b, {
    1: dict(file='/srv/ci/repo-report.sh', runs=['sh /srv/ci/repo-report.sh | wc -l', "sh /srv/ci/repo-report.sh | grep ' 0$'"], desc=[('`/srv/ci/repo-report.sh` 는 레지스트리', '지금까지 쓰던 `/srv/ci/repo-report.sh` 는 레지스트리'), ('스크립트를 고쳐 다음을 지키게 하세요.', '새로 쓰던 스크립트를 마저 채워 다음을 지키게 하세요.')], end='_catalog 는 한 번에 n 개(기본 100)까지만 주고, 레지스트리 한도(maxentries)보다 큰 n 은 400 으로 거부한다. 응답의 Link 머리글에 적힌 다음 쪽 주소를 따라가도 된다', code=r'''
#!/bin/sh
# 모든 저장소와 태그 수를 "저장소 태그수" 로 찍는다. _catalog 는 이름순으로 한 번에 100개까지만 준다
U=http://localhost:5000
catalog() { wget -qO- "$U/v2/_catalog?$1" | sed 's/.*\[//; s/\].*//' | tr -d '"' | tr ',' '\n'; }   # 저장소 이름을 한 줄에 하나씩 찍는다
tags() { wget -qO- "$U/v2/$1/tags/list"; }                                                          # 저장소 하나의 태그 목록(JSON)

last=                                  # 지금까지 받은 마지막 저장소 이름
while true; do
  #[ last 다음부터 100개를 page 에 담는다 (catalog "n=100&last=이름")
  #> last 를 주면 그 이름 다음 저장소부터 돌려준다. 처음에는 비어 있으니 맨 앞부터다
  #| page=
  page=$(catalog "n=100&last=$last")
  #]
  [ -z "$page" ] && break              # 더 없으면 끝낸다

  for r in $page; do
    #[ 태그가 하나도 없으면(tags 결과에 "tags":null 이 있으면) n=0, 아니면 태그 수를 n 에 담는다 (쉼표를 줄바꿈으로 바꿔 줄 수를 센다)
    #> 태그를 모두 지운 저장소는 목록에 남고 tags 가 null 이다. 그대로 세면 1 이 된다
    #| n=
    if tags $r | grep -q '"tags":null'; then
      n=0
    else
      n=$(tags $r | sed 's/.*"tags"//' | tr ',' '\n' | wc -l)
    fi
    #]
    echo "$r $n"
  done

  #[ page 의 마지막 줄을 last 에 담는다 (tail)
  #> 이 줄이 없으면 같은 쪽을 끝없이 다시 받는다
  #| break
  last=$(echo "$page" | tail -n 1)
  #]
done
'''),
})

if __name__ == '__main__':
    preview(b)
