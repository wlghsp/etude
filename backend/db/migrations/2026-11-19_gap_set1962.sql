-- 세트 1962. 여러 번 실행해도 안전하다 (NOT EXISTS 가드). 원본: scripts/content-gen 의 세트 정의(502~504 는 gen_pilot_sets.py, 그 밖은 new_sets/set1962.py). 새 설치는 02_content_snapshot.sql. docs/specs/spec_pilot_gap_sets.md
INSERT INTO quest_set (id, title, description, sandbox_type, category)
SELECT 1962, '설계 한 판: 1원도 사라지지 않는 지갑, 잔액과 원장', '충전하고 보내고 결제하는 지갑을 설계합니다. 느린 것은 고치면 되지만 **안 맞는 돈**은 어디서 틀렸는지 찾아야 합니다. 그래서 처음부터 찾을 수 있게 만듭니다. 진짜 MariaDB 에서 두 번 직접 해 봅니다.', 'linux-db', '시스템 설계'
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest_set WHERE id = 1962);
UPDATE quest_set SET display_order = 0, unit_id = (SELECT id FROM unit WHERE id = 256), icon = '👛' WHERE id = 1962;
ALTER TABLE quest_set ADD COLUMN IF NOT EXISTS use_case VARCHAR(255) NULL;
UPDATE quest_set SET use_case = '포인트, 재고, 쿠폰처럼 숫자가 틀리면 안 되는 것을 다룰 때 틀린 곳을 되짚을 수 있는 구조를 고를 수 있어요.' WHERE id = 1962;

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1962, 1, '어려운 것은 양일까, 정확함일까', '**지갑 서비스** · 사용자 300만 명, 하루 보내기와 결제가 500만 건, 붐빌 때 1초에 300건입니다.

붐빌 때 1초에 300건입니다. 동료가 "돈을 다루니 처음부터 DB 를 여러 대로 샤딩하자" 고 합니다. 가장 알맞은 답은 무엇일까요?', '1초에 300건은 DB 한 대가 버틸 만한 양인가요? 샤딩하면 두 사람 사이의 보내기는 어떻게 되나요?', NULL, NULL, '[]', 'choice', '["샤딩한다. 돈은 중요하니 가장 튼튼하고 큰 회사들이 쓰는 구조로 시작해야 한다", "DB 한 대와 복제본으로 시작한다. 한 트랜잭션으로 두 계좌를 함께 바꿀 수 있는 것이 훨씬 값지다", "DB 대신 메모리 저장소를 쓴다. 1초에 300건을 가장 빠르게 처리하고, 한가할 때 한꺼번에 DB 로 옮긴다", "보내기를 큐에 모아 하루에 한 번 처리한다. 겹칠 일이 없어 틀리지 않는다"]', 1, '1초 300건은 한 대로 넉넉합니다. 그런데 샤딩하면 보내는 사람과 받는 사람이 **다른 서버**에 있게 되어, 가장 든든한 도구인 트랜잭션을 잃습니다. 필요하지 않은 확장을 사려고 가장 필요한 것을 파는 셈입니다.

- 메모리에 두면 서버가 꺼질 때 돈이 사라집니다.
- 하루에 한 번은 은행끼리의 정산에는 맞지만, 친구에게 보낸 돈이 내일 도착합니다.

10배, 100배가 되면 그때 사용자로 나눕니다. "**언제 바꿀지**" 를 숫자로 적어 두면 충분합니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1962 AND order_index = 1);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1962, 2, '잔액만 있는 표', '**지갑 서비스** · 사용자 300만 명, 하루 보내기와 결제가 500만 건, 붐빌 때 1초에 300건입니다.

처음 만든 표는 `account(id, balance)` 하나였습니다. 어느 날 한 고객이 "3만 원이 모자라요" 라고 합니다. DB 에는 지금 잔액 12,000원만 있습니다. 무엇을 했어야 할까요?', '잔액 12,000 이라는 숫자는 어떻게 만들어진 것인가요? 그 과정이 어디에 남아 있나요?', NULL, NULL, '[]', 'choice', '["돈이 움직일 때마다 어느 계좌에서 얼마가 드나들었는지 줄을 덧붙이고, 잔액은 그 합과 늘 같게 한다", "잔액을 고칠 때마다 앱 서버의 로그에 한 줄씩 남긴다", "밤마다 잔액 표를 통째로 복사해 날짜별로 보관하고, 문의가 오면 어제의 잔액과 견줘 얼마나 달라졌는지 본다", "잔액 열을 둘로 만들어 같은 값을 적고, 서로 다르면 알린다"]', 0, '잔액은 **결과**이고, 드나든 기록이 **원인**입니다. 원인이 있으면 결과를 언제든 다시 만들고 견줄 수 있습니다. 이 기록을 원장이라고 부릅니다. 원장과 잔액은 한 트랜잭션에서 함께 써야 어긋나지 않습니다.

