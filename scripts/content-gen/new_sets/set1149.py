import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from gen_pilot_sets import *
from os_lab import ospy, PY
# 세트 1149: OpenStack 단원 38(네트워크) 실습 5 — 라이선스가 묶인 MAC 으로 서버 다시 세우기, 네트워크 설치(PXE)용 DHCP 옵션 넣기,
#   DNS 서버를 상태 없는(stateless) 보안 그룹으로 옮기기, 스토리지 망에서 게이트웨이 빼고 MTU 올리기. 1137 뒤에 둔다. 실습 4개(퀴즈 없음).
# 근거: 2026-12-15 Jiho "작업 계속 진행하자" / "병렬로 에이전트 돌려서 작업량을 늘려줘"(코디네이터 전달). 단원 38 은 실습 비중이 낮다.
# 비교한 세트(단원 38 전부): 357·358·385(퀴즈), 620(Octavia·QoS·라우터 HA), 1061(네트워크·라우터·web-sg·플로팅 IP),
#   1065(원격 그룹 규칙·고정 IP 포트·VIP 허용 주소·플로팅 IP 옮기기·서브넷 DNS·정적 경로(host-routes)·포트 보안 끄기 퀴즈),
#   1086(서브넷 풀·RBAC 공유·라우터 정적 경로·포트 주소 바꾸기·주소 그룹·주소 충돌), 1137(allocation pool 넓히기·egress 규칙 좁히기·
#   MAC 으로 포트 찾아 끄기·IPv6 SLAAC 더하기). 다른 단원: 1087(쓰는 중인 보안 그룹·라우터에 붙은 서브넷 지우기), 1090(남은 포트 정리),
#   1069(보안 그룹 교체·두 번째 NIC), 1131(server remove network). 새 세트·마이그레이션·스냅숏에 extra-dhcp-option, --stateless,
#   port create --mac-address, network set --mtu, subnet set --gateway none 은 없다(2026-12-15 grep).
#   겹치지 않게: 1137 3번은 MAC 으로 포트를 '찾는' 것이고 여기 1번은 정해진 MAC 으로 포트를 '만드는' 것이다. 1069 의 보안 그룹 교체는
#   stateful 끼리라 막힘이 없고, 여기 3번은 stateful/stateless 를 섞을 수 없는 제약과 돌아오는 응답 규칙을 다룬다.
#   1087 4번은 라우터에 붙은 서브넷을 '지우는' 것이고, 여기 4번은 서브넷을 남긴 채 게이트웨이만 뺀다.
# 2026-12-15 클라우드 제어부(os-kA, 학습자 자격)에서 확인:
#   port create --mac-address 는 학습자도 된다(대문자·대시(-)·구분자 없는 12자리도 소문자 콜론으로 바뀐다). 같은 망에 같은 MAC 이면 409 "mac address … is in use".
#   port set --mac-address 는 403 "(rule:update_port and rule:update_port:mac_address) is disallowed by policy".
#   compute 포트는 device_owner 를 비우기 전에는 지울 수 없다(403). 서버를 지우면 Nova 가 만든 포트도 함께 사라진다.
#   port set --extra-dhcp-option 은 이름이 같으면 값을 바꾼다(덧붙지 않는다). CLI 로는 옵션을 지울 수 없다(값 없이 주면 400).
#   이 클라우드는 DHCP 포트를 만들지 않고 패킷도 흐르지 않는다(etude_fake) — 옵션이 실제로 PXE 부팅에 쓰이는 것은 보지 못했다. 글은 API 값만 다룬다.
#   security group create --stateless 가 된다(새 그룹에는 egress 0.0.0.0/0·::/0 두 규칙만). 포트가 쓰는 그룹의 stateful 을 바꾸면 409 "in use".
#   stateful 그룹이 붙은 포트에 stateless 그룹을 더하면 409 "Cannot apply both stateful and stateless security groups on the same port".
#   network set --mtu 9000 → 400 "Requested MTU is too big, maximum is 1450". 새 망의 기본 MTU 가 그 최대값이었다(setup 이 기록해 비교).
#   subnet set --gateway none: 라우터 인터페이스가 게이트웨이 주소를 쓰면 409 "Current gateway ip … already in use by port".
#   게이트웨이 없는 서브넷은 라우터에 붙지 않는다(400 "must have a gateway IP").
#   학습자 쿼터: 네트워크 3·서브넷 3·라우터 2·보안 그룹 5·인스턴스 5·RAM 2560(m1.tiny 512). 문제마다 새 프로젝트. 정답 사본은 /var/tmp/.lab_* (위협 모델 안).

def sdk(code):
    src = 'import openstack\nc = openstack.connect()\n' + code
    assert "'" not in src
    return f"{PY} -c '{src}'"

def ok(code):
    return sdk(code) + ' 2>/dev/null | grep -qx ok'

