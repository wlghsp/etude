import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from gen_pilot_sets import *
from os_lab import ospy, PY
# 세트 1121: OpenStack 단원 41(오브젝트와 자동화) 실습 3 — 자동화 스크립트 3. 1089 뒤에 둔다. 실습 4개(퀴즈 없음).
# 근거: 2026-12-08 Jiho 결정 카드 "계속 (OpenStack 41 부터)". 단원 41 은 실습 22.9%(1067·1089 의 12문제).
# 샌드박스에 Swift·Heat 가 없어(spec_openstack_lab.md 범위 밖) 단원 41 의 실습은 CLI·SDK·REST 자동화로 다룬다(1067·1089 와 같은 결정).
# 비교한 세트: 1067(-f json·CSV, 태그로 정리, 멱등 스크립트, --min/--max, 이름 겹침), 1089(SDK 보고서, -f shell, 상태 기다리기, 태그로 켜기,
#   목록 맞추기, 플레이버별 개수), 1064·1093(토큰으로 REST 부르기, 카탈로그), 1068(--debug·마이크로버전·요청 ID), 1091(바뀐 서버 찾기, 속성 정리),
#   1092(--limit 은 이미지 목록에서만). 겹치지 않게: 서버 목록으로 Ansible 인벤토리 만들기, REST 응답의 next 링크를 따라 모든 페이지 모으기,
#   만료 시각 속성이 지난 임시 서버만 정리하기, 서버마다 show 를 부르는 느린 스크립트를 목록 한 번으로 바꾸기를 다룬다.
# 2026-12-08 클라우드 제어부에서 확인: Neutron 은 ?limit= 에 security_groups_links 의 rel=next(marker)를 준다. 학습자 프로젝트의 RAM 한도 2560
#   (m1.tiny 512 → 최대 5대), 보안 그룹 수 한도는 작아 규칙으로 페이지를 만든다. 정답 사본은 /var/tmp/.lab_* (위협 모델 안).

def put(path, text):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"

NET = 'n = net("app-net", "10.20.0.0/24")\n'

b = SetBuilder(1121, 'OpenStack 자동화 손연습 3: 인벤토리 만들기, 다음 페이지 따라가기, 만료된 임시 서버 정리, 느린 스크립트 빠르게',
               'openstack 명령·REST·SDK 로 운영 자동화를 더 짭니다. 서버 목록과 태그로 Ansible 인벤토리를 만들고, API 응답의 다음 페이지 링크를 따라 빠짐없이 모으고, '
               '만료 시각이 지난 임시 서버만 골라 정리하고, 서버마다 명령을 부르던 느린 스크립트를 목록 한 번으로 바꿉니다.',
               'openstack', 'OpenStack', 41, 0, '🤖',
               [{"title": "Neutron API: pagination", "url": "https://docs.openstack.org/api-ref/network/v2/#pagination"},
                {"title": "openstack server 명령", "url": "https://docs.openstack.org/python-openstackclient/latest/cli/command-objects/server.html"},
                {"title": "Ansible: INI 인벤토리", "url": "https://docs.ansible.com/ansible/latest/inventory_guide/intro_inventory.html"}], 1121)
b.use_case = '서버 목록을 설정 도구 인벤토리로 바꾸고, 페이지가 나뉜 API 결과를 빠짐없이 모으고, 만료된 임시 자원을 안전하게 정리할 수 있어요.'

# 1 인벤토리
INV = ('import random\n' + NET +
       'roles = ["web", "web", "db", "cache"]\nrandom.shuffle(roles)\nnames = random.sample(["alpha", "bravo", "delta", "echo", "kilo", "lima", "oscar", "tango"], 4)\n'
       'ss = [srv(x, n) for x in names]\nrows = []\n'
       'for s, r in zip(ss, roles):\n    s = c.compute.wait_for_server(s, interval=0.5)\n    c.compute.add_tag_to_server(s, "role-" + r)\n'
       '    ip = [a["addr"] for a in s.addresses["app-net"]][0]\n    rows.append(r + " " + s.name + " " + ip)\n'
       'open("/var/tmp/.lab_inv", "w").write("\\n".join(sorted(rows)) + "\\n")\n')
