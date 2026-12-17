-- 세트 1568. 여러 번 실행해도 안전하다 (NOT EXISTS 가드). 원본: scripts/content-gen 의 세트 정의(502~504 는 gen_pilot_sets.py, 그 밖은 new_sets/set1568.py). 새 설치는 02_content_snapshot.sql. docs/specs/spec_pilot_gap_sets.md
INSERT INTO quest_set (id, title, description, sandbox_type, category)
SELECT 1568, '성능 테스트와 평가 1: 첫 토큰 시간, 꼬리 지연', 'LLM 기능이 얼마나 빠르고 얼마나 잘 맞는지 재는 법을 다룹니다. 퀴즈로 첫 토큰 시간(TTFT), 꼬리 지연(p95), 정답 모음으로 하는 회귀 평가, LLM 채점자의 치우침을 짚고, 스트리밍으로 두 모델의 첫 토큰 시간과 전체 시간을 재어 비교한 뒤, 지연 기록에서 p50·p95·p99 를 구해 평균이 숨기는 느린 요청을 찾습니다.', 'linux-ai', 'AI'
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest_set WHERE id = 1568);
UPDATE quest_set SET display_order = 100, unit_id = (SELECT id FROM unit WHERE id = 169), icon = '⏱️' WHERE id = 1568;
ALTER TABLE quest_set ADD COLUMN IF NOT EXISTS use_case VARCHAR(255) NULL;
UPDATE quest_set SET use_case = 'LLM 기능을 내놓기 전에 "얼마나 빨리 보이기 시작하나, 느린 요청은 얼마나 느리나" 를 숫자로 재고, 모델·설정을 바꿀 때 근거로 쓸 수 있어요.' WHERE id = 1568;

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1568, 1, '스트리밍이 줄이는 것', '채팅 화면에 답을 스트리밍(stream)으로 보여 주게 바꿨습니다. 크게 줄어드는 것은?', '모델이 답을 다 만드는 데 걸리는 시간 자체는 그대로입니다.', NULL, NULL, '[]', 'choice', '["모델이 답 전체를 다 만드는 데 걸리는 시간", "요청 하나에 드는 입력과 출력 토큰 수", "같은 시간에 서버가 받을 수 있는 요청 수", "첫 글자가 보이기까지 기다리는 시간"]', 3, '스트리밍은 만든 토큰을 조각으로 바로 보내므로 사용자가 첫 글자를 보는 시간(TTFT, time to first token)이 짧아집니다. 모델이 답 전체를 만드는 시간과 토큰 수(비용)는 그대로입니다. 체감 속도는 TTFT, 일괄 처리 속도는 전체 시간·초당 토큰으로 봅니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1568 AND order_index = 1);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1568, 2, '평균은 괜찮은데 느리다는 불만', '응답 시간 평균이 0.8초로 괜찮은데 "가끔 너무 느리다" 는 불만이 계속 옵니다. 먼저 볼 숫자는?', '대부분의 요청이 아니라 가장 느린 몇 퍼센트입니다.', NULL, NULL, '[]', 'choice', '["요청 전체의 평균 응답 시간", "가장 빨랐던 요청의 응답 시간", "p95·p99 같은 꼬리 지연", "하루 동안 받은 요청 수 합계"]', 2, '평균은 많은 빠른 요청에 묻혀 느린 꼬리를 숨깁니다. p95 는 "요청 100개 가운데 95개가 이 시간 안에 끝난다" 는 값이라, p95·p99 가 크면 일부 사용자가 자주 오래 기다린다는 뜻입니다. 응답 시간 목표(SLO)도 보통 p95·p99 로 정합니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1568 AND order_index = 2);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1568, 3, '몇 개 물어보고 배포', '프롬프트를 고친 뒤 질문 몇 개를 손으로 넣어 보니 좋아 보여 배포했습니다. 이 방식의 가장 큰 위험은?', '고치기 전에 잘 되던 것들은 확인했나요?', NULL, NULL, '[]', 'choice', '["토큰 비용이 두 배로 늘어나게 된다", "전에 맞던 질문이 틀려진 것을 놓친다", "모델이 프롬프트를 외워 버리게 된다", "배포가 늦어져 기다리는 사람이 생긴다"]', 1, '프롬프트·모델을 바꾸면 고치려던 사례는 좋아져도 다른 사례가 나빠지는 일(회귀)이 흔합니다. 정답이 있는 질문 모음(골든 셋)을 정해 두고 바꾸기 전과 뒤를 같은 모음으로 돌려 점수와 "새로 틀린 질문" 을 비교해야 합니다. 손으로 몇 개 보는 것은 맞는 사례만 보게 되기 쉽습니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1568 AND order_index = 3);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1568, 4, 'LLM 에게 두 답을 비교시킬 때', 'LLM 에게 "답 A 와 답 B 중 어느 쪽이 나은가" 를 채점시킵니다. 흔한 치우침을 줄이는 방법은?', 'LLM 채점자는 내용과 상관없는 것에도 끌립니다.', NULL, NULL, '[]', 'choice', '["순서를 바꿔 두 번 물어 결과를 맞춰 본다", "점수 범위를 1~100 으로 넓혀 더 세밀하게 받는다", "채점용 모델의 temperature 를 1 로 올린다", "두 답을 하나로 합쳐 한 번에 채점시킨다"]', 0, 'LLM 채점자는 먼저 나온 답(또는 뒤에 나온 답), 더 긴 답, 자기와 비슷한 말투의 답을 고르는 치우침이 있습니다. A·B 순서를 바꿔 두 번 묻고 결과가 엇갈리면 무승부로 보는 식으로 줄입니다. 정답이 분명한 일은 LLM 채점보다 정답 비교(정확히 맞음)가 낫습니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1568 AND order_index = 4);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1568, 5, '첫 토큰 시간 재기', '파이썬 SDK 로 첫 토큰 시간(TTFT)을 잽니다. 빈칸을 채우세요.', '시간을 재는 함수와, 조각으로 받는 옵션입니다.', NULL, NULL, '[]', 'fill', '["perf_counter", "stream", "sleep", "chunked", "clock", "async"]', NULL, '`time.perf_counter()` 는 짧은 시간을 재기 좋은 시계이고, `stream=True` 면 답이 조각(chunk)으로 옵니다. 첫 조각은 역할만 담고 내용이 빈 경우가 많으므로, 내용이 있는 첫 조각까지의 시간을 TTFT 로 봅니다.', '[0, 1]', 't0 = time.{0}()
for chunk in client.chat.completions.create(model=m, messages=msgs, {1}=True):
    if chunk.choices and chunk.choices[0].delta.content:
        ttft = time.perf_counter() - t0
        break', NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1568 AND order_index = 5);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1568, 6, '프롬프트를 바꿀 때의 평가', '프롬프트를 바꾸기 전후를 비교해 반영할지 정하는 순서를 놓으세요.', '비교하려면 같은 질문 모음으로 두 번 돌려야 합니다.', NULL, NULL, '[]', 'order', '["새 프롬프트로 같은 모음을 돌린다", "정답이 있는 질문 모음을 정한다", "점수와 새로 틀린 질문을 보고 정한다", "지금 프롬프트로 돌려 기준 점수를 남긴다"]', NULL, '질문 모음 정하기 → 지금 프롬프트로 기준 점수 → 같은 모음으로 새 프롬프트 → 점수와 새로 틀린 질문(회귀)을 보고 결정. 매번 같은 모음을 쓰고 temperature 를 0 으로 두어야 차이가 프롬프트 때문인지 알 수 있습니다(1569 실습 1).', '[1, 3, 0, 2]', NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1568 AND order_index = 6);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1568, 7, '두 모델의 첫 토큰 시간과 전체 시간 재기', '이 터미널에는 실습용 LLM 서버가 떠 있습니다(주소 `$OPENAI_BASE_URL` = `http://127.0.0.1:8080/v1`, 키 `$OPENAI_API_KEY`). 진짜 모델이 아니라 정해진 규칙으로 답하는 서버라 같은 요청에는 같은 답이 옵니다. 이 서버의 모델 `etude-a`, `etude-b` 는 진짜처럼 첫 토큰까지의 시간과 토큰마다 걸리는 시간이 정해져 있습니다(값은 재 보고 알아내세요).

