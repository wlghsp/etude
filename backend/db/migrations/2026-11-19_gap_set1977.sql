-- 세트 1977. 여러 번 실행해도 안전하다 (NOT EXISTS 가드). 원본: scripts/content-gen 의 세트 정의(502~504 는 gen_pilot_sets.py, 그 밖은 new_sets/set1977.py). 새 설치는 02_content_snapshot.sql. docs/specs/spec_pilot_gap_sets.md
INSERT INTO quest_set (id, title, description, sandbox_type, category)
SELECT 1977, '얼마나 잃고 얼마나 멈추나: 장애 기록에서 RPO 와 RTO 재기', '"백업이 있으니 괜찮아요." 정말일까요? 되살리면 **몇 분치 데이터**가 사라지고, **몇 분 동안** 멈출까요? 앞의 것을 RPO(잃어도 되는 시간), 뒤의 것을 RTO(멈춰도 되는 시간)라고 부릅니다. 진짜 장애처럼 생긴 기록에서 두 숫자를 재 봅니다.', 'linux', '시스템 설계'
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest_set WHERE id = 1977);
UPDATE quest_set SET display_order = 0, unit_id = (SELECT id FROM unit WHERE id = 253), icon = '🧯' WHERE id = 1977;
ALTER TABLE quest_set ADD COLUMN IF NOT EXISTS use_case VARCHAR(255) NULL;
UPDATE quest_set SET use_case = '백업과 복구 계획을 보고 "그래서 최악에는 몇 시간치를 잃나요?" 에 숫자로 답할 수 있어요.' WHERE id = 1977;

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1977, 1, '지금 되살리면 몇 분치를 잃을까', '오늘 **18:20** 에 DB 의 디스크가 고장 났습니다. 남은 것은 백업뿐입니다. `/srv/lab/backup.log` 에 오늘의 백업 기록이 있습니다. 백업은 **시작한 순간**의 데이터를 담습니다.

가장 새로운 쓸 수 있는 백업으로 되살리면 몇 **분**치 데이터가 사라질까요? `/tmp/rpo.txt` 에 숫자만 적으세요.', '결과 칸을 보세요. 실패한 것과 아직 도는 것은 쓸 수 없습니다. 끝난 시각이 아니라 시작한 시각의 데이터입니다.', 'cat /srv/lab/backup.log
# 12:00 은 실패했고 18:00 은 끝나지 않았다. 쓸 수 있는 가장 새것은 06:00 에 시작한 백업이다
# 06:00 → 18:20 은 12시간 20분 = 12 × 60 + 20
echo $((12 * 60 + 20)) > /tmp/rpo.txt
cat /tmp/rpo.txt

# "6시간마다 백업하니 많아야 6시간" 이라는 말이 틀렸다. 한 번 실패하면 12시간이 되고, 되살릴 수 있는 것은 끝난 백업뿐이다.
# 실패한 백업을 다음 날 알아챘다면 더 길어진다. 그래서 "마지막으로 성공한 지 몇 시간" 에 경보를 건다', '["sh", "-c", "rm -rf /srv/lab /tmp/rpo.txt; mkdir -p /srv/lab; mkdir -p /srv/lab; echo H4sIAAAAAAAC/3vTPefNvIkKSOB141wFFPBq04ZXm/dwGRjqGhqEGBhYGRiAROFcE0MQNz8bpsAMVYGZlYkJigJDIxQFQK6JMYiblpiZk5qikZJZnK2QVpqTowlTbwFVr4vqrKLSvLzMvHQuANudzjjCAAAA | base64 -d | gzip -d > /srv/lab/backup.log"]', '["sh", "-c", "( [ \\"$(tr -d \\"[:space:],\\" < /tmp/rpo.txt 2>/dev/null)\\" = \\"740\\" ] )"]', 'terminal', NULL, NULL, NULL, NULL, NULL, '[{"label": "사라지는 데이터의 시간을 분으로 적었다", "cmd": ["sh", "-c", "[ \\"$(tr -d \\"[:space:],\\" < /tmp/rpo.txt 2>/dev/null)\\" = \\"740\\" ]"]}]', '[{"title": "AWS: Disaster recovery options in the cloud", "url": "https://docs.aws.amazon.com/whitepapers/latest/disaster-recovery-workloads-on-aws/disaster-recovery-options-in-the-cloud.html"}, {"title": "Google SRE Book: Data Integrity", "url": "https://sre.google/sre-book/data-integrity/"}]'
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1977 AND order_index = 1);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1977, 2, '멈춘 141분은 어디로 갔을까', '`/srv/lab/incident.txt` 는 그날의 시간표입니다. 주문은 18:20 부터 20:41 까지 141분 동안 멈췄습니다. 이 시간을 네 토막으로 나눕니다.

- `detect`: 고장부터 경보 도착까지
- `decide`: 경보부터 되살리기로 결정할 때까지
- `restore`: 결정부터 되살리기가 끝날 때까지
- `switch`: 되살리기가 끝난 뒤 주문이 성공할 때까지

