import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1289: 시스템 설계 단원 99(시계와 순서) 실습 3 — 931 뒤에 둔다. 실습 4개(퀴즈 없음).
# 근거: 2026-12-15 Jiho "작업 계속 진행하자" / "병렬로 에이전트 돌려서 작업량을 늘려줘"(코디네이터 전달). 단원 99 는 실습 23.1%(930·931 의 6문제).
# 비교한 세트(new_sets·migrations·02_content_snapshot 을 영어 명령과 한국어 표현으로 grep):
#   928·929(퀴즈: 단조 시계·LWW·같은 초·버전·오차 한도와 커밋 대기 개념·서머타임·윤초·시간대), 930(단조 시계로 경과 시간, 순서 값을 Redis INCR 로,
#   세션 만료를 Redis TTL 로), 931(버전 조건부 쓰기·램포트 시계·토큰 시각 허용 오차), 1118(샤드 사이 주문 번호 — 방식 자유, 스노플레이크는 주석 한 줄),
#   1051(Redis 락·펜싱 토큰 — 그래서 펜싱은 넣지 않음), 1081(updated_at 증분 동기화의 같은 초 — 그래서 넣지 않음), 1253(임대 하트비트), 1215·1277·1083(관측·saga).
#   "벡터 시계" 는 928 퀴즈 해설에 이름만 나오고, 스노플레이크·시계 되돌림 대응, NTP 식 오프셋 계산, 커밋 대기를 직접 만드는 실습은 어디에도 없다.
#   겹치지 않게:
#   1 시간순 64비트 번호(스노플레이크 방식) 발급기가 시계 되돌림에서 같은 번호·작아지는 번호를 낸다 → 마지막 시각을 이어 쓰기, 순번이 차면 다음 ms, 크게 되돌아가면 거절.
#     930:1 은 경과 시간을 단조 시계로 재는 것이고, 1118 은 샤드 번호를 나누는 것이라 되돌림을 다루지 않는다.
#   2 버전 벡터로 동시에 쓴 값을 형제로 남기기(장바구니). 931:1 은 CAS 재시도로 한 값만 남기고, 931:2 는 램포트 번호다. 여기서는 "둘 다 남겨 클라이언트가 합친다".
#   3 NTP 처럼 네 시각(t1~t4)으로 시계 차이를 재고, 여러 번 재서 왕복 지연이 가장 짧은 표본을 고른다. 931:3 은 이미 아는 오차를 허용하는 쪽이다.
#   4 오차 한도를 아는 시계로 순서를 지키는 커밋 대기(929:1 퀴즈의 실습 짝). 930:2 는 시계 대신 번호 서버를 쓰는 쪽이다.
# 샌드박스 linux-db(etude-linux-db: ubuntu 22.04, sh=dash, MariaDB 10.6, redis, perl(IO::Socket::INET·Time::HiRes), GNU date 의 %3N, nc(openbsd)).
#   단원의 다른 실습(930·931)은 linux 지만 1·4번이 주문 표·커밋 기록을 진짜 MariaDB 에 쓰므로 linux-db 로 한다. 풀이·채점은 python3 를 쓰지 않는다.
#   서버 시계를 바꿀 수 없어 시계는 offset 파일을 더하는 스크립트로 흉내 낸다. 3번의 "느리고 고르지 않은 망" 은 시각 서버(perl)가 받기 전·보낸 뒤에 기다려 흉내 낸다.
# 학습자는 root. 기대값은 /var/tmp/.lab_* (위협 모델 안). 채점은 dash, 값·이름·포트·오차를 매번 바꾼다.

def put(path, text):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"

def up(t, files, extra=''):
    D = f'/srv/lab/{t}'
    return (f"umask 022; rm -rf {D}; mkdir -p {D}; " + '; '.join(put(f'{D}/{n}', x) for n, x in files)
            + '; chmod +x ' + ' '.join(f'{D}/{n}' for n, x in files if not n.endswith('.pl')) + (('; ' + extra) if extra else ''))

RND = 'r=$(od -An -N4 -tu4 /dev/urandom | tr -d " "); '

b = SetBuilder(1289, '되돌아간 시계와 오차 다루기 실습: 시계가 되돌아가자 겹친 주문 번호, 함께 고친 장바구니의 사라진 물건, 지연을 빼고 재는 시계 차이, 오차 한도만큼 기다리는 커밋',
               '시각에 기대는 장치를 직접 만들고 고칩니다. 시계가 되돌아가도 겹치지 않는 시간순 번호, 동시에 쓴 값을 버리지 않는 버전 벡터, '
               '왕복 지연을 빼고 재는 서버 사이 시계 차이, 시계 오차 한도만큼 기다려 순서를 지키는 커밋을 진짜 MariaDB 와 셸로 해 봅니다.',
               'linux-db', '시스템 설계', 99, 0, '🔢',
               [{"title": "Designing Data-Intensive Applications 5장: 동시 쓰기 감지(버전 벡터), 8장: 믿을 수 없는 시계 (Kleppmann)", "url": "https://dataintensive.net/"},
                {"title": "Twitter: Announcing Snowflake", "url": "https://blog.x.com/engineering/en_us/a/2010/announcing-snowflake"},
                {"title": "RFC 5905 NTPv4: 8장 On-Wire Protocol (offset·delay)", "url": "https://www.rfc-editor.org/rfc/rfc5905#section-8"},
                {"title": "Spanner: Google's Globally-Distributed Database (TrueTime·commit wait)", "url": "https://research.google/pubs/spanner-googles-globally-distributed-database-2/"}], 1289)
b.use_case = '시계가 되돌아가도 겹치지 않는 번호, 동시에 쓴 값을 살리는 버전 벡터, 지연을 뺀 시계 차이 측정, 오차 한도만큼 기다리는 커밋을 직접 만들어 볼 수 있어요.'

# ---------------------------------------------------------------- 1 시계가 되돌아가자 겹친 주문 번호
D1 = '/srv/lab/s1'
EPOCH = 1767225600000
CLOCK1 = (f"#!/bin/sh\n# 이 서버의 벽시계(밀리초). NTP 가 시계를 옮기면 offset(밀리초)이 바뀐 것과 같다.\n"
          f"echo $(( $(date +%s%3N) + $(cat {D1}/offset) ))\n")
