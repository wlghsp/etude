import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from gen_pilot_sets import *
from os_lab import ospy, PY
# 세트 1089: OpenStack 단원 41(오브젝트와 자동화) 실습 2 — 자동화 스크립트 2: openstacksdk 스크립트, -f shell 로 변수 받기, 상태 기다리기,
#   태그로 일괄 켜기, 원하는 목록에 맞추기(reconcile), 플레이버별 개수. 1067 뒤에 둔다. 실습 6개(퀴즈 없음).
# 근거: 2026-12-07 Jiho "컨텐츠 보강, 실습 보강 작업 시작하자". OpenStack 실습 비율 13.5% → 29% 목표.
# 샌드박스에 Swift·Heat 가 없어(spec_openstack_lab.md 범위 밖) 단원 41 의 실습은 CLI·SDK 자동화로 다룬다(1067 과 같은 결정).
#   2026-12-07 클라우드 제어부에서 확인: server show -f shell -c id -c status --prefix srv_ → srv_id="…" srv_status="ACTIVE".
#   학습자 이미지의 파이썬은 /opt/osc/bin/python(openstacksdk 포함). OS_CLOUD=etude 로 openstack.connect() 가 된다.
# 비교한 세트: 1067(-f json·jq CSV, 태그로 정리, 멱등 스크립트, --min/--max, 이름 겹침), 607(CLI 환경과 REST, 샘플 읽기), 391·392(Heat 퀴즈).

def sdk(code):
    src = 'import openstack\nc = openstack.connect()\n' + code
    assert "'" not in src
    return f"{PY} -c '{src}'"

b = SetBuilder(1089, 'OpenStack 자동화 손연습 2: 파이썬 SDK 스크립트, 결과를 셸 변수로 받기, 상태 기다리기, 태그로 한꺼번에 켜기, 원하는 목록에 맞추기, 플레이버별 개수',
               'openstack 명령과 파이썬 SDK 로 운영 자동화를 짭니다. SDK 로 보고서 스크립트를 쓰고, -f shell 로 값을 셸 변수로 받고, 서버가 준비될 때까지 기다리는 스크립트를 쓰고, 태그로 골라 한꺼번에 켜고, 원하는 서버 목록에 맞춰 만들고 지우고, 플레이버별 개수를 셉니다.',
               'openstack', 'OpenStack', 41, 0, '🐍',
               [{"title": "openstacksdk 사용자 가이드", "url": "https://docs.openstack.org/openstacksdk/latest/user/index.html"},
                {"title": "openstackclient 출력 형식(-f shell)", "url": "https://docs.openstack.org/python-openstackclient/latest/cli/man/openstack.html"},
                {"title": "openstack server 명령", "url": "https://docs.openstack.org/python-openstackclient/latest/cli/command-objects/server.html"}], 1089)
b.use_case = '파이썬 SDK·-f shell·상태 대기·목록 맞추기로 반복 운영 작업을 스크립트로 만들 수 있어요.'

NET = 'n = net("app-net", "10.20.0.0/24")\n'
def servers(names, flavor='m1.tiny'):
    return ('ss = [srv(x, n, flavor="' + flavor + '") for x in (' + ', '.join(f'"{x}"' for x in names) + ',)]\n'
            'for s in ss:\n    c.compute.wait_for_server(s, interval=0.5)\n')

