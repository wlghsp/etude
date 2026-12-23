import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1263: 도커 단원 32(컨테이너 다루기) 실습 9 — 1146 뒤에 둔다. 실습 4개(퀴즈 없음).
# 근거: 2026-12-15 Jiho "작업 계속 진행하자" / "병렬로 에이전트 돌려서 작업량을 늘려줘"(코디네이터 전달). 단원 32 는 실습 25.6%.
# 비교한 세트(new_sets·migrations·02_content_snapshot 을 명령과 한국어 표현으로 grep): 단원 32 전부(퀴즈 171·244·191·249·195·250·199·251·203·252,
#   실습 743·488·1055·1100·1101·1102·1114·1135·1140·1146), 498(--sysctl·--log-opt 실습), 554(log-opt·stats·ps -s), 340(제한·보안 퀴즈), 796(cp -L 은 리눅스 cp),
#   1250~1258(새로 쓴 세트, 도커 단원 32 없음).
#   겹치지 않게: (1) --tmpfs 는 기본이 noexec 라 거기 복사한 실행 파일이 Permission denied(126) → --tmpfs 경로:exec — 1102 는 read-only+tmpfs 띄우기,
#   1140 은 tmpfs 에 docker cp, 둘 다 noexec 없음, (2) 그룹만 읽을 수 있는 호스트 비밀 파일을 -u 1000:1000 그대로 --group-add 로 읽기 — 195 퀴즈에 옵션 개념만, 실습 없음,
#   (3) docker cp 로 꺼낸 것이 심볼릭 링크뿐 → -L 과 "폴더/." — 743·1140 의 cp 는 링크를 다루지 않음(follow-link 를 쓰는 곳 없음),
#   (4) docker cp 로 넣은 파일은 원본의 UID 를 그대로 가져가 root 가 아닌 앱이 못 쓴다 → cp -a 또는 exec -u 0 chown — cp 의 주인 문제를 다루는 세트 없음.
#   검토했지만 뺀 것: OOMKilled·memory-swap(743), stats(1101), export/import(퀴즈·실습), label prune(1100), log-opt 회전(554·498), --sysctl(498 실습),
#   --pid 공유 디버그(1055), cap-drop·--user(1102), attach 분리 키·sig-proxy(손 입력이라 채점 어려움).
# 샌드박스 docker(dind, docker 29.x, busybox 셸, alpine:3.19 만 씀). 2026-12-15 클라우드 dind(dt-b)에서 확인:
#   --tmpfs 와 --mount type=tmpfs 모두 mount 옵션에 noexec 가 붙고 거기 둔 #! 스크립트 실행은 Permission denied(rc 126), sh 파일 로 읽히는 것은 된다,
#   --tmpfs /경로:exec 이면 noexec 가 빠진다(HostConfig.Tmpfs 에 {"/경로":"exec"}),
#   -u 1000 만 주면 gid 0, --group-add 77 이면 groups 에 77 이 더해지고 그룹 읽기 권한(640) 파일을 읽는다,
#   docker cp 컨테이너:링크 는 링크만 꺼내고(-L 이면 대상 파일), 경로 중간의 링크는 따라간다. "링크폴더/" 는 대상 폴더 내용을 꺼낸다,
#   docker cp 호스트→컨테이너는 원본의 UID:GID 를 그대로 남기고(root 원본이면 0:0), -a 는 컨테이너 사용자(Config.User 1000:1000)의 UID:GID 로 바꾼다.
#   이 dind 의 docker exec 셸은 umask 0000 이라 setup 은 권한을 chmod 로 못 박는다. 정답 값은 /tmp/work/.* (위협 모델 안).

def put(path, text):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"

PRE = ("docker rm -f -v $(docker ps -aq) >/dev/null 2>&1; docker rmi -f plughost:1 indexer:1 >/dev/null 2>&1; "
       "rm -rf /tmp/work /srv/billing; mkdir -p /tmp/work; "
       "docker image inspect alpine:3.19 >/dev/null 2>&1 || docker pull -q alpine:3.19 >/dev/null 2>&1; true\n")

def setup(body):
    return PRE + put('/tmp/work/.s.sh', 'set -e\ncd /tmp/work\numask 022\n' + body) + ' && sh /tmp/work/.s.sh; rc=$?; rm -f /tmp/work/.s.sh; exit $rc'

