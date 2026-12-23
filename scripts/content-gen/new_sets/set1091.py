import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from gen_pilot_sets import *
from os_lab import ospy, PY
# 세트 1091: OpenStack 단원 37(서버) 실습 3 — 키페어와 개인 키 권한, 요구서대로 서버 만들기(고정 IP·config drive·속성),
#   최근에 바뀐 서버 찾기(--changes-since), 실패한 서버 다시 만들기, 유출된 키 교체(rebuild --key-name), 속성 정리. 1069 뒤에 둔다. 실습 6개(퀴즈 없음).
# 근거: 2026-12-07 Jiho "컨텐츠 보강, 실습 보강 작업 시작하자". OpenStack 실습 비율 13.5% → 29% 목표.
# 2026-12-07 클라우드 제어부에서 확인: keypair create 의 개인 키는 표준 출력으로 나오고 셸 umask 때문에 파일이 666 이 될 수 있다(학습자 이미지).
#   server create --nic net-id=…,v4-fixed-ip=… / --config-drive true / --property 동작. server rebuild --key-name 으로 키 교체(서버 ID 유지).
#   server list --changes-since 시각 은 updated_at 기준. 학습자 서버를 public 망에 붙이면 ERROR 가 되고, ERROR 서버도 쿼터(RAM 등)를 차지한다.
#   학습자 venv 에 cryptography 가 있어(openstacksdk 의존성) 개인 키에서 공개 키를 꺼내 키페어와 맞춰 볼 수 있다. 학습자 이미지에 ssh-keygen 은 없다.
# 비교한 세트: 1060(서버 만들기·상태), 1066(잠금·태그·크기 변경 실패·rebuild·서버 그룹), 1069(일시정지·rescue·NIC·SG·소유자 속성).

def sdk(code):
    src = 'import openstack\nc = openstack.connect()\n' + code
    assert "'" not in src
    return f"{PY} -c '{src}'"

b = SetBuilder(1091, 'OpenStack 서버 손연습 3: 키페어와 개인 키 권한, 요구서대로 서버 만들기, 최근에 바뀐 서버 찾기, 실패한 서버 다시 만들기, 유출된 키 교체, 속성 정리',
               '서버를 다루는 일을 하나 더 손으로 합니다. 키페어를 만들어 개인 키를 안전하게 두고, 고정 IP·config drive·속성까지 요구서대로 서버를 만들고, 특정 시각 뒤에 바뀐 서버를 찾고, ERROR 서버를 같은 사양으로 다시 만들고, 유출된 키를 서버를 지우지 않고 바꾸고, 서버 속성을 규칙대로 정리합니다.',
               'openstack', 'OpenStack', 37, 0, '🖥️',
               [{"title": "openstack server 명령", "url": "https://docs.openstack.org/python-openstackclient/latest/cli/command-objects/server.html"},
                {"title": "openstack keypair 명령", "url": "https://docs.openstack.org/python-openstackclient/latest/cli/command-objects/keypair.html"},
                {"title": "Nova config drive", "url": "https://docs.openstack.org/nova/latest/user/metadata.html#config-drives"}], 1091)
b.use_case = '키페어·고정 IP·config drive 로 서버를 요구대로 만들고, 실패한 서버와 유출된 키를 서버 ID 를 지키며 처리할 수 있어요.'

NET = 'n = net("app-net", "10.20.0.0/24")\n'

