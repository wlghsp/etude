-- 세트 1156. 여러 번 실행해도 안전하다 (NOT EXISTS 가드). 원본: scripts/content-gen 의 세트 정의(502~504 는 gen_pilot_sets.py, 그 밖은 new_sets/set1156.py). 새 설치는 02_content_snapshot.sql. docs/specs/spec_pilot_gap_sets.md
INSERT INTO quest_set (id, title, description, sandbox_type, category)
SELECT 1156, '이진 탐색: 절반씩 줄여 경계 찾기, 처음 깨진 빌드와 시간 구간', '정렬된 데이터에서 "처음으로 조건이 바뀌는 곳"을 절반씩 줄여 찾는 법을 익힙니다. bisect_left·bisect_right 의 차이, 구간의 개수 세기, 경계 실수, 답을 직접 절반씩 줄여 찾는 방법을 다루고, 터미널에서 느린 점검을 절반씩 불러 처음 깨진 빌드를 찾고 정렬된 로그에서 시간 구간의 줄 수를 셉니다.', 'linux', '알고리즘'
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest_set WHERE id = 1156);
UPDATE quest_set SET display_order = 70, unit_id = (SELECT id FROM unit WHERE id = 133), icon = '🔍' WHERE id = 1156;
ALTER TABLE quest_set ADD COLUMN IF NOT EXISTS use_case VARCHAR(255) NULL;
UPDATE quest_set SET use_case = '언제부터 깨졌는지, 몇 시부터 몇 시까지 몇 건인지를 처음부터 다 훑지 않고 몇 번 만에 짚어 낼 수 있어요.' WHERE id = 1156;

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1156, 1, '이진 탐색을 쓸 수 있는 조건', '다음 중 이진 탐색으로 **바로** 찾을 수 없는 것은 무엇일까요?', '이진 탐색은 가운데를 보고 "왼쪽 절반/오른쪽 절반" 중 하나를 버릴 수 있어야 합니다.', NULL, NULL, '[]', 'choice', '["시각순으로 쌓인 로그에서 10시 15분이 처음 나오는 줄", "정렬된 IP 구간표에서 어떤 IP 가 든 구간", "어느 빌드부터 테스트가 깨졌는지(그 뒤로 계속 깨짐)", "도착 순서대로 쌓인 로그에서 응답 시간이 900ms 인 줄"]', 3, '도착 순서 로그는 응답 시간 기준으로 정렬돼 있지 않아 가운데를 봐도 어느 쪽을 버릴지 알 수 없습니다(한 번 훑거나 먼저 정렬해야 합니다). 시각순 로그, 정렬된 구간표, "한 번 깨지면 계속 깨지는" 빌드 기록은 모두 한쪽 방향으로 정렬된 조건이라 절반씩 버릴 수 있습니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1156 AND order_index = 1);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1156, 2, '처음으로 x 이상인 위치', '정렬된 리스트 `times` 에서 **처음으로 x 이상**인 원소의 위치를 구합니다. 빈칸을 고르세요.', 'x 와 같은 값이 있으면 그 값들의 **왼쪽 끝**을 돌려주는 함수입니다.', NULL, NULL, '[]', 'fill', '["bisect_left", "bisect_right", "insort", "index"]', NULL, '`bisect_left` 는 x 를 넣어도 정렬이 유지되는 가장 왼쪽 자리, 곧 처음으로 x 이상인 위치입니다. `bisect_right` 는 같은 값들의 오른쪽 끝(처음으로 x 보다 큰 위치), `insort` 는 정렬을 유지하며 넣기, `list.index` 는 앞에서부터 훑는 O(n) 입니다.', '[0]', 'import bisect
i = bisect.{0}(times, x)', NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1156 AND order_index = 2);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1156, 3, '같은 값이 몇 개인지', '정렬된 리스트 `xs` 에 값 500 이 몇 개 들었는지 O(log n) 으로 세려고 합니다. 알맞은 식은 무엇일까요?', '500 들의 왼쪽 끝과 오른쪽 끝을 각각 구하면 됩니다.', NULL, NULL, '[]', 'choice', '["`bisect_left(xs, 500) - bisect_right(xs, 500)`", "`bisect_right(xs, 500) - bisect_left(xs, 500)`", "`bisect_left(xs, 501) - bisect_left(xs, 499)`", "`xs.count(500)`"]', 1, '오른쪽 끝(처음으로 500 보다 큰 위치)에서 왼쪽 끝(처음으로 500 이상인 위치)을 빼면 500 의 개수입니다. 반대로 빼면 음수, 499·501 로 하면 499 이상 501 미만이라 499 까지 함께 세어 틀리고(정수라면 `bisect_left(xs, 501) - bisect_left(xs, 500)` 이어야 합니다), `count` 는 O(n) 입니다. 구간 [a, b) 의 개수도 `bisect_left(xs, b) - bisect_left(xs, a)` 로 같은 방식입니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1156 AND order_index = 3);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1156, 4, '절반씩이면 몇 번', '마지막으로 괜찮았던 빌드와 지금 사이에 빌드가 **1,000개** 있습니다. 가운데 빌드를 점검해 절반씩 줄여 가며 처음 깨진 빌드를 찾으면 점검을 대략 몇 번 하게 될까요?', '한 번 돌릴 때마다 후보가 절반으로 줄어듭니다.', NULL, NULL, '[]', 'choice', '["약 10번", "약 100번", "약 500번", "약 1,000번"]', 0, '2¹⁰ = 1024 라 절반씩 10번이면 한 커밋이 남습니다. 앞에서부터 하나씩 돌리면 최악 1,000번입니다. 단 "한 번 깨지면 그 뒤로 계속 깨진다"는 조건이 맞아야 합니다. 중간에 고쳐졌다 다시 깨지면 엉뚱한 빌드를 가리킵니다. 커밋 단위로 이 일을 해 주는 것이 `git bisect` 입니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1156 AND order_index = 4);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1156, 5, '끝나지 않는 이진 탐색', '"처음으로 `ok(i)` 가 거짓이 되는 i" 를 찾는 코드가 가끔 끝나지 않습니다. `ok` 는 앞쪽에서 참, 어느 지점부터 거짓입니다. 원인으로 알맞은 것은 무엇일까요?

