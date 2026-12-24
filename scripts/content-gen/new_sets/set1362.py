import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1362: 시스템 설계 단원 92(여러 서비스에 걸친 작업) 쉬운 실습 — 퀴즈 901 바로 뒤(1277 앞)에 둔다. 실습 4개 + 퀴즈 2개(객관식·빈칸).
# 근거: 2026-12-16 Jiho "분야별로 실습 세트들의 빈틈 채우기 작업 하자 아직 공개안한 분야들이 빈틈 작업 한적은 없으니"(코디네이터 전달),
#   규칙(2026-12-02) "퀴즈로 배웠으면 실습을 해주는 구조". 901(결과를 모르는 결제·늦게 온 승인·멈춘 흐름·10분 넘게 안 바뀐 흐름 찾기 빈칸·재시작 뒤 정리 순서)을
#   막 끝낸 사람이 그 판단을 진짜 MariaDB 위에서 손으로 해 본다.
# 비교한 세트(new_sets·migrations·02_content_snapshot 을 영어 명령과 한국어 표현으로 grep, 2026-12-16: ROW_COUNT·AND status =·INTERVAL 10 MINUTE·
#   멈춘·처리 중·늦게 온·승인·조회 결과·단계 기록·이어서):
#   900·901(퀴즈), 902(결제 거절 시 재고 돌려놓기·메일은 마지막·돌려놓기 재시도), 903(심화, Redis: 재시작 뒤 STOCK 단계 주문 취소 정리, 시간 초과 뒤 그 자리에서
#   결제 조회, 이미 취소된 주문에 순서대로 온 승인 → 환불), 1083(XA 정리·임시 예약 만료·결제사 정산 파일 대사 보고서·되돌리기 역순), 1277(덮어쓰는 되돌리기·
#   먼저 온 취소·두 응답 합치기·결제 뒤에는 앞으로), 1057:5(멈춘 두 샤드 송금을 손으로 마저 끝내기), 871:2(이벤트 번호로 늦은 상태 무시), 637(갱신 손실·낙관적 락),
#   1059·1110(INSERT IGNORE + ROW_COUNT 로 알림 한 번). 겹치지 않게:
#   1 멈춘 흐름 "찾기" 만: 10분 넘게 안 바뀐 RUNNING, 단 원래 오래 기다리는 단계(무통장 입금 대기)는 하루 기준. 903:1 은 찾은 뒤 되돌리는 쪽이다.
#   2 만료 취소와 승인 알림이 "동시에" 와서 둘 다 처리되는 확인 뒤 행동(check-then-act) → 조건부 UPDATE 와 바뀐 행 수로 이긴 쪽만 행동.
#     903:3 은 취소가 끝난 "뒤에" 온 승인(순서대로)이고, 637 은 재고 수량의 갱신 손실이다.
#   3 시간 초과로 결과를 모르는 결제를 결제사 조회 결과 파일로 확정·취소. "처리 중" 은 실패가 아니고, 이미 정해진 주문은 바꾸지 않으며, 두 번 돌려도 재고는 한 번.
#     903:2 는 주문 하나를 그 자리에서 조회하는 쪽, 1083:3 은 정산 파일과 맞춰 보고서만 쓰는 쪽이다.
#   4 재시작 뒤 단계 기록(steps 표)을 보고 끝난 단계는 건너뛰고 남은 단계만 앞으로 이어 가기. 903:1 은 되돌리기, 1083:4 는 되돌리기 명령 만들기, 1057:5 는 손으로 한 건.
# 샌드박스 linux-db(etude-linux-db: ubuntu 22.04, sh=dash, MariaDB 10.6 REPEATABLE-READ). 서비스는 셸 스크립트, 서비스마다의 DB 는 한 MariaDB 안의 데이터베이스로
#   흉내 낸다. setup 이 DBUP 으로 MariaDB 를 띄운다. 채점은 매번 무작위 번호로 행을 넣고 학습자가 고친 스크립트를 돌려 결과 행을 본다(재실행 가능, 끝에 지움).
#   2번의 동시 실행은 "느린 호출" sleep 0.3 으로 두 스크립트의 확인이 겹치게 만들고, 그 줄이 남아 있는지도 본다. 학습자는 root. 채점은 dash.

def put(path, text):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"

def setup(t, files, sql):
    D = f'/srv/lab/{t}'
    return (DBUP + f"; umask 022; rm -rf {D}; mkdir -p {D}; " + '; '.join(put(f'{D}/{n}', x) for n, x in files)
            + '; chmod +x ' + ' '.join(f'{D}/{n}' for n, x in files if n.endswith('.sh'))
            + f"; echo {base64.b64encode(sql.encode()).decode()} | base64 -d | mariadb")

# 채점마다 새 번호(재실행해도 겹치지 않게)
NEW = "B=$(( $(od -An -N4 -tu4 /dev/urandom | tr -d ' ') % 900000000 + 100000000 )); "

b = SetBuilder(1362, '멈추거나 겹친 주문 정리하기 실습: 오래 멈춘 흐름 찾기, 만료 취소와 승인이 겹칠 때, 결과 모르는 결제 정리, 단계 기록으로 이어 가기',
               '앞 퀴즈에서 고른 판단을 진짜 MariaDB 위의 셸 서비스로 해 봅니다. 10분 넘게 바뀌지 않은 흐름만 골라내고, 만료 취소와 늦은 승인 알림이 동시에 와도 '
               '조건부 UPDATE 로 한쪽만 이기게 하고, 시간 초과로 결과를 모르는 결제를 결제사 조회 결과로 확정하거나 취소하고, 재시작된 흐름을 단계 기록에서 이어 갑니다.',
               'linux-db', '시스템 설계', 92, 0, '🧾',
               [{"title": "microservices.io: Saga", "url": "https://microservices.io/patterns/data/saga.html"},
                {"title": "MariaDB: ROW_COUNT", "url": "https://mariadb.com/kb/en/row_count/"},
                {"title": "MariaDB: UPDATE", "url": "https://mariadb.com/kb/en/update/"},
                {"title": "MariaDB: Date and Time Units (INTERVAL)", "url": "https://mariadb.com/kb/en/date-and-time-units/"}], 1362)
b.use_case = '재시작 뒤 멈춘 주문 흐름을 찾고, 취소와 승인이 엇갈린 주문을 한쪽으로 정리하고, 결과를 모르는 결제를 조회 결과로 마무리할 때 그대로 쓸 수 있어요.'

