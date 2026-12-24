import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1371: 시스템 설계 단원 95(파생 데이터) 쉬운 실습 — 퀴즈 912 바로 뒤(914 앞)에 둔다. 실습 4개 + 객관식 1 + 빈칸 1(emit 은 형식 3종 이상).
# 근거: 2026-12-16 Jiho "분야별로 실습 세트들의 빈틈 채우기 작업 하자 아직 공개안한 분야들이 빈틈 작업 한적은 없으니",
#   규칙(2026-12-02) "퀴즈로 배웠으면 실습을 해주는 구조". 912 의 주제 가운데 단원 안 실습(914·1081·915)이 다루지 않은 것:
#   1 순서가 뒤바뀌어 늦게 온 옛 변경을 버전으로 버리기(912:1 해설 "변경마다 번호를 붙여 옛 번호를 버리는 방법", 912:2 엇갈린 쓰기)
#   2 지운 뒤 늦게 온 옛 수정이 되살리지 않게 지운 버전을 남기기(1 의 이어짐)
#   3 따라가기 지연을 재고, 살아 있지만 멈춘 작업자를 지연으로 잡기(912:7)
#   4 비어 있는 파생 저장소를 처음 채울 때 위치를 먼저 적고 스냅샷을 뜨기(912:8)
#   912:1 의 "상품 번호로 작업자 정하기" 는 1076:1(같은 주문의 이벤트는 같은 파티션에), 912:4 는 915:1, 912:6 은 915:3, 912:3·5 는 판단 문제라 다루지 않는다.
# 겹침 점검(2026-12-16): 분야(시스템 설계) 전체 실습 문제 제목·설명과 new_sets·migrations 를 버전/version, 순서가 뒤, 늦게 도착, tombstone/묘비, 지연/lag,
#   뒤처, 하트비트, 스냅샷, 위치를 먼저 로 grep.
#   - 914:1(삭제 변경 반영)·914:2(다시 받아도 같은 값)·915:2(이벤트 ID 로 한 번만 세기): 순서가 바뀐 옛 변경을 버전으로 버리는 것은 없다.
#   - 930:2(서버 시계 대신 INCR 순서 값, 비교 규칙 lww.lua 는 주어짐): 쓰는 쪽의 순서 값 만들기다. 여기는 따라가는 쪽이 비교를 직접 넣는다.
#   - 1081:5(소프트 삭제 전파)·1204(Kafka tombstone): 원본의 삭제를 알리는 법이다. 여기 2번은 파생 쪽이 지운 버전을 기억해 늦은 수정을 막는 것이다.
#   - 1363(복제본 뒤처짐 객관식)·835:2(밀린 복제본 피하기): 따라가기 작업자의 지연 재기와 건강 검사는 없다.
#   - 914:4·5(다시 만드는 동안의 변경, 객관식·빈칸)·1365:4(목록 스냅샷): 빈 저장소를 처음 채우는 순서를 손으로 하는 것은 없다.
# 지연 정의: 912:7 해설은 "마지막 반영한 변경의 커밋 시각과 지금의 차이, 끝까지 따라잡았으면 0" 이다. 여기서는 조용한 시간 뒤 첫 변경에서 부풀지 않게
#   "아직 반영하지 않은 가장 오래된 변경이 커밋된 뒤 지난 초" 로 재고, 설명에 그 이유를 적었다.
# 샌드박스 linux(etude-linux: redis-server 6.0, dash, mawk, python3 없음). 학습자는 root. 원본 DB 대신 파일과 변경 기록 파일, 파생 저장소는 Redis(포트 6457).
#   채점은 상품 번호·버전·값·시각을 매번 새로 만든다.

def put(path, text):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"

PORT = 6457
RC = f'redis-cli -p {PORT}'

def up(t, files, dirs=(), extra=''):
    D = f'/srv/lab/{t}'
    return ("umask 022; " f"{RC} shutdown nosave >/dev/null 2>&1; sleep 0.3; rm -rf {D}; mkdir -p {D} " + ' '.join(f'{D}/{x}' for x in dirs) + '; '
            f"redis-server --port {PORT} --bind 127.0.0.1 --save '' --appendonly no --dir /tmp --daemonize yes >/dev/null; "
            f"i=0; while ! {RC} ping >/dev/null 2>&1 && [ $i -lt 100 ]; do sleep 0.1; i=$((i+1)); done; {RC} ping >/dev/null && "
            + '; '.join(put(f'{D}/{n}', x) for n, x in files)
            + '; chmod +x ' + ' '.join(f'{D}/{n}' for n, _ in files) + (('; ' + extra) if extra else ''))

def uid(p):
    return f'{p}$(od -An -tu4 -N4 /dev/urandom | tr -d " ")'

b = SetBuilder(1371, '뒤바뀐 변경과 처음 채우기 실습: 늦게 온 옛 변경 버리기, 지운 뒤 되살아나는 상품, 따라가기 지연 재기, 처음 채울 때 위치 먼저',
               '변경 기록을 따라 Redis 가격 캐시를 고치는 작업자를 직접 고칩니다. 다시 보낸 옛 변경이 새 가격을 덮지 않게 버전으로 거르고, 지운 상품이 늦게 온 옛 수정으로 되살아나지 않게 하고, '
               '프로세스는 살아 있는데 멈춘 작업자를 지연으로 잡고, 빈 캐시를 처음 채울 때 위치를 먼저 적어 그동안의 변경을 놓치지 않게 합니다.',
               'linux', '시스템 설계', 95, 0, '🔁',
               [{"title": "Designing Data-Intensive Applications 11장: 스트림 처리 (Kleppmann)", "url": "https://dataintensive.net/"},
                {"title": "Debezium: Initial snapshots", "url": "https://debezium.io/documentation/reference/stable/connectors/mysql.html#mysql-snapshots"},
                {"title": "Redis 명령: HGET", "url": "https://redis.io/docs/latest/commands/hget/"}], 1371)
