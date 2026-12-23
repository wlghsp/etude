import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1041: 미들웨어 단원 23(CI/CD·레지스트리) 실습 — 상황집 116 바로 뒤에 둔다.
# 근거: 2026-12-04 미들웨어 공개 준비(Jiho "미들웨어 보강부터 가시죠"). 단원 23 은 4세트 중 실습이 93·116 의 문제 6개뿐이라 실습 비율이 12% 였다.
#   번호 1040~1059 는 미들웨어 공개 준비용.
# 샌드박스 docker(dind): 진짜 docker build·push·pull 과 registry:2 로, CI 가 만든 이미지를 커밋 해시로 올리고, 다시 빌드하지 않고 승격하고,
#   배포 파일에 digest 를 고정하고, 지금 운영 이미지가 어느 빌드인지 찾고, 지울 태그 목록을 만든다. Jenkins·Harbor 는 없지만 레지스트리에서 일어나는 일은 같다.
#   dind 에는 curl·jq 가 없고 busybox wget 만 있다. 레지스트리 API 는 GET 만 쓴다(태그 지우기는 DELETE 가 필요해 목록 만들기까지만 한다).
#   docker:dind 29 는 이미지 인덱스(OCI index)로 push 하므로 digest 를 API 로 볼 때 Accept 헤더에 index 형식을 넣는다. docker inspect 의 RepoDigests 도 같은 값이다.
#   http 미러를 쓰면 dockerd 가 루프백 기본 insecure 를 빼는 문제는 sandbox-runtime.ts dindMirrorCmd 에서 고쳤다(2026-12-04, 같은 묶음).
# 비교한 세트: 528(사설 레지스트리 tag·push·pull·_catalog·tags/list), 529(레지스트리 오류), 64·82(CI/CD 퀴즈), 93·116(Jenkins·레지스트리 상황집),
#   Git 715·736(빌드 정보에 커밋 해시 새기기). 528 의 기본 push·목록 보기는 반복하지 않고 승격·digest 고정·빌드 추적·보존 정책만 다룬다.

def put(path, text):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"

ACCEPT = 'Accept: application/vnd.oci.image.index.v1+json, application/vnd.oci.image.manifest.v1+json, application/vnd.docker.distribution.manifest.list.v2+json, application/vnd.docker.distribution.manifest.v2+json'

# 공통(busybox sh): 컨테이너·파일 정리, 레지스트리 reg 를 localhost:5000 에 띄우고 앱 저장소를 만든다
COMMON = r'''set -e
docker rm -f $(docker ps -aq) >/dev/null 2>&1 || true
docker images --format '{{.Repository}}:{{.Tag}}' | grep '^localhost:5000/' | xargs -r docker rmi -f >/dev/null 2>&1 || true
rm -rf /srv/app /srv/deploy /tmp/*.txt /var/tmp/.lab_*; mkdir -p /srv/deploy
docker image inspect alpine:3.20 >/dev/null 2>&1 || docker pull -q alpine:3.20 >/dev/null
docker image inspect registry:2 >/dev/null 2>&1 || docker pull -q registry:2 >/dev/null
docker run -d --name reg -p 5000:5000 registry:2 >/dev/null
for i in $(seq 1 60); do wget -qO- -T 1 http://localhost:5000/v2/ >/dev/null 2>&1 && break; sleep 0.5; done
A='ACCEPT'
dig() { wget -S -q --header "$A" -O /dev/null "http://localhost:5000/v2/shop/manifests/$1" 2>&1 | tr -d '\r' | awk '/Docker-Content-Digest/ {print $2}'; }
mkapp() { mkdir -p /srv/app && cd /srv/app && git init -q && git config user.email ci@example.com && git config user.name ci
  printf 'FROM alpine:3.20\nCOPY version.txt /version.txt\nCMD ["cat", "/version.txt"]\n' > Dockerfile
  for v in 1 2 3; do echo "shop v$v" > version.txt; git add -A; git commit -q -m "v$v: 주문 화면 수정 $v"; done; cd /; }
# 빌드 번호 n 의 이미지를 만들어 b-n 태그로 올린다
build() { d=$(mktemp -d); printf 'FROM alpine:3.20\nLABEL build=%s\nRUN echo "shop build %s" > /version.txt\n' "$1" "$1" > "$d/Dockerfile"
  docker build -q -t "localhost:5000/shop:b-$1" "$d" >/dev/null; docker push -q "localhost:5000/shop:b-$1" >/dev/null; rm -rf "$d"; }
'''.replace('ACCEPT', ACCEPT)