GENID1 = f'''#!/bin/sh
# 주문 번호 발급기. 사용: genid.sh  -> 64비트 주문 번호 한 줄 (한 번에 하나씩 불린다)
# 번호 = (시각ms - EPOCH) << 22 | 일꾼번호 << 12 | 순번(0~4095)
# 상태 파일 state: "마지막으로 번호에 쓴 시각ms 순번"
D={D1}
EPOCH={EPOCH}
W=$(cat $D/worker)
now=$($D/clock)
if [ -s $D/state ]; then read last seq < $D/state; else last=0; seq=0; fi
if [ "$now" = "$last" ]; then seq=$((seq + 1)); else seq=0; fi
echo "$now $seq" > $D/state
echo $(( ((now - EPOCH) << 22) | (W << 12) | seq ))
'''
DEMO1 = f'''#!/bin/sh
# 번호 150개를 만들고, 시계를 그동안 흐른 만큼 되돌린 뒤(NTP 가 한 번에 맞춘 것처럼) 150개를 더 만들어 shop.orders 에 넣어 본다.
D={D1}; o=$(cat $D/offset)
a=$($D/clock); for i in $(seq 150); do $D/genid.sh; done > /tmp/ids.txt
z=$($D/clock); echo $((o - (z - a) - 50)) > $D/offset
for i in $(seq 150); do $D/genid.sh; done >> /tmp/ids.txt
echo $o > $D/offset
mariadb shop -e "DELETE FROM orders"
sed 's/.*/INSERT IGNORE INTO orders (id) VALUES (&);/' /tmp/ids.txt | mariadb shop
p=0; down=0; for x in $(cat /tmp/ids.txt); do [ "$x" -gt "$p" ] || down=$((down + 1)); p=$x; done
n=$(wc -l < /tmp/ids.txt); s=$(mariadb -N shop -e "SELECT COUNT(*) FROM orders")
echo "만든 번호 $n개, 저장된 주문 $s개(같은 번호로 저장 실패 $((n - s))개), 바로 앞 번호보다 크지 않은 번호 $down개"
'''
S1 = up('s1', [('clock', CLOCK1), ('genid.sh', GENID1), ('demo.sh', DEMO1)],
        DBUP + "; mariadb -e 'DROP DATABASE IF EXISTS shop; CREATE DATABASE shop; "
        "CREATE TABLE shop.orders (id BIGINT UNSIGNED PRIMARY KEY, created_at DATETIME(3) NOT NULL DEFAULT NOW(3)) ENGINE=InnoDB'; "
        + RND + f"echo $(( r % 1000 + 10 )) > {D1}/worker; echo 0 > {D1}/offset")
P1 = f'D={D1}; E={EPOCH}; W=$(cat $D/worker); echo 0 > $D/offset; rm -f $D/state; ' + RND
SOL1 = f'''cat {D1}/genid.sh; {D1}/demo.sh
cat > {D1}/genid.sh <<'EOF'
#!/bin/sh
# 주문 번호 발급기. 사용: genid.sh  -> 64비트 주문 번호 한 줄 (한 번에 하나씩 불린다)
# 번호 = (시각ms - EPOCH) << 22 | 일꾼번호 << 12 | 순번(0~4095)
# 상태 파일 state: "마지막으로 번호에 쓴 시각ms 순번"
D={D1}
EPOCH={EPOCH}
W=$(cat $D/worker)
now=$($D/clock)
if [ -s $D/state ]; then read last seq < $D/state; else last=0; seq=0; fi
if [ "$now" -gt "$last" ]; then
  t=$now; seq=0
elif [ $((last - now)) -gt 2000 ]; then
  echo "clock moved backwards by $((last - now))ms" >&2; exit 1
else
  t=$last; seq=$((seq + 1))
  if [ $seq -gt 4095 ]; then t=$((last + 1)); seq=0; fi
fi
echo "$t $seq" > $D/state
echo $(( ((t - EPOCH) << 22) | (W << 12) | seq ))
EOF
{D1}/demo.sh

# 시간순 번호는 "시각이 앞으로만 간다" 를 믿는다. 시계가 되돌아가면 이미 쓴 시각을 다시 써 같은 번호가 나오거나, 앞 번호보다 작은 번호가 나온다
# 조금 되돌아간 동안은 마지막 시각에 순번만 올려 이어 쓰고(순번이 차면 다음 ms 를 미리 빌려 씀), 너무 크게 되돌아가면 번호를 내지 않고 실패해 사람이 보게 한다
# 상태 파일이 사라지면(재시작) 이 보호도 사라지므로, 실제 발급기는 재시작할 때 마지막 시각을 디스크나 다른 곳에서 다시 읽는다'''
b.nt('NTP 가 시계를 되돌리자 같은 주문 번호가 두 번 나왔다',
     f'주문 번호 발급기 `{D1}/genid.sh` 는 트위터 스노플레이크처럼 **시각(ms)·일꾼 번호·순번** 을 묶어 시간순 64비트 번호를 만듭니다. '
     '어젯밤 NTP 가 이 서버 시계를 1초쯤 한 번에 되돌린 뒤, 주문 저장이 "Duplicate entry" 로 실패하고 주문 목록 순서가 뒤엉켰습니다.\n\n'
     f'- 이 서버의 벽시계는 `{D1}/clock` 이 흉내 냅니다. `{D1}/offset`(밀리초)을 바꾸면 시계를 그만큼 옮긴 것과 같습니다.\n'
     f'- 지금 상태 확인: `{D1}/demo.sh` (번호를 만들다가 시계를 되돌리고 더 만들어 `shop.orders` 에 넣어 봅니다)\n\n'
     '`genid.sh` 를 고쳐 다음 규칙을 지키게 하세요. 번호의 비트 배치, 일꾼 번호, 상태 파일 `state` 의 형식(`마지막시각ms 순번`)은 그대로 둡니다.\n\n'
     '1. 지금 시각이 마지막 시각보다 **크면** 지금 시각, 순번 0 으로 냅니다(지금과 같음).\n'
     '2. 지금 시각이 마지막 시각과 **같거나 작고, 그 차이가 2000ms 이하**면 마지막 시각을 그대로 쓰고 순번을 1 올립니다. '
     '순번이 4095 를 넘으면 마지막 시각 + 1ms, 순번 0 으로 냅니다.\n'
     '3. 마지막 시각보다 **2000ms 넘게 작으면** 번호를 내지 않고(출력 없음) 종료 코드 1 로 끝내며, 상태 파일도 바꾸지 않습니다.\n\n'
     '채점은 시계를 여러 만큼 되돌리고 상태 파일을 미리 채워 둔 뒤 번호를 받아 봅니다.',
     '고장의 뿌리는 `if [ "$now" = "$last" ]` 입니다. 시각이 같을 때만 순번을 올리니, 되돌아간 시각에서는 순번 0 부터 다시 시작해 예전에 낸 번호를 그대로 다시 냅니다. '
     '"앞으로 간 경우" 와 "제자리이거나 뒤로 간 경우" 를 `-gt` 로 나누고, 뒤로 간 경우에는 `now` 대신 `last` 를 쓰세요. dash 의 `$(( ))` 와 `[ -gt ]` 는 64비트 정수라 번호를 그대로 비교할 수 있습니다.',
     SOL1, S1,
     [chk('시계가 조금 되돌아가도 번호가 겹치지 않고 계속 커진다',
          P1 + 'for i in $(seq 40); do $D/genid.sh || exit 1; done > /tmp/.s1a; '
               'echo -$(( r % 700 + 300 )) > $D/offset; for i in $(seq 40); do $D/genid.sh || exit 1; done >> /tmp/.s1a; echo 0 > $D/offset; rm -f $D/state; '
               '[ "$(sort -u /tmp/.s1a | wc -l)" = 80 ] || exit 1; p=0; for x in $(cat /tmp/.s1a); do [ "$x" -gt "$p" ] && [ $(( (x >> 12) & 1023 )) = "$W" ] || exit 1; p=$x; done'),
      chk('조금 되돌아가면 마지막 시각을 이어 쓰고, 순번이 차면 다음 ms 로 넘어간다',
          P1 + 'n=$($D/clock); L=$((n + 1200 + r % 500)); echo "$L 7" > $D/state; x=$($D/genid.sh); s1=$(cat $D/state); '
               'echo "$L 4095" > $D/state; y=$($D/genid.sh); s2=$(cat $D/state); rm -f $D/state; '
               '[ "$x" = $(( ((L - E) << 22) | (W << 12) | 8 )) ] && [ "$s1" = "$L 8" ] && [ "$y" = $(( ((L + 1 - E) << 22) | (W << 12) )) ] && [ "$s2" = "$((L + 1)) 0" ]'),
      chk('2초 넘게 되돌아가면 번호를 내지 않고 실패하며 상태를 바꾸지 않는다',
          P1 + 'n=$($D/clock); L=$((n + 2600 + r % 3000)); echo "$L 7" > $D/state; out=$($D/genid.sh 2>/dev/null); rc=$?; s=$(cat $D/state); rm -f $D/state; '
               '[ $rc -ne 0 ] && [ -z "$out" ] && [ "$s" = "$L 7" ]'),
      chk('시계가 정상이면 지금처럼 그 ms·일꾼 번호·순번 0 으로 낸다',
          P1 + 'a=$($D/clock); x=$($D/genid.sh); c=$($D/clock); t=$(( (x >> 22) + E )); s=$(cat $D/state); rm -f $D/state; '
               '[ "$t" -ge "$a" ] && [ "$t" -le "$c" ] && [ $(( (x >> 12) & 1023 )) = "$W" ] && [ $(( x & 4095 )) = 0 ] && [ "$s" = "$t 0" ]')])

