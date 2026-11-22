import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 571: iptables 규칙 읽기와 쓰기. 명세: docs/specs/spec_gap_set571.md
# 샌드박스 linux(비특권, NET_ADMIN 없음, iptables 없음). 규칙을 실제로 넣을 수 없어 iptables -S / -L 샘플 출력을 읽는 문제와, 넣을 명령을 파일에 적는 문제로 구성한다.

S71 = """rm -f /tmp/*.txt /tmp/*.log
cat > /tmp/rules.log <<'EOF'
-P INPUT DROP
-P FORWARD DROP
-P OUTPUT ACCEPT
-A INPUT -i lo -j ACCEPT
-A INPUT -m conntrack --ctstate RELATED,ESTABLISHED -j ACCEPT
-A INPUT -s 192.0.2.0/24 -p tcp -m tcp --dport 22 -j ACCEPT
-A INPUT -p tcp -m tcp --dport 80 -j ACCEPT
-A INPUT -p tcp -m tcp --dport 8080 -j REJECT --reject-with tcp-reset
-A INPUT -s 198.51.100.7/32 -j DROP
-A INPUT -p tcp -m tcp --dport 443 -j ACCEPT
EOF
cat > /tmp/list.log <<'EOF'
Chain INPUT (policy DROP 15 packets, 900 bytes)
num   pkts bytes target     prot opt in     out     source               destination
1     120K 9000K ACCEPT     all  --  lo     *       0.0.0.0/0            0.0.0.0/0
2    3200K  480M ACCEPT     all  --  *      *       0.0.0.0/0            0.0.0.0/0            ctstate RELATED,ESTABLISHED
3       45  2700 ACCEPT     tcp  --  *      *       192.0.2.0/24         0.0.0.0/0            tcp dpt:22
4      900 54000 ACCEPT     tcp  --  *      *       0.0.0.0/0            0.0.0.0/0            tcp dpt:80
5        0     0 REJECT     tcp  --  *      *       0.0.0.0/0            0.0.0.0/0            tcp dpt:8080 reject-with tcp-reset
6      210 12600 DROP       all  --  *      *       198.51.100.7         0.0.0.0/0
7       30  1800 ACCEPT     tcp  --  *      *       0.0.0.0/0            0.0.0.0/0            tcp dpt:443
EOF
true"""

b = SetBuilder(571, 'iptables 규칙 읽고 쓰기: 기본 정책·규칙 순서·카운터·REJECT 와 DROP',
               '서버 방화벽 iptables 의 규칙 목록(-S, -L -n -v)을 읽고 해석하는 연습입니다. 기본 정책, 허용되는 포트, 차단 대상, 규칙 순서 때문에 새는 접속, 한 번도 걸리지 않은 규칙을 찾아내고, 허용 규칙을 직접 적어 봅니다. 샌드박스에서는 방화벽을 바꿀 권한이 없어 샘플 출력을 읽고 명령을 파일에 적는 방식입니다.',
               'linux', '네트워크', 47, 831, '🧱',
               [{"title": "iptables 매뉴얼", "url": "https://man7.org/linux/man-pages/man8/iptables.8.html"}, {"title": "iptables-extensions 매뉴얼", "url": "https://man7.org/linux/man-pages/man8/iptables-extensions.8.html"}], 5)

# 1
b.nt('INPUT 체인의 기본 정책', '`/tmp/rules.log` 는 어떤 서버에서 `iptables -S` 로 뽑은 규칙입니다. `-P 체인 정책` 줄은 **어느 규칙에도 걸리지 않은 패킷을 어떻게 처리할지** 정한 기본 정책입니다. 서버로 들어오는 패킷을 다루는 **INPUT 체인의 기본 정책**(`ACCEPT` 나 `DROP` 같은 값)을 `/tmp/policy.txt` 에 저장하세요. (값만)',
     '`-P` 로 시작하는 줄 중 INPUT 에 대한 줄의 마지막 칸입니다.',
     "cat /tmp/rules.log\ngrep '^-P INPUT' /tmp/rules.log | awk '{print $3}' > /tmp/policy.txt\ncat /tmp/policy.txt\n\n# 기본 정책이 DROP 이면 허용 규칙에 걸린 것만 들어올 수 있는 허용 목록(화이트리스트) 방식이다. ACCEPT 면 차단할 것만 적는다",
     S71, [chk('저장한 값이 맞다', '[ "$(cat /tmp/policy.txt)" = DROP ]')])
