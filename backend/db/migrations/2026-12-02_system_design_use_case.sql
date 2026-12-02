-- 시스템 설계 세트 14개에 "이걸 배우면" 한 줄을 넣는다 (docs/specs/spec_set_use_case.md, 비공개 분야는 공개할 때 채운다). 2026-12-02 시스템 설계 공개 준비.
-- 문구의 원본은 각 세트 원본 scripts/content-gen/new_sets/setNNN.py 의 b.use_case 다. 같은 SQL 을 다시 실행해도 결과가 같다.
UPDATE quest_set SET use_case = '새 기능의 트래픽을 물어 올 때, 초당 요청 수·피크·저장량·대역폭을 어림해 서버와 디스크가 얼마나 필요할지 바로 말할 수 있어요.' WHERE id = 774;
UPDATE quest_set SET use_case = '서버를 늘려도 빨라지지 않을 때, 어림 계산으로 가장 먼저 막히는 자원을 짚고 동시에 몇 건이 붙잡혀 있는지 셈할 수 있어요.' WHERE id = 775;
UPDATE quest_set SET use_case = '느린 조회에 캐시를 붙이자는 말이 나올 때, 어디에 두고 언제 지우고 아예 쓰지 말아야 할 때를 가려 정할 수 있어요.' WHERE id = 776;
UPDATE quest_set SET use_case = '캐시가 만료되거나 비는 순간 DB 가 튈 때, 몰림·핫 키·없는 키·워밍업 중 무엇인지 가려 대응을 고를 수 있어요.' WHERE id = 777;
UPDATE quest_set SET use_case = '인기 상품 만료나 배포 직후에 원본이 몰려 느려질 때, 원본 호출 수를 재 보고 몰림을 줄이는 방법을 직접 적용할 수 있어요.' WHERE id = 778;
UPDATE quest_set SET use_case = '느린 API 를 큐로 바꾸자는 말이 나올 때, 무엇을 큐로 빼고 접수 응답에 무엇을 약속하고 무엇으로 나눌지 정할 수 있어요.' WHERE id = 779;
UPDATE quest_set SET use_case = '재시도 폭주나 중복 처리, 쌓인 실패 메시지를 마주했을 때, 재시도 간격·멱등 키·다시 처리하는 속도를 정할 수 있어요.' WHERE id = 780;
UPDATE quest_set SET use_case = '작업자가 죽었다 살아나 같은 결제가 두 번 찍혔을 때, 원인을 재현하고 중복도 유실도 없게 작업자를 고칠 수 있어요.' WHERE id = 781;
UPDATE quest_set SET use_case = '세션 저장소 같은 공유 저장소가 멈추거나 느려질 때, 서비스 전체가 함께 멈추지 않게 대체 동작과 확장 한계를 판단할 수 있어요.' WHERE id = 785;
UPDATE quest_set SET use_case = '복제본이나 샤딩을 도입할 때, 화면마다 허용할 지연을 나누고 샤딩 키를 고르며 그 대가를 미리 따질 수 있어요.' WHERE id = 786;
UPDATE quest_set SET use_case = '의존 서비스가 느려져 우리 서비스까지 멈출 때, 타임아웃 예산·재시도 횟수·서킷 브레이커를 어떻게 둘지 정할 수 있어요.' WHERE id = 787;
UPDATE quest_set SET use_case = '외부 서비스가 느려지자 멀쩡한 요청까지 멈출 때, 타임아웃과 서킷 브레이커를 직접 걸고 효과를 숫자로 확인할 수 있어요.' WHERE id = 788;
UPDATE quest_set SET use_case = '밤마다 쓸데없는 호출이 울리거나 설정 한 줄로 서버가 다 죽을 때, 에러 예산·호출 기준·킬 스위치·단계 반영을 정할 수 있어요.' WHERE id = 789;
UPDATE quest_set SET use_case = '알림 발송이나 클릭 집계처럼 작은 시스템을 맡았을 때, 조건이 바뀌면 설계 선택도 어떻게 바뀌는지 따져 정할 수 있어요.' WHERE id = 790;
