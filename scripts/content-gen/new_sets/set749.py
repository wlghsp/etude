import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 749 도커 기초 실전: 멈춘 컨테이너 되살리기·이름 충돌 풀기·PORTS 칸 읽기·exec 로 안을 들여다보고 고르기 (단원 5 "Docker 기초" 의 손연습, 입문 수준)
# 비교한 기존 세트(도커 전 단원, 터미널+퀴즈): 단원 5 의 5(run·ps·images·stop·rm·logs·exec·-p·-e·-v 기본 12개), 40, 77, 137, 238 (퀴즈),
#   단원 66 의 160·212·215·225·231(logs --tail -t, exec 한 번, cp)·340·343·349·478(create→start, wait, events)·532·554,
#   단원 26 의 97(old 컨테이너가 8080 을 쥠, "name already in use" 퀴즈)·519·520·521·529·531(compose 의 이름 충돌), 단원 32 의 488·743, 33 의 744, 35 의 745, 34 의 530(-p)·748(네트워크·볼륨).
# 각 과제가 기존과 다른 점:
#  1 같은 이름의 Exited 컨테이너가 남아 있어 새로 못 띄울 때 docker ps -a 로 찾아 정리하고 띄우기(기존은 퀴즈 97·212 뿐, 터미널은 compose 버전 531)
#  2 실수로 멈춘 컨테이너를 지우지 않고 docker start 로 되살리기: 같은 ID 와 안에 쓴 파일이 남는다(기존은 start 를 퀴즈로만 묻고 terminal 은 create→start 뿐)
#  3 이름이 아니라 docker ps 의 PORTS 칸으로 컨테이너를 찾아 멈추기(기존 530 은 이름을 알고 docker port 를 읽음)
#  4 docker exec 로 컨테이너 안을 열어 보고 특정 파일이 든 컨테이너만 멈추기(기존 5·231 은 지정된 컨테이너에 exec 한 번)
#  5 이름에 속지 말고 IMAGE 칸으로 컨테이너를 찾아 지우기(기존 225 는 --format 출력, 215 는 ancestor 퀴즈)
#  퀴즈: 멈췄다 다시 켠 컨테이너의 logs(기존 199 는 start -a, 171·203 은 파일의 수명) / exec 의 -t 빈칸(기존 exec 빈칸은 -e·-w 의 긴 이름) / 안을 exec 로 확인해 대상만 멈추는 순서(기존 251 은 exec 로 살펴보기만, 244 는 stop 느림 조사)
# 이미지는 alpine:3.19, nginx:alpine 만 쓴다. 모든 사실은 docker:dind 29.9.3 에서 확인했다.

PRE = ("docker rm -f -v $(docker ps -aq) >/dev/null 2>&1; docker volume rm -f $(docker volume ls -q) >/dev/null 2>&1; "
       "rm -rf /tmp/work /tmp/q*.txt; mkdir -p /tmp/work; "
       "for i in alpine:3.19 nginx:alpine; do docker image inspect $i >/dev/null 2>&1 || docker pull -q $i >/dev/null 2>&1; done; true\n")

b = SetBuilder(749, '도커 기초 실전: 멈춘 컨테이너 되살리기, 이름 충돌 풀기, 여러 컨테이너 중 맞는 것 고르기',
               '도커를 막 배운 사람이 처음 부딪히는 상황을 직접 풀어 봅니다. 같은 이름의 멈춘 컨테이너 때문에 새로 못 띄울 때, 실수로 멈춘 컨테이너를 안의 파일 그대로 되살릴 때, 컨테이너가 여럿일 때 포트 번호·안의 파일·이미지 이름으로 원하는 하나를 찾아 다룰 때를 다룹니다.',
               'docker', '도커', 5, 90, '🐳',
               [{"title": "docker run", "url": "https://docs.docker.com/reference/cli/docker/container/run/"}, {"title": "docker container start", "url": "https://docs.docker.com/reference/cli/docker/container/start/"}, {"title": "docker container ls", "url": "https://docs.docker.com/reference/cli/docker/container/ls/"}, {"title": "docker container logs", "url": "https://docs.docker.com/reference/cli/docker/container/logs/"}, {"title": "docker container exec", "url": "https://docs.docker.com/reference/cli/docker/container/exec/"}, {"title": "docker container rm", "url": "https://docs.docker.com/reference/cli/docker/container/rm/"}], 749)

