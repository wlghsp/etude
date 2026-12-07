import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1105: 도커 단원 33(이미지와 Dockerfile) 실습 — 744 뒤에 둔다. 실습 6개(퀴즈 없음).
# 근거: 2026-12-07 Jiho "좋습니다. 진행"(약한 단원부터 실습 채우기). 단원 33 은 실습 18%(퀴즈 8세트, 실습 11·485·528·744).
# 비교한 세트: 485(멀티 스테이지·--target·build-arg·.dockerignore·캐시·-f), 490(COPY 경로·exec 형식의 $변수·ARG 를 FROM 앞에),
#   501(STOPSIGNAL·ONBUILD·COPY --chmod·EXPOSE·빌드 시크릿), 553(크기·history·비루트), 744(캐시 순서·ENTRYPOINT·digest·옮기기), 755(최종 설정 읽기), 343·552(HEALTHCHECK).
#   겹치지 않게: 셸 형식 CMD 로 PID 1 이 sh 가 되어 stop 이 10초 걸리는 문제, build -o 로 이미지 없이 결과물만 받기,
#   COPY --from=다른 이미지, RootFS 레이어로 어느 이미지가 사내 베이스에서 나왔는지 가리기, 진입 스크립트의 exec "$@",
#   FROM 앞 ARG 가 FROM 뒤에서 비는 함정(490 은 FROM 태그를 인자로 바꾸는 쪽)만 다룬다.
# 샌드박스 docker(dind, docker 29.x containerd 이미지 저장소, BuildKit, busybox 셸). 이미지는 alpine:3.19 만 쓴다(빌드 중 네트워크 없음).
# containerd 저장소에서는 같은 태그로 다시 빌드해도 <none> 이미지가 남지 않는다(2026-12-07 확인) — dangling 정리 실습은 넣지 않았다.
# 정답은 /tmp/work/.* 에 남긴다(학습자가 root 라 읽을 수 있지만 위협 모델 안이다).

def put(path, text):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"

PRE = ("docker rm -f -v $(docker ps -aq) >/dev/null 2>&1; rm -rf /tmp/work /tmp/out /tmp/*.txt; mkdir -p /tmp/work; "
       "docker image inspect alpine:3.19 >/dev/null 2>&1 || docker pull -q alpine:3.19 >/dev/null 2>&1; true\n")

def setup(body):
    return PRE + put('/tmp/work/.s.sh', 'set -e\ncd /tmp/work\n' + body) + ' && sh /tmp/work/.s.sh; rc=$?; rm -f /tmp/work/.s.sh; exit $rc'

