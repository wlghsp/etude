-- 세트 1658. 여러 번 실행해도 안전하다 (NOT EXISTS 가드). 원본: scripts/content-gen 의 세트 정의(502~504 는 gen_pilot_sets.py, 그 밖은 new_sets/set1658.py). 새 설치는 02_content_snapshot.sql. docs/specs/spec_pilot_gap_sets.md
INSERT INTO quest_set (id, title, description, sandbox_type, category)
SELECT 1658, '실시간 전달 2: 프록시 뒤 WebSocket, 스스로 이어 받는 SSE, 폴링 비용, 메시지 크기 한도', '실시간 연결을 운영할 때 부딪히는 문제를 다룹니다. 프록시 뒤에서 조용한 WebSocket 이 끊기는 것을 고치고, 자꾸 끊기는 SSE 를 빠짐없이 이어 받는 클라이언트를 짜고, 짧은 폴링과 롱 폴링의 요청 수를 직접 세어 비교하고, 너무 큰 WebSocket 메시지가 어떤 코드로 끊기는지 한도를 찾아냅니다.', 'linux-comm', '서비스 간 통신'
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest_set WHERE id = 1658);
UPDATE quest_set SET display_order = 32, unit_id = (SELECT id FROM unit WHERE id = 182), icon = '📡' WHERE id = 1658;
ALTER TABLE quest_set ADD COLUMN IF NOT EXISTS use_case VARCHAR(255) NULL;
UPDATE quest_set SET use_case = '채팅·알림 연결이 프록시 뒤에서 몇 분마다 끊기거나 큰 메시지에서 닫힐 때, 원인을 설정·닫힘 코드로 찾아 고칠 수 있어요.' WHERE id = 1658;

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1658, 1, '브라우저 탭마다 SSE 를 열면', 'HTTP/1.1 로 서비스되는 사이트에서 사용자가 탭 7개를 열자, 7번째 탭부터 페이지가 멈춘 듯 로딩되지 않습니다. 탭마다 SSE 연결을 하나씩 엽니다. 이유로 맞는 것은?', '브라우저는 HTTP/1.1 에서 같은 호스트로 동시에 여는 연결 수에 한도를 둡니다.', NULL, NULL, '[]', 'choice', '["SSE 는 탭 하나에서만 열 수 있게 정해져 있다", "호스트당 연결 6개 한도를 SSE 가 다 차지했다", "서버가 7번째 연결부터 SSE 를 거절한다", "SSE 연결은 다른 탭의 쿠키를 지운다"]', 1, '브라우저는 HTTP/1.1 에서 같은 호스트에 연결을 6개 정도까지만 동시에 엽니다. 끝나지 않는 SSE 응답이 그 자리를 차지하면 다른 요청이 기다립니다. HTTP/2 로 서비스하면 연결 하나에 스트림을 여럿 열 수 있어 이 문제가 사라집니다. 탭끼리 연결 하나를 나눠 쓰게(BroadcastChannel·SharedWorker) 하기도 합니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1658 AND order_index = 1);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1658, 2, 'WebSocket 이 업그레이드되면', 'HAProxy 뒤의 WebSocket 이 메시지가 없을 때 1분쯤 지나면 끊깁니다. 프록시가 업그레이드된 연결을 어떻게 다루기에 생기는 일인가?', '업그레이드가 끝나면 프록시 입장에서 그 연결은 더 이상 HTTP 요청·응답이 아닙니다.', NULL, NULL, '[]', 'choice', '["터널로 보고 터널 유휴 제한을 적용한다", "메시지마다 새 HTTP 요청으로 바꿔 보낸다", "업그레이드된 연결은 시간 제한 없이 둔다", "서버 대신 프록시가 핑을 보내 연결을 지킨다"]', 0, '업그레이드 뒤 HAProxy 는 연결을 터널로 보고 `timeout tunnel`(없으면 client/server 제한)로 유휴 시간을 잽니다. 그래서 길게 잡은 `timeout tunnel` 이나 앱 수준 핑(예: 30초마다)으로 연결을 깨워 둡니다. 서버의 WebSocket 핑 프레임도 같은 효과를 냅니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1658 AND order_index = 2);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1658, 3, '닫힘 코드 읽기', 'WebSocket 클라이언트 기록에 "closed with code 1009" 가 남았습니다. 뜻으로 맞는 것은?', '1000 번대 코드는 표준에 정해져 있습니다. 1000 은 정상 종료입니다.', NULL, NULL, '[]', 'choice', '["서버가 재시작 중이라 잠시 뒤 다시 붙으라는 뜻이다", "인증이 만료되어 서버가 닫았다는 뜻이다", "클라이언트가 정상적으로 연결을 끝냈다는 뜻이다", "받는 쪽이 처리할 수 없을 만큼 큰 메시지를 받았다"]', 3, '1009 는 Message Too Big 입니다. 1000 정상, 1001 떠남(서버 종료·페이지 이동), 1006 비정상 끊김(닫힘 프레임 없이), 1011 서버 내부 오류, 1012 재시작입니다. 큰 데이터는 나눠 보내거나 HTTP 로 올리고 WebSocket 으로는 알림만 보냅니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1658 AND order_index = 3);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1658, 4, 'SSE 재연결 정보', '서버가 클라이언트에게 "끊기면 5초 뒤에 다시 붙고, 이 이벤트까지 받았다고 알려 달라" 고 보내는 SSE 스트림입니다. 빈칸을 채우세요.', '재연결 대기 밀리초를 정하는 필드와, 이벤트 번호 필드입니다.', NULL, NULL, '[]', 'fill', '["retry", "id", "timeout", "seq", "wait", "last"]', NULL, '`retry:` 는 끊긴 뒤 다시 붙기 전 기다릴 밀리초, `id:` 는 이벤트 번호로, 다시 붙을 때 `Last-Event-ID` 로 돌아옵니다. `:` 로 시작하는 줄은 주석이라 클라이언트가 무시합니다. 그래서 `: ping` 을 하트비트로 보내 프록시의 유휴 시간 제한을 넘깁니다.', '[0, 1]', '{0}: 5000

