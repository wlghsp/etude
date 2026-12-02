# 명세 — vcluster(k8s-isolated) 샌드박스로 클러스터 범위 실습 열기 (2026-11-24)

> 상태: 초안. 범위 1(검증 도구 지원)과 범위 2(로컬 확인)는 끝났다(2026-12-01 커밋, Codex 재검토 PASS). 범위 3(풀 크기)과 세트 636 공개는 사용자 승인 대기. 기반(vcluster 풀, `k8s-isolated` 터미널)은 [Phase 10](spec_phase10_klid_cmp.md)에서 구현돼 운영에 풀 4개가 대기 중이다. 이 명세는 그 샌드박스를 실제 실습 세트에 쓰기 위한 검증·운영·콘텐츠 범위를 정한다.

## 배경

기존 `k8s` 샌드박스는 공유 클러스터의 네임스페이스 하나에 `edit` 권한만 준다. 그래서 다음 실습은 퀴즈나 우회로 대신했다.

| 막힌 실습 | 지금 | 이유 |
|---|---|---|
| RBAC 손연습(Role·RoleBinding·ServiceAccount 권한 시험) | 511 퀴즈 | edit 는 roles·rolebindings 를 만들 수 없다 |
| PV·StorageClass 만들기, reclaimPolicy | 512 는 PVC 쪽만 | PV·StorageClass 는 클러스터 범위 |
| 네임스페이스 Pod Security 라벨 바꾸기 | 632 는 baseline 을 겪기만 함 | 네임스페이스를 고칠 권한이 없다 |
| 임시 컨테이너(`kubectl debug <pod>`) | 633 은 `--copy-to` 로 우회 | pods/ephemeralcontainers patch 권한이 없다 |
| 노드 유지보수(cordon·drain·taint) | 26 일부, 121 퀴즈 | 노드는 클러스터 범위 |

2026-11-24 운영 부하 테스트(`docs/ops/guide_load_test_k8s.md`)에서 k8s 실습 20명 동시 시작에도 메모리가 20GB 남아, 학습자마다 가상 클러스터를 주는 비용을 감당할 여유가 확인됐다.

## 결정

- 위 실습은 `k8s-isolated` 세트로 만든다. 학습자는 세션마다 **자기만의 vcluster 의 관리자**가 된다. 가상 클러스터 안에서는 클러스터 범위 객체도 만들 수 있고, 다른 학습자와 호스트 클러스터에는 닿지 않는다.
- 기존 `k8s` 세트는 그대로 둔다. 네임스페이스 실습으로 충분한 것은 바꾸지 않는다.
- 실습 세트는 영향이 큰 RBAC 손연습부터 만들고, PV·StorageClass, Pod Security 라벨, 임시 컨테이너, 노드 유지보수 순으로 넓힌다. 각 세트는 기존 빈틈 세트 방식(원본 `setNNN.py` → 생성기 → 독립 점검)을 따른다.

## 범위

1. **검증 도구 지원**: `verify:quests` 가 `k8s-isolated` 세트를 실제 vcluster 에서 돌릴 수 있게 한다(풀에서 받거나 새로 만들어 쓰고 지운다). 지금은 `k8s` 프로필만 있다.
2. **로컬 동작 확인**: 로컬 k3d 에 vcluster 를 만들어, 학습자 kubeconfig 로 RBAC·PV·StorageClass·네임스페이스 라벨·임시 컨테이너·노드 cordon 이 되는지 확인한다. 로컬 PC 에 vcluster CLI 설치가 필요하다(운영 서버는 설치돼 있음).
3. **풀 크기**: vcluster 하나를 만드는 데 30~60초가 걸리므로, 풀이 비면 학습자가 그만큼 기다린다. 부하 테스트 스크립트(`backend/src/load/k8s-concurrency.ts`)를 `k8s-isolated` 문제로 돌려 동시 시작 인원별 준비 시간을 재고, 운영 `VCLUSTER_POOL_SIZE` 를 정한다(현재 4). 풀 하나는 대기 중 메모리 약 340MB, CPU 약 0.05코어(2026-11-24 운영 실측).
4. **세트**: RBAC 손연습 세트를 첫 세트로 만든다.

## 제약

- 운영 풀 크기를 바꾸는 일(`deploy/.env`)과 첫 `k8s-isolated` 세트 공개는 사용자 승인 뒤에 한다.
- vcluster 안의 학습자는 관리자이므로, 실습이 가상 클러스터 밖(호스트 노드·다른 vcluster)에 닿지 않는지 확인한다. 노드 관련 실습은 가상 노드에만 영향이 있는지 따로 확인한다.
- 세션 정리는 기존대로 vcluster 를 통째로 지운다(재사용하지 않음).

## 수용 조건

1. `verify:quests --set <k8s-isolated 세트>` 가 실제 vcluster 에서 정답 통과·무행동 실패를 판정한다.
2. 로컬에서 학습자 kubeconfig 로 범위 2의 작업이 모두 되고, 호스트 클러스터의 객체는 보이지 않는다.
3. 부하 테스트로 정한 풀 크기에서, 예상 최대 동시 10명이 시작할 때 준비 시간 95% 가 15초 이하다(풀이 비어 새로 만드는 경우는 따로 기록).
4. RBAC 손연습 세트가 독립 점검과 검증을 통과한다.

## 로컬 확인 결과 (2026-11-24, 범위 2)

