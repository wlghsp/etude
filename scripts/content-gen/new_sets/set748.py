import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 748 도커 볼륨·네트워크 실전: 메모리 폴더(tmpfs 크기 제한) · 같은 별칭 두 대 · 내부 전용 네트워크 · 호스트 폴더를 가리키는 볼륨 · 볼륨 하위 폴더만 붙이기 · 파일 하나 마운트의 sed -i 함정 · 컨테이너 간 접속 차단
# 단원 34(네트워크와 볼륨)의 실습 보강. 샌드박스 docker(dind), 이미지는 alpine:3.19 와 nginx:alpine 만 쓴다.
#
# 비교한 세트와 이 세트가 새로운 이유
# - 228(볼륨 만들기·바인드 마운트·같은 네트워크 두 컨테이너·:ro·network connect): 기본 기능 첫걸음. 여기서는 드라이버 옵션(type=none,o=bind,device=)으로 "호스트 폴더를 가리키는 이름 있는 볼륨"을 만든다.
# - 520(볼륨 상황집: 빈 마운트·uid 권한·Read-only·바인드가 이미지 가림·디스크 정리), 551(볼륨 백업·복원·uid), 352(prune): 하위 폴더 마운트(volume-subpath)와 파일 하나 마운트의 inode 함정은 어디에도 없다.
# - 340·532·520:34(--read-only + --tmpfs /tmp): tmpfs 를 "읽기 전용 루트의 쓰기 구멍"으로만 썼다. 여기서는 캐시 폴더를 메모리로 올리고 크기 한도를 정하는 목적이다.
# - 498(--network-alias 하나, 고정 IP, --dns), 533(bridge 서브넷·이름 해석·connect), 519(active endpoints·다른 네트워크), 556(none·host·macvlan), 552(frontend/backend 분리): 같은 별칭을 두 컨테이너에 붙여 이름이 두 주소로 풀리게 하기, --internal 로 바꾸기(기본 경로 없음), bridge 옵션 enable_icc=false 는 없다.
# - 488(--volumes-from, --network container:), 743~745(컨테이너·이미지·compose 운영): 겹치지 않는다.
# - 퀴즈: 179·246 의 tmpfs/--internal/--network-alias 는 개념 문제. 이 세트의 퀴즈는 "없는 폴더를 가리키는 볼륨", tmpfs 볼륨의 size 옵션, 하위 폴더 볼륨 순서로 새 각도다.

CLEAN = ("rm -rf /tmp/q* /srv/*; docker rm -f $(docker ps -aq) >/dev/null 2>&1; docker network prune -f >/dev/null 2>&1; "
         "docker volume rm -f $(docker volume ls -q) >/dev/null 2>&1; "
         "for i in alpine:3.19 nginx:alpine; do docker image inspect $i >/dev/null 2>&1 || docker pull -q $i >/dev/null 2>&1; done; ")

b = SetBuilder(748, '도커 볼륨·네트워크 실전: 메모리 폴더·별칭·내부 네트워크·하위 폴더',
               '볼륨과 네트워크를 현장 상황으로 다룹니다. 캐시를 메모리 폴더(tmpfs)에 크기 제한으로 두기, 같은 별칭으로 두 대를 번갈아 부르기, 바깥으로 나가지 못하는 내부 전용 네트워크, 호스트 폴더를 가리키는 이름 있는 볼륨, 볼륨의 하위 폴더만 붙이기, 파일 하나만 마운트했을 때 sed -i 가 반영되지 않는 문제, 같은 네트워크 안의 컨테이너 간 접속 차단까지 직접 해 봅니다.',
               'docker', '도커', 34, 90, '🧱',
               [{"title": "Docker 볼륨 (하위 폴더·드라이버 옵션)", "url": "https://docs.docker.com/engine/storage/volumes/"}, {"title": "Docker tmpfs 마운트", "url": "https://docs.docker.com/engine/storage/tmpfs/"}, {"title": "Docker 브리지 네트워크", "url": "https://docs.docker.com/engine/network/drivers/bridge/"}], 748)

