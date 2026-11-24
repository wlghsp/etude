import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 669: 단원 56(find·읽기·출력 서식 모음)의 세 번째 짝 실습. 643(-newer/-empty/-prune, tail +2, truncate, dd, split, printf 표, seq -w, shuf), 658(-size 올림, -mtime 경계, -perm -002, -exec +, head -n -N, tail -c, sparse du, printf %*s, seq -f, shuf --random-source)가 못 다룬 각도.
# 비교한 세트(리눅스 터미널 전체): 347(-name/-type/-maxdepth, print0|xargs), 44, 21(xargs, 하드링크 만들기, 크기 바이트), 49(wc -l), 341(wc -l), 370(하드/심볼릭 링크 만들기·readlink·링크 수), 480(sort -h),
#   641(하드 링크 inode, 깨진 링크 -xtype l), 65·232·517(chown/chmod 로 소유자 바꾸기, 주인 이름이 있는 경우), 643, 658, 659(sort), 661(웹 폴더 소유), 649/650(xargs·최근 로그) 와 형제 세트 644~668 제목.
# 새 점:
#   ① find -iregex(전체 경로 정규식 + 대소문자 무시)로 이름 규칙 맞추기 — 347 은 -name 글롭만, 643/658 도 정규식 없음
#   ② find -printf 로 "날짜 크기 경로" 보고서 → 크기 순 상위 3 (공백 들어간 이름 포함) — 643 은 printf 로 표를 찍지만 find 가 아니다
#   ③ -nouser/-nogroup 으로 주인 없는 파일만 골라 root 로 (계정 삭제 뒤 남은 파일) — 65/232/517 은 이름 있는 계정에게 넘기기, 661 은 서비스 계정. 다른 계정 파일을 건드리지 않아야 통과
#   ④ -lname 으로 "어디를 가리키는가"(상대 경로·깨진 링크 포함) 기준 심볼릭 링크 찾기 — 641 은 깨진 링크 -xtype l 뿐
#   ⑤ -exec ... \; -quit 로 첫 일치에서 탐색 끝내기(스크립트를 다른 트리에서도 다시 돌려 하드코딩 차단)
#   ⑥ wc -c(바이트) vs wc -m(글자) — LC_ALL=C 로 세면 바이트, LC_ALL=C.UTF-8 로 세면 글자(UTF-8 한글)임을 로케일을 명시해 직접 비교 — 49/341 은 wc -l 만
#   ⑦ numfmt --header --to=iec --field=1 로 바이트를 사람이 읽는 단위로 (표준입력 스크립트, 다른 입력으로도 검사) — 480 은 sort -h, 21 은 바이트 확인
#   ⑧ BOM·CRLF 를 xxd/od 로 찾아 지운 사본 만들기 (눈에 안 보이는 바이트) — 658 의 tail -c 는 꼬리표 떼기, 여기는 머리 BOM + 줄 끝 CR
# 학습자는 root (etude-linux, Ubuntu 22.04, LANG 은 실제 터미널에서는 C.UTF-8 이 주입되므로 로케일은 체크에서 명시한다). column 은 이미지에 없어 쓰지 않았다. 검증기는 sh(dash)로 풀이·셋업·체크를 돌린다.

CLEAN = "rm -rf /srv/lab /tmp/*.txt /tmp/*.sh /tmp/.e* /tmp/.x*; mkdir -p /srv/lab"

REPORTS = CLEAN + r"""
mkdir -p /srv/lab/reports/old /srv/lab/reports/misc && cd /srv/lab/reports
for f in sales-2026-01.csv sales-2026-02.CSV sales-2026-1.csv sales-26-03.csv sales-2026-03.csv.bak \
         old/sales-2026-04.csv cost-2026-05.csv Sales-2026-06.csv misc/sales-2026-07.txt; do echo x > "$f"; done"""

UPLOADS = CLEAN + r"""
mkdir -p /srv/lab/uploads/sub && cd /srv/lab/uploads
truncate -s 5000000 video.mp4; truncate -s 2500000 'q1 report.log'; truncate -s 800000 sub/dump.sql
truncate -s 120000 notes.txt; truncate -s 40000 thumb.png; truncate -s 300 tiny.cfg
touch -d '2026-03-05 12:00:00' video.mp4; touch -d '2026-02-11 12:00:00' 'q1 report.log'
touch -d '2026-01-20 12:00:00' sub/dump.sql; touch -d '2026-03-01 12:00:00' notes.txt
touch -d '2026-03-07 12:00:00' thumb.png; touch -d '2026-03-08 12:00:00' tiny.cfg
find /srv/lab/uploads -type f -exec touch -a -d '2020-06-15 12:00:00' {} +"""

