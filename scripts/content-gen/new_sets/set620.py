import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 620: Octavia·QoS·라우터 HA 개요. 명세: docs/specs/spec_gap_set620.md
# 샌드박스 linux(OpenStack 없음). 목록 출력은 샘플로 읽고 명령은 파일에 적는다.

S120 = """rm -f /tmp/*.txt /tmp/*.log
cat > /tmp/members.log <<'EOF'
+------------+--------------+------------------+---------------------+
| name       | address      | provisioning_status | operating_status |
+------------+--------------+------------------+---------------------+
| web-a      | 192.0.2.11   | ACTIVE           | ONLINE              |
| web-b      | 192.0.2.12   | ACTIVE           | ERROR               |
| web-c      | 192.0.2.13   | ACTIVE           | ONLINE              |
| web-d      | 192.0.2.14   | ACTIVE           | NO_MONITOR          |
+------------+--------------+------------------+---------------------+
EOF
cat > /tmp/qos.log <<'EOF'
+----------------+--------------------+-----------+----------+
| ID             | Type               | Max Kbps  | Direction|
+----------------+--------------------+-----------+----------+
| 5f1e0000       | bandwidth_limit    | 50000     | egress   |
+----------------+--------------------+-----------+----------+
EOF
true"""

b = SetBuilder(620, 'Octavia·QoS·라우터 HA 개요: 로드밸런서 구조, 헬스 모니터, 대역 제한, 라우터 이중화',
               'OpenStack 네트워크에는 로드밸런서(Octavia), 포트 단위 속도 제한(QoS), 라우터 이중화(HA) 같은 운영 기능이 있습니다. 멤버 목록에서 상태가 나쁜 멤버를 가려내고, 헬스 모니터와 QoS 규칙 생성 명령을 적고, QoS 출력의 단위를 환산하고, 로드밸런서의 객체 계층과 앰퍼러 방식, 라우터 HA 의 동작을 정리하는 개요 세트입니다. 샌드박스에는 OpenStack 이 없어 샘플로 읽고 명령은 파일에 적습니다.',
               'linux', 'OpenStack', 38, 880, '⚖️',
               [{"title": "Octavia 개요", "url": "https://docs.openstack.org/octavia/latest/reference/introduction.html"}, {"title": "Neutron QoS", "url": "https://docs.openstack.org/neutron/latest/admin/config-qos.html"}], 20)
b.use_case = '로드밸런서 멤버가 빠지거나 대역 제한·라우터 이중화가 필요할 때, Octavia·QoS·라우터 HA 출력을 읽고 설정 명령을 쓸 수 있어요.'

b.nt('상태가 나쁜 멤버', '`/tmp/members.log` 는 `openstack loadbalancer member list` 의 출력입니다. `operating_status` 가 **`ONLINE` 이 아닌**(오류이거나 상태를 감시하지 않는) 멤버는 점검 대상입니다. 그 **이름**을 이름순으로 한 줄에 하나씩 `/tmp/bad_members.txt` 에 저장하세요. (이름만)',
     '표의 구분선과 제목 줄을 제외하고 마지막 칸을 보세요. 칸 구분자는 `|` 입니다.',
     "cat /tmp/members.log\nawk -F'|' 'NR>3 && $5 !~ /ONLINE/ && NF>4 {gsub(/ /,\"\",$2); print $2}' /tmp/members.log | sort > /tmp/bad_members.txt\ncat /tmp/bad_members.txt\n\n# web-b 는 ERROR(헬스 체크 실패), web-d 는 NO_MONITOR(헬스 모니터가 없어 상태를 모름)다. NO_MONITOR 는 문제가 아니지만 장애를 감지하지 못한다는 뜻이다",
     S120, [chk('목록이 맞다', '[ "$(tr "\\n" " " < /tmp/bad_members.txt | xargs)" = "web-b web-d" ]')])
