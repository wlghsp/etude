import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from gen_pilot_sets import *
from os_lab import ospy, PY
# 세트 1093: OpenStack 단원 36(서비스 지도) 실습 3 — 토큰 한 번 받아 여러 서비스 부르기, 서비스 주소 상태 점검 스크립트, 오류가 어느 서비스에서 왔나,
#   NIC 하나에만 보안 그룹(Nova 와 Neutron 의 경계), 서버 태그를 포트 태그로 옮기기, 토큰 속 역할 읽기. 1090 뒤에 둔다. 실습 6개(퀴즈 없음).
# 근거: 2026-12-07 Jiho "컨텐츠 보강, 실습 보강 작업 시작하자". OpenStack 실습 비율 13.5% → 29% 목표. 단원 36 은 실습이 가장 적다.
# 2026-12-07 클라우드 제어부에서 확인:
#   OS_AUTH_TYPE=v3token OS_TOKEN=… OS_PROJECT_ID=… 로 다시 인증하지 않고 명령이 된다(OS_CLOUD 는 비워야 함).
#   카탈로그 public 주소 뿌리(토큰 없이) 응답: identity 200, image 300, network 200, compute 200, placement 는 내부 이름이라 학습자 망에서 닿지 않음(000).
#   오류 문장의 "Client Error for url: http://…:포트/…" 로 서비스를 가린다: keypair 중복 409(8774), 공용 이미지 태그 403(9292), 네트워크 쿼터 409(9696).
#   학습자 토큰의 역할은 member, reader. role assignment list·endpoint list 는 학습자에게 403(2026-12-07 1064 작성 때 확인). 서버 태그(Nova)와 포트 태그(Neutron)는 따로 저장된다.
# 비교한 세트: 1068(카탈로그 포트·버전 문서·요청 ID), 1090(명령이 부르는 서비스·확장·ID 종류·유동 IP·쿼터 서비스·주인 잃은 포트), 1064(토큰·REST).

def sdk(code):
    src = 'import openstack\nc = openstack.connect()\n' + code
    assert "'" not in src
    return f"{PY} -c '{src}'"

def pyc(code):
    assert "'" not in code
    return f"{PY} -c '{code}'"

b = SetBuilder(1093, 'OpenStack 서비스 지도 손연습 3: 토큰 한 번으로 여러 서비스, 서비스 주소 점검, 오류의 출처, NIC 하나에만 보안 그룹, 서버 태그를 포트로, 토큰 속 역할',
               '서비스 사이의 경계를 손으로 확인합니다. Keystone 토큰 하나로 여러 서비스를 부르고, 카탈로그의 서비스 주소가 살아 있는지 점검하고, 오류 문장에서 어느 서비스가 거절했는지 가리고, Nova 로는 안 되는 포트 하나에만 보안 그룹 붙이기를 Neutron 으로 하고, Nova 서버 태그를 Neutron 포트 태그로 옮기고, 토큰 응답에서 내 역할을 읽습니다.',
               'openstack', 'OpenStack', 36, 0, '🗺️',
               [{"title": "Keystone 토큰 인증 API", "url": "https://docs.openstack.org/api-ref/identity/v3/index.html#authentication-and-token-management"},
                {"title": "openstackclient 인증 옵션(v3token)", "url": "https://docs.openstack.org/python-openstackclient/latest/cli/authentication.html"},
                {"title": "Neutron 포트 보안 그룹", "url": "https://docs.openstack.org/python-openstackclient/latest/cli/command-objects/port.html"}], 1093)
b.use_case = '토큰·카탈로그·오류 주소로 서비스 경계를 읽고, Nova 와 Neutron 중 맞는 쪽에서 설정을 바꿀 수 있어요.'

NET = 'n = net("app-net", "10.20.0.0/24")\n'

