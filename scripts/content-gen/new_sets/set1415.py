import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1415: 도커 단원 32(컨테이너 다루기) 실습 — 컨테이너의 표준 입력·출력 다루기. 실습 5개(퀴즈 없음).
# 근거: 2026-12-22 공개 분야 실습 빈틈 채우기(리드 배정 1415·1416). 뒤에 둘 세트는 251(컨테이너에 붙기·찾기·만들기 2/2: exec·attach·create/start 퀴즈, display_order 105).
# 비교한 세트(로컬 DB 의 도커 분야 실습 제목 450개 전부, 단원 32 는 문제 설명까지): 단원 32 실습 743·488·1055·1100·1101·1102·1114·1135·1140·1146·1263·1284·1286,
#   퀴즈 199·251(exec·attach·create/start), 5(exec 기초), 231(logs·-t·tail), 478(create→start·wait·logs --tail -t·events), 554(로그 드라이버 확인·log-opt),
#   498(--log-opt), 1101(작업 결과 기다리기 = docker wait), 1135(-t 로 섞인 에러·파일 로그를 docker logs 로), 1140(logs --since/--until), 1146(준비 기다리기), 1264(일회용 컨테이너 -v).
#   겹치지 않게: (1) exec -i 로 호스트 파일을 실행 중 컨테이너의 명령 표준 입력에 흘려 넣기(-i 없으면 0건) — 488·478 은 exec -u/-w/-e, 743 은 cp,
#   (2) 입력을 기다리며 멈춘 컨테이너에 docker attach 로 답 넣기 — 단원 퀴즈 199·251 만 attach 를 말로 다룸, 실습 없음,
#   (3) 시작하면 작업 폴더를 비우는 멈춘(created) 컨테이너에서 경로를 모르는 파일을 export 스트림의 tar 목록(또는 diff)으로 찾아 꺼내기 — 743 은 경로를 아는 끝난 컨테이너에서 cp,
#       337 은 export→import 로 이미지 만들기, 1120 은 실행 중 컨테이너에서 cp,
#   (4) 세 컨테이너 로그를 logs -t 의 시각으로 합쳐 한 타임라인(표준 에러 포함) — 231·478 은 한 컨테이너의 -t, 1140 은 시간 구간 자르기,
#   (5) 끝난 작업 컨테이너를 다시 만들지 않고 start -a 로 다시 돌려 이번 실행의 출력과 종료 코드만 받기(logs 는 이전 실행까지 쌓임) — 478 은 create→start, 1101 은 wait.
#   검토했지만 뺀 것: 로그 드라이버 none 컨테이너의 출력을 attach --no-stdin 으로 보기(dind 에서 --sig-proxy=false 여도 Ctrl-C·SIGTERM 으로 attach 가 안 끝나 터미널이 묶임, 직접 확인), run -i 로 도구 이미지에 파이프(1 과 같은 -i 교훈), -dit 로 셸 컨테이너 띄워 두기(521 '시작하자마자 종료'와 같은 상황), -t 의 섞인 에러(1135).
# 샌드박스 docker(dind, docker 29.x, busybox 셸, alpine:3.19 만 씀). 2026-12-22 클라우드 dind 에서 확인: -di 로 띄운 컨테이너에 `echo 값 | docker attach` 로 입력이 들어가고
#   컨테이너가 끝나면 attach 도 끝난다(rc 0). 정답 값은 /var/tmp/.lab1415 에 둔다(학습자가 root 라 읽을 수 있지만 위협 모델 안).

def put(path, text):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"

PRE = ("docker rm -f -v $(docker ps -aq) >/dev/null 2>&1; docker rmi -f inventory >/dev/null 2>&1; rm -rf /tmp/work /var/tmp/.lab1415 /tmp/*.txt /tmp/run.rc /tmp/invoice.csv; mkdir -p /tmp/work /var/tmp/.lab1415; "
       "docker image inspect alpine:3.19 >/dev/null 2>&1 || docker pull -q alpine:3.19 >/dev/null 2>&1; true\n")

