import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from gen_pilot_sets import *
from os_lab import ospy, PY
# 세트 1068: OpenStack 단원 36(서비스 지도) 첫 진짜 실습 — 서비스끼리 어떻게 이어지는지 내 프로젝트에서 직접 따라간다. 390 뒤에 둔다.
# 근거: 2026-12-07 Jiho "컨텐츠 보강, 실습 보강 작업 시작하자". OpenStack 실습 비율 13.5% → 29% 목표. 단원 36 은 퀴즈만 셋(353·354·390)이었다.
# 샌드박스 openstack. 2026-12-07 클라우드 제어부에서 확인: compute 주소의 뿌리(/)는 토큰 없이 버전 문서를 준다(v2.1, version 2.104, min 2.1).
#   OS_COMPUTE_API_VERSION=2.1 로 server set --tag 하면 "--os-compute-api-version 2.26 or greater is required to support the --tag option".
#   --debug 출력에 x-openstack-request-id 가 응답마다 찍히고, server event list 의 Request ID 와 같다.
#   서버를 만들면 Nova 가 Neutron 에 포트를 만들게 하고(device_owner compute:nova, device_id = 서버 ID), 이미지는 Glance 에서 가져온다.
#   제어부 버전이 바뀌면 최대 마이크로버전이 달라지므로 채점은 고정값이 아니라 그 자리에서 읽은 값과 비교한다.
# 비교한 세트: 353·354·390(서비스 지도 퀴즈), 607(openrc·토큰·카탈로그·REST, 샘플 읽기), 1064(카탈로그에서 compute 주소·토큰으로 REST).
#   1064 는 Keystone 쪽(토큰·카탈로그)을 다뤘다. 여기서는 서비스 사이(Nova↔Neutron·Glance), API 버전, 요청 ID 를 따라간다.

def sdk(code):
    src = 'import openstack\nc = openstack.connect()\n' + code
    assert "'" not in src
    return f"{PY} -c '{src}'"

CURL_NOVA = 'u=$(openstack catalog show compute -f json | jq -r \'.endpoints[] | select(.interface == "public") | .url\')'

b = SetBuilder(1068, 'OpenStack 서비스 지도 손연습: 서비스별 포트 찾기, API 버전 알아내기, 마이크로버전이 모자랄 때, 요청 ID 따라가기, 서버 하나에 얽힌 서비스들',
               '퀴즈로 본 서비스 지도(Keystone·Nova·Neutron·Glance)를 내 프로젝트에서 직접 따라갑니다. 카탈로그로 서비스별 주소와 포트를 찾고, API 가 지원하는 버전을 묻고, 마이크로버전이 모자라 실패하는 명령을 고치고, 요청 ID 로 내 요청을 찾고, 서버 하나를 만들 때 Neutron 포트와 Glance 이미지가 어떻게 얽히는지 봅니다.',
               'openstack', 'OpenStack', 36, 0, '🗺️',
               [{"title": "Nova API 마이크로버전", "url": "https://docs.openstack.org/nova/latest/reference/api-microversion-history.html"},
                {"title": "openstack catalog 명령", "url": "https://docs.openstack.org/python-openstackclient/latest/cli/command-objects/catalog.html"},
                {"title": "요청 ID(request id)", "url": "https://docs.openstack.org/api-guide/compute/faults.html"}], 1068)
b.use_case = '카탈로그·버전 문서·요청 ID 로 어느 서비스가 응답했는지 따라가고, 마이크로버전 오류를 바로 고칠 수 있어요.'

NET = 'n = net("app-net", "10.20.0.0/24")\n'

