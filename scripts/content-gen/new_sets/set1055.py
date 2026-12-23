import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1055: 도커 단원 32(컨테이너 다루기) 실습 — 단원 마지막 퀴즈 252 바로 뒤에 둔다.
# 근거: 2026-12-05 실습 비율 보강. 도커 분야(공개) 실습 문항 비율 28.6%로 공개 분야 중 가장 낮고, 단원 32 는 10%(퀴즈 10세트, 실습 743·488 둘)다.
#   번호 1050~1059 는 2026-12-05 실습 비율 보강용.
# 샌드박스 docker(dind, docker 29.x, 저장소 드라이버 overlayfs=containerd 스냅샷): 터미널이 도커 호스트라 컨테이너 바깥(호스트)에서만 보이는 것을 다룬다.
# 비교한 세트(도커 실습 전부 훑음): 743(cp·logs 스트림·ps since·OOM·update·rm -v), 488(exec·rename·--volumes-from·--network container: 등), 478(수명주기·종료 신호),
#   231(logs·top·stats·cp·diff), 554(로그·이벤트·stats), 498(--log-opt), 343(헬스체크·재시작 정책), 352(prune·system df), 532(ENV 비밀·inspect·시크릿 파일),
#   553(history 로 큰 레이어·캐시 정리), 744(build-arg 비밀), 501(build secret), 337·8(save·load), 77(레이어 개념, linux).
#   겹치지 않게: 로그 파일이 호스트 디스크를 채울 때(LogPath·truncate), 셸 없는 컨테이너에 --pid 까지 공유한 디버그 컨테이너 붙이기,
#   save 한 tar 의 레이어를 열어 지운 비밀 찾기(포렌식), 이미지끼리 공유하는 레이어 세기, 재시작 반복을 지우지 않고 멈춰 원인 읽기만 다룬다.
# 이미지는 alpine:3.19 만 쓴다. 값은 실행마다 무작위이고 정답은 /tmp/work/.* 에 남긴다(학습자가 root 라 읽을 수 있지만 위협 모델 안이다).

def put(path, text):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"

PRE = ("docker rm -f -v $(docker ps -aq) >/dev/null 2>&1; docker rmi -f leaky base-a app-a app-b nosh >/dev/null 2>&1; rm -rf /tmp/work /tmp/leaky /tmp/*.txt /tmp/*.layers; mkdir -p /tmp/work; "
       "docker image inspect alpine:3.19 >/dev/null 2>&1 || docker pull -q alpine:3.19 >/dev/null 2>&1; true\n")

def setup(body):
    return PRE + put('/tmp/work/.s.sh', 'set -e\ncd /tmp/work\n' + body) + ' && sh /tmp/work/.s.sh; rc=$?; rm -f /tmp/work/.s.sh; exit $rc'