# 1 키페어
b.nt('키페어를 만들고 개인 키를 안전하게 두기',
     '작업용 서버 `bastion` 을 키로 접속하게 만들려 합니다.\n\n'
     '- 키페어 `ops-key` 를 만들고 개인 키를 `/root/.ssh/ops-key.pem` 에 저장합니다. ssh 는 남이 읽을 수 있는 개인 키를 거부하니 권한은 `600` 이어야 합니다.\n'
     '- 서버 `bastion`(`m1.tiny`, `cirros`, `app-net`)을 이 키페어로 만듭니다.',
     '`openstack keypair create ops-key > 파일` 은 개인 키를 한 번만 보여 줍니다. 잃어버리면 다시 받을 수 없어요. 저장한 뒤 `chmod 600`. 서버는 `openstack server create --key-name ops-key …`.',
     "mkdir -p -m 700 /root/.ssh\n"
     "openstack keypair create ops-key > /root/.ssh/ops-key.pem\nchmod 600 /root/.ssh/ops-key.pem\nls -l /root/.ssh/ops-key.pem\n"
     "openstack server create --flavor m1.tiny --image cirros --network app-net --key-name ops-key --wait bastion\n"
     "openstack server show bastion -c key_name\n\n"
     "# OpenStack 은 공개 키만 보관하고 개인 키는 만들 때 한 번만 준다\n"
     "# 개인 키가 다른 사용자에게 읽히면(644·666) ssh 가 'UNPROTECTED PRIVATE KEY FILE' 로 거부한다",
     ospy(NET),
     [chk('개인 키 권한이 600 이다', '[ "$(stat -c %a /root/.ssh/ops-key.pem)" = 600 ]'),
      chk('개인 키가 ops-key 의 짝이고 bastion 이 그 키로 만들어졌다',
          sdk('from cryptography.hazmat.primitives import serialization as S\n'
              'k = S.load_ssh_private_key(open("/root/.ssh/ops-key.pem", "rb").read(), None)\n'
              'pub = k.public_key().public_bytes(S.Encoding.OpenSSH, S.PublicFormat.OpenSSH).decode().split()[:2]\n'
              'kp = c.compute.find_keypair("ops-key")\n'
              's = c.compute.find_server("bastion")\n'
              's = s and c.compute.get_server(s.id)\n'
              'print("ok" if kp and s and kp.public_key.split()[:2] == pub and s.key_name == "ops-key" and s.status == "ACTIVE" else "no")\n') + ' 2>/dev/null | grep -qx ok')])

# 2 요구서대로 만들기
b.nt('요구서대로 서버 만들기',
     'DB 팀이 서버 요구서를 `/root/spec.txt` 에 보냈습니다. 서버 이름은 `db` 이고, 요구서의 플레이버·고정 IP(`app-net` 안)·속성(property)을 그대로 지키고, 메타데이터 서버가 없는 환경이라 **config drive** 로 설정을 받게 만드세요. 이미지는 `cirros` 입니다.',
     '`openstack server create --flavor … --image cirros --nic net-id=app-net,v4-fixed-ip=주소 --config-drive true --property 키=값 --wait db`. 만든 뒤 `openstack server show db -c addresses -c config_drive -c properties` 로 확인합니다.',
     "cat /root/spec.txt\n. /root/spec.txt\n"
     "openstack server create --flavor $flavor --image cirros --nic net-id=app-net,v4-fixed-ip=$ip \\\n"
     "  --config-drive true --property role=$role --wait db\n"
     "openstack server show db -c addresses -c config_drive -c properties -c flavor\n\n"
     "# config drive 는 메타데이터(키, user-data, 속성)를 작은 디스크로 붙여 준다. 메타데이터 서비스(169.254.169.254)가 없는 망에서 쓴다\n"
     "# 고정 IP 는 서버를 만들 때 --nic 의 v4-fixed-ip 로 주거나, 포트를 먼저 만들어 --port 로 붙인다",
     ospy(NET + 'import random\n'
          'x = "flavor=%s\\nip=10.20.0.%d\\nrole=%s\\n" % (random.choice(["m1.tiny", "m1.small"]), random.randint(50, 200), random.choice(["db-primary", "db-replica", "db-report"]))\n'
          'open("/root/spec.txt", "w").write(x)\nopen("/var/tmp/.lab_spec", "w").write(x)\n'),
     [chk('db 가 요구서의 플레이버·고정 IP·속성·config drive 로 떠 있다',
          sdk('w = dict(l.split("=", 1) for l in open("/var/tmp/.lab_spec").read().split())\n'
              's = c.compute.find_server("db")\n'
              's = s and c.compute.get_server(s.id)\n'
              'ips = [a["addr"] for a in (s.addresses or {}).get("app-net", [])] if s else []\n'
              'ok = s and s.status == "ACTIVE" and s.flavor.name == w["flavor"] and ips == [w["ip"]] and str(s.has_config_drive) == "True" and s.metadata.get("role") == w["role"]\n'
              'print("ok" if ok else "no")\n') + ' 2>/dev/null | grep -qx ok')])

