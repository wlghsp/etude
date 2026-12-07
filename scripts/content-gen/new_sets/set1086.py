import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from gen_pilot_sets import *
from os_lab import ospy, PY
# 세트 1086: OpenStack 단원 38(네트워크) 실습 3 — 서브넷 풀, 네트워크 RBAC 공유, 라우터 정적 경로, 포트 주소 바꾸기, 주소 그룹 규칙, 주소 충돌 찾기. 1065 뒤에 둔다.
# 근거: 2026-12-07 Jiho "컨텐츠 보강, 실습 보강 작업 시작하자". OpenStack 실습 비율 13.5% → 29% 목표. 실습 비율을 빨리 올리려고 퀴즈 없이 실습 6개로 짰다.
# 샌드박스 openstack(Neutron API 만, 학습자 member). 2026-12-07 클라우드 제어부에서 확인:
#   member 가 subnet pool create·subnet create --subnet-pool --prefix-length, network rbac create(access_as_shared),
#   router set --route, port set --no-fixed-ip --fixed-ip, address group create·rule --remote-address-group 을 할 수 있다.
#   이미 쓰는 주소로 포트를 만들면 409 "IP address … already allocated in subnet …". port list --fixed-ip ip-address=… 로 주인을 찾는다.
# 비교한 세트: 1061(네트워크·서브넷·라우터·보안 그룹·플로팅 IP 처음 만들기), 1065(원격 그룹 규칙·고정 IP 포트·VIP·플로팅 IP 옮기기·서브넷 DNS),
#   357·358·385(네트워크 퀴즈). 겹치지 않게 주소 계획(풀)·공유·경로·주소 바꾸기·주소 그룹·충돌을 다룬다.

def sdk(code):
    src = 'import openstack\nc = openstack.connect()\n' + code
    assert "'" not in src
    return f"{PY} -c '{src}'"

b = SetBuilder(1086, 'OpenStack 네트워크 손연습 3: 서브넷 풀로 주소 나눠 주기, 다른 팀과 네트워크 공유, 라우터 정적 경로, 포트 주소 바꾸기, 주소 그룹 규칙, 주소 충돌 찾기',
               '주소를 계획하고 나눠 쓰는 Neutron 작업을 진짜 openstack 명령으로 합니다. 서브넷 풀에서 겹치지 않는 대역을 받고, 네트워크를 한 팀에게만 공유하고, 라우터에 정적 경로를 넣고, 포트 주소를 바꾸고, 사무실 대역 묶음으로 SSH 를 열고, 이미 쓰는 주소의 주인을 찾습니다.',
               'openstack', 'OpenStack', 38, 0, '🧭',
               [{"title": "서브넷 풀(subnet pools)", "url": "https://docs.openstack.org/neutron/latest/admin/config-subnet-pools.html"},
                {"title": "네트워크 RBAC", "url": "https://docs.openstack.org/neutron/latest/admin/config-rbac.html"},
                {"title": "openstack address group 명령", "url": "https://docs.openstack.org/python-openstackclient/latest/cli/command-objects/address-group.html"}], 1086)
b.use_case = '서브넷 풀·RBAC 공유·정적 경로·주소 그룹으로 주소를 계획하고 나눠 쓰며, 주소 충돌의 주인을 바로 찾을 수 있어요.'

NET = 'n = net("app-net", "10.30.0.0/24")\n'

