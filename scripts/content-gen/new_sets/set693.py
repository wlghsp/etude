import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 693: 단원 56(find·읽기·출력 서식 모음)의 네 번째 짝 실습. 같은 단원의 앞선 짝 643·658·669 가 다루지 않은 도구와 상황으로만 채웠다.
# 비교한 세트(리눅스 터미널 전체): 643(-newer/-empty/-prune, tail -n +2, truncate, dd, split -l, printf 표, seq, shuf), 658(-size 올림, -mtime 경계, -perm, -exec +, head -n -N,
#   tail -c N, du 겉보기, wc -L 정렬, shuf 시드), 669(-iregex, -printf 보고서, -nouser, -lname, -quit, wc -m, numfmt, BOM/CRLF), 347·44(-name/-type/-print0|xargs), 641(-xtype l),
#   516·578 등(find -L 은 마운트·ACL 설명 중 곁가지, 폴더 링크 탐색이 목적인 세트 없음), 648(basename/${ } 치환), 660·677(IFS/mapfile), 662(date -d, epoch 를 date 로 읽기), 659(touch -r), 형제 644~692.
# 새 점:
#   ① find -L : 심볼릭 링크 폴더 안까지 따라 들어가 찾기(기본은 링크를 따라가지 않아 놓친다) — 641 은 깨진 링크 찾기, 669 는 링크 목적지 이름 찾기뿐
#   ② find -atime : 수정이 아니라 "마지막으로 읽은 시각" 기준(수정 시각은 최근이라 -mtime 으로는 못 찾는다) — 658 은 -mtime/-mmin 만
#   ③ csplit : 구분선(정규식)마다 파일을 조각으로 나누기, 빈 조각 없이 — 643 의 split 은 줄 수 단위뿐
#   ④ 고정 길이 레코드에서 N번째 레코드 꺼내기(바이트 위치 계산, 다른 파일로도 검사) — 658 은 꼬리표 끝 N바이트 떼기뿐
#   ⑤ bash printf '%(서식)T' : 외부 명령(date) 없이 epoch 를 시각으로 — 662 는 date -d @ 로 읽기(외부 명령), 여기는 PATH 를 비운 채 채점
#   ⑥ du --exclude 로 합계에서 폴더 빼기 + --threshold — 658 은 겉보기/실제 크기, grep -v 로 거르면 합계가 달라지는 점을 확인
#   ⑦ find -execdir : 찾은 파일이 있는 폴더로 들어가서 실행(상대 경로로 자기 폴더의 파일을 읽는 스크립트) — 347·44 는 -exec 만, 677 은 안전한 삭제 스크립트 생성
#   ⑧ 공백 이름을 포함해 .log 바이트 합계를 내는 스크립트(find -printf %s 나 du --files0-from, wc -c, 빈 폴더는 0) — 669 의 보고서는 정렬·상위 3개였고 합계는 없다
# 학습자는 root (etude-linux, Ubuntu 22.04). 검증기는 풀이·셋업·체크를 sh(dash)로 돌리므로 bash 문법이 필요하면 스크립트 파일로 쓴다. 체크는 파일을 읽지 않는다(atime 보존).

CLEAN = "rm -rf /srv/lab /tmp/*.txt /tmp/*.sh /tmp/.rec_t.dat; mkdir -p /srv/lab"

LINKTREE = CLEAN + ("; mkdir -p /srv/lab/real/shared/docs /srv/lab/real/shared/img /srv/lab/real/private /srv/lab/site/pages"
                    " && echo a > /srv/lab/real/shared/docs/guide.md && echo b > /srv/lab/real/shared/docs/faq.md && echo c > /srv/lab/real/shared/img/logo.png"
                    " && echo s > /srv/lab/real/private/secret.md && echo d > /srv/lab/site/pages/index.md && echo e > /srv/lab/site/pages/about.txt"
                    " && ln -s /srv/lab/real/shared /srv/lab/site/shared && ln -s /srv/lab/nowhere /srv/lab/site/broken")