- 앱의 로그는 DB 와 따로 저장됩니다. 잔액은 바뀌었는데 로그를 남기기 전에 서버가 죽을 수 있습니다.
- 밤마다 복사하면 어제와 오늘이 다른 것은 알지만, 낮의 200건 가운데 무엇이 틀렸는지는 모릅니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1962 AND order_index = 2);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1962, 3, '돈을 옮기는 한 번의 트랜잭션', 'DB `wallet` 에 계좌(`account`), 보내기(`transfer`), 원장(`entry`) 표가 있습니다. `/srv/lab/transfer.sql` 은 돈을 보내는 프로시저 `send(보내기번호, 보내는계좌, 받는계좌, 금액)` 를 만듭니다.

지금은 **잔액이 모자라도** 보내지고, **원장에 아무것도 남지 않습니다**. 둘을 고치세요. 파일을 고친 뒤 `mariadb wallet < /srv/lab/transfer.sql` 로 다시 만들고, 아래처럼 불러 봅니다.

```
mariadb wallet -e "CALL send(''t-1'', 1, 2, 3000); SELECT * FROM account; SELECT * FROM entry"
```

1번 계좌에는 10,000원이 있습니다. 잘 되면 999,999원을 보내 보고, `t-1` 을 한 번 더 불러 보세요.

`/srv/lab/transfer.sql` 에 뼈대가 있습니다. `TODO` 라고 적힌 두 곳만 채우면 됩니다.', '모자라면 `UPDATE` 가 한 줄도 바꾸지 않게 하면, 바로 아래의 `ROW_COUNT() = 0` 이 알아챕니다.', '# 확인과 빼기가 한 문장이라 두 보내기가 겹쳐도 잔액이 0 아래로 내려가지 않는다
```edit /srv/lab/transfer.sql
   INSERT INTO transfer VALUES (p_id, NOW());          -- 같은 번호가 다시 오면 여기서 멈춘다
-  -- TODO 1: 보내는 사람의 잔액을 p_amount 만큼 줄인다. 잔액이 모자라면 한 줄도 바뀌지 않게 WHERE 에 조건을 더한다
-  UPDATE account SET balance = balance - p_amount WHERE id = p_from;
+  UPDATE account SET balance = balance - p_amount WHERE id = p_from AND balance >= p_amount;
   IF ROW_COUNT() = 0 THEN SIGNAL SQLSTATE ''45000'' SET MESSAGE_TEXT = ''잔액이 모자랍니다''; END IF;
```

# 돈은 생기거나 사라지지 않고 옮겨 갈 뿐이다. 그래서 두 줄의 합은 언제나 0 이다
```edit /srv/lab/transfer.sql
   UPDATE account SET balance = balance + p_amount WHERE id = p_to;
-  -- TODO 2: entry 에 두 줄을 넣는다. 보낸 계좌는 -p_amount, 받은 계좌는 p_amount. 열은 (transfer_id, account_id, amount) 다
+  INSERT INTO entry (transfer_id, account_id, amount) VALUES (p_id, p_from, -p_amount), (p_id, p_to, p_amount);
   COMMIT;
```

mariadb wallet < /srv/lab/transfer.sql
mariadb wallet -e "CALL send(''t-1'', 1, 2, 3000); SELECT * FROM account; SELECT * FROM entry"

