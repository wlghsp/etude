import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from gen_pilot_sets import *
from os_lab import ospy, PY
# 세트 1143: OpenStack 단원 37(인스턴스) 실습 5 — 정해진 순서대로 서버 켜기, 잠긴 서버까지 점검 재부팅하고 같은 사유로 다시 잠그기,
#   서버 그룹 한도에 막혔을 때 빈 그룹 정리하기, 배포 서버를 만든 순서로 최신 2대만 남기기. 1131 뒤에 둔다. 실습 4개(퀴즈 없음).
# 근거: 2026-12-15 Jiho "작업 계속 진행하자" / "병렬로 에이전트 돌려서 작업량을 늘려줘"(코디네이터 전달). 단원 37 은 실습 29.9%.
# 비교한 세트(단원 37 전부): 355·356·384·412·413(퀴즈), 585(ERROR·쿼터·SSH·DHCP), 1060(키페어·서버 만들기·끄기), 1066(lock --reason 한 대 잠그기·
#   태그·resize 실패 event 기록·rebuild·서버 그룹 anti/soft-anti 만들기), 1069(pause·suspend·shelve·rescue·NIC·보안 그룹·설명),
#   1091(키페어·요구서대로 만들기·changes-since·ERROR 다시 만들기·키 교체·속성 정리), 1131(호스트 이름·키 지문·remove network·resize 대신 다시 만들기).
#   다른 단원: 1062(RAM 쿼터), 1067(--min/--max·이름 겹침·--name 정규식), 1089(태그로 골라 켜기·기다리는 스크립트), 1121(expires_at 정리), 1136(dry-run).
#   새 세트·마이그레이션·스냅숏에 server list --locked/--unlocked, server group delete, "too many server groups", server event show 의 finish_time,
#   created 와 updated 를 가르는 정리는 없다(2026-12-15 grep).
#   겹치지 않게: 1089 는 태그로 골라 한꺼번에 켜기, 여기 1번은 속성 boot_order 순서대로 하나씩(앞 서버가 켜진 뒤) 켜고 event 시각으로 순서를 본다.
#   1066 은 한 대를 잠그는 일, 여기 2번은 여러 대의 잠금 사유를 기록해 두고 풀었다가 그대로 되돌리는 정비 절차.
#   1066 은 서버 그룹을 새로 만드는 일, 여기 3번은 프로젝트 서버 그룹 한도(2)에 막혀 쓰는 그룹과 빈 그룹을 가려 정리하는 일.
#   1091 의 changes-since 는 바뀐 시각(updated)으로 찾기, 여기 4번은 만든 시각(created)으로 고르고 updated 와 헷갈리지 않게 한다.
# 2026-12-15 클라우드 제어부(os-kB, 학습자 자격)에서 확인: server event list 의 Start Time 은 초 단위, event show 의 events[].finish_time 이 있다.
#   잠긴 서버는 주인이 reboot 해도 409 "Instance … is locked". server list --locked/--unlocked 가 된다(2.73). server group list --long 에 Members 칸.
#   서버 그룹 한도 2, 세 번째는 403 "Quota exceeded, too many server groups". 지운 직후 몇 초 동안 server list 에 DELETED 로 남을 수 있어 채점은 DELETED 를 뺀다.
#   fake 드라이버: stop·start·reboot·lock 이 되고 affinity 그룹 두 대는 ACTIVE(호스트 하나). 학습자 RAM 한도 2560(m1.tiny 512), 서버 5대, 서버 그룹 2개.
#   문제마다 새 프로젝트를 받는다. 정답 사본은 /var/tmp/.lab_* (위협 모델 안).

def sdk(code):
    src = 'import openstack\nc = openstack.connect()\n' + code
    assert "'" not in src
    return f"{PY} -c '{src}'"

def ok(code):
    return sdk(code) + ' 2>/dev/null | grep -qx ok'

LIVE = 'ss = [s for s in c.compute.servers() if s.status != "DELETED"]\n'