# 1: 셸 형식 CMD(파이프) 때문에 PID 1 이 sh 다
S1 = setup(r'''docker rmi -f worker:1 worker:2 >/dev/null 2>&1 || true
mkdir -p /tmp/work/worker && cd /tmp/work/worker
cat > run.sh <<'EOF'
#!/bin/sh
trap 'echo "worker: TERM 받음, 정리 후 종료"; exit 0' TERM
echo "worker: 시작"
while :; do sleep 1; done
EOF
chmod +x run.sh
cat > Dockerfile <<'EOF'
FROM alpine:3.19
COPY run.sh /run.sh
CMD /run.sh 2>&1 | tee -a /var/log/worker.log
EOF
docker build -q -t worker:1 . >/dev/null
''')
# 2: 결과물(보고서)만 뽑는 멀티 스테이지 빌드
S2 = setup(r'''mkdir -p /tmp/work/report && cd /tmp/work/report
n=$(( 20 + RANDOM % 30 ))
i=0; while [ $i -lt $n ]; do echo "row$i,$((RANDOM % 1000))"; i=$((i+1)); done > data.csv
cat > Dockerfile <<'EOF'
FROM alpine:3.19 AS build
COPY data.csv /src/data.csv
RUN mkdir /out && awk -F, '{s+=$2} END {print NR " rows, sum " s}' /src/data.csv > /out/summary.txt
FROM scratch
COPY --from=build /out/ /
EOF
awk -F, '{s+=$2} END {print NR " rows, sum " s}' data.csv > /tmp/work/.sum
docker images -q | sort > /tmp/work/.imgs
''')
# 3: 사내 도구 이미지에서 파일만 가져오기
S3 = setup(r'''docker rmi -f tools:1 app:1 >/dev/null 2>&1 || true
t=$(head -c 6 /dev/urandom | od -An -tx1 | tr -d ' \n')
mkdir -p /tmp/work/tools /tmp/work/app
printf 'FROM alpine:3.19\nRUN mkdir -p /opt/tools && echo "tools %s" > /opt/tools/VERSION && echo "#!/bin/sh" > /opt/tools/hello && chmod +x /opt/tools/hello\n' "$t" > /tmp/work/tools/Dockerfile
docker build -q -t tools:1 /tmp/work/tools >/dev/null
rm -rf /tmp/work/tools
echo "tools $t" > /tmp/work/.ver
docker image inspect -f '{{.Id}}' tools:1 > /tmp/work/.tid
cat > /tmp/work/app/Dockerfile <<'EOF'
FROM alpine:3.19
# TODO: tools:1 이미지의 /opt/tools/VERSION 을 /usr/local/share/tools-VERSION 으로 넣는다
CMD ["cat", "/usr/local/share/tools-VERSION"]
EOF
''')
# 4: 사내 베이스 corp/base:1 에서 나온 이미지 가리기
S4 = setup(r'''for x in corp/base:1 svc/alpha svc/bravo svc/charlie svc/delta svc/echo; do docker rmi -f $x >/dev/null 2>&1 || true; done
t=$(head -c 6 /dev/urandom | od -An -tx1 | tr -d ' \n')
mkdir -p b && printf 'FROM alpine:3.19\nRUN echo "corp base %s" > /etc/corp-base\n' "$t" > b/Dockerfile
docker build -q -t corp/base:1 b >/dev/null
set -- alpha bravo charlie delta echo
k=$(( RANDOM % 5 )); while [ $k -gt 0 ]; do x=$1; shift; set -- "$@" $x; k=$((k-1)); done
d="$1 $3 $4"
for s in alpha bravo charlie delta echo; do
  mkdir -p $s
  case " $d " in
    *" $s "*) printf 'FROM corp/base:1\nRUN echo "%s" > /etc/service\n' $s > $s/Dockerfile ;;
    *) printf 'FROM alpine:3.19\nRUN echo "corp base %s" > /etc/corp-base && echo "%s" > /etc/service\n' "$t" $s > $s/Dockerfile ;;
  esac
  docker build -q -t svc/$s $s >/dev/null
done
rm -rf b alpha bravo charlie delta echo
for s in $d; do echo svc/$s; done | sort > /tmp/work/.derived
''')
# 5: 진입 스크립트가 CMD 를 실행하지 않는다
S5 = setup(r'''docker rmi -f app:1 app:2 >/dev/null 2>&1 || true
mkdir -p /tmp/work/app && cd /tmp/work/app
cat > entrypoint.sh <<'EOF'
#!/bin/sh
set -e
echo "[entry] preparing $APP_HOME"
mkdir -p "$APP_HOME"
EOF
cat > Dockerfile <<'EOF'
FROM alpine:3.19
ENV APP_HOME=/srv/app
COPY entrypoint.sh /entrypoint.sh
RUN chmod +x /entrypoint.sh
ENTRYPOINT ["/entrypoint.sh"]
CMD ["sh", "-c", "echo app running; sleep 3600"]
EOF
docker build -q -t app:1 . >/dev/null
''')
# 6: FROM 앞 ARG 를 FROM 뒤에서 쓴다
S6 = setup(r'''docker rmi -f rel:1 >/dev/null 2>&1 || true
mkdir -p /tmp/work/rel && cd /tmp/work/rel
v="$(( 2 + RANDOM % 7 )).$(( RANDOM % 10 )).$(( RANDOM % 20 ))"
echo "$v" > /tmp/work/want
echo "$v" > /tmp/work/.want
cat > Dockerfile <<'EOF'
ARG VERSION=0.0.0
FROM alpine:3.19
LABEL org.opencontainers.image.version=$VERSION
RUN echo "$VERSION" > /etc/release
CMD ["cat", "/etc/release"]
EOF
''')

