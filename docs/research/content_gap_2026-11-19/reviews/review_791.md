독립 리뷰(Sonnet, 읽기 전용) 판정: CHANGES_REQUIRED

차단
1. 791:1 configMapKeyRef 에 optional: true 를 더해 수신자 없이 통과.
2. 791:2 run.sh 를 실행하지 않는 command 로 통과, 기대 토큰을 학습자가 고칠 수 있는 env 에서 읽음(round-20).
3. 791:4 기대값을 학습자가 고칠 수 있는 ConfigMap 에서 읽고, worker 미재시작 판정이 ConfigMap managedFields 시각에 의존(round-20).

권고: 791:3 ConfigMap 에 키를 더해 접두사 오타 우회, 791:7 기대 토큰 고정, 791:4 설명이 세 방식을 모두 알려 줌.
중복: 4번(629)·6번(499)은 진단·재시작 범위·로그 보존이라는 새 각도라 허용.
참고: 무행동 실패, 정상 풀이·변형 3회 반복 통과, 퀴즈 사실관계·단일 정답 확인.

## 반영 결과
- 차단1: 새 실행 Job 의 로그에 수신자가 찍혀야 통과(optional 우회 실패 확인).
- 차단2: 스크립트에 고정 토큰, command 는 /scripts/run.sh 직접 실행 형태만 인정(echo 우회 실패 확인).
- 차단3: 기대값 v2 고정, ConfigMap 데이터가 정확히 msg=v2. worker 미재시작은 Pod 와 소속 ReplicaSet 생성 시각 차이로 판정(되돌리기·annotate 우회 실패 확인).
- 권고: 791:3 두 ConfigMap 데이터 전체 비교, 791:7 토큰 고정, 791:4 설명에서 마운트 방식 목록 제거.
- 검증: verify 3회 연속 통과 7, 실패 0.
