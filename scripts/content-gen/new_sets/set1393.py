import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1393: 시스템 설계 단원 82(작은 설계 종합) 쉬운 실습 3 — 퀴즈 838 바로 뒤(1058 손연습 앞)에 둔다. 실습 4개 + 퀴즈 2개(객관식·빈칸).
# 근거: 2026-12-22 Jiho "계속 하자", "여러분야를 채워도 될듯"(시스템 설계 실습 비율 37.3%, 다른 비공개 분야 대부분 47% 이상),
#   규칙(2026-12-02) "퀴즈로 배웠으면 실습을 해주는 구조". 790·838 에서 "조건이 바뀌면 답이 바뀐다" 로만 고른 판단 넷을 손으로 한다:
#   790:4(단축 URL 은 301 대신 302 + 오래 저장하지 않게, 막은 링크는 경고), 790:7(과금용 순 방문자는 근사·서버별 합이 아니라 로그 전체로 정확히),
#   838:2(Redis 없이 1분 늦어도 되는 순위표는 1분마다 미리 계산해 두고 읽기), 838:4(결제하는 10분 동안 잡은 좌석은 만료 시각으로, 정리 작업 없이).
# 겹침 점검(2026-12-22, 분야 전체 실습 제목 + new_sets·migrations·02_content_snapshot 을 영어 명령과 한국어 표현으로 grep:
#   301·302·redirect·Cache-Control·http-after-response·blocked·순 방문자·HyperLogLog·PFCOUNT·zcat·RANK()·순위·snapshot·held·held_until·좌석·만료):
#   1084:1(Redis 좌석 여러 개 한꺼번에)·1084:2(HyperLogLog 근사 순 방문자)·1058:1·2(Redis 정렬 집합 순위, 동점은 먼저 한 사람),
#   1083:2(TCC: 정리 작업이 만료된 임시 예약을 풂), 1081:2(요약 표를 새로 만들어 한순간에 바꾸기), 637(DB 분야 갱신 손실·조건부 갱신),
#   1080:4(HAProxy 캐시를 정적 파일에만), 1112:2(HAProxy map 으로 요금제 한도), 523·675·732(DB 분야 RANK() 윈도 함수 문법 연습).
#   겹치지 않게:
#   1 리다이렉트 상태 코드와 캐시 머리글(HAProxy 가 직접 만든 응답에 붙이는 http-after-response). 1080:4·1112:2 는 캐시·한도다.
#   2 정확한 고유 수를 여러 서버·돌린(rotate) 로그 전체에서 한 번에 세기. 1084:2 는 근사(PFCOUNT)다.
#   3 순위를 "조회 때" 가 아니라 "1분 작업" 에서 계산해 두고 조회는 키 하나만 읽게(채점이 읽은 행 수를 봄). 1058 은 Redis 정렬 집합, 523 류는 RANK() 문법이다.
#     표를 바꿔 끼우는 방법(1081:2)은 요구하지 않는다.
#   4 만료가 지난 held 를 조건부 UPDATE 의 조건에 넣어 정리 작업 없이 다시 잡기, 만료된 잡기로는 결제 거절. 1083:2 는 정리 작업이 푸는 방식, 1084:1 은 Redis 다.
# 샌드박스 linux-db(etude-linux-db: MariaDB 10.6, haproxy 2.4.30, curl, gzip, sh=dash, python3 없음). DB 는 setup 이 DBUP 로 띄운다. 학습자는 root.
#   HAProxy 2.4.30 실측: http-request redirect 의 302 응답에는 cache-control: no-cache 를 스스로 붙이고 301 에는 붙이지 않는다.
#   http-response 규칙은 redirect·return 응답에 적용되지 않고, http-after-response 는 적용된다.

def put(path, text):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"

def up(t, files, extra=''):
    D = f'/srv/lab/{t}'
    return (f"umask 022; rm -rf {D}; mkdir -p {D}; " + '; '.join(put(f'{D}/{n}', x) for n, x in files)
            + '; chmod +x ' + ' '.join(f'{D}/{n}' for n, x in files if n.endswith('.sh')) + (('; ' + extra) if extra else ''))

RND = "r=$(od -An -N4 -tu4 /dev/urandom | tr -d ' '); "
RD = "rd() { mariadb -N -e \"SHOW GLOBAL STATUS WHERE Variable_name IN ('Handler_read_next','Handler_read_rnd_next','Handler_read_prev')\" | awk '{ s += $2 } END { print s }'; }; "

b = SetBuilder(1393, '순위표·좌석·짧은 주소 더 단단하게 만들기 실습: 막아도 열리는 단축 URL, 두 번 세는 과금 방문자, Redis 없는 순위표, 떠난 사람이 잡고 있는 좌석',
               '앞 퀴즈에서 "조건이 바뀌면 답이 바뀐다" 로 고른 판단을 HAProxy·셸·MariaDB 로 해 봅니다. 단축 URL 을 302 로 바꾸고 막은 링크에 경고를 보이고, '
               '과금용 순 방문자를 모든 서버의 로그로 정확히 세고, 순위를 1분마다 미리 계산해 두고, 결제하는 10분 동안 잡은 좌석을 만료 시각으로 풉니다.',
               'linux-db', '시스템 설계', 82, 0, '🧩',
               [{"title": "HAProxy 2.4: http-request redirect", "url": "https://docs.haproxy.org/2.4/configuration.html#4.2-http-request%20redirect"},
                {"title": "HAProxy 2.4: http-after-response", "url": "https://docs.haproxy.org/2.4/configuration.html#4.2-http-after-response"},
                {"title": "MDN: HTTP 301·302 와 캐시", "url": "https://developer.mozilla.org/en-US/docs/Web/HTTP/Redirections"},
                {"title": "MariaDB RANK", "url": "https://mariadb.com/kb/en/rank/"}], 1393)
b.use_case = '단축 URL·과금 집계·순위표·좌석 예약처럼 조건 하나로 답이 갈리는 작은 서비스를 실제 설정과 쿼리로 바꿀 때 그대로 쓸 수 있어요.'

