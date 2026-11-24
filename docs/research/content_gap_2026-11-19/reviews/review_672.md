# 점검 기록 — 세트 672 (k8s: 컨테이너·Deployment 읽고 다루기 2)

- 점검자: 독립 서브에이전트(Sonnet, 읽기 전용). 판정: CHANGES_REQUIRED (차단 1, 권고 5). 작성·반영은 서브에이전트(Sonnet). 실습 부족 점검(2026-11-24) 4회차.
- 근거: 단원 64 두 번째 짝 실습. OOMKilled·ImagePullBackOff·logs -p·progressDeadline·minReadySeconds 등은 기존 실습이 있어 뺐다. 7번은 499(Job replace --force)·666:8(selector 객관식)과 가깝지만 Deployment 실습으로는 새롭다.

## 반영 결과

- 차단 672:10: "지금 selector 확인"과 "파일 고치기" 순서가 바뀌어도 맞았다. 확인이 먼저인 이유를 설명에 넣음.
- 672:2: 이름 끝만 보는 스크립트가 통과해 setup 이 중립적인 이름의 Pod 를 더 만들고 채점이 그것도 묻는다.
- 672:5: 사이드카가 실제로 tail 하지 않아도 통과해, 채점 때 고유 표식을 로그에 쓰고 사이드카 출력에 나오는지 확인.
- 672:3 "0~2번", 672:8 보기 길이, 672:5 체크 이름.
- 확인(점검자): 7번은 edit 권한으로 `replace --force`·삭제 후 apply 가 된다. 네이티브 사이드카(v1.35) 동작, digest 고정 확인.
- 재검증: 실습 7/7 통과(로컬 k3d).
