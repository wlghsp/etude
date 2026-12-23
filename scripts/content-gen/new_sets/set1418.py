import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1418: 도커 단원 33(이미지와 Dockerfile) 실습 — 단원 퀴즈 183·247(이미지 관리: untag·삭제, 필터, prune, system df 1·2) 뒤에 둔다(display_order 143).
# 근거: 2026-12-22 공개 분야 실습 빈틈 채우기. 번호 1417·1418 은 도커 단원 33 배정(1417 은 Dockerfile 고치기, 이 세트는 이미 만든 이미지 다루기).
# 샌드박스 docker(dind, docker 29.x, containerd 스냅샷 저장소, BuildKit). 빌드는 모두 dind 안에서 alpine:3.19 로 작게 한다.
# 비교한 세트(도커 분야 문제 제목 1579개 전부 grep, 단원 33 은 본문까지): 183·247(태그·rmi·필터·prune·system df), 218·257(images 필터·tag), 352(prune 종류별),
#   520(볼륨 사용량·정리), 1146:4(다시 빌드한 뒤 옛 이미지로 도는 컨테이너 — /VERSION 으로 가림), 1124:2(캐시 마운트 만들기), 744:8(라벨로 임시 이미지 정리),
#   231·252·160(docker diff: 컨테이너와 그 이미지 비교), 1055(이미지끼리 공유 레이어), 532·1140(컨테이너 설정 읽기).
#   겹치지 않게 고른 것:
#   1) 커밋 해시 태그만 있는 이미지 중 버전 라벨로 직전 릴리스를 찾아 latest 를 되돌리고 깨진 이미지에 이름 남기기(롤백). 1146:4 는 컨테이너 쪽, 744:8 은 정리.
#   2) 두 버전 이미지 사이에 바뀐·생긴·사라진 파일 찾기 — docker diff 는 컨테이너와 그 이미지만 비교한다. 크기가 같은 변경을 넣어 ls 비교를 막는다.
#   3) 옛 프로젝트의 캐시 마운트만 builder prune 으로 지우기 — 도커 분야에 builder prune·buildx du 문제가 없다(352 는 컨테이너·이미지·볼륨·네트워크 prune).
#   4) 버전 태그를 숫자 순서로 정렬해 최신 셋만 남기기(1.10 > 1.9, 실행 중 컨테이너가 쓰는 태그는 남김).
#   5) 이미지 기본 환경 변수를 다른 값으로 바꿔 띄운 컨테이너 찾기(같은 값·새 변수는 아님, 옛 이미지 기준) — 컨테이너 설정과 그 이미지 설정 비교.
# 정답 값은 실행마다 무작위이고 기대값은 /var/tmp/.lab1418/ 에 둔다(학습자가 root 라 읽을 수 있지만 위협 모델 안이다).
# 관찰(dind docker 29.10, containerd 저장소): 같은 태그로 다시 빌드하면 옛 이미지는 <none> 으로 남지 않고 사라졌다. 그래서 1) 은 커밋 해시 태그를 함께 단다.
#   4) 의 해설: 실행 중 컨테이너가 쓰는 이미지를 rmi 하면 -f 없이는 conflict 로 거절되고, -f 를 주면 Untagged 만 되고 이미지는 <untagged> 로 남아 컨테이너가 계속 쓴다(2026-12-22 dind 에서 확인).

def put(path, text):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"

PRE = ("docker rm -f -v $(docker ps -aq) >/dev/null 2>&1; "
       "docker images --format '{{.Repository}}:{{.Tag}}' | grep -v '^alpine:3.19$' | xargs -r docker rmi -f >/dev/null 2>&1; "
       "rm -rf /tmp/work /var/tmp/.lab1418 /tmp/*.txt /tmp/*.sum /tmp/*.env; mkdir -p /tmp/work /var/tmp/.lab1418; "
       "docker image inspect alpine:3.19 >/dev/null 2>&1 || docker pull -q alpine:3.19 >/dev/null 2>&1; true\n")

def setup(body):
    return PRE + put('/var/tmp/.lab1418/s.sh', 'set -e\numask 022\ncd /tmp/work\n' + body) + ' && sh /var/tmp/.lab1418/s.sh; rc=$?; rm -f /var/tmp/.lab1418/s.sh; exit $rc'