# ---------------------------------------------------------------- 1 301 → 302, 막은 링크
D1 = '/srv/lab/q1'
C1 = f'{D1}/haproxy.cfg'
CFG1 = f'''defaults
    mode http
    timeout connect 1s
    timeout client 5s
    timeout server 5s

frontend short
    bind 127.0.0.1:8581
    # 짧은 주소 -> 목적지(links.map: "경로 목적지" 한 줄씩)
    http-request redirect code 301 location %[path,map({D1}/links.map)] if {{ path,map({D1}/links.map) -m found }}
    http-request return status 404 content-type text/plain string "no such link"
    # 서버 부하를 줄이려고 브라우저가 1년 동안 저장하게 했다
    http-after-response set-header Cache-Control "public, max-age=31536000"
'''
LINKS1 = '/sale1 https://example.com/spring-sale\n/doc7 https://example.com/docs/setup\n/pr1ze https://example.com/free-prize\n/team3 https://example.com/team\n'
BLOCK1 = '/pr1ze\n'
START1 = f"haproxy -D -f {C1} -p /run/haproxy-q1.pid"
RELOAD1 = f"haproxy -D -f {C1} -p /run/haproxy-q1.pid -sf $(cat /run/haproxy-q1.pid)"
S1 = up('q1', [('haproxy.cfg', CFG1), ('links.map', LINKS1), ('blocked.lst', BLOCK1)],
        f"[ -f /run/haproxy-q1.pid ] && kill $(cat /run/haproxy-q1.pid) 2>/dev/null; sleep 0.3; {START1}; "
        "i=0; while ! nc -z 127.0.0.1 8581 2>/dev/null && [ $i -lt 30 ]; do sleep 0.1; i=$((i+1)); done")
SOL1 = f'''cd {D1}; cat haproxy.cfg links.map blocked.lst
curl -sI http://127.0.0.1:8581/sale1; curl -sI http://127.0.0.1:8581/pr1ze     # 301 에 1년 저장, 막은 링크도 그대로 보낸다
cat > {C1} <<'EOF'
defaults
    mode http
    timeout connect 1s
    timeout client 5s
    timeout server 5s

frontend short
    bind 127.0.0.1:8581
    # 막은 링크는 이동시키지 않고 경고 화면
    http-request return status 200 content-type "text/html; charset=utf-8" string "<h1>blocked link</h1>" if {{ path -f {D1}/blocked.lst }}
    # 짧은 주소 -> 목적지(links.map: "경로 목적지" 한 줄씩)
    http-request redirect code 302 location %[path,map({D1}/links.map)] if {{ path,map({D1}/links.map) -m found }}
    http-request return status 404 content-type text/plain string "no such link"
    # 모든 클릭이 서버를 거치게 브라우저가 저장하지 않게 한다
    http-after-response set-header Cache-Control no-store
EOF
haproxy -c -f {C1} && {RELOAD1}
sleep 0.5; curl -sI http://127.0.0.1:8581/sale1; curl -si http://127.0.0.1:8581/pr1ze; echo; curl -s http://127.0.0.1:8581/nope; echo

# 301 은 브라우저와 중간 캐시가 오래 저장해, 저장한 사람의 다음 클릭은 서버에 오지 않는다(클릭 수가 빠지고, 막거나 목적지를 고쳐도 반영되지 않음)
# 302 에 오래 저장하지 않게 하면 모든 클릭이 서버를 거친다. HAProxy 가 직접 만든 응답(redirect·return)에 머리글을 붙이는 것은 http-after-response 다
# 막은 링크 규칙은 redirect 보다 앞에 둔다. HAProxy 는 http-request 규칙을 위에서부터 보고 처음 끝나는 규칙에서 멈춘다'''
G1 = (RND + f'D={D1}; cp $D/links.map /tmp/.q1_links; cp $D/blocked.lst /tmp/.q1_blocked; haproxy -c -q -f {C1} || exit 1; '
      'P=/n$r; B=/b$r; echo "$P https://example.com/go/$r" >> $D/links.map; echo "$B https://example.com/bad/$r" >> $D/links.map; echo "$B" >> $D/blocked.lst; '
      f'{RELOAD1} >/dev/null 2>&1; i=0; while ! curl -s -o /dev/null -w "%{{http_code}}" http://127.0.0.1:8581$P | grep -q "^30" && [ $i -lt 30 ]; do sleep 0.1; i=$((i+1)); done; sleep 0.3; ')
G1END = f'cp /tmp/.q1_links $D/links.map; cp /tmp/.q1_blocked $D/blocked.lst; {RELOAD1} >/dev/null 2>&1; sleep 0.3; '
CC1 = ("cc_ok() { v=$(grep -i '^cache-control:' $1 | tr -d '\\r' | cut -d: -f2- | tr 'A-Z' 'a-z'); [ -n \"$v\" ] || return 1; "
       "echo \"$v\" | grep -q 'no-store\\|no-cache' && return 0; m=$(echo \"$v\" | sed -n 's/.*max-age=\\([0-9]*\\).*/\\1/p'); [ -n \"$m\" ] && [ \"$m\" -le 300 ]; }; ")
b.nt('단축 URL 이 301 이라 막은 악성 링크가 계속 열린다',
     f'단축 URL 서비스는 HAProxy(`127.0.0.1:8581`, 설정 `{C1}`)가 `links.map` 의 목적지로 **301** 로 보내고, 서버 부하를 줄이려고 브라우저가 **1년 동안 저장**하게 했습니다. '
     '그러자 한 번 누른 사람의 다음 클릭은 서버에 오지 않아 클릭 수가 빠지고, 운영팀이 신고된 악성 링크를 `blocked.lst` 에 적어도 막히지 않습니다. '
     '읽기 부하는 이미 여유 있게 감당하고 있고, 목적지는 바깥 사이트라 고칠 수 없습니다.\n\n'
     f'- 지금 상태 확인: `cd {D1}; cat haproxy.cfg links.map blocked.lst; curl -sI http://127.0.0.1:8581/sale1; curl -sI http://127.0.0.1:8581/pr1ze`\n\n'
     '설정을 고쳐 다음을 지키게 하세요.\n\n'
     '- 링크는 **302** 로 보내고, 브라우저가 오래 저장하지 않게 `Cache-Control` 을 `no-store` 나 `no-cache`(또는 `max-age` 300초 이하)로 답합니다.\n'
     '- `blocked.lst` 에 적힌 경로는 이동시키지 않고 상태 200 의 경고 화면(내용은 자유)을 보여 줍니다(`Location` 머리글 없음).\n'
     '- `links.map` 에 없는 경로는 지금처럼 404 입니다.\n\n'
     f'고친 뒤 `haproxy -c -f {C1}` 로 검사하고 `{RELOAD1}` 로 다시 띄웁니다(목록 파일을 바꿀 때도 다시 띄워야 읽습니다). '
     '`curl -sI 주소` 는 응답 머리글만 보여 줍니다. 채점은 두 목록에 처음 보는 경로를 더하고 다시 띄워 봅니다.',
     'HAProxy 의 `http-request` 규칙은 위에서부터 보고, redirect·return 처럼 응답을 끝내는 규칙을 만나면 멈춥니다. 그래서 막는 규칙이 보내는 규칙보다 앞에 있어야 합니다. '
     '목록 파일에 경로가 있는지는 `if { path -f 파일 }` 로 보고, 상태를 고른 응답은 `http-request return status 200 content-type text/html string "글"` 로 만듭니다. '
     'HAProxy 가 직접 만든 응답에도 머리글은 `http-after-response` 규칙이 붙입니다.',
     SOL1, S1,
     [chk('링크는 302 로 보내고 오래 저장하게 하지 않는다',
          G1 + CC1 + 'curl -s -D /tmp/.q1_h -o /dev/null http://127.0.0.1:8581$P; s=$(head -n 1 /tmp/.q1_h | cut -d" " -f2); '
          'l=$(grep -i "^location:" /tmp/.q1_h | tr -d "\\r" | cut -d" " -f2); cc_ok /tmp/.q1_h; c=$?; '
          'curl -s -D /tmp/.q1_h2 -o /dev/null http://127.0.0.1:8581/sale1; s2=$(head -n 1 /tmp/.q1_h2 | cut -d" " -f2); cc_ok /tmp/.q1_h2; c2=$?; '
          + G1END + '[ "$s" = 302 ] && [ "$l" = "https://example.com/go/$r" ] && [ $c = 0 ] && [ "$s2" = 302 ] && [ $c2 = 0 ]'),
      chk('막은 링크는 이동시키지 않고 경고 화면을 보여 준다',
          G1 + 'ok=1; for x in $B /pr1ze; do curl -s -D /tmp/.q1_h -o /dev/null http://127.0.0.1:8581$x; s=$(head -n 1 /tmp/.q1_h | cut -d" " -f2); '
          '[ "$s" = 200 ] && ! grep -qi "^location:" /tmp/.q1_h || ok=0; done; ' + G1END + '[ $ok = 1 ]'),
      chk('없는 경로는 지금처럼 404 다',
          f'haproxy -c -q -f {C1} || exit 1; s=$(curl -s -o /dev/null -w "%{{http_code}}" http://127.0.0.1:8581/none$(od -An -N2 -tu2 /dev/urandom | tr -d " ")); [ "$s" = 404 ]')])

