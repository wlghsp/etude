import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from gen_pilot_sets import *
from os_lab import ospy, PY
# 세트 1066: OpenStack 단원 37(인스턴스) 실습 2 — 운영 중 서버 다루기: 잠금, 태그로 묶기, 소리 없이 실패한 resize 찾기, 같은 주소로 다시 굽기, 서버 그룹.
# 1060 뒤에 둔다. 근거: 2026-12-07 Jiho "컨텐츠 보강, 실습 보강 작업 시작하자". OpenStack 실습 비율 13.5% → 29% 목표.
# 샌드박스 openstack(Nova 가짜 드라이버, 계산 호스트 하나, 학습자 인스턴스 쿼터 5). 2026-12-07 클라우드 제어부에서 확인:
#   lock --reason 뒤 delete 는 409 "Instance … is locked". server set --tag, server list --tags 가 된다.
#   resize 는 호스트가 하나라(같은 호스트로 resize 를 허용하지 않는 기본값) 오류 없이 끝나고 서버는 ACTIVE·원래 플레이버 그대로다.
#   이때 server event list 에 resize 가 남고, event show 의 message 가 Error, 하위 이벤트 cold_migrate·conductor_migrate_server 가 Error.
#   rebuild --image 는 같은 포트(주소)로 이미지만 바꾼다. anti-affinity 그룹의 두 번째 서버는 ERROR "No valid host was found…",
#   soft-anti-affinity 는 둘 다 ACTIVE. 서버 스냅숏은 가짜 드라이버라 queued 에 멈춰 다루지 않는다.
# 비교한 세트: 355(상태와 기본 동작 퀴즈), 384(스케줄링·호스트 집합 퀴즈), 389(장애 해석 퀴즈), 585(서버 ERROR 상황집, 샘플 읽기),
#   1060(키페어·서버 만들기·끄기), 1062(쿼터·ERROR fault). 여기서는 이미 도는 서버를 지키고 묶고 다시 굽고, 실패 기록을 읽는다.

def sdk(code):
    src = 'import openstack\nc = openstack.connect()\n' + code
    assert "'" not in src
    return f"{PY} -c '{src}'"

b = SetBuilder(1066, 'OpenStack 서버 운영 손연습: 실수로 못 지우게 잠그기, 태그로 묶기, 소리 없이 실패한 resize 찾기, 같은 주소로 다시 굽기, 서버 그룹으로 흩어 놓기',
               '이미 돌고 있는 서버를 다루는 일을 진짜 openstack 명령으로 합니다. 운영 DB 를 잠가 실수 삭제를 막고, 태그로 서버를 묶고, 오류 없이 실패한 resize 의 기록을 찾고, 주소를 유지한 채 새 이미지로 다시 굽고, 서버 그룹으로 같은 호스트에 몰리지 않게 합니다.',
               'openstack', 'OpenStack', 37, 0, '🛠️',
               [{"title": "openstack server 명령", "url": "https://docs.openstack.org/python-openstackclient/latest/cli/command-objects/server.html"},
                {"title": "openstack server event 명령", "url": "https://docs.openstack.org/python-openstackclient/latest/cli/command-objects/server-event.html"},
                {"title": "서버 그룹(affinity) 정책", "url": "https://docs.openstack.org/nova/latest/user/server-groups.html"}], 1066)
b.use_case = '운영 서버를 잠그고 태그로 묶고, 실패한 작업을 이벤트 기록으로 찾고, 주소를 지킨 채 다시 굽고, 서버 그룹으로 흩어 놓을 수 있어요.'

NET = 'n = net("app-net", "10.20.0.0/24")\n'

