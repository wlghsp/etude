import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1114: 도커 단원 32(컨테이너 다루기) 실습 5 — 1102 뒤에 둔다. 실습 4개(퀴즈 없음).
# 근거: 2026-12-07 Jiho "좋습니다. 진행"(약한 단원부터, 분야별 35% 쪽으로). 단원 32 는 실습 20%(743·488·1055·1100~1102).
#   번호 1100~1149 (코디네이터 배정).
# 샌드박스 docker(dind, docker 29.x, busybox 셸, jq·bash 없음).
# 비교한 세트(new_sets 와 backend/db/migrations·02_content_snapshot 을 모두 grep): 743, 488, 1055, 1100, 1101, 1102, 1056,
#   343(헬스 체크 달기·unhealthy 모으기), 187(헬스 체크·STOPSIGNAL 퀴즈), 498(--stop-signal·--stop-timeout), 228(volume rm in use), 551(볼륨 tar 백업),
#   520·528·532·748·755(채점에서만 .Mounts 를 읽음).
#   1차 리뷰(2026-12-07)에서 헬스 체크 달기·unhealthy 모으기(343), 멈춤 신호(498), 볼륨 백업·정리(228·551)가 겹친다는 지적을 받아 뺐다.
#   남긴 것: 느리게 뜨는 앱에 시작 유예(--health-start-period)를 주고 health_status 이벤트로 확인하기, 호스트 경로를 쓰기 가능하게 붙인 컨테이너 감사(.Mounts),
#   설정 하나만 바꿔 같은 설정으로 다시 만들기(inspect 로 옮기기), ps --format 으로 표 만들기.
# 이미지는 alpine:3.19 만 쓴다(busybox 에 httpd 애플릿이 없어 웹 서버는 nc -lk -e 로 만든다). 채점 명령 전체가 15초 안에 끝나야 한다(GRADE_TIMEOUT_MS).

def put(path, text):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"

PRE = ("docker rm -f -v $(docker ps -aq) >/dev/null 2>&1; docker volume rm $(docker volume ls -q) >/dev/null 2>&1; rm -rf /tmp/work /tmp/*.txt; mkdir -p /tmp/work; "
       "docker image inspect alpine:3.19 >/dev/null 2>&1 || docker pull -q alpine:3.19 >/dev/null 2>&1; true\n")

def setup(body):
    return PRE + put('/tmp/work/.s.sh', 'set -e\ncd /tmp/work\n' + body) + ' && sh /tmp/work/.s.sh; rc=$?; rm -f /tmp/work/.s.sh; exit $rc'

SRV = "#!/bin/sh\nread -r m p v\nprintf 'HTTP/1.0 200 OK\\r\\nContent-Length: 3\\r\\n\\r\\nok\\n'\n"
HCOPT = "--health-cmd 'wget -q -O /dev/null http://127.0.0.1:8080/health' --health-interval 1s --health-retries 2"
SLOWCMD = "-v /tmp/work/srv.sh:/srv.sh:ro alpine:3.19 sh -c 'sleep 4; exec nc -lk -p 8080 -e /srv.sh'"

b = SetBuilder(1114, '도커 컨테이너 다루기 손연습 5: 느리게 뜨는 앱의 헬스 체크 유예, 호스트 경로 마운트 감사, 설정 하나만 바꿔 다시 만들기, 표로 보기',
               '진짜 도커로 컨테이너를 운영합니다. 느리게 뜨는 앱이 시작하는 동안 unhealthy 경보를 내지 않게 헬스 체크에 시작 유예를 주고 이벤트로 확인하고, '
               '호스트의 비밀 폴더를 쓰기 가능하게 붙인 컨테이너를 찾고, 환경 변수 하나만 바꿔 나머지 설정은 그대로 다시 만들고, 원하는 칸만 뽑아 표로 봅니다.',
               'docker', '도커', 32, 0, '🩺',
               [{"title": "docker container run: --health-start-period", "url": "https://docs.docker.com/reference/cli/docker/container/run/"},
                {"title": "docker system events", "url": "https://docs.docker.com/reference/cli/docker/system/events/"},
                {"title": "Format command and log output", "url": "https://docs.docker.com/engine/cli/formatting/"}], 1114)