H = '/var/tmp/.lab1418'
LAYERS = "{{range .RootFS.Layers}}{{println .}}{{end}}"

# 1: 커밋 해시 태그 이미지 중 직전 릴리스로 latest 되돌리기
S1 = setup(r'''m=$(( 3 + RANDOM % 6 )); p=$(( RANDOM % 4 ))
vs="2.$((m-1)).$((RANDOM % 3)) 2.$m.$p 2.$m.$((p+1)) 2.$((m+1)).0"
mkdir -p q1 && cd q1; : > /var/tmp/.lab1418/q1.tags; last=""
for v in $vs; do
  sha=$(tr -dc 0-9a-f </dev/urandom | head -c 7)
  printf 'FROM alpine:3.19\nLABEL org.opencontainers.image.version=%s org.opencontainers.image.revision=%s\nRUN echo %s > /VERSION\nCMD ["cat", "/VERSION"]\n' $v $sha $v > Dockerfile
  docker build -q -t shop:$sha . >/dev/null
  echo "$sha $(docker image inspect -f '{{.Id}}' shop:$sha)" >> /var/tmp/.lab1418/q1.tags
  prev=$last; last=$sha
done
docker tag shop:$last shop:latest
cd /tmp/work; rm -rf q1
docker image inspect -f '{{.Id}}' shop:$prev > /var/tmp/.lab1418/q1.prev
docker image inspect -f '{{.Id}}' shop:$last > /var/tmp/.lab1418/q1.broken
set -- $vs; echo "$3" > /var/tmp/.lab1418/q1.pv; echo "$4" > /var/tmp/.lab1418/q1.bv
''')

# 2: 두 버전 이미지의 바뀐 파일
S2 = setup(r'''mkdir -p q2/conf && cd q2
for i in $(seq -w 1 16); do printf 'name=svc%s\nworkers=%d\nport=%d\n' $i $(( 1 + RANDOM % 8 )) $(( 7000 + RANDOM % 900 )) > conf/svc-$i.conf; done
printf 'FROM alpine:3.19\nCOPY conf /etc/app\n' > Dockerfile
docker build -q -t cfg:v1 . >/dev/null
set -- $(ls conf | shuf | head -3)
for f in $1 $2; do w=$(sed -n 's/^workers=//p' conf/$f); sed -i "s/^workers=$w\$/workers=$((w+1))/" conf/$f; done
rm conf/$3
n=$(printf 'cache.conf\nfeature-flags.conf\nratelimit.conf\n' | shuf | head -1); echo 'enabled=true' > conf/$n
docker build -q -t cfg:v2 . >/dev/null
cd /tmp/work; rm -rf q2
printf '/etc/app/%s\n' $1 $2 $3 $n | sort > /var/tmp/.lab1418/q2
''')

# 3: 옛 프로젝트의 캐시 마운트만 지우기
S3 = setup(r'''docker builder prune -af >/dev/null 2>&1 || true
mkdir -p q3/legacy q3/shop
printf 'FROM alpine:3.19\nRUN --mount=type=cache,target=/root/.npm,id=npm-legacy head -c %d /dev/urandom > /root/.npm/pkgs.tgz && echo legacy > /app.txt\n' $(( 6000000 + RANDOM * 60 )) > q3/legacy/Dockerfile
printf 'FROM alpine:3.19\nRUN --mount=type=cache,target=/root/.npm,id=npm-shop head -c %d /dev/urandom > /root/.npm/pkgs.tgz && echo shop > /app.txt\nRUN echo built > /done\n' $(( 2000000 + RANDOM * 20 )) > q3/shop/Dockerfile
docker build -q -t legacy-web q3/legacy >/dev/null
docker build -q -t shop-web q3/shop >/dev/null
docker buildx du --verbose | awk '/^ID:/{i=$2} /npm-shop"/{print i}' > /var/tmp/.lab1418/q3.shop
docker buildx du --verbose | grep -c '^Type:[[:space:]]*regular' > /var/tmp/.lab1418/q3.reg
[ -s /var/tmp/.lab1418/q3.shop ] && docker buildx du --verbose | grep -q 'npm-legacy"'
''')

