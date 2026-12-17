-- 세트 1652. 여러 번 실행해도 안전하다 (NOT EXISTS 가드). 원본: scripts/content-gen 의 세트 정의(502~504 는 gen_pilot_sets.py, 그 밖은 new_sets/set1652.py). 새 설치는 02_content_snapshot.sql. docs/specs/spec_pilot_gap_sets.md
INSERT INTO quest_set (id, title, description, sandbox_type, category)
SELECT 1652, '실시간 전달 1: 롱 폴링, SSE 이어 받기, WebSocket, 프록시 시간 제한', '서버에서 생기는 일을 클라이언트가 바로 알아야 할 때 쓰는 방식들을 같은 이벤트로 비교합니다. 롱 폴링으로 새 이벤트만 받고, 끊긴 SSE 를 Last-Event-ID 로 빠짐없이 이어 받고, WebSocket 으로 구독하고, 프록시의 시간 제한 때문에 끊기는 스트림을 고칩니다.', 'linux-comm', '서비스 간 통신'
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest_set WHERE id = 1652);
UPDATE quest_set SET display_order = 30, unit_id = (SELECT id FROM unit WHERE id = 182), icon = '📨' WHERE id = 1652;
ALTER TABLE quest_set ADD COLUMN IF NOT EXISTS use_case VARCHAR(255) NULL;
UPDATE quest_set SET use_case = '알림·대시보드처럼 서버가 먼저 알려야 하는 기능에서 폴링·SSE·WebSocket 중 무엇을 쓸지 고르고, 프록시 뒤에서 끊기는 스트림을 고칠 수 있어요.' WHERE id = 1652;

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1652, 1, '1초 폴링의 비용', '사용자 1만 명의 화면이 1초마다 `GET /notifications` 로 새 알림을 묻습니다(짧은 폴링). 새 알림은 한 사람에게 하루 몇 번뿐입니다. 이 방식의 가장 큰 문제는?', '하루에 오가는 요청 수와 그중 쓸모 있는 응답의 비율을 어림해 보세요.', NULL, NULL, '[]', 'choice', '["알림이 생겨도 최대 10초 뒤에야 보인다", "브라우저가 같은 주소를 1초마다 부르지 못한다", "응답이 쌓이면 알림 순서가 반드시 뒤바뀐다", "대부분 빈 응답인 요청을 초당 1만 건 처리한다"]', 3, '짧은 폴링은 새 소식이 없어도 매번 요청·응답·인증·DB 조회를 합니다. 1만 명 × 초당 1회 = 초당 1만 건이 거의 다 빈 응답입니다. 지연은 폴링 간격(1초) 이하로 작습니다. 롱 폴링·SSE·WebSocket 은 새 소식이 있을 때만 데이터를 보내 이 낭비를 줄입니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1652 AND order_index = 1);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1652, 2, 'SSE 와 WebSocket 을 가르는 기준', '주식 시세를 화면에 밀어 주기만 하면 되는 기능(클라이언트는 받기만 함)과, 채팅처럼 양쪽이 수시로 주고받는 기능이 있습니다. 보통의 선택으로 맞는 것은?', '데이터가 어느 방향으로 흐르는지, 그리고 평범한 HTTP 응답으로 보낼 수 있는지 보세요.', NULL, NULL, '[]', 'choice', '["시세는 WebSocket, 채팅은 SSE", "둘 다 SSE 만으로 양방향이 된다", "시세는 SSE, 채팅은 WebSocket", "둘 다 짧은 폴링이 가장 단순하고 빠르다"]', 2, 'SSE 는 HTTP 응답 하나를 열어 두고 서버가 `text/event-stream` 으로 계속 보내는 **한 방향** 방식입니다. 자동 재연결·Last-Event-ID 가 표준에 있고 HTTP 그대로라 프록시를 잘 지납니다. WebSocket 은 연결을 업그레이드해 **양방향** 메시지를 주고받아 채팅·협업 편집에 맞습니다. SSE 로 받는 쪽이 서버에 보내려면 따로 HTTP 요청을 해야 합니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1652 AND order_index = 2);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1652, 3, '롱 폴링이 빈손으로 끝났을 때', '롱 폴링 `GET /events/wait?after=41&timeout=25` 가 25초 동안 새 이벤트가 없어 204(본문 없음)로 끝났습니다. 클라이언트가 할 일로 맞는 것은?', '롱 폴링은 "기다렸다가 없으면 일단 끊는" 방식입니다.', NULL, NULL, '[]', 'choice', '["after 를 42 로 올려 다시 요청한다", "after=41 그대로 곧바로 다시 요청한다", "서버 장애로 보고 몇 분 쉬었다가 다시 붙는다", "timeout 을 매번 두 배로 늘려 다시 요청한다"]', 1, '204 는 "기다린 동안 새 것이 없었다" 는 정상 응답입니다. 받은 것이 없으니 마지막 id(41)는 그대로 두고 바로 다시 기다립니다. after 를 올리면 그사이 생긴 42 를 놓칩니다. 프록시·로드밸런서의 유휴 시간 제한보다 timeout 을 짧게 잡아야 중간에서 끊기지 않습니다(실습 4 와 같은 문제).', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1652 AND order_index = 3);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1652, 4, 'SSE 응답의 모양', '서버가 SSE 로 이벤트 두 개를 보내는 HTTP 응답입니다. 빈칸을 채우세요.', '응답 형식(MIME) 이름과, 끊겼다 다시 붙을 때 "어디까지 받았나" 로 쓰이는 필드 이름입니다.', NULL, NULL, '[]', 'fill', '["text/event-stream", "id", "application/json", "retry", "text/plain", "seq"]', NULL, 'SSE 응답은 `Content-Type: text/event-stream` 이고, 이벤트마다 `id:`·`event:`·`data:` 줄을 쓰고 빈 줄로 끝냅니다. 연결이 끊기면 브라우저(EventSource)는 마지막으로 받은 id 를 `Last-Event-ID` 요청 머리글에 실어 다시 붙고, 서버는 그 다음부터 보냅니다. `retry:` 는 다시 붙기 전 기다릴 밀리초입니다.', '[0, 1]', 'HTTP/1.1 200 OK
Content-Type: {0}
Cache-Control: no-cache

