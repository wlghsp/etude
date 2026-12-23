import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1473: 로드밸런서 단원 143(장애 대응) 실습 — 1451 뒤에 둔다. 실습 5개 + 객관식 1 + 빈칸 1.
# 근거: 2026-12-17 조정자 배정(로드밸런서 분야 보강, Nginx 장애 손연습). 단원 143 은 98·1226·1451 모두 HAProxy 라 Nginx 장애를 진짜로 다루는 세트가 없다.
# 샌드박스 docker(dind): 게이트웨이 gw 는 nginx:1.26-alpine, 백엔드는 nginx:alpine(return 으로 자기 이름·받은 경로를 답함)과 nginx:alpine 의 busybox nc 로 만든 느린 서버.
#   두 이미지 모두 backend/docker/quest-images.txt 에 있다. 네트워크 lab 은 10.91.0.0/24 로 고정(1번에서 IP 를 바꿔 끼우려고).
# 비교한 세트(로드밸런서 17세트 문제 목록): 766(proxy_pass 연결·/api/ 접두사 떼기(슬래시를 "붙이는" 쪽)·Host/XFF·두 대·413·502/504 를 error 로그로(포트 오타·읽기 시간)·
#   nginx -t 오류·SPA 404·퀴즈 location =), 1460(upstream weight·backup·least_conn·ip_hash·max_fails·next_upstream 503·upstream 로그·keepalive·reload 중 요청·hash consistent),
#   1461(limit_req·limit_conn·cache MISS·WebSocket·큰 헤더 502·real_ip·stale cache·Connection 헤더), 98·1226·1451(HAProxy 장애).
# 새 각도: 1) 이름을 시작할 때만 풀어 컨테이너 IP 가 바뀐 뒤 502(옛 IP 를 다른 컨테이너가 차지) → resolver + 변수 + valid,
#   2) 정규식 location 이 접두사 location 을 가로채 404 (^~ 와 =), 3) proxy_pass 에 경로를 잘못 붙여 /apiusers·//·/shopping 이 엉뚱한 곳으로 (766:2 의 반대 함정),
#   4) worker_connections 부족(프록시 요청 하나가 연결 둘), 5) access 로그로 499(손님이 먼저 포기)와 504(nginx 가 포기)를 가르고 nginx 쪽 원인만 고치기
#   (766:6 은 error 로그로 502·504 를 가름. 여기서는 499 는 nginx 를 고칠 일이 아니라는 판단과, 시간 제한을 한 경로에만 늘리기).
#   퀴즈: 변수 proxy_pass 에 경로가 붙으면 URI 가 바뀌지 않고 통째로 바뀜(객관식), proxy_ignore_client_abort(빈칸).

LIB = r'''
be() { mkdir -p /srv/be/$1; printf 'server {\n    listen 80;\n    default_type text/plain;\n    location / { return 200 "name=%s tok=%s uri=$request_uri\\n"; }\n}\n' "$1" "$2" > /srv/be/$1/default.conf; docker run -d --name $1 --network lab $3 -v /srv/be/$1:/etc/nginx/conf.d nginx:alpine sh -c 'nginx; exec sleep 7200' >/dev/null; }
startgw() { docker run -d --name gw --network lab $GWX -v /srv/gw/conf.d:/etc/nginx/conf.d nginx:1.26-alpine >/dev/null; docker run -d --name cli --network lab --entrypoint sleep nginx:alpine 7200 >/dev/null; for i in $(seq 40); do docker exec cli curl -s -o /dev/null http://gw/ && break; sleep 0.5; done; docker inspect -f '{{.State.StartedAt}}' gw > /var/lib/gwstate; }
'''

INIT = ("docker rm -f $(docker ps -aq) >/dev/null 2>&1; docker network rm lab >/dev/null 2>&1; rm -rf /srv/gw /srv/be /srv/www /srv/slow.sh /var/lib/gwstate; "
        "for i in nginx:alpine nginx:1.26-alpine; do docker image inspect $i >/dev/null 2>&1 || docker pull -q $i >/dev/null 2>&1; done; "
        "docker network create --subnet 10.91.0.0/24 lab >/dev/null; mkdir -p /srv/gw/conf.d; GWX=''; " + LIB)

CK = r'''Q() { docker exec cli curl -s --max-time 8 "$@"; }; '''
NGT = 'docker exec gw nginx -t >/dev/null 2>&1'
STAY = '[ "$(docker inspect -f \'{{.State.Running}}\' gw 2>/dev/null)" = true ] && [ "$(docker inspect -f \'{{.State.StartedAt}}\' gw)" = "$(cat /var/lib/gwstate 2>/dev/null)" ]'
OK0 = chk('설정 문법이 올바르고 gw 가 지워지거나 다시 시작되지 않았다', NGT + ' && ' + STAY)
GWCONF = '`gw` 의 설정은 호스트의 `/srv/gw/conf.d/default.conf` 입니다(컨테이너 안 `/etc/nginx/conf.d` 에 마운트). 반영은 `gw` 를 지우거나 다시 만들지 말고 `docker exec gw nginx -t` 로 검사한 뒤 `docker exec gw nginx -s reload` 로 합니다.'

