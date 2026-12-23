import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1023: 미들웨어 단원 13 쉬운 실습 — 퀴즈 63(HAProxy 심화: 분산 방식·연결 제한·TLS·이중화) 바로 뒤, 퀴즈 70 앞에 둔다.
# 근거: 2026-12-04 실습 비중 보강. 코디네이터 경유 방침: 진짜 명령 실습 우선. 63 은 퀴즈 14 문항이고 HAProxy TLS 실습은 없었다. 번호 1000~1059 는 실습 비중 보강 세트용.
# 샌드박스 linux: haproxy 2.4·openssl 3.0·curl·etude-httpd 가 진짜로 돈다(실습 51·72·84·98 과 같은 방식). 인증서는 setup 이 openssl 로 자체 서명해 만든다.
#   OpenSSL 3 기본값 때문에 TLS 1.0·1.1 은 설정 없이도 거부된다(2026-12-04 확인). 그래서 최소 버전 문항은 넣지 않았다.
# 비교한 세트: 51(나누고 거르고 확인), 72(TCP 포워딩·도메인 분기·이중화), 84(로그·요청 제한·차단·URI 분산), 98(503·DOWN), 566·803(인증서 읽기·갱신).
# 새 각도: 인증서와 키를 PEM 하나로 합치기, HAProxy 에서 TLS 끝내기, HTTP 를 HTTPS 로 돌리기, HSTS 머리말, 끊김 없이 인증서 바꾸기.

T = "/srv/tls"
C = "/srv/haproxy/haproxy.cfg"

STOP = "pkill -x haproxy 2>/dev/null; pkill -f 'bin/etude-httpd 900[1]' 2>/dev/null; sleep 0.5"
CERT = (f"rm -rf {T} /srv/haproxy /tmp/*.txt; mkdir -p {T} /srv/haproxy; cd {T}; "
        "openssl req -x509 -newkey rsa:2048 -nodes -keyout site.key -out site.crt -days 30 -subj /CN=shop.example.com "
        "-addext subjectAltName=DNS:shop.example.com,DNS:localhost >/dev/null 2>&1; cd /")
APP = "nohup etude-httpd 9001 APP >/dev/null 2>&1 & sleep 1"

def put(path, text):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"

BASE = """defaults
    mode http
    timeout connect 5s
    timeout client 30s
    timeout server 30s

backend app
    server a1 127.0.0.1:9001
"""
TLSCFG = """defaults
    mode http
    timeout connect 5s
    timeout client 30s
    timeout server 30s

frontend https
    bind *:8443 ssl crt /srv/tls/site.pem
    default_backend app

backend app
    server a1 127.0.0.1:9001
"""
START = f"haproxy -D -f {C} -p /run/haproxy.pid; sleep 1"

S1 = STOP + "; " + CERT
S2 = STOP + "; " + CERT + f"; cat {T}/site.crt {T}/site.key > {T}/site.pem; " + APP + "; " + put(C, BASE)
S34 = STOP + "; " + CERT + f"; cat {T}/site.crt {T}/site.key > {T}/site.pem; " + APP + "; " + put(C, TLSCFG) + "; " + START
S5 = (S34 + f"; cd {T}; openssl req -x509 -newkey rsa:2048 -nodes -keyout new.key -out new.crt -days 365 -subj /CN=shop.example.com "
       "-addext subjectAltName=DNS:shop.example.com,DNS:localhost >/dev/null 2>&1; cd /")

VALID = f"haproxy -c -f {C} >/dev/null 2>&1"
SERVED_FP = "echo | openssl s_client -connect localhost:8443 -servername shop.example.com 2>/dev/null | openssl x509 -noout -fingerprint -sha256 2>/dev/null"

b = SetBuilder(1023, 'HAProxy TLS 손연습: 인증서를 PEM 하나로, TLS 끝내기, HTTP 를 HTTPS 로, HSTS, 끊김 없이 인증서 바꾸기',
               '앞 퀴즈에서 본 HAProxy 의 TLS 설정을 진짜 haproxy 와 openssl 로 해 봅니다. 인증서는 실습용으로 자체 서명한 것이라 curl 에 -k 를 줘서 확인합니다.',
               'linux', '로드밸런서', 141, 0, '🔐',
               [{"title": "HAProxy 2.4 설정 설명서: bind ssl crt", "url": "https://docs.haproxy.org/2.4/configuration.html#5.1-crt"}, {"title": "openssl-x509(1)", "url": "https://www.openssl.org/docs/man3.0/man1/openssl-x509.html"}], 1023)
