#!/bin/sh
# PostgreSQL 공식 apt 저장소(PGDG)를 더한다. 키 출처: https://apt.postgresql.org/pub/repos/apt/ACCC4CF8.asc
# 지문 B97B0AFCAA1A47F044F244A07FCC7D46ACCC4CF8 을 확인한다(키가 바뀌면 빌드가 멈춘다).
set -e
apt-get update
DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends gnupg ca-certificates curl
curl -fsSL --retry 5 -o /tmp/pgdg.asc https://apt.postgresql.org/pub/repos/apt/ACCC4CF8.asc
gpg --show-keys --with-colons /tmp/pgdg.asc | grep -q '^fpr:::::::::B97B0AFCAA1A47F044F244A07FCC7D46ACCC4CF8:$'
gpg --dearmor -o /usr/share/keyrings/pgdg.gpg /tmp/pgdg.asc
rm -f /tmp/pgdg.asc
echo "deb [signed-by=/usr/share/keyrings/pgdg.gpg] https://apt.postgresql.org/pub/repos/apt jammy-pgdg main" > /etc/apt/sources.list.d/pgdg.list
apt-get update
