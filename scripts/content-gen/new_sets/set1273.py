import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1273: 도커 단원 33(이미지와 Dockerfile) 실습 7 — 1255 뒤에 둔다. 실습 4개(퀴즈 없음).
# 근거: 2026-12-15 Jiho "작업 계속 진행하자" / "병렬로 에이전트 돌려서 작업량을 늘려줘"(코디네이터 전달).
# 비교한 세트: 11, 485(멀티 스테이지·--target·build-arg·ARG→ENV·.dockerignore·캐시), 490(COPY 경로·exec 형식 변수·FROM 앞 ARG),
#   501(STOPSIGNAL·ONBUILD·COPY --chmod·EXPOSE 와 -P·commit --change·빌드 시크릿·ADD tar), 528(레지스트리), 553(크기·history·비루트),
#   744(캐시 순서·ENTRYPOINT 스크립트·digest·save/load), 755(최종 설정 읽기·compose entrypoint 가 지운 CMD·ENV 공백 Syntax error·ARG 위치),
#   1055(레이어 비밀), 1105(셸 형식 CMD·build -o·COPY --from 이미지·레이어로 베이스 가리기·exec "$@"·FROM 앞 ARG),
#   1124(build --check·캐시 마운트·Dockerfile 별 ignore·SHELL), 1125(imagetools·--platform), 1139(heredoc·--build-context·--no-cache-filter·
#   BUILDPLATFORM), 1145(SOURCE_DATE_EPOCH·COPY --exclude·ARG 위치·--iidfile), 1255(bake·COPY --parents·ADD --checksum·zstd OCI),
#   단원 32 의 343·552·1114·1146(실행 때 --health-*·unhealthy 재시작), 퀴즈 167·243·218·257·183·247·221·258·187(HEALTHCHECK NONE 개념),
#   새로 쓴 1256~1274 의 도커 세트(1254·1263·1264·1274). new_sets·migrations·02_content_snapshot 를 grep 한 결과 없던 것만 골랐다:
#   (1) 한 ENV 줄 안에서 앞 변수를 쓰면 옛 값이 들어간다("ENV A=.. B=$A" 형태 없음), (2) 자식 Dockerfile 에서 ENTRYPOINT 를 정하면
#   베이스의 CMD 가 지워진다(755 는 compose entrypoint, 490 은 docker run 인자, 183 퀴즈는 import 의 CMD), (3) 베이스에서 물려받은
#   HEALTHCHECK 를 자식에 맞게 바꾸기(Dockerfile HEALTHCHECK 를 직접 쓰는 실습 없음, 187 은 퀴즈 개념), (4) 빌드 때만 쓰는 프록시를
#   ENV 대신 미리 정의된 프록시 빌드 인자로(http_proxy 는 리눅스 세트 770 의 셸 환경뿐).
#   brief 의 다른 후보는 뺐다: FROM 앞 ARG·COPY --from 외부 이미지(1105), ONBUILD·EXPOSE/-P(501), OCI 라벨(1105·1145), ARG→ENV(485).
# 샌드박스 docker(dind, docker 29.10, containerd 이미지 저장소, BuildKit, busybox 셸·wget). dt-b 에서 확인한 것(2026-12-15):
#   "ENV BASE=/opt/app PATH=$BASE/bin:$PATH" 는 PATH 앞에 /bin 을 붙였다(BASE 가 아직 비어 있음). 베이스 CMD 가 있는 이미지에서
#   자식이 ENTRYPOINT 만 정하면 Config.Cmd 가 null 이 됐다. --build-arg http_proxy=… 는 ARG 선언 없이 RUN 에 보였고
#   docker history --no-trunc·image inspect·save 한 설정에 남지 않았다. ARG http_proxy 를 Dockerfile 에 적으면 history 의
#   "RUN |1 http_proxy=…" 에 남았다. BuildKit 에서는 VOLUME 뒤 RUN 변경과 USER 뒤 WORKDIR 소유자가 옛 빌더 함정과 달라(유지·그 사용자) 뺐다.
#   이미지는 alpine:3.19 만 쓴다. 정답·기준값은 /tmp/work/.* (위협 모델 안).

def put(path, text):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"