# 같은 번호로 다시 부르면 transfer 의 기본 키 때문에 처음부터 실패하고, 잔액이 모자라면 앞에서 넣은 transfer 줄까지 함께 되돌아간다.
# 앱은 "번호가 이미 있음" 을 받으면 오류가 아니라 이미 끝난 일로 다룬다', '["sh", "-c", "nohup mysqld_safe >/dev/null 2>&1 & for i in $(seq 1 60); do mariadb -e ''select 1'' >/dev/null 2>&1 && break; sleep 0.5; done; rm -rf /srv/lab /tmp/*.txt; mkdir -p /srv/lab; mariadb -e ''DROP DATABASE IF EXISTS wallet; CREATE DATABASE wallet''; mariadb wallet <<''SQL''\\nCREATE TABLE account (id INT PRIMARY KEY, owner VARCHAR(20), balance BIGINT NOT NULL) ENGINE=InnoDB;\\nCREATE TABLE transfer (id VARCHAR(40) PRIMARY KEY, at DATETIME NOT NULL) ENGINE=InnoDB;\\nCREATE TABLE entry (n BIGINT AUTO_INCREMENT PRIMARY KEY, transfer_id VARCHAR(40) NOT NULL, account_id INT NOT NULL, amount BIGINT NOT NULL, KEY (account_id)) ENGINE=InnoDB;\\nINSERT INTO account VALUES (1,''minji'',10000),(2,''junho'',5000),(3,''seoyeon'',0);\\nSQL\\nmkdir -p /srv/lab; cat > /srv/lab/transfer.sql <<''SKELETON''\\n-- 사용: mariadb wallet < /srv/lab/transfer.sql      보내기 프로시저를 (다시) 만든다\\nDELIMITER //\\nCREATE OR REPLACE PROCEDURE send(p_id VARCHAR(40), p_from INT, p_to INT, p_amount BIGINT)\\nBEGIN\\n  DECLARE EXIT HANDLER FOR SQLEXCEPTION BEGIN ROLLBACK; RESIGNAL; END;\\n  START TRANSACTION;\\n  INSERT INTO transfer VALUES (p_id, NOW());          -- 같은 번호가 다시 오면 여기서 멈춘다\\n  -- TODO 1: 보내는 사람의 잔액을 p_amount 만큼 줄인다. 잔액이 모자라면 한 줄도 바뀌지 않게 WHERE 에 조건을 더한다\\n  UPDATE account SET balance = balance - p_amount WHERE id = p_from;\\n  IF ROW_COUNT() = 0 THEN SIGNAL SQLSTATE ''45000'' SET MESSAGE_TEXT = ''잔액이 모자랍니다''; END IF;\\n  UPDATE account SET balance = balance + p_amount WHERE id = p_to;\\n  -- TODO 2: entry 에 두 줄을 넣는다. 보낸 계좌는 -p_amount, 받은 계좌는 p_amount. 열은 (transfer_id, account_id, amount) 다\\n  COMMIT;\\nEND//\\nDELIMITER ;\\nSKELETON\\nchmod +x /srv/lab/transfer.sql"]', '["sh", "-c", "( a=$(( $(date +%N | sed \\"s/^0*//\\") % 900 + 100 )); t=g$(date +%s%N); mariadb -N wallet -e \\"INSERT IGNORE INTO account VALUES (901,''g1'',0),(902,''g2'',0); UPDATE account SET balance=5000 WHERE id IN (901,902)\\"; mariadb -N wallet -e \\"CALL send(''$t'', 901, 902, $a)\\" && [ \\"$(mariadb -N wallet -e \\"SELECT GROUP_CONCAT(balance ORDER BY id) FROM account WHERE id IN (901,902)\\")\\" = \\"$((5000 - a)),$((5000 + a))\\" ] && [ \\"$(mariadb -N wallet -e \\"SELECT GROUP_CONCAT(account_id, '':'', amount ORDER BY account_id) FROM entry WHERE transfer_id=''$t''\\")\\" = \\"901:-$a,902:$a\\" ] ) && ( t=h$(date +%s%N); mariadb -N wallet -e \\"INSERT IGNORE INTO account VALUES (903,''g3'',0),(904,''g4'',0); UPDATE account SET balance=700 WHERE id IN (903,904)\\"; mariadb -N wallet -e \\"CALL send(''$t'', 903, 904, 701)\\" 2>/dev/null; [ \\"$(mariadb -N wallet -e \\"SELECT GROUP_CONCAT(balance ORDER BY id) FROM account WHERE id IN (903,904)\\")\\" = \\"700,700\\" ] && [ \\"$(mariadb -N wallet -e \\"SELECT (SELECT COUNT(*) FROM entry WHERE transfer_id=''$t'') + (SELECT COUNT(*) FROM transfer WHERE id=''$t'')\\")\\" = 0 ] && mariadb -N wallet -e \\"CALL send(''$t'', 903, 904, 700)\\" 2>/dev/null && [ \\"$(mariadb -N wallet -e \\"SELECT balance FROM account WHERE id=903\\")\\" = 0 ] )"]', 'terminal', NULL, NULL, NULL, NULL, NULL, '[{"label": "보내면 두 잔액이 함께 바뀌고 원장에 합이 0 인 두 줄이 남는다", "cmd": ["sh", "-c", "a=$(( $(date +%N | sed \\"s/^0*//\\") % 900 + 100 )); t=g$(date +%s%N); mariadb -N wallet -e \\"INSERT IGNORE INTO account VALUES (901,''g1'',0),(902,''g2'',0); UPDATE account SET balance=5000 WHERE id IN (901,902)\\"; mariadb -N wallet -e \\"CALL send(''$t'', 901, 902, $a)\\" && [ \\"$(mariadb -N wallet -e \\"SELECT GROUP_CONCAT(balance ORDER BY id) FROM account WHERE id IN (901,902)\\")\\" = \\"$((5000 - a)),$((5000 + a))\\" ] && [ \\"$(mariadb -N wallet -e \\"SELECT GROUP_CONCAT(account_id, '':'', amount ORDER BY account_id) FROM entry WHERE transfer_id=''$t''\\")\\" = \\"901:-$a,902:$a\\" ]"]}, {"label": "잔액이 모자라면 아무것도 바뀌지 않는다", "cmd": ["sh", "-c", "t=h$(date +%s%N); mariadb -N wallet -e \\"INSERT IGNORE INTO account VALUES (903,''g3'',0),(904,''g4'',0); UPDATE account SET balance=700 WHERE id IN (903,904)\\"; mariadb -N wallet -e \\"CALL send(''$t'', 903, 904, 701)\\" 2>/dev/null; [ \\"$(mariadb -N wallet -e \\"SELECT GROUP_CONCAT(balance ORDER BY id) FROM account WHERE id IN (903,904)\\")\\" = \\"700,700\\" ] && [ \\"$(mariadb -N wallet -e \\"SELECT (SELECT COUNT(*) FROM entry WHERE transfer_id=''$t'') + (SELECT COUNT(*) FROM transfer WHERE id=''$t'')\\")\\" = 0 ] && mariadb -N wallet -e \\"CALL send(''$t'', 903, 904, 700)\\" 2>/dev/null && [ \\"$(mariadb -N wallet -e \\"SELECT balance FROM account WHERE id=903\\")\\" = 0 ]"]}]', '[{"title": "MariaDB: Transactions", "url": "https://mariadb.com/kb/en/transactions/"}, {"title": "Stripe: Idempotent requests", "url": "https://docs.stripe.com/api/idempotent_requests"}]'
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1962 AND order_index = 3);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1962, 4, '안 맞는 계좌 찾기', '원장을 남기기 시작한 지 한 달이 되었습니다. 그런데 누군가 급한 고객 문의에 답하느라 DB 에서 **잔액만 손으로 고친** 일이 있었다고 합니다.