# ---------------------------------------------------------------- 1 오래 멈춘 흐름만 찾기
D1 = '/srv/lab/f1'
STUCK1 = '''#!/bin/sh
# 다시 뜬 지휘 서버가 이어 가거나 정리할 흐름 목록. 출력: "번호<탭>단계" 를 번호 순으로 한 줄씩
mariadb -N flow -e "SELECT id, step FROM saga WHERE status = 'RUNNING' ORDER BY id"
'''
SQL1 = ("DROP DATABASE IF EXISTS flow; CREATE DATABASE flow; USE flow;\n"
        "CREATE TABLE saga (id INT PRIMARY KEY, status VARCHAR(10) NOT NULL, step VARCHAR(20) NOT NULL, updated_at DATETIME NOT NULL) ENGINE=InnoDB;\n"
        "INSERT INTO saga SELECT seq, ELT(1 + seq % 3, 'RUNNING', 'DONE', 'CANCELLED'), ELT(1 + seq % 4, 'STOCK', 'PAYING', 'WAIT_DEPOSIT', 'SHIPPING'), "
        "NOW() - INTERVAL FLOOR(RAND() * 5400) SECOND FROM seq_1_to_40;\n"
        "UPDATE saga SET updated_at = NOW() - INTERVAL 30 HOUR WHERE id = 7;\n")
S1 = setup('f1', [('stuck.sh', STUCK1)], SQL1)
SOL1 = f'''mariadb flow -e "SELECT id, status, step, updated_at, NOW() FROM saga WHERE status = 'RUNNING' ORDER BY updated_at"
cat > {D1}/stuck.sh <<'EOF'
#!/bin/sh
# 다시 뜬 지휘 서버가 이어 가거나 정리할 흐름 목록. 출력: "번호<탭>단계" 를 번호 순으로 한 줄씩
mariadb -N flow -e "SELECT id, step FROM saga WHERE status = 'RUNNING' AND (
  (step <> 'WAIT_DEPOSIT' AND updated_at < NOW() - INTERVAL 10 MINUTE) OR
  (step = 'WAIT_DEPOSIT' AND updated_at < NOW() - INTERVAL 1 DAY)) ORDER BY id"
EOF
{D1}/stuck.sh

# 지금 진행 중인 흐름도 RUNNING 이다. 마지막으로 바뀐 시각(updated_at)이 오래된 것만 "멈춘" 흐름이다
# 단계마다 정상으로 머무는 시간이 다르면 기준도 다르게 둔다. 입금을 기다리는 단계를 10분 기준으로 정리하면 멀쩡한 주문을 취소한다
# 시각 비교는 DB 의 NOW() 로 한다. 저장한 시각과 같은 시계라 서버 사이 시계 차이가 끼지 않는다'''
INS1 = 'ins() { mariadb flow -e "INSERT INTO saga VALUES ($1, \'$2\', \'$3\', NOW() - INTERVAL $4 SECOND)"; }; '
OUT1 = f'out() {{ {D1}/stuck.sh | awk -v b=$B \'$1 > b && $1 <= b + 20\'; mariadb flow -e "DELETE FROM saga WHERE id > $B AND id <= $B + 20"; }}; '
TAB = '"$(printf'
b.nt('재시작한 지휘 서버가 아직 진행 중인 흐름까지 다시 돌린다',
     f'주문 흐름의 진행 위치는 `flow.saga` 표(`id`, `status`, `step`, `updated_at`)에 있습니다. 흐름이 단계를 넘어갈 때마다 `step` 과 `updated_at` 이 바뀌고, '
     '끝나면 `status` 가 `DONE`·`CANCELLED` 가 됩니다. 배포로 지휘 서버가 다시 뜨면 '
     f'`{D1}/stuck.sh` 가 고른 흐름을 "멈춘 흐름" 으로 보고 이어 가는데, 지금은 `RUNNING` 을 모두 골라 **방금 단계를 넘어간 흐름까지** 두 번 돌립니다.\n\n'
     '`stuck.sh` 를 고쳐 다음 흐름만 고르게 하세요. 출력 모양(`번호<탭>단계`, 번호 순)은 그대로 둡니다.\n\n'
     '- `status` 가 `RUNNING` 이고, `updated_at` 이 **10분 넘게** 지난 흐름\n'
     '- 단, 손님이 계좌로 입금하기를 기다리는 `WAIT_DEPOSIT` 단계는 원래 몇 시간씩 머뭅니다. 이 단계는 **하루(24시간) 넘게** 지났을 때만 고릅니다.\n\n'
     f'- 지금 상태 확인: `mariadb flow -e "SELECT id, status, step, updated_at, NOW() FROM saga WHERE status = \'RUNNING\'"`, `{D1}/stuck.sh`\n'
     '- 채점은 처음 보는 번호로 흐름을 넣어(10분 조금 넘은 것, 조금 안 된 것, 끝난 것, 입금 대기 등) 출력을 봅니다.',
     '"얼마나 지났나" 는 `updated_at < NOW() - INTERVAL 10 MINUTE` 처럼 DB 의 지금 시각에서 빼서 비교합니다. 단계에 따라 기준이 다르면 '
     '`(조건 A) OR (조건 B)` 로 묶고, 그 묶음 전체를 `status` 조건과 `AND` 로 이으세요. 괄호를 빼면 `AND` 가 먼저 묶입니다.',
     SOL1, S1,
     [chk('10분 넘게 안 바뀐 처리 중 흐름만 나온다',
          NEW + INS1 + OUT1 + 'ins $((B+1)) RUNNING PAYING $((605 + B % 900)); ins $((B+2)) RUNNING STOCK $((3600 + B % 7000)); '
          'ins $((B+3)) RUNNING PAYING $((540 + B % 50)); ins $((B+4)) DONE SHIPPING 7200; ins $((B+5)) CANCELLED STOCK 4000; ins $((B+6)) RUNNING SHIPPING 20; '
          'o=$(out); [ "$o" = ' + TAB + ' "%s\\tPAYING\\n%s\\tSTOCK" $((B+1)) $((B+2)))" ]'),
      chk('입금 대기 단계는 하루가 지나야 나온다',
          NEW + INS1 + OUT1 + 'ins $((B+1)) RUNNING WAIT_DEPOSIT $((3600 * 3 + B % 9000)); ins $((B+2)) RUNNING WAIT_DEPOSIT $((86400 + 900 + B % 9000)); '
          'ins $((B+3)) RUNNING WAIT_DEPOSIT $((86400 - 900)); ins $((B+4)) DONE WAIT_DEPOSIT 200000; ins $((B+5)) RUNNING STOCK 700; '
          'o=$(out); [ "$o" = ' + TAB + ' "%s\\tWAIT_DEPOSIT\\n%s\\tSTOCK" $((B+2)) $((B+5)))" ]')])