PRE = ("docker rm -f -v $(docker ps -aq) >/dev/null 2>&1; rm -rf /tmp/work /tmp/chk; mkdir -p /tmp/work; "
       "docker image inspect alpine:3.19 >/dev/null 2>&1 || docker pull -q alpine:3.19 >/dev/null 2>&1; true\n")

def setup(body):
    return PRE + put('/tmp/work/.s.sh', 'set -e\ncd /tmp/work\nrnd() { od -An -N4 -tu4 /dev/urandom | tr -d " "; }\n' + body) + ' && sh /tmp/work/.s.sh; rc=$?; rm -f /tmp/work/.s.sh; exit $rc'

RID = 't=c$(od -An -N4 -tu4 /dev/urandom | tr -d " ")'

b = SetBuilder(1273, '이미지와 Dockerfile 손연습 7: 한 ENV 줄 안의 변수, ENTRYPOINT 가 지운 베이스 CMD, 물려받은 HEALTHCHECK 바꾸기, 이미지에 남지 않는 빌드 프록시',
               'Dockerfile 이 베이스 이미지와 빌드 환경에서 무엇을 물려받고 무엇을 이미지에 남기는지 다룹니다. 한 ENV 줄에서 앞 변수를 쓰다 생긴 빈 경로를 고치고, '
               '진입 스크립트를 더했더니 사라진 베이스의 기본 명령을 되살리고, 웹 서버용 상태 검사를 물려받은 작업 이미지에 맞는 검사를 주고, '
               '빌드 때만 필요한 프록시가 실행 환경과 이미지 기록에 남지 않게 합니다.',
               'docker', '도커', 33, 0, '🧰',
               [{"title": "Dockerfile reference: ENV / Environment replacement", "url": "https://docs.docker.com/reference/dockerfile/#environment-replacement"},
                {"title": "Dockerfile reference: Understand how CMD and ENTRYPOINT interact", "url": "https://docs.docker.com/reference/dockerfile/#understand-how-cmd-and-entrypoint-interact"},
                {"title": "Dockerfile reference: HEALTHCHECK", "url": "https://docs.docker.com/reference/dockerfile/#healthcheck"},
                {"title": "Dockerfile reference: Predefined ARGs (proxy)", "url": "https://docs.docker.com/reference/dockerfile/#predefined-args"}], 1273)
b.use_case = 'Dockerfile 의 환경 변수를 바르게 잇고, 베이스 이미지 위에 진입 스크립트와 상태 검사를 얹을 때 물려받는 설정을 챙기고, 빌드 서버의 프록시가 운영 이미지에 새지 않게 할 수 있어요.'

# 1 한 ENV 줄 안의 변수
S1 = setup(r'''N="kit$(( $(rnd) % 900 + 100 ))"; T="run-$(rnd)"
mkdir -p tool/bin && cd tool
cat > bin/$N-run <<EOF
#!/bin/sh
mkdir -p "\$LOG_DIR" 2>/dev/null
echo "started $T" >> "\$LOG_DIR/run.log" || { echo "$N: cannot write \$LOG_DIR/run.log" >&2; exit 1; }
echo "$T"
EOF
chmod +x bin/$N-run
cat > Dockerfile <<EOF
FROM alpine:3.19
ENV APP_HOME=/opt/$N PATH=\$APP_HOME/bin:\$PATH LOG_DIR=\$APP_HOME/log
COPY bin/ /opt/$N/bin/
RUN adduser -D -H app && mkdir -p /opt/$N/log && chown app /opt/$N/log
USER app
CMD ["$N-run"]
EOF
echo "$N" > /tmp/work/.n1; echo "$T" > /tmp/work/.t1
docker image inspect -f '{{range .Config.Env}}{{println .}}{{end}}' alpine:3.19 | sed -n 's/^PATH=//p' > /tmp/work/.path1
md5sum bin/$N-run > /tmp/work/.md5_1''')

B1 = ('cd /tmp/work/tool && n=$(cat /tmp/work/.n1) && md5sum -c /tmp/work/.md5_1 >/dev/null 2>&1 && '
      'docker build -q -t tool:chk . >/dev/null 2>&1 && ')

