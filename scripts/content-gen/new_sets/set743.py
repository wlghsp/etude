import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 743 도커 컨테이너 다루기 실전 상황: 파일 복사 규칙·로그 스트림·ps 필터·OOM 판별·자원 한도 변경·볼륨 정리 (단원 32 "컨테이너 다루기" 의 손연습)
# 비교한 기존 세트(도커 전 단원, 터미널+퀴즈): 5, 40, 77, 137, 238 (docker run 기본), 97·519~521·529·531 (문제 해결), 171·244 (상태·종료 신호), 191·249 (rename·update·재시작 정책·OOM),
#   195·250 (run 옵션), 199·251 (exec·attach·create·ps 필터), 203·252 (cp·restart·kill·commit·prune), 488 (exec -u/-w/-e·rename·--volumes-from·--add-host·--cidfile·--init·--ulimit·--shm-size·--network container:),
#   478 (create·pause·stop -t·kill -s·wait·127·events), 340 (--memory·--cpus·--pids-limit·update --memory), 343 (healthcheck·재시작 정책), 349 (-w·--hostname·--env-file·--label), 554 (log-opt·stats·events),
#   231 (logs --tail -t·cp 로 파일 꺼내기·diff), 225·215·256 (inspect -f·ps --format·--filter ancestor/exited/label), 352 (prune 계열), 228·551 (볼륨), 530·533 (포트·네트워크), 744·745(형제 세트, 이미지·compose).
# 각 과제가 기존과 다른 점:
#  1 cp 의 "원본/." 표기와 시각 보존(기존 231 은 단일 파일 꺼내기, 203 은 퀴즈) / 2 멈춘 컨테이너에서 폴더 통째로 꺼내기+대상 폴더가 없을 때의 규칙(기존 단일 파일)
#  3 logs 의 stdout·stderr 스트림 분리(기존은 --tail·-t·로그 드라이버만) / 4 ps --filter since (기존 필터: ancestor·exited·label·name·status)
#  5 OOMKilled 와 137 구분해 가려내기(기존은 퀴즈만) / 6 update 로 메모리만 올리면 나는 오류와 memory-swap 동시 지정(기존 340 은 swap 없이 올림)
#  7 rm -v 와 이름 없는 볼륨(기존 352 는 volume prune 단독) / 8 create 한 컨테이너에 cp 로 파일을 넣고 시작(기존 478 은 create→start 만)
# 이미지는 alpine:3.19, nginx:alpine 만 쓴다. 모든 사실은 docker:dind 29.9.3 에서 확인했다.

PRE = ("docker rm -f -v $(docker ps -aq) >/dev/null 2>&1; docker volume rm -f $(docker volume ls -q) >/dev/null 2>&1; rm -rf /tmp/work /tmp/q*.txt; mkdir -p /tmp/work; "
       "for i in alpine:3.19 nginx:alpine; do docker image inspect $i >/dev/null 2>&1 || docker pull -q $i >/dev/null 2>&1; done; true\n")

b = SetBuilder(743, '도커 컨테이너 다루기 실전: cp 규칙, logs 스트림, ps --filter since, OOMKilled, update 의 memory-swap, rm -v',
               '실행 중이거나 멈춘 컨테이너를 다룰 때 자주 만나는 상황을 직접 해 봅니다. 컨테이너와 파일 주고받기(docker cp), 로그의 표준 출력·표준 에러 나누기, 만든 시각으로 컨테이너 고르기, OOM 으로 죽은 컨테이너 가려내기, 자원 한도 올리다 막히는 오류 풀기, 컨테이너와 이름 없는 볼륨 함께 정리하기를 다룹니다.',
               'docker', '도커', 32, 90, '🧰',
               [{"title": "docker container cp", "url": "https://docs.docker.com/reference/cli/docker/container/cp/"}, {"title": "docker container logs", "url": "https://docs.docker.com/reference/cli/docker/container/logs/"}, {"title": "docker container update", "url": "https://docs.docker.com/reference/cli/docker/container/update/"}, {"title": "docker ps 필터", "url": "https://docs.docker.com/reference/cli/docker/container/ls/"}], 743)

