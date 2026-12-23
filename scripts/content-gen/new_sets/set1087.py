import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from gen_pilot_sets import *
from os_lab import ospy, PY
# 세트 1087: OpenStack 단원 40(인증과 운영) 실습 3 — 오류를 읽고 푸는 손연습: 401·403·409 가르기, 네트워크 쿼터, 쓰는 중인 보안 그룹·서브넷 지우기,
#   플로팅 IP 쿼터, 남은 쿼터 계산. 1064 뒤에 둔다. 실습 6개(퀴즈 없음).
# 근거: 2026-12-07 Jiho "컨텐츠 보강, 실습 보강 작업 시작하자". OpenStack 실습 비율 13.5% → 29% 목표.
# 샌드박스 openstack(학습자 member, 쿼터: 네트워크 3·플로팅 IP 2·포트 20). 2026-12-07 클라우드 제어부에서 확인:
#   네트워크 4번째 → 409 "Quota exceeded for resources: ['network']", 플로팅 IP 3번째 → 409 "… ['floatingip']".
#   포트가 쓰는 보안 그룹 삭제 → 409 "Security Group … in use", 라우터에 붙은 서브넷 삭제 → 409 "Unable to complete operation on subnet …".
#   default 보안 그룹 삭제 → 409 "Insufficient rights for removing default security group". user list → 403. 틀린 비밀번호 → 401.
#   quota show --usage -f json 이 Resource·Limit·In Use 를 준다(networks, ports, floating_ips …).
# 비교한 세트: 1062(Nova 쿼터·ERROR fault), 1064(openrc 401 고치기·자격), 586(볼륨 삭제 불가·401·403 상황집, 샘플 읽기), 362(인증 정보·로그 퀴즈).
#   1062 는 Nova 쿼터, 여기는 Neutron 쿼터와 "쓰는 중이라 못 지움"(409) 을 진짜로 만난다.

def sdk(code):
    src = 'import openstack\nc = openstack.connect()\n' + code
    assert "'" not in src
    return f"{PY} -c '{src}'"

def put(path, text):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"

b = SetBuilder(1087, 'OpenStack 오류 풀기 손연습: 401·403·409 가르기, 네트워크 쿼터, 쓰는 중인 보안 그룹·서브넷 지우기, 플로팅 IP 쿼터, 남은 쿼터 계산',
               '현장에서 가장 자주 보는 OpenStack 오류를 내 프로젝트에서 진짜로 만나고 풉니다. 상태 코드로 인증·권한·충돌을 가르고, 쿼터에 막힌 네트워크·플로팅 IP 를 정리해 다시 만들고, 쓰는 중이라 지워지지 않는 보안 그룹과 서브넷을 순서대로 떼어 지우고, 남은 쿼터를 계산합니다.',
               'openstack', 'OpenStack', 40, 0, '🧯',
               [{"title": "OpenStack API 오류 코드", "url": "https://docs.openstack.org/api-guide/compute/faults.html"},
                {"title": "openstack quota 명령", "url": "https://docs.openstack.org/python-openstackclient/latest/cli/command-objects/quota.html"},
                {"title": "Neutron 쿼터", "url": "https://docs.openstack.org/neutron/latest/admin/ops-quotas.html"}], 1087)
b.use_case = '401·403·409 를 바로 가르고, 쿼터 초과와 "사용 중이라 못 지움" 오류를 의존 관계를 따라 풀 수 있어요.'

NET = 'n = net("app-net", "10.30.0.0/24")\n'

# 1 401·403·409
BADRC = "sed \"s/^export OS_PASSWORD=.*/export OS_PASSWORD='wrong-password-2026'/\" /root/openrc > /root/bad-openrc"
CMDS = ("1  env -u OS_CLOUD sh -c '. /root/bad-openrc; openstack token issue'\n"
        "2  openstack user list\n"
        "3  openstack security group delete default\n")