# ---------------------------------------------------------------- 2 만료 취소와 늦은 승인이 동시에
D2 = '/srv/lab/f2'
EXPIRE2 = f'''#!/bin/sh
# 결제를 5분 넘게 기다린 주문을 취소하고 재고를 돌려놓는다. 사용: expire.sh 주문번호 (타이머가 부른다)
st=$(mariadb -N shop -e "SELECT status FROM orders WHERE id = $1")
[ "$st" = PENDING ] || exit 0
sleep 0.3   # 다른 서비스 호출 흉내(지우지 마세요)
mariadb shop -e "UPDATE orders SET status = 'CANCELLED' WHERE id = $1;
  UPDATE stock s JOIN orders o ON o.sku = s.sku SET s.qty = s.qty + o.qty WHERE o.id = $1"
'''
APPROVE2 = f'''#!/bin/sh
# 결제사의 승인 알림(웹훅)을 받는다. 사용: approve.sh 주문번호
st=$(mariadb -N shop -e "SELECT status FROM orders WHERE id = $1")
if [ "$st" = CANCELLED ]; then
  # 이미 취소한 주문에 온 승인: 결제를 돌려줘야 한다(환불 작업이 refunds 표를 보고 처리)
  mariadb shop -e "INSERT IGNORE INTO refunds (order_id) VALUES ($1)"
  exit 0
fi
sleep 0.3   # 승인 내용 검증 흉내(지우지 마세요)
mariadb shop -e "UPDATE orders SET status = 'PAID' WHERE id = $1"
'''
RACE2 = f'''#!/bin/sh
# 주문 하나를 만들고, 만료 타이머와 승인 알림이 같은 순간에 오게 한다
D={D2}; o=$(( $(od -An -N2 -tu2 /dev/urandom | tr -d ' ') + 10000 ))
mariadb shop -e "INSERT INTO orders VALUES ($o, 1, 2, 'PENDING')"
before=$(mariadb -N shop -e "SELECT qty FROM stock WHERE sku = 1")
$D/expire.sh $o & $D/approve.sh $o & wait
mariadb -N shop -e "SELECT CONCAT('주문 ', id, ': ', status) FROM orders WHERE id = $o;
  SELECT CONCAT('재고: ', $before, ' -> ', qty) FROM stock WHERE sku = 1;
  SELECT CONCAT('환불 요청: ', COUNT(*), '건') FROM refunds WHERE order_id = $o"
'''
SQL2 = ("DROP DATABASE IF EXISTS shop; CREATE DATABASE shop; USE shop;\n"
        "CREATE TABLE orders (id INT PRIMARY KEY, sku INT NOT NULL, qty INT NOT NULL, status VARCHAR(10) NOT NULL) ENGINE=InnoDB;\n"
        "CREATE TABLE stock (sku INT PRIMARY KEY, qty INT NOT NULL) ENGINE=InnoDB;\n"
        "CREATE TABLE refunds (order_id INT PRIMARY KEY, created_at DATETIME NOT NULL DEFAULT NOW()) ENGINE=InnoDB;\n"
        "INSERT INTO stock VALUES (1, 100);\n")
S2 = setup('f2', [('expire.sh', EXPIRE2), ('approve.sh', APPROVE2), ('race.sh', RACE2)], SQL2)
SOL2 = f'''{D2}/race.sh    # 주문은 한쪽 상태인데, 재고는 돌아오고 환불 요청은 없다
cat > {D2}/expire.sh <<'EOF'
#!/bin/sh
# 결제를 5분 넘게 기다린 주문을 취소하고 재고를 돌려놓는다. 사용: expire.sh 주문번호 (타이머가 부른다)
sleep 0.3   # 다른 서비스 호출 흉내(지우지 마세요)
mariadb shop -e "UPDATE orders SET status = 'CANCELLED' WHERE id = $1 AND status = 'PENDING';
  SET @n = ROW_COUNT();
  UPDATE stock s JOIN orders o ON o.sku = s.sku SET s.qty = s.qty + o.qty WHERE o.id = $1 AND @n = 1"
EOF
cat > {D2}/approve.sh <<'EOF'
#!/bin/sh
# 결제사의 승인 알림(웹훅)을 받는다. 사용: approve.sh 주문번호
sleep 0.3   # 승인 내용 검증 흉내(지우지 마세요)
n=$(mariadb -N shop -e "UPDATE orders SET status = 'PAID' WHERE id = $1 AND status = 'PENDING'; SELECT ROW_COUNT()")
[ "$n" = 1 ] && exit 0
# 바꾸지 못했다 = 이미 누군가 정했다. 취소로 정해졌으면 받은 돈을 돌려준다
st=$(mariadb -N shop -e "SELECT status FROM orders WHERE id = $1")
[ "$st" = CANCELLED ] && mariadb shop -e "INSERT IGNORE INTO refunds (order_id) VALUES ($1)"
exit 0
EOF
for i in 1 2 3; do {D2}/race.sh; done

# 읽고(SELECT) 확인한 뒤 바꾸면(UPDATE), 그 사이에 다른 쪽도 같은 것을 읽고 확인한다. 둘 다 "아직 PENDING" 을 보고 각자 행동한다
# "PENDING 일 때만 바꿔라" 를 UPDATE 의 WHERE 에 넣으면, 행 잠금 때문에 둘 중 하나만 1행을 바꾸고 나머지는 0행을 바꾼다
# 바뀐 행 수(ROW_COUNT)로 이긴 쪽만 뒤따르는 일(재고 돌려놓기)을 하고, 진 쪽은 상태를 다시 읽어 맞는 마무리(환불)를 한다'''
O2 = ("mk() { mariadb shop -e \"INSERT INTO orders VALUES ($1, $1, $2, 'PENDING'); INSERT INTO stock VALUES ($1, 50)\"; }; "
      "st() { mariadb -N shop -e \"SELECT status FROM orders WHERE id = $1\"; }; "
      "sq() { mariadb -N shop -e \"SELECT qty FROM stock WHERE sku = $1\"; }; "
      "rf() { mariadb -N shop -e \"SELECT COUNT(*) FROM refunds WHERE order_id = $1\"; }; "
      "rm2() { mariadb shop -e \"DELETE FROM orders WHERE id > $B AND id <= $B + 9; DELETE FROM stock WHERE sku > $B AND sku <= $B + 9; DELETE FROM refunds WHERE order_id > $B AND order_id <= $B + 9\"; }; ")
