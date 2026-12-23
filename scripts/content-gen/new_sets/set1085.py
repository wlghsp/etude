import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1085: 시스템 설계 단원 86(중복 처리 막기) 실습 3 — 키가 없을 때·기간이 있을 때·파일일 때의 중복을 막는다. 1059 뒤에 둔다.
# 근거: 2026-12-05 실습 비율 보강(Jiho "진행하시죠", 시스템 설계 19.3% → 29% 목표). 단원 86 은 23%(퀴즈 860·861, 실습 862·1059).
# 비교한 세트: 860(유일 제약·같은 키 다른 내용·처리 중 두 번째 요청·웹훅 퀴즈), 861(잠금 풀림·남의 잠금·결과 모름·키 없는 요청 퀴즈),
#   862(셸 앱: 두 번 눌린 주문·동시에 받은 쿠폰·실패한 요청의 키), 1059(MariaDB: 중복 정리 후 유일 인덱스·INSERT IGNORE 웹훅·멱등 키 상태),
#   1051(Redis 락·펜싱), 1074(알림 발송).
#   겹치지 않게: 861 이 퀴즈로 다룬 "키가 없는 요청" 을 요청 내용의 해시로 짧은 창 안에서 막기, 처리한 메시지 번호를 24시간만 기억하는 정렬 집합(크기 한정),
#   하루 한 번만 보내는 메일을 날짜 키와 자정 만료로, 같은 내용의 업로드 파일을 하드 링크로 하나만 두기를 다룬다.
# 샌드박스 linux(etude-linux, redis 6.0, sha256sum). 학습자는 root.

def put(path, text):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"

PORT = 6481
R = f'redis-cli -p {PORT}'
RND = "$(od -An -tu4 -N4 /dev/urandom | tr -d ' ')"

def up(files=(), body=''):
    s = (f"{R} shutdown nosave >/dev/null 2>&1; sleep 0.3; rm -rf /srv/lab /srv/.lab* /tmp/*.txt; mkdir -p /srv/lab; "
         f"redis-server --port {PORT} --bind 127.0.0.1 --save '' --appendonly no --dir /tmp --daemonize yes >/dev/null; "
         f"i=0; while ! {R} ping >/dev/null 2>&1 && [ $i -lt 100 ]; do sleep 0.1; i=$((i+1)); done")
    for n, x in files:
        s += '; ' + put(f'/srv/lab/{n}', x) + f'; chmod +x /srv/lab/{n}'
    if body:
        s += '; ' + put('/srv/.lab_s.sh', f'set -e\ncd /srv/lab\nR="{R}"\n' + body) + '; sh /srv/.lab_s.sh; rc=$?; rm -f /srv/.lab_s.sh; [ $rc = 0 ]'
    return s

b = SetBuilder(1085, '중복 처리 실습 3: 키 없는 요청은 내용 해시로, 24시간만 기억하는 처리 기록, 하루 한 번 메일, 같은 내용 파일은 하나만',
               '중복을 막을 키가 없거나, 기억할 기간이 있거나, 대상이 파일일 때의 중복을 막습니다. 멱등 키를 보내지 않는 옛 앱의 요청은 내용의 해시로 10초 안의 중복을 막고, '
               '처리한 메시지 번호는 24시간만 기억해 기록이 끝없이 커지지 않게 하고, 하루 한 번 메일은 날짜 키와 자정 만료로 막고, 같은 내용의 업로드 파일은 하드 링크로 하나만 남깁니다.',
               'linux', '시스템 설계', 86, 0, '🧷',
               [{"title": "Redis SET (NX, EX)", "url": "https://redis.io/docs/latest/commands/set/"},
                {"title": "Redis ZADD (NX)", "url": "https://redis.io/docs/latest/commands/zadd/"},
                {"title": "sha256sum(1)", "url": "https://man7.org/linux/man-pages/man1/sha256sum.1.html"},
                {"title": "ln(1): 하드 링크", "url": "https://man7.org/linux/man-pages/man1/ln.1.html"}], 1085)