# 1 서비스별 포트
b.nt('카탈로그로 서비스별 포트 찾기',
     '방화벽 담당자가 "이 클라우드의 API 가 어떤 포트를 쓰는지" 묻습니다. 카탈로그에서 서비스 종류(type)별 **public 주소의 포트 번호**를 찾아 `/tmp/ports.txt` 에 `종류 포트` 꼴로 한 줄에 하나씩, 종류 이름순으로 적으세요. 예: `compute 8774`\n\n'
     '카탈로그의 모든 서비스(identity, image, network, compute, placement 등)를 빠짐없이 적습니다.',
     '`openstack catalog list` 는 서비스마다 `Type` 과 `Endpoints` 를 보여 줍니다. public 주소의 `://호스트:포트/…` 에서 포트만 적으면 됩니다. 종류 이름의 알파벳 순서로 적으세요.',
     "openstack catalog list\n"
     "openstack catalog list -f json | jq -r '.[] | .Type as $t | .Endpoints[] | select(.interface == \"public\") | \"\\($t) \\(.url | capture(\":(?<p>[0-9]+)(/|$)\").p)\"' | sort > /tmp/ports.txt\n"
     "cat /tmp/ports.txt\n\n"
     "# identity(Keystone)·compute(Nova)·network(Neutron)·image(Glance)·placement 는 서로 다른 웹 서비스라 포트가 다르다\n"
     "# 운영 클라우드는 보통 한 주소(443) 뒤에 프록시로 경로를 나눠 두기도 한다. 그래도 카탈로그가 정답이다",
     'true',
     [chk('적은 종류와 포트가 카탈로그와 같다',
          '[ "$(openstack catalog list -f json | jq -r \'.[] | .Type as $t | .Endpoints[] | select(.interface == "public") | "\\($t) \\(.url | capture(":(?<p>[0-9]+)(/|$)").p)"\' | sort)" = "$(grep -v "^$" /tmp/ports.txt)" ]')])

# 2 버전 문서
b.nt('API 가 지원하는 버전 알아내기',
     '오래된 자동화 도구가 이 클라우드의 Nova 에서 어떤 마이크로버전까지 쓸 수 있는지 알아야 합니다. compute 서비스에 **직접 물어서**(버전 문서), 지원하는 가장 높은 마이크로버전(예: `2.95`)을 `/tmp/nova_max.txt` 에, 가장 낮은 것을 `/tmp/nova_min.txt` 에 적으세요.',
     '카탈로그의 compute public 주소(…/v2.1)를 `curl` 로 부르면 그 API 버전의 문서가 옵니다. 버전 문서는 토큰 없이도 읽을 수 있습니다. 응답의 `version.version` 이 최대, `version.min_version` 이 최소입니다.',
     CURL_NOVA.replace("\\'", "'") + "\n"
     "curl -s $u/ | jq .version\n"
     "curl -s $u/ | jq -r .version.version > /tmp/nova_max.txt\n"
     "curl -s $u/ | jq -r .version.min_version > /tmp/nova_min.txt\n"
     "curl -s ${u%/v2.1}/ | jq -c '.versions[] | {id, status}'   # 뿌리(/)에는 v2.0(DEPRECATED)·v2.1(CURRENT) 목록이 있다\n\n"
     "# 마이크로버전은 같은 /v2.1 주소에서 요청 머리글 OpenStack-API-Version: compute 2.xx 로 고른다. 높을수록 새 기능·새 필드가 생긴다\n"
     "# 클라이언트와 서버가 함께 지원하는 가장 높은 버전을 쓰는 것이 보통이다(openstackclient 가 알아서 협상한다)",
     'true',
     [chk('최대·최소 마이크로버전이 맞다',
          CURL_NOVA + ' && v=$(curl -s "$u/") && [ "$(tr -d " \\n" < /tmp/nova_max.txt)" = "$(printf "%s\\n" "$v" | jq -r .version.version)" ] && '
          '[ "$(tr -d " \\n" < /tmp/nova_min.txt)" = "$(printf "%s\\n" "$v" | jq -r .version.min_version)" ] && [ -n "$(printf "%s\\n" "$v" | jq -r .version.version)" ]')])

# 3 마이크로버전 모자람
TAGSH = ("#!/bin/sh\n# 배포가 끝나면 서버에 릴리스 태그를 단다. 사용: tag-release.sh 서버 태그\n"
         "export OS_COMPUTE_API_VERSION=2.1   # 옛 도구와 맞춘다며 누군가 고정해 둠\n"
         "openstack server set --tag \"$2\" \"$1\"\n")
