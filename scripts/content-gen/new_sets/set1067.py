import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from gen_pilot_sets import *
from os_lab import ospy, PY
# 세트 1067: OpenStack 단원 41(오브젝트와 자동화) 첫 진짜 실습 — openstack 명령으로 하는 자동화. 392(Heat 심화) 뒤, 619 앞에 둔다.
# 근거: 2026-12-07 Jiho "컨텐츠 보강, 실습 보강 작업 시작하자". OpenStack 실습 비율 13.5% → 29% 목표.
# 샌드박스 openstack 에는 Swift·Heat 가 없다(spec_openstack_lab.md 범위 밖). 그래서 이 단원의 "자동화" 를 CLI 스크립트(-f json·jq·태그·여러 대 만들기·멱등 스크립트)로 다룬다.
#   2026-12-07 클라우드 제어부에서 확인: server create --min 3 --max 3 이름 → 이름-1..3 이 만들어진다. 이름이 같은 서버가 둘이면 server delete 이름 은
#   "More than one Server exists with the name" 로 실패한다. server list -f json 의 Networks 는 {"망": ["주소"]} 꼴이다.
#   학습자 RAM 쿼터 2560MB 라 m1.small(1024) 은 한 문제에 두 대까지만 만든다.
# 비교한 세트: 363·364·391·392(Swift·Heat 퀴즈), 619(Swift ACL·tempurl, 샘플 읽기), 607(CLI 환경과 REST, 샘플 읽기), 1060(-f value 로 값 뽑기).

def sdk(code):
    src = 'import openstack\nc = openstack.connect()\n' + code
    assert "'" not in src
    return f"{PY} -c '{src}'"

b = SetBuilder(1067, 'OpenStack 자동화 손연습: JSON 으로 서버 표 만들기, 태그로 임시 자원 한 번에 정리, 여러 번 돌려도 같은 스크립트, 여러 대 한 번에 만들기, 이름이 겹칠 때',
               '이 실습 클라우드에는 Heat·Swift 가 없어서, 현장에서 가장 많이 쓰는 자동화인 openstack 명령 스크립트를 진짜로 짭니다. JSON 출력과 jq 로 보고서를 만들고, 태그로 임시 자원을 골라 지우고, 여러 번 돌려도 결과가 같은 스크립트를 쓰고, 여러 대를 한 번에 만들고, 이름이 겹쳐 스크립트가 멈추는 경우를 다룹니다.',
               'openstack', 'OpenStack', 41, 0, '🤖',
               [{"title": "openstackclient 출력 형식(-f, -c)", "url": "https://docs.openstack.org/python-openstackclient/latest/cli/man/openstack.html"},
                {"title": "openstack server create (--min, --max)", "url": "https://docs.openstack.org/python-openstackclient/latest/cli/command-objects/server.html"},
                {"title": "jq 설명서", "url": "https://jqlang.org/manual/"}], 1067)
b.use_case = 'openstack 명령과 jq 로 보고서·정리·멱등 생성 스크립트를 짜고, 이름 겹침 같은 자동화 함정을 ID 로 피할 수 있어요.'

NET = 'n = net("app-net", "10.20.0.0/24")\n'

