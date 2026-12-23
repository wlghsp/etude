import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 679: 단원 52(명령어 한 줄씩 2: 로그·쉘·텍스트)의 짝 실습 2탄. 641(링크·신호·날짜)과 651·662(로그 구간·curl·trap·ssh -G·glob)에서 다루지 않은 것만 골랐다.
# 비교한 기존 세트: 리눅스 터미널 전체 목록 + 641~677 파일. 겹침을 피한 지점:
#  - 키 복원: 75(키 쌍 만들기·지문)·124(.ssh 권한·known_hosts 지우기)는 "새로 만들기/지우기". 여기는 .pub 를 잃은 개인키에서 공개키를 되살리고, 주석이 뒤바뀐 authorized_keys 에서 지문으로 줄을 찾는다.
#  - known_hosts 조회: 124 는 한 서버 지우기. 여기는 해시된 파일에서 이름 목록 중 등록 안 된 것만 -F 종료 코드로 가린다.
#  - 포트: 4·18·644 는 ss/netstat 로 "열린 포트 보기", 36 은 한 포트 nc 접속. 여기는 nc -z 로 범위를 훑고, 127.0.0.2 에만 열린 포트(ss 에는 보이지만 접속은 안 됨)를 가려낸다.
#  - hosts: 10·18·36·81·235 는 등록·별칭·백업. 여기는 앞 줄이 이겨서 새 줄이 가려지는 문제를, 별칭은 살리며 고친다(/etc/hosts 는 sed -i 가 안 되는 파일).
#  - ip 출력: 235 는 loopback 한 줄 읽기. 여기는 ip -4 -o addr 샘플에서 secondary 를 빼고 이름·주소를 뽑는 스크립트(다른 샘플로도 채점).
#  - case: 649 는 start|stop|status 단어 분기. 여기는 확장자 glob 패턴의 순서(*.tar.gz 가 *.gz 보다 앞)와 공백 든 이름.
#  - while read: 643 은 헤더 건너뛰기. 여기는 마지막 줄 개행 없음과 루프 안 명령이 stdin 을 먹는 문제(ssh 와 같은 증상).
#  - script: 21·652 는 tee. 여기는 파이프로 가면 출력이 달라지는 프로그램을 터미널에서 본 그대로 기록한다(script -c).
# 샌드박스(etude-linux, Ubuntu 22.04) 학습자는 root. bzip2·sshd 는 없다. 체크는 pid 파일과 [x]yz 방식만 쓴다.

CLEAN = ("for f in /srv/lab/*.pid; do kill $(cat $f) 2>/dev/null; done; pkill -x perl 2>/dev/null; "
         "rm -rf /srv/lab /root/.ssh/known_hosts /tmp/*.txt /tmp/*.sh /tmp/*.log /tmp/.*sample* /tmp/.u*; mkdir -p /srv/lab")

KEYS = CLEAN + r"""; mkdir -p /srv/lab/keys && cd /srv/lab/keys
for n in ci deploy backup; do ssh-keygen -q -t ed25519 -N '' -C "$n@example.com" -f $n; done
{ printf '%s %s deploy@example.com\n' $(cut -d' ' -f1,2 ci.pub); printf '%s %s ci@example.com\n' $(cut -d' ' -f1,2 deploy.pub); cat backup.pub; } > /srv/lab/authorized_keys
ssh-keygen -lf deploy | awk '{print $2}' > /srv/lab/.deploy.fp
rm -f /srv/lab/keys/*.pub"""

KNOWN = CLEAN + r"""; mkdir -p /root/.ssh && chmod 700 /root/.ssh
ssh-keygen -q -t ed25519 -N '' -f /tmp/.hk_sample && K=$(cut -d' ' -f1,2 /tmp/.hk_sample.pub)
for h in web1 web2 web3 db1 cache1; do echo "$h.example.com $K"; done > /root/.ssh/known_hosts
ssh-keygen -H -f /root/.ssh/known_hosts >/dev/null 2>&1; rm -f /root/.ssh/known_hosts.old /tmp/.hk_sample /tmp/.hk_sample.pub
printf '%s\n' web1.example.com web4.example.com web2.example.com db2.example.com db1.example.com cache2.example.com > /srv/lab/servers.txt"""

