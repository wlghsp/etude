import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from gen_pilot_sets import *
from os_lab import ospy, PY
# 세트 1137: OpenStack 단원 38(네트워크) 실습 4 — 주소 풀이 바닥난 서브넷 넓히기, 나가는 트래픽 막기(egress), MAC 으로 찾은 NIC 하나만 끊기,
#   기존 망에 IPv6(SLAAC) 더하기. 1086 뒤에 둔다. 실습 4개(퀴즈 없음).
# 근거: 2026-12-15 Jiho "작업 계속 진행하자" / "병렬로 에이전트 돌려서 작업량을 늘려줘"(코디네이터 전달). 단원 38 은 실습 약 30%.
# 비교한 세트(단원 38 전부): 357·358·385(네트워크 퀴즈), 620(Octavia·QoS·라우터 HA, 샘플 읽기), 1061(네트워크·서브넷·라우터·web-sg 들어오는 규칙·플로팅 IP),
#   1065(원격 그룹 규칙·고정 IP 포트·VIP 허용 주소·플로팅 IP 옮기기·서브넷 DNS·경로), 1086(서브넷 풀·RBAC 공유·정적 경로·포트 주소 바꾸기·주소 그룹·주소 충돌).
#   다른 단원: 1087(쿼터·쓰는 중인 보안 그룹/서브넷 지우기), 1090(주인 잃은 포트), 1069(보안 그룹 교체·두 번째 NIC), 1131(server remove network).
#   새 세트·마이그레이션·스냅숏에 allocation-pool, No more IP addresses, egress 규칙 지우기, port set --disable, port list --mac-address,
#   IPv6 서브넷(ip-version 6·slaac)은 없다(2026-12-15 grep). 1086 의 "서브넷 풀"은 subnet pool(주소 블록을 나눠 주는 것)이고,
#   여기 1번은 한 서브넷 안의 allocation pool(자동 할당 범위)이다. 1065 의 들어오는 규칙과 달리 2번은 나가는 규칙만 다룬다.
# 2026-12-15 클라우드 제어부(os-kA, 학습자 자격)에서 확인:
#   풀이 가득 차면 port create 는 409 "No more IP addresses available on network …", 서버는 ERROR 이고 fault 가
#   "Failed to allocate the network(s) with error No fixed IP addresses available for network". 이 클라우드는 DHCP 포트를 만들지 않는다.
#   subnet set --allocation-pool 은 풀을 '더한다'. 기존 풀과 겹치면 409 "Found overlapping allocation pools". --no-allocation-pool 과 함께 주면 바꾼다.
#   이미 쓰는 주소가 새 풀 밖에 있어도 풀 바꾸기는 받아들여지고 포트 주소는 그대로다.
#   새 보안 그룹에는 egress IPv4 0.0.0.0/0·IPv6 ::/0 두 규칙이 있다(rule list --ethertype 거르기는 먹지 않아 둘 다 나온다).
#   port set --disable 뒤 admin_state_up False. 서버에 붙은 포트의 status 는 fake 드라이버라 ACTIVE 로 남는다(채점은 admin_state_up 만 본다).
#   server list 의 Networks 칸은 Nova 캐시라 SLAAC 로 붙은 IPv6 주소가 바로 안 나온다(포트로 확인). port list --mac-address 가 된다. 망에 slaac IPv6 서브넷을 더하면 기존 포트에 MAC 에서 만든 EUI-64 주소가 저절로 붙는다(fa:16:3e:6f:ce:f0 → …:f816:3eff:fe6f:cef0).
#   Neutron 은 API 만 진짜이고 패킷은 흐르지 않는다(etude_fake) — 글에서 실제 통신이 막히거나 열리는 것을 보여 준다고 쓰지 않는다.
#   학습자 RAM 한도 2560(m1.tiny 512). 문제마다 새 프로젝트. 정답 사본은 /var/tmp/.lab_* (위협 모델 안).

def sdk(code):
    src = 'import openstack\nc = openstack.connect()\n' + code
    assert "'" not in src
    return f"{PY} -c '{src}'"

def ok(code):
    return sdk(code) + ' 2>/dev/null | grep -qx ok'

