# 점검 기록 — 세트 645 (k8s: 워크로드와 설정 손연습)

- 점검자: 독립 서브에이전트(Sonnet, 읽기 전용) 2회(첫 점검 + 재점검). 판정: 두 번 모두 CHANGES_REQUIRED. 작성·반영은 서브에이전트(Sonnet). 재검토 상한(2회)에 닿아 마지막 반영은 우회 답을 로컬 k3d 에서 실행해 막히는 것으로 확인했다.
- 근거: 실습 부족 점검(2026-11-24). 단원 7(워크로드와 설정, 11세트 중 실습 1)의 짝 실습.

## 반영 결과

- 첫 점검 차단: 처음 구성(Job 횟수, CronJob suspend·--from, selector 오타, HPA, ConfigMap 반영 퀴즈)이 다른 단원의 기존 실습(22·227·233·236·494·497)과 거의 같았다. 작성 때 같은 단원만 대조한 탓이다. k8s 실습 전체 제목과 대조해 새 각도로 바꿨다: podFailurePolicy(종료 코드 42 면 바로 실패), 이름 있는 두 포트 Service, stringData Secret, envFrom 의 ConfigMap·Secret 우선순위.
- 첫 점검 차단 645:7: 재시작을 먼저 하고 ConfigMap 을 나중에 바꿔도 통과했다. Pod 로그와 Deployment UID 로 채점한다.
- 재점검 차단: 645:4 가 문자열만 출력해도 통과 → envFrom 순서와 명령의 변수 사용 확인. set resources(22 와 같음)는 "requests 가 limits 보다 커서 거부된 매니페스트 고치기"로, Deployment --to-revision(230·305 와 가까움)은 "DaemonSet 되돌리기와 ControllerRevision"으로 바꿨다(pause·resume 은 26·345·496 에 있어 제외).
- 645:3: kubectl create 로 우회하면 파일 체크에서 실패. 645:1: podFailurePolicy 는 바꿀 수 없어 "먼저 지우고 다시 만들기"를 안내.
- 재검증: 실습 7/7 통과(무행동 실패). 우회 답 4종 실패 확인.
- 교훈: 새 실습의 중복 대조는 그 단원이 아니라 분야 전체 실습 제목으로 한다.