# 127.0.0.1 로 접속되는 포트: 9103 9104 9107 9109. 9105 는 127.0.0.2 에만 연다.
PORTS = CLEAN + r"""
L() { setsid perl -MIO::Socket::INET -e '$s=IO::Socket::INET->new(Listen=>5,LocalAddr=>$ARGV[0],LocalPort=>$ARGV[1],ReuseAddr=>1) or die; while(1){$c=$s->accept; close $c if $c}' "$1" "$2" </dev/null >/dev/null 2>&1 & echo $! >> /srv/lab/ports.pid; }
L 127.0.0.1 9103; L 127.0.0.1 9104; L 127.0.0.2 9105; L 127.0.0.1 9107; L 0.0.0.0 9109
sleep 1"""

HOSTS = CLEAN + r"""; grep -v 'example.com' /etc/hosts > /tmp/.hosts_sample; cat /tmp/.hosts_sample > /etc/hosts
printf '192.0.2.10 api.example.com legacy.example.com\n192.0.2.30 db.example.com\n198.51.100.20 api.example.com\n' >> /etc/hosts"""

IPADDR = CLEAN + r"""; cat > /srv/lab/ip_addr.txt <<'EOF'
1: lo    inet 127.0.0.1/8 scope host lo\       valid_lft forever preferred_lft forever
2: eth0    inet 192.0.2.15/24 brd 192.0.2.255 scope global eth0\       valid_lft forever preferred_lft forever
2: eth0    inet 198.51.100.7/24 brd 198.51.100.255 scope global secondary eth0\       valid_lft forever preferred_lft forever
3: docker0    inet 203.0.113.1/24 brd 203.0.113.255 scope global docker0\       valid_lft forever preferred_lft forever
4: eth1    inet 192.0.2.77/26 brd 192.0.2.127 scope global dynamic eth1\       valid_lft 86398sec preferred_lft 86398sec
EOF"""

CSV = CLEAN + r"""; printf 'name,team,shell\nalice,infra,/bin/bash\nbob,dba,/bin/sh\ncarol,net,/bin/bash\ndave,infra,/bin/zsh' > /srv/lab/users.csv
printf '#!/bin/bash\ncat >/dev/null\necho "$1" >> /srv/lab/probe.log\n' > /srv/lab/probe.sh; chmod +x /srv/lab/probe.sh
cat > /srv/lab/provision.sh <<'EOF'
#!/bin/bash
# 사용법: provision.sh 명단.csv   (첫 줄은 머리글: name,team,shell)
mkdir -p /srv/lab/out
{
  read header
  while IFS=, read name team shell; do
    /srv/lab/probe.sh "$name"
    printf '%s\n%s\n' "$team" "$shell" > "/srv/lab/out/$name.info"
  done
} < "$1"
EOF
chmod +x /srv/lab/provision.sh; md5sum /srv/lab/probe.sh > /srv/lab/.probe.sum"""

DIAG = CLEAN + r"""; printf '#!/bin/bash\necho $$ > /srv/lab/diag.last\nif [ -t 1 ]; then echo "TTY MODE pid=$$"; else echo "PIPE MODE pid=$$"; fi\n' > /srv/lab/diag.sh"""

b = SetBuilder(679, '한 줄씩 손연습 2: SSH 키와 known_hosts, 포트 훑기, hosts 순서, 텍스트·쉘 스크립트 다루기',
               '앞 단원에서 한 줄씩 읽어 본 로그·쉘·텍스트 도구를 터미널에서 직접 써 봅니다. 공개키를 잃은 개인키에서 키를 되살려 등록된 줄을 지문으로 찾고, 해시된 known_hosts 에서 등록 안 된 서버를 가려내고, 포트 범위를 훑어 실제로 접속되는 것만 고르고, 앞 줄에 가려진 hosts 항목을 고치고, ip 출력에서 주소를 뽑고, 확장자별로 풀어 주는 case 스크립트와 CSV 를 안전하게 읽는 루프, 터미널에서 본 그대로 기록하는 script 까지 다룹니다.',
               'linux', '리눅스', 52, 40, '🔑',
               [{"title": "ssh-keygen(1)", "url": "https://man7.org/linux/man-pages/man1/ssh-keygen.1.html"},
                {"title": "nc(1) OpenBSD netcat", "url": "https://man.openbsd.org/nc.1"},
                {"title": "hosts(5)", "url": "https://man7.org/linux/man-pages/man5/hosts.5.html"},
                {"title": "script(1)", "url": "https://man7.org/linux/man-pages/man1/script.1.html"}], 3)

