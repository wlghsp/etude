import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 588: nftables·firewalld·conntrack 읽기. 명세: docs/specs/spec_gap_set588.md
# 샌드박스 linux-net(NET_ADMIN, 네트워크 none). 2026-12-17 "샘플 읽기 실습을 진짜 명령으로": 1·2·4·6 은 setup 이 nft 규칙과 실제 연결을 만들고 nft list·conntrack 으로 읽거나 nft 로 실제 적용한다.
# 3·5 는 원래 방식(샘플 출력 읽기·명령 적기)으로 둔다: 이미지에 firewalld(firewall-cmd·D-Bus 데몬)가 없다.
# 실습 주소: lo 에 10.50.0.1/32. 규칙에 `iif "lo" accept` 를 두지 않는다(이 실습 서버의 접속은 모두 lo 로 오가서 그 규칙이 있으면 아무것도 막지 않는다).

def RULESET(extra=''):
    """inet filter 표: input 기본 정책 drop. 앞의 CLEAN 이 ruleset 과 conntrack 을 비워 setup 을 다시 실행해도 같은 상태가 된다. extra 는 input 체인의 허용 규칙 뒤에 더할 줄. 파일을 남기지 않고 nft -f - 로 넣는다."""
    return ("ip link set lo up; ip addr add 10.50.0.1/32 dev lo 2>/dev/null; nft -f - <<EOF\n"
            "table inet filter {\n"
            "  chain input {\n"
            "    type filter hook input priority filter; policy drop;\n"
            "    ct state established,related accept\n"
            "    tcp dport 22 accept\n"
            "    tcp dport { 80, 443 } accept\n" + extra +
            "    udp dport 53 accept\n"
            "    tcp dport 23 reject\n"
            "    ip saddr 198.51.100.7 drop\n"
            "  }\n"
            "  chain forward {\n"
            "    type filter hook forward priority filter; policy drop;\n"
            "  }\n"
            "  chain output {\n"
            "    type filter hook output priority filter; policy accept;\n"
            "  }\n"
            "}\n"
            "EOF\n")
RND = "P=$(( $(od -An -N2 -tu2 /dev/urandom) % 900 + 8100 )); "
def SRV(port, text):
    """10.50.0.1:port 에서 접속하면 한 줄을 보내고 닫는 서버"""
    return ("nohup perl -MIO::Socket::INET -e '$s=IO::Socket::INET->new(Listen=>50,LocalAddr=>\"10.50.0.1\",LocalPort=>" + str(port)
            + ",ReuseAddr=>1) or die; while($c=$s->accept){print $c \"" + text + "\\n\"; close $c}' >/dev/null 2>&1 & ")
HOLD = ("nohup perl -MIO::Socket::INET -e '$s=IO::Socket::INET->new(Listen=>50,LocalAddr=>\"10.50.0.1\",LocalPort=>80,ReuseAddr=>1) or die; "
        "while($c=$s->accept){push @k,$c}' >/dev/null 2>&1 & ")
CLEAN = "nft flush ruleset 2>/dev/null; conntrack -F 2>/dev/null; rm -f /tmp/*.txt /tmp/*.log; "
FW = CLEAN + """cat > /tmp/firewalld.log <<'EOF'
public (active)
  target: default
  interfaces: eth0
  services: dhcpv6-client http ssh
  ports: 8080/tcp 5432/tcp
  masquerade: no
EOF
true"""

b = SetBuilder(588, 'nftables·firewalld·conntrack 읽기: 규칙 목록, zone 과 영구 설정, 연결 추적 테이블',
               '배포판마다 다른 방화벽 도구를 읽는 연습입니다. 실습 서버에 걸린 nftables 규칙을 `nft list ruleset` 으로 읽어 기본 정책과 허용 포트를 찾고, 규칙을 하나 직접 더하고, 실제 연결로 채워진 연결 추적 테이블의 항목 수와 한도를 읽습니다. firewalld 는 실습 서버에 없어 `firewall-cmd` 출력 샘플로 zone 의 포트를 읽고 임시 설정과 영구 설정의 차이를 짚습니다.',
               'linux-net', '네트워크', 47, 848, '🔥',
               [{"title": "nftables 위키", "url": "https://wiki.nftables.org/wiki-nftables/index.php/Main_Page"}, {"title": "firewalld 문서", "url": "https://firewalld.org/documentation/"}], 5)

