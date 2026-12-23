import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 662: 단원 52(명령어 한 줄씩 2: 로그·쉘·텍스트)의 두 번째 짝 실습. 641(링크·신호·날짜 형식·중괄호·wait)·651(시간 구간·curl -L·JSON POST·따옴표·TERM trap·ssh -G)과 다른 각도.
# 비교한 기존 세트(리눅스 터미널 전체): 15(grep ERROR·IP 집계), 48(grep 옵션, 터미널 없음), 49·341(sort|uniq·awk 집계), 44·643(find), 641(하드링크·HUP·date +%Y%m%d·date -d·중괄호·wait),
#   651(awk 시각 구간·curl -L·POST·"$cmd" 따옴표·trap TERM·ssh -G), 649(pipefail·case·set -x), 35·21(for/glob 기초), 34(&&·|| 기초), 81·235(hosts·getent), 569(curl), 24(timezone 바꾸기), 653~657(k8s·git·DB).
# 새 점: (1) 오류 줄 하나를 요청 번호로 짚어 앞 3줄·뒤 2줄 문맥 뽑기(15 는 줄 필터만) (2) 시각 칸을 잘라 시(時)별 오류 수 집계 (3) 회전된 .gz/평문 로그를 시간 순으로 이어 한 번에 찾기(zcat/zgrep + 순서 함정)
#   (4) vi 명령을 ex -s 스크립트로 비대화식 실행(9 번 세트는 대화형 vim) (5) epoch → UTC·서울 시각 (6) 서울 시각 → epoch 로 바꿔 로그 구간 자르기(651 은 HH:MM:SS 문자열 비교)
#   (7) dotglob·nullglob 로 고치는 아카이브 스크립트(21 은 * 개수 세기뿐) (8) A && B && C || D 가 공지 실패 때 롤백까지 하는 함정.
# 샌드박스 한계: 시간대 데이터베이스(zoneinfo)가 없어 Asia/Seoul 이름이 안 통해 +0900·TZ=KST-9 로 대신한다. sshd 가 없어 ssh/scp 는 제외, 네트워크 읽기(hosts·getent·ip route get·curl)는 기존 235·81·569·651 이 이미 다뤄서 제외.
# 학습자는 root (etude-linux). 체크는 매번 상태를 되돌리고, 파일로 받아 비교한다.

CLEAN = "pkill -f '^(/bin/|/usr/bin/)?bash /srv/lab/' 2>/dev/null; rm -rf /srv/lab /tmp/*.txt /tmp/*.log /tmp/*.sh /tmp/.exp_* /var/tmp/.orig*; mkdir -p /srv/lab"

APP = CLEAN + """
cat > /srv/lab/app.log <<'EOF'
2026-11-24 09:12:01 INFO  req=r-4819 GET /cart 200
2026-11-24 09:12:02 INFO  req=r-4820 GET /item/9 200
2026-11-24 09:12:02 INFO  req=r-4821 POST /pay start
2026-11-24 09:12:03 INFO  req=r-4822 GET /cart 200
2026-11-24 09:12:03 WARN  req=r-4821 gateway slow 2.9s
2026-11-24 09:12:04 INFO  req=r-4823 GET /item/3 200
2026-11-24 09:12:05 ERROR req=r-4821 gateway timeout
2026-11-24 09:12:05 INFO  req=r-4824 GET /cart 200
2026-11-24 09:12:06 ERROR req=r-4825 db deadlock
2026-11-24 09:12:06 INFO  req=r-4826 GET /item/1 200
2026-11-24 09:12:07 INFO  req=r-4821 retry scheduled
2026-11-24 09:12:08 INFO  req=r-4827 GET /cart 200
EOF"""

WEB = CLEAN + """
awk 'BEGIN{for(i=0;i<300;i++){t=8*3600+i*60+(i*7)%50; l=((i*i+3*i)%11==0)?"ERROR":((i%7==0)?"WARN ":"INFO "); printf "2026-11-24 %02d:%02d:%02d %s req=r-%d handler done\\n",int(t/3600),int((t%3600)/60),t%60,l,4500+i}}' > /srv/lab/web.log"""