b.nt('만료 취소와 승인 알림이 같은 순간에 오자 주문이 엉켰다',
     '주문은 결제를 기다리는 동안 `PENDING` 입니다. 5분이 지나면 타이머가 `expire.sh` 로 주문을 취소하고 재고를 돌려놓고, 결제사의 승인 알림은 `approve.sh` 가 받아 `PAID` 로 바꿉니다. '
     '취소가 끝난 뒤에 온 승인은 환불 요청(`refunds` 표)을 남기도록 이미 되어 있습니다. 그런데 두 일이 **같은 순간에** 오면, 둘 다 "아직 PENDING" 을 읽고 각자 진행해 '
     '`PAID` 주문의 재고가 돌아오거나, `CANCELLED` 주문인데 환불 요청이 없는 일이 생깁니다.\n\n'
     f'- 지금 상태 확인: `{D2}/race.sh` (주문 하나에 두 스크립트를 동시에 돌리고 주문 상태·재고·환불 요청을 보여 줍니다. 몇 번 돌려 보세요)\n'
     f'- DB 는 `shop`(`orders`, `stock`, `refunds`)이고, 스크립트는 `{D2}/expire.sh`, `{D2}/approve.sh` 입니다.\n\n'
     '두 스크립트를 고쳐, 동시에 오든 차례로 오든 주문이 다음 둘 중 하나로만 끝나게 하세요.\n\n'
     '- `PAID`: 재고는 그대로, 환불 요청 없음\n'
     '- `CANCELLED`: 재고는 **한 번만** 돌아옴, 승인이 왔다면 환불 요청 한 건\n\n'
     '상태는 **`PENDING` 일 때만 바뀌게** 조건부 UPDATE 로 바꾸고, 그 UPDATE 가 실제로 바꾼 행 수로 뒤따르는 일을 정하세요. 바꾼 행 수는 같은 `mariadb` 실행 안에서 '
     '바로 다음에 `SELECT ROW_COUNT()` 로 읽습니다(예: `mariadb -N shop -e "UPDATE ...; SELECT ROW_COUNT()"`). `sleep 0.3` 줄은 지우지 마세요.',
     '두 연결이 같은 행을 동시에 UPDATE 하면, 뒤의 것은 앞의 것이 끝날 때까지 기다렸다가 바뀐 값으로 WHERE 를 다시 봅니다. '
     '바꾼 행 수가 1 인 쪽과 0 인 쪽이 각각 무엇을 해야 하는지 나눠 생각해 보세요. 앞에서 따로 읽는 SELECT 는 그 사이에 값이 바뀔 수 있습니다.',
     SOL2, S2,
     [chk('동시에 와도 주문 상태·재고·환불 요청이 서로 맞다',
          NEW + O2 + f'for i in 1 2 3 4 5 6 7 8; do mk $((B+i)) $((B % 5 + i)); done; '
          f'for i in 1 2 3 4 5 6 7 8; do {D2}/expire.sh $((B+i)) >/dev/null 2>&1 & {D2}/approve.sh $((B+i)) >/dev/null 2>&1 & done; wait; ok=1; '
          'for i in 1 2 3 4 5 6 7 8; do o=$((B+i)); s=$(st $o); q=$(sq $o); r=$(rf $o); '
          '{ [ "$s" = PAID ] && [ "$q" = 50 ] && [ "$r" = 0 ]; } || { [ "$s" = CANCELLED ] && [ "$q" = $((50 + B % 5 + i)) ] && [ "$r" = 1 ]; } || ok=0; done; rm2; [ $ok = 1 ]'),
      chk('취소된 뒤 온 승인은 환불 요청을 한 번 남긴다(그대로)',
          NEW + O2 + f'mk $((B+1)) 3; {D2}/expire.sh $((B+1)) >/dev/null 2>&1; {D2}/approve.sh $((B+1)) >/dev/null 2>&1; {D2}/approve.sh $((B+1)) >/dev/null 2>&1; '
          's=$(st $((B+1))); q=$(sq $((B+1))); r=$(rf $((B+1))); rm2; [ "$s" = CANCELLED ] && [ "$q" = 53 ] && [ "$r" = 1 ]'),
      chk('승인된 뒤 온 만료 타이머는 아무것도 하지 않는다(그대로)',
          NEW + O2 + f'mk $((B+1)) 4; {D2}/approve.sh $((B+1)) >/dev/null 2>&1; {D2}/expire.sh $((B+1)) >/dev/null 2>&1; '
          's=$(st $((B+1))); q=$(sq $((B+1))); r=$(rf $((B+1))); rm2; [ "$s" = PAID ] && [ "$q" = 50 ] && [ "$r" = 0 ]'),
      chk('두 스크립트의 느린 호출 흉내(sleep 0.3)가 남아 있다',
          f'grep -q "^sleep 0\\.3" {D2}/expire.sh && grep -q "^sleep 0\\.3" {D2}/approve.sh')])

# ---------------------------------------------------------------- 3 결과를 모르는 결제를 조회 결과로 정리
D3 = '/srv/lab/f3'
SETTLE3 = '''#!/bin/sh
# 결제 호출이 시간 초과로 끝나 결과를 모르는(UNKNOWN) 주문을 결제사 조회 결과로 정리한다.
# 사용: settle.sh 조회결과파일   (한 줄: "주문번호 결과", 결과는 APPROVED·DECLINED·NOT_FOUND·PROCESSING)
while read id r; do
  if [ "$r" = APPROVED ]; then
    mariadb paydb -e "UPDATE orders SET status = 'PAID' WHERE id = $id"
  else
    mariadb paydb -e "UPDATE orders SET status = 'CANCELLED' WHERE id = $id;
      UPDATE stock s JOIN orders o ON o.sku = s.sku SET s.qty = s.qty + o.qty WHERE o.id = $id"
  fi
done < "$1"
'''
SQL3 = ("DROP DATABASE IF EXISTS paydb; CREATE DATABASE paydb; USE paydb;\n"
        "CREATE TABLE orders (id INT PRIMARY KEY, sku INT NOT NULL, qty INT NOT NULL, status VARCHAR(10) NOT NULL) ENGINE=InnoDB;\n"
        "CREATE TABLE stock (sku INT PRIMARY KEY, qty INT NOT NULL) ENGINE=InnoDB;\n"
        "INSERT INTO stock VALUES (1, 40), (2, 25), (3, 60);\n"
        "INSERT INTO orders VALUES (501, 1, 2, 'UNKNOWN'), (502, 2, 1, 'UNKNOWN'), (503, 3, 3, 'UNKNOWN'), (504, 1, 1, 'UNKNOWN'), "
        "(505, 2, 2, 'PAID'), (506, 3, 1, 'CANCELLED'), (507, 1, 4, 'UNKNOWN');\n")
LOOKUP3 = '501 APPROVED\n502 DECLINED\n503 PROCESSING\n504 NOT_FOUND\n505 NOT_FOUND\n506 NOT_FOUND\n'
S3 = setup('f3', [('settle.sh', SETTLE3), ('lookup.txt', LOOKUP3)], SQL3)
SOL3 = f'''cd {D3}; cat lookup.txt; mariadb paydb -e "SELECT * FROM orders; SELECT * FROM stock"
cat > {D3}/settle.sh <<'EOF'
#!/bin/sh
# 결제 호출이 시간 초과로 끝나 결과를 모르는(UNKNOWN) 주문을 결제사 조회 결과로 정리한다.
# 사용: settle.sh 조회결과파일   (한 줄: "주문번호 결과", 결과는 APPROVED·DECLINED·NOT_FOUND·PROCESSING)
while read id r; do
  case "$r" in
    APPROVED)
      mariadb paydb -e "UPDATE orders SET status = 'PAID' WHERE id = $id AND status = 'UNKNOWN'" ;;
    DECLINED|NOT_FOUND)
      mariadb paydb -e "UPDATE orders SET status = 'CANCELLED' WHERE id = $id AND status = 'UNKNOWN';
        SET @n = ROW_COUNT();
        UPDATE stock s JOIN orders o ON o.sku = s.sku SET s.qty = s.qty + o.qty WHERE o.id = $id AND @n = 1" ;;
    *) ;;   # PROCESSING 등: 아직 모른다. 다음 조회 때 다시 본다
  esac
done < "$1"
EOF
./settle.sh lookup.txt; ./settle.sh lookup.txt
mariadb paydb -e "SELECT * FROM orders; SELECT * FROM stock"

# 시간 초과는 실패가 아니다. 조회 결과도 "아직 처리 중" 이면 모르는 것이니, 취소하지 말고 UNKNOWN 으로 두고 다시 조회한다
# 조회한 사이에 웹훅이 먼저 주문을 정했을 수 있다. UNKNOWN 일 때만 바꾸면 이미 정해진 주문을 뒤집지 않는다
# 같은 파일을 두 번 돌려도(작업 재시도) 두 번째는 0행을 바꾸므로 재고가 두 번 돌아오지 않는다'''
O3 = ("mk() { mariadb paydb -e \"INSERT INTO orders VALUES ($1, $1, $2, '$3'); INSERT INTO stock VALUES ($1, 20)\"; }; "
      "st() { mariadb -N paydb -e \"SELECT status FROM orders WHERE id = $1\"; }; "
      "sq() { mariadb -N paydb -e \"SELECT qty FROM stock WHERE sku = $1\"; }; "
      "rm3() { mariadb paydb -e \"DELETE FROM orders WHERE id > $B AND id <= $B + 9; DELETE FROM stock WHERE sku > $B AND sku <= $B + 9\"; rm -f /tmp/.f3_$B; }; "
      f"run() {{ {D3}/settle.sh /tmp/.f3_$B >/dev/null 2>&1; {D3}/settle.sh /tmp/.f3_$B >/dev/null 2>&1; }}; ")