b.use_case = '캐시·검색처럼 변경 기록을 따라가는 저장소에서 늦게 온 옛 변경을 거르고, 멈춘 작업자를 지연으로 알아채고, 처음 채울 때 변경을 놓치지 않게 할 수 있어요.'

# ---------------------------------------------------------------- 1 늦게 온 옛 버전 버리기
FOLLOW1 = ("#!/bin/sh\n# 가격 캐시 따라가기. events.log 에서 pos 다음 번호부터 읽어 Redis 해시 price 에 반영한다. 사용: follow.sh\n"
           "# events.log 한 줄: \"번호 상품 버전 가격\"  버전은 원본 DB 가 그 상품을 바꿀 때마다 1씩 올린 값이다.\n"
           "# 앞 단계가 실패한 변경을 다시 보내므로, 같은 상품의 옛 버전이 나중에 도착할 수 있다.\n"
           "D=/srv/lab/v1\n"
           f"R=\"{RC}\"\n"
           "pos=$(cat $D/pos 2>/dev/null || echo 0)\n"
           "while read seq id ver val; do\n"
           "  [ $seq -le $pos ] && continue\n"
           "  $R hset price $id $val >/dev/null\n"
           "  echo $seq > $D/pos\n"
           "done < $D/events.log\n")
S1 = up('v1', [('follow.sh', FOLLOW1)], [],
        "printf '1 p1 1 500\\n2 p2 1 700\\n3 p1 3 900\\n4 p1 2 800\\n5 p2 2 750\\n' > /srv/lab/v1/events.log; echo 0 > /srv/lab/v1/pos")
W1, L1 = '/srv/lab/v1/follow.sh', '/srv/lab/v1/events.log'
N1 = f'n=$(tail -1 {L1} | cut -d" " -f1); a={uid("q")}; b={uid("r")}; '
SOL_FOLLOW1 = ("cat > /srv/lab/v1/follow.sh <<'EOF'\n#!/bin/sh\nD=/srv/lab/v1\n"
               f"R=\"{RC}\"\n"
               "pos=$(cat $D/pos 2>/dev/null || echo 0)\n"
               "while read seq id ver val; do\n"
               "  [ $seq -le $pos ] && continue\n"
               "  cur=$($R hget ver $id); [ -n \"$cur\" ] || cur=0\n"
               "  if [ $ver -gt $cur ]; then\n"
               "    $R hset price $id $val >/dev/null\n"
               "    $R hset ver $id $ver >/dev/null\n"
               "  fi\n"
               "  echo $seq > $D/pos\n"
               "done < $D/events.log\nEOF\n")
b.nt('다시 보낸 옛 변경이 새 가격을 덮는다: 버전으로 거르기',
     f'`{W1}` 는 변경 기록 `{L1}` 을 읽어 Redis 해시 `price` 에 가격을 씁니다. 한 줄은 `번호 상품 버전 가격` 이고, 버전은 원본이 그 상품을 바꿀 때마다 1씩 올린 값입니다. '
     '앞 단계가 실패한 변경을 다시 보내서, 같은 상품의 **옛 버전이 새 버전보다 늦게** 도착하기도 합니다. 지금 작업자는 도착한 순서대로 쓰니 늦게 온 옛 가격이 새 가격을 덮습니다.\n\n'
     f'- 지금 상태 확인: `cat {L1}; {W1}; {RC} hgetall price` (`p1` 은 버전 3 의 `900` 이어야 하는데 늦게 온 버전 2 의 `800` 이 남습니다)\n\n'
     f'`{W1}` 를 고쳐서 상품마다 반영한 버전을 Redis 해시 `ver` 에 남기고, **그보다 큰 버전만** 반영하게 하세요. 같거나 작은 버전은 버리고 번호(`pos`)만 넘어갑니다. '
     '채점은 변경 기록 끝에 새 상품의 줄을 붙이고 작업자를 여러 번 다시 돌려 봅니다(옛 버전이 다음 실행 때 오기도 합니다).',
     f'`cur=$($R hget ver $id)` 로 지금 버전을 읽습니다(없으면 빈 값이니 0 으로 봅니다). `[ $ver -gt $cur ]` 일 때만 `price` 와 `ver` 를 함께 씁니다. '
     '한 번에 읽은 줄만 버전 순으로 정렬하는 방법은 다음 실행 때 온 옛 버전을 막지 못합니다.',
     SOL_FOLLOW1 +
     f"echo 0 > /srv/lab/v1/pos; {RC} del price ver >/dev/null; {W1}; {RC} hgetall price\n\n"
     "# 순서를 보장할 수 없는 곳에서는 '도착 순서' 대신 원본이 붙인 버전으로 최신을 고른다. 작업자가 여럿이면 읽고 비교하고 쓰는 세 단계를 한 번에(Redis 는 Lua EVAL) 해야 둘 사이에 끼어들지 못한다",
     S1,
     [chk('늦게 온 옛 버전은 버리고 새 버전은 반영한다',
          N1 + f'printf "$((n+1)) $a 1 100\\n$((n+2)) $a 3 300\\n$((n+3)) $a 2 200\\n$((n+4)) $b 2 20\\n$((n+5)) $b 1 10\\n$((n+6)) $b 4 40\\n" >> {L1}; '
          f'sh {W1} >/dev/null 2>&1; [ "$({RC} hget price $a)" = 300 ] && [ "$({RC} hget price $b)" = 40 ] && [ "$(cat /srv/lab/v1/pos)" = "$((n+6))" ]'),
      chk('다음 실행에 온 옛 버전과 같은 버전도 버린다',
          N1 + f'printf "$((n+1)) $a 5 500\\n" >> {L1}; sh {W1} >/dev/null 2>&1; printf "$((n+2)) $a 4 400\\n" >> {L1}; sh {W1} >/dev/null 2>&1; '
          f'[ "$({RC} hget price $a)" = 500 ] && {{ printf "$((n+3)) $a 6 600\\n$((n+4)) $a 6 666\\n" >> {L1}; sh {W1} >/dev/null 2>&1; true; }} && '
          f'[ "$({RC} hget price $a)" = 600 ] && [ "$(cat /srv/lab/v1/pos)" = "$((n+4))" ]')])

