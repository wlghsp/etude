import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1365: 시스템 설계 단원 98(목록 나눠 보기와 ID) 쉬운 실습 — 퀴즈 925 바로 뒤에 둔다. 실습 4개(퀴즈 없음).
# 근거: 2026-12-16 Jiho "분야별로 실습 세트들의 빈틈 채우기 작업 하자 아직 공개안한 분야들이 빈틈 작업 한적은 없으니",
#   2026-12-02 규칙 "퀴즈로 배웠으면 실습을 해주는 구조". 925(주문 번호로 드러난 주문 수, 서버 번호 충돌, 추측할 수 없는 시간순 ID, 인기 목록 스냅샷)의 판단을 손으로 한다.
# 겹침 점검(분야 전체 실습 제목 + new_sets·migrations·DB 를 INCR·SET NX·cksum·ZUNIONSTORE·urandom·스냅샷·일꾼·서버 번호·주문 번호·인기 로 grep):
#   926:3(ID = 밀리초·서버 번호·순번 비트 배치)·927:2(동시 호출 잠금)·927:3·1289:1(시계 되돌림) — 그래서 "밀리초+서버 번호+순번" 비트 배치는 다시 만들지 않고,
#     2번은 순번 대신 무작위 80비트를 붙이는 "추측할 수 없는 시간순 ID"(925:4), 3번은 그 서버 번호를 어떻게 겹치지 않게 받느냐(925:3)를 다룬다.
#   1058:3(INCR 로 겹치지 않는 짧은 코드)·1118:3(두 샤드 AUTO_INCREMENT)·1051:1·8(SET NX EX 잠금 하나) — 3번은 1024개 자리 중 빈 자리 하나를 SET NX EX 로 차지하는 것이고,
#     "INCR 을 1024 로 나눈 나머지" 는 1025번째 서버부터 살아 있는 서버와 겹친다는 것을 채점이 잡는다. 임대 갱신(하트비트)은 1253:1 이 다뤄 요구하지 않는다.
#   926:1·2·927:1(커서를 점수·시각:번호로) — 4번은 커서 모양이 아니라 "넘기기 시작한 순간의 순위를 스냅샷으로 떠 두고 그 사본에서 자르기"(925:6)다.
#   1084:5(분 단위 정렬 집합 ZUNIONSTORE 로 합치기) — 같은 명령이지만 거기서는 합산, 여기서는 사본(키 하나)이다.
#   주문 번호 차이로 하루 주문 수를 세는 실습(1번)은 어디에도 없다(925:1 퀴즈의 실습 짝).
# 샌드박스 etude-linux(ubuntu 22.04): sh=dash, redis-server 6.0(COPY 는 6.2 부터라 없음 → ZUNIONSTORE 로 사본), python3·jq 없음, awk 는 mawk, GNU date 의 %3N.
# Redis 6493 하나를 2·3·4번이 함께 쓴다(문제마다 setup 이 다시 띄움). 학습자는 root. 채점은 이름·값을 매번 바꾼다.

def put(path, text):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"

P = 6493
R = f'redis-cli -p {P}'

def start(port):
    return (f"redis-server --port {port} --bind 127.0.0.1 --save '' --appendonly no --dir /tmp --daemonize yes >/dev/null; "
            f"i=0; while ! redis-cli -p {port} ping >/dev/null 2>&1 && [ $i -lt 100 ]; do sleep 0.1; i=$((i+1)); done; ")

def stop(port):
    return f"redis-cli -p {port} shutdown nosave >/dev/null 2>&1; i=0; while redis-cli -p {port} ping >/dev/null 2>&1 && [ $i -lt 50 ]; do sleep 0.1; i=$((i+1)); done; "

def up(t, files, extra='', redis=True):
    D = f'/srv/lab/{t}'
    return ((stop(P) + start(P) if redis else '') + f"umask 022; rm -rf {D}; mkdir -p {D}; "
            + '; '.join(put(f'{D}/{n}', x) for n, x in files)
            + '; chmod +x ' + ' '.join(f'{D}/{n}' for n, x in files if n.endswith('.sh')) + (('; ' + extra) if extra else ''))

RND = 'r=$(od -An -N4 -tu4 /dev/urandom | tr -d " "); '

b = SetBuilder(1365, '목록 나눠 보기와 ID 실습 2: 주문 번호로 세는 남의 주문 수, 추측할 수 없는 시간순 주문 ID, 겹치지 않는 서버 번호, 넘기는 사이 바뀌는 인기 순위',
               '번호가 바깥에 드러날 때 무엇이 새는지, 그리고 그것을 막는 ID 와 목록을 직접 만들어 봅니다. 차례로 늘어나는 주문 번호 두 개로 하루 주문 수를 세어 보고, '
               '시각과 무작위 값을 이어 붙여 추측할 수 없으면서 시간순인 ID 를 만들고, Redis 에서 서버 번호를 겹치지 않게 차지하고, 인기 목록을 스냅샷으로 떠서 넘깁니다.',
               'linux', '시스템 설계', 98, 0, '🆔',
               [{"title": "RFC 9562: UUID Version 7 (시각 48비트 + 무작위)", "url": "https://www.rfc-editor.org/rfc/rfc9562#name-uuid-version-7"},
                {"title": "Redis 명령: SET (NX, EX)", "url": "https://redis.io/docs/latest/commands/set/"},
                {"title": "Redis 명령: ZUNIONSTORE", "url": "https://redis.io/docs/latest/commands/zunionstore/"},
                {"title": "German tank problem (일련번호로 전체 수 짐작하기)", "url": "https://en.wikipedia.org/wiki/German_tank_problem"}], 1365)
