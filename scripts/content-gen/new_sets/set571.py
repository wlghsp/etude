import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 571: iptables 규칙 읽기와 쓰기. 명세: docs/specs/spec_gap_set571.md
# 샌드박스 linux-net(NET_ADMIN, 네트워크 none = lo 만). setup 이 서버 주소 203.0.113.1 과 클라이언트 주소 192.0.2.10(관리망)·198.51.100.7(차단 대상)·203.0.113.50(일반)을 lo 에 붙이고
# INPUT 체인에 실제 규칙을 넣는다. 학습자는 iptables -S / -L -n -v --line-numbers 로 읽고, nc -s 로 접속을 일으켜 확인하고, 허용 규칙을 실제로 넣는다.
# 같은 컨테이너라 모든 패킷이 lo 로 오가므로 lo 허용 규칙은 127.0.0.0/8 출발지로 좁혔다(넓게 열면 모든 규칙이 무의미해진다).
# 카운터는 setup 이 iptables -Z 뒤 정해진 접속(nc -z)과 ping -c N 으로 쌓고, 체크는 정답을 박지 않고 실제 규칙·카운터에서 다시 계산한다.
# 1~6번은 읽기·확인, 7번만 기존 규칙 위에 허용 규칙 하나를 넣는다. 정책·규칙 묶음을 처음부터 세우는 840(방화벽 직접 세우기)과는 겹치지 않는다. 그대로 둔 실습 문제는 없다.
# 1~3·6·7번 체크는 먼저 규칙이 setup 직후 원본(/var/tmp/.etude571_rules)과 같은지(7번은 3306 규칙 하나만 더해졌는지) 본다. 규칙을 바꿔 답에 맞추는 우회를 막는다.

ADDR = "ip link set lo up; for a in 203.0.113.1 192.0.2.10 198.51.100.7 203.0.113.50; do ip addr add $a/32 dev lo 2>/dev/null; done"
RULES = """iptables -F INPUT; iptables -P INPUT ACCEPT
iptables -A INPUT -i lo -s 127.0.0.0/8 -j ACCEPT
iptables -A INPUT -m conntrack --ctstate RELATED,ESTABLISHED -j ACCEPT
iptables -A INPUT -s 192.0.2.0/24 -d 203.0.113.1 -p tcp --dport 22 -j ACCEPT
iptables -A INPUT -d 203.0.113.1 -p tcp --dport 80 -j ACCEPT
iptables -A INPUT -d 203.0.113.1 -p tcp --dport 8080 -j REJECT --reject-with tcp-reset
iptables -A INPUT -s 198.51.100.7/32 -j DROP
iptables -A INPUT -d 203.0.113.1 -p tcp --dport 443 -j ACCEPT
iptables -P INPUT DROP
iptables -S INPUT > /var/tmp/.etude571_rules"""
def SRV(port, text):
    """접속하면 한 줄을 보내고 닫는 작은 서버 (perl)"""
    return ("nohup perl -MIO::Socket::INET -e '$SIG{PIPE}=\"IGNORE\"; $s=IO::Socket::INET->new(Listen=>50,LocalAddr=>\"203.0.113.1\",LocalPort=>" + str(port)
            + ",ReuseAddr=>1) or die; while($c=$s->accept){print $c \"" + text + "\\n\"; close $c}' >/dev/null 2>&1 &")
def SETUP(*extra):
    return '\n'.join(['rm -f /tmp/*.txt', ADDR, RULES] + list(extra) + ['true'])
def NC(src, port):
    return f'timeout 4 nc -z -w 2 -s {src} 203.0.113.1 {port}'
# 카운터 쌓기: skip 에 든 규칙 번호(3·4·5·7)는 건드리지 않는다. 6번(DROP)은 ping 2개, 1번(lo)은 ping 2개(요청·응답 4패킷)
def TRAFFIC(skip='0'):
    return '\n'.join(['iptables -Z INPUT', f'S={skip}',
                      '[ "$S" = 3 ] || nc -z -w 2 -s 192.0.2.10 203.0.113.1 22',
                      '[ "$S" = 4 ] || nc -z -w 2 -s 203.0.113.50 203.0.113.1 80',
                      '[ "$S" = 5 ] || nc -z -w 2 -s 203.0.113.50 203.0.113.1 8080',
                      '[ "$S" = 7 ] || nc -z -w 2 -s 192.0.2.10 203.0.113.1 443',
                      'ping -c 2 -i 0.2 -W 1 -I 198.51.100.7 203.0.113.1 >/dev/null 2>&1',
                      'ping -c 2 -i 0.2 -W 1 127.0.0.1 >/dev/null 2>&1'])
