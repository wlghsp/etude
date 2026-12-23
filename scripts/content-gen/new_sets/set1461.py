import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1461: 로드밸런서 단원 142(Nginx 와 서비스 메시) 실습 — 1460(Nginx 로드밸런서 기초) 뒤에 둔다. 실습 6개 + 객관식 1 + 빈칸 1.
# 근거: 단원 142 에서 Nginx 를 진짜로 만지는 세트는 766(프록시 한 대)과 1460(upstream 분산)뿐이고, 운영 중 자주 만나는 요청 제한·캐시·WebSocket·큰 헤더 502·실제 클라이언트 주소는
#   Nginx 로 다룬 문제가 없다(2026-12-17 조정자 배정).
# 샌드박스 docker(dind): 게이트웨이 gw 는 nginx:1.26-alpine(worker 하나로 고정한 nginx.conf 를 마운트), 백엔드는 nginx:alpine(응답에 자기 이름·연결 번호를 적는다)과
#   nginx:alpine 의 busybox nc 로 만든 느린 서버·WebSocket 서버(sha1sum·base64 로 핸드셰이크를 진짜로 계산). 이미지 둘 다 quest-images.txt 에 있다. 네트워크는 10.89.0.0/24 고정,
#   cli 에는 손님 주소 10.89.0.200~215 를 붙여 주소별 제한·실제 IP 를 잰다.
# 비교한 세트: 766(proxy_pass·접두사·Host/XFF 넘기기·413·502(포트)/504(읽기 시간)·nginx -t·SPA), 1460(weight·backup·least_conn·ip_hash·max_fails·proxy_next_upstream·keepalive),
#   84(HAProxy 요청 빈도 제한 429·연결 제한 차이 퀴즈), 1025(HAProxy 서버별 동시 연결 상한), 1226(HAProxy 큰 쿠키 400 — 요청 쪽), 1227(HAProxy 꾸민 헤더 지우기), 63(Rate Limiting 원리 퀴즈).
# 새 각도(Nginx 만): limit_req 의 burst·nodelay 와 기본 503 을 429 로, limit_conn 으로 주소당 동시 다운로드 제한, proxy_cache 를 켰는데 늘 MISS(proxy_cache_valid 없음)와 장바구니 제외,
#   WebSocket 이 Upgrade 를 못 넘기고 3초 읽기 시간에 끊김, 응답 헤더가 커서 upstream sent too big header 502(proxy_buffer_size 를 올리면 busy_buffers 검사에 걸리는 함정),
#   앞단 LB 뒤에서 allow 가 LB 주소만 보는 문제를 real_ip 로 풀되 손님이 꾸민 X-Forwarded-For 는 믿지 않기(766 3번은 XFF 를 붙여 보내는 쪽, 여기는 받는 쪽).
#   퀴즈: proxy_cache_use_stale(백엔드가 죽었을 때 만료된 캐시), map 으로 Connection 헤더 정하기.

LIB = r'''
be() { mkdir -p /srv/be/$1; printf 'server {\n    listen 80;\n    default_type text/plain;\n    location / { return 200 "tok=%s name=%s conn=$connection uri=$request_uri\\n"; }\n}\n' "$2" "$1" > /srv/be/$1/default.conf; docker run -d --name $1 --network lab -v /srv/be/$1:/etc/nginx/conf.d nginx:alpine sh -c 'nginx; exec sleep 7200' >/dev/null; }
startgw() { docker run -d --name gw --network lab -v /srv/gw/nginx.conf:/etc/nginx/nginx.conf:ro -v /srv/gw/conf.d:/etc/nginx/conf.d nginx:1.26-alpine >/dev/null; docker run -d --name cli --network lab --cap-add NET_ADMIN --entrypoint sleep nginx:alpine 7200 >/dev/null; for i in $(seq 200 215); do docker exec cli ip addr add 10.89.0.$i/24 dev eth0; done; for i in $(seq 40); do docker exec cli curl -s -o /dev/null http://gw/ && break; sleep 0.5; done; docker inspect -f '{{.State.StartedAt}}' gw > /var/lib/gwstate; }
'''

NGINX_CONF = r"""worker_processes 1;
error_log /var/log/nginx/error.log notice;
pid /run/nginx.pid;
events { worker_connections 1024; }
http {
    include /etc/nginx/mime.types;
    default_type application/octet-stream;
    access_log /var/log/nginx/access.log;
    keepalive_timeout 65;
    include /etc/nginx/conf.d/*.conf;
}
"""

INIT = ("docker rm -f $(docker ps -aq) >/dev/null 2>&1; docker network rm lab >/dev/null 2>&1; rm -rf /srv/gw /srv/be /srv/lb /srv/slow.sh /srv/ws.sh /srv/ws.tok /var/lib/gwstate /var/lib/lab1461_*; "
        "for i in nginx:alpine nginx:1.26-alpine; do docker image inspect $i >/dev/null 2>&1 || docker pull -q $i >/dev/null 2>&1; done; "
        "docker network create --subnet 10.89.0.0/24 lab >/dev/null; mkdir -p /srv/gw/conf.d; "
        "cat > /srv/gw/nginx.conf <<'EOF'\n" + NGINX_CONF + "EOF\n" + LIB)

# 점검용 함수: Q = cli 에서 curl, RL = gw 설정을 다시 읽힌다
CK = r'''Q() { docker exec cli curl -s --max-time 8 "$@"; }; RL() { docker exec gw nginx -s reload >/dev/null 2>&1; sleep 1.5; }; C() { f=/var/lib/lab1461_c_$1; if [ "$2" = fresh ] || [ ! -s $f ] || [ $(( $(date +%s) - $(stat -c %Y $f) )) -gt 15 ]; then $1 > $f; fi; cat $f; }; '''
# 채점 시간(전체 15초) 안에 끝나도록 오래 걸리는 시나리오는 첫 점검에서 한 번 돌려 /var/lib/lab1461_c_* 에 두고, 뒤 점검은 15초 안의 결과를 다시 읽는다(따로 눌러도 스스로 다시 돈다)
NGT = 'docker exec gw nginx -t >/dev/null 2>&1'
STAY = '[ "$(docker inspect -f \'{{.State.Running}}\' gw 2>/dev/null)" = true ] && [ "$(docker inspect -f \'{{.State.StartedAt}}\' gw)" = "$(cat /var/lib/gwstate 2>/dev/null)" ]'
OK0 = chk('설정 문법이 올바르고 gw 가 지워지거나 다시 시작되지 않았다', NGT + ' && ' + STAY)
GWCONF = '`gw` 의 설정은 호스트의 `/srv/gw/conf.d/default.conf` 입니다(컨테이너 안 `/etc/nginx/conf.d` 에 마운트). 반영은 `gw` 를 지우거나 다시 만들지 말고 `docker exec gw nginx -t` 로 검사한 뒤 `docker exec gw nginx -s reload` 로 합니다.'
IFACE = '`cli` 에는 손님 주소 `10.89.0.200`~`10.89.0.215` 가 붙어 있어 `docker exec cli curl -s --interface 10.89.0.203 http://gw/` 처럼 보내는 주소를 고를 수 있습니다.'

