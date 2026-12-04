import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1003: 리눅스 단원 53(운영 도구 한 줄씩) 쉬운 실습 — 퀴즈 169·271(찾아서 처리하기: find 조건, -exec 와 xargs, tee·tr·uniq) 뒤에 둔다.
# 근거: 2026-12-04 실습 비중 보강. 단원 53 에서 169·271 두 퀴즈만 뒤따르는 실습이 없었다(바로 다음도 퀴즈 173·272). 번호 1000~1019 는 실습 비중 보강 세트용.
# 비교한 세트(앞 단원에 이미 있음): 21(xargs·tee), 44(-exec·xargs 합계), 49(sort|uniq -c), 338(ls -t|xargs rm), 341(IP 별 횟수),
#   347(-exec mv·cp -t +·-print0|xargs -0·xargs -n1·grep -rl|xargs sed), 480(단어 세기), 649(xargs 병렬).
# 새 각도(퀴즈 169·271 의 함정을 손으로 밟아 보기): -size 단위 올림(-1M 은 빈 파일만), OR 를 괄호로 묶지 않은 지우기,
#   -exec \; 와 + 의 호출 횟수, -newer 로 배포 뒤 바뀐 파일, uniq 는 이웃한 줄만 센다, tr 로 CRLF 줄 끝 지우기.

def put(path, text):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"

R = "/srv/find"
def prep(n):
    return f"rm -rf {R}/q{n} /tmp/small.txt /tmp/changed.txt; mkdir -p {R}/q{n}"

# 1: 크기가 다른 파일 여섯 개 (빈 파일, 100K, 900K, 정확히 1MiB, 1.5M, 3M)
S1 = prep(1) + f"; cd {R}/q1 && : > empty.dat && truncate -s 100K a.dat && truncate -s 900K b.dat && truncate -s 1048576 c.dat && truncate -s 1500K d.dat && truncate -s 3M e.dat"

# 2: 오래된 .tmp·.bak 만 지워야 한다. 새 .tmp 와 오래된 다른 파일은 남긴다
S2 = (prep(2) + f"; cd {R}/q2 && for f in old.tmp old.bak cache/old2.tmp keep.conf old.log; do mkdir -p $(dirname $f); : > $f; touch -d '10 days ago' $f; done"
      + " && : > new.tmp && : > cache/new.bak && touch -d '1 day ago' new.tmp cache/new.bak")
Q2_LEFT = 'cache/new.bak keep.conf new.tmp old.log '

# 3: 알림 프로그램이 파일마다 한 번씩 불린다
NOTIFY = "#!/bin/sh\necho \"call: $*\" >> /srv/find/q3/notify.log\n"
REPORT = "#!/bin/sh\n# 오늘 만든 보고서 파일을 알림 프로그램에 넘긴다\nfind /srv/find/q3/out -name '*.csv' -exec /srv/find/q3/notify {} \\;\n"
S3 = (prep(3) + f"; mkdir -p {R}/q3/out && for n in sales stock users refunds; do echo x > {R}/q3/out/$n.csv; done; echo x > {R}/q3/out/readme.txt; "
      + put(f"{R}/q3/notify", NOTIFY) + "; " + put(f"{R}/q3/report.sh", REPORT) + f"; chmod +x {R}/q3/notify {R}/q3/report.sh")

# 4: 배포 표시 파일 DEPLOYED 보다 나중에 바뀐 파일 셋 (하나는 하위 폴더)
S4 = (prep(4) + f"; cd {R}/q4 && mkdir -p app/conf app/lib && for f in app/main.py app/util.py app/conf/app.yml app/conf/log.yml app/lib/db.py app/lib/cache.py app/README; do echo x > $f; touch -d '3 hours ago' $f; done"
      + " && touch -d '2 hours ago' DEPLOYED && touch -d '1 hour ago' app/util.py app/conf/app.yml app/lib/cache.py")
Q4_ANS = f'{R}/q4/app/conf/app.yml {R}/q4/app/lib/cache.py {R}/q4/app/util.py '

# 5: 가장 많이 온 IP 를 고르는 스크립트. 정렬 없이 uniq -c 를 써서 한 번에 몰려온 IP 를 뽑는다
TOP = "#!/bin/sh\n# 접속 로그에서 요청이 가장 많은 IP 하나를 출력한다\nf=${1:-/srv/find/q5/access.log}\ncut -d' ' -f1 \"$f\" | uniq -c | sort -rn | head -1 | awk '{print $2}'\n"
def log_lines(seq):
    return ''.join(f"{ip} - - [04/Dec/2026:09:{i // 60:02d}:{i % 60:02d} +0900] \"GET /item/{i} HTTP/1.1\" 200 512\n" for i, ip in enumerate(seq))