# 1 ------------------------------------------------------------
b.nt('같은 이름의 멈춘 컨테이너 때문에 새로 띄울 수 없다',
     '**상황** — 웹 서버를 띄우려고 `docker run -d --name site -p 8080:80 nginx:alpine` 을 쳤더니 `The container name "/site" is already in use by container ...` 오류가 났습니다. `docker ps` 에는 `site` 가 보이지 않습니다. 예전에 시험 삼아 만들었다가 멈춘 컨테이너가 같은 이름을 쥐고 있습니다. 그 컨테이너는 이제 필요 없습니다.\n\n**`site` 라는 이름의 컨테이너(nginx:alpine)가 호스트 8080 포트(컨테이너 80)로 실행 중**이 되게 하세요.',
     '`docker ps` 는 실행 중인 것만 보여 줍니다. 멈춘 컨테이너까지 보려면 옵션이 하나 필요합니다. 어떤 명령이 있는지 모르겠으면 `docker --help` 로 명령 목록을 보세요. 멈춘 컨테이너도 이름을 계속 가지고 있다는 점이 핵심입니다.',
     "docker ps -a                 # 멈춘 컨테이너까지 전부 (예전 site 가 Exited 로 보인다)\ndocker rm site               # 멈춘 컨테이너를 지워 이름을 비운다\ndocker run -d --name site -p 8080:80 nginx:alpine\ndocker ps\n\n# docker rename site old-site 로 이름만 바꿔 둔 뒤 새로 띄워도 된다",
     PRE + r"""docker run -d --name site alpine:3.19 sleep 3600 >/dev/null
docker stop -t 1 site >/dev/null
docker inspect -f '{{.Id}}' site > /tmp/work/.old
""",
     [chk('site 가 nginx:alpine 이미지로 실행 중이다', '[ "$(docker inspect -f \'{{.State.Running}} {{.Config.Image}}\' site 2>/dev/null)" = "true nginx:alpine" ]'),
      chk('호스트 8080 이 site 의 80 포트에 연결되어 있다', 'docker port site 80/tcp 2>/dev/null | grep -q ":8080$"'),
      chk('127.0.0.1:8080 으로 접속하면 nginx 의 응답이 온다', 'wget -qO- -T 4 http://127.0.0.1:8080/ 2>/dev/null | grep -q "Welcome to nginx"'),
      chk('예전에 멈춰 있던 그 컨테이너가 site 라는 이름을 더는 쥐고 있지 않다', '[ -s /tmp/work/.old ] && [ "$(docker inspect -f \'{{.Id}}\' site 2>/dev/null)" != "$(cat /tmp/work/.old)" ]')])

# 2 ------------------------------------------------------------
b.nt('실수로 멈춘 컨테이너를 안의 내용 그대로 되살리기',
     '**상황** — 동료가 `notes` 컨테이너를 실수로 멈췄습니다. 이 컨테이너 안에는 오늘 적어 둔 메모(`/root/notes.txt`)가 있는데, **볼륨에 둔 것이 아니라 컨테이너 안에만** 있습니다. 컨테이너는 시작할 때마다 `/root/boot.log` 에 `boot` 한 줄을 덧붙이는 명령으로 돕니다.\n\n**지금 있는 그 `notes` 컨테이너**를 다시 실행 중으로 만드세요. 지우고 새로 만들면 메모가 사라집니다.',
     '멈춘 컨테이너는 `docker ps -a` 에 남아 있습니다. 어떤 명령이 있는지 모르겠으면 `docker --help` 로 명령 목록을 훑어 보세요. 새로 만드는 명령과 있던 것을 다시 켜는 명령은 다릅니다.',
     "docker ps -a --filter name=notes\ndocker start notes\ndocker exec notes cat /root/notes.txt /root/boot.log\n\n# run 은 이미지에서 새 컨테이너를 만들어 시작하고, start 는 이미 만들어진 컨테이너를 그대로 다시 켠다.\n# start 는 같은 컨테이너라서 안에 쓴 파일이 남고 boot 줄이 하나 더 붙는다 (docker restart notes 도 된다)",
     PRE + r"""t=$(date +%s%N)
echo "$t" > /tmp/work/.tok
docker run -d --name notes alpine:3.19 sh -c 'echo boot >> /root/boot.log; sleep 3600' >/dev/null
sleep 1
docker exec notes sh -c "echo note-$t > /root/notes.txt"
docker inspect -f '{{.Id}}' notes > /tmp/work/.id
docker stop -t 1 notes >/dev/null
""",
     [chk('notes 컨테이너가 실행 중이다', '[ "$(docker inspect -f \'{{.State.Running}}\' notes 2>/dev/null)" = true ]'),
      chk('처음 만든 그 컨테이너 그대로다 (새로 만든 것이 아니다)', '[ -s /tmp/work/.id ] && [ "$(docker inspect -f \'{{.Id}}\' notes 2>/dev/null)" = "$(cat /tmp/work/.id)" ]'),
      chk('멈추기 전에 적어 둔 메모가 그대로 있다', '[ "$(docker exec notes cat /root/notes.txt 2>/dev/null)" = "note-$(cat /tmp/work/.tok)" ]'),
      chk('다시 시작되어 boot 줄이 두 번 쌓였다', '[ "$(docker exec notes grep -c boot /root/boot.log 2>/dev/null)" = 2 ]')])