# 1 SDK 스크립트
b.nt('파이썬 SDK 로 서버 보고서 스크립트 쓰기',
     '`openstack` 명령을 여러 번 부르면 느려서, 파이썬 SDK(openstacksdk)로 보고서 스크립트를 쓰려 합니다. `/root/report.py` 를 쓰세요. `/opt/osc/bin/python /root/report.py` 로 돌리면 이 프로젝트의 서버마다 `이름 상태` 를 한 줄씩, **이름순으로** 찍어야 합니다.',
     '`import openstack; c = openstack.connect()` 는 환경 변수 `OS_CLOUD=etude` 의 자격으로 붙습니다. `c.compute.servers()` 가 서버 목록이고 각 서버에 `.name`, `.status` 가 있습니다.',
     "cat > /root/report.py <<'EOF'\nimport openstack\nc = openstack.connect()\nfor s in sorted(c.compute.servers(), key=lambda s: s.name):\n    print(s.name, s.status)\nEOF\n"
     "/opt/osc/bin/python /root/report.py\n\n"
     "# 파이썬 한 번 기동 + 인증 한 번으로 여러 API 를 부르니, 명령을 여러 번 부르는 셸 스크립트보다 훨씬 빠르다\n"
     "# 학습자 이미지의 openstacksdk 는 openstackclient 와 같은 가상 환경(/opt/osc)에 있다",
     ospy(NET + 'import random\nnm = random.sample(["api", "batch", "cache", "db", "web"], 3)\n'
          'ss = [srv(x, n) for x in nm]\nfor s in ss:\n    c.compute.wait_for_server(s, interval=0.5)\n'
          'c.compute.stop_server(ss[0])\nc.compute.wait_for_server(ss[0], status="SHUTOFF", interval=0.5)\n'),
     [chk('스크립트 출력이 서버 목록과 같다',
          'grep -q "openstack.connect" /root/report.py && o=$(/opt/osc/bin/python /root/report.py 2>/dev/null) && [ -n "$o" ] && [ "$o" = "$(openstack server list -f value -c Name -c Status | sort)" ]')])

# 2 -f shell
b.nt('명령 결과를 셸 변수로 받기',
     '배포 스크립트가 서버 `web` 의 ID 와 상태를 셸 변수로 써야 합니다. `awk` 로 표를 자르지 말고 openstack 의 셸 출력 형식을 써서, 불러오면(`. /root/web.env`) 변수 `web_id`, `web_status` 가 생기는 파일 `/root/web.env` 를 만드세요.',
     '`openstack server show web -f shell -c id -c status --prefix web_` 는 `web_id="…"` 같은 줄을 찍습니다. 그대로 파일로 저장합니다.',
     "openstack server show web -f shell -c id -c status --prefix web_ > /root/web.env\n"
     ". /root/web.env; echo $web_id $web_status\n\n"
     "# -f shell 은 값마다 셸에서 안전하게 쓸 수 있게 따옴표를 붙여 준다. eval \"$(openstack ... -f shell)\" 로 바로 쓸 수도 있다",
     ospy(NET + 'c.compute.wait_for_server(srv("web", n), interval=0.5)\n'),
     [chk('불러오면 web_id·web_status 가 web 의 값이다',
          '[ "$(sh -c \'. /root/web.env && echo "$web_id $web_status"\')" = "$(openstack server show web -f value -c id -c status | tr "\\n" " " | sed "s/ $//")" ]')])