# 1 토큰 재사용
b.nt('토큰 한 번 받아 여러 서비스 부르기',
     '`openstack` 명령은 부를 때마다 Keystone 에서 토큰을 새로 받습니다. 스크립트 `/root/fast.sh` 를 쓰세요. 처음에 `openstack token issue` 로 토큰을 **한 번만** 받고, 그 토큰으로 다시 인증하지 않고 `openstack server list -f value -c Name` 과 `openstack network list -f value -c Name` 을 차례로 실행해 결과를 찍습니다.',
     '토큰 인증은 `OS_AUTH_TYPE=v3token`, `OS_TOKEN=토큰`, `OS_PROJECT_ID=프로젝트ID`, `OS_AUTH_URL=주소` 로 합니다. `OS_CLOUD` 가 남아 있으면 clouds.yaml 의 비밀번호 인증이 쓰이니 비웁니다. 토큰과 프로젝트 ID 는 `openstack token issue -f shell -c id -c project_id --prefix tk_` **한 번**으로 함께 받아 `eval` 하고, 주소는 `/root/openrc` 의 `OS_AUTH_URL` 을 씁니다.',
     "cat > /root/fast.sh <<'EOF'\n#!/bin/sh\n. /root/openrc\neval \"$(openstack token issue -f shell -c id -c project_id --prefix tk_)\"\n"
     "export OS_CLOUD= OS_AUTH_TYPE=v3token OS_TOKEN=$tk_id OS_PROJECT_ID=$tk_project_id\n"
     "unset OS_USERNAME OS_PASSWORD OS_PROJECT_NAME OS_USER_DOMAIN_NAME OS_PROJECT_DOMAIN_NAME\n"
     "openstack server list -f value -c Name\nopenstack network list -f value -c Name\nEOF\n"
     "chmod +x /root/fast.sh\nsh /root/fast.sh\n\n"
     "# 토큰은 Keystone 이 주고, 다른 서비스(Nova·Neutron)는 받은 토큰을 Keystone 에 물어 확인만 한다\n"
     "# 토큰에는 만료 시각이 있다(token issue 의 expires). 오래 도는 스크립트는 만료 전에 다시 받는다",
     ospy(NET + 'import random\nfor x in random.sample(["api", "db", "web"], 2):\n    srv(x, n)\n'),
     [chk('토큰 한 번 받고 v3token 으로 두 목록을 찍는다',
          'x=$(grep -v "^ *#" /root/fast.sh) && [ $(echo "$x" | grep -c "token issue") -eq 1 ] && echo "$x" | grep -q "OS_AUTH_TYPE=v3token" && echo "$x" | grep -q "OS_TOKEN=" && '
          'o=$(env -u OS_CLOUD sh /root/fast.sh 2>/dev/null) && [ "$(echo "$o" | sort)" = "$(' + sdk('print(chr(10).join(sorted([s.name for s in c.compute.servers()] + [x.name for x in c.network.networks()])))\n') + ')" ]')])

# 2 주소 점검
b.nt('카탈로그의 서비스 주소가 살아 있는지 점검하기',
     '장애가 나면 어느 서비스 주소가 응답하지 않는지부터 봐야 합니다. 스크립트 `/root/health.sh` 를 쓰세요. 카탈로그의 서비스마다 **public** 주소에 토큰 없이 `curl` 로 요청해, HTTP 상태 코드가 200~399 이면 `서비스종류 OK`, 아니거나 응답이 없으면 `서비스종류 FAIL` 을 한 줄씩, 서비스 종류 이름순으로 찍습니다. 요청 하나는 3초 안에 끝내세요.',
     '`openstack catalog list -f json | jq -r \'.[] | .Type as $t | .Endpoints[] | select(.interface == "public") | "\\($t) \\(.url)"\'` 로 종류와 주소를 얻습니다. `curl -s -o /dev/null -w "%{http_code}" --max-time 3 주소` 가 상태 코드입니다(닿지 않으면 000).',
     "cat > /root/health.sh <<'EOF'\n#!/bin/sh\n"
     "openstack catalog list -f json | jq -r '.[] | .Type as $t | .Endpoints[] | select(.interface == \"public\") | \"\\($t) \\(.url)\"' | sort |\n"
     "while read t u; do\n  code=$(curl -s -o /dev/null -w '%{http_code}' --max-time 3 \"$u\")\n"
     "  if [ \"$code\" -ge 200 ] && [ \"$code\" -lt 400 ]; then echo \"$t OK\"; else echo \"$t FAIL\"; fi\ndone\nEOF\n"
     "chmod +x /root/health.sh\nsh /root/health.sh\n\n"
     "# 각 서비스 주소의 뿌리는 토큰 없이 버전 문서를 준다(Glance 는 여러 버전이라 300). 그래서 상태 점검에 쓴다\n"
     "# 이 클라우드의 placement 는 public 주소가 내부 이름이라 학습자 망에서 닿지 않는다. 카탈로그의 주소가 '어디서 닿는지' 도 점검 대상이다",
     ospy(''),
     [chk('서비스마다 OK·FAIL 이 실제 응답과 같다',
          'w=$(openstack catalog list -f json | jq -r \'.[] | .Type as $t | .Endpoints[] | select(.interface == "public") | "\\($t) \\(.url)"\' | sort | '
          'while read t u; do code=$(curl -s -o /dev/null -w "%{http_code}" --max-time 3 "$u"); if [ "$code" -ge 200 ] && [ "$code" -lt 400 ]; then echo "$t OK"; else echo "$t FAIL"; fi; done) && '
          '[ -n "$w" ] && [ "$(sh /root/health.sh 2>/dev/null)" = "$w" ]')])