# ---------------------------------------------------------------- 2 함께 고친 장바구니
D2 = '/srv/lab/v1'
SORTK = 'n=0; for (k in m) key[++n] = k; for (i = 2; i <= n; i++) { x = key[i]; j = i - 1; while (j > 0 && key[j] > x) { key[j + 1] = key[j]; j-- } key[j + 1] = x }'
VVINC2 = ("#!/bin/sh\n# 사용: vv_inc 벡터 이름 -> 벡터에서 그 이름의 수를 1 올린 벡터. 벡터는 \"이름:수\" 를 이름순으로 쉼표로 이은 것(없는 이름은 0, 빈 벡터는 -)\n"
          "echo \"$1\" | awk -F, -v me=\"$2\" '{ for (i = 1; i <= NF; i++) if ($i != \"-\" && $i != \"\") { split($i, p, \":\"); m[p[1]] = p[2] + 0 } m[me]++\n"
          "  " + SORTK + "\n  s = \"\"; for (i = 1; i <= n; i++) s = s (i > 1 ? \",\" : \"\") key[i] \":\" m[key[i]]; print s }'\n")
GET2 = ("#!/bin/sh\n# 사용: get.sh 키 -> 첫 줄 \"ctx 문맥\"(남아 있는 모든 버전 벡터의 이름별 최댓값), 다음 줄부터 값(형제가 여럿이면 여러 줄, 값 순서)\n"
        f"f={D2}/data/$1\n"
        "if [ ! -s \"$f\" ]; then echo \"ctx -\"; exit 0; fi\n"
        "cut -f1 \"$f\" | awk -F, '{ for (i = 1; i <= NF; i++) { split($i, p, \":\"); if (p[2] + 0 > m[p[1]] + 0) m[p[1]] = p[2] + 0 } }\n"
        "  END { " + SORTK + "\n  s = \"\"; for (i = 1; i <= n; i++) s = s (i > 1 ? \",\" : \"\") key[i] \":\" m[key[i]]; print \"ctx \" s }'\n"
        "cut -f2 \"$f\" | LC_ALL=C sort\n")
PUT2 = f'''#!/bin/sh
# 사용: put.sh 키 클라이언트 문맥 값
#   문맥: 이 클라이언트가 쓰기 전에 get.sh 로 받은 ctx (처음 쓰면 -)
#   data/키 파일의 한 줄 = "벡터<탭>값". 형제(동시에 쓰인 버전)가 여럿이면 여러 줄.
D={D2}
k=$1; me=$2; ctx=$3; val=$4
new=$($D/vv_inc "$ctx" "$me")
mkdir -p $D/data
# 나중에 들어온 쓰기가 이긴다
printf '%s\\t%s\\n' "$new" "$val" > $D/data/$k
'''
S2 = up('v1', [('vv_inc', VVINC2), ('get.sh', GET2), ('put.sh', PUT2)],
        f"mkdir -p {D2}/data; printf 'jun:1\\tmilk\\n' > {D2}/data/cart:7; md5sum {D2}/get.sh {D2}/vv_inc > /var/tmp/.lab_v1_md5")