b.use_case = '멱등 키가 없는 요청, 끝없이 커지는 처리 기록, 하루 두 번 가는 메일, 똑같은 파일 수천 개 같은 중복을 운영에서 바로 줄일 수 있어요.'

# 1 키 없는 요청
SUB1 = ("#!/bin/sh\n# 옛 앱의 주문 받기(멱등 키를 보내지 않는다). 사용: submit.sh 사용자 주문내용 → created 또는 duplicate\n"
        "echo \"$(date +%s) $1 $2\" >> /srv/lab/orders.log\necho created\n")
S1 = up([('submit.sh', SUB1)])
CNT1 = 'grep -c " {u} {b}$" /srv/lab/orders.log 2>/dev/null'
b.nt('멱등 키를 안 보내는 옛 앱: 내용의 해시로 10초 안의 중복 막기',
     f'옛 모바일 앱은 주문할 때 멱등 키를 보내지 않는데, 네트워크가 느리면 같은 주문을 몇 초 안에 두세 번 다시 보냅니다. `/srv/lab/submit.sh 사용자 주문내용` 이 주문을 `/srv/lab/orders.log` 에 남깁니다.\n\n'
     f'`submit.sh` 를 고쳐서 **같은 사용자가 같은 내용**을 **10초 안에** 다시 보내면 주문을 남기지 않고 `duplicate` 를 출력하게 하세요. 사용자나 내용이 다르면 따로 주문입니다. Redis(`{R}`)에 `dup:` 으로 시작하는 키를 쓰고, 10초가 지나면 저절로 사라지게 하세요.',
     f'사용자와 내용을 이어 붙여 `sha256sum` 으로 해시를 만들면 길이가 일정한 키가 됩니다. `{R} set dup:해시 1 nx ex 10` 이 `OK` 면 처음, 비어 있으면 중복입니다. 확인과 저장을 한 명령(`NX`)으로 해야 동시에 와도 하나만 통과합니다.',
     f"cat > /srv/lab/submit.sh <<'EOF'\n#!/bin/sh\nh=$(printf '%s\\n%s' \"$1\" \"$2\" | sha256sum | cut -c1-64)\n"
     f"if [ \"$({R} set dup:$h 1 nx ex 10)\" != OK ]; then echo duplicate; exit 0; fi\n"
     "echo \"$(date +%s) $1 $2\" >> /srv/lab/orders.log\necho created\nEOF\n"
     "/srv/lab/submit.sh mina coffee2; /srv/lab/submit.sh mina coffee2; /srv/lab/submit.sh jun coffee2\n\n"
     "# 키가 없으면 '같은 요청' 을 내용으로 정의할 수밖에 없다. 같은 사람이 일부러 같은 주문을 두 번 할 수도 있으니 창을 짧게 두고, 새 앱에는 멱등 키를 보내게 한다",
     S1,
     [chk('같은 사용자·같은 내용을 바로 다시 보내면 한 번만 남는다',
          'b=o$(date +%N); a=$(/srv/lab/submit.sh mina $b); c=$(/srv/lab/submit.sh mina $b); [ "$a" = created ] && [ "$c" = duplicate ] && [ "$(' + CNT1.format(u='mina', b='$b') + ')" = 1 ]'),
      chk('사용자나 내용이 다르면 따로 남는다',
          'b=p$(date +%N); /srv/lab/submit.sh mina $b >/dev/null; [ "$(/srv/lab/submit.sh jun $b)" = created ] && [ "$(/srv/lab/submit.sh mina ${b}x)" = created ] && [ "$(' + CNT1.format(u='jun', b='$b') + ')" = 1 ]'),
      chk('동시에 5번 와도 하나만 남는다',
          'b=q$(date +%N); for i in 1 2 3 4 5; do /srv/lab/submit.sh sora $b >/dev/null & done; wait; [ "$(' + CNT1.format(u='sora', b='$b') + ')" = 1 ]'),
      chk('중복 키는 약 10초 뒤 사라진다', f'b=r$(date +%N); /srv/lab/submit.sh mina $b >/dev/null; k=$({R} --scan --pattern "dup:*" | head -1); [ -n "$k" ] || exit 1; m=0; for k in $({R} --scan --pattern "dup:*"); do t=$({R} ttl $k); [ $t -ge -2 ] && [ $t -le 10 ] && [ $t != -1 ] || exit 1; [ $t -gt $m ] && m=$t; done; [ $m -ge 8 ]')])

