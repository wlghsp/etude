-- 세트 837. 여러 번 실행해도 안전하다 (NOT EXISTS 가드). 원본: scripts/content-gen 의 세트 정의(502~504 는 gen_pilot_sets.py, 그 밖은 new_sets/set837.py). 새 설치는 02_content_snapshot.sql. docs/specs/spec_pilot_gap_sets.md
INSERT INTO quest_set (id, title, description, sandbox_type, category)
SELECT 837, '운영 지표 첫 실습: 접속 로그에서 오류율, p95 응답 시간, 남은 에러 예산 재기', '주문 API 의 한 시간 치 접속 로그에서 서비스가 얼마나 잘 돌았는지를 숫자로 잽니다. 서버 오류율, 느린 쪽 5% 의 응답 시간(p95), 오류가 몰린 경로, SLO 99% 에 비춘 남은 에러 예산을 `awk`·`sort` 한두 줄로 뽑고, 4xx 를 오류로 세거나 평균만 볼 때 무엇이 틀어지는지 확인합니다.', 'linux', '시스템 설계'
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest_set WHERE id = 837);
UPDATE quest_set SET display_order = 823, unit_id = (SELECT id FROM unit WHERE id = 81), icon = '📈' WHERE id = 837;
ALTER TABLE quest_set ADD COLUMN IF NOT EXISTS use_case VARCHAR(255) NULL;
UPDATE quest_set SET use_case = '서비스가 잘 돌고 있는지 물을 때, 접속 로그에서 오류율·p95·남은 에러 예산을 직접 뽑아 숫자로 답할 수 있어요.' WHERE id = 837;

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 837, 1, '서버 오류율은 몇 퍼센트일까', '접속 로그에서 **서버 오류(상태 코드 5xx)가 전체 요청의 몇 퍼센트**인지 구해 `/tmp/err_pct.txt` 에 소수 첫째 자리까지 적으세요(예: `1.3`).

- 로그 `/srv/lab/logs/api.log` 는 10:00:00 부터 10:59:59 까지 한 시간 치이고, 한 줄이 요청 하나입니다. 모양은 `2026-12-01T10:00:05 GET /products 200 34ms` 처럼 시각, 방식, 경로, 상태 코드, 응답 시간입니다.
- 404 같은 4xx 는 요청한 쪽의 잘못이라 서버 오류로 세지 않습니다.', '`awk` 에서 상태 코드는 넷째 칸(`$4`)입니다. `$4 >= 500` 인 줄을 세고 `END` 에서 `NR`(전체 줄 수)로 나눠 `printf "%.1f\\n", e * 100 / NR` 처럼 찍어 보세요.', 'awk ''$4 >= 500 {e++} END {printf "%.1f\\n", e * 100 / NR}'' /srv/lab/logs/api.log > /tmp/err_pct.txt
cat /tmp/err_pct.txt

# 서버 오류 44 건 / 전체 7200 건. 404(45 건)까지 세면 서버가 멀쩡해도 오류율이 두 배 넘게 보인다', '["sh", "-c", "rm -rf /srv/lab/logs /tmp/err_pct.txt /tmp/p95.txt /tmp/err_path.txt /tmp/budget_left.txt; mkdir -p /srv/lab/logs; awk ''BEGIN { for (i = 0; i < 7200; i++) { s = int(i / 2); m = i % 10; if (m < 6) { me = \\"GET\\"; p = \\"/products\\"; st = (i % 97 == 0) ? 404 : 200; l = 20 + (i * 7) % 30 } else if (m < 9) { me = \\"GET\\"; p = \\"/search\\"; l = 120 + (i * 13) % 200; st = 200; if (s >= 2400 && s < 2460) { l += 1500; if (i % 3 == 0) st = 504 } } else { me = \\"POST\\"; p = \\"/orders\\"; st = ((i * 7) % 23 == 0) ? 503 : 200; l = 80 + (i * 11) % 60 } printf \\"2026-12-01T10:%02d:%02d %s %s %d %dms\\\\n\\", int(s / 60), s % 60, me, p, st, l } }'' > /srv/lab/logs/api.log"]', '["sh", "-c", "( [ \\"$(tr -d \\"[:space:]\\" < /tmp/err_pct.txt 2>/dev/null)\\" = \\"0.6\\" ] )"]', 'terminal', NULL, NULL, NULL, NULL, NULL, '[{"label": "서버 오류율이 맞다", "cmd": ["sh", "-c", "[ \\"$(tr -d \\"[:space:]\\" < /tmp/err_pct.txt 2>/dev/null)\\" = \\"0.6\\" ]"]}]', '[{"title": "Google SRE Book: Service Level Objectives", "url": "https://sre.google/sre-book/service-level-objectives/"}, {"title": "GNU Awk 사용자 안내서", "url": "https://www.gnu.org/software/gawk/manual/gawk.html"}]'
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 837 AND order_index = 1);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 837, 2, '느린 쪽 5% 는 얼마나 걸릴까 (p95)', '접속 로그에서 **응답 시간의 p95**(빠른 순으로 세웠을 때 95% 자리의 값)를 구해 `/tmp/p95.txt` 에 밀리초 숫자만 적으세요(예: `250`).