# 1 ------------------------------------------------------------
b.nt('웹 서버 컨테이너에 사이트 폴더 통째로 넣기',
     '**상황** — `web` 컨테이너(nginx)가 실행 중이고 기본 환영 페이지를 보여 줍니다. 새 사이트 파일은 호스트의 `/tmp/work/site` 폴더에 있습니다(`index.html` 과 `assets/app.css`).\n\n`docker cp` 로 이 폴더 **안의 내용**을 `web` 의 웹 루트 `/usr/share/nginx/html` 에 넣으세요. 조건은 셋입니다.\n- 접속했을 때 새 `index.html` 이 응답할 것 (`docker exec web wget -qO- localhost` 로 확인)\n- 웹 루트 아래에 `site` 폴더가 한 겹 더 생기지 않고, `assets/app.css` 가 바로 `assets` 아래에 있을 것\n- 컨테이너를 새로 만들지 말고 지금 실행 중인 `web` 에 넣을 것',
     '`docker cp 원본 컨테이너:대상` 에서 **원본 경로가 어떻게 끝나느냐**에 따라 폴더 자체를 복사할지 폴더의 내용을 복사할지가 갈립니다. 한 번 시도해서 `docker exec web ls -R /usr/share/nginx/html` 로 모양을 확인해 보세요.',
     "docker cp /tmp/work/site/. web:/usr/share/nginx/html/\ndocker exec web ls -R /usr/share/nginx/html\ndocker exec web wget -qO- localhost\n\n# 원본 끝을 /. 로 쓰면 폴더 안의 내용만 들어가고, site 폴더 자체는 생기지 않는다",
     PRE + """docker run -d --name web nginx:alpine >/dev/null
mkdir -p /tmp/work/site/assets
echo "release-$(date +%s%N)" > /tmp/work/site/index.html
echo 'body { margin: 0 }' > /tmp/work/site/assets/app.css
touch -d '2021-05-06 07:08:09' /tmp/work/site/index.html /tmp/work/site/assets/app.css
docker inspect -f '{{.Id}}' web > /tmp/work/.web_id
n=0; while [ $n -lt 20 ]; do docker exec web wget -qO- localhost >/dev/null 2>&1 && break; n=$((n+1)); sleep 1; done; true
""",
     [chk('web 는 처음 띄운 그 컨테이너 그대로 실행 중이다', '[ "$(docker inspect -f \'{{.Id}}\' web 2>/dev/null)" = "$(cat /tmp/work/.web_id 2>/dev/null)" ] && [ "$(docker inspect -f \'{{.State.Running}}\' web)" = true ]'),
      chk('접속하면 새 index.html 의 내용이 응답한다', '[ "$(docker exec web wget -qO- localhost 2>/dev/null)" = "$(cat /tmp/work/site/index.html)" ]'),
      chk('웹 루트 바로 아래 assets 폴더에 app.css 가 있다', 'docker exec web cat /usr/share/nginx/html/assets/app.css 2>/dev/null | cmp -s - /tmp/work/site/assets/app.css'),
      chk('웹 루트 아래에 site 폴더가 따로 생기지 않았다', 'docker exec web test -d /usr/share/nginx/html && ! docker exec web test -e /usr/share/nginx/html/site'),
      chk('넣은 index.html 이 원본 파일 그대로의 복사본이다 (수정 시각 포함)', '[ "$(docker exec web stat -c %Y /usr/share/nginx/html/index.html 2>/dev/null)" = "$(stat -c %Y /tmp/work/site/index.html)" ]')])

