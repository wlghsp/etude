import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1125: 미들웨어 단원 23(CI/CD·레지스트리) 실습 3 — 1109 뒤에 둔다. 실습 4개(퀴즈 없음).
# 근거: 2026-12-15 Jiho "작업 계속 진행하자"(코디네이터 전달, 실습 비율 3차 이어서). 단원 23 은 실습 27%.
# 비교한 세트: 528·529(레지스트리 이름·push·pull·login·htpasswd), 1041(커밋 태그·승격·digest 고정·운영 빌드 찾기·보존 목록),
#   1109(DR 복제는 단일 플랫폼 pull/tag/push·테스트 뒤 push·덮어쓰인 태그·이동 태그·로그인 정보·읽기 전용), 724(빌드 캐시 비밀 파일),
#   1124(로컬 캐시 마운트). 겹치지 않게: 플랫폼별 이미지를 다시 빌드하지 않고 멀티 아키텍처 인덱스로 묶기, arm64 가 빠진 태그 찾기,
#   한 플랫폼만 복사된 DR 이미지를 인덱스째 다시 복사하기(docker 29 의 containerd 저장소는 pull/tag/push 로도 인덱스를 지키지만 옛 저장소는 아니다), 새 CI 러너에서도 쓰는 레지스트리 빌드 캐시(--cache-to/--cache-from type=registry)를 다룬다.
# 샌드박스 docker(dind, docker 29.x, buildx 내장, curl 없음·wget 있음). 레지스트리는 컨테이너 안에서 registry:2 로 띄운다(5000 본 레지스트리, 5001 DR).
# arm64 이미지는 FROM scratch + COPY 만 써서 에뮬레이션 없이 만든다. 정답은 /tmp/work/.* (위협 모델 안).

def put(path, text):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"

PRE = ("docker rm -f -v $(docker ps -aq) >/dev/null 2>&1; rm -rf /tmp/work /tmp/chk; mkdir -p /tmp/work; "
       "for i in registry:2 alpine:3.19; do docker image inspect $i >/dev/null 2>&1 || docker pull -q $i >/dev/null 2>&1; done; true\n")

REGS = r'''docker run -d --name registry -p 5000:5000 registry:2 >/dev/null
docker run -d --name registry-dr -p 5001:5000 registry:2 >/dev/null
for i in $(seq 1 40); do wget -qO- localhost:5000/v2/ >/dev/null 2>&1 && wget -qO- localhost:5001/v2/ >/dev/null 2>&1 && break; sleep 0.25; done
# img 레포:태그 플랫폼 — FROM scratch 이미지를 한 플랫폼으로 만들어 단일 매니페스트로 push
img() { d=$(mktemp -d); echo "$1 $2" > $d/build.txt; printf 'FROM scratch\nCOPY build.txt /\n' > $d/Dockerfile
  docker buildx build -q --platform linux/$2 --provenance=false --sbom=false -t localhost:5000/$1 --push $d >/dev/null; rm -rf $d; }
idx() { t=$1; shift; docker buildx imagetools create -t localhost:5000/$t "$@" >/dev/null 2>&1; }
'''

def setup(body):
    return PRE + put('/tmp/work/.s.sh', 'set -e\ncd /tmp/work\n' + REGS + body) + ' && sh /tmp/work/.s.sh; rc=$?; rm -f /tmp/work/.s.sh; exit $rc'

def dig(ref):
    return f"docker buildx imagetools inspect {ref} 2>/dev/null | sed -n 's/^Digest: *//p' | head -1"

b = SetBuilder(1125, '레지스트리 운영 실습 3: 멀티 아키텍처 인덱스 묶기, arm64 가 빠진 태그 찾기, 인덱스째 DR 복사, 새 CI 러너도 쓰는 레지스트리 빌드 캐시',
               'x86 과 ARM 서버가 섞인 환경에서 레지스트리를 다룹니다. 플랫폼별로 올라온 이미지를 하나의 태그로 묶고, ARM 노드에서 받을 수 없는 태그를 찾고, '
               '다른 레지스트리로 모든 플랫폼을 그대로 복사하고, 매번 새로 뜨는 CI 러너가 레지스트리의 빌드 캐시를 쓰게 합니다.',
               'docker', '배포 파이프라인', 156, 0, '📦',
               [{"title": "docker buildx imagetools create", "url": "https://docs.docker.com/reference/cli/docker/buildx/imagetools/create/"},
                {"title": "Docker: Multi-platform images", "url": "https://docs.docker.com/build/building/multi-platform/"},
                {"title": "Docker: Registry cache", "url": "https://docs.docker.com/build/cache/backends/registry/"},
                {"title": "OCI Image Index Specification", "url": "https://github.com/opencontainers/image-spec/blob/main/image-index.md"}], 1125)
