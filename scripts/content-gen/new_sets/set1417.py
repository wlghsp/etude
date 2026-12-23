import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1417: 도커 단원 33(이미지와 Dockerfile) 실습 — 단원 퀴즈 221·258(Dockerfile 실행 설정: CMD·ENTRYPOINT·COPY 1·2) 뒤에 둔다(display_order 145).
# 근거: 2026-12-22 공개 분야 실습 빈틈 채우기. 번호 1417·1418 은 도커 단원 33 배정.
# 샌드박스 docker(dind, docker 29.x, containerd 스냅샷 저장소, BuildKit). 빌드는 모두 dind 안에서 alpine:3.19 로 작게 한다.
# 비교한 세트(도커 분야 문제 제목 1579개 전부 grep, 단원 33 은 본문까지): 11·167·243·485·218·257·528·183·247·221·258·744·1105·1124·1139·1145·1255·1273·1285,
#   단원 밖 521(exec format error·shebang 없음, bash 없는 shebang), 553(history 로 큰 레이어, 비루트 Permission denied), 532(컨테이너 사용자 확인),
#   501(COPY --chmod·ADD·commit --change), 755(덮어쓴 USER·WORKDIR 읽기), 203(history 읽기 퀴즈), 1055(save tar 레이어에서 비밀 찾기).
#   겹치지 않게 고른 것:
#   1) 진입 스크립트의 윈도 줄 끝(CR) — 521:7 은 shebang 이 가리키는 bash 가 없는 경우라 원인이 다르다(같은 오류 문구, 다른 원인).
#   2) 여러 파일 COPY 의 대상에 / 가 없을 때와 폴더 COPY 가 내용만 옮기는 것 — 빌드는 성공하고 조용히 엉뚱한 모양이 된다(dind 에서 직접 확인: /opt/app 가 파일 하나가 됨).
#   3) COPY 뒤 RUN chown -R 로 데이터가 두 번 담겨 커진 이미지 — 1285:3(rm 한 설치 파일)·553:3(큰 레이어 찾기)와 원인·해법이 다르다(COPY --chown).
#   4) 여러 이미지의 실행 사용자 감사(0·0:0·root·빈 값) — 532:6 은 컨테이너 하나의 사용자 확인·변경.
#   5) Dockerfile 을 잃은 이미지에서 설정을 읽어 같은 이미지를 다시 만들기 — 755 는 Dockerfile 을 읽는 퀴즈, 203:12 는 history 개념 퀴즈.
# 정답 값은 실행마다 무작위이고 기대값은 /var/tmp/.lab1417/ 에 둔다(학습자가 root 라 읽을 수 있지만 위협 모델 안이다).

def put(path, text):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"

PRE = ("docker rm -f -v $(docker ps -aq) >/dev/null 2>&1; "
       "docker rmi -f entry-app web datasvc report:1.0 report:1.1 $(docker images -q --filter reference='svc-*') >/dev/null 2>&1; "
       "rm -rf /tmp/work /var/tmp/.lab1417 /tmp/*.txt; mkdir -p /tmp/work /var/tmp/.lab1417; "
       "docker image inspect alpine:3.19 >/dev/null 2>&1 || docker pull -q alpine:3.19 >/dev/null 2>&1; true\n")

def setup(body):
    return PRE + put('/var/tmp/.lab1417/s.sh', 'set -e\numask 022\ncd /tmp/work\n' + body) + ' && sh /var/tmp/.lab1417/s.sh; rc=$?; rm -f /var/tmp/.lab1417/s.sh; exit $rc'

H = '/var/tmp/.lab1417'

# 1: 윈도 줄 끝(CRLF)으로 저장된 진입 스크립트
S1 = setup(r'''tok=$(tr -dc a-z0-9 </dev/urandom | head -c 8)
mkdir -p q1 && cd q1
printf '#!/bin/sh\r\nset -e\r\nname=worker\r\necho "$name ready build=%s"\r\n' "$tok" > entry.sh
printf 'FROM alpine:3.19\nCOPY entry.sh /entry.sh\nRUN chmod 755 /entry.sh\nENTRYPOINT ["/entry.sh"]\n' > Dockerfile
docker build -q -t entry-app . >/dev/null
echo "worker ready build=$tok" > /var/tmp/.lab1417/q1
''')