# 1: 세 컨테이너가 로그를 쓰는데 하나가 유난히 많이 쓴다
S1 = setup(r'''big=$(printf 'api\nworker\ncron\n' | shuf | head -1)
for n in api worker cron; do
  if [ $n = $big ]; then docker run -d --name $n alpine:3.19 sh -c 'p=$(head -c 300 /dev/zero | tr "\0" x); echo payload-start; i=0; while :; do echo "debug payload $i $p"; i=$((i+1)); sleep 0.05; done' >/dev/null
  else docker run -d --name $n alpine:3.19 sh -c 'while :; do echo "$(date +%s) ok"; sleep 1; done' >/dev/null; fi
done
echo $big > /tmp/work/.big
for n in api worker cron; do docker inspect -f '{{.Id}}' $n; done > /tmp/work/.ids
sleep 3
''')
# 2: 셸이 없는 이미지로 도는 app. 컨테이너 안 127.0.0.1:8080 에 TCP 로 접속하면 상태 한 줄을 돌려준다(alpine busybox 에는 httpd 가 없어 nc -e 로 흉내)
S2 = setup(r'''tok=$(tr -dc a-z0-9 </dev/urandom | head -c 10)
mkdir -p /tmp/work/nosh/www && echo "status=ok build=$tok" > /tmp/work/nosh/www/status
cat > /tmp/work/nosh/Dockerfile <<'EOF'
FROM alpine:3.19 AS src
FROM scratch
COPY --from=src /lib/ld-musl-x86_64.so.1 /lib/
COPY --from=src /bin/busybox /opt/app/bin/busybox
COPY www /www
ENTRYPOINT ["/opt/app/bin/busybox", "nc", "-lk", "-s", "127.0.0.1", "-p", "8080", "-e", "/opt/app/bin/busybox", "cat", "/www/status"]
EOF
[ "$(uname -m)" = aarch64 ] && sed -i 's#ld-musl-x86_64#ld-musl-aarch64#' /tmp/work/nosh/Dockerfile
docker build -q -t nosh /tmp/work/nosh >/dev/null
rm -rf /tmp/work/nosh
docker run -d --name app nosh >/dev/null
docker inspect -f '{{.Id}}' app > /tmp/work/.appid
echo "status=ok build=$tok" > /tmp/work/.status
''')
# 3: 빌드 중에 토큰을 받아 쓰고 다음 RUN 에서 지운 이미지
S3 = setup(r'''tok="ghp_$(tr -dc A-Za-z0-9 </dev/urandom | head -c 20)"; f=$(printf '.npmrc\n.netrc\n.git-credentials\n' | shuf | head -1)
mkdir -p /tmp/work/b && cd /tmp/work/b
echo "$tok" > token
printf 'FROM alpine:3.19\nCOPY token /root/%s\nRUN echo "의존성 받는 척" && ls /root\nRUN rm -f /root/%s\nCMD ["sh"]\n' "$f" "$f" > Dockerfile
docker build -q -t leaky . >/dev/null; cd /tmp/work; rm -rf /tmp/work/b
echo "$tok" > /tmp/work/.tok
''')
# 4: 같은 베이스에서 만든 이미지 둘
S4 = setup(r'''mkdir -p /tmp/work/a && cd /tmp/work/a
k=$(( 2 + RANDOM % 3 )); { echo 'FROM alpine:3.19'; for i in $(seq 1 $k); do echo "RUN echo base$i > /etc/base$i"; done; } > Dockerfile
docker build -q -t base-a . >/dev/null
for img in app-a app-b; do n=$(( 1 + RANDOM % 3 )); { echo 'FROM base-a'; for i in $(seq 1 $n); do echo "RUN echo $img$i > /srv-$img-$i"; done; } > Dockerfile; docker build -q -t $img . >/dev/null; done
cd /tmp/work; rm -rf /tmp/work/a
for i in app-a app-b; do docker image inspect -f '{{range .RootFS.Layers}}{{println .}}{{end}}' $i | grep . | sort > /tmp/work/.$i; done
comm -12 /tmp/work/.app-a /tmp/work/.app-b > /tmp/work/.shared; rm -f /tmp/work/.app-a /tmp/work/.app-b
''')
# 5: 필수 환경 변수가 빠져 계속 재시작하는 컨테이너
S5 = setup(r'''v=$(printf 'DATABASE_URL\nAPI_KEY\nQUEUE_HOST\nSMTP_PASSWORD\n' | shuf | head -1)
docker run -d --name billing --restart=always -e APP_MODE=prod alpine:3.19 sh -c "echo starting billing; [ -n \"\$$v\" ] || { echo \"FATAL: required environment variable $v is not set\" >&2; exit 3; }; sleep 3600" >/dev/null
echo $v > /tmp/work/.var
for i in $(seq 1 30); do [ "$(docker inspect -f '{{.RestartCount}}' billing)" -ge 2 ] && break; sleep 1; done
docker inspect -f '{{.Id}}' billing > /tmp/work/.id
''')