`/srv/lab/bench.py` 는 두 모델에 같은 질문을 스트리밍으로 보냅니다. 두 `TODO` 를 채워 모델마다 첫 토큰 시간(`ttft_ms`)과 전체 시간(`total_ms`)을 밀리초 정수로 `/srv/lab/result.json` 에 남기세요. 첫 조각은 역할만 담고 내용이 빈 글이라, 내용이 있는 첫 조각까지를 재야 합니다.

`python3 /srv/lab/bench.py` 로 돌려 보고, 어느 모델이 먼저 보이기 시작하고 어느 모델이 먼저 끝나는지 비교해 보세요.', '첫 번째로만 적기: if first is None and chunk.choices and chunk.choices[0].delta.content: first = time.perf_counter(). 밀리초: round((first - t0) * 1000).', 'python3 - <<''EOF''
p = ''/srv/lab/bench.py''
s = open(p).read()
s = s.replace("""        pass
""", """        if first is None and chunk.choices and chunk.choices[0].delta.content:
            first = time.perf_counter()
""")
s = s.replace("""    # TODO 2: result[model] = {"ttft_ms": 첫 토큰까지, "total_ms": 끝까지} (밀리초, round 로 정수)
""", """    result[model] = {"ttft_ms": round((first - t0) * 1000), "total_ms": round((end - t0) * 1000)}
""")
open(p, ''w'').write(s)
EOF
python3 /srv/lab/bench.py
# etude-a: 첫 토큰은 늦지만(약 0.7초) 빨리 끝난다. etude-b: 바로 보이기 시작하지만 끝까지는 더 오래 걸린다