ROT = CLEAN + """
mkdir -p /srv/lab/rot && cd /srv/lab/rot
printf '2026-11-21 10:00:01 INFO login ok\\n2026-11-21 10:05:44 ERROR payment failed order=1001\\n2026-11-21 11:20:09 INFO payment ok order=1002\\n' | gzip > app.log.3.gz
printf '2026-11-22 09:01:12 ERROR payment failed order=1011\\n2026-11-22 14:30:00 INFO payment ok order=1012\\n2026-11-22 18:44:51 ERROR payment failed order=1013\\n' | gzip > app.log.2.gz
printf '2026-11-23 08:15:30 INFO payment ok order=1021\\n2026-11-23 16:02:08 ERROR payment failed order=1022\\n2026-11-23 17:40:00 WARN payment retry order=1023\\n' > app.log.1
printf '2026-11-24 07:59:59 INFO login ok\\n2026-11-24 09:10:10 ERROR payment failed order=1031\\n2026-11-24 09:12:00 INFO payment ok order=1032\\n' > app.log"""

CONF = CLEAN + """
cat > /srv/lab/server.conf <<'EOF'
# main settings
port=8080
# debug off
debug=false
workers=2
# end
EOF
cp /srv/lab/server.conf /var/tmp/.orig_conf"""

EV = CLEAN + """
cat > /srv/lab/events.log <<'EOF'
1795543500 INFO batch start
1795543620 INFO sync 40%
1795543740 FAIL db connect refused
1795543800 INFO retry 1
1795543860 FAIL db connect refused
1795543920 INFO retry 2
1795543980 OK db connect
EOF"""

ARCH = CLEAN + """
mkdir -p /srv/lab/stage /srv/lab/arch
for n in a.txt b.txt .env .hidden.conf; do echo x > /srv/lab/stage/$n; done
cat > /srv/lab/archive.sh <<'EOF'
#!/bin/bash
for f in /srv/lab/stage/*; do
  mv "$f" /srv/lab/arch/
done
EOF"""

REL = CLEAN + """
mkdir -p /srv/lab/bin /srv/lab/flags
for n in check deploy announce rollback; do
  printf '#!/bin/bash\\necho %s >> /srv/lab/calls.log\\n[ ! -e /srv/lab/flags/fail_%s ]\\n' $n $n > /srv/lab/bin/$n.sh
  chmod +x /srv/lab/bin/$n.sh
done
cat > /srv/lab/release.sh <<'EOF'
#!/bin/bash
cd /srv/lab/bin
./check.sh && ./deploy.sh && ./announce.sh || ./rollback.sh
EOF"""

b = SetBuilder(662, '로그 읽기·시각 변환·쉘 함정 손연습: 오류 앞뒤 문맥, 시간대별 집계, 회전된 gz 로그, ex 로 vi 명령 실행, epoch 와 서울 시각, 숨김 파일 glob, && || 함정',
               '앞 단원에서 한 줄씩 읽어 본 로그·쉘 명령을 장애 대응 상황으로 직접 해 봅니다. 요청 번호로 오류 줄 앞뒤를 함께 뽑고, 시(時)별 오류 수를 세고, 압축된 옛 로그까지 시간 순으로 이어 찾습니다. vi 의 치환·삭제 명령을 화면 없이 스크립트로 실행하고, epoch 시각과 서울·UTC 시각을 오가며 로그를 자르고, 숨김 파일과 빈 폴더에서 깨지는 glob 스크립트를 고치고, && 와 || 를 섞은 배포 한 줄이 왜 엉뚱하게 롤백하는지 바로잡습니다.',
               'linux', '리눅스', 52, 38, '🔎',
               [{"title": "grep(1) — Context line control", "url": "https://man7.org/linux/man-pages/man1/grep.1.html"},
                {"title": "date(1)", "url": "https://man7.org/linux/man-pages/man1/date.1.html"},
                {"title": "Bash: Pattern Matching (nullglob, dotglob)", "url": "https://www.gnu.org/software/bash/manual/html_node/The-Shopt-Builtin.html"},
                {"title": "Bash: Lists of Commands (&& and ||)", "url": "https://www.gnu.org/software/bash/manual/html_node/Lists.html"}], 3)