# 1 잠금
b.nt('운영 DB 서버를 실수로 못 지우게 잠그기',
     '다음 주 이전 작업 전까지 운영 DB 서버 `prod-db` 를 아무도 실수로 지우거나 끄지 못하게 하려 합니다. `prod-db` 를 **잠그고**(lock), 이유를 `migration 2026-12` 로 남기세요. 시험용 서버 `tmp-db` 는 잠그지 않습니다.',
     '`openstack server lock --reason "이유" 서버` 로 잠급니다. 잠긴 서버는 stop·delete·rebuild 같은 동작이 409 로 거절됩니다. `openstack server show 서버 -c locked -c locked_reason` 로 확인합니다.',
     "openstack server lock --reason 'migration 2026-12' prod-db\n"
     "openstack server show prod-db -c locked -c locked_reason\n"
     "openstack server delete prod-db 2>&1 | tail -1    # 409: Instance ... is locked\n\n"
     "# 잠금은 권한이 아니라 실수 방지 장치다. 잠근 사람(또는 관리자)이 openstack server unlock 으로 푼다\n"
     "# 이유를 남겨 두면 다른 사람이 왜 잠겼는지 server show 로 알 수 있다",
     ospy(NET + 'a = srv("prod-db", n)\nb = srv("tmp-db", n)\nc.compute.wait_for_server(a, interval=0.5)\nc.compute.wait_for_server(b, interval=0.5)\n'),
     [chk('prod-db 만 이유와 함께 잠겼다',
          sdk('a = c.compute.find_server("prod-db", details=True)\nb = c.compute.find_server("tmp-db", details=True)\n'
              'print("ok" if a and b and a.status == "ACTIVE" and a.is_locked and a.locked_reason == "migration 2026-12" and not b.is_locked else "no")\n') + ' | grep -qx ok')])

# 2 태그
b.nt('속성을 보고 운영 서버에 태그 달기',
     '서버마다 속성(property) `env` 가 `prod` 또는 `dev` 로 적혀 있습니다. 운영 서버만 한 번에 찾을 수 있게, `env=prod` 인 서버에만 태그 `prod` 를 다세요. `dev` 서버에는 달지 않습니다.\n\n'
     '다 달면 `openstack server list --tags prod` 로 운영 서버만 나와야 합니다.',
     '`openstack server list --long` 의 Properties 열이나 `openstack server show 서버 -c properties` 로 속성을 봅니다. 태그는 `openstack server set --tag prod 서버` 로 답니다.',
     "openstack server list --long -c Name -c Properties\n"
     "for s in $(openstack server list -f value -c Name); do\n"
     "  [ \"$(openstack server show $s -f json | jq -r .properties.env)\" = prod ] && openstack server set --tag prod $s\n"
     "done\nopenstack server list --tags prod\n\n"
     "# 속성(metadata)은 키=값이라 서버 안(메타데이터 서비스)에서도 읽히고, 태그는 이름표라 목록을 거르는 데(--tags, --not-tags) 쓴다",
     ospy(NET + 'import random\n'
          'envs = ["prod", "prod", "dev", "dev"]\nrandom.shuffle(envs)\n'
          'ss = []\n'
          'for i, e in enumerate(envs):\n'
          '    ss.append(c.compute.create_server(name="app%d" % (i + 1), flavor_id="m1.tiny", image_id=img, networks=[{"uuid": n.id}], metadata={"env": e}))\n'
          'for s in ss:\n'
          '    c.compute.wait_for_server(s, interval=0.5)\n'),
     [chk('env=prod 서버에만 prod 태그가 있다',
          sdk('r = []\n'
              'for s in c.compute.servers(details=True):\n'
              '    t = c.compute.get_server(s.id).tags or []\n'
              '    r.append(((s.metadata or {}).get("env") == "prod") == ("prod" in t))\n'
              'print("ok" if len(r) == 4 and all(r) else "no")\n') + ' | grep -qx ok')])

