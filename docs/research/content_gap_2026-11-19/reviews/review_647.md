# 점검 기록 — 세트 647 (k8s: Kustomize 응용)

- 점검자: 독립 서브에이전트(Sonnet, 읽기 전용) 2회. 판정: CHANGES_REQUIRED(차단 5) → 재점검 PASS. 작성·반영은 서브에이전트(Sonnet).
- 근거: 실습 부족 점검(2026-11-24). 단원 63(롤아웃·Pod 스펙·Kustomize·ConfigMap)의 짝 실습. 세트 482(Kustomize 손연습: namePrefix·images·replicas·labels·configMapGenerator·전략적 병합 patches·base/overlay)와 겹치지 않게 JSON 패치, secretGenerator, 해시 이름과 롤링, diff -k, namespace·commonAnnotations, 깨진 kustomization 고치기, images 로 롤아웃과 리비전.

## 반영 결과

- 차단 647:1: "op:" 를 kustomization 에서만 찾아 별도 패치 파일·JSON 문법 풀이가 떨어지고, 변환기 + 주석은 통과했다. 패치 파일까지 주석 아닌 줄에서 찾고, patches 사용·변환기 미사용을 확인한다.
- 차단 647:2·3·7: kubectl create·patch·set image 로 kustomize 없이 통과했다. 렌더 결과(kubectl kustomize)와 클러스터의 이름·이미지가 같은지 본다. disableNameSuffixHash·envs 변형은 받는다.
- 차단 647:10: 렌더 확인과 diff 의 순서가 바뀌어도 맞았다. 지문에 순서 근거를 넣고 힌트는 방향만.
- 647:8 보기 길이, 647:9 힌트 반영.
- 미반영(수용): 647:6 을 kubectl apply -f 로 적용해도 통과(위험 낮음).
- 재검증: 실습 7/7 통과(로컬 k3d). 재점검이 문제마다 새 네임스페이스에서 우회 답 실패·올바른 변형 통과를 확인.