SLOW = ("cat > /srv/slow.sh <<'EOF'\nread -r m p v\nwhile read -r l; do [ \"${#l}\" -le 1 ] && break; done\n"
        "case \"$p\" in /slow*) sleep 3;; /search*) sleep 2;; /export*) sleep 5;; /report*) sleep 7;; esac\nb=\"name=$N uri=$p\"\n"
        "printf 'HTTP/1.0 200 OK\\r\\nContent-Type: text/plain\\r\\nContent-Length: %s\\r\\nConnection: close\\r\\n\\r\\n%s\\n' \"$((${#b}+1))\" \"$b\"\nEOF\n"
        "docker run -d --name s1 --network lab -e N=s1 -v /srv/slow.sh:/h.sh:ro nginx:alpine nc -ll -p 80 -e sh /h.sh >/dev/null\n")

b = SetBuilder(1473, 'Nginx 장애 손연습: IP 가 바뀐 뒤 502, 정규식이 가로챈 404, proxy_pass 끝 슬래시, worker_connections 부족, 499 와 504 가르기',
               '진짜 nginx 게이트웨이에서 흔한 장애를 재현하고 고칩니다. 백엔드 컨테이너를 다시 만든 뒤 옛 IP 로 보내는 502, 정규식 location 이 접두사 location 을 가로채는 404, '
               'proxy_pass 에 붙인 경로 때문에 바뀌는 요청 경로, 동시 접속이 늘자 나는 "worker_connections are not enough", access 로그에서 499 와 504 를 갈라 nginx 쪽 원인만 고치기까지 해 봅니다.',
               'docker', '로드밸런서', 143, 97, '🚑',
               [{"title": "Nginx proxy_pass (변수와 URI)", "url": "https://nginx.org/en/docs/http/ngx_http_proxy_module.html#proxy_pass"},
                {"title": "Nginx resolver", "url": "https://nginx.org/en/docs/http/ngx_http_core_module.html#resolver"},
                {"title": "Nginx location 고르는 순서", "url": "https://nginx.org/en/docs/http/ngx_http_core_module.html#location"},
                {"title": "Nginx worker_connections", "url": "https://nginx.org/en/docs/ngx_core_module.html#worker_connections"}], 1473)
b.use_case = 'Nginx 게이트웨이에서 502·404·499·504 가 났을 때 로그와 설정으로 원인을 갈라, 게이트웨이를 다시 만들지 않고 고칠 때 써요.'

# 1 ------------------------------------------------------------
GW1 = "server {\n    listen 80;\n    location / {\n        proxy_pass http://api;\n        proxy_connect_timeout 2s;\n    }\n}\n"
b.nt('백엔드를 다시 만든 뒤 계속 502: 이름을 시작할 때만 풀 때',
     '네트워크 `lab` 에 게이트웨이 `gw`(nginx 1.26), 백엔드 `api`(응답에 `name=api tok=... uri=...` 를 적습니다), 점검용 `cli`(curl)가 있습니다. '
     '배포 도구가 `api` 컨테이너를 지우고 새로 만들면서 `api` 의 IP 가 바뀌었고, 옛 IP 는 마침 새로 뜬 `batch` 컨테이너가 차지했습니다. 그 뒤로 `gw` 는 계속 **502** 를 냅니다(`docker exec cli curl -s http://gw/`).\n\n'
     '`gw` 를 다시 읽으면 일단 낫지만, 배포 때마다 사람이 다시 읽을 수는 없습니다. **`api` 가 다시 만들어져 IP 가 바뀌어도 10초 안에 `gw` 가 스스로 새 주소로 보내게** 고치세요. '
     '경로와 쿼리는 지금처럼 그대로 전달돼야 합니다. Docker 네트워크의 DNS 서버는 `127.0.0.11` 입니다.\n\n'
     + GWCONF + ' (채점은 `api` 를 다른 IP 로 다시 만든 뒤, gw 를 다시 읽지 않고 요청합니다.)',
     '`docker logs gw` 의 error 줄에 적힌 upstream 주소를 `docker inspect api` 의 IP 와 비교해 보세요. proxy_pass 에 이름을 그대로 쓰면 설정을 읽을 때 한 번만 풉니다. '
     '`resolver` 를 두고 proxy_pass 에 변수를 쓰면 요청할 때 풉니다. 풀어 둔 주소를 얼마나 기억할지는 `resolver` 의 `valid` 로 정할 수 있습니다.',
     "docker logs gw 2>&1 | grep -m1 'connect() failed'     # upstream: \"http://10.91.0.10:80/\" (옛 IP)\n"
     "docker inspect -f '{{range .NetworkSettings.Networks}}{{.IPAddress}}{{end}}' api\n"
     "cat > /srv/gw/conf.d/default.conf <<'EOF'\nserver {\n    listen 80;\n    resolver 127.0.0.11 valid=5s;\n    location / {\n        set $api_up http://api;\n        proxy_pass $api_up;\n        proxy_connect_timeout 2s;\n    }\n}\nEOF\n"
     "docker exec gw nginx -t && docker exec gw nginx -s reload\nsleep 1\ndocker exec cli curl -s 'http://gw/orders/7?x=1'\n\n"
     "# proxy_pass http://api; 는 설정을 읽을 때 이름을 IP 로 바꿔 두고 다시 묻지 않는다. 변수를 쓰면 요청 때 resolver 로 묻고 valid(없으면 DNS 응답의 TTL) 동안만 기억한다\n"
     "# 변수 proxy_pass 에 경로를 붙이지 않으면 원래 요청 경로·쿼리가 그대로 간다(경로를 붙이면 그 값으로 통째로 바뀐다)",
     INIT + "be api tok1 '--ip 10.91.0.10'; printf '%s' '" + GW1 + "' > /srv/gw/conf.d/default.conf; startgw; "
     "docker rm -f api >/dev/null; docker run -d --name batch --network lab --ip 10.91.0.10 --entrypoint sleep nginx:alpine 7200 >/dev/null; be api tok2 '--ip 10.91.0.20'; "
     "docker exec cli curl -s -o /dev/null http://gw/; true",
     [OK0,
      chk('지금 api 로 경로·쿼리가 그대로 간다', CK + 'Q "http://gw/orders/7?x=1" | grep -q "^name=api tok=[a-z0-9]* uri=/orders/7?x=1$"'),
      chk('api 를 다른 IP 로 다시 만들어도 gw 를 다시 읽지 않고 10초 안에 새 api 로 보낸다',
          CK + 'w=$(docker exec gw ps -o pid,args | grep "[w]orker process" | awk "{print \\$1}" | sort | tr "\\n" " "); '
          'n=$(od -An -N1 -tu1 /dev/urandom | tr -d " "); ip=10.91.0.$((30 + n % 150)); t=t$n$(od -An -N2 -tu2 /dev/urandom | tr -d " "); '
          'docker rm -f api >/dev/null; mkdir -p /srv/be/api; ' + r'''printf 'server {\n    listen 80;\n    default_type text/plain;\n    location / { return 200 "name=api tok=%s uri=$request_uri\\n"; }\n}\n' "$t" > /srv/be/api/default.conf; '''
          'docker run -d --name api --network lab --ip $ip -v /srv/be/api:/etc/nginx/conf.d nginx:alpine sh -c "nginx; exec sleep 7200" >/dev/null; '
          'i=0; while ! Q --max-time 3 "http://gw/p/$t?q=1" | grep -q "tok=$t uri=/p/$t?q=1$" && [ $i -lt 20 ]; do sleep 0.5; i=$((i+1)); done; '
          'w2=$(docker exec gw ps -o pid,args | grep "[w]orker process" | awk "{print \\$1}" | sort | tr "\\n" " "); [ $i -lt 20 ] && [ -n "$w" ] && [ "$w" = "$w2" ]')])