b.nt('상태 코드로 인증·권한·충돌 가르기',
     '`/root/cmds.txt` 에 번호가 붙은 명령 세 개가 있습니다. 하나씩 직접 돌려 보고, 각각 어떤 HTTP 상태 코드로 실패하는지 `/tmp/codes.txt` 에 `번호 코드` 꼴로 한 줄에 하나씩 적으세요. 예: `1 500`\n\n'
     '그리고 세 오류가 각각 무엇 때문인지 생각해 보세요: 누구인지 모름(인증), 누구인지는 알지만 허락 안 됨(권한), 지금 상태와 부딪힘(충돌).',
     '오류 메시지에 `(HTTP 401)`, `403: Client Error`, `ConflictException: 409` 처럼 코드가 나옵니다. 401 은 인증 실패, 403 은 권한(정책) 거부, 409 는 자원의 현재 상태와 충돌입니다.',
     "cat /root/cmds.txt\n"
     "env -u OS_CLOUD sh -c '. /root/bad-openrc; openstack token issue' 2>&1 | tail -1   # (HTTP 401)\n"
     "openstack user list 2>&1 | tail -1                                                # 403: 사용자 목록은 관리자 권한\n"
     "openstack security group delete default 2>&1 | head -1                             # 409: default 보안 그룹은 못 지움\n"
     "printf '1 401\\n2 403\\n3 409\\n' > /tmp/codes.txt\n\n"
     "# 401 은 자격(비밀번호·토큰)을 고치고, 403 은 권한이 있는 사람에게 부탁하거나 다른 방법을 찾고, 409 는 자원 상태를 먼저 바꾼다\n"
     "# 같은 403 이라도 정책 거부(policy)와 쿼터 초과(Nova)가 있으니 메시지를 끝까지 읽는다",
     BADRC + ' && ' + put('/root/cmds.txt', CMDS),
     [chk('세 코드가 맞다', '[ "$(grep -v "^$" /tmp/codes.txt | tr -s " " | sort | tr "\\n" "|")" = "1 401|2 403|3 409|" ]')])

# 2 네트워크 쿼터
b.nt('네트워크 쿼터에 막혔을 때 안 쓰는 네트워크 정리하기',
     '네트워크 `new-net` 을 만들어야 하는데 오류가 납니다. 오류를 읽고 원인을 해결한 뒤 `new-net` 을 만드세요.\n\n'
     '지금 있는 네트워크 중 **서브넷도 포트도 없는**(아무도 쓰지 않는) 것만 지울 수 있습니다. 쓰고 있는 네트워크는 지우면 안 됩니다.',
     '`Quota exceeded for resources: [\'network\']` 는 네트워크 수 쿼터(이 프로젝트는 3개)가 찼다는 뜻입니다. `openstack network list` 의 Subnets 열과 `openstack port list --network 이름` 으로 쓰는 중인지 봅니다.',
     "openstack network create new-net 2>&1 | tail -1    # 409 Quota exceeded for resources: ['network']\n"
     "openstack quota show --usage -c Resource -c Limit -c 'In Use' | grep network\n"
     "openstack network list -c Name -c Subnets\n"
     "for n in $(openstack network list -f value -c Name); do echo \"$n $(openstack port list --network $n -f value -c ID | wc -l)\"; done\n"
     "openstack network delete old-test\nopenstack network create new-net\n\n"
     "# Neutron 쿼터 초과는 409 다(Nova 의 서버 쿼터 초과는 403). 쿼터를 늘리는 것은 관리자 일이라, 먼저 안 쓰는 자원을 정리한다\n"
     "# 서브넷이나 포트가 남은 네트워크는 지우기 전에 그것들을 먼저 지워야 한다",
     ospy(NET + 'd = net("db-net", "10.31.0.0/24")\n'
          'c.network.create_port(network_id=d.id, name="db-vip")\n'
          'c.network.create_network(name="old-test")\n'
          'c.compute.wait_for_server(srv("api", n), interval=0.5)\n'),
     [chk('old-test 만 지워졌고 new-net 이 있으며 쓰던 자원은 그대로다',
          sdk('nn = sorted(x.name for x in c.network.networks() if not x.is_router_external)\n'
              'ok = nn == ["app-net", "db-net", "new-net"] and c.compute.find_server("api") is not None and c.network.find_port("db-vip") is not None '
              'and c.network.find_subnet("app-sub") is not None and c.network.find_subnet("db-sub") is not None\n'
              'print("ok" if ok else "no")\n') + ' | grep -qx ok')])