# 2 ------------------------------------------------------------
b.nt('끝난 작업 컨테이너에서 결과 폴더 꺼내기',
     '**상황** — 밤샘 집계 작업이 `nightly-job` 컨테이너에서 이미 끝났습니다(종료 상태). 결과는 컨테이너 안 `/out` 폴더에 `summary.txt`, `day1/`, `day2/` 로 남아 있습니다.\n\n이 컨테이너를 **다시 시작하지 않고** `/out` 의 내용을 호스트의 `/tmp/work/report` 에 꺼내세요. `/tmp/work/report` 는 아직 없습니다. 결과는 `report/summary.txt`, `report/day1/...` 처럼 **`report` 바로 아래에** 놓여야 합니다(`report/out/...` 가 되면 안 됩니다).',
     '컨테이너가 멈춰 있어도 파일을 꺼내는 명령이 있습니다. 대상 폴더가 **이미 있을 때와 없을 때** 복사 결과의 모양이 달라지니, 결과를 `ls -R` 로 확인하세요.',
     "docker cp nightly-job:/out /tmp/work/report\nls -R /tmp/work/report\n\n# 대상 폴더가 없으면 /out 의 내용이 곧바로 report 가 된다. 먼저 만들어 둔 경우에는 nightly-job:/out/. 로 써야 한 겹 더 생기지 않는다",
     PRE + """t=$(date +%s%N)
docker run --name nightly-job alpine:3.19 sh -c "mkdir -p /out/day1 /out/day2; echo total-$t > /out/summary.txt; seq 1 40 | sed s/^/row-$t-/ > /out/day1/detail.log; echo ok > /out/day2/done.flag" >/dev/null
docker inspect -f '{{.State.StartedAt}}' nightly-job > /tmp/work/.started
""",
     [chk('nightly-job 는 다시 시작되지 않고 종료 상태 그대로다', '[ "$(docker inspect -f \'{{.State.Status}}\' nightly-job 2>/dev/null)" = exited ] && [ "$(docker inspect -f \'{{.State.StartedAt}}\' nightly-job)" = "$(cat /tmp/work/.started)" ]'),
      chk('report 폴더가 /out 의 내용과 똑같은 모양과 내용이다', 'rm -rf /tmp/.c2; mkdir /tmp/.c2 && docker cp nightly-job:/out/. /tmp/.c2/ >/dev/null 2>&1 && [ -s /tmp/.c2/summary.txt ] && diff -r /tmp/.c2 /tmp/work/report >/dev/null 2>&1; r=$?; rm -rf /tmp/.c2; exit $r')])

# 3 ------------------------------------------------------------
b.nt('로그에서 표준 에러로 나온 줄만 저장하기',
     '**상황** — 배치 작업 컨테이너 `batch` 가 끝났습니다. 로그에는 평범한 진행 줄과 문제 줄이 섞여 있습니다. 앱은 진행 줄을 **표준 출력(stdout)** 으로, 경고·재시도 줄을 **표준 에러(stderr)** 로 내보냅니다. 줄의 모양(글자)만 봐서는 어느 쪽으로 나왔는지 구분되지 않게 섞여 있습니다.\n\n**표준 에러로 나온 줄만**, 나온 순서 그대로 `/tmp/q3.txt` 에 저장하세요.',
     '`docker logs` 는 컨테이너의 stdout 은 자기 stdout 으로, stderr 는 자기 stderr 로 따로 내보냅니다. 셸에서 출력의 한쪽 흐름만 골라 파일로 보내는 방법이 있습니다.',
     "docker logs batch 2> /tmp/q3.txt > /dev/null\nwc -l /tmp/q3.txt\nhead -3 /tmp/q3.txt\n\n# docker logs 는 stdout/stderr 를 원래대로 나눠 내보내므로 셸에서 2> 로 stderr 만 파일에 담을 수 있다",
     PRE + r"""t=$(date +%s%N)
docker run --name batch alpine:3.19 sh -c 'i=1; while [ $i -le 120 ]; do echo "ok step $i $1"; [ $((i%3)) -eq 0 ] && echo "retry $i $1" >&2; [ $((i%10)) -eq 0 ] && echo "WARN slow step $i $1"; [ $((i%7)) -eq 0 ] && echo "warning from worker $i $1" >&2; [ $((i%5)) -eq 0 ] && echo "ok step $i flush $1" >&2; [ $((i%9)) -eq 0 ] && echo "retry budget left $i $1"; i=$((i+1)); done; true' _ "$t" >/dev/null 2>&1
""",
     [chk('batch 의 stderr 줄이 순서 그대로 한 줄도 빠짐·섞임 없이 저장되어 있다', 'docker logs batch 2>&1 >/dev/null | cmp -s - /tmp/q3.txt && [ -s /tmp/q3.txt ]')])