# 10.0.0.7 은 띄엄띄엄 7번, 10.0.0.9 는 한 번에 몰려 5번
A = ['10.0.0.7', '10.0.0.3', '10.0.0.7', '10.0.0.5', '10.0.0.7', '10.0.0.3', '10.0.0.9', '10.0.0.9', '10.0.0.9', '10.0.0.9', '10.0.0.9',
     '10.0.0.7', '10.0.0.5', '10.0.0.7', '10.0.0.3', '10.0.0.7', '10.0.0.5', '10.0.0.7']
# 채점용 두 번째 로그: 172.16.0.4 가 띄엄띄엄 6번, 172.16.0.8 이 한 번에 4번
B = ['172.16.0.4', '172.16.0.2', '172.16.0.4', '172.16.0.8', '172.16.0.8', '172.16.0.8', '172.16.0.8', '172.16.0.4', '172.16.0.2',
     '172.16.0.4', '172.16.0.2', '172.16.0.4', '172.16.0.4']
S5 = (prep(5) + "; " + put(f"{R}/q5/access.log", log_lines(A)) + "; " + put("/var/tmp/.find_q5.log", log_lines(B)) + "; "
      + put(f"{R}/q5/top.sh", TOP) + f"; chmod +x {R}/q5/top.sh")

# 6: 윈도우에서 고쳐 올린 스크립트. 줄 끝이 CRLF 라 #!/bin/sh\r 를 찾지 못한다
DEPLOY = "#!/bin/sh\r\nAPP=etude\r\necho \"deploy $APP OK\"\r\n"
S6 = prep(6) + "; " + put(f"{R}/q6/deploy.sh", DEPLOY) + f"; chmod +x {R}/q6/deploy.sh"

b = SetBuilder(1003, '찾아서 처리하기 손연습: 크기 조건의 올림, 괄호 없는 OR, -exec 호출 횟수, 배포 뒤 바뀐 파일, uniq 의 함정, CRLF 줄 끝',
               '앞 퀴즈에서 본 find·xargs·uniq·tr 의 함정을 직접 밟아 보고 고칩니다. -size 단위 올림, 괄호 없이 쓴 OR, -exec 의 \\; 와 +, -newer, 정렬 없는 uniq -c, 윈도우 줄 끝을 차례로 다룹니다.',
               'linux', '리눅스', 53, 0, '🔎',
               [{"title": "find(1)", "url": "https://man7.org/linux/man-pages/man1/find.1.html"}, {"title": "uniq(1)", "url": "https://man7.org/linux/man-pages/man1/uniq.1.html"}], 1003)
b.use_case = '오래된 파일을 지우다 엉뚱한 파일까지 지우거나, 집계 결과가 이상하거나, 윈도우에서 올린 스크립트가 안 돌 때 원인을 찾는 데 써요.'

# 1
b.nt('1MiB 보다 작은 파일 고르기',
     f'`{R}/q1` 에서 크기가 1MiB(1048576바이트)보다 작은 파일의 이름을 한 줄에 하나씩, 경로 없이 이름만 `/tmp/small.txt` 에 쓰세요. `find {R}/q1 -size -1M` 을 먼저 해 보고 결과가 왜 이상한지도 보세요.',
     '-size 는 크기를 단위(M)로 올림한 뒤 비교합니다. 100K 파일도 1M 로 올림되니 "1M 보다 작다"에 들지 않습니다. 더 작은 단위로 써 보세요. 이름만 뽑는 방법은 `-printf` 에 있습니다.',
     f"find {R}/q1 -size -1M\nls -l {R}/q1\nfind {R}/q1 -type f -size -1048576c -printf '%f\\n' | sort > /tmp/small.txt\ncat /tmp/small.txt\n\n# -size -1M 은 '올림해서 0M' 인 파일, 곧 빈 파일만 고른다. 작은 단위(c, k)로 써야 생각한 대로 나온다",
     S1,
     [chk('/tmp/small.txt 에 세 파일이 있다', '[ "$(grep -c . /tmp/small.txt)" = 3 ]'),
      chk('1MiB 보다 작은 파일만 정확히 골랐다', '[ "$(sed "s#.*/##" /tmp/small.txt | sort | tr "\\n" " ")" = "a.dat b.dat empty.dat " ]')])

