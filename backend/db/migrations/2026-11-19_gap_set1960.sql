-- 세트 1960. 여러 번 실행해도 안전하다 (NOT EXISTS 가드). 원본: scripts/content-gen 의 세트 정의(502~504 는 gen_pilot_sets.py, 그 밖은 new_sets/set1960.py). 새 설치는 02_content_snapshot.sql. docs/specs/spec_pilot_gap_sets.md
INSERT INTO quest_set (id, title, description, sandbox_type, category)
SELECT 1960, '설계 한 판: 하루 3천만 쪽을 모으는 웹 크롤러, 남의 서버를 넘어뜨리지 않고', '검색에 쓸 웹 페이지를 모으는 프로그램을 설계합니다. 여기서 가장 느려야 할 때를 정하는 것은 우리 서버가 아니라 **상대 서버**입니다. 실습 두 개로 주소를 추리고 예의 바른 순서를 만들어 봅니다.', 'linux', '시스템 설계'
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest_set WHERE id = 1960);
UPDATE quest_set SET display_order = 0, unit_id = (SELECT id FROM unit WHERE id = 256), icon = '🕷️' WHERE id = 1960;
ALTER TABLE quest_set ADD COLUMN IF NOT EXISTS use_case VARCHAR(255) NULL;
UPDATE quest_set SET use_case = '남의 API 나 사이트를 대량으로 부를 때, 막히지 않고 폐도 끼치지 않는 속도를 설계할 수 있어요.' WHERE id = 1960;

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1960, 1, '어느 숫자가 우리를 막을까', '**웹 크롤러** · 하루 3천만 쪽을 모읍니다. 한 쪽은 평균 100KB 이고, 같은 사이트에는 1초에 한 번만 갑니다.

하루에 고르게 가져온다고 하고 셈하세요. 그리고 한 사이트만으로 하루에 가져올 수 있는 최대를 구하세요.', '3천만 ÷ 86,400 입니다. 한 사이트는 1초에 한 번, 하루는 86,400초입니다.', NULL, NULL, '[]', 'fill', '["350쪽", "3,500쪽", "86,400쪽", "3,600쪽", "약 350개", "10개"]', NULL, '30,000,000 ÷ 86,400 ≈ **347쪽**, 1초에 35MB 입니다. 서버 한두 대가 받을 만한 양입니다. 그런데 사이트 하나는 하루 86,400쪽이 끝이니 3천만 ÷ 86,400 ≈ **350개** 사이트를 늘 동시에 돌아야 합니다.

그래서 이 설계의 물음은 "어떻게 빨리 가져올까" 가 아니라 "**서로 다른 사이트를 어떻게 골고루 섞을까**" 입니다.', '[0, 2, 4]', '1초에 약 {0} 을 가져온다. 한 사이트에서는 하루에 많아야 {1} 이므로, 하루치를 채우려면 적어도 {2} 사이트를 함께 돌아야 한다.', NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1960 AND order_index = 1);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1960, 2, '다음에 갈 곳을 고르는 줄', '**웹 크롤러** · 하루 3천만 쪽을 모읍니다. 한 쪽은 평균 100KB 이고, 같은 사이트에는 1초에 한 번만 갑니다.

가져올 주소를 큐 하나에 넣고 차례대로 꺼냅니다. 뉴스 사이트 한 곳에서 링크 5만 개가 한꺼번에 들어왔습니다. 무슨 일이 생기고, 어떻게 바꿀까요?', '큐의 맨 앞 5만 개가 모두 같은 사이트입니다. 이 사이트에는 1초에 한 번만 갈 수 있습니다.', NULL, NULL, '[]', 'choice', '["작업자를 늘리면 한 사이트의 5만 개도 금세 끝난다. 큐는 하나로 그대로 두는 편이 단순하다", "큐가 넘친다. 한 번에 들어오는 링크를 100개로 자르고 나머지는 모두 버린다", "5만 개가 끝날 때까지 다른 사이트가 기다린다. 사이트마다 줄을 두고, 갈 수 있는 사이트에서 꺼낸다", "별일 없다. 같은 사이트면 연결을 다시 쓸 수 있어 오히려 빠르다"]', 2, '줄이 하나면 5만 초(약 14시간) 동안 맨 앞이 막혀 있습니다. 사이트마다 줄을 두면 이 사이트는 1초에 하나씩 나가고, 그 사이 다른 수백 곳을 가져옵니다. 뒤의 "예의 바른 순서" 실습에서 만들어 봅니다.