{1}: 41
event: order
data: {"order": "ord-41"}

{1}: 42
event: order
data: {"order": "ord-42"}
', NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1652 AND order_index = 4);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1652, 5, '롱 폴링으로 새 이벤트 4개 받기', '이 터미널의 `http://localhost:8080` 서버는 주문 이벤트를 몇 초마다 하나씩 만듭니다(이벤트는 `{"id": 번호, "order": "ord-...", ...}`). 같은 이벤트를 `/events?after=N`(지금까지 쌓인 것 중 N 다음부터 바로 답), `/events/wait?after=N&timeout=초`(새 이벤트가 생길 때까지 붙잡았다가 답, 시간이 지나면 204), `/stream`(SSE), `/ws`(WebSocket) 로 받을 수 있습니다.

**지금 이후에 새로 생기는** 이벤트 4개의 `order` 값을 받은 순서대로 `/srv/lab/orders.txt` 에 한 줄에 하나씩 적으세요. 조건: 새 이벤트는 **롱 폴링(`/events/wait`)** 으로 기다려 받습니다. 짧은 폴링(`/events`)은 처음 마지막 id 를 알아낼 때만 쓰세요.', '처음에 `/events` 로 지금까지의 마지막 id 를 알아 두고, `/events/wait?after=그 id` 가 돌려준 이벤트들의 마지막 id 로 다음 요청을 이어 가세요.', 'last=$(curl -s localhost:8080/events | jq ''.[-1].id // 0'')
: > /srv/lab/orders.txt
while [ $(wc -l < /srv/lab/orders.txt) -lt 4 ]; do
  r=$(curl -s "localhost:8080/events/wait?after=$last&timeout=20")
  [ -z "$r" ] && continue                      # 204: 새 것 없음, 같은 after 로 다시
  echo "$r" | jq -r ''.[].order'' >> /srv/lab/orders.txt
  last=$(echo "$r" | jq ''.[-1].id'')
done
head -4 /srv/lab/orders.txt > /tmp/o && mv /tmp/o /srv/lab/orders.txt
cat /srv/lab/orders.txt
grep -c "/events/wait" /var/log/commlab/http.log   # 이벤트 수만큼의 요청이면 된다

# 롱 폴링은 새 것이 생길 때까지 응답을 붙잡아 두어, 짧은 폴링처럼 빈 응답을 계속 받지 않는다', '["sh", "-c", "echo c2V0IC1lCmNkIC8KaWYgWyAtZiAvcnVuL2NvbW1sYWIvbGFiLWhhcHJveHkucGlkIF07IHRoZW4KICBwPSQoY2F0IC9ydW4vY29tbWxhYi9sYWItaGFwcm94eS5waWQpCiAgaWYga2lsbCAtMCAiJHAiIDI+L2Rldi9udWxsICYmIGdyZXAgLXEgaGFwcm94eSAvcHJvYy8kcC9jbWRsaW5lIDI+L2Rldi9udWxsOyB0aGVuIGtpbGwgLTkgIiRwIiAyPi9kZXYvbnVsbCB8fCB0cnVlOyBmaQogIHJtIC1mIC9ydW4vY29tbWxhYi9sYWItaGFwcm94eS5waWQKZmkKcm0gLXJmIC9zcnYvbGFiIC92YXIvdG1wLy5sYWJfKiAvdG1wLyoudHh0OyBta2RpciAtcCAvc3J2L2xhYgplY2hvIGV5SmxkbVZ1ZEY5dGN5STZJREl3TURCOSB8IGJhc2U2NCAtZCA+IC9zcnYvbGFiL2h0dHAuanNvbgoKY29tbS1sYWItc3RhcnQgaHR0cCA+L2Rldi9udWxsCmk9MDsgdW50aWwgWyAiJChncmVwIC1jIC4gL3Zhci9sb2cvY29tbWxhYi9ldmVudHMubG9nIDI+L2Rldi9udWxsKSIgLWdlIDEgXTsgZG8gaT0kKChpKzEpKTsgWyAkaSAtbHQgNDAgXSB8fCBleGl0IDE7IHNsZWVwIDAuMjU7IGRvbmUKdGFpbCAtMSAvdmFyL2xvZy9jb21tbGFiL2V2ZW50cy5sb2cgfCBqcSAuaWQgPiAvdmFyL3RtcC8ubGFiX3N0YXJ0Cg== | base64 -d > /var/tmp/.s.sh && bash /var/tmp/.s.sh; rc=$?; rm -f /var/tmp/.s.sh; exit $rc"]', '["sh", "-c", "( [ \\"$(grep -c . /srv/lab/orders.txt)\\" = 4 ] && jq -r .order /var/log/commlab/events.log > /tmp/.ev && [ \\"$(grep -x -A3 -F \\"$(head -1 /srv/lab/orders.txt)\\" /tmp/.ev | head -4)\\" = \\"$(cat /srv/lab/orders.txt)\\" ] && I=$(jq -r --arg o \\"$(head -1 /srv/lab/orders.txt)\\" ''select(.order == $o) | .id'' /var/log/commlab/events.log) && [ \\"$I\\" -gt \\"$(cat /var/tmp/.lab_start)\\" ] ) && ( [ \\"$(grep -c \\" GET /events/wait\\" /var/log/commlab/http.log)\\" -ge 4 ] ) && ( [ \\"$(grep -cE \\" GET /events(\\\\?| )\\" /var/log/commlab/http.log)\\" -le 3 ] )"]', 'terminal', NULL, NULL, NULL, NULL, NULL, '[{"label": "이어진 새 이벤트 4개의 order 다", "cmd": ["sh", "-c", "[ \\"$(grep -c . /srv/lab/orders.txt)\\" = 4 ] && jq -r .order /var/log/commlab/events.log > /tmp/.ev && [ \\"$(grep -x -A3 -F \\"$(head -1 /srv/lab/orders.txt)\\" /tmp/.ev | head -4)\\" = \\"$(cat /srv/lab/orders.txt)\\" ] && I=$(jq -r --arg o \\"$(head -1 /srv/lab/orders.txt)\\" ''select(.order == $o) | .id'' /var/log/commlab/events.log) && [ \\"$I\\" -gt \\"$(cat /var/tmp/.lab_start)\\" ]"]}, {"label": "롱 폴링으로 받았다(요청 4개 이상)", "cmd": ["sh", "-c", "[ \\"$(grep -c \\" GET /events/wait\\" /var/log/commlab/http.log)\\" -ge 4 ]"]}, {"label": "짧은 폴링은 세 번 이하다", "cmd": ["sh", "-c", "[ \\"$(grep -cE \\" GET /events(\\\\?| )\\" /var/log/commlab/http.log)\\" -le 3 ]"]}]', '[{"title": "MDN: Server-sent events 사용하기", "url": "https://developer.mozilla.org/ko/docs/Web/API/Server-sent_events/Using_server-sent_events"}, {"title": "MDN: WebSocket API", "url": "https://developer.mozilla.org/ko/docs/Web/API/WebSockets_API"}, {"title": "websockets 문서: 명령줄 클라이언트", "url": "https://websockets.readthedocs.io/en/stable/reference/cli.html"}]'
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1652 AND order_index = 5);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1652, 6, '끊긴 SSE 를 빠짐없이 이어 받기', '이 터미널의 `http://localhost:8080` 서버는 주문 이벤트를 몇 초마다 하나씩 만듭니다(이벤트는 `{"id": 번호, "order": "ord-...", ...}`). 같은 이벤트를 `/events?after=N`(지금까지 쌓인 것 중 N 다음부터 바로 답), `/events/wait?after=N&timeout=초`(새 이벤트가 생길 때까지 붙잡았다가 답, 시간이 지나면 204), `/stream`(SSE), `/ws`(WebSocket) 로 받을 수 있습니다.