# 2 24시간 처리 기록
CON2 = ("#!/bin/sh\n# 메시지 처리. 사용: consume.sh 메시지번호. 같은 메시지가 다시 오면 처리하지 않는다\n"
        f"R=\"{R}\"\nif [ \"$($R sismember seen $1)\" = 1 ]; then echo skip; exit 0; fi\n$R sadd seen $1 >/dev/null\n"
        "echo \"$1\" >> /srv/lab/processed.log\necho done\n")
S2 = up([('consume.sh', CON2)], 'now=$(date +%s)\nfor i in $(seq 1 3000); do echo "ZADD seen $((now - 90000 - i)) old$i"; done | $R --pipe >/dev/null\n$R zadd seen $((now - 100)) recent1 >/dev/null\n')
b.nt('처리한 메시지 번호는 24시간만 기억하기',
     f'`/srv/lab/consume.sh 메시지번호` 는 같은 메시지가 다시 오면 건너뛰려고 처리한 번호를 Redis 에 기억합니다. 지금 스크립트는 집합 명령(`SISMEMBER`·`SADD`)을 써서 번호가 **영원히** 쌓이고, 확인과 저장 사이에 같은 메시지가 동시에 오면 두 번 처리합니다. 게다가 키 `seen` 은 이미 **정렬 집합**으로 바뀌어 있어 집합 명령은 오류가 납니다. 메시지 큐는 같은 메시지를 **최대 24시간 안에만** 다시 보냅니다.\n\n'
     f'`consume.sh` 를 고쳐서 처리한 번호를 **정렬 집합 `seen`**(점수 = 처리한 유닉스 시각)에 기억하고, 부를 때마다 **24시간(86400초)보다 오래된 번호는 지우세요.** 동시에 같은 번호가 와도 한 번만 처리해야 합니다. 출력(`done`/`skip`)과 `processed.log` 기록은 그대로입니다. 키 `seen` 에는 24시간 넘은 번호와 최근 번호가 이미 들어 있습니다.',
     f'`{R} zadd seen nx 지금시각 번호` 는 처음 넣으면 `1`, 이미 있으면 `0` 을 돌려주고 한 명령이라 동시에 와도 하나만 1 을 받습니다. 오래된 것은 `{R} zremrangebyscore seen -inf $((지금 - 86400))` 로 지웁니다.',
     f"cat > /srv/lab/consume.sh <<'EOF'\n#!/bin/sh\nR=\"{R}\"\nnow=$(date +%s)\n$R zremrangebyscore seen -inf $((now - 86400)) >/dev/null\n"
     "if [ \"$($R zadd seen nx $now $1)\" != 1 ]; then echo skip; exit 0; fi\necho \"$1\" >> /srv/lab/processed.log\necho done\nEOF\n"
     f"/srv/lab/consume.sh m1; /srv/lab/consume.sh m1; {R} zcard seen\n\n"
     "# 중복 기록은 '얼마나 오래 다시 올 수 있나' 만큼만 남기면 된다. 기간을 정해 오래된 것을 지우면 메모리가 한정되고, 기간 밖에서 다시 온 메시지는 다른 방법(업무 키의 유일 제약 등)으로 막는다",
     S2,
     [chk('같은 메시지는 한 번만 처리한다', 'm=a$(date +%N); [ "$(/srv/lab/consume.sh $m)" = done ] && [ "$(/srv/lab/consume.sh $m)" = skip ] && [ $(grep -cx "$m" /srv/lab/processed.log) = 1 ]'),
      chk('동시에 6번 와도 한 번만 처리한다', 'm=b$(date +%N); for i in 1 2 3 4 5 6; do /srv/lab/consume.sh $m >/dev/null 2>&1 & done; wait; [ $(grep -cx "$m" /srv/lab/processed.log) = 1 ]'),
      chk('24시간 넘은 번호는 지워지고 seen 은 정렬 집합이다',
          f'/srv/lab/consume.sh c$(date +%N) >/dev/null 2>&1; [ "$({R} type seen)" = zset ] && [ "$({R} zcount seen -inf $(( $(date +%s) - 86401 )))" = 0 ] && [ "$({R} zcard seen)" -lt 100 ]'),
      chk('24시간 안에 처리한 번호는 지우지 않는다', f'[ "$(/srv/lab/consume.sh recent1)" = skip ] && [ -n "$({R} zscore seen recent1)" ] && ! grep -qx recent1 /srv/lab/processed.log')])