b = SetBuilder(1461, 'Nginx 운영·장애 손연습: 요청 제한 429, 동시 연결 제한, 캐시 MISS, WebSocket, 큰 헤더 502, 실제 손님 주소',
               '운영 중인 nginx 에서 자주 만나는 상황을 진짜 nginx 로 고쳐 봅니다. 로그인 남용을 막되 짧은 연타는 통과시키는 요청 제한과 429, 한 사람이 다운로드를 수십 개 여는 것을 막는 동시 연결 제한, '
               '캐시를 켰는데 늘 MISS 인 이유, 3초 만에 끊기는 WebSocket, 응답 헤더가 커서 나는 502, 앞단 로드밸런서 뒤에서 손님 주소를 잃어버린 접근 제한까지 요청을 보내며 확인합니다.',
               'docker', '로드밸런서', 142, 92, '🌐',
               [{"title": "Nginx limit_req", "url": "https://nginx.org/en/docs/http/ngx_http_limit_req_module.html"},
                {"title": "Nginx limit_conn", "url": "https://nginx.org/en/docs/http/ngx_http_limit_conn_module.html"},
                {"title": "Nginx proxy 모듈(proxy_cache·proxy_buffer_size)", "url": "https://nginx.org/en/docs/http/ngx_http_proxy_module.html"},
                {"title": "Nginx WebSocket 프록시", "url": "https://nginx.org/en/docs/http/websocket.html"},
                {"title": "Nginx realip", "url": "https://nginx.org/en/docs/http/ngx_http_realip_module.html"}], 1461)

b.use_case = '로그인 남용·캐시 미스·WebSocket 끊김·큰 헤더 502·앞단 LB 뒤 접근 제한처럼 운영 중 Nginx 에서 자주 터지는 문제를 설정으로 바로 고칠 수 있어요.'

# 1 ------------------------------------------------------------
LOGIN = r'''n() { docker exec cli sh -c "for i in \$(seq $2); do curl -s -o /dev/null --max-time 5 --interface 10.89.0.$1 -w '%{http_code} %{time_total}\n' http://gw/login; done" | awk '{print $1; t+=$2} END {printf "ms=%d\n", t*1000}'; }; run1() { sleep 5.5; n 200 6 | sed 's/^/A:/'; n 201 14 | sed 's/^/B:/'; n 202 12 >/dev/null; n 203 3 | sed 's/^/C:/'; docker exec cli sh -c 'for i in $(seq 15); do curl -s -o /dev/null --max-time 5 --interface 10.89.0.202 -w "P:%{http_code}\n" http://gw/products; done'; }; '''
b.nt('로그인 연타는 통과시키고, 남용은 503 이 아니라 429 로 막기 (limit_req)',
     '`gw` 는 `/login` 에 주소마다 **초당 1개** 요청 제한(`limit_req`)을 걸어 두었습니다. 그런데 사용자가 로그인 버튼을 두 번 빠르게 누르면 두 번째 요청이 **503** 을 받아 "서버 장애"로 신고가 들어옵니다.\n\n'
     '`/srv/gw/conf.d/default.conf` 를 고쳐 다음을 모두 만족하게 하세요.\n'
     '- 평균 속도는 지금처럼 주소마다 초당 1개.\n'
     '- 한 주소가 순간적으로 **6개까지**(처음 1개 + 여유 5개)는 **기다리지 않고 바로** 200 을 받는다.\n'
     '- 그보다 많이 몰리면 **429**(Too Many Requests)로 거절한다. 503 은 나오면 안 된다.\n'
     '- `/login` 이 아닌 경로에는 제한이 없다.\n\n'
     + GWCONF + ' ' + IFACE + ' 예: `docker exec cli sh -c \'for i in $(seq 10); do curl -s -o /dev/null -w "%{http_code} " http://gw/login; done\'`',
     'limit_req 문서에서 `limit_req` 지시어의 매개변수 두 개(여유분, 기다리지 않기)와 거절할 때의 상태 코드를 정하는 지시어를 찾아 보세요.',
     "sed -i 's/limit_req zone=login;/limit_req zone=login burst=5 nodelay;\\n        limit_req_status 429;/' /srv/gw/conf.d/default.conf\ndocker exec gw nginx -t && docker exec gw nginx -s reload\nsleep 6\ndocker exec cli sh -c 'for i in $(seq 10); do curl -s -o /dev/null -w \"%{http_code} \" http://gw/login; done; echo'\n\n"
     "# burst 는 속도를 넘은 요청을 몇 개까지 받아 둘지, nodelay 는 받아 둔 요청을 속도에 맞춰 늦추지 않고 바로 보내게 한다(nodelay 가 없으면 연타가 1초씩 늦어진다).\n# 거절 코드의 기본값은 503 이라 장애와 헷갈린다. limit_req_status 429 로 \"너무 많이 보냈다\"를 분명히 알린다",
     INIT + "be app1 tok0; cat > /srv/gw/conf.d/default.conf <<'EOF'\nlimit_req_zone $binary_remote_addr zone=login:10m rate=1r/s;\nserver {\n    listen 80;\n    location /login {\n        limit_req zone=login;\n        proxy_pass http://app1;\n    }\n    location / {\n        proxy_pass http://app1;\n    }\n}\nEOF\nstartgw; true",
     [OK0,
      chk('쉬었다가 한 주소가 6개를 연달아 보내면 모두 200 이고 1.5초 안에 끝난다', CK + LOGIN + 'out=$(C run1 fresh); [ "$(echo "$out" | grep -c "^A:200$")" = 6 ] && [ "$(echo "$out" | sed -n "s/^A:ms=//p")" -lt 1500 ]'),
      chk('한 주소가 14개를 몰아 보내면 200 은 6~7개, 나머지는 429 이고 503 은 없다', CK + LOGIN + 'out=$(C run1); a=$(echo "$out" | grep -c "^B:200$"); c=$(echo "$out" | grep -c "^B:429$"); [ "$a" -ge 6 ] && [ "$a" -le 7 ] && [ $((a + c)) = 14 ] && [ "$(echo "$out" | sed -n "s/^B:ms=//p")" -lt 3000 ]'),
      chk('한 주소가 막혀도 다른 주소와 /login 이 아닌 경로는 바로 200 이다', CK + LOGIN + 'out=$(C run1); [ "$(echo "$out" | grep -c "^C:200$")" = 3 ] && [ "$(echo "$out" | grep -c "^P:200$")" = 15 ]')])

