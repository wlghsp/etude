-- 세트 1972. 여러 번 실행해도 안전하다 (NOT EXISTS 가드). 원본: scripts/content-gen 의 세트 정의(502~504 는 gen_pilot_sets.py, 그 밖은 new_sets/set1972.py). 새 설치는 02_content_snapshot.sql. docs/specs/spec_pilot_gap_sets.md
INSERT INTO quest_set (id, title, description, sandbox_type, category)
SELECT 1972, '주인이 여럿이거나 바뀔 때의 실습: 두 지역의 수 합치기, 과반이 가진 번호, 물러난 주 서버의 말', '서버 여러 대가 같은 답에 이르려면 규칙이 필요합니다. 합칠 때 두 번 세지 않는 규칙, 확정됐다고 말해도 되는 규칙, 옛 주인의 말을 거절하는 규칙을 한 줄씩 채워 봅니다.', 'linux', '시스템 설계'
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest_set WHERE id = 1972);
UPDATE quest_set SET display_order = 0, unit_id = (SELECT id FROM unit WHERE id = 252), icon = '🗳️' WHERE id = 1972;
ALTER TABLE quest_set ADD COLUMN IF NOT EXISTS is_advanced BOOLEAN NOT NULL DEFAULT FALSE;
UPDATE quest_set SET is_advanced = TRUE WHERE id = 1972;
ALTER TABLE quest_set ADD COLUMN IF NOT EXISTS use_case VARCHAR(255) NULL;
UPDATE quest_set SET use_case = '"과반이 동의했다", "임기가 바뀌었다" 는 말이 나오는 장애 기록을 읽고 무엇이 지켜졌는지 설명할 수 있어요.' WHERE id = 1972;

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1972, 1, '같은 소식을 두 번 들어도 틀리지 않는 셈', '좋아요를 서울과 도쿄에서 저마다 받고, 가끔 서로의 기록을 주고받습니다. 기록에는 **지역마다** 그 지역이 더한 수를 따로 적습니다.

```
서울이 가진 기록 seoul.txt     도쿄가 보낸 기록 tokyo.txt
seoul 120                     seoul 100
tokyo 80                      tokyo 95
```

지금 `/srv/lab/merge.py` 는 받은 수를 **더해서** 부풀립니다. 맞게 합치도록 고치고, 도쿄의 기록을 한 번 받을 때와 **두 번** 받을 때의 합계가 같은지 보세요.

`/srv/lab/merge.py` 에 뼈대가 있습니다. `TODO` 라고 적힌 한 곳만 채우면 됩니다.', '도쿄가 아는 "서울 100" 은 서울이 이미 아는 120 보다 새로운 소식일까요?', '# 지역마다의 수는 늘기만 하니 큰 것이 새것이다. 같은 기록을 두 번 받아도, 순서가 바뀌어도 결과가 같다
```edit /srv/lab/merge.py
         region, n = line.split()
-        # TODO 1: mine[region] 을 지금 가진 수 mine.get(region, 0) 과 받은 수 int(n) 가운데 큰 것으로 바꾼다. 더하면 안 된다
-        mine[region] = mine.get(region, 0) + int(n)
+        mine[region] = max(mine.get(region, 0), int(n))
 print('' ''.join(f''{r}={n}'' for r, n in sorted(mine.items())), ''합계'', sum(mine.values()))
```

cd /srv/lab; python3 merge.py seoul.txt tokyo.txt
cd /srv/lab; python3 merge.py seoul.txt tokyo.txt tokyo.txt