NORM = ("awk '/^\\[/ { g = $0; gsub(/[][ ]/, \"\", g); next } /ansible_host=/ { for (i = 1; i <= NF; i++) if ($i ~ /^ansible_host=/) { split($i, a, \"=\"); print g, $1, a[2] } }' /root/inventory.ini 2>/dev/null | LC_ALL=C sort")

b.nt('서버 목록으로 Ansible 인벤토리 만들기',
     '설정 도구(Ansible)가 쓸 인벤토리 파일 `/root/inventory.ini` 를 만드세요. 이 프로젝트의 서버마다 `role-역할` 태그가 하나씩 붙어 있습니다. '
     '역할별 그룹 아래에 서버 이름과 고정 IP 를 아래 형식으로 적습니다(그룹 순서·서버 순서는 상관없습니다).\n\n'
     '```\n[web]\n서버이름 ansible_host=10.20.0.x\n...\n[db]\n...\n```',
     '태그는 서버 목록 표에는 안 나오고 `openstack server show 이름 -f json -c tags -c addresses` 에 나옵니다(`addresses` 는 `{"app-net": ["10.20.0.x"]}` 모양, jq 가 있습니다). 태그 `role-web` 에서 `role-` 를 떼면 그룹 이름입니다. 역할을 알면 `openstack server list --tags role-web` 처럼 태그로 걸러 볼 수도 있습니다.',
     "for s in $(openstack server list -f value -c Name); do openstack server show $s -f json -c name -c tags -c addresses; done | jq -s . > /tmp/s.json\n"
     "for g in $(jq -r '.[].tags[] | select(startswith(\"role-\")) | sub(\"^role-\"; \"\")' /tmp/s.json | sort -u); do\n"
     "  echo \"[$g]\"\n"
     "  jq -r --arg t \"role-$g\" '.[] | select(.tags | index($t)) | \"\\(.name) ansible_host=\\(.addresses[\"app-net\"][0])\"' /tmp/s.json\n"
     "done > /root/inventory.ini\ncat /root/inventory.ini\n\n"
     "# 서버 목록을 손으로 옮겨 적으면 서버가 바뀔 때마다 어긋난다. 실제로는 Ansible 의 openstack 동적 인벤토리 플러그인이 같은 일을 매번 API 로 한다",
     ospy(INV),
     [chk('역할별 그룹에 모든 서버가 맞는 IP 로 있다',
          f'[ "$({NORM})" = "$(cat /var/tmp/.lab_inv)" ]')])

# 2 다음 페이지 따라가기
RULES = (NET + 'sg = c.network.create_security_group(name="web")\n'
         'import random\nports = sorted(random.sample(range(2000, 9000), 13))\n'
         'for p in ports:\n    c.network.create_security_group_rule(security_group_id=sg.id, direction="ingress", ethertype="IPv4", protocol="tcp", port_range_min=p, port_range_max=p, remote_ip_prefix="10.0.0.0/8")\n'
         'ids = [r.id for r in c.network.security_group_rules()]\n'
         'open("/var/tmp/.lab_rules", "w").write("\\n".join(sorted(ids)) + "\\n")\n')
EXPORT = r'''#!/bin/sh
# 보안 그룹 규칙 ID 를 모두 한 줄에 하나씩 찍는다. API 부담을 줄이려고 5개씩 받는다
T=$(openstack token issue -f value -c id)
N=$(openstack catalog show network -f json | jq -r '.endpoints[] | select(.interface == "public") | .url')
curl -s -H "X-Auth-Token: $T" "$N/v2.0/security-group-rules?limit=5&fields=id" | jq -r '.security_group_rules[].id'
'''