# 4: 오래된 버전 태그 정리
S4 = setup(r'''vs=$(printf '1.2.0\n1.8.3\n1.9.0\n1.9.2\n1.9.12\n1.10.0\n1.10.1\n1.11.0\n' | shuf | head -7)
mkdir -p q4 && cd q4
for v in $vs; do printf 'FROM alpine:3.19\nLABEL app=api version=%s\nCMD ["sleep", "3600"]\n' $v > Dockerfile; docker build -q -t api:$v . >/dev/null; done
for v in 1.0 1.1; do printf 'FROM alpine:3.19\nLABEL app=worker version=%s\n' $v > Dockerfile; docker build -q -t worker:$v . >/dev/null; done
cd /tmp/work; rm -rf q4
top=$(echo "$vs" | sort -V | tail -3); old=$(echo "$vs" | sort -V | head -4)
use=$(echo "$old" | shuf | head -1)
docker tag api:$(echo "$top" | tail -1) api:latest
docker run -d --name api-legacy api:$use >/dev/null
{ echo "$top"; echo $use; echo latest; } | sort > /var/tmp/.lab1418/q4.keep
for v in $old; do [ $v = $use ] || docker image inspect -f '{{.Id}}' api:$v; done > /var/tmp/.lab1418/q4.gone
docker inspect -f '{{.Id}}' api-legacy > /var/tmp/.lab1418/q4.ctr
for v in 1.0 1.1; do docker image inspect -f '{{.Id}}' worker:$v; done > /var/tmp/.lab1418/q4.worker
''')

# 5: 이미지 기본 환경 변수를 바꿔 띄운 컨테이너
S5 = setup(r'''mkdir -p q5 && cd q5
printf 'FROM alpine:3.19\nENV LOG_LEVEL=warn WORKERS=2 QUEUE=default\nCMD ["sleep", "3600"]\n' > Dockerfile; docker build -q -t queue-worker:1 . >/dev/null
printf 'FROM alpine:3.19\nENV LOG_LEVEL=info WORKERS=4 QUEUE=default\nCMD ["sleep", "3600"]\n' > Dockerfile; docker build -q -t queue-worker:2 . >/dev/null
cd /tmp/work; rm -rf q5; : > /var/tmp/.lab1418/q5
lv=$(printf 'debug\nerror\n' | shuf | head -1); qv=$(printf 'billing\nmail\n' | shuf | head -1)
i=0
for k in $(printf 'none\nsame\nnewvar\novr_log\novr_queue\nold_none\nold_ovr\n' | shuf); do
  i=$((i+1)); n=w$i
  case $k in
    none) docker run -d --name $n queue-worker:2 >/dev/null;;
    same) docker run -d --name $n -e WORKERS=4 queue-worker:2 >/dev/null;;
    newvar) docker run -d --name $n -e TRACE_ID_HEADER=x-trace queue-worker:2 >/dev/null;;
    ovr_log) docker run -d --name $n -e LOG_LEVEL=$lv queue-worker:2 >/dev/null; echo $n >> /var/tmp/.lab1418/q5;;
    ovr_queue) docker run -d --name $n -e QUEUE=$qv queue-worker:2 >/dev/null; echo $n >> /var/tmp/.lab1418/q5;;
    old_none) docker run -d --name $n queue-worker:1 >/dev/null;;
    old_ovr) docker run -d --name $n -e LOG_LEVEL=info queue-worker:1 >/dev/null; echo $n >> /var/tmp/.lab1418/q5;;
  esac
done
sort -o /var/tmp/.lab1418/q5 /var/tmp/.lab1418/q5
''')