어떤 화면이 `/stream`(SSE)으로 이벤트를 받다가 연결이 끊겼습니다. 마지막으로 받은 이벤트 id 는 `/srv/lab/last_id.txt` 에 있습니다. **다시 연결해서** 그 다음 이벤트 3개(id 가 하나씩 큰 것)의 `order` 값을 순서대로 `/srv/lab/resumed.txt` 에 한 줄에 하나씩 적으세요.

조건: 브라우저가 다시 붙을 때와 같은 방법으로, SSE 표준의 **요청 머리글**로 어디까지 받았는지 알려 주세요.', 'curl 은 `-N`(받는 즉시 출력), `-H ''이름: 값''`(머리글), `-m 초`(최대 시간)를 씁니다. SSE 의 `data:` 줄에 JSON 이 있습니다.', 'N=$(cat /srv/lab/last_id.txt)
curl -sN -m 5 -H "Last-Event-ID: $N" localhost:8080/stream | grep "^data:" | head -3 | sed "s/^data: //" | jq -r .order > /srv/lab/resumed.txt
cat /srv/lab/resumed.txt

# 서버는 Last-Event-ID 다음 이벤트부터 보낸다. 머리글이 없으면 처음(0)부터 모두 다시 보내 중복이 생긴다', '["sh", "-c", "echo c2V0IC1lCmNkIC8KaWYgWyAtZiAvcnVuL2NvbW1sYWIvbGFiLWhhcHJveHkucGlkIF07IHRoZW4KICBwPSQoY2F0IC9ydW4vY29tbWxhYi9sYWItaGFwcm94eS5waWQpCiAgaWYga2lsbCAtMCAiJHAiIDI+L2Rldi9udWxsICYmIGdyZXAgLXEgaGFwcm94eSAvcHJvYy8kcC9jbWRsaW5lIDI+L2Rldi9udWxsOyB0aGVuIGtpbGwgLTkgIiRwIiAyPi9kZXYvbnVsbCB8fCB0cnVlOyBmaQogIHJtIC1mIC9ydW4vY29tbWxhYi9sYWItaGFwcm94eS5waWQKZmkKcm0gLXJmIC9zcnYvbGFiIC92YXIvdG1wLy5sYWJfKiAvdG1wLyoudHh0OyBta2RpciAtcCAvc3J2L2xhYgplY2hvIGV5SmxkbVZ1ZEY5dGN5STZJRFV3TUgwPSB8IGJhc2U2NCAtZCA+IC9zcnYvbGFiL2h0dHAuanNvbgoKY29tbS1sYWItc3RhcnQgaHR0cCA+L2Rldi9udWxsCk49JCgoIDIgKyBSQU5ET00gJSA1ICkpCmk9MDsgdW50aWwgWyAiJChncmVwIC1jIC4gL3Zhci9sb2cvY29tbWxhYi9ldmVudHMubG9nIDI+L2Rldi9udWxsKSIgLWdlICROIF07IGRvIGk9JCgoaSsxKSk7IFsgJGkgLWx0IDQwIF0gfHwgZXhpdCAxOyBzbGVlcCAwLjI1OyBkb25lCmVjaG8gJE4gPiAvc3J2L2xhYi9sYXN0X2lkLnR4dAo= | base64 -d > /var/tmp/.s.sh && bash /var/tmp/.s.sh; rc=$?; rm -f /var/tmp/.s.sh; exit $rc"]', '["sh", "-c", "( N=$(tr -d \\"[:space:]\\" < /srv/lab/last_id.txt); grep -qE \\" GET /stream.* lei=$N \\" /var/log/commlab/http.log ) && ( N=$(tr -d \\"[:space:]\\" < /srv/lab/last_id.txt); [ -n \\"$N\\" ] && [ \\"$(jq -r --argjson n \\"$N\\" ''select(.id > $n and .id <= $n + 3) | .order'' /var/log/commlab/events.log)\\" = \\"$(cat /srv/lab/resumed.txt)\\" ] && [ \\"$(grep -c . /srv/lab/resumed.txt)\\" = 3 ] )"]', 'terminal', NULL, NULL, NULL, NULL, NULL, '[{"label": "Last-Event-ID 머리글을 붙여 /stream 에 다시 붙었다", "cmd": ["sh", "-c", "N=$(tr -d \\"[:space:]\\" < /srv/lab/last_id.txt); grep -qE \\" GET /stream.* lei=$N \\" /var/log/commlab/http.log"]}, {"label": "그 다음 이벤트 3개의 order 다", "cmd": ["sh", "-c", "N=$(tr -d \\"[:space:]\\" < /srv/lab/last_id.txt); [ -n \\"$N\\" ] && [ \\"$(jq -r --argjson n \\"$N\\" ''select(.id > $n and .id <= $n + 3) | .order'' /var/log/commlab/events.log)\\" = \\"$(cat /srv/lab/resumed.txt)\\" ] && [ \\"$(grep -c . /srv/lab/resumed.txt)\\" = 3 ]"]}]', '[{"title": "MDN: Server-sent events 사용하기", "url": "https://developer.mozilla.org/ko/docs/Web/API/Server-sent_events/Using_server-sent_events"}, {"title": "MDN: WebSocket API", "url": "https://developer.mozilla.org/ko/docs/Web/API/WebSockets_API"}, {"title": "websockets 문서: 명령줄 클라이언트", "url": "https://websockets.readthedocs.io/en/stable/reference/cli.html"}]'
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1652 AND order_index = 6);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1652, 7, 'WebSocket 으로 구독하고 핑 보내기', '이 터미널의 `http://localhost:8080` 서버는 주문 이벤트를 몇 초마다 하나씩 만듭니다(이벤트는 `{"id": 번호, "order": "ord-...", ...}`). 같은 이벤트를 `/events?after=N`(지금까지 쌓인 것 중 N 다음부터 바로 답), `/events/wait?after=N&timeout=초`(새 이벤트가 생길 때까지 붙잡았다가 답, 시간이 지나면 204), `/stream`(SSE), `/ws`(WebSocket) 로 받을 수 있습니다.