# ---------------------------------------------------------------- 2 지운 뒤 되살아나는 상품
FOLLOW2 = ("#!/bin/sh\n# 가격 캐시 따라가기(1번처럼 버전으로 거른다). 사용: follow.sh\n"
           "# events.log 한 줄: \"번호 상품 버전 종류 값\"  종류: i(추가) u(수정) d(삭제, 값은 -)\n"
           "D=/srv/lab/v2\n"
           f"R=\"{RC}\"\n"
           "pos=$(cat $D/pos 2>/dev/null || echo 0)\n"
           "while read seq id ver op val; do\n"
           "  [ $seq -le $pos ] && continue\n"
           "  cur=$($R hget ver $id); [ -n \"$cur\" ] || cur=0\n"
           "  if [ $ver -gt $cur ]; then\n"
           "    case $op in\n"
           "      i|u) $R hset price $id $val >/dev/null; $R hset ver $id $ver >/dev/null ;;\n"
           "    esac\n"
           "  fi\n"
           "  case $op in\n"
           "    d) $R hdel price $id >/dev/null; $R hdel ver $id >/dev/null ;;\n"
           "  esac\n"
           "  echo $seq > $D/pos\n"
           "done < $D/events.log\n")
S2 = up('v2', [('follow.sh', FOLLOW2)], [],
        "printf '1 p1 1 i 500\\n2 p1 3 d -\\n3 p1 2 u 800\\n4 p2 1 i 700\\n5 p2 3 u 750\\n6 p2 2 d -\\n' > /srv/lab/v2/events.log; echo 0 > /srv/lab/v2/pos")
W2, L2 = '/srv/lab/v2/follow.sh', '/srv/lab/v2/events.log'
N2 = f'n=$(tail -1 {L2} | cut -d" " -f1); a={uid("q")}; b={uid("r")}; c={uid("s")}; '
b.nt('지운 상품이 늦게 온 옛 수정으로 되살아난다',
     f'`{W2}` 는 1번처럼 버전으로 거르는 작업자이고, 이제 삭제(`d`)도 받습니다. 한 줄은 `번호 상품 버전 종류 값` 입니다. 그런데 삭제를 받으면 `price` 와 함께 `ver` 의 버전 기록까지 지워 버립니다.\n\n'
     f'- 지금 상태 확인: `cat {L2}; {W2}; {RC} hgetall price` (버전 3 에서 지운 `p1` 이, 늦게 온 버전 2 의 수정으로 다시 나타납니다. '
     '`p2` 는 버전 3 의 `750` 이어야 하는데 늦게 온 버전 2 의 삭제로 사라집니다)\n\n'
     f'`{W2}` 를 고쳐서 삭제도 **더 큰 버전일 때만** 반영하고, 삭제한 뒤에도 그 상품의 **지운 버전을 `ver` 에 남기게** 하세요. '
     '그래야 지운 뒤 늦게 온 옛 수정을 버릴 수 있습니다. 지운 뒤에 더 큰 버전으로 다시 추가되면 다시 보여야 합니다.',
     '`d)` 줄을 버전 비교 `if` 안의 `case` 로 옮기고, `ver` 는 지우지 말고 `hset ver $id $ver` 로 지운 버전을 적습니다. `price` 에서는 `hdel` 로 지웁니다.',
     f"sed -i '/^  case \\$op in$/,/^  esac$/d; s/^      i|u) .*;;$/&\\n      d) $R hdel price $id >\\/dev\\/null; $R hset ver $id $ver >\\/dev\\/null ;;/' {W2}\n"
     f"cat {W2}\necho 0 > /srv/lab/v2/pos; {RC} del price ver >/dev/null; {W2}; {RC} hgetall price; {RC} hgetall ver\n\n"
     "# 지운 상품의 버전 기록(묘비)을 남겨야 늦게 온 옛 변경을 알아본다. 묘비는 그 상품의 옛 변경이 더 올 수 없을 만큼(변경 기록 보관 기간, 다시 보내기의 최대 지연) 지난 뒤에 치운다",
     S2,
     [chk('지운 뒤 늦게 온 옛 수정은 되살리지 않는다',
          N2 + f'printf "$((n+1)) $a 1 i 100\\n$((n+2)) $a 3 d -\\n$((n+3)) $a 2 u 200\\n" >> {L2}; sh {W2} >/dev/null 2>&1; '
          f'[ "$({RC} hexists price $a)" = 0 ] && [ "$(cat /srv/lab/v2/pos)" = "$((n+3))" ]'),
      chk('늦게 온 옛 삭제는 새 값을 지우지 않는다',
          N2 + f'printf "$((n+1)) $b 1 i 10\\n$((n+2)) $b 3 u 30\\n$((n+3)) $b 2 d -\\n" >> {L2}; sh {W2} >/dev/null 2>&1; '
          f'[ "$({RC} hget price $b)" = 30 ]'),
      chk('지운 뒤 더 큰 버전으로 다시 추가하면 보인다',
          N2 + f'printf "$((n+1)) $c 1 i 11\\n$((n+2)) $c 2 d -\\n" >> {L2}; sh {W2} >/dev/null 2>&1; [ "$({RC} hexists price $c)" = 0 ] && '
          f'{{ printf "$((n+3)) $c 3 i 33\\n" >> {L2}; sh {W2} >/dev/null 2>&1; true; }} && [ "$({RC} hget price $c)" = 33 ]')])