b = SetBuilder(1149, 'OpenStack 네트워크 손연습 5: 라이선스 MAC 지키기, PXE 용 DHCP 옵션, 상태 없는 보안 그룹, 스토리지 망의 게이트웨이와 MTU',
               '포트와 망의 세부 속성을 손으로 다룹니다. MAC 에 묶인 라이선스 서버를 같은 MAC·IP 로 다시 세우고, 네트워크 설치를 위한 DHCP 옵션을 서버 포트에 넣고, '
               'DNS 서버를 연결 추적이 없는(stateless) 보안 그룹으로 옮기고, 서버끼리만 쓰는 스토리지 망에서 게이트웨이를 빼고 MTU 를 올립니다.',
               'openstack', 'OpenStack', 38, 0, '🌐',
               [{"title": "openstack port 명령", "url": "https://docs.openstack.org/python-openstackclient/latest/cli/command-objects/port.html"},
                {"title": "Neutron: Stateless security groups", "url": "https://docs.openstack.org/neutron/latest/admin/config-security-groups.html"},
                {"title": "Neutron: MTU considerations", "url": "https://docs.openstack.org/neutron/latest/admin/config-mtu.html"}], 1149)
b.use_case = 'MAC 에 묶인 라이선스 서버를 같은 MAC·IP 로 다시 세우고, PXE 용 DHCP 옵션을 넣고, stateless 보안 그룹으로 옮기고, 스토리지 망의 게이트웨이·MTU 를 고칠 수 있어요.'

# 1 라이선스가 묶인 MAC
LIC = ('import random\n'
       'n = net("app-net", "10.20.0.0/24")\n'
       'w = srv("web1", n, wait=True)\nl = srv("lic1", n, wait=True)\n'
       'mac = "fa:16:3e:%02x:%02x:%02x" % (random.randint(0, 255), random.randint(0, 255), random.randint(0, 255))\n'
       'ip = l.addresses["app-net"][0]["addr"]\n'
       'open("/root/license.dat", "w").write("SERVER lic1 " + mac.replace(":", "").upper() + " 27000\\n"\n'
       '  "VENDOR cadvend PORT=27001\\n"\n'
       '  "INCREMENT sim_core cadvend 2027.0 31-dec-2027 20 SIGN=7A1C93E0B44F\\n")\n'
       'open("/root/clients.txt", "w").write("# 사용자 PC 들이 보는 라이선스 서버 주소\\nLM_LICENSE_FILE=27000@" + ip + "\\n")\n'
       'open("/var/tmp/.lab_lic", "w").write(" ".join([mac, ip, w.id, w.addresses["app-net"][0]["addr"]]) + "\\n")\n')

