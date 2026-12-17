-- 세트 1653. 여러 번 실행해도 안전하다 (NOT EXISTS 가드). 원본: scripts/content-gen 의 세트 정의(502~504 는 gen_pilot_sets.py, 그 밖은 new_sets/set1653.py). 새 설치는 02_content_snapshot.sql. docs/specs/spec_pilot_gap_sets.md
INSERT INTO quest_set (id, title, description, sandbox_type, category)
SELECT 1653, '타임아웃·재시도·멱등성 1: Retry-After, 멱등 키, 시간 제한, 지수 백오프', '호출이 실패하거나 느릴 때 "다시 보내도 되는가, 언제 다시 보내는가, 얼마나 기다리는가" 를 다룹니다. Retry-After 를 지켜 재시도하고, 응답을 못 받은 주문을 멱등 키로 중복 없이 다시 보내고, 시도마다 시간 제한을 걸고, 지수 백오프로 간격을 늘립니다.', 'linux-comm', '서비스 간 통신'
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest_set WHERE id = 1653);
UPDATE quest_set SET display_order = 40, unit_id = (SELECT id FROM unit WHERE id = 184), icon = '🔁' WHERE id = 1653;
ALTER TABLE quest_set ADD COLUMN IF NOT EXISTS use_case VARCHAR(255) NULL;
UPDATE quest_set SET use_case = '결제·주문처럼 두 번 실행되면 안 되는 호출을 안전하게 재시도하고, 장애 중인 서비스에 재시도가 몰려 더 무너지지 않게 할 수 있어요.' WHERE id = 1653;

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1653, 1, '재시도해도 되는 실패', '주문 서비스가 결제 API 를 부릅니다. 다음 응답 가운데 **같은 요청을 그대로 다시 보내 볼 만한** 것은?', '요청 자체가 잘못된 것인지, 서버 쪽 사정이 잠깐 나쁜 것인지 나눠 보세요.', NULL, NULL, '[]', 'choice', '["503 (Retry-After: 2)", "400 (요청의 금액 형식이 틀림)", "401 (요청에 인증 토큰이 없음)", "422 (계좌 잔액이 부족해 거절)"]', 0, '503·429·연결 끊김·시간 초과처럼 **일시적인** 실패는 기다렸다가 다시 보내면 성공할 수 있습니다. Retry-After 가 있으면 그만큼 기다립니다. 400·401·422 는 요청 내용이나 권한·업무 규칙 문제라 똑같이 다시 보내도 같은 답이 옵니다. 고친 뒤 새로 보내야 합니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1653 AND order_index = 1);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1653, 2, '지터를 섞는 이유', '서버가 잠깐 멈췄다 살아나자, 1만 개 클라이언트가 모두 "1초, 2초, 4초 뒤 재시도" 로 똑같이 다시 몰려와 또 쓰러졌습니다. 기다리는 시간에 무작위 값(지터)을 섞으면 무엇이 좋아지나?', '모두가 같은 순간에 실패했다면, 같은 규칙으로 기다린 뒤 언제 다시 오는지 생각해 보세요.', NULL, NULL, '[]', 'choice', '["실패한 요청 수 자체가 절반으로 줄어든다", "서버가 클라이언트별 순서를 지켜 처리한다", "재시도 횟수 제한이 없어도 안전해진다", "재시도가 같은 순간에 몰리지 않고 흩어진다"]', 3, '같은 시각에 실패한 클라이언트가 같은 간격으로 기다리면 다시 같은 순간에 몰립니다(몰려드는 무리, thundering herd). 지터는 기다리는 시간을 흩어 부하를 고르게 만듭니다. 재시도 횟수 제한·전체 시간 예산은 여전히 필요합니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1653 AND order_index = 2);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1653, 3, '바깥이 먼저 포기했을 때', '사용자 → A → B 로 부릅니다. A 는 B 응답을 2초까지 기다리고, B 는 DB 쿼리를 10초까지 기다립니다. DB 가 느려지면 생기는 일로 맞는 것은?', 'A 가 포기한 뒤에도 B 와 DB 는 무엇을 하고 있을지 보세요.', NULL, NULL, '[]', 'choice', '["A 가 B 의 10초 제한에 맞춰 함께 기다린다", "B 가 A 의 2초 제한을 알고 스스로 멈춘다", "A 가 포기한 뒤에도 B 는 헛일을 계속한다", "DB 쿼리가 2초 안에 끝나도록 자동으로 빨라진다"]', 2, '안쪽 제한이 바깥보다 길면, 바깥이 포기한 뒤에도 안쪽은 아무도 받지 않을 결과를 위해 자원을 씁니다. 재시도까지 붙으면 일이 몇 배로 쌓입니다. 안쪽으로 갈수록 제한을 짧게 하거나, gRPC 데드라인처럼 **남은 시간을 아래로 넘겨** 함께 멈추게 합니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1653 AND order_index = 3);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1653, 4, '멱등 키로 안전하게 다시 보내기', '주문 API 를 불렀는데 응답 대신 시간 초과가 났습니다. 주문이 만들어졌는지 모르므로 **처음과 같은 키**를 붙여 다시 보냅니다. 빈칸을 채우세요.', '서버가 "이 요청은 전에 본 것" 을 알아보게 하는 요청 머리글과, 일시적 실패 후 다시 보낼 때 기다릴 시간을 알려 주는 응답 머리글입니다.', NULL, NULL, '[]', 'fill', '["Idempotency-Key", "Retry-After", "X-Request-ID", "Keep-Alive", "If-Match", "Expires"]', NULL, '`Idempotency-Key` 가 같으면 서버는 새로 만들지 않고 처음 결과를 돌려줍니다. 그래서 "만들어졌는지 모르는" 실패 뒤에도 안전하게 다시 보낼 수 있습니다. `X-Request-ID` 는 추적용이라 중복을 막지 않습니다. `Retry-After` 는 몇 초(또는 언제) 뒤에 다시 보내라는 서버의 안내입니다.', '[0, 1]', 'curl -X POST localhost:8080/orders \\
  -H "{0}: 7f3c-2b91" \\
  -d ''{"item": "lamp", "qty": 1}''