# ---------------------------------------------------------------- 2 과금용 정확한 순 방문자
D2 = '/srv/lab/q2'
BILL2 = f'''#!/bin/sh
# 광고 과금용 링크별 순 방문자 수(하루 뒤 정산 때 돌린다). 사용: billing.sh 날짜(예: 2026-12-21)
# 출력: "링크 순방문자수" 한 줄씩, 링크 이름순.  로그 줄: "시각(UTC) 링크 방문자ID"
D={D2}
for f in $D/logs/*.log; do                                    # 웹 서버마다
  grep "^$1T" $f | awk '{{ print $2, $3 }}' | sort -u          # 그 서버에서 링크·방문자 쌍을 한 번씩
done | awk '{{ c[$1]++ }} END {{ for (k in c) print k, c[k] }}' | sort
'''
# 로그: 웹 서버 셋, 하루에 한 번 돌림(log → log.1 → log.2.gz). 같은 방문자가 여러 서버·여러 파일에 나온다
GEN2 = ('gen() { s=$1; mkdir -p $D/logs; rm -f $D/logs/*; for w in 1 2 3; do for part in 0 1 2; do '
        'awk -v s=$((s + w * 10 + part)) -v w=$w -v part=$part \'BEGIN { srand(s); split("2026-12-19 2026-12-20 2026-12-21 2026-12-22", dd, " "); '
        'n = 150 + int(rand() * 80); for (i = 0; i < n; i++) { d = dd[4 - part - int(rand() * 2)]; '
        'printf "%sT%02d:%02d:%02dZ %s v%03d\\n", d, int(rand() * 24), int(rand() * 60), int(rand() * 60), substr("abcde", 1 + int(rand() * 5), 1) "x" int(rand() * 3), int(rand() * 90) } }\' > /tmp/.q2_part; '
        'case $part in 0) cat /tmp/.q2_part > $D/logs/web$w.log ;; 1) cat /tmp/.q2_part > $D/logs/web$w.log.1 ;; 2) gzip -c /tmp/.q2_part > $D/logs/web$w.log.2.gz ;; esac; '
        'done; done; rm -f /tmp/.q2_part; }; ')
S2 = up('q2', [('billing.sh', BILL2)], f'D={D2}; ' + GEN2 + 'gen 2112')
SOL2 = f'''cd {D2}; ls logs; head -n 3 logs/web1.log; zcat logs/web1.log.2.gz | head -n 2
./billing.sh 2026-12-21 | head -n 5
grep -h "^2026-12-21T" logs/*.log | grep " ax1 " | awk '{{ print $3 }}' | sort | uniq -d | head -n 3   # 서버 두 곳에 나온 같은 방문자
cat > {D2}/billing.sh <<'EOF'
#!/bin/sh
# 광고 과금용 링크별 순 방문자 수(하루 뒤 정산 때 돌린다). 사용: billing.sh 날짜(예: 2026-12-21)
# 출력: "링크 순방문자수" 한 줄씩, 링크 이름순.  로그 줄: "시각(UTC) 링크 방문자ID"
D={D2}
zcat -f $D/logs/* | grep "^$1T" | awk '{{ print $2, $3 }}' | sort -u | awk '{{ c[$1]++ }} END {{ for (k in c) print k, c[k] }}' | sort
EOF
./billing.sh 2026-12-21 | head -n 5

# 서버마다 센 수를 더하면 같은 방문자가 다른 서버로 들어온 만큼 두 번 세어져 과다 청구가 된다
# 정산은 하루 뒤라 실시간일 필요가 없으니, 모든 서버·돌린 로그를 한데 모아 (링크, 방문자) 쌍을 한 번씩만 센다
# zcat -f 는 압축된 파일은 풀고, 압축되지 않은 파일은 그대로 내보낸다'''
EXP2 = ("exp2() { zcat -f $D/logs/* | grep \"^$1T\" | awk '{ print $2, $3 }' | sort -u | awk '{ c[$1]++ } END { for (k in c) print k, c[k] }' | sort; }; ")
G2 = RND + f'D={D2}; rm -rf /tmp/.q2_logs_bak; cp -r $D/logs /tmp/.q2_logs_bak; ' + GEN2 + EXP2
G2END = 'rm -rf $D/logs; mv /tmp/.q2_logs_bak $D/logs; '
b.nt('광고주에게 청구할 순 방문자가 서버 수만큼 부풀었다',
     f'단축 URL 의 방문자당 광고 과금을 하루 뒤 정산 때 `{D2}/billing.sh 날짜` 로 셉니다. 근사값은 쓸 수 없고 같은 방문자를 두 번 세도 과다 청구입니다. '
     f'웹 서버 셋(web1~3)이 방문을 `{D2}/logs/` 에 남기고, 로그는 하루에 한 번 돌려(`web1.log` → `web1.log.1` → `web1.log.2.gz`) 그날의 방문이 여러 파일에 흩어집니다. '
     '그런데 지금 스크립트는 서버마다 센 수를 더하고, 지금 쓰는 `.log` 파일만 읽습니다.\n\n'
     f'- 지금 상태 확인: `cd {D2}; ls logs; head -n 3 logs/web1.log; ./billing.sh 2026-12-21 | head -n 5` '
     '(로그 줄은 `시각(UTC) 링크 방문자ID`. 같은 방문자가 여러 서버에 나오는지 `grep -h "^2026-12-21T" logs/*.log | grep " ax1 " | awk \'{ print $3 }\' | sort | uniq -d` 로 보세요)\n\n'
     '`billing.sh` 를 고쳐, 그날(UTC 날짜가 인자와 같은 줄)의 링크마다 **서로 다른 방문자 수**를 모든 서버·모든 로그 파일(돌린 파일과 `.gz` 포함)을 합쳐 정확히 세게 하세요. '
     '출력 모양(`링크 수`, 링크 이름순)은 그대로입니다.\n\n'
     '`zcat -f 파일들` 은 `.gz` 는 풀고 압축되지 않은 파일은 그대로 이어서 내보냅니다. 채점은 처음 보는 로그로 여러 날짜를 세어 봅니다.',
     '서버마다 따로 `sort -u` 하면 서버 사이의 중복은 남습니다. 모든 파일을 한 흐름으로 이은 뒤 (링크, 방문자) 쌍을 한 번만 남기고 세세요. '
     '`grep "^$1T"` 처럼 날짜 뒤의 `T` 까지 붙여 찾으면 다른 칸에 같은 글이 있어도 섞이지 않습니다.',
     SOL2, S2,
     [chk('모든 서버·로그 파일을 합쳐 링크마다 서로 다른 방문자를 정확히 센다',
          G2 + 'ok=1; for s in $((r % 50000)) $((r % 50000 + 77)); do gen $s; for d in 2026-12-20 2026-12-21; do '
          'GOT=$(timeout 8 $D/billing.sh $d 2>/dev/null); E=$(exp2 $d); [ -n "$E" ] && [ "$GOT" = "$E" ] || ok=0; done; done; ' + G2END + '[ $ok = 1 ]')])