# 3 오류 출처
b.nt('오류 문장에서 거절한 서비스 가리기',
     '야간 배치가 남긴 오류 세 줄이 `/root/errors.log` 에 `E1:`, `E2:`, `E3:` 로 있습니다. 줄마다 어느 서비스가 요청을 거절했는지 카탈로그의 서비스 종류로 가려 `/tmp/blame.txt` 에 `E1 서비스종류` 꼴로 세 줄 적으세요. 문장 내용을 짐작하지 말고 오류에 찍힌 주소로 확인하세요.',
     '오류마다 `Client Error for url: http://주소:포트/…` 가 있습니다. `openstack catalog list` 의 public 주소와 포트를 맞춰 봅니다.',
     "cat /root/errors.log\nopenstack catalog list -f json | jq -r '.[] | .Type as $t | .Endpoints[] | select(.interface == \"public\") | \"\\(.url) \\($t)\"'\n"
     "m=$(openstack catalog list -f json | jq -r '.[] | .Type as $t | .Endpoints[] | select(.interface == \"public\") | (.url | capture(\":(?<p>[0-9]+)\").p) + \" \" + $t')\n"
     "while IFS=: read e rest; do\n  p=$(echo \"$rest\" | grep -oE 'url: http://[^/]+' | sed 's/.*://')\n"
     "  echo \"$e $(echo \"$m\" | awk -v p=$p '$1 == p {print $2}')\"\ndone < /root/errors.log > /tmp/blame.txt\ncat /tmp/blame.txt\n\n"
     "# 409·403 같은 코드는 어느 서비스든 쓴다. 누가 거절했는지는 요청 주소(포트)가 알려 준다\n"
     "# 담당 서비스를 알아야 맞는 로그(nova-api·glance-api·neutron-server)를 찾고 맞는 쿼터·정책을 본다",
     "openstack keypair create dup-key >/dev/null 2>&1; "
     "a=$(openstack keypair create dup-key 2>&1 | grep Exception | head -1); "
     "b=$(openstack image set --tag x cirros 2>&1 | grep Exception | head -1); "
     "for i in 1 2 3; do openstack network create spare-$i >/dev/null 2>&1; done; "
     "c=$(openstack network create spare-4 2>&1 | grep Exception | head -1); "
     "[ -n \"$a\" ] && [ -n \"$b\" ] && [ -n \"$c\" ] && "
     + pyc('import random, sys\n'
           'L = [(sys.argv[1], "compute"), (sys.argv[2], "image"), (sys.argv[3], "network")]\nrandom.shuffle(L)\n'
           'open("/root/errors.log", "w").write("".join("E%d: %s" % (i + 1, l) + chr(10) for i, (l, s) in enumerate(L)))\n'
           'open("/var/tmp/.lab_blame", "w").write("".join("E%d %s" % (i + 1, s) + chr(10) for i, (l, s) in enumerate(L)))\n') + ' "$a" "$b" "$c"',
     [chk('세 오류의 서비스가 맞다',
          '[ -s /var/tmp/.lab_blame ] && [ "$(grep -v "^ *$" /tmp/blame.txt | tr -s " " | sort)" = "$(sort /var/tmp/.lab_blame)" ]')])

