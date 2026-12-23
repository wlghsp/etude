import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1128: 시스템 설계 단원 89(알림과 이벤트 전달) 실습 3 — 1074 뒤에 둔다. 실습 4개(퀴즈 없음).
# 근거: 2026-12-15 Jiho "작업 계속 진행하자", "병렬로 에이전트 돌려서 작업량을 늘려줘"(코디네이터 전달). 단원 89 는 실습 28%(871·1074).
# 비교한 세트: 869(아웃박스·두 번 보냄·늦게 온 이벤트·좋아요 200개·수신 거부 퀴즈), 870(없는 토큰·꺼진 휴대폰·광고 뒤 인증 번호·
#   현지 시각 10시 광고·세 서비스가 받는 이벤트·묶어 보내기 퀴즈), 871(아웃박스·이벤트 번호로 순서·수신 거부, 셸 앱),
#   1074(Redis: BRPOP 우선순위·Unregistered 토큰 지우기·Stream 이어 받기·좋아요 10분 묶음), 1085(하루 한 번 요약 메일),
#   1053(시각이 된 재시도 옮기기), 787·788·836(서킷 브레이커·타임아웃, 단원 80), 865(고정 창·미끄러지는 창, 단원 87),
#   560·793(CONVERT_TZ 기능 자체, MariaDB 운영). 겹치지 않게:
#   1 푸시가 닿지 않은 인증 번호만 30초 뒤 문자로(도착 확인 표, 만료, 몇 번 돌아도 한 번만),
#   2 광고를 받는 사람 현지 시각 8시~21시 전에만(870:4 퀴즈의 실습, 30분 단위 시간대 포함),
#   3 밀린 배송 상태 알림은 주문마다 가장 늦은 상태 하나만 남기기(접기, 판매자 메시지는 남김, 번호 순서 ≠ 도착 순서),
#   4 최근 5번 연달아 실패한 고객사 웹훅 주소 끄기(회복한 주소·시도가 적은 주소는 그대로, 시각 순서로 판단)를 다룬다.
#   "하루 몇 번까지" 빈도 제한은 865 의 고정 창/미끄러지는 창과 같은 개념이라 넣지 않았다.
# 샌드박스 linux-db(MariaDB 10.6 은 DBUP 으로 띄움, python3, dash). 데이터는 실행마다 무작위, 기대값은 /var/tmp/.lab_* (위협 모델 안).

def put(path, text):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"

def setup(schema, py='', files=()):
    s = ("umask 022; " + DBUP + "; rm -rf /srv/notify /var/tmp/.lab_*; mkdir -p /srv/notify; "
         f"mariadb -e 'DROP DATABASE IF EXISTS notify; CREATE DATABASE notify CHARACTER SET utf8mb4; USE notify; {schema}'")
    for n, x in files:
        s += ' && ' + put(f'/srv/notify/{n}', x) + f' && chmod +x /srv/notify/{n}'
    if py:
        s += (' && ' + put('/var/tmp/.g.py', py) + ' && python3 /var/tmp/.g.py > /var/tmp/.g.sql && mariadb notify < /var/tmp/.g.sql; '
              'rc=$?; rm -f /var/tmp/.g.py /var/tmp/.g.sql; [ $rc = 0 ]')
    return s

b = SetBuilder(1128, '알림 전달 실습 3: 닿지 않은 인증 번호는 문자로, 받는 사람 현지 시각의 광고 시간, 밀린 배송 알림 접기, 계속 실패하는 웹훅 끄기',
               '진짜 MariaDB 에 쌓인 발송 기록으로 알림 운영 문제를 고칩니다. 푸시가 닿지 않은 인증 번호만 문자로 한 번 다시 보내고, '
               '광고는 받는 사람의 현지 시각으로 밤을 피하고, 밀려 있던 배송 상태 알림은 주문마다 가장 늦은 것 하나로 접고, '
               '고객사 웹훅 주소 가운데 최근 계속 실패만 하는 곳을 골라 끕니다.',
               'linux-db', '시스템 설계', 89, 0, '🔔',
               [{"title": "MariaDB: CONVERT_TZ", "url": "https://mariadb.com/kb/en/convert_tz/"},
                {"title": "MariaDB: ROW_NUMBER", "url": "https://mariadb.com/kb/en/row_number/"},
                {"title": "MariaDB: DELETE (여러 표)", "url": "https://mariadb.com/kb/en/delete/"},
                {"title": "Firebase: collapsible messages", "url": "https://firebase.google.com/docs/cloud-messaging/concept-options#collapsible_and_non-collapsible_messages"}], 1128)
