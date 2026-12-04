# Etude OpenStack 실습 제어부 이미지 (Keystone·Glance·Placement·Nova·Neutron 한 이미지). 명세: docs/specs/spec_openstack_lab.md
# 버전은 upper-constraints.txt(2026.2 고정 커밋)와 아래 고정 버전으로 정한다. 사설 CA 가 필요한 빌드 환경만 --secret id=pipca,src=<CA 파일> 을 준다.
FROM python:3.12-slim
COPY upper-constraints.txt /opt/etude-os/upper-constraints.txt
COPY etude_fake /opt/etude-os/etude_fake
RUN --mount=type=secret,id=pipca sh -c 'set -e; if [ -f /run/secrets/pipca ]; then export PIP_CERT=/run/secrets/pipca; fi; \
    pip install --no-cache-dir --prefer-binary -c /opt/etude-os/upper-constraints.txt \
      keystone==30.0.0 glance==33.0.0 openstack-placement==16.0.0 nova==34.0.0 neutron==29.0.0 \
      python-openstackclient openstacksdk gunicorn PyMySQL; \
    pip install --no-cache-dir --no-build-isolation /opt/etude-os/etude_fake'
COPY etc /opt/etude-os/etc
COPY bin/etude_os_wsgi.py /opt/etude-os/etude_os_wsgi.py
COPY bin/etude-os-run bin/etude-os-health bin/etude-os-db-sync bin/etude-os-register bin/etude-os-session /usr/local/bin/
RUN chmod 755 /usr/local/bin/etude-os-*