# 503 응답에 붙어 오는 머리글: {1}: 2', NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1653 AND order_index = 4);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1653, 5, 'Retry-After 를 지키며 다시 시도하기', '이 터미널의 `http://localhost:8080` 은 실습용 서버입니다. 서버가 받은 요청은 `/var/log/commlab/http.log` 에 한 줄씩 남습니다(시각, 메서드, 경로, idem=Idempotency-Key).

`GET /flaky` 는 지금 몇 번 동안 `503` 과 함께 `Retry-After` 머리글을 돌려준 뒤에야 성공합니다. 성공한 응답 본문(JSON)**만** `/srv/lab/result.json` 에 저장하세요.

조건: 서버가 알려 준 만큼 기다렸다가 다시 보내고(서두르지 않기), 성공한 뒤에는 더 부르지 않습니다.', 'curl 에는 일시적 오류(503 등)를 다시 시도하는 옵션이 있고 Retry-After 도 지킵니다. 실패 응답 본문까지 파일에 섞이지 않게 하는 옵션도 함께 보세요.', 'curl -si localhost:8080/flaky | head -5                  # 503 과 Retry-After: 1 확인 (이것도 한 번의 시도. 채점은 이 한 번의 바로 다음 간격은 보지 않는다)
curl -sf --retry 5 localhost:8080/flaky > /srv/lab/result.json
cat /srv/lab/result.json
grep /flaky /var/log/commlab/http.log                      # 약 1초 간격