b.use_case = '차례로 늘어나는 번호가 바깥에 보일 때 새는 정보를 알고, 추측할 수 없는 시간순 ID·겹치지 않는 서버 번호·스냅샷으로 넘기는 인기 목록을 만들 수 있어요.'

# ---------------------------------------------------------------- 1 주문 번호 차이로 하루 주문 수 세기
D1 = '/srv/lab/e1'
# 경쟁사 흉내: 날마다 아침(09시대)과 저녁(20시대)에 한 번씩 주문하고 받은 주문 번호를 적는다. 아침 주문을 두 번 빠뜨린다.
# 기대값: 아침 주문이 이틀 연달아 있는 날 D 의 주문 수 = (D+1 아침 번호) - (D 아침 번호)
GEN1 = ('gen1() { f=$1; ' + RND + 'd0=$(date -d "2026-11-01 + $((r % 20)) day" +%F); n=$((1000000 + r % 900000)); '
        'm1=$((r / 7 % 4 + 2)); m2=$((m1 + r / 11 % 3 + 2)); : > $f; : > $f.want; i=0; pi=-9; '
        'while [ $i -le 9 ]; do d=$(date -d "$d0 + $i day" +%F); c=$(( 1500 + (r / (i + 3) + i * 577) % 4000 )); '
        'if [ $i != $m1 ] && [ $i != $m2 ]; then echo "$d 09:$((10 + i * 3 % 40)) $n" >> $f; '
        '[ $pi = $((i - 1)) ] && echo "$pd $((n - pn))" >> $f.want; pi=$i; pd=$d; pn=$n; fi; '
        'echo "$d 20:$((10 + i * 7 % 40)) $((n + c * 6 / 10))" >> $f; n=$((n + c)); i=$((i + 1)); done; }; ')
EST1 = ('#!/bin/sh\n# 사용: estimate.sh 주문기록파일 -> 하루마다 "날짜 그날의주문수" 한 줄씩, 날짜 순으로\n'
        '# 주문기록파일 한 줄 = "날짜 시각 받은주문번호" (우리가 날마다 아침·저녁에 한 번씩 주문하고 적어 둔 것)\n'
        '# TODO\n')
S1 = up('e1', [('estimate.sh', EST1)], GEN1 + f'gen1 {D1}/my_orders.txt; rm -f {D1}/my_orders.txt.want', redis=False)
SOL1 = f'''cat {D1}/my_orders.txt
cat > {D1}/estimate.sh <<'EOF'
#!/bin/sh
# 사용: estimate.sh 주문기록파일 -> 하루마다 "날짜 그날의주문수" 한 줄씩, 날짜 순으로
awk '$2 < "12:00" {{print $1, $3}}' "$1" | sort | while read d n; do
  if [ -n "$pd" ] && [ "$(date -d "$pd + 1 day" +%F)" = "$d" ]; then echo "$pd $((n - pn))"; fi
  pd=$d; pn=$n
done
EOF
{D1}/estimate.sh {D1}/my_orders.txt

# 자동 증가 번호는 "그때까지 만든 주문 수" 를 그대로 보여 준다. 하루 간격으로 두 번만 주문해도 그 사이 주문 수가 나온다
# 아침 주문이 빠진 날의 앞날은 두 날짜를 묶어 세게 되니 적지 않는다. 바깥에 보이는 번호는 추측할 수 없는 값으로 따로 두는 것이 925 1번의 답이다'''
b.nt('경쟁사처럼 주문 번호 두 개로 하루 주문 수를 세어 보기',
     '우리 쇼핑몰의 주문 상세 주소는 `/orders/1048213` 처럼 자동 증가 주문 번호를 그대로 씁니다. 경쟁사가 이 번호로 우리 주문 수를 알아냈다는데, 얼마나 쉬운지 직접 해 보려 합니다. '
     f'날마다 아침(12시 전)과 저녁에 한 번씩 우리 쇼핑몰에 주문하고 받은 번호를 `{D1}/my_orders.txt` 에 적어 두었습니다(한 줄 = `날짜 시각 주문번호`, 시각은 `09:13` 처럼 두 자리). 며칠은 아침 주문을 빠뜨렸고, 줄이 날짜 순으로 적혀 있지 않을 수도 있습니다.\n\n'
     f'`{D1}/estimate.sh 파일` 을 완성해, 날짜 D 의 아침 주문과 **바로 다음 날** 아침 주문이 둘 다 있으면 `D 주문수` 한 줄을 날짜 순으로 찍게 하세요. '
     '주문수 = 다음 날 아침 번호 − 그날 아침 번호입니다. 다음 날 아침 주문이 없는 날은 찍지 않습니다(이틀 치가 섞입니다). 저녁 주문은 쓰지 않습니다.\n\n'
     '- 예: `2026-11-03 09:12 1203400` 과 `2026-11-04 09:30 1206511` 이 있으면 `2026-11-03 3111`\n'
     '- 채점은 날짜·번호·빠진 날을 바꾼 새 기록 파일로 스크립트를 돌려 봅니다.',
     '시각이 두 자리라 `awk \'$2 < "12:00"\'` 처럼 문자열로 비교해 아침 줄을 고를 수 있습니다. `sort` 는 줄을 날짜 순으로 맞추고, '
     '`date -d "날짜 + 1 day" +%F` 는 다음 날 날짜를 줍니다.',
     SOL1, S1,
     [chk('새 기록에서 하루 주문 수가 모두 맞다',
          GEN1 + f'gen1 /tmp/.e1a; out=$({D1}/estimate.sh /tmp/.e1a 2>/dev/null); want=$(cat /tmp/.e1a.want); rm -f /tmp/.e1a /tmp/.e1a.want; [ -n "$want" ] && [ "$out" = "$want" ]'),
      chk('아침 주문이 빠진 날을 건너뛰고 이틀 치를 하루로 세지 않는다',
          GEN1 + f'gen1 /tmp/.e1b; out=$({D1}/estimate.sh /tmp/.e1b 2>/dev/null); '
          'w=$(cat /tmp/.e1b.want | wc -l); g=$(echo "$out" | grep -c .); bad=$(echo "$out" | while read d c; do grep -q "^$d $c$" /tmp/.e1b.want || echo x; done); rm -f /tmp/.e1b /tmp/.e1b.want; '
          '[ "$w" = "$g" ] && [ -z "$bad" ]'),
      chk('줄 순서가 섞인 기록도 날짜 순으로 센다',
          GEN1 + f'gen1 /tmp/.e1c; shuf /tmp/.e1c > /tmp/.e1d; out=$({D1}/estimate.sh /tmp/.e1d 2>/dev/null); want=$(cat /tmp/.e1c.want); rm -f /tmp/.e1c /tmp/.e1c.want /tmp/.e1d; [ "$out" = "$want" ]')])