b = SetBuilder(1137, 'OpenStack 네트워크 손연습 4: 바닥난 주소 풀 넓히기, 나가는 트래픽 막기, MAC 으로 찾은 NIC 끊기, 기존 망에 IPv6 더하기',
               '네트워크를 운영하며 만나는 일을 더 손으로 합니다. 주소가 바닥나 서버가 ERROR 가 된 서브넷의 자동 할당 범위를 계획대로 넓히고, DB 서버가 바깥으로 나가는 길을 '
               '필요한 곳만 남기고, 보안 장비가 알려 준 MAC 주소로 NIC 를 찾아 그것만 끊고, 쓰고 있는 망에 IPv6 를 더합니다.',
               'openstack', 'OpenStack', 38, 0, '🌐',
               [{"title": "openstack subnet 명령", "url": "https://docs.openstack.org/python-openstackclient/latest/cli/command-objects/subnet.html"},
                {"title": "openstack security group rule 명령", "url": "https://docs.openstack.org/python-openstackclient/latest/cli/command-objects/security-group-rule.html"},
                {"title": "Neutron: IPv6 (SLAAC)", "url": "https://docs.openstack.org/neutron/latest/admin/config-ipv6.html"}], 1137)
b.use_case = '주소가 바닥난 서브넷을 계획대로 넓히고, 서버가 나갈 수 있는 곳을 좁히고, 문제 NIC 하나만 끊고, 쓰는 망에 IPv6 를 더할 수 있어요.'

# 1 바닥난 주소 풀
POOL = ('import random\n'
        'end = random.randint(120, 199)\n'
        'n = c.network.create_network(name="app-net")\n'
        'sb = c.network.create_subnet(network_id=n.id, ip_version=4, cidr="10.20.0.0/24", name="app-sub", allocation_pools=[{"start": "10.20.0.10", "end": "10.20.0.12"}])\n'
        'vip = "10.20.0." + str(random.randint(end + 1, 250))\n'
        'c.network.create_port(network_id=n.id, name="lb-vip", fixed_ips=[{"subnet_id": sb.id, "ip_address": vip}])\n'
        'rows = []\n'
        'for x in ["web1", "web2", "web3"]:\n'
        '    s = srv(x, n, wait=True)\n    rows.append(s.id + " " + s.addresses["app-net"][0]["addr"])\n'
        'c.compute.create_server(name="web4", flavor_id="m1.tiny", image_id=img, networks=[{"uuid": n.id}])\n'
        'open("/root/ip-plan.txt", "w").write("app-sub (10.20.0.0/24) 주소 계획\\n"\n'
        '  "10.20.0.1        게이트웨이\\n"\n'
        '  "10.20.0.2-9      예약\\n"\n'
        '  "10.20.0.10-" + str(end) + "   서버 자동 할당\\n"\n'
        '  "10.20.0." + str(end + 1) + "-254  VIP·장비 고정 주소(손으로 준다)\\n")\n'
        'open("/var/tmp/.lab_pool", "w").write(str(end) + " " + vip + "\\n" + "\\n".join(rows) + "\\n")\n')