def setup(body):
    return PRE + put('/tmp/work/.s.sh', 'set -e\ncd /tmp/work\numask 022\nL=/var/tmp/.lab1415\n' + body) + ' && sh /tmp/work/.s.sh; rc=$?; rm -f /tmp/work/.s.sh; exit $rc'

# 1: 실행 중인 inventory 컨테이너의 import 명령은 표준 입력의 CSV 를 읽어 /data/stock.db 를 새로 쓴다
S1 = setup(r'''mkdir -p b && cat > b/import <<'EOF'
#!/bin/sh
# 표준 입력의 "sku,수량" 줄을 읽어 /data/stock.db 를 새로 쓴다(이전 내용은 지운다)
: > /data/stock.db.new; n=0
while IFS=, read -r sku qty; do
  case "$sku" in ''|sku) continue;; esac
  echo "$sku|$qty|ok" >> /data/stock.db.new; n=$((n+1))
done
mv /data/stock.db.new /data/stock.db
echo "imported $n rows"
EOF
printf 'FROM alpine:3.19\nCOPY --chmod=755 import /usr/local/bin/import\nRUN mkdir /data && touch /data/stock.db\nCMD ["sleep", "infinity"]\n' > b/Dockerfile
docker build -q -t inventory b >/dev/null; rm -rf b
docker run -d --name inventory inventory >/dev/null
n=$(( 8 + $(od -An -N1 -tu1 /dev/urandom) % 8 ))
{ echo sku,qty; for i in $(seq 1 $n); do echo "SKU-$(tr -dc A-Z0-9 </dev/urandom | head -c 6),$(( $(od -An -N2 -tu2 /dev/urandom) % 500 + 1 ))"; done; } > /tmp/work/stock.csv
tail -n +2 /tmp/work/stock.csv | sed 's/,/|/; s/$/|ok/' > $L/stock
docker inspect -f '{{.Id}}' inventory > $L/id
date +%s > $L/t0
''')

# 2: 입력을 기다리며 멈춰 있는 migrate 컨테이너(-i 로 띄움)
S2 = setup(r'''code=$(( 100000 + $(od -An -N2 -tu2 /dev/urandom) * 13 % 900000 ))
docker run -di --name migrate alpine:3.19 sh -c "echo 'schema v7 -> v8 migration ready'; echo 'type the confirmation code $code to continue:'; while ! read c; do sleep 1; done; if [ \"\$c\" = $code ]; then echo 'applying 0008_orders.sql ... done'; echo 'migration complete'; exit 0; fi; echo 'wrong code, aborted'; exit 2" >/dev/null
sleep 1
docker inspect -f '{{.Id}} {{.State.StartedAt}}' migrate > $L/id
''')

# 3: 멈춰 있는 batch 컨테이너. 시작하면 /var/lib/batch 를 비우고 처음부터 다시 돈다. 지난 실행이 남긴 송장 파일 하나가 깊은 곳에 있다
S3 = setup(r'''d=$(printf 'var/lib/batch/out\nvar/spool/batch\nopt/batch/tmp/2026\n' | shuf | head -1); n="invoice-$(tr -dc 0-9 </dev/urandom | head -c 6).csv"
v=$(tr -dc a-z0-9 </dev/urandom | head -c 16)
docker create --name batch alpine:3.19 sh -c 'rm -rf /var/lib/batch/* /var/spool/batch/* /opt/batch/tmp/*; echo batch started; sleep 5' >/dev/null
mkdir -p x/var/lib/batch/out x/var/spool/batch x/opt/batch/tmp/2026 x/var/lib/batch/cache
for f in report-a.csv report-b.csv summary.txt; do echo "dummy $f" > x/var/lib/batch/cache/$f; done
echo "noise" > x/var/spool/batch/queue.lst
printf 'id,amount,token\n1,4200,%s\n' "$v" > "x/$d/$n"
tar -C x -cf - . | docker cp - batch:/
rm -rf x
printf 'id,amount,token\n1,4200,%s\n' "$v" > $L/inv
docker inspect -f '{{.Id}}' batch > $L/id
''')

