import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1485: 로드밸런서 단원 142(Nginx 와 서비스 메시) 실습 — 1461(Nginx 운영·장애 손연습) 뒤에 둔다. 실습 6개 + 객관식 1 + 빈칸 1.
# 근거: 단원 142 의 Nginx 손연습은 766(프록시 한 대)·1460(upstream 기초)·1461(요청 제한·캐시·WebSocket 등)이고, upstream 의 "실패를 어떻게 세고 언제 다시 보내는가"
#   (수동 장애 판정, 재시도의 부작용과 상한, 연결 재사용과 해시의 세부)는 1460 이 기본형 하나씩만 다룬다(2026-12-18 조정자 배정).
# 샌드박스 docker(dind): 게이트웨이 gw 는 nginx:1.26-alpine(문제마다 nginx.conf 를 써서 마운트, 6번만 worker 4개), 백엔드는 nginx:alpine(응답에 이름·연결 번호·연결 안 요청 수)과
#   nginx:alpine 의 busybox nc 로 만든 서버(받은 요청 줄을 /tmp/req.log 에 먼저 적고, SLOW 패턴에 맞는 경로는 3초 늦게 답한다). 이미지 둘 다 quest-images.txt 에 있다.
#   네트워크 10.89.0.0/24 고정. reload 직후 라운드 로빈의 첫 서버가 app1 인 것을 1·2번 채점이 쓴다(worker 1개에서 직접 확인).
# 비교한 세트: 766(proxy_pass·접두사·두 대 라운드 로빈과 연결 거부 재시도·502/504), 1460(weight·backup·least_conn·ip_hash·max_fails=0 을 1/30s 로·http_503 넘기기와 upstream 로그·
#   keepalive 에 HTTP/1.1·Connection "" 빠뜨림·hash consistent 빈칸), 1461(limit_req·limit_conn·proxy_cache·WebSocket·큰 헤더·real_ip), 1473(이름 풀기 502·정규식 location·
#   proxy_pass 슬래시·worker_connections·499/504), 63:13·14(HAProxy retry·redispatch 퀴즈), 788(앱 쪽 재시도·회로 차단).
# 새 각도: non_idempotent 때문에 시간 초과한 POST 가 다른 서버로 한 번 더 가는 이중 결제, proxy_next_upstream_tries 로 재시도가 과부하를 키우는 것 막기,
#   keepalive 를 least_conn 보다 먼저 적어 연결 재사용이 조용히 꺼지는 순서 함정(1460 은 HTTP 버전·Connection 머리), hash $request_uri 가 쿼리 문자열 때문에 캐시를 흩뜨림($uri),
#   hash 무리에는 backup 을 못 쓰니 error_page 로 예비 무리에 넘기기, zone 이 없어 worker 마다 실패를 따로 세는 수동 장애 판정.
#   퀴즈: 서버가 하나뿐인 upstream 의 max_fails, hash 무리에서 서버를 잠깐 뺄 때 down.

LIB = r'''
be() { mkdir -p /srv/be/$1; printf 'server {\n    listen 80;\n    default_type text/plain;\n    location / { return 200 "name=%s conn=$connection creq=$connection_requests uri=$request_uri\\n"; }\n}\n' "$1" > /srv/be/$1/default.conf; docker run -d --name $1 --network lab -v /srv/be/$1:/etc/nginx/conf.d nginx:alpine sh -c 'nginx; exec sleep 7200' >/dev/null; }
nb() { docker run -d --name $1 --network lab -e N=$1 -e "SLOW=$2" -v /srv/h.sh:/h.sh:ro nginx:alpine nc -ll -p 80 -e sh /h.sh >/dev/null; }
startgw() { docker run -d --name gw --network lab -v /srv/gw/nginx.conf:/etc/nginx/nginx.conf:ro -v /srv/gw/conf.d:/etc/nginx/conf.d nginx:1.26-alpine >/dev/null; docker run -d --name cli --network lab --entrypoint sleep nginx:alpine 7200 >/dev/null; for i in $(seq 40); do docker exec cli curl -s -o /dev/null --max-time 5 http://gw/ && break; sleep 0.5; done; docker inspect -f '{{.State.StartedAt}}' gw > /var/lib/gwstate; }
'''

# busybox nc 로 만든 백엔드: 요청 줄을 먼저 기록하고(채점이 "몇 번 왔나"를 센다), SLOW 패턴에 맞는 경로는 3초 늦게 답한다
H_SH = r'''read -r m p v
cl=0
while read -r l; do [ "${#l}" -le 1 ] && break; case "$l" in [Cc]ontent-[Ll]ength:*) cl=$(echo "${l#*:}" | tr -dc 0-9);; esac; done
[ "${cl:-0}" -gt 0 ] && dd bs=1 count=$cl 2>/dev/null >/dev/null
echo "$m $p" >> /tmp/req.log
case "$p" in $SLOW) sleep 3;; esac
b="name=$N uri=$p"
printf 'HTTP/1.0 200 OK\r\nContent-Type: text/plain\r\nContent-Length: %s\r\nConnection: close\r\n\r\n%s\n' "$((${#b}+1))" "$b"
'''


def nginx_conf(workers):
    return (f"worker_processes {workers};\nerror_log /var/log/nginx/error.log notice;\npid /run/nginx.pid;\nevents {{ worker_connections 1024; }}\n"
            "http {\n    include /etc/nginx/mime.types;\n    default_type application/octet-stream;\n    access_log /var/log/nginx/access.log;\n"
            "    keepalive_timeout 65;\n    include /etc/nginx/conf.d/*.conf;\n}\n")