def setup(body):
    return put('/var/tmp/.s.sh', COMMON + body) + ' && sh /var/tmp/.s.sh; rc=$?; rm -f /var/tmp/.s.sh; exit $rc'

DIG = lambda tag: f"$(wget -S -q --header '{ACCEPT}' -O /dev/null http://localhost:5000/v2/shop/manifests/{tag} 2>&1 | tr -d '\\r' | awk '/Docker-Content-Digest/ {{print $2}}')"
TAGS = "$(wget -qO- http://localhost:5000/v2/shop/tags/list)"

S1 = setup("mkapp\n")

# 2·3: v2 커밋에서 만든 이미지를 스테이징에서 검증했다. 그 뒤 v3 커밋이 들어왔다
STAGED = r'''mkapp; cd /srv/app; A=$(git rev-parse --short=7 HEAD~1); git checkout -q HEAD~1
docker build -q -t "localhost:5000/shop:$A" . >/dev/null; docker push -q "localhost:5000/shop:$A" >/dev/null; git checkout -q master 2>/dev/null || git checkout -q main
docker rmi -f "localhost:5000/shop:$A" >/dev/null; cd /
printf '스테이징 검증 완료 (QA 확인)\n이미지: localhost:5000/shop:%s\n' "$A" > /srv/deploy/release.txt
echo "$A" > /var/tmp/.lab_answer
'''
S2 = setup(STAGED)
S3 = setup(STAGED + r'''docker pull -q "localhost:5000/shop:$A" >/dev/null; docker tag "localhost:5000/shop:$A" localhost:5000/shop:prod; docker push -q localhost:5000/shop:prod >/dev/null
docker rmi -f "localhost:5000/shop:$A" localhost:5000/shop:prod >/dev/null
printf 'services:\n  shop:\n    image: localhost:5000/shop:prod\n    restart: always\n    ports:\n      - "8080:8080"\n' > /srv/deploy/compose.yml
''')

# 4: 빌드 101~106 중 하나가 prod 다
S4 = setup(r'''for n in 101 102 103 104 105 106; do build $n; done
P=$(( 101 + $(od -An -N1 -tu1 /dev/urandom) % 6 ))
docker tag "localhost:5000/shop:b-$P" localhost:5000/shop:prod; docker push -q localhost:5000/shop:prod >/dev/null
docker images --format '{{.Repository}}:{{.Tag}}' | grep '^localhost:5000/' | xargs -r docker rmi -f >/dev/null
echo "b-$P" > /var/tmp/.lab_answer
''')

# 5: 빌드 96~108. 최근 5개(104~108)와 prod 가 가리키는 빌드는 남기고 나머지를 지울 목록으로
S5 = setup(r'''for n in 96 97 98 99 100 101 102 103 104 105 106 107 108; do build $n; done
P=$(( 96 + $(od -An -N1 -tu1 /dev/urandom) % 7 ))
docker tag "localhost:5000/shop:b-$P" localhost:5000/shop:prod; docker push -q localhost:5000/shop:prod >/dev/null
docker images --format '{{.Repository}}:{{.Tag}}' | grep '^localhost:5000/' | xargs -r docker rmi -f >/dev/null
for n in 96 97 98 99 100 101 102 103; do [ $n = $P ] || echo "b-$n"; done > /var/tmp/.lab_answer
''')

