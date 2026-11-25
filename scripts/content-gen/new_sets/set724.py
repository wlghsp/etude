import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 724: 단원 56(find·읽기·출력 서식 모음)의 여섯 번째 짝 실습. 앞선 짝 643·658·669·693·700 이 다루지 않은 각도만 골랐다.
# 비교한 세트(리눅스 터미널·퀴즈 전체 + 형제 파일 641~722 제목):
#   643(-newer/-empty/-prune, tail -n +2, truncate 로그, dd 정확한 크기, split -l+체크섬, printf 표, seq -w/-s, shuf -n), 658(-size 올림, -mtime/-mmin, -perm, -exec +, head -n -N, tail -c, du 겉보기, wc -L 정렬, shuf 시드),
#   669(-iregex, -printf 보고서, -nouser, -lname, -quit, wc -m, numfmt, BOM/CRLF), 693(-L, -atime, csplit, 고정 길이 레코드, printf %(..)T, du --exclude, -execdir), 700(tail -qn1/sed -s, -samefile, -newermt, expand, nl, cmp -l, dd notrunc, tail -F),
#   338(ls -t | tail -n +4 | xargs rm 보관 개수), 650·16·44·347(7일 넘은 로그 삭제/-mtime), 659(gz 깨짐 -t 로 가리기), 699(머리글을 매 조각에 붙여 CSV 나누기), 676(tar 로 설정만 풀기·구조), 708(폴더 뼈대 복제),
#   692(08/09 월 계산 버그), 718(첫 응답에서 끝내기·find 따옴표), 718/689/661(find -delete·-exec), 7·338(gzip/tar 기본), 35(seq 로 파일 만들기) 와 퀴즈 216/284·219/285·222/286.
# 새 점:
#   ① find 의 -o 우선순위: "A -o B -mtime +7 -delete" 는 -mtime/-delete 가 B 에만 걸린다 → 괄호로 묶어 고치는 스크립트(다른 폴더로 재검사). 643 은 -prune -o -print 뿐, 718 은 따옴표 없는 glob
#   ② 끝없이 나오는 표준입력에서 N번째부터 M줄만 뽑고 바로 끝나는 필터(head/tail 이 SIGPIPE 로 앞단을 끝낸다). 전체를 읽는 sed -n 'a,bp' 는 끝나지 않아 실패. 658 은 파일의 head -n -N, 718 은 찾으면 끝내기(find -quit/break)
#   ③ 지난번 실행 이후 추가된 줄만 읽기: 읽은 바이트 위치를 파일에 기억(tail -c +N), 로그가 비워지면 처음부터. 700 의 tail -F 는 따라 읽기, 338/677 은 보관·회전
#   ④ split -C: 줄을 자르지 않고 바이트 한도로 나누기(+ -d 번호 접미사, 최소 조각 수). 643 은 split -l, 693 은 csplit
#   ⑤ 확장자와 내용이 다른 gzip 찾기(매직 넘버 1f8b / gzip -t, 숨김 파일·공백 이름·가짜 .gz·빈 파일). 659 는 깨진 gz 를 이름이 .gz 인 것 중에서 가림, 7·338 은 압축 기본
#   ⑥ seq -f 로 한 달의 모든 날짜 만들기(달 길이는 date 로, 윤년 2월 포함). 692 는 08/09 8진수 버그, 35·643 은 seq 로 파일 이름
#   ⑦ 머리글을 지킨 채 shuf 로 8:2 무작위 분할(겹침 없음, 실행마다 달라야 함). 699 는 머리글을 조각마다 붙이는 순차 분할, 643 은 shuf -n 5 뽑기
#   ⑧ cp --parents 로 .conf 만 하위 경로 그대로 모으기(폴더 이름이 .conf 인 함정, 숨김 폴더, 공백 이름). 708 은 폴더 뼈대만, 676 은 tar 로 풀 때 골라내기
# 학습자는 root (etude-linux, Ubuntu 22.04). 검증기는 풀이·셋업·체크를 sh(dash)로 돌리므로 bash 문법이 필요하면 스크립트 파일로 쓴다. 체크는 여러 번 돌 수 있어 상태를 바꾸지 않고, 임시 파일은 /tmp/.g* 에 쓰고 지운다.

CLEAN = "rm -rf /srv/lab /tmp/*.txt /tmp/*.sh /tmp/.g*; mkdir -p /srv/lab"

# 1. 괄호 없는 -o
SPOOL = CLEAN + r"""
mkdir -p /srv/lab/spool/'dump dir' /srv/lab/spool/logs
cd /srv/lab/spool
touch -d '12 days ago' dump1.tmp dump2.bak 'dump dir/sess3.tmp' logs/rot4.bak notes5.txt tpl6.tmpl keep7.bak.keep
touch -d '2 days ago' fresh8.tmp fresh9.bak 'dump dir/fresh10.bak'
cat > /srv/lab/clean.sh <<'EOF'
#!/bin/bash
# 사용법: bash clean.sh 폴더   (7일 넘은 .tmp 와 .bak 파일 지우기)
find "$1" -type f -name '*.tmp' -o -name '*.bak' -mtime +7 -delete
EOF"""

