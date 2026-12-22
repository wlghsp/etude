import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1420: 도커 단원 34(네트워크와 볼륨) 실습 — 퀴즈 179(네트워크와 볼륨 심화) 자리에 둔다(최종 순서는 리드가 정한다). 실습 5개(퀴즈 없음).
# 근거: 2026-12-22 공개 분야 실습 빈틈 채우기(/tmp/fill/brief.md).
# 비교한 세트: 단원 34 전부(142·239·179·246·209·254 퀴즈, 228·352·498·530·533·551·556·748·1274 실습)와 도커 분야 실습 전체 제목,
#   519·520(네트워크·볼륨 문제 해결), 349(--add-host host-gateway 를 /etc/hosts 에 넣어 보기), 488(--network container:), 1286(IP 로 컨테이너 찾아 격리).
#   겹치지 않게 고른 것:
#   - 1번: 349 는 --add-host 이름:host-gateway 가 /etc/hosts 에 들어가는 것만 본다. 여기는 도커 서버(호스트)에서 도는 서비스에 컨테이너가 실제로 접속하는 일로,
#     호스트 서비스가 127.0.0.1 에만 들어 안 되는 것까지 고친다(바깥으로는 열지 않고 docker0 주소에만).
#   - 2번: 209·254 는 -p 의 /udp 를 퀴즈로만 묻는다. 여기는 /udp 없이 띄운 수신기를 실제 UDP 로 시험해 고친다.
#   - 3번: 533 은 br-... 인터페이스를 읽기만 한다. 여기는 방화벽 규칙이 기대하는 브리지 이름(com.docker.network.bridge.name)과 같은 서브넷으로 네트워크를 다시 만들고
#     컨테이너는 다시 만들지 않고 다시 붙인다.
#   - 4번: 498·748 은 docker run 때 --network-alias 를 붙인다(748 은 두 대를 번갈아). 여기는 떠 있는 두 컨테이너 사이에서 별칭을 옮겨 blue→green 전환,
#     blue 는 되돌릴 수 있게 남긴다.
#   - 5번: 551 은 볼륨 하나를 tar 로 백업·복원한다. 여기는 라벨(backup=daily)로 대상을 고르는 야간 백업 스크립트이고, 채점이 새 라벨 볼륨을 만들어 스크립트를 다시 돌린다.
# 샌드박스 docker(dind, docker 29.10, busybox). 이미지는 alpine:3.19 만 쓴다. 값은 실행마다 무작위이고 기대값은 /var/tmp/.lab1420/ 에 둔다(학습자가 root 라 읽을 수 있지만 위협 모델 안).
# dind 에서 확인(2026-12-22): host-gateway 는 기본 bridge 의 게이트웨이(docker0 주소)로 풀리고 사용자 정의 네트워크에서도 그 주소로 닿는다. 호스트의 nc 가 127.0.0.1 에만
#   들으면 연결이 거부되고, docker0 주소에서 들으면 된다(dind 의 INPUT 정책 ACCEPT). -p 5140:5140 은 tcp 만 연결해 UDP 는 컨테이너에 닿지 않고, /udp 를 붙이면 닿는다.
#   busybox nc -lu -w 1 은 첫 데이터그램을 받은 뒤 1초 조용하면 끝나므로 while 로 다시 듣게 했다. disconnect 후 --alias 없이 connect 하면 별칭이 빠진다.
#   blue 를 shop 에서 떼면 web 에서 blue 로 맺어 둔 TCP 연결로 보낸 데이터가 더는 닿지 않았다(보낸 쪽 Send-Q 에 남음). 그래서 4번 해설은 '무중단'이라 하지 않는다.
L = '/var/tmp/.lab1420'

def put(path, text):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"

PRE = ("docker rm -f -v $(docker ps -aq) >/dev/null 2>&1; docker network prune -f >/dev/null 2>&1; docker volume prune -af >/dev/null 2>&1; "
       "docker rmi -f logrx:1 >/dev/null 2>&1; [ -f /run/metrics.pid ] && kill $(cat /run/metrics.pid) 2>/dev/null; "
       f"rm -rf /tmp/work /srv/metrics /srv/collector /srv/backup /etc/firewall {L} /run/metrics.pid; mkdir -p /tmp/work {L}; "
       "docker image inspect alpine:3.19 >/dev/null 2>&1 || docker pull -q alpine:3.19 >/dev/null 2>&1; true\n")

