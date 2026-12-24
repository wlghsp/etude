import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1084: 시스템 설계 단원 82(작은 설계 종합) 손연습 2 — 작은 시스템마다 맞는 Redis 자료 구조를 직접 써 본다. 1058 뒤에 둔다.
# 근거: 2026-12-05 실습 비율 보강(Jiho "진행하시죠", 시스템 설계 19.3% → 29% 목표). 단원 82 는 21%(퀴즈 790·838, 실습 1058·839).
# 비교한 세트: 790(알림 발송·단축 URL 클릭 집계·주문 사슬 퀴즈), 838(게임 순위표·좌석 예약·팔로우 피드 퀴즈), 1058(순위와 앞뒤·같은 점수·짧은 코드·팔로워 많은 글),
#   839(느린 상품 화면), 1051(Redis 락·재고), 1057(Redis 샤드·핫키), 1074(알림 큐), 1080(SCAN·조회수 RENAME).
#   겹치지 않게: 좌석 여러 개를 한꺼번에 잡거나 하나도 안 잡기(Lua), 단축 URL 의 순 방문자를 HyperLogLog 로, 일간·주간 활성 사용자를 비트맵으로,
#   가까운 가게 찾기를 GEO 로, 최근 1시간 인기 검색어를 분 단위 정렬 집합 합치기로 다룬다.
# 샌드박스 linux(etude-linux, redis 6.0: GEOSEARCH 는 6.2 부터라 GEORADIUS 를 쓴다). 학습자는 root.

def put(path, text):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"

PORT = 6471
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

b = SetBuilder(1084, '좌석 잡기와 방문자 세기 실습: 좌석 묶음 잡기, 단축 URL 순 방문자, 일간·주간 활성 사용자, 가까운 가게, 최근 1시간 인기 검색어',
               '작은 시스템마다 맞는 Redis 자료 구조를 직접 써 봅니다. 좌석 여러 개를 한꺼번에 잡거나 하나도 안 잡게 Lua 로 묶고, 단축 URL 의 순 방문자를 HyperLogLog 로 적은 메모리에 세고, '
               '일간·주간 활성 사용자를 비트맵으로 세고, 가까운 가게를 GEO 로 찾고, 최근 1시간 인기 검색어를 분 단위 정렬 집합을 합쳐 구합니다.',
               'linux', '시스템 설계', 82, 0, '🧰',
               [{"title": "Redis HyperLogLog", "url": "https://redis.io/docs/latest/develop/data-types/probabilistic/hyperloglogs/"},
                {"title": "Redis bitmaps", "url": "https://redis.io/docs/latest/develop/data-types/bitmaps/"},
                {"title": "Redis GEORADIUS", "url": "https://redis.io/docs/latest/commands/georadius/"},
                {"title": "Redis ZUNIONSTORE", "url": "https://redis.io/docs/latest/commands/zunionstore/"}], 1084)
b.use_case = '좌석 예약·순 방문자·활성 사용자·근처 찾기·실시간 인기 순위 같은 작은 기능을 알맞은 자료 구조로 빠르게 만들 수 있어요.'

# 1 좌석 묶음
HOLD1 = (f"#!/bin/sh\n# 좌석 잡기(10분). 사용: hold.sh 사용자 좌석 [좌석 ...] → ok(종료 0) 또는 taken(종료 1)\nR=\"{R}\"\nu=$1; shift\n"
         "for s in \"$@\"; do\n  r=$($R set seat:$s $u nx ex 600)\n  [ \"$r\" = OK ] || { echo taken; exit 1; }\ndone\necho ok\n")
