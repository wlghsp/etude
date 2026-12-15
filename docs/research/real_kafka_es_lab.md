# Kafka·Elasticsearch 를 진짜 서버로 띄우는 실습 검토 (2026-12-15)

결정 대기 문서다. 지금은 이미지를 바꾸지 않는다. Jiho 가 고르면 그때 명세(`docs/specs/`)를 쓴다.

## 배경

메시지 큐·Elasticsearch 분야의 실습은 진짜 서버 없이 한다.
- Kafka: 실제 출력 형식을 흉내 낸 파일을 읽고 고친다(1015, 1200, 1204, 1206, 1207 등).
- Elasticsearch: 1213·1214·1230 은 python3 로 만든 작은 흉내 서버(`scripts/content-gen/new_sets/es_lab.py`)에 curl 로 질의한다. 나머지는 출력 파일 방식이다.

흉내 방식의 한계는 다음과 같다.
- 흉내 서버는 질의 DSL 의 일부만 안다. 진짜 ES 와 다르게 답하는 곳을 리뷰가 계속 찾아냈다(날짜 범위 올림, URL 파라미터, terms 근사 오차).
- Kafka 출력 문구(`kafka-dump-log`, Schema Registry 오류 등)는 지식 기반이고 실제 도구로 확인하지 않았다.

## 지금 서버와 샌드박스 (코드상 확인됨)

- 운영 서버: OCI A1.Flex, 4 OCPU(ARM64) / 24GB. 같은 호스트에서 DB, backend, k3d 가 돈다(`infra/terraform/main.tf`, `backend/src/services/sandbox-limits.ts`).
- 학습자 컨테이너 상한(`sandbox-limits.ts`): default 512MiB·1 CPU, k8s 1GiB, systemd 1GiB, dind 1.5GiB·2 CPU. 스왑은 쓰지 않는다.
- 이미지: etude-linux 약 509MB, etude-linux-db 약 840MB(로컬 빌드 기준).

## 필요한 자원 (미검증·추정, 정할 때 실제로 띄워 잰다)

| | Kafka (KRaft 단일 노드) | Elasticsearch 8 (단일 노드) |
|---|---|---|
| 이미지 | 공식 `apache/kafka`, arm64 있음. 수백 MB | 공식 이미지, arm64 있음. 1GB 이상 |
| 최소 힙 | `-Xmx256m` 정도로 실습 규모는 돈다 | 512MB 가 하한, 1GB 권장 |
| 컨테이너 메모리 | 약 600~768MiB | 약 1.5GiB |
| 뜨는 시간 | 수 초~10초 | 20~40초 |
| 호스트 설정 | 없음 | `vm.max_map_count=262144` 권장(단일 노드 모드는 검사를 건너뛰지만 운영 서버 값 확인 필요) |

## 선택지

**A. 지금처럼 흉내 유지 (추천: Elasticsearch)**
- 추가 비용 없음. 채점이 빠르고 결정적이다.
- 리뷰에서 나온 차이는 고쳤다. 남은 한계는 문제 안내문에 "흉내 서버의 범위"로 적혀 있다.

**B. 학습자마다 진짜 서버 컨테이너 (추천: Kafka 로 먼저 시험)**
- 새 샌드박스 종류(예: `linux-kafka`)와 자원 등급(예: 768MiB)을 더한다. etude-linux 에 Kafka 를 넣고 setup 이 브로커를 띄운다.
- Kafka 는 가벼워서 동시 10명이어도 약 8GB 안팎이다. 실제 CLI(`kafka-topics`, `kafka-consumer-groups`, `kafka-dump-log`)를 쓰게 되어 출력 형식 문제가 사라진다.
- ES 를 같은 방식으로 하면 동시 10명에 약 15GB 라 지금 서버에서는 무리다.

**C. 공용 서버 하나를 여럿이 나눠 쓰기**
- 메모리는 적게 들지만 학습자끼리 인덱스·토픽이 보이고 서로 망가뜨릴 수 있다. 사용자별 권한·이름 분리가 필요해 "학습자 샌드박스 권한 확대" 승인 대상에 가깝다. 추천하지 않는다.

## 추천과 정할 것

- Kafka 는 B 로 세트 하나(기존 1015 나 1200 을 진짜 CLI 로 옮긴 것)를 시범으로 만들고, 운영에서 메모리·뜨는 시간을 재 본 뒤 넓힌다.
- Elasticsearch 는 A 를 유지한다. 서버를 늘리거나 동시 접속이 적다는 근거가 생기면 다시 본다.
- 새 샌드박스 종류와 자원 등급 추가는 구조 변경이라 명세를 먼저 쓰고, 운영 반영은 배포 승인을 받는다.