P2 = f'D={D2}; ' + RND + 'A=a$r; B=b$r; C=c$r; '
G2 = '"$($D/get.sh $k)"'
SOL2 = f'''cd {D2}; ./get.sh cart:7
./put.sh cart:7 mina 'jun:1' egg; ./put.sh cart:7 jun 'jun:1' bread; ./get.sh cart:7    # 지금은 egg 가 사라진다
cat > {D2}/put.sh <<'EOF'
#!/bin/sh
# 사용: put.sh 키 클라이언트 문맥 값
#   문맥: 이 클라이언트가 쓰기 전에 get.sh 로 받은 ctx (처음 쓰면 -)
#   data/키 파일의 한 줄 = "벡터<탭>값". 형제(동시에 쓰인 버전)가 여럿이면 여러 줄.
D={D2}
k=$1; me=$2; ctx=$3; val=$4
new=$($D/vv_inc "$ctx" "$me")
mkdir -p $D/data
f=$D/data/$k; touch $f
# 새 벡터 이하(모든 이름에서 수가 작거나 같음)인 버전은 이 쓰기가 보고 덮어쓴 것이라 지우고, 나머지는 형제로 남긴다
awk -F'\\t' -v new="$new" 'BEGIN {{ n = split(new, a, ","); for (i = 1; i <= n; i++) {{ split(a[i], p, ":"); nv[p[1]] = p[2] + 0 }} }}
  {{ le = 1; m = split($1, a, ","); for (i = 1; i <= m; i++) {{ split(a[i], p, ":"); if (p[2] + 0 > nv[p[1]] + 0) le = 0 }} if (!le) print }}' $f > $f.tmp
printf '%s\\t%s\\n' "$new" "$val" >> $f.tmp
mv $f.tmp $f
EOF
printf 'jun:1\\tmilk\\n' > data/cart:7
./put.sh cart:7 mina 'jun:1' egg; ./put.sh cart:7 jun 'jun:1' bread; ./get.sh cart:7    # 둘 다 남는다
./put.sh cart:7 mina "$(./get.sh cart:7 | head -1 | cut -d' ' -f2)" bread+egg; ./get.sh cart:7

# 두 쓰기의 벡터가 서로 어느 한 칸씩 크면(jun:2 와 jun:1,mina:1) 어느 쪽도 다른 쪽을 보지 못하고 쓴 것이라 "동시" 다. 저장소가 하나를 고르면 그 변경이 조용히 사라진다
# 형제로 남기면 다음에 읽는 클라이언트가 둘을 합쳐(장바구니라면 합집합) 문맥과 함께 다시 쓰고, 그 쓰기가 형제를 모두 덮는다
# 수는 숫자로 비교한다. 문자열로 비교하면 "10" 이 "9" 보다 작아 보여 못 본 쓰기를 지운다'''
b.nt('휴대폰과 PC 에서 함께 고친 장바구니에서 물건 하나가 사라진다',
     f'장바구니 저장소 `{D2}` 는 값마다 **버전 벡터**(`이름:수` 를 이름순으로 쉼표로 이은 것, 예: `jun:2,mina:1`)를 붙여 둡니다. '
     '클라이언트는 `get.sh` 로 읽은 `ctx`(문맥)를 들고 있다가 쓸 때 함께 보냅니다. 그런데 mina 의 휴대폰과 jun 의 PC 가 같은 장바구니를 읽고 거의 동시에 물건을 넣으면, '
     '나중에 들어온 쓰기만 남고 다른 쪽 물건이 사라집니다.\n\n'
     f'- 지금 상태 확인: `cd {D2}; ./get.sh cart:7; ./put.sh cart:7 mina jun:1 egg; ./put.sh cart:7 jun jun:1 bread; ./get.sh cart:7` (egg 가 없습니다)\n\n'
     '`put.sh` 를 고쳐 다음 규칙으로 저장하게 하세요. 새 버전의 벡터는 지금처럼 `vv_inc` 로 만듭니다(문맥에서 쓰는 클라이언트의 수를 1 올림). `get.sh` 와 `vv_inc` 는 바꾸지 않습니다.\n\n'
     '- 저장된 버전 중 벡터가 새 벡터 **이하**인 것(모든 이름에서 수가 작거나 같음, 없는 이름은 0)은 이 쓰기가 보고 덮어쓴 것이니 지웁니다.\n'
     '- 나머지(어느 한 이름이라도 수가 더 큰 것)는 이 쓰기가 보지 못한 **동시 쓰기**이니 형제로 남깁니다.\n'
     '- 새 버전을 더합니다. 파일 한 줄의 형식은 `벡터<탭>값` 그대로입니다. 수는 두 자리 이상일 수도 있습니다.\n\n'
     '채점은 처음 보는 클라이언트 이름과 키로 동시 쓰기, 일부만 본 쓰기, 합친 쓰기를 해 보고 `get.sh` 결과를 봅니다.',
     '벡터 A 가 B 이하인지는 A 의 칸마다 `A의 수 <= B의 같은 이름 수(없으면 0)` 인지 보면 됩니다. awk 에서 새 벡터를 `split` 으로 배열에 넣어 두고, '
     '파일의 줄마다 첫 칸을 같은 방법으로 쪼개 비교해, 이하가 아닌 줄만 임시 파일에 옮긴 뒤 새 줄을 덧붙이고 `mv` 하세요. 비교할 때 `+ 0` 을 붙여야 숫자로 비교합니다.',
     SOL2, S2,
     [chk('문맥 없이 동시에 쓴 두 값이 형제로 남고, 둘을 본 쓰기가 둘 다 덮는다',
          P2 + 'k=t$r; $D/put.sh $k $A - p$r && $D/put.sh $k $B - q$r && o1=' + G2 + ' && '
               '$D/put.sh $k $A "$A:1,$B:1" w$r && o2=' + G2 + ' && rm -f $D/data/$k && '
               '[ "$o1" = "$(printf "ctx $A:1,$B:1\\np$r\\nq$r")" ] && [ "$o2" = "$(printf "ctx $A:2,$B:1\\nw$r")" ]'),
      chk('본 버전만 덮어쓰고 보지 못한 동시 쓰기는 남긴다',
          P2 + 'k=u$r; $D/put.sh $k $A - p$r && $D/put.sh $k $B "$A:1" q$r && $D/put.sh $k $C "$A:1" s$r && o1=' + G2 + ' && '
               '$D/put.sh $k $A "$A:1,$B:1" t$r && o2=' + G2 + ' && rm -f $D/data/$k && '
               '[ "$o1" = "$(printf "ctx $A:1,$B:1,$C:1\\nq$r\\ns$r")" ] && [ "$o2" = "$(printf "ctx $A:2,$B:1,$C:1\\ns$r\\nt$r")" ]'),
      chk('두 자리 수도 숫자로 비교한다',
          P2 + 'k=v$r; mkdir -p $D/data; printf "$A:10,$B:3\\told$r\\n" > $D/data/$k; $D/put.sh $k $B "$A:9,$B:3" new$r && o1=' + G2 + ' && '
               '$D/put.sh $k $C "$A:10,$B:4" all$r && o2=' + G2 + ' && rm -f $D/data/$k && '
               '[ "$o1" = "$(printf "ctx $A:10,$B:4\\nnew$r\\nold$r" | { read h; echo "$h"; LC_ALL=C sort; })" ] && [ "$o2" = "$(printf "ctx $A:10,$B:4,$C:1\\nall$r")" ]'),
      chk('get.sh 와 vv_inc 는 그대로다', 'md5sum -c --quiet /var/tmp/.lab_v1_md5 >/dev/null 2>&1')])