# 2 ------------------------------------------------------------
GW2 = ("server {\n    listen 80;\n    root /usr/share/nginx/html;\n\n    location /static/ {\n        expires 7d;\n    }\n    location /healthz {\n        default_type text/plain;\n        return 200 \"ok\\n\";\n    }\n"
       "    location ~* \\.(png|jpg|css|js)$ {\n        proxy_pass http://img;\n    }\n    location ~ ^/(health|status) {\n        proxy_pass http://api;\n    }\n    location / {\n        proxy_pass http://api;\n    }\n}\n")
IMG = "server {\n    listen 80;\n    default_type text/plain;\n    location /photos/ { return 200 \"name=img uri=$request_uri\\n\"; }\n    location / { return 404 \"img: not found $request_uri\\n\"; }\n}\n"
API2 = "server {\n    listen 80;\n    default_type text/plain;\n    location ~ ^/health { return 404 \"api: no health here\\n\"; }\n    location / { return 200 \"name=api uri=$request_uri\\n\"; }\n}\n"
b.nt('정적 파일과 헬스체크가 404: 정규식 location 이 가로챌 때',
     '`gw` 는 `/static/` 아래 파일(CSS·이미지)을 자기 디스크(호스트 `/srv/www`, 컨테이너 안 `/usr/share/nginx/html`)에서 7일 캐시로 주고, `/healthz` 는 앞단 로드밸런서의 헬스체크라 `gw` 가 직접 `ok` 를 답해야 합니다. '
     '사진(`/photos/...png`)은 이미지 서버 `img` 로, 나머지는 `api` 로 보냅니다.\n\n'
     '그런데 `curl http://gw/static/app.css` 와 `curl http://gw/healthz` 가 모두 **404** 이고, 앞단 로드밸런서는 `gw` 를 죽은 서버로 뺐습니다. 다음이 모두 되게 `/srv/gw/conf.d/default.conf` 를 고치세요.\n'
     '- `/static/app.css`, `/static/img/logo.png` 는 `gw` 디스크의 파일을 7일 캐시 헤더와 함께 준다(파일을 다른 서버로 옮기지 않는다).\n'
     '- `/healthz` 는 `gw` 가 `ok` 로 답한다.\n'
     '- `/photos/cat.png` 는 여전히 `img` 로, `/status` 와 `/orders/1` 은 여전히 `api` 로 간다.\n\n'
     + GWCONF,
     'nginx 는 접두사 location 중 가장 긴 것을 기억해 두고도, 정규식 location 을 위에서부터 검사해 맞는 것이 있으면 그쪽을 씁니다. 정규식 검사를 건너뛰게 하는 접두사 표시와, 정확히 그 경로만 맞추는 표시가 있습니다.',
     "docker exec cli curl -s http://gw/static/app.css     # img: not found (정규식 \\.css$ 가 가져감)\n"
     "docker exec cli curl -s http://gw/healthz            # api: no health here (정규식 ^/health 가 가져감)\n"
     "sed -i 's#location /static/ {#location ^~ /static/ {#; s#location /healthz {#location = /healthz {#' /srv/gw/conf.d/default.conf\n"
     "docker exec gw nginx -t && docker exec gw nginx -s reload\nsleep 1\n"
     "docker exec cli curl -si http://gw/static/img/logo.png | grep -i -e '^HTTP' -e cache-control\ndocker exec cli curl -s http://gw/healthz\n\n"
     "# 고르는 순서: = 정확히 일치 → 가장 긴 접두사(^~ 면 여기서 끝) → 정규식(적은 순서, 처음 맞는 것) → 기억해 둔 가장 긴 접두사\n"
     "# 그래서 접두사 location 이 정규식에 지면 ^~ 나 = 를 붙인다. 정규식 순서를 바꾸는 것만으로는 접두사가 이기지 못한다",
     INIT + "mkdir -p /srv/www/static/img /srv/be/img; echo 'body{color:#123}' > /srv/www/static/app.css; echo 'PNG-logo-7d' > /srv/www/static/img/logo.png; echo home > /srv/www/index.html; "
     "printf '%s' '" + IMG + "' > /srv/be/img/default.conf; docker run -d --name img --network lab -v /srv/be/img:/etc/nginx/conf.d nginx:alpine sh -c 'nginx; exec sleep 7200' >/dev/null; "
     "mkdir -p /srv/be/api; printf '%s' '" + API2 + "' > /srv/be/api/default.conf; docker run -d --name api --network lab -v /srv/be/api:/etc/nginx/conf.d nginx:alpine sh -c 'nginx; exec sleep 7200' >/dev/null; "
     "printf '%s' '" + GW2 + "' > /srv/gw/conf.d/default.conf; GWX='-v /srv/www:/usr/share/nginx/html:ro'; startgw; true",
     [OK0,
      chk('/static/ 아래 파일 둘이 gw 디스크 내용과 7일 캐시 헤더로 나온다',
          CK + 'a=$(Q http://gw/static/app.css); h=$(Q -D - -o /dev/null http://gw/static/img/logo.png); l=$(Q http://gw/static/img/logo.png); '
          '[ "$a" = "$(cat /srv/www/static/app.css)" ] && [ "$l" = "$(cat /srv/www/static/img/logo.png)" ] && echo "$h" | grep -iq "^cache-control: *max-age=604800"'),
      chk('/healthz 는 gw 가 200 ok 로 답한다', CK + '[ "$(Q -w " %{http_code}" http://gw/healthz)" = "ok\n 200" ]'),
      chk('사진은 img 로, /status 와 일반 경로는 api 로 간다',
          CK + 'Q http://gw/photos/cat.png | grep -q "^name=img uri=/photos/cat.png$" && Q http://gw/status | grep -q "^name=api uri=/status$" && Q http://gw/orders/1 | grep -q "^name=api uri=/orders/1$"')])

