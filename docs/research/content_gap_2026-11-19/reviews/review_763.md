# 점검 기록 — 세트 763 (k8s: HPA 와 PDB 운영 손연습)

- 점검자: 독립 서브에이전트(Sonnet, 읽기 전용). 판정: CHANGES_REQUIRED(차단 1) → 반영. 작성은 서브에이전트(Sonnet). 17회차(우선순위 재정리 뒤 k8s 운영 보강). 단원 9 짝 실습.
- 근거: 22·26·147·178·292·293·301·345·494·714·735·750 과 대조. HPA 대상 이름 오타(FailedGetScale), scale 을 되돌리는 HPA 범위, behavior(안정화 창·scaleUp 정책), 최대치에 걸린 HPA(ScalingLimited), 없는 custom metrics API, Ready 아닌 Pod 를 막는 PDB(unhealthyPodEvictionPolicy), 아무것도 못 고르는 PDB 선택자가 새롭다. 9번 퀴즈는 714 와 원리가 겹치나 롤링 업데이트가 PDB 를 무시한다는 점이 새 정보다.
- 운영 일치: 운영은 k3d 기본 구성으로 metrics-server 가 있고(운영 문서가 kubectl top 사용, 750 이 운영에서 통과), 학습자 edit 역할로 pods/eviction 생성이 된다(실측). 과제 4 setup 은 최대 90초 기다리며 실제 터미널 경로에는 setup 시간 제한이 없다.
- 차단: 11번 순서 문제 힌트가 순서를 그대로 나열함.
- 권고: 과제 6 touch 로 Ready 를 만들면 내보내지 않아도 통과, 9번 정답 보기가 가장 김, 9번과 714 겹침, 과제 3 추가 정책 허용, 과제 5 API 이름 완전 일치 요구, 과제 4·5 읽은 뒤 고치라는 안내 없음, 과제 4 시작 직후 unknown 안내 없음, 8번 힌트 부정확.
- 사실 확인(k3d v1.35 실측): scaleDown 안정화 기본 300초, 허용 오차 0.1, 올림 계산, 롤링 업데이트는 PDB 를 지키지 않음, IfHealthyBudget 기본에서 Ready 가 모자라면 Ready 아닌 Pod 도 거부됨, AlwaysAllow 동작, 각 이벤트 이유 문구.

## 반영 결과

- 11번 순서 문제 힌트를 "각 단계가 앞 단계의 결과를 읽어 쓴다는 점을 생각해 보세요"로 바꿨다.
- 과제 6: setup 이 Ready 아닌 두 Pod 의 uid 를 기록하고 두 Pod 가 교체됐는지 본다. touch 로 Ready 를 만드는 우회는 실패, eviction·delete pod 는 통과(실측).
- 9번 객관식 장면을 "drain 으로는 못 내보내는 minAvailable 3 PDB 에서 set image 롤링 업데이트"로 바꿔 714 와 장면을 달리하고 보기 길이를 맞췄다(정답 최장·최단 아님). 8번 보기 길이도 맞췄다.
- 과제 3 scaleUp 정책이 정확히 한 줄(Pods 2 60)인지 본다. Percent 정책을 덧붙이는 우회는 실패(실측).
- 과제 5 는 custom.metrics.k8s.io 를 포함하면 통과한다(pods. 나 /v1beta1 이 붙은 답 포함).
- 과제 4·5 설명에 "먼저 읽어 저장한 뒤 고치세요"를, 과제 4 에 처음 1분쯤 TARGETS 가 unknown 일 수 있다는 안내를 넣었다. 8번 힌트를 교체했다.
- 검증: verify 3회 연속 통과 7·실패 0, check_check_labels 0건.