- 작업자를 늘려 5만 개를 금세 끝내면 그 사이트를 공격하는 것과 다름없습니다. 상대가 우리를 막아 버립니다.
- 버리면 막히지는 않지만 좋은 사이트의 글을 놓칩니다.
- 연결을 다시 쓰는 것은 좋지만, 1초에 한 번이라는 약속이 먼저입니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1960 AND order_index = 2);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1960, 3, '같은 페이지를 가리키는 주소', '모은 링크 `/srv/lab/links.txt` 에는 같은 페이지가 다른 모습으로 들어 있습니다.

```
https://news.example/a/3?id=3&page=1
https://NEWS.EXAMPLE/a/3?page=1&id=3
https://news.example/a/3?id=3&page=1#top
https://news.example/a/3?utm_source=mail&id=3&page=1
```

지금 `/srv/lab/same.py` 는 글자가 조금만 달라도 다른 페이지로 셉니다. 네 주소를 **하나로** 치도록 고치고, 가져올 쪽수가 얼마나 줄어드는지 보세요.

`/srv/lab/same.py` 에 뼈대가 있습니다. `TODO` 라고 적힌 두 곳만 채우면 됩니다.', '`utm_` 이 붙은 것을 빼고, 나머지는 이름 순서로 세웁니다. `#top` 은 `urlsplit` 이 이미 따로 떼어 두었습니다.', '# 순서만 다른 주소와 꼬리표만 다른 주소가 같은 값이 된다
```edit /srv/lab/same.py
     query = parse_qsl(u.query)            # [(''id'', ''3''), (''page'', ''1'')] 처럼 나뉜다
-    # TODO 1: utm_ 으로 시작하는 이름은 어디서 눌렀는지 적은 꼬리표다. 그것을 뺀 나머지를 sorted() 로 세워 다시 query 에 넣는다
+    query = sorted((k, v) for k, v in query if not k.startswith(''utm_''))
```

# 서버 이름은 대소문자를 가리지 않고, # 뒤는 화면 안의 자리일 뿐 서버에 가지도 않는다
```edit /srv/lab/same.py
     query = sorted((k, v) for k, v in query if not k.startswith(''utm_''))
-    # TODO 2: 이 페이지의 이름표 key 를 (소문자로 바꾼 u.netloc, u.path, tuple(query)) 로 만든다
-    key = line.strip()
+    key = (u.netloc.lower(), u.path, tuple(query))
     seen.add(key)
```

python3 /srv/lab/same.py /srv/lab/links.txt