- 로그 `/srv/lab/logs/api.log` 는 10:00:00 부터 10:59:59 까지 한 시간 치이고, 한 줄이 요청 하나입니다. 모양은 `2026-12-01T10:00:05 GET /products 200 34ms` 처럼 시각, 방식, 경로, 상태 코드, 응답 시간입니다.
- 95% 자리는 전체 요청 수 × 0.95 를 올림한 번째입니다(요청이 7200 건이면 6840 번째). 평균은 몇인지도 비교해 보세요.', '`awk ''{print $5 + 0}''` 은 `34ms` 를 숫자 34 로 바꿔 찍습니다(`+ 0` 이 뒤의 ms 를 떼어 냄). `sort -n` 으로 세운 뒤 `sed -n ''6840p''` 처럼 그 번째 줄만 고르세요.', 'awk ''{print $5 + 0}'' /srv/lab/logs/api.log | sort -n | sed -n ''6840p'' > /tmp/p95.txt
cat /tmp/p95.txt
awk ''{t += $5} END {print int(t / NR)}'' /srv/lab/logs/api.log

# 평균은 105ms 인데 p95 는 288ms 다. 평균은 느린 꼬리를 감추므로 SLO 는 p95·p99 같은 백분위로 잡는다', '["sh", "-c", "rm -rf /srv/lab/logs /tmp/err_pct.txt /tmp/p95.txt /tmp/err_path.txt /tmp/budget_left.txt; mkdir -p /srv/lab/logs; awk ''BEGIN { for (i = 0; i < 7200; i++) { s = int(i / 2); m = i % 10; if (m < 6) { me = \\"GET\\"; p = \\"/products\\"; st = (i % 97 == 0) ? 404 : 200; l = 20 + (i * 7) % 30 } else if (m < 9) { me = \\"GET\\"; p = \\"/search\\"; l = 120 + (i * 13) % 200; st = 200; if (s >= 2400 && s < 2460) { l += 1500; if (i % 3 == 0) st = 504 } } else { me = \\"POST\\"; p = \\"/orders\\"; st = ((i * 7) % 23 == 0) ? 503 : 200; l = 80 + (i * 11) % 60 } printf \\"2026-12-01T10:%02d:%02d %s %s %d %dms\\\\n\\", int(s / 60), s % 60, me, p, st, l } }'' > /srv/lab/logs/api.log"]', '["sh", "-c", "( [ \\"$(tr -d \\"[:space:]\\" < /tmp/p95.txt 2>/dev/null)\\" = \\"288\\" ] )"]', 'terminal', NULL, NULL, NULL, NULL, NULL, '[{"label": "p95 응답 시간이 맞다", "cmd": ["sh", "-c", "[ \\"$(tr -d \\"[:space:]\\" < /tmp/p95.txt 2>/dev/null)\\" = \\"288\\" ]"]}]', '[{"title": "Google SRE Book: Service Level Objectives", "url": "https://sre.google/sre-book/service-level-objectives/"}, {"title": "GNU Awk 사용자 안내서", "url": "https://www.gnu.org/software/gawk/manual/gawk.html"}]'
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 837 AND order_index = 2);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 837, 3, '서버 오류가 가장 많이 난 경로', '접속 로그에서 **서버 오류(5xx)가 가장 많이 난 경로**를 `/tmp/err_path.txt` 에 경로만 적으세요(예: `/products`).

- 로그 `/srv/lab/logs/api.log` 는 10:00:00 부터 10:59:59 까지 한 시간 치이고, 한 줄이 요청 하나입니다. 모양은 `2026-12-01T10:00:05 GET /products 200 34ms` 처럼 시각, 방식, 경로, 상태 코드, 응답 시간입니다.
- 4xx 는 세지 않습니다.', '`awk ''$4 >= 500 {print $3}''` 로 5xx 인 줄의 경로만 뽑고, `sort | uniq -c | sort -rn | head -n 1` 로 가장 많은 것을 고르세요. 경로만 남기려면 마지막에 `awk ''{print $2}''` 를 붙입니다.', 'awk ''$4 >= 500 {print $3}'' /srv/lab/logs/api.log | sort | uniq -c | sort -rn
awk ''$4 >= 500 {print $3}'' /srv/lab/logs/api.log | sort | uniq -c | sort -rn | head -n 1 | awk ''{print $2}'' > /tmp/err_path.txt