# 1
b.nt('잃어버린 공개키 되살리고 등록된 줄 찾기',
     '`/srv/lab/keys/deploy` 개인키만 남고 `deploy.pub` 가 사라졌습니다. 서버 쪽 등록 목록은 `/srv/lab/authorized_keys` 에 3줄 있습니다.\n\n1. 개인키에서 공개키를 다시 뽑아 `/srv/lab/keys/deploy.pub` 에 저장하세요.\n2. 이 키가 등록된 **줄 번호**를 `/tmp/keyline.txt` 에 저장하세요. (번호만. 줄 끝의 이름표(주석)는 사람이 아무렇게나 적은 것이라 믿을 수 없습니다.)\n\n개인키와 목록 파일은 고치지 마세요.',
     '`ssh-keygen` 에는 개인키에서 공개키를 계산해 내는 옵션이 있습니다. 어느 줄인지는 이름표가 아니라 키 자체(또는 지문)가 같은지로 가립니다. 지문은 파일에 든 모든 키에 대해 한꺼번에 볼 수도 있습니다.',
     "cd /srv/lab\nssh-keygen -y -f keys/deploy > keys/deploy.pub\nssh-keygen -lf keys/deploy.pub     # 지문 하나\nssh-keygen -lf authorized_keys     # 줄마다 지문, 같은 것이 몇 번째인지 본다\nawk -v k=\"$(cut -d' ' -f2 keys/deploy.pub)\" '$2==k{print NR}' authorized_keys > /tmp/keyline.txt\ncat /tmp/keyline.txt\n\n# -y 는 개인키에서 공개키를 다시 계산한다(이름표는 안 붙는다). 이름표(deploy@…)는 믿지 말고 키 본문·지문으로 비교한다",
     KEYS, [chk('공개키가 개인키와 짝이 맞다', 'K=/srv/lab/keys/deploy; [ -s $K.pub ] && [ "$(ssh-keygen -y -f $K 2>/dev/null | cut -d" " -f1,2)" = "$(cut -d" " -f1,2 $K.pub)" ]'),
            chk('저장한 줄 번호가 맞다', 'K=/srv/lab/keys/deploy; e=$(awk -v k="$(ssh-keygen -y -f $K 2>/dev/null | cut -d" " -f2)" \'$2==k{print NR}\' /srv/lab/authorized_keys); [ -n "$e" ] && [ "$(tr -d " \\n" < /tmp/keyline.txt 2>/dev/null)" = "$e" ]'),
            chk('개인키와 목록은 그대로다', '[ "$(ssh-keygen -lf /srv/lab/keys/deploy 2>/dev/null | cut -d" " -f2)" = "$(cat /srv/lab/.deploy.fp)" ] && [ "$(wc -l < /srv/lab/authorized_keys)" -eq 3 ]')])
# 2
b.nt('해시된 known_hosts 에서 등록 안 된 서버 가리기',
     '`/root/.ssh/known_hosts` 는 서버 이름이 해시되어 있어 눈으로 읽을 수 없습니다. 점검 대상 서버 목록이 `/srv/lab/servers.txt` 에 있습니다.\n\n이 중 known_hosts 에 **아직 등록되지 않은**(한 번도 접속한 적 없는) 서버 이름만 한 줄에 하나씩 `/tmp/new_hosts.txt` 에 저장하세요. known_hosts 파일은 고치지 마세요.',
     '이름을 묻는 `ssh-keygen` 의 조회 옵션은 해시된 파일에서도 이름으로 찾아 줍니다. 찾았는지 못 찾았는지는 종료 코드로도 알 수 있어서 반복문에 쓰기 좋습니다.',
     "for h in $(cat /srv/lab/servers.txt); do\n  ssh-keygen -F \"$h\" >/dev/null || echo \"$h\"\ndone > /tmp/new_hosts.txt\ncat /tmp/new_hosts.txt\n\n# -F 는 이름으로 찾아 출력하고, 없으면 종료 코드 1. 해시된 파일은 grep 으로 이름을 찾을 수 없다",
     KNOWN, [chk('목록을 저장했다', '[ -s /tmp/new_hosts.txt ]'),
             chk('등록 안 된 서버만 정확히 들어 있다', 'for h in $(cat /srv/lab/servers.txt); do ssh-keygen -F "$h" -f /root/.ssh/known_hosts >/dev/null 2>&1 || echo "$h"; done | sort > /tmp/.exp_sample; tr -d "\\r" < /tmp/new_hosts.txt | grep -v "^$" | sort -u | cmp -s - /tmp/.exp_sample'),
             chk('known_hosts 는 그대로다', '[ "$(wc -l < /root/.ssh/known_hosts)" -eq 5 ] && ! grep -q "example.com" /root/.ssh/known_hosts')])