# 3 쓰는 중인 보안 그룹
b.nt('서버가 쓰는 보안 그룹 지우기',
     '더는 쓰지 않기로 한 보안 그룹 `legacy-sg` 를 지우려는데 지워지지 않습니다. 이 그룹은 서버 `web` 에 붙어 있습니다.\n\n'
     '`web` 은 그대로 두고(지우지 말고), `legacy-sg` 를 지우세요. `web` 에는 `default` 보안 그룹만 남아야 합니다.',
     '`Security Group … in use` 는 어떤 포트가 아직 이 그룹을 쓴다는 뜻입니다. `openstack port list --security-group legacy-sg` 로 누가 쓰는지 찾고, `openstack server remove security group web legacy-sg` 로 뗀 뒤 지웁니다.',
     "openstack security group delete legacy-sg 2>&1 | head -1   # 409 ... in use\n"
     "openstack port list --security-group legacy-sg -c ID -c 'Fixed IP Addresses'\n"
     "openstack server remove security group web legacy-sg\n"
     "openstack security group delete legacy-sg\nopenstack server show web -c security_groups\n\n"
     "# 지울 수 없을 때는 무엇이 붙잡고 있는지(포트·서버) 찾아 떼어 낸 뒤 지운다. 의존 관계를 거꾸로 푼다",
     ospy(NET + 'g = c.network.create_security_group(name="legacy-sg")\n'
          'd = [x for x in c.network.security_groups(name="default")][0]\n'
          's = c.compute.create_server(name="web", flavor_id="m1.tiny", image_id=img, networks=[{"uuid": n.id}], security_groups=[{"name": "legacy-sg"}, {"name": "default"}])\n'
          's = c.compute.wait_for_server(s, interval=0.5)\n'
          'open("/var/tmp/.lab_web", "w").write(s.id)\n'),
     [chk('legacy-sg 가 없고 같은 web 이 default 만 쓴다',
          sdk('s = c.compute.find_server("web")\n'
              'd = [x for x in c.network.security_groups(name="default")][0]\n'
              'ps = list(c.network.ports(device_id=s.id)) if s else []\n'
              'ok = s and s.id == open("/var/tmp/.lab_web").read().strip() and c.network.find_security_group("legacy-sg") is None and ps and all(p.security_group_ids == [d.id] for p in ps)\n'
              'print("ok" if ok else "no")\n') + ' | grep -qx ok')])

# 4 쓰는 중인 서브넷
b.nt('라우터에 붙은 서브넷 지우기',
     '옛 서비스망의 서브넷 `old-sub`(네트워크 `old-net`)을 정리하려는데 지워지지 않습니다. 이 서브넷은 라우터 `edge` 에 붙어 있습니다.\n\n'
     '라우터 `edge` 와 다른 서브넷 `app-sub` 의 연결은 그대로 두고, `old-sub` 과 `old-net` 을 지우세요.',
     '`Unable to complete operation on subnet … One or more ports have an IP allocation from this subnet` 은 이 서브넷의 주소를 쓰는 포트(여기서는 라우터 인터페이스)가 있다는 뜻입니다. `openstack router remove subnet edge old-sub` 로 라우터에서 뗀 뒤 지웁니다.',
     "openstack subnet delete old-sub 2>&1 | head -1    # 409 ... One or more ports have an IP allocation from this subnet\n"
     "openstack port list --fixed-ip subnet=old-sub -c ID -c 'Fixed IP Addresses'\n"
     "openstack router remove subnet edge old-sub\n"
     "openstack subnet delete old-sub\nopenstack network delete old-net\nopenstack router show edge -c interfaces_info\n\n"
     "# 라우터 인터페이스 포트(device_owner network:router_interface)는 port delete 로 지울 수 없고 router remove subnet 으로 뗀다",
     ospy(NET + 'o = net("old-net", "10.31.0.0/24")\n'
          'r = c.network.create_router(name="edge")\n'
          'for sn in ("app-sub", "old-sub"):\n'
          '    c.network.add_interface_to_router(r, subnet_id=c.network.find_subnet(sn).id)\n'
          'a = c.network.find_subnet("app-sub")\n'
          'ap = [p.id for p in c.network.ports(device_id=r.id) if a.id in [x["subnet_id"] for x in p.fixed_ips]][0]\n'
          'open("/var/tmp/.lab_edge", "w").write(r.id + " " + ap)\n'),
     [chk('old-sub·old-net 이 없고 edge 는 app-sub 에만 붙어 있다',
          sdk('r = c.network.find_router("edge")\n'
              'a = c.network.find_subnet("app-sub")\n'
              'ps = list(c.network.ports(device_id=r.id, device_owner="network:router_interface")) if r else []\n'
              'sub = sorted(x["subnet_id"] for p in ps for x in p.fixed_ips)\n'
              'want = open("/var/tmp/.lab_edge").read().split()\n'
              'print("ok" if r and a and sub == [a.id] and [r.id, ps[0].id] == want and c.network.find_subnet("old-sub") is None and c.network.find_network("old-net") is None else "no")\n') + ' | grep -qx ok')])