def rnd(v):
    return f"{v}=$(od -An -N4 -tu4 /dev/urandom | tr -d ' ')"

b = SetBuilder(1263, '도커 컨테이너 다루기 손연습 9: tmpfs 에서 실행이 안 되는 플러그인, 그룹으로만 읽는 비밀 파일, 링크만 꺼낸 docker cp, docker cp 로 넣은 파일의 주인',
               '진짜 도커로 컨테이너를 운영합니다. tmpfs 에 둔 실행 파일이 왜 안 도는지 찾아 고치고, 사용자를 바꾸지 않고 그룹 권한으로 비밀 파일을 읽히고, '
               '심볼릭 링크로 된 설정과 릴리스 폴더를 실제 파일로 꺼내고, docker cp 로 넣은 폴더에 root 가 아닌 앱이 쓸 수 있게 합니다.',
               'docker', '도커', 32, 0, '🔐',
               [{"title": "docker container run (--tmpfs, --group-add)", "url": "https://docs.docker.com/reference/cli/docker/container/run/"},
                {"title": "tmpfs mounts", "url": "https://docs.docker.com/engine/storage/tmpfs/"},
                {"title": "docker container cp", "url": "https://docs.docker.com/reference/cli/docker/container/cp/"}], 1263)
b.use_case = 'tmpfs 에 둔 실행 파일이 Permission denied 로 안 돌거나, 사용자를 그대로 두고 그룹으로 비밀 파일을 읽혀야 하거나, docker cp 로 링크만 꺼냈거나, 넣은 파일을 앱이 못 쓸 때 직접 할 수 있어요.'

# 1 tmpfs 는 기본이 noexec
START1 = '''#!/bin/sh
# 플러그인을 메모리(/run/plugins)로 옮겨 실행한다
cp /opt/plugins/* /run/plugins/
chmod 755 /run/plugins/agent
exec /run/plugins/agent
'''
AGENT1 = '''#!/bin/sh
trap 'exit 0' TERM
echo "agent up token=$PLUGIN_TOKEN"
while :; do date +%s > /run/plugins/beat; sleep 1; done
'''
S1 = setup(rnd('TOK') + r'''
echo "$TOK" > /tmp/work/.tok1
mkdir -p q1/img && cd q1/img
''' + put('start.sh', START1) + '\n' + put('agent', AGENT1) + r'''
chmod 755 start.sh agent
printf 'FROM alpine:3.19\nCOPY start.sh /app/start.sh\nCOPY agent /opt/plugins/agent\nENTRYPOINT ["/app/start.sh"]\n' > Dockerfile
docker build -q -t plughost:1 . >/dev/null
cd /tmp/work
docker run -d --name plughost --read-only --tmpfs /run/plugins -e PLUGIN_TOKEN=$TOK plughost:1 >/dev/null
i=0; while [ "$(docker inspect -f '{{.State.Status}}' plughost)" != exited ]; do i=$((i+1)); [ $i -lt 50 ]; sleep 0.2; done''')