# 1
b.nt('요청 번호로 오류 앞뒤 문맥 뽑기',
     '`/srv/lab/app.log` 에서 `req=r-4821` 요청이 **ERROR** 로 끝났다는 신고가 들어왔습니다. 그 **ERROR 줄과 그 바로 앞 3줄, 뒤 2줄**(모두 6줄)을 `/tmp/ctx.txt` 에 저장하세요. 같은 요청 번호가 다른 줄에도 나오니 번호만으로 찾으면 문맥이 달라집니다.',
     '`grep` 에는 찾은 줄의 앞·뒤 몇 줄을 함께 보여 주는 옵션이 있습니다. 앞과 뒤 줄 수가 서로 다르니 각각 따로 주는 옵션을 쓰세요. 무엇을 찾을지도 정확히 정하세요.',
     "grep -B3 -A2 'ERROR.*req=r-4821 ' /srv/lab/app.log > /tmp/ctx.txt\ncat /tmp/ctx.txt\n\n# -B3 는 앞 3줄(Before), -A2 는 뒤 2줄(After). req=r-4821 만 찾으면 시작·WARN·재시도 줄까지 걸려 문맥이 달라진다. ERROR 와 번호를 함께 건 패턴이어야 한 곳만 잡힌다",
     APP, [chk('문맥을 저장했다', '[ -s /tmp/ctx.txt ]'),
           chk('오류 줄과 앞 3줄·뒤 2줄이 정확히 들어 있다', 'grep -B3 -A2 "ERROR.*req=r-4821 " /srv/lab/app.log > /tmp/.exp_ctx; cmp -s /tmp/ctx.txt /tmp/.exp_ctx')])
# 2
b.nt('시간대별 오류 수 세기',
     '`/srv/lab/web.log` 는 아침 8시부터 오후 1시까지의 접속 로그입니다. 각 줄은 `날짜 시:분:초 등급 ...` 모양입니다. **ERROR 가 몇 번 났는지 시(時)별로** 세어 `/tmp/hourly.txt` 에 한 줄에 `시 개수` 모양(예: `09 3`)으로 저장하세요. ERROR 가 없는 시간은 적지 않아도 됩니다. 순서는 상관없습니다.',
     '시각 칸의 앞 두 글자가 "시"입니다. 글자 위치로 자르는 도구나 칸을 나눈 뒤 잘라 내는 방법 중 편한 것을 고르고, 같은 값끼리 세는 방법은 기존에 쓰던 것을 떠올려 보세요.',
     "awk '$3==\"ERROR\"{c[substr($2,1,2)]++} END{for(h in c) print h, c[h]}' /srv/lab/web.log | sort > /tmp/hourly.txt\ncat /tmp/hourly.txt\n\n# 같은 결과: awk '$3==\"ERROR\"{print substr($2,1,2)}' web.log | sort | uniq -c 로 세고 순서만 바꿔 적어도 된다. grep ERROR | cut -c12-13 | sort | uniq -c 도 가능",
     WEB, [chk('저장했다', '[ -s /tmp/hourly.txt ]'),
           chk('시별 개수가 맞다', 'awk \'$3=="ERROR"{c[substr($2,1,2)]++} END{for(h in c)print h,c[h]}\' /srv/lab/web.log | sort > /tmp/.exp_h; awk \'{$1=$1}1\' /tmp/hourly.txt | sort > /tmp/.got_h; cmp -s /tmp/.got_h /tmp/.exp_h')])
