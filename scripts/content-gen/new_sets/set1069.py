import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from gen_pilot_sets import *
from os_lab import ospy, PY
# 세트 1069: OpenStack 단원 37(인스턴스) 실습 3 — 서버 상태 바꾸기(pause·suspend·shelve), rescue, 두 번째 NIC, 보안 그룹 교체, 소유 정보 달기. 1066 뒤에 둔다.
# 근거: 2026-12-07 Jiho "컨텐츠 보강, 실습 보강 작업 시작하자". OpenStack 실습 비율 13.5% → 29% 목표.
# 샌드박스 openstack(Nova 가짜 드라이버). 2026-12-07 클라우드 제어부에서 확인: pause→PAUSED, suspend→SUSPENDED, rescue→RESCUE, 각각 되돌리면 ACTIVE.
#   shelve → SHELVED_OFFLOADED(바로 내려감), unshelve → ACTIVE. 이 클라우드(쿼터를 DB 에서 세는 기본 방식)에서는 SHELVED_OFFLOADED 도
#   RAM·인스턴스 쿼터를 그대로 쓴다(limits 의 total_ram_used 가 줄지 않음). server add network·add port·add/remove security group·
#   set --description·--property 가 된다. 서버 스냅숏은 queued 에 멈춰 다루지 않는다.
# 비교한 세트: 355(상태와 기본 동작 퀴즈), 389(멈춘 인스턴스·rescue 퀴즈), 1060(만들기·끄기), 1066(잠금·태그·resize·rebuild·서버 그룹).

def sdk(code):
    src = 'import openstack\nc = openstack.connect()\n' + code
    assert "'" not in src
    return f"{PY} -c '{src}'"

b = SetBuilder(1069, 'OpenStack 서버 운영 손연습 2: 상황에 맞게 멈추기, 구조 모드로 고치기, 두 번째 네트워크 붙이기, 보안 그룹 바꾸기, 담당자 적어 두기',
               '서버를 지우지 않고 다루는 동작을 진짜 openstack 명령으로 합니다. 상황에 맞게 pause·suspend·shelve 를 고르고, 부팅이 안 되는 서버를 구조(rescue) 모드로 열었다 닫고, 백업망에 두 번째 NIC 를 붙이고, 보안 그룹을 바꿔 끼우고, 서버마다 담당 팀을 적어 둡니다.',
               'openstack', 'OpenStack', 37, 0, '🧰',
               [{"title": "서버 상태와 동작(pause·suspend·shelve·rescue)", "url": "https://docs.openstack.org/nova/latest/user/rescue.html"},
                {"title": "openstack server 명령", "url": "https://docs.openstack.org/python-openstackclient/latest/cli/command-objects/server.html"},
                {"title": "Nova 인스턴스 상태", "url": "https://docs.openstack.org/nova/latest/reference/vm-states.html"}], 1069)
b.use_case = '서버를 지우지 않고 멈추거나 구조 모드로 고치고, NIC·보안 그룹·담당 정보를 운영 중에 바꿀 수 있어요.'

NET = 'n = net("app-net", "10.20.0.0/24")\n'
def wait_all(names):
    return ('ss = [srv(x, n) for x in (' + ', '.join(f'"{x}"' for x in names) + ',)]\n'
            'for s in ss:\n    c.compute.wait_for_server(s, interval=0.5)\n')

