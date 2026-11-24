import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 658: 단원 56(find·읽기·출력 서식 모음)의 두 번째 짝 실습. 643 이 못 다룬 "함정 쪽"을 직접 밟아 본다.
# 비교한 세트(리눅스 터미널 전체): 643(find -newer/-empty/-prune, tail -n +2, truncate 로그, dd 정확한 크기, split+체크섬, printf 표, seq -w, shuf -n),
#   347(-name/-type/-maxdepth, -size, -mtime, -exec mv/cp -t +, -print0|xargs rm, xargs -n1), 44(-size/-mtime/-exec/xargs wc), 21, 49(wc -l, head/tail), 15(마지막 5줄),
#   517(Permission denied 4종: 소유자/모드/그룹/윗길), 543(default ACL), 649(xargs 병렬), 650(7일 넘은 로그 묶기, 최근 바뀐 설정), 652(setuid 점검) 와 형제 세트 644~657 제목.
# 새 점: ① -size 단위 올림(-size -1M 은 빈 파일뿐, -1024k 도 틀림 → c 단위) ② -mtime +N 경계(+2 는 3일 이상) 대신 -mmin ③ -perm -002(포함) vs 002(정확히) 로 world-writable 감사 + 해당 비트만 끄기
#   ④ -exec {} + 로 호출 횟수 1회 만들기(래퍼가 호출 횟수를 기록) ⑤ head -n -N (끝 N줄 빼기) ⑥ tail -c N / head -c -N (바이너리 꼬리표 분리) ⑦ du 겉보기 vs 실제(sparse)
#   ⑧ wc -L 로 너비를 구해 printf '%*s' 오른쪽 정렬 스크립트(다른 입력으로도 검사) ⑨ seq -f 로 번호표 + shuf --random-source 로 재현 가능한 추첨.
# 학습자는 root (etude-linux, Ubuntu 22.04). 검증기는 sh(dash)로 풀이·셋업·체크를 돌리므로 bash 문법이 필요하면 스크립트 파일로 쓴다. 체크는 읽기만 하고 /tmp 임시 파일은 매번 덮어쓴다.

CLEAN = "rm -rf /srv/lab /tmp/*.txt /tmp/*.bin /tmp/.e* /tmp/.al*; mkdir -p /srv/lab"

MEDIA = CLEAN + r"""
mkdir -p /srv/lab/media && cd /srv/lab/media
: > zero.log; echo tiny > tiny.log
truncate -s 307200 mid.log; truncate -s 1048000 near.log; truncate -s 1048576 exact.log
truncate -s 1048577 big.log; truncate -s 5242880 huge.log"""

SPOOL = CLEAN + r"""
mkdir -p /srv/lab/spool /srv/lab/archive && cd /srv/lab/spool
for p in 'now:0 hours' 'a:25 hours' 'b:47 hours' 'c:49 hours' 'd:73 hours' 'e:240 hours'; do
  f=${p%%:*}.log; echo x > $f; touch -d "${p#*:} ago" $f
done"""

PERM = CLEAN + r"""
mkdir -p /srv/lab/share/sub /srv/lab/share/drop && cd /srv/lab/share
for p in report.txt:666 deploy.sh:777 notes.txt:646 data.csv:644 secret.key:600 run.sh:755 sub/tmp.cfg:662; do
  echo x > ${p%%:*}; chmod ${p#*:} ${p%%:*}
done
chmod 1777 drop"""

EXECP = CLEAN + r"""
mkdir -p /srv/lab/bin /srv/lab/data/sub && cd /srv/lab/data
for f in a.dat b.dat c.dat 'd e.dat' sub/f.dat sub/g.dat x.txt sub/y.txt; do echo 1 > "$f"; done
cat > /srv/lab/bin/count <<'EOF'
#!/bin/sh
echo $# >> /srv/lab/calls.log
for a in "$@"; do echo "$a" >> /srv/lab/args.log; done
EOF
chmod +x /srv/lab/bin/count"""

INVOICE = CLEAN + r"""
{ echo 'id,item,qty'; seq 1 12 | sed 's/.*/&,item&,3/'; printf '%s\n' '--' 'rows=12' 'exported by batch'; } > /srv/lab/invoice.csv"""

