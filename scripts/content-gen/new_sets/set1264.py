import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1264: 도커 단원 5(Docker 기초) 실습 — 단원 5 는 실습 30%. 실습 4개(퀴즈 없음), 처음 배우는 사람도 풀 수 있는 실제 장애 상황.
# 근거: 2026-12-15 Jiho "작업 계속 진행하자" / "병렬로 에이전트 돌려서 작업량을 늘려줘"(코디네이터 전달).
# 비교한 세트: 단원 5 전부 — 40(개념 퀴즈), 77(네임스페이스·cgroup·레이어), 5(images·pull·run·-d·ps·logs·stop·rm·exec·-p·-e·-v·inspect IP),
#   137·238(run 옵션 퀴즈), 749(이름 충돌·멈춘 컨테이너 되살리기·PORTS·publish= 필터·ancestor 로 고르기·exec -it).
#   다른 도커 단원: 32(743 cp·logs, 1100~1146 손연습), 33(744 digest 고정, 1105 이미지 없이 결과물), 34(228 볼륨 데이터 보존·바인드·:ro,
#   352 system df·prune, 530 포트·docker port, 551 볼륨 백업 tar·uid), 66 의 349(-w·--env-file·--rm 드릴), 554(ps -s 쓰기 레이어 크기).
#   그래서 처음 생각한 후보 중 publish= 필터(749·1056), digest(744·672), dangling·system df(352·183·520), inspect IP(5)는 뺐다.
#   겹치지 않게: (1) 없는 호스트 파일을 -v 로 붙이면 도커가 빈 폴더를 만들어 앱이 깨진다(--mount 는 거부) — grep "Is a directory"·"폴더가 생" 도커 실습 없음,
#   (2) 일회용 작업 컨테이너: -v 와 -w 로 호스트 폴더를 처리하고 --rm 으로 흔적을 안 남긴다 + 전에 쌓인 것만 정리 — 349 의 -w·--rm 은 옵션 하나씩 드릴,
#   (3) 이미지 이름 뒤에 쓴 옵션은 컨테이너 명령이 된다(스크립트 고치기) — 154·234 퀴즈는 CMD 대체만 다룸, 실습 없음,
#   (4) 볼륨 없이 쓰기 레이어에만 있던 데이터를 이름 있는 볼륨으로 옮긴 뒤 새 이미지로 다시 만들기 — 228 은 처음부터 볼륨을 쓰는 보존만.
# 샌드박스 docker(dind, docker 29.x, busybox 셸, alpine:3.19 만 씀, 컨테이너 이름은 두 글자 이상이어야 한다).
# 2026-12-15 클라우드 dind(dt-c)에서 확인: 없는 경로를 -v 로 붙이면 호스트에 빈 폴더가 생기고 안에서 cat 이 "Is a directory",
#   그 자리에 파일을 두고 docker restart 하면 "not a directory ... Are you trying to mount a directory onto a file" 로 시작이 안 된다(다시 만들어야 한다),
#   --mount type=bind 는 "bind source path does not exist" 로 거부한다. 이미지 이름 뒤의 -d 는 실행 파일로 읽혀 exit 127.
#   정답 값은 /tmp/work/.* (위협 모델 안).

def put(path, text):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"

PRE = ("docker rm -f -v $(docker ps -aq) >/dev/null 2>&1; docker rmi -f logtool:1 memo:1 memo:2 >/dev/null 2>&1; docker volume rm -f memo-data >/dev/null 2>&1; "
       "rm -rf /tmp/work; mkdir -p /tmp/work; docker image inspect alpine:3.19 >/dev/null 2>&1 || docker pull -q alpine:3.19 >/dev/null 2>&1; true\n")

def setup(body):
    return PRE + put('/tmp/work/.s.sh', 'set -e\ncd /tmp/work\n' + body) + ' && sh /tmp/work/.s.sh; rc=$?; rm -f /tmp/work/.s.sh; exit $rc'