b.use_case = 'ARM 과 x86 서버에 같은 태그로 배포할 이미지를 관리하고, 레지스트리 사이 복사와 CI 빌드 캐시를 제대로 설정할 수 있어요.'

# 1 인덱스로 묶기
S1 = setup(r'''img pay:2.0-amd64 amd64
img pay:2.0-arm64 arm64
DA=$(docker buildx imagetools inspect localhost:5000/pay:2.0-amd64 | sed -n 's/^Digest: *//p')
DR=$(docker buildx imagetools inspect localhost:5000/pay:2.0-arm64 | sed -n 's/^Digest: *//p')
echo "$DA $DR" > /tmp/work/.d1''')

b.nt('플랫폼별 이미지를 다시 빌드하지 않고 한 태그로 묶기',
     'CI 가 x86 러너와 ARM 러너에서 따로 빌드해 `localhost:5000/pay:2.0-amd64`, `localhost:5000/pay:2.0-arm64` 두 태그로 올렸습니다. '
     '배포 파일은 `localhost:5000/pay:2.0` 하나만 쓰고, 노드가 자기 아키텍처에 맞는 이미지를 받아야 합니다.\n\n'
     '`localhost:5000/pay:2.0` 을 **두 플랫폼을 모두 가리키는 멀티 아키텍처 이미지**로 만드세요. 이미 올라온 이미지를 **다시 빌드하지 않고** 그대로 가리켜야 합니다.',
     '여러 이미지를 묶어 플랫폼 목록을 담은 것을 이미지 인덱스(매니페스트 리스트)라고 합니다. `docker buildx imagetools create -t 새태그 원본1 원본2` 는 '
     '레지스트리에 있는 이미지들을 내려받지 않고 인덱스만 만들어 올립니다. 결과는 `docker buildx imagetools inspect 태그` 로 봅니다.',
     "docker buildx imagetools inspect localhost:5000/pay:2.0-amd64\n"
     "docker buildx imagetools create -t localhost:5000/pay:2.0 localhost:5000/pay:2.0-amd64 localhost:5000/pay:2.0-arm64\n"
     "docker buildx imagetools inspect localhost:5000/pay:2.0\n\n"
     "# 인덱스의 각 항목은 원본 이미지의 digest 를 그대로 가리킨다. 노드의 containerd 는 인덱스에서 자기 플랫폼 항목을 골라 받는다\n"
     "# 'docker manifest create' + 'docker manifest push' 로도 묶을 수 있다(그때는 Docker 형식의 매니페스트 리스트가 된다)",
     S1,
     [chk('pay:2.0 이 amd64·arm64 두 플랫폼을 가진 인덱스다',
          'o=$(docker buildx imagetools inspect localhost:5000/pay:2.0 2>/dev/null) && echo "$o" | grep -Eq "^MediaType: .*(index|manifest.list)" && '
          '[ "$(echo "$o" | sed -n "s/^ *Platform: *//p" | sort | tr "\\n" " ")" = "linux/amd64 linux/arm64 " ]'),
      chk('다시 빌드하지 않고 원래 이미지를 그대로 가리킨다',
          'o=$(docker buildx imagetools inspect localhost:5000/pay:2.0 2>/dev/null) && for d in $(cat /tmp/work/.d1); do echo "$o" | grep -q "@$d" || exit 1; done')])

# 2 arm64 가 빠진 태그
S2 = setup(r'''img web:1.4-amd64 amd64; img web:1.4-arm64 arm64; idx web:1.4 localhost:5000/web:1.4-amd64 localhost:5000/web:1.4-arm64
img web:1.3 amd64
img api:3.2 amd64
img api:3.3-arm64 arm64; img api:3.3-amd64 amd64; idx api:3.3 localhost:5000/api:3.3-amd64 localhost:5000/api:3.3-arm64
img worker:0.9-amd64 amd64; idx worker:0.9 localhost:5000/worker:0.9-amd64
img edge:5.0 arm64
printf 'api:3.2\napi:3.3-amd64\nweb:1.3\nweb:1.4-amd64\nworker:0.9\nworker:0.9-amd64\n' > /tmp/work/.ans2''')

