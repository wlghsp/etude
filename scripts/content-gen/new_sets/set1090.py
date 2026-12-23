import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from gen_pilot_sets import *
from os_lab import ospy, PY
# 세트 1090: OpenStack 단원 36(서비스 지도) 실습 2 — 명령 하나가 부르는 서비스, Neutron 확장 확인, ID 만 보고 자원 종류 찾기,
#   유동 IP 에서 서버까지 따라가기, 쿼터를 거는 서비스, 서버가 사라진 뒤 남은 포트 정리. 1068 뒤에 둔다. 실습 6개(퀴즈 없음).
# 근거: 2026-12-07 Jiho "컨텐츠 보강, 실습 보강 작업 시작하자". OpenStack 실습 비율 13.5% → 29% 목표. 단원 36 은 실습이 가장 적다(5/43).
# 2026-12-07 클라우드 제어부에서 확인(--debug 의 "REQ: curl" 줄만 센다. 토큰 응답 본문에 카탈로그 주소가 다 찍혀 그대로 grep 하면 모든 포트가 나온다):
#   server list → identity·compute·image(이미지 이름), port list --server → identity·compute·network, image show → identity·image,
#   flavor list → identity·compute, quota show → identity·compute·network, floating ip list → identity·network.
#   extension list --network 에 trunk·qos·dns-integration·bgp·segment·tag 없음, 실습 2 의 ON 목록 9개는 모두 있음(전체 별칭 목록으로 확인).
#   quota show --compute 에 floating_ips·networks 가 None(옛 nova-network 흔적), --network 에서 floating_ips 2·networks 3.
#   학습자도 port create --device-owner compute:nova --device 없는ID 로 주인 없는 포트를 만들 수 있다(상태 DOWN).
# 비교한 세트: 353·354·390(서비스 지도 퀴즈), 1068(카탈로그 포트·버전 문서·마이크로버전·요청 ID·서버의 포트와 이미지), 1087(쿼터·오류 코드).

def sdk(code):
    src = 'import openstack\nc = openstack.connect()\n' + code
    assert "'" not in src
    return f"{PY} -c '{src}'"

def pyc(code):
    assert "'" not in code
    return f"{PY} -c '{code}'"

b = SetBuilder(1090, 'OpenStack 서비스 지도 손연습 2: 명령 하나가 부르는 서비스, 확장 기능 확인, ID 로 자원 종류 찾기, 유동 IP 에서 서버까지, 쿼터를 거는 서비스, 주인 잃은 포트',
               '서비스 지도를 한 번 더 손으로 따라갑니다. --debug 로 명령 하나가 어느 서비스들을 부르는지 보고, Neutron 에 필요한 확장이 켜져 있는지 확인하고, ID 하나만 보고 어느 서비스의 무슨 자원인지 찾고, 유동 IP 에서 포트를 거쳐 서버까지 따라가고, 쿼터마다 어느 서비스가 거는지 가리고, 서버가 사라진 뒤 Neutron 에 남은 포트를 정리합니다.',
               'openstack', 'OpenStack', 36, 0, '🗺️',
               [{"title": "openstackclient 전역 옵션(--debug)", "url": "https://docs.openstack.org/python-openstackclient/latest/cli/man/openstack.html"},
                {"title": "Neutron API 확장", "url": "https://docs.openstack.org/api-ref/network/v2/index.html#extensions"},
                {"title": "openstack quota 명령", "url": "https://docs.openstack.org/python-openstackclient/latest/cli/command-objects/quota.html"}], 1090)
b.use_case = '명령 하나가 어느 서비스를 거치는지, 자원이 어느 서비스 것인지 알아내 문제를 맞는 곳에서 찾을 수 있어요.'

NET = 'n = net("app-net", "10.20.0.0/24")\n'
CMDS = ["server list", "port list --server web", "image show cirros", "flavor list", "quota show", "floating ip list"]