# 3 ------------------------------------------------------------
GW3 = ("server {\n    listen 80;\n    default_type text/plain;\n    location / {\n        return 404 \"gw: no route\\n\";\n    }\n"
       "    location /api/ {\n        proxy_pass http://app/api;\n    }\n    location /shop {\n        proxy_pass http://app/store/;\n    }\n}\n")
APP3 = ("server {\n    listen 80;\n    default_type text/plain;\n    merge_slashes off;\n    location /api/ { return 200 \"name=app uri=$request_uri\\n\"; }\n"
        "    location /store/ { return 200 \"name=app uri=$request_uri\\n\"; }\n    location / { return 404 \"name=app 404 uri=$request_uri\\n\"; }\n}\n")
b.nt('proxy_pass 끝의 경로 때문에 /apiusers·//items·/shopping 이 될 때',
     '`gw` 뒤의 `app` 은 `/api/...` 와 `/store/...` 두 경로를 압니다(응답에 받은 경로를 `uri=` 로 적습니다). 게이트웨이는 `/api/` 를 **그대로**, 쇼핑 주소 `/shop/...` 은 **`/store/...` 로 바꿔서** 넘겨야 합니다. 지금은 이렇게 됩니다.\n\n'
     '- `http://gw/api/users?id=3` → app 이 `/apiusers?id=3` 을 받아 404\n'
     '- `http://gw/shop/items?c=1` → app 이 `/store//items?c=1` 을 받음\n'
     '- `http://gw/shopping` (다른 팀 주소, 아직 없음) → app 이 `/store/ping` 을 받아 엉뚱한 응답\n\n'
     '`/srv/gw/conf.d/default.conf` 를 고쳐 `/api/users?id=3` → `/api/users?id=3`, `/shop/items?c=1` → `/store/items?c=1`, `/shop` → (리다이렉트를 따라가면) `/store/` 가 되게 하고, '
     '`/shopping` 은 app 으로 가지 않고 gw 의 `no route` 404 가 나게 하세요.\n\n' + GWCONF,
     'proxy_pass 에 주소만 있으면(`http://app`) 요청 경로가 그대로 가고, 주소 뒤에 경로가 있으면(슬래시 하나라도) location 과 일치한 부분이 그 경로로 **글자 그대로** 바뀝니다. '
     'location 의 접두사 끝에 슬래시가 있는지 없는지에 따라 어떤 요청이 그 location 에 들어오는지도 달라집니다.',
     "docker exec cli curl -s 'http://gw/api/users?id=3'    # uri=/apiusers?id=3  (/api/ 가 /api 로 바뀜)\n"
     "docker exec cli curl -s http://gw/shopping              # uri=/store/ping      (/shop 이 /store/ 로 바뀜)\n"
     "sed -i 's#proxy_pass http://app/api;#proxy_pass http://app;#; s#location /shop {#location /shop/ {#' /srv/gw/conf.d/default.conf\n"
     "docker exec gw nginx -t && docker exec gw nginx -s reload\nsleep 1\n"
     "for u in '/api/users?id=3' '/shop/items?c=1' /shopping; do docker exec cli curl -sL \"http://gw$u\"; done\n"
     "docker exec cli curl -sL http://gw/shop                 # 301 /shop/ → uri=/store/\n\n"
     "# 바뀌는 것은 'location 과 일치한 글자' 다. location /shop + proxy_pass .../store/ 면 /shop 이 /store/ 로 바뀌어 /shop/items → /store//items, /shopping → /store/ping\n"
     "# location /shop/ 로 끝 슬래시를 맞추면 두 문제가 함께 사라지고, /shop 은 nginx 가 /shop/ 로 301 을 돌려준다",
     INIT + "mkdir -p /srv/be/app; printf '%s' '" + APP3 + "' > /srv/be/app/default.conf; docker run -d --name app --network lab -v /srv/be/app:/etc/nginx/conf.d nginx:alpine sh -c 'nginx; exec sleep 7200' >/dev/null; "
     "printf '%s' '" + GW3 + "' > /srv/gw/conf.d/default.conf; startgw; true",
     [OK0,
      chk('/api/ 는 경로·쿼리가 그대로 간다', CK + 'Q "http://gw/api/users?id=3" | grep -q "^name=app uri=/api/users?id=3$" && Q "http://gw/api/v2/orders/5" | grep -q "^name=app uri=/api/v2/orders/5$"'),
      chk('/shop/ 아래는 /store/ 로 한 번만 바뀌고 /shop 은 /store/ 에 닿는다',
          CK + 'Q "http://gw/shop/items?c=1" | grep -q "^name=app uri=/store/items?c=1$" && Q "http://gw/shop/a/b" | grep -q "^name=app uri=/store/a/b$" && Q -L http://gw/shop | grep -q "^name=app uri=/store/$"'),
      chk('/shopping 은 app 으로 가지 않고 gw 가 404 를 낸다', CK + '[ "$(Q -w " %{http_code}" http://gw/shopping)" = "gw: no route\n 404" ]')])

