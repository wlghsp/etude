import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from gen_pilot_sets import *
from os_lab import ospy, PY
# 세트 1136: OpenStack 단원 41(오브젝트와 자동화) 실습 4 — 자동화 스크립트 4: 백업 JSON 으로 지워진 보안 그룹 되살리기, 모든 보안 그룹에서
#   어디서나 열린 SSH·DB 규칙 찾아 지우기, 팀별 자원 사용량 보고서, 정리 스크립트에 --dry-run 넣기. 1121 뒤에 둔다. 실습 4개(퀴즈 없음).
# 근거: 2026-12-15 Jiho "작업 계속 진행하자" / "병렬로 에이전트 돌려서 작업량을 늘려줘"(코디네이터 전달). 단원 41 은 실습 약 27%(OpenStack 단원 중 가장 낮음).
# 샌드박스에 Swift·Heat 가 없어(spec_openstack_lab.md 범위 밖) 단원 41 의 실습은 CLI·SDK·REST 자동화로 다룬다(1067·1089·1121 과 같은 결정).
# 비교한 세트: 1067(-f json·CSV, 태그로 정리, 멱등 스크립트, --min/--max, 이름 겹침), 1089(SDK 보고서, -f shell, 상태 기다리기, 태그로 켜기,
#   목록 맞추기, 플레이버별 개수), 1121(인벤토리, next 링크, expires_at 정리, N+1 스크립트), 1061(보안 그룹 만들기), 1065(원격 그룹으로 DB 열기,
#   rule list 의 0.0.0.0/0 표시), 1086(주소 그룹), 1087(쓰는 중인 보안 그룹 지우기·쿼터 계산), 1062(남은 자원 계산), 1088(이미지 용량 합계),
#   1131(속성·태그 옮겨 다시 만들기), 1064·1093(토큰·REST·애플리케이션 자격). 새 세트·마이그레이션·스냅숏에서 security group show -f json 백업으로 되살리기,
#   여러 보안 그룹을 훑는 감사(포트 범위가 22·3306 을 품는지, remote_ip_prefix 가 null 인 규칙), 속성별 RAM 합계 보고서, dry-run 은 OpenStack 쪽에 없다
#   (dry-run 은 1103·1104 등 다른 분야에만 있다).
#   겹치지 않게: 1065 는 한 그룹의 규칙 하나를 원격 그룹으로 바꾸는 일, 여기 2번은 모든 그룹을 훑어 판정 규칙(범위·null·IPv6)을 짜는 일.
#   1089 의 플레이버별 개수는 목록 한 장, 여기 3번은 서버 목록과 플레이버 목록을 이어 붙이는 일. 1121 의 만료 정리는 고르기, 여기 4번은 지우기 전 미리 보기.
# 2026-12-15 클라우드 제어부(os-kB, 학습자 자격)에서 확인: security group show -f json 은 rules 배열(ethertype·protocol·port_range_*·remote_ip_prefix·
#   remote_group_id)을 준다. 새 보안 그룹에는 IPv4·IPv6 egress 규칙이 저절로 생긴다. CLI 의 rule create 는 --remote-ip 를 안 주면 0.0.0.0/0 을 적지만
#   SDK·API 로 만든 규칙은 remote_ip_prefix 가 null 이고, rule list 는 null 과 원격 그룹 규칙의 IP Range 를 모두 0.0.0.0/0 으로 보여 준다.
#   server list 에는 --property 거르기가 없다. 플레이버 m1.tiny 512MB·디스크 1·vCPU 1, m1.small 1024MB·디스크 2·vCPU 1.
#   fake 드라이버: public 망에 만든 서버는 ERROR. 학습자 RAM 한도 2560, 서버 5대, 보안 그룹 5개, 규칙 30개. 문제마다 새 프로젝트를 받는다.
#   정답 사본은 /var/tmp/.lab_* (위협 모델 안).


def sdk(code):
    src = 'import openstack\nc = openstack.connect()\n' + code
    assert "'" not in src
    return f"{PY} -c '{src}'"


def put(path, text):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"


NET = 'n = net("app-net", "10.20.0.0/24")\n'