b.nt('시간 초과로 결과를 모르는 결제를 결제사 조회 결과로 정리하기',
     '결제 호출이 시간 초과로 끝난 주문은 `UNKNOWN` 으로 남아 있고, 정리 작업이 결제사에 하나씩 조회한 결과를 파일로 받아 '
     f'`{D3}/settle.sh 파일` 로 반영합니다. 조회 결과는 `APPROVED`(결제됨), `DECLINED`(거절), `NOT_FOUND`(결제사에 요청이 닿지 않음), '
     '`PROCESSING`(결제사도 아직 처리 중) 넷입니다. 그런데 지금 `settle.sh` 는 승인이 아니면 모두 취소해 버리고, 주문의 지금 상태도 보지 않습니다. '
     '조회하는 사이 웹훅이 이미 `PAID` 로 정한 주문을 취소하거나, 이미 취소된 주문의 재고를 또 돌려놓습니다.\n\n'
     f'- 지금 상태 확인: `cd {D3}; cat lookup.txt; mariadb paydb -e "SELECT * FROM orders; SELECT * FROM stock"` (DB `paydb`, 주문 하나의 재고는 `stock.qty` 에 `orders.qty` 만큼 돌아옵니다. '
     '다시 해 보려면 이 문제를 다시 시작하세요)\n\n'
     '`settle.sh` 를 고쳐 다음을 지키게 하세요.\n\n'
     '- `APPROVED` → `PAID`, `DECLINED`·`NOT_FOUND` → `CANCELLED` 로 바꾸고 재고를 돌려놓습니다.\n'
     '- `PROCESSING` 은 아직 모르는 것이니 그대로 `UNKNOWN` 으로 둡니다.\n'
     '- 주문이 **아직 `UNKNOWN` 일 때만** 바꿉니다. 이미 `PAID`·`CANCELLED` 인 주문은 조회 결과가 무엇이든 그대로 두고, 재고도 건드리지 않습니다.\n'
     '- 같은 파일로 두 번 돌려도 결과가 같아야 합니다(재고가 두 번 돌아오지 않음). 파일에 DB 에 없는 주문번호가 있어도 다른 줄은 처리합니다.\n\n'
     '채점은 처음 보는 주문번호로 주문과 조회 결과 파일을 만들어 `settle.sh` 를 두 번 돌려 봅니다.',
     '결과별로 할 일을 `case "$r" in APPROVED) ... ;; DECLINED|NOT_FOUND) ... ;; esac` 처럼 나누면 나머지(`PROCESSING`)는 저절로 아무 일도 하지 않습니다. '
     '"UNKNOWN 일 때만" 과 "재고는 한 번만" 은 앞 문제의 조건부 UPDATE 와 바꾼 행 수로 함께 해결됩니다. '
     '한 번의 `mariadb -e` 안에서는 `SET @n = ROW_COUNT();` 로 담아 두었다가 다음 UPDATE 의 조건에 쓸 수 있습니다.',
     SOL3, S3,
     [chk('승인·거절·요청 없음 결과대로 확정·취소하고 재고는 한 번만 돌아온다',
          NEW + O3 + "mk $((B+1)) 2 UNKNOWN; mk $((B+2)) 3 UNKNOWN; mk $((B+3)) 4 UNKNOWN; "
          'printf "%s NOT_FOUND\\n%s APPROVED\\n%s DECLINED\\n%s APPROVED\\n" $((B+3)) $((B+1)) $((B+2)) $((B+8)) > /tmp/.f3_$B; run; '
          'r="$(st $((B+1))) $(sq $((B+1))) $(st $((B+2))) $(sq $((B+2))) $(st $((B+3))) $(sq $((B+3)))"; rm3; [ "$r" = "PAID 20 CANCELLED 23 CANCELLED 24" ]'),
      chk('처리 중이거나 조회 결과가 없는 주문은 그대로 둔다',
          NEW + O3 + "mk $((B+1)) 2 UNKNOWN; mk $((B+2)) 3 UNKNOWN; mk $((B+3)) 1 UNKNOWN; "
          'printf "%s PROCESSING\\n%s DECLINED\\n" $((B+1)) $((B+3)) > /tmp/.f3_$B; run; '
          'r="$(st $((B+1))) $(sq $((B+1))) $(st $((B+2))) $(sq $((B+2))) $(st $((B+3))) $(sq $((B+3)))"; rm3; [ "$r" = "UNKNOWN 20 UNKNOWN 20 CANCELLED 21" ]'),
      chk('이미 정해진 주문은 조회 결과로 바꾸지 않는다',
          NEW + O3 + "mk $((B+1)) 2 PAID; mk $((B+2)) 3 CANCELLED; mk $((B+3)) 5 PAID; "
          'printf "%s DECLINED\\n%s NOT_FOUND\\n%s NOT_FOUND\\n" $((B+1)) $((B+2)) $((B+3)) > /tmp/.f3_$B; run; '
          'r="$(st $((B+1))) $(sq $((B+1))) $(st $((B+2))) $(sq $((B+2))) $(st $((B+3))) $(sq $((B+3)))"; rm3; [ "$r" = "PAID 20 CANCELLED 20 PAID 20" ]')])