b.nt('주소가 바닥난 서브넷 넓히기',
     '새로 만든 서버 `web4` 가 `ERROR` 입니다. `app-sub` 의 자동 할당 범위(allocation pool)를 처음에 너무 작게 잡아 주소가 바닥났기 때문입니다.\n\n'
     '`/root/ip-plan.txt` 의 주소 계획대로 고치고 `web4` 를 다시 띄우세요.\n\n'
     '- `app-sub` 의 자동 할당 범위는 계획의 "서버 자동 할당" 범위와 정확히 같아야 합니다(VIP·장비 범위는 자동으로 나가면 안 됩니다).\n'
     '- `web1`~`web3` 와 포트 `lb-vip` 은 지우지 않고 주소도 그대로 둡니다.\n'
     '- `web4`(`m1.tiny`, `cirros`, `app-net`)는 `ACTIVE` 여야 하고, ERROR 로 남은 서버는 없어야 합니다.',
     '실패 원인은 `openstack server show web4 -c fault` 에 나옵니다. 지금 범위는 `openstack subnet show app-sub -c allocation_pools` 로 봅니다. '
     '`openstack subnet set --allocation-pool start=…,end=… app-sub` 는 범위를 **더하는** 명령이라 기존 범위와 겹치면 409 로 거절됩니다. '
     '겹치지 않게 뒤쪽만 더하거나, `--no-allocation-pool` 을 함께 줘 범위를 통째로 바꿉니다. ERROR 서버는 지우고 다시 만듭니다.',
     "openstack server show web4 -c status -c fault\n"
     "cat /root/ip-plan.txt\n"
     "end=$(awk '/서버 자동 할당/ {split($1, a, \"-\"); print a[2]}' /root/ip-plan.txt)\n"
     "openstack subnet set --no-allocation-pool --allocation-pool start=10.20.0.10,end=10.20.0.$end app-sub\n"
     "openstack subnet show app-sub -c allocation_pools\n"
     "openstack server delete --wait web4\n"
     "openstack server create --flavor m1.tiny --image cirros --network app-net --wait web4\n"
     "openstack server list -c Name -c Status -c Networks\n\n"
     "# subnet set --allocation-pool 만 주면 범위가 하나 더 붙는다. 10.20.0.13-끝 처럼 겹치지 않게 더해도 결과 주소 집합은 같다\n"
     "# 범위를 줄여도 이미 나간 주소(범위 밖에 남는 주소)는 그대로다. 새로 나가는 주소만 새 범위에서 고른다\n"
     "# ERROR 서버는 주소를 받지 못해 실패한 것이라 범위를 넓혀도 저절로 살아나지 않는다. 지우고 다시 만든다",
     ospy(POOL),
     [chk('app-sub 의 자동 할당 범위가 계획의 서버 범위와 정확히 같다',
          ok('import ipaddress as I\n'
             'end = int(open("/var/tmp/.lab_pool").read().split()[0])\n'
             'sb = c.network.find_subnet("app-sub")\n'
             'got = set()\n'
             'for p in sb.allocation_pools:\n'
             '    a, z = int(I.ip_address(p["start"])), int(I.ip_address(p["end"]))\n'
             '    got |= set(range(a, z + 1))\n'
             'base = int(I.ip_address("10.20.0.0"))\n'
             'print("ok" if got == set(range(base + 10, base + end + 1)) else "no")\n')),
      chk('web1~web3·lb-vip 의 주소가 그대로이고 web4 는 ACTIVE, ERROR 서버는 없다',
          ok('f = open("/var/tmp/.lab_pool").read().split("\\n")\n'
             'vip = f[0].split()[1]\nwant = dict(x.split() for x in f[1:] if x)\n'
             'ss = list(c.compute.servers())\n'
             'got = {s.id: s.addresses.get("app-net", [{}])[0].get("addr") for s in ss}\n'
             'w4 = [s for s in ss if s.name == "web4"]\n'
             'lb = [p.fixed_ips[0]["ip_address"] for p in c.network.ports(name="lb-vip")]\n'
             'good = all(got.get(i) == a for i, a in want.items()) and lb == [vip] and len(w4) == 1 and w4[0].status == "ACTIVE" '
             'and w4[0].addresses.get("app-net") and not [s for s in ss if s.status == "ERROR"]\n'
             'print("ok" if good else "no")\n'))])