# 2 ------------------------------------------------------------
SLOW = ("cat > /srv/slow.sh <<'EOF'\nread -r m p v\nwhile read -r l; do [ \"${#l}\" -le 1 ] && break; done\ncase \"$p\" in /download*) sleep 3;; esac\nb=\"name=files uri=$p\"\n"
        "printf 'HTTP/1.0 200 OK\\r\\nContent-Type: text/plain\\r\\nContent-Length: %s\\r\\nConnection: close\\r\\n\\r\\n%s\\n' \"$((${#b}+1))\" \"$b\"\nEOF\n"
        "docker run -d --name files --network lab -v /srv/slow.sh:/h.sh:ro nginx:alpine nc -ll -p 80 -e sh /h.sh >/dev/null\n")
PAR = r'''run2() { docker exec cli sh -c "rm -f /tmp/r*; for i in 1 2 3 4; do curl -s -o /dev/null --max-time 8 --interface 10.89.0.204 -w 'D:%{http_code}\n' http://gw/download/\$i > /tmp/rd\$i & curl -s -o /dev/null --max-time 8 --interface 10.89.0.204 -w 'P:%{http_code}\n' http://gw/pages/\$i > /tmp/rp\$i & done; sleep 0.8; curl -s -o /dev/null --max-time 8 --interface 10.89.0.205 -w 'O:%{http_code}\n' http://gw/download/x; wait; cat /tmp/r*"; }; '''
b.nt('한 사람이 다운로드를 수십 개 동시에 열지 못하게 하기 (limit_conn)',
     '파일 서버 `files` 는 `/download/` 요청마다 약 3초 걸려 파일을 내려줍니다. 어떤 사용자가 다운로드 도구로 **한 주소에서 연결 수십 개**를 동시에 열어 다른 사람이 느려졌습니다.\n\n'
     '`gw` 를 고쳐 `/download/` 에서는 **한 클라이언트 주소당 동시에 2개**까지만 처리하고, 그 이상은 **기다리게 하지 말고 바로 거절**하세요(거절 코드는 nginx 기본값 그대로 둡니다). 다른 주소의 다운로드와 `/download/` 가 아닌 경로는 영향을 받지 않아야 합니다.\n\n'
     + GWCONF + ' ' + IFACE,
     '요청 **속도**가 아니라 지금 열려 있는 **연결 수**를 세는 모듈이 따로 있습니다. 키와 공유 메모리 영역은 http 단계에서 정하고, 실제 제한은 location 에 겁니다.',
     "cat > /srv/gw/conf.d/default.conf <<'EOF'\nlimit_conn_zone $binary_remote_addr zone=perip:10m;\nserver {\n    listen 80;\n    location /download/ {\n        limit_conn perip 2;\n        proxy_pass http://files;\n    }\n    location / {\n        proxy_pass http://files;\n    }\n}\nEOF\ndocker exec gw nginx -t && docker exec gw nginx -s reload\nsleep 1\ndocker exec cli sh -c 'for i in 1 2 3 4; do curl -s -o /dev/null -w \"%{http_code}\\n\" http://gw/download/$i & done; wait'\n\n"
     "# limit_conn 은 주소마다 \"지금 처리 중인\" 요청 수를 센다(limit_req 는 초당 요청 수). 넘으면 바로 거절하고 기본 코드는 503 이다(limit_conn_status 로 바꿀 수 있다)",
     INIT + SLOW + "cat > /srv/gw/conf.d/default.conf <<'EOF'\nserver {\n    listen 80;\n    location /download/ {\n        proxy_pass http://files;\n    }\n    location / {\n        proxy_pass http://files;\n    }\n}\nEOF\nstartgw; true",
     [OK0,
      chk('한 주소의 동시 다운로드 4개 중 2개만 200 이고 2개는 바로 503 이다', CK + PAR + 'out=$(C run2 fresh); [ "$(echo "$out" | grep -c "^D:200$")" = 2 ] && [ "$(echo "$out" | grep -c "^D:503$")" = 2 ]'),
      chk('그동안 다른 주소의 다운로드는 200 이다', CK + PAR + 'out=$(C run2); echo "$out" | grep -q "^O:200$"'),
      chk('그동안 같은 주소가 /download/ 가 아닌 경로로 동시에 보낸 4개는 모두 200 이다', CK + PAR + 'out=$(C run2); [ "$(echo "$out" | grep -c "^P:200$")" = 4 ]')])