# 4 ------------------------------------------------------------
b.nt('특정 컨테이너 뒤에 만든 컨테이너 찾기',
     '**상황** — 서버에 컨테이너가 여럿 있습니다(실행 중인 것, 종료된 것, 만들기만 하고 시작 안 한 것이 섞여 있습니다). 장애는 `ledger` 컨테이너를 만든 **직후부터** 시작됐다고 합니다. `ledger` **보다 나중에 만들어진** 컨테이너를 상태와 관계없이 모두 찾아, 이름을 한 줄에 하나씩 `/tmp/q4.txt` 에 저장하세요. `ledger` 자신은 빼야 합니다.\n\n(참고: 시작한 시각이 아니라 **만든 시각** 기준입니다.)',
     '`docker ps` 에는 컨테이너를 만든 순서를 기준으로 거르는 `--filter` 가 있습니다. 멈춘 것과 만들기만 한 것까지 보려면 `-a` 가 필요하고, 이름만 뽑으려면 `--format` 을 씁니다.',
     "docker ps -a --filter since=ledger --format '{{.Names}}' > /tmp/q4.txt\ncat /tmp/q4.txt\n\n# since 는 지정한 컨테이너보다 나중에 만든 것. 먼저 만든 sigma 는 나중에 시작했어도 빠진다",
     PRE + """docker create --name sigma alpine:3.19 sleep 3600 >/dev/null
docker run -d --name aster alpine:3.19 sleep 3600 >/dev/null
docker run --name kiln alpine:3.19 true >/dev/null
docker run -d --name ledger alpine:3.19 sleep 3600 >/dev/null
docker run -d --name harbor alpine:3.19 sleep 3600 >/dev/null
docker run --name quartz alpine:3.19 sh -c 'exit 3' >/dev/null 2>&1
docker create --name ember alpine:3.19 sleep 3600 >/dev/null
docker run -d --name lumen alpine:3.19 sleep 3600 >/dev/null
docker start sigma >/dev/null
""",
     [chk('ledger 보다 나중에 만든 컨테이너 이름이 빠짐·넘침 없이 들어 있다', 'b=$(docker inspect -f \'{{.Created}}\' ledger 2>/dev/null) && [ -n "$b" ] && docker inspect -f \'{{.Created}} {{.Name}}\' $(docker ps -aq) | awk -v b="$b" \'$1>b{sub("/","",$2); print $2}\' | sort > /tmp/.x4 && [ -s /tmp/.x4 ] && sort /tmp/q4.txt 2>/dev/null | cmp -s - /tmp/.x4; r=$?; rm -f /tmp/.x4; exit $r')])

# 5 ------------------------------------------------------------
b.nt('OOM 으로 죽은 컨테이너 가려내기',
     '**상황** — 새벽에 작업 컨테이너 네 개(`ingest`, `resize`, `export`, `notify`)가 모두 종료되어 있습니다. 로그만 봐서는 원인을 알기 어렵고, 그중 **하나만** 메모리 한도를 넘겨 커널에 강제 종료(OOM)됐습니다. 종료 코드가 같은 컨테이너가 둘 이상 있으니 코드만으로는 가릴 수 없습니다.\n\nOOM 으로 죽은 컨테이너를 찾아 `/tmp/q5.txt` 에 두 줄로 저장하세요.\n- 첫째 줄: 컨테이너 이름\n- 둘째 줄: 그 컨테이너에 걸려 있던 메모리 한도(바이트 숫자 그대로)',
     '`docker inspect` 의 `State` 아래에 커널이 메모리 부족으로 죽였는지 알려 주는 항목이 있습니다. `-f` 로 컨테이너마다 그 값과 `HostConfig` 의 메모리 값을 뽑아 비교해 보세요.',
     "for c in ingest resize export notify; do docker inspect -f '{{.Name}} exit={{.State.ExitCode}} oom={{.State.OOMKilled}} mem={{.HostConfig.Memory}}' $c; done\nfor c in ingest resize export notify; do\n  if [ \"$(docker inspect -f '{{.State.OOMKilled}}' $c)\" = true ]; then echo $c > /tmp/q5.txt; docker inspect -f '{{.HostConfig.Memory}}' $c >> /tmp/q5.txt; fi\ndone\ncat /tmp/q5.txt\n\n# OOMKilled 가 true 인 것만 진짜 OOM 이다. 137 은 docker kill 로도 나온다",
     PRE + """k=$(( $(date +%s) % 4 )); p=0
for nm in ingest resize export notify; do
  role=$(( (p + k) % 4 ))
  case $role in
    0) docker run --name $nm --memory 20m --memory-swap 20m alpine:3.19 sh -c 'x=$(head -c 40000000 /dev/zero | tr "\\0" a); echo done' >/dev/null 2>&1;;
    1) docker run -d --name $nm --memory 64m alpine:3.19 sleep 600 >/dev/null; docker kill $nm >/dev/null;;
    2) docker run --name $nm --memory 32m alpine:3.19 sh -c 'echo bad config >&2; exit 1' >/dev/null 2>&1;;
    3) docker run --name $nm --memory 48m alpine:3.19 sh -c 'echo done' >/dev/null;;
  esac
  p=$((p+1))
done
""",
     [chk('OOM 으로 죽은 컨테이너의 이름과 메모리 한도가 맞다', 'e=$(docker inspect -f \'{{.State.OOMKilled}} {{.Name}} {{.HostConfig.Memory}}\' ingest resize export notify 2>/dev/null | awk \'$1=="true"{sub("/","",$2); print $2; print $3}\'); [ -n "$e" ] && [ "$(sed \'1s#^/##\' /tmp/q5.txt 2>/dev/null)" = "$e" ]')])