# 3 하루 한 번 메일
MAIL3 = ("#!/bin/sh\n# 하루 요약 메일. 사용: digest.sh 사용자. 하루(UTC)에 한 번만 보내야 한다\n"
         "echo \"$(date -u +%F) $1\" >> /srv/lab/mail.log\necho sent\n")
S3 = up([('digest.sh', MAIL3)])
b.nt('하루 한 번만 가는 요약 메일: 날짜 키와 자정 만료',
     f'`/srv/lab/digest.sh 사용자` 는 하루 요약 메일을 보냅니다(`/srv/lab/mail.log` 에 남음). 예약 작업이 재시도하거나 두 서버에서 함께 돌면 같은 사람에게 하루 두세 번 갑니다.\n\n'
     f'`digest.sh` 를 고쳐서 **같은 사용자에게 같은 날(UTC)** 두 번째로 부르면 보내지 않고 `skip` 을 출력하게 하세요. Redis(`{R}`) 키 이름은 `digest:사용자:날짜(YYYY-MM-DD)` 로 하고, 키는 **그날 UTC 자정이 지나면 사라지게**(만료) 하세요. 키가 영원히 남으면 안 됩니다.',
     f'키에 날짜를 넣으면 다음 날은 다른 키라 다시 보낼 수 있습니다. 자정까지 남은 초는 `$(( 86400 - $(date -u +%s) % 86400 ))` 입니다. `SET 키 1 NX EX 남은초` 로 확인과 저장을 한 번에 합니다.',
     f"cat > /srv/lab/digest.sh <<'EOF'\n#!/bin/sh\nd=$(date -u +%F); left=$(( 86400 - $(date -u +%s) % 86400 ))\n"
     f"if [ \"$({R} set digest:$1:$d 1 nx ex $left)\" != OK ]; then echo skip; exit 0; fi\n"
     "echo \"$d $1\" >> /srv/lab/mail.log\necho sent\nEOF\n/srv/lab/digest.sh mina; /srv/lab/digest.sh mina\n\n"
     "# '하루 한 번' 같은 규칙은 기간을 키 이름에 넣고, 기간이 끝나면 키가 사라지게 한다. 자정 바로 전후에 도는 작업이면 날짜를 작업 시작 시각으로 한 번만 정해 쓴다",
     S3,
     [chk('같은 날 두 번째는 보내지 않는다', 'u=a$(date +%N); [ "$(/srv/lab/digest.sh $u)" = sent ] && [ "$(/srv/lab/digest.sh $u)" = skip ] && [ $(grep -c " $u$" /srv/lab/mail.log) = 1 ]'),
      chk('동시에 4번 불러도 한 번만 보낸다', 'u=b$(date +%N); for i in 1 2 3 4; do /srv/lab/digest.sh $u >/dev/null 2>&1 & done; wait; [ $(grep -c " $u$" /srv/lab/mail.log) = 1 ]'),
      chk('키가 날짜를 담고 UTC 자정까지 만료된다',
          f'u=c$(date +%N); /srv/lab/digest.sh $u >/dev/null; k="digest:$u:$(date -u +%F)"; t=$({R} ttl $k); left=$(( 86400 - $(date -u +%s) % 86400 )); [ -n "$t" ] && [ $t -ge $((left - 5)) ] && [ $t -le $((left + 2)) ]')])