b.nt('MAC 에 묶인 라이선스 서버 다시 세우기',
     '설계 프로그램의 라이선스 서버 `lic1` 이 지난주에 다시 만들어진 뒤로 라이선스가 안 풀립니다. 라이선스 파일 `/root/license.dat` 의 `SERVER` 줄에 적힌 '
     '호스트 ID 는 원래 서버 NIC 의 **MAC 주소**(구분자 없는 12자리)인데, 새로 만든 서버는 새 MAC 을 받았기 때문입니다.\n\n'
     '`lic1` 을 라이선스의 MAC 으로 다시 세우세요.\n\n'
     '- `lic1`(`m1.tiny`, `cirros`, `app-net`)은 `ACTIVE` 이고 NIC 가 하나이며, 그 MAC 이 라이선스의 호스트 ID 와 같아야 합니다.\n'
     '- 사용자 PC 는 `/root/clients.txt` 의 주소로 찾아오므로 `lic1` 의 IP 는 지금과 같아야 합니다.\n'
     '- `web1` 은 건드리지 않습니다.',
     '포트의 MAC 은 만든 뒤에 바꿀 수 없습니다(`openstack port set --mac-address` 는 관리자만 되어 403). 그래서 `openstack port create --network app-net '
     '--mac-address fa:16:3e:… --fixed-ip subnet=app-sub,ip-address=… 이름` 으로 포트를 먼저 만들고 `openstack server create … --port 이름` 으로 붙입니다. '
     '지금 `lic1` 이 그 IP 를 쥐고 있으니 IP 를 적어 두고 서버를 먼저 지웁니다(`--wait`).',
     "cat /root/license.dat /root/clients.txt\n"
     "hid=$(awk '$1 == \"SERVER\" {print tolower($3)}' /root/license.dat)\n"
     "mac=$(echo $hid | sed 's/../&:/g; s/:$//')\n"
     "ip=$(openstack server show lic1 -f value -c addresses | grep -o '10\\.20\\.0\\.[0-9]*')\n"
     "echo $mac $ip\n"
     "openstack server delete --wait lic1\n"
     "openstack port create --network app-net --mac-address $mac --fixed-ip subnet=app-sub,ip-address=$ip lic-port\n"
     "openstack server create --flavor m1.tiny --image cirros --port lic-port --wait lic1\n"
     "openstack port list --server lic1 -c 'MAC Address' -c 'Fixed IP Addresses'\n\n"
     "# 서버를 먼저 만들고 port set --mac-address 로 바꾸려 하면 403 이다. MAC 은 포트를 만들 때만 고를 수 있다\n"
     "# 같은 망에 같은 MAC 의 포트가 이미 있으면 409(in use)다. 다음에 다시 만들 일이 있으면 포트를 서버와 따로 두고(--port) 그 포트를 다시 쓴다\n"
     "# --port 로 붙인 포트는 서버를 지워도 남는다. Nova 가 만든 포트(--network)는 서버와 함께 지워진다",
     ospy(LIC),
     [chk('lic1 이 ACTIVE 이고 NIC 하나의 MAC·IP 가 라이선스·이전 주소와 같다',
          ok('mac, ip = open("/var/tmp/.lab_lic").read().split()[:2]\n'
             'l = [s for s in c.compute.servers() if s.name == "lic1"]\n'
             'ps = list(c.network.ports(device_id=l[0].id)) if len(l) == 1 else []\n'
             'n = c.network.find_network("app-net")\n'
             'good = len(l) == 1 and l[0].status == "ACTIVE" and len(ps) == 1 and ps[0].mac_address == mac and ps[0].network_id == n.id '
             'and [i["ip_address"] for i in ps[0].fixed_ips] == [ip] and c.compute.get_server(l[0].id).flavor.name == "m1.tiny"\n'
             'print("ok" if good else "no")\n')),
      chk('web1 은 그대로이고 서버는 lic1·web1 두 대뿐이다',
          ok('f = open("/var/tmp/.lab_lic").read().split()\n'
             'ss = list(c.compute.servers())\n'
             'w = [s for s in ss if s.id == f[2]]\n'
             'good = len(w) == 1 and w[0].name == "web1" and w[0].addresses.get("app-net", [{}])[0].get("addr") == f[3] '
             'and sorted(s.name for s in ss) == ["lic1", "web1"]\n'
             'print("ok" if good else "no")\n'))])

# 2 PXE 용 DHCP 옵션
PXE = ('import random\n'
       'n = net("prov-net", "10.40.0.0/24")\n'
       'names = random.sample(["node1", "node2", "node3", "node4", "node5", "node6"], 4)\n'
       'ss = [srv(x, n) for x in names]\n'
       'ss = [c.compute.wait_for_server(s, interval=0.5) for s in ss]\n'
       'tg = random.sample(ss, 2)\n'
       'tftp = "10.40.0." + str(random.randint(2, 9))\n'
       'bf = random.choice(["ipxe.efi", "grubx64.efi", "snponly.efi"])\n'
       'old = list(c.network.ports(device_id=tg[0].id))[0]\n'
       'c.network.update_port(old, extra_dhcp_opts=[{"opt_name": "bootfile-name", "opt_value": "pxelinux.0"}, {"opt_name": "tftp-server", "opt_value": "10.40.0.250"}])\n'
       'open("/root/pxe-request.txt", "w").write("네트워크 설치(PXE) 요청 — 설치팀\\n"\n'
       '  "대상 서버: " + tg[0].name + " " + tg[1].name + "\\n"\n'
       '  "TFTP 서버: " + tftp + "\\n"\n'
       '  "부트 파일(UEFI): " + bf + "\\n"\n'
       '  "참고: " + tg[0].name + " 에는 예전 BIOS 설치 때 넣은 값(pxelinux.0, 10.40.0.250)이 남아 있음\\n")\n'
       'open("/var/tmp/.lab_pxe", "w").write(" ".join([tftp, bf, tg[0].id, tg[1].id]) + "\\n" + " ".join(s.id for s in ss if s not in tg) + "\\n")\n')