b.nt('tmpfs 로 옮긴 플러그인이 Permission denied 로 안 도는 컨테이너',
     '`plughost` 컨테이너는 루트 파일 시스템을 읽기 전용(`--read-only`)으로 두고, 시작할 때 이미지 안의 플러그인을 메모리 폴더 `/run/plugins`(`--tmpfs`)로 옮겨 실행합니다. '
     '그런데 켜자마자 끝나 버립니다. 플러그인 파일은 `chmod 755` 까지 했는데도요.\n\n'
     '`plughost` 가 플러그인 에이전트를 띄운 채 계속 돌게 하세요(로그에 `agent up token=...`).\n'
     '- 루트 파일 시스템은 계속 읽기 전용이어야 합니다.\n'
     '- `/run/plugins` 는 계속 tmpfs(메모리)여야 합니다. 플러그인 사본이 디스크나 볼륨에 남으면 안 됩니다.\n'
     '- 이미지(`plughost:1`)와 엔트리포인트·명령, 환경 변수 `PLUGIN_TOKEN` 은 그대로 두세요.',
     '`docker logs plughost` 와 `docker inspect -f \'{{.State.ExitCode}}\' plughost` 를 보세요. 126 은 "찾았지만 실행할 수 없다" 입니다. '
     '같은 tmpfs 를 붙인 임시 컨테이너에서 `docker run --rm --tmpfs /run/plugins alpine:3.19 grep /run/plugins /proc/mounts` 로 마운트 옵션을 보세요. '
     '실행 권한(x)이 있어도 파일 시스템이 실행을 막을 수 있습니다. `--tmpfs` 는 `경로:옵션,옵션` 형식으로 마운트 옵션을 받습니다. '
     '마운트 옵션은 실행 중에 바꿀 수 없으니 같은 설정으로 다시 만들어야 합니다(`docker inspect` 로 지금 설정을 먼저 확인하세요).',
     "docker logs plughost                          # /app/start.sh: exec: line 5: /run/plugins/agent: Permission denied\n"
     "docker inspect -f '{{.State.ExitCode}} {{json .HostConfig.Tmpfs}} {{.HostConfig.ReadonlyRootfs}}' plughost\n"
     "docker run --rm --tmpfs /run/plugins alpine:3.19 grep /run/plugins /proc/mounts   # ... noexec ...\n"
     "tok=$(docker inspect -f '{{range .Config.Env}}{{println .}}{{end}}' plughost | sed -n 's/^PLUGIN_TOKEN=//p')\n"
     "docker rm plughost\n"
     "docker run -d --name plughost --read-only --tmpfs /run/plugins:exec -e PLUGIN_TOKEN=$tok plughost:1\n"
     "sleep 2; docker logs plughost; docker exec plughost grep /run/plugins /proc/mounts\n\n"
     "# --tmpfs 와 --mount type=tmpfs 는 기본으로 noexec(그리고 nosuid, nodev)로 붙는다. #! 스크립트도 바이너리도 실행되지 않는다\n"
     "# 'sh /run/plugins/agent' 처럼 셸이 파일을 읽게 하면 noexec 를 비껴가지만, 바이너리 플러그인에는 통하지 않고 이미지의 엔트리포인트를 바꾸게 된다\n"
     "# 볼륨이나 쓰기 가능한 루트로 바꾸면 실행은 되지만 플러그인 사본이 디스크에 남는다",
     S1,
     [chk('plughost 가 돌고 있고 이번 실행에서 에이전트가 떴다',
          '[ "$(docker inspect -f "{{.State.Running}}" plughost 2>/dev/null)" = true ] || exit 1; t=$(cat /tmp/work/.tok1); '
          'i=0; until docker logs plughost 2>&1 | grep -qx "agent up token=$t"; do i=$((i+1)); [ $i -gt 20 ] && exit 1; sleep 0.25; done; '
          'docker exec plughost test -s /run/plugins/beat'),
      chk('루트는 읽기 전용이고 /run/plugins 는 실행을 막지 않는 tmpfs 다',
          '[ "$(docker inspect -f "{{.HostConfig.ReadonlyRootfs}}" plughost 2>/dev/null)" = true ] || exit 1; '
          'm=$(docker exec plughost awk \'$2=="/run/plugins"{print $3" "$4}\' /proc/mounts); '
          'case "$m" in "tmpfs "*) ;; *) exit 1;; esac; case "$m" in *noexec*) exit 1;; esac; '
          '[ -z "$(docker inspect -f "{{range .Mounts}}{{if ne .Type \\"tmpfs\\"}}{{.Destination}} {{end}}{{end}}" plughost | grep -w /run/plugins)" ]'),
      chk('이미지·엔트리포인트·명령·PLUGIN_TOKEN 은 그대로다',
          '[ "$(docker inspect -f "{{.Config.Image}} {{json .Config.Entrypoint}} {{json .Config.Cmd}}" plughost 2>/dev/null)" = '
          '"plughost:1 $(docker image inspect -f "{{json .Config.Entrypoint}} {{json .Config.Cmd}}" plughost:1)" ] || exit 1; '
          'docker inspect -f "{{range .Config.Env}}{{println .}}{{end}}" plughost | grep -qx "PLUGIN_TOKEN=$(cat /tmp/work/.tok1)"')])

