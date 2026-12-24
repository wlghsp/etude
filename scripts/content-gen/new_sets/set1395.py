import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1395: 시스템 설계 단원 93(형식 바꾸기와 호환) 쉬운 실습 — 1082(형식 바꾸기 실습 3) 뒤에 둔다. 근거 퀴즈는 904·905(옛 API 끄기·없을 때의 기본값·버전 위치).
# 근거: 2026-12-22 Jiho "계속 하자", "여러분야를 채워도 될듯". 시스템 설계는 실습 비율 37.3% 로 다른 비공개 분야(대부분 47% 이상)보다 낮다.
#   규칙(2026-12-02) "퀴즈로 배웠으면 실습을 해주는 구조": 단원 93 퀴즈(904·905)에서 손으로 해 보지 않은 것을 고름.
#   1 버전을 주소 경로에 두고 /v2/ 만 새 서버로(905:6) 2 v1 응답에만 지원 종료 날짜 Sunset 헤더(905:7) 3 호출이 0 이 된 v1 을 410 으로 끄기(905:8)
#   4 필드 이름을 바꾼 응답에 옛 이름도 함께 실어 옛 앱 살리기(904:6) 5 새 필드가 없는 옛 메시지는 '동의 안 함'(905:5)
# 겹침 점검(2026-12-22): 분야 전체 실습 제목 300개(DB) + new_sets·migrations·02_content_snapshot 을 grep
#   (Sunset, 410, path_beg, use_backend, ad_consent, phone, mobile, 기본값, 지원 종료, 버전).
#   - Sunset 은 905:7(빈칸)·907(해설)·822(Git 명령 사전)에만 있고 실습은 없다. 410 은 다른 분야의 HTTP 상태 퀴즈뿐이다.
#   - 907:3 은 v1 을 부른 키를 로그에서 세기(끄기 전 세기), 여기 3 은 센 뒤 실제로 끄기라 다르다. 906:2 는 읽는 쪽이 새 이름·옛 이름을 읽기,
#     여기 4 는 보내는 쪽이 두 이름을 함께 싣기다. 906:1 은 모르는 필드 건너뛰기, 여기 5 는 없는 필드의 기본값이다.
#   - HAProxy path_beg 는 1080(캐시 경로)·1071(추천 거절)에서 다른 목적에 썼다. 버전 경로로 백엔드를 나누는 실습은 없다.
#   - 같은 회차 형제 세트 1396~1398(단원 77·78·79)은 큐·세션·샤드 주제라 겹치지 않는다.
# 샌드박스 linux(etude-linux: haproxy 2.4·curl·perl·etude-httpd). 학습자는 root. 기대값 사본은 /var/tmp/.lab_* (위협 모델 안). 채점은 dash.

def put(path, text):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"

C = "/srv/haproxy/haproxy.cfg"
RELOAD = f"haproxy -c -f {C} && haproxy -D -f {C} -p /run/haproxy.pid -sf $(cat /run/haproxy.pid)"
STOP = ("pkill -9 -x haproxy 2>/dev/null; pkill -9 -f '^/usr/bin/perl /usr/local/bin/etude-httpd 910' 2>/dev/null; sleep 0.3; "
        "rm -rf /srv/haproxy /srv/lab /var/tmp/.lab_*; mkdir -p /srv/haproxy /srv/lab")
SERVERS = "(setsid etude-httpd 9101 v1 </dev/null >/dev/null 2>&1 &); (setsid etude-httpd 9102 v2 </dev/null >/dev/null 2>&1 &); sleep 0.5"
START = f"haproxy -D -f {C} -p /run/haproxy.pid; sleep 0.5"
# -sf 로 다시 읽은 직후에는 옛 프로세스가 잠깐 남는다. 채점은 하나만 남을 때까지 기다린다(1117)
ONE = ('i=0; while [ "$(ps -eo stat=,comm= | awk \'$2=="haproxy" && $1!~/^Z/\' | wc -l)" -gt 1 ] && [ $i -lt 30 ]; do sleep 0.1; i=$((i+1)); done; '
       f'haproxy -c -q -f {C} && pgrep -x haproxy >/dev/null')
GET = "curl -s -m 3 http://127.0.0.1:8080"
CODE = "curl -s -o /dev/null -m 3 -w '%{http_code}' http://127.0.0.1:8080"
R = "$(od -An -N2 -tu2 /dev/urandom | tr -d ' ')"