# 3 ------------------------------------------------------------
b.nt('docker ps 의 PORTS 칸을 읽어 컨테이너를 찾아 멈추기',
     '**상황** — 쇼핑몰 서버에 `shop-cart`, `shop-search`, `shop-auth`, `shop-pay`, `shop-mail` 컨테이너가 떠 있습니다. 알림은 이렇게 왔습니다. "**호스트의 9003 포트**로 들어오는 요청을 받는 컨테이너에서 메모리가 새고 있음." 어느 이름이 9003 인지는 알려 주지 않았고, 서버를 새로 올릴 때마다 연결이 달라집니다.\n\n그 컨테이너 **하나만 멈추세요**(지우지는 않습니다). 나머지 네 개는 계속 실행 중이어야 합니다.',
     '`docker ps` 의 PORTS 칸에는 `0.0.0.0:호스트포트->컨테이너포트/tcp` 모양으로 보입니다. 화살표 **왼쪽**이 호스트 쪽입니다. 숫자 9003 이 화살표 오른쪽에 적힌 컨테이너도 섞여 있으니 잘 읽으세요.',
     "docker ps\n# 0.0.0.0:9003->80/tcp 처럼 화살표 왼쪽이 9003 인 줄의 NAMES 가 답이다 (8080->9003 은 컨테이너 쪽 포트)\ndocker stop $(docker ps -q --filter publish=9003)   # 찾은 이름을 직접 docker stop 이름 으로 써도 된다 (이름은 실행할 때마다 달라진다)",
     PRE + r"""r=$(( $(date +%s) % 5 ))
spec() { case $1 in 0) echo 9001:80;; 1) echo 9002:80;; 2) echo 9003:80;; 3) echo 8080:9003;; 4) echo 9005:80;; esac; }
i=0
for nm in cart search auth pay mail; do
  docker run -d --name shop-$nm -p $(spec $(( (i + r) % 5 ))) nginx:alpine >/dev/null
  i=$((i+1))
done
""",
     [chk('호스트 9003 포트를 받는 컨테이너가 멈춰 있다 (지워지지 않았다)', 'f=0; for c in $(docker ps -aq); do p=$(docker inspect -f "{{range \\$k,\\$v := .HostConfig.PortBindings}}{{range \\$v}}{{.HostPort}} {{end}}{{end}}" $c); case " $p" in *" 9003 "*) f=1; [ "$(docker inspect -f "{{.State.Running}}" $c)" = false ] || exit 1;; esac; done; [ $f = 1 ]'),
      chk('나머지 네 개는 계속 실행 중이다', '[ "$(docker ps -q | wc -l | tr -d " ")" = 4 ] && [ "$(docker ps -aq | wc -l | tr -d " ")" = 5 ]')])