# 1 JSON 보고서
b.nt('서버 목록을 CSV 로 뽑기',
     '주간 보고에 서버 목록을 넣으려 합니다. 이 프로젝트의 모든 서버를 `/tmp/servers.csv` 에 **이름순으로** 한 줄에 하나씩 `이름,상태,플레이버,고정IP` 꼴로 적으세요. 머리글 줄은 없습니다. 예: `api-1,ACTIVE,m1.small,10.20.0.12`',
     '`openstack server list --sort-column Name` 의 표를 보고 옮겨 적으면 됩니다. 스크립트로 뽑는다면 `openstack server list -f json` 이 서버마다 `Name`·`Status`·`Flavor`·`Networks` 를 주는 것을 씁니다. `Networks` 는 `{"app-net": ["10.20.0.12"]}` 꼴이라 jq 로 `.Networks[][0]` 처럼 꺼냅니다. `jq -r \'.[] | "\\(.Name),…"\'` 로 줄을 만들고 `sort` 합니다.',
     "openstack server list -f json | jq -r '.[] | \"\\(.Name),\\(.Status),\\(.Flavor),\\(.Networks[][0])\"' | sort > /tmp/servers.csv\n"
     "cat /tmp/servers.csv\n\n"
     "# 표(-f table)를 awk 로 자르면 열 너비·빈칸에 따라 깨진다. 스크립트에서는 -f json(또는 -f value -c)을 쓴다\n"
     "# 주소가 여러 개인 서버는 Networks[][0] 이 첫 주소만 고른다. 필요하면 join(\";\") 으로 모두 적는다",
     ospy(NET + 'import random\n'
          'ss = []\n'
          'fl = [random.choice(["m1.tiny", "m1.small"]), random.choice(["m1.tiny", "m1.small"]), "m1.tiny"]\n'
          'random.shuffle(fl)\n'
          'for nm, f in zip(random.sample(["api-1", "api-2", "batch", "cache", "web-1", "web-2"], 3), fl):\n'
          '    ss.append(srv(nm, n, flavor=f))\n'
          'for s in ss:\n'
          '    c.compute.wait_for_server(s, interval=0.5)\n'
          'c.compute.stop_server(ss[0])\n'
          'c.compute.wait_for_server(ss[0], status="SHUTOFF", interval=0.5)\n'),
     [chk('CSV 가 서버 목록과 같다',
          sdk('rows = []\n'
              'for s in c.compute.servers():\n'
              '    rows.append("%s,%s,%s,%s" % (s.name, s.status, s.flavor["original_name"], list(s.addresses.values())[0][0]["addr"]))\n'
              'print("\\n".join(sorted(rows)))\n') + ' > /var/tmp/.lab_want && [ -s /var/tmp/.lab_want ] && [ "$(grep -v "^$" /tmp/servers.csv)" = "$(cat /var/tmp/.lab_want)" ]')])

# 2 태그로 정리
b.nt('태그로 CI 가 남긴 임시 자원 한 번에 정리하기',
     'CI 가 시험할 때 만든 서버에는 태그 `ci-temp` 가 붙고, 떼어 둔 포트는 이름이 `ci-port-` 로 시작합니다. CI 가 정리를 못 하고 죽어서 이것들이 남았습니다.\n\n'
     '`ci-temp` 태그가 붙은 서버와, 서버에 붙지 않은 `ci-port-…` 포트를 모두 지우세요. 다른 서버와 포트(예: `keep-vip`)는 그대로 둡니다.',
     '`openstack server list --tags ci-temp` 로 지울 서버를 봅니다. `openstack server delete --wait` 와 `openstack port delete` 는 이름이나 ID 를 여러 개 받습니다. 포트는 `openstack port list` 에서 이름과 상태를 보고 고르고, 이름이 겹치면 ID 로 지웁니다.',
     "openstack server list --tags ci-temp -f value -c ID | xargs -r openstack server delete --wait\n"
     "openstack port list -f json | jq -r '.[] | select(.Name | startswith(\"ci-port-\")) | .ID' | xargs -r openstack port delete\n"
     "openstack server list; openstack port list -c Name -c 'Fixed IP Addresses'\n\n"
     "# 자동화가 만든 자원에는 태그(또는 이름 규칙)를 붙여 두면, 실패해도 나중에 골라 지울 수 있다\n"
     "# xargs -r 은 넘길 것이 없을 때 명령을 아예 돌리지 않는다(빈 delete 오류 방지)",
     ospy(NET + 'ss = []\n'
          'for nm, t in (("ci-run-1", ["ci-temp"]), ("ci-run-2", ["ci-temp"]), ("app", []), ("ci-keep", ["ci"])):\n'
          '    s = srv(nm, n)\n'
          '    ss.append((s, t))\n'
          'for s, t in ss:\n'
          '    c.compute.wait_for_server(s, interval=0.5)\n'
          '    if t:\n'
          '        c.compute.add_tag_to_server(s, t[0])\n'
          'for nm in ("ci-port-1", "ci-port-2", "ci-port-3", "keep-vip"):\n'
          '    c.network.create_port(network_id=n.id, name=nm)\n'),
     [chk('ci-temp 서버와 ci-port- 포트만 지워졌다',
          sdk('sv = sorted(s.name for s in c.compute.servers())\n'
              'ps = sorted(p.name for p in c.network.ports() if p.name)\n'
              'print("ok" if sv == ["app", "ci-keep"] and ps == ["keep-vip"] else "no %s %s" % (sv, ps))\n') + ' | grep -qx ok')])

