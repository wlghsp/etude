import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 700: 단원 56(find·읽기·출력 서식 모음)의 다섯 번째 짝 실습. 같은 단원의 앞선 짝 643·658·669·693 이 다루지 않은 도구와 상황으로만 채웠다.
# 비교한 세트(리눅스 터미널·퀴즈 전체 + 형제 파일 641~697 제목):
#   643(-newer/-empty/-prune, tail -n +2, truncate, dd bs·count, split -l, printf 표, seq, shuf), 658(-size 올림, -mtime/-mmin, -perm, -exec +, head -n -N, tail -c, du 겉보기, wc -L 정렬, shuf 시드),
#   669(-iregex, -printf 보고서, -nouser, -lname, -quit, wc -m, numfmt, BOM/CRLF), 693(-L, -atime, csplit, 고정 길이 레코드, printf %(..)T, du --exclude, -execdir, 로그 합계),
#   641(하드 링크 inode, -xtype l), 370(ln, cmp -s), 660(tr+fold -s), 676(cut -c/--complement, nl 은 퀴즈 선택지뿐), 688(권한만 바뀐 파일 mtime/ctime), 658·579(dd conv=notrunc 는 셋업/증상 재현에만 씀),
#   189·213(nl 퀴즈), 210(fold·cmp 퀴즈), 204(tail -f 퀴즈), 546·677(logrotate/회전 스크립트), 648(comm·ctime 증분 백업), 344(paste), 21·347(xargs/-print0).
# 새 점:
#   ① 여러 로그 파일의 마지막 줄만 모으기: 파일마다 끝 줄 하나(머리글 없이), 끝 줄바꿈이 없는 파일과 빈 파일이 있어 tail -q 는 줄이 붙어 버림 → sed -s 등. 658/643 은 한 파일의 head/tail, 49·15 는 파일 하나의 마지막 줄뿐
#      (iconv 인코딩 변환은 698·699 가 이미 다뤄 뺐다)
#   ② find -samefile(또는 -inum): 하드 링크로 걸린 "같은 파일의 모든 이름" 찾기 — 641 은 링크 만들기·inode 비교, 669 는 링크 수 퀴즈. 복사본·같은 이름의 다른 파일을 걸러야 함
#   ③ find -newermt 로 날짜 범위(11월 한 달) 고르기 — 643 은 기준 파일 -newer, 658 은 상대 기간 -mtime/-mmin, 693 은 -atime. 절대 날짜 범위와 폴더 mtime 함정은 처음
#   ④ expand: 탭 들여쓰기를 공백으로 (YAML 은 탭 금지) — 탭/공백 변환을 다루는 세트 없음(690 은 역슬래시 이음·탭 구분 필드 보존)
#   ⑤ 빈 줄까지 번호를 붙이는 필터 스크립트(0 채움 4자리) — nl 은 189·213·676 에서 퀴즈 선택지로만, 터미널 실습 없음. 다른 입력으로 재검사해 하드코딩 차단
#   ⑥ cmp -l 로 두 이미지에서 달라진 바이트 위치를 모두 구하기 — 370 은 cmp -s(같은지 여부), 658 은 꼬리표 떼기. 차이 위치 목록은 처음(660 의 cmp -l 은 줄 수가 곧 다른 바이트 수임을 묻는 퀴즈뿐, 위치 목록 실습 없음)
#   ⑦ 바이너리 헤더의 4바이트 정수만 제자리에서 덮어쓰기(dd seek + conv=notrunc, 리틀 엔디언) — 579/658 은 notrunc 를 증상 재현용 셋업에만 씀, 693 은 읽기만
#   ⑧ tail -F: 로그 회전(이름 바뀜 + 새 파일)을 넘어서 계속 읽는 감시 스크립트 — 204 는 tail -f 퀴즈, 546/677 은 회전하는 쪽. 읽는 쪽이 놓치지 않게 하는 실습은 처음
# 학습자는 root (etude-linux, Ubuntu 22.04, LANG 은 실제 터미널에서 C.UTF-8). 검증기는 풀이·셋업·체크를 sh(dash)로 돌리므로 bash 문법이 필요하면 스크립트 파일로 쓴다. 이미지에 file·column·hexdump 는 없다.
# 체크는 여러 번 돌 수 있어 상태를 바꾸지 않고, 임시 파일은 매번 덮어쓴다.