# 1 서브넷 풀
b.nt('서브넷 풀에서 겹치지 않는 대역 받기',
     '팀마다 서브넷 대역을 손으로 고르다 겹치는 일이 생겨, 주소를 풀에서 나눠 받기로 했습니다.\n\n'
     '1. `10.100.0.0/16` 을 담은 서브넷 풀 `team-pool` 을 만드세요(기본 길이는 `/26`).\n'
     '2. 네트워크 `svc-net` 에 서브넷 `svc-sub` 을 만들되, 대역을 직접 적지 말고 `team-pool` 에서 **`/24` 하나**를 받으세요.',
     '`openstack subnet pool create --pool-prefix 10.100.0.0/16 --default-prefix-length 26 team-pool` 로 풀을 만들고, `openstack subnet create --network svc-net --subnet-pool team-pool --prefix-length 24 svc-sub` 로 받습니다. `--subnet-range` 를 주지 않으면 풀이 비어 있는 대역을 골라 줍니다.',
     "openstack subnet pool create --pool-prefix 10.100.0.0/16 --default-prefix-length 26 team-pool\n"
     "openstack subnet create --network svc-net --subnet-pool team-pool --prefix-length 24 svc-sub\n"
     "openstack subnet show svc-sub -c cidr -c subnetpool_id\n\n"
     "# 같은 풀에서 받은 서브넷끼리는 절대 겹치지 않는다. 라우터로 이을 네트워크들은 한 풀에서 받으면 주소 충돌을 막을 수 있다\n"
     "# --prefix-length 를 빼면 풀의 기본 길이(/26)로 받는다",
     ospy('c.network.create_network(name="svc-net")\n'),
     [chk('svc-sub 가 team-pool(10.100.0.0/16)에서 받은 /24 다',
          sdk('import ipaddress\n'
              'p = c.network.find_subnet_pool("team-pool")\n'
              's = c.network.find_subnet("svc-sub")\n'
              'n = c.network.find_network("svc-net")\n'
              'ok = p and s and n and p.prefixes == ["10.100.0.0/16"] and p.default_prefix_length == 26 and s.subnet_pool_id == p.id and s.network_id == n.id '
              'and ipaddress.ip_network(s.cidr).prefixlen == 24 and ipaddress.ip_network(s.cidr).subnet_of(ipaddress.ip_network("10.100.0.0/16"))\n'
              'print("ok" if ok else "no")\n') + ' | grep -qx ok')])

# 2 RBAC 공유
PARTNER = "od -An -tx1 -N16 /dev/urandom | tr -d ' \\n' > /root/partner-project.txt"
b.nt('네트워크를 한 팀에게만 공유하기',
     '데이터 팀이 우리 네트워크 `shared-db-net` 에 자기 서버를 붙여야 합니다. 데이터 팀 프로젝트 ID 는 `/root/partner-project.txt` 에 있습니다.\n\n'
     '`shared-db-net` 을 **모든 프로젝트에 공유하지 말고**(`--share` 금지), 데이터 팀 프로젝트에게만 쓸 수 있게 공유하세요.',
     '네트워크 RBAC 정책을 만듭니다: `openstack network rbac create --type network --action access_as_shared --target-project 프로젝트ID shared-db-net`. 만든 정책은 `openstack network rbac list` 로 봅니다.',
     "p=$(cat /root/partner-project.txt)\n"
     "openstack network rbac create --type network --action access_as_shared --target-project $p shared-db-net\n"
     "openstack network rbac list --long\nopenstack network show shared-db-net -c shared\n\n"
     "# --share 는 모든 프로젝트에 열고 보통 관리자만 한다. RBAC 로 특정 프로젝트에만 열면 그 프로젝트는 이 네트워크에 포트를 만들 수 있다\n"
     "# 공유를 거두려면 openstack network rbac delete 정책ID. 상대가 이미 포트를 만들어 쓰고 있으면 거절된다",
     PARTNER + ' && ' + ospy('net("shared-db-net", "10.50.0.0/24")\n'),
     [chk('shared-db-net 이 데이터 팀에게만 access_as_shared 로 공유됐다',
          sdk('n = c.network.find_network("shared-db-net")\n'
              'p = open("/root/partner-project.txt").read().strip()\n'
              'rs = [(r.action, r.target_project_id) for r in c.network.rbac_policies(object_id=n.id)] if n else []\n'
              'print("ok" if n and not n.is_shared and rs == [("access_as_shared", p)] else "no")\n') + ' | grep -qx ok')])

