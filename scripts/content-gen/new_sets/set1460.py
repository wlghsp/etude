import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1460: 로드밸런서 단원 142(Nginx 와 서비스 메시) 실습 — 766(Nginx 리버스 프록시 실습) 뒤에 둔다. 실습 6개 + 객관식 1 + 빈칸 1.
# 근거: 단원 142 에는 70·92(Istio 읽기)와 766 뿐이고 Nginx 를 진짜로 만지는 세트는 766 하나다. 766 은 "프록시 한 대"(연결·접두사·헤더·413·502/504·SPA)에
#   집중하고 upstream 은 4번(두 대 라운드 로빈 + 기본 재시도) 하나뿐이라, upstream 을 로드밸런서로 다루는 손연습이 없다(2026-12-17 조정자 배정).
# 샌드박스 docker(dind): 게이트웨이 gw 는 nginx:1.26-alpine(운영에서 흔한 안정판. 1.26 은 upstream 연결 재사용이 기본으로 꺼져 있어 6번이 성립한다),
#   백엔드는 nginx:alpine(응답에 자기 이름·연결 번호·연결 안 요청 수를 적는다)과 nginx:alpine 의 busybox nc 로 만든 느린 서버. 이미지 둘 다 quest-images.txt 에 있다.
#   gw 의 /etc/nginx/nginx.conf 는 worker 하나(라운드 로빈 비율을 정확히 재려고)로 고정해 마운트한다. 네트워크는 10.89.0.0/24 로 고정.
# 비교한 세트: 766(proxy_pass·접두사·Host/XFF·두 대 라운드 로빈과 연결 거부 재시도·413·502/504·nginx -t 오류 찾기·SPA, 퀴즈: 실패한 reload·location = ·안전한 변경 순서),
#   51·63·72·84·98·1002·1117·1225~1227·1450·1451(HAProxy: roundrobin·leastconn·source·weight·backup·헬스체크·로그), 70·92(Istio 가중치는 YAML 읽기).
# 새 각도(Nginx upstream 만): weight 비율과 backup, least_conn 을 긴 요청으로 확인, ip_hash 가 /24 로 묶여 한 서버에 몰리는 함정(hash $remote_addr),
#   max_fails=0 때문에 멈춘 서버를 계속 기다리는 문제(docker pause 로 응답 없는 서버 재현), proxy_next_upstream http_503 와 upstream_addr·upstream_status·upstream_response_time 로그,
#   keepalive 만 적고 proxy_http_version 1.1·Connection "" 를 빠뜨려 연결이 재사용되지 않는 문제. 퀴즈: reload 중 처리 중이던 요청(766 9번은 실패한 reload), hash consistent.