# 2: 여러 파일 COPY 의 대상 / 누락, 폴더 COPY
S2 = setup(r'''a=$(tr -dc a-z0-9 </dev/urandom | head -c 6); b=$(tr -dc a-z0-9 </dev/urandom | head -c 6)
mkdir -p q2/static && cd q2
printf '. /opt/app/lib.sh\necho "$(greet) $(cat /srv/static/index.html)"\n' > app.sh
printf 'greet() { echo "hello-%s"; }\n' "$a" > lib.sh
echo "page-$b" > static/index.html
echo "body { margin: 0 }" > static/app.css
cat > Dockerfile <<'EOF'
FROM alpine:3.19
# 스크립트 두 개는 /opt/app/ 아래에, 정적 파일 폴더는 /srv/static/ 으로 넣는다
COPY app.sh lib.sh /opt/app
COPY static /srv
CMD ["sh", "/opt/app/app.sh"]
EOF
docker build -q -t web . >/dev/null
echo "hello-$a page-$b" > /var/tmp/.lab1417/q2
''')

# 3: COPY 뒤 RUN chown -R 로 두 배가 된 이미지
S3 = setup(r'''mkdir -p q3/data && cd q3
for f in events.bin index.bin model.bin; do head -c $(( 3000000 + RANDOM * 30 )) /dev/urandom > data/$f; done
cat > Dockerfile <<'EOF'
FROM alpine:3.19
RUN adduser -D -u 1000 app
COPY data /srv/data
RUN chown -R app:app /srv/data
USER app
CMD ["ls", "-ln", "/srv/data"]
EOF
docker build -q -t datasvc . >/dev/null
(cd data && md5sum * | sort) > /var/tmp/.lab1417/q3.md5
cat data/* | wc -c > /var/tmp/.lab1417/q3.data
docker image inspect -f '{{.Size}}' datasvc > /var/tmp/.lab1417/q3.size
''')

# 4: root 로 도는 이미지 찾기
S4 = setup(r'''mkdir -p q4 && cd q4
names=$(printf 'svc-api\nsvc-billing\nsvc-search\nsvc-mailer\nsvc-report\nsvc-cron\n' | shuf)
k=$(( 2 + RANDOM % 3 )); i=0; : > /var/tmp/.lab1417/q4
for n in $names; do
  i=$((i+1))
  if [ $i -eq 1 ]; then u=$(printf '0\n0:0\n' | shuf | head -1); echo $n >> /var/tmp/.lab1417/q4
  elif [ $i -le $k ]; then u=$(printf '\nroot\n0:0\n' | shuf | head -1); echo $n >> /var/tmp/.lab1417/q4
  else u=$(printf '1000\napp\nnobody\n1000:1000\n65534\n' | shuf | head -1); fi
  { echo 'FROM alpine:3.19'; echo 'RUN adduser -D -u 1000 app'; echo "LABEL svc=$n"; [ -n "$u" ] && echo "USER $u"; echo 'CMD ["sleep", "3600"]'; } > Dockerfile
  docker build -q -t $n . >/dev/null
done
rm -f Dockerfile
sort -o /var/tmp/.lab1417/q4 /var/tmp/.lab1417/q4
''')