b.use_case = '헬스 체크 경보가 배포 때마다 울리거나, 누가 민감한 폴더를 붙였는지 찾거나, 띄운 명령이 남아 있지 않은 컨테이너를 다시 만들어야 할 때 직접 할 수 있어요.'

# 1 느리게 뜨는 앱에 시작 유예
S1 = setup(put('/tmp/work/srv.sh', SRV) + f'''
chmod +x /tmp/work/srv.sh
docker run -d --name web {HCOPT} {SLOWCMD} >/dev/null
sleep 6
''')
EVT = ("id=$(docker inspect -f '{{.Id}}' web) && c=$(docker inspect -f '{{.Created}}' web) && "
       "ev=$(docker events --since \"$c\" --until \"$(date +%s)\" --filter container=$id --filter event=health_status --format '{{.Action}}')")
b.nt('느리게 뜨는 앱이 시작할 때마다 unhealthy 가 되지 않게 하기',
     '`web` 은 뜨는 데 약 4초가 걸린 뒤 8080 포트에서 `/health` 에 답합니다. 헬스 체크는 1초마다, 2번 실패하면 unhealthy 인데, 그래서 **배포할 때마다 잠깐 unhealthy 가 되어 경보가 울립니다**. '
     '`docker events --since 1m --until 0s --filter container=web --filter event=health_status` 로 보면 `health_status: unhealthy` 뒤에 `healthy` 가 옵니다(`--until` 없이 부르면 새 이벤트를 계속 기다리니 Ctrl-C 로 끝냅니다).\n\n'
     '`web` 을 **같은 이름, 같은 이미지·명령·마운트, 같은 헬스 체크(명령·간격·재시도)** 로 다시 만들되, 시작하는 동안의 실패는 세지 않게 **시작 유예 시간을 5초 이상 30초 이하**로 주세요. '
     '다시 만든 `web` 은 시작하는 동안 **한 번도 unhealthy 가 되지 않고** healthy 가 되어야 합니다.\n\n'
     f'지금 명령: `docker run -d --name web {HCOPT} {SLOWCMD}`',
     '`--health-start-period 10s` 를 주면 그 시간 안의 실패는 재시도 횟수에 세지 않습니다(그 안에 한 번 성공하면 바로 healthy). '
     '상태가 바뀐 기록은 `docker events --since 시각 --until 시각 --filter event=health_status` 로 볼 수 있고, `--format "{{.Action}}"` 은 `health_status: healthy` 처럼 찍습니다.',
     f"docker events --since 1m --until 0s --filter container=web --filter event=health_status --format '{{{{.Action}}}}'\n"
     f"docker rm -f web\ndocker run -d --name web --health-start-period 10s {HCOPT} {SLOWCMD}\n"
     "sleep 6; docker inspect -f '{{.State.Health.Status}}' web\n"
     "docker events --since 1m --until 0s --filter container=web --filter event=health_status --format '{{.Action}}'\n\n"
     "# 유예 시간을 너무 길게 잡으면 시작하자마자 죽은 앱도 그 시간 동안 starting 으로 보인다. 평소 뜨는 시간보다 조금 길게 잡는다\n"
     "# docker 25 이상은 --health-start-interval 로 유예 기간에만 더 자주 확인해 더 빨리 healthy 가 되게 할 수 있다",
     S1,
     [chk('같은 헬스 체크에 시작 유예 5~30초가 있다',
          "[ \"$(docker inspect -f '{{json .Config.Healthcheck.Test}} {{json .Config.Healthcheck.Interval}} {{json .Config.Healthcheck.Retries}}' web 2>/dev/null)\" = "
          "'[\"CMD-SHELL\",\"wget -q -O /dev/null http://127.0.0.1:8080/health\"] 1000000000 2' ] && "
          "p=$(docker inspect -f '{{json .Config.Healthcheck.StartPeriod}}' web) && [ \"$p\" -ge 5000000000 ] && [ \"$p\" -le 30000000000 ]"),
      chk('같은 이미지·명령·마운트로 돌고, 한 번도 unhealthy 가 되지 않고 healthy 가 됐다',
          "[ \"$(docker inspect -f '{{.Config.Image}}|{{range .Config.Cmd}}{{.}}|{{end}}{{range .Mounts}}{{.Source}}:{{.Destination}}:{{.RW}}{{end}}' web)\" = "
          "'alpine:3.19|sh|-c|sleep 4; exec nc -lk -p 8080 -e /srv.sh|/tmp/work/srv.sh:/srv.sh:false' ] && "
          "k=0; until [ \"$(docker inspect -f '{{.State.Health.Status}}' web 2>/dev/null)\" = healthy ]; do k=$((k+1)); [ $k -ge 16 ] && exit 1; sleep 0.5; done; "
          + EVT + ' && ! echo "$ev" | grep -q unhealthy')])