# 1 ------------------------------------------------------------
b.nt('캐시 폴더를 크기 제한 있는 메모리에 두기',
     '썸네일 서버가 `/cache` 에 임시 파일을 계속 쌓습니다. 이 폴더는 **디스크가 아니라 메모리**에 두고, 컨테이너가 다시 시작되면 **비워지게** 하며, 크기는 **16MB 를 넘지 않게** 막으려 합니다. (너무 작아서 쓸모없어지면 안 되니 4MB 이상은 쓸 수 있어야 합니다.)\n\n`alpine:3.19` 이미지로 컨테이너 `thumb` 을 **백그라운드**로 띄우고(`sleep 3600`), `/cache` 를 위 조건대로 설정하세요.',
     '`docker run --help` 에서 메모리 기반 파일시스템을 붙이는 옵션을 찾아 보세요. 크기 한도는 그 옵션 값에 함께 적을 수 있습니다. 어느 쪽이든 컨테이너 안에서 `df` 로 크기를 확인할 수 있습니다.',
     "docker run -d --name thumb --tmpfs /cache:size=16m alpine:3.19 sleep 3600\ndocker exec thumb df -k /cache\n\n# --tmpfs 경로:size=크기 — 메모리에 올린 폴더. 한도를 넘는 쓰기는 No space left on device 로 막히고, 컨테이너를 다시 시작하면 비워진다",
     CLEAN,
     [chk('thumb 이 실행 중이다', '[ "$(docker inspect -f \'{{.State.Running}}\' thumb 2>/dev/null)" = true ]'),
      chk('/cache 가 메모리 기반 파일시스템이다', 'docker exec thumb grep -q " /cache tmpfs " /proc/mounts'),
      chk('/cache 크기가 4MB 이상 16MB 이하다', 'S=$(docker exec thumb df -k /cache | tail -1 | awk \'{print $2}\'); [ -n "$S" ] && [ "$S" -ge 4096 ] && [ "$S" -le 16384 ]'),
      chk('한도를 넘는 쓰기는 막히고 작은 쓰기는 된다', 'R=1; docker exec thumb dd if=/dev/zero of=/cache/.p1 bs=1M count=3 >/dev/null 2>&1 || R=0; docker exec thumb dd if=/dev/zero of=/cache/.p2 bs=1M count=40 >/dev/null 2>&1 && R=0; docker exec thumb rm -f /cache/.p1 /cache/.p2; [ $R = 1 ]')])

# 2 ------------------------------------------------------------
b.nt('같은 이름 api 로 두 대를 번갈아 부르기',
     '`shop` 네트워크에서 `api-1` 과 `api-2`(둘 다 nginx, 응답 본문은 각자 자기 이름)가 실행 중입니다. 그런데 같은 네트워크의 다른 컨테이너가 `http://api` 로 부르면 **`api-1` 에게만** 갑니다. `api-2` 는 네트워크에 붙어 있기는 하지만 `api` 라는 이름이 없습니다.\n\n`http://api` 로 부를 때 **두 컨테이너가 번갈아** 응답하도록 고치세요. 컨테이너 이름(`api-1`, `api-2`)과 응답 내용은 그대로 두고, 둘 다 실행 중이어야 합니다.',
     '네트워크 안에서 컨테이너를 부르는 이름은 컨테이너 이름 말고도 따로 붙일 수 있고, 같은 이름을 여러 컨테이너에 붙이면 이름 조회 결과에 모두 나옵니다. 이미 연결된 컨테이너에 이름을 더 하려면 연결을 어떻게 다뤄야 할지 `docker network connect --help` 로 확인하세요.',
     "docker network disconnect shop api-2\ndocker network connect --alias api shop api-2\ndocker run --rm --network shop alpine:3.19 nslookup api\n\n# 같은 별칭(alias)을 가진 컨테이너가 둘이면 내장 DNS 가 그 이름에 두 주소를 모두 돌려준다. 요청을 반복하면 두 컨테이너가 번갈아 응답하는 것을 볼 수 있다(DNS 가 균등 분배를 보장하는 것은 아니다). 이미 연결된 상태에서는 별칭을 더할 수 없어 연결을 끊고 --alias 와 함께 다시 연결한다",
     CLEAN + "docker network create shop >/dev/null; "
     "docker run -d --name api-1 --network shop --network-alias api nginx:alpine >/dev/null; "
     "docker run -d --name api-2 --network shop nginx:alpine >/dev/null; "
     "for n in api-1 api-2; do docker exec $n sh -c \"echo $n > /usr/share/nginx/html/index.html\"; done; true",
     [chk('api-1 과 api-2 가 실행 중이다', '[ "$(docker inspect -f \'{{.State.Running}}\' api-1 2>/dev/null)" = true ] && [ "$(docker inspect -f \'{{.State.Running}}\' api-2 2>/dev/null)" = true ]'),
      chk('api 이름이 두 컨테이너의 주소로 풀린다', 'IPS=$(for n in api-1 api-2; do docker inspect -f \'{{.NetworkSettings.Networks.shop.IPAddress}}\' $n; done | sort | tr "\\n" " "); R=$(docker run --rm --network shop alpine:3.19 nslookup api 2>/dev/null | awk \'/^Address: [0-9]/{print $2}\' | sort | tr "\\n" " "); [ -n "$IPS" ] && [ "$IPS" = "$R" ]'),
      chk('http://api 요청이 두 컨테이너 모두에게 간다', 'S=$(docker run --rm --network shop alpine:3.19 sh -c \'for i in $(seq 40); do wget -qO- -T2 http://api; done\' | sort -u | tr "\\n" " "); [ "$S" = "api-1 api-2 " ]')])