# 합계는 120 + 95 = 215 이고 두 번 받아도 그대로다. 네트워크가 같은 메시지를 다시 보내도 걱정이 없다.
# 좋아요 취소처럼 줄어드는 일이 있으면 이 규칙이 깨진다. 더한 수와 뺀 수를 따로 적어 저마다 큰 것을 고르고 마지막에 뺀다', '["sh", "-c", "rm -rf /srv/lab ; mkdir -p /srv/lab; mkdir -p /srv/lab; echo H4sIAAAAAAAC/ytOzS/NUTA0MuAqyc+uzFewMOACABfeQGoTAAAA | base64 -d | gzip -d > /srv/lab/seoul.txt; mkdir -p /srv/lab; echo H4sIAAAAAAAC/ytOzS/NUTA0MOAqyc+uzFewNOUCAPrezvoTAAAA | base64 -d | gzip -d > /srv/lab/tokyo.txt\\nmkdir -p /srv/lab; cat > /srv/lab/merge.py <<''SKELETON''\\n# 사용: python3 /srv/lab/merge.py 내기록 받은기록...      기록은 \\"지역 그지역이더한수\\" 이다\\nimport sys\\nmine = {}\\nfor path in sys.argv[1:]:\\n    for line in open(path):\\n        region, n = line.split()\\n        # TODO 1: mine[region] 을 지금 가진 수 mine.get(region, 0) 과 받은 수 int(n) 가운데 큰 것으로 바꾼다. 더하면 안 된다\\n        mine[region] = mine.get(region, 0) + int(n)\\nprint('' ''.join(f''{r}={n}'' for r, n in sorted(mine.items())), ''합계'', sum(mine.values()))\\nSKELETON\\nchmod +x /srv/lab/merge.py"]', '["sh", "-c", "( python3 -I -B -  <<''PY''\\nimport random, subprocess, sys, tempfile\\nr = random.Random(); d = tempfile.mkdtemp()\\nopen(d + ''/ref.py'', ''w'').write(''# 사용: python3 /srv/lab/merge.py 내기록 받은기록...      기록은 \\"지역 그지역이더한수\\" 이다\\\\nimport sys\\\\nmine = {}\\\\nfor path in sys.argv[1:]:\\\\n    for line in open(path):\\\\n        region, n = line.split()\\\\n        mine[region] = max(mine.get(region, 0), int(n))\\\\nprint(\\\\'' \\\\''.join(f\\\\''{r}={n}\\\\'' for r, n in sorted(mine.items())), \\\\''합계\\\\'', sum(mine.values()))'')\\ndef f(name, rows):\\n    open(d + ''/'' + name, ''w'').write(''''.join(rows)); return d + ''/'' + name\\ndef run(s, a):\\n    x = subprocess.run([sys.executable, s, *a], capture_output=True, text=True, timeout=8)\\n    return x.stdout.split() if x.returncode == 0 else None\\n\\nfs = [f(f''g{i}'', [f''{z} {r.randint(1, 500)}\\\\n'' for z in ''abcd'' if r.random() < 0.8] + [''e 3\\\\n'']) for i in range(4)]\\nA = [r.choices(fs, k=5) for _ in range(5)]\\nfor a in A:\\n    want, got = run(d + ''/ref.py'', a), run(''/srv/lab/merge.py'', a)\\n    if not got or want != got: sys.exit(1)\\nPY\\n )"]', 'terminal', NULL, NULL, NULL, NULL, NULL, '[{"label": "여러 번, 다른 순서로 받아도 바르게 합친다", "cmd": ["sh", "-c", "python3 -I -B -  <<''PY''\\nimport random, subprocess, sys, tempfile\\nr = random.Random(); d = tempfile.mkdtemp()\\nopen(d + ''/ref.py'', ''w'').write(''# 사용: python3 /srv/lab/merge.py 내기록 받은기록...      기록은 \\"지역 그지역이더한수\\" 이다\\\\nimport sys\\\\nmine = {}\\\\nfor path in sys.argv[1:]:\\\\n    for line in open(path):\\\\n        region, n = line.split()\\\\n        mine[region] = max(mine.get(region, 0), int(n))\\\\nprint(\\\\'' \\\\''.join(f\\\\''{r}={n}\\\\'' for r, n in sorted(mine.items())), \\\\''합계\\\\'', sum(mine.values()))'')\\ndef f(name, rows):\\n    open(d + ''/'' + name, ''w'').write(''''.join(rows)); return d + ''/'' + name\\ndef run(s, a):\\n    x = subprocess.run([sys.executable, s, *a], capture_output=True, text=True, timeout=8)\\n    return x.stdout.split() if x.returncode == 0 else None\\n\\nfs = [f(f''g{i}'', [f''{z} {r.randint(1, 500)}\\\\n'' for z in ''abcd'' if r.random() < 0.8] + [''e 3\\\\n'']) for i in range(4)]\\nA = [r.choices(fs, k=5) for _ in range(5)]\\nfor a in A:\\n    want, got = run(d + ''/ref.py'', a), run(''/srv/lab/merge.py'', a)\\n    if not got or want != got: sys.exit(1)\\nPY\\n"]}]', '[{"title": "The Raft Consensus Algorithm", "url": "https://raft.github.io/"}, {"title": "CRDT.tech", "url": "https://crdt.tech/"}]'
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1972 AND order_index = 1);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1972, 2, '몇 번까지 확정됐다고 말해도 될까', '주 서버가 번호를 매긴 기록을 다른 서버들에 보냅니다. 서버 다섯 대가 받은 마지막 번호는 주 서버부터 `9 7 9 4 6` 입니다. 주 서버가 지금 사라져도 **절대 잃지 않는** 것은 몇 번까지일까요?