b = SetBuilder(1136, 'OpenStack 자동화 손연습 4: 백업으로 보안 그룹 되살리기, 어디서나 열린 SSH·DB 규칙 감사, 팀별 사용량 보고서, 지우기 전 미리 보기',
               'openstack 명령과 jq 로 운영 자동화를 더 짭니다. JSON 백업으로 실수로 지운 보안 그룹을 그대로 되살리고, 모든 보안 그룹을 훑어 '
               '인터넷에 열린 SSH·DB 규칙을 찾아 지우고, 서버 목록과 플레이버를 이어 팀별 사용량을 내고, 정리 스크립트에 미리 보기(--dry-run)를 넣습니다.',
               'openstack', 'OpenStack', 41, 0, '🤖',
               [{"title": "openstack security group rule 명령", "url": "https://docs.openstack.org/python-openstackclient/latest/cli/command-objects/security-group-rule.html"},
                {"title": "Neutron API: security group rules", "url": "https://docs.openstack.org/api-ref/network/v2/#security-group-rules-security-group-rules"},
                {"title": "openstack server 명령", "url": "https://docs.openstack.org/python-openstackclient/latest/cli/command-objects/server.html"}], 1136)
b.use_case = '보안 그룹을 JSON 백업으로 되살리고, 모든 그룹에서 위험하게 열린 규칙을 찾아내고, 팀별 사용량을 뽑고, 지우는 스크립트를 미리 보기로 안전하게 돌릴 수 있어요.'

# 1 백업으로 되살리기
SG1 = ('import random\n'
       'office = "198.51.100." + str(random.choice([0, 64, 128])) + "/26"\nlo = random.choice([8000, 8100, 8200])\n'
       'gossip = random.choice([7946, 7947, 4369])\n'
       'mon = c.network.create_security_group(name="monitoring", description="prometheus")\n'
       'w = c.network.create_security_group(name="web", description="web tier " + str(random.randint(10, 99)))\n'
       'def r(**k):\n    c.network.create_security_group_rule(security_group_id=w.id, direction="ingress", **k)\n'
       'r(ethertype="IPv4", protocol="tcp", port_range_min=80, port_range_max=80, remote_ip_prefix="0.0.0.0/0")\n'
       'r(ethertype="IPv4", protocol="tcp", port_range_min=443, port_range_max=443, remote_ip_prefix="0.0.0.0/0")\n'
       'r(ethertype="IPv6", protocol="tcp", port_range_min=443, port_range_max=443, remote_ip_prefix="::/0")\n'
       'r(ethertype="IPv4", protocol="tcp", port_range_min=22, port_range_max=22, remote_ip_prefix=office)\n'
       'r(ethertype="IPv4", protocol="tcp", port_range_min=lo, port_range_max=lo + 90, remote_ip_prefix="10.20.0.0/24")\n'
       'r(ethertype="IPv4", protocol="icmp", remote_ip_prefix="0.0.0.0/0")\n'
       'r(ethertype="IPv4", protocol="tcp", port_range_min=9100, port_range_max=9100, remote_group_id=mon.id)\n'
       'r(ethertype="IPv4", protocol="tcp", port_range_min=gossip, port_range_max=gossip, remote_group_id=w.id)\n'
       'open("/var/tmp/.lab_old", "w").write(w.id + "\\n")\n')
SG1B = ('import json\nw = c.network.find_security_group("web")\nold = w.id\n'
        'def key(x, me):\n'
        '    g = x.remote_group_id\n'
        '    return [str(v) for v in [x.direction, x.ether_type, x.protocol, x.port_range_min, x.port_range_max, x.remote_ip_prefix, "SELF" if g == me else g]]\n'
        'rs = sorted(key(x, old) for x in c.network.security_group_rules(security_group_id=old))\n'
        'json.dump({"desc": w.description, "rules": rs}, open("/var/tmp/.lab_sg", "w"))\n'
        'c.network.delete_security_group(w)\n')