def setup(body):
    return PRE + put('/tmp/work/.s.sh', 'set -e\ncd /tmp/work\numask 022\nrnd() { od -An -N4 -tu4 /dev/urandom | tr -d " "; }\n' + body) + ' && sh /tmp/work/.s.sh; rc=$?; rm -f /tmp/work/.s.sh; exit $rc'

GW = "gw=$(docker network inspect bridge -f '{{(index .IPAM.Config 0).Gateway}}')"

# 1: 도커 서버에서 도는 메트릭 서비스에 수집기 컨테이너가 닿지 않는다
S1 = setup(r'''mkdir -p /srv/metrics /srv/collector
echo "node_up 1 build=m$(rnd)" > /srv/metrics/value
printf '# 메트릭 서비스 설정\nLISTEN=127.0.0.1\nPORT=9100\n' > /srv/metrics/metrics.conf
cat > /srv/metrics/start.sh <<'EOF'
#!/bin/sh
# 메트릭 서비스를 (다시) 띄운다. 설정은 metrics.conf
. /srv/metrics/metrics.conf
[ -f /run/metrics.pid ] && kill "$(cat /run/metrics.pid)" 2>/dev/null && sleep 0.5
setsid nc -lk -s "$LISTEN" -p "$PORT" -e cat /srv/metrics/value </dev/null >/dev/null 2>&1 &
echo $! > /run/metrics.pid
echo "metrics listening on $LISTEN:$PORT"
EOF
cat > /srv/collector/run.sh <<'EOF'
#!/bin/sh
# 수집기 컨테이너를 (다시) 만든다
docker rm -f collector >/dev/null 2>&1
docker run -d --name collector --restart unless-stopped \
  -e METRICS_ADDR=localhost:9100 \
  alpine:3.19 sh -c 'while :; do h=${METRICS_ADDR%:*}; p=${METRICS_ADDR#*:}; echo "$(date +%T) $(nc -w2 $h $p </dev/null 2>&1 || echo fetch failed)"; sleep 2; done'
EOF
chmod +x /srv/metrics/start.sh /srv/collector/run.sh
sh /srv/metrics/start.sh >/dev/null
sh /srv/collector/run.sh >/dev/null
sleep 1
''')

# 2: /udp 없이 공개한 syslog 수신기
S2 = setup(r'''mkdir -p rx && cd rx
cat > Dockerfile <<'EOF'
FROM alpine:3.19
CMD ["sh", "-c", "echo 'logrx: listening on udp/5140, writing /var/log/rx.log'; while :; do nc -lu -p 5140 -w 1 >> /var/log/rx.log 2>/dev/null; done"]
EOF
docker build -q -t logrx:1 . >/dev/null
cd /tmp/work && rm -rf rx
docker run -d --name logrx -p 5140:5140 logrx:1 >/dev/null
''')

# 3: 방화벽 규칙은 br-pay 를 기대하는데 도커가 지은 이름은 br-<해시>
S3 = setup(r'''a=$(( $(rnd) % 200 + 20 )); c=$(( $(rnd) % 250 + 1 ))
sub="10.$a.$c.0/24"
docker network create --subnet $sub pay-net >/dev/null
docker run -d --name pay --network pay-net alpine:3.19 sleep 36000 >/dev/null
mkdir -p /etc/firewall
cat > /etc/firewall/pay.rules <<EOF
# 결제망 방화벽 규칙(보안팀 관리). 인터페이스 이름과 대역이 바뀌면 규칙이 아무것도 막지 못한다
-A FORWARD -i br-pay -s $sub -d 0.0.0.0/0 -p tcp --dport 443 -j ACCEPT
-A FORWARD -i br-pay -s $sub -j DROP
EOF
echo $sub > /var/tmp/.lab1420/sub3
docker inspect -f '{{.Id}}' pay > /var/tmp/.lab1420/pay3
''')

# 4: 별칭 app 을 blue 에서 green 으로
S4 = setup(r'''docker network create shop >/dev/null
docker run -d --name app-blue --network shop --network-alias app alpine:3.19 nc -lk -p 8080 -e echo version=blue >/dev/null
docker run -d --name app-green --network shop alpine:3.19 nc -lk -p 8080 -e echo version=green >/dev/null
docker run -d --name web --network shop alpine:3.19 sleep 36000 >/dev/null
for c in app-blue app-green web; do docker inspect -f '{{.Id}}' $c; done > /var/tmp/.lab1420/ids4
''')

