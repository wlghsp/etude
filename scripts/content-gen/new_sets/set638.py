import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 638: 앱에서 생기는 동시성 사고 재현 (2). 백로그: docs/research/content_gap_2026-11-19/gap_db.md 2차 백로그 2번
# 선행: 637(갱신 손실·FOR UPDATE), 557(격리 수준), 502(데드락). 두 세션은 백그라운드 실행(&)과 wait 로 만든다.
# 채점이 체크를 여러 번 실행할 수 있으므로 체크마다 상태를 먼저 다시 맞춘다(637 에서 겪음). MariaDB 10.6 은 SKIP LOCKED 를 지원한다.

def put(path, text):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"

WORKER_NAIVE = """#!/bin/bash
# 대기 중인 작업 하나를 집어 처리 중으로 바꾼다. 사용법: worker_naive.sh 워커이름
# 고를 때 잠그지 않는다. sleep 은 고른 뒤 처리를 준비하는 시간
ID=$(mariadb -N app -e "SELECT id FROM jobs WHERE status='ready' ORDER BY id LIMIT 1")
sleep 2
mariadb app -e "UPDATE jobs SET status='running', worker='$1' WHERE id=$ID"
echo "$ID $1" >> /opt/app/claimed.log
"""
LEAVE_NAIVE = """#!/bin/bash
# 당직을 빠진다. 단, 당직이 2명 이상일 때만(최소 1명은 남아야 한다). 사용법: leave.sh 이름
# SELECT SLEEP(2) 는 앱의 처리 시간이다(지우지 않는다)
mariadb app -e "START TRANSACTION;
SELECT COUNT(*) INTO @n FROM doctors WHERE on_call = 1;
SELECT SLEEP(2);
UPDATE doctors SET on_call = 0 WHERE name = '$1' AND @n >= 2;
COMMIT;" >/dev/null
"""
TRANSFER = """#!/bin/bash
# FROM 계좌에서 TO 계좌로 AMT 를 옮긴다. 사용법: transfer.sh FROM TO AMT
# 실패하면(데드락 등) 0 이 아닌 종료 코드로 끝난다. SELECT SLEEP(1) 은 처리 시간
mariadb app -e "START TRANSACTION;
UPDATE accounts SET bal = bal - $3 WHERE id = $1;
SELECT SLEEP(1);
UPDATE accounts SET bal = bal + $3 WHERE id = $2;
COMMIT;" >/dev/null
"""
KILL = "for id in $(mariadb -N -e \"SELECT id FROM information_schema.processlist WHERE id<>CONNECTION_ID() AND user<>'system user'\"); do mariadb -e \"KILL $id\" >/dev/null 2>&1; done"
APP = (DBUP + "; " + KILL + """; mariadb -e 'DROP DATABASE IF EXISTS app; CREATE DATABASE app; USE app;
CREATE TABLE jobs (id INT PRIMARY KEY, status VARCHAR(10) NOT NULL, worker VARCHAR(10)) ENGINE=InnoDB;
INSERT INTO jobs (id,status) VALUES (1,"ready"),(2,"ready"),(3,"ready"),(4,"ready"),(5,"ready");
CREATE TABLE doctors (name VARCHAR(10) PRIMARY KEY, on_call TINYINT NOT NULL) ENGINE=InnoDB;
INSERT INTO doctors VALUES ("kim",1),("lee",1);
CREATE TABLE accounts (id INT PRIMARY KEY, bal INT NOT NULL) ENGINE=InnoDB;
INSERT INTO accounts VALUES (1,100),(2,100);'; """
       + "mkdir -p /opt/app; rm -f /opt/app/claimed.log; " + put('/opt/app/worker_naive.sh', WORKER_NAIVE) + "; " + put('/opt/app/leave.sh', LEAVE_NAIVE) + "; " + put('/opt/app/transfer.sh', TRANSFER) + "; " + CLEAN)
Q = lambda sql: f'mariadb -N app -e "{sql}"'
RESET_JOBS = Q("UPDATE jobs SET status='ready', worker=NULL")
RESET_DOC = Q("UPDATE doctors SET on_call=1")
ONCALL = Q('SELECT COUNT(*) FROM doctors WHERE on_call=1')