# 3 정적 경로
b.nt('라우터에 정적 경로 넣기',
     '사내망 `172.20.0.0/16` 은 서비스망 안의 VPN 장비 `10.30.0.200` 을 거쳐야 닿습니다. 서버마다 경로를 넣지 않고, 서비스망의 라우터 `edge` 가 이 경로를 알게 하세요.',
     '`openstack router set --route destination=172.20.0.0/16,gateway=10.30.0.200 edge` 로 넣습니다. 다음 홉(gateway)은 라우터가 붙은 서브넷 안의 주소여야 합니다. `openstack router show edge -c routes` 로 확인합니다.',
     "openstack router show edge -c interfaces_info\n"
     "openstack router set --route destination=172.20.0.0/16,gateway=10.30.0.200 edge\n"
     "openstack router show edge -c routes\n\n"
     "# 서버의 기본 게이트웨이가 라우터라, 라우터가 172.20.0.0/16 을 VPN 장비로 넘겨 준다(서브넷 host route 는 서버에 직접 경로를 준다)\n"
     "# 다음 홉이 라우터와 이어진 서브넷 밖이면 'nexthop is not connected with router' 로 거절된다",
     ospy(NET + 'r = c.network.create_router(name="edge")\n'
          'c.network.add_interface_to_router(r, subnet_id=c.network.find_subnet("app-sub").id)\n'),
     [chk('edge 에 172.20.0.0/16 → 10.30.0.200 경로가 있다',
          '[ "$(openstack router show edge -f json | jq -c \'[.routes[] | "\\(.destination)>\\(.nexthop)"]\')" = \'["172.20.0.0/16>10.30.0.200"]\' ]')])

# 4 포트 주소 바꾸기
b.nt('서버를 다시 만들지 않고 포트 주소 바꾸기',
     '주소 계획이 바뀌어 서버 `api` 의 주소를 `10.30.0.30` 으로 옮겨야 합니다. 서버를 다시 만들지 말고 `api` 가 쓰는 **포트의 고정 IP** 만 `10.30.0.30` 하나로 바꾸세요.',
     '`openstack port list --server api` 로 포트를 찾고, `openstack port set --no-fixed-ip --fixed-ip subnet=app-sub,ip-address=10.30.0.30 포트ID` 로 바꿉니다. `--no-fixed-ip` 를 빼면 주소가 하나 더 붙습니다.',
     "p=$(openstack port list --server api -f value -c ID)\n"
     "openstack port set --no-fixed-ip --fixed-ip subnet=app-sub,ip-address=10.30.0.30 $p\n"
     "openstack port show $p -c fixed_ips\n\n"
     "# 포트 주소를 바꾸면 DHCP 가 새 주소를 준다. 서버 안에서는 DHCP 를 갱신하거나 재부팅해야 새 주소를 쓴다\n"
     "# 보안 그룹·플로팅 IP 는 포트에 붙어 있어 그대로 따라온다",
     ospy(NET + 's = c.compute.wait_for_server(srv("api", n), interval=0.5)\n'
          'open("/var/tmp/.lab_api", "w").write(s.id)\n'),
     [chk('같은 api 서버의 포트 주소가 10.30.0.30 하나다',
          sdk('s = c.compute.find_server("api")\n'
              'ps = list(c.network.ports(device_id=s.id)) if s else []\n'
              'want = open("/var/tmp/.lab_api").read().strip()\n'
              'print("ok" if s and s.id == want and len(ps) == 1 and [x["ip_address"] for x in ps[0].fixed_ips] == ["10.30.0.30"] else "no")\n') + ' | grep -qx ok')])

# 5 주소 그룹
b.nt('사무실 대역 묶음으로 SSH 열기',
     '사무실 대역이 `203.0.113.0/24`(본사)와 `198.51.100.0/24`(지사) 둘이고 앞으로 늘어날 예정입니다. 규칙마다 대역을 적지 않고, 대역을 묶은 **주소 그룹** `office` 를 만들어 보안 그룹 `bastion-sg` 의 SSH(TCP 22)를 이 주소 그룹에서만 들어오게 하세요.',
     '`openstack address group create --address 203.0.113.0/24 --address 198.51.100.0/24 office` 로 묶고, `openstack security group rule create --protocol tcp --dst-port 22 --remote-address-group office bastion-sg` 로 규칙을 만듭니다. 대역이 늘면 `openstack address group set --address … office` 로 그룹만 고칩니다.',
     "openstack address group create --address 203.0.113.0/24 --address 198.51.100.0/24 office\n"
     "openstack security group rule create --protocol tcp --dst-port 22 --remote-address-group office bastion-sg\n"
     "openstack security group rule list bastion-sg --ingress\n\n"
     "# 주소 그룹을 고치면 그것을 쓰는 모든 규칙에 바로 반영된다. 대역 목록을 한 곳에서 관리한다\n"
     "# 원격 그룹(--remote-group)은 '그 보안 그룹이 붙은 포트', 주소 그룹은 '이 대역들' 이다",
     ospy('c.network.create_security_group(name="bastion-sg")\n'),
     [chk('office 가 두 대역이고 bastion-sg 들어오는 규칙은 22 하나로 office 를 가리킨다',
          sdk('g = c.network.find_address_group("office")\n'
              's = c.network.find_security_group("bastion-sg")\n'
              'rs = [r for r in c.network.security_group_rules(security_group_id=s.id) if r.direction == "ingress"] if s else []\n'
              'ok = g and sorted(g.addresses) == ["198.51.100.0/24", "203.0.113.0/24"] and len(rs) == 1 and rs[0].protocol == "tcp" '
              'and (rs[0].port_range_min, rs[0].port_range_max) == (22, 22) and rs[0].remote_address_group_id == g.id and not rs[0].remote_ip_prefix\n'
              'print("ok" if ok else "no")\n') + ' | grep -qx ok')])

