import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 698: 단원 52(명령어 한 줄씩 2: 로그·쉘·텍스트)의 짝 실습 6탄. 641·651·662·679·689 와 다른 각도.
# 비교한 기존 세트: 리눅스 터미널 목록 전체 + set641~697 파일의 b.nt/choice/fill/order 제목 전부 + 리눅스 전 카테고리 퀴즈(리다이렉션·exec·NUL·정규식 계열).
# 새 각도(각 과제가 겹치지 않는 이유):
#  1 서버별 가장 최근 상태 한 줄: 'sort -u'·uniq 는 첫 줄을 남기고, 649(PID 파일)·647(awk 합계)에는 "키별로 마지막 기록만 남기기"가 없다. 시간순 로그를 awk 배열로 덮어써 마지막 값을 남긴다.
#  2 getopts 로 짧은 옵션 받기: 479 의 getopts 과제를 확장(묶음 옵션 -vn 2, 기본 줄 수, 사용법은 stderr + 종료 코드 2, shift $((OPTIND-1))). 676 은 getopts 없이 긴 옵션 해석, 679·689 는 위치 인자. 옵션 값(-n 2)·묶음(-vn 2)·잘못된 옵션 종료 코드 2·shift 로 남은 인자 읽기.
#  3 시작·종료 줄을 짝지어 작업별 소요 시간: 651·662 는 시각 구간 자르기·시간대별 집계, 647·667 의 awk 는 칸 합계·두 파일 합치기. 여기는 상태(시작 시각)를 기억했다가 같은 이름의 다음 실행과 따로 짝짓는 awk 연습.
#  4 ssh 실패 IP 순위: 'IP 별 전송량 합계'(칸 위치 고정)·grep -c 퀴즈와 달리 "Failed password for invalid user" 줄에서 칸 위치가 밀리는 함정을 -o 로 피한다.
#  5 파일 이름에서 이름·버전·아키텍처 뽑기: ${ } 치환(648)·확장자 case(679)와 달리 정규식 괄호 캡처, 하이픈이 든 이름, 해당 안 되는 파일 건너뛰기.
#  6 local x=$(cmd) 가 종료 코드를 가리는 버그: 213 퀴즈는 local 의 범위, 479 는 둘 중 큰 값, 691 은 set -e 와 ((n++)). 종료 코드가 가려져 실패가 OK 로 보고되는 사고.
#  7 탭 구분 파일에서 빈 칸이 밀리는 read 버그: 660(IFS='=' 로 key=value)·679(IFS=, CSV)는 구분자가 공백류가 아니다. 탭은 연속해 하나로 합쳐져 칸이 밀린다.
# 퀴즈: =~ 오른쪽 따옴표(5번과 같은 도구지만 개념 질문), iconv -c(이 세트의 유일한 iconv 항목; EUC-KR 변환 실습은 699·700 이 맡는다), 실패 IP 순위 파이프라인 순서.
# 샌드박스 한계: journalctl·dmesg·시스템 로그가 없어 로그는 /srv/lab 샘플 파일로, ssh 접속 도구는 흉내 스크립트로 연습한다. file 명령이 없다. 학습자는 root (etude-linux, Ubuntu 22.04).

CLEAN = "pkill -f '^(/bin/|/usr/bin/)?bash /srv/lab/' 2>/dev/null; rm -rf /srv/lab /tmp/*.txt /tmp/*.sh /tmp/.o* /tmp/.alt* /tmp/.bak*; mkdir -p /srv/lab"

# 1
STATUS = CLEAN + r"""
cat > /srv/lab/status.log <<'EOF'
09:00:01 web-01 up
09:00:03 db-01 up
09:00:05 cache-01 up
09:10:12 web-01 degraded
09:12:40 cache-01 down
09:15:00 web-01 up
09:20:31 batch-01 up
09:25:09 cache-01 up
09:30:44 db-01 down
09:41:02 batch-01 down
EOF"""

# 2
OPTS = CLEAN + r"""
printf 'l1\nl2\nl3\nl4\nl5\n' > /srv/lab/sample.txt"""

# 3
JOBS = CLEAN + r"""
cat > /srv/lab/jobs.log <<'EOF'
2026-11-24 01:00:02 start sync-files
2026-11-24 01:00:09 start backup-db
2026-11-24 01:02:40 end sync-files ok
2026-11-24 01:09:51 end backup-db ok
2026-11-24 02:00:00 start rotate-logs
2026-11-24 02:00:41 end rotate-logs ok
2026-11-24 02:30:00 start backup-db
2026-11-24 02:30:05 start audit-scan
2026-11-24 02:32:10 end backup-db ok
2026-11-24 02:41:50 end audit-scan fail
2026-11-24 03:00:00 start cleanup
EOF"""