# 3 멱등 스크립트
b.nt('여러 번 돌려도 결과가 같은 생성 스크립트',
     '배포 파이프라인이 매번 돌리는 스크립트 `/root/ensure-net.sh` 를 쓰세요. 이 스크립트는 네트워크 `svc-net` 과 그 안의 서브넷 `svc-sub`(`10.60.0.0/24`)이 **없을 때만** 만들고, 있으면 아무것도 하지 않고 성공(종료 코드 0)으로 끝나야 합니다.\n\n'
     '여러 번 돌려도 `svc-net`·`svc-sub` 가 하나씩만 있어야 합니다(OpenStack 은 이름이 같은 네트워크를 여러 개 만들 수 있어 그냥 만들면 늘어납니다). 이 프로젝트에는 이미 `svc-net` 만 있고 서브넷은 없습니다. 스크립트를 한 번 이상 돌려 두세요.',
     '`openstack network show svc-net -f value -c id` 가 실패하면 없는 것입니다. 또는 `openstack network list --name svc-net -f value -c ID` 가 비었는지 봅니다. 서브넷도 같은 방식으로 확인하고 없을 때만 `openstack subnet create --network svc-net --subnet-range 10.60.0.0/24 svc-sub` 합니다.',
     "cat > /root/ensure-net.sh <<'EOF'\n#!/bin/bash\nset -e\n"
     "[ -n \"$(openstack network list --name svc-net -f value -c ID)\" ] || openstack network create svc-net >/dev/null\n"
     "[ -n \"$(openstack subnet list --name svc-sub -f value -c ID)\" ] || openstack subnet create --network svc-net --subnet-range 10.60.0.0/24 svc-sub >/dev/null\n"
     "echo ok\nEOF\nchmod +x /root/ensure-net.sh\n/root/ensure-net.sh; /root/ensure-net.sh\n"
     "openstack network list --name svc-net; openstack subnet list --name svc-sub\n\n"
     "# '있으면 두고 없으면 만든다'(멱등)여야 파이프라인을 다시 돌려도 안전하다. Heat·Terraform 같은 도구가 이 일을 대신해 준다\n"
     "# 이름은 유일하지 않으니, 확인한 뒤 만드는 사이에 다른 작업이 끼면 둘이 생길 수 있다. 한 파이프라인만 돌게 한다",
     ospy('c.network.create_network(name="svc-net")\n'),
     [chk('서브넷이 없어지면 스크립트가 다시 만들고, 두 번 돌려도 svc-net·svc-sub 가 하나씩이다',
          # 명령을 하나씩 띄우면 12초를 넘어 15초 제한에 걸리기 쉽다. 지우기·두 번 실행·확인을 파이썬 하나로 한다
          sdk('import subprocess\n'
              'for x in c.network.subnets(name="svc-sub"):\n    c.network.delete_subnet(x)\n'
              'rc = [subprocess.run(["bash", "/root/ensure-net.sh"], capture_output=True).returncode for i in range(2)]\n'
              'ns = [x for x in c.network.networks(name="svc-net")]\n'
              'ss = [x for x in c.network.subnets(name="svc-sub")]\n'
              'print("ok" if rc == [0, 0] and len(ns) == 1 and len(ss) == 1 and ss[0].network_id == ns[0].id and ss[0].cidr == "10.60.0.0/24" else "no")\n') + ' | grep -qx ok')])