# 5: Dockerfile 을 잃은 이미지를 다시 만들기
S5 = setup(r'''u=$(printf 'report\nrunner\nsvc\n' | shuf | head -1); uid=$(( 2000 + RANDOM % 900 )); port=$(( 8100 + RANDOM % 800 ))
mode=$(printf 'daily\nweekly\nmonthly\n' | shuf | head -1); team=$(printf 'data\nfinance\nops\n' | shuf | head -1); tok=$(tr -dc a-z0-9 </dev/urandom | head -c 8)
mkdir -p /tmp/lost && cd /tmp/lost
printf '#!/bin/sh\necho "report %s mode=$REPORT_MODE dir=$REPORT_DIR args=$*"\n' "$tok" > run.sh
cat > Dockerfile <<EOF
FROM alpine:3.19
RUN adduser -D -u $uid $u
WORKDIR /opt/report
COPY run.sh ./run.sh
ENV REPORT_MODE=$mode REPORT_DIR=/var/report
EXPOSE $port/tcp
LABEL team=$team
USER $u
ENTRYPOINT ["sh", "/opt/report/run.sh"]
CMD ["--format=csv"]
EOF
docker build -q -t report:1.0 . >/dev/null
docker builder prune -af >/dev/null 2>&1 || true
cd /tmp/work; rm -rf /tmp/lost; mkdir -p q5
H=/var/tmp/.lab1417
docker image inspect -f '{{.Config.User}}|{{.Config.WorkingDir}}|{{json .Config.ExposedPorts}}|{{json .Config.Labels}}|{{json .Config.Entrypoint}}|{{json .Config.Cmd}}' report:1.0 > $H/q5.cfg
docker image inspect -f '{{range .Config.Env}}{{println .}}{{end}}' report:1.0 | grep . | sort > $H/q5.env
docker run --rm --entrypoint sh report:1.0 -c 'id -u; md5sum < /opt/report/run.sh' > $H/q5.run
docker image inspect -f '{{range .RootFS.Layers}}{{println .}}{{end}}' report:1.0 | grep . > $H/q5.layers
docker image inspect -f '{{range .RootFS.Layers}}{{println .}}{{end}}' alpine:3.19 | grep . | head -1 > $H/q5.base
''')

b = SetBuilder(1417, '이미지와 Dockerfile 손연습 9: 윈도 줄 끝 진입 스크립트, 엉뚱한 곳에 복사된 파일, chown 으로 두 배가 된 이미지, root 로 도는 이미지 찾기, 잃어버린 Dockerfile 다시 쓰기',
               '빌드는 성공하는데 이미지가 이상한 경우를 직접 고칩니다. 윈도에서 저장한 진입 스크립트, 대상 끝의 / 하나로 모양이 바뀌는 COPY, '
               'chown 한 줄 때문에 데이터가 두 번 담긴 이미지를 바로잡고, 여러 이미지의 실행 사용자를 설정에서 읽어 root 로 도는 것을 골라내고, '
               'Dockerfile 이 사라진 이미지의 설정과 파일을 읽어 같은 이미지를 다시 만듭니다.',
               'docker', '도커', 33, 145, '🧰',
               [{"title": "Dockerfile reference: COPY (destination)", "url": "https://docs.docker.com/reference/dockerfile/#destination"},
                {"title": "Dockerfile reference: COPY --chown", "url": "https://docs.docker.com/reference/dockerfile/#copy---chown---chmod"},
                {"title": "Dockerfile reference: USER", "url": "https://docs.docker.com/reference/dockerfile/#user"},
                {"title": "docker image history", "url": "https://docs.docker.com/reference/cli/docker/image/history/"},
                {"title": "docker image inspect", "url": "https://docs.docker.com/reference/cli/docker/image/inspect/"}], 1417)
b.use_case = '빌드는 되는데 컨테이너가 바로 죽거나 이미지가 커졌을 때, 그리고 Dockerfile 없이 이미지만 남았을 때 원인을 찾아 다시 만들 수 있어요.'

