-- 세트 1964. 여러 번 실행해도 안전하다 (NOT EXISTS 가드). 원본: scripts/content-gen 의 세트 정의(502~504 는 gen_pilot_sets.py, 그 밖은 new_sets/set1964.py). 새 설치는 02_content_snapshot.sql. docs/specs/spec_pilot_gap_sets.md
INSERT INTO quest_set (id, title, description, sandbox_type, category)
SELECT 1964, '설계안 검산하기: 틀린 숫자 셋, 하나만 빠져도 멈추는 부품, 거꾸로 된 제한 시간', '남의 설계안을 믿지도 의심하지도 말고 **다시 셈해** 봅니다. 숫자 열 줄 가운데 틀린 것을 찾고, 부품을 하나씩 빼 보고, 제한 시간의 앞뒤를 견줍니다.', 'linux', '시스템 설계'
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest_set WHERE id = 1964);
UPDATE quest_set SET display_order = 0, unit_id = (SELECT id FROM unit WHERE id = 256), icon = '🧾' WHERE id = 1964;
ALTER TABLE quest_set ADD COLUMN IF NOT EXISTS use_case VARCHAR(255) NULL;
UPDATE quest_set SET use_case = '설계 문서를 받으면 숫자를 직접 다시 셈하고, 두 대로 그려 놓았지만 사실은 한 곳에 묶인 부품을 찾아낼 수 있어요.' WHERE id = 1964;

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1964, 1, '틀린 숫자 셋', '`/srv/lab/design.md` 는 주문 서비스의 설계안입니다. 열 줄 가운데 **세 줄의 결론이 틀렸습니다**. 틀린 줄의 번호를 `/tmp/wrong.txt` 에 적으세요(한 줄에 하나씩, 또는 빈칸으로 띄워).

앞줄의 숫자를 뒷줄이 가져다 씁니다. 1KB 는 1,000바이트, 하루는 86,400초, 1년은 365일로 셈합니다.', '셈은 `python3 -c "print(432000 / 86400)"` 처럼 합니다. 동시에 진행되는 건수는 1초에 들어오는 건수 × 한 건에 걸리는 초입니다. 모두 멀쩡해야 되는 일은 비율을 곱합니다.', 'cat /srv/lab/design.md

python3 <<''EOF''
print(''1'', 432000 / 86400)               # 하루는 86,400초
print(''2'', 432000 * 0.2 / 3600)          # 한 시간은 3,600초
print(''3'', 24 * 12)
print(''4'', 432000 * 2 / 1000, ''MB'')      # KB 를 1,000 으로 나누면 MB
print(''5'', 864 * 365 * 3 / 1000, ''GB'')   # 하루치 x 날수
print(''6'', 24 * 0.4)                     # 1초에 들어오는 수 x 걸리는 초
print(''7'', 24 * 0.4 / 4)                 # 동시에 진행되는 수 / 한 대가 맡는 수
print(''8'', 0.999 ** 3 * 100)             # 셋이 모두 멀쩡해야 한다
print(''9'', 30 * 24 * 60 * 0.001, ''분'')
print(''10'', 20000 * 3 / 1000, ''GB'')
EOF

echo ''5 7 8'' > /tmp/wrong.txt