b.nt('마이크로버전이 모자라 실패하는 스크립트 고치기',
     '배포 스크립트 `/root/tag-release.sh 서버 태그` 가 서버에 태그를 달다 실패합니다. 오류 메시지를 읽고 스크립트를 고친 뒤, `/root/tag-release.sh api release-42` 를 돌려 서버 `api` 에 태그 `release-42` 를 다세요.\n\n'
     '고친 스크립트는 다른 서버·태그로 불러도 동작해야 합니다.',
     '`sh /root/tag-release.sh api release-42` 의 오류에 필요한 최소 마이크로버전이 나옵니다. 스크립트가 고정한 `OS_COMPUTE_API_VERSION` 을 그 이상으로 올리거나, 고정을 빼서 클라이언트가 협상하게 합니다.',
     "sh /root/tag-release.sh api release-42   # --os-compute-api-version 2.26 or greater is required to support the --tag option\n"
     "sed -i 's/^export OS_COMPUTE_API_VERSION=2.1 .*/export OS_COMPUTE_API_VERSION=2.26/' /root/tag-release.sh\n"
     "sh /root/tag-release.sh api release-42\n"
     "openstack server show api -c tags\n\n"
     "# 서버 태그는 Nova 2.26 에서 생겼다. 마이크로버전을 낮게 고정하면 그 뒤에 생긴 기능·필드를 쓰지 못한다\n"
     "# 고정은 결과 모양이 바뀌면 깨지는 스크립트를 지키려고 하는 것이니, 필요한 기능의 최소 버전으로 맞춘다",
     'echo ' + __import__('base64').b64encode(TAGSH.encode()).decode() + ' | base64 -d > /root/tag-release.sh && chmod +x /root/tag-release.sh && '
     + ospy(NET + 'c.compute.wait_for_server(srv("api", n), interval=0.5)\nc.compute.wait_for_server(srv("worker", n), interval=0.5)\n'),
     [chk('api 에 release-42 태그가 있다', sdk('s = c.compute.find_server("api")\nprint("ok" if s and "release-42" in (c.compute.get_server(s.id).tags or []) else "no")\n') + ' | grep -qx ok'),
      chk('고친 스크립트가 다른 서버·태그로도 동작한다',
          't=t$(date +%N) && sh /root/tag-release.sh worker $t >/dev/null 2>&1 && '
          + sdk('import sys\ns = c.compute.find_server("worker")\nprint(" ".join(c.compute.get_server(s.id).tags or []))\n') + ' | tr " " "\\n" | grep -qx "$t"')])

# 4 요청 ID
b.nt('요청 ID 로 내 요청 찾기',
     '서버 `web1` 을 끄는 요청이 이상하게 느렸다는 보고가 있어, 관리자에게 **그 요청의 요청 ID** 를 알려 주려 합니다.\n\n'
     '`web1` 을 끄고(stop), 내가 보낸 그 stop 요청의 요청 ID(`req-…`)를 `/tmp/stop_req.txt` 에 적으세요. `web1` 은 `SHUTOFF` 가 되어야 합니다.',
     '`openstack --debug server stop web1` 은 주고받은 HTTP 요청·응답을 보여 주며, 응답 머리글 `x-openstack-request-id` 가 요청 ID 입니다. 서버 작업의 요청 ID 는 `openstack server event list web1` 에도 남습니다.',
     "openstack --debug server stop web1 2>&1 | grep -i 'x-openstack-request-id'   # 마지막 POST .../action 응답의 ID\n"
     "openstack server event list web1\n"
     "openstack server event list web1 -f value -c 'Request ID' -c Action | awk '$2==\"stop\"{print $1}' > /tmp/stop_req.txt\n"
     "openstack server show web1 -c status\n\n"
     "# 요청 ID 는 API 서비스가 요청마다 붙이고 그 서비스의 로그 모든 줄에 함께 찍힌다. 관리자는 이 ID 하나로 nova-api·conductor·compute 로그를 이어 찾는다\n"
     "# 다른 서비스로 넘어가는 요청은 global request id 로 이어진다",
     ospy(NET + 'c.compute.wait_for_server(srv("web1", n), interval=0.5)\n'),
     [chk('web1 이 SHUTOFF 이고 적은 ID 가 stop 요청의 ID 다',
          '[ "$(openstack server show web1 -f value -c status)" = SHUTOFF ] && r=$(tr -d " \\n" < /tmp/stop_req.txt) && [ -n "$r" ] && '
          'openstack server event list web1 -f value -c "Request ID" -c Action | grep -qx "$r stop"')])