b.nt('네트워크 설치(PXE)를 위한 DHCP 옵션 넣기',
     '설치팀이 서버 두 대를 네트워크로 부팅해 OS 를 새로 깔려고 합니다. 서버가 DHCP 로 주소를 받을 때 "어느 TFTP 서버에서 무슨 부트 파일을 받을지"도 함께 알려 줘야 합니다. '
     'Neutron 에서는 이 값을 **포트의 추가 DHCP 옵션**(extra DHCP option)으로 넣습니다.\n\n'
     '`/root/pxe-request.txt` 의 대상 서버 두 대의 포트에 다음 세 옵션을 넣으세요(IPv4).\n\n'
     '- `bootfile-name` = 요청서의 부트 파일\n'
     '- `tftp-server` = 요청서의 TFTP 서버\n'
     '- `server-ip-address` = 같은 TFTP 서버 주소\n\n'
     '대상 서버의 포트에는 이 세 옵션만 있어야 합니다(예전 값이 남으면 안 됩니다). 대상이 아닌 서버의 포트에는 옵션을 넣지 않습니다.',
     '`openstack port list --server 이름` 으로 포트를 찾고 `openstack port set --extra-dhcp-option name=bootfile-name,value=… --extra-dhcp-option name=tftp-server,value=… 포트` '
     '처럼 옵션을 여러 번 줍니다. 이름이 같은 옵션을 다시 넣으면 값이 바뀝니다. 지금 값은 `openstack port show 포트 -c extra_dhcp_opts` 로 봅니다.',
     "cat /root/pxe-request.txt\n"
     "tftp=$(awk -F': ' '/^TFTP/ {print $2}' /root/pxe-request.txt)\n"
     "bf=$(awk -F': ' '/^부트 파일/ {print $2}' /root/pxe-request.txt)\n"
     "for s in $(awk -F': ' '/^대상 서버/ {print $2}' /root/pxe-request.txt); do\n"
     "  p=$(openstack port list --server $s -f value -c ID)\n"
     "  openstack port set --extra-dhcp-option name=bootfile-name,value=$bf --extra-dhcp-option name=tftp-server,value=$tftp \\\n"
     "    --extra-dhcp-option name=server-ip-address,value=$tftp $p\n"
     "  openstack port show $p -c extra_dhcp_opts\n"
     "done\n\n"
     "# dnsmasq 기준으로 server-ip-address 는 DHCP 응답의 next-server 칸, tftp-server 는 66번 옵션이다. 펌웨어에 따라 보는 칸이 달라 둘 다 넣어 두는 편이 안전하다\n"
     "# 옵션은 포트마다 붙는다. 망 전체에 넣는 기능이 아니라서 설치할 서버 포트에만 넣고, 설치가 끝나면 디스크로 부팅하게 바꾼다\n"
     "# openstack CLI 에는 옵션 하나를 지우는 명령이 없다(값 없이 주면 400). 지우려면 API 로 opt_value 를 null 로 보낸다",
     ospy(PXE),
     [chk('대상 서버 두 대의 포트에 요청서의 세 옵션만 있다',
          ok('f = open("/var/tmp/.lab_pxe").read().split("\\n")\n'
             'tftp, bf, a, z = f[0].split()\n'
             'want = sorted([("bootfile-name", bf), ("server-ip-address", tftp), ("tftp-server", tftp)])\n'
             'good = True\n'
             'for sid in (a, z):\n'
             '    ps = list(c.network.ports(device_id=sid))\n'
             '    good = good and len(ps) == 1 and sorted((o["opt_name"], o["opt_value"]) for o in ps[0].extra_dhcp_opts if o.get("ip_version", 4) == 4) == want '
             'and len(ps[0].extra_dhcp_opts) == 3\n'
             'print("ok" if good else "no")\n')),
      chk('대상이 아닌 서버의 포트에는 옵션이 없고 서버 네 대가 그대로다',
          ok('f = open("/var/tmp/.lab_pxe").read().split("\\n")\n'
             'others = f[1].split()\n'
             'ss = sorted(s.id for s in c.compute.servers())\n'
             'good = ss == sorted(f[0].split()[2:] + others)\n'
             'for sid in others:\n'
             '    good = good and all(not p.extra_dhcp_opts for p in c.network.ports(device_id=sid))\n'
             'print("ok" if good else "no")\n'))])

# 3 상태 없는 보안 그룹으로 옮기기
SL = ('import random\n'
      'cli = "10." + str(random.randint(21, 49)) + ".0.0/24"\n'
      'up = "10.98." + str(random.randint(1, 250)) + "." + str(random.randint(2, 250))\n'
      'n = net("svc-net", "10.53.0.0/24")\n'
      'g = c.network.create_security_group(name="dns-sg")\n'
      'for p, lo, pre in [("udp", 53, cli), ("tcp", 53, cli), ("tcp", 22, "10.0.0.0/24")]:\n'
      '    c.network.create_security_group_rule(security_group_id=g.id, direction="ingress", ethertype="IPv4", protocol=p, port_range_min=lo, port_range_max=lo, remote_ip_prefix=pre)\n'
      's = c.compute.create_server(name="dns1", flavor_id="m1.tiny", image_id=img, networks=[{"uuid": n.id}], security_groups=[{"name": "dns-sg"}])\n'
      's = c.compute.wait_for_server(s, interval=0.5)\n'
      'rs = sorted(r.id for r in c.network.security_group_rules(security_group_id=g.id))\n'
      'open("/root/dns-change.txt", "w").write("변경 요청: dns1 의 보안 그룹을 상태 없는(stateless) 그룹으로 바꾼다\\n"\n'
      '  "- 이유: 질의가 몰릴 때 연결 추적(conntrack) 표가 가득 차 질의가 버려짐\\n"\n'
      '  "- 새 그룹 이름: dns-sl\\n"\n'
      '  "- 들어오는 규칙: 지금 dns-sg 의 들어오는 규칙과 같게\\n"\n'
      '  "- dns1 은 모르는 이름을 업스트림 리졸버 " + up + " 에 UDP 로 묻는다. 그 응답이 들어올 수 있게 한다\\n"\n'
      '  "- 나가는 규칙: 새 그룹의 기본(어디로든)을 그대로 둔다\\n"\n'
      '  "- dns-sg 는 되돌릴 때 쓰므로 지우거나 고치지 않는다\\n")\n'
      'open("/var/tmp/.lab_sl", "w").write(" ".join([up, s.id, g.id]) + "\\n" + " ".join(rs) + "\\n")\n')

