# 배포 직후 체크리스트

서버를 새로 세팅하거나(`setup.sh` 재실행), `docker compose up -d --build`로 backend를 재기동한 뒤 매번 확인한다. 절차 상세는 [spec_phase8_deploy.md](../specs/spec_phase8_deploy.md)와 [guide_server_operations.md](guide_server_operations.md) 참고 — 여기는 "뭘 놓쳤는지"만 빠르게 훑는 용도.

이 체크리스트가 생긴 이유: 이미지 빌드 누락([troubleshooting_2026-07-03](troubleshooting_2026-07-03_missing_sandbox_images.md))과 환경변수 미반영([troubleshooting_2026-07-24](troubleshooting_2026-07-24_k8s_quest_env_prep.md))이 각각 별개 시점에 재발했다. 둘 다 "배포는 끝났다고 생각했는데 특정 퀘스트 타입만 안 되더라" 패턴.

---

## 0. DB 를 새로 만들었다면: 회원에게 열기 전에 분야 공개 범위부터

새 DB 는 시드(스키마 + 콘텐츠 스냅샷)로 만들어지는데, 스냅샷에는 분야 공개 설정(`category_setting`)이 없다 ([spec_seed_snapshot.md](../specs/spec_seed_snapshot.md)). 설정 행이 없는 분야는 **공개로 취급**되므로, 그대로 두면 숨겨 두었던 분야가 모든 회원에게 보인다.

1. 공개 범위는 backend·nginx 를 띄우기 **전에** DB 에 넣는다 (절차: [guide_server_operations.md](guide_server_operations.md) "전체 중지 / DB 초기화"의 4단계). 화면을 연 뒤에 관리자 화면에서 바꾸면 그 사이에 회원이 비공개 분야를 볼 수 있다.
2. 띄운 뒤 일반 회원(member) 계정으로 로그인해 비공개 분야가 홈에 보이지 않고, 그 분야 세트 주소로 직접 들어가도 막히는지 확인한다. 관리자 화면 "접근 관리"의 분야 설정도 의도대로인지 본다.

## 1. sandbox 이미지가 전부 빌드/존재하는가

```bash
docker images | grep etude
```

`sandbox` 테이블에 등록된 이미지 전부와 대조한다 (`SELECT type, image FROM sandbox`).

| sandbox 타입 | 이미지 | 확보 방법 |
|---|---|---|
| `linux` | `etude-linux` | 서버에서 직접 빌드 (`Dockerfile.linux`) |
| `linux-ssh` | `etude-ssh` | 배포 워크플로가 빌드 (`Dockerfile.ssh`, 안 바뀌었으면 캐시라 몇 초) |
| `docker`, `docker-persistent` | `docker:dind` | `docker pull` (setup.sh에 포함) |
| `k8s`, `k8s-isolated` | `etude-k8s` | 배포 워크플로가 빌드 (`Dockerfile.k8s`, 안 바뀌었으면 캐시라 몇 초) |
| `linux-systemd` | `etude-linux-systemd` | 배포 워크플로가 빌드 (`Dockerfile.linux-systemd`, Rocky 9 ubi-init 위에 logrotate·rsyslog) |
| `linux-net` | `etude-linux-net` | 배포 워크플로가 빌드 (`Dockerfile.linux-net`, 네트워크 도구). 첫 배포 뒤 아래 "linux-net 커널 모듈 확인" 을 한 번 한다 |
| `linux-comm` | `etude-linux-comm` | 배포 워크플로가 빌드 (`Dockerfile.linux-comm`, grpcurl 은 GitHub 릴리스·파이썬 패키지는 PyPI 에서 해시 고정으로 받음). 첫 배포 뒤 시범 세트 한 문제를 풀어 `comm-lab-start` 가 뜨는 시간과 메모리를 [spec_comm_nosql_sandbox.md](../specs/spec_comm_nosql_sandbox.md) "남은 일" 에 적는다 |
| `linux-nosql` | `etude-linux-nosql` | 배포 워크플로가 빌드 (`Dockerfile.linux-nosql`, PGDG·MongoDB apt 저장소와 GitHub 에서 TimescaleDB 소스를 받아 컴파일. 첫 빌드만 몇 분). 첫 배포 뒤 시범 세트를 풀어 `tsdb-lab-start`·`mongo-lab-start --replset 3` 시간과 `docker stats` 메모리를 같은 명세에 적는다 |
| `linux-rabbitmq` | `etude-linux-rabbitmq` | 배포 워크플로가 빌드 (`Dockerfile.linux-rabbitmq`, Ubuntu apt 의 rabbitmq-server 3.9·amqp-tools·python3-pika 만 받음. 첫 빌드 1분 안팎). 첫 배포 뒤 시범 세트 한 문제를 풀어 `rabbitmq-lab-start` 가 뜨는 시간과 `docker stats` 메모리를 [spec_rabbitmq_sandbox.md](../specs/spec_rabbitmq_sandbox.md) "남은 일" 에 적는다 |
| `linux-kafka` | `etude-linux-kafka` | 배포 워크플로가 빌드 (`Dockerfile.linux-kafka`, Java 17 + Kafka 3.9.1 을 archive.apache.org 에서 받음. 첫 빌드만 몇 분, 그 뒤 캐시). 첫 배포 뒤 시범 세트 한 문제를 풀어 브로커가 뜨는 시간과 `docker stats` 메모리를 [spec_kafka_sandbox.md](../specs/spec_kafka_sandbox.md) "남은 일" 에 적는다 |
| `linux-ai` | `etude-linux-ai` | 배포 워크플로가 빌드 (`Dockerfile.linux-ai`, jq + OpenAI 파이썬 SDK(pip) + 가짜 LLM 서버. 첫 빌드만 1~2분). AI 분야는 비공개라 학습자 화면에는 아직 안 보인다 ([spec_ai_category.md](../specs/spec_ai_category.md)) |
| `openstack` | `etude-openstack-client` (+ 제어부 `etude-openstack`) | `deploy/.env.openstack` 이 있을 때만 배포 워크플로가 빌드하고 제어부(`etude-os-*`)를 올린다. 없으면 이미지가 없어도 정상(실습 꺼짐). 켠 직후 점검은 [guide_openstack_lab.md](guide_openstack_lab.md) "처음 켜기" 3단계 |