# 2
b.nt('허용된 TCP 포트 찾기', '`/tmp/rules.log` 에서 **목적지 포트(`--dport`)를 지정해 ACCEPT 하는 규칙**의 포트를 모두 뽑아 **숫자 오름차순으로 한 줄에 하나씩** `/tmp/ports.txt` 에 저장하세요. (REJECT·DROP 규칙의 포트는 제외합니다)',
     '먼저 ACCEPT 로 끝나는 줄만 고른 뒤, 그중 포트가 적힌 부분을 뽑아 숫자 순서로 정렬하세요.',
     "grep -- '-j ACCEPT' /tmp/rules.log | grep -o 'dport [0-9]*' | awk '{print $2}' | sort -n > /tmp/ports.txt\ncat /tmp/ports.txt\n\n# 22(관리망에서만) 80 443 세 포트다. 8080 은 REJECT 라서 제외다",
     S71, [chk('포트 목록이 맞다', '[ "$(tr "\\n" " " < /tmp/ports.txt | xargs)" = "22 80 443" ]')])
# 3
b.nt('차단된 호스트', '`/tmp/rules.log` 에는 **특정 한 호스트**를 통째로 DROP 하는 규칙이 하나 있습니다. 출발지(`-s`)로 지정된 그 주소를 `/tmp/blocked.txt` 에 저장하세요. (주소만, `/32` 는 붙여도 됩니다)',
     'DROP 으로 끝나는 줄에서 `-s` 다음 값입니다.',
     "grep -- '-j DROP' /tmp/rules.log | grep -o -- '-s [0-9./]*' | awk '{print $2}' > /tmp/blocked.txt\ncat /tmp/blocked.txt\n\n# /32 는 주소 하나만 뜻한다. -s 가 없는 DROP 이면 모든 출발지를 막는 규칙이니 주의한다",
     S71, [chk('저장한 값이 맞다', 'grep -q "^198\\.51\\.100\\.7\\(/32\\)\\?$" /tmp/blocked.txt')])
# 4
b.nt('한 번도 걸리지 않은 규칙', '`/tmp/list.log` 는 같은 서버에서 `iptables -L INPUT -n -v --line-numbers` 로 뽑은 결과입니다. `pkts` 는 그 규칙에 걸린 패킷 수입니다. **패킷이 한 번도 걸리지 않은(`pkts` 가 0인) 규칙의 번호**(`num`)를 `/tmp/unused.txt` 에 저장하세요. (번호만)',
     '`pkts` 열이 무엇을 세는지 보고, 그 값이 비어 있는 규칙을 찾으세요. 헤더 줄은 제외합니다.',
     "cat /tmp/list.log\nawk '$1 ~ /^[0-9]+$/ && $2 == 0 {print $1}' /tmp/list.log > /tmp/unused.txt\ncat /tmp/unused.txt\n\n# 5번(8080 REJECT)에 한 번도 접속이 오지 않았다. 카운터는 규칙이 실제로 쓰이는지, 어느 규칙에 걸려 막히는지 보는 첫 단서다. 초기화는 iptables -Z",
     S71, [chk('저장한 값이 맞다', '[ "$(cat /tmp/unused.txt)" = 5 ]')])
# 5
b.nt('기본 정책에 걸려 버려진 패킷', '`/tmp/list.log` 맨 윗줄(`Chain INPUT (policy ...)`)은 기본 정책과 함께 **기본 정책 때문에 버려진 패킷 수**를 보여 줍니다. 그 패킷 수를 `/tmp/dropped.txt` 에 저장하세요. (숫자만)',
     '맨 윗줄 괄호 안에서 기본 정책과 함께 적힌 수치를 찾으세요.',
     "head -1 /tmp/list.log | grep -o '[0-9]* packets' | cut -d' ' -f1 > /tmp/dropped.txt\ncat /tmp/dropped.txt\n\n# 15 패킷. 어느 규칙도 허용하지 않은 접속 시도가 이 정도 있었다는 뜻이다. 계속 늘어나면 의도하지 않은 접속이 막히고 있는지 확인한다",
     S71, [chk('저장한 값이 맞다', '[ "$(cat /tmp/dropped.txt)" = 15 ]')])