b.nt('DNS 서버를 상태 없는(stateless) 보안 그룹으로 옮기기',
     '사내 DNS 서버 `dns1` 은 질의가 몰리면 응답이 끊깁니다. 보안 그룹이 연결마다 상태를 기억하는(conntrack) 표가 가득 차기 때문이라는 분석이 나와, '
     '연결 추적을 쓰지 않는 **stateless 보안 그룹**으로 옮기기로 했습니다.\n\n'
     '`/root/dns-change.txt` 의 변경 요청대로 하세요.\n\n'
     '- 새 보안 그룹 `dns-sl` 은 stateless 이고, 들어오는 규칙은 지금 `dns-sg` 와 같으며, 업스트림 리졸버의 응답(UDP)을 받는 규칙이 하나 더 있습니다. '
     '업스트림 규칙은 그 주소 한 대(`/32`)에서 오는 것만 받고, 포트는 정하지 않거나 리눅스 기본 임시 포트 범위(32768-60999)를 품어야 합니다.\n'
     '- 나가는 규칙은 새 그룹에 처음 생긴 그대로 둡니다.\n'
     '- `dns1` 의 포트에는 `dns-sl` 하나만 붙어야 합니다. 서버는 다시 만들지 않습니다.\n'
     '- `dns-sg` 는 지우거나 고치지 않습니다.',
     '`openstack security group create --stateless dns-sl` 로 만듭니다. 쓰고 있는 그룹의 stateful 은 바꿀 수 없고(409 in use), 한 포트에 stateful·stateless 그룹을 함께 붙일 수도 없습니다(409). '
     '그래서 새 그룹을 만들어 규칙을 옮긴 뒤 `openstack port set --no-security-group --security-group dns-sl 포트` 처럼 한 번에 바꿔 끼웁니다. '
     'stateless 에서는 "내가 보낸 질의의 응답"도 새로 들어오는 패킷으로 보므로, 업스트림에서 오는 UDP 를 따로 열어야 합니다(응답은 출발 포트가 53 이고 도착 포트는 임시 포트입니다).',
     "cat /root/dns-change.txt\n"
     "openstack security group rule list dns-sg --ingress\n"
     "up=$(grep -o '10\\.98\\.[0-9.]*' /root/dns-change.txt)\n"
     "cli=$(openstack security group rule list dns-sg --ingress --protocol udp -f value -c 'IP Range')\n"
     "openstack security group create --stateless dns-sl\n"
     "openstack security group rule create --ingress --protocol udp --dst-port 53 --remote-ip $cli dns-sl\n"
     "openstack security group rule create --ingress --protocol tcp --dst-port 53 --remote-ip $cli dns-sl\n"
     "openstack security group rule create --ingress --protocol tcp --dst-port 22 --remote-ip 10.0.0.0/24 dns-sl\n"
     "openstack security group rule create --ingress --protocol udp --dst-port 32768:60999 --remote-ip $up/32 dns-sl\n"
     "p=$(openstack port list --server dns1 -f value -c ID)\n"
     "openstack port set --no-security-group --security-group dns-sl $p\n"
     "openstack port show $p -c security_group_ids\n"
     "openstack security group show dns-sl -c stateful\n\n"
     "# security group set --stateless dns-sg 는 포트가 쓰는 중이라 409 다. port set --security-group dns-sl 만 하면 dns-sg(stateful)와 섞여 409 다\n"
     "# stateful 그룹에서는 dns1 이 먼저 보낸 질의의 응답을 연결 추적이 알아서 들여보낸다. stateless 에서는 그 응답도 규칙으로 열어야 한다\n"
     "# 클라이언트에게 보내는 응답은 나가는 규칙(기본: 어디로든)이 맡는다. 나가는 규칙을 좁히면 응답 길까지 함께 막힌다",
     ospy(SL),
     [chk('dns-sl 이 stateless 이고 들어오는 규칙이 dns-sg 와 같으며 업스트림 응답 규칙이 있다',
          ok('f = open("/var/tmp/.lab_sl").read().split("\\n")\n'
             'up, sid, gid = f[0].split()\n'
             'g = c.network.find_security_group("dns-sl")\n'
             'key = lambda r: (r.ether_type, r.protocol, r.port_range_min, r.port_range_max, r.remote_ip_prefix)\n'
             'old = sorted(key(r) for r in c.network.security_group_rules(security_group_id=gid) if r.direction == "ingress")\n'
             'new = [r for r in c.network.security_group_rules(security_group_id=g.id) if r.direction == "ingress"] if g else []\n'
             'rest = [r for r in new if key(r) not in old]\n'
             'egr = sorted((r.ether_type, r.protocol, r.remote_ip_prefix, r.port_range_min) for r in c.network.security_group_rules(security_group_id=g.id) if r.direction == "egress") if g else []\n'
             'good = g is not None and g.stateful is False and sorted(key(r) for r in new if key(r) in old) == old and len(rest) == 1 '
             'and rest[0].protocol == "udp" and rest[0].remote_ip_prefix == up + "/32" and not rest[0].remote_group_id '
             'and (rest[0].port_range_min is None or (rest[0].port_range_min <= 32768 and rest[0].port_range_max >= 60999)) '
             'and egr == [("IPv4", None, None, None), ("IPv6", None, None, None)]\n'
             'print("ok" if good else "no")\n')),
      chk('dns1 의 포트에는 dns-sl 하나만 붙어 있다',
          ok('up, sid, gid = open("/var/tmp/.lab_sl").read().split()[:3]\n'
             'g = c.network.find_security_group("dns-sl")\n'
             'ps = list(c.network.ports(device_id=sid))\n'
             'good = g is not None and len(ps) == 1 and ps[0].security_group_ids == [g.id] and [s.id for s in c.compute.servers()] == [sid]\n'
             'print("ok" if good else "no")\n')),
      chk('dns-sg 는 그대로 남아 있다',
          ok('f = open("/var/tmp/.lab_sl").read().split("\\n")\n'
             'gid = f[0].split()[2]\n'
             'g = c.network.find_security_group(gid)\n'
             'rs = sorted(r.id for r in c.network.security_group_rules(security_group_id=gid)) if g else []\n'
             'print("ok" if g is not None and g.stateful and " ".join(rs) == f[1] else "no")\n'))])