LIB = r'''
be() { mkdir -p /srv/be/$1; printf 'server {\n    listen 80;\n    default_type text/plain;\n    location / { return 200 "tok=%s name=%s conn=$connection creq=$connection_requests uri=$request_uri\\n"; }\n}\n' "$2" "$1" > /srv/be/$1/default.conf; docker run -d --name $1 --network lab -v /srv/be/$1:/etc/nginx/conf.d nginx:alpine sh -c 'nginx; exec sleep 7200' >/dev/null; }
startgw() { docker run -d --name gw --network lab -v /srv/gw/nginx.conf:/etc/nginx/nginx.conf:ro -v /srv/gw/conf.d:/etc/nginx/conf.d nginx:1.26-alpine >/dev/null; docker run -d --name cli --network lab $CLIX --entrypoint sleep nginx:alpine 7200 >/dev/null; for i in $(seq 40); do docker exec cli curl -s -o /dev/null http://gw/ && break; sleep 0.5; done; docker inspect -f '{{.State.StartedAt}}' gw > /var/lib/gwstate; }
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

INIT = ("docker rm -f $(docker ps -aq) >/dev/null 2>&1; docker network rm lab >/dev/null 2>&1; rm -rf /srv/gw /srv/be /srv/slow.sh /var/lib/gwstate; "
        "for i in nginx:alpine nginx:1.26-alpine; do docker image inspect $i >/dev/null 2>&1 || docker pull -q $i >/dev/null 2>&1; done; "
        "docker network create --subnet 10.89.0.0/24 lab >/dev/null; mkdir -p /srv/gw/conf.d; CLIX=''; "
        "cat > /srv/gw/nginx.conf <<'EOF'\n" + NGINX_CONF + "EOF\n" + LIB)

# 점검용 함수: Q = cli 에서 curl, RL = gw 설정을 다시 읽혀 서버별 실패 기록을 비운다(채점을 여러 번 눌러도 같은 조건에서 시작)
CK = r'''Q() { docker exec cli curl -s --max-time 8 "$@"; }; RL() { docker exec gw nginx -s reload >/dev/null 2>&1; sleep 1.5; }; '''
NGT = 'docker exec gw nginx -t >/dev/null 2>&1'
STAY = '[ "$(docker inspect -f \'{{.State.Running}}\' gw 2>/dev/null)" = true ] && [ "$(docker inspect -f \'{{.State.StartedAt}}\' gw)" = "$(cat /var/lib/gwstate 2>/dev/null)" ]'
OK0 = chk('설정 문법이 올바르고 gw 가 지워지거나 다시 시작되지 않았다', NGT + ' && ' + STAY)
GWCONF = '`gw` 의 설정은 호스트의 `/srv/gw/conf.d/default.conf` 입니다(컨테이너 안 `/etc/nginx/conf.d` 에 마운트). 반영은 `gw` 를 지우거나 다시 만들지 말고 `docker exec gw nginx -t` 로 검사한 뒤 `docker exec gw nginx -s reload` 로 합니다.'

b = SetBuilder(1460, 'Nginx 로드밸런서 기초 손연습: 비율과 예비 서버, least_conn, ip_hash 함정, 멈춘 서버 빼기, 503 넘기기와 upstream 로그, 연결 재사용',
               '진짜 nginx 의 upstream 으로 로드밸런서를 직접 만들어 봅니다. 서버 크기에 맞춘 비율(weight)과 예비 서버(backup), 긴 요청이 몰린 서버를 피하는 least_conn, '
               '같은 사용자는 같은 서버로 보내는데 한 서버에 몰리는 ip_hash 의 함정, 응답 없는 서버를 계속 기다리게 만든 max_fails=0, 503 을 내는 서버를 건너뛰고 그 과정을 access_log 의 upstream 값으로 남기기, '
               'keepalive 를 적었는데 연결이 재사용되지 않는 이유까지 요청을 보내며 확인합니다.',
               'docker', '로드밸런서', 142, 91, '🌐',
               [{"title": "Nginx upstream 모듈", "url": "https://nginx.org/en/docs/http/ngx_http_upstream_module.html"},
                {"title": "Nginx proxy_next_upstream", "url": "https://nginx.org/en/docs/http/ngx_http_proxy_module.html#proxy_next_upstream"},
                {"title": "Nginx 를 HTTP 로드밸런서로 쓰기", "url": "https://nginx.org/en/docs/http/load_balancing.html"}], 1460)

b.use_case = 'Nginx 앞단에서 서버 크기·세션·장애에 맞게 요청을 나누고, 어느 서버가 실패했는지 access_log 로 바로 찾을 수 있어요.'

# 1 ------------------------------------------------------------
b.nt('서버 크기에 맞춰 3:1 로 나누고 예비 서버는 평소에 쉬게 하기',
     '네트워크 `lab` 에 게이트웨이 `gw`(nginx 1.26), 백엔드 `app1`·`app2`·`app3`(응답에 자기 이름을 `name=` 으로 적습니다), 점검용 `cli`(curl) 가 있습니다. 지금은 세 대가 똑같이 번갈아 요청을 받습니다.\n\n'
     '- `app1` 은 `app2` 보다 서버가 세 배 큽니다. 평소 요청을 **`app1` 과 `app2` 가 3:1** 로 나눠 받게 하세요.\n'
     '- `app3` 은 **예비 서버**입니다. 평소에는 요청을 하나도 받지 않고, `app1` 과 `app2` 가 **모두** 죽었을 때만 응답합니다.\n\n'
     + GWCONF + ' 확인은 `docker exec cli sh -c \'for i in $(seq 20); do curl -s http://gw/; done\'` 처럼 여러 번 보내 봅니다. (채점은 `app1`·`app2` 안의 nginx 를 잠깐 껐다가 다시 켭니다.)',
     '`upstream` 블록의 `server` 줄 뒤에 매개변수를 붙여 서버마다 몫과 역할을 정할 수 있습니다. upstream 모듈 문서의 server 지시어 매개변수 목록을 보세요.',
     "cat > /srv/gw/conf.d/default.conf <<'EOF'\nupstream pool {\n    server app1 weight=3;\n    server app2 weight=1;\n    server app3 backup;\n}\nserver {\n    listen 80;\n    location / {\n        proxy_pass http://pool;\n    }\n}\nEOF\ndocker exec gw nginx -t && docker exec gw nginx -s reload\nsleep 1\ndocker exec cli sh -c 'for i in $(seq 20); do curl -s http://gw/; done' | cut -d' ' -f2 | sort | uniq -c\n\n"
     "# weight 는 라운드 로빈에서 받는 몫이다(기본 1). backup 서버는 backup 이 아닌 서버가 모두 쓸 수 없을 때만 요청을 받는다",
     INIT + "be app1 tok0; be app2 tok0; be app3 tok0; cat > /srv/gw/conf.d/default.conf <<'EOF'\nupstream pool {\n    server app1;\n    server app2;\n    server app3;\n}\nserver {\n    listen 80;\n    location / {\n        proxy_pass http://pool;\n    }\n}\nEOF\nstartgw; true",
     [OK0,
      chk('평소 40개 요청을 app1 과 app2 가 3:1 로 나누고 app3 은 받지 않는다', CK + 'RL; out=$(docker exec cli sh -c \'for i in $(seq 40); do curl -s --max-time 5 http://gw/; done\'); a1=$(echo "$out" | grep -c "name=app1 "); a2=$(echo "$out" | grep -c "name=app2 "); a3=$(echo "$out" | grep -c "name=app3 "); [ "$a1" -ge 28 ] && [ "$a1" -le 32 ] && [ "$a2" -ge 8 ] && [ "$a2" -le 12 ] && [ "$a3" = 0 ]'),
      chk('app1 과 app2 가 모두 꺼지면 app3 이 모든 요청에 200 으로 응답한다', CK + 'RL; docker exec app1 nginx -s stop >/dev/null 2>&1; docker exec app2 nginx -s stop >/dev/null 2>&1; sleep 1; out=$(docker exec cli sh -c \'for i in $(seq 10); do curl -s --max-time 5 -w " code=%{http_code}\\n" http://gw/; done\'); docker exec app1 nginx >/dev/null 2>&1; docker exec app2 nginx >/dev/null 2>&1; sleep 1; RL; [ "$(echo "$out" | grep -c "name=app3 ")" = 10 ] && [ "$(echo "$out" | grep -c "^ code=200$")" = 10 ]')])

# 2 ------------------------------------------------------------
SLOW = ("cat > /srv/slow.sh <<'EOF'\nread -r m p v\nwhile read -r l; do [ \"${#l}\" -le 1 ] && break; done\ncase \"$p\" in /report*) sleep 6;; esac\nb=\"name=$N uri=$p\"\n"
        "printf 'HTTP/1.0 200 OK\\r\\nContent-Type: text/plain\\r\\nContent-Length: %s\\r\\nConnection: close\\r\\n\\r\\n%s\\n' \"$((${#b}+1))\" \"$b\"\nEOF\n"
        "for s in s1 s2; do docker run -d --name $s --network lab -e N=$s -v /srv/slow.sh:/h.sh:ro nginx:alpine nc -ll -p 80 -e sh /h.sh >/dev/null; done\n")
b.nt('긴 리포트 요청을 처리 중인 서버는 피해 가게 하기 (least_conn)',
     '백엔드 `s1`·`s2` 는 보통 요청은 바로 답하지만 `/report` 로 시작하는 요청은 약 6초가 걸립니다. 지금 `gw` 는 둘에게 번갈아 보내기 때문에, 한 서버가 긴 리포트를 처리하는 동안에도 새 요청의 절반이 그 서버로 갑니다.\n\n'
     '**지금 처리 중인 요청이 적은 서버**로 새 요청을 보내도록 `gw` 의 upstream 을 바꾸세요. 아무 일도 없을 때는 두 서버가 모두 요청을 받아야 합니다(한 서버에 고정하는 방식은 안 됩니다).\n\n'
     + GWCONF + '\n\n직접 확인: `docker exec -d cli curl -s http://gw/report/1` 로 긴 요청을 하나 걸어 두고 바로 `docker exec cli sh -c \'for i in 1 2 3 4; do curl -s http://gw/a$i; done\'` 를 보내 어느 서버가 답하는지 봅니다.',
     'upstream 블록 맨 앞에 나누는 방식을 정하는 지시어를 한 줄 적습니다. 기본값은 라운드 로빈이고, 연결 수를 기준으로 고르는 방식이 따로 있습니다.',
     "sed -i 's/upstream pool {/upstream pool {\\n    least_conn;/' /srv/gw/conf.d/default.conf\ndocker exec gw nginx -t && docker exec gw nginx -s reload\nsleep 1\ndocker exec -d cli curl -s http://gw/report/1\nsleep 1\ndocker exec cli sh -c 'for i in 1 2 3 4; do curl -s http://gw/a$i; done'\n\n"
     "# least_conn 은 활성 연결이 가장 적은 서버를 고르고, 같으면 라운드 로빈으로 고른다. 요청마다 처리 시간이 크게 다를 때 라운드 로빈보다 고르게 부하가 간다",
     INIT + SLOW + "cat > /srv/gw/conf.d/default.conf <<'EOF'\nupstream pool {\n    server s1;\n    server s2;\n}\nserver {\n    listen 80;\n    location / {\n        proxy_pass http://pool;\n    }\n}\nEOF\nstartgw; true",
     [OK0,
      chk('한가할 때는 두 서버가 모두 요청을 받는다', CK + 'RL; out=$(docker exec cli sh -c \'for i in $(seq 10); do curl -s --max-time 5 http://gw/idle$i; done\'); echo "$out" | grep -q "name=s1 " && echo "$out" | grep -q "name=s2 "'),
      chk('긴 요청을 처리 중인 서버에는 새 요청이 가지 않는다', CK + 'RL; r=$(date +%s); docker exec -d cli curl -s --max-time 9 http://gw/report/$r; sleep 1; out=$(docker exec cli sh -c \'for i in 1 2 3 4 5 6; do curl -s --max-time 4 http://gw/q$i; done\'); n1=$(echo "$out" | grep -c "name=s1 "); n2=$(echo "$out" | grep -c "name=s2 "); { [ "$n1" = 6 ] && [ "$n2" = 0 ]; } || { [ "$n1" = 0 ] && [ "$n2" = 6 ]; }')])

# 3 ------------------------------------------------------------
b.nt('ip_hash 인데 사무실 사용자가 모두 한 서버로 몰릴 때',
     '로그인 세션을 서버 메모리에 두는 서비스라서, 같은 사용자는 늘 같은 서버로 가야 합니다. 그래서 `gw` 의 upstream 에 `ip_hash` 를 걸어 두었습니다. 그런데 사무실 사용자 16명(주소 `10.89.0.200`~`10.89.0.215`)의 요청이 **전부 `app1` 한 대**로만 가고 `app2` 는 놀고 있습니다.\n\n'
     '원인을 찾고, **같은 클라이언트 주소는 계속 같은 서버**로 가면서도 **여러 주소가 두 서버로 나뉘도록** `gw` 의 upstream 을 고치세요.\n\n'
     + GWCONF + '\n\n`cli` 에는 사무실 주소 16개가 붙어 있어서 `docker exec cli curl -s --interface 10.89.0.203 http://gw/` 처럼 보내는 주소를 골라 요청할 수 있습니다.',
     'nginx 문서에서 `ip_hash` 가 IPv4 주소의 어느 부분을 키로 쓰는지 찾아 보세요. 키로 쓸 값을 직접 정하는 다른 지시어가 upstream 모듈에 있습니다.',
     "sed -i 's/ip_hash;/hash $remote_addr;/' /srv/gw/conf.d/default.conf\ndocker exec gw nginx -t && docker exec gw nginx -s reload\nsleep 1\ndocker exec cli sh -c 'for i in $(seq 200 215); do echo \"$i $(curl -s --interface 10.89.0.$i http://gw/ | cut -d\" \" -f2)\"; done'\n\n"
     "# ip_hash 는 IPv4 주소의 앞 세 자리(/24)만 키로 쓴다. 한 사무실·한 NAT 대역 사용자는 모두 같은 키라 한 서버로 몰린다. hash $remote_addr 는 주소 전체를 키로 쓴다",
     INIT + "CLIX='--cap-add NET_ADMIN'; be app1 tok0; be app2 tok0; cat > /srv/gw/conf.d/default.conf <<'EOF'\nupstream pool {\n    ip_hash;\n    server app1;\n    server app2;\n}\nserver {\n    listen 80;\n    location / {\n        proxy_pass http://pool;\n    }\n}\nEOF\nstartgw; for i in $(seq 200 215); do docker exec cli ip addr add 10.89.0.$i/24 dev eth0; done; true",
     [OK0,
      chk('같은 클라이언트 주소는 세 번 모두 같은 서버로 간다', CK + 'RL; out=$(docker exec cli sh -c \'for k in 1 2 3; do for i in $(seq 200 215); do echo "$i $(curl -s --max-time 4 --interface 10.89.0.$i http://gw/ | cut -d" " -f2)"; done; done\'); [ "$(echo "$out" | grep -c " name=app[12]$")" = 48 ] && [ "$(echo "$out" | sort -u | wc -l)" = 16 ]'),
      chk('16개 주소가 두 서버에 나뉜다 (서버마다 4개 이상)', CK + 'out=$(docker exec cli sh -c \'for i in $(seq 200 215); do echo "$i $(curl -s --max-time 4 --interface 10.89.0.$i http://gw/ | cut -d" " -f2)"; done\'); [ "$(echo "$out" | grep -c " name=app1$")" -ge 4 ] && [ "$(echo "$out" | grep -c " name=app2$")" -ge 4 ]')])

# 4 ------------------------------------------------------------
b.nt('응답 없는 서버를 계속 기다리지 않게 하기 (max_fails, fail_timeout)',
     '`app1` 이 가끔 멈춥니다(프로세스는 살아 있지만 응답을 안 하는 상태). 그때마다 사용자 요청의 절반이 **2초씩** 걸렸다가 `app2` 의 응답을 받습니다. `gw` 는 2초 기다린 뒤 다음 서버로 넘기긴 하는데, 다음 요청에서 또 `app1` 을 시도합니다.\n\n'
     '`/srv/gw/conf.d/default.conf` 의 upstream 을 고쳐 **한 번 응답하지 않은 서버는 30초 동안 요청에서 빼 두게** 하세요. 그러면 멈춘 동안 느린 요청은 처음 한 번뿐이어야 합니다.\n\n'
     '- `proxy_connect_timeout`·`proxy_read_timeout`(2초)은 리포트 때문에 그대로 둡니다.\n- `app1` 을 설정에서 지우거나 `down` 으로 표시하지 않습니다. 멈춤이 풀리면 다시 요청을 받아야 합니다.\n\n'
     + GWCONF + ' 멈춤 재현은 `docker pause app1`, 되돌리기는 `docker unpause app1` 입니다.',
     '지금 upstream 의 `server` 줄에 붙은 매개변수가 무엇을 끄고 있는지 문서에서 확인해 보세요. 실패 몇 번에 몇 초 동안 빼 둘지를 정하는 매개변수 두 개가 짝입니다.',
     "sed -i 's/max_fails=0/max_fails=1 fail_timeout=30s/' /srv/gw/conf.d/default.conf\ndocker exec gw nginx -t && docker exec gw nginx -s reload\nsleep 1\ndocker pause app1\ndocker exec cli sh -c 'for i in 1 2 3 4 5 6; do curl -s -o /dev/null -w \"%{time_total}\\n\" http://gw/; done'\ndocker unpause app1\n\n"
     "# max_fails=0 은 실패를 세지 않아 서버를 절대 빼지 않는다. max_fails=1 fail_timeout=30s 면 한 번 실패한 서버를 30초 동안 빼 두고, 그 뒤 다시 시도한다",
     INIT + "be app1 tok0; be app2 tok0; cat > /srv/gw/conf.d/default.conf <<'EOF'\nupstream pool {\n    server app1 max_fails=0;\n    server app2 max_fails=0;\n}\nserver {\n    listen 80;\n    location / {\n        proxy_pass http://pool;\n        proxy_connect_timeout 2s;\n        proxy_read_timeout 2s;\n    }\n}\nEOF\nstartgw; true",
     [OK0,
      chk('upstream 에서 app1 을 실패 한 번에 30초 동안 빼 두고, proxy 시간 제한은 2초 그대로다', 'T=$(docker exec gw nginx -T 2>/dev/null | sed "s/#.*//"); echo "$T" | grep -Eq "^[[:space:]]*server[[:space:]]+app1([[:space:]]|;)" && ! echo "$T" | grep -Eq "^[[:space:]]*server[[:space:]]+app1[[:space:]].*(max_fails=0|[[:space:]]down)" && echo "$T" | grep -Eq "^[[:space:]]*server[[:space:]]+app1[[:space:]].*fail_timeout=30s?[[:space:];]" && echo "$T" | grep -Eq "^[[:space:]]*proxy_connect_timeout[[:space:]]+2s?;" && echo "$T" | grep -Eq "^[[:space:]]*proxy_read_timeout[[:space:]]+2s?;" && [ "$(echo "$T" | grep -Ec "^[[:space:]]*proxy_(connect|read)_timeout[[:space:]]")" = 2 ]'),
      chk('멈춘 서버가 없을 때는 app1 과 app2 가 모두 요청을 받는다', CK + 'docker unpause app1 >/dev/null 2>&1; RL; out=$(docker exec cli sh -c \'for i in $(seq 10); do curl -s --max-time 5 http://gw/; done\'); echo "$out" | grep -q "name=app1 " && echo "$out" | grep -q "name=app2 "'),
      chk('app1 이 멈춘 동안 요청이 모두 200 이고 느린 요청은 한 번 이하다', CK + 'docker unpause app1 >/dev/null 2>&1; RL; docker pause app1 >/dev/null; out=$(docker exec cli sh -c \'for i in 1 2 3 4 5 6; do sleep 0.3; curl -s -o /dev/null --max-time 5 -w "%{http_code} %{time_total}\\n" http://gw/; done\'); docker unpause app1 >/dev/null 2>&1; RL; [ "$(echo "$out" | grep -c "^200 ")" = 6 ] && [ "$(echo "$out" | awk \'$2 > 0.5\' | wc -l)" -le 1 ]')])

# 5 ------------------------------------------------------------
b.nt('배포 중 503 을 내는 서버는 건너뛰고, 넘긴 흔적을 로그에 남기기',
     '`app1` 이 배포 중이라 모든 요청에 **503** 을 돌려줍니다. 연결은 되기 때문에 `gw` 는 다음 서버로 넘기지 않고 503 을 그대로 사용자에게 보냅니다. `app2` 는 정상입니다.\n\n'
     '`/srv/gw/conf.d/default.conf` 를 고쳐 다음을 모두 만족하게 하세요.\n'
     '- 백엔드가 **503 을 주면 다음 서버**로 다시 보내, 사용자는 200 을 받는다.\n'
     '- `gw` 안의 **`/var/log/nginx/upstream.log`** 에 요청마다 한 줄씩, 요청 줄과 함께 **실제로 시도한 서버 주소들**, **각 서버의 응답 코드들**, **각 서버의 응답 시간들**을 남긴다(nginx 가 여러 서버를 시도하면 이 값들이 쉼표로 이어집니다).\n\n'
     + GWCONF + ' 로그는 `docker exec gw tail /var/log/nginx/upstream.log` 로 봅니다.',
     '다음 서버로 넘기는 조건은 `proxy_next_upstream` 에 나열합니다(기본은 `error timeout`). 로그 모양은 `http` 단계의 `log_format` 으로 정하고 `access_log 경로 이름;` 으로 씁니다. upstream 모듈 문서의 "Embedded Variables" 에 `$upstream_` 으로 시작하는 변수가 있습니다.',
     "cat > /srv/gw/conf.d/default.conf <<'EOF'\nlog_format up '$remote_addr \"$request\" $status up=$upstream_addr ups=$upstream_status urt=$upstream_response_time rt=$request_time';\nupstream pool {\n    server app1;\n    server app2;\n}\nserver {\n    listen 80;\n    access_log /var/log/nginx/upstream.log up;\n    location / {\n        proxy_pass http://pool;\n        proxy_next_upstream error timeout http_503;\n    }\n}\nEOF\ndocker exec gw nginx -t && docker exec gw nginx -s reload\nsleep 1\ndocker exec cli sh -c 'for i in 1 2 3 4; do curl -s http://gw/; done'\ndocker exec gw tail -4 /var/log/nginx/upstream.log\n\n"
     "# http_503 을 넣으면 503 응답도 실패로 보고 다음 서버에 다시 보낸다(POST 같은 비멱등 요청은 non_idempotent 를 따로 적지 않으면 다시 보내지 않는다).\n# $upstream_addr·$upstream_status·$upstream_response_time 은 시도한 서버마다 값을 쉼표로 이어 적어, 어느 서버가 실패했는지 한 줄로 보인다",
     INIT + "be app1 tok0; be app2 tok0; printf 'server {\\n    listen 80;\\n    default_type text/plain;\\n    location / { return 503 \"deploying name=app1\\\\n\"; }\\n}\\n' > /srv/be/app1/default.conf; docker exec app1 nginx -s reload >/dev/null 2>&1; "
     "cat > /srv/gw/conf.d/default.conf <<'EOF'\nupstream pool {\n    server app1;\n    server app2;\n}\nserver {\n    listen 80;\n    location / {\n        proxy_pass http://pool;\n    }\n}\nEOF\nstartgw; true",
     [OK0,
      chk('app1 이 503 을 줘도 사용자 요청 10개가 모두 app2 의 200 응답을 받는다', CK + 'RL; out=$(docker exec cli sh -c \'for i in $(seq 10); do curl -s --max-time 5 -w " code=%{http_code}\\n" http://gw/; done\'); [ "$(echo "$out" | grep -c "name=app2 ")" = 10 ] && [ "$(echo "$out" | grep -c "^ code=200$")" = 10 ]'),
      chk('upstream.log 의 한 줄에 시도한 두 서버 주소, 503 과 200, 두 응답 시간이 남는다', CK + 'RL; ip() { docker inspect -f "{{range .NetworkSettings.Networks}}{{.IPAddress}}{{end}}" $1; }; i1=$(ip app1); i2=$(ip app2); r=u$(date +%s%N); Q -o /dev/null http://gw/$r-a; Q -o /dev/null http://gw/$r-b; sleep 0.5; [ -n "$i1" ] && docker exec gw cat /var/log/nginx/upstream.log 2>/dev/null | grep -F "/$r-" | grep -F "$i1:80, $i2:80" | grep -F "503, 200" | grep -qE "[0-9]\\.[0-9]{3}, [0-9]+\\.[0-9]{3}"')])

# 6 ------------------------------------------------------------
b.nt('keepalive 를 적었는데 백엔드 연결이 재사용되지 않을 때',
     '요청마다 `gw` 가 백엔드에 새 TCP 연결을 맺느라 백엔드의 연결 수가 치솟습니다. 그래서 누군가 upstream 에 `keepalive 16;` 을 넣었는데 달라진 것이 없습니다.\n\n'
     '백엔드 응답의 `conn=` 은 백엔드가 매긴 연결 번호, `creq=` 는 **그 연결로 받은 몇 번째 요청인지**입니다. 지금은 요청을 아무리 보내도 `creq=1` 입니다. `gw` → 백엔드 연결이 **재사용되도록** `/srv/gw/conf.d/default.conf` 를 고치세요.\n\n'
     + GWCONF + ' 확인: `docker exec cli sh -c \'for i in 1 2 3 4 5 6; do curl -s http://gw/; done\'`',
     'upstream 의 `keepalive` 문서 예시를 끝까지 읽어 보세요. nginx 1.26 이 백엔드에 보내는 HTTP 버전의 기본값과, 백엔드에 넘기는 `Connection` 헤더 값이 연결을 닫게 만듭니다.',
     "sed -i 's#proxy_pass http://pool;#proxy_pass http://pool;\\n        proxy_http_version 1.1;\\n        proxy_set_header Connection \"\";#' /srv/gw/conf.d/default.conf\ndocker exec gw nginx -t && docker exec gw nginx -s reload\nsleep 1\ndocker exec cli sh -c 'for i in 1 2 3 4 5 6; do curl -s http://gw/; done'\n\n"
     "# nginx 1.26 은 백엔드에 HTTP/1.0 과 Connection: close 를 보내므로 keepalive 만으로는 연결을 매번 닫는다. HTTP/1.1 로 바꾸고 Connection 헤더를 비워야 연결이 풀에 남는다",
     INIT + "be app1 tok0; be app2 tok0; cat > /srv/gw/conf.d/default.conf <<'EOF'\nupstream pool {\n    server app1;\n    server app2;\n    keepalive 16;\n}\nserver {\n    listen 80;\n    location / {\n        proxy_pass http://pool;\n    }\n}\nEOF\nstartgw; true",
     [OK0,
      chk('요청 10개가 두 백엔드로 나뉘어 모두 응답된다', CK + 'RL; out=$(docker exec cli sh -c \'for i in $(seq 10); do curl -s --max-time 5 http://gw/; done\'); [ "$(echo "$out" | grep -c "name=app")" = 10 ] && echo "$out" | grep -q "name=app1 " && echo "$out" | grep -q "name=app2 "'),
      chk('백엔드 연결 하나로 요청을 세 번 이상 받는다', CK + 'RL; out=$(docker exec cli sh -c \'for i in $(seq 8); do curl -s --max-time 5 http://gw/; done\'); m=$(echo "$out" | sed -n "s/.* creq=\\([0-9]*\\) .*/\\1/p" | sort -n | tail -1); [ -n "$m" ] && [ "$m" -ge 3 ]')])

# 7 (choice) ---------------------------------------------------
b.choice('reload 하는 순간 처리 중이던 긴 요청',
         '`gw` 가 6초 걸리는 리포트 요청을 처리하는 중에, 운영자가 upstream 의 서버 목록을 바꾸고(문법 검사 통과) `nginx -s reload` 를 실행했습니다. 그 리포트 요청은 어떻게 될까요?',
         'reload 뒤에 옛 worker 프로세스와 새 worker 프로세스가 각각 무엇을 하는지 생각해 보세요.',
         ['옛 worker 가 이 요청을 끝까지 처리해 응답한 뒤 종료하고, 새 연결은 새 worker 가 받는다',
          '모든 worker 가 즉시 다시 시작되어 이 요청은 끊기고, 클라이언트가 처음부터 요청을 다시 보내야 한다',
          '새 worker 가 이 요청을 넘겨받아, 바뀐 서버 목록의 첫 서버에 처음부터 다시 보내서 응답을 돌려준다',
          '마스터 프로세스가 이 요청이 끝날 때까지 reload 를 미뤘다가, 끝나는 순간 새 설정으로 바꿔 적용한다'], 0,
         'reload 는 마스터가 새 설정으로 새 worker 를 띄우고, 옛 worker 에게 "새 연결은 받지 말고 처리 중인 요청은 끝낸 뒤 나가라"고 알립니다. 그래서 진행 중인 리포트는 옛 설정 그대로 끝나고, reload 직후의 새 요청은 새 서버 목록을 씁니다. 요청이 넘겨지거나 다시 보내지지 않고, reload 자체가 미뤄지지도 않습니다. 긴 연결(WebSocket 등)이 많으면 옛 worker 가 오래 남아 `ps` 에 "worker process is shutting down" 이 보입니다.')

# 8 (fill) -----------------------------------------------------
b.fill('캐시 서버를 한 대 더해도 대부분 URL 이 원래 서버에 남게',
       '같은 URL 은 같은 캐시 서버로 보내려고 `hash $request_uri;` 를 쓰고 있습니다. 그런데 서버를 한 대 더하자 거의 모든 URL 의 담당 서버가 바뀌어 캐시가 한꺼번에 비었습니다. 서버를 더하거나 빼도 **일부 키만** 옮겨 가게 하는 매개변수를 빈칸에 고르세요.',
       '키를 원 위에 놓고 가까운 서버에 배정하는 방식(ketama)을 켜는 낱말입니다.',
       'upstream cache_pool {\n    hash $request_uri {0};\n    server cache1;\n    server cache2;\n    server cache3;\n}', ['consistent', 'sticky', 'persistent', 'stable'], [0],
       '`hash ... consistent` 는 ketama 일관 해싱을 써서 서버를 더하거나 뺄 때 그 서버 몫의 키만 옮겨 갑니다. 이 매개변수가 없으면 키를 서버 수로 나눈 나머지처럼 배정해 서버 수가 바뀌면 대부분의 키가 다른 서버로 갑니다. `sticky` 는 nginx 상용판(Plus)의 별도 지시어이고, `persistent`·`stable` 은 hash 의 매개변수가 아닙니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import plain
plain(b, {
    1: '''# app1 은 3, app2 는 1 의 몫으로 받고, app3 은 둘 다 안 될 때만 받는다
