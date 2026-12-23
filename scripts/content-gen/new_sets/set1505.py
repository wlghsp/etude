import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1505: 로드밸런서 단원 142(Nginx 와 서비스 메시) 실습 — 단원 142, 세트 1485(Nginx upstream 장애 판정과 재시도) 뒤에 둔다. 실습 6개 + 객관식 1 + 빈칸 1(실습 75%).
# 근거: 2026-12-22 조정자 배정(로드밸런서 분야, docker 샌드박스 진짜 nginx). 단원 142 의 Nginx 세트 766·1460·1461·1485 는 프록시 기본·upstream 나누기·
#   요청 제한·캐시·WebSocket·재시도를 다뤘고, 게이트웨이가 "요청을 보고 고르거나 바꾸는" 일(조건 라우팅·카나리 비율·그림자 트래픽·앞단 인증·응답 고쳐 쓰기·압축)은 없다.
# 샌드박스 docker(dind): 게이트웨이 gw 는 nginx:1.26-alpine, 백엔드는 nginx:alpine(return 으로 자기 이름·받은 경로·헤더를 답함)과
#   nginx:alpine 의 busybox nc 로 만든 그림자 서버(받은 요청을 /srv/shadow/req.log 에 적음). 두 이미지 모두 backend/docker/quest-images.txt 에 있다.
# 비교한 세트: 766(proxy_pass·접두사·Host/XFF·두 대·413·502/504·nginx -t·SPA), 1460(weight·backup·least_conn·ip_hash·max_fails·next_upstream·keepalive·hash consistent),
#   1461(limit_req·limit_conn·proxy_cache·WebSocket·큰 헤더·real_ip·stale·Connection 헤더), 1485(POST 재시도·tries·keepalive 순서·해시 키·worker 별 실패),
#   1473(resolver·정규식 location·proxy_pass 끝 경로·worker_connections·499/504), 1227(HAProxy 헤더·쿠키로 새 버전·헤더 고치기 — HAProxy 쪽), 70·92(Istio 가중치 YAML 읽기).
# 새 각도: 1) map 으로 앱 버전 헤더에 따라 upstream 고르기(10.x 를 1.x 로 읽는 정규식 함정), 2) split_clients 로 사용자 10% 카나리(쿠키 없는 손님이 빈 문자열로
#   해시돼 카나리로 가는 함정), 3) mirror 로 그림자 트래픽(경로·본문·표시 헤더), 4) auth_request 로 앞단 인증과 꾸민 X-User 덮기, 5) sub_filter 로 내부 주소 고쳐 쓰기
#   (뒤 서버 gzip 과 sub_filter_types 함정), 6) JSON 압축(gzip_types·gzip_proxied·gzip_min_length·gzip_vary).
#   퀴즈: 느린 그림자 서버가 keep-alive 다음 요청을 늦춤(객관식), auth_request_set 으로 인증 응답 헤더 받기(빈칸).
# 실측(2026-12-22, nginx 1.26.3): split_clients "${cookie_uid}" 에서 쿠키가 없거나 빈 값이면 10%·50%·5% 모두 첫 칸(canary)으로 간다.
#   그림자 서버가 3초 걸리면 첫 응답은 바로 오지만 같은 keep-alive 연결의 다음 요청은 3초 늦었다. 변수 proxy_pass 의 이름이 upstream 이 아니면 "no resolver defined".


def put(path, text):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"


LIB = r'''
be() { docker run -d --name $1 --network lab -v /srv/be/$1:/etc/nginx/conf.d $2 nginx:alpine sh -c 'nginx; exec sleep 7200' >/dev/null; }
echo_be() { mkdir -p /srv/be/$1; printf 'server {\n    listen 80;\n    default_type text/plain;\n    location / { return 200 "name=%s uri=$request_uri user=$http_x_user\\n"; }\n}\n' "$1" > /srv/be/$1/default.conf; be $1; }
startgw() { docker run -d --name gw --network lab -v /srv/gw/conf.d:/etc/nginx/conf.d nginx:1.26-alpine >/dev/null; docker run -d --name cli --network lab --entrypoint sleep nginx:alpine 7200 >/dev/null; for i in $(seq 40); do docker exec cli curl -s -o /dev/null http://gw/ && break; sleep 0.5; done; docker inspect -f '{{.State.StartedAt}}' gw > /var/lib/gwstate; }
'''

INIT = ("docker rm -f $(docker ps -aq) >/dev/null 2>&1; docker network rm lab >/dev/null 2>&1; rm -rf /srv/gw /srv/be /srv/shadow /srv/lab /var/lib/gwstate /var/lib/.lab*; "
        "for i in nginx:alpine nginx:1.26-alpine; do docker image inspect $i >/dev/null 2>&1 || docker pull -q $i >/dev/null 2>&1; done; "
        "docker network create lab >/dev/null; mkdir -p /srv/gw/conf.d /srv/lab; " + LIB)

CK = r'''Q() { docker exec cli curl -s --max-time 8 "$@"; }; '''
NGT = 'docker exec gw nginx -t >/dev/null 2>&1'
STAY = '[ "$(docker inspect -f \'{{.State.Running}}\' gw 2>/dev/null)" = true ] && [ "$(docker inspect -f \'{{.State.StartedAt}}\' gw)" = "$(cat /var/lib/gwstate 2>/dev/null)" ]'
OK0 = chk('설정 문법이 올바르고 gw 가 지워지거나 다시 시작되지 않았다', NGT + ' && ' + STAY)
GWCONF = ('`gw` 의 설정은 호스트의 `/srv/gw/conf.d/default.conf` 입니다(컨테이너 안 `/etc/nginx/conf.d`, http 블록 안에 include 됨). '
          '반영은 `gw` 를 지우거나 다시 만들지 말고 `docker exec gw nginx -t` 로 검사한 뒤 `docker exec gw nginx -s reload` 로 합니다. 시험은 `docker exec cli curl ...` 로 합니다.')
RELOAD = "docker exec gw nginx -t && docker exec gw nginx -s reload\nsleep 1\n"