# 1 명령 하나가 부르는 서비스
b.nt('명령 하나가 부르는 서비스 찾기',
     '`/root/cmd.txt` 에 openstack 명령 하나가 적혀 있습니다(앞의 `openstack` 은 빠져 있음). 이 명령이 실제로 API 를 부르는 서비스의 종류(카탈로그의 Type, 예: `identity`)를 `/tmp/services.txt` 에 한 줄에 하나씩, 알파벳순으로 적으세요. 짐작하지 말고 직접 확인하세요.',
     '`openstack --debug $(cat /root/cmd.txt) 2>&1 | grep "^REQ: curl"` 이 실제로 보낸 요청입니다. 주소의 포트를 `openstack catalog list` 의 public 주소 포트와 맞춰 보세요. 토큰을 받는 요청도 셉니다.',
     "cat /root/cmd.txt\n"
     "openstack --debug $(cat /root/cmd.txt) 2>&1 | grep '^REQ: curl' | grep -oE 'http://[^/ ]+' | sort | uniq -c\n"
     "openstack catalog list -f json | jq -r '.[] | .Type as $t | .Endpoints[] | select(.interface == \"public\") | \"\\(.url) \\($t)\"'\n"
     "# 포트를 맞춰 손으로 적어도 되고, 자동으로 하면\nm=$(openstack catalog list -f json | jq -r '.[] | .Type as $t | .Endpoints[] | select(.interface == \"public\") | (.url | capture(\":(?<p>[0-9]+)\").p) + \" \" + $t')\n"
     "openstack --debug $(cat /root/cmd.txt) 2>&1 | grep '^REQ: curl' | grep -oE 'http://[^/ ]+' | sed 's/.*://' | sort -u \\\n"
     "  | while read p; do echo \"$m\" | awk -v p=$p '$1 == p {print $2}'; done | sort -u > /tmp/services.txt\ncat /tmp/services.txt\n\n"
     "# server list 는 이미지 이름을 보여 주려고 Glance 도 부른다. --debug 로 보면 '이 명령이 느린 이유'와 '이 오류가 어느 서비스에서 왔는지'가 보인다\n"
     "# 토큰 응답 본문에 카탈로그 주소가 모두 찍히므로 REQ 줄만 골라야 한다",
     ospy(NET + 'import random\nc.compute.wait_for_server(srv("web", n), interval=0.5)\n'
          'x = random.choice(' + repr(CMDS).replace("'", '"') + ') + "\\n"\n'
          'open("/root/cmd.txt", "w").write(x)\nopen("/var/tmp/.lab_cmd", "w").write(x)\n'),
     [chk('적은 서비스가 실제로 부른 서비스와 같다',
          'm=$(openstack catalog list -f json | jq -r \'.[] | .Type as $t | .Endpoints[] | select(.interface == "public") | (.url | capture(":(?<p>[0-9]+)").p) + " " + $t\') && '
          'w=$(openstack --debug $(cat /var/tmp/.lab_cmd) 2>&1 | grep "^REQ: curl" | grep -oE "http://[^/ ]+" | sed "s/.*://" | sort -u | while read p; do echo "$m" | awk -v p=$p \'$1 == p {print $2}\'; done | sort -u) && '
          '[ -n "$w" ] && [ "$(grep -v "^ *$" /tmp/services.txt | tr -d " " | sort -u)" = "$w" ]')])

# 2 확장
ON = ["port-security", "l3-ha", "dvr", "router", "subnet_allocation", "address-group", "allowed-address-pairs", "standard-attr-tag", "extraroute"]
OFF = ["trunk", "qos", "dns-integration", "bgp", "segment", "tag"]
b.nt('필요한 Neutron 확장이 켜져 있는지 확인하기',
     '새 배포 도구가 이 클라우드의 Neutron 에 어떤 확장(extension)이 있어야 한다고 요구합니다. 요구 목록은 `/root/needed.txt` 에 별칭(alias)으로 한 줄씩 있습니다. 이 중 **이 클라우드에 없는** 확장만 `/tmp/missing.txt` 에 한 줄씩 알파벳순으로 적으세요.',
     '`openstack extension list --network -f value -c Alias` 가 켜진 확장의 별칭입니다. 이름이 비슷한 것(예: `tag` 와 `standard-attr-tag`)은 서로 다른 확장이니 한 줄 전체가 같은지(`grep -qx`) 봅니다.',
     "openstack extension list --network -f value -c Alias | sort > /tmp/have.txt\n"
     "sort /root/needed.txt | comm -23 - /tmp/have.txt > /tmp/missing.txt\ncat /tmp/missing.txt\n\n"
     "# 같은 OpenStack 이라도 배포마다 켠 확장이 다르다. trunk·qos 같은 기능은 확장이 없으면 API 가 404 를 준다\n"
     "# 도구를 붙이기 전에 extension list 로 확인하면 '왜 404 지' 를 미리 막는다",
     pyc('import random\nr = random.sample(' + repr(ON).replace("'", '"') + ', 4) + random.sample(' + repr(OFF).replace("'", '"') + ', 3)\nrandom.shuffle(r)\nopen("/root/needed.txt", "w").write(chr(10).join(r) + chr(10))\nopen("/var/tmp/.lab_needed", "w").write(chr(10).join(r) + chr(10))\n'),
     [chk('없는 확장만 적었다',
          'h=$(openstack extension list --network -f value -c Alias) && [ -n "$h" ] && w=$(sort /var/tmp/.lab_needed | while read a; do echo "$h" | grep -qx "$a" || echo "$a"; done; true) && [ -n "$w" ] && [ "$(grep -v "^ *$" /tmp/missing.txt | sort)" = "$w" ]')])