# 1 상태 맞추기
b.nt('상황에 맞게 서버 멈추기',
     '서버 네 대를 상황에 맞게 멈춰야 합니다. 지우지는 않습니다.\n\n'
     '- `cache`: 몇 분 뒤 바로 이어서 써야 합니다. 메모리 내용을 그대로 둔 채 CPU 만 멈추세요(`PAUSED`).\n'
     '- `batch`: 오늘 밤까지 쉽니다. 메모리 내용을 디스크에 저장하고 멈추세요(`SUSPENDED`).\n'
     '- `old-report`: 몇 달 쓰지 않습니다. 하이퍼바이저에서 내려 보관하세요(`SHELVED_OFFLOADED`).\n'
     '- `api`: 그대로 둡니다(`ACTIVE`).',
     '`openstack server pause`, `openstack server suspend`, `openstack server shelve` 를 씁니다. 되돌릴 때는 각각 `unpause`, `resume`, `unshelve` 입니다. 상태가 바뀌는 데 몇 초 걸리니 `openstack server list` 로 확인합니다.',
     "openstack server pause cache\nopenstack server suspend batch\nopenstack server shelve old-report\n"
     "sleep 5; openstack server list -c Name -c Status\n\n"
     "# pause: 메모리에 둔 채 CPU 만 멈춘다(가장 빨리 돌아온다). suspend: 메모리를 디스크에 쓰고 멈춘다(노트북 최대 절전과 비슷)\n"
     "# shelve: 이미지로 보관하고 하이퍼바이저에서 내린다(SHELVED_OFFLOADED). 다시 쓰려면 unshelve 로 새로 올린다",
     ospy(NET + wait_all(['cache', 'batch', 'old-report', 'api'])),
     [chk('cache=PAUSED, batch=SUSPENDED, old-report=SHELVED_OFFLOADED, api=ACTIVE',
          '[ "$(openstack server list -f value -c Name -c Status | sort | tr "\\n" "|")" = "api ACTIVE|batch SUSPENDED|cache PAUSED|old-report SHELVED_OFFLOADED|" ]')])

# 2 rescue
b.nt('부팅이 안 되는 서버를 구조 모드로 열었다 닫기',
     '서버 `web1` 의 설정 파일이 깨져 부팅이 안 됩니다. 지우지 말고, **구조(rescue) 모드**로 다른 이미지(`rescue-img`)로 부팅해 디스크를 고치려 합니다.\n\n'
     '1. `web1` 을 구조용 이미지 `rescue-img` 로 구조 모드에 넣으세요(`RESCUE`). (채점은 상태와 작업 기록만 봅니다. 어떤 이미지로 부팅했는지는 기록에 남지 않습니다.)\n2. 고쳤다고 치고, 구조 모드를 끝내 원래대로(`ACTIVE`) 돌려놓으세요.',
     '`openstack server rescue --image 이미지 서버` 로 구조 모드에 들어가고 `openstack server unrescue 서버` 로 나옵니다. 각 단계가 끝났는지 `openstack server show 서버 -c status` 로 확인한 뒤 다음으로 갑니다. 기록은 `openstack server event list 서버` 에 남습니다.',
     "openstack server rescue --image rescue-img web1\n"
     "until [ \"$(openstack server show web1 -f value -c status)\" = RESCUE ]; do sleep 1; done\n"
     "openstack server unrescue web1\n"
     "until [ \"$(openstack server show web1 -f value -c status)\" = ACTIVE ]; do sleep 1; done\n"
     "openstack server event list web1\n\n"
     "# rescue 는 구조용 이미지로 부팅하고 원래 디스크를 두 번째 디스크로 붙여 준다. 그 안에서 원래 디스크를 마운트해 고친다\n"
     "# --image 를 빼면 서버를 만든 이미지로 부팅한다. 원래 디스크가 망가졌을 때를 대비해 구조용 이미지를 따로 둔다",
     'yes rescue | head -c 1048576 > /tmp/.r && ' + ospy(NET + 'c.image.create_image(name="rescue-img", filename="/tmp/.r", disk_format="raw", container_format="bare", wait=True)\n'
          'c.compute.wait_for_server(srv("web1", n), interval=0.5)\n') + ' && rm -f /tmp/.r',
     [chk('web1 이 ACTIVE 로 돌아왔고 rescue·unrescue 기록이 있다',
          '[ "$(openstack server show web1 -f value -c status)" = ACTIVE ] && '
          '[ "$(openstack server event list web1 -f value -c Action | grep -x "rescue\\|unrescue" | sort -u | tr "\\n" " ")" = "rescue unrescue " ]')])