b = SetBuilder(1055, '도커 호스트에서 보는 컨테이너 운영: 디스크를 채운 로그, 셸 없는 컨테이너 디버깅, 레이어에 남은 비밀, 공유 레이어, 재시작 반복 멈추기',
               '터미널이 도커 호스트라서 컨테이너 바깥에서만 보이는 것을 직접 다룹니다. 호스트 디스크를 채우는 컨테이너 로그 파일을 찾아 비우고, 셸이 없는 컨테이너에 '
               '디버그 컨테이너를 붙여 안쪽만 듣는 포트를 확인하고, 이미지를 tar 로 풀어 지운 줄 알았던 비밀을 찾아내고, 이미지끼리 공유하는 레이어를 세고, '
               '계속 재시작하는 컨테이너를 지우지 않고 멈춰 원인을 읽습니다.',
               'docker', '도커', 32, 0, '🔬',
               [{"title": "json-file 로그 드라이버", "url": "https://docs.docker.com/engine/logging/drivers/json-file/"},
                {"title": "docker run --pid / --network container:", "url": "https://docs.docker.com/reference/cli/docker/container/run/"},
                {"title": "docker image save", "url": "https://docs.docker.com/reference/cli/docker/image/save/"},
                {"title": "OCI 이미지 레이아웃", "url": "https://github.com/opencontainers/image-spec/blob/main/image-layout.md"},
                {"title": "docker container update", "url": "https://docs.docker.com/reference/cli/docker/container/update/"}], 1055)
b.use_case = '도커 서버 디스크가 차거나, 셸 없는 컨테이너를 들여다봐야 하거나, 이미지에 비밀이 남았는지 확인해야 할 때 호스트 쪽에서 직접 할 수 있어요.'

# 1
b.nt('호스트 디스크를 채우는 컨테이너 로그 찾아 비우기',
     '도커 호스트의 디스크가 빠르게 차고 있습니다. 컨테이너 `api`, `worker`, `cron` 이 떠 있고 로그 드라이버는 기본값(json-file, 크기 제한 없음)입니다.\n\n'
     '1. 로그 파일이 가장 큰 컨테이너의 이름을 `/tmp/biggest.txt` 에 쓰세요.\n'
     '2. 그 컨테이너를 **멈추거나 지우지 말고** 로그 파일만 비우세요(크기를 0 으로). 세 컨테이너는 계속 돌아야 합니다.',
     '로그 파일의 호스트 경로는 `docker inspect -f \'{{.LogPath}}\' 이름` 으로 나옵니다. 크기는 `du` 나 `ls -l` 로 봅니다. 열려 있는 파일을 `rm` 하면 공간이 돌아오지 않으니 내용만 비우는 명령을 쓰세요.',
     "for c in api worker cron; do echo \"$(du -k $(docker inspect -f '{{.LogPath}}' $c) | cut -f1) $c\"; done | sort -n\n"
     "for c in api worker cron; do echo \"$(du -k $(docker inspect -f '{{.LogPath}}' $c) | cut -f1) $c\"; done | sort -n | tail -1 | cut -d' ' -f2 > /tmp/biggest.txt\n"
     "c=$(cat /tmp/biggest.txt)\ntruncate -s 0 $(docker inspect -f '{{.LogPath}}' $c)\nls -l $(docker inspect -f '{{.LogPath}}' $c)\n\n"
     "# rm 하면 도커가 파일을 계속 열고 있어 공간이 안 돌아오고 docker logs 도 깨진다. 재발을 막으려면 컨테이너를 다시 만들 때\n"
     "# --log-opt max-size=10m --log-opt max-file=3 을 주거나 /etc/docker/daemon.json 의 log-opts 로 기본값을 정한다",
     S1,
     [chk('로그가 가장 큰 컨테이너를 골랐다', '[ "$(tr -d "[:space:]" < /tmp/biggest.txt)" = "$(cat /tmp/work/.big)" ]'),
      chk('그 컨테이너의 로그 파일을 비웠다(처음 줄부터 쌓인 내용이 없다)',
          'p=$(docker inspect -f "{{.LogPath}}" $(cat /tmp/work/.big)); [ -f "$p" ] && ! grep -q payload-start "$p"'),
      chk('세 컨테이너가 처음 그대로(다시 만들거나 재시작하지 않고) 계속 돈다',
          '[ "$(for c in api worker cron; do docker inspect -f "{{.Id}}" $c 2>/dev/null; done)" = "$(cat /tmp/work/.ids)" ] && for c in api worker cron; do [ "$(docker inspect -f "{{.State.Running}} {{.RestartCount}}" $c)" = "true 0" ] || exit 1; done')])