b = SetBuilder(1143, 'OpenStack 서버 손연습 5: 순서대로 켜기, 잠긴 서버 점검 재부팅, 서버 그룹 한도 정리, 최신 배포 2대만 남기기',
               '서버를 운영하며 만나는 일을 더 손으로 합니다. 의존하는 순서대로 서버를 하나씩 켜고, 잠긴 서버까지 재부팅한 뒤 잠금 사유를 그대로 되돌리고, '
               '서버 그룹 한도에 막혔을 때 쓰지 않는 그룹만 정리하고, 배포 때마다 만든 서버를 만든 시각으로 골라 최신 2대만 남깁니다.',
               'openstack', 'OpenStack', 37, 0, '🖥️',
               [{"title": "openstack server 명령", "url": "https://docs.openstack.org/python-openstackclient/latest/cli/command-objects/server.html"},
                {"title": "openstack server event 명령", "url": "https://docs.openstack.org/python-openstackclient/latest/cli/command-objects/server-event.html"},
                {"title": "openstack server group 명령", "url": "https://docs.openstack.org/python-openstackclient/latest/cli/command-objects/server-group.html"}], 1143)
b.use_case = '의존 순서대로 서버를 켜고, 잠긴 서버를 사유 그대로 되돌리며 재부팅하고, 서버 그룹 한도를 정리하고, 만든 시각으로 옛 배포 서버를 정리할 수 있어요.'

NET = 'n = net("app-net", "10.20.0.0/24")\n'

# 1 순서대로 켜기
BOOT = ('import random\n' + NET +
        'roles = ["db", "cache", "api", "web"]\nrandom.shuffle(roles)\n'
        'names = [r + str(random.randint(1, 9)) for r in roles]\n'
        'order = list(range(1, 5))\nrandom.shuffle(order)\n'
        'ss = [c.compute.create_server(name=x, flavor_id="m1.tiny", image_id=img, networks=[{"uuid": n.id}], metadata={"boot_order": str(o)}) for x, o in zip(names, order)]\n'
        'ss.append(srv("old-batch", n))\n'
        'ids = []\n'
        'for s in ss:\n    s = c.compute.wait_for_server(s, interval=0.5)\n    c.compute.stop_server(s)\n    ids.append(s.id)\n'
        'for s in ss:\n    c.compute.wait_for_server(s, status="SHUTOFF", interval=0.5)\n'
        'rows = [i + " " + str(o) for i, o in zip(ids, order)]\n'
        'open("/var/tmp/.lab_boot", "w").write("\\n".join(rows) + "\\n")\n'
        'open("/var/tmp/.lab_off", "w").write(ids[4] + "\\n")\n')

b.nt('정해진 순서대로 서버 하나씩 켜기',
     '정전 점검으로 이 프로젝트의 서버가 모두 꺼져(`SHUTOFF`) 있습니다. 서비스 서버에는 켜는 순서가 속성 `boot_order`(1, 2, 3, 4)로 적혀 있습니다. '
     '앞 서버가 먼저 떠 있어야 뒤 서버가 제대로 붙습니다.\n\n'
     '- `boot_order` 가 있는 서버를 1번부터 차례로 켜세요. **앞 서버가 `ACTIVE` 가 된 뒤에** 다음 서버를 켭니다.\n'
     '- `boot_order` 가 없는 `old-batch` 는 켜지 않고 그대로 둡니다.\n\n'
     '켠 순서와 시각은 서버마다 `openstack server event list` 에 남으므로, 채점도 그 기록으로 합니다.',
     '`openstack server list --long -c Name -c Status -c Properties` 로 속성을 봅니다(스크립트로 거를 때는 `-f json` 과 `jq`). 꺼진 서버를 한꺼번에 `xargs openstack server start` 로 넘기면 순서가 섞입니다. '
     '서버마다 `openstack server start 서버` 한 뒤 `openstack server show 서버 -f value -c status` 가 `ACTIVE` 가 될 때까지 기다리고 다음으로 넘어갑니다. '
     '켠 기록은 `openstack server event list 서버` 의 `start` 줄입니다.',
     "openstack server list --long -f value -c Name -c Properties\n"
     "openstack server list --long -f json -c Name -c Properties > /tmp/boot.json\n"
     "for o in 1 2 3 4; do\n"
     "  s=$(jq -r --arg o $o '.[] | select(.Properties.boot_order == $o) | .Name' /tmp/boot.json)\n"
     "  echo \"$o: $s\"\n"
     "  [ -n \"$s\" ] || break\n"
     "  openstack server start $s\n"
     "  for i in $(seq 30); do [ \"$(openstack server show $s -f value -c status)\" = ACTIVE ] && break; sleep 1; done\n"
     "done\n"
     "openstack server list -c Name -c Status\n\n"
     "# -f value 로 뽑으면 Properties 칸이 {'boot_order': '2'} 처럼 파이썬 사전 모양이라 다루기 번거롭다. -f json 이면 jq 로 바로 거른다\n"
     "# server start 는 요청만 받고 바로 돌아온다. ACTIVE 가 된 것은 상태로 확인해야 하고, 서비스가 실제로 준비됐는지는 서버 안의 확인(헬스 체크)이 따로 필요하다",
     ospy(BOOT),
     [chk('boot_order 가 있는 서버가 모두 ACTIVE 다',
          ok(LIVE + 'want = dict(x.split() for x in open("/var/tmp/.lab_boot").read().split("\\n") if x)\n'
             'st = {s.id: s.status for s in ss}\n'
             'print("ok" if all(st.get(i) == "ACTIVE" for i in want) else "no")\n')),
      chk('1번부터 차례로, 앞 서버가 켜진 뒤에 다음 서버를 켰다(event 기록)',
          ok('want = sorted((int(o), i) for i, o in (x.split() for x in open("/var/tmp/.lab_boot").read().split("\\n") if x))\n'
             'span = []\n'
             'for o, i in want:\n'
             '    st = [a for a in c.compute.server_actions(i) if a.action == "start"]\n'
             '    if not st:\n        print("no")\n        raise SystemExit\n'
             '    a = max(st, key=lambda a: a.start_time)\n'
             '    d = c.compute.get_server_action(a.request_id, i)\n'
             '    fin = max([e["finish_time"] or "9" for e in d.events] or ["9"])\n'
             '    span.append((a.start_time, fin))\n'
             'print("ok" if all(span[k][0] >= span[k - 1][1] for k in range(1, len(span))) else "no")\n')),
      chk('old-batch 는 꺼진 채 그대로다',
          ok('s = c.compute.get_server(open("/var/tmp/.lab_off").read().strip())\n'
             'print("ok" if s.status == "SHUTOFF" and not [a for a in c.compute.server_actions(s.id) if a.action == "start"] else "no")\n'))])