# 채팅처럼 사람이 보는 화면은 첫 토큰 시간, 일괄 처리는 전체 시간을 기준으로 모델을 고른다', '["sh", "-c", "echo c2V0IC1lCmNkIC8Kcm0gLXJmIC9zcnYvbGFiIC92YXIvdG1wLy5sYWJfKjsgbWtkaXIgLXAgL3Nydi9sYWIKZWNobyBhVzF3YjNKMElHcHpiMjRzSUhScGJXVUtabkp2YlNCdmNHVnVZV2tnYVcxd2IzSjBJRTl3Wlc1QlNRb0tZMnhwWlc1MElEMGdUM0JsYmtGSktDa0tjbVZ6ZFd4MElEMGdlMzBLWm05eUlHMXZaR1ZzSUdsdUlGc2laWFIxWkdVdFlTSXNJQ0psZEhWa1pTMWlJbDA2Q2lBZ0lDQjBNQ0E5SUhScGJXVXVjR1Z5Wmw5amIzVnVkR1Z5S0NrS0lDQWdJR1pwY25OMElEMGdUbTl1WlFvZ0lDQWdjM1J5WldGdElEMGdZMnhwWlc1MExtTm9ZWFF1WTI5dGNHeGxkR2x2Ym5NdVkzSmxZWFJsS0FvZ0lDQWdJQ0FnSUcxdlpHVnNQVzF2WkdWc0xDQnRaWE56WVdkbGN6MWJleUp5YjJ4bElqb2dJblZ6WlhJaUxDQWlZMjl1ZEdWdWRDSTZJQ0xyc0xEdGo2d2c3SnFVNjZDNTdKMkVJT3lWak91Z3BDRHNwSmdpZlYwc0lITjBjbVZoYlQxVWNuVmxLUW9nSUNBZ1ptOXlJR05vZFc1cklHbHVJSE4wY21WaGJUb0tJQ0FnSUNBZ0lDQWpJRlJQUkU4Z01Ub2c2NEswN0pxcDdKMjBJT3llaU91S2xDRHNzcXNnN0tHdzZyQ0JLR05vZFc1ckxtTm9iMmxqWlhNZzZyQ0FJT3llaU9xem9DQmphSFZ1YXk1amFHOXBZMlZ6V3pCZExtUmxiSFJoTG1OdmJuUmxiblFnNnJDQUlPdTVpQ0RxdUlEc25iUWc3SldFNjR1WUtleWR0QW9nSUNBZ0lDQWdJQ01nSUNBZ0lDQWdJQ0RzbUtnZzdJdWM2ckNCS0hScGJXVXVjR1Z5Wmw5amIzVnVkR1Z5S0NrcDdKMkVJR1pwY25OMElPeVhrQ0R0bFp3ZzY3S0k2NmVNSU95Z2dldUtsT3VMcEFvZ0lDQWdJQ0FnSUhCaGMzTUtJQ0FnSUdWdVpDQTlJSFJwYldVdWNHVnlabDlqYjNWdWRHVnlLQ2tLSUNBZ0lDTWdWRTlFVHlBeU9pQnlaWE4xYkhSYmJXOWtaV3hkSUQwZ2V5SjBkR1owWDIxeklqb2c3TEtySU8yR29PMkJzT3E1ak95bmdDd2dJblJ2ZEdGc1gyMXpJam9nNjRHZDZybU03S2VBZlNBbzY3Q0E2NmFzN0xTSUxDQnliM1Z1WkNEcm9ad2c3S0NWN0lpWUtRb0thbk52Ymk1a2RXMXdLSEpsYzNWc2RDd2diM0JsYmlnaUwzTnlkaTlzWVdJdmNtVnpkV3gwTG1wemIyNGlMQ0FpZHlJcExDQnBibVJsYm5ROU1Ta0tjSEpwYm5Rb2NtVnpkV3gwS1FvPSB8IGJhc2U2NCAtZCA+IC9zcnYvbGFiL2JlbmNoLnB5CmVjaG8gZXlKclpYbHpJam9nV3lKemF5MWxkSFZrWlMxc2IyTmhiQ0pkTENBaWJXOWtaV3h6SWpvZ2V5SmxkSFZrWlMxaElqb2dleUpqYjI1MFpYaDBJam9nTkRBNU5pd2dJblIwWm5SZmJYTWlPaUEzTURBc0lDSjBiMnRmYlhNaU9pQTFmU3dnSW1WMGRXUmxMV0lpT2lCN0ltTnZiblJsZUhRaU9pQTBNRGsyTENBaWRIUm1kRjl0Y3lJNklEWXdMQ0FpZEc5clgyMXpJam9nTkRWOWZTd2dJbkoxYkdWeklqb2dXM3NpYVdZaU9pQjdJbXhoYzNRaU9pQWlkWE5sY2lKOUxDQWljMkY1SWpvZ0l1dXdzTzJQckNEc29JVHNsNUFnNjdDVTY0Q1FJT3VDdE95YXFleWRoQ0Rxc29EdGhxRHRsWmpxczZBc0lPMkZqT3lLcE8yS3VPdWx2Q0RycXFqcmtaQWc3WWExNnJPODdaV2NJT3VTcEN3ZzdJS3M3SnFwN0o2UTZyQ0FJT3lnZ2V5ZGdDRHNpNXpxc0lUc2w1QWc3S0d3NnJpSTdKU3BJT3VDbU91SW9DRHJnclRyczdUcmdyVHNoTGpzbXBRdUluMWRMQ0FpWm1Gc2JHSmhZMnNpT2lBaTdLT0U3SWFoN1pXcDY0dUk2NHVrTGlEcXQ3Z2c3S2VJNjZ5NDdKZVE2NHFVSU91THRlMlZvQ0RzaUpnZzdKZUc3SXExNjR1STY0dWtMaUo5IHwgYmFzZTY0IC1kID4gL3Nydi9sYWIvbGxtLmpzb24KCmxsbS1sYWItc3RhcnQgPi9kZXYvbnVsbAo= | base64 -d > /var/tmp/.s.sh && bash /var/tmp/.s.sh; rc=$?; rm -f /var/tmp/.s.sh; exit $rc"]', '["sh", "-c", "( [ -s /var/log/etude-ai/requests.jsonl ] && jq -se ''any(.[]; .model == \\"etude-a\\" and .stream == true and .status == 200) and any(.[]; .model == \\"etude-b\\" and .stream == true and .status == 200)'' /var/log/etude-ai/requests.jsonl >/dev/null ) && ( jq -e ''(.[\\"etude-a\\"].ttft_ms | type == \\"number\\" and . >= 500) and (.[\\"etude-b\\"].ttft_ms | type == \\"number\\" and . < 400)'' /srv/lab/result.json >/dev/null ) && ( jq -e ''.[\\"etude-a\\"].total_ms < .[\\"etude-b\\"].total_ms and .[\\"etude-a\\"].total_ms >= .[\\"etude-a\\"].ttft_ms and .[\\"etude-b\\"].total_ms >= 1500'' /srv/lab/result.json >/dev/null )"]', 'terminal', NULL, NULL, NULL, NULL, NULL, '[{"label": "스트리밍 요청을 두 모델에 보냈다", "cmd": ["sh", "-c", "[ -s /var/log/etude-ai/requests.jsonl ] && jq -se ''any(.[]; .model == \\"etude-a\\" and .stream == true and .status == 200) and any(.[]; .model == \\"etude-b\\" and .stream == true and .status == 200)'' /var/log/etude-ai/requests.jsonl >/dev/null"]}, {"label": "첫 토큰 시간: etude-a 는 늦고(0.5초 넘게) etude-b 는 빠르다(0.4초 아래)", "cmd": ["sh", "-c", "jq -e ''(.[\\"etude-a\\"].ttft_ms | type == \\"number\\" and . >= 500) and (.[\\"etude-b\\"].ttft_ms | type == \\"number\\" and . < 400)'' /srv/lab/result.json >/dev/null"]}, {"label": "전체 시간: etude-a 가 etude-b 보다 먼저 끝난다", "cmd": ["sh", "-c", "jq -e ''.[\\"etude-a\\"].total_ms < .[\\"etude-b\\"].total_ms and .[\\"etude-a\\"].total_ms >= .[\\"etude-a\\"].ttft_ms and .[\\"etude-b\\"].total_ms >= 1500'' /srv/lab/result.json >/dev/null"]}]', '[{"title": "OpenAI API 문서: Latency optimization", "url": "https://platform.openai.com/docs/guides/latency-optimization"}, {"title": "OpenAI API 문서: Evals", "url": "https://platform.openai.com/docs/guides/evals"}]'
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1568 AND order_index = 7);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1568, 8, '지연 기록에서 꼬리 지연(p95·p99) 구하기', '`/srv/lab/latency.jsonl` 은 LLM 기능의 하루치 응답 시간 기록입니다(한 줄에 `{"route": "/chat", "ms": 812}`). 기록은 문제를 열 때마다 새로 만들어집니다.