EXPORT = CLEAN + r"""
mkdir -p /srv/lab/export/sub && cd /srv/lab/export
echo data1 > f1.dat; echo data2 > f2.dat; echo data3 > f3.dat; echo data4 > f4.dat; echo data5 > sub/f5.dat
chown 4242:4242 f1.dat; chown 0:4243 f2.dat; chown 1:1 f3.dat; chown 0:0 f4.dat; chown 4242:0 sub/f5.dat"""

LINKS = CLEAN + r"""
mkdir -p /srv/lab/old-releases/app-1 /srv/lab/old-releases/app-2 /srv/lab/releases/app-3 /srv/lab/www/sub
echo n > /srv/lab/old-releases-notes.txt; echo r > /srv/lab/www/readme.txt
cd /srv/lab/www
ln -s /srv/lab/old-releases/app-1 a
ln -s ../old-releases/app-2 b
ln -s /srv/lab/releases/app-3 c
ln -s /srv/lab/old-releases-notes.txt d
ln -s /srv/lab/old-releases/app-1 sub/e
ln -s /srv/lab/old-releases/gone g"""

KEYS_TREE = ("rm -rf /srv/lab/keys; mkdir -p /srv/lab/keys/a/deep /srv/lab/keys/b /srv/lab/keys/c; "
             "touch /srv/lab/keys/a/one.pem /srv/lab/keys/a/deep/two.pem /srv/lab/keys/b/three.pem /srv/lab/keys/c/four.pem /srv/lab/keys/c/skip.txt")
KEYS = CLEAN + "; mkdir -p /srv/lab/bin; printf '#!/bin/sh\\nfor a in \"$@\"; do echo \"$a\" >> /srv/lab/seen.log; done\\n' > /srv/lab/bin/note; chmod +x /srv/lab/bin/note; : > /srv/lab/seen.log; " + KEYS_TREE

MEMO = CLEAN + "; perl -CO -e 'print \"\\x{d55c}\\x{ae00}\" x 37, \"ab\\n\"' > /srv/lab/memo.txt"

VOLS = CLEAN + r"""
printf 'BYTES NAME\n3145728 db.img\n1572864 logs.tar\n20480 cache.bin\n512 tiny.cfg\n1073741824 backup.snap\n' > /srv/lab/vols.txt"""

BOM = CLEAN + r"""
printf '\357\273\277id,name,city\r\n1,Kim,Seoul\r\n2,Lee,Busan\r\n' > /srv/lab/export.csv"""

b = SetBuilder(669, '찾기·읽기·서식 손연습 3: 정규식으로 이름 찾기, find 보고서, 주인 없는 파일, 링크 목적지, 첫 일치에서 멈추기, 글자와 바이트, 크기 단위, 숨은 BOM',
               'find 와 읽기 도구를 한 걸음 더 써 봅니다. 이름 규칙을 정규식으로 맞춰 찾고, find 가 직접 날짜·크기·경로를 찍어 큰 파일 상위 3개 보고서를 만들고, 계정이 삭제되어 주인 없는 파일만 골라 root 로 넘기고, 심볼릭 링크를 가리키는 곳으로 찾고, 첫 번째로 찾은 파일에서 탐색을 끝내는 스크립트를 만듭니다. 한글 글자 수와 바이트 수가 왜 다른지 직접 세 보고, 바이트 수를 K·M·G 단위로 바꾸는 필터를 만들고, 눈에 안 보이는 BOM 과 CRLF 를 찾아 지운 사본을 만듭니다.',
               'linux', '리눅스', 56, 86, '🔍',
               [{"title": "find(1)", "url": "https://man7.org/linux/man-pages/man1/find.1.html"},
                {"title": "wc(1)", "url": "https://man7.org/linux/man-pages/man1/wc.1.html"},
                {"title": "numfmt(1)", "url": "https://man7.org/linux/man-pages/man1/numfmt.1.html"},
                {"title": "xxd(1)", "url": "https://manpages.ubuntu.com/manpages/jammy/man1/xxd.1.html"}], 7)