b.nt('헬스 모니터 만들기', '풀 `pool1` 의 멤버를 **HTTP 로 5초마다 확인하고, 응답 대기 3초, 연속 3번 성공하면 정상(ONLINE), 연속 3번 실패하면 제외(DOWN)**하는 헬스 모니터를 만드는 `openstack` 명령 한 줄을 `/tmp/hm.txt` 에 적으세요. (실행하지 않습니다)',
     '`loadbalancer healthmonitor create` 에 확인 주기, 제한 시간, 성공·실패 재시도 횟수, 종류 옵션이 있고 마지막에 풀 이름을 줍니다. 옵션 이름은 `-h` 로 확인하세요.',
     "echo 'openstack loadbalancer healthmonitor create --delay 5 --timeout 3 --max-retries 3 --max-retries-down 3 --type HTTP pool1' > /tmp/hm.txt\ncat /tmp/hm.txt\n\n# --max-retries 는 성공 횟수(ONLINE 전환), --max-retries-down 은 실패 횟수(기본 3)다. 모니터가 없으면 멤버 상태는 NO_MONITOR 로 남아 죽은 서버에도 트래픽이 간다. HTTP 모니터는 --url-path 로 확인 경로를 정할 수 있다",
     S120, joined('/tmp/hm.txt', [chk('헬스 모니터 생성 명령이다', 'grep -Eq "^[[:space:]]*(sudo )?openstack loadbalancer healthmonitor create( |$)" /tmp/hm.txt'), chk('주기 5초', 'grep -Eq -- "--delay[ =]5( |$)" /tmp/hm.txt'), chk('제한 시간 3초', 'grep -Eq -- "--timeout[ =]3( |$)" /tmp/hm.txt'), chk('성공 3회', 'grep -Eq -- "--max-retries[ =]3( |$)" /tmp/hm.txt'), chk('실패 3회', 'grep -Eq -- "--max-retries-down[ =]3( |$)" /tmp/hm.txt'), chk('HTTP 종류', 'grep -Eq -- "--type[ =]HTTP( |$)" /tmp/hm.txt'), chk('pool1 대상', 'grep -Eq "(^|[[:space:]])pool1([[:space:]]|$)" /tmp/hm.txt'), chk('주석이 아닌 명령이 한 줄이다', '[ "$(grep -cvE "^[[:space:]]*(#|$)" /tmp/hm.txt)" = 1 ]')]))
b.nt('QoS 속도 환산', '`/tmp/qos.log` 는 `openstack network qos rule list` 의 출력입니다. `Max Kbps` 는 킬로비트/초 단위의 상한입니다. 이 규칙의 **상한을 Mbit/s 로 환산**한 값(1000 kbps = 1 Mbit/s)을 정수로 `/tmp/mbps.txt` 에 저장하세요.',
     '`bandwidth_limit` 줄의 `Max Kbps` 칸을 1000 으로 나눕니다.',
     "grep bandwidth_limit /tmp/qos.log | awk -F'|' '{gsub(/ /,\"\",$4); print $4/1000}' > /tmp/mbps.txt\ncat /tmp/mbps.txt\n\n# 50000 kbps = 50 Mbit/s 다. egress 는 VM 에서 나가는 방향의 제한이다",
     S120, [chk('저장한 값이 맞다', '[ "$(tr -d " \\n" < /tmp/mbps.txt)" = 50 ]')])
b.nt('QoS 규칙 만들기', '정책 `limit10` 에 **VM 에서 나가는(egress) 방향의 최대 대역을 10000kbps 로** 제한하는 `bandwidth-limit` 규칙을 만드는 `openstack` 명령 한 줄을 `/tmp/qos_rule.txt` 에 적으세요. (정책은 이미 있다고 가정합니다)',
     '`network qos rule create` 에 규칙 종류, 최대 kbps, 방향 옵션이 있고 마지막에 정책 이름을 줍니다.',
     "echo 'openstack network qos rule create --type bandwidth-limit --max-kbps 10000 --egress limit10' > /tmp/qos_rule.txt\ncat /tmp/qos_rule.txt\n\n# 만든 정책은 포트나 네트워크에 붙여야 적용된다(openstack port set --qos-policy limit10 PORT)",
     S120, joined('/tmp/qos_rule.txt', [chk('QoS 규칙 생성 명령이다', 'grep -Eq "^[[:space:]]*(sudo )?openstack network qos rule create( |$)" /tmp/qos_rule.txt'), chk('bandwidth-limit 종류', 'grep -Eq -- "--type[ =]bandwidth-limit( |$)" /tmp/qos_rule.txt'), chk('10000kbps', 'grep -Eq -- "--max-kbps[ =]10000( |$)" /tmp/qos_rule.txt'), chk('egress 방향', 'grep -Eq -- "--egress( |$)" /tmp/qos_rule.txt'), chk('limit10 정책', 'grep -Eq "(^|[[:space:]])limit10([[:space:]]|$)" /tmp/qos_rule.txt'), chk('주석이 아닌 명령이 한 줄이다', '[ "$(grep -cvE "^[[:space:]]*(#|$)" /tmp/qos_rule.txt)" = 1 ]')]))
