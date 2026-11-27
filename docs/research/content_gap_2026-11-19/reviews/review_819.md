독립 리뷰(Sonnet, 읽기 전용) 판정: PASS

차단: 없음.

권고(초보 친화): 819:6 이 가장 어려움(진행 중 Job 확인 방법 힌트 없음), 819:2 힌트에 정수 minAvailable 방향 없음, 819:3 의 매시 CronJob 이 정리·채점 중에 새 Job 을 만들어 정답이 드물게 실패할 수 있음, 819:4 풀이 주석의 시간 수치가 실측과 다름, 819:5 풀이가 길고 힌트에 onPodConditions·DisruptionTarget 이름 없음, 세트 전체 심화 표시 권장.

참고: 풀이 6개 모두 통과·무행동 실패, 과제 4 를 5회 반복해 안정, 치트(PDB 둘 다 삭제, maxUnavailable 정수, suspend, Pod 템플릿 마감, backoffLimit 늘리기, onExitCodes 무시, 늘 거부하는 스크립트 등) 실패, 정당한 변형 통과, 기존 k8s 실습과 실질 중복 없음, 체크 이름 누설 0개.

## 반영 결과
- 권고: 819:6 힌트에 ACTIVE 열·.status.active 와 설명에 스크립트 뼈대, 819:2 힌트에 정수 minAvailable, 819:3 일정을 하루 한 번(04:10)으로, 819:4 주석 수치와 wait 120s, 819:5 patch 한 줄을 앞에 두고 시험 블록은 선택으로·힌트에 onPodConditions·DisruptionTarget, 세트를 심화로 표시.
- 추가(검증 중 발견): 819:4 의 완료·시간 검사에 조회 재시도, 819:2 는 채점이 Job 의 Pod 를 실제로 내보내 대체 Pod 지연으로 다음 채점이 실패하던 것을 dry-run eviction 과 "허용 개수가 정확히 1" 검사로 바꿈(오답 변형은 그대로 실패).
- 검증: verify 3회 연속 통과 6, 실패 0.