b = SetBuilder(1418, '이미지와 Dockerfile 손연습 10: latest 를 직전 릴리스로 되돌리기, 두 버전 이미지의 바뀐 파일, 옛 프로젝트 빌드 캐시만 지우기, 오래된 버전 태그 정리, 이미지 기본값을 바꿔 띄운 컨테이너',
               '이미 만들어 둔 이미지를 운영에서 다룹니다. 커밋 해시 태그만 달린 이미지들에서 버전 라벨로 직전 릴리스를 찾아 latest 를 되돌리고, '
               '두 버전 이미지 사이에 바뀐 설정 파일을 찾고, 빌드 서버에 남은 옛 프로젝트의 캐시 마운트만 지우고, 버전 태그를 숫자 순서로 정렬해 최신 몇 개만 남기고, '
               '이미지에 정해 둔 환경 변수를 다른 값으로 바꿔 띄운 컨테이너를 골라냅니다.',
               'docker', '도커', 33, 143, '🧰',
               [{"title": "docker image tag", "url": "https://docs.docker.com/reference/cli/docker/image/tag/"},
                {"title": "docker image ls --filter (label)", "url": "https://docs.docker.com/reference/cli/docker/image/ls/#filter"},
                {"title": "docker builder prune", "url": "https://docs.docker.com/reference/cli/docker/builder/prune/"},
                {"title": "docker buildx du", "url": "https://docs.docker.com/reference/cli/docker/buildx/du/"},
                {"title": "OCI image annotations (version·revision)", "url": "https://github.com/opencontainers/image-spec/blob/main/annotations.md"}], 1418)
b.use_case = '배포한 이미지가 깨졌을 때 직전 버전으로 되돌리고, 버전 사이 차이를 확인하고, 빌드 서버의 태그와 캐시를 골라서 정리할 때 바로 쓸 수 있어요.'

# 1
b.nt('latest 를 직전 릴리스 이미지로 되돌리기',
     'CI 는 `shop` 이미지를 빌드할 때마다 **커밋 해시**로 태그를 달고(`shop:3f9a1c2` 같은 모양), 가장 최근 빌드에 `shop:latest` 를 붙입니다. '
     '각 이미지에는 버전 라벨 `org.opencontainers.image.version` 이 있습니다. 방금 나간 latest 에 오류가 있어 되돌려야 합니다.\n\n'
     '1. `shop:latest` 가 **직전 릴리스**(지금 latest 바로 앞 버전) 이미지를 가리키게 하세요. 버전은 `docker image inspect` 나 라벨로 확인합니다.\n'
     '2. 지금의(깨진) latest 이미지에는 분석용으로 `shop:broken` 이름을 붙여 두세요.\n\n'
     '커밋 해시 태그는 하나도 지우지 마세요. 이미지를 새로 빌드하지 마세요(소스가 없습니다).',
     '태그는 이미지에 붙인 이름표라 `docker tag 원본 새이름` 으로 옮겨 붙일 수 있습니다. 버전별 이미지는 `docker images --filter label=키=값` 으로 고르거나, '
     '태그마다 `docker image inspect -f \'{{index .Config.Labels "키"}}\' 이미지` 로 버전을 찍어 봅니다. 옮기기 **전에** 지금 latest 에 다른 이름을 먼저 붙여 두세요.',
     "for t in $(docker images shop --format '{{.Tag}}'); do echo \"$t $(docker image inspect -f '{{index .Config.Labels \"org.opencontainers.image.version\"}}' shop:$t)\"; done\n"
     "docker tag shop:latest shop:broken\n"
     "prev=$(for t in $(docker images shop --format '{{.Tag}}'); do docker image inspect -f '{{index .Config.Labels \"org.opencontainers.image.version\"}}' shop:$t; done | sort -uV | tail -2 | head -1)\n"
     "echo $prev\n"
     "docker tag $(docker images -q --filter label=org.opencontainers.image.version=$prev shop | head -1) shop:latest\n"
     "docker run --rm shop:latest; docker run --rm shop:broken\n\n"
     "# latest 는 '가장 최신' 이라는 약속이 없는 그냥 이름이다. 운영 배포는 커밋 해시나 버전 태그(또는 digest)로 고정하면 되돌리기도 그 태그를 다시 쓰는 것으로 끝난다",
     S1,
     [chk('latest 가 직전 릴리스 이미지를 가리킨다', f'[ "$(docker image inspect -f "{{{{.Id}}}}" shop:latest 2>/dev/null)" = "$(cat {H}/q1.prev)" ]'),
      chk('깨진 이미지에 shop:broken 이름이 붙어 있다', f'[ "$(docker image inspect -f "{{{{.Id}}}}" shop:broken 2>/dev/null)" = "$(cat {H}/q1.broken)" ]'),
      chk('커밋 해시 태그가 모두 그대로다', f'while read t id; do [ "$(docker image inspect -f "{{{{.Id}}}}" shop:$t 2>/dev/null)" = "$id" ] || exit 1; done < {H}/q1.tags')])