# 3
b.nt('압축된 옛 로그까지 시간 순으로 찾기',
     '`/srv/lab/rot` 에는 회전된 로그가 있습니다. `app.log`(오늘), `app.log.1`(어제, 평문), `app.log.2.gz`, `app.log.3.gz`(압축). 이번 주 `payment failed` 가 찍힌 줄을 **오래된 것부터 시간 순으로** 모두 `/tmp/fails.log` 에 저장하세요. 압축을 풀어 원본을 바꾸지 마세요(`.gz` 는 그대로 둡니다).',
     '압축 파일을 풀지 않고 내용을 읽거나 찾는 명령이 있고, 평문 파일도 함께 다루는 방식이 있습니다. `app.log*` 처럼 와일드카드로 나열하면 이름 순(오늘 로그가 맨 앞, 번호가 큰 것이 맨 뒤)으로 읽히니, 시간 순과 같은지 확인해 보세요.',
     "cd /srv/lab/rot\nzgrep -h 'payment failed' app.log.3.gz app.log.2.gz app.log.1 app.log > /tmp/fails.log\ncat /tmp/fails.log\n\n# zgrep 은 평문·gz 를 가리지 않는다(-h 는 파일 이름 접두어를 뺌). app.log* 로 쓰면 이름 순이라 오늘 것이 먼저 나온다: 번호가 큰 파일이 오래된 것. 날짜가 줄 맨 앞이라 모아서 sort 해도 된다",
     ROT, [chk('저장했다', '[ -s /tmp/fails.log ]'),
           chk('압축 원본이 그대로다', 'cd /srv/lab/rot && gzip -t app.log.2.gz app.log.3.gz && [ -f app.log.1 ] && [ -f app.log ]'),
           chk('모든 파일의 줄이 시간 순으로 들어 있다', 'cd /srv/lab/rot; { zcat app.log.3.gz app.log.2.gz; cat app.log.1 app.log; } | grep "payment failed" > /tmp/.exp_f; sed "s/[[:space:]]*$//" /tmp/fails.log > /tmp/.got_f; cmp -s /tmp/.got_f /tmp/.exp_f')])
# 4
b.nt('vi 명령을 화면 없이 실행하기 (ex)',
     '`/srv/lab/server.conf` 에서 **주석(`#` 으로 시작하는 줄)을 모두 지우고**, `port=8080` 을 `port=9090` 으로 바꿔 **저장**해야 합니다. 서버 수십 대에 똑같이 적용할 것이라 vim 화면을 열지 않고, vi 에서 콜론(`:`) 뒤에 치던 명령을 줄마다 적은 스크립트 `/srv/lab/edit.ex` 로 만드세요(콜론은 빼고 적습니다).\n\n그 스크립트를 `server.conf` 에 적용해 실제 파일도 바꾸세요. 채점은 `edit.ex` 를 원본 사본에 다시 적용해 봅니다.',
     'vim 에는 화면 없이 명령만 읽는 `ex` 모드가 있고, 조용히 실행하는 옵션과 표준 입력으로 명령을 받는 방법이 있습니다. 줄 지우기는 "패턴에 맞는 모든 줄에 명령" 형태, 저장·종료는 vi 에서 쓰던 그대로입니다.',
     "printf 'g/^#/d\\n%%s/8080/9090/\\nx\\n' > /srv/lab/edit.ex\nex -s /srv/lab/server.conf < /srv/lab/edit.ex\ncat /srv/lab/server.conf\n\n# g/^#/d : 패턴 ^# 에 맞는 모든 줄에 d(삭제). %s/8080/9090/ : 전체 줄 치환. x : 저장하고 종료(wq 도 된다). -s 는 조용히 실행. 저장 명령이 없으면 파일은 안 바뀐다",
     CONF, [chk('스크립트가 있다', '[ -s /srv/lab/edit.ex ]'),
            chk('스크립트를 원본 사본에 적용하면 기대한 결과가 나온다', 'cp /var/tmp/.orig_conf /tmp/.t_conf; timeout 5 ex -s /tmp/.t_conf < /srv/lab/edit.ex >/dev/null 2>&1; printf "port=9090\\ndebug=false\\nworkers=2\\n" > /tmp/.exp_conf; cmp -s /tmp/.t_conf /tmp/.exp_conf'),
            chk('실제 파일도 바뀌었다', 'printf "port=9090\\ndebug=false\\nworkers=2\\n" > /tmp/.exp_conf; cmp -s /srv/lab/server.conf /tmp/.exp_conf')])