# ---------------------------------------------------------------- 3 지연을 빼고 재는 시계 차이
D3 = '/srv/lab/n1'
TIMED3 = r'''#!/usr/bin/perl
# 시각 서버 흉내. 사용: timed.pl 포트 시계차이ms 지연목록
# 한 줄(t1)을 받으면 "t1 t2 t3" 를 돌려준다. t2 = 받은 시각, t3 = 보내는 시각(이 서버 시계).
# 오가는 망을 흉내 내려고 받기 전·보낸 뒤에 기다린다(기본 40ms, 요청마다 한쪽에 더 기다리는 값을 지연목록에서 차례로 쓴다).
use strict; use IO::Socket::INET; use Time::HiRes qw(time sleep);
my ($port, $off, $ex) = @ARGV; my @ex = split /,/, $ex; my $n = 0;
my $s = IO::Socket::INET->new(LocalAddr => '127.0.0.1', LocalPort => $port, Listen => 16, ReuseAddr => 1) or die "listen: $!";
while (my $c = $s->accept) {
  my $l = <$c>; unless (defined $l) { close $c; next }
  $l =~ s/[\r\n]+$//; my $e = $ex[$n % @ex]; $n++;
  my ($f, $b) = $e >= 0 ? ($e, 0) : (0, -$e);
  sleep((40 + $f) / 1000); my $t2 = int(time * 1000) + $off;
  sleep(0.005);            my $t3 = int(time * 1000) + $off;
  sleep((40 + $b) / 1000);
  print $c "$l $t2 $t3\n"; close $c;
}
'''
SKEW3 = '''#!/bin/sh
# 사용: skew.sh 주소:포트 -> "offset=밀리초 delay=밀리초" 한 줄 (offset: 그 서버 시계 - 내 시계)
h=${1%:*}; p=${1#*:}
t1=$(date +%s%3N)
set -- $(echo "$t1" | nc -w 3 "$h" "$p")
t4=$(date +%s%3N)
echo "offset=$(( $2 - t1 )) delay=$(( t4 - t1 ))"
'''
EXL = '0,80,140,-60,200,120'
SHUF = ('ex=$(echo ' + EXL + ' | tr , "\\n" | shuf | paste -sd, -); ')
START3 = (f'nohup perl {D3}/timed.pl $port $off $ex >/dev/null 2>&1 & '
          'i=0; while ! nc -z 127.0.0.1 $port 2>/dev/null && [ $i -lt 50 ]; do sleep 0.1; i=$((i+1)); done; ')
S3 = up('n1', [('timed.pl', TIMED3), ('skew.sh', SKEW3)],
        f"pkill -f '^perl {D3}/timed.pl' 2>/dev/null; sleep 0.2; rm -f /tmp/drift.txt /var/tmp/.lab_n1_*; " + RND +
        # 세 서버: 작은 차이, 큰 차이, 한도 안이지만 지연을 빼지 않으면 한도를 넘어 보이는 차이
        'set -- $(printf "db1\\ndb2\\ncache\\n" | shuf); '
        'o1=$(( (r % 31 + 10) * (r % 2 * 2 - 1) )); o2=$(( (r / 7 % 751 + 150) * (r / 3 % 2 * 2 - 1) )); o3=$(( r / 11 % 21 + 65 )); '
        'port=7101; for nm in "$1:$o1" "$2:$o2" "$3:$o3"; do '
        'name=${nm%:*}; off=${nm#*:}; ' + SHUF + START3 +
        f'echo "$name 127.0.0.1:$port" >> {D3}/servers; echo $off > /var/tmp/.lab_n1_$name; port=$((port + 1)); done; '
        f'sort -o {D3}/servers {D3}/servers; for f in /var/tmp/.lab_n1_*; do o=$(cat $f); [ ${{o#-}} -gt 100 ] && echo ${{f#/var/tmp/.lab_n1_}}; done | sort > /var/tmp/.lab_n1drift')
CMP3 = 'ok() { o=$(echo "$1" | sed -n "s/^offset=\\(-\\{0,1\\}[0-9]*\\) delay=\\([0-9]*\\)$/\\1/p"); [ -n "$o" ] && d=$((o - $2)) && [ ${d#-} -le 20 ]; }; '
SOL3 = f'''cat {D3}/servers; for a in $(cut -d' ' -f2 {D3}/servers); do {D3}/skew.sh $a; done    # 한 번 잴 때마다 값이 크게 흔들린다
cat > {D3}/skew.sh <<'EOF'
#!/bin/sh
# 사용: skew.sh 주소:포트 -> "offset=밀리초 delay=밀리초" 한 줄 (offset: 그 서버 시계 - 내 시계)
h=${{1%:*}}; p=${{1#*:}}; best=
for i in 1 2 3 4 5 6 7 8; do
  t1=$(date +%s%3N)
  set -- $(echo "$t1" | nc -w 3 "$h" "$p")
  t4=$(date +%s%3N)
  [ $# -eq 3 ] || continue
  d=$(( (t4 - t1) - ($3 - $2) ))
  o=$(( (($2 - t1) + ($3 - t4)) / 2 ))
  if [ -z "$best" ] || [ $d -lt $best ]; then best=$d; off=$o; fi
done
[ -n "$best" ] || exit 1
echo "offset=$off delay=$best"
EOF
while read name addr; do
  o=$({D3}/skew.sh $addr | sed 's/^offset=\\(-*[0-9]*\\) .*/\\1/'); echo "$name $o"
  [ ${{o#-}} -gt 100 ] && echo $name >> /tmp/drift.new
done < {D3}/servers
sort /tmp/drift.new > /tmp/drift.txt 2>/dev/null; rm -f /tmp/drift.new; touch /tmp/drift.txt; cat /tmp/drift.txt

# t2 - t1 에는 시계 차이와 가는 길의 지연이 섞여 있다. 가는 길(t2 - t1)과 오는 길(t4 - t3)을 평균하면 지연이 오가는 길에 같을 때 지연이 지워진다
# 지연이 길수록 한쪽으로 치우쳐 있을 가능성이 커서, NTP 처럼 여러 번 재고 왕복 지연(delay)이 가장 짧은 표본의 offset 을 쓴다
# 오가는 길이 다르면 offset 의 오차는 그 차이의 절반까지 생긴다. 짧은 표본을 고르는 것은 그 오차의 상한(delay/2)을 줄이는 일이다'''
b.nt('지연을 빼지 않고 잰 시계 차이가 엉뚱하다',
     f'서버 시계가 얼마나 어긋났는지 보는 도구 `{D3}/skew.sh 주소:포트` 가 잴 때마다 다른 값을 내고, 멀쩡한 서버를 "어긋남" 으로 잡습니다. '
     f'`{D3}/servers` 의 세 서버는 시각을 묻는 한 줄(`t1`)을 받으면 `t1 t2 t3`(받은 시각, 보낸 시각, 그 서버 시계의 ms)를 돌려줍니다. 서버와 오가는 망은 느리고, 요청마다 한쪽 길만 더 느려지기도 합니다.\n\n'
     f'- 지금 상태 확인: `for i in 1 2 3; do {D3}/skew.sh $(sed -n 1p {D3}/servers | cut -d" " -f2); done`\n\n'
     '할 일:\n\n'
     '1. `skew.sh` 를 고쳐 NTP 처럼 재게 하세요. 한 번 잴 때 받는 쪽 시각 `t1`(보내기 직전)·`t4`(받은 직후)와 서버의 `t2`·`t3` 로 '
     '`offset = ((t2 - t1) + (t3 - t4)) / 2`, `delay = (t4 - t1) - (t3 - t2)` 를 구합니다. **8번** 재서 `delay` 가 가장 작은 표본의 값을 '
     '`offset=밀리초 delay=밀리초` 한 줄로 냅니다(형식은 지금과 같음, 정수).\n'
     f'2. 고친 도구로 `{D3}/servers` 의 세 서버를 재서, 시계 차이의 크기가 **100ms 를 넘는** 서버 이름만 `/tmp/drift.txt` 에 한 줄에 하나씩, 이름순으로 쓰세요(없으면 빈 파일).\n\n'
     '채점은 세 서버와, 채점이 새로 띄운 처음 보는 서버를 고친 도구로 재서 실제 시계 차이와 20ms 안으로 맞는지 봅니다.',
     '`t2 - t1` 은 "시계 차이 + 가는 길 지연" 이고, `t3 - t4` 는 "시계 차이 - 오는 길 지연" 입니다. 둘을 더해 반으로 나누면 오가는 길이 같을 때 지연이 지워집니다. '
     '`delay` 는 왕복 시간에서 서버가 붙잡고 있던 시간을 뺀 망 지연입니다. 한쪽 길만 느렸던 표본은 delay 가 커지니, 가장 작은 표본이 가장 믿을 만합니다. '
     '`date +%s%3N` 이 ms 시각이고, `set -- $(echo "$t1" | nc -w 3 주소 포트)` 로 받은 세 값을 `$1 $2 $3` 에 넣을 수 있습니다(주소·포트는 그 전에 다른 변수로 옮겨 두세요).',
     SOL3, S3,
     [chk('세 서버의 시계 차이를 20ms 안으로 잰다',
          CMP3 + f'[ "$(wc -l < {D3}/servers)" = 3 ] || exit 1; while read name addr; do ok "$({D3}/skew.sh $addr </dev/null)" "$(cat /var/tmp/.lab_n1_$name)" || exit 1; done < {D3}/servers'),
      chk('처음 보는 서버도 맞게 재고, delay 는 가장 짧은 표본의 값이다',
          CMP3 + RND + 'port=$((7150 + r % 40)); off=$(( (r / 5 % 701 + 100) * (r / 3 % 2 * 2 - 1) )); ' + SHUF + START3 +
          f'out=$({D3}/skew.sh 127.0.0.1:$port </dev/null); pkill -f "^perl {D3}/timed.pl $port " 2>/dev/null; '
          'dl=$(echo "$out" | sed -n "s/.* delay=\\([0-9]*\\)$/\\1/p"); ok "$out" $off && [ -n "$dl" ] && [ "$dl" -ge 75 ] && [ "$dl" -le 130 ]'),
      chk('/tmp/drift.txt 에 100ms 를 넘는 서버만 있다', '[ -f /tmp/drift.txt ] && [ "$(cat /tmp/drift.txt)" = "$(cat /var/tmp/.lab_n1drift)" ]')])