# 3 ID 로 종류 찾기
b.nt('ID 만 보고 어느 서비스의 무슨 자원인지 찾기',
     '로그에서 UUID 다섯 개를 찾았는데 무엇인지 적혀 있지 않습니다. `/root/ids.txt` 의 ID 마다 자원 종류를 찾아 `/tmp/kinds.txt` 에 `ID 종류` 꼴로 한 줄씩 적으세요. 종류는 `server`, `network`, `port`, `security-group`, `image` 중 하나입니다.',
     'ID 는 서비스마다 따로 만들어서 겹치지 않습니다. `openstack server show ID`, `openstack network show ID`, `openstack port show ID`, `openstack security group show ID`, `openstack image show ID` 를 차례로 해 보고 성공하는 것을 씁니다. 목록(`server list` 등)에서 ID 를 찾아도 됩니다.',
     "for id in $(cat /root/ids.txt); do\n  for k in server network port 'security group' image; do\n"
     "    if openstack $k show $id >/dev/null 2>&1; then echo \"$id $(echo $k | tr ' ' -)\"; break; fi\n  done\ndone > /tmp/kinds.txt\ncat /tmp/kinds.txt\n\n"
     "# 자원 하나가 나오면 '어느 서비스 것인가' 부터 가린다. 서버는 Nova, 네트워크·포트·보안 그룹은 Neutron, 이미지는 Glance\n"
     "# 서버 ID 와 그 서버의 포트 ID 는 다르다. 포트의 device_id 가 서버 ID 다",
     ospy(NET + 'import random\ns = c.compute.wait_for_server(srv("web", n), interval=0.5)\n'
          'p = next(c.network.ports(device_id=s.id))\n'
          'g = c.network.create_security_group(name="web-sg")\n'
          'ids = [s.id, n.id, p.id, g.id, img]\nrandom.shuffle(ids)\n'
          'open("/root/ids.txt", "w").write(chr(10).join(ids) + chr(10))\n'),
     [chk('다섯 ID 의 종류가 모두 맞다',
          sdk('k = {}\n'
              'for s in c.compute.servers(): k[s.id] = "server"\n'
              'for x in c.network.networks(): k[x.id] = "network"\n'
              'for x in c.network.ports(): k[x.id] = "port"\n'
              'for x in c.network.security_groups(): k[x.id] = "security-group"\n'
              'for x in c.image.images(): k[x.id] = "image"\n'
              'want = open("/root/ids.txt").read().split()\n'
              'got = {}\n'
              'for l in open("/tmp/kinds.txt"):\n'
              '    f = l.split()\n'
              '    if len(f) == 2: got[f[0]] = f[1]\n'
              'print("ok" if len(want) == 5 and sorted(got) == sorted(want) and all(got[i] == k.get(i) for i in want) else "no")\n') + ' 2>/dev/null | grep -qx ok')])