DB `wallet` 의 `account.balance` 는 그 계좌의 `entry.amount` 를 모두 더한 값과 같아야 합니다. **다른 계좌가 딱 하나** 있습니다. 그 계좌의 번호를 `/tmp/bad.txt` 에 적으세요.', '계좌마다 `SUM(amount)` 를 구해 `balance` 와 견줍니다. 모은 값으로 거를 때는 `HAVING` 을 씁니다.', 'mariadb wallet -e "
SELECT a.id, a.balance, SUM(e.amount) AS ledger
FROM account a JOIN entry e ON e.account_id = a.id
GROUP BY a.id, a.balance
HAVING a.balance <> SUM(e.amount)"

# 결과에 나온 번호를 적는다
mariadb -N wallet -e "SELECT a.id FROM account a JOIN entry e ON e.account_id = a.id GROUP BY a.id, a.balance HAVING a.balance <> SUM(e.amount)" > /tmp/bad.txt
cat /tmp/bad.txt

# 이 질문을 밤마다 돌리면 사람이든 버그든 하루 안에 드러난다. 원장이 없었다면 물어볼 상대조차 없다', '["sh", "-c", "nohup mysqld_safe >/dev/null 2>&1 & for i in $(seq 1 60); do mariadb -e ''select 1'' >/dev/null 2>&1 && break; sleep 0.5; done; rm -rf /srv/lab /tmp/*.txt; mkdir -p /srv/lab; mariadb -e ''DROP DATABASE IF EXISTS wallet; CREATE DATABASE wallet''; mariadb wallet <<''SQL''\\nCREATE TABLE account (id INT PRIMARY KEY, owner VARCHAR(20), balance BIGINT NOT NULL) ENGINE=InnoDB;\\nCREATE TABLE transfer (id VARCHAR(40) PRIMARY KEY, at DATETIME NOT NULL) ENGINE=InnoDB;\\nCREATE TABLE entry (n BIGINT AUTO_INCREMENT PRIMARY KEY, transfer_id VARCHAR(40) NOT NULL, account_id INT NOT NULL, amount BIGINT NOT NULL, KEY (account_id)) ENGINE=InnoDB;\\nINSERT INTO account SELECT seq, CONCAT(''user'', seq), 0 FROM seq_1_to_200;\\nINSERT INTO entry (transfer_id, account_id, amount) SELECT CONCAT(''c'', seq), seq, 100000 FROM seq_1_to_200;\\nINSERT INTO entry (transfer_id, account_id, amount) SELECT CONCAT(''m'', seq), 1 + (seq * 37) % 200, -(1 + seq % 90) * 10 FROM seq_1_to_3000;\\nINSERT INTO entry (transfer_id, account_id, amount) SELECT CONCAT(''m'', seq), 1 + (seq * 53) % 200, (1 + seq % 90) * 10 FROM seq_1_to_3000;\\nUPDATE account a SET balance = (SELECT SUM(amount) FROM entry e WHERE e.account_id = a.id);\\nUPDATE account SET balance = balance + 30000 WHERE id = 1 + UNIX_TIMESTAMP() % 200;\\nSQL"]', '["sh", "-c", "( [ \\"$(tr -d \\"[:space:]\\" < /tmp/bad.txt)\\" = \\"$(mariadb -N wallet -e \\"SELECT a.id FROM account a JOIN entry e ON e.account_id = a.id GROUP BY a.id, a.balance HAVING a.balance <> SUM(e.amount)\\")\\" ] )"]', 'terminal', NULL, NULL, NULL, NULL, NULL, '[{"label": "원장과 잔액이 다른 계좌를 적었다", "cmd": ["sh", "-c", "[ \\"$(tr -d \\"[:space:]\\" < /tmp/bad.txt)\\" = \\"$(mariadb -N wallet -e \\"SELECT a.id FROM account a JOIN entry e ON e.account_id = a.id GROUP BY a.id, a.balance HAVING a.balance <> SUM(e.amount)\\")\\" ]"]}]', '[{"title": "MariaDB: Transactions", "url": "https://mariadb.com/kb/en/transactions/"}, {"title": "Stripe: Idempotent requests", "url": "https://docs.stripe.com/api/idempotent_requests"}]'
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1962 AND order_index = 4);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1962, 5, '잘못 보낸 돈', '**지갑 서비스** · 사용자 300만 명, 하루 보내기와 결제가 500만 건, 붐빌 때 1초에 300건입니다.

