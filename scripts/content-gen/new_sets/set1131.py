import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from gen_pilot_sets import *
from os_lab import ospy, PY
# 세트 1131: OpenStack 단원 37(인스턴스) 실습 4 — 이름만 바뀐 서버의 호스트 이름, 유출된 공개 키를 쓰는 서버 찾기, 옛 네트워크에서 서버 떼어 내기,
#   resize 가 안 될 때 같은 IP·속성으로 다시 만들기. 1091 뒤에 둔다. 실습 4개(퀴즈 없음).
# 근거: 2026-12-15 Jiho "작업 계속 진행하자" / "병렬로 에이전트 돌려서 작업량을 늘려줘"(코디네이터 전달). 단원 37 은 실습 26.9%(OpenStack 단원 중 가장 낮음).
# 비교한 세트: 1060(키페어 만들기·서버 만들기·끄기), 1066(잠금·속성 보고 태그·resize 실패 기록 찾기·주소 유지 rebuild·서버 그룹),
#   1069(멈추기·rescue·두 번째 NIC 붙이기·보안 그룹 교체·담당자 속성), 1091(키페어 권한·요구서대로 만들기(v4-fixed-ip)·changes-since·ERROR 서버 다시 만들기·
#   rebuild --key-name 으로 키 교체·속성 정리), 585(No valid host·쿼터·SSH·DHCP), 1087(쓰는 중인 보안 그룹·라우터에 붙은 서브넷 지우기),
#   1088(min_ram·server list --image), 1067(set --name 으로 이름 겹침 풀기). 새 세트·마이그레이션·스냅숏에 hostname(--hostname), 키 지문(fingerprint),
#   server list --key-name, server remove network 실습은 없다.
#   겹치지 않게: 이름을 바꿔도 그대로인 호스트 이름 맞추기, 유출된 공개 키 파일의 지문으로 키페어와 그 키로 만든 서버 찾기,
#   서버가 붙어 있어 409 로 안 지워지는 네트워크를 서버를 지우지 않고 정리하기(NIC 가 그 망 하나뿐인 서버는 먼저 새 망에 붙임),
#   resize 대신 같은 IP·속성·태그로 큰 플레이버 서버를 다시 만들기(1091 의 v4-fixed-ip 는 요구서대로 새로 만들기, 여기서는 옛 서버의 값을 옮기는 일)를 다룬다.
# 2026-12-15 클라우드 제어부(os-kA, 학습자 자격)에서 확인: Nova 최대 마이크로버전 2.104. 서버 이름 "DB_Primary.01" → 호스트 이름 "db-primary-01".
#   server set --name 은 호스트 이름을 바꾸지 않고, server set --hostname 이 바꾼다(2.90 이상). server list --long 에는 호스트 이름·키 이름 칸이 없다.
#   keypair show 의 fingerprint 는 공개 키 본문(base64)을 디코드한 바이트의 MD5 를 콜론으로 나눈 것. 학습자 이미지에 ssh-keygen 이 없다(jq·curl·openssl 은 있다).
#   server list --key-name 은 2.66 이상이면 일반 사용자도 쓴다. 서버 포트가 남은 네트워크를 지우면 409 "There are one or more ports still in use",
#   server remove network 뒤에는 포트가 사라지고 네트워크가 지워진다. fake 드라이버라 resize 는 조용히 실패한다(lessons.md).
#   학습자 RAM 한도 2560(m1.tiny 512·m1.small 1024). 문제마다 새 프로젝트를 받는다. 정답 사본은 /var/tmp/.lab_* (위협 모델 안).

def sdk(code):
    src = 'import openstack\nc = openstack.connect()\n' + code
    assert "'" not in src
    return f"{PY} -c '{src}'"