S71 = SETUP()
INTRO = ('이 실습 서버의 방화벽(`INPUT` 체인)에는 규칙이 이미 들어 있습니다. 서버 주소는 `203.0.113.1` 이고, 접속해 오는 클라이언트 주소 '
         '`192.0.2.10`(관리망)·`198.51.100.7`·`203.0.113.50` 도 같은 서버에 붙어 있어 `nc -z -w 2 -s 출발지 203.0.113.1 포트` 처럼 출발지를 골라 접속해 볼 수 있습니다. '
         '(모든 패킷이 `lo` 로 오가므로 `lo` 허용 규칙은 `127.0.0.0/8` 출발지로 좁혀 두었습니다)')

b = SetBuilder(571, 'iptables 규칙 읽고 쓰기: 기본 정책·규칙 순서·카운터·REJECT 와 DROP',
               '실습 서버 방화벽 iptables 의 실제 규칙을 `iptables -S` 와 `iptables -L -n -v` 로 읽고 해석하는 연습입니다. 기본 정책, 허용되는 포트, 차단 대상, 규칙 순서 때문에 새는 접속, 한 번도 걸리지 않은 규칙을 찾아 직접 접속해 확인하고, 허용 규칙을 실제로 넣어 봅니다.',
               'linux-net', '네트워크', 47, 831, '🧱',
               [{"title": "iptables 매뉴얼", "url": "https://man7.org/linux/man-pages/man8/iptables.8.html"}, {"title": "iptables-extensions 매뉴얼", "url": "https://man7.org/linux/man-pages/man8/iptables-extensions.8.html"}], 5)

# 1
b.nt('INPUT 체인의 기본 정책', INTRO + '\n\n`iptables -S` 로 규칙을 보세요. `-P 체인 정책` 줄은 **어느 규칙에도 걸리지 않은 패킷을 어떻게 처리할지** 정한 기본 정책입니다. 서버로 들어오는 패킷을 다루는 **INPUT 체인의 기본 정책**(`ACCEPT` 나 `DROP` 같은 값)을 `/tmp/policy.txt` 에 저장하세요. (값만)',
     '`-P` 로 시작하는 줄 중 INPUT 에 대한 줄의 마지막 칸입니다.',
     "iptables -S\niptables -S INPUT | awk '$1 == \"-P\" {print $3}' > /tmp/policy.txt\ncat /tmp/policy.txt\n\n# 기본 정책이 DROP 이면 허용 규칙에 걸린 것만 들어올 수 있는 허용 목록(화이트리스트) 방식이다. ACCEPT 면 차단할 것만 적는다",
     S71, [chk('저장한 값이 실제 기본 정책과 같다', 'iptables -S INPUT | cmp -s - /var/tmp/.etude571_rules && p=$(iptables -S INPUT | awk \'$1 == "-P" {print $3}\'); [ -n "$p" ] && [ "$(cat /tmp/policy.txt 2>/dev/null | xargs)" = "$p" ]')])
# 2
b.nt('허용된 TCP 포트 찾기', INTRO + '\n\n`INPUT` 체인에서 **목적지 포트(`--dport`)를 지정해 ACCEPT 하는 규칙**의 포트를 모두 뽑아 **숫자 오름차순으로 한 줄에 하나씩** `/tmp/ports.txt` 에 저장하세요. (REJECT·DROP 규칙의 포트는 제외합니다)',
     '규칙을 한 줄씩 보여 주는 형식으로 본 뒤, ACCEPT 로 끝나는 줄만 고르고 그중 포트가 적힌 부분을 뽑아 숫자 순서로 정렬하세요.',
     "iptables -S INPUT | grep -- '-j ACCEPT' | grep -o 'dport [0-9]*' | awk '{print $2}' | sort -n > /tmp/ports.txt\ncat /tmp/ports.txt\n\n# 22(관리망에서만) 80 443 세 포트다. 8080 은 REJECT 라서 제외다",
     S71, [chk('포트 목록이 실제 허용 규칙과 같다', 'iptables -S INPUT | cmp -s - /var/tmp/.etude571_rules && a=$(iptables -S INPUT | grep -- "-j ACCEPT" | grep -o "dport [0-9]*" | awk \'{print $2}\' | sort -n | xargs); [ -n "$a" ] && [ "$(cat /tmp/ports.txt 2>/dev/null | xargs)" = "$a" ]')])