b = SetBuilder(1505, 'Nginx 게이트웨이 손연습: 앱 버전으로 나누기, 사용자 10% 카나리, 그림자 트래픽, 앞단 인증, 응답 속 내부 주소 고치기, JSON 압축',
               '진짜 nginx 게이트웨이가 요청을 보고 보낼 곳을 고르거나, 요청·응답을 바꾸는 일을 손으로 해 봅니다. map 으로 앱 버전 헤더에 따라 서버 고르기, '
               'split_clients 로 사용자 10% 만 새 버전에 보내기, mirror 로 실제 요청을 새 버전에 그림자로 복사하기, auth_request 로 앞단에서 로그인 확인하기, '
               'sub_filter 로 응답 속 내부 주소 고쳐 쓰기, JSON 응답을 압축하기까지, 설정이 "되는 것처럼 보이지만 안 되는" 함정과 함께 다룹니다.',
               'docker', '로드밸런서', 142, 59, '🧭',
               [{"title": "Nginx map", "url": "https://nginx.org/en/docs/http/ngx_http_map_module.html"},
                {"title": "Nginx split_clients", "url": "https://nginx.org/en/docs/http/ngx_http_split_clients_module.html"},
                {"title": "Nginx mirror", "url": "https://nginx.org/en/docs/http/ngx_http_mirror_module.html"},
                {"title": "Nginx auth_request", "url": "https://nginx.org/en/docs/http/ngx_http_auth_request_module.html"},
                {"title": "Nginx sub_filter", "url": "https://nginx.org/en/docs/http/ngx_http_sub_module.html"},
                {"title": "Nginx gzip", "url": "https://nginx.org/en/docs/http/ngx_http_gzip_module.html"}], 1505)
b.use_case = 'Nginx 게이트웨이에서 버전별 나누기·카나리·그림자 트래픽·앞단 인증·응답 고쳐 쓰기·압축을 설정하고, 정말 그렇게 동작하는지 요청으로 확인할 때 써요.'

# ---------- 1 map 으로 앱 버전에 따라 나누기
GW1 = ("upstream web    { server web:80; }\nupstream api    { server api:80; }\nupstream legacy { server legacy:80; }\n\n"
       "server {\n    listen 80;\n    location / {\n        proxy_pass http://web;\n    }\n}\n")
b.nt('모바일 앱 버전 헤더에 따라 다른 서버로 보내기 (map)',
     '`gw` 뒤에 서버 셋이 있습니다(`upstream` 이름도 같습니다). 응답에 `name=서버 uri=경로` 가 찍힙니다.\n'
     '- `legacy`: 옛 모바일 앱(버전 1.x, 2.x) 전용 API\n- `api`: 새 모바일 앱(버전 3.x 이상, 10.x 같은 두 자리 버전 포함) 전용 API\n- `web`: 브라우저(앱 버전 헤더가 없음)\n\n'
     '모바일 앱은 모든 요청에 `X-App-Version: 2.7.1` 같은 헤더를 붙입니다. 지금은 모두 `web` 으로 갑니다. '
     '**앱 버전 헤더의 앞자리(주 버전)에 따라** 위처럼 나누고, 헤더가 없거나 숫자로 시작하지 않으면 `web` 으로 보내세요. 경로와 쿼리는 그대로 가야 합니다.\n\n'
     '시험: `docker exec cli curl -s -H "X-App-Version: 10.0.2" http://gw/v1/items?id=3`\n\n' + GWCONF,
     '`map` 은 http 블록에서 한 값(여기서는 `$http_x_app_version`)을 보고 새 변수를 만듭니다. 정규식 줄은 `~` 로 시작하고 위에서부터 처음 맞는 줄을 씁니다. '
     '만든 변수를 `proxy_pass http://$변수;` 에 쓰면, 값이 upstream 이름과 같을 때는 DNS 를 묻지 않습니다. `10.0.2` 가 어느 줄에 먼저 걸리는지 확인하세요.',
     "cat > /srv/gw/conf.d/default.conf <<'EOF'\nupstream web    { server web:80; }\nupstream api    { server api:80; }\nupstream legacy { server legacy:80; }\n\n"
     "map $http_x_app_version $app_pool {\n    default                 web;\n    \"~^[12]\\.\"             legacy;\n    \"~^([3-9]|[1-9][0-9]+)\\.\" api;\n}\n\n"
     "server {\n    listen 80;\n    location / {\n        proxy_pass http://$app_pool;\n    }\n}\nEOF\n" + RELOAD +
     "for v in 2.7.1 3.0.0 10.0.2; do docker exec cli curl -s -H \"X-App-Version: $v\" 'http://gw/v1/items?id=3'; done\n\n"
     "# ~^[1-2] 처럼 끝을 막지 않으면 10.0.2 도 '1' 로 시작해 legacy 로 간다. 주 버전 뒤의 점까지 맞춘다\n"
     "# 변수 proxy_pass 에 경로를 붙이지 않았으므로 원래 경로·쿼리가 그대로 간다. 값이 upstream 이름이 아니면 resolver 가 있어야 한다",
     INIT + "for s in web api legacy; do echo_be $s; done; " + put('/srv/gw/conf.d/default.conf', GW1) + "; startgw; true",
     [OK0,
      chk('1.x·2.x 는 legacy 로, 경로·쿼리 그대로', CK + 'for v in 1.$(( $(od -An -N1 -tu1 /dev/urandom) % 10 )).4 2.$(( $(od -An -N1 -tu1 /dev/urandom) % 10 )); do '
          'Q -H "X-App-Version: $v" "http://gw/v1/o/$v?q=1" | grep -qx "name=legacy uri=/v1/o/$v?q=1 user=" || exit 1; done'),
      chk('3.x 이상(두 자리 주 버전 포함)은 api 로',
          CK + 'for v in $(( 3 + $(od -An -N1 -tu1 /dev/urandom) % 7 )).1.0 $(( 10 + $(od -An -N1 -tu1 /dev/urandom) % 20 )).0.2 1$(( $(od -An -N1 -tu1 /dev/urandom) % 3 )).4; do '
          'Q -H "X-App-Version: $v" "http://gw/v2/p?v=$v" | grep -qx "name=api uri=/v2/p?v=$v user=" || exit 1; done'),
      chk('버전 헤더가 없거나 숫자로 시작하지 않으면 web 으로',
          CK + 'Q http://gw/home | grep -qx "name=web uri=/home user=" && Q -H "X-App-Version: beta" http://gw/home | grep -qx "name=web uri=/home user="')])

# ---------- 2 split_clients 로 사용자 10% 카나리
GW2 = ("upstream stable { server stable:80; }\nupstream canary { server canary:80; }\n\n"
       "server {\n    listen 80;\n    location / {\n        proxy_pass http://stable;\n    }\n}\n")