b = SetBuilder(1105, '이미지와 Dockerfile 손연습 2: 빨리 멈추는 CMD, 이미지 없이 결과물 받기, 다른 이미지에서 파일 가져오기, 베이스 이미지 가리기, 진입 스크립트 고치기, FROM 앞 ARG',
               'Dockerfile 을 직접 고치고 빌드하며 자주 걸리는 문제를 풉니다. 셸 형식 CMD 때문에 docker stop 이 10초 걸리는 이미지를 고치고, build -o 로 이미지 없이 결과 파일만 받고, '
               'COPY --from 으로 다른 이미지의 파일을 가져오고, 레이어를 비교해 어느 이미지가 사내 베이스에서 나왔는지 가리고, CMD 를 삼키는 진입 스크립트와 FROM 앞 ARG 함정을 고칩니다.',
               'docker', '도커', 33, 0, '🧱',
               [{"title": "Dockerfile reference: CMD, ENTRYPOINT, ARG", "url": "https://docs.docker.com/reference/dockerfile/"},
                {"title": "Build exporters (-o, --output)", "url": "https://docs.docker.com/build/exporters/"},
                {"title": "Multi-stage builds: COPY --from", "url": "https://docs.docker.com/build/building/multi-stage/"},
                {"title": "docker image inspect", "url": "https://docs.docker.com/reference/cli/docker/image/inspect/"}], 1105)
b.use_case = '느리게 멈추는 컨테이너, CMD 가 안 도는 진입 스크립트, 빈 빌드 인자처럼 Dockerfile 에서 자주 생기는 문제를 직접 고칠 수 있어요.'

b.nt('docker stop 이 10초 걸리는 이미지 고치기',
     '`/tmp/work/worker` 로 만든 `worker:1` 은 `docker stop` 하면 10초를 꽉 채우고 강제로 죽습니다(종료 코드 137). `run.sh` 는 TERM 을 받으면 정리하고 끝나도록 되어 있는데도 그렇습니다.\n\n'
     'Dockerfile 을 고쳐 `worker:2` 로 빌드하세요. `worker:2` 로 띄운 컨테이너는 `docker stop` 이 몇 초 안에 끝나고, 로그에 `TERM 받음` 이 찍히고, 종료 코드가 0 이어야 합니다. 로그는 `docker logs` 로 보면 되니 파일에 남기는 부분(`tee`)은 빼도 됩니다.',
     '`docker run -d --name w worker:1` 으로 띄우고 `docker exec w ps` 로 PID 1 이 누구인지 보세요. 셸 형식 `CMD 명령` 은 `/bin/sh -c "명령"` 으로 돌고, PID 1 인 sh 는 TERM 을 자식에게 넘기지 않습니다. exec 형식 `CMD ["/run.sh"]` 를 쓰면 run.sh 가 PID 1 이 됩니다.',
     "cd /tmp/work/worker\ndocker run -d --name w1 worker:1; docker exec w1 ps    # PID 1 이 /bin/sh -c ... 다\n"
     "sed -i 's#^CMD .*#CMD [\"/run.sh\"]#' Dockerfile\ncat Dockerfile\ndocker build -t worker:2 .\n"
     "docker run -d --name w2 worker:2; sleep 1; time docker stop w2; docker logs w2; docker inspect -f '{{.State.ExitCode}}' w2\n\n"
     "# 셸 형식은 sh 가 PID 1 이 된다. sh 는 신호를 자식에게 넘기지 않아서 stop 의 TERM 이 run.sh 에 닿지 않고, 10초 뒤 KILL 로 죽는다(137)\n"
     "# 셸 기능이 꼭 필요하면 CMD [\"sh\", \"-c\", \"exec /run.sh\"] 처럼 마지막에 exec 로 프로세스를 바꿔 끼운다",
     S1,
     [chk('worker:2 컨테이너가 3초 안에 멈추고 TERM 을 받아 0 으로 끝난다',
          'docker image inspect worker:2 >/dev/null 2>&1 && docker run -d --name chk-w worker:2 >/dev/null && sleep 1 && s=$(date +%s) && docker stop chk-w >/dev/null && e=$(( $(date +%s) - s )); '
          'r=1; [ "${e:-99}" -le 3 ] && [ "$(docker inspect -f "{{.State.ExitCode}}" chk-w 2>/dev/null)" = 0 ] && docker logs chk-w 2>&1 | grep -q "TERM 받음" && r=0; docker rm -f chk-w >/dev/null 2>&1; exit $r'),
      chk('worker:2 는 같은 run.sh 를 쓴다', '[ "$(docker run --rm --entrypoint cat worker:2 /run.sh 2>/dev/null | md5sum)" = "$(md5sum < /tmp/work/worker/run.sh)" ]')])