# 서로 다른 페이지는 90개다. 주소는 188개이니 두 배가 넘는다. 그만큼 상대 서버를 덜 찾아가도 된다.
# 다만 규칙을 너무 세게 만들면 다른 페이지를 하나로 친다. page=1 과 page=2 는 다른 페이지다', '["sh", "-c", "rm -rf /srv/lab ; mkdir -p /srv/lab; mkdir -p /srv/lab; echo H4sIAAAAAAAC/51ZyW4aQRC95zci+Wimu2eNhFAWlFhxgiUfnFtEbGRQIKCA5Xx+SBGZmura4N7TXdt79apmvttttm8Gg1+z5+3l7M90tVnOBtNBKkaLh2EqLjbTx9kwvJrzx2L371js/h97vVtvXo5+Hd/dXo6/vf1ycz3eHw3t6HDoYv9FaKUbUwMPN8bD+9vgGu7h7Xy9wUfT6Gm3+r5dP/2+nw1X08USLEjGCy33VUs/eljf9+LBfRSNl1IJLpecL9TtAG4Hx9FYsraUhjFgS+nI5z71x3zG7uXYu+vJR3SsRKdKKUVeW8lnUKOFJ2xp5El5rKCaK+7G20+TG+RWQm4lsfKglkPjKVIAUugMjwO4HArPjTUcra0bKxYdlVHobMJK4yP2qcow8KyPIuAksjjJjOLuI4dqzogstKRGIgaICP6Ouzp1VqkWLGIyviagTZiEUytZHrDp4Wj78+Ln4mS2+7FcP578ETGIZxEak4a9urFqBTAVWUwRMtvTL4pLkOOCXNJ4KbFZzLtuBgkPBIDJcw79MHmPK6JBHjVi78ZcHzqxbPBloZEsk1sMiSMbHUuSJJYwUmUgA3t4dPDu6vOVWYYaofTcI0gAgq497QsKKkSbylnq1ruSFBDMFKJai9BYY7KeFBzIAcwCliqPHrFGZwM09IFLIpJy4EVAJgklMqCAHXFEqOdYE2h8sdIehRktyqCCPKdk0DRPJvQukO6ptYoB0hdrC+4QtmR1HU04k4QdTnrYm1UFyVJcBDOqhodQxdbBlXz15GKDFRckWL7Rh/YIQTMQ7/2kJ7AZsVWeATS2dY6VIgNhbEVRkARW25kiXyJVejtbfsFyEUqgcyTA1311MSUWIoAsBctFhe30hYWBW4xTdWlR4aKuRJwq4wZ1qT/BiUIdP5wqqaihYXrmSx+kCZ1jGyoRC/hUrCQDDg3EESBZPuVB5+R+sDqBkADaaEGlhvJ0eaaTkGeOJNTea0jKZoBjA7POcMtOYs+WeyJxUE5zNlE76DixZZtLBxIwVs1ZdHqe5aqgO/RkT124NUcP8ErtcrVw0upPZERMiLI73PtmAs7IGomxlLOzJklCAXKflBQIMcJdYb7wkUGe3zZlaztp9M4HO45czUFPkdn5Wh7PWOpRgbI1EDl3vLIERv1Rb1ee9aS+xpcXJZ4lK13C1BihtXMUOEEvyazrwat3GvZ1yuyfDadqsjnbs4DUxhaxmbL7gKybnwHuAt1cOP8haCn1DUPCokj/udJ7lrjBB4hArzeguOSklA9+HUHwwi/+NJ0t7lJwlmKh/JjDi1lVQfTnCtdIJzZubF0oJE99fEY5hxUFdFAQwkOrWBjBtU7mmiVkSvLwQdbLPWJFHz0g838BY1nevYAfAAA= | base64 -d | gzip -d > /srv/lab/links.txt\\nmkdir -p /srv/lab; cat > /srv/lab/same.py <<''SKELETON''\\n# 사용: python3 /srv/lab/same.py 주소목록      같은 페이지를 가리키는 주소를 하나로 친다\\nimport sys\\nfrom urllib.parse import urlsplit, parse_qsl\\nseen = set()\\ntotal = 0\\nfor line in open(sys.argv[1]):\\n    total += 1\\n    u = urlsplit(line.strip())\\n    query = parse_qsl(u.query)            # [(''id'', ''3''), (''page'', ''1'')] 처럼 나뉜다\\n    # TODO 1: utm_ 으로 시작하는 이름은 어디서 눌렀는지 적은 꼬리표다. 그것을 뺀 나머지를 sorted() 로 세워 다시 query 에 넣는다\\n    # TODO 2: 이 페이지의 이름표 key 를 (소문자로 바꾼 u.netloc, u.path, tuple(query)) 로 만든다\\n    key = line.strip()\\n    seen.add(key)\\nprint(f''주소 {total}개, 서로 다른 페이지 {len(seen)}개'')\\nSKELETON\\nchmod +x /srv/lab/same.py"]', '["sh", "-c", "( python3 -I -B -  <<''PY''\\nimport random, subprocess, sys, tempfile, os\\nr = random.Random()\\nrows = []\\nfor i in range(60):\\n    h, n = r.choice([''a.example'', ''b.example'']), r.randint(1, 25)\\n    rows.append(r.choice([f''https://{h}/p/{n}?b=2&a={n}'', f''https://{h.upper()}/p/{n}?a={n}&b=2'', f''https://{h}/p/{n}?a={n}&b=2#x'', f''https://{h}/p/{n}?a={n}&utm_medium=x&b=2'', f''https://{h}/p/{n}?a={n}&b=3'']) + ''\\\\n'')\\nfiles = globals().get(''files'') or {''in'': rows}\\nd = tempfile.mkdtemp()\\nfor k, v in files.items(): open(d + ''/'' + k, ''w'').write(''''.join(v))\\nopen(d + ''/ref.py'', ''w'').write(\\"# 사용: python3 /srv/lab/same.py 주소목록      같은 페이지를 가리키는 주소를 하나로 친다\\\\nimport sys\\\\nfrom urllib.parse import urlsplit, parse_qsl\\\\nseen = set()\\\\ntotal = 0\\\\nfor line in open(sys.argv[1]):\\\\n    total += 1\\\\n    u = urlsplit(line.strip())\\\\n    query = parse_qsl(u.query)            # [(''id'', ''3''), (''page'', ''1'')] 처럼 나뉜다\\\\n    query = sorted((k, v) for k, v in query if not k.startswith(''utm_''))\\\\n    key = (u.netloc.lower(), u.path, tuple(query))\\\\n    seen.add(key)\\\\nprint(f''주소 {total}개, 서로 다른 페이지 {len(seen)}개'')\\")\\ndef run(p):\\n    x = subprocess.run([sys.executable, p] + [d + ''/'' + n for n in [''in'']], capture_output=True, text=True, timeout=8)\\n    return x.stdout.split() if x.returncode == 0 else None\\na, b = run(d + ''/ref.py''), run(''/srv/lab/same.py'')\\nsys.exit(0 if b and a == b else 1)\\nPY\\n )"]', 'terminal', NULL, NULL, NULL, NULL, NULL, '[{"label": "다른 주소 목록에서도 같은 페이지를 하나로 친다", "cmd": ["sh", "-c", "python3 -I -B -  <<''PY''\\nimport random, subprocess, sys, tempfile, os\\nr = random.Random()\\nrows = []\\nfor i in range(60):\\n    h, n = r.choice([''a.example'', ''b.example'']), r.randint(1, 25)\\n    rows.append(r.choice([f''https://{h}/p/{n}?b=2&a={n}'', f''https://{h.upper()}/p/{n}?a={n}&b=2'', f''https://{h}/p/{n}?a={n}&b=2#x'', f''https://{h}/p/{n}?a={n}&utm_medium=x&b=2'', f''https://{h}/p/{n}?a={n}&b=3'']) + ''\\\\n'')\\nfiles = globals().get(''files'') or {''in'': rows}\\nd = tempfile.mkdtemp()\\nfor k, v in files.items(): open(d + ''/'' + k, ''w'').write(''''.join(v))\\nopen(d + ''/ref.py'', ''w'').write(\\"# 사용: python3 /srv/lab/same.py 주소목록      같은 페이지를 가리키는 주소를 하나로 친다\\\\nimport sys\\\\nfrom urllib.parse import urlsplit, parse_qsl\\\\nseen = set()\\\\ntotal = 0\\\\nfor line in open(sys.argv[1]):\\\\n    total += 1\\\\n    u = urlsplit(line.strip())\\\\n    query = parse_qsl(u.query)            # [(''id'', ''3''), (''page'', ''1'')] 처럼 나뉜다\\\\n    query = sorted((k, v) for k, v in query if not k.startswith(''utm_''))\\\\n    key = (u.netloc.lower(), u.path, tuple(query))\\\\n    seen.add(key)\\\\nprint(f''주소 {total}개, 서로 다른 페이지 {len(seen)}개'')\\")\\ndef run(p):\\n    x = subprocess.run([sys.executable, p] + [d + ''/'' + n for n in [''in'']], capture_output=True, text=True, timeout=8)\\n    return x.stdout.split() if x.returncode == 0 else None\\na, b = run(d + ''/ref.py''), run(''/srv/lab/same.py'')\\nsys.exit(0 if b and a == b else 1)\\nPY\\n"]}]', '[{"title": "RFC 9309: Robots Exclusion Protocol", "url": "https://www.rfc-editor.org/rfc/rfc9309.html"}, {"title": "Python: urllib.parse", "url": "https://docs.python.org/ko/3/library/urllib.parse.html"}]'
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1960 AND order_index = 3);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1960, 4, '예의 바른 순서 만들기', '`/srv/lab/todo.txt` 는 다섯 사이트의 할 일 90개입니다. 뉴스 사이트가 40개로 가장 많고 위키가 5개로 가장 적습니다. `/srv/lab/polite.py` 는 갈 수 있는 시각이 가장 이른 사이트를 골라 하나씩 가져오는 흉내를 냅니다.