BLOB = CLEAN + r"""
head -c 2016 /dev/urandom > /srv/lab/blob.bin; md5sum < /srv/lab/blob.bin > /srv/lab/.blob.md5"""

SPARSE = CLEAN + r"""
mkdir -p /srv/lab/vm && cd /srv/lab/vm && truncate -s 2G disk.img
dd if=/dev/urandom of=disk.img bs=1M count=1 conv=notrunc 2>/dev/null"""

NAMES = CLEAN + r"""
printf '%s\n' kim park-jihun lee 'choi sooyoung' o jung > /srv/lab/names.txt"""

SEED = CLEAN + r"""
seq 1 3000 > /srv/lab/seed.txt; md5sum < /srv/lab/seed.txt > /srv/lab/.seed.md5"""

b = SetBuilder(658, 'find·읽기·출력 서식 함정 손연습: 크기 단위 올림, 며칠 경계, 쓰기 가능 파일 점검, 한 번에 모아 실행, 끝줄·끝바이트 떼기, 겉보기와 실제 용량, 너비 맞춤, 재현되는 추첨',
               '앞 단원에서 퀴즈로 본 find·head·tail·wc·du·printf·seq·shuf 를 "틀리기 쉬운 곳"에서 직접 해 봅니다. -size 단위 올림 때문에 빠지는 파일 찾기, -mtime 이 하루 모자라게 잡는 경계, 아무나 쓸 수 있는 파일을 찾아 그 권한만 끄기, -exec 를 한 번만 호출되게 모으기, 파일 끝 줄과 끝 바이트를 떼어 내기, 구멍 난(sparse) 파일의 겉보기·실제 크기, wc -L 과 printf 로 너비 맞추기, 같은 시드로 같은 결과가 나오는 추첨을 만듭니다.',
               'linux', '리눅스', 56, 81, '🧮',
               [{"title": "find(1)", "url": "https://man7.org/linux/man-pages/man1/find.1.html"},
                {"title": "head(1)", "url": "https://man7.org/linux/man-pages/man1/head.1.html"},
                {"title": "tail(1)", "url": "https://man7.org/linux/man-pages/man1/tail.1.html"},
                {"title": "du(1)", "url": "https://man7.org/linux/man-pages/man1/du.1.html"},
                {"title": "wc(1)", "url": "https://man7.org/linux/man-pages/man1/wc.1.html"},
                {"title": "shuf(1)", "url": "https://man7.org/linux/man-pages/man1/shuf.1.html"}], 1)

# 1
b.nt('1MiB 미만 파일을 놓치지 않고 찾기',
     '`/srv/lab/media` 에 크기가 제각각인 로그 파일이 있습니다. **1바이트 이상이면서 1MiB(1048576바이트) 미만**인 파일만 찾아 목록을 `/tmp/small.txt` 에 저장하세요. (경로는 `find` 가 주는 그대로면 됩니다. 빈 파일과 정확히 1MiB 이상인 파일은 빠져야 합니다.)',
     '`find -size` 는 단위 크기로 올림해서 비교합니다. 경계 근처 파일이 어떻게 계산되는지 따져 보세요.',
     "find /srv/lab/media -type f -size +0c -size -1048576c > /tmp/small.txt\ncat /tmp/small.txt\n\n# -size -1M 은 '올림하면 1M 미만' 이라 0블록 = 빈 파일뿐이다. -size -1024k 도 1047553 바이트부터는 1024k 로 올림돼 빠진다.\n# 정확히 비교하려면 단위를 c(바이트)로. 빈 파일 제외는 +0c 또는 ! -empty",
     MEDIA, [chk('목록을 저장했다', '[ -s /tmp/small.txt ]'),
             chk('조건에 맞는 파일만 정확히 들어 있다', r'''[ "$(sed 's|.*/||' /tmp/small.txt | sort | tr '\n' ' ')" = "mid.log near.log tiny.log " ]''')])