CNT = ('docker exec cli sh -c \'n=0; for i in $(seq 400); do curl -s --max-time 3 -b "uid=u$RANDOM$i$RANDOM" http://gw/p; done\' | grep -c "^name=canary"')
b.nt('로그인한 사용자 10% 만 새 버전으로, 같은 사람은 늘 같은 쪽으로 (split_clients)',
     '새 버전 `canary` 를 시험하려고 합니다. 로그인한 손님은 `uid` 쿠키(예: `uid=u8812`)를 가지고 옵니다. 다음이 되게 `gw` 를 고치세요.\n'
     '- 로그인한 손님의 **약 10%** 를 `canary` 로, 나머지는 `stable` 로 보낸다.\n'
     '- **같은 uid 는 늘 같은 쪽**으로 간다(새로 고칠 때마다 바뀌면 안 됨).\n'
     '- **uid 쿠키가 없는 손님(로그인 전)이나 값이 빈 손님은 모두 `stable`** 로 보낸다. 다른 쿠키만 있는 손님도 마찬가지입니다.\n\n'
     '시험: `docker exec cli curl -s -b uid=u8812 http://gw/`\n\n' + GWCONF,
     '`split_clients "키" $변수 { 10% 값; * 값; }` 은 키를 해시해 비율대로 값을 고릅니다. 키가 같으면 늘 같은 값입니다. '
     '쿠키가 없을 때 키가 무엇이 되는지, 그 빈 문자열이 어느 칸에 떨어지는지 직접 요청해 보세요. 빈 값만 따로 고르려면 `map` 을 한 번 더 겹칠 수 있습니다.',
     "cat > /srv/gw/conf.d/default.conf <<'EOF'\nupstream stable { server stable:80; }\nupstream canary { server canary:80; }\n\n"
     "split_clients \"${cookie_uid}\" $split_pool {\n    10%  canary;\n    *    stable;\n}\n"
     "map $cookie_uid $release_pool {\n    \"\"       stable;\n    default  $split_pool;\n}\n\n"
     "server {\n    listen 80;\n    location / {\n        proxy_pass http://$release_pool;\n    }\n}\nEOF\n" + RELOAD +
     "docker exec cli curl -s http://gw/                     # stable (쿠키 없음)\n"
     "docker exec cli sh -c 'for i in $(seq 200); do curl -s -b uid=u$i http://gw/; done' | cut -d' ' -f1 | sort | uniq -c\n\n"
     "# 쿠키가 없으면 ${cookie_uid} 는 빈 문자열이고, 빈 문자열의 해시는 0 이라 첫 칸(10% canary)에 떨어진다. 로그인 전 손님이 모두 카나리로 간다\n"
     "# 그래서 빈 값을 map 으로 먼저 걸러 stable 로 보낸다. 비율의 첫 칸을 stable 90% 로 바꿔 순서를 뒤집는 것도 한 방법이다",
     INIT + "for s in stable canary; do echo_be $s; done; " + put('/srv/gw/conf.d/default.conf', GW2) + "; startgw; true",
     [OK0,
      chk('uid 가 다른 손님 400명 가운데 4%~16% 가 canary 로 간다', CK + 'n=$(' + CNT + '); echo "canary $n/400"; [ "$n" -ge 16 ] && [ "$n" -le 64 ]'),
      chk('같은 uid 는 여러 번 보내도 같은 쪽이다',
          'r=$(docker exec cli sh -c \'for i in $(seq 30); do u=u$RANDOM$i; a=$(curl -s -b uid=$u http://gw/x | cut -d" " -f1); b=$(curl -s -b uid=$u http://gw/y | cut -d" " -f1); '
          'c=$(curl -s -b "lang=ko; uid=$u" http://gw/z | cut -d" " -f1); [ -n "$a" ] && [ "$a" = "$b" ] && [ "$a" = "$c" ] || echo bad; done\'); [ -z "$r" ]'),
      chk('uid 쿠키가 없거나 비었거나 다른 쿠키만 있으면 늘 stable 이다',
          CK + 'Q http://gw/n0 | grep -q "^name=stable uri=/n0 " || exit 1; for c in "uid=" "lang=ko" "lang=ko; uid="; do for i in 1 2; do Q -b "$c" http://gw/n$i | grep -q "^name=stable uri=/n$i " || exit 1; done; done')])

# ---------- 3 mirror 로 그림자 트래픽
SHADOW_SH = r'''# 그림자 서버: 받은 요청을 /log/req.log 에 "메서드 경로 x-shadow=값 body=본문" 한 줄로 적고 200 을 답한다
read -r m p v
cl=0; xs=-
while read -r l; do
  l=$(printf '%s' "$l" | tr -d '\r'); [ -z "$l" ] && break
  case "$l" in [Cc]ontent-[Ll]ength:*) cl=$(echo "${l#*:}" | tr -dc 0-9);; [Xx]-[Ss]hadow:*) xs=$(echo "${l#*:}" | tr -d ' ');; esac
done
body=""; [ "${cl:-0}" -gt 0 ] && body=$(head -c "$cl")
echo "$m $p x-shadow=$xs body=$body" >> /log/req.log
printf 'HTTP/1.0 200 OK\r\nContent-Type: text/plain\r\nContent-Length: 12\r\nConnection: close\r\n\r\nname=shadow\n'
'''
PROD3 = "server {\n    listen 80;\n    default_type text/plain;\n    location / { return 200 \"name=prod uri=$request_uri shadow=$http_x_shadow\\n\"; }\n}\n"
GW3 = ("upstream prod   { server prod:80; }\nupstream shadow { server shadow:80; }\n\n"
       "server {\n    listen 80;\n    location / {\n        proxy_pass http://prod;\n    }\n}\n")