# 2
b.nt('두 버전 이미지 사이에 바뀐 설정 파일 찾기',
     '`cfg:v1` 과 `cfg:v2` 는 설정 파일을 `/etc/app` 에 담은 이미지입니다. v2 를 배포하기 전에 무엇이 달라졌는지 확인하려 합니다.\n\n'
     '두 이미지의 `/etc/app` 에서 **내용이 다르거나 한쪽에만 있는** 파일의 전체 경로(`/etc/app/이름`)를 한 줄에 하나씩 `/tmp/changed.txt` 에 쓰세요. '
     '내용은 바뀌었지만 크기가 같은 파일도 있습니다.',
     '컨테이너 하나를 그 이미지와 비교하는 `docker diff` 로는 두 이미지를 비교할 수 없습니다. 이미지마다 `docker run --rm` 으로 파일 목록과 체크섬(`md5sum`)을 뽑아 두 결과를 비교하세요(`sort`, `uniq -u` 나 `diff`).',
     "docker run --rm cfg:v1 sh -c 'cd /etc/app && md5sum *' > /tmp/v1.sum\n"
     "docker run --rm cfg:v2 sh -c 'cd /etc/app && md5sum *' > /tmp/v2.sum\n"
     "diff /tmp/v1.sum /tmp/v2.sum\n"
     "cat /tmp/v1.sum /tmp/v2.sum | sort | uniq -u | awk '{print \"/etc/app/\" $2}' | sort -u > /tmp/changed.txt\ncat /tmp/changed.txt\n\n"
     "# 한쪽에만 있는 줄(uniq -u)은 바뀐 파일이면 두 줄, 생기거나 사라진 파일이면 한 줄이다. 크기(ls -l)만 보면 같은 크기의 변경을 놓친다",
     S2,
     [chk('/tmp/changed.txt 에 /etc/app 경로를 썼다', 'grep -q "^/etc/app/" /tmp/changed.txt'),
      chk('달라진 파일만, 빠짐없이 적었다', f'[ "$(sed \'s/[[:space:]]*$//\' /tmp/changed.txt | grep . | sort -u)" = "$(cat {H}/q2)" ]')])

# 3
b.nt('옛 프로젝트의 빌드 캐시 마운트만 지우기',
     '이 빌드 서버에서는 `legacy-web` 과 `shop-web` 두 이미지를 빌드했고, 둘 다 `RUN --mount=type=cache` 로 npm 캐시를 빌드 캐시에 남깁니다'
     '(캐시 id 는 각각 `npm-legacy`, `npm-shop`). `legacy-web` 프로젝트는 더 빌드하지 않습니다.\n\n'
     '빌드 캐시에서 **`npm-legacy` 캐시 마운트만** 지우세요. `npm-shop` 캐시 마운트와 레이어 캐시(regular)는 남겨 `shop-web` 다음 빌드가 빠르게 해야 하고, 이미지 두 개도 지우지 마세요.',
     '빌드 캐시 항목은 `docker buildx du --verbose` 로 봅니다(ID, Type, Description). 캐시 마운트의 Description 에는 `with id "..."` 가 붙습니다. '
     '빌드 캐시는 `docker builder prune` 으로 지우고(`docker builder prune -f` 는 확인 질문 없이), `docker builder prune --filter 조건` 으로 지울 범위를 좁힙니다. 종류(type)만으로 거르면 두 캐시 마운트가 함께 지워집니다.',
     "docker buildx du\ndocker buildx du --verbose | grep -E '^(ID|Type|Description):'\n"
     "id=$(docker buildx du --verbose | awk '/^ID:/{i=$2} /npm-legacy\"/{print i}')\necho $id\n"
     "docker builder prune -f --filter id=$id\n"
     "docker buildx du --verbose | grep -E '^(Type|Description):'\n\n"
     "# --filter type=exec.cachemount 는 캐시 마운트 전부를, -a 는 쓰는 중이 아닌 캐시 전부를 지운다. 캐시 마운트는 이미지 레이어와 공유되지 않는 항목이라 buildx du 의 크기만큼 그대로 자리를 차지한다",
     S3,
     [chk('npm-legacy 캐시 마운트가 없다', '! docker buildx du --verbose | grep -q \'npm-legacy"\''),
      chk('npm-shop 캐시 마운트가 그대로다', f'[ "$(docker buildx du --verbose | awk \'/^ID:/{{i=$2}} /npm-shop"/{{print i}}\')" = "$(cat {H}/q3.shop)" ]'),
      chk('레이어 캐시와 이미지 두 개가 남아 있다',
          f'[ $(docker buildx du --verbose | grep -c "^Type:[[:space:]]*regular") -ge $(cat {H}/q3.reg) ] && docker image inspect legacy-web shop-web >/dev/null 2>&1')])