# 2
b.nt('오래된 임시 파일만 지우기',
     f'`{R}/q2` 아래(하위 폴더 포함)에서 이름이 `.tmp` 나 `.bak` 로 끝나고 7일보다 오래된 파일만 지우세요. 새 임시 파일과 다른 이름의 오래된 파일은 남아야 합니다. 지우기 전에 같은 조건으로 `-print` 를 해서 목록부터 확인하세요.',
     '`A -o B C` 는 `A -o (B 그리고 C)` 로 읽힙니다. OR 로 묶을 두 이름 조건을 `\\( ... \\)` 로 감싸야 -mtime 이 둘 다에 걸립니다.',
     f"cd {R}/q2\nfind . -type f \\( -name '*.tmp' -o -name '*.bak' \\) -mtime +7 -print\nfind . -type f \\( -name '*.tmp' -o -name '*.bak' \\) -mtime +7 -delete\nfind . -type f | sort\n\n# 괄호가 없으면 A -o (B 그리고 C 그리고 -delete) 로 묶여 -mtime 과 -delete 가 .bak 에만 걸린다. .tmp 는 하나도 안 지워진다. -delete 는 늘 같은 조건의 -print 로 확인한 뒤 끝에 붙인다",
     S2,
     [chk('오래된 .tmp·.bak 이 지워졌다', f'[ ! -e {R}/q2/old.tmp ] && [ ! -e {R}/q2/old.bak ] && [ ! -e {R}/q2/cache/old2.tmp ]'),
      chk('남겨야 할 파일은 그대로다', f'[ "$(cd {R}/q2 && find . -type f | sed "s#^\\./##" | sort | tr "\\n" " ")" = "{Q2_LEFT}" ]')])

# 3
b.nt('알림을 한 번에 보내기',
     f'`{R}/q3/report.sh` 는 보고서 파일(`.csv`)을 찾아 알림 프로그램 `{R}/q3/notify` 에 넘깁니다. 지금은 파일마다 알림이 한 번씩 가서 담당자가 알림을 네 번 받습니다. `report.sh` 를 고쳐 `notify` 가 한 번만, 모든 `.csv` 파일을 인자로 받아 불리게 하세요. 결과는 `{R}/q3/notify.log` 에 쌓입니다.',
     '-exec 를 닫는 방식은 두 가지이고, 명령을 몇 번 실행하는지가 다릅니다.',
     f"{R}/q3/report.sh; cat {R}/q3/notify.log\nsed -i 's/{{}} \\\\;/{{}} +/' {R}/q3/report.sh\ncat {R}/q3/report.sh\n: > {R}/q3/notify.log; {R}/q3/report.sh; cat {R}/q3/notify.log\n\n# + 는 xargs 처럼 인자를 모아 넘겨 프로세스를 적게 띄운다. 인자가 아주 많으면 몇 번으로 나눠 부른다",
     S3,
     [chk('report.sh 가 여전히 find 로 찾는다', f'grep -q "find {R}/q3/out" {R}/q3/report.sh'),
      chk('notify 가 한 번만, csv 네 개를 받아 불린다', f': > {R}/q3/notify.log; {R}/q3/report.sh >/dev/null 2>&1; [ "$(grep -c . {R}/q3/notify.log)" = 1 ] && [ "$(grep -o "[a-z]*\\.csv" {R}/q3/notify.log | sort | tr "\\n" " ")" = "refunds.csv sales.csv stock.csv users.csv " ]')])

# 4
b.nt('배포 뒤에 바뀐 파일 찾기',
     f'배포할 때 `{R}/q4/DEPLOYED` 파일을 만들어 두었습니다. 그 뒤로 누군가 `{R}/q4/app` 아래 파일을 손으로 고쳤습니다. 배포 뒤에 바뀐 파일의 전체 경로를 한 줄에 하나씩 `/tmp/changed.txt` 에 쓰세요.',
     '`find -newer 파일` 은 그 파일보다 수정 시각이 나중인 것을 고릅니다. 날짜를 직접 계산할 필요가 없습니다. 폴더도 수정 시각이 있으니 파일만 고르세요.',
     f"ls -l --time-style=+%H:%M {R}/q4/DEPLOYED\nfind {R}/q4/app -type f -newer {R}/q4/DEPLOYED | sort > /tmp/changed.txt\ncat /tmp/changed.txt\n\n# 배포 스크립트 끝에 touch 로 표시 파일을 남겨 두면, 나중에 '배포 뒤 누가 손댔나' 를 이렇게 바로 찾을 수 있다",
     S4,
     [chk('/tmp/changed.txt 에 세 파일이 있다', '[ "$(grep -c . /tmp/changed.txt)" = 3 ]'),
      chk('배포 뒤에 바뀐 파일만 전체 경로로 골랐다', f'[ "$(sort /tmp/changed.txt | tr "\\n" " ")" = "{Q4_ANS}" ]')])