b.nt('이미지를 만들지 않고 빌드 결과 파일만 받기',
     '`/tmp/work/report` 의 Dockerfile 은 `data.csv` 를 집계해 `summary.txt` 하나만 담는 빌드입니다. 이 결과는 이미지로 돌릴 것이 아니라 파일만 필요합니다. **이미지를 하나도 만들지 않고** 빌드 결과를 내 쪽 `/tmp/out` 디렉터리로 받으세요(`/tmp/out/summary.txt`).',
     '`docker build -o 디렉터리 .`(= `--output type=local,dest=디렉터리`)는 마지막 단계의 파일 시스템을 이미지 대신 디렉터리로 내보냅니다. 마지막 단계가 `FROM scratch` 라 결과물만 나옵니다.',
     "cd /tmp/work/report\ndocker build -o /tmp/out .\nls /tmp/out; cat /tmp/out/summary.txt\ndocker images    # 새 이미지가 없다\n\n"
     "# CI 에서 바이너리·보고서·정적 파일만 뽑을 때 쓴다. docker create + docker cp 로 꺼내는 것보다 짧고 이미지가 남지 않는다\n"
     "# -o type=tar,dest=out.tar 로 tar 하나로 받을 수도 있다",
     S2,
     [chk('/tmp/out/summary.txt 가 빌드 결과와 같다', '[ "$(cat /tmp/out/summary.txt 2>/dev/null)" = "$(cat /tmp/work/.sum)" ]'),
      chk('새 이미지를 만들지 않았다', '[ "$(docker images -q | sort)" = "$(cat /tmp/work/.imgs)" ]')])