# 2 잠긴 서버 점검 재부팅
LOCK = ('import random\n' + NET +
        'names = random.sample(["web1", "web2", "api1", "api2", "db1", "mq1"], 4)\n'
        'reasons = random.sample(["DB 이전 중 2026-12", "감사 증거 보존", "결제 마감 주간", "고객사 시연 서버", "법무 보존 요청"], 2)\n'
        'ss = [srv(x, n) for x in names]\nrows = []\n'
        'for k, s in enumerate(ss):\n    s = c.compute.wait_for_server(s, interval=0.5)\n'
        '    r = reasons[k] if k < 2 else ""\n'
        '    if r:\n        c.compute.lock_server(s, locked_reason=r)\n'
        '    rows.append(s.id + "\\t" + r)\n'
        'open("/var/tmp/.lab_lock", "w").write("\\n".join(rows) + "\\n")\n')

b.nt('잠긴 서버까지 점검 재부팅하고 잠금 되돌리기',
     '커널 보안 패치를 적용하려고 이 프로젝트의 **모든 서버를 재부팅**해야 합니다. 그런데 몇 대는 실수를 막으려고 잠가(lock) 둔 상태라 '
     '`openstack server reboot` 가 409 오류로 거절됩니다.\n\n'
     '- 모든 서버를 재부팅하고, 끝나면 모두 `ACTIVE` 여야 합니다.\n'
     '- 잠겨 있던 서버는 재부팅 뒤 다시 잠그고, **잠금 사유(locked_reason)도 원래 글자 그대로** 되돌립니다.\n'
     '- 잠겨 있지 않던 서버는 잠그지 않습니다.',
     '잠긴 서버만 보려면 `openstack server list --locked` 입니다. 풀기 전에 사유를 적어 두세요: `openstack server show 서버 -f value -c locked_reason`. '
     '`openstack server unlock 서버` 로 풀고 `openstack server reboot --wait 서버` 로 재부팅한 뒤 `openstack server lock --reason "사유" 서버` 로 다시 잠급니다. '
     '사유에 빈칸이 있으니 따옴표로 감쌉니다.',
     "openstack server list --locked -f value -c ID > /tmp/locked.txt\n"
     "for id in $(cat /tmp/locked.txt); do\n"
     "  openstack server show $id -f value -c locked_reason > /tmp/reason.$id\n"
     "  openstack server unlock $id\n"
     "done\n"
     "for id in $(openstack server list -f value -c ID); do openstack server reboot --wait $id; done\n"
     "for id in $(cat /tmp/locked.txt); do openstack server lock --reason \"$(cat /tmp/reason.$id)\" $id; done\n"
     "openstack server list --long -c Name -c Status\nopenstack server list --locked -c Name\n\n"
     "# 잠금은 권한이 아니라 실수 방지 장치라 주인도 막힌다. 풀었다가 사유를 잃어버리면 왜 잠갔는지 아무도 모르게 되니, 풀기 전에 기록해 둔다\n"
     "# --wait 는 상태가 다시 ACTIVE 가 될 때까지 기다린다. 실제 서버에서는 하나씩(또는 몇 대씩) 재부팅해 서비스가 다 같이 끊기지 않게 한다",
     ospy(LOCK),
     [chk('모든 서버가 재부팅 기록이 있고 ACTIVE 다',
          ok(LIVE + 'want = [x.split("\\t")[0] for x in open("/var/tmp/.lab_lock").read().split("\\n") if x]\n'
             'st = {s.id: s.status for s in ss}\n'
             'print("ok" if sorted(st) == sorted(want) and all(st[i] == "ACTIVE" and any(a.action == "reboot" for a in c.compute.server_actions(i)) for i in want) else "no")\n')),
      chk('잠겨 있던 서버만 다시 잠겼고 사유가 원래와 같다',
          ok('want = dict(x.split("\\t") for x in open("/var/tmp/.lab_lock").read().split("\\n") if x)\n'
             'got = {s.id: (s.locked_reason or "") if s.is_locked else None for s in c.compute.servers()}\n'
             'print("ok" if all(got.get(i) == (r if r else None) for i, r in want.items()) else "no")\n'))])