# 5 플로팅 IP 쿼터
b.nt('플로팅 IP 쿼터에 막혔을 때 남은 주소 돌려주기',
     '서버 `web2` 에 바깥 주소를 붙이려는데 플로팅 IP 를 더 받을 수 없습니다. 오류를 읽고 원인을 해결한 뒤 `web2` 에 플로팅 IP 를 붙이세요.\n\n'
     '`web1` 에 붙어 있는 플로팅 IP 는 고객이 쓰는 주소라 **그대로** 두어야 합니다.',
     '`Quota exceeded for resources: [\'floatingip\']` 는 플로팅 IP 수 쿼터(이 프로젝트는 2개)가 찼다는 뜻입니다. `openstack floating ip list` 에서 어디에도 붙지 않은(Fixed IP Address 가 None) 주소를 `openstack floating ip delete 주소` 로 돌려줍니다.',
     "openstack floating ip create public 2>&1 | tail -1    # 409 Quota exceeded for resources: ['floatingip']\n"
     "openstack floating ip list -c 'Floating IP Address' -c 'Fixed IP Address'\n"
     "free=$(openstack floating ip list -f value -c 'Floating IP Address' -c 'Fixed IP Address' | awk '$2==\"None\"{print $1}')\n"
     "openstack floating ip delete $free\n"
     "ip=$(openstack floating ip create public -f value -c floating_ip_address)\n"
     "openstack server add floating ip web2 $ip\nopenstack floating ip list\n\n"
     "# 붙이지 않은 플로팅 IP 도 쿼터를 차지하고, 운영 클라우드에서는 요금이 붙기도 한다. 쓰지 않는 주소는 돌려준다\n"
     "# 돌려준 주소는 다른 프로젝트가 가져갈 수 있어 다시 받는다는 보장이 없다. 고객이 쓰는 주소는 함부로 돌려주지 않는다",
     ospy(NET + 'pub = c.network.find_network("public")\n'
          'r = c.network.create_router(name="edge", external_gateway_info={"network_id": pub.id})\n'
          'c.network.add_interface_to_router(r, subnet_id=c.network.find_subnet("app-sub").id)\n'
          'w1 = srv("web1", n)\nw2 = srv("web2", n)\n'
          'w1 = c.compute.wait_for_server(w1, interval=0.5)\nc.compute.wait_for_server(w2, interval=0.5)\n'
          'p = list(c.network.ports(device_id=w1.id))[0]\n'
          'f = c.network.create_ip(floating_network_id=pub.id, port_id=p.id)\n'
          'c.network.create_ip(floating_network_id=pub.id)\n'
          'open("/var/tmp/.lab_fip1", "w").write(f.floating_ip_address)\n'),
     [chk('web1 은 원래 주소를, web2 는 플로팅 IP 하나를 갖는다',
          sdk('w1 = c.compute.find_server("web1")\nw2 = c.compute.find_server("web2")\n'
              'p1 = [p.id for p in c.network.ports(device_id=w1.id)]\np2 = [p.id for p in c.network.ports(device_id=w2.id)]\n'
              'fs = list(c.network.ips())\n'
              'want = open("/var/tmp/.lab_fip1").read().strip()\n'
              'ok = [f.port_id in p1 for f in fs if f.floating_ip_address == want] == [True] and len([f for f in fs if f.port_id in p2]) == 1\n'
              'print("ok" if ok else "no")\n') + ' | grep -qx ok')])

