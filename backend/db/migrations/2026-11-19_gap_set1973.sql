-- 세트 1973. 여러 번 실행해도 안전하다 (NOT EXISTS 가드). 원본: scripts/content-gen 의 세트 정의(502~504 는 gen_pilot_sets.py, 그 밖은 new_sets/set1973.py). 새 설치는 02_content_snapshot.sql. docs/specs/spec_pilot_gap_sets.md
INSERT INTO quest_set (id, title, description, sandbox_type, category)
SELECT 1973, '모두가 믿는 작은 저장소: 무엇을 넣고, 어디에 두고, 멈추면 어떻게 버틸까', '"지금 주 서버가 누구인가", "설정이 무엇인가" 처럼 모두가 같은 답을 봐야 하는 것이 있습니다. 그런 것을 맡는 저장소(etcd, ZooKeeper 같은 것)는 틀리지 않는 대신 **작고 느립니다**. 설계에서 어디까지 기대도 될까요?', 'quiz', '시스템 설계'
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest_set WHERE id = 1973);
UPDATE quest_set SET display_order = 0, unit_id = (SELECT id FROM unit WHERE id = 252), icon = '🏛️' WHERE id = 1973;
ALTER TABLE quest_set ADD COLUMN IF NOT EXISTS use_case VARCHAR(255) NULL;
UPDATE quest_set SET use_case = '모두가 기대는 작은 저장소가 멈춰도 서비스 전체가 함께 멈추지 않는 그림을 그릴 수 있어요.' WHERE id = 1973;

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1973, 1, '무엇을 넣을까', '과반으로 확정하는 저장소가 이미 하나 있습니다. 다음 가운데 이 저장소에 넣기에 **가장 알맞은** 것은 무엇일까요?', '작고, 드물게 바뀌고, 틀리면 큰일 나는 것은 어느 것인가요?', NULL, NULL, '[]', 'choice', '["데이터 조각마다 \\"지금 어느 서버가 맡고 있나\\" 를 적은 표", "사용자의 장바구니. 중요한 데이터이니 가장 믿을 만한 곳에 두고, 서버를 늘려 가며 사용자 수에 맞춰 키운다", "1초에 5만 번 바뀌는 상품 조회 수", "서비스의 모든 로그. 순서가 보장되니 뒤섞이지 않는다"]', 0, '맡은 서버의 표는 몇 KB 이고 하루에 몇 번 바뀌지만, 두 서버가 다르게 알면 같은 데이터를 둘이 함께 고칩니다. 과반의 값을 치를 만한 바로 그런 데이터입니다.

- 장바구니는 크게 늘어나는 데이터입니다. 이런 저장소는 모든 쓰기가 주 서버 하나를 지나니 서버를 늘려도 쓰기가 늘지 않습니다.
- 조회 수는 1초에 5만 번의 확정이 필요하지 않습니다.
- 로그는 크고, 몇 줄이 뒤섞여도 됩니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1973 AND order_index = 1);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1973, 2, '구역이 두 개뿐이다', '서버 3대를 두 건물에 나눠 두려고 합니다. 한 건물에 2대, 다른 건물에 1대입니다. "이러면 건물 하나가 통째로 꺼져도 버틴다" 는 말은 맞을까요?', '2대가 있는 건물이 꺼지면 몇 대가 남나요?', NULL, NULL, '[]', 'choice', '["맞다. 3대는 1대가 죽어도 되니 건물 하나가 꺼져도 언제나 버틴다", "4대로 늘려 2대씩 나누면 어느 건물이 꺼져도 버틴다. 짝을 맞추면 두 건물이 똑같이 튼튼해지므로 셋째 장소는 필요 없다", "틀리다. 과반 저장소는 건물을 나눠 두면 안 된다", "1대가 있는 건물이 꺼질 때만 버틴다. 어느 쪽이 꺼져도 버티려면 셋째 장소에 한 대가 있어야 한다"]', 3, '2대 건물이 꺼지면 1대만 남아 과반(2대)이 안 됩니다. 4대를 2대씩 나누면 과반이 3대라 **어느 쪽이 꺼져도** 멈춥니다. 더 나빠집니다. 건물이 둘이면 어떻게 나눠도 절반 이상이 한쪽에 있습니다. 그래서 셋째 장소가 필요하고, 그곳에는 아주 작은 한 대면 됩니다.