CLEAN = "rm -rf /srv/lab /var/tmp/.lab_* /tmp/*.txt /tmp/*.sh /tmp/.w* /tmp/.n* /tmp/.c* /tmp/.t*; mkdir -p /srv/lab"

# 1. 여러 로그
LEGACY = CLEAN + r"""
mkdir -p /srv/lab/logs && cd /srv/lab/logs
printf 'start\nbatch ok 3 jobs\n' > a.log
printf 'start\nretry 2\nqueue empty' > b.log
: > c.log
printf 'boot\nhealth green\n' > d.log
printf 'init\nlag 12ms\nsync done\n' > 'e f.log'
printf '%s\n' 'batch ok 3 jobs' 'queue empty' 'health green' 'sync done' > /var/tmp/.lab_last"""

# 2. 하드 링크로 걸린 이름들
BLOBS = CLEAN + r"""
cd /srv/lab && mkdir -p store builds/app-1/lib builds/app-2/vendor builds/app-3/lib builds/app-4 releases/2026-11
echo 'payload v7' > store/blob-7f3a.bin
ln store/blob-7f3a.bin builds/app-1/lib/libx.so
ln store/blob-7f3a.bin builds/app-2/vendor/payload.dat
ln store/blob-7f3a.bin releases/2026-11/current.bin
cp store/blob-7f3a.bin builds/app-3/lib/libx.so
cp store/blob-7f3a.bin builds/app-4/blob-7f3a.bin
echo 'payload v8' > builds/app-4/libx.so
ln -s /srv/lab/store/blob-7f3a.bin builds/app-4/latest
echo pair > builds/app-4/pair-a; ln builds/app-4/pair-a releases/pair-b
printf '%s\n' /srv/lab/store/blob-7f3a.bin /srv/lab/builds/app-1/lib/libx.so /srv/lab/builds/app-2/vendor/payload.dat /srv/lab/releases/2026-11/current.bin | sort > /var/tmp/.lab_names"""

# 3. 11월에 바뀐 파일
EXPORTS = CLEAN + r"""
cd /srv/lab && mkdir -p exports/q3 exports/q4/raw "exports/q4/sales team" exports/misc
for f in exports/q3/summary.csv exports/q3/ledger.csv exports/q4/raw/dump-1.log exports/q4/raw/dump-2.log "exports/q4/sales team/월간 보고.txt" exports/q4/final.csv exports/q4/notes.txt exports/readme.md exports/old.csv exports/misc/export-2026-10.csv exports/misc/export-2026-12.csv; do echo data > "$f"; done
touch -d '2026-09-30 10:00:00' exports/q3/summary.csv
touch -d '2026-10-31 23:59:00' exports/q3/ledger.csv
touch -d '2026-11-01 00:00:30' exports/q4/raw/dump-1.log
touch -d '2026-11-15 12:00:00' exports/q4/raw/dump-2.log
touch -d '2026-11-30 23:59:30' "exports/q4/sales team/월간 보고.txt"
touch -d '2026-12-01 00:00:30' exports/q4/final.csv
touch -d '2026-12-20 09:00:00' exports/q4/notes.txt
touch -d '2026-11-09 08:00:00' exports/readme.md
touch -d '2025-11-12 08:00:00' exports/old.csv
touch -d '2026-11-21 17:20:00' exports/misc/export-2026-10.csv
touch -d '2026-10-05 17:20:00' exports/misc/export-2026-12.csv
touch -d '2026-11-10 10:00:00' exports exports/q3 exports/q4 exports/q4/raw "exports/q4/sales team" exports/misc
printf '%s\n' /srv/lab/exports/q4/raw/dump-1.log /srv/lab/exports/q4/raw/dump-2.log "/srv/lab/exports/q4/sales team/월간 보고.txt" /srv/lab/exports/readme.md /srv/lab/exports/misc/export-2026-10.csv | sort > /var/tmp/.lab_nov"""

# 4. 탭 들여쓰기 YAML
TABS = CLEAN + r"""
printf 'app:\n\tname: web\n\treplicas: 2\n\tports:\n\t\t- 8080\n\t\t- 8443\n\tenv:\n\t\tLOG_LEVEL: info\n\t\tTZ: UTC\nowner: infra\n' > /srv/lab/deploy.yaml
printf 'app:\n  name: web\n  replicas: 2\n  ports:\n    - 8080\n    - 8443\n  env:\n    LOG_LEVEL: info\n    TZ: UTC\nowner: infra\n' > /var/tmp/.lab_deploy_ref.yaml"""