b = SetBuilder(1041, '레지스트리에서 하는 배포 관리: 커밋 해시 태그, 다시 빌드하지 않는 승격, digest 고정, 운영 빌드 찾기, 지울 태그 고르기',
               'CI 가 만든 이미지가 레지스트리에서 어떻게 관리되는지 진짜 docker 와 레지스트리(registry:2)로 해 봅니다. 커밋 해시로 태그를 붙여 올리고, '
               '스테이징에서 검증한 이미지를 다시 빌드하지 않고 운영 태그로 올리고, 배포 파일에 digest 를 고정하고, 지금 운영 중인 이미지가 몇 번 빌드인지 찾고, '
               '보존 규칙에 따라 지울 태그 목록을 만듭니다. Jenkins·Harbor 를 쓰는 현장에서도 레지스트리에서 일어나는 일은 같습니다.',
               'docker', '배포 파이프라인', 156, 0, '🏷️',
               [{"title": "docker image tag", "url": "https://docs.docker.com/reference/cli/docker/image/tag/"},
                {"title": "docker image pull (digest 로 받기)", "url": "https://docs.docker.com/reference/cli/docker/image/pull/#pull-an-image-by-digest-immutable-identifier"},
                {"title": "Distribution 레지스트리 API", "url": "https://distribution.github.io/distribution/spec/api/"}], 1041)
b.use_case = '검증한 이미지를 운영에 올리거나 배포된 이미지가 어느 빌드인지 찾거나 레지스트리를 정리할 때, 태그와 digest 로 정확히 판단할 수 있어요.'

# 1
b.nt('빌드한 이미지에 커밋 해시 태그 붙여 올리기',
     '`/srv/app` 은 주문 서비스 저장소입니다(Dockerfile 포함). 레지스트리는 `localhost:5000` 에 떠 있습니다. CI 가 하듯 지금 커밋(HEAD)으로 이미지를 빌드해 '
     '`localhost:5000/shop:<HEAD 커밋 해시 앞 7자리>` 로 레지스트리에 올리세요. `latest` 처럼 계속 바뀌는 태그만 쓰면 어느 커밋이 배포됐는지 알 수 없기 때문입니다.',
     '커밋 해시의 앞부분은 `git rev-parse` 에 길이를 주는 옵션으로 얻습니다. 빌드할 때 태그를 바로 붙이고, 올라갔는지는 레지스트리의 태그 목록 주소(`/v2/shop/tags/list`)로 봅니다.',
     "cd /srv/app\nsha=$(git rev-parse --short=7 HEAD)\ndocker build -t localhost:5000/shop:$sha .\ndocker push localhost:5000/shop:$sha\nwget -qO- http://localhost:5000/v2/shop/tags/list\n\n"
     "# Jenkins 라면 GIT_COMMIT 환경변수로 같은 일을 한다. 태그에 커밋을 남겨 두면 장애 때 운영 이미지의 소스를 바로 찾을 수 있다",
     S1,
     [chk('HEAD 커밋 해시 7자리 태그가 레지스트리에 있다', f't=$(git -C /srv/app rev-parse --short=7 HEAD); echo "{TAGS}" | grep -q "\\"$t\\""'),
      chk('그 태그의 이미지가 지금 커밋의 내용이다', 't=$(git -C /srv/app rev-parse --short=7 HEAD); docker pull -q localhost:5000/shop:$t >/dev/null 2>&1 && [ "$(docker run --rm localhost:5000/shop:$t)" = "shop v3" ]')])

# 2
b.nt('검증한 이미지를 다시 빌드하지 않고 운영 태그로 올리기',
     '`/srv/deploy/release.txt` 에 스테이징에서 QA 가 검증을 끝낸 이미지가 적혀 있습니다. 그 사이 저장소에는 새 커밋이 하나 더 들어왔습니다.\n\n'
     '검증한 **바로 그 이미지**가 `localhost:5000/shop:prod` 가 되게 하세요. 레지스트리에서 두 태그의 digest 가 같아야 합니다.',
     '다시 빌드하면 같은 소스라도 다른 이미지가 됩니다(만든 시각 등이 들어갑니다). 레지스트리에 있는 이미지를 받아 이름표만 하나 더 붙여 올립니다.',
     "cat /srv/deploy/release.txt\nimg=$(awk '/이미지:/ {print $2}' /srv/deploy/release.txt)\ndocker pull $img\ndocker tag $img localhost:5000/shop:prod\ndocker push localhost:5000/shop:prod\n"
     "docker inspect --format '{{json .RepoDigests}}' localhost:5000/shop:prod\n\n"
     "# 승격(promotion)은 빌드가 아니라 이름표 옮기기다. HEAD 로 다시 빌드하면 검증하지 않은 새 커밋이 운영에 나가고, 같은 커밋이어도 digest 가 달라 검증한 것과 다른 이미지가 된다",
     S2,
     [chk('prod 태그가 있다', f'echo "{TAGS}" | grep -q "\\"prod\\""'),
      chk('prod 가 검증한 이미지와 같은 digest 다', f'a=$(cat /var/tmp/.lab_answer); d1="{DIG("prod")}"; d2="$(wget -S -q --header \'{ACCEPT}\' -O /dev/null http://localhost:5000/v2/shop/manifests/$a 2>&1 | tr -d \'\\r\' | awk \'/Docker-Content-Digest/ {{print $2}}\')"; [ -n "$d1" ] && [ "$d1" = "$d2" ]')])

