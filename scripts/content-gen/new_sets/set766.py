import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 766 Nginx 리버스 프록시 실습: 연결·접두사·헤더·이중화·413·502/504·설정 검사·SPA 서빙
# 단원 13(로드밸런서)의 Nginx 보강. 샌드박스 docker(dind), 이미지는 nginx:alpine 과 alpine:3.19 만 쓴다.
# 배경: docs/research/content_gap_2026-11-19/gap_middleware.md 의 N1(Nginx 리버스 프록시 기본), N3(Nginx 문제 해결) 두 빈틈을 한 세트로 먼저 메운다. 리눅스 샌드박스에는 nginx 가 없어 dind 안에서 컨테이너로 돌린다.
#
# 비교한 세트와 이 세트가 새로운 이유
# - 51·63·72·84·98(HAProxy): 같은 개념(분산, 헬스체크, 503, soft reload)이지만 도구가 다르다. Nginx 문법(server/location/proxy_pass/upstream)을 다루는 문제는 미들웨어 전체에 없다(검색 0건).
# - 98 의 "502, 503, 504 구분하기"(퀴즈): 개념 문제. 여기 6번은 error_log 에서 연결 거부(502)와 응답 지연(504)을 직접 읽고 둘 다 고친다. 이 세트의 퀴즈는 502/504 를 묻지 않는다.
# - 530·748·531·533(도커): nginx:alpine 은 "접속당하는 웹 서버"로만 쓰고 nginx 설정은 건드리지 않는다. 여기서는 nginx 설정이 학습 대상이다.
# - 70·92(Istio Gateway/VirtualService): 경로 분기를 YAML 로 읽는 문제. proxy_pass 의 URI 처리(접두사 제거)와는 다르다.
# - 퀴즈: 위 세트들에 location 매칭 우선순위와 "reload 가 실패하면 어떻게 되는가" 문제는 없다.
#
# 공통 환경: 네트워크 lab 에 게이트웨이 gw(설정은 호스트 /srv/gw/conf.d 를 마운트), 백엔드 app1·app2(요청 정보를 한 줄로 돌려주는 nginx), 점검용 cli(curl) 가 있다.

LIB = r'''
be() { mkdir -p /srv/be/$1; printf 'server {\n    listen 80;\n    client_max_body_size 50m;\n    default_type text/plain;\n    location / { return 200 "tok=%s name=%s host=$http_host xff=$http_x_forwarded_for len=$content_length uri=$request_uri\\n"; }\n}\n' "$2" "$1" > /srv/be/$1/default.conf; docker run -d --name $1 --network lab -v /srv/be/$1:/etc/nginx/conf.d nginx:alpine sh -c 'nginx; exec sleep 7200' >/dev/null; }
startgw() { docker run -d --name gw --network lab -v /srv/gw/conf.d:/etc/nginx/conf.d $GWX nginx:alpine >/dev/null; docker run -d --name cli --network lab --entrypoint sleep nginx:alpine 7200 >/dev/null; for i in $(seq 40); do docker exec cli curl -s -o /dev/null http://gw/ && break; sleep 0.5; done; docker inspect -f '{{.State.StartedAt}}' gw > /var/lib/gwstate; }
'''

INIT = ("docker rm -f $(docker ps -aq) >/dev/null 2>&1; docker network rm lab >/dev/null 2>&1; rm -rf /srv/gw /srv/be /srv/web /srv/slow.sh /var/lib/gwstate /tmp/q*; "
        "for i in nginx:alpine alpine:3.19; do docker image inspect $i >/dev/null 2>&1 || docker pull -q $i >/dev/null 2>&1; done; "
        "docker network create lab >/dev/null; mkdir -p /srv/gw/conf.d; GWX=''; " + LIB)

# 점검용 함수: Q = cli 컨테이너에서 curl, setok = 백엔드 응답의 토큰을 새 값으로 바꾸고 반영될 때까지 기다린다
CK = r'''Q() { docker exec cli curl -s --max-time 8 "$@"; }; setok() { t=$(date +%s%N); sed -i "s/tok=[^ ]*/tok=$t/" /srv/be/$1/default.conf; docker exec $1 nginx -s reload >/dev/null 2>&1; for i in 1 2 3 4 5 6 7 8 9 10; do docker exec cli curl -s --max-time 3 http://$1/ | grep -q "tok=$t " && return 0; sleep 0.5; done; return 1; }; '''
RUNNING = '[ "$(docker inspect -f \'{{.State.Running}}\' gw 2>/dev/null)" = true ]'
NGT = 'docker exec gw nginx -t >/dev/null 2>&1'
STAY = RUNNING + ' && [ "$(docker inspect -f \'{{.State.StartedAt}}\' gw)" = "$(cat /var/lib/gwstate 2>/dev/null)" ]'
APPLY = "docker exec gw nginx -t && docker exec gw nginx -s reload"

b = SetBuilder(766, 'Nginx 리버스 프록시 실습: 연결·접두사·헤더·이중화·413·502/504',
               'HAProxy 와 함께 가장 흔한 웹 프록시인 Nginx 를 직접 만져 봅니다. 백엔드로 연결하기, 경로 접두사 떼고 전달하기, 원래 Host 와 클라이언트 주소 넘기기, 서버 두 대 이중화, 413 업로드 제한, 502 와 504 를 로그로 구분해 고치기, 설정 오류를 하나씩 찾아 끊김 없이 반영하기, 정적 파일과 SPA 서빙까지 도커 컨테이너 안의 nginx 로 실습합니다.',
               'docker', '로드밸런서', 142, 90, '🌐',
               [{"title": "Nginx proxy_pass (ngx_http_proxy_module)", "url": "https://nginx.org/en/docs/http/ngx_http_proxy_module.html"}, {"title": "Nginx upstream", "url": "https://nginx.org/en/docs/http/ngx_http_upstream_module.html"}, {"title": "Nginx 설정 시작 가이드", "url": "https://nginx.org/en/docs/beginners_guide.html"}], 766)