# --retry 는 408·429·500·502·503·504 를 일시 오류로 보고 Retry-After(없으면 1초부터 두 배씩)만큼 기다린다.
# -f 가 없으면 실패 응답 본문도 출력에 이어 붙는다', '["sh", "-c", "echo c2V0IC1lCmNkIC8KaWYgWyAtZiAvcnVuL2NvbW1sYWIvbGFiLWhhcHJveHkucGlkIF07IHRoZW4KICBwPSQoY2F0IC9ydW4vY29tbWxhYi9sYWItaGFwcm94eS5waWQpCiAgaWYga2lsbCAtMCAiJHAiIDI+L2Rldi9udWxsICYmIGdyZXAgLXEgaGFwcm94eSAvcHJvYy8kcC9jbWRsaW5lIDI+L2Rldi9udWxsOyB0aGVuIGtpbGwgLTkgIiRwIiAyPi9kZXYvbnVsbCB8fCB0cnVlOyBmaQogIHJtIC1mIC9ydW4vY29tbWxhYi9sYWItaGFwcm94eS5waWQKZmkKcm0gLXJmIC9zcnYvbGFiIC92YXIvdG1wLy5sYWJfKiAvdG1wLyoudHh0OyBta2RpciAtcCAvc3J2L2xhYgpLPSQoKCAyICsgUkFORE9NICUgMyApKQplY2hvICJ7XCJmbGFreVwiOiB7XCJmYWlsX2ZpcnN0XCI6ICRLLCBcInN0YXR1c1wiOiA1MDMsIFwicmV0cnlfYWZ0ZXJcIjogMX19IiA+IC9zcnYvbGFiL2h0dHAuanNvbgplY2hvICRLID4gL3Zhci90bXAvLmxhYl9rCgpjb21tLWxhYi1zdGFydCBodHRwID4vZGV2L251bGwK | base64 -d > /var/tmp/.s.sh && bash /var/tmp/.s.sh; rc=$?; rm -f /var/tmp/.s.sh; exit $rc"]', '["sh", "-c", "( [ \\"$(jq -r .ok /srv/lab/result.json 2>/dev/null)\\" = true ] ) && ( [ \\"$(grep -c \\" GET /flaky\\" /var/log/commlab/http.log)\\" = \\"$(jq -r .attempt /srv/lab/result.json)\\" ] ) && ( [ \\"$(grep \\" GET /flaky\\" /var/log/commlab/http.log | awk ''NR>1{printf \\"%.2f\\\\n\\", $1-p} {p=$1}'' | tail -n +2 | awk ''$1 < 0.9'' | wc -l)\\" = 0 ] && [ \\"$(grep -c \\" GET /flaky\\" /var/log/commlab/http.log)\\" -gt \\"$(cat /var/tmp/.lab_k)\\" ] )"]', 'terminal', NULL, NULL, NULL, NULL, NULL, '[{"label": "성공 응답만 저장했다", "cmd": ["sh", "-c", "[ \\"$(jq -r .ok /srv/lab/result.json 2>/dev/null)\\" = true ]"]}, {"label": "성공한 뒤에는 더 부르지 않았다", "cmd": ["sh", "-c", "[ \\"$(grep -c \\" GET /flaky\\" /var/log/commlab/http.log)\\" = \\"$(jq -r .attempt /srv/lab/result.json)\\" ]"]}, {"label": "Retry-After 만큼(1초) 기다리며 다시 보냈다", "cmd": ["sh", "-c", "[ \\"$(grep \\" GET /flaky\\" /var/log/commlab/http.log | awk ''NR>1{printf \\"%.2f\\\\n\\", $1-p} {p=$1}'' | tail -n +2 | awk ''$1 < 0.9'' | wc -l)\\" = 0 ] && [ \\"$(grep -c \\" GET /flaky\\" /var/log/commlab/http.log)\\" -gt \\"$(cat /var/tmp/.lab_k)\\" ]"]}]', '[{"title": "MDN: Retry-After", "url": "https://developer.mozilla.org/ko/docs/Web/HTTP/Reference/Headers/Retry-After"}, {"title": "IETF 초안: The Idempotency-Key HTTP Header Field", "url": "https://datatracker.ietf.org/doc/draft-ietf-httpapi-idempotency-key-header/"}, {"title": "AWS Builders'' Library: 타임아웃, 재시도, 지터를 사용한 백오프", "url": "https://aws.amazon.com/ko/builders-library/timeouts-retries-and-backoff-with-jitter/"}]'
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1653 AND order_index = 5);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1653, 6, '응답을 못 받은 주문을 중복 없이 다시 보내기', '이 터미널의 `http://localhost:8080` 은 실습용 서버입니다. 서버가 받은 요청은 `/var/log/commlab/http.log` 에 한 줄씩 남습니다(시각, 메서드, 경로, idem=Idempotency-Key).