# 1
b.nt('윈도 줄 끝으로 저장된 진입 스크립트 고치기',
     '`/tmp/work/q1` 으로 만든 `entry-app` 이미지를 실행하면 바로 이렇게 끝납니다.\n```\nexec /entry.sh: no such file or directory\n```\n'
     '`/entry.sh` 는 이미지 안에 있고 첫 줄도 `#!/bin/sh` 로 보이며, alpine 에는 `/bin/sh` 가 있습니다. 동료가 윈도 편집기에서 이 스크립트를 저장했다고 합니다.\n\n'
     '스크립트(또는 Dockerfile)를 고쳐 같은 이름 `entry-app` 으로 다시 빌드하세요. `docker run --rm entry-app` 이 `worker ready build=...` 한 줄을 찍어야 하고, '
     'ENTRYPOINT 는 그대로 `["/entry.sh"]` 여야 합니다(`sh /entry.sh` 로 바꿔 피하지 마세요).',
     '보이지 않는 글자는 `cat -A 파일` 이나 `od -c 파일 | head` 로 드러납니다. 줄 끝에 무엇이 붙어 있는지 보고, 그 글자를 모든 줄에서 지우세요(`sed` 나 `dos2unix`).',
     "cd /tmp/work/q1\ncat -A entry.sh          # 줄 끝마다 ^M$ — 윈도 줄 끝(CR LF)\n"
     "sed -i 's/\\r$//' entry.sh   # 또는 dos2unix entry.sh\ncat -A entry.sh\n"
     "docker build -t entry-app .\ndocker run --rm entry-app\n\n"
     "# 커널은 첫 줄을 '/bin/sh\\r' 라는 이름의 프로그램으로 읽어 그런 파일이 없다고 한다. 저장소에 .gitattributes 로 *.sh text eol=lf 를 두면 다시 생기지 않는다",
     S1,
     [chk('entry-app 이 진입 스크립트의 한 줄을 찍는다', f'[ "$(docker run --rm entry-app 2>&1)" = "$(cat {H}/q1)" ]'),
      chk('ENTRYPOINT 는 그대로다', '[ "$(docker image inspect -f "{{json .Config.Entrypoint}}" entry-app)" = \'["/entry.sh"]\' ]'),
      chk('이미지 안 스크립트에 CR 글자가 남지 않았다', 'docker run --rm --entrypoint sh entry-app -c \'test -f /entry.sh && ! grep -q "$(printf "\\r")" /entry.sh\'')])

# 2
b.nt('빌드는 되는데 엉뚱한 곳에 복사된 파일 바로잡기',
     '`/tmp/work/q2` 의 Dockerfile 로 만든 `web` 이미지는 빌드가 잘 끝나지만, `docker run --rm web` 을 하면 `/opt/app/app.sh` 를 열 수 없다고 합니다. '
     'Dockerfile 주석대로라면 이미지 안은 이 모양이어야 합니다.\n```\n/opt/app/app.sh\n/opt/app/lib.sh\n/srv/static/index.html\n/srv/static/app.css\n```\n'
     'Dockerfile 의 `COPY` 줄을 고쳐 같은 이름 `web` 으로 다시 빌드하세요. `docker run --rm web` 이 `hello-... page-...` 한 줄을 찍어야 하고, '
     '이미지 안 파일 배치가 위와 같아야 합니다(`/srv/index.html` 처럼 엉뚱한 자리에 남은 파일이 없어야 합니다). 스크립트 내용은 고치지 마세요.',
     '먼저 지금 이미지 안을 보세요: `docker run --rm web ls -l /opt /srv`. `COPY` 의 대상이 `/` 로 끝나는지에 따라 폴더인지 파일 이름인지가 갈리고, 폴더를 복사하면 폴더 자체가 아니라 그 **안의 내용**이 대상으로 들어갑니다.',
     "docker run --rm web ls -l /opt /srv      # /opt/app 이 폴더가 아니라 파일 하나, index.html 은 /srv 바로 아래\n"
     "cd /tmp/work/q2\nsed -i 's#^COPY app.sh lib.sh /opt/app$#COPY app.sh lib.sh /opt/app/#; s#^COPY static /srv$#COPY static /srv/static/#' Dockerfile\n"
     "cat Dockerfile\ndocker build -t web .\ndocker run --rm web\ndocker run --rm web find /opt/app /srv -type f\n\n"
     "# 여러 파일을 한 대상으로 복사할 때는 대상 끝에 / 를 붙여 폴더임을 밝힌다. 이 빌드(BuildKit)는 / 가 없어도 오류 없이 마지막 파일을 /opt/app 이라는 파일로 남겼다",
     S2,
     [chk('web 이 앱 출력 한 줄을 찍는다', f'[ "$(docker run --rm web 2>&1)" = "$(cat {H}/q2)" ]'),
      chk('이미지 안 파일 배치가 주석과 같다',
          'docker run --rm web sh -c \'test -f /opt/app/app.sh && test -f /opt/app/lib.sh && test -f /srv/static/index.html && test -f /srv/static/app.css && ! test -e /srv/index.html && ! test -e /srv/app.css\'')])

