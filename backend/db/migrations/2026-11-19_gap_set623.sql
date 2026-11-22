-- 세트 623. 여러 번 실행해도 안전하다 (NOT EXISTS 가드). 원본: 02_quest_set.sql, 03_quest_set623.sql, 05·06·08. docs/specs/spec_pilot_gap_sets.md
INSERT INTO quest_set (id, title, description, sandbox_type, category)
SELECT 623, '복제와 이레이저 코딩 비교: 사용 가능 용량 계산, 허용 장애 수, 복구 부하', 'Ceph 풀은 데이터를 지키는 방법으로 복제(여러 복사본)나 이레이저 코딩(EC, 데이터 조각과 패리티 조각)을 씁니다. 같은 물리 용량에서 사용할 수 있는 용량, 견딜 수 있는 장애 수, 복구 때의 부하가 서로 다릅니다. 원시 용량에서 사용 가능 용량을 계산하고, 프로파일 출력에서 k·m 을 읽고, 프로파일을 만드는 명령을 적고, 어떤 상황에 어느 방식이 맞는지 정리합니다. 용량 계산은 쉘로 실제로 하고 Ceph 출력은 샘플로 읽습니다.', 'linux', '스토리지'
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest_set WHERE id = 623);
UPDATE quest_set SET display_order = 883, unit_id = (SELECT id FROM unit WHERE id = 21), icon = '🧮' WHERE id = 623;

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 623, 1, '3복제의 사용 가능 용량', '`/tmp/raw_tib.txt` 에는 Ceph 클러스터의 **원시 용량(TiB)** 이 있습니다. 풀을 **3복제**로 만들면 사용자 데이터 1 TiB 마다 3 TiB 를 씁니다. 사용할 수 있는 용량(TiB)을 **정수**로 계산해 `/tmp/usable_rep.txt` 에 저장하세요. (이론값, 여유 공간 제외)', '원시 용량을 복사본 수로 나눕니다.', 'cat /tmp/raw_tib.txt
echo $(( $(cat /tmp/raw_tib.txt) / 3 )) > /tmp/usable_rep.txt
cat /tmp/usable_rep.txt

# 120 / 3 = 40 TiB. 실제로는 nearfull(85%) 이전에 정리해야 하므로 더 적게 잡는다', '["sh", "-c", "rm -f /tmp/*.txt /tmp/*.log\\necho 120 > /tmp/raw_tib.txt\\ncat > /tmp/ec_profile.log <<''EOF''\\ncrush-failure-domain=host\\nk=4\\nm=2\\nplugin=jerasure\\ntechnique=reed_sol_van\\nEOF\\ntrue"]', '["sh", "-c", "( [ \\"$(tr -d \\" \\\\n\\" < /tmp/usable_rep.txt)\\" = 40 ] )"]', 'terminal', NULL, NULL, NULL, NULL, NULL, '[{"label": "저장한 값이 맞다", "cmd": ["sh", "-c", "[ \\"$(tr -d \\" \\\\n\\" < /tmp/usable_rep.txt)\\" = 40 ]"]}]', '[{"title": "Ceph 이레이저 코드 풀", "url": "https://docs.ceph.com/en/latest/rados/operations/erasure-code/"}, {"title": "Ceph 풀 개념", "url": "https://docs.ceph.com/en/latest/rados/operations/pools/"}]'
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 623 AND order_index = 1);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 623, 2, '이레이저 코딩의 사용 가능 용량', '같은 원시 용량(`/tmp/raw_tib.txt`)에서 **이레이저 코딩 k=4, m=2** 프로파일을 쓰면, 데이터 4조각에 패리티 2조각을 더해 총 6조각을 저장합니다. 사용할 수 있는 용량(TiB)은 원시 용량 × k ÷ (k+m) 입니다. **정수**로 계산해 `/tmp/usable_ec.txt` 에 저장하세요.', 'k/(k+m) 비율을 원시 용량에 곱합니다.', 'echo $(( $(cat /tmp/raw_tib.txt) * 4 / 6 )) > /tmp/usable_ec.txt
cat /tmp/usable_ec.txt