# 1
b.nt('이름 규칙을 정규식으로 맞춰 찾기',
     '`/srv/lab/reports` 아래(하위 폴더 포함)에서 월별 매출 파일만 찾으려 합니다. 이름은 `sales-연도4자리-월2자리.csv` 모양이고, 확장자나 첫 글자의 **대소문자는 가리지 않습니다**. 이름 뒤에 `.bak` 같은 것이 더 붙은 파일, 자리 수가 다른 파일, 다른 접두어 파일은 빼야 합니다.\n\n찾은 파일의 경로를 한 줄에 하나씩 `/tmp/matched.txt` 에 저장하세요. (순서는 상관없음)',
     '`-name` 의 글롭(`*`)은 "숫자 4개"를 말할 수 없습니다. 이름 규칙을 더 정확히 적을 방법이 `find` 에 있습니다. 대소문자를 무시하는 형태도 있고, 정규식 종류를 고르는 옵션도 있습니다.',
     "find /srv/lab/reports -type f -regextype posix-extended -iregex '.*/sales-[0-9]{4}-[0-9]{2}\\.csv' > /tmp/matched.txt\ncat /tmp/matched.txt\n\n# -regex 는 이름이 아니라 경로 전체에 맞춰야 해서 앞에 .*/ 가 필요하다. 기본 정규식 종류(emacs)는 {4} 반복을 모르므로 -regextype posix-extended 로 종류를 바꾼다. -iregex 는 대소문자를 무시한다. -iname 'sales-[0-9][0-9][0-9][0-9]-[0-9][0-9].csv' 도 같은 결과를 낸다",
     REPORTS, [chk('찾은 경로를 저장했다', '[ -s /tmp/matched.txt ]'),
               chk('조건에 맞는 파일만 정확히 골랐다',
                   'sed \'s#^\\./##; s#^/srv/lab/reports/##; s#^reports/##\' /tmp/matched.txt | grep -v \'^$\' | LC_ALL=C sort -u | tr \'\\n\' \' \' > /tmp/.x1; '
                   'printf \'%s\\n\' Sales-2026-06.csv old/sales-2026-04.csv sales-2026-01.csv sales-2026-02.CSV | LC_ALL=C sort | tr \'\\n\' \' \' > /tmp/.x2; cmp -s /tmp/.x1 /tmp/.x2')])
# 2
b.nt('find 로 날짜·크기·경로 보고서 만들기',
     '`/srv/lab/uploads` 의 용량을 정리하려고 큰 파일 상위 3개의 보고서가 필요합니다(하위 폴더 포함, 파일만). 한 줄에 **`수정날짜 크기(바이트) 경로`** 를 공백 하나로 구분해 적고, 날짜는 `2026-03-05` 모양입니다. **큰 것부터** 3줄을 `/tmp/top3.txt` 에 저장하세요.\n\n`ls -l` 의 출력을 손으로 다듬지 말고, 이름에 공백이 있는 파일이 있어도 깨지지 않게 하세요.',
     '`find` 는 찾은 파일마다 원하는 서식으로 한 줄씩 찍는 동작이 있습니다. 서식 안에서 크기와 수정 시각의 연·월·일을 따로 꺼낼 수 있고(`man find` 의 "-printf"), 나머지는 `sort` 와 `head` 가 합니다.',
     "find /srv/lab/uploads -type f -printf '%TY-%Tm-%Td %s %p\\n' | sort -k2 -nr | head -3 > /tmp/top3.txt\ncat /tmp/top3.txt\n\n# %TY %Tm %Td 는 수정 시각의 연·월·일, %s 는 바이트 크기, %p 는 경로. 날짜가 맨 앞이라 크기를 두 번째 칸(-k2)으로 숫자 역순 정렬한다. 경로 안의 공백은 마지막 칸이라 그대로 남는다",
     UPLOADS, [chk('보고서를 저장했다', '[ -s /tmp/top3.txt ]'),
               chk('날짜·크기·이름이 맞고 큰 순서다',
                   'sed -E \'s/^([^ ]+) ([^ ]+) .*\\//\\1 \\2 /\' /tmp/top3.txt > /tmp/.x1; '
                   'printf \'%s\\n\' "2026-03-05 5000000 video.mp4" "2026-02-11 2500000 q1 report.log" "2026-01-20 800000 dump.sql" > /tmp/.x2; cmp -s /tmp/.x1 /tmp/.x2')])
