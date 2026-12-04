import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from gen_pilot_sets import *
from os_lab import ospy
# 세트 1061: OpenStack 단원 38(네트워크) 첫 실습 — 퀴즈 358(보안 그룹·플로팅 IP·프로바이더와 셀프서비스) 바로 뒤, 385 앞에 둔다.
# 근거: OpenStack 분야에 진짜 CLI 실습이 없었다(gap_openstack.md). 공유 미니 클라우드 조각 4 (docs/specs/spec_openstack_lab.md).
# 샌드박스 openstack: 문제마다 새 프로젝트. Neutron 은 API 만 진짜이고 패킷은 흐르지 않는다(자체 ML2 드라이버 etude_fake).
#   그래도 라우터·플로팅 IP 의 DB 규칙은 진짜다. 2026-12-04 로컬 제어부에서 확인: 서브넷이 라우터로 외부망과 이어지지 않으면
#   server add floating ip 가 "External network ... is not reachable from subnet ..."(404)로 거절된다.
#   학습자 쿼터: 네트워크 3, 서브넷 3, 라우터 2, 플로팅 IP 2, 보안 그룹 5.
# 채점은 15초 안에 끝나야 해 openstack 호출을 문제당 3번 이하로 줄였다(한 번 약 1.6초, 로컬에서 채점 최대 약 5초). 라우터 안쪽 연결은 port list --router 로 한 번에 본다. 4번은 web1 의 고정 IP 를 setup 이 파일로 남긴다.
# 비교한 세트: 357(네트워크 부품 퀴즈), 358(보안 그룹·플로팅 IP 퀴즈), 585(SSH 불가 상황집, 샘플 읽기).

b = SetBuilder(1061, 'OpenStack 네트워크 손연습: 네트워크·서브넷 만들기, 라우터로 바깥과 잇기, 보안 그룹으로 포트 열기, 플로팅 IP 가 붙지 않을 때',
               '앞 퀴즈에서 본 셀프서비스 네트워크의 부품을 진짜 openstack 명령으로 만들고 잇습니다. 터미널마다 나만의 OpenStack 프로젝트가 주어지고, 외부 네트워크 `public` 은 모두가 함께 씁니다. 실습용 클라우드라 패킷이 실제로 오가지는 않지만, 명령과 오류는 실제 OpenStack 과 같습니다.',
               'openstack', 'OpenStack', 38, 0, '🛜',
               [{"title": "openstack router 명령", "url": "https://docs.openstack.org/python-openstackclient/latest/cli/command-objects/router.html"},
                {"title": "openstack security group rule 명령", "url": "https://docs.openstack.org/python-openstackclient/latest/cli/command-objects/security-group-rule.html"},
                {"title": "openstack floating ip 명령", "url": "https://docs.openstack.org/python-openstackclient/latest/cli/command-objects/floating-ip.html"}], 1061)
b.use_case = '새 서비스망을 꾸리거나 바깥에서 서버에 접속이 안 될 때, 서브넷·라우터·보안 그룹·플로팅 IP 를 차례로 만들고 확인할 수 있어요.'

# 1
b.nt('네트워크와 서브넷 만들기',
     '서비스용 네트워크 `svc-net` 과 그 안의 서브넷 `svc-sub` 를 만드세요. 주소 범위는 `192.168.50.0/24` 이고, 서버들이 받을 DNS 서버는 `192.0.2.53` 입니다. 게이트웨이는 기본값(범위의 첫 주소)을 그대로 씁니다.',
     '`openstack network create 이름` 으로 네트워크를 만든 뒤, `openstack subnet create` 에 `--network`, `--subnet-range`, `--dns-nameserver` 를 주고 마지막에 서브넷 이름을 씁니다.',
     "openstack network create svc-net\nopenstack subnet create --network svc-net --subnet-range 192.168.50.0/24 --dns-nameserver 192.0.2.53 svc-sub\nopenstack subnet show svc-sub\n\n# 네트워크는 L2 영역이고 주소는 서브넷이 정한다. DHCP 는 기본으로 켜져 서버가 주소·게이트웨이·DNS 를 자동으로 받는다",
     'true',
     [chk('svc-sub 의 범위·게이트웨이·DNS 가 맞다', 'openstack subnet show svc-sub -f json | jq -e \'.cidr == "192.168.50.0/24" and .gateway_ip == "192.168.50.1" and any(.dns_nameservers[]; . == "192.0.2.53")\' >/dev/null'),
      chk('svc-sub 가 svc-net 에 있다', '[ "$(openstack subnet show svc-sub -f value -c network_id)" = "$(openstack network show svc-net -f value -c id)" ]')])