# ---------------------------------------------------------------- 4 단계 기록으로 이어 가기
D4 = '/srv/lab/f4'
SVC4 = '''#!/bin/sh
# 다른 서비스 호출 흉내. 사용: svc.sh 단계 흐름번호   (reserve = 재고 잡기, charge = 결제, ship = 배송 요청)
# 부를 때마다 실제 일이 한 번 일어난다(결제를 두 번 부르면 두 번 결제된다). 부른 기록은 saga.calls 에 남는다.
mariadb saga -e "INSERT INTO calls (flow_id, step) VALUES ($2, '$1')"
'''
RUN4 = f'''#!/bin/sh
# 흐름 하나를 처음부터 진행한다. 사용: run.sh 흐름번호
D={D4}
for s in reserve charge ship; do
  $D/svc.sh $s $1 || exit 1
  mariadb saga -e "INSERT INTO steps (flow_id, step) VALUES ($1, '$s')"   # 끝낸 단계를 기록
done
mariadb saga -e "UPDATE flows SET status = 'DONE' WHERE id = $1"
'''
RESUME4 = f'''#!/bin/sh
# 지휘 서버가 다시 뜬 뒤, 멈춘 흐름을 이어 간다. 사용: resume.sh 흐름번호
exec {D4}/run.sh "$1"
'''
SQL4 = ("DROP DATABASE IF EXISTS saga; CREATE DATABASE saga; USE saga;\n"
        "CREATE TABLE flows (id INT PRIMARY KEY, status VARCHAR(10) NOT NULL) ENGINE=InnoDB;\n"
        "CREATE TABLE steps (flow_id INT NOT NULL, step VARCHAR(10) NOT NULL, done_at DATETIME NOT NULL DEFAULT NOW(), PRIMARY KEY (flow_id, step)) ENGINE=InnoDB;\n"
        "CREATE TABLE calls (n INT AUTO_INCREMENT PRIMARY KEY, flow_id INT NOT NULL, step VARCHAR(10) NOT NULL) ENGINE=InnoDB;\n"
        "INSERT INTO flows VALUES (31, 'RUNNING'), (32, 'RUNNING'), (33, 'DONE');\n"
        "INSERT INTO steps (flow_id, step) VALUES (31, 'reserve'), (32, 'reserve'), (32, 'charge'), (33, 'reserve'), (33, 'charge'), (33, 'ship');\n"
        "INSERT INTO calls (flow_id, step) VALUES (31, 'reserve'), (32, 'reserve'), (32, 'charge'), (33, 'reserve'), (33, 'charge'), (33, 'ship');\n")
S4 = setup('f4', [('svc.sh', SVC4), ('run.sh', RUN4), ('resume.sh', RESUME4)], SQL4) + f"; md5sum {D4}/svc.sh > /var/tmp/.lab_f4_md5"
SOL4 = f'''cd {D4}; mariadb saga -e "SELECT * FROM flows; SELECT flow_id, step FROM steps ORDER BY flow_id, done_at"
cat > {D4}/resume.sh <<'EOF'
#!/bin/sh
# 지휘 서버가 다시 뜬 뒤, 멈춘 흐름을 이어 간다. 사용: resume.sh 흐름번호
D={D4}
st=$(mariadb -N saga -e "SELECT status FROM flows WHERE id = $1")
[ "$st" = RUNNING ] || exit 0
for s in reserve charge ship; do
  n=$(mariadb -N saga -e "SELECT COUNT(*) FROM steps WHERE flow_id = $1 AND step = '$s'")
  [ "$n" = 1 ] && continue                    # 기록에 있는 단계는 이미 끝났다
  $D/svc.sh $s $1 || exit 1
  mariadb saga -e "INSERT INTO steps (flow_id, step) VALUES ($1, '$s')"
done
mariadb saga -e "UPDATE flows SET status = 'DONE' WHERE id = $1"
EOF
for f in 31 32 33; do ./resume.sh $f; done
mariadb saga -e "SELECT * FROM flows; SELECT flow_id, step FROM calls ORDER BY n"

# 진행 위치를 메모리가 아니라 DB 에 남겨 두면, 다시 뜬 서버는 기록을 읽고 "끝난 단계 다음" 부터 이어 갈 수 있다
# 처음부터 다시 돌리면 재고 잡기·결제 같은 단계가 두 번 일어난다
# 서비스를 부른 직후 기록하기 전에 죽으면 그 단계는 기록에 없어 한 번 더 불린다. 그래서 각 서비스는 같은 흐름번호로 두 번 불려도 한 번만 일하게(멱등) 만들어 둔다'''
O4 = ("mk() { mariadb saga -e \"INSERT INTO flows VALUES ($1, '$2')\"; shift 2; for s in \"$@\"; do mariadb saga -e \"INSERT INTO steps (flow_id, step) VALUES ($f, '$s')\"; done; }; "
      "cl() { mariadb -N saga -e \"SELECT GROUP_CONCAT(step ORDER BY n SEPARATOR ',') FROM calls WHERE flow_id = $1\"; }; "
      "fs() { mariadb -N saga -e \"SELECT CONCAT(status, ':', (SELECT COUNT(*) FROM steps WHERE flow_id = $1)) FROM flows WHERE id = $1\"; }; "
      "rm4() { mariadb saga -e \"DELETE FROM flows WHERE id > $B AND id <= $B + 9; DELETE FROM steps WHERE flow_id > $B AND flow_id <= $B + 9; DELETE FROM calls WHERE flow_id > $B AND flow_id <= $B + 9\"; }; ")
b.nt('다시 뜬 지휘 서버가 멈춘 흐름을 처음부터 다시 돌려 결제가 두 번 됐다',
     '주문 흐름은 `reserve`(재고 잡기) → `charge`(결제) → `ship`(배송 요청) 순서로 서비스를 부르고, 단계를 끝낼 때마다 `saga.steps` 표에 기록합니다. '
     f'모두 끝나면 `saga.flows` 의 상태가 `DONE` 이 됩니다(`{D4}/run.sh`). 배포로 지휘 서버가 다시 뜨면 `RUNNING` 흐름마다 `{D4}/resume.sh 흐름번호` 를 부르는데, '
     '지금은 흐름을 **처음부터** 다시 돌려, 이미 끝난 재고 잡기와 결제를 또 부릅니다(서비스를 부른 기록은 `saga.calls`).\n\n'
     f'- 지금 상태 확인: `cd {D4}; mariadb saga -e "SELECT * FROM flows; SELECT flow_id, step FROM steps"`, '
     '`./resume.sh 32; mariadb saga -e "SELECT flow_id, step FROM calls ORDER BY n"` (32 는 결제까지 끝났는데 결제를 또 부릅니다. 다시 해 보려면 이 문제를 다시 시작하세요)\n\n'
     '`resume.sh` 를 고쳐 다음을 지키게 하세요. `svc.sh` 는 고치지 않습니다.\n\n'
     '- `steps` 에 기록된 단계는 건너뛰고, 기록이 없는 단계만 정해진 순서대로 부르고 기록합니다. 다 끝나면 `DONE` 으로 바꿉니다.\n'
     '- 세 단계가 모두 기록돼 있는데 `RUNNING` 인 흐름(마지막 표시 직전에 멈춤)은 아무 서비스도 부르지 않고 `DONE` 으로만 바꿉니다.\n'
     '- 이미 `DONE` 인 흐름은 아무것도 하지 않습니다.\n\n'
     '채점은 처음 보는 흐름번호로 여러 단계에서 멈춘 흐름을 만들어 `resume.sh` 를 부르고, `calls` 에 남은 호출과 순서를 봅니다.',
     '단계 목록을 지금처럼 차례로 돌되, 단계마다 `steps` 에 그 흐름·단계의 행이 있는지 먼저 세어 보고 있으면 `continue` 로 넘어가세요. '
     '흐름의 지금 상태도 맨 앞에서 한 번 읽어 두면 끝난 흐름을 걸러 낼 수 있습니다.',
     SOL4, S4,
     [chk('멈춘 단계부터 남은 단계만 순서대로 부른다',
          NEW + O4 + f'f=$((B+1)); mk $f RUNNING; f=$((B+2)); mk $f RUNNING reserve; f=$((B+3)); mk $f RUNNING reserve charge; '
          f'for f in $((B+1)) $((B+2)) $((B+3)); do {D4}/resume.sh $f >/dev/null 2>&1; done; '
          'r="$(cl $((B+1))) $(cl $((B+2))) $(cl $((B+3))) $(fs $((B+1))) $(fs $((B+2))) $(fs $((B+3)))"; rm4; '
          '[ "$r" = "reserve,charge,ship charge,ship ship DONE:3 DONE:3 DONE:3" ]'),
      chk('단계가 다 끝난 흐름은 서비스를 부르지 않고 끝 표시만 한다',
          NEW + O4 + f'f=$((B+1)); mk $f RUNNING reserve charge ship; f=$((B+2)); mk $f DONE reserve charge ship; '
          f'{D4}/resume.sh $((B+1)) >/dev/null 2>&1; {D4}/resume.sh $((B+2)) >/dev/null 2>&1; '
          'r="[$(cl $((B+1)))] [$(cl $((B+2)))] $(fs $((B+1))) $(fs $((B+2)))"; rm4; [ "$r" = "[NULL] [NULL] DONE:3 DONE:3" ]'),
      chk('svc.sh 는 그대로다', 'md5sum -c --quiet /var/tmp/.lab_f4_md5 >/dev/null 2>&1')])