b.use_case = '인증 번호가 안 닿거나, 광고가 새벽에 가거나, 밀린 알림이 한꺼번에 울리거나, 죽은 웹훅 주소로 계속 보낼 때 발송 기록을 SQL 로 보고 고칠 수 있어요.'

# ---------------------------------------------------------------- 1 닿지 않은 인증 번호만 문자로
FALLBACK = '''#!/bin/sh
# 10초마다 cron 이 부른다. 푸시로 보낸 인증 번호가 30초 안에 휴대폰에 닿지 않았으면 문자로 다시 보낸다.
# 휴대폰 앱은 푸시를 받으면 push_receipt 에 도착 확인을 남긴다. 문자 발송기는 sms_outbox 에 들어온 줄을 보낸다.
mariadb notify -e "
INSERT INTO sms_outbox (push_id, user_id, body, created_at)
SELECT id, user_id, body, NOW() FROM push_sent
WHERE kind = 'auth' AND sent_at < NOW() - INTERVAL 30 SECOND"
'''
SCHEMA1 = ("CREATE TABLE push_sent (id INT AUTO_INCREMENT PRIMARY KEY, user_id INT, kind VARCHAR(10), body VARCHAR(60), sent_at DATETIME); "
           "CREATE TABLE push_receipt (push_id INT PRIMARY KEY, received_at DATETIME); "
           "CREATE TABLE sms_outbox (id INT AUTO_INCREMENT PRIMARY KEY, push_id INT, user_id INT, body VARCHAR(60), created_at DATETIME)")
# 무리: 0 닿지 않음(문자 대상) 1 닿음 2 막 보냄 3 만료 4 광고. 기대값 파일에 "push_id 본문" 을 남긴다
GEN1 = r'''import random
n = random.randint(24, 36)
cats = [0, 1, 2, 3, 4] + [random.choice([0, 0, 1, 1, 2, 3, 4]) for _ in range(n - 5)]
random.shuffle(cats)
exp = []
for i, c in enumerate(cats, 1):
    u = random.randint(100, 999)
    age = {0: random.randint(45, 150), 1: random.randint(45, 150), 2: random.randint(0, 12), 3: random.randint(200, 400), 4: random.randint(45, 150)}[c]
    kind = 'ad' if c == 4 else 'auth'
    body = ('[쇼핑] 오늘만 할인' if c == 4 else '인증 번호 %06d' % random.randint(0, 999999))
    print("INSERT INTO push_sent (id, user_id, kind, body, sent_at) VALUES (%d, %d, '%s', '%s', NOW() - INTERVAL %d SECOND);" % (i, u, kind, body, age))
    if c == 1:
        print("INSERT INTO push_receipt (push_id, received_at) VALUES (%d, NOW() - INTERVAL %d SECOND);" % (i, age - random.randint(1, 5)))
    if c == 0:
        exp.append('%d %s' % (i, body))
open('/var/tmp/.lab_sms', 'w').write('\n'.join(exp) + '\n')
'''
# 채점: 표를 비우고 새 무리를 넣은 뒤 학습자의 fallback.sh 를 부른다
RESET1 = ("mariadb notify -e 'DELETE FROM sms_outbox; DELETE FROM push_receipt; DELETE FROM push_sent' && "
          + put('/var/tmp/.g1.py', GEN1) + " && python3 /var/tmp/.g1.py > /var/tmp/.g1.sql && mariadb notify < /var/tmp/.g1.sql || exit 1; rm -f /var/tmp/.g1.py /var/tmp/.g1.sql; ")
