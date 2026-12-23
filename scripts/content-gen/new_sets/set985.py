import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 985: HTTP 캐시와 조건부 요청 실습. 네트워크 단원 84(웹·TLS·원격 접속), 569(HTTP 한 줄씩) 뒤 (2026-12-03, 책 보강 후보 4,
#   docs/research/linux_net_books_2026-12-03.md. 참고: Kurose·Ross 2.2 웹 캐시·조건부 GET·지속 연결 — 내용은 새로 씀).
# 샌드박스 linux(perl·curl). setup 이 작은 HTTP/1.1 서버 webd(perl, 127.0.0.1:8080)를 띄운다. ETag·Last-Modified·경로별 Cache-Control·지속 연결을 지원하고
#   요청마다 /var/log/webd.log 에 연결 번호·조건 헤더·응답 코드를 남긴다. 채점은 이 기록과 서버의 현재 값을 본다.
# 비교한 세트: 569(상태 코드·헤더·리다이렉트·Host·POST·-m·-v), 576(이름·TLS·HTTP 상황집), 591(부하 분산 퀴즈). 캐시·조건부 요청·연결 재사용은 0건이었다.
# 허점(받아들임): 학습자가 root 라 기록 파일에 줄을 직접 쓸 수 있다. 3번은 서버의 현재 ETag 와도 비교한다.

WEBD = r"""#!/usr/bin/perl
# 캐시 실습용 작은 HTTP/1.1 서버: webd 포트. 문서는 /srv/www, 경로별 Cache-Control 은 /etc/webd/cache.conf("경로 값"), 기록은 /var/log/webd.log
use strict; use warnings; use IO::Socket::INET; use Digest::MD5 qw(md5_hex); use POSIX qw(strftime); use Time::Local qw(timegm);
my %MON = (Jan=>0,Feb=>1,Mar=>2,Apr=>3,May=>4,Jun=>5,Jul=>6,Aug=>7,Sep=>8,Oct=>9,Nov=>10,Dec=>11);
sub hdate { my $d = shift // ''; return unless $d =~ /(\d{1,2}) (\w{3}) (\d{4}) (\d\d):(\d\d):(\d\d) GMT/ && exists $MON{$2}; return eval { timegm($6, $5, $4, $1, $MON{$2}, $3) } }
$0 = 'webd'; $SIG{CHLD} = 'IGNORE'; $SIG{PIPE} = 'IGNORE';
my $s = IO::Socket::INET->new(Listen => 32, LocalAddr => '127.0.0.1', LocalPort => (shift || 8080), ReuseAddr => 1) or die "webd: $!\n";
sub cc { my $p = shift; open my $f, '<', '/etc/webd/cache.conf' or return; while (<$f>) { chomp; my ($k, $v) = split ' ', $_, 2; return $v if defined $k && $k eq $p } return }
while (my $c = $s->accept) {
    if (fork) { close $c; next }
    close $s; my $conn = $$;
    while (1) {
        my $req = <$c>; last unless defined $req; $req =~ s/\r?\n$//; next if $req eq '';
        my ($m, $path) = split ' ', $req; my %h;
        while (my $l = <$c>) { $l =~ s/\r?\n$//; last if $l eq ''; $h{lc $1} = $2 if $l =~ /^([^:]+):\s*(.*)$/ }
        my $fp = $path; $fp =~ s/\?.*//; my $file = "/srv/www$fp"; my ($code, $body, @hd) = (200, '');
        if ($path =~ /\.\./ || !-f $file) { ($code, $body) = (404, "not found\n") }
        else {
            $body = do { open my $f, '<', $file; local $/; <$f> };
            my $etag = '"' . substr(md5_hex($body), 0, 12) . '"';
            my $lm = strftime('%a, %d %b %Y %H:%M:%S GMT', gmtime((stat $file)[9]));
            push @hd, "ETag: $etag", "Last-Modified: $lm";
            my $v = cc($fp); push @hd, "Cache-Control: $v" if defined $v;
            if (defined $h{'if-none-match'}) {   # 목록·약한 비교(W/)·* 를 받는다
                for my $t (split /\s*,\s*/, $h{'if-none-match'}) { $t =~ s/^W\///; $code = 304 if $t eq '*' || $t eq $etag }
            } elsif (defined(my $ims = hdate($h{'if-modified-since'}))) { $code = 304 if (stat $file)[9] <= $ims }
        }
        if (open my $lg, '>>', '/var/log/webd.log') { printf $lg "conn=%d %s %s inm=%s ims=%s -> %d\n", $conn, $m, $path, $h{'if-none-match'} // '-', $h{'if-modified-since'} // '-', $code; close $lg }
        my $text = { 200 => 'OK', 304 => 'Not Modified', 404 => 'Not Found' }->{$code};
        my $out = $code == 304 ? '' : $body;
        my $close = lc($h{connection} // '') eq 'close';
        print $c "HTTP/1.1 $code $text\r\n", map("$_\r\n", @hd), "Content-Length: " . length($out) . "\r\n", ($close ? "Connection: close\r\n" : ''), "\r\n";
        print $c $out unless $m eq 'HEAD';
        last if $close;
    }
    close $c; exit 0;
}
"""
STOP = "pkill -x webd 2>/dev/null; sleep 0.3; rm -f /tmp/*.txt; true"
CONF = lambda a, b_, c: f"printf '/static/app.js %s\\n/index.html %s\\n/api/me %s\\n' '{a}' '{b_}' '{c}' > /etc/webd/cache.conf"
SITE = ("mkdir -p /srv/www/static /srv/www/api /etc/webd; "
        "echo \"console.log('app v1')\" > /srv/www/static/app.js; echo '<h1>shop</h1>' > /srv/www/index.html; echo '{\"user\":\"kim\"}' > /srv/www/api/me; "
        "touch -d '2026-11-01 09:00:00 UTC' /srv/www/index.html; : > /var/log/webd.log; "
        "cat > /usr/local/bin/webd <<'PLEOF'\n" + WEBD + "PLEOF\nchmod +x /usr/local/bin/webd")
START = "(setsid /usr/local/bin/webd 8080 </dev/null >/dev/null 2>&1 &); for i in 1 2 3 4 5 6 7 8 9 10; do curl -s -o /dev/null http://127.0.0.1:8080/ 2>/dev/null && break; sleep 0.2; done; : > /var/log/webd.log"
UP = STOP + "; " + SITE + "\n" + CONF('public, max-age=600', 'no-cache', 'private, no-store') + "; " + START
HDR = lambda path, name: f"curl -sI http://127.0.0.1:8080{path} | awk -F': ' 'tolower($1)==\"{name}\"{{print $2}}' | tr -d '\\r'"
LOG = '/var/log/webd.log'

b = SetBuilder(985, 'HTTP 캐시와 조건부 요청: max-age, ETag 와 304, Last-Modified, no-store 와 no-cache, 연결 재사용',
               '브라우저·프록시·CDN 이 응답을 언제 다시 쓰고 언제 서버에 다시 묻는지 curl 로 직접 확인합니다. Cache-Control 의 max-age 를 읽고, ETag·Last-Modified 로 "바뀌었나요?" 를 물어 304 를 받고, 파일이 바뀌면 새 ETag 를 받고, 저장하면 안 되는 응답을 가리고, 한 연결로 여러 요청을 보냅니다.',
               'linux', '네트워크', 84, 0, '🗃️',
               [{"title": "MDN: HTTP 캐싱", "url": "https://developer.mozilla.org/ko/docs/Web/HTTP/Caching"}, {"title": "RFC 9111: HTTP Caching", "url": "https://www.rfc-editor.org/rfc/rfc9111"}, {"title": "MDN: 조건부 요청", "url": "https://developer.mozilla.org/ko/docs/Web/HTTP/Conditional_requests"}], 985)
b.use_case = '배포했는데 사용자 화면이 안 바뀔 때, 반대로 개인 정보 응답이 프록시에 남을까 걱정될 때, 정적 파일 트래픽을 줄이려 할 때 응답 헤더로 원인을 가리는 데 써요.'

# 1: max-age 를 무작위로
MAUP = (STOP + "; " + SITE + "\nma=$(( $(od -An -tu2 -N2 /dev/urandom | tr -d ' ') % 3540 + 60 )); "
        + CONF('public, max-age=$ma', 'no-cache', 'private, no-store').replace("'public, max-age=$ma'", '"public, max-age=$ma"') + "; " + START)
b.nt('얼마 동안 다시 묻지 않고 쓰나: max-age',
     '`http://127.0.0.1:8080/static/app.js` 의 응답 헤더를 보고, 캐시가 이 응답을 서버에 다시 묻지 않고 **몇 초 동안** 그대로 써도 되는지 `/tmp/maxage.txt` 에 숫자만 적으세요.',
     '`curl -I` 는 응답 헤더만 받습니다(569). `Cache-Control` 헤더의 `max-age=` 뒤 숫자가 초 단위 신선 기간입니다.',
     "curl -sI http://127.0.0.1:8080/static/app.js\ncurl -sI http://127.0.0.1:8080/static/app.js | grep -io 'max-age=[0-9]*' | cut -d= -f2 > /tmp/maxage.txt\n\n# 이 기간 안에는 브라우저·CDN 이 서버에 묻지 않고 저장한 응답을 쓴다. 그래서 정적 파일은 이름에 버전(app.3f2a.js)을 넣어 바꿀 때 주소 자체를 바꾸는 방법을 많이 쓴다",
     MAUP,
     [chk('값을 저장했다', '[ -s /tmp/maxage.txt ]'),
      chk('응답의 max-age 와 같다', 'e=$(curl -sI http://127.0.0.1:8080/static/app.js | grep -io "max-age=[0-9]*" | cut -d= -f2); [ -n "$e" ] && [ "$(tr -d "[:space:]" < /tmp/maxage.txt)" = "$e" ]')])

# 2
b.nt('ETag 로 물어 304 받기',
     '`/static/app.js` 의 응답에는 내용의 지문인 `ETag` 가 붙어 옵니다. 이 ETag 를 `If-None-Match` 헤더에 넣어 다시 요청해, 서버가 **본문 없이 304 Not Modified** 로 답하게 하세요. 서버 기록 `' + LOG + '` 에 그 요청이 남습니다.',
     '`curl -H "헤더이름: 값"` 으로 요청 헤더를 붙입니다(569 의 Host 바꾸기와 같은 옵션). ETag 값은 큰따옴표까지 포함해 그대로 보내야 합니다. 응답 코드만 보려면 `-o /dev/null -w "%{http_code}"` 를 쓰세요.',
     "curl -sI http://127.0.0.1:8080/static/app.js\netag=$(curl -sI http://127.0.0.1:8080/static/app.js | awk -F': ' 'tolower($1)==\"etag\"{print $2}' | tr -d '\\r')\ncurl -s -o /dev/null -w '%{http_code}\\n' -H \"If-None-Match: $etag\" http://127.0.0.1:8080/static/app.js\ntail -n 1 " + LOG + "\n\n# 304 는 '네가 가진 것이 아직 맞다' 는 답이라 본문을 다시 보내지 않는다. 왕복은 한 번 들지만 큰 파일일수록 아끼는 양이 크다",
     UP,
     [chk('ETag 로 물은 요청에 304 로 답했다', 'e=$(' + HDR('/static/app.js', 'etag') + '); grep -F "GET /static/app.js inm=$e " ' + LOG + ' | grep -q " -> 304$"')])

# 3: 학습자가 가진 옛 ETag 와 바뀐 파일
CHANGED = (UP + "; " + HDR('/static/app.js', 'etag') + " > /root/old-etag.txt; sleep 1; echo \"console.log('app v2')\" > /srv/www/static/app.js; : > " + LOG)
b.nt('파일이 바뀌었으면: 200 과 새 ETag',
     '어제 받아 둔 `/static/app.js` 의 ETag 가 `/root/old-etag.txt` 에 있습니다. 그사이 파일이 새로 배포되었습니다. **이 옛 ETag 로** `If-None-Match` 요청을 보내고, 서버가 돌려준 **새 ETag** 를 `/tmp/new-etag.txt` 에 적으세요.',
     '지문이 다르면 서버는 304 가 아니라 200 과 새 본문, 새 ETag 를 보냅니다. `-D -` 를 주면 본문과 함께 응답 헤더도 화면에 나옵니다.',
     "old=$(cat /root/old-etag.txt)\ncurl -s -D - -o /dev/null -H \"If-None-Match: $old\" http://127.0.0.1:8080/static/app.js\ncurl -s -D - -o /dev/null -H \"If-None-Match: $old\" http://127.0.0.1:8080/static/app.js | awk -F': ' 'tolower($1)==\"etag\"{print $2}' | tr -d '\\r' > /tmp/new-etag.txt\n\n# 조건부 요청은 '바뀌었으면 새것을, 아니면 304 를' 한 번에 묻는다. 그래서 max-age 가 끝난 뒤에도 바뀌지 않은 파일은 304 로 싸게 갱신된다",
     CHANGED,
     [chk('옛 ETag 로 물어 200 을 받았다', 'o=$(cat /root/old-etag.txt); grep -F "GET /static/app.js inm=$o " ' + LOG + ' | grep -q " -> 200$"'),
      chk('저장한 ETag 가 지금 서버의 것과 같다', 'e=$(' + HDR('/static/app.js', 'etag') + ' | tr -d \'"\'); [ -n "$e" ] && [ "$(tr -d \'[:space:]"\' < /tmp/new-etag.txt)" = "$e" ]')])

# 4
b.nt('Last-Modified 로 물어 304 받기',
     'ETag 대신 **수정 시각**으로도 물을 수 있습니다. `/index.html` 의 `Last-Modified` 값을 `If-Modified-Since` 헤더에 넣어 요청해, 서버가 **304** 로 답하게 하세요.',
     '`Last-Modified` 응답 헤더의 값을 그대로(요일·GMT 까지) `If-Modified-Since` 요청 헤더에 넣습니다.',
     "lm=$(curl -sI http://127.0.0.1:8080/index.html | awk -F': ' 'tolower($1)==\"last-modified\"{print $2}' | tr -d '\\r')\ncurl -s -o /dev/null -w '%{http_code}\\n' -H \"If-Modified-Since: $lm\" http://127.0.0.1:8080/index.html\n\n# 서버는 파일 수정 시각이 보낸 시각보다 늦지 않으면 304 를 준다. 시각은 초 단위라 1초 안에 두 번 바뀌면 못 가린다. 둘 다 보내면 표준(RFC 9110)에 따라 더 정밀한 If-None-Match 를 먼저 본다",
     UP,
     [chk('수정 시각으로 물은 요청에 304 로 답했다', 'grep -q "GET /index.html inm=- ims=.* -> 304$" ' + LOG + '')])

# 5: 세 경로 중 하나(무작위)만 no-store
NS = (STOP + "; " + SITE + "\nk=$(( $(od -An -tu2 -N2 /dev/urandom | tr -d ' ') % 3 )); "
      "a='public, max-age=600'; b='no-cache'; c='private, no-store'; "
      "if [ $k = 1 ]; then a='private, no-store'; c='public, max-age=600'; elif [ $k = 2 ]; then b='private, no-store'; c='no-cache'; fi; "
      "printf '/static/app.js %s\\n/index.html %s\\n/api/me %s\\n' \"$a\" \"$b\" \"$c\" > /etc/webd/cache.conf; " + START)
NOSTORE = "for p in /static/app.js /index.html /api/me; do curl -sI http://127.0.0.1:8080$p | grep -iq '^cache-control:.*no-store' && echo $p; done"
b.nt('저장하면 안 되는 응답 가리기',
     '`/static/app.js`, `/index.html`, `/api/me` 세 경로 중 **어떤 캐시에도 저장하면 안 된다**고 서버가 표시한 경로 하나를 `/tmp/nostore.txt` 에 적으세요(예: `/api/me`). 셋의 응답 헤더를 모두 보고 고르세요.',
     '`Cache-Control` 값을 비교하세요. 이름이 비슷한 지시어가 둘 있는데, 하나는 "저장은 해도 쓰기 전에 꼭 물어라", 다른 하나는 "아예 저장하지 마라" 입니다.',
     "for p in /static/app.js /index.html /api/me; do echo \"$p $(curl -sI http://127.0.0.1:8080$p | grep -i '^cache-control')\"; done\nfor p in /static/app.js /index.html /api/me; do curl -sI http://127.0.0.1:8080$p | grep -iq '^cache-control:.*no-store' && echo $p; done > /tmp/nostore.txt\n\n# no-cache 는 저장해도 되지만 쓸 때마다 조건부 요청으로 확인하라는 뜻이고, no-store 는 디스크·메모리 어디에도 남기지 말라는 뜻이다. private 는 브라우저만 저장하고 공유 캐시(프록시·CDN)는 저장하지 말라는 뜻이다",
     NS,
     [chk('경로를 저장했다', '[ -s /tmp/nostore.txt ]'),
      chk('저장한 경로가 맞다', 'e=$(' + NOSTORE + '); [ "$(echo "$e" | grep -c .)" = 1 ] && [ "$(tr -d "[:space:]" < /tmp/nostore.txt)" = "$e" ]')])

# 6
b.nt('한 연결로 두 요청 보내기',
     'HTTP/1.1 은 연결 하나로 요청을 여러 번 보낼 수 있습니다(지속 연결, keep-alive). **curl 한 번**으로 `/index.html` 과 `/static/app.js` 를 받아, 서버 기록에 두 요청이 **같은 연결 번호(conn=)** 로 남게 하세요.',
     'curl 은 주소를 여러 개 주면 같은 서버로 가는 연결을 다시 씁니다. `-v` 를 붙이면 연결을 다시 쓴다는 줄이 보입니다.',
     "curl -sv -o /dev/null -o /dev/null http://127.0.0.1:8080/index.html http://127.0.0.1:8080/static/app.js 2>&1 | grep -i 're-us'\ncat " + LOG + "\n\n# 연결을 다시 쓰면 TCP 핸드셰이크(와 TLS 협상)를 요청마다 하지 않아도 된다. curl 을 두 번 따로 실행하면 연결도 둘이라 통과하지 못한다",
     UP,
     [chk('두 요청이 같은 연결로 왔다', "awk '$2==\"GET\" && ($3==\"/index.html\" || $3==\"/static/app.js\"){split($1,a,\"=\"); s[a[2]]=s[a[2]] \" \" $3} END{for(k in s) if(s[k] ~ /index\\.html/ && s[k] ~ /app\\.js/) f=1; exit !f}' " + LOG)])

b.choice('no-cache 와 no-store',
         '`Cache-Control: no-cache` 와 `Cache-Control: no-store` 의 차이로 알맞은 것은?',
         '이름만 보면 no-cache 가 "저장하지 마라" 같지만 실제 뜻은 다릅니다. 5번 실습의 해설을 떠올려 보세요.',
         ['no-cache 는 저장해도 쓸 때마다 확인, no-store 는 아예 저장 금지', 'no-cache 는 아예 저장 금지, no-store 는 브라우저에만 저장 허용', '둘은 같은 뜻이며 오래된 서버를 위해 둘 다 보낸다', 'no-cache 는 요청에만, no-store 는 응답에만 쓰는 지시어다'], 0,
         'no-cache 는 저장은 해도 되지만 쓰기 전에 매번 서버에 조건부 요청(If-None-Match 등)으로 확인하라는 뜻이라, 바뀌지 않았으면 304 로 싸게 씁니다. no-store 는 어떤 캐시에도 남기지 말라는 뜻이라 개인 정보·결제 응답에 씁니다.')

b.choice('배포했는데 일부 사용자만 옛 화면',
         '`app.js` 를 새로 배포했는데 몇몇 사용자는 한동안 옛 동작을 봅니다. 응답에는 `Cache-Control: public, max-age=86400` 이 붙어 있습니다. 가장 그럴듯한 원인과 흔한 대책은?',
         'max-age 동안은 캐시가 서버에 묻지 않는다는 점을 떠올려 보세요.',
         ['하루 동안 묻지 않고 옛 파일을 써서, 파일 이름에 버전을 넣어 주소를 바꾼다', '서버의 ETag 계산이 틀려서, ETag 를 끄고 Last-Modified 만 보낸다', 'keep-alive 연결이 옛 파일을 기억해서, 연결 재사용을 끈다', '304 응답이 본문을 덮어써서, 304 를 금지하고 늘 200 을 보낸다'], 0,
         'max-age=86400 이면 브라우저·CDN 은 하루 동안 서버에 묻지 않고 저장한 파일을 씁니다. 그래서 정적 파일은 내용이 바뀌면 이름(주소)을 바꾸고(app.3f2a.js), 그 이름을 가리키는 HTML 은 no-cache 로 매번 확인하게 하는 방식을 흔히 씁니다. ETag·keep-alive·304 는 이 증상과 상관이 없습니다.')

b.fill('ETag 로 묻는 요청 헤더',
       '가진 응답의 ETag 를 보내 "바뀌지 않았으면 304 를 달라" 고 묻는 요청 헤더 이름입니다. 빈칸을 채우세요.',
       'ETag 로 묻는 헤더와 시각으로 묻는 헤더가 따로 있습니다. 조건을 "일치할 때" 로 거는지 "일치하지 않을 때" 로 거는지 보세요.',
       'curl -H \'{0}: "6cd237310244"\' http://127.0.0.1:8080/static/app.js', ['If-None-Match', 'If-Match', 'ETag', 'If-Modified-Since'], [0],
       '`If-None-Match` 는 ETag 로, `If-Modified-Since` 는 시각으로 묻는 조건부 GET 헤더입니다. `If-Match` 는 반대로 "일치할 때만 해라" 라서 PUT 으로 고칠 때 남의 변경을 덮어쓰지 않게 하는 데 씁니다. `ETag` 는 응답 헤더입니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    2: '''# 응답 헤더에서 ETag 줄을 찾는다
curl -sI http://127.0.0.1:8080/static/app.js

''' + EX + '''# 그 값을 큰따옴표까지 그대로 넣어 다시 묻는다. 304 가 나오면 된다
curl -s -o /dev/null -w '%{http_code}\\n' -H 'If-None-Match: "3f2a9c"' http://127.0.0.1:8080/static/app.js

# 서버 기록에도 304 로 남는다
tail -n 1 /var/log/webd.log

# 304 는 '네가 가진 것이 아직 맞다' 는 답이라 본문을 다시 보내지 않는다. 왕복은 한 번 들지만 큰 파일일수록 아끼는 양이 크다''',
    4: '''# Last-Modified 줄의 시각을 본다
curl -sI http://127.0.0.1:8080/index.html

# 그 시각을 그대로 넣어 묻는다
curl -s -o /dev/null -w '%{http_code}\\n' -H 'If-Modified-Since: Sun, 01 Nov 2026 09:00:00 GMT' http://127.0.0.1:8080/index.html

# 서버는 파일 수정 시각이 보낸 시각보다 늦지 않으면 304 를 준다. 시각은 초 단위라 1초 안에 두 번 바뀌면 못 가린다. 둘 다 보내면 표준(RFC 9110)에 따라 더 정밀한 If-None-Match 를 먼저 본다''',
})

if __name__ == '__main__':
    preview(b)