# 2
b.nt('이틀 넘은 파일만 보관 폴더로 옮기기',
     '`/srv/lab/spool` 의 로그 중 **마지막 수정이 48시간보다 더 오래된 것**을 모두 `/srv/lab/archive` 로 **옮기세요**. 파일 이름에 붙은 알파벳은 오래된 순서가 아니라 그냥 이름입니다. 어제·그제 막 바뀐 파일은 그대로 남아야 합니다. (파일 시각은 `ls -l --time-style=full-iso` 로 볼 수 있습니다.)',
     '`-mtime +N` 은 날짜 단위로 내림해서 비교하기 때문에 경계에서 하루 어긋나기 쉽습니다. 분 단위로 비교하는 조건이나 N 을 다시 따져 볼 수 있습니다.',
     "find /srv/lab/spool -type f -mmin +2880 -exec mv -t /srv/lab/archive {} +\nls /srv/lab/spool /srv/lab/archive\n\n# -mtime +2 는 '3일(72시간) 이상' 이라 49시간 된 파일을 놓친다(내림 후 2 초과). 48시간 넘음은 -mmin +2880 또는 -mtime +1.\n# mv -t 는 대상 폴더를 앞에 두는 형태라 -exec ... {} + 와 짝이 맞는다",
     SPOOL, [chk('보관 폴더에 오래된 파일만 모였다', r'''[ "$(ls /srv/lab/archive | tr '\n' ' ')" = "c.log d.log e.log " ]'''),
             chk('최근 파일은 그대로 남았다', r'''[ "$(ls /srv/lab/spool | tr '\n' ' ')" = "a.log b.log now.log " ]''')])
# 3
b.nt('아무나 쓸 수 있는 파일 점검하고 그 권한만 끄기',
     '`/srv/lab/share` 아래에 **그 밖의 사용자(others)도 쓸 수 있는 일반 파일**이 섞여 있습니다. 그런 파일의 목록을 `/tmp/ww.txt` 에 저장하고, 해당 파일에서 **others 의 쓰기 권한만** 끄세요. 다른 권한 비트는 그대로 두고, 폴더(`drop` 처럼 일부러 열어 둔 곳)와 문제없는 파일은 건드리지 마세요.',
     '`find -perm` 은 숫자만 쓰면 "정확히 그 값", 앞에 기호를 붙이면 "그 비트들이 켜져 있는지"를 봅니다. 파일 종류도 함께 걸러야 합니다.',
     "find /srv/lab/share -type f -perm -002 > /tmp/ww.txt\ncat /tmp/ww.txt\nxargs chmod o-w < /tmp/ww.txt\nfind /srv/lab/share -printf '%m %p\\n'\n\n# -perm 666 은 정확히 666 만 → 777·646·662 를 놓친다. -perm -002 는 others 쓰기 비트가 켜진 모든 것. /002 도 같은 뜻.\n# chmod o-w 는 그 비트만 끄고 나머지는 보존한다(666→664, 777→775). chmod -R o-w 로 한꺼번에 하면 일부러 연 drop 폴더까지 바뀐다",
     PERM, [chk('목록에 쓰기 가능한 일반 파일만 빠짐없이 있다', r'''[ "$(sed 's|.*/||' /tmp/ww.txt 2>/dev/null | sort | tr '\n' ' ')" = "deploy.sh notes.txt report.txt tmp.cfg " ]'''),
            chk('그 파일들에서 others 쓰기만 꺼졌다', r'''cd /srv/lab/share && [ "$(stat -c %a report.txt deploy.sh notes.txt sub/tmp.cfg | tr '\n' ' ')" = "664 775 644 660 " ]'''),
            chk('다른 파일과 drop 폴더는 그대로다', r'''cd /srv/lab/share && [ "$(stat -c %a data.csv secret.key run.sh drop | tr '\n' ' ')" = "644 600 755 1777 " ]''')])