그대로 돌리면 1초도 안 되어 끝나지만, 같은 사이트를 쉬지 않고 찾아갑니다. 사이트마다 **1초를 쉬게** 고치세요.

고치고 나면 끝난 시각은 몇 초인가요? 그 시간은 할 일 전체의 수로 정해지나요, 다른 것으로 정해지나요?

`/srv/lab/polite.py` 에 뼈대가 있습니다. `TODO` 라고 적힌 한 곳만 채우면 됩니다.', '`now` 는 방금 이 사이트를 찾아간 시각입니다. `GAP` 뒤에 다시 갈 수 있습니다.', '# 기다리는 것은 이 사이트뿐이다. 그동안 다른 사이트를 가져온다
```edit /srv/lab/polite.py
     if queues[host]:
-        # TODO 1: 이 사이트에 다시 갈 수 있는 시각을 적어 heapq.heappush(ready, (시각, host)) 로 되돌린다. 지금(now)부터 GAP 뒤다
-        heapq.heappush(ready, (now, host))
+        heapq.heappush(ready, (now + GAP, host))
 print(f''끝난 시각 {now / 1000:.2f}초, 1초 안에 다시 찾아간 횟수 {rude}번'')
```

python3 /srv/lab/polite.py /srv/lab/todo.txt

# 약 39초에 끝난다. 90개라서가 아니라 가장 많은 사이트가 40개라서다(첫 번째는 바로, 그 뒤로 39번 쉼).
# 우리 서버를 열 배로 늘려도 39초는 그대로다. 줄이려면 상대에게 허락을 받아 간격을 줄이거나, 덜 중요한 페이지를 덜 가져와야 한다', '["sh", "-c", "rm -rf /srv/lab ; mkdir -p /srv/lab; mkdir -p /srv/lab; echo H4sIAAAAAAAC/23USQ7CMBBE0b1PwQkIVZ3xOAwRRASClEU4Pmzj7+2XZT21W36P23ocv+fXZx4P1bk6pXdWhGKUQKlRGpQWpUPpUQYKC2iqRbboFuGiXKSLdhEv6k29CzOn3tSbelNv6k29qTf1QX1QH4WVoT6oD+qD+qA+qI8hrY/ls9/2vAjFKIFSozQoLUqH0qPQrAKaapEtukW4KBfpol3Ei3pT78LMqTf1/22/zMt9/6B5EYpRAoU3NygtSofSowwUFtBKt+Wafcx54RmjBEqN0qC0KF3apue09+RFKEYJlDr9AAWXacKDBgAA | base64 -d | gzip -d > /srv/lab/todo.txt\\nmkdir -p /srv/lab; cat > /srv/lab/polite.py <<''SKELETON''\\n# 사용: python3 /srv/lab/polite.py 할일목록      한 줄에 \\"사이트 경로\\"\\nimport sys, heapq\\nfrom collections import defaultdict, deque\\nGAP = 1000                # 같은 사이트에는 1초(1000ms)에 한 번만 간다\\nqueues = defaultdict(deque)\\nfor line in open(sys.argv[1]):\\n    host, path = line.split()\\n    queues[host].append(path)\\n\\nready = [(0, h) for h in queues]    # (갈 수 있는 시각, 사이트). 가장 이른 것이 먼저 나온다\\nheapq.heapify(ready)\\nnow, last, rude = 0, {}, 0\\nwhile ready:\\n    t, host = heapq.heappop(ready)\\n    now = max(now + 10, t)          # 우리 쪽은 10ms 마다 하나씩 보낼 수 있다\\n    queues[host].popleft()\\n    if host in last and now - last[host] < GAP:\\n        rude += 1\\n    last[host] = now\\n    if queues[host]:\\n        # TODO 1: 이 사이트에 다시 갈 수 있는 시각을 적어 heapq.heappush(ready, (시각, host)) 로 되돌린다. 지금(now)부터 GAP 뒤다\\n        heapq.heappush(ready, (now, host))\\nprint(f''끝난 시각 {now / 1000:.2f}초, 1초 안에 다시 찾아간 횟수 {rude}번'')\\nSKELETON\\nchmod +x /srv/lab/polite.py"]', '["sh", "-c", "( python3 -I -B -  <<''PY''\\nimport random, subprocess, sys, tempfile, os\\nr = random.Random()\\nrows = [f''h{h} /{i}\\\\n'' for h in range(6) for i in range(r.randint(2, 30))]\\nr.shuffle(rows)\\nfiles = globals().get(''files'') or {''in'': rows}\\nd = tempfile.mkdtemp()\\nfor k, v in files.items(): open(d + ''/'' + k, ''w'').write(''''.join(v))\\nopen(d + ''/ref.py'', ''w'').write(''# 사용: python3 /srv/lab/polite.py 할일목록      한 줄에 \\"사이트 경로\\"\\\\nimport sys, heapq\\\\nfrom collections import defaultdict, deque\\\\nGAP = 1000                # 같은 사이트에는 1초(1000ms)에 한 번만 간다\\\\nqueues = defaultdict(deque)\\\\nfor line in open(sys.argv[1]):\\\\n    host, path = line.split()\\\\n    queues[host].append(path)\\\\n\\\\nready = [(0, h) for h in queues]    # (갈 수 있는 시각, 사이트). 가장 이른 것이 먼저 나온다\\\\nheapq.heapify(ready)\\\\nnow, last, rude = 0, {}, 0\\\\nwhile ready:\\\\n    t, host = heapq.heappop(ready)\\\\n    now = max(now + 10, t)          # 우리 쪽은 10ms 마다 하나씩 보낼 수 있다\\\\n    queues[host].popleft()\\\\n    if host in last and now - last[host] < GAP:\\\\n        rude += 1\\\\n    last[host] = now\\\\n    if queues[host]:\\\\n        heapq.heappush(ready, (now + GAP, host))\\\\nprint(f\\\\''끝난 시각 {now / 1000:.2f}초, 1초 안에 다시 찾아간 횟수 {rude}번\\\\'')'')\\ndef run(p):\\n    x = subprocess.run([sys.executable, p] + [d + ''/'' + n for n in [''in'']], capture_output=True, text=True, timeout=8)\\n    return x.stdout.split() if x.returncode == 0 else None\\na, b = run(d + ''/ref.py''), run(''/srv/lab/polite.py'')\\nsys.exit(0 if b and a == b else 1)\\nPY\\n )"]', 'terminal', NULL, NULL, NULL, NULL, NULL, '[{"label": "다른 할 일 목록에서도 사이트마다 1초를 쉰다", "cmd": ["sh", "-c", "python3 -I -B -  <<''PY''\\nimport random, subprocess, sys, tempfile, os\\nr = random.Random()\\nrows = [f''h{h} /{i}\\\\n'' for h in range(6) for i in range(r.randint(2, 30))]\\nr.shuffle(rows)\\nfiles = globals().get(''files'') or {''in'': rows}\\nd = tempfile.mkdtemp()\\nfor k, v in files.items(): open(d + ''/'' + k, ''w'').write(''''.join(v))\\nopen(d + ''/ref.py'', ''w'').write(''# 사용: python3 /srv/lab/polite.py 할일목록      한 줄에 \\"사이트 경로\\"\\\\nimport sys, heapq\\\\nfrom collections import defaultdict, deque\\\\nGAP = 1000                # 같은 사이트에는 1초(1000ms)에 한 번만 간다\\\\nqueues = defaultdict(deque)\\\\nfor line in open(sys.argv[1]):\\\\n    host, path = line.split()\\\\n    queues[host].append(path)\\\\n\\\\nready = [(0, h) for h in queues]    # (갈 수 있는 시각, 사이트). 가장 이른 것이 먼저 나온다\\\\nheapq.heapify(ready)\\\\nnow, last, rude = 0, {}, 0\\\\nwhile ready:\\\\n    t, host = heapq.heappop(ready)\\\\n    now = max(now + 10, t)          # 우리 쪽은 10ms 마다 하나씩 보낼 수 있다\\\\n    queues[host].popleft()\\\\n    if host in last and now - last[host] < GAP:\\\\n        rude += 1\\\\n    last[host] = now\\\\n    if queues[host]:\\\\n        heapq.heappush(ready, (now + GAP, host))\\\\nprint(f\\\\''끝난 시각 {now / 1000:.2f}초, 1초 안에 다시 찾아간 횟수 {rude}번\\\\'')'')\\ndef run(p):\\n    x = subprocess.run([sys.executable, p] + [d + ''/'' + n for n in [''in'']], capture_output=True, text=True, timeout=8)\\n    return x.stdout.split() if x.returncode == 0 else None\\na, b = run(d + ''/ref.py''), run(''/srv/lab/polite.py'')\\nsys.exit(0 if b and a == b else 1)\\nPY\\n"]}]', '[{"title": "RFC 9309: Robots Exclusion Protocol", "url": "https://www.rfc-editor.org/rfc/rfc9309.html"}, {"title": "Python: urllib.parse", "url": "https://docs.python.org/ko/3/library/urllib.parse.html"}]'
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1960 AND order_index = 4);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1960, 5, '끝나지 않는 사이트', '**웹 크롤러** · 하루 3천만 쪽을 모읍니다. 한 쪽은 평균 100KB 이고, 같은 사이트에는 1초에 한 번만 갑니다.