def INIT(workers=1):
    return ("docker rm -f $(docker ps -aq) >/dev/null 2>&1; docker network rm lab >/dev/null 2>&1; rm -rf /srv/gw /srv/be /srv/h.sh /var/lib/gwstate; "
            "for i in nginx:alpine nginx:1.26-alpine; do docker image inspect $i >/dev/null 2>&1 || docker pull -q $i >/dev/null 2>&1; done; "
            "docker network create --subnet 10.89.0.0/24 lab >/dev/null; mkdir -p /srv/gw/conf.d; "
            "cat > /srv/gw/nginx.conf <<'EOF'\n" + nginx_conf(workers) + "EOF\ncat > /srv/h.sh <<'EOF'\n" + H_SH + "EOF\n" + LIB)


def conf(text):
    return "cat > /srv/gw/conf.d/default.conf <<'EOF'\n" + text + "EOF\n"


# 점검용 함수: Q = cli 에서 curl, RL = gw 설정을 다시 읽혀 서버별 실패 기록과 라운드 로빈 위치를 처음으로 돌린다, ID = 채점마다 다른 번호(busybox date 는 %N 이 없다),
#   N 이름 ID = 백엔드가 그 ID 의 요청을 받은 횟수
CK = (r'''Q() { docker exec cli curl -s --max-time 8 "$@"; }; RL() { docker exec gw nginx -s reload >/dev/null 2>&1; sleep 1.5; }; '''
      r'''ID() { od -An -N4 -tu4 /dev/urandom | tr -d " "; }; N() { docker exec $1 cat /tmp/req.log 2>/dev/null | grep -c "id=$2\$"; }; ''')
NGT = 'docker exec gw nginx -t >/dev/null 2>&1'
STAY = '[ "$(docker inspect -f \'{{.State.Running}}\' gw 2>/dev/null)" = true ] && [ "$(docker inspect -f \'{{.State.StartedAt}}\' gw)" = "$(cat /var/lib/gwstate 2>/dev/null)" ]'
OK0 = chk('설정 문법이 올바르고 gw 가 지워지거나 다시 시작되지 않았다', NGT + ' && ' + STAY)
GWCONF = '`gw` 의 설정은 호스트의 `/srv/gw/conf.d/default.conf` 입니다(컨테이너 안 `/etc/nginx/conf.d` 에 마운트). 반영은 `gw` 를 지우거나 다시 만들지 말고 `docker exec gw nginx -t` 로 검사한 뒤 `docker exec gw nginx -s reload` 로 합니다.'
# nginx -T 에서 주석을 지운 설정
T = 'T=$(docker exec gw nginx -T 2>/dev/null | sed "s/#.*//"); '
READ1 = 'echo "$T" | grep -Eq "^[[:space:]]*proxy_read_timeout[[:space:]]+1s?;" && [ "$(echo "$T" | grep -Ec "^[[:space:]]*proxy_read_timeout[[:space:]]")" = 1 ]'
LOGTXT = '백엔드가 받은 요청 줄은 `docker exec app1 cat /tmp/req.log` 처럼 볼 수 있습니다(응답하기 전에 먼저 적습니다).'

b = SetBuilder(1485, 'Nginx upstream 장애 판정과 재시도 손연습: 두 번 가는 POST, 재시도 상한, keepalive 순서, 해시 키, hash 무리의 예비 서버, worker 마다 따로 세는 실패',
               '진짜 nginx 의 upstream 이 실패를 어떻게 세고 언제 다른 서버로 다시 보내는지 요청으로 확인합니다. 시간 초과한 결제 POST 가 다른 서버로 한 번 더 가는 이중 결제, '
               '재시도가 과부하를 몇 배로 키우는 것을 막는 상한, least_conn 을 더했더니 조용히 꺼진 연결 재사용, 쿼리 문자열 때문에 흩어지는 캐시 해시, '
               'backup 을 쓸 수 없는 hash 무리의 예비 서버, worker 마다 따로 세는 실패 판정까지 다룹니다.',
               'docker', '로드밸런서', 142, 93, '🌐',
               [{"title": "Nginx proxy_next_upstream", "url": "https://nginx.org/en/docs/http/ngx_http_proxy_module.html#proxy_next_upstream"},
                {"title": "Nginx upstream 모듈(server·hash·keepalive·zone)", "url": "https://nginx.org/en/docs/http/ngx_http_upstream_module.html"},
                {"title": "Nginx error_page", "url": "https://nginx.org/en/docs/http/ngx_http_core_module.html#error_page"}], 1485)

b.use_case = 'Nginx 앞단에서 장애 난 서버를 빨리 빼되, 재시도가 결제를 두 번 보내거나 과부하를 키우지 않게 upstream 을 맞출 수 있어요.'