# 4
b.nt('오래된 버전 태그 정리하고 최신 셋만 남기기',
     '빌드 서버에 `api` 이미지의 버전 태그(`api:1.9.2` 같은 모양)가 쌓였습니다. 정리 규칙은 이렇습니다.\n'
     '- 버전 번호로 **가장 최신 세 개**의 태그는 남긴다(`1.10.0` 은 `1.9.12` 보다 새 버전이다).\n'
     '- 실행 중인 `api-legacy` 컨테이너가 쓰는 태그는 남긴다(컨테이너는 그대로 두세요).\n'
     '- `api:latest` 는 남긴다. `worker` 이미지는 건드리지 않는다.\n'
     '- 나머지 `api` 버전 태그는 이미지째 지운다.',
     '`docker images api --format \'{{.Tag}}\'` 로 태그만 뽑고, 버전 번호 순서는 `sort -V` 로 정렬합니다(그냥 `sort` 는 글자 순서라 1.10 이 1.9 앞에 옵니다). '
     '컨테이너가 쓰는 이미지는 `docker ps --format \'{{.Image}}\'` 로 봅니다. 지울 때 `-f` 는 쓰지 마세요.',
     "docker images api --format '{{.Tag}}' | sort -V\ndocker ps --format '{{.Names}} {{.Image}}'\n"
     "keep=$( { docker images api --format '{{.Tag}}' | grep -v latest | sort -V | tail -3; docker ps --format '{{.Image}}' | grep '^api:' | cut -d: -f2; echo latest; } )\n"
     "for t in $(docker images api --format '{{.Tag}}'); do echo \"$keep\" | grep -qx \"$t\" || docker rmi api:$t; done\n"
     "docker images api\n\n"
     "# 실행 중인 컨테이너가 쓰는 이미지는 -f 없이 지우면 거절되니, 목록에서 빼지 않았어도 남는다. -f 를 쓰면 태그만 떨어져 나가 나중에 어떤 버전인지 알기 어렵다",
     S4,
     [chk('남은 api 태그가 규칙과 같다', f'[ "$(docker images api --format "{{{{.Tag}}}}" | sort)" = "$(cat {H}/q4.keep)" ]'),
      chk('지울 버전의 이미지가 남아 있지 않다', f'while read id; do docker image inspect $id >/dev/null 2>&1 && exit 1; done < {H}/q4.gone; true'),
      chk('api-legacy 컨테이너와 worker 이미지는 그대로다',
          f'[ "$(docker inspect -f "{{{{.Id}}}} {{{{.State.Running}}}}" api-legacy 2>/dev/null)" = "$(cat {H}/q4.ctr) true" ] && [ "$(docker image inspect -f "{{{{.Id}}}}" worker:1.0 worker:1.1 2>/dev/null)" = "$(cat {H}/q4.worker)" ]')])

