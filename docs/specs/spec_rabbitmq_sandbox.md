# 명세: 진짜 RabbitMQ 실습 샌드박스 `linux-rabbitmq` (시범)

## 배경·범위·제약

- 배경: 메시지 큐 분야의 RabbitMQ 실습(1012·1201·1205·1368)은 모두 `rabbitmqctl` 출력을 흉내 낸 파일을 읽는다. Kafka 에서처럼 "실제 출력과 다를 수 있다" 는 지적이 반복될 수 있고, 만들기·고치기는 해 볼 수 없다. 2026-12-17 Jiho 가 진짜 RabbitMQ 실습 환경을 만들어도 된다고 했다(학습자 샌드박스 권한은 넓히지 않는 조건). 진짜 Kafka 시범(`spec_kafka_sandbox.md`)을 그대로 본뜬다.
- 범위: 새 샌드박스 종류 `linux-rabbitmq` 하나, 그 자원 등급 `rabbitmq`, 시범 세트 2개(1470 단원 149 운영, 1471 단원 151 장애). 기존 출력 읽기 세트는 옮기지 않는다.
- 범위 밖: 여러 노드 클러스터(쿼럼 큐 과반 잃기, 파티션), TLS·LDAP, Shovel·Federation 플러그인(켜지 않음), Streams, 3.10 이후 기능(`x-consumer-timeout` 큐 인자 등).
- 제약: 운영 서버는 ARM64 4 OCPU / 24GB, 같은 호스트에 DB·backend·k3d. 학습자 권한은 늘리지 않는다(Privileged·NET_ADMIN·추가 capability·포트 공개 없음, 네트워크는 기본 실습 네트워크).

## 결정

1. **이미지** `etude-linux-rabbitmq` (`backend/docker/Dockerfile.linux-rabbitmq`): `etude-linux` 위에 Ubuntu 22.04 apt 의 `rabbitmq-server`(3.9.27, Erlang 24.2), 실습 클라이언트 `amqp-tools`(amqp-publish·amqp-consume)와 `python3-pika`(1.2.0)를 더한다. 관리 플러그인은 이미지에서 켜 둔다(`rabbitmq-plugins enable --offline rabbitmq_management`, HTTP API 15672). `rabbitmqadmin` 은 Ubuntu 패키지가 `/usr/bin/rabbitmqadmin` 으로 준다. apt 만 쓰므로 외부 다운로드·체크섬이 없다. 이미지는 `etude-linux` 보다 약 103MB 크다(505MB → 608MB, 클라우드 측정).
2. **노드 환경** `/etc/rabbitmq/rabbitmq-env.conf`(이미지, `backend/docker/rabbitmq/rabbitmq-env.conf`): 노드 이름 `rabbit@localhost`(컨테이너 호스트 이름과 무관), AMQP·Erlang 분산 포트·epmd 를 모두 루프백(127.0.0.1)에만 연다. 같은 실습 네트워크의 다른 학습자 컨테이너가 닿지 않게 하려는 것이다. Erlang VM 은 스케줄러 1개(`+S 1:1`), 놀 때 CPU 를 돌며 기다리지 않게(`+sbwt none` 등) 둔다.
3. **노드는 이미지가 띄우지 않는다.** 퀘스트 setup 이 `rabbitmq-lab-start [rabbitmq.conf 줄...]` 을 부른다. 이 스크립트는 떠 있던 노드(`beam.smp`, 사용자 rabbitmq)를 프로세스 이름 정확 일치(`pgrep -u rabbitmq -x beam.smp`)로 찾아 바로 SIGKILL 하고(데이터를 지울 것이라 정상 종료 약 5초를 기다리지 않는다), mnesia 데이터·로그를 지운 뒤 `rabbitmq.conf` 를 새로 쓰고 노드를 띄워 "rabbitmq ready" 를 찍는다. 명령줄 패턴(pkill -f)으로 찾지 않는 이유는 Kafka 와 같다. 60초 안에 안 뜨거나 뜨다가 죽으면 로그 끝을 찍고 1 로 끝난다. 준비 판정은 5672 포트와 HTTP API `/api/overview` 응답이다.
4. **기본 rabbitmq.conf**(스크립트가 매번 씀): 리스너 127.0.0.1:5672, 관리 127.0.0.1:15672, `total_memory_available_override_value = 768MB`(3.9 가 컨테이너 상한 대신 호스트 메모리를 볼 수 있어, 메모리 알람 기준을 고정한다. 기본 0.4 → 약 307MB), `disk_free_limit.absolute = 50MB`, `collect_statistics_interval = 1000`(관리 통계 1초), 로그는 파일만. 추가 인자 줄은 끝에 붙어 기본값을 덮는다(세트 1471:1 은 알람 기준을 100MB 로 덮어 장애를 만든다).
5. **자원 등급 `rabbitmq`**: 메모리 1024MiB(스왑 없음), CPU 1, 프로세스 512. 측정(클라우드, 1 CPU·1024MiB 상한): 노드가 뜨는 시간 약 4.5~5초(다시 띄우기도 약 4.5초), 빈 노드 컨테이너 메모리 약 123MiB(노드 자체 rss 약 140MB), 프로세스·스레드 약 36~44개. 부하(1KB 메시지 5만 건 classic + 1만 건 쿼럼 큐 발행·소비, 파이썬 클라이언트 동시) 뒤 컨테이너 최고 사용량 약 469MiB, 이때 노드 메모리 약 275MB 로 알람 기준(307MB) 아래. CLI(`rabbitmqctl`)는 한 번에 약 0.6초. 알람 기준과 CLI·클라이언트 여유를 함께 두려고 1024MiB 로 정한다(kafka·nosql 과 같은 크기). `검증됨`(클라우드), 운영 ARM 서버 값은 `미검증`.
6. **앱 연결**: `sandbox` 테이블에 `linux-rabbitmq` 행(이미지 `etude-linux-rabbitmq`, binds 없음, persistent 아님. 마이그레이션 `2026-11-19_a_sandbox_linux_rabbitmq.sql`). 앱은 기본 핸들러로 `/bin/bash` 를 띄우고 상한만 `rabbitmq` 등급을 쓴다. 검증 러너(`verify/cli.ts` 의 `RABBITMQ_PROFILE`)도 같은 등급.
7. **PID 1 이 좀비를 거둬야 한다.** setup 이 앞 문제의 파이썬 클라이언트를 끄고 `rabbitmqctl` 이 자식 프로세스를 남기므로, PID 1 이 자식을 거두지 않는 컨테이너(`sleep infinity`)에서 setup 을 수십 번 돌리면 좀비가 쌓여 프로세스 상한 512 에 닿는다(Erlang 이 스레드를 못 만들어 노드가 안 뜸, 클라우드에서 재현). 앱·검증 러너는 PID 1 이 `/bin/bash` 라 거둬 준다(36개 안팎 유지 확인). 손으로 시험할 때도 `docker run -dit … /bin/bash` 로 띄운다.
8. **배포**: `deploy.yml` 이 다른 실습 이미지처럼 매번 빌드한다(층 캐시로 두 번째부터 빠름, 첫 빌드는 apt 만이라 1분 안팎). 빌드가 실패하면 배포가 멈춘다. `scripts/clean-test-containers.sh` 대상 이미지에도 넣는다.
9. **동시 사용**: 학습자 한 명당 최대 1GiB. 실제 사용은 문제당 약 150~300MiB 라 동시 10명이어도 여유가 있다. 시범 세트 둘로 운영 사용량을 본 뒤 늘린다.