# 3 ------------------------------------------------------------
b.nt('캐시를 켰는데 늘 MISS 일 때 (proxy_cache)',
     '상품 목록 API(`/products/`)는 모두에게 같은 내용이라 `gw` 에서 캐시하려고 `proxy_cache` 를 켜고 응답 헤더 `X-Cache-Status` 로 캐시 결과를 보이게 했습니다. 그런데 같은 주소를 몇 번 요청해도 **늘 `MISS`** 이고 백엔드가 매번 응답합니다(백엔드 응답의 `conn=` 이 매번 바뀝니다).\n\n'
     '`/srv/gw/conf.d/default.conf` 를 고쳐 다음을 만족하게 하세요.\n'
     '- `/products/` 의 **200 응답을 1분 동안** 캐시해, 같은 주소를 두 번째로 요청하면 `X-Cache-Status: HIT` 와 첫 응답과 **같은 본문**이 나온다.\n'
     '- 사용자마다 다른 장바구니 `/cart/` 는 **절대 캐시하지 않는다**(요청마다 백엔드가 응답).\n\n'
     + GWCONF + ' 확인: `docker exec cli curl -s -D - http://gw/products/1` 를 두 번.',
     '백엔드 응답에 `Cache-Control`·`Expires` 같은 캐시 헤더가 없으면, nginx 는 "얼마 동안 캐시할지"를 설정에서 따로 받아야 저장합니다. proxy 모듈에서 `proxy_cache_` 로 시작하는 지시어를 보세요. 캐시를 끄는 값도 있습니다.',
     "cat > /srv/gw/conf.d/default.conf <<'EOF'\nproxy_cache_path /var/cache/nginx/app levels=1:2 keys_zone=app:10m max_size=100m inactive=10m;\nserver {\n    listen 80;\n    proxy_cache app;\n    proxy_cache_valid 200 1m;\n    add_header X-Cache-Status $upstream_cache_status always;\n    location /products/ {\n        proxy_pass http://app1;\n    }\n    location /cart/ {\n        proxy_cache off;\n        proxy_pass http://app1;\n    }\n}\nEOF\ndocker exec gw nginx -t && docker exec gw nginx -s reload\nsleep 1\nfor i in 1 2; do docker exec cli curl -s -D - http://gw/products/1 | grep -E 'X-Cache|conn='; done\n\n"
     "# 백엔드가 캐시 기간을 알려 주지 않으면 proxy_cache 만으로는 아무것도 저장하지 않는다. proxy_cache_valid 로 코드별 기간을 정해야 한다.\n# server 단계의 proxy_cache 는 모든 location 에 물려 받으므로, 사용자별 응답은 proxy_cache off 로 따로 끈다",
     INIT + "be app1 tok0; cat > /srv/gw/conf.d/default.conf <<'EOF'\nproxy_cache_path /var/cache/nginx/app levels=1:2 keys_zone=app:10m max_size=100m inactive=10m;\nserver {\n    listen 80;\n    proxy_cache app;\n    add_header X-Cache-Status $upstream_cache_status always;\n    location /products/ {\n        proxy_pass http://app1;\n    }\n    location /cart/ {\n        proxy_pass http://app1;\n    }\n}\nEOF\nstartgw; true",
     [OK0,
      chk('새 /products/ 주소는 처음 MISS, 두 번째 HIT 이고 본문이 같다', CK + 'r=p$(od -An -N4 -tu4 /dev/urandom | tr -d " "); h1=$(Q -D - http://gw/products/$r); sleep 0.3; h2=$(Q -D - http://gw/products/$r); b1=$(echo "$h1" | grep "name=app1 "); b2=$(echo "$h2" | grep "name=app1 "); echo "$h1" | grep -qi "^X-Cache-Status: MISS" && echo "$h2" | grep -qi "^X-Cache-Status: HIT" && [ -n "$b1" ] && [ "$b1" = "$b2" ]'),
      chk('/cart/ 는 같은 주소를 세 번 요청해도 매번 백엔드가 응답한다', CK + 'r=c$(od -An -N4 -tu4 /dev/urandom | tr -d " "); out=$(for i in 1 2 3; do Q -D - http://gw/cart/$r; sleep 0.2; done); [ "$(echo "$out" | grep "name=app1 " | sort -u | wc -l)" = 3 ] && ! echo "$out" | grep -qi "^X-Cache-Status: HIT"')])

# 4 ------------------------------------------------------------
WS = ("cat > /srv/ws.sh <<'EOF'\nkey=; up=\nwhile read -r l; do\n  l=$(printf '%s' \"$l\" | tr -d '\\r')\n  [ -z \"$l\" ] && break\n  case \"$(printf '%s' \"${l%%:*}\" | tr A-Z a-z)\" in\n    sec-websocket-key) key=${l#*: };;\n    upgrade) up=$(printf '%s' \"${l#*: }\" | tr A-Z a-z);;\n  esac\ndone\n"
      "if [ -n \"$up\" ] && [ -z \"$key\" ]; then\n  printf 'HTTP/1.1 400 Bad Request\\r\\nContent-Type: text/plain\\r\\nContent-Length: 14\\r\\nConnection: close\\r\\n\\r\\nbad handshake\\n'; exit 0\nfi\n"
      "if [ \"$up\" != websocket ]; then\n  printf 'HTTP/1.1 426 Upgrade Required\\r\\nContent-Type: text/plain\\r\\nContent-Length: 13\\r\\nConnection: close\\r\\n\\r\\nneed upgrade\\n'; exit 0\nfi\n"
      "h=$(printf '%s' \"${key}258EAFA5-E914-47DA-95CA-C5AB0DC85B11\" | sha1sum | cut -c1-40 | sed 's/../\\\\x&/g')\nacc=$(printf \"$h\" | base64)\n"
      "printf 'HTTP/1.1 101 Switching Protocols\\r\\nUpgrade: websocket\\r\\nConnection: Upgrade\\r\\nSec-WebSocket-Accept: %s\\r\\n\\r\\n' \"$acc\"\n"
      "m=hello; printf \"\\\\x81\\\\x$(printf %02x ${#m})%s\" \"$m\"\nsleep 5\nm=\"tick-$(cat /tok)\"; printf \"\\\\x81\\\\x$(printf %02x ${#m})%s\" \"$m\"\nsleep 30\nEOF\n"
      "echo init > /srv/ws.tok; docker run -d --name chat --network lab -v /srv/ws.sh:/h.sh:ro -v /srv/ws.tok:/tok:ro nginx:alpine nc -ll -p 80 -e sh /h.sh >/dev/null\n")
