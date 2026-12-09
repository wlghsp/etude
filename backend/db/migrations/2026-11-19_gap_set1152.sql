-- 세트 1152. 여러 번 실행해도 안전하다 (NOT EXISTS 가드). 원본: scripts/content-gen 의 세트 정의(502~504 는 gen_pilot_sets.py, 그 밖은 new_sets/set1152.py). 새 설치는 02_content_snapshot.sql. docs/specs/spec_pilot_gap_sets.md
INSERT INTO quest_set (id, title, description, sandbox_type, category)
SELECT 1152, '해시와 집합: 두 목록 대조하기, 세기, 같은 것끼리 묶기', '딕셔너리와 집합이 "있나 없나"를 왜 바로 답하는지, 차집합·교집합·대칭차로 두 목록을 대조하는 법, 무엇이 키가 될 수 있는지, Counter·defaultdict 로 세고 묶는 법을 익힙니다. 터미널에서는 서버 목록 두 벌을 대조하고, 로그인 기록에서 IP 를 여러 개 쓴 사용자를 찾습니다.', 'linux', '알고리즘'
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest_set WHERE id = 1152);
UPDATE quest_set SET display_order = 30, unit_id = (SELECT id FROM unit WHERE id = 131), icon = '🧮' WHERE id = 1152;
ALTER TABLE quest_set ADD COLUMN IF NOT EXISTS use_case VARCHAR(255) NULL;
UPDATE quest_set SET use_case = '배포 전후 서버 목록, 두 시스템의 계정 목록처럼 큰 목록 두 개를 맞춰 볼 때 빠짐없이 빠르게 차이를 뽑을 수 있어요.' WHERE id = 1152;

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1152, 1, '없어진 서버 고르기', '`before` 는 어제 자산 목록의 서버 이름 집합, `after` 는 오늘 목록의 집합입니다. **어제는 있었는데 오늘 없어진** 서버를 구하는 식은 무엇일까요?', '"before 에 있고 after 에 없는 것"을 나타내는 연산을 고르세요.', NULL, NULL, '[]', 'choice', '["`after - before`", "`before & after`", "`before ^ after`", "`before - after`"]', 3, '`before - after` 는 차집합으로 before 에만 있는 것입니다. `after - before` 는 새로 생긴 서버, `&` 는 둘 다에 있는 서버, `^` 는 어느 한쪽에만 있는 서버(없어진 것 + 생긴 것)입니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1152 AND order_index = 1);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1152, 2, '왜 집합의 in 은 빠를까', '서버 이름 100만 개가 든 집합에서 `"web-0042" in hosts` 가 리스트보다 훨씬 빠른 이유로 가장 알맞은 것은 무엇일까요?', '집합은 값을 어디에 넣을지 값 자체로 정합니다.', NULL, NULL, '[]', 'choice', '["값을 정렬해 두고 이진 탐색으로 찾는다", "넣은 순서대로 앞에서부터 하나씩 본다", "해시로 저장 위치를 계산해 그 자리만 본다", "자주 찾는 값을 앞쪽으로 옮겨 두고 본다"]', 2, '집합·딕셔너리는 해시 테이블이라 `hash(값)` 으로 자리를 계산해 거의 한 번에 찾습니다(평균 O(1)). 정렬과 이진 탐색은 O(log n) 인 다른 방법이고, 앞에서부터 보는 것은 리스트의 O(n) 방식입니다. 대신 집합은 순서를 지키지 않으니 출력할 때는 정렬합니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1152 AND order_index = 2);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1152, 3, '딕셔너리 키가 될 수 없는 것', '(서버, 포트) 별로 연결 수를 세려고 `count[...] += 1` 을 씁니다. 키로 쓰면 **TypeError: unhashable type** 이 나는 것은 무엇일까요?', '안의 값이 나중에 바뀔 수 있는 자료형은 해시 값을 정할 수 없습니다.', NULL, NULL, '[]', 'choice', '["`(''web-01'', 443)` (tuple)", "`[''web-01'', 443]` (list)", "`''web-01:443''` (str)", "`frozenset({''web-01'', 443})` (frozenset)"]', 1, 'list 는 바뀔 수 있어 해시할 수 없으니 키가 못 됩니다. tuple·str·frozenset 은 바뀌지 않아 키가 됩니다. 여러 값을 묶은 키는 보통 tuple 로 씁니다. 단 frozenset 은 순서를 버리니 (서버, 포트) 처럼 순서가 의미 있는 키에는 tuple 이 맞습니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1152 AND order_index = 3);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1152, 4, '가장 많이 나온 것 N 개', '`Counter` 로 센 IP 중 가장 많이 나온 **5개**를 (IP, 횟수) 목록으로 받는 코드입니다. 빈칸을 고르세요.', '"가장 흔한"을 뜻하는 메서드 이름입니다.', NULL, NULL, '[]', 'fill', '["most_common", "items", "values", "elements"]', NULL, '`most_common(n)` 은 횟수가 큰 것부터 n 개를 (값, 횟수) 로 돌려줍니다. `items()` 는 순서 없는 전체, `values()` 는 횟수만, `elements()` 는 값을 횟수만큼 펼친 것입니다. 횟수가 같을 때의 순서까지 정하려면 `sorted(count.items(), key=lambda t: (-t[1], t[0]))` 처럼 직접 정렬합니다.', '[0]', 'from collections import Counter
count = Counter(ips)
top = count.{0}(5)', NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1152 AND order_index = 4);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1152, 5, '키마다 목록으로 묶기', '배포 기록을 서비스별로 묶으려고 합니다. 처음 보는 서비스에서도 바로 `append` 할 수 있게 빈칸을 고르세요.', '키가 없으면 빈 목록을 만들어 주는 기본값 공장을 넘깁니다.', NULL, NULL, '[]', 'fill', '["list", "int", "set", "dict"]', NULL, '`defaultdict(list)` 는 없는 키를 처음 쓸 때 빈 리스트를 만들어 줍니다. `int` 는 0 으로 시작하는 세기, `set` 은 중복 없는 묶기, `dict` 는 한 단계 더 들어간 딕셔너리에 씁니다. 여기서는 배포 순서를 남겨야 하니 list 입니다.', '[0]', 'from collections import defaultdict
by_service = defaultdict({0})
for svc, version in deploys:
    by_service[svc].append(version)', NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1152 AND order_index = 5);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1152, 6, '출력 순서가 매번 다르다', '두 목록의 차이를 `for h in set(a) - set(b): print(h)` 로 찍어 매일 보고서로 남깁니다. 어제와 오늘 보고서를 `diff` 로 비교하니 내용이 같은데도 줄 순서가 달라 차이가 많이 나옵니다. 가장 알맞은 고침은 무엇일까요?', '집합은 순서를 약속하지 않습니다.', NULL, NULL, '[]', 'choice', '["리스트로 바꿔 `in` 으로 하나씩 비교한다", "파이썬을 끄지 않고 계속 켜 둔 채 돌린다", "`sorted(set(a) - set(b))` 로 찍는다", "`set(b) - set(a)` 로 순서를 바꿔 뺀다"]', 2, '집합의 반복 순서는 해시와 넣은 순서에 따라 달라질 수 있어 보고서에는 정렬해 찍습니다. 리스트 `in` 은 순서는 지키지만 O(n²) 으로 느려지고, 프로세스를 계속 돌리는 것은 해결이 아니며, `b - a` 는 다른 질문(새로 생긴 것)의 답입니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1152 AND order_index = 6);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1152, 7, '두 시스템의 계정 대조 순서', 'LDAP 계정 목록과 서비스 DB 의 계정 목록(각 수십만 개)을 대조해, 퇴사자 계정이 서비스에 남아 있는지 찾으려고 합니다. 알맞은 순서로 카드를 놓으세요.', '비교하기 전에 두 쪽 값의 모양을 같게 만들어야 합니다.', NULL, NULL, '[]', 'order', '["서비스 쪽 집합에서 LDAP 쪽 집합을 뺀다", "두 목록을 각각 읽어 온다", "결과를 정렬해 보고서로 남긴다", "아이디를 같은 모양(소문자, 앞뒤 공백 제거)으로 맞춰 집합에 넣는다"]', NULL, '읽고 → 정규화해 집합으로 만들고 → `서비스 - LDAP` 차집합으로 서비스에만 남은 계정을 뽑고 → 정렬해 남깁니다. 정규화를 빼먹으면 `Kim` 과 `kim ` 이 다른 계정으로 보여 엉뚱한 결과가 나옵니다.', '[1, 3, 0, 2]', NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1152 AND order_index = 7);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1152, 8, '같은 파일 찾기', '백업 폴더의 파일 50만 개 중 **내용이 똑같은** 파일끼리 묶으려고 합니다. 가장 알맞은 방법은 무엇일까요?', '모든 쌍을 비교하지 않고 한 번 훑기로 끝내는 방법을 고르세요.', NULL, NULL, '[]', 'choice', '["내용의 sha256 을 키로 경로를 모은다", "모든 파일 쌍을 cmp 로 하나씩 비교한다", "파일 이름이 같은 것끼리 한데 묶는다", "수정 시각이 같은 것끼리 한데 묶는다"]', 0, '내용의 해시를 키로 모으면 파일마다 한 번 읽어 O(n) 으로 묶입니다. 모든 쌍 비교는 약 1,250억 쌍이라 끝나지 않습니다. 이름·수정 시각은 내용과 상관없어 다른 파일이 섞이거나 같은 파일을 놓칩니다. 먼저 크기로 나누고 크기가 같은 것만 해시하면 읽는 양도 줄어듭니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1152 AND order_index = 8);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1152, 9, '서버 목록 두 벌 대조하기', '`/root/algo/inv/before.txt`(배포 전)와 `after.txt`(배포 후)에 서버 이름이 한 줄에 하나씩, 순서 없이 들어 있습니다(각 1,000줄 넘음).

