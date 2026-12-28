-- 세트 1979. 여러 번 실행해도 안전하다 (NOT EXISTS 가드). 원본: scripts/content-gen 의 세트 정의(502~504 는 gen_pilot_sets.py, 그 밖은 new_sets/set1979.py). 새 설치는 02_content_snapshot.sql. docs/specs/spec_pilot_gap_sets.md
INSERT INTO quest_set (id, title, description, sandbox_type, category)
SELECT 1979, '두 지역 실습: 사용자마다 집 지역 정하기, 넘긴 뒤 사라진 주문 찾기, 되돌아올 때 맞추기', '두 지역에서 서비스할 때 가장 무서운 것은 멈추는 것이 아니라 **두 곳의 데이터가 갈라지는 것**입니다. 갈라지지 않게 길을 정하고, 넘어간 날 무엇을 잃었는지 찾고, 돌아올 때 맞춰 봅니다.', 'linux', '시스템 설계'
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest_set WHERE id = 1979);
UPDATE quest_set SET display_order = 0, unit_id = (SELECT id FROM unit WHERE id = 253), icon = '🛫' WHERE id = 1979;
ALTER TABLE quest_set ADD COLUMN IF NOT EXISTS use_case VARCHAR(255) NULL;
UPDATE quest_set SET use_case = '지역을 넘긴 날 "몇 건을 잃었나요?" 라는 질문에 목록으로 답하고, 되돌아올 때 덮어쓰지 않을 수 있어요.' WHERE id = 1979;

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1979, 1, '사용자마다 집을 정한다', '서울과 부산에서 함께 서비스합니다. 같은 사용자의 데이터를 두 지역이 함께 고치면 갈라지므로, 사용자마다 **집 지역**을 하나 정해 쓰기는 늘 그곳으로 보냅니다. 집이 멈췄을 때만 다른 지역이 맡습니다.

지금 `/srv/lab/route.py` 는 모두를 서울로 보내고, 서울이 멈춰도 그대로 보냅니다. 두 곳을 고친 뒤 `ok.txt`(둘 다 정상)와 `down.txt`(서울 멈춤)로 돌려 견줘 보세요. 부산이 집인 사용자는 달라졌나요?

`/srv/lab/route.py` 에 뼈대가 있습니다. `TODO` 라고 적힌 두 곳만 채우면 됩니다.', '`REGIONS` 에서 `home` 이 아닌 것이 다른 지역입니다.', '# 한 사용자의 쓰기가 늘 한 지역으로 가면, 두 지역이 같은 데이터를 함께 고치는 일이 없다
```edit /srv/lab/route.py
 for user in sys.argv[2:]:
-    # TODO 1: 사용자 이름을 zlib.crc32(바이트) 로 숫자로 바꾸고 2로 나눈 나머지로 REGIONS 에서 home 을 고른다. 바이트는 user.encode() 다
-    home = ''seoul''
+    home = REGIONS[zlib.crc32(user.encode()) % 2]
```

# 집이 멈췄을 때만 다른 지역이 맡는다. 살아 있는 집의 사용자는 그대로 둔다
```edit /srv/lab/route.py
     home = REGIONS[zlib.crc32(user.encode()) % 2]
-    # TODO 2: home 지역이 down 이면(up[home] == ''down'') 다른 지역 하나를 target 으로 고른다
-    target = home
+    target = home if up[home] == ''up'' else next(r for r in REGIONS if r != home)
     print(user, ''home'', home, ''to'', target)
```

cd /srv/lab; for f in ok.txt down.txt; do echo "[$f]"; python3 route.py $f minji junho seoyeon jihun; done