# 4
b.nt('명령을 한 번만 호출해 여러 파일 넘기기',
     '`/srv/lab/data` 아래(하위 폴더 포함)의 `*.dat` 파일을 모두 `/srv/lab/bin/count` 에 인자로 넘겨 실행하세요. 이 도구는 호출될 때마다 `/srv/lab/calls.log` 에 받은 인자 수를, `/srv/lab/args.log` 에 인자를 한 줄씩 적습니다. **호출은 딱 한 번**이어야 하고, 이름에 공백이 든 파일을 포함해 `.dat` 6개가 모두 들어가야 합니다. (기록이 뒤섞였으면 두 로그를 지우고 다시 하세요.)',
     '`find -exec` 의 끝을 어떻게 맺느냐에 따라 파일마다 한 번씩 호출될지, 모아서 호출될지가 갈립니다. 공백 이름을 안전하게 이어 주는 다른 도구도 있습니다.',
     "rm -f /srv/lab/calls.log /srv/lab/args.log\nfind /srv/lab/data -name '*.dat' -exec /srv/lab/bin/count {} +\ncat /srv/lab/calls.log /srv/lab/args.log\n\n# \\; 로 끝내면 파일마다 한 번씩(6번) 호출 → calls.log 가 6줄. + 로 끝내면 인자를 모아 한 번에 호출 → 한 줄 '6'.\n# find -print0 | xargs -0 도 같은 결과(인자가 아주 많으면 xargs 도 여러 번으로 나눠 부른다)",
     EXECP, [chk('도구를 한 번만 호출했다', r'''[ "$(cat /srv/lab/calls.log 2>/dev/null | tr '\n' ' ')" = "6 " ]'''),
             chk('.dat 6개가 정확히 넘어갔다', r'''[ "$(sed 's|.*/||' /srv/lab/args.log 2>/dev/null | sort | tr '\n' ',')" = "a.dat,b.dat,c.dat,d e.dat,f.dat,g.dat," ]''')])
# 5
b.nt('끝의 푸터 3줄을 뺀 본문만 저장하기',
     '`/srv/lab/invoice.csv` 는 제목 줄과 데이터 줄 뒤에 **푸터 3줄**(합계 정보)이 붙은 내보내기 파일입니다. 푸터 3줄을 **뺀** 나머지(제목 줄 포함)를 `/tmp/body.csv` 에 저장하세요. 원본은 그대로 두고, 줄 수를 직접 세어 숫자를 쓰지 말고 "끝에서 3줄 빼기"로 표현해 보세요.',
     '끝에서 몇 줄을 빼는 방법이 있습니다. 줄 수를 직접 세지 않아도 됩니다.',
     "head -n -3 /srv/lab/invoice.csv > /tmp/body.csv\ncat /tmp/body.csv\n\n# head -n 3 은 앞 3줄, head -n -3 은 '끝 3줄을 뺀 전부'. 파일 길이를 몰라도 되고 데이터가 늘어도 그대로 쓸 수 있다. (tail -n +N 은 앞쪽을 빼는 쪽)",
     INVOICE, [chk('본문이 푸터를 뺀 내용과 같다', r'''head -n 13 /srv/lab/invoice.csv > /tmp/.e5; cmp -s /tmp/.e5 /tmp/body.csv'''),
               chk('원본은 그대로다', r'''[ "$(wc -l < /srv/lab/invoice.csv)" -eq 16 ] && [ "$(tail -n 1 /srv/lab/invoice.csv)" = 'exported by batch' ]''')])