# 4 NIC 하나에만 SG
b.nt('NIC 하나에만 보안 그룹 붙이기',
     '서버 `db` 는 NIC 가 둘입니다(`app-net`, `mgmt-net`). 관리용 보안 그룹 `mgmt-sg` 를 **`mgmt-net` 쪽 NIC 에만** 더하세요. `app-net` 쪽 NIC 의 보안 그룹은 그대로여야 합니다.',
     '`openstack server add security group db mgmt-sg` 는 Nova 를 거쳐 서버의 **모든** 포트에 붙입니다. 포트 하나에만 붙이려면 Neutron 에서 그 포트를 직접 고칩니다: `openstack port list --server db --network mgmt-net -f value -c ID` 로 포트를 찾고 `openstack port set --security-group mgmt-sg 포트`.',
     "p=$(openstack port list --server db --network mgmt-net -f value -c ID)\n"
     "openstack port set --security-group mgmt-sg $p\n"
     "openstack port list --server db --long -c ID -c 'Fixed IP Addresses' -c 'Security Groups'\n\n"
     "# 보안 그룹은 Neutron 포트에 붙는다. Nova 의 server add security group 은 편의 명령이라 모든 포트에 한꺼번에 붙인다\n"
     "# port set --security-group 은 더하기, --no-security-group 은 모두 빼기다",
     ospy(NET + 'm = net("mgmt-net", "10.30.0.0/24")\n'
          'c.network.create_security_group(name="mgmt-sg")\n'
          's = c.compute.create_server(name="db", flavor_id="m1.tiny", image_id=img, networks=[{"uuid": n.id}, {"uuid": m.id}])\n'
          'c.compute.wait_for_server(s, interval=0.5)\n'),
     [chk('mgmt-net 포트에만 mgmt-sg 가 더해졌고 기존 그룹은 남아 있다',
          sdk('s = c.compute.find_server("db")\n'
              'g = c.network.find_security_group("mgmt-sg").id\n'
              'd = c.network.find_security_group("default").id\n'
              'ps = {c.network.get_network(p.network_id).name: p for p in c.network.ports(device_id=s.id)}\n'
              'ok = sorted(ps) == ["app-net", "mgmt-net"] and g in ps["mgmt-net"].security_group_ids and d in ps["mgmt-net"].security_group_ids and ps["app-net"].security_group_ids == [d]\n'
              'print("ok" if ok else "no")\n') + ' 2>/dev/null | grep -qx ok')])

# 5 태그 옮기기
b.nt('서버 태그를 포트 태그로 옮기기',
     '방화벽 자동화 도구는 Neutron 포트의 태그만 읽는데, 팀은 Nova 서버에만 태그 `pci` 를 붙여 왔습니다. 태그 `pci` 가 붙은 서버의 포트마다 같은 태그 `pci` 를 붙이세요. `pci` 가 없는 서버의 포트에는 붙이지 않습니다.',
     '`openstack server list --tags pci -f value -c ID` 로 서버를 고르고, `openstack port list --server 서버 -f value -c ID` 로 포트를 찾아 `openstack port set --tag pci 포트`. 서버 태그와 포트 태그는 서로 다른 서비스에 따로 저장됩니다.',
     "for s in $(openstack server list --tags pci -f value -c ID); do\n"
     "  for p in $(openstack port list --server $s -f value -c ID); do openstack port set --tag pci $p; done\ndone\n"
     "openstack port list --tags pci --long -c ID -c 'Fixed IP Addresses'\n\n"
     "# Nova 태그는 Nova DB 에, Neutron 태그는 Neutron DB 에 있다. 한쪽에 붙인다고 다른 쪽이 따라오지 않는다\n"
     "# 도구가 어느 서비스의 자원을 읽는지 확인하고 그쪽에 표시를 남긴다",
     ospy(NET + 'import random\n'
          'nm = random.sample(["api", "batch", "card", "db", "pay", "web"], 4)\n'
          'ss = [c.compute.wait_for_server(s, interval=0.5) for s in [srv(x, n) for x in nm]]\n'
          'k = random.randint(1, 3)\n'
          'for s in random.sample(ss, k):\n    c.compute.add_tag_to_server(s, "pci")\n'),
     [chk('pci 서버의 포트에만 pci 태그가 있다',
          sdk('r = []\n'
              'for s in c.compute.servers():\n'
              '    t = "pci" in (c.compute.get_server(s.id).tags or [])\n'
              '    for p in c.network.ports(device_id=s.id):\n        r.append(("pci" in (p.tags or [])) == t)\n'
              'print("ok" if len(r) == 4 and all(r) else "no")\n') + ' 2>/dev/null | grep -qx ok')])