과반(3대)이 가진 기록은, 나중에 어떤 3대가 모여 새 주 서버를 뽑아도 그 가운데 한 대는 가지고 있습니다. 그리고 새 주 서버는 모인 서버 가운데 기록이 가장 앞선 서버가 맡습니다. (이 기록은 모두 지금 주 서버가 뽑힌 뒤에 쓴 것이라고 합시다.) `/srv/lab/commit.py` 는 지금 가장 큰 번호를 확정으로 치고 있습니다. 고친 뒤 다섯 대와, 서버 하나가 9번까지 따라온 `9 9 9 4 6` 을 견줘 보세요.

`/srv/lab/commit.py` 에 뼈대가 있습니다. `TODO` 라고 적힌 한 곳만 채우면 됩니다.', '큰 것부터 세우면 9 9 7 6 4 입니다. 세 번째에 있는 번호를 가진 서버는 몇 대인가요?', '# 큰 순서로 세워 need 번째에 있는 번호는 앞의 서버들도 모두 가지고 있다
```edit /srv/lab/commit.py
 need = len(have) // 2 + 1                # 과반
-# TODO 1: need 대 이상이 가진 가장 큰 번호를 sure 에 넣는다. 큰 것부터 세우면(sorted(have, reverse=True)) need 번째 값이다
-sure = max(have)
+sure = sorted(have, reverse=True)[need - 1]
 print(f''서버 {len(have)}대, 과반 {need}대. {sure}번까지 확정. 아직 확정 아님: {max(have) - sure}건'')
```

python3 /srv/lab/commit.py 9 7 9 4 6
python3 /srv/lab/commit.py 9 9 9 4 6

# 첫 경우는 7번까지다. 9번을 가진 서버는 두 대뿐이라 그 둘이 사라지면 없던 일이 된다.
# 한 대만 더 따라오면 9번까지 확정된다. 가장 느린 서버(4번)는 결과에 영향을 주지 않는다. 과반만 기다리면 되는 까닭이다', '["sh", "-c", "rm -rf /srv/lab ; mkdir -p /srv/lab; \\nmkdir -p /srv/lab; cat > /srv/lab/commit.py <<''SKELETON''\\n# 사용: python3 /srv/lab/commit.py 서버마다_받은_마지막_번호...      (주 서버 자신의 것도 넣는다)\\nimport sys\\nhave = [int(x) for x in sys.argv[1:]]\\nneed = len(have) // 2 + 1                # 과반\\n# TODO 1: need 대 이상이 가진 가장 큰 번호를 sure 에 넣는다. 큰 것부터 세우면(sorted(have, reverse=True)) need 번째 값이다\\nsure = max(have)\\nprint(f''서버 {len(have)}대, 과반 {need}대. {sure}번까지 확정. 아직 확정 아님: {max(have) - sure}건'')\\nSKELETON\\nchmod +x /srv/lab/commit.py"]', '["sh", "-c", "( python3 -I -B -  <<''PY''\\nimport random, subprocess, sys, tempfile\\nr = random.Random(); d = tempfile.mkdtemp()\\nopen(d + ''/ref.py'', ''w'').write(\\"# 사용: python3 /srv/lab/commit.py 서버마다_받은_마지막_번호...      (주 서버 자신의 것도 넣는다)\\\\nimport sys\\\\nhave = [int(x) for x in sys.argv[1:]]\\\\nneed = len(have) // 2 + 1                # 과반\\\\nsure = sorted(have, reverse=True)[need - 1]\\\\nprint(f''서버 {len(have)}대, 과반 {need}대. {sure}번까지 확정. 아직 확정 아님: {max(have) - sure}건'')\\")\\ndef f(name, rows):\\n    open(d + ''/'' + name, ''w'').write(''''.join(rows)); return d + ''/'' + name\\ndef run(s, a):\\n    x = subprocess.run([sys.executable, s, *a], capture_output=True, text=True, timeout=8)\\n    return x.stdout.split() if x.returncode == 0 else None\\nA = [[str(r.randint(1, 40)) for _ in range(n)] for n in (3, 4, 5, 7) for _ in range(6)]\\nfor a in A:\\n    want, got = run(d + ''/ref.py'', a), run(''/srv/lab/commit.py'', a)\\n    if not got or want != got: sys.exit(1)\\nPY\\n )"]', 'terminal', NULL, NULL, NULL, NULL, NULL, '[{"label": "서버 수가 달라도 과반이 가진 번호를 찾는다", "cmd": ["sh", "-c", "python3 -I -B -  <<''PY''\\nimport random, subprocess, sys, tempfile\\nr = random.Random(); d = tempfile.mkdtemp()\\nopen(d + ''/ref.py'', ''w'').write(\\"# 사용: python3 /srv/lab/commit.py 서버마다_받은_마지막_번호...      (주 서버 자신의 것도 넣는다)\\\\nimport sys\\\\nhave = [int(x) for x in sys.argv[1:]]\\\\nneed = len(have) // 2 + 1                # 과반\\\\nsure = sorted(have, reverse=True)[need - 1]\\\\nprint(f''서버 {len(have)}대, 과반 {need}대. {sure}번까지 확정. 아직 확정 아님: {max(have) - sure}건'')\\")\\ndef f(name, rows):\\n    open(d + ''/'' + name, ''w'').write(''''.join(rows)); return d + ''/'' + name\\ndef run(s, a):\\n    x = subprocess.run([sys.executable, s, *a], capture_output=True, text=True, timeout=8)\\n    return x.stdout.split() if x.returncode == 0 else None\\nA = [[str(r.randint(1, 40)) for _ in range(n)] for n in (3, 4, 5, 7) for _ in range(6)]\\nfor a in A:\\n    want, got = run(d + ''/ref.py'', a), run(''/srv/lab/commit.py'', a)\\n    if not got or want != got: sys.exit(1)\\nPY\\n"]}]', '[{"title": "The Raft Consensus Algorithm", "url": "https://raft.github.io/"}, {"title": "CRDT.tech", "url": "https://crdt.tech/"}]'
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1972 AND order_index = 2);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1972, 3, '물러난 줄 모르는 주 서버', '주 서버 A(임기 3)의 네트워크가 잠깐 끊긴 사이에 B 가 새 주 서버(임기 4)로 뽑혔습니다. 다시 이어진 A 는 아직 자기가 주 서버인 줄 알고 기록을 보냅니다. `/srv/lab/msg.txt` 는 한 서버가 받은 메시지입니다.