어떤 달력 사이트에는 "다음 달" 링크가 있습니다. 크롤러는 2027년, 2028년을 지나 9999년까지 따라갔고, 하루 86,400쪽을 모두 이 달력에 썼습니다. 주소는 모두 다르니 중복 거르기에 걸리지 않습니다. 가장 알맞은 대책은 무엇일까요?', '9999년의 달력을 가리키는 사이트는 이 사이트 말고 또 있을까요?', NULL, NULL, '[]', 'choice', '["주소에 `calendar` 가 들어 있으면 가져오지 않는다", "한 번 가져온 페이지에서는 링크를 더 이상 따라가지 않고, 사람이 고른 주소 목록만 가져온다", "달력을 끝까지 다 가져온 뒤 내용이 빈 쪽을 지운다", "사이트마다 하루 몫과 깊이의 한도를 두고, 다른 곳에서 많이 가리키는 쪽부터 가져온다"]', 3, '끝없는 사이트는 실수로도(달력, 정렬 조합) 일부러도(함정) 만들어집니다. 모양을 하나하나 알아맞힐 수 없으니 **한 사이트가 쓸 수 있는 몫**을 정합니다. 그 안에서는 중요한 것부터 가져오게 하면, 9999년 달력은 아무도 가리키지 않으니 맨 뒤로 밀립니다.