b = SetBuilder(1131, 'OpenStack 서버 손연습 4: 이름만 바뀐 호스트 이름, 유출된 공개 키를 쓰는 서버, 옛 네트워크에서 떼어 내기, resize 대신 다시 만들기',
               '서버를 운영하며 만나는 일을 더 손으로 합니다. 서버 이름을 바꿔도 남는 옛 호스트 이름을 맞추고, 유출된 공개 키의 지문으로 그 키를 쓰는 서버를 찾고, '
               '서버가 붙어 있어 지워지지 않는 네트워크를 서버를 살린 채 정리하고, resize 가 안 되는 환경에서 같은 IP·속성으로 큰 서버를 다시 만듭니다.',
               'openstack', 'OpenStack', 37, 0, '🖥️',
               [{"title": "openstack server 명령", "url": "https://docs.openstack.org/python-openstackclient/latest/cli/command-objects/server.html"},
                {"title": "openstack keypair 명령", "url": "https://docs.openstack.org/python-openstackclient/latest/cli/command-objects/keypair.html"},
                {"title": "Nova API: 서버 호스트 이름(2.90)", "url": "https://docs.openstack.org/nova/latest/reference/api-microversion-history.html"}], 1131)
b.use_case = '서버 이름과 호스트 이름을 맞추고, 유출된 키를 쓰는 서버를 지문으로 찾고, 서버를 지우지 않고 네트워크를 정리하고, 같은 IP 로 서버를 바꿔 만들 수 있어요.'

NET = 'n = net("app-net", "10.20.0.0/24")\n'

# 1 호스트 이름
HOST = ('import random\n' + NET +
        'roles = random.sample(["web", "api", "db", "cache", "mq", "log"], 4)\n'
        'olds = [r + str(random.randint(1, 9)) for r in roles]\nnews = ["prd-" + r + "-0" + str(random.randint(1, 9)) for r in roles]\n'
        'keep = random.randrange(4)\nids = []\n'
        'ss = [srv(news[i] if i == keep else olds[i], n) for i in range(4)]\n'
        'for i, s in enumerate(ss):\n    s = c.compute.wait_for_server(s, interval=0.5)\n'
        '    if i != keep:\n        c.compute.update_server(s, name=news[i])\n    ids.append(s.id)\n'
        'open("/var/tmp/.lab_ids", "w").write("\\n".join(sorted(ids)) + "\\n")\n')

b.nt('이름만 바뀐 서버의 호스트 이름 맞추기',
     '명명 규칙이 바뀌어 동료가 서버 이름을 `prd-역할-번호` 로 바꿨습니다(`openstack server set --name`). 그런데 메타데이터 서비스가 서버에 알려 주는 '
     '**호스트 이름**은 여전히 옛 이름이라, 모니터링에 옛 이름이 뜹니다.\n\n'
     '이 프로젝트의 모든 서버에서 호스트 이름이 서버 이름과 같게 하세요. 서버를 지우거나 다시 만들지 않습니다(서버 ID 유지).',
     '호스트 이름은 `openstack server show 서버 -c name -c OS-EXT-SRV-ATTR:hostname` 으로 봅니다. 서버를 만들 때 이름에서 한 번 정해지고, 이름을 바꿔도 따라 바뀌지 않습니다. '
     '`openstack server set --hostname 새이름 서버` 로 바꿉니다.',
     "for s in $(openstack server list -f value -c Name); do\n"
     "  h=$(openstack server show $s -f value -c OS-EXT-SRV-ATTR:hostname)\n"
     "  echo \"$s -> $h\"\n"
     "  [ \"$h\" = \"$s\" ] || openstack server set --hostname $s $s\n"
     "done\n"
     "openstack server show $(openstack server list -f value -c Name | head -1) -c name -c OS-EXT-SRV-ATTR:hostname\n\n"
     "# 호스트 이름은 서버를 만들 때 이름에서 정해진다(DB_Primary.01 → db-primary-01 처럼 호스트 이름에 맞게 바뀐다). 이름을 바꿔도 따라오지 않는다\n"
     "# --hostname 은 마이크로버전 2.90 이상에서 쓴다. 바꾼 값은 메타데이터 서비스에 반영되고, 게스트 OS 안에 적용하는 일은 게스트의 도구(cloud-init 등)가 한다",
     ospy(HOST),
     [chk('모든 서버의 호스트 이름이 서버 이름과 같고 서버 ID 는 그대로다',
          sdk('ss = list(c.compute.servers())\n'
              'ok = all(s.hostname == s.name for s in ss) and sorted(s.id for s in ss) == open("/var/tmp/.lab_ids").read().split()\n'
              'print("ok" if ok else "no")\n') + ' 2>/dev/null | grep -qx ok')])