# 6
b.nt('바이너리 파일의 꼬리표 16바이트 떼어 내기',
     '`/srv/lab/blob.bin` 은 **앞쪽은 데이터, 맨 끝 16바이트는 꼬리표**로 된 바이너리 파일입니다. 꼬리표 16바이트를 `/tmp/trailer.bin` 에, 꼬리표를 **뺀** 앞부분(데이터)을 `/tmp/payload.bin` 에 저장하세요. 원본은 그대로 두세요.',
     '줄이 아니라 바이트 단위로 자르는 옵션이 있고, 한쪽은 "끝에서 N개 빼기"도 됩니다. 바이너리라서 화면에 찍어서는 확인할 수 없고 `cmp` 나 크기로 봐야 합니다.',
     "tail -c 16 /srv/lab/blob.bin > /tmp/trailer.bin\nhead -c -16 /srv/lab/blob.bin > /tmp/payload.bin\nls -l /tmp/trailer.bin /tmp/payload.bin\n\n# tail -c N 은 끝 N바이트, head -c -N 은 끝 N바이트를 뺀 전부(여기서는 2000바이트). dd 의 skip/count 로도 같은 결과를 낼 수 있다",
     BLOB, [chk('꼬리표 16바이트가 정확하다', r'''tail -c 16 /srv/lab/blob.bin > /tmp/.e6a; cmp -s /tmp/.e6a /tmp/trailer.bin'''),
            chk('앞부분(데이터)이 정확하다', r'''head -c 2000 /srv/lab/blob.bin > /tmp/.e6b; cmp -s /tmp/.e6b /tmp/payload.bin'''),
            chk('원본은 그대로다', r'''[ "$(md5sum < /srv/lab/blob.bin)" = "$(cat /srv/lab/.blob.md5)" ]''')])
# 7
b.nt('구멍 난 디스크 이미지의 겉보기 크기와 실제 용량',
     '`/srv/lab/vm/disk.img` 는 가상 디스크 이미지로, 크게 만들어 두고 일부만 채운 **구멍 난(sparse) 파일**입니다. **겉보기 크기를 바이트 수**로 `/tmp/apparent.txt` 에, **실제로 디스크를 차지하는 용량을 KB 정수**로 `/tmp/used_kb.txt` 에 저장하세요. (파일 안에는 숫자만 있으면 됩니다. 단위 글자는 쓰지 마세요.)',
     '`ls -l` 의 크기와 `du` 의 크기가 왜 다른지 생각해 보세요. `du` 에는 겉보기 크기를 보는 옵션도 있고 KB 로 맞추는 옵션도 있습니다.',
     "stat -c %s /srv/lab/vm/disk.img > /tmp/apparent.txt\ndu -k /srv/lab/vm/disk.img | cut -f1 > /tmp/used_kb.txt\ncat /tmp/apparent.txt /tmp/used_kb.txt\n\n# 겉보기(ls -l, stat %s, du -b/--apparent-size)는 2147483648 바이트지만 실제로 쓴 블록은 약 1MiB(1024KB) 뿐이다. du 의 기본값은 디스크 블록 기준.\n# 구멍(truncate 로 늘린 부분)은 블록을 쓰지 않아서 df 도 거의 안 줄고, 복사하면 구멍이 메워질 수 있어 백업 용량 계산에 조심해야 한다",
     SPARSE, [chk('겉보기 크기를 바이트로 저장했다', r'''grep -qx '[0-9][0-9]*' /tmp/apparent.txt && [ "$(cat /tmp/apparent.txt)" = "$(stat -c %s /srv/lab/vm/disk.img)" ]'''),
              chk('실제 차지하는 용량을 KB 로 저장했다', r'''grep -qx '[0-9][0-9]*' /tmp/used_kb.txt && [ "$(cat /tmp/used_kb.txt)" = "$(du -k /srv/lab/vm/disk.img | cut -f1)" ] && [ "$(cat /tmp/used_kb.txt)" -gt 0 ]''')])