# 6 ------------------------------------------------------------
b.nt('돌고 있는 컨테이너의 CPU·프로세스 한도 바꾸기',
     '**상황** — `crawler` 컨테이너가 CPU 0.5개, 프로세스 20개 한도로 실행 중인데, 요청이 늘어 둘 다 모자랍니다. 서비스를 끊지 않도록 **컨테이너를 새로 만들지 말고** 실행 중인 채로 CPU 한도를 **1.5개**, 프로세스 수 한도를 **200개** 로 바꾸세요. 재시작도 하지 않아야 합니다.',
     '실행 중인 컨테이너의 자원 설정을 바꾸는 명령이 따로 있고, 한 번에 여러 옵션을 줄 수 있습니다. 끝나면 `docker inspect -f` 로 `HostConfig` 의 값을 확인하세요(CPU 는 10억 분의 1 단위 숫자로 저장됩니다).',
     "docker update --cpus 1.5 --pids-limit 200 crawler\ndocker inspect -f '{{.HostConfig.NanoCpus}} {{.HostConfig.PidsLimit}}' crawler\n\n# update 는 실행 중인 컨테이너의 한도를 그 자리에서 바꾼다. 컨테이너 ID 와 재시작 횟수는 그대로다",
     PRE + """docker run -d --name crawler --cpus 0.5 --pids-limit 20 alpine:3.19 sleep 3600 >/dev/null
docker inspect -f '{{.Id}} {{.State.StartedAt}}' crawler > /tmp/work/.crawler_id
""",
     [chk('crawler 는 처음 띄운 그 컨테이너 그대로, 재시작 없이 실행 중이다', '[ "$(docker inspect -f \'{{.Id}} {{.State.StartedAt}}\' crawler 2>/dev/null)" = "$(cat /tmp/work/.crawler_id 2>/dev/null)" ] && [ "$(docker inspect -f \'{{.State.Running}}\' crawler)" = true ]'),
      chk('CPU 한도가 1.5개다', '[ "$(docker inspect -f \'{{.HostConfig.NanoCpus}}\' crawler 2>/dev/null)" = 1500000000 ]'),
      chk('프로세스 수 한도가 200개다', '[ "$(docker inspect -f \'{{.HostConfig.PidsLimit}}\' crawler 2>/dev/null)" = 200 ]')])

