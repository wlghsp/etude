-- 로드밸런서 분야의 옛 세트 51, 72, 84, 92, 98 실습의 화면 풀이를 사람이 하는 순서로 바꾸고, 고칠 파일이 있는 문제에 파일 편집기를 붙인다.
-- 검증용 정답은 backend/verify/set51.json, set72.json, set84.json, set92.json, set98.json 에 그대로 있다. 여러 번 실행해도 안전하다.

UPDATE quest SET solution = '# 검사하면 몇 번째 줄이 이상한지 알려 준다
haproxy -c -f /tmp/haproxy.cfg

```edit /tmp/haproxy.cfg
     default_backend app
-bakend app
+backend app
```

haproxy -c -f /tmp/haproxy.cfg

# haproxy -c -f : 설정만 검사하고 실행하지 않는다',
  code_editor = '{"kind": "file", "files": ["/tmp/haproxy.cfg"], "runs": []}'
WHERE quest_set_id = 51 AND order_index = 4;

UPDATE quest SET solution = '# s1 줄과 같은 모양으로 한 줄 더한다. check 가 헬스체크다

```edit /tmp/haproxy.cfg
     server s1 127.0.0.1:9001 check
+    server s2 127.0.0.1:9002 check
```

haproxy -c -f /tmp/haproxy.cfg

# 서버 줄의 순서는 이름(s1), 주소, 옵션이다',
  code_editor = '{"kind": "file", "files": ["/tmp/haproxy.cfg"], "runs": []}'
WHERE quest_set_id = 51 AND order_index = 5;

UPDATE quest SET solution = '# 경로가 /api 로 시작하면(path_beg) api 로 보내고, 나머지는 아래의 default_backend 로 간다

```edit /tmp/haproxy.cfg
     bind *:8080
+    use_backend api if { path_beg /api }
     default_backend web
```

haproxy -D -f /tmp/haproxy.cfg
curl -s localhost:8080/api/users > /tmp/api.txt
curl -s localhost:8080/ > /tmp/web.txt
cat /tmp/api.txt /tmp/web.txt

# use_backend 는 위에서부터 처음 맞는 줄을 쓴다. 맞는 것이 없으면 default_backend 다',
  code_editor = '{"kind": "file", "files": ["/tmp/haproxy.cfg"], "runs": []}'
WHERE quest_set_id = 51 AND order_index = 7;

UPDATE quest SET solution = '# 통계 화면을 켜고, 볼 주소를 정한다

```edit /tmp/haproxy.cfg
     bind *:8080
+    stats enable
+    stats uri /stats
     default_backend app
```

haproxy -D -f /tmp/haproxy.cfg
curl -s localhost:8080/stats > /tmp/stats.txt
head -5 /tmp/stats.txt

# 브라우저로 열면 서버마다 상태와 요청 수가 표로 보인다',
  code_editor = '{"kind": "file", "files": ["/tmp/haproxy.cfg"], "runs": []}'
WHERE quest_set_id = 51 AND order_index = 9;

UPDATE quest SET solution = '# weight 는 받을 몫이다. 3 대 1 로 적으면 4번 가운데 3번이 s1 로 간다

```edit /tmp/haproxy.cfg
     balance roundrobin
-    server s1 127.0.0.1:9001 check
-    server s2 127.0.0.1:9002 check
+    server s1 127.0.0.1:9001 check weight 3
+    server s2 127.0.0.1:9002 check weight 1
```

haproxy -D -f /tmp/haproxy.cfg
for i in 1 2 3 4 5 6 7 8; do curl -s localhost:8080; echo; done > /tmp/w.txt
cat /tmp/w.txt

# 적지 않으면 weight 는 1 이다',
  code_editor = '{"kind": "file", "files": ["/tmp/haproxy.cfg"], "runs": []}'
WHERE quest_set_id = 51 AND order_index = 10;

UPDATE quest SET solution = '# 19092 로 받는 곳(frontend)과 넘길 서버(backend)를 만든다. mode tcp 는 defaults 에서 물려받는다

```edit /tmp/haproxy.cfg
     timeout server 30s
+
+frontend kafka_b1
+    bind *:19092
+    default_backend broker1
+
+backend broker1
+    server b1 127.0.0.1:9001 check
```

haproxy -c -f /tmp/haproxy.cfg
haproxy -D -f /tmp/haproxy.cfg
curl -s localhost:19092

# mode tcp 는 내용을 보지 않고 그대로 넘긴다. Kafka, DB 처럼 HTTP 가 아닌 것에 쓴다',
  code_editor = '{"kind": "file", "files": ["/tmp/haproxy.cfg"], "runs": []}'