# 2 유출된 공개 키
LEAK = ('import random\n' + NET +
        'ks = random.sample(["ops-2023", "ops-2024", "deploy", "ci-runner", "kim-laptop", "lee-laptop"], 4)\n'
        'kp = {k: c.compute.create_keypair(name=k) for k in ks}\n'
        'bad = random.choice(ks)\nothers = [k for k in ks if k != bad]\n'
        'names = random.sample(["web1", "web2", "api1", "db1", "batch1", "mon1"], 4)\n'
        'use = [bad, bad, random.choice(others), random.choice(others)]\nrandom.shuffle(use)\n'
        'ss = [c.compute.create_server(name=x, flavor_id="m1.tiny", image_id=img, networks=[{"uuid": n.id}], key_name=k) for x, k in zip(names, use)]\n'
        'for s in ss:\n    c.compute.wait_for_server(s, interval=0.5)\n'
        'body = kp[bad].public_key.split()[:2]\n'
        'open("/root/leaked.pub", "w").write(" ".join(body) + " someone@old-laptop\\n")\n'
        'open("/var/tmp/.lab_aff", "w").write("\\n".join(sorted(x for x, k in zip(names, use) if k == bad)) + "\\n")\n'
        'open("/var/tmp/.lab_bad", "w").write(kp[bad].fingerprint + "\\n" + " ".join(sorted(others)) + "\\n")\n')

b.nt('유출된 공개 키를 쓰는 서버 찾기',
     '퇴사자의 노트북에서 나온 키가 유출됐다는 연락과 함께 그 공개 키 `/root/leaked.pub` 를 받았습니다. 끝의 설명(`someone@old-laptop`)은 키페어 이름과 상관없습니다.\n\n'
     '- 이 프로젝트의 키페어 중 이 공개 키와 같은 것을 찾아, **그 키페어로 만든 서버의 이름**을 `/tmp/affected.txt` 에 한 줄에 하나씩, 이름순으로 적으세요.\n'
     '- 새 서버가 이 키로 만들어지지 않게 그 키페어를 지우세요. 다른 키페어는 남깁니다.',
     '`openstack keypair list` 의 `Fingerprint` 는 공개 키 두 번째 칸(base64)을 디코드한 바이트의 MD5 를 두 글자씩 콜론으로 나눈 값입니다. '
     '`awk \'{print $2}\' /root/leaked.pub | base64 -d | md5sum` 으로 같은 값을 만들 수 있습니다(콜론만 없습니다). '
     '`openstack keypair show 이름 --public-key` 로 공개 키 본문을 직접 비교해도 됩니다. 그 키로 만든 서버는 `openstack server list --key-name 이름` 으로 거릅니다.',
     "fp=$(awk '{print $2}' /root/leaked.pub | base64 -d | md5sum | cut -c1-32 | sed 's/../&:/g; s/:$//')\n"
     "echo \"$fp\"\n"
     "k=$(openstack keypair list -f value -c Name -c Fingerprint | awk -v f=\"$fp\" '$2 == f {print $1}')\n"
     "echo \"leaked keypair: $k\"\n"
     "openstack server list --key-name \"$k\" -f value -c Name | sort > /tmp/affected.txt\n"
     "cat /tmp/affected.txt\n"
     "openstack keypair delete \"$k\"\n\n"
     "# 키페어를 지워도 이미 만든 서버 안의 authorized_keys 는 그대로다. 찾은 서버에는 rebuild --key-name 이나 서버 안에서 키를 바꾸는 일이 이어져야 한다\n"
     "# 키 파일 끝의 설명(user@host)은 아무나 바꿀 수 있어 근거가 안 된다. 키 본문이나 지문으로 맞춘다",
     ospy(LEAK),
     [chk('유출된 키로 만든 서버가 이름순으로 모두 적혀 있다',
          '[ "$(cat /tmp/affected.txt 2>/dev/null)" = "$(cat /var/tmp/.lab_aff)" ]'),
      chk('유출된 키페어만 지워지고 다른 키페어는 남았다',
          'l=$(openstack keypair list -f value -c Name -c Fingerprint) && ! echo "$l" | grep -q "$(head -1 /var/tmp/.lab_bad)" && '
          '[ "$(echo "$l" | awk \'{print $1}\' | sort | tr \'\\n\' \' \' | sed \'s/ $//\')" = "$(sed -n 2p /var/tmp/.lab_bad)" ]')])