프로그램 버그로 어제 30명에게 1,000원씩 두 번 입금되었습니다. 원장에도 두 번씩 적혀 있습니다. 어떻게 바로잡을까요?', '어제 저녁 고객이 내려받은 거래 내역에는 두 줄이 다 있습니다. 오늘 한 줄이 사라지면요?', NULL, NULL, '[]', 'choice', '["원장에서 잘못 들어간 30줄을 찾아 지우고, 잔액도 1,000원씩 줄여 처음부터 없던 일로 만든다", "−1,000원짜리 \\"바로잡음\\" 줄을 30개 덧붙이고, 원래 줄의 번호를 함께 적는다", "원장의 잘못된 줄의 금액을 0 으로 고치고 이유를 적는다", "원장은 그대로 두고 잔액만 1,000원씩 줄인다"]', 1, '원장은 **지나간 일의 기록**이라 고치거나 지우지 않습니다. 두 번 들어온 것도, 바로잡은 것도 실제로 있었던 일입니다. 덧붙이면 잔액은 맞고, 누가 언제 왜 바로잡았는지도 남습니다.

- 지우거나 0 으로 고치면 고객이 가진 내역과 달라지고, 어제의 마감 숫자도 바뀝니다.
- 잔액만 줄이면 앞의 실습에서 찾은 것과 똑같은 "안 맞는 계좌" 가 30개 생깁니다.