# 5: 946GB 다. 열 배 틀렸다. 자릿수가 틀리면 디스크를 잘못 산다
# 7: 2.4대가 필요하니 2대로는 모자라고 3대다. 나눈 값은 올린다
# 8: 99.7% 다. 9번 줄의 셈은 맞지만, 이 주문은 한 달에 약 130분 멈춘다', '["sh", "-c", "rm -rf /srv/lab /tmp/wrong.txt; mkdir -p /srv/lab; mkdir -p /srv/lab; echo H4sIAAAAAAAC/3VT22rbQBB991cMlEALRuhm13o1hTyU/JOSbkGJBHZSq3VSOdjEjuMgqOII1ybOD2lG/9Cd1SUqJm8Ley5zzs5+ALrbY7wFEhHuBF3M5WmePQsKvVYLDK28p4kLeTjGuwewLbOt63r2lNIkRX+uVRf54Dz7O2WkQalHv4bQeQO1wJRa0yH5scRHQH6UJYJBJbvyGYOpH0GWuICPCd4nyoFFwgAvRrW0aTe1rWpOpc03EvKlDzRL8psAF3swTFx7fFvoqUEkqClZgMHs9SS0lrYPpGVA82sfGtGZ3evaJ301NwU/aLIt2J1mgRZ+F4CDa9kt4HOapW41D45Gsvr8NOZ5KHwFp3NciOWhoJsR2yi9rgbZOqFp1Ayqa7aMwOjsaVtX1oxYcFSp0t6PVFxpY/AzAi1F/vMch1Hh8bn24KVYC2WFgctCb3TuP9sFtJSB12O8j+tuC5LJjFXamGMggDYr3Ig6Ta/ZDv3eldz2//5tfkl+Q3x8wEs5+NLFs+odXVx68giOozlHwOtTbFbd88ql1Ywd/7g4i0o/nuVdRtWDo5UYDq468OOPlk6T/aeqP9uScaSHRxuOpBqKXqrdMXQ54bfT/MoDOotly41fZOr8ieh20S6+w+2CNa2Tg73q6scHa/UP3NlkV7YDAAA= | base64 -d | gzip -d > /srv/lab/design.md"]', '["sh", "-c", "( [ \\"$(tr -cs 0-9 \\"\\\\n\\" < /tmp/wrong.txt 2>/dev/null | grep -v \\"^$\\" | sort -nu | paste -sd,)\\" = \\"5,7,8\\" ] )"]', 'terminal', NULL, NULL, NULL, NULL, NULL, '[{"label": "결론이 틀린 줄을 모두, 그것만 적었다", "cmd": ["sh", "-c", "[ \\"$(tr -cs 0-9 \\"\\\\n\\" < /tmp/wrong.txt 2>/dev/null | grep -v \\"^$\\" | sort -nu | paste -sd,)\\" = \\"5,7,8\\" ]"]}]', '[{"title": "Google SRE Book: Addressing Cascading Failures", "url": "https://sre.google/sre-book/addressing-cascading-failures/"}]'
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1964 AND order_index = 1);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1964, 2, '결제 서버는 몇 대', '점심에는 결제가 1초에 24건 들어오고 한 건에 0.4초가 걸립니다. 서버 한 대는 동시에 4건까지 맡습니다. 한 대가 고장 나도 점심을 버텨야 합니다.', '동시에 진행되는 수를 먼저 구하고, 한 대가 맡는 수로 나눠 올립니다. 고장 날 한 대는 마지막에 더합니다.', NULL, NULL, '[]', 'fill', '["9.6", "60", "2대", "3대", "4대", "6대"]', NULL, '24 × 0.4 = **9.6건**, 9.6 ÷ 4 = 2.4 이니 올려서 **3대**, 한 대가 빠져도 3대가 남아야 하니 **4대**입니다. 24 ÷ 0.4 = 60 은 나눈 것이라 틀립니다. 오래 걸릴수록 동시에 쌓이는 것이 많아지니 곱하는 것이 맞습니다.', '[0, 3, 4]', '동시에 진행되는 결제는 {0}건이다. 이것만 맡으려면 {1}, 한 대가 고장 나도 버티려면 {2} 가 필요하다.', NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1964 AND order_index = 2);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1964, 3, '하나만 빠져도 멈추는 부품', '`/srv/lab/arch.txt` 는 설계안의 그림을 글로 옮긴 것입니다. 줄마다 `앞 뒤` 이고, 요청은 `user` 에서 시작해 `done` 에 닿으면 주문이 끝난 것입니다. 웹 서버도 DB 도 두 대씩이라 "모두 이중화했다" 고 적혀 있습니다.

`/srv/lab/spof.py` 의 빈칸을 채워 **하나만 빠져도 `done` 에 닿지 못하는 부품**을 이름순으로 한 줄에 하나씩 출력하세요.

```
python3 /srv/lab/spof.py /srv/lab/arch.txt
```

`/srv/lab/spof.py` 에 뼈대가 있습니다. `TODO` 라고 적힌 두 곳만 채우면 됩니다.', '부품을 하나 뺐다고 치고 user 에서 갈 수 있는 곳을 모두 따라가 봅니다. done 에 닿지 못하면 그 부품이 답입니다.', '# 고장 난 부품은 지나갈 수 없는 것으로 친다. 이미 간 곳을 다시 넣으면 끝나지 않는다
```edit /srv/lab/spof.py
         for a, b in links:
-            # TODO 1: now 에서 갈 수 있고, 고장 나지 않았고, 처음 가는 곳이면 seen 과 todo 에 넣는다
-            pass
+            if a == now and b != broken and b not in seen:
+                seen.add(b)
+                todo.append(b)
     return ''done'' in seen
```