# 4
AUTH = CLEAN + r"""
cat > /srv/lab/auth.log <<'EOF'
Nov 24 03:12:01 srv1 sshd[1201]: Failed password for root from 198.51.100.7 port 41022 ssh2
Nov 24 03:12:05 srv1 sshd[1203]: Failed password for invalid user admin from 198.51.100.7 port 41030 ssh2
Nov 24 03:12:09 srv1 sshd[1205]: Invalid user oracle from 203.0.113.9 port 50111
Nov 24 03:12:12 srv1 sshd[1205]: Invalid user oracle from 203.0.113.9 port 50112
Nov 24 03:12:15 srv1 sshd[1207]: Failed password for invalid user test from 198.51.100.23 port 33001 ssh2
Nov 24 03:12:19 srv1 sshd[1209]: Failed password for root from 198.51.100.7 port 41040 ssh2
Nov 24 03:12:25 srv1 sshd[1211]: Failed password for invalid user guest from 198.51.100.7 port 41050 ssh2
Nov 24 03:12:31 srv1 sshd[1213]: Failed password for deploy from 192.0.2.10 port 52000 ssh2
Nov 24 03:12:40 srv1 sshd[1215]: Failed password for root from 198.51.100.23 port 33010 ssh2
Nov 24 03:12:44 srv1 sshd[1217]: Failed publickey for deploy from 198.51.100.50 port 3000 ssh2
Nov 24 03:12:46 srv1 sshd[1217]: Failed publickey for deploy from 198.51.100.50 port 3001 ssh2
Nov 24 03:12:48 srv1 sshd[1217]: Failed publickey for deploy from 198.51.100.50 port 3002 ssh2
Nov 24 03:12:50 srv1 sshd[1217]: Failed publickey for deploy from 198.51.100.50 port 3003 ssh2
Nov 24 03:12:55 srv1 sshd[1219]: Failed password for root from 198.51.100.7 port 41060 ssh2
Nov 24 03:13:02 srv1 sshd[1221]: Failed password for deploy from 192.0.2.10 port 52001 ssh2
Nov 24 03:13:07 srv1 sshd[1223]: Accepted password for deploy from 192.0.2.10 port 52002 ssh2
Nov 24 03:13:15 srv1 sshd[1225]: Failed password for invalid user admin from 198.51.100.23 port 33020 ssh2
Nov 24 03:13:20 srv1 sshd[1227]: Failed password for root from 203.0.113.9 port 50200 ssh2
Nov 24 03:13:25 srv1 sshd[1229]: Failed password for root from 203.0.113.9 port 50201 ssh2
EOF"""

# 5
DIST = CLEAN + r"""
mkdir -p /srv/lab/dist && cd /srv/lab/dist && touch core-api-2.14.7-linux-amd64.tar.gz db-tool-10.2.0-rc1-linux-arm64.tar.gz h2-proxy-1.4.2-linux-amd64.tar.gz web-1.0-linux-amd64.tar.gz notes.txt"""

# 6
DUMP = CLEAN + r"""
mkdir -p /srv/lab/out
cat > /srv/lab/dumpdb <<'EOF'
#!/bin/bash
# DB 하나를 덤프해 표준 출력으로 내는 도구 (이름이 broken 으로 시작하면 실패)
case "$1" in broken*) exit 3 ;; esac
echo "-- dump of $1"
EOF
chmod +x /srv/lab/dumpdb
cat > /srv/lab/backup.sh <<'EOF'
#!/bin/bash
# 사용: backup.sh DB이름...
dump() {
  local out=$(/srv/lab/dumpdb "$1")
  if [ $? -ne 0 ]; then
    echo "FAILED $1"
    return 1
  fi
  echo "$out" > "/srv/lab/out/$1.sql"
  echo "OK $1"
}
for db in "$@"; do
  dump "$db"
done
EOF
md5sum /srv/lab/dumpdb > /srv/lab/.sum"""

# 7
TSV = CLEAN + r"""
printf 'web-01\tprod\tkim\nweb-02\tprod\t\ndb-01\t\tlee\ncache-01\tdev\t\nbatch-01\t\t\napi-01\tprod\tpark\n' > /srv/lab/servers.tsv
cat > /srv/lab/owners.sh <<'EOF'
#!/bin/bash
# 사용: owners.sh 파일.tsv  — 탭으로 나뉜 3칸(이름, 환경, 담당자) 중 담당자 칸이 빈 서버 이름을 출력
while IFS=$'\t' read -r name env owner; do
  [ -z "$owner" ] && echo "$name"
done < "$1"
EOF"""

b = SetBuilder(698, '로그·쉘·텍스트 손연습 6: 서버별 마지막 상태, getopts 옵션, 시작·종료 짝짓기, ssh 실패 IP 순위, 파일 이름 파싱, local 이 가린 종료 코드, 탭 빈 칸',
               '앞 단원에서 한 줄씩 읽어 본 명령을 이번에도 사고가 나기 쉬운 지점 중심으로 해 봅니다. 서버별로 가장 최근 상태만 남기고, getopts 로 옵션을 받는 작은 명령을 만듭니다. 시작·종료 기록을 짝지어 오래 걸린 작업을 찾고, 줄마다 칸 위치가 달라지는 ssh 로그에서 실패 IP 순위를 뽑습니다. 이름과 버전을 파일 이름에서 정규식으로 꺼내고, local 이 실패를 가리는 백업 스크립트와 탭 사이 빈 칸이 밀리는 read 루프를 고칩니다.',
               'linux', '리눅스', 52, 90, '🧪',
               [{"title": "iconv(1)", "url": "https://man7.org/linux/man-pages/man1/iconv.1.html"},
                {"title": "Bash: Conditional Constructs ([[ ]] and =~)", "url": "https://www.gnu.org/software/bash/manual/html_node/Conditional-Constructs.html"},
                {"title": "Bash: Word Splitting (IFS)", "url": "https://www.gnu.org/software/bash/manual/html_node/Word-Splitting.html"},
                {"title": "GNU Awk: Arrays", "url": "https://www.gnu.org/software/gawk/manual/html_node/Arrays.html"}], 698)

