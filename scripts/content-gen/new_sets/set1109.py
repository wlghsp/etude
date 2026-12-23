import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1109: 미들웨어 단원 23(CI/CD·레지스트리) 실습 2 — 1041 뒤에 둔다. 실습 6개(퀴즈 없음).
# 근거: 2026-12-07 Jiho "좋습니다. 진행"(약한 단원부터, 분야별 35% 쪽으로). 단원 23 은 실습 19%(93·116·1041).
# 샌드박스 docker(dind, busybox 셸, curl·jq 없음): 진짜 registry:2 와 docker build·push·pull. 정답은 /var/tmp/.lab_* (위협 모델 안).
# 비교한 세트: 528(사설 레지스트리 기본), 529(레지스트리 오류), 1041(커밋 해시 태그·재빌드 없는 승격·digest 고정·운영 빌드 찾기·보존 목록), 93·116(Jenkins·상황집).
#   겹치지 않게: 다른 레지스트리로 릴리스 복제(digest 유지), 테스트를 통과해야만 push 하는 CI 스크립트, 덮어쓰인 릴리스 태그 찾기,
#   이동 태그(1·1.4·latest) 옮기기, 남은 레지스트리 인증 정보 읽고 지우기, 백업 전 레지스트리 읽기 전용 전환만 다룬다.
# 태그 삭제 + garbage-collect 는 뺐다: docker 29 가 OCI index 로 push 하면 registry:2 GC 가 untagged 이미지 층을 지우지 않고,
#   --delete-untagged 는 다른 태그가 쓰는 층까지 지웠다(2026-12-07 dind 에서 확인).

def put(path, text):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"

ACCEPT = 'Accept: application/vnd.oci.image.index.v1+json, application/vnd.oci.image.manifest.v1+json, application/vnd.docker.distribution.manifest.list.v2+json, application/vnd.docker.distribution.manifest.v2+json'

COMMON = r'''set -e
docker rm -f -v $(docker ps -aq) >/dev/null 2>&1 || true
docker volume rm regdata >/dev/null 2>&1 || true
docker images --format '{{.Repository}}:{{.Tag}}' | grep '^localhost:500[01]/' | xargs -r docker rmi -f >/dev/null 2>&1 || true
rm -rf /srv/ci /srv/app /srv/backup /tmp/*.txt /var/tmp/.lab_* /root/.docker/config.json; mkdir -p /srv
docker image inspect alpine:3.20 >/dev/null 2>&1 || docker pull -q alpine:3.20 >/dev/null
docker image inspect registry:2 >/dev/null 2>&1 || docker pull -q registry:2 >/dev/null
wait_reg() { for i in $(seq 1 60); do wget -qO- -T 1 http://localhost:$1/v2/ >/dev/null 2>&1 && return 0; sleep 0.5; done; return 1; }
A='ACCEPT'
dig() { wget -S -q --header "$A" -O /dev/null "http://localhost:$1/v2/$2/manifests/$3" 2>&1 | tr -d '\r' | awk '/Docker-Content-Digest/ {print $2}'; }
# img 포트 저장소 태그 내용: 작은 이미지를 만들어 올린다
img() { d=$(mktemp -d); printf 'FROM alpine:3.20\nRUN echo "%s" > /version.txt\nCMD ["cat", "/version.txt"]\n' "$4" > "$d/Dockerfile"
  docker build -q -t "localhost:$1/$2:$3" "$d" >/dev/null; docker push -q "localhost:$1/$2:$3" >/dev/null; rm -rf "$d"; }
'''.replace('ACCEPT', ACCEPT)

def setup(body):
    return put('/var/tmp/.s.sh', COMMON + body) + ' && sh /var/tmp/.s.sh; rc=$?; rm -f /var/tmp/.s.sh; exit $rc'

def DIG(port, repo, tag):
    return f"$(wget -S -q --header '{ACCEPT}' -O /dev/null http://localhost:{port}/v2/{repo}/manifests/{tag} 2>&1 | tr -d '\\r' | awk '/Docker-Content-Digest/ {{print $2}}')"