- 배포 후에 **새로 생긴** 서버를 이름순으로 `/tmp/added.txt` 에
- 배포 후에 **없어진** 서버를 이름순으로 `/tmp/removed.txt` 에

한 줄에 하나씩 적으세요.', 'python3 로 두 파일을 집합으로 읽어 `after - before`, `before - after` 를 정렬해 쓰면 됩니다. `set(open(파일).read().split())` 처럼 읽으면 줄바꿈과 빈 줄이 정리됩니다. 셸로는 두 파일을 정렬한 뒤 `comm -13`, `comm -23` 도 같은 일을 합니다.', 'python3 - <<''EOF''
before = set(open(''/root/algo/inv/before.txt'').read().split())
after = set(open(''/root/algo/inv/after.txt'').read().split())
open(''/tmp/added.txt'', ''w'').write(''''.join(h + ''\\n'' for h in sorted(after - before)))
open(''/tmp/removed.txt'', ''w'').write(''''.join(h + ''\\n'' for h in sorted(before - after)))
EOF
wc -l /tmp/added.txt /tmp/removed.txt

# 셸이라면: comm -13 <(sort before.txt) <(sort after.txt) 가 생긴 것, comm -23 이 없어진 것 (comm 은 정렬된 입력이 필요하다)
# 집합 차는 정렬 없이 O(n), 정렬은 결과를 사람이 보기 좋게 하려고 마지막에 한 번', '["sh", "-c", "rm -rf /root/algo/inv /tmp/added.txt /tmp/removed.txt /var/tmp/.lab_added /var/tmp/.lab_removed && mkdir -p /root/algo && echo aW1wb3J0IHJhbmRvbSwgb3MKciA9IHJhbmRvbS5SYW5kb20oKQpvcy5tYWtlZGlycygnL3Jvb3QvYWxnby9pbnYnLCBleGlzdF9vaz1UcnVlKQpwb29sID0gW2Yne3B9LXtpOjAzZH0nIGZvciBwIGluICgnd2ViJywgJ2FwaScsICdkYicsICdjYWNoZScsICdiYXRjaCcpIGZvciBpIGluIHJhbmdlKDEsIDQwMCldCmJlZm9yZSA9IHIuc2FtcGxlKHBvb2wsIDEyMDApCmtlZXAgPSByLnNhbXBsZShiZWZvcmUsIDEyMDAgLSByLnJhbmRpbnQoMTUsIDQwKSkKYWRkZWQgPSByLnNhbXBsZShbaCBmb3IgaCBpbiBwb29sIGlmIGggbm90IGluIHNldChiZWZvcmUpXSwgci5yYW5kaW50KDEwLCAzMCkpCmFmdGVyID0ga2VlcCArIGFkZGVkCnIuc2h1ZmZsZShhZnRlcikKb3BlbignL3Jvb3QvYWxnby9pbnYvYmVmb3JlLnR4dCcsICd3Jykud3JpdGUoJ1xuJy5qb2luKGJlZm9yZSkgKyAnXG4nKQpvcGVuKCcvcm9vdC9hbGdvL2ludi9hZnRlci50eHQnLCAndycpLndyaXRlKCdcbicuam9pbihhZnRlcikgKyAnXG4nKQpvcGVuKCcvdmFyL3RtcC8ubGFiX2FkZGVkJywgJ3cnKS53cml0ZSgnXG4nLmpvaW4oc29ydGVkKHNldChhZnRlcikgLSBzZXQoYmVmb3JlKSkpICsgJ1xuJykKb3BlbignL3Zhci90bXAvLmxhYl9yZW1vdmVkJywgJ3cnKS53cml0ZSgnXG4nLmpvaW4oc29ydGVkKHNldChiZWZvcmUpIC0gc2V0KGFmdGVyKSkpICsgJ1xuJykK | base64 -d > /var/tmp/.lab_gen.py && python3 /var/tmp/.lab_gen.py; rc=$?; rm -f /var/tmp/.lab_gen.py; exit $rc"]', '["sh", "-c", "( [ -s /var/tmp/.lab_added ] && [ \\"$(sed \\"s/[ \\\\t]*$//\\" /tmp/added.txt 2>/dev/null | grep .)\\" = \\"$(grep . /var/tmp/.lab_added)\\" ] ) && ( [ -s /var/tmp/.lab_removed ] && [ \\"$(sed \\"s/[ \\\\t]*$//\\" /tmp/removed.txt 2>/dev/null | grep .)\\" = \\"$(grep . /var/tmp/.lab_removed)\\" ] )"]', 'terminal', NULL, NULL, NULL, NULL, NULL, '[{"label": "새로 생긴 서버가 빠짐없이 이름순으로 있다", "cmd": ["sh", "-c", "[ -s /var/tmp/.lab_added ] && [ \\"$(sed \\"s/[ \\\\t]*$//\\" /tmp/added.txt 2>/dev/null | grep .)\\" = \\"$(grep . /var/tmp/.lab_added)\\" ]"]}, {"label": "없어진 서버가 빠짐없이 이름순으로 있다", "cmd": ["sh", "-c", "[ -s /var/tmp/.lab_removed ] && [ \\"$(sed \\"s/[ \\\\t]*$//\\" /tmp/removed.txt 2>/dev/null | grep .)\\" = \\"$(grep . /var/tmp/.lab_removed)\\" ]"]}]', '[{"title": "Python 문서: set, frozenset", "url": "https://docs.python.org/3/library/stdtypes.html#set-types-set-frozenset"}, {"title": "Python 문서: collections", "url": "https://docs.python.org/3/library/collections.html"}]'
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1152 AND order_index = 9);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1152, 10, 'IP 를 여러 개 쓴 사용자 찾기', '`/root/algo/auth.log` 는 하루 동안의 로그인 기록입니다. 줄 모양은 `2026-12-08T10:05:31 login ok user=user123 ip=10.3.4.5` 입니다.