# 4 여러 대 한 번에
b.nt('같은 설정의 서버를 한 번에 여러 대 만들기',
     '작업 서버 `worker` 를 3대 만들어야 합니다. 반복문으로 세 번 만들지 말고 **명령 한 번으로** 같은 설정(플레이버 `m1.tiny`, 이미지 `cirros`, 네트워크 `app-net`)의 서버 3대를 만드세요. 이름은 `worker-1`, `worker-2`, `worker-3` 이 되어야 하고 모두 `ACTIVE` 여야 합니다.',
     '`openstack server create` 의 `--min 개수 --max 개수` 를 쓰면 한 요청으로 여러 대를 만들고, 이름 뒤에 `-1`, `-2`, … 가 붙습니다. 쿼터가 `--min` 만큼도 안 되면 하나도 만들지 않습니다.',
     "openstack server create --flavor m1.tiny --image cirros --network app-net --min 3 --max 3 --wait worker\n"
     "openstack server list\n\n"
     "# --min 3 --max 5 처럼 주면 쿼터가 허락하는 만큼(3~5대) 만든다. --min 을 못 채우면 하나도 만들지 않고 실패한다\n"
     "# 한 번의 요청이라 스케줄러가 한꺼번에 자리를 잡는다. 반복문보다 빠르고, 중간에 실패해 일부만 남는 일이 적다",
     ospy(NET),
     [chk('worker-1·2·3 이 m1.tiny·cirros·app-net 으로 ACTIVE 이고 다른 worker 는 없다',
          sdk('i = c.image.find_image("cirros").id\n'
              'r = sorted("%s %s %s %s %s" % (s.name, s.status, s.flavor["original_name"], s.image["id"] == i, ",".join(s.addresses)) for s in c.compute.servers() if s.name.startswith("worker"))\n'
              'print("|".join(r))\n') + ' | grep -qx "worker-1 ACTIVE m1.tiny True app-net|worker-2 ACTIVE m1.tiny True app-net|worker-3 ACTIVE m1.tiny True app-net"')])

# 5 이름이 겹칠 때
b.nt('이름이 겹쳐 스크립트가 멈출 때 ID 로 처리하기',
     '정리 스크립트가 `openstack server delete web` 에서 "More than one Server exists with the name" 오류로 멈췄습니다. 누군가 같은 이름 `web` 으로 서버를 하나 더 만들었는데, 그 서버는 `ERROR` 입니다.\n\n'
     '`ERROR` 인 `web` 만 ID 로 지우세요. 정상(`ACTIVE`)인 `web` 은 그대로 둡니다. 그리고 남은 `web` 의 이름을 `web-main` 으로 바꿔 다시 겹치지 않게 하세요.',
     '`openstack server list --name \'^web$\' -f value -c ID -c Status` 로 두 서버의 ID 와 상태를 봅니다(`--name` 은 정규식). 이름 대신 ID 를 주면 겹쳐도 하나를 정확히 고릅니다. 이름은 `openstack server set --name 새이름 ID` 로 바꿉니다.',
     "openstack server delete web 2>&1 | head -1     # More than one Server exists with the name 'web'\n"
     "openstack server list --name '^web$' -f value -c ID -c Status\n"
     "bad=$(openstack server list --name '^web$' -f value -c ID -c Status | awk '$2==\"ERROR\"{print $1}')\n"
     "good=$(openstack server list --name '^web$' -f value -c ID -c Status | awk '$2==\"ACTIVE\"{print $1}')\n"
     "openstack server delete --wait $bad\nopenstack server set --name web-main $good\nopenstack server list\n\n"
     "# Nova 는 서버 이름이 유일하지 않다. 스크립트는 만들 때 받은 ID 를 저장해 두고 ID 로 다루는 것이 안전하다",
     ospy(NET + 'g = c.compute.wait_for_server(srv("web", n), interval=0.5)\n'
          'open("/var/tmp/.lab_web", "w").write(g.id)\n'
          's = srv("web", c.network.find_network("public"))\n'
          'c.compute.wait_for_server(s, status="ERROR", failures=[], interval=0.5, wait=60)\n'),
     [chk('ERROR 서버는 없고, 원래 ACTIVE 서버가 web-main 으로 남았다',
          sdk('ss = list(c.compute.servers())\n'
              'want = open("/var/tmp/.lab_web").read().strip()\n'
              'print("ok" if [(s.id, s.name, s.status) for s in ss] == [(want, "web-main", "ACTIVE")] else "no")\n') + ' | grep -qx ok')])