# 1: 본 레지스트리(5000)와 DR 레지스트리(5001)
S1 = setup(r'''docker run -d --name reg -p 5000:5000 registry:2 >/dev/null; docker run -d --name dr -p 5001:5000 registry:2 >/dev/null
wait_reg 5000; wait_reg 5001
t=$(head -c 3 /dev/urandom | od -An -tx1 | tr -d ' \n')
for v in 2.0.0 2.1.0 2.1.1; do img 5000 pay $v "pay $v $t"; done
for v in dev-41 dev-42 pr-7; do img 5000 pay $v "pay $v $t"; done
for v in 2.0.0 2.1.0 2.1.1; do echo "$v $(dig 5000 pay $v)"; done > /var/tmp/.lab_rel
docker images --format '{{.Repository}}:{{.Tag}}' | grep '^localhost:5000/' | xargs -r docker rmi -f >/dev/null 2>&1 || true
''')
# 2: 테스트가 들어 있는 앱 저장소 두 커밋
S2 = setup(r'''docker run -d --name reg -p 5000:5000 registry:2 >/dev/null; wait_reg 5000
mkdir -p /srv/app /srv/ci && cd /srv/app && git init -q && git config user.email ci@example.com && git config user.name ci
printf 'FROM alpine:3.20\nCOPY . /app\nCMD ["sh", "/app/run.sh"]\n' > Dockerfile
printf 'echo "price=$(cat /app/price)"\n' > run.sh
printf '[ "$(cat /app/price)" -gt 0 ] || { echo "FAIL: price must be positive"; exit 1; }\necho "ok"\n' > test.sh
echo 1200 > price; git add -A; git commit -q -m "가격 1200"; git rev-parse --short HEAD > /var/tmp/.lab_good
echo 0 > price; git add -A; git commit -q -m "가격 0 (버그)"; git rev-parse --short HEAD > /var/tmp/.lab_bad
cp /var/tmp/.lab_good /srv/ci/good-commit.txt; cp /var/tmp/.lab_bad /srv/ci/bad-commit.txt
''')
# 3: 릴리스 때 기록한 digest 와 지금 레지스트리의 digest
S3 = setup(r'''docker run -d --name reg -p 5000:5000 registry:2 >/dev/null; wait_reg 5000
mkdir -p /srv/ci; t=$(head -c 3 /dev/urandom | od -An -tx1 | tr -d ' \n')
for v in 3.0.0 3.0.1 3.1.0 3.1.1 3.2.0; do img 5000 shop $v "shop $v $t"; echo "$v $(dig 5000 shop $v)"; done > /srv/ci/release-digests.txt
set -- 3.0.1 3.1.0 3.1.1 3.2.0; k=$(( $(od -An -tu1 -N1 /dev/urandom) % 4 + 1 )); eval o1=\${$k}
img 5000 shop $o1 "shop $o1 hotfix-overwrite $t"
o2=""; if [ $(( $(od -An -tu1 -N1 /dev/urandom) % 2 )) = 1 ] && [ $o1 != 3.0.0 ]; then o2=3.0.0; img 5000 shop 3.0.0 "shop 3.0.0 rebuilt $t"; fi
printf '%s\n' $o1 $o2 | grep . | sort > /var/tmp/.lab_over
docker images --format '{{.Repository}}:{{.Tag}}' | grep '^localhost:5000/' | xargs -r docker rmi -f >/dev/null 2>&1 || true
''')
# 4: 새 릴리스 1.4.3
S4 = setup(r'''docker run -d --name reg -p 5000:5000 registry:2 >/dev/null; wait_reg 5000
t=$(head -c 3 /dev/urandom | od -An -tx1 | tr -d ' \n')
img 5000 api 1.3.9 "api 1.3.9 $t"; docker tag localhost:5000/api:1.3.9 localhost:5000/api:1.3; docker push -q localhost:5000/api:1.3 >/dev/null
img 5000 api 1.4.2 "api 1.4.2 $t"
for x in 1.4 1 latest; do docker tag localhost:5000/api:1.4.2 localhost:5000/api:$x; docker push -q localhost:5000/api:$x >/dev/null; done
img 5000 api 1.4.3 "api 1.4.3 $t"
echo "$(dig 5000 api 1.3)" > /var/tmp/.lab_13; echo "$(dig 5000 api 1.4.3)" > /var/tmp/.lab_143; echo "$(dig 5000 api 1.4.2)" > /var/tmp/.lab_142
docker images --format '{{.Repository}}:{{.Tag}}' | grep '^localhost:5000/' | xargs -r docker rmi -f >/dev/null 2>&1 || true
''')
# 5: CI 러너에 남은 로그인 정보 셋
S5 = setup(r'''mkdir -p /root/.docker
u=$(printf 'jenkins\ndeploy-bot\nkim.dev\n' | shuf | head -1); p=$(head -c 6 /dev/urandom | od -An -tx1 | tr -d ' \n')
a1=$(printf 'ci-push:%s' "$(head -c 4 /dev/urandom | od -An -tx1 | tr -d ' \n')" | base64)
a2=$(printf '%s:%s' "$u" "$p" | base64)
a3=$(printf 'robot$etude+ci:%s' "$(head -c 4 /dev/urandom | od -An -tx1 | tr -d ' \n')" | base64)
printf '{\n\t"auths": {\n\t\t"harbor.etude.internal": {\n\t\t\t"auth": "%s"\n\t\t},\n\t\t"registry.old.example:5000": {\n\t\t\t"auth": "%s"\n\t\t},\n\t\t"localhost:5000": {\n\t\t\t"auth": "%s"\n\t\t}\n\t}\n}\n' "$a3" "$a2" "$a1" > /root/.docker/config.json
echo "$u" > /var/tmp/.lab_user; echo "$a3" > /var/tmp/.lab_a3; echo "$a1" > /var/tmp/.lab_a1
''')
# 6: 이름 있는 볼륨을 쓰는 레지스트리
S6 = setup(r'''docker volume create regdata >/dev/null
docker run -d --name reg -p 5000:5000 -v regdata:/var/lib/registry --restart unless-stopped registry:2 >/dev/null; wait_reg 5000
t=$(head -c 3 /dev/urandom | od -An -tx1 | tr -d ' \n')
img 5000 shop 5.0.0 "shop 5.0.0 $t"; img 5000 pay 1.0.0 "pay 1.0.0 $t"
echo "$(dig 5000 shop 5.0.0)" > /var/tmp/.lab_shop
docker images --format '{{.Repository}}:{{.Tag}}' | grep '^localhost:5000/' | xargs -r docker rmi -f >/dev/null 2>&1 || true
''')