# 3 changes-since
b.nt('특정 시각 뒤에 바뀐 서버 찾기',
     '`/root/since.txt` 에 적힌 시각(UTC) 뒤로 누군가 서버 몇 대의 설정을 바꿨습니다. 그 시각 뒤에 바뀐 서버의 이름만 `/tmp/changed.txt` 에 한 줄에 하나씩, 이름순으로 적으세요.',
     '`openstack server list --changes-since 시각` 은 그 시각 뒤에 갱신된(updated_at) 서버만 보여 줍니다. `-f value -c Name | sort` 로 이름만 뽑습니다.',
     "cat /root/since.txt\n"
     "openstack server list --changes-since $(cat /root/since.txt) -f value -c Name | sort > /tmp/changed.txt\ncat /tmp/changed.txt\n\n"
     "# 서버가 수십 대일 때 '방금 누가 뭘 건드렸나' 를 빨리 좁힌다. 무엇을 했는지는 server event list 로 이어서 본다\n"
     "# 지운 서버까지 보려면 관리자 권한의 --deleted 가 필요하다",
     ospy(NET + 'import random, time, datetime\n'
          'nm = random.sample(["api", "batch", "cache", "db", "mq", "web"], 4)\n'
          'ss = [srv(x, n) for x in nm]\nss = [c.compute.wait_for_server(s, interval=0.5) for s in ss]\n'
          'time.sleep(1.5)\n'
          'u = max(c.compute.get_server(s.id).updated_at for s in ss)\n'
          't = datetime.datetime.strptime(u, "%Y-%m-%dT%H:%M:%SZ") + datetime.timedelta(seconds=1)\n'
          'open("/root/since.txt", "w").write(t.strftime("%Y-%m-%dT%H:%M:%SZ") + chr(10))\n'
          'time.sleep(2.5)\n'
          'ch = random.sample(ss, 2)\n'
          'for s in ch:\n    c.compute.set_server_metadata(s, changed_by="ops")\n'
          'open("/var/tmp/.lab_changed", "w").write(chr(10).join(sorted(s.name for s in ch)))\n'),
     [chk('그 시각 뒤에 바뀐 서버만 적었다',
          '[ -s /var/tmp/.lab_changed ] && [ "$(grep -v "^ *$" /tmp/changed.txt | sort)" = "$(cat /var/tmp/.lab_changed)" ]')])

# 4 ERROR 서버 다시 만들기
b.nt('실패한 서버를 같은 사양으로 다시 만들기',
     '누가 서버 두 대를 잘못된 네트워크(`public`)에 붙여 만들어 `ERROR` 가 됐습니다. `ERROR` 인 서버마다 **같은 이름·같은 플레이버**로 `app-net` 에 다시 만들어 `ACTIVE` 로 띄우고, `ERROR` 서버는 없애세요. 멀쩡한 서버 `app` 은 건드리지 않습니다.',
     '`openstack server list --status ERROR -c Name -c Flavor` 로 사양을 먼저 적어 둡니다. ERROR 서버도 쿼터(RAM)를 차지하니 먼저 지우고 다시 만듭니다. `openstack server delete --wait 이름`.',
     "openstack server list --status ERROR -f value -c Name -c Flavor > /tmp/err.txt\ncat /tmp/err.txt\n"
     "while read name flavor; do\n  openstack server delete --wait $name\n"
     "  openstack server create --flavor $flavor --image cirros --network app-net --wait $name\ndone < /tmp/err.txt\n"
     "openstack server list -c Name -c Status -c Flavor -c Networks\n\n"
     "# 지우기 전에 사양(이름·플레이버)을 파일로 남겨 두어야 같은 서버를 다시 만들 수 있다\n"
     "# ERROR 서버도 인스턴스·코어·RAM 쿼터를 차지한다. 새로 만들기가 쿼터로 막히면 실패한 것부터 지운다",
     ospy(NET + 'import random\n'
          'a = c.compute.wait_for_server(srv("app", n), interval=0.5)\n'
          'pub = c.network.find_network("public")\n'
          'nm = random.sample(["api1", "api2", "web1", "web2"], 2)\n'
          'pf = [(x, random.choice(["m1.tiny", "m1.small"])) for x in nm]\n'
          'es = [srv(x, pub, flavor=f) for x, f in pf]\n'
          'for s in es:\n    c.compute.wait_for_server(s, status="ERROR", failures=[], interval=0.5, wait=60)\n'
          'open("/var/tmp/.lab_err", "w").write(a.id + chr(10) + chr(10).join("%s %s" % xf for xf in pf) + chr(10))\n'),
     [chk('ERROR 가 없고, 두 서버가 같은 플레이버로 app-net 에서 ACTIVE 이며 app 은 그대로다',
          sdk('L = open("/var/tmp/.lab_err").read().split(chr(10))\n'
              'aid = L[0]\nwant = dict(l.split() for l in L[1:] if l)\n'
              'ss = list(c.compute.servers())\nby = {s.name: s for s in ss}\n'
              'ok = len(ss) == 3 and all(s.status == "ACTIVE" for s in ss) and by.get("app") is not None and by["app"].id == aid\n'
              'ok = ok and all(nm in by and by[nm].flavor.name == f and "app-net" in (by[nm].addresses or {}) for nm, f in want.items())\n'
              'print("ok" if ok else "no")\n') + ' 2>/dev/null | grep -qx ok')])