# ---------------------------------------------------------------- 3 지연 재기
HEALTH3 = ("#!/bin/sh\n# 따라가기 작업자 건강 검사. 감시 시스템이 1분마다 부르고, 종료 코드가 0 이 아니면 당직자를 부른다\n"
           "kill -0 $(cat /srv/lab/v3/worker.pid) 2>/dev/null && echo OK\n")
S3 = up('v3', [('health.sh', HEALTH3)], [],
        "cd /srv/lab/v3 && now=$(date +%s) && s=$(( $(od -An -tu2 -N2 /dev/urandom | tr -d ' ') % 5000 + 3000 )) && st=$(( $(od -An -tu2 -N2 /dev/urandom | tr -d ' ') % 1800 + 6000 )) && "
        "awk -v s=$s -v now=$now -v st=$st 'BEGIN{for(i=0;i<30;i++){t=(i<12)? now-st-(12-i)*90 : now-st+(i-12)*240; printf \"%d %d p%d %d\\n\", s+i, t, i%7+1, 100+i*3}}' > changes.log && "
        "echo $((s+11)) > pos && { nohup sleep 86400 >/dev/null 2>&1 & echo $! > worker.pid; }")
L3 = '/srv/lab/v3'
# 채점: changes.log 와 pos 를 새로 쓰고 lag.sh 를 돌린다. $1 시작 번호 기준 줄 수·시각은 awk 로 만든다
def lagcase(lines_awk, pos_expr, want_expr, want_rc):
    return ('now=$(date +%s); s=$(( $(od -An -tu2 -N2 /dev/urandom | tr -d " ") % 5000 + 1000 )); '
            'x=$(( $(od -An -tu2 -N2 /dev/urandom | tr -d " ") % 100 )); '
            f"awk -v s=$s -v now=$now -v x=$x 'BEGIN{{{lines_awk}}}' > {L3}/changes.log; echo {pos_expr} > {L3}/pos; "
            f'o=$(sh {L3}/lag.sh 2>/dev/null); rc=$?; w=$(( {want_expr} )); '
            f'[ -n "$o" ] && [ "$o" -ge $w ] 2>/dev/null && [ "$o" -le $((w + 2)) ] && [ $rc {"= 0" if want_rc == 0 else "!= 0"} ]')
# 줄: s..s+7. s+3 까지 오래전(5시간 전), s+4 는 now-(1000+x*30), 뒤는 그보다 나중
BEHIND = 'for(i=0;i<8;i++){t=(i<4)? now-18000+i*60 : now-1000-x*30+(i-4)*20; printf "%d %d p%d %d\\n", s+i, t, i, 100+i}'
SMALL = 'for(i=0;i<8;i++){t=(i<4)? now-18000+i*60 : now-40-x+(i-4)*5; printf "%d %d p%d %d\\n", s+i, t, i, 100+i}'
QUIET = 'for(i=0;i<8;i++){t=now-18000+i*60; printf "%d %d p%d %d\\n", s+i, t, i, 100+i}'
FRESH = 'for(i=0;i<8;i++){t=now-600-x*20+i*30; printf "%d %d p%d %d\\n", s+i, t, i, 100+i}'
H3 = (f'sleep 30 >/dev/null 2>&1 & p=$!; echo $p > {L3}/worker.pid; '
      f"awk -v s=7000 -v now=$(date +%s) 'BEGIN{{{QUIET}}}' > {L3}/changes.log; echo 7007 > {L3}/pos; ")