b.nt('주문 요청을 새 버전에 그림자로 복사하기 (mirror)',
     '주문 서비스 새 버전 `shadow` 를 실제 손님 요청으로 시험하려고 합니다. 손님은 지금처럼 `prod` 의 응답만 받고, **`/orders/` 아래로 오는 요청은 같은 경로·본문 그대로 `shadow` 에도 한 벌씩 복사**해 보내세요.\n\n'
     '- 손님 응답은 늘 `prod` 의 것(`name=prod uri=... shadow=`)이다. `prod` 는 받은 `X-Shadow` 헤더 값을 `shadow=` 뒤에 찍습니다.\n'
     '- 그림자 요청에는 `X-Shadow: 1` 헤더를 붙여, 새 버전이 실제 결제를 하지 않게 한다. (`prod` 로 가는 요청에는 붙이지 않는다.)\n'
     '- `/orders/` 밖의 요청(장바구니 `/cart/...` 등)은 `shadow` 로 복사하지 않는다.\n\n'
     '`shadow` 가 받은 요청은 호스트의 `/srv/shadow/req.log` 에 `메서드 경로 x-shadow=값 body=본문` 으로 한 줄씩 쌓입니다. '
     '시험: `docker exec cli curl -s -d item=7 http://gw/orders/1001`\n\n' + GWCONF,
     '`mirror /경로;` 는 요청마다 그 경로로 내부 하위 요청을 하나 더 만듭니다(응답은 버림). 그 경로는 `internal` location 으로 두고 거기서 `shadow` 로 proxy_pass 합니다. '
     '그때 하위 요청의 URI 는 원래 요청의 것이 아니라 mirror 에 적은 경로라는 점을 req.log 로 확인하세요. 원래 URI 는 변수로 남아 있습니다.',
     "cat > /srv/gw/conf.d/default.conf <<'EOF'\nupstream prod   { server prod:80; }\nupstream shadow { server shadow:80; }\n\n"
     "server {\n    listen 80;\n    location / {\n        proxy_pass http://prod;\n    }\n    location /orders/ {\n        mirror /_shadow;\n        proxy_pass http://prod;\n    }\n"
     "    location = /_shadow {\n        internal;\n        proxy_set_header X-Shadow 1;\n        proxy_pass http://shadow$request_uri;\n    }\n}\nEOF\n" + RELOAD +
     "docker exec cli curl -s -d item=7 http://gw/orders/1001; sleep 0.5; tail -1 /srv/shadow/req.log   # POST /orders/1001 x-shadow=1 body=item=7\n\n"
     "# mirror 하위 요청의 URI 는 /_shadow 다. proxy_pass http://shadow; 로 두면 shadow 는 /_shadow 만 받는다. $request_uri 로 원래 경로·쿼리를 붙인다\n"
     "# 본문은 mirror_request_body(기본 on)로 함께 간다. 그림자 서버가 느리면 같은 연결의 다음 요청이 늦어질 수 있으니 그림자 쪽 시간 제한을 짧게 둔다",
     INIT + "mkdir -p /srv/be/prod /srv/shadow; " + put('/srv/be/prod/default.conf', PROD3) + "; be prod; " + put('/srv/lab/shadow.sh', SHADOW_SH) + "; touch /srv/shadow/req.log; chmod 666 /srv/shadow/req.log; "
     "docker run -d --name shadow --network lab -v /srv/shadow:/log -v /srv/lab/shadow.sh:/h.sh:ro nginx:alpine nc -ll -p 80 -e sh /h.sh >/dev/null; "
     + put('/srv/gw/conf.d/default.conf', GW3) + "; startgw; true",
     [OK0,
      chk('주문 요청의 손님 응답은 prod 의 것이고(X-Shadow 없이), shadow 는 같은 경로·본문을 X-Shadow: 1 과 함께 받는다',
          CK + 't=$(od -An -N4 -tu4 /dev/urandom | tr -d " "); r=$(Q -d "item=$t&qty=2" "http://gw/orders/$t?src=app"); [ "$r" = "name=prod uri=/orders/$t?src=app shadow=" ] || exit 1; '
          'i=0; while ! grep -qxF "POST /orders/$t?src=app x-shadow=1 body=item=$t&qty=2" /srv/shadow/req.log && [ $i -lt 30 ]; do sleep 0.1; i=$((i+1)); done; [ $i -lt 30 ]'),
      chk('/orders/ 밖의 요청은 shadow 로 복사하지 않는다',
          CK + 't=$(od -An -N4 -tu4 /dev/urandom | tr -d " "); Q "http://gw/cart/$t" | grep -qx "name=prod uri=/cart/$t shadow=" && Q -d "x=$t" "http://gw/pay/$t" | grep -qx "name=prod uri=/pay/$t shadow=" && sleep 0.5 && ! grep -q "$t" /srv/shadow/req.log')])

# ---------- 4 auth_request
AUTH = ("map $http_authorization $who {\n    default \"\";\n    include /etc/nginx/conf.d/tokens.map;\n}\n"
        "server {\n    listen 80;\n    default_type text/plain;\n    location = /check {\n        if ($who = \"\") { return 401 \"no\\n\"; }\n"
        "        add_header X-User $who always;\n        return 200 \"ok\\n\";\n    }\n    location / { return 404; }\n}\n")
GW4 = ("upstream admin { server admin:80; }\nupstream auth  { server auth:80; }\n\n"
       "server {\n    listen 80;\n    location /public/ {\n        proxy_pass http://admin;\n    }\n    location /admin/ {\n        proxy_pass http://admin;\n    }\n}\n")