# 5
b.nt('이미지 기본 환경 변수를 다른 값으로 바꿔 띄운 컨테이너 찾기',
     '작업 컨테이너 `w1` ~ `w7` 이 `queue-worker` 이미지(태그 `1` 이나 `2`)로 돌고 있습니다. 이미지에는 `LOG_LEVEL`, `WORKERS`, `QUEUE` 기본값이 ENV 로 정해져 있는데, '
     '몇몇 컨테이너는 `docker run -e` 로 값을 바꿔 띄웠습니다.\n\n'
     '**자기 이미지에 정해진 변수를 다른 값으로 바꿔** 띄운 컨테이너의 이름을 한 줄에 하나씩 `/tmp/overridden.txt` 에 쓰세요.\n'
     '- `-e` 로 이미지 기본값과 **같은 값**을 준 컨테이너는 바꾼 것이 아닙니다.\n'
     '- 이미지에 없는 **새 변수**만 더한 컨테이너도 바꾼 것이 아닙니다.\n'
     '- 태그 `1` 과 `2` 의 기본값은 서로 다릅니다. 컨테이너마다 **그 컨테이너가 쓰는 이미지**와 비교하세요.',
     '컨테이너의 최종 환경 변수는 `docker inspect -f \'{{range .Config.Env}}{{println .}}{{end}}\' 컨테이너`, 이미지의 기본값은 같은 서식으로 `docker image inspect` 에서 나옵니다. '
     '컨테이너가 쓰는 이미지는 `{{.Image}}` 로 압니다. 두 목록을 정렬해 `comm` 으로 비교하고, 컨테이너에만 있는 줄의 변수 이름이 이미지에도 있는지 보세요.',
     "for c in $(docker ps --format '{{.Names}}' | sort); do\n"
     "  img=$(docker inspect -f '{{.Image}}' $c)\n"
     "  docker image inspect -f '{{range .Config.Env}}{{println .}}{{end}}' $img | grep . | sort > /tmp/img.env\n"
     "  docker inspect -f '{{range .Config.Env}}{{println .}}{{end}}' $c | grep . | sort > /tmp/ctr.env\n"
     "  for kv in $(comm -13 /tmp/img.env /tmp/ctr.env); do grep -q \"^${kv%%=*}=\" /tmp/img.env && { echo $c; break; }; done\n"
     "done > /tmp/overridden.txt\ncat /tmp/overridden.txt\n\n"
     "# 컨테이너의 Config.Env 는 이미지 ENV 에 -e 를 덮어쓴 결과다. 그래서 '-e 를 썼는가' 가 아니라 '이미지 값과 다른가' 를 봐야 하고, 비교 기준은 그 컨테이너의 이미지다",
     S5,
     [chk('/tmp/overridden.txt 에 컨테이너 이름을 썼다', 'grep -q "^w[0-9]" /tmp/overridden.txt'),
      chk('기본값을 바꾼 컨테이너만, 빠짐없이 적었다', f'[ "$(sed \'s/[[:space:]]//g\' /tmp/overridden.txt | grep . | sort -u)" = "$(cat {H}/q5)" ]')])

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    3: '''# 캐시 마운트의 ID 와 설명을 본다. 설명 끝에 캐시 id 가 나온다
docker buildx du --verbose | grep -E '^(ID|Description):' | grep -B1 'with id'

''' + EX + '''# npm-legacy 가 적힌 설명 바로 위의 ID 만 지운다
docker builder prune -f --filter id=ptikk55z7rfutks78encyia8g
docker buildx du --verbose | grep 'with id'

# --filter type=exec.cachemount 는 캐시 마운트 전부를, -a 는 쓰는 중이 아닌 캐시 전부를 지운다. 캐시 마운트는 이미지 레이어와 공유되지 않는 항목이라 buildx du 의 크기만큼 그대로 자리를 차지한다''',
    4: '''# 버전 순으로 본다 (sort -V 는 1.10 을 1.9 보다 새 버전으로 센다). latest 를 뺀 목록에서 맨 아래 셋을 남긴다
docker images api --format '{{.Tag}}' | grep -v latest | sort -V

# 도는 컨테이너가 쓰는 태그도 남긴다
docker ps

''' + EX + '''# 나머지를 지운다
docker rmi api:1.2.0 api:1.8.3 api:1.9.0
docker images api

# 실행 중인 컨테이너가 쓰는 이미지는 -f 없이 지우면 거절된다. -f 를 쓰면 태그만 떨어져 나가 나중에 어떤 버전인지 알기 어렵다''',
})

if __name__ == '__main__':
    preview(b)