# 4 하드 링크
S4 = up(body=r'''mkdir -p uploads
awk -v s=''' + RND + r''' 'BEGIN{srand(s); for(i=1;i<=240;i++){ c=1+int(rand()*60); f=sprintf("uploads/u%03d_%d.jpg", i, int(rand()*1000)); for(k=0;k<200;k++) printf "image %d line %d\n", c, k > f; close(f) } }'
for f in uploads/*; do echo "$(sha256sum < $f | cut -c1-64) $(basename $f)"; done | sort -k2 > /srv/.lab_sums
cut -d" " -f1 /srv/.lab_sums | sort -u | wc -l | tr -d " " > /srv/.lab_nuniq
''')
b.nt('같은 내용의 업로드 파일은 하드 링크로 하나만 남기기',
     '`/srv/lab/uploads` 에는 사용자가 올린 사진 240개가 있는데, 같은 사진을 여러 사람이 올려 **내용이 같은 파일**이 많습니다. 파일 이름은 사용자마다 다르게 그대로 두어야 합니다.\n\n'
     '내용이 같은 파일들은 **하나의 실제 파일(같은 inode)을 가리키는 하드 링크**로 바꿔 디스크에 한 벌만 남기세요. 모든 파일 이름이 그대로 있어야 하고 내용도 같아야 합니다.',
     '`sha256sum` 으로 파일마다 해시를 내고 해시 순으로 정렬합니다. 같은 해시가 처음 나온 파일을 원본으로 기억해 두고, 그다음 같은 해시 파일은 `ln -f 원본 그파일` 로 바꿉니다(`-f` 는 있던 파일을 지우고 링크를 만듭니다). `ls -li` 나 `stat -c %i` 로 inode 를 확인합니다.',
     "cd /srv/lab/uploads\nsha256sum * | sort | while read h f; do\n  if [ \"$h\" = \"$prev\" ]; then ln -f \"$first\" \"$f\"; else prev=$h; first=$f; fi\ndone\n"
     "ls | wc -l; stat -c %i * | sort -u | wc -l; du -sh .\n\n"
     "# 내용 해시로 같은 파일을 찾아 한 벌만 두면(내용 주소 저장) 저장 공간이 준다. 하드 링크는 한쪽을 고치면 다른 이름도 바뀌니, 올린 뒤 바뀌지 않는 파일에만 쓴다. 오브젝트 스토리지에서는 해시를 키로 저장하고 이름은 따로 기록한다",
     S4,
     [chk('파일 이름과 내용이 그대로다', '[ "$(cd /srv/lab/uploads && for f in *; do echo "$(sha256sum < $f | cut -c1-64) $f"; done | sort -k2)" = "$(cat /srv/.lab_sums)" ]'),
      chk('같은 내용은 하나의 inode 를 쓴다',
          '[ "$(stat -c %i /srv/lab/uploads/* | sort -u | wc -l)" = "$(cat /srv/.lab_nuniq)" ] && '
          '[ "$(cd /srv/lab/uploads && for f in *; do echo "$(sha256sum < $f | cut -c1-64) $(stat -c %i $f)"; done | sort -u | cut -d" " -f1 | uniq -d | wc -l)" = 0 ]')])

b.choice('내용 해시로 막는 창을 하루로 길게 잡으면',
         '멱등 키가 없는 주문을 "같은 사용자 + 같은 내용" 해시로 막는데, 막는 창을 10초가 아니라 **하루**로 잡았습니다. 생길 수 있는 문제는?',
         '같은 사람이 같은 물건을 일부러 다시 사는 경우를 떠올려 보세요.',
         ['점심에 산 커피를 저녁에 또 사면 중복으로 막힌다', '중복이 오히려 늘어난다', '해시가 길어져 Redis 가 느려진다', '다른 사람의 주문이 막힌다'], 0,
         '내용 해시는 "실수로 다시 보낸 요청" 과 "일부러 같은 주문을 다시 한 것" 을 구분하지 못합니다. 그래서 창은 재전송이 일어나는 몇 초~수십 초로 짧게 두고, 확실히 구분하려면 앱이 요청마다 멱등 키를 만들어 보내게 합니다.')