- 이름으로 막으면 `diary` 라는 달력은 못 막고, 진짜 `calendar` 소개 글은 놓칩니다. 이미 알려진 함정을 막는 목록으로는 함께 쓸 만합니다.
- 링크를 따라가지 않으면 첫 화면만 모으게 됩니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1960 AND order_index = 5);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1960, 6, '다시 언제 가 볼까', '**웹 크롤러** · 하루 3천만 쪽을 모읍니다. 한 쪽은 평균 100KB 이고, 같은 사이트에는 1초에 한 번만 갑니다.

모은 1억 쪽 가운데 뉴스 첫 화면은 1시간마다 바뀌고, 10년 전 글은 거의 바뀌지 않습니다. 하루에 3천만 쪽만 가져올 수 있습니다. 새 글도 찾아야 하고 가진 것도 새롭게 해야 합니다. 어떻게 나눌까요?', '열 번 찾아갔는데 열 번 모두 그대로였던 페이지를, 내일 또 찾아가야 할까요?', NULL, NULL, '[]', 'choice', '["1억 쪽을 순서대로 돌아 사흘 남짓마다 모두 한 번씩 새로 가져온다. 어느 페이지도 빠지지 않아 공평하다", "새 글을 찾는 데만 쓰고, 가진 페이지는 다시 가지 않는다", "바뀌어 있었으면 다음 간격을 줄이고 그대로였으면 늘린다. 새 주소에 쓸 몫은 따로 떼어 둔다", "모든 페이지를 1시간마다 확인하도록 서버를 열 배로 늘린다"]', 2, '페이지마다 얼마나 자주 바뀌는지는 **찾아가 본 기록**이 알려 줍니다. 그대로면 1일, 2일, 4일로 늘리고 바뀌었으면 줄입니다. "바뀐 뒤로 달라졌으면 주세요" 라고 묻는 조건부 요청을 쓰면, 그대로일 때 본문을 받지 않아 양쪽 모두 가벼워집니다.