WSREQ = r'''run4() { t=$(od -An -N4 -tu4 /dev/urandom | tr -d " "); echo "$t" > /srv/ws.tok; echo "T:$t"; docker exec cli sh -c 'printf "GET /ws/room1 HTTP/1.1\r\nHost: gw\r\nUpgrade: websocket\r\nConnection: Upgrade\r\nSec-WebSocket-Key: dGhlIHNhbXBsZSBub25jZQ==\r\nSec-WebSocket-Version: 13\r\n\r\n" > /tmp/wsreq; timeout 7 sh -c "(cat /tmp/wsreq; sleep 8) | nc gw 80"' | tr -d '\000-\010\177-\377'; }; '''
b.nt('WebSocket 채팅이 연결되지 않고, 붙어도 3초 만에 끊길 때',
     '채팅 서버 `chat` 은 WebSocket 으로 동작합니다. 연결되면 바로 `hello` 를 보내고, **5초 뒤** `tick-...` 메시지를 보냅니다. `gw` 는 `/ws/` 를 `chat` 으로 넘기는데, 지금은 브라우저가 연결을 열지 못합니다(`chat` 이 업그레이드 요청을 못 받아 426 을 돌려줍니다).\n\n'
     '`/srv/gw/conf.d/default.conf` 를 고쳐 다음을 만족하게 하세요.\n'
     '- `/ws/` 로 온 WebSocket 연결이 `101 Switching Protocols` 로 열리고, **조용한 5초가 지나도 끊기지 않고** `tick-...` 메시지까지 받는다.\n'
     '- 업그레이드를 요청하지 않은 **보통 HTTP 요청**은 업그레이드되지 않고 `chat` 의 426 을 그대로 받는다(Upgrade 헤더를 늘 붙이면 안 됩니다).\n'
     '- 다른 API(`/`)의 `proxy_read_timeout 3s` 는 그대로 둡니다.\n\n'
     + GWCONF + ' 확인: `docker exec cli curl -s --max-time 8 ws://gw/ws/room1` (받은 메시지가 출력됩니다).',
     'nginx 문서의 "WebSocket proxying" 을 보세요. 업그레이드는 HTTP/1.1 에서만 되고, `Upgrade`·`Connection` 은 다음 구간으로 넘어가지 않는 헤더라 직접 넘겨야 합니다. 연결된 뒤 조용한 시간은 어떤 timeout 에 걸릴까요?',
     "cat > /srv/gw/conf.d/default.conf <<'EOF'\nserver {\n    listen 80;\n    proxy_read_timeout 3s;\n    location /ws/ {\n        proxy_pass http://chat;\n        proxy_http_version 1.1;\n        proxy_set_header Upgrade $http_upgrade;\n        proxy_set_header Connection \"upgrade\";\n        proxy_read_timeout 1h;\n    }\n    location / {\n        proxy_pass http://app1;\n    }\n}\nEOF\ndocker exec gw nginx -t && docker exec gw nginx -s reload\nsleep 1\ndocker exec cli curl -s --max-time 8 ws://gw/ws/room1; echo\n\n"
     "# Upgrade·Connection 은 홉 간 헤더라 nginx 가 백엔드에 넘기지 않는다. HTTP/1.1 과 두 헤더를 직접 넘겨야 101 이 오간다($http_upgrade 라 보통 요청에는 Upgrade 가 붙지 않는다).\n# 연결된 뒤에는 메시지 사이 조용한 시간이 proxy_read_timeout 에 걸리므로 /ws/ 만 길게 잡는다",
     INIT + "be app1 tok0; " + WS + "cat > /srv/gw/conf.d/default.conf <<'EOF'\nserver {\n    listen 80;\n    proxy_read_timeout 3s;\n    location /ws/ {\n        proxy_pass http://chat;\n    }\n    location / {\n        proxy_pass http://app1;\n    }\n}\nEOF\nstartgw; true",
     [OK0,
      chk('WebSocket 연결이 101 로 열리고 hello 를 받는다', CK + WSREQ + 'out=$(C run4 fresh); echo "$out" | grep -q "^HTTP/1.1 101" && echo "$out" | grep -q "hello"'),
      chk('조용한 5초가 지나도 끊기지 않고 새 tick 메시지를 받는다', CK + WSREQ + 'out=$(C run4); t=$(echo "$out" | sed -n "s/^T://p"); [ -n "$t" ] && echo "$out" | grep -q "tick-$t"'),
      chk('보통 HTTP 요청은 업그레이드되지 않고 426 을 받는다', CK + '[ "$(Q -o /dev/null -w "%{http_code}" http://gw/ws/room1)" = 426 ] && Q http://gw/ | grep -q "name=app1 "')])

