import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from gen_pilot_sets import *
from os_lab import ospy, PY
# 세트 1065: OpenStack 단원 38(네트워크) 실습 2 — 보안 그룹끼리 허용, 고정 IP 포트, VIP 용 허용 주소 쌍, 플로팅 IP 옮기기, 서브넷 DNS·경로. 1061 뒤에 둔다.
# 근거: 2026-12-07 Jiho "컨텐츠 보강, 실습 보강 작업 시작하자". OpenStack 실습 비율 13.5% → 29% 목표(lab-ratio-remaining).
# 샌드박스 openstack(공유 미니 클라우드, Neutron 은 API 만, 학습자는 member). 2026-12-07 클라우드 제어부에서 확인:
#   --remote-group 규칙, port create --fixed-ip, server create --port, port set --allowed-address, floating ip set --port,
#   subnet set --dns-nameserver·--host-route 가 모두 된다. 포트 보안을 끈 포트에는 허용 주소 쌍을 둘 수 없다(409).
#   rule list 는 원격 그룹 규칙의 IP Range 를 0.0.0.0/0 으로 보여 준다(원격 그룹 열을 함께 본다).
# 비교한 세트: 1061(네트워크·서브넷·라우터·web-sg 규칙·플로팅 IP 붙이기), 357·358·385(네트워크 퀴즈), 620(Octavia·QoS·라우터 HA, 샘플 읽기).
#   1061 은 처음 만드는 법을 다뤘다. 여기서는 운영 중 자주 하는 일(그룹끼리 허용, 고정 주소, VIP, 장애 때 주소 옮기기, 서브넷 설정 바꾸기)을 한다.

def sdk(code):
    """채점용: openstacksdk 한 번으로 여러 자원을 읽어 한 줄을 찍는다(openstack 명령 여러 번은 15초를 넘길 수 있다)."""
    src = 'import openstack\nc = openstack.connect()\n' + code
    assert "'" not in src
    return f"{PY} -c '{src}'"

b = SetBuilder(1065, 'OpenStack 네트워크 손연습 2: 보안 그룹끼리 허용, 고정 IP 포트, VIP 허용 주소, 플로팅 IP 옮기기, 서브넷 DNS·경로',
               '운영 중에 자주 하는 Neutron 작업을 진짜 openstack 명령으로 합니다. IP 대신 보안 그룹으로 DB 접근을 열고, 고정 주소 포트로 서버를 만들고, 두 서버가 나눠 쓰는 가상 IP 를 허용하고, 고장 난 서버의 플로팅 IP 를 다른 서버로 옮기고, 서브넷의 DNS 와 경로를 바꿉니다.',
               'openstack', 'OpenStack', 38, 0, '🔀',
               [{"title": "openstack security group rule 명령", "url": "https://docs.openstack.org/python-openstackclient/latest/cli/command-objects/security-group-rule.html"},
                {"title": "openstack port 명령", "url": "https://docs.openstack.org/python-openstackclient/latest/cli/command-objects/port.html"},
                {"title": "허용 주소 쌍(allowed address pairs) API", "url": "https://docs.openstack.org/api-ref/network/v2/#allowed-address-pairs"}], 1065)
b.use_case = 'DB 접근을 보안 그룹으로 열고, 고정 IP·VIP·플로팅 IP 장애 조치와 서브넷 DNS·경로 변경을 운영 중에 바로 할 수 있어요.'