# 8
b.nt('가장 긴 줄에 맞춰 오른쪽 정렬하는 스크립트',
     '`/srv/lab/align.sh` 를 만드세요. 파일 이름을 인자로 받아 그 파일의 각 줄을 **가장 긴 줄의 너비에 맞춰 오른쪽 정렬**(왼쪽을 공백으로 채움)해 화면에 출력하는 스크립트입니다. 너비를 숫자로 직접 쓰지 말고 파일에서 구해야 합니다 (다른 파일로도 검사합니다). 예: `/srv/lab/names.txt` 로 돌려 보세요. 스크립트는 `bash /srv/lab/align.sh 파일` 로 실행됩니다.',
     '가장 긴 줄의 길이를 구하는 `wc` 옵션이 있습니다. `printf` 의 너비 칸에는 숫자 대신 별표를 쓰고 인자로 너비를 넘길 수 있습니다.',
     "cat > /srv/lab/align.sh <<'EOF'\n#!/bin/bash\nw=$(wc -L < \"$1\")\nwhile IFS= read -r line; do\n  printf '%*s\\n' \"$w\" \"$line\"\ndone < \"$1\"\nEOF\nbash /srv/lab/align.sh /srv/lab/names.txt\n\n# wc -L 은 가장 긴 줄의 길이. printf '%*s' 는 첫 인자를 너비로 쓰고 다음 인자를 그 너비에 오른쪽 정렬로 찍는다(왼쪽 정렬은 %-*s). awk 의 printf 도 같은 * 를 지원한다",
     NAMES, [chk('names.txt 가 올바르게 정렬된다', r'''bash /srv/lab/align.sh /srv/lab/names.txt > /tmp/.al1 2>/dev/null; awk '{l[NR]=$0; if(length>m)m=length} END{for(i=1;i<=NR;i++){s=l[i]; while(length(s)<m)s=" " s; print s}}' /srv/lab/names.txt > /tmp/.al1e; cmp -s /tmp/.al1 /tmp/.al1e'''),
             chk('다른 파일로 돌려도 맞다', r'''printf '%s\n' ab cdefghijklmn x 'p q' > /tmp/.al2; bash /srv/lab/align.sh /tmp/.al2 > /tmp/.al2o 2>/dev/null; awk '{l[NR]=$0; if(length>m)m=length} END{for(i=1;i<=NR;i++){s=l[i]; while(length(s)<m)s=" " s; print s}}' /tmp/.al2 > /tmp/.al2e; cmp -s /tmp/.al2o /tmp/.al2e''')])
# 9
b.nt('같은 시드로 같은 결과가 나오는 추첨',
     '이벤트 응모 번호표 `TKT-0001` 부터 `TKT-0200` 까지 200개가 있습니다. 번호표는 `seq` 로 **0 으로 채운 4자리 번호**를 만들어 붙이고, `shuf` 로 **5개**를 뽑아 `/tmp/pick.txt` 에 저장하세요. 나중에 같은 추첨을 다시 돌려 검증할 수 있게, 난수 원천으로 **`/srv/lab/seed.txt`** 를 지정해야 합니다 (누가 다시 돌려도 같은 5개가 나와야 함).',
     '`seq` 의 출력 서식 옵션은 printf 와 비슷하지만 소수용 서식 글자만 받습니다. `shuf` 에는 난수를 시스템 대신 파일에서 읽는 옵션이 있습니다.',
     "seq -f 'TKT-%04g' 1 200 | shuf -n 5 --random-source=/srv/lab/seed.txt > /tmp/pick.txt\ncat /tmp/pick.txt\n\n# seq -f 는 %e %f %g 형 서식만 받으므로 %04g 로 0 채우기(%04d 는 오류). shuf --random-source=파일 은 그 파일의 바이트를 난수로 쓴다 → 같은 파일이면 매번 같은 결과.\n# 전체를 셔플한 뒤 head -5 로 자르면 shuf -n 5 와 다른 5개가 나오지만 그것도 같은 시드면 항상 같다(체크는 두 방식 모두 인정).\n# 시드 파일이 바뀌면 결과도 바뀐다. 감사·재현이 필요한 추첨에 쓰는 방식",
     SEED, [chk('5개를 번호표 형식으로 저장했다', r'''[ "$(wc -l < /tmp/pick.txt 2>/dev/null)" -eq 5 ] && [ "$(grep -cE '^TKT-[0-9]{4}$' /tmp/pick.txt)" -eq 5 ]'''),
            chk('시드 파일로 뽑은 결과와 같다', r'''seq -f 'TKT-%04g' 1 200 | shuf -n 5 --random-source=/srv/lab/seed.txt > /tmp/.e9a; seq -f 'TKT-%04g' 1 200 | shuf --random-source=/srv/lab/seed.txt > /tmp/.e9all; head -n 5 /tmp/.e9all > /tmp/.e9b; cmp -s /tmp/pick.txt /tmp/.e9a || cmp -s /tmp/pick.txt /tmp/.e9b'''),
            chk('시드 파일은 그대로다', r'''[ "$(md5sum < /srv/lab/seed.txt)" = "$(cat /srv/lab/.seed.md5)" ]''')])