b.use_case = '로드밸런서에서 HTTPS 를 받아 뒤 서버에는 HTTP 로 넘길 때, 사이트를 HTTPS 로만 쓰게 할 때, 인증서가 만료되기 전에 서비스를 끊지 않고 바꿀 때 써요.'

# 1
b.nt('인증서와 키를 PEM 하나로 합치기',
     f'`{T}/site.crt`(인증서)와 `{T}/site.key`(개인 키)가 있습니다. HAProxy 의 `crt` 는 인증서와 키가 한 파일에 든 PEM 을 받습니다. 둘을 합쳐 `{T}/site.pem` 을 만드세요. 키가 담긴 파일이므로 다른 사용자가 읽지 못하게 권한을 600 으로 둡니다.',
     '두 파일 모두 PEM(글자) 형식이라 이어 붙이면 됩니다. 인증서가 앞에 오는 것이 관례입니다.',
     f"cat {T}/site.crt {T}/site.key > {T}/site.pem\nchmod 600 {T}/site.pem\ngrep -- '-----BEGIN' {T}/site.pem\n\n# 중간 인증서가 있으면 서버 인증서 뒤에 이어 붙인다. 키와 인증서가 짝인지는 두 공개 키를 비교해 확인한다(openssl x509 -pubkey / openssl pkey -pubout)",
     S1,
     [chk('인증서와 키가 모두 들어 있다', f'grep -q "BEGIN CERTIFICATE" {T}/site.pem && grep -Eq "BEGIN (RSA |)PRIVATE KEY" {T}/site.pem'),
      chk('인증서와 키가 짝이다', f'[ "$(openssl x509 -in {T}/site.pem -noout -pubkey 2>/dev/null)" = "$(openssl pkey -in {T}/site.pem -pubout 2>/dev/null)" ] && [ -n "$(openssl pkey -in {T}/site.pem -pubout 2>/dev/null)" ]'),
      chk('권한이 600 이다', f'[ "$(stat -c %a {T}/site.pem)" = 600 ]')])

# 2
b.nt('HAProxy 에서 TLS 끝내기',
     f'`{C}` 에는 뒤 서버(127.0.0.1:9001, 응답 APP)를 가리키는 backend 만 있습니다. 8443 포트에서 HTTPS 를 받아 TLS 를 풀고, 그 backend 로 HTTP 로 넘기는 frontend 를 더한 뒤 haproxy 를 띄우세요. 인증서는 `{T}/site.pem` 을 씁니다.',
     'bind 줄 뒤에 ssl 과 crt 파일 경로를 붙이면 그 포트가 TLS 를 받습니다. 띄우기 전에 haproxy -c 로 설정을 검사하세요.',
     f"cat >> {C} <<'EOF'\n\nfrontend https\n    bind *:8443 ssl crt {T}/site.pem\n    default_backend app\nEOF\nhaproxy -c -f {C}\nhaproxy -D -f {C} -p /run/haproxy.pid\ncurl -sk https://localhost:8443/\n\n# 뒤 서버는 TLS 를 몰라도 된다. 클라이언트 IP 는 option forwardfor 로, 원래 HTTPS 였다는 사실은 X-Forwarded-Proto 머리말로 넘긴다",
     S2,
     [chk('설정 파일이 올바르다', VALID),
      chk('8443 에서 HTTPS 로 응답한다', '[ "$(curl -sk --max-time 3 https://localhost:8443/)" = APP ]'),
      chk('그 인증서로 TLS 를 받는다', f'[ "$({SERVED_FP})" = "$(openssl x509 -in {T}/site.crt -noout -fingerprint -sha256)" ]')])