# 4 ------------------------------------------------------------
b.nt('동시 접속이 몰리자 연결이 끊긴다: worker_connections',
     '`gw` 뒤의 `s1` 은 `/slow...` 요청에 3초쯤 걸려 답합니다. 행사 때 손님 30명이 동시에 `/slow` 를 열자 일부는 응답 없이 끊겼습니다(curl 결과 `000` 이나 `Empty reply`). '
     '`docker logs gw` 에 원인이 남아 있습니다.\n\n'
     '`gw` 가 **동시에 30개의 `/slow` 요청을 모두 200 으로** 처리하게 고치세요. 이 서버는 CPU 하나라 `worker_processes 1` 은 그대로 둡니다. '
     '이번에 고칠 곳은 `gw` 컨테이너 **안**의 `/etc/nginx/nginx.conf` 입니다(마운트되지 않은 파일). `docker exec gw vi /etc/nginx/nginx.conf` 나 `docker exec gw sed -i ...` 로 고치고, '
     '`gw` 를 지우거나 다시 시작하지 말고 `docker exec gw nginx -t` → `docker exec gw nginx -s reload` 로 반영합니다.\n\n'
     '재현: `docker exec cli sh -c \'for i in $(seq 30); do curl -s -o /dev/null -w "%{http_code}\\n" http://gw/slow$i & done; wait\' | sort | uniq -c`',
     '`docker logs gw 2>&1 | grep alert` 를 보세요. 이 값은 worker 하나가 동시에 여는 연결 수의 상한이고, 손님 쪽 연결만이 아니라 **뒤 서버로 여는 연결**도 셉니다.',
     "docker logs gw 2>&1 | grep -m2 'worker_connections are not enough'\n"
     "docker exec gw grep -n -e worker_processes -e worker_connections /etc/nginx/nginx.conf\n"
     "docker exec gw sed -i 's/worker_connections .*/worker_connections 1024;/' /etc/nginx/nginx.conf\n"
     "docker exec gw nginx -t && docker exec gw nginx -s reload\nsleep 1\n"
     "docker exec cli sh -c 'for i in $(seq 30); do curl -s -o /dev/null -w \"%{http_code}\\n\" http://gw/slow$i & done; wait' | sort | uniq -c\n\n"
     "# 프록시 요청 하나는 손님 연결 하나 + 뒤 서버 연결 하나로 worker_connections 를 둘 쓴다. 30명 동시면 60 이 넘게 필요하다(16 이면 8명 남짓)\n"
     "# 값을 크게 올리면 열린 파일 수 한도(ulimit -n, worker_rlimit_nofile)도 함께 본다",
     INIT + SLOW + "printf 'server {\\n    listen 80;\\n    location / {\\n        proxy_pass http://s1;\\n    }\\n}\\n' > /srv/gw/conf.d/default.conf; startgw; "
     "docker exec gw sed -i 's/^worker_processes .*/worker_processes 1;/; s/worker_connections .*/worker_connections 16;/' /etc/nginx/nginx.conf; docker exec gw nginx -s reload >/dev/null 2>&1; sleep 1; "
     "docker exec cli sh -c 'for i in $(seq 20); do curl -s -o /dev/null --max-time 6 http://gw/slow$i & done; wait'; true",
     [OK0,
      chk('동시에 보낸 /slow 요청 30개가 모두 200 이다',
          'ok=0; for k in 1 2; do out=$(docker exec cli sh -c \'for i in $(seq 30); do curl -s -o /dev/null --max-time 6 -w "%{http_code}\\n" http://gw/slow$i & done; wait\'); [ "$(echo "$out" | grep -c "^200$")" = 30 ] && ok=1 && break; echo "$out" | sort | uniq -c; done; [ $ok = 1 ]'),
      chk('worker_processes 는 1 그대로다',
          'T=$(docker exec gw nginx -T 2>/dev/null | sed "s/#.*//"); [ "$(echo "$T" | grep -Ec "^[[:space:]]*worker_processes[[:space:]]")" = 1 ] && echo "$T" | grep -Eq "^[[:space:]]*worker_processes[[:space:]]+1;"')])