# ---------------------------------------------------------------- 3 1분마다 미리 계산한 순위
D3 = '/srv/lab/q3'
MYRANK3 = '''#!/bin/sh
# 게임의 "내 순위". 초당 수만 번 불린다. 사용: myrank.sh 사용자   출력: "rank 순위 score 점수" 또는 "not found"
s=$(mariadb -N game -e "SELECT score FROM scores WHERE user = '$1'")
[ -n "$s" ] || { echo "not found"; exit 0; }
r=$(mariadb -N game -e "SELECT COUNT(*) + 1 FROM scores WHERE score > $s")     # 부를 때마다 나보다 높은 사람을 센다
echo "rank $r score $s"
'''
REFRESH3 = '''#!/bin/sh
# cron 이 1분마다 부른다. 지금은 할 일이 없다.
exit 0
'''
GAME3 = ("mariadb -e \"DROP DATABASE IF EXISTS game; CREATE DATABASE game; USE game; "
         "CREATE TABLE scores (user VARCHAR(20) PRIMARY KEY, score INT NOT NULL, KEY k_score (score)) ENGINE=InnoDB; "
         "INSERT INTO scores SELECT CONCAT('p', seq), (seq * 7919) % 4001 FROM seq_1_to_30000;\"")
S3 = DBUP + '; ' + GAME3 + '; ' + up('q3', [('myrank.sh', MYRANK3), ('refresh.sh', REFRESH3)])
SOL3 = f'''cd {D3}; ./myrank.sh p17; ./myrank.sh p29999
mariadb -N -e "SHOW GLOBAL STATUS LIKE 'Handler_read_next'"; ./myrank.sh p29999; mariadb -N -e "SHOW GLOBAL STATUS LIKE 'Handler_read_next'"   # 한 번에 수만 행
cat > {D3}/refresh.sh <<'EOF'
#!/bin/sh
# cron 이 1분마다 부른다. 순위를 한 번 계산해 rank_snapshot 에 둔다(같은 점수는 같은 순위, 다음 순위는 건너뜀).
mariadb game -e "
CREATE TABLE IF NOT EXISTS rank_snapshot (user VARCHAR(20) PRIMARY KEY, score INT NOT NULL, rnk INT NOT NULL) ENGINE=InnoDB;
START TRANSACTION;
DELETE FROM rank_snapshot;
INSERT INTO rank_snapshot SELECT user, score, RANK() OVER (ORDER BY score DESC) FROM scores;
COMMIT;"
EOF
cat > {D3}/myrank.sh <<'EOF'
#!/bin/sh
# 게임의 "내 순위". 초당 수만 번 불린다. 사용: myrank.sh 사용자   출력: "rank 순위 score 점수" 또는 "not found"
o=$(mariadb -N game -e "SELECT CONCAT('rank ', rnk, ' score ', score) FROM rank_snapshot WHERE user = '$1'")   # 기본 키로 한 행만 읽는다
[ -n "$o" ] && echo "$o" || echo "not found"
EOF
./refresh.sh; ./myrank.sh p17; ./myrank.sh p29999
mariadb -N -e "SHOW GLOBAL STATUS LIKE 'Handler_read_next'"; ./myrank.sh p29999; mariadb -N -e "SHOW GLOBAL STATUS LIKE 'Handler_read_next'"

# 순위가 1분 늦어도 되면 무거운 계산은 1분에 한 번만 하고, 초당 수만 번의 조회는 미리 계산한 결과에서 키 하나만 읽는다
# RANK() 는 같은 점수에 같은 순위를 주고 다음 순위를 건너뛴다(1, 2, 2, 4). 지운 뒤 다시 넣는 것을 한 트랜잭션으로 하면 조회가 빈 표를 보지 않는다
# 실제로는 이 계산을 바쁜 주 DB 대신 읽기 복제본에서 돌린다'''
G3 = RND + RD + f'D={D3}; '
EXP3 = ("exp3() { mariadb -N game -e \"SELECT CONCAT('rank ', r, ' score ', score) FROM (SELECT user, score, RANK() OVER (ORDER BY score DESC) r FROM scores) t WHERE user = '$1'\"; }; ")
b.nt('"내 순위" 를 부를 때마다 수만 명을 센다',
     f'게임의 "내 순위" 는 `{D3}/myrank.sh 사용자` 가 부를 때마다 나보다 점수가 높은 사람을 셉니다(DB `game`, 표 `scores`, 3만 명). 초당 수만 번 불려 DB 가 버티지 못합니다. '
     '순위는 **1분 늦게 반영돼도 괜찮고**, 운영 사정으로 Redis 같은 새 저장소는 들일 수 없습니다.\n\n'
     f'- 지금 상태 확인: `cd {D3}; ./myrank.sh p17; mariadb -N -e "SHOW GLOBAL STATUS LIKE \'Handler_read_next\'"; ./myrank.sh p29999; '
     'mariadb -N -e "SHOW GLOBAL STATUS LIKE \'Handler_read_next\'"` (두 값의 차이가 한 번 부를 때 읽은 행 수입니다)\n\n'
     '두 스크립트를 고치세요.\n\n'
     '- `refresh.sh`(cron 이 1분마다 부름): `scores` 로 모든 사람의 순위를 계산해 표 `game.rank_snapshot` 에 둡니다. 칸은 `user`(기본 키), `score`, `rnk` 이고, '
     '순위는 점수가 높을수록 앞이며 **같은 점수는 같은 순위, 그다음 순위는 그 수만큼 건너뜁니다**(1, 2, 2, 4). 표가 없으면 만듭니다.\n'
     '- `myrank.sh`: `rank_snapshot` 에서 그 사람의 한 행만 읽어 지금과 같은 모양(`rank 순위 score 점수`, 없으면 `not found`)으로 찍습니다. `scores` 는 읽지 않습니다.\n\n'
     '`RANK() OVER (ORDER BY score DESC)` 는 같은 점수에 같은 순위를 주고 다음 순위를 건너뛰는 윈도 함수입니다. '
     '채점은 점수를 바꾸고 처음 보는 사람을 더한 뒤 `refresh.sh` 를 불러 순위를 맞춰 보고, 조회 한 번에 읽는 행 수와 1분 작업 전후의 값을 봅니다.',
     '`INSERT INTO rank_snapshot SELECT user, score, RANK() OVER (ORDER BY score DESC) FROM scores` 처럼 계산과 넣기를 한 문장으로 할 수 있습니다. '
     '다시 계산하기 전에 옛 행을 지우고, 지우기와 넣기를 `START TRANSACTION; ... COMMIT;` 으로 묶으면 그사이 조회가 빈 표를 보지 않습니다.',
     SOL3, S3,
     [chk('1분 작업이 만든 순위가 맞다(같은 점수는 같은 순위)',
          G3 + EXP3 + 'N=n$r; T=$(mariadb -N game -e "SELECT score FROM scores WHERE user = \'p$((r % 30000 + 1))\'"); '
          'mariadb game -e "UPDATE scores SET score = (score + $r) % 4001 WHERE user LIKE \'p1%7\'; INSERT INTO scores VALUES (\'$N\', $T)"; '
          'timeout 10 $D/refresh.sh >/dev/null 2>&1; ok=1; for u in $N p$((r % 30000 + 1)) p1007 p17 p29999 p$((r % 997 + 1)) p8; do '
          '[ "$(timeout 5 $D/myrank.sh $u 2>/dev/null)" = "$(exp3 $u)" ] || ok=0; done; [ "$(timeout 5 $D/myrank.sh nobody$r)" = "not found" ] || ok=0; '
          'sn=$(mariadb -N game -e "SELECT (SELECT COUNT(*) FROM rank_snapshot) = (SELECT COUNT(*) FROM scores)" 2>/dev/null); '
          'mariadb game -e "DELETE FROM scores WHERE user = \'$N\'"; [ $ok = 1 ] && [ "$sn" = 1 ]'),
      chk('조회는 미리 계산한 한 행만 읽고, 1분 작업 뒤에 바뀐다',
          G3 + EXP3 + 'U=p$((r % 29000 + 500)); timeout 10 $D/refresh.sh >/dev/null 2>&1; b0=$(timeout 5 $D/myrank.sh $U); '
          'mariadb game -e "UPDATE scores SET score = 4000 + $r % 7 WHERE user = \'$U\'"; '
          'a=$(rd); b1=$(timeout 5 $D/myrank.sh $U); z=$(rd); timeout 10 $D/refresh.sh >/dev/null 2>&1; b2=$(timeout 5 $D/myrank.sh $U); e2=$(exp3 $U); '
          '[ -n "$b0" ] && [ "$b1" = "$b0" ] && [ $((z - a)) -le 10 ] && [ "$b2" = "$e2" ] && [ "$b2" != "$b0" ]')])