{1}: 107
event: order
data: {"order": "ord-107"}

: ping

', NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1658 AND order_index = 4);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1658, 5, '조용하면 끊기는 프록시 뒤 WebSocket 고치기', '이 터미널의 `http://localhost:8080` 서버는 주문 이벤트를 몇 초마다 만들고, `/events?after=N`(짧은 폴링), `/events/wait?after=N&timeout=초`(롱 폴링), `/stream`(SSE), `/ws`(WebSocket)로 내보냅니다. 요청 기록은 `/var/log/commlab/http.log`, 만든 이벤트는 `/var/log/commlab/events.log`.

WebSocket 을 프록시(`ws://localhost:9460/ws`, 설정 `/srv/lab/haproxy.cfg`) 너머로 쓰는데, 몇 초 동안 메시지가 없으면 연결이 끊깁니다. 프록시의 일반 HTTP 요청 시간 제한(client·server 4초)은 **그대로 두고**, 업그레이드된 WebSocket 연결만 오래(1시간) 유지되게 하세요. 고친 뒤 `sh /srv/lab/restart-proxy.sh`.

채점은 프록시로 붙어 6초 쉰 뒤 `{"op": "ping"}` 을 보내 `pong` 이 오는지 봅니다.', '업그레이드된 연결(터널)에만 적용되는 HAProxy 시간 제한이 따로 있습니다(객관식 참고). defaults 에 넣으면 됩니다.', 'sed -i ''s/^    timeout server 4s$/    timeout server 4s\\n    timeout tunnel 1h/'' /srv/lab/haproxy.cfg
sh /srv/lab/restart-proxy.sh
python3 -c "
from websockets.sync.client import connect
import json, time
ws = connect(''ws://localhost:9460/ws''); print(ws.recv()); time.sleep(6)
ws.send(json.dumps({''op'': ''ping''})); print(ws.recv())
"

# timeout client/server 를 1시간으로 올리면 일반 요청이 매달려도 1시간을 기다리게 된다. 터널에만 길게 준다', '["sh", "-c", "echo c2V0IC1lCmNkIC8KaWYgWyAtZiAvcnVuL2NvbW1sYWIvbGFiLWhhcHJveHkucGlkIF07IHRoZW4KICBwPSQoY2F0IC9ydW4vY29tbWxhYi9sYWItaGFwcm94eS5waWQpCiAgaWYga2lsbCAtMCAiJHAiIDI+L2Rldi9udWxsICYmIGdyZXAgLXEgaGFwcm94eSAvcHJvYy8kcC9jbWRsaW5lIDI+L2Rldi9udWxsOyB0aGVuIGtpbGwgLTkgIiRwIiAyPi9kZXYvbnVsbCB8fCB0cnVlOyBmaQogIHJtIC1mIC9ydW4vY29tbWxhYi9sYWItaGFwcm94eS5waWQKZmkKcm0gLXJmIC9zcnYvbGFiIC92YXIvdG1wLy5sYWJfKiAvdG1wLyoudHh0OyBta2RpciAtcCAvc3J2L2xhYgplY2hvIFoyeHZZbUZzQ2lBZ0lDQnNiMmNnYzNSa2IzVjBJR1p2Y20xaGRDQnlZWGNnYkc5allXd3dDbVJsWm1GMWJIUnpDaUFnSUNCdGIyUmxJR2gwZEhBS0lDQWdJR3h2WnlCbmJHOWlZV3dLSUNBZ0lHOXdkR2x2YmlCb2RIUndiRzluQ2lBZ0lDQjBhVzFsYjNWMElHTnZibTVsWTNRZ05YTUtJQ0FnSUhScGJXVnZkWFFnWTJ4cFpXNTBJRFJ6Q2lBZ0lDQjBhVzFsYjNWMElITmxjblpsY2lBMGN3cG1jbTl1ZEdWdVpDQjNaV0lLSUNBZ0lHSnBibVFnTVRJM0xqQXVNQzR4T2prME5qQUtJQ0FnSUdSbFptRjFiSFJmWW1GamEyVnVaQ0JoY0hBS1ltRmphMlZ1WkNCaGNIQUtJQ0FnSUhObGNuWmxjaUJoY0hBZ01USTNMakF1TUM0eE9qZ3dPREFLIHwgYmFzZTY0IC1kID4gL3Nydi9sYWIvaGFwcm94eS5jZmcKZWNobyBJeUV2WW1sdUwzTm9DaU1nTDNOeWRpOXNZV0l2YUdGd2NtOTRlUzVqWm1jZzY2R2NJT3lMcE95S3RTRHRsSVRyb1ozc2k1d29NVEkzTGpBdU1DNHhPamswTmpBcDY2VzhJT3VMcE95TG5DRHJuWVRzbXJUcmk2UUthR0Z3Y205NGVTQXRZeUF0Y1NBdFppQXZjM0oyTDJ4aFlpOW9ZWEJ5YjNoNUxtTm1aeUI4ZkNCN0lHaGhjSEp2ZUhrZ0xXTWdMV1lnTDNOeWRpOXNZV0l2YUdGd2NtOTRlUzVqWm1jN0lHVjRhWFFnTVRzZ2ZRcHBaaUJiSUMxbUlDOXlkVzR2WTI5dGJXeGhZaTlzWVdJdGFHRndjbTk0ZVM1d2FXUWdYVHNnZEdobGJpQndQU1FvWTJGMElDOXlkVzR2WTI5dGJXeGhZaTlzWVdJdGFHRndjbTk0ZVM1d2FXUXBPeUJyYVd4c0lDMHdJQ0lrY0NJZ01qNHZaR1YyTDI1MWJHd2dKaVlnWjNKbGNDQXRjU0JvWVhCeWIzaDVJQzl3Y205akx5UndMMk50Wkd4cGJtVWdNajR2WkdWMkwyNTFiR3dnSmlZZ2EybHNiQ0FpSkhBaU95QnpiR1ZsY0NBd0xqTTdJR1pwQ201dmFIVndJSE5vSUMxaklDZGxlR1ZqSUdoaGNISnZlSGtnTFdSaUlDMW1JQzl6Y25ZdmJHRmlMMmhoY0hKdmVIa3VZMlpuSnlBK1BpOTJZWEl2Ykc5bkwyTnZiVzFzWVdJdmJHRmlMV2hoY0hKdmVIa3ViRzluSURJK0pqRWdKZ3BsWTJodklDUWhJRDRnTDNKMWJpOWpiMjF0YkdGaUwyeGhZaTFvWVhCeWIzaDVMbkJwWkFwcFBUQTdJSFZ1ZEdsc0lHNWpJQzE2SURFeU55NHdMakF1TVNBNU5EWXdJREkrTDJSbGRpOXVkV3hzT3lCa2J5QnBQU1FvS0drck1Ta3BPeUJiSUNScElDMXNkQ0F5TlNCZElIeDhJSHNnWldOb2J5QWljSEp2ZUhrZ1pHbGtJRzV2ZENCemRHRnlkQ0lnUGlZeU95QmxlR2wwSURFN0lIMDdJSE5zWldWd0lEQXVNanNnWkc5dVpRcGxZMmh2SUNKd2NtOTRlU0J5WlhOMFlYSjBaV1FpQ2c9PSB8IGJhc2U2NCAtZCA+IC9zcnYvbGFiL3Jlc3RhcnQtcHJveHkuc2gKZWNobyBleUpsZG1WdWRGOXRjeUk2SURZd01EQXdmUT09IHwgYmFzZTY0IC1kID4gL3Nydi9sYWIvaHR0cC5qc29uCgpjb21tLWxhYi1zdGFydCBodHRwID4vZGV2L251bGwKY2htb2QgNzU1IC9zcnYvbGFiL3Jlc3RhcnQtcHJveHkuc2gKc2ggL3Nydi9sYWIvcmVzdGFydC1wcm94eS5zaCA+L2Rldi9udWxsCg== | base64 -d > /var/tmp/.s.sh && bash /var/tmp/.s.sh; rc=$?; rm -f /var/tmp/.s.sh; exit $rc"]', '["sh", "-c", "( grep -qE ''^ *timeout client +4s'' /srv/lab/haproxy.cfg && grep -qE ''^ *timeout server +4s'' /srv/lab/haproxy.cfg && grep -E ''^ *timeout tunnel '' /srv/lab/haproxy.cfg | awk ''{v=$3; n=v+0; u=v; sub(/^[0-9]+/, \\"\\", u); s=(u==\\"m\\")?n*60:(u==\\"h\\")?n*3600:(u==\\"d\\")?n*86400:(u==\\"s\\")?n:n/1000; if (s >= 10) ok=1} END {exit !ok}'' ) && ( python3 -c \\"\\nfrom websockets.sync.client import connect\\nimport json, time, sys\\ntry:\\n    ws = connect(''ws://localhost:9460/ws'', open_timeout=3); ws.recv(); time.sleep(6)\\n    ws.send(json.dumps({''op'': ''ping''}))\\n    m = json.loads(ws.recv(timeout=3)); ws.close(); sys.exit(0 if m.get(''type'') == ''pong'' else 1)\\nexcept Exception:\\n    sys.exit(1)\\n\\" )"]', 'terminal', NULL, NULL, NULL, NULL, NULL, '[{"label": "일반 요청 시간 제한은 4초 그대로이고 터널 제한은 10초 이상이다", "cmd": ["sh", "-c", "grep -qE ''^ *timeout client +4s'' /srv/lab/haproxy.cfg && grep -qE ''^ *timeout server +4s'' /srv/lab/haproxy.cfg && grep -E ''^ *timeout tunnel '' /srv/lab/haproxy.cfg | awk ''{v=$3; n=v+0; u=v; sub(/^[0-9]+/, \\"\\", u); s=(u==\\"m\\")?n*60:(u==\\"h\\")?n*3600:(u==\\"d\\")?n*86400:(u==\\"s\\")?n:n/1000; if (s >= 10) ok=1} END {exit !ok}''"]}, {"label": "6초 쉰 WebSocket 이 살아 있다", "cmd": ["sh", "-c", "python3 -c \\"\\nfrom websockets.sync.client import connect\\nimport json, time, sys\\ntry:\\n    ws = connect(''ws://localhost:9460/ws'', open_timeout=3); ws.recv(); time.sleep(6)\\n    ws.send(json.dumps({''op'': ''ping''}))\\n    m = json.loads(ws.recv(timeout=3)); ws.close(); sys.exit(0 if m.get(''type'') == ''pong'' else 1)\\nexcept Exception:\\n    sys.exit(1)\\n\\""]}]', '[{"title": "MDN: WebSocket.close() 와 닫힘 코드", "url": "https://developer.mozilla.org/ko/docs/Web/API/WebSocket/close"}, {"title": "HAProxy 2.4: timeout tunnel", "url": "https://docs.haproxy.org/2.4/configuration.html#4.2-timeout%20tunnel"}, {"title": "HTML 표준: Server-sent events (재연결과 Last-Event-ID)", "url": "https://html.spec.whatwg.org/multipage/server-sent-events.html"}]'
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1658 AND order_index = 5);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1658, 6, '자꾸 끊기는 SSE 를 빠짐없이 이어 받는 클라이언트', '이 터미널의 `http://localhost:8080` 서버는 주문 이벤트를 몇 초마다 만들고, `/events?after=N`(짧은 폴링), `/events/wait?after=N&timeout=초`(롱 폴링), `/stream`(SSE), `/ws`(WebSocket)로 내보냅니다. 요청 기록은 `/var/log/commlab/http.log`, 만든 이벤트는 `/var/log/commlab/events.log`.