목록에 없는 게 있으면:

```bash
cd ~/etude/backend
docker build -f docker/Dockerfile.{종류} -t {이미지이름}:latest .
```

> 마이그레이션으로 새 sandbox 타입을 추가했다면 이 표와 `infra/scripts/setup.sh`의 사전 pull 목록도 함께 업데이트한다.

---

## 2. `.env.prod`를 고쳤다면 컨테이너가 그 값을 반영했는가

`.env.prod` 파일 내용을 바꾸는 것과, 실행 중인 `etude-backend` 컨테이너가 그 값을 쓰는 것은 별개다. `--build`로 재기동해야 반영된다.

```bash
# 서버에 저장된 값
cat ~/etude/backend/.env.prod | grep KUBECONFIG_PATH

# 실행 중인 컨테이너가 실제로 들고 있는 값
docker exec etude-backend printenv KUBECONFIG_PATH
```

두 값이 다르면 재기동:

```bash
cd ~/etude
docker compose -f deploy/docker-compose.prod.yml --project-directory . up -d --build backend
```

`KUBECONFIG_PATH`는 반드시 **호스트 기준 경로**(`/home/ubuntu/.kube/config-etude`)여야 한다 — `/root/...`처럼 컨테이너 내부 경로를 넣으면 k8s 퀘스트가 "환경 준비 중"에서 멈춘다. 이유는 [kubeconfig 설명](../glossary/kubeconfig.md)을 참고.

---

## 3. k3d 클러스터가 떠 있는가

```bash
k3d cluster list
docker network ls | grep k3d
```

VM을 재부팅한 직후라면 k3d가 자동으로 안 올라올 수 있다 (`k3d-etude.service`가 있으면 자동 시작되지만, 서비스 자체가 없거나 실패했을 수 있음).

```bash
k3d cluster start etude
```

---

## 4. 실제로 퀘스트를 하나씩 열어서 확인

이미지/환경변수가 맞아도 실제 터미널 연결까지 확인해야 안심할 수 있다.

1. 리눅스 퀘스트 — 터미널 연결 + 명령어 실행
2. 도커 퀘스트 — DinD 터미널 연결
3. k8s 퀘스트 — `kubectl get nodes` 실행 확인

문제가 생기면 [guide_server_operations.md의 "퀘스트 터미널이 '환경 준비 중'에서 안 넘어갈 때"](guide_server_operations.md) 섹션을 따라간다.

---

## 5. 피드백 이미지 첨부 (볼륨·업로드 크기)

피드백에 스크린샷을 올리는 기능([명세](../specs/spec_feedback_attachments.md))은 서버 디스크와 프록시 설정이 맞아야 동작한다.