# 5: 라벨로 백업 대상을 고르는 야간 백업
S5 = setup(r'''mkdir -p /srv/backup
all="orders-db media sessions audit-log cache-tmp"
# cache-tmp 는 뽑지 않고 늘 backup=none 이다(라벨 키만 보는 --filter label=backup 오답을 늘 걸러 내려고)
pick=$(printf 'orders-db\nmedia\nsessions\naudit-log\n' | shuf | head -$(( $(rnd) % 2 + 2 )))
for v in $all; do
  if echo "$pick" | grep -qx $v; then lab="--label backup=daily"; echo $v >> /var/tmp/.lab1420/yes5
  elif [ $v = cache-tmp ]; then lab="--label backup=none"; echo $v >> /var/tmp/.lab1420/no5
  else lab="--label team=ops"; echo $v >> /var/tmp/.lab1420/no5; fi
  docker volume create $lab $v >/dev/null
  m="$v-$(rnd)"; echo "$v $m" >> /var/tmp/.lab1420/mark5
  docker run --rm -v $v:/v alpine:3.19 sh -c "echo $m > /v/marker.txt; mkdir -p /v/sub; echo nested-$m > /v/sub/data.txt"
done
''')

b = SetBuilder(1420, '도커 네트워크·볼륨 현장 작업: 호스트 서비스에 닿기, UDP 공개, 브리지 이름 고정, 별칭 전환, 라벨로 고르는 볼륨 백업',
               '도커 서버에서 자주 하는 네트워크·볼륨 작업을 진짜 도커로 합니다. 컨테이너가 도커 서버(호스트)에서 도는 서비스에 이름으로 닿게 하고, '
               'UDP 로 받는 수신기를 바르게 공개하고, 방화벽 규칙에 맞춰 네트워크의 브리지 인터페이스 이름을 고정하고, 떠 있는 두 컨테이너 사이에서 서비스 별칭을 옮겨 '
               '전환하고, 라벨이 붙은 볼륨만 골라 백업하는 스크립트를 만듭니다.',
               'docker', '도커', 34, 169, '🛣️',
               [{"title": "docker run --add-host (host-gateway)", "url": "https://docs.docker.com/reference/cli/docker/container/run/#add-host"},
                {"title": "포트 공개 (-p, /udp)", "url": "https://docs.docker.com/engine/network/port-publishing/"},
                {"title": "Bridge 네트워크 드라이버 옵션", "url": "https://docs.docker.com/engine/network/drivers/bridge/#options"},
                {"title": "docker network connect --alias", "url": "https://docs.docker.com/reference/cli/docker/network/connect/"},
                {"title": "docker volume ls --filter", "url": "https://docs.docker.com/reference/cli/docker/volume/ls/"}], 1420)
b.use_case = '컨테이너가 서버의 다른 서비스에 닿지 않거나, UDP 로그가 안 들어오거나, 서비스 이름이 가리키는 버전을 바꾸거나, 볼륨 백업 대상을 정할 때 바로 쓰는 작업이에요.'

