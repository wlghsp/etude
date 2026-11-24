# 점검 기록 — 세트 666 (k8s: 워크로드와 설정 실전)

- 점검자: 독립 서브에이전트(Sonnet, 읽기 전용). 판정: CHANGES_REQUIRED (차단 2, 권고 5). 작성·반영은 서브에이전트(Sonnet). 실습 부족 점검(2026-11-24) 3회차.
- 근거: 단원 7 세 번째 짝 실습. CronJob timeZone·subPath·projected·defaultMode·ExternalName 등은 499·629·494·489·26·496·345·500·336 과 겹쳐 뺐다.

## 반영 결과

- 차단 666:2: setup 이 이름이 adopt 인 ReplicaSet 만 지워, 학습자가 다른 이름으로 만든 RS 가 재시도 때 새 Pod 를 입양하거나 지워 과제를 풀 수 없었다. `delete replicaset -l app=adopt` 는 RS 자신의 라벨을 봐서 소용없었고, Deployment 삭제 뒤 `delete replicaset --all --cascade=foreground` 로 정리.
- 차단 666:6: OLD_FLAG 줄을 주석 처리한 올바른 답이 떨어져 주석 줄은 제외하고 확인.
- 666:1 setup 이 빼낸 Pod 도 정리, 666:4 "리비전 번호가 붙은 줄" 명시, 666:7 바이트 단위로 같아야 함 명시, 666:8 보기 길이, 666:9 힌트.
- 미반영(수용): 666:6 `set env OLD_FLAG-` 를 먼저 하고 파일을 고쳐 apply 한 답.
- 재검증: 실습 7/7 통과(로컬 k3d), 막혀야 할 시나리오 실패 확인.