# 5. 번호 매기기
STEPS = CLEAN + r"""
printf 'disable swap\n\nload br_netfilter\n  set sysctl values\n\n\nstart kubelet\n' > /srv/lab/steps.txt"""

# 6. 펌웨어 이미지 비교
FW = CLEAN + r"""
cd /srv/lab && mkdir -p fw && cd fw
perl -e 'print map {chr(($_*7+3)%256)} 0..299' > good.bin
perl -e 'local $/; open F, "<good.bin"; $d = <F>; for $p (17, 120, 233, 299) { substr($d, $p, 1) = chr((ord(substr($d, $p, 1)) + 1) % 256) } print $d' > flashed.bin
md5sum good.bin flashed.bin > /var/tmp/.lab_fw.md5"""

# 7. 바이너리 헤더
HDR = CLEAN + r"""
perl -e 'print "ETUDE-HDR\001\002\003"; print pack("V", 3600); print map {chr(($_*13+5)%256)} 0..47' > /srv/lab/hdr.bin
perl -e 'print "ETUDE-HDR\001\002\003"; print pack("V", 7200); print map {chr(($_*13+5)%256)} 0..47' > /var/tmp/.lab_hdr_ref.bin"""

# 8. 로그 감시
WATCH = CLEAN + r"""
echo boot > /srv/lab/app.log"""

b = SetBuilder(700, '찾기·읽기·서식 손연습 5: 여러 로그의 마지막 줄, 같은 파일의 모든 이름, 날짜 범위, 탭 들여쓰기, 빈 줄까지 번호, 달라진 바이트, 헤더 값 덮어쓰기, 회전돼도 따라 읽기',
               '앞 단원에서 읽어 본 도구를 실제 상황에 씁니다. 여러 로그 파일의 마지막 줄만 모으고, 하드 링크로 걸린 같은 파일의 이름을 모두 찾고, 11월에 바뀐 파일만 날짜 범위로 고르고, 탭으로 들여쓴 YAML 을 고치고, 빈 줄까지 번호를 붙이는 필터를 만들고, 두 이미지에서 달라진 바이트 위치를 모두 찾고, 헤더의 4바이트 값만 제자리에서 덮어쓰고, 로그가 회전되어도 계속 따라 읽는 스크립트를 만듭니다.',
               'linux', '리눅스', 56, 90, '🔎',
               [{"title": "sed(1)", "url": "https://man7.org/linux/man-pages/man1/sed.1.html"},
                {"title": "find(1)", "url": "https://man7.org/linux/man-pages/man1/find.1.html"},
                {"title": "dd(1)", "url": "https://man7.org/linux/man-pages/man1/dd.1.html"},
                {"title": "tail(1)", "url": "https://man7.org/linux/man-pages/man1/tail.1.html"}], 700)

# 1
b.nt('여러 로그의 마지막 줄만 한 파일로 모으기',
     '`/srv/lab/logs` 의 `.log` 파일마다 **마지막 줄 하나씩**만 모아 `/tmp/last.txt` 에 저장하세요. 파일 이름 순서(영문 정렬)로 **파일당 한 줄**이고, 이름 머리글 같은 건 없어야 합니다. 내용이 없는 빈 파일은 건너뜁니다. 파일마다 마지막 줄 끝에 줄바꿈이 있는지는 제각각입니다.',
     '여러 파일을 한 번에 주면 `tail` 은 파일마다 이름 머리글을 붙이는데, 끄는 옵션을 써도 줄바꿈 없이 끝난 파일 뒤의 출력이 이어 붙을 수 있습니다. 결과 파일을 직접 열어 줄 수를 확인하세요. 파일을 하나씩 따로 처리하는 편집 도구 옵션도 있습니다.',
     "cd /srv/lab/logs\nsed -s -n '$p' *.log > /tmp/last.txt\ncat /tmp/last.txt\n\n# sed -s 는 파일마다 따로 줄 번호/마지막 줄을 센다(없으면 전체의 마지막 한 줄). tail -q -n 1 *.log 는 머리글은 없애지만 b.log 처럼 줄바꿈 없이 끝난 파일 뒤에 다음 출력이 붙는다. awk 나 for 반복으로도 가능",
     LEGACY, [chk('목록을 저장했다', '[ -s /tmp/last.txt ]'),
              chk('파일마다 마지막 줄이 한 줄씩 정확하다', '[ "$(cat /tmp/last.txt)" = "$(cat /var/tmp/.lab_last)" ]')])
