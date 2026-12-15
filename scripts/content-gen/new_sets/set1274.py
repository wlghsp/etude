import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1274: 도커 단원 34(네트워크와 볼륨) 실습 — 실습 4개(퀴즈 없음). 단원 34 는 실습 32.4%.
# 근거: 2026-12-15 Jiho "작업 계속 진행하자" / "병렬로 에이전트 돌려서 작업량을 늘려줘"(코디네이터 전달).
# 비교한 세트(new_sets·migrations·02_content_snapshot 을 명령과 한국어 표현으로 grep): 단원 34 전부(퀴즈 142·239·179·246·209·254,
#   실습 228·533·551·748·530·352·498·556), 519(네트워크 상황집: Pool overlaps·기본 경로 없음), 520(볼륨 상황집: 바인드가 이미지 가림·옛 내용),
#   743(이름 없는 볼륨·시작 전에 파일 넣기), 488·1055(--network container:), 1250~1268·1300~1315(새로 쓴 세트).
#   겹치지 않게: (1) 두 네트워크에 붙은 컨테이너의 기본 경로를 gw-priority 로 정하기 — 533 은 network connect 로 붙이기만, 519 는 기본 경로가 없는 경우,
#   gw-priority 는 어디에도 없음. (2) --ip-range·--aux-address 로 동적 주소 범위와 예약 주소 — 498 은 --subnet·--ip 고정 IP, 519 는 서브넷 겹침,
#   ip-range·aux-address 는 어디에도 없음. (3) 빈 이름 있는 볼륨에 이미지 내용이 복사되는 것을 volume-nocopy 로 막기 — 520 은 복사가 "도움이 되는" 쪽
#   (바인드 대신 볼륨), nocopy 는 어디에도 없음. (4) 네트워크 MTU(com.docker.network.driver.mtu) — 어디에도 없음.
#   검토했지만 뺀 것: --network-alias(498·748), --internal(748), --subnet/--ip(498), tar 백업(551), o=bind 볼륨·volume-subpath·tmpfs(748),
#   익명 볼륨·volume prune(352·743), enable_icc(748).
# 샌드박스 docker(dind, docker 29.x, busybox 셸, alpine:3.19 만 씀). 2026-12-15 클라우드 dind(dt-c, 29.1.0)에서 확인:
#   두 네트워크에 붙은 컨테이너는 gw-priority 가 같으면(기본 0) 붙인 순서와 상관없이 mgmt 쪽(uplink 보다 앞)이 기본 경로였다(na/nb, app/zops 도 이름 앞쪽).
#   docker network connect --gw-priority N 은 실행 중에도 기본 경로를 바로 바꾸고 inspect 의 GwPriority 에 남는다. docker restart 뒤에도 유지.
#   컨테이너 안에서 ip route replace·ip link set mtu 는 NET_ADMIN 이 없어 Operation not permitted.
#   enable_ip_masquerade=false 네트워크는 iptables nat POSTROUTING 에 MASQUERADE 규칙이 없다.
#   --ip-range 를 주면 --ip 없는 컨테이너는 그 범위의 첫 주소부터 받고, --aux-address 주소를 --ip 로 달라면 "Address already in use".
#   이름 있는 볼륨이 비어 있으면 새 컨테이너를 만들 때마다 이미지 내용이 다시 복사된다(지웠던 파일이 되살아남). -v 이름:경로:nocopy 와
#   --mount ...,volume-nocopy 는 복사하지 않는다. 앞쪽은 HostConfig.Binds 에, 뒤쪽은 HostConfig.Mounts[].VolumeOptions.NoCopy 에 남는다.
#   -o com.docker.network.driver.mtu=1400 이면 컨테이너 쪽 인터페이스 mtu 가 1400.
#   이 dind 의 이름은 2자 이상이어야 한다. 정답 값은 /tmp/work/.* (위협 모델 안).

def put(path, text):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"

PRE = ("docker rm -f -v $(docker ps -aq) >/dev/null 2>&1; docker network prune -f >/dev/null 2>&1; docker volume prune -af >/dev/null 2>&1; "
       "docker rmi -f gallery:1 >/dev/null 2>&1; rm -rf /tmp/work; mkdir -p /tmp/work; "
       "docker image inspect alpine:3.19 >/dev/null 2>&1 || docker pull -q alpine:3.19 >/dev/null 2>&1; true\n")