# 3
b.nt('chown 한 줄 때문에 데이터가 두 번 담긴 이미지 줄이기',
     '`/tmp/work/q3` 의 `datasvc` 이미지는 `data` 폴더(약 10MB)를 넣고 앱 사용자 `app`(UID 1000)이 읽고 쓰게 하는데, 이미지 크기가 데이터에 비해 지나치게 큽니다.\n\n'
     '`datasvc` 를 다시 빌드해 다음을 모두 만족시키세요.\n'
     '- `/srv/data` 의 파일 세 개가 지금과 **내용이 같고**, 모두 UID 1000 소유다.\n'
     '- 컨테이너는 계속 `app`(UID 1000)으로 돈다.\n'
     '- 이미지 크기(`docker image inspect -f \'{{.Size}}\'`)가 지금보다 **데이터 크기의 90% 이상** 줄어든다.\n\n'
     '`data` 폴더의 파일은 바꾸거나 지우지 마세요.',
     '`docker history datasvc` 로 어느 단계가 얼마를 차지하는지 보세요. 레이어는 바뀐 파일을 통째로 다시 담습니다(주인만 바뀌어도). 복사하는 순간에 주인을 정하는 `COPY` 옵션이 있습니다.',
     "docker history datasvc      # COPY 와 RUN chown 이 각각 데이터 크기만큼\n"
     "docker image inspect -f '{{.Size}}' datasvc\ncd /tmp/work/q3\n"
     "sed -i 's#^COPY data /srv/data$#COPY --chown=app:app data /srv/data#; /^RUN chown/d' Dockerfile\ncat Dockerfile\n"
     "docker build -t datasvc .\ndocker image inspect -f '{{.Size}}' datasvc\ndocker run --rm datasvc\n\n"
     "# 앞 레이어의 파일은 뒤 레이어에서 지우거나 바꿔도 이미지에서 빠지지 않는다. chown·chmod 도 파일 전체를 새 레이어에 다시 담는다. --chmod 도 같은 식으로 쓴다",
     S3,
     [chk('데이터 파일 내용이 그대로다', f'[ "$(docker run --rm datasvc sh -c \'cd /srv/data && md5sum * | sort\')" = "$(cat {H}/q3.md5)" ]'),
      chk('데이터 파일이 모두 UID 1000 소유이고 컨테이너가 UID 1000 으로 돈다',
          '[ "$(docker run --rm datasvc sh -c \'id -u; find /srv/data -type f ! -user 1000 | wc -l; find /srv/data -type f | wc -l\' | tr "\\n" " ")" = "1000 0 3 " ]'),
      chk('이미지가 데이터 크기의 90% 이상 줄었다',
          f'[ $(docker image inspect -f "{{{{.Size}}}}" datasvc) -le $(( $(cat {H}/q3.size) - $(cat {H}/q3.data) * 9 / 10 )) ]')])