# 3 ------------------------------------------------------------
b.nt('장부 DB 가 바깥으로 나가지 못하게 네트워크 바꾸기',
     '장부 시스템의 DB 컨테이너 `ledger-db` 는 앱 `ledger-app` 하고만 통신하면 되고, **바깥(인터넷)으로 나가는 길은 없어야** 합니다. 지금은 일반 네트워크 `ledger` 에 둘이 함께 붙어 있어서 DB 도 바깥으로 나갈 수 있는 상태입니다. (DB 역할은 nginx 가 대신하고, 앱은 `alpine:3.19` 입니다.)\n\n네트워크 이름 `ledger` 와 두 컨테이너 이름을 그대로 쓰면서, DB 가 바깥으로 나갈 수 없게 바꾸세요. 앱은 계속 `http://ledger-db` 로 DB 에 접속할 수 있어야 하고, 두 컨테이너는 `ledger` 네트워크에만 붙어 있어야 합니다.',
     '이미 만들어진 네트워크의 성격은 나중에 바꿀 수 없습니다. `docker network create --help` 에서 바깥과의 연결을 끊는 옵션을 찾아 보고, 컨테이너와 네트워크를 어떤 순서로 다시 만들어야 할지 생각해 보세요.',
     "docker rm -f ledger-db ledger-app\ndocker network rm ledger\ndocker network create --internal ledger\ndocker run -d --name ledger-db --network ledger nginx:alpine\ndocker run -d --name ledger-app --network ledger alpine:3.19 sleep 3600\ndocker exec ledger-app wget -qO- http://ledger-db | head -3\n\n# --internal 네트워크는 바깥으로 가는 기본 경로가 없다. 같은 네트워크 안의 컨테이너끼리는 이름으로 통신된다",
     CLEAN + "docker network create ledger >/dev/null; docker run -d --name ledger-db --network ledger nginx:alpine >/dev/null; docker run -d --name ledger-app --network ledger alpine:3.19 sleep 3600 >/dev/null; true",
     [chk('두 컨테이너가 실행 중이고 ledger 네트워크에만 붙어 있다', 'for n in ledger-db ledger-app; do [ "$(docker inspect -f \'{{.State.Running}}\' $n 2>/dev/null)" = true ] && [ "$(docker inspect -f \'{{range $k,$v := .NetworkSettings.Networks}}{{$k}} {{end}}\' $n)" = "ledger " ] || exit 1; done'),
      chk('앱이 이름으로 DB 에 접속된다', 'docker exec ledger-app wget -qO- -T3 http://ledger-db >/dev/null 2>&1'),
      chk('ledger 네트워크가 바깥과 연결되어 있지 않다', '[ "$(docker network inspect -f \'{{.Internal}}\' ledger 2>/dev/null)" = true ]'),
      chk('DB 컨테이너에 바깥으로 가는 기본 경로가 없다', '[ "$(docker exec ledger-db ip route 2>/dev/null | grep -c "^default")" = 0 ] && docker exec ledger-db ip route >/dev/null 2>&1')])