# 1
b.nt('nftables 입력 체인의 기본 정책', '이 실습 서버에는 nftables 규칙이 걸려 있습니다. `nft list ruleset` 으로 규칙 전체를 보면 체인 선언 줄의 `policy` 가 보이는데, 이것은 어느 규칙에도 걸리지 않은 패킷의 기본 처리입니다. **input 체인의 기본 정책**(accept 나 drop)을 `/tmp/policy.txt` 에 저장하세요. (값만)',
     '체인 선언 줄에서 `policy` 다음 단어입니다. 체인이 여럿이니 input 쪽을 고르세요.',
     "nft list ruleset\nnft list chain inet filter input | grep -o 'policy [a-z]*' | cut -d' ' -f2 > /tmp/policy.txt\ncat /tmp/policy.txt\n\n# drop. forward 도 drop, output 은 accept 다. nftables 는 iptables 의 후속이며 테이블·체인·규칙 구조는 비슷하다. 기본 정책이 drop 이면 허용 규칙에 걸린 것만 들어온다",
     CLEAN + RULESET(),
     [chk('저장한 값이 input 체인의 기본 정책과 같다', "p=$(nft list chain inet filter input 2>/dev/null | grep -o 'policy [a-z]*' | cut -d' ' -f2); [ -n \"$p\" ] && [ \"$(tr -d ' \\n' < /tmp/policy.txt 2>/dev/null)\" = \"$p\" ]")])
# 2
b.nt('허용된 포트 모으기', '이 실습 서버의 nftables 규칙(`nft list ruleset`)에서 input 체인이 **`accept` 로 허용하는 TCP 목적지 포트**를 모두 모아 **숫자 오름차순으로 한 줄에 하나씩** `/tmp/ports.txt` 에 저장하세요. (`{ 80, 443 }` 처럼 묶인 것도 풀어서. UDP 나 reject·drop 규칙은 빼세요)',
     '`tcp dport` 가 들어간 줄 가운데 accept 로 끝나는 것만 고르고, 포트 부분의 중괄호와 쉼표를 정리한 뒤 숫자 정렬하세요. nft 는 설정에 따라 포트를 서비스 이름(ssh 등)으로 보여 줄 수 있으니, 숫자로만 출력하게 하는 옵션(`man nft`)을 쓰면 편합니다.',
     "nft -n list chain inet filter input\nnft -n list chain inet filter input | grep 'tcp dport' | grep -w accept | sed 's/.*dport//; s/accept//' | tr -d '{},' | tr -s ' ' '\\n' | grep -E '^[0-9]+$' | sort -n > /tmp/ports.txt\ncat /tmp/ports.txt\n\n# 22 80 443 과 8100~8999 사이의 포트 하나(실습마다 다르다). udp dport 53 과 tcp dport 23 reject 는 빠진다. 집합 표기 { 80, 443 } 가 한 규칙에 여러 포트를 묶는 nftables 의 장점이다. -n 은 숫자로 출력하고, -S 를 주면 /etc/services 에 있는 포트는 ssh·http 같은 이름으로 나온다",
     CLEAN + RND + RULESET("    tcp dport $P accept\n"),
     [chk('포트 목록이 지금 규칙과 같다', "w=$(nft -n list chain inet filter input 2>/dev/null | grep 'tcp dport' | grep -w accept | grep -o '[0-9][0-9]*' | sort -n | xargs); [ -n \"$w\" ] && [ \"$(xargs < /tmp/ports.txt 2>/dev/null)\" = \"$w\" ]"),
      chk('한 줄에 포트 하나씩이다', "[ -s /tmp/ports.txt ] && ! grep -vqE '^[[:space:]]*[0-9]+[[:space:]]*$' /tmp/ports.txt && [ \"$(grep -c . /tmp/ports.txt)\" = \"$(xargs < /tmp/ports.txt | wc -w)\" ]")])
