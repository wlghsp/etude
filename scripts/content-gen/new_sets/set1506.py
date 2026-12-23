import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1506: 로드밸런서 단원 143(장애 대응) 실습 — 단원 143, 세트 1497(HAProxy 장애 손연습 3) 뒤에 둔다. 실습 5개 + 객관식 1 + 빈칸 1(실습 71%).
# 근거: 2026-12-22 조정자 배정(로드밸런서 분야, 1451·1473·1497 과 다른 장애). 단원 143 의 Nginx 장애는 1473 하나(이름 풀기·location·proxy_pass 경로·worker_connections·499/504)뿐이다.
# 샌드박스 docker(dind): 게이트웨이 gw 는 nginx:1.26-alpine, 백엔드는 nginx:alpine 과 nginx:alpine 의 busybox nc 로 만든 서버(느린 서버·끝없는 이벤트 스트림).
#   두 이미지 모두 backend/docker/quest-images.txt 에 있다. 소켓 상태는 gw 안의 busybox netstat 으로 본다(dind 호스트에는 ss 가 없다).
# 비교한 세트: 1473(resolver·정규식 location·proxy_pass 끝 슬래시·worker_connections·499/504·proxy_ignore_client_abort), 766(502/504 를 error 로그로·nginx -t·413),
#   1460(weight·max_fails·next_upstream 503·upstream 로그 형식·keepalive 를 적고 proxy_http_version 을 빠뜨림·reload 중 요청 퀴즈), 1461(limit·cache·WebSocket·큰 헤더),
#   1485(POST 재시도·tries·least_conn 과 keepalive 순서), 98·1226·1451·1497(HAProxy 장애: hard-stop-after·init-addr·maxconn 등).
# 새 각도: 1) 로그 돌리기 뒤 지운 파일에 계속 쓰는 nginx(reopen 과 돌리기 스크립트 고치기), 2) 옮긴 캐시 디스크 권한 때문에 느린 손님만 큰 파일이 끊김(proxy_temp),
#   3) 4대 중 하나만 느린 서버를 upstream_addr·upstream_response_time 로그로 찾아 빼기, 4) 출발 포트가 TIME_WAIT 로 바닥나 502(99: Address not available, netstat 으로 진단,
#   1460:6 과 반대로 proxy_http_version 1.1 은 있고 keepalive 가 없음), 5) 다시 읽을 때마다 긴 스트림 때문에 옛 worker 가 남음(worker_shutdown_timeout, nginx.conf 의 main 문맥).
#   퀴즈: TIME_WAIT 은 먼저 닫는 쪽에 남는다(객관식), 로그 파일을 다시 여는 신호(빈칸).
# 실측(2026-12-22, nginx 1.26.3): /var/cache/nginx 가 root 700 이면 빠른 손님은 다 받고 --limit-rate 1M 손님은 1.6MB 에서 끊김(curl 18, "proxy_temp ... (13: Permission denied)").
#   커널 소켓 버퍼가 크면 3MB 가 버퍼에 다 들어가 임시 파일을 안 써 무행동이 통과했다(2회째 verify) → 2번은 gw wmem·cli rmem 을 256KB 로 묶는다.
#   포트 범위 200개(40000-40199)에서 proxy_http_version 1.1 + keepalive 없음은 범위를 다 쓴 뒤의 요청부터 502, gw 쪽 TIME_WAIT 가 범위만큼. worker_shutdown_timeout 을 conf.d 에 적으면 "not allowed here".


def put(path, text):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"


LIB = r'''
be() { docker run -d --name $1 --network lab -v /srv/be/$1:/etc/nginx/conf.d $2 nginx:alpine sh -c 'nginx; exec sleep 7200' >/dev/null; }
echo_be() { mkdir -p /srv/be/$1; printf 'server {\n    listen 80;\n    default_type text/plain;\n    location / { return 200 "name=%s uri=$request_uri\\n"; }\n}\n' "$1" > /srv/be/$1/default.conf; be $1; }
nb() { docker run -d --name $1 --network lab -e N=$1 -e "SLOW=$2" -v /srv/lab/h.sh:/h.sh:ro nginx:alpine nc -ll -p 80 -e sh /h.sh >/dev/null; }
startgw() { docker run -d --name gw --network lab "$@" -v /srv/gw/conf.d:/etc/nginx/conf.d nginx:1.26-alpine >/dev/null; docker run -d --name cli --network lab --entrypoint sleep nginx:alpine 7200 >/dev/null; for i in $(seq 40); do docker exec cli curl -s -o /dev/null --max-time 3 http://gw/ && break; sleep 0.5; done; docker inspect -f '{{.State.StartedAt}}' gw > /var/lib/gwstate; }
'''

H_SH = r'''read -r m p v
while read -r l; do [ "${#l}" -le 1 ] && break; done
case "$p" in /events*)
  printf 'HTTP/1.0 200 OK\r\nContent-Type: text/event-stream\r\n\r\n'
  i=0; while :; do printf 'data: %s %s\n\n' "$N" "$i" || exit 0; i=$((i+1)); sleep 1; done;;
esac
[ -n "$SLOW" ] && sleep "$SLOW"
b="name=$N uri=$p"
printf 'HTTP/1.0 200 OK\r\nContent-Type: text/plain\r\nContent-Length: %s\r\nConnection: close\r\n\r\n%s\n' "$((${#b}+1))" "$b"
'''