# 2 나가는 트래픽 막기
EGR = ('import random\n'
       'n = net("db-net", "10.30.0.0/24")\n'
       'proxy = "10.99." + str(random.randint(1, 250)) + "." + str(random.randint(2, 250))\n'
       'dns = "10.98." + str(random.randint(1, 250)) + "." + str(random.randint(2, 250))\n'
       'pport = random.choice([3128, 8080, 8888])\n'
       'g = c.network.create_security_group(name="db-sg")\n'
       'r1 = c.network.create_security_group_rule(security_group_id=g.id, direction="ingress", ethertype="IPv4", protocol="tcp", port_range_min=3306, port_range_max=3306, remote_ip_prefix="10.20.0.0/24")\n'
       'r2 = c.network.create_security_group_rule(security_group_id=g.id, direction="ingress", ethertype="IPv4", protocol="tcp", port_range_min=22, port_range_max=22, remote_ip_prefix="10.0.0.0/24")\n'
       's = c.compute.create_server(name="db1", flavor_id="m1.tiny", image_id=img, networks=[{"uuid": n.id}], security_groups=[{"name": "db-sg"}])\n'
       'c.compute.wait_for_server(s, interval=0.5)\n'
       'open("/root/egress-policy.txt", "w").write("db-sg 가 바깥으로 나가도 되는 곳(이것만 허용)\\n"\n'
       '  "- 패키지 업데이트: 프록시 " + proxy + " TCP " + str(pport) + "\\n"\n'
       '  "- 이름 풀이: DNS " + dns + " UDP 53\\n"\n'
       '  "IPv6 로는 아무 데도 나가지 않는다.\\n")\n'
       'open("/var/tmp/.lab_egr", "w").write(" ".join([g.id, proxy, str(pport), dns]) + "\\n" + " ".join(sorted([r1.id, r2.id])) + "\\n")\n')

b.nt('DB 서버가 나갈 수 있는 곳 좁히기',
     '보안 점검에서 DB 서버 `db1` 이 인터넷 어디로든 나갈 수 있다는 지적을 받았습니다. 침입자가 들어오면 데이터를 바깥으로 빼낼 수 있기 때문입니다.\n\n'
     '`db1` 이 쓰는 보안 그룹 `db-sg` 의 **나가는(egress) 규칙**을 `/root/egress-policy.txt` 의 정책대로 바꾸세요.\n\n'
     '- 정책에 적힌 두 곳만 나갈 수 있어야 합니다(주소는 한 대씩, `/32`).\n'
     '- 들어오는(ingress) 규칙은 건드리지 않습니다. `db1` 의 보안 그룹도 그대로 `db-sg` 입니다.',
     '`openstack security group rule list db-sg --egress` 로 나가는 규칙만 봅니다. 보안 그룹을 만들면 IPv4 `0.0.0.0/0` 과 IPv6 `::/0` 로 어디든 나가는 규칙 두 개가 저절로 생깁니다. '
     '이 둘을 `openstack security group rule delete 규칙ID` 로 지우고, `openstack security group rule create --egress --protocol tcp --dst-port 포트 --remote-ip 주소/32 db-sg` 처럼 필요한 것만 더합니다.',
     "cat /root/egress-policy.txt\n"
     "openstack security group rule list db-sg --egress\n"
     "for r in $(openstack security group rule list db-sg --egress -f value -c ID); do openstack security group rule delete $r; done\n"
     "set -- $(awk '/프록시/ {print $5, $7} /DNS/ {print $5}' /root/egress-policy.txt)\n"
     "openstack security group rule create --egress --protocol tcp --dst-port $2 --remote-ip $1/32 db-sg\n"
     "openstack security group rule create --egress --protocol udp --dst-port 53 --remote-ip $3/32 db-sg\n"
     "openstack security group rule list db-sg\n\n"
     "# 보안 그룹은 상태를 기억한다(stateful). 들어온 연결(3306)에 대한 응답은 나가는 규칙이 없어도 나간다. 나가는 규칙은 서버가 먼저 거는 연결에만 걸린다\n"
     "# 나가는 규칙을 모두 지우면 서버가 먼저 거는 연결은 하나도 못 나간다. 기본 규칙은 IPv4·IPv6 두 개라 둘 다 지워야 한다",
     ospy(EGR),
     [chk('db-sg 의 나가는 규칙이 정책의 두 개뿐이다',
          ok('f = open("/var/tmp/.lab_egr").read().split()\n'
             'want = sorted([("IPv4", "tcp", int(f[2]), int(f[2]), f[1] + "/32"), ("IPv4", "udp", 53, 53, f[3] + "/32")])\n'
             'got = sorted((r.ether_type, r.protocol, r.port_range_min, r.port_range_max, r.remote_ip_prefix) '
             'for r in c.network.security_group_rules(security_group_id=f[0]) if r.direction == "egress")\n'
             'print("ok" if got == want else "no")\n')),
      chk('들어오는 규칙은 그대로이고 db1 은 db-sg 를 쓴다',
          ok('f = open("/var/tmp/.lab_egr").read().split("\\n")\n'
             'gid = f[0].split()[0]\n'
             'ing = sorted(r.id for r in c.network.security_group_rules(security_group_id=gid) if r.direction == "ingress")\n'
             's = c.compute.find_server("db1")\n'
             'sg = [x["name"] for x in c.compute.get_server(s.id).security_groups] if s else []\n'
             'print("ok" if " ".join(ing) == f[1] and sg == ["db-sg"] else "no")\n'))])

