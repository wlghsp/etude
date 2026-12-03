import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 964: Redis 고급 자료형 실습 (단원 31 "Redis"). 책 기반 보강 백로그 5번(docs/research/db_book_backlog_2026-12-03.md).
# 근거(개념만, 문장은 옮기지 않음): Redis Essentials 2장(비트맵·HyperLogLog·정렬 집합), 3장(시계열과 고유 방문자), 4장(Pub/Sub).
# 비교한 세트: 60(String·Hash·List·Set·ZSet 기초, zadd 순위표 조회), 83·99·102·118·527·563·564·767·794(락·영속화·캐시·보안·복제·운영), 시스템 설계 862·871(SADD·MULTI).
#   DB 검색: SETBIT·BITCOUNT·BITOP·PFADD·PFCOUNT·PFMERGE·ZUNIONSTORE·ZINCRBY·XADD·XGROUP·XPENDING·XCLAIM 0건. SUBSCRIBE 는 794(출력 버퍼)·830(퀴즈)뿐.
# 새 각도:
#  1 날짜별 출석 비트맵으로 "7일 모두 출석" 과 "한 번이라도 출석" 세기 (BITOP AND/OR + BITCOUNT)
#  2 날짜별 HyperLogLog 를 합쳐 주간 고유 방문자 세기 (날짜별 고유 수를 더하면 틀린다), 오차 범위 안인지 채점
#  3 날짜별 점수 정렬 집합을 합쳐 주간 순위표 만들기 (ZUNIONSTORE), 상위 3명
#  4 Stream 소비자 그룹에서 죽은 소비자가 들고 있던 메시지를 다른 소비자가 넘겨받아 처리 완료 (XPENDING·XCLAIM·XACK). Redis 6.0 이라 XAUTOCLAIM 은 없다
# 기대값은 생성 때 같은 공식으로 계산한다. 서버는 기본 포트 6379, 저장 끔.

def put(path, text):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"
LIVE = "ps -eo stat=,comm= | awk '$1 !~ /^Z/ && $2 == \"redis-server\"' | grep -q ."
UP = ("pkill -x redis-server >/dev/null 2>&1; for i in $(seq 1 30); do " + LIVE + " || break; sleep 0.2; done; "
      "mkdir -p /srv/lab; redis-server --daemonize yes --save '' --appendonly no --dir /srv/lab >/dev/null 2>&1; "
      "for i in $(seq 1 40); do redis-cli ping >/dev/null 2>&1 && break; sleep 0.25; done")
def SETUP(lua):
    return UP + "; " + put('/srv/.lab.lua', lua) + "; redis-cli --eval /srv/.lab.lua >/dev/null; rm -f /srv/.lab.lua; " + CLEAN
def rv(cmd):   # redis-cli 결과 한 줄
    return f'"$(redis-cli {cmd} 2>/dev/null)"'

b = SetBuilder(964, 'Redis 고급 자료형 실습: 출석 비트맵, 고유 방문자 HyperLogLog, 주간 순위표, Stream 소비자 그룹',
               '문자열·해시·리스트만으로는 무겁거나 어려운 일을 Redis 전용 자료형으로 풉니다. 날짜별 출석 비트맵을 겹쳐 "7일 모두 출석" 을 세고, 날짜별 고유 방문자를 HyperLogLog 로 합쳐 주간 방문자를 어림하고, '
               '날짜별 점수 순위표를 합쳐 주간 순위를 만들고, Stream 소비자 그룹에서 죽은 작업자가 들고 있던 메시지를 다른 작업자가 넘겨받아 마무리합니다.',
               'linux', '데이터베이스', 31, 120, '🧮',
               [{"title": "Redis 비트맵", "url": "https://redis.io/docs/latest/develop/data-types/bitmaps/"},
                {"title": "Redis HyperLogLog", "url": "https://redis.io/docs/latest/develop/data-types/probabilistic/hyperloglogs/"},
                {"title": "Redis 정렬 집합", "url": "https://redis.io/docs/latest/develop/data-types/sorted-sets/"},
                {"title": "Redis Streams", "url": "https://redis.io/docs/latest/develop/data-types/streams/"}], 964)
b.use_case = '출석·방문자·순위·작업 큐처럼 매일 쌓이는 숫자를 Redis 로 가볍게 세거나, 작업자가 죽어 멈춘 메시지를 살릴 때'