이것은 그림을 그릴 때 자주 빠뜨리는 곳입니다. "세 대" 라고만 적지 말고 **어디에** 세 대인지 적으세요.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1973 AND order_index = 2);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1973, 3, '멀리 있는 서버와 쓰기 시간', '서버가 5대입니다. 주 서버는 서울에 있고, 나머지 4대의 위치와 주 서버에서 오가는 시간은 이렇습니다. 서울 1대(1ms), 부산 1대(6ms), 도쿄 1대(32ms), 싱가포르 1대(70ms). 주 서버는 자신을 포함해 과반의 답이 모이면 확정합니다. 디스크에 쓰는 시간은 빼고 셈하세요.', '과반은 3대입니다. 주 서버 자신은 이미 가졌으니 빠른 순서로 2대의 답을 기다립니다.', NULL, NULL, '[]', 'fill', '["1ms", "6ms", "32ms", "70ms", "거의 그대로다", "두 배가 된다"]', NULL, '평소에는 서울(1ms)과 부산(6ms)의 답이면 되니 **6ms**, 부산이 꺼지면 다음으로 빠른 도쿄를 기다려 **32ms** 입니다. 싱가포르의 답은 처음부터 기다리지 않았으니 꺼져도 그대로입니다.

과반을 기다리는 시스템의 빠르기는 **가장 느린 서버가 아니라 과반째 서버**가 정합니다. 장애가 하나 난 날의 시간까지 셈해 두어야 약속한 응답 시간을 지킬 수 있습니다.', '[1, 2, 4]', '확정까지 약 {0}. 부산의 서버가 꺼지면 약 {1} 로 늘어난다. 싱가포르가 꺼지면 {2}', NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1973 AND order_index = 3);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1973, 4, '썼는지 안 썼는지 모른다', '설정을 바꾸는 쓰기를 보냈는데 답이 오기 전에 연결이 끊겼습니다. 과반으로 확정하는 저장소이니 틀린 값이 되지는 않습니다. 지금 이 쓰기에 대해 확실히 말할 수 있는 것은 무엇일까요?', '주 서버가 확정한 바로 다음에 연결이 끊겼을 수도 있고, 받기 전에 끊겼을 수도 있습니다.', NULL, NULL, '[]', 'choice', '["실패했다. 답을 받지 못한 쓰기는 저장소가 알아서 되돌리므로, 그냥 같은 쓰기를 처음부터 새로 보내면 언제나 안전하다", "확정됐거나 안 됐거나 둘 중 하나이고, 다시 읽어 봐야 안다", "성공했다. 보내기만 하면 과반이 결국 받아 준다", "절반의 서버에만 남아 앞으로도 계속 답이 갈린다"]', 1, '저장소가 틀리지 않는 것과 **내가 결과를 아는 것**은 다릅니다. 그래서 다시 읽어 확인하거나, "지금 12판일 때만 바꾸기" 처럼 두 번 보내도 괜찮은 모양으로 보냅니다. 그러면 처음 것이 이미 되었을 때 두 번째는 거절되어 알 수 있습니다.

- "1 더하기" 같은 쓰기를 그냥 다시 보내면 두 번 더해질 수 있습니다.
- 확정되지 않은 채 일부에만 남은 것은 나중에 확정되거나 버려집니다. 계속 갈려 있지는 않습니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1973 AND order_index = 4);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1973, 5, '모두가 기대는 저장소가 멈췄다', '앱 서버 200대가 요청마다 이 저장소에서 "어느 DB 로 갈까" 를 적은 표를 읽습니다. 이 표는 일주일에 몇 번 바뀝니다. 어느 날 저장소가 5분 동안 멈추자, DB 도 앱도 멀쩡한데 **서비스 전체**가 멈췄습니다. 그림을 어떻게 바꿔야 할까요?', '표가 5분 사이에 바뀔 일은 얼마나 될까요? 5분 전의 표는 얼마나 자주 틀릴까요?', NULL, NULL, '[]', 'choice', '["앱이 표를 메모리에 두고 바뀔 때만 알림을 받는다. 저장소가 멈추면 마지막 표로 계속 일하고, 틀린 곳으로 가면 그 DB 가 거절한다", "저장소의 서버를 3대에서 9대로 늘린다. 아홉 대가 한꺼번에 멈추는 일은 사실상 없으니 요청마다 읽어도 된다", "저장소를 없애고 표를 앱 코드에 적어 둔다. 바깥의 것에 기대지 않으니 어느 저장소가 멈춰도 앱은 언제나 스스로 답을 안다", "저장소가 멈추면 앱이 살아 있는 DB 가운데 아무 곳이나 골라 보내고, 저장소가 돌아온 뒤에 밤새 제자리로 옮겨 맞춘다"]', 0, '드물게 바뀌는 것을 요청마다 읽을 까닭이 없습니다. 마지막으로 안 답으로 버티면 저장소의 5분은 "5분 동안 **바꿀 수 없음**" 일 뿐입니다. 낡은 표로 틀린 DB 에 갈 수 있으니, 맡지 않은 DB 가 "저는 아닙니다" 라고 거절하는 것이 짝으로 필요합니다.

