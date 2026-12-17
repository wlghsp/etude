import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 840: 방화벽 직접 세우기(iptables·nft 실전). 명세: docs/specs/spec_linux_net_sandbox.md (linux-net 1단계 심화 실습)
# 샌드박스 linux-net: NET_ADMIN, 네트워크 none(루프백만). 서버 주소 10.50.0.1, 클라이언트 주소 10.50.0.8(앱 서버)·10.50.0.9(개발 PC)를 lo 에 붙이고 nc -s 로 출발지를 고른다.
# 같은 컨테이너 안이라 패킷이 모두 lo 로 오간다. 그래서 문제는 장치(-i lo)가 아니라 주소로 거르게 한다.
# 비교한 세트: 404(iptables 개념 퀴즈), 571(iptables 샘플 출력 읽기·명령 적기), 588(nftables 샘플 읽기). 여기서는 규칙을 실제로 넣고 접속이 되는지·막히는지로 채점한다.
# 채점은 접속 결과(nc -z)와 규칙 상태를 본다. 막힘 확인은 nc -w 2 가 시간 초과로 실패하는지(timeout 4 로 감싼다).

ADDR = "ip link set lo up; for a in 10.50.0.1 10.50.0.8 10.50.0.9; do ip addr add $a/32 dev lo 2>/dev/null; done"
def SRV(port, text, addr='10.50.0.1'):
    """접속하면 한 줄을 보내고 닫는 작은 서버 (perl)"""
    return ("nohup perl -MIO::Socket::INET -e '$s=IO::Socket::INET->new(Listen=>50,LocalAddr=>\"" + addr + "\",LocalPort=>" + str(port)
            + ",ReuseAddr=>1) or die; while($c=$s->accept){print $c \"" + text + "\\n\"; close $c}' >/dev/null 2>&1 &")
def UP(*ports):
    return ADDR + '; ' + ' '.join(SRV(p, n) for p, n in ports) + ' sleep 0.5'
def OK(port, src='10.50.0.9'):
    return f'timeout 4 nc -z -w 2 -s {src} 10.50.0.1 {port}'
def NO(port, src='10.50.0.9'):
    return '! ' + OK(port, src)
SERVERS = [(22, 'ssh'), (80, 'web'), (3306, 'db'), (8080, 'admin')]

b = SetBuilder(840, '방화벽 직접 세우기: 규칙 지우기, 허용 목록과 기본 정책, 순서 사고, REJECT, 되살리기, nft',
               '실습 서버에 iptables 와 nft 규칙을 직접 넣고, 접속이 실제로 되는지 막히는지로 확인합니다. 줄 번호로 규칙 지우기, 기본 정책 DROP 과 이미 맺은 연결의 응답 허용, 규칙 순서 때문에 새는 접속 고치기, 멈추는 DROP 을 바로 거절하는 REJECT 로 바꾸기, 저장해 둔 규칙으로 되살리기, nft 로 같은 일 하기를 다룹니다.',
               'linux-net', '네트워크', 85, 860, '🧱',
               [{"title": "iptables(8)", "url": "https://man7.org/linux/man-pages/man8/iptables.8.html"}, {"title": "nftables 위키", "url": "https://wiki.nftables.org/wiki-nftables/index.php/Main_Page"}], 1)
b.advanced = True
b.use_case = '새 서버에 방화벽을 걸거나, 규칙은 맞아 보이는데 접속이 안 되거나 새는 원인을 찾을 때 그대로 써요.'

INTRO = ('이 실습 서버에는 서비스 주소 `10.50.0.1` 이 있고, 클라이언트 주소 `10.50.0.8`(앱 서버)과 `10.50.0.9`(개발 PC)도 같은 서버에 붙어 있습니다. '
         '`nc -z -w 2 -s 10.50.0.9 10.50.0.1 80` 처럼 `-s` 로 출발지를 골라 접속해 볼 수 있습니다.')