# 4 유동 IP 에서 서버까지
b.nt('유동 IP 에서 포트를 거쳐 서버까지 따라가기',
     '외부에서 `/root/fip.txt` 의 유동 IP 로 이상한 트래픽이 들어온다는 알림이 왔습니다. 이 주소가 어느 서버의 어느 포트에 붙어 있는지 Neutron 과 Nova 를 따라가 찾아 `/tmp/fip_owner.txt` 에 `서버이름 포트ID` 한 줄로 적으세요.',
     '`openstack floating ip show 주소 -c port_id` → `openstack port show 포트ID -c device_id` → `openstack server show 장치ID -c name` 순서입니다. 유동 IP 와 포트는 Neutron, 서버는 Nova 자원입니다.',
     "ip=$(cat /root/fip.txt)\n"
     "port=$(openstack floating ip show $ip -f value -c port_id)\n"
     "dev=$(openstack port show $port -f value -c device_id)\n"
     "echo \"$(openstack server show $dev -f value -c name) $port\" > /tmp/fip_owner.txt\ncat /tmp/fip_owner.txt\n\n"
     "# 유동 IP 는 서버가 아니라 포트에 붙는다. 서버에 NIC 가 둘이면 어느 포트인지까지 알아야 막거나 옮길 수 있다\n"
     "# server list 의 Networks 칸에도 주소가 보이지만, 포트 ID 는 Neutron 을 따라가야 나온다",
     ospy(NET + 'import random\n'
          'pub = c.network.find_network("public")\n'
          'r = c.network.create_router(name="edge", external_gateway_info={"network_id": pub.id})\n'
          'c.network.add_interface_to_router(r, subnet_id=c.network.find_subnet("app-sub").id)\n'
          'nm = random.sample(["api1", "api2", "batch", "cache", "web1", "web2"], 3)\n'
          'ss = [srv(x, n) for x in nm]\nss = [c.compute.wait_for_server(s, interval=0.5) for s in ss]\n'
          't = random.choice(ss)\np = next(c.network.ports(device_id=t.id))\n'
          'f = c.network.create_ip(floating_network_id=pub.id, port_id=p.id)\n'
          'open("/root/fip.txt", "w").write(f.floating_ip_address + chr(10))\n'),
     [chk('서버 이름과 포트 ID 가 맞다',
          sdk('a = open("/root/fip.txt").read().strip()\n'
              'f = list(c.network.ips(floating_ip_address=a))\n'
              'p = c.network.get_port(f[0].port_id)\n'
              's = c.compute.get_server(p.device_id)\n'
              'print("ok" if open("/tmp/fip_owner.txt").read().split() == [s.name, p.id] else "no")\n') + ' 2>/dev/null | grep -qx ok')])

# 5 쿼터를 거는 서비스
RES = ["instances", "cores", "ram", "key-pairs", "server-groups", "networks", "subnets", "ports", "floating_ips", "routers", "security_groups", "security_group_rules"]
b.nt('쿼터마다 어느 서비스가 거는지 가리기',
     '"쿼터 초과" 오류를 받으면 어느 서비스의 쿼터인지 알아야 담당자에게 늘려 달라고 할 수 있습니다. `/root/res.txt` 의 쿼터 이름마다 실제로 제한값을 거는 서비스를 찾아 `/tmp/res_service.txt` 에 `쿼터이름 compute` 또는 `쿼터이름 network` 꼴로 한 줄씩 적으세요.',
     '`openstack quota show --compute` 와 `openstack quota show --network` 가 서비스별 쿼터입니다. 두 쪽에 다 나오는 이름은 값이 `None` 이 아닌 쪽이 실제로 거는 서비스입니다.',
     "openstack quota show --compute -f value | awk '$2 != \"None\" {print $1, \"compute\"}' > /tmp/q.txt\n"
     "openstack quota show --network -f value | awk '$2 != \"None\" {print $1, \"network\"}' >> /tmp/q.txt\n"
     "while read r; do grep \"^$r \" /tmp/q.txt; done < /root/res.txt > /tmp/res_service.txt\ncat /tmp/res_service.txt\n\n"
     "# 인스턴스·코어·램·키페어는 Nova, 네트워크·포트·유동 IP·라우터·보안 그룹은 Neutron 이 센다\n"
     "# quota show --compute 의 floating_ips·networks 는 옛 nova-network 시절 이름만 남은 것(None)이다",
     pyc('import random\nr = random.sample(' + repr(RES[:5]).replace("'", '"') + ', 2) + [random.choice(["floating_ips", "networks"])] + random.sample(' + repr([x for x in RES[5:] if x not in ("floating_ips", "networks")]).replace("'", '"') + ', 2)\nrandom.shuffle(r)\nopen("/root/res.txt", "w").write(chr(10).join(r) + chr(10))\nopen("/var/tmp/.lab_res", "w").write(chr(10).join(r) + chr(10))\n'),
     [chk('쿼터마다 서비스가 맞다',
          'q=$( { openstack quota show --compute -f value | awk \'$2 != "None" {print $1, "compute"}\'; openstack quota show --network -f value | awk \'$2 != "None" {print $1, "network"}\'; } ) && '
          'w=$(while read r; do echo "$q" | grep "^$r "; done < /var/tmp/.lab_res | sort) && [ $(echo "$w" | wc -l) -eq 5 ] && [ "$(grep -v "^ *$" /tmp/res_service.txt | tr -s " " | sort)" = "$w" ]')])