`/srv/lab/order.json` 의 주문을 `POST /orders` 로 넣어야 합니다. 그런데 지금 이 서버는 **주문을 만든 뒤 응답을 보내기 전에** 실패하는 일이 있습니다(`504`). 클라이언트는 주문이 만들어졌는지 알 수 없습니다.

주문이 **딱 한 번만** 만들어지게 하면서, 성공 응답을 받아 그 `order_id` 를 `/srv/lab/order_id.txt` 에 적으세요. 실제로 만들어진 주문은 `/var/log/commlab/orders.log` 에서 볼 수 있습니다.

처음부터 다시 하려면 `comm-lab-start http` 로 서버를 새로 띄우세요(기록과 실패 횟수가 처음으로 돌아갑니다).', '처음 보낼 때부터 요청마다 붙이는 키 머리글이 있으면, 다시 보낼 때 서버가 같은 요청인지 알아봅니다.', 'KEY=$(cat /proc/sys/kernel/random/uuid)
for i in 1 2 3; do
  code=$(curl -s -o /tmp/r.json -w "%{http_code}" -X POST -H "Idempotency-Key: $KEY" -H "Content-Type: application/json" -d @/srv/lab/order.json localhost:8080/orders)
  echo "try $i: $code"; case $code in 200|201) break;; esac; sleep 1
done
jq -r .order_id /tmp/r.json > /srv/lab/order_id.txt
cat /var/log/commlab/orders.log      # 한 줄