b.use_case = 'Nginx 뒤 서비스가 502·504·413 을 내거나 새로고침에 404 가 날 때, 로그로 원인을 가리고 설정을 고쳐 끊김 없이 반영할 수 있어요.'

# 1 ------------------------------------------------------------
b.nt('게이트웨이 첫 화면을 백엔드로 연결하기',
     '네트워크 `lab` 에 게이트웨이 `gw`(nginx)와 백엔드 `app1`(요청 정보를 한 줄로 돌려주는 nginx), 그리고 점검용 `cli`(curl 이 있는 컨테이너)가 떠 있습니다. 지금 `http://gw/` 는 nginx 기본 환영 페이지를 보여 줍니다.\n\n`gw` 의 설정은 호스트의 `/srv/gw/conf.d/default.conf` 파일입니다(컨테이너 안 `/etc/nginx/conf.d` 에 마운트돼 있습니다). 이 파일을 고쳐서 `http://gw/` 로 오는 요청이 **`app1` 의 응답**을 그대로 돌려받게 하세요. 반영은 `gw` 컨테이너를 지우거나 다시 만들지 말고 설정 문법을 검사한 뒤 다시 읽히는 방식으로 합니다.\n\n확인은 `docker exec cli curl http://gw/` 로 할 수 있습니다.',
     '`location /` 블록 안에서 요청을 다른 서버로 넘기는 지시어를 찾아 보세요. 주소에는 컨테이너 이름을 쓸 수 있습니다. 문법 검사와 설정 다시 읽기는 `docker exec gw nginx -h` 에 나온 옵션으로 합니다.',
     "cat > /srv/gw/conf.d/default.conf <<'EOF'\nserver {\n    listen 80;\n    location / {\n        proxy_pass http://app1;\n    }\n}\nEOF\ndocker exec gw nginx -t\ndocker exec gw nginx -s reload\ndocker exec cli curl -s http://gw/\n\n# proxy_pass 는 요청을 뒤쪽 서버로 넘기고 응답을 되돌려 준다. nginx -t 로 문법을 검사한 뒤 nginx -s reload 로 무중단 반영한다",
     INIT + "be app1 tok0; cat > /srv/gw/conf.d/default.conf <<'EOF'\nserver {\n    listen 80;\n    location / {\n        root /usr/share/nginx/html;\n        index index.html;\n    }\n}\nEOF\nstartgw; true",
     [chk('설정 문법이 올바르고 gw 가 그대로 실행 중이다', NGT + ' && ' + STAY),
      chk('http://gw/ 가 app1 의 최신 응답을 그대로 돌려준다', CK + 'setok app1 && Q http://gw/ | grep -q "tok=$t name=app1 "'),
      chk('응답이 한 번 더 바뀌어도 따라간다', CK + 'setok app1 && Q http://gw/ | grep -q "tok=$t name=app1 "')])

# 2 ------------------------------------------------------------
b.nt('/api/ 접두사를 떼고 백엔드에 전달하기',
     '`gw` 가 `/api/` 로 시작하는 요청을 `app1` 으로 보내도록 이미 설정돼 있습니다. 그런데 백엔드는 경로 `/api/...` 를 모르고 `/...` 만 압니다. 지금은 백엔드가 받는 `uri=` 값에 `/api/` 가 그대로 붙어 옵니다.\n\n`http://gw/api/orders/10?page=2` 로 요청하면 백엔드가 `/orders/10?page=2` 를 받도록, 즉 **`/api` 접두사만 떼고 나머지 경로와 쿼리는 그대로** 전달되게 `/srv/gw/conf.d/default.conf` 를 고치세요. `/api/` 가 아닌 경로(`http://gw/`)는 지금처럼 nginx 기본 페이지가 나와야 합니다.\n\n확인은 `docker exec cli curl "http://gw/api/orders/10?page=2"` 의 `uri=` 부분을 보면 됩니다.',
     '`proxy_pass` 의 주소 끝에 경로(슬래시 하나도 포함)가 있느냐 없느냐에 따라 nginx 가 요청 경로를 바꾸는 방식이 달라집니다. 같은 효과를 `rewrite` 로 내는 방법도 있습니다.',
     "sed -i 's#proxy_pass http://app1;#proxy_pass http://app1/;#' /srv/gw/conf.d/default.conf\ndocker exec gw nginx -t && docker exec gw nginx -s reload\nsleep 1\ndocker exec cli curl -s \"http://gw/api/orders/10?page=2\"\n\n# location 이 /api/ 인데 proxy_pass 에 경로(여기서는 /)가 있으면 일치한 부분(/api/)이 그 경로로 바뀐다. 경로가 없으면 원래 요청 경로가 그대로 간다",
     INIT + "be app1 tok0; cat > /srv/gw/conf.d/default.conf <<'EOF'\nserver {\n    listen 80;\n    location / {\n        root /usr/share/nginx/html;\n        index index.html;\n    }\n    location /api/ {\n        proxy_pass http://app1;\n    }\n}\nEOF\nstartgw; true",
     [chk('설정 문법이 올바르고 gw 가 그대로 실행 중이다', NGT + ' && ' + STAY),
      chk('/api/ 뒤의 경로와 쿼리가 그대로 백엔드에 간다', CK + 'r=s$(date +%s%N); out=$(Q "http://gw/api/$r/list?x=1&y=2"); echo "$out" | grep -q "name=app1 " && [ "$(echo "$out" | sed "s/.* uri=//")" = "/$r/list?x=1&y=2" ]'),
      chk('/api/ 만 요청하면 백엔드는 루트 경로를 받는다', CK + 'out=$(Q http://gw/api/); echo "$out" | grep -q "name=app1 " && [ "$(echo "$out" | sed "s/.* uri=//")" = "/" ]'),
      chk('/api/ 가 아닌 경로는 기본 페이지가 나온다', CK + 'Q http://gw/ | grep -q "Welcome to nginx"')])