```
임기 보낸서버 번호 값
4    B       3    price=120
3    A       3    price=90
```

지금 `/srv/lab/follow.py` 는 늦게 온 A 의 말로 B 의 기록을 덮어씁니다. 옛 임기의 메시지를 거절하도록 고치세요.

`/srv/lab/follow.py` 에 뼈대가 있습니다. `TODO` 라고 적힌 한 곳만 채우면 됩니다.', '`term` 은 지금까지 본 가장 큰 임기입니다.', '# 물러난 줄 모르는 옛 주 서버의 말이다. 새 주 서버를 한 번이라도 만났으면 옛 임기의 말은 듣지 않는다
```edit /srv/lab/follow.py
     t, index = int(t), int(index)
-    # TODO 1: 메시지의 임기 t 가 지금 아는 임기 term 보다 작으면 refused 를 1 올리고 continue 로 넘어간다
+    if t < term:
+        refused += 1
+        continue
     term = t
```

python3 /srv/lab/follow.py /srv/lab/msg.txt

# 고치기 전에는 3번이 price=90, 4번이 price=80 이었다. 고친 뒤에는 120 과 130 이고 두 건을 거절했다.
# A 는 과반에게 거절당하므로 자기 기록을 확정할 수 없다. 거절하는 답에 새 임기를 실어 보내면 A 도 물러난다.
# 시계를 쓰지 않았다는 것이 중요하다. "누가 나중인가" 를 시각이 아니라 뽑을 때마다 오르는 번호로 정한다', '["sh", "-c", "rm -rf /srv/lab ; mkdir -p /srv/lab; mkdir -p /srv/lab; echo H4sIAAAAAAAC/zNWcFQwVCgoykxOtTU0MOAyBvKNYHxDAy4TBScFYxjfCCIP41tCpE1g0sYQaRjfwoALAPCCnSReAAAA | base64 -d | gzip -d > /srv/lab/msg.txt\\nmkdir -p /srv/lab; cat > /srv/lab/follow.py <<''SKELETON''\\n# 사용: python3 /srv/lab/follow.py 받은메시지      줄마다 \\"임기 보낸서버 번호 값\\". 주 서버가 바뀔 때마다 임기가 1 오른다\\nimport sys\\nterm, log, refused = 0, {}, 0\\nfor line in open(sys.argv[1]):\\n    t, sender, index, value = line.split()\\n    t, index = int(t), int(index)\\n    # TODO 1: 메시지의 임기 t 가 지금 아는 임기 term 보다 작으면 refused 를 1 올리고 continue 로 넘어간다\\n    term = t\\n    log[index] = (value, sender)\\nfor i in sorted(log):\\n    print(f''{i}번 {log[i][0]} ({log[i][1]})'')\\nprint(f''지금 임기 {term}, 거절 {refused}건'')\\nSKELETON\\nchmod +x /srv/lab/follow.py"]', '["sh", "-c", "( python3 -I -B -  <<''PY''\\nimport random, subprocess, sys, tempfile\\nr = random.Random(); d = tempfile.mkdtemp()\\nopen(d + ''/ref.py'', ''w'').write(''# 사용: python3 /srv/lab/follow.py 받은메시지      줄마다 \\"임기 보낸서버 번호 값\\". 주 서버가 바뀔 때마다 임기가 1 오른다\\\\nimport sys\\\\nterm, log, refused = 0, {}, 0\\\\nfor line in open(sys.argv[1]):\\\\n    t, sender, index, value = line.split()\\\\n    t, index = int(t), int(index)\\\\n    if t < term:\\\\n        refused += 1\\\\n        continue\\\\n    term = t\\\\n    log[index] = (value, sender)\\\\nfor i in sorted(log):\\\\n    print(f\\\\''{i}번 {log[i][0]} ({log[i][1]})\\\\'')\\\\nprint(f\\\\''지금 임기 {term}, 거절 {refused}건\\\\'')'')\\ndef f(name, rows):\\n    open(d + ''/'' + name, ''w'').write(''''.join(rows)); return d + ''/'' + name\\ndef run(s, a):\\n    x = subprocess.run([sys.executable, s, *a], capture_output=True, text=True, timeout=8)\\n    return x.stdout.split() if x.returncode == 0 else None\\n\\nA = []\\nfor _ in range(6):\\n    t, rows = 1, []\\n    for i in range(40):\\n        if r.random() < 0.15: t += 1\\n        rows.append(f''{max(1, t - r.choice((0, 0, 0, 1, 2)))} s{r.randint(1, 3)} {r.randint(1, 15)} v{r.randint(1, 99)}\\\\n'')\\n    A.append([f(f''m{_}'', rows)])\\nfor a in A:\\n    want, got = run(d + ''/ref.py'', a), run(''/srv/lab/follow.py'', a)\\n    if not got or want != got: sys.exit(1)\\nPY\\n )"]', 'terminal', NULL, NULL, NULL, NULL, NULL, '[{"label": "다른 메시지에서도 옛 임기의 말만 거절한다", "cmd": ["sh", "-c", "python3 -I -B -  <<''PY''\\nimport random, subprocess, sys, tempfile\\nr = random.Random(); d = tempfile.mkdtemp()\\nopen(d + ''/ref.py'', ''w'').write(''# 사용: python3 /srv/lab/follow.py 받은메시지      줄마다 \\"임기 보낸서버 번호 값\\". 주 서버가 바뀔 때마다 임기가 1 오른다\\\\nimport sys\\\\nterm, log, refused = 0, {}, 0\\\\nfor line in open(sys.argv[1]):\\\\n    t, sender, index, value = line.split()\\\\n    t, index = int(t), int(index)\\\\n    if t < term:\\\\n        refused += 1\\\\n        continue\\\\n    term = t\\\\n    log[index] = (value, sender)\\\\nfor i in sorted(log):\\\\n    print(f\\\\''{i}번 {log[i][0]} ({log[i][1]})\\\\'')\\\\nprint(f\\\\''지금 임기 {term}, 거절 {refused}건\\\\'')'')\\ndef f(name, rows):\\n    open(d + ''/'' + name, ''w'').write(''''.join(rows)); return d + ''/'' + name\\ndef run(s, a):\\n    x = subprocess.run([sys.executable, s, *a], capture_output=True, text=True, timeout=8)\\n    return x.stdout.split() if x.returncode == 0 else None\\n\\nA = []\\nfor _ in range(6):\\n    t, rows = 1, []\\n    for i in range(40):\\n        if r.random() < 0.15: t += 1\\n        rows.append(f''{max(1, t - r.choice((0, 0, 0, 1, 2)))} s{r.randint(1, 3)} {r.randint(1, 15)} v{r.randint(1, 99)}\\\\n'')\\n    A.append([f(f''m{_}'', rows)])\\nfor a in A:\\n    want, got = run(d + ''/ref.py'', a), run(''/srv/lab/follow.py'', a)\\n    if not got or want != got: sys.exit(1)\\nPY\\n"]}]', '[{"title": "The Raft Consensus Algorithm", "url": "https://raft.github.io/"}, {"title": "CRDT.tech", "url": "https://crdt.tech/"}]'
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1972 AND order_index = 3);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1972, 4, '두 대만 남은 쪽의 주 서버', '서버 다섯 대가 2대와 3대로 갈라졌고, 주 서버는 **2대 쪽**에 있습니다. 2대 쪽의 앱이 주 서버에 쓰기를 보냈습니다. 올바르게 만든 시스템이라면 어떤 일이 벌어질까요?', '2대는 과반인가요? 3대 쪽에서는 그동안 무엇을 할 수 있나요?', NULL, NULL, '[]', 'choice', '["2대 쪽의 쓰기는 확정되지 못하고 기다리다 실패한다. 3대 쪽은 새 주 서버를 뽑아 계속 일한다", "주 서버가 살아 있으니 쓰기는 평소처럼 성공하고, 다시 이어지면 두 쪽의 쓰기를 시각 순서로 합쳐 하나로 만든다", "다섯 대가 모두 이어질 때까지 양쪽이 모두 멈춘다", "2대 쪽은 확정하고 3대 쪽은 멈춘다. 주 서버가 있는 쪽이 옳다"]', 0, '2대는 과반(3대)에 모자라 아무것도 확정하지 못합니다. 그래서 두 쪽이 서로 다른 값을 확정하는 일이 **생길 수 없습니다**. 3대 쪽은 임기를 올려 새 주 서버를 뽑고 일을 이어 갑니다. 다시 이어지면 2대 쪽의 확정되지 않은 기록은 버려지고 새 기록을 받습니다.