b.nt('5개씩 받는 스크립트가 규칙을 다 못 가져온다',
     '`/root/export-rules.sh` 는 보안 그룹 규칙 ID 를 모두 뽑아 감사 시스템에 넘기는 스크립트입니다. Neutron API 를 직접 부르고, 부담을 줄이려고 **한 번에 5개씩**(`limit=5`) 받습니다. '
     '그런데 규칙이 훨씬 많은데도 늘 5개만 나옵니다.\n\n'
     '스크립트를 고쳐 **5개씩 받는 방식은 그대로 두고** 모든 규칙 ID 를 한 줄에 하나씩 찍게 하세요(`sh /root/export-rules.sh` 로 실행합니다).',
     '`limit` 을 주면 응답에 `security_group_rules_links` 가 붙고, 그중 `rel` 이 `next` 인 `href` 가 다음 페이지 주소입니다(`marker=` 가 들어 있습니다). '
     '`next` 링크가 없을 때까지 그 주소를 다시 부르면 됩니다. `curl` 결과를 변수에 담아 `jq` 로 ID 와 다음 주소를 각각 뽑습니다.',
     "cat > /root/export-rules.sh <<'EOF'\n#!/bin/sh\nT=$(openstack token issue -f value -c id)\n"
     "N=$(openstack catalog show network -f json | jq -r '.endpoints[] | select(.interface == \"public\") | .url')\n"
     "u=\"$N/v2.0/security-group-rules?limit=5&fields=id\"\n"
     "while [ -n \"$u\" ]; do\n  r=$(curl -s -H \"X-Auth-Token: $T\" \"$u\")\n  echo \"$r\" | jq -r '.security_group_rules[].id'\n"
     "  u=$(echo \"$r\" | jq -r '.security_group_rules_links[]? | select(.rel == \"next\") | .href')\ndone\nEOF\n"
     "sh /root/export-rules.sh | wc -l\n\n"
     "# 목록 API 는 대개 한 번에 다 주지 않는다(서버 설정 max_limit, 요청한 limit). 첫 페이지만 읽는 스크립트는 자원이 적을 때는 맞다가 늘어나면 조용히 일부를 빠뜨린다\n"
     "# openstack 명령과 SDK 는 next 링크를 알아서 따라간다. 직접 REST 를 부를 때만 챙기면 된다",
     ospy(RULES) + '; ' + put('/root/export-rules.sh', EXPORT),
     [chk('5개씩 받으면서 모든 규칙 ID 를 찍는다',
          'grep -q "limit=5" /root/export-rules.sh && [ "$(sh /root/export-rules.sh 2>/dev/null | LC_ALL=C sort)" = "$(cat /var/tmp/.lab_rules)" ]')])

# 3 만료된 임시 서버 정리
TTL = ('import random, time\n' + NET +
       'now = int(time.time())\nnames = random.sample(["ci-101", "ci-102", "ci-103", "ci-104", "ci-105", "ci-106"], 4)\n'
       'kinds = ["old", "old", "new", "keep"]\nrandom.shuffle(kinds)\nexp, keep = [], []\n'
       'for nm, k in zip(names, kinds):\n'
       '    s = c.compute.wait_for_server(srv(nm, n), interval=0.5)\n'
       '    if k == "old":\n        c.compute.set_server_metadata(s, expires_at=str(now - random.randint(600, 7200)))\n        exp.append(nm)\n'
       '    elif k == "new":\n        c.compute.set_server_metadata(s, expires_at=str(now + random.randint(86400, 172800)))\n        keep.append(nm)\n'
       '    else:\n        c.compute.set_server_metadata(s, owner="infra")\n        keep.append(nm)\n'
       'open("/var/tmp/.lab_keep", "w").write("\\n".join(sorted(keep)) + "\\n")\n')