b.nt('프로세스는 살아 있는데 두 시간째 아무것도 반영하지 않는다: 지연 재기',
     f'따라가기 작업자의 프로세스(`{L3}/worker.pid`)는 살아 있지만 한 변경에서 막혀 두 시간째 아무것도 반영하지 못했습니다. 건강 검사 `{L3}/health.sh` 는 프로세스가 살아 있는지만 보니 계속 `OK` 입니다.\n\n'
     f'변경 기록 `{L3}/changes.log` 의 한 줄은 `번호 커밋시각 상품 가격` 이고 커밋 시각은 1970년부터의 초(`date +%s` 와 같은 단위)입니다. 작업자가 마지막으로 반영한 번호는 `{L3}/pos` 에 있습니다. '
     '번호는 1부터 시작하지 않습니다(오래된 줄은 지워졌습니다).\n\n'
     f'1. `{L3}/lag.sh` 를 만드세요. **아직 반영하지 않은 변경 가운데 가장 오래된 것**(`pos` 다음 번호의 줄)이 커밋된 뒤 지금까지 지난 초를 숫자 하나로 출력합니다. '
     '반영하지 않은 변경이 없으면 `0` 입니다. 지연이 **300초를 넘으면** 종료 코드 1, 아니면 0 으로 끝냅니다.\n'
     f'2. `health.sh` 를 고쳐서 프로세스가 죽었거나 **`lag.sh` 가 실패하면** 0 이 아닌 종료 코드로 끝나게 하세요.\n\n'
     '앞 퀴즈의 "마지막으로 반영한 변경의 커밋 시각" 방식은 따라잡은 뒤 조용하다가 새 변경이 막 들어온 순간 지연이 몇 시간으로 부풉니다. 그래서 여기서는 반영을 기다리는 가장 오래된 변경의 시각으로 잽니다. '
     '채점은 `sh` 로 여러 상황(따라잡은 뒤 조용함, 크게 밀림, 조금 밀림)의 기록을 만들어 돌려 봅니다.',
     '`awk -v p=$pos \'$1 > p {print $2; exit}\' changes.log` 가 반영을 기다리는 가장 오래된 줄의 시각입니다. 빈 값이면 0, 아니면 `$(date +%s)` 에서 뺍니다. '
     '`health.sh` 에는 `sh /srv/lab/v3/lag.sh >/dev/null || exit 1` 같은 줄을 더합니다.',
     "cat > /srv/lab/v3/lag.sh <<'EOF'\n#!/bin/sh\nD=/srv/lab/v3\npos=$(cat $D/pos 2>/dev/null || echo 0)\n"
     "t=$(awk -v p=$pos '$1 > p {print $2; exit}' $D/changes.log)\n"
     "if [ -z \"$t\" ]; then lag=0; else lag=$(( $(date +%s) - t )); fi\necho $lag\n[ $lag -le 300 ]\nEOF\n"
     "cat > /srv/lab/v3/health.sh <<'EOF'\n#!/bin/sh\nkill -0 $(cat /srv/lab/v3/worker.pid) 2>/dev/null || { echo DEAD; exit 1; }\n"
     "sh /srv/lab/v3/lag.sh >/dev/null || { echo LAG; exit 1; }\necho OK\nEOF\n"
     "sh /srv/lab/v3/lag.sh; echo $?\nsh /srv/lab/v3/health.sh; echo $?\n\n"
     "# 따라가기의 건강은 '살아 있나' 가 아니라 '얼마나 늦었나' 로 본다. 죽었든 막혔든 느려졌든 지연 하나로 드러난다. 따라잡은 뒤 조용하면 0 이라 밤에 잘못 울리지 않는다",
     S3,
     [chk('크게 밀렸을 때 지연을 맞게 내고 실패한다',
          lagcase(BEHIND, '$((s+3))', '1000 + x * 30', 1)),
      chk('조금 밀렸을 때 지연을 맞게 내고 성공한다',
          lagcase(SMALL, '$((s+3))', '40 + x', 0)),
      chk('따라잡은 뒤 조용하면 0 이다',
          lagcase(QUIET, '$((s+7))', '0', 0) + ' && ' + lagcase(FRESH, '0', '600 + x * 20', 1)),
      chk('살아 있어도 밀렸으면 건강 검사가 실패한다',
          H3 + f'sh {L3}/health.sh >/dev/null 2>&1 && {{ echo 7003 > {L3}/pos; ! sh {L3}/health.sh >/dev/null 2>&1; }} && '
          f'{{ echo 7007 > {L3}/pos; kill $p; wait $p 2>/dev/null; ! sh {L3}/health.sh >/dev/null 2>&1; }}')])

# ---------------------------------------------------------------- 4 처음 채울 때 위치 먼저
FOLLOW4 = ("#!/bin/sh\n# 변경 기록 따라가기. pos 다음 번호부터 읽어 price 에 반영한다. 한 줄: \"번호 상품 종류 값\"  종류: u(추가·수정) d(삭제)\n"
           "D=/srv/lab/v4\n"
           f"R=\"{RC}\"\n"
           "pos=$(cat $D/pos 2>/dev/null || echo 0)\n"
           "while read seq id op val; do\n"
           "  [ $seq -le $pos ] && continue\n"
           "  case $op in\n    u) $R hset price $id $val >/dev/null ;;\n    d) $R hdel price $id >/dev/null ;;\n  esac\n"
           "  echo $seq > $D/pos\n"
           "done < $D/changes.log\n")