# 서울이 집인 사용자만 부산으로 옮겨 가고, 부산이 집인 사용자는 그대로다. 장애의 영향이 절반에 그친다.
# 사용자 번호로 셈해 정하면 물어볼 곳이 필요 없지만 집을 옮기기 어렵다. 실제로는 "사용자 → 집" 표를 두고 가까운 곳으로 정하는 일이 많다', '["sh", "-c", "rm -rf /srv/lab ; mkdir -p /srv/lab; mkdir -p /srv/lab; echo H4sIAAAAAAAC/ytOzS/NUSgt4EoqLU7MAzEAjq6ckhIAAAA= | base64 -d | gzip -d > /srv/lab/ok.txt; mkdir -p /srv/lab; echo H4sIAAAAAAAC/ytOzS/NUUjJL8/jSiotTsxTKC3gAgDkgv3HFAAAAA== | base64 -d | gzip -d > /srv/lab/down.txt\\nmkdir -p /srv/lab; cat > /srv/lab/route.py <<''SKELETON''\\n# 사용: python3 /srv/lab/route.py 상태파일 사용자...      상태파일은 \\"지역 up|down\\" 두 줄\\nimport sys, zlib\\nup = dict(line.split() for line in open(sys.argv[1]))\\nREGIONS = [''busan'', ''seoul'']\\nfor user in sys.argv[2:]:\\n    # TODO 1: 사용자 이름을 zlib.crc32(바이트) 로 숫자로 바꾸고 2로 나눈 나머지로 REGIONS 에서 home 을 고른다. 바이트는 user.encode() 다\\n    home = ''seoul''\\n    # TODO 2: home 지역이 down 이면(up[home] == ''down'') 다른 지역 하나를 target 으로 고른다\\n    target = home\\n    print(user, ''home'', home, ''to'', target)\\nSKELETON\\nchmod +x /srv/lab/route.py"]', '["sh", "-c", "( python3 -I -B -  <<''PY''\\nimport random, subprocess, sys, tempfile\\nr = random.Random(); d = tempfile.mkdtemp()\\nopen(d + ''/ref.py'', ''w'').write(''# 사용: python3 /srv/lab/route.py 상태파일 사용자...      상태파일은 \\"지역 up|down\\" 두 줄\\\\nimport sys, zlib\\\\nup = dict(line.split() for line in open(sys.argv[1]))\\\\nREGIONS = [\\\\''busan\\\\'', \\\\''seoul\\\\'']\\\\nfor user in sys.argv[2:]:\\\\n    home = REGIONS[zlib.crc32(user.encode()) % 2]\\\\n    target = home if up[home] == \\\\''up\\\\'' else next(r for r in REGIONS if r != home)\\\\n    print(user, \\\\''home\\\\'', home, \\\\''to\\\\'', target)'')\\ndef f(name, rows):\\n    open(d + ''/'' + name, ''w'').write(''''.join(rows)); return d + ''/'' + name\\ndef run(s, a):\\n    x = subprocess.run([sys.executable, s, *a], capture_output=True, text=True, timeout=8)\\n    return x.stdout.split() if x.returncode == 0 else None\\n\\nU = [f''x{r.randint(1, 99999)}'' for _ in range(40)]\\nA = [[f(f''{a}{b_}'', [f''seoul {a}\\\\n'', f''busan {b_}\\\\n'']), *U] for a, b_ in ((''up'', ''up''), (''down'', ''up''), (''up'', ''down''))]\\nfor a in A:\\n    want, got = run(d + ''/ref.py'', a), run(''/srv/lab/route.py'', a)\\n    if not got or want != got: sys.exit(1)\\nPY\\n )"]', 'terminal', NULL, NULL, NULL, NULL, NULL, '[{"label": "어느 지역이 멈춰도 집이 멈춘 사용자만 옮겨 간다", "cmd": ["sh", "-c", "python3 -I -B -  <<''PY''\\nimport random, subprocess, sys, tempfile\\nr = random.Random(); d = tempfile.mkdtemp()\\nopen(d + ''/ref.py'', ''w'').write(''# 사용: python3 /srv/lab/route.py 상태파일 사용자...      상태파일은 \\"지역 up|down\\" 두 줄\\\\nimport sys, zlib\\\\nup = dict(line.split() for line in open(sys.argv[1]))\\\\nREGIONS = [\\\\''busan\\\\'', \\\\''seoul\\\\'']\\\\nfor user in sys.argv[2:]:\\\\n    home = REGIONS[zlib.crc32(user.encode()) % 2]\\\\n    target = home if up[home] == \\\\''up\\\\'' else next(r for r in REGIONS if r != home)\\\\n    print(user, \\\\''home\\\\'', home, \\\\''to\\\\'', target)'')\\ndef f(name, rows):\\n    open(d + ''/'' + name, ''w'').write(''''.join(rows)); return d + ''/'' + name\\ndef run(s, a):\\n    x = subprocess.run([sys.executable, s, *a], capture_output=True, text=True, timeout=8)\\n    return x.stdout.split() if x.returncode == 0 else None\\n\\nU = [f''x{r.randint(1, 99999)}'' for _ in range(40)]\\nA = [[f(f''{a}{b_}'', [f''seoul {a}\\\\n'', f''busan {b_}\\\\n'']), *U] for a, b_ in ((''up'', ''up''), (''down'', ''up''), (''up'', ''down''))]\\nfor a in A:\\n    want, got = run(d + ''/ref.py'', a), run(''/srv/lab/route.py'', a)\\n    if not got or want != got: sys.exit(1)\\nPY\\n"]}]', '[{"title": "AWS: Multi-Region fundamentals", "url": "https://docs.aws.amazon.com/prescriptive-guidance/latest/aws-multi-region-fundamentals/introduction.html"}, {"title": "comm 명령 설명서", "url": "https://man7.org/linux/man-pages/man1/comm.1.html"}]'
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1979 AND order_index = 1);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1979, 2, '성공이라고 답했는데 사라진 주문', '서울이 멈춰 부산으로 넘겼습니다. 복제는 비동기라 마지막 몇 초의 주문은 부산에 없습니다. `/srv/lab/acked.txt` 는 서울 밖의 입구 서버에 남은 "**손님에게 주문 성공이라고 답한**" 번호이고, `/srv/lab/busan.txt` 는 넘긴 순간 부산에 있던 주문입니다(`주문 판 상태`).