- 순서대로 돌면 뉴스는 사흘 늦고, 10년 전 글은 쓸데없이 100번 넘게 가져옵니다.
- 1시간마다 모두 보려면 1초에 28,000쪽입니다. 우리 서버보다 상대 서버들이 먼저 싫어합니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1960 AND order_index = 6);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1960, 7, '주소 하나가 거치는 길', '**웹 크롤러** · 하루 3천만 쪽을 모읍니다. 한 쪽은 평균 100KB 이고, 같은 사이트에는 1초에 한 번만 갑니다.

새로 찾은 주소가 저장된 페이지가 되기까지의 길입니다. 이미 본 주소는 줄에 넣기 전에 거르고, 상대가 오지 말라고 한 곳인지는 찾아가기 바로 전에 확인합니다.', '거르는 일은 앞에, 남의 서버에 가는 일은 뒤에 둡니다.', NULL, NULL, '[]', 'order', '["robots.txt 에서 가도 되는 곳인지 확인한다", "페이지에서 새 링크를 뽑아 처음 단계로 보낸다", "주소를 한 모양으로 다듬는다", "사이트마다의 줄에 넣고 갈 수 있는 시각을 기다린다", "이미 본 주소인지 확인해 버린다", "페이지를 가져와 원본을 저장한다"]', NULL, '마지막 단계가 다시 처음으로 이어지는 **고리**입니다. 고리가 있는 시스템은 하나의 실수가 스스로 커집니다. 다듬기를 빠뜨리면 같은 페이지가 두 배, 네 배로 늘어납니다. 그래서 거르는 일이 줄에 넣기 전에 있습니다.

