import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from gen_pilot_sets import *
from os_lab import ospy
# 세트 1060: OpenStack 단원 37(인스턴스) 첫 실습 — 퀴즈 356(서버를 만들 때 고르는 것들) 바로 뒤, 384 앞에 둔다.
# 근거: OpenStack 분야에 진짜 CLI 실습이 하나도 없었다(gap_openstack.md). 공유 미니 클라우드 조각 4 (docs/specs/spec_openstack_lab.md).
# 샌드박스 openstack: 문제마다 새 프로젝트(학습자 권한). 플레이버 m1.tiny(512MB)·m1.small(1024MB), 이미지 cirros, 외부 네트워크 public 은 고정.
#   서버는 가짜 하이퍼바이저라 부팅하지 않지만 API·상태 변화(BUILD→ACTIVE, stop→SHUTOFF)는 진짜다. 2026-12-04 로컬 제어부에서 확인:
#   --network 없이 만들면 네트워크가 public 뿐일 때 "Unable to automatically allocate a network", 둘 이상이면 "Multiple possible networks found"(409).
#   keypair create 의 개인 키 파일은 컨테이너 umask 때문에 666 으로 생긴다 → 권한 600 을 손으로 맞추는 연습.
# 채점은 15초 안(체크 전체가 한 번에 돈다)에 끝나야 해 openstack 호출을 문제당 2~3번으로 줄였다(한 번 약 1.6초).
# 비교한 세트: 356(플레이버·이미지·키페어·보안 그룹 퀴즈), 607(openrc·REST, 샘플 읽기), 585(서버 ERROR 상황집, 샘플 읽기).

PUBKEY = ("/opt/osc/bin/python -c 'from cryptography.hazmat.primitives import serialization as s; "
          "d = open(\"/root/.ssh/lab-key.pem\", \"rb\").read(); k = s.load_ssh_private_key(d, None) if b\"OPENSSH\" in d else s.load_pem_private_key(d, None); "
          "print(k.public_key().public_bytes(s.Encoding.OpenSSH, s.PublicFormat.OpenSSH).decode())'")

b = SetBuilder(1060, 'OpenStack 서버 손연습: 키페어 만들기, 플레이버 골라 서버 만들기, 서버 끄기와 필요한 값만 뽑기',
               '앞 퀴즈에서 본 플레이버·이미지·키페어를 진짜 openstack 명령으로 다룹니다. 터미널마다 나만의 OpenStack 프로젝트가 하나 주어집니다. 서버는 실습용 가짜 하이퍼바이저에서 돌아 실제로 부팅하지는 않지만, 명령과 상태 변화는 실제 OpenStack 과 같습니다.',
               'openstack', 'OpenStack', 37, 0, '🖥️',
               [{"title": "openstack server 명령", "url": "https://docs.openstack.org/python-openstackclient/latest/cli/command-objects/server.html"},
                {"title": "openstack keypair 명령", "url": "https://docs.openstack.org/python-openstackclient/latest/cli/command-objects/keypair.html"}], 1060)
b.use_case = '새 프로젝트에서 처음 서버를 띄울 때, 플레이버·이미지·네트워크·키를 골라 만들고 상태와 ID 를 명령으로 확인할 수 있어요.'

# 1
b.nt('키페어 만들고 개인 키 지키기',
     '서버에 SSH 로 들어갈 키페어가 필요합니다. 이름이 `lab-key` 인 키페어를 OpenStack 에 만들고, 만들 때 한 번만 받을 수 있는 개인 키를 `/root/.ssh/lab-key.pem` 에 저장하세요. 개인 키는 나만 읽고 쓸 수 있게 권한을 600 으로 맞춥니다.',
     '`openstack keypair create 이름` 은 새 키 쌍을 만들고 개인 키를 화면(표준 출력)으로 한 번만 보여 줍니다. 그 출력을 파일로 보내세요. `/root/.ssh` 디렉터리가 없으면 먼저 만듭니다. 권한은 `ls -l` 로 확인합니다.',
     "mkdir -p /root/.ssh\nopenstack keypair create lab-key > /root/.ssh/lab-key.pem\nchmod 600 /root/.ssh/lab-key.pem\nopenstack keypair list\nls -l /root/.ssh/lab-key.pem\n\n# OpenStack 은 공개 키만 보관한다. 개인 키를 잃으면 다시 받을 수 없어 키페어를 새로 만들어야 한다\n# 이미 가진 키를 쓰려면 openstack keypair create --public-key ~/.ssh/id_ed25519.pub 이름 처럼 공개 키만 올린다",
     'rm -rf /root/.ssh',
     [chk('키페어 lab-key 가 있다', 'openstack keypair list -f value -c Name | grep -qx lab-key'),
      chk('저장한 개인 키가 그 키페어의 짝이다', f'[ -s /root/.ssh/lab-key.pem ] && [ "$({PUBKEY} 2>/dev/null | cut -d" " -f1,2)" = "$(openstack keypair show lab-key --public-key | cut -d" " -f1,2)" ]'),
      chk('개인 키 권한이 600 이다', '[ "$(stat -c %a /root/.ssh/lab-key.pem)" = 600 ]')])