HEAD = """global
    maxconn 200

defaults
    mode http
    timeout connect 2s
    timeout client 10s
    timeout server 10s

frontend api
    bind 127.0.0.1:8080
"""
C1 = HEAD + """    default_backend v1

# 옛 API 서버
backend v1
    server old 127.0.0.1:9101
"""
C2 = HEAD + """    use_backend v2 if { path_beg /v2/ }
    default_backend v1

# 옛 API 서버
backend v1
    server old 127.0.0.1:9101

# 새 API 서버
backend v2
    server new 127.0.0.1:9102
"""
C3 = C2.replace("    server old 127.0.0.1:9101\n", "    server old 127.0.0.1:9101\n    http-response set-header Sunset \"Thu, 01 Jul 2027 00:00:00 GMT\"\n")

def setup(cfg, body=''):
    return STOP + '; ' + SERVERS + '; ' + put(C, cfg) + (('; ' + body) if body else '') + '; ' + START

b = SetBuilder(1395, 'API 버전 나누고 끝내기 실습: 버전 경로로 새 서버 나누기, 옛 버전에 종료 날짜 알리기, 410 으로 끄기, 옛 필드 이름 함께 싣기, 없는 필드의 기본값',
               'API 버전을 바꾸는 과정을 진짜 HAProxy 로 해 봅니다. 주소의 `/v2/` 만 새 서버로 보내고, 옛 버전 응답에 지원 종료 날짜를 헤더로 알리고, '
               '아무도 부르지 않게 된 옛 버전을 410 으로 끕니다. 이어서 필드 이름을 바꾼 응답에 옛 이름도 함께 실어 업데이트하지 않은 앱을 살리고, '
               '새 필드가 없는 옛 메시지를 틀려도 덜 해로운 기본값으로 읽게 고칩니다.',
               'linux', '시스템 설계', 93, 0, '🔁',
               [{"title": "HAProxy 2.4: use_backend, path_beg", "url": "https://docs.haproxy.org/2.4/configuration.html#4.2-use_backend"},
                {"title": "HAProxy 2.4: http-response set-header", "url": "https://docs.haproxy.org/2.4/configuration.html#4.2-http-response%20set-header"},
                {"title": "HAProxy 2.4: http-request return", "url": "https://docs.haproxy.org/2.4/configuration.html#4.2-http-request%20return"},
                {"title": "RFC 8594: The Sunset HTTP Header Field", "url": "https://www.rfc-editor.org/rfc/rfc8594"},
                {"title": "RFC 9110: 410 Gone", "url": "https://www.rfc-editor.org/rfc/rfc9110#name-410-gone"}], 1395)
b.use_case = 'API 새 버전을 내고 옛 버전을 끄는 동안, 업데이트하지 않은 앱과 고객사가 갑자기 멈추지 않게 로드 밸런서와 코드에서 직접 챙길 수 있어요.'

# ---------- 1 /v2/ 만 새 서버로
b.nt('새 버전 v2 를 낸다: 주소가 /v2/ 로 시작하는 요청만 새 서버로',
     f'결제 API 의 새 버전 v2 를 새 서버(`127.0.0.1:9102`)에 띄웠습니다. 지금 HAProxy(`{C}`, 프런트 127.0.0.1:8080)는 모든 요청을 옛 서버(백엔드 `v1`, 127.0.0.1:9101)로 보냅니다. '
     '버전은 주소 경로에 둡니다(`/v1/orders/7`, `/v2/orders/7`).\n\n'
     '백엔드 `v2`(서버 `new 127.0.0.1:9102`)를 더하고, **경로가 `/v2/` 로 시작하는 요청만** v2 로 보내게 한 뒤 HAProxy 에 반영하세요. 나머지(`/v1/...`, `/`, `/v20/...` 처럼 v2 가 아닌 것)는 지금처럼 v1 으로 갑니다.\n\n'
     '- 두 서버는 응답 본문으로 자기 이름(`v1`, `v2`)을 돌려줍니다. 확인: `curl -s http://127.0.0.1:8080/v2/orders/7; echo; curl -s http://127.0.0.1:8080/v1/orders/7`',
     '경로 조건은 `path_beg` 로 겁니다. 예를 들어 frontend 에 `use_backend img if { path_beg /img/ }` 를 두면 경로가 `/img/` 로 시작할 때만 백엔드 `img` 로 가고, '
     '아니면 `default_backend` 로 갑니다. `/img` 처럼 끝의 `/` 를 빼면 `/img2/...` 도 맞습니다. '
     f'반영: `{RELOAD}`',
     f"sed -i 's#^    default_backend v1#    use_backend v2 if {{ path_beg /v2/ }}\\n    default_backend v1#' {C}\n"
     f"printf '\\nbackend v2\\n    server new 127.0.0.1:9102\\n' >> {C}\n{RELOAD}\nsleep 1\n"
     "for p in /v2/orders/7 /v1/orders/7 / /v20/x; do printf '%s -> ' $p; curl -s http://127.0.0.1:8080$p; echo; done\n\n"
     "# 버전을 경로에 두면 접속 로그·CDN·로드 밸런서가 주소만 보고 버전을 나눌 수 있다. 버전별로 서버를 따로 두면 v2 를 늘리거나 v1 을 끄는 일도 서로 영향이 없다",
     setup(C1),
     [chk('설정이 올바르고 HAProxy 가 떠 있다', ONE),
      chk('경로가 /v2/ 로 시작하면 새 서버가 받는다',
          f'n={R}; [ "$({GET}/v2/orders/$n)" = v2 ] && [ "$({GET}/v2/)" = v2 ]'),
      chk('v2 가 아닌 요청은 그대로 옛 서버가 받는다',
          f'n={R}; [ "$({GET}/v1/orders/$n)" = v1 ] && [ "$({GET}/)" = v1 ] && [ "$({GET}/v20/orders/$n)" = v1 ] && [ "$({GET}/orders?next=/v2/x)" = v1 ]')])