손님은 성공으로 알지만 부산에 **없는** 주문 번호를 `/tmp/lost.txt` 에 한 줄에 하나씩 적으세요.', '`comm -23 가 나` 는 정렬된 두 파일에서 가 에만 있는 줄을 보여 줍니다. 부산 파일은 첫 칸만 뽑아 씁니다.', 'cd /srv/lab
sort acked.txt > /tmp/a
cut -d'' '' -f1 busan.txt | sort > /tmp/b
comm -23 /tmp/a /tmp/b > /tmp/lost.txt
cat /tmp/lost.txt

# 7건이다. 몇 건인지만이 아니라 "어느 주문인지" 를 알기에 손님에게 연락하거나 다시 넣을 수 있다.
# 이 일이 가능한 것은 답한 번호를 DB 가 아닌 다른 곳(입구 서버의 기록)에도 남겼기 때문이다. 같은 지역에만 남겼다면 함께 사라졌을 것이다', '["sh", "-c", "rm -rf /srv/lab /tmp/lost.txt /tmp/a /tmp/b; mkdir -p /srv/lab; mkdir -p /srv/lab; echo H4sIAAAAAAAC/xXLqQGAMAAEMN9pesdTmKr7O4iJy86cY2cGxYETF24sPHh/YsSIESNGjBgxYsSoUaNGjRo1anSND9+LDM6MAAAA | base64 -d | gzip -d > /srv/lab/acked.txt; mkdir -p /srv/lab; echo H4sIAAAAAAAC/1WUW26cMQhG37uKWQIYg81yqjZKRpGSkbJ/KdO/UvydNxAYDhfzaeY3v3293R+Pl7+/Ps3GU338vl9y3OJHnpf85/3+8fpPTb6qp1XUdQX5cd5U+zbE2Q2h3JHIx9NZ1KB1HlpPmorqOrX4FrnBNgzphlMd5+EgyZjowMgDNgoFjiUmdmb0MYUhfjjix6AaiBPzwv4fJ+lZaH4sFBhbAPoUO01kLswkyQxahWSmBCkAzyVuG4VPwUgDfHJVUlY3g56cTnJVsuQhVzcJkwJThCnHwxKYCmQvwlRiBCUwtZiCMCUwi9uyOKPFT7TipFgyoMVPvTijxc4sWZXFH70NBW4/nJvbsuNk3/KXdyLXLokg32dv1LUb/G3Hs13kgV41P3ILRufBa96TZjdaTkq3erodDDcXeWgEtxDTFPkwuBWfYD3ctnhiIu5GFcfE/eyq+7n57lPb654MgrPmcmD9OrBi6gOGA/sNbiDr8n4GAAA= | base64 -d | gzip -d > /srv/lab/busan.txt"]', '["sh", "-c", "( [ \\"$(tr -d \\" \\\\t\\" < /tmp/lost.txt 2>/dev/null | grep -v \\"^$\\" | sort -u | paste -sd,)\\" = \\"o121,o122,o123,o124,o125,o126,o127\\" ] )"]', 'terminal', NULL, NULL, NULL, NULL, NULL, '[{"label": "사라진 주문을 모두, 그것만 적었다", "cmd": ["sh", "-c", "[ \\"$(tr -d \\" \\\\t\\" < /tmp/lost.txt 2>/dev/null | grep -v \\"^$\\" | sort -u | paste -sd,)\\" = \\"o121,o122,o123,o124,o125,o126,o127\\" ]"]}]', '[{"title": "AWS: Multi-Region fundamentals", "url": "https://docs.aws.amazon.com/prescriptive-guidance/latest/aws-multi-region-fundamentals/introduction.html"}, {"title": "comm 명령 설명서", "url": "https://man7.org/linux/man-pages/man1/comm.1.html"}]'
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1979 AND order_index = 2);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1979, 3, '돌아올 때 덮어쓰지 않기', '하루 뒤 서울이 돌아왔습니다. 그사이 부산에는 새 주문이 쌓였습니다. 서울의 디스크에는 부산에 없는 주문도 있고, 넘어가기 직전에 서울에서 취소했는데 부산에서는 발송한 주문도 있습니다. 판(고친 횟수)은 두 곳이 따로 올렸습니다. 부산의 판이 더 큰 주문은 서울에서 따로 고치지 않은 것이 확인되었습니다.

