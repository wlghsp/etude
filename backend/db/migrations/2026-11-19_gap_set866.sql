-- 세트 866. 여러 번 실행해도 안전하다 (NOT EXISTS 가드). 원본: scripts/content-gen 의 세트 정의(502~504 는 gen_pilot_sets.py, 그 밖은 new_sets/set866.py). 새 설치는 02_content_snapshot.sql. docs/specs/spec_pilot_gap_sets.md
INSERT INTO quest_set (id, title, description, sandbox_type, category)
SELECT 866, '파일 저장 1: 앱 서버를 거치지 않는 업로드, 비공개 파일 내주기, 끊긴 큰 업로드, 크기별 이미지', '사진·영상·문서 파일을 어디로, 어떤 길로 올리고 내려줄지 조건으로 판단합니다. 업로드가 앱 서버를 거치지 않게 하는 서명된 주소, 비공개 파일을 짧게만 내주기, 자주 끊기는 큰 업로드, 화면마다 다른 크기의 이미지, 1년 저장량 어림을 다룹니다.', 'quiz', '시스템 설계'
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest_set WHERE id = 866);
UPDATE quest_set SET display_order = 830, unit_id = (SELECT id FROM unit WHERE id = 88), icon = '🗂️' WHERE id = 866;
ALTER TABLE quest_set ADD COLUMN IF NOT EXISTS use_case VARCHAR(255) NULL;
UPDATE quest_set SET use_case = '사진·영상 업로드가 서버를 느리게 하거나 큰 파일이 자꾸 끊길 때, 저장소로 바로 올리고 나눠 올리는 길을 고를 수 있어요.' WHERE id = 866;

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 866, 1, '동영상 업로드가 몰리면 API 서버가 느려진다', '동영상(평균 300MB)을 올리면 앱 서버가 받아서 객체 저장소에 다시 올립니다. 업로드가 몰리는 저녁에는 앱 서버의 네트워크와 연결이 업로드에 묶여 다른 API 까지 느려집니다. 누가 어떤 파일을 올릴 수 있는지는 앱 서버가 정해야 합니다. 어떻게 바꿀까요?', '파일 내용이 앱 서버를 꼭 지나가야 할까요?', NULL, NULL, '[]', 'choice', '["앱 서버를 두 배로 늘려, 업로드가 몰리는 저녁에도 다른 API 까지 함께 버티게 한다", "앱 서버는 권한만 확인해 짧게 유효한 서명된 주소를 주고, 파일은 저장소로 바로 간다", "업로드를 받는 동안 다른 API 요청은 앱 서버가 잠시 거절한다", "저장소 쓰기 권한 키를 앱에 넣어 두고, 앱이 저장소에 바로 올린다"]', 1, '서명된 주소는 "이 파일 하나를, 이 시간 안에만 올려도 된다" 는 허락이라, 권한 확인은 앱 서버가 하고 무거운 파일 전송은 저장소가 직접 받습니다. 앱 서버는 작은 요청만 처리하니 다른 API 가 느려지지 않습니다. 서버를 늘리면 비용만 늘고 몰림이 더 크면 같은 일이 반복됩니다. 다른 API 를 거절하는 것은 문제를 키웁니다. 저장소 키를 앱에 넣으면 누구나 앱에서 키를 꺼내 아무 파일이나 올리고 지울 수 있습니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 866 AND order_index = 1);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 866, 2, '비공개 진료 기록 PDF 를 어떻게 내려줄까', '진료 기록 PDF 는 본인만 볼 수 있어야 합니다. 파일은 객체 저장소에 있고, 앱 서버는 로그인한 사용자가 그 파일의 주인인지 확인할 수 있습니다. 파일이 커서 앱 서버를 거쳐 내려주고 싶지는 않습니다. 어떻게 할까요?', '주소가 새어 나가도 오래 쓸 수 없어야 합니다.', NULL, NULL, '[]', 'choice', '["주인인지 확인한 뒤 몇 분만 유효한 서명된 내려받기 주소를 주고, 저장소는 비공개로 둔다", "저장소를 공개로 두고, 파일 이름을 아무도 짐작하지 못하게 아주 긴 무작위 문자열로 만들어 둔다", "저장소를 공개로 두고, 앱 화면에서만 본인 파일의 링크를 보여 준다", "서명된 주소를 1년 동안 유효하게 만들어 한 번 주면 다시 만들지 않는다"]', 0, '저장소는 비공개로 두고 주인 확인 뒤 짧게 유효한 서명된 주소를 주면, 파일은 저장소가 바로 내려주고 주소가 새어도 몇 분 뒤에는 쓸 수 없습니다. 공개 저장소의 긴 이름은 주소가 한 번 새면(메신저 공유, 브라우저 기록) 누구나 영원히 볼 수 있습니다. 화면에서만 숨기는 것도 같은 문제입니다. 1년짜리 서명 주소는 공개 주소와 거의 다르지 않습니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 866 AND order_index = 2);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 866, 3, '2GB 영상 업로드가 90% 에서 끊기면 처음부터 다시 올린다', '현장 직원이 휴대폰으로 2GB 영상을 올리는데, 이동 중이라 연결이 자주 끊깁니다. 지금은 한 번에 통째로 올려서, 90% 에서 끊기면 처음부터 다시 올립니다. 어떻게 바꿀까요?', '끊긴 곳부터 다시 할 수 있으려면 무엇이 필요할까요?', NULL, NULL, '[]', 'choice', '["타임아웃을 10분에서 1시간으로 늘려 끊기지 않게 한다", "영상을 올리기 전에 휴대폰에서 압축해 크기를 줄이고, 통째로 올리는 방식은 그대로 둔다", "끊기면 자동으로 처음부터 다시 올리도록 앱에 재시도를 세 번까지 넣고 알림을 띄운다", "파일을 조각으로 나눠 올리고, 끊기면 못 올린 조각만 다시 올린 뒤 저장소에서 합친다"]', 3, '나눠 올리기(멀티파트 업로드)는 조각마다 따로 올리고 확인하므로 끊겨도 받은 조각은 남고, 빠진 조각만 다시 보내면 됩니다. 조각을 여러 개 동시에 올려 빨라지기도 합니다. 타임아웃을 늘려도 연결이 끊기는 것은 막지 못합니다. 압축은 영상처럼 이미 압축된 파일에는 거의 효과가 없고, 처음부터 다시 올리는 재시도는 같은 2GB 를 몇 번이고 보냅니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 866 AND order_index = 3);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 866, 4, '목록 화면이 원본 사진 8MB 를 그대로 받는다', '상품 목록 화면은 사진을 가로 200픽셀로 작게 보여 주는데, 원본(평균 8MB)을 그대로 내려받아 모바일에서 목록이 몇 초씩 걸립니다. 상세 화면은 1080픽셀, 확대 보기는 원본이 필요합니다. 사진은 하루 1만 장 올라오고, 같은 사진은 수천 번 보입니다. 어떻게 할까요?', '같은 사진이 수천 번 보인다는 점을 보세요.', NULL, NULL, '[]', 'choice', '["요청이 올 때마다 원본을 읽어 그 자리에서 줄여 내려주고, 결과는 저장하지 않는다", "원본을 올릴 때부터 200픽셀로 줄여 저장하고 원본은 버린다", "200·1080 크기를 한 번 만들어 저장해 두고, 화면마다 맞는 크기를 내려준다", "브라우저가 받은 원본을 화면에서 200픽셀로 줄여 보이게 둔다"]', 2, '같은 사진이 수천 번 보이니 크기별 이미지를 한 번 만들어 저장(그리고 CDN 에 캐시)하면 줄이는 비용을 한 번만 치르고, 목록은 수십 KB 만 받습니다. 만드는 일은 업로드 때나 처음 요청 때 하고, 업로드 응답과 떼어 뒤에서 해도 됩니다. 요청마다 줄이면 수천 번 같은 계산을 합니다(만든 결과를 캐시한다면 첫 요청 때 만드는 것과 같아짐). 원본을 버리면 상세·확대 화면이 깨지고, 브라우저에서 줄여도 8MB 는 그대로 받습니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 866 AND order_index = 4);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 866, 5, '1년 사진 저장량 어림하기', '하루 **100,000장**의 사진이 올라오고, 원본은 평균 **2MB** 입니다. 크기별 이미지까지 합치면 원본의 **1.5배**를 씁니다. 1년(365일) 동안 쌓이는 양은 약 몇 TB 일까요? (1TB = 1,000,000MB)', '하루 양을 구하고 365 를 곱합니다.', NULL, NULL, '[]', 'fill', '["109.5", "73", "0.3", "109500"]', NULL, '100,000 × 2MB × 1.5 = 300,000MB(하루 0.3TB), 365일이면 약 109.5TB 입니다. 73 은 크기별 이미지를 뺀 값, 0.3 은 하루 양, 109500 은 단위를 GB 로 잘못 바꾼 값입니다.', '[0]', '약 {0} TB', NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 866 AND order_index = 5);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 866, 6, '서명된 주소로 사진을 올리는 흐름', '1번처럼 앱 서버를 거치지 않고 사진을 올립니다. 일어나는 순서대로 놓으세요.', '저장소는 서명된 주소가 있어야 받아 줍니다.', NULL, NULL, '[]', 'order', '["앱이 그 주소로 저장소에 파일을 바로 올린다", "앱 서버가 권한을 확인하고 서명된 업로드 주소를 만들어 준다", "앱이 앱 서버에 \\"이 사진을 올리겠다\\" 고 요청한다", "앱이 업로드 완료를 알리면 앱 서버가 파일 키를 DB 에 기록한다"]', NULL, '요청이 있어야 앱 서버가 권한을 확인해 주소를 만들고, 주소가 있어야 저장소에 올릴 수 있습니다. 파일 키는 업로드가 끝났다는 알림을 받은 뒤에 기록해야, 올리다 실패한 파일을 가리키는 기록이 생기지 않습니다.', '[2, 1, 0, 3]', NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 866 AND order_index = 6);