b.nt('JSON 백업으로 지운 보안 그룹 되살리기',
     '동료가 정리하다가 보안 그룹 `web` 을 실수로 지웠습니다. 다행히 매일 밤 `openstack security group show web -f json` 으로 받아 둔 백업 '
     '`/root/backup/sg-web.json` 이 있습니다.\n\n'
     '이 백업대로 보안 그룹 `web` 을 다시 만드세요. 설명(description)과 **들어오는(ingress) 규칙**이 백업과 같아야 합니다.\n\n'
     '- 백업에서 원격 그룹이 **`web` 자기 자신**인 규칙은 새 `web` 을 가리켜야 합니다(옛 그룹 ID 는 이제 없습니다).\n'
     '- 원격 그룹이 다른 그룹(`monitoring`)인 규칙은 그 그룹을 그대로 가리킵니다.',
     '`jq \'.rules[] | select(.direction == "ingress")\' /root/backup/sg-web.json` 으로 되살릴 규칙을 봅니다. 규칙마다 '
     '`openstack security group rule create --ethertype … --protocol … --dst-port 최소:최대 --remote-ip … 또는 --remote-group … web` 으로 만듭니다. '
     '포트가 없는 규칙(icmp)에는 `--dst-port` 를 주지 않습니다. 나가는(egress) 규칙 두 개는 그룹을 만들 때 저절로 생기니 다시 만들면 "already exists" 오류가 납니다.',
     "f=/root/backup/sg-web.json\nold=$(jq -r .id $f)\n"
     "openstack security group create web --description \"$(jq -r .description $f)\"\n"
     "new=$(openstack security group show web -f value -c id)\n"
     "jq -r --arg old \"$old\" --arg new \"$new\" '.rules[] | select(.direction == \"ingress\") |\n"
     "  [.ethertype, .protocol, (if .port_range_min then \"\\(.port_range_min):\\(.port_range_max)\" else \"-\" end),\n"
     "   (if .remote_group_id == $old then \"g=\" + $new elif .remote_group_id then \"g=\" + .remote_group_id else \"ip=\" + .remote_ip_prefix end)] | @tsv' $f |\n"
     "while read e p r rem; do\n"
     "  set -- --ethertype $e --protocol $p\n"
     "  [ \"$r\" = - ] || set -- \"$@\" --dst-port $r\n"
     "  case $rem in g=*) set -- \"$@\" --remote-group ${rem#g=};; ip=*) set -- \"$@\" --remote-ip ${rem#ip=};; esac\n"
     "  echo \"rule $*\"\n"
     "  openstack security group rule create \"$@\" web -f value -c id\n"
     "done\n"
     "openstack security group rule list web\n\n"
     "# 백업 JSON 에는 옛 ID 가 박혀 있다. 자기 자신을 가리키는 원격 그룹은 새 ID 로 바꿔야 하고, 다른 그룹을 가리키는 것은 그 그룹이 살아 있을 때만 그대로 쓸 수 있다\n"
     "# 서버에 붙어 있던 보안 그룹은 지워지지 않는다(409). 붙어 있지 않던 그룹이라 지워졌고, 되살린 뒤 서버에 다시 붙이는 일은 따로 해야 한다",
     ospy(SG1) + '; mkdir -p /root/backup && openstack security group show web -f json > /root/backup/sg-web.json && ' + sdk(SG1B),
     [chk('web 이 하나 있고 설명과 규칙이 백업과 같다(자기 자신을 가리키던 규칙은 새 web 을 가리킨다)',
          sdk('import json\nwant = json.load(open("/var/tmp/.lab_sg"))\n'
              'ws = [g for g in c.network.security_groups() if g.name == "web"]\n'
              'def key(x, me):\n'
              '    g = x.remote_group_id\n'
              '    return [str(v) for v in [x.direction, x.ether_type, x.protocol, x.port_range_min, x.port_range_max, x.remote_ip_prefix, "SELF" if g == me else g]]\n'
              'ok = len(ws) == 1 and ws[0].description == want["desc"] and '
              'sorted(key(x, ws[0].id) for x in c.network.security_group_rules(security_group_id=ws[0].id)) == want["rules"]\n'
              'print("ok" if ok else "no")\n') + ' 2>/dev/null | grep -qx ok')])