# 3
b.nt('포트 범위를 훑어 실제로 접속되는 것만 고르기',
     '이 서버에서 `127.0.0.1` 의 **9100~9110** 포트를 하나씩 접속해 보고, **실제로 연결되는** 포트 번호만 오름차순으로 한 줄에 하나씩 `/tmp/open_ports.txt` 에 저장하세요. (번호만)\n\n"열려 있다고 표시되는 것"과 "접속이 되는 것"이 같지 않을 수 있습니다.',
     '`ss -ltn` 은 소켓이 어느 주소에서 기다리는지 보여 줄 뿐입니다. 이 문제는 접속이 되는지를 묻습니다. `nc` 에는 데이터를 보내지 않고 연결만 시험하는 옵션이 있고, 포트 범위도 줄 수 있습니다(`man nc`).',
     "for p in $(seq 9100 9110); do\n  nc -z -w1 127.0.0.1 $p && echo $p\ndone > /tmp/open_ports.txt\ncat /tmp/open_ports.txt\nss -ltn | grep 910    # 비교: 9105 는 127.0.0.2 에서만 기다리므로 127.0.0.1 로는 접속이 안 된다\n\n# nc -z 는 연결만 시험(성공 0, 실패 1). nc -z 127.0.0.1 9100-9110 처럼 범위도 되지만 성공 줄은 -v 를 줄 때만 stderr 로 나온다",
     PORTS, [chk('목록을 저장했다', '[ -s /tmp/open_ports.txt ]'),
             chk('접속되는 포트만 오름차순으로 들어 있다', 'for p in $(seq 9100 9110); do nc -z -w1 127.0.0.1 $p >/dev/null 2>&1 && echo $p; done > /tmp/.exp_sample; tr -d "\\r " < /tmp/open_ports.txt | grep -v "^$" | cmp -s - /tmp/.exp_sample'),
             chk('열려 있어야 할 서비스는 그대로 떠 있다', 'nc -z -w1 127.0.0.1 9103 && nc -z -w1 127.0.0.2 9105')])
# 4
b.nt('앞 줄에 가려진 hosts 항목 고치기',
     '새 API 서버(`198.51.100.20`)를 `/etc/hosts` 맨 아래에 추가했는데 `api.example.com` 이 계속 옛 서버(`192.0.2.10`)로 풀립니다. `getent hosts api.example.com` 으로 확인해 보세요(일치하는 줄이 모두 나오는데, 접속할 때 쓰이는 주소는 **첫 줄**입니다. 같은 줄에 적힌 별칭은 이름이 겹치는 다른 줄에도 합쳐져 보이므로 새 IP 줄에 `legacy.example.com` 이 함께 나와도 놀라지 마세요).\n\n`api.example.com` 이 `198.51.100.20` 으로 풀리게 고치세요. 단 옛 줄에 같이 적힌 `legacy.example.com` 은 계속 `192.0.2.10` 이어야 하고, `db.example.com` 도 그대로여야 합니다.',
     '같은 이름이 여러 줄에 있으면 어느 줄이 쓰이는지부터 생각해 보세요. 옛 줄 전체를 지우면 같이 적힌 다른 이름까지 사라집니다. 참고로 `/etc/hosts` 는 컨테이너가 직접 붙여 둔 파일이라 `sed -i` 로 고치면 "Device or resource busy" 가 날 수 있습니다.',
     "getent hosts api.example.com        # 첫 줄이 192.0.2.10 (먼저 나온 줄이 이긴다)\nsed 's/ api.example.com / /' /etc/hosts > /tmp/hosts.new\ncat /tmp/hosts.new > /etc/hosts    # sed -i 는 mv 를 쓰는데 /etc/hosts 는 마운트라 실패한다\ngetent hosts api.example.com legacy.example.com db.example.com\n\n# 옛 줄에서 api 이름만 빼면 legacy 는 그대로 옛 IP, api 는 아래 새 줄로 풀린다. 새 줄을 위로 올려도 된다",
     HOSTS, [chk('api 가 새 서버로 풀린다', '[ "$(getent ahostsv4 api.example.com | awk "NR==1{print \\$1}")" = "198.51.100.20" ]'),
             chk('legacy 와 db 는 그대로다', '[ "$(getent ahostsv4 legacy.example.com | awk "NR==1{print \\$1}")" = "192.0.2.10" ] && [ "$(getent ahostsv4 db.example.com | awk "NR==1{print \\$1}")" = "192.0.2.30" ]')])