# 1 보안 그룹끼리
b.nt('IP 대신 보안 그룹으로 DB 접근 열기',
     '보안 그룹 `db-sg` 는 지금 MySQL(TCP 3306)을 어디서나(`0.0.0.0/0`) 열어 두었습니다. 웹 서버는 자동으로 늘었다 줄어 주소가 계속 바뀝니다.\n\n'
     '`db-sg` 의 3306 을 **보안 그룹 `web-sg` 가 붙은 포트에서만** 들어오게 바꾸세요. 어디서나 열린 3306 규칙은 없애고, `db-sg` 의 다른 규칙은 그대로 둡니다.',
     '`openstack security group rule create --protocol tcp --dst-port 3306 --remote-group web-sg db-sg` 는 "web-sg 가 붙은 포트에서 오는 것" 을 허용합니다. 지울 규칙의 ID 는 `openstack security group rule list db-sg` 에서 찾아 `openstack security group rule delete ID` 로 지웁니다.',
     "openstack security group rule list db-sg --ingress\n"
     "openstack security group rule create --protocol tcp --dst-port 3306 --remote-group web-sg db-sg\n"
     "openstack security group rule list db-sg --ingress -f value -c ID -c 'Port Range' -c 'Remote Security Group' | awk '$2==\"3306:3306\" && $3==\"None\" {print $1}' | xargs openstack security group rule delete\n"
     "openstack security group rule list db-sg --ingress\n\n"
     "# 원격 그룹 규칙은 그 그룹이 붙은 포트들의 주소를 Neutron 이 따라가며 허용한다. 서버가 늘고 줄어도 규칙을 고칠 필요가 없다\n"
     "# rule list 는 원격 그룹 규칙의 IP Range 도 0.0.0.0/0 으로 보여 주니 Remote Security Group 열을 함께 본다",
     ospy('w = c.network.create_security_group(name="web-sg")\n'
          'd = c.network.create_security_group(name="db-sg")\n'
          'c.network.create_security_group_rule(security_group_id=d.id, direction="ingress", ethertype="IPv4", protocol="tcp", port_range_min=3306, port_range_max=3306, remote_ip_prefix="0.0.0.0/0")\n'
          'c.network.create_security_group_rule(security_group_id=d.id, direction="ingress", ethertype="IPv4", protocol="tcp", port_range_min=9104, port_range_max=9104, remote_ip_prefix="10.0.9.0/24")\n'),
     [chk('db-sg 들어오는 규칙이 3306(web-sg 에서)과 9104(그대로) 둘이다',
          'w=$(openstack security group show web-sg -f value -c id) && '
          '[ "$(openstack security group rule list db-sg --ingress -f value -c "IP Protocol" -c "Port Range" -c "Remote Security Group" -c "IP Range" | sed "s/ 0.0.0.0\\/0 / ANY /" | sort | tr "\\n" "|")" = "$(printf "tcp ANY 3306:3306 %s\\ntcp 10.0.9.0/24 9104:9104 None\\n" "$w" | sort | tr "\\n" "|")" ]')])

# 2 고정 IP 포트
b.nt('고정 IP 포트를 먼저 만들고 서버에 붙이기',
     'DB 서버는 다른 서버 설정에 주소가 적혀 있어 **항상 `10.30.0.50`** 이어야 합니다. 서버를 다시 만들어도 주소가 바뀌지 않게, 포트를 먼저 만들어 두고 서버에 붙이려 합니다.\n\n'
     '네트워크 `app-net`(서브넷 `app-sub`)에 주소 `10.30.0.50`, 보안 그룹 `db-sg` 인 포트 `db-port` 를 만들고, 이 포트로 서버 `db1`(플레이버 `m1.tiny`, 이미지 `cirros`)을 만들어 `ACTIVE` 로 만드세요.',
     '`openstack port create --network app-net --fixed-ip subnet=app-sub,ip-address=10.30.0.50 --security-group db-sg db-port` 로 포트를 만들고, `openstack server create … --port db-port` 로 서버에 붙입니다(`--network` 대신 `--port`).',
     "openstack port create --network app-net --fixed-ip subnet=app-sub,ip-address=10.30.0.50 --security-group db-sg db-port\n"
     "openstack server create --flavor m1.tiny --image cirros --port db-port --wait db1\n"
     "openstack server show db1 -c addresses -c status\n\n"
     "# 서버가 만든 포트는 서버를 지우면 함께 지워지지만, 미리 만든 포트는 남는다. 서버를 다시 만들 때 같은 포트를 붙이면 주소·MAC·보안 그룹이 그대로다\n"
     "# 보안 그룹은 서버가 아니라 포트에 붙는다. --port 로 만들면 server create 의 --security-group 은 쓰지 않는다",
     ospy('n = net("app-net", "10.30.0.0/24")\n'
          'c.network.create_security_group(name="db-sg")\n'),
     [chk('db1 이 ACTIVE 이고 db-port(10.30.0.50, db-sg)를 쓴다',
          sdk('s = c.compute.find_server("db1")\n'
              'p = c.network.find_port("db-port")\n'
              'g = c.network.find_security_group("db-sg")\n'
              'ok = s and p and g and s.status == "ACTIVE" and p.device_id == s.id and [x["ip_address"] for x in p.fixed_ips] == ["10.30.0.50"] and p.security_group_ids == [g.id]\n'
              'print("ok" if ok else "no")\n') + ' | grep -qx ok')])

