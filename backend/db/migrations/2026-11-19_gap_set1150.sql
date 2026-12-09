-- 세트 1150. 여러 번 실행해도 안전하다 (NOT EXISTS 가드). 원본: scripts/content-gen 의 세트 정의(502~504 는 gen_pilot_sets.py, 그 밖은 new_sets/set1150.py). 새 설치는 02_content_snapshot.sql. docs/specs/spec_pilot_gap_sets.md
INSERT INTO quest_set (id, title, description, sandbox_type, category)
SELECT 1150, '복잡도 감각: 데이터가 열 배 커지면 얼마나 느려지나', 'O(1)·O(log n)·O(n)·O(n log n)·O(n²) 를 데이터 크기로 어림합니다. 리스트와 집합의 `in`, 중첩 반복, 맨 앞에서 빼기처럼 흔히 숨어 있는 느린 곳을 고르고, 터미널에서 cProfile 로 느린 함수를 찾고 n 을 두 배로 늘려 시간이 어떻게 변하는지 재 봅니다.', 'linux', '알고리즘'
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest_set WHERE id = 1150);
UPDATE quest_set SET display_order = 10, unit_id = (SELECT id FROM unit WHERE id = 130), icon = '📈' WHERE id = 1150;
ALTER TABLE quest_set ADD COLUMN IF NOT EXISTS use_case VARCHAR(255) NULL;
UPDATE quest_set SET use_case = '스크립트가 왜 느린지 감이 아니라 숫자로 말하고, 데이터가 커졌을 때 버틸지 미리 어림할 수 있어요.' WHERE id = 1150;

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1150, 1, '100만 건을 1초 안에', 'python3 로 단순한 연산을 1초에 대략 1천만 번 한다고 칩니다. 로그 **100만 줄**을 몇 초 안에 처리하려면 어느 복잡도까지 괜찮을까요?', '각 복잡도에 n = 1,000,000 을 넣어 연산 횟수를 어림해 보세요.', NULL, NULL, '[]', 'choice', '["O(n²): 약 1조 번", "O(n log n): 약 2천만 번", "O(n²/2): 약 5천억 번", "O(n·√n): 약 10억 번"]', 1, 'log₂(100만) 은 약 20 이라 O(n log n) 은 약 2천만 번, 2초 안팎입니다. O(n²) 은 1조 번이라 하루를 넘기고, 반으로 줄여도(n²/2) 마찬가지입니다. O(n√n) 도 10억 번이라 100초쯤 걸립니다. 상수를 줄이는 것보다 차수를 낮추는 것이 먼저입니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1150 AND order_index = 1);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1150, 2, '두 배로 늘렸더니 네 배', '배치 스크립트에 입력을 1만 건 줬을 때 2초, **2만 건**을 줬을 때 **8초** 걸렸습니다. 이 스크립트의 복잡도로 가장 그럴듯한 것은 무엇일까요?', 'n 을 두 배로 했을 때 시간이 몇 배가 됐는지 보세요.', NULL, NULL, '[]', 'choice', '["O(n²)", "O(n)", "O(n log n)", "O(2ⁿ)"]', 0, 'n 이 2배일 때 시간이 4배(2²)면 O(n²) 입니다. O(n) 은 2배, O(n log n) 은 2배보다 조금 더, O(2ⁿ) 은 1만 번을 더 곱해야 해 비교도 안 되게 늘어납니다. 같은 스크립트에 10만 건을 주면 2초 × 10² = 200초가 걸린다고 어림할 수 있습니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1150 AND order_index = 2);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1150, 3, '느리게 늘어나는 것부터', 'n 이 커질 때 연산 횟수가 **덜 늘어나는 것부터** 순서대로 놓으세요.', 'n = 1,000,000 을 넣어 보면 순서가 분명해집니다.', NULL, NULL, '[]', 'order', '["O(n log n): 정렬", "O(1): 딕셔너리에서 키로 꺼내기", "O(n²): 모든 쌍 비교", "O(log n): 정렬된 목록에서 이진 탐색", "O(n): 한 번 훑기"]', NULL, 'n = 100만이면 O(1) 은 1, O(log n) 은 약 20, O(n) 은 100만, O(n log n) 은 약 2천만, O(n²) 은 1조입니다. 실무에서 "한 번 훑기"나 "정렬 한 번"으로 끝나면 대개 충분합니다.', '[1, 3, 4, 0, 2]', NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1150 AND order_index = 3);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1150, 4, '어느 쪽이 O(n) 일까', '`items` 에 원소 10만 개가 들어 있을 때, 아래 중 **한 번 실행에 원소 수만큼 시간이 드는(O(n))** 것은 무엇일까요?', '자료구조마다 "찾기"를 어떻게 하는지 떠올려 보세요.', NULL, NULL, '[]', 'choice', '["`x in items` (items 가 set)", "`items[x]` (items 가 dict)", "`x in items` (items 가 list)", "`items.append(x)` (items 가 list)"]', 2, '리스트의 `in` 은 앞에서부터 하나씩 비교해 O(n) 입니다. 집합의 `in` 과 딕셔너리의 키 조회는 해시로 바로 찾아 평균 O(1), 리스트 끝에 붙이는 `append` 도 평균 O(1) 입니다. 반복 안에서 리스트의 `in` 을 쓰면 전체가 O(n²) 이 됩니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1150 AND order_index = 4);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1150, 5, '중복 확인용 자료구조', '처리한 주문 번호를 기억해 두고 같은 번호가 다시 오면 건너뛰려고 합니다. 주문이 수십만 건이어도 빠르게 확인하려면 빈칸에 무엇을 써야 할까요?', '순서는 필요 없고 "있나 없나"만 빨리 알면 됩니다.', NULL, NULL, '[]', 'fill', '["set", "list", "tuple", "str"]', NULL, '`set` 은 해시로 찾아 `in` 이 평균 O(1) 입니다. `list`·`tuple`·`str` 은 `add` 가 없어 오류가 납니다. `list` 에 `append` 와 `in` 을 써도 `in` 이 O(n) 이라 전체가 O(n²) 으로 느려집니다.', '[0]', 'done = {0}()
for order in orders:
    if order in done:
        continue
    done.add(order)', NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1150 AND order_index = 5);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1150, 6, '중첩 반복의 크기', '아래 코드에서 `new_hosts` 와 `old_hosts` 가 각각 **1만 개**입니다. 비교(`==`)는 몇 번쯤 일어날까요?