# 3 기다리기
b.nt('서버가 준비될 때까지 기다리는 스크립트',
     '서버를 만든 뒤 바로 다음 단계로 넘어가면 아직 `BUILD` 라 실패합니다. 실행할 수 있는 스크립트 `/root/wait-ready.sh 서버이름` 을 쓰세요. 이 프로젝트에 이미 준비된 서버 하나와 실패한 서버 하나가 있으니 둘 다로 시험해 보세요.\n\n'
     '- 서버가 `ACTIVE` 가 되면 `ready` 를 찍고 종료 코드 0\n- `ERROR` 가 되면 `failed` 를 찍고 종료 코드 1\n- 그 사이에는 1초마다 다시 확인합니다(최대 60초, 넘으면 `timeout`, 종료 코드 2)',
     '`openstack server show 이름 -f value -c status` 를 반복문에서 부르고 `case` 로 상태를 나눕니다. `sh` 로도 돌 수 있게 쓰세요.',
     "cat > /root/wait-ready.sh <<'EOF'\n#!/bin/sh\ni=0\nwhile [ $i -lt 60 ]; do\n  case $(openstack server show \"$1\" -f value -c status) in\n"
     "    ACTIVE) echo ready; exit 0;;\n    ERROR) echo failed; exit 1;;\n  esac\n  sleep 1; i=$((i+1))\ndone\necho timeout; exit 2\nEOF\n"
     "chmod +x /root/wait-ready.sh\nopenstack server list -c Name -c Status\n/root/wait-ready.sh $(openstack server list --status ACTIVE -f value -c Name); echo $?\n/root/wait-ready.sh $(openstack server list --status ERROR -f value -c Name); echo $?\n\n"
     "# openstack server create --wait 도 같은 일을 하지만, 다른 도구가 만든 서버나 rebuild·resize 뒤를 기다릴 때는 이런 스크립트가 필요하다\n"
     "# 상태 확인 사이에 쉬지 않으면 API 를 두드려 다른 사람까지 느리게 만든다",
     ospy(NET + 'import random\ng, x = random.sample(["app1", "app2", "batch", "cache", "db1", "web"], 2)\n'
          'c.compute.wait_for_server(srv(g, n), interval=0.5)\n'
          's = srv(x, c.network.find_network("public"))\n'
          'c.compute.wait_for_server(s, status="ERROR", failures=[], interval=0.5, wait=60)\n'),
     [chk('ACTIVE 서버에 ready·0, ERROR 서버에 failed·1',
          '[ -x /root/wait-ready.sh ] && l=$(openstack server list -f value -c Name -c Status) && g=$(echo "$l" | grep " ACTIVE$" | cut -d" " -f1) && x=$(echo "$l" | grep " ERROR$" | cut -d" " -f1) && [ -n "$g" ] && [ -n "$x" ] && a=$(/root/wait-ready.sh "$g" 2>/dev/null); ra=$?; f=$(/root/wait-ready.sh "$x" 2>/dev/null); rf=$?; [ "$a $ra $f $rf" = "ready 0 failed 1" ]')])

# 4 태그로 켜기
b.nt('태그로 골라 한꺼번에 켜기',
     '밤사이 꺼 둔 서버 중 태그 `autostart` 가 붙은 것만 아침에 켜야 합니다. 꺼진(`SHUTOFF`) 서버 중 `autostart` 태그가 있는 서버만 모두 켜세요. 태그가 없는 꺼진 서버는 그대로 둡니다.',
     '`openstack server list --tags autostart --status SHUTOFF -f value -c ID` 로 골라 `xargs openstack server start` 로 켭니다.',
     "openstack server list --long -c Name -c Status\n"
     "openstack server list --tags autostart --status SHUTOFF -f value -c ID | xargs -r openstack server start\n"
     "sleep 3; openstack server list -c Name -c Status\n\n"
     "# 태그와 상태로 거르면 '무엇을 켤지' 목록을 스크립트에 적어 둘 필요가 없다. 새 서버에 태그만 붙이면 된다",
     ospy(NET + 'import random\n'
          'plan = [("a1", True), ("a2", True), ("b1", False), ("b2", False)]\nrandom.shuffle(plan)\n'
          'ss = [(srv(nm, n), t) for nm, t in plan]\n'
          'for s, t in ss:\n'
          '    s = c.compute.wait_for_server(s, interval=0.5)\n'
          '    if t:\n        c.compute.add_tag_to_server(s, "autostart")\n'
          '    c.compute.stop_server(s)\n'
          'for s, t in ss:\n    c.compute.wait_for_server(s, status="SHUTOFF", interval=0.5)\n'),
     [chk('autostart 서버만 ACTIVE 이고 나머지는 SHUTOFF 다',
          sdk('r = []\n'
              'for s in c.compute.servers():\n'
              '    t = "autostart" in (c.compute.get_server(s.id).tags or [])\n'
              '    r.append(s.status == ("ACTIVE" if t else "SHUTOFF"))\n'
              'print("ok" if len(r) == 4 and all(r) else "no")\n') + ' | grep -qx ok')])