SSE 를 `http://localhost:9460/stream` 프록시로만 받을 수 있는데, 이 프록시는 **고칠 수 없고** 3초 동안 오가는 데이터가 없으면 연결을 끊습니다(이벤트는 4초마다라 이벤트 하나쯤 받고 끊김).

`/srv/lab/start.txt` 의 이벤트 id **다음부터** 이어지는 5개 이벤트의 `order` 를, 빠지거나 겹치지 않게 순서대로 `/srv/lab/orders.txt` 에 한 줄씩 적으세요. 연결이 끊기면 마지막으로 받은 id 를 알려 주며 다시 붙어야 합니다(브라우저 EventSource 가 하는 일을 직접 합니다).', 'curl 한 번은 끊기면 끝납니다. 반복문으로 다시 붙되, 받은 `id:` 의 마지막 값을 `Last-Event-ID` 머리글로 보내세요. 이미 받은 이벤트를 다시 받지 않는지 확인하세요.', 'python3 - <<''PY''
import json, urllib.request
last = int(open(''/srv/lab/start.txt'').read()); got = []
while len(got) < 5:
    req = urllib.request.Request(''http://localhost:9460/stream'', headers={''Last-Event-ID'': str(last)})
    try:
        with urllib.request.urlopen(req, timeout=10) as r:
            for raw in r:
                line = raw.decode().strip()
                if line.startswith(''id:''):
                    last = int(line[3:])
                elif line.startswith(''data:''):
                    got.append(json.loads(line[5:])[''order''])
                    if len(got) == 5:
                        break
    except Exception as e:
        print(''reconnect after'', last, type(e).__name__)
open(''/srv/lab/orders.txt'', ''w'').write(''\\n''.join(got[:5]) + ''\\n'')
PY
cat /srv/lab/orders.txt

# id 를 data 보다 먼저 읽어 두고, 이벤트를 다 받은 뒤에만 last 를 믿는다. 서버는 Last-Event-ID 다음부터 보내 겹치지 않는다', '["sh", "-c", "echo c2V0IC1lCmNkIC8KaWYgWyAtZiAvcnVuL2NvbW1sYWIvbGFiLWhhcHJveHkucGlkIF07IHRoZW4KICBwPSQoY2F0IC9ydW4vY29tbWxhYi9sYWItaGFwcm94eS5waWQpCiAgaWYga2lsbCAtMCAiJHAiIDI+L2Rldi9udWxsICYmIGdyZXAgLXEgaGFwcm94eSAvcHJvYy8kcC9jbWRsaW5lIDI+L2Rldi9udWxsOyB0aGVuIGtpbGwgLTkgIiRwIiAyPi9kZXYvbnVsbCB8fCB0cnVlOyBmaQogIHJtIC1mIC9ydW4vY29tbWxhYi9sYWItaGFwcm94eS5waWQKZmkKcm0gLXJmIC9zcnYvbGFiIC92YXIvdG1wLy5sYWJfKiAvdG1wLyoudHh0OyBta2RpciAtcCAvc3J2L2xhYgplY2hvIFoyeHZZbUZzQ2lBZ0lDQnNiMmNnYzNSa2IzVjBJR1p2Y20xaGRDQnlZWGNnYkc5allXd3dDbVJsWm1GMWJIUnpDaUFnSUNCdGIyUmxJR2gwZEhBS0lDQWdJR3h2WnlCbmJHOWlZV3dLSUNBZ0lHOXdkR2x2YmlCb2RIUndiRzluQ2lBZ0lDQjBhVzFsYjNWMElHTnZibTVsWTNRZ05YTUtJQ0FnSUhScGJXVnZkWFFnWTJ4cFpXNTBJRE56Q2lBZ0lDQjBhVzFsYjNWMElITmxjblpsY2lBemN3cG1jbTl1ZEdWdVpDQjNaV0lLSUNBZ0lHSnBibVFnTVRJM0xqQXVNQzR4T2prME5qQUtJQ0FnSUdSbFptRjFiSFJmWW1GamEyVnVaQ0JoY0hBS1ltRmphMlZ1WkNCaGNIQUtJQ0FnSUhObGNuWmxjaUJoY0hBZ01USTNMakF1TUM0eE9qZ3dPREFLIHwgYmFzZTY0IC1kID4gL3Nydi9sYWIvaGFwcm94eS5jZmcKZWNobyBJeUV2WW1sdUwzTm9DaU1nTDNOeWRpOXNZV0l2YUdGd2NtOTRlUzVqWm1jZzY2R2NJT3lMcE95S3RTRHRsSVRyb1ozc2k1d29NVEkzTGpBdU1DNHhPamswTmpBcDY2VzhJT3VMcE95TG5DRHJuWVRzbXJUcmk2UUthR0Z3Y205NGVTQXRZeUF0Y1NBdFppQXZjM0oyTDJ4aFlpOW9ZWEJ5YjNoNUxtTm1aeUI4ZkNCN0lHaGhjSEp2ZUhrZ0xXTWdMV1lnTDNOeWRpOXNZV0l2YUdGd2NtOTRlUzVqWm1jN0lHVjRhWFFnTVRzZ2ZRcHBaaUJiSUMxbUlDOXlkVzR2WTI5dGJXeGhZaTlzWVdJdGFHRndjbTk0ZVM1d2FXUWdYVHNnZEdobGJpQndQU1FvWTJGMElDOXlkVzR2WTI5dGJXeGhZaTlzWVdJdGFHRndjbTk0ZVM1d2FXUXBPeUJyYVd4c0lDMHdJQ0lrY0NJZ01qNHZaR1YyTDI1MWJHd2dKaVlnWjNKbGNDQXRjU0JvWVhCeWIzaDVJQzl3Y205akx5UndMMk50Wkd4cGJtVWdNajR2WkdWMkwyNTFiR3dnSmlZZ2EybHNiQ0FpSkhBaU95QnpiR1ZsY0NBd0xqTTdJR1pwQ201dmFIVndJSE5vSUMxaklDZGxlR1ZqSUdoaGNISnZlSGtnTFdSaUlDMW1JQzl6Y25ZdmJHRmlMMmhoY0hKdmVIa3VZMlpuSnlBK1BpOTJZWEl2Ykc5bkwyTnZiVzFzWVdJdmJHRmlMV2hoY0hKdmVIa3ViRzluSURJK0pqRWdKZ3BsWTJodklDUWhJRDRnTDNKMWJpOWpiMjF0YkdGaUwyeGhZaTFvWVhCeWIzaDVMbkJwWkFwcFBUQTdJSFZ1ZEdsc0lHNWpJQzE2SURFeU55NHdMakF1TVNBNU5EWXdJREkrTDJSbGRpOXVkV3hzT3lCa2J5QnBQU1FvS0drck1Ta3BPeUJiSUNScElDMXNkQ0F5TlNCZElIeDhJSHNnWldOb2J5QWljSEp2ZUhrZ1pHbGtJRzV2ZENCemRHRnlkQ0lnUGlZeU95QmxlR2wwSURFN0lIMDdJSE5zWldWd0lEQXVNanNnWkc5dVpRcGxZMmh2SUNKd2NtOTRlU0J5WlhOMFlYSjBaV1FpQ2c9PSB8IGJhc2U2NCAtZCA+IC9zcnYvbGFiL3Jlc3RhcnQtcHJveHkuc2gKZWNobyBleUpsZG1WdWRGOXRjeUk2SURRd01EQjkgfCBiYXNlNjQgLWQgPiAvc3J2L2xhYi9odHRwLmpzb24KCmNvbW0tbGFiLXN0YXJ0IGh0dHAgPi9kZXYvbnVsbApjaG1vZCA3NTUgL3Nydi9sYWIvcmVzdGFydC1wcm94eS5zaApzaCAvc3J2L2xhYi9yZXN0YXJ0LXByb3h5LnNoID4vZGV2L251bGwKaT0wOyB1bnRpbCBbICIkKGNhdCAvdmFyL2xvZy9jb21tbGFiL2V2ZW50cy5sb2cgMj4vZGV2L251bGwgfCBncmVwIC1jIC4pIiAtZ2UgMiBdOyBkbyBpPSQoKGkrMSkpOyBbICRpIC1sdCA0MCBdIHx8IGV4aXQgMTsgc2xlZXAgMC4yNTsgZG9uZQp0YWlsIC0xIC92YXIvbG9nL2NvbW1sYWIvZXZlbnRzLmxvZyB8IGpxIC5pZCA+IC9zcnYvbGFiL3N0YXJ0LnR4dApjcCAvc3J2L2xhYi9zdGFydC50eHQgL3Zhci90bXAvLmxhYl9zdGFydApybSAtZiAvc3J2L2xhYi9oYXByb3h5LmNmZyAvc3J2L2xhYi9yZXN0YXJ0LXByb3h5LnNoCg== | base64 -d > /var/tmp/.s.sh && bash /var/tmp/.s.sh; rc=$?; rm -f /var/tmp/.s.sh; exit $rc"]', '["sh", "-c", "( N=$(cat /var/tmp/.lab_start); [ \\"$(grep \\" GET /stream\\" /var/log/commlab/http.log | grep -cv \\"lei=- \\")\\" -ge 2 ] || [ \\"$(grep -cE \\" GET /stream\\\\?after=\\" /var/log/commlab/http.log)\\" -ge 3 ] ) && ( N=$(cat /var/tmp/.lab_start); [ \\"$(grep -c . /srv/lab/orders.txt)\\" = 5 ] && [ \\"$(jq -r --argjson n \\"$N\\" ''select(.id > $n and .id <= $n + 5) | .order'' /var/log/commlab/events.log)\\" = \\"$(cat /srv/lab/orders.txt)\\" ] )"]', 'terminal', NULL, NULL, NULL, NULL, NULL, '[{"label": "다시 붙으며 어디까지 받았는지 알렸다", "cmd": ["sh", "-c", "N=$(cat /var/tmp/.lab_start); [ \\"$(grep \\" GET /stream\\" /var/log/commlab/http.log | grep -cv \\"lei=- \\")\\" -ge 2 ] || [ \\"$(grep -cE \\" GET /stream\\\\?after=\\" /var/log/commlab/http.log)\\" -ge 3 ]"]}, {"label": "이어지는 5개 이벤트를 빠짐없이 순서대로 받았다", "cmd": ["sh", "-c", "N=$(cat /var/tmp/.lab_start); [ \\"$(grep -c . /srv/lab/orders.txt)\\" = 5 ] && [ \\"$(jq -r --argjson n \\"$N\\" ''select(.id > $n and .id <= $n + 5) | .order'' /var/log/commlab/events.log)\\" = \\"$(cat /srv/lab/orders.txt)\\" ]"]}]', '[{"title": "MDN: WebSocket.close() 와 닫힘 코드", "url": "https://developer.mozilla.org/ko/docs/Web/API/WebSocket/close"}, {"title": "HAProxy 2.4: timeout tunnel", "url": "https://docs.haproxy.org/2.4/configuration.html#4.2-timeout%20tunnel"}, {"title": "HTML 표준: Server-sent events (재연결과 Last-Event-ID)", "url": "https://html.spec.whatwg.org/multipage/server-sent-events.html"}]'
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1658 AND order_index = 6);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1658, 7, '짧은 폴링과 롱 폴링의 요청 수 세기', '이 터미널의 `http://localhost:8080` 서버는 주문 이벤트를 몇 초마다 만들고, `/events?after=N`(짧은 폴링), `/events/wait?after=N&timeout=초`(롱 폴링), `/stream`(SSE), `/ws`(WebSocket)로 내보냅니다. 요청 기록은 `/var/log/commlab/http.log`, 만든 이벤트는 `/var/log/commlab/events.log`.