b = SetBuilder(1109, '레지스트리 운영 실습 2: DR 로 릴리스 복제, 테스트 통과해야 push, 덮어쓰인 태그 찾기, 이동 태그, 남은 로그인 정보, 백업 전 읽기 전용',
               '진짜 registry:2 와 docker 로 CI/CD 에서 레지스트리를 다룹니다. 릴리스 태그만 DR 레지스트리로 digest 그대로 복제하고, 테스트를 통과해야만 push 하는 CI 스크립트를 쓰고, '
               '릴리스 뒤에 덮어쓰인 태그를 digest 기록으로 찾고, 1·1.4·latest 같은 이동 태그를 옮기고, CI 러너에 남은 로그인 정보를 읽고 지우고, 백업 전에 레지스트리를 읽기 전용으로 돌립니다.',
               'docker', '배포 파이프라인', 156, 0, '📦',
               [{"title": "Distribution registry configuration", "url": "https://distribution.github.io/distribution/about/configuration/"},
                {"title": "docker login: credential store", "url": "https://docs.docker.com/reference/cli/docker/login/"},
                {"title": "Registry HTTP API V2", "url": "https://distribution.github.io/distribution/spec/api/"}], 1109)
b.use_case = '릴리스 이미지를 다른 레지스트리로 옮기거나, 태그가 몰래 바뀌었는지 확인하거나, 레지스트리를 백업할 때 실제로 쓰는 절차를 익혀요.'