# 4
b.nt('root 로 도는 이미지 골라내기',
     '보안 점검에서 "root 로 실행되는 이미지가 있으면 목록을 내라" 는 요청이 왔습니다. 이 도커 호스트에는 `svc-` 로 시작하는 이미지 여섯 개가 있습니다.\n\n'
     '`svc-` 이미지 중 **기본 실행 사용자가 root 인 이미지**의 이름을 한 줄에 하나씩 `/tmp/root-images.txt` 에 쓰세요(태그 `:latest` 는 빼고 이름만).',
     '이미지마다 기본 사용자는 `docker image inspect -f \'{{.Config.User}}\' 이름` 으로 봅니다. 빈 값도 root 이고, 사용자는 이름이나 숫자(UID), `UID:GID` 로도 적힙니다. 헷갈리면 `docker run --rm 이름 id -u` 로 직접 확인하세요.',
     "docker images --filter reference='svc-*' --format '{{.Repository}}'\n"
     "for i in $(docker images --filter reference='svc-*' --format '{{.Repository}}'); do echo \"$i [$(docker image inspect -f '{{.Config.User}}' $i)]\"; done\n"
     "for i in $(docker images --filter reference='svc-*' --format '{{.Repository}}'); do [ \"$(docker run --rm $i id -u)\" = 0 ] && echo $i; done > /tmp/root-images.txt\ncat /tmp/root-images.txt\n\n"
     "# User 가 비었으면(USER 줄 없음) root 다. 0, 0:0, root 도 root 다. 이름(app, nobody)만 보고 판단하기 어렵다면 실제로 id -u 를 찍어 본다",
     S4,
     [chk('/tmp/root-images.txt 에 이미지 이름을 썼다', 'grep -q "^svc-" /tmp/root-images.txt'),
      chk('root 로 도는 이미지만, 빠짐없이 적었다',
          f'[ "$(sed \'s/[[:space:]]//g; s/:latest$//\' /tmp/root-images.txt | grep . | sort -u)" = "$(cat {H}/q4)" ]')])