`ws://localhost:8080/ws` 에 붙으면 서버가 `{"type": "hello", ...}` 를 보냅니다. 이 서버의 WebSocket 은 JSON 메시지로 대화합니다:
- `{"op": "subscribe", "after": N}` → id N 다음 이벤트부터 하나씩 보내 줍니다.
- `{"op": "ping"}` → `{"type": "pong", ...}` 으로 답합니다.

`/srv/lab/after.txt` 의 값을 N 으로 구독해 **처음 받은 이벤트 2개**의 `order` 를 순서대로 `/srv/lab/ws.txt` 에 적고, 같은 연결에서 `ping` 도 한 번 보내 답을 확인하세요.

대화형 클라이언트: `python3 -m websockets ws://localhost:8080/ws` (줄을 치면 보내고, `<` 로 시작하는 줄이 받은 메시지, 끝낼 때 Ctrl-D). 파이썬으로 짜도 됩니다(`from websockets.sync.client import connect`).', '구독을 보낸 뒤 오는 메시지 가운데 `"type": "order"` 인 것이 이벤트입니다.', 'N=$(cat /srv/lab/after.txt)
python3 - "$N" <<''PY''
import json, sys
from websockets.sync.client import connect
n = int(sys.argv[1]); got = []
with connect("ws://localhost:8080/ws") as ws:
    ws.recv()                                   # hello
    ws.send(json.dumps({"op": "subscribe", "after": n}))
    while len(got) < 2:
        m = json.loads(ws.recv())
        if m.get("type") == "order":
            got.append(m["order"])
    ws.send(json.dumps({"op": "ping"}))
    while json.loads(ws.recv()).get("type") != "pong":
        pass