b.nt('릴리스 이미지만 DR 레지스트리로 복제하기',
     '본 레지스트리 `localhost:5000` 의 `pay` 저장소에는 릴리스 태그(`2.0.0`·`2.1.0`·`2.1.1`)와 개발 태그(`dev-*`·`pr-*`)가 섞여 있습니다. 재해 복구용 레지스트리 `localhost:5001` 의 `pay` 저장소로 **릴리스 태그 셋만** 복제하세요. 다시 빌드하지 말고 받은 이미지를 그대로 올려, 두 레지스트리의 digest 가 같아야 합니다.',
     '태그 목록은 `wget -qO- http://localhost:5000/v2/pay/tags/list`. 태그마다 `docker pull localhost:5000/pay:태그` → `docker tag localhost:5000/pay:태그 localhost:5001/pay:태그` → `docker push` 하면 내용이 같아 digest 도 같습니다. digest 는 레지스트리 API 응답 헤더 `Docker-Content-Digest` 로 비교합니다(실습 3 힌트 참고).',
     "wget -qO- http://localhost:5000/v2/pay/tags/list; echo\n"
     "for v in 2.0.0 2.1.0 2.1.1; do\n  docker pull -q localhost:5000/pay:$v\n  docker tag localhost:5000/pay:$v localhost:5001/pay:$v\n  docker push -q localhost:5001/pay:$v\ndone\n"
     "wget -qO- http://localhost:5001/v2/pay/tags/list; echo\n\n"
     "# 같은 이미지를 다시 빌드하면 digest 가 바뀌어 '검증한 그 이미지' 라는 보장이 깨진다. 복제는 받은 그대로 올린다\n"
     "# 실무에서는 Harbor 복제 규칙, skopeo copy, crane copy 가 같은 일을 이미지를 내려받지 않고 한다",
     S1,
     [chk('DR 레지스트리에 릴리스 태그 셋만 있다',
          '[ "$(wget -qO- http://localhost:5001/v2/pay/tags/list 2>/dev/null | sed \'s/.*"tags":\\[//; s/\\].*//; s/"//g\' | tr "," "\\n" | sort | tr "\\n" " ")" = "2.0.0 2.1.0 2.1.1 " ]'),
      chk('셋 모두 본 레지스트리 릴리스와 digest 가 같다',
          'while read v d; do [ "' + DIG(5001, 'pay', '$v') + '" = "$d" ] || exit 1; done < /var/tmp/.lab_rel')])

b.nt('테스트를 통과해야만 push 하는 CI 스크립트',
     '`/srv/app` 은 앱 저장소입니다. 이미지 안에서 `sh /app/test.sh` 를 돌리면 테스트가 됩니다. 커밋 해시 하나를 인자로 받아 다음을 하는 CI 스크립트 `/srv/ci/ci.sh` 를 쓰세요.\n\n'
     '1. 그 커밋을 꺼내 `localhost:5000/app:<커밋해시>` 로 빌드한다\n2. 빌드한 이미지로 컨테이너를 띄워 `sh /app/test.sh` 를 돌린다\n3. 테스트가 성공하면 push 하고 0 으로 끝난다. 실패하면 **push 하지 않고** 0 이 아닌 값으로 끝난다\n\n'
     '`/srv/ci/good-commit.txt`·`bad-commit.txt` 의 커밋으로 각각 돌려 보세요(채점은 레지스트리를 비운 뒤 두 커밋으로 스크립트를 다시 돌립니다).',
     '`set -e` 를 두면 실패한 명령에서 바로 멈춥니다. `git -C /srv/app archive 커밋 | tar -x -C 작업폴더` 로 그 커밋의 파일만 꺼낼 수 있습니다. 테스트는 `docker run --rm 이미지 sh /app/test.sh`.',
     "cat > /srv/ci/ci.sh <<'EOF'\n#!/bin/sh\nset -e\nc=$1\nw=$(mktemp -d)\ngit -C /srv/app archive \"$c\" | tar -x -C \"$w\"\n"
     "docker build -q -t localhost:5000/app:$c \"$w\"\nrm -rf \"$w\"\ndocker run --rm localhost:5000/app:$c sh /app/test.sh\ndocker push -q localhost:5000/app:$c\nEOF\n"
     "chmod +x /srv/ci/ci.sh\n/srv/ci/ci.sh $(cat /srv/ci/good-commit.txt); echo rc=$?\n/srv/ci/ci.sh $(cat /srv/ci/bad-commit.txt); echo rc=$?\n"
     "wget -qO- http://localhost:5000/v2/app/tags/list; echo\n\n"
     "# 테스트를 통과한 이미지만 레지스트리에 있으면, 레지스트리에 있다는 것 자체가 '테스트를 통과했다' 는 뜻이 된다\n"
     "# 커밋 해시 태그는 어느 소스로 만든 이미지인지 바로 알려 준다(1041)",
     S2,
     [chk('좋은 커밋은 0 으로 끝나고 그 이미지가 push 된다',
          'g=$(cat /var/tmp/.lab_good); [ -x /srv/ci/ci.sh ] || exit 1; docker rm -f reg >/dev/null 2>&1; docker run -d --name reg -p 5000:5000 registry:2 >/dev/null 2>&1 || exit 1; '
          'for i in $(seq 1 20); do wget -qO- -T 1 http://localhost:5000/v2/ >/dev/null 2>&1 && break; sleep 0.3; done; docker rmi -f localhost:5000/app:$g >/dev/null 2>&1; '
          '/srv/ci/ci.sh $g >/dev/null 2>&1 || exit 1; docker rmi -f localhost:5000/app:$g >/dev/null 2>&1; docker pull -q localhost:5000/app:$g >/dev/null 2>&1 && [ "$(docker run --rm localhost:5000/app:$g 2>/dev/null)" = "price=1200" ]'),
      chk('나쁜 커밋은 0 이 아닌 값으로 끝나고 push 되지 않는다',
          'x=$(cat /var/tmp/.lab_bad); [ -x /srv/ci/ci.sh ] && ! /srv/ci/ci.sh $x >/dev/null 2>&1 && ! wget -qO- http://localhost:5000/v2/app/tags/list 2>/dev/null | grep -q "\\"$x\\""')])