# 2
b.nt('같은 파일에 붙은 이름 모두 찾기',
     '`/srv/lab/store/blob-7f3a.bin` 을 정리하려는데, 빌드 폴더 여기저기에 **같은 파일(같은 inode)** 에 걸어 둔 다른 이름이 있다고 합니다. `/srv/lab` 아래에서 이 파일에 붙은 **이름을 전부**(위 경로 자신 포함) 전체 경로로 `/tmp/names.txt` 에 한 줄에 하나씩 저장하세요.\n\n내용만 같은 복사본이나 심볼릭 링크는 같은 파일이 아니라서 넣으면 안 됩니다.',
     '이름이나 크기, 내용으로 찾으면 복사본까지 걸립니다. find 에는 "이 파일과 같은 inode" 를 조건으로 쓰는 방법이 있습니다.',
     "find /srv/lab -samefile /srv/lab/store/blob-7f3a.bin > /tmp/names.txt\ncat /tmp/names.txt\n\n# 같은 방법: find /srv/lab -inum $(stat -c %i /srv/lab/store/blob-7f3a.bin). 하드 링크는 이름만 여럿인 하나의 파일이라 이름 하나를 지워도 나머지로 읽힌다",
     BLOBS, [chk('목록을 저장했다', '[ -s /tmp/names.txt ]'),
             chk('같은 파일의 이름만 정확히 들어 있다', '[ "$(sort -u /tmp/names.txt)" = "$(cat /var/tmp/.lab_names)" ]')])
# 3
b.nt('11월에 바뀐 파일만 골라 목록 만들기',
     '`/srv/lab/exports` 아래에서 **2026년 11월 한 달 사이에 마지막으로 수정된 일반 파일**만 골라 전체 경로를 한 줄에 하나씩 `/tmp/nov.txt` 에 저장하세요. 폴더는 넣지 않습니다. 파일 이름에 적힌 날짜는 믿을 수 없고 실제 수정 시각만 기준입니다. 오늘이 며칠인지와 무관하게 늘 같은 결과여야 합니다.',
     '"며칠 전" 으로 세면 오늘 날짜에 따라 결과가 달라집니다. find 에는 날짜를 글로 적어 "그보다 나중에 수정" 을 고르는 조건이 있고, 부정(`!`)으로 위쪽 경계를 막을 수 있습니다.',
     "find /srv/lab/exports -type f -newermt 2026-11-01 ! -newermt 2026-12-01 > /tmp/nov.txt\ncat /tmp/nov.txt\n\n# -newermt 날짜 는 \"그 시각보다 나중에 수정\". 시작은 -newermt 2026-11-01, 끝은 ! -newermt 2026-12-01(12월 1일 0시 이전). 폴더는 만들 때마다 수정 시각이 바뀌므로 -type f 로 거른다",
     EXPORTS, [chk('목록을 저장했다', '[ -s /tmp/nov.txt ]'),
               chk('11월에 수정된 일반 파일만 들어 있다', '[ "$(sort -u /tmp/nov.txt)" = "$(cat /var/tmp/.lab_nov)" ]')])
# 4
b.nt('탭 들여쓰기를 공백으로 고치기',
     '`/srv/lab/deploy.yaml` 이 탭 문자로 들여쓰기돼 있어서 YAML 파서가 "탭은 쓸 수 없다" 며 거부합니다. 파일 안의 **탭을 모두 공백으로** 바꿔 이 파일을 직접 고치세요. 들여쓰기 한 단계(탭 하나)는 공백 두 칸이고, 내용은 그대로여야 합니다.',
     '보이지 않는 글자는 `cat -A` 로 확인할 수 있습니다. 탭을 공백으로 늘려 주는 전용 도구도 있고, 치환으로도 됩니다. 같은 파일을 읽으면서 바로 덮어쓰지 않도록 주의하세요.',
     "cat -A /srv/lab/deploy.yaml\nexpand -t 2 /srv/lab/deploy.yaml > /tmp/deploy.new && mv /tmp/deploy.new /srv/lab/deploy.yaml\ncat -A /srv/lab/deploy.yaml\n\n# expand -t 2 는 탭을 2칸 간격의 칸 맞춤으로 늘린다. sed -i 's/\\t/  /g' 도 같은 결과(앞쪽 탭만 있을 때). cat -A 에서 탭은 ^I 로 보인다",
     TABS, [chk('탭 문자가 하나도 남지 않았다', '! grep -q "$(printf "\\t")" /srv/lab/deploy.yaml'),
            chk('들여쓰기 한 단계가 공백 두 칸이고 내용이 그대로다', 'cmp -s /srv/lab/deploy.yaml /var/tmp/.lab_deploy_ref.yaml')])