# ---------------------------------------------------------------- 4 만료 시각으로 잡은 좌석
D4 = '/srv/lab/q4'
HOLD4 = '''#!/bin/sh
# 좌석을 고르면 결제하는 10분 동안 잡아 둔다. 사용: hold.sh 좌석번호 사용자   출력: ok 또는 taken
n=$(mariadb -N ticket -e "UPDATE seats SET status = 'held', holder = '$2', held_until = NOW() + INTERVAL 10 MINUTE
                          WHERE id = $1 AND status = 'free'; SELECT ROW_COUNT();")
[ "$n" = 1 ] && echo ok || echo taken
'''
PAY4 = '''#!/bin/sh
# 결제가 끝나면 부른다. 사용: pay.sh 좌석번호 사용자   출력: ok 또는 fail
n=$(mariadb -N ticket -e "UPDATE seats SET status = 'sold' WHERE id = $1 AND status = 'held' AND holder = '$2'; SELECT ROW_COUNT();")
[ "$n" = 1 ] && echo ok || echo fail
'''
TICKET4 = ("mariadb -e \"DROP DATABASE IF EXISTS ticket; CREATE DATABASE ticket; USE ticket; "
           "CREATE TABLE seats (id INT PRIMARY KEY, status ENUM('free','held','sold') NOT NULL DEFAULT 'free', holder VARCHAR(20) NULL, held_until DATETIME NULL) ENGINE=InnoDB; "
           "INSERT INTO seats (id) SELECT seq FROM seq_1_to_60; "
           "UPDATE seats SET status = 'held', holder = CONCAT('gone', id), held_until = NOW() - INTERVAL 2 HOUR WHERE id % 5 = 0; "
           "UPDATE seats SET status = 'held', holder = CONCAT('paying', id), held_until = NOW() + INTERVAL 8 MINUTE WHERE id % 7 = 0; "
           "UPDATE seats SET status = 'sold', holder = CONCAT('buyer', id), held_until = NULL WHERE id % 11 = 0;\"")