# 4 ------------------------------------------------------------
b.nt('호스트 폴더를 가리키는 이름 있는 볼륨 만들기',
     '호스트의 `/srv/reports` 폴더에 매일 보고서가 쌓이고, `seed.txt` 가 이미 들어 있습니다. 이 폴더를 컨테이너에서 **볼륨 이름 `reports`** 로 부르고 싶습니다. 파일을 복사해 새 볼륨에 넣는 것이 아니라, **볼륨에 쓴 파일이 호스트 `/srv/reports` 에 그대로 나타나야** 합니다. 이름 있는 볼륨이라서 컨테이너를 띄우는 쪽에서는 호스트 경로를 몰라도 됩니다.\n\n볼륨 `reports` 를 만들고, 컨테이너 `viewer`(`alpine:3.19`, `sleep 3600`, 백그라운드)에 그 볼륨을 `/data` 로 붙여 실행하세요.',
     '`docker volume create --help` 에서 드라이버 옵션(`--opt`)을 찾아 보세요. 기본 `local` 드라이버는 리눅스 mount 에 쓰는 형식·장치·옵션 값을 받습니다. 호스트의 폴더를 다른 위치에 한 번 더 붙이는 마운트 방식을 떠올려 보세요.',
     "docker volume create --driver local --opt type=none --opt o=bind --opt device=/srv/reports reports\ndocker run -d --name viewer -v reports:/data alpine:3.19 sleep 3600\ndocker exec viewer ls /data\n\n# local 드라이버에 type=none, o=bind, device=<호스트 폴더> 를 주면 볼륨이 그 폴더를 가리키는 바인드가 된다",
     CLEAN + "mkdir -p /srv/reports && echo \"seed-$(date +%s%N)\" > /srv/reports/seed.txt; true",
     [chk('viewer 가 실행 중이고 /data 에 reports 볼륨을 쓴다', '[ "$(docker inspect -f \'{{.State.Running}}\' viewer 2>/dev/null)" = true ] && [ "$(docker inspect -f \'{{range .Mounts}}{{if eq .Destination "/data"}}{{.Name}}{{end}}{{end}}\' viewer)" = reports ]'),
      chk('볼륨이 호스트 폴더를 가리키도록 만들어져 있다', 'docker volume inspect -f \'{{.Options}}\' reports 2>/dev/null | grep -q "/srv/reports"'),
      chk('호스트 폴더의 파일이 viewer 안에서 보인다', '[ -n "$(cat /srv/reports/seed.txt)" ] && [ "$(docker exec viewer cat /data/seed.txt 2>/dev/null)" = "$(cat /srv/reports/seed.txt)" ]'),
      chk('viewer 에서 쓴 파일이 호스트 폴더에 나타난다', 't=$(date +%s%N); docker exec viewer sh -c "echo $t > /data/.probe"; v=$(cat /srv/reports/.probe 2>/dev/null); rm -f /srv/reports/.probe; [ "$v" = "$t" ]')])