# 5
b.nt('빈 줄까지 번호를 붙이는 필터',
     '작업 절차 파일을 줄마다 번호를 붙여 감사 기록으로 남기려 합니다. `/tmp/number.sh` 를 만드세요. **표준입력**으로 받은 텍스트의 모든 줄 앞에 번호를 붙여 **표준출력**으로 내보냅니다. 형식은 **4자리 번호(앞을 0 으로 채움) + 콜론 + 공백 한 칸 + 원래 줄**이고, **빈 줄도 번호를 받습니다**. 줄 앞의 들여쓰기는 그대로 둡니다.\n\n예: `bash /tmp/number.sh < /srv/lab/steps.txt`. 채점은 다른 입력으로도 돌려 봅니다.',
     '번호를 붙이는 도구는 기본 설정으로는 빈 줄을 건너뜁니다. 번호의 자릿수, 0 채움, 구분 문자열을 정하는 옵션이 각각 있습니다. 반복문 없이 한 줄로 충분합니다.',
     "cat > /tmp/number.sh <<'EOF'\nnl -b a -n rz -w 4 -s ': '\nEOF\nbash /tmp/number.sh < /srv/lab/steps.txt\n\n# nl 은 기본이 -b t(내용 있는 줄만). -b a 로 모든 줄, -n rz 로 0 채운 오른쪽 정렬, -w 4 로 너비, -s 로 번호 뒤 구분 문자열. awk '{printf \"%04d: %s\\n\", NR, $0}' 도 같은 결과",
     STEPS, [chk('스크립트가 있다', '[ -s /tmp/number.sh ]'),
             chk('예시 파일에 형식대로 번호가 붙는다',
                 'bash /tmp/number.sh < /srv/lab/steps.txt 2>/dev/null > /tmp/.n1; sed "s/[[:space:]]*$//" /tmp/.n1 > /tmp/.n1b; awk \'{printf "%04d: %s\\n", NR, $0}\' /srv/lab/steps.txt | sed "s/[[:space:]]*$//" > /tmp/.n2; [ -s /tmp/.n1b ] && cmp -s /tmp/.n1b /tmp/.n2'),
             chk('다른 입력(열두 줄 이상·연속 빈 줄)에서도 맞다',
                 'printf "\\n\\nalpha\\n  beta  gamma\\n\\ndelta\\n1\\n2\\n3\\n4\\n\\n6\\n7 x\\n\\n" > /tmp/.n3; bash /tmp/number.sh < /tmp/.n3 2>/dev/null > /tmp/.n4; sed "s/[[:space:]]*$//" /tmp/.n4 > /tmp/.n4b; awk \'{printf "%04d: %s\\n", NR, $0}\' /tmp/.n3 | sed "s/[[:space:]]*$//" > /tmp/.n5; [ -s /tmp/.n4b ] && cmp -s /tmp/.n4b /tmp/.n5')])