# 2
b.nt('셸 없는 컨테이너에 디버그 컨테이너 붙이기',
     '`app` 컨테이너는 셸이 없는 이미지(`FROM scratch`)로 돌고 있어 `docker exec app sh` 가 되지 않습니다. 이 앱은 **컨테이너 안의 `127.0.0.1:8080`** 에 TCP 로 접속하면 상태를 한 줄 돌려줍니다(HTTP 아님, 호스트로 공개된 포트 없음).\n\n'
     '`alpine:3.19` 로 디버그 컨테이너를 띄워 `app` 과 **네트워크와 프로세스 공간을 함께** 쓰게 한 뒤, `127.0.0.1:8080` 에 접속해 받은 한 줄을 `/tmp/status.txt` 에 저장하세요. '
     '또 디버그 컨테이너 안에서 본 프로세스 목록(`ps -o pid,args`)을 `/tmp/ps.txt` 에 저장하세요(app 의 `busybox nc -lk ...` 가 보여야 합니다). `app` 은 건드리지 마세요. (`docker cp`·`docker top` 이 아니라 디버그 컨테이너로 해 보는 문제입니다.)',
     '`docker run` 의 `--network container:이름` 은 그 컨테이너의 네트워크(127.0.0.1 포함)를, `--pid container:이름` 은 프로세스 목록을 함께 씁니다. 접속은 `nc 127.0.0.1 8080 </dev/null` 로 합니다. 디버그 컨테이너 안의 결과를 호스트 파일로 받으려면 출력을 리다이렉트하세요.',
     "docker run --rm --network container:app --pid container:app alpine:3.19 ps -o pid,args > /tmp/ps.txt\ncat /tmp/ps.txt\n"
     "docker run --rm --network container:app --pid container:app alpine:3.19 sh -c 'nc 127.0.0.1 8080 </dev/null' > /tmp/status.txt\ncat /tmp/status.txt\n\n"
     "# --pid 까지 공유하면 /proc/1/root 로 app 의 파일 시스템도 들여다볼 수 있다(ls /proc/1/root/www). k8s 에서는 kubectl debug 가 같은 일을 한다",
     S2,
     [chk('/tmp/status.txt 가 app 의 응답이다', '[ "$(cat /tmp/status.txt 2>/dev/null)" = "$(cat /tmp/work/.status)" ]'),
      chk('디버그 컨테이너에서 본 프로세스 목록에 app 의 nc 가 있다', 'grep -q "busybox nc -lk -s 127.0.0.1 -p 8080" /tmp/ps.txt'),
      chk('app 은 처음 그대로 돈다', '[ "$(docker inspect -f "{{.Id}}" app 2>/dev/null)" = "$(cat /tmp/work/.appid)" ] && [ "$(docker inspect -f "{{.RestartCount}} {{.State.Running}}" app)" = "0 true" ]')])

# 3
b.nt('지운 줄 알았던 비밀을 이미지 레이어에서 찾기',
     '`leaky` 이미지는 빌드 중에 토큰을 `/root` 아래 파일로 써서 쓰고, 다음 `RUN` 에서 지웠습니다. 그래서 `docker run --rm leaky ls -a /root` 에는 보이지 않습니다.\n\n'
     '이미지를 tar 로 저장해 레이어를 직접 열어 보고, 지워진 그 파일에 들어 있던 **토큰 값**을 `/tmp/token.txt` 에 쓰세요.',
     '`docker save 이미지 -o 파일.tar` 로 저장해 풀면 `blobs/sha256/` 아래에 레이어가 tar 로 들어 있습니다(설정 JSON 도 섞여 있음). 레이어마다 `tar tf` 로 목록을 보고, 원하는 파일은 `tar xOf 레이어 경로` 로 꺼냅니다. `docker history leaky` 로 어느 단계에서 어떤 파일을 넣었는지 먼저 보세요.',
     "docker history --no-trunc leaky | head\nmkdir -p /tmp/leaky && cd /tmp/leaky && docker save leaky -o leaky.tar && tar xf leaky.tar\n"
     "for l in blobs/sha256/*; do tar tf \"$l\" 2>/dev/null | grep '^root/\\.' | sed \"s#^#$l #\"; done\n"
     "for l in blobs/sha256/*; do for f in $(tar tf \"$l\" 2>/dev/null | grep -E '^root/\\.[a-z-]+$' | grep -v '\\.wh\\.'); do tar xOf \"$l\" \"$f\"; done; done | head -1 > /tmp/token.txt\ncat /tmp/token.txt\n\n"
     "# 다음 레이어의 rm 은 '지웠다' 는 표시(.wh. 화이트아웃 파일)만 더할 뿐, 앞 레이어의 내용은 이미지에 그대로 있다. 이미지를 받은 누구나 꺼낼 수 있다.\n"
     "# 비밀은 RUN --mount=type=secret 으로 넘기고, 이미 올린 이미지라면 토큰을 폐기한다",
     S3,
     [chk('/tmp/token.txt 가 지워진 파일의 토큰이다', '[ "$(tr -d "[:space:]" < /tmp/token.txt)" = "$(cat /tmp/work/.tok)" ]')])