```python
for a in new_hosts:
    for b in old_hosts:
        if a == b:
            print(a)
```', '바깥 반복 한 번마다 안쪽 반복이 처음부터 끝까지 돕니다.', NULL, NULL, '[]', 'choice', '["1억 번", "2만 번", "1만 번", "100만 번"]', 0, '1만 × 1만 = 1억 번이라 python3 로 10초 안팎이 걸립니다. `old = set(old_hosts)` 로 바꾸고 `if a in old` 로 확인하면 약 2만 번(만들기 1만 + 확인 1만)으로 줄어듭니다. `set(new_hosts) & set(old_hosts)` 처럼 교집합을 바로 구해도 됩니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1150 AND order_index = 6);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1150, 7, '이진 탐색은 몇 번 만에', '시각 순으로 정렬된 로그 **100만 줄**에서 특정 시각이 처음 나오는 줄을 이진 탐색으로 찾습니다. 최대 몇 번쯤 비교하면 찾을까요?', '한 번 비교할 때마다 남은 범위가 절반이 됩니다.', NULL, NULL, '[]', 'choice', '["약 1,000번", "약 50만 번", "약 100만 번", "약 20번"]', 3, '2²⁰ ≈ 100만이라 절반씩 20번 줄이면 한 줄이 남습니다(O(log n)). 처음부터 훑으면 최악 100만 번(O(n)) 입니다. 정렬돼 있다는 사실을 쓰면 이 차이가 납니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1150 AND order_index = 7);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1150, 8, '어느 함수가 시간을 쓰나', 'python3 스크립트의 함수별 실행 시간을 재서, 누적 시간이 큰 함수부터 보는 명령입니다. 빈칸을 고르세요.', '파이썬에 기본으로 들어 있는 프로파일러 모듈입니다.', NULL, NULL, '[]', 'fill', '["cProfile", "timeit", "pdb", "trace"]', NULL, '`cProfile` 은 함수마다 호출 수(ncalls)·자기 시간(tottime)·누적 시간(cumtime)을 보여 줍니다. `timeit` 은 짧은 코드 조각의 시간을 재고, `pdb` 는 디버거, `trace` 는 실행한 줄을 따라갑니다.', '[0]', 'python3 -m {0} -s cumtime app.py', NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1150 AND order_index = 8);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1150, 9, 'cProfile 로 느린 함수 찾기', '`/root/algo/report.py` 는 접속 기록을 사용자별로 세어 보고서를 만드는데 몇 초씩 걸립니다. 함수는 `normalize`, `find_dupes`, `count_by_user`, `render` 네 개입니다.