GOT1 = 'mariadb -N notify -e "SELECT push_id, body FROM sms_outbox ORDER BY push_id" 2>/dev/null | tr "\\t" " "'
b.nt('푸시가 닿지 않은 인증 번호만 30초 뒤 문자로',
     '로그인 인증 번호는 먼저 푸시로 보내고(`notify.push_sent`), 휴대폰 앱이 받으면 도착 확인을 `notify.push_receipt` 에 남깁니다. '
     '`/srv/notify/fallback.sh` 는 10초마다 돌며 **30초 안에 닿지 않은 인증 번호**를 문자 발송 표 `notify.sms_outbox` 에 넣습니다. 그런데 문자 비용이 푸시 실패율에 비해 너무 많이 나옵니다.\n\n'
     '`fallback.sh` 를 고쳐서 다음을 지키게 하세요.\n\n'
     '- 인증 번호(`kind = \'auth\'`) 가운데 보낸 지 30초가 지났고 **도착 확인이 없는** 것만 문자로 보낸다\n'
     '- 보낸 지 3분이 지난 인증 번호는 이미 만료되었으니 보내지 않는다\n'
     '- 스크립트가 몇 번 돌아도 푸시 하나에 문자는 **한 번만** 들어간다\n\n'
     '`sms_outbox` 에 넣는 값(`push_id`, `user_id`, 본문)의 모양은 그대로 둡니다. 확인할 때는 스크립트를 두세 번 돌려 `sms_outbox` 를 보세요.',
     '도착 확인이 "없는" 것은 `NOT EXISTS (SELECT 1 FROM push_receipt r WHERE r.push_id = p.id)` 로 고릅니다. 만료는 `sent_at >= NOW() - INTERVAL 3 MINUTE` 입니다. '
     '이미 문자를 넣은 푸시도 `NOT EXISTS` 로 빼거나, `sms_outbox.push_id` 에 유일 인덱스를 걸고 `INSERT IGNORE` 를 씁니다.',
     "mariadb notify -e 'SELECT kind, COUNT(*) FROM push_sent GROUP BY kind; SELECT COUNT(*) FROM push_receipt'\n"
     "cat > /srv/notify/fallback.sh <<'EOF'\n#!/bin/sh\nmariadb notify -e \"\n"
     "INSERT IGNORE INTO sms_outbox (push_id, user_id, body, created_at)\n"
     "SELECT p.id, p.user_id, p.body, NOW() FROM push_sent p\n"
     "WHERE p.kind = 'auth'\n  AND p.sent_at <  NOW() - INTERVAL 30 SECOND\n  AND p.sent_at >= NOW() - INTERVAL 3 MINUTE\n"
     "  AND NOT EXISTS (SELECT 1 FROM push_receipt r WHERE r.push_id = p.id)\"\nEOF\n"
     "mariadb notify -e 'DELETE FROM sms_outbox; ALTER TABLE sms_outbox ADD UNIQUE KEY uq_push (push_id)'\n"
     "/srv/notify/fallback.sh; /srv/notify/fallback.sh\n"
     "mariadb notify -e 'SELECT push_id, COUNT(*) FROM sms_outbox GROUP BY push_id HAVING COUNT(*) > 1; SELECT COUNT(*) FROM sms_outbox'\n\n"
     "# 푸시는 닿았는지 보내는 쪽이 알 수 없어, 앱이 받았다고 알려 주는 도착 확인을 따로 받아야 '닿지 않은 것만' 고를 수 있다\n"
     "# 문자는 비싸니 만료된 인증 번호는 보내지 않는다. 같은 줄이 두 번 들어가지 않게 하는 것은 NOT EXISTS 보다 유일 인덱스가 안전하다\n"
     "# (스크립트 두 개가 동시에 돌아도 DB 가 막아 준다)",
     setup(SCHEMA1, GEN1, [('fallback.sh', FALLBACK)]),
     [chk('닿지 않았고 만료되지 않은 인증 번호만 문자로 들어간다',
          RESET1 + 'sh /srv/notify/fallback.sh >/dev/null 2>&1; [ "$(' + GOT1 + ')" = "$(cat /var/tmp/.lab_sms)" ]'),
      chk('여러 번 돌아도 푸시 하나에 문자는 한 번만',
          RESET1 + 'sh /srv/notify/fallback.sh >/dev/null 2>&1; sh /srv/notify/fallback.sh >/dev/null 2>&1; sh /srv/notify/fallback.sh >/dev/null 2>&1; '
          '[ "$(' + GOT1 + ')" = "$(cat /var/tmp/.lab_sms)" ]')])