def setup(body):
    return PRE + put('/tmp/work/.s.sh', 'set -e\ncd /tmp/work\numask 022\n' + body) + ' && sh /tmp/work/.s.sh; rc=$?; rm -f /tmp/work/.s.sh; exit $rc'

def rnd(v):
    return f"{v}=$(od -An -N4 -tu4 /dev/urandom | tr -d ' ')"

b = SetBuilder(1274, '도커 네트워크·볼륨 손연습: 두 네트워크 중 기본 경로 고르기, 동적 주소 범위와 예약 주소, 지운 샘플이 되살아나는 볼륨, 네트워크 MTU',
               '진짜 도커로 네트워크와 볼륨 설정을 고칩니다. 두 네트워크에 붙은 컨테이너가 어느 쪽으로 밖에 나갈지 정하고, 자동으로 주는 주소의 범위를 좁히고 '
               '쓰면 안 되는 주소를 예약하고, 빈 볼륨에 이미지 샘플 파일이 다시 복사되는 것을 막고, VPN 구간에 맞춰 네트워크 MTU 를 낮춥니다.',
               'docker', '도커', 34, 0, '🛣️',
               [{"title": "docker network connect (--gw-priority)", "url": "https://docs.docker.com/reference/cli/docker/network/connect/"},
                {"title": "docker network create (--ip-range, --aux-address)", "url": "https://docs.docker.com/reference/cli/docker/network/create/"},
                {"title": "Volumes (volume-nocopy)", "url": "https://docs.docker.com/engine/storage/volumes/"},
                {"title": "Bridge network driver options (mtu)", "url": "https://docs.docker.com/engine/network/drivers/bridge/"}], 1274)
b.use_case = '두 네트워크에 붙은 컨테이너가 엉뚱한 쪽으로 나가거나, 자동 주소가 고정 장비 주소와 겹치거나, 지운 샘플 파일이 볼륨에 되살아나거나, VPN 너머로 큰 패킷이 안 갈 때 직접 할 수 있어요.'

# 1 두 네트워크 중 기본 경로 고르기 (gw-priority)
S1 = setup(rnd('R') + r'''
X=$(( R % 200 + 30 ))
docker network create --subnet 10.$X.1.0/24 --gateway 10.$X.1.1 -o com.docker.network.bridge.enable_ip_masquerade=false mgmt >/dev/null
docker network create --subnet 10.$X.2.0/24 --gateway 10.$X.2.1 uplink >/dev/null
docker run -d --name shipper --network uplink alpine:3.19 sleep 100000 >/dev/null
docker network connect mgmt shipper
echo "10.$X.1.1 10.$X.2.1" > /tmp/work/.gw1
docker inspect -f '{{.Id}}' shipper > /tmp/work/.id1''')