b.nt('관리 화면 앞에서 로그인 확인하고 사용자 이름 넘기기 (auth_request)',
     '`admin` 서버의 관리 화면(`/admin/`)은 지금 아무나 들어옵니다. 사내 인증 서비스 `auth` 가 있습니다. `auth` 의 `GET /check` 는 요청의 `Authorization: Bearer 토큰` 이 맞으면 '
     '**200 과 함께 응답 헤더 `X-User: 이름`** 을, 아니면 401 을 줍니다. `admin` 은 응답에 받은 `X-User` 헤더를 `user=` 로 찍고, 그 값을 믿고 권한을 줍니다.\n\n'
     '`gw` 를 고쳐 다음이 되게 하세요.\n'
     '- `/admin/` 은 `gw` 가 먼저 `auth` 에 물어 보고, 토큰이 없거나 틀리면 **401** 로 돌려보낸다.\n'
     '- 토큰이 맞으면 `admin` 으로 보내면서 **`auth` 가 알려 준 이름을 `X-User` 로** 넘긴다. 손님이 `X-User: root` 처럼 직접 꾸며 보낸 값은 절대 넘어가면 안 됩니다.\n'
     '- `/public/` 은 지금처럼 로그인 없이 열린다.\n\n'
     '시험용 토큰은 `cat /srv/lab/tokens.txt` 에 있습니다. 시험: `docker exec cli curl -s -H "Authorization: Bearer 토큰" http://gw/admin/users`\n\n' + GWCONF,
     '`auth_request /내부경로;` 는 요청마다 하위 요청을 만들어 2xx 면 통과, 401·403 이면 그 코드를 손님에게 돌려줍니다. 하위 요청이 받은 응답 헤더는 원래 요청에서 바로 보이지 않아, '
     'auth_request 모듈의 다른 지시어로 변수에 옮겨 담아야 합니다. 손님이 보낸 같은 이름의 헤더가 그대로 넘어가지 않는지도 확인하세요. 하위 요청에 요청 본문까지 보낼 필요는 없습니다.',
     "cat > /srv/gw/conf.d/default.conf <<'EOF'\nupstream admin { server admin:80; }\nupstream auth  { server auth:80; }\n\n"
     "server {\n    listen 80;\n    location /public/ {\n        proxy_pass http://admin;\n    }\n    location /admin/ {\n        auth_request /_auth;\n"
     "        auth_request_set $auth_user $upstream_http_x_user;\n        proxy_set_header X-User $auth_user;\n        proxy_pass http://admin;\n    }\n"
     "    location = /_auth {\n        internal;\n        proxy_pass http://auth/check;\n        proxy_pass_request_body off;\n        proxy_set_header Content-Length \"\";\n    }\n}\nEOF\n" + RELOAD +
     "T=$(head -1 /srv/lab/tokens.txt | cut -d' ' -f2)\n"
     "docker exec cli curl -s -o /dev/null -w '%{http_code}\\n' http://gw/admin/users                    # 401\n"
     "docker exec cli curl -s -H \"Authorization: Bearer $T\" -H 'X-User: root' http://gw/admin/users   # user=alice\n\n"
     "# proxy_set_header X-User 로 덮어써야 손님이 꾸민 X-User 가 사라진다(덮지 않으면 원래 요청 헤더가 그대로 간다)\n"
     "# 인증 하위 요청은 원래 요청의 헤더(Authorization)를 함께 가져간다. 본문은 필요 없으니 proxy_pass_request_body off 와 빈 Content-Length 로 뺀다",
     INIT + "A=t$(od -An -N6 -tx1 /dev/urandom | tr -d ' \\n'); B=t$(od -An -N6 -tx1 /dev/urandom | tr -d ' \\n'); printf 'alice %s\\nbob %s\\n' $A $B > /srv/lab/tokens.txt; cp /srv/lab/tokens.txt /var/lib/.lab_tok; "
     "echo_be admin; mkdir -p /srv/be/auth; " + put('/srv/be/auth/default.conf', AUTH) + "; printf '\"Bearer %s\" alice;\\n\"Bearer %s\" bob;\\n' $A $B > /srv/be/auth/tokens.map; be auth; "
     + put('/srv/gw/conf.d/default.conf', GW4) + "; startgw; true",
     [OK0,
      chk('토큰이 없거나 틀리면 /admin/ 은 401 이고 admin 까지 가지 않는다',
          CK + '[ "$(Q -o /dev/null -w "%{http_code}" http://gw/admin/users)" = 401 ] && [ "$(Q -o /dev/null -w "%{http_code}" -H "Authorization: Bearer nope$$" -H "X-User: root" http://gw/admin/users)" = 401 ]'),
      chk('맞는 토큰이면 admin 이 auth 가 알려 준 이름을 받는다 (꾸민 X-User 는 덮인다)',
          CK + 'n=u$(od -An -N3 -tx1 /dev/urandom | tr -d " \\n"); k=t$(od -An -N6 -tx1 /dev/urandom | tr -d " \\n"); printf "\\"Bearer %s\\" %s;\\n" $k $n >> /srv/be/auth/tokens.map; '
          'docker exec auth nginx -s reload >/dev/null 2>&1; sleep 1; '
          '{ cat /var/lib/.lab_tok; echo "$n $k"; } > /var/lib/.lab_tok2; '
          'while read u t; do r=$(Q -H "Authorization: Bearer $t" -H "X-User: root" http://gw/admin/u/$u); [ "$r" = "name=admin uri=/admin/u/$u user=$u" ] || exit 1; done < /var/lib/.lab_tok2'),
      chk('/public/ 은 로그인 없이 열린다', CK + 'Q http://gw/public/faq | grep -q "^name=admin uri=/public/faq "')])

# ---------- 5 sub_filter
LEG = ("server {\n    listen 80;\n    root /usr/share/nginx/html;\n    gzip on;\n    gzip_http_version 1.0;\n    gzip_min_length 0;\n    gzip_types application/javascript;\n}\n")
HTML = ('<!doctype html>\n<html><head><link rel="stylesheet" href="http://legacy.internal:8080/static/site.css"></head>\n'
        '<body><a href="http://legacy.internal:8080/shop?ref=TOK">shop</a> <a href="http://legacy.internal:8080/help">help</a>\n'
        '<script src="http://legacy.internal:8080/static/app.js"></script></body></html>\n')
JS = 'const API = "http://legacy.internal:8080/api/TOK";\nconst CDN = "http://legacy.internal:8080/static";\nfetch(API).then(r => r.json());\n'
GW5 = ("upstream legacy { server legacy:80; }\n\n"
       "server {\n    listen 80;\n    location / {\n        proxy_pass http://legacy;\n    }\n}\n")
CMP5 = ('ok=1; for f in index.html static/app.js; do want=$(sed "s#http://legacy.internal:8080#https://shop.example.com#g" /var/lib/.lab_leg/$f | md5sum); '
        'g=$(docker exec cli curl -s --max-time 5 --compressed -H "Accept-Encoding: gzip" http://gw/$f | md5sum); p=$(docker exec cli curl -s --max-time 5 http://gw/$f | md5sum); '
        '[ "$g" = "$want" ] || { echo "$f gzip 손님 다름"; ok=0; }; [ "$p" = "$want" ] || { echo "$f 압축 없는 손님 다름"; ok=0; }; done; [ $ok = 1 ]')