# 2 그룹으로만 읽을 수 있는 비밀 파일과 --group-add
APP2 = '''while :; do
  if p=$(cat /run/secrets/db.pass 2>/dev/null); then
    echo "ok $(echo "$p" | md5sum | cut -c1-32) $(date +%s)" > /out/.status && mv /out/.status /out/status
  else
    echo "cannot read /run/secrets/db.pass" >&2
  fi
  sleep 1
done'''
S2 = setup(rnd('PW') + r'''
G=$(( $(od -An -N2 -tu2 /dev/urandom | tr -d ' ') % 50000 + 2000 ))
mkdir -p /srv/billing/secret /srv/billing/out
echo "pw-$PW" > /srv/billing/secret/db.pass
chown -R 0:$G /srv/billing/secret; chmod 750 /srv/billing/secret; chmod 640 /srv/billing/secret/db.pass
chown 1000:1000 /srv/billing/out; chmod 755 /srv/billing/out
echo "pw-$PW" | md5sum | cut -c1-32 > /tmp/work/.md52
stat -c '%u %g %a' /srv/billing/secret /srv/billing/secret/db.pass > /tmp/work/.perm2
md5sum /srv/billing/secret/db.pass > /tmp/work/.sum2
''' + put('/tmp/work/.app2', APP2) + r'''
docker run -d --name billing -u 1000:1000 --restart unless-stopped \
  -v /srv/billing/secret:/run/secrets:ro -v /srv/billing/out:/out alpine:3.19 sh -c "$(cat /tmp/work/.app2)" >/dev/null
rm -f /tmp/work/.app2''')

b.nt('사용자는 그대로 두고 그룹 권한으로 비밀 파일 읽히기',
     '`billing` 컨테이너는 `-u 1000:1000` 으로 돌며 호스트의 `/srv/billing/secret/db.pass` 를 `/run/secrets` 로 읽기 전용으로 붙여 읽습니다. '
     '읽으면 `/srv/billing/out/status` 에 `ok ...` 를 매초 씁니다. 그런데 로그에는 `cannot read /run/secrets/db.pass` 만 찍힙니다.\n\n'
     '보안 팀은 비밀 파일을 **특정 그룹만** 읽을 수 있게 해 두었습니다. 다음을 지키며 `billing` 이 비밀을 읽게 하세요.\n'
     '- 호스트의 `/srv/billing/secret` 폴더와 `db.pass` 의 주인·그룹·권한·내용은 바꾸지 마세요.\n'
     '- 앱은 계속 UID 1000, **기본 그룹 1000** 으로 돌아야 합니다. 다른 팀의 수집기가 그룹 1000 으로 `/srv/billing/out` 의 파일을 읽기 때문입니다.\n'
     '- 두 볼륨(비밀은 읽기 전용)과 재시작 정책 `unless-stopped` 는 그대로 두세요.',
     '`ls -ln /srv/billing/secret` 과 `ls -lnd /srv/billing/secret` 으로 주인과 그룹 번호, 권한을 보세요. '
     '`docker exec billing id` 로 앱이 어떤 그룹에 속해 있는지 보고 비교하세요. '
     '기본 그룹을 바꾸면(`-u 1000:그룹`) 앱이 만드는 파일의 그룹도 바뀝니다. 기본 그룹은 그대로 두고 **보조 그룹만 더하는** `docker run` 옵션이 있습니다. '
     '보조 그룹은 실행 중에 바꿀 수 없으니 같은 설정으로 다시 만들어야 합니다. 명령은 `docker inspect -f \'{{json .Config.Cmd}}\' billing` 으로 볼 수 있습니다.',
     "docker logs --tail 2 billing\n"
     "ls -lnd /srv/billing/secret; ls -ln /srv/billing/secret      # root:<그룹번호>, 750 / 640\n"
     "docker exec billing id                                       # uid=1000 gid=1000 groups=1000\n"
     "g=$(stat -c %g /srv/billing/secret/db.pass)\n"
     "docker inspect -f '{{index .Config.Cmd 2}}' billing > /tmp/work/app2.sh   # sh -c 뒤의 스크립트\n"
     "docker rm -f billing\n"
     "docker run -d --name billing -u 1000:1000 --group-add $g --restart unless-stopped \\\n"
     "  -v /srv/billing/secret:/run/secrets:ro -v /srv/billing/out:/out alpine:3.19 sh -c \"$(cat /tmp/work/app2.sh)\"\n"
     "sleep 2; docker exec billing id; ls -ln /srv/billing/out; cat /srv/billing/out/status\n\n"
     "# -u 1000:$g 로 기본 그룹을 바꿔도 읽히지만, status 파일의 그룹이 $g 가 되어 그룹 1000 인 수집기가 못 읽게 될 수 있다\n"
     "# chmod 644 로 풀면 모든 사용자가 비밀을 읽게 된다\n"
     "# -u 에 UID 만 주면(-u 1000) 기본 그룹은 0(root)이 된다. 그룹을 늘 명시하는 편이 안전하다",
     S2,
     [chk('billing 이 1000:1000 으로 돌며 비밀을 읽어 상태를 쓴다',
          '[ "$(docker inspect -f "{{.State.Running}} {{.Config.User}}" billing 2>/dev/null)" = "true 1000:1000" ] || exit 1; '
          'f=/srv/billing/out/status; e=$(cat /tmp/work/.md52); for i in 1 2 3 4 5 6 7 8 9 10 11 12 13 14 15 16; do '
          'if [ -f $f ] && [ "$(stat -c "%u %g" $f)" = "1000 1000" ]; then set -- $(cat $f); '
          '[ "$1 $2" = "ok $e" ] && [ $(( $(date +%s) - ${3:-0} )) -le 3 ] && exit 0; fi; sleep 0.4; done; exit 1'),
      chk('비밀 폴더와 파일의 주인·그룹·권한·내용은 그대로다',
          '[ "$(stat -c "%u %g %a" /srv/billing/secret /srv/billing/secret/db.pass 2>/dev/null)" = "$(cat /tmp/work/.perm2)" ] && md5sum -c -s /tmp/work/.sum2'),
      chk('두 볼륨(비밀은 읽기 전용)과 재시작 정책이 그대로다',
          '[ "$(docker inspect -f "{{.HostConfig.RestartPolicy.Name}}" billing 2>/dev/null)" = unless-stopped ] || exit 1; '
          'm=$(docker inspect -f "{{range .Mounts}}{{.Source}}:{{.Destination}}:{{.RW}} {{end}}" billing); '
          'echo " $m " | grep -q " /srv/billing/secret:/run/secrets:false " && echo " $m " | grep -q " /srv/billing/out:/out:true "')])