# 키 없이 다시 보내면 504 뒤의 재시도가 주문을 하나 더 만든다. 같은 키면 서버가 처음 결과(200)를 돌려준다', '["sh", "-c", "echo c2V0IC1lCmNkIC8KaWYgWyAtZiAvcnVuL2NvbW1sYWIvbGFiLWhhcHJveHkucGlkIF07IHRoZW4KICBwPSQoY2F0IC9ydW4vY29tbWxhYi9sYWItaGFwcm94eS5waWQpCiAgaWYga2lsbCAtMCAiJHAiIDI+L2Rldi9udWxsICYmIGdyZXAgLXEgaGFwcm94eSAvcHJvYy8kcC9jbWRsaW5lIDI+L2Rldi9udWxsOyB0aGVuIGtpbGwgLTkgIiRwIiAyPi9kZXYvbnVsbCB8fCB0cnVlOyBmaQogIHJtIC1mIC9ydW4vY29tbWxhYi9sYWItaGFwcm94eS5waWQKZmkKcm0gLXJmIC9zcnYvbGFiIC92YXIvdG1wLy5sYWJfKiAvdG1wLyoudHh0OyBta2RpciAtcCAvc3J2L2xhYgplY2hvIGV5SnZjbVJsY25NaU9pQjdJbVpoYVd4ZllXWjBaWEpmWTI5dGJXbDBJam9nTVgxOSB8IGJhc2U2NCAtZCA+IC9zcnYvbGFiL2h0dHAuanNvbgoKY29tbS1sYWItc3RhcnQgaHR0cCA+L2Rldi9udWxsCklURU1TPSJsYW1wIGZhbiBkb2NrIGh1YiBjYWJsZSBzdGFuZCIKST0kKGVjaG8gJElURU1TIHwgdHIgJyAnICdcbicgfCBzaHVmIC1uMSk7IFE9JCgoIDEgKyBSQU5ET00gJSA5ICkpCmVjaG8gIntcIml0ZW1cIjogXCIkSVwiLCBcInF0eVwiOiAkUX0iID4gL3Nydi9sYWIvb3JkZXIuanNvbgo= | base64 -d > /var/tmp/.s.sh && bash /var/tmp/.s.sh; rc=$?; rm -f /var/tmp/.s.sh; exit $rc"]', '["sh", "-c", "( [ \\"$(grep -c . /var/log/commlab/orders.log)\\" = 1 ] && [ \\"$(jq -c \\"{item, qty}\\" /var/log/commlab/orders.log)\\" = \\"$(jq -c \\"{item, qty}\\" /srv/lab/order.json)\\" ] ) && ( grep \\" POST /orders\\" /var/log/commlab/http.log | grep -v \\"idem=-\\" | awk ''{print $NF}'' | sort | uniq -c | awk ''$1 >= 2'' | grep -q . ) && ( [ \\"$(tr -d \\"[:space:]\\" < /srv/lab/order_id.txt)\\" = \\"$(jq -r .order_id /var/log/commlab/orders.log)\\" ] )"]', 'terminal', NULL, NULL, NULL, NULL, NULL, '[{"label": "주문이 딱 한 번 만들어졌다", "cmd": ["sh", "-c", "[ \\"$(grep -c . /var/log/commlab/orders.log)\\" = 1 ] && [ \\"$(jq -c \\"{item, qty}\\" /var/log/commlab/orders.log)\\" = \\"$(jq -c \\"{item, qty}\\" /srv/lab/order.json)\\" ]"]}, {"label": "같은 멱등 키로 다시 보냈다", "cmd": ["sh", "-c", "grep \\" POST /orders\\" /var/log/commlab/http.log | grep -v \\"idem=-\\" | awk ''{print $NF}'' | sort | uniq -c | awk ''$1 >= 2'' | grep -q ."]}, {"label": "만들어진 주문의 order_id 를 적었다", "cmd": ["sh", "-c", "[ \\"$(tr -d \\"[:space:]\\" < /srv/lab/order_id.txt)\\" = \\"$(jq -r .order_id /var/log/commlab/orders.log)\\" ]"]}]', '[{"title": "MDN: Retry-After", "url": "https://developer.mozilla.org/ko/docs/Web/HTTP/Reference/Headers/Retry-After"}, {"title": "IETF 초안: The Idempotency-Key HTTP Header Field", "url": "https://datatracker.ietf.org/doc/draft-ietf-httpapi-idempotency-key-header/"}, {"title": "AWS Builders'' Library: 타임아웃, 재시도, 지터를 사용한 백오프", "url": "https://aws.amazon.com/ko/builders-library/timeouts-retries-and-backoff-with-jitter/"}]'
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1653 AND order_index = 6);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1653, 7, '시도마다 시간 제한을 걸고 세 번까지만 시도하기', '이 터미널의 `http://localhost:8080` 은 실습용 서버입니다. 서버가 받은 요청은 `/var/log/commlab/http.log` 에 한 줄씩 남습니다(시각, 메서드, 경로, idem=Idempotency-Key).

`/srv/lab/call.sh <ms>` 는 `GET /slow?ms=<ms>`(ms 만큼 늦게 답함)를 부르는데, 서버가 늦으면 하염없이 기다립니다. 다음처럼 고치세요.
- 한 번의 시도는 **1초**가 지나면 포기한다.
- 실패하면 다시 시도하되 **모두 3번**까지만 한다.
- 성공하면 응답 본문을 출력하고 종료 코드 0, 3번 모두 실패하면 **0이 아닌 종료 코드**로 끝낸다.