서로 다른 IP 를 **3개 이상** 쓴 사용자를 `사용자 IP개수` 로, IP 개수가 많은 것부터(같으면 사용자 이름순) `/tmp/multi_ip.txt` 에 적으세요. 예: `user123 5`', '사용자마다 IP 의 **집합**을 모으면 같은 IP 로 여러 번 로그인해도 한 번만 셉니다: `ips.setdefault(user, set()).add(ip)` 또는 `defaultdict(set)`. 다 모은 뒤 `len(집합) >= 3` 인 것만 `key=lambda t: (-t[1], t[0])` 로 정렬하세요.', 'python3 - <<''EOF'' > /tmp/multi_ip.txt
from collections import defaultdict
ips = defaultdict(set)
for line in open(''/root/algo/auth.log''):
    if ''user='' not in line:
        continue
    user = line.split(''user='')[1].split()[0]
    ip = line.split(''ip='')[1].strip()
    ips[user].add(ip)
rows = [(u, len(s)) for u, s in ips.items() if len(s) >= 3]
for u, k in sorted(rows, key=lambda t: (-t[1], t[0])):
    print(u, k)
EOF
cat /tmp/multi_ip.txt

# 키(사용자) -> 집합(IP) 로 묶으면 중복이 저절로 빠진다. 셸이라면 user·ip 두 칸을 뽑아 sort -u 한 뒤 사용자로 uniq -c
# 계정 탈취 의심이나 공유 계정을 찾을 때 자주 쓰는 집계다', '["sh", "-c", "rm -f /root/algo/auth.log /tmp/multi_ip.txt /var/tmp/.lab_multi && mkdir -p /root/algo && echo aW1wb3J0IHJhbmRvbQpyID0gcmFuZG9tLlJhbmRvbSgpCnVzZXJzID0gW2YndXNlcntpOjAzZH0nIGZvciBpIGluIHIuc2FtcGxlKHJhbmdlKDEsIDk5OSksIDYwKV0KaXBzID0gW2YnMTAue3IucmFuZGludCgwLCA5KX0ue3IucmFuZGludCgwLCAyNTUpfS57ci5yYW5kaW50KDEsIDI1NCl9JyBmb3IgXyBpbiByYW5nZSg0MDApXQpob21lID0ge3U6IHIuc2FtcGxlKGlwcywgMSkgZm9yIHUgaW4gdXNlcnN9CnJvYW0gPSByLnNhbXBsZSh1c2VycywgOSkKZm9yIHUgaW4gcm9hbToKICAgIGhvbWVbdV0gPSByLnNhbXBsZShpcHMsIHIucmFuZGludCgzLCA3KSkKZm9yIHUgaW4gci5zYW1wbGUoW3UgZm9yIHUgaW4gdXNlcnMgaWYgdSBub3QgaW4gcm9hbV0sIDYpOgogICAgaG9tZVt1XSA9IHIuc2FtcGxlKGlwcywgMikKbGluZXMgPSBbXQpmb3IgaSBpbiByYW5nZSgzMDAwKToKICAgIHUgPSByLmNob2ljZSh1c2VycykKICAgIGxpbmVzLmFwcGVuZChmJzIwMjYtMTItMDhUe2kgLy8gMTI1OjAyZH06e2kgJSA2MDowMmR9OntyLnJhbmRpbnQoMTAsIDU5KX0gbG9naW4gb2sgdXNlcj17dX0gaXA9e3IuY2hvaWNlKGhvbWVbdV0pfScpCmZvciB1IGluIHJvYW06CiAgICBmb3IgaXAgaW4gaG9tZVt1XToKICAgICAgICBsaW5lcy5hcHBlbmQoZicyMDI2LTEyLTA4VDIzOntyLnJhbmRpbnQoMTAsIDU5KX06e3IucmFuZGludCgxMCwgNTkpfSBsb2dpbiBvayB1c2VyPXt1fSBpcD17aXB9JykKci5zaHVmZmxlKGxpbmVzKQpvcGVuKCcvcm9vdC9hbGdvL2F1dGgubG9nJywgJ3cnKS53cml0ZSgnXG4nLmpvaW4obGluZXMpICsgJ1xuJykKY250ID0ge30KZm9yIGwgaW4gbGluZXM6CiAgICB1ID0gbC5zcGxpdCgndXNlcj0nKVsxXS5zcGxpdCgpWzBdOyBpcCA9IGwuc3BsaXQoJ2lwPScpWzFdCiAgICBjbnQuc2V0ZGVmYXVsdCh1LCBzZXQoKSkuYWRkKGlwKQpyb3dzID0gc29ydGVkKCgodSwgbGVuKHMpKSBmb3IgdSwgcyBpbiBjbnQuaXRlbXMoKSBpZiBsZW4ocykgPj0gMyksIGtleT1sYW1iZGEgdDogKC10WzFdLCB0WzBdKSkKb3BlbignL3Zhci90bXAvLmxhYl9tdWx0aScsICd3Jykud3JpdGUoJycuam9pbihmJ3t1fSB7a31cbicgZm9yIHUsIGsgaW4gcm93cykpCg== | base64 -d > /var/tmp/.lab_gen.py && python3 /var/tmp/.lab_gen.py; rc=$?; rm -f /var/tmp/.lab_gen.py; exit $rc"]', '["sh", "-c", "( [ -s /var/tmp/.lab_multi ] && [ \\"$(sed \\"s/[ \\\\t]*$//\\" /tmp/multi_ip.txt 2>/dev/null | grep .)\\" = \\"$(grep . /var/tmp/.lab_multi)\\" ] )"]', 'terminal', NULL, NULL, NULL, NULL, NULL, '[{"label": "IP 3개 이상 쓴 사용자와 개수가 순서대로 맞다", "cmd": ["sh", "-c", "[ -s /var/tmp/.lab_multi ] && [ \\"$(sed \\"s/[ \\\\t]*$//\\" /tmp/multi_ip.txt 2>/dev/null | grep .)\\" = \\"$(grep . /var/tmp/.lab_multi)\\" ]"]}]', '[{"title": "Python 문서: set, frozenset", "url": "https://docs.python.org/3/library/stdtypes.html#set-types-set-frozenset"}, {"title": "Python 문서: collections", "url": "https://docs.python.org/3/library/collections.html"}]'
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1152 AND order_index = 10);