# 3
b.nt('HTTP 를 HTTPS 로 돌려보내기',
     f'8443 의 HTTPS frontend 는 이미 돌고 있습니다. 사용자가 `http://` 로 8080 에 들어오면 같은 경로의 `https://` 주소로 영구 이동(301)시키는 frontend 를 `{C}` 에 더하고, haproxy 를 다시 읽게 하세요.',
     'http-request 에는 redirect 동작이 있고, scheme 만 바꾸는 방식과 응답 코드(code)를 정할 수 있습니다. 다시 읽을 때는 기존 프로세스를 넘겨받는 -sf 를 씁니다.',
     f"cat >> {C} <<'EOF'\n\nfrontend http\n    bind *:8080\n    http-request redirect scheme https code 301\nEOF\nhaproxy -c -f {C}\nhaproxy -D -f {C} -p /run/haproxy.pid -sf $(cat /run/haproxy.pid)\ncurl -s -o /dev/null -w '%{{http_code}} %{{redirect_url}}\\n' http://localhost:8080/cart\n\n# redirect scheme 은 Host 머리말(포트 포함)을 그대로 쓴다. 그래서 여기 주소는 https://localhost:8080/cart 로 나와 실제로 열리지 않는다. 실무처럼 80 에서 받아 443 으로 보내면 포트가 빠져 맞는 주소가 된다",
     S34,
     [chk('설정 파일이 올바르다', VALID),
      chk('http 요청을 301 로 https 주소로 보낸다', 'r=$(curl -s --max-time 3 -o /dev/null -w "%{http_code} %{redirect_url}" http://localhost:8080/cart); [ "${r%% *}" = 301 ] && echo "${r#* }" | grep -q "^https://localhost[:/].*cart$"'),
      chk('HTTPS 는 그대로 응답한다', '[ "$(curl -sk --max-time 3 https://localhost:8443/)" = APP ]')])

# 4
b.nt('브라우저가 HTTPS 만 쓰게 하기(HSTS)',
     f'보안 점검에서 "HTTPS 응답에 HSTS 가 없다"는 지적을 받았습니다. 8443 frontend 의 모든 응답에 `Strict-Transport-Security: max-age=31536000` 머리말을 붙이도록 `{C}` 를 고치고 haproxy 를 다시 읽게 하세요.',
     '응답 머리말은 http-response 로 붙입니다. 머리말 값에 = 이 있으니 따옴표로 감싸세요.',
     f"sed -i '/bind \\*:8443/a\\    http-response set-header Strict-Transport-Security \"max-age=31536000\"' {C}\nhaproxy -c -f {C}\nhaproxy -D -f {C} -p /run/haproxy.pid -sf $(cat /run/haproxy.pid)\ncurl -skI https://localhost:8443/ | grep -i strict\n\n# HSTS 를 받은 브라우저는 max-age 동안 그 이름을 http 로 열지 않는다. 처음엔 짧게(예: 300) 시험하고 늘린다. includeSubDomains 는 하위 이름까지 묶으니 조심한다",
     S34,
     [chk('설정 파일이 올바르다', VALID),
      chk('HTTPS 응답에 HSTS 머리말이 있다', 'curl -skI --max-time 3 https://localhost:8443/ | tr -d "\\r" | grep -iq "^strict-transport-security: *max-age=31536000"'),
      chk('본문은 그대로다', '[ "$(curl -sk --max-time 3 https://localhost:8443/)" = APP ]')])

# 5
b.nt('끊김 없이 인증서 바꾸기',
     f'8443 의 인증서가 곧 만료됩니다. 새 인증서 `{T}/new.crt` 와 키 `{T}/new.key` 를 받았습니다. 설정 파일은 그대로 두고 `{T}/site.pem` 을 새 인증서로 바꾼 뒤, 서비스를 끊지 않고 haproxy 가 새 인증서를 쓰게 하세요.',
     'PEM 을 새로 만들어 같은 경로에 두고, 실행 중인 haproxy 를 -sf 로 넘겨받게 다시 띄웁니다. 바뀌었는지는 openssl s_client 로 받은 인증서의 지문(fingerprint)으로 확인합니다.',
     f"cat {T}/new.crt {T}/new.key > {T}/site.pem.new\nchmod 600 {T}/site.pem.new\nmv {T}/site.pem.new {T}/site.pem\nhaproxy -c -f {C}\nhaproxy -D -f {C} -p /run/haproxy.pid -sf $(cat /run/haproxy.pid)\necho | openssl s_client -connect localhost:8443 2>/dev/null | openssl x509 -noout -enddate -fingerprint -sha256\n\n# -sf 는 새 프로세스가 포트를 잡은 뒤 옛 프로세스에게 받던 연결을 마저 처리하고 끝내라고 알린다. systemd 에서는 systemctl reload haproxy 가 같은 일을 한다",
     S5,
     [chk('설정 파일이 올바르고 같은 PEM 경로를 쓴다', VALID + f' && grep -Eq "crt +{T}/site\\.pem( |$)" {C}'),
      chk('8443 이 새 인증서를 보여 준다', f'[ "$({SERVED_FP})" = "$(openssl x509 -in {T}/new.crt -noout -fingerprint -sha256)" ]'),
      chk('서비스는 그대로 응답한다', '[ "$(curl -sk --max-time 3 https://localhost:8443/)" = APP ]')])