# ---------------------------------------------------------------- 2 받는 사람 현지 시각의 광고 시간
TARGETS = '''#!/bin/sh
# 광고 발송 대상 고르기. 사용: ad_targets.sh 'UTC 시각'   예: ad_targets.sh '2026-12-15 13:30:00'
# 회사 규칙: 받는 사람에게 밤(21시부터 다음 날 8시 전까지)에는 광고를 보내지 않는다.
# 출력: 지금 보내도 되는 사용자 id, 작은 것부터 한 줄에 하나
mariadb -N notify -e "SELECT id FROM users WHERE HOUR('$1') BETWEEN 8 AND 20 ORDER BY id"
'''
TZS = ['+09:00', '+00:00', '+05:30', '-05:00', '-08:00', '+01:00', '+10:00', '-03:30', '+08:00', '+03:00']
GEN2 = r'''import random
tzs = %r
n = random.randint(24, 36)
z = tzs + [random.choice(tzs) for _ in range(n - len(tzs))]
random.shuffle(z)
f = open('/var/tmp/.lab_tz', 'w')
for i, t in enumerate(z, 1):
    uid = 100 + i * 7 + random.randint(0, 6)
    print("INSERT INTO users VALUES (%%d, 'user%%d', '%%s');" %% (uid, uid, t))
    f.write('%%d %%s\n' %% (uid, t))
''' % (TZS,)
# 기대값: UTC 시각(분 단위)에 시간대 오프셋을 더해 현지 08:00 <= t < 21:00 인 사람
EXP2 = ('awk -v m="$m" \'{s = (substr($2,1,1) == "-") ? -1 : 1; off = s * (substr($2,2,2) * 60 + substr($2,5,2)); '
        'l = ((m + off) % 1440 + 1440) % 1440; if (l >= 480 && l < 1260) print $1}\' /var/tmp/.lab_tz | sort -n | paste -sd,')
def try2(hh, mm):
    # hh, mm: 셸 식. 날짜도 무작위로 바꾼다(날짜를 넘는 시간대가 있다)
    return (f'h={hh}; mi={mm}; d=$(( $(od -An -N4 -tu4 /dev/urandom | tr -d " ") % 20 + 1 )); m=$((h * 60 + mi)); '
            't=$(printf "2026-11-%02d %02d:%02d:00" $d $h $mi); '
            'got=$(sh /srv/notify/ad_targets.sh "$t" 2>/dev/null | grep . | paste -sd,); exp=$(' + EXP2 + '); '
            '[ "$got" = "$exp" ] || { echo "$t 기대 $exp / 출력 $got"; exit 1; }; ')
def rnd(n):
    return '$(od -An -N4 -tu4 /dev/urandom | tr -d " ") %% %d' % n