네 토막의 분을 `/tmp/phases.txt` 에 한 줄에 하나씩 `이름 분` 모양으로(예: `detect 0`) 적으세요. 어느 토막이 가장 줄이기 쉬워 보이나요?', '경보는 18:31, 결정은 19:14, 되살리기 끝은 20:26, 주문 성공은 20:41 입니다. 앞의 시각과 뺍니다.', 'cat /srv/lab/incident.txt
# 18:20→18:31, 18:31→19:14, 19:14→20:26, 20:26→20:41
cat > /tmp/phases.txt <<''EOF''
detect 11
decide 43
restore 72
switch 15
EOF
awk ''{s += $2} END {print s}'' /tmp/phases.txt     # 모두 더하면 141 이어야 한다

# 되살리기가 72분으로 가장 길지만, 결정에도 43분이 걸렸다. 기계가 아니라 "이걸 해도 되나?" 를 묻고 다닌 시간이다.
# "10분 안에 고쳐지지 않으면 당번이 혼자 결정해 되살린다" 고 미리 정해 두면 돈을 들이지 않고 30분쯤 줄인다', '["sh", "-c", "rm -rf /srv/lab /tmp/phases.txt; mkdir -p /srv/lab; mkdir -p /srv/lab; echo H4sIAAAAAAAC/3WQz2qDQBDG73mKIeccXCMl+jb505u0UvoCKQZKI8SAYgMqQpPSgIdVt2CgzQPtjO+QVTA5ZS4LM7/5vm+WTSxdg8UMusIgoI99s8xBVhmlhxHQ1x/mNdB633g/6okp3Q7YxBozmNqPL6/t0vqE5TtFviw9kOU/VgJw4xI/dqAJz0/zqW1fwURAswvwKChxgSKhrFQjpKQeMNNixpUfIi8oWillcmNA/5PeBH7nlPrDNp/y4pSF3dLD7YQekzXv8+qapd8hcJm0Y0Od4zjdmMJCpeJKHJAH8ly3Vv03uIWsfnvZC+d/2jw8AQAA | base64 -d | gzip -d > /srv/lab/incident.txt"]', '["sh", "-c", "( python3 -I -B -  <<''PY''\\nimport sys\\ntry: d = {a: int(b) for a, b in (l.split() for l in open(''/tmp/phases.txt'') if l.strip())}\\nexcept Exception: sys.exit(1)\\nsys.exit(d != {''detect'': 11, ''decide'': 43, ''restore'': 72, ''switch'': 15})\\nPY\\n )"]', 'terminal', NULL, NULL, NULL, NULL, NULL, '[{"label": "네 토막의 분이 모두 맞다", "cmd": ["sh", "-c", "python3 -I -B -  <<''PY''\\nimport sys\\ntry: d = {a: int(b) for a, b in (l.split() for l in open(''/tmp/phases.txt'') if l.strip())}\\nexcept Exception: sys.exit(1)\\nsys.exit(d != {''detect'': 11, ''decide'': 43, ''restore'': 72, ''switch'': 15})\\nPY\\n"]}]', '[{"title": "AWS: Disaster recovery options in the cloud", "url": "https://docs.aws.amazon.com/whitepapers/latest/disaster-recovery-workloads-on-aws/disaster-recovery-options-in-the-cloud.html"}, {"title": "Google SRE Book: Data Integrity", "url": "https://sre.google/sre-book/data-integrity/"}]'
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1977 AND order_index = 2);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1977, 3, '지킬 수 없는 약속 찾기', '서비스마다 "멈추면 몇 분 안에 돌아온다" 고 약속했습니다. 그런데 자기가 기대는 것이 돌아오기 전에는 돌아올 수 없습니다. `/srv/lab/dep.txt` 는 `서비스 약속한분 기대는것` 입니다. 기대는 것이 여럿이면 여러 줄입니다.

**기대는 것보다 짧은 시간을 약속한** 서비스의 이름을 `/tmp/broken.txt` 에 한 줄에 하나씩 적으세요. 눈으로 찾아도 되고 명령으로 찾아도 됩니다.', '`checkout` 은 30분을 약속했습니다. `checkout` 이 기대는 `payment` 는 몇 분을 약속했나요?', '# 서비스마다의 약속을 기억해 두고, 기대는 것의 약속과 견준다
awk ''$1 != "#" {t[$1] = $2} END {for (k in t) print k, t[k]}'' /srv/lab/dep.txt | sort
awk ''NR == FNR {t[$1] = $2; next} $3 in t && $2 < t[$3] {print $1}'' /srv/lab/dep.txt /srv/lab/dep.txt | sort -u > /tmp/broken.txt
cat /tmp/broken.txt