# 5 ------------------------------------------------------------
b.nt('한 볼륨에서 블로그 폴더만 웹 서버에 보여 주기',
     '볼륨 `sites` 하나에 `blog/` 와 `shop/` 폴더가 함께 들어 있습니다. `shop/` 에는 주문 파일이 있어서 블로그 웹 서버가 **보면 안 됩니다.** 볼륨을 쪼개거나 파일을 옮기지 말고, `nginx:alpine` 컨테이너 `blog-web` 을 백그라운드로 띄워 **`blog/` 폴더의 내용만** nginx 의 웹 루트(`/usr/share/nginx/html`)에 보이게 하세요.\n\n컨테이너 안 어디에서도 `shop/` 의 파일이 보이면 안 되고, `http://localhost` 로 블로그 첫 페이지가 나와야 합니다.',
     '볼륨을 통째로 붙이지 않고 볼륨 안의 하위 폴더만 붙일 수 있습니다. 짧은 `-v` 형식은 그 설정을 받지 못하니, 이름=값 으로 나열하는 `--mount` 형식을 쓰세요. 옵션 이름에 subpath 가 들어 있고, `docker run --help` 에는 나오지 않으니 첫 번째 문서 링크(Docker 볼륨)에서 찾아 보세요.',
     "docker run -d --name blog-web --mount type=volume,src=sites,dst=/usr/share/nginx/html,volume-subpath=blog nginx:alpine\ndocker exec blog-web ls /usr/share/nginx/html\ndocker exec blog-web wget -qO- http://localhost\n\n# --mount 의 volume-subpath 로 볼륨 안 하위 폴더만 마운트한다. 하위 폴더가 볼륨 안에 이미 있어야 한다",
     CLEAN + "docker volume create sites >/dev/null; t=$(date +%s%N); docker run --rm -v sites:/s alpine:3.19 sh -c \"mkdir /s/blog /s/shop; echo blog-$t > /s/blog/index.html; echo shop-$t > /s/shop/index.html; echo order > /s/shop/orders-$t.csv\" >/dev/null; true",
     [chk('blog-web 이 실행 중이고 sites 볼륨을 쓴다', '[ "$(docker inspect -f \'{{.State.Running}}\' blog-web 2>/dev/null)" = true ] && docker inspect -f \'{{range .Mounts}}{{.Name}} {{end}}\' blog-web | tr " " "\\n" | grep -qx sites'),
      chk('볼륨의 blog 와 shop 파일이 그대로 남아 있다', 'docker run --rm -v sites:/s:ro alpine:3.19 sh -c \'test -s /s/blog/index.html && ls /s/shop/orders-* >/dev/null 2>&1 && test -s /s/shop/index.html\''),
      chk('웹 루트에는 볼륨의 하위 폴더 blog 만 붙어 있다', '[ "$(docker inspect -f \'{{range .HostConfig.Mounts}}{{if eq .Target "/usr/share/nginx/html"}}{{.VolumeOptions.Subpath}}{{end}}{{end}}\' blog-web 2>/dev/null)" = blog ]'),
      chk('http://localhost 에 블로그 페이지가 나온다', 'B=$(docker run --rm -v sites:/s:ro alpine:3.19 cat /s/blog/index.html); [ -n "$B" ] && [ "$(docker exec blog-web wget -qO- -T3 http://localhost 2>/dev/null)" = "$B" ]'),
      chk('컨테이너 안 어디에도 shop 폴더의 파일이 없다', 'docker exec blog-web true 2>/dev/null && [ -z "$(docker exec blog-web find / -path /proc -prune -o -path /sys -prune -o \\( -name "orders-*" -o -name "shop" \\) -print 2>/dev/null)" ]')])

# 6 ------------------------------------------------------------
b.nt('호스트에서 sed -i 로 고친 설정이 컨테이너에 반영되지 않는다',
     '`proxy` 컨테이너는 `/conf/app.conf` 를 읽습니다. 이 파일은 호스트의 `/srv/app/app.conf` 한 개를 읽기 전용으로 붙인 것입니다. 운영자가 호스트에서 `sed -i` 로 `upstream` 값을 `app-green` 으로 바꿨는데, 컨테이너 안에서는 **여전히 옛 값**이 보입니다. 파일 내용이 아니라 마운트 방식 때문입니다.\n\n컨테이너 안 `/conf/app.conf` 가 호스트 파일과 같아지게 하고, **앞으로 호스트에서 `sed -i` 로 고쳐도 바로 반영되게** `proxy` 를 다시 띄우세요. 이름 `proxy`, 이미지 `alpine:3.19`(`sleep 3600`), 컨테이너 안 경로 `/conf/app.conf` 와 **읽기 전용**은 그대로 유지합니다.',
     '`sed -i` 는 같은 파일을 고쳐 쓰는 것이 아니라 새 파일을 만들어 이름을 바꿔 치웁니다. 컨테이너가 붙잡고 있는 것이 무엇이었는지 생각해 보세요. 호스트의 `ls -i` 로 `sed -i` 전후의 번호 변화를 볼 수 있습니다.',
     "docker rm -f proxy\ndocker run -d --name proxy -v /srv/app:/conf:ro alpine:3.19 sleep 3600\ndocker exec proxy cat /conf/app.conf\n\n# 파일 하나를 마운트하면 그 파일(inode)에 묶인다. sed -i 가 새 파일로 바꿔 치우면 컨테이너는 옛 파일을 계속 본다. 파일이 든 폴더를 마운트하면 경로로 찾으므로 새 파일이 보인다",
     CLEAN + "mkdir -p /srv/app && printf 'upstream=app-blue:8080\\nworkers=2\\n' > /srv/app/app.conf; "
     "docker run -d --name proxy -v /srv/app/app.conf:/conf/app.conf:ro alpine:3.19 sleep 3600 >/dev/null; sed -i 's/app-blue/app-green/' /srv/app/app.conf; true",
     [chk('proxy 가 실행 중이고 /conf/app.conf 는 쓸 수 없다', '[ "$(docker inspect -f \'{{.State.Running}}\' proxy 2>/dev/null)" = true ] && docker exec proxy test -f /conf/app.conf && ! docker exec proxy sh -c \': >> /conf/app.conf\' 2>/dev/null'),
      chk('컨테이너 안 파일이 호스트 파일과 같다', '[ -n "$(cat /srv/app/app.conf)" ] && [ "$(docker exec proxy cat /conf/app.conf 2>/dev/null)" = "$(cat /srv/app/app.conf)" ]'),
      chk('호스트에서 sed -i 로 다시 고쳐도 반영된다', 't=$(date +%s%N); cp /srv/app/app.conf /tmp/q_conf.bak; sed -i "s/^workers=.*/workers=$t/" /srv/app/app.conf; v=$(docker exec proxy grep "^workers=" /conf/app.conf 2>/dev/null); cat /tmp/q_conf.bak > /srv/app/app.conf; rm -f /tmp/q_conf.bak; [ "$v" = "workers=$t" ]')])