b.choice('앰퍼러', 'Octavia 의 기본(amphora) 프로바이더에서 로드밸런서는 실제로 어떻게 동작하나요?', '부하 분산을 실제로 수행하는 프로세스가 어디에서 실행되는지 생각해 보세요.',
         ['전용 VM(앰퍼러) 안의 HAProxy 가 부하를 분산한다', '컨트롤러 노드의 DB 가 요청을 직접 나눠서 분배한다', '각 컴퓨트 노드의 BIOS 가 요청을 나눠서 처리한다', '로드밸런서는 설정 정보만 있고 실제 프로세스는 없다'], 0,
         'Octavia 는 로드밸런서마다 앰퍼러(Amphora)라는 VM 을 띄우고 그 안의 HAProxy 로 부하를 분산합니다. 이중화 토폴로지에서는 MASTER·BACKUP 앰퍼러 두 대가 VRRP 로 이중화됩니다.')
b.choice('라우터 HA', 'Neutron 의 HA 라우터(VRRP)가 장애에서 보장하는 것으로 알맞은 것은?', '장애가 났을 때 서비스가 이어지는 방식을 생각해 보세요.',
         ['활성 라우터가 죽으면 대기 라우터가 가상 IP 를 넘겨받는다', '모든 VM 이 자동으로 다른 호스트에서 다시 시작된다', '라우터 설정이 장애 때마다 자동으로 모두 삭제된다', '외부 네트워크의 속도가 평상시보다 두 배로 빨라진다'], 0,
         'HA 라우터는 여러 네트워크 노드의 L3 에이전트에 라우터를 두고 keepalived(VRRP)로 하나를 활성으로 정합니다. 활성이 죽으면 대기가 승격되어 연결이 이어지지만 기존 연결 일부는 끊길 수 있습니다.')
b.choice('QoS 가 적용되지 않을 때', 'QoS 정책과 규칙을 만들었는데 VM 의 속도가 제한되지 않습니다. 가장 먼저 확인할 것은?', '정책과 대상의 관계를 생각해 보세요.',
         ['정책이 포트나 네트워크에 붙어 있는지', 'VM 의 호스트 이름이 올바르게 지정됐는지', '이미지의 운영체제가 어떤 종류인지', '서버의 시계가 정확하게 맞는지'], 0,
         'QoS 정책은 만든 뒤 포트나 네트워크에 연결해야 적용됩니다. 연결되어 있다면 방향(egress·ingress)이 기대와 맞는지와 에이전트 드라이버가 해당 규칙 종류를 지원하는지를 확인합니다.')
b.fill('LB 만들기', '로드밸런서를 만드는 `openstack` 명령에서 빈칸을 채우세요.', '"로드밸런서"를 뜻하는 하위 명령 그룹 이름입니다.',
       'openstack {0} create --name lb1 --vip-subnet-id SUBNET', ['loadbalancer', 'lbaas', 'balancer', 'octavia'], [0],
       '`openstack loadbalancer` 가 Octavia 의 CLI 그룹입니다. 과거의 `lbaas` 계열 명령은 구버전(Neutron LBaaS)용입니다.')
b.order('로드밸런서 구성', 'LB 를 만들어 멤버로 서버를 붙이고 상태까지 확인하는 올바른 순서로 놓으세요.', '아래 층의 객체가 있어야 그 아래에 달 수 있습니다.',
        ['멤버의 상태가 ONLINE 인지 확인한다', '풀에 서버를 멤버로 추가한다', '로드밸런서를 만들고 ACTIVE 를 기다린다', '멤버를 담을 풀을 만든다'], [2, 3, 1, 0],
        '로드밸런서를 만들고 ACTIVE 가 되길 기다린 뒤, 풀을 만들고, 멤버를 추가하고, 마지막에 멤버 상태를 확인합니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import plain
plain(b, {
    1: '''cat /tmp/members.log

# 마지막 칸이 ONLINE 이 아닌 멤버의 이름을 한 줄에 하나씩 적는다
printf 'web-b\\nweb-d\\n' > /tmp/bad_members.txt

# web-b 는 ERROR(헬스 체크 실패), web-d 는 NO_MONITOR(헬스 모니터가 없어 상태를 모름)다. NO_MONITOR 는 문제가 아니지만 장애를 감지하지 못한다는 뜻이다''',
    3: '''cat /tmp/qos.log

# bandwidth_limit 줄의 Max Kbps 를 1000 으로 나눈다
echo $(( 50000 / 1000 )) > /tmp/mbps.txt

# 50000 kbps = 50 Mbit/s 다. egress 는 VM 에서 나가는 방향의 제한이다''',
})

if __name__ == '__main__':
    preview(b)