프로파일러로 재서 **시간을 가장 많이 쓰는 함수 이름 하나**를 `/tmp/slow_func.txt` 에 적으세요. 예: `render`', '`python3 -m cProfile -s cumtime /root/algo/report.py | head -25` 를 보세요. `cumtime` 은 그 함수가 부른 것(`list.count`, `str.join` 같은 내장 함수 포함)까지 합친 시간, `tottime` 은 그 함수 자신의 줄에서만 쓴 시간입니다. 내장 함수 안에서 시간을 쓰면 `tottime` 은 작게 나오니 `cumtime` 으로 고르세요. `main` 이나 `<module>` 은 모든 것을 부르니 누적 시간이 클 수밖에 없습니다. 네 함수 중에서 고르세요.', 'python3 -m cProfile -s cumtime /root/algo/report.py | head -25
# 네 함수 중 cumtime 이 가장 큰 것을 고른다. 한 줄로 하면
python3 -m cProfile -s cumtime /root/algo/report.py | grep -oE ''\\((normalize|find_dupes|count_by_user|render)\\)'' | head -1 | tr -d ''()'' > /tmp/slow_func.txt
cat /tmp/slow_func.txt

# 느린 함수를 찾았으면 코드를 읽어 반복 안의 숨은 반복(리스트 in, list.count, 문자열 다시 만들기)을 찾는다
# tottime 이 작고 cumtime 이 크면 그 함수가 부른 내장 함수(list.count 등)가 시간을 쓴 것이다. 그 호출을 찾는다
# cProfile 은 측정 자체가 느리게 만든다. 절대 시간보다 함수끼리의 비율을 본다', '["sh", "-c", "mkdir -p /root/algo && rm -f /root/algo/report.py /tmp/slow_func.txt /var/tmp/.lab_slowfn && echo aW1wb3J0IHJhbmRvbQpyID0gcmFuZG9tLlJhbmRvbSgpCnNsb3cgPSByLmNob2ljZShbJ25vcm1hbGl6ZScsICdmaW5kX2R1cGVzJywgJ2NvdW50X2J5X3VzZXInLCAncmVuZGVyJ10pCkYgPSB7CiAnbm9ybWFsaXplJzogKCIiImRlZiBub3JtYWxpemUocm93cyk6CiAgICBvdXQgPSBbXQogICAgZm9yIHUsIHBhdGgsIG1zIGluIHJvd3M6CiAgICAgICAgb3V0LmFwcGVuZCgodS5zdHJpcCgpLmxvd2VyKCksIHBhdGgsIG1zKSkKICAgIHJldHVybiBvdXQKIiIiLCAiIiJkZWYgbm9ybWFsaXplKHJvd3MpOgogICAgb3V0ID0gW10KICAgIGZvciB1LCBwYXRoLCBtcyBpbiByb3dzOgogICAgICAgIGtleSA9ICh1LnN0cmlwKCkubG93ZXIoKSwgcGF0aCwgbXMpCiAgICAgICAgaWYga2V5IG5vdCBpbiBvdXQ6CiAgICAgICAgICAgIG91dC5hcHBlbmQoa2V5KQogICAgcmV0dXJuIG91dAoiIiIpLAogJ2ZpbmRfZHVwZXMnOiAoIiIiZGVmIGZpbmRfZHVwZXMocm93cyk6CiAgICBzZWVuLCBkdXBlcyA9IHNldCgpLCBbXQogICAgZm9yIHJvdyBpbiByb3dzOgogICAgICAgIGlmIHJvdyBpbiBzZWVuOgogICAgICAgICAgICBkdXBlcy5hcHBlbmQocm93KQogICAgICAgIHNlZW4uYWRkKHJvdykKICAgIHJldHVybiBkdXBlcwoiIiIsICIiImRlZiBmaW5kX2R1cGVzKHJvd3MpOgogICAgc2VlbiwgZHVwZXMgPSBbXSwgW10KICAgIGZvciByb3cgaW4gcm93czoKICAgICAgICBpZiByb3cgaW4gc2VlbjoKICAgICAgICAgICAgZHVwZXMuYXBwZW5kKHJvdykKICAgICAgICBzZWVuLmFwcGVuZChyb3cpCiAgICByZXR1cm4gZHVwZXMKIiIiKSwKICdjb3VudF9ieV91c2VyJzogKCIiImRlZiBjb3VudF9ieV91c2VyKHJvd3MpOgogICAgY291bnQgPSB7fQogICAgZm9yIHUsIHBhdGgsIG1zIGluIHJvd3M6CiAgICAgICAgY291bnRbdV0gPSBjb3VudC5nZXQodSwgMCkgKyAxCiAgICByZXR1cm4gY291bnQKIiIiLCAiIiJkZWYgY291bnRfYnlfdXNlcihyb3dzKToKICAgIHVzZXJzID0gW3UgZm9yIHUsIHBhdGgsIG1zIGluIHJvd3NdCiAgICBjb3VudCA9IHt9CiAgICBmb3IgdSBpbiB1c2VyczoKICAgICAgICBjb3VudFt1XSA9IHVzZXJzLmNvdW50KHUpCiAgICByZXR1cm4gY291bnQKIiIiKSwKICdyZW5kZXInOiAoIiIiZGVmIHJlbmRlcihjb3VudCk6CiAgICBsaW5lcyA9IFtdCiAgICBmb3IgdSBpbiBzb3J0ZWQoY291bnQpOgogICAgICAgIGxpbmVzLmFwcGVuZChmJ3t1fSB7Y291bnRbdV19JykKICAgIHJldHVybiAnXFxuJy5qb2luKGxpbmVzKQoiIiIsICIiImRlZiByZW5kZXIoY291bnQpOgogICAgdGV4dCA9ICcnCiAgICBmb3IgdSBpbiBzb3J0ZWQoY291bnQpOgogICAgICAgIHRleHQgPSAnXFxuJy5qb2luKHNvcnRlZChzZXQodGV4dC5zcGxpdCgnXFxuJykpIHwge2Yne3V9IHtjb3VudFt1XX0nfSkpCiAgICByZXR1cm4gdGV4dAoiIiIpLAp9CmJvZHkgPSAnXG4nLmpvaW4oRltrXVsxIGlmIGsgPT0gc2xvdyBlbHNlIDBdIGZvciBrIGluIFsnbm9ybWFsaXplJywgJ2ZpbmRfZHVwZXMnLCAnY291bnRfYnlfdXNlcicsICdyZW5kZXInXSkKc3JjID0gZiIiIiMg7KCR7IaNIOq4sOuhneydhCDsgqzsmqnsnpDrs4TroZwg7IS47Ja0IOuztOqzoOyEnOulvCDrp4zrk6Dri6QuIOyalOymmCDsnbQg7Iqk7YGs66a97Yq46rCAIOuqhyDstIjslKkg6rG466aw64uk64qUIOu2iO2PieydtCDrgpjsmZTri6QuCmltcG9ydCByYW5kb20KCmRlZiBsb2FkX3Jvd3Mobik6CiAgICByID0gcmFuZG9tLlJhbmRvbSg3KQogICAgcmV0dXJuIFsoZicgVXNlcnt7ci5yYW5kaW50KDEsIDMwMDApfX0gJywgZicvYXBpL3t7ci5yYW5kaW50KDEsIDUwKX19Jywgci5yYW5kaW50KDEsIDkwMCkpIGZvciBfIGluIHJhbmdlKG4pXQoKe2JvZHl9CmRlZiBtYWluKCk6CiAgICByb3dzID0gbm9ybWFsaXplKGxvYWRfcm93cyg5MDAwKSkKICAgIGR1cGVzID0gZmluZF9kdXBlcyhyb3dzKQogICAgY291bnQgPSBjb3VudF9ieV91c2VyKHJvd3MpCiAgICByZXBvcnQgPSByZW5kZXIoY291bnQpCiAgICBwcmludChsZW4ocm93cyksICdyb3dzJywgbGVuKGR1cGVzKSwgJ2R1cGVzJywgbGVuKHJlcG9ydC5zcGxpdGxpbmVzKCkpLCAndXNlcnMnKQoKaWYgX19uYW1lX18gPT0gJ19fbWFpbl9fJzoKICAgIG1haW4oKQoiIiIKb3BlbignL3Jvb3QvYWxnby9yZXBvcnQucHknLCAndycpLndyaXRlKHNyYykKb3BlbignL3Zhci90bXAvLmxhYl9zbG93Zm4nLCAndycpLndyaXRlKHNsb3cgKyAnXG4nKQo= | base64 -d > /var/tmp/.lab_gen.py && python3 /var/tmp/.lab_gen.py; rc=$?; rm -f /var/tmp/.lab_gen.py; exit $rc"]', '["sh", "-c", "( [ -s /var/tmp/.lab_slowfn ] && [ \\"$(sed \\"s/[ \\\\t]*$//\\" /tmp/slow_func.txt 2>/dev/null | grep .)\\" = \\"$(grep . /var/tmp/.lab_slowfn)\\" ] )"]', 'terminal', NULL, NULL, NULL, NULL, NULL, '[{"label": "가장 느린 함수 이름이 맞다", "cmd": ["sh", "-c", "[ -s /var/tmp/.lab_slowfn ] && [ \\"$(sed \\"s/[ \\\\t]*$//\\" /tmp/slow_func.txt 2>/dev/null | grep .)\\" = \\"$(grep . /var/tmp/.lab_slowfn)\\" ]"]}]', '[{"title": "Python wiki: TimeComplexity", "url": "https://wiki.python.org/moin/TimeComplexity"}, {"title": "Python 문서: The Python Profilers", "url": "https://docs.python.org/3/library/profile.html"}]'
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1150 AND order_index = 9);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1150, 10, 'n 을 두 배로 늘려 O(n²) 가리기', '`/root/algo/mystery/` 의 `a.py`, `b.py`, `c.py` 는 모두 `python3 a.py 4000` 처럼 크기 n 을 받아 계산합니다. 셋 중 **하나만 O(n²)** 입니다.