# 5
b.nt('ip 출력에서 이름과 주소만 뽑는 스크립트',
     '`ip -4 -o addr` 를 저장해 둔 `/srv/lab/ip_addr.txt` 가 있습니다(한 인터페이스 주소가 한 줄). `/tmp/ifaddr.sh 파일` 을 만드세요. 주어진 파일에서 **loopback(`lo`) 과 secondary(보조) 주소를 뺀** 줄마다 `이름 주소/접두사` 를 입력 순서대로 한 줄씩 출력해야 합니다. 예: `eth0 192.0.2.15/24`\n\n채점은 이 샘플과 다른 샘플 파일로도 스크립트를 실행해 봅니다.',
     '필드를 나누는 도구(`awk`)를 쓰면 편합니다. 어느 칸에 이름이 있고 어느 칸이 주소인지, 보조 주소임을 알려 주는 낱말이 줄 어디에 나오는지 샘플을 눈으로 먼저 보세요.',
     "cat > /tmp/ifaddr.sh <<'EOF'\n#!/bin/bash\nawk '$2 != \"lo\" && !/ secondary / { print $2, $4 }' \"$1\"\nEOF\nbash /tmp/ifaddr.sh /srv/lab/ip_addr.txt\n\n# ip -o 한 줄: 번호: 이름 inet 주소/접두사 brd … scope global [secondary|dynamic] 이름\\ … 둘째 칸이 이름, 넷째 칸이 주소. secondary 가 붙은 줄은 보조 주소",
     IPADDR, [chk('스크립트가 있다', '[ -s /tmp/ifaddr.sh ]'),
              chk('샘플 결과가 맞다', 'bash /tmp/ifaddr.sh /srv/lab/ip_addr.txt 2>/dev/null </dev/null | awk \'{print $1" "$2}\' > /tmp/.out_sample; printf "eth0 192.0.2.15/24\\ndocker0 203.0.113.1/24\\neth1 192.0.2.77/26\\n" | cmp -s - /tmp/.out_sample'),
              chk('다른 샘플에서도 맞다', 'printf "%s\\n" "1: lo    inet 127.0.0.1/8 scope host lo\\\\       valid_lft forever preferred_lft forever" "2: ens3    inet 203.0.113.5/24 brd 203.0.113.255 scope global dynamic noprefixroute ens3\\\\       valid_lft 3000sec preferred_lft 3000sec" "2: ens3    inet 198.51.100.6/24 brd 198.51.100.255 scope global secondary ens3\\\\       valid_lft forever preferred_lft forever" "2: ens3    inet 198.51.100.9/24 brd 198.51.100.255 scope global secondary ens3\\\\       valid_lft forever preferred_lft forever" "5: br-1a2b3c    inet 192.0.2.1/16 brd 192.0.255.255 scope global br-1a2b3c\\\\       valid_lft forever preferred_lft forever" > /tmp/.ip_sample2; bash /tmp/ifaddr.sh /tmp/.ip_sample2 2>/dev/null </dev/null | awk \'{print $1" "$2}\' > /tmp/.out_sample; printf "ens3 203.0.113.5/24\\nbr-1a2b3c 192.0.2.1/16\\n" | cmp -s - /tmp/.out_sample')])