`/srv/lab/merge.py` 는 부산의 데이터를 바탕으로 합칩니다. 두 가지를 채우세요.

- 서울에만 있는 주문은 살린다
- **판이 같은데 상태가 다른** 주문은 저마다 따로 고친 것이니, 고르지 말고 사람에게 넘긴다

`/srv/lab/merge.py` 에 뼈대가 있습니다. `TODO` 라고 적힌 두 곳만 채우면 됩니다.', '부산의 판이 더 큰 주문은 그대로 둡니다. 판이 같은데 내용이 다르면 서로 다른 것을 고친 것이 분명합니다.', '# 복제되기 전에 지역이 멈춰, 서울에만 남은 주문이다. 부산에서는 손댄 적이 없으니 그대로 살려도 된다
```edit /srv/lab/merge.py
 for order, (ver, state) in sorted(old.items()):
-    # TODO 1: 부산(new)에 아예 없는 주문이면 only_old 에 order 를 넣고 merged[order] 에 (ver, state) 를 넣는다
-    pass
+    if order not in new:
+        only_old.append(order)
+        merged[order] = (ver, state)
```

# 같은 판에서 갈라져 저마다 한 번씩 고쳤다. 어느 쪽이 맞는지 프로그램이 정할 수 없어 사람에게 넘긴다
```edit /srv/lab/merge.py
         merged[order] = (ver, state)
-    # TODO 2: 두 곳에 다 있고 판은 같은데 상태가 다르면(new[order] 와 견준다) clash 에 order 를 넣는다. merged 는 건드리지 않는다
-    pass
+    if order in new and new[order][0] == ver and new[order][1] != state:
+        clash.append(order)
 print(''서울에만 있던 주문:'', *only_old)
```

cd /srv/lab; python3 merge.py seoul.txt busan.txt