# 4 스토리지 망의 게이트웨이와 MTU
ST = ('import random\n'
      'n = net("app-net", "10.20.0.0/24")\n'
      's = c.network.create_network(name="stor-net")\n'
      'mx = s.mtu\n'
      'low = random.choice([1280, 1300, 1350, 1400])\n'
      'c.network.update_network(s, mtu=low)\n'
      'sb = c.network.create_subnet(network_id=s.id, ip_version=4, cidr="10.60.0.0/24", name="stor-sub")\n'
      'r = c.network.create_router(name="edge")\n'
      'c.network.add_interface_to_router(r, subnet_id=c.network.find_subnet("app-sub").id)\n'
      'c.network.add_interface_to_router(r, subnet_id=sb.id)\n'
      'ss = [c.compute.create_server(name=x, flavor_id="m1.tiny", image_id=img, networks=[{"uuid": n.id}, {"uuid": s.id}]) for x in ["db1", "db2"]]\n'
      'rows = []\n'
      'for v in ss:\n'
      '    v = c.compute.wait_for_server(v, interval=0.5)\n'
      '    rows.append(v.id + " " + ",".join(sorted(i["ip_address"] for p in c.network.ports(device_id=v.id) for i in p.fixed_ips)))\n'
      'open("/root/stor-plan.txt", "w").write("stor-net(스토리지 복제 전용 망) 기준\\n"\n'
      '  "- 서버끼리만 쓴다. 라우터에 붙이지 않고 게이트웨이도 두지 않는다(기본 경로는 app-net 쪽 하나만)\\n"\n'
      '  "- MTU: 점보 프레임 9000. 이 클라우드가 받지 않으면 이 망이 허용하는 가장 큰 값\\n"\n'
      '  "- app-net 은 지금 그대로 라우터 edge 를 쓴다\\n")\n'
      'open("/var/tmp/.lab_st", "w").write(" ".join([str(mx), r.id, sb.id, str(low)]) + "\\n" + "\\n".join(rows) + "\\n")\n')