# ---------------------------------------------------------------- 1 출석 비트맵
U1 = 10000
def att(u, d): return (u * d * 7919 + u) % 10 < 8
L1 = ("for d=1,7 do local k='att:2026-11-0'..d; for u=1," + str(U1) + " do if (u*d*7919+u) % 10 < 8 then redis.call('SETBIT', k, u, 1) end end end; return 1")
ALL7 = sum(1 for u in range(1, U1 + 1) if all(att(u, d) for d in range(1, 8)))
ANY = sum(1 for u in range(1, U1 + 1) if any(att(u, d) for d in range(1, 8)))
b.nt('출석 체크 이벤트: 7일 모두 출석한 사람과 한 번이라도 출석한 사람 세기',
     '출석 이벤트 기록이 날짜별 **비트맵** `att:2026-11-01` ~ `att:2026-11-07` 에 들어 있습니다. 회원 번호가 비트 위치이고, 그날 출석했으면 그 비트가 1 입니다(회원 1만 명).\n\n'
     '`/tmp/q1.txt` 첫째 줄에 **7일 모두 출석한 회원 수**, 둘째 줄에 **7일 중 한 번이라도 출석한 회원 수**를 숫자만 적으세요. 회원을 한 명씩 조회하지 말고 비트맵끼리 계산하세요.',
     '여러 비트맵을 비트 단위로 AND·OR 해서 결과를 새 키에 저장하는 명령과, 키에서 1 인 비트를 세는 명령이 있습니다. `redis-cli help @bitmap` 으로 목록을 볼 수 있습니다.',
     "redis-cli bitop and att:all7 att:2026-11-01 att:2026-11-02 att:2026-11-03 att:2026-11-04 att:2026-11-05 att:2026-11-06 att:2026-11-07\n"
     "redis-cli bitop or att:any att:2026-11-01 att:2026-11-02 att:2026-11-03 att:2026-11-04 att:2026-11-05 att:2026-11-06 att:2026-11-07\n"
     "redis-cli bitcount att:all7 > /tmp/q1.txt\nredis-cli bitcount att:any >> /tmp/q1.txt\ncat /tmp/q1.txt\n\n"
     "# 회원 1만 명의 하루 출석은 1만 비트(약 1.2KB)면 된다. BITOP AND 는 7일 모두 1 인 비트만, OR 는 하루라도 1 인 비트를 남긴다. BITCOUNT 가 1 의 개수를 센다.\n"
     "# 날짜마다 BITCOUNT 를 더하면 '연인원' 이 되어 같은 사람이 여러 번 세진다",
     SETUP(L1),
     [chk('두 줄에 숫자가 적혀 있다', "[ \"$(grep -cE '^[[:space:]]*[0-9]+[[:space:]]*$' /tmp/q1.txt 2>/dev/null)\" = 2 ] && [ \"$(wc -l < /tmp/q1.txt)\" -le 2 ]"),
      chk('7일 모두 출석한 회원 수가 맞다', f"[ \"$(sed -n 1p /tmp/q1.txt | tr -d ' ')\" = {ALL7} ]"),
      chk('한 번이라도 출석한 회원 수가 맞다', f"[ \"$(sed -n 2p /tmp/q1.txt | tr -d ' ')\" = {ANY} ]"),
      chk('원래 출석 기록이 그대로다', f"[ {rv('bitcount att:2026-11-03')} = {sum(1 for u in range(1, U1 + 1) if att(u, 3))} ]")])