INIT4 = ("#!/bin/sh\n# 빈 price 를 원본(db/)으로 처음 채우고, 그 뒤로는 변경 기록을 따라간다. 사용: init.sh\n"
         "D=/srv/lab/v4\n"
         f"R=\"{RC}\"\n"
         "$R del price >/dev/null\n"
         "# 1) 스냅샷: 원본 상품 전체를 차례로 읽어 price 에 넣는다\n"
         "first=1\n"
         "for id in $(ls $D/db | sort); do\n"
         "  $R hset price $id $(cat $D/db/$id) >/dev/null\n"
         "  [ $first = 1 ] && sh $D/meanwhile.sh   # 스냅샷을 뜨는 동안 원본이 바뀌는 것을 흉내 낸다. 지우거나 옮기지 마세요\n"
         "  first=0\n"
         "done\n"
         "# 2) 지금의 변경 기록 위치를 적는다\n"
         "tail -1 $D/changes.log | cut -d' ' -f1 > $D/start\n"
         "# 3) 적은 위치 다음부터 따라간다\n"
         "cp $D/start $D/pos\n"
         "sh $D/follow.sh\n")
MEAN4 = ("#!/bin/sh\n# 흉내: 이미 price 에 넣은 상품 하나의 가격을 원본에서 바꾸고 변경 기록에 남긴다(원본 DB 의 다른 요청이 한 일)\n"
         "D=/srv/lab/v4\n"
         f"R=\"{RC}\"\n"
         "id=$($R hkeys price | head -1)\n[ -n \"$id\" ] || exit 0\n"
         "new=$(( $(cat $D/db/$id) + 111 ))\necho $new > $D/db/$id\n"
         "n=$(tail -1 $D/changes.log | cut -d' ' -f1)\necho \"$((n + 1)) $id u $new\" >> $D/changes.log\n")
# 원본 상품과 그 상품들의 변경 기록(값은 원본과 맞는다)
DATA4 = ("D=/srv/lab/v4; rm -rf $D/db; mkdir -p $D/db; s=$(( $(od -An -tu2 -N2 /dev/urandom | tr -d ' ') % 5000 + 100 )); "
         "k=$(( $(od -An -tu2 -N2 /dev/urandom | tr -d ' ') % 6 + 5 )); i=1; : > $D/changes.log; "
         "while [ $i -le $k ]; do id=$(printf 'p%02d' $i); v=$(( $(od -An -tu2 -N2 /dev/urandom | tr -d ' ') % 900 + 100 )); echo $v > $D/db/$id; "
         "echo \"$((s + i)) $id u $v\" >> $D/changes.log; i=$((i+1)); done; ")
S4 = up('v4', [('follow.sh', FOLLOW4), ('init.sh', INIT4), ('meanwhile.sh', MEAN4)], [], DATA4.rstrip('; '))
# 채점: 원본·기록을 새로 만들고, 흉내 스크립트를 채점용(부른 순간의 price 크기와 위치를 남김)으로 바꿔 init.sh 를 돌린다
GMEAN = MEAN4.replace('id=$($R hkeys price | head -1)', 'echo "$($R hlen price) $(tail -1 $D/changes.log | cut -d\' \' -f1)" > /tmp/.v4m\nid=$($R hkeys price | head -1)')
RUN4 = (DATA4 + 'rm -f /tmp/.v4m; ' + put('/srv/lab/v4/meanwhile.sh', GMEAN) + f'; {RC} hset price zz 1 >/dev/null; rm -f $D/pos $D/start; '
        'before=$(tail -1 $D/changes.log | cut -d" " -f1); sh $D/init.sh >/dev/null 2>&1; ')