b.nt('옛 서버가 응답에 박아 넣은 내부 주소를 게이트웨이에서 고쳐 쓰기 (sub_filter)',
     '다른 팀의 옛 서버 `legacy` 는 HTML 과 자바스크립트 안에 내부 주소 `http://legacy.internal:8080` 을 그대로 박아 넣습니다. 손님 브라우저는 그 주소에 닿지 못해 화면이 깨집니다. '
     '`legacy` 의 파일(`/srv/be/legacy/html`)은 그 팀 것이라 **고칠 수 없습니다**.\n\n'
     '`gw` 에서 응답을 고쳐 써서, `/index.html` 과 `/static/app.js` 응답 안의 `http://legacy.internal:8080` 이 **모두** `https://shop.example.com` 으로 바뀌게 하세요. 다른 글자는 그대로여야 합니다. '
     '브라우저처럼 `Accept-Encoding: gzip` 을 보내는 손님에게도 바뀐 내용이 가야 합니다.\n\n'
     '시험: `docker exec cli curl -s --compressed -H "Accept-Encoding: gzip" http://gw/index.html`\n\n' + GWCONF,
     '`sub_filter` 는 기본으로 한 번만, 그리고 text/html 응답에서만 바꿉니다. 또 압축된 응답은 읽지 못합니다. gzip 을 보낸 손님과 보내지 않은 손님의 결과를 견줘 보고, '
     '뒤 서버가 왜 압축해서 보내는지(손님의 어떤 요청 헤더가 그대로 넘어가는지) 생각해 보세요.',
     "cat > /srv/gw/conf.d/default.conf <<'EOF'\nupstream legacy { server legacy:80; }\n\n"
     "server {\n    listen 80;\n    location / {\n        proxy_pass http://legacy;\n        proxy_set_header Accept-Encoding \"\";\n"
     "        sub_filter 'http://legacy.internal:8080' 'https://shop.example.com';\n        sub_filter_once off;\n        sub_filter_types application/javascript;\n    }\n}\nEOF\n" + RELOAD +
     "docker exec cli curl -s --compressed -H 'Accept-Encoding: gzip' http://gw/index.html | grep -c legacy.internal    # 0\n"
     "docker exec cli curl -s http://gw/static/app.js\n\n"
     "# 손님의 Accept-Encoding: gzip 이 뒤 서버로 넘어가 gzip 응답이 오면 sub_filter 는 바꾸지 못한다. 뒤로는 압축하지 말라고(빈 값) 보낸다\n"
     "# sub_filter_once 기본 on 은 응답마다 첫 하나만 바꾼다. text/html 밖(자바스크립트)은 sub_filter_types 에 더한다",
     INIT + "mkdir -p /srv/be/legacy/html/static /var/lib/.lab_leg/static; t=$(od -An -N4 -tu4 /dev/urandom | tr -d ' '); "
     + put('/srv/be/legacy/html/index.html', HTML) + "; " + put('/srv/be/legacy/html/static/app.js', JS) + "; "
     "sed -i \"s/TOK/$t/\" /srv/be/legacy/html/index.html /srv/be/legacy/html/static/app.js; echo 'body{}' > /srv/be/legacy/html/static/site.css; "
     "cp /srv/be/legacy/html/index.html /var/lib/.lab_leg/; cp /srv/be/legacy/html/static/app.js /var/lib/.lab_leg/static/; "
     "mkdir -p /srv/be/legacy/conf; " + put('/srv/be/legacy/conf/default.conf', LEG) + "; cp /srv/be/legacy/conf/default.conf /var/lib/.lab_leg/legacy.conf; "
     "docker run -d --name legacy --network lab -v /srv/be/legacy/conf:/etc/nginx/conf.d -v /srv/be/legacy/html:/usr/share/nginx/html:ro nginx:alpine sh -c 'nginx; exec sleep 7200' >/dev/null; "
     + put('/srv/gw/conf.d/default.conf', GW5) + "; startgw; true",
     [OK0,
      chk('legacy 의 파일과 설정은 그대로다',
          'cmp -s /srv/be/legacy/html/index.html /var/lib/.lab_leg/index.html && cmp -s /srv/be/legacy/html/static/app.js /var/lib/.lab_leg/static/app.js && '
          'cmp -s /srv/be/legacy/conf/default.conf /var/lib/.lab_leg/legacy.conf && docker exec legacy sh -c "nginx -T 2>/dev/null" | grep -q "gzip_http_version 1.0;"'),
      chk('HTML 과 JS 응답의 내부 주소가 모두 바뀌고 나머지 글자는 그대로다 (gzip 을 보내는 손님 포함)', CMP5)])

# ---------- 6 JSON 압축
GW6 = ("upstream api { server api:80; }\n\n"
       "server {\n    listen 80;\n    gzip on;\n    location / {\n        proxy_pass http://api;\n    }\n}\n")
API6 = "server {\n    listen 80;\n    root /usr/share/nginx/html;\n}\n"
HDR = 'docker exec cli curl -s --max-time 5 -o /dev/null -D - '
b.nt('앞단 로드밸런서를 거친 JSON 응답도 압축하기 (gzip)',
     '`gw` 에는 `gzip on;` 이 있는데도 모바일 앱이 받는 JSON 응답(`/data/big.json`, 수십 KB)이 압축되지 않아 데이터 요금 불만이 나옵니다. '
     '실제 손님 요청은 앞단 로드밸런서를 거쳐 오기 때문에 모두 `Via: 1.1 front-lb` 헤더를 달고 옵니다.\n\n'
     '`gw` 를 고쳐 다음이 되게 하세요.\n'
     '- `Accept-Encoding: gzip` 을 보낸 손님에게 **1 KB 이상**인 JSON 응답은 gzip 으로 준다. `Via` 헤더가 있어도 마찬가지다.\n'
     '- 압축한 응답에는 중간 캐시가 손님별로 나눠 저장하도록 `Vary: Accept-Encoding` 이 붙는다.\n'
     '- 1 KB 보다 작은 JSON(`/data/small.json`)은 압축하지 않는다(압축 머리가 더 큼). gzip 을 보내지 않은 손님은 압축하지 않은 원래 내용을 받는다.\n\n'
     '시험: `docker exec cli curl -s -o /dev/null -D - -H "Accept-Encoding: gzip" -H "Via: 1.1 front-lb" http://gw/data/big.json`\n\n' + GWCONF,
     '`gzip on` 만으로는 text/html 만 압축합니다. 또 nginx 는 요청에 `Via` 헤더가 있으면 "프록시를 거친 요청" 으로 보고, 그런 요청의 응답을 압축할지를 따로 정하는 지시어가 있습니다(기본은 압축 안 함). '
     '압축할 최소 크기, Vary 헤더를 붙이는 지시어도 gzip 모듈 문서에 있습니다.',
     "sed -i 's/^    gzip on;$/    gzip on;\\n    gzip_types application\\/json;\\n    gzip_proxied any;\\n    gzip_min_length 1024;\\n    gzip_vary on;/' /srv/gw/conf.d/default.conf\n" + RELOAD +
     "docker exec cli curl -s -o /dev/null -D - -H 'Accept-Encoding: gzip' -H 'Via: 1.1 front-lb' http://gw/data/big.json | grep -i -e content-encoding -e vary\n"
     "docker exec cli curl -s -o /dev/null -D - -H 'Accept-Encoding: gzip' http://gw/data/small.json | grep -ic content-encoding   # 0\n\n"
     "# gzip_proxied 기본 off 는 Via 가 붙은(프록시를 거친) 요청에는 압축하지 않는다. 앞단 로드밸런서 뒤에 있으면 모든 요청이 여기에 걸린다\n"
     "# gzip_types 에 text/html 은 늘 들어 있고 JSON 은 직접 더해야 한다. gzip_min_length 는 응답의 Content-Length 를 보고 정한다",
     INIT + "mkdir -p /srv/be/api/conf /srv/be/api/html/data; " + put('/srv/be/api/conf/default.conf', API6) + "; "
     "awk -v s=$(od -An -N2 -tu2 /dev/urandom | tr -d ' ') 'BEGIN {srand(s); printf \"[\"; for (i = 0; i < 400; i++) printf \"%s{\\\"id\\\":%d,\\\"sku\\\":\\\"SKU-%06d\\\",\\\"stock\\\":%d}\", (i ? \",\" : \"\"), i, int(rand() * 999999), int(rand() * 50); print \"]\"}' > /srv/be/api/html/data/big.json; "
     "printf '{\"ok\":true,\"items\":[1,2,3],\"note\":\"%s\"}\\n' $(od -An -N8 -tx1 /dev/urandom | tr -d ' \\n') > /srv/be/api/html/data/small.json; "
     "docker run -d --name api --network lab -v /srv/be/api/conf:/etc/nginx/conf.d -v /srv/be/api/html:/usr/share/nginx/html:ro nginx:alpine sh -c 'nginx; exec sleep 7200' >/dev/null; "
     + put('/srv/gw/conf.d/default.conf', GW6) + "; startgw; true",
     [OK0,
      chk('Via 가 있는 gzip 손님에게 큰 JSON 이 gzip 과 Vary 를 달고 가고, 풀면 원래 내용과 같다',
          'h=$(' + HDR + '-H "Accept-Encoding: gzip" -H "Via: 1.1 front-lb" http://gw/data/big.json); echo "$h" | grep -iq "^content-encoding: *gzip" && echo "$h" | grep -iq "^vary: *accept-encoding" && '
          '[ "$(docker exec cli curl -s --max-time 5 --compressed -H "Via: 1.1 front-lb" http://gw/data/big.json | md5sum)" = "$(md5sum < /srv/be/api/html/data/big.json)" ]'),
      chk('Via 없는 gzip 손님에게도 큰 JSON 이 gzip 으로 간다',
          HDR + '-H "Accept-Encoding: gzip" http://gw/data/big.json | grep -iq "^content-encoding: *gzip"'),
      chk('작은 JSON 과 gzip 을 보내지 않은 손님은 압축하지 않는다',
          '! ' + HDR + '-H "Accept-Encoding: gzip" -H "Via: 1.1 front-lb" http://gw/data/small.json | grep -iq "^content-encoding" && '
          '! ' + HDR + 'http://gw/data/big.json | grep -iq "^content-encoding" && '
          '[ "$(docker exec cli curl -s --max-time 5 http://gw/data/big.json | md5sum)" = "$(md5sum < /srv/be/api/html/data/big.json)" ]')])