b = SetBuilder(638, '동시성 사고 재현 (2): 작업 큐와 SKIP LOCKED, write skew, 데드락 재시도',
               '여러 요청이 동시에 돌 때 생기는 사고를 하나 더 만들고 고칩니다. 두 워커가 같은 작업을 집어 가는 문제와 서로 기다리지 않고 나눠 갖는 SELECT ... FOR UPDATE SKIP LOCKED, REPEATABLE READ 에서도 생기는 write skew(당직이 0명이 되는 사고), 데드락으로 사라진 이체를 재시도로 살리기를 두 세션 실습으로 익힙니다.',
               'linux-db', '데이터베이스', 73, 577, '🧵',
               [{"title": "SELECT ... SKIP LOCKED", "url": "https://mariadb.com/kb/en/select/#skip-locked"}, {"title": "InnoDB 데드락", "url": "https://mariadb.com/kb/en/innodb-lock-modes/"}], 1)

# 1
b.nt('같은 작업을 두 워커가 집었다',
     '`app.jobs` 에는 대기(`ready`) 작업 5개가 있습니다. `/opt/app/worker_naive.sh 이름` 은 **대기 작업 하나를 골라 처리 중으로 바꾸는** 워커입니다. 고른 작업은 `/opt/app/claimed.log` 에 `작업번호 워커이름` 으로 적습니다. (`cat` 으로 열어 보세요)\n\n워커 `a`, `b` 를 **동시에** 실행하고(`&`, `wait`), 로그에서 **두 워커가 함께 집은 작업 번호**를 찾아 `/tmp/dup.txt` 에 저장하세요. (번호만)\n\n(연습으로 더 돌렸다면 **초기화** 버튼으로 처음 상태로 돌린 뒤 다시 해 주세요.)',
     '두 줄 이상 나온 값만 고르는 `uniq` 옵션이 있습니다. 먼저 `awk \'{print $1}\'` 로 작업 번호만 뽑고 정렬하세요.',
     "cat /opt/app/worker_naive.sh\nbash /opt/app/worker_naive.sh a & bash /opt/app/worker_naive.sh b & wait\ncat /opt/app/claimed.log\nawk '{print $1}' /opt/app/claimed.log | sort | uniq -d > /tmp/dup.txt\ncat /tmp/dup.txt\n\n# 둘 다 1번을 골랐다. 고르는 SELECT 가 잠그지 않아서 같은 작업이 두 번 처리된다(메일 두 번 발송, 결제 두 번 같은 사고)",
     APP, [chk('두 워커가 모두 돌았다', '[ "$(wc -l < /opt/app/claimed.log)" -eq 2 ]'),
           chk('함께 집은 작업 번호를 찾았다', '[ -s /tmp/dup.txt ] && [ "$(awk \'{print $1}\' /opt/app/claimed.log | sort | uniq -d)" = "$(cat /tmp/dup.txt)" ]')])