# 오류가 어디에 몰렸는지 알아야 어느 팀을 부를지, 어느 의존 서비스를 볼지 정할 수 있다. 4xx 까지 세면 엉뚱한 경로가 1등이 된다', '["sh", "-c", "rm -rf /srv/lab/logs /tmp/err_pct.txt /tmp/p95.txt /tmp/err_path.txt /tmp/budget_left.txt; mkdir -p /srv/lab/logs; awk ''BEGIN { for (i = 0; i < 7200; i++) { s = int(i / 2); m = i % 10; if (m < 6) { me = \\"GET\\"; p = \\"/products\\"; st = (i % 97 == 0) ? 404 : 200; l = 20 + (i * 7) % 30 } else if (m < 9) { me = \\"GET\\"; p = \\"/search\\"; l = 120 + (i * 13) % 200; st = 200; if (s >= 2400 && s < 2460) { l += 1500; if (i % 3 == 0) st = 504 } } else { me = \\"POST\\"; p = \\"/orders\\"; st = ((i * 7) % 23 == 0) ? 503 : 200; l = 80 + (i * 11) % 60 } printf \\"2026-12-01T10:%02d:%02d %s %s %d %dms\\\\n\\", int(s / 60), s % 60, me, p, st, l } }'' > /srv/lab/logs/api.log"]', '["sh", "-c", "( [ \\"$(tr -d \\"[:space:]\\" < /tmp/err_path.txt 2>/dev/null)\\" = \\"/orders\\" ] )"]', 'terminal', NULL, NULL, NULL, NULL, NULL, '[{"label": "서버 오류가 가장 많은 경로가 맞다", "cmd": ["sh", "-c", "[ \\"$(tr -d \\"[:space:]\\" < /tmp/err_path.txt 2>/dev/null)\\" = \\"/orders\\" ]"]}]', '[{"title": "Google SRE Book: Service Level Objectives", "url": "https://sre.google/sre-book/service-level-objectives/"}, {"title": "GNU Awk 사용자 안내서", "url": "https://www.gnu.org/software/gawk/manual/gawk.html"}]'
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 837 AND order_index = 3);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 837, 4, 'SLO 99% 라면 에러 예산이 얼마나 남았나', '이 API 의 SLO 는 "요청의 **99%** 가 서버 오류 없이 끝난다" 입니다. 이 한 시간 동안 허용되는 서버 오류 건수(전체 × 1%, 소수점 아래 버림)에서 실제 서버 오류 건수를 뺀 **남은 에러 예산(건수)** 을 `/tmp/budget_left.txt` 에 숫자만 적으세요.

- 로그 `/srv/lab/logs/api.log` 는 10:00:00 부터 10:59:59 까지 한 시간 치이고, 한 줄이 요청 하나입니다. 모양은 `2026-12-01T10:00:05 GET /products 200 34ms` 처럼 시각, 방식, 경로, 상태 코드, 응답 시간입니다.
- 4xx 는 세지 않습니다.', '전체 줄 수는 `wc -l < 파일`, 서버 오류 건수는 `awk ''$4 >= 500'' 파일 | wc -l` 로 셉니다. 셸에서 `$(( 전체 / 100 - 오류 ))` 로 계산하세요.', 't=$(wc -l < /srv/lab/logs/api.log); e=$(awk ''$4 >= 500'' /srv/lab/logs/api.log | wc -l)
echo $(( t / 100 - e )) > /tmp/budget_left.txt
cat /tmp/budget_left.txt