b.nt('두 네트워크에 붙은 컨테이너가 관리망으로 밖에 나가려 한다',
     '로그 전송기 `shipper` 는 두 네트워크에 붙어 있습니다.\n'
     '- `uplink`: 바깥으로 나가는 길입니다.\n'
     '- `mgmt`: 모니터링 서버와만 이야기하는 관리망입니다. 바깥으로 나갈 때의 주소 변환(MASQUERADE)을 꺼 두었습니다.\n\n'
     '`uplink` 에 먼저 붙이고 `mgmt` 를 나중에 붙였는데도, `shipper` 안의 기본 경로(default)는 `mgmt` 의 게이트웨이를 가리킵니다.\n\n'
     '`shipper` 의 기본 경로가 `uplink` 의 게이트웨이를 가리키게 하세요. 컨테이너를 다시 시작해도 그대로여야 합니다.\n'
     '- `shipper` 는 지우거나 다시 만들지 말고 같은 컨테이너로 계속 돌게 하세요.\n'
     '- `mgmt` 에도 계속 붙어 있어야 합니다(모니터링용).',
     '`docker exec shipper ip route` 로 기본 경로를 보고, `docker network inspect -f \'{{json .IPAM.Config}}\' uplink` 로 게이트웨이를 확인하세요. '
     '컨테이너 안에서 `ip route replace` 는 권한(NET_ADMIN)이 없어 막힙니다. 컨테이너가 여러 네트워크에 붙으면 도커는 네트워크마다 붙은 '
     '`gw-priority` 값이 가장 큰 쪽을 기본 경로로 씁니다(모두 0 이면 도커가 고르고, 이 환경에서는 `mgmt` 가 됩니다). '
     '`docker network connect --help` 에서 우선순위 옵션을 찾아보세요. 이미 붙은 네트워크에는 다시 connect 할 수 없으니 한 번 떼었다 붙입니다. '
     '`docker inspect -f \'{{json .NetworkSettings.Networks}}\' shipper` 에서 네트워크별 `GwPriority` 를 볼 수 있습니다.',
     "docker exec shipper ip route                        # default via 10.X.1.1 (mgmt)\n"
     "iptables -t nat -S POSTROUTING | grep MASQUERADE     # mgmt 서브넷에는 MASQUERADE 가 없다\n"
     "docker network disconnect uplink shipper\n"
     "docker network connect --gw-priority 10 uplink shipper\n"
     "docker exec shipper ip route | grep default         # default via 10.X.2.1 (uplink)\n"
     "docker inspect -f '{{range $n, $e := .NetworkSettings.Networks}}{{$n}}={{$e.GwPriority}} {{end}}' shipper\n\n"
     "# gw-priority 가 가장 큰 네트워크가 기본 경로가 된다. 값은 컨테이너 설정에 남아 다시 시작해도 유지된다\n"
     "# mgmt 를 떼었다 --gw-priority -1 로 다시 붙여도 같은 결과다",
     S1,
     [chk('shipper 는 같은 컨테이너로 돌고 있다',
          '[ "$(docker inspect -f "{{.Id}} {{.State.Running}}" shipper 2>/dev/null)" = "$(cat /tmp/work/.id1) true" ]'),
      chk('shipper 는 uplink 와 mgmt 에 모두 붙어 있다',
          '[ "$(docker inspect -f "{{range \\$n, \\$e := .NetworkSettings.Networks}}{{\\$n}} {{end}}" shipper 2>/dev/null)" = "mgmt uplink " ]'),
      chk('기본 경로가 uplink 의 게이트웨이를 가리킨다',
          'set -- $(cat /tmp/work/.gw1); [ "$(docker exec shipper ip route 2>/dev/null | awk \'$1 == "default" {print $2, $3}\')" = "via $2" ]'),
      chk('uplink 의 gw-priority 가 mgmt 보다 크다(다시 시작해도 유지)',
          'set -- $(docker inspect -f "{{.NetworkSettings.Networks.uplink.GwPriority}} {{.NetworkSettings.Networks.mgmt.GwPriority}}" shipper 2>/dev/null); '
          '[ -n "$2" ] && [ "$1" -gt "$2" ]')])

# 2 동적 주소 범위와 예약 주소 (--ip-range, --aux-address)
S2 = setup(rnd('R') + '\n' + rnd('Q') + r'''
Y=$(( R % 200 + 30 ))
if [ $(( Q % 2 )) = 0 ]; then RB=128; RL=25; else RB=192; RL=26; fi
SZ=$(( 1 << (32 - RL) ))
AUX=$(( RB + 8 + Q % (SZ - 16) ))
PLC=$(( 10 + R % 90 ))
printf 'SUBNET=10.%s.0.0/24\nGATEWAY=10.%s.0.1\nRANGE=10.%s.0.%s/%s\nSCANNER=10.%s.0.%s\nPLC=10.%s.0.%s\n' $Y $Y $Y $RB $RL $Y $AUX $Y $PLC > /tmp/work/plan.txt
echo "10.$Y.0.0/24 10.$Y.0.1 10.$Y.0.$RB/$RL 10.$Y.0.$AUX 10.$Y.0.$PLC $RB $(( RB + SZ - 1 ))" > /tmp/work/.n2
docker network create --subnet 10.$Y.0.0/24 --gateway 10.$Y.0.1 plant >/dev/null
docker run -d --name hmi --network plant alpine:3.19 sleep 100000 >/dev/null
docker run -d --name plc --network plant alpine:3.19 sleep 100000 >/dev/null''')