채점은 `sh /srv/lab/call.sh 150`(1.5초 안에 성공)과 `sh /srv/lab/call.sh 4321`(3번 시도 후 실패, 4.3초 안에 끝)을 직접 실행해 봅니다.', 'curl 의 `-m 초`(`--max-time`)는 전체 시간 제한이고, 시간이 지나면 종료 코드 28 로 끝납니다. `--retry` 도 시간 초과를 다시 시도하지만 시도 사이에 기다림(1초부터 두 배)이 붙어 이 문제의 시간 예산에 맞추기 어렵습니다. 반복문이 편합니다.', 'cat > /srv/lab/call.sh <<''EOF''
#!/bin/sh
for i in 1 2 3; do
  curl -sf -m 1 "localhost:8080/slow?ms=$1" && exit 0
done
exit 1
EOF
sh /srv/lab/call.sh 150; echo "rc=$?"
time sh /srv/lab/call.sh 4321; echo "rc=$?"   # 약 3초, rc=1

# 시간 제한이 없으면 느린 상대 하나 때문에 호출한 쪽의 연결·스레드가 모두 묶인다.
# 시도마다 제한 × 횟수가 곧 이 호출의 전체 시간 예산이다(여기서는 약 3초)', '["sh", "-c", "echo c2V0IC1lCmNkIC8KaWYgWyAtZiAvcnVuL2NvbW1sYWIvbGFiLWhhcHJveHkucGlkIF07IHRoZW4KICBwPSQoY2F0IC9ydW4vY29tbWxhYi9sYWItaGFwcm94eS5waWQpCiAgaWYga2lsbCAtMCAiJHAiIDI+L2Rldi9udWxsICYmIGdyZXAgLXEgaGFwcm94eSAvcHJvYy8kcC9jbWRsaW5lIDI+L2Rldi9udWxsOyB0aGVuIGtpbGwgLTkgIiRwIiAyPi9kZXYvbnVsbCB8fCB0cnVlOyBmaQogIHJtIC1mIC9ydW4vY29tbWxhYi9sYWItaGFwcm94eS5waWQKZmkKcm0gLXJmIC9zcnYvbGFiIC92YXIvdG1wLy5sYWJfKiAvdG1wLyoudHh0OyBta2RpciAtcCAvc3J2L2xhYgplY2hvIEl5RXZZbWx1TDNOb0NpTWc3SUtzN0pxcE9pQnphQ0F2YzNKMkwyeGhZaTlqWVd4c0xuTm9JRHpzcDREc2w3QWdiWE0rQ2lNZ0wzTnNiM2NnNjZXOElPdTJpT3VmckNEcnM3anJyTGpzbllRZzdMYWM2NkNsN1pXYzY0dWtMaURzcDREcXVJanNuWUFnN0l1YzZyQ0VJT3lnbk8yVm5PdVBoQ0RzbnF6c2k1enJqNFRyajRRZzdKZUc2NHVrTGdwamRYSnNJQzF6SUNKc2IyTmhiR2h2YzNRNk9EQTRNQzl6Ykc5M1AyMXpQU1F4SWdvPSB8IGJhc2U2NCAtZCA+IC9zcnYvbGFiL2NhbGwuc2gKCmNvbW0tbGFiLXN0YXJ0IGh0dHAgPi9kZXYvbnVsbAo= | base64 -d > /var/tmp/.s.sh && bash /var/tmp/.s.sh; rc=$?; rm -f /var/tmp/.s.sh; exit $rc"]', '["sh", "-c", "( S=$(date +%s.%N); out=$(timeout 5 sh /srv/lab/call.sh 150); rc=$?; E=$(date +%s.%N); [ $rc = 0 ] && [ \\"$(echo \\"$out\\" | jq -r .slept_ms 2>/dev/null)\\" = 150 ] && awk -v s=$S -v e=$E ''BEGIN{exit !(e-s < 1.5)}'' ) && ( B=$(grep -c \\"ms=4321 \\" /var/log/commlab/http.log); S=$(date +%s.%N); timeout 8 sh /srv/lab/call.sh 4321 >/dev/null 2>&1; rc=$?; E=$(date +%s.%N); A=$(grep -c \\"ms=4321 \\" /var/log/commlab/http.log); [ $rc != 0 ] && [ $rc != 124 ] && [ $((A - B)) = 3 ] && awk -v s=$S -v e=$E ''BEGIN{exit !(e-s < 4.3)}'' )"]', 'terminal', NULL, NULL, NULL, NULL, NULL, '[{"label": "빠른 응답은 1.5초 안에 본문을 출력하고 성공한다", "cmd": ["sh", "-c", "S=$(date +%s.%N); out=$(timeout 5 sh /srv/lab/call.sh 150); rc=$?; E=$(date +%s.%N); [ $rc = 0 ] && [ \\"$(echo \\"$out\\" | jq -r .slept_ms 2>/dev/null)\\" = 150 ] && awk -v s=$S -v e=$E ''BEGIN{exit !(e-s < 1.5)}''"]}, {"label": "느린 응답은 정확히 3번 시도하고 실패 코드로 끝난다", "cmd": ["sh", "-c", "B=$(grep -c \\"ms=4321 \\" /var/log/commlab/http.log); S=$(date +%s.%N); timeout 8 sh /srv/lab/call.sh 4321 >/dev/null 2>&1; rc=$?; E=$(date +%s.%N); A=$(grep -c \\"ms=4321 \\" /var/log/commlab/http.log); [ $rc != 0 ] && [ $rc != 124 ] && [ $((A - B)) = 3 ] && awk -v s=$S -v e=$E ''BEGIN{exit !(e-s < 4.3)}''"]}]', '[{"title": "MDN: Retry-After", "url": "https://developer.mozilla.org/ko/docs/Web/HTTP/Reference/Headers/Retry-After"}, {"title": "IETF 초안: The Idempotency-Key HTTP Header Field", "url": "https://datatracker.ietf.org/doc/draft-ietf-httpapi-idempotency-key-header/"}, {"title": "AWS Builders'' Library: 타임아웃, 재시도, 지터를 사용한 백오프", "url": "https://aws.amazon.com/ko/builders-library/timeouts-retries-and-backoff-with-jitter/"}]'
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1653 AND order_index = 7);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1653, 8, '지수 백오프로 간격을 늘려 다시 시도하기', '이 터미널의 `http://localhost:8080` 은 실습용 서버입니다. 서버가 받은 요청은 `/var/log/commlab/http.log` 에 한 줄씩 남습니다(시각, 메서드, 경로, idem=Idempotency-Key).