# 3 실패한 resize
b.nt('오류 없이 실패한 resize 의 기록 찾기',
     '동료가 서버 `app1` 을 `m1.small` 로 키우려고 `openstack server resize` 를 했는데, 오류 메시지 없이 끝났는데도 여전히 `m1.tiny` 입니다. 서버 상태도 `ACTIVE` 라 어디서 실패했는지 보이지 않습니다.\n\n'
     '서버의 작업 기록에서 그 resize 요청을 찾아, **요청 ID**(`req-…`)를 `/tmp/resize_req.txt` 에, 그 요청의 **결과 메시지**(예: `Error`)를 `/tmp/resize_result.txt` 에 적으세요.',
     '`openstack server event list 서버` 는 서버에 들어온 요청(생성·resize·lock 등)과 요청 ID 를 보여 줍니다. `openstack server event show 서버 요청ID` 의 `message` 와 하위 `events` 의 `result` 로 어디서 실패했는지 봅니다.',
     "openstack server show app1 -c status -c flavor\n"
     "openstack server event list app1\n"
     "r=$(openstack server event list app1 -f value -c 'Request ID' -c Action | awk '$2==\"resize\"{print $1}')\n"
     "echo $r > /tmp/resize_req.txt\n"
     "openstack server event show app1 $r -f json | jq -r .message > /tmp/resize_result.txt\n"
     "openstack server event show app1 $r -f json | jq -c '.events[] | {event, result}'\n\n"
     "# resize 는 비동기라 명령은 요청을 받기만 하고 끝난다. 실패하면 서버는 원래대로 남고 기록은 이벤트에만 있다\n"
     "# 여기서는 cold_migrate 가 Error: 옮겨 갈 다른 계산 호스트가 없다(호스트 하나, 같은 호스트 resize 허용 안 함). 관리자는 이 요청 ID 로 로그를 찾는다",
     ospy(NET + 's = c.compute.wait_for_server(srv("app1", n), interval=0.5)\n'
          'c.compute.resize_server(s, "m1.small")\n'
          'import time\n'
          'for i in range(40):\n'
          '    a = [x for x in c.compute.server_actions(s) if x.action == "resize"]\n'
          '    if a and c.compute.get_server_action(a[0].request_id, s).message:\n'
          '        break\n'
          '    time.sleep(0.5)\n'),
     [chk('요청 ID 와 결과가 맞다',
          'l=$(openstack server event list app1 -f value -c "Request ID" -c Action) && r=$(tr -d " \\n" < /tmp/resize_req.txt) && [ -n "$r" ] && echo "$l" | grep -qx "$r resize" && '
          '[ "$(tr -d " \\n" < /tmp/resize_result.txt)" = "$(openstack server event show app1 $r -f value -c message)" ]')])

# 4 rebuild
b.nt('주소를 유지한 채 새 이미지로 다시 굽기',
     '서버 `web1` 은 다른 서버 설정에 주소가 적혀 있어 주소가 바뀌면 안 됩니다. 새 이미지 `web-v2` 가 나와서 `web1` 을 이 이미지로 바꾸려 합니다.\n\n'
     '`web1` 을 지우고 새로 만들지 말고, **같은 서버를 `web-v2` 이미지로 다시 구워**(rebuild) `ACTIVE` 로 만드세요. 고정 IP 와 서버 ID 가 그대로여야 합니다.',
     '`openstack server rebuild --image 이미지 --wait 서버` 는 서버의 디스크만 새 이미지로 바꾸고 포트(주소)·ID·플레이버는 그대로 둡니다.',
     "openstack server show web1 -c id -c addresses -c image\n"
     "openstack server rebuild --image web-v2 --wait web1\n"
     "openstack server show web1 -c id -c addresses -c image -c status\n\n"
     "# rebuild 는 루트 디스크를 지우고 새로 굽는다. 디스크 안의 데이터는 사라지니 데이터는 볼륨에 둔다\n"
     "# 지우고 새로 만들면 ID 와(미리 만든 포트가 아니면) 주소가 바뀐다",
     'yes web-v2 | head -c 1048576 > /tmp/.w && ' + ospy(NET + 'c.image.create_image(name="web-v2", filename="/tmp/.w", disk_format="raw", container_format="bare", wait=True)\n'
          's = c.compute.wait_for_server(srv("web1", n), interval=0.5)\n'
          'open("/var/tmp/.lab_web1", "w").write(s.id + " " + s.addresses["app-net"][0]["addr"])\n') + ' && rm -f /tmp/.w',
     [chk('web1 이 같은 ID·주소로 web-v2 이미지에서 ACTIVE 다',
          sdk('s = c.compute.find_server("web1")\n'
              'i = c.image.find_image("web-v2")\n'
              'want = open("/var/tmp/.lab_web1").read().split()\n'
              'print("ok" if s and i and s.status == "ACTIVE" and s.image.id == i.id and [s.id, s.addresses["app-net"][0]["addr"]] == want else "no")\n') + ' | grep -qx ok')])