# 3
b.nt('차단된 호스트', INTRO + '\n\n`INPUT` 체인에는 **특정 한 호스트**를 통째로 DROP 하는 규칙이 하나 있습니다. 출발지(`-s`)로 지정된 그 주소를 `/tmp/blocked.txt` 에 저장하세요. (주소만, `/32` 는 붙여도 됩니다)',
     'DROP 으로 끝나는 규칙에서 출발지 값입니다.',
     "iptables -S INPUT | grep -- '-j DROP' | grep -o -- '-s [0-9./]*' | awk '{print $2}' > /tmp/blocked.txt\ncat /tmp/blocked.txt\n\n# /32 는 주소 하나만 뜻한다. -s 가 없는 DROP 이면 모든 출발지를 막는 규칙이니 주의한다. 직접 확인: nc -z -w 2 -s 198.51.100.7 203.0.113.1 443 은 시간 초과로 실패한다",
     S71, [chk('저장한 주소가 실제 차단 규칙의 출발지와 같다', 'iptables -S INPUT | cmp -s - /var/tmp/.etude571_rules && h=$(iptables -S INPUT | awk \'$NF == "DROP" && $3 == "-s" {print $4}\' | sed "s#/32\\$##"); [ -n "$h" ] && [ "$(sed "s#/32\\$##" /tmp/blocked.txt 2>/dev/null | xargs)" = "$h" ]')])
# 4
b.nt('한 번도 걸리지 않은 규칙', INTRO + '\n\nsetup 이 방화벽 카운터를 비운 뒤 접속 몇 개를 일으켜 두었습니다. `iptables -L INPUT -n -v --line-numbers` 로 보면 `pkts` 열이 그 규칙에 걸린 패킷 수입니다. **패킷이 한 번도 걸리지 않은(`pkts` 가 0인) 규칙의 번호**(`num`)를 `/tmp/unused.txt` 에 저장하세요. (번호만. 직접 접속을 일으키면 카운터가 바뀌니 먼저 읽으세요)',
     '`pkts` 열이 무엇을 세는지 보고, 그 값이 0 인 규칙을 찾으세요. 헤더 줄은 제외합니다.',
     "iptables -L INPUT -n -v --line-numbers\niptables -L INPUT -n -v --line-numbers | awk '$1 ~ /^[0-9]+$/ && $2 == 0 {print $1}' > /tmp/unused.txt\ncat /tmp/unused.txt\n\n# 번호는 setup 이 매번 고른다(3·4·5·7 중 하나). 그 규칙의 포트로는 접속이 한 번도 오지 않았다. 카운터는 규칙이 실제로 쓰이는지, 어느 규칙에 걸려 막히는지 보는 첫 단서다. 초기화는 iptables -Z",
     SETUP(TRAFFIC('$(shuf -n 1 -e 3 4 5 7)')),
     [chk('저장한 번호가 실제 카운터와 맞다', 'a=$(iptables -L INPUT -n -v --line-numbers | awk \'$1 ~ /^[0-9]+$/ && $2 == "0" {print $1}\' | xargs); [ -n "$a" ] && [ "$(cat /tmp/unused.txt 2>/dev/null | xargs)" = "$a" ]')])
# 5
b.nt('기본 정책에 걸려 버려진 패킷', INTRO + '\n\nsetup 이 카운터를 비운 뒤 접속과 ping 을 일으켜 두었습니다. `iptables -L INPUT -n -v` 의 맨 윗줄(`Chain INPUT (policy ...)`)은 기본 정책과 함께 **기본 정책 때문에 버려진 패킷 수**를 보여 줍니다. 그 패킷 수를 `/tmp/dropped.txt` 에 저장하세요. (숫자만)',
     '카운터를 함께 보여 주는 목록의 맨 윗줄 괄호 안에서, 기본 정책과 함께 적힌 수치를 찾으세요.',
     "iptables -L INPUT -n -v | head -1\niptables -L INPUT -n -v | head -1 | grep -o '[0-9]* packets' | cut -d' ' -f1 > /tmp/dropped.txt\ncat /tmp/dropped.txt\n\n# setup 이 관리망 주소에서 보낸 ping 이다. ICMP 를 허용하는 규칙이 없어 모두 기본 정책 DROP 에 걸렸다(수는 매번 3~7 중 하나). 계속 늘어나면 의도하지 않은 접속이 막히고 있는지 확인한다",
     SETUP(TRAFFIC(), 'ping -c "$(shuf -i 3-7 -n 1)" -i 0.2 -W 1 -I 192.0.2.10 203.0.113.1 >/dev/null 2>&1'),
     [chk('저장한 값이 실제 기본 정책 카운터와 같다', 'a=$(iptables -L INPUT -n -v | head -1 | sed -n "s/.*policy [A-Z]* \\([0-9]*\\) packets.*/\\1/p"); [ -n "$a" ] && [ "$(cat /tmp/dropped.txt 2>/dev/null | xargs)" = "$a" ]')])