# 4
b.nt('두 이미지가 함께 쓰는 레이어 세기',
     '`app-a` 와 `app-b` 는 같은 베이스(`base-a`)에서 만든 이미지입니다. 둘을 모두 받아도 같은 레이어는 디스크에 한 번만 저장됩니다.\n\n'
     '두 이미지가 **함께 쓰는 레이어**의 내용 해시(`sha256:...`)를 한 줄에 하나씩 `/tmp/shared.txt` 에 쓰세요.',
     '레이어 목록(내용 해시)은 `docker image inspect -f \'{{range .RootFS.Layers}}{{println .}}{{end}}\' 이미지` 로 나옵니다. 두 목록에 모두 있는 줄을 고르세요(`sort` 와 `comm -12`).',
     "for i in app-a app-b; do docker image inspect -f '{{range .RootFS.Layers}}{{println .}}{{end}}' $i | grep . | sort > /tmp/$i.layers; done\n"
     "comm -12 /tmp/app-a.layers /tmp/app-b.layers > /tmp/shared.txt\ncat /tmp/shared.txt\n\n"
     "# 공유 레이어는 alpine 의 레이어 1개 + base-a 의 RUN 들이다. 베이스를 맞춰 두면 서버마다 받을 양과 디스크가 줄어든다.\n"
     "# docker system df -v 의 SHARED SIZE 칸도 같은 것을 보여 준다",
     S4,
     [chk('/tmp/shared.txt 에 레이어 해시를 썼다', 'grep -qxE "sha256:[0-9a-f]{64}" /tmp/shared.txt'),
      chk('함께 쓰는 레이어만, 모두 적었다', '[ "$(grep . /tmp/shared.txt | sort | tr "\\n" " ")" = "$(tr "\\n" " " < /tmp/work/.shared)" ]')])

# 5
b.nt('계속 재시작하는 컨테이너를 지우지 않고 멈춰 원인 읽기',
     '`billing` 컨테이너가 시작하자마자 죽고 다시 뜨기를 반복합니다(재시작 정책 `always`). 원인을 보려고 지우면 기록도 사라지니 **이 컨테이너를 지우지 말고**:\n\n'
     '1. 더는 재시작하지 않게 재시작 정책을 `no` 로 바꾸고, `docker stop` 으로 멈춘 상태로 두세요(재시작 대기 중이면 멈추기 전까지 다시 뜰 수 있습니다).\n'
     '2. 컨테이너가 빠졌다고 알려 주는 **환경 변수 이름**을 `/tmp/missing.txt` 에 쓰세요.',
     '실행 중인 컨테이너의 재시작 정책은 다시 만들지 않고 `docker update` 로 바꿀 수 있습니다. 재시작 정책이 `no` 여도 돌고 있으면 멈춰야 합니다. 원인은 `docker logs` 에 있고, 표준 에러로 나온 줄입니다.',
     "docker ps -a --filter name=billing --format '{{.Status}}'\ndocker inspect -f '{{.RestartCount}} {{.State.ExitCode}}' billing\n"
     "docker update --restart=no billing\ndocker stop billing\ndocker logs billing 2>&1 | tail -3\n"
     "docker logs billing 2>&1 | grep -o 'variable [A-Z_]*' | tail -1 | cut -d' ' -f2 > /tmp/missing.txt\ncat /tmp/missing.txt\n\n"
     "# 고친 뒤에는 docker rm billing 후 -e 이름=값 을 넣어 다시 만든다. always 는 오류로 죽어도 끝없이 다시 띄워 로그만 쌓으니,\n"
     "# 보통은 on-failure:5 처럼 횟수를 둔다",
     S5,
     [chk('같은 billing 컨테이너다(지우고 다시 만들지 않았다)', '[ "$(docker inspect -f "{{.Id}}" billing 2>/dev/null)" = "$(cat /tmp/work/.id)" ]'),
      chk('재시작 정책이 no 이고 멈춰 있다',
          '[ "$(docker inspect -f "{{.HostConfig.RestartPolicy.Name}}" billing)" = no ] && sleep 2 && [ "$(docker inspect -f "{{.State.Running}} {{.State.Restarting}}" billing)" = "false false" ]'),
      chk('빠진 환경 변수 이름을 찾았다', '[ "$(tr -d "[:space:]" < /tmp/missing.txt)" = "$(cat /tmp/work/.var)" ]')])