# ---------------------------------------------------------------- 4 오차 한도만큼 기다리는 커밋
D4 = '/srv/lab/w1'
CLOCK4 = (f"#!/bin/sh\n# 사용: clock.sh 서버 -> 그 서버의 벽시계(밀리초). 서버마다 offset.서버 만큼 어긋나 있다.\n"
          f"echo $(( $(date +%s%3N) + $(cat {D4}/offset.$1) ))\n")
COMMIT4 = f'''#!/bin/sh
# 사용: commit.sh 서버(a|b) 키 값 -> 커밋 시각(ms) 한 줄. 이 줄이 나오면 클라이언트는 "저장이 끝났다" 고 본다.
D={D4}
ts=$($D/clock.sh $1)
mariadb w1 -e "INSERT INTO log (k, v, ts, srv) VALUES ('$2', '$3', $ts, '$1')" || exit 1
echo $ts
'''
READ4 = (f"#!/bin/sh\n# 사용: read.sh 키 -> 커밋 시각이 가장 늦은 값\n"
         "mariadb -N w1 -e \"SELECT v FROM log WHERE k = '$1' ORDER BY ts DESC, id DESC LIMIT 1\"\n")
S4 = up('w1', [('clock.sh', CLOCK4), ('commit.sh', COMMIT4), ('read.sh', READ4)],
        DBUP + "; mariadb -e 'DROP DATABASE IF EXISTS w1; CREATE DATABASE w1; "
        "CREATE TABLE w1.log (id BIGINT AUTO_INCREMENT PRIMARY KEY, k VARCHAR(40) NOT NULL, v VARCHAR(40) NOT NULL, ts BIGINT NOT NULL, srv CHAR(1) NOT NULL, KEY (k, ts)) ENGINE=InnoDB'; "
        + RND + f"e=$(( r % 101 + 200 )); echo $e > {D4}/eps; echo $((e - r % 20)) > {D4}/offset.a; echo $((r % 20 - e)) > {D4}/offset.b; "
        f"md5sum {D4}/clock.sh {D4}/read.sh > /var/tmp/.lab_w1_md5")
P4 = (f'D={D4}; ' + RND + 'e=$(( r % 151 + 150 )); echo $e > $D/eps; o=$((e - r / 3 % 10)); '
      'if [ $((r % 2)) = 0 ]; then F=a; S=b; else F=b; S=a; fi; echo $o > $D/offset.$F; echo $((0 - o)) > $D/offset.$S; ')