# 1 ------------------------------------------------------------
b.nt('결제가 가끔 두 번 청구된다: 시간 초과한 POST 를 다른 서버로 다시 보낼 때',
     '`gw`(nginx 1.26) 뒤에 결제 앱 `app1`·`app2` 가 있습니다. `app1` 이 과부하로 느려진 동안 **같은 결제가 두 번 청구**되었다는 신고가 들어왔습니다. '
     '`gw` 는 백엔드 응답을 1초(`proxy_read_timeout 1s`)만 기다리고, 기다리다 지치면 다른 서버로 다시 보내도록 설정되어 있습니다.\n\n'
     '`/srv/gw/conf.d/default.conf` 를 고쳐 다음을 모두 만족하게 하세요.\n\n'
     '- `POST` 요청은 백엔드에 **한 번만** 간다. 느린 서버에서 시간 초과가 나면 손님이 504 를 받아도 됩니다(앱이 결제 결과를 따로 조회해 줍니다).\n'
     '- `GET` 요청은 지금처럼 느린 서버를 만나면 **다른 서버로 넘겨** 200 을 받는다.\n'
     '- `proxy_read_timeout 1s` 는 그대로 둔다.\n\n'
     + GWCONF + ' ' + LOGTXT + ' 시험: `docker exec cli curl -s -d amt=100 "http://gw/pay?id=t1"`',
     '`app1`·`app2` 의 요청 기록에서 같은 결제 id 가 몇 번 보이는지 보세요. `proxy_next_upstream` 문서에서 POST 처럼 "멱등이 아닌" 요청을 언제 다시 보내는지 찾아 보세요.',
     "sed -i 's/ non_idempotent;/;/' /srv/gw/conf.d/default.conf\ndocker exec gw nginx -t && docker exec gw nginx -s reload\nsleep 1\n"
     "docker exec cli curl -s -o /dev/null -w '%{http_code}\\n' -d amt=100 'http://gw/pay?id=t1'    # 504 (app1 이 느림)\n"
     "for s in app1 app2; do echo \"$s: $(docker exec $s grep -c 'id=t1$' /tmp/req.log)\"; done    # app1: 1, app2: 0\n\n"
     "# nginx 는 POST·LOCK·PATCH 같은 멱등이 아닌 요청을 이미 백엔드에 보낸 뒤에는 다른 서버로 다시 보내지 않는다. non_idempotent 는 이 안전장치를 끈다\n"
     "# 시간 초과는 백엔드가 요청을 받아 처리 중일 수 있다는 뜻이라, 결제처럼 두 번 실행되면 안 되는 요청은 다시 보내지 않고 결과 조회나 멱등 키로 푼다",
     INIT() + "nb app1 '*'; nb app2 '-'; " + conf("upstream pool {\n    server app1;\n    server app2;\n}\nserver {\n    listen 80;\n    location / {\n        proxy_pass http://pool;\n"
                                                  "        proxy_read_timeout 1s;\n        proxy_next_upstream error timeout non_idempotent;\n    }\n}\n") + "startgw; true",
     [OK0,
      chk('proxy_read_timeout 은 1초 그대로다', T + READ1),
      chk('느린 app1 이 먼저 받은 POST 는 어느 서버에도 한 번만 간다',
          CK + 'RL; i=p$(ID); Q -o /dev/null -d amt=100 "http://gw/pay?id=$i"; sleep 0.5; a=$(N app1 $i); c=$(N app2 $i); [ "$a" = 1 ] && [ "$c" = 0 ]'),
      chk('느린 app1 이 먼저 받은 GET 은 app2 로 넘겨 200 을 받는다',
          CK + 'RL; i=g$(ID); r=$(Q -w " code=%{http_code}" "http://gw/item?id=$i"); sleep 0.3; echo "$r" | grep -q "name=app2 " && echo "$r" | grep -q " code=200$" && [ "$(N app1 $i)" = 1 ]')])

# 2 ------------------------------------------------------------
b.nt('검색이 느려지자 재시도가 부하를 세 배로 키운다: 다시 보내는 횟수에 상한 두기',
     '검색 백엔드 `app1`~`app4` 가 `gw` 뒤에 있습니다. 오늘 `/search` 가 무거워져 `app1`~`app3` 가 느려졌는데, `gw` 는 1초 기다린 뒤 다음 서버, 또 다음 서버로 계속 넘겼습니다. '
     '그래서 검색 하나가 **느린 서버 세 곳을 차례로 붙잡아** 이미 힘든 서버들의 부하가 몇 배로 늘었고, 손님은 3초 넘게 기다렸습니다.\n\n'
     '`/srv/gw/conf.d/default.conf` 를 고쳐 다음을 모두 만족하게 하세요.\n\n'
     '- 요청 하나가 시도하는 백엔드는 **최대 두 곳**(처음 한 곳 + 다시 한 번)이다.\n'
     '- 첫 서버만 느릴 때는 지금처럼 **다른 서버로 한 번 넘겨** 200 을 받는다.\n'
     '- `proxy_read_timeout 1s` 는 그대로 둔다.\n\n'
     + GWCONF + ' ' + LOGTXT + ' 시험: `docker exec cli curl -s -o /dev/null -w "%{http_code} %{time_total}\\n" "http://gw/search?q=a&id=t1"` 를 보내고 네 서버의 기록에서 `id=t1` 을 세어 봅니다. '
     '(`app1` 은 `/s` 로 시작하는 모든 경로가 느리고, `app2`·`app3` 는 `/search` 만 느립니다.)',
     '`proxy_next_upstream` 문서 바로 아래에 다시 보내는 **횟수**와 **전체 시간**의 상한을 정하는 지시어가 있습니다. 기본값은 둘 다 0(제한 없음)입니다.',
     "sed -i 's/        proxy_read_timeout 1s;/        proxy_read_timeout 1s;\\n        proxy_next_upstream_tries 2;/' /srv/gw/conf.d/default.conf\n"
     "docker exec gw nginx -t && docker exec gw nginx -s reload\nsleep 1\n"
     "docker exec cli curl -s -o /dev/null -w '%{http_code} %{time_total}\\n' 'http://gw/search?q=a&id=t1'    # 504 약 2초\n"
     "for s in app1 app2 app3 app4; do echo \"$s: $(docker exec $s grep -c 'id=t1$' /tmp/req.log)\"; done    # 1 1 0 0\n\n"
     "# proxy_next_upstream_tries 2 는 처음 시도를 포함해 두 곳까지만 보낸다(proxy_next_upstream_timeout 으로 전체 시간을 묶어도 된다)\n"
     "# 과부하 때 재시도는 부하를 키운다. 상한 없이 두면 서버 수만큼 같은 요청이 퍼진다",
     INIT() + "nb app1 '/s*'; nb app2 '/search*'; nb app3 '/search*'; nb app4 '-'; "
     + conf("upstream pool {\n    server app1;\n    server app2;\n    server app3;\n    server app4;\n}\nserver {\n    listen 80;\n    location / {\n        proxy_pass http://pool;\n"
            "        proxy_read_timeout 1s;\n    }\n}\n") + "startgw; true",
     [OK0,
      chk('proxy_read_timeout 은 1초 그대로다', T + READ1),
      chk('느린 서버가 이어져도 검색 하나는 두 곳까지만 가고 2.7초 안에 끝난다',
          CK + 'RL; i=s$(ID); t=$(Q -o /dev/null -w "%{time_total}" "http://gw/search?q=a&id=$i"); sleep 0.3; n=0; for s in app1 app2 app3 app4; do n=$((n + $(N $s $i))); done; '
          '[ "$n" = 2 ] && [ "$(N app1 $i)" = 1 ] && awk -v t="$t" \'BEGIN{exit !(t > 0 && t < 2.7)}\''),
      chk('첫 서버만 느릴 때는 다음 서버로 한 번 넘겨 200 을 받는다',
          CK + 'RL; i=w$(ID); r=$(Q -w " code=%{http_code}" "http://gw/slow?id=$i"); sleep 0.3; echo "$r" | grep -q "name=app2 " && echo "$r" | grep -q " code=200$" && [ "$(N app1 $i)" = 1 ]')])