SAME4 = (f'[ "$({RC} hgetall price | paste - - | sort | tr "\\t" " ")" = "$(for f in $(ls $D/db | sort); do echo "$f $(cat $D/db/$f)"; done)" ]')
b.nt('빈 캐시를 처음 채우는 동안 바뀐 가격이 빠진다: 위치를 먼저 적기',
     '새로 만든 빈 가격 캐시를 원본으로 처음 채우고, 그 뒤로는 변경 기록을 따라가게 하려 합니다(화면은 다 채운 뒤부터 이 캐시를 읽습니다). '
     '`/srv/lab/v4/init.sh` 는 1) 원본 `db/` 의 상품을 차례로 읽어 `price` 에 넣고(스냅샷) 2) 그때의 변경 기록 마지막 번호를 `start` 에 적고 3) 그 다음 번호부터 `follow.sh` 로 따라갑니다.\n\n'
     '스냅샷을 뜨는 동안에도 원본은 바뀝니다. `init.sh` 는 이것을 흉내 내려고 첫 상품을 넣은 직후 `meanwhile.sh` 를 부릅니다. 이 스크립트는 이미 넣은 상품의 원본 가격을 바꾸고 변경 기록 끝에 한 줄을 붙입니다.\n\n'
     '- 지금 상태 확인: `sh /srv/lab/v4/init.sh; redis-cli -p 6457 hgetall price; head /srv/lab/v4/db/*; tail -2 /srv/lab/v4/changes.log` (`p01` 의 캐시 값이 원본과 다릅니다)\n\n'
     '`init.sh` 의 순서를 고쳐서, 스냅샷 도중에 바뀐 변경도 따라가기에서 반영되게 하세요. `start` 에는 **스냅샷을 시작하기 전**의 마지막 번호가 남아야 합니다. '
     '`meanwhile.sh` 를 부르는 줄은 지우거나 스냅샷 앞으로 옮기지 마세요. 채점은 원본과 변경 기록을 새로 만들어 `init.sh` 를 돌려 봅니다.',
     '따라가기는 `start` 다음 번호부터 읽습니다. 스냅샷 도중에 붙은 변경 번호가 `start` 보다 커지려면 위치를 언제 적어야 할지 생각해 보세요. 스냅샷에 이미 들어간 변경을 따라가기가 한 번 더 반영해도, 같은 값을 덮어쓰는 것이라 결과는 같습니다.',
     "cat > /srv/lab/v4/init.sh <<'EOF'\n#!/bin/sh\nD=/srv/lab/v4\n"
     f"R=\"{RC}\"\n"
     "$R del price >/dev/null\n"
     "# 1) 지금의 변경 기록 위치를 먼저 적는다\n"
     "tail -1 $D/changes.log | cut -d' ' -f1 > $D/start\n"
     "# 2) 스냅샷\n"
     "first=1\nfor id in $(ls $D/db | sort); do\n  $R hset price $id $(cat $D/db/$id) >/dev/null\n"
     "  [ $first = 1 ] && sh $D/meanwhile.sh\n  first=0\ndone\n"
     "# 3) 적은 위치 다음부터 따라간다\ncp $D/start $D/pos\nsh $D/follow.sh\nEOF\n"
     "D=/srv/lab/v4\n"
     "sh $D/init.sh; redis-cli -p 6457 hgetall price; head $D/db/*\n\n"
     "# 위치를 먼저 적어야 스냅샷을 뜨는 동안의 변경이 그 위치 뒤에 남아 따라가기에서 반영된다. 스냅샷 뒤에 적으면 그 사이 변경은 스냅샷에도 따라가기에도 없다. "
     "그래서 따라가기는 같은 변경을 두 번 받아도 같은 결과가 나오게(덮어쓰기) 만든다",
     S4,
     [chk('처음 채운 뒤 캐시가 원본과 같다', 'D=/srv/lab/v4; ' + RUN4 + '[ -s /tmp/.v4m ] && ' + SAME4),
      chk('start 에 스냅샷 전의 위치가 남는다',
          'D=/srv/lab/v4; ' + RUN4 + '[ "$(cat $D/start 2>/dev/null)" = "$before" ] && [ "$(cut -d" " -f2 /tmp/.v4m)" = "$before" ] && [ "$(cat $D/pos)" = "$((before + 1))" ]'),
      chk('흉내 스크립트는 스냅샷 도중에 불린다',
          'D=/srv/lab/v4; ' + RUN4 + '[ -s /tmp/.v4m ] && [ "$(cut -d" " -f1 /tmp/.v4m)" -ge 1 ] && [ "$(cut -d" " -f1 /tmp/.v4m)" -lt "$(ls $D/db | wc -l)" ]')])

b.choice('지운 상품의 버전 기록은 언제 치워도 될까',
         '2번 실습처럼 지운 상품도 `ver` 에 지운 버전을 남겼더니, 한 달 사이 지운 상품 수백만 개의 기록이 쌓였습니다. 변경 기록은 7일 보관하고, 앞 단계는 실패한 변경을 길어야 1시간 안에 다시 보냅니다. '
         '지운 상품의 버전 기록은 언제 치우면 될까요?',
         '그 상품의 옛 변경이 아직 도착할 수 있는 동안에는 기록이 필요합니다.',
         ['지운 지 7일이 넘어 그 상품의 옛 변경이 더는 올 수 없을 때 치운다',
          '지운 바로 그때 치워서 버전 기록이 쌓이지 않게 늘 비워 둔다',
          '다시 보내기가 1시간 안이니 지운 지 1분 지나면 바로 치운다',
          '쌓여도 문제없으니 지운 상품의 버전 기록은 영원히 그대로 둔다'], 0,
         '버전 기록은 늦게 온 옛 변경을 알아보려고 남깁니다. 옛 변경이 올 수 있는 가장 긴 시간은 변경 기록 보관 기간(7일, 작업자가 멈췄다가 기록을 처음부터 다시 읽는 경우)과 다시 보내기 지연(1시간) 가운데 긴 쪽이니, '
         '그보다 오래 지난 기록만 치웁니다. 바로 치우면 2번 실습의 되살아남이 다시 생기고, 1분은 다시 보내기 지연보다 짧습니다. 영원히 두면 맞기는 하지만 지운 상품만큼 저장소가 계속 커집니다.')