b.nt('PATH 에 넣은 경로가 비어 명령을 못 찾는 이미지',
     '`/tmp/work/tool` 의 이미지는 빌드는 되는데 `docker run --rm` 으로 띄우면 기본 명령을 `$PATH` 에서 찾지 못하고 끝납니다. '
     'Dockerfile 은 `APP_HOME` 을 정하고 그 값으로 `PATH` 와 로그 폴더 `LOG_DIR` 을 만들려고 했습니다.\n\n'
     'Dockerfile 을 고쳐 다음이 되게 하세요. `bin/` 의 실행 파일은 바꾸지 않습니다.\n\n'
     '- `docker run --rm` 하면 기본 명령이 돌아 한 줄을 출력하고, 로그는 `$APP_HOME/log/run.log` 에 쌓인다\n'
     '- 컨테이너의 `APP_HOME` 은 지금 값 그대로, `LOG_DIR` 은 `$APP_HOME/log`\n'
     '- `PATH` 는 `$APP_HOME/bin` 이 맨 앞이고, 그 뒤는 alpine 이미지의 원래 `PATH` 그대로',
     '`docker build -t tool:1 . && docker run --rm tool:1 sh -c \'env | sort\'` 로 실제로 들어간 값을 보세요. '
     '한 `ENV` 줄 안의 `$변수` 는 그 줄이 시작되기 **전** 값으로 바뀝니다. 같은 줄에서 앞에 정한 변수는 아직 보이지 않습니다.',
     "cd /tmp/work/tool\ndocker build -q -t tool:1 . && docker run --rm tool:1 sh -c 'echo PATH=$PATH; echo LOG_DIR=$LOG_DIR'\n"
     "# APP_HOME 을 먼저 따로 정하고, 그 다음 줄에서 쓴다\n"
     "sed -i 's#^ENV APP_HOME=\\([^ ]*\\) #ENV APP_HOME=\\1\\nENV #' Dockerfile\ncat Dockerfile\n"
     "docker build -q -t tool:1 . && docker run --rm tool:1 && docker run --rm tool:1 sh -c 'echo $PATH; echo $LOG_DIR'\n\n"
     "# ENV A=1 B=$A 에서 B 는 이 줄 전의 A(여기서는 빈 값)로 채워진다. docker build --check 도 UndefinedVar 경고를 낸다\n"
     "# 다른 명령에서도 한 줄 안의 변수 치환은 보통 같은 식으로 줄 앞의 값을 쓴다",
     S1,
     [chk('기본 명령이 돌아 출력하고 $APP_HOME/log/run.log 에 기록한다',
          B1 + '[ "$(docker run --rm tool:chk 2>&1)" = "$(cat /tmp/work/.t1)" ] && '
          'docker run --rm tool:chk sh -c "$n-run >/dev/null && grep -q started /opt/$n/log/run.log"'),
      chk('APP_HOME·LOG_DIR·PATH 가 요구한 값이다',
          B1 + '[ "$(docker run --rm tool:chk sh -c \'printf "%s|%s|%s" "$APP_HOME" "$LOG_DIR" "$PATH"\')" = '
          '"/opt/$n|/opt/$n/log|/opt/$n/bin:$(cat /tmp/work/.path1)" ]')])

# 2 ENTRYPOINT 가 지운 베이스 CMD
S2 = setup(r'''docker rmi -f corp/svc-base:1 svc:1 >/dev/null 2>&1 || true
P=$(( $(rnd) % 50000 + 10000 )); NM="svc-$(( $(rnd) % 9000 + 1000 ))"
mkdir -p /tmp/base2 && cd /tmp/base2
printf '#!/bin/sh\necho "serve $*"\n' > serve && chmod +x serve
printf 'FROM alpine:3.19\nCOPY serve /usr/local/bin/serve\nCMD ["serve", "--port", "%s", "--name", "%s"]\n' "$P" "$NM" > Dockerfile
docker build -q -t corp/svc-base:1 . >/dev/null
cd /tmp/work && rm -rf /tmp/base2
mkdir -p svc && cd svc
printf '#!/bin/sh\necho "[entry] loading config"\nexec "$@"\n' > entrypoint.sh && chmod +x entrypoint.sh
printf 'FROM corp/svc-base:1\nCOPY entrypoint.sh /entrypoint.sh\nENTRYPOINT ["/entrypoint.sh"]\n' > Dockerfile
printf '[entry] loading config\nserve --port %s --name %s\n' "$P" "$NM" > /tmp/work/.o2
docker image inspect -f '{{.Id}}' corp/svc-base:1 > /tmp/work/.bid2
md5sum entrypoint.sh > /tmp/work/.md5_2''')