# 2
b.nt('플레이버·이미지·네트워크·키 골라 서버 만들기',
     '네트워크 `app-net` 에 서버 `web1` 을 만드세요. 플레이버는 이 클라우드에서 메모리(RAM)가 가장 작은 것, 이미지는 `cirros`, 키페어는 미리 만들어 둔 `ops-key` 를 씁니다. 서버가 `ACTIVE` 가 되면 끝입니다.',
     '`openstack flavor list` 의 RAM 열을 보고 플레이버를 고르세요. `openstack server create` 에 `--flavor`, `--image`, `--network`, `--key-name` 을 주고 마지막에 서버 이름을 씁니다. `--wait` 을 붙이면 ACTIVE 가 될 때까지 기다립니다.',
     "openstack flavor list\nopenstack image list\nopenstack network list\nopenstack server create --flavor m1.tiny --image cirros --network app-net --key-name ops-key --wait web1\nopenstack server list\n\n# --network 를 빼면 쓸 수 있는 네트워크가 둘 이상일 때 'Multiple possible networks found' 로 거절된다\n# 키페어는 만들 때만 넣을 수 있다. 나중에 바꾸려면 서버를 다시 만들거나 rebuild 해야 한다",
     ospy('net("app-net", "10.20.0.0/24")\nc.compute.create_keypair(name="ops-key")\n'),
     [chk('web1 이 app-net 에서 ACTIVE 다', 'openstack server show web1 -f json | jq -e \'.status == "ACTIVE" and (.addresses | has("app-net"))\' >/dev/null'),
      chk('플레이버·이미지·키페어가 맞다', 'openstack server show web1 -f json | jq -e \'.flavor.name == "m1.tiny" and (.image | startswith("cirros ")) and .key_name == "ops-key"\' >/dev/null')])

# 3
b.nt('서버 끄기와 필요한 값만 뽑기',
     '점검 때문에 서버 `app1` 을 꺼야 합니다. `app1` 을 정지해 상태를 `SHUTOFF` 로 만들고, 작업 기록에 남길 `app1` 의 ID 만(표 테두리·머리글 없이 값 한 줄) `/tmp/app1_id.txt` 에 저장하세요. 같은 프로젝트의 `app2` 는 켜 둔 채로 둡니다.',
     '`openstack server stop 이름` 은 정지를 요청만 하고 바로 돌아옵니다. 상태는 `openstack server show 이름` 으로 다시 봅니다. 표 대신 값만 받으려면 `-f value` 와 `-c 열이름` 을 함께 씁니다.',
     "openstack server stop app1\nuntil [ \"$(openstack server show app1 -f value -c status)\" = SHUTOFF ]; do sleep 1; done\nopenstack server show app1 -f value -c id > /tmp/app1_id.txt\ncat /tmp/app1_id.txt\nopenstack server list\n\n# -f value 는 값만, -f json 은 jq 로 고르기 좋은 형식이다. 스크립트에서는 이름보다 ID 를 쓰면 같은 이름이 둘일 때도 헷갈리지 않는다",
     ospy('n = net("app-net", "10.20.0.0/24")\na2 = srv("app2", n)\nsrv("app1", n, wait=True)\nc.compute.wait_for_server(a2, interval=0.5)\n'),
     [chk('app1 은 SHUTOFF, app2 는 ACTIVE 다', '[ "$(openstack server list -f value -c Name -c Status | sort | tr "\\n" " ")" = "app1 SHUTOFF app2 ACTIVE " ]'),
      chk('저장한 ID 가 app1 의 ID 다', '[ "$(cat /tmp/app1_id.txt)" = "$(openstack server show app1 -f value -c id)" ]')])

b.choice('네트워크를 고르지 않고 서버를 만들었을 때',
         '`openstack server create --flavor m1.tiny --image cirros web2` 를 실행했더니 `Multiple possible networks found, use a Network ID to be more specific.` 이 나왔습니다. 가장 알맞은 조치는?',
         '오류 메시지가 무엇을 더 구체적으로 정하라고 하는지 보세요.',
         ['`--network` 로 서버를 붙일 네트워크를 지정해 다시 만든다', '`--flavor` 를 메모리가 더 큰 m1.small 로 바꿔 다시 만든다', '`--key-name` 으로 접속할 키페어를 지정해 다시 만든다', '`openstack image set --public cirros` 로 이미지를 공개한 뒤 다시 만든다'], 0,
         '프로젝트에서 쓸 수 있는 네트워크가 둘 이상이면 Nova 는 어디에 붙일지 스스로 고르지 않습니다. `--network 이름(또는 ID)` 으로 정해 주면 됩니다. 쓸 수 있는 네트워크가 하나도 없으면 "Unable to automatically allocate a network" 가 나오고, 이때는 네트워크와 서브넷부터 만들어야 합니다.')

b.fill('서버 이름만 한 줄에 하나씩 뽑기',
       '서버 이름 목록을 다른 명령에 넘기려 합니다. 표 테두리와 머리글 없이 이름만 한 줄에 하나씩 나오게 빈칸을 고르세요.',
       '값만 내는 출력 형식과, 고를 열의 이름을 떠올려 보세요.',
       'openstack server list -f {0} -c {1}',
       ['value', 'table', 'Name', 'Status'], [0, 2],
       '`-f value` 는 테두리·머리글 없이 값만 내고, `-c Name` 은 그 열만 고릅니다. `-f table` 은 기본 표 형식이고, `-c Status` 는 이름이 아니라 상태를 뽑습니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    3: '''openstack server stop app1
sleep 3
openstack server list

# app1 이 SHUTOFF 가 되었으면 ID 만 뽑아 적는다
openstack server show app1 -f value -c id > /tmp/app1_id.txt
cat /tmp/app1_id.txt

# -f value 는 값만, -f json 은 jq 로 고르기 좋은 형식이다. 스크립트에서는 이름보다 ID 를 쓰면 같은 이름이 둘일 때도 헷갈리지 않는다''',
})

if __name__ == '__main__':
    preview(b)