# 3
b.nt('firewalld zone 읽기', '실습 서버에는 firewalld 가 없어, 다른 서버에서 뽑은 `firewall-cmd --list-all` 출력을 `/tmp/firewalld.log` 에 두었습니다. 현재 활성 zone `public` 에서 **열려 있는 포트**(`ports:` 줄, `번호/프로토콜` 형태)를 **한 줄에 하나씩** `/tmp/open_ports.txt` 에 저장하세요.',
     '`ports:` 줄에서 값만 남기고 공백을 줄바꿈으로 바꾸세요. `services:` 줄과 헷갈리지 마세요.',
     "cat /tmp/firewalld.log\ngrep '^  ports:' /tmp/firewalld.log | cut -d: -f2 | tr -s ' ' '\\n' | grep -v '^$' > /tmp/open_ports.txt\ncat /tmp/open_ports.txt\n\n# services 는 이름(ssh·http)으로 열고 ports 는 번호로 연다. 서비스 이름이 가리키는 포트는 /usr/lib/firewalld/services/ 에 정의돼 있다",
     FW, [chk('포트 목록이 맞다', '[ "$(sort /tmp/open_ports.txt | tr "\\n" " " | xargs)" = "5432/tcp 8080/tcp" ]')])
# 4
b.nt('연결 추적 테이블 사용률', '이 실습 서버에서 앱 몇 개가 `10.50.0.1:80` 에 연결을 맺고 쥐고 있습니다. 커널은 연결마다 연결 추적(conntrack) 테이블에 항목을 하나씩 만들고, 테이블이 한도에 차면 새 연결을 버립니다. 지금 **테이블의 항목 수**와 **최대 항목 수(한도)**, 그리고 **사용률(%, 소수점 이하를 버린 정수)** 을 공백으로 띄워 한 줄로 `/tmp/ct.txt` 에 저장하세요. (예: `120 1000 12`) 저장하기 전에 새 연결을 만들지 마세요.',
     '항목 수는 conntrack 도구로 세거나 커널이 내보내는 값을 읽을 수 있고, 한도는 `/proc/sys/net/netfilter/` 아래에 있습니다. 연결 하나는 양쪽 소켓이 있어도 항목 하나입니다.',
     "conntrack -L\nC=$(conntrack -C)\nM=$(cat /proc/sys/net/netfilter/nf_conntrack_max)\necho \"$C $M $((C * 100 / M))\" > /tmp/ct.txt\ncat /tmp/ct.txt\n\n# 항목 수는 /proc/sys/net/netfilter/nf_conntrack_count 와 같다. ss -tn 에는 한 연결이 양쪽 끝으로 두 줄 보이지만 conntrack 은 원래 방향과 응답 방향을 한 항목에 담는다. 이 실습 서버는 한도에 비해 항목이 아주 적어(검증한 커널의 한도는 262144) 사용률이 소수점을 버리면 0 으로 나온다. 운영에서 한도에 가까우면 nf_conntrack: table full, dropping packet 로그가 나오고 새 연결이 실패한다. 한도를 늘리거나 타임아웃을 줄인다",
     CLEAN + RULESET() + HOLD + "sleep 0.5; K=$(( $(od -An -N1 -tu1 /dev/urandom) % 6 + 4 )); i=0; while [ $i -lt $K ]; do nohup sh -c 'sleep 3600 | nc 10.50.0.1 80' >/dev/null 2>&1 & i=$((i+1)); done; sleep 1",
     [chk('항목 수·한도·사용률이 지금 테이블과 맞다', "set -- $(cat /tmp/ct.txt 2>/dev/null); c=$1; m=$2; p=$3; M=$(cat /proc/sys/net/netfilter/nf_conntrack_max); E=$(conntrack -L -p tcp --state ESTABLISHED 2>/dev/null | wc -l); T=$(conntrack -C); [ -n \"$p\" ] && [ \"$E\" -ge 4 ] && [ \"$m\" = \"$M\" ] && [ \"$c\" -ge \"$E\" ] 2>/dev/null && [ \"$c\" -le \"$T\" ] && [ \"$p\" = \"$((c * 100 / M))\" ]")])