# 5 키 교체
b.nt('유출된 키를 서버를 지우지 않고 바꾸기',
     '서버 `web` 을 만든 키페어 `old-key` 의 개인 키가 채팅방에 올라갔습니다. 서버를 지우지 않고(서버 ID 유지) 새 키로 바꾸세요.\n\n'
     '- 새 키페어 `new-key` 를 만들어 개인 키를 `/root/.ssh/new-key.pem`(권한 `600`)에 둡니다.\n- `web` 을 같은 이미지로 다시 빌드하면서 키를 `new-key` 로 바꿉니다.\n- `old-key` 키페어는 지웁니다.',
     'Nova 는 서버의 키를 바로 바꾸는 명령이 없고, `openstack server rebuild --image cirros --key-name new-key --wait web` 처럼 다시 빌드할 때 바꿀 수 있습니다(마이크로버전 2.54 이상). 다시 빌드하면 디스크는 이미지로 돌아가지만 ID·IP 는 그대로입니다.',
     "mkdir -p -m 700 /root/.ssh\n"
     "openstack keypair create new-key > /root/.ssh/new-key.pem\nchmod 600 /root/.ssh/new-key.pem\n"
     "openstack server rebuild --image cirros --key-name new-key --wait web\n"
     "openstack keypair delete old-key\n"
     "openstack server show web -c id -c key_name\nopenstack keypair list\n\n"
     "# 키페어를 지워도 이미 만든 서버 안의 authorized_keys 는 그대로다. 그래서 키를 지우는 것만으로는 막을 수 없고 서버에 새 키를 넣어야 한다\n"
     "# 데이터가 있는 서버라면 rebuild 대신 서버 안에서 authorized_keys 를 고치는 쪽이 안전하다(rebuild 는 디스크를 이미지로 되돌린다)",
     ospy(NET + 'c.compute.create_keypair(name="old-key")\n'
          's = c.compute.create_server(name="web", flavor_id="m1.tiny", image_id=img, networks=[{"uuid": n.id}], key_name="old-key")\n'
          's = c.compute.wait_for_server(s, interval=0.5)\n'
          'open("/var/tmp/.lab_keep", "w").write(s.id)\n'),
     [chk('web 이 같은 ID 로 new-key 를 쓰고, old-key 는 없고, 개인 키가 짝이 맞다',
          '[ "$(stat -c %a /root/.ssh/new-key.pem)" = 600 ] && ' +
          sdk('from cryptography.hazmat.primitives import serialization as S\n'
              'k = S.load_ssh_private_key(open("/root/.ssh/new-key.pem", "rb").read(), None)\n'
              'pub = k.public_key().public_bytes(S.Encoding.OpenSSH, S.PublicFormat.OpenSSH).decode().split()[:2]\n'
              'kp = {x.name: x for x in c.compute.keypairs()}\n'
              's = c.compute.get_server(open("/var/tmp/.lab_keep").read().strip())\n'
              'ok = "old-key" not in kp and "new-key" in kp and kp["new-key"].public_key.split()[:2] == pub and s.name == "web" and s.key_name == "new-key" and s.status == "ACTIVE"\n'
              'print("ok" if ok else "no")\n') + ' 2>/dev/null | grep -qx ok')])