robots.txt 는 사이트마다 한 번 가져와 하루쯤 담아 두고 씁니다.', '[2, 4, 3, 0, 5, 1]', NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1960 AND order_index = 7);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1960, 8, '같은 사이트를 두 서버가 맡으면', '**웹 크롤러** · 하루 3천만 쪽을 모읍니다. 한 쪽은 평균 100KB 이고, 같은 사이트에는 1초에 한 번만 갑니다.

크롤러를 서버 10대로 늘렸습니다. 서버마다 "같은 사이트에는 1초에 한 번" 을 지키는데, 어떤 사이트에서 "1초에 여섯 번이나 온다" 는 항의가 왔습니다. 가장 단순하게 고치는 방법은 무엇일까요?', '서버 여섯 대가 저마다 1초에 한 번씩 약속을 지켰습니다. 서로 물어보지 않고도 지키게 하려면요?', NULL, NULL, '[]', 'choice', '["사이트 이름으로 맡을 서버를 정해, 한 사이트는 언제나 한 서버가 맡게 한다", "서버마다 간격을 10초로 늘려, 열 대를 합쳐 1초에 한 번이 되게 한다", "찾아가기 전에 서버 열 대가 서로 물어, 마지막에 찾아간 시각을 늘 똑같이 맞춘다", "항의한 사이트만 목록에 넣어 다시는 가지 않는다"]', 0, '한 사이트를 **한 서버만** 맡으면 그 서버의 기억만으로 약속이 지켜집니다. 서버끼리 말할 필요가 없고, 이미 본 주소의 목록도 저절로 나뉩니다.

- 간격을 10초로 늘리면, 한 서버만 그 사이트의 주소를 가지고 있을 때 열 배 느려집니다.
- 서로 묻는 방법은 바르게 만들 수 있지만, 1초에 350번의 확인과 확인하는 곳의 장애까지 떠안습니다.

**약속을 지키는 데 필요한 기억을 한 곳에 모으기**는 배차의 기사 잠금, 채팅방의 번호 매기기에서도 쓴 방법입니다. 대신 서버를 늘리거나 한 대가 죽을 때 맡은 사이트를 옮기는 절차가 필요합니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1960 AND order_index = 8);

ALTER TABLE quest ADD COLUMN IF NOT EXISTS code_editor JSON NULL;
UPDATE quest SET code_editor = '{"kind": "file", "files": ["/srv/lab/same.py"], "runs": ["python3 /srv/lab/same.py /srv/lab/links.txt"]}' WHERE quest_set_id = 1960 AND order_index = 3;
UPDATE quest SET code_editor = '{"kind": "file", "files": ["/srv/lab/polite.py"], "runs": ["python3 /srv/lab/polite.py /srv/lab/todo.txt"]}' WHERE quest_set_id = 1960 AND order_index = 4;