b.nt('만료 시각이 지난 임시 서버만 정리하기',
     'CI 가 만든 임시 서버에는 `expires_at` 속성(유닉스 초)이 붙어 있습니다. **만료 시각이 지금보다 이전인 서버만** 지우세요. '
     '아직 만료되지 않은 서버와 `expires_at` 속성이 아예 없는 서버(다른 팀 서버)는 남겨야 합니다.',
     '`openstack server list --long -f json -c Name -c Properties` 의 `Properties` 에 속성이 들어 있습니다. 지금 시각은 `date +%s` 입니다. '
     '속성이 없는 서버를 "만료됨" 으로 잘못 고르지 않게, 값이 있을 때만 비교하세요.',
     "now=$(date +%s)\nopenstack server list --long -f json -c Name -c Properties |\n"
     "  jq -r --argjson now $now '.[] | select(.Properties.expires_at != null and (.Properties.expires_at | tonumber) < $now) | .Name' > /tmp/expired.txt\n"
     "cat /tmp/expired.txt\n[ -s /tmp/expired.txt ] && openstack server delete --wait $(cat /tmp/expired.txt)\nopenstack server list -c Name\n\n"
     "# 정리 스크립트는 '지울 것' 을 좁게 고른다. 속성이 없는 자원까지 지우면 다른 팀 서버가 사라진다\n"
     "# 지우기 전에 목록을 파일로 남겨 두면, 잘못 지웠을 때 무엇이 사라졌는지 바로 안다",
     ospy(TTL),
     [chk('만료된 서버만 사라지고 나머지는 남았다',
          '[ "$(openstack server list -f value -c Name | sort)" = "$(cat /var/tmp/.lab_keep)" ]')])

# 4 느린 스크립트
SLOW = r'''#!/bin/sh
# 서버마다 "이름 플레이버 상태" 를 한 줄씩, 이름 순으로 찍는다
for s in $(openstack server list -f value -c Name | sort); do
  echo "$s $(openstack server show $s -f json -c flavor | jq -r .flavor.name) $(openstack server show $s -f value -c status)"
done
'''
FOUR = ('import random\n' + NET +
        'names = random.sample(["api", "auth", "batch", "cache", "feed", "mail", "search", "web"], 4)\nfl = ["m1.tiny", "m1.tiny", "m1.small", "m1.tiny"]\nrandom.shuffle(fl)\n'
        'ss = [srv(x, n, flavor=f) for x, f in zip(names, fl)]\nrows = []\n'
        'for s, f in zip(ss, fl):\n    s = c.compute.wait_for_server(s, interval=0.5)\n    rows.append([s.name, f, "ACTIVE", s])\n'
        'r = random.choice(rows)\nc.compute.stop_server(r[3])\nc.compute.wait_for_server(r[3], status="SHUTOFF", interval=0.5)\nr[2] = "SHUTOFF"\n'
        'open("/var/tmp/.lab_rep", "w").write("\\n".join(" ".join(x[:3]) for x in sorted(rows, key=lambda x: x[0])) + "\\n")\n')