# 4: 세 컨테이너가 번갈아 쓰고 끝났다. api 의 오류 줄은 표준 에러로 나간다
S4 = setup(r'''for c in web api db; do
  r=$(tr -dc a-f0-9 </dev/urandom | head -c 4)
  docker run -d --name $c alpine:3.19 sh -c "for i in 1 2 3 4 5; do sleep 0.\$(( \$(od -An -N1 -tu1 /dev/urandom) % 6 + 2 )); if [ $c = api ] && [ \$i = 3 ]; then echo \"ERROR req=$r-\$i upstream timeout\" >&2; else echo \"$c req=$r-\$i handled\"; fi; done" >/dev/null
done
docker wait web api db >/dev/null
for c in web api db; do docker logs -t $c 2>&1 | sed "s/ / $c /"; done | sort | cut -d' ' -f2- > $L/timeline
[ "$(wc -l < $L/timeline)" = 15 ]
''')

# 5: 매일 밤 도는 작업 컨테이너 nightly. 한 번 돌고 끝난 상태다
S5 = setup(r'''docker run --name nightly alpine:3.19 sh -c 'id=$(tr -dc a-z0-9 </dev/urandom | head -c 8); echo "run $id start"; sleep 1; echo "rows exported: $(( $(od -An -N2 -tu2 /dev/urandom) % 9000 + 100 ))"; rc=$(( $(od -An -N1 -tu1 /dev/urandom) % 3 )); echo "run $id end (exit $rc)"; exit $rc' >/dev/null 2>&1 || true
docker inspect -f '{{.Id}}' nightly > $L/id
docker inspect -f '{{.State.StartedAt}}' nightly > $L/started
''')

b = SetBuilder(1415, '컨테이너 입출력 다루기: 실행 중 컨테이너에 파일 흘려 넣기, 입력을 기다리는 컨테이너에 답하기, 시작하면 안 되는 컨테이너에서 파일 찾기, 여러 로그를 한 타임라인으로, 끝난 작업 다시 돌려 이번 결과만 받기',
               '컨테이너의 표준 입력과 출력을 직접 다룹니다. 호스트 파일을 실행 중인 컨테이너 명령의 입력으로 흘려 넣고, 입력을 기다리며 멈춘 컨테이너에 붙어 답을 넣고, '
               '시작하면 안 되는 멈춘 컨테이너의 파일 시스템을 tar 스트림으로 훑어 파일을 찾아 꺼내고, 세 컨테이너의 로그를 시각순 한 줄기로 합치고, '
               '끝난 작업 컨테이너를 그대로 다시 돌려 이번 실행의 출력과 종료 코드만 받습니다.',
               'docker', '도커', 32, 105, '🔌',
               [{"title": "docker container exec", "url": "https://docs.docker.com/reference/cli/docker/container/exec/"},
                {"title": "docker container attach", "url": "https://docs.docker.com/reference/cli/docker/container/attach/"},
                {"title": "docker container logs", "url": "https://docs.docker.com/reference/cli/docker/container/logs/"},
                {"title": "docker container start", "url": "https://docs.docker.com/reference/cli/docker/container/start/"},
                {"title": "docker container export", "url": "https://docs.docker.com/reference/cli/docker/container/export/"}], 1415)
b.use_case = '컨테이너 안 도구에 덤프·CSV 를 넣거나, 입력을 기다리는 작업에 답하거나, 멈춘 컨테이너에서 파일을 건지거나, 여러 컨테이너 로그로 장애 순서를 맞출 때 써요.'