# ---------------------------------------------------------------- 2 HyperLogLog
def visit(v, d): return (v * 31 + d * 17) % 7 < 3   # 방문자 v 가 d 일에 왔는가 (v = 1..30000)
V2 = 30000
L2 = ("for d=1,7 do local k='uv:2026-11-0'..d; for v=1," + str(V2) + " do if (v*31+d*17) % 7 < 3 then redis.call('PFADD', k, 'visitor:'..v) end end end; return 1")
TRUE_WEEK = sum(1 for v in range(1, V2 + 1) if any(visit(v, d) for d in range(1, 8)))
SUM_DAYS = sum(1 for d in range(1, 8) for v in range(1, V2 + 1) if visit(v, d))
LO, HI = int(TRUE_WEEK * 0.98), int(TRUE_WEEK * 1.02) + 1
b.nt('날짜별 고유 방문자를 더했더니 주간 방문자가 실제의 두 배가 넘는다',
     '방문자 통계는 날짜별 **HyperLogLog** `uv:2026-11-01` ~ `uv:2026-11-07` 에 방문자 ID 를 넣어 셉니다. 지금까지 주간 방문자는 날짜별 고유 방문자 수를 더해서 보고했는데, 같은 사람이 여러 날 오면 여러 번 세진다는 지적을 받았습니다.\n\n'
     '일곱 날짜의 방문자를 합친 HyperLogLog 를 **`uv:2026-W45`** 키로 만들고, 그 키의 **고유 방문자 수**를 `/tmp/q2.txt` 에 숫자만 적으세요. 날짜별 키는 그대로 둡니다.',
     'HyperLogLog 는 넣은 값을 꺼낼 수 없지만, 여러 개를 하나로 합치는 명령이 있습니다. 명령 이름이 모두 PF 로 시작합니다.',
     "redis-cli pfmerge uv:2026-W45 uv:2026-11-01 uv:2026-11-02 uv:2026-11-03 uv:2026-11-04 uv:2026-11-05 uv:2026-11-06 uv:2026-11-07\n"
     "redis-cli pfcount uv:2026-W45 > /tmp/q2.txt\ncat /tmp/q2.txt\n"
     "redis-cli memory usage uv:2026-W45      # 방문자가 수만 명이어도 12KB 남짓\n\n"
     "# HyperLogLog 는 값 자체를 저장하지 않고 '서로 다른 값이 대략 몇 개인가' 만 아주 작은 메모리로 어림한다(표준 오차 약 0.81%).\n"
     "# 날짜별 PFCOUNT 를 더하면 여러 날 온 사람이 중복으로 세진다. PFMERGE 로 합친 뒤 세면 중복이 빠진다(PFCOUNT 에 키를 여러 개 줘도 합친 결과를 센다).\n"
     "# 정확한 수가 꼭 필요하거나 방문자 목록이 필요하면 HyperLogLog 가 아니라 Set 을 써야 하지만 메모리가 방문자 수에 비례한다",
     SETUP(L2),
     [chk('uv:2026-W45 가 HyperLogLog 로 만들어져 있다',
          "[ " + rv('type uv:2026-W45') + " = string ] && redis-cli pfcount uv:2026-W45 >/dev/null 2>&1 && [ \"$(redis-cli getrange uv:2026-W45 0 3 2>/dev/null)\" = HYLL ]"),
      chk(f'합친 고유 방문자 수가 실제 값의 2% 안이다',
          f"n=$(redis-cli pfcount uv:2026-W45 2>/dev/null); [ \"$n\" -ge {LO} ] 2>/dev/null && [ \"$n\" -le {HI} ]"),
      chk('파일의 숫자가 uv:2026-W45 의 고유 방문자 수다', f"[ \"$(tr -d ' \\n' < /tmp/q2.txt 2>/dev/null)\" = {rv('pfcount uv:2026-W45')} ]"),
      chk('날짜별 키가 그대로 남아 있다', "[ \"$(redis-cli --scan --pattern 'uv:2026-11-0*' 2>/dev/null | wc -l)\" = 7 ]")])

# ---------------------------------------------------------------- 3 주간 순위표
P3 = 500
def sc(p, d): return (p * 37 + d * 101) % 211 if (p + d) % 3 else 0
L3 = ("for d=1,7 do local k='score:2026-11-0'..d; for p=1," + str(P3) + " do if (p+d) % 3 ~= 0 then redis.call('ZADD', k, (p*37+d*101) % 211, 'player:'..p) end end end; return 1")
WEEK = {p: sum(sc(p, d) for d in range(1, 8)) for p in range(1, P3 + 1)}
def redis_rev_order(items):   # ZREVRANGE: 점수 내림차순, 같은 점수는 멤버 사전순 내림차순
    return sorted(items, key=lambda kv: (kv[1], f'player:{kv[0]}'), reverse=True)