# 3 VIP
b.nt('두 서버가 나눠 쓰는 가상 IP(VIP) 허용하기',
     '`lb1`, `lb2` 두 서버가 keepalived 로 가상 IP `10.30.0.100` 을 주고받습니다. 그런데 Neutron 은 포트에 할당된 주소가 아닌 주소로 나가는 패킷을 막아서(포트 보안) VIP 로 통신이 안 됩니다.\n\n'
     '1. 다른 서버가 이 주소를 받지 않게, `app-net` 에 주소 `10.30.0.100` 인 포트 `vip` 를 만들어 주소를 잡아 두세요(서버에는 붙이지 않습니다).\n'
     '2. `lb1`, `lb2` 의 포트에 `10.30.0.100` 을 **허용 주소**로 더하세요. 포트 보안은 끄지 않습니다.',
     '서버의 포트는 `openstack port list --server lb1` 로 찾습니다. `openstack port set --allowed-address ip-address=10.30.0.100 포트ID` 로 허용 주소 쌍을 더합니다. 포트 보안을 끄는 것(`--disable-port-security`)은 모든 주소를 허용해 버려 쓰지 않습니다.',
     "openstack port create --network app-net --fixed-ip subnet=app-sub,ip-address=10.30.0.100 vip\n"
     "for s in lb1 lb2; do\n  p=$(openstack port list --server $s -f value -c ID)\n  openstack port set --allowed-address ip-address=10.30.0.100 $p\ndone\n"
     "openstack port show $(openstack port list --server lb1 -f value -c ID) -c allowed_address_pairs\n\n"
     "# 허용 주소 쌍은 '이 포트가 이 주소로도 보낼 수 있다' 는 예외다. 포트 보안을 끄면 보안 그룹까지 꺼져 위험하다\n"
     "# VIP 를 바깥에서 쓰려면 플로팅 IP 를 vip 포트에 붙인다",
     ospy('n = net("app-net", "10.30.0.0/24")\n'
          'a = srv("lb1", n)\nb = srv("lb2", n)\n'
          'c.compute.wait_for_server(a, interval=0.5)\nc.compute.wait_for_server(b, interval=0.5)\n'),
     [chk('vip 포트가 10.30.0.100 을 잡고 있고 서버에 붙지 않았다',
          sdk('p = c.network.find_port("vip")\n'
              'print("ok" if p and [x["ip_address"] for x in p.fixed_ips] == ["10.30.0.100"] and not p.device_id else "no")\n') + ' | grep -qx ok'),
      chk('lb1·lb2 포트에 10.30.0.100 이 허용 주소로 있고 포트 보안은 켜져 있다',
          sdk('r = []\n'
              'for n in ("lb1", "lb2"):\n'
              '    s = c.compute.find_server(n)\n'
              '    ps = list(c.network.ports(device_id=s.id)) if s else []\n'
              '    r.append(len(ps) == 1 and ps[0].is_port_security_enabled and "10.30.0.100" in [x["ip_address"] for x in ps[0].allowed_address_pairs])\n'
              'print("ok" if all(r) else "no")\n') + ' | grep -qx ok')])