# ---------- 2 v1 응답에만 Sunset 헤더
S2 = setup(C2, "d=$(( " + R + " % 300 )); date -u -d \"2027-01-01 + $d days\" '+%a, %d %b %Y 00:00:00 GMT' > /srv/lab/sunset.txt; cp /srv/lab/sunset.txt /var/tmp/.lab_sunset")
b.nt('옛 버전 v1 을 부르는 고객사에 지원 종료 날짜를 응답 헤더로 알리기',
     f'v1 을 끄는 날짜가 정해져 `/srv/lab/sunset.txt` 에 적혀 있습니다(예: `Thu, 01 Jul 2027 00:00:00 GMT`). 메일 공지만으로는 놓치는 고객사가 많아, '
     '**v1 서버가 돌려주는 응답마다** 헤더 `Sunset: 그 날짜` 를 붙이려 합니다(RFC 8594). 고객사 개발자는 로그나 모니터링에서 이 헤더를 보고 알 수 있습니다.\n\n'
     f'`{C}` 를 고쳐 **v1 응답에만** `Sunset` 헤더를 붙이고 반영하세요. 날짜는 파일에 있는 글자 그대로입니다. v2 응답에는 붙으면 안 되고, 응답 본문은 그대로여야 합니다.\n\n'
     '- 확인: `curl -si http://127.0.0.1:8080/v1/orders/7 | head -8`',
     '서버가 돌려준 응답에 헤더를 더하는 것은 `http-response set-header 이름 "값"` 입니다. 값에 쉼표와 빈칸이 있으니 큰따옴표로 감쌉니다. '
     'frontend 에 두면 v1·v2 응답 모두에 붙으니, 어느 섹션에 두어야 v1 응답에만 붙을지 생각해 보세요. '
     f'반영: `{RELOAD}`',
     f"d=$(cat /srv/lab/sunset.txt)\nsed -i \"/^    server old 127.0.0.1:9101/a\\\\    http-response set-header Sunset \\\"$d\\\"\" {C}\n{RELOAD}\nsleep 1\n"
     "curl -si http://127.0.0.1:8080/v1/orders/7 | grep -i '^sunset'\ncurl -si http://127.0.0.1:8080/v2/orders/7 | grep -i '^sunset' || echo 'v2 응답: Sunset 없음'\n\n"
     "# Sunset 은 '이 주소는 이 날짜 뒤에 응답하지 않을 수 있다' 는 뜻이다. 공지 메일은 담당자가 바뀌면 사라지지만 헤더는 호출할 때마다 보인다. "
     "고객사 SDK 가 이 헤더를 보면 경고 로그를 남기게 해 두면 더 잘 닿는다",
     S2,
     [chk('설정이 올바르고 HAProxy 가 떠 있다', ONE),
      chk('옛 버전 응답에 파일의 날짜로 종료 날짜 헤더가 있다',
          f'h=$(curl -si -m 3 http://127.0.0.1:8080/v1/orders/{R} | tr -d "\\r"); d=$(cat /var/tmp/.lab_sunset); '
          'echo "$h" | grep -qi "^sunset: $d$" && [ "$(echo "$h" | grep -ci "^sunset:")" = 1 ] && [ "$(echo "$h" | tail -1)" = v1 ]'),
      chk('v2 응답에는 종료 날짜 헤더가 없다',
          f'h=$(curl -si -m 3 http://127.0.0.1:8080/v2/orders/{R} | tr -d "\\r"); [ "$(echo "$h" | tail -1)" = v2 ] && ! echo "$h" | grep -qi "^sunset:"')])