# 5
b.nt('Dockerfile 을 잃은 이미지를 설정 그대로 다시 만들기',
     '`report:1.0` 이미지를 만든 Dockerfile 과 소스가 사라졌습니다. 베이스 이미지 보안 패치 때문에 **`alpine:3.19` 에서 새로** 빌드해야 합니다.\n\n'
     '`/tmp/work/q5` 에 Dockerfile(과 필요한 파일)을 써서 `report:1.1` 을 빌드하세요. `report:1.1` 은 `report:1.0` 과 다음이 같아야 합니다.\n'
     '- 실행 사용자(이름과 UID), 작업 폴더, 환경 변수, 공개 포트 정보(EXPOSE), 라벨, ENTRYPOINT 와 CMD\n'
     '- `/opt/report/run.sh` 의 내용\n\n'
     '`FROM report:1.0` 이나 `docker tag`·`docker commit`·`docker export`/`import` 로 옛 이미지를 이어받지 말고 `FROM alpine:3.19` 로 시작하세요.',
     '`docker history --no-trunc report:1.0` 에 단계별 명령이, `docker image inspect report:1.0` 의 `Config` 에 최종 설정이 있습니다. 파일은 `docker create` 로 컨테이너를 만들어 `docker cp` 로 꺼낼 수 있습니다.',
     "docker history --no-trunc --format '{{.CreatedBy}}' report:1.0\n"
     "docker image inspect -f '{{json .Config}}' report:1.0\n"
     "cd /tmp/work/q5\nc=$(docker create report:1.0) && docker cp $c:/opt/report/run.sh ./run.sh && docker rm $c\n"
     "u=$(docker image inspect -f '{{.Config.User}}' report:1.0); uid=$(docker run --rm --entrypoint id report:1.0 -u)\n"
     "port=$(docker image inspect -f '{{range $p, $_ := .Config.ExposedPorts}}{{$p}}{{end}}' report:1.0)\n"
     "team=$(docker image inspect -f '{{index .Config.Labels \"team\"}}' report:1.0)\n"
     "mode=$(docker run --rm --entrypoint printenv report:1.0 REPORT_MODE); dir=$(docker run --rm --entrypoint printenv report:1.0 REPORT_DIR)\n"
     "cat > Dockerfile <<EOF\nFROM alpine:3.19\nRUN adduser -D -u $uid $u\nWORKDIR /opt/report\nCOPY run.sh ./run.sh\nENV REPORT_MODE=$mode REPORT_DIR=$dir\nEXPOSE $port\nLABEL team=$team\nUSER $u\n"
     "ENTRYPOINT [\"sh\", \"/opt/report/run.sh\"]\nCMD [\"--format=csv\"]\nEOF\n"
     "docker build -t report:1.1 .\ndocker run --rm report:1.1\n"
     "docker image inspect -f '{{json .Config}}' report:1.0 report:1.1   # 두 줄을 눈으로 비교한다\n\n"
     "# history 는 단계 순서와 명령을, inspect 의 Config 는 그 결과(최종값)를 보여 준다. 다음부터는 Dockerfile 을 저장소에 두고 이미지에 소스 커밋 라벨을 단다",
     S5,
     [chk('사용자·작업 폴더·포트·라벨·ENTRYPOINT·CMD 가 같다',
          f'[ "$(docker image inspect -f \'{{{{.Config.User}}}}|{{{{.Config.WorkingDir}}}}|{{{{json .Config.ExposedPorts}}}}|{{{{json .Config.Labels}}}}|{{{{json .Config.Entrypoint}}}}|{{{{json .Config.Cmd}}}}\' report:1.1)" = "$(cat {H}/q5.cfg)" ]'),
      chk('환경 변수가 같다', f'[ "$(docker image inspect -f \'{{{{range .Config.Env}}}}{{{{println .}}}}{{{{end}}}}\' report:1.1 | grep . | sort)" = "$(cat {H}/q5.env)" ]'),
      chk('UID 와 run.sh 내용이 같다', f'[ "$(docker run --rm --entrypoint sh report:1.1 -c \'id -u; md5sum < /opt/report/run.sh\')" = "$(cat {H}/q5.run)" ]'),
      chk('alpine:3.19 에서 새로 빌드했다(옛 이미지를 이어받지 않았다)',
          f'L1=$(docker image inspect -f \'{{{{range .RootFS.Layers}}}}{{{{println .}}}}{{{{end}}}}\' report:1.1 | grep .) && [ "$(echo "$L1" | head -1)" = "$(cat {H}/q5.base)" ] && '
          f'L0=$(cat {H}/q5.layers) && case "$L1" in "$L0"*) false;; *) true;; esac')])

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    5: '''# 어떤 단계로 만들었는지, 최종 설정이 무엇인지 본다
docker history --no-trunc --format '{{.CreatedBy}}' report:1.0
docker image inspect -f '{{json .Config}}' report:1.0

# 실행 사용자의 UID 를 본다
docker run --rm --entrypoint id report:1.0

# run.sh 를 꺼낸다
cd /tmp/work/q5
docker create --name old report:1.0
docker cp old:/opt/report/run.sh ./run.sh
docker rm old

''' + EX + '''# 읽은 값으로 Dockerfile 을 쓴다
cat > Dockerfile <<'EOF'
FROM alpine:3.19
RUN adduser -D -u 2116 runner
WORKDIR /opt/report
COPY run.sh ./run.sh
ENV REPORT_MODE=daily REPORT_DIR=/var/report
EXPOSE 8472
LABEL team=data
USER runner
ENTRYPOINT ["sh", "/opt/report/run.sh"]
CMD ["--format=csv"]
EOF
docker build -t report:1.1 .

# 두 줄을 눈으로 비교한다
docker image inspect -f '{{json .Config}}' report:1.0 report:1.1

# history 는 단계 순서와 명령을, inspect 의 Config 는 그 결과(최종값)를 보여 준다. 다음부터는 Dockerfile 을 저장소에 두고 이미지에 소스 커밋 라벨을 단다''',
})

if __name__ == '__main__':
    preview(b)