b = SetBuilder(1264, '도커 기초 손연습: 없는 파일을 붙였더니 생긴 폴더, 한 번 쓰고 사라지는 작업 컨테이너, 이미지 이름 뒤에 쓴 옵션, 쓰기 레이어 데이터를 볼륨으로 옮기기',
               '진짜 도커로 처음 도커를 쓸 때 자주 만나는 일을 풉니다. 설정 파일을 만들기 전에 붙여 생긴 폴더를 바로잡고, 호스트 폴더를 처리하는 일회용 컨테이너를 흔적 없이 돌리고, '
               '옵션 순서가 틀린 실행 스크립트를 고치고, 볼륨 없이 쌓인 데이터를 잃지 않고 새 이미지로 옮깁니다.',
               'docker', '도커', 5, 0, '🐳',
               [{"title": "Docker: Bind mounts", "url": "https://docs.docker.com/engine/storage/bind-mounts/"},
                {"title": "docker container run", "url": "https://docs.docker.com/reference/cli/docker/container/run/"},
                {"title": "Docker: Volumes", "url": "https://docs.docker.com/engine/storage/volumes/"},
                {"title": "docker container cp", "url": "https://docs.docker.com/reference/cli/docker/container/cp/"}], 1264)
b.use_case = '설정 파일을 붙였는데 앱이 못 읽거나, 작업 컨테이너가 쌓이거나, docker run 옵션이 안 먹거나, 컨테이너를 다시 만들 때 데이터를 지켜야 할 때 바로 쓸 수 있어요.'

# 1 없는 파일을 -v 로 붙이면 폴더가 생긴다
RUN1 = '''#!/bin/sh
# greeter 를 띄운다. 설정 파일은 /tmp/work/q1/greeter.conf
docker run -d --name greeter -v /tmp/work/q1/greeter.conf:/etc/greeter.conf alpine:3.19 \\
  sh -c 'conf=$(cat /etc/greeter.conf) || exit 1; eval "$conf"; while :; do echo "hello from $SITE"; sleep 1; done'
'''
S1 = setup(r'''mkdir -p q1 && cd q1
''' + put('run.sh', RUN1) + r'''
S="site-$(od -An -N2 -tu2 /dev/urandom | tr -d ' ')"
printf '# greeter 설정 예시. greeter.conf 로 복사해서 쓴다\nSITE=%s\n' "$S" > greeter.conf.sample
echo "$S" > /tmp/work/.s1
sh run.sh >/dev/null
for i in $(seq 1 20); do [ "$(docker inspect -f '{{.State.Running}}' greeter)" = false ] && break; sleep 0.25; done''')