`GET /flaky` 가 몇 번 `503` 으로 실패한 뒤 성공합니다. 이번에는 `Retry-After` 가 **없습니다**. 다음 규칙의 지수 백오프로 다시 시도해 성공한 응답 본문을 `/srv/lab/result.json` 에 저장하세요.
- 첫 실패 뒤 **0.2초**, 그 뒤로는 기다리는 시간을 매번 **두 배**(0.2 → 0.4 → 0.8 → …)
- 지터를 섞어도 되지만 각 기다림은 정한 값의 ±20% 안
- 성공하면 멈춘다

처음부터 다시 하려면 `comm-lab-start http` 로 서버를 새로 띄우세요(기록과 실패 횟수가 처음으로 돌아갑니다).', '반복문 안에서 `sleep` 할 시간을 변수에 두고 실패할 때마다 두 배로 만드세요(`awk "BEGIN{print $w*2}"` 처럼 소수 계산). 요청 사이 간격은 `http.log` 의 시각으로 확인할 수 있습니다.', 'w=0.2
while ! curl -sf localhost:8080/flaky > /srv/lab/result.json; do
  sleep $w
  w=$(awk "BEGIN{print $w*2}")
done
cat /srv/lab/result.json
grep /flaky /var/log/commlab/http.log | awk ''NR>1{printf "%.2f\\n", $1-p} {p=$1}''   # 0.2 0.4 0.8 1.6 쯤