# 3 두 번째 NIC
b.nt('백업망에 두 번째 네트워크 카드 붙이기',
     'DB 서버 `db1` 의 백업 트래픽을 서비스망과 나누려고 합니다. 백업망 `backup-net`(서브넷 `backup-sub`, `10.40.0.0/24`)에 `db1` 의 **두 번째 NIC** 를 붙이되, 백업 서버 설정에 맞춰 주소는 `10.40.0.10` 이어야 합니다. 원래 서비스망(`app-net`) 주소는 그대로 둡니다.',
     '주소를 정해야 하니 먼저 `openstack port create --network backup-net --fixed-ip subnet=backup-sub,ip-address=10.40.0.10 포트이름` 으로 포트를 만들고, `openstack server add port db1 포트이름` 으로 붙입니다. 주소가 상관없다면 `openstack server add network db1 backup-net` 도 됩니다.',
     "openstack port create --network backup-net --fixed-ip subnet=backup-sub,ip-address=10.40.0.10 db1-backup\n"
     "openstack server add port db1 db1-backup\n"
     "sleep 3; openstack server show db1 -c addresses\n\n"
     "# 서버를 끄지 않고 NIC 를 더하거나(add port/network) 뺄(remove port/network) 수 있다. 서버 안에서는 새 장치(eth1)에 주소를 잡아야 쓴다\n"
     "# 포트를 먼저 만들면 주소·보안 그룹을 정해 둘 수 있다",
     ospy(NET + 'b = net("backup-net", "10.40.0.0/24")\n' + 'c.compute.wait_for_server(srv("db1", n), interval=0.5)\n'),
     [chk('db1 이 app-net 주소를 유지하고 backup-net 10.40.0.10 을 갖는다',
          sdk('s = c.compute.get_server(c.compute.find_server("db1").id)\n'
              'a = {k: [x["addr"] for x in v] for k, v in s.addresses.items()}\n'
              'print("ok" if sorted(a) == ["app-net", "backup-net"] and a["backup-net"] == ["10.40.0.10"] and len(a["app-net"]) == 1 else "no")\n') + ' | grep -qx ok')])

# 4 보안 그룹 교체
b.nt('서버의 보안 그룹 바꿔 끼우기',
     '서버 `web2` 는 만들 때 보안 그룹을 고르지 않아 `default` 만 붙어 있습니다. 웹 서버용 보안 그룹 `web-sg` 가 이미 있습니다.\n\n'
     '서버를 다시 만들지 말고, `web2` 의 보안 그룹을 **`web-sg` 하나만** 붙은 상태로 바꾸세요.',
     '`openstack server add security group web2 web-sg` 로 붙이고 `openstack server remove security group web2 default` 로 뗍니다. 보안 그룹은 서버의 모든 포트에 함께 바뀝니다.',
     "openstack server add security group web2 web-sg\nopenstack server remove security group web2 default\n"
     "openstack server show web2 -c security_groups\nopenstack port list --server web2 -c ID -c 'Security Groups'\n\n"
     "# 보안 그룹은 실제로는 포트에 붙는다. server add/remove security group 은 서버의 모든 포트를 한꺼번에 바꾼다\n"
     "# 포트마다 다르게 하려면 openstack port set --security-group / --no-security-group 을 쓴다",
     ospy(NET + 'c.network.create_security_group(name="web-sg")\n' + 'c.compute.wait_for_server(srv("web2", n), interval=0.5)\n'),
     [chk('web2 의 포트에 web-sg 하나만 붙어 있다',
          sdk('s = c.compute.find_server("web2")\n'
              'g = c.network.find_security_group("web-sg")\n'
              'ps = list(c.network.ports(device_id=s.id))\n'
              'print("ok" if ps and all(p.security_group_ids == [g.id] for p in ps) else "no")\n') + ' | grep -qx ok')])