# 2 호스트 경로를 쓰기 가능하게 붙인 컨테이너 감사
S2 = setup(r'''mkdir -p /tmp/work/secrets /tmp/work/public
echo k3y > /tmp/work/secrets/api.key
L='while :; do sleep 1; done'
pick() { [ $((RANDOM % 2)) = 0 ] && echo rw || echo ro; }
for n in billing ledger report audit export; do
  docker run -d --name $n -v /tmp/work/secrets:/run/secrets:$(pick) alpine:3.19 sh -c "$L" >/dev/null
done
docker run -d --name legacy-sync -v /tmp/work/secrets:/data alpine:3.19 sh -c "$L" >/dev/null
docker create --name old-tool -v /tmp/work/secrets:/s alpine:3.19 true >/dev/null
docker run -d --name web -v /tmp/work/public:/srv:rw alpine:3.19 sh -c "$L" >/dev/null
docker volume create secrets >/dev/null
docker run -d --name cache -v secrets:/run/secrets alpine:3.19 sh -c "$L" >/dev/null
''')
AUDIT = ("for c in $(docker ps -aq); do docker inspect -f '{{.Name}}{{range .Mounts}} {{.Type}}|{{.Source}}|{{.RW}}{{end}}' $c; done | "
         "awk '{ for (i = 2; i <= NF; i++) if ($i == \"bind|/tmp/work/secrets|true\") { sub(/^\\//, \"\", $1); print $1 } }' | sort")
b.nt('호스트의 비밀 폴더를 쓰기 가능하게 붙인 컨테이너 찾기',
     '보안 점검에서 호스트의 `/tmp/work/secrets` 폴더는 컨테이너에 **읽기 전용으로만** 붙여야 한다는 규칙이 생겼습니다. '
     '이 폴더를 **쓰기 가능하게(bind, 읽기 전용 아님)** 붙인 컨테이너를 상태와 상관없이(돌고 있는 것, 만들기만 한 것 포함) 모두 찾아, '
     '이름만 한 줄에 하나씩 **이름순으로** `/tmp/work/rw.txt` 에 적으세요.\n\n'
     '같은 이름의 **볼륨** `secrets` 를 붙인 것이나 다른 호스트 폴더를 붙인 것은 넣지 않습니다.',
     '`docker inspect -f "{{range .Mounts}}{{.Type}} {{.Source}} {{.Destination}} {{.RW}}{{end}}" 컨테이너` 가 마운트마다 종류(bind·volume), 호스트 쪽 경로, 컨테이너 쪽 경로, 쓰기 가능 여부를 보여 줍니다. '
     '`docker ps -aq` 로 모든 컨테이너를 돌며 확인하고, `{{.Name}}` 은 앞에 `/` 가 붙어 나옵니다. `-v 경로:경로` 처럼 `:ro` 를 안 붙이면 쓰기 가능입니다.',
     "for c in $(docker ps -aq); do docker inspect -f '{{.Name}}{{range .Mounts}} {{.Type}}|{{.Source}}|{{.RW}}{{end}}' $c; done\n"
     + AUDIT + " > /tmp/work/rw.txt\ncat /tmp/work/rw.txt\n\n"
     "# docker ps --filter volume= 는 볼륨 이름이나 마운트 대상 경로로 고르지만, 쓰기 가능 여부는 inspect 의 .Mounts 를 봐야 안다\n"
     "# 고칠 때는 :ro 로 다시 만든다. 쓰기가 꼭 필요하면 비밀은 폴더째 붙이지 말고 필요한 파일 하나만 붙인다",
     S2,
     [chk('쓰기 가능하게 붙인 컨테이너가 빠짐없이 이름순으로 있다',
          'w=$(' + AUDIT + '); echo "$w" | grep -qx legacy-sync && echo "$w" | grep -qx old-tool && [ "$(grep . /tmp/work/rw.txt 2>/dev/null)" = "$w" ]')])