open("/srv/lab/ws.txt", "w").write("\\n".join(got) + "\\n")
PY
cat /srv/lab/ws.txt

# WebSocket 은 연결 하나로 양쪽이 아무 때나 메시지를 보낸다. 구독·핑처럼 클라이언트가 보내는 명령도 같은 연결로 간다', '["sh", "-c", "echo c2V0IC1lCmNkIC8KaWYgWyAtZiAvcnVuL2NvbW1sYWIvbGFiLWhhcHJveHkucGlkIF07IHRoZW4KICBwPSQoY2F0IC9ydW4vY29tbWxhYi9sYWItaGFwcm94eS5waWQpCiAgaWYga2lsbCAtMCAiJHAiIDI+L2Rldi9udWxsICYmIGdyZXAgLXEgaGFwcm94eSAvcHJvYy8kcC9jbWRsaW5lIDI+L2Rldi9udWxsOyB0aGVuIGtpbGwgLTkgIiRwIiAyPi9kZXYvbnVsbCB8fCB0cnVlOyBmaQogIHJtIC1mIC9ydW4vY29tbWxhYi9sYWItaGFwcm94eS5waWQKZmkKcm0gLXJmIC9zcnYvbGFiIC92YXIvdG1wLy5sYWJfKiAvdG1wLyoudHh0OyBta2RpciAtcCAvc3J2L2xhYgplY2hvIGV5SmxkbVZ1ZEY5dGN5STZJRGN3TUgwPSB8IGJhc2U2NCAtZCA+IC9zcnYvbGFiL2h0dHAuanNvbgoKY29tbS1sYWItc3RhcnQgaHR0cCA+L2Rldi9udWxsCk49JCgoIDEgKyBSQU5ET00gJSA0ICkpCmk9MDsgdW50aWwgWyAiJChncmVwIC1jIC4gL3Zhci9sb2cvY29tbWxhYi9ldmVudHMubG9nIDI+L2Rldi9udWxsKSIgLWdlICROIF07IGRvIGk9JCgoaSsxKSk7IFsgJGkgLWx0IDQwIF0gfHwgZXhpdCAxOyBzbGVlcCAwLjI1OyBkb25lCmVjaG8gJE4gPiAvc3J2L2xhYi9hZnRlci50eHQK | base64 -d > /var/tmp/.s.sh && bash /var/tmp/.s.sh; rc=$?; rm -f /var/tmp/.s.sh; exit $rc"]', '["sh", "-c", "( grep -q \\" op=subscribe\\" /var/log/commlab/ws.log ) && ( grep -q \\" op=ping\\" /var/log/commlab/ws.log ) && ( N=$(tr -d \\"[:space:]\\" < /srv/lab/after.txt); [ -n \\"$N\\" ] && [ \\"$(jq -r --argjson n \\"$N\\" ''select(.id > $n and .id <= $n + 2) | .order'' /var/log/commlab/events.log)\\" = \\"$(cat /srv/lab/ws.txt)\\" ] && [ \\"$(grep -c . /srv/lab/ws.txt)\\" = 2 ] )"]', 'terminal', NULL, NULL, NULL, NULL, NULL, '[{"label": "WebSocket 으로 구독했다", "cmd": ["sh", "-c", "grep -q \\" op=subscribe\\" /var/log/commlab/ws.log"]}, {"label": "같은 서버에 ping 을 보냈다", "cmd": ["sh", "-c", "grep -q \\" op=ping\\" /var/log/commlab/ws.log"]}, {"label": "구독한 다음 이벤트 2개의 order 다", "cmd": ["sh", "-c", "N=$(tr -d \\"[:space:]\\" < /srv/lab/after.txt); [ -n \\"$N\\" ] && [ \\"$(jq -r --argjson n \\"$N\\" ''select(.id > $n and .id <= $n + 2) | .order'' /var/log/commlab/events.log)\\" = \\"$(cat /srv/lab/ws.txt)\\" ] && [ \\"$(grep -c . /srv/lab/ws.txt)\\" = 2 ]"]}]', '[{"title": "MDN: Server-sent events 사용하기", "url": "https://developer.mozilla.org/ko/docs/Web/API/Server-sent_events/Using_server-sent_events"}, {"title": "MDN: WebSocket API", "url": "https://developer.mozilla.org/ko/docs/Web/API/WebSockets_API"}, {"title": "websockets 문서: 명령줄 클라이언트", "url": "https://websockets.readthedocs.io/en/stable/reference/cli.html"}]'
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1652 AND order_index = 7);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1652, 8, '프록시 뒤에서 끊기는 SSE 고치기', '이 터미널의 `http://localhost:8080` 서버는 주문 이벤트를 몇 초마다 하나씩 만듭니다(이벤트는 `{"id": 번호, "order": "ord-...", ...}`). 같은 이벤트를 `/events?after=N`(지금까지 쌓인 것 중 N 다음부터 바로 답), `/events/wait?after=N&timeout=초`(새 이벤트가 생길 때까지 붙잡았다가 답, 시간이 지나면 204), `/stream`(SSE), `/ws`(WebSocket) 로 받을 수 있습니다.

