-- 세트 1958. 여러 번 실행해도 안전하다 (NOT EXISTS 가드). 원본: scripts/content-gen 의 세트 정의(502~504 는 gen_pilot_sets.py, 그 밖은 new_sets/set1958.py). 새 설치는 02_content_snapshot.sql. docs/specs/spec_pilot_gap_sets.md
INSERT INTO quest_set (id, title, description, sandbox_type, category)
SELECT 1958, '설계 한 판: 올린 지 5분 안에 어떤 화면에서나 볼 수 있는 동영상 서비스', '강의 영상을 올리고 보는 서비스를 끝까지 설계합니다. 보는 일은 파일을 내보내는 일일 뿐인데, 왜 이 서비스는 비쌀까요? 여덟 문제가 같은 숫자를 이어 씁니다.', 'quiz', '시스템 설계'
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest_set WHERE id = 1958);
UPDATE quest_set SET display_order = 0, unit_id = (SELECT id FROM unit WHERE id = 256), icon = '🎬' WHERE id = 1958;
ALTER TABLE quest_set ADD COLUMN IF NOT EXISTS use_case VARCHAR(255) NULL;
UPDATE quest_set SET use_case = '큰 파일을 다루는 서비스에서 계산하는 일, 저장하는 일, 내보내는 일 가운데 어디에 돈이 드는지 짚을 수 있어요.' WHERE id = 1958;

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1958, 1, '어디에 돈이 들까', '**동영상 서비스** · 하루에 10분짜리 영상 5만 개가 올라옵니다. 붐빌 때 100만 명이 한꺼번에 보고, 한 사람이 보는 화질은 평균 5Mbps 입니다.

붐빌 때 1초에 내보내는 양과, 영상 하나를 5Mbps 로 저장할 때의 크기를 셈하세요. 8비트가 1바이트입니다.', '100만 명 × 5Mbps 입니다. 1,000Mbps = 1Gbps, 1,000Gbps = 1Tbps. 크기는 5Mbps × 600초를 8로 나눕니다.', NULL, NULL, '[]', 'fill', '["5Gbps", "5Tbps", "375MB", "3GB", "영상을 내보내는", "영상 정보를 저장하는"]', NULL, '100만 × 5Mbps = 5,000,000Mbps = **5Tbps** 입니다. 10Gbps 를 내보내는 서버 500대가 줄곧 가득 차 있어야 합니다. 영상 하나는 5 × 600 ÷ 8 = **375MB** 이고, 하루에 약 19TB 가 쌓입니다.

저장은 한 번이지만 내보내기는 **볼 때마다** 다시 일어납니다. 그래서 뒤의 결정은 거의 모두 "어떻게 덜, 가까이에서 내보낼까" 로 모입니다.', '[1, 2, 4]', '내보내기는 1초에 {0}, 영상 하나는 약 {1}. 그래서 이 서비스의 값은 대부분 {2} 데서 생긴다.', NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1958 AND order_index = 1);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1958, 2, '변환을 5분 안에 끝내려면', '**동영상 서비스** · 하루에 10분짜리 영상 5만 개가 올라옵니다. 붐빌 때 100만 명이 한꺼번에 보고, 한 사람이 보는 화질은 평균 5Mbps 입니다.

올라온 영상을 1080p, 720p, 480p 로 바꿉니다. 서버 하나가 10분짜리를 한 화질로 바꾸는 데 10분이 걸립니다. 약속은 "올린 지 **5분** 안에 볼 수 있다" 입니다. 1시간짜리 강의도 같은 약속을 지키려면 어떻게 할까요?', '1시간짜리를 한 서버가 바꾸면 화질마다 1시간입니다. 이 일을 쪼갤 수 있나요?', NULL, NULL, '[]', 'choice', '["영상을 1분짜리 조각으로 잘라 여러 서버가 나눠 바꾸고, 다 되면 목록 파일로 잇는다", "성능이 열두 배 좋은 서버를 사서, 영상 하나를 한 대가 처음부터 끝까지 빠르게 바꾸게 한다", "사용자에게 1시간짜리는 1시간 뒤에 볼 수 있다고 안내한다", "화질마다 서버를 한 대씩 맡겨 세 화질을 동시에 바꾼다"]', 0, '60조각 × 세 화질 = 180개의 1분짜리 일입니다. 서버 60대가 나눠 하면 한 대가 세 개, 약 3분입니다. 조각이 작으면 **덤**이 둘 생깁니다. 하나가 실패하면 그 1분만 다시 하면 되고, 다 끝나기 전에 앞부분부터 보여 줄 수도 있습니다.