# 장애가 길수록 덜 자주 두드려 회복할 틈을 준다. 실제로는 최대 간격·최대 횟수(또는 전체 시간)도 함께 정한다', '["sh", "-c", "echo c2V0IC1lCmNkIC8KaWYgWyAtZiAvcnVuL2NvbW1sYWIvbGFiLWhhcHJveHkucGlkIF07IHRoZW4KICBwPSQoY2F0IC9ydW4vY29tbWxhYi9sYWItaGFwcm94eS5waWQpCiAgaWYga2lsbCAtMCAiJHAiIDI+L2Rldi9udWxsICYmIGdyZXAgLXEgaGFwcm94eSAvcHJvYy8kcC9jbWRsaW5lIDI+L2Rldi9udWxsOyB0aGVuIGtpbGwgLTkgIiRwIiAyPi9kZXYvbnVsbCB8fCB0cnVlOyBmaQogIHJtIC1mIC9ydW4vY29tbWxhYi9sYWItaGFwcm94eS5waWQKZmkKcm0gLXJmIC9zcnYvbGFiIC92YXIvdG1wLy5sYWJfKiAvdG1wLyoudHh0OyBta2RpciAtcCAvc3J2L2xhYgplY2hvIGV5Sm1iR0ZyZVNJNklIc2labUZwYkY5bWFYSnpkQ0k2SURRc0lDSnpkR0YwZFhNaU9pQTFNRE45ZlE9PSB8IGJhc2U2NCAtZCA+IC9zcnYvbGFiL2h0dHAuanNvbgoKY29tbS1sYWItc3RhcnQgaHR0cCA+L2Rldi9udWxsCg== | base64 -d > /var/tmp/.s.sh && bash /var/tmp/.s.sh; rc=$?; rm -f /var/tmp/.s.sh; exit $rc"]', '["sh", "-c", "( [ \\"$(jq -r .ok /srv/lab/result.json 2>/dev/null)\\" = true ] && [ \\"$(grep -c \\" GET /flaky\\" /var/log/commlab/http.log)\\" = 5 ] ) && ( grep \\" GET /flaky\\" /var/log/commlab/http.log | awk ''NR>1{printf \\"%.2f\\\\n\\", $1-p} {p=$1}'' > /tmp/.g; [ \\"$(grep -c . /tmp/.g)\\" = 4 ] && awk ''{w=0.2*2^(NR-1); if ($1 < w*0.75 || $1 > w*1.5+0.3) bad=1} END{exit bad}'' /tmp/.g )"]', 'terminal', NULL, NULL, NULL, NULL, NULL, '[{"label": "성공 응답만 저장했다", "cmd": ["sh", "-c", "[ \\"$(jq -r .ok /srv/lab/result.json 2>/dev/null)\\" = true ] && [ \\"$(grep -c \\" GET /flaky\\" /var/log/commlab/http.log)\\" = 5 ]"]}, {"label": "기다림이 0.2초부터 두 배씩 늘었다", "cmd": ["sh", "-c", "grep \\" GET /flaky\\" /var/log/commlab/http.log | awk ''NR>1{printf \\"%.2f\\\\n\\", $1-p} {p=$1}'' > /tmp/.g; [ \\"$(grep -c . /tmp/.g)\\" = 4 ] && awk ''{w=0.2*2^(NR-1); if ($1 < w*0.75 || $1 > w*1.5+0.3) bad=1} END{exit bad}'' /tmp/.g"]}]', '[{"title": "MDN: Retry-After", "url": "https://developer.mozilla.org/ko/docs/Web/HTTP/Reference/Headers/Retry-After"}, {"title": "IETF 초안: The Idempotency-Key HTTP Header Field", "url": "https://datatracker.ietf.org/doc/draft-ietf-httpapi-idempotency-key-header/"}, {"title": "AWS Builders'' Library: 타임아웃, 재시도, 지터를 사용한 백오프", "url": "https://aws.amazon.com/ko/builders-library/timeouts-retries-and-backoff-with-jitter/"}]'
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1653 AND order_index = 8);