# 5 목록에 맞추기
DESIRED = "worker-a\nworker-b\nworker-c\n"
b.nt('원하는 서버 목록에 맞추기',
     '`/root/desired.txt` 에 있어야 할 작업 서버 이름이 적혀 있습니다. 지금 프로젝트의 `worker-` 로 시작하는 서버를 이 목록에 맞추세요.\n\n'
     '- 목록에 있는데 없는 서버는 만듭니다(`m1.tiny`, `cirros`, `app-net`).\n- 목록에 없는 `worker-` 서버는 지웁니다.\n- 이미 있는 목록의 서버는 다시 만들지 않습니다.\n- `worker-` 로 시작하지 않는 서버(`gateway`)는 건드리지 않습니다.',
     '`/root/desired.txt` 와 `openstack server list --sort-column Name` 을 나란히 보고 만들 것과 지울 것을 고릅니다. 많을 때는 정렬한 두 목록을 `comm` 으로 비교합니다: `comm -23 원함 지금` 은 만들 것, `comm -13 원함 지금` 은 지울 것입니다. 지금 목록은 `openstack server list -f value -c Name | grep \'^worker-\' | sort`.',
     "openstack server list -f value -c Name | grep '^worker-' | sort > /tmp/now.txt\nsort /root/desired.txt > /tmp/want.txt\n"
     "comm -23 /tmp/want.txt /tmp/now.txt | while read s; do openstack server create --flavor m1.tiny --image cirros --network app-net --wait $s; done\n"
     "comm -13 /tmp/want.txt /tmp/now.txt | xargs -r openstack server delete --wait\n"
     "openstack server list\n\n"
     "# '원하는 상태' 를 적어 두고 지금 상태와의 차이만 고치는 방식(reconcile)이 Heat·Terraform·쿠버네티스의 기본 생각이다\n"
     "# 여러 번 돌려도 결과가 같고, 이미 맞는 서버는 건드리지 않는다",
     f"echo {base64.b64encode(DESIRED.encode()).decode()} | base64 -d > /root/desired.txt && "
     + ospy(NET + 'ss = [srv(x, n) for x in ("worker-a", "worker-x", "gateway")]\n'
            'ss = [c.compute.wait_for_server(s, interval=0.5) for s in ss]\n'
            'open("/var/tmp/.lab_keep", "w").write(ss[0].id + " " + ss[2].id)\n'),
     [chk('worker 가 a·b·c 이고 worker-a·gateway 는 원래 서버 그대로다',
          sdk('ss = {s.name: s for s in c.compute.servers()}\n'
              'keep = open("/var/tmp/.lab_keep").read().split()\n'
              'w = sorted(x for x in ss if x.startswith("worker-"))\n'
              'ok = w == ["worker-a", "worker-b", "worker-c"] and all(ss[x].status == "ACTIVE" for x in w) and "gateway" in ss and [ss["worker-a"].id, ss["gateway"].id] == keep\n'
              'print("ok" if ok else "no")\n') + ' | grep -qx ok')])

# 6 플레이버별 개수
b.nt('플레이버별 서버 개수 세기',
     '용량 계획에 쓰려고, 이 프로젝트 서버를 플레이버별로 몇 대씩 쓰는지 `/tmp/flavor_count.txt` 에 `플레이버 개수` 꼴로 한 줄씩, 플레이버 이름순으로 적으세요. 예: `m1.small 2`',
     '`openstack server list -f value -c Flavor | sort | uniq -c` 가 개수를 셉니다. 순서(`개수 플레이버` → `플레이버 개수`)를 `awk \'{print $2, $1}\'` 로 바꿉니다. 또는 `-f json` 과 jq 의 `group_by` 를 씁니다.',
     "openstack server list -f value -c Flavor | sort | uniq -c | awk '{print $2, $1}' > /tmp/flavor_count.txt\n"
     "cat /tmp/flavor_count.txt\n\n"
     "# 같은 일을 jq 로: openstack server list -f json | jq -r 'group_by(.Flavor)[] | \"\\(.[0].Flavor) \\(length)\"'",
     ospy(NET + 'import random\n'
          'k = random.randint(1, 2)\n'
          'fl = ["m1.small"] * k + ["m1.tiny"] * random.randint(1, 3 - k)\n'
          'ss = [srv("s%d" % i, n, flavor=f) for i, f in enumerate(fl)]\n'
          'for s in ss:\n    c.compute.wait_for_server(s, interval=0.5)\n'),
     [chk('플레이버별 개수가 맞다',
          '[ "$(grep -v "^$" /tmp/flavor_count.txt | tr -s " " | tr "\\n" "|")" = "$(openstack server list -f value -c Flavor | sort | uniq -c | awk \'{print $2, $1}\' | tr "\\n" "|")" ]')])