b.nt('ARM 노드에서 받을 수 없는 태그 찾기',
     'ARM 서버를 클러스터에 넣었더니 몇몇 배포가 `no matching manifest for linux/arm64` 로 이미지를 못 받습니다. '
     '`localhost:5000` 레지스트리의 **모든 레포지토리의 모든 태그** 가운데 **linux/arm64 로 받을 수 없는 것**을 찾아 '
     '`/tmp/work/no-arm64.txt` 에 `레포:태그` 로 한 줄에 하나씩, 정렬해서 쓰세요.',
     '레포 목록은 `wget -qO- localhost:5000/v2/_catalog`, 태그 목록은 `wget -qO- localhost:5000/v2/레포/tags/list` 입니다. '
     '태그는 인덱스(여러 플랫폼 목록)일 수도, 플랫폼 하나짜리 이미지일 수도 있습니다. `docker buildx imagetools inspect` 는 인덱스면 `Platform:` 줄을 보여 주고, '
     '단일 이미지면 `--format "{{json .Image}}"` 의 `architecture` 로 플랫폼을 알 수 있습니다. 인덱스에 arm64 항목이 없어도 받을 수 없습니다.',
     "cd /tmp/work\n: > no-arm64.txt\n"
     "for r in $(wget -qO- localhost:5000/v2/_catalog | tr -d '{}[]\"' | sed 's/repositories://' | tr ',' ' '); do\n"
     "  for t in $(wget -qO- localhost:5000/v2/$r/tags/list | sed 's/.*\"tags\":\\[//; s/\\].*//' | tr -d '\"' | tr ',' ' '); do\n"
     "    o=$(docker buildx imagetools inspect localhost:5000/$r:$t)\n"
     "    if echo \"$o\" | grep -Eq '^MediaType: .*(index|manifest.list)'; then echo \"$o\" | grep -q 'Platform: *linux/arm64' && continue\n"
     "    else docker buildx imagetools inspect --format '{{json .Image}}' localhost:5000/$r:$t | grep -q '\"architecture\": *\"arm64\"' && continue; fi\n"
     "    echo \"$r:$t\" >> no-arm64.txt\n  done\ndone\nsort -o no-arm64.txt no-arm64.txt\ncat no-arm64.txt\n\n"
     "# 'pay:2.0-amd64' 처럼 이름에 플랫폼이 붙은 태그는 원래 한 플랫폼용이다. 배포 파일이 어느 태그를 쓰는지까지 보면 실제로 고칠 곳이 좁혀진다\n"
     "# 플랫폼을 빼먹지 않으려면 CI 에서 docker buildx build --platform linux/amd64,linux/arm64 로 한 번에 만들거나, 묶은 뒤 이렇게 점검한다",
     S2,
     [chk('arm64 로 받을 수 없는 태그만 빠짐없이 적었다',
          '[ -f /tmp/work/no-arm64.txt ] && [ "$(sed "s/[[:space:]]*$//" /tmp/work/no-arm64.txt | grep -v "^$")" = "$(cat /tmp/work/.ans2)" ]')])

# 3 인덱스째 DR 복사
S3 = setup(r'''img shop:7.1-amd64 amd64; img shop:7.1-arm64 arm64; idx shop:7.1 localhost:5000/shop:7.1-amd64 localhost:5000/shop:7.1-arm64
A=$(docker buildx imagetools inspect localhost:5000/shop:7.1 | grep -B2 'Platform: *linux/amd64' | sed -n 's/.*@//p')
docker buildx imagetools create -t localhost:5001/shop:7.1 localhost:5000/shop:7.1@$A >/dev/null 2>&1
docker buildx imagetools inspect localhost:5000/shop:7.1 | sed -n 's/^Digest: *//p' > /tmp/work/.d3''')