# 3 ------------------------------------------------------------
b.nt('least_conn 을 더했더니 백엔드 연결 재사용이 조용히 꺼졌다',
     '`gw` 는 `keepalive` 와 `proxy_http_version 1.1`·`Connection ""` 로 백엔드 연결을 재사용해 왔습니다. 어제 누군가 긴 요청 대비로 upstream 에 `least_conn` 을 더한 뒤로 '
     '백엔드의 새 연결 수가 다시 치솟았습니다. `nginx -t` 는 통과하고 오류 로그에도 아무것도 없습니다.\n\n'
     '백엔드 응답의 `conn=` 은 백엔드가 매긴 연결 번호, `creq=` 는 그 연결로 받은 몇 번째 요청인지입니다. 지금은 늘 `creq=1` 입니다. '
     '**least_conn 은 그대로 쓰면서** 연결이 다시 재사용되도록 `/srv/gw/conf.d/default.conf` 를 고치세요.\n\n'
     + GWCONF + ' 확인: `docker exec cli sh -c \'for i in 1 2 3 4 5 6; do curl -s http://gw/; done\'`',
     'upstream 모듈 문서의 keepalive 설명에서, 라운드 로빈이 아닌 나누기 방식을 쓸 때 지시어를 어떤 순서로 적어야 하는지 찾아 보세요.',
     "cat > /srv/gw/conf.d/default.conf <<'EOF'\nupstream pool {\n    least_conn;\n    server app1;\n    server app2;\n    keepalive 16;\n}\nserver {\n    listen 80;\n    location / {\n"
     "        proxy_pass http://pool;\n        proxy_http_version 1.1;\n        proxy_set_header Connection \"\";\n    }\n}\nEOF\n"
     "docker exec gw nginx -t && docker exec gw nginx -s reload\nsleep 1\ndocker exec cli sh -c 'for i in 1 2 3 4 5 6; do curl -s http://gw/; done'\n\n"
     "# keepalive 는 그 앞에 정해진 나누기 방식을 감싸서 연결 캐시를 붙인다. 뒤에 least_conn·hash 를 적으면 나누기 방식이 keepalive 를 덮어써 재사용이 꺼진다\n"
     "# 문법 오류가 아니라서 nginx -t 도 로그도 조용하다. 나누기 방식을 바꾼 뒤에는 백엔드 쪽 연결 수(creq 같은 값)로 재사용을 확인한다",
     INIT() + "be app1; be app2; "
     + conf("upstream pool {\n    server app1;\n    server app2;\n    keepalive 16;\n    least_conn;\n}\nserver {\n    listen 80;\n    location / {\n        proxy_pass http://pool;\n"
            "        proxy_http_version 1.1;\n        proxy_set_header Connection \"\";\n    }\n}\n") + "startgw; true",
     [OK0,
      chk('upstream 에 least_conn 과 keepalive 가 그대로 있다',
          T + 'echo "$T" | grep -Eq "^[[:space:]]*least_conn;" && echo "$T" | grep -Eq "^[[:space:]]*keepalive[[:space:]]+[0-9]+;"'),
      chk('요청 10개가 두 백엔드로 나뉘어 모두 응답된다', CK + 'RL; out=$(docker exec cli sh -c \'for i in $(seq 10); do curl -s --max-time 5 http://gw/; done\'); [ "$(echo "$out" | grep -c "name=app")" = 10 ] && echo "$out" | grep -q "name=app1 " && echo "$out" | grep -q "name=app2 "'),
      chk('백엔드 연결 하나로 요청을 세 번 이상 받는다', CK + 'RL; out=$(docker exec cli sh -c \'for i in $(seq 8); do curl -s --max-time 5 http://gw/; done\'); m=$(echo "$out" | sed -n "s/.* creq=\\([0-9]*\\) .*/\\1/p" | sort -n | tail -1); [ -n "$m" ] && [ "$m" -ge 3 ]')])

