# 점검 기록 — 세트 653 (k8s: kubectl 도구·Job·Service 손연습)

- 점검자: 독립 서브에이전트(Sonnet, 읽기 전용). 판정: CHANGES_REQUIRED (차단 3, 권고 5). 작성·반영은 서브에이전트(Sonnet). 실습 부족 점검(2026-11-24) 2회차.
- 근거: 단원 62(자원·kubectl 도구·Job·Service 심화, 13세트 중 실습 3). jsonpath range·sort-by·셀렉터·wait·explain·cp·port-forward·헤드리스 DNS·Indexed Job 은 이미 실습이 있어 뺐다. 학습자 edit 역할은 Endpoints·EndpointSlice 를 만들 수 없어 selector 없는 Service 안은 버렸다.

## 반영 결과

- 차단(쿼터): 학습자는 한 네임스페이스에서 과제를 이어 푼다. 앞 과제 Pod 가 LimitRange 기본 limit(500m)을 받아 남으면서 과제 1·3 뒤에 limits.cpu 4 를 다 써 뒤 과제 Pod 가 생기지 않았다. 검증기는 과제마다 새 네임스페이스라 못 잡는다. 모든 Pod 에 작은 requests·limits 를 적었고, 학습자와 같은 쿼터를 건 한 네임스페이스에서 1→7 을 이어 풀어 모두 통과(최대 Pod 10/12, limits.cpu 0.73/4).
- 차단 653:9: custom-columns 는 점 없는 경로도 받아 빈칸 정답이 둘이었다. 해당 보기를 명확한 오답으로 바꾸고 해설 문장 삭제.
- 차단 653:5: 학습자 권한에서 `apply --prune -l` 은 PV 목록 권한 오류로 끝났다. `--prune-allowlist=core/v1/ConfigMap` 으로.
- 653:7: "지우고 다시 만들지 말고" 로 고치고 Job UID 를 비교. 653:3: Pod 에 직접 붙인 라벨 대신 StatefulSet 자동 라벨을 쓰는지 확인.
- 미반영(수용): 653:5 apply 후 손으로 지운 답(상태로 구분 불가).
- 재검증: 실습 7/7 통과(무행동 실패).

## 두 번째 점검 반영 (다른 점검자, 2026-11-24)

- 차단 653:10: 폴더가 이미 적용된 상태로 읽혀 "처음 apply" 의 자리가 정해지지 않았다. "새 폴더를 처음 올리고, 얼마 뒤 하나를 지운다" 시나리오로 고정.
- 653:5: "오류 없이 끝나야 한다"는 채점하지 않아 권한 안내로 바꾸고, b 를 손으로 delete 하지 말라고 적음. 힌트는 방향만.
- 653:2: 손으로 쓴 가짜 JSON 을 줄이려 items 배열과 resourceVersion 도 확인. 653:8 힌트 줄임, 보기 길이 맞춤.
- 재검증: 실습 7/7 통과(로컬 k3d).