# 6 주소 충돌
b.nt('이미 쓰는 주소의 주인 찾기',
     '새 DB 용 포트 `new-db` 를 `app-net` 에 주소 `10.30.0.77` 로 만들려는데 "already allocated" 오류가 납니다.\n\n'
     '1. 그 주소를 쓰고 있는 포트의 **이름**을 `/tmp/owner.txt` 에 적으세요.\n'
     '2. 그 포트가 어느 서버에도 붙지 않은 남은 포트라면 지우고, `new-db` 를 `10.30.0.77` 로 만드세요. 서버에 붙은 포트는 지우면 안 됩니다.',
     '`openstack port list --fixed-ip ip-address=10.30.0.77` 로 주소의 주인을 찾습니다. `openstack port show 포트 -c device_id -c device_owner` 가 비어 있으면 어디에도 붙지 않은 포트입니다.',
     "openstack port create --network app-net --fixed-ip subnet=app-sub,ip-address=10.30.0.77 new-db 2>&1 | tail -1   # already allocated\n"
     "openstack port list --fixed-ip ip-address=10.30.0.77 -f value -c Name > /tmp/owner.txt\n"
     "openstack port show $(cat /tmp/owner.txt) -c device_id -c device_owner\n"
     "openstack port delete $(cat /tmp/owner.txt)\n"
     "openstack port create --network app-net --fixed-ip subnet=app-sub,ip-address=10.30.0.77 new-db\n\n"
     "# 서버를 지울 때 미리 만든 포트는 남는다. 이런 남은 포트가 주소를 붙잡아 충돌을 만든다\n"
     "# device_owner 가 compute:nova 면 서버, network:router_interface 면 라우터, network:dhcp 면 DHCP 포트다",
     ospy(NET + 'import random\n'
          'nm = random.choice(["old-db-port", "tmp-migrate", "db-2024"])\n'
          'c.network.create_port(network_id=n.id, name=nm, fixed_ips=[{"subnet_id": c.network.find_subnet("app-sub").id, "ip_address": "10.30.0.77"}])\n'
          'p2 = c.network.create_port(network_id=n.id, name="db-live")\n'
          's = c.compute.create_server(name="db-live", flavor_id="m1.tiny", image_id=img, networks=[{"port": p2.id}])\n'
          'c.compute.wait_for_server(s, interval=0.5)\n'
          'open("/var/tmp/.lab_owner", "w").write(nm)\n'),
     [chk('주인 이름을 맞게 적었다', '[ "$(tr -d " \\n" < /tmp/owner.txt)" = "$(cat /var/tmp/.lab_owner)" ]'),
      chk('new-db 가 10.30.0.77 을 갖고 db-live 의 포트는 그대로다',
          sdk('p = c.network.find_port("new-db")\n'
              'l = c.network.find_port("db-live")\n'
              's = c.compute.find_server("db-live")\n'
              'old = open("/var/tmp/.lab_owner").read().strip()\n'
              'ok = p and l and s and [x["ip_address"] for x in p.fixed_ips] == ["10.30.0.77"] and l.device_id == s.id and c.network.find_port(old) is None\n'
              'print("ok" if ok else "no")\n') + ' | grep -qx ok')])

if __name__ == '__main__':
    preview(b)