# 6 토큰 속 역할
b.nt('토큰 응답에서 내 역할 읽기',
     '권한 문제로 403 이 나면 "지금 토큰에 어떤 역할이 들어 있나" 부터 봅니다. `openstack role assignment list` 는 이 프로젝트에서 막혀 있습니다. 대신 Keystone 에 직접 `curl` 로 토큰을 요청하고, 응답 본문의 역할 이름을 `/tmp/roles.txt` 에 한 줄에 하나씩 이름순으로 적으세요.',
     '`. /root/openrc` 로 자격을 불러온 뒤 `curl -s -X POST $OS_AUTH_URL/auth/tokens -H "Content-Type: application/json" -d 본문` 을 보냅니다. 본문은 password 인증(`identity.methods: ["password"]`, user 의 name·domain·password, scope 의 project name·domain)입니다. 응답의 `.token.roles[].name` 이 역할입니다.',
     ". /root/openrc\n"
     "body=$(jq -n --arg u \"$OS_USERNAME\" --arg p \"$OS_PASSWORD\" --arg pr \"$OS_PROJECT_NAME\" --arg d \"$OS_USER_DOMAIN_NAME\" --arg pd \"$OS_PROJECT_DOMAIN_NAME\" \\\n"
     "  '{auth: {identity: {methods: [\"password\"], password: {user: {name: $u, domain: {name: $d}, password: $p}}}, scope: {project: {name: $pr, domain: {name: $pd}}}}}')\n"
     "curl -s -X POST \"$OS_AUTH_URL/auth/tokens\" -H 'Content-Type: application/json' -d \"$body\" | jq -r '.token.roles[].name' | sort > /tmp/roles.txt\n"
     "cat /tmp/roles.txt\n\n"
     "# 토큰 응답에는 역할·만료 시각·카탈로그가 다 들어 있다. 각 서비스는 이 역할로 정책(policy)을 판단한다\n"
     "# reader 는 읽기만, member 는 자기 프로젝트 자원을 바꿀 수 있다. admin 이 없으니 role assignment list 가 403 이다",
     ospy(''),
     [chk('토큰의 역할 이름을 모두 적었다',
          '[ "$(grep -v "^ *$" /tmp/roles.txt | sort)" = "$(' + sdk('print(chr(10).join(sorted(c.session.auth.get_access(c.session).role_names)))\n') + ')" ]')])