b.fill('처음 넣을 때만 성공하는 정렬 집합 추가',
       '처리한 메시지 번호를 정렬 집합 `seen` 에 넣을 때, 이미 있으면 점수를 바꾸지 않고 0 을 돌려받아 "중복" 으로 판단하려 합니다. 빈칸을 고르세요.',
       '"없을 때만" 이라는 뜻의 옵션입니다.',
       'redis-cli ZADD seen {0} 1764910800 msg-42',
       ['NX', 'XX', 'GT', 'INCR'], [0],
       '`NX` 는 없는 원소만 넣고 이미 있으면 아무것도 하지 않아 반환값이 0 이 됩니다. `XX` 는 반대로 있는 원소만 갱신하고, `GT` 는 점수가 클 때만 갱신(6.2 부터), `INCR` 는 점수를 더합니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import plain
plain(b, {
    1: '''# 사용자와 주문 내용의 해시를 10초짜리 키로 잡는다(nx ex 10). 이미 있으면 같은 주문이 방금 온 것이다
```edit /srv/lab/submit.sh
 # 옛 앱의 주문 받기(멱등 키를 보내지 않는다). 사용: submit.sh 사용자 주문내용 → created 또는 duplicate
+h=$(printf '%s\\n%s' "$1" "$2" | sha256sum | cut -c1-64)
+if [ "$(redis-cli -p 6481 set dup:$h 1 nx ex 10)" != OK ]; then echo duplicate; exit 0; fi
 echo "$(date +%s) $1 $2" >> /srv/lab/orders.log
```

/srv/lab/submit.sh mina coffee2; /srv/lab/submit.sh mina coffee2; /srv/lab/submit.sh jun coffee2

# 키가 없으면 '같은 요청' 을 내용으로 정의할 수밖에 없다. 같은 사람이 일부러 같은 주문을 두 번 할 수도 있으니 창을 짧게 두고, 새 앱에는 멱등 키를 보내게 한다''',
    2: '''# 집합(set) 대신 시각을 점수로 하는 정렬 집합에 넣는다. 24시간(86400초)이 지난 번호를 먼저 지우고, 새로 들어갔을 때만(zadd nx 가 1) 처리한다
```edit /srv/lab/consume.sh
 R="redis-cli -p 6481"
-if [ "$($R sismember seen $1)" = 1 ]; then echo skip; exit 0; fi
-$R sadd seen $1 >/dev/null
+now=$(date +%s)
+$R zremrangebyscore seen -inf $((now - 86400)) >/dev/null
+if [ "$($R zadd seen nx $now $1)" != 1 ]; then echo skip; exit 0; fi
 echo "$1" >> /srv/lab/processed.log
```

/srv/lab/consume.sh m1; /srv/lab/consume.sh m1; redis-cli -p 6481 zcard seen

# 중복 기록은 '얼마나 오래 다시 올 수 있나' 만큼만 남기면 된다. 기간을 정해 오래된 것을 지우면 메모리가 한정되고, 기간 밖에서 다시 온 메시지는 다른 방법(업무 키의 유일 제약 등)으로 막는다''',
    3: '''# 사용자와 날짜로 만든 키를 자정까지 남은 초만큼만 잡는다. 이미 있으면 오늘은 보낸 것이다
```edit /srv/lab/digest.sh
 # 하루 요약 메일. 사용: digest.sh 사용자. 하루(UTC)에 한 번만 보내야 한다
-echo "$(date -u +%F) $1" >> /srv/lab/mail.log
+d=$(date -u +%F); left=$(( 86400 - $(date -u +%s) % 86400 ))
+if [ "$(redis-cli -p 6481 set digest:$1:$d 1 nx ex $left)" != OK ]; then echo skip; exit 0; fi
+echo "$d $1" >> /srv/lab/mail.log
 echo sent
```

/srv/lab/digest.sh mina; /srv/lab/digest.sh mina

# '하루 한 번' 같은 규칙은 기간을 키 이름에 넣고, 기간이 끝나면 키가 사라지게 한다. 자정 바로 전후에 도는 작업이면 날짜를 작업 시작 시각으로 한 번만 정해 쓴다'''
})

if __name__ == '__main__':
    preview(b)