CACHE = CLEAN + ("; mkdir -p /srv/lab/cache/sub && cd /srv/lab/cache && for f in c01.dat c02.dat c03.dat c04.dat sub/c05.dat c06.dat; do echo x > $f; done"
                 " && touch -a -d '45 days ago' c02.dat && touch -a -d '31 days ago' c04.dat && touch -a -d '90 days ago' sub/c05.dat"
                 " && touch -a -d '29 days ago' c01.dat && touch -m -d '100 days ago' c06.dat")

REPORT = CLEAN + ("; mkdir -p /srv/lab/parts && printf '=== web01 ===\\ncpu 12%%\\nmem 40%%\\n=== web02 ===\\ncpu 80%%\\n=== db01 ===\\ncpu 30%%\\nmem 70%%\\ndisk 91%%\\n=== batch01 ===\\ncpu 5%%\\n' > /srv/lab/report.txt")

RECORDS = CLEAN + "; printf '%s%s%s%s%s' 'ID01 KIM 007' 'ID02 LEE 042' 'ID03 PAK 999' 'ID04 CHO 100' 'ID05 JUN 555' > /srv/lab/records.dat"

SIZES = CLEAN + ("; mkdir -p /srv/lab/proj/app/cache /srv/lab/proj/data /srv/lab/proj/cache /srv/lab/proj/notes"
                 " && dd if=/dev/zero of=/srv/lab/proj/app/main.bin bs=1M count=3 2>/dev/null && dd if=/dev/zero of=/srv/lab/proj/app/cache/tmp.bin bs=1M count=2 2>/dev/null"
                 " && dd if=/dev/zero of=/srv/lab/proj/data/db.bin bs=1M count=5 2>/dev/null && dd if=/dev/zero of=/srv/lab/proj/cache/x.bin bs=1M count=4 2>/dev/null"
                 " && echo memo > /srv/lab/proj/notes/a.txt")

SVC = CLEAN + ("; mkdir -p /srv/lab/svc/old && cd /srv/lab/svc && for p in 'web up' 'api up' 'db down'; do d=${p% *}; mkdir -p $d; echo ${p#* } > $d/status;"
               " printf '#!/bin/sh\\necho \"$(basename \"$(pwd)\") $(cat status 2>/dev/null || echo unknown)\"\\n' > $d/check.sh; chmod +x $d/check.sh; done")

b = SetBuilder(693, '찾기·읽기·서식 손연습 4: 링크 폴더 따라 찾기, 안 읽은 파일, 구분선으로 나누기, 고정 길이 레코드, 내장 시각 서식, 합계에서 폴더 빼기, 폴더 안에서 실행, 로그 합계',
               'find 가 심볼릭 링크 폴더를 따라가게 하는 법, 수정이 아니라 마지막으로 읽은 시각으로 오래된 파일 고르기, csplit 으로 구분선마다 파일 나누기, 바이트 위치로 고정 길이 레코드 꺼내기, 외부 명령 없이 bash 만으로 시각 서식 만들기, du 합계에서 폴더 빼기, 찾은 파일이 있는 폴더 안에서 명령 실행하기, 공백 이름이 섞인 로그의 바이트 합계 스크립트를 터미널에서 직접 해 봅니다.',
               'linux', '리눅스', 56, 28, '🔎',
               [{"title": "find(1)", "url": "https://man7.org/linux/man-pages/man1/find.1.html"},
                {"title": "csplit(1)", "url": "https://man7.org/linux/man-pages/man1/csplit.1.html"},
                {"title": "du(1)", "url": "https://man7.org/linux/man-pages/man1/du.1.html"},
                {"title": "Bash Builtins (printf)", "url": "https://www.gnu.org/software/bash/manual/html_node/Bash-Builtins.html"}], 693)