b.choice('TLS 를 로드밸런서에서 끝낼 때',
         'HAProxy 에서 TLS 를 풀고 뒤 서버에는 HTTP 로 넘깁니다. 뒤 서버(앱)가 "사용자는 HTTPS 로 들어왔다"는 것을 알려면 어떻게 할까요?',
         '뒤 서버는 HAProxy 와 평문으로 통신합니다.',
         ['HAProxy 가 X-Forwarded-Proto: https 머리말을 붙여 넘긴다', '앱이 TLS 인증서를 따로 들고 있어야 한다', '앱이 클라이언트 IP 로 알아낸다', '알 방법이 없다'], 0,
         'TLS 를 로드밸런서에서 끝내면 앱은 평문 요청만 봅니다. 그래서 http-request set-header X-Forwarded-Proto https 로 원래 방식을 알려 주고, 앱은 이것을 보고 리다이렉트 주소나 쿠키의 Secure 속성을 정합니다.')

b.fill('실행 중인 HAProxy 를 끊지 않고 바꾸기',
       '설정이나 인증서를 바꾼 뒤, 받던 연결을 끊지 않고 새 HAProxy 로 넘기려 합니다. 빈칸을 고르세요.',
       '옛 프로세스에 "끝내라(finish)"고 알리는 옵션입니다.',
       'haproxy -D -f /srv/haproxy/haproxy.cfg -p /run/haproxy.pid {0} $(cat /run/haproxy.pid)',
       ['-sf', '-st', '-c', '-q'], [0],
       '`-sf` 는 옛 프로세스가 받던 연결을 마저 처리한 뒤 끝나게 합니다(soft finish). `-st` 는 옛 프로세스를 바로 끝내 연결이 끊길 수 있습니다. `-c` 는 설정 검사, `-q` 는 조용히 실행입니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import plain
plain(b, {
    2: '''# 8443 에서 TLS 로 받는다. crt 에 인증서와 키를 합친 파일을 적으면 HAProxy 가 암호를 풀고,
# 뒤 서버(app)에는 보통 HTTP 로 넘긴다
```edit /srv/haproxy/haproxy.cfg
     server a1 127.0.0.1:9001
+
+frontend https
+    bind *:8443 ssl crt /srv/tls/site.pem
+    default_backend app
```

haproxy -c -f /srv/haproxy/haproxy.cfg
haproxy -D -f /srv/haproxy/haproxy.cfg -p /run/haproxy.pid
curl -sk https://localhost:8443/

# 뒤 서버는 TLS 를 몰라도 된다. 클라이언트 IP 는 option forwardfor 로, 원래 HTTPS 였다는 사실은 X-Forwarded-Proto 머리말로 넘긴다''',
    3: '''# 8080 으로 온 요청은 서버로 보내지 않고, 같은 주소의 https 로 가라는 301 만 돌려준다
```edit /srv/haproxy/haproxy.cfg
     server a1 127.0.0.1:9001
+
+frontend http
+    bind *:8080
+    http-request redirect scheme https code 301
```

haproxy -c -f /srv/haproxy/haproxy.cfg
haproxy -D -f /srv/haproxy/haproxy.cfg -p /run/haproxy.pid -sf $(cat /run/haproxy.pid)
curl -s -o /dev/null -w '%{http_code} %{redirect_url}\\n' http://localhost:8080/cart

# redirect scheme 은 Host 머리말(포트 포함)을 그대로 쓴다. 그래서 여기 주소는 https://localhost:8080/cart 로 나와 실제로 열리지 않는다. 실무처럼 80 에서 받아 443 으로 보내면 포트가 빠져 맞는 주소가 된다''',
    4: '''# 브라우저가 받은 응답에 헤더 한 줄을 더한다. HTTPS 로 준 응답에만 효력이 있어 8443 쪽에 적는다
```edit /srv/haproxy/haproxy.cfg
     bind *:8443 ssl crt /srv/tls/site.pem
+    http-response set-header Strict-Transport-Security "max-age=31536000"
     default_backend app
```

haproxy -c -f /srv/haproxy/haproxy.cfg
haproxy -D -f /srv/haproxy/haproxy.cfg -p /run/haproxy.pid -sf $(cat /run/haproxy.pid)
curl -skI https://localhost:8443/ | grep -i strict

# HSTS 를 받은 브라우저는 max-age 동안 그 이름을 http 로 열지 않는다. 처음엔 짧게(예: 300) 시험하고 늘린다. includeSubDomains 는 하위 이름까지 묶으니 조심한다''',
})

if __name__ == '__main__':
    preview(b)