R2 = '$(( {} ))'
b.nt('광고는 받는 사람의 현지 시각으로 밤을 피하기',
     '회사 규칙상 광고는 **받는 사람의 현지 시각**으로 21시부터 다음 날 8시 전까지는 보내지 않습니다. 사용자의 시간대는 `notify.users.tz` 에 UTC 와의 차이(`+09:00`, `-03:30` 처럼)로 들어 있습니다.\n\n'
     '`/srv/notify/ad_targets.sh \'UTC 시각\'` 은 그 시각에 광고를 보내도 되는 사용자 id 를 작은 것부터 한 줄에 하나 내보내야 하는데, 지금은 UTC 시각만 보고 판단해서 모두에게 보내거나 아무에게도 보내지 않습니다.\n\n'
     '스크립트를 고쳐서 사람마다 **현지 시각이 08:00 이상 21:00 미만**인 사용자만 고르게 하세요. 30분 단위 시간대(`+05:30`, `-03:30`)도 맞아야 합니다.',
     '`CONVERT_TZ(시각, \'+00:00\', tz)` 는 UTC 시각을 그 사람의 현지 시각으로 바꿉니다(이름 대신 `+09:00` 같은 차이는 시간대 표 없이도 됩니다). '
     '`TIME(현지시각)` 을 `\'08:00:00\'` 과 `\'21:00:00\'` 사이로 비교하면 분까지 맞습니다. 시(`HOUR`)만 더하면 30분 단위 시간대가 틀립니다.',
     "mariadb notify -e 'SELECT tz, COUNT(*) FROM users GROUP BY tz'\n"
     "cat > /srv/notify/ad_targets.sh <<'EOF'\n#!/bin/sh\nmariadb -N notify -e \"\n"
     "SELECT id FROM users\nWHERE TIME(CONVERT_TZ('$1', '+00:00', tz)) >= '08:00:00'\n  AND TIME(CONVERT_TZ('$1', '+00:00', tz)) <  '21:00:00'\nORDER BY id\"\nEOF\n"
     "/srv/notify/ad_targets.sh '2026-12-15 15:40:00' | wc -l\n"
     "mariadb notify -e \"SELECT id, tz, CONVERT_TZ('2026-12-15 15:40:00', '+00:00', tz) AS local_time FROM users ORDER BY tz LIMIT 12\"\n\n"
     "# 한 시각에 모두에게 보내면 어느 나라에서는 새벽이 된다. 현지 시각으로 걸러 두면, 남은 사람은 다음 시간에 다시 고를 때 들어온다\n"
     "# 국내에서도 21시~다음 날 8시의 광고성 정보는 따로 동의를 받아야 한다(정보통신망법). 시간대는 이름(Asia/Seoul)으로 두는 편이 서머타임까지 맞지만,\n"
     "# 그러려면 DB 에 시간대 표를 넣어야 한다",
     setup("CREATE TABLE users (id INT PRIMARY KEY, name VARCHAR(20), tz CHAR(6))", GEN2, [('ad_targets.sh', TARGETS)]),
     [chk('여러 UTC 시각에서 현지 08:00~21:00 전인 사람만 고른다',
          try2(R2.format(rnd(24)), R2.format(rnd(60))) * 3 + 'true'),
      chk('30분 단위 시간대가 21시를 막 넘긴 때도 맞다(UTC 15시 35~55분, 11시 5~25분)',
          try2('15', R2.format('35 + ' + rnd(21))) + try2('11', R2.format('5 + ' + rnd(21))) + 'true'),
      chk('현지 정각 경계가 맞다(08:00 은 보내고 21:00 은 안 보낸다)',
          try2('12', '0') + try2('23', '0') + try2('13', '0') + try2('0', '0') + 'true')])