# ---------- 7 객관식
b.choice('그림자 서버가 느려졌을 때',
         '3번처럼 `/orders/` 요청을 `mirror` 로 `shadow` 에 복사하고 있습니다. 어느 날 `shadow` 가 요청마다 3초씩 걸리기 시작했습니다(`prod` 는 여전히 0.01초). '
         '모바일 앱은 keep-alive 연결 하나로 주문 요청을 연달아 보냅니다. 손님 쪽에서 보이는 일로 맞는 것은?',
         '손님에게 첫 응답이 가는 때와, 같은 연결에서 다음 요청을 받을 수 있게 되는 때를 나눠서 생각해 보세요.',
         ['첫 주문의 응답은 바로 오지만, 같은 연결의 다음 주문은 그림자 요청이 끝날 때까지 약 3초 늦게 처리된다',
          '모든 주문 응답이 3초씩 늦게 온다. nginx 는 그림자 응답을 받은 뒤에야 prod 의 응답을 손님에게 보낸다',
          '손님 쪽은 전혀 느려지지 않는다. 그림자 하위 요청은 별도 worker 가 맡아 원래 연결과 묶이지 않는다',
          '그림자 요청이 3초 넘게 걸리면 nginx 가 원래 요청까지 504 로 끝내 주문이 실패한 것으로 보인다'], 0,
         '실측(nginx 1.26): 첫 응답은 prod 가 답하는 대로 바로 오지만, 원래 요청은 mirror 하위 요청이 끝나야 마무리되므로 같은 keep-alive 연결의 다음 요청이 그만큼 늦게 처리됩니다. '
         '그래서 그림자 location 에 `proxy_connect_timeout`·`proxy_read_timeout` 을 짧게 두어 느린 새 버전이 실제 손님을 끌고 내려가지 않게 합니다. '
         'prod 응답을 붙잡아 두거나, 그림자 실패를 원래 요청의 504 로 바꾸지는 않습니다. 하위 요청은 같은 worker·같은 요청 안에서 돕니다.')