WHERE quest_set_id = 72 AND order_index = 3;

UPDATE quest SET solution = '# 브로커마다 받는 포트와 넘길 서버를 한 쌍씩 만든다. 하나를 적고 복사해 번호만 바꾸면 된다

```edit /tmp/haproxy.cfg
     timeout server 30s
+
+frontend kafka1
+    bind *:19092
+    default_backend broker1
+
+backend broker1
+    server b1 127.0.0.1:9001 check
+
+frontend kafka2
+    bind *:19093
+    default_backend broker2
+
+backend broker2
+    server b2 127.0.0.1:9002 check
+
+frontend kafka3
+    bind *:19094
+    default_backend broker3
+
+backend broker3
+    server b3 127.0.0.1:9003 check
```

haproxy -D -f /tmp/haproxy.cfg
for p in 19092 19093 19094; do curl -s localhost:$p; echo; done > /tmp/ports.txt
cat /tmp/ports.txt

# 브로커마다 포트를 달리해야 클라이언트가 특정 브로커로 직접 연결할 수 있다',
  code_editor = '{"kind": "file", "files": ["/tmp/haproxy.cfg"], "runs": []}'
WHERE quest_set_id = 72 AND order_index = 4;

UPDATE quest SET solution = '# 요청의 Host 헤더가 어느 도메인인지 보고 나눈다. -i 는 대소문자를 가리지 않는다

```edit /tmp/haproxy.cfg
     bind *:8080
+    use_backend a if { hdr(host) -i a.example.com }
+    use_backend b if { hdr(host) -i b.example.com }
     default_backend c
```

haproxy -D -f /tmp/haproxy.cfg
curl -s -H ''Host: a.example.com'' localhost:8080 > /tmp/a.txt
curl -s -H ''Host: b.example.com'' localhost:8080 > /tmp/b.txt
curl -s -H ''Host: other.example.com'' localhost:8080 > /tmp/c.txt

# 443 으로 받을 때는 TLS 를 HAProxy 에서 풀어야 Host 헤더를 볼 수 있다. 풀지 않으면 SNI 로 나눈다',
  code_editor = '{"kind": "file", "files": ["/tmp/haproxy.cfg"], "runs": []}'
WHERE quest_set_id = 72 AND order_index = 5;

UPDATE quest SET solution = '# 서버는 살아 있는데 점검하는 주소가 503 을 준다
curl -s -o /dev/null -w ''%{http_code}\\n'' localhost:9001/health

```edit /tmp/haproxy.cfg
 backend app
-    option httpchk GET /health
+    option httpchk GET /
```

# 새 프로세스를 띄우고, -sf 뒤에 적은 옛 프로세스는 받던 요청을 마치면 끝나게 한다
haproxy -D -f /tmp/haproxy.cfg -sf $(pidof haproxy)
sleep 2; curl -s localhost:8080

# 헬스체크는 서버가 정상일 때 200 을 주는 주소를 봐야 한다',
  code_editor = '{"kind": "file", "files": ["/tmp/haproxy.cfg"], "runs": []}'
WHERE quest_set_id = 72 AND order_index = 6;

UPDATE quest SET solution = '# 경로가 정확히 / 일 때만(path /) /app/ 으로 다시 요청하라고 답한다

```edit /tmp/haproxy.cfg
     bind *:8080
+    http-request redirect location /app/ if { path / }
     default_backend app
```

haproxy -D -f /tmp/haproxy.cfg
curl -s -o /dev/null -w ''%{http_code} %{redirect_url}\\n'' localhost:8080/ > /tmp/redir.txt
cat /tmp/redir.txt

# 코드를 적지 않으면 302 다. path_beg / 로 쓰면 모든 경로가 걸려 끝없이 돌게 된다',
  code_editor = '{"kind": "file", "files": ["/tmp/haproxy.cfg"], "runs": []}'
WHERE quest_set_id = 72 AND order_index = 7;

UPDATE quest SET solution = '# backup 을 붙이면 다른 서버가 모두 죽었을 때만 쓴다

```edit /tmp/haproxy.cfg
     server s1 127.0.0.1:9001 check inter 1s fall 1 rise 1
-    server s2 127.0.0.1:9002 check inter 1s fall 1 rise 1
+    server s2 127.0.0.1:9002 check inter 1s fall 1 rise 1 backup
```

haproxy -D -f /tmp/haproxy.cfg
for i in 1 2 3 4; do curl -s localhost:8080; echo; done > /tmp/before.txt