B2 = ('cd /tmp/work/svc && md5sum -c /tmp/work/.md5_2 >/dev/null 2>&1 && '
      '[ "$(docker image inspect -f "{{.Id}}" corp/svc-base:1 2>/dev/null)" = "$(cat /tmp/work/.bid2)" ] && '
      'docker build -q -t svc:chk . >/dev/null 2>&1 && ')

b.nt('진입 스크립트를 더했더니 서비스가 뜨지 않는다',
     '사내 베이스 이미지 `corp/svc-base:1` 은 띄우면 기본 명령으로 `serve` 를 실행합니다(베이스의 Dockerfile 은 없습니다). '
     '`/tmp/work/svc` 의 Dockerfile 은 이 베이스에 설정을 준비하는 진입 스크립트만 더했는데, `docker run --rm` 하면 `[entry] loading config` 만 찍고 끝납니다.\n\n'
     '`/tmp/work/svc/Dockerfile` 을 고쳐 다음이 되게 하세요. 베이스 이미지와 `entrypoint.sh` 는 바꾸지 않습니다.\n\n'
     '- `docker run --rm 이미지` 는 진입 스크립트를 거쳐 베이스와 **똑같은 기본 명령**(인자까지)을 실행한다\n'
     '- `docker run --rm 이미지 echo hi` 처럼 명령을 주면 진입 스크립트를 거쳐 그 명령만 실행한다',
     '`docker image inspect -f \'{{json .Config.Cmd}} {{json .Config.Entrypoint}}\' 이미지` 로 베이스와 새 이미지의 설정을 비교해 보세요. '
     'Dockerfile 에서 `ENTRYPOINT` 를 정하면 베이스에서 물려받은 `CMD` 는 비워집니다.',
     "cd /tmp/work/svc\ndocker image inspect -f '{{json .Config.Cmd}}' corp/svc-base:1\n"
     "docker build -q -t svc:1 . && docker image inspect -f '{{json .Config.Cmd}} {{json .Config.Entrypoint}}' svc:1    # Cmd 가 null\n"
     "echo \"CMD $(docker image inspect -f '{{json .Config.Cmd}}' corp/svc-base:1)\" >> Dockerfile\ncat Dockerfile\n"
     "docker build -q -t svc:1 . && docker run --rm svc:1 && docker run --rm svc:1 echo hi\n\n"
     "# 베이스의 CMD 를 그대로 쓰려 해도 ENTRYPOINT 를 바꾸는 Dockerfile 에는 CMD 를 다시 적어야 한다\n"
     "# 반대로 CMD 만 바꾸면 물려받은 ENTRYPOINT 는 그대로 남는다",
     S2,
     [chk('기본 실행이 진입 스크립트를 거쳐 베이스의 명령을 그대로 실행한다',
          B2 + '[ "$(docker run --rm svc:chk 2>&1)" = "$(cat /tmp/work/.o2)" ]'),
      chk('명령을 주면 진입 스크립트를 거쳐 그 명령만 실행한다',
          B2 + RID + ' && [ "$(docker run --rm svc:chk echo $t 2>&1)" = "$(printf "[entry] loading config\\n%s" $t)" ] && '
          '[ "$(docker image inspect -f "{{json .Config.Entrypoint}}" svc:chk)" = \'["/entrypoint.sh"]\' ]')])