b.nt('설정 파일을 만들기 전에 붙였더니 생긴 폴더',
     '동료가 `/tmp/work/q1/run.sh` 로 `greeter` 컨테이너를 띄웠는데 바로 멈췄습니다. 설정 파일 `/tmp/work/q1/greeter.conf` 는 예시 파일 `greeter.conf.sample` 을 복사해 만들 생각이었는데, '
     '깜빡하고 만들기 전에 띄웠다고 합니다.\n\n'
     '`greeter.conf.sample` 의 내용으로 `/tmp/work/q1/greeter.conf` **파일**을 만들고, `greeter` 컨테이너가 그 파일을 `/etc/greeter.conf` 로 붙여 **계속 돌게** 하세요. '
     '`docker logs greeter` 에 `hello from 사이트이름` 줄이 나와야 합니다.',
     '`docker ps -a` 로 상태를, `docker logs greeter` 로 앱이 남긴 에러를 보세요. 그다음 `ls -l /tmp/work/q1` 로 `greeter.conf` 가 무엇인지 확인하세요. '
     '`-v 호스트경로:컨테이너경로` 는 호스트 경로가 없으면 그 자리에 **빈 폴더를 만들어** 붙입니다. 폴더를 파일로 바꾼 뒤에는 같은 컨테이너를 `docker start` 해도 안 되고, 컨테이너를 지우고 다시 만들어야 합니다.',
     "docker ps -a --filter name=greeter                   # Exited (1)\n"
     "docker logs greeter                                  # Is a directory 같은 에러\n"
     "ls -l /tmp/work/q1                                   # greeter.conf 가 d 로 시작한다: 도커가 만든 빈 폴더\n"
     "rmdir /tmp/work/q1/greeter.conf\n"
     "cp /tmp/work/q1/greeter.conf.sample /tmp/work/q1/greeter.conf\n"
     "docker rm greeter                                    # docker start 로는 폴더 대신 파일을 붙일 수 없다\n"
     "sh /tmp/work/q1/run.sh\n"
     "sleep 2; docker logs greeter                         # hello from site-...\n\n"
     "# -v 대신 --mount type=bind,src=/tmp/work/q1/greeter.conf,dst=/etc/greeter.conf 를 쓰면\n"
     "# 파일이 없을 때 폴더를 만들지 않고 'bind source path does not exist' 로 바로 거부해서 실수를 일찍 알 수 있다",
     S1,
     [chk('greeter.conf 가 예시와 같은 SITE 값을 가진 파일이다',
          'f=/tmp/work/q1/greeter.conf; [ -f "$f" ] && grep -qx "SITE=$(cat /tmp/work/.s1)" "$f"'),
      chk('greeter 가 그 파일을 /etc/greeter.conf 로 붙여 돌고 hello 줄을 남긴다',
          'S=$(cat /tmp/work/.s1); [ "$(docker inspect -f "{{.State.Running}}" greeter 2>/dev/null)" = true ] || exit 1; '
          'docker inspect -f "{{range .Mounts}}{{.Source}}={{.Destination}} {{end}}" greeter | grep -q "/tmp/work/q1/greeter.conf=/etc/greeter.conf" || exit 1; '
          'for i in $(seq 1 20); do docker logs greeter 2>&1 | grep -qx "hello from $S" && exit 0; sleep 0.25; done; exit 1')])

# 2 일회용 작업 컨테이너: -v, -w, --rm
TOOL2 = '''#!/bin/sh
# logtool: 지금 폴더의 *.log 마다 HTTP 500 응답 줄 수를 센다
set -- *.log
if [ ! -e "$1" ]; then echo "logtool: $(pwd) 에 .log 파일이 없습니다" >&2; exit 1; fi
for f in "$@"; do printf '%s %s\\n' "$f" "$(grep -c '" 500 ' "$f")"; done
'''
S2 = setup(r'''mkdir -p q2/in q2/out q2/tool && cd q2
''' + put('tool/logtool', TOOL2) + r'''
chmod +x tool/logtool
printf 'FROM alpine:3.19\nCOPY logtool /usr/local/bin/logtool\nCMD ["logtool"]\n' > tool/Dockerfile
docker build -q -t logtool:1 tool >/dev/null
rm -rf tool
for a in shop api admin; do
  n=$(( $(od -An -N1 -tu1 /dev/urandom | tr -d ' ') % 20 + 25 )); i=0
  while [ $i -lt $n ]; do
    r=$(od -An -N1 -tu1 /dev/urandom | tr -d ' '); c=200; [ $((r % 4)) -eq 0 ] && c=500
    echo "10.0.0.$((r % 50 + 1)) - - [15/Dec/2026:10:$((10 + i % 50)):0$((i % 10)) +0900] \"GET /$a/item/$r HTTP/1.1\" $c $((r * 7))" >> in/$a.log
    i=$((i+1))
  done
done
(cd in && for f in *.log; do printf '%s %s\n' "$f" "$(grep -c '" 500 ' "$f")"; done) > /tmp/work/.ans2
for i in 1 2 3 4; do docker run logtool:1 >/dev/null 2>&1 || true; done
docker run --name db-migrate alpine:3.19 sh -c 'echo "migration 42 applied"' >/dev/null
docker inspect -f '{{.Id}}' db-migrate > /tmp/work/.keep2''')