# 4 ------------------------------------------------------------
PATHS = 'a b c d e f g h i j k l'
b.nt('광고 링크의 ?utm_ 때문에 같은 이미지가 캐시 서버 세 대에 흩어진다',
     '이미지 캐시 서버 `c1`·`c2`·`c3` 앞의 `gw` 는 같은 이미지를 늘 같은 캐시 서버로 보내려고 `hash $request_uri consistent;` 를 씁니다. '
     '그런데 광고 링크가 `/img/a.png?utm_source=mail` 처럼 꼬리표를 붙이기 시작하자, **같은 이미지가 꼬리표마다 다른 캐시 서버로** 가서 캐시 적중률이 크게 떨어졌습니다. '
     '`/img/` 아래 이미지는 쿼리 문자열과 상관없이 내용이 같습니다.\n\n'
     '`/srv/gw/conf.d/default.conf` 를 고쳐 다음을 모두 만족하게 하세요.\n\n'
     '- 같은 경로의 이미지는 쿼리 문자열이 달라도 **같은 캐시 서버**로 간다.\n'
     '- 여러 이미지 경로는 세 서버에 **나뉜다**.\n'
     '- 서버를 더하거나 빼도 일부 이미지만 옮겨 가는 성질(`consistent`)은 그대로 둔다.\n\n'
     + GWCONF + ' 확인: `docker exec cli sh -c \'for u in mail sns ad; do curl -s "http://gw/img/a.png?utm_source=$u"; done\'` (응답의 `name=` 이 캐시 서버)',
     '`$request_uri` 에는 무엇이 들어 있나요? 쿼리 문자열을 뺀 경로만 담는 nginx 변수가 있습니다.',
     "sed -i 's/hash \\$request_uri consistent;/hash $uri consistent;/' /srv/gw/conf.d/default.conf\ndocker exec gw nginx -t && docker exec gw nginx -s reload\nsleep 1\n"
     "docker exec cli sh -c 'for u in mail sns ad; do curl -s \"http://gw/img/a.png?utm_source=$u\"; done'\n\n"
     "# $request_uri 는 쿼리 문자열까지 담은 원래 요청 줄이라 꼬리표마다 다른 해시 키가 된다. $uri 는 쿼리를 뺀(정규화한) 경로다\n"
     "# 쿼리가 내용을 바꾸는 경로(/img/a.png?w=200 같은 크기 조절)라면 그 인자만 키에 더한다(hash $uri$arg_w consistent)",
     INIT() + "be c1; be c2; be c3; "
     + conf("upstream cache {\n    hash $request_uri consistent;\n    server c1;\n    server c2;\n    server c3;\n}\nserver {\n    listen 80;\n    location / {\n        proxy_pass http://cache;\n    }\n}\n") + "startgw; true",
     [OK0,
      chk('같은 경로는 꼬리표가 달라도 같은 캐시 서버로 가고, 12개 경로가 세 서버에 나뉜다',
          CK + 'RL; out=$(docker exec cli sh -c \'for p in ' + PATHS + '; do for u in mail sns ad x1; do echo "$p $(curl -s --max-time 5 "http://gw/img/$p.png?utm_source=$u" | cut -d" " -f1)"; done; done\'); '
          '[ "$(echo "$out" | grep -c " name=c[123]$")" = 48 ] && [ "$(echo "$out" | sort -u | wc -l)" = 12 ] && [ "$(echo "$out" | sort -u | cut -d" " -f2 | sort -u | wc -l)" = 3 ]'),
      chk('upstream 이 여전히 consistent 해시다', T + 'echo "$T" | grep -Eq "^[[:space:]]*hash[[:space:]]+[^;]*[[:space:]]consistent;"')])

# 5 ------------------------------------------------------------
GOOD5 = "upstream cache {\n    hash $uri consistent;\n    server c1;\n    server c2;\n    server c3;\n}\nserver {\n    listen 80;\n    location / {\n        proxy_pass http://cache;\n        proxy_connect_timeout 1s;\n    }\n}\n"
BAD5 = "upstream cache {\n    hash $uri consistent;\n    server c1;\n    server c2;\n    server c3;\n    server spare backup;\n}\nserver {\n    listen 80;\n    location / {\n        proxy_pass http://cache;\n        proxy_connect_timeout 1s;\n    }\n}\n"
UP3 = 'for c in c1 c2 c3; do docker exec $c sh -c "[ -s /run/nginx.pid ] || nginx </dev/null >/dev/null 2>&1" >/dev/null 2>&1; done; '
b.nt('hash 무리에 backup 을 붙였더니 설정이 안 읽힌다: 예비 서버를 다른 길로',
     '캐시 서버 `c1`~`c3` 는 `hash $uri consistent` 로 나눠 받습니다. 세 대가 모두 죽는 날을 대비해 동료가 예비 서버 `spare` 를 `server spare backup;` 으로 upstream 에 더했는데, '
     '`nginx -t` 가 실패해 아직 반영하지 못했습니다(`gw` 는 옛 설정으로 돌고 있습니다).\n\n'
     '`/srv/gw/conf.d/default.conf` 를 고쳐 반영하세요.\n\n'
     '- 평소에는 지금처럼 `c1`~`c3` 가 `hash $uri consistent` 로 나눠 받고, `spare` 는 요청을 받지 않는다.\n'
     '- `c1`~`c3` 가 **모두** 응답하지 못하면 손님은 `spare` 의 200 응답을 받는다.\n\n'
     + GWCONF + ' 캐시 서버 끄기·켜기: `docker exec c1 nginx -s stop`, `docker exec c1 nginx >/dev/null 2>&1`',
     '`nginx -t` 의 오류 문장을 읽어 보세요. 해시 무리 안에서 안 되면, 무리 전체가 실패했을 때 nginx 가 만드는 응답 코드(502·504)를 받아 **다른 location** 으로 넘기는 방법이 있습니다(`error_page 코드 = @이름`).',
     "cat > /srv/gw/conf.d/default.conf <<'EOF'\nupstream cache {\n    hash $uri consistent;\n    server c1;\n    server c2;\n    server c3;\n}\nupstream spare_pool {\n    server spare;\n}\n"
     "server {\n    listen 80;\n    location / {\n        proxy_pass http://cache;\n        proxy_connect_timeout 1s;\n        error_page 502 504 = @spare;\n    }\n    location @spare {\n        proxy_pass http://spare_pool;\n    }\n}\nEOF\n"
     "docker exec gw nginx -t && docker exec gw nginx -s reload\nsleep 1\n"
     "for c in c1 c2 c3; do docker exec $c nginx -s stop; done; sleep 1\ndocker exec cli curl -s http://gw/img/a.png    # name=spare\n"
     "for c in c1 c2 c3; do docker exec $c nginx >/dev/null 2>&1; done\n\n"
     "# hash·ip_hash·random 무리에서는 backup 을 쓸 수 없다(balancing method does not support parameter \"backup\"). 해시는 키마다 서버가 정해져 있어 '평소 쉬는 서버' 를 둘 자리가 없다\n"
     "# 무리 전체가 실패하면 nginx 가 502·504 를 만든다. error_page ... = @spare 로 그 응답 대신 예비 무리의 응답을 돌려준다",
     INIT() + "be c1; be c2; be c3; be spare; " + conf(GOOD5) + "startgw; " + conf(BAD5) + "true",
     [OK0,
      chk('평소에는 c1~c3 가 경로마다 같은 서버로 받고 spare 는 받지 않는다',
          CK + UP3 + 'RL; out=$(docker exec cli sh -c \'for k in 1 2; do for p in ' + PATHS + '; do echo "$p $(curl -s --max-time 5 "http://gw/img/$p.png" | cut -d" " -f1)"; done; done\'); '
          '[ "$(echo "$out" | grep -c " name=c[123]$")" = 24 ] && [ "$(echo "$out" | sort -u | wc -l)" = 12 ] && [ "$(echo "$out" | sort -u | cut -d" " -f2 | sort -u | wc -l)" -ge 2 ]'),
      chk('c1~c3 가 모두 꺼지면 손님은 spare 의 200 을 받는다',
          CK + UP3 + 'RL; for c in c1 c2 c3; do docker exec $c nginx -s stop >/dev/null 2>&1; done; sleep 1; '
          'out=$(docker exec cli sh -c \'for p in a b c d e f; do curl -s --max-time 5 -w "code=%{http_code}\\n" "http://gw/img/$p.png"; done\'); ' + UP3 + 'RL; '
          '[ "$(echo "$out" | grep -c "^name=spare ")" = 6 ] && [ "$(echo "$out" | grep -cx "code=200")" = 6 ]'),
      chk('upstream cache 는 여전히 hash $uri consistent 이고 backup 이 없다',
          T + 'echo "$T" | grep -Eq "^[[:space:]]*hash[[:space:]]+[$]uri[[:space:]]+consistent;" && ! echo "$T" | grep -Eq "^[[:space:]]*server[[:space:]].*[[:space:]]backup"')])

