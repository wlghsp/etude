# 점검 기록 — 세트 714 (k8s: 클러스터 운영·보안 점검)

- 점검자: 독립 서브에이전트(Sonnet, 읽기 전용). 1차 CHANGES_REQUIRED (차단 1, 권고 5) → 재점검 CHANGES_REQUIRED (차단 1, 구현자 반영). 작성·반영은 서브에이전트(Sonnet). 실습 부족 점검(2026-11-24) 8회차.
- 근거: 단원 29(8세트 중 실습 4) 짝 실습. 79·178·301·351·492·645·694·702 와 대조. Service 개수 쿼터, 남은 저장 용량 쿼터, 막힌 자원 이름 읽기, PDB 와 eviction API, 서버 쪽 apply 충돌(--force-conflicts), managedFields 로 바꾼 사람 찾기, 평문 비밀 찾기가 새롭다.
- 운영 확인: 학습자 네임스페이스의 쿼터·LimitRange 는 백엔드(k8s-session.ts createSessionAccess)가 권한을 주기 전에 만들고, setup 은 읽기만 한다. 학습자 토큰으로 etude-k8s 이미지 안에서 setup·풀이·채점을 돌려 확인. Pending PVC 도 저장 쿼터에 바로 잡힌다.

## 반영 결과

- 714:1·714:3(차단): 상한 초과 Pod 고치기·쿼터로 일부만 뜨는 Deployment 고치기가 351 과 같아, Service 개수 쿼터(쓰지 않는 Service 만 지워 자리 만들기)와 남은 저장 용량만큼 PVC 만들기로 교체. 재점검에서 714:3 풀이가 3Gi 로 고정돼 setup 이 무작위로 정하는 용량에 따라 3번 중 2번 실패해, 쿼터의 Used 를 읽어 계산하게 고침(구현자, verify 3회 통과).
- 714:5 Deployment 를 지우고 다시 적용하는 우회를 uid 비교로 막음. 714:2 쿼터 항목 이름 그대로 적기 명시, 714:4 eviction 하위 리소스 힌트, 퀴즈 9 해설(apply --overwrite 는 서버 쪽 충돌을 풀지 못함).
- 재검증: 실습 7/7 통과(무행동 실패), 3회 반복 통과.