# 2
b.nt('라우터로 바깥과 잇기',
     '서브넷 `app-sub` 의 서버들이 외부 네트워크 `public` 과 통신할 수 있게 라우터 `edge` 를 만드세요. 라우터의 바깥쪽은 `public` 에, 안쪽은 `app-sub` 에 연결합니다.',
     '`openstack router create 이름` 으로 라우터를 만든 뒤, `openstack router set --external-gateway 외부네트워크 라우터` 로 바깥쪽을, `openstack router add subnet 라우터 서브넷` 으로 안쪽을 잇습니다. 결과는 `openstack router show` 로 봅니다.',
     "openstack router create edge\nopenstack router set --external-gateway public edge\nopenstack router add subnet edge app-sub\nopenstack router show edge\n\n# external_gateway_info 에 public 쪽 주소가, interfaces_info 에 app-sub 의 게이트웨이 주소가 보인다\n# 라우터는 안쪽 서버의 주소를 바깥쪽 주소로 바꿔(SNAT) 내보낸다",
     ospy('net("app-net", "10.30.0.0/24")\n'),
     [chk('바깥쪽이 public 에 연결됐다', '[ "$(openstack router show edge -f json | jq -r .external_gateway_info.network_id)" = "$(openstack network show public -f value -c id)" ]'),
      chk('안쪽이 app-sub 에 연결됐다', '[ -n "$(openstack port list --router edge --fixed-ip subnet=app-sub -f value -c ID)" ]')])

# 3
b.nt('보안 그룹으로 필요한 포트만 열기',
     '웹 서버용 보안 그룹 `web-sg` 를 만드세요. 들어오는 트래픽은 TCP 80 을 어디서나(`0.0.0.0/0`), TCP 22 는 관리망 `203.0.113.0/24` 에서만 허용합니다. 그 밖에 들어오는 규칙은 두지 않습니다.',
     '`openstack security group create 이름` 으로 그룹을 만들고, 규칙은 `openstack security group rule create` 에 `--protocol`, `--dst-port`, `--remote-ip` 를 주고 마지막에 그룹 이름을 씁니다. 방향을 주지 않으면 들어오는(ingress) 규칙입니다. 결과는 `openstack security group rule list 그룹` 으로 봅니다.',
     "openstack security group create web-sg\nopenstack security group rule create --protocol tcp --dst-port 80 --remote-ip 0.0.0.0/0 web-sg\nopenstack security group rule create --protocol tcp --dst-port 22 --remote-ip 203.0.113.0/24 web-sg\nopenstack security group rule list web-sg\n\n# 새 보안 그룹에는 나가는(egress) 규칙 두 개(IPv4·IPv6)만 있다. 들어오는 것은 허용한 것만 통과한다\n# 서버에 붙이려면 openstack server add security group 서버 web-sg",
     'true',
     [chk('들어오는 규칙이 80(어디서나)과 22(관리망) 둘뿐이다', '[ "$(openstack security group rule list web-sg --ingress -f value -c "IP Protocol" -c "IP Range" -c "Port Range" | sort | tr "\\n" " ")" = "tcp 0.0.0.0/0 80:80 tcp 203.0.113.0/24 22:22 " ]')])