# 5 ------------------------------------------------------------
GW5 = ("log_format timing '$remote_addr \"$request\" $status rt=$request_time urt=$upstream_response_time';\n"
       "server {\n    listen 80;\n    access_log /var/log/nginx/timing.log timing;\n    proxy_read_timeout 3s;\n    location / {\n        proxy_pass http://s1;\n    }\n}\n")
b.nt('499 와 504 가르기: nginx 가 포기한 것만 고치기',
     '`gw` 뒤의 `s1` 은 검색(`/search`)에 2초, 엑셀 내보내기(`/export`)에 5초쯤 걸리고, 둘 다 백엔드 쪽에서는 정상 처리 시간입니다. 오늘 두 가지 불만이 들어왔습니다.\n'
     '- 모바일 앱: "검색이 자꾸 안 된다"\n- 관리 화면: "내보내기가 늘 실패한다"\n\n'
     '`gw` 의 `/var/log/nginx/timing.log`(`docker exec gw cat /var/log/nginx/timing.log`)에 요청마다 상태 코드, `rt=`(nginx 가 요청에 쓴 시간), `urt=`(뒤 서버를 기다린 시간)가 남아 있습니다. '
     '두 불만 중 **nginx 설정 때문인 것만** 고치세요.\n\n'
     '- nginx 때문인 쪽은 그 경로에서만 10초까지 기다리게 한다. **다른 경로의 시간 제한(3초)은 그대로** 둔다(7초 걸리는 `/report` 는 여전히 3초에 504 여야 함).\n'
     '- 손님이 먼저 포기해서 생긴 쪽은 nginx 로 고칠 일이 아닙니다(앱팀에 알릴 일). 그 경로도 보통 손님에게는 지금처럼 200 이어야 합니다.\n\n' + GWCONF,
     '499 는 nginx 표준이 아닌 nginx 만의 코드로, 손님이 응답을 받기 전에 연결을 끊었다는 뜻입니다. 504 는 nginx 가 뒤 서버를 기다리다 `proxy_read_timeout` 에서 포기한 것입니다. '
     '두 줄의 `rt=` 값을 각 제한 시간과 비교해 보세요. 시간 제한은 location 안에 따로 적으면 그 경로에만 적용됩니다.',
     "docker exec gw cat /var/log/nginx/timing.log\n"
     "# GET /search ... 499 rt=1.0  → 손님(앱)이 1초 만에 끊음. 뒤 서버는 2초면 답하므로 nginx 문제 아님\n"
     "# GET /export ... 504 rt=3.0  → nginx 가 3초에 포기. 내보내기는 5초 걸리므로 이 경로만 늘린다\n"
     "sed -i 's#^    location / {#    location /export {\\n        proxy_pass http://s1;\\n        proxy_read_timeout 10s;\\n    }\\n    location / {#' /srv/gw/conf.d/default.conf\n"
     "docker exec gw nginx -t && docker exec gw nginx -s reload\nsleep 1\n"
     "docker exec cli curl -s -w ' %{http_code}\\n' http://gw/export/1\ndocker exec cli curl -s -o /dev/null -w '%{http_code} %{time_total}\\n' http://gw/report/1   # 여전히 504, 3초\n\n"
     "# 499 는 rt 가 손님 쪽 제한(여기선 앱의 1초)과 같고 urt 도 거기서 끊긴다. 504 는 rt 가 nginx 의 proxy_read_timeout 과 같다\n"
     "# 전체 시간 제한을 올리면 정말 멈춘 뒤 서버를 기다리는 연결까지 길어진다. 오래 걸리는 것이 정상인 경로에만 늘린다",
     INIT + SLOW + "printf '%s' \"" + GW5.replace('$', '\\$').replace('"', '\\"') + "\" > /srv/gw/conf.d/default.conf; startgw; "
     "docker exec cli sh -c 'for i in 1 2 3; do curl -s -o /dev/null --max-time 1 http://gw/search?q=shoe$i & done; curl -s -o /dev/null http://gw/items/1; "
     "for i in 1 2; do curl -s -o /dev/null http://gw/export/$i & done; wait'; true",
     [OK0,
      chk('/export 는 5초를 기다려 200 을 받는다', CK + '[ "$(Q --max-time 12 -w " %{http_code}" http://gw/export/9)" = "name=s1 uri=/export/9\n 200" ]'),
      chk('다른 경로는 여전히 3초 남짓에 504 로 끝난다',
          CK + 'r=$(Q --max-time 12 -o /dev/null -w "%{http_code} %{time_total}" http://gw/report/2); [ "${r%% *}" = 504 ] && echo "$r" | awk "{exit !(\\$2 >= 2.5 && \\$2 < 4.5)}"'),
      chk('검색은 기다리는 손님에게 지금처럼 200 이다', CK + '[ "$(Q -w " %{http_code}" "http://gw/search?q=bag")" = "name=s1 uri=/search?q=bag\n 200" ]'),
      chk('검색(/search) 쪽에는 시간 제한을 따로 늘리지 않았다',
          'docker exec gw nginx -T 2>/dev/null | awk \'/^[[:space:]]*location/ {loc = $0} /proxy_read_timeout/ && loc ~ /search/ {bad = 1} END {exit bad}\'')])