S4 = DBUP + '; ' + TICKET4 + '; ' + up('q4', [('hold.sh', HOLD4), ('pay.sh', PAY4)])
SOL4 = f'''cd {D4}; mariadb ticket -e "SELECT status, COUNT(*), SUM(held_until < NOW()) AS expired FROM seats GROUP BY status"
./hold.sh 5 mina     # 두 시간 전에 떠난 사람이 잡은 좌석인데 taken
cat > {D4}/hold.sh <<'EOF'
#!/bin/sh
# 좌석을 고르면 결제하는 10분 동안 잡아 둔다. 사용: hold.sh 좌석번호 사용자   출력: ok 또는 taken
n=$(mariadb -N ticket -e "UPDATE seats SET status = 'held', holder = '$2', held_until = NOW() + INTERVAL 10 MINUTE
                          WHERE id = $1 AND (status = 'free' OR (status = 'held' AND held_until < NOW())); SELECT ROW_COUNT();")
[ "$n" = 1 ] && echo ok || echo taken
EOF
cat > {D4}/pay.sh <<'EOF'
#!/bin/sh
# 결제가 끝나면 부른다. 사용: pay.sh 좌석번호 사용자   출력: ok 또는 fail
n=$(mariadb -N ticket -e "UPDATE seats SET status = 'sold' WHERE id = $1 AND status = 'held' AND holder = '$2' AND held_until >= NOW(); SELECT ROW_COUNT();")
[ "$n" = 1 ] && echo ok || echo fail
EOF
./hold.sh 5 mina; ./hold.sh 7 mina; ./pay.sh 5 mina; mariadb ticket -e "SELECT * FROM seats WHERE id IN (5, 7)"

# 만료 시각을 함께 적어 두면 아무도 풀어 주지 않아도 시간이 지나면 저절로 다시 잡을 수 있다(조건부 UPDATE 의 조건에 "만료가 지난 held" 를 넣음)
# 조건과 바꾸기가 UPDATE 한 문장이라, 여러 사람이 동시에 눌러도 바뀐 행이 1개인 요청은 하나뿐이다
# 결제도 만료 전인지 함께 본다. 만료 뒤에는 다른 사람이 잡았을 수 있다. 정리 작업은 표를 깔끔하게 할 뿐 정확성에는 필요 없다'''
G4 = (RND + 'Q() { mariadb -N ticket -e "$1"; }; ' + f'D={D4}; ' + 'A=$((100 + r % 800)); U=u$r; '
      'Q "DELETE FROM seats WHERE id >= 100; INSERT INTO seats VALUES '
      '($A, \'held\', \'old$r\', NOW() - INTERVAL 30 SECOND), ($A + 1, \'held\', \'now$r\', NOW() + INTERVAL 9 MINUTE), ($A + 2, \'sold\', \'b$r\', NULL), '
      '($A + 3, \'free\', NULL, NULL), ($A + 4, \'held\', \'old$r\', NOW() - INTERVAL 3 HOUR), ($A + 5, \'held\', \'$U\', NOW() - INTERVAL 5 SECOND), '
      '($A + 6, \'held\', \'$U\', NOW() + INTERVAL 5 MINUTE)"; ')
G4END = 'Q "DELETE FROM seats WHERE id >= 100"; '
b.nt('결제 화면을 닫고 떠난 사람이 잡은 좌석이 영영 안 풀린다',
     f'공연 예매에서 좌석을 고르면 결제하는 10분 동안 잡아 둡니다(`{D4}/hold.sh 좌석 사용자`, DB `ticket`, 표 `seats`: `status` 는 free/held/sold, `held_until` 은 잡기가 끝나는 시각). '
     '그런데 결제 화면에서 창을 닫고 떠난 사람이 많아, 시각이 한참 지난 held 좌석을 아무도 잡지 못합니다. 풀어 주는 작업은 따로 없습니다.\n\n'
     f'- 지금 상태 확인: `cd {D4}; mariadb ticket -e "SELECT status, COUNT(*), SUM(held_until < NOW()) AS expired FROM seats GROUP BY status"; ./hold.sh 5 mina`\n\n'
     '정리 작업을 따로 두지 않고 두 스크립트를 고치세요. 출력 모양은 그대로입니다.\n\n'
     '- `hold.sh`: free 좌석과 함께 **잡기가 끝난(held_until 이 지금보다 이전) held 좌석**도 잡을 수 있게 합니다. 잡으면 지금처럼 held, 그 사용자, 지금부터 10분 뒤입니다. '
     '여러 사람이 동시에 눌러도 한 사람만 `ok` 를 받아야 합니다.\n'
     '- `pay.sh`: 그 사용자가 잡았고 **잡기가 아직 끝나지 않은** 좌석만 sold 로 바꿉니다. 끝난 뒤의 결제는 `fail` 입니다.\n\n'
     '채점은 처음 보는 좌석 번호로 여러 상태를 만들고, 한 좌석에 여러 사람이 동시에 잡기를 눌러 봅니다.',
     '"있는지 본 뒤 바꾸기" 를 두 문장으로 나누면 그 사이에 다른 사람이 끼어듭니다. 지금 `UPDATE ... WHERE` 의 조건에 "또는 만료가 지난 held" 를 괄호로 묶어 더하면 됩니다. '
     '`ROW_COUNT()` 는 바로 앞 문장이 바꾼 행 수입니다.',
     SOL4, S4,
     [chk('잡기가 끝난 좌석은 정리 작업 없이 다시 잡히고, 아직 잡힌 좌석·팔린 좌석은 안 잡힌다',
          G4 + 'o1=$(timeout 5 $D/hold.sh $A $U); o2=$(timeout 5 $D/hold.sh $((A + 1)) $U); o3=$(timeout 5 $D/hold.sh $((A + 2)) $U); o4=$(timeout 5 $D/hold.sh $((A + 3)) $U); '
          'h=$(Q "SELECT CONCAT(status, \' \', holder, \' \', TIMESTAMPDIFF(SECOND, NOW(), held_until) BETWEEN 590 AND 601) FROM seats WHERE id = $A"); '
          'k=$(Q "SELECT CONCAT(status, \' \', holder) FROM seats WHERE id = $A + 1"); ' + G4END +
          '[ "$o1" = ok ] && [ "$o2" = taken ] && [ "$o3" = taken ] && [ "$o4" = ok ] && [ "$h" = "held $U 1" ] && [ "$k" = "held now$r" ]'),
      chk('동시에 눌러도 한 사람만 잡는다',
          G4 + 'for i in 1 2 3 4 5 6 7 8; do ( timeout 5 $D/hold.sh $((A + 4)) c$i-$r > /tmp/.q4_$i 2>&1 & ); done; '
          'i=0; while [ "$(cat /tmp/.q4_[1-8] 2>/dev/null | wc -l)" -lt 8 ] && [ $i -lt 50 ]; do sleep 0.1; i=$((i+1)); done; '
          'n=$(cat /tmp/.q4_[1-8] | grep -cx ok); w=$(grep -lx ok /tmp/.q4_[1-8] | sed "s|/tmp/.q4_||"); h=$(Q "SELECT holder FROM seats WHERE id = $A + 4"); '
          'rm -f /tmp/.q4_[1-8]; ' + G4END + '[ "$n" = 1 ] && [ "$h" = "c$w-$r" ]'),
      chk('잡기가 끝난 뒤의 결제는 거절하고, 아직 잡은 사람의 결제만 받는다',
          G4 + 'p1=$(timeout 5 $D/pay.sh $((A + 5)) $U); p2=$(timeout 5 $D/pay.sh $((A + 6)) x$r); p3=$(timeout 5 $D/pay.sh $((A + 6)) $U); '
          's5=$(Q "SELECT status FROM seats WHERE id = $A + 5"); s6=$(Q "SELECT CONCAT(status, \' \', holder) FROM seats WHERE id = $A + 6"); ' + G4END +
          '[ "$p1" = fail ] && [ "$p2" = fail ] && [ "$p3" = ok ] && [ "$s5" = held ] && [ "$s6" = "sold $U" ]')])