# 6
b.nt('규칙 순서 때문에 새는 접속', INTRO + '\n\n서버에는 22·80·443·8080 포트가 떠 있습니다. 규칙은 **위에서부터 차례로** 검사하고 처음 맞는 규칙으로 끝납니다. 198.51.100.7 호스트를 차단한 규칙이 있지만, 이 호스트가 **새로 접속을 시도해도 여전히 허용되는 포트**가 하나 있습니다. 규칙 순서를 읽고 `198.51.100.7` 에서 직접 접속해 확인한 뒤 그 포트 번호를 `/tmp/leak.txt` 에 저장하세요. (규칙은 바꾸지 마세요)',
     '줄 번호와 함께 규칙을 보고, 차단 규칙보다 위에 있는 허용 규칙 중 출발지 제한이 없는 것을 찾으세요.',
     "iptables -L INPUT -n --line-numbers\nnc -z -w 2 -s 198.51.100.7 203.0.113.1 80 && echo 80 열림\nnc -z -w 2 -s 198.51.100.7 203.0.113.1 443 || echo 443 막힘\necho 80 > /tmp/leak.txt\n\n# 80 허용 규칙(4번)이 DROP 규칙(6번)보다 위에 있어 먼저 걸린다. 443 은 DROP 아래라 막히고, 22 는 관리망에서만 허용이다. (참고: 2번 ESTABLISHED 규칙이 위에 있어 차단 전에 맺어진 연결은 끊기지 않고 계속 통신한다.) 차단 규칙은 허용 규칙보다 위에 두어야 한다(-I 로 맨 앞에 삽입)",
     SETUP(' '.join(SRV(p, n) for p, n in [(22, 'ssh'), (80, 'web'), (443, 'tls'), (8080, 'admin')]) + ' sleep 0.5'),
     [chk('방화벽 규칙은 그대로다', 'iptables -S INPUT | cmp -s - /var/tmp/.etude571_rules'),
      chk('저장한 포트로 차단 호스트가 새로 접속된다', 'p=$(cat /tmp/leak.txt 2>/dev/null | xargs); case "$p" in ""|*[!0-9]*) false ;; *) ' + NC('198.51.100.7', '"$p"') + ' ;; esac')])
# 7
b.nt('허용 규칙 직접 넣기', INTRO + '\n\n서버에 DB(TCP `3306`)가 떠 있는데 관리망에서 접속이 되지 않습니다. `INPUT` 체인에 규칙을 넣어 **192.0.2.0/24 에서 오는 TCP 3306 접속을 허용(ACCEPT)** 하세요.\n- 관리망 밖(예: `203.0.113.50`)에서는 3306 이 계속 막혀야 합니다.\n- 기존 규칙과 기본 정책은 그대로 둡니다.\n- `nc -z -w 2 -s 192.0.2.10 203.0.113.1 3306` 으로 확인하세요.',
     '체인에 규칙을 더하는 옵션, 프로토콜(`-p`), 출발지(`-s`), 목적지 포트(`--dport`), 행동(`-j`) 순으로 필요한 것을 모두 적어 보세요. 넣은 위치가 앞의 차단 규칙에 막히지 않는지도 줄 번호로 확인하세요.',
     "iptables -A INPUT -s 192.0.2.0/24 -p tcp --dport 3306 -j ACCEPT\niptables -L INPUT -n --line-numbers\nnc -z -w 2 -s 192.0.2.10 203.0.113.1 3306 && echo ok\n\n# 순서가 중요하다. 이 규칙이 앞에 있는 DROP 규칙에 막히지 않는 위치인지 -L --line-numbers 로 확인한 뒤 필요하면 -I INPUT 번호 로 넣는다. 여기서는 6번 DROP 이 198.51.100.7 만 막으니 맨 끝(-A)이어도 관리망은 통한다. iptables 명령으로 넣은 규칙은 커널 메모리에만 있다. iptables-save 는 현재 규칙을 화면에 출력할 뿐이니, 재부팅 후에도 남기려면 iptables-save > 파일 로 저장해 두고 부팅 때 iptables-restore 로 불러오게 한다(저장 위치·방법은 배포판마다 다르다)",
     SETUP(SRV(3306, 'db') + ' sleep 0.5'),
     [chk('관리망에서 DB 포트에 접속된다', NC('192.0.2.10', 3306)),
      chk('관리망 밖에서는 DB 포트가 막힌다', '! ' + NC('203.0.113.50', 3306)),
      chk('DB 허용 규칙은 관리망 대역 전체를 여는 ACCEPT 하나다', 'r=$(iptables -S INPUT | grep -- "--dport 3306"); [ "$(printf "%s\\n" "$r" | grep -c .)" = 1 ] && printf "%s\\n" "$r" | grep -q -- " -s 192.0.2.0/24 " && printf "%s\\n" "$r" | grep -q -- " -j ACCEPT$"'),
      chk('기존 규칙과 기본 정책이 그대로다', '[ "$(iptables -S INPUT | grep -v -- "--dport 3306" | sort)" = "$(sort /var/tmp/.etude571_rules)" ]')])