이벤트는 3초마다 생깁니다. 같은 일을 두 방식으로 해 보고 요청 수를 비교하세요.
1. **짧은 폴링**: 10초 동안 0.5초마다 `GET /events?after=마지막id` 로 새 이벤트를 묻는다.
2. **롱 폴링**: 이어서 10초 동안 `GET /events/wait?after=마지막id&timeout=20` 으로 새 이벤트를 기다려 받는다.

그다음 서버 기록 `http.log` 에서 짧은 폴링 요청 수와 롱 폴링 요청 수를 세어 `/srv/lab/count.txt` 에 `짧은폴링수 롱폴링수` 한 줄로 적으세요. (처음부터 다시 하려면 `comm-lab-start http`)', '`/events?`·`/events ` 와 `/events/wait` 를 grep 으로 구분해 세세요(`/events/wait` 도 `/events` 로 시작합니다). 10초 반복은 `end=$(( $(date +%s) + 10 ))` 처럼 시각으로 끊으면 편합니다.', 'last=$(curl -s localhost:8080/events | jq ".[-1].id // 0")
end=$(( $(date +%s) + 10 )); while [ $(date +%s) -lt $end ]; do r=$(curl -s "localhost:8080/events?after=$last"); l=$(echo "$r" | jq ".[-1].id // empty"); [ -n "$l" ] && last=$l; sleep 0.5; done
end=$(( $(date +%s) + 10 )); while [ $(date +%s) -lt $end ]; do r=$(curl -s "localhost:8080/events/wait?after=$last&timeout=20"); l=$(echo "$r" | jq ".[-1].id // empty" 2>/dev/null); [ -n "$l" ] && last=$l; done
S=$(grep -cE " GET /events(\\?| )" /var/log/commlab/http.log); W=$(grep -c " GET /events/wait" /var/log/commlab/http.log)
echo "$S $W" > /srv/lab/count.txt; cat /srv/lab/count.txt