# 6
b.nt('확장자별로 풀어 주는 case 스크립트',
     '`/tmp/unpack.sh 파일 대상폴더` 를 만드세요. 파일 이름의 **확장자 패턴을 `case` 로 나눠** 대상 폴더에 풀어야 합니다.\n\n- `.tar.gz` 와 `.tgz`: tar 묶음을 풀기\n- `.tar`: tar 묶음 풀기\n- `.zip`: zip 풀기\n- 그냥 `.gz`: 압축만 풀어 `이름`(`.gz` 뗀 이름)으로 저장\n- 그 밖의 확장자: `unsupported: 파일이름` 을 표준 오류로 출력하고 종료 코드 2\n\n`my backup.tgz` 처럼 이름에 공백이 있어도 되어야 합니다. 채점은 파일을 만들어 스크립트를 실행해 봅니다.',
     '`case` 는 위에서부터 처음 맞는 패턴 하나만 실행하고 끝냅니다. `.tar.gz` 로 끝나는 이름은 `.gz` 로도 끝난다는 점을 생각해 패턴 순서를 정하세요. 변수는 따옴표로 감쌉니다.',
     "cat > /tmp/unpack.sh <<'EOF'\n#!/bin/bash\nf=\"$1\"; d=\"$2\"\nmkdir -p \"$d\"\ncase \"$f\" in\n  *.tar.gz|*.tgz) tar xzf \"$f\" -C \"$d\" ;;\n  *.tar)          tar xf \"$f\" -C \"$d\" ;;\n  *.zip)          unzip -q \"$f\" -d \"$d\" ;;\n  *.gz)           b=$(basename \"$f\" .gz); gunzip -c \"$f\" > \"$d/$b\" ;;\n  *)              echo \"unsupported: $f\" >&2; exit 2 ;;\nesac\nEOF\n\n# *.gz 를 *.tar.gz 보다 위에 쓰면 tar.gz 가 .gz 로 풀려 버린다. 구체적인 패턴을 위에 둔다",
     CLEAN, [chk('스크립트가 있고 확장자로 나눠 처리한다', '[ -s /tmp/unpack.sh ] && grep -v "^[[:space:]]*#" /tmp/unpack.sh | grep -q "case "'),
             chk('묶음과 압축을 확장자대로 푼다', 'rm -rf /tmp/.u_src /tmp/.u_o; mkdir -p /tmp/.u_src && cd /tmp/.u_src && echo hello > a.txt && tar czf x.tar.gz a.txt && cp x.tar.gz "my backup.tgz" && tar cf y.tar a.txt && zip -q z.zip a.txt && cp a.txt log.txt && gzip -k log.txt && for f in x.tar.gz "my backup.tgz" y.tar z.zip log.txt.gz; do o="/tmp/.u_o/$(echo "$f" | tr " " _)"; rm -rf "$o"; bash /tmp/unpack.sh "/tmp/.u_src/$f" "$o" >/dev/null 2>&1 </dev/null || exit 1; done; for f in x.tar.gz "my backup.tgz" y.tar z.zip; do o="/tmp/.u_o/$(echo "$f" | tr " " _)"; [ "$(cat "$o/a.txt")" = hello ] && [ ! -e "$o/x.tar" ] || exit 1; done; [ "$(cat /tmp/.u_o/log.txt.gz/log.txt)" = hello ]'),
             chk('모르는 확장자는 오류로 알린다', 'cd /tmp && echo x > .u_src/w.rar; bash /tmp/unpack.sh /tmp/.u_src/w.rar /tmp/.u_o/rar >/dev/null 2>/tmp/.err_sample </dev/null; rc=$?; [ $rc -eq 2 ] && tr -d "\\r" < /tmp/.err_sample | grep -q "^unsupported: .*w\\.rar$"')])