# 4 플로팅 IP 옮기기
b.nt('고장 난 서버의 플로팅 IP 를 다른 서버로 옮기기',
     '고객이 접속하는 플로팅 IP 는 지금 서버 `web1` 에 붙어 있습니다. `web1` 이 고장 나 대기 서버 `web2` 로 넘기려 합니다.\n\n'
     '**같은 플로팅 IP 주소**를 `web2` 로 옮기세요. 새 플로팅 IP 를 받으면 고객이 접속하는 주소가 바뀌니 안 됩니다. `web1` 은 지우지 말고 조사용으로 둡니다.',
     '`openstack floating ip list` 로 지금 주소와 붙은 고정 IP 를 봅니다. `openstack server remove floating ip web1 주소` 로 떼고 `openstack server add floating ip web2 주소` 로 붙이거나, `openstack floating ip set --port web2의포트 주소` 로 한 번에 옮깁니다.',
     "openstack floating ip list\n"
     "ip=$(openstack floating ip list -f value -c 'Floating IP Address')\n"
     "openstack server remove floating ip web1 $ip\nopenstack server add floating ip web2 $ip\n"
     "openstack floating ip list\n\n"
     "# 플로팅 IP 는 프로젝트에 남아 있는 한 주소가 그대로라, 서버를 바꿔도 DNS·고객 설정을 고칠 필요가 없다\n"
     "# 지우고(release) 새로 받으면 다른 주소가 올 수 있다. 장애 조치 때는 떼고 붙이기만 한다",
     ospy('n = net("app-net", "10.30.0.0/24")\n'
          'pub = c.network.find_network("public")\n'
          'r = c.network.create_router(name="edge", external_gateway_info={"network_id": pub.id})\n'
          'c.network.add_interface_to_router(r, subnet_id=c.network.find_subnet("app-sub").id)\n'
          'a = srv("web1", n)\nb = srv("web2", n)\n'
          'a = c.compute.wait_for_server(a, interval=0.5)\nc.compute.wait_for_server(b, interval=0.5)\n'
          'p = list(c.network.ports(device_id=a.id))[0]\n'
          'f = c.network.create_ip(floating_network_id=pub.id, port_id=p.id)\n'
          'open("/var/tmp/.lab_fip", "w").write(f.floating_ip_address)\n'),
     [chk('같은 주소가 web2 에 붙었고 플로팅 IP 는 하나뿐이며 web1 은 남아 있다',
          sdk('s1 = c.compute.find_server("web1")\ns2 = c.compute.find_server("web2")\n'
              'fs = list(c.network.ips())\n'
              'p2 = [p.id for p in c.network.ports(device_id=s2.id)] if s2 else []\n'
              'want = open("/var/tmp/.lab_fip").read().strip()\n'
              'print("ok" if s1 and len(fs) == 1 and fs[0].floating_ip_address == want and fs[0].port_id in p2 else "no")\n') + ' | grep -qx ok')])