# 3 환경 변수 하나만 바꿔 같은 설정으로 다시 만들기
S4 = setup(r'''docker volume create apidata >/dev/null
docker run --rm -v apidata:/data alpine:3.19 sh -c 'echo orders-2026 > /data/keep.txt'
docker run -d --name api --restart unless-stopped -p 18081:8080 -v apidata:/data --label team=pay --label tier=backend \
  -e DB_HOST=db-old.internal -e LOG_LEVEL=info -e POOL=20 alpine:3.19 sh -c 'while :; do sleep 1; done' >/dev/null
''')
INS = "docker inspect -f"
b.nt('환경 변수 하나만 바꾸고 나머지 설정은 그대로 다시 만들기',
     '`api` 컨테이너가 바라보는 DB 주소가 바뀌었습니다. 환경 변수는 실행 중에 바꿀 수 없어 컨테이너를 다시 만들어야 합니다. 그런데 처음 띄운 명령은 아무도 남겨 두지 않았습니다.\n\n'
     '`docker inspect` 로 지금 설정을 읽어, **`DB_HOST` 만 `db-new.internal` 로** 바꾸고 나머지(이름 `api`, 이미지·명령, 다른 환경 변수, 포트 공개, 볼륨, 라벨, 재시작 정책)는 그대로인 컨테이너로 다시 만드세요. '
     '볼륨의 데이터도 그대로여야 합니다.',
     '읽을 곳: 환경 변수 `{{.Config.Env}}`, 포트 `{{.HostConfig.PortBindings}}`, 마운트 `{{.Mounts}}`, 라벨 `{{.Config.Labels}}`, 재시작 정책 `{{.HostConfig.RestartPolicy.Name}}`, 명령 `{{.Config.Cmd}}`. '
     '`docker inspect -f "{{json .Config.Env}}" api` 처럼 json 으로 보면 읽기 쉽습니다. 이름 붙은 볼륨은 컨테이너를 지워도(`rm -f`, `-v` 없이) 남습니다.',
     "docker inspect -f '{{json .Config.Env}} {{json .HostConfig.PortBindings}} {{json .Config.Labels}} {{.HostConfig.RestartPolicy.Name}}' api\n"
     "docker inspect -f '{{range .Mounts}}{{.Name}}:{{.Destination}} {{end}}| {{json .Config.Cmd}}' api\n"
     "docker rm -f api\n"
     "docker run -d --name api --restart unless-stopped -p 18081:8080 -v apidata:/data --label team=pay --label tier=backend \\\n"
     "  -e DB_HOST=db-new.internal -e LOG_LEVEL=info -e POOL=20 alpine:3.19 sh -c 'while :; do sleep 1; done'\n"
     "docker exec api sh -c 'env | grep -E \"DB_HOST|POOL\"; cat /data/keep.txt'\n\n"
     "# 컨테이너는 다시 만들 수 있게 띄운다. 명령은 스크립트나 Compose 파일로 남겨 두고, 상태는 볼륨에 둔다\n"
     "# Env 에는 이미지가 정한 값(PATH 등)도 섞여 있다. 이미지 기본값은 다시 줄 필요가 없다",
     S4,
     [chk('DB_HOST 만 바뀌고 다른 환경 변수는 그대로다',
          f"e=$({INS} '{{{{range .Config.Env}}}}{{{{.}}}} {{{{end}}}}' api); echo \" $e\" | grep -q ' DB_HOST=db-new.internal ' && echo \" $e\" | grep -q ' LOG_LEVEL=info ' && echo \" $e\" | grep -q ' POOL=20 ' && ! echo \"$e\" | grep -q db-old"),
      chk('이미지·포트·볼륨·라벨·재시작 정책·명령이 그대로이고 돌고 있다',
          f"[ \"$({INS} '{{{{.Config.Image}}}} {{{{.HostConfig.RestartPolicy.Name}}}} {{{{.Config.Labels.team}}}} {{{{.Config.Labels.tier}}}} {{{{.State.Running}}}}' api)\" = 'alpine:3.19 unless-stopped pay backend true' ] && "
          f"{INS} '{{{{json .HostConfig.PortBindings}}}}' api | grep -q '\"8080/tcp\":\\[{{\"HostIp\":\"[^\"]*\",\"HostPort\":\"18081\"}}\\]' && "
          f"[ \"$({INS} '{{{{range .Mounts}}}}{{{{.Name}}}}:{{{{.Destination}}}} {{{{end}}}}' api)\" = 'apidata:/data ' ] && "
          f"[ \"$({INS} '{{{{range .Config.Cmd}}}}{{{{.}}}}|{{{{end}}}}' api)\" = 'sh|-c|while :; do sleep 1; done|' ]"),
      chk('볼륨의 데이터가 그대로다', '[ "$(docker exec api cat /data/keep.txt 2>/dev/null)" = orders-2026 ]')])