# ---------------------------------------------------------------- 퀴즈
b.choice('조건부 UPDATE 가 0행을 바꿨다',
         '2번 실습처럼 승인 알림이 `UPDATE orders SET status = \'PAID\' WHERE id = 7 AND status = \'PENDING\'` 을 실행했는데, 바꾼 행 수(`ROW_COUNT()`)가 0 이었습니다. '
         '주문 7 은 `orders` 표에 있습니다. 이것이 알려 주는 것은?',
         '0행이라는 것은 WHERE 에 맞는 행이 없었다는 뜻입니다. 주문이 있는데 맞지 않았다면 어느 조건이 어긋났을까요?',
         ['다른 쪽이 먼저 주문 상태를 정했다. 지금 상태를 읽고 그에 맞게 마무리한다',
          'UPDATE 가 잠금을 기다리다 실패했다. 같은 UPDATE 를 1을 받을 때까지 다시 실행한다',
          '같은 값으로 바꾸려 해서 0행으로 보인 것이다. 주문은 이미 `PAID` 로 바뀌어 있다',
          '`ROW_COUNT()` 는 다음 문장이 끝나야 값이 정해진다. 잠시 뒤 다시 읽으면 1 이 된다'], 0,
         '주문이 있는데 0행을 바꿨다면 `status = \'PENDING\'` 조건이 맞지 않은 것, 곧 다른 쪽(만료 타이머)이 먼저 상태를 정한 것입니다. '
         '그래서 진 쪽은 지금 상태를 읽어, 취소로 정해졌으면 환불 요청을 남기는 식으로 마무리합니다. 잠금 대기 시간 초과는 0행이 아니라 오류로 끝나고, '
         '같은 조건으로 다시 실행해도 이미 PENDING 이 아니니 계속 0행입니다. 상태가 이미 PAID 였을 수도 있지만 CANCELLED 일 수도 있어 단정할 수 없습니다. '
         '`ROW_COUNT()` 는 바로 앞 문장이 끝난 직후의 값입니다.')