# 1
b.nt('서버별로 가장 최근 상태 한 줄만 남기기',
     '`/srv/lab/status.log` 는 서버 상태가 바뀔 때마다 `시각 서버 상태` 한 줄씩 **시간순으로** 쌓인 기록입니다. 서버마다 줄이 여러 개입니다.\n\n로그 파일을 인자로 받아, **서버마다 가장 마지막 줄의 상태**만 `서버 상태` 모양(공백 한 칸)으로 **서버 이름 순서대로** 출력하는 `/tmp/latest.sh` 를 만드세요. (`bash /tmp/latest.sh 파일`) 상태 이름의 사전순이나 "가장 큰 값"은 기준이 아닙니다.',
     '`sort -u` 는 같은 키의 줄 중 어느 것을 남길지 기대와 다를 수 있습니다. 읽는 동안 서버별로 값을 덮어 써 두었다가 끝에 꺼내는 방법, 순서를 뒤집어 처음 나온 것만 남기는 방법이 있습니다.',
     "cat > /tmp/latest.sh <<'EOF'\n#!/bin/bash\nawk '{ last[$2] = $3 } END { for (h in last) print h, last[h] }' \"$1\" | sort\nEOF\nbash /tmp/latest.sh /srv/lab/status.log\n\n# 같은 서버의 줄이 나올 때마다 배열 값을 덮어쓰면 끝에는 마지막 상태만 남는다. 배열 순회 순서는 일정하지 않으니 마지막에 sort. 뒤집어서(tac) 처음 것만 남기는 방법도 된다",
     STATUS, [chk('스크립트가 있다', '[ -s /tmp/latest.sh ]'),
              chk('주어진 로그에서 서버별 마지막 상태가 나온다', 'bash /tmp/latest.sh /srv/lab/status.log < /dev/null 2>/dev/null > /tmp/.o1; printf "batch-01 down\\ncache-01 up\\ndb-01 down\\nweb-01 up\\n" > /tmp/.o2; cmp -s /tmp/.o1 /tmp/.o2'),
              chk('다른 로그에서도 맞다 (한 번뿐인 서버·마지막이 사전순으로 앞서는 상태)', 'printf "01:00:00 z9 up\\n01:00:01 a1 down\\n01:00:02 m5 up\\n01:05:00 a1 up\\n01:06:00 z9 down\\n01:07:00 z9 booting\\n01:08:00 a1 down\\n" > /tmp/.alt1; bash /tmp/latest.sh /tmp/.alt1 < /dev/null 2>/dev/null > /tmp/.o3; printf "a1 down\\nm5 up\\nz9 booting\\n" > /tmp/.o4; cmp -s /tmp/.o3 /tmp/.o4')])