# 3 docker cp 로 링크만 꺼낸 백업
S3 = setup(rnd('R') + r'''
V1="2026.11.$(( R % 20 + 1 ))"; V2="2026.12.$(( R / 20 % 9 + 1 ))"
cat > /tmp/work/.mk3 <<EOF
set -e
for v in $V1 $V2; do
  mkdir -p /srv/cms/releases/\$v/static
  printf 'version: %s\ndb_host: db-%s.internal\ncache_ttl: %s\n' \$v \$(od -An -N2 -tu2 /dev/urandom | tr -d ' ') \$(od -An -N1 -tu1 /dev/urandom | tr -d ' ') > /srv/cms/releases/\$v/config.yml
  head -c 2048 /dev/urandom > /srv/cms/releases/\$v/app.bin
  echo "<h1>cms \$v \$(od -An -N4 -tu4 /dev/urandom | tr -d ' ')</h1>" > /srv/cms/releases/\$v/static/index.html
done
ln -s releases/$V2 /srv/cms/current
ln -s /srv/cms/current/config.yml /etc/cms.yml
EOF
docker run -d --name cms alpine:3.19 sh -c "$(cat /tmp/work/.mk3); trap 'exit 0' TERM; while :; do sleep 1; done" >/dev/null
rm -f /tmp/work/.mk3
i=0; until docker exec cms test -L /etc/cms.yml 2>/dev/null; do i=$((i+1)); [ $i -lt 50 ]; sleep 0.2; done
echo "$V2" > /tmp/work/.ver3
docker exec cms md5sum /srv/cms/releases/$V2/config.yml | cut -c1-32 > /tmp/work/.cfg3
docker exec cms sh -c "cd /srv/cms/releases/$V2 && find . -type f | sort | xargs md5sum" > /tmp/work/.rel3
docker inspect -f '{{.Id}}' cms > /tmp/work/.id3
mkdir -p /tmp/work/q3/backup
docker cp cms:/etc/cms.yml /tmp/work/q3/backup/ 2>/dev/null''')