# 7 ------------------------------------------------------------
b.nt('컨테이너와 딸린 이름 없는 볼륨 함께 지우기',
     '**상황** — `cart-db` 컨테이너를 없애려 합니다. 이 컨테이너는 `/var/lib/cartdata` 에 **이름 없는(익명) 볼륨**을 하나, `/keep` 에 이름 있는 볼륨 `cartfiles` 를 붙여 쓰고 있습니다. 같은 서버의 `search` 컨테이너도 익명 볼륨을 하나 쓰고 있습니다.\n\n`cart-db` 를 지우되 **`cart-db` 의 익명 볼륨도 함께 사라지게** 하세요. 이름 있는 볼륨 `cartfiles` 는 남기고, `search` 는 계속 실행 중이며 그 볼륨도 그대로여야 합니다.',
     '컨테이너를 지우는 명령에는 딸린 익명 볼륨을 같이 지우는 옵션이 있습니다. 이미 지운 뒤라면 어떤 정리 명령이 익명 볼륨만 골라 지우는지 `--help` 로 확인해 보세요(이름 있는 볼륨은 지우지 않는 범위여야 합니다).',
     "docker volume ls\ndocker rm -f -v cart-db\ndocker volume ls\n\n# -v 가 있으면 컨테이너와 함께 익명 볼륨이 지워진다. 이름 있는 cartfiles 는 남는다",
     PRE + """docker volume create cartfiles >/dev/null
docker run -d --name cart-db -v /var/lib/cartdata -v cartfiles:/keep alpine:3.19 sleep 3600 >/dev/null
docker run -d --name search -v /var/lib/index alpine:3.19 sleep 3600 >/dev/null
""",
     [chk('cart-db 컨테이너가 지워졌다', '! docker inspect cart-db >/dev/null 2>&1 && [ -n "$(docker ps -aq --filter name=search)" ]'),
      chk('이름 있는 볼륨 cartfiles 는 남아 있다', 'docker volume inspect cartfiles >/dev/null 2>&1'),
      chk('search 는 실행 중이고 붙어 있던 볼륨도 그대로다', '[ "$(docker inspect -f \'{{.State.Running}}\' search 2>/dev/null)" = true ] && v=$(docker inspect -f \'{{range .Mounts}}{{.Name}}{{end}}\' search) && [ -n "$v" ] && docker volume inspect "$v" >/dev/null 2>&1'),
      chk('남아 있는 익명 볼륨이 search 의 것 하나뿐이다', '[ "$(docker volume ls -q --filter label=com.docker.volume.anonymous | wc -l)" = 1 ]')])

# 8 ------------------------------------------------------------
b.nt('시작하기 전에 파일을 넣어 두고 켜기',
     '**상황** — 설정 파일 `/tmp/work/greeting.txt` 가 있어야 동작하는 작업이 있습니다. 이미지 `alpine:3.19` 에는 그 파일이 없고, 컨테이너가 시작하면 곧바로 `cat /etc/greeting.txt` 를 실행합니다. 그냥 `docker run` 하면 파일이 없어서 실패합니다.\n\n`greeter` 라는 이름의 컨테이너를 `alpine:3.19` 로 만들고 명령은 `cat /etc/greeting.txt` 로 하되, **시작 전에** 호스트의 `/tmp/work/greeting.txt` 를 컨테이너의 `/etc/greeting.txt` 로 넣으세요. 파일은 컨테이너 파일시스템 안에 들어 있어야 하며 볼륨·바인드 마운트로 붙이면 안 됩니다(처음부터 새로 만든 컨테이너여야 합니다). 시작한 뒤 컨테이너는 정상 종료(종료 코드 0)해야 하고, `docker logs greeter` 가 파일의 내용과 같아야 합니다.',
     '컨테이너를 **만들기만 하는** 단계와 **시작하는** 단계가 따로 있고, 만들기만 한 컨테이너에도 파일을 넣을 수 있습니다. 시작은 `docker start` 로 하고, 결과는 `docker logs` 로 봅니다.',
     "docker create --name greeter alpine:3.19 cat /etc/greeting.txt\ndocker cp /tmp/work/greeting.txt greeter:/etc/greeting.txt\ndocker start -a greeter\ndocker inspect -f '{{.State.ExitCode}}' greeter\n\n# create 로 만들기만 한 컨테이너에도 cp 가 된다. 시작할 때 파일이 이미 들어 있다",
     PRE + """echo "hello-$(date +%s%N)" > /tmp/work/greeting.txt
""",
     [chk('greeter 가 alpine:3.19 로 만들어졌고 명령이 지정한 그대로다', '[ "$(docker inspect -f \'{{.Config.Image}}\' greeter 2>/dev/null)" = alpine:3.19 ] && [ "$(docker inspect -f \'{{join .Config.Cmd " "}}\' greeter)" = "cat /etc/greeting.txt" ] && [ -z "$(docker inspect -f \'{{.Config.Entrypoint}}\' greeter | tr -d \'[]\')" ]'),
      chk('마운트 없이 컨테이너 안에 파일이 들어 있다', '[ -z "$(docker inspect -f \'{{range .Mounts}}x{{end}}\' greeter 2>/dev/null)" ] && docker cp greeter:/etc/greeting.txt - 2>/dev/null | tar -xO 2>/dev/null | cmp -s - /tmp/work/greeting.txt'),
      chk('시작해서 정상 종료(종료 코드 0)했다', '[ "$(docker inspect -f \'{{.State.Status}} {{.State.ExitCode}}\' greeter 2>/dev/null)" = "exited 0" ]'),
      chk('로그가 파일의 내용과 같다', '[ "$(docker logs greeter 2>&1)" = "$(cat /tmp/work/greeting.txt)" ]')])