# 8
b.choice('REJECT 와 DROP 의 증상', '서버에는 8080 포트로 오는 접속을 `REJECT --reject-with tcp-reset` 으로 거부하는 규칙이 있습니다. 클라이언트에서 이 포트로 접속하면 어떻게 보일까요?', 'DROP 이면 어떻게 보였을지와 비교해 보세요.',
         ["RST 를 받아 바로 연결 거부(refused) 오류가 난다", "응답이 없어 한참 기다린 뒤 시간 초과(timeout)가 난다", "연결은 맺어지지만 요청에 대한 응답이 오지 않는다", "서버가 접속을 받아 HTTP 오류를 보낸 뒤 곧바로 끊는다"], 0,
         'REJECT 는 거부 응답(TCP RST)을 돌려보내 클라이언트가 즉시 연결 거부를 봅니다. DROP 은 아무 응답 없이 버려서 클라이언트는 시간 초과까지 기다립니다. 포트가 열려 있지 않을 때도 refused 가 나므로, 증상만으로는 REJECT 인지 리스닝 없음인지 구별되지 않습니다.')
# 9
b.fill('규칙을 맨 앞에 넣기', '198.51.100.7 호스트를 차단하는 규칙을 **INPUT 체인의 1번 위치(맨 앞)** 에 끼워 넣으려 합니다. 빈칸에 들어갈 옵션을 채우세요.', '규칙이 검사되는 순서를 바꾸려면 어느 위치에 넣는지가 중요합니다. `man iptables` 의 옵션 목록을 보세요.',
       'iptables -{0} INPUT 1 -s 198.51.100.7 -j DROP', ['I', 'A', 'D', 'F'], [0],
       '`-I` 는 지정한 위치에 규칙을 끼워 넣어(위치 생략 시 맨 앞) 기존 규칙보다 먼저 검사하게 합니다. `-A` 는 맨 끝에 덧붙이므로 앞의 허용 규칙에 먼저 걸립니다. `-D` 는 삭제, `-F` 는 모든 규칙 비우기입니다.')
# 10
b.order('원격 서버의 방화벽을 안전하게 바꾸기', 'SSH 로 접속한 서버의 INPUT 기본 정책을 `DROP` 으로 바꾸는 작업을 합니다. 잘못하면 내 접속까지 끊겨 되돌릴 수 없습니다. 접속이 끊기지 않게 올바른 순서로 놓으세요. 되돌릴 수 있는 상태를 먼저 확보한 뒤 진행합니다.', '이미 열려 있는 내 접속이 끝까지 살아 있으려면 무엇이 정책 변경보다 먼저 필요한지 생각해 보세요.',
        ['기본 정책을 DROP 으로 바꾼다', '현재 규칙을 파일로 저장해 둔다', '새 SSH 연결이 되는지 다른 창에서 확인한 뒤 영구 저장한다', '내 접속을 허용하는 규칙(관리망 22번)을 추가한다'], [1, 3, 0, 2],
        '백업을 먼저 해 두면 실수해도 복원할 수 있습니다. 허용 규칙을 정책 변경보다 먼저 넣어야 내 접속이 끊기지 않고, 정책을 바꾼 뒤에는 새 접속이 되는지 확인한 다음에 영구 저장해야 잘못된 설정이 재부팅 후까지 남지 않습니다.')

if __name__ == '__main__':
    preview(b)