T1_RUN = r'''t=$(date +%s%N); D=/tmp/.g1d; rm -rf "$D"; mkdir -p "$D/sub dir" "$D/logs"
touch -d '12 days ago' "$D/a$t.tmp" "$D/a$t.bak" "$D/sub dir/b$t.tmp" "$D/logs/c$t.bak" "$D/d$t.txt" "$D/e$t.tmpl" "$D/f$t.bak.keep"
touch -d '2 days ago' "$D/g$t.tmp" "$D/h$t.bak" "$D/sub dir/i$t.bak"
[ -f /srv/lab/clean.sh ] || exit 1
bash /srv/lab/clean.sh "$D" >/dev/null 2>&1 </dev/null
ok=1; '''

# 2. 끝없는 입력
FEED = CLEAN + r"""
cat > /srv/lab/gen.sh <<'EOF'
#!/bin/bash
# 끝없이 이벤트 줄을 내보내는 수집기 (멈추려면 Ctrl-C)
i=1
while true; do echo "evt-$i level=$((i % 5)) ok"; i=$((i + 1)); done
EOF"""

T2_RUN = r'''[ -s /tmp/window.sh ] || exit 1
t=$(date +%s%N)
printf '%s\n' '#!/bin/bash' 'i=1' 'while :; do echo "row-$i-$1"; i=$((i+1)); done' > /tmp/.g2gen.sh
'''

# 3. 이어 읽기
TAILLOG = CLEAN + r"""
printf '2026-11-24 09:00 start\n2026-11-24 09:01 ready\n2026-11-24 09:02 job-1 done\n' > /srv/lab/app.log"""

T3_RUN = r'''[ -s /tmp/newlines.sh ] || exit 1
L=/srv/lab/app.log; P=/srv/lab/app.log.pos; t=$(date +%s)
N() { bash /tmp/newlines.sh 2>/dev/null </dev/null; }
rm -f $P; printf 'a1\na2\na3\n' > $L
'''

# 4. split -C
EXPORT = CLEAN + r"""
awk 'BEGIN{for(i=1;i<=80;i++){s=sprintf("2026-11-24 10:%02d event-%03d payload=",i%60,i); n=(i*37)%55+15; for(j=0;j<n;j++) s=s "x"; print s}}' > /srv/lab/export.log
mkdir -p /srv/lab/out"""

# 5. 내용이 gzip 인 파일
INBOX = CLEAN + r"""
mkdir -p /srv/lab/inbox/archive.gz && cd /srv/lab/inbox
printf 'id,total\n1,10\n2,20\n' | gzip -c > report-1103.csv
printf 'GET /a 200\nGET /b 404\n' | gzip -c > access-1102.log.gz
printf 'GET /c 200\n' | gzip -c > blob.dat
printf 'secret=1\n' | gzip -c > .cache-tok
printf 'GET /d 200\n' > access-1101.log.gz
printf 'id,total\n3,30\n' > 'sales summary.csv'
printf 'hello\n' > README.txt
: > empty.gz
printf '\211PNG\r\n\032\n\000\000' > logo.png
printf 'GET /e 200 GET /f 200\n' | gzip -c | head -c 14 > cut-1104.dat"""

# 6. 날짜 목록
NOTHING = CLEAN

# 7. 무작위 분할
SAMPLES = CLEAN + r"""
{ echo 'id,label,score'; i=1; while [ $i -le 20 ]; do echo "s$i,l$((i % 3)),$((i * 7 % 101))"; i=$((i + 1)); done; } > /srv/lab/samples.csv"""

T7_MK = r'''t=$(date +%s%N)
mk() { f=$1; n=$2; { echo 'id,label,score'; i=1; while [ $i -le $n ]; do echo "r$t-$i,l$((i % 3)),$((i * 7 % 101))"; i=$((i + 1)); done; } > $f; }
[ -s /tmp/trainsplit.sh ] || exit 1
'''

# 8. 구조 유지 복사
SITE = CLEAN + r"""
cd /srv/lab && mkdir -p site/app/ssl site/db/data site/deep/a/b/c site/.hidden site/logs site/legacy.conf
cd site
echo '# app/web.conf' > app/web.conf
echo '# app/ssl/tls.conf' > app/ssl/tls.conf
echo '# db/my backup.conf' > 'db/my backup.conf'
echo '# deep/a/b/c/z.conf' > deep/a/b/c/z.conf
echo '# .hidden/h.conf' > .hidden/h.conf
echo old > app/web.conf.bak; echo 1 > db/data/x.dat; echo l > logs/a.log; echo r > README; echo n > legacy.conf/readme.txt"""

b = SetBuilder(724, '찾기·읽기·서식 손연습 6: 괄호 없는 -o, 끝없는 입력에서 구간 뽑기, 지난번 이후 줄만 읽기, 줄을 자르지 않고 나누기, 내용으로 gzip 찾기, 한 달의 날짜 목록, 머리글 지킨 무작위 분할, 구조 그대로 복사',
               '앞 단원에서 한 줄씩 읽어 본 find·head·tail·split·seq·shuf 를 터미널에서 직접 써 봅니다. -o 앞뒤 조건이 묶이는 방식 때문에 엉뚱하게 동작하는 정리 스크립트를 고치고, 끝나지 않는 출력에서 원하는 구간만 뽑아 끝내는 필터, 지난번 이후 추가된 로그 줄만 이어 읽는 스크립트, 줄을 자르지 않고 크기 한도로 나누기, 확장자가 거짓인 gzip 파일 가려내기, 한 달의 모든 날짜 만들기, 머리글은 두고 데이터만 무작위로 나누기, 설정 파일만 폴더 구조 그대로 복사하기를 합니다.',
               'linux', '리눅스', 56, 90, '🧭',
               [{"title": "find(1)", "url": "https://man7.org/linux/man-pages/man1/find.1.html"},
                {"title": "split(1)", "url": "https://man7.org/linux/man-pages/man1/split.1.html"},
                {"title": "shuf(1)", "url": "https://man7.org/linux/man-pages/man1/shuf.1.html"},
                {"title": "seq(1)", "url": "https://man7.org/linux/man-pages/man1/seq.1.html"},
                {"title": "cp(1)", "url": "https://man7.org/linux/man-pages/man1/cp.1.html"}], 724)