b.nt('릴리스 뒤에 덮어쓰인 태그 찾기',
     '릴리스할 때마다 태그와 digest 를 `/srv/ci/release-digests.txt` 에 기록해 왔습니다. 그런데 누군가 이미 나간 릴리스 태그에 다른 이미지를 다시 push 한 것 같습니다. `localhost:5000/shop` 에서 기록과 지금 digest 가 **다른** 태그를 한 줄에 하나씩, 정렬해 `/tmp/overwritten.txt` 에 쓰세요.',
     '태그의 지금 digest 는 레지스트리 API 응답 헤더 `Docker-Content-Digest` 에 있습니다. `wget -S -q --header "Accept: application/vnd.oci.image.index.v1+json" -O /dev/null http://localhost:5000/v2/shop/manifests/태그` 의 출력(표준 에러)을 보세요. `docker pull` 뒤 `RepoDigests` 로 봐도 됩니다.',
     "cd /srv/ci\nA='Accept: application/vnd.oci.image.index.v1+json, application/vnd.oci.image.manifest.v1+json'\n"
     "while read v d; do\n  now=$(wget -S -q --header \"$A\" -O /dev/null http://localhost:5000/v2/shop/manifests/$v 2>&1 | tr -d '\\r' | awk '/Docker-Content-Digest/ {print $2}')\n"
     "  [ \"$now\" = \"$d\" ] || echo $v\ndone < release-digests.txt | sort > /tmp/overwritten.txt\ncat /tmp/overwritten.txt\n\n"
     "# 태그는 움직이는 이름표라 같은 이름에 다른 이미지를 올릴 수 있다. 배포는 digest 로 고정하고(1041), Harbor 등은 릴리스 태그를 '변경 불가' 로 막는다\n"
     "# Accept 헤더 없이 물으면 레지스트리가 옛 형식으로 바꿔 답하거나 다른 digest 를 줄 수 있다",
     S3,
     [chk('덮어쓰인 태그를 모두, 그것만 적었다', '[ -s /var/tmp/.lab_over ] && [ "$(grep . /tmp/overwritten.txt 2>/dev/null | tr -d " \\t" | sort)" = "$(cat /var/tmp/.lab_over)" ]')])