# 3 옛 네트워크에서 떼어 내기
OLD = ('import random\n' + NET + 'o = net("legacy-net", "10.30.0.0/24")\n'
       'names = random.sample(["web1", "web2", "api1", "db1", "batch1", "mon1"], 4)\n'
       'nets = [[n, o], [n, o], [o], [n]]\nrandom.shuffle(nets)\n'
       'ss = [c.compute.create_server(name=x, flavor_id="m1.tiny", image_id=img, networks=[{"uuid": z.id} for z in ns]) for x, ns in zip(names, nets)]\n'
       'rows = []\n'
       'for s in ss:\n    s = c.compute.wait_for_server(s, interval=0.5)\n'
       '    a = [x["addr"] for x in s.addresses.get("app-net", [])]\n    rows.append(s.id + " " + (a[0] if a else "-"))\n'
       'open("/var/tmp/.lab_srv", "w").write("\\n".join(sorted(rows)) + "\\n")\n')

b.nt('서버가 붙어 있는 옛 네트워크 정리하기',
     '쓰지 않기로 한 네트워크 `legacy-net` 을 지우려는데, `openstack network delete legacy-net` 이 409 오류로 거절됩니다. 서버 몇 대가 아직 이 네트워크에 NIC 를 두고 있기 때문입니다.\n\n'
     '`legacy-net` 을 지우세요. 단,\n\n'
     '- 서버는 하나도 지우거나 다시 만들지 않습니다(서버 ID 유지).\n'
     '- 모든 서버는 `app-net` 주소를 가져야 합니다. 이미 `app-net` 주소가 있던 서버는 그 주소를 그대로 씁니다.',
     '오류 메시지에 아직 쓰이는 포트 ID 가 나옵니다. `openstack port list --network legacy-net -c ID -c device_owner -c device_id` 로 어느 서버의 포트인지 봅니다(`device_id` 가 서버 ID). '
     '서버에서 NIC 를 떼는 명령은 `openstack server remove network 서버 legacy-net` 입니다. `legacy-net` NIC 하나뿐인 서버는 떼면 네트워크가 없어지니 '
     '먼저 `openstack server add network 서버 app-net` 으로 붙입니다.',
     "for s in $(openstack server list -f value -c Name); do\n"
     "  a=$(openstack server show $s -f json -c addresses)\n"
     "  echo \"$a\" | jq -e '.addresses[\"legacy-net\"]' >/dev/null || continue\n"
     "  echo \"$a\" | jq -e '.addresses[\"app-net\"]' >/dev/null || openstack server add network $s app-net\n"
     "  openstack server remove network $s legacy-net\n"
     "done\n"
     "sleep 3\nopenstack port list --network legacy-net\nopenstack network delete legacy-net\nopenstack server list -c Name -c Networks\n\n"
     "# Neutron 은 서버 포트가 남은 네트워크를 지우지 않는다(DHCP 포트처럼 네트워크 자신의 포트는 함께 지워진다)\n"
     "# 서버를 지우지 않고 NIC 를 떼고 붙일 수 있다. 다만 서버 안에서는 기본 경로가 그 NIC 를 향했다면 연결이 끊기니, 실제 서버에서는 새 NIC 를 먼저 붙이고 확인한 뒤 뗀다",
     ospy(OLD),
     [chk('legacy-net 이 지워졌다', '! openstack network show legacy-net >/dev/null 2>&1'),
      chk('서버가 모두 그대로 있고 app-net 주소를 가지며, 원래 있던 app-net 주소는 그대로다',
          sdk('want = dict(x.split() for x in open("/var/tmp/.lab_srv").read().split("\\n") if x)\n'
              'got = {s.id: [a["addr"] for a in s.addresses.get("app-net", [])] for s in c.compute.servers()}\n'
              'ok = sorted(got) == sorted(want) and all(got[i] and (want[i] == "-" or want[i] in got[i]) for i in want)\n'
              'print("ok" if ok else "no")\n') + ' 2>/dev/null | grep -qx ok')])

