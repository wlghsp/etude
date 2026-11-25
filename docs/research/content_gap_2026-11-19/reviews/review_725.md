# 점검 기록 — 세트 725 (k8s: kubectl 도구·Job·자원·Service 손연습 4)

- 점검자: 독립 서브에이전트(Sonnet, 읽기 전용). 판정: 1차 CHANGES_REQUIRED(차단 1, 권고 6) → 재점검 CHANGES_REQUIRED(차단 1, 권고 2) → 점검자 제안 그대로 반영. 작성은 서브에이전트(Sonnet). 실습 부족 점검(2026-11-24) 10회차.
- 근거: 단원 62 짝 실습. 170·299·351·653·671·702(자원·Job), 194·499(replace), 233·484·487·493(로그), 645·701(wait), 422·683(SRV) 와 대조. cgroup cpu.max·nr_throttled 읽기, init 컨테이너 요청이 쿼터를 막는 원인, kubectl 플러그인, 오래된 파일의 replace Conflict, 여러 칸 Job 로그 모으기(--tail=-1), 성공·실패 중 먼저 오는 쪽 기다리기, 포트 이름 SRV 질의가 새롭다.
- 1차 차단: 725:6 고정 sleep 과 complete 대기 후 timeout 폴백이 통과. 재점검 차단: Job 을 짧게 하자 고정 sleep 5 가 75% 통과.
- 1차 권고: 725:4 어노테이션을 손으로 되살려도 통과, 725:3 힌트에 shebang 없음, 725:1 계산값·cpu.stat 통째 저장 통과, 725:6 힌트, 725:7 SRV 줄을 손으로 써도 통과(수용).
- 사실 확인(k3s v1.35.5): init 요청을 포함한 Pod 요청량은 max(init 최댓값, 앱 합), logs -l 기본 10줄, 플러그인 파일 이름의 대시는 밑줄로 불러야 함, 여러 --for 는 AND, 성공 Job 조건 순서는 SuccessCriteriaMet·Complete. busybox:1.36 은 미러 목록(quest-images.txt)에 있다.
- 타이밍: 부하(busy loop 8~12개)에서 정상 풀이 270건 모두 통과, Job 종료 후 지연 최대 2초.

## 반영 결과

- 725:6 setup 이 이미 끝난 Job 둘(이름으로 결과를 알 수 없게)을 만들어 두고 즉시 답하는지 체크 추가, 종료 후 허용 시간 4초. 고정 sleep 3/5/8 과 timeout 폴백은 실패, 상태 polling·백그라운드 wait 는 통과. 체크 합계 약 11초.
- 725:4 실행마다 무작위 rev 값과 ConfigMap 기준값으로 정확히 비교(ConfigMap 값을 읽어 다시 쓰는 경우는 값이 보존되므로 수용). 725:3 shebang 힌트와 plugin list 경고 안내. 725:1 숫자 하나·줄 하나로 조임(limits 로 계산한 숫자는 여전히 통과, 수용).
- 재검증: 실습 7/7 통과 3회 연속(무행동 실패). 시험 네임스페이스·컨테이너 남지 않음.