# 5
b.nt('epoch 시각을 서울·UTC 시각으로 읽기',
     '`/srv/lab/events.log` 의 첫 칸은 **epoch 초**(1970년부터 센 초)입니다. 처음으로 `FAIL` 이 찍힌 줄의 시각을 사람이 읽는 `2026-01-31 09:05:00` 모양으로 바꿔 `/tmp/when.txt` 에 **두 줄**로 저장하세요. 1행은 **UTC**, 2행은 **서울(UTC+9)** 시각입니다. 날짜가 서로 다를 수 있습니다. (실제 서버에서는 `TZ=Asia/Seoul` 로 서울 시각을 얻지만, 이 연습 환경에는 시간대 데이터가 없어 `Asia/Seoul` 이 오류 없이 UTC 로 처리됩니다. 여기서는 시차를 직접 주는 방법을 쓰세요.)',
     '`date` 는 `@숫자` 형식으로 epoch 를 받을 수 있고, UTC 로 고정하는 옵션도 있습니다. 서울 시각은 시차를 직접 주는 방법(환경 변수 `TZ` 의 시차 표기는 부호가 반대입니다)이나 초를 더하는 방법으로 얻을 수 있습니다.',
     "# 실서버: TZ=Asia/Seoul date -d @$e\ne=$(awk '$2==\"FAIL\"{print $1; exit}' /srv/lab/events.log)\n{ date -u -d @$e '+%F %T'; TZ=KST-9 date -d @$e '+%F %T'; } > /tmp/when.txt\ncat /tmp/when.txt\n\n# date -d @숫자 가 epoch 를 시각으로 바꾼다. TZ=KST-9 는 그 명령 한 번에만 UTC+9 를 준다(POSIX 표기라 부호가 반대: 동쪽이 마이너스). 지역 이름(Asia/Seoul)은 시간대 데이터가 있는 서버에서만 통한다. date -u -d @$((e+32400)) 처럼 9시간(32400초)을 더해도 같다. 같은 순간이 날짜까지 다르게 보일 수 있다",
     EV, [chk('두 줄을 저장했다', '[ "$(wc -l < /tmp/when.txt 2>/dev/null)" -eq 2 ]'),
          chk('1행이 UTC, 2행이 서울 시각이다', 'e=$(awk \'$2=="FAIL"{print $1; exit}\' /srv/lab/events.log); u=$(date -u -d @$e "+%F %T"); k=$(date -u -d @$((e+32400)) "+%F %T"); [ "$(sed -n 1p /tmp/when.txt | tr -d "\\r")" = "$u" ] && [ "$(sed -n 2p /tmp/when.txt | tr -d "\\r")" = "$k" ]')])