b.nt('docker cp 로 꺼낸 백업이 링크뿐일 때',
     '`cms` 컨테이너의 설정 `/etc/cms.yml` 과 지금 쓰는 릴리스 폴더 `/srv/cms/current` 를 호스트로 백업하려고 합니다. '
     '동료가 `docker cp cms:/etc/cms.yml /tmp/work/q3/backup/` 로 꺼내 두었다는데, 막상 열어 보면 내용이 없다고 합니다.\n\n'
     '`/tmp/work/q3/backup/` 아래에 다음을 만드세요.\n'
     '1. `cms.yml` — 컨테이너가 지금 읽는 설정 내용을 가진 **보통 파일**(링크가 아님)\n'
     '2. `release/` — `/srv/cms/current` 가 가리키는 릴리스의 파일이 모두 들어 있는 **실제 폴더**(링크가 아님, 하위 폴더까지)\n'
     '3. `release.txt` — 지금 쓰는 릴리스 이름(`releases/` 아래 폴더 이름) 한 줄\n\n'
     '`cms` 컨테이너 안의 링크와 파일은 바꾸지 마세요.',
     '`docker exec cms ls -l /etc/cms.yml /srv/cms /srv/cms/releases` 로 무엇이 링크이고 어디를 가리키는지 보세요. '
     '꺼낸 파일은 `ls -l` 로 확인하세요. `docker cp` 는 원본 경로의 **마지막 이름**이 심볼릭 링크면 링크 자체를 꺼냅니다. '
     '링크가 가리키는 대상을 꺼내는 옵션이 있습니다(`docker cp --help`). 폴더는 원본 경로 끝에 `/.` 을 붙이면 "그 폴더의 내용" 이 됩니다. '
     '대상 폴더가 이미 있으면 그 안에 원본 이름으로 들어가니, 결과 위치를 `ls -R` 로 확인하세요.',
     "docker exec cms ls -l /etc/cms.yml /srv/cms           # /etc/cms.yml -> /srv/cms/current/config.yml, current -> releases/<이름>\n"
     "cd /tmp/work/q3/backup\n"
     "rm -f cms.yml; docker cp -L cms:/etc/cms.yml cms.yml   # -L(--follow-link): 링크가 가리키는 파일을 꺼낸다. 먼저 받은 끊긴 링크를 지우지 않으면 그 링크를 따라가려다 실패한다\n"
     "rm -rf release; mkdir release; docker cp cms:/srv/cms/current/. release   # 끝의 /. 으로 링크 대상 폴더의 내용을 꺼낸다\n"
     "docker exec cms readlink /srv/cms/current | sed 's|.*/||' > release.txt\n"
     "ls -l; ls -lR release; cat cms.yml release.txt\n\n"
     "# docker cp cms:/srv/cms/current release 는 release 라는 링크(-> releases/<이름>)만 만든다. 호스트에는 그 경로가 없어 비어 보인다\n"
     "# 경로 중간의 링크(current/...)는 컨테이너 안에서 따라가므로 docker cp cms:/srv/cms/current/config.yml . 은 실제 파일을 꺼낸다\n"
     "# 폴더 안에 든 링크는 -L 이어도 링크로 남는다. -L 은 원본 경로의 마지막 이름에만 적용된다",
     S3,
     [chk('cms.yml 이 보통 파일이고 지금 쓰는 설정과 내용이 같다',
          'f=/tmp/work/q3/backup/cms.yml; [ -f $f ] && [ ! -L $f ] && [ "$(md5sum < $f | cut -c1-32)" = "$(cat /tmp/work/.cfg3)" ]'),
      chk('release 가 실제 폴더이고 지금 릴리스의 파일이 모두 같다',
          'd=/tmp/work/q3/backup/release; [ -d $d ] && [ ! -L $d ] && [ "$(cd $d && find . -type f | sort | xargs md5sum)" = "$(cat /tmp/work/.rel3)" ]'),
      chk('release.txt 에 지금 릴리스 이름을 적었다',
          '[ -f /tmp/work/q3/backup/release.txt ] && [ "$(sed "s/[[:space:]]*$//" /tmp/work/q3/backup/release.txt | grep -v "^$")" = "$(cat /tmp/work/.ver3)" ]'),
      chk('cms 컨테이너의 링크는 그대로다',
          '[ "$(docker inspect -f "{{.Id}} {{.State.Running}}" cms 2>/dev/null)" = "$(cat /tmp/work/.id3) true" ] && '
          '[ "$(docker exec cms readlink /srv/cms/current) $(docker exec cms readlink /etc/cms.yml)" = "releases/$(cat /tmp/work/.ver3) /srv/cms/current/config.yml" ]')])