# 허용 72 건 가운데 44 건을 썼다. 예산이 남아 있으면 배포를 이어 가고, 바닥나면 기능 출시보다 안정화를 먼저 한다', '["sh", "-c", "rm -rf /srv/lab/logs /tmp/err_pct.txt /tmp/p95.txt /tmp/err_path.txt /tmp/budget_left.txt; mkdir -p /srv/lab/logs; awk ''BEGIN { for (i = 0; i < 7200; i++) { s = int(i / 2); m = i % 10; if (m < 6) { me = \\"GET\\"; p = \\"/products\\"; st = (i % 97 == 0) ? 404 : 200; l = 20 + (i * 7) % 30 } else if (m < 9) { me = \\"GET\\"; p = \\"/search\\"; l = 120 + (i * 13) % 200; st = 200; if (s >= 2400 && s < 2460) { l += 1500; if (i % 3 == 0) st = 504 } } else { me = \\"POST\\"; p = \\"/orders\\"; st = ((i * 7) % 23 == 0) ? 503 : 200; l = 80 + (i * 11) % 60 } printf \\"2026-12-01T10:%02d:%02d %s %s %d %dms\\\\n\\", int(s / 60), s % 60, me, p, st, l } }'' > /srv/lab/logs/api.log"]', '["sh", "-c", "( [ \\"$(tr -d \\"[:space:]\\" < /tmp/budget_left.txt 2>/dev/null)\\" = \\"28\\" ] )"]', 'terminal', NULL, NULL, NULL, NULL, NULL, '[{"label": "남은 에러 예산이 맞다", "cmd": ["sh", "-c", "[ \\"$(tr -d \\"[:space:]\\" < /tmp/budget_left.txt 2>/dev/null)\\" = \\"28\\" ]"]}]', '[{"title": "Google SRE Book: Service Level Objectives", "url": "https://sre.google/sre-book/service-level-objectives/"}, {"title": "GNU Awk 사용자 안내서", "url": "https://www.gnu.org/software/gawk/manual/gawk.html"}]'
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 837 AND order_index = 4);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 837, 5, '평균 응답 시간만 보고 있었다면', '2번 실습의 로그에서 10:40 부터 1분 동안 검색이 1.5초 넘게 걸렸습니다. 그런데 대시보드에는 "한 시간 평균 응답 시간" 만 있었습니다. 이 대시보드로 볼 때 일어나기 쉬운 일은?', '1분 동안 느렸던 요청이 한 시간 전체에서 몇 퍼센트인지 보세요.', NULL, NULL, '[]', 'choice', '["느린 요청이 전체의 일부라 평균이 조금만 올라, 검색이 느렸던 1분을 놓친다", "평균이 1.5초 넘게 올라가 바로 알아챈다", "평균은 느린 요청을 빼고 계산하므로 아무 변화가 없다", "평균은 늘 p95 보다 크므로, 따로 p95 를 보지 않고 평균만 보면 충분하다"]', 0, '느린 요청은 한 시간 7,200 건 가운데 수십 건이라 평균을 조금만 끌어올립니다. 그래서 평균만 보면 일부 사용자가 1.5초를 기다린 사실이 묻힙니다. 이 로그에서는 한 시간 전체의 p95(2번 실습)도 이 수십 건을 가립니다. 그래서 1분 같은 짧은 구간으로 나눈 그래프나 구간별 p95·최댓값을 함께 봐야 드러납니다. 평균은 느린 요청을 빼지 않고, 대개 p95 보다 작습니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 837 AND order_index = 5);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 837, 6, '404 를 서버 오류로 세면', '1번 실습에서 404 까지 오류로 셌다면 오류율이 두 배 넘게 나옵니다. 404 를 SLO 의 오류로 세면 생기는 문제로 맞는 것은?', '404 가 늘어나는 원인이 서버에 있는지 보세요.', NULL, NULL, '[]', 'choice', '["404 는 응답이 빨라서 p95 가 크게 나빠진다", "404 도 결국 서버가 돌려준 응답이므로 언제나 서버 오류로 세는 것이 맞다", "404 를 빼면 서버 오류가 하나도 남지 않는다", "봇이 없는 주소를 부르기만 해도 예산이 줄어, 멀쩡한 서버의 배포를 멈춘다"]', 3, '4xx 는 대부분 요청한 쪽(잘못된 주소, 권한 없음)의 문제라, 오류로 세면 서버와 상관없는 이유로 예산이 줄어듭니다. 다만 배포 실수로 있던 주소가 404 가 되는 경우도 있어서, 4xx 는 따로 지켜보되 SLO 오류에는 넣지 않는 경우가 많습니다. 404 는 빠른 응답이라 p95 를 나쁘게 만들지 않고, 이 로그에는 404 를 빼도 5xx 가 남아 있습니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 837 AND order_index = 6);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 837, 7, '응답 시간에서 ms 떼고 숫자로 읽기', '응답 시간 칸 `34ms` 에서 숫자만 꺼내 정렬하려 합니다. 빈칸을 채우세요.', 'awk 는 문자열에 숫자를 더하면 앞쪽 숫자 부분만 씁니다.', NULL, NULL, '[]', 'fill', '["+ 0", "* 100", "\\"ms\\"", "- 1"]', NULL, '`$5 + 0` 은 `34ms` 의 앞쪽 숫자 34 만 씁니다. `* 100` 은 숫자를 바꿔 버리고, `"ms"` 를 붙이면 문자열 그대로라 `sort -n` 에 넘겨도 단위가 남으며, `- 1` 은 값이 1 씩 줄어듭니다.', '[0]', 'awk ''{print $5 {0}}'' /srv/lab/logs/api.log | sort -n', NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 837 AND order_index = 7);