b.nt('호스트 폴더를 처리하는 일회용 컨테이너를 흔적 없이 돌리기',
     '팀 이미지 `logtool:1` 은 **지금 작업 폴더**의 `*.log` 파일마다 HTTP 500 응답 줄 수를 세어 표준 출력으로 내보내는 도구입니다. '
     '처리할 로그는 호스트의 `/tmp/work/q2/in` 에 있습니다. 누군가 옵션 없이 `docker run logtool:1` 을 여러 번 해 보다가 멈춘 컨테이너만 잔뜩 남겼습니다.\n\n'
     '1. `logtool:1` 로 `/tmp/work/q2/in` 의 로그를 처리해 결과를 호스트의 `/tmp/work/q2/out/summary.txt` 에 저장하세요.\n'
     '2. 끝나면 `logtool:1` 로 만든 컨테이너가 **하나도 남지 않게** 하세요(전에 쌓인 것도, 이번에 돌린 것도).\n'
     '3. 멈춰 있는 `db-migrate` 컨테이너는 기록을 봐야 하니 **그대로 두세요**.',
     '컨테이너는 호스트 폴더를 그냥은 못 봅니다. `-v 호스트폴더:컨테이너폴더` 로 붙이고, 도구가 "지금 폴더"에서 일하므로 `-w 컨테이너폴더` 로 작업 폴더를 정합니다. '
     '`--rm` 을 주면 명령이 끝날 때 컨테이너가 지워집니다. 출력은 호스트 셸의 `>` 로 받으면 됩니다. 전에 남은 것은 `docker ps -a --filter ancestor=이미지` 로 고를 수 있습니다.',
     "docker run logtool:1                                 # logtool: / 에 .log 파일이 없습니다 (작업 폴더가 / 다)\n"
     "docker ps -a                                         # logtool:1 로 만든 Exited 컨테이너가 여럿, db-migrate 도 있다\n"
     "docker run --rm -v /tmp/work/q2/in:/logs:ro -w /logs logtool:1 > /tmp/work/q2/out/summary.txt\n"
     "cat /tmp/work/q2/out/summary.txt\n"
     "docker ps -aq --filter ancestor=logtool:1                         # 지울 목록 먼저 본다\n"
     "docker rm $(docker ps -aq --filter ancestor=logtool:1)\n"
     "docker ps -a                                         # db-migrate 만 남는다\n\n"
     "# :ro 를 붙이면 도구가 실수로 원본 로그를 바꾸지 못한다\n"
     "# --rm 이 없으면 docker run 할 때마다 멈춘 컨테이너가 하나씩 쌓인다",
     S2,
     [chk('summary.txt 에 파일마다 500 응답 수가 맞게 있다',
          '[ -f /tmp/work/q2/out/summary.txt ] && [ "$(sed "s/[[:space:]]*$//" /tmp/work/q2/out/summary.txt | grep -v "^$" | sort)" = "$(sort /tmp/work/.ans2)" ]'),
      chk('logtool:1 로 만든 컨테이너가 남아 있지 않다',
          '[ -z "$(docker ps -aq --filter ancestor=logtool:1)" ]'),
      chk('db-migrate 는 그대로 남아 있다',
          '[ "$(docker inspect -f "{{.Id}}" db-migrate 2>/dev/null)" = "$(cat /tmp/work/.keep2)" ]')])

# 3 이미지 이름 뒤에 쓴 옵션
RUN3 = '''#!/bin/sh
# 야간 보고서 컨테이너를 띄운다 (매일 밤 cron 이 부른다)
docker run --name nightly-report alpine:3.19 -d -e REPORT_ID=__ID__ -v /tmp/work/q3/out:/out \\
  sh -c 'echo "report $REPORT_ID done" > /out/report.txt; exec sleep 3600'
'''
S3 = setup(r'''mkdir -p q3/out && cd q3
''' + put('nightly.sh', RUN3) + r'''
ID="r$(od -An -N2 -tu2 /dev/urandom | tr -d ' ')"; echo "$ID" > /tmp/work/.id3
sed -i "s/__ID__/$ID/" nightly.sh
sh nightly.sh >/dev/null 2>&1 || true''')