# 3
b.nt('주인 없는 파일만 root 로 넘기기',
     '퇴사자 계정을 지운 뒤 `/srv/lab/export` 아래(하위 폴더 포함)에 **소유자나 그룹 이름이 없어서 숫자로만 보이는** 파일이 남았습니다. 이런 파일의 소유자와 그룹을 모두 **root** 로 바꾸세요.\n\n멀쩡한 다른 서비스 계정이 가진 파일은 건드리지 말고, 파일을 지우거나 내용을 바꾸면 안 됩니다.',
     '`ls -ln` 으로 숫자 번호를 보면 감이 옵니다. `find` 에는 "소유 계정이 없다", "그룹이 없다" 를 고르는 조건이 따로 있고, 두 조건 중 하나만 맞아도 대상이라 둘을 묶어야 합니다.',
     "ls -lnR /srv/lab/export\nfind /srv/lab/export \\( -nouser -o -nogroup \\) -exec chown root:root {} +\nls -lnR /srv/lab/export\n\n# 소유자만 없는 파일, 그룹만 없는 파일이 모두 대상이라 -o 로 묶는다. chown -R root:root 로 전부 바꾸면 daemon(uid 1) 파일까지 root 가 된다",
     EXPORT, [chk('주인이나 그룹이 없는 파일이 남지 않았다', '[ "$(find /srv/lab/export \\( -nouser -o -nogroup \\) | wc -l)" -eq 0 ] && [ "$(find /srv/lab/export -type f | wc -l)" -eq 5 ]'),
              chk('고른 파일의 소유자와 그룹이 모두 root 다', '[ "$(stat -c %u:%g /srv/lab/export/f1.dat /srv/lab/export/f2.dat /srv/lab/export/sub/f5.dat | sort -u)" = "0:0" ]'),
              chk('다른 계정 파일과 내용은 그대로다', '[ "$(stat -c %u:%g /srv/lab/export/f3.dat)" = "1:1" ] && [ "$(cat /srv/lab/export/f1.dat /srv/lab/export/f3.dat /srv/lab/export/sub/f5.dat | tr -d \'\\n\')" = "data1data3data5" ]')])
# 4
b.nt('가리키는 곳으로 심볼릭 링크 찾기',
     '`/srv/lab/old-releases` 폴더를 곧 지울 예정입니다. `/srv/lab/www` 아래(하위 폴더 포함)의 심볼릭 링크 중 **`old-releases` 폴더 안을 가리키는 것**의 경로를 한 줄에 하나씩 `/tmp/oldlinks.txt` 에 저장하세요. 상대 경로로 걸린 링크, 이미 가리키는 대상이 없어진 링크도 포함합니다. 이름만 비슷한 `old-releases-notes.txt` 를 가리키는 링크나 일반 파일은 빼세요.',
     '`find` 에는 링크 자신의 이름이 아니라 **링크에 적힌 대상 경로**에 글롭을 맞춰 보는 조건이 있습니다. `readlink` 로 하나씩 읽어 가며 확인해도 됩니다.',
     "find /srv/lab/www -type l -lname '*old-releases/*' > /tmp/oldlinks.txt\ncat /tmp/oldlinks.txt\n\n# -lname 은 링크에 적힌 글자(상대 경로면 ../old-releases/app-2 그대로)에 맞춘다. 대상이 사라진 링크도 글자는 남아 있어 잡힌다. -L 이나 -xtype 은 따라가서 보므로 그런 링크를 놓친다",
     LINKS, [chk('경로를 저장했다', '[ -s /tmp/oldlinks.txt ]'),
             chk('old-releases 안을 가리키는 링크만 정확히 골랐다',
                 'sed \'s#^\\./##; s#^/srv/lab/www/##; s#^www/##\' /tmp/oldlinks.txt | grep -v \'^$\' | LC_ALL=C sort -u | tr \'\\n\' \' \' > /tmp/.x1; '
                 'printf \'%s\\n\' a b g sub/e | LC_ALL=C sort | tr \'\\n\' \' \' > /tmp/.x2; cmp -s /tmp/.x1 /tmp/.x2')])