# 3 서버 그룹 한도
GRP = ('import random\n' + NET +
       'g = random.sample(["db-ha", "web-spread", "batch-pack", "mq-ha"], 2)\n'
       'pol = {"db-ha": "anti-affinity", "web-spread": "anti-affinity", "batch-pack": "affinity", "mq-ha": "anti-affinity"}\n'
       'used = c.compute.create_server_group(name=g[0], policy=pol[g[0]])\n'
       'empty = c.compute.create_server_group(name=g[1], policy=pol[g[1]])\n'
       's = c.compute.create_server(name=g[0].split("-")[0] + "1", flavor_id="m1.tiny", image_id=img, networks=[{"uuid": n.id}], scheduler_hints={"group": used.id})\n'
       's = c.compute.wait_for_server(s, interval=0.5)\n'
       'open("/var/tmp/.lab_grp", "w").write(" ".join([used.id, empty.id, s.id]) + "\\n")\n')

b.nt('서버 그룹 한도에 막혔을 때 빈 그룹 정리하기',
     '캐시 서버 두 대를 지연이 적게 **같은 호스트에** 두려고 합니다. 정책 `affinity` 인 서버 그룹 `cache-aff` 를 만들어 그 그룹에 서버 `cache1`, `cache2`'
     '(플레이버 `m1.tiny`, 이미지 `cirros`, 네트워크 `app-net`, `ACTIVE`)를 만드세요.\n\n'
     '그런데 그룹을 만들면 `Quota exceeded, too many server groups` 오류가 납니다. 이 프로젝트는 서버 그룹을 2개까지만 둘 수 있습니다.\n\n'
     '- 서버가 들어 있지 않은(쓰지 않는) 그룹만 지워 자리를 만드세요.\n'
     '- 서버가 들어 있는 그룹과 그 서버는 그대로 둡니다.',
     '`openstack server group list --long` 의 `Members` 칸이 그룹에 든 서버 ID 입니다. 빈 그룹은 `openstack server group delete 이름` 으로 지웁니다. '
     '서버를 그룹에 넣는 것은 만들 때만 됩니다: `openstack server create … --hint group=그룹ID --wait cache1`.',
     "openstack server group list --long -c Name -c Policy -c Members\n"
     "for g in $(openstack server group list -f value -c ID); do\n"
     "  m=$(openstack server group show $g -f json -c members | jq '.members | length')\n"
     "  [ \"$m\" = 0 ] && openstack server group delete $g\n"
     "done\n"
     "g=$(openstack server group create --policy affinity cache-aff -f value -c id)\n"
     "for s in cache1 cache2; do\n"
     "  openstack server create --flavor m1.tiny --image cirros --nic net-id=app-net --hint group=$g --wait $s\n"
     "done\n"
     "openstack server group list --long -c Name -c Policy -c Members\n\n"
     "# 서버 그룹 수와 그룹당 서버 수는 프로젝트 쿼터(server_groups, server_group_members)다. openstack quota show 로 본다\n"
     "# affinity 는 반드시 같은 호스트에 둔다. 그 호스트에 자리가 없으면 다른 호스트로 가지 않고 만들기가 실패한다(No valid host). soft-affinity 는 '되도록' 같은 호스트다",
     ospy(GRP),
     [chk('cache-aff 가 affinity 이고 cache1·cache2 가 ACTIVE 로 들어 있다',
          ok(LIVE + 'g = [x for x in c.compute.server_groups() if x.name == "cache-aff"]\n'
             'cs = [s for s in ss if s.name in ("cache1", "cache2")]\n'
             'good = len(g) == 1 and g[0].policy == "affinity" and sorted(s.name for s in cs) == ["cache1", "cache2"] and all(s.status == "ACTIVE" for s in cs) '
             'and sorted(g[0].member_ids) == sorted(s.id for s in cs)\n'
             'print("ok" if good else "no")\n')),
      chk('빈 그룹은 지워졌고 서버가 든 그룹과 그 서버는 그대로다',
          ok(LIVE + 'used, empty, sid = open("/var/tmp/.lab_grp").read().split()\n'
             'gs = {x.id: x for x in c.compute.server_groups()}\n'
             'st = {s.id: s.status for s in ss}\n'
             'print("ok" if empty not in gs and used in gs and gs[used].member_ids == [sid] and st.get(sid) == "ACTIVE" else "no")\n'))])