# 2
b.nt('옵션을 받는 요약 스크립트 만들기 (-v, -n)',
     '파일의 앞부분을 보여 주는 `/tmp/peek.sh` 를 만드세요. 사용법은 `peek.sh [-v] [-n 줄수] 파일` 입니다.\n\n- 줄 수를 안 주면 앞 **3줄**을 출력하고, `-n 2` 면 2줄을 출력합니다.\n- `-v` 가 있으면 앞 줄들 **위에** `== 파일이름 ==` 한 줄을 먼저 출력합니다.\n- `-v -n 2` 와 `-vn 2` 처럼 옵션을 붙여 써도, 순서를 바꿔도 같습니다.\n- 모르는 옵션, 값이 빠진 `-n`, 파일 인자가 없는 경우는 **사용법을 표준 오류로** 출력하고 **종료 코드 2** 로 끝납니다. (표준 출력에는 아무것도 내지 않습니다)\n\n시험용 파일은 `/srv/lab/sample.txt` 입니다.',
     '옵션을 하나씩 꺼내 주는 쉘 내장 명령이 있습니다. 옵션을 다 읽은 뒤에는 남은 인자가 첫 번째가 되도록 앞쪽을 버려야 합니다.',
     "cat > /tmp/peek.sh <<'EOF'\n#!/bin/bash\nusage() { echo \"사용법: peek.sh [-v] [-n 줄수] 파일\" >&2; exit 2; }\nn=3; v=no\nwhile getopts ':vn:' opt; do\n  case $opt in\n    v) v=yes ;;\n    n) n=$OPTARG ;;\n    *) usage ;;\n  esac\ndone\nshift $((OPTIND - 1))\n[ $# -ge 1 ] || usage\n[ $v = yes ] && echo \"== $1 ==\"\nhead -n \"$n\" \"$1\"\nEOF\nbash /tmp/peek.sh -vn 2 /srv/lab/sample.txt\n\n# getopts ':vn:' 에서 n: 의 콜론은 값을 받는다는 뜻, 맨 앞 콜론은 오류를 직접 처리한다는 뜻이다. 값이 빠지면 opt 가 :, 모르는 옵션은 ? 로 들어온다. 읽은 뒤 shift $((OPTIND-1)) 로 옵션을 버리면 파일이 $1",
     OPTS, [chk('스크립트가 있다', '[ -s /tmp/peek.sh ]'),
            chk('옵션 없이 쓰면 앞 3줄이다', 'bash /tmp/peek.sh /srv/lab/sample.txt > /tmp/.o1 2>/dev/null < /dev/null; printf "l1\\nl2\\nl3\\n" > /tmp/.o2; cmp -s /tmp/.o1 /tmp/.o2'),
            chk('-n·-v 와 옵션 묶음·순서를 알아듣는다', 'f=/srv/lab/sample.txt; bash /tmp/peek.sh -n 2 $f > /tmp/.o1 2>/dev/null < /dev/null; printf "l1\\nl2\\n" > /tmp/.o2; cmp -s /tmp/.o1 /tmp/.o2 || exit 1; for a in "-v -n 1" "-vn 1" "-n 1 -v"; do bash /tmp/peek.sh $a $f > /tmp/.o3 2>/dev/null < /dev/null; printf "== $f ==\\nl1\\n" > /tmp/.o4; cmp -s /tmp/.o3 /tmp/.o4 || exit 1; done'),
            chk('다른 파일에도 쓸 수 있다', 'printf "x1\\nx2\\nx3\\nx4\\n" > /tmp/.alt1; bash /tmp/peek.sh -n 2 /tmp/.alt1 > /tmp/.o7 2>/dev/null < /dev/null; printf "x1\\nx2\\n" > /tmp/.o8; cmp -s /tmp/.o7 /tmp/.o8'),
            chk('잘못된 사용은 표준 오류에 사용법을 내고 종료 코드 2 이며 표준 출력은 비어 있다', 'f=/srv/lab/sample.txt; for a in "-x $f" "-n" "-v" "" "-n 2"; do bash /tmp/peek.sh $a > /tmp/.o5 2> /tmp/.o6 < /dev/null; r=$?; [ $r -eq 2 ] && [ ! -s /tmp/.o5 ] && [ -s /tmp/.o6 ] || exit 1; done')])
# 3
b.nt('시작·종료 기록을 짝지어 오래 걸린 작업 찾기',
     '`/srv/lab/jobs.log` 는 야간 작업이 시작(`start`)하고 끝날(`end`) 때마다 한 줄씩 남긴 기록입니다. 줄 모양은 `날짜 시각 start|end 작업이름 [결과]` 이고, 작업은 서로 겹쳐 돌며 **같은 이름이 하루에 두 번 돌기도** 합니다. 끝 기록이 없는 작업은 아직 도는 중이니 무시합니다.\n\n로그 파일을 인자로 받아, **걸린 시간이 300초 이상인 실행**을 `이름 초` 모양(공백 한 칸)으로 **오래 걸린 순서대로** 한 줄씩 출력하는 `/tmp/slowjobs.sh` 를 만드세요. (`bash /tmp/slowjobs.sh 파일`) 같은 이름의 실행은 각각 따로 셉니다. 모든 작업은 같은 날 안에서 끝납니다. (샌드박스의 awk 는 mawk 라 `mktime` 같은 gawk 전용 함수가 없습니다)',
     '시각을 초로 바꿔 빼면 걸린 시간이 나옵니다. 시작 줄에서 값을 기억해 두었다가 끝 줄에서 꺼내 쓰고, 쓴 뒤에는 비워야 다음 실행과 섞이지 않습니다. 시작 시각을 이름별로 담을 곳이 필요합니다.',
     "cat > /tmp/slowjobs.sh <<'EOF'\n#!/bin/bash\nawk '\n  $3 == \"start\" { st[$4] = $2 }\n  $3 == \"end\" && ($4 in st) {\n    split(st[$4], a, \":\"); split($2, b, \":\")\n    d = (b[1]*3600 + b[2]*60 + b[3]) - (a[1]*3600 + a[2]*60 + a[3])\n    if (d >= 300) print $4, d\n    delete st[$4]\n  }' \"$1\" | sort -k2,2nr\nEOF\nbash /tmp/slowjobs.sh /srv/lab/jobs.log\n\n# 연관 배열 st 에 이름별 시작 시각을 담고, end 줄에서 시:분:초를 초로 바꿔 뺀다. delete 로 비워 두 번째 실행이 첫 번째와 섞이지 않게 한다. 마지막 sort 로 오래 걸린 순서",
     JOBS, [chk('스크립트가 있다', '[ -s /tmp/slowjobs.sh ]'),
            chk('주어진 로그에서 오래 걸린 실행이 순서대로 나온다', 'bash /tmp/slowjobs.sh /srv/lab/jobs.log < /dev/null 2>/dev/null | awk \'{print $1, $2}\' > /tmp/.o1; printf "audit-scan 705\\nbackup-db 582\\n" > /tmp/.o2; cmp -s /tmp/.o1 /tmp/.o2'),
            chk('다른 로그에서도 맞다 (같은 이름 두 번·정확히 300초·299초·끝 없음)', 'printf "2026-11-25 08:00:00 start x1\\n2026-11-25 08:05:00 start a1\\n2026-11-25 08:05:00 end x1 ok\\n2026-11-25 09:00:10 start x1\\n2026-11-25 09:08:12 end x1 ok\\n2026-11-25 09:10:00 start z3\\n2026-11-25 09:10:30 end a1 ok\\n2026-11-25 10:00:00 start w4\\n2026-11-25 10:04:59 end w4 ok\\n" > /tmp/.alt1; bash /tmp/slowjobs.sh /tmp/.alt1 < /dev/null 2>/dev/null | awk \'{print $1, $2}\' > /tmp/.o3; printf "a1 3930\\nx1 482\\nx1 300\\n" > /tmp/.o4; cmp -s /tmp/.o3 /tmp/.o4')])