# 5 서버 하나에 얽힌 서비스
b.nt('서버 하나에 얽힌 Neutron 포트와 Glance 이미지 찾기',
     '서버 `db1` 은 Nova 가 만들었지만, 네트워크 포트는 Neutron 에, 디스크 이미지는 Glance 에 있습니다. 다음을 찾아 적으세요.\n\n'
     '- `/tmp/db1_port.txt`: `db1` 이 쓰는 Neutron 포트의 ID\n- `/tmp/db1_mac.txt`: 그 포트의 MAC 주소\n- `/tmp/db1_image.txt`: `db1` 을 만든 Glance 이미지의 ID',
     'Neutron 포트 중 `device_id` 가 서버 ID 인 것이 그 서버의 포트입니다: `openstack port list --server db1`. 이미지 ID 는 `openstack server show db1 -c image` 에 있습니다. 이 프로젝트에는 이름이 비슷한 이미지가 여럿 있으니 ID 로 적습니다.',
     "openstack port list --server db1 -f value -c ID > /tmp/db1_port.txt\n"
     "openstack port show $(cat /tmp/db1_port.txt) -f value -c mac_address > /tmp/db1_mac.txt\n"
     "openstack server show db1 -f value -c image   # db-base (이미지ID)\n"
     "openstack server show db1 -f value -c image | sed 's/.*(\\(.*\\))/\\1/' > /tmp/db1_image.txt\n"
     "openstack port show $(cat /tmp/db1_port.txt) -c device_owner -c device_id\n\n"
     "# 서버를 만들면 Nova 가 Glance 에서 이미지를 받고, Neutron 에 포트를 만들게 한다(device_owner compute:nova). Placement 는 자원을 예약한다\n"
     "# 서버가 이상하면 이 연결을 따라 각 서비스의 자원 상태를 함께 본다",
     'yes db | head -c 1048576 > /tmp/.d && ' + ospy(NET + 'import random\n'
          'ims = [c.image.create_image(name="db-base", filename="/tmp/.d", disk_format="raw", container_format="bare", wait=True, allow_duplicates=True) for i in range(3)]\n'
          'm = random.choice(ims)\n'
          'c.network.create_port(network_id=n.id, name="db1-spare")\n'
          's = c.compute.create_server(name="db1", flavor_id="m1.tiny", image_id=m.id, networks=[{"uuid": n.id}])\n'
          'c.compute.wait_for_server(s, interval=0.5)\n') + ' && rm -f /tmp/.d',
     [chk('포트 ID·MAC·이미지 ID 가 db1 의 것이다',
          'w=$(' + sdk('s = c.compute.find_server("db1")\n'
              'p = list(c.network.ports(device_id=s.id))[0]\n'
              'print(p.id, p.mac_address, s.image["id"])\n') + ') && [ -n "$w" ] && '
          '[ "$(cat /tmp/db1_port.txt /tmp/db1_mac.txt /tmp/db1_image.txt | tr -d " " | grep -v "^$" | tr "\\n" " ")" = "$w " ]')])