# 4 최신 배포 2대만 남기기
REL = ('import random, time\n' + NET +
       'names = ["rel-" + "".join(random.choice("0123456789abcdef") for _ in range(4)) for _ in range(4)]\n'
       'ids = []\n'
       'for x in names:\n'
       '    ids.append(c.compute.create_server(name=x, flavor_id="m1.tiny", image_id=img, networks=[{"uuid": n.id}]).id)\n'
       '    time.sleep(1.5)\n'
       'b = srv("bastion", n)\n'
       'for i in ids + [b.id]:\n    c.compute.wait_for_server(c.compute.get_server(i), interval=0.5)\n'
       'old = ids[random.randrange(2)]\n'
       'time.sleep(1.5)\nc.compute.update_server(old, description="rollback test 2026-12")\n'
       'open("/var/tmp/.lab_rel", "w").write(" ".join(ids[2:]) + "\\n" + b.id + "\\n")\n')

b.nt('배포 서버를 만든 순서로 골라 최신 2대만 남기기',
     '배포할 때마다 새 서버 `rel-…` 를 만들고 옛 서버는 남겨 두었더니 서버 한도가 찼습니다. 이름 끝은 무작위라 이름으로는 순서를 알 수 없습니다.\n\n'
     '- `rel-` 서버 중 **가장 최근에 만든 2대**만 남기고 나머지 `rel-` 서버는 지우세요(되돌릴 때를 위해 2대는 남깁니다).\n'
     '- 최근에 설명을 고친 서버도 있습니다. 기준은 **만든 시각**이지 마지막으로 바뀐 시각이 아닙니다.\n'
     '- `bastion` 은 그대로 둡니다.',
     '서버의 만든 시각은 `openstack server show 서버 -f value -c created`, 마지막으로 바뀐 시각은 `-c updated` 입니다. '
     'ISO 시각(`2026-12-15T12:44:30Z`)은 글자 순서로 정렬해도 시간 순서와 같습니다. 서버마다 `created` 와 이름을 한 줄로 모아 `sort` 하면 됩니다.',
     "for s in $(openstack server list --name '^rel-' -f value -c ID); do\n"
     "  echo \"$(openstack server show $s -f value -c created) $s $(openstack server show $s -f value -c name)\"\n"
     "done | sort > /tmp/rel.txt\n"
     "cat /tmp/rel.txt\n"
     "head -n -2 /tmp/rel.txt | awk '{print $2}' | xargs -r openstack server delete --wait\n"
     "openstack server list -c Name -c Status\n\n"
     "# updated 는 이름·설명·속성을 바꾸거나 켜고 끄기만 해도 바뀐다. changes-since 거르기도 updated 기준이라 '오래된 서버' 를 고를 때는 created 를 본다\n"
     "# 지운 직후 몇 초 동안은 server list 에 DELETED 로 남아 보일 수 있다. 잠시 뒤 다시 보면 사라진다\n"
     "# --name 은 정규식이라 'rel-' 만 주면 이름 중간에 rel- 이 든 서버도 걸린다. ^ 로 앞에 붙여 고른다",
     ospy(REL),
     [chk('rel- 서버는 가장 최근에 만든 2대만 남았다',
          ok(LIVE + 'keep = open("/var/tmp/.lab_rel").read().split("\\n")[0].split()\n'
             'print("ok" if sorted(s.id for s in ss if s.name.startswith("rel-")) == sorted(keep) else "no")\n')),
      chk('bastion 은 그대로 ACTIVE 다',
          ok(LIVE + 'bid = open("/var/tmp/.lab_rel").read().split("\\n")[1]\n'
             'print("ok" if [s.status for s in ss if s.id == bid] == ["ACTIVE"] and [s.name for s in ss if s.name == "bastion"] == ["bastion"] else "no")\n'))])

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    1: EX + '''openstack server list --long -c Name -c Status -c Properties

# 1번부터 하나씩 켠다. ACTIVE 가 보인 뒤에 다음 서버를 켠다. 아직이면 몇 초 뒤 다시 본다
openstack server start cache2
sleep 3
openstack server show cache2 -c status

openstack server start api2
sleep 3
openstack server show api2 -c status

openstack server start db7
sleep 3
openstack server show db7 -c status

openstack server start web7
sleep 3
openstack server list

# 스크립트로 옮길 때는 -f json 으로 받아 jq 로 거른다. -f value 는 Properties 칸을 {'boot_order': '2'} 처럼 파이썬 사전 모양으로 주어 다루기 번거롭다
# server start 는 요청만 받고 바로 돌아온다. ACTIVE 가 된 것은 상태로 확인해야 하고, 서비스가 실제로 준비됐는지는 서버 안의 확인(헬스 체크)이 따로 필요하다''',
    2: EX + '''openstack server list
openstack server list --locked

# 풀기 전에 잠금 사유를 적어 둔다
openstack server show db1 -c locked_reason
openstack server show web1 -c locked_reason
openstack server unlock db1 web1

# 모두 재부팅한다
for s in api2 db1 web1 web2; do openstack server reboot --wait $s; done

# 적어 둔 사유로 다시 잠근다
openstack server lock --reason 'DB 이전 중 2026-12' db1
openstack server lock --reason '법무 보존 요청' web1
openstack server list --locked

# 잠금은 권한이 아니라 실수 방지 장치라 주인도 막힌다. 풀었다가 사유를 잃어버리면 왜 잠갔는지 아무도 모르게 되니, 풀기 전에 기록해 둔다
# --wait 는 상태가 다시 ACTIVE 가 될 때까지 기다린다. 실제 서버에서는 하나씩(또는 몇 대씩) 재부팅해 서비스가 다 같이 끊기지 않게 한다''',
    3: EX + '''openstack server group list --long

# Members 가 빈 그룹을 지우고 새 그룹을 만든다
openstack server group delete db-ha
openstack server group create --policy affinity cache-aff

# 새 그룹의 ID 를 넣어 서버 두 대를 만든다
G=$(openstack server group show cache-aff -f value -c id)
openstack server create --flavor m1.tiny --image cirros --network app-net --hint group=$G --wait cache1
openstack server create --flavor m1.tiny --image cirros --network app-net --hint group=$G --wait cache2
openstack server group list --long

# 서버 그룹 수와 그룹당 서버 수는 프로젝트 쿼터(server_groups, server_group_members)다. openstack quota show 로 본다
# affinity 는 반드시 같은 호스트에 둔다. 그 호스트에 자리가 없으면 다른 호스트로 가지 않고 만들기가 실패한다(No valid host). soft-affinity 는 '되도록' 같은 호스트다''',
    4: EX + '''openstack server list

# 서버마다 만든 시각을 본다
for s in rel-1e73 rel-673a rel-84f4 rel-a857; do openstack server show $s -c name -c created; done

# 가장 늦은 두 대를 남기고 나머지를 지운다
openstack server delete --wait rel-84f4 rel-1e73
openstack server list

# updated 는 이름·설명·속성을 바꾸거나 켜고 끄기만 해도 바뀐다. changes-since 거르기도 updated 기준이라 '오래된 서버' 를 고를 때는 created 를 본다
# 지운 직후 몇 초 동안은 server list 에 DELETED 로 남아 보일 수 있다. 잠시 뒤 다시 보면 사라진다
# 서버가 많아 openstack server list --name 으로 거를 때는 정규식이라는 점을 기억한다. 'rel-' 만 주면 이름 중간에 rel- 이 든 서버도 걸린다. ^ 로 앞에 붙여 고른다''',
})

if __name__ == '__main__':
    preview(b)