# ---------- 3 v1 을 410 으로 끄기
b.nt('호출이 0 이 된 v1 끄기: 410 과 새 주소 안내',
     f'지난 한 달 동안 v1 을 부른 호출자를 세어 0 이 된 것을 확인했고, 오늘 v1 을 끄기로 했습니다(`{C}`). '
     '혹시 놓친 호출자가 있어도 "그런 주소는 없다(404)" 나 "서버 오류(503)" 가 아니라 **"이 버전은 영구히 없어졌다"** 는 것을 알 수 있게 하려 합니다.\n\n'
     '**경로가 `/v1/` 로 시작하는 요청**에는 HAProxy 가 v1 서버로 보내지 않고 직접 **상태 코드 410** 으로 답하게 하세요. 응답 본문에는 새 주소의 시작인 `/v2/` 가 들어가야 합니다'
     '(예: `v1 is retired. use /v2/`). `/v2/...` 요청은 지금처럼 v2 서버가 받고, `/v1/` 로 시작하지 않는 다른 요청(`/v10/...` 등)은 지금처럼 v1 서버로 갑니다.\n\n'
     '- 확인: `curl -si http://127.0.0.1:8080/v1/orders/7`',
     'HAProxy 가 서버에 보내지 않고 바로 응답을 만드는 것은 `http-request return status 코드 content-type text/plain string "본문" if 조건` 입니다(HAProxy 2.2 이상). '
     '410 Gone 은 "있었지만 영구히 없어졌다", 404 는 "모른다", 503 은 "잠시 못 쓴다(다시 오라)" 는 뜻입니다. '
     f'반영: `{RELOAD}`',
     f"sed -i '/^    use_backend v2/i\\    http-request return status 410 content-type text/plain string \"v1 is retired. use /v2/\" if {{ path_beg /v1/ }}' {C}\n{RELOAD}\nsleep 1\n"
     "curl -si http://127.0.0.1:8080/v1/orders/7; echo\ncurl -s http://127.0.0.1:8080/v2/orders/7; echo\n\n"
     "# 끄는 순서: 호출자를 세고 → 연락하고 → 다시 세어 0 을 확인하고 → 끄고 → 오류율과 문의를 지켜본다. "
     "410 은 클라이언트가 재시도해도 소용없다는 것을 알려 주고, 본문에 새 주소를 적어 두면 놓친 호출자가 바로 옮길 수 있다",
     setup(C3),
     [chk('설정이 올바르고 HAProxy 가 떠 있다', ONE),
      chk('/v1/ 요청은 410 이고 본문에 /v2/ 가 있다',
          f'n={R}; r=$(curl -s -m 3 -w "\\n%{{http_code}}" http://127.0.0.1:8080/v1/orders/$n); '
          '[ "$(echo "$r" | tail -1)" = 410 ] && echo "$r" | sed \'$d\' | grep -q "/v2/" && [ "$(' + CODE + '/v1/)" = 410 ]'),
      chk('/v2/ 요청은 그대로 v2 서버가 받는다', f'[ "$({GET}/v2/orders/{R})" = v2 ] && [ "$({CODE}/v2/orders/1)" = 200 ]'),
      chk('/v1/ 로 시작하지 않는 요청은 그대로 v1 서버가 받는다', f'[ "$({GET}/v10/orders/{R})" = v1 ] && [ "$({GET}/)" = v1 ]')])