# 1
b.nt('줄 번호로 규칙 하나 지우기', INTRO + '\n\n`INPUT` 체인에 `10.50.0.1` 의 22·80·3306·443 을 여는 규칙이 있습니다. DB 를 다른 서버로 옮겨서 **3306 을 여는 규칙만** 지워야 합니다. 규칙을 줄 번호와 함께 보고, **번호로** 지우세요. 다른 규칙은 그대로 둡니다.',
     '`iptables -L INPUT -n --line-numbers` 로 번호를 보고 `iptables -D INPUT 번호` 로 지웁니다.',
     "iptables -L INPUT -n --line-numbers\niptables -D INPUT 3\niptables -S INPUT\n\n# 번호로 지우면 규칙 내용을 그대로 다시 적지 않아도 된다. 지운 뒤에는 아래 규칙의 번호가 하나씩 당겨지므로, 여러 개를 지울 때는 큰 번호부터 지우거나 매번 다시 본다",
     ADDR + "; for p in 22 80 3306 443; do iptables -A INPUT -d 10.50.0.1 -p tcp --dport $p -j ACCEPT; done",
     [chk('3306 을 여는 규칙이 없다', "! iptables -S INPUT | grep -q -- '--dport 3306'"),
      chk('나머지 세 규칙은 그대로다', "[ \"$(iptables -S INPUT | grep -c -- '-j ACCEPT')\" = 3 ] && iptables -S INPUT | grep -q -- '--dport 443'")])
# 2
b.nt('허용 목록 세우기: 기본 정책 DROP', INTRO + '\n\n`10.50.0.1` 에는 22(ssh)·80(web)·3306(db)·8080(admin) 이 떠 있습니다. **22 와 80 만** 들어오고 나머지는 막히도록, `INPUT` 의 **기본 정책을 `DROP`** 으로 하고 필요한 허용 규칙을 넣으세요.\n\n**주의:** 이 서버 안에서는 패킷이 모두 `lo` 로 오갑니다. `-i lo -j ACCEPT` 로 전부 열지 말고 주소·포트로 거르세요. 그리고 **서버가 보내는 응답**도 `INPUT` 을 지난다는 점을 생각하세요.',
     '허용 규칙만 넣고 정책을 DROP 으로 바꾸면 접속이 안 될 것입니다. 이미 맺은 연결의 응답을 받아 주는 `-m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT` 가 필요합니다. 정책은 `iptables -P INPUT DROP`.',
     "iptables -A INPUT -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT\niptables -A INPUT -d 10.50.0.1 -p tcp -m multiport --dports 22,80 -j ACCEPT\niptables -P INPUT DROP\niptables -S INPUT\nnc -z -w 2 -s 10.50.0.9 10.50.0.1 80 && echo 80 ok\n\n# 응답(SYN-ACK)도 INPUT 을 지나므로 ESTABLISHED 규칙이 없으면 허용한 포트도 접속이 안 된다. 원격 서버에서는 ssh 허용과 ESTABLISHED 를 먼저 넣고 정책을 마지막에 바꾼다(순서를 바꾸면 내 접속이 끊긴다)",
     UP(*SERVERS),
     [chk('INPUT 기본 정책이 DROP 이다', "iptables -S INPUT | grep -qx -- '-P INPUT DROP'"),
      chk('80 에 접속된다', OK(80)), chk('22 에 접속된다', OK(22)),
      chk('3306 은 막힌다', NO(3306)), chk('8080 은 막힌다', NO(8080))])
# 3
b.nt('규칙 순서 때문에 새는 접속 고치기', INTRO + '\n\n개발 PC(`10.50.0.9`)는 DB(`10.50.0.1:3306`)에 붙지 못하게 하려고 막는 규칙을 넣었는데, 개발 PC 에서 여전히 접속됩니다. 앱 서버(`10.50.0.8`)는 계속 접속돼야 합니다. 규칙을 보고 고치세요.',
     '규칙은 위에서부터 처음 맞는 것이 적용됩니다. `iptables -L INPUT -n --line-numbers` 로 순서를 보세요. `-I INPUT 1` 은 맨 앞에 넣습니다.',
     "iptables -L INPUT -n --line-numbers\niptables -D INPUT 2\niptables -I INPUT 1 -s 10.50.0.9 -d 10.50.0.1 -p tcp --dport 3306 -j DROP\niptables -L INPUT -n --line-numbers\n\n# 넓게 여는 ACCEPT 가 먼저 맞아서 뒤의 DROP 까지 오지 않았다. 좁은 예외(특정 출발지 차단)를 넓은 규칙보다 앞에 둔다",
     UP((3306, 'db')) + "; iptables -A INPUT -d 10.50.0.1 -p tcp --dport 3306 -j ACCEPT; iptables -A INPUT -s 10.50.0.9 -d 10.50.0.1 -p tcp --dport 3306 -j DROP",
     [chk('앱 서버는 DB 에 접속된다', OK(3306, '10.50.0.8')), chk('개발 PC 는 DB 에 접속되지 않는다', NO(3306))])