# ---------------------------------------------------------------- 3 밀린 배송 알림 접기
STATES = ['결제 완료', '상품 준비 중', '배송 시작', '배송 중', '배송 완료']
GEN3 = r'''import random
st = %r
rows = []
for o in range(random.randint(15, 22)):
    oid = 50000 + o * 13 + random.randint(0, 12)
    k = random.randint(2, 5)
    for s in range(1, k + 1):
        rows.append((oid, 'delivery', s, st[s - 1], s == k))
    for j in range(random.choice([0, 0, 1, 2])):
        rows.append((oid, 'message', 0, '판매자: 포장에 하루 더 걸려요' if j == 0 else '판매자: 사은품을 넣었어요', False))
random.shuffle(rows)
keep = []
for i, (oid, kind, s, body, k) in enumerate(rows, 1):
    print("INSERT INTO pending VALUES (%%d, %%d, '%%s', %%d, '%%s', '2026-12-15 03:00:00' + INTERVAL %%d SECOND);" %% (i, oid, kind, s, body, i))
    if k:
        keep.append(i)
open('/var/tmp/.lab_keep', 'w').write(','.join(map(str, keep)) + '\n')
open('/var/tmp/.lab_msg', 'w').write(','.join(str(i) for i, r in enumerate(rows, 1) if r[1] == 'message') + '\n')
''' % (STATES,)
b.nt('밀려 있던 배송 상태 알림은 주문마다 마지막 것만',
     '푸시 발송기가 한 시간 멈춘 사이 `notify.pending` 에 보내지 못한 알림이 쌓였습니다. 이대로 다시 켜면 한 주문에 "결제 완료", "상품 준비 중", "배송 시작", "배송 중" 이 한꺼번에 울립니다.\n\n'
     '발송기를 켜기 전에 **배송 상태 알림(`kind = \'delivery\'`)은 주문마다 가장 늦은 상태 하나만** 남기고 나머지를 지우세요. 상태의 앞뒤는 `seq`(클수록 늦은 상태)로 정해집니다. '
     '알림은 여러 서버에서 들어와 `id` 순서가 상태 순서와 다를 수 있습니다. **판매자 메시지(`kind = \'message\'`)는 하나하나가 다른 내용이니 지우지 않습니다.**',
     '같은 주문에 `seq` 가 더 큰 배송 알림이 있는 줄이 지울 줄입니다. 같은 표를 두 번 이어 붙이는 `DELETE p FROM pending p JOIN pending q ON ... WHERE ...` 로 지울 수 있습니다. '
     '지우기 전에 같은 조건의 `SELECT` 로 몇 줄인지 먼저 봅니다.',
     "mariadb notify -e 'SELECT order_id, kind, seq, body, id FROM pending ORDER BY order_id, kind, seq LIMIT 15'\n"
     "mariadb notify -e \"SELECT COUNT(*) FROM pending p JOIN pending q ON q.order_id = p.order_id AND q.kind = 'delivery' AND q.seq > p.seq WHERE p.kind = 'delivery'\"\n"
     "mariadb notify -e \"DELETE p FROM pending p JOIN pending q ON q.order_id = p.order_id AND q.kind = 'delivery' AND q.seq > p.seq WHERE p.kind = 'delivery'\"\n"
     "mariadb notify -e 'SELECT order_id, kind, seq, body FROM pending ORDER BY order_id, kind'\n\n"
     "# 지난 상태는 받아도 쓸모가 없으니 마지막 것 하나로 접는다(푸시 서비스의 collapse key 와 같은 생각). 판매자 메시지처럼 하나하나가 다른 내용은 접지 않는다\n"
     "# 가장 큰 id 를 남기면 늦게 들어온 옛 상태가 남을 수 있다. 상태 순서(seq)로 판단한다",
     setup("CREATE TABLE pending (id INT PRIMARY KEY, order_id INT, kind VARCHAR(10), seq INT, body VARCHAR(60), created_at DATETIME)", GEN3),
     [chk('배송 알림은 주문마다 가장 늦은 상태 하나만 남았다',
          '[ "$(mariadb -N notify -e "SELECT id FROM pending WHERE kind=\'delivery\' ORDER BY id" 2>/dev/null | paste -sd,)" = "$(cat /var/tmp/.lab_keep)" ]'),
      chk('판매자 메시지는 하나도 지우지 않았다',
          '[ "$(mariadb -N notify -e "SELECT id FROM pending WHERE kind=\'message\' ORDER BY id" 2>/dev/null | paste -sd,)" = "$(cat /var/tmp/.lab_msg)" ]')])