# 4 resize 대신 다시 만들기
RE = ('import random\n' + NET +
      'ip = "10.20.0." + str(random.randint(20, 200))\n'
      'team = random.choice(["billing", "search", "payments", "growth"])\ncost = "cc-" + str(random.randint(1000, 9999))\n'
      'tag = random.choice(["tier-1", "tier-2"])\n'
      's = c.compute.create_server(name="app1", flavor_id="m1.tiny", image_id=img, networks=[{"uuid": n.id, "fixed_ip": ip}], metadata={"team": team, "cost_center": cost})\n'
      's = c.compute.wait_for_server(s, interval=0.5)\nc.compute.add_tag_to_server(s, tag)\n'
      'w = c.compute.wait_for_server(srv("web1", n), interval=0.5)\n'
      'open("/var/tmp/.lab_app", "w").write(" ".join([s.id, ip, team, cost, tag, w.id]) + "\\n")\n')

b.nt('resize 가 안 될 때 같은 IP 로 큰 서버 다시 만들기',
     '서버 `app1`(`m1.tiny`)이 메모리가 모자라 `m1.small` 로 키워야 합니다. 그런데 이 클라우드는 `openstack server resize` 가 오류 없이 실패합니다(크기가 그대로입니다).\n\n'
     '`app1` 을 **새로 만들어** 바꾸세요. 다른 서버 설정에 주소가 적혀 있어 **IP 는 그대로**여야 하고, 비용 정산에 쓰는 **속성(property)과 태그**도 옮겨야 합니다.\n\n'
     '- 새 서버 이름도 `app1`, 플레이버 `m1.small`, 이미지 `cirros`, 네트워크 `app-net`, 상태 `ACTIVE`\n'
     '- 옛 `app1` 은 남기지 않습니다. 다른 서버(`web1`)는 건드리지 않습니다.',
     '지우기 전에 옛 서버의 값을 적어 두세요: `openstack server show app1 -f json -c addresses -c properties -c tags`. '
     '옛 서버를 지우면 주소가 풀리니, 그다음 `openstack server create … --nic net-id=app-net,v4-fixed-ip=주소 --property 키=값 --tag 태그 --wait app1` 으로 만듭니다.',
     "openstack server show app1 -f json -c addresses -c properties -c tags > /tmp/app1.json\ncat /tmp/app1.json\n"
     "ip=$(jq -r '.addresses[\"app-net\"][0]' /tmp/app1.json)\n"
     "props=$(jq -r '.properties | to_entries[] | \"--property \\(.key)=\\(.value)\"' /tmp/app1.json)\n"
     "tags=$(jq -r '.tags[] | \"--tag \\(.)\"' /tmp/app1.json)\n"
     "openstack server delete --wait app1\n"
     "openstack server create --flavor m1.small --image cirros --nic net-id=app-net,v4-fixed-ip=$ip $props $tags --wait app1\n"
     "openstack server show app1 -c flavor -c addresses -c properties -c tags\n\n"
     "# 같은 주소를 쓰려면 옛 서버를 먼저 지워 주소를 풀어야 한다. 그 사이 서비스가 끊기니 실제로는 점검 시간에 한다\n"
     "# 미리 포트를 따로 만들어 서버에 붙여 두었다면(--port) 서버를 지워도 포트와 주소가 남아 새 서버에 그대로 붙일 수 있다",
     ospy(RE),
     [chk('새 app1 이 m1.small·ACTIVE 이고 IP·속성·태그가 옛 서버와 같다',
          sdk('old, ip, team, cost, tag, web = open("/var/tmp/.lab_app").read().split()\n'
              'ss = [s for s in c.compute.servers() if s.name == "app1"]\n'
              's = ss[0] if len(ss) == 1 else None\n'
              'ok = s is not None and s.id != old and s.status == "ACTIVE" and s.flavor["original_name"] == "m1.small" '
              'and [a["addr"] for a in s.addresses.get("app-net", [])] == [ip] and s.metadata == {"team": team, "cost_center": cost} and s.tags == [tag]\n'
              'print("ok" if ok else "no")\n') + ' 2>/dev/null | grep -qx ok'),
      chk('옛 app1 은 없고 web1 은 그대로다',
          sdk('f = open("/var/tmp/.lab_app").read().split()\n'
              'ss = {s.id: s.name for s in c.compute.servers()}\n'
              'print("ok" if f[0] not in ss and ss.get(f[5]) == "web1" and sorted(ss.values()) == ["app1", "web1"] else "no")\n') + ' 2>/dev/null | grep -qx ok')])

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    1: EX + '''openstack server list

# 서버마다 이름과 호스트 이름을 견준다
for s in prd-api-04 prd-cache-04 prd-db-07 prd-web-03; do openstack server show $s -c name -c OS-EXT-SRV-ATTR:hostname; done

# 호스트 이름이 서버 이름과 다른 서버만 맞춘다
openstack server set --hostname prd-cache-04 prd-cache-04
openstack server set --hostname prd-db-07 prd-db-07
openstack server set --hostname prd-web-03 prd-web-03
for s in prd-api-04 prd-cache-04 prd-db-07 prd-web-03; do openstack server show $s -c name -c OS-EXT-SRV-ATTR:hostname; done

# 호스트 이름은 서버를 만들 때 이름에서 정해진다(DB_Primary.01 → db-primary-01 처럼 호스트 이름에 맞게 바뀐다). 이름을 바꿔도 따라오지 않는다
# --hostname 은 마이크로버전 2.90 이상에서 쓴다. 바꾼 값은 메타데이터 서비스에 반영되고, 게스트 OS 안에 적용하는 일은 게스트의 도구(cloud-init 등)가 한다''',
    2: EX + '''# 공개 키의 지문을 구해 목록의 Fingerprint 와 견준다. 콜론만 빼면 같은 값이다
awk '{print $2}' /root/leaked.pub | base64 -d | md5sum
openstack keypair list

# c23d9710800308e40102908641e737fe 와 같은 것은 lee-laptop 이다. 그 키로 만든 서버를 찾는다
openstack server list --key-name lee-laptop
openstack keypair delete lee-laptop

# 위에 나온 서버 이름을 적는다
```edit /tmp/affected.txt
+batch1
+web1
```

# 키페어를 지워도 이미 만든 서버 안의 authorized_keys 는 그대로다. 찾은 서버에는 rebuild --key-name 이나 서버 안에서 키를 바꾸는 일이 이어져야 한다
# 키 파일 끝의 설명(user@host)은 아무나 바꿀 수 있어 근거가 안 된다. 키 본문이나 지문으로 맞춘다''',
    3: EX + '''openstack server list

# legacy-net 만 있는 서버에는 app-net 을 먼저 붙인다
openstack server add network batch1 app-net

# legacy-net 이 있는 서버에서 모두 뗀다
openstack server remove network batch1 legacy-net
openstack server remove network db1 legacy-net
openstack server remove network web1 legacy-net
sleep 3
openstack network delete legacy-net
openstack server list

# Neutron 은 서버 포트가 남은 네트워크를 지우지 않는다(DHCP 포트처럼 네트워크 자신의 포트는 함께 지워진다)
# 서버를 지우지 않고 NIC 를 떼고 붙일 수 있다. 다만 서버 안에서는 기본 경로가 그 NIC 를 향했다면 연결이 끊기니, 실제 서버에서는 새 NIC 를 먼저 붙이고 확인한 뒤 뗀다''',
    4: EX + '''openstack server show app1 -c addresses -c properties -c tags

# 주소, 속성, 태그를 적어 둔 뒤 지우고 그대로 넣어 다시 만든다
openstack server delete --wait app1
openstack server create --flavor m1.small --image cirros --nic net-id=app-net,v4-fixed-ip=10.20.0.131 --property team=payments --property cost_center=cc-5814 --tag tier-1 --wait app1
openstack server show app1 -c flavor -c addresses -c properties -c tags

# 같은 주소를 쓰려면 옛 서버를 먼저 지워 주소를 풀어야 한다. 그 사이 서비스가 끊기니 실제로는 점검 시간에 한다
# 미리 포트를 따로 만들어 서버에 붙여 두었다면(--port) 서버를 지워도 포트와 주소가 남아 새 서버에 그대로 붙일 수 있다''',
})

if __name__ == '__main__':
    preview(b)