# 5 서브넷 DNS·경로
b.nt('서브넷의 DNS 서버와 정적 경로 바꾸기',
     '사내 DNS 를 쓰도록 바꾸고, 사내망 `172.16.0.0/16` 은 VPN 장비(`10.30.0.254`)를 거쳐 가게 하려 합니다. 서버마다 손으로 고치지 않고, DHCP 가 나눠 주도록 서브넷 `app-sub` 을 바꾸세요.\n\n'
     '- DNS 서버는 `10.30.0.53` **하나만**(지금 있는 `8.8.8.8` 은 뺍니다)\n- 정적 경로: 목적지 `172.16.0.0/16`, 다음 홉 `10.30.0.254`',
     '`openstack subnet set` 에 `--no-dns-nameservers`(있던 것 모두 빼기), `--dns-nameserver 주소`, `--host-route destination=…,gateway=…` 를 줍니다. `openstack subnet show app-sub -c dns_nameservers -c host_routes` 로 확인합니다.',
     "openstack subnet show app-sub -c dns_nameservers -c host_routes\n"
     "openstack subnet set --no-dns-nameservers --dns-nameserver 10.30.0.53 --host-route destination=172.16.0.0/16,gateway=10.30.0.254 app-sub\n"
     "openstack subnet show app-sub -c dns_nameservers -c host_routes\n\n"
     "# 서브넷 설정은 DHCP 로 나가므로 이미 떠 있는 서버는 DHCP 갱신(또는 재부팅) 뒤에 반영된다\n"
     "# --dns-nameserver 만 주면 기존 값에 더해진다. 바꾸려면 --no-dns-nameservers 를 함께 준다",
     ospy('nn = c.network.create_network(name="app-net")\n'
          'c.network.create_subnet(network_id=nn.id, ip_version=4, cidr="10.30.0.0/24", name="app-sub", dns_nameservers=["8.8.8.8"])\n'),
     [chk('DNS 는 10.30.0.53 하나, 경로는 172.16.0.0/16 → 10.30.0.254 하나다',
          '[ "$(openstack subnet show app-sub -f json | jq -c \'[.dns_nameservers, [.host_routes[] | "\\(.destination)>\\(.nexthop)"]]\')" = \'[["10.30.0.53"],["172.16.0.0/16>10.30.0.254"]]\' ]')])

b.choice('VIP 를 위해 포트 보안을 꺼도 될까',
         'keepalived VIP 가 동작하지 않자 한 동료가 "lb 서버 포트의 포트 보안을 끄면 된다" 고 합니다. 이 방법의 문제는?',
         '포트 보안이 막는 것과, 함께 꺼지는 것을 떠올려 보세요.',
         ['보안 그룹도 함께 꺼져 모든 트래픽이 들어오고, 위조 주소로도 보낼 수 있게 된다', 'VIP 가 오히려 동작하지 않게 된다', '플로팅 IP 를 더는 붙일 수 없다', '포트 보안은 관리자만 끌 수 있어 오류가 난다'], 0,
         '포트 보안을 끄면 주소 위조 방지와 보안 그룹이 함께 꺼져, 그 포트는 어떤 주소로든 보내고 무엇이든 받습니다. 필요한 주소만 허용 주소 쌍으로 더하면 보안 그룹은 그대로 둔 채 VIP 만 허용할 수 있습니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    1: EX + '''openstack security group rule create --protocol tcp --dst-port 3306 --remote-group web-sg db-sg
openstack security group rule list db-sg --ingress

# Port Range 가 3306:3306 이고 Remote Security Group 이 None 인 줄이 옛 규칙이다. 그 ID 로 지운다
openstack security group rule delete 7911b6e3-a1c9-49d5-a7b2-8b5d57bd0a8b
openstack security group rule list db-sg --ingress

# 원격 그룹 규칙은 그 그룹이 붙은 포트들의 주소를 Neutron 이 따라가며 허용한다. 서버가 늘고 줄어도 규칙을 고칠 필요가 없다
# rule list 는 원격 그룹 규칙의 IP Range 도 0.0.0.0/0 으로 보여 주니 Remote Security Group 열을 함께 본다''',
    3: EX + '''openstack port create --network app-net --fixed-ip subnet=app-sub,ip-address=10.30.0.100 vip

# 두 서버의 포트 ID 를 찾는다
openstack port list --server lb1
openstack port list --server lb2

# 찾은 포트마다 허용 주소를 더한다
openstack port set --allowed-address ip-address=10.30.0.100 c905b37a-f555-4cfd-8823-d60638b12030
openstack port set --allowed-address ip-address=10.30.0.100 3261fe2f-4eca-4e8f-8bbe-44abfc68961d
openstack port show c905b37a-f555-4cfd-8823-d60638b12030 -c allowed_address_pairs

# 허용 주소 쌍은 '이 포트가 이 주소로도 보낼 수 있다' 는 예외다. 포트 보안을 끄면 보안 그룹까지 꺼져 위험하다
# VIP 를 바깥에서 쓰려면 플로팅 IP 를 vip 포트에 붙인다''',
})

if __name__ == '__main__':
    preview(b)