# 6
b.nt('서울 시각으로 받은 보고로 로그 자르기',
     '담당자가 "**서울 시간 2026-11-25 03:10:00 이후**에 계속 실패한다"고 알려 왔습니다. `/srv/lab/events.log` 에서 그 시각 **이후(정각 포함)** 의 줄만 `/tmp/after.txt` 에 저장하세요. 시각을 손으로 계산하지 말고 `date` 로 로그와 같은 형식으로 바꿔서 비교하세요. 시간대를 빼먹고 UTC 로 읽으면 엉뚱한 줄이 나옵니다. (실제 서버에서는 `TZ=Asia/Seoul` 로 서울 시각을 얻지만, 이 연습 환경에는 시간대 데이터가 없어 `Asia/Seoul` 이 오류 없이 UTC 로 처리됩니다. 여기서는 시차를 직접 주는 방법을 쓰세요.)',
     '로그의 시각 칸이 어떤 형식인지 먼저 보세요. 보고 받은 시각을 그 형식의 숫자로 바꾼 뒤, 숫자 비교가 되는 도구로 줄을 거릅니다. `date -d` 는 문자열 안의 시차 표기도 이해합니다.',
     "s=$(date -d '2026-11-25 03:10:00 +0900' +%s)\nawk -v s=$s '$1>=s' /srv/lab/events.log > /tmp/after.txt\ncat /tmp/after.txt\n\n# +0900 을 빼면 컨테이너 기본(UTC)으로 읽혀 9시간 뒤의 시각이 된다: 이후 줄이 하나도 안 나온다. TZ=KST-9 date -d '2026-11-25 03:10:00' +%s 도 같다. 숫자(epoch)끼리의 비교라 문자열 비교의 함정이 없다",
     EV, [chk('저장했다', '[ -s /tmp/after.txt ]'),
          chk('서울 03:10:00 정각 이후의 줄만 순서대로 들어 있다', 's=$(date -d "2026-11-25 03:10:00 +0900" +%s); awk -v s=$s \'$1>=s\' /srv/lab/events.log > /tmp/.exp_a; cmp -s /tmp/after.txt /tmp/.exp_a')])
# 7
b.nt('숨김 파일과 빈 폴더에서 깨지는 glob 스크립트 고치기',
     '`/srv/lab/archive.sh` 는 `/srv/lab/stage` 의 파일을 모두 `/srv/lab/arch` 로 옮기는 스크립트입니다. 그런데 (1) `.env` 같은 **숨김 파일은 안 옮겨지고**, (2) stage 가 **비어 있으면** `mv: cannot stat ...` 오류가 나며 실패합니다.\n\n두 문제를 모두 고치세요. 어떤 경우에도 오류 메시지가 없어야 하고(`2>/dev/null` 로 숨기기는 고친 것이 아닙니다), 채점은 파일이 있을 때와 비었을 때를 각각 실행해 봅니다.',
     '`*` 은 점으로 시작하는 이름을 건너뛰고, 맞는 파일이 없으면 `*` 글자 그대로 남습니다. bash 의 `shopt` 에 이 두 동작을 바꾸는 항목이 하나씩 있습니다.',
     "sed -i '2i shopt -s nullglob dotglob' /srv/lab/archive.sh\ncat /srv/lab/archive.sh\nbash /srv/lab/archive.sh; ls -A /srv/lab/arch\n\n# dotglob: * 가 숨김 파일도 포함(. 과 .. 은 포함되지 않는다). nullglob: 맞는 게 없으면 * 가 빈 목록이 된다. find /srv/lab/stage -maxdepth 1 -type f -exec mv -t /srv/lab/arch {} + 로 바꿔도 같은 결과",
     ARCH, [chk('파일이 있을 때 숨김 파일까지 모두 옮겨진다',
                'rm -rf /srv/lab/stage /srv/lab/arch; mkdir -p /srv/lab/stage /srv/lab/arch; for n in a.txt b.txt .env .hidden.conf; do echo x > /srv/lab/stage/$n; done; bash /srv/lab/archive.sh >/tmp/.o 2>/tmp/.e; ls -A /srv/lab/arch | sort | tr "\\n" " " > /tmp/.got_arch; [ "$(cat /tmp/.got_arch)" = ".env .hidden.conf a.txt b.txt " ] && [ -z "$(ls -A /srv/lab/stage)" ] && [ ! -s /tmp/.e ]'),
         chk('비어 있어도 오류 없이 끝난다',
             'rm -rf /srv/lab/stage /srv/lab/arch; mkdir -p /srv/lab/stage /srv/lab/arch; bash /srv/lab/archive.sh >/tmp/.o 2>/tmp/.e; r=$?; [ "$r" = 0 ] && [ ! -s /tmp/.e ] && [ -z "$(ls -A /srv/lab/arch)" ]'),
         chk('오류를 숨겨서 해결하지 않았다', '! grep -v "^[[:space:]]*#" /srv/lab/archive.sh | grep -qE "2>|&>|set \\+e|\\|\\| *true"')])