b.choice('버전 문서를 토큰 없이 읽을 수 있는 이유',
         '`curl http://…:8774/v2.1/` 은 토큰 없이도 버전 정보를 돌려주지만 `curl http://…:8774/v2.1/servers` 는 401 입니다. 버전 문서를 열어 두는 이유는?',
         '클라이언트가 인증하기 전에 알아야 하는 것이 무엇일지 생각해 보세요.',
         ['클라이언트가 인증 전에 어떤 API 버전을 쓸지 정할 수 있게 하려고', '버전 문서에 비밀이 없어서 일부러 보안을 끈 실수다', '버전 문서는 Keystone 이 대신 응답하기 때문이다', '토큰 없이 부르면 관리자 권한으로 처리되기 때문이다'], 0,
         '버전 문서(version discovery)는 클라이언트가 어떤 API 버전·마이크로버전을 쓸 수 있는지 먼저 알아내라고 공개되어 있습니다. 자원(/servers 등)은 토큰이 있어야 하고, 없으면 401 입니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    1: '''openstack catalog list

# 서비스마다 public 주소의 콜론 뒤 숫자를 종류 이름순으로 적는다
echo 'compute 8774' > /tmp/ports.txt
echo 'identity 5001' >> /tmp/ports.txt
echo 'image 9292' >> /tmp/ports.txt
echo 'network 9696' >> /tmp/ports.txt
echo 'placement 8778' >> /tmp/ports.txt
cat /tmp/ports.txt

# identity(Keystone)·compute(Nova)·network(Neutron)·image(Glance)·placement 는 서로 다른 웹 서비스라 포트가 다르다
# 운영 클라우드는 보통 한 주소(443) 뒤에 프록시로 경로를 나눠 두기도 한다. 그래도 카탈로그가 정답이다''',
    2: '''openstack catalog show compute

# public 주소를 curl 로 부른다. version 이 최대, min_version 이 최소다
curl -s http://10.250.0.1:8774/v2.1/ | jq .version

echo 2.104 > /tmp/nova_max.txt
echo 2.1 > /tmp/nova_min.txt

# 마이크로버전은 같은 /v2.1 주소에서 요청 머리글 OpenStack-API-Version: compute 2.xx 로 고른다. 높을수록 새 기능·새 필드가 생긴다
# 클라이언트와 서버가 함께 지원하는 가장 높은 버전을 쓰는 것이 보통이다(openstackclient 가 알아서 협상한다)''',
    3: '''sh /root/tag-release.sh api release-42

# 2.26 이상이 필요하다고 나온다. 스크립트가 2.1 로 고정해 둔 줄을 고친다
```edit /root/tag-release.sh
-export OS_COMPUTE_API_VERSION=2.1   # 옛 도구와 맞춘다며 누군가 고정해 둠
+export OS_COMPUTE_API_VERSION=2.26   # 서버 태그는 2.26 부터 쓸 수 있다
```

sh /root/tag-release.sh api release-42
openstack server show api -c tags

# 서버 태그는 Nova 2.26 에서 생겼다. 마이크로버전을 낮게 고정하면 그 뒤에 생긴 기능·필드를 쓰지 못한다
# 고정은 결과 모양이 바뀌면 깨지는 스크립트를 지키려고 하는 것이니, 필요한 기능의 최소 버전으로 맞춘다''',
    4: '''openstack server stop web1
openstack server event list web1

# Action 이 stop 인 줄의 Request ID 를 뽑아 적는다. 표에서 복사해 echo 로 적어도 된다
openstack server event list web1 -f value -c 'Request ID' -c Action | grep stop | cut -d' ' -f1 > /tmp/stop_req.txt
cat /tmp/stop_req.txt
openstack server show web1 -c status

# 요청 ID 는 API 서비스가 요청마다 붙이고 그 서비스의 로그 모든 줄에 함께 찍힌다. 관리자는 이 ID 하나로 nova-api·conductor·compute 로그를 이어 찾는다
# 다른 서비스로 넘어가는 요청은 global request id 로 이어진다''',
    5: EX + '''openstack port list --server db1
openstack server show db1 -c image

# 포트 표의 ID 와 MAC Address, image 줄의 괄호 안 ID 를 적는다
echo d9ee9a64-becb-47eb-83ea-c64330f80f5b > /tmp/db1_port.txt
echo fa:16:3e:3b:97:c9 > /tmp/db1_mac.txt
echo fd4ea889-70a0-4288-a39e-270ccc9b6b96 > /tmp/db1_image.txt

# 서버를 만들면 Nova 가 Glance 에서 이미지를 받고, Neutron 에 포트를 만들게 한다(device_owner compute:nova). Placement 는 자원을 예약한다
# 서버가 이상하면 이 연결을 따라 각 서비스의 자원 상태를 함께 본다''',
})

if __name__ == '__main__':
    preview(b)
