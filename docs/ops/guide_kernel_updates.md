# 서버 커널 보안 업데이트 유지

> 왜: 네트워크 실전 실습 샌드박스(`linux-net`)는 학습자에게 `NET_ADMIN` 을 준다. 그러면 학습자가 커널의 방화벽(nf_tables)·트래픽 제어(tc) 코드를 직접 부를 수 있다. 이 코드에서 컨테이너 탈출로 이어진 취약점이 여러 번 나왔으므로, 커널을 패치된 상태로 유지하는 것이 이 샌드박스의 운영 조건이다. 명세: [spec_linux_net_sandbox.md](../specs/spec_linux_net_sandbox.md).

## 언제

- 최소 월 1회.
- 리눅스 커널의 netfilter·nf_tables·tc 취약점 공지(Ubuntu Security Notice 의 `linux` 패키지)가 나왔을 때 바로.
- 학습자가 없는 시간에 한다(재부팅하면 모든 실습 세션이 끊긴다).

## 확인 (읽기만)

```bash
ssh -i ~/.ssh/etude_oci ubuntu@<서버>
uname -r                                   # 지금 도는 커널
apt list --upgradable 2>/dev/null | grep -E '^linux-(image|headers|generic)'   # 받을 커널이 있는지
ls /var/run/reboot-required 2>/dev/null && cat /var/run/reboot-required.pkgs   # 설치는 됐는데 재부팅을 안 했는지
systemctl is-enabled unattended-upgrades   # 보안 업데이트 자동 설치가 켜져 있는지
```

`uname -r` 이 설치된 가장 최신 커널(`ls /boot/vmlinuz-*`)과 다르거나 `/var/run/reboot-required` 가 있으면, 패치가 아직 적용되지 않은 것이다. 자동 설치만으로는 커널이 바뀌지 않고 재부팅해야 바뀐다.

## 적용

```bash
sudo apt-get update && sudo apt-get -y upgrade      # 커널 포함 보안 업데이트 설치
sudo reboot
# 다시 접속한 뒤
uname -r                                            # 새 커널인지
k3d cluster start etude                             # 재부팅 뒤 k3d 는 자동으로 안 올라온다 (guide_server_operations.md "k3d 클러스터")
cd ~/etude && docker compose -f deploy/docker-compose.prod.yml --project-directory . up -d  # 컨테이너는 restart: unless-stopped 지만 k3d 다음에 한 번 더 올린다
docker ps --format '{{.Names}}\t{{.Status}}'        # etude-db·backend·nginx·mirror 가 Up 인지
```

그 뒤 [배포 후 점검](guide_post_deploy_checklist.md)의 로그인·실습 터미널 확인을 한 번 한다. 재부팅 순서(k3d 를 먼저, compose 를 뒤에)는 `guide_server_operations.md` 의 설명을 따랐고, 이 문서의 절차 그대로 재부팅해 본 적은 아직 없다(`미검증`).

## 공개 가입 전에

사외 사용자를 받기 전에는 패치만으로 충분하지 않다. 명세의 "운영 조건 2"대로 `linux-net` 을 sysbox·gVisor 로 옮기거나 그 세트를 닫는다.