# 1
b.nt('.tmp 는 그대로 남는 정리 스크립트',
     '`/srv/lab/clean.sh 폴더` 는 **7일 넘은 `.tmp` 와 `.bak` 파일**을 지우려고 만든 스크립트입니다. 그런데 `/srv/lab/spool` 에 돌려 보면 `.bak` 만 지워지고 오래된 `.tmp` 는 그대로 남습니다.\n\n스크립트를 고쳐서 **7일 넘은 `.tmp` 와 `.bak` 파일만** 지워지게 하세요. 7일이 안 된 파일과 다른 확장자 파일은 남아야 합니다. 채점은 다른 폴더에 새 파일들을 만들어 스크립트를 돌려 봅니다.',
     '`find` 는 조건을 나란히 쓰면 "그리고", `-o` 는 "또는"인데, 둘이 섞이면 "그리고"가 먼저 묶입니다. 어디까지가 한 덩어리인지 정해 주는 방법을 찾아보세요(`find --help`).',
     "cat > /srv/lab/clean.sh <<'EOF'\n#!/bin/bash\nfind \"$1\" -type f \\( -name '*.tmp' -o -name '*.bak' \\) -mtime +7 -delete\nEOF\nbash /srv/lab/clean.sh /srv/lab/spool\nfind /srv/lab/spool -type f\n\n# 원래 식은 (-type f -name *.tmp) -o (-name *.bak -mtime +7 -delete) 로 묶여서, .tmp 쪽에는 날짜 조건도 지우는 동작도 걸리지 않았다. \\( \\) 로 두 이름 조건을 한 덩어리로 묶으면 -mtime 과 -delete 가 둘 모두에 적용된다. 괄호는 쉘이 먹지 않게 \\ 를 붙인다",
     SPOOL, [chk('7일 넘은 .tmp 와 .bak 이 모두 지워진다', T1_RUN + r'''for f in "$D/a$t.tmp" "$D/a$t.bak" "$D/sub dir/b$t.tmp" "$D/logs/c$t.bak"; do [ -e "$f" ] && ok=0; done; rm -rf "$D"; [ $ok = 1 ]'''),
             chk('새 파일과 다른 확장자 파일은 남는다', T1_RUN + r'''for f in "$D/d$t.txt" "$D/e$t.tmpl" "$D/f$t.bak.keep" "$D/g$t.tmp" "$D/h$t.bak" "$D/sub dir/i$t.bak"; do [ -e "$f" ] || ok=0; done; rm -rf "$D"; [ $ok = 1 ]''')])