# 7
b.nt('두 번째 줄부터 멈추는 CSV 루프 고치기',
     '`/srv/lab/provision.sh 명단.csv` 는 CSV 의 각 줄마다 `/srv/lab/probe.sh 이름` 을 부르고 `/srv/lab/out/이름.info` 를 만들어야 하는데, `/srv/lab/users.csv`(머리글 + 4명)로 돌려 보면 일부 사람만 처리됩니다. 원인을 찾아 `provision.sh` 를 고치세요.\n\n`probe.sh` 는 외부 도구라고 생각하고 고치지 마세요(호출은 그대로 두고, 4명 모두 불려야 합니다). 머리글은 계속 건너뛰어야 합니다.',
     '실행해서 어느 사람이 빠지는지 먼저 보세요. 빠지는 사람이 둘로 나뉘면 원인도 둘일 수 있습니다. 루프 안의 명령이 같은 입력을 같이 읽을 수 있다는 점과, 파일 끝에 줄바꿈이 없을 때 `read` 의 반환 값을 생각해 보세요.',
     "cd /srv/lab && bash provision.sh users.csv; ls out; cat probe.log   # 일부만 처리된다\n# 고친 루프(핵심 두 곳)\ncat > /srv/lab/provision.sh <<'EOF'\n#!/bin/bash\nmkdir -p /srv/lab/out\n{\n  read -r header\n  while IFS=, read -r name team shell || [ -n \"$name\" ]; do\n    /srv/lab/probe.sh \"$name\" </dev/null\n    printf '%s\\n%s\\n' \"$team\" \"$shell\" > \"/srv/lab/out/$name.info\"\n  done\n} < \"$1\"\nEOF\n\n# probe.sh 가 stdin(= CSV 나머지)을 먹어 첫 사람만 처리됐고(ssh 와 같은 증상), 마지막 줄은 개행이 없어 read 가 실패를 돌려줘 루프가 건너뛴다. </dev/null 과 || [ -n \"$name\" ]",
     CSV, [chk('provision.sh 가 있다', '[ -s /srv/lab/provision.sh ]'),
           chk('probe.sh 는 그대로다', 'cd /srv/lab && md5sum -c .probe.sum >/dev/null 2>&1'),
           chk('다른 명단으로도 모두 처리한다', 'rm -rf /srv/lab/out; : > /srv/lab/probe.log; printf "name,team,shell\\nerin,web,/bin/bash\\nfrank,db,/bin/sh\\ngina,net,/bin/zsh\\nhank,web,/bin/bash\\nivy,sec,/bin/sh" > /tmp/.csv_sample; bash /srv/lab/provision.sh /tmp/.csv_sample >/dev/null 2>&1 </dev/null; [ "$(ls /srv/lab/out | wc -l)" -eq 5 ] && [ "$(tr "\\n" , < /srv/lab/out/ivy.info)" = "sec,/bin/sh," ] && [ "$(tr "\\n" , < /srv/lab/out/erin.info)" = "web,/bin/bash," ] && [ ! -e /srv/lab/out/name.info ] && [ "$(sort /srv/lab/probe.log | tr "\\n" " ")" = "erin frank gina hank ivy " ]')])
# 8
b.nt('터미널에서 본 그대로 기록하기',
     '`bash /srv/lab/diag.sh` 는 터미널에 직접 연결되어 있으면 `TTY MODE`, 출력이 파이프나 파일로 가면 `PIPE MODE` 를 출력합니다. 장애 보고서에는 **터미널에서 사람이 본 그대로**(`TTY MODE`) 남겨야 합니다.\n\n`diag.sh` 를 한 번 실행하면서 그 화면 출력을 `/tmp/session.log` 에 기록하세요.',
     '`tee` 나 `>` 로 받으면 프로그램이 파이프/파일로 나간다고 판단합니다. 프로그램에게는 터미널처럼 보이게 하면서 기록만 따로 남겨 주는 도구가 있습니다(`script`). 명령 하나만 돌리고 끝나게 하는 옵션을 찾아보세요.',
     "script -q -c 'bash /srv/lab/diag.sh' /tmp/session.log\ncat /tmp/session.log\n\n# (참고: 같은 명령을 | tee 로 받으면 PIPE MODE 가 나오고 diag.last 도 바뀐다) script 는 가상 터미널(pty)을 만들어 그 안에서 명령을 돌린다. -c 는 명령 한 줄만 실행, -q 는 시작/종료 안내 문구를 뺀다. 기록에는 터미널 줄끝(\\r\\n)이 그대로 남는다",
     DIAG, [chk('기록 파일이 있다', '[ -s /tmp/session.log ] && [ -s /srv/lab/diag.last ] && head -n 1 /tmp/session.log | grep -q "^Script started"'),
            chk('터미널에서 실행한 기록이다', 'grep -q "TTY MODE pid=$(cat /srv/lab/diag.last)" /tmp/session.log && ! grep -q "PIPE MODE" /tmp/session.log'),
            chk('터미널 출력 그대로(줄끝 포함)다', 'grep -q "$(printf "\\r")" /tmp/session.log')])