`/srv/lab/pct.py` 의 두 `TODO` 를 채워 경로마다(이름 순) 한 줄씩 다음 꼴로 찍게 하세요.
`/chat avg=731 p50=702 p95=1180 p99=6420`

- 백분위수는 nearest-rank 방식: 정렬된 값에서 앞에서 `ceil(p/100 × 개수)` 번째 값(파이썬 목록 번호로는 그 수 빼기 1). `math.ceil` 은 올림입니다.
- 평균은 `round` 로 정수.

평균과 p99 를 견주어 보세요. 평균만 보면 느린 요청이 보이지 않습니다.', 'pct: return values[math.ceil(p / 100 * len(values)) - 1]. 찍기: print(f"{route} avg={round(sum(v) / len(v))} p50={pct(v, 50)} p95={pct(v, 95)} p99={pct(v, 99)}").', 'python3 - <<''EOF''
p = ''/srv/lab/pct.py''
s = open(p).read()
s = s.replace("""    # TODO 1
    return 0
""", """    return values[math.ceil(p / 100 * len(values)) - 1]
""")
s = s.replace("""    # TODO 2: 한 줄에 "경로 avg=평균 p50=… p95=… p99=…" 를 찍는다(평균은 round 로 정수)
""", """    print(f"{route} avg={round(sum(v) / len(v))} p50={pct(v, 50)} p95={pct(v, 95)} p99={pct(v, 99)}")
""")
open(p, ''w'').write(s)
EOF
python3 /srv/lab/pct.py