S1 = up([('hold.sh', HOLD1)])
b.nt('좌석 여러 개를 한꺼번에 잡거나, 하나도 안 잡기',
     f'공연 예매에서 `/srv/lab/hold.sh 사용자 좌석...` 이 좌석을 10분 동안 잡습니다(키 `seat:좌석`, 값은 사용자). 지금은 좌석을 하나씩 잡다가 중간에 남이 잡은 좌석을 만나면 멈추는데, **앞에서 잡은 좌석은 그대로 남아** 일행이 따로 앉게 되거나 다른 손님이 그 좌석을 못 삽니다.\n\n'
     f'`hold.sh` 를 고쳐서 요청한 좌석을 **모두 잡거나, 하나라도 이미 잡혀 있으면 아무것도 잡지 않게** 하세요(동시에 여러 손님이 요청해도). 성공하면 `ok`(종료 0), 실패하면 `taken`(종료 1)입니다. 잡은 좌석은 600초 뒤 풀립니다. Redis 는 `{R}` 입니다.',
     '확인과 잡기가 한 번에 일어나야 하므로 Lua 스크립트(`--eval`)로 묶습니다. 모든 키에 `EXISTS` 를 먼저 보고, 하나라도 있으면 0 을 돌려주고, 아니면 모두 `SET ... EX 600` 합니다. `{R} --eval 파일 키1 키2 , 값` 처럼 키와 인자를 쉼표로 나눕니다. 여러 키를 한꺼번에 비어 있을 때만 쓰는 `MSETNX` 는 만료를 함께 걸 수 없습니다.',
     "cat > /srv/lab/hold.lua <<'EOF'\nfor i, k in ipairs(KEYS) do if redis.call('EXISTS', k) == 1 then return 0 end end\n"
     "for i, k in ipairs(KEYS) do redis.call('SET', k, ARGV[1], 'EX', 600) end\nreturn 1\nEOF\n"
     f"cat > /srv/lab/hold.sh <<'EOF'\n#!/bin/sh\nR=\"{R}\"\nu=$1; shift\nkeys=\"\"; for s in \"$@\"; do keys=\"$keys seat:$s\"; done\n"
     "if [ \"$($R --eval /srv/lab/hold.lua $keys , $u)\" = 1 ]; then echo ok; else echo taken; exit 1; fi\nEOF\n"
     "/srv/lab/hold.sh mina A1 A2; /srv/lab/hold.sh jun A2 A3; redis-cli -p 6471 exists seat:A3\n\n"
     "# 여러 자원을 한꺼번에 잡을 때 하나씩 잡으면 실패한 순간 앞의 것이 남는다. 확인과 잡기를 한 번의 원자적 동작(Lua, 트랜잭션)으로 묶고, 잡은 것에는 늘 만료를 건다",
     S1,
     [chk('일부가 이미 잡혀 있으면 아무것도 잡지 않는다',
          f'p=x$(date +%N); {R} del seat:${{p}}1 seat:${{p}}2 seat:${{p}}3 >/dev/null; /srv/lab/hold.sh mina ${{p}}1 ${{p}}2 >/dev/null; o=$(/srv/lab/hold.sh jun ${{p}}3 ${{p}}2); r=$?; '
          f'[ "$o" = taken ] && [ $r = 1 ] && [ "$({R} exists seat:${{p}}3)" = 0 ] && [ "$({R} get seat:${{p}}2)" = mina ]'),
      chk('다 비어 있으면 모두 잡고 600초 만료가 걸린다',
          f'p=y$(date +%N); o=$(/srv/lab/hold.sh sora ${{p}}1 ${{p}}2 ${{p}}3); r=$?; [ "$o" = ok ] && [ $r = 0 ] && for k in 1 2 3; do [ "$({R} get seat:$p$k)" = sora ] && t=$({R} ttl seat:$p$k) && [ $t -gt 590 ] && [ $t -le 600 ] || exit 1; done'),
      chk('10명이 동시에 같은 두 좌석을 요청해도 한 사람만 둘 다 잡는다',
          f'p=z$(date +%N); for i in 1 2 3 4 5; do /srv/lab/hold.sh u$i ${{p}}1 ${{p}}2 >/dev/null 2>&1 & /srv/lab/hold.sh v$i ${{p}}2 ${{p}}1 >/dev/null 2>&1 & done; wait; a=$({R} get seat:${{p}}1); c=$({R} get seat:${{p}}2); [ -n "$a" ] && [ "$a" = "$c" ]')])