# ---------------------------------------------------------------- 2 추측할 수 없는 시간순 주문 ID
D2 = '/srv/lab/e2'
NEWID2 = ("#!/bin/sh\n# 사용: newid.sh -> 새 주문 ID 한 줄. 주문 상세 주소(/orders/ID)에 그대로 들어간다\n"
          f"{R} incr order:seq\n")
S2 = up('e2', [('newid.sh', NEWID2)])
SOL2 = f'''{D2}/newid.sh; {D2}/newid.sh    # 1, 2, 3 ... 다음 번호를 누구나 짐작한다
cat > {D2}/newid.sh <<'EOF'
#!/bin/sh
# 사용: newid.sh -> 새 주문 ID 한 줄. 앞 12자리 = 밀리초 시각(16진수), 뒤 20자리 = 무작위 80비트
printf '%012x%s\\n' "$(date +%s%3N)" "$(od -An -N10 -tx1 /dev/urandom | tr -d ' \\n')"
EOF
{D2}/newid.sh; sleep 0.01; {D2}/newid.sh

# 앞자리가 시각이라 새 ID 는 늘 인덱스의 오른쪽 끝에 붙고(B-트리에 고르게 흩어지지 않음), 뒤 80비트가 무작위라 남의 ID 를 짐작할 수 없다
# UUID v7 도 같은 생각(48비트 밀리초 + 무작위)이다. 만든 시각은 드러나니, 그것까지 숨겨야 하면 완전 무작위 ID 를 따로 둔다'''
b.nt('주문 ID 를 추측할 수 없게 하면서 시간순은 지키기',
     f'새 주문 서비스의 `{D2}/newid.sh` 는 Redis `INCR` 로 1, 2, 3 ... 을 내서, 주문 상세 주소의 ID 를 하나씩 바꿔 남의 주문을 열어 볼 수 있습니다. '
     '그렇다고 완전 무작위 ID 를 쓰면 새 행이 인덱스 곳곳에 흩어집니다. `newid.sh` 를 고쳐 다음 모양의 ID 한 줄을 내게 하세요.\n\n'
     '- 소문자 16진수 **32자리**: 앞 **12자리** = 지금 밀리초 시각(1970년부터, 앞을 0 으로 채움), 뒤 **20자리** = `/dev/urandom` 에서 읽은 무작위 10바이트(80비트)\n'
     '- 그래서 다른 밀리초에 만든 ID 는 문자열 순서가 만든 순서와 같습니다. 같은 밀리초 안의 순서는 따지지 않습니다.\n\n'
     f'- 지금 상태 확인: `{D2}/newid.sh; {D2}/newid.sh`\n'
     '- 채점은 ID 를 여러 개 만들어 모양, 앞자리 시각, 순서, 뒤 20자리가 서로 다르고 고르게 퍼졌는지 봅니다.',
     '`date +%s%3N` 이 밀리초 시각이고, `printf \'%012x\' 숫자` 가 그 수를 앞을 0 으로 채운 16진수 12자리로 바꿉니다. '
     '`od -An -N10 -tx1 /dev/urandom` 은 무작위 10바이트를 16진수로 찍는데 사이에 공백·줄바꿈이 있으니 `tr -d \' \\n\'` 으로 지우세요.',
     SOL2, S2,
     [chk('32자리 소문자 16진수이고 앞 12자리가 만든 순간의 밀리초다',
          f'a=$(date +%s%3N); x=$({D2}/newid.sh); z=$(date +%s%3N); echo "$x" | grep -Eqx "[0-9a-f]{{32}}" && t=$(printf "%d" 0x$(echo "$x" | cut -c1-12)) && [ $t -ge $a ] && [ $t -le $z ]'),
      chk('다른 밀리초에 만든 ID 는 문자열 순서가 만든 순서와 같다',
          f'rm -f /tmp/.e2o; for i in 1 2 3 4 5 6 7 8; do {D2}/newid.sh >> /tmp/.e2o; sleep 0.01; done; '
          '[ "$(wc -l < /tmp/.e2o)" = 8 ] && [ "$(LC_ALL=C sort -u /tmp/.e2o)" = "$(cat /tmp/.e2o)" ]'),
      chk('뒤 20자리는 서로 다르고 차례로 늘어나는 값이 아니다',
          f'rm -f /tmp/.e2r; for i in $(seq 40); do {D2}/newid.sh | cut -c13-32 >> /tmp/.e2r; done; '
          '[ "$(grep -Ecx "[0-9a-f]{20}" /tmp/.e2r)" = 40 ] && [ "$(sort -u /tmp/.e2r | wc -l)" = 40 ] && [ "$(cut -c1-4 /tmp/.e2r | sort -u | wc -l)" -ge 30 ]')])