# 1
b.nt('실행 중인 컨테이너의 명령에 호스트 파일을 표준 입력으로 넣기',
     '`inventory` 컨테이너 안에는 `import` 명령이 있습니다. 이 명령은 **표준 입력**으로 받은 CSV(`sku,qty`)를 읽어 컨테이너 안 `/data/stock.db` 를 새로 씁니다(파일 경로 인자는 받지 않습니다).\n\n'
     '호스트의 `/tmp/work/stock.csv` 를 `inventory` 안의 `import` 에 넣어 재고를 반영하세요. 컨테이너를 다시 만들거나 `docker cp` 로 db 파일을 덮어쓰지 말고 `import` 로 넣어야 합니다. '
     '끝나면 `import` 가 찍는 `imported N rows` 의 N 이 CSV 의 데이터 줄 수와 같은지 확인하세요.',
     '`docker exec inventory import < 파일` 만으로는 `imported 0 rows` 가 나옵니다. `docker exec` 는 옵션이 없으면 호스트 쪽 표준 입력을 컨테이너 명령에 이어 주지 않습니다. 입력을 이어 주는 옵션을 찾아보세요(터미널 할당은 필요 없습니다).',
     "docker exec inventory import < /tmp/work/stock.csv      # imported 0 rows: 입력이 안 들어간다\n"
     "docker exec -i inventory import < /tmp/work/stock.csv\n"
     "tail -n +2 /tmp/work/stock.csv | wc -l\n"
     "docker exec inventory cat /data/stock.db\n\n"
     "# -i 는 표준 입력을 열어 두고 호스트의 입력을 이어 준다. 덤프 복원(docker exec -i db mysql < dump.sql)도 같은 방식이다.\n"
     "# 여기에 -t 까지 주면 파이프 입력에서 'the input device is not a TTY' 로 거부된다",
     S1,
     [chk('같은 inventory 컨테이너다', '[ "$(docker inspect -f "{{.Id}}" inventory 2>/dev/null)" = "$(cat /var/tmp/.lab1415/id)" ]'),
      chk('재고 db 가 CSV 의 모든 줄을 import 한 결과와 같다', 'docker exec inventory cat /data/stock.db > /tmp/work/.got 2>/dev/null && [ -s /tmp/work/.got ] && cmp -s /tmp/work/.got /var/tmp/.lab1415/stock'),
      chk('import 명령을 실행했다(docker exec 기록)',
          'docker events --since "$(cat /var/tmp/.lab1415/t0)" --until "$(( $(date +%s) + 1 ))" --filter container=inventory --filter event=exec_start --format "{{.Action}}" 2>/dev/null | grep -q import')])

# 2
b.nt('입력을 기다리며 멈춘 컨테이너에 붙어 답 넣기',
     '배포 스크립트가 띄운 `migrate` 컨테이너가 확인 코드를 입력받으려고 멈춰 있습니다(표준 입력을 열어 둔 채 `-i` 로 떠 있습니다). '
     '지금까지 찍은 출력에 입력해야 할 코드가 있습니다.\n\n'
     '컨테이너를 **다시 만들거나 재시작하지 말고**, 그 코드를 넣어 마이그레이션을 끝내세요. 끝나면 컨테이너는 종료 코드 0 으로 멈춥니다.\n\n'
     '코드를 한 번 틀리면 `migrate` 는 그대로 끝납니다. 또 붙어 있는 동안 Ctrl-C 를 누르면 그 신호가 컨테이너로 넘어가 `migrate` 가 끝날 수 있습니다. 그렇게 끝났다면 문제의 **초기화** 로 처음 상태로 돌리세요.',
     '넣을 코드는 컨테이너가 지금까지 찍은 출력에 있습니다. 이미 떠 있는 컨테이너의 표준 입력·출력에 내 터미널을 잇는 명령은 `docker attach` 입니다.',
     "docker logs migrate\n"
     "code=$(docker logs migrate | grep -o 'code [0-9]*' | cut -d' ' -f2)\n"
     "echo \"$code\" | docker attach migrate\n"
     "docker ps -a --filter name=migrate --format '{{.Status}}'\n"
     "docker logs migrate | tail -2\n\n"
     "# -i 없이 떠 있었다면 붙어도 입력이 들어가지 않는다. -t 없이 띄운 컨테이너라 Ctrl-p Ctrl-q 로 떨어지지 않고,\n"
     "# attach 는 기본으로 Ctrl-C 를 컨테이너에 넘긴다(--sig-proxy). 이 셸은 SIGINT 로 끝난다(종료 코드 130)",
     S2,
     [chk('같은 migrate 컨테이너의 처음 실행이다(다시 만들거나 재시작하지 않았다)',
          '[ "$(docker inspect -f "{{.Id}} {{.State.StartedAt}}" migrate 2>/dev/null)" = "$(cat /var/tmp/.lab1415/id)" ]'),
      chk('마이그레이션이 끝나 종료 코드 0 으로 멈췄다',
          '[ "$(docker inspect -f "{{.State.Running}} {{.State.ExitCode}}" migrate)" = "false 0" ] && docker logs migrate 2>&1 | grep -qx "migration complete"')])