- 열두 배 빠른 한 대는 없거나 몹시 비싸고, 두 시간짜리가 오면 다시 모자랍니다.
- 화질로만 나누면 가장 느린 화질 하나가 여전히 1시간입니다. 영상이 모두 5분 이하라면 이 정도로 충분합니다.

총 계산량은 그대로입니다. 쪼개기는 일을 줄이는 것이 아니라 **기다림을 줄이는** 방법입니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1958 AND order_index = 2);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1958, 3, '지하철에서 끊기지 않게', '**동영상 서비스** · 하루에 10분짜리 영상 5만 개가 올라옵니다. 붐빌 때 100만 명이 한꺼번에 보고, 한 사람이 보는 화질은 평균 5Mbps 입니다.

사용자는 지하철에서 신호가 강했다 약해졌다 합니다. 화질을 미리 고르게 하면 터널에서 멈춥니다. 어떻게 만들어 두면 보는 도중에도 화질을 바꿀 수 있을까요?', '영상이 통째로 하나의 파일이면, 5분 12초에 다른 화질로 갈아탈 수 있을까요?', NULL, NULL, '[]', 'choice', '["서버가 사용자마다 신호를 재서, 그 자리에서 알맞은 화질로 영상을 다시 바꿔 보낸다", "가장 낮은 화질 하나만 만들어 누구나 끊기지 않게 한다", "앱이 처음 켤 때 신호를 한 번 재서 그 영상의 화질을 정한다", "화질마다 4초짜리 조각으로 잘라 두고, 앱이 조각마다 어느 화질을 받을지 고른다"]', 3, '조각이 4초마다 끊겨 있으니 앱은 4초마다 "방금 받는 데 얼마나 걸렸나" 를 보고 다음 조각의 화질을 고릅니다. 서버는 **파일을 내보내기만** 합니다. 고르는 일이 앱에 있으니 사용자가 늘어도 서버가 할 판단은 늘지 않고, 조각은 평범한 파일이라 CDN 이 그대로 담아 둡니다.

- 사용자마다 다시 바꾸면 100만 명에게 100만 번 변환합니다. 게다가 저마다 다른 결과라 캐시할 수 없습니다. 한 명이 보는 화상 회의라면 비슷하게 합니다.
- 켤 때 한 번 정하면 터널에서 멈춥니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1958 AND order_index = 3);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1958, 4, 'CDN 이 해 주지 않는 것', '**동영상 서비스** · 하루에 10분짜리 영상 5만 개가 올라옵니다. 붐빌 때 100만 명이 한꺼번에 보고, 한 사람이 보는 화질은 평균 5Mbps 입니다.

모든 조각을 CDN 으로 내보냅니다. 그런데 원본 저장소가 여전히 1초에 500Gbps 를 내보내고 있습니다. 캐시에서 나가는 비율은 90% 입니다. 자세히 보니 하루에 몇 번밖에 안 보는 오래된 강의가 수백만 개였습니다. 가장 알맞은 생각은 무엇일까요?', '하루에 세 번 보는 영상을 전국 수십 곳의 CDN 지점이 담아 두면 캐시에서 몇 번 나갈까요?', NULL, NULL, '[]', 'choice', '["CDN 의 보관 시간을 1년으로 늘리면 오래된 강의도 모두 캐시에서 나간다", "CDN 회사를 하나 더 써서 두 곳에 나눠 담으면, 담을 자리가 두 배가 되어 적중률이 오른다", "드문 영상은 지점마다 담겨도 쓸 일이 없다. 지점들이 공통으로 묻는 중간 캐시를 한 겹 둔다", "원본 저장소를 더 빠른 디스크로 바꾸면 내보내는 양이 준다"]', 2, '드문 영상은 부산에서 한 번, 광주에서 한 번 봅니다. 지점마다 처음 보는 것이라 모두 원본까지 옵니다. 지점과 원본 사이에 **함께 쓰는 중간 캐시**를 두면 부산이 가져온 것을 광주가 씁니다.