```bash
# 이미지 저장 볼륨이 붙어 있는가 (재배포해도 이미지가 유지되려면 필요)
docker inspect etude-backend --format '{{ range .Mounts }}{{ .Destination }} {{ end }}' | tr ' ' '\n' | grep /app/data/feedback

# 새 테이블이 만들어졌는가 (마이그레이션: bash scripts/migrate.sh)
docker exec etude-db sh -c 'mariadb -uroot -p"$MYSQL_ROOT_PASSWORD" "$MYSQL_DATABASE" -N -e "SHOW TABLES LIKE \"feedback_attachment\""'
```

- nginx 설정(`deploy/nginx.conf`)을 바꿨다면 web 컨테이너를 다시 띄워 반영한다. `POST /feedback` 만 본문 상한이 12MB 이고 나머지는 기본 1MB 다. 이 설정이 빠지면 이미지를 붙인 피드백이 413 으로 실패한다.
- 이미지는 첨부 후 30일이 지나면 서버가 알아서 지운다. 기간은 `.env.prod` 의 `FEEDBACK_ATTACHMENT_RETENTION_DAYS` 로 바꾸고, backend 를 `--build` 로 다시 띄워야 반영된다. 저장 경로는 `FEEDBACK_UPLOAD_DIR`(기본 `/app/data/feedback`)이며 바꾸면 compose 의 볼륨 경로도 같이 바꾼다.

## 6. inotify 한도 (서버를 새로 세팅했을 때)

```bash
sysctl fs.inotify.max_user_instances fs.inotify.max_user_watches   # 1024, 524288 이어야 한다
```

128(기본값)이면 systemd 실습 컨테이너·k3s 가 root 의 한도를 다 써서 systemd 실습이 "Too many open files" 로 시작하지 못한다. `infra/scripts/setup.sh` 가 `/etc/sysctl.d/99-etude-inotify.conf` 로 설정한다 (2026-11-23 운영에서 root 가 128 을 다 쓴 것을 발견해 추가).

## 7. linux-net 커널 모듈 확인 (linux-net 첫 배포 뒤 한 번, 커널을 바꾼 뒤에도)

`linux-net` 실습은 호스트 커널의 nf_tables·conntrack·tc(netem·prio·u32)·veth 모듈과 iptables 무작위 버리기(`xt_statistic`, 세트 982)·길이 일치(`xt_length`, 세트 987)와 lo 의 TSO·GSO 끄기(ethtool, 세트 987), tbf·htb 큐와 `xt_hashlimit`(세트 988)를 쓴다. 모듈이 없으면 실습이 조용히 실패하므로 운영 서버에서 한 번 확인한다 (명세: `docs/specs/spec_linux_net_sandbox.md`).

```bash
docker run --rm --cap-add NET_ADMIN --network none etude-linux-net sh -c '
  iptables -t nat -A OUTPUT -d 10.50.0.2 -j DNAT --to-destination 10.50.0.3 && echo "nat OK"
  nft list ruleset >/dev/null && echo "nft OK"
  tc qdisc add dev lo root handle 1: prio && tc qdisc add dev lo parent 1:3 handle 30: netem delay 10ms &&
  tc filter add dev lo parent 1:0 protocol ip u32 match ip dst 10.50.0.1/32 flowid 1:3 && echo "tc OK"
  conntrack -L >/dev/null 2>&1; echo "conntrack rc=$?"
  ip link add t0 type veth peer name t1 && echo "veth OK"
  iptables -A INPUT -p tcp --dport 5201 -m statistic --mode random --probability 0.05 -j DROP && echo "statistic OK"
  ethtool -K lo tso off gso off && iptables -A INPUT -d 10.50.0.12 -m length --length 1338:65535 -j DROP && echo "length OK"
  tc qdisc add dev lo root tbf rate 10mbit burst 16k latency 20ms && tc qdisc del dev lo root &&
  tc qdisc add dev lo root handle 1: htb default 10 && tc class add dev lo parent 1: classid 1:20 htb rate 8mbit &&
  iptables -A INPUT -p tcp --dport 5202 -m hashlimit --hashlimit-name pol --hashlimit-above 1mb/s --hashlimit-burst 1mb -j DROP && echo "shaping OK"'
```

`nat OK`·`nft OK`·`tc OK`·`veth OK`·`statistic OK`·`length OK`·`shaping OK` 가 모두 나오고 `conntrack rc=0` 이면 된다. `statistic OK` 만 빠지면 982 만, `length OK` 만 빠지면 987 만, `shaping OK` 만 빠지면 988 만 비공개로 둔다(`UPDATE quest_set SET is_public = FALSE WHERE id = 982;` 처럼 번호만 바꿔서). 다른 것이 빠지면 `linux-net` 세트 전부(`UPDATE quest_set SET is_public = FALSE WHERE sandbox_type = 'linux-net';`, 지금 840~844·880·982·987·988)를 비공개로 두고 원인을 본다.