b.choice('가득 찬 로그 파일을 rm 으로 지우면',
         '컨테이너의 `...-json.log` 가 30GB 라 `rm` 으로 지웠습니다. 그런데 `df` 의 사용량이 줄지 않습니다. 왜 그런가요?',
         '파일을 연 채로 쓰고 있는 프로세스가 있습니다.',
         ["도커 데몬이 그 파일을 계속 열고 있어, 이름만 사라지고 공간은 프로세스가 닫을 때까지 남는다", "도커가 지운 로그를 `/var/lib/docker` 아래 다른 곳에 미리 복사해 두어 공간이 그대로 남기 때문이다", "df 는 디스크 사용량을 컨테이너가 멈춰 로그 쓰기가 끝난 뒤에만 다시 계산해 갱신하기 때문이다", "json-file 로그는 디스크에 압축된 채 저장되어 파일을 지워도 실제 블록 사용량은 줄지 않기 때문이다"], 0,
         '리눅스에서 열린 파일을 rm 하면 디렉터리에서 이름만 빠지고, 마지막으로 연 프로세스가 닫을 때까지 공간은 그대로입니다(lsof 에서 deleted 로 보임). 그래서 `truncate -s 0` 으로 내용만 비우고, 근본 대책으로 `--log-opt max-size`·`max-file` 을 둡니다.')

b.fill('셸 없는 컨테이너 옆에 디버그 컨테이너 띄우기',
       '`app` 컨테이너와 네트워크와 프로세스 목록을 함께 쓰는 디버그 컨테이너를 띄우려 합니다. 빈칸을 고르세요.',
       '앞 칸은 네트워크, 뒤 칸은 프로세스 공간입니다. 두 옵션 모두 값이 `container:이름` 모양입니다.',
       'docker run -it --rm {0} container:app {1} container:app alpine:3.19 sh',
       ['--network', '--pid', '--volumes-from', '--ipc', '--link'], [0, 1],
       '`--network container:app` 은 app 의 네트워크 공간(127.0.0.1·포트)을, `--pid container:app` 은 프로세스 공간(ps, /proc/1/root)을 함께 씁니다. `--volumes-from` 은 볼륨만, `--ipc` 는 공유 메모리만 나누고, `--link` 는 옛 이름 연결 방식입니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    1: '''# 컨테이너마다 로그 파일의 경로와 크기를 본다
for c in api worker cron; do ls -l $(docker inspect -f '{{.LogPath}}' $c); echo $c; done

''' + EX + '''# 가장 큰 컨테이너의 이름을 적고, 로그 파일을 크기 0 으로 비운다
echo worker > /tmp/biggest.txt
truncate -s 0 $(docker inspect -f '{{.LogPath}}' worker)
ls -l $(docker inspect -f '{{.LogPath}}' worker)

# rm 하면 도커가 파일을 계속 열고 있어 공간이 안 돌아오고 docker logs 도 깨진다. 재발을 막으려면 컨테이너를 다시 만들 때
# --log-opt max-size=10m --log-opt max-file=3 을 주거나 /etc/docker/daemon.json 의 log-opts 로 기본값을 정한다''',
})

if __name__ == '__main__':
    preview(b)