# 6
b.nt('규칙 순서 때문에 새는 접속', '`/tmp/rules.log` 의 규칙은 **위에서부터 차례로** 검사하고 처음 맞는 규칙으로 끝납니다. 198.51.100.7 호스트를 차단한 규칙이 있지만, 이 호스트가 **새로 접속을 시도해도 여전히 허용되는 포트**가 하나 있습니다. 그 포트 번호를 `/tmp/leak.txt` 에 저장하세요. (22 번은 관리망(192.0.2.0/24)에서만 허용이라 해당하지 않습니다)',
     '차단 규칙의 위치를 기준으로, 그보다 위에 있는 허용 규칙을 보세요.',
     "cat -n /tmp/rules.log\necho 80 > /tmp/leak.txt\ncat /tmp/leak.txt\n\n# 80 허용 규칙이 DROP 규칙보다 위에 있어 먼저 걸린다. 443 은 DROP 아래라 막힌다. (참고: 2번 ESTABLISHED 규칙이 위에 있어 차단 전에 맺어진 연결은 끊기지 않고 계속 통신한다.) 차단 규칙은 허용 규칙보다 위에 두어야 한다(-I 로 맨 앞에 삽입)",
     S71, [chk('저장한 값이 맞다', '[ "$(cat /tmp/leak.txt)" = 80 ]')])
# 7
b.nt('허용 규칙 직접 적기', '위 서버의 DB 포트로 접속하는 관리망 접속을 허용해야 합니다. 샌드박스에서는 실제로 방화벽을 바꿀 수 없으니, 적용할 **iptables 명령 한 줄**을 `/tmp/new_rule.txt` 에 적으세요.\n- INPUT 체인에 추가\n- **192.0.2.0/24 에서 오는 TCP 3306 포트** 접속을 허용(ACCEPT)',
     '체인에 규칙을 더하는 옵션, 프로토콜(`-p`), 출발지(`-s`), 목적지 포트(`--dport`), 행동(`-j`) 순으로 필요한 것을 모두 적어 보세요.',
     "echo 'iptables -A INPUT -s 192.0.2.0/24 -p tcp --dport 3306 -j ACCEPT' > /tmp/new_rule.txt\ncat /tmp/new_rule.txt\n\n# 순서가 중요하다. 이 규칙이 앞에 있는 DROP 규칙에 막히지 않는 위치인지 -L --line-numbers 로 확인한 뒤 필요하면 -I INPUT 번호 로 넣는다",
     S71, joined('/tmp/new_rule.txt', [chk('INPUT 에 추가·삽입하는 명령이다', 'grep -Eq "iptables .*-[AI] INPUT" /tmp/new_rule.txt'), chk('출발지가 192.0.2.0/24 다', 'grep -Eq -- "(-s|--source|--src) 192\\.0\\.2\\.0/(24|255\\.255\\.255\\.0)( |$)" /tmp/new_rule.txt'), chk('프로토콜과 포트가 맞다', 'grep -Eq -- "-p tcp" /tmp/new_rule.txt && grep -Eq -- "(--dport|--destination-port) 3306( |$)" /tmp/new_rule.txt'), chk('ACCEPT 다', 'grep -q -- "-j ACCEPT" /tmp/new_rule.txt'), chk('주석이 아닌 명령이 한 줄이다', '[ "$(grep -cvE "^[[:space:]]*(#|$)" /tmp/new_rule.txt)" = 1 ]')]))
# 8
b.choice('REJECT 와 DROP 의 증상', '서버에는 8080 포트로 오는 접속을 `REJECT --reject-with tcp-reset` 으로 거부하는 규칙이 있습니다. 클라이언트에서 이 포트로 접속하면 어떻게 보일까요?', 'DROP 이면 어떻게 보였을지와 비교해 보세요.',
         ['바로 연결 거부(refused) 오류가 난다', '응답이 없어 한참 후 시간 초과가 난다', '연결은 되지만 응답이 오지 않는다', '서버가 접속을 받고 곧바로 끊는다'], 0,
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