# 5
b.nt('첫 번째 일치에서 탐색 끝내기',
     '`/srv/lab/keys` 아래에는 `*.pem` 인증서가 여러 개 흩어져 있습니다. 점검 도구 `/srv/lab/bin/note 파일경로` 는 받은 경로를 기록합니다. `/tmp/first_pem.sh` 를 만드세요: `*.pem` 파일 **딱 하나만** `note` 에 넘기고, 더 찾지 않고 끝나야 합니다. (어느 것이 첫 번째인지는 상관없음)\n\n채점은 `keys` 폴더 내용을 바꿔 가며 스크립트를 두 번 다시 실행해, `note` 에 경로가 정확히 하나만 넘어가는지 봅니다.',
     '`find` 에는 첫 번째 일치에서 곧바로 전체를 끝내는 동작이 있습니다. `-exec` 로 일을 시킨 뒤에 붙이면 됩니다.',
     "cat > /tmp/first_pem.sh <<'EOF'\nfind /srv/lab/keys -name '*.pem' -exec /srv/lab/bin/note {} \\; -quit\nEOF\nbash /tmp/first_pem.sh\ncat /srv/lab/seen.log\n\n# -quit 은 그 시점에 find 를 끝낸다. 파이프로 find ... | head -1 | xargs note 를 써도 한 번만 불리지만, 큰 트리에서는 -quit 이 이후 탐색 자체를 건너뛴다",
     KEYS, [chk('스크립트가 있다', '[ -s /tmp/first_pem.sh ]'),
            chk('원래 폴더에서 note 가 정확히 한 번 불린다',
                'cd /; ' + KEYS_TREE + '; : > /srv/lab/seen.log; bash /tmp/first_pem.sh >/dev/null 2>&1 </dev/null; '
                '[ "$(wc -l < /srv/lab/seen.log)" -eq 1 ] && grep -q "\\.pem$" /srv/lab/seen.log'),
            chk('폴더가 바뀌어도 한 번만 불린다',
                'cd /; rm -rf /srv/lab/keys; mkdir -p /srv/lab/keys/z; touch /srv/lab/keys/z/p1.pem /srv/lab/keys/z/p2.pem /srv/lab/keys/z/p3.pem; : > /srv/lab/seen.log; '
                'bash /tmp/first_pem.sh >/dev/null 2>&1 </dev/null; [ "$(wc -l < /srv/lab/seen.log)" -eq 1 ] && grep -q "z/p[123]\\.pem$" /srv/lab/seen.log')])
# 6
b.nt('글자 수와 바이트 수 따로 세기',
     '`/srv/lab/memo.txt` 는 한글이 많은 한 줄짜리 메모입니다. DB 컬럼 제한은 **글자 수**, 전송 용량 제한은 **바이트 수**로 계산합니다. 세 값을 **숫자만** 저장하세요. (줄바꿈 문자도 한 글자로 세어집니다)\n\n- `/tmp/bytes.txt`: 바이트 수\n- `/tmp/chars.txt`: UTF-8 글자 수\n- `/tmp/chars_c.txt`: 문자 해석 규칙을 `C`(영어 기본, 바이트 단위)로 두고 `wc -m` 으로 센 값',
     '`wc` 에는 바이트를 세는 옵션과 글자를 세는 옵션이 따로 있습니다. 글자 수는 명령 앞에 `LC_ALL=값` 으로 문자 해석 규칙을 정해 주면 그 규칙대로 셉니다. UTF-8 규칙 이름은 `locale -a` 에서 찾을 수 있습니다.',
     "wc -c < /srv/lab/memo.txt > /tmp/bytes.txt\nLC_ALL=C.UTF-8 wc -m < /srv/lab/memo.txt > /tmp/chars.txt\nLC_ALL=C wc -m < /srv/lab/memo.txt > /tmp/chars_c.txt\ncat /tmp/bytes.txt /tmp/chars.txt /tmp/chars_c.txt\n\n# 한글 1글자는 UTF-8 에서 3바이트라 37×2글자 = 222바이트 + ab + 줄바꿈 = 225바이트, 글자는 77. LC_ALL=C 는 한 바이트를 한 글자로 보므로 wc -m 도 225 가 나온다",
     MEMO, [chk('바이트 수가 맞다', '[ "$(tr -d " \\n" < /tmp/bytes.txt 2>/dev/null)" = "225" ]'),
            chk('UTF-8 글자 수가 맞다', '[ "$(tr -d " \\n" < /tmp/chars.txt 2>/dev/null)" = "77" ]'),
            chk('C 규칙으로 센 값이 맞다', '[ "$(tr -d " \\n" < /tmp/chars_c.txt 2>/dev/null)" = "225" ]')])