# ---------------------------------------------------------------- 퀴즈
b.choice('과금용 순 방문자를 여러 작업으로 나눠 세려면',
         '2번 실습처럼 링크마다 서로 다른 방문자를 정확히 셉니다. 방문 기록이 많아져 한 작업으로는 정산 시간 안에 끝나지 않아, 여러 작업으로 나눠 세고 결과를 더하려 합니다. '
         '무엇을 기준으로 나눠야 더한 값이 정확할까요?',
         '두 작업이 같은 방문자를 함께 세면 더할 때 두 번 들어갑니다.',
         ['방문자 ID 의 해시로 나눠, 한 사람은 한 작업만 센다',
          '웹 서버별 로그로 나눠, 서버마다 한 작업이 세게 한다',
          '방문 시각의 시간대별로 나눠, 한 시간씩 한 작업이 세게 한다',
          '로그 줄을 순서대로 같은 크기로 잘라 작업마다 나눠 준다'], 0,
         '서로 다른 방문자 수는 같은 방문자가 두 작업에 나뉘지 않을 때만 더할 수 있습니다. 방문자 ID 의 해시로 나누면 한 사람의 모든 방문이 한 작업으로 가서, '
         '작업마다 센 수를 그대로 더해도 정확합니다. 서버별·시간대별·줄 순서로 나누면 같은 사람이 여러 서버나 여러 시간에 들어온 만큼 두 번 세어집니다.')