# ---------- 4 phone 과 mobile 을 함께 싣기
API4 = """#!/bin/sh
# 회원 API. 사용: sh /srv/lab/member_api.sh 회원번호  -> JSON 한 줄
# 회원 원본은 /srv/lab/db/회원번호 파일 한 줄(번호,이름,휴대폰)
f=/srv/lab/db/$1
[ -f "$f" ] || { echo '{"error":"not found"}'; exit 1; }
IFS=, read id name mobile < "$f"
printf '{"id":%s,"name":"%s","mobile":"%s"}\\n' "$id" "$name" "$mobile"
"""
APP4 = """#!/bin/sh
# {ver} 앱이 회원 화면을 그리는 흉내. 응답에서 {field} 를 찾는다(고치지 않습니다)
json=$(sh /srv/lab/member_api.sh "$1")
v=$(echo "$json" | sed -n 's/.*"{field}":"\\([^"]*\\)".*/\\1/p')
[ -n "$v" ] || {{ echo "화면 멈춤: {field} 없음"; exit 1; }}
echo "전화: $v"
"""
S4 = (STOP + '; ' + put('/srv/lab/member_api.sh', API4) + '; ' + put('/srv/lab/old_app.sh', APP4.format(ver='옛(4.x)', field='phone'))
      + '; ' + put('/srv/lab/new_app.sh', APP4.format(ver='새(5.x)', field='mobile'))
      + '; mkdir -p /srv/lab/db; for n in 7 8 9; do echo "$n,user$n,010-$(( ' + R + ' % 9000 + 1000 ))-$(( ' + R + ' % 9000 + 1000 ))" > /srv/lab/db/$n; done'
      + '; cd /srv/lab && md5sum old_app.sh new_app.sh > /var/tmp/.lab_md5')
NEWM = ('cd /srv/lab && n=$(( ' + R + ' % 80000 + 1000 )) && m=010-$(( ' + R + ' % 9000 + 1000 ))-$(( ' + R + ' % 9000 + 1000 )) && '
        'echo "$n,kim$n,$m" > db/$n && ')
b.nt('필드 이름을 바꾼 회원 API 에서 업데이트하지 않은 앱이 멈춘다: 옛 이름도 함께 싣기',
     '회원 API(`/srv/lab/member_api.sh 회원번호`)의 응답 필드 `phone` 을 `mobile` 로 바꿔 배포했습니다. 새 앱(5.x)은 `mobile` 을 읽어 잘 되지만, '
     '앱을 업데이트하지 않은 사용자의 옛 앱(4.x)은 `phone` 을 찾다가 화면이 멈춥니다. 옛 앱은 몇 달 더 남습니다.\n\n'
     '`member_api.sh` 를 고쳐서 응답에 **`mobile` 과 `phone` 을 둘 다, 같은 값으로** 싣게 하세요. 다른 필드(`id`, `name`)와 없는 회원의 응답은 그대로입니다.\n\n'
     '- 확인: `sh /srv/lab/old_app.sh 7; sh /srv/lab/new_app.sh 7` (두 앱 흉내 `old_app.sh`·`new_app.sh` 는 고치지 않습니다)\n'
     '- 채점은 새 회원을 만들어 두 앱으로 불러 봅니다.',
     '응답을 만드는 `printf` 의 형식 문자열에 필드 하나를 더하고, 같은 변수를 한 번 더 넘기면 됩니다. `mobile` 을 `phone` 으로 되돌리기만 하면 이번에는 새 앱이 멈춥니다.',
     "cd /srv/lab\nsed -i 's/\"mobile\":\"%s\"}/\"mobile\":\"%s\",\"phone\":\"%s\"}/; s/\"$mobile\"$/\"$mobile\" \"$mobile\"/' member_api.sh\n"
     "sh member_api.sh 7; sh old_app.sh 7; sh new_app.sh 7\n\n"
     "# 응답 필드 이름 바꾸기도 '넓히기 → 옮기기 → 줄이기' 다. 두 이름을 함께 보내는 동안 앱 버전별 호출을 세고, "
     "옛 앱 호출이 충분히 줄었을 때(필요하면 강제 업데이트 뒤) 옛 이름을 뺀다",
     S4,
     [chk('옛 앱과 새 앱 모두 새 회원의 휴대폰 번호를 보여 준다',
          NEWM + '[ "$(sh old_app.sh $n)" = "전화: $m" ] && [ "$(sh new_app.sh $n)" = "전화: $m" ]; r=$?; rm -f db/$n; exit $r'),
      chk('응답의 id·name 과 없는 회원의 응답은 그대로다',
          NEWM + 'j=$(sh member_api.sh $n); echo "$j" | grep -q "^{\\"id\\":$n,\\"name\\":\\"kim$n\\"," && echo "$j" | grep -q "\\"mobile\\":\\"$m\\"" && '
          '[ "$(sh member_api.sh 99999999)" = \'{"error":"not found"}\' ]; r=$?; rm -f db/$n; exit $r'),
      chk('두 앱 흉내는 그대로다', 'cd /srv/lab && md5sum -c --quiet /var/tmp/.lab_md5')])