# 4
b.nt('플로팅 IP 가 붙지 않을 때',
     '바깥에서 서버 `web1` 에 접속할 수 있게, 외부 네트워크 `public` 에서 플로팅 IP 를 하나 받아 `web1` 에 붙이세요. 붙인 주소는 `/tmp/fip.txt` 에 주소만 적습니다. 붙이다 오류가 나면 메시지를 읽고 원인을 고친 뒤 다시 붙입니다. 라우터는 이미 있는 `edge` 를 쓰고 새로 만들지 않습니다.',
     '`openstack floating ip create 외부네트워크` 로 주소를 받고 `openstack server add floating ip 서버 주소` 로 붙입니다. "is not reachable from subnet" 은 서버의 서브넷에서 외부 네트워크로 가는 라우터 경로가 없다는 뜻입니다. `openstack router show edge` 로 라우터가 어디에 연결됐는지 보세요.',
     "ip=$(openstack floating ip create public -f value -c floating_ip_address)\nopenstack server add floating ip web1 \"$ip\"   # not reachable from subnet 오류\nopenstack router show edge                     # 바깥쪽(public)만 있고 안쪽 연결이 없다\nopenstack router add subnet edge app-sub\nopenstack server add floating ip web1 \"$ip\"\necho \"$ip\" > /tmp/fip.txt\nopenstack floating ip list\n\n# 플로팅 IP 는 라우터가 바깥 주소를 안쪽 고정 IP 로 바꿔 주는(DNAT) 것이라, 서버의 서브넷이 외부망과 이어진 라우터에 붙어 있어야 한다\n# 붙은 뒤에도 접속이 안 되면 다음은 보안 그룹 규칙을 본다",
     ospy('n = net("app-net", "10.40.0.0/24")\n'
          'pub = c.network.find_network("public")\n'
          'c.network.create_router(name="edge", external_gateway_info={"network_id": pub.id})\n'
          's = srv("web1", n, wait=True)\n'
          'open("/var/tmp/.lab_web1_ip", "w").write(s.addresses["app-net"][0]["addr"])\n'),
     [chk('web1 에 플로팅 IP 가 붙었다', 'openstack floating ip list -f value -c "Floating IP Address" -c "Fixed IP Address" | awk \'{print $2}\' | grep -qxF "$(cat /var/tmp/.lab_web1_ip)"'),
      chk('적은 주소가 web1 의 플로팅 IP 다', 'openstack floating ip list -f value -c "Floating IP Address" -c "Fixed IP Address" | grep -qxF "$(tr -d " \\n" < /tmp/fip.txt) $(cat /var/tmp/.lab_web1_ip)"'),
      chk('라우터는 edge 하나뿐이다', '[ "$(openstack router list -f value -c Name)" = edge ]')])

b.choice('보안 그룹을 붙이지 않은 서버에 SSH 가 안 될 때',
         '`default` 보안 그룹만 붙은 새 서버에 플로팅 IP 를 붙였는데, 바깥에서 SSH(22) 접속이 되지 않습니다. 가장 알맞은 이유는?',
         '보안 그룹이 들어오는 트래픽과 나가는 트래픽을 기본으로 어떻게 다루는지 떠올려 보세요.',
         ['들어오는 트래픽은 규칙으로 허용한 것만 통과하는데, 바깥에서 오는 22 를 허용하는 규칙이 없다', 'default 그룹은 나가는 트래픽까지 모두 막아 SSH 응답 패킷이 서버 밖으로 돌아가지 못한다', '플로팅 IP 는 웹 같은 일부 포트만 전달하고 SSH 는 서버의 고정 IP 로만 접속할 수 있다', '새로 붙인 보안 그룹 규칙은 서버를 다시 시작해야 하이퍼바이저에 적용된다'], 0,
         '보안 그룹은 들어오는 트래픽을 기본으로 막고 규칙으로 허용한 것만 통과시킵니다. `default` 그룹은 나가는 트래픽과 같은 그룹 서버끼리의 트래픽만 허용하므로 바깥에서 오는 22 는 막힙니다. 규칙은 서버를 다시 시작하지 않아도 바로 적용됩니다.')

b.fill('라우터의 바깥쪽 잇기',
       '라우터 `edge` 의 바깥쪽을 외부 네트워크 `public` 에 연결하려 합니다. 빈칸을 고르세요.',
       '라우터가 외부로 나가는 출구를 부르는 이름입니다.',
       'openstack router set --{0} public edge',
       ['external-gateway', 'route', 'enable-snat', 'ha'], [0],
       '`--external-gateway` 는 라우터의 바깥쪽을 외부 네트워크에 잇습니다. `--route` 는 정적 경로(destination=…,gateway=…)를, `--enable-snat` 은 이미 이은 바깥쪽의 SNAT 사용 여부를, `--ha` 는 라우터 이중화를 정합니다.')

if __name__ == '__main__':
    preview(b)