# 3
b.nt('배포 파일에 digest 를 고정하기',
     '`/srv/deploy/compose.yml` 은 운영 서버의 배포 파일이고 이미지를 `localhost:5000/shop:prod` 태그로 가리킵니다. 태그는 누군가 다시 push 하면 다른 이미지를 가리키게 됩니다.\n\n'
     '`image:` 줄을 지금 `prod` 가 가리키는 이미지의 digest 로 고정하세요(`localhost:5000/shop@sha256:...` 형식). 다른 줄은 그대로 둡니다.',
     '이미지를 받은 뒤 `docker inspect` 의 RepoDigests 에 `이름@sha256:...` 이 그대로 나옵니다. 레지스트리 응답 헤더의 Docker-Content-Digest 도 같은 값입니다.',
     "docker pull localhost:5000/shop:prod\nref=$(docker inspect --format '{{index .RepoDigests 0}}' localhost:5000/shop:prod)\necho $ref\n"
     "sed -i \"s#image: localhost:5000/shop:prod#image: $ref#\" /srv/deploy/compose.yml\ncat /srv/deploy/compose.yml\n\n"
     "# digest 는 이미지 내용의 해시라 바뀌지 않는다. 고정해 두면 재시작·확장 때 늘 같은 이미지가 뜨고, 되돌릴 때도 이전 digest 로 정확히 돌아간다",
     S3,
     [chk('image 줄이 prod 의 digest 를 가리킨다', f'd="{DIG("prod")}"; [ -n "$d" ] && grep -qxE "    image: [\\"\']?localhost:5000/shop@$d[\\"\']?" /srv/deploy/compose.yml'),
      chk('다른 줄은 그대로다', 'grep -qx "    restart: always" /srv/deploy/compose.yml && grep -qx "  shop:" /srv/deploy/compose.yml && grep -qx \'      - "8080:8080"\' /srv/deploy/compose.yml && [ "$(grep -c . /srv/deploy/compose.yml)" = 6 ]'),
      chk('그 digest 로 이미지를 받을 수 있다', 'ref=$(awk \'/image:/ {print $2}\' /srv/deploy/compose.yml); docker pull -q "$ref" >/dev/null 2>&1')])

# 4
b.nt('지금 운영 중인 이미지가 몇 번 빌드인지 찾기',
     '레지스트리 `localhost:5000/shop` 에 빌드 번호 태그(`b-101` ~ `b-106`)와 `prod` 태그가 있습니다. 장애가 나서 지금 운영 이미지(`prod`)가 **몇 번 빌드**인지 알아야 합니다. '
     '그 빌드 태그(예: `b-101`)를 `/tmp/prod_build.txt` 에 쓰세요.',
     '태그 이름만으로는 알 수 없고, 같은 이미지인지는 digest 로 비교합니다. 태그 목록에서 하나씩 digest 를 보거나, 받아서 RepoDigests 를 비교합니다.',
     f"A='{ACCEPT}'\ndig() {{ wget -S -q --header \"$A\" -O /dev/null http://localhost:5000/v2/shop/manifests/$1 2>&1 | tr -d '\\r' | awk '/Docker-Content-Digest/ {{print $2}}'; }}\n"
     "p=$(dig prod)\nfor t in $(wget -qO- http://localhost:5000/v2/shop/tags/list | tr -d '{}[]\"' | tr ',:' '\\n\\n' | grep '^b-'); do [ \"$(dig $t)\" = \"$p\" ] && echo $t; done > /tmp/prod_build.txt\ncat /tmp/prod_build.txt\n\n"
     "# 운영 태그(prod·latest)는 옮겨 다니므로 장애 기록에는 빌드 번호나 digest 를 남긴다. Harbor 화면에서도 같은 digest 를 가진 태그가 한 줄에 묶여 보인다",
     S4,
     [chk('/tmp/prod_build.txt 에 빌드 태그 하나를 썼다', 'grep -qxE "b-[0-9]+" /tmp/prod_build.txt && [ "$(grep -c . /tmp/prod_build.txt)" = 1 ]'),
      chk('prod 와 같은 이미지인 빌드다', '[ "$(cat /tmp/prod_build.txt)" = "$(cat /var/tmp/.lab_answer)" ]')])