# 2
b.nt('기다리지 않고 나눠 갖기: SKIP LOCKED',
     '1번을 `FOR UPDATE` 로만 고치면 중복은 없어지지만, 두 번째 워커가 **첫 워커의 작업이 끝날 때까지 기다립니다.** 워커가 많을수록 줄을 서서 느려집니다.\n\n`/tmp/worker.sh 이름` 을 만드세요. 한 트랜잭션 안에서 대기 작업 하나를 **다른 워커가 잠근 행은 건너뛰고** 잠근 뒤, `SELECT SLEEP(2);` (처리 시간, 꼭 넣기) 후 처리 중으로 바꾸고 워커 이름을 적고 커밋합니다.\n\n채점은 워커 셋을 동시에 실행해, 서로 다른 작업을 하나씩 가져갔는지와 **5초 안에** 모두 끝났는지(줄 서지 않았는지) 봅니다.',
     '`FOR UPDATE` 뒤에 붙여 잠긴 행을 기다리지 않고 건너뛰게 하는 말이 있습니다(참고 문서). 고른 id 는 637 의 4번처럼 `SELECT id INTO @id ...` 로 변수에 담아 UPDATE 에 씁니다.',
     "cat > /tmp/worker.sh <<'EOF'\nmariadb app -e \"START TRANSACTION;\nSELECT id INTO @id FROM jobs WHERE status='ready' ORDER BY id LIMIT 1 FOR UPDATE SKIP LOCKED;\nSELECT SLEEP(2);\nUPDATE jobs SET status='running', worker='$1' WHERE id=@id;\nCOMMIT;\" >/dev/null\nEOF\nfor w in a b c; do bash /tmp/worker.sh $w & done; wait\nmariadb app -e 'SELECT * FROM jobs'\n\n# 1·2·3번을 하나씩 나눠 가졌고 2초 남짓에 끝난다. SKIP LOCKED 는 잠긴 행을 기다리지 않고 다음 행을 본다. DB 테이블을 작업 큐로 쓸 때의 기본 패턴(MySQL 8 도 같다)",
     APP, [chk('처리 시간이 그대로 있다', 'grep -v "^[[:space:]]*#" /tmp/worker.sh | grep -q "SLEEP(2)"'),
           chk('잠긴 행은 건너뛴다', 'grep -v "^[[:space:]]*#" /tmp/worker.sh | tr -s "[:space:]" " " | grep -qi "skip locked"'),
           chk('워커 셋이 서로 다른 작업을 하나씩 가져간다', RESET_JOBS + '; for w in a b c; do bash /tmp/worker.sh $w >/dev/null 2>&1 & done; wait; [ "$(' + Q("SELECT CONCAT(COUNT(*),',',COUNT(DISTINCT worker),',',MAX(id)) FROM jobs WHERE status='running'") + ')" = "3,3,3" ]'),
           chk('줄 서지 않고 5초 안에 끝난다', RESET_JOBS + '; s=$(date +%s); for w in a b c; do bash /tmp/worker.sh $w >/dev/null 2>&1 & done; wait; [ $(( $(date +%s) - s )) -le 5 ]')])
# 3
b.nt('당직이 0명이 됐다: write skew 재현',
     '병원 당직표 `app.doctors` 에 `kim`, `lee` 두 명이 당직(`on_call=1`)입니다. 규칙은 "**최소 한 명은 남아야 한다**"입니다. `/opt/app/leave.sh 이름` 은 트랜잭션 안에서 당직 인원을 세고, 2명 이상일 때만 그 사람을 당직에서 뺍니다. (`cat` 으로 열어 보세요)\n\n`kim` 과 `lee` 가 **동시에** 빠지는 상황을 만들고(`&`, `wait`), 남은 당직 인원 수를 `/tmp/oncall.txt` 에 저장하세요. (값만)',
     '앞 문제들처럼 두 명령을 `&` 로 띄우고 `wait` 합니다. 인원 수는 `SELECT COUNT(*) FROM doctors WHERE on_call = 1` 입니다.',
     "cat /opt/app/leave.sh\nbash /opt/app/leave.sh kim & bash /opt/app/leave.sh lee & wait\nmariadb -N app -e 'SELECT COUNT(*) FROM doctors WHERE on_call = 1' > /tmp/oncall.txt\ncat /tmp/oncall.txt\n\n# 0명. 둘 다 스냅샷에서 2명을 보고 '나 하나 빠져도 된다'고 판단했다. 서로 다른 행을 바꿔서 행 락도 부딪히지 않았다(write skew)",
     APP, [chk('남은 인원을 저장했다', f'[ "$(cat /tmp/oncall.txt)" = "$({ONCALL})" ]'), chk('사고가 재현됐다', f'[ "$({ONCALL})" = 0 ]')])