b.nt('서버마다 명령을 부르는 느린 보고서 고치기',
     '`/root/report.sh` 는 서버마다 `이름 플레이버 상태` 를 이름 순으로 한 줄씩 찍습니다. 결과는 맞지만, 서버마다 `openstack server show` 를 두 번씩 불러서 서버가 늘수록 느려집니다'
     '(openstack 명령은 한 번에 1초 넘게 걸립니다).\n\n'
     '**같은 결과를 내면서 openstack 명령을 한 번만 부르게** 고치세요(`sh /root/report.sh` 로 실행하며, 7초 안에 끝나야 합니다).',
     '`openstack server list --long` 에는 `Flavor`(이름)와 `Status` 칸이 함께 있습니다. `-f value -c Name -c Flavor -c Status` 로 받으면 공백으로 나뉜 한 줄씩이 나옵니다. '
     '정렬은 `sort` 로 합니다.',
     "sh /root/report.sh > /tmp/before.txt   # 느리다\n"
     "cat > /root/report.sh <<'EOF'\n#!/bin/sh\n# 목록 한 번으로 이름·플레이버·상태를 받는다\nopenstack server list --long -f value -c Name -c Flavor -c Status | awk '{print $1, $3, $2}' | sort\nEOF\n"
     "sh /root/report.sh > /tmp/after.txt\ndiff /tmp/before.txt /tmp/after.txt && echo same\n\n"
     "# 목록 한 번 + 항목마다 상세 조회(N+1 호출)는 항목이 늘수록 느려지고 API 에도 부담이다. 목록에 필요한 칸이 있으면 목록 한 번으로 끝낸다\n"
     "# -c 로 고른 칸은 표의 칸 순서(Name, Status, Flavor)로 나오니 원하는 순서로 다시 배열한다",
     ospy(FOUR) + '; ' + put('/root/report.sh', SLOW),
     [chk('7초 안에 같은 결과를 낸다',
          'o=$(timeout 7 sh /root/report.sh 2>/dev/null | tr -s " ") && [ "$o" = "$(cat /var/tmp/.lab_rep)" ]'),
      chk('openstack 명령은 많아야 한 번 부른다',
          '[ "$(grep -v "^ *#" /root/report.sh | grep -o "openstack " | wc -l)" -le 1 ]')])

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    1: EX + '''openstack server list

# 서버마다 role- 태그와 주소를 본다
for s in delta kilo oscar tango; do openstack server show $s -c name -c tags -c addresses; done

# 역할별로 이름과 주소를 옮겨 적는다
```edit /root/inventory.ini
+[cache]
+tango ansible_host=10.20.0.164
+[db]
+kilo ansible_host=10.20.0.158
+[web]
+delta ansible_host=10.20.0.84
+oscar ansible_host=10.20.0.60
```

# 서버 목록을 손으로 옮겨 적으면 서버가 바뀔 때마다 어긋난다. 실제로는 Ansible 의 openstack 동적 인벤토리 플러그인이 같은 일을 매번 API 로 한다''',
    2: '''cat /root/export-rules.sh
sh /root/export-rules.sh

# 한 번 부르고 끝나던 줄을, next 링크가 없을 때까지 그 주소를 다시 부르는 반복문으로 바꾼다
```edit /root/export-rules.sh
-curl -s -H "X-Auth-Token: $T" "$N/v2.0/security-group-rules?limit=5&fields=id" | jq -r '.security_group_rules[].id'
+u="$N/v2.0/security-group-rules?limit=5&fields=id"
+while [ -n "$u" ]; do
+  r=$(curl -s -H "X-Auth-Token: $T" "$u")
+  echo "$r" | jq -r '.security_group_rules[].id'
+  u=$(echo "$r" | jq -r '.security_group_rules_links[]? | select(.rel == "next") | .href')
+done
```

sh /root/export-rules.sh

# 목록 API 는 대개 한 번에 다 주지 않는다(서버 설정 max_limit, 요청한 limit). 첫 페이지만 읽는 스크립트는 자원이 적을 때는 맞다가 늘어나면 조용히 일부를 빠뜨린다
# openstack 명령과 SDK 는 next 링크를 알아서 따라간다. 직접 REST 를 부를 때만 챙기면 된다''',
    3: EX + '''date +%s
openstack server list --long -c Name -c Properties

# expires_at 이 지금 시각보다 작은 서버만 지운다. expires_at 이 없는 서버는 남긴다
openstack server delete --wait ci-104 ci-105
openstack server list

# 정리 스크립트는 '지울 것' 을 좁게 고른다. 속성이 없는 자원까지 지우면 다른 팀 서버가 사라진다
# 지우기 전에 목록을 파일로 남겨 두면, 잘못 지웠을 때 무엇이 사라졌는지 바로 안다''',
    4: '''cat /root/report.sh
sh /root/report.sh

# 서버마다 부르던 반복문을 목록 한 번으로 바꾼다. 칸이 이름, 상태, 플레이버 순서로 나오니 awk 로 순서를 바꾼다
```edit /root/report.sh
-for s in $(openstack server list -f value -c Name | sort); do
-  echo "$s $(openstack server show $s -f json -c flavor | jq -r .flavor.name) $(openstack server show $s -f value -c status)"
-done
+openstack server list --long -f value -c Name -c Status -c Flavor | awk '{print $1, $3, $2}' | sort
```

time sh /root/report.sh

# 목록 한 번 + 항목마다 상세 조회(N+1 호출)는 항목이 늘수록 느려지고 API 에도 부담이다. 목록에 필요한 칸이 있으면 목록 한 번으로 끝낸다
# -c 로 고른 칸은 표의 칸 순서(Name, Status, Flavor)로 나오니 원하는 순서로 다시 배열한다''',
})

if __name__ == '__main__':
    preview(b)
