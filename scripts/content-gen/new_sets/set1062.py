import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from gen_pilot_sets import *
from os_lab import ospy
# 세트 1062: OpenStack 단원 40(인증과 운영) 첫 실습 — 퀴즈 362(openstack 명령과 문제 살펴보기) 바로 뒤, 387 앞에 둔다.
# 근거: OpenStack 분야에 진짜 CLI 실습이 없었다(gap_openstack.md). 공유 미니 클라우드 조각 4 (docs/specs/spec_openstack_lab.md).
# 샌드박스 openstack: 문제마다 새 프로젝트. 학습자 쿼터 instances 5, cores 5, RAM 2560MB (m1.tiny 512, m1.small 1024).
#   2026-12-04 로컬 제어부에서 확인: RAM 을 넘기면 "Quota exceeded for ram: Requested 1024, but already used 2048 of 2560 ram"(403).
#   학습자가 외부 네트워크 public 에 서버를 바로 붙이면 BUILD 뒤 ERROR, fault 는 "Build of instance … aborted: Failed to allocate the network(s), not rescheduling."
#   limits show --absolute 의 값 이름은 max_total_ram_size·total_ram_used (-f value).
# 비교한 세트: 362(인증 정보·로그·읽는 순서 퀴즈), 389(Nova 장애 해석 퀴즈), 585(서버 ERROR·쿼터 초과 상황집, 샘플 읽기).
#   585 는 현장 출력을 읽기만 했다. 여기서는 같은 오류를 내 프로젝트에서 직접 만나 풀어 본다.

b = SetBuilder(1062, 'OpenStack 쿼터와 오류 손연습: 남은 자원 계산하기, 쿼터에 막힌 서버 만들기, ERROR 서버의 원인 읽고 다시 만들기',
               '서버가 만들어지지 않을 때 가장 먼저 보는 두 가지, 쿼터와 서버의 오류 내용(fault)을 진짜 openstack 명령으로 읽고 풉니다. 터미널마다 나만의 OpenStack 프로젝트가 주어집니다. 서버는 실제로 부팅하지 않지만 쿼터 계산과 오류 메시지는 실제 OpenStack 과 같습니다.',
               'openstack', 'OpenStack', 40, 0, '🚧',
               [{"title": "openstack limits·quota 명령", "url": "https://docs.openstack.org/python-openstackclient/latest/cli/command-objects/quota.html"},
                {"title": "Nova 서버 문제 해결", "url": "https://docs.openstack.org/nova/latest/admin/support-compute.html"}], 1062)
b.use_case = '서버 생성이 쿼터 초과나 ERROR 로 실패할 때, 남은 자원과 fault 를 읽어 원인을 찾고 정리한 뒤 다시 만들 수 있어요.'

# 1
b.nt('남은 자원 계산하기',
     '이 프로젝트에 서버를 더 만들 수 있는지 알아보려 합니다. 프로젝트의 RAM 상한에서 지금 쓰고 있는 RAM 을 뺀, 더 쓸 수 있는 RAM 이 몇 MB 인지 `/tmp/ram_left.txt` 에 숫자만 적으세요.',
     '`openstack limits show --absolute` 는 프로젝트의 상한(`max_total_…`)과 지금 쓰는 양(`total_…_used`)을 함께 보여 줍니다. RAM 에 해당하는 두 값을 찾아 빼세요.',
     "openstack limits show --absolute\nmax=$(openstack limits show --absolute -f value | awk '$1==\"max_total_ram_size\"{print $2}')\nused=$(openstack limits show --absolute -f value | awk '$1==\"total_ram_used\"{print $2}')\necho $((max - used)) > /tmp/ram_left.txt\ncat /tmp/ram_left.txt\n\n# openstack quota show --usage 로도 상한과 쓰는 양을 함께 볼 수 있다(서비스별 표). Nova 쪽만 한 번에 보려면 limits show --absolute 가 간단하다\n# 남은 RAM 을 m1.small(1024MB) 로 나누면 그 플레이버로 몇 대 더 만들 수 있는지 나온다(vCPU·인스턴스 수 상한도 함께 본다)",
     ospy('import random\n'
          'n = net("app-net", "10.50.0.0/24")\n'
          'for i in range(random.randint(1, 2)):\n'
          '    c.compute.wait_for_server(srv("svc%d" % (i + 1), n, flavor=random.choice(["m1.tiny", "m1.small"])), interval=0.5)\n'),
     [chk('적은 값이 남은 RAM 과 같다', 'l=$(openstack limits show --absolute -f value) && max=$(echo "$l" | awk \'$1=="max_total_ram_size"{print $2}\') && used=$(echo "$l" | awk \'$1=="total_ram_used"{print $2}\') && [ -n "$max" ] && [ -n "$used" ] && [ "$(tr -d " \\n" < /tmp/ram_left.txt)" = "$((max - used))" ]')])