# 6 속성 정리
b.nt('서버 속성을 규칙대로 정리하기',
     '비용 정산 규칙이 바뀌었습니다. 이 프로젝트의 모든 서버에 대해\n\n- 임시로 붙였던 속성 `temp` 는 모두 없앱니다.\n- 속성 `owner` 가 없는 서버에는 `owner=team-a` 를 붙입니다. 이미 `owner` 가 있는 서버는 원래 값을 그대로 둡니다.',
     '`openstack server list --long -c Name -c Properties` 로 지금 속성을 봅니다. `openstack server unset --property temp 서버`, `openstack server set --property owner=team-a 서버`. `Properties` 칸에 `owner` 가 없는 서버에만 붙이면 됩니다.',
     "for s in $(openstack server list -f value -c ID); do\n"
     "  p=$(openstack server show $s -f json -c properties)\n"
     "  printf '%s\\n' \"$p\" | jq -e '.properties | has(\"temp\")' >/dev/null && openstack server unset --property temp $s\n"
     "  printf '%s\\n' \"$p\" | jq -e '.properties | has(\"owner\")' >/dev/null || openstack server set --property owner=team-a $s\n"
     "done\nopenstack server list --long -c Name -c Properties\n\n"
     "# 속성(property, 메타데이터)은 서버에 붙는 키=값이라 정산·담당자·용도 표시에 쓴다. 태그와 달리 값이 있다\n"
     "# 있는 값을 덮어쓰지 않도록 '없을 때만' 붙이는 조건이 중요하다",
     ospy(NET + 'import random\n'
          'nm = random.sample(["api", "batch", "cache", "db", "mq", "web"], 4)\n'
          'ss = [c.compute.wait_for_server(s, interval=0.5) for s in [srv(x, n) for x in nm]]\n'
          'own = {}\n'
          'for i, s in enumerate(ss):\n'
          '    m = {"env": "dev"}\n'
          '    if i == 1 or random.random() < 0.6: m["temp"] = "1"\n'
          '    if i == 0 or (i > 1 and random.random() < 0.5):\n        m["owner"] = random.choice(["team-b", "team-c"])\n        own[s.id] = m["owner"]\n'
          '    c.compute.set_server_metadata(s, **m)\n'
          'open("/var/tmp/.lab_own", "w").write(chr(10).join("%s %s" % kv for kv in own.items()) + chr(10))\n'),
     [chk('temp 가 없고, owner 는 원래 값을 지키며 없던 곳에 team-a 가 붙었다',
          sdk('own = dict(l.split() for l in open("/var/tmp/.lab_own").read().split(chr(10)) if l)\n'
              'ss = [c.compute.get_server(s.id) for s in c.compute.servers()]\n'
              'ok = len(ss) == 4 and all("temp" not in s.metadata and s.metadata.get("owner") == own.get(s.id, "team-a") and s.metadata.get("env") == "dev" for s in ss)\n'
              'print("ok" if ok else "no")\n') + ' 2>/dev/null | grep -qx ok')])

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    2: EX + '''cat /root/spec.txt

# 요구서의 값을 그대로 넣는다
openstack server create --flavor m1.small --image cirros --nic net-id=app-net,v4-fixed-ip=10.20.0.57 --config-drive true --property role=db-report --wait db
openstack server show db -c addresses -c config_drive -c properties -c flavor

# config drive 는 메타데이터(키, user-data, 속성)를 작은 디스크로 붙여 준다. 메타데이터 서비스(169.254.169.254)가 없는 망에서 쓴다
# 고정 IP 는 서버를 만들 때 --nic 의 v4-fixed-ip 로 주거나, 포트를 먼저 만들어 --port 로 붙인다''',
    4: EX + '''openstack server list --status ERROR -c Name -c Flavor

# 이름과 플레이버를 본 뒤 지우고, 같은 값으로 app-net 에 다시 만든다
openstack server delete --wait api2 web1
openstack server create --flavor m1.tiny --image cirros --network app-net --wait api2
openstack server create --flavor m1.small --image cirros --network app-net --wait web1
openstack server list

# 지우기 전에 사양(이름·플레이버)을 보아 두어야 같은 서버를 다시 만들 수 있다
# ERROR 서버도 인스턴스·코어·RAM 쿼터를 차지한다. 새로 만들기가 쿼터로 막히면 실패한 것부터 지운다''',
    6: EX + '''openstack server list --long -c Name -c Properties

# temp 가 있는 서버에서는 지우고, owner 가 없는 서버에만 붙인다
openstack server unset --property temp cache
openstack server unset --property temp web
openstack server set --property owner=team-a cache
openstack server list --long -c Name -c Properties

# 속성(property, 메타데이터)은 서버에 붙는 키=값이라 정산·담당자·용도 표시에 쓴다. 태그와 달리 값이 있다
# 있는 값을 덮어쓰지 않도록 '없을 때만' 붙이는 조건이 중요하다''',
})

if __name__ == '__main__':
    preview(b)