b.nt('docker run 옵션이 먹지 않는 실행 스크립트 고치기',
     '`/tmp/work/q3/nightly.sh` 는 보고서 컨테이너 `nightly-report` 를 백그라운드로 띄우고, 환경 변수 `REPORT_ID` 를 넘기고, 호스트의 `/tmp/work/q3/out` 을 붙이도록 쓴 스크립트입니다. '
     '그런데 돌리면 에러가 나고 컨테이너가 시작되지 않습니다.\n\n'
     '스크립트를 고쳐서, 스크립트를 실행하면 `nightly-report` 가 **백그라운드로 돌고** `/tmp/work/q3/out/report.txt` 에 `report REPORT_ID값 done` 이 써지게 하세요. '
     '스크립트에 적힌 이름·이미지·환경 변수 값·폴더·명령은 바꾸지 마세요. 마지막에는 고친 스크립트로 띄운 `nightly-report` 가 돌고 있어야 합니다.',
     '`docker run [옵션] 이미지 [명령 인자...]` 순서입니다. 이미지 이름 **뒤에** 쓴 것은 모두 컨테이너 안에서 실행할 명령과 인자로 넘어갑니다. '
     '`docker ps -a` 의 COMMAND 칸과 `docker inspect -f \'{{.State.Error}}\' nightly-report` 로 도커가 무엇을 실행하려 했는지 보세요. 시작하지 못한 컨테이너도 이름을 차지하고 있으니 다시 띄우기 전에 지워야 합니다.',
     "cd /tmp/work/q3\n"
     "docker ps -a --filter name=nightly-report      # Created 상태, COMMAND 가 \"-d -e REPORT_ID=...\"\n"
     "docker inspect -f '{{.State.Error}}' nightly-report   # exec: \"-d\": executable file not found: -d 를 명령으로 실행하려 했다\n"
     "docker rm nightly-report\n"
     "sed -i 's#--name nightly-report alpine:3.19 -d -e \\(REPORT_ID=[^ ]*\\) -v /tmp/work/q3/out:/out#-d --name nightly-report -e \\1 -v /tmp/work/q3/out:/out alpine:3.19#' nightly.sh\n"
     "cat nightly.sh                   # docker run -d --name nightly-report -e REPORT_ID=... -v ...:/out alpine:3.19 \\\n"
     "sh nightly.sh\n"
     "sleep 1; docker ps --filter name=nightly-report; cat out/report.txt\n\n"
     "# 편집기로 옵션(-d, -e, -v)을 alpine:3.19 앞으로 옮겨도 된다. 명령(sh -c ...)만 이미지 이름 뒤에 남는다",
     S3,
     [chk('nightly-report 가 REPORT_ID 를 받아 돌고 report.txt 를 남겼다',
          'ID=$(cat /tmp/work/.id3); [ "$(docker inspect -f "{{.State.Running}}" nightly-report 2>/dev/null)" = true ] || exit 1; '
          'docker inspect -f "{{range .Config.Env}}{{println .}}{{end}}" nightly-report | grep -qx "REPORT_ID=$ID" && grep -qx "report $ID done" /tmp/work/q3/out/report.txt'),
      chk('고친 nightly.sh 를 다시 돌려도 백그라운드로 제대로 뜬다',
          'ID=$(cat /tmp/work/.id3); n="chk3-$(od -An -N4 -tu4 /dev/urandom | tr -d " ")"; '
          'grep -q "REPORT_ID=$ID" /tmp/work/q3/nightly.sh && grep -q "alpine:3.19" /tmp/work/q3/nightly.sh || exit 1; '
          'sed "s/nightly-report/$n/g" /tmp/work/q3/nightly.sh > /tmp/work/.c3.sh; timeout 10 sh /tmp/work/.c3.sh >/dev/null 2>&1; rc=$?; '
          'ok=1; [ $rc = 0 ] && [ "$(docker inspect -f "{{.State.Running}}" $n 2>/dev/null)" = true ] && '
          'docker inspect -f "{{range .Config.Env}}{{println .}}{{end}}" $n | grep -qx "REPORT_ID=$ID" && ok=0; '
          'docker rm -f $n >/dev/null 2>&1; rm -f /tmp/work/.c3.sh; exit $ok')])