TOP3 = [f'player:{p}' for p, _ in redis_rev_order(WEEK.items())[:3]]
b.nt('날마다 따로 쌓인 게임 점수로 주간 순위표 만들기',
     '게임 점수는 날짜별 **정렬 집합** `score:2026-11-01` ~ `score:2026-11-07` 에 `player:번호` 를 멤버로, 그날 점수를 점수로 쌓습니다. 그날 게임을 하지 않은 사람은 그 날짜 키에 없습니다.\n\n'
     '7일 점수를 **합친 주간 순위표**를 `rank:2026-W45` 키로 만들고, 주간 점수가 가장 높은 **상위 3명의 멤버 이름**을 높은 순서대로 `/tmp/q3.txt` 에 한 줄에 하나씩 적으세요.',
     '정렬 집합 여러 개를 합쳐 새 키에 저장하는 명령이 있고, 같은 멤버의 점수를 어떻게 합칠지(합계·최댓값 등) 고를 수 있습니다. 높은 점수부터 꺼내는 명령은 REV 가 붙습니다.',
     "redis-cli zunionstore rank:2026-W45 7 score:2026-11-01 score:2026-11-02 score:2026-11-03 score:2026-11-04 score:2026-11-05 score:2026-11-06 score:2026-11-07\n"
     "redis-cli zrevrange rank:2026-W45 0 2 > /tmp/q3.txt\nredis-cli zrevrange rank:2026-W45 0 2 withscores\n\n"
     "# ZUNIONSTORE 는 여러 정렬 집합의 멤버를 모으고 같은 멤버의 점수는 기본으로 더한다(AGGREGATE SUM). 어느 날 없던 멤버는 그날 0 점으로 친다.\n"
     "# AGGREGATE MAX 로 바꾸면 '주간 최고 기록' 순위가 된다. 날짜별 키에 EXPIRE 를 걸어 두면 지난 주 키가 저절로 정리된다",
     SETUP(L3),
     [chk('rank:2026-W45 가 모든 선수의 7일 점수 합계를 담고 있다',
          f"[ {rv('zcard rank:2026-W45')} = {sum(1 for p in WEEK if any((p + d) % 3 for d in range(1, 8)))} ] && "
          f"[ {rv('zscore rank:2026-W45 player:77')} = {WEEK[77]} ] && [ {rv('zscore rank:2026-W45 player:300')} = {WEEK[300]} ]"),
      chk('상위 3명을 높은 순서대로 적었다', f"[ \"$(tr -d ' \\r' < /tmp/q3.txt 2>/dev/null | grep -v '^$' | tr '\\n' ' ')\" = '{' '.join(TOP3)} ' ]"),
      chk('날짜별 점수 키가 그대로다', f"[ {rv('zscore score:2026-11-02 player:2')} = {sc(2, 2)} ]")])

# ---------------------------------------------------------------- 4 Stream 소비자 그룹
L4 = ("for i=1,20 do redis.call('XADD', 'orders:events', '1764900000000-'..i, 'order', tostring(1000+i), 'type', 'paid') end; "
      "redis.call('XGROUP', 'CREATE', 'orders:events', 'mailer', '0'); "
      "redis.call('XREADGROUP', 'GROUP', 'mailer', 'mail-1', 'COUNT', 5, 'STREAMS', 'orders:events', '>'); "
      "local r = redis.call('XREADGROUP', 'GROUP', 'mailer', 'mail-2', 'COUNT', 3, 'STREAMS', 'orders:events', '>'); "
      "for _, e in ipairs(r[1][2]) do redis.call('XACK', 'orders:events', 'mailer', e[1]) end; return 1")
