# 점검 기록 — 세트 646 (k8s: Pod 등급·볼륨 권한·훅·root 금지·NetworkPolicy)

- 점검자: 독립 서브에이전트(Sonnet, 읽기 전용). 판정: CHANGES_REQUIRED (차단 4, 권고 5). 작성·반영은 서브에이전트(Sonnet). 반영 뒤 우회 답·변형 답을 학습자 권한(LimitRange 적용)으로 실행해 확인.
- 근거: 실습 부족 점검(2026-11-24). 단원 61(Pod 수명주기·보안·네트워크 정책)의 짝 실습. k8s 실습 전체(427개)와 대조해 Init 대기·종료 코드·쿼터·imagePullSecrets·cascade 초안은 버렸다.

## 반영 결과

- 차단 646:5: postStart 로 파일 쓰기(493:7 과 같음)에 kubectl exec 우회가 있었다. "실패하는 postStart 훅"(FailedPostStartHook 이벤트 읽고 훅 고치기)으로 바꿨다.
- 차단 646:2: Guaranteed 만들기(500:2·351:6 과 같음)를 ipBlock·except NetworkPolicy 로 바꿨다. 646:1 은 세 Pod 비교 각도로 유지(351:4 와 일부 겹침, 헤더에 적음).
- 차단: `command: ["sleep","3600"]` 같은 올바른 형태가 거부됐다. command·args 를 합쳐 본다. 646:3 은 `id -u` 로 확인해 컨테이너 수준 runAsUser 도 받는다.
- 차단 646:6: 5432 UDP, DNS 를 db 로만 연 규칙이 통과했다. 5432 는 TCP, DNS 규칙은 목적지 제한이 없어야 한다(kube-system 한정은 지문과 달라 거부).
- 권고: 빈칸 오답 보기 교체(파싱 오류가 나던 보기), 힌트 방향만, 11번 순서 근거, 8번 해설에 LimitRange 때문에 BestEffort 가 안 나오는 점.
- 남은 한계(수용): 646:5 는 훅 문자열에 mkdir 을 넣되 동작하지 않게 꾸민 뒤 exec 로 만드는 우회를 못 거른다. echo·true·# 금지 체크가 `|| true` 를 붙인 올바른 훅도 막을 수 있다.
- 재검증: 실습 7/7 통과(로컬 k3d).