# checkout(30분)은 payment(60분)를, login(10분)은 user-db(25분)를 기다려야 한다.
# 고치는 길은 셋이다. 기대는 것을 더 빨리 되살리거나, 그것 없이도 도는 길을 만들거나(결제는 나중에), 약속을 고친다', '["sh", "-c", "rm -rf /srv/lab /tmp/broken.txt; mkdir -p /srv/lab; mkdir -p /srv/lab; echo H4sIAAAAAAAC/1NWeNMy5/XOljddSxTeTN37pq337dQ5rzdvfbV1zZvuOa82tGi83taiqfBqx4bXPQ2vu6a82tTMlZyRmpydX1qiYGygkF+Uklqkm5KEIliQWJmbmlfCBaUVzOBCIJUwLQpGBgrFJflFiempXAhpBRNTuCiUVjA0VdDlKk5NLErOUDAyQbI0Jz89M0/B0EChtBgiAKUVjBCGAAAorgFV4gAAAA== | base64 -d | gzip -d > /srv/lab/dep.txt"]', '["sh", "-c", "( [ \\"$(tr -d \\" \\\\t\\" < /tmp/broken.txt 2>/dev/null | grep -v \\"^$\\" | sort -u | paste -sd,)\\" = \\"checkout,login\\" ] )"]', 'terminal', NULL, NULL, NULL, NULL, NULL, '[{"label": "지킬 수 없는 약속을 한 서비스를 모두, 그것만 적었다", "cmd": ["sh", "-c", "[ \\"$(tr -d \\" \\\\t\\" < /tmp/broken.txt 2>/dev/null | grep -v \\"^$\\" | sort -u | paste -sd,)\\" = \\"checkout,login\\" ]"]}]', '[{"title": "AWS: Disaster recovery options in the cloud", "url": "https://docs.aws.amazon.com/whitepapers/latest/disaster-recovery-workloads-on-aws/disaster-recovery-options-in-the-cloud.html"}, {"title": "Google SRE Book: Data Integrity", "url": "https://sre.google/sre-book/data-integrity/"}]'
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1977 AND order_index = 3);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1977, 4, '되살리는 데 걸리는 시간', '백업은 1.8TB 이고, 되살릴 때 1초에 250MB 를 읽어 씁니다. 약속한 RTO 는 1시간입니다. 1TB = 1,000,000MB 로 셈하세요.', '1,800,000 ÷ 250 은 몇 초인가요? 3,600으로 나누면 시간입니다.', NULL, NULL, '[]', 'fill', '["7,200초", "2시간", "720초", "12분", "늘 따라오고 있는 대기 서버가 있어야 한다", "백업을 더 자주 하면 된다"]', NULL, '7,200초 = **2시간**입니다. 백업을 자주 하면 잃는 데이터(RPO)가 줄지만 되살리는 시간(RTO)은 그대로입니다. 둘은 **다른 숫자이고 다른 방법으로** 줄입니다. 데이터가 해마다 두 배가 되면 되살리는 시간도 두 배가 된다는 것도 기억해 두세요.', '[0, 1, 4]', '되살리기만 1,800,000 ÷ 250 = {0}, 곧 {1} 이 걸린다. 그러니 1시간을 지키려면 {2}', NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1977 AND order_index = 4);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1977, 5, '해 본 적 없는 계획', '복구 계획서에는 "RTO 1시간" 이라고 적혀 있습니다. 백업은 날마다 성공합니다. 되살려 본 적은 2년 전 한 번뿐입니다. 이 1시간을 얼마나 믿을 수 있을까요?', '2년 사이에 무엇이 달라졌을까요? 백업이 성공했다는 것은 무엇을 확인한 것인가요?', NULL, NULL, '[]', 'choice', '["믿을 수 없다. 데이터의 크기도 방법을 아는 사람도 바뀌었으니, 새 서버에 정기적으로 되살려 시간을 잰다", "믿을 수 있다. 백업이 날마다 성공했다면 되살리기도 같은 파일을 거꾸로 읽는 것뿐이라 다를 까닭이 없다", "반만 믿는다. 약속을 2시간으로 고쳐 적어 두면 안전하다", "백업을 두 곳에 두면 믿을 수 있다"]', 0, '백업의 성공은 **파일이 만들어졌다**는 뜻입니다. 그 파일로 서비스가 돌아온다는 것은 되살려 봐야 압니다. 되살리기 연습에서는 "암호를 푸는 열쇠가 고장 난 서버에만 있었다", "데이터가 네 배가 되어 4시간이 걸린다" 같은 것이 드러납니다.

- 숫자를 넉넉히 고쳐 적어도 재 보지 않은 숫자입니다.
- 두 곳에 두는 것은 백업을 잃는 일을 막지, 되살리는 시간을 알려 주지는 않습니다.

한 달에 한 번 자동으로 빈 서버에 되살리고 주문 수를 세어 견주는 작업을 만들어 두면, 계획서의 숫자가 늘 **잰 값**이 됩니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1977 AND order_index = 5);