# s1 을 끄고, HAProxy 가 알아챌 때까지 잠깐 기다린다
pkill -f "etude-httpd 9001"
sleep 3; for i in 1 2; do curl -s localhost:8080; echo; done > /tmp/after.txt
cat /tmp/before.txt /tmp/after.txt

# s1 이 살아나면 다시 s1 이 받는다',
  code_editor = '{"kind": "file", "files": ["/tmp/haproxy.cfg"], "runs": []}'
WHERE quest_set_id = 72 AND order_index = 8;

UPDATE quest SET solution = '# global 에는 로그를 어디로 보낼지(표준 출력) 적고,
# defaults 에는 그 설정을 쓰겠다(log global)와 HTTP 요청을 자세히 남기겠다(httplog)를 적는다

```edit /tmp/haproxy.cfg
+global
+    log stdout format raw local0 info
+
 defaults
     mode http
+    log global
+    option httplog
     timeout connect 5s
```

# -D 로 띄우면 표준 출력이 닫힌다. -D 없이 뒤(&)에서 돌린다
nohup haproxy -f /tmp/haproxy.cfg > /tmp/hp.log 2>&1 &
sleep 1; for i in 1 2 3; do curl -s localhost:8080/x > /dev/null; done
sleep 1; cat /tmp/hp.log
grep -c GET /tmp/hp.log > /tmp/cnt.txt

# 로그 한 줄에서 frontend, backend/서버, 걸린 시간, 상태 코드, 요청 줄을 읽을 수 있다',
  code_editor = '{"kind": "file", "files": ["/tmp/haproxy.cfg"], "runs": []}'
WHERE quest_set_id = 84 AND order_index = 8;

UPDATE quest SET solution = '# 경로가 /admin 으로 시작하면 서버로 보내지 않고 403 으로 거절한다

```edit /tmp/haproxy.cfg
     bind *:8080
+    http-request deny deny_status 403 if { path_beg /admin }
     default_backend app
```

haproxy -D -f /tmp/haproxy.cfg
curl -s -o /dev/null -w ''%{http_code}'' localhost:8080/admin/login > /tmp/admin.txt
curl -s -o /dev/null -w ''%{http_code}'' localhost:8080/ > /tmp/root.txt

# 특정 주소에서만 열어 주려면 조건 뒤에 !{ src 10.0.0.0/8 } 처럼 더한다',
  code_editor = '{"kind": "file", "files": ["/tmp/haproxy.cfg"], "runs": []}'
WHERE quest_set_id = 84 AND order_index = 9;

UPDATE quest SET solution = '# 1. 주소마다 최근 10초의 요청 수를 적는 표를 만든다
# 2. 요청이 올 때마다 보낸 주소(src)를 그 표에 센다
# 3. 그 수가 3 을 넘으면 429 로 거절한다

```edit /tmp/haproxy.cfg
     bind *:8080
+    stick-table type ip size 1m expire 10s store http_req_rate(10s)
+    http-request track-sc0 src
+    http-request deny deny_status 429 if { sc_http_req_rate(0) gt 3 }
     default_backend app
```

haproxy -D -f /tmp/haproxy.cfg
for i in 1 2 3 4 5 6; do curl -s -o /dev/null -w ''%{http_code}\\n'' localhost:8080/; done > /tmp/codes.txt
cat /tmp/codes.txt

# 거절한 요청도 표에는 센다. 계속 두드리면 계속 막힌다',
  code_editor = '{"kind": "file", "files": ["/tmp/haproxy.cfg"], "runs": []}'
WHERE quest_set_id = 84 AND order_index = 10;

UPDATE quest SET solution = '# uri 는 요청 경로로 서버를 고른다. 경로가 같으면 늘 같은 서버다

```edit /tmp/haproxy.cfg
 backend app
-    balance roundrobin
+    balance uri
```

haproxy -D -f /tmp/haproxy.cfg
for i in 1 2 3 4; do curl -s localhost:8080/a; echo; done > /tmp/a.txt
for i in 1 2 3 4; do curl -s localhost:8080/b; echo; done > /tmp/b.txt
cat /tmp/a.txt /tmp/b.txt

# 캐시 서버 앞에 두면 같은 파일을 한 서버만 캐시한다. /a 와 /b 가 우연히 같은 서버일 수도 있다',
  code_editor = '{"kind": "file", "files": ["/tmp/haproxy.cfg"], "runs": []}'
WHERE quest_set_id = 84 AND order_index = 11;

UPDATE quest SET solution = '```edit /tmp/lab/vs.yaml
   gateways:
-    - web-gatway
+    - web-gateway
```

# gateways 에 적는 이름은 Gateway 리소스의 metadata.name 과 같아야 한다',
  code_editor = '{"kind": "file", "files": ["/tmp/lab/vs.yaml"], "runs": []}'
WHERE quest_set_id = 92 AND order_index = 7;

UPDATE quest SET solution = '```edit /tmp/lab/canary.yaml
           subset: v1
-        weight: 80
+        weight: 90
```

# 합을 100 으로 맞추면 적은 숫자가 그대로 백분율이 된다',
  code_editor = '{"kind": "file", "files": ["/tmp/lab/canary.yaml"], "runs": []}'
WHERE quest_set_id = 92 AND order_index = 8;

UPDATE quest SET solution = '# 서버는 9001 에서 듣는데 설정에는 9009 라고 적혀 있다

```edit /tmp/haproxy.cfg
 backend app
-    server s1 127.0.0.1:9009 check inter 500ms
+    server s1 127.0.0.1:9001 check inter 500ms
```

# 검사한 뒤, 새로 띄우면서 옛 프로세스는 물러나게 한다
haproxy -c -f /tmp/haproxy.cfg && haproxy -D -f /tmp/haproxy.cfg -sf $(pidof haproxy)
sleep 1; curl -s -o /dev/null -w ''%{http_code}'' localhost:8080 > /tmp/code.txt
cat /tmp/code.txt

# 서버 주소가 틀리면 헬스체크가 실패하고, 모든 서버가 DOWN 이면 503 이다',
  code_editor = '{"kind": "file", "files": ["/tmp/haproxy.cfg"], "runs": []}'
WHERE quest_set_id = 98 AND order_index = 8;

UPDATE quest SET solution = '# 1번째 칸이 backend, 2번째가 서버, 18번째가 상태다. DOWN 인 서버를 찾는다
curl -s ''localhost:8404/stats;csv'' | cut -d, -f1,2,18

echo s2 > /tmp/down.txt

# BACKEND 줄은 서버가 아니라 묶음 전체의 상태다. 서버 하나라도 살아 있으면 UP 이다'
WHERE quest_set_id = 98 AND order_index = 9;

UPDATE quest SET solution = '# 오류 메시지에 app 이 아니라 appp 를 찾고 있다고 나온다
haproxy -c -f /tmp/haproxy.cfg

```edit /tmp/haproxy.cfg
     bind *:8080
-    default_backend appp
+    default_backend app
```

haproxy -c -f /tmp/haproxy.cfg && haproxy -D -f /tmp/haproxy.cfg -sf $(pidof haproxy)
sleep 1; curl -s -o /dev/null -w ''%{http_code}'' localhost:8080 > /tmp/code.txt
cat /tmp/code.txt

# ''unable to find required default_backend'' : default_backend 에 적은 이름의 backend 가 없다는 뜻이다',
  code_editor = '{"kind": "file", "files": ["/tmp/haproxy.cfg"], "runs": []}'
WHERE quest_set_id = 98 AND order_index = 10;

UPDATE quest SET solution = '# 누가 8080 을 쓰는지 본다
ss -ltnp | grep 8080

```edit /tmp/haproxy.cfg
 frontend web
-    bind *:8080
+    bind *:8081
```

haproxy -D -f /tmp/haproxy.cfg
sleep 1; curl -s -o /dev/null -w ''%{http_code}'' localhost:8081 > /tmp/code.txt
cat /tmp/code.txt

# 이미 쓰는 포트는 그대로 두고 HAProxy 쪽 bind 를 옮긴다',
  code_editor = '{"kind": "file", "files": ["/tmp/haproxy.cfg"], "runs": []}'
WHERE quest_set_id = 98 AND order_index = 11;

UPDATE quest SET solution = '```edit /tmp/haproxy.cfg
     server s1 127.0.0.1:9001 check
+    server s2 127.0.0.1:9002 check
```

# 새 프로세스를 띄우고, /tmp/hp.pid 에 적힌 옛 프로세스는 받던 연결을 마치면 끝나게 한다
haproxy -c -f /tmp/haproxy.cfg && haproxy -D -f /tmp/haproxy.cfg -p /tmp/hp.pid -sf $(cat /tmp/hp.pid)
sleep 1; for i in 1 2 3 4 5 6; do curl -s localhost:8080; echo; done > /tmp/r.txt
cat /tmp/r.txt

# -sf 없이 하나 더 띄우면 옛 설정과 새 설정이 함께 손님을 받는다',
  code_editor = '{"kind": "file", "files": ["/tmp/haproxy.cfg"], "runs": []}'
WHERE quest_set_id = 98 AND order_index = 12;