# 같은 이벤트 서너 개를 받는 데 짧은 폴링은 스무 번 가까이, 롱 폴링은 이벤트 수만큼만 요청한다. 대신 롱 폴링은 기다리는 동안 연결을 붙잡아 둔다', '["sh", "-c", "echo c2V0IC1lCmNkIC8KaWYgWyAtZiAvcnVuL2NvbW1sYWIvbGFiLWhhcHJveHkucGlkIF07IHRoZW4KICBwPSQoY2F0IC9ydW4vY29tbWxhYi9sYWItaGFwcm94eS5waWQpCiAgaWYga2lsbCAtMCAiJHAiIDI+L2Rldi9udWxsICYmIGdyZXAgLXEgaGFwcm94eSAvcHJvYy8kcC9jbWRsaW5lIDI+L2Rldi9udWxsOyB0aGVuIGtpbGwgLTkgIiRwIiAyPi9kZXYvbnVsbCB8fCB0cnVlOyBmaQogIHJtIC1mIC9ydW4vY29tbWxhYi9sYWItaGFwcm94eS5waWQKZmkKcm0gLXJmIC9zcnYvbGFiIC92YXIvdG1wLy5sYWJfKiAvdG1wLyoudHh0OyBta2RpciAtcCAvc3J2L2xhYgplY2hvIGV5SmxkbVZ1ZEY5dGN5STZJRE13TURCOSB8IGJhc2U2NCAtZCA+IC9zcnYvbGFiL2h0dHAuanNvbgoKY29tbS1sYWItc3RhcnQgaHR0cCA+L2Rldi9udWxsCg== | base64 -d > /var/tmp/.s.sh && bash /var/tmp/.s.sh; rc=$?; rm -f /var/tmp/.s.sh; exit $rc"]', '["sh", "-c", "( S=$(grep -cE \\" GET /events(\\\\?| )\\" /var/log/commlab/http.log); W=$(grep -c \\" GET /events/wait\\" /var/log/commlab/http.log); set -- $(cat /srv/lab/count.txt); [ \\"$1\\" = \\"$S\\" ] && [ \\"$2\\" = \\"$W\\" ] && [ \\"$S\\" -ge 15 ] && [ \\"$W\\" -ge 2 ] && [ \\"$W\\" -le 8 ] && [ \\"$S\\" -gt $((W * 3)) ] )"]', 'terminal', NULL, NULL, NULL, NULL, NULL, '[{"label": "기록과 같은 수를 적었고 짧은 폴링이 훨씬 많다", "cmd": ["sh", "-c", "S=$(grep -cE \\" GET /events(\\\\?| )\\" /var/log/commlab/http.log); W=$(grep -c \\" GET /events/wait\\" /var/log/commlab/http.log); set -- $(cat /srv/lab/count.txt); [ \\"$1\\" = \\"$S\\" ] && [ \\"$2\\" = \\"$W\\" ] && [ \\"$S\\" -ge 15 ] && [ \\"$W\\" -ge 2 ] && [ \\"$W\\" -le 8 ] && [ \\"$S\\" -gt $((W * 3)) ]"]}]', '[{"title": "MDN: WebSocket.close() 와 닫힘 코드", "url": "https://developer.mozilla.org/ko/docs/Web/API/WebSocket/close"}, {"title": "HAProxy 2.4: timeout tunnel", "url": "https://docs.haproxy.org/2.4/configuration.html#4.2-timeout%20tunnel"}, {"title": "HTML 표준: Server-sent events (재연결과 Last-Event-ID)", "url": "https://html.spec.whatwg.org/multipage/server-sent-events.html"}]'
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1658 AND order_index = 7);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1658, 8, '너무 큰 WebSocket 메시지가 끊기는 한도 찾기', '이 터미널의 `http://localhost:8080` 서버는 주문 이벤트를 몇 초마다 만들고, `/events?after=N`(짧은 폴링), `/events/wait?after=N&timeout=초`(롱 폴링), `/stream`(SSE), `/ws`(WebSocket)로 내보냅니다. 요청 기록은 `/var/log/commlab/http.log`, 만든 이벤트는 `/var/log/commlab/events.log`.