# 7
b.nt('바이트를 K·M·G 로 바꾸는 필터',
     '재고 목록 `/srv/lab/vols.txt` 는 첫 줄이 제목(`BYTES NAME`)이고 아래는 `바이트 이름` 입니다. 첫 칸의 바이트 수를 `3.0M`, `20K` 처럼 **2진 단위(KiB 기준)** 로 바꾸고 나머지 칸과 제목 줄, 줄 순서는 그대로 두는 필터 스크립트 `/tmp/human.sh` 를 만드세요. 표준입력을 읽어 표준출력으로 내보냅니다.\n\n채점은 다른 데이터를 넣어서도 돌려 봅니다. (계산기로 구해서 직접 적은 결과 파일은 통과하지 않습니다)',
     '단위를 사람이 읽기 좋게 바꾸는 전용 명령이 있습니다. 변환할 칸 번호, 제목 줄 처리, 1000 이 아닌 1024 단위 옵션을 `man` 으로 찾아 보세요.',
     "cat > /tmp/human.sh <<'EOF'\nnumfmt --header --to=iec --field=1\nEOF\nbash /tmp/human.sh < /srv/lab/vols.txt\n\n# --header 는 첫 줄을 변환 없이 그대로 내보내고, --to=iec 는 1024 단위(K,M,G), --field=1 은 첫 칸만 바꾼다. 1500 은 1.5K 로 올림되어 나온다(--round 로 바꿀 수 있다)",
     VOLS, [chk('스크립트가 있다', '[ -s /tmp/human.sh ]'),
            chk('목록을 알맞게 바꾼다',
                'bash /tmp/human.sh < /srv/lab/vols.txt 2>/dev/null | tr -s " " > /tmp/.x1; '
                'printf \'%s\\n\' "BYTES NAME" "3.0M db.img" "1.5M logs.tar" "20K cache.bin" "512 tiny.cfg" "1.0G backup.snap" > /tmp/.x2; cmp -s /tmp/.x1 /tmp/.x2'),
            chk('다른 입력도 알맞게 바꾼다',
                'printf \'H N\\n1500 d\\n999 c\\n7340032 b\\n2048 a\\n\' | bash /tmp/human.sh 2>/dev/null | tr -s " " > /tmp/.x3; '
                'printf \'%s\\n\' "H N" "1.5K d" "999 c" "7.0M b" "2.0K a" > /tmp/.x4; cmp -s /tmp/.x3 /tmp/.x4')])
# 8
b.nt('눈에 안 보이는 BOM 과 CRLF 지우기',
     '`/srv/lab/export.csv` 를 불러오는 도구가 "첫 컬럼 이름이 `id` 가 아니다" 라고 하는데, 화면에서는 `id` 로 보입니다. 윈도우 엑셀에서 내보낸 파일이라 **눈에 보이지 않는 바이트**가 섞여 있는 것 같습니다.\n\n원본은 그대로 두고, 그 숨은 바이트(파일 맨 앞의 표식과 줄 끝의 윈도우식 줄바꿈)를 모두 없앤 사본 `/srv/lab/clean.csv` 를 만드세요. 내용은 그대로여야 합니다.',
     '`cat` 은 안 보이는 바이트를 숨깁니다. 파일의 앞부분을 16진수로 찍어 보는 명령(`xxd`, `od -c` 등)으로 맨 앞 몇 바이트와 줄 끝을 확인한 뒤 `sed`·`tr` 로 지울 수 있습니다.',
     "xxd /srv/lab/export.csv | head -3\nsed '1s/^\\xEF\\xBB\\xBF//; s/\\r$//' /srv/lab/export.csv > /srv/lab/clean.csv\nxxd /srv/lab/clean.csv | head -3\n\n# 맨 앞 ef bb bf 는 UTF-8 BOM(바이트 순서 표식), 줄 끝 0d 0a 의 0d 는 CR. 눈에는 안 보이지만 첫 컬럼 이름이 \"\\uFEFFid\" 가 되어 비교가 어긋난다",
     BOM, [chk('원본은 그대로 남아 있다', '[ "$(head -c 3 /srv/lab/export.csv | od -An -tx1 | tr -d " ")" = "efbbbf" ]'),
           chk('숨은 바이트가 없고 내용이 같다',
               'printf \'id,name,city\\n1,Kim,Seoul\\n2,Lee,Busan\\n\' > /tmp/.x2; cmp -s /srv/lab/clean.csv /tmp/.x2'),
           chk('원본에서 숨은 바이트만 뺀 사본이다', 'tail -c +4 /srv/lab/export.csv 2>/dev/null | tr -d "\\r" > /tmp/.x5; cmp -s /srv/lab/clean.csv /tmp/.x5')])