# 6 (choice) ---------------------------------------------------
b.choice('변수 proxy_pass 에 경로를 붙였을 때',
         '1번처럼 이름을 요청 때 풀려고 다음과 같이 바꿨습니다. 손님이 `http://gw/api/users?id=3` 을 요청하면 `app` 이 받는 요청 경로는 무엇일까요?\n\n'
         '```\nresolver 127.0.0.11 valid=5s;\nlocation /api/ {\n    set $up http://app;\n    proxy_pass $up/;\n}\n```',
         'proxy_pass 에 변수를 쓰면서 경로까지 적으면, nginx 는 location 과 일치한 부분을 바꾸는 일을 하지 않습니다.',
         ['`/` — 적힌 경로가 원래 요청 경로와 쿼리를 통째로 대신한다',
          '`/users?id=3` — 변수가 없을 때처럼 location 과 일치한 `/api/` 가 `/` 로 바뀐다',
          '`/api/users?id=3` — 변수를 쓰면 경로를 무시하고 원래 요청 경로를 그대로 보낸다',
          '`//api/users?id=3` — 적힌 `/` 뒤에 원래 요청 경로가 이어 붙어 슬래시가 둘이 된다'], 0,
         'proxy_pass 에 변수가 있고 경로(URI)가 함께 적혀 있으면, 그 경로가 원래 요청 URI 를 **그대로 대신**합니다. 그래서 `app` 은 `/` 만 받고 쿼리도 사라집니다. '
         'location 과 일치한 부분을 바꾸는 규칙은 변수가 없는 proxy_pass 에만 적용됩니다. 변수 proxy_pass 로 접두사를 떼려면 경로를 붙이지 말고 `rewrite ^/api/(.*)$ /$1 break;` 로 먼저 바꾸거나, '
         '`proxy_pass $up/$1$is_args$args;` 처럼 정규식 location 의 캡처로 경로를 직접 만듭니다.')