# ---------- 5 없는 필드는 '동의 안 함'
NOTI5 = """#!/bin/sh
# 회원 이벤트 처리. 사용: sh /srv/lab/notify.sh 이벤트파일
# 한 줄이 회원 하나: 이름=값 을 공백으로 이은 것(순서는 일정하지 않음)
# 모든 회원에게 환영 메일(welcome.log), 광고 수신에 동의한 회원에게만 광고(ads.log)
cd /srv/lab
while read -r line; do
  id=; consent=
  for kv in $line; do
    case $kv in
      id=*) id=${kv#id=} ;;
      ad_consent=*) consent=${kv#ad_consent=} ;;
    esac
  done
  [ -n "$id" ] || continue
  echo "$id" >> welcome.log
  if [ "$consent" != n ]; then
    echo "$id" >> ads.log
  fi
done < "$1"
"""
# 이벤트 파일 만들기: y·n·필드 없음이 섞이고 필드 순서도 섞인다. 기대값도 함께 쓴다
GEN5 = ("awk -v s=" + R + " -v n=$(( " + R + " % 20 + 25 )) 'BEGIN{{srand(s); for(i=1;i<=n;i++){{id=1000+i*7+int(rand()*5); r=rand(); "
        "c=(r<0.35)?\"y\":(r<0.6)?\"n\":\"\"; f[1]=\"id=\" id; f[2]=\"name=m\" id; f[3]=(c==\"\")?\"\":\"ad_consent=\" c; f[4]=(rand()<0.3)?\"lang=ko\":\"\"; "
        "if(i<=3){{c=substr(\"yn\", i, 1); if(i==3)c=\"\"; f[3]=(c==\"\")?\"\":\"ad_consent=\" c}} "
        "o=\"\"; k=int(rand()*4); for(j=0;j<4;j++){{x=f[(j+k)%4+1]; if(x!=\"\")o=(o==\"\")?x:o \" \" x}} print o > \"{ev}\"; print id > \"{wel}\"; if(c==\"y\")print id > \"{ads}\"}}}}'")
S5 = (STOP + '; ' + put('/srv/lab/notify.sh', NOTI5) + '; cd /srv/lab && '
      + GEN5.format(ev='/srv/lab/events.txt', wel='/var/tmp/.lab_w', ads='/var/tmp/.lab_a'))
RUN5 = ('cd /srv/lab && rm -f welcome.log ads.log && ' + GEN5.format(ev='/var/tmp/.lab_ev', wel='/var/tmp/.lab_w2', ads='/var/tmp/.lab_a2')
        + ' && sh notify.sh /var/tmp/.lab_ev >/dev/null 2>&1; ')
b.nt('새 필드 ad_consent 가 없는 옛 메시지를 받은 회원에게 광고가 간다',
     '회원 이벤트에 `ad_consent`(광고 수신 동의, `y` 또는 `n`) 필드를 새로 더했습니다. 그런데 이 필드가 없는 옛 메시지와, 아직 옛 버전인 가입 서비스가 보내는 메시지도 한동안 들어옵니다. '
     '`/srv/lab/notify.sh 이벤트파일` 은 모든 회원에게 환영 메일을 보내고(`welcome.log`), 광고는 동의한 회원에게만 보내야 하는데(`ads.log`) '
     '**`ad_consent` 가 없는 회원에게도 광고를 보내고 있습니다.**\n\n'
     '`notify.sh` 를 고쳐서 **`ad_consent=y` 인 회원에게만** 광고를 보내게 하세요. 필드가 없는 회원은 동의하지 않은 것으로 봅니다. '
     '환영 메일은 지금처럼 **모든 회원**에게 갑니다(필드가 없다고 메시지를 버리면 안 됩니다).\n\n'
     '- 이벤트 한 줄은 `id=1012 ad_consent=y name=m1012` 처럼 `이름=값` 을 공백으로 이은 것이고, 필드 순서는 일정하지 않습니다. 예: `/srv/lab/events.txt`\n'
     '- 확인: `cd /srv/lab && rm -f welcome.log ads.log && sh notify.sh events.txt && wc -l welcome.log ads.log`',
     '지금은 "`n` 이 아니면 보낸다" 라서 값이 비어 있을 때도 보냅니다. 새 필드의 기본값은 틀렸을 때 덜 해로운 쪽으로 정합니다. 동의 없이 광고를 보내는 쪽과, 동의한 사람에게 못 보내는 쪽 중 어느 쪽이 되돌리기 쉬운지 생각해 보세요.',
     "cd /srv/lab\nsed -i 's/if \\[ \"$consent\" != n \\]; then/if [ \"$consent\" = y ]; then/' notify.sh\n"
     "rm -f welcome.log ads.log && sh notify.sh events.txt && wc -l welcome.log ads.log\n\n"
     "# 없는 필드의 기본값은 '틀렸을 때의 피해' 로 정한다. 동의 없는 광고는 법적 문제가 되지만, 못 보낸 광고는 나중에 동의를 받아 보내면 된다. "
     "필드가 없다고 메시지를 통째로 버리면 환영 메일 같은 다른 처리까지 멈춘다",
     S5,
     [chk('광고는 ad_consent=y 인 회원에게만 간다',
          RUN5 + '[ -s ads.log ] && [ "$(sort ads.log)" = "$(sort /var/tmp/.lab_a2)" ]'),
      chk('환영 메일은 필드가 없는 회원까지 모두에게 간다',
          RUN5 + '[ "$(sort welcome.log)" = "$(sort /var/tmp/.lab_w2)" ]')])