```python
lo, hi = 0, n
while lo < hi:
    mid = (lo + hi) // 2
    if ok(mid):
        lo = mid
    else:
        hi = mid
```', 'lo 와 hi 가 1 차이일 때 mid 가 무엇이 되는지 따라가 보세요.', NULL, NULL, '[]', 'choice', '["`hi = mid` 를 `hi = mid - 1` 로 써야 한다", "`mid` 를 `(lo + hi + 1) // 2` 로 구해야 한다", "`while lo < hi` 를 `lo <= hi` 로 써야 한다", "참일 때 `lo = mid` 라서 범위가 줄지 않는다"]', 3, 'lo=3, hi=4 면 mid=3 이고, ok(3) 이 참이면 lo=3 그대로라 영원히 돕니다. mid 가 참이면 답은 mid 보다 뒤이므로 `lo = mid + 1` 이 맞습니다. `hi = mid - 1` 은 mid 가 답일 때 답을 버리고, mid 를 올림으로 바꾸면 이번엔 hi 쪽이 줄지 않을 수 있으며, `<=` 는 lo=hi 에서 또 돕니다. 경계를 줄 때 "mid 를 남길지 버릴지"를 먼저 정합니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1156 AND order_index = 5);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1156, 6, '처음 깨진 빌드를 절반씩 찾기', '빌드 lo 는 괜찮고 빌드 hi 는 깨졌다는 것을 압니다(그 사이 어딘가부터 계속 깨짐). 처음 깨진 빌드를 찾는 반복 한 바퀴를 순서대로 놓으세요.', '"괜찮은 쪽 끝"과 "깨진 쪽 끝"이 늘 하나씩 남도록 범위를 줄입니다. 먼저 끝났는지부터 봅니다.', NULL, NULL, '[]', 'order', '["점검 결과에 따라 lo 또는 hi 를 mid 로 옮긴다", "hi - lo 가 1 이면 멈추고 hi 를 답으로 한다", "mid = (lo + hi) // 2 를 정한다", "check_build mid 로 점검한다"]', NULL, '끝났는지(lo 와 hi 가 붙었는지) 보고, 가운데를 정하고, 점검하고, 괜찮으면 lo = mid, 깨졌으면 hi = mid 로 옮깁니다. lo 는 늘 괜찮고 hi 는 늘 깨진 빌드라, 둘이 붙으면 hi 가 처음 깨진 빌드입니다. mid 를 버리지 않고 끝으로 삼기 때문에 lo = mid + 1 같은 경계 실수가 없습니다.', '[1, 2, 3, 0]', NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1156 AND order_index = 6);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1156, 7, '가운데 위치 구하기', '이진 탐색에서 lo 와 hi 사이의 가운데 **정수** 위치를 구합니다. 빈칸을 고르세요.', '나눗셈 결과를 정수로 내림하는 연산자입니다.', NULL, NULL, '[]', 'fill', '["//", "/", "%", "**"]', NULL, '`//` 는 내림 나눗셈이라 정수 위치가 나옵니다. `/` 는 3.5 같은 실수가 나와 리스트 위치로 쓸 수 없고, `%` 는 나머지, `**` 는 거듭제곱입니다. 파이썬 정수는 넘치지 않아 `(lo + hi) // 2` 로 충분합니다(다른 언어에서는 `lo + (hi - lo) / 2` 로 넘침을 피합니다).', '[0]', 'mid = (lo + hi) {0} 2', NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1156 AND order_index = 7);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1156, 8, '답을 절반씩 줄여 찾기', '작업 2만 개를 순서대로 서버 한 대가 처리합니다. 처리량을 초당 c 로 정하면 걸리는 시간을 바로 계산할 수 있고, c 가 클수록 시간은 줄어듭니다. **1시간 안에 끝나는 가장 작은 c** 를 찾는 가장 알맞은 방법은 무엇일까요?', 'c 에 따라 "1시간 안에 끝나나?"의 답이 어느 지점에서 거짓→참으로 한 번만 바뀝니다.', NULL, NULL, '[]', 'choice', '["c 의 범위를 절반씩 줄이며 \\"1시간 안에 끝나나\\"를 확인한다", "c 를 1부터 하나씩 올리며 확인한다", "모든 c 에 대해 시간을 계산해 표로 만든 뒤 고른다", "c 를 무작위로 여러 번 골라 가장 작은 것을 쓴다"]', 0, '조건이 c 에 대해 한 번만 바뀌면(단조) 답 자체를 이진 탐색할 수 있습니다. 범위가 1~100만이면 약 20번 확인으로 끝납니다. 하나씩 올리면 최악 100만 번, 표 만들기도 같고, 무작위는 가장 작은 값을 보장하지 않습니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1156 AND order_index = 8);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1156, 9, '느린 점검을 절반씩 불러 처음 깨진 빌드 찾기', '`/root/algo/builds/check_build N` 은 빌드 N(1~2000)을 점검하는 데 **0.5초** 걸리고, 통과하면 종료 코드 0, 깨졌으면 1 입니다. 빌드 1 은 괜찮고 빌드 2000 은 깨졌으며, 어느 빌드부터 그 뒤로 계속 깨집니다.