INIT = ("docker rm -f $(docker ps -aq) >/dev/null 2>&1; docker network rm lab >/dev/null 2>&1; rm -rf /srv/gw /srv/be /srv/lab /var/lib/gwstate /var/lib/.lab*; "
        "for i in nginx:alpine nginx:1.26-alpine; do docker image inspect $i >/dev/null 2>&1 || docker pull -q $i >/dev/null 2>&1; done; "
        "docker network create lab >/dev/null; mkdir -p /srv/gw/conf.d /srv/lab; " + put('/srv/lab/h.sh', H_SH) + "; " + LIB)

CK = r'''Q() { docker exec cli curl -s --max-time 8 "$@"; }; '''
NGT = 'docker exec gw nginx -t >/dev/null 2>&1'
STAY = '[ "$(docker inspect -f \'{{.State.Running}}\' gw 2>/dev/null)" = true ] && [ "$(docker inspect -f \'{{.State.StartedAt}}\' gw)" = "$(cat /var/lib/gwstate 2>/dev/null)" ]'
OK0 = chk('설정 문법이 올바르고 gw 가 지워지거나 다시 시작되지 않았다', NGT + ' && ' + STAY)
GWCONF = ('`gw` 의 사이트 설정은 호스트의 `/srv/gw/conf.d/default.conf` 입니다(컨테이너 안 `/etc/nginx/conf.d`). '
          '반영은 `gw` 를 지우거나 다시 만들지 말고 `docker exec gw nginx -t` 로 검사한 뒤 `docker exec gw nginx -s reload` 로 합니다. 시험은 `docker exec cli curl ...` 로 합니다.')
RELOAD = "docker exec gw nginx -t && docker exec gw nginx -s reload\nsleep 1\n"
NOTRUN = "! docker exec gw nginx -T 2>/dev/null | sed 's/#.*//' | grep -Eq "

b = SetBuilder(1506, 'Nginx 장애 손연습 2: 지운 로그에 계속 쓸 때, 느린 손님만 끊기는 큰 파일, 4대 중 하나만 느린 서버, 출발 포트가 바닥난 502, 다시 읽어도 안 끝나는 옛 worker',
               '진짜 nginx 게이트웨이에서 운영 중에 겪는 장애를 재현하고 고칩니다. 로그를 돌린 뒤에도 지운 파일에 계속 써서 디스크가 줄지 않는 일, '
               '캐시 디스크를 옮긴 뒤 느린 손님만 큰 파일이 중간에 끊기는 일, 여러 서버 가운데 하나만 느린 것을 로그로 찾아 빼는 일, '
               '뒤 서버로 가는 연결이 TIME_WAIT 로 출발 포트를 다 써 502 가 나는 일, 긴 스트림 때문에 다시 읽을 때마다 옛 worker 가 쌓이는 일을 다룹니다.',
               'docker', '로드밸런서', 143, 98, '🚑',
               [{"title": "Nginx 제어 신호(reopen·reload)", "url": "https://nginx.org/en/docs/control.html"},
                {"title": "Nginx proxy_temp_path·proxy_max_temp_file_size", "url": "https://nginx.org/en/docs/http/ngx_http_proxy_module.html#proxy_temp_path"},
                {"title": "Nginx upstream 변수($upstream_addr 등)", "url": "https://nginx.org/en/docs/http/ngx_http_upstream_module.html#variables"},
                {"title": "Nginx upstream keepalive", "url": "https://nginx.org/en/docs/http/ngx_http_upstream_module.html#keepalive"},
                {"title": "Nginx worker_shutdown_timeout", "url": "https://nginx.org/en/docs/ngx_core_module.html#worker_shutdown_timeout"}], 1506)
b.use_case = 'Nginx 게이트웨이에서 디스크·권한·느린 서버·소켓 상태·옛 worker 때문에 생긴 장애를 로그와 프로세스·소켓 상태로 가르고, 게이트웨이를 다시 만들지 않고 고칠 때 써요.'

# ---------- 1 지운 로그 파일에 계속 쓰기
GW1 = ("upstream web { server web:80; }\n\nlog_format brief '$remote_addr [$time_local] \"$request\" $status $body_bytes_sent';\n\n"
       "server {\n    listen 80;\n    access_log /var/log/nginx/app.log brief;\n    location / {\n        proxy_pass http://web;\n    }\n}\n")