# 3
b.nt('시작하면 안 되는 멈춘 컨테이너에서 이름만 아는 파일 찾아 꺼내기',
     '`batch` 컨테이너는 멈춰 있습니다. 이 컨테이너는 **시작하면 작업 폴더를 모두 비우고** 처음부터 다시 돕니다. 지난 실행이 남긴 송장 파일(이름이 `invoice-` 로 시작하는 `.csv`)이 컨테이너 파일 시스템 어딘가에 있는데, 경로는 모릅니다.\n\n'
     '컨테이너를 **시작하지 말고**, 그 파일을 찾아 내용을 그대로 `/tmp/invoice.csv` 로 꺼내세요.',
     '멈춘 컨테이너에는 `docker exec` 를 쓸 수 없지만, 파일 시스템 전체를 tar 스트림으로 내보내는 `docker export` 와 파일을 꺼내는 `docker cp` 는 됩니다. `docker cp 컨테이너:경로 -` 는 파일 하나도 tar 로 감싸 내보낸다는 점에 주의하세요.',
     "docker ps -a --filter name=batch --format '{{.Status}}'\n"
     "docker export batch | tar t | grep 'invoice-'\n"
     "p=/$(docker export batch | tar t | grep 'invoice-.*\\.csv$' | head -1)\n"
     "docker cp batch:$p /tmp/invoice.csv\n"
     "cat /tmp/invoice.csv\n\n"
     "# docker diff batch 로도 이미지에 없던 파일(A)을 찾을 수 있다. 시작하지 않은 컨테이너도 export·cp·diff 는 된다.\n"
     "# docker cp batch:경로 - 는 파일 하나라도 tar 로 감싸서 내보내니 cat 하면 tar 머리말이 섞인다",
     S3,
     [chk('/tmp/invoice.csv 가 그 송장 파일 내용 그대로다', 'cmp -s /tmp/invoice.csv /var/tmp/.lab1415/inv'),
      chk('batch 는 한 번도 시작하지 않은 그 컨테이너다',
          '[ "$(docker inspect -f "{{.Id}}" batch 2>/dev/null)" = "$(cat /var/tmp/.lab1415/id)" ] && [ "$(docker inspect -f "{{.State.Status}} {{.State.StartedAt}}" batch)" = "created 0001-01-01T00:00:00Z" ]')])