# 6 ------------------------------------------------------------
# 무행동 실패의 근거: zone 이 없으면 worker 마다 라운드 로빈과 실패 기록을 따로 가져 worker 마다 첫 요청이 멈춘 app1 로 간다. 요청 12개를 커널이 worker 넷에 나누는 것은
#   확률적이지만, 무행동 상태(setup 그대로)에서 채점 명령을 15번 돌려 15번 모두 느린 요청이 4개(기준 1개 이하)로 실패했다(2026-12-18, dind 안 nginx:1.26-alpine).
b.nt('멈춘 서버를 한 번 실패로 빼라고 했는데 느린 요청이 네 번 나온다',
     '`gw` 는 worker 프로세스 4개로 돕니다. upstream 의 `app1`·`app2` 에는 `max_fails=1 fail_timeout=30s` 가 있어서, 한 번 응답하지 않은 서버는 30초 동안 빠져야 합니다. '
     '그런데 `app1` 이 멈추면(`docker pause app1`) 1초씩 걸리는 느린 요청이 **한 번이 아니라 여러 번**(많게는 네 번) 나옵니다.\n\n'
     '원인을 찾아 `/srv/gw/conf.d/default.conf` 를 고치세요. `app1` 이 멈춘 동안 느린 요청은 **처음 한 번뿐**이어야 하고, 모든 요청은 200 이어야 합니다.\n\n'
     '- worker 수(4개), `max_fails=1 fail_timeout=30s`, 시간 제한(1초)은 그대로 둔다.\n'
     '- `app1` 을 설정에서 지우거나 `down` 으로 표시하지 않는다.\n\n'
     + GWCONF + ' 멈춤 재현: `docker pause app1` → `docker exec cli sh -c \'for i in $(seq 12); do curl -s -o /dev/null -w "%{time_total}\\n" http://gw/; done\'` → `docker unpause app1`. '
     '(다시 시험하기 전에 reload 하면 실패 기록이 지워집니다.)',
     '느린 요청 수가 worker 수와 같다는 점에 주목하세요. 실패 횟수와 "빠진 상태" 는 어디에 저장될까요? upstream 모듈 문서에서 worker 끼리 상태를 나누는 공유 메모리 지시어를 찾아 보세요.',
     "sed -i 's/upstream pool {/upstream pool {\\n    zone pool 64k;/' /srv/gw/conf.d/default.conf\ndocker exec gw nginx -t && docker exec gw nginx -s reload\nsleep 1.5\n"
     "docker pause app1\ndocker exec cli sh -c 'for i in $(seq 12); do curl -s -o /dev/null -w \"%{http_code} %{time_total}\\n\" http://gw/; done'\ndocker unpause app1\n\n"
     "# zone 이 없으면 실패 횟수와 '빠진 상태' 를 worker 마다 따로 들고 있어, 요청이 worker 넷에 고루 가면 넷이 저마다 한 번씩 실패를 겪는다\n"
     "# zone 을 두면 무리의 설정과 실행 상태를 공유 메모리에 두어 모든 worker 가 같은 판정을 본다(서버 수가 많으면 크기를 늘린다)",
     INIT(4) + "be app1; be app2; "
     + conf("upstream pool {\n    server app1 max_fails=1 fail_timeout=30s;\n    server app2 max_fails=1 fail_timeout=30s;\n}\nserver {\n    listen 80;\n    location / {\n        proxy_pass http://pool;\n"
            "        proxy_connect_timeout 1s;\n        proxy_read_timeout 1s;\n    }\n}\n") + "startgw; true",
     [OK0,
      chk('worker 4개, 두 서버의 max_fails=1 fail_timeout=30s, 1초 시간 제한이 그대로이고 app1 이 빠지지 않았다',
          T + '[ "$(docker exec gw ps -o args | grep -c "^nginx: worker process$")" = 4 ] && echo "$T" | grep -Eq "^[[:space:]]*worker_processes[[:space:]]+4;" && '
          '[ "$(echo "$T" | grep -Ec "^[[:space:]]*server[[:space:]]+app[12][[:space:]].*max_fails=1[[:space:]].*fail_timeout=30s?;")" = 2 ] && ! echo "$T" | grep -Eq "^[[:space:]]*server[[:space:]]+app1[[:space:]].*[[:space:]]down" && '
          + READ1 + ' && echo "$T" | grep -Eq "^[[:space:]]*proxy_connect_timeout[[:space:]]+1s?;"'),
      chk('멈춘 서버가 없을 때는 app1 과 app2 가 모두 요청을 받는다',
          CK + 'docker unpause app1 >/dev/null 2>&1; RL; out=$(docker exec cli sh -c \'for i in $(seq 10); do curl -s --max-time 5 http://gw/; done\'); echo "$out" | grep -q "name=app1 " && echo "$out" | grep -q "name=app2 "'),
      chk('app1 이 멈춘 동안 요청 12개가 모두 200 이고 느린 요청은 한 번 이하다',
          CK + 'docker unpause app1 >/dev/null 2>&1; RL; docker pause app1 >/dev/null; out=$(docker exec cli sh -c \'for i in $(seq 12); do curl -s -o /dev/null --max-time 5 -w "%{http_code} %{time_total}\\n" http://gw/; done\'); '
          'docker unpause app1 >/dev/null 2>&1; RL; [ "$(echo "$out" | grep -c "^200 ")" = 12 ] && [ "$(echo "$out" | awk \'$2 > 0.5\' | wc -l)" -le 1 ]')])