# ---------------------------------------------------------------- 3 겹치지 않는 서버 번호
D3 = '/srv/lab/e3'
WORKER3 = ("#!/bin/sh\n# 사용: worker.sh 호스트이름 -> 이 서버가 쓸 서버 번호(0~1023) 한 줄. 시간순 ID 의 서버 번호 자리에 들어간다\n"
           "# 호스트 이름의 체크섬을 1024 로 나눈 나머지\n"
           "echo $(( $(echo \"$1\" | cksum | cut -d' ' -f1) % 1024 ))\n")
S3 = up('e3', [('worker.sh', WORKER3)])
OLD3 = f"seq 0 1023 | sed 's/^/GET worker:/' | {R} | grep -c '^old'"
FILL3 = f"seq 0 1023 | awk '{{print \"SET worker:\" $1 \" old\" $1 \" EX 60\"}}' | {R} >/dev/null; "
SOL3 = f'''{D3}/worker.sh web-13; {D3}/worker.sh web-164    # 둘 다 42
cat > {D3}/worker.sh <<'EOF'
#!/bin/sh
# 사용: worker.sh 호스트이름 -> 이 서버가 쓸 서버 번호(0~1023) 한 줄
R="{R}"
i=0
while [ $i -lt 1024 ]; do
  if [ "$($R set worker:$i "$1" nx ex 60)" = OK ]; then echo $i; exit 0; fi
  i=$((i + 1))
done
echo "빈 서버 번호가 없습니다" >&2
exit 1
EOF
{D3}/worker.sh web-13; {D3}/worker.sh web-164; {R} get worker:0; {R} ttl worker:0

# 해시는 다른 이름도 같은 값이 나올 수 있다. 공용 저장소에서 "없을 때만 쓰기(NX)" 로 차지하면 두 서버가 같은 자리를 가질 수 없다
# INCR 을 1024 로 나누면 1025번째로 뜬 서버가 아직 살아 있는 0번 서버와 겹친다. 빈 자리를 찾아 차지해야 자리가 돌아가며 다시 쓰인다
# EX 60 은 서버가 죽으면 자리가 풀리게 한다. 살아 있는 서버는 만료 전에 EXPIRE 로 늘려야 하고(임대 갱신), 늘리지 못했으면 ID 를 그만 만든다'''
b.nt('자동 증설로 뜬 두 서버가 같은 서버 번호를 받는다',
     f'시간순 ID 의 서버 번호(0~1023)를 `{D3}/worker.sh 호스트이름` 이 호스트 이름의 체크섬으로 정합니다. 그런데 서버가 하루에도 수십 대씩 새로 뜨고 사라지다 보니 다른 이름이 같은 번호를 받아 같은 ID 가 나왔습니다. '
     f'`worker.sh` 를 고쳐 Redis(`{R}`)에서 **아무도 쓰지 않는 번호를 차지**하게 하세요.\n\n'
     '- 번호 N 을 쓰는 서버는 Redis 키 `worker:N` 을 값 = 자기 호스트 이름, 만료 **60초** 로 둡니다. 이미 있는 키(다른 서버가 쓰는 번호)는 건드리지 않습니다.\n'
     '- 차지한 번호 하나를 찍고 종료 코드 0 으로 끝냅니다. 1024개가 모두 쓰이고 있으면 아무것도 찍지 않고(표준 출력) 종료 코드 1 로 끝냅니다.\n'
     '- 여러 서버가 동시에 불러도 같은 번호를 받으면 안 됩니다.\n\n'
     f'- 지금 상태 확인: `{D3}/worker.sh web-13; {D3}/worker.sh web-164` (둘 다 42 입니다)\n'
     '- 채점은 동시에 여러 서버를 띄우고, 번호 몇 개만 비워 둔 채 띄우고, 모두 찬 상태에서 띄워 봅니다.',
     '`SET 키 값 NX EX 60` 은 키가 없을 때만 쓰고 `OK` 를 돌려주며, 이미 있으면 아무것도 바꾸지 않고 빈 값을 돌려줍니다. 확인과 쓰기가 한 명령이라 동시에 불러도 한 서버만 차지합니다. '
     '0 부터 1023 까지 차례로 시도해 처음 `OK` 가 나온 번호를 찍으세요. `INCR` 로 번호를 세어 1024 로 나누는 방법은 1025번째 서버가 아직 살아 있는 서버와 겹칩니다.',
     SOL3, S3,
     [chk('동시에 뜬 서버 여덟 대가 서로 다른 번호를 받고, 키에 자기 이름과 만료가 있다',
          RND + f'{R} flushall >/dev/null; rm -f /tmp/.e3o; for k in 1 2 3 4 5 6 7 8; do {D3}/worker.sh h$r-$k > /tmp/.e3o.$k & done; wait; '
          'cat /tmp/.e3o.? > /tmp/.e3o; rm -f /tmp/.e3o.?; [ "$(grep -Ecx "[0-9]+" /tmp/.e3o)" = 8 ] && [ "$(sort -u /tmp/.e3o | wc -l)" = 8 ] && '
          'for k in 1 2 3 4 5 6 7 8; do n=$(sed -n ${k}p /tmp/.e3o); '
          f'v=$({R} get worker:$n); t=$({R} ttl worker:$n); case "$v" in h$r-[1-8]) ;; *) exit 1;; esac; [ $t -ge 1 ] && [ $t -le 60 ] || exit 1; done; '
          f'[ "$(for n in $(cat /tmp/.e3o); do {R} get worker:$n; done | sort -u | wc -l)" = 8 ]'),
      chk('다른 서버가 쓰는 번호는 건드리지 않고 남은 빈 번호를 받는다',
          RND + f'{R} flushall >/dev/null; ' + FILL3 + f'a=$((r % 200)); b=$(( (a + 1 + r / 200 % 199) % 200 )); {R} del worker:$a worker:$b >/dev/null; '
          f'x=$({D3}/worker.sh n$r-1); y=$({D3}/worker.sh n$r-2); '
          f'[ "$(printf "%s\\n" $x $y | sort -n)" = "$(printf "%s\\n" $a $b | sort -n)" ] && [ "$({R} get worker:$x)" = n$r-1 ] && [ "$({R} get worker:$y)" = n$r-2 ] && '
          '[ "$(' + OLD3 + ')" = 1022 ]'),
      chk('1024개가 모두 쓰이고 있으면 번호를 내지 않고 실패한다',
          RND + f'{R} flushall >/dev/null; ' + FILL3 + f'out=$({D3}/worker.sh z$r 2>/dev/null); rc=$?; '
          '[ $rc -ne 0 ] && [ -z "$out" ] && [ "$(' + OLD3 + ')" = 1024 ]')])