# 3 MAC 으로 찾은 NIC 하나만 끊기
MAC = ('import random\n' + 'n = net("app-net", "10.20.0.0/24")\nm = net("mgmt-net", "10.50.0.0/24")\n'
       'names = random.sample(["web1", "web2", "api1", "api2", "batch1"], 4)\n'
       'ss = [c.compute.create_server(name=x, flavor_id="m1.tiny", image_id=img, networks=[{"uuid": n.id}, {"uuid": m.id}]) for x in names]\n'
       'ss = [c.compute.wait_for_server(s, interval=0.5) for s in ss]\n'
       'bad = random.choice(ss)\n'
       'ps = list(c.network.ports(device_id=bad.id))\n'
       'app = [p for p in ps if p.network_id == n.id][0]\nmg = [p for p in ps if p.network_id == m.id][0]\n'
       'open("/root/ids-alert.txt", "w").write("[IDS] 2026-12-15 03:12:44 외부로 대량 전송 의심\\n"\n'
       '  "  src_mac=" + app.mac_address + "  dst=203.0.113.77:443  bytes=4.2G\\n")\n'
       'open("/var/tmp/.lab_mac", "w").write(" ".join([bad.name, app.id, app.fixed_ips[0]["ip_address"], mg.id]) + "\\n")\n')

b.nt('보안 장비가 알려 준 MAC 의 NIC 만 끊기',
     '침입 탐지 장비(IDS)가 이상한 대량 전송을 잡았습니다. 경보 `/root/ids-alert.txt` 에는 보낸 쪽 **MAC 주소**만 있습니다. 이 프로젝트의 서버는 모두 NIC 가 두 개(`app-net`, `mgmt-net`)입니다.\n\n'
     '- 그 MAC 을 가진 서버의 이름을 `/tmp/suspect.txt` 에 적으세요(한 줄).\n'
     '- 그 MAC 의 포트를 **관리상 끄세요**(admin state down). 조사 때 필요하니 포트를 지우거나 서버에서 떼지 말고 주소도 그대로 둡니다.\n'
     '- 조사팀이 들어갈 `mgmt-net` 쪽 NIC 와 다른 서버의 포트는 켜진 채로 둡니다. 서버는 지우지 않습니다.',
     '`openstack port list --mac-address MAC` 으로 포트를 찾습니다. 포트의 `device_id` 가 서버 ID 입니다(`openstack port show 포트 -c device_id`). '
     '`openstack port set --disable 포트` 가 포트를 끕니다(`admin_state_up` 이 False 가 됩니다).',
     "cat /root/ids-alert.txt\n"
     "mac=$(grep -o 'src_mac=[0-9a-f:]*' /root/ids-alert.txt | cut -d= -f2)\n"
     "p=$(openstack port list --mac-address $mac -f value -c ID)\n"
     "dev=$(openstack port show $p -f value -c device_id)\n"
     "openstack server show $dev -f value -c name > /tmp/suspect.txt\ncat /tmp/suspect.txt\n"
     "openstack port set --disable $p\n"
     "openstack port list --server $dev -c ID -c 'MAC Address' -c 'Fixed IP Addresses' -c Status\n\n"
     "# server remove network 이나 port delete 는 포트와 주소를 없앤다. 끄기(--disable)는 포트·주소·보안 그룹 기록을 남긴 채 그 NIC 만 멈춘다\n"
     "# 서버를 지우면 디스크·메모리 증거도 사라진다. 조사가 끝날 때까지 서버는 남기고, 필요하면 server lock 으로 다른 사람이 못 건드리게 한다",
     ospy(MAC),
     [chk('/tmp/suspect.txt 에 그 서버 이름이 있다',
          '[ -s /tmp/suspect.txt ] && [ "$(cat /tmp/suspect.txt)" = "$(cut -d" " -f1 /var/tmp/.lab_mac)" ]'),
      chk('그 MAC 의 포트만 꺼졌고 주소·서버는 그대로다',
          ok('name, pid, ip, mg = open("/var/tmp/.lab_mac").read().split()\n'
             'ps = list(c.network.ports())\n'
             'p = [x for x in ps if x.id == pid]\n'
             'off = [x.id for x in ps if not x.is_admin_state_up]\n'
             's = c.compute.find_server(name)\n'
             'good = len(p) == 1 and off == [pid] and [i["ip_address"] for i in p[0].fixed_ips] == [ip] and s is not None and p[0].device_id == s.id '
             'and any(x.id == mg and x.is_admin_state_up for x in ps) and len(list(c.compute.servers())) == 4\n'
             'print("ok" if good else "no")\n'))])