# 1
b.nt('도커 서버에서 도는 메트릭 서비스에 컨테이너가 닿게 하기',
     '이 터미널이 도커 서버(호스트)입니다. 호스트에서 메트릭 서비스가 포트 9100 으로 돌고(`/srv/metrics/start.sh`, 설정 `/srv/metrics/metrics.conf`), '
     '수집기 컨테이너 `collector` 가 그 값을 2초마다 받아 로그에 찍어야 합니다(`/srv/collector/run.sh` 로 만듦). 지금 `docker logs collector` 에는 `fetch failed` 만 보입니다.\n\n'
     '다음처럼 고치세요.\n'
     '1. 메트릭 서비스는 **도커 브리지(docker0) 주소에서만** 듣게 하세요. 외부에 열리면 안 되니 `0.0.0.0` 은 쓰지 않습니다. 설정을 고친 뒤 `start.sh` 로 다시 띄웁니다.\n'
     '2. `collector` 는 IP 를 박아 넣지 말고 **`host.docker.internal:9100`** 으로 접속하게 하세요. 리눅스 도커에서는 이 이름이 저절로 생기지 않으니, '
     '도커가 호스트 주소로 바꿔 주는 값으로 이름을 넣어 다시 만드세요(`run.sh` 를 고쳐 다시 실행).',
     '컨테이너 안의 `localhost` 는 컨테이너 자신입니다. docker0 주소는 `ip addr show docker0` 나 기본 `bridge` 네트워크의 Gateway 로 나옵니다. '
     '호스트가 무엇을 어디서 듣는지는 `netstat -ltn` 으로 봅니다. `docker run` 의 `--add-host 이름:값` 에서 값 자리에 쓸 수 있는 예약어가 있습니다.',
     GW + "\nnetstat -ltn | grep 9100\n"
     "sed -i \"s/^LISTEN=.*/LISTEN=$gw/\" /srv/metrics/metrics.conf\nsh /srv/metrics/start.sh\nnetstat -ltn | grep 9100\n"
     "sed -i 's#METRICS_ADDR=localhost:9100#METRICS_ADDR=host.docker.internal:9100#; s#--restart unless-stopped#--restart unless-stopped --add-host host.docker.internal:host-gateway#' /srv/collector/run.sh\n"
     "sh /srv/collector/run.sh\nsleep 3\ndocker logs --tail 2 collector\n\n"
     "# 컨테이너의 localhost 는 컨테이너 자신이다. host-gateway 는 docker0 주소로 바뀌어 /etc/hosts 에 들어간다.\n"
     "# 호스트 서비스가 127.0.0.1 에서만 들으면 컨테이너에서는 닿지 않는다. 0.0.0.0 은 바깥에도 열리니 docker0 주소에만 묶는다",
     S1,
     [chk('메트릭 서비스가 도커 브리지 주소에서만 듣는다',
          GW + "; l=$(netstat -ltn 2>/dev/null | awk '$4 ~ /:9100$/ {print $4}'); [ \"$l\" = \"$gw:9100\" ]"),
      chk('collector 가 IP 대신 host.docker.internal 이름으로 접속한다',
          "docker inspect -f '{{json .HostConfig.ExtraHosts}}' collector 2>/dev/null | grep -qE 'host\\.docker\\.internal[:=]host-gateway' && "
          "docker inspect -f '{{range .Config.Env}}{{println .}}{{end}}' collector | grep -qx 'METRICS_ADDR=host.docker.internal:9100' && "
          "[ \"$(docker inspect -f '{{.State.Running}}' collector)\" = true ]"),
      chk('collector 가 지금 메트릭 값을 받아 온다',
          "t=build=c$(od -An -N4 -tu4 /dev/urandom | tr -d ' '); echo \"node_up 1 $t\" > /srv/metrics/value; "
          "i=0; while [ $i -lt 10 ]; do docker logs --tail 3 collector 2>&1 | grep -q \"$t\" && exit 0; sleep 1; i=$((i+1)); done; exit 1")])

# 2
b.nt('UDP 로 받는 로그 수신기를 바르게 공개하기',
     '장비들이 syslog 를 **UDP 5140** 으로 이 서버에 보내고, 컨테이너 `logrx`(이미지 `logrx:1`)가 컨테이너 안 UDP 5140 으로 받아 `/var/log/rx.log` 에 적습니다. '
     '그런데 `docker run -d --name logrx -p 5140:5140 logrx:1` 로 띄운 뒤로 로그가 하나도 들어오지 않습니다.\n\n'
     '원인을 찾아 `logrx` 를 다시 만들어, 호스트의 **UDP 5140** 으로 보낸 로그가 컨테이너의 `/var/log/rx.log` 에 쌓이게 하세요(이름·이미지는 그대로). '
     '호스트에서 `echo test | nc -u -w1 127.0.0.1 5140` 으로 직접 보내 확인할 수 있습니다.',
     '`docker port logrx` 로 지금 무엇이 연결되어 있는지 보세요. `-p` 에 프로토콜을 적지 않으면 무엇으로 연결될까요? 포트 연결은 떠 있는 컨테이너에서 바꿀 수 없어 다시 만들어야 합니다.',
     "docker port logrx\necho test1 | nc -u -w1 127.0.0.1 5140; docker exec logrx cat /var/log/rx.log\n"
     "docker rm -f logrx\ndocker run -d --name logrx -p 5140:5140/udp logrx:1\ndocker port logrx\nsleep 1\n"
     "echo test2 | nc -u -w1 127.0.0.1 5140\nsleep 1\ndocker exec logrx cat /var/log/rx.log\n\n"
     "# -p 5140:5140 은 tcp 만 연결한다(docker port 에 5140/tcp). UDP 는 -p 5140:5140/udp 처럼 적는다.\n"
     "# 같은 포트를 둘 다 받으려면 -p 를 두 번(tcp, udp) 적는다",
     S2,
     [chk('logrx 가 logrx:1 이미지로 돈다',
          "[ \"$(docker inspect -f '{{.State.Running}} {{.Config.Image}}' logrx 2>/dev/null)\" = 'true logrx:1' ]"),
      chk('호스트의 UDP 5140 이 컨테이너 UDP 5140 으로 연결된다', "docker port logrx 5140/udp 2>/dev/null | grep -q ':5140$'"),
      chk('호스트로 보낸 UDP 로그가 컨테이너에 쌓인다',
          "t=syslog-$(od -An -N4 -tu4 /dev/urandom | tr -d ' '); "
          "i=0; while [ $i -lt 4 ]; do echo \"$t\" | nc -u -w1 127.0.0.1 5140; docker exec logrx grep -q \"$t\" /var/log/rx.log 2>/dev/null && exit 0; sleep 1; i=$((i+1)); done; exit 1")])