# ---------------------------------------------------------------- 4 인기 목록을 스냅샷으로 넘기기
D4 = '/srv/lab/e4'
POP4 = ("#!/bin/sh\n# 인기 글 목록 API 의 한 쪽. 좋아요 수(Redis 정렬 집합 likes)가 많은 글부터 5개의 글 번호를 한 줄씩 찍고,\n"
        "# 5개를 채웠으면 끝에 \"next 커서\" 를 찍는다. 앱은 받은 커서를 그대로 다음 요청에 넘긴다. 첫 쪽은 커서 없이 부른다. 사용: popular.sh [커서]\n"
        f"R=\"{R}\"\n"
        "c=${1:-0}\n"
        "$R zrevrange likes $c $((c + 4)) | awk -v c=$c '{print; n++} END{if (n == 5) print \"next\", c + 5}'\n")
SEED4 = (f"{R} del likes >/dev/null; k=$(( 1$(date +%N) % 900 + 100 )); "
         f"awk -v k=$k -v s=$(( 1$(date +%N) % 1000 )) 'BEGIN{{for (i = 1; i <= 23; i++) printf \"ZADD likes %d g%d%02d\\n\", (i * 37 + s) % 500 + 10, k, i}}' | {R} >/dev/null; ")
S4 = up('e4', [('popular.sh', POP4)], SEED4)
IDS4 = "grep -v '^next '"
CUR4 = "awk '$1 == \"next\" {print $2}'"
# 쪽 사이에 좋아요가 몰리는 흉내: 아직 안 본 아래쪽 글 둘을 맨 위로, 본 글 하나를 맨 아래로
BUMP4 = f'{R} zincrby likes 1000 $({R} zrevrange likes 20 20) >/dev/null; {R} zincrby likes 900 $({R} zrevrange likes 16 16) >/dev/null; {R} zadd likes 0 $({R} zrevrange likes 2 2) >/dev/null; '
SOL4 = f'''{D4}/popular.sh; {R} zincrby likes 1000 $({R} zrevrange likes 20 20); {D4}/popular.sh 5    # 1쪽에서 본 글이 또 나온다
cat > {D4}/popular.sh <<'EOF'
#!/bin/sh
# 인기 글 목록 API 의 한 쪽. 첫 쪽에서 그 순간의 순위를 snap:번호 로 떠 두고(5분), 다음 쪽은 그 사본에서 자른다. 커서 = 번호:위치
R="{R}"
if [ -z "$1" ]; then
  s=$($R incr snap:seq); c=0
  $R zunionstore snap:$s 1 likes >/dev/null
  $R expire snap:$s 300 >/dev/null
else
  s=${{1%%:*}}; c=${{1#*:}}
  [ "$($R exists snap:$s)" = 1 ] || {{ echo "커서 만료"; exit 2; }}
fi
$R zrevrange snap:$s $c $((c + 4)) | awk -v s=$s -v c=$c '{{print; n++}} END{{if (n == 5) print "next", s ":" c + 5}}'
EOF
c=$({D4}/popular.sh | tail -1 | cut -d' ' -f2); {R} zincrby likes 1000 $({R} zrevrange likes 20 20) >/dev/null; {D4}/popular.sh $c; {R} ttl snap:${{c%%:*}}

# 순위가 계속 바뀌는 목록은 어떤 커서로도 "다음" 이 정해지지 않는다. 넘기기 시작한 순간의 순위를 사본으로 떠 두면 그 안에서는 빠지거나 겹치지 않는다
# 사본은 사용자마다 생기니 만료를 짧게 둔다. 사용자가 많으면 5분마다 한 번 계산한 순위를 모두가 함께 쓰고, 커서에 그 순위의 판 번호를 넣는다'''
b.nt('보는 사이 순위가 바뀌는 인기 글 목록을 스냅샷으로 넘기기',
     f'인기 글 목록 `{D4}/popular.sh` 는 Redis 정렬 집합 `likes`(점수 = 좋아요 수)에서 "앞에서 몇 개 건너뛸지" 를 커서로 씁니다. 좋아요가 계속 바뀌어서, 넘기는 사이 아래 글이 올라오면 본 글이 다음 쪽에 또 나오고, 위 글이 내려가면 어떤 글은 한 번도 안 나옵니다. '
     '`popular.sh` 를 고쳐, 넘기기 시작한 순간의 순위를 **스냅샷**으로 떠 두고 그 사본에서 쪽을 자르게 하세요.\n\n'
     '- 첫 쪽(커서 없음): `likes` 를 새 키 `snap:번호` 로 복사하고 만료를 **300초** 로 겁니다. 번호는 부를 때마다 달라야 합니다(예: `INCR snap:seq`).\n'
     '- 커서는 `번호:위치`(예: `17:5`)이고, 다음 쪽은 그 사본에서 위치부터 5개입니다. 출력 모양(글 번호 줄들, 5개를 채웠으면 끝에 `next 커서`)은 그대로입니다.\n'
     '- 커서의 사본이 이미 사라졌으면(만료) `커서 만료` 한 줄을 찍고 종료 코드 2 로 끝냅니다. `likes` 는 바꾸지 않습니다.\n\n'
     f'- 지금 상태 확인: `{D4}/popular.sh; {R} zincrby likes 1000 $({R} zrevrange likes 20 20); {D4}/popular.sh 5`\n'
     '- 채점은 쪽 사이에 좋아요를 크게 바꾸며 끝까지 넘겨 보고, 새로 넘기기 시작한 사용자와 만료된 커서도 봅니다.',
     'Redis 6.0 에는 `COPY` 가 없습니다. `ZUNIONSTORE 새키 1 원래키` 는 정렬 집합 하나를 점수까지 그대로 새 키에 저장합니다. '
     '셸에서 `${변수%%:*}` 는 첫 `:` 앞부분을, `${변수#*:}` 는 첫 `:` 뒷부분을 줍니다. 키가 있는지는 `EXISTS 키` 로 봅니다.',
     SOL4, S4,
     [chk('쪽 사이에 순위가 크게 바뀌어도 첫 쪽 순간의 순위대로 모든 글이 한 번씩 나온다',
          SEED4 + f'want=$({R} zrevrange likes 0 -1 | tr "\\n" " "); all=""; c=""; n=0; '
          f'while [ $n -lt 8 ]; do if [ -z "$c" ] && [ $n -gt 0 ]; then break; fi; o=$({D4}/popular.sh $c); all="$all$(echo "$o" | {IDS4} | tr "\\n" " ")"; c=$(echo "$o" | {CUR4}); n=$((n+1)); '
          + BUMP4 + 'done; [ "$all" = "$want" ] && [ $n = 5 ]'),
      chk('첫 쪽마다 새 사본을 300초 만료로 만들고, 나중에 시작한 사용자는 바뀐 순위를 본다',
          SEED4 + f'o1=$({D4}/popular.sh); c1=$(echo "$o1" | {CUR4}); s1=${{c1%%:*}}; t=$({R} ttl snap:$s1); old=$({R} zrevrange likes 5 9 | tr "\\n" " "); '
          + BUMP4 + f'now=$({R} zrevrange likes 0 4 | tr "\\n" " "); o2=$({D4}/popular.sh); c2=$(echo "$o2" | {CUR4}); '
          f'[ -n "$c1" ] && [ "$t" -ge 290 ] && [ "$t" -le 300 ] && [ "${{c2%%:*}}" != "$s1" ] && [ "$({R} ttl snap:${{c2%%:*}})" -ge 290 ] && '
          f'[ "$(echo "$o2" | {IDS4} | tr "\\n" " ")" = "$now" ] && [ "$({D4}/popular.sh $c1 | {IDS4} | tr "\\n" " ")" = "$old" ]'),
      chk('사본이 사라진 커서에는 커서 만료로 답하고 목록 원본은 그대로다',
          SEED4 + f'before=$({R} zrange likes 0 -1 withscores | md5sum); c=$({D4}/popular.sh | {CUR4}); {R} del snap:${{c%%:*}} >/dev/null; '
          f'out=$({D4}/popular.sh $c); rc=$?; [ -n "$c" ] && [ $rc = 2 ] && [ "$out" = "커서 만료" ] && [ "$({R} zrange likes 0 -1 withscores | md5sum)" = "$before" ]')])