b.fill('결제사 조회 결과로 결제 확정하기',
       '3번 실습처럼 결제사 조회 결과가 `APPROVED` 인 주문 501 을 확정합니다. 조회하는 사이 다른 쪽이 이미 정한 주문은 건드리지 않게 빈칸을 채우세요.',
       '시간 초과로 결과를 모르는 주문이 어떤 상태로 남아 있었는지 떠올려 보세요.',
       "UPDATE orders SET status = 'PAID' WHERE id = 501 AND status = {0};",
       ["'UNKNOWN'", "'PAID'", "'CANCELLED'", "'PROCESSING'"], [0],
       '결과를 모르는 주문은 `UNKNOWN` 으로 남아 있습니다. `UNKNOWN` 일 때만 바꾸면, 조회하는 사이 웹훅이 이미 `PAID` 로 바꿨거나 다른 작업이 취소한 주문은 0행으로 그대로 남습니다. '
       '`PROCESSING` 은 결제사가 돌려준 조회 결과일 뿐 우리 주문의 상태 값이 아닙니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import plain
plain(b, {
    1: '''mariadb flow -e "SELECT id, status, step, updated_at, NOW() FROM saga WHERE status = 'RUNNING' ORDER BY updated_at"

# 마지막으로 바뀐 지 오래된 흐름만 고른다. 보통 단계는 10분, 입금을 기다리는 단계(WAIT_DEPOSIT)는 1일이다
```edit /srv/lab/f1/stuck.sh
 # 다시 뜬 지휘 서버가 이어 가거나 정리할 흐름 목록. 출력: "번호<탭>단계" 를 번호 순으로 한 줄씩
-mariadb -N flow -e "SELECT id, step FROM saga WHERE status = 'RUNNING' ORDER BY id"
+mariadb -N flow -e "SELECT id, step FROM saga WHERE status = 'RUNNING' AND (
+  (step <> 'WAIT_DEPOSIT' AND updated_at < NOW() - INTERVAL 10 MINUTE) OR
+  (step = 'WAIT_DEPOSIT' AND updated_at < NOW() - INTERVAL 1 DAY)) ORDER BY id"
```

/srv/lab/f1/stuck.sh

# 지금 진행 중인 흐름도 RUNNING 이다. 마지막으로 바뀐 시각(updated_at)이 오래된 것만 "멈춘" 흐름이다
# 단계마다 정상으로 머무는 시간이 다르면 기준도 다르게 둔다. 입금을 기다리는 단계를 10분 기준으로 정리하면 멀쩡한 주문을 취소한다
# 시각 비교는 DB 의 NOW() 로 한다. 저장한 시각과 같은 시계라 서버 사이 시계 차이가 끼지 않는다''',
    2: '''/srv/lab/f2/race.sh    # 주문은 한쪽 상태인데, 재고는 돌아오고 환불 요청은 없다

# UPDATE 에 "아직 PENDING 일 때만" 이라는 조건을 붙이고, 실제로 바꿨을 때만(ROW_COUNT 가 1) 재고를 돌려놓는다
```edit /srv/lab/f2/expire.sh
 # 결제를 5분 넘게 기다린 주문을 취소하고 재고를 돌려놓는다. 사용: expire.sh 주문번호 (타이머가 부른다)
-st=$(mariadb -N shop -e "SELECT status FROM orders WHERE id = $1")
-[ "$st" = PENDING ] || exit 0
 sleep 0.3   # 다른 서비스 호출 흉내(지우지 마세요)
-mariadb shop -e "UPDATE orders SET status = 'CANCELLED' WHERE id = $1;
-  UPDATE stock s JOIN orders o ON o.sku = s.sku SET s.qty = s.qty + o.qty WHERE o.id = $1"
+mariadb shop -e "UPDATE orders SET status = 'CANCELLED' WHERE id = $1 AND status = 'PENDING';
+  SET @n = ROW_COUNT();
+  UPDATE stock s JOIN orders o ON o.sku = s.sku SET s.qty = s.qty + o.qty WHERE o.id = $1 AND @n = 1"
```

# 승인도 "아직 PENDING 일 때만" 바꿔 본다. 못 바꿨으면 이미 취소된 것인지 보고 환불 요청을 남긴다
```edit /srv/lab/f2/approve.sh
 # 결제사의 승인 알림(웹훅)을 받는다. 사용: approve.sh 주문번호
+sleep 0.3   # 승인 내용 검증 흉내(지우지 마세요)
+n=$(mariadb -N shop -e "UPDATE orders SET status = 'PAID' WHERE id = $1 AND status = 'PENDING'; SELECT ROW_COUNT()")
+[ "$n" = 1 ] && exit 0
+# 바꾸지 못했다 = 이미 누군가 정했다. 취소로 정해졌으면 받은 돈을 돌려준다
 st=$(mariadb -N shop -e "SELECT status FROM orders WHERE id = $1")
-if [ "$st" = CANCELLED ]; then
-  # 이미 취소한 주문에 온 승인: 결제를 돌려줘야 한다(환불 작업이 refunds 표를 보고 처리)
-  mariadb shop -e "INSERT IGNORE INTO refunds (order_id) VALUES ($1)"
-  exit 0
-fi
-sleep 0.3   # 승인 내용 검증 흉내(지우지 마세요)
-mariadb shop -e "UPDATE orders SET status = 'PAID' WHERE id = $1"
+[ "$st" = CANCELLED ] && mariadb shop -e "INSERT IGNORE INTO refunds (order_id) VALUES ($1)"
+exit 0
```

for i in 1 2 3; do /srv/lab/f2/race.sh; done

# 읽고(SELECT) 확인한 뒤 바꾸면(UPDATE), 그 사이에 다른 쪽도 같은 것을 읽고 확인한다. 둘 다 "아직 PENDING" 을 보고 각자 행동한다
# "PENDING 일 때만 바꿔라" 를 UPDATE 의 WHERE 에 넣으면, 행 잠금 때문에 둘 중 하나만 1행을 바꾸고 나머지는 0행을 바꾼다
# 바뀐 행 수(ROW_COUNT)로 이긴 쪽만 뒤따르는 일(재고 돌려놓기)을 하고, 진 쪽은 상태를 다시 읽어 맞는 마무리(환불)를 한다''',
    3: '''cd /srv/lab/f3; cat lookup.txt; mariadb paydb -e "SELECT * FROM orders; SELECT * FROM stock"

# 결과를 셋으로 나눈다: 승인, 확실한 실패(DECLINED, NOT_FOUND), 아직 모름(그대로 둔다). 바꿀 때는 아직 UNKNOWN 인 주문만 바꿔서 두 번 돌려도 재고가 또 늘지 않게 한다
```edit /srv/lab/f3/settle.sh
 while read id r; do
-  if [ "$r" = APPROVED ]; then
-    mariadb paydb -e "UPDATE orders SET status = 'PAID' WHERE id = $id"
-  else
-    mariadb paydb -e "UPDATE orders SET status = 'CANCELLED' WHERE id = $id;
-      UPDATE stock s JOIN orders o ON o.sku = s.sku SET s.qty = s.qty + o.qty WHERE o.id = $id"
-  fi
+  case "$r" in
+    APPROVED)
+      mariadb paydb -e "UPDATE orders SET status = 'PAID' WHERE id = $id AND status = 'UNKNOWN'" ;;
+    DECLINED|NOT_FOUND)
+      mariadb paydb -e "UPDATE orders SET status = 'CANCELLED' WHERE id = $id AND status = 'UNKNOWN';
+        SET @n = ROW_COUNT();
+        UPDATE stock s JOIN orders o ON o.sku = s.sku SET s.qty = s.qty + o.qty WHERE o.id = $id AND @n = 1" ;;
+    *) ;;   # PROCESSING 등: 아직 모른다. 다음 조회 때 다시 본다
+  esac
 done < "$1"
```

cd /srv/lab/f3 && ./settle.sh lookup.txt; ./settle.sh lookup.txt
mariadb paydb -e "SELECT * FROM orders; SELECT * FROM stock"

# 시간 초과는 실패가 아니다. 조회 결과도 "아직 처리 중" 이면 모르는 것이니, 취소하지 말고 UNKNOWN 으로 두고 다시 조회한다
# 조회한 사이에 웹훅이 먼저 주문을 정했을 수 있다. UNKNOWN 일 때만 바꾸면 이미 정해진 주문을 뒤집지 않는다
# 같은 파일을 두 번 돌려도(작업 재시도) 두 번째는 0행을 바꾸므로 재고가 두 번 돌아오지 않는다'''
})

# 뼈대에서 핵심 줄만 채우기 (skel_sol.py)
from skel_sol import skel
skel(b, {
    4: dict(file='/srv/lab/f4/resume.sh', runs=['cd /srv/lab/f4 && for f in 31 32 33; do ./resume.sh $f; done', 'mariadb saga -e "SELECT * FROM flows; SELECT flow_id, step FROM calls ORDER BY n"'], buttons=['mariadb saga -e "SELECT * FROM flows; SELECT flow_id, step FROM steps; SELECT flow_id, step FROM calls ORDER BY n"'], code=r'''
#!/bin/sh
# 지휘 서버가 다시 뜬 뒤, 멈춘 흐름을 이어 간다. 사용: resume.sh 흐름번호
D=/srv/lab/f4
#[ saga.flows 에서 이 흐름의 status 를 읽어, RUNNING 이 아니면 아무것도 하지 않고 끝낸다
st=$(mariadb -N saga -e "SELECT status FROM flows WHERE id = $1")
[ "$st" = RUNNING ] || exit 0
#]
for s in reserve charge ship; do
  #[ saga.steps 에 이 흐름(flow_id)과 이 단계(step)의 행이 있으면 continue 로 넘어간다
  #> 기록에 있는 단계는 이미 끝났다. 다시 부르면 결제가 두 번 된다
  n=$(mariadb -N saga -e "SELECT COUNT(*) FROM steps WHERE flow_id = $1 AND step = '$s'")
  [ "$n" -gt 0 ] && continue
  #]
  $D/svc.sh $s $1 || exit 1
  mariadb saga -e "INSERT INTO steps (flow_id, step) VALUES ($1, '$s')"   # 끝낸 단계를 기록
done
mariadb saga -e "UPDATE flows SET status = 'DONE' WHERE id = $1"
'''),
})

if __name__ == '__main__':
    preview(b)