# 하나만 빠져도 길이 끊기는 부품이 단일 장애점이다
```edit /srv/lab/spof.py
 for p in parts:
-    # TODO 2: p 를 뺐을 때 끝까지 갈 수 없으면 p 를 출력한다
-    pass
+    if not reach(p):
+        print(p)
```

python3 /srv/lab/spof.py /srv/lab/arch.txt

# lb 와 sw1 이 나온다. lb 는 그림에서 바로 보이지만 sw1(스위치)은 놓치기 쉽다.
# 웹 서버가 두 대여도 같은 스위치에 꽂혀 있으면 함께 끊긴다. 전원, 랙, 같은 계정, 같은 배포도 마찬가지다', '["sh", "-c", "rm -rf /srv/lab ; mkdir -p /srv/lab; mkdir -p /srv/lab; echo H4sIAAAAAAAC/ystTi1SSMkrNuQqhbKMuEBchZwkEG0EonOSFMpTkwyhtBEXiKNQXG4IYhiBGUCskJIEo4EmABWk5OelAhlGEAYA7z17/2gAAAA= | base64 -d | gzip -d > /srv/lab/arch.txt\\nmkdir -p /srv/lab; cat > /srv/lab/spof.py <<''SKELETON''\\n# 부품을 하나씩 빼 보고, 빠지면 주문이 끝나지 못하는 부품을 찾는다. 줄마다 \\"앞 뒤\\": 앞에서 뒤로 갈 수 있다\\nimport sys\\n\\nlinks = [line.split() for line in open(sys.argv[1]) if line.strip()]\\nparts = sorted({p for link in links for p in link} - {''user'', ''done''})\\n\\ndef reach(broken):\\n    # broken 을 뺀 채로 user 에서 done 까지 갈 수 있으면 True\\n    seen, todo = {''user''}, [''user'']\\n    while todo:\\n        now = todo.pop()\\n        for a, b in links:\\n            # TODO 1: now 에서 갈 수 있고, 고장 나지 않았고, 처음 가는 곳이면 seen 과 todo 에 넣는다\\n            pass\\n    return ''done'' in seen\\n\\nfor p in parts:\\n    # TODO 2: p 를 뺐을 때 끝까지 갈 수 없으면 p 를 출력한다\\n    pass\\nSKELETON\\nchmod +x /srv/lab/spof.py"]', '["sh", "-c", "( python3 -I -B -  <<''PY''\\nimport random, subprocess, sys, tempfile, os\\nr = random.Random()\\nrows = []; prev = [''user'']; one = r.randint(1, 4)\\nfor i in range(6):\\n    k = 1 if i == one else r.choice([1, 2, 3]); now = [f''p{i}_{j}'' for j in range(k)]\\n    for a in prev:\\n        for b in now: rows.append(f''{a} {b}\\\\n'')\\n    if r.random() < .5: rows.append(f''{r.choice(now)} dead{i}\\\\n'')\\n    prev = now\\nrows += [f''{a} only\\\\n'' for a in prev] + [''only done\\\\n'']\\nrows.append(''done report\\\\n'')\\nif r.random() < .5: rows += [''user side\\\\n'', ''side p0_0\\\\n'']\\nr.shuffle(rows)\\nfiles = globals().get(''files'') or {''in'': rows}\\nd = tempfile.mkdtemp()\\nfor k, v in files.items(): open(d + ''/'' + k, ''w'').write(''''.join(v))\\nopen(d + ''/ref.py'', ''w'').write(''# 부품을 하나씩 빼 보고, 빠지면 주문이 끝나지 못하는 부품을 찾는다. 줄마다 \\"앞 뒤\\": 앞에서 뒤로 갈 수 있다\\\\nimport sys\\\\n\\\\nlinks = [line.split() for line in open(sys.argv[1]) if line.strip()]\\\\nparts = sorted({p for link in links for p in link} - {\\\\''user\\\\'', \\\\''done\\\\''})\\\\n\\\\ndef reach(broken):\\\\n    # broken 을 뺀 채로 user 에서 done 까지 갈 수 있으면 True\\\\n    seen, todo = {\\\\''user\\\\''}, [\\\\''user\\\\'']\\\\n    while todo:\\\\n        now = todo.pop()\\\\n        for a, b in links:\\\\n            if a == now and b != broken and b not in seen:\\\\n                seen.add(b)\\\\n                todo.append(b)\\\\n    return \\\\''done\\\\'' in seen\\\\n\\\\nfor p in parts:\\\\n    if not reach(p):\\\\n        print(p)'')\\ndef run(p):\\n    x = subprocess.run([sys.executable, p] + [d + ''/'' + n for n in [''in'']], capture_output=True, text=True, timeout=8)\\n    return x.stdout.split() if x.returncode == 0 else None\\na, b = run(d + ''/ref.py''), run(''/srv/lab/spof.py'')\\nsys.exit(0 if b and a == b else 1)\\nPY\\n )"]', 'terminal', NULL, NULL, NULL, NULL, NULL, '[{"label": "다른 그림을 넣어도 바르게 찾는다", "cmd": ["sh", "-c", "python3 -I -B -  <<''PY''\\nimport random, subprocess, sys, tempfile, os\\nr = random.Random()\\nrows = []; prev = [''user'']; one = r.randint(1, 4)\\nfor i in range(6):\\n    k = 1 if i == one else r.choice([1, 2, 3]); now = [f''p{i}_{j}'' for j in range(k)]\\n    for a in prev:\\n        for b in now: rows.append(f''{a} {b}\\\\n'')\\n    if r.random() < .5: rows.append(f''{r.choice(now)} dead{i}\\\\n'')\\n    prev = now\\nrows += [f''{a} only\\\\n'' for a in prev] + [''only done\\\\n'']\\nrows.append(''done report\\\\n'')\\nif r.random() < .5: rows += [''user side\\\\n'', ''side p0_0\\\\n'']\\nr.shuffle(rows)\\nfiles = globals().get(''files'') or {''in'': rows}\\nd = tempfile.mkdtemp()\\nfor k, v in files.items(): open(d + ''/'' + k, ''w'').write(''''.join(v))\\nopen(d + ''/ref.py'', ''w'').write(''# 부품을 하나씩 빼 보고, 빠지면 주문이 끝나지 못하는 부품을 찾는다. 줄마다 \\"앞 뒤\\": 앞에서 뒤로 갈 수 있다\\\\nimport sys\\\\n\\\\nlinks = [line.split() for line in open(sys.argv[1]) if line.strip()]\\\\nparts = sorted({p for link in links for p in link} - {\\\\''user\\\\'', \\\\''done\\\\''})\\\\n\\\\ndef reach(broken):\\\\n    # broken 을 뺀 채로 user 에서 done 까지 갈 수 있으면 True\\\\n    seen, todo = {\\\\''user\\\\''}, [\\\\''user\\\\'']\\\\n    while todo:\\\\n        now = todo.pop()\\\\n        for a, b in links:\\\\n            if a == now and b != broken and b not in seen:\\\\n                seen.add(b)\\\\n                todo.append(b)\\\\n    return \\\\''done\\\\'' in seen\\\\n\\\\nfor p in parts:\\\\n    if not reach(p):\\\\n        print(p)'')\\ndef run(p):\\n    x = subprocess.run([sys.executable, p] + [d + ''/'' + n for n in [''in'']], capture_output=True, text=True, timeout=8)\\n    return x.stdout.split() if x.returncode == 0 else None\\na, b = run(d + ''/ref.py''), run(''/srv/lab/spof.py'')\\nsys.exit(0 if b and a == b else 1)\\nPY\\n"]}]', '[{"title": "Google SRE Book: Addressing Cascading Failures", "url": "https://sre.google/sre-book/addressing-cascading-failures/"}]'
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1964 AND order_index = 3);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1964, 4, '어느 것부터 두 대로 만들까', '하나만 빠져도 멈추는 부품이 둘입니다. 올해는 하나만 고칠 돈이 있습니다. 로드밸런서는 **1년에 두 번** 멈추고 **10분**이면 돌아옵니다. 스위치는 **4년에 한 번** 고장 나고 새것을 받아 바꾸는 데 **8시간**이 걸립니다. 고치는 값은 같습니다. 멈추는 시간을 가장 많이 줄이려면 무엇을 고칠까요?', '한 해에 멈추는 시간으로 바꿔 견줍니다. 횟수 × 한 번에 걸리는 시간입니다.', NULL, NULL, '[]', 'choice', '["스위치. 한 해로 치면 로드밸런서보다 여섯 배 오래 멈춘다", "로드밸런서. 1년에 두 번이면 4년에 여덟 번이라 스위치보다 훨씬 자주 멈춘다", "둘은 한 해에 멈추는 시간이 같으니 고치기 쉬운 것부터 한다", "둘 다 드문 일이니 웹 서버를 네 대로 늘리는 것이 더 낫다"]', 0, '로드밸런서는 한 해에 2 × 10 = **20분**, 스위치는 480분 ÷ 4 = **120분**입니다. 자주 멈추는 것보다 **오래 멈추는 것**이 더 클 때가 많습니다.