# 3 ------------------------------------------------------------
b.nt('백엔드가 원래 Host 와 클라이언트 주소를 알게 하기',
     '`gw` 는 모든 요청을 `app1` 으로 프록시하고 있습니다. 백엔드의 응답에는 자기가 받은 `host=` 와 `xff=`(X-Forwarded-For) 값이 그대로 나옵니다. 지금은 `host=app1`(프록시가 쓴 주소)이고 `xff=` 는 비어 있습니다.\n\n백엔드가 다음을 알 수 있게 `/srv/gw/conf.d/default.conf` 를 고치세요.\n- 클라이언트가 요청한 **원래 Host** (예: `shop.example.com`)\n- 클라이언트 주소. 클라이언트가 이미 `X-Forwarded-For` 를 보내 왔다면 그 값을 지우지 말고 **뒤에 이어 붙이고**, 없으면 클라이언트 주소만 넣습니다.\n\n확인은 `docker exec cli curl -H "Host: shop.example.com" -H "X-Forwarded-For: 198.51.100.7" http://gw/` 로 합니다.',
     '`proxy_set_header 헤더이름 값;` 으로 백엔드에 보내는 헤더를 정합니다. 값에는 nginx 변수를 쓸 수 있고, 변수 이름 중에 요청 헤더의 Host 와 "기존 X-Forwarded-For 뒤에 클라이언트 주소를 붙인 값"을 나타내는 것이 있습니다. nginx 문서의 변수 목록(ngx_http_core_module, ngx_http_proxy_module)을 보세요.',
     "cat > /srv/gw/conf.d/default.conf <<'EOF'\nserver {\n    listen 80;\n    location / {\n        proxy_pass http://app1;\n        proxy_set_header Host $host;\n        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;\n    }\n}\nEOF\ndocker exec gw nginx -t && docker exec gw nginx -s reload\nsleep 1\ndocker exec cli curl -s -H \"Host: shop.example.com\" -H \"X-Forwarded-For: 198.51.100.7\" http://gw/\n\n# 기본값은 Host 를 proxy_pass 의 주소(app1)로 바꾸고 X-Forwarded-For 는 만들지 않는다. $proxy_add_x_forwarded_for 는 들어온 값 뒤에 클라이언트 주소를 붙인다",
     INIT + "be app1 tok0; cat > /srv/gw/conf.d/default.conf <<'EOF'\nserver {\n    listen 80;\n    location / {\n        proxy_pass http://app1;\n    }\n}\nEOF\nstartgw; true",
     [chk('설정 문법이 올바르고 gw 가 그대로 실행 중이다', NGT + ' && ' + STAY),
      chk('백엔드가 클라이언트가 요청한 원래 Host 를 받는다', CK + 'r=$(date +%s%N); Q -H "Host: shop-$r.example.com" http://gw/ | grep -q " host=shop-$r.example.com "'),
      chk('들어온 X-Forwarded-For 뒤에 클라이언트 주소가 이어 붙는다', CK + 'me=$(docker exec cli hostname -i | tr -d " \\r\\n"); n=$(( $(date +%s) % 200 + 1 )); out=$(Q -H "X-Forwarded-For: 198.51.100.$n" http://gw/); [ -n "$me" ] && [ "$(echo "$out" | sed "s/.* xff=//; s/ len=.*//")" = "198.51.100.$n, $me" ]'),
      chk('X-Forwarded-For 가 없던 요청에는 클라이언트 주소만 들어간다', CK + 'me=$(docker exec cli hostname -i | tr -d " \\r\\n"); out=$(Q http://gw/); [ -n "$me" ] && [ "$(echo "$out" | sed "s/.* xff=//; s/ len=.*//")" = "$me" ]')])

# 4 ------------------------------------------------------------
b.nt('백엔드 두 대로 나누고 한 대가 죽어도 응답하게 하기',
     '`gw` 가 `app1` 한 대에만 요청을 보내고 있습니다. `app2` 도 떠 있습니다. 두 대가 평소에는 **번갈아** 요청을 받고, 한 대가 꺼져 연결이 거부돼도 사용자는 **계속 정상 응답**(200)을 받도록 `/srv/gw/conf.d/default.conf` 를 고치고 반영하세요. 한 대를 평소에 놀리는 예비 서버 방식은 쓰지 않습니다.\n\n(채점은 `app1` 안의 nginx 를 잠깐 꺼서 확인하고 다시 켭니다. `app1`, `app2`, `cli` 는 지우지 마세요.)',
     '서버 여러 대를 묶는 `upstream` 블록을 만들고 그 이름을 `proxy_pass` 에 쓰면 됩니다. 연결이 거부되면 다음 서버로 넘기는 동작이 기본값으로 있는지, 설정을 건드려야 하는지는 직접 확인해 보세요.',
     "cat > /srv/gw/conf.d/default.conf <<'EOF'\nupstream pool {\n    server app1;\n    server app2;\n}\nserver {\n    listen 80;\n    location / {\n        proxy_pass http://pool;\n    }\n}\nEOF\ndocker exec gw nginx -t && docker exec gw nginx -s reload\nsleep 1\ndocker exec cli sh -c 'for i in 1 2 3 4; do curl -s http://gw/; done'\n\n# upstream 에 server 를 둘 이상 적으면 기본은 라운드 로빈이다. 연결 거부·타임아웃 같은 오류가 나면 기본 설정(proxy_next_upstream error timeout)으로 다음 서버에 다시 시도한다",
     INIT + "be app1 tok0; be app2 tok0; cat > /srv/gw/conf.d/default.conf <<'EOF'\nserver {\n    listen 80;\n    location / {\n        proxy_pass http://app1;\n    }\n}\nEOF\nstartgw; true",
     [chk('설정 문법이 올바르고 gw 가 그대로 실행 중이다', NGT + ' && ' + STAY),
      chk('평소에는 app1 과 app2 가 모두 요청을 받는다', CK + 'out=$(docker exec cli sh -c \'for i in $(seq 30); do curl -s --max-time 5 http://gw/; done\'); echo "$out" | grep -q "name=app1 " && echo "$out" | grep -q "name=app2 "'),
      chk('app1 이 꺼져도 요청이 모두 200 으로 응답된다', CK + 'docker exec app1 nginx -s stop >/dev/null 2>&1; sleep 1; out=$(docker exec cli sh -c \'for i in $(seq 20); do curl -s --max-time 5 -o /dev/null -w "%{http_code} " http://gw/; done\'); docker exec app1 nginx >/dev/null 2>&1; sleep 1; [ "$out" = "$(for i in $(seq 20); do printf "200 "; done)" ]'),
      chk('app1 이 꺼진 동안 응답은 app2 가 한다', CK + 'docker exec app1 nginx -s stop >/dev/null 2>&1; sleep 1; out=$(docker exec cli sh -c \'for i in $(seq 10); do curl -s --max-time 5 http://gw/; done\'); docker exec app1 nginx >/dev/null 2>&1; sleep 1; [ "$(echo "$out" | grep -c "name=app2 ")" = 10 ]')])