# 5 ------------------------------------------------------------
b.nt('로그인 응답만 502: upstream sent too big header',
     '`gw` 뒤의 `app1` 은 로그인(`/login`)에 성공하면 큰 세션 쿠키 세 개(`Set-Cookie` 헤더 세 줄, 합쳐서 약 9KB)를 돌려줍니다. 그런데 사용자는 로그인할 때만 **502 Bad Gateway** 를 받고, 다른 경로는 멀쩡합니다. `app1` 에 직접 요청하면 200 이 옵니다.\n\n'
     '`gw` 의 error 로그에서 원인을 찾고, `/srv/gw/conf.d/default.conf` 를 고쳐 `/login` 이 **200 과 큰 쿠키 헤더를 그대로** 돌려주게 하세요. 응답 버퍼링을 끄는 것(`proxy_buffering off`)으로는 풀리지 않습니다. 버퍼링을 꺼도 응답 헤더는 `proxy_buffer_size` 크기의 버퍼 하나로 읽기 때문입니다. 버퍼링은 켠 채로 헤더를 받을 공간을 늘립니다.\n\n'
     + GWCONF + ' error 로그는 `docker logs gw 2>&1 | tail` 로 봅니다.',
     '로그의 "while reading response header from upstream" 앞 문장을 보세요. 응답의 **첫 부분(헤더)** 을 읽는 버퍼 크기를 정하는 proxy 지시어가 있습니다. 그것만 키우면 `nginx -t` 가 다른 버퍼 크기 규칙을 들어 거절할 수 있으니 메시지대로 함께 맞춥니다.',
     "docker logs gw 2>&1 | grep 'too big header'\nsed -i 's#proxy_pass http://app1;#proxy_pass http://app1;\\n        proxy_buffer_size 16k;\\n        proxy_buffers 8 16k;#' /srv/gw/conf.d/default.conf\ndocker exec gw nginx -t && docker exec gw nginx -s reload\nsleep 1\ndocker exec cli curl -s -o /dev/null -w '%{http_code} %{size_header}\\n' http://gw/login\n\n"
     "# 응답 헤더는 proxy_buffer_size(기본 4k 또는 8k, 메모리 페이지 하나) 안에 다 들어가야 한다. 넘으면 502 와 \"upstream sent too big header\" 가 남는다.\n# proxy_buffer_size 만 16k 로 올리면 proxy_busy_buffers_size(기본 두 배) 가 proxy_buffers 전체보다 커져 nginx -t 가 실패하므로 proxy_buffers 도 함께 키운다.\n# proxy_buffering off 로는 풀리지 않는다: 버퍼링을 꺼도 헤더는 proxy_buffer_size 버퍼로 읽으므로 같은 502 가 난다",
     INIT + "mkdir -p /srv/be/app1; rm -f /var/lib/lab1461_cookie; h=''; for k in 1 2 3; do c=$(head -c 2250 /dev/urandom | base64 | tr -d '\\n/+='); echo \"Set-Cookie: s$k=$c; Path=/; HttpOnly\" >> /var/lib/lab1461_cookie; h=\"$h add_header Set-Cookie \\\"s$k=$c; Path=/; HttpOnly\\\";\"; done; "
     "printf 'server {\\n    listen 80;\\n    default_type text/plain;\\n    location /login {%s return 200 \"login ok name=app1\\\\n\"; }\\n    location / { return 200 \"name=app1 conn=$connection uri=$request_uri\\\\n\"; }\\n}\\n' \"$h\" > /srv/be/app1/default.conf; docker run -d --name app1 --network lab -v /srv/be/app1:/etc/nginx/conf.d nginx:alpine sh -c 'nginx; exec sleep 7200' >/dev/null; "
     "cat > /srv/gw/conf.d/default.conf <<'EOF'\nserver {\n    listen 80;\n    location / {\n        proxy_pass http://app1;\n    }\n}\nEOF\nstartgw; true",
     [OK0,
      chk('/login 이 200 이고 백엔드의 본문과 큰 Set-Cookie 세 개를 그대로 돌려준다', CK + '[ "$(wc -c < /var/lib/lab1461_cookie)" -gt 8000 ] && h=$(Q -D - http://gw/login) && echo "$h" | head -1 | grep -q " 200" && echo "$h" | tr -d "\\r" | grep -qx "login ok name=app1" && [ "$(echo "$h" | tr -d "\\r" | grep -cxF -f /var/lib/lab1461_cookie)" = 3 ]'),
      chk('다른 경로도 계속 200 이고 응답 버퍼링을 끄지 않았다', CK + 'Q http://gw/orders | grep -q "name=app1 " && ! docker exec gw nginx -T 2>/dev/null | grep -Eq "^[^#]*proxy_buffering[[:space:]]+off"')])

# 6 ------------------------------------------------------------
LBCONF = "server {\n    listen 80;\n    location / {\n        proxy_pass http://gw;\n        proxy_set_header Host $host;\n        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;\n    }\n}\n"
b.nt('앞단 로드밸런서 뒤에서 사무실 주소만 관리 화면에 들이기 (real_ip)',
     '손님은 앞단 로드밸런서 `lb`(주소 `10.89.0.10`)를 거쳐 `gw` 로 옵니다. `lb` 는 손님 주소를 `X-Forwarded-For` 뒤에 붙여 넘깁니다. `gw` 의 `/admin/` 은 사무실 주소 `10.89.0.200` 만 들이도록 `allow`/`deny` 를 걸었는데, 지금은 **사무실에서도 403** 이고 `gw` 의 접속 로그 첫 칸에는 모두 `lb` 의 주소가 찍힙니다.\n\n'
     '`/srv/gw/conf.d/default.conf` 를 고쳐 다음을 모두 만족하게 하세요.\n'
     '- `lb` 를 거쳐 온 요청은 **원래 손님 주소**로 판단한다: `10.89.0.200` 은 `/admin/` 200, 다른 주소는 403.\n'
     '- `gw` 의 접속 로그(`docker logs gw`) 첫 칸에 원래 손님 주소가 찍힌다.\n'
     '- 손님이 `X-Forwarded-For: 10.89.0.200` 을 **꾸며 보내도** 속지 않는다. `lb` 를 거쳐 오든, `gw` 에 직접 오든 마찬가지다.\n'
     '- `lb` 의 설정은 바꾸지 않는다.\n\n'
     + GWCONF + ' ' + IFACE + ' 예: `docker exec cli curl -s -o /dev/null -w "%{http_code}\\n" --interface 10.89.0.200 http://lb/admin/`',
     'realip 모듈은 믿을 수 있는 앞단 주소에서 온 요청에 한해 헤더 값으로 `$remote_addr` 를 바꿔 줍니다. 누구를 믿을지 정하는 지시어에 무엇을 적어야 손님이 꾸민 값에 속지 않을지, 손님이 직접 `gw` 에 보낼 때는 어떻게 될지 생각해 보세요.',
     "sed -i 's#^server {#server {\\n    set_real_ip_from 10.89.0.10;\\n    real_ip_header X-Forwarded-For;#' /srv/gw/conf.d/default.conf\ndocker exec gw nginx -t && docker exec gw nginx -s reload\nsleep 1\nfor a in 200 201; do docker exec cli curl -s -o /dev/null -w \"$a %{http_code}\\n\" --interface 10.89.0.$a http://lb/admin/; done\ndocker exec cli curl -s -o /dev/null -w 'fake %{http_code}\\n' --interface 10.89.0.201 -H 'X-Forwarded-For: 10.89.0.200' http://lb/admin/\n\n"
     "# set_real_ip_from 에는 lb 주소만 적는다. 대역 전체(10.89.0.0/24)를 믿으면 손님이 gw 에 직접 꾸민 헤더를 보낼 때 속는다.\n# real_ip_recursive 를 켜지 않으면 X-Forwarded-For 의 마지막 값(lb 가 붙인 실제 주소)을 쓰므로 손님이 앞에 꾸며 넣은 값은 무시된다",
     INIT + "be app1 tok0; mkdir -p /srv/lb; cat > /srv/lb/default.conf <<'EOF'\n" + LBCONF + "EOF\n"
     "cat > /srv/gw/conf.d/default.conf <<'EOF'\nserver {\n    listen 80;\n    location /admin/ {\n        allow 10.89.0.200;\n        deny all;\n        proxy_pass http://app1;\n    }\n    location / {\n        proxy_pass http://app1;\n    }\n}\nEOF\nstartgw; docker run -d --name lb --network lab --ip 10.89.0.10 -v /srv/lb:/etc/nginx/conf.d:ro nginx:alpine >/dev/null; for i in $(seq 40); do docker exec cli curl -s -o /dev/null http://lb/ && break; sleep 0.5; done; md5sum /srv/lb/default.conf > /var/lib/lab1461_lb; docker exec lb nginx -T 2>/dev/null | md5sum > /var/lib/lab1461_lbT; true",
     [OK0,
      chk('lb 를 거친 사무실 주소는 /admin/ 200, 다른 주소는 403 이다', CK + 'c() { Q -o /dev/null -w "%{http_code}" --interface 10.89.0.$1 "$@" http://lb/admin/; }; [ "$(Q -o /dev/null -w "%{http_code}" --interface 10.89.0.200 http://lb/admin/)" = 200 ] && [ "$(Q -o /dev/null -w "%{http_code}" --interface 10.89.0.209 http://lb/admin/)" = 403 ]'),
      chk('gw 접속 로그 첫 칸에 lb 를 거쳐 온 원래 손님 주소가 찍힌다', CK + 'r=l$(od -An -N4 -tu4 /dev/urandom | tr -d " "); Q -o /dev/null --interface 10.89.0.211 http://lb/$r; sleep 0.5; docker logs gw 2>/dev/null | grep -F "/$r " | grep -q "^10\\.89\\.0\\.211 "'),
      chk('손님이 꾸민 X-Forwarded-For 는 lb 를 거쳐도, gw 에 직접 보내도 믿지 않는다', CK + 'h="X-Forwarded-For: 10.89.0.200"; [ "$(Q -o /dev/null -w "%{http_code}" --interface 10.89.0.210 -H "$h" http://lb/admin/)" = 403 ] && [ "$(Q -o /dev/null -w "%{http_code}" --interface 10.89.0.210 -H "$h" http://gw/admin/)" = 403 ] && [ "$(Q -o /dev/null -w "%{http_code}" --interface 10.89.0.200 http://lb/admin/)" = 200 ]'),
      chk('lb 의 설정을 바꾸지 않았다', 'md5sum -c -s /var/lib/lab1461_lb && [ "$(docker exec lb nginx -T 2>/dev/null | md5sum)" = "$(cat /var/lib/lab1461_lbT)" ]')])