# 9 choice -------------------------------------------------------
b.choice('로그를 stdout 과 stderr 로 나눠 받기',
         '`-t` 없이 실행한 컨테이너가 표준 출력(stdout)에 `ok` 를, 표준 에러(stderr)에 `fail` 을 한 줄씩 쓰고 끝났습니다. 호스트에서 `docker logs 컨테이너 2>/dev/null` 을 실행하면 화면에 무엇이 보일까요?',
         '`docker logs` 가 두 스트림을 어떻게 내보내는지, 그리고 `2>/dev/null` 이 버리는 것이 무엇인지 따로 생각해 보세요.',
         ['`ok` 만 보인다. stderr 로 쓴 줄은 따로 나가서 버려지기 때문', '`fail` 만 보인다. 에러 줄이 일반 출력보다 우선해서 남기 때문', '`ok` 와 `fail` 이 모두 보인다. 로그가 한 스트림으로 합쳐져 저장되기 때문', '아무것도 안 보인다. docker logs 는 전부 stderr 로 내보내기 때문'], 0,
         '`docker logs` 는 컨테이너가 stdout 으로 쓴 줄은 자기 stdout 으로, stderr 로 쓴 줄은 자기 stderr 로 따로 내보냅니다(도커가 스트림 구분을 저장해 둡니다). 그래서 `2>/dev/null` 로 버리면 `ok` 만 남고, 반대로 `docker logs 컨테이너 >/dev/null` 이면 `fail` 만 보입니다. 두 줄을 한꺼번에 파이프로 보내려면 `2>&1` 로 합쳐야 합니다. (TTY 를 붙여(-t) 실행한 컨테이너는 두 스트림이 합쳐져 저장되므로 예외입니다.)')

# 10 fill ---------------------------------------------------------
b.fill('기준 컨테이너 뒤에 만든 것만 보기',
       '`ledger` 컨테이너보다 **나중에 만들어진** 컨테이너만(멈춘 것 포함) 이름으로 나열하는 명령입니다. 빈칸에 들어갈 필터 이름을 고르세요.',
       '필터 이름은 "~부터" 라는 뜻에 가까운 영어 단어입니다. 반대 방향(이전)을 뜻하는 필터도 따로 있습니다.',
       "docker ps -a --filter {0}=ledger --format '{{.Names}}'", ['since', 'before', 'after', 'newer'], [0],
       '`since=컨테이너` 는 그 컨테이너보다 나중에 만든 것만, `before=컨테이너` 는 이전에 만든 것만 보여 줍니다. 기준은 시작한 시각이 아니라 만든 순서입니다. `after`·`newer` 라는 필터는 없습니다.')

# 11 order --------------------------------------------------------
b.order('시작 전에 파일을 넣어야 하는 컨테이너 다루기',
        '`greeter` 라는 컨테이너는 시작하자마자 `/etc/greeting.txt` 를 한 번 읽어 출력하고 끝납니다. 이미지에는 그 파일이 없어서, 시작하는 순간 파일이 없으면 실패합니다. 파일은 호스트의 `/tmp/work/greeting.txt` 에 있고, 컨테이너가 있어야 그 안으로 파일을 넣을 수 있습니다. 카드를 작업한 순서대로 놓으세요.',
        '각 단계가 앞 단계에서 만들어진 것(컨테이너, 파일, 출력)을 필요로 하는지 따져 보세요.',
        ['`docker start greeter` 로 시작한다', '`docker cp` 로 호스트의 파일을 컨테이너의 `/etc/greeting.txt` 로 넣는다', '`docker logs greeter` 로 출력이 파일 내용과 같은지 확인한다', '`docker create --name greeter alpine:3.19 cat /etc/greeting.txt` 로 컨테이너만 만든다'], [3, 1, 0, 2],
        '파일을 넣으려면 대상 컨테이너가 먼저 있어야 하므로 `create` 가 첫 단계입니다. 컨테이너는 시작하는 순간 파일을 읽으니 `cp` 는 `start` 보다 앞이어야 합니다. 출력(로그)은 시작한 뒤에야 생기므로 확인은 마지막입니다.')

if __name__ == '__main__':
    preview(b)