# 2
b.nt('쿼터에 막힌 서버 만들기',
     '네트워크 `app-net` 에 플레이버 `m1.small`, 이미지 `cirros` 로 서버 `batch1` 을 만들어야 합니다. 만들다 오류가 나면 메시지를 읽고 원인을 해결한 뒤 다시 만드세요. 운영 중인 서버 `prod-api` 는 지우면 안 되고, 꺼진(SHUTOFF) 채 남아 있는 시험용 서버는 지워도 됩니다.',
     '"Quota exceeded for ram" 은 새 서버까지 더하면 프로젝트의 RAM 상한을 넘는다는 뜻입니다. `openstack server list` 로 서버와 상태를 보고, 필요 없는 서버는 `openstack server delete 이름` 으로 지웁니다. `--wait` 을 붙이면 다 지워질 때까지 기다립니다.',
     "openstack server create --flavor m1.small --image cirros --network app-net batch1   # Quota exceeded for ram\nopenstack limits show --absolute | grep -i ram\nopenstack server list\nopenstack server delete --wait old-test\nopenstack server create --flavor m1.small --image cirros --network app-net --wait batch1\nopenstack server list\n\n# 꺼진 서버도 플레이버만큼 vCPU·RAM 쿼터를 계속 차지한다. 쿼터를 돌려받으려면 필요 없는 서버를 지우거나, 관리자에게 쿼터를 늘려 달라고 요청한다",
     ospy('n = net("app-net", "10.60.0.0/24")\n'
          'p = srv("prod-api", n, flavor="m1.small")\n'
          'o = srv("old-test", n, flavor="m1.small", wait=True)\n'
          'c.compute.stop_server(o)\n'
          'c.compute.wait_for_server(o, status="SHUTOFF", interval=0.5)\n'
          'c.compute.wait_for_server(p, interval=0.5)\n'),
     [chk('batch1 이 m1.small 로 ACTIVE 다', 'openstack server list -f value -c Name -c Status -c Flavor | grep -qx "batch1 ACTIVE m1.small"'),
      chk('prod-api 가 그대로 켜져 있다', 'openstack server list -f value -c Name -c Status -c Flavor | grep -qx "prod-api ACTIVE m1.small"')])

