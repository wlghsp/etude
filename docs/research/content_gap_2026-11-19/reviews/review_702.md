# 점검 기록 — 세트 702 (k8s: Job·kubectl 도구·Service 응용)

- 점검자: 독립 서브에이전트(Sonnet, 읽기 전용). 판정: CHANGES_REQUIRED (차단 1, 권고 5). 작성·반영은 서브에이전트(Sonnet). 실습 부족 점검(2026-11-24) 7회차.
- 근거: 단원 62(15세트 중 실습 5) 짝 실습. 227·306·348·493·496·497·653·666·671·683·694 와 대조. Indexed Job 과 헤드리스 Service 로 칸끼리 이름 부르기, successPolicy, 점이 든 라벨 키, --local 파이프, apply -R 과 delete -R -l, create 로 만든 것의 apply, selector 로 두 버전 묶기가 새롭다.
- 확인: k3s v1.35 에서 baseline 아래 busybox ping 이 되고 Job Pod 2개라 quota 영향이 없으며, successPolicy 가 SuccessCriteriaMet(reason SuccessPolicy)로 끝난다.

## 반영 결과

- 702:1(차단): Job 명령이 ping 출력을 버려 로그가 비어 있는데 힌트·풀이가 로그에 "bad address" 가 보인다고 했다. 로그 언급을 빼고 Job·Pod 상태로 확인하게 고침. 점검 명령 체크에 sleep·반복 횟수도 포함.
- 702:4: 손으로 고친 사본도 통과해 kubectl 출력 형식(키 정렬된 컨테이너 항목)까지 확인.
- 702:2 설명에 Job 을 지우고 다시 만들라고 명시, 퀴즈 힌트를 방향만 남김.
- 재검증: 실습 7/7 통과(무행동 실패).