# 4 ------------------------------------------------------------
b.nt('컨테이너 안을 열어 보고 만료된 라이선스 파일이 든 것만 멈추기',
     '**상황** — `team-a` ~ `team-e` 컨테이너 다섯 개가 실행 중입니다. 다섯 중 **하나에만** 만료된 라이선스 파일 **`/srv/license.txt`** 가 들어 있습니다(나머지에는 `/srv` 폴더가 비어 있습니다). 어느 팀인지는 매번 다릅니다.\n\n컨테이너 안을 들여다보고 그 파일이 든 컨테이너 **하나만 멈추세요**(지우지는 않습니다). 나머지 넷은 계속 실행 중이어야 합니다.',
     '실행 중인 컨테이너 안에서 명령을 한 번 실행하는 명령을 `docker --help` 로 찾아 보세요. 폴더의 파일 목록을 보는 평범한 리눅스 명령을 그 안에서 실행하면 됩니다. 컨테이너가 다섯이니 하나씩 해 봐야 합니다.',
     "docker exec team-a ls /srv        # 컨테이너마다 이렇게 열어 본다 (b, c, d, e 도 같은 식)\n# license.txt 가 보인 컨테이너의 이름을 찾았다면 docker stop 이름 으로 멈춘다. 이름은 실행마다 다르다\n# 아래는 같은 일을 한 번에 하는 반복문이다\nfor t in a b c d e; do docker exec team-$t ls /srv | grep -q license.txt && docker stop team-$t; done\ndocker ps -a",
     PRE + r"""r=$(( $(date +%s) % 5 )); i=0
for t in a b c d e; do
  docker run -d --name team-$t alpine:3.19 sh -c 'mkdir -p /srv; [ "$1" = yes ] && echo expired > /srv/license.txt; sleep 3600' _ $([ $i = $r ] && echo yes || echo no) >/dev/null
  i=$((i+1))
done
sleep 1
""",
     [chk('license.txt 가 든 컨테이너는 정확히 하나이고 그것이 멈춰 있다 (지워지지 않았다)', 'n=0; for c in $(docker ps -aq); do if docker cp $c:/srv/license.txt - >/dev/null 2>&1; then n=$((n+1)); [ "$(docker inspect -f "{{.State.Running}}" $c)" = false ] || exit 1; fi; done; [ $n = 1 ]'),
      chk('나머지 넷은 계속 실행 중이다', '[ "$(docker ps -q | wc -l | tr -d " ")" = 4 ] && [ "$(docker ps -aq | wc -l | tr -d " ")" = 5 ]')])

# 5 ------------------------------------------------------------
b.nt('이름에 속지 말고 nginx 이미지로 도는 컨테이너를 찾아 지우기',
     '**상황** — 이름을 주지 않고 띄운 컨테이너가 여럿 있어서 도커가 `happy_turing` 같은 이름을 멋대로 붙였습니다. 그중에는 `nginx-proxy` 라는 이름을 직접 붙인 컨테이너도 있습니다. 정리해야 할 것은 **`nginx:alpine` 이미지로 돌고 있는 컨테이너**입니다.\n\n`nginx:alpine` 이미지로 돌고 있는 컨테이너를 **모두 지우세요**(실행 중이어도 지웁니다). 다른 이미지로 도는 컨테이너는 그대로 실행 중이어야 합니다.',
     '`docker ps` 의 IMAGE 칸을 보면 컨테이너가 어떤 이미지로 만들어졌는지 알 수 있습니다. 이름은 믿으면 안 됩니다. 실행 중인 컨테이너를 지우려면 한 번 멈춘 뒤 지우거나, `docker rm --help` 에서 옵션을 찾아 보세요.',
     "docker ps                  # IMAGE 칸이 nginx:alpine 인 줄의 NAMES 를 읽는다\n# 읽은 이름을 docker rm -f 이름1 이름2 처럼 적어 지운다 (이름은 실행마다 다르다). stop 뒤 rm 도 같다\n# 아래는 같은 일을 한 번에 하는 필터 방식이다\ndocker rm -f $(docker ps -aq --filter ancestor=nginx:alpine)\ndocker ps\n\n# 이름이 nginx-proxy 여도 이미지가 alpine:3.19 이면 지우지 않는다",
     PRE + r"""docker run -d nginx:alpine >/dev/null
docker run -d alpine:3.19 sleep 3600 >/dev/null
docker run -d alpine:3.19 sleep 3601 >/dev/null
docker run -d --name nginx-proxy alpine:3.19 sleep 3602 >/dev/null
docker run -d --name web-front nginx:alpine >/dev/null
docker ps -q --filter ancestor=alpine:3.19 | sort > /tmp/work/.keep
""",
     [chk('nginx:alpine 이미지로 만든 컨테이너가 하나도 남아 있지 않다', '[ -z "$(docker ps -aq --filter ancestor=nginx:alpine)" ]'),
      chk('다른 이미지로 도는 컨테이너 셋은 지우지 않고 그대로 실행 중이다', '[ -s /tmp/work/.keep ] && [ "$(docker ps -q --filter ancestor=alpine:3.19 | sort)" = "$(cat /tmp/work/.keep)" ] && [ "$(docker ps -aq | wc -l | tr -d " ")" = 3 ]'),
      chk('nginx-proxy 라는 이름의 컨테이너는 남아 있다', '[ "$(docker inspect -f "{{.State.Running}} {{.Config.Image}}" nginx-proxy 2>/dev/null)" = "true alpine:3.19" ]')])