# 5 ------------------------------------------------------------
b.nt('업로드가 413 으로 막힐 때 한도 조정하기',
     '사진 업로드 API 가 `gw` 를 거쳐 `app1` 로 갑니다. 그런데 5~6MB 짜리 사진을 올리면 `413 Request Entity Too Large` 가 나옵니다. 백엔드에는 요청이 도착하지도 않습니다.\n\n`/srv/gw/conf.d/default.conf` 를 고쳐 **6MB 짜리 업로드는 통과**시키고, **10MB 를 넘는 요청은 계속 413 으로 막으세요.** (무제한으로 푸는 것은 안 됩니다.) 반영 후 크기를 바꿔 직접 올려 보세요.\n\n확인 예: `docker exec cli sh -c \'head -c 6000000 /dev/zero > /tmp/p.bin; curl -s -o /dev/null -w "%{http_code}\\n" --data-binary @/tmp/p.bin http://gw/upload\'`',
     '`docker logs gw` 의 error 로그에 어떤 값 때문에 거절했는지 한 줄이 남습니다. nginx 에는 클라이언트 요청 본문 크기를 정하는 지시어가 있고, 기본값은 1MB 입니다. 쓸 수 있는 위치(http, server, location)는 문서의 Context 줄에 나옵니다.',
     "sed -i 's#location / {#location / {\\n        client_max_body_size 8m;#' /srv/gw/conf.d/default.conf\ndocker exec gw nginx -t && docker exec gw nginx -s reload\nsleep 1\ndocker exec cli sh -c 'head -c 6000000 /dev/zero > /tmp/p.bin; curl -s -o /dev/null -w \"%{http_code}\\n\" --data-binary @/tmp/p.bin http://gw/upload'\n\n# client_max_body_size 는 Content-Length 가 한도를 넘으면 본문을 읽지 않고 413 을 돌려준다. 기본값은 1m, 0 은 검사 안 함(무제한)이라 쓰지 않는다",
     INIT + "be app1 tok0; cat > /srv/gw/conf.d/default.conf <<'EOF'\nserver {\n    listen 80;\n    location / {\n        proxy_pass http://app1;\n    }\n}\nEOF\nstartgw; true",
     [chk('설정 문법이 올바르고 gw 가 그대로 실행 중이다', NGT + ' && ' + STAY),
      chk('5MB 대 요청이 백엔드까지 전달되어 200 으로 응답된다', CK + 's=$(date +%s); ok=$((5000000 + s % 900000)); docker exec cli sh -c "head -c $ok /dev/zero > /tmp/q_ok.bin"; out=$(docker exec cli curl -s --max-time 10 -w " code=%{http_code}" --data-binary @/tmp/q_ok.bin -H "Content-Type: application/octet-stream" http://gw/upload); docker exec cli rm -f /tmp/q_ok.bin; echo "$out" | grep -q " len=$ok " && echo "$out" | grep -q "code=200$"'),
      chk('10MB 를 넘는 요청은 413 으로 거절된다', CK + 's=$(date +%s); bad=$((10600000 + s % 900000)); docker exec cli sh -c "head -c $bad /dev/zero > /tmp/q_bad.bin"; code=$(docker exec cli curl -s --max-time 10 -o /dev/null -w "%{http_code}" --data-binary @/tmp/q_bad.bin -H "Content-Type: application/octet-stream" http://gw/upload); docker exec cli rm -f /tmp/q_bad.bin; [ "$code" = 413 ]')])

# 6 ------------------------------------------------------------
SLOW = ("cat > /srv/slow.sh <<'EOF'\nwhile read -r l; do [ \"${#l}\" -le 1 ] && break; done\nsleep 4\nb=\"name=slow tok=$(cat /tok)\"\nprintf 'HTTP/1.0 200 OK\\r\\nContent-Type: text/plain\\r\\nContent-Length: %s\\r\\nConnection: close\\r\\n\\r\\n%s' \"${#b}\" \"$b\"\nEOF\n"
        "echo init > /srv/slow.tok; docker run -d --name slow --network lab -v /srv/slow.sh:/h.sh:ro -v /srv/slow.tok:/tok:ro alpine:3.19 nc -ll -p 8080 -e sh /h.sh >/dev/null\n")