# 7 ------------------------------------------------------------
b.nt('같은 네트워크여도 컨테이너끼리는 접속하지 못하게',
     '외부 사용자의 코드를 돌려 주는 서비스를 만듭니다. 컨테이너 `guest-a`(nginx)와 `guest-b`(`alpine:3.19`, `sleep 3600`)는 서로 다른 사용자의 것이라서 **서로 접속할 수 없어야** 합니다. 대신 각자 바깥으로 나가는 길은 있어야 하고, 이름 조회(`guest-a` 같은 이름)는 평소처럼 돼야 합니다. (바깥과 끊는 네트워크를 쓰라는 뜻이 아닙니다.)\n\n네트워크 **`guest`** 를 만들고 두 컨테이너를 **같은 `guest` 네트워크**에 백그라운드로 띄우세요. 컨테이너 사이 접속만 막혀야 합니다.',
     '`docker network create --help` 의 `--opt` 와 Docker 문서의 브리지 드라이버 옵션 표에서 컨테이너 간 통신을 다루는 항목(ICC, inter-container communication)을 찾아 보세요.',
     "docker network create --opt com.docker.network.bridge.enable_icc=false guest\ndocker run -d --name guest-a --network guest nginx:alpine\ndocker run -d --name guest-b --network guest alpine:3.19 sleep 3600\ndocker exec guest-b wget -qO- -T3 http://guest-a   # 시간 초과\n\n# enable_icc=false 인 브리지 네트워크는 컨테이너 사이의 접속을 막는다. 이름은 풀리고 바깥으로 나가는 경로는 그대로다",
     CLEAN,
     [chk('두 컨테이너가 실행 중이고 guest 네트워크에 있다', 'for n in guest-a guest-b; do [ "$(docker inspect -f \'{{.State.Running}}\' $n 2>/dev/null)" = true ] && docker inspect -f \'{{range $k,$v := .NetworkSettings.Networks}}{{$k}}\n{{end}}\' $n | grep -qx guest || exit 1; done'),
      chk('guest-a 는 자기 안에서 정상적으로 응답한다', 'docker exec guest-a wget -qO- -T3 http://localhost >/dev/null 2>&1'),
      chk('guest-b 가 guest-a 에 접속하지 못한다', 'A=$(docker inspect -f \'{{.NetworkSettings.Networks.guest.IPAddress}}\' guest-a 2>/dev/null); [ -n "$A" ] && ! docker exec guest-b wget -qO- -T3 http://$A >/dev/null 2>&1'),
      chk('이름 조회와 바깥 경로는 그대로다', 'docker exec guest-b nslookup guest-a >/dev/null 2>&1 && docker exec guest-b ip route | grep -q "^default"')])