b.nt('다른 이미지에서 파일만 가져와 빌드하기',
     '사내 도구 이미지 `tools:1` 안에 `/opt/tools/VERSION` 파일이 있습니다(도구 Dockerfile 은 없습니다). `/tmp/work/app/Dockerfile` 의 TODO 자리에 한 줄을 넣어 이 파일을 `/usr/local/share/tools-VERSION` 으로 가져오고 `app:1` 로 빌드하세요. 컨테이너를 띄워 `docker cp` 로 꺼내지 말고 Dockerfile 에서 바로 가져오세요.',
     '`COPY --from=이미지이름 원본경로 대상경로` 는 빌드 단계 이름뿐 아니라 다른 이미지에서도 파일을 가져옵니다.',
     "cd /tmp/work/app\nsed -i 's#^\\# TODO.*#COPY --from=tools:1 /opt/tools/VERSION /usr/local/share/tools-VERSION#' Dockerfile\ncat Dockerfile\n"
     "docker build -t app:1 .\ndocker run --rm app:1\n\n"
     "# 공식 이미지에서 바이너리 하나만 가져올 때도 쓴다(예: COPY --from=busybox:1.36 /bin/busybox /bin/busybox)\n"
     "# 이미지 이름은 태그나 digest 로 고정해 두어야 빌드할 때마다 같은 파일이 들어온다",
     S3,
     [chk('app:1 이 tools:1 의 VERSION 을 보여 준다', '[ "$(docker run --rm app:1 2>/dev/null)" = "$(cat /tmp/work/.ver)" ]'),
      chk('Dockerfile 에서 COPY --from 으로 가져왔고 tools:1 은 그대로다',
          'grep -Eq "^COPY +--from=tools:1 " /tmp/work/app/Dockerfile && [ "$(docker image inspect -f "{{.Id}}" tools:1 2>/dev/null)" = "$(cat /tmp/work/.tid)" ]')])

b.nt('어느 이미지가 사내 베이스에서 나왔는지 가리기',
     '서비스 이미지 `svc/alpha`·`svc/bravo`·`svc/charlie`·`svc/delta`·`svc/echo` 중 일부만 사내 베이스 `corp/base:1` 위에 빌드됐고, 나머지는 `alpine:3.19` 에서 바로 빌드하며 같은 내용의 파일을 흉내 냈습니다. Dockerfile 은 남아 있지 않습니다. `corp/base:1` 에서 나온 이미지 이름(`svc/이름`)을 한 줄에 하나씩, 이름순으로 `/tmp/derived.txt` 에 쓰세요.',
     '이미지는 레이어를 쌓은 것이라, 어떤 베이스 위에 빌드한 이미지는 베이스의 레이어 목록을 그대로 앞부분에 갖습니다. `docker image inspect -f \'{{json .RootFS.Layers}}\' 이미지` 로 레이어 지문을 비교해 보세요.',
     "docker image inspect -f '{{json .RootFS.Layers}}' corp/base:1\n"
     "base=$(docker image inspect -f '{{index .RootFS.Layers 1}}' corp/base:1)    # alpine 위에 얹은 corp 레이어\n"
     "for s in alpha bravo charlie delta echo; do\n  [ \"$(docker image inspect -f '{{index .RootFS.Layers 1}}' svc/$s)\" = \"$base\" ] && echo svc/$s\ndone | sort > /tmp/derived.txt\ncat /tmp/derived.txt\n\n"
     "# 파일 내용(/etc/corp-base)이 같아도 레이어 지문은 다르다. 이미지의 계보는 레이어로 확인한다\n"
     "# 베이스 이미지에 보안 패치가 나오면 이렇게 찾은 이미지들을 다시 빌드해야 한다",
     S4,
     [chk('corp/base:1 에서 나온 이미지를 모두, 그것만 적었다', '[ "$(grep . /tmp/derived.txt 2>/dev/null | tr -d " " | sort)" = "$(cat /tmp/work/.derived)" ]')])