b.nt('두 경로에서 502 와 504 가 나는 이유를 로그로 찾아 고치기',
     '`gw` 뒤에 주문 서비스(`/orders/` → `app1`)와 리포트 서비스(`/reports/` → `slow`)가 있습니다. 둘 다 백엔드 컨테이너는 정상으로 떠 있는데 사용자에게는 오류가 나갑니다. `http://gw/orders/1` 과 `http://gw/reports/1` 에서 서로 **다른 종류의 오류 코드**가 나옵니다. (`slow` 는 요청마다 응답까지 약 4초가 걸리는 서비스이고, 4초 걸리는 것은 정상입니다.)\n\n`docker logs gw` 의 error 로그를 읽어 각각의 원인을 찾고, `/srv/gw/conf.d/default.conf` 를 고쳐 **두 경로 모두 백엔드의 실제 응답**이 나오게 하세요. 컨테이너를 다시 만들거나 백엔드를 바꾸지 말고 `gw` 설정만 고칩니다.',
     'error 로그의 한 줄 끝에 `while connecting to upstream` 인지 `while reading response header from upstream` 인지가 적혀 있습니다. 앞은 연결 단계의 문제, 뒤는 연결은 됐지만 응답을 기다리다 포기한 경우입니다. 백엔드 컨테이너가 실제로 듣는 포트는 `docker ps` 나 `docker exec` 로 확인하세요.',
     "docker logs gw 2>&1 | grep error\n# connect() failed (111: Connection refused) ... upstream: \"http://172.x.x.x:8081/1\"   -> 주문: 포트 오류\n# upstream timed out (110: Operation timed out) while reading response header from upstream  -> 리포트: 읽기 대기 시간 부족\nsed -i 's#http://app1:8081/#http://app1:80/#; s#proxy_read_timeout 1s#proxy_read_timeout 10s#' /srv/gw/conf.d/default.conf\ndocker exec gw nginx -t && docker exec gw nginx -s reload\nsleep 1\ndocker exec cli curl -s http://gw/orders/1\ndocker exec cli curl -s http://gw/reports/1\n\n# 502 Bad Gateway: 백엔드에 연결하지 못했다(거부). 504 Gateway Timeout: 연결은 됐지만 proxy_read_timeout(기본 60초) 안에 응답이 오지 않았다",
     INIT + "be app1 tok0; " + SLOW + "cat > /srv/gw/conf.d/default.conf <<'EOF'\nserver {\n    listen 80;\n    location = / {\n        return 204;\n    }\n    location /orders/ {\n        proxy_pass http://app1:8081/;\n    }\n    location /reports/ {\n        proxy_pass http://slow:8080/;\n        proxy_read_timeout 1s;\n    }\n}\nEOF\nstartgw; true",
     [chk('설정 문법이 올바르고 gw 가 그대로 실행 중이다', NGT + ' && ' + STAY),
      chk('/orders/ 요청이 app1 의 응답으로 돌아온다', CK + 'setok app1 && r=s$(date +%s); out=$(Q http://gw/orders/$r); echo "$out" | grep -q "tok=$t name=app1 " && [ "$(echo "$out" | sed "s/.* uri=//")" = "/$r" ]'),
      chk('/reports/ 요청이 slow 의 응답으로 돌아온다', 't=$(date +%s%N); echo "$t" > /srv/slow.tok; for i in 1 2; do out=$(docker exec cli curl -s --max-time 10 http://gw/reports/1); echo "$out" | grep -q "name=slow tok=$t$" && exit 0; sleep 1; done; exit 1'),
      chk('gw 가 지워지거나 다시 만들어지지 않았다', STAY + ' && [ -n "$(docker ps -q --filter name=^slow$)" ] && [ -n "$(docker ps -q --filter name=^app1$)" ]')])

# 7 ------------------------------------------------------------
b.nt('새 사이트 설정에 오류가 있을 때 하나씩 찾아 끊김 없이 반영하기',
     '운영 중인 `gw` 에 새 사이트 `blog.example.com` 설정 파일 `/srv/gw/conf.d/blog.conf` 가 올라왔습니다(백엔드는 컨테이너 `blog`). 그런데 이 파일에 **오류가 여러 개** 있다는 소문이 있습니다. `gw` 는 아직 이 파일을 읽지 않았고, 기존 사이트(`app.conf`, 호스트 이름 없이 오는 요청은 `app1`)는 지금 정상 서비스 중입니다.\n\n`gw` 를 **지우거나 다시 시작하지 말고**(서비스가 끊기면 안 됩니다), 설정 파일을 고쳐서 `Host: blog.example.com` 요청이 `blog` 의 응답을 받게 하세요. 기존 사이트는 계속 `app1` 응답을 줘야 합니다.\n\n확인은 `docker exec cli curl -H "Host: blog.example.com" http://gw/` 로 합니다.',
     '반영하기 전에 `docker exec gw nginx -t` 로 검사하면 오류 위치(파일과 줄)가 나옵니다. 한 번에 첫 오류 하나만 알려 주니, 고치고 다시 검사하는 것을 반복해야 합니다. 각 오류 메시지가 가리키는 대상(지시어 이름, 호스트 이름)이 실제로 있는지 확인해 보세요.',
     "docker exec gw nginx -t        # 첫 오류의 파일:줄 확인 → 고치고 다시 검사, 를 반복\ncat > /srv/gw/conf.d/blog.conf <<'EOF'\nserver {\n    listen 80;\n    server_name blog.example.com;\n    location / {\n        proxy_pass http://blog;\n    }\n}\nEOF\ndocker exec gw nginx -t && docker exec gw nginx -s reload\nsleep 1\ndocker exec cli curl -s -H \"Host: blog.example.com\" http://gw/\n\n# 오류는 ; 빠짐 → 없는 지시어 proxy_passs → 없는 호스트 이름 순서로 하나씩 나온다. reload 는 새 설정을 검사해 통과해야만 적용하므로, 먼저 -t 로 확인하면 안전하다",
     INIT + "be app1 tok0; be blog tok0; cat > /srv/gw/conf.d/app.conf <<'EOF'\nserver {\n    listen 80;\n    location / {\n        proxy_pass http://app1;\n    }\n}\nEOF\nstartgw; docker inspect -f '{{.State.StartedAt}}' gw > /var/lib/gwstate; "
     "cat > /srv/gw/conf.d/blog.conf <<'EOF'\nserver {\n    listen 80;\n    server_name blog.example.com\n    location / {\n        proxy_passs http://blog-web;\n    }\n}\nEOF\ntrue",
     [chk('설정 문법이 올바르고 gw 가 그대로 실행 중이다', NGT + ' && ' + STAY),
      chk('gw 가 끊기거나 다시 시작되지 않고 계속 실행 중이다', STAY),
      chk('blog.example.com 요청이 blog 의 최신 응답을 받는다', CK + 'setok blog && Q -H "Host: blog.example.com" http://gw/ | grep -q "tok=$t name=blog "'),
      chk('호스트 이름 없이 오는 요청은 계속 app1 이 응답한다', CK + 'setok app1 && Q http://gw/ | grep -q "tok=$t name=app1 "')])