# 4
b.nt('ssh 로그인 실패가 많은 IP 순위',
     '`/srv/lab/auth.log` 는 sshd 가 남긴 인증 로그입니다. `Failed password` 줄은 **계정이 없을 때** `Failed password for invalid user 이름 from ...` 처럼 모양이 달라 칸 위치가 밀립니다. `Failed publickey` 나 `Invalid user` 줄은 세지 않습니다.\n\n로그 파일을 인자로 받아, **비밀번호 실패(`Failed password`)가 3번 이상**인 IP 를 `횟수 IP` 모양으로 **많은 순서대로** 출력하는 `/tmp/topfail.sh` 를 만드세요. (`bash /tmp/topfail.sh 파일`) 횟수와 IP 사이는 공백이면 됩니다.',
     '앞에서부터 칸 번호를 세면 줄 모양이 다를 때 틀립니다. (뒤에서부터 세는 방법도 있습니다) 줄에서 IP 부분만 패턴으로 뽑아 낼 수 있는 도구를 찾아보세요. 센 다음 기준 미만을 거르는 방법은 여러 가지입니다.',
     "cat > /tmp/topfail.sh <<'EOF'\n#!/bin/bash\ngrep 'Failed password' \"$1\" | grep -oE 'from [0-9.]+' | awk '{print $2}' | sort | uniq -c | awk '$1 >= 3' | sort -rn\nEOF\nbash /tmp/topfail.sh /srv/lab/auth.log\n\n# Failed password 줄만 고른 뒤 grep -o 로 from IP 만 뽑아 칸 위치와 상관없이 센다. invalid user 줄은 칸이 두 개 밀리지만 from 패턴은 같다. awk '$1>=3' 으로 3번 미만을 거른다",
     AUTH, [chk('스크립트가 있다', '[ -s /tmp/topfail.sh ]'),
            chk('주어진 로그에서 순위가 맞다', 'bash /tmp/topfail.sh /srv/lab/auth.log < /dev/null 2>/dev/null | awk \'{print $1, $2}\' > /tmp/.o1; printf "5 198.51.100.7\\n3 198.51.100.23\\n" > /tmp/.o2; cmp -s /tmp/.o1 /tmp/.o2'),
            chk('다른 로그에서도 맞다 (invalid user 줄·기준 미만)', 'rm -f /tmp/.alt1; for i in 1 2 3; do echo "Nov 25 01:00:0$i srv sshd[1]: Failed password for invalid user guest from 192.0.2.77 port $i ssh2" >> /tmp/.alt1; done; echo "Nov 25 01:01:00 srv sshd[1]: Failed password for root from 192.0.2.77 port 9 ssh2" >> /tmp/.alt1; for i in 1 2 3; do echo "Nov 25 01:02:0$i srv sshd[1]: Failed password for ubuntu from 192.0.2.5 port $i ssh2" >> /tmp/.alt1; done; for i in 1 2; do echo "Nov 25 01:03:0$i srv sshd[1]: Failed password for invalid user a from 192.0.2.9 port $i ssh2" >> /tmp/.alt1; done; for i in 1 2 3 4 5 6 7 8 9 10 11 12; do echo "Nov 25 01:04:$i srv sshd[1]: Failed password for invalid user b from 192.0.2.8 port $i ssh2" >> /tmp/.alt1; done; bash /tmp/topfail.sh /tmp/.alt1 < /dev/null 2>/dev/null | awk \'{print $1, $2}\' > /tmp/.o3; printf "12 192.0.2.8\\n4 192.0.2.77\\n3 192.0.2.5\\n" > /tmp/.o4; cmp -s /tmp/.o3 /tmp/.o4')])