b.choice('스크립트에서 이름 대신 ID 를 쓰는 이유',
         '자동화 스크립트가 서버를 다룰 때 이름보다 ID 를 저장해 쓰라고 권하는 가장 큰 이유는?',
         'OpenStack 에서 유일함이 보장되는 것이 무엇인지 생각해 보세요.',
         ['서버 이름은 겹칠 수 있어 같은 이름이 둘이면 명령이 실패하거나 엉뚱한 서버를 고를 수 있다', 'ID 로 부르면 쿼터를 덜 쓴다', '이름으로는 서버를 지울 수 없다', 'ID 를 쓰면 토큰이 필요 없다'], 0,
         '서버·네트워크·포트 이름은 유일하지 않아 같은 이름이 생길 수 있고, 그러면 이름으로 부르는 명령은 "More than one … exists" 로 멈춥니다. ID(UUID)는 유일하므로 만들 때 받은 ID 를 저장해 두고 씁니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    1: EX + '''openstack server list --sort-column Name

# 표를 보고 한 줄에 하나씩 이름,상태,플레이버,고정IP 를 옮겨 적는다
```edit /tmp/servers.csv
+api-2,SHUTOFF,m1.small,10.20.0.126
+batch,ACTIVE,m1.tiny,10.20.0.188
+web-1,ACTIVE,m1.small,10.20.0.211
```

# 서버가 많으면 openstack server list -f json 을 jq 로 다듬어 뽑는다
# 표(-f table)를 awk 로 자르면 열 너비·빈칸에 따라 깨진다. 스크립트에서는 -f json(또는 -f value -c)을 쓴다
# 네트워크가 여러 개인 서버는 Networks 칸에 주소도 여러 개 나온다. 보고서에 어느 주소를 적을지 먼저 정한다''',
    2: EX + '''openstack server list --tags ci-temp
openstack port list -c ID -c Name -c Status

# 태그가 붙은 서버와 이름이 ci-port- 로 시작하는 포트를 지운다
openstack server delete --wait ci-run-1 ci-run-2
openstack port delete ci-port-1 ci-port-2 ci-port-3
openstack server list
openstack port list -c Name -c Status

# 스크립트로 만들 때는 이름 대신 ID 를 뽑아 xargs 로 넘긴다. 이름이 겹쳐도 안전하다
# 자동화가 만든 자원에는 태그(또는 이름 규칙)를 붙여 두면, 실패해도 나중에 골라 지울 수 있다
# xargs -r 은 넘길 것이 없을 때 명령을 아예 돌리지 않는다(빈 delete 오류 방지)''',
    3: '''```edit /root/ensure-net.sh
+#!/bin/bash
+# 없을 때만 만든다. show 가 실패하면 없는 것이다
+openstack network show svc-net > /dev/null 2>&1 || openstack network create svc-net
+openstack subnet show svc-sub > /dev/null 2>&1 || openstack subnet create --network svc-net --subnet-range 10.60.0.0/24 svc-sub
```

chmod +x /root/ensure-net.sh; /root/ensure-net.sh
openstack network list; openstack subnet list

# '있으면 두고 없으면 만든다'(멱등)여야 파이프라인을 다시 돌려도 안전하다. Heat·Terraform 같은 도구가 이 일을 대신해 준다
# 이름은 유일하지 않으니, 확인한 뒤 만드는 사이에 다른 작업이 끼면 둘이 생길 수 있다. 한 파이프라인만 돌게 한다''',
    5: EX + '''openstack server delete web
openstack server list

# 이름이 web 인 두 줄 가운데 ERROR 인 것의 ID 로 지우고, ACTIVE 인 것의 ID 로 이름을 바꾼다
openstack server delete --wait 133be5ba-205b-4c9a-9f40-42452d23f8e7
openstack server set --name web-main 59d304db-8a53-45be-ab8b-8d78291fa568
openstack server list

# Nova 는 서버 이름이 유일하지 않다. 스크립트는 만들 때 받은 ID 를 저장해 두고 ID 로 다루는 것이 안전하다''',
})

if __name__ == '__main__':
    preview(b)