# 4
b.nt('최소 한 명 지키기',
     '`/opt/app/leave.sh` 를 `/tmp/leave.sh` 로 복사해, 두 사람이 동시에 빠지려 해도 **한 명은 당직에 남게** 고치세요. 처리 시간을 흉내 낸 `SELECT SLEEP(2)` 는 그대로 둡니다.\n\n채점은 두 사람을 모두 당직으로 되돌린 뒤 `kim`, `lee` 를 동시에 실행해 한 명이 남는지 봅니다.',
     '문제는 "세는 읽기"가 스냅샷이라 다른 트랜잭션의 결정이 안 보인다는 점입니다. 세는 순간 그 행들을 잠그면, 두 번째 트랜잭션은 첫 트랜잭션이 끝난 뒤의 최신 인원을 세게 됩니다(637 의 4번).',
     "cp /opt/app/leave.sh /tmp/leave.sh\nsed -i '/COUNT(\\*) INTO @n/ s/;$/ FOR UPDATE;/' /tmp/leave.sh\ngrep -n 'FOR UPDATE' /tmp/leave.sh\nmariadb app -e 'UPDATE doctors SET on_call = 1'\nbash /tmp/leave.sh kim & bash /tmp/leave.sh lee & wait\nmariadb app -e 'SELECT * FROM doctors'\n\n# 세는 SELECT 에 FOR UPDATE 를 붙이면 읽은 행이 잠긴다. lee 는 kim 이 커밋할 때까지 기다렸다가 1명을 세고 빠지지 않는다",
     APP, [chk('고친 파일에 처리 시간이 그대로 있다', 'grep -q "SLEEP(2)" /tmp/leave.sh'),
           chk('동시에 빠지려 해도 한 명이 남는다', RESET_DOC + '; bash /tmp/leave.sh kim >/dev/null 2>&1 & bash /tmp/leave.sh lee >/dev/null 2>&1 & wait; [ "$(' + ONCALL + ')" = 1 ]'),
           chk('혼자 빠질 때는 누구든 빠진다', RESET_DOC + '; bash /tmp/leave.sh lee >/dev/null 2>&1; [ "$(' + Q("SELECT GROUP_CONCAT(name) FROM doctors WHERE on_call=1") + ')" = kim ] && ' + RESET_DOC + ' && bash /tmp/leave.sh kim >/dev/null 2>&1; [ "$(' + Q("SELECT GROUP_CONCAT(name) FROM doctors WHERE on_call=1") + ')" = lee ]')])
# 5
b.nt('데드락으로 사라진 이체 살리기: 재시도',
     '`/opt/app/transfer.sh 보내는계좌 받는계좌 금액` 은 이체 한 건입니다. 1번→2번 이체와 2번→1번 이체가 **동시에** 돌면 서로 상대가 잠근 행을 기다리다 **데드락(ERROR 1213)** 이 나고, InnoDB 가 한쪽 트랜잭션을 통째로 되돌립니다. 그 이체는 사라집니다. (`bash /opt/app/transfer.sh 1 2 30 & bash /opt/app/transfer.sh 2 1 10 & wait` 로 확인해 보세요)\n\n`/tmp/transfer_retry.sh 보내는계좌 받는계좌 금액` 을 만드세요. 이체가 실패하면 **잠깐 쉬고 처음부터 다시** 시도해서(최대 3번), 동시에 돌아도 **두 이체가 모두 반영**되게 합니다.',
     '`transfer.sh` 의 종료 코드로 성공·실패를 알 수 있습니다. 같은 일을 정해진 횟수만큼 다시 시도하는 반복문을 떠올려 보세요. 받은 인자는 그대로 넘기면 됩니다.',
     "cat > /tmp/transfer_retry.sh <<'EOF'\nfor i in 1 2 3; do\n  bash /opt/app/transfer.sh \"$@\" 2>/dev/null && exit 0\n  sleep 1\ndone\nexit 1\nEOF\nmariadb app -e 'UPDATE accounts SET bal = 100'\nbash /tmp/transfer_retry.sh 1 2 30 & bash /tmp/transfer_retry.sh 2 1 10 & wait\nmariadb app -e 'SELECT * FROM accounts'\n\n# 1번 80, 2번 120: 두 이체가 모두 반영됐다. 데드락은 막을 수 없는 정상 상황으로 보고, 트랜잭션 전체를 처음부터 다시 하는 재시도를 앱에 둔다. 잠그는 순서를 통일하면(작은 id 먼저) 데드락 자체를 줄일 수 있다",
     APP, [chk('스크립트가 있다', '[ -s /tmp/transfer_retry.sh ]'),
           chk('반대 방향 이체가 동시에 돌아도 둘 다 반영된다', Q('UPDATE accounts SET bal=100') + '; bash /tmp/transfer_retry.sh 1 2 30 >/dev/null 2>&1 & bash /tmp/transfer_retry.sh 2 1 10 >/dev/null 2>&1 & wait; [ "$(' + Q("SELECT GROUP_CONCAT(bal ORDER BY id) FROM accounts") + ')" = "80,120" ]'),
           chk('혼자 돌 때도 한 번만 반영된다', Q('UPDATE accounts SET bal=100') + '; bash /tmp/transfer_retry.sh 2 1 5 >/dev/null 2>&1; [ "$(' + Q("SELECT GROUP_CONCAT(bal ORDER BY id) FROM accounts") + ')" = "105,95" ]')])