# 8 ------------------------------------------------------------
b.nt('정적 화면의 새로고침 404 고치기 (없는 경로는 index.html)',
     '`gw` 가 `/srv/web`(컨테이너 안 `/usr/share/nginx/html`)의 정적 파일로 프런트 화면(SPA)을 서빙하고, `/api/` 는 `app1` 으로 프록시합니다. 화면 안에서 이동할 때는 문제가 없는데 `http://gw/dashboard/orders` 같은 주소를 직접 열거나 새로고침하면 **404** 가 납니다(그런 파일은 없고, 화면 라우팅은 `index.html` 이 처리합니다).\n\n`/srv/gw/conf.d/default.conf` 를 고쳐 다음 세 가지를 모두 만족하게 하세요.\n- 실제 파일이 없는 일반 경로는 **200 과 함께 `index.html` 내용**을 돌려준다\n- 실제 파일이 있으면(`/assets/app.js`) 그 파일을 돌려준다\n- **`/assets/` 아래의 없는 파일은 그대로 404** 로 둔다(자바스크립트 자리에 HTML 이 내려가면 안 됩니다)\n\n`/api/` 프록시는 그대로 동작해야 합니다.',
     '`try_files` 는 나열한 순서대로 파일을 찾고 마지막 항목을 대체값으로 씁니다. `location` 블록을 경로별로 나누면 블록마다 다른 규칙을 줄 수 있습니다. 파일 이름이나 상태 코드(`=404`)도 대체값이 될 수 있습니다.',
     "cat > /srv/gw/conf.d/default.conf <<'EOF'\nserver {\n    listen 80;\n    root /usr/share/nginx/html;\n    location /api/ {\n        proxy_pass http://app1/;\n    }\n    location /assets/ {\n        try_files $uri =404;\n    }\n    location / {\n        try_files $uri $uri/ /index.html;\n    }\n}\nEOF\ndocker exec gw nginx -t && docker exec gw nginx -s reload\nsleep 1\ndocker exec cli curl -s -o /dev/null -w '%{http_code}\\n' http://gw/dashboard/orders\ndocker exec cli curl -s -o /dev/null -w '%{http_code}\\n' http://gw/assets/nope.js\n\n# try_files 의 마지막 항목은 내부 리다이렉트 대상(/index.html)이다. /assets/ 는 별도 location 에서 =404 로 끝내 HTML 이 섞여 나가지 않게 한다",
     INIT + "be app1 tok0; mkdir -p /srv/web/assets; echo '<h1>shop-ui init</h1>' > /srv/web/index.html; echo \"console.log('app-init');\" > /srv/web/assets/app.js; GWX='-v /srv/web:/usr/share/nginx/html:ro'; "
     "cat > /srv/gw/conf.d/default.conf <<'EOF'\nserver {\n    listen 80;\n    root /usr/share/nginx/html;\n    location /api/ {\n        proxy_pass http://app1/;\n    }\n    location / {\n        index index.html;\n    }\n}\nEOF\nstartgw; true",
     [chk('설정 문법이 올바르고 gw 가 그대로 실행 중이다', NGT + ' && ' + STAY),
      chk('없는 일반 경로가 200 과 index.html 내용으로 돌아온다', CK + 't=$(date +%s%N); echo "<h1>shop-ui $t</h1>" > /srv/web/index.html; r=p$t; u=http://gw/dash-$r/orders/7; [ "$(Q $u)" = "$(cat /srv/web/index.html)" ] && [ "$(Q -o /dev/null -w "%{http_code}" $u)" = 200 ]'),
      chk('실제 파일은 그대로 내려가고 /assets/ 의 없는 파일은 404 다', CK + 'r=m$(date +%s%N); [ "$(Q http://gw/assets/app.js)" = "$(cat /srv/web/assets/app.js)" ] && [ "$(Q -o /dev/null -w "%{http_code}" http://gw/assets/$r.js)" = 404 ]'),
      chk('/api/ 프록시가 계속 동작한다', CK + 'r=s$(date +%s%N); out=$(Q http://gw/api/$r); echo "$out" | grep -q "name=app1 " && [ "$(echo "$out" | sed "s/.* uri=//")" = "/$r" ]')])