b.nt('이동 태그를 새 릴리스로 옮기기',
     '`localhost:5000/api` 에 새 릴리스 `1.4.3` 을 올렸습니다. 사용자들은 고정 버전 대신 `1.4`·`1`·`latest` 같은 이동 태그를 씁니다. 이 셋이 `1.4.3` 과 같은 이미지를 가리키게 옮기세요. `1.3` 은 1.3 계열 최신 이미지를 그대로 가리켜야 하고, `1.4.2` 도 그대로여야 합니다.',
     '`docker pull localhost:5000/api:1.4.3` 후 `docker tag ... :1.4` 하고 `docker push` 하면 태그만 새 digest 로 바뀝니다. 다시 빌드하지 마세요.',
     "docker pull -q localhost:5000/api:1.4.3\nfor x in 1.4 1 latest; do docker tag localhost:5000/api:1.4.3 localhost:5000/api:$x; docker push -q localhost:5000/api:$x; done\n"
     "A='Accept: application/vnd.oci.image.index.v1+json'\nfor x in 1.3 1.4.2 1.4.3 1.4 1 latest; do echo \"$x $(wget -S -q --header \"$A\" -O /dev/null http://localhost:5000/v2/api/manifests/$x 2>&1 | awk '/Docker-Content-Digest/ {print $2}')\"; done\n\n"
     "# 고정 태그(1.4.3)는 한 번 올리면 바꾸지 않고, 이동 태그(1.4·1·latest)는 릴리스마다 옮긴다\n"
     "# 운영 배포에는 이동 태그 대신 고정 태그나 digest 를 쓴다. latest 는 언제 무엇을 가리킬지 모른다",
     S4,
     [chk('1.4·1·latest 가 1.4.3 과 같은 이미지다',
          'w=$(cat /var/tmp/.lab_143); [ -n "$w" ] && [ "' + DIG(5000, 'api', '1.4') + '" = "$w" ] && [ "' + DIG(5000, 'api', '1') + '" = "$w" ] && [ "' + DIG(5000, 'api', 'latest') + '" = "$w" ] && [ "' + DIG(5000, 'api', '1.4.3') + '" = "$w" ]'),
      chk('1.3 과 1.4.2 는 그대로다',
          '[ "' + DIG(5000, 'api', '1.3') + '" = "$(cat /var/tmp/.lab_13)" ] && [ "' + DIG(5000, 'api', '1.4.2') + '" = "$(cat /var/tmp/.lab_142)" ]')])

b.nt('CI 러너에 남은 로그인 정보 읽고 지우기',
     '오래된 CI 러너의 `/root/.docker/config.json` 에 레지스트리 로그인 정보가 남아 있습니다. 이 파일의 `auth` 값은 암호화가 아니라 `사용자:비밀번호` 를 base64 로 적은 것입니다.\n\n'
     '1. 이제 쓰지 않는 `registry.old.example:5000` 에 **어떤 사용자로** 로그인돼 있었는지 `/tmp/olduser.txt` 에 쓰세요(사용자 이름만).\n'
     '2. 그 레지스트리의 로그인 정보만 지우세요. 다른 두 레지스트리 정보는 남겨 둡니다.',
     '`grep -A1 레지스트리 /root/.docker/config.json` 으로 auth 값을 찾아 `echo 값 | base64 -d` 하면 `사용자:비밀번호` 가 나옵니다. 지우기는 `docker logout 레지스트리주소`(서버에 접속하지 않고 파일에서만 지웁니다).',
     "cat /root/.docker/config.json\na=$(grep -A1 '\"registry.old.example:5000\"' /root/.docker/config.json | sed -n 's/.*\"auth\": \"\\(.*\\)\".*/\\1/p')\n"
     "echo \"$a\" | base64 -d | cut -d: -f1 > /tmp/olduser.txt\ncat /tmp/olduser.txt\ndocker logout registry.old.example:5000\ncat /root/.docker/config.json\n\n"
     "# config.json 을 읽을 수 있는 사람은 비밀번호도 읽는다. CI 러너에서는 credential helper(credsStore)를 쓰거나, 작업이 끝나면 docker logout 한다\n"
     "# 사람 계정 대신 권한을 좁힌 로봇 계정(Harbor robot account)과 짧은 토큰을 쓴다",
     S5,
     [chk('옛 레지스트리에 로그인했던 사용자를 맞게 적었다', '[ -s /var/tmp/.lab_user ] && [ "$(grep . /tmp/olduser.txt 2>/dev/null | tr -d " \\t")" = "$(cat /var/tmp/.lab_user)" ]'),
      chk('옛 레지스트리 정보만 지워졌다',
          'f=/root/.docker/config.json; ! grep -q "registry.old.example" $f && grep -q "$(cat /var/tmp/.lab_a3)" $f && grep -q "$(cat /var/tmp/.lab_a1)" $f')])