# 6
b.choice('REPEATABLE READ 인데 왜 당직이 0명이 됐나', '3번 실습에서 두 트랜잭션은 같은 행을 바꾸지 않았는데도 "최소 한 명" 규칙이 깨졌습니다. 이 현상을 가장 잘 설명한 것은?', '두 트랜잭션이 각각 무엇을 읽고, 어느 행을 바꿨는지 나눠서 보세요.',
         ["둘 다 같은 스냅샷을 읽고 판단한 뒤 서로 다른 행을 바꿨다. 행 락이 부딪히지 않아 각자는 옳았지만 합친 결과가 규칙을 깼다(write skew)", "한쪽의 UPDATE 가 다른 쪽의 UPDATE 를 덮어썼다. 같은 행의 당직 표시를 두 트랜잭션이 번갈아 고쳐 마지막 값만 남았다(갱신 손실)", "한쪽이 커밋하지 않은 변경을 다른 쪽이 읽고 판단했다. 나중에 롤백된 값을 근거로 당직을 뺐다(더티 리드)", "REPEATABLE READ 는 UPDATE 를 지원하지 않아 두 트랜잭션의 결과가 무작위로 정해졌다"], 0,
         'write skew 는 두 트랜잭션이 **같은 데이터 집합을 읽고** 그 결과로 **서로 다른 행을** 바꿀 때 생깁니다. 같은 행을 두고 다투지 않으니 행 락으로도, REPEATABLE READ 의 스냅샷으로도 막히지 않습니다. 막으려면 판단에 쓴 행을 `FOR UPDATE` 로 잠그거나, 규칙을 한 행(예: 인원 수 칼럼)에 모아 그 행을 갱신하게 하거나, SERIALIZABLE 로 올립니다. 갱신 손실(637)은 **같은 행**을 덮어쓰는 것이라 다릅니다.')
# 7
b.choice('데드락이 났을 때 앱이 할 일', '앱에서 `ERROR 1213 Deadlock found when trying to get lock` 을 받았습니다. 알맞은 처리는?', 'InnoDB 가 데드락 때 무엇을 되돌리는지 떠올려 보세요.',
         ['트랜잭션 전체가 이미 롤백됐으므로 처음(START TRANSACTION)부터 다시 실행한다',
          '실패한 그 문장 하나만 다시 실행하고 COMMIT 한다',
          '서버가 알아서 다시 실행해 주므로 아무것도 하지 않는다',
          'innodb_lock_wait_timeout 을 늘리면 다시는 생기지 않는다'], 0,
         '데드락이 나면 InnoDB 는 희생 트랜잭션 **전체**를 롤백합니다. 그 트랜잭션에서 앞서 실행한 문장도 모두 취소됐으므로 실패한 문장만 다시 하면 이체의 절반만 반영되는 사고가 납니다. 처음부터 다시 실행하고, 횟수 제한과 짧은 대기를 둡니다. 대기 시간 초과(1205)는 데드락과 달리 기본 설정(`innodb_rollback_on_timeout=OFF`)에서 **그 문장만** 되돌리니 구분해서 처리합니다. 대기 시간을 늘려도 데드락은 즉시 감지되므로 줄지 않습니다.')