# 5
b.nt('영구 설정으로 포트 열기', 'firewalld 에서 **8443/tcp** 를 **재부팅 후에도 유지되도록** 열려 합니다. 영구 설정은 바로 적용되지 않아 설정을 다시 읽어야 합니다. 실습 서버에는 firewalld 가 없으니 실행할 `firewall-cmd` 명령 **두 줄**(영구 설정, 다시 읽기)을 `/tmp/fw_fix.txt` 에 한 줄에 하나씩 적으세요.',
     '영구 설정을 붙이는 옵션이 있고, 설정을 디스크에서 다시 읽는 옵션이 따로 있습니다.',
     "printf '%s\\n' 'firewall-cmd --permanent --add-port=8443/tcp' 'firewall-cmd --reload' > /tmp/fw_fix.txt\ncat /tmp/fw_fix.txt\n\n# 옵션 없이 --add-port 만 하면 즉시 적용되지만 재부팅하면 사라진다(런타임). --permanent 는 저장만 하고 적용은 --reload 가 한다",
     FW, [chk('영구 포트 추가가 있다', 'grep -E "^[[:space:]]*(sudo )?firewall-cmd " /tmp/fw_fix.txt | grep -- "--permanent" | grep -Eq -- "--add-port[= ]8443/tcp([[:space:]]|$)"'), chk('reload 가 영구 설정 뒤에 있다', 'P=$(grep -n -- "--permanent" /tmp/fw_fix.txt | head -1 | cut -d: -f1); R=$(grep -nE -- "--reload" /tmp/fw_fix.txt | head -1 | cut -d: -f1); [ -n "$P" ] && [ -n "$R" ] && [ "$R" -gt "$P" ]')])
# 6
b.nt('nft 규칙 추가하기', '이 실습 서버의 `10.50.0.1` 에서 DB 가 TCP **3306** 으로 떴는데, nftables 의 input 기본 정책이 drop 이라 접속이 막힙니다(`nc -z -w 2 10.50.0.1 3306` 으로 확인). 이미 있는 `inet` 패밀리 `filter` 테이블의 `input` 체인에 **TCP 3306 을 허용(accept)** 하는 규칙을 `nft` 로 더해 접속되게 하세요. 기본 정책과 다른 규칙은 그대로 둡니다.',
     '`nft add rule 패밀리 테이블 체인 규칙` 형태입니다. 체인에 이미 있는 허용 규칙의 모양을 참고하세요.',
     "nc -z -w 2 10.50.0.1 3306; echo $?\nnft add rule inet filter input tcp dport 3306 accept\nnft list chain inet filter input\nnc -z -w 2 10.50.0.1 3306 && echo open\n\n# add 는 체인 끝에, insert 는 맨 앞에 넣는다. 앞에 같은 포트를 막는 규칙이 있으면 add 로는 소용없으니 순서를 확인한다. iptables 로 INPUT 에 허용을 넣어도 inet filter 의 drop 을 지나야 해서 열리지 않는다. 재부팅 뒤에도 남기려면 /etc/nftables.conf 에도 적는다",
     CLEAN + RULESET() + SRV(3306, 'db') + SRV(5432, 'pg') + "sleep 0.5",
     [chk('3306 에 접속된다', "timeout 4 nc -z -w 2 10.50.0.1 3306"),
      chk('input 기본 정책은 그대로이고 다른 포트는 여전히 막힌다', "nft list chain inet filter input 2>/dev/null | grep -q 'policy drop' && ! timeout 4 nc -z -w 2 10.50.0.1 5432")])