# 5
b.nt('가장 많이 온 IP 를 잘못 고르는 스크립트',
     f'`{R}/q5/top.sh` 는 접속 로그에서 요청이 가장 많은 IP 를 출력해야 합니다. 그런데 `access.log` 를 직접 세어 보면 다른 IP 가 더 많습니다. 스크립트를 고쳐 맞는 IP 가 나오게 하세요. 스크립트는 로그 파일 경로를 인자로 받을 수 있어야 합니다(지금처럼 `$1`).',
     '`uniq -c` 는 바로 이웃한 같은 줄만 묶어 셉니다. 떨어져 나온 같은 IP 는 따로 세어집니다. uniq 앞에서 무엇을 해야 할까요?',
     f"{R}/q5/top.sh\ncut -d' ' -f1 {R}/q5/access.log | sort | uniq -c | sort -rn\nsed -i 's/| uniq -c/| sort | uniq -c/' {R}/q5/top.sh\n{R}/q5/top.sh\n\n# uniq 는 정렬된 입력을 가정한다. sort | uniq -c | sort -rn 순서를 한 묶음으로 외워 두면 좋다",
     S5,
     [chk('access.log 에서 가장 많은 IP 를 고른다', f'[ "$({R}/q5/top.sh 2>/dev/null)" = 10.0.0.7 ]'),
      chk('다른 로그를 줘도 맞게 고른다', f'[ "$({R}/q5/top.sh /var/tmp/.find_q5.log 2>/dev/null)" = 172.16.0.4 ]')])

# 6
b.nt('윈도우 줄 끝 때문에 안 도는 스크립트',
     f'윈도우에서 고쳐 올린 `{R}/q6/deploy.sh` 를 실행하면 `bad interpreter` 오류가 납니다. 줄 끝의 CR 문자를 지워 `{R}/q6/deploy.sh` 로 실행했을 때 `deploy etude OK` 가 나오게 하세요.',
     '`cat -A` 로 줄 끝을 보세요. 특정 문자 하나만 지우는 도구로 고친 새 파일을 만들어 바꿔 넣고, 실행 권한도 확인하세요.',
     f"{R}/q6/deploy.sh\ncat -A {R}/q6/deploy.sh\ntr -d '\\r' < {R}/q6/deploy.sh > /tmp/deploy.sh.new\nmv /tmp/deploy.sh.new {R}/q6/deploy.sh\nchmod +x {R}/q6/deploy.sh\n{R}/q6/deploy.sh\n\n# 커널은 #! 줄을 그대로 읽어 '/bin/sh\\r' 라는 프로그램을 찾는다. dos2unix 가 없어도 tr 하나로 고칠 수 있다",
     S6,
     [chk('CR 문자가 남아 있지 않다', f'[ -f {R}/q6/deploy.sh ] && ! grep -q "$(printf \'\\r\')" {R}/q6/deploy.sh'),
      chk('실행하면 deploy etude OK 가 나온다', f'[ "$({R}/q6/deploy.sh 2>/dev/null)" = "deploy etude OK" ]')])

b.choice('-size -1M 이 고르는 것',
         '`find . -size -1M` 은 어떤 파일을 고를까요?',
         '-size 는 단위로 올림한 크기를 비교합니다.',
         ['크기가 0 인 빈 파일만', '1MiB 보다 작은 모든 파일', '1MB(1000000바이트)보다 작은 모든 파일', '아무것도 고르지 않는다'], 0,
         '-size 는 크기를 단위(여기서는 MiB)로 올림합니다. 1바이트 파일도 1M 이 되므로 "1M 보다 작다"는 0M, 곧 빈 파일뿐입니다. 1MiB 미만을 고르려면 `-size -1048576c` 나 `-size -1024k` 처럼 작은 단위를 씁니다.')

b.fill('여러 파일을 모아 한 번에 실행',
       '찾은 파일을 모두 모아 `gzip` 을 한 번만 실행하려고 합니다. 빈칸을 고르세요.',
       '-exec 를 닫는 두 가지 방식 중 인자를 모으는 쪽입니다.',
       "find /var/log/app -name '*.log' -mtime +7 -exec gzip {} {0}",
       ['+', '\\;', '|', '&&'], [0],
       '`+` 는 찾은 파일을 모아 명령을 적게 실행하고, `\\;` 는 파일마다 한 번씩 실행합니다. `|` 와 `&&` 는 -exec 를 닫을 수 없습니다.')

b.order('조건으로 파일을 안전하게 지우는 순서',
        '오래된 임시 파일을 find 로 지우려고 합니다. 엉뚱한 파일을 지우지 않게 안전한 순서로 카드를 놓으세요.',
        '-delete 는 되돌릴 수 없습니다.',
        ['같은 조건 끝에 -delete 를 붙여 실행한다', '조건을 쓰고 -print 로 목록만 본다', '남은 파일을 다시 find 로 확인한다', '목록에 남겨야 할 파일이 없는지 본다'], [1, 3, 0, 2],
        '먼저 -print 로 고른 목록을 보고, 지우면 안 되는 파일이 없는지 확인한 뒤 같은 조건 그대로 -delete 를 끝에 붙입니다. 끝나면 남은 파일을 다시 봅니다. -delete 를 조건 앞에 쓰면 모든 파일을 지우니 늘 맨 끝에 둡니다.')

if __name__ == '__main__':
    preview(b)