# 뼈대에서 핵심 줄만 채우기 (skel_sol.py)
from skel_sol import skel
skel(b, {
    3: dict(file='/root/wait-ready.sh', runs=['openstack server list', 'sh /root/wait-ready.sh $(openstack server list --status ACTIVE -f value -c Name); echo "종료 코드 $?"', 'sh /root/wait-ready.sh $(openstack server list --status ERROR -f value -c Name); echo "종료 코드 $?"'], desc=[('실행할 수 있는 스크립트 `/root/wait-ready.sh 서버이름` 을 쓰세요.', '스크립트 `/root/wait-ready.sh 서버이름` 을 완성하세요.')], hint='상태는 `openstack server show 이름 -f value -c status` 가 한 단어로 줍니다. `case` 의 갈래마다 말을 찍고 `exit 코드` 로 끝냅니다. 어느 갈래에도 걸리지 않으면 1초 쉬고 다시 봅니다.', code=r'''
#!/bin/sh
# 사용: wait-ready.sh 서버이름   ACTIVE 면 ready(0), ERROR 면 failed(1), 60초가 넘으면 timeout(2)
i=0
while [ $i -lt 60 ]; do
  #[ 이름이 $1 인 서버의 상태를 값만 받아 s 에 담는다
  #> openstack server show 이름 -f value -c status 가 ACTIVE 같은 한 단어를 준다
  #| s=
  s=$(openstack server show "$1" -f value -c status)
  #]
  case "$s" in
    #[ ACTIVE 이면 ready 를 찍고 0 으로, ERROR 이면 failed 를 찍고 1 로 끝낸다
    #> 갈래 하나는 상태) echo 말; exit 코드;; 꼴로 적는다
    ACTIVE) echo ready; exit 0;;
    ERROR) echo failed; exit 1;;
    #]
  esac
  sleep 1
  i=$((i + 1))
done
#[ 60초가 지나도 끝나지 않았다. timeout 을 찍고 2 로 끝낸다
#> 반복문을 빠져나왔다는 것은 어느 갈래에도 걸리지 않았다는 뜻이다
echo timeout
exit 2
#]
'''),
})

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    1: '''```edit /root/report.py
+import openstack
+c = openstack.connect()
+for s in sorted(c.compute.servers(), key=lambda s: s.name):
+    print(s.name, s.status)
```

/opt/osc/bin/python /root/report.py

# 파이썬 한 번 기동 + 인증 한 번으로 여러 API 를 부르니, 명령을 여러 번 부르는 셸 스크립트보다 훨씬 빠르다
# 학습자 이미지의 openstacksdk 는 openstackclient 와 같은 가상 환경(/opt/osc)에 있다''',
    4: '''# 태그와 상태로 거르면 켤 서버만 나온다
openstack server list --tags autostart --status SHUTOFF

# 같은 조건에서 ID 만 뽑아 한꺼번에 켠다. 표를 보고 이름을 하나씩 적어도 된다
openstack server start $(openstack server list --tags autostart --status SHUTOFF -f value -c ID)
sleep 3
openstack server list

# 태그와 상태로 거르면 '무엇을 켤지' 목록을 스크립트에 적어 둘 필요가 없다. 새 서버에 태그만 붙이면 된다''',
    5: EX + '''cat /root/desired.txt
openstack server list

# 목록에만 있는 서버는 만들고, 목록에 없는 worker- 서버는 지운다
openstack server create --flavor m1.tiny --image cirros --network app-net --wait worker-b
openstack server create --flavor m1.tiny --image cirros --network app-net --wait worker-c
openstack server delete --wait worker-x
openstack server list

# 서버가 많으면 두 목록을 정렬해 comm 으로 비교한다
# '원하는 상태' 를 적어 두고 지금 상태와의 차이만 고치는 방식(reconcile)이 Heat·Terraform·쿠버네티스의 기본 생각이다
# 여러 번 돌려도 결과가 같고, 이미 맞는 서버는 건드리지 않는다''',
})

if __name__ == '__main__':
    preview(b)