- 10분짜리 멈춤이 두 번이면 손님이 떠나는 서비스라면 횟수를 줄이는 쪽이 맞을 수 있습니다. 무엇을 줄이려는지가 먼저입니다.
- 스위치 대신 "새 스위치를 창고에 하나 사 두기" 로 8시간을 1시간으로 줄이는 길도 있습니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1964 AND order_index = 4);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1964, 5, '거꾸로 된 제한 시간', '`/srv/lab/timeout.txt` 는 요청이 지나는 길입니다. 줄마다 `부르는쪽 받는쪽 한번에_기다리는_초 부르는_횟수` 입니다.

```
order pay 5 2     order 는 pay 의 답을 5초 기다리고, 모두 두 번까지 부른다
```

받는 쪽이 뒤에서 쓰는 시간은 가장 길 때 **초 × 횟수**입니다. 부르는 쪽이 **한 번에 기다리는 초**가 이것보다 짧으면, 부르는 쪽은 포기했는데 뒤에서는 일이 계속됩니다. 그렇게 **먼저 포기하는 부르는 쪽**의 이름을 모두 `/tmp/early.txt` 에 한 줄에 하나씩 적으세요.', '줄마다 초 × 횟수를 옆에 적고, 바로 **윗줄의 기다리는 초**와 견줍니다. 여섯 줄이라 종이로 해도 됩니다.', '# 윗줄의 초(앞에서 기다리는 시간)와 이 줄의 초 x 횟수를 견준다
awk ''NR > 1 {print who, "는", wait "초 기다림, 뒤에서는 가장 길 때", $3 * $4 "초", (wait < $3 * $4 ? "<- 먼저 포기" : "")} {who = $1; wait = $3}'' /srv/lab/timeout.txt