b.nt('백업하기 전에 레지스트리를 읽기 전용으로 돌리기',
     '레지스트리 `reg`(데이터는 이름 있는 볼륨 `regdata`)의 저장소를 파일로 백업하려 합니다. 백업 도중 push 가 들어오면 반쯤 쓰인 이미지가 백업에 섞입니다. 다음을 하세요.\n\n'
     '1. `reg` 를 같은 볼륨·같은 포트(5000)로 다시 만들되 **읽기 전용 모드**(환경 변수)로 띄운다(pull 은 되고 push 는 거부)\n'
     '2. 볼륨 내용을 `/srv/backup/registry.tar` 로 묶는다(tar 안에 `docker/registry/v2` 경로가 보이게)',
     '읽기 전용은 환경 변수 `REGISTRY_STORAGE_MAINTENANCE_READONLY=\'{"enabled":true}\'` 로 켭니다. 볼륨 백업은 `docker run --rm -v regdata:/data:ro -v /srv/backup:/backup alpine:3.20 tar -cf /backup/registry.tar -C /data .` 처럼 다른 컨테이너로 합니다.',
     "docker rm -f reg\ndocker run -d --name reg -p 5000:5000 -v regdata:/var/lib/registry --restart unless-stopped \\\n  -e REGISTRY_STORAGE_MAINTENANCE_READONLY='{\"enabled\":true}' registry:2\nsleep 2\n"
     "docker pull -q localhost:5000/shop:5.0.0 && docker tag localhost:5000/shop:5.0.0 localhost:5000/shop:try && docker push localhost:5000/shop:try    # 거부된다\n"
     "mkdir -p /srv/backup\ndocker run --rm -v regdata:/data:ro -v /srv/backup:/backup alpine:3.20 tar -cf /backup/registry.tar -C /data .\ntar -tf /srv/backup/registry.tar | head\n\n"
     "# 백업이 끝나면 읽기 전용 설정을 빼고 다시 띄운다. 그동안 CI 의 push 는 실패하니 작업 시간을 알린다\n"
     "# 볼륨을 쓰는 중에 파일을 복사하면 한 이미지의 일부만 담길 수 있다. 멈추거나 읽기 전용으로 돌린 뒤 복사한다",
     S6,
     [chk('reg 가 같은 볼륨으로 돌고 pull 은 되지만 push 는 거부된다',
          '[ "$(docker inspect -f "{{.State.Running}} {{range .Mounts}}{{.Name}}{{end}}" reg 2>/dev/null)" = "true regdata" ] && docker inspect -f "{{range .Config.Env}}{{println .}}{{end}}" reg | grep "^REGISTRY_STORAGE_MAINTENANCE_READONLY=" | tr -d " " | grep -q "\\"enabled\\":true" && [ "' + DIG(5000, 'shop', '5.0.0') + '" = "$(cat /var/tmp/.lab_shop)" ] && '
          'docker image inspect alpine:3.20 >/dev/null && docker tag alpine:3.20 localhost:5000/probe:x && ! timeout 10 docker push -q localhost:5000/probe:x >/dev/null 2>&1; r=$?; docker rmi localhost:5000/probe:x >/dev/null 2>&1; exit $r'),
      chk('백업 tar 에 레지스트리 저장소가 담겼다',
          'tar -tf /srv/backup/registry.tar 2>/dev/null | grep -q "docker/registry/v2/repositories/shop/" && tar -tf /srv/backup/registry.tar 2>/dev/null | grep -q "docker/registry/v2/repositories/pay/" && tar -tf /srv/backup/registry.tar | grep -q "docker/registry/v2/blobs/sha256/"')])

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    3: EX + '''# 기록과 지금 digest 를 나란히 본다
cat /srv/ci/release-digests.txt
for t in 3.0.0 3.0.1 3.1.0 3.1.1 3.2.0; do
  echo "$t $(docker buildx imagetools inspect localhost:5000/shop:$t --format '{{.Manifest.Digest}}')"
done

# 값이 다른 태그를 적는다
cat > /tmp/overwritten.txt <<'EOF'
3.0.0
3.0.1
EOF

# 태그는 움직이는 이름표라 같은 이름에 다른 이미지를 올릴 수 있다. 배포는 digest 로 고정하고(1041), Harbor 등은 릴리스 태그를 '변경 불가' 로 막는다''',
    4: '''docker pull localhost:5000/api:1.4.3
for x in 1.4 1 latest; do
  docker tag localhost:5000/api:1.4.3 localhost:5000/api:$x
  docker push localhost:5000/api:$x
done

# 1.4, 1, latest 의 digest 가 1.4.3 과 같고, 1.3 과 1.4.2 는 다르면 된다
for x in 1.3 1.4.2 1.4.3 1.4 1 latest; do
  echo "$x $(docker buildx imagetools inspect localhost:5000/api:$x --format '{{.Manifest.Digest}}')"
done

# 고정 태그(1.4.3)는 한 번 올리면 바꾸지 않고, 이동 태그(1.4·1·latest)는 릴리스마다 옮긴다
# 운영 배포에는 이동 태그 대신 고정 태그나 digest 를 쓴다. latest 는 언제 무엇을 가리킬지 모른다''',
    5: EX + '''# registry.old.example:5000 아래의 auth 값을 푼다. 콜론 앞이 사용자, 뒤가 비밀번호다
cat /root/.docker/config.json
echo 'ZGVwbG95LWJvdDo0Zjk4NWU2NGRhOTE=' | base64 -d; echo

echo deploy-bot > /tmp/olduser.txt

docker logout registry.old.example:5000
cat /root/.docker/config.json

# config.json 을 읽을 수 있는 사람은 비밀번호도 읽는다. CI 러너에서는 credential helper(credsStore)를 쓰거나, 작업이 끝나면 docker logout 한다
# 사람 계정 대신 권한을 좁힌 로봇 계정(Harbor robot account)과 짧은 토큰을 쓴다'''
})