# ---------------------------------------------------------------- 5·6 퀴즈
b.choice('주문 번호로 센 하루 주문 수가 실제보다 늘 조금 많다',
         '1번 실습처럼 주문 번호 차이로 하루 주문 수를 세어 보니, 같은 날 주문 표의 실제 행 수보다 날마다 2~3% 많았습니다. 주문 번호는 MariaDB InnoDB 표의 AUTO_INCREMENT 이고, 주문을 넣다가 결제 실패로 되돌리는(ROLLBACK) 일이 꽤 있습니다. 가장 그럴듯한 까닭은 무엇일까요?',
         '되돌린 INSERT 가 받아 간 번호는 어떻게 될까요?',
         ['되돌린 주문이 받아 간 번호는 다시 쓰이지 않고 빈 번호로 남는다',
          '날마다 우리가 넣은 아침·저녁 주문 두 건이 함께 세어진다',
          '자동 증가 번호는 여러 서버에 나뉘어 2~3%씩 건너뛰며 매겨진다',
          '아침 주문 시각이 날마다 달라 하루보다 긴 구간을 센 날이 있다'], 0,
         'InnoDB 의 AUTO_INCREMENT 는 INSERT 가 번호를 받는 순간 값을 올리고, 그 트랜잭션이 되돌려져도 값을 돌려놓지 않습니다. 그래서 되돌린 주문만큼 번호에 빈칸이 생기고, 번호 차이는 실제 행 수보다 조금 큽니다. '
         '우리가 넣은 주문은 하루 한두 건이라 수천 건 중 2~3% 가 되지 못합니다. 서버마다 나누는 설정(auto_increment_increment)이 있었다면 차이가 2배·3배로 벌어지지 2~3% 가 되지 않습니다. 아침 시각이 몇십 분 다른 것은 날마다 더하고 빠져 늘 한쪽으로 쏠리지 않습니다. '
         '그래도 짐작은 충분히 정확해서, 바깥에 보이는 번호는 추측할 수 없는 값으로 두어야 합니다.')