# ---------------------------------------------------------------- 4 계속 실패하는 웹훅 끄기
GEN4 = r'''import random, datetime
m = random.randint(12, 18)
cats = [0, 1, 2, 3, 0, 1] + [random.choice([0, 1, 2, 3, 3]) for _ in range(m - 6)]
random.shuffle(cats)
base = datetime.datetime(2026, 12, 14, 0, 0, 0)
rows, dead = [], []
for e, c in enumerate(cats, 1):
    print("INSERT INTO endpoints VALUES (%d, 'cust%02d', 'https://hooks.cust%02d.example/etude', 1);" % (e, e, e))
    if c == 0:      # 최근 5번 모두 실패
        n = random.randint(6, 10); ok = [1] + [random.choice([0, 1]) for _ in range(n - 6)] + [0] * 5
        dead.append(e)
    elif c == 1:    # 실패가 많지만 최근 5번 안에 성공이 하나 있다
        n = random.randint(8, 11); ok = [0] * n; ok[n - 1 - random.randint(0, 4)] = 1
    elif c == 2:    # 새 주소: 시도가 5번이 안 된다
        n = random.randint(2, 4); ok = [0] * n
    else:           # 대체로 잘 된다
        n = random.randint(5, 10); ok = [random.choice([0, 1, 1]) for _ in range(n - 1)] + [1]
    t = base + datetime.timedelta(minutes=random.randint(0, 60))
    for x in ok:
        rows.append((e, t.strftime('%Y-%m-%d %H:%M:%S'), x))
        t += datetime.timedelta(minutes=random.randint(3, 40))
random.shuffle(rows)
for i, (e, t, x) in enumerate(rows, 1):
    print("INSERT INTO attempts VALUES (%d, %d, '%s', %d);" % (i, e, t, x))
open('/var/tmp/.lab_dead', 'w').write(','.join(map(str, sorted(dead))) + '\n')
open('/var/tmp/.lab_ep', 'w').write('%d\n' % m)
'''
b.nt('최근 5번 연달아 실패한 고객사 웹훅 주소 끄기',
     '고객사가 등록한 웹훅 주소(`notify.endpoints`)로 주문 이벤트를 보내고, 보낼 때마다 결과를 `notify.attempts`(`endpoint_id`, `at` 시각, `ok` 1=성공 0=실패)에 남깁니다. '
     '서버를 내린 고객사 주소로 계속 보내느라 발송 작업자가 시간을 버리고 있어, 다음 규칙으로 주소를 끄기로 했습니다.\n\n'
     '- **시각(`at`) 기준 가장 최근 5번의 시도가 모두 실패**한 주소는 끈다(`enabled = 0`)\n'
     '- 최근 5번 안에 한 번이라도 성공했으면, 전체 실패가 많아도 켜 둔다\n'
     '- 시도가 아직 5번이 안 된 주소는 켜 둔다\n\n'
     '규칙에 맞는 주소만 끄세요. 주소를 지우지는 않습니다. 기록은 여러 작업자가 남겨 `id` 순서가 시각 순서와 다릅니다.',
     '`ROW_NUMBER() OVER (PARTITION BY endpoint_id ORDER BY at DESC)` 로 주소마다 최근 순서를 매기고, 1~5번만 남겨 `GROUP BY endpoint_id HAVING COUNT(*) = 5 AND SUM(ok) = 0` 인 주소를 고릅니다. '
     '먼저 `SELECT` 로 어느 주소가 나오는지 보고, 그 결과를 `UPDATE ... WHERE id IN (...)` 에 씁니다.',
     "mariadb notify -e 'SELECT endpoint_id, COUNT(*) AS n, SUM(ok) AS ok FROM attempts GROUP BY endpoint_id'\n"
     "Q=\"SELECT endpoint_id FROM (SELECT endpoint_id, ok, ROW_NUMBER() OVER (PARTITION BY endpoint_id ORDER BY at DESC) AS rn FROM attempts) t\n"
     "   WHERE rn <= 5 GROUP BY endpoint_id HAVING COUNT(*) = 5 AND SUM(ok) = 0\"\n"
     "mariadb notify -e \"$Q\"\n"
     "mariadb notify -e \"UPDATE endpoints SET enabled = 0 WHERE id IN (SELECT endpoint_id FROM ($Q) d)\"\n"
     "mariadb notify -e 'SELECT id, customer, enabled FROM endpoints'\n\n"
     "# 전체 실패 수로 끄면 잠깐 장애가 났다가 고친 고객사까지 끈다. '최근 몇 번 연달아' 로 봐야 지금 죽어 있는 주소만 고른다\n"
     "# 끈 주소는 고객사에 알리고, 고객사가 고친 뒤 다시 켜면 그 사이 못 보낸 이벤트를 다시 보낼 수 있게 이벤트를 남겨 둔다",
     setup("CREATE TABLE endpoints (id INT PRIMARY KEY, customer VARCHAR(20), url VARCHAR(80), enabled TINYINT NOT NULL DEFAULT 1); "
           "CREATE TABLE attempts (id INT PRIMARY KEY, endpoint_id INT, at DATETIME, ok TINYINT)", GEN4),
     [chk('최근 5번이 모두 실패한 주소가 꺼졌다',
          'for e in $(tr "," " " < /var/tmp/.lab_dead); do [ "$(mariadb -N notify -e "SELECT enabled FROM endpoints WHERE id=$e" 2>/dev/null)" = 0 ] || exit 1; done'),
      chk('다른 주소는 켜져 있고 지운 주소가 없다',
          '[ "$(mariadb -N notify -e "SELECT COUNT(*) FROM endpoints" 2>/dev/null)" = "$(cat /var/tmp/.lab_ep)" ] || exit 1; '
          'for e in $(mariadb -N notify -e "SELECT id FROM endpoints WHERE enabled = 0" 2>/dev/null); do echo ",$(cat /var/tmp/.lab_dead)," | grep -q ",$e," || exit 1; done')])

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import plain
plain(b, {
    1: '''mariadb notify -e 'SELECT kind, COUNT(*) FROM push_sent GROUP BY kind; SELECT COUNT(*) FROM push_receipt'

# 세 가지를 더한다: 도착 확인(push_receipt)이 없는 것만, 너무 오래된 것(3분 전)은 빼고, 같은 푸시를 두 번 넣지 않게 INSERT IGNORE
```edit /srv/notify/fallback.sh
 mariadb notify -e "
-INSERT INTO sms_outbox (push_id, user_id, body, created_at)
-SELECT id, user_id, body, NOW() FROM push_sent
-WHERE kind = 'auth' AND sent_at < NOW() - INTERVAL 30 SECOND"
+INSERT IGNORE INTO sms_outbox (push_id, user_id, body, created_at)
+SELECT p.id, p.user_id, p.body, NOW() FROM push_sent p
+WHERE p.kind = 'auth'
+  AND p.sent_at <  NOW() - INTERVAL 30 SECOND
+  AND p.sent_at >= NOW() - INTERVAL 3 MINUTE
+  AND NOT EXISTS (SELECT 1 FROM push_receipt r WHERE r.push_id = p.id)"
```

# INSERT IGNORE 는 유일 키가 있어야 겹친 줄을 거른다. push_id 에 유일 키를 단다(이미 겹쳐 들어간 줄이 있으면 달 수 없어 먼저 비운다)
mariadb notify -e 'DELETE FROM sms_outbox; ALTER TABLE sms_outbox ADD UNIQUE KEY uq_push (push_id)'
/srv/notify/fallback.sh; /srv/notify/fallback.sh
mariadb notify -e 'SELECT push_id, COUNT(*) FROM sms_outbox GROUP BY push_id HAVING COUNT(*) > 1; SELECT COUNT(*) FROM sms_outbox'

# 푸시는 닿았는지 보내는 쪽이 알 수 없어, 앱이 받았다고 알려 주는 도착 확인을 따로 받아야 '닿지 않은 것만' 고를 수 있다
# 문자는 비싸니 만료된 인증 번호는 보내지 않는다. 같은 줄이 두 번 들어가지 않게 하는 것은 NOT EXISTS 보다 유일 인덱스가 안전하다
# (스크립트 두 개가 동시에 돌아도 DB 가 막아 준다)''',
    2: '''mariadb notify -e 'SELECT tz, COUNT(*) FROM users GROUP BY tz'

# UTC 시각을 사용자의 시간대(tz)로 바꾼 뒤, 현지 시각이 8시부터 21시 전인지 본다
```edit /srv/notify/ad_targets.sh
 # 출력: 지금 보내도 되는 사용자 id, 작은 것부터 한 줄에 하나
-mariadb -N notify -e "SELECT id FROM users WHERE HOUR('$1') BETWEEN 8 AND 20 ORDER BY id"
+mariadb -N notify -e "
+SELECT id FROM users
+WHERE TIME(CONVERT_TZ('$1', '+00:00', tz)) >= '08:00:00'
+  AND TIME(CONVERT_TZ('$1', '+00:00', tz)) <  '21:00:00'
+ORDER BY id"
```

/srv/notify/ad_targets.sh '2026-12-15 15:40:00' | wc -l
mariadb notify -e "SELECT id, tz, CONVERT_TZ('2026-12-15 15:40:00', '+00:00', tz) AS local_time FROM users ORDER BY tz LIMIT 12"

# 한 시각에 모두에게 보내면 어느 나라에서는 새벽이 된다. 현지 시각으로 걸러 두면, 남은 사람은 다음 시간에 다시 고를 때 들어온다
# 국내에서도 21시~다음 날 8시의 광고성 정보는 따로 동의를 받아야 한다(정보통신망법). 시간대는 이름(Asia/Seoul)으로 두는 편이 서머타임까지 맞지만,
# 그러려면 DB 에 시간대 표를 넣어야 한다'''
})

if __name__ == '__main__':
    preview(b)