- 보관 시간을 늘려도 지점의 디스크는 정해져 있어, 드문 영상은 인기 있는 것에 밀려 먼저 지워집니다.
- CDN 을 둘로 나누면 한쪽이 가져온 것을 다른 쪽이 몰라 적중률은 오히려 **내려갑니다**. 한 CDN 이 멈출 때를 대비하려는 것이라면 맞는 선택입니다.
- 빠른 디스크는 응답을 당길 뿐 내보내는 양은 그대로입니다.

적중률 90% 는 좋아 보이지만 5Tbps 의 10% 는 500Gbps 입니다. **비율이 아니라 남은 양**을 보세요.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1958 AND order_index = 4);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1958, 5, '모든 영상을 모든 화질로?', '**동영상 서비스** · 하루에 10분짜리 영상 5만 개가 올라옵니다. 붐빌 때 100만 명이 한꺼번에 보고, 한 사람이 보는 화질은 평균 5Mbps 입니다.

1080p(5Mbps), 720p(2.5Mbps), 480p(1Mbps) 세 벌을 모두 저장하니 하루 약 32TB, 해마다 약 12PB 가 늘어납니다. 통계를 보니 올라온 영상의 80% 는 한 달 뒤부터 거의 아무도 보지 않습니다. 저장 값을 줄이면서 사용자의 불편은 적게 하려면 어떻게 할까요?', '다시 만들 수 있는 것은 무엇이고, 한 번 지우면 끝인 것은 무엇인가요?', NULL, NULL, '[]', 'choice', '["오래 안 본 영상은 크기가 큰 원본과 1080p 를 지우고 가장 작은 480p 만 남긴다", "원본은 싼 저장소에 두고 잘 안 보는 화질만 지웠다가, 누가 찾으면 다시 만든다", "한 달이 지난 영상은 모두 지우고 올린 사람에게 알린다", "모든 영상을 720p 하나로만 저장한다"]', 1, '변환본은 원본에서 **언제든 다시 만들 수 있는** 데이터입니다. 자주 보면 두고, 안 보면 지우고, 찾으면 다시 만듭니다. 그사이에는 남겨 둔 화질 하나로 보여 주면 됩니다. 원본은 지우면 끝이니 느리고 싼 저장소로 옮겨 둡니다.

- 원본을 지우면 앞으로 더 좋은 화질이나 새 형식이 나와도 480p 에서 만들 수밖에 없습니다.
- 720p 하나만 두면 저장은 줄지만, 신호가 약한 사람은 끊기고 큰 화면은 흐립니다.

이 판단은 **저장하는 값과 다시 계산하는 값**을 견주는 일입니다. 썸네일, 보고서, 검색 색인에서도 같은 질문을 합니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1958 AND order_index = 5);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1958, 6, '조회 수를 어떻게 셀까', '**동영상 서비스** · 하루에 10분짜리 영상 5만 개가 올라옵니다. 붐빌 때 100만 명이 한꺼번에 보고, 한 사람이 보는 화질은 평균 5Mbps 입니다.

인기 영상 하나를 1초에 2만 명이 켭니다. 켤 때마다 `UPDATE video SET views = views + 1` 을 하자 그 영상 한 줄에서 모두가 줄을 섭니다. 조회 수는 1분 늦어도 되고, 서버가 갑자기 꺼질 때 몇 초치(수천 건)를 잃어도 됩니다. 어떻게 할까요?', '2만 명이 저마다 1씩 더하는 대신, 누군가 2만을 한 번에 더할 수는 없을까요?', NULL, NULL, '[]', 'choice', '["서버마다 메모리에서 세다가 몇 초마다 모은 수를 한 번에 더한다", "조회 수 열에 색인을 만들어 고치는 속도를 높인다", "조회 수를 고칠 때마다 다른 서버들의 동의를 얻어 정확하게 맞춘다", "DB 를 영상 번호로 여러 대에 나눠 저장한다"]', 0, '서버 50대가 5초마다 한 번씩 더하면 1초에 2만 번이 **10번**이 됩니다. 서버 한 대가 갑자기 꺼지면 그 서버가 모은 5초치, 약 2,000건을 잃습니다. 처음에 정한 조건 안입니다.