# 120 * 4 / 6 = 80 TiB 로 3복제(40 TiB)의 두 배다. 대신 장애·쓰기 성능과 복구 부하의 대가가 있다', '["sh", "-c", "rm -f /tmp/*.txt /tmp/*.log\\necho 120 > /tmp/raw_tib.txt\\ncat > /tmp/ec_profile.log <<''EOF''\\ncrush-failure-domain=host\\nk=4\\nm=2\\nplugin=jerasure\\ntechnique=reed_sol_van\\nEOF\\ntrue"]', '["sh", "-c", "( [ \\"$(tr -d \\" \\\\n\\" < /tmp/usable_ec.txt)\\" = 80 ] )"]', 'terminal', NULL, NULL, NULL, NULL, NULL, '[{"label": "저장한 값이 맞다", "cmd": ["sh", "-c", "[ \\"$(tr -d \\" \\\\n\\" < /tmp/usable_ec.txt)\\" = 80 ]"]}]', '[{"title": "Ceph 이레이저 코드 풀", "url": "https://docs.ceph.com/en/latest/rados/operations/erasure-code/"}, {"title": "Ceph 풀 개념", "url": "https://docs.ceph.com/en/latest/rados/operations/pools/"}]'
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 623 AND order_index = 2);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 623, 3, '프로파일에서 m 읽기', '`/tmp/ec_profile.log` 는 `ceph osd erasure-code-profile get` 의 출력입니다. `k` 는 데이터 조각 수, `m` 은 패리티 조각 수이며 **m 개까지의 조각 손실을 견딥니다**. **m 값**을 숫자만 `/tmp/m.txt` 에 저장하세요.', '`m=` 로 시작하는 줄입니다. 이름이 `k` 와 `m` 인 줄을 혼동하지 마세요.', 'cat /tmp/ec_profile.log
grep ''^m='' /tmp/ec_profile.log | cut -d= -f2 > /tmp/m.txt
cat /tmp/m.txt

# 장애 도메인이 host 이므로 호스트 2대가 동시에 죽어도 데이터는 유지된다. 이 프로파일은 최소 6대의 호스트(k+m)가 필요하다. 다만 데이터가 유지된다는 것이지 I/O 가 계속된다는 뜻은 아니다(기본 min_size 는 k+1 이라 2대 장애 때 I/O 가 멈출 수 있다)', '["sh", "-c", "rm -f /tmp/*.txt /tmp/*.log\\necho 120 > /tmp/raw_tib.txt\\ncat > /tmp/ec_profile.log <<''EOF''\\ncrush-failure-domain=host\\nk=4\\nm=2\\nplugin=jerasure\\ntechnique=reed_sol_van\\nEOF\\ntrue"]', '["sh", "-c", "( [ \\"$(tr -d \\" \\\\n\\" < /tmp/m.txt)\\" = 2 ] )"]', 'terminal', NULL, NULL, NULL, NULL, NULL, '[{"label": "저장한 값이 맞다", "cmd": ["sh", "-c", "[ \\"$(tr -d \\" \\\\n\\" < /tmp/m.txt)\\" = 2 ]"]}]', '[{"title": "Ceph 이레이저 코드 풀", "url": "https://docs.ceph.com/en/latest/rados/operations/erasure-code/"}, {"title": "Ceph 풀 개념", "url": "https://docs.ceph.com/en/latest/rados/operations/pools/"}]'
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 623 AND order_index = 3);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 623, 4, '필요한 최소 호스트 수', '같은 프로파일의 장애 도메인이 `host` 이므로 **k+m 개의 서로 다른 호스트**가 있어야 합니다. 프로파일 파일에서 `k` 와 `m` 을 읽어 **필요한 최소 호스트 수**를 `/tmp/min_hosts.txt` 에 저장하세요. (숫자만)', '두 값을 모두 읽어 더합니다. 쉘 산술을 쓸 수 있습니다.', 'k=$(grep ''^k='' /tmp/ec_profile.log | cut -d= -f2)
m=$(grep ''^m='' /tmp/ec_profile.log | cut -d= -f2)
echo $(( k + m )) > /tmp/min_hosts.txt
cat /tmp/min_hosts.txt