b.fill('무작위 80비트 읽기',
       '2번 실습처럼 주문 ID 의 뒤 20자리(16진수)를 무작위 80비트로 채우려 합니다. 빈칸에 들어갈 수를 고르세요.',
       '`-N` 은 읽을 바이트 수이고, 16진수 한 자리는 4비트입니다.',
       "od -An -N{0} -tx1 /dev/urandom | tr -d ' \\n'", ['10', '80', '20', '8'], [0],
       '80비트는 10바이트이고, `-tx1` 은 한 바이트를 16진수 두 자리로 찍으니 20자리가 나옵니다. `-N80` 은 80바이트(160자리), `-N20` 은 20바이트(40자리)를 읽어 ID 가 길어지고, `-N8` 은 64비트(16자리)라 자리가 모자랍니다. '
       '`od -An` 은 앞의 주소 칸을 빼는 옵션이고, 찍힌 값 사이의 빈칸과 줄바꿈은 `tr -d` 로 지웁니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    2: '''/srv/lab/e2/newid.sh; /srv/lab/e2/newid.sh    # 1, 2, 3 ... 다음 번호를 누구나 짐작한다

# 앞 12자리는 밀리초 시각의 16진수, 뒤 20자리는 무작위 값으로 만든다. 앞자리 덕분에 시간순은 지켜진다
```edit /srv/lab/e2/newid.sh
 #!/bin/sh
-# 사용: newid.sh -> 새 주문 ID 한 줄. 주문 상세 주소(/orders/ID)에 그대로 들어간다
-redis-cli -p 6493 incr order:seq
+# 사용: newid.sh -> 새 주문 ID 한 줄. 앞 12자리 = 밀리초 시각(16진수), 뒤 20자리 = 무작위 80비트
+printf '%012x%s\\n' "$(date +%s%3N)" "$(od -An -N10 -tx1 /dev/urandom | tr -d ' \\n')"
```

/srv/lab/e2/newid.sh; sleep 0.01; /srv/lab/e2/newid.sh

# 앞자리가 시각이라 새 ID 는 늘 인덱스의 오른쪽 끝에 붙고(B-트리에 고르게 흩어지지 않음), 뒤 80비트가 무작위라 남의 ID 를 짐작할 수 없다
# UUID v7 도 같은 생각(48비트 밀리초 + 무작위)이다. 만든 시각은 드러나니, 그것까지 숨겨야 하면 완전 무작위 ID 를 따로 둔다''',
    3: '''/srv/lab/e3/worker.sh web-13; /srv/lab/e3/worker.sh web-164    # 둘 다 42

# 이름으로 계산하지 말고, 0번부터 비어 있는 번호를 SET NX 로 잡는다. 60초 만료를 걸어 사라진 서버의 번호는 다시 쓰이게 한다
```edit /srv/lab/e3/worker.sh
 #!/bin/sh
-# 사용: worker.sh 호스트이름 -> 이 서버가 쓸 서버 번호(0~1023) 한 줄. 시간순 ID 의 서버 번호 자리에 들어간다
-# 호스트 이름의 체크섬을 1024 로 나눈 나머지
-echo $(( $(echo "$1" | cksum | cut -d' ' -f1) % 1024 ))
+# 사용: worker.sh 호스트이름 -> 이 서버가 쓸 서버 번호(0~1023) 한 줄
+R="redis-cli -p 6493"
+i=0
+while [ $i -lt 1024 ]; do
+  if [ "$($R set worker:$i "$1" nx ex 60)" = OK ]; then echo $i; exit 0; fi
+  i=$((i + 1))
+done
+echo "빈 서버 번호가 없습니다" >&2
+exit 1
```

/srv/lab/e3/worker.sh web-13; /srv/lab/e3/worker.sh web-164; redis-cli -p 6493 get worker:0; redis-cli -p 6493 ttl worker:0

# 해시는 다른 이름도 같은 값이 나올 수 있다. 공용 저장소에서 "없을 때만 쓰기(NX)" 로 차지하면 두 서버가 같은 자리를 가질 수 없다
# INCR 을 1024 로 나누면 1025번째로 뜬 서버가 아직 살아 있는 0번 서버와 겹친다. 빈 자리를 찾아 차지해야 자리가 돌아가며 다시 쓰인다
# EX 60 은 서버가 죽으면 자리가 풀리게 한다. 살아 있는 서버는 만료 전에 EXPIRE 로 늘려야 하고(임대 갱신), 늘리지 못했으면 ID 를 그만 만든다''',
    4: '''/srv/lab/e4/popular.sh; redis-cli -p 6493 zincrby likes 1000 $(redis-cli -p 6493 zrevrange likes 20 20); /srv/lab/e4/popular.sh 5    # 1쪽에서 본 글이 또 나온다

# 첫 쪽에서 지금 순위를 사본(snap:번호)으로 떠 두고, 다음 쪽부터는 그 사본에서 자른다. 커서에 사본 번호와 위치를 함께 넣는다
```edit /srv/lab/e4/popular.sh
 #!/bin/sh
-# 인기 글 목록 API 의 한 쪽. 좋아요 수(Redis 정렬 집합 likes)가 많은 글부터 5개의 글 번호를 한 줄씩 찍고,
-# 5개를 채웠으면 끝에 "next 커서" 를 찍는다. 앱은 받은 커서를 그대로 다음 요청에 넘긴다. 첫 쪽은 커서 없이 부른다. 사용: popular.sh [커서]
+# 인기 글 목록 API 의 한 쪽. 첫 쪽에서 그 순간의 순위를 snap:번호 로 떠 두고(5분), 다음 쪽은 그 사본에서 자른다. 커서 = 번호:위치
 R="redis-cli -p 6493"
-c=${1:-0}
-$R zrevrange likes $c $((c + 4)) | awk -v c=$c '{print; n++} END{if (n == 5) print "next", c + 5}'
+if [ -z "$1" ]; then
+  s=$($R incr snap:seq); c=0
+  $R zunionstore snap:$s 1 likes >/dev/null
+  $R expire snap:$s 300 >/dev/null
+else
+  s=${1%%:*}; c=${1#*:}
+  [ "$($R exists snap:$s)" = 1 ] || { echo "커서 만료"; exit 2; }
+fi
+$R zrevrange snap:$s $c $((c + 4)) | awk -v s=$s -v c=$c '{print; n++} END{if (n == 5) print "next", s ":" c + 5}'
```

c=$(/srv/lab/e4/popular.sh | tail -1 | cut -d' ' -f2); redis-cli -p 6493 zincrby likes 1000 $(redis-cli -p 6493 zrevrange likes 20 20) >/dev/null; /srv/lab/e4/popular.sh $c; redis-cli -p 6493 ttl snap:${c%%:*}

# 순위가 계속 바뀌는 목록은 어떤 커서로도 "다음" 이 정해지지 않는다. 넘기기 시작한 순간의 순위를 사본으로 떠 두면 그 안에서는 빠지거나 겹치지 않는다
# 사본은 사용자마다 생기니 만료를 짧게 둔다. 사용자가 많으면 5분마다 한 번 계산한 순위를 모두가 함께 쓰고, 커서에 그 순위의 판 번호를 넣는다'''
})