b.nt('메일 작업자 하나가 죽었다: 들고 있던 주문 메시지 5건을 다른 작업자에게 넘기기',
     '결제 완료 이벤트가 Stream `orders:events` 에 쌓이고, 소비자 그룹 `mailer` 의 작업자들이 하나씩 받아 확인 메일을 보냅니다. 작업자 `mail-1` 이 메시지 5건을 받아 간 뒤 서버와 함께 죽어서, 그 5건은 **받았지만 처리 완료(ACK)되지 않은 채** 남아 있습니다. `mail-2` 는 살아 있습니다.\n\n'
     '`mail-1` 이 들고 있던 5건을 **`mail-2` 가 넘겨받게** 하세요. 처리 완료(ACK) 표시는 `mail-2` 가 실제로 메일을 보낸 뒤 스스로 하므로, 이번에는 **ACK 하지 말고 `mail-2` 가 들고 있는 상태**로 두세요.\n\n'
     '- 아직 아무도 받지 않은 새 메시지 12건은 건드리지 않습니다(그룹이 새 메시지를 읽게 하지 마세요).\n- Stream 의 메시지 20건은 그대로 남아야 합니다.',
     '그룹에서 "받았지만 ACK 안 된" 목록을 보는 명령, 그 메시지의 주인을 다른 소비자로 바꾸는 명령이 있습니다. 모두 X 로 시작합니다(`redis-cli help @stream`). 이 서버는 Redis 6.0 이라 자동으로 넘겨받는 명령은 없습니다.',
     "redis-cli xinfo groups orders:events           # pending 5, last-delivered-id ...-8\n"
     "redis-cli xpending orders:events mailer - + 10 mail-1   # mail-1 이 들고 있는 5건의 ID\n"
     "redis-cli xclaim orders:events mailer mail-2 0 1764900000000-1 1764900000000-2 1764900000000-3 1764900000000-4 1764900000000-5\n"
     "redis-cli xpending orders:events mailer - + 10 mail-2   # 이제 mail-2 가 5건을 들고 있다\n\n"
     "# 소비자 그룹은 '누가 무엇을 받아 갔는지(PEL)' 를 기억하므로, 받아 간 작업자가 죽어도 메시지가 사라지지 않고 XPENDING 에 남는다.\n"
     "# XCLAIM 은 그 메시지의 주인을 바꾼다(0 은 최소 대기 시간. 실제로는 처리 중인 것을 뺏지 않도록 충분히 오래 멈춘 것만 넘겨받는다). mail-2 가 메일을 보낸 뒤 XACK 해야 목록에서 빠진다. 처리 전에 XACK 하면 그사이 mail-2 가 죽었을 때 메시지가 사라진다.\n"
     "# XREADGROUP 에 '>' 를 주면 새 메시지를 받아 가므로 이 과제에서는 쓰지 않는다. Pub/Sub 이었다면 작업자가 죽는 순간 메시지가 사라졌다",
     SETUP(L4),
     [chk('mail-1 이 들고 있던 5건을 이제 mail-2 가 들고 있고, mail-1 은 들고 있는 것이 없다',
          "[ \"$(redis-cli xpending orders:events mailer - + 100 mail-2 2>/dev/null | tr -d '\\r' | grep -xE '1764900000000-[1-5]' | sort -u | wc -l)\" = 5 ] && "
          "[ \"$(redis-cli xpending orders:events mailer - + 100 mail-1 2>/dev/null | grep -c '^1764900000000-')\" = 0 ] && "
          "[ \"$(redis-cli xpending orders:events mailer 2>/dev/null | head -1)\" = 5 ]"),
      chk('새 메시지 12건은 아직 아무도 받지 않았다',
          "redis-cli xinfo groups orders:events 2>/dev/null | tr -d '\\r' | awk 'prev==\"last-delivered-id\"{print} {prev=$0}' | grep -qx '1764900000000-8'"),
      chk('Stream 의 메시지 20건이 그대로다', f"[ {rv('xlen orders:events')} = 20 ]")])

# ---------------------------------------------------------------- 객관식·빈칸·순서
b.choice('HyperLogLog 를 쓰면 안 되는 경우',
         '아래 네 요구 중 **HyperLogLog 로 풀 수 없는 것**은?',
         'HyperLogLog 가 무엇을 저장하고 무엇은 저장하지 않는지 떠올려 보세요.',
         ['이번 주에 방문한 회원에게만 쿠폰을 보내기 위해 방문 회원 ID 목록을 뽑는다',
          '페이지마다 오늘의 고유 방문자 수를 1% 안팎의 오차로 보여 준다',
          '여러 날의 고유 방문자 수를 합쳐 주간·월간 고유 방문자 수를 어림한다',
          '검색어마다 서로 다른 검색 사용자 수를 작은 메모리로 어림한다'], 0,
         'HyperLogLog 는 넣은 값을 저장하지 않고 "서로 다른 값이 몇 개쯤인가" 만 어림합니다(키 하나에 최대 12KB, 표준 오차 약 0.81%). 그래서 개수 어림과 합치기(PFMERGE)는 잘하지만, 누가 왔는지 목록을 꺼내거나 특정 회원이 왔는지 정확히 확인할 수는 없습니다. 목록이 필요하면 Set(정확하지만 메모리가 회원 수에 비례) 이나 회원 번호가 촘촘하면 1번 과제의 비트맵이 맞습니다.')