## 수용 조건

1. `sandboxLimits('rabbitmq')` 는 메모리 1024MiB·스왑 없음·CPU 1·프로세스 512 다.
2. 앱에서 `linux-rabbitmq` 터미널은 `etude-linux-rabbitmq` 이미지와 `rabbitmq` 등급 상한, 기본 실습 네트워크로 만들어진다(CapAdd·Privileged·PortBindings 없음).
3. 검증 러너가 `linux-rabbitmq` 세트를 같은 상한으로 돌린다(`RABBITMQ_PROFILE`).
4. 마이그레이션은 여러 번 돌려도 `sandbox` 행이 하나다.
5. 노드의 AMQP·관리·분산·epmd 포트는 루프백에만 열린다(`ss -ltn` 으로 127.0.0.1 만, 클라우드 확인).
6. 시범 세트 1470·1471 은 진짜 rabbitmqctl·rabbitmqadmin·HTTP API 로 풀고, verify 3회 연속 통과(정답 통과·무행동 실패).

## 시범 세트에서 잰 값 (클라우드)

- setup 시간(노드 띄우기 포함): 1470 은 문제마다 약 6~16초(작업자 둘이 일을 나눠 갖는 2번이 가장 김), 1471 은 약 6~14초(연결 20개가 쌓일 때까지 기다리는 3번이 가장 김). 가장 긴 체크는 재시도 큐의 지연을 실제로 재는 1470:3 약 5.3초, 채점 전체도 15초 안.
- 관리 HTTP API 의 연결·소비자·큐 메시지 수 통계는 새 연결·소비자를 몇 초 늦게 보여 준다(새 연결이 5초 넘게 목록에 안 나온 적이 있다). "없다" 를 보는 체크와 기다리는 반복은 `rabbitmqctl` 로 읽는다. API 는 큐 정의·바인딩·정책·탐침 메시지 보내기와 꺼내기에 쓴다.

## 남은 일

- 원본 Dockerfile 은 클라우드에서 그대로 빌드했다(이 클라우드의 `etude-linux` 가 apt https 소스라 변형이 필요 없었다). 운영(http 소스의 `etude-linux`) 빌드는 배포 때 처음 확인된다(`미검증`).
- 새 설치용 스냅샷(`02_content_snapshot.sql`)에는 운영 배포 뒤 `scripts/seed-snapshot.sh` 를 다시 돌려야 `linux-rabbitmq` 행과 세트가 들어간다.
- 운영 ARM 서버에서 이미지 빌드 시간, 노드가 뜨는 시간, `docker stats` 메모리를 재서 이 문서에 적는다(배포는 사용자 승인).
- 시범이 괜찮으면 출력 파일 방식 RabbitMQ 세트(1012·1201·1205·1368) 가운데 진짜로 옮길 문제를 고른다.