# 4
b.nt('멈추는 DROP 을 바로 거절하는 REJECT 로', INTRO + '\n\n관리 포트 `10.50.0.1:8080` 은 막혀 있어야 합니다. 그런데 지금은 막는 규칙이 패킷을 버려서, 접속하는 쪽이 시간 초과까지 멈춰 있다가 실패합니다. 사내 도구가 이 때문에 오래 멈춥니다. 8080 은 계속 막되, 접속하는 쪽이 **곧바로 거절(Connection refused)** 을 받게 규칙을 바꾸세요.',
     '`-j REJECT` 는 거절 응답을 돌려보냅니다. TCP 라면 `--reject-with tcp-reset` 을 붙일 수 있습니다. 규칙을 번호로 바꾸는 `iptables -R INPUT 번호 ...` 이나, 지우고 다시 넣는 방법이 있습니다. `nc -zv -w 3 -s 10.50.0.9 10.50.0.1 8080` 으로 확인하세요.',
     "nc -zv -w 3 -s 10.50.0.9 10.50.0.1 8080   # 3초 멈춘 뒤 timed out\niptables -R INPUT 1 -d 10.50.0.1 -p tcp --dport 8080 -j REJECT --reject-with tcp-reset\nnc -zv -w 3 -s 10.50.0.9 10.50.0.1 8080   # 곧바로 Connection refused\n\n# DROP 은 아무 응답도 없어 상대가 재전송하며 기다린다(외부 스캔에는 정보를 덜 준다). 사내 클라이언트가 빨리 실패해야 하면 REJECT 가 낫다",
     UP((8080, 'admin')) + "; iptables -A INPUT -d 10.50.0.1 -p tcp --dport 8080 -j DROP",
     [chk('8080 에는 여전히 접속되지 않는다', NO(8080)),
      chk('접속하면 곧바로 거절된다', "timeout 4 nc -zv -w 3 -s 10.50.0.9 10.50.0.1 8080 2>&1 | grep -qi refused")])
# 5
b.nt('flush 로 잠긴 서버를 저장한 규칙으로 되살리기', INTRO + '\n\n동료가 규칙을 정리한다며 `iptables -F` 를 실행했습니다. 규칙은 모두 사라졌지만 **기본 정책 DROP 은 그대로라** 80 접속까지 막혔습니다. 다행히 어제 저장해 둔 규칙 파일 `/etc/iptables/rules.v4` 가 있습니다. 이 파일로 규칙을 되살리세요.',
     '`iptables-save` 로 저장한 파일은 `iptables-restore < 파일` 로 그대로 되돌립니다.',
     "iptables -S INPUT                       # -P INPUT DROP 만 남았다\ncat /etc/iptables/rules.v4\niptables-restore < /etc/iptables/rules.v4\niptables -S INPUT\n\n# -F 는 규칙만 지우고 기본 정책은 남긴다. 정책이 DROP 인 원격 서버에서 -F 를 하면 ssh 도 끊긴다. 바꾸기 전에 iptables-save 로 저장해 두는 습관이 되살리는 길이다",
     UP(*SERVERS) + "; iptables -A INPUT -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT; iptables -A INPUT -d 10.50.0.1 -p tcp --dport 22 -j ACCEPT; iptables -A INPUT -d 10.50.0.1 -p tcp --dport 80 -j ACCEPT; iptables -P INPUT DROP; mkdir -p /etc/iptables; iptables-save > /etc/iptables/rules.v4; iptables -F",
     [chk('80 에 다시 접속된다', OK(80)), chk('22 에 다시 접속된다', OK(22)),
      chk('저장해 둔 규칙 세 개가 돌아왔다', "[ \"$(iptables -S INPUT | grep -c '^-A')\" = 3 ]"), chk('3306 은 여전히 막힌다', NO(3306))])
