# 명세: 진짜 Kafka 실습 샌드박스 `linux-kafka` (시범)

## 배경·범위·제약

- 배경: 메시지 큐 분야의 Kafka 실습은 출력 형식을 흉내 낸 파일을 읽는다. 리뷰에서 출력 문구가 실제와 다를 수 있다는 지적이 반복됐다. 검토 문서 `docs/research/real_kafka_es_lab.md` 의 추천(Kafka 는 학습자별 컨테이너로 시범, ES 는 흉내 유지)을 사용자가 2026-12-16 "진행"으로 골랐다.
- 범위: 새 샌드박스 종류 `linux-kafka` 하나, 그 자원 등급, 시범 세트 1개. 기존 세트는 옮기지 않는다(시범을 운영에서 잰 뒤 정한다).
- 범위 밖: Elasticsearch, 여러 브로커 클러스터(예외: 문제 하나가 같은 컨테이너 localhost 에 broker 전용 두 번째 노드를 띄우는 것은 허용. 세트 1454:2 가 min.insync.replicas 거부를 재현하려고 씀. 힙 128MB, `log.cleaner.dedupe.buffer.size=8MB`, 두 대 + 도구 약 0.6GiB(클라우드 측정, 운영 ARM `미검증`). 단일 브로커는 RF 1 이라 거부가 재현되지 않는다), SASL/TLS 리스너, Schema Registry, Kafka Connect.
- 제약: 운영 서버는 ARM64 4 OCPU / 24GB, 같은 호스트에 DB·backend·k3d. 학습자 권한은 늘리지 않는다(Privileged·NET_ADMIN 없음, 네트워크는 기본 실습 네트워크).

## 결정

1. **이미지** `etude-linux-kafka` (`backend/docker/Dockerfile.linux-kafka`): `etude-linux` 위에 `openjdk-17-jre-headless` 와 Apache Kafka 3.9.1(Scala 2.13 빌드, archive.apache.org 에서 재시도하며 받고 같은 곳의 `.sha512` 값으로 확인)을 `/opt/kafka` 에 더한다. `/opt/kafka/bin` 을 PATH 에 둔다. 3.9 는 KRaft 와 ZooKeeper 를 모두 지원하는 마지막 3.x 라 현장 3.x 사용자에게 익숙하고, 도구 옵션(`--bootstrap-server`)은 4.x 와 같다.
2. **브로커는 이미지가 띄우지 않는다.** 퀘스트 setup 이 `kafka-lab-start [추가 설정 줄...]` 을 부른다. 이 스크립트는 떠 있던 브로커를 PID 파일(`/run/kafka-lab.pid`)로 끄고 데이터를 지운 뒤, 단일 노드 KRaft(브로커+컨트롤러, `localhost:9092`, 컨트롤러 9093)로 새로 포맷해 띄우고 "kafka ready" 를 찍는다. 명령줄 패턴(pkill -f)으로 찾지 않는 것은 그 문자열을 담은 학습자 셸·setup 셸까지 죽일 수 있어서다. 30초 안에 안 뜨거나 뜨다가 죽으면 로그 끝을 찍고 1 로 끝난다. 디스크가 끝없이 늘지 않게 기본 `log.retention.bytes=104857600`(파티션당 100MB, 추가 줄로 덮어쓸 수 있음). 브로커 힙은 128~256MB, 도구 JVM 힙은 `KAFKA_HEAP_OPTS=-Xms32m -Xmx128m`(이미지 ENV).
3. **자원 등급 `kafka`**: 메모리 1024MiB(스왑 없음), CPU 1, 프로세스 512. 측정(클라우드, 1 CPU·768MiB 상한): 뜨는 시간 약 7.5초, 브로커만 약 280MiB, 토픽 만들기·1000건 쓰고 읽기·그룹 조회 뒤 최고 약 420MiB, 도구 한 번 약 1.6초. 도구를 몇 개 겹쳐 돌려도 남도록 1024MiB 로 둔다(k8s·systemd 와 같은 크기). `검증됨`(클라우드), 운영 ARM 서버 값은 `미검증`.
4. **앱 연결**: `sandbox` 테이블에 `linux-kafka` 행(이미지 `etude-linux-kafka`, binds 없음, persistent 아님). 앱은 기본 핸들러로 `/bin/bash` 를 띄우고 상한만 `kafka` 등급을 쓴다. 검증 러너(`verify/cli.ts`)도 같은 등급.
5. **배포**: `deploy.yml` 이 다른 실습 이미지처럼 매번 빌드한다(층 캐시로 두 번째부터 빠름). 빌드가 실패하면 다른 이미지처럼 배포가 멈춘다(이미지 없이 세트가 열리는 것보다 낫다). 캐시가 없는 첫 빌드는 apt(JRE)와 archive.apache.org 다운로드로 몇 분 걸린다. 이미지는 `etude-linux` 보다 약 335MB 크다(JRE 211MB + Kafka 124MB). `scripts/clean-test-containers.sh` 대상 이미지에도 넣는다.
6. **동시 사용**: 학습자 한 명당 최대 1GiB. 동시 10명이면 10GiB 로 서버 여유 안이지만 다른 실습과 겹치면 빠듯하다. 시범 세트 하나로 운영에서 실제 사용량을 본 뒤 세트를 늘린다.

## 수용 조건

1. `sandboxLimits('kafka')` 는 메모리 1024MiB·스왑 없음·CPU 1·프로세스 512 다.
2. 앱에서 `linux-kafka` 터미널은 `etude-linux-kafka` 이미지와 `kafka` 등급 상한, 기본 실습 네트워크로 만들어진다(NET_ADMIN·Privileged 없음).
3. 검증 러너가 `linux-kafka` 세트를 같은 상한으로 돌린다(`KAFKA_PROFILE`).
4. 마이그레이션은 여러 번 돌려도 `sandbox` 행이 하나다.
5. 시범 세트는 진짜 `kafka-*.sh` 도구로 풀고, verify 3회 연속 통과(정답 통과·무행동 실패).

## 남은 일

- 클라우드에서는 프록시 때문에 Dockerfile 의 다운로드 대신 같은 파일을 넣은 변형으로 빌드했다. 원본 Dockerfile 그대로의 빌드는 Mac Studio 나 운영 배포 때 처음 확인된다(`미검증`).
- 새 설치용 스냅샷(`02_content_snapshot.sql`)에는 운영 배포 뒤 `scripts/seed-snapshot.sh` 를 다시 돌려야 `linux-kafka` 행과 세트가 들어간다.

- 운영 ARM 서버에서 이미지 빌드 시간, 뜨는 시간, 메모리를 재서 이 문서에 적는다(배포는 사용자 승인).
- 시범이 괜찮으면 출력 파일 방식 Kafka 세트(1015·1200·1204·1207 등) 가운데 진짜로 옮길 문제를 고른다.