# 5
b.nt('배포 파일 이름에서 이름·버전·아키텍처 뽑기',
     '`/srv/lab/dist` 에는 릴리스 묶음이 모여 있습니다. 이름 규칙은 `이름-버전-linux-아키텍처.tar.gz` 이고, 이름에도 하이픈이 들어갈 수 있으며(`core-api`), 버전은 `숫자.숫자.숫자` 뒤에 `-rc숫자` 가 붙을 수 있습니다. 아키텍처는 `amd64` 또는 `arm64` 입니다.\n\n파일 이름들을 인자로 받아 한 줄씩 `이름 버전 아키텍처` (공백 한 칸) 로 출력하는 `/tmp/parse.sh` 를 만드세요. 규칙에 맞지 않는 이름은 `SKIP 파일이름` 으로 출력합니다. (`bash /tmp/parse.sh $(ls /srv/lab/dist)` 로 시험해 보세요)',
     '하이픈으로 자르는 방식은 이름에 하이픈이 있으면 무너집니다. 규칙 전체를 정규식으로 쓰고, 괄호로 묶은 부분을 따로 꺼내 쓸 수 있는 방법을 찾아보세요. 쉘 안에서도, 다른 도구로도 가능합니다.',
     "cat > /tmp/parse.sh <<'EOF'\n#!/bin/bash\nre='^(.+)-([0-9]+\\.[0-9]+\\.[0-9]+(-rc[0-9]+)?)-linux-(amd64|arm64)\\.tar\\.gz$'\nfor f in \"$@\"; do\n  if [[ $f =~ $re ]]; then\n    echo \"${BASH_REMATCH[1]} ${BASH_REMATCH[2]} ${BASH_REMATCH[4]}\"\n  else\n    echo \"SKIP $f\"\n  fi\ndone\nEOF\nbash /tmp/parse.sh $(ls /srv/lab/dist)\n\n# [[ 문자열 =~ 정규식 ]] 이 맞으면 괄호로 묶은 조각이 BASH_REMATCH[1], [2]... 에 들어간다. 정규식은 변수에 담아 따옴표 없이 쓴다. 안쪽 선택 괄호 때문에 마지막 조각이 [4] 가 된다 (sed -E 로도 가능)",
     DIST, [chk('스크립트가 있다', '[ -s /tmp/parse.sh ]'),
            chk('주어진 파일 이름에서 맞게 뽑는다', 'cd /srv/lab/dist; bash /tmp/parse.sh core-api-2.14.7-linux-amd64.tar.gz db-tool-10.2.0-rc1-linux-arm64.tar.gz notes.txt h2-proxy-1.4.2-linux-amd64.tar.gz web-1.0-linux-amd64.tar.gz > /tmp/.o1 2>/dev/null < /dev/null; cd /; printf "core-api 2.14.7 amd64\\ndb-tool 10.2.0-rc1 arm64\\nSKIP notes.txt\\nh2-proxy 1.4.2 amd64\\nSKIP web-1.0-linux-amd64.tar.gz\\n" > /tmp/.o2; cmp -s /tmp/.o1 /tmp/.o2'),
            chk('다른 이름에서도 맞다 (하이픈 많은 이름·두 자리 숫자·다른 OS)', 'bash /tmp/parse.sh x-y-z-0.0.1-linux-arm64.tar.gz app-3.2.1-darwin-arm64.tar.gz release-12.30.100-rc12-linux-amd64.tar.gz tool-1.2.3-linux-amd64.zip > /tmp/.o3 2>/dev/null < /dev/null; printf "x-y-z 0.0.1 arm64\\nSKIP app-3.2.1-darwin-arm64.tar.gz\\nrelease 12.30.100-rc12 amd64\\nSKIP tool-1.2.3-linux-amd64.zip\\n" > /tmp/.o4; cmp -s /tmp/.o3 /tmp/.o4')])