**처음으로 깨진 빌드 번호**를 `/tmp/first_bad.txt` 에 적으세요. 하나씩 다 부르면 최악 15분이 넘습니다. `check_build` 는 **20번 이하**로만 부르세요(부른 기록이 남습니다).', 'lo=1(괜찮음), hi=2000(깨짐)에서 시작해 `hi - lo > 1` 인 동안 가운데를 점검하고, 괜찮으면 lo, 깨졌으면 hi 를 가운데로 옮기세요. 끝나면 hi 가 답입니다. 셸이라면 `if /root/algo/builds/check_build $mid; then ...` 처럼 종료 코드로 나누고, 파이썬이라면 `subprocess.run([...]).returncode` 를 봅니다.', 'lo=1; hi=2000
while [ $((hi - lo)) -gt 1 ]; do
  mid=$(( (lo + hi) / 2 ))
  if /root/algo/builds/check_build $mid; then lo=$mid; else hi=$mid; fi
done
echo $hi > /tmp/first_bad.txt
cat /tmp/first_bad.txt

# 2000 개를 11번(2^11 = 2048) 점검으로 찾는다. lo 는 늘 괜찮은 빌드, hi 는 늘 깨진 빌드로 유지하는 것이 경계 실수를 막는 요령
# 커밋 단위로 같은 일을 하는 것이 git bisect run 이다(Git 분야 세트 373)', '["sh", "-c", "rm -rf /root/algo/builds /tmp/first_bad.txt /var/tmp/.lab_bad /var/tmp/.lab_calls && mkdir -p /root/algo && echo aW1wb3J0IG9zLCByYW5kb20KciA9IHJhbmRvbS5SYW5kb20oKQpiYWQgPSByLnJhbmRpbnQoMzAwLCAxOTkwKQpvcy5tYWtlZGlycygnL3Jvb3QvYWxnby9idWlsZHMnLCBleGlzdF9vaz1UcnVlKQpvcGVuKCcvcm9vdC9hbGdvL2J1aWxkcy9jaGVja19idWlsZCcsICd3Jykud3JpdGUoZiIiIiMhL2Jpbi9zaAojIOu5jOuTnCDrsojtmLggTiDsnZgg7IKw7Lac66y87J2EIOuwm+yVhCDsoJDqsoDtlZzri6QoMC417LSIIOqxuOumvCkuIO2GteqzvO2VmOuptCDsooXro4wg7L2U65OcIDAsIOq5qOyhjOycvOuptCAxLiAxIDw9IE4gPD0gMjAwMApuPSIkMSIKY2FzZSAiJG4iIGluICcnfCpbITAtOV0qKSBlY2hvICJ1c2FnZTogY2hlY2tfYnVpbGQgTiIgPiYyOyBleGl0IDI7OyBlc2FjClsgIiRuIiAtZ2UgMSBdICYmIFsgIiRuIiAtbGUgMjAwMCBdIHx8IHt7IGVjaG8gIm5vIHN1Y2ggYnVpbGQ6ICRuIiA+JjI7IGV4aXQgMjsgfX0KZWNobyAiJG4iID4+IC92YXIvdG1wLy5sYWJfY2FsbHMKc2xlZXAgMC41ClsgIiRuIiAtbHQge2JhZH0gXSAmJiBleGl0IDAKZXhpdCAxCiIiIikKb3MuY2htb2QoJy9yb290L2FsZ28vYnVpbGRzL2NoZWNrX2J1aWxkJywgMG83NTUpCm9wZW4oJy92YXIvdG1wLy5sYWJfYmFkJywgJ3cnKS53cml0ZShmJ3tiYWR9XG4nKQo= | base64 -d > /var/tmp/.lab_gen.py && python3 /var/tmp/.lab_gen.py; rc=$?; rm -f /var/tmp/.lab_gen.py; exit $rc"]', '["sh", "-c", "( [ -s /var/tmp/.lab_bad ] && [ \\"$(sed \\"s/[ \\\\t]*$//\\" /tmp/first_bad.txt 2>/dev/null | grep .)\\" = \\"$(grep . /var/tmp/.lab_bad)\\" ] ) && ( n=$(grep -c . /var/tmp/.lab_calls 2>/dev/null); [ -n \\"$n\\" ] && [ \\"$n\\" -ge 1 ] && [ \\"$n\\" -le 20 ] )"]', 'terminal', NULL, NULL, NULL, NULL, NULL, '[{"label": "처음 깨진 빌드 번호가 맞다", "cmd": ["sh", "-c", "[ -s /var/tmp/.lab_bad ] && [ \\"$(sed \\"s/[ \\\\t]*$//\\" /tmp/first_bad.txt 2>/dev/null | grep .)\\" = \\"$(grep . /var/tmp/.lab_bad)\\" ]"]}, {"label": "점검을 20번 이하로 불렀다", "cmd": ["sh", "-c", "n=$(grep -c . /var/tmp/.lab_calls 2>/dev/null); [ -n \\"$n\\" ] && [ \\"$n\\" -ge 1 ] && [ \\"$n\\" -le 20 ]"]}]', '[{"title": "Python 문서: bisect", "url": "https://docs.python.org/3/library/bisect.html"}, {"title": "Python 문서: 정렬된 리스트 검색", "url": "https://docs.python.org/3/library/bisect.html#searching-sorted-lists"}]'
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1156 AND order_index = 9);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1156, 10, '정렬된 로그에서 시간 구간 세기', '`/root/algo/app.log` 는 시각순으로 정렬된 로그 20만 줄입니다. 줄 모양은 `2026-12-09T10:15:03 req id=91234 status=200` 입니다.