SOL4 = f'''cd {D4}; cat eps offset.a offset.b; ./commit.sh a cart:9 apple; ./commit.sh b cart:9 pear; ./read.sh cart:9    # 나중에 쓴 pear 가 아니라 apple
cat > {D4}/commit.sh <<'EOF'
#!/bin/sh
# 사용: commit.sh 서버(a|b) 키 값 -> 커밋 시각(ms) 한 줄. 이 줄이 나오면 클라이언트는 "저장이 끝났다" 고 본다.
D={D4}
ts=$($D/clock.sh $1)
mariadb w1 -e "INSERT INTO log (k, v, ts, srv) VALUES ('$2', '$3', $ts, '$1')" || exit 1
e=$(cat $D/eps)
# 커밋 대기: 이 서버 시계로 ts + 2 x 오차 한도가 지날 때까지 답하지 않는다
while [ "$($D/clock.sh $1)" -le $((ts + 2 * e)) ]; do sleep 0.01; done
echo $ts
EOF
./commit.sh a cart:9 apple; ./commit.sh b cart:9 pear; ./read.sh cart:9

# 두 서버 시계는 참 시각에서 각각 eps 안으로 어긋나 있어, 서로는 최대 2 x eps 까지 다를 수 있다
# 커밋 시각 ts 를 찍고 자기 시계로 ts + 2 x eps 가 지난 뒤에 답하면, 답을 받은 순간 참 시각은 이미 ts + eps 를 넘었다
# 그 뒤에 어느 서버에서 시작한 쓰기든 그 서버 시계는 참 시각 - eps 이상이라 ts 보다 큰 시각을 받는다(Spanner 의 commit wait)
# 대가는 모든 쓰기의 지연이 2 x eps 늘어나는 것이라, 오차 한도가 작은(수 ms) 시계를 갖춘 곳에서나 쓸 만하다'''
b.nt('빠른 서버에 저장하고 느린 서버에 고쳤더니 옛 값이 남는다',
     f'키-값 저장소 `{D4}` 는 서버 a·b 가 받은 쓰기를 MariaDB 의 `w1.log` 에 **커밋 시각(ms)** 과 함께 쌓고, `read.sh` 는 커밋 시각이 가장 늦은 값을 돌려줍니다. '
     '두 서버 시계는 참 시각에서 각각 **오차 한도**(`eps` 파일, ms) 안으로만 어긋난다고 보장됩니다. 그런데 사용자가 a 에 저장하고 "저장됨" 을 본 뒤 b 에서 고쳤는데, 고친 값이 사라졌습니다.\n\n'
     f'- 서버 시계는 `{D4}/clock.sh 서버` 가 흉내 냅니다(`offset.a`, `offset.b` 만큼 어긋남).\n'
     f'- 지금 상태 확인: `cd {D4}; cat eps offset.a offset.b; ./commit.sh a cart:9 apple; ./commit.sh b cart:9 pear; ./read.sh cart:9`\n\n'
     '`commit.sh` 를 고쳐 **커밋 대기** 를 넣으세요. 번호 서버나 다른 공용 카운터는 쓰지 않습니다.\n\n'
     '- 커밋 시각은 지금처럼 **시작할 때 그 서버 시계**로 찍고, 그 값으로 기록하고 출력합니다.\n'
     '- 기록한 뒤, 그 서버 시계가 `커밋 시각 + 2 × eps` 를 **넘을 때까지** 기다렸다가 출력합니다. `eps` 는 부를 때마다 파일에서 읽습니다.\n'
     '- `clock.sh`, `read.sh` 는 그대로 둡니다.\n\n'
     '채점은 오차 한도와 두 서버 시계를 바꿔 가며, 한 서버에서 커밋이 끝난 뒤 다른 서버에 쓴 값이 이기는지와 기다린 시간을 봅니다.',
     '두 서버 시계는 서로 최대 `2 × eps` 까지 다를 수 있습니다. 커밋 시각을 찍은 서버의 시계로 그만큼 지난 뒤 답하면, 답을 받은 뒤 어느 서버에서 시작한 쓰기든 더 늦은 시각을 받습니다. '
     '`sleep` 은 소수(초)를 받습니다. 정해진 시간만 자는 것보다 `clock.sh` 를 다시 읽으며 기다리는 편이 정확합니다.',
     SOL4, S4,
     [chk('한 서버에서 커밋이 끝난 뒤 다른 서버에 쓴 값이 이긴다(두 방향)',
          P4 + f'k=k$r; $D/commit.sh $F $k x$r >/dev/null && $D/commit.sh $S $k y$r >/dev/null && [ "$($D/read.sh $k)" = y$r ] && '
               'k=j$r && $D/commit.sh $S $k x$r >/dev/null && $D/commit.sh $F $k y$r >/dev/null && [ "$($D/read.sh $k)" = y$r ]'),
      chk('커밋 시각은 시작할 때의 서버 시계이고, 2 × eps 가 지난 뒤에 답한다',
          P4 + 'k=m$r; c0=$($D/clock.sh $F); ts=$($D/commit.sh $F $k z$r); c1=$($D/clock.sh $F); '
               '[ -n "$ts" ] && [ "$ts" -ge "$c0" ] && [ "$ts" -le $((c0 + 300)) ] && [ $((c1 - ts)) -gt $((2 * e)) ] && [ $((c1 - ts)) -le $((2 * e + 700)) ] && '
               '[ "$(mariadb -N w1 -e "SELECT ts FROM log WHERE k = \'$k\'")" = "$ts" ]'),
      chk('clock.sh 와 read.sh 는 그대로다', 'md5sum -c --quiet /var/tmp/.lab_w1_md5 >/dev/null 2>&1')])

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import plain
plain(b, {
    1: '''cat /srv/lab/s1/genid.sh; /srv/lab/s1/demo.sh

# 번호에 쓸 시각(t)을 셋으로 나눠 정한다: 시계가 앞으로 갔으면 지금 시각, 2초 넘게 뒤로 갔으면 거절, 그 밖(같거나 조금 뒤)이면 마지막 시각을 그대로 쓰며 순번만 올린다. 순번이 4095 를 넘으면 시각을 1 올린다
```edit /srv/lab/s1/genid.sh
 if [ -s $D/state ]; then read last seq < $D/state; else last=0; seq=0; fi
-if [ "$now" = "$last" ]; then seq=$((seq + 1)); else seq=0; fi
-echo "$now $seq" > $D/state
-echo $(( ((now - EPOCH) << 22) | (W << 12) | seq ))
+if [ "$now" -gt "$last" ]; then
+  t=$now; seq=0
+elif [ $((last - now)) -gt 2000 ]; then
+  echo "clock moved backwards by $((last - now))ms" >&2; exit 1
+else
+  t=$last; seq=$((seq + 1))
+  if [ $seq -gt 4095 ]; then t=$((last + 1)); seq=0; fi
+fi
+echo "$t $seq" > $D/state
+echo $(( ((t - EPOCH) << 22) | (W << 12) | seq ))
```

/srv/lab/s1/demo.sh

# 시간순 번호는 "시각이 앞으로만 간다" 를 믿는다. 시계가 되돌아가면 이미 쓴 시각을 다시 써 같은 번호가 나오거나, 앞 번호보다 작은 번호가 나온다
# 조금 되돌아간 동안은 마지막 시각에 순번만 올려 이어 쓰고(순번이 차면 다음 ms 를 미리 빌려 씀), 너무 크게 되돌아가면 번호를 내지 않고 실패해 사람이 보게 한다
# 상태 파일이 사라지면(재시작) 이 보호도 사라지므로, 실제 발급기는 재시작할 때 마지막 시각을 디스크나 다른 곳에서 다시 읽는다''',
    4: '''cd /srv/lab/w1; cat eps offset.a offset.b; ./commit.sh a cart:9 apple; ./commit.sh b cart:9 pear; ./read.sh cart:9    # 나중에 쓴 pear 가 아니라 apple

# 커밋한 뒤 바로 답하지 말고, 이 서버의 시계가 ts + 2 x 오차 한도를 지날 때까지 기다린다
```edit /srv/lab/w1/commit.sh
 mariadb w1 -e "INSERT INTO log (k, v, ts, srv) VALUES ('$2', '$3', $ts, '$1')" || exit 1
+e=$(cat $D/eps)
+# 커밋 대기: 이 서버 시계로 ts + 2 x 오차 한도가 지날 때까지 답하지 않는다
+while [ "$($D/clock.sh $1)" -le $((ts + 2 * e)) ]; do sleep 0.01; done
 echo $ts
```

cd /srv/lab/w1 && ./commit.sh a cart:9 apple; ./commit.sh b cart:9 pear; ./read.sh cart:9

# 두 서버 시계는 참 시각에서 각각 eps 안으로 어긋나 있어, 서로는 최대 2 x eps 까지 다를 수 있다
# 커밋 시각 ts 를 찍고 자기 시계로 ts + 2 x eps 가 지난 뒤에 답하면, 답을 받은 순간 참 시각은 이미 ts + eps 를 넘었다
# 그 뒤에 어느 서버에서 시작한 쓰기든 그 서버 시계는 참 시각 - eps 이상이라 ts 보다 큰 시각을 받는다(Spanner 의 commit wait)
# 대가는 모든 쓰기의 지연이 2 x eps 늘어나는 것이라, 오차 한도가 작은(수 ms) 시계를 갖춘 곳에서나 쓸 만하다'''
})