# 3
b.nt('방화벽 규칙에 맞춰 네트워크의 브리지 이름 고정하기',
     '결제 컨테이너 `pay` 가 사용자 정의 네트워크 `pay-net` 에 붙어 돕니다. 보안팀의 방화벽 규칙(`/etc/firewall/pay.rules`)은 이 네트워크의 호스트 쪽 인터페이스가 '
     '**`br-pay`** 라고 가정하는데, 도커가 만든 인터페이스 이름은 `br-` 뒤에 해시가 붙은 이름이라 규칙이 아무것도 막지 못합니다.\n\n'
     '`pay-net` 을 **같은 이름, 같은 서브넷**으로 다시 만들되 호스트 쪽 브리지 인터페이스 이름이 `br-pay` 가 되게 하세요. '
     '`pay` 컨테이너는 **지우거나 다시 만들지 말고** 새 `pay-net` 에 다시 붙여 계속 돌게 하세요. 규칙 파일은 고치지 않습니다.',
     '지금 이름은 `ip link` 로, 서브넷은 `docker network inspect pay-net` 으로 봅니다. 컨테이너가 붙어 있으면 네트워크를 지울 수 없으니 먼저 떼어 냅니다. '
     'bridge 드라이버는 `docker network create -o 키=값` 으로 인터페이스 이름 옵션을 받습니다(문서의 bridge 드라이버 옵션 표 참고).',
     "ip link | grep br-\nsub=$(docker network inspect pay-net -f '{{(index .IPAM.Config 0).Subnet}}'); echo $sub\n"
     "docker network disconnect pay-net pay\ndocker network rm pay-net\n"
     "docker network create --subnet $sub -o com.docker.network.bridge.name=br-pay pay-net\n"
     "docker network connect pay-net pay\nip addr show br-pay\ndocker exec pay ip -4 addr show eth0\n\n"
     "# 브리지 이름 옵션은 네트워크를 만들 때만 정할 수 있다. 컨테이너는 disconnect/connect 로 다시 붙이면 되고 다시 만들 필요가 없다",
     S3,
     [chk('pay-net 의 호스트 쪽 인터페이스 이름이 br-pay 다',
          "[ \"$(docker network inspect pay-net -f '{{index .Options \"com.docker.network.bridge.name\"}}' 2>/dev/null)\" = br-pay ] && ip link show br-pay >/dev/null 2>&1"),
      chk('서브넷이 처음과 같다', f"[ \"$(docker network inspect pay-net -f '{{{{(index .IPAM.Config 0).Subnet}}}}' 2>/dev/null)\" = \"$(cat {L}/sub3)\" ]"),
      chk('처음 pay 컨테이너가 그대로 새 pay-net 에 붙어 돈다',
          f"[ \"$(docker inspect -f '{{{{.Id}}}}' pay 2>/dev/null)\" = \"$(cat {L}/pay3)\" ] && [ \"$(docker inspect -f '{{{{.State.Running}}}}' pay)\" = true ] && "
          "[ \"$(docker inspect -f '{{(index .NetworkSettings.Networks \"pay-net\").NetworkID}}' pay 2>/dev/null)\" = \"$(docker network inspect -f '{{.Id}}' pay-net)\" ] && "
          "docker exec pay ip -4 addr show eth0 | grep -q \"inet $(cut -d. -f1-3 " + L + "/sub3)\\.\"")])