# 2
b.nt('끝없이 나오는 출력에서 구간만 뽑기',
     '`bash /srv/lab/gen.sh` 는 이벤트 줄(`evt-1 ...`, `evt-2 ...`)을 끝없이 내보냅니다. 장애 시각이 **10만 번째 줄 근처**라는 것만 알 때, 그 구간만 뽑는 필터 `/tmp/window.sh` 를 만드세요.\n\n사용법은 `... | bash /tmp/window.sh 시작줄 줄수` 이고, 표준입력에서 **시작줄부터 줄수만큼**만 출력한 뒤 **바로 끝나야** 합니다. 예: `bash /srv/lab/gen.sh | bash /tmp/window.sh 100001 3` 은 100001~100003번째 줄 세 줄을 내고 끝납니다. 입력이 모자라면 있는 줄까지만 냅니다.\n\n채점은 다른 끝없는 입력과 짧은 입력으로도 돌려 봅니다(몇 초 안에 끝나야 합니다).',
     '끝없는 입력은 앞쪽 몇 줄만 읽고 멈출 수 있는 도구여야 끝낼 수 있습니다. 필요한 만큼만 받고 끝나면 앞의 프로그램도 함께 멈춘다는 점을 떠올려 보세요.',
     "cat > /tmp/window.sh <<'EOF'\ntail -n +\"$1\" | head -n \"$2\"\nEOF\nbash /srv/lab/gen.sh | bash /tmp/window.sh 100001 3\n\n# tail -n +N 은 N번째 줄부터 내보내고, head -n M 은 M줄을 받으면 끝난다. head 가 끝나면 tail 이 다음 출력에서 SIGPIPE 로 죽고, gen.sh 도 이어서 죽는다. sed -n \"$1,...p\" 만 쓰면 뒤를 안 읽어도 계속 읽어서 끝나지 않는다(sed 에 q 를 붙이면 된다)",
     FEED, [chk('끝없는 입력에서 정확한 구간만 내고 끝난다', T2_RUN + r'''bash /srv/lab/gen.sh | timeout 8 bash /tmp/window.sh 100001 3 > /tmp/.g2a 2>/dev/null
bash /tmp/.g2gen.sh $t | timeout 3 bash /tmp/window.sh 3 2 > /tmp/.g2b 2>/dev/null
for i in 100001 100002 100003; do echo "evt-$i level=$((i % 5)) ok"; done > /tmp/.g2ea
printf 'row-3-%s\nrow-4-%s\n' $t $t > /tmp/.g2eb
ok=0; cmp -s /tmp/.g2a /tmp/.g2ea && cmp -s /tmp/.g2b /tmp/.g2eb && ok=1
rm -f /tmp/.g2*; [ $ok = 1 ]'''),
             chk('입력이 모자라면 있는 줄까지만 낸다', r'''[ -s /tmp/window.sh ] || exit 1
printf 'a\nb\nc\nd\n' | timeout 5 bash /tmp/window.sh 3 5 > /tmp/.g2c 2>/dev/null
printf 'c\nd\n' > /tmp/.g2ec
ok=0; cmp -s /tmp/.g2c /tmp/.g2ec && ok=1
rm -f /tmp/.g2*; [ $ok = 1 ]''')])
# 3
b.nt('지난번 이후 추가된 줄만 읽기',
     '5분마다 `/srv/lab/app.log` 를 확인하는 감시가 있습니다. 매번 처음부터 읽으면 같은 줄을 반복해서 알리게 되니, **지난번 실행 이후에 새로 쓰인 줄만** 표준출력에 내는 스크립트 `/tmp/newlines.sh` 를 만드세요.\n\n- **처음 실행**하면 파일 전체를 냅니다.\n- 어디까지 읽었는지는 `/srv/lab/app.log.pos` 파일에 적어 두고 다음 실행 때 씁니다. (내용 형식은 자유)\n- 새 줄이 없으면 아무것도 내지 않습니다.\n- 로그가 **비워지고 새로 쓰여 전보다 짧아졌으면**(회전) 처음부터 냅니다.\n\n채점은 위치 파일을 지우고 로그를 바꿔 가며 스크립트를 여러 번 돌려 봅니다.',
     '"몇 번째 줄까지"보다 "몇 바이트까지"로 기억하면 로그가 새로 시작됐는지도 크기만으로 알 수 있습니다. `tail` 의 도움말에서 줄이 아닌 바이트 위치부터 읽는 방법을 찾아보세요.',
     "cat > /tmp/newlines.sh <<'EOF'\nlog=/srv/lab/app.log; pos=/srv/lab/app.log.pos\nold=$(cat \"$pos\" 2>/dev/null || echo 0)\nsize=$(stat -c %s \"$log\")\n[ \"$size\" -lt \"$old\" ] && old=0\ntail -c +$((old + 1)) \"$log\" | head -c $((size - old))\necho \"$size\" > \"$pos\"\nEOF\nbash /tmp/newlines.sh; echo ---; bash /tmp/newlines.sh\n\n# tail -c +N 은 N번째 바이트부터 읽는다(1부터 셈). 크기를 먼저 재서 그 지점까지만 읽고 그 크기를 저장하므로, 읽는 도중에 늘어난 줄은 다음 실행에서 나온다. 크기가 저장된 위치보다 작으면 로그가 새로 시작된 것",
     TAILLOG, [chk('처음엔 전체, 그다음엔 새로 쓰인 줄만 낸다', T3_RUN + r'''N > /tmp/.g3a; N > /tmp/.g3b
printf 'n1-%s\nn2-%s\n' $t $t >> $L
N > /tmp/.g3c; N > /tmp/.g3d
printf 'a1\na2\na3\n' > /tmp/.g3ea; printf 'n1-%s\nn2-%s\n' $t $t > /tmp/.g3ec
ok=0; cmp -s /tmp/.g3a /tmp/.g3ea && [ ! -s /tmp/.g3b ] && cmp -s /tmp/.g3c /tmp/.g3ec && [ ! -s /tmp/.g3d ] && ok=1
printf '2026-11-24 09:00 start\n2026-11-24 09:01 ready\n2026-11-24 09:02 job-1 done\n' > $L; rm -f $P /tmp/.g3*; [ $ok = 1 ]'''),
             chk('로그가 비워지고 짧게 새로 쓰이면 처음부터 낸다', T3_RUN + r'''N > /tmp/.g3a
printf 'n1-%s\nn2-%s\n' $t $t >> $L
N > /tmp/.g3c
: > $L; printf 'new\n' >> $L
N > /tmp/.g3e; N > /tmp/.g3f
printf 'new\n' > /tmp/.g3ee
ok=0; cmp -s /tmp/.g3e /tmp/.g3ee && [ ! -s /tmp/.g3f ] && ok=1
printf '2026-11-24 09:00 start\n2026-11-24 09:01 ready\n2026-11-24 09:02 job-1 done\n' > $L; rm -f $P /tmp/.g3*; [ $ok = 1 ]''')])
# 4
b.nt('줄을 자르지 않고 크기 한도로 나누기',
     '`/srv/lab/export.log` (80줄, 약 6KB)를 메일로 보내야 하는데 첨부는 **한 개당 1000바이트**까지입니다. 이 파일을 나눠 `/srv/lab/out/` 폴더(이미 있음)에 `export-00`, `export-01`, … 처럼 **두 자리 번호**가 붙은 조각으로 저장하세요.\n\n- 조각마다 **1000바이트를 넘지 않아야** 합니다.\n- **줄이 중간에서 잘리면 안 됩니다.** (조각을 이어 붙이면 원본과 같고, 각 조각은 줄 끝에서 끝납니다)\n- 조각 수는 **필요한 최소 개수**여야 합니다. (줄마다 한 파일 같은 방식은 안 됩니다)',
     '`split` 에는 줄 수로 나누는 옵션, 바이트로 나누는 옵션이 있는데, 그 사이에 "바이트 한도는 지키되 줄은 자르지 않는" 옵션이 있습니다. 조각 이름의 번호는 숫자 접미사 옵션으로 만듭니다(`split --help`).',
     "split -C 1000 -d /srv/lab/export.log /srv/lab/out/export-\nls -l /srv/lab/out\ncat /srv/lab/out/export-* | cmp - /srv/lab/export.log && echo same\n\n# -C 크기 는 한 조각에 줄을 최대한 채우되 크기를 넘지 않게, 줄은 자르지 않는다. -b 1000 은 정확히 1000바이트마다 끊어 줄 중간이 잘린다. -d 는 aa 대신 00, 01 번호 접미사",
     EXPORT, [chk('조각이 export-두자리번호 이름으로 폴더에 있다', r'''n=$(ls /srv/lab/out | wc -l); [ "$n" -ge 2 ] && [ "$(ls /srv/lab/out | grep -cv '^export-[0-9][0-9]$')" -eq 0 ]'''),
              chk('모든 조각이 1000바이트 이하다', r'''ok=1; for f in /srv/lab/out/*; do [ -f "$f" ] || ok=0; [ "$(stat -c %s "$f" 2>/dev/null || echo 99999)" -le 1000 ] || ok=0; done; [ "$(ls /srv/lab/out | wc -l)" -ge 2 ] && [ $ok = 1 ]'''),
              chk('이어 붙이면 원본과 같고 줄이 잘리지 않았다', r'''cat /srv/lab/out/export-* > /tmp/.g4cat 2>/dev/null; ok=0; cmp -s /tmp/.g4cat /srv/lab/export.log && ok=1
for f in /srv/lab/out/export-*; do [ -s "$f" ] && [ "$(tail -c 1 "$f" | wc -l)" -eq 1 ] || ok=0; done; rm -f /tmp/.g4cat; [ $ok = 1 ]'''),
              chk('조각 수가 필요한 최소 개수다', r'''rm -rf /tmp/.g4d; mkdir -p /tmp/.g4d; split -C 1000 -d /srv/lab/export.log /tmp/.g4d/p-; e=$(ls /tmp/.g4d | wc -l); rm -rf /tmp/.g4d; [ "$(ls /srv/lab/out | wc -l)" -eq "$e" ]''')])