# 9
b.choice('ss 에는 보이는데 접속이 안 될 때', '`ss -ltn` 에는 `127.0.0.2:9105` 가 LISTEN 으로 보입니다. 그런데 `nc -z 127.0.0.1 9105` 는 실패합니다. 가장 알맞은 설명은?', '3번 실습에서 9105 가 어디에서 기다리고 있었는지 떠올려 보세요.',
         ["소켓이 127.0.0.2 에만 묶여 있어 127.0.0.1 로 온 연결을 받을 소켓이 없다", "nc -z 는 UDP 포트만 시험하는 옵션이라 TCP 리슨 소켓에는 항상 실패한다", "ss 는 이미 닫힌 포트도 한동안 LISTEN 으로 남겨 표시하므로 실제로는 닫혀 있다", "127.0.0.1 은 같은 서버 안에서도 방화벽 기본 규칙이 항상 막는 주소라 실패한다"], 0,
         '리슨 소켓은 특정 주소에 묶여 있을 수 있습니다. 127.0.0.2 에 묶인 소켓은 목적지가 127.0.0.2 인 연결만 받고, 127.0.0.1 로 온 연결은 거절됩니다(0.0.0.0 에 묶으면 모든 주소로 받습니다). "열려 있다"는 표시와 "내가 쓰는 주소로 접속된다"는 별개라서 nc -z 같은 실제 접속 시험이 필요합니다.')
# 10
b.fill('한 명령만 돌리며 기록하기', '`diag.sh` 하나만 실행하고 끝나게 하면서 터미널 출력을 파일에 기록하려고 합니다. 빈칸을 채우세요.', '8번 실습에서 쓴 옵션입니다.',
       "script -q -{0} 'bash /srv/lab/diag.sh' /tmp/session.log", ['c', 'a', 'f', 'e', 't'], [0],
       "-c 는 대화형 쉘을 띄우는 대신 주어진 명령 하나만 돌리고 끝냅니다. -a 는 기존 파일에 이어 쓰기, -f 는 출력할 때마다 바로 파일에 쓰기, -e 는 자식의 종료 코드를 그대로 돌려주기, -t 는 시간 정보를 따로 기록하는 옵션입니다.")
# 11
b.order('개인키만 남았을 때 서버 접속 되살리기', '개인키 파일만 남은 PC 에서 서버에 다시 접속하려고 합니다. 알맞은 순서로 놓으세요.', '파일이 안전한지 → 필요한 것을 만들기 → 서버에 알리기 → 확인, 의 흐름입니다.',
        ['세 번째로, 서버의 authorized_keys 끝에 공개키를 한 줄로 덧붙인다', '마지막으로, ssh 로 접속해 로그인되는지 확인한다', '먼저, 개인키 파일의 권한이 본인만 읽는 600 인지 확인한다', '두 번째로, ssh-keygen -y 로 개인키에서 공개키를 다시 뽑는다'], [2, 3, 0, 1],
        '권한이 느슨하면 ssh 가 개인키를 거부하므로 먼저 600 을 확인하고, 그 개인키로 공개키를 다시 뽑습니다. 공개키를 서버의 authorized_keys 에 등록한 뒤에야 접속 시험이 의미가 있습니다. 개인키는 서버로 보내지 않습니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import plain
plain(b, {
    7: '''# 먼저 돌려 본다. 첫 사람만 처리되고 멈춘다
cd /srv/lab
bash provision.sh users.csv
ls out

# read 에 -r 을 붙이고, 마지막 줄에 줄바꿈이 없어도 처리하게 || [ -n "$name" ] 를 더한다. probe.sh 가 명단의 나머지를 읽어 버리지 않게 입력을 /dev/null 로 막는다
```edit /srv/lab/provision.sh
 {
-  read header
-  while IFS=, read name team shell; do
-    /srv/lab/probe.sh "$name"
+  read -r header
+  while IFS=, read -r name team shell || [ -n "$name" ]; do
+    /srv/lab/probe.sh "$name" </dev/null
     printf '%s\\n%s\\n' "$team" "$shell" > "/srv/lab/out/$name.info"
```

bash /srv/lab/provision.sh /srv/lab/users.csv
ls /srv/lab/out

# 반복문 안의 명령이 표준 입력을 읽으면 while read 가 읽을 줄이 사라진다. ssh 를 반복문에서 부를 때도 같은 일이 생기고, ssh -n 이나 </dev/null 로 막는다''',
})

if __name__ == '__main__':
    preview(b)