# 4
b.nt('서비스 별칭을 blue 에서 green 으로 옮겨 전환하기',
     '네트워크 `shop` 에서 `web` 은 주문 API 를 이름 **`app`**(포트 8080)으로 부릅니다. 지금 `app` 은 `app-blue` 에 붙은 별칭이고, 새 버전 `app-green` 은 같은 네트워크에서 '
     '별칭 없이 시험을 마친 채 떠 있습니다.\n\n'
     '`web` 에서 `app` 이 **`app-green` 으로만** 풀리게 전환하세요. 문제가 생기면 바로 되돌릴 수 있게 **`app-blue` 는 지우지 말고 `shop` 에 붙은 채로** 계속 돌게 두고, '
     '세 컨테이너 모두 다시 만들지 않습니다. `docker exec web nc app 8080 </dev/null` 로 어느 쪽이 답하는지 볼 수 있습니다.',
     '별칭은 컨테이너를 네트워크에 붙일 때 정해집니다. 떠 있는 컨테이너를 네트워크에서 떼었다가 다시 붙일 수 있고, 붙일 때 별칭을 줄 수도 있습니다. '
     '`docker inspect` 의 `NetworkSettings.Networks.shop.Aliases` 로 확인하세요.',
     "docker exec web nc app 8080 </dev/null\n"
     "docker network disconnect shop app-green\ndocker network connect --alias app shop app-green\n"
     "docker network disconnect shop app-blue\ndocker network connect shop app-blue\n"
     "docker exec web nslookup app\ndocker exec web nc app 8080 </dev/null\n"
     "docker inspect -f '{{.Name}} {{json .NetworkSettings.Networks.shop.Aliases}}' app-blue app-green\n\n"
     "# green 에 먼저 별칭을 주면 잠깐 두 대가 함께 app 으로 풀려 새 이름 조회는 이어지지만, blue 를 떼는 순간 blue 에 맺혀 있던 연결은 더는 오가지 못한다(사실상 끊긴다).\n"
     "# 그다음 blue 를 별칭 없이 다시 붙인다.\n"
     "# 되돌릴 때는 반대로 한다. blue 는 app-blue 라는 이름으로 계속 닿는다",
     S4,
     [chk('web 에서 app 이 app-green 으로만 풀린다',
          "g=$(docker inspect -f '{{.NetworkSettings.Networks.shop.IPAddress}}' app-green 2>/dev/null); [ -n \"$g\" ] && "
          "[ \"$(docker exec web nslookup app 2>/dev/null | awk '/^Address/ && $2 !~ /:53$/ {print $2}' | grep . | sort -u)\" = \"$g\" ]"),
      chk('app-blue 는 shop 에 붙은 채로 돌고 app 별칭이 없다',
          "[ \"$(docker inspect -f '{{.State.Running}}' app-blue 2>/dev/null)\" = true ] && docker inspect -f '{{json .NetworkSettings.Networks.shop}}' app-blue | grep -q NetworkID && "
          "! docker inspect -f '{{json .NetworkSettings.Networks.shop.Aliases}}' app-blue | grep -q '\"app\"'"),
      chk('세 컨테이너를 다시 만들지 않았다',
          f"[ \"$(for c in app-blue app-green web; do docker inspect -f '{{{{.Id}}}}' $c 2>/dev/null; done)\" = \"$(cat {L}/ids4)\" ] && "
          "[ \"$(docker inspect -f '{{.State.Running}}' app-green)\" = true ] && [ \"$(docker inspect -f '{{.State.Running}}' web)\" = true ]")])