# 4
b.nt('세 컨테이너의 로그를 시각순 한 줄기로 합치기',
     '장애 순서를 맞추려고 합니다. 끝난 컨테이너 `web`, `api`, `db` 가 같은 시간대에 번갈아 로그를 남겼습니다(`api` 의 오류 줄은 표준 에러로 나갔습니다).\n\n'
     '세 컨테이너의 로그 **모든 줄**을 도커가 기록한 시각 순서로 합쳐 `/tmp/timeline.txt` 에 쓰세요. 한 줄은 `시각 컨테이너이름 원래내용` 모양입니다. 예:\n\n'
     '```\n2026-12-22T01:02:03.123456789Z web web req=1a2b-1 handled\n```\n\n'
     '시각은 `docker logs` 가 붙여 주는 값을 그대로 씁니다.',
     '`docker logs` 에는 줄마다 기록 시각을 붙이는 옵션이 있습니다. 합친 뒤에도 순서와 출처를 알 수 있게 줄마다 시각과 컨테이너 이름이 함께 있어야 합니다. `docker logs` 는 표준 에러로 나간 줄을 표준 에러로 내보낸다는 점도 확인하세요.',
     "for c in web api db; do docker logs -t $c 2>&1 | sed \"s/ / $c /\"; done | sort > /tmp/timeline.txt\n"
     "cat /tmp/timeline.txt\n\n"
     "# 2>&1 을 빼면 api 의 ERROR 줄이 화면으로만 나가고 파일에서 빠진다. RFC3339 나노초 시각은 글자 순서가 곧 시간 순서라 sort 로 충분하다",
     S4,
     [chk('줄마다 docker logs 의 시각으로 시작한다', '[ -s /tmp/timeline.txt ] && ! grep -vqE "^[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9:.]+Z " /tmp/timeline.txt'),
      chk('세 컨테이너의 모든 줄이 이름과 함께 시각 순서로 있다', 'cut -d" " -f2- /tmp/timeline.txt | cmp -s - /var/tmp/.lab1415/timeline')])

# 5
b.nt('끝난 작업 컨테이너를 다시 돌려 이번 실행의 결과만 받기',
     '`nightly` 는 밤마다 같은 컨테이너를 다시 돌리는 작업입니다. 어젯밤 실행이 끝나 `Exited` 상태입니다.\n\n'
     '1. **새로 만들지 말고 같은 컨테이너**를 한 번 더 돌리세요.\n'
     '2. **이번 실행**에서 나온 출력만(어젯밤 출력 없이) `/tmp/run.txt` 에 저장하세요.\n'
     '3. 이번 실행의 종료 코드를 `/tmp/run.rc` 에 숫자 하나로 쓰세요.',
     '멈춘 컨테이너를 다시 돌리는 것은 `docker start` 입니다. 출력에 붙어 끝날 때까지 기다리는 옵션을 주면 그 실행의 출력이 나오고, 명령의 종료 코드도 컨테이너의 종료 코드가 됩니다. `docker logs` 는 이전 실행의 출력까지 모두 보여 준다는 점을 확인해 보세요.',
     "docker logs nightly        # 어젯밤 출력\n"
     "docker start -a nightly > /tmp/run.txt; echo $? > /tmp/run.rc\n"
     "cat /tmp/run.txt /tmp/run.rc\n"
     "docker logs nightly        # 두 번의 실행이 이어져 있다\n\n"
     "# docker start 만 하고 docker wait 로 종료 코드를 받아도 되지만, 출력은 logs 에서 이번 실행 부분만 잘라야 한다",
     S5,
     [chk('같은 nightly 컨테이너를 다시 돌렸고 지금은 끝났다',
          '[ "$(docker inspect -f "{{.Id}}" nightly 2>/dev/null)" = "$(cat /var/tmp/.lab1415/id)" ] && [ "$(docker inspect -f "{{.State.StartedAt}}" nightly)" != "$(cat /var/tmp/.lab1415/started)" ] && [ "$(docker inspect -f "{{.State.Running}}" nightly)" = false ]'),
      chk('/tmp/run.txt 가 마지막 실행의 출력 전부이고 이전 실행의 출력은 없다',
          'id=$(docker logs nightly 2>&1 | grep "^run .* start$" | tail -1 | cut -d" " -f2) && [ -n "$id" ] && [ "$(docker logs nightly 2>&1 | grep -c "^run .* start$")" -ge 2 ] && '
          'docker logs nightly 2>&1 | sed -n "/^run $id start$/,\\$p" | cmp -s - /tmp/run.txt'),
      chk('/tmp/run.rc 가 그 실행의 종료 코드다', '[ "$(tr -d "[:space:]" < /tmp/run.rc 2>/dev/null)" = "$(docker inspect -f "{{.State.ExitCode}}" nightly)" ]')])

if __name__ == '__main__':
    preview(b)