b.choice('Pub/Sub 과 Stream 고르기',
         '결제 완료 이벤트를 메일 발송 작업자에게 전달합니다. 작업자가 재시작되는 동안 온 이벤트도 빠짐없이 처리해야 하고, 처리하다 죽으면 다른 작업자가 이어받아야 합니다. 알맞은 선택은?',
         '받는 쪽이 잠시 없을 때 각 방식이 메시지를 어떻게 다루는지 비교해 보세요.',
         ['Stream 과 소비자 그룹을 쓴다. 메시지가 저장되고, 누가 받아 갔는지와 ACK 여부를 기억한다',
          'Pub/Sub 을 쓴다. 구독자가 없을 때 온 메시지는 Redis 가 대신 보관했다가 재연결 때 전달한다',
          'Pub/Sub 을 쓰고 작업자를 두 개 띄우면 한 메시지를 둘 중 하나만 받으므로 일이 나뉜다',
          'List 에 LPUSH 하고 작업자가 RPOP 으로 꺼내면, 꺼낸 뒤 죽어도 메시지가 리스트에 남는다'], 0,
         'Pub/Sub 은 보내는 순간 연결된 구독자에게만 전달하고 저장하지 않으므로, 구독자가 없거나 끊긴 동안의 메시지는 사라지고, 구독자가 둘이면 둘 다 같은 메시지를 받습니다. Stream 은 메시지를 저장하고, 소비자 그룹은 메시지를 작업자 하나에게만 나눠 주며 받아 간 것과 ACK 된 것을 기억하므로 4번 과제처럼 죽은 작업자의 몫을 넘겨받을 수 있습니다. List 의 RPOP 은 꺼내는 순간 리스트에서 지워지므로 꺼낸 뒤 죽으면 메시지가 사라집니다(RPOPLPUSH 로 처리 중 목록에 옮겨 두는 방식이 따로 있습니다).')
b.fill('여러 날 모두 출석한 사람 남기기',
       '날짜별 출석 비트맵 세 개에서 **사흘 모두 출석한** 회원의 비트만 남겨 `att:all3` 에 저장하는 명령입니다. 빈칸을 채우세요.',
       '비트가 모두 1 일 때만 1 이 되는 연산입니다.',
       'BITOP {0} att:all3 att:2026-11-01 att:2026-11-02 att:2026-11-03',
       ['AND', 'OR', 'XOR', 'NOT', 'SUM'], [0],
       '`BITOP AND` 는 모든 키에서 1 인 비트만 1 로 남깁니다(사흘 모두 출석). `OR` 는 하나라도 1 이면 1(하루라도 출석), `XOR` 는 1 의 개수가 홀수일 때 1, `NOT` 은 키 하나의 비트를 뒤집습니다. `SUM` 이라는 비트 연산은 없습니다. 결과 키에 `BITCOUNT` 를 하면 해당 회원 수가 나옵니다.')
b.order('죽은 작업자의 Stream 메시지를 넘겨받는 순서',
        '소비자 그룹의 작업자 하나가 응답이 없습니다. 그 작업자가 들고 있던 메시지를 다른 작업자가 넘겨받아 마무리하는 순서로 놓으세요.',
        '넘겨받을 대상을 먼저 알아야 하고, 처리 완료 표시는 실제 처리가 끝난 뒤여야 합니다.',
        ['넘겨받은 작업자가 메시지를 실제로 처리한다(메일 발송 등)',
         'XPENDING 으로 그 작업자가 받아 간 뒤 오래 ACK 하지 않은 메시지 ID 를 확인한다',
         '처리가 끝난 메시지를 XACK 로 처리 완료 표시한다',
         'XCLAIM 에 최소 대기 시간을 주어 그 메시지들의 주인을 살아 있는 작업자로 바꾼다'], [1, 3, 0, 2],
        'XPENDING 으로 대상(받아 간 뒤 오래 멈춘 ID)을 찾고, XCLAIM 으로 주인을 바꾼 다음 실제로 처리하고, 처리가 끝난 뒤에 XACK 합니다. XCLAIM 에 최소 대기 시간을 주면 그 시간 동안 멈춰 있던 메시지만 넘어오므로, 아직 처리 중인 작업자의 메시지를 뺏지 않습니다. 처리 전에 XACK 하면 처리 도중 죽었을 때 메시지가 사라집니다.')

if __name__ == '__main__':
    preview(b)