# 1
b.nt('링크로 연결된 폴더 안까지 찾기',
     '웹 폴더 `/srv/lab/site` 아래에는 `shared` 라는 **심볼릭 링크 폴더**가 있고, 실제 문서는 다른 곳에 있습니다. `/srv/lab/site` 에서 출발해 링크 안쪽까지 포함해 확장자가 `.md` 인 **일반 파일**의 경로를 한 줄에 하나씩 `/tmp/md.txt` 에 저장하세요.\n\n(`/srv/lab/site` 에서 출발한 경로 그대로 적습니다. 링크 밖 다른 폴더의 문서는 대상이 아닙니다.)',
     '`find` 는 기본으로 심볼릭 링크 폴더 안으로 들어가지 않습니다. `man find` 에서 링크를 따라가는 옵션을 찾아보세요.',
     "find -L /srv/lab/site -type f -name '*.md' > /tmp/md.txt\ncat /tmp/md.txt\n\n# 기본값(-P)은 링크를 따라가지 않아 site/shared 안이 비어 보인다. -L 이면 링크 대상 폴더로 들어가고, 깨진 링크는 -type f 에 걸리지 않는다",
     LINKTREE, [chk('목록을 저장했다', '[ -s /tmp/md.txt ]'),
                chk('링크 안쪽 문서까지 빠짐없이 들어 있다', 'exp=$(find -L /srv/lab/site -type f -name "*.md" | sort -u); got=$(sed "/^$/d" /tmp/md.txt | sort -u); [ -n "$exp" ] && [ "$exp" = "$got" ]')])
# 2
b.nt('한 달 넘게 읽지 않은 파일 찾기',
     '`/srv/lab/cache` 에는 캐시 파일이 있습니다. 파일을 **마지막으로 읽은 지 30일을 넘긴** 것만 골라 이름을 `/tmp/stale.txt` 에 한 줄에 하나씩 저장하세요. (파일은 지우지 마세요. 경로가 붙어도 되고 이름만 적어도 됩니다)\n\n주의: 이 파일들은 모두 최근에 **수정**된 것으로 되어 있습니다. 파일 내용을 읽는 명령(`cat`, `head`, `grep`, `cp` 등)은 읽은 시각을 바꿉니다. 시각은 `stat` 이나 `ls -lu` 로만 확인하세요. (실수로 읽었다면 과제를 다시 열면 상태가 처음으로 돌아갑니다)',
     '`find` 의 시간 조건은 수정 시각 말고도 접근 시각, 상태 변경 시각 기준이 따로 있습니다. 각 시각은 `stat` 으로 볼 수 있습니다.',
     "find /srv/lab/cache -type f -atime +30 > /tmp/stale.txt\ncat /tmp/stale.txt\n\n# -mtime 은 수정 시각이라 이 파일들은 걸리지 않는다. -atime 은 마지막으로 읽은 시각. 읽으면 atime 이 바뀌므로 확인하려고 cat 하지 않는다(stat -c %x 나 ls -lu 로 본다)",
     CACHE, [chk('목록을 저장했다', '[ -s /tmp/stale.txt ]'),
             chk('안 읽은 파일만 정확히 골랐다', '[ "$(sed "s#.*/##" /tmp/stale.txt | sed "/^$/d" | sort -u | tr "\n" " ")" = "c02.dat c04.dat c05.dat " ]'),
             chk('파일을 지우지 않았다', '[ -f /srv/lab/cache/c01.dat ] && [ -f /srv/lab/cache/c02.dat ] && [ -f /srv/lab/cache/c03.dat ] && [ -f /srv/lab/cache/c04.dat ] && [ -f /srv/lab/cache/sub/c05.dat ] && [ -f /srv/lab/cache/c06.dat ]')])