# 4 ps --format 으로 표
S6 = setup(r'''docker run -d --name pay-api --label team=pay alpine:3.19 sh -c 'while :; do sleep 1; done' >/dev/null
docker run --name pay-batch --label team=pay alpine:3.19 sh -c 'exit 3' || true
docker create --name pay-canary --label team=pay alpine:3.19 true >/dev/null
docker run -d --name pay-cron --label team=pay alpine:3.19 sh -c 'while :; do sleep 1; done' >/dev/null
docker pause pay-cron >/dev/null
docker run -d --name cart-api --label team=cart alpine:3.19 sh -c 'while :; do sleep 1; done' >/dev/null
docker run --name payroll --label team=hr alpine:3.19 true
''')
b.nt('팀 컨테이너를 원하는 칸만 뽑아 표로 만들기',
     '결제팀이 자기 컨테이너 현황을 표로 달라고 합니다. 라벨 **`team=pay`** 가 붙은 컨테이너를 **상태와 상관없이 모두**(멈춘 것, 만들기만 한 것 포함) 골라, '
     '한 줄에 `이름<탭>이미지<탭>상태` 를 적어 **이름순으로** `/tmp/work/pay.tsv` 에 저장하세요. 상태는 `running`, `exited`, `created`, `paused` 같은 한 단어입니다. 머리글 줄은 넣지 않습니다.\n\n'
     '예: `pay-api\\talpine:3.19\\trunning`',
     '`docker ps -a --filter label=team=pay` 로 고르고, `--format` 의 Go 템플릿으로 칸을 정합니다: `{{.Names}}`, `{{.Image}}`, `{{.State}}`(한 단어 상태, `{{.Status}}` 는 "Up 3 minutes" 같은 문장). '
     '탭은 템플릿 안에 `\\t` 로 씁니다. 이름이 `pay` 로 시작해도 라벨이 다른 컨테이너(`payroll`)는 빠져야 합니다.',
     "docker ps -a --filter label=team=pay --format '{{.Names}}\\t{{.Image}}\\t{{.State}}' | sort > /tmp/work/pay.tsv\ncat /tmp/work/pay.tsv\n\n"
     "# --format 'table {{.Names}}\\t{{.State}}' 처럼 table 을 앞에 붙이면 머리글과 칸 맞춤이 붙는다(사람이 볼 때)\n"
     "# 스크립트에서는 이름(--filter name=)보다 라벨로 고르는 편이 안전하다. 이름은 우연히 겹친다",
     S6,
     [chk('team=pay 컨테이너가 이름·이미지·상태로 이름순으로 다 있다',
          'w=$(docker ps -a --filter label=team=pay --format "{{.Names}}	{{.Image}}	{{.State}}" | sort); [ "$(echo "$w" | wc -l)" = 4 ] && [ "$(cat /tmp/work/pay.tsv 2>/dev/null)" = "$w" ]')])

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    2: '''# 모든 컨테이너의 마운트를 '이름 종류|호스트 경로|쓰기 가능' 모양으로 본다
docker inspect -f '{{.Name}}{{range .Mounts}} {{.Type}}|{{.Source}}|{{.RW}}{{end}}' $(docker ps -aq)

''' + EX + '''# 'bind|/tmp/work/secrets|true' 가 있는 줄의 이름만, 이름순으로 적는다
cat > /tmp/work/rw.txt <<'EOF'
audit
billing
export
legacy-sync
old-tool
EOF

# docker ps --filter volume= 는 볼륨 이름이나 마운트 대상 경로로 고르지만, 쓰기 가능 여부는 inspect 의 .Mounts 를 봐야 안다
# 고칠 때는 :ro 로 다시 만든다. 쓰기가 꼭 필요하면 비밀은 폴더째 붙이지 말고 필요한 파일 하나만 붙인다''',
})

if __name__ == '__main__':
    preview(b)