# 2 HyperLogLog
S2 = up(body=r'''awk -v s=''' + RND + r''' 'BEGIN{srand(s); split("aZ3k b7Qx c9Lm d2Wp", C, " "); split("4000 12000 25000 800", U, " ")
  for(c=1;c<=4;c++) for(i=0;i<U[c]*2;i++) printf "%s v%d\n", C[c], int(rand()*U[c]) + c*1000000 }' > clicks.log
awk '{print $1, $2}' clicks.log | sort -u | awk '{n[$1]++} END{for(c in n) print c, n[c]}' | sort > /srv/.lab_exact
''')
b.nt('단축 URL 의 순 방문자를 HyperLogLog 로 적은 메모리에 세기',
     f'단축 URL 서비스의 클릭 기록 `/srv/lab/clicks.log`(`코드 방문자`)가 있습니다. 코드마다 **순 방문자 수**(같은 방문자는 한 번)를 보여 주려 하는데, 방문자 집합을 그대로 저장하면 인기 코드 하나에 수백 MB 가 듭니다.\n\n'
     f'코드마다 HyperLogLog 키 `uv:코드` 에 방문자를 넣고(`PFADD`), `PFCOUNT` 로 센 값을 `코드 순방문자수` 모양으로 코드 순 정렬해 `/tmp/uniq.txt` 에 쓰세요. HyperLogLog 는 오차가 1% 안팎이라 정확한 수와 조금 달라도 됩니다. Redis 는 `{R}` 입니다.',
     f'`awk \'{{print "PFADD uv:" $1, $2}}\' clicks.log | {R} --pipe` 로 한꺼번에 넣으면 빠릅니다(줄마다 redis-cli 를 띄우면 몇 분 걸립니다). 그다음 코드마다 `{R} pfcount uv:코드` 를 합니다.',
     f"awk '{{print \"PFADD uv:\" $1, $2}}' /srv/lab/clicks.log | {R} --pipe\n"
     f"for c in $(cut -d' ' -f1 /srv/lab/clicks.log | sort -u); do echo \"$c $({R} pfcount uv:$c)\"; done | sort > /tmp/uniq.txt\ncat /tmp/uniq.txt; {R} memory usage uv:c9Lm\n\n"
     "# HyperLogLog 는 방문자가 몇 명이든 키 하나가 12KB 안팎이고 오차는 약 0.81% 다. '정확히 누구' 가 아니라 '몇 명' 만 필요할 때 쓴다. 여러 날을 합칠 때는 PFMERGE 를 쓴다",
     S2,
     [chk('코드마다 uv 키의 PFCOUNT 가 정확한 수의 5% 안이다',
          f'while read c n; do g=$({R} pfcount uv:$c 2>/dev/null); [ -n "$g" ] && [ $(( (g - n) * (g - n) * 400 )) -le $(( n * n )) ] || exit 1; done < /srv/.lab_exact; [ "$({R} type uv:aZ3k)" = string ]'),
      chk('/tmp/uniq.txt 가 PFCOUNT 값과 같다', f'[ "$(grep . /tmp/uniq.txt 2>/dev/null | tr -s " " | sort)" = "$(cut -d" " -f1 /srv/.lab_exact | while read c; do echo "$c $({R} pfcount uv:$c)"; done | sort)" ]')])