n 을 두 배로 늘리며 시간을 재서, O(n²) 인 파일 이름을 `/tmp/quadratic.txt` 에 적으세요. 예: `b.py`', '`time python3 /root/algo/mystery/a.py 3000` 과 `... 6000` 처럼 n 을 두 배로 해서 `real` 을 비교하세요. 2배면 O(n), 4배 가까우면 O(n²) 입니다. O(n²) 이 아닌 파일은 이 크기에서 python3 시작 시간(수십 ms)에 묻혀 거의 늘지 않습니다. 하나만 눈에 띄게 늘어납니다. 코드를 읽어 확인해도 좋습니다.', 'cd /root/algo/mystery
for f in a.py b.py c.py; do
  for n in 3000 6000; do
    s=$(date +%s%N); python3 $f $n > /dev/null; e=$(date +%s%N)
    echo "$f $n $(( (e - s) / 1000000 ))ms"
  done
done
# 두 배로 늘렸을 때 4배 가까이 느려진 파일이 O(n²) 이다. 예를 들어 c.py 라면
grep -l ''for j in'' /root/algo/mystery/*.py | xargs -n1 basename > /tmp/quadratic.txt
cat /tmp/quadratic.txt

# 나머지 둘은 2배 남짓(O(n), O(n log n)). 실측과 코드(이중 반복) 둘 다로 확인한다
# 운영 데이터가 지금의 10배가 되면 O(n²) 스크립트는 100배 느려진다. 미리 두 크기로 재 보면 알 수 있다', '["sh", "-c", "rm -rf /root/algo/mystery /tmp/quadratic.txt /var/tmp/.lab_quad && mkdir -p /root/algo && echo aW1wb3J0IHJhbmRvbSwgb3MKciA9IHJhbmRvbS5SYW5kb20oKQpraW5kcyA9IFsnbGluZWFyJywgJ25sb2duJywgJ3F1YWQnXQpyLnNodWZmbGUoa2luZHMpClMgPSB7CiAnbGluZWFyJzogIiIiaW1wb3J0IHN5cwpuID0gaW50KHN5cy5hcmd2WzFdKQpzZWVuID0gc2V0KCkKZm9yIGkgaW4gcmFuZ2Uobik6CiAgICBzZWVuLmFkZCgoaSAqIDc5MTkpICUgbikKcHJpbnQobGVuKHNlZW4pKQoiIiIsCiAnbmxvZ24nOiAiIiJpbXBvcnQgc3lzCm4gPSBpbnQoc3lzLmFyZ3ZbMV0pCnhzID0gWyhpICogNzkxOSkgJSBuIGZvciBpIGluIHJhbmdlKG4pXQp4cy5zb3J0KCkKcHJpbnQoeHNbbiAvLyAyXSkKIiIiLAogJ3F1YWQnOiAiIiJpbXBvcnQgc3lzCm4gPSBpbnQoc3lzLmFyZ3ZbMV0pCnhzID0gWyhpICogNzkxOSkgJSBuIGZvciBpIGluIHJhbmdlKG4pXQpwYWlycyA9IDAKZm9yIGkgaW4gcmFuZ2Uobik6CiAgICBmb3IgaiBpbiByYW5nZShpICsgMSwgbik6CiAgICAgICAgaWYgeHNbaV0gPCB4c1tqXToKICAgICAgICAgICAgcGFpcnMgKz0gMQpwcmludChwYWlycykKIiIiLAp9Cm9zLm1ha2VkaXJzKCcvcm9vdC9hbGdvL215c3RlcnknLCBleGlzdF9vaz1UcnVlKQpmb3IgbmFtZSwgayBpbiB6aXAoJ2FiYycsIGtpbmRzKToKICAgIG9wZW4oZicvcm9vdC9hbGdvL215c3Rlcnkve25hbWV9LnB5JywgJ3cnKS53cml0ZShTW2tdKQpvcGVuKCcvdmFyL3RtcC8ubGFiX3F1YWQnLCAndycpLndyaXRlKCdhYmMnW2tpbmRzLmluZGV4KCdxdWFkJyldICsgJy5weVxuJykK | base64 -d > /var/tmp/.lab_gen.py && python3 /var/tmp/.lab_gen.py; rc=$?; rm -f /var/tmp/.lab_gen.py; exit $rc"]', '["sh", "-c", "( [ -s /var/tmp/.lab_quad ] && [ \\"$(sed \\"s/[ \\\\t]*$//\\" /tmp/quadratic.txt 2>/dev/null | grep .)\\" = \\"$(grep . /var/tmp/.lab_quad)\\" ] )"]', 'terminal', NULL, NULL, NULL, NULL, NULL, '[{"label": "O(n²) 인 파일 이름이 맞다", "cmd": ["sh", "-c", "[ -s /var/tmp/.lab_quad ] && [ \\"$(sed \\"s/[ \\\\t]*$//\\" /tmp/quadratic.txt 2>/dev/null | grep .)\\" = \\"$(grep . /var/tmp/.lab_quad)\\" ]"]}]', '[{"title": "Python wiki: TimeComplexity", "url": "https://wiki.python.org/moin/TimeComplexity"}, {"title": "Python 문서: The Python Profilers", "url": "https://docs.python.org/3/library/profile.html"}]'
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1150 AND order_index = 10);