# 4 쓰기 레이어 데이터를 볼륨으로
S4 = setup(r'''mkdir -p q4/img && cd q4/img
for v in 1 2; do printf 'FROM alpine:3.19\nLABEL app=memo version=%s\nCMD ["sh","-c","trap \\"exit 0\\" TERM; while :; do sleep 1; done"]\n' $v > Dockerfile; docker build -q -t memo:$v . >/dev/null; done
cd .. && rm -rf img
docker run -d --name memo memo:1 >/dev/null
docker exec memo sh -c 'mkdir -p /data/notes /data/attach; for i in 1 2 3 4 5; do head -c 32 /dev/urandom | od -An -tx1 | tr -d " \n" > /data/notes/n$i.txt; done; head -c 4096 /dev/urandom > /data/attach/a.bin; echo "count=5" > /data/meta.conf'
docker exec memo sh -c 'cd /data && find . -type f | sort | xargs md5sum' > /tmp/work/.ans4''')

b.nt('볼륨 없이 쌓인 데이터를 지키며 새 이미지로 다시 만들기',
     '메모 서비스 `memo` 컨테이너(이미지 `memo:1`)가 `/data` 에 데이터를 쌓아 왔습니다. 이제 `memo:2` 로 올려야 하는데, 이미지를 바꾸려면 컨테이너를 지우고 다시 만들어야 합니다. '
     '그런데 이 컨테이너는 처음부터 볼륨 없이 띄워졌습니다.\n\n'
     '`memo-data` 라는 **이름 있는 볼륨**을 만들어 지금 `/data` 의 내용을 하위 폴더까지 그대로 옮기고, `memo` 를 **`memo:2` 이미지로, `memo-data` 볼륨을 `/data` 에 붙여** 다시 만드세요. '
     '새 `memo` 의 `/data` 에 옛 파일이 모두 같은 내용으로 있어야 합니다.',
     '먼저 `docker inspect -f "{{json .Mounts}}" memo` 로 `/data` 가 볼륨인지 보세요. 볼륨이 없으면 데이터는 컨테이너의 쓰기 레이어에 있어서 `docker rm` 과 함께 사라집니다. '
     '`docker cp 컨테이너:경로 호스트경로` 로 먼저 꺼내 두고, 볼륨과 그 호스트 폴더를 함께 붙인 일회용 컨테이너로 복사하면 됩니다.',
     "docker inspect -f '{{json .Mounts}}' memo                # [] : /data 는 쓰기 레이어에 있다\n"
     "docker exec memo find /data -type f\n"
     "docker cp memo:/data /tmp/work/q4/data-backup              # 지우기 전에 꺼내 둔다\n"
     "docker volume create memo-data\n"
     "docker run --rm -v /tmp/work/q4/data-backup:/src:ro -v memo-data:/dst alpine:3.19 cp -a /src/. /dst/\n"
     "docker rm -f memo\n"
     "docker run -d --name memo -v memo-data:/data memo:2\n"
     "docker exec memo find /data -type f                      # 옛 파일이 그대로 있다\n"
     "docker inspect -f '{{.Config.Image}} {{json .Mounts}}' memo\n\n"
     "# 앞으로는 memo 를 다시 만들어도 -v memo-data:/data 만 같이 주면 데이터가 남는다\n"
     "# 백업 폴더는 새 memo 가 잘 도는 것을 확인한 뒤 지운다",
     S4,
     [chk('memo 가 memo:2 이미지로 돌고 /data 에 memo-data 볼륨이 붙어 있다',
          '[ "$(docker inspect -f "{{.State.Running}} {{.Config.Image}}" memo 2>/dev/null)" = "true memo:2" ] && '
          'docker inspect -f "{{range .Mounts}}{{.Type}}:{{.Name}}:{{.Destination}} {{end}}" memo | grep -q "volume:memo-data:/data "'),
      chk('새 memo 의 /data 에 옛 파일이 모두 같은 내용으로 있다',
          '[ "$(docker exec memo sh -c "cd /data && find . -type f | sort | xargs md5sum" 2>/dev/null)" = "$(cat /tmp/work/.ans4)" ]')])

if __name__ == '__main__':
    preview(b)