# 3 비트맵
S3 = up(body=r'''awk -v s=''' + RND + r''' 'BEGIN{srand(s); for(d=1;d<=7;d++){ n=3000+int(rand()*2000); for(i=0;i<n;i++) printf "2026120%d %d\n", d, int(rand()*rand()*50000) } }' > active.log
sort -u active.log | awk '{n[$1]++} END{for(d in n) print d, n[d]}' | sort > /srv/.lab_dau
cut -d" " -f2 active.log | sort -u | wc -l | tr -d " " > /srv/.lab_wau
''')
b.nt('일간·주간 활성 사용자를 비트맵으로 세기',
     f'`/srv/lab/active.log` 는 7일 동안 접속한 기록입니다(`날짜 사용자번호`, 사용자 번호는 0~49999, 같은 날 여러 번 나올 수 있음). 날마다 몇 명이 접속했는지(DAU), 7일 동안 한 번이라도 접속한 사람이 몇 명인지(WAU)를 사용자당 1비트로 세려 합니다.\n\n'
     f'1. 날마다 비트맵 키 `dau:날짜` 에 접속한 사용자 번호의 비트를 1 로 켜세요(`SETBIT`).\n'
     f'2. 7일치를 OR 로 합친 키 `wau:week49` 를 만들고, 그 키의 켜진 비트 수(주간 활성 사용자 수)를 `/tmp/wau.txt` 에 쓰세요. Redis 는 `{R}` 입니다.',
     f'`awk \'{{print "SETBIT dau:" $1, $2, 1}}\' active.log | {R} --pipe` 로 넣고, `{R} bitop or wau:week49 dau:20261201 ... dau:20261207` 로 합친 뒤 `{R} bitcount wau:week49` 로 셉니다. 날마다의 DAU 는 `bitcount dau:날짜` 입니다.',
     f"awk '{{print \"SETBIT dau:\" $1, $2, 1}}' /srv/lab/active.log | {R} --pipe\n"
     f"{R} bitop or wau:week49 $(for d in 1 2 3 4 5 6 7; do printf 'dau:2026120%s ' $d; done)\n{R} bitcount wau:week49 > /tmp/wau.txt; cat /tmp/wau.txt; {R} bitcount dau:20261201\n\n"
     "# 사용자 5만 명이면 하루치 비트맵은 약 6KB 다. 날짜별 키를 OR 로 합치면 주간·월간, AND 로 합치면 '이틀 연속 접속' 도 바로 구한다. 사용자 번호가 드문드문 아주 크면 비트맵이 커지니 HyperLogLog 나 집합을 고른다",
     S3,
     [chk('날마다 dau 비트 수가 그날 접속자 수와 같다', f'while read d n; do [ "$({R} bitcount dau:$d 2>/dev/null)" = $n ] || exit 1; done < /srv/.lab_dau'),
      chk('wau:week49 와 /tmp/wau.txt 가 7일 순 접속자 수다', f'[ "$({R} bitcount wau:week49 2>/dev/null)" = "$(cat /srv/.lab_wau)" ] && [ "$(tr -d "[:space:]" < /tmp/wau.txt 2>/dev/null)" = "$(cat /srv/.lab_wau)" ]')])

# 4 GEO
S4 = up(body=r'''awk -v s=''' + RND + r''' 'BEGIN{srand(s); pi=atan2(0,-1); lon0=127.0276; lat0=37.4979; k=0
  while(k<120){ dx=(rand()*2-1)*3000; dy=(rand()*2-1)*3000; d=sqrt(dx*dx+dy*dy); if(d>930 && d<1070) continue
    if(d<1000){ bad=0; for(j=1;j<=nd;j++) if(d-D[j]<3 && D[j]-d<3) bad=1; if(bad) continue; D[++nd]=d }
    lat=lat0+dy/111320; lon=lon0+dx/(111320*cos(lat0*pi/180)); k++; printf "store%03d %.6f %.6f\n", k, lon, lat } }' > stores.txt
echo "127.0276 37.4979" > here.txt
awk -v lon0=127.0276 -v lat0=37.4979 'BEGIN{pi=atan2(0,-1); r=6372797.560856} {a=lat0*pi/180; b=$3*pi/180; dl=($2-lon0)*pi/180; dp=b-a
  h=sin(dp/2)^2+cos(a)*cos(b)*sin(dl/2)^2; d=2*r*atan2(sqrt(h), sqrt(1-h)); if(d<=1000) printf "%.3f %s\n", d, $1}' stores.txt | sort -n | cut -d" " -f2 > /srv/.lab_near
''')
b.nt('지금 위치에서 1km 안의 가게를 가까운 순으로(GEO)',
     f'`/srv/lab/stores.txt` 는 가게 목록입니다(`이름 경도 위도`). 사용자의 지금 위치는 `/srv/lab/here.txt`(`경도 위도`)입니다. 가게를 Redis GEO 키 `stores` 에 넣고, 지금 위치에서 **1km 안**의 가게 이름을 **가까운 순**으로 한 줄에 하나씩 `/tmp/near.txt` 에 쓰세요. Redis 는 `{R}`(6.0) 입니다.',
     f'`GEOADD stores 경도 위도 이름` 으로 넣고(`awk` 로 명령을 만들어 `{R} --pipe`), `{R} georadius stores 경도 위도 1 km ASC` 로 찾습니다. `GEOSEARCH` 는 6.2 부터라 이 서버에는 없습니다. 경도가 먼저입니다.',
     f"awk '{{print \"GEOADD stores\", $2, $3, $1}}' /srv/lab/stores.txt | {R} --pipe\nset -- $(cat /srv/lab/here.txt)\n{R} georadius stores $1 $2 1 km ASC > /tmp/near.txt; cat /tmp/near.txt\n\n"
     "# GEO 는 위치를 geohash 점수로 정렬 집합에 넣어 반경 검색을 빠르게 한다. 가게가 아주 많으면 지역별로 키를 나누고, 영업 중 같은 조건은 찾은 뒤 거른다",
     S4,
     [chk('1km 안의 가게가 가까운 순으로 맞다', '[ "$(grep . /tmp/near.txt 2>/dev/null | tr -d " " | paste -sd,)" = "$(paste -sd, /srv/.lab_near)" ]'),
      chk('stores GEO 키에 가게가 모두 있다', f'[ "$({R} zcard stores)" = 120 ] && [ -n "$({R} geopos stores store001 | head -1)" ]')])