# 8
b.nt('공지가 실패했는데 롤백까지 되는 배포 한 줄',
     '`/srv/lab/release.sh` 는 `check → deploy → announce`(공지)를 차례로 하고, 하나라도 실패하면 `rollback` 을 하는 한 줄짜리 배포 스크립트입니다. 그런데 **공지만 실패해도** 이미 성공한 배포가 롤백되어 버립니다.\n\n고치세요. 원하는 동작은 이렇습니다.\n- `check` 나 `deploy` 가 실패하면 `rollback` 을 하고, 그 뒤 단계는 하지 않는다\n- `deploy` 까지 성공했다면 `announce` 가 실패해도 `rollback` 하지 않는다\n\n(각 단계는 `/srv/lab/bin/` 의 스크립트이고 실행 기록이 `/srv/lab/calls.log` 에 남습니다. `/srv/lab/flags/fail_이름` 파일이 있으면 그 단계가 실패합니다)',
     '`A && B || C` 의 `C` 는 A 가 실패했을 때만이 아니라 B 가 실패했을 때도 돕니다. 어디까지를 한 묶음으로 보고 그 묶음의 성공 여부로 갈라야 하는지 생각하세요(`if`, 또는 중괄호 묶음).',
     "cat > /srv/lab/release.sh <<'EOF'\n#!/bin/bash\ncd /srv/lab/bin\nif ./check.sh && ./deploy.sh; then\n  ./announce.sh || echo 'announce failed' >&2\nelse\n  ./rollback.sh\nfi\nEOF\n\n# A && B && C || D 에서 C 의 실패도 D 를 부른다. check·deploy 만 묶어 성공/실패로 갈라야 한다. 한 줄로 쓰면 ./check.sh && ./deploy.sh && { ./announce.sh; true; } || ./rollback.sh",
     REL, [chk('모두 성공하면 롤백 없이 공지까지 한다',
               'rm -rf /srv/lab/flags/*; : > /srv/lab/calls.log; bash /srv/lab/release.sh >/dev/null 2>&1; [ "$(tr "\\n" " " < /srv/lab/calls.log)" = "check deploy announce " ]'),
           chk('공지만 실패해도 롤백하지 않는다',
               'rm -rf /srv/lab/flags/*; touch /srv/lab/flags/fail_announce; : > /srv/lab/calls.log; bash /srv/lab/release.sh >/dev/null 2>&1; r="$(tr "\\n" " " < /srv/lab/calls.log)"; rm -f /srv/lab/flags/fail_announce; [ "$r" = "check deploy announce " ]'),
           chk('배포가 실패하면 롤백하고 공지는 하지 않는다',
               'rm -rf /srv/lab/flags/*; touch /srv/lab/flags/fail_deploy; : > /srv/lab/calls.log; bash /srv/lab/release.sh >/dev/null 2>&1; r="$(tr "\\n" " " < /srv/lab/calls.log)"; rm -f /srv/lab/flags/fail_deploy; [ "$r" = "check deploy rollback " ]'),
           chk('점검이 실패하면 배포 없이 롤백한다',
               'rm -rf /srv/lab/flags/*; touch /srv/lab/flags/fail_check; : > /srv/lab/calls.log; bash /srv/lab/release.sh >/dev/null 2>&1; r="$(tr "\\n" " " < /srv/lab/calls.log)"; rm -f /srv/lab/flags/fail_check; [ "$r" = "check rollback " ]')])