# 9
b.choice('-regex 가 아무것도 못 찾는 이유', '`find . -regex \'report-[0-9]*\\.csv\'` 를 실행했는데 `./report-1.csv` 가 있어도 아무것도 나오지 않습니다. 가장 알맞은 설명은?', 'find 가 한 줄로 출력하는 결과와 패턴을 나란히 놓고 견주어 보세요.',
         ['`-regex` 는 이름이 아니라 `./` 까지 붙은 경로 전체와 맞춰 보기 때문이다', '`-regex` 에서는 `[0-9]` 같은 문자 모음은 쓸 수 없고 `-name` 에서만 쓸 수 있기 때문이다', '`-regex` 는 `-type f` 를 같이 줘야만 동작하기 때문이다', '`-regex` 는 대소문자를 구분하므로 `-iregex` 로 바꿔야 하기 때문이다'], 0,
         '`-regex` 는 파일 이름 부분만이 아니라 find 가 출력하는 경로 전체(`./report-1.csv`)가 패턴과 처음부터 끝까지 일치해야 합니다. 그래서 `.*/report-[0-9]*\\.csv` 처럼 앞쪽을 열어 줘야 합니다. 이 파일은 소문자라 대소문자 문제도 아니고, `[0-9]` 도 쓸 수 있으며 `-type` 도 필요 없습니다.')
# 10
b.fill('링크가 둘 이상인 파일만', '`/data` 아래에서 **하드 링크가 더 있는**(링크 수가 2 이상인) 일반 파일만 찾으려 합니다. 빈칸을 채우세요.', '`ls -l` 의 둘째 칸과 같은 값을 보는 조건입니다.',
       'find /data -type f -{0} +1', ['links', 'inum', 'samefile', 'perm', 'newer'], [0],
       '`-links N` 은 파일의 링크 수(하드 링크 개수)를 비교합니다. `+1` 은 1 보다 크다는 뜻이라 같은 inode 에 이름이 둘 이상 걸린 파일이 나옵니다. `-inum` 은 inode 번호, `-samefile` 은 특정 파일과 같은 inode, `-perm` 은 권한, `-newer` 는 시각 비교입니다.')
# 11
b.order('숨은 바이트 문제를 다루는 순서', '엑셀에서 내보낸 CSV 의 첫 컬럼 이름이 맞지 않아 불러오지 못합니다. **원본은 건드리지 않고** 사본으로 고칩니다. 증상을 재현하고, 원인을 확인한 뒤, 사본을 만들고, 그 사본으로 다시 확인하는 순서로 놓으세요.', '원인을 확인하기 전에 파일을 고치면 안 되는 이유를 생각해 보세요.',
        ['BOM·CRLF 를 지운 사본을 새 파일로 만든다', '원본을 도구에 넣어 오류를 재현한다', '사본을 도구에 다시 넣어 불러와지는지 확인한다', 'xxd 로 맨 앞 몇 바이트와 줄 끝을 찍어 숨은 바이트를 확인한다'], [1, 3, 0, 2],
        '먼저 오류로 증상을 확인하고, 16진수로 찍어 숨은 바이트가 원인임을 확인한 뒤, 원본은 두고 지운 사본을 만들어, 그 사본으로 다시 시도합니다. 원인을 모른 채 고치면 엉뚱한 곳을 고치고, 원본을 덮으면 되돌릴 수 없습니다.')

if __name__ == '__main__':
    preview(b)