# 5
b.nt('보존 규칙대로 지울 태그 고르기',
     '레지스트리 디스크가 차서 오래된 빌드 태그(`b-96` ~ `b-108`)를 정리합니다. 팀 규칙은 이렇습니다.\n\n'
     '- 빌드 번호가 **가장 큰 5개**는 남긴다.\n- 지금 `prod` 와 **같은 이미지**인 빌드는 번호와 상관없이 남긴다(되돌릴 곳).\n- `prod` 태그 자체는 정리 대상이 아니다.\n\n'
     '지울 빌드 태그를 한 줄에 하나씩 `/tmp/delete.txt` 에 쓰세요. 실제로 지우지는 않습니다.',
     '태그를 글자 순으로 정렬하면 `b-100` 이 `b-96` 보다 앞에 옵니다. 숫자 부분으로 정렬하세요. prod 와 같은 이미지는 digest 로 찾습니다.',
     f"A='{ACCEPT}'\ndig() {{ wget -S -q --header \"$A\" -O /dev/null http://localhost:5000/v2/shop/manifests/$1 2>&1 | tr -d '\\r' | awk '/Docker-Content-Digest/ {{print $2}}'; }}\n"
     "tags=$(wget -qO- http://localhost:5000/v2/shop/tags/list | tr -d '{}[]\"' | tr ',:' '\\n\\n' | grep '^b-' | sort -t- -k2 -n)\n"
     "keep=$(echo \"$tags\" | tail -5)\np=$(dig prod)\n"
     "for t in $tags; do echo \"$keep\" | grep -qx $t && continue; [ \"$(dig $t)\" = \"$p\" ] && continue; echo $t; done > /tmp/delete.txt\ncat /tmp/delete.txt\n\n"
     "# Harbor 의 태그 보존 정책(최근 N개 유지)도 같은 생각이다. 운영·되돌리기에 쓰는 이미지를 지우면 롤백할 곳이 사라진다. 태그를 지운 뒤 레지스트리의 garbage collect 를 돌려야 실제 공간이 비워진다",
     S5,
     [chk('/tmp/delete.txt 를 썼다', '[ -s /tmp/delete.txt ]'),
      chk('지울 태그를 모두, 그것만 골랐다', '[ "$(grep . /tmp/delete.txt | sort | tr "\\n" " ")" = "$(sort /var/tmp/.lab_answer | tr "\\n" " ")" ]')])

b.choice('승격 때 다시 빌드하지 않는 이유',
         '스테이징에서 검증한 이미지를 운영에 낼 때, 같은 커밋을 운영용 파이프라인에서 다시 빌드하지 않고 이미 있는 이미지에 태그만 붙이는 가장 큰 이유는?',
         '다시 빌드한 이미지는 검증을 거쳤나요?',
         ['검증한 것과 똑같은 이미지가 운영에 나가게 하려고', '빌드 시간을 아끼려고', '레지스트리 용량을 아끼려고', '커밋 해시 태그를 쓸 수 없어서'], 0,
         '다시 빌드하면 베이스 이미지 갱신, 의존성 버전, 만든 시각 등으로 다른 이미지가 될 수 있습니다. 검증한 digest 그대로 운영 태그를 붙여야 "검증한 것이 나간다" 가 보장됩니다. 시간·용량 절약은 덤입니다.')