# 5 담당자
OWN = "printf 'api team-front\\nbatch team-data\\nworker team-data\\n' > /root/owners.txt"
b.nt('서버마다 담당 팀과 설명 적어 두기',
     '새벽에 장애가 나면 누구에게 연락할지 서버만 보고 알 수 있게 하려 합니다. `/root/owners.txt` 에 `서버 담당팀` 목록이 있습니다.\n\n'
     '목록의 서버마다 속성 `owner=담당팀` 을 달고, 설명(description)을 `owner: 담당팀` 으로 적으세요. 목록에 없는 서버(`legacy`)는 건드리지 않습니다.',
     '`openstack server set --property owner=팀 --description "owner: 팀" 서버` 로 한 번에 적습니다. 목록 파일을 `while read s t` 로 한 줄씩 읽어 돌리면 됩니다. 확인은 `openstack server show 서버 -c properties -c description`.',
     "while read s t; do openstack server set --property owner=$t --description \"owner: $t\" $s; done < /root/owners.txt\n"
     "openstack server list --long -c Name -c Properties\n\n"
     "# 속성(metadata)은 키=값이라 스크립트로 거르기 좋고, 설명은 사람이 읽는 한 줄이다\n"
     "# 속성은 서버 안에서도 메타데이터 서비스로 읽힌다. 비밀은 넣지 않는다",
     OWN + ' && ' + ospy(NET + wait_all(['api', 'batch', 'worker', 'legacy'])),
     [chk('목록의 서버에만 owner 속성과 설명이 맞게 있다',
          sdk('want = {"api": "team-front", "batch": "team-data", "worker": "team-data"}\n'
              'r = []\n'
              'for s in c.compute.servers(details=True):\n'
              '    t = want.get(s.name)\n'
              '    if t:\n'
              '        r.append((s.metadata or {}).get("owner") == t and s.description == "owner: " + t)\n'
              '    else:\n'
              '        r.append(not (s.metadata or {}).get("owner") and not s.description)\n'
              'print("ok" if len(r) == 4 and all(r) else "no")\n') + ' | grep -qx ok')])

b.choice('shelve 하면 쿼터가 돌아올까',
         '이 실습 클라우드에서 `openstack server shelve` 로 서버를 `SHELVED_OFFLOADED` 로 내렸는데, `openstack limits show --absolute` 의 `total_ram_used` 가 그대로입니다. 맞는 설명은?',
         'Nova 가 쿼터 사용량을 어디서 세는지에 달려 있습니다.',
         ['쿼터를 Nova DB 의 인스턴스로 세는 기본 설정에서는 내린 서버도 RAM·vCPU 를 계속 쓴 것으로 센다', 'shelve 가 실패해서 서버가 아직 하이퍼바이저에 있다', 'limits 값은 하루에 한 번만 갱신된다', 'SHELVED_OFFLOADED 서버는 쿼터를 두 배로 쓴다'], 0,
         '내린 서버는 계산 호스트의 자원은 비우지만, 쿼터 집계는 따로입니다. Nova 는 기본적으로 쿼터 사용량을 자기 DB 의 인스턴스로 세서, 하이퍼바이저에서 내린 SHELVED_OFFLOADED 서버도 vCPU·RAM 을 쓴 것으로 칩니다. Placement 로 세도록(count_usage_from_placement) 바꾸면 내린 서버의 vCPU·RAM 은 빠집니다. 어느 쪽이든 인스턴스 수는 남습니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import plain
plain(b, {
    2: '''openstack server rescue --image rescue-img web1
sleep 3
openstack server show web1 -c status

# RESCUE 가 보이면 끝낸다. 아직이면 몇 초 뒤 다시 본다
openstack server unrescue web1
sleep 3
openstack server show web1 -c status
openstack server event list web1

# rescue 는 구조용 이미지로 부팅하고 원래 디스크를 두 번째 디스크로 붙여 준다. 그 안에서 원래 디스크를 마운트해 고친다
# --image 를 빼면 서버를 만든 이미지로 부팅한다. 원래 디스크가 망가졌을 때를 대비해 구조용 이미지를 따로 둔다''',
})

if __name__ == '__main__':
    preview(b)