# 호스트가 5대뿐이면 이 풀에는 6조각을 서로 다른 호스트에 둘 수 없어 PG 가 만들어지지 않는다', '["sh", "-c", "rm -f /tmp/*.txt /tmp/*.log\\necho 120 > /tmp/raw_tib.txt\\ncat > /tmp/ec_profile.log <<''EOF''\\ncrush-failure-domain=host\\nk=4\\nm=2\\nplugin=jerasure\\ntechnique=reed_sol_van\\nEOF\\ntrue"]', '["sh", "-c", "( [ \\"$(tr -d \\" \\\\n\\" < /tmp/min_hosts.txt)\\" = 6 ] )"]', 'terminal', NULL, NULL, NULL, NULL, NULL, '[{"label": "저장한 값이 맞다", "cmd": ["sh", "-c", "[ \\"$(tr -d \\" \\\\n\\" < /tmp/min_hosts.txt)\\" = 6 ]"]}]', '[{"title": "Ceph 이레이저 코드 풀", "url": "https://docs.ceph.com/en/latest/rados/operations/erasure-code/"}, {"title": "Ceph 풀 개념", "url": "https://docs.ceph.com/en/latest/rados/operations/pools/"}]'
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 623 AND order_index = 4);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 623, 5, '프로파일 만들기', '이름이 `ec42` 이고 **k=4, m=2** 인 이레이저 코드 프로파일을 만드는 `ceph` 명령 한 줄을 `/tmp/ec_cmd.txt` 에 적으세요. (실행하지 않습니다)', '`ceph osd erasure-code-profile` 의 하위 명령으로 이름과 `키=값` 들을 줍니다.', 'echo ''ceph osd erasure-code-profile set ec42 k=4 m=2'' > /tmp/ec_cmd.txt
cat /tmp/ec_cmd.txt