# 7 (choice) ---------------------------------------------------
b.choice('백엔드가 모두 죽었을 때 만료된 캐시',
         '`gw` 는 `/products/` 를 `proxy_cache_valid 200 1m;` 으로 1분 캐시하고, `proxy_cache_use_stale error timeout http_502 http_503 http_504;` 도 적어 두었습니다. 캐시된 지 5분 지난 `/products/1` 을 요청한 순간 백엔드가 모두 꺼져 연결이 거부됩니다. 사용자는 무엇을 받을까요?',
         '만료된 캐시 항목이 곧바로 지워지는지, `proxy_cache_use_stale` 에 적힌 `error` 가 어떤 상황을 뜻하는지 생각해 보세요.',
         ['백엔드 연결이 실패했으므로 5분 전에 캐시된 내용이 200 으로 나가고 X-Cache-Status 는 STALE 이다',
          '캐시가 1분 전에 만료되어 지워졌으므로 백엔드 연결 실패가 그대로 502 로 나가고 X-Cache-Status 는 MISS 다',
          '만료된 항목은 쓰지 않고 nginx 가 백엔드가 살아날 때까지 요청을 붙잡아 두며 X-Cache-Status 는 UPDATING 이다',
          'use_stale 은 503·504 응답에만 쓰이고 연결 거부는 해당하지 않아 502 가 나가고 X-Cache-Status 는 EXPIRED 다'], 0,
         '만료된 항목은 바로 지워지지 않고 `inactive` 기간 동안 디스크에 남습니다. 백엔드에 다시 물어보다 연결 오류(`error`)가 나면 `proxy_cache_use_stale` 에 따라 옛 내용을 그대로 내보내고 `$upstream_cache_status` 는 `STALE` 입니다. `UPDATING` 은 다른 요청이 새로 받아 오는 중일 때(`updating` 을 적은 경우), `EXPIRED` 는 만료돼 백엔드에서 새로 받아 온 경우입니다. 백엔드 장애 때 빈 화면 대신 조금 옛 내용을 보여 주는 흔한 설정입니다.')