어떤 클라이언트가 `ws://localhost:8080/ws` 로 큰 데이터를 보내면 연결이 끊깁니다. 이 서버는 JSON 이 아닌 글을 받으면 `{"type": "echo", ...}` 로 돌려줍니다.

1. 큰 글(예: 5MB)을 보내 연결이 끊길 때의 **닫힘 코드**를 확인하세요.
2. 끊기지 않고 echo 를 받는 **가장 큰 메시지 크기(바이트)** 를 찾으세요.

`/srv/lab/ws_limit.txt` 에 `닫힘코드 최대바이트` 한 줄로 적으세요.', '`websockets.sync.client.connect(주소, max_size=None)` 로 붙으면 클라이언트 쪽 한도는 없어집니다. 끊기면 `ConnectionClosedError` 에 받은 코드가 있습니다(`e.rcvd.code`). 크기는 이분 탐색으로 좁히세요.', 'python3 - <<''PY''
from websockets.sync.client import connect
def ok(n):
    ws = connect(''ws://localhost:8080/ws'', max_size=None); ws.recv()
    try:
        ws.send(''x'' * n); ws.recv(timeout=10); ws.close(); return True, None
    except Exception as e:
        return False, getattr(getattr(e, ''rcvd'', None), ''code'', None)
_, code = ok(5 * 1024 * 1024)
lo, hi = 1, 5 * 1024 * 1024
while lo < hi:
    mid = (lo + hi + 1) // 2
    if ok(mid)[0]: lo = mid
    else: hi = mid - 1
open(''/srv/lab/ws_limit.txt'', ''w'').write(''%s %d\\n'' % (code, lo))
PY
cat /srv/lab/ws_limit.txt

# 1009 Message Too Big. 이 서버(aiohttp)의 기본 한도는 4MiB 다. 큰 파일은 HTTP 로 올리고 WebSocket 으로는 "올라갔다" 알림만 보낸다', '["sh", "-c", "echo c2V0IC1lCmNkIC8KaWYgWyAtZiAvcnVuL2NvbW1sYWIvbGFiLWhhcHJveHkucGlkIF07IHRoZW4KICBwPSQoY2F0IC9ydW4vY29tbWxhYi9sYWItaGFwcm94eS5waWQpCiAgaWYga2lsbCAtMCAiJHAiIDI+L2Rldi9udWxsICYmIGdyZXAgLXEgaGFwcm94eSAvcHJvYy8kcC9jbWRsaW5lIDI+L2Rldi9udWxsOyB0aGVuIGtpbGwgLTkgIiRwIiAyPi9kZXYvbnVsbCB8fCB0cnVlOyBmaQogIHJtIC1mIC9ydW4vY29tbWxhYi9sYWItaGFwcm94eS5waWQKZmkKcm0gLXJmIC9zcnYvbGFiIC92YXIvdG1wLy5sYWJfKiAvdG1wLyoudHh0OyBta2RpciAtcCAvc3J2L2xhYgplY2hvIGV5SmxkbVZ1ZEY5dGN5STZJRFl3TURBd2ZRPT0gfCBiYXNlNjQgLWQgPiAvc3J2L2xhYi9odHRwLmpzb24KCmNvbW0tbGFiLXN0YXJ0IGh0dHAgPi9kZXYvbnVsbAo= | base64 -d > /var/tmp/.s.sh && bash /var/tmp/.s.sh; rc=$?; rm -f /var/tmp/.s.sh; exit $rc"]', '["sh", "-c", "( [ \\"$(awk ''NF{print $1, $2}'' /srv/lab/ws_limit.txt 2>/dev/null)\\" = \\"1009 4194304\\" ] )"]', 'terminal', NULL, NULL, NULL, NULL, NULL, '[{"label": "닫힘 코드와 최대 크기가 맞다", "cmd": ["sh", "-c", "[ \\"$(awk ''NF{print $1, $2}'' /srv/lab/ws_limit.txt 2>/dev/null)\\" = \\"1009 4194304\\" ]"]}]', '[{"title": "MDN: WebSocket.close() 와 닫힘 코드", "url": "https://developer.mozilla.org/ko/docs/Web/API/WebSocket/close"}, {"title": "HAProxy 2.4: timeout tunnel", "url": "https://docs.haproxy.org/2.4/configuration.html#4.2-timeout%20tunnel"}, {"title": "HTML 표준: Server-sent events (재연결과 Last-Event-ID)", "url": "https://html.spec.whatwg.org/multipage/server-sent-events.html"}]'
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1658 AND order_index = 8);