# 7 (fill) -----------------------------------------------------
b.fill('손님이 먼저 끊어도 뒤 서버 요청은 끝까지',
       '5번의 검색 요청은 앱이 1초 만에 끊어 499 가 됩니다. 그런데 검색 결과는 뒤 서버가 끝까지 만들어야 캐시가 채워져, 다음 검색이 빨라집니다. 손님이 끊어도 nginx 가 뒤 서버와의 연결을 닫지 않고 응답을 끝까지 받게 하는 지시어를 고르세요.',
       '"손님 쪽 끊김(abort)을 무시한다" 는 뜻의 proxy 모듈 지시어입니다.',
       'location /search {\n    proxy_pass http://s1;\n    {0} on;\n}',
       ['proxy_ignore_client_abort', 'proxy_next_upstream', 'proxy_request_buffering', 'keepalive_requests'], [0],
       '`proxy_ignore_client_abort on` 이면 손님이 응답을 기다리지 않고 연결을 닫아도 nginx 는 뒤 서버와의 연결을 유지해 응답을 끝까지 받습니다(기본은 off 라 함께 닫습니다). 로그에는 여전히 499 가 남을 수 있습니다. '
       '`proxy_next_upstream` 은 실패 때 다음 서버로 넘기는 조건, `proxy_request_buffering` 은 요청 본문을 다 받은 뒤 보낼지, `keepalive_requests` 는 연결 하나로 받을 요청 수라 이 상황과 관계가 없습니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import plain
plain(b, {
    1: '''docker logs gw 2>&1 | grep -m1 'connect() failed'     # upstream: "http://10.91.0.10:80/" (옛 IP)
docker inspect api | grep '"IPAddress"'    # 지금 IP 는 다르다

# 이름을 변수에 담으면 요청이 올 때마다 도커 DNS(127.0.0.11)에 다시 묻는다
```edit /srv/gw/conf.d/default.conf
     listen 80;
+    resolver 127.0.0.11 valid=5s;
     location / {
-        proxy_pass http://api;
+        set $api_up http://api;
+        proxy_pass $api_up;
         proxy_connect_timeout 2s;
```

docker exec gw nginx -t && docker exec gw nginx -s reload
sleep 1; docker exec cli curl -s 'http://gw/orders/7?x=1'

# proxy_pass http://api; 는 설정을 읽을 때 이름을 IP 로 바꿔 두고 다시 묻지 않는다. 변수를 쓰면 요청 때 resolver 로 묻고 valid(없으면 DNS 응답의 TTL) 동안만 기억한다
# 변수 proxy_pass 에 경로를 붙이지 않으면 원래 요청 경로·쿼리가 그대로 간다(경로를 붙이면 그 값으로 통째로 바뀐다)''',
    2: '''docker exec cli curl -s http://gw/static/app.css     # img: not found (정규식 \\.css$ 가 가져감)
docker exec cli curl -s http://gw/healthz            # api: no health here (정규식 ^/health 가 가져감)

# 정규식 location 은 보통 앞부분 비교보다 먼저 뽑힌다. ^~ 는 정규식을 보지 말라는 뜻, = 는 정확히 이 주소라는 뜻이다
```edit /srv/gw/conf.d/default.conf
 
-    location /static/ {
+    location ^~ /static/ {
         expires 7d;
     }
-    location /healthz {
+    location = /healthz {
         default_type text/plain;
```

docker exec gw nginx -t && docker exec gw nginx -s reload
sleep 1; docker exec cli curl -si http://gw/static/img/logo.png | grep -i -e '^HTTP' -e cache-control
docker exec cli curl -s http://gw/healthz

# 고르는 순서: = 정확히 일치 → 가장 긴 접두사(^~ 면 여기서 끝) → 정규식(적은 순서, 처음 맞는 것) → 기억해 둔 가장 긴 접두사
# 그래서 접두사 location 이 정규식에 지면 ^~ 나 = 를 붙인다. 정규식 순서를 바꾸는 것만으로는 접두사가 이기지 못한다''',
    3: '''docker exec cli curl -s 'http://gw/api/users?id=3'    # uri=/apiusers?id=3  (/api/ 가 /api 로 바뀜)
docker exec cli curl -s http://gw/shopping              # uri=/store/ping      (/shop 이 /store/ 로 바뀜)

# /api/ 는 떼지 않고 그대로 넘긴다. 주소 뒤에 경로를 적지 않으면 된다
# /shop 은 끝에 / 를 붙여 /shopping 이 걸리지 않게 하고, 바뀌는 앞부분도 맞춘다
```edit /srv/gw/conf.d/default.conf
     location /api/ {
-        proxy_pass http://app/api;
+        proxy_pass http://app;
     }
-    location /shop {
+    location /shop/ {
         proxy_pass http://app/store/;
```

docker exec gw nginx -t && docker exec gw nginx -s reload
sleep 1; for u in '/api/users?id=3' '/shop/items?c=1' /shopping; do docker exec cli curl -sL "http://gw$u"; done
docker exec cli curl -sL http://gw/shop                 # 301 /shop/ → uri=/store/

# 바뀌는 것은 'location 과 일치한 글자' 다. location /shop + proxy_pass .../store/ 면 /shop 이 /store/ 로 바뀌어 /shop/items → /store//items, /shopping → /store/ping
# location /shop/ 로 끝 슬래시를 맞추면 두 문제가 함께 사라지고, /shop 은 nginx 가 /shop/ 로 301 을 돌려준다''',
    5: '''docker exec gw cat /var/log/nginx/timing.log
# GET /search ... 499 rt=1.0  → 손님(앱)이 1초 만에 끊음. 뒤 서버는 2초면 답하므로 nginx 문제 아님
# GET /export ... 504 rt=3.0  → nginx 가 3초에 포기. 내보내기는 5초 걸리므로 이 경로만 늘린다

# 오래 걸리는 것이 정상인 /export 만 10초까지 기다린다
```edit /srv/gw/conf.d/default.conf
     proxy_read_timeout 3s;
+    location /export {
+        proxy_pass http://s1;
+        proxy_read_timeout 10s;
+    }
     location / {
```

docker exec gw nginx -t && docker exec gw nginx -s reload
sleep 1; docker exec cli curl -s -w ' %{http_code}\\n' http://gw/export/1
docker exec cli curl -s -o /dev/null -w '%{http_code} %{time_total}\\n' http://gw/report/1   # 여전히 504, 3초

# 499 는 rt 가 손님 쪽 제한(여기선 앱의 1초)과 같고 urt 도 거기서 끊긴다. 504 는 rt 가 nginx 의 proxy_read_timeout 과 같다
# 전체 시간 제한을 올리면 정말 멈춘 뒤 서버를 기다리는 연결까지 길어진다. 오래 걸리는 것이 정상인 경로에만 늘린다'''
})

if __name__ == '__main__':
    preview(b)