# 4 기존 망에 IPv6 더하기
V6 = ('import random\n' + 'n = net("app-net", "10.20.0.0/24")\n'
      'r = c.network.create_router(name="edge")\n'
      'c.network.add_interface_to_router(r, subnet_id=c.network.find_subnet("app-sub").id)\n'
      'g = c.network.create_security_group(name="web-sg")\n'
      'c.network.create_security_group_rule(security_group_id=g.id, direction="ingress", ethertype="IPv4", protocol="tcp", port_range_min=443, port_range_max=443, remote_ip_prefix="0.0.0.0/0")\n'
      'pre = "fd%02x:%04x:%04x:%x::" % (random.randint(0, 255), random.randint(1, 65535), random.randint(1, 65535), random.randint(1, 255))\n'
      'ss = [c.compute.create_server(name=x, flavor_id="m1.tiny", image_id=img, networks=[{"uuid": n.id}], security_groups=[{"name": "web-sg"}]) for x in ["web1", "web2"]]\n'
      'rows = []\n'
      'for s in ss:\n    s = c.compute.wait_for_server(s, interval=0.5)\n    rows.append(s.id + " " + s.addresses["app-net"][0]["addr"])\n'
      'open("/root/ipv6-plan.txt", "w").write("app-net IPv6 계획\\n"\n'
      '  "- 대역: " + pre + "/64\\n"\n'
      '  "- 서버 주소: 서버가 라우터 광고(RA)를 받아 스스로 만든다(SLAAC)\\n"\n'
      '  "- 라우터 edge 가 이 대역의 광고와 경로를 맡는다\\n"\n'
      '  "- 웹(HTTPS 443)은 IPv6 로도 어디서나 받는다\\n")\n'
      'open("/var/tmp/.lab_v6", "w").write(pre + "/64 " + r.id + " " + g.id + "\\n" + "\\n".join(rows) + "\\n")\n')