# 뼈대에서 핵심 줄만 채우기 (skel_sol.py)
from skel_sol import skel
skel(b, {
    1: dict(file='/srv/lab/e1/estimate.sh', runs=['/srv/lab/e1/estimate.sh /srv/lab/e1/my_orders.txt'], code=r'''
#!/bin/sh
# 사용: estimate.sh 주문기록파일 -> 하루마다 "날짜 그날의주문수" 한 줄씩, 날짜 순으로
# 주문기록파일 한 줄 = "날짜 시각 받은주문번호" (우리가 날마다 아침·저녁에 한 번씩 주문하고 적어 둔 것)
mornings() {
  #[ 시각(둘째 칸)이 "12:00" 보다 앞인 줄만 골라 "날짜 주문번호" 를 찍는다(awk)
  #> 시각이 두 자리라 글자끼리 비교해도 순서가 맞다
  #| cut -d' ' -f1,3 "$1"
  awk '$2 < "12:00" {print $1, $3}' "$1"
  #]
}
# pd, pn = 바로 앞 줄(앞선 아침)의 날짜와 번호
mornings "$1" | sort | while read d n; do
  #[ pd 가 있고 pd 의 다음 날이 d 와 같으면 "pd 주문수" 를 찍는다. 주문수는 n - pn
  #> 하루라도 비면 이틀 치가 섞이니, 다음 날일 때만 찍는다
  if [ -n "$pd" ] && [ "$(date -d "$pd + 1 day" +%F)" = "$d" ]; then echo "$pd $((n - pn))"; fi
  #]
  pd=$d; pn=$n
done
'''),
})

if __name__ == '__main__':
    preview(b)