b.nt('스토리지 망에서 게이트웨이 빼고 MTU 올리기',
     'DB 서버 `db1`, `db2` 는 NIC 가 두 개입니다. `app-net` 은 서비스용, `stor-net` 은 서버끼리 데이터를 복제하는 전용 망입니다. '
     '그런데 `stor-sub` 에도 게이트웨이가 있고 라우터 `edge` 에 붙어 있어, 서버에 기본 경로가 둘 생길 수 있습니다. 누군가 `stor-net` 의 MTU 도 낮춰 두었습니다.\n\n'
     '`/root/stor-plan.txt` 의 기준대로 고치세요.\n\n'
     '- `stor-sub` 는 라우터 `edge` 에서 떼고 게이트웨이를 없앱니다. 서브넷과 서버의 주소는 그대로 둡니다.\n'
     '- `stor-net` 의 MTU 를 기준대로 맞춥니다.\n'
     '- `app-sub` 는 계속 `edge` 에 붙어 있어야 합니다. 서버는 지우지 않습니다.',
     '`openstack subnet set --gateway none stor-sub` 로 게이트웨이를 없앱니다. 라우터 인터페이스가 게이트웨이 주소를 쓰고 있으면 409("already in use by port")라 '
     '`openstack router remove subnet edge stor-sub` 를 먼저 합니다. MTU 는 `openstack network set --mtu 값 stor-net` 으로 바꿉니다. 너무 크면 오류가 허용하는 최대값을 알려 줍니다.',
     "cat /root/stor-plan.txt\n"
     "openstack network show stor-net -c mtu\n"
     "openstack router remove subnet edge stor-sub\n"
     "openstack subnet set --gateway none stor-sub\n"
     "openstack network set --mtu 9000 stor-net || true\n"
     "max=$(openstack network set --mtu 9000 stor-net 2>&1 | grep -o 'maximum is [0-9]*' | awk '{print $3}')\n"
     "openstack network set --mtu $max stor-net\n"
     "openstack network show stor-net -c mtu\n"
     "openstack subnet show stor-sub -c gateway_ip\n\n"
     "# VXLAN 같은 오버레이 망은 터널 머리말 몫을 빼므로 최대 MTU 가 물리 망보다 작다. 9000 을 받지 않으면 오류가 알려 주는 최대값을 쓴다\n"
     "# 게이트웨이가 없는 서브넷은 라우터에 다시 붙일 수 없다(400 must have a gateway IP). 라우터를 먼저 떼고 게이트웨이를 없애는 순서다\n"
     "# 망의 MTU 는 Neutron 의 기록이다. DHCP 로 MTU 를 알려 주는 구성이라면 서버는 주소를 다시 받을 때 새 값을 쓴다. 양쪽 서버의 MTU 가 같아야 큰 패킷이 오간다",
     ospy(ST),
     [chk('stor-sub 는 게이트웨이가 없고 edge 에서 떨어졌다',
          ok('f = open("/var/tmp/.lab_st").read().split()\n'
             'sb = c.network.get_subnet(f[2])\n'
             'rs = [i["subnet_id"] for p in c.network.ports(device_id=f[1]) for i in p.fixed_ips]\n'
             'print("ok" if sb.gateway_ip is None and f[2] not in rs else "no")\n')),
      chk('stor-net 의 MTU 가 이 망이 허용하는 최대값이다',
          ok('mx = int(open("/var/tmp/.lab_st").read().split()[0])\n'
             'n = c.network.find_network("stor-net")\n'
             'print("ok" if n is not None and n.mtu == mx else "no")\n')),
      chk('app-sub 는 edge 에 붙어 있고 db1·db2 의 주소는 그대로다',
          ok('f = open("/var/tmp/.lab_st").read().split("\\n")\n'
             'rid = f[0].split()[1]\n'
             'want = dict(x.split() for x in f[1:] if x)\n'
             'a = c.network.find_subnet("app-sub")\n'
             'rs = [i["subnet_id"] for p in c.network.ports(device_id=rid) for i in p.fixed_ips]\n'
             'good = a is not None and a.id in rs and a.gateway_ip == "10.20.0.1" and sorted(s.id for s in c.compute.servers()) == sorted(want)\n'
             'for sid, ips in want.items():\n'
             '    good = good and ",".join(sorted(i["ip_address"] for p in c.network.ports(device_id=sid) for i in p.fixed_ips)) == ips\n'
             'print("ok" if good else "no")\n'))])

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    1: EX + '''cat /root/license.dat /root/clients.txt
openstack server show lic1 -c addresses

# 호스트 ID FA163EEC4E06 를 두 글자씩 콜론으로 나누고 소문자로 쓴 것이 MAC 이다
openstack server delete --wait lic1
openstack port create --network app-net --mac-address fa:16:3e:ec:4e:06 --fixed-ip subnet=app-sub,ip-address=10.20.0.183 lic-port
openstack server create --flavor m1.tiny --image cirros --port lic-port --wait lic1
openstack port list --server lic1

# 서버를 먼저 만들고 port set --mac-address 로 바꾸려 하면 403 이다. MAC 은 포트를 만들 때만 고를 수 있다
# 같은 망에 같은 MAC 의 포트가 이미 있으면 409(in use)다. 다음에 다시 만들 일이 있으면 포트를 서버와 따로 두고(--port) 그 포트를 다시 쓴다
# --port 로 붙인 포트는 서버를 지워도 남는다. Nova 가 만든 포트(--network)는 서버와 함께 지워진다''',
    2: EX + '''cat /root/pxe-request.txt
openstack port list --server node5
openstack port list --server node4

# 찾은 포트 두 개에 같은 옵션을 넣는다
openstack port set --extra-dhcp-option name=bootfile-name,value=grubx64.efi --extra-dhcp-option name=tftp-server,value=10.40.0.2 --extra-dhcp-option name=server-ip-address,value=10.40.0.2 b70da572-4479-4890-b38b-5bd5183c9e41
openstack port set --extra-dhcp-option name=bootfile-name,value=grubx64.efi --extra-dhcp-option name=tftp-server,value=10.40.0.2 --extra-dhcp-option name=server-ip-address,value=10.40.0.2 039a78f5-de59-490b-9537-30279cf68b08
openstack port show b70da572-4479-4890-b38b-5bd5183c9e41 -c extra_dhcp_opts
openstack port show 039a78f5-de59-490b-9537-30279cf68b08 -c extra_dhcp_opts

# dnsmasq 기준으로 server-ip-address 는 DHCP 응답의 next-server 칸, tftp-server 는 66번 옵션이다. 펌웨어에 따라 보는 칸이 달라 둘 다 넣어 두는 편이 안전하다
# 옵션은 포트마다 붙는다. 망 전체에 넣는 기능이 아니라서 설치할 서버 포트에만 넣고, 설치가 끝나면 디스크로 부팅하게 바꾼다
# openstack CLI 에는 옵션 하나를 지우는 명령이 없다(값 없이 주면 400). 지우려면 API 로 opt_value 를 null 로 보낸다''',
    3: EX + '''cat /root/dns-change.txt
openstack security group rule list dns-sg --ingress

# 위 규칙 세 개를 새 그룹에 그대로 만들고, 업스트림의 응답을 받는 규칙을 하나 더한다
openstack security group create --stateless dns-sl
openstack security group rule create --ingress --protocol udp --dst-port 53 --remote-ip 10.33.0.0/24 dns-sl
openstack security group rule create --ingress --protocol tcp --dst-port 53 --remote-ip 10.33.0.0/24 dns-sl
openstack security group rule create --ingress --protocol tcp --dst-port 22 --remote-ip 10.0.0.0/24 dns-sl
openstack security group rule create --ingress --protocol udp --dst-port 32768:60999 --remote-ip 10.98.153.229/32 dns-sl

# dns1 의 포트에서 그룹을 한 번에 바꿔 끼운다
openstack port list --server dns1
openstack port set --no-security-group --security-group dns-sl 18938a15-eebe-4622-8cc8-fb626fb7fa23
openstack port show 18938a15-eebe-4622-8cc8-fb626fb7fa23 -c security_group_ids

# security group set --stateless dns-sg 는 포트가 쓰는 중이라 409 다. port set --security-group dns-sl 만 하면 dns-sg(stateful)와 섞여 409 다
# stateful 그룹에서는 dns1 이 먼저 보낸 질의의 응답을 연결 추적이 알아서 들여보낸다. stateless 에서는 그 응답도 규칙으로 열어야 한다
# 클라이언트에게 보내는 응답은 나가는 규칙(기본: 어디로든)이 맡는다. 나가는 규칙을 좁히면 응답 길까지 함께 막힌다''',
    4: '''cat /root/stor-plan.txt
openstack subnet show stor-sub -c gateway_ip
openstack network show stor-net -c mtu

# 라우터에서 떼고 게이트웨이를 없앤다
openstack router remove subnet edge stor-sub
openstack subnet set --gateway none stor-sub

# 9000 은 거절된다. 오류에 나온 최댓값 maximum is 1450 으로 정한다
openstack network set --mtu 9000 stor-net
openstack network set --mtu 1450 stor-net
openstack network show stor-net -c mtu

# VXLAN 같은 오버레이 망은 터널 머리말 몫을 빼므로 최대 MTU 가 물리 망보다 작다. 9000 을 받지 않으면 오류가 알려 주는 최대값을 쓴다
# 게이트웨이가 없는 서브넷은 라우터에 다시 붙일 수 없다(400 must have a gateway IP). 라우터를 먼저 떼고 게이트웨이를 없애는 순서다
# 망의 MTU 는 Neutron 의 기록이다. DHCP 로 MTU 를 알려 주는 구성이라면 서버는 주소를 다시 받을 때 새 값을 쓴다. 양쪽 서버의 MTU 가 같아야 큰 패킷이 오간다''',
})

if __name__ == '__main__':
    preview(b)