# 5
b.nt('라벨이 붙은 볼륨만 골라 백업하는 스크립트',
     '이 서버의 볼륨 중 매일 백업할 것에는 만들 때 라벨 **`backup=daily`** 를 붙이기로 했습니다(`docker volume ls` 로 볼륨을 보세요). '
     '앞으로 볼륨이 늘어도 스크립트를 고치지 않도록, 볼륨 이름을 적지 말고 라벨로 대상을 고르는 백업 스크립트 **`/srv/backup/nightly.sh`** 를 만드세요.\n\n'
     '- `backup=daily` 라벨이 붙은 볼륨마다 `/srv/backup/<볼륨 이름>.tar.gz` 를 만듭니다. 볼륨 안의 파일(하위 폴더 포함)이 압축 파일의 **맨 위**에 오게 합니다(예: `marker.txt` 또는 `./marker.txt`).\n'
     '- 라벨이 없거나 값이 다른 볼륨은 백업하지 않습니다.\n'
     '- 스크립트를 한 번 실행해 지금 대상들의 백업을 만들어 두세요. 채점은 라벨을 붙인 새 볼륨을 만든 뒤 `sh /srv/backup/nightly.sh` 를 다시 실행해 봅니다.',
     '볼륨과 라벨은 `docker volume ls --format \'{{.Name}} {{.Labels}}\'` 로 함께 볼 수 있고, 라벨로 고르는 것은 `docker volume ls --filter label=키=값` 과 이름만 찍는 `-q` 로 합니다. 볼륨 내용은 그 볼륨을 붙인 일회용 alpine 컨테이너에서 '
     '`tar czf - -C 붙인경로 .` 로 표준 출력에 내보내 호스트 파일로 받으면 됩니다(`docker run --rm` 에 `-i` 는 필요 없습니다).',
     "docker volume ls --format '{{.Name}} {{.Labels}}'\nmkdir -p /srv/backup\n"
     "cat > /srv/backup/nightly.sh <<'EOF'\n#!/bin/sh\nset -e\nfor v in $(docker volume ls -q --filter label=backup=daily); do\n"
     "  docker run --rm -v \"$v\":/v:ro alpine:3.19 tar czf - -C /v . > /srv/backup/\"$v\".tar.gz\n  echo \"backed up $v\"\ndone\nEOF\n"
     "sh /srv/backup/nightly.sh\nls -l /srv/backup\ntar tzf /srv/backup/$(docker volume ls -q --filter label=backup=daily | head -1).tar.gz\n\n"
     "# 볼륨 라벨은 만든 뒤에 바꿀 수 없다(docker volume 에 label 수정 명령이 없음). 대상에서 빼려면 새 볼륨으로 옮겨야 하니 만들 때 정한다",
     S5,
     [chk('라벨이 붙은 볼륨마다 내용이 맞는 백업이 있다',
          f"for v in $(cat {L}/yes5); do f=/srv/backup/$v.tar.gz; [ -s $f ] || exit 1; d=$(mktemp -d); tar xzf $f -C $d 2>/dev/null || exit 1; "
          f"m=$(awk -v v=$v '$1==v {{print $2}}' {L}/mark5); [ \"$(cat $d/marker.txt 2>/dev/null)\" = \"$m\" ] && [ \"$(cat $d/sub/data.txt 2>/dev/null)\" = \"nested-$m\" ] || exit 1; rm -rf $d; done"),
      chk('라벨이 없거나 다른 볼륨은 백업하지 않았다', f"for v in $(cat {L}/no5); do [ ! -e /srv/backup/$v.tar.gz ] || exit 1; done"),
      chk('라벨을 붙인 새 볼륨도 스크립트가 찾아 백업하고, 값이 다른 새 볼륨은 백업하지 않는다',
          "n=chk$(od -An -N4 -tu4 /dev/urandom | tr -d ' '); w=wk$(od -An -N4 -tu4 /dev/urandom | tr -d ' '); "
          "docker volume create --label backup=daily $n >/dev/null && docker volume create --label backup=weekly $w >/dev/null && "
          "docker run --rm -v $n:/v alpine:3.19 sh -c \"echo $n > /v/marker.txt\" && timeout 12 sh /srv/backup/nightly.sh >/dev/null 2>&1; "
          "d=$(mktemp -d); tar xzf /srv/backup/$n.tar.gz -C $d 2>/dev/null; ok=$(cat $d/marker.txt 2>/dev/null); [ -e /srv/backup/$w.tar.gz ] && ok=weekly-too; "
          "rm -rf $d /srv/backup/$n.tar.gz /srv/backup/$w.tar.gz; docker volume rm $n $w >/dev/null 2>&1; [ \"$ok\" = \"$n\" ]")])

if __name__ == '__main__':
    preview(b)