b.nt('DR 레지스트리에 모든 플랫폼을 그대로 복사하기',
     '지난주 DR 레지스트리(`localhost:5001`)에 `shop:7.1` 을 옛 복사 스크립트로 옮겨 두었습니다. '
     '그런데 장애 훈련에서 DR 쪽 ARM 노드가 이 이미지를 받지 못했습니다.\n\n'
     '`localhost:5001/shop:7.1` 을 본 레지스트리의 `localhost:5000/shop:7.1` 과 **완전히 같은 이미지**(모든 플랫폼, 같은 digest)로 만드세요.',
     '두 레지스트리의 `docker buildx imagetools inspect` 결과(MediaType, Digest, Platform)를 비교해 보세요. 옛 도커(containerd 이미지 저장소를 쓰지 않는 것)의 `docker pull` 은 인덱스에서 '
     '**지금 장비의 플랫폼 하나만** 받아 오므로 tag·push 하면 그 하나만 올라갑니다. `docker buildx imagetools create -t 대상 원본` 은 원본 인덱스를 통째로(모든 플랫폼의 층까지) 복사합니다.',
     "docker buildx imagetools inspect localhost:5000/shop:7.1\ndocker buildx imagetools inspect localhost:5001/shop:7.1    # amd64 하나짜리 이미지, digest 도 다르다\n"
     "docker buildx imagetools create -t localhost:5001/shop:7.1 localhost:5000/shop:7.1\n"
     "docker buildx imagetools inspect localhost:5001/shop:7.1\n\n"
     "# digest 까지 같아야 배포 파일에 digest 로 고정한 이미지(1041)를 DR 에서도 그대로 받을 수 있다\n"
     "# skopeo copy --all, crane copy, regctl image copy 도 같은 일을 한다. 핵심은 '인덱스째, 모든 플랫폼' 이다",
     S3,
     [chk('DR 의 shop:7.1 이 본 레지스트리와 같은 digest 의 인덱스다',
          '[ "$(' + dig('localhost:5001/shop:7.1') + ')" = "$(cat /tmp/work/.d3)" ]'),
      chk('DR 에서 arm64 이미지를 받을 수 있다',
          'docker buildx imagetools inspect localhost:5001/shop:7.1 2>/dev/null | grep -q "Platform: *linux/arm64" && '
          'docker buildx imagetools inspect --format "{{json .Image}}" localhost:5001/shop:7.1 2>/dev/null | grep -q "\\"architecture\\": *\\"arm64\\""')])

# 4 레지스트리 빌드 캐시
S4 = setup(r'''mkdir -p ci/src && cd ci
echo 'v1' > src/app.txt
cat > Dockerfile <<'EOF'
FROM alpine:3.19
# 오래 걸리는 의존성 설치(흉내)
RUN echo "installing deps" && sleep 3 && echo ok > /deps.ok
COPY src/ /app/
CMD ["cat", "/app/app.txt"]
EOF
cat > build.sh <<'EOF'
#!/bin/sh
# CI 러너는 매번 새로 뜬다: 로컬 빌드 캐시가 없다
set -e
cd "$(dirname "$0")"
docker buildx prune -af >/dev/null 2>&1 || true
docker buildx build --progress=plain -t localhost:5000/ci-app:latest --push .
EOF
chmod +x build.sh
md5sum Dockerfile > /tmp/work/.md5_4''')