# 3
b.nt('구분선마다 파일 나누기',
     '`/srv/lab/report.txt` 는 서버 네 대의 점검 결과를 이어 붙인 파일이고, 서버마다 `=== 이름 ===` 줄로 시작합니다. 서버별로 **네 개의 파일**로 나눠 `/srv/lab/parts/` 안에 이름이 `host-` 로 시작하는 파일로 저장하세요. 구분선 줄은 각 조각의 **맨 위**에 있어야 하고, **빈 파일이 생기면 안 됩니다.** (`/srv/lab/parts/` 폴더는 이미 있습니다)\n\n채점은 조각들을 이름순으로 이어 붙이면 원본이 되는지도 봅니다.',
     '줄 수가 아니라 "이런 모양의 줄이 나올 때마다" 나누는 명령이 있습니다. 같은 패턴이 여러 번 나올 때 어떻게 반복시키는지, 맨 앞에서 생기는 빈 조각은 어떻게 없애는지 `man` 에서 찾아보세요.',
     "csplit -z -f /srv/lab/parts/host- -b '%02d.txt' /srv/lab/report.txt '/^=== /' '{*}'\nls /srv/lab/parts\nhead -n 2 /srv/lab/parts/host-*.txt\n\n# 패턴 '{*}' 로 끝까지 반복, -z 는 크기 0 인 조각을 지운다. 파일이 구분선으로 시작하면 첫 조각(00)이 비어 있어서 -z 가 필요하다. awk 로 나눠도 같은 결과면 된다",
     REPORT, [chk('조각이 네 개이고 비어 있지 않다', 'n=0; for f in /srv/lab/parts/host-*; do [ -s "$f" ] || exit 1; n=$((n+1)); done; [ "$n" -eq 4 ]'),
              chk('조각마다 구분선이 맨 위에 한 줄만 있다', 'for f in /srv/lab/parts/host-*; do [ "$(head -n 1 "$f" | cut -c1-4)" = "=== " ] || exit 1; [ "$(grep -c "^=== " "$f")" -eq 1 ] || exit 1; done'),
              chk('이름순으로 이으면 원본과 같다', 'cat $(ls /srv/lab/parts/host-* | sort) | cmp -s - /srv/lab/report.txt')])
# 4
b.nt('고정 길이 레코드에서 N번째 꺼내기',
     '`/srv/lab/records.dat` 는 레코드가 **12바이트씩 줄바꿈 없이** 이어 붙은 파일입니다(예: `ID01 KIM 007`). `/tmp/rec.sh` 를 만드세요. `bash /tmp/rec.sh 파일 번호` 로 실행하면 그 파일의 **번호번째(1부터) 레코드**만 출력해야 합니다.\n\n채점은 이 파일과 **다른 파일**로도 여러 번호를 실행해 봅니다.',
     '바이트 위치는 (번호 - 1) 에 레코드 길이를 곱해서 구합니다. 파일 중간부터 읽거나 앞을 건너뛰고 읽는 방법이 몇 가지 있습니다(`man dd`, `man tail`).',
     "cat > /tmp/rec.sh <<'EOF'\ndd if=\"$1\" bs=12 skip=$(($2 - 1)) count=1 2>/dev/null\nEOF\nbash /tmp/rec.sh /srv/lab/records.dat 3\n\n# 대안: tail -c +$((($2-1)*12+1)) \"$1\" | head -c 12  (tail -c +N 은 N번째 바이트부터). 줄바꿈이 없어 sed -n 3p 는 통하지 않는다",
     RECORDS, [chk('스크립트가 있다', '[ -s /tmp/rec.sh ]'),
               chk('주어진 파일에서 번호번째 레코드가 나온다', '[ "$(bash /tmp/rec.sh /srv/lab/records.dat 5 2>/dev/null)" = "ID05 JUN 555" ] && [ "$(bash /tmp/rec.sh /srv/lab/records.dat 2 2>/dev/null)" = "ID02 LEE 042" ]'),
               chk('다른 파일에서도 맞다', "printf '%s%s%s%s' 'AB-001 xx 00' 'CD-002 yy 11' 'EF-003 zz 22' 'GH-004 ww 33' > /tmp/.rec_t.dat; [ \"$(bash /tmp/rec.sh /tmp/.rec_t.dat 3 2>/dev/null)\" = 'EF-003 zz 22' ] && [ \"$(bash /tmp/rec.sh /tmp/.rec_t.dat 1 2>/dev/null)\" = 'AB-001 xx 00' ] && [ \"$(bash /tmp/rec.sh /tmp/.rec_t.dat 4 2>/dev/null)\" = 'GH-004 ww 33' ]; r=$?; rm -f /tmp/.rec_t.dat; exit $r")])