# 8
b.fill('잠긴 행을 건너뛰는 작업 큐 문장', '여러 워커가 동시에 대기 작업 하나씩을 겹치지 않게, 서로 기다리지 않고 가져가는 문장을 완성하세요.', '2번 실습에서 한 워커가 잠근 행을 다른 워커가 어떻게 대했는지 떠올려 보세요.',
       "SELECT id FROM jobs WHERE status = 'ready' ORDER BY id LIMIT 1 {0} {1};", ['FOR UPDATE', 'SKIP LOCKED', 'NOWAIT', 'LOCK IN SHARE MODE', 'WITH ROLLUP'], [0, 1],
       '`FOR UPDATE` 로 고른 행을 잠그고, `SKIP LOCKED` 로 다른 워커가 이미 잠근 행은 건너뜁니다. `NOWAIT` 는 건너뛰지 않고 즉시 오류를 내므로 큐에는 맞지 않습니다. `LOCK IN SHARE MODE` 는 공유 락이라 두 워커가 같은 행을 함께 읽어 버립니다.')
# 9
b.order('SKIP LOCKED 워커 한 번의 흐름', 'DB 테이블을 작업 큐로 쓰는 워커가 작업 하나를 처리하는 흐름입니다. 행을 고른 직후 결과가 있는지 확인하는 단계는 UPDATE 앞에 옵니다. 올바른 순서로 놓으세요.', '고르고 잠그는 것과 상태를 바꾸는 것이 같은 트랜잭션 안에 있어야 합니다.',
        ['COMMIT 해서 잠금을 풀고 다음 작업으로', 'START TRANSACTION', "SELECT ... WHERE status='ready' ... FOR UPDATE SKIP LOCKED 로 하나를 골라 잠금", "UPDATE 로 status='running' 과 워커 이름을 기록", '고른 행이 없으면(빈 결과) UPDATE 로 가지 않고 잠시 쉬었다가 처음부터 다시'], [1, 2, 4, 3, 0],
        '트랜잭션을 열고, 잠긴 행을 건너뛰며 하나를 골라 잠그고, 없으면 쉬었다가 다시, 있으면 상태를 바꾸고 커밋합니다. 실제 시간이 오래 걸리는 처리는 보통 running 으로 바꾸고 커밋한 **뒤에** 해서 잠금을 오래 쥐지 않습니다. 처리 중 워커가 죽으면 running 으로 남으므로 시작 시각을 함께 적어 두고 오래된 것을 되돌리는 정리 작업을 둡니다.')
# 10
b.choice('데드락을 줄이는 설계', '5번 실습처럼 반대 방향 이체가 동시에 돌 때 데드락이 **덜 나게** 하는 방법으로 가장 알맞은 것은?', '두 트랜잭션이 같은 두 행을 어떤 순서로 잠그는지 보세요.',
         ["보내는 쪽·받는 쪽과 상관없이 항상 id 가 작은 계좌부터 갱신한다", "트랜잭션 중간에 SLEEP 을 더 길게 넣어 두 이체가 겹치지 않게 한다", "격리 수준을 SERIALIZABLE 로 올려 두 이체가 차례로 실행되게 한다", "accounts 의 PRIMARY KEY 를 없애 행 락 대신 가벼운 락이 걸리게 한다"], 0,
         '두 트랜잭션이 같은 행들을 **같은 순서로** 잠그면 서로 상대를 기다리는 원형 대기가 생기지 않습니다. 트랜잭션을 짧게 하는 것도 도움이 됩니다. SLEEP 을 늘리면 겹치는 시간이 길어져 더 자주 나고, SERIALIZABLE 은 읽기도 잠가 데드락이 오히려 늘 수 있습니다. 순서를 통일해도 다른 경로에서 날 수 있으므로 재시도는 그대로 둡니다.')

if __name__ == '__main__':
    preview(b)
