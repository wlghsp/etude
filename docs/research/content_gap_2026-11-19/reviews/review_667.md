# 점검 기록 — 세트 667 (k8s: Kustomize 겹치기)

- 점검자: 독립 서브에이전트(Sonnet, 읽기 전용). 판정: PASS (권고 6). 작성·반영은 서브에이전트(Sonnet). 실습 부족 점검(2026-11-24) 3회차.
- 근거: 단원 63 두 번째 짝 실습. 482·647 에 없는 behavior: merge, generatorOptions, replacements, Component, target.labelSelector, env 이름 기준 병합. Pod 스펙 후보(readOnlyRootFilesystem·preStop·init·topologySpread 등)는 이미 실습이 있어 뺐다.

## 반영 결과

- 667:2: base 를 직접 고쳐도 통과해 "base 는 그대로다" 체크 추가.
- 667:6: labelSelector 라는 글자만 보던 체크를 값(tier=front)까지 확인.
- 667:5: 빈 component 에 overlay 패치만 쓴 답을 막도록 component 의 patches 확인.
- 667:10 힌트 방향만.
- 미반영(수용): 667:7 은 482 의 env 추가와 일부 겹치나 덮어쓰기·유지 확인이 새롭다. 667:1 은 482 namePrefix 와 가깝지만 nameSuffix·apply -k·base 불변 확인이 다르다.
- 재검증: 실습 7/7 통과(로컬 k3d). 새 체크의 우회 재실행은 하지 않음(코드상 확인).