b.nt('쓰고 있는 망에 IPv6 더하기',
     '웹 서버 `web1`, `web2` 가 붙은 `app-net` 은 지금 IPv4 만 씁니다. `/root/ipv6-plan.txt` 의 계획대로 이 망에 IPv6 를 더하세요.\n\n'
     '- `app-net` 에 계획의 대역으로 IPv6 서브넷을 만들고, 주소는 SLAAC 로(라우터 광고·주소 모두 `slaac`) 나눠 줍니다.\n'
     '- 라우터 `edge` 에 그 서브넷을 붙입니다.\n'
     '- 두 서버의 포트가 그 대역의 IPv6 주소를 가져야 합니다. 서버는 지우거나 다시 만들지 않고 IPv4 주소도 그대로 둡니다.\n'
     '- 보안 그룹 `web-sg` 에 IPv6 로 TCP 443 을 어디서나(`::/0`) 받는 규칙을 더합니다.',
     '`openstack subnet create --network app-net --ip-version 6 --subnet-range 대역 --ipv6-ra-mode slaac --ipv6-address-mode slaac 이름` 으로 만듭니다. '
     '`openstack router add subnet edge 이름` 으로 붙입니다. SLAAC 서브넷을 더하면 이미 있는 포트에도 주소가 붙습니다. `openstack server list` 의 Networks 칸에는 바로 나오지 않으니 `openstack port list --server web1` 로 확인합니다. '
     '보안 그룹 규칙은 IPv4·IPv6 가 따로라 `--ethertype IPv6` 를 줘야 합니다.',
     "cat /root/ipv6-plan.txt\n"
     "pre=$(awk '/대역:/ {print $3}' /root/ipv6-plan.txt)\n"
     "openstack subnet create --network app-net --ip-version 6 --subnet-range $pre --ipv6-ra-mode slaac --ipv6-address-mode slaac app-v6\n"
     "openstack router add subnet edge app-v6\n"
     "openstack security group rule create --ethertype IPv6 --protocol tcp --dst-port 443 --remote-ip ::/0 web-sg\n"
     "openstack port list --server web1 -c 'Fixed IP Addresses'\n\n"
     "# SLAAC 주소는 MAC 에서 나온다(EUI-64). MAC fa:16:3e:6f:ce:f0 이면 끝 64비트가 f816:3eff:fe6f:cef0 이다\n"
     "# 서버 안에서 주소를 실제로 만들려면 라우터 광고가 필요해 라우터에 서브넷을 붙인다. 서버 OS 가 IPv6 를 켜 두어야 한다\n"
     "# 보안 그룹의 IPv4 규칙은 IPv6 에 걸리지 않는다. 0.0.0.0/0 로 열어 둔 443 이 있어도 IPv6 443 은 따로 연다",
     ospy(V6),
     [chk('app-net 에 계획의 대역으로 slaac IPv6 서브넷이 있고 라우터 edge 에 붙었다',
          ok('import ipaddress as I\n'
             'pre, rid = open("/var/tmp/.lab_v6").read().split()[:2]\n'
             'n = c.network.find_network("app-net")\n'
             'v6 = [s for s in c.network.subnets(network_id=n.id) if s.ip_version == 6]\n'
             'rp = [i["subnet_id"] for p in c.network.ports(device_id=rid) for i in p.fixed_ips]\n'
             'good = len(v6) == 1 and I.ip_network(v6[0].cidr) == I.ip_network(pre) and v6[0].ipv6_ra_mode == "slaac" '
             'and v6[0].ipv6_address_mode == "slaac" and v6[0].id in rp\n'
             'print("ok" if good else "no")\n')),
      chk('web1·web2 가 그대로이고 포트에 그 대역의 IPv6 주소와 원래 IPv4 주소가 있다',
          ok('import ipaddress as I\n'
             'f = open("/var/tmp/.lab_v6").read().split("\\n")\n'
             'net6 = I.ip_network(f[0].split()[0])\nwant = dict(x.split() for x in f[1:] if x)\n'
             'good = sorted(s.id for s in c.compute.servers()) == sorted(want)\n'
             'for sid, v4 in want.items():\n'
             '    ips = [I.ip_address(i["ip_address"]) for p in c.network.ports(device_id=sid) for i in p.fixed_ips]\n'
             '    good = good and I.ip_address(v4) in ips and any(a.version == 6 and a in net6 for a in ips)\n'
             'print("ok" if good else "no")\n')),
      chk('web-sg 에 IPv6 TCP 443 ::/0 들어오는 규칙이 있다',
          ok('gid = open("/var/tmp/.lab_v6").read().split()[2]\n'
             'rs = [r for r in c.network.security_group_rules(security_group_id=gid) if r.direction == "ingress" and r.ether_type == "IPv6" '
             'and r.protocol == "tcp" and r.port_range_min == 443 and r.port_range_max == 443 and r.remote_ip_prefix in ("::/0", None) and not r.remote_group_id]\n'
             'print("ok" if rs else "no")\n'))])

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    1: EX + '''openstack server show web4 -c status -c fault
cat /root/ip-plan.txt
openstack subnet show app-sub -c allocation_pools

# 계획의 서버 자동 할당 범위 10.20.0.10-168 로 통째로 바꾼다
openstack subnet set --no-allocation-pool --allocation-pool start=10.20.0.10,end=10.20.0.168 app-sub

# ERROR 서버를 지우고 다시 만든다
openstack server delete --wait web4
openstack server create --flavor m1.tiny --image cirros --network app-net --wait web4
openstack server list

# subnet set --allocation-pool 만 주면 범위가 하나 더 붙는다. 10.20.0.13-끝 처럼 겹치지 않게 더해도 결과 주소 집합은 같다
# 범위를 줄여도 이미 나간 주소(범위 밖에 남는 주소)는 그대로다. 새로 나가는 주소만 새 범위에서 고른다
# ERROR 서버는 주소를 받지 못해 실패한 것이라 범위를 넓혀도 저절로 살아나지 않는다. 지우고 다시 만든다''',
    2: EX + '''cat /root/egress-policy.txt
openstack security group rule list db-sg --egress

# 어디로든 나가는 기본 규칙 두 개를 지우고, 정책의 두 곳만 연다
openstack security group rule delete 3b87db6d-0ea5-4c67-9567-55ee8585bfed a1032dac-53a1-4d73-9fb1-3a5081f74c05
openstack security group rule create --egress --protocol tcp --dst-port 8888 --remote-ip 10.99.172.27/32 db-sg
openstack security group rule create --egress --protocol udp --dst-port 53 --remote-ip 10.98.51.121/32 db-sg
openstack security group rule list db-sg

# 보안 그룹은 상태를 기억한다(stateful). 들어온 연결(3306)에 대한 응답은 나가는 규칙이 없어도 나간다. 나가는 규칙은 서버가 먼저 거는 연결에만 걸린다
# 나가는 규칙을 모두 지우면 서버가 먼저 거는 연결은 하나도 못 나간다. 기본 규칙은 IPv4·IPv6 두 개라 둘 다 지워야 한다''',
    3: EX + '''cat /root/ids-alert.txt

# MAC 으로 포트를, 포트의 device_id 로 서버를 찾는다
openstack port list --mac-address fa:16:3e:1f:50:13
openstack port show 8fd5b4b5-35bc-49d2-8ccb-e05d0790bd48 -c device_id
openstack server show beb56227-c428-4d34-a826-9e40fb9b57ee -c name

echo api2 > /tmp/suspect.txt
openstack port set --disable 8fd5b4b5-35bc-49d2-8ccb-e05d0790bd48
openstack port show 8fd5b4b5-35bc-49d2-8ccb-e05d0790bd48 -c admin_state_up

# server remove network 이나 port delete 는 포트와 주소를 없앤다. 끄기(--disable)는 포트·주소·보안 그룹 기록을 남긴 채 그 NIC 만 멈춘다
# 서버를 지우면 디스크·메모리 증거도 사라진다. 조사가 끝날 때까지 서버는 남기고, 필요하면 server lock 으로 다른 사람이 못 건드리게 한다''',
    4: EX + '''cat /root/ipv6-plan.txt
openstack subnet create --network app-net --ip-version 6 --subnet-range fd47:e55f:21d1:ae::/64 --ipv6-ra-mode slaac --ipv6-address-mode slaac app-v6
openstack router add subnet edge app-v6
openstack security group rule create --ethertype IPv6 --protocol tcp --dst-port 443 --remote-ip ::/0 web-sg
openstack port list --server web1

# SLAAC 주소는 MAC 에서 나온다(EUI-64). MAC fa:16:3e:6f:ce:f0 이면 끝 64비트가 f816:3eff:fe6f:cef0 이다
# 서버 안에서 주소를 실제로 만들려면 라우터 광고가 필요해 라우터에 서브넷을 붙인다. 서버 OS 가 IPv6 를 켜 두어야 한다
# 보안 그룹의 IPv4 규칙은 IPv6 에 걸리지 않는다. 0.0.0.0/0 로 열어 둔 443 이 있어도 IPv6 443 은 따로 연다''',
})

if __name__ == '__main__':
    preview(b)