# 6
b.nt('실패했는데 OK 라고 보고하는 백업 스크립트',
     '`/srv/lab/backup.sh DB이름...` 은 `/srv/lab/dumpdb` 로 DB 를 하나씩 덤프해 `/srv/lab/out/이름.sql` 에 저장하고 `OK 이름` 또는 `FAILED 이름` 을 출력합니다. 그런데 `bash /srv/lab/backup.sh users broken orders` 를 돌리면 덤프가 실패한 `broken` 도 `OK` 로 보고하고 빈 `.sql` 파일을 만듭니다.\n\n`dumpdb` 는 **고치지 말고** `backup.sh` 를 고치세요.\n- 실패한 DB 는 `FAILED 이름` 만 출력하고 `.sql` 파일을 만들지 않습니다. 나머지 DB 는 계속 처리합니다.\n- **하나라도 실패하면** 스크립트의 종료 코드가 0 이 아니어야 하고, 모두 성공하면 0 입니다.',
     '`$?` 가 어느 명령의 종료 코드를 담고 있는지 따져 보세요. 한 줄에 두 가지 일이 겹쳐 있습니다. 전체 종료 코드는 마지막 DB 의 결과가 아니라 지나온 모든 DB 를 반영해야 합니다.',
     "cat > /srv/lab/backup.sh <<'EOF'\n#!/bin/bash\n# 사용: backup.sh DB이름...\ndump() {\n  local out\n  out=$(/srv/lab/dumpdb \"$1\") || { echo \"FAILED $1\"; return 1; }\n  echo \"$out\" > \"/srv/lab/out/$1.sql\"\n  echo \"OK $1\"\n}\nrc=0\nfor db in \"$@\"; do\n  dump \"$db\" || rc=1\ndone\nexit $rc\nEOF\nrm -f /srv/lab/out/*; bash /srv/lab/backup.sh users broken orders; echo $?; ls /srv/lab/out\n\n# local out=$(cmd) 의 $? 는 cmd 가 아니라 local 의 종료 코드(항상 0)다. 선언과 대입을 나눠 쓰면 cmd 의 실패가 보인다. 실패를 rc 에 기억했다가 마지막에 exit",
     DUMP, [chk('dumpdb 는 그대로다', 'cd /srv/lab && md5sum -c .sum > /dev/null 2>&1'),
            chk('실패한 DB 만 FAILED 이고 파일도 없고 나머지는 처리된다', 'rm -rf /srv/lab/out; mkdir /srv/lab/out; bash /srv/lab/backup.sh users broken orders > /tmp/.o1 2>&1 < /dev/null; printf "OK users\\nFAILED broken\\nOK orders\\n" > /tmp/.o2; cmp -s /tmp/.o1 /tmp/.o2 && [ -s /srv/lab/out/users.sql ] && [ -s /srv/lab/out/orders.sql ] && [ ! -e /srv/lab/out/broken.sql ]; s=$?; rm -rf /srv/lab/out; mkdir /srv/lab/out; exit $s'),
            chk('실패가 하나라도 있으면 종료 코드가 0 이 아니고, 없으면 0 이다', 'rm -rf /srv/lab/out; mkdir /srv/lab/out; bash /srv/lab/backup.sh users orders > /dev/null 2>&1 < /dev/null; a=$?; bash /srv/lab/backup.sh broken1 users > /dev/null 2>&1 < /dev/null; c=$?; rm -rf /srv/lab/out; mkdir /srv/lab/out; [ $a -eq 0 ] && [ $c -ne 0 ]'),
            chk('dumpdb 의 결과를 실제로 쓴다 (다른 dumpdb 로도 맞다)', 'cp /srv/lab/dumpdb /tmp/.bak1; printf "#!/bin/bash\\ncase \\"\\$1\\" in x2) exit 5 ;; esac\\necho \\"D:\\$1\\"\\n" > /srv/lab/dumpdb; rm -rf /srv/lab/out; mkdir /srv/lab/out; bash /srv/lab/backup.sh a x2 b > /tmp/.o3 2>&1 < /dev/null; printf "OK a\\nFAILED x2\\nOK b\\n" > /tmp/.o4; cmp -s /tmp/.o3 /tmp/.o4 && [ "$(cat /srv/lab/out/a.sql)" = "D:a" ] && [ ! -e /srv/lab/out/x2.sql ]; s=$?; cp /tmp/.bak1 /srv/lab/dumpdb; rm -rf /srv/lab/out; mkdir /srv/lab/out; exit $s')])
# 7
b.nt('탭으로 나뉜 표에서 빈 칸이 밀리는 루프',
     '`/srv/lab/servers.tsv` 는 탭으로 나뉜 3칸(서버 이름, 환경, 담당자) 표입니다. 환경이나 담당자 칸이 **비어 있는 줄**도 있습니다. `/srv/lab/owners.sh 파일` 은 담당자 칸이 빈 서버의 이름을 출력해야 하는데, 담당자가 있는 서버까지 섞여 나옵니다. (`bash /srv/lab/owners.sh /srv/lab/servers.tsv` 를 실행해 `cat -A` 로 표와 비교해 보세요)\n\n`/srv/lab/owners.sh` 를 고치세요. 파일은 **스크립트가 받은 인자**를 읽고, 출력은 이름만 줄마다 하나씩, 파일에 나온 순서대로입니다.',
     '`read` 는 `IFS` 에 든 글자로 칸을 나누는데, 공백이나 탭 같은 글자가 연속해 있으면 어떻게 처리하는지 확인해 보세요. 칸을 나누는 다른 도구도 있습니다.',
     "cat > /srv/lab/owners.sh <<'EOF'\n#!/bin/bash\nawk -F'\\t' '$3 == \"\" { print $1 }' \"$1\"\nEOF\nbash /srv/lab/owners.sh /srv/lab/servers.tsv\n\n# IFS 에 든 공백류(탭·공백)는 read 에서 연속해 있으면 하나로 합쳐진다. 그래서 가운데 칸이 비면 뒤 칸이 앞으로 밀린다. awk -F'\\t' 는 탭 하나마다 칸을 나눠 빈 칸을 지킨다 (쉼표 같은 비공백 구분자는 read 도 칸을 지킨다)",
     TSV, [chk('스크립트가 남아 있다', '[ -s /srv/lab/owners.sh ]'),
           chk('주어진 표에서 담당자 칸이 빈 서버만 나온다', 'bash /srv/lab/owners.sh /srv/lab/servers.tsv > /tmp/.o1 2>/dev/null < /dev/null; printf "web-02\\ncache-01\\nbatch-01\\n" > /tmp/.o2; cmp -s /tmp/.o1 /tmp/.o2'),
           chk('다른 표에서도 맞다 (인자를 읽는다)', 'printf "x1\\t\\t\\nx2\\tdev\\tpark\\nx3\\t\\tpark\\nx4\\tdev\\t\\nx5\\tprod\\tkim lee\\n" > /tmp/.alt1; bash /srv/lab/owners.sh /tmp/.alt1 > /tmp/.o3 2>/dev/null < /dev/null; printf "x1\\nx4\\n" > /tmp/.o4; cmp -s /tmp/.o3 /tmp/.o4')])