b.nt('매번 새로 뜨는 CI 러너도 빌드 캐시를 쓰게 하기',
     '`/tmp/work/ci/build.sh` 는 CI 가 부르는 빌드 스크립트입니다. 러너가 매번 새로 떠서 로컬 빌드 캐시가 없기 때문에(스크립트 첫머리의 `prune` 이 그 상황을 흉내 냅니다), '
     '`src/` 만 바뀌어도 오래 걸리는 의존성 설치 단계를 매번 다시 돕니다.\n\n'
     '`build.sh` 를 고쳐, 빌드 캐시를 **레지스트리**(`localhost:5000/ci-app:buildcache`)에 올리고 다음 빌드에서 가져다 쓰게 하세요. '
     '그러면 새 러너에서 `src/` 만 바뀐 빌드는 의존성 설치를 다시 하지 않아야 합니다. `Dockerfile` 과 첫머리의 `prune` 줄은 그대로 둡니다.',
     '`docker buildx build` 의 `--cache-to type=registry,ref=저장소:태그,mode=max` 는 빌드 캐시를 레지스트리에 이미지처럼 올리고, '
     '`--cache-from type=registry,ref=저장소:태그` 는 그 캐시를 가져다 씁니다. `mode=max` 는 마지막 단계뿐 아니라 중간 층까지 모두 올립니다. '
     '`--progress=plain` 출력에서 `#7 0.123 installing deps` 처럼 시간이 붙은 줄이 나오면 그 단계를 실제로 다시 돈 것입니다(단계 제목 줄에는 명령이 늘 보입니다).',
     "cd /tmp/work/ci\n"
     "sed -i 's#^docker buildx build --progress=plain -t#docker buildx build --progress=plain --cache-from type=registry,ref=localhost:5000/ci-app:buildcache --cache-to type=registry,ref=localhost:5000/ci-app:buildcache,mode=max -t#' build.sh\n"
     "cat build.sh\n./build.sh 2>&1 | grep -E '^#[0-9]+ [0-9.]+ installing deps'    # 처음에는 캐시가 없어 돈다\n"
     "echo v2 > src/app.txt\n./build.sh 2>&1 | grep -E '^#[0-9]+ [0-9.]+ installing deps' || echo '다시 돈 설치 없음: 레지스트리 캐시를 썼다'\n\n"
     "# 이미지 자체에 캐시 정보를 넣는 --cache-to type=inline 도 있지만 mode=min 만 되어 멀티 스테이지 중간 단계 캐시는 남지 않는다\n"
     "# 캐시 태그는 이미지 태그와 따로 두고(여기서는 buildcache), 브랜치별로 나누려면 ref 에 브랜치 이름을 넣는다",
     S4,
     [chk('새 러너에서 src 만 바뀌면 의존성 설치를 다시 하지 않는다',
          'cd /tmp/work/ci && md5sum -c /tmp/work/.md5_4 >/dev/null 2>&1 && grep -q "^docker buildx prune -af" build.sh && '
          './build.sh >/dev/null 2>&1 && echo "chk-$(od -An -N4 -tu4 /dev/urandom | tr -d " ")" > src/app.txt && o=$(./build.sh 2>&1) && '
          '! echo "$o" | grep -Eq "^#[0-9]+ [0-9.]+ installing deps" && [ "$(docker run --rm localhost:5000/ci-app:latest)" = "$(cat src/app.txt)" ]')])

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    2: EX + '''# 레포지토리마다 태그를 본다
wget -qO- localhost:5000/v2/_catalog
wget -qO- localhost:5000/v2/api/tags/list
wget -qO- localhost:5000/v2/edge/tags/list
wget -qO- localhost:5000/v2/web/tags/list
wget -qO- localhost:5000/v2/worker/tags/list

# 이미지마다 들어 있는 플랫폼을 찍는다. 여러 플랫폼이면 architecture 가 여러 줄 나온다
for i in api:3.2 api:3.3 api:3.3-amd64 api:3.3-arm64 edge:5.0 web:1.3 web:1.4 web:1.4-amd64 web:1.4-arm64 worker:0.9 worker:0.9-amd64; do
  echo "== $i"
  docker buildx imagetools inspect localhost:5000/$i --format '{{json .Image}}' | grep '"architecture"'
done

# arm64 가 나오지 않은 태그를 적는다
cat > /tmp/work/no-arm64.txt <<'EOF'
api:3.2
api:3.3-amd64
web:1.3
web:1.4-amd64
worker:0.9
worker:0.9-amd64
EOF

# 'pay:2.0-amd64' 처럼 이름에 플랫폼이 붙은 태그는 원래 한 플랫폼용이다. 배포 파일이 어느 태그를 쓰는지까지 보면 실제로 고칠 곳이 좁혀진다
# 플랫폼을 빼먹지 않으려면 CI 에서 docker buildx build --platform linux/amd64,linux/arm64 로 한 번에 만들거나, 묶은 뒤 이렇게 점검한다''',
    4: '''# --cache-from 은 빌드 전에 캐시를 가져올 곳, --cache-to 는 끝난 뒤 올릴 곳이다.
# mode=max 라야 마지막 단계뿐 아니라 중간 단계(의존성 설치)의 캐시도 올라간다
```edit /tmp/work/ci/build.sh
-docker buildx build --progress=plain -t localhost:5000/ci-app:latest --push .
+docker buildx build --progress=plain \\
+  --cache-from type=registry,ref=localhost:5000/ci-app:buildcache \\
+  --cache-to type=registry,ref=localhost:5000/ci-app:buildcache,mode=max \\
+  -t localhost:5000/ci-app:latest --push .
```

# 처음에는 캐시가 없어 설치를 하고, src 만 바꾼 두 번째 빌드에서는 그 단계에 CACHED 가 나온다
sh /tmp/work/ci/build.sh
echo v2 > /tmp/work/ci/src/app.txt
sh /tmp/work/ci/build.sh

# 이미지 자체에 캐시 정보를 넣는 --cache-to type=inline 도 있지만 mode=min 만 되어 멀티 스테이지 중간 단계 캐시는 남지 않는다
# 캐시 태그는 이미지 태그와 따로 두고(여기서는 buildcache), 브랜치별로 나누려면 ref 에 브랜치 이름을 넣는다'''
})

if __name__ == '__main__':
    preview(b)