# 10
b.choice('한 번에 모아 복사하려는데 오류가 난다', "`find /var/log -name '*.gz' -exec cp {} /backup +` 를 실행하면 오류가 납니다. 파일마다 한 번씩 부르지 않고 **여러 파일을 모아 한 번에** 복사하면서 오류를 없애는 방법은?", '`+` 로 끝내는 -exec 는 `{}` 의 위치에 제약이 있습니다. 대상 폴더를 인자 끝이 아닌 다른 곳에 둘 수 있는 cp 옵션을 떠올려 보세요.',
         ['cp 의 대상 폴더 옵션으로 폴더를 앞에 쓰고 {} 를 + 바로 앞에 둔다', '+ 를 \\; 로 바꾸고 {} 뒤에 /backup 을 그대로 쓴다', '-exec 를 -ok 로 바꾸면 + 와 폴더 순서가 상관없어진다', '+ 앞에 -print0 을 붙이면 폴더가 마지막으로 처리된다'], 0,
         "-exec 를 + 로 끝낼 때는 {} 가 반드시 + 바로 앞에 와야 합니다(찾은 파일들이 그 자리에 모여 들어가기 때문). 그런데 cp 는 대상 폴더가 마지막이어야 해서 충돌하므로 `cp -t /backup {} +` 처럼 대상 폴더를 -t 로 앞에 씁니다. \\; 로 바꾸면 오류는 사라지지만 파일마다 cp 를 한 번씩 호출하므로 \"모아서 한 번\"이라는 조건에 맞지 않습니다.")
# 11
b.fill('0 으로 채운 번호 만들기', "`seq` 로 `001 002 003` 을 만들려고 합니다. 빈칸에 들어갈 서식은?", '`seq -f` 는 printf 와 비슷하지만 받을 수 있는 변환 글자가 정해져 있습니다. 정수용 글자는 거부합니다.',
       "seq -f '{0}' 1 3", ['%03g', '%03d', '%3d', '03g', '%g03'], [0],
       'seq 의 -f 서식은 부동소수점용 %e %f %g 만 받습니다. 그래서 0 으로 채운 세 자리는 %03g 입니다. %03d 는 printf 에서는 되지만 seq 는 "서식에 지원하지 않는 변환"이라며 거부합니다. %3d 도 마찬가지이고, 03g 는 % 가 없어 서식이 아니고, %g03 은 숫자 뒤에 03 이 그대로 붙어 1 이 103 처럼 나옵니다. (간단히는 seq -w 도 같은 결과)')
# 12
b.order('바이너리 꼬리표를 떼어 내고 원본과 맞는지 검증하기', '꼬리표가 붙은 바이너리 파일을 분리했다가 다시 합쳐 원본과 같은지 확인하려 합니다. **꼬리표를 먼저 저장하고 그다음 앞부분을 저장**하며, 원본의 지문은 분리하기 전에 구해 두는 순서로 놓으세요.', '분리 전에 기록해 둘 것, 나누는 일, 합친 뒤 비교할 것으로 나눠 보세요.',
        ['떼어 낸 두 조각을 이어 붙여 지문을 다시 구하고 처음 것과 비교한다', '꼬리표 바이트 수만큼 끝에서 뺀 앞부분을 다른 파일로 저장한다', '분리하기 전에 원본의 md5 지문을 구해 기록해 둔다', '파일 끝에서 꼬리표 바이트만 잘라 다른 파일로 저장한다'], [2, 3, 1, 0],
        '분리 전에 원본의 지문을 먼저 기록해야 나중에 비교할 기준이 생깁니다. 그다음 tail -c 로 꼬리표를, head -c -N 으로 앞부분을 저장하고, 마지막에 앞부분 뒤에 꼬리표를 이어 붙인(cat 앞부분 꼬리표) 결과의 md5 가 처음 기록과 같은지 봅니다. 같으면 한 바이트도 잃지 않고 나눈 것입니다.')

if __name__ == '__main__':
    preview(b)