ROT = ("#!/bin/sh\n# 매일 밤 cron 이 돌리는 gw 접속 로그 돌리기\ndocker exec gw sh -c 'cd /var/log/nginx && mv app.log app.log.1 && gzip -f app.log.1'\n")
FDDEL = "docker exec gw sh -c 'for p in /proc/[0-9]*; do ls -l $p/fd 2>/dev/null; done' | grep 'app.log' | grep -c deleted"
b.nt('로그를 돌렸는데 디스크가 줄지 않고 새 로그도 안 생긴다',
     '`gw` 는 접속 로그를 컨테이너 안 `/var/log/nginx/app.log` 에 씁니다. 지난밤 cron 이 로그 돌리기 스크립트 `/srv/lab/rotate-gw-log.sh` 를 돌린 뒤로 이상합니다.\n'
     '- `docker exec gw ls -l /var/log/nginx/` 에 `app.log` 가 없고 `app.log.1.gz` 만 있습니다. 새 요청이 어디에도 남지 않는 것처럼 보입니다.\n'
     '- 큰 로그를 압축해 지웠는데 디스크(`docker exec gw df -h /`) 사용량이 줄지 않습니다.\n\n'
     '`gw` 를 다시 시작하지 않고 고치세요.\n'
     '1. 지금 바로 새 요청이 `app.log` 에 쌓이고, 지운 파일을 붙잡은 프로세스가 없게 한다(압축본 `app.log.1.gz` 는 지우지 않는다).\n'
     '2. 오늘 밤에도 같은 일이 없도록 `/srv/lab/rotate-gw-log.sh` 를 고친다. 채점이 이 스크립트를 한 번 돌려 봅니다. 돌리기 전에 쌓인 줄은 압축본에, 돌린 뒤의 요청은 새 `app.log` 에 있어야 합니다.\n\n'
     + GWCONF,
     '파일을 지워도 열어 둔 프로세스가 있으면 공간이 돌아오지 않습니다. 프로세스가 연 파일은 `/proc/PID/fd` 에 링크로 보이고, 지운 파일은 끝에 `(deleted)` 가 붙습니다. '
     'nginx 에는 설정을 다시 읽지 않고 로그 파일만 다시 여는 신호가 있습니다. 스크립트에서는 파일을 옮긴 뒤 압축하기 전에 그 일을 해야 합니다.',
     "docker exec gw sh -c 'ls -l /proc/[0-9]*/fd 2>/dev/null' | grep deleted     # app.log.1 (deleted) 를 nginx 가 붙잡고 있음\n"
     "docker exec gw nginx -s reopen\nsleep 1\ndocker exec cli curl -s -o /dev/null http://gw/after; docker exec gw tail -1 /var/log/nginx/app.log\n"
     "cat > /srv/lab/rotate-gw-log.sh <<'EOF'\n#!/bin/sh\n# 매일 밤 cron 이 돌리는 gw 접속 로그 돌리기\n"
     "docker exec gw sh -c 'cd /var/log/nginx && mv app.log app.log.1 && nginx -s reopen && sleep 1 && gzip -f app.log.1'\nEOF\n\n"
     "# mv 는 이름만 바꾸므로 nginx 는 같은 파일(app.log.1)에 계속 쓴다. gzip 이 그 파일을 지우면 nginx 는 지운 파일에 써서 공간이 돌아오지 않는다\n"
     "# reopen(USR1)은 master 가 로그를 새로 열고 worker 에 알린다. 옮긴 뒤·압축하기 전에 보내야 압축본에 줄이 빠지지 않는다",
     INIT + "echo_be web; " + put('/srv/gw/conf.d/default.conf', GW1) + "; startgw; " + put('/srv/lab/rotate-gw-log.sh', ROT) + "; chmod 755 /srv/lab/rotate-gw-log.sh; "
     "docker exec cli sh -c 'for i in $(seq 30); do curl -s -o /dev/null http://gw/page/$i; done'; "
     "docker exec gw sh -c 'yes \"10.0.0.9 [21/Dec/2026:03:00:00 +0000] \\\"GET /batch/export HTTP/1.1\\\" 200 5120\" | head -c 30000000 >> /var/log/nginx/app.log'; "
     "/srv/lab/rotate-gw-log.sh; docker exec cli curl -s -o /dev/null http://gw/lost; true",
     [OK0,
      chk('지운 로그 파일을 붙잡은 nginx 프로세스가 없다', '[ "$(' + FDDEL + ')" = 0 ]'),
      chk('새 요청이 app.log 에 쌓인다',
          't=n$(od -An -N4 -tu4 /dev/urandom | tr -d " "); docker exec cli curl -s -o /dev/null http://gw/$t; sleep 0.3; docker exec gw grep -q "GET /$t " /var/log/nginx/app.log'),
      chk('돌리기 스크립트를 돌리면 앞 줄은 압축본에, 뒤 요청은 새 app.log 에 있고 지운 파일을 붙잡지 않는다',
          'a=a$(od -An -N4 -tu4 /dev/urandom | tr -d " "); z=z$(od -An -N4 -tu4 /dev/urandom | tr -d " "); docker exec cli curl -s -o /dev/null http://gw/$a; sleep 0.3; '
          '/srv/lab/rotate-gw-log.sh >/dev/null 2>&1; docker exec cli curl -s -o /dev/null http://gw/$z; sleep 0.3; '
          'docker exec gw sh -c "zcat /var/log/nginx/app.log.1.gz" | grep -q "GET /$a " && docker exec gw grep -q "GET /$z " /var/log/nginx/app.log && '
          '! docker exec gw grep -q "GET /$a " /var/log/nginx/app.log && [ "$(' + FDDEL + ')" = 0 ]')])

# ---------- 2 옮긴 캐시 디스크 권한
GW2 = ("upstream files { server files:80; }\n\n"
       "server {\n    listen 80;\n    location /files/ {\n        proxy_pass http://files/;\n    }\n}\n")