# 7 (choice) ---------------------------------------------------
b.choice('서버가 하나뿐인 upstream 의 max_fails',
         '다음 설정에서 `api1` 이 잠깐 죽었다가 5초 뒤 다시 살아났습니다. 죽어 있는 동안 요청은 502 를 받았습니다. 살아난 직후(죽은 지 5초 뒤) 들어온 요청은 어떻게 될까요?\n\n'
         '```\nupstream api {\n    server api1:8080 max_fails=1 fail_timeout=30s;\n}\n```',
         'upstream 모듈 문서의 max_fails 설명 끝에 서버가 하나뿐인 무리에 대한 문장이 있습니다.',
         ['다시 살아난 api1 로 바로 가서 정상 응답을 받는다',
          'fail_timeout 30초가 지날 때까지 502 를 받는다',
          '실패 기록을 지우려면 nginx reload 가 필요해 그때까지 502 를 받는다',
          '30초 동안은 몇 초에 한 요청만 api1 로 보내 상태를 떠본다'], 0,
         '서버가 하나뿐인 무리에서는 `max_fails`·`fail_timeout` 이 무시되어 그 서버를 "쓸 수 없음" 으로 표시하지 않습니다. 빼 둘 대신 서버가 없으니 늘 그 서버로 보내고, 살아나는 즉시 정상 응답이 나옵니다. '
         '반대로 서버가 둘 이상이면 한 번 실패한 서버는 30초 동안 빠지고, 그 뒤 요청 하나로 다시 떠봅니다. 상태를 지우려고 reload 할 필요는 없습니다.')