# 2 어디서나 열린 SSH·DB 규칙 감사
AUD = ('import random\n'
       'gs = random.sample(["web", "api", "bastion", "batch", "cache", "db", "queue", "report"], 3)\n'
       'g = [c.network.create_security_group(name=x) for x in gs]\n'
       'office = "203.0.113." + str(random.choice([0, 32, 64])) + "/27"\n'
       'R = [(1, dict(ethertype="IPv4", protocol="tcp", port_range_min=22, port_range_max=22, remote_ip_prefix="0.0.0.0/0")),\n'
       '     (1, dict(ethertype="IPv6", protocol="tcp", port_range_min=22, port_range_max=22, remote_ip_prefix="::/0")),\n'
       '     (1, dict(ethertype="IPv4", protocol="tcp", port_range_min=3306, port_range_max=3306)),\n'
       '     (1, dict(ethertype="IPv4", protocol="tcp", port_range_min=1, port_range_max=65535, remote_ip_prefix="0.0.0.0/0")),\n'
       '     (1, dict(ethertype="IPv4", protocol="tcp", port_range_min=20, port_range_max=25, remote_ip_prefix="0.0.0.0/0")),\n'
       '     (1, dict(ethertype="IPv4", remote_ip_prefix="0.0.0.0/0")),\n'
       '     (0, dict(ethertype="IPv4", protocol="tcp", port_range_min=80, port_range_max=80, remote_ip_prefix="0.0.0.0/0")),\n'
       '     (0, dict(ethertype="IPv4", protocol="tcp", port_range_min=443, port_range_max=443, remote_ip_prefix="0.0.0.0/0")),\n'
       '     (0, dict(ethertype="IPv4", protocol="tcp", port_range_min=2222, port_range_max=2222, remote_ip_prefix="0.0.0.0/0")),\n'
       '     (0, dict(ethertype="IPv4", protocol="tcp", port_range_min=22, port_range_max=22, remote_ip_prefix=office)),\n'
       '     (0, dict(ethertype="IPv4", protocol="tcp", port_range_min=3300, port_range_max=3310, remote_ip_prefix="10.0.0.0/8")),\n'
       '     (0, dict(ethertype="IPv4", protocol="tcp", port_range_min=3306, port_range_max=3306, remote_group_id=g[0].id)),\n'
       '     (0, dict(ethertype="IPv4", protocol="udp", port_range_min=53, port_range_max=53, remote_ip_prefix="0.0.0.0/0")),\n'
       '     (0, dict(ethertype="IPv4", protocol="tcp", port_range_min=3307, port_range_max=3389, remote_ip_prefix="0.0.0.0/0"))]\n'
       'bad = [R[2]] + random.sample([x for x in R if x[0] and x is not R[2]], 3) + [x for x in R if not x[0]]\n'
       'rm = []\n'
       'for i, (risk, k) in enumerate(bad):\n'
       '    x = c.network.create_security_group_rule(security_group_id=g[i % 3].id, direction="ingress", **k)\n'
       '    if risk:\n        rm.append(x.id)\n'
       'open("/var/tmp/.lab_rm", "w").write("\\n".join(sorted(rm)) + "\\n")\n'
       'keep = [x.id for x in c.network.security_group_rules() if x.id not in rm]\n'
       'open("/var/tmp/.lab_keep", "w").write("\\n".join(sorted(keep)) + "\\n")\n')

b.nt('모든 보안 그룹에서 어디서나 열린 SSH·DB 규칙 찾아 지우기',
     '보안 점검에서 "인터넷 어디서나 SSH(22)나 MySQL(3306)에 닿는 규칙이 있다" 는 지적을 받았습니다. 이 프로젝트의 **모든 보안 그룹**을 훑어 그런 규칙을 찾아 지우세요.\n\n'
     '"어디서나 22 나 3306 에 닿는" 들어오는(ingress) 규칙은 다음을 모두 만족하는 규칙입니다.\n\n'
     '- 원격이 어디서나: `0.0.0.0/0`·`::/0` 이거나 원격 주소가 비어 있음(null). 원격 그룹을 쓰는 규칙은 해당하지 않습니다.\n'
     '- 프로토콜이 `tcp` 이거나 비어 있음(모든 프로토콜)\n'
     '- 포트가 비어 있거나(모든 포트), 포트 범위가 22 또는 3306 을 품음(예: `20:25`)\n\n'
     '지운 규칙의 ID 를 `/tmp/removed.txt` 에 한 줄에 하나씩 적으세요. 다른 규칙은 건드리지 않습니다.',
     '`openstack security group rule list -f json` 의 `IP Range` 는 원격 그룹 규칙과 원격 주소가 비어 있는 규칙도 `0.0.0.0/0` 으로 보여 줘 판단에 쓰기 어렵습니다. '
     '`openstack security group show 그룹 -f json` 의 `rules` 배열에는 `remote_ip_prefix`·`remote_group_id`·`port_range_min`·`port_range_max` 가 그대로 있습니다(비어 있으면 `null`). '
     '모든 그룹은 `openstack security group list -f value -c ID` 로 돕니다.',
     "for g in $(openstack security group list -f value -c ID); do openstack security group show $g -f json; done | jq -s '[.[].rules[]]' > /tmp/rules.json\n"
     "jq -r '.[] | select(.direction == \"ingress\" and .remote_group_id == null\n"
     "    and (.remote_ip_prefix == null or .remote_ip_prefix == \"0.0.0.0/0\" or .remote_ip_prefix == \"::/0\")\n"
     "    and (.protocol == null or .protocol == \"tcp\")\n"
     "    and (.port_range_min == null or (.port_range_min <= 22 and .port_range_max >= 22) or (.port_range_min <= 3306 and .port_range_max >= 3306)))\n"
     "  | .id' /tmp/rules.json | sort > /tmp/removed.txt\n"
     "cat /tmp/removed.txt\n[ -s /tmp/removed.txt ] && openstack security group rule delete $(cat /tmp/removed.txt)\n\n"
     "# 포트 하나만 보면 20:25 처럼 범위로 연 규칙, 프로토콜·포트가 비어 있는(모두 허용) 규칙을 놓친다. 1:65535 로 만든 규칙은 포트가 null 로 저장된다\n"
     "# API 로 원격 주소 없이 만든 규칙은 null 이지만 뜻은 '어디서나' 다. 표에 0.0.0.0/0 으로 보이는 원격 그룹 규칙은 반대로 그 그룹 안에서만 허용한다",
     ospy(AUD),
     [chk('/tmp/removed.txt 에 해당 규칙이 빠짐없이 적혀 있다', '[ "$(sort /tmp/removed.txt 2>/dev/null | grep .)" = "$(cat /var/tmp/.lab_rm)" ]'),
      chk('해당 규칙은 모두 지워졌고 다른 규칙은 그대로다',
          sdk('ids = sorted(x.id for x in c.network.security_group_rules())\n'
              'print("ok" if ids == open("/var/tmp/.lab_keep").read().split() else "no")\n') + ' 2>/dev/null | grep -qx ok')])