# 5
b.nt('확장자가 거짓인 gzip 파일 가려내기',
     '업로드 폴더 `/srv/lab/inbox` 에는 확장자만 믿을 수 없는 파일이 섞여 있습니다. (`.gz` 인데 압축이 아닌 것도, 압축인데 `.csv` 나 `.dat` 인 것도 있습니다.) **내용 맨 앞이 gzip 표식인 파일**만 찾아 이름을 출력하는 스크립트 `/tmp/findgz.sh` 를 만드세요.\n\n- 사용법: `bash /tmp/findgz.sh 폴더`\n- 판단 기준은 **맨 앞 2바이트가 gzip 표식(16진수 1f 8b)인가**입니다. 끝이 잘려 풀리지 않는 파일도 표식이 맞으면 포함합니다(전송 중 끊긴 파일을 따로 골라 처리하려는 목적).\n- 폴더 **바로 아래의 일반 파일**만 봅니다. (숨김 파일 포함, 폴더는 제외)\n- **경로 없이 파일 이름만** 한 줄에 하나씩 냅니다.\n\n채점은 다른 폴더에 새 파일들을 만들어 돌려 봅니다. `file` 명령은 없습니다.',
     '확장자는 이름일 뿐이고 파일 종류는 보통 맨 앞 몇 바이트(매직 넘버)에 적혀 있습니다. 앞 바이트를 16진수로 찍어 보는 방법도 있고, `od` 같은 도구가 도움이 됩니다. 풀어 보는 검사는 기준과 다릅니다. 숨김 파일은 `*` 에 잡히지 않습니다.',
     "cat > /tmp/findgz.sh <<'EOF'\nfor f in \"$1\"/* \"$1\"/.[!.]*; do\n  [ -f \"$f\" ] && [ \"$(head -c 2 \"$f\" | od -An -tx1 | tr -d ' \\n')\" = 1f8b ] && basename \"$f\"\ndone\nEOF\nbash /tmp/findgz.sh /srv/lab/inbox\n\n# gzip 은 파일 맨 앞이 1f 8b 다(head -c 2 파일 | od -An -tx1). 659 의 gzip -t 는 \"끝까지 온전한가\"를 보는 검사라 끝이 잘린 파일은 거르지만, 여기서는 \"무엇으로 만든 파일인가\"를 맨 앞 표식만으로 판별한다. 잘린 gz 도 표식은 맞다. .[!.]* 는 숨김 파일, [ -f ] 는 폴더 제외",
     INBOX, [chk('스크립트가 있다', '[ -s /tmp/findgz.sh ]'),
             chk('내용이 gzip 인 파일 이름만 정확히 낸다', r'''[ -s /tmp/findgz.sh ] || exit 1
t=$(date +%s%N); D=/tmp/.g5d; rm -rf "$D"; mkdir -p "$D/dir$t.gz"
printf 'id,v\n1,2\n' | gzip -c > "$D/x$t.csv"
printf 'hello\n' | gzip -c > "$D/my $t.txt"
printf 'hello\n' | gzip -c > "$D/blob$t.gz"
printf 'hello\n' | gzip -c > "$D/.cache$t"
printf 'GET /e 200 GET /f 200\n' | gzip -c | head -c 14 > "$D/cut$t.dat"
printf 'plain\n' > "$D/log$t.gz"; : > "$D/empty$t.gz"; printf 'plain\n' > "$D/note$t.txt"
printf '\211PNG\r\n\032\n' > "$D/img$t.png"; printf 'GET\n' > "$D/.dot$t.gz"
bash /tmp/findgz.sh "$D" > /tmp/.g5out 2>/dev/null </dev/null
printf '%s\n' "x$t.csv" "my $t.txt" "blob$t.gz" ".cache$t" "cut$t.dat" > /tmp/.g5exp
ok=0; [ "$(LC_ALL=C sort /tmp/.g5out)" = "$(LC_ALL=C sort /tmp/.g5exp)" ] && ok=1
rm -rf "$D" /tmp/.g5out /tmp/.g5exp; [ $ok = 1 ]''')])
# 6
b.nt('한 달의 모든 날짜 만들기',
     '월별 보고서 파일 이름을 만들려고 합니다. `/tmp/days.sh 연-월` 은 그 달의 **모든 날짜를 `YYYY-MM-DD` 모양으로 한 줄에 하나씩, 1일부터 말일까지** 출력하는 스크립트입니다. 이 스크립트를 만드세요.\n\n예: `bash /tmp/days.sh 2026-11` 은 `2026-11-01` 부터 `2026-11-30` 까지 30줄입니다. 달마다 날수가 다르고 윤년의 2월은 29일입니다. 날수를 직접 적어 두지 말고 계산하세요.',
     '말일은 "다음 달 1일의 하루 전"입니다. `date -d` 는 이런 계산을 글로 받습니다. 1부터 말일까지의 번호에 서식을 붙여 내는 데는 `seq` 의 서식 옵션이 맞습니다.',
     "cat > /tmp/days.sh <<'EOF'\nlast=$(date -d \"$1-01 +1 month -1 day\" +%d)\nseq -f \"$1-%02g\" 1 \"$last\"\nEOF\nbash /tmp/days.sh 2028-02 | tail -n 2\n\n# date -d '2026-11-01 +1 month -1 day' 는 11월 말일. seq -f 는 printf 식 서식을 번호마다 적용한다(%02g 는 두 자리 0 채움). 달 이름을 한 번 더 파싱하지 않으려면 \"$1-01\" 로 날짜를 만든다",
     NOTHING, [chk('30일·31일인 달의 목록이 맞다', r'''[ -s /tmp/days.sh ] || exit 1
ok=1; for m in 2026-11 2026-12 2026-07 2026-10; do bash /tmp/days.sh $m > /tmp/.g6out 2>/dev/null </dev/null; last=$(date -d "$m-01 +1 month -1 day" +%d); : > /tmp/.g6exp; i=1; while [ $i -le $last ]; do printf '%s-%02d\n' $m $i >> /tmp/.g6exp; i=$((i + 1)); done; cmp -s /tmp/.g6out /tmp/.g6exp || ok=0; done
rm -f /tmp/.g6*; [ $ok = 1 ]'''),
             chk('2월의 날수가 해마다 맞다', r'''[ -s /tmp/days.sh ] || exit 1
bash /tmp/days.sh 2026-02 > /tmp/.g6a 2>/dev/null </dev/null; bash /tmp/days.sh 2028-02 > /tmp/.g6b 2>/dev/null </dev/null; bash /tmp/days.sh 2100-02 > /tmp/.g6c 2>/dev/null </dev/null
ok=0; [ "$(wc -l < /tmp/.g6c)" -eq 28 ] && [ "$(tail -n 1 /tmp/.g6c)" = 2100-02-28 ] && [ "$(wc -l < /tmp/.g6a)" -eq 28 ] && [ "$(wc -l < /tmp/.g6b)" -eq 29 ] && [ "$(tail -n 1 /tmp/.g6a)" = 2026-02-28 ] && [ "$(tail -n 1 /tmp/.g6b)" = 2028-02-29 ] && [ "$(head -n 1 /tmp/.g6b)" = 2028-02-01 ] && ok=1
rm -f /tmp/.g6*; [ $ok = 1 ]''')])
# 7
b.nt('머리글은 두고 데이터만 무작위로 나누기',
     '`/srv/lab/samples.csv` 는 첫 줄이 머리글(`id,label,score`)이고 아래가 데이터입니다. 모델을 시험할 때처럼 데이터 줄을 **무작위로 80% 는 `train.csv`, 20% 는 `test.csv`** 로 나누는 스크립트 `/tmp/trainsplit.sh` 를 만드세요.\n\n- 사용법: `bash /tmp/trainsplit.sh 입력.csv 출력폴더` (출력 폴더가 없으면 만듭니다)\n- 두 파일 모두 **첫 줄은 머리글**입니다.\n- 데이터 줄은 **한 줄도 빠지거나 겹치지 않게** 두 파일 중 한 곳에만 들어갑니다. (데이터 줄 수는 항상 5의 배수라 나누어떨어집니다)\n- 실행할 때마다 **다르게** 뽑혀야 합니다.',
     '머리글이 섞이면 안 되니 섞기 전에 따로 떼어 두고, 데이터만 섞은 뒤 앞쪽과 뒤쪽으로 나눕니다. 줄을 섞는 도구는 `shuf` 입니다. 개수는 `wc -l` 로 구합니다(머리글 한 줄 제외).',
     "cat > /tmp/trainsplit.sh <<'EOF'\nin=$1; out=$2; mkdir -p \"$out\"\nn=$(($(wc -l < \"$in\") - 1)); k=$((n * 8 / 10))\nhead -n 1 \"$in\" > \"$out/train.csv\"; head -n 1 \"$in\" > \"$out/test.csv\"\ntail -n +2 \"$in\" | shuf > \"$out/.all\"\nhead -n \"$k\" \"$out/.all\" >> \"$out/train.csv\"\ntail -n +$((k + 1)) \"$out/.all\" >> \"$out/test.csv\"\nrm \"$out/.all\"\nEOF\nbash /tmp/trainsplit.sh /srv/lab/samples.csv /tmp/split-out\nwc -l /tmp/split-out/*.csv\n\n# 머리글째 shuf 하면 머리글이 데이터 사이로 섞여 들어간다. tail -n +2 로 데이터만 섞고, 앞 k줄은 train, 나머지는 test. 같은 섞인 결과를 둘로 자르니 겹치거나 빠지는 줄이 없다",
     SAMPLES, [chk('머리글이 첫 줄이고 80:20 으로 겹침 없이 나뉜다', T7_MK + r'''mk /tmp/.g7in 20; rm -rf /tmp/.g7o; bash /tmp/trainsplit.sh /tmp/.g7in /tmp/.g7o >/dev/null 2>&1 </dev/null
ok=0; if [ "$(head -n 1 /tmp/.g7o/train.csv)" = 'id,label,score' ] && [ "$(head -n 1 /tmp/.g7o/test.csv)" = 'id,label,score' ] && [ "$(tail -n +2 /tmp/.g7o/train.csv | wc -l)" -eq 16 ] && [ "$(tail -n +2 /tmp/.g7o/test.csv | wc -l)" -eq 4 ]; then
  { tail -n +2 /tmp/.g7o/train.csv; tail -n +2 /tmp/.g7o/test.csv; } | sort > /tmp/.g7a; tail -n +2 /tmp/.g7in | sort > /tmp/.g7b; cmp -s /tmp/.g7a /tmp/.g7b && ok=1; fi
rm -rf /tmp/.g7*; [ $ok = 1 ]'''),
             chk('다른 입력·다른 폴더에서도 같은 규칙이다', T7_MK + r'''mk /tmp/.g7in 30; rm -rf /tmp/.g7o; bash /tmp/trainsplit.sh /tmp/.g7in /tmp/.g7o/sub >/dev/null 2>&1 </dev/null
ok=0; if [ "$(head -n 1 /tmp/.g7o/sub/train.csv)" = 'id,label,score' ] && [ "$(tail -n +2 /tmp/.g7o/sub/train.csv | wc -l)" -eq 24 ] && [ "$(tail -n +2 /tmp/.g7o/sub/test.csv | wc -l)" -eq 6 ] && [ "$(grep -c '^id,label' /tmp/.g7o/sub/train.csv /tmp/.g7o/sub/test.csv | grep -vc ':1$')" -eq 0 ]; then
  { tail -n +2 /tmp/.g7o/sub/train.csv; tail -n +2 /tmp/.g7o/sub/test.csv; } | sort > /tmp/.g7a; tail -n +2 /tmp/.g7in | sort > /tmp/.g7b; cmp -s /tmp/.g7a /tmp/.g7b && ok=1; fi
rm -rf /tmp/.g7*; [ $ok = 1 ]'''),
             chk('실행할 때마다 다르게 뽑는다', T7_MK + r'''mk /tmp/.g7in 20; i=0; : > /tmp/.g7sums
while [ $i -lt 4 ]; do rm -rf /tmp/.g7o; bash /tmp/trainsplit.sh /tmp/.g7in /tmp/.g7o >/dev/null 2>&1 </dev/null; md5sum < /tmp/.g7o/test.csv >> /tmp/.g7sums; i=$((i + 1)); done
ok=0; [ "$(sort -u /tmp/.g7sums | wc -l)" -ge 2 ] && ok=1
rm -rf /tmp/.g7*; [ $ok = 1 ]''')])
# 8
b.nt('설정 파일만 폴더 구조 그대로 모아 복사하기',
     '`/srv/lab/site` 아래 여러 깊이에 `.conf` 설정 파일이 흩어져 있습니다. 변경 전 기록을 남기려고 **`.conf` 파일만** `/srv/lab/conf-backup` 아래로 **`site` 기준의 하위 경로를 그대로 지켜서** 복사하세요. (예: `site/` 바로 아래 `x/y.conf` 는 `conf-backup/x/y.conf` 가 됩니다)\n\n- 숨김 폴더 안의 파일, 이름에 공백이 든 파일도 빠지면 안 됩니다.\n- `.conf` 가 아닌 파일과 `.conf` 로 끝나는 **폴더**의 내용물은 딸려 오면 안 됩니다.\n- 원본은 그대로 두세요(옮기기가 아니라 복사).',
     '파일을 복사하면서 원본의 상위 경로까지 대상 아래에 함께 만들어 주는 `cp` 옵션이 있습니다. 어느 폴더에서 실행하느냐에 따라 만들어지는 경로가 달라지니, 기준 폴더로 먼저 들어가 상대 경로로 찾으세요.',
     "mkdir -p /srv/lab/conf-backup\ncd /srv/lab/site && find . -type f -name '*.conf' -exec cp --parents {} /srv/lab/conf-backup \\;\nfind /srv/lab/conf-backup -type f\n\n# cp --parents 원본경로 대상 은 원본의 상위 폴더들을 대상 아래에 만들어 준다. 절대 경로로 찾으면 conf-backup/srv/lab/site/... 로 깊어지므로 cd 로 기준 폴더에 들어가 상대 경로로 찾는다. -type f 가 없으면 이름이 .conf 로 끝나는 폴더(legacy.conf)도 걸려 cp 가 오류를 내고, 거기에 -r 까지 주면 폴더 안의 다른 파일이 딸려 온다",
     SITE, [chk('.conf 파일이 모두 같은 하위 경로에 같은 내용으로 있다', r'''ok=1; n=0; ( cd /srv/lab/site && find . -type f -name '*.conf' ) > /tmp/.g8list
while IFS= read -r p; do n=$((n + 1)); cmp -s "/srv/lab/site/$p" "/srv/lab/conf-backup/$p" || ok=0; done < /tmp/.g8list
rm -f /tmp/.g8list; [ $n -eq 5 ] && [ $ok = 1 ]'''),
             chk('.conf 파일 말고는 아무것도 복사되지 않았다', r'''a=$(cd /srv/lab/conf-backup 2>/dev/null && find . -type f | sort); b=$(cd /srv/lab/site && find . -type f -name '*.conf' | sort); [ -n "$a" ] && [ "$a" = "$b" ]'''),
             chk('원본은 그대로다', r'''[ "$(find /srv/lab/site -type f | wc -l)" -eq 10 ] && [ -s '/srv/lab/site/db/my backup.conf' ] && [ -s /srv/lab/site/.hidden/h.conf ]''')])