# 5
b.nt('외부 명령 없이 시각 서식 만들기',
     '`/tmp/stamp.sh` 를 만드세요. `bash /tmp/stamp.sh 초` 처럼 **epoch 초**를 하나 받으면 `2023-11-14 22:13:20` 모양(UTC)으로 출력해야 합니다. (예: `0` 이면 `1970-01-01 00:00:00`) 윤년 같은 날짜도 맞아야 합니다.\n\n조건: 이 스크립트는 `date`·`awk`·`perl` 같은 **외부 명령을 쓰지 않고**, bash 가 자체로 가진 기능만 써야 합니다. 채점은 외부 명령을 찾을 수 없는 환경에서 실행합니다.',
     'bash 의 내장 `printf` 에는 시각을 서식대로 찍는 변환이 있습니다. `help printf` 를 읽어 보세요. 서식에 쓰는 글자는 `date` 와 같습니다.',
     "cat > /tmp/stamp.sh <<'EOF'\nTZ=UTC\nprintf '%(%Y-%m-%d %H:%M:%S)T\\n' \"$1\"\nEOF\nbash /tmp/stamp.sh 1700000000\n\n# printf '%(서식)T' 인자 : 인자가 epoch 초. -1 이면 지금, -2 면 쉘이 시작된 시각. 쉘 안에서 끝나므로 date 를 매번 새로 띄우지 않아 반복문에서 빠르다",
     CLEAN, [chk('스크립트가 있다', '[ -s /tmp/stamp.sh ]'),
             chk('외부 명령을 부르는 글자가 없다', '! grep -v "^[[:space:]]*#" /tmp/stamp.sh | grep -Eq "(^|[^[:alnum:]_])(date|awk|perl)([^[:alnum:]_]|$)"'),
             chk('외부 명령이 하나도 없는 환경에서 맞게 출력한다', 'mkdir -p /srv/lab/nobin; for pair in "0|1970-01-01 00:00:00" "1700000000|2023-11-14 22:13:20" "86399|1970-01-01 23:59:59" "951782400|2000-02-29 00:00:00" "1234567890|2009-02-13 23:31:30"; do a=${pair%%|*}; w=${pair#*|}; g=$(env -i PATH=/srv/lab/nobin TZ=UTC /usr/bin/bash /tmp/stamp.sh "$a" 2>/dev/null); [ "$g" = "$w" ] || exit 1; done')])
# 6
b.nt('합계에서 폴더를 빼고 용량 보기',
     '`/srv/lab/proj` 바로 아래 폴더별 용량을 보고하려 합니다. 다음을 모두 지켜 `/tmp/du.txt` 에 저장하세요.\n\n- **1MiB 이상**인 폴더만 (작은 폴더는 나오지 않게)\n- 이름에 `cache` 가 든 폴더는 **합계 계산에서도 제외** (`app` 안의 `cache` 폴더 용량도 `app` 합계에 넣지 않습니다)\n- 용량은 `2.5M` 처럼 K·M 이 붙은, 1024 단위로 계산한 사람이 읽는 단위(`-h`)',
     '`du` 에는 지정한 이름 패턴을 빼고 합산하는 옵션과, 일정 크기 미만 항목을 출력에서 감추는 옵션이 있습니다(`du --help`). 결과 줄을 나중에 걸러 내는 것과 계산에서 빼는 것은 합계가 다릅니다.',
     "du -h -d1 --threshold=1M --exclude='*cache*' /srv/lab/proj > /tmp/du.txt\ncat /tmp/du.txt\n\n# --exclude 는 계산에서 빼므로 app 이 3.x M 으로 나온다. du 결과를 grep -v cache 로 거르면 app 은 5M 대로 남는다. 맨 끝의 /srv/lab/proj 합계 줄은 있어도 된다",
     SIZES, [chk('저장했다', '[ -s /tmp/du.txt ]'),
             chk('1MiB 이상 폴더만 들어 있다', r'grep -Eq "proj/data$" /tmp/du.txt && grep -Eq "proj/app$" /tmp/du.txt && ! grep -q "proj/cache" /tmp/du.txt && ! grep -q "proj/notes" /tmp/du.txt'),
             chk('app 합계에서 cache 가 빠져 있다', r'a=$(du -sh --exclude="*cache*" /srv/lab/proj/app | cut -f1); d=$(du -sh --exclude="*cache*" /srv/lab/proj/data | cut -f1); grep -E "proj/app$" /tmp/du.txt | grep -q "^$a[[:space:]]" && grep -E "proj/data$" /tmp/du.txt | grep -q "^$d[[:space:]]"')])