b.nt('자동으로 주는 주소가 고정 장비 자리와 겹치지 않게',
     '공장 네트워크 `plant` 는 `docker network create --subnet ... plant` 로만 만들어져 있어, 컨테이너에 서브넷의 앞쪽 주소부터 자동으로 나눠 줍니다. '
     '그런데 이 서브넷의 앞쪽은 고정 주소를 쓰는 장비 자리입니다. 바뀐 주소 규칙은 다음과 같습니다(값은 `/tmp/work/plan.txt` 에 있습니다).\n\n'
     '- 서브넷과 게이트웨이는 지금과 같습니다.\n'
     '- 주소를 따로 정하지 않은 컨테이너(`--ip` 없음)는 정해진 동적 범위 안에서만 주소를 받아야 합니다.\n'
     '- 동적 범위 안의 한 주소는 바깥 스캐너 장비가 씁니다. 도커가 이 주소를 누구에게도 주지 않도록 `scanner` 라는 이름으로 예약하세요.\n'
     '- `plc` 컨테이너는 고정 주소를 씁니다.\n'
     '- `hmi` 컨테이너는 주소를 정하지 않고 동적 범위에서 받습니다.\n\n'
     '`plant` 를 이 규칙대로 다시 만들고, `plc` 와 `hmi` 가 `plant` 에 붙어 돌게 하세요.',
     '`docker network create --help` 에서 서브넷 안의 일부만 나눠 주는 옵션과, 도커가 쓰지 않게 주소를 빼 두는 옵션을 찾아보세요. '
     '네트워크의 주소 설정은 만든 뒤에 바꿀 수 없으니, 붙은 컨테이너를 떼고(`docker network disconnect`) 지운 다음 다시 만듭니다. '
     '고정 주소는 `docker network connect --ip 주소 plant plc` 처럼 붙일 때 줄 수 있습니다. '
     '`docker network inspect -f \'{{json .IPAM.Config}}\' plant` 로 결과를 확인하세요.',
     "cat /tmp/work/plan.txt\n"
     ". /tmp/work/plan.txt\n"
     "docker network disconnect plant hmi; docker network disconnect plant plc; docker network rm plant\n"
     "docker network create --subnet $SUBNET --gateway $GATEWAY --ip-range $RANGE --aux-address scanner=$SCANNER plant\n"
     "docker network connect --ip $PLC plant plc\n"
     "docker network connect plant hmi\n"
     "docker network inspect -f '{{json .IPAM.Config}}' plant\n"
     "docker network inspect -f '{{range .Containers}}{{.Name}} {{.IPv4Address}}{{println}}{{end}}' plant\n\n"
     "# --ip-range: --ip 없는 컨테이너는 이 범위에서만 주소를 받는다(--ip 로 정하는 고정 주소는 서브넷 안 어디든 된다)\n"
     "# --aux-address 이름=주소: 도커가 그 주소를 주지 않는다. --ip 로 그 주소를 달라고 해도 Address already in use",
     S2,
     [chk('plant 의 서브넷·게이트웨이·동적 범위가 계획대로다',
          'set -- $(cat /tmp/work/.n2); [ "$(docker network inspect -f "{{range .IPAM.Config}}{{.Subnet}} {{.Gateway}} {{.IPRange}}{{end}}" plant 2>/dev/null)" = "$1 $2 $3" ]'),
      chk('스캐너 주소가 scanner 라는 이름으로 예약되어 있다',
          'set -- $(cat /tmp/work/.n2); [ "$(docker network inspect -f "{{range .IPAM.Config}}{{index .AuxiliaryAddresses \\"scanner\\"}}{{end}}" plant 2>/dev/null)" = "$4" ]'),
      chk('plc 가 plant 에서 고정 주소로 돌고 있다',
          'set -- $(cat /tmp/work/.n2); [ "$(docker inspect -f "{{.State.Running}} {{.NetworkSettings.Networks.plant.IPAddress}}" plc 2>/dev/null)" = "true $5" ]'),
      chk('hmi 가 plant 에서 동적 범위 안의 주소로 돌고 있다',
          'set -- $(cat /tmp/work/.n2); ip=$(docker inspect -f "{{if .State.Running}}{{.NetworkSettings.Networks.plant.IPAddress}}{{end}}" hmi 2>/dev/null); '
          '[ "${ip%.*}." = "${1%.0/24}." ] && o=${ip##*.} && [ "$o" -ge "$6" ] && [ "$o" -le "$7" ] && [ "$ip" != "$4" ]'),
      chk('주소를 정하지 않은 새 컨테이너도 동적 범위에서 주소를 받는다',
          'set -- $(cat /tmp/work/.n2); ip=$(docker run --rm --network plant alpine:3.19 sh -c "ip -o -4 addr show eth0" 2>/dev/null | awk \'{print $4}\'); ip=${ip%/*}; '
          '[ "${ip%.*}." = "${1%.0/24}." ] && o=${ip##*.} && [ "$o" -ge "$6" ] && [ "$o" -le "$7" ]')])