# 9
b.choice('크기로 나눌 때 줄이 잘리는지', '줄 하나가 모두 1000바이트보다 짧은 파일에 `split -b 1000 파일` 과 `split -C 1000 파일` 을 각각 실행했습니다. 맞는 설명은?', '앞의 "줄을 자르지 않고 나누기" 실습을 떠올려 보세요.',
         ['-C 는 줄을 끊지 않고 1000바이트 이하로 채우고, -b 는 줄 중간에서도 끊는다', '-b 는 줄 단위로 끊어 1000바이트 이하로 채우고, -C 는 글자 수 단위로 끊어서 줄이 잘린다', '둘 다 줄 중간에서 끊을 수 있고 두 옵션의 차이는 조각 파일 이름의 모양뿐이다', '-C 는 모든 조각을 정확히 1000바이트로 맞추려고 조각의 마지막 줄을 잘라 낸다'], 0,
         '-b 크기는 바이트 수대로 정확히 끊어서 줄 중간이 잘릴 수 있습니다. -C 크기는 한 조각에 줄을 가능한 만큼 채우되 크기를 넘지 않게 하고 줄은 자르지 않습니다. 그래서 조각 크기는 1000 이하이며 정확히 1000이 아닐 수 있습니다. (한 줄이 한도보다 길 때만 -C 도 그 줄을 나눕니다)')