# ---------- 8 빈칸
b.fill('인증 응답의 헤더를 원래 요청으로 옮겨 담기',
       '4번에서 `auth` 가 하위 요청의 응답 헤더 `X-User` 로 알려 준 이름을 `admin` 으로 넘기려고 합니다. 빈칸에 들어갈 변수를 고르세요.',
       '헤더를 가리키는 변수는 누가 보낸 헤더인지(손님, nginx, 인증 하위 요청의 상대)에 따라 앞부분이 다릅니다. 꾸민 값이 섞이지 않는 쪽을 고르세요.',
       'location /admin/ {\n    auth_request /_auth;\n    auth_request_set $auth_user {0};\n    proxy_set_header X-User $auth_user;\n    proxy_pass http://admin;\n}',
       ['$upstream_http_x_user', '$http_x_user', '$sent_http_x_user', '$remote_user'], [0],
       '`$upstream_http_x_user` 는 하위 요청(`/_auth`)이 뒤 서버에게서 받은 응답 헤더 `X-User` 입니다. `auth_request_set` 이 그 값을 원래 요청의 변수로 옮겨 담아 줍니다. '
       '`$http_x_user` 는 **손님이 보낸** 요청 헤더라 꾸민 값이 그대로 들어오고, `$sent_http_x_user` 는 nginx 가 손님에게 보내는 응답 헤더, '
       '`$remote_user` 는 Basic 인증에서 손님이 적은 이름이라 auth 서비스의 결과가 아닙니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import plain
plain(b, {
    1: '''# 앱 버전 헤더를 보고 보낼 묶음 이름을 정하는 표를 만든다. 1. 과 2. 로 시작하면 legacy, 3 이상이면 api 다
```edit /srv/gw/conf.d/default.conf
 
+map $http_x_app_version $app_pool {
+    default                 web;
+    "~^[12]\\."             legacy;
+    "~^([3-9]|[1-9][0-9]+)\\." api;
+}
+
 server {
```

# 표가 고른 이름으로 보낸다
```edit /srv/gw/conf.d/default.conf
     location / {
-        proxy_pass http://web;
+        proxy_pass http://$app_pool;
     }
```

docker exec gw nginx -t && docker exec gw nginx -s reload
sleep 1; for v in 2.7.1 3.0.0 10.0.2; do docker exec cli curl -s -H "X-App-Version: $v" 'http://gw/v1/items?id=3'; done

# ~^[1-2] 처럼 끝을 막지 않으면 10.0.2 도 '1' 로 시작해 legacy 로 간다. 주 버전 뒤의 점까지 맞춘다
# 변수 proxy_pass 에 경로를 붙이지 않았으므로 원래 경로·쿼리가 그대로 간다. 값이 upstream 이름이 아니면 resolver 가 있어야 한다''',
    2: '''# uid 를 해시해 10% 는 canary, 나머지는 stable 로 나눈다. uid 가 같으면 늘 같은 쪽이다.
# uid 가 비어 있으면 나누지 않고 stable 로 보내는 표를 하나 더 둔다
```edit /srv/gw/conf.d/default.conf
 upstream canary { server canary:80; }
+
+split_clients "${cookie_uid}" $split_pool {
+    10%  canary;
+    *    stable;
+}
+map $cookie_uid $release_pool {
+    ""       stable;
+    default  $split_pool;
+}
 
```

# 표가 고른 이름으로 보낸다
```edit /srv/gw/conf.d/default.conf
     location / {
-        proxy_pass http://stable;
+        proxy_pass http://$release_pool;
     }
```

docker exec gw nginx -t && docker exec gw nginx -s reload
sleep 1; docker exec cli curl -s http://gw/                     # stable (쿠키 없음)
docker exec cli sh -c 'for i in $(seq 200); do curl -s -b uid=u$i http://gw/; done' | cut -d' ' -f1 | sort | uniq -c

# 쿠키가 없으면 ${cookie_uid} 는 빈 문자열이고, 빈 문자열의 해시는 0 이라 첫 칸(10% canary)에 떨어진다. 로그인 전 손님이 모두 카나리로 간다
# 그래서 빈 값을 map 으로 먼저 걸러 stable 로 보낸다. 비율의 첫 칸을 stable 90% 로 바꿔 순서를 뒤집는 것도 한 방법이다''',
    3: '''# 주문은 원래대로 prod 가 답하고, 같은 요청을 /_shadow 로 한 번 더 보낸다.
# /_shadow 는 안에서만 쓰는 주소(internal)이고, 원래 경로($request_uri)를 붙여 shadow 로 넘긴다
```edit /srv/gw/conf.d/default.conf
     }
+    location /orders/ {
+        mirror /_shadow;
+        proxy_pass http://prod;
+    }
+    location = /_shadow {
+        internal;
+        proxy_set_header X-Shadow 1;
+        proxy_pass http://shadow$request_uri;
+    }
 }
```

docker exec gw nginx -t && docker exec gw nginx -s reload
sleep 1; docker exec cli curl -s -d item=7 http://gw/orders/1001; sleep 0.5; tail -1 /srv/shadow/req.log   # POST /orders/1001 x-shadow=1 body=item=7

# mirror 하위 요청의 URI 는 /_shadow 다. proxy_pass http://shadow; 로 두면 shadow 는 /_shadow 만 받는다. $request_uri 로 원래 경로·쿼리를 붙인다
# 본문은 mirror_request_body(기본 on)로 함께 간다. 그림자 서버가 느리면 같은 연결의 다음 요청이 늦어질 수 있으니 그림자 쪽 시간 제한을 짧게 둔다''',
    4: '''# /admin/ 요청마다 /_auth 에 먼저 물어 200 일 때만 들인다. 확인 서버가 준 이름을 꺼내 X-User 로 덮는다.
# /_auth 는 본문 없이 확인 서버에 묻는다
```edit /srv/gw/conf.d/default.conf
     location /admin/ {
+        auth_request /_auth;
+        auth_request_set $auth_user $upstream_http_x_user;
+        proxy_set_header X-User $auth_user;
         proxy_pass http://admin;
     }
+    location = /_auth {
+        internal;
+        proxy_pass http://auth/check;
+        proxy_pass_request_body off;
+        proxy_set_header Content-Length "";
+    }
 }
```

docker exec gw nginx -t && docker exec gw nginx -s reload
sleep 1; docker exec cli curl -s -o /dev/null -w '%{http_code}\\n' http://gw/admin/users                    # 401
docker exec cli curl -s -H "Authorization: Bearer $(head -1 /srv/lab/tokens.txt | cut -d' ' -f2)" -H 'X-User: root' http://gw/admin/users   # user=alice

# proxy_set_header X-User 로 덮어써야 손님이 꾸민 X-User 가 사라진다(덮지 않으면 원래 요청 헤더가 그대로 간다)
# 인증 하위 요청은 원래 요청의 헤더(Authorization)를 함께 가져간다. 본문은 필요 없으니 proxy_pass_request_body off 와 빈 Content-Length 로 뺀다''',
    5: '''# 뒤 서버가 압축하지 않은 글자로 답하게 하고, 내부 주소를 바깥 주소로 모두(once off) 바꾼다. 자바스크립트도 바꾸게 더한다
```edit /srv/gw/conf.d/default.conf
         proxy_pass http://legacy;
+        proxy_set_header Accept-Encoding "";
+        sub_filter 'http://legacy.internal:8080' 'https://shop.example.com';
+        sub_filter_once off;
+        sub_filter_types application/javascript;
     }
```

docker exec gw nginx -t && docker exec gw nginx -s reload
sleep 1; docker exec cli curl -s --compressed -H 'Accept-Encoding: gzip' http://gw/index.html | grep -c legacy.internal    # 0
docker exec cli curl -s http://gw/static/app.js

# 손님의 Accept-Encoding: gzip 이 뒤 서버로 넘어가 gzip 응답이 오면 sub_filter 는 바꾸지 못한다. 뒤로는 압축하지 말라고(빈 값) 보낸다
# sub_filter_once 기본 on 은 응답마다 첫 하나만 바꾼다. text/html 밖(자바스크립트)은 sub_filter_types 에 더한다''',
    6: '''# JSON 도 압축하고, 앞단을 거친 요청에도 압축한다. 1024 바이트보다 작으면 하지 않는다
```edit /srv/gw/conf.d/default.conf
     gzip on;
+    gzip_types application/json;
+    gzip_proxied any;
+    gzip_min_length 1024;
+    gzip_vary on;
     location / {
```

docker exec gw nginx -t && docker exec gw nginx -s reload
sleep 1; docker exec cli curl -s -o /dev/null -D - -H 'Accept-Encoding: gzip' -H 'Via: 1.1 front-lb' http://gw/data/big.json | grep -i -e content-encoding -e vary
docker exec cli curl -s -o /dev/null -D - -H 'Accept-Encoding: gzip' http://gw/data/small.json | grep -ic content-encoding   # 0

# gzip_proxied 기본 off 는 Via 가 붙은(프록시를 거친) 요청에는 압축하지 않는다. 앞단 로드밸런서 뒤에 있으면 모든 요청이 여기에 걸린다
# gzip_types 에 text/html 은 늘 들어 있고 JSON 은 직접 더해야 한다. gzip_min_length 는 응답의 Content-Length 를 보고 정한다'''
})

if __name__ == '__main__':
    preview(b)