# 5 최근 1시간 인기 검색어
S5 = up(body=r'''now=1764910800; echo $now > now.txt
awk -v s=''' + RND + r''' -v now=$now 'BEGIN{srand(s)
  split("redis:90 kafka:72 docker:55 nginx:41 mariadb:30 helm:18 vim:12 grep:9", W, " ")
  for(i in W){ split(W[i], p, ":"); for(k=0;k<p[2];k++) printf "%d %s\n", now-3540+int(rand()*3530), p[1] }
  for(k=0;k<300;k++) printf "%d %s\n", now-7190+int(rand()*3500), "blackfriday"
  for(k=0;k<60;k++) printf "%d %s\n", now-7190+int(rand()*3500), "nginx" }' | sort -n > searches.log
''')
TOP5 = 'redis,kafka,docker,nginx,mariadb'
b.nt('최근 1시간 인기 검색어: 분 단위 정렬 집합을 합치기',
     f'`/srv/lab/searches.log` 는 최근 2시간의 검색 기록입니다(`유닉스시각 검색어`). 지금 시각은 `/srv/lab/now.txt` 입니다. "최근 1시간 인기 검색어" 를 매번 기록 전체로 세면 느려서, **분마다** 정렬 집합에 세어 두고 필요할 때 **최근 60분 것만 합치기로** 했습니다.\n\n'
     f'1. 기록을 분 단위 키 `q:분`(분 = 유닉스시각 / 60 의 몫)에 `ZINCRBY` 로 세세요.\n'
     f'2. **지금 직전 60분**(`지금분-59` ~ `지금분`, 지금분 = 지금 / 60) 키들을 `ZUNIONSTORE` 로 합쳐 `top:60m` 에 저장하세요. 2시간 전 유행어가 섞이면 안 됩니다. Redis 는 `{R}` 입니다.',
     f'`awk \'{{print "ZINCRBY q:" int($1/60), 1, $2}}\' searches.log | {R} --pipe` 로 세고, 키 이름 60개를 만들어 `{R} zunionstore top:60m 60 q:... q:...` 합니다. 확인은 `{R} zrevrange top:60m 0 4 withscores` 입니다.',
     f"awk '{{print \"ZINCRBY q:\" int($1 / 60), 1, $2}}' /srv/lab/searches.log | {R} --pipe\nm=$(( $(cat /srv/lab/now.txt) / 60 ))\n"
     f"keys=$(for i in $(seq 0 59); do printf 'q:%s ' $((m - i)); done)\n{R} zunionstore top:60m 60 $keys\n{R} zrevrange top:60m 0 4 withscores\n\n"
     "# 시간 창 순위는 '작은 구간마다 미리 세고, 볼 때 합친다'. 오래된 분 키에는 만료를 걸어 저절로 지운다. 합친 결과도 몇 초 캐시하면 요청마다 60개를 합치지 않아도 된다",
     S5,
     [chk('top:60m 의 상위 5개가 최근 1시간 인기 검색어다', f'[ "$({R} zrevrange top:60m 0 4 2>/dev/null | paste -sd,)" = "{TOP5}" ]'),
      chk('2시간 전 유행어와 수는 섞이지 않았다', f'[ -z "$({R} zscore top:60m blackfriday)" ] && [ "$({R} zscore top:60m nginx)" = 41 ] && [ "$({R} zscore top:60m redis)" = 90 ]')])