**10:15:00 이상, 10:20:00 미만**에 찍힌 줄 수를 `/tmp/range_count.txt` 에 적으세요(숫자만).', '각 줄의 앞 19글자가 시각이고, 같은 꼴의 시각 문자열은 글자 순서가 곧 시간 순서입니다. 앞 19글자 목록을 만들고 `bisect_left(목록, 끝) - bisect_left(목록, 시작)` 으로 세세요. 끝 경계를 "미만"으로 맞추는 것에 주의하세요.', 'python3 - <<''EOF'' > /tmp/range_count.txt
import bisect
ts = [line[:19] for line in open(''/root/algo/app.log'')]
print(bisect.bisect_left(ts, ''2026-12-09T10:20:00'') - bisect.bisect_left(ts, ''2026-12-09T10:15:00''))
EOF
cat /tmp/range_count.txt

# 파일을 읽는 데 O(n) 이 들지만, 같은 로그에 구간 질문을 여러 번 할 때는 한 번 읽고 질문마다 O(log n) 이다
# 셸: awk ''$1 >= "2026-12-09T10:15:00" && $1 < "2026-12-09T10:20:00"'' app.log | wc -l (매번 전체를 훑는다)', '["sh", "-c", "rm -f /root/algo/app.log /tmp/range_count.txt /var/tmp/.lab_range && mkdir -p /root/algo && echo aW1wb3J0IHJhbmRvbQpyID0gcmFuZG9tLlJhbmRvbSgpCnQgPSAzNjAwMApsaW5lcyA9IFtdCmZvciBpIGluIHJhbmdlKDIwMDAwMCk6CiAgICB0ICs9IHIuY2hvaWNlKFswLCAwLCAwLCAxXSkKICAgIGxpbmVzLmFwcGVuZChmJzIwMjYtMTItMDlUe3QgLy8gMzYwMDowMmR9Ont0ICUgMzYwMCAvLyA2MDowMmR9Ont0ICUgNjA6MDJkfSByZXEgaWQ9e2l9IHN0YXR1cz17ci5jaG9pY2UoWzIwMCwgMjAwLCAyMDAsIDUwMF0pfScpCm9wZW4oJy9yb290L2FsZ28vYXBwLmxvZycsICd3Jykud3JpdGUoJ1xuJy5qb2luKGxpbmVzKSArICdcbicpCmxvLCBoaSA9ICcyMDI2LTEyLTA5VDEwOjE1OjAwJywgJzIwMjYtMTItMDlUMTA6MjA6MDAnCm4gPSBzdW0oMSBmb3IgbCBpbiBsaW5lcyBpZiBsbyA8PSBsWzoxOV0gPCBoaSkKb3BlbignL3Zhci90bXAvLmxhYl9yYW5nZScsICd3Jykud3JpdGUoZid7bn1cbicpCg== | base64 -d > /var/tmp/.lab_gen.py && python3 /var/tmp/.lab_gen.py; rc=$?; rm -f /var/tmp/.lab_gen.py; exit $rc"]', '["sh", "-c", "( [ -s /var/tmp/.lab_range ] && [ \\"$(sed \\"s/[ \\\\t]*$//\\" /tmp/range_count.txt 2>/dev/null | grep .)\\" = \\"$(grep . /var/tmp/.lab_range)\\" ] )"]', 'terminal', NULL, NULL, NULL, NULL, NULL, '[{"label": "구간의 줄 수가 맞다", "cmd": ["sh", "-c", "[ -s /var/tmp/.lab_range ] && [ \\"$(sed \\"s/[ \\\\t]*$//\\" /tmp/range_count.txt 2>/dev/null | grep .)\\" = \\"$(grep . /var/tmp/.lab_range)\\" ]"]}]', '[{"title": "Python 문서: bisect", "url": "https://docs.python.org/3/library/bisect.html"}, {"title": "Python 문서: 정렬된 리스트 검색", "url": "https://docs.python.org/3/library/bisect.html#searching-sorted-lists"}]'
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1156 AND order_index = 10);