b.fill('잡기가 끝난 좌석도 잡을 수 있게',
       '4번 실습처럼 free 좌석이나 잡기가 끝난 held 좌석만 잡으려 합니다. 빈칸에 들어갈 비교 기호를 고르세요.',
       '`held_until` 은 잡기가 끝나는 시각입니다. 끝난 것은 그 시각이 지금보다 앞입니다.',
       "UPDATE seats SET status = 'held', holder = 'mina', held_until = NOW() + INTERVAL 10 MINUTE WHERE id = 7 AND (status = 'free' OR (status = 'held' AND held_until {0} NOW()))",
       ['<', '>', '=', '>='], [0],
       '잡기가 끝난 좌석은 끝나는 시각이 이미 지난 것, 곧 `held_until < NOW()` 입니다. `>` 와 `>=` 는 아직 남이 잡고 있는 좌석을 빼앗고, '
       '`=` 는 끝나는 시각이 지금과 딱 같은 1초에만 맞아 대부분의 떠난 좌석을 놓칩니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import plain
plain(b, {
    1: '''cd /srv/lab/q1; cat haproxy.cfg links.map blocked.lst
curl -sI http://127.0.0.1:8581/sale1; curl -sI http://127.0.0.1:8581/pr1ze     # 301 에 1년 저장, 막은 링크도 그대로 보낸다

# 막은 링크는 이동시키지 않고 경고 화면을 보인다. 이동은 301(영구) 대신 302(임시)로 바꾸고, 브라우저가 저장하지 않게 한다
```edit /srv/lab/q1/haproxy.cfg
     bind 127.0.0.1:8581
+    # 막은 링크는 이동시키지 않고 경고 화면
+    http-request return status 200 content-type "text/html; charset=utf-8" string "<h1>blocked link</h1>" if { path -f /srv/lab/q1/blocked.lst }
     # 짧은 주소 -> 목적지(links.map: "경로 목적지" 한 줄씩)
-    http-request redirect code 301 location %[path,map(/srv/lab/q1/links.map)] if { path,map(/srv/lab/q1/links.map) -m found }
+    http-request redirect code 302 location %[path,map(/srv/lab/q1/links.map)] if { path,map(/srv/lab/q1/links.map) -m found }
     http-request return status 404 content-type text/plain string "no such link"
-    # 서버 부하를 줄이려고 브라우저가 1년 동안 저장하게 했다
-    http-after-response set-header Cache-Control "public, max-age=31536000"
+    # 모든 클릭이 서버를 거치게 브라우저가 저장하지 않게 한다
+    http-after-response set-header Cache-Control no-store
```

haproxy -c -f /srv/lab/q1/haproxy.cfg && haproxy -D -f /srv/lab/q1/haproxy.cfg -p /run/haproxy-q1.pid -sf $(cat /run/haproxy-q1.pid)
sleep 0.5; curl -sI http://127.0.0.1:8581/sale1; curl -si http://127.0.0.1:8581/pr1ze; echo; curl -s http://127.0.0.1:8581/nope; echo

# 301 은 브라우저와 중간 캐시가 오래 저장해, 저장한 사람의 다음 클릭은 서버에 오지 않는다(클릭 수가 빠지고, 막거나 목적지를 고쳐도 반영되지 않음)
# 302 에 오래 저장하지 않게 하면 모든 클릭이 서버를 거친다. HAProxy 가 직접 만든 응답(redirect·return)에 머리글을 붙이는 것은 http-after-response 다
# 막은 링크 규칙은 redirect 보다 앞에 둔다. HAProxy 는 http-request 규칙을 위에서부터 보고 처음 끝나는 규칙에서 멈춘다''',
    2: '''cd /srv/lab/q2; ls logs; head -n 3 logs/web1.log; zcat logs/web1.log.2.gz | head -n 2
cd /srv/lab/q2 && ./billing.sh 2026-12-21 | head -n 5
cd /srv/lab/q2 && grep -h "^2026-12-21T" logs/*.log | grep " ax1 " | awk '{ print $3 }' | sort | uniq -d | head -n 3   # 서버 두 곳에 나온 같은 방문자

# 서버마다 세어 더하지 말고, 모든 로그(압축된 것도 zcat -f 로)를 합친 뒤 링크와 방문자 쌍의 겹침을 없애고 센다
```edit /srv/lab/q2/billing.sh
 D=/srv/lab/q2
-for f in $D/logs/*.log; do                                    # 웹 서버마다
-  grep "^$1T" $f | awk '{ print $2, $3 }' | sort -u          # 그 서버에서 링크·방문자 쌍을 한 번씩
-done | awk '{ c[$1]++ } END { for (k in c) print k, c[k] }' | sort
+zcat -f $D/logs/* | grep "^$1T" | awk '{ print $2, $3 }' | sort -u | awk '{ c[$1]++ } END { for (k in c) print k, c[k] }' | sort
```

cd /srv/lab/q2 && ./billing.sh 2026-12-21 | head -n 5

# 서버마다 센 수를 더하면 같은 방문자가 다른 서버로 들어온 만큼 두 번 세어져 과다 청구가 된다
# 정산은 하루 뒤라 실시간일 필요가 없으니, 모든 서버·돌린 로그를 한데 모아 (링크, 방문자) 쌍을 한 번씩만 센다
# zcat -f 는 압축된 파일은 풀고, 압축되지 않은 파일은 그대로 내보낸다''',
    3: '''cd /srv/lab/q3; ./myrank.sh p17; ./myrank.sh p29999
cd /srv/lab/q3 && mariadb -N -e "SHOW GLOBAL STATUS LIKE 'Handler_read_next'"; ./myrank.sh p29999; mariadb -N -e "SHOW GLOBAL STATUS LIKE 'Handler_read_next'"   # 한 번에 수만 행

# 1분마다 모두의 순위를 한 번 계산해 표(rank_snapshot)에 둔다
```edit /srv/lab/q3/refresh.sh
 #!/bin/sh
-# cron 이 1분마다 부른다. 지금은 할 일이 없다.
-exit 0
+# cron 이 1분마다 부른다. 순위를 한 번 계산해 rank_snapshot 에 둔다(같은 점수는 같은 순위, 다음 순위는 건너뜀).
+mariadb game -e "
+CREATE TABLE IF NOT EXISTS rank_snapshot (user VARCHAR(20) PRIMARY KEY, score INT NOT NULL, rnk INT NOT NULL) ENGINE=InnoDB;
+START TRANSACTION;
+DELETE FROM rank_snapshot;
+INSERT INTO rank_snapshot SELECT user, score, RANK() OVER (ORDER BY score DESC) FROM scores;
+COMMIT;"
```

# 그 표에서 내 줄 하나만 읽는다
```edit /srv/lab/q3/myrank.sh
 # 게임의 "내 순위". 초당 수만 번 불린다. 사용: myrank.sh 사용자   출력: "rank 순위 score 점수" 또는 "not found"
-s=$(mariadb -N game -e "SELECT score FROM scores WHERE user = '$1'")
-[ -n "$s" ] || { echo "not found"; exit 0; }
-r=$(mariadb -N game -e "SELECT COUNT(*) + 1 FROM scores WHERE score > $s")     # 부를 때마다 나보다 높은 사람을 센다
-echo "rank $r score $s"
+o=$(mariadb -N game -e "SELECT CONCAT('rank ', rnk, ' score ', score) FROM rank_snapshot WHERE user = '$1'")   # 기본 키로 한 행만 읽는다
+[ -n "$o" ] && echo "$o" || echo "not found"
```

cd /srv/lab/q3 && ./refresh.sh; ./myrank.sh p17; ./myrank.sh p29999
cd /srv/lab/q3 && mariadb -N -e "SHOW GLOBAL STATUS LIKE 'Handler_read_next'"; ./myrank.sh p29999; mariadb -N -e "SHOW GLOBAL STATUS LIKE 'Handler_read_next'"

# 순위가 1분 늦어도 되면 무거운 계산은 1분에 한 번만 하고, 초당 수만 번의 조회는 미리 계산한 결과에서 키 하나만 읽는다
# RANK() 는 같은 점수에 같은 순위를 주고 다음 순위를 건너뛴다(1, 2, 2, 4). 지운 뒤 다시 넣는 것을 한 트랜잭션으로 하면 조회가 빈 표를 보지 않는다
# 실제로는 이 계산을 바쁜 주 DB 대신 읽기 복제본에서 돌린다''',
    4: '''cd /srv/lab/q4; mariadb ticket -e "SELECT status, COUNT(*), SUM(held_until < NOW()) AS expired FROM seats GROUP BY status"
cd /srv/lab/q4 && ./hold.sh 5 mina     # 두 시간 전에 떠난 사람이 잡은 좌석인데 taken

# 비어 있거나, 잡은 지 10분이 지난(held_until 이 지난) 좌석도 잡을 수 있게 한다
```edit /srv/lab/q4/hold.sh
 n=$(mariadb -N ticket -e "UPDATE seats SET status = 'held', holder = '$2', held_until = NOW() + INTERVAL 10 MINUTE
-                          WHERE id = $1 AND status = 'free'; SELECT ROW_COUNT();")
+                          WHERE id = $1 AND (status = 'free' OR (status = 'held' AND held_until < NOW())); SELECT ROW_COUNT();")
 [ "$n" = 1 ] && echo ok || echo taken
```

# 결제할 때는 잡아 둔 시간이 아직 남았는지도 본다
```edit /srv/lab/q4/pay.sh
 # 결제가 끝나면 부른다. 사용: pay.sh 좌석번호 사용자   출력: ok 또는 fail
-n=$(mariadb -N ticket -e "UPDATE seats SET status = 'sold' WHERE id = $1 AND status = 'held' AND holder = '$2'; SELECT ROW_COUNT();")
+n=$(mariadb -N ticket -e "UPDATE seats SET status = 'sold' WHERE id = $1 AND status = 'held' AND holder = '$2' AND held_until >= NOW(); SELECT ROW_COUNT();")
 [ "$n" = 1 ] && echo ok || echo fail
```

cd /srv/lab/q4 && ./hold.sh 5 mina; ./hold.sh 7 mina; ./pay.sh 5 mina; mariadb ticket -e "SELECT * FROM seats WHERE id IN (5, 7)"

# 만료 시각을 함께 적어 두면 아무도 풀어 주지 않아도 시간이 지나면 저절로 다시 잡을 수 있다(조건부 UPDATE 의 조건에 "만료가 지난 held" 를 넣음)
# 조건과 바꾸기가 UPDATE 한 문장이라, 여러 사람이 동시에 눌러도 바뀐 행이 1개인 요청은 하나뿐이다
# 결제도 만료 전인지 함께 본다. 만료 뒤에는 다른 사람이 잡았을 수 있다. 정리 작업은 표를 깔끔하게 할 뿐 정확성에는 필요 없다'''
})

if __name__ == '__main__':
    preview(b)