# 뼈대에서 핵심 줄만 채우기 (skel_sol.py)
from skel_sol import skel
skel(b, {
    2: dict(file='/srv/lab/v1/put.sh', runs=["cd /srv/lab/v1; printf 'jun:1\\tmilk\\n' > data/cart:7; ./put.sh cart:7 mina 'jun:1' egg; ./put.sh cart:7 jun 'jun:1' bread; ./get.sh cart:7    # egg 와 bread 가 둘 다 남는다", 'cd /srv/lab/v1; ./put.sh cart:7 mina "$(./get.sh cart:7 | head -1 | cut -d\' \' -f2)" bread+egg; ./get.sh cart:7    # 둘을 보고 합친 값 하나'], hint='awk 의 조건문은 `if (조건) 할일` 이고, `print` 만 쓰면 그 줄을 그대로 찍습니다. 글자로 비교하면 10 이 9 보다 작아지니, `p[2] + 0` 처럼 0 을 더해 숫자로 비교합니다.', code=r'''
#!/bin/sh
# 사용: put.sh 키 클라이언트 문맥 값
#   문맥: 이 클라이언트가 쓰기 전에 get.sh 로 받은 ctx (처음 쓰면 -)
#   data/키 파일의 한 줄 = "벡터<탭>값". 형제(동시에 쓰인 버전)가 여럿이면 여러 줄.
D=/srv/lab/v1
k=$1; me=$2; ctx=$3; val=$4
new=$($D/vv_inc "$ctx" "$me")
mkdir -p $D/data
f=$D/data/$k; touch $f

# 저장된 줄 가운데 남길 것만 $f.tmp 로 옮긴다
awk -F'\t' -v new="$new" '
  BEGIN {                              # 새 벡터를 배열에 담는다. jun:2,mina:1 이면 nv["jun"] = 2, nv["mina"] = 1
    n = split(new, a, ",")
    for (i = 1; i <= n; i++) { split(a[i], p, ":"); nv[p[1]] = p[2] + 0 }
  }
  {
    seen = 1                           # 1 이면 "이 줄의 벡터는 새 벡터 이하" = 이 쓰기가 보고 덮어쓴 것
    m = split($1, a, ",")
    for (i = 1; i <= m; i++) {
      split(a[i], p, ":")              # p[1] = 이름, p[2] = 수
      #[ 이 이름의 수가 새 벡터의 수 nv[p[1]] 보다 크면 seen 을 0 으로 바꾼다. 둘 다 + 0 을 붙여 숫자로 비교한다
      #> 한 이름이라도 더 크면 이 쓰기가 보지 못한 동시 쓰기다. 새 벡터에 없는 이름은 + 0 때문에 0 이 된다
      if (p[2] + 0 > nv[p[1]] + 0) seen = 0
      #]
    }
    #[ seen 이 0 인 줄만 그대로 찍어 형제로 남긴다
    if (!seen) print
    #]
  }' $f > $f.tmp
printf '%s\t%s\n' "$new" "$val" >> $f.tmp      # 새 버전을 더한다
mv $f.tmp $f
'''),
    3: dict(file='/srv/lab/n1/skew.sh', runs=['while read name addr; do echo "$name $(/srv/lab/n1/skew.sh $addr)"; done < /srv/lab/n1/servers', ": > /tmp/drift.new; while read name addr; do o=$(/srv/lab/n1/skew.sh $addr | sed 's/^offset=\\(-*[0-9]*\\) .*/\\1/'); [ ${o#-} -gt 100 ] && echo $name >> /tmp/drift.new; done < /srv/lab/n1/servers; sort /tmp/drift.new > /tmp/drift.txt"], show='while read name addr; do echo "$name $(/srv/lab/n1/skew.sh $addr)"; done < /srv/lab/n1/servers\n# 위에서 offset 의 크기(부호 무시)가 100 을 넘는 서버 이름만 이름순으로 적는다. 아래 이름은 예시다. 없으면 빈 파일로 둔다\nprintf \'%s\\n\' db1 > /tmp/drift.txt', buttons=['while read name addr; do echo "$name $(/srv/lab/n1/skew.sh $addr)"; done < /srv/lab/n1/servers'], code=r'''
#!/bin/sh
# 사용: skew.sh 주소:포트 -> "offset=밀리초 delay=밀리초" 한 줄 (offset: 그 서버 시계 - 내 시계)
h=${1%:*}; p=${1#*:}; best=
for i in 1 2 3 4 5 6 7 8; do
  t1=$(date +%s%3N)
  set -- $(echo "$t1" | nc -w 3 "$h" "$p")           # $1 = t1, $2 = t2(서버가 받은 시각), $3 = t3(서버가 보낸 시각)
  t4=$(date +%s%3N)
  [ $# -eq 3 ] || continue
  #[ delay 를 d 에: (t4 - t1) - (t3 - t2)
  #> 왕복 시간에서 서버가 붙잡고 있던 시간을 뺀 것이 망에서 걸린 시간이다
  #| d=$(( t4 - t1 ))
  d=$(( (t4 - t1) - ($3 - $2) ))
  #]
  #[ offset 을 o 에: ((t2 - t1) + (t3 - t4)) / 2
  #> 가는 길의 지연은 더해지고 오는 길의 지연은 빠져서, 둘을 더해 반으로 나누면 지워진다
  #| o=$(( $2 - t1 ))
  o=$(( (($2 - t1) + ($3 - t4)) / 2 ))
  #]
  #[ 첫 표본(best 가 비었음)이거나 d 가 best 보다 작을 때만 best 와 off 를 바꾼다
  #> 한쪽 길만 느렸던 표본은 delay 가 크다. 가장 작은 표본이 가장 믿을 만하다
  #| best=$d; off=$o
  if [ -z "$best" ] || [ $d -lt $best ]; then best=$d; off=$o; fi
  #]
done
[ -n "$best" ] || exit 1
echo "offset=$off delay=$best"
'''),
})

if __name__ == '__main__':
    preview(b)