printf ''gateway\\npay\\n'' > /tmp/early.txt

# gateway 는 8초에 포기하지만 order 는 10초까지 매달린다. pay 는 2초에 포기하는데 bank 는 3초를 기다린다.
# 앞에서 포기한 일을 뒤에서 계속하면, 손님이 다시 누를 때마다 같은 일이 쌓인다.
# order 가 pay 를 한 번만 부르고 bank 가 1.5초, ledger 가 db 를 한 번만 부르면 앞이 늘 뒤보다 길다. 똑같으면 빠듯해서 여유를 둔다. 하나를 고치면 그 앞뒤의 줄을 다시 견준다', '["sh", "-c", "rm -rf /srv/lab /tmp/early.txt; mkdir -p /srv/lab; mkdir -p /srv/lab; echo H4sIAAAAAAAC/0ssKFBITyxJLU+sVDA0UDDkgnHyi1JSixQsgCIQVgFQzFTBiAtEJyXmZSsYATlgRk5qSjpQgTFQKZSZkqRgCJQFAEyvt49cAAAA | base64 -d | gzip -d > /srv/lab/timeout.txt"]', '["sh", "-c", "( [ \\"$(tr -cs a-z \\"\\\\n\\" < /tmp/early.txt 2>/dev/null | grep -v \\"^$\\" | sort -u | paste -sd,)\\" = \\"gateway,pay\\" ] )"]', 'terminal', NULL, NULL, NULL, NULL, NULL, '[{"label": "먼저 포기하는 쪽을 모두, 그것만 적었다", "cmd": ["sh", "-c", "[ \\"$(tr -cs a-z \\"\\\\n\\" < /tmp/early.txt 2>/dev/null | grep -v \\"^$\\" | sort -u | paste -sd,)\\" = \\"gateway,pay\\" ]"]}]', '[{"title": "Google SRE Book: Addressing Cascading Failures", "url": "https://sre.google/sre-book/addressing-cascading-failures/"}]'
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1964 AND order_index = 5);

ALTER TABLE quest ADD COLUMN IF NOT EXISTS code_editor JSON NULL;
UPDATE quest SET code_editor = '{"kind": "file", "files": ["/srv/lab/spof.py"], "runs": ["python3 /srv/lab/spof.py /srv/lab/arch.txt"]}' WHERE quest_set_id = 1964 AND order_index = 3;