b.fill('지금 시각을 초로 받아 지연 계산하기',
       '3번 실습의 `lag.sh` 에서 커밋 시각(1970년부터의 초)과 비교할 지금 시각을 같은 단위로 받으려 합니다. 빈칸을 고르세요.',
       '`date` 의 형식 지정자 가운데 1970년부터 지난 초를 내는 것입니다.',
       'lag=$(( $(date {0}) - t ))',
       ['+%s', '+%N', '+%T', '+%S'], [0],
       '`date +%s` 는 1970-01-01 00:00:00 UTC 부터 지난 초를 내므로 커밋 시각과 바로 뺄 수 있습니다. `+%N` 은 지금 초 안의 나노초, `+%T` 는 `14:05:09` 같은 시:분:초 글자, '
       '`+%S` 는 지금 분 안의 초(00~60)라 뺄셈에 쓸 수 없습니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import plain
plain(b, {
    1: '''# 저장된 버전(cur)보다 새 버전일 때만 가격과 버전을 바꾼다
```edit /srv/lab/v1/follow.sh
   [ $seq -le $pos ] && continue
-  $R hset price $id $val >/dev/null
+  cur=$($R hget ver $id); [ -n "$cur" ] || cur=0
+  if [ $ver -gt $cur ]; then
+    $R hset price $id $val >/dev/null
+    $R hset ver $id $ver >/dev/null
+  fi
   echo $seq > $D/pos
```

echo 0 > /srv/lab/v1/pos; redis-cli -p 6457 del price ver >/dev/null; /srv/lab/v1/follow.sh; redis-cli -p 6457 hgetall price

# 순서를 보장할 수 없는 곳에서는 '도착 순서' 대신 원본이 붙인 버전으로 최신을 고른다. 작업자가 여럿이면 읽고 비교하고 쓰는 세 단계를 한 번에(Redis 는 Lua EVAL) 해야 둘 사이에 끼어들지 못한다''',
    2: '''# 삭제도 버전을 비교하는 쪽으로 옮기고, 가격은 지우되 버전은 남긴다. 버전이 남아 있어야 늦게 온 옛 수정을 거를 수 있다
```edit /srv/lab/v2/follow.sh
       i|u) $R hset price $id $val >/dev/null; $R hset ver $id $ver >/dev/null ;;
+      d) $R hdel price $id >/dev/null; $R hset ver $id $ver >/dev/null ;;
     esac
   fi
-  case $op in
-    d) $R hdel price $id >/dev/null; $R hdel ver $id >/dev/null ;;
-  esac
   echo $seq > $D/pos
```

cat /srv/lab/v2/follow.sh
echo 0 > /srv/lab/v2/pos; redis-cli -p 6457 del price ver >/dev/null; /srv/lab/v2/follow.sh; redis-cli -p 6457 hgetall price; redis-cli -p 6457 hgetall ver

# 지운 상품의 버전 기록(묘비)을 남겨야 늦게 온 옛 변경을 알아본다. 묘비는 그 상품의 옛 변경이 더 올 수 없을 만큼(변경 기록 보관 기간, 다시 보내기의 최대 지연) 지난 뒤에 치운다''',
    3: '''# 아직 반영하지 않은 첫 변경(pos 다음)의 시각을 찾아 지금까지 몇 초 밀렸는지 찍는다. 300초 이하면 종료 코드 0 이다
```edit /srv/lab/v3/lag.sh
+#!/bin/sh
+D=/srv/lab/v3
+pos=$(cat $D/pos 2>/dev/null || echo 0)
+t=$(awk -v p=$pos '$1 > p {print $2; exit}' $D/changes.log)
+if [ -z "$t" ]; then lag=0; else lag=$(( $(date +%s) - t )); fi
+echo $lag
+[ $lag -le 300 ]
```

# 프로세스가 살아 있는지에 더해, 지연 검사도 통과해야 OK 다
```edit /srv/lab/v3/health.sh
 # 따라가기 작업자 건강 검사. 감시 시스템이 1분마다 부르고, 종료 코드가 0 이 아니면 당직자를 부른다
-kill -0 $(cat /srv/lab/v3/worker.pid) 2>/dev/null && echo OK
+kill -0 $(cat /srv/lab/v3/worker.pid) 2>/dev/null || { echo DEAD; exit 1; }
+sh /srv/lab/v3/lag.sh >/dev/null || { echo LAG; exit 1; }
+echo OK
```

sh /srv/lab/v3/lag.sh; echo $?
sh /srv/lab/v3/health.sh; echo $?

# 따라가기의 건강은 '살아 있나' 가 아니라 '얼마나 늦었나' 로 본다. 죽었든 막혔든 느려졌든 지연 하나로 드러난다. 따라잡은 뒤 조용하면 0 이라 밤에 잘못 울리지 않는다''',
    4: '''# 위치를 적는 줄을 스냅샷 뒤에서 앞으로 옮긴다. 스냅샷을 뜨는 동안 바뀐 것은 그 뒤의 기록에 남아 있어 따라가며 반영된다
```edit /srv/lab/v4/init.sh
 $R del price >/dev/null
-# 1) 스냅샷: 원본 상품 전체를 차례로 읽어 price 에 넣는다
+# 1) 지금의 변경 기록 위치를 먼저 적는다
+tail -1 $D/changes.log | cut -d' ' -f1 > $D/start
+# 2) 스냅샷
 first=1
```

```edit /srv/lab/v4/init.sh
   $R hset price $id $(cat $D/db/$id) >/dev/null
-  [ $first = 1 ] && sh $D/meanwhile.sh   # 스냅샷을 뜨는 동안 원본이 바뀌는 것을 흉내 낸다. 지우거나 옮기지 마세요
+  [ $first = 1 ] && sh $D/meanwhile.sh
   first=0
 done
-# 2) 지금의 변경 기록 위치를 적는다
-tail -1 $D/changes.log | cut -d' ' -f1 > $D/start
 # 3) 적은 위치 다음부터 따라간다
```

sh /srv/lab/v4/init.sh; redis-cli -p 6457 hgetall price; head /srv/lab/v4/db/*

# 위치를 먼저 적어야 스냅샷을 뜨는 동안의 변경이 그 위치 뒤에 남아 따라가기에서 반영된다. 스냅샷 뒤에 적으면 그 사이 변경은 스냅샷에도 따라가기에도 없다. 그래서 따라가기는 같은 변경을 두 번 받아도 같은 결과가 나오게(덮어쓰기) 만든다'''
})

if __name__ == '__main__':
    preview(b)