DL = 'docker exec cli curl -s --max-time 12 --limit-rate 1M -o /tmp/dl.bin -w "%{http_code} %{size_download}" http://gw/files/big.bin; echo " rc=$?"'
b.nt('캐시 디스크를 옮긴 뒤 모바일 손님만 큰 파일이 중간에 끊긴다',
     '어제 `gw` 의 `/var/cache/nginx` 를 새 디스크(호스트 `/srv/gw/cache`)로 옮겼습니다. 그 뒤로 **모바일(느린 회선) 손님만** 설치 파일 `/files/big.bin`(약 3 MB)이 중간에 끊겨 받다 만 파일이 됩니다. '
     '사무실 PC 처럼 빠른 손님은 문제없이 받습니다.\n\n'
     '재현(느린 손님 흉내): `docker exec cli curl -s --limit-rate 1M -o /tmp/dl.bin -w "%{http_code} %{size_download}\\n" http://gw/files/big.bin`\n\n'
     '원인을 찾아 느린 손님도 끝까지 받게 고치세요. `gw` 를 다시 만들지 마세요. 그리고 **응답 버퍼링을 끄거나 임시 파일을 못 쓰게 하는 것으로 피하지 마세요** '
     '(그러면 느린 손님이 뒤 서버 연결을 오래 붙잡습니다).\n\n' + GWCONF,
     '`docker logs gw` 의 `crit` 줄을 보세요. nginx 는 뒤 서버가 손님보다 빨리 보내 메모리 버퍼가 차면 나머지를 임시 파일에 적어 둡니다. 그 폴더를 누가 만들었고 worker 는 어떤 사용자로 도는지 '
     '(`docker exec gw ps -o user,args`), 그리고 그 폴더까지 가는 길의 권한(`ls -ld /srv/gw/cache /srv/gw/cache/*`)을 견줘 보세요.',
     "docker logs gw 2>&1 | grep -m1 proxy_temp      # open() \"/var/cache/nginx/proxy_temp/...\" failed (13: Permission denied)\n"
     "ls -ld /srv/gw/cache /srv/gw/cache/*            # 위 폴더가 root 700 이라 worker(nginx, uid 101)가 들어가지 못한다\n"
     "chmod 755 /srv/gw/cache\n"
     "docker exec cli curl -s --limit-rate 1M -o /tmp/dl.bin -w '%{http_code} %{size_download}\\n' http://gw/files/big.bin\n\n"
     "# 빠른 손님은 메모리 버퍼만으로 끝나 임시 파일을 쓰지 않아 멀쩡하다. 느린 손님일 때만 임시 파일을 열다 실패해 연결을 끊는다\n"
     "# 임시 폴더는 master(root)가 만들고 worker 사용자에게 넘긴다. 그 위 폴더를 worker 가 지나갈 수 없으면 안쪽 폴더 권한이 맞아도 열 수 없다",
     INIT + "mkdir -p /srv/be/files/html /srv/gw/cache; chmod 700 /srv/gw/cache; head -c 3000000 /dev/urandom > /srv/be/files/html/big.bin; "
     "docker run -d --name files --network lab -v /srv/be/files/html:/usr/share/nginx/html:ro nginx:alpine >/dev/null; "
     + put('/srv/gw/conf.d/default.conf', GW2) + "; startgw -v /srv/gw/cache:/var/cache/nginx --sysctl 'net.ipv4.tcp_wmem=4096 16384 262144'; "
     # 커널 소켓 버퍼가 크면(rmem 최대 32MB 등) 3MB 가 버퍼에 다 들어가 임시 파일 없이 통과해 버린다(verify 에서 무행동 통과 1회). 두 쪽 버퍼를 256KB 로 묶는다
     "docker rm -f cli >/dev/null; docker run -d --name cli --network lab --sysctl 'net.ipv4.tcp_rmem=4096 65536 262144' --entrypoint sleep nginx:alpine 7200 >/dev/null; "
     + DL + " >/dev/null; true",
     [OK0,
      chk('느린 손님도 큰 파일을 끝까지 받고 내용이 같다',
          'r=$(' + DL + '); echo "$r"; [ "$r" = "200 3000000 rc=0" ] && [ "$(docker exec cli md5sum /tmp/dl.bin | cut -d" " -f1)" = "$(md5sum < /srv/be/files/html/big.bin | cut -d" " -f1)" ]'),
      chk('worker 사용자가 임시 파일 폴더에 실제로 쓸 수 있다',
          'p=$(docker exec gw nginx -T 2>/dev/null | sed "s/#.*//" | awk \'$1 == "proxy_temp_path" {sub(";", "", $2); print $2; exit}\'); p=${p:-/var/cache/nginx/proxy_temp}; '
          'u=$(docker exec gw ps -o user,args | awk \'/[w]orker process/ {print $1; exit}\'); echo "$u -> $p"; [ -n "$u" ] && [ "$u" != root ] && '
          'docker exec -u "$u" gw sh -c "f=$p/.wtest\\$\\$; : > \\$f && rm -f \\$f"'),
      chk('응답 버퍼링과 임시 파일 쓰기를 끄지 않았다',
          NOTRUN + '"proxy_buffering[[:space:]]+off|proxy_max_temp_file_size[[:space:]]+0[^0-9]|X-Accel-Buffering" && ! grep -rq "X-Accel-Buffering" /srv/be/files 2>/dev/null')])

# ---------- 3 4대 중 하나만 느린 서버
GW3 = ("upstream shop {\n    server b1:80;\n    server b2:80;\n    server b3:80;\n    server b4:80;\n}\n\n"
       "log_format timing '$remote_addr \"$request\" $status up=$upstream_addr urt=$upstream_response_time rt=$request_time';\n\n"
       "server {\n    listen 80;\n    access_log /var/log/nginx/timing.log timing;\n    location / {\n        proxy_pass http://shop;\n    }\n}\n")