# 3 물려받은 HEALTHCHECK
S3 = setup(r'''docker rmi -f corp/web-base:1 worker:1 >/dev/null 2>&1 || true
mkdir -p /tmp/base3 && cd /tmp/base3
cat > Dockerfile <<'EOF'
FROM alpine:3.19
HEALTHCHECK --interval=2s --timeout=1s --retries=2 CMD wget -q -O /dev/null http://127.0.0.1:8080/healthz || exit 1
EOF
docker build -q -t corp/web-base:1 . >/dev/null
cd /tmp/work && rm -rf /tmp/base3
mkdir -p worker && cd worker
cat > worker.sh <<'EOF'
#!/bin/sh
# 큐에서 일을 꺼내 처리하는 흉내. 매초 /tmp/heartbeat 에 지금 시각(초)을 쓴다.
# /tmp/pause 가 있으면 멈춘 것처럼 하트비트를 쓰지 않는다(장애 흉내).
while :; do
  [ -f /tmp/pause ] || date +%s > /tmp/heartbeat
  sleep 1
done
EOF
printf 'FROM corp/web-base:1\nCOPY worker.sh /app/worker.sh\nCMD ["sh", "/app/worker.sh"]\n' > Dockerfile
docker image inspect -f '{{.Id}}' corp/web-base:1 > /tmp/work/.bid3
md5sum worker.sh > /tmp/work/.md5_3''')

B3 = ('st() { docker inspect -f "{{if .State.Health}}{{.State.Health.Status}}{{end}}" $t; }; '
      'wt() { i=0; while [ $i -lt $2 ]; do [ "$(st)" = "$1" ] && return 0; sleep 1; i=$((i+1)); done; return 1; }; ' + RID + '; '
      'cd /tmp/work/worker && md5sum -c /tmp/work/.md5_3 >/dev/null 2>&1 && '
      '[ "$(docker image inspect -f "{{.Id}}" corp/web-base:1 2>/dev/null)" = "$(cat /tmp/work/.bid3)" ] && '
      'docker build -q -t worker:chk . >/dev/null 2>&1 && docker run -d --name $t worker:chk >/dev/null && ')
END3 = '; r=$?; docker rm -f $t >/dev/null 2>&1; exit $r'

b.nt('웹 서버용 상태 검사를 물려받은 작업 컨테이너',
     '`/tmp/work/worker` 의 작업 이미지는 사내 베이스 `corp/web-base:1` 위에 만듭니다. 작업은 잘 도는데 `docker ps` 에서 늘 `unhealthy` 로 보입니다. '
     '베이스 이미지에 웹 서버용 상태 검사가 들어 있기 때문입니다. 이 작업은 웹 서버를 띄우지 않고, 대신 매초 `/tmp/heartbeat` 에 지금 시각(초, `date +%s`)을 씁니다.\n\n'
     '`/tmp/work/worker/Dockerfile` 을 고쳐 작업 이미지의 상태 검사가 다음과 같게 하세요. 베이스 이미지와 `worker.sh` 는 바꾸지 않습니다.\n\n'
     '- 하트비트에 적힌 시각이 지금보다 **3초 넘게** 지났으면 실패, 아니면 성공\n'
     '- 검사 간격 1초, 시간 제한 1초, 연속 2번 실패하면 `unhealthy`\n'
     '- 작업이 멈추면(컨테이너 안에서 `touch /tmp/pause` 로 흉내) `unhealthy` 가 되어야 하니 상태 검사를 끄기만 하면 안 됩니다',
     '`docker image inspect -f \'{{json .Config.Healthcheck}}\' 이미지` 로 물려받은 검사를 봅니다. 자식 Dockerfile 의 `HEALTHCHECK` 는 베이스의 것을 통째로 바꿉니다'
     '(`HEALTHCHECK NONE` 은 끄기만 합니다). `CMD` 뒤를 셸 형식으로 쓰면 `/bin/sh -c` 로 돌아 `$(( ... ))` 계산을 쓸 수 있습니다. '
     '상태는 `docker inspect -f \'{{.State.Health.Status}}\' 컨테이너`, 검사 기록은 `{{json .State.Health.Log}}` 로 봅니다.',
     "cd /tmp/work/worker\ndocker image inspect -f '{{json .Config.Healthcheck}}' corp/web-base:1\n"
     "cat >> Dockerfile <<'EOF'\nHEALTHCHECK --interval=1s --timeout=1s --retries=2 CMD [ $(( $(date +%s) - $(cat /tmp/heartbeat) )) -le 3 ]\nEOF\n"
     "cat Dockerfile\ndocker build -q -t worker:1 .\ndocker run -d --name w1 worker:1\nsleep 3; docker inspect -f '{{.State.Health.Status}}' w1    # healthy\n"
     "docker exec w1 touch /tmp/pause\nsleep 7; docker inspect -f '{{.State.Health.Status}}' w1    # unhealthy\ndocker rm -f w1\n\n"
     "# HEALTHCHECK 은 이미지 설정이라 FROM 으로 물려받는다. 용도가 다른 이미지를 얹을 때는 docker image inspect 로 물려받은 Healthcheck·Cmd·Entrypoint·User 를 먼저 본다\n"
     "# 하트비트 파일이 아직 없으면 cat 이 실패해 검사도 실패한다. 첫 기록 전의 실패를 봐주려면 --start-period 를 준다",
     S3,
     [chk('일하는 동안 healthy 이고, 검사 설정이 간격 1초·제한 1초·2회다',
          B3 + '[ "$(docker inspect -f "{{.Config.Healthcheck.Interval}} {{.Config.Healthcheck.Timeout}} {{.Config.Healthcheck.Retries}}" $t)" = "1s 1s 2" ] && wt healthy 6' + END3),
      chk('하트비트가 멈추면 unhealthy 가 된다',
          B3 + 'wt healthy 6 && docker exec $t touch /tmp/pause && wt unhealthy 8' + END3)])