# 3 팀별 사용량
USE = ('import random\n' + NET +
       'teams = random.sample(["billing", "search", "growth", "payments", "ads"], 2)\n'
       'names = random.sample(["api1", "api2", "web1", "web2", "db1", "batch1", "etl1", "mq1"], 4)\n'
       'fl = ["m1.small", "m1.tiny", "m1.tiny"]\nrandom.shuffle(fl)\n'
       'own = random.choice([[teams[0], teams[1], None], [teams[0], teams[0], None], [teams[0], teams[0], teams[1]]])\nrandom.shuffle(own)\n'
       'ss = [srv(x, n, flavor=f) for x, f in zip(names[:3], fl)]\n'
       'e = c.compute.create_server(name=names[3], flavor_id="m1.tiny", image_id=img, networks=[{"uuid": c.network.find_network("public").id}], metadata={"team": random.choice(teams)})\n'
       'off = random.randrange(3)\n'
       'mb = {"m1.tiny": (512, 1), "m1.small": (1024, 2)}\nrow = {}\n'
       'for i, (s, f, t) in enumerate(zip(ss, fl, own)):\n'
       '    s = c.compute.wait_for_server(s, interval=0.5)\n'
       '    if t:\n        c.compute.set_server_metadata(s, team=t)\n'
       '    if i == off:\n        c.compute.stop_server(s)\n        c.compute.wait_for_server(s, status="SHUTOFF", interval=0.5)\n'
       '    k = t or "none"\n    a = row.get(k, [0, 0, 0])\n    row[k] = [a[0] + 1, a[1] + mb[f][0], a[2] + mb[f][1]]\n'
       'e = c.compute.wait_for_server(e, status="ERROR", failures=[], interval=0.5, wait=60)\n'
              'out = ["team,servers,ram_mb,disk_gb"] + [k + "," + ",".join(str(v) for v in row[k]) for k in sorted(row)]\n'
       'open("/var/tmp/.lab_use", "w").write("\\n".join(out) + "\\n")\n')

b.nt('서버 목록과 플레이버를 이어 팀별 사용량 내기',
     '서버마다 담당 팀이 속성 `team` 으로 붙어 있습니다(없는 서버도 있습니다). 월말 정산에 쓸 팀별 사용량을 `/tmp/usage.csv` 로 만드세요.\n\n'
     '```\nteam,servers,ram_mb,disk_gb\n팀,서버 수,RAM 합계(MB),루트 디스크 합계(GB)\n```\n\n'
     '- 첫 줄은 위 머리글, 다음 줄부터 팀 이름순입니다. `team` 속성이 없는 서버는 팀 이름 `none` 으로 묶습니다.\n'
     '- 꺼진(`SHUTOFF`) 서버도 자원을 잡고 있으니 셉니다. 만들다 실패한 `ERROR` 서버는 뺍니다.',
     '`openstack server list --long -f json` 에는 `Status`·`Flavor`(이름)·`Properties` 가 있지만 RAM·디스크 크기는 없습니다. '
     '`openstack flavor list -f json` 의 `Name`·`RAM`·`Disk` 를 함께 읽어 플레이버 이름으로 이어 붙입니다. jq 에서는 `--slurpfile` 로 두 번째 파일을 넣을 수 있습니다.',
     "openstack flavor list -f json > /tmp/flavors.json\nopenstack server list --long -f json > /tmp/servers.json\n"
     "{\n  echo team,servers,ram_mb,disk_gb\n"
     "  jq -r --slurpfile f /tmp/flavors.json '\n"
     "    ($f[0] | map({(.Name): .}) | add) as $fl\n"
     "    | map(select(.Status != \"ERROR\") | {team: (.Properties.team // \"none\"), ram: $fl[.Flavor].RAM, disk: $fl[.Flavor].Disk})\n"
     "    | group_by(.team)[] | \"\\(.[0].team),\\(length),\\(map(.ram) | add),\\(map(.disk) | add)\"' /tmp/servers.json\n"
     "} > /tmp/usage.csv\ncat /tmp/usage.csv\n\n"
     "# 서버 목록에는 플레이버 이름만 있다. 크기는 플레이버 목록을 한 번 받아 이름으로 이어 붙인다(서버마다 flavor show 를 부르면 느리다)\n"
     "# group_by 는 키 순서로 정렬해 묶으니 팀 이름순이 저절로 맞는다",
     ospy(USE),
     [chk('팀별 서버 수·RAM·디스크 합계가 맞다', '[ "$(cat /tmp/usage.csv 2>/dev/null | tr -d \'\\r\' | grep .)" = "$(cat /var/tmp/.lab_use)" ]')])