# 3
b.nt('ERROR 서버의 원인 읽고 다시 만들기',
     '누군가 외부 네트워크 `public` 에 바로 붙여 만든 서버 `api2` 가 `ERROR` 상태입니다. 먼저 `api2` 의 오류 내용(fault)에서 `message` 값을 `/tmp/api2_fault.txt` 에 저장하세요. 그다음 `api2` 를 지우고, 같은 이름·플레이버(`m1.tiny`)·이미지(`cirros`)로 이 프로젝트의 네트워크 `app-net` 에 다시 만들어 `ACTIVE` 로 만드세요.',
     '`openstack server show 이름` 의 `fault` 항목에 실패 이유가 남습니다. 값만 보려면 `-f value -c fault` 를 쓰고, 그 안의 message 부분을 파일로 옮기세요. 외부(provider) 네트워크에 서버를 바로 붙일 수 있는지는 그 네트워크의 권한에 달려 있습니다.',
     "openstack server show api2 -f value -c status -c fault\nopenstack server show api2 -f json | jq -r .fault.message > /tmp/api2_fault.txt\ncat /tmp/api2_fault.txt\nopenstack server delete --wait api2\nopenstack server create --flavor m1.tiny --image cirros --network app-net --wait api2\nopenstack server list\n\n# Failed to allocate the network(s): 서버의 포트를 만들지 못했다. 학습자 프로젝트는 공유되지 않은 외부 네트워크에 포트를 만들 수 없다\n# 바깥 접속이 필요하면 내 네트워크에 붙이고 라우터·플로팅 IP 를 쓴다. ERROR 서버는 고쳐지지 않으니 원인을 기록하고 지운 뒤 다시 만든다",
     ospy('n = net("app-net", "10.70.0.0/24")\n'
          's = srv("api2", c.network.find_network("public"))\n'
          'c.compute.wait_for_server(s, status="ERROR", failures=[], interval=0.5, wait=60)\n'),
     [chk('저장한 오류 내용이 맞다', 'grep -q "Failed to allocate the network" /tmp/api2_fault.txt'),
      chk('api2 하나가 app-net 에서 m1.tiny 로 ACTIVE 다', '[ "$(openstack server list -f json | jq -r \'[.[] | select(.Name == "api2")] | if length == 1 then .[0] | "\\(.Status) \\(.Networks | keys | join(",")) \\(.Flavor)" else "count=\\(length)" end\')" = "ACTIVE app-net m1.tiny" ]')])

b.choice('꺼 둔 서버와 쿼터',
         '쿼터가 꽉 차서 서버를 더 만들 수 없습니다. 프로젝트에는 오래전에 정지(stop)해 둔 SHUTOFF 서버가 여러 대 있습니다. 이 서버들에 대한 설명으로 맞는 것은?',
         '정지한 서버가 플레이버를 놓아주는지 생각해 보세요.',
         ['꺼져 있어도 플레이버의 vCPU·RAM 만큼 쿼터를 계속 차지한다', '정지하면 쿼터에서 빠졌다가, 다시 켤 때 그 시점의 사용량으로 다시 계산된다', '꺼진 서버는 인스턴스 수 쿼터만 쓰고, vCPU·RAM 쿼터는 켜진 서버만 쓴다', '꺼진 지 하루가 지나면 Nova 가 자동으로 지우고 쿼터를 돌려준다'], 0,
         '정지(SHUTOFF)는 하이퍼바이저에서 서버를 끌 뿐 자원 예약은 그대로라, 인스턴스 수·vCPU·RAM 쿼터를 계속 씁니다. 쿼터를 돌려받으려면 필요 없는 서버를 지우거나 쿼터를 늘려야 합니다. Nova 는 꺼진 서버를 저절로 지우지 않습니다.')

b.fill('ERROR 서버의 실패 이유만 보기',
       '서버 `api2` 가 왜 ERROR 가 됐는지, 그 이유가 담긴 항목만 값으로 보려 합니다. 빈칸을 고르세요.',
       '값만 내는 출력 형식과, 실패 이유가 남는 항목의 이름입니다.',
       'openstack server show api2 -f {0} -c {1}',
       ['value', 'table', 'fault', 'status'], [0, 2],
       '`-f value -c fault` 는 실패 코드·시각·메시지만 보여 줍니다. `-c status` 는 ERROR 라는 상태만 알려 줄 뿐 이유는 없습니다. `-f table` 은 표 테두리와 머리글이 붙습니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    1: EX + '''openstack limits show --absolute

# max_total_ram_size 2560 에서 total_ram_used 1024 을 뺀다
echo $((2560 - 1024)) > /tmp/ram_left.txt
cat /tmp/ram_left.txt

# openstack quota show --usage 로도 상한과 쓰는 양을 함께 볼 수 있다(서비스별 표). Nova 쪽만 한 번에 보려면 limits show --absolute 가 간단하다
# 남은 RAM 을 m1.small(1024MB) 로 나누면 그 플레이버로 몇 대 더 만들 수 있는지 나온다(vCPU·인스턴스 수 상한도 함께 본다)''',
})

if __name__ == '__main__':
    preview(b)