# 살릴 주문 7건, 사람이 볼 주문 3건이다. "늦은 시각이 이긴다" 로 했다면 세 건은 말없이 한쪽이 지워졌다.
# 서울의 판이 더 큰 주문은 여기 없지만, 있었다면 마지막에 고친 것이 복제되지 못한 것이니 함께 살펴야 한다.
# 이 견주기는 앞에서 정한 "쓰기는 집 지역으로만" 이 지켜졌기에 3건에 그쳤다. 양쪽에서 마음대로 썼다면 훨씬 많다.
# 판이 다르다고 언제나 안전한 것은 아니다. 갈라진 뒤 한쪽이 두 번, 다른 쪽이 한 번 고쳤으면 판이 달라도 갈라진 것이다. 넘긴 순간의 판을 적어 두면 이것까지 가려낸다', '["sh", "-c", "rm -rf /srv/lab ; mkdir -p /srv/lab; mkdir -p /srv/lab; echo H4sIAAAAAAAC/1VUW2pDUQj87yruEnwc9ZzlhDS0oSUJdP/QmxuIM3+Kr1FH7yK66fb3fX08Lp8fdxHb1cfpesi++Vseh3z+ud6+nmpwVO5WUOtI8naerK7NwFmFUqlSIbXdGVRn62i0GmxKVmsb2/l0O19+X2Vm96aL8JlQSVNWrQON0digKVg0OEtq0gpMPB1bbXKh/K6U341Vpzw+DtivPMGeSQvwogZ9AoDVzQ4BmUkzGMlwtgKSEZAkCfAocJvU+AAYIQQ+mC4B9A1nz8EMCOZLJEQyf4PRBKBJRpNKgQlo0mlGyVzJoB0kgMniEgwmAUwxXYqXVHxJ5V2iYEPFl128pOLJFHCl+KynUINTG+dkukzv6hMOegbVmgkZ4H7mcyCw17mogSXtuhRko2EtPuUFOFY0vsVfZfE4FjyVtdBTpWGoKMiGGVQcTAPkxqCSHEL80P3ZtietRFVYpXei2mRV7c+vOpA3qsFJ6LHp/mY7cHL+1cD4xarBQAxgGEzDYBrwWdUS5Dct/gHthpGu2AYAAA== | base64 -d | gzip -d > /srv/lab/seoul.txt; mkdir -p /srv/lab; echo H4sIAAAAAAAC/11VW24cQQj8zynmCBQ00H0cK17Zq0TxKpFyfo93LXeV/2B4VPFo5s0MB45/r9fb7fL8483MT/X2dL3LcYzj+fL7+v/y92EcR5zGn7+uf14+1NTQOq2k9j3Tl/NUdR1OzjBJBQgQ/HQmNdQ6NmWkmkrVPgsilHm3PgKX0HMTRIeqvgNdyfiQJnhubl5SozeZtDm+tins2xAC3z+4QEZIrhh36o9cqZ4lM4iWImMSibULHkayLs9QJiPUSkxGUpISwqPJbUpzB9FIE/KpG5O0xhnqOWQJUjcmiwJ1g1PJJJEpJVOQwCIyFdKi0nWplBEUkalWCCVTRKZNTK0zan1LHRuiaUCtb7t1Rv1BhnewaVlan/Y0KXFiM526LzM2/qRHPVPAZ1EGekRzarYlFSzbngsku3Rr6XNeRGPlprf0sCzdlEWHZS32hG0aMJDsnAEWZBokbw6w0hBZEJz3dnvKRABTFdw3YG8rPi/tQx68OEBqEjluOC/tDpyaf21iemadGuL0I3LqhlM33JLkIrlJniTvu+owkgmXyncQLv1lHIQLwgXhgnBBuE64TrhOuE64Trj0N3EnXPqVuBMu/Uc8vnDfAfM3lTr0BwAA | base64 -d | gzip -d > /srv/lab/busan.txt\\nmkdir -p /srv/lab; cat > /srv/lab/merge.py <<''SKELETON''\\n# 사용: python3 /srv/lab/merge.py 옛서울 넘긴뒤부산      줄마다 \\"주문 판 상태\\". 넘기기 전에 둘은 같았다가 갈라졌다\\nimport sys\\ndef load(p): return {k: (int(v), s) for k, v, s in map(str.split, open(p))}\\nold, new = load(sys.argv[1]), load(sys.argv[2])\\nonly_old, clash, merged = [], [], dict(new)\\nfor order, (ver, state) in sorted(old.items()):\\n    # TODO 1: 부산(new)에 아예 없는 주문이면 only_old 에 order 를 넣고 merged[order] 에 (ver, state) 를 넣는다\\n    pass\\n    # TODO 2: 두 곳에 다 있고 판은 같은데 상태가 다르면(new[order] 와 견준다) clash 에 order 를 넣는다. merged 는 건드리지 않는다\\n    pass\\nprint(''서울에만 있던 주문:'', *only_old)\\nprint(''사람이 볼 주문:'', *clash)\\nprint(''합친 주문 수:'', len(merged))\\nSKELETON\\nchmod +x /srv/lab/merge.py"]', '["sh", "-c", "( python3 -I -B -  <<''PY''\\nimport random, subprocess, sys, tempfile\\nr = random.Random(); d = tempfile.mkdtemp()\\nopen(d + ''/ref.py'', ''w'').write(''# 사용: python3 /srv/lab/merge.py 옛서울 넘긴뒤부산      줄마다 \\"주문 판 상태\\". 넘기기 전에 둘은 같았다가 갈라졌다\\\\nimport sys\\\\ndef load(p): return {k: (int(v), s) for k, v, s in map(str.split, open(p))}\\\\nold, new = load(sys.argv[1]), load(sys.argv[2])\\\\nonly_old, clash, merged = [], [], dict(new)\\\\nfor order, (ver, state) in sorted(old.items()):\\\\n    if order not in new:\\\\n        only_old.append(order)\\\\n        merged[order] = (ver, state)\\\\n    if order in new and new[order][0] == ver and new[order][1] != state:\\\\n        clash.append(order)\\\\nprint(\\\\''서울에만 있던 주문:\\\\'', *only_old)\\\\nprint(\\\\''사람이 볼 주문:\\\\'', *clash)\\\\nprint(\\\\''합친 주문 수:\\\\'', len(merged))'')\\ndef f(name, rows):\\n    open(d + ''/'' + name, ''w'').write(''''.join(rows)); return d + ''/'' + name\\ndef run(s, a):\\n    x = subprocess.run([sys.executable, s, *a], capture_output=True, text=True, timeout=8)\\n    return x.stdout.split() if x.returncode == 0 else None\\n\\nS = [''paid'', ''shipped'', ''canceled'']; a, b_ = [], []\\nfor i in range(80):\\n    k, v, s = f''q{i:03d}'', r.randint(1, 4), r.choice(S); w = r.random()\\n    if w < 0.8: a.append(f''{k} {v} {s}\\\\n'')\\n    if w > 0.15: b_.append(f''{k} {v + r.choice((0, 0, 1))} {r.choice(S)}\\\\n'')\\nA = [[f(''a'', a), f(''b'', b_)]]\\nfor a in A:\\n    want, got = run(d + ''/ref.py'', a), run(''/srv/lab/merge.py'', a)\\n    if not got or want != got: sys.exit(1)\\nPY\\n )"]', 'terminal', NULL, NULL, NULL, NULL, NULL, '[{"label": "다른 주문들에서도 살릴 것과 사람이 볼 것을 가려낸다", "cmd": ["sh", "-c", "python3 -I -B -  <<''PY''\\nimport random, subprocess, sys, tempfile\\nr = random.Random(); d = tempfile.mkdtemp()\\nopen(d + ''/ref.py'', ''w'').write(''# 사용: python3 /srv/lab/merge.py 옛서울 넘긴뒤부산      줄마다 \\"주문 판 상태\\". 넘기기 전에 둘은 같았다가 갈라졌다\\\\nimport sys\\\\ndef load(p): return {k: (int(v), s) for k, v, s in map(str.split, open(p))}\\\\nold, new = load(sys.argv[1]), load(sys.argv[2])\\\\nonly_old, clash, merged = [], [], dict(new)\\\\nfor order, (ver, state) in sorted(old.items()):\\\\n    if order not in new:\\\\n        only_old.append(order)\\\\n        merged[order] = (ver, state)\\\\n    if order in new and new[order][0] == ver and new[order][1] != state:\\\\n        clash.append(order)\\\\nprint(\\\\''서울에만 있던 주문:\\\\'', *only_old)\\\\nprint(\\\\''사람이 볼 주문:\\\\'', *clash)\\\\nprint(\\\\''합친 주문 수:\\\\'', len(merged))'')\\ndef f(name, rows):\\n    open(d + ''/'' + name, ''w'').write(''''.join(rows)); return d + ''/'' + name\\ndef run(s, a):\\n    x = subprocess.run([sys.executable, s, *a], capture_output=True, text=True, timeout=8)\\n    return x.stdout.split() if x.returncode == 0 else None\\n\\nS = [''paid'', ''shipped'', ''canceled'']; a, b_ = [], []\\nfor i in range(80):\\n    k, v, s = f''q{i:03d}'', r.randint(1, 4), r.choice(S); w = r.random()\\n    if w < 0.8: a.append(f''{k} {v} {s}\\\\n'')\\n    if w > 0.15: b_.append(f''{k} {v + r.choice((0, 0, 1))} {r.choice(S)}\\\\n'')\\nA = [[f(''a'', a), f(''b'', b_)]]\\nfor a in A:\\n    want, got = run(d + ''/ref.py'', a), run(''/srv/lab/merge.py'', a)\\n    if not got or want != got: sys.exit(1)\\nPY\\n"]}]', '[{"title": "AWS: Multi-Region fundamentals", "url": "https://docs.aws.amazon.com/prescriptive-guidance/latest/aws-multi-region-fundamentals/introduction.html"}, {"title": "comm 명령 설명서", "url": "https://man7.org/linux/man-pages/man1/comm.1.html"}]'
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1979 AND order_index = 3);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1979, 4, '부산에서 하루를 보낸 뒤', '서울이 돌아왔습니다. 하루 동안 모든 쓰기를 부산이 받았습니다. 한 동료가 "빨리 서울로 되돌립시다. 원래 주인이잖아요" 라고 합니다. 가장 먼저 해야 할 것은 무엇일까요?', '지금 서울의 데이터는 언제의 것인가요?', NULL, NULL, '[]', 'choice', '["바로 되돌린다. 원래 자리로 돌아가는 것이 가장 안전하고, 하루치 차이는 다음 정기 복제 때 저절로 맞춰진다", "부산의 데이터를 지우고 서울에서 다시 시작한다", "두 지역이 함께 쓰기를 받으며 천천히 맞춘다", "서울에만 있는 주문을 따로 뽑아 두고, 서울을 부산의 복제본으로 만들어 따라오게 한 뒤 한가한 때 넘긴다"]', 3, '서울은 **어제의 데이터**를 가진 서버입니다. 지금의 주인은 부산이니, 서울이 부산을 따라잡게 한 다음에 평소의 계획된 넘기기로 돌아옵니다. 복제본으로 만들면 서울에만 있던 주문이 덮이므로 먼저 뽑아 둡니다. 급할 까닭도 없습니다. 부산이 잘 돌고 있다면 며칠 뒤여도 됩니다.