# 4 지우기 전 미리 보기
CLEAN = r'''#!/bin/sh
# CI 가 쓰고 꺼 둔 서버(속성 owner=ci, 상태 SHUTOFF)를 지운다
for id in $(openstack server list --status SHUTOFF -f value -c ID -c Name | grep ci | cut -d" " -f1); do
  openstack server delete "$id"
done
'''
CI = ('import random\n' + NET +
      'a, b2 = random.sample(range(10, 99), 2)\nx = random.choice(["pricing", "precision-api", "ci-dashboard"])\ny = random.choice(["build-%d", "runner-%d"]) % random.randint(1, 9)\n'
      'spec = [("ci-job-%d" % a, "ci", 1), ("ci-job-%d" % b2, "ci", 0), (y, "ci", 1), (x, "finance" if x != "ci-dashboard" else "infra", 1), ("ci-cache", "infra", 1)]\n'
      'ss = [(srv(nm, n), o, off) for nm, o, off in spec]\nrows = []\n'
      'for s, o, off in ss:\n'
      '    s = c.compute.wait_for_server(s, interval=0.5)\n    c.compute.set_server_metadata(s, owner=o)\n'
      '    if off:\n        c.compute.stop_server(s)\n'
      '    if off and o == "ci":\n        rows.append(s.id + " " + s.name)\n'
      'for s, o, off in ss:\n    if off:\n        c.compute.wait_for_server(s, status="SHUTOFF", interval=0.5)\n'
      'open("/var/tmp/.lab_ci", "w").write("\\n".join(sorted(rows, key=lambda r: r.split()[1])) + "\\n")\n'
      'open("/var/tmp/.lab_all", "w").write("\\n".join(sorted(s.id for s, o, off in ss)) + "\\n")\n')
SHIM = ('d=$(mktemp -d) && printf \'#!/bin/sh\\nif [ "$1 $2" = "server delete" ]; then shift 2; echo "$@" >> %s/log; exit 0; fi\\nexec /usr/local/bin/openstack "$@"\\n\' $d > $d/openstack && '
        'chmod +x $d/openstack && : > $d/log && ')