b.fill('digest 로 이미지 가리키기',
       '배포 파일에서 이미지를 바뀌지 않는 값으로 가리키려 합니다. 빈칸에 들어갈 기호를 고르세요.',
       '태그는 `:` 뒤에 씁니다. digest 는 다른 기호 뒤에 씁니다.',
       'image: localhost:5000/shop{0}sha256:9c1e...a7',
       ['@', ':', '/', '#'], [0],
       '`이름@sha256:...` 은 내용의 해시로 이미지를 가리킵니다. `이름:태그` 는 누가 다시 push 하면 다른 이미지가 됩니다. 쿠버네티스 매니페스트·compose 모두 같은 형식을 씁니다.')

b.order('커밋에서 운영 배포까지 이미지가 가는 순서',
        'CI/CD 파이프라인에서 이미지가 운영까지 가는 순서로 카드를 놓으세요.',
        '빌드는 한 번만 하고, 그 뒤로는 같은 이미지를 옮깁니다.',
        ['스테이징에 배포해 검증한다', '커밋 해시 태그로 빌드해 레지스트리에 올린다', '배포 파일에 그 digest 를 고정해 운영에 배포한다', '검증한 이미지에 prod 태그를 붙여 올린다'], [1, 0, 3, 2],
        '빌드는 커밋마다 한 번, 커밋 해시 태그로 올립니다. 스테이징에서 그 이미지를 검증하고, 같은 이미지에 운영 태그를 붙인 뒤, 배포 파일에는 digest 로 고정합니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    2: EX + '''# 검증이 끝난 이미지의 이름을 본다
cat /srv/deploy/release.txt

# 다시 빌드하지 않고 그 이미지를 받아 이름표만 하나 더 붙여 올린다
docker pull localhost:5000/shop:38c546a
docker tag localhost:5000/shop:38c546a localhost:5000/shop:prod
docker push localhost:5000/shop:prod

# 승격(promotion)은 빌드가 아니라 이름표 옮기기다. HEAD 로 다시 빌드하면 검증하지 않은 새 커밋이 운영에 나가고, 같은 커밋이어도 digest 가 달라 검증한 것과 다른 이미지가 된다''',
    3: EX + '''# digest 를 본다
docker buildx imagetools inspect localhost:5000/shop:prod

# 태그(:prod) 자리에 @digest 를 적는다
```edit /srv/deploy/compose.yml
   shop:
-    image: localhost:5000/shop:prod
+    image: localhost:5000/shop@sha256:3f4026d73ac5015e49dde345f7b61be2b02b28243ca4583fcba7df7ecc1a8f51
     restart: always
```

# digest 는 이미지 내용의 해시라 바뀌지 않는다. 고정해 두면 재시작·확장 때 늘 같은 이미지가 뜨고, 되돌릴 때도 이전 digest 로 정확히 돌아간다''',
    4: EX + '''# 태그마다 digest 를 찍는다. prod 와 digest 가 같은 b- 태그가 지금 운영 중인 빌드다
for t in prod b-101 b-102 b-103 b-104 b-105 b-106; do
  echo "$t $(docker buildx imagetools inspect localhost:5000/shop:$t --format '{{.Manifest.Digest}}')"
done

echo b-102 > /tmp/prod_build.txt

# 운영 태그(prod·latest)는 옮겨 다니므로 장애 기록에는 빌드 번호나 digest 를 남긴다. Harbor 화면에서도 같은 digest 를 가진 태그가 한 줄에 묶여 보인다''',
    5: EX + '''# prod 의 digest 와 빌드마다의 digest 를 찍어 prod 와 같은 빌드를 찾는다
echo "prod $(docker buildx imagetools inspect localhost:5000/shop:prod --format '{{.Manifest.Digest}}')"
for n in $(seq 96 108); do
  echo "b-$n $(docker buildx imagetools inspect localhost:5000/shop:b-$n --format '{{.Manifest.Digest}}')"
done

# 번호가 큰 다섯(b-104 ~ b-108)과 prod 와 같은 빌드를 뺀 나머지를 적는다
cat > /tmp/delete.txt <<'EOF'
b-96
b-97
b-98
b-99
b-101
b-102
b-103
EOF

# Harbor 의 태그 보존 정책(최근 N개 유지)도 같은 생각이다. 운영·되돌리기에 쓰는 이미지를 지우면 롤백할 곳이 사라진다. 태그를 지운 뒤 레지스트리의 garbage collect 를 돌려야 실제 공간이 비워진다'''
})

if __name__ == '__main__':
    preview(b)