b.nt('4대 가운데 하나만 느린 서버를 로그로 찾아 빼기',
     '쇼핑 API 는 `shop` upstream 의 네 서버(b1~b4)가 돌아가며 받습니다. 요즘 응답이 **가끔** 1초 넘게 걸린다는 불만이 들어옵니다. 다른 요청은 0.01초 안팎입니다.\n\n'
     '`gw` 의 `/var/log/nginx/timing.log`(`docker exec gw cat /var/log/nginx/timing.log`)에 요청마다 `up=`(받은 서버 주소), `urt=`(서버 응답 시간), `rt=`(전체 시간)가 남아 있습니다. '
     '**느린 서버 하나를 찾아 `gw` 가 그 서버로 보내지 않게** 하세요. 나머지 셋은 계속 나눠 받아야 합니다.\n\n'
     '느린 서버 컨테이너는 다른 팀이 원인을 조사해야 하니 **끄거나 지우지 마세요**.\n\n' + GWCONF,
     '로그의 `up=` 은 이름이 아니라 IP 주소입니다. 느린 줄의 주소를 모아 본 뒤 `docker inspect -f \'{{.Name}} {{range .NetworkSettings.Networks}}{{.IPAddress}}{{end}}\' $(docker ps -q)` 로 컨테이너 이름과 짝지어 보세요. '
     'upstream 의 server 줄에는 그 서버를 쓰지 않게 하는 표시를 붙일 수 있습니다.',
     "docker exec gw awk '{split($6, u, \"=\"); split($7, t, \"=\"); s[u[2]] += t[2]; n[u[2]]++} END {for (a in s) printf \"%s %.3f\\n\", a, s[a] / n[a]}' /var/log/nginx/timing.log\n"
     "slowip=$(docker exec gw awk '{split($6, u, \"=\"); split($7, t, \"=\"); if (t[2] > 0.5) print u[2]}' /var/log/nginx/timing.log | sort | uniq -c | sort -rn | awk 'NR == 1 {print $2}' | cut -d: -f1)\n"
     "slow=$(docker inspect -f '{{.Name}} {{range .NetworkSettings.Networks}}{{.IPAddress}}{{end}}' $(docker ps -q) | awk -v ip=$slowip '$2 == ip {print substr($1, 2)}')\n"
     "echo $slowip $slow\nsed -i \"s/server $slow:80;/server $slow:80 down;/\" /srv/gw/conf.d/default.conf\n" + RELOAD +
     "for i in $(seq 8); do docker exec cli curl -s -o /dev/null -w '%{time_total}\\n' http://gw/item/$i; done\n\n"
     "# 고르게 돌려 받는 upstream 에서는 느린 서버 하나가 요청 n 개 중 1/n 만 느리게 만든다. 평균만 보면 묻히니 서버 주소별로 나눠 본다\n"
     "# down 은 그 서버를 고르지 않게 한다(줄을 지우는 것과 달리 hash 계열에서 다른 서버의 몫을 흔들지 않는다). 조사가 끝나면 표시를 지우고 다시 읽는다",
     INIT + "s=$(( $(od -An -N1 -tu1 /dev/urandom) % 4 + 1 )); echo b$s > /var/lib/.lab_slow; for i in 1 2 3 4; do if [ $i = $s ]; then nb b$i 1.2; else nb b$i; fi; done; "
     + put('/srv/gw/conf.d/default.conf', GW3) + "; startgw; docker exec gw sh -c ': > /var/log/nginx/timing.log'; "
     "docker exec cli sh -c 'for i in $(seq 24); do curl -s -o /dev/null --max-time 5 http://gw/item/$i; done'; true",
     [OK0,
      chk('느린 서버는 아직 떠 있다', 's=$(cat /var/lib/.lab_slow); [ "$(docker inspect -f \'{{.State.Running}}\' $s 2>/dev/null)" = true ] && [ "$(docker inspect -f \'{{.State.Paused}}\' $s)" = false ]'),
      chk('요청 12개가 느린 서버로 가지 않고 모두 빨리 끝나며, 나머지 세 서버가 나눠 받는다',
          's=$(cat /var/lib/.lab_slow); out=$(docker exec cli sh -c \'for i in $(seq 12); do t=$(curl -s --max-time 5 -o /tmp/b -w "%{time_total}" http://gw/chk/$i); echo "$t $(cat /tmp/b)"; done\'); echo "$out" | head -3; '
          '[ "$(echo "$out" | grep -c " name=b[1-4] uri=/chk/[0-9]*$")" = 12 ] && ! echo "$out" | grep -q " name=$s " && [ "$(echo "$out" | awk \'{print $2}\' | sort -u | wc -l)" = 3 ] && '
          '[ "$(echo "$out" | awk \'$1 >= 0.6\' | wc -l)" = 0 ]')])

# ---------- 4 출발 포트가 TIME_WAIT 로 바닥난 502
GW4 = ("upstream api { server api:80; }\n\n"
       "server {\n    listen 80;\n    location / {\n        proxy_pass http://api;\n        proxy_http_version 1.1;\n        proxy_set_header Connection \"\";\n    }\n}\n")