# 8 (choice) ---------------------------------------------------
b.choice('없는 폴더를 가리키는 볼륨',
         '호스트에 `/srv/nodir` 폴더가 **없는** 상태에서 다음 두 명령을 차례로 실행했습니다.\n\n`docker volume create -o type=none -o o=bind -o device=/srv/nodir v1`\n`docker run --rm -v v1:/x alpine:3.19 true`\n\n어떻게 될까요?',
         '볼륨을 만드는 것과 컨테이너가 그 볼륨을 실제로 붙이는 것은 다른 시점입니다. 장치 경로를 확인하는 시점이 언제일지 생각해 보세요.',
         ['볼륨은 만들어지고, 실행할 때 마운트가 실패해 오류가 난다', '볼륨 생성 때 폴더가 없다는 오류가 나고 볼륨은 안 생긴다', '도커가 빈 폴더 `/srv/nodir` 를 만들어 주고 정상 실행된다', '볼륨은 만들어지고, 빈 임시 폴더가 붙은 채 정상 실행된다'], 0,
         '`local` 드라이버의 옵션은 볼륨을 만들 때 저장만 되고, 실제 mount 는 컨테이너가 그 볼륨을 붙이는 순간에 일어납니다. 그래서 `volume create` 는 성공하고, `docker run` 에서 `failed to mount local volume ... no such file or directory` 오류가 납니다. 호스트 경로를 직접 적는 `-v` 형식만 없는 폴더를 만들어 주며, 드라이버 옵션의 `device` 는 폴더를 만들어 주지 않습니다.')

# 9 (fill) -----------------------------------------------------
b.fill('메모리에 두는 볼륨의 크기 옵션',
       '컨테이너 여러 개가 같이 쓰는 **메모리 기반(tmpfs) 볼륨**을 4MB 로 제한해 만드는 명령입니다. 마지막 `--opt` 의 `o=` 값 자리를 채우세요.',
       'tmpfs 를 마운트할 때 용량을 정하는 mount 옵션의 이름입니다.',
       'docker volume create --driver local --opt type=tmpfs --opt device=tmpfs --opt o={0} ramvol', ['size=4m', 'quota=4m', 'limit=4m', 'max=4m'], [0],
       'tmpfs 의 용량은 mount 옵션 `size` 로 정합니다. 이 볼륨을 붙인 컨테이너 안에서 `df` 를 보면 4MB 로 나오고, 한도를 넘게 쓰면 `No space left on device` 가 납니다. `quota`·`limit`·`max` 는 tmpfs 의 mount 옵션이 아니라서 컨테이너가 볼륨을 붙일 때 실패합니다.')

# 10 (order) ---------------------------------------------------
b.order('볼륨의 하위 폴더만 웹 서버에 붙이는 순서',
        '아래 단계를 **실행해야 하는 순서**대로 놓으세요. 볼륨은 컨테이너를 띄울 때 자동으로 생기게 두지 않고 `docker volume create` 로 **직접 먼저** 만듭니다. 블로그 폴더가 비어 있으면 안 되고, 컨테이너가 잘 붙었는지 확인한 **다음에** 정리합니다.',
        '하위 폴더를 가리키는 마운트는 그 폴더가 볼륨 안에 이미 있어야 합니다. 쓰는 중인 볼륨은 지울 수 없습니다.',
        ['`docker run --rm -v sites:/s alpine:3.19 sh -c "mkdir /s/blog && echo hi > /s/blog/index.html"` 로 하위 폴더와 첫 페이지를 만든다', '`docker volume rm sites` 로 볼륨을 지운다', '`docker exec web wget -qO- http://localhost` 로 블로그 페이지가 나오는지 확인한다', '`docker volume create sites` 로 볼륨을 만든다', '`docker rm -f web` 으로 웹 서버 컨테이너를 지운다', '`docker run -d --name web --mount type=volume,src=sites,dst=/usr/share/nginx/html,volume-subpath=blog nginx:alpine` 으로 하위 폴더만 붙여 실행한다'],
        [3, 0, 5, 2, 4, 1],
        '볼륨을 먼저 만들고, 그 안에 `blog` 폴더와 첫 페이지를 채웁니다. 존재하지 않는 하위 폴더를 `volume-subpath` 로 붙이면 `cannot access path ... no such file or directory` 오류가 나므로 폴더가 먼저 있어야 합니다. 그다음 하위 폴더만 붙여 웹 서버를 실행하고 `wget` 으로 확인한 뒤, 정리할 때는 볼륨을 쓰는 컨테이너를 먼저 지워야 볼륨을 지울 수 있습니다.')

if __name__ == '__main__':
    preview(b)