```edit /srv/gw/conf.d/default.conf
 upstream pool {
-    server app1;
-    server app2;
-    server app3;
+    server app1 weight=3;
+    server app2 weight=1;
+    server app3 backup;
 }
```

docker exec gw nginx -t && docker exec gw nginx -s reload
sleep 1; docker exec cli sh -c 'for i in $(seq 20); do curl -s http://gw/; done' | cut -d' ' -f2 | sort | uniq -c

# weight 는 라운드 로빈에서 받는 몫이다(기본 1). backup 서버는 backup 이 아닌 서버가 모두 쓸 수 없을 때만 요청을 받는다''',
    2: '''# 지금 처리 중인 연결이 가장 적은 서버로 보낸다
```edit /srv/gw/conf.d/default.conf
 upstream pool {
+    least_conn;
     server s1;
```

docker exec gw nginx -t && docker exec gw nginx -s reload
sleep 1; docker exec -d cli curl -s http://gw/report/1
sleep 1; docker exec cli sh -c 'for i in 1 2 3 4; do curl -s http://gw/a$i; done'

# least_conn 은 활성 연결이 가장 적은 서버를 고르고, 같으면 라운드 로빈으로 고른다. 요청마다 처리 시간이 크게 다를 때 라운드 로빈보다 고르게 부하가 간다''',
    3: '''# ip_hash 는 주소의 앞 세 자리만 봐서 한 사무실이 모두 같은 서버로 간다. 주소 전체를 보게 한다
```edit /srv/gw/conf.d/default.conf
 upstream pool {
-    ip_hash;
+    hash $remote_addr;
     server app1;
```

docker exec gw nginx -t && docker exec gw nginx -s reload
sleep 1; docker exec cli sh -c 'for i in $(seq 200 215); do echo "$i $(curl -s --interface 10.89.0.$i http://gw/ | cut -d" " -f2)"; done'

# ip_hash 는 IPv4 주소의 앞 세 자리(/24)만 키로 쓴다. 한 사무실·한 NAT 대역 사용자는 모두 같은 키라 한 서버로 몰린다. hash $remote_addr 는 주소 전체를 키로 쓴다''',
    4: '''# 한 번 실패하면 30초 동안 그 서버를 뺀다. 0 은 실패를 세지 않는다는 뜻이다
```edit /srv/gw/conf.d/default.conf
 upstream pool {
-    server app1 max_fails=0;
-    server app2 max_fails=0;
+    server app1 max_fails=1 fail_timeout=30s;
+    server app2 max_fails=1 fail_timeout=30s;
 }
```

docker exec gw nginx -t && docker exec gw nginx -s reload
sleep 2; docker pause app1; docker exec cli sh -c 'for i in 1 2 3 4 5 6; do curl -s -o /dev/null -w "%{time_total}\\n" http://gw/; done'; docker unpause app1    # 한 번만 느리다

# max_fails=0 은 실패를 세지 않아 서버를 절대 빼지 않는다. max_fails=1 fail_timeout=30s 면 한 번 실패한 서버를 30초 동안 빼 두고, 그 뒤 다시 시도한다''',
    5: '''# 뒤 서버 주소(up)와 뒤 서버가 준 코드(ups)까지 남기는 로그 모양을 하나 만든다
```edit /srv/gw/conf.d/default.conf
+log_format up '$remote_addr "$request" $status up=$upstream_addr ups=$upstream_status urt=$upstream_response_time rt=$request_time';
 upstream pool {
```

# 그 모양으로 로그를 남기고, 503 을 받아도 다음 서버로 넘긴다
```edit /srv/gw/conf.d/default.conf
     listen 80;
+    access_log /var/log/nginx/upstream.log up;
     location / {
         proxy_pass http://pool;
+        proxy_next_upstream error timeout http_503;
     }
```

docker exec gw nginx -t && docker exec gw nginx -s reload
sleep 1; docker exec cli sh -c 'for i in 1 2 3 4; do curl -s http://gw/; done'
docker exec gw tail -4 /var/log/nginx/upstream.log

# http_503 을 넣으면 503 응답도 실패로 보고 다음 서버에 다시 보낸다(POST 같은 비멱등 요청은 non_idempotent 를 따로 적지 않으면 다시 보내지 않는다).
# $upstream_addr·$upstream_status·$upstream_response_time 은 시도한 서버마다 값을 쉼표로 이어 적어, 어느 서버가 실패했는지 한 줄로 보인다''',
    6: '''# 뒤 서버와 연결을 이어 쓰려면 HTTP/1.1 로 말하고, 기본으로 붙는 Connection: close 를 비워야 한다
```edit /srv/gw/conf.d/default.conf
         proxy_pass http://pool;
+        proxy_http_version 1.1;
+        proxy_set_header Connection "";
     }
```

docker exec gw nginx -t && docker exec gw nginx -s reload
sleep 1; docker exec cli sh -c 'for i in 1 2 3 4 5 6; do curl -s http://gw/; done'

# nginx 1.26 은 백엔드에 HTTP/1.0 과 Connection: close 를 보내므로 keepalive 만으로는 연결을 매번 닫는다. HTTP/1.1 로 바꾸고 Connection 헤더를 비워야 연결이 풀에 남는다'''
})

if __name__ == '__main__':
    preview(b)
