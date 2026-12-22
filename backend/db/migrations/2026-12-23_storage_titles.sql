-- '실습 4', '실습 12' 처럼 번호만 보이던 스토리지 세트 제목을 무엇을 하는지로 바꾼다(번호가 화면 순서와 달라 앞 번호를 놓친 것처럼 보였다). 여러 번 실행해도 결과가 같다.
-- 376:1 의 보기 "파일(오브젝트) 스토리지" 는 둘을 같은 것처럼 적어 바로잡는다. 정답 위치는 그대로다.
UPDATE quest_set SET title = '스왑 파일과 깨진 XFS 다루기: 구멍 없는 스왑 파일, 스왑 파일 키우기, 깨진 XFS 고치기, 복제된 스왑 UUID, 파티션 데이터째 옮기기' WHERE id = 1113;
UPDATE quest_set SET title = '새 디스크를 용도에 맞게 준비하기: RAID 에 맞춘 XFS, 다시 포맷 없이 2038 대비, GPT 파티션 속성, 64KiB 페이지 서버용 스왑' WHERE id = 1122;
UPDATE quest_set SET title = '스왑 고르기와 XFS 레이블: 빠른 스왑부터 쓰게 하기, 부팅 때 켜지 않을 스왑, 지금 끌 수 있는 스왑 고르기, XFS 레이블 바꾸기, 쓰던 디스크에 XFS 다시 만들기' WHERE id = 1379;
UPDATE quest_set SET title = '디스크를 바꾸기 전에 확인하기: 쓰는 중인 디스크에서 mkfs 미리 보기, xfs_growfs 에 줄 블록 수, inode 한도에 닿은 XFS, lost+found 의 번호를 원래 이름으로, partx 로 파티션 목록 스크립트' WHERE id = 1380;
UPDATE quest_set SET title = '섹터까지 맞춰 파티션 나누기: 부트 코드를 지키며 새 파티션 표, 디스크 끝에 여유 남기기, 정확한 섹터 수의 파티션, GB 와 GiB, GPT 가 놓인 자리 백업' WHERE id = 1381;
UPDATE quest_set SET title = '파티션 번호와 외부 로그 XFS: 파티션 번호를 디스크 순서로, 다시 나눌 때 남는 옛 서명, 외부 로그 XFS 만들기와 맞는 로그로 고치기' WHERE id = 1126;
UPDATE quest_set SET title = '디스크 구조에 맞춘 GPT 와 XFS: RAID 스트라이프 폭에 맞춘 파티션, 망가진 주 GPT 를 백업으로 고치기, 4KiB 섹터 디스크용 GPT, mkfs.xfs 설정 파일' WHERE id = 1133;
UPDATE quest_set SET title = '파티션 사이의 빈자리 다루기: 부트로더 자리를 피하는 GPT, 가운데 파티션 지우고 앞 파티션 늘리기, XFS 실시간 서브볼륨, 스왑 파일 resume_offset' WHERE id = 1141;
UPDATE quest_set SET title = '섞이고 어긋난 파티션 바로잡기: 하이브리드 MBR 을 보호 MBR 로, 빈 공간 조각 보고서, 파티션보다 커진 XFS, 논리 파티션을 지우면 당겨지는 번호' WHERE id = 1148;
UPDATE quest_set SET title = '이미 쓰는 디스크의 구성 바꾸기: systemd 가 찾는 파티션 종류, UUID 를 지키며 XFS 다시 만들기, 가운데 빈 틈에 파티션 넣기, 확장 파티션 늘려 스왑 더하기' WHERE id = 1258;
UPDATE quest_set SET title = 'XFS 와 스왑의 숨은 문제 찾기: 꽉 찬 AG 찾기, 최대 절전 흔적이 남은 스왑, meta_uuid 로 원래 UUID 되돌리기, 더 큰 교체 디스크에 파티션 표 옮기기' WHERE id = 1271;
UPDATE quest_set SET title = '옛 파티션 표와 더 작은 디스크로 옮기기: 통째 디스크 아래 남은 옛 파티션 표, 더 작은 디스크로 옮기며 스왑 줄이기, 지워진 MBR 을 서명으로 다시 세우기, 로그를 못 읽는 XFS' WHERE id = 1282;
UPDATE quest_set SET title = '백업 용량과 상한 파일 찾기: 차등 백업, 블록 중복 제거 비율, 오류 섹터의 파일 찾기, 멀티파트 ETag 로 받은 파일 검증' WHERE id = 1262;
UPDATE quest_set SET title = '백업 정책과 RAID 여유 점검: GFS 보관 정책으로 백업 정리, 다른 서버의 백업을 소유자 그대로 복원, 다음 디스크를 잃으면 끝나는 RAID, 3-2-1 규칙 점검' WHERE id = 1272;
UPDATE quest SET choices = '["파일 스토리지", "오브젝트 스토리지", "블록 스토리지", "메모리 캐시 스토리지"]' WHERE quest_set_id = 376 AND order_index = 1;