LOAD4 = 'docker exec cli sh -c \'for i in $(seq 300); do curl -s -o /dev/null --max-time 3 -w "%{http_code}\\n" http://gw/q/$i; done\''
b.nt('요청이 몰리면 502: 뒤 서버로 가는 출발 포트가 바닥날 때',
     '`gw` 뒤의 `api` 는 아주 빠른 서버인데, 요청이 몰리는 시간이 되면 `gw` 가 갑자기 **502** 를 내고 1분쯤 지나면 저절로 낫습니다. `api` 쪽 로그에는 502 를 낸 흔적이 없습니다. '
     '이 `gw` 는 보안 정책으로 출발 포트 범위가 좁게(`docker exec gw cat /proc/sys/net/ipv4/ip_local_port_range`) 잡혀 있고, 이 값은 바꿀 수 없습니다.\n\n'
     '원인을 찾아, 연달아 300개를 보내도 **모두 200** 이 되게 `gw` 설정을 고치세요. '
     '재현: `docker exec cli sh -c \'for i in $(seq 300); do curl -s -o /dev/null -w "%{http_code}\\n" http://gw/q/$i; done\' | sort | uniq -c`\n\n'
     '소켓 상태는 `docker exec gw netstat -tn` 으로 봅니다. 고친 뒤에도 앞서 쌓인 상태가 빠질 때까지 1분쯤 기다려야 할 수 있습니다.\n\n' + GWCONF,
     '`docker logs gw` 의 error 줄의 오류 번호와 뜻을 보세요. 그다음 `netstat -tn` 에서 뒤 서버(api) 쪽 연결이 어떤 상태로 몇 개나 남아 있는지 세어 보세요(`awk \'{print $6}\' | sort | uniq -c`). '
     '그 상태는 연결을 **먼저 닫은 쪽**에 1분쯤 남습니다. nginx 가 뒤 서버 연결을 요청마다 닫지 않고 다시 쓰게 하려면 upstream 블록에 적을 것이 하나 더 있습니다.',
     "docker logs gw 2>&1 | grep -m1 'Address not available'     # connect() ... failed (99: Address not available)\n"
     "docker exec gw netstat -tn | awk 'NR > 2 {print $6}' | sort | uniq -c     # TIME_WAIT 가 출발 포트 범위만큼\n"
     "sed -i 's/^upstream api { server api:80; }/upstream api {\\n    server api:80;\\n    keepalive 16;\\n}/' /srv/gw/conf.d/default.conf\n" + RELOAD +
     "sleep 65                         # 앞서 쌓인 TIME_WAIT(60초)가 빠지길 기다린다\n"
     "docker exec cli sh -c 'for i in $(seq 300); do curl -s -o /dev/null -w \"%{http_code}\\n\" http://gw/q/$i; done' | sort | uniq -c\n\n"
     "# proxy_http_version 1.1 이어도 upstream 에 keepalive 가 없으면 nginx 는 응답마다 뒤 서버 연결을 먼저 닫는다. 먼저 닫는 쪽(gw)에 TIME_WAIT 가 60초 남아 출발 포트를 잡아 둔다\n"
     "# 포트 범위가 200개면 1분에 200개 남짓에서 막힌다. keepalive 로 연결을 다시 쓰면 포트 몇 개로 충분하다",
     INIT + "echo_be api; " + put('/srv/gw/conf.d/default.conf', GW4) + "; startgw --sysctl 'net.ipv4.ip_local_port_range=40000 40199'; "
     "docker exec cli sh -c 'for i in $(seq 230); do curl -s -o /dev/null --max-time 3 http://gw/warm/$i; done'; true",
     [OK0,
      chk('출발 포트 범위는 그대로다', '[ "$(docker exec gw cat /proc/sys/net/ipv4/ip_local_port_range | awk \'{print $1, $2}\')" = "40000 40199" ]'),
      chk('연달아 보낸 300개가 모두 200 이다', 'out=$(' + LOAD4 + '); echo "$out" | sort | uniq -c; [ "$(echo "$out" | grep -cx 200)" = 300 ]'),
      chk('뒤 서버 쪽 TIME_WAIT 가 쌓이지 않는다',
          'n=$(docker exec gw netstat -tn | awk \'$5 ~ /:80$/ && $6 == "TIME_WAIT"\' | wc -l); echo "TIME_WAIT $n"; [ "$n" -le 120 ]')])

# ---------- 5 옛 worker 가 끝나지 않음
GW5 = ("upstream web    { server web:80; }\nupstream events { server st:80; }\n\n"
       "server {\n    listen 80;\n    location /events {\n        proxy_pass http://events;\n        proxy_buffering off;\n        proxy_read_timeout 1h;\n    }\n"
       "    location / {\n        proxy_pass http://web;\n    }\n}\n")