# 7
b.nt('찾은 파일이 있는 폴더 안에서 실행하기',
     '`/srv/lab/svc` 아래 서비스 폴더(`web`, `api`, `db`)마다 `check.sh` 가 있습니다. 이 스크립트는 **자기 폴더 안의** `status` 파일을 읽어 `폴더이름 상태` 한 줄을 출력합니다. 모든 `check.sh` 를 찾아 **각자의 폴더 안에서** 실행하고, 출력 전부를 `/tmp/status.txt` 에 저장하세요.',
     '`find -exec` 는 `find` 를 실행한 폴더에서 명령이 돕니다. 찾은 파일이 있는 폴더로 옮겨서 실행해 주는 짝 옵션이 있습니다.',
     "find /srv/lab/svc -name check.sh -execdir ./check.sh \\; > /tmp/status.txt\ncat /tmp/status.txt\n\n# -execdir 는 각 일치 파일이 있는 폴더에서 명령을 돌리고 {} 는 ./check.sh 처럼 상대 경로가 된다. -exec 로 하면 status 를 못 찾아 unknown 이 나온다",
     SVC, [chk('저장했다', '[ -s /tmp/status.txt ]'),
           chk('서비스마다 자기 폴더의 상태가 찍혔다', '[ "$(sort -u /tmp/status.txt | tr "\n" ";")" = "api up;db down;web up;" ]')])
# 8
b.nt('로그 바이트 합계 스크립트',
     '`/tmp/total.sh` 를 만드세요. `bash /tmp/total.sh 폴더` 로 실행하면 그 폴더 **아래(하위 폴더 포함)** 에서 이름이 `.log` 로 끝나는 **일반 파일**의 크기를 바이트로 모두 더해 **숫자 하나만** 출력해야 합니다. 로그가 하나도 없으면 `0` 을 출력합니다.\n\n폴더와 파일 이름에는 **공백**이 들어 있을 수 있습니다. 채점은 다른 폴더로 실행해 봅니다.',
     '`find` 가 크기를 직접 출력하게 하거나, 이름 목록을 NUL 로 넘겨 합계를 구하는 방법이 있습니다. 더한 값이 비었을 때 0 으로 나오는지도 확인하세요.',
     "cat > /tmp/total.sh <<'EOF'\nfind \"$1\" -type f -name '*.log' -printf '%s\\n' | awk '{s += $1} END {print s + 0}'\nEOF\nbash /tmp/total.sh /var/log\n\n# 대안: find \"$1\" -type f -name '*.log' -print0 | du -cb --files0-from=- | tail -n 1 | cut -f1 (결과가 없을 때 0 이 나오는지 확인). awk END 의 s + 0 은 비었을 때 빈 줄 대신 0 을 찍는다",
     CLEAN, [chk('스크립트가 있다', '[ -s /tmp/total.sh ]'),
             chk('공백 이름과 하위 폴더를 포함해 합계가 맞고 빈 폴더는 0 이다',
                 'rm -rf /srv/lab/t8 /srv/lab/t8empty; mkdir -p "/srv/lab/t8/sub dir" /srv/lab/t8empty; printf "%100s" x > /srv/lab/t8/a.log; printf "%250s" x > "/srv/lab/t8/b c.log"; printf "%7s" x > "/srv/lab/t8/sub dir/d e.log"; printf "%1000s" x > /srv/lab/t8/big.txt; printf "%30s" x > /srv/lab/t8/old.log.gz; '
                 'g=$(bash /tmp/total.sh /srv/lab/t8 2>/dev/null); e=$(bash /tmp/total.sh /srv/lab/t8empty 2>/dev/null); rm -rf /srv/lab/t8 /srv/lab/t8empty; [ "$g" = 357 ] && [ "$e" = 0 ]')])