# 프로파일은 풀을 만들 때 고정되어 나중에 바꿀 수 없다. crush-failure-domain=host 는 기본값이다. 풀 생성: ceph osd pool create 풀이름 erasure ec42', '["sh", "-c", "rm -f /tmp/*.txt /tmp/*.log\\necho 120 > /tmp/raw_tib.txt\\ncat > /tmp/ec_profile.log <<''EOF''\\ncrush-failure-domain=host\\nk=4\\nm=2\\nplugin=jerasure\\ntechnique=reed_sol_van\\nEOF\\ntrue"]', '["sh", "-c", "( sed -e '':a'' -e ''/\\\\\\\\$/N; s/\\\\\\\\\\\\n[[:space:]]*//; ta'' /tmp/ec_cmd.txt > /tmp/ec_cmd.txt.j 2>/dev/null; grep -E \\"^[[:space:]]*(sudo )?ceph osd erasure-code-profile set ec42( |$)\\" /tmp/ec_cmd.txt.j | grep -E \\"(^|[[:space:]])[''\\\\\\\\\\\\\\"]?k=4[''\\\\\\\\\\\\\\"]?([[:space:]]|$)\\" | grep -Eq \\"(^|[[:space:]])[''\\\\\\\\\\\\\\"]?m=2[''\\\\\\\\\\\\\\"]?([[:space:]]|$)\\" )"]', 'terminal', NULL, NULL, NULL, NULL, NULL, '[{"label": "프로파일을 k=4, m=2 로 만든다", "cmd": ["sh", "-c", "sed -e '':a'' -e ''/\\\\\\\\$/N; s/\\\\\\\\\\\\n[[:space:]]*//; ta'' /tmp/ec_cmd.txt > /tmp/ec_cmd.txt.j 2>/dev/null; grep -E \\"^[[:space:]]*(sudo )?ceph osd erasure-code-profile set ec42( |$)\\" /tmp/ec_cmd.txt.j | grep -E \\"(^|[[:space:]])[''\\\\\\\\\\\\\\"]?k=4[''\\\\\\\\\\\\\\"]?([[:space:]]|$)\\" | grep -Eq \\"(^|[[:space:]])[''\\\\\\\\\\\\\\"]?m=2[''\\\\\\\\\\\\\\"]?([[:space:]]|$)\\""]}]', '[{"title": "Ceph 이레이저 코드 풀", "url": "https://docs.ceph.com/en/latest/rados/operations/erasure-code/"}, {"title": "Ceph 풀 개념", "url": "https://docs.ceph.com/en/latest/rados/operations/pools/"}]'
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 623 AND order_index = 5);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 623, 6, '복제를 쓸 때', '3복제와 이레이저 코딩 중 **작은 임의 쓰기가 많은 VM 디스크(RBD)** 풀에 일반적으로 더 알맞은 것은?', '이레이저 코딩은 쓰기 때 조각을 다시 계산해야 합니다.', NULL, NULL, '[]', 'choice', '["이레이저 코딩: 용량 효율이 높아서 항상 더 빠르다", "복제: 쓰기 경로가 단순해 작은 쓰기에 유리하다", "둘은 어떤 쓰기 패턴에서도 성능이 완전히 같다", "이레이저 코딩만 RBD 디스크를 지원하고 복제는 못 쓴다"]', 1, '복제는 쓰기를 여러 OSD 에 그대로 복사하므로 작은 쓰기와 지연 민감한 워크로드에 유리합니다. EC 는 용량 효율이 좋지만 쓰기 시 조각 재계산과 CPU 비용이 있고 RBD 에서는 별도 설정(overwrites)이 필요합니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 623 AND order_index = 6);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 623, 7, '복구 부하', 'OSD 하나가 죽어 데이터를 복구할 때, 이레이저 코딩이 3복제보다 부담이 큰 이유는?', '잃은 조각 하나를 다시 만들려면 남은 조각이 필요합니다.', NULL, NULL, '[]', 'choice', '["잃은 조각을 계산하려 k 개를 읽어 부하가 크다", "남은 복제본 하나를 복사하기만 하면 되기 때문이다", "이레이저 코딩은 복구 자체가 원리상 불가능하기 때문이다", "복구하는 동안 모든 클라이언트 접속이 반드시 끊기기 때문이다"]', 0, '3복제는 남은 복사본 하나를 그대로 복사하면 되지만, EC 는 k 개 조각을 읽어 잃은 조각을 계산해야 하므로 읽기 트래픽과 CPU 가 늘어납니다. 큰 클러스터에서 복구 시간과 영향을 계획할 때 고려합니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 623 AND order_index = 7);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 623, 8, 'EC 에 알맞은 용도', '다음 중 이레이저 코딩 풀이 가장 알맞은 용도는?', '대용량으로 오래 보관하고 가끔 읽는 데이터를 생각해 보세요.', NULL, NULL, '[]', 'choice', '["데이터베이스의 REDO 로그처럼 매우 잦은 작은 쓰기", "부팅 디스크에서 일어나는 작은 임의 쓰기 작업", "응답 지연이 가장 중요한 고성능 캐시 계층", "백업·아카이브처럼 크고 덜 바뀌는 오브젝트 데이터"]', 3, 'EC 는 용량 효율이 중요하고 쓰기가 적은 대용량 보관 데이터(오브젝트, 백업, 아카이브)에 잘 맞습니다. 지연에 민감하거나 작은 쓰기가 많은 워크로드는 복제를 씁니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 623 AND order_index = 8);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 623, 9, 'EC 프로파일 하위 명령', '프로파일을 **만드는** 하위 명령을 채우세요.', '값을 설정한다는 뜻입니다. `get` 은 조회, `ls` 는 목록입니다.', NULL, NULL, '[]', 'fill', '["set", "get", "ls", "rm"]', NULL, '`set` 은 프로파일을 만들거나 정의합니다. `get` 은 조회, `ls` 는 목록, `rm` 은 삭제입니다.', '[0]', 'ceph osd erasure-code-profile {0} ec42 k=4 m=2', NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 623 AND order_index = 9);