# 4 docker cp 로 넣은 폴더의 주인
APP4 = '''trap 'exit 0' TERM
while :; do
  for d in /data/queue/*/; do
    [ -f "$d/input.txt" ] || continue
    [ -f "$d/result.txt" ] && continue
    if touch "$d/.r" 2>/dev/null; then
      { wc -l < "$d/input.txt" | tr -d ' '; md5sum < "$d/input.txt" | cut -c1-32; } > "$d/.r" && mv "$d/.r" "$d/result.txt" && echo "done $d"
    else
      echo "cannot write in $d" >&2
    fi
  done
  sleep 1
done'''
S4 = setup(rnd('A') + '\n' + rnd('B') + r'''
JA="job-$(( A % 9000 + 1000 ))"; JB="job-$(( B % 9000 + 1000 ))"; [ "$JA" != "$JB" ] || JB="$JB-b"
mkdir -p q4/stage/$JA q4/$JB
seq $(( A % 40 + 5 )) | sed "s/^/row-$A-/" > q4/stage/$JA/input.txt
seq $(( B % 40 + 5 )) | sed "s/^/row-$B-/" > q4/$JB/input.txt
chmod 755 q4/stage/$JA q4/$JB; chmod 644 q4/stage/$JA/input.txt q4/$JB/input.txt
for j in stage/$JA $JB; do echo "$(wc -l < q4/$j/input.txt | tr -d ' ') $(md5sum < q4/$j/input.txt | cut -c1-32)"; done > /tmp/work/.exp4
echo "$JA $JB" > /tmp/work/.jobs4
''' + put('/tmp/work/.app4', APP4) + r'''
mkdir -p q4img && printf 'FROM alpine:3.19\nRUN mkdir -p /data/queue && chown 1000:1000 /data/queue\nUSER 1000:1000\n' > q4img/Dockerfile
docker build -q -t indexer:1 q4img >/dev/null; rm -rf q4img
docker run -d --name indexer indexer:1 sh -c "$(cat /tmp/work/.app4)" >/dev/null
rm -f /tmp/work/.app4
i=0; until docker exec indexer test -d /data/queue 2>/dev/null; do i=$((i+1)); [ $i -lt 50 ]; sleep 0.2; done
docker cp q4/stage/$JA indexer:/data/queue/
rm -rf q4/stage
echo "$A$B" > /tmp/work/.tk4; docker exec -u 0 indexer sh -c "echo $A$B > /data/queue/$JA/.ticket"
docker inspect -f '{{.Id}}' indexer > /tmp/work/.id4''')