# 9
b.choice('{*} 를 빼면', '구분선이 3번째 줄에 처음 나오고 그 뒤로도 여러 번 나오는 파일에 `csplit -z -f part- 파일 \'/^===/\'` 처럼 **반복 지정 없이** 실행했습니다. 결과는?', '3번 실습에서 패턴 뒤에 붙인 반복 지정이 하는 일을 떠올려 보세요.',
         ['처음 일치한 줄 앞에서 한 번만 나뉘어 조각이 두 개 생긴다', '구분선마다 나뉘어 구분선 수만큼 조각이 생긴다', '패턴이 모자란다는 오류가 나고 파일이 하나도 안 생긴다', '맨 앞 한 줄만 따로 떼고 나머지는 한 조각이 된다'], 0,
         '`csplit` 은 패턴을 한 번 적으면 그 패턴으로 한 번만 나눕니다. 처음 일치한 줄 앞까지가 첫 조각, 나머지가 둘째 조각입니다. 끝까지 반복하려면 패턴 뒤에 `\'{*}\'` 를, 정해진 횟수만 반복하려면 `\'{3}\'` 처럼 숫자를 줍니다. `-z` 는 크기가 0 인 조각만 지웁니다.')
# 10
b.fill('몇 번째 바이트부터', '레코드가 12바이트씩 이어 붙은 파일에서 **3번째 레코드**를 꺼내려고 합니다. 3번째 레코드는 파일의 몇 번째 바이트(1부터 센다)에서 시작할까요? 빈칸을 채우세요.', '앞의 레코드 두 개가 차지한 바이트 수 바로 다음입니다.',
       'tail -c +{0} records.dat | head -c 12', ['25', '24', '36', '12', '26'], [0],
       '`tail -c +N` 은 N번째 바이트부터 끝까지 출력합니다(1부터 셈). 앞의 두 레코드가 24바이트이므로 3번째 레코드는 25번째 바이트에서 시작하고, 그중 앞 12바이트만 `head -c 12` 로 자릅니다. `dd` 의 `skip` 은 0부터 세는 블록 수라 `skip=2` 가 됩니다.')
# 11
b.order('긴 점검 파일을 서버별로 나누고 확인하는 순서', '구분선(`=== 이름 ===`)으로 이어 붙인 점검 파일을 서버별 파일로 나누려 합니다. **구분선 모양 확인 → 나누기 → 조각 개수 확인 → 이어 붙여 원본과 비교** 순서로 놓으세요.', '나누기 전에 알아야 할 것과 나눈 뒤에 확인할 것을 구분해 보세요.',
        ['이어 붙인 결과를 원본과 cmp 나 diff 로 비교한다', 'csplit 으로 구분선마다 나눈다', 'head 나 grep -n 으로 구분선이 어떤 모양인지 본다', 'ls 로 조각 파일이 몇 개 생겼는지 센다'], [2, 1, 3, 0],
        '패턴을 정확히 쓰려면 먼저 구분선의 모양을 봐야 합니다. 나눈 뒤에는 조각 개수가 서버 수와 맞는지 보고(빈 조각이 끼지 않았는지), 마지막으로 조각을 이어 붙인 것이 원본과 같은지 비교해 빠진 줄이 없는지 확인합니다.')

if __name__ == '__main__':
    preview(b)