SHUT = "docker exec gw ps -o pid,args | grep '[s]hutting down'"
b.nt('다시 읽을 때마다 옛 worker 가 남아 쌓인다',
     '`gw` 는 대시보드 알림을 이벤트 스트림(`/events`, 끝나지 않는 응답)으로 중계합니다. 설정을 바꿔 다시 읽을 때마다 `docker exec gw ps -o pid,args` 에 '
     '`nginx: worker process is shutting down` 이 하나씩 늘어 메모리를 잡아먹습니다.\n\n'
     '`gw` 를 다시 시작하지 말고 고치세요.\n'
     '1. 지금 남아 있는 옛 worker 를 정리한다(옛 worker 에 붙은 스트림 손님은 끊겨도 됩니다. 브라우저가 다시 붙습니다). 지금 일하는 worker 와 master 는 그대로 둡니다.\n'
     '2. 앞으로는 다시 읽은 뒤 옛 worker 가 스트림이 붙어 있어도 **5초 안에** 끝나게 한다. 스트림의 `proxy_read_timeout 1h` 는 그대로 둡니다.\n\n'
     '이번 설정은 사이트 설정이 아니라 `gw` 컨테이너 **안**의 `/etc/nginx/nginx.conf` 입니다(마운트되지 않은 파일, `docker exec gw vi ...` 나 `docker exec gw sed -i ...`). '
     '반영은 `docker exec gw nginx -t` → `docker exec gw nginx -s reload`. 스트림 시험: `docker exec -d cli curl -s -o /dev/null http://gw/events`',
     '옛 worker 는 처리 중인 연결이 모두 끝나야 스스로 끝납니다(graceful). 끝없는 스트림이면 영원히 기다립니다. 기다리는 시간에 상한을 두는 지시어는 http 블록이 아니라 맨 바깥(main) 문맥에 둡니다. '
     '이미 남아 있는 옛 worker 는 새 설정을 모르니 상한이 적용되지 않습니다. 그 PID 에 직접 신호를 보내세요.',
     "docker exec gw ps -o pid,args | grep nginx\n"
     "docker exec gw sed -i 's/^worker_processes .*/&\\nworker_shutdown_timeout 5s;/' /etc/nginx/nginx.conf\n"
     "docker exec gw nginx -t && docker exec gw nginx -s reload\nsleep 1\n"
     "for p in $(docker exec gw ps -o pid,args | grep '[s]hutting down' | awk '{print $1}'); do docker exec gw kill -TERM $p; done\n"
     "docker exec gw ps -o pid,args | grep nginx\n\n"
     "# worker_shutdown_timeout 은 main 문맥 지시어라 conf.d(http 블록 안)에 적으면 'not allowed here' 다. 그 설정으로 뜬 worker 가 옛 worker 가 될 때 적용된다\n"
     "# 그래서 이미 남은 옛 worker 는 TERM(빠른 종료)으로 직접 끝낸다. master 에 TERM 을 보내면 gw 전체가 꺼진다",
     INIT + "echo_be web; nb st; " + put('/srv/gw/conf.d/default.conf', GW5) + "; startgw; "
     "for k in 1 2; do docker exec -d cli curl -s -o /dev/null http://gw/events; sleep 1; docker exec gw nginx -s reload >/dev/null 2>&1; sleep 1; done; true",
     [OK0,
      chk('지금 남은 옛 worker 가 없고 일하는 worker 는 손님을 받는다',
          CK + 'i=0; while ' + SHUT + ' >/dev/null && [ $i -lt 20 ]; do sleep 0.2; i=$((i+1)); done; ! ' + SHUT + ' >/dev/null && '
          'Q http://gw/home | grep -qx "name=web uri=/home" && [ "$(docker exec gw ps -o args | grep -c "[w]orker process$")" -ge 1 ]'),
      chk('스트림이 붙은 채 다시 읽어도 옛 worker 가 5초 남짓 안에 끝난다',
          'docker exec gw nginx -T 2>/dev/null | grep -Eq "^[[:space:]]*proxy_read_timeout[[:space:]]+1h;" || exit 1; '
          'docker exec cli rm -f /tmp/ev_out /tmp/ev_rc; docker exec -d cli sh -c "curl -s -N -o /tmp/ev_out --max-time 60 http://gw/events; echo \\$? > /tmp/ev_rc"; '
          'i=0; until docker exec cli test -s /tmp/ev_out || [ $i -ge 30 ]; do sleep 0.2; i=$((i+1)); done; '
          'docker exec cli test -s /tmp/ev_out && ! docker exec cli test -e /tmp/ev_rc || { echo "스트림이 붙지 않았다"; exit 1; }; '
          'docker exec gw nginx -s reload >/dev/null 2>&1; '
          'i=0; until { docker exec cli test -e /tmp/ev_rc && ! ' + SHUT + ' >/dev/null; } || [ $i -ge 40 ]; do sleep 0.2; i=$((i+1)); done; '
          'docker exec cli test -e /tmp/ev_rc && ! ' + SHUT + ' >/dev/null')])

# ---------- 6 객관식
b.choice('TIME_WAIT 는 어느 쪽에 쌓이나',
         '4번에서 `gw` 안의 `netstat -tn` 에는 `api:80` 으로 가는 연결이 TIME_WAIT 로 수백 개 있었는데, `api` 컨테이너 안에는 거의 없었습니다. 이 차이를 가장 잘 설명하는 것은?',
         'TCP 연결을 끝낼 때 FIN 을 먼저 보낸 쪽과 나중에 보낸 쪽이 지나는 상태가 다릅니다.',
         ['TIME_WAIT 는 먼저 닫은 쪽에 남는다. keepalive 없는 upstream 이라 nginx 가 응답마다 연결을 먼저 닫아 gw 에 쌓인다',
          'TIME_WAIT 는 연결을 연 쪽(클라이언트)에만 생긴다. gw 가 api 로 연결을 열었으므로 어느 쪽이 먼저 연결을 닫든 늘 gw 쪽에만 쌓이게 된다',
          'TIME_WAIT 는 응답을 보낸 쪽에 남는데 api 컨테이너는 남은 연결을 곧바로 지우는 설정이라 netstat 에 보이지 않을 뿐이다',
          'TIME_WAIT 는 HTTP/1.1 연결에만 생긴다. api 는 HTTP/1.0 으로 답해 상태가 남지 않았고 gw 는 1.1 로 보내서 쌓였다'], 0,
         'TCP 를 먼저 닫는(능동 종료) 쪽이 마지막 ACK 뒤 TIME_WAIT 에 머뭅니다(리눅스 60초). `proxy_http_version 1.1` 에 `Connection ""` 까지 있어도 upstream 에 `keepalive` 가 없으면 '
         'nginx 는 다시 쓸 곳이 없어 응답을 받자마자 연결을 먼저 닫고, 그래서 gw 쪽 출발 포트가 TIME_WAIT 로 묶입니다. 반대로 HTTP/1.0 처럼 뒤 서버가 먼저 닫으면 뒤 서버 쪽에 쌓입니다. '
         '연 쪽이냐 받은 쪽이냐, HTTP 판이 무엇이냐로 정해지지 않습니다.')