# 6
b.nt('두 이미지에서 달라진 바이트 위치',
     '`/srv/lab/fw/good.bin`(정상)과 `/srv/lab/fw/flashed.bin`(장비에 써 넣은 뒤 읽어 온 것)은 크기가 같은데, 몇 바이트가 달라져 있습니다. **달라진 바이트의 위치를 모두** 찾아 한 줄에 하나씩 `/tmp/diffpos.txt` 에 저장하세요. 위치는 **첫 바이트를 1번**으로 센 10진수이고, 위치 숫자만 적습니다. 두 파일은 건드리지 않습니다.',
     '바이트 단위로 비교하는 도구는 기본으로는 처음 다른 곳 하나만 알려 줍니다. 모든 차이를 줄마다 나열하는 옵션이 있고, 그 출력의 첫 칸이 위치입니다.',
     "cd /srv/lab/fw\ncmp -l good.bin flashed.bin | awk '{print $1}' > /tmp/diffpos.txt\ncat /tmp/diffpos.txt\n\n# cmp -l 은 \"위치(10진, 1부터) 원본값(8진) 비교값(8진)\" 을 달라진 바이트마다 한 줄씩 낸다. 옵션 없이 cmp 만 하면 첫 차이 한 곳만 말한다",
     FW, [chk('목록을 저장했다', '[ -s /tmp/diffpos.txt ]'),
          chk('달라진 위치가 빠짐없이 정확하다', 'cd /srv/lab/fw && cmp -l good.bin flashed.bin | awk \'{print $1}\' | sort -n > /tmp/.c1; sort -n /tmp/diffpos.txt > /tmp/.c2; cmp -s /tmp/.c1 /tmp/.c2'),
          chk('두 파일은 그대로다', 'cd /srv/lab/fw && md5sum -c /var/tmp/.lab_fw.md5 >/dev/null 2>&1')])
# 7
b.nt('헤더의 4바이트 값만 제자리에서 바꾸기',
     '`/srv/lab/hdr.bin`(64바이트)의 **맨 앞에서 12바이트를 건너뛴 자리부터 4바이트**는 타임아웃을 초 단위로 담은 **리틀 엔디언 32비트 정수**이고 지금 값은 3600 입니다. 이 값을 **7200**(16진수 `0x1C20`)으로 바꾸세요. 파일 크기와 나머지 바이트는 그대로여야 하고, 파일을 처음부터 다시 만들면 안 됩니다.',
     '4바이트를 바이트 값으로 써 내는 건 `printf` 의 8진수 이스케이프로 할 수 있습니다. 그 바이트를 파일의 중간 위치에 쓰려면 위치를 건너뛰는 옵션이 필요하고, 쓴 뒤에 뒷부분이 잘리지 않게 하는 옵션도 필요합니다.',
     "# 7200 = 0x1C20 → 리틀 엔디언 바이트 20 1c 00 00 (8진 040 034 000 000)\nprintf '\\040\\034\\000\\000' | dd of=/srv/lab/hdr.bin bs=1 seek=12 conv=notrunc\nxxd /srv/lab/hdr.bin | head -2\n\n# conv=notrunc 가 없으면 dd 가 쓴 자리 뒤를 모두 잘라 16바이트짜리 파일이 된다. seek 의 단위는 bs 라서 bs=1 이면 바이트 위치다",
     HDR, [chk('파일 크기는 64바이트 그대로다', '[ "$(wc -c < /srv/lab/hdr.bin)" = 64 ]'),
           chk('그 4바이트만 7200 으로 바뀌었다', 'cmp -s /srv/lab/hdr.bin /var/tmp/.lab_hdr_ref.bin')])
# 8
b.nt('로그가 회전돼도 계속 따라 읽기',
     '`/srv/lab/app.log` 는 매일 밤 회전됩니다. 이름이 `app.log.1` 로 바뀌고 같은 이름의 새 파일이 만들어집니다. `/tmp/watch.sh` 를 만드세요. 실행하는 동안 `/srv/lab/app.log` 에 새로 붙는 줄을 **그대로 표준출력에 계속** 보여 주어야 하고, **회전된 뒤 새 파일에 붙는 줄도 놓치면 안 됩니다**. (스크립트는 끝나지 않고 계속 돌며, 채점이 시간을 두고 끕니다.)',
     '그냥 따라가기는 파일 이름이 아니라 열어 둔 파일 자체를 계속 보기 때문에 이름이 바뀌면 옛 파일에 머뭅니다. 이름을 기준으로 다시 열어 주는 방식이 있습니다.',
     "cat > /tmp/watch.sh <<'EOF'\ntail -F /srv/lab/app.log\nEOF\ntimeout 5 bash /tmp/watch.sh\n\n# tail -f 는 열린 파일을 따라가서 회전 뒤에는 app.log.1 에 머문다. -F(= --follow=name --retry)는 이름으로 다시 열고, 파일이 잠깐 없어도 기다린다",
     WATCH, [chk('스크립트가 있다', '[ -s /tmp/watch.sh ]'),
             chk('회전 전후에 붙은 줄을 모두 보여 준다',
                 'pkill -x tail 2>/dev/null; rm -f /srv/lab/app.log.1 /tmp/.w1; t=$(date +%s%N); echo boot-$t > /srv/lab/app.log; : > /tmp/.w1; '
                 'timeout 20 bash /tmp/watch.sh > /tmp/.w1 2>/dev/null < /dev/null & wp=$!; sleep 0.8; '
                 'echo before-$t >> /srv/lab/app.log; sleep 0.4; mv /srv/lab/app.log /srv/lab/app.log.1; sleep 0.2; '
                 'echo after-one-$t > /srv/lab/app.log; echo after-two-$t >> /srv/lab/app.log; '
                 'i=0; while [ $i -lt 90 ] && ! { grep -qx after-one-$t /tmp/.w1 && grep -qx after-two-$t /tmp/.w1; }; do sleep 0.1; i=$((i+1)); done; '
                 'kill $wp 2>/dev/null; pkill -x tail 2>/dev/null; rm -f /srv/lab/app.log.1; '
                 'grep -qx before-$t /tmp/.w1 && grep -qx after-one-$t /tmp/.w1 && grep -qx after-two-$t /tmp/.w1 && [ "$(sort /tmp/.w1 | uniq -d | wc -l)" -eq 0 ]')])