- 바로 되돌리면 하루치 주문이 사라진 것처럼 보이고, 새 주문이 옛 번호와 부딪힙니다.
- 함께 받으면 갈라진 주문이 3건에서 수천 건이 됩니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1979 AND order_index = 4);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1979, 5, '넘길지 말지 정하는 시간', '서울이 느려졌습니다. 고치는 데 얼마나 걸릴지 모릅니다. 부산으로 넘기면 주문 약 100건을 잃고 12분이 걸립니다. 넘기는 기준을 미리 정해 두려고 합니다. 약속한 RTO 는 30분입니다.', '30분 안에 끝나려면 늦어도 언제 넘기기를 시작해야 하나요?', NULL, NULL, '[]', 'fill', '["18분", "42분", "서울을 고쳐 보고", "아무것도 하지 않고", "까닭을 몰라도 넘긴다", "까닭을 찾을 때까지 기다린다"]', NULL, '넘기면 100건을 잃으니 금세 고쳐질 일에 넘기는 것은 손해이고, 계속 "5분만 더" 를 되풀이하면 약속을 어깁니다. **시계를 보고 정하는 규칙**을 미리 적어 두면, 가장 정신없는 순간에 판단하지 않아도 됩니다.', '[0, 2, 4]', '늦어도 장애가 나고 30 − 12 = {0} 안에는 넘기기를 시작해야 한다. 그 전에는 {1}, 그때까지 안 되면 {2}', NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1979 AND order_index = 5);

ALTER TABLE quest ADD COLUMN IF NOT EXISTS code_editor JSON NULL;
UPDATE quest SET code_editor = '{"kind": "file", "files": ["/srv/lab/route.py"], "runs": ["cd /srv/lab; for f in ok.txt down.txt; do echo \\"[$f]\\"; python3 route.py $f minji junho seoyeon jihun; done"]}' WHERE quest_set_id = 1979 AND order_index = 1;
UPDATE quest SET code_editor = '{"kind": "file", "files": ["/srv/lab/merge.py"], "runs": ["cd /srv/lab; python3 merge.py seoul.txt busan.txt"]}' WHERE quest_set_id = 1979 AND order_index = 3;