# 3 빈 볼륨에 이미지 내용이 다시 복사된다 (volume-nocopy)
S3 = setup(rnd('R') + '\n' + rnd('Q') + r'''
mkdir -p q3/up
n=$(( Q % 3 + 2 ))
i=1; while [ $i -le $n ]; do echo "sample $R $i" > q3/up/sample-$R-$i.jpg; i=$((i+1)); done
printf 'FROM alpine:3.19\nCOPY up /srv/uploads\nCMD ["sleep", "100000"]\n' > q3/Dockerfile
docker build -q -t gallery:1 q3 >/dev/null; rm -rf q3
docker run -d --name gallery -v uploads:/srv/uploads gallery:1 >/dev/null
m=$(( R % 3 + 2 ))
i=1; while [ $i -le $m ]; do docker exec gallery sh -c "echo user $Q $i > /srv/uploads/u-$Q-$i.jpg"; i=$((i+1)); done
docker exec gallery sh -c 'cd /srv/uploads && md5sum u-*' > /tmp/work/.u3''')

b.nt('지운 샘플 사진이 볼륨에 되살아난다',
     '사진 서비스 `gallery` 는 이미지 `gallery:1` 로 돌고, 이름 있는 볼륨 `uploads` 를 `/srv/uploads` 에 붙여 사용자가 올린 사진(`u-*.jpg`)을 둡니다. '
     '이미지의 `/srv/uploads` 에는 개발할 때 쓰던 샘플 사진(`sample-*.jpg`)이 들어 있는데, 이것이 볼륨에 섞여 사용자 목록에 보입니다.\n\n'
     '지난번에 볼륨을 통째로 비운 뒤 컨테이너를 다시 만들었더니 샘플 사진이 또 나타났습니다.\n\n'
     '- 볼륨 `uploads` 에서 샘플 사진을 없애세요. 사용자 사진은 내용 그대로 남아야 합니다.\n'
     '- `gallery` 를 같은 이미지·같은 볼륨·같은 경로로 다시 만들되, 앞으로 볼륨이 비어 있을 때 컨테이너를 다시 만들어도 이미지의 파일이 볼륨으로 복사되지 않게 하세요.',
     '이름 있는 볼륨이 비어 있으면 도커는 컨테이너를 만들 때 이미지의 그 경로 내용을 볼륨으로 복사합니다. 비워 두면 다음에 또 복사됩니다. '
     '`-v 볼륨:경로:옵션` 의 세 번째 칸이나 `--mount type=volume,...` 의 옵션으로 이 복사를 끌 수 있습니다(`nocopy`). '
     '설정은 `docker inspect -f \'{{json .HostConfig.Binds}} {{json .HostConfig.Mounts}}\' gallery` 에서 볼 수 있습니다.',
     "docker exec gallery ls /srv/uploads\n"
     "docker exec gallery sh -c 'rm -f /srv/uploads/sample-*'\n"
     "docker rm -f gallery\n"
     "docker run -d --name gallery --mount type=volume,src=uploads,dst=/srv/uploads,volume-nocopy gallery:1\n"
     "docker exec gallery ls /srv/uploads\n\n"
     "# -v uploads:/srv/uploads:nocopy 도 같다\n"
     "# 시험: docker volume create t; docker run --rm -v t:/srv/uploads:nocopy gallery:1 ls /srv/uploads  -> 비어 있다",
     S3,
     [chk('gallery 가 gallery:1 로 돌고 uploads 볼륨이 /srv/uploads 에 붙어 있다',
          '[ "$(docker inspect -f "{{.State.Running}} {{.Config.Image}}" gallery 2>/dev/null)" = "true gallery:1" ] && '
          'docker inspect -f "{{range .Mounts}}{{.Type}} {{.Name}} {{.Destination}}{{println}}{{end}}" gallery | grep -qx "volume uploads /srv/uploads"'),
      chk('볼륨에 샘플 사진이 없다',
          'docker volume inspect uploads >/dev/null 2>&1 && ! docker run --rm -v uploads:/v alpine:3.19 ls /v | grep -q "^sample-"'),
      chk('사용자 사진은 내용 그대로 남아 있다',
          'docker run --rm -v uploads:/v alpine:3.19 sh -c "cd /v && md5sum u-*" 2>/dev/null | cmp -s - /tmp/work/.u3'),
      chk('gallery 의 볼륨 마운트는 이미지 내용을 복사하지 않는다(nocopy)',
          'docker inspect -f "{{range .HostConfig.Binds}}{{println .}}{{end}}" gallery | grep -Eq "^uploads:/srv/uploads:(.*,)?nocopy(,|$)" || '
          'docker inspect -f "{{range .HostConfig.Mounts}}{{.Source}} {{.Target}} {{if .VolumeOptions}}{{.VolumeOptions.NoCopy}}{{end}}{{println}}{{end}}" gallery | grep -qx "uploads /srv/uploads true"')])