# 뼈대에서 핵심 줄만 채우기 (skel_sol.py)
from skel_sol import skel
skel(b, {
    1: dict(file='/root/fast.sh', runs=['sh /root/fast.sh'], desc=[('를 쓰세요. 처음에', '를 완성하세요. 처음에')], code=r'''
#!/bin/sh
# 토큰을 한 번만 받아 여러 명령에 쓴다
. /root/openrc

#[ 토큰과 프로젝트 ID 를 한 번에 받아 tk_id, tk_project_id 변수로 만든다
#> openstack token issue -f shell -c id -c project_id --prefix tk_ 는 tk_id="…" 꼴로 찍는다. eval "$(명령)" 이 그것을 변수로 만든다
eval "$(openstack token issue -f shell -c id -c project_id --prefix tk_)"
#]

# 비밀번호 인증에 쓰던 값을 비운다. 남아 있으면 토큰 대신 비밀번호로 다시 인증한다
export OS_CLOUD=
unset OS_USERNAME OS_PASSWORD OS_PROJECT_NAME OS_USER_DOMAIN_NAME OS_PROJECT_DOMAIN_NAME

#[ 토큰 인증에 쓸 환경 변수 셋을 export 한다: OS_AUTH_TYPE, OS_TOKEN, OS_PROJECT_ID
#> 인증 방식은 v3token 이고, 나머지 둘은 위에서 받은 변수다. OS_AUTH_URL 은 openrc 가 이미 넣어 두었다
export OS_AUTH_TYPE=v3token
export OS_TOKEN=$tk_id
export OS_PROJECT_ID=$tk_project_id
#]

openstack server list -f value -c Name
openstack network list -f value -c Name
'''),
    2: dict(file='/root/health.sh', runs=['sh /root/health.sh'], desc=[('를 쓰세요. 카탈로그의', '를 완성하세요. 카탈로그의')], code=r'''
#!/bin/sh
# 카탈로그의 public 주소마다 응답하는지 본다
openstack catalog list -f json | jq -r '.[] | .Type as $t | .Endpoints[] | select(.interface == "public") | "\($t) \(.url)"' | sort |
while read t u; do
  # t 는 서비스 종류, u 는 주소다
  #[ 주소 $u 를 3초 안에 불러 HTTP 상태 코드만 code 에 담는다
  #> curl -s -o /dev/null -w '%{http_code}' 가 코드만 찍는다. 시간 제한은 --max-time 이다. 닿지 않으면 000 이 나온다
  #| code=0
  code=$(curl -s -o /dev/null -w '%{http_code}' --max-time 3 "$u")
  #]
  #[ code 가 200 이상 400 미만이면 "$t OK", 아니면 "$t FAIL" 을 찍는다
  #> 셸에서 수 비교는 [ "$code" -ge 200 ] 과 [ "$code" -lt 400 ] 이다. 둘을 && 로 잇는다
  if [ "$code" -ge 200 ] && [ "$code" -lt 400 ]; then
    echo "$t OK"
  else
    echo "$t FAIL"
  fi
  #]
done
'''),
})

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    3: EX + '''cat /root/errors.log
openstack catalog list

# 오류 주소의 포트와 같은 포트를 쓰는 서비스를 적는다
```edit /tmp/blame.txt
+E1 image
+E2 network
+E3 compute
```

# 409·403 같은 코드는 어느 서비스든 쓴다. 누가 거절했는지는 요청 주소(포트)가 알려 준다
# 담당 서비스를 알아야 맞는 로그(nova-api·glance-api·neutron-server)를 찾고 맞는 쿼터·정책을 본다''',
    5: EX + '''openstack server list --tags pci

# 나온 서버마다 포트를 찾는다. 포트가 둘인 서버도 있을 수 있다
openstack port list --server api
openstack port list --server card

# 찾은 포트마다 태그를 붙인다
openstack port set --tag pci 1c835e15-277f-460a-8b06-446ed47da4c0
openstack port set --tag pci 578e6a4a-5c1d-4d67-a84a-8aab662f54e4
openstack port list --tags pci

# Nova 태그는 Nova DB 에, Neutron 태그는 Neutron DB 에 있다. 한쪽에 붙인다고 다른 쪽이 따라오지 않는다
# 도구가 어느 서비스의 자원을 읽는지 확인하고 그쪽에 표시를 남긴다''',
    6: '''cat /root/openrc

# 본문에 자격을 채워 보내는 스크립트를 쓴다. 비밀번호는 openrc 의 변수로 넣는다
```edit /root/token.sh
+. /root/openrc
+curl -s -X POST "$OS_AUTH_URL/auth/tokens" -H 'Content-Type: application/json' -d @- <<END
+{"auth": {
+  "identity": {"methods": ["password"],
+    "password": {"user": {"name": "$OS_USERNAME", "password": "$OS_PASSWORD", "domain": {"name": "Default"}}}},
+  "scope": {"project": {"name": "$OS_PROJECT_NAME", "domain": {"name": "Default"}}}
+}}
+END
```

sh /root/token.sh | jq '.token.roles'
sh /root/token.sh | jq -r '.token.roles[].name' | sort > /tmp/roles.txt; cat /tmp/roles.txt

# 토큰 응답에는 역할·만료 시각·카탈로그가 다 들어 있다. 각 서비스는 이 역할로 정책(policy)을 판단한다
# reader 는 읽기만, member 는 자기 프로젝트 자원을 바꿀 수 있다. admin 이 없으니 role assignment list 가 403 이다''',
})

if __name__ == '__main__':
    preview(b)