# 9 (choice) ---------------------------------------------------
b.choice('설정이 틀린 채 nginx -s reload 를 했을 때',
         '운영 중인 nginx 가 요청을 처리하고 있는데, 설정 파일에 **문법 오류**를 남긴 채 `nginx -s reload` 를 실행했습니다. 직후 상태로 맞는 것은 무엇일까요?',
         'reload 가 설정을 어떻게 다루는지 생각해 보세요.',
         ['오류가 출력되고 새 설정은 적용되지 않아 이전 설정으로 서비스된다', 'nginx 가 종료되어 설정을 고칠 때까지 요청이 모두 실패한다', '오류가 난 줄 앞까지의 설정만 반영되고 나머지는 이전 값을 그대로 쓴다', '오류가 난 server 블록만 빠지고 나머지 새 설정은 그대로 적용된다'], 0,
         '오류가 있는 설정은 적용되지 않습니다. 실제로 오류 위치(파일과 줄)를 출력하고 종료 코드 1 로 끝났고, 실행 중이던 nginx 는 그대로 이전 설정으로 응답했습니다. 설정을 줄 단위나 server 블록 단위로 일부만 반영하는 동작은 없습니다. 그래도 반영 전에 `nginx -t` 로 검사하고, 반영 후에 실제 응답과 error 로그를 확인하는 습관이 필요합니다.')

# 10 (fill) ----------------------------------------------------
b.fill('정확히 이 경로만 일치시키는 location',
       '다음 설정에서 `/health` **하나만** 이 블록으로 처리하고, `/healthz` 나 `/health/db` 같은 경로는 처리하지 않게 하려 합니다. location 뒤 빈칸에 들어갈 수정자를 고르세요. (`^~` 는 접두사 일치, `~` 는 정규식 일치, `~*` 는 대소문자를 무시한 정규식 일치 수정자입니다.)',
       '접두사 일치를 쓰면 `/health` 로 시작하는 경로가 모두 걸립니다. 정확히 같은 문자열만 걸리는 수정자를 고르세요.',
       'location {0} /health {\n    return 200 "ok\\n";\n}', ['=', '^~', '~', '~*'], [0],
       '`=` 는 요청 경로가 문자열과 정확히 같을 때만 일치하고, 일치하면 다른 location 은 더 보지 않습니다. `^~` 는 접두사 일치라 `/healthz` 도 걸리고, `~` 와 `~*`(대소문자 무시)는 정규식이라 `/health` 로 시작하는 경로가 모두 걸립니다.')