# 8 (fill) -----------------------------------------------------
b.fill('해시 무리에서 서버 한 대를 잠깐 뺄 때',
       '`hash $arg_user;`(consistent 아님)로 사용자를 서버에 나누는 무리에서, `app3` 을 30분 동안 점검하려고 합니다. `server app3;` 줄을 지우면 서버 수가 바뀌어 **다른 서버의 사용자들까지** 자리가 바뀝니다. '
       '다른 사용자의 자리는 그대로 두고 `app3` 의 사용자만 다른 서버로 보내려면 빈칸에 무엇을 적을까요?',
       '줄은 지우지 않고 "지금은 쓸 수 없다" 고 표시하는 매개변수입니다.',
       'upstream pool {\n    hash $arg_user;\n    server app1;\n    server app2;\n    server app3 {0};\n}',
       ['down', 'backup', 'drain', 'max_fails=0'], [0],
       '`down` 은 서버를 무리에 둔 채 쓸 수 없다고 표시합니다. 서버 목록과 순서가 그대로라 다른 사용자의 해시 자리는 바뀌지 않고, app3 의 키만 다른 서버로 다시 해시됩니다(ip_hash 문서도 같은 이유로 down 을 권합니다). '
       '`backup` 은 hash 무리에서 쓸 수 없어 설정 검사가 실패하고, `drain` 은 상용판(Plus) 전용 매개변수이며, `max_fails=0` 은 실패를 세지 않게 할 뿐 서버를 빼지 않습니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import plain
plain(b, {
    1: '''# non_idempotent 는 결제(POST) 같은 요청도 다시 보내라는 뜻이다. 지운다
```edit /srv/gw/conf.d/default.conf
         proxy_read_timeout 1s;
-        proxy_next_upstream error timeout non_idempotent;
+        proxy_next_upstream error timeout;
     }
```

docker exec gw nginx -t && docker exec gw nginx -s reload
sleep 1; docker exec cli curl -s -o /dev/null -w '%{http_code}\\n' -d amt=100 'http://gw/pay?id=t1'    # 504 (app1 이 느림)
for s in app1 app2; do echo "$s: $(docker exec $s grep -c 'id=t1$' /tmp/req.log)"; done    # app1: 1, app2: 0

# nginx 는 POST·LOCK·PATCH 같은 멱등이 아닌 요청을 이미 백엔드에 보낸 뒤에는 다른 서버로 다시 보내지 않는다. non_idempotent 는 이 안전장치를 끈다
# 시간 초과는 백엔드가 요청을 받아 처리 중일 수 있다는 뜻이라, 결제처럼 두 번 실행되면 안 되는 요청은 다시 보내지 않고 결과 조회나 멱등 키로 푼다''',
    2: '''# 처음 한 번을 포함해 두 번까지만 보낸다
```edit /srv/gw/conf.d/default.conf
         proxy_read_timeout 1s;
+        proxy_next_upstream_tries 2;
     }
```

docker exec gw nginx -t && docker exec gw nginx -s reload
sleep 1; docker exec cli curl -s -o /dev/null -w '%{http_code} %{time_total}\\n' 'http://gw/search?q=a&id=t1'    # 504 약 2초
for s in app1 app2 app3 app4; do echo "$s: $(docker exec $s cat /tmp/req.log 2>/dev/null | grep -c 'id=t1$')"; done    # 1 1 0 0

# proxy_next_upstream_tries 2 는 처음 시도를 포함해 두 곳까지만 보낸다(proxy_next_upstream_timeout 으로 전체 시간을 묶어도 된다)
# 과부하 때 재시도는 부하를 키운다. 상한 없이 두면 서버 수만큼 같은 요청이 퍼진다''',
    3: '''# 나누는 방식을 먼저 적고
```edit /srv/gw/conf.d/default.conf
 upstream pool {
+    least_conn;
     server app1;
```

# keepalive 는 그 뒤에 온다. 순서가 바뀌면 재사용이 꺼진다
```edit /srv/gw/conf.d/default.conf
     keepalive 16;
-    least_conn;
 }
```

docker exec gw nginx -t && docker exec gw nginx -s reload
sleep 1; docker exec cli sh -c 'for i in 1 2 3 4 5 6; do curl -s http://gw/; done'

# keepalive 는 그 앞에 정해진 나누기 방식을 감싸서 연결 캐시를 붙인다. 뒤에 least_conn·hash 를 적으면 나누기 방식이 keepalive 를 덮어써 재사용이 꺼진다
# 문법 오류가 아니라서 nginx -t 도 로그도 조용하다. 나누기 방식을 바꾼 뒤에는 백엔드 쪽 연결 수(creq 같은 값)로 재사용을 확인한다''',
    4: '''# $request_uri 는 ? 뒤까지, $uri 는 경로만이다. 꼬리표가 달라도 같은 서버로 가게 한다
```edit /srv/gw/conf.d/default.conf
 upstream cache {
-    hash $request_uri consistent;
+    hash $uri consistent;
     server c1;
```

docker exec gw nginx -t && docker exec gw nginx -s reload
sleep 1; docker exec cli sh -c 'for u in mail sns ad; do curl -s "http://gw/img/a.png?utm_source=$u"; done'

# $request_uri 는 쿼리 문자열까지 담은 원래 요청 줄이라 꼬리표마다 다른 해시 키가 된다. $uri 는 쿼리를 뺀(정규화한) 경로다
# 쿼리가 내용을 바꾸는 경로(/img/a.png?w=200 같은 크기 조절)라면 그 인자만 키에 더한다(hash $uri$arg_w consistent)''',
    5: '''# hash 묶음에는 backup 을 둘 수 없다. 예비 서버를 따로 묶는다
```edit /srv/gw/conf.d/default.conf
     server c3;
-    server spare backup;
+}
+upstream spare_pool {
+    server spare;
 }
```

# 캐시가 모두 실패해 502, 504 가 나면 예비 묶음에 다시 묻는다
```edit /srv/gw/conf.d/default.conf
         proxy_connect_timeout 1s;
+        error_page 502 504 = @spare;
+    }
+    location @spare {
+        proxy_pass http://spare_pool;
     }
```

docker exec gw nginx -t && docker exec gw nginx -s reload
for c in c1 c2 c3; do docker exec $c nginx -s stop; done; sleep 1; docker exec cli curl -s http://gw/img/a.png; for c in c1 c2 c3; do docker exec $c nginx >/dev/null 2>&1; done    # name=spare

# hash·ip_hash·random 무리에서는 backup 을 쓸 수 없다(balancing method does not support parameter "backup"). 해시는 키마다 서버가 정해져 있어 '평소 쉬는 서버' 를 둘 자리가 없다
# 무리 전체가 실패하면 nginx 가 502·504 를 만든다. error_page ... = @spare 로 그 응답 대신 예비 무리의 응답을 돌려준다''',
    6: '''# 실패 횟수를 worker 넷이 저마다 센다. 함께 보는 메모리(zone)를 주면 하나가 겪은 실패를 모두가 안다
```edit /srv/gw/conf.d/default.conf
 upstream pool {
+    zone pool 64k;
     server app1 max_fails=1 fail_timeout=30s;
```

docker exec gw nginx -t && docker exec gw nginx -s reload
sleep 2; docker pause app1; docker exec cli sh -c 'for i in $(seq 12); do curl -s -o /dev/null -w "%{http_code} %{time_total}\\n" http://gw/; done'; docker unpause app1    # 첫 실패 한 번만 1초 걸린다

# zone 이 없으면 실패 횟수와 '빠진 상태' 를 worker 마다 따로 들고 있어, 요청이 worker 넷에 고루 가면 넷이 저마다 한 번씩 실패를 겪는다
# zone 을 두면 무리의 설정과 실행 상태를 공유 메모리에 두어 모든 worker 가 같은 판정을 본다(서버 수가 많으면 크기를 늘린다)'''
})

if __name__ == '__main__':
    preview(b)