# 8
b.choice('따옴표를 씌운 정규식이 안 맞는 이유', '`name=v12` 일 때 쉘에서 `[[ $name =~ "^v[0-9]+$" ]] && echo 일치 || echo 불일치` 를 실행하면 `불일치` 가 나옵니다. 정규식 `^v[0-9]+$` 는 `v12` 에 맞는데 왜일까요?', '5번 실습에서 정규식을 어떻게 적었는지 떠올려 보세요.',
         ['`[0-9]` 같은 문자 범위는 `[[ ]]` 안에서 쓸 수 없어서', '`$name` 에 따옴표가 없어서 단어 쪼개기가 일어나서', '`=~` 는 숫자만 비교하고 문자열은 `==` 로만 비교해서', '따옴표 안은 정규식이 아니라 글자 그대로 비교돼서'], 3,
         '`[[ ]]` 의 `=~` 오른쪽을 따옴표로 감싸면 정규식의 특수 문자가 힘을 잃고 글자 그대로 비교됩니다. 그래서 `^v[0-9]+$` 라는 문자열 자체를 찾다가 실패합니다. 정규식은 따옴표 없이 쓰거나 변수에 담아 `$re` 로 씁니다. 왼쪽 `$name` 은 `[[ ]]` 안에서 단어 쪼개기가 일어나지 않아 따옴표가 필요 없습니다.')
# 9
b.fill('바꿀 수 없는 글자를 만나도 멈추지 않기', '이모지가 섞인 `notes.txt` 를 EUC-KR 로 바꾸려는데 `iconv: illegal input sequence` 로 멈춥니다. 바꿀 수 없는 글자는 **버리고 계속** 변환하도록 빈칸을 채우세요.', '변환 도구의 옵션입니다. 실패 시 동작을 바꿉니다.',
       'iconv {0} -f UTF-8 -t EUC-KR notes.txt > out.txt', ['-c', '-s', '-l', '-o', '-u'], [0],
       '`iconv -c` 는 대상 인코딩으로 표현할 수 없는 글자를 출력에서 빼고 변환을 이어 갑니다. 기본 동작은 그 글자에서 오류로 멈추는 것입니다. `-l` 은 지원하는 인코딩 목록을 보여 주고, `-s` 는 경고만 조용히 하게 할 뿐 오류에서는 여전히 메시지를 내고 실패로 멈춥니다.')
# 10
b.order('시작·종료 기록을 짝지어 소요 시간을 구하는 awk 의 단계', '3번 실습의 awk 가 한 줄씩 읽으며 실행마다 걸린 시간을 구합니다. 한 실행의 시작 줄을 만난 때부터 결과가 출력될 때까지, 처리 단계를 순서대로 놓으세요.', '끝 줄을 만났을 때 쓸 값은 그 전에 미리 보관돼 있어야 합니다. 보관한 값은 쓰고 나서 어떻게 해야 다음 실행과 섞이지 않을까요?',
        ['끝 줄에서 같은 이름으로 보관해 둔 시작 시각을 꺼낸다', '시작 줄에서 작업 이름을 키로 시각을 배열에 보관한다', '보관해 둔 항목을 지운다', '꺼낸 시각과 끝 시각을 초로 바꿔 뺀다', '기준 이상일 때만 이름과 초를 출력한다'], [1, 0, 3, 2, 4],
        '시작 줄에서 이름을 키로 시각을 배열에 보관하고, 끝 줄에서 같은 키로 꺼내 둘의 차를 초로 계산합니다. 계산이 끝난 항목은 `delete` 로 지워야 같은 이름의 다음 실행이 이전 값과 섞이지 않습니다. 기준(300초) 이상일 때만 출력합니다.')

# 뼈대에서 핵심 줄만 채우기 (skel_sol.py)
from skel_sol import skel
skel(b, {
    3: dict(file='/tmp/slowjobs.sh', runs=['bash /tmp/slowjobs.sh /srv/lab/jobs.log'], code=r'''
#!/bin/bash
awk '
  # 시:분:초를 하루가 시작된 뒤의 초로 바꾼다
  function sec(t,  a) { split(t, a, ":"); return a[1]*3600 + a[2]*60 + a[3] }

  $3 == "start" {
    #[ 이 작업($4)의 시작 시각을 초로 바꿔 배열 st 에 적어 둔다
    #> 끝 줄을 만났을 때 빼려면 시작 시각을 이름별로 기억해야 한다. awk 배열은 이름을 번호 대신 쓸 수 있다
    st[$4] = sec($2)
    #]
  }
  $3 == "end" && ($4 in st) {
    #[ 걸린 시간 d 를 구한다 (끝 시각 - 기억해 둔 시작 시각)
    #| d = 0
    d = sec($2) - st[$4]
    #]
    if (d >= 300) print $4, d
    delete st[$4]    # 같은 이름이 다시 돌 때 섞이지 않게 비운다
  }' "$1" | sort -k2,2nr
'''),
})

if __name__ == '__main__':
    preview(b)