# 4 네트워크 MTU
S4 = setup(rnd('R') + '\n' + rnd('Q') + r'''
set -- 1380 1400 1420 1450; shift $(( Q % 4 )); MTU=$1
Z=$(( R % 200 + 30 ))
echo "$MTU 10.$Z.8.0/24" > /tmp/work/.m4
docker network create --subnet 10.$Z.8.0/24 tunnel >/dev/null
docker run -d --name api --network tunnel alpine:3.19 sleep 100000 >/dev/null
echo "VPN 구간 MTU: $MTU" > /tmp/work/vpn.txt''')

b.nt('VPN 구간에 맞춰 네트워크 MTU 낮추기',
     '네트워크 `tunnel` 의 트래픽은 VPN 을 거쳐 다른 지점으로 갑니다. VPN 구간이 받을 수 있는 패킷 크기(MTU)는 `/tmp/work/vpn.txt` 에 적혀 있는데, '
     '`tunnel` 에 붙은 컨테이너의 인터페이스 MTU 는 그보다 큽니다.\n\n'
     '`tunnel` 네트워크가 컨테이너 인터페이스에 VPN 구간과 같은 MTU 를 주게 하고, `api` 컨테이너가 그 MTU 로 `tunnel` 에 붙어 돌게 하세요.\n'
     '- `tunnel` 의 서브넷은 방화벽 규칙에 적혀 있으니 지금과 같아야 합니다.',
     '`docker exec api cat /sys/class/net/eth0/mtu` 로 지금 값을 보세요. 컨테이너 안에서 `ip link set` 으로 바꾸는 것은 권한(NET_ADMIN)이 없어 막힙니다. '
     'bridge 드라이버는 `docker network create -o 이름=값` 으로 드라이버 옵션을 받고, MTU 옵션 이름은 `com.docker.network.driver.mtu` 입니다. '
     '옵션은 만든 뒤에 바꿀 수 없으니, 지금 서브넷을 `docker network inspect` 로 확인하고 다시 만드세요.',
     "cat /tmp/work/vpn.txt\n"
     "mtu=$(awk '{print $NF}' /tmp/work/vpn.txt)\n"
     "subnet=$(docker network inspect -f '{{range .IPAM.Config}}{{.Subnet}}{{end}}' tunnel)\n"
     "docker network disconnect tunnel api; docker network rm tunnel\n"
     "docker network create --subnet $subnet -o com.docker.network.driver.mtu=$mtu tunnel\n"
     "docker network connect tunnel api\n"
     "docker exec api ip -o link   # tunnel 쪽 인터페이스 mtu 확인\n\n"
     "# 옵션은 docker network inspect -f '{{json .Options}}' tunnel 에 남는다",
     S4,
     [chk('tunnel 의 서브넷이 그대로다',
          'set -- $(cat /tmp/work/.m4); [ "$(docker network inspect -f "{{range .IPAM.Config}}{{.Subnet}}{{end}}" tunnel 2>/dev/null)" = "$2" ]'),
      chk('tunnel 네트워크에 VPN 구간과 같은 MTU 옵션이 있다',
          'set -- $(cat /tmp/work/.m4); [ "$(docker network inspect -f "{{index .Options \\"com.docker.network.driver.mtu\\"}}" tunnel 2>/dev/null)" = "$1" ]'),
      chk('api 가 돌고 있고 tunnel 쪽 인터페이스 MTU 가 VPN 구간과 같다',
          'set -- $(cat /tmp/work/.m4); ip=$(docker inspect -f "{{if .State.Running}}{{.NetworkSettings.Networks.tunnel.IPAddress}}{{end}}" api 2>/dev/null); [ -n "$ip" ] && '
          'dev=$(docker exec api ip -o -4 addr | awk -v a="$ip" \'{split($4, p, "/"); if (p[1] == a) print $2}\') && [ -n "$dev" ] && '
          '[ "$(docker exec api cat /sys/class/net/$dev/mtu)" = "$1" ]')])

if __name__ == '__main__':
    preview(b)