- 시각으로 합치는 방식은 같은 좌석을 두 번 파는 일을 막지 못합니다.
- 모두 멈출 필요는 없습니다. 서버를 다섯 대 두는 까닭이 이것입니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1972 AND order_index = 4);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1972, 5, '과반의 셈', '과반이 확정하는 시스템에서 서버 수를 정합니다.', '과반은 서버 수를 2로 나눈 몫에 1을 더한 값입니다. 죽어도 되는 수는 전체에서 과반을 뺀 값입니다.', NULL, NULL, '[]', 'fill', '["4대", "3대", "5대", "서버를 늘린다고 쓰기가 빨라지지는 않는다", "서버를 늘리는 만큼 쓰기가 빨라진다"]', NULL, '7 ÷ 2 = 3 에 1을 더해 **4대**, 7 − 4 = **3대**입니다. 과반으로 확정하는 저장소는 서버를 늘리면 튼튼해질 뿐 **더 많은 쓰기를 받지는 못합니다**. 모든 쓰기가 주 서버 하나를 지나고, 나머지는 같은 것을 받아 적습니다. 많은 쓰기를 받으려면 데이터를 나눠 저마다 다른 과반 묶음에 맡깁니다.', '[0, 1, 3]', '7대면 과반은 {0}, {1}까지 죽어도 된다. 그러나 쓰기마다 더 많은 서버의 답을 기다리므로 {2}', NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1972 AND order_index = 5);

ALTER TABLE quest ADD COLUMN IF NOT EXISTS code_editor JSON NULL;
UPDATE quest SET code_editor = '{"kind": "file", "files": ["/srv/lab/merge.py"], "runs": ["cd /srv/lab; python3 merge.py seoul.txt tokyo.txt", "cd /srv/lab; python3 merge.py seoul.txt tokyo.txt tokyo.txt"]}' WHERE quest_set_id = 1972 AND order_index = 1;
UPDATE quest SET code_editor = '{"kind": "file", "files": ["/srv/lab/commit.py"], "runs": ["python3 /srv/lab/commit.py 9 7 9 4 6", "python3 /srv/lab/commit.py 9 9 9 4 6"]}' WHERE quest_set_id = 1972 AND order_index = 2;
UPDATE quest SET code_editor = '{"kind": "file", "files": ["/srv/lab/follow.py"], "runs": ["python3 /srv/lab/follow.py /srv/lab/msg.txt"]}' WHERE quest_set_id = 1972 AND order_index = 3;