# 4 빌드 때만 쓰는 프록시
S4 = setup(r'''docker rmi -f px:1 >/dev/null 2>&1 || true
PX="http://proxy-$(( $(rnd) % 90 + 10 )).corp.example:3128"
mkdir -p px && cd px
cat > fetch.sh <<'EOF'
#!/bin/sh
# 패키지 저장소는 사내 프록시로만 닿는다(흉내): 프록시 변수가 없으면 실패한다
case "$http_proxy|$https_proxy" in
  http://proxy-*.corp.example:3128\|http://proxy-*.corp.example:3128) ;;
  *) echo "fetch: cannot reach repo.corp.example (no proxy)" >&2; exit 1 ;;
esac
mkdir -p /app/vendor && echo "libfoo-1.2" > /app/vendor/libfoo
echo "fetched via proxy"
EOF
cat > app.sh <<'EOF'
#!/bin/sh
# 사내 API 는 프록시를 거치면 막힌다(흉내)
if [ -n "$http_proxy$https_proxy$HTTP_PROXY$HTTPS_PROXY" ]; then
  echo "app: request to api.internal went through proxy -> 403" >&2; exit 1
fi
echo "app: api.internal ok ($(cat /app/vendor/libfoo))"
EOF
cat > Dockerfile <<EOF
FROM alpine:3.19
ENV http_proxy=$PX https_proxy=$PX
COPY fetch.sh /src/fetch.sh
RUN sh /src/fetch.sh
COPY app.sh /app/app.sh
CMD ["sh", "/app/app.sh"]
EOF
printf '#!/bin/sh\n# 빌드 서버에서 부르는 스크립트\nset -e\ncd "$(dirname "$0")"\ndocker build -q -t px:1 .\n' > build.sh
sh build.sh >/dev/null
echo "$PX" | sed 's#http://##; s#:3128##' > /tmp/work/.px4
md5sum fetch.sh app.sh > /tmp/work/.md5_4''')

B4 = ('cd /tmp/work/px && md5sum -c /tmp/work/.md5_4 >/dev/null 2>&1 && { docker rmi -f px:1 >/dev/null 2>&1; true; } && '
      'sh /tmp/work/px/build.sh >/dev/null 2>&1 && ')