이 서버 앞에 HAProxy(`http://localhost:9460`, 설정 `/srv/lab/haproxy.cfg`)가 있습니다. 이벤트는 5초마다 생기는데, 프록시를 거쳐 `/stream` 을 받으면 새 이벤트가 오기 전에 연결이 끊깁니다(직접 `8080` 에 붙으면 괜찮음).

프록시 설정을 고쳐 **프록시를 거친 SSE 가 새 이벤트를 받을 때까지 끊기지 않게** 하세요. 고친 뒤 `sh /srv/lab/restart-proxy.sh` 로 프록시를 다시 띄웁니다.

확인: `curl -sN "http://localhost:9460/stream?after=$(curl -s localhost:8080/events | jq ''.[-1].id'')"` 가 끊기지 않고 새 이벤트를 계속 찍어야 합니다(10초 넘게 두 개 이상).', '`curl -v` 로 몇 초 만에 끊기는지 재 보고, 설정의 `timeout` 줄들을 보세요. 이벤트 간격(5초)보다 짧은 유휴 시간 제한이 있습니다.', 'curl -sN -m 10 -w "\\n%{time_total}s\\n" "http://localhost:9460/stream?after=999999"   # 약 3초에 끊긴다
sed -i "s/timeout client 3s/timeout client 60s/; s/timeout server 3s/timeout server 60s/" /srv/lab/haproxy.cfg
sh /srv/lab/restart-proxy.sh