# 10
b.fill('1부터 6 사이의 숫자 하나 무작위로', '주사위 눈처럼 1 이상 6 이하 정수 하나를 무작위로 출력하려고 합니다. 빈칸을 채우세요.', '`shuf` 는 파일의 줄 말고도 숫자 범위를 섞을 수 있습니다.',
       'shuf {0} 1-6 -n 1', ['-i', '-e', '-r', '-z', '-o'], [0],
       '-i 범위는 lo-hi 의 정수들을 섞습니다. -e 는 뒤의 인자를 "그대로 섞을 낱말"로 쓰므로 1-6 이라는 글자 하나가 나오고, -r 은 같은 줄이 되풀이되게 하며 1-6 을 파일 이름으로 읽습니다. -z 는 줄 끝을 NUL 로 보고, -o 는 결과를 파일에 씁니다.')
# 11
b.order('이어 읽기 스크립트가 하는 일의 순서', '지난번 이후 추가된 로그만 내는 스크립트가 한 번 도는 순서입니다. 읽는 도중에도 로그는 늘어날 수 있어 줄을 빠뜨리거나 두 번 내서는 안 됩니다. 또 출력하다가 중간에 실패하면 다음 실행이 같은 줄을 다시 읽어야 하므로, 위치 저장은 맨 마지막에 고정됩니다. 올바른 순서로 놓으세요.', '위치를 저장하는 일을 일찍 해 두면 출력이 실패했을 때 어떻게 될까요?',
        ['출력이 모두 끝난 뒤에야 잰 크기를 새 위치로 저장한다', '위치 다음 바이트부터 잰 크기 지점까지만 출력한다', '로그의 현재 크기를 잰다', '크기가 저장된 위치보다 작으면 위치를 0 으로 되돌린다', '맨 처음에 위치 파일에서 저장된 위치를 읽는다(없으면 0)'], [4, 2, 3, 1, 0],
        '저장된 위치를 읽고 현재 크기를 한 번만 잽니다(재서 쓰는 값은 하나여야 읽는 도중 늘어난 줄을 건너뛰지 않습니다). 크기가 위치보다 작으면 로그가 새로 시작된 것이므로 위치를 0 으로 되돌립니다. 위치부터 잰 크기 지점까지만 출력하고, 위치 저장은 반드시 마지막입니다. 출력 전에 저장하면 출력이 중간에 실패해도 위치가 이미 앞으로 가서 그 줄들을 영영 잃습니다.')

if __name__ == '__main__':
    preview(b)