b.nt('정리 스크립트에 미리 보기(--dry-run) 넣기',
     '`/root/cleanup.sh` 는 CI 가 쓰고 꺼 둔 서버, 곧 **속성 `owner=ci` 이고 상태가 `SHUTOFF`** 인 서버를 지우는 스크립트입니다. 돌리기 전에 무엇을 지울지 보고 싶습니다.\n\n'
     '- `sh /root/cleanup.sh --dry-run` 이면 지울 서버마다 `would delete 서버이름` 을 한 줄씩 찍고, **아무것도 지우지 않습니다.**\n'
     '- 옵션 없이 돌리면 지금처럼 그 서버들을 지웁니다.\n'
     '- 미리 보기로 확인해 보면 고르는 조건에도 문제가 있습니다. 위 조건에 맞는 서버만 고르게 고치세요.\n\n'
     '실제 삭제는 승인을 받은 뒤 하니, 이번에는 **서버를 지우지 마세요.** 채점은 `openstack` 을 지우지 않는 가짜 명령으로 바꿔 끼워 스크립트를 두 방식으로 돌려 봅니다. '
     '그러니 스크립트 안에서 `openstack` 은 경로 없이 부르세요.',
     '먼저 `sh /root/cleanup.sh` 가 고르는 목록만 따로 찍어 보세요(`openstack server list --status SHUTOFF -f value -c ID -c Name | grep ci`). 이름에 `ci` 가 들어 있는지와 속성 `owner` 가 `ci` 인지는 다릅니다. '
     '속성은 `openstack server list --long -f json` 의 `Properties` 에 있습니다. 첫 인자는 `[ "$1" = --dry-run ]` 으로 봅니다.',
     "cat > /root/cleanup.sh <<'EOF'\n#!/bin/sh\n# CI 가 쓰고 꺼 둔 서버(속성 owner=ci, 상태 SHUTOFF)를 지운다. --dry-run 이면 찍기만 한다\n"
     "dry=0\n[ \"$1\" = --dry-run ] && dry=1\n"
     "openstack server list --status SHUTOFF --long -f json |\n"
     "  jq -r '.[] | select(.Properties.owner == \"ci\") | \"\\(.ID) \\(.Name)\"' |\n"
     "while read id name; do\n"
     "  if [ $dry = 1 ]; then echo \"would delete $name\"; else openstack server delete \"$id\"; fi\n"
     "done\nEOF\n"
     "sh /root/cleanup.sh --dry-run\n\n"
     "# 이름 규칙은 누구나 어길 수 있다(ci-dashboard 는 CI 가 아닌 팀 서버일 수 있고, CI 서버 이름에 ci 가 없을 수도 있다). 지울 대상은 속성·태그로 고른다\n"
     "# 지우는 스크립트는 미리 보기를 먼저 돌려 목록을 확인한 뒤 실제로 돌린다. 미리 보기와 실제 실행은 같은 고르기 코드를 써야 둘이 어긋나지 않는다",
     ospy(CI) + '; ' + put('/root/cleanup.sh', CLEAN),
     [chk('--dry-run 은 지울 서버만 찍고 아무것도 지우지 않는다',
          SHIM + 'o=$(PATH=$d:$PATH sh /root/cleanup.sh --dry-run 2>/dev/null | sort) && [ ! -s $d/log ] && '
          '[ "$o" = "$(awk \'{print "would delete " $2}\' /var/tmp/.lab_ci | sort)" ]'),
      chk('옵션 없이 돌리면 조건에 맞는 서버만 지우려 한다',
          SHIM + '{ PATH=$d:$PATH sh /root/cleanup.sh >/dev/null 2>&1; true; } && '
          'g=$(tr " " "\\n" < $d/log | grep -v "^-" | grep . | awk \'NR==FNR { m[$1] = $2; m[$2] = $2; next } { print ($1 in m) ? m[$1] : $1 }\' /var/tmp/.lab_ci - | sort -u) && '
          '[ "$g" = "$(awk \'{print $2}\' /var/tmp/.lab_ci | sort)" ]'),
      chk('서버는 하나도 지워지지 않았다',
          '[ "$(openstack server list -f value -c ID | sort)" = "$(cat /var/tmp/.lab_all)" ]')])

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    1: EX + '''jq '.id, .description' /root/backup/sg-web.json
jq -c '.rules[] | select(.direction == "ingress") | [.ethertype, .protocol, .port_range_min, .port_range_max, .remote_ip_prefix, .remote_group_id]' /root/backup/sg-web.json

openstack security group create web --description 'web tier 22'

# 줄마다 규칙을 하나씩 만든다. 원격 그룹이 옛 web 의 ID(4a4e79d7-47f7-49ac-a146-38df5b3549b1)인 규칙은 web 으로 적는다
openstack security group rule create --ethertype IPv4 --protocol tcp --dst-port 7946:7946 --remote-group web web
openstack security group rule create --ethertype IPv4 --protocol tcp --dst-port 22:22 --remote-ip 198.51.100.0/26 web
openstack security group rule create --ethertype IPv4 --protocol tcp --dst-port 8200:8290 --remote-ip 10.20.0.0/24 web
openstack security group rule create --ethertype IPv4 --protocol tcp --dst-port 9100:9100 --remote-group 06577111-e3b2-407f-bc6e-1eb69e51150f web
openstack security group rule create --ethertype IPv4 --protocol tcp --dst-port 80:80 --remote-ip 0.0.0.0/0 web
openstack security group rule create --ethertype IPv4 --protocol tcp --dst-port 443:443 --remote-ip 0.0.0.0/0 web
openstack security group rule create --ethertype IPv6 --protocol tcp --dst-port 443:443 --remote-ip ::/0 web
openstack security group rule create --ethertype IPv4 --protocol icmp --remote-ip 0.0.0.0/0 web
openstack security group rule list web --ingress

# 백업 JSON 에는 옛 ID 가 박혀 있다. 자기 자신을 가리키는 원격 그룹은 새 ID 로 바꿔야 하고, 다른 그룹을 가리키는 것은 그 그룹이 살아 있을 때만 그대로 쓸 수 있다
# 서버에 붙어 있던 보안 그룹은 지워지지 않는다(409). 붙어 있지 않던 그룹이라 지워졌고, 되살린 뒤 서버에 다시 붙이는 일은 따로 해야 한다''',
    2: EX + '''# 그룹마다 들어오는 규칙을 ID, 프로토콜, 포트 처음과 끝, 원격 주소, 원격 그룹 순서로 본다
for g in $(openstack security group list -f value -c ID); do openstack security group show $g -f json | jq -c '.rules[] | select(.direction == "ingress") | [.id, .protocol, .port_range_min, .port_range_max, .remote_ip_prefix, .remote_group_id]'; done

# 원격 그룹이 null 이고 원격 주소가 어디서나(또는 null)이며, 프로토콜이 tcp 나 null 이고, 포트가 22 나 3306 을 품거나 null 인 줄을 고른다
openstack security group rule delete 4a6bd613-c9ca-4eed-8f0e-d091bfdfdca7 cbe247bd-ac67-4f94-a1bc-2bc94ad88589 f1a9a413-aada-43ed-83a0-4bc355c19fed fb90cae8-d4c7-4015-bff2-08a9bce89329

# 지운 규칙의 ID 를 적는다
```edit /tmp/removed.txt
+4a6bd613-c9ca-4eed-8f0e-d091bfdfdca7
+cbe247bd-ac67-4f94-a1bc-2bc94ad88589
+f1a9a413-aada-43ed-83a0-4bc355c19fed
+fb90cae8-d4c7-4015-bff2-08a9bce89329
```

# 포트 하나만 보면 20:25 처럼 범위로 연 규칙, 프로토콜·포트가 비어 있는(모두 허용) 규칙을 놓친다. 1:65535 로 만든 규칙은 포트가 null 로 저장된다
# API 로 원격 주소 없이 만든 규칙은 null 이지만 뜻은 '어디서나' 다. 표에 0.0.0.0/0 으로 보이는 원격 그룹 규칙은 반대로 그 그룹 안에서만 허용한다''',
    3: EX + '''openstack server list --long -c Name -c Status -c Flavor -c Properties
openstack flavor list

# ERROR 서버를 빼고 팀마다 대수와 RAM, 디스크를 더해 적는다. team 이 없으면 none 이다
```edit /tmp/usage.csv
+team,servers,ram_mb,disk_gb
+ads,1,512,1
+none,1,512,1
+search,1,1024,2
```

# 서버가 많으면 두 목록을 -f json 으로 받아 jq 의 group_by 로 묶는다
# 서버 목록에는 플레이버 이름만 있다. 크기는 플레이버 목록을 한 번 받아 이름으로 이어 붙인다(서버마다 flavor show 를 부르면 느리다)
# group_by 는 키 순서로 정렬해 묶으니 팀 이름순이 저절로 맞는다''',
    4: '''cat /root/cleanup.sh
openstack server list --long -c Name -c Status -c Properties

# 이름에 ci 가 들어 있는지로 고르던 것을 속성 owner 로 고르고, --dry-run 이면 이름만 찍는다
```edit /root/cleanup.sh
-for id in $(openstack server list --status SHUTOFF -f value -c ID -c Name | grep ci | cut -d" " -f1); do
-  openstack server delete "$id"
+for name in $(openstack server list --status SHUTOFF --long -f json | jq -r '.[] | select(.Properties.owner == "ci") | .Name'); do
+  if [ "$1" = --dry-run ]; then
+    echo "would delete $name"
+  else
+    openstack server delete "$name"
+  fi
 done
```

sh /root/cleanup.sh --dry-run

# 이름 규칙은 누구나 어길 수 있다(ci-dashboard 는 CI 가 아닌 팀 서버일 수 있고, CI 서버 이름에 ci 가 없을 수도 있다). 지울 대상은 속성·태그로 고른다
# 지우는 스크립트는 미리 보기를 먼저 돌려 목록을 확인한 뒤 실제로 돌린다. 미리 보기와 실제 실행은 같은 고르기 코드를 써야 둘이 어긋나지 않는다''',
}, no_run=[4])

if __name__ == '__main__':
    preview(b)