# ---------- 7 빈칸
b.fill('설정을 다시 읽지 않고 로그 파일만 다시 열기',
       '1번에서 `nginx -s reopen` 대신 master 프로세스에 직접 신호를 보내려고 합니다. 설정은 그대로 두고 로그 파일만 다시 열게 하는 신호를 고르세요.',
       '보기 넷은 모두 nginx master 가 알아듣는 신호입니다. 설정 다시 읽기, 요청을 마치고 끝내기, 바로 끝내기에 각각 어느 것이 쓰이는지 떠올리고 남는 것을 고르세요.',
       "docker exec gw sh -c 'kill -{0} $(cat /var/run/nginx.pid)'",
       ['USR1', 'HUP', 'QUIT', 'TERM'], [0],
       'nginx master 는 USR1 을 받으면 로그 파일을 다시 열고 worker 에게도 다시 열게 합니다(`nginx -s reopen` 과 같음). '
       'HUP 은 설정을 다시 읽고 worker 를 새로 띄우는 reload, QUIT 은 처리 중인 요청을 마치고 끝내는 우아한 종료, TERM 은 빠른 종료라 gw 가 꺼집니다. '
       'logrotate 에서는 postrotate 에 이 신호를 넣거나, 파일을 옮기지 않고 비우는 copytruncate 를 씁니다(그 사이 줄을 잃을 수 있음).')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    1: '''# app.log.1 이 (deleted) 로 나온다. 지운 파일을 nginx 가 아직 붙잡고 있다
docker exec gw sh -c 'ls -l /proc/[0-9]*/fd 2>/dev/null' | grep deleted

# 1. 로그 파일을 새로 열게 한다
docker exec gw nginx -s reopen
sleep 1; docker exec cli curl -s -o /dev/null http://gw/after; docker exec gw tail -1 /var/log/nginx/app.log

# 2. 이름을 바꾼 뒤 압축하기 전에 로그를 새로 열게 한다. sleep 1 은 worker 가 옮겨 갈 시간이다
```edit /srv/lab/rotate-gw-log.sh
-docker exec gw sh -c 'cd /var/log/nginx && mv app.log app.log.1 && gzip -f app.log.1'
+docker exec gw sh -c 'cd /var/log/nginx && mv app.log app.log.1 && nginx -s reopen && sleep 1 && gzip -f app.log.1'
```

# mv 는 이름만 바꾸므로 nginx 는 같은 파일(app.log.1)에 계속 쓴다. gzip 이 그 파일을 지우면 nginx 는 지운 파일에 써서 공간이 돌아오지 않는다
# reopen(USR1)은 master 가 로그를 새로 열고 worker 에 알린다. 옮긴 뒤·압축하기 전에 보내야 압축본에 줄이 빠지지 않는다''',
    3: EX + '''# 1초 넘게 걸린 줄만 본다. up= 이 거의 모두 172.19.0.4 다
docker exec gw grep 'urt=[1-9]' /var/log/nginx/timing.log

# 그 주소가 어느 컨테이너인지 찾는다
docker network inspect lab | grep -E 'Name|IPv4'

# b3 만 손님을 받지 않게 한다. down 은 서버를 끄지 않고 요청만 보내지 않는다
```edit /srv/gw/conf.d/default.conf
-    server b3:80;
+    server b3:80 down;
```

docker exec gw nginx -t && docker exec gw nginx -s reload
sleep 1; for i in $(seq 8); do docker exec cli curl -s -o /dev/null -w '%{time_total}\\n' http://gw/item/$i; done

# 고르게 돌려 받는 upstream 에서는 느린 서버 하나가 요청 n 개 중 1/n 만 느리게 만든다. 평균만 보면 묻히니 서버 주소별로 나눠 본다
# down 은 그 서버를 고르지 않게 한다(줄을 지우는 것과 달리 hash 계열에서 다른 서버의 몫을 흔들지 않는다). 조사가 끝나면 표시를 지우고 다시 읽는다''',
    4: '''# 요청을 몰아 보내 502 를 내고, 바로 이유를 본다
docker exec cli sh -c 'for i in $(seq 300); do curl -s -o /dev/null http://gw/q/$i; done'
docker logs gw 2>&1 | grep -m1 'Address not available'     # connect() ... failed (99: Address not available)
docker exec gw netstat -tn | awk 'NR > 2 {print $6}' | sort | uniq -c     # TIME_WAIT 가 출발 포트 범위만큼

# keepalive 를 적어야 뒤 서버와 맺은 연결을 다시 쓴다. 요청마다 포트를 새로 쓰지 않는다
```edit /srv/gw/conf.d/default.conf
-upstream api { server api:80; }
+upstream api {
+    server api:80;
+    keepalive 16;
+}
 
```

docker exec gw nginx -t && docker exec gw nginx -s reload
sleep 65; docker exec cli sh -c 'for i in $(seq 300); do curl -s -o /dev/null -w "%{http_code}\\n" http://gw/q/$i; done' | sort | uniq -c    # 앞서 쌓인 TIME_WAIT(60초)가 빠지길 기다렸다가 본다

# proxy_http_version 1.1 이어도 upstream 에 keepalive 가 없으면 nginx 는 응답마다 뒤 서버 연결을 먼저 닫는다. 먼저 닫는 쪽(gw)에 TIME_WAIT 가 60초 남아 출발 포트를 잡아 둔다
# 포트 범위가 200개면 1분에 200개 남짓에서 막힌다. keepalive 로 연결을 다시 쓰면 포트 몇 개로 충분하다''',
    5: EX + '''# shutting down 이라고 적힌 worker 의 번호를 본다
docker exec gw ps -o pid,args

# 옛 worker 가 5초 안에 끝나게 하는 줄을 설정 맨 위에 더하고 다시 읽힌다
docker exec gw sed -i '1i worker_shutdown_timeout 5s;' /etc/nginx/nginx.conf
docker exec gw nginx -t && docker exec gw nginx -s reload

# 이미 남아 있던 옛 worker 에는 이 설정이 없으니 직접 끝낸다
docker exec gw kill 22 29
docker exec gw ps -o pid,args

# worker_shutdown_timeout 은 main 문맥 지시어라 conf.d(http 블록 안)에 적으면 'not allowed here' 다. 그 설정으로 뜬 worker 가 옛 worker 가 될 때 적용된다
# 그래서 이미 남은 옛 worker 는 TERM(빠른 종료)으로 직접 끝낸다. master 에 TERM 을 보내면 gw 전체가 꺼진다'''
})

if __name__ == '__main__':
    preview(b)