b.choice('순 방문자 수를 정확히 세면',
         '단축 URL 하나에 하루 순 방문자가 2천만 명입니다. 방문자 ID(평균 20바이트)를 집합(`SADD`)에 넣어 정확히 세면 그 키 하나가 어느 정도 메모리를 쓸까요?',
         '2천만 × (ID + 집합 오버헤드) 를 어림해 보세요.',
         ['수백 MB 이상', '약 12KB', '약 1MB', '정확히 20MB'], 0,
         'ID 만 해도 400MB 이고 집합의 내부 구조까지 더하면 그 이상입니다. HyperLogLog 는 몇 명이든 약 12KB 로 0.81% 안팎의 오차로 셉니다. 정확한 수가 꼭 필요한 정산 같은 곳이 아니라면 HLL 이 맞습니다.')

b.fill('여러 날의 비트맵을 합쳐 한 번이라도 접속한 사람',
       '`dau:날짜` 비트맵 7개를 합쳐 "7일 중 한 번이라도 접속한 사람" 비트맵을 만들려 합니다. 빈칸을 고르세요.',
       '비트 단위 연산 이름입니다. 둘 중 하나라도 켜져 있으면 켜집니다.',
       'redis-cli BITOP {0} wau:week49 dau:20261201 dau:20261202 dau:20261203 dau:20261204 dau:20261205 dau:20261206 dau:20261207',
       ['OR', 'AND', 'XOR', 'NOT'], [0],
       '`OR` 는 어느 날이든 켜진 비트를 켜서 "한 번이라도" 가 됩니다. `AND` 는 7일 모두 접속한 사람, `XOR` 는 접속한 날이 홀수 일인 사람, `NOT` 은 키 하나만 받아 뒤집습니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import plain
plain(b, {
    1: '''# Lua 로 "하나라도 잡혀 있으면 0, 모두 비었으면 전부 잡고 1" 을 한 번에 한다
```edit /srv/lab/hold.lua
+for i, k in ipairs(KEYS) do if redis.call('EXISTS', k) == 1 then return 0 end end
+for i, k in ipairs(KEYS) do redis.call('SET', k, ARGV[1], 'EX', 600) end
+return 1
```

# 좌석마다 키 이름(seat:번호)을 만들어 Lua 를 한 번 부른다. 키들과 인자는 빈칸을 둔 쉼표로 나눈다
```edit /srv/lab/hold.sh
 u=$1; shift
-for s in "$@"; do
-  r=$($R set seat:$s $u nx ex 600)
-  [ "$r" = OK ] || { echo taken; exit 1; }
-done
-echo ok
+keys=""; for s in "$@"; do keys="$keys seat:$s"; done
+if [ "$($R --eval /srv/lab/hold.lua $keys , $u)" = 1 ]; then echo ok; else echo taken; exit 1; fi
```

/srv/lab/hold.sh mina A1 A2; /srv/lab/hold.sh jun A2 A3; redis-cli -p 6471 exists seat:A3

# 여러 자원을 한꺼번에 잡을 때 하나씩 잡으면 실패한 순간 앞의 것이 남는다. 확인과 잡기를 한 번의 원자적 동작(Lua, 트랜잭션)으로 묶고, 잡은 것에는 늘 만료를 건다'''
})

if __name__ == '__main__':
    preview(b)