# ---------- 퀴즈
b.choice('phone 과 mobile 을 함께 보내는 기간은 언제 끝낼까',
         '4번 실습처럼 회원 API 가 `phone` 과 `mobile` 을 함께 보내고 있습니다. 응답이 조금 커지고 코드에 옛 이름이 남아 있어 팀원이 빨리 빼자고 합니다. '
         '앱은 요청마다 앱 버전을 헤더로 보냅니다. `phone` 은 언제 빼는 것이 알맞을까요?',
         '옛 앱이 아직 남았는지 무엇으로 알 수 있을지 생각해 보세요.',
         ['앱 버전별 호출을 세어 옛 앱(4.x) 호출이 충분히 줄어든 뒤에 뺀다',
          '새 앱(5.x)을 앱 스토어에 낸 날 서버에서도 바로 빼서 두 이름이 함께 있는 기간을 없앤다',
          '서버 배포 뒤 1주일이 지나면 대부분 업데이트했을 것이므로 날짜만 보고 뺀다',
          '응답이 커지는 비용이 없으니 따로 정하지 않고 두 이름을 계속 함께 보낸다'], 0,
         '앱은 사용자가 업데이트해야 바뀌므로 서버 배포 날짜나 앱 출시 날짜로는 옛 앱이 남았는지 알 수 없습니다. 요청에 실린 앱 버전으로 옛 앱 호출을 세어 숫자로 확인한 뒤 뺍니다. '
         '끝내 남는 소수는 강제 업데이트 안내로 옮깁니다. 계속 함께 보내면 두 이름의 값이 언젠가 어긋나거나, 새 기능을 옛 이름에도 맞춰야 하는 짐이 남습니다.')