- 9대로 늘려도 설정 실수나 버그는 아홉 대를 함께 멈춥니다. 쓰기는 더 느려집니다.
- 코드에 적으면 DB 를 옮길 때마다 200대를 배포해야 합니다. 1년에 한 번 바뀐다면 나쁘지 않습니다.
- 아무 DB 나 고르면 데이터가 없는 곳에 쓰게 됩니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1973 AND order_index = 5);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1973, 6, '가까운 서버에서 읽기', '읽기가 많아져, 주 서버 대신 **가까운 서버**에서 설정을 읽게 했습니다. 가까운 서버는 주 서버보다 조금 늦을 수 있습니다. 다음 중 이렇게 읽으면 **안 되는** 때는 언제일까요?', '낡은 답을 읽고 한 행동을 나중에 되돌릴 수 있나요?', NULL, NULL, '[]', 'choice', '["화면 맨 위에 보여 줄 공지 문구를 1분마다 새로 읽을 때", "새 기능을 사용자 몇 % 에게 켤지 정한 숫자를 읽어 화면을 고를 때", "서버 목록을 읽어 상태판에 그릴 때", "\\"내가 아직 주 서버인가\\" 를 확인하고 결제를 처리하기 바로 전"]', 3, '낡은 답이 "네, 아직 주 서버입니다" 라고 하면 두 서버가 함께 결제를 처리합니다. **읽은 답을 근거로 되돌릴 수 없는 일을 할 때**는 과반을 확인한 새 답이 필요합니다. 읽은 다음 순간 바뀔 수도 있으니, 결제를 쓰는 곳에서 임기 번호를 확인해 거절하는 것까지 있어야 안전합니다.

- 나머지 셋은 몇 초 낡아도 다음에 읽을 때 저절로 맞춰집니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1973 AND order_index = 6);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1973, 7, '새 주 서버가 일을 시작하기까지', '작업을 나눠 주는 서버 셋 가운데 하나만 주 서버로 일합니다. 주 서버가 갑자기 꺼졌습니다. 둘이 함께 일하는 순간이 없도록, 새 주 서버는 뽑힌 뒤에도 옛 주 서버가 남긴 일을 확인하기 전에는 새 일을 나눠 주지 않습니다.', '저장소는 주 서버가 꺼진 것을 직접 볼 수 없습니다. 무엇이 끝나야 알 수 있을까요?', NULL, NULL, '[]', 'order', '["뽑힌 서버가 옛 주 서버가 나눠 주던 일의 상태를 읽는다", "주 서버의 자리에 걸린 시한이 새로 고쳐지지 않아 끝난다", "새 번호를 붙여 새 일을 나눠 주기 시작한다", "기다리던 두 서버가 자리를 잡으려 하고, 하나만 성공하며 번호가 오른다"]', NULL, '시한이 10초라면 적어도 그동안은 주 서버가 없습니다. 짧게 하면 빨리 넘어가지만 잠깐 느려진 것만으로도 자리를 잃습니다. 이 빈 시간에 **작업자들이 이미 받은 일을 계속하게** 두면 사용자는 거의 알아채지 못합니다.

번호는 죽지 않고 잠깐 멈췄다 깨어난 옛 주 서버의 말을 작업자가 거절하는 데 쓰입니다.', '[1, 3, 0, 2]', NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1973 AND order_index = 7);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1973, 8, '직접 만들까, 있는 것을 쓸까', '팀이 "서버 중 하나를 주인으로 뽑는" 기능이 필요합니다. 하루에 한 번 정산 작업을 맡을 서버를 정하는 데 씁니다. 서비스에는 이미 관계형 DB 가 있고 과반 저장소는 없습니다. 무엇이 가장 알맞을까요?', 'DB 가 멈추면 정산 작업도 어차피 못 합니다.', NULL, NULL, '[]', 'choice', '["과반 저장소를 새로 세 대 세운다. 주인 뽑기는 어려운 문제이니 처음부터 이런 일을 위해 만든 도구를 써야 한다", "DB 표 한 줄에 맡은 서버와 끝나는 시각을 조건부로 적어 자리를 잡는다", "서버끼리 서로 신호를 보내 번호가 가장 작은 서버가 맡는다", "모든 서버가 정산을 하고 결과가 많은 쪽을 고른다"]', 1, '"끝나는 시각이 지났거나 비어 있을 때만 내 이름을 적기" 를 한 문장으로 하면 하나만 성공합니다. 정산은 DB 없이는 할 수 없으니 DB 에 기대도 **새로 약해지는 곳이 없습니다**.

- 과반 저장소를 세우면 돌보고 백업하고 배울 것이 생깁니다. 하루에 한 번 하는 일로는 비쌉니다. 주인이 바뀌는 것을 1초 안에 수백 대가 알아야 한다면 그때 값을 합니다.
- 서로 신호를 보내는 방법은 네트워크가 갈라지면 양쪽에 하나씩 주인이 생깁니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1973 AND order_index = 8);