# 11 (order) ---------------------------------------------------
b.order('운영 중인 nginx 설정을 안전하게 바꾸는 순서',
        '운영 중인 nginx 의 `default.conf` 에서 백엔드 주소를 바꾸려 합니다. 문제가 생기면 바로 원래대로 되돌릴 수 있어야 하고, 잘못된 설정이 한 순간도 적용돼서는 안 됩니다. 아래 단계를 알맞은 순서로 놓으세요.\n\n- 되돌릴 사본은 **고치기 전의 원본**이어야 합니다.\n- 변경 때문에 새로 생긴 오류가 로그에 남았는지는 **바꾼 설정에 실제 요청을 보낸 뒤**에 봅니다.',
        '`nginx -s reload` 는 설정을 새로 읽게 하는 명령이고, 문법 검사는 이 명령 없이도 할 수 있습니다.',
        ['실제 요청을 보내 새 백엔드의 응답이 오는지 확인한다', '`nginx -t` 로 문법 검사를 해 통과하는지 본다', '`nginx -s reload` 로 설정을 다시 읽게 한다', '`default.conf` 를 사본으로 복사해 둔다', '요청을 보낸 뒤 error 로그에 새 오류가 없는지 본다', '`default.conf` 의 백엔드 주소를 고친다'],
        [3, 5, 1, 2, 0, 4],
        '사본은 고치기 전에 떠야 원본이 되고, 고친 뒤에 `nginx -t` 로 그 설정을 검사합니다. 통과한 설정만 `reload` 로 반영하고, 반영된 설정에 실제 요청을 보내 응답을 확인한 뒤, 그 요청으로 생긴 로그까지 보고 마칩니다. 검사에 실패하면 reload 하지 않고 사본으로 되돌리거나 다시 고칩니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import plain
plain(b, {
    1: '''# 파일을 직접 내주던 자리(root)를, 요청을 app1 으로 넘기는 줄로 바꾼다
```edit /srv/gw/conf.d/default.conf
     location / {
-        root /usr/share/nginx/html;
-        index index.html;
+        proxy_pass http://app1;
     }
```

docker exec gw nginx -t
docker exec gw nginx -s reload
docker exec cli curl -s http://gw/

# proxy_pass 는 요청을 뒤쪽 서버로 넘기고 응답을 되돌려 준다. nginx -t 로 문법을 검사한 뒤 nginx -s reload 로 무중단 반영한다''',
    2: '''# 주소 끝에 / 를 붙이면 맞은 앞부분(/api/)이 / 로 바뀌어 넘어간다
```edit /srv/gw/conf.d/default.conf
     location /api/ {
-        proxy_pass http://app1;
+        proxy_pass http://app1/;
     }
```

docker exec gw nginx -t && docker exec gw nginx -s reload
sleep 1; docker exec cli curl -s "http://gw/api/orders/10?page=2"

# location 이 /api/ 인데 proxy_pass 에 경로(여기서는 /)가 있으면 일치한 부분(/api/)이 그 경로로 바뀐다. 경로가 없으면 원래 요청 경로가 그대로 간다''',
    3: '''# 넘길 때 원래 Host 를 그대로 보내고, 손님 주소를 X-Forwarded-For 에 붙인다
```edit /srv/gw/conf.d/default.conf
         proxy_pass http://app1;
+        proxy_set_header Host $host;
+        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
     }
```

docker exec gw nginx -t && docker exec gw nginx -s reload
sleep 1; docker exec cli curl -s -H "Host: shop.example.com" -H "X-Forwarded-For: 198.51.100.7" http://gw/

# 기본값은 Host 를 proxy_pass 의 주소(app1)로 바꾸고 X-Forwarded-For 는 만들지 않는다. $proxy_add_x_forwarded_for 는 들어온 값 뒤에 클라이언트 주소를 붙인다''',
    4: '''# 서버 두 대를 묶어 pool 이라는 이름을 붙인다
```edit /srv/gw/conf.d/default.conf
+upstream pool {
+    server app1;
+    server app2;
+}
 server {
```

# 요청을 그 묶음으로 넘긴다
```edit /srv/gw/conf.d/default.conf
     location / {
-        proxy_pass http://app1;
+        proxy_pass http://pool;
     }
```

docker exec gw nginx -t && docker exec gw nginx -s reload
sleep 1; docker exec cli sh -c 'for i in $(seq 12); do curl -s http://gw/; done' | sort | uniq -c    # 두 서버가 모두 보인다

# upstream 에 server 를 둘 이상 적으면 기본은 라운드 로빈이다. 연결 거부·타임아웃 같은 오류가 나면 기본 설정(proxy_next_upstream error timeout)으로 다음 서버에 다시 시도한다''',
    5: '''# 받을 수 있는 본문 크기를 1m(기본값)에서 8m 로 올린다
```edit /srv/gw/conf.d/default.conf
     location / {
+        client_max_body_size 8m;
         proxy_pass http://app1;
```

docker exec gw nginx -t && docker exec gw nginx -s reload
sleep 1; docker exec cli sh -c 'head -c 6000000 /dev/zero > /tmp/p.bin; curl -s -o /dev/null -w "%{http_code}\\n" --data-binary @/tmp/p.bin http://gw/upload'

# client_max_body_size 는 Content-Length 가 한도를 넘으면 본문을 읽지 않고 413 을 돌려준다. 기본값은 1m, 0 은 검사 안 함(무제한)이라 쓰지 않는다''',
    6: '''# 두 경로를 한 번씩 불러 오류를 내고, 로그에서 이유를 읽는다
docker exec cli curl -s -o /dev/null http://gw/orders/1; docker exec cli curl -s -o /dev/null http://gw/reports/1
docker logs gw 2>&1 | grep error
# connect() failed (111: Connection refused) ... upstream: "http://172.x.x.x:8081/1"   -> 주문: 포트 오류
# upstream timed out (110: Operation timed out) while reading response header from upstream  -> 리포트: 읽기 대기 시간 부족

# 주문: 연결을 거부당했다. app1 은 80 에서 듣는다
```edit /srv/gw/conf.d/default.conf
     location /orders/ {
-        proxy_pass http://app1:8081/;
+        proxy_pass http://app1:80/;
     }
```

# 리포트: 연결은 됐지만 1초 안에 답이 오지 않았다. 더 기다린다
```edit /srv/gw/conf.d/default.conf
         proxy_pass http://slow:8080/;
-        proxy_read_timeout 1s;
+        proxy_read_timeout 10s;
     }
```

docker exec gw nginx -t && docker exec gw nginx -s reload
sleep 1; docker exec cli curl -s http://gw/orders/1
docker exec cli curl -s http://gw/reports/1

# 502 Bad Gateway: 백엔드에 연결하지 못했다(거부). 504 Gateway Timeout: 연결은 됐지만 proxy_read_timeout(기본 60초) 안에 응답이 오지 않았다''',
    7: '''# 검사하면 첫 오류의 파일과 줄 번호가 나온다. 하나 고치고 다시 검사하기를 되풀이한다
docker exec gw nginx -t

# 1. 줄 끝에 ; 가 빠졌다
```edit /srv/gw/conf.d/blog.conf
-    server_name blog.example.com
+    server_name blog.example.com;
```

docker exec gw nginx -t

# 2. proxy_passs 라는 지시어는 없다(unknown directive)
```edit /srv/gw/conf.d/blog.conf
-        proxy_passs http://blog-web;
+        proxy_pass http://blog-web;
```

docker exec gw nginx -t

# 3. blog-web 이라는 이름의 컨테이너가 없다(host not found). docker ps 로 보면 blog 다
```edit /srv/gw/conf.d/blog.conf
-        proxy_pass http://blog-web;
+        proxy_pass http://blog;
```

docker exec gw nginx -t && docker exec gw nginx -s reload
sleep 1; docker exec cli curl -s -H "Host: blog.example.com" http://gw/

# 오류는 ; 빠짐 → 없는 지시어 proxy_passs → 없는 호스트 이름 순서로 하나씩 나온다. reload 는 새 설정을 검사해 통과해야만 적용하므로, 먼저 -t 로 확인하면 안전하다''',
    8: '''# 빌드 파일(/assets/)은 정말 없으면 404 로 답한다
# 그 밖의 주소는 파일, 폴더 순서로 찾고 둘 다 없으면 index.html 을 준다
```edit /srv/gw/conf.d/default.conf
     }
+    location /assets/ {
+        try_files $uri =404;
+    }
     location / {
-        index index.html;
+        try_files $uri $uri/ /index.html;
     }
```

docker exec gw nginx -t && docker exec gw nginx -s reload
sleep 1; docker exec cli curl -s -o /dev/null -w '%{http_code}\\n' http://gw/dashboard/orders
docker exec cli curl -s -o /dev/null -w '%{http_code}\\n' http://gw/assets/nope.js

# try_files 의 마지막 항목은 내부 리다이렉트 대상(/index.html)이다. /assets/ 는 별도 location 에서 =404 로 끝내 HTML 이 섞여 나가지 않게 한다'''
})

if __name__ == '__main__':
    preview(b)