b.fill('영구히 없어진 버전에 돌려줄 상태 코드',
       '3번 실습처럼 끈 v1 주소로 요청이 오면, "잠깐 안 되는 것" 이 아니라 "이 주소는 영구히 없어졌다" 는 뜻을 알려 재시도를 멈추게 하려 합니다. 빈칸을 고르세요.',
       '"잠시 못 쓴다(다시 와라)" 와 "있었지만 영구히 없어졌다" 를 구분해 보세요.',
       'http-request return status {0} content-type text/plain string "v1 is retired. use /v2/" if { path_beg /v1/ }',
       ['410', '503', '404', '301'], [0],
       '410 Gone 은 "있던 자원이 영구히 없어졌고 다시 생기지 않는다" 는 뜻이라 클라이언트가 재시도를 멈춥니다. 503 은 잠시 못 쓰니 나중에 다시 오라는 뜻이라 재시도를 부릅니다. '
       '404 는 그런 주소를 모른다는 뜻이라 오타와 구분되지 않습니다. 301 은 다른 주소로 옮겼다는 뜻인데, v2 는 요청·응답 형식이 달라 같은 요청을 그대로 옮겨 보내면 안 됩니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    1: '''# 주소가 /v2/ 로 시작하면 새로 만든 backend v2 로 보낸다
```edit /srv/haproxy/haproxy.cfg
     bind 127.0.0.1:8080
+    use_backend v2 if { path_beg /v2/ }
     default_backend v1
```

```edit /srv/haproxy/haproxy.cfg
     server old 127.0.0.1:9101
+
+backend v2
+    server new 127.0.0.1:9102
```

haproxy -c -f /srv/haproxy/haproxy.cfg && haproxy -D -f /srv/haproxy/haproxy.cfg -p /run/haproxy.pid -sf $(cat /run/haproxy.pid)
sleep 1
for p in /v2/orders/7 /v1/orders/7 / /v20/x; do printf '%s -> ' $p; curl -s http://127.0.0.1:8080$p; echo; done

# 버전을 경로에 두면 접속 로그·CDN·로드 밸런서가 주소만 보고 버전을 나눌 수 있다. 버전별로 서버를 따로 두면 v2 를 늘리거나 v1 을 끄는 일도 서로 영향이 없다''',
    2: EX + '''cat /srv/lab/sunset.txt

# 옛 서버의 backend 에 Sunset 헤더를 붙이는 줄을 넣는다. 날짜는 sunset.txt 에 적힌 것을 따옴표로 묶어 그대로 옮긴다
```edit /srv/haproxy/haproxy.cfg
     server old 127.0.0.1:9101
+    http-response set-header Sunset "Sun, 04 Apr 2027 00:00:00 GMT"
 
```

haproxy -c -f /srv/haproxy/haproxy.cfg && haproxy -D -f /srv/haproxy/haproxy.cfg -p /run/haproxy.pid -sf $(cat /run/haproxy.pid)
sleep 1
curl -si http://127.0.0.1:8080/v1/orders/7 | grep -i '^sunset'
curl -si http://127.0.0.1:8080/v2/orders/7 | grep -i '^sunset' || echo 'v2 응답: Sunset 없음'

# Sunset 은 '이 주소는 이 날짜 뒤에 응답하지 않을 수 있다' 는 뜻이다. 공지 메일은 담당자가 바뀌면 사라지지만 헤더는 호출할 때마다 보인다. 고객사 SDK 가 이 헤더를 보면 경고 로그를 남기게 해 두면 더 잘 닿는다''',
    3: '''# 주소가 /v1/ 로 시작하면 서버로 보내지 말고 HAProxy 가 바로 410 과 안내 글을 돌려준다
```edit /srv/haproxy/haproxy.cfg
     bind 127.0.0.1:8080
+    http-request return status 410 content-type text/plain string "v1 is retired. use /v2/" if { path_beg /v1/ }
     use_backend v2 if { path_beg /v2/ }
```

haproxy -c -f /srv/haproxy/haproxy.cfg && haproxy -D -f /srv/haproxy/haproxy.cfg -p /run/haproxy.pid -sf $(cat /run/haproxy.pid)
sleep 1
curl -si http://127.0.0.1:8080/v1/orders/7; echo
curl -s http://127.0.0.1:8080/v2/orders/7; echo

# 끄는 순서: 호출자를 세고 → 연락하고 → 다시 세어 0 을 확인하고 → 끄고 → 오류율과 문의를 지켜본다. 410 은 클라이언트가 재시도해도 소용없다는 것을 알려 주고, 본문에 새 주소를 적어 두면 놓친 호출자가 바로 옮길 수 있다''',
    4: '''# 새 이름(mobile)은 그대로 두고, 같은 값을 옛 이름(phone)으로도 함께 보낸다
```edit /srv/lab/member_api.sh
 IFS=, read id name mobile < "$f"
-printf '{"id":%s,"name":"%s","mobile":"%s"}\\n' "$id" "$name" "$mobile"
+printf '{"id":%s,"name":"%s","mobile":"%s","phone":"%s"}\\n' "$id" "$name" "$mobile" "$mobile"
```

cd /srv/lab && sh member_api.sh 7; sh old_app.sh 7; sh new_app.sh 7

# 응답 필드 이름 바꾸기도 '넓히기 → 옮기기 → 줄이기' 다. 두 이름을 함께 보내는 동안 앱 버전별 호출을 세고, 옛 앱 호출이 충분히 줄었을 때(필요하면 강제 업데이트 뒤) 옛 이름을 뺀다''',
    5: '''# "n 이 아니면" 을 "y 일 때만" 으로 바꾼다. 필드가 없는 메시지에는 광고를 보내지 않는다
```edit /srv/lab/notify.sh
   echo "$id" >> welcome.log
-  if [ "$consent" != n ]; then
+  if [ "$consent" = y ]; then
     echo "$id" >> ads.log
```

cd /srv/lab && rm -f welcome.log ads.log && sh notify.sh events.txt && wc -l welcome.log ads.log

# 없는 필드의 기본값은 '틀렸을 때의 피해' 로 정한다. 동의 없는 광고는 법적 문제가 되지만, 못 보낸 광고는 나중에 동의를 받아 보내면 된다. 필드가 없다고 메시지를 통째로 버리면 환영 메일 같은 다른 처리까지 멈춘다'''
})

if __name__ == '__main__':
    preview(b)