로컬 k3d 에서 백엔드와 같은 함수(`createVcluster`)로 vcluster 를 만들고(51.5초, 로컬 CLI 0.38.0 · 운영 0.35.1), 실습 이미지(`etude-k8s`)에 그 kubeconfig 를 붙여 학습자와 같은 조건으로 확인했다. `검증됨`.

| 작업 | 결과 |
|---|---|
| 격리 | 학습자에게는 vcluster 의 기본 네임스페이스 4개만 보인다. 호스트의 세션·풀 네임스페이스는 보이지 않는다 |
| RBAC | Role·RoleBinding·ServiceAccount 생성, `auth can-i --as` 로 권한 시험 가능(조회 yes, 삭제 no) |
| PV·StorageClass | hostPath PV 생성 가능. **StorageClass 는 기본으로 하나도 없다**(만들 수 있는지와 동적 프로비저닝은 PV 세트 설계 때 확인) |
| Pod Security | 네임스페이스 라벨을 바꿀 수 있고, restricted 위반 Pod 가 실제로 거부된다 |
| 임시 컨테이너 | `kubectl debug <pod> --target` 으로 대상 프로세스가 보인다 |
| 노드 | 가상 노드 이름이 호스트 노드와 같게 보이지만, vcluster 안의 cordon 은 **호스트 노드에 번지지 않는다**(cordon 유지 중 호스트 `unschedulable` 빈 값 확인) |

### 풀 크기 계산에서 주의할 점

운영 코드는 **문제마다** 터미널(컨테이너)을 새로 열고, 그때마다 풀에서 vcluster 하나를 꺼내 쓰고 지운다(`handleK8sIsolatedTerminal` → `assignFromPool`, 재사용 없음). 그래서 10문제 세트를 푸는 학습자 한 명이 vcluster 를 10개 차례로 쓴다. 풀 하나를 다시 채우는 데 50초 남짓 걸리므로, 문제를 빨리 넘기는 학습자가 여럿이면 풀이 바닥나 문제 사이마다 기다릴 수 있다. 풀 크기는 "동시 학습자 수 × 1분 안에 넘기는 문제 수"를 기준으로 잡고, 부하 테스트도 문제 넘기기를 흉내 낸다. 필요하면 세트 안에서는 vcluster 를 재사용하는 방안(초기화 비용·격리와 맞바꿈)을 따로 검토한다.

### 막 만든 vcluster 의 API 준비 (2026-11-24 발견)

`createVcluster` 가 끝난 직후에는 vcluster API 의 NodePort 가 잠깐 연결을 거부할 때가 있다(세트 636 첫 검증에서 6문제 중 3문제의 setup 이 조용히 실패). 학습자 컨테이너 안에서 `kubectl get --raw=/readyz` 가 될 때까지 **마감 60초**로 기다린 뒤 setup 을 실행한다(`waitForKubeApi`). 처리 차이:

- 앱: 60초 안에 응답이 없으면 로그만 남기고 그대로 진행한다(학습자가 터미널에서 다시 시도할 수 있다). 미리 만들어 둔 풀의 vcluster 는 이미 준비돼 있어 대기가 거의 0초다.
- 검증 도구: 응답이 없으면 그 문제를 실패로 본다.

### 검증 도구와 앱의 vcluster 구분

검증 도구가 만드는 vcluster 는 `verify-` 접두어(네임스페이스 `vcluster-verify-*`)를 쓴다. 앱의 기동·종료 고아 정리는 앱 풀이 만든 `vcluster-pool-*` 만 지우므로, 같은 클러스터에서 검증 중에 백엔드가 재시작돼도 검증 vcluster 는 지워지지 않는다. 검증 도구는 문제가 끝나면(실패해도) 자기 vcluster 를 지운다. 지우는 명령(`vcluster delete`, `kubectl delete namespace`)은 각각 120초 상한으로 기다리고, 넘기면 그 프로세스를 죽인 뒤 다음 정리로 넘어간다(셸이 CLI 를 자식으로 띄우지 않도록 `exec` 로 실행). `$NS` 는 앱과 같은 규칙(`quest-<컨테이너ID 8자>`)으로 바꾼다.

### 세트 636 재검증 (2026-12-02)

검증 도구 변경(`9020ad7`) 뒤 사용자 맥북의 로컬 k3d(`etude`)에서 실제 vcluster 로 다시 돌렸다. `검증됨`.

- 기준: master `73270ca`, vcluster CLI 0.37.6. 세트 636 은 마이그레이션이 없어 `set636.py`(review_fixes 적용)로 만든 SQL 을 로컬 DB 에만 넣었다(11문제: 실습 6, 객관식 3, 빈칸 1, 순서 1). 만든 정답이 `backend/verify/set636.json` 과 같음을 확인했다.
- 실행: `KUBECONFIG`(호스트용, `127.0.0.1:6443`)와 `KUBECONFIG_PATH`(컨테이너용, `k3d-etude-server-0:6443`)를 따로 주고 `npm run verify:quests -- --set 636`.
- 결과: 실습 6문제 모두 정답 통과·무행동 실패. 지난번(2026-11-24)의 setup 조용한 실패는 다시 나오지 않았다.
- 시간: 전체 12분 23초, 문제당 평균 약 2분(vcluster 만들고 지우는 시간 포함). 문제별 시간은 재지 못했다.
- 정리: 끝난 뒤 `vcluster-verify-*` 네임스페이스가 남지 않았다.
- 남은 것: 독립 점검, 풀 크기 부하 측정(범위 3), 마이그레이션과 공개(사용자 승인 필요).