# 스트림은 이벤트 사이에 아무 데이터도 안 흐르는 시간이 있다. 프록시의 유휴 시간 제한이 그보다 짧으면 끊긴다.
# 서버가 주기적으로 주석 줄(: ping)을 보내는 하트비트로 막기도 한다. WebSocket 이면 HAProxy 는 timeout tunnel 을 본다', '["sh", "-c", "echo c2V0IC1lCmNkIC8KaWYgWyAtZiAvcnVuL2NvbW1sYWIvbGFiLWhhcHJveHkucGlkIF07IHRoZW4KICBwPSQoY2F0IC9ydW4vY29tbWxhYi9sYWItaGFwcm94eS5waWQpCiAgaWYga2lsbCAtMCAiJHAiIDI+L2Rldi9udWxsICYmIGdyZXAgLXEgaGFwcm94eSAvcHJvYy8kcC9jbWRsaW5lIDI+L2Rldi9udWxsOyB0aGVuIGtpbGwgLTkgIiRwIiAyPi9kZXYvbnVsbCB8fCB0cnVlOyBmaQogIHJtIC1mIC9ydW4vY29tbWxhYi9sYWItaGFwcm94eS5waWQKZmkKcm0gLXJmIC9zcnYvbGFiIC92YXIvdG1wLy5sYWJfKiAvdG1wLyoudHh0OyBta2RpciAtcCAvc3J2L2xhYgplY2hvIFoyeHZZbUZzQ2lBZ0lDQnNiMmNnYzNSa2IzVjBJR1p2Y20xaGRDQnlZWGNnYkc5allXd3dDbVJsWm1GMWJIUnpDaUFnSUNCdGIyUmxJR2gwZEhBS0lDQWdJR3h2WnlCbmJHOWlZV3dLSUNBZ0lHOXdkR2x2YmlCb2RIUndiRzluQ2lBZ0lDQjBhVzFsYjNWMElHTnZibTVsWTNRZ05YTUtJQ0FnSUhScGJXVnZkWFFnWTJ4cFpXNTBJRE56Q2lBZ0lDQjBhVzFsYjNWMElITmxjblpsY2lBemN3cG1jbTl1ZEdWdVpDQjNaV0lLSUNBZ0lHSnBibVFnTVRJM0xqQXVNQzR4T2prME5qQUtJQ0FnSUdSbFptRjFiSFJmWW1GamEyVnVaQ0JoY0hBS1ltRmphMlZ1WkNCaGNIQUtJQ0FnSUhObGNuWmxjaUJoY0hBZ01USTNMakF1TUM0eE9qZ3dPREFLIHwgYmFzZTY0IC1kID4gL3Nydi9sYWIvaGFwcm94eS5jZmcKZWNobyBJeUV2WW1sdUwzTm9DaU1nTDNOeWRpOXNZV0l2YUdGd2NtOTRlUzVqWm1jZzY2R2NJT3lMcE95S3RTRHRsSVRyb1ozc2k1d29NVEkzTGpBdU1DNHhPamswTmpBcDY2VzhJT3VMcE95TG5DRHJuWVRzbXJUcmk2UXVJT3lFcE95Z2xleWR0Q0R0aTREcnBxenJxYlFnYUdGd2NtOTRlU0F0WXlEcXNyRHFzN3pycGJ3ZzdMQ042ck9nSU91cGlPeTJtT3VMcEM0S2FHRndjbTk0ZVNBdFl5QXRjU0F0WmlBdmMzSjJMMnhoWWk5b1lYQnliM2g1TG1ObVp5QjhmQ0I3SUdoaGNISnZlSGtnTFdNZ0xXWWdMM055ZGk5c1lXSXZhR0Z3Y205NGVTNWpabWM3SUdWNGFYUWdNVHNnZlFwcFppQmJJQzFtSUM5eWRXNHZZMjl0Yld4aFlpOXNZV0l0YUdGd2NtOTRlUzV3YVdRZ1hUc2dkR2hsYmlCd1BTUW9ZMkYwSUM5eWRXNHZZMjl0Yld4aFlpOXNZV0l0YUdGd2NtOTRlUzV3YVdRcE95QnJhV3hzSUMwd0lDSWtjQ0lnTWo0dlpHVjJMMjUxYkd3Z0ppWWdaM0psY0NBdGNTQm9ZWEJ5YjNoNUlDOXdjbTlqTHlSd0wyTnRaR3hwYm1VZ01qNHZaR1YyTDI1MWJHd2dKaVlnYTJsc2JDQWlKSEFpT3lCemJHVmxjQ0F3TGpNN0lHWnBDbTV2YUhWd0lITm9JQzFqSUNkbGVHVmpJR2hoY0hKdmVIa2dMV1JpSUMxbUlDOXpjbll2YkdGaUwyaGhjSEp2ZUhrdVkyWm5KeUErUGk5MllYSXZiRzluTDJOdmJXMXNZV0l2YkdGaUxXaGhjSEp2ZUhrdWJHOW5JREkrSmpFZ0pncGxZMmh2SUNRaElENGdMM0oxYmk5amIyMXRiR0ZpTDJ4aFlpMW9ZWEJ5YjNoNUxuQnBaQXBwUFRBN0lIVnVkR2xzSUc1aklDMTZJREV5Tnk0d0xqQXVNU0E1TkRZd0lESStMMlJsZGk5dWRXeHNPeUJrYnlCcFBTUW9LR2tyTVNrcE95QmJJQ1JwSUMxc2RDQXlOU0JkSUh4OElIc2daV05vYnlBaWNISnZlSGtnWkdsa0lHNXZkQ0J6ZEdGeWRDSWdQaVl5T3lCbGVHbDBJREU3SUgwN0lITnNaV1Z3SURBdU1qc2daRzl1WlFwbFkyaHZJQ0p3Y205NGVTQnlaWE4wWVhKMFpXUWlDZz09IHwgYmFzZTY0IC1kID4gL3Nydi9sYWIvcmVzdGFydC1wcm94eS5zaAplY2hvIGV5SmxkbVZ1ZEY5dGN5STZJRFV3TURCOSB8IGJhc2U2NCAtZCA+IC9zcnYvbGFiL2h0dHAuanNvbgoKY29tbS1sYWItc3RhcnQgaHR0cCA+L2Rldi9udWxsCmNobW9kIDc1NSAvc3J2L2xhYi9yZXN0YXJ0LXByb3h5LnNoCnNoIC9zcnYvbGFiL3Jlc3RhcnQtcHJveHkuc2ggPi9kZXYvbnVsbAo= | base64 -d > /var/tmp/.s.sh && bash /var/tmp/.s.sh; rc=$?; rm -f /var/tmp/.s.sh; exit $rc"]', '["sh", "-c", "( haproxy -c -q -f /srv/lab/haproxy.cfg ) && ( L=$(curl -s localhost:8080/events | jq \\".[-1].id // 0\\"); [ \\"$(curl -sN -m 12 \\"http://localhost:9460/stream?after=$L\\" 2>/dev/null | grep -c \\"^id:\\")\\" -ge 2 ] )"]', 'terminal', NULL, NULL, NULL, NULL, NULL, '[{"label": "프록시 설정이 올바르다", "cmd": ["sh", "-c", "haproxy -c -q -f /srv/lab/haproxy.cfg"]}, {"label": "프록시를 거친 SSE 가 끊기지 않고 새 이벤트를 두 번 받는다", "cmd": ["sh", "-c", "L=$(curl -s localhost:8080/events | jq \\".[-1].id // 0\\"); [ \\"$(curl -sN -m 12 \\"http://localhost:9460/stream?after=$L\\" 2>/dev/null | grep -c \\"^id:\\")\\" -ge 2 ]"]}]', '[{"title": "MDN: Server-sent events 사용하기", "url": "https://developer.mozilla.org/ko/docs/Web/API/Server-sent_events/Using_server-sent_events"}, {"title": "MDN: WebSocket API", "url": "https://developer.mozilla.org/ko/docs/Web/API/WebSockets_API"}, {"title": "websockets 문서: 명령줄 클라이언트", "url": "https://websockets.readthedocs.io/en/stable/reference/cli.html"}]'
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1652 AND order_index = 8);