# 8 (fill) -----------------------------------------------------
b.fill('WebSocket 과 보통 요청이 함께 오는 location 의 Connection 헤더',
       '한 location 으로 WebSocket 과 보통 HTTP 요청이 함께 옵니다. 손님이 `Upgrade` 를 보냈을 때만 `Connection: upgrade` 를 넘기고, 아니면 백엔드 연결을 평소처럼 닫게 하려고 `map` 을 씁니다. 빈칸에 들어갈 값을 고르세요.',
       '`$http_upgrade` 가 빈 문자열이면 보통 요청입니다. nginx 가 백엔드에 보통 요청을 보낼 때 쓰는 기본 Connection 값과 같은 값을 고르세요.',
       "map $http_upgrade $connection_upgrade {\n    default upgrade;\n    ''      {0};\n}\n\nlocation /app/ {\n    proxy_pass http://app;\n    proxy_http_version 1.1;\n    proxy_set_header Upgrade $http_upgrade;\n    proxy_set_header Connection $connection_upgrade;\n}",
       ['close', 'keep-alive', 'websocket', 'upgrade'], [0],
       'nginx 문서의 WebSocket 예시 그대로입니다. Upgrade 가 없으면 `close` 를 넘겨 평소처럼 응답 뒤 연결을 닫게 합니다. `upgrade` 를 늘 넘기면 보통 요청도 업그레이드를 요청하는 셈이 되고, `keep-alive` 는 upstream `keepalive` 와 함께 쓸 때 `""` 로 비우는 경우와 헷갈리기 쉽습니다. `websocket` 은 Upgrade 헤더에 들어갈 값이지 Connection 값이 아닙니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import plain
plain(b, {
    1: '''# 속도를 넘어도 5개까지는 바로 통과시키고, 그보다 많으면 429 로 거절한다
```edit /srv/gw/conf.d/default.conf
     location /login {
-        limit_req zone=login;
+        limit_req zone=login burst=5 nodelay;
+        limit_req_status 429;
         proxy_pass http://app1;
```

docker exec gw nginx -t && docker exec gw nginx -s reload
sleep 6; docker exec cli sh -c 'for i in $(seq 10); do curl -s -o /dev/null -w "%{http_code} " http://gw/login; done; echo'

# burst 는 속도를 넘은 요청을 몇 개까지 받아 둘지, nodelay 는 받아 둔 요청을 속도에 맞춰 늦추지 않고 바로 보내게 한다(nodelay 가 없으면 연타가 1초씩 늦어진다).
# 거절 코드의 기본값은 503 이라 장애와 헷갈린다. limit_req_status 429 로 "너무 많이 보냈다"를 분명히 알린다''',
    2: '''# 손님 주소마다 연결 수를 셀 자리(perip)를 만든다
```edit /srv/gw/conf.d/default.conf
+limit_conn_zone $binary_remote_addr zone=perip:10m;
 server {
```

# 다운로드만 한 주소에 2개까지로 묶는다
```edit /srv/gw/conf.d/default.conf
     location /download/ {
+        limit_conn perip 2;
         proxy_pass http://files;
```

docker exec gw nginx -t && docker exec gw nginx -s reload
sleep 1; docker exec cli sh -c 'for i in 1 2 3 4; do curl -s -o /dev/null -w "%{http_code}\\n" http://gw/download/$i & done; wait'

# limit_conn 은 주소마다 "지금 처리 중인" 요청 수를 센다(limit_req 는 초당 요청 수). 넘으면 바로 거절하고 기본 코드는 503 이다(limit_conn_status 로 바꿀 수 있다)''',
    3: '''# 200 응답을 1분 동안 저장한다. 기간을 정하지 않으면 저장하지 않는다
```edit /srv/gw/conf.d/default.conf
     proxy_cache app;
+    proxy_cache_valid 200 1m;
     add_header X-Cache-Status $upstream_cache_status always;
```

# 장바구니는 사람마다 다르다. 저장하지 않는다
```edit /srv/gw/conf.d/default.conf
     location /cart/ {
+        proxy_cache off;
         proxy_pass http://app1;
```

docker exec gw nginx -t && docker exec gw nginx -s reload
sleep 1; for i in 1 2; do docker exec cli curl -s -D - http://gw/products/1 | grep -E 'X-Cache|conn='; done

# 백엔드가 캐시 기간을 알려 주지 않으면 proxy_cache 만으로는 아무것도 저장하지 않는다. proxy_cache_valid 로 코드별 기간을 정해야 한다.
# server 단계의 proxy_cache 는 모든 location 에 물려 받으므로, 사용자별 응답은 proxy_cache off 로 따로 끈다''',
    4: '''# WebSocket 은 "연결을 바꾸자"(Upgrade)는 헤더로 시작한다. nginx 는 이 헤더를 저절로 넘기지 않으니 직접 넘긴다.
# 대화가 뜸해도 끊기지 않게 /ws/ 만 1시간 기다린다
```edit /srv/gw/conf.d/default.conf
         proxy_pass http://chat;
+        proxy_http_version 1.1;
+        proxy_set_header Upgrade $http_upgrade;
+        proxy_set_header Connection "upgrade";
+        proxy_read_timeout 1h;
     }
```

docker exec gw nginx -t && docker exec gw nginx -s reload
sleep 1; docker exec cli curl -s --max-time 8 ws://gw/ws/room1; echo

# Upgrade·Connection 은 홉 간 헤더라 nginx 가 백엔드에 넘기지 않는다. HTTP/1.1 과 두 헤더를 직접 넘겨야 101 이 오간다($http_upgrade 라 보통 요청에는 Upgrade 가 붙지 않는다).
# 연결된 뒤에는 메시지 사이 조용한 시간이 proxy_read_timeout 에 걸리므로 /ws/ 만 길게 잡는다''',
    5: '''# 502 를 한 번 내고 로그에서 이유를 읽는다
docker exec cli curl -s -o /dev/null http://gw/login
docker logs gw 2>&1 | grep 'too big header'

# 응답 헤더를 담는 버퍼를 16k 로 늘린다. proxy_buffers 도 함께 늘려야 설정 검사를 통과한다
```edit /srv/gw/conf.d/default.conf
         proxy_pass http://app1;
+        proxy_buffer_size 16k;
+        proxy_buffers 8 16k;
     }
```

docker exec gw nginx -t && docker exec gw nginx -s reload
sleep 1; docker exec cli curl -s -o /dev/null -w '%{http_code} %{size_header}\\n' http://gw/login

# 응답 헤더는 proxy_buffer_size(기본 4k 또는 8k, 메모리 페이지 하나) 안에 다 들어가야 한다. 넘으면 502 와 "upstream sent too big header" 가 남는다.
# proxy_buffer_size 만 16k 로 올리면 proxy_busy_buffers_size(기본 두 배) 가 proxy_buffers 전체보다 커져 nginx -t 가 실패하므로 proxy_buffers 도 함께 키운다.
# proxy_buffering off 로는 풀리지 않는다: 버퍼링을 꺼도 헤더는 proxy_buffer_size 버퍼로 읽으므로 같은 502 가 난다''',
    6: '''# lb(10.89.0.10)가 보낸 요청이면 손님 주소를 X-Forwarded-For 에서 읽는다
```edit /srv/gw/conf.d/default.conf
 server {
+    set_real_ip_from 10.89.0.10;
+    real_ip_header X-Forwarded-For;
     listen 80;
```

docker exec gw nginx -t && docker exec gw nginx -s reload
sleep 1; for a in 200 201; do docker exec cli curl -s -o /dev/null -w "$a %{http_code}\\n" --interface 10.89.0.$a http://lb/admin/; done
docker exec cli curl -s -o /dev/null -w 'fake %{http_code}\\n' --interface 10.89.0.201 -H 'X-Forwarded-For: 10.89.0.200' http://lb/admin/

# set_real_ip_from 에는 lb 주소만 적는다. 대역 전체(10.89.0.0/24)를 믿으면 손님이 gw 에 직접 꾸민 헤더를 보낼 때 속는다.
# real_ip_recursive 를 켜지 않으면 X-Forwarded-For 의 마지막 값(lb 가 붙인 실제 주소)을 쓰므로 손님이 앞에 꾸며 넣은 값은 무시된다'''
})

if __name__ == '__main__':
    preview(b)