# 6 남은 쿼터
b.nt('남은 쿼터 계산하기',
     '자동화가 포트를 한꺼번에 만들기 전에 여유가 있는지 확인하려 합니다. 이 프로젝트에서 **포트**와 **보안 그룹 규칙**을 각각 몇 개 더 만들 수 있는지(한도 − 사용 중) 계산해 `/tmp/left.txt` 에 `ports 개수`, `security_group_rules 개수` 두 줄로 적으세요.',
     '`openstack quota show --usage` 는 자원마다 Limit(한도)와 In Use(사용 중)를 보여 줍니다. `ports` 와 `security_group_rules` 줄의 Limit 에서 In Use 를 뺍니다. 셸에서는 `echo $((100 - 7))` 처럼 계산합니다.',
     "openstack quota show --usage\n"
     "openstack quota show --usage -f json | jq -r '.[] | select(.Resource == \"ports\" or .Resource == \"security_group_rules\") | \"\\(.Resource) \\(.Limit - .\"In Use\")\"' > /tmp/left.txt\n"
     "cat /tmp/left.txt\n\n"
     "# 보안 그룹을 하나 만들면 기본 나가는 규칙 두 개(IPv4·IPv6)가 함께 생겨 규칙 쿼터도 줄어든다\n"
     "# 서버 하나는 포트 하나를 쓰고, 라우터 인터페이스·DHCP 도 포트다",
     ospy(NET + 'for i in range(3):\n'
          '    c.network.create_port(network_id=n.id, name="spare-%d" % i)\n'
          'for i in range(2):\n'
          '    g = c.network.create_security_group(name="sg-%d" % i)\n'
          '    c.network.create_security_group_rule(security_group_id=g.id, direction="ingress", ethertype="IPv4", protocol="tcp", port_range_min=80 + i, port_range_max=80 + i)\n'),
     [chk('남은 포트·규칙 수가 맞다',
          '[ "$(grep -v "^$" /tmp/left.txt | tr -s " " | sort | tr "\\n" "|")" = "$(openstack quota show --usage -f json | jq -r \'.[] | select(.Resource == "ports" or .Resource == "security_group_rules") | "\\(.Resource) \\(.Limit - ."In Use")"\' | sort | tr "\\n" "|")" ] && '
          'grep -q "^ports " /tmp/left.txt && grep -q "^security_group_rules " /tmp/left.txt')])

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    2: '''openstack network create new-net

# 409 Quota exceeded 가 난다. Subnets 칸이 빈 네트워크를 찾는다
openstack network list

# 포트도 없는지 보고 지운다
openstack port list --network old-test
openstack network delete old-test
openstack network create new-net

# Neutron 쿼터 초과는 409 다(Nova 의 서버 쿼터 초과는 403). 쿼터를 늘리는 것은 관리자 일이라, 먼저 안 쓰는 자원을 정리한다
# 서브넷이나 포트가 남은 네트워크는 지우기 전에 그것들을 먼저 지워야 한다''',
    5: EX + '''openstack floating ip create public

# 409 Quota exceeded 가 난다. Fixed IP Address 가 None 인 주소를 찾아 돌려준다
openstack floating ip list
openstack floating ip delete 198.18.0.229

# 새로 받은 주소를 web2 에 붙인다
IP=$(openstack floating ip create public -f value -c floating_ip_address)
openstack server add floating ip web2 $IP
openstack floating ip list

# 붙이지 않은 플로팅 IP 도 쿼터를 차지하고, 운영 클라우드에서는 요금이 붙기도 한다. 쓰지 않는 주소는 돌려준다
# 돌려준 주소는 다른 프로젝트가 가져갈 수 있어 다시 받는다는 보장이 없다. 고객이 쓰는 주소는 함부로 돌려주지 않는다''',
    6: EX + '''openstack quota show --usage

# ports 와 security_group_rules 줄에서 Limit 에서 In Use 를 뺀다
echo "ports $((20 - 3))" > /tmp/left.txt
echo "security_group_rules $((30 - 10))" >> /tmp/left.txt
cat /tmp/left.txt

# 보안 그룹을 하나 만들면 기본 나가는 규칙 두 개(IPv4·IPv6)가 함께 생겨 규칙 쿼터도 줄어든다
# 서버 하나는 포트 하나를 쓰고, 라우터 인터페이스·DHCP 도 포트다''',
})

if __name__ == '__main__':
    preview(b)