b.nt('docker cp 로 넣은 작업 폴더를 앱이 못 쓴다',
     '`indexer` 컨테이너는 UID 1000 으로 돌며 `/data/queue/<작업>/input.txt` 를 읽어 같은 폴더에 `result.txt` 를 만듭니다. '
     '동료가 아까 `docker cp` 로 작업 하나를 넣었는데 결과가 나오지 않고, 로그에는 `cannot write in ...` 만 찍힙니다.\n\n'
     '1. 이미 들어가 있는 작업은 **다시 넣지 말고** 처리되게 하세요.\n'
     '2. 호스트의 `/tmp/work/q4/` 아래에 있는 새 작업 폴더도 `/data/queue/` 에 넣어 처리되게 하세요.\n\n'
     '`indexer` 는 다시 만들지 말고, 앱 사용자(UID 1000)도 그대로 두세요. `result.txt` 는 앱이 만들게 하세요.',
     '`docker logs indexer` 와 `docker exec indexer ls -lnR /data/queue`, `docker exec indexer id` 를 비교하세요. '
     '`docker cp` 로 컨테이너에 넣은 파일은 호스트 원본의 UID·GID 를 그대로 가집니다(`ls -ln /tmp/work/q4`). '
     '`docker cp --help` 에서 넣는 파일의 주인을 컨테이너 사용자에 맞추는 옵션을 찾아보세요. '
     '이미 들어간 것은 `docker exec -u 0 ...` 으로 root 로 들어가 주인을 바꿀 수 있습니다.',
     "docker logs --tail 3 indexer; docker exec indexer id; docker exec indexer ls -lnR /data/queue   # 0 0 으로 들어가 있다\n"
     "ls -lnR /tmp/work/q4                                                # 호스트에서 root(0:0)가 만든 폴더\n"
     "old=$(docker exec indexer ls /data/queue | head -1)\n"
     "docker exec -u 0 indexer chown -R 1000:1000 /data/queue/$old     # 이미 들어간 것은 주인만 바꾼다\n"
     "new=$(ls /tmp/work/q4 | head -1)\n"
     "docker cp -a /tmp/work/q4/$new indexer:/data/queue/              # -a: 컨테이너 사용자(1000:1000)의 주인으로 넣는다\n"
     "sleep 2; docker exec indexer ls -lnR /data/queue; docker logs --tail 2 indexer\n\n"
     "# docker cp 는 tar 로 옮기며 원본 UID·GID 를 그대로 쓴다. 호스트에서 root 가 만든 파일이면 컨테이너 안에서도 0:0 이다\n"
     "# -a(--archive)는 컨테이너의 Config.User 에 맞춰 주인을 바꾼다. -u 1000 처럼 UID 만 있으면 그룹은 0 이 된다\n"
     "# chmod 777 로도 쓰게는 되지만, 누구나 쓸 수 있는 폴더가 남는다",
     S4,
     [chk('이미 들어가 있던 작업을 앱이 처리했다',
          'set -- $(cat /tmp/work/.jobs4); e=$(sed -n 1p /tmp/work/.exp4); f=/data/queue/$1/result.txt; '
          'i=0; until [ "$(docker exec indexer sh -c "stat -c %u $f && cat $f" 2>/dev/null | tr "\\n" " ")" = "1000 $e " ]; do i=$((i+1)); [ $i -gt 5 ] && exit 1; sleep 0.5; done'),
      chk('이미 들어가 있던 작업은 다시 넣지 않았다(그 폴더에만 있던 표식이 그대로다)',
          'set -- $(cat /tmp/work/.jobs4); [ "$(docker exec indexer cat /data/queue/$1/.ticket 2>/dev/null)" = "$(cat /tmp/work/.tk4)" ]'),
      chk('새 작업을 넣었고 앱이 처리했다',
          'set -- $(cat /tmp/work/.jobs4); e=$(sed -n 2p /tmp/work/.exp4); f=/data/queue/$2/result.txt; '
          'i=0; until [ "$(docker exec indexer sh -c "stat -c %u $f && cat $f" 2>/dev/null | tr "\\n" " ")" = "1000 $e " ]; do i=$((i+1)); [ $i -gt 5 ] && exit 1; sleep 0.5; done'),
      chk('indexer 는 같은 컨테이너로 UID 1000 으로 돈다',
          '[ "$(docker inspect -f "{{.Id}} {{.State.Running}} {{.Config.User}}" indexer 2>/dev/null)" = "$(cat /tmp/work/.id4) true 1000:1000" ] && '
          '[ "$(docker exec indexer id -u)" = 1000 ]')])

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    1: '''# 실행이 막혔다. 권한 비트가 아니라 붙이는 방식이 문제다
docker logs plughost

# 지금 설정을 읽는다
docker inspect -f '{{json .HostConfig.Tmpfs}} {{.HostConfig.ReadonlyRootfs}} {{.Config.Env}}' plughost

# --tmpfs 로 붙인 폴더에는 noexec(실행 금지)가 붙어 있다
docker run --rm --tmpfs /run/plugins alpine:3.19 grep /run/plugins /proc/mounts

''' + EX + '''# 같은 설정에 :exec 만 더해 다시 만든다
docker rm plughost
docker run -d --name plughost --read-only --tmpfs /run/plugins:exec -e PLUGIN_TOKEN=614834608 plughost:1
sleep 2
docker logs plughost

# --tmpfs 와 --mount type=tmpfs 는 기본으로 noexec(그리고 nosuid, nodev)로 붙는다. #! 스크립트도 바이너리도 실행되지 않는다
# 볼륨이나 쓰기 가능한 루트로 바꾸면 실행은 되지만 플러그인 사본이 디스크에 남는다''',
})

if __name__ == '__main__':
    preview(b)
