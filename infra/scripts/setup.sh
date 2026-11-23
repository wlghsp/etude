#!/bin/bash
set -e

# inotify 한도: systemd 실습 컨테이너·k3s·containerd 가 root 의 inotify 인스턴스를 나눠 쓴다.
# 기본 128 이면 한도에 닿아 systemd 실습이 "Too many open files" 로 시작하지 못한다 (2026-11-23 운영에서 root 가 128 을 다 씀)
sudo tee /etc/sysctl.d/99-etude-inotify.conf > /dev/null << 'EOF'
fs.inotify.max_user_instances = 1024
fs.inotify.max_user_watches = 524288
EOF
sudo sysctl -p /etc/sysctl.d/99-etude-inotify.conf

# Docker
curl -fsSL https://get.docker.com | sh
sudo usermod -aG docker ubuntu
sudo systemctl enable docker

# Docker Compose
sudo apt-get install -y docker-compose-plugin

# kubectl
curl -LO "https://dl.k8s.io/release/$(curl -L -s https://dl.k8s.io/release/stable.txt)/bin/linux/arm64/kubectl"
chmod +x kubectl
sudo mv kubectl /usr/local/bin/kubectl

# k3d
curl -s https://raw.githubusercontent.com/k3d-io/k3d/main/install.sh | bash

# k3d 이미지 사전 pull (클러스터 최초 기동 시 pull 대기시간 제거)
docker pull rancher/k3s:latest
docker pull rancher/k3d-proxy:latest

# vcluster CLI (Phase 10 — k8s-isolated sandbox 타입용)
curl -L -o vcluster "https://github.com/loft-sh/vcluster/releases/latest/download/vcluster-linux-arm64"
chmod +x vcluster
sudo mv vcluster /usr/local/bin/vcluster

# vcluster 이미지 사전 pull (pool 재보충 시 pull 대기시간 제거)
docker pull ghcr.io/loft-sh/vcluster-pro:0.35.1

# sandbox 테이블이 참조하는 외부 이미지 사전 pull
# (etude-k8s, etude-ssh는 Step 5에서 직접 빌드하므로 여기 포함하지 않음)
docker pull ubuntu:latest
docker pull docker:dind

# Node.js 20 (프론트 빌드용)
curl -fsSL https://deb.nodesource.com/setup_20.x | sudo -E bash -
sudo apt-get install -y nodejs

# k3d 재부팅 자동 시작 (systemd 서비스)
sudo tee /etc/systemd/system/k3d-etude.service > /dev/null << 'EOF'
[Unit]
Description=k3d etude cluster
After=docker.service
Requires=docker.service

[Service]
Type=oneshot
RemainAfterExit=yes
ExecStart=/usr/local/bin/k3d cluster start etude
ExecStop=/usr/local/bin/k3d cluster stop etude
User=ubuntu

[Install]
WantedBy=multi-user.target
EOF
sudo systemctl daemon-reload
sudo systemctl enable k3d-etude

echo "Setup complete. Log out and back in for docker group to take effect."