# 5 서버 그룹
b.nt('서버 그룹으로 같은 호스트에 몰리지 않게 하기',
     '`db-a`, `db-b` 를 서로 다른 호스트에 두려고 동료가 서버 그룹 `db-ha`(정책 `anti-affinity`)를 만들어 둘 다 넣었는데, `db-b` 가 `ERROR` 입니다.\n\n'
     '1. `db-b` 의 실패 메시지(fault 의 message)를 `/tmp/db-b_fault.txt` 에 적으세요.\n'
     '2. 이 클라우드는 계산 호스트가 하나뿐입니다. 가능하면 흩어 놓되 호스트가 모자라면 같은 호스트도 허용하는 정책으로 **새 서버 그룹 `db-ha2`** 를 만들고, `db-a`·`db-b` 를 그 그룹에 넣어 다시 만드세요(플레이버 `m1.tiny`, 이미지 `cirros`, 네트워크 `app-net`). 두 서버 모두 `ACTIVE` 여야 하고, 같은 이름의 서버가 둘 이상 남으면 안 됩니다.',
     '서버를 그룹에 넣는 것은 만들 때만 됩니다(`--hint group=그룹ID`). 정책 `anti-affinity` 는 반드시 다른 호스트, `soft-anti-affinity` 는 되도록 다른 호스트입니다. ERROR 서버와 옛 그룹의 서버는 지우고 다시 만듭니다.',
     "openstack server show db-b -f json | jq -r .fault.message > /tmp/db-b_fault.txt   # No valid host was found...\n"
     "openstack server delete --wait db-a db-b\n"
     "g=$(openstack server group create --policy soft-anti-affinity db-ha2 -f value -c id)\n"
     "for s in db-a db-b; do openstack server create --flavor m1.tiny --image cirros --network app-net --hint group=$g --wait $s; done\n"
     "openstack server group show db-ha2 -c policy -c members\n\n"
     "# anti-affinity 는 조건을 못 지키면 만들지 않는다(No valid host). 호스트가 적은 곳에서는 soft-anti-affinity 로 '되도록' 흩어 놓는다\n"
     "# 그룹은 만든 뒤에 바꿀 수 없어 새 그룹을 만들고 서버를 다시 만든다",
     ospy(NET + 'g = c.compute.create_server_group(name="db-ha", policy="anti-affinity")\n'
          'def gs(name):\n'
          '    return c.compute.create_server(name=name, flavor_id="m1.tiny", image_id=img, networks=[{"uuid": n.id}], scheduler_hints={"group": g.id})\n'
          'c.compute.wait_for_server(gs("db-a"), interval=0.5)\n'
          'e = c.compute.wait_for_server(gs("db-b"), status="ERROR", failures=[], interval=0.5, wait=60)\n'
          'open("/var/tmp/.lab_dbb", "w").write(c.compute.get_server(e.id).fault["message"])\n'),
     [chk('실패 메시지를 적었다', '[ -s /var/tmp/.lab_dbb ] && [ "$(tr -d "\\n" < /tmp/db-b_fault.txt)" = "$(tr -d "\\n" < /var/tmp/.lab_dbb)" ]'),
      chk('db-ha2 가 soft-anti-affinity 이고 db-a·db-b 하나씩 ACTIVE 로 들어 있다',
          sdk('g = [x for x in c.compute.server_groups() if x.name == "db-ha2"]\n'
              'ss = [s for s in c.compute.servers() if s.name in ("db-a", "db-b")]\n'
              'ok = len(g) == 1 and g[0].policy == "soft-anti-affinity" and sorted(s.name for s in ss) == ["db-a", "db-b"] and all(s.status == "ACTIVE" for s in ss) and sorted(g[0].member_ids) == sorted(s.id for s in ss)\n'
              'print("ok" if ok else "no")\n') + ' | grep -qx ok')])