- 색인은 줄을 **찾는** 일을 돕지, 같은 줄을 차례대로 고치는 일을 돕지 않습니다. 오히려 고칠 것이 하나 늘어납니다.
- DB 를 나눠도 인기 영상 **한 줄**은 한 대에 있습니다.

이 수로 돈을 나눠 준다면(광고 수익) 이야기가 달라집니다. 그때는 켠 기록을 하나하나 남기고 나중에 셉니다. 화면에 보여 주는 수와 정산하는 수는 **다른 숫자**여도 됩니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1958 AND order_index = 6);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1958, 7, '올린 영상이 보이기까지', '**동영상 서비스** · 하루에 10분짜리 영상 5만 개가 올라옵니다. 붐빌 때 100만 명이 한꺼번에 보고, 한 사람이 보는 화질은 평균 5Mbps 입니다.

올리는 큰 파일은 앱 서버를 지나지 않습니다. 변환은 큐로 나누고, 모든 조각이 모인 다음에야 사용자에게 보입니다.', '화면에 보이는 상태("공개됨")는 가장 마지막에 바뀌어야 합니다.', NULL, NULL, '[]', 'order', '["서버 여러 대가 조각을 하나씩 꺼내 화질마다 바꾼다", "앱이 받은 주소로 객체 저장소에 원본을 바로 올린다", "영상의 상태를 \\"볼 수 있음\\" 으로 바꾼다", "올라온 것을 알고 1분짜리 조각으로 잘라 일을 큐에 넣는다", "조각이 모두 있는지 확인하고 화질별 목록 파일을 만든다", "앱이 서버에서 올릴 주소와 영상 번호를 받는다"]', NULL, '"모두 있는지 확인" 이 없으면 58번째 조각이 실패한 영상이 공개되어, 58분에서 멈춥니다. 조각 하나하나는 다시 해도 결과가 같으니(같은 이름으로 덮어씀) 실패하면 그것만 큐에 다시 넣습니다.', '[5, 1, 3, 0, 4, 2]', NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1958 AND order_index = 7);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1958, 8, '같은 시각에 100만 명이 여는 공개 강의', '**동영상 서비스** · 하루에 10분짜리 영상 5만 개가 올라옵니다. 붐빌 때 100만 명이 한꺼번에 보고, 한 사람이 보는 화질은 평균 5Mbps 입니다.

저녁 8시 정각에 새 강의가 공개되고 100만 명이 동시에 재생을 누릅니다. 이 영상의 첫 조각은 아직 **어느 CDN 지점에도 없습니다**. 8시 00분 01초에 원본 저장소에서 벌어질 일과 준비로 맞는 것은 무엇일까요?', '지점 하나에서 첫 조각을 1만 명이 거의 동시에 찾으면, 원본에는 몇 번 물을까요?', NULL, NULL, '[]', 'choice', '["CDN 이 있으니 원본에는 아무 일도 없다. 따로 준비할 것은 없다", "원본이 느려진다. 100만 명이 한꺼번에 오지 않도록, 첫 화면에서 순번을 주고 최대 한 시간까지 나눠 들어오게 한다", "첫 조각을 찾는 요청이 한꺼번에 원본으로 몰린다. 미리 지점에 담아 두고, 같은 조각을 찾는 요청은 하나로 합친다", "변환 서버가 느려진다. 8시 전에 변환 서버를 열 배로 늘려 둔다"]', 2, 'CDN 은 **한 번 가져온 것**만 가지고 있습니다. 처음 1초에는 모두가 "없음" 을 만나 원본으로 갑니다. 공개 시각을 아는 영상이니 첫 몇 분치를 미리 담아 두고(예열), 지점마다 같은 조각은 한 번만 가져오게 합니다.

- "CDN 이 있으니 괜찮다" 가 이 사고의 흔한 원인입니다. 어제까지 본 영상이라면 맞는 말입니다.
- 변환은 공개 전에 이미 끝났습니다.
- 한 시간을 기다리게 하면 원본은 지키지만 정각 공개라는 약속이 깨집니다.

캐시가 있는 설계에서는 늘 물어보세요. "**비어 있을 때 한꺼번에 오면?**"', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1958 AND order_index = 8);