# 뼈대에서 핵심 줄만 채우기 (skel_sol.py)
from skel_sol import skel
skel(b, {
    2: dict(file='/srv/ci/ci.sh', runs=['sh /srv/ci/ci.sh $(cat /srv/ci/good-commit.txt); echo "rc=$?"', 'sh /srv/ci/ci.sh $(cat /srv/ci/bad-commit.txt); echo "rc=$?"', 'wget -qO- http://localhost:5000/v2/app/tags/list'], desc=[('CI 스크립트 `/srv/ci/ci.sh` 를 쓰세요.', 'CI 스크립트 `/srv/ci/ci.sh` 를 마저 채우세요.')], code=r'''
#!/bin/sh
# 사용: ci.sh 커밋  ->  그 커밋을 빌드해 테스트하고, 통과했을 때만 올린다
set -e                               # 한 명령이라도 실패하면 그 자리에서 실패로 끝난다
c=$1
img=localhost:5000/app:$c

# 그 커밋의 파일을 임시 폴더에 꺼낸다
w=$(mktemp -d)
git -C /srv/app archive "$c" | tar -x -C "$w"

#[ "$w" 폴더를 빌드해 "$img" 라는 이름을 붙인다
#> 커밋 해시를 태그로 쓰면 어느 소스로 만든 이미지인지 바로 알 수 있다
docker build -t "$img" "$w"
#]
rm -rf "$w"

#[ 그 이미지로 컨테이너를 띄워 sh /app/test.sh 를 돌린다 (끝나면 컨테이너가 지워지게)
#> docker run 은 안에서 돈 명령의 종료 코드로 끝난다. 테스트가 실패하면 set -e 가 여기서 끝내므로 아래로 가지 않는다
docker run --rm "$img" sh /app/test.sh
#]

#[ 이미지를 레지스트리에 올린다
#> 테스트 뒤에 두어야 통과한 이미지만 레지스트리에 남는다
docker push "$img"
#]
'''),
})

if __name__ == '__main__':
    preview(b)