이미 돈을 써서 잔액이 1,000원보다 적은 사람은 어떻게 할지도 정해야 합니다. 이것은 코드가 아니라 회사가 정할 일이니 먼저 물어보세요.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1962 AND order_index = 5);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1962, 6, '한 계좌에 모두가 몰릴 때', '**지갑 서비스** · 사용자 300만 명, 하루 보내기와 결제가 500만 건, 붐빌 때 1초에 300건입니다.

결제할 때마다 수수료 10원을 **회사 계좌 하나**에 더합니다. 큰 행사 날 결제가 1초에 3,000건으로 늘자, 사용자들의 계좌는 저마다 다른데도 결제가 줄줄이 느려졌습니다. 왜이고, 어떻게 할까요?', '3,000건의 트랜잭션이 모두 고치는 한 줄이 있나요? 회사는 수수료 잔액을 1초마다 봐야 할까요?', NULL, NULL, '[]', 'choice', '["모두가 회사 계좌 한 줄의 잠금을 기다린다. 수수료는 원장 줄만 덧붙이고, 잔액은 모아서 한 번에 더한다", "DB 의 CPU 가 모자라다. 더 큰 서버로 바꾸면 줄이 사라진다", "원장이 너무 커져 줄을 덧붙이는 데 오래 걸린다. 한 달이 지난 줄을 다른 표로 옮겨 작게 만든다", "트랜잭션이 너무 길다. 잔액 바꾸기와 원장 쓰기를 서로 다른 트랜잭션으로 나눠 저마다 짧게 만든다"]', 0, '한 줄을 고치는 트랜잭션은 앞 트랜잭션이 끝날 때까지 기다립니다. 한 건이 1ms 만 잡고 있어도 1초에 1,000건이 끝입니다. 반면 **덧붙이기**는 서로 기다리지 않습니다. 회사 계좌의 잔액은 1분마다 원장을 합쳐 더하면 됩니다.

- 큰 서버도 줄 서기를 없애지 못합니다. CPU 는 한가한데 느린 것이 이 문제의 특징입니다.
- 트랜잭션을 나누면 그 사이에 죽었을 때 원장과 잔액이 어긋납니다.

왜 사용자 계좌에는 이렇게 하지 않을까요? 사용자의 잔액은 **0 아래로 내려가지 않는지** 바로 확인해야 하기 때문입니다. 회사 계좌는 받기만 합니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1962 AND order_index = 6);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1962, 7, '은행에서 돈을 가져와 충전하기', '**지갑 서비스** · 사용자 300만 명, 하루 보내기와 결제가 500만 건, 붐빌 때 1초에 300건입니다.

충전은 바깥의 은행을 부릅니다. 은행을 부르는 동안 답이 끊길 수 있으니, 부르기 전에 흔적을 남기고 잔액은 은행의 결과가 확실해진 뒤에 올립니다.', '서버가 은행을 부른 직후에 죽는다면, 다시 켜졌을 때 무엇을 보고 이어 갈까요?', NULL, NULL, '[]', 'order', '["은행에 충전 번호를 함께 보내 돈을 요청한다", "한 트랜잭션으로 원장 두 줄, 잔액, 충전 상태 \\"끝남\\" 을 함께 쓴다", "충전 번호와 상태 \\"확인 중\\" 을 우리 DB 에 저장한다", "밤에 은행이 준 거래 목록과 우리 원장을 한 줄씩 맞춰 본다", "답이 없으면 같은 번호로 은행에 결과를 물어본다"]', NULL, '"확인 중" 을 먼저 남겨 두면, 죽었다 살아난 서버가 "확인 중" 인 것을 모아 은행에 물어볼 수 있습니다. 답이 없다고 실패로 치고 새 번호로 다시 부르면 돈이 두 번 나갑니다.

마지막의 맞춰 보기는 앞의 모든 단계가 옳더라도 합니다. 앞의 단계들은 **우리가 생각한 실수**만 막고, 맞춰 보기는 생각하지 못한 실수를 찾습니다.', '[2, 0, 4, 1, 3]', NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1962 AND order_index = 7);

ALTER TABLE quest ADD COLUMN IF NOT EXISTS code_editor JSON NULL;
UPDATE quest SET code_editor = '{"kind": "file", "files": ["/srv/lab/transfer.sql"], "runs": ["mariadb wallet < /srv/lab/transfer.sql", "mariadb wallet -e \\"CALL send(''t-1'', 1, 2, 3000); SELECT * FROM account; SELECT * FROM entry\\""]}' WHERE quest_set_id = 1962 AND order_index = 3;