# 7
b.choice('firewalld 의 임시와 영구', '`firewall-cmd --add-port=9000/tcp` 를 옵션 없이 실행했습니다. 서버를 재부팅한 뒤 이 포트는?', '옵션 없이 실행한 설정이 저장되는지 생각해 보세요.',
         ['런타임 설정이라 재부팅하면 사라진다', '자동으로 영구 저장되어 계속 열려 있다', '재부팅하면 모든 포트가 열린다', '재부팅 뒤 firewalld 가 삭제된다'], 0,
         'firewalld 는 런타임 설정과 영구 설정을 분리합니다. 옵션 없이 추가하면 즉시 적용되지만 저장되지 않아 재부팅이나 reload 로 사라집니다. 영구로 하려면 `--permanent` 를 붙이고 `--reload` 하거나, 런타임 설정을 `--runtime-to-permanent` 로 저장합니다.')
# 8
b.choice('연결 추적 테이블이 가득 찼을 때', '`nf_conntrack: table full, dropping packet` 로그가 나오고 새 연결이 간헐적으로 실패합니다. 가장 알맞은 해석과 대응은?', '추적 테이블은 연결마다 항목을 하나씩 씁니다.',
         ['항목이 한도에 도달해 새 연결이 버려지니 한도를 늘린다', '네트워크 카드가 고장 났으므로 새 카드로 교체한다', 'DNS 서버가 응답하지 않으므로 DNS 서버를 바꾼다', '디스크가 가득 찼으므로 오래된 로그를 지운다'], 0,
         'conntrack 은 NAT·상태 기반 방화벽을 위해 연결마다 항목을 만들고 한도(nf_conntrack_max)가 있습니다. 가득 차면 새 연결을 버려 간헐적 실패가 납니다. 한도를 늘리고, 불필요한 추적 제외(NOTRACK)나 타임아웃 조정으로 항목 수를 줄입니다.')
# 9
b.fill('규칙을 다시 읽기', 'firewalld 에서 `--permanent` 로 저장한 설정을 **현재 동작에 반영**하려면 어떤 옵션을 줘야 할까요? 빈칸을 채우세요.', '저장된 설정을 읽어 들여 적용하는 옵션입니다.',
       'firewall-cmd --{0}', ['reload', 'list-all', 'state', 'panic-on'], [0],
       '`--reload` 는 영구 설정을 다시 읽어 적용합니다(런타임 설정은 사라짐). `--list-all` 은 현재 설정 보기, `--state` 는 데몬 상태 확인, `--panic-on` 은 모든 트래픽 차단(비상용)입니다.')
# 10
b.order('원격 서버에서 firewalld 설정 바꾸기', 'SSH 로 접속한 서버에서 firewalld 에 새 포트를 영구로 열려 합니다. 접속이 끊기지 않고 결과를 확인하는 순서로 놓으세요.', '저장하는 것과 적용하는 것은 다른 단계입니다.',
        ['`--reload` 로 설정을 적용한다', '적용 뒤 `--list-all` 로 새 포트가 열렸는지 확인한다', '`--permanent --add-port` 로 영구 설정에 추가한다', '변경 전에 `--list-all` 로 현재 zone 의 상태를 기록해 둔다'], [3, 2, 0, 1],
        '변경 전 현재 상태를 보고, 영구 설정에 추가하고, reload 로 적용한 뒤, 목록에서 포트가 열렸는지 확인합니다. 22번(SSH)이 열려 있는 상태를 유지하며 변경해야 접속이 끊기지 않습니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    2: '''# -n 을 주면 포트가 숫자로 나온다
nft -n list chain inet filter input

''' + EX + '''# 'tcp dport ... accept' 줄의 포트만 작은 것부터 적는다. 마지막 포트는 실습마다 다르다
printf '22\\n80\\n443\\n8512\\n' > /tmp/ports.txt

# udp dport 53 과 tcp dport 23 reject 는 빠진다. 집합 표기 { 80, 443 } 가 한 규칙에 여러 포트를 묶는 nftables 의 장점이다''',
})

if __name__ == '__main__':
    preview(b)