# 9
b.choice('A && B || C 는 언제 C 를 실행할까', '쉘 한 줄 `cmd1 && cmd2 || cmd3` 에서 `cmd1` 은 성공했고 `cmd2` 는 실패했습니다. 맞는 설명은?', '8번 실습에서 공지가 실패했을 때 무슨 일이 있었는지 떠올려 보세요.',
         ['cmd3 도 실행된다. || 는 바로 앞 결과만 보기 때문이다', 'cmd3 은 실행되지 않는다. cmd1 이 이미 성공했기 때문이다', 'cmd3 은 cmd1 이 실패했을 때만 실행된다', '쉘이 오류를 내고 이 줄 전체가 실행되지 않는다'], 0,
         '`&&` 와 `||` 는 왼쪽에서 오른쪽으로, 직전까지의 종료 코드만 보고 이어집니다. cmd2 가 실패하면 마지막 종료 코드가 실패이므로 `||` 뒤의 cmd3 이 실행됩니다. "성공하면 B, 아니면 C" 의 if-else 와 같지 않으니 갈림길이 필요하면 `if` 를 쓰세요.')
# 10
b.fill('맞는 파일이 없을 때 * 를 빈 목록으로', '`for f in /srv/lab/stage/*; do ... done` 에서 맞는 파일이 하나도 없으면 `*` 가 글자 그대로 `f` 에 들어가 `mv` 가 실패합니다. 이때 `*` 를 빈 목록으로 만드는 bash 설정을 고르세요.', '7번 실습에서 빈 폴더 문제를 고친 설정입니다.',
       'shopt -s {0}', ['nullglob', 'dotglob', 'globstar', 'extglob', 'nocaseglob'], [0],
       'nullglob 을 켜면 맞는 파일이 없을 때 패턴이 빈 목록으로 바뀝니다. dotglob 은 점으로 시작하는 숨김 파일까지 `*` 에 포함, globstar 는 `**` 로 하위 폴더까지, extglob 은 확장 패턴, nocaseglob 은 대소문자 무시입니다.')
# 11
b.order('보고 받은 시각으로 로그 좁히는 순서', '담당자가 "서울 시간으로 오전 3시 10분 이후부터 실패한다"고만 알려 왔습니다. 보고 쪽을 먼저, 그다음 로그 쪽을 확인한 뒤 바꾸고 줄을 거르는 순서로 놓으세요.', '시각을 비교하려면 어느 쪽의 어떤 정보가 먼저 필요한지 생각해 보세요.',
        ['그 시각을 로그와 같은 형식(epoch 초)의 숫자로 바꾼다', '보고된 시각이 어느 시간대 기준인지 확인한다', '그 숫자 이후의 줄만 뽑아 처음 실패한 줄과 앞뒤를 읽는다', '로그의 시각 칸이 어떤 형식인지 몇 줄 열어 본다'], [1, 3, 0, 2],
        '시간대를 모르면 9시간 틀어질 수 있어 보고 쪽의 기준(서울)을 먼저 확인합니다. 그다음 로그가 epoch 인지 문자열 시각인지 보고, 그 형식으로 보고 시각을 바꿔야 비교할 수 있습니다. 변환이 끝난 뒤에야 구간 줄을 뽑아 읽을 수 있습니다. 특히 보고 쪽을 먼저 확인하는 이유는, 시간대를 모른 채 로그 형식에 맞춰 변환부터 하면 9시간 어긋난 숫자로 엉뚱한 구간을 자르고도 오류가 나지 않아 알아채기 어렵기 때문입니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import plain
plain(b, {
    5: '''# 처음 나온 FAIL 줄의 첫 칸이 epoch 초다
grep -m1 FAIL /srv/lab/events.log

# UTC 를 먼저 쓰고, 서울 시각을 이어 붙인다
date -u -d @1795543740 '+%F %T' > /tmp/when.txt
TZ=KST-9 date -d @1795543740 '+%F %T' >> /tmp/when.txt
cat /tmp/when.txt

# TZ=KST-9 는 그 명령 한 번에만 UTC+9 를 준다. 이 표기는 부호가 반대라 동쪽이 마이너스다''',
})

if __name__ == '__main__':
    preview(b)