b.choice('잠금과 보호의 차이',
         '운영 서버 `prod-db` 를 lock 해 두었습니다. 같은 프로젝트의 다른 member 가 이 서버에 할 수 **없는** 것은?',
         '잠금은 서버의 상태를 바꾸는 동작을 막습니다.',
         ['openstack server delete prod-db 로 지우기', 'openstack server show prod-db 로 정보 보기', 'openstack server list 에서 보기', 'openstack server event list prod-db 로 기록 보기'], 0,
         '잠긴 서버는 지우기·끄기·다시 굽기 같은 상태를 바꾸는 동작이 409 로 거절됩니다. 보기·목록·기록 읽기는 그대로 됩니다. 잠금은 잠근 사람이나 관리자가 풉니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    2: EX + '''openstack server list --long -c Name -c Properties

# Properties 에 env='prod' 가 있는 서버마다 태그를 단다
openstack server set --tag prod app2
openstack server set --tag prod app3
openstack server list --tags prod

# 속성(metadata)은 키=값이라 서버 안(메타데이터 서비스)에서도 읽히고, 태그는 이름표라 목록을 거르는 데(--tags, --not-tags) 쓴다''',
    3: EX + '''openstack server show app1 -c status -c flavor
openstack server event list app1

# Action 이 resize 인 줄의 Request ID 로 자세히 본다
openstack server event show app1 req-44b1310b-ea94-4cde-aa30-44cf29fe9249

# 요청 ID 와 message 칸의 값을 적는다
echo req-44b1310b-ea94-4cde-aa30-44cf29fe9249 > /tmp/resize_req.txt
echo Error > /tmp/resize_result.txt

# resize 는 비동기라 명령은 요청을 받기만 하고 끝난다. 실패하면 서버는 원래대로 남고 기록은 이벤트에만 있다
# 여기서는 cold_migrate 가 Error: 옮겨 갈 다른 계산 호스트가 없다(호스트 하나, 같은 호스트 resize 허용 안 함). 관리자는 이 요청 ID 로 로그를 찾는다''',
    5: '''openstack server show db-b -c status -c fault

# fault 의 message 를 옮겨 적는다
echo 'No valid host was found. There are not enough hosts available.' > /tmp/db-b_fault.txt

# 새 그룹을 만들고 두 서버를 지운 뒤 그 그룹에 넣어 다시 만든다
openstack server delete --wait db-a db-b
openstack server group create --policy soft-anti-affinity db-ha2
G=$(openstack server group show db-ha2 -f value -c id)
openstack server create --flavor m1.tiny --image cirros --network app-net --hint group=$G --wait db-a
openstack server create --flavor m1.tiny --image cirros --network app-net --hint group=$G --wait db-b
openstack server group show db-ha2 -c policy -c members

# anti-affinity 는 조건을 못 지키면 만들지 않는다(No valid host). 호스트가 적은 곳에서는 soft-anti-affinity 로 '되도록' 흩어 놓는다
# 그룹은 만든 뒤에 바꿀 수 없어 새 그룹을 만들고 서버를 다시 만든다''',
})

if __name__ == '__main__':
    preview(b)