# 6 choice -------------------------------------------------------
b.choice('멈췄다 다시 켠 컨테이너의 로그',
         '`docker run --name batch alpine:3.19 echo hello` 로 컨테이너를 한 번 실행했고 `hello` 를 출력한 뒤 끝났습니다. 이 컨테이너를 `docker start batch` 로 다시 켜고 끝나기를 기다린 뒤 `docker logs batch` 를 실행하면 무엇이 보일까요?',
         '`start` 는 새 컨테이너를 만드는 것이 아니라 있던 컨테이너를 다시 켭니다. 로그는 컨테이너에 딸려 있습니다.',
         ['`hello` 가 두 번 보인다. 같은 컨테이너라 이전 로그 뒤에 새 실행의 로그가 이어진다', '`hello` 가 한 번만 보인다. 다시 켜면 이전 실행의 로그는 지워지고 새 실행의 것만 남는다', '아무것도 안 보인다. 끝난 컨테이너는 다시 켜도 로그를 새로 만들지 않기 때문이다', '오류가 난다. 한 번 끝난 컨테이너는 start 로 다시 켤 수 없고 run 을 해야 하기 때문이다'], 0,
         '`docker start` 는 만들어져 있던 같은 컨테이너를 다시 켜므로 컨테이너에 딸린 로그도 그대로 남고, 다시 켠 실행의 출력이 뒤에 이어 붙습니다. 그래서 `hello` 가 두 번 보입니다(실제로 확인했습니다). 로그가 지워지는 것은 컨테이너를 `docker rm` 으로 지울 때입니다. 반대로 `docker run` 은 매번 새 컨테이너를 만들므로 이전 로그가 이어지지 않습니다.')

# 7 fill ---------------------------------------------------------
b.fill('exec 로 셸 화면을 쓰려면 -i 와 함께 붙이는 옵션',
       '실행 중인 `web` 컨테이너 안에서 셸을 열어 **직접 타자를 치며** 쓰려고 합니다. `-i` 로 입력을 열어 두고, 여기에 **터미널(TTY)을 붙이는** 옵션을 합쳐 `-i_` 모양으로 씁니다. 빈칸에 들어갈 글자를 고르세요.',
       '`docker exec --help` 의 옵션 설명에서 TTY 가 들어간 줄을 찾아 보세요. 나머지 글자는 각각 다른 일을 하는 옵션이거나 `docker exec` 에 없는 옵션입니다.',
       "docker exec -i{0} web sh", ['t', 'd', 'p', 'w'], [0],
       '`-t` 는 가짜 터미널(TTY)을 붙여서 프롬프트와 줄 편집이 사람이 쓰는 셸처럼 보이게 하고, `-i` 는 내 키보드 입력을 컨테이너에 넘겨 줍니다. 보통 `-it` 로 함께 씁니다. `-d` 는 백그라운드로 실행, `-w` 는 작업 폴더 지정이고, `-p` 는 `docker exec` 에 없는 옵션이라 오류가 납니다.')

# 8 order --------------------------------------------------------
b.order('컨테이너 안을 확인해 대상 하나만 멈추기',
        '컨테이너 여러 개 중 **`/srv/license.txt` 가 들어 있는 것 하나만** 멈추려 합니다. 컨테이너의 이름은 처음에는 모릅니다. 안을 확인하려면 이름이 필요하고, 멈추려면 파일이 든 컨테이너의 이름을 알아야 합니다. 멈췄는지 확인하는 일은 멈춘 뒤에 합니다. 카드를 작업한 순서대로 놓으세요.',
        '각 단계가 앞 단계의 결과(이름 목록, 확인 결과, 찾은 이름, 멈춘 상태)를 필요로 하는지 따져 보세요.',
        ['`docker stop` 에 그 이름을 넣어 그 컨테이너만 멈춘다', '`docker ps -a` 로 어느 것이 멈췄고 어느 것이 실행 중인지 확인한다', '`docker ps` 로 실행 중인 컨테이너들의 이름을 읽는다', '파일이 보인 컨테이너의 이름이 무엇인지 정한다', '각 이름마다 `docker exec 이름 ls /srv` 를 실행해 본다'], [2, 4, 3, 0, 1],
        '안을 들여다보려면 `docker exec 이름` 에 넣을 이름이 있어야 하므로 `docker ps` 로 목록부터 읽습니다. 그다음 각 컨테이너에 `ls /srv` 를 해 보고, 결과에서 `license.txt` 가 보인 컨테이너를 정한 뒤, 그 이름으로 `docker stop` 합니다. 마지막으로 `docker ps -a` 로 그 컨테이너만 Exited 이고 나머지는 Up 인지 확인합니다.')

if __name__ == '__main__':
    preview(b)