b.nt('CMD 를 실행하지 않는 진입 스크립트 고치기',
     '`app:1` 은 띄우자마자 끝나 버립니다. 진입 스크립트(`/tmp/work/app/entrypoint.sh`)가 준비만 하고 CMD 를 실행하지 않기 때문입니다. 스크립트를 고쳐 `app:2` 로 빌드하세요.\n\n'
     '- 준비 메시지(`[entry] preparing ...`)는 그대로 찍힌다\n- 그 다음 CMD(또는 `docker run app:2 명령` 으로 준 명령)가 실행된다\n- 실행된 명령이 PID 1 이 되어 신호를 직접 받는다',
     'ENTRYPOINT 가 있으면 CMD 는 진입 스크립트의 인자(`"$@"`)로 넘어옵니다. 스크립트 끝에 `exec "$@"` 를 넣으면 셸이 그 명령으로 바뀌어 PID 1 이 됩니다.',
     "cd /tmp/work/app\necho 'exec \"$@\"' >> entrypoint.sh\ncat entrypoint.sh\ndocker build -t app:2 .\n"
     "docker run --rm app:2 echo hello\ndocker run --rm app:2 sh -c 'echo pid=$$'    # pid=1\n\n"
     "# exec 없이 \"$@\" 만 쓰면 명령은 돌지만 sh 가 PID 1 로 남아 docker stop 의 TERM 이 명령에 닿지 않는다\n"
     "# 공식 이미지들의 docker-entrypoint.sh 도 준비를 마친 뒤 exec \"$@\" 로 끝난다",
     S5,
     [chk('app:2 가 준비한 뒤 넘겨준 명령을 실행한다',
          't=$(date +%N); o=$(docker run --rm app:2 echo "tok$t" 2>&1); echo "$o" | grep -q "^\\[entry\\] preparing /srv/app" && echo "$o" | grep -qx "tok$t"'),
      chk('넘겨준 명령이 PID 1 이고 진입 스크립트는 그대로 쓰인다',
          '[ "$(docker run --rm app:2 sh -c "echo pid=\\$\\$" 2>/dev/null | tail -n 1)" = "pid=1" ] && [ "$(docker image inspect -f "{{json .Config.Entrypoint}}" app:2 2>/dev/null)" = \'["/entrypoint.sh"]\' ]')])

b.nt('FROM 앞에 둔 ARG 가 비는 문제 고치기',
     '`/tmp/work/rel` 의 Dockerfile 로 `docker build --build-arg VERSION=$(cat /tmp/work/want) -t rel:1 .` 을 하면, 라벨 `org.opencontainers.image.version` 과 `/etc/release` 가 버전 대신 빈 값이 됩니다. Dockerfile 을 고쳐 같은 명령으로 빌드했을 때 둘 다 `/tmp/work/want` 의 버전이 들어간 `rel:1` 을 만드세요.',
     'FROM 앞의 `ARG` 는 FROM 줄에서만 쓸 수 있고, FROM 뒤(빌드 단계 안)에서는 보이지 않습니다. 단계 안에서 쓰려면 FROM 뒤에 `ARG VERSION` 을 한 번 더 적습니다(값은 앞의 것을 물려받습니다).',
     "cd /tmp/work/rel\nsed -i '/^FROM /a ARG VERSION' Dockerfile\ncat Dockerfile\n"
     "docker build --build-arg VERSION=$(cat /tmp/work/want) -t rel:1 .\n"
     "docker image inspect -f '{{index .Config.Labels \"org.opencontainers.image.version\"}}' rel:1\ndocker run --rm rel:1\n\n"
     "# 멀티 스테이지에서는 단계마다 ARG 를 다시 적어야 그 단계에서 보인다\n"
     "# 빌드 인자는 docker history 에 남으니 비밀번호에는 쓰지 않는다(빌드 시크릿을 쓴다)",
     S6,
     [chk('rel:1 의 라벨과 /etc/release 가 요구한 버전이다',
          'v=$(cat /tmp/work/.want); [ "$(docker image inspect -f "{{index .Config.Labels \\"org.opencontainers.image.version\\"}}" rel:1 2>/dev/null)" = "$v" ] && [ "$(docker run --rm rel:1 2>/dev/null)" = "$v" ]'),
      chk('다른 버전을 인자로 주면 그 버전이 들어간다(값을 Dockerfile 에 박지 않았다)',
          '[ "$(docker build -q --build-arg VERSION=9.9.9 /tmp/work/rel 2>/dev/null | xargs -r docker run --rm 2>/dev/null)" = 9.9.9 ]')])

if __name__ == '__main__':
    preview(b)
