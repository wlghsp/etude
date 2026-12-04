# 운영 가이드 — OpenStack 실습 (공유 미니 클라우드)

설계와 이유는 [spec_openstack_lab.md](../specs/spec_openstack_lab.md). 여기는 서버에서 하는 일만 적는다.
명령은 모두 서버의 `~/etude` 에서 실행한다.

```bash
cd ~/etude
C="docker compose -f deploy/openstack/compose.yml --env-file deploy/openstack/public.env -p etude-os --profile openstack"
OS_SERVICES=$($C config --services)
```

## 무엇이 뜨나

- 컨테이너 `etude-os-*` 11개(상시) + 1회성 2개(`etude-os-db-sync`, `etude-os-register`, 배포마다 다시 돌고 끝난다).
- 메모리: 대기 약 1.6~1.7GB, 학습자 10명 동시 약 1.7GB. 컨테이너별 상한 합계 약 3.6GB.
- 학습자 컨테이너 이미지 `etude-openstack-client`(약 480MB).
- **켜고 끄는 기준은 비밀번호 파일 `deploy/.env.openstack` 하나다.** 파일이 있으면 배포가 이미지를 빌드하고 제어부를 올린다. 없으면 배포는 OpenStack 을 건드리지 않는다.

운영 compose(`deploy/docker-compose.prod.yml`)와는 따로, compose 프로젝트 `etude-os` 로 다룬다.

## 처음 켜기

전에 끈 적이 있으면(`deploy/.env.openstack.off` 가 있으면) 새로 만들지 말고 이름만 되돌린다(`mv deploy/.env.openstack.off deploy/.env.openstack`). 새 비밀번호는 기존 데이터 볼륨과 맞지 않는다.

1. 서버에서 비밀번호 파일을 만든다 (값은 화면에 나오지 않는다. 다시 실행해도 기존 파일을 바꾸지 않는다).
   ```bash
   cd ~/etude && git pull && scripts/openstack-secrets.sh
   ```
2. 배포를 실행한다 (GitHub Actions "Deploy"). 처음은 이미지 빌드와 초기화로 몇 분 더 걸린다.
3. 학습자가 OpenStack 실습을 쓰기 전에 점검을 한 번 돌린다 (약 5분, 학습자 세션 몇 개를 만들고 지운다. compute 를 한 번 다시 만든다).
   ```bash
   deploy/openstack/test/accept.sh --prod
   ```
   끝에 `ALL PASS` 가 나오면 된다. 다음 배포 뒤 `docker ps --filter name=etude-os-` 의 Up 시간이 배포 시각으로 바뀌지 않았는지 본다(이미지가 같으면 다시 만들지 않아야 한다). `SKIP 4`(메모리)는 기동 5분 전이면 나온다. 5분 뒤 `docker stats --no-stream | grep etude-os` 로 합계를 본다.

## 상태 확인

```bash
docker ps --filter name=etude-os- --format '{{.Names}} {{.Status}}'
docker stats --no-stream --format '{{.Name}} {{.MemUsage}}' | grep etude-os
docker logs --tail 50 etude-os-nova-compute      # 서버 생성 문제는 compute·conductor·scheduler 로그
docker exec etude-os-admin etude-os-session list # 지금 살아 있는 학습자 세션
```

## 끄기 (데이터 유지)

```bash
$C stop $OS_SERVICES
mv deploy/.env.openstack deploy/.env.openstack.off   # 다음 배포가 다시 켜지 않게
```

다시 켤 때는 파일 이름을 되돌리고 배포한다. **비밀번호 파일은 지우지 않는다.** DB·RabbitMQ 비밀번호는 데이터 볼륨을 처음 만들 때만 적용되어, 파일을 잃으면 아래 "초기화" 밖에 방법이 없다.

## 초기화 (모든 실습 데이터 삭제)

학습자 세션이 없을 때 한다. **DB 볼륨과 `etude-os-nova-state` 는 반드시 함께 지운다.** 한쪽만 지우면 compute 의 노드 ID 가 DB 와 어긋나 compute 가 뜨지 않는다.

```bash
$C rm -sfv $OS_SERVICES
for v in etude-os-db-data etude-os-glance-images etude-os-keystone-keys etude-os-nova-state; do
  docker volume ls -q --filter label=com.docker.compose.project=etude-os --filter label=com.docker.compose.volume=$v | xargs -r docker volume rm
done
```

그다음 배포를 다시 실행하면 깨끗한 상태로 올라온다. 비밀번호를 바꾸고 싶으면 위 명령 뒤에 `rm -f deploy/.env.openstack deploy/.env.openstack.off && scripts/openstack-secrets.sh` 를 하고 배포한다.

## 세션이 남았을 때

backend 가 기동할 때와 10분마다, 컨테이너가 없는 학습자 세션(`etude-s-…`)을 지운다. 같은 세션 정리가 3번 연속 실패하면 backend 로그에 `[openstack] … 연속 실패` 가 남는다.

```bash
docker logs etude-backend 2>&1 | grep '\[openstack\]' | tail
docker exec etude-os-admin etude-os-session delete etude-s-xxxxxxxx   # 손으로 한 번 더. 0 이면 끝
```

서버가 ERROR 에서 지워지지 않아 실패하면, 관리자 권한으로 상태를 풀고 지운 뒤 다시 `delete` 한다 (관리자 비밀번호는 admin 컨테이너 안에서만 읽는다).

```bash
adm() { docker exec etude-os-admin sh -c 'export OS_PASSWORD="$OS_ADMIN_PASSWORD"; exec openstack "$@"' sh "$@"; }
adm server list --all-projects --project etude-s-xxxxxxxx
adm server set --state error <서버 ID> && adm server delete --force <서버 ID>
docker exec etude-os-admin etude-os-session delete etude-s-xxxxxxxx
```

검증 러너가 중간에 죽으면 `etude-v-…` 프로젝트가 남는다. backend 는 이것을 지우지 않는다. 보이면 손으로 지운다.

```bash
adm project list --tags etude-verify -f value -c Name | xargs -rn1 docker exec etude-os-admin etude-os-session delete
```

## 발급 시간 초과 뒤 남는 프로젝트

발급이 30초를 넘기면 학습자에게는 "OpenStack 실습 환경이 준비되지 않았습니다"가 뜬다. 늦게 끝난 발급이 만든 프로젝트는 최대 약 10분 뒤 주기 정리가 지운다. 계속 시간 초과가 나면 `docker stats` 로 메모리, `etude-os-keystone`·`etude-os-db` 로그를 본다.