# 평균은 대부분의 빠른 요청에 묻혀 느린 꼬리를 숨긴다. 목표(SLO)와 알림은 p95·p99 로 잡는다', '["sh", "-c", "echo c2V0IC1lCmNkIC8Kcm0gLXJmIC9zcnYvbGFiIC92YXIvdG1wLy5sYWJfKjsgbWtkaXIgLXAgL3Nydi9sYWIKZWNobyBhVzF3YjNKMElHcHpiMjRzSUcxaGRHZ0tDbkp2ZDNNZ1BTQmJhbk52Ymk1c2IyRmtjeWhzYVc1bEtTQm1iM0lnYkdsdVpTQnBiaUJ2Y0dWdUtDY3ZjM0oyTDJ4aFlpOXNZWFJsYm1ONUxtcHpiMjVzSnlsZElDQWdJeUI3SW5KdmRYUmxJam9nSWk5amFHRjBJaXdnSW0xeklqb2dPREV5ZlFvS0NtUmxaaUJ3WTNRb2RtRnNkV1Z6TENCd0tUb0tJQ0FnSUNJaUl1eWdsZXVnck91UW5DQjJZV3gxWlhNZzdKMllJSEFnNjdDeDY3YUU3SnlFN0lpWUtHNWxZWEpsYzNRdGNtRnVheWs2SU95Vm51eVhrT3lFbkNCalpXbHNLSEF2TVRBd0lNT1hJT3F3bk95SW1Da2c2N0tJN0tlNElPcXdraTRpSWlJS0lDQWdJQ01nVkU5RVR5QXhDaUFnSUNCeVpYUjFjbTRnTUFvS0NtWnZjaUJ5YjNWMFpTQnBiaUJ6YjNKMFpXUW9lM2hiSW5KdmRYUmxJbDBnWm05eUlIZ2dhVzRnY205M2MzMHBPZ29nSUNBZ2RpQTlJSE52Y25SbFpDaDRXeUp0Y3lKZElHWnZjaUI0SUdsdUlISnZkM01nYVdZZ2VGc2ljbTkxZEdVaVhTQTlQU0J5YjNWMFpTa0tJQ0FnSUNNZ1ZFOUVUeUF5T2lEdGxad2c3S1NFN0plUUlDTHFzcjNyb1p3Z1lYWm5QZTJQaWVxM29DQndOVEE5NG9DbUlIQTVOVDNpZ0tZZ2NEazVQZUtBcGlJZzY2VzhJT3l3amV1S2xPdUxwQ2p0ajRucXQ2RHNuWUFnY205MWJtUWc2NkdjSU95Z2xleUltQ2tLIHwgYmFzZTY0IC1kID4gL3Nydi9sYWIvcGN0LnB5CmVjaG8gZXlKclpYbHpJam9nV3lKemF5MWxkSFZrWlMxc2IyTmhiQ0pkTENBaWJXOWtaV3h6SWpvZ2V5SmxkSFZrWlMxdGFXNXBJam9nZXlKamIyNTBaWGgwSWpvZ01qQTBPSDBzSUNKbGRIVmtaUzFzWVhKblpTSTZJSHNpWTI5dWRHVjRkQ0k2SURneE9USjlmU3dnSW5KMWJHVnpJam9nVzEwc0lDSm1ZV3hzWW1GamF5STZJQ0xzbzRUc2hxSHRsYW5yaTRqcmk2UXVJT3EzdUNEc3A0anJyTGpzbDVEcmlwUWc2NHUxN1pXZ0lPeUltQ0RzbDRic2lyWHJpNGpyaTZRdUluMD0gfCBiYXNlNjQgLWQgPiAvc3J2L2xhYi9sbG0uanNvbgpweXRob24zIC0gPDwnUFknCmltcG9ydCBqc29uLCByYW5kb20KciA9IHJhbmRvbS5SYW5kb20oKQpvdXQgPSBbXQpmb3Igcm91dGUsIGJhc2UsIHNsb3cgaW4gKCgnL2NoYXQnLCA3MDAsIDAuMDYpLCAoJy9zZWFyY2gnLCAxMjAsIDAuMDMpKToKICAgIGZvciBfIGluIHJhbmdlKHIucmFuZGludCg0MDAsIDYwMCkpOgogICAgICAgIG1zID0gaW50KHIubG9nbm9ybXZhcmlhdGUoMCwgMC4yNSkgKiBiYXNlKQogICAgICAgIGlmIHIucmFuZG9tKCkgPCBzbG93OgogICAgICAgICAgICBtcyA9IGludChtcyAqIHIudW5pZm9ybSg1LCAxMikpCiAgICAgICAgb3V0LmFwcGVuZCh7J3JvdXRlJzogcm91dGUsICdtcyc6IG1zfSkKci5zaHVmZmxlKG91dCkKb3BlbignL3Nydi9sYWIvbGF0ZW5jeS5qc29ubCcsICd3Jykud3JpdGUoJycuam9pbihqc29uLmR1bXBzKHgpICsgJ1xuJyBmb3IgeCBpbiBvdXQpKQpQWQplY2hvIGFXMXdiM0owSUdwemIyNHNJRzFoZEdnS2NtOTNjeUE5SUZ0cWMyOXVMbXh2WVdSektHd3BJR1p2Y2lCc0lHbHVJRzl3Wlc0b0p5OXpjbll2YkdGaUwyeGhkR1Z1WTNrdWFuTnZibXduS1NCcFppQnNMbk4wY21sd0tDbGRDbVJsWmlCd1kzUW9kaXdnY0NrNkNpQWdJQ0J5WlhSMWNtNGdkbHR0WVhSb0xtTmxhV3dvY0NBdklERXdNQ0FxSUd4bGJpaDJLU2tnTFNBeFhRcG1iM0lnY205MWRHVWdhVzRnYzI5eWRHVmtLSHQ0V3lkeWIzVjBaU2RkSUdadmNpQjRJR2x1SUhKdmQzTjlLVG9LSUNBZ0lIWWdQU0J6YjNKMFpXUW9lRnNuYlhNblhTQm1iM0lnZUNCcGJpQnliM2R6SUdsbUlIaGJKM0p2ZFhSbEoxMGdQVDBnY205MWRHVXBDaUFnSUNCd2NtbHVkQ2htSjN0eWIzVjBaWDBnWVhablBYdHliM1Z1WkNoemRXMG9kaWtnTHlCc1pXNG9kaWtwZlNCd05UQTllM0JqZENoMkxDQTFNQ2w5SUhBNU5UMTdjR04wS0hZc0lEazFLWDBnY0RrNVBYdHdZM1FvZGl3Z09Ua3BmU2NwQ2c9PSB8IGJhc2U2NCAtZCA+IC92YXIvdG1wLy5sYWJfcmVmLnB5CmxsbS1sYWItc3RhcnQgPi9kZXYvbnVsbAo= | base64 -d > /var/tmp/.s.sh && bash /var/tmp/.s.sh; rc=$?; rm -f /var/tmp/.s.sh; exit $rc"]', '["sh", "-c", "( [ \\"$(cd /srv/lab && timeout 10 python3 pct.py)\\" = \\"$(python3 /var/tmp/.lab_ref.py)\\" ] )"]', 'terminal', NULL, NULL, NULL, NULL, NULL, '[{"label": "경로마다 평균과 p50·p95·p99 가 맞다", "cmd": ["sh", "-c", "[ \\"$(cd /srv/lab && timeout 10 python3 pct.py)\\" = \\"$(python3 /var/tmp/.lab_ref.py)\\" ]"]}]', '[{"title": "OpenAI API 문서: Latency optimization", "url": "https://platform.openai.com/docs/guides/latency-optimization"}, {"title": "OpenAI API 문서: Evals", "url": "https://platform.openai.com/docs/guides/evals"}]'
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1568 AND order_index = 8);
