# OpenStack 실습 세트(sandbox 'openstack', 1060~)의 setup 도우미. docs/specs/spec_openstack_lab.md
# setup 은 학습자 자격(OS_CLOUD=etude)으로 학습자 컨테이너 안에서 돈다. 문제마다 새 프로젝트를 받으므로 지울 것은 없다.
# openstack 명령은 한 번에 약 1.6초(파이썬 기동 + 인증)라, 여러 자원을 만드는 setup 은 openstacksdk 로 한 번에 만든다
# (명령 5번 약 15초 → 약 4초, 2026-12-04 로컬 제어부에서 확인). 채점(체크)은 학습자가 읽을 수 있게 openstack 명령으로 쓴다.

PY = '/opt/osc/bin/python'  # 학습자 이미지(Dockerfile.client)의 openstackclient venv

PRELUDE = '''import openstack
c = openstack.connect()
img = c.image.find_image("cirros").id
def net(name, cidr):
    n = c.network.create_network(name=name)
    c.network.create_subnet(network_id=n.id, ip_version=4, cidr=cidr, name=name.replace("-net", "-sub"))
    return n
def srv(name, n, flavor="m1.tiny", wait=False):
    s = c.compute.create_server(name=name, flavor_id=flavor, image_id=img, networks=[{"uuid": n.id}])
    return c.compute.wait_for_server(s, interval=0.5) if wait else s
'''


def ospy(code):
    """PRELUDE 뒤에 code 를 붙여 학습자 컨테이너의 파이썬으로 돌리는 셸 한 줄. 작은따옴표는 셸 인용과 겹쳐 쓰지 않는다."""
    src = PRELUDE + code
    assert "'" not in src, '작은따옴표 대신 큰따옴표를 쓰세요'
    return f"{PY} -c '{src}'"