b.nt('빌드 서버의 프록시가 운영 이미지에 남지 않게',
     '`/tmp/work/px` 의 이미지는 빌드 중에 패키지를 받으려고 사내 프록시가 필요해서 Dockerfile 에 `ENV http_proxy=...` 를 적었습니다. '
     '그런데 이 값이 이미지에 그대로 남아, 운영에서 띄운 앱이 사내 API 를 부를 때도 프록시로 나가다 막힙니다(`docker run --rm px:1` 이 실패).\n\n'
     '다음이 되게 고치세요. 빌드는 `sh /tmp/work/px/build.sh` 로 하며, `build.sh` 와 `Dockerfile` 은 고쳐도 되고 `fetch.sh`·`app.sh` 는 바꾸지 않습니다.\n\n'
     '- `build.sh` 로 빌드할 때 `fetch.sh` 는 지금 Dockerfile 에 적힌 프록시를 써서 성공한다\n'
     '- 만든 `px:1` 을 `docker run --rm` 하면 앱이 성공한다\n'
     '- 프록시 주소가 `docker image inspect px:1` 에도, `docker history --no-trunc px:1` 에도 나오지 않는다',
     '`docker history --no-trunc --format \'{{.CreatedBy}}\' px:1` 로 이미지에 남은 기록을 봅니다. `ENV` 는 이미지 설정에 남고, `ARG` 로 선언한 빌드 인자도 그 값을 쓰는 `RUN` 의 기록에 남습니다. '
     '`http_proxy`·`https_proxy`·`no_proxy` 같은 프록시 변수는 Docker 가 **미리 정해 둔 빌드 인자**라 Dockerfile 에 `ARG` 를 적지 않아도 `--build-arg` 로 주면 `RUN` 에서 보입니다.',
     "cd /tmp/work/px\ndocker run --rm px:1 2>&1; docker history --no-trunc --format '{{.CreatedBy}}' px:1 | grep proxy\n"
     "PX=$(sed -n 's/^ENV http_proxy=\\([^ ]*\\) .*/\\1/p' Dockerfile); echo $PX\n"
     "sed -i '/^ENV http_proxy=/d' Dockerfile\n"
     "sed -i \"s#^docker build -q -t px:1 .#docker build -q --build-arg http_proxy=$PX --build-arg https_proxy=$PX -t px:1 .#\" build.sh\n"
     "cat Dockerfile build.sh\nsh build.sh && docker run --rm px:1\n"
     "! docker image inspect px:1 | grep proxy- && ! docker history --no-trunc px:1 | grep proxy- && echo 'no proxy in image'\n\n"
     "# Dockerfile 에 'ARG http_proxy' 를 적으면 RUN 기록에 'RUN |1 http_proxy=...' 로 남는다. 미리 정의된 프록시 인자는 적지 않아야 기록에서 빠진다\n"
     "# 프록시에 계정·비밀번호가 들어 있다면 빌드 인자가 아니라 빌드 시크릿(--secret)으로 넘긴다",
     S4,
     [chk('build.sh 로 빌드가 성공하고 이미지를 띄우면 앱이 성공한다',
          B4 + 'docker run --rm px:1 2>&1 | grep -qx "app: api.internal ok (libfoo-1.2)"'),
      chk('프록시 주소가 이미지 설정과 history 에 없다',
          B4 + 'p=$(cat /tmp/work/.px4) && docker image inspect px:1 >/dev/null 2>&1 && '
          '! docker image inspect px:1 | grep -qi "$p" && ! docker history --no-trunc px:1 | grep -qi "$p"')])

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    4: '''cd /tmp/work/px

# ENV 줄의 프록시 주소를 읽는다
cat Dockerfile build.sh

''' + EX + '''# Dockerfile 에서 ENV http_proxy 줄을 지우고, build.sh 의 docker build 에 같은 주소를 빌드 인자로 준다 (vi 로 열어 고쳐도 된다)
sed -i '/^ENV http_proxy/d' Dockerfile
sed -i 's#docker build -q#docker build -q --build-arg http_proxy=http://proxy-76.corp.example:3128 --build-arg https_proxy=http://proxy-76.corp.example:3128#' build.sh

# 다시 빌드해 앱이 성공하는지, 이미지에 프록시가 안 남았는지(아무것도 안 나옴) 본다
sh build.sh
docker run --rm px:1
docker image inspect px:1 | grep proxy-
docker history --no-trunc px:1 | grep proxy-

# http_proxy 같은 정해진 프록시 인자는 Dockerfile 에 ARG 로 적지 않아도 RUN 에 전달되고 기록에도 남지 않는다. ARG 로 적으면 RUN 기록에 남는다
# 프록시에 계정·비밀번호가 들어 있다면 빌드 인자가 아니라 빌드 시크릿(--secret)으로 넘긴다''',
})

if __name__ == '__main__':
    preview(b)