# 9
b.choice('conv=notrunc 를 빼면', '100바이트짜리 `config.bin` 에서 맨 앞 4바이트를 건너뛴 자리에 2바이트를 덮어쓰려고 `printf \'ZZ\' | dd of=config.bin bs=1 seek=4` 를 실행했습니다(`conv=notrunc` 없음). 결과는?',
         '7번 실습에서 이 옵션을 빼면 어떻게 되는지 떠올려 보세요.',
         ['파일이 6바이트로 줄고 뒤쪽 내용이 사라진다', '그 자리 2바이트만 바뀌고 나머지 98바이트는 그대로다', '파일 끝에 2바이트가 덧붙어 102바이트가 된다', '이미 파일이 있어서 dd 가 오류를 내고 멈춘다'], 0,
         'dd 는 출력 파일을 열 때 기본으로 잘라내므로(truncate) 쓴 곳 뒤가 모두 사라집니다. `seek=4` 로 건너뛴 앞 4바이트는 원래 내용 그대로 남고 그 뒤에 `ZZ` 만 붙어, 파일은 6바이트(앞 4바이트 + ZZ)가 됩니다. 중간만 고치려면 `conv=notrunc` 로 잘라내기를 막아야 합니다.')
# 10
b.fill('파일마다 마지막 줄만', '여러 파일을 한꺼번에 주되 **파일마다 마지막 줄**만 출력하려고 합니다. 빈칸을 채우세요.', '1번 실습입니다. `-s` 는 파일을 따로따로 다룹니다.',
       "sed -s -n '{0}p' *.log", ['$', '1', '^', '0', '*'], [0],
       "`$` 는 마지막 줄을 뜻합니다. `-s`(--separate)를 주면 `$` 가 이어 붙인 전체가 아니라 파일마다의 마지막 줄이 됩니다. `-s` 없이는 모든 파일을 이어 붙인 것의 마지막 한 줄만 나옵니다. `1` 은 파일마다의 첫 줄입니다.")
# 11
b.order('바이너리 값을 안전하게 고치는 순서', '장비 이미지의 값 하나를 고치려 합니다. **원본을 건드리기 전에 사본에서 작업하고, 확인이 끝난 뒤에만 원래 자리에 바꿔 놓습니다.** 올바른 순서로 놓으세요.', '원본을 바로 고치면 실수했을 때 되돌릴 방법이 없습니다.',
        ['cmp -l 로 원본과 달라진 바이트가 의도한 곳뿐인지 확인한다', 'dd 로 사본의 정해진 위치에 새 값을 덮어쓴다', 'mv 로 고친 사본을 원래 이름에 바꿔 놓는다', 'cp 로 원본을 작업용 사본으로 복사한다'], [3, 1, 0, 2],
        '원본은 두고 사본에서 고친 뒤, `cmp -l` 로 달라진 바이트가 의도한 위치와 개수인지 확인하고 나서 교체합니다. 확인 없이 바꾸면 위치를 잘못 잡았을 때 다른 바이트가 깨진 채로 쓰이게 됩니다.')

if __name__ == '__main__':
    preview(b)