# 6 주인 잃은 포트
b.nt('서버가 사라진 뒤 남은 포트 정리하기',
     'Nova 가 서버를 지우다 중간에 멈춰 Neutron 에 포트가 남았습니다. 이런 포트는 IP 를 붙잡고 있어 주소가 모자라게 만듭니다. `device_owner` 가 `compute:` 로 시작하는데 그 `device_id` 의 서버가 **없는** 포트만 지우세요. 살아 있는 서버의 포트와 서버에 붙지 않은 다른 포트(`vip`)는 그대로 둡니다.\n\n바로 지우면 이 클라우드의 정책이 `compute:` 포트 삭제를 403 으로 막습니다. 주인 정보를 먼저 비우고 지우세요.',
     '`openstack port list --long -c ID -c "Device Owner"` 와 `openstack port show 포트 -c device_id` 로 주인을 보고, `openstack server show 장치ID` 가 실패하면 주인 없는 포트입니다. 주인 정보는 `openstack port set --device-owner "" --device "" 포트` 로 비웁니다.',
     "openstack server list -f value -c ID | sort > /tmp/srv.txt\n"
     "for p in $(openstack port list --device-owner compute:nova -f value -c ID); do\n"
     "  d=$(openstack port show $p -f value -c device_id)\n"
     "  grep -qx \"$d\" /tmp/srv.txt && continue\n  openstack port set --device-owner '' --device '' $p && openstack port delete $p\ndone\n"
     "openstack port list --long -c Name -c Status -c 'Device Owner'\n\n"
     "# 서버는 Nova, 포트는 Neutron 이 따로 저장한다. 두 서비스 사이 일이 중간에 끊기면 한쪽에만 흔적이 남는다\n"
     "# 지우기 전에 반드시 '주인이 정말 없는지' 를 다른 서비스(Nova)에 물어 확인한다. 살아 있는 서버의 포트를 비우면 그 서버의 네트워크가 끊긴다\n"
     "# Nova 가 쓰는 포트를 함부로 못 지우게 막는 정책이 있어 주인 정보를 먼저 비운다(운영에서는 보통 관리자가 지운다)",
     ospy(NET + 'import random, uuid\n'
          'ss = [srv(x, n) for x in ("app1", "app2")]\nss = [c.compute.wait_for_server(s, interval=0.5) for s in ss]\n'
          'live = [next(c.network.ports(device_id=s.id)).id for s in ss]\n'
          'v = c.network.create_port(network_id=n.id, name="vip")\n'
          'k = random.randint(2, 3)\n'
          'for i in range(k):\n    c.network.create_port(network_id=n.id, device_owner="compute:nova", device_id=str(uuid.uuid4()))\n'
          'open("/var/tmp/.lab_keep", "w").write(" ".join(live + [v.id]))\n'),
     [chk('주인 없는 포트만 지워졌다',
          sdk('keep = open("/var/tmp/.lab_keep").read().split()\n'
              'sv = {s.id for s in c.compute.servers()}\n'
              'ps = list(c.network.ports(network_id=c.network.find_network("app-net").id))\n'
              'orph = [p for p in ps if (p.device_owner or "").startswith("compute:") and p.device_id not in sv]\n'
              'ids = {p.id for p in ps}\n'
              'pd = {p.id: p for p in ps}\n'
              'live = keep[:2]\n'
              'ok = not orph and all(i in pd for i in keep) and len(sv) == 2 and all(pd[i].device_owner == "compute:nova" and pd[i].device_id in sv for i in live) and len([p for p in ps if not (p.device_owner or "").startswith("network:")]) == 3\n'
              'print("ok" if ok else "no")\n') + ' 2>/dev/null | grep -qx ok')])

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    1: EX + '''cat /root/cmd.txt
openstack --debug $(cat /root/cmd.txt) 2>&1 | grep '^REQ: curl'

# 요청 주소마다 호스트 뒤의 포트 번호를 본다. 카탈로그에서 그 포트를 쓰는 서비스의 Type 을 찾는다
openstack catalog list

# 포트가 5001 과 8774 였다면 identity 와 compute 다. 내 화면에 나온 포트의 서비스를 알파벳순으로 한 줄에 하나씩 적는다
echo compute > /tmp/services.txt
echo identity >> /tmp/services.txt

# server list 는 이미지 이름을 보여 주려고 Glance 도 부른다. --debug 로 보면 '이 명령이 느린 이유'와 '이 오류가 어느 서비스에서 왔는지'가 보인다
# 토큰 응답 본문에 카탈로그 주소가 모두 찍히므로 REQ 줄만 골라야 한다''',
    2: EX + '''cat /root/needed.txt
openstack extension list --network -f value -c Alias | sort

# 요구 목록에서 위 결과에 없는 것만 적는다. tag 와 standard-attr-tag 처럼 비슷한 이름은 다른 확장이다
printf '%s\\n' dns-integration segment trunk > /tmp/missing.txt
cat /tmp/missing.txt

# 같은 OpenStack 이라도 배포마다 켠 확장이 다르다. trunk·qos 같은 기능은 확장이 없으면 API 가 404 를 준다
# 도구를 붙이기 전에 extension list 로 확인하면 '왜 404 지' 를 미리 막는다''',
    3: EX + '''cat /root/ids.txt

# 목록마다 ID 칸을 보고 위 ID 가 어디에 있는지 찾는다
openstack server list
openstack network list
openstack port list
openstack security group list
openstack image list

# 찾은 종류를 ID 옆에 적는다
```edit /tmp/kinds.txt
+2a597b95-b1c1-4213-bfb3-9b5fb406cbcb server
+cdeefa5f-3964-4645-8ef1-d292d955f264 image
+b3ed6dbb-2377-42dd-af20-4f157dec723d security-group
+24fd3810-ca29-418f-aff4-c05a186b294f network
+d0431486-3916-4cc7-8db8-70e3eb3d1113 port
```

# 자원 하나가 나오면 '어느 서비스 것인가' 부터 가린다. 서버는 Nova, 네트워크·포트·보안 그룹은 Neutron, 이미지는 Glance
# 서버 ID 와 그 서버의 포트 ID 는 다르다. 포트의 device_id 가 서버 ID 다''',
    4: EX + '''cat /root/fip.txt
openstack floating ip show 198.18.2.235 -c port_id
openstack port show fff6ee86-dac9-488e-a0b3-2d1edc717bbc -c device_id
openstack server show fa267df6-d9bc-4a79-957a-b26c2a4b2ff3 -c name

echo 'web1 fff6ee86-dac9-488e-a0b3-2d1edc717bbc' > /tmp/fip_owner.txt

# 유동 IP 는 서버가 아니라 포트에 붙는다. 서버에 NIC 가 둘이면 어느 포트인지까지 알아야 막거나 옮길 수 있다
# server list 의 Networks 칸에도 주소가 보이지만, 포트 ID 는 Neutron 을 따라가야 나온다''',
    5: EX + '''cat /root/res.txt
openstack quota show --compute
openstack quota show --network

# 이름마다 값이 None 이 아닌 쪽의 서비스를 적는다
```edit /tmp/res_service.txt
+ports network
+instances compute
+security_groups network
+floating_ips network
+key-pairs compute
```

# 인스턴스·코어·램·키페어는 Nova, 네트워크·포트·유동 IP·라우터·보안 그룹은 Neutron 이 센다
# quota show --compute 의 floating_ips·networks 는 옛 nova-network 시절 이름만 남은 것(None)이다''',
    6: EX + '''openstack server list -c ID -c Name

# 서버마다 붙은 포트를 보고, compute:nova 포트 전체와 비교한다
for s in $(openstack server list -f value -c Name); do openstack port list --server $s -c ID; done
openstack port list --device-owner compute:nova -c ID -c Status

# 어느 서버에도 붙지 않은 포트의 주인 정보를 비우고 지운다
openstack port set --device-owner "" --device "" 7f3d782e-e087-4112-8785-e97468b45f3f
openstack port delete 7f3d782e-e087-4112-8785-e97468b45f3f
openstack port set --device-owner "" --device "" 99450429-ac56-4f6a-92bd-707220facc31
openstack port delete 99450429-ac56-4f6a-92bd-707220facc31
openstack port list

# 서버는 Nova, 포트는 Neutron 이 따로 저장한다. 두 서비스 사이 일이 중간에 끊기면 한쪽에만 흔적이 남는다
# 지우기 전에 반드시 '주인이 정말 없는지' 를 다른 서비스(Nova)에 물어 확인한다. 살아 있는 서버의 포트를 비우면 그 서버의 네트워크가 끊긴다
# Nova 가 쓰는 포트를 함부로 못 지우게 막는 정책이 있어 주인 정보를 먼저 비운다(운영에서는 보통 관리자가 지운다)''',
})

if __name__ == '__main__':
    preview(b)