# 6
b.nt('nft 로 같은 일 하기', INTRO + '\n\n새 서버들은 `nft` 로 규칙을 관리하기로 했습니다. iptables 는 쓰지 말고 `nft` 로 **`inet` 계열 표 `lab`** 을 만들고, 그 안에 `input` 훅에 걸린 체인(기본 정책 accept)을 만든 뒤, **`10.50.0.1` 의 3306 으로 오는 TCP 를 버리는** 규칙을 넣으세요. 80 은 계속 열려 있어야 합니다.',
     '`nft add table inet lab` → `nft add chain inet lab input \'{ type filter hook input priority 0; policy accept; }\'` → `nft add rule inet lab input ip daddr 주소 tcp dport 포트 drop` 순서입니다. 셸이 중괄호와 세미콜론을 해석하지 않게 따옴표로 감쌉니다.',
     "nft add table inet lab\nnft add chain inet lab input '{ type filter hook input priority 0; policy accept; }'\nnft add rule inet lab input ip daddr 10.50.0.1 tcp dport 3306 drop\nnft list table inet lab\n\n# nft 는 표·체인을 직접 만든다(iptables 처럼 미리 있는 체인이 없다). 이 서버의 iptables 도 nft 위에서 돌아서 nft list ruleset 에 함께 보인다",
     UP((80, 'web'), (3306, 'db')),
     [chk('nft 로 inet lab 표를 만들었다', 'nft list table inet lab >/dev/null 2>&1'),
      chk('3306 은 막힌다', NO(3306, '10.50.0.8')), chk('80 은 열려 있다', OK(80, '10.50.0.8')),
      chk('iptables 규칙은 쓰지 않았다', "! iptables -S | grep -q 3306")])
# 7
b.choice('허용했는데 접속이 안 되는 이유', '기본 정책이 `DROP` 인 `INPUT` 에 `-d 10.50.0.1 -p tcp --dport 80 -j ACCEPT` 만 넣었더니, 같은 서버 안의 다른 주소에서 80 에 접속해도 연결이 맺어지지 않습니다. 가장 알맞은 원인은?', '연결을 맺으려면 패킷이 어느 쪽으로 몇 번 오가는지 생각해 보세요.',
         ["서버가 보내는 응답(SYN-ACK)도 INPUT 을 지나는데 받아 줄 규칙이 없다", "80 은 1024 미만의 특권 포트라 root 가 아닌 출발지에서 온 패킷은 ACCEPT 규칙이 무시된다", "기본 정책이 DROP 이면 체인에 넣은 ACCEPT 규칙은 적용되지 않고 모든 패킷이 버려진다", "-d 로 목적지를 지정하면 -s 로 출발지 주소도 반드시 함께 써야 규칙이 맞는다"], 0,
         '같은 서버 안에서는 응답도 lo 로 들어와 INPUT 을 지납니다. 다른 서버로 나갔다 오는 응답도 마찬가지로 INPUT 에서 걸러집니다. 그래서 `-m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT` 로 이미 맺은 연결의 패킷을 먼저 받아 주는 것이 상태 기반 방화벽의 기본입니다.')
# 8
b.fill('이미 맺은 연결 받아 주기', '상태 기반 방화벽의 첫 규칙입니다. 빈칸을 채우세요.', '새로 오는 연결이 아니라, 이미 맺은 연결과 그에 딸린 패킷입니다.',
       'iptables -A INPUT -m conntrack --ctstate {0} -j ACCEPT', ['ESTABLISHED,RELATED', 'NEW', 'INVALID', 'UNTRACKED'], [0],
       'ESTABLISHED 는 이미 양쪽이 패킷을 주고받은 연결, RELATED 는 그 연결에 딸린 새 연결(FTP 데이터, ICMP 오류)입니다. NEW 를 허용하면 모든 새 연결을 받아 방화벽 의미가 없어지고, INVALID 는 오히려 버려야 할 패킷입니다.')
# 9
b.order('원격 서버에 기본 정책 DROP 을 거는 순서', 'ssh 로 접속한 원격 서버에 처음으로 방화벽을 겁니다. 내 접속이 끊기지 않고, 실수해도 되돌릴 수 있게 순서대로 놓으세요.', '정책을 바꾸는 일은 허용 규칙이 모두 들어간 뒤입니다. 되돌릴 준비는 바꾸기 전에 합니다.',
        ['기본 정책을 DROP 으로 바꾼다', '지금 규칙을 iptables-save 로 저장하고, 몇 분 뒤 되돌리는 작업을 예약한다', 'ESTABLISHED,RELATED 와 ssh(22) 허용 규칙을 넣는다', '새 ssh 창으로 접속되는지 확인한 뒤 예약을 취소하고 규칙을 저장한다'], [1, 2, 0, 3],
        '먼저 지금 상태를 저장하고 되돌리기를 예약해(`sleep 300; iptables-restore < 백업` 을 nohup 으로) 잠겨도 풀리게 합니다. 그다음 ESTABLISHED 와 ssh 허용을 넣고, 마지막에 정책을 DROP 으로 바꿉니다. 새 창으로 접속이 되는 것을 확인한 뒤에 예약을 취소하고 영구 저장합니다.')

if __name__ == '__main__':
    preview(b)
