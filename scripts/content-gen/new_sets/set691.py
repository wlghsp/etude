import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 691: 단원 54(텍스트·파일 도구 심화)의 세 번째 짝 실습. 퀴즈에서 글로만 본 tar·gzip 옵션, cp, grep -L, join, diff·patch, 쉘 산술·set -e·read 를 "운영에서 실제로 걸리는 함정" 쪽으로 해 본다.
# 비교한 기존 세트 (리눅스 terminal 전체 + 형제 세트 641~687 파일의 터미널 과제 제목):
#  - 648(comm, grep -P, 증분 tar, 번호 백업, mktemp, ${p%/*}, pipefail), 659(sort -V·다중 키·uniq -d/-u·패치 -R 왕복·zip -x·gzip -t·grep -Fwf·touch -r),
#    676(tar --exclude-from/--transform·-tv·--strip-components, ln -r, paste -sd, cut -c, mv -n, 긴 옵션 shift), 660(배열·awk 합계·diff -rq), 668·669(awk 합치기·find -regex·BOM), 677(로그 회전·flock·ERR trap·PIPESTATUS), 338(tar czf/xzf/--exclude, gzip -k, cp -a), 370(diff -u·patch·ln), 480(join 기본·sha256sum -c), 643(split 나눴다 합치기), 650(ln -sfn current·묶음에서 파일 하나 복구)과 겹치지 않게 골랐다.
#  1) 같은 내용이면 항상 같은 체크섬이 나오는 tar.gz: tar 의 --sort·--mtime·--owner 와 gzip -n. 338 은 "묶고 풀기·제외", 676 은 이름 바꿔 묶기라 "다시 만들어도 바이트가 같다"는 목표는 새 것이다.
#  2) cp -al 하드 링크 스냅샷: 338 의 cp -a(복사)·370 의 ln(링크 하나)과 달리, 폴더째 링크로 떠서 공간을 안 쓰고 "제자리 수정은 스냅샷까지 바꾼다"는 함정을 본다.
#  3) grep -L(없는 파일 찾기): 48 의 -l(있는 파일)과 반대. 주석 줄·비슷한 이름·공백 든 파일 이름까지 걸러 스크립트로 만든다.
#  4) join -v 로 짝 없는 줄 찾기: 480 의 join 은 공통 열 합치기, 660·668 은 awk. 여기는 정렬이 안 된 입력 + "키가 두 번째 칸" + "짝이 없는 쪽만"이다.
#  5) 폴더째 diff -ruN 패치: 370·659 는 파일 하나의 패치. 여기는 추가·삭제된 파일이 섞인 두 폴더를 패치 하나로 옮기는 것(-N, -p1, 새 복사본에서 재현).
#  6) set -e 와 ((n++)): 335 의 set -e 는 기본 동작, 677 은 ERR trap. 처음 증가에서 말없이 죽는 함정을 고친다.
#  7) 링크로 불려도 자기 진짜 위치를 찾는 스크립트: 648 의 ${p%/*}(문자열 자르기)·676 의 ln -r·669 의 readlink 로 링크 찾기와 달리, 링크 사슬과 폴더째 옮김까지 견디게 한다.
#  (과제 5 는 prod 를 지우고 v2 를 cp -a 로 복사해도 prod 점검은 통과하지만, 패치 파일을 v1 새 복사본에 적용하는 점검이 따로 있어 패치 없이는 통과할 수 없다.)
# 학습자는 root (etude-linux, Ubuntu 22.04, GNU tar 1.34). 체크는 결과를 파일로 받고, 상태를 건드리면 되돌린다. 임시 파일은 /tmp/.x 처럼 점으로 시작한다.

CLEAN = "rm -rf /srv/lab /tmp/.[a-z]*; mkdir -p /srv/lab"

SRC1 = ("rm -rf /srv/lab/src; mkdir -p /srv/lab/src/app/sub; cd /srv/lab/src/app; echo hello > a.txt; printf 'echo run\\n' > c.sh; chmod 755 c.sh; echo bee > sub/b.txt; "
        "touch -d '2026-03-05 10:00:00' a.txt c.sh sub/b.txt; touch -d '2026-03-01 09:00:00' sub .; chown -R 1000:1000 /srv/lab/src")

SETUP1 = CLEAN + "; " + SRC1

# 두 번째 빌드 전에 소유자와 수정 시각을 일부러 바꿔 놓는다
SHAKE1 = ("chown -R 2000:2000 /srv/lab/src; cd /srv/lab/src/app; touch -d '2027-05-05 05:05:05' a.txt c.sh sub/b.txt sub .; "
          "for f in c.sh a.txt; do cp -p $f $f.n; rm $f; mv $f.n $f; done")

SETUP2 = CLEAN + """
mkdir -p /srv/lab/data/conf /srv/lab/data/logs /srv/lab/snap
cd /srv/lab/data
echo 'mode=prod' > conf/app.conf
echo 'port=8080' > conf/net.conf
head -c 20000 /dev/zero | tr '\\0' 'x' > db.dump
echo 'line1' > logs/app.log"""

SETUP3 = CLEAN + """
mkdir -p /srv/lab/conf.d/sub
cd /srv/lab/conf.d
printf 'name=a\\ntimeout=30\\n' > a.conf
printf 'name=b\\n# timeout=30\\n' > b.conf
printf 'name=c\\n' > c.conf
printf 'name=d\\nmytimeout=5\\n' > d.conf
printf 'timeout=10\\n' > sub/e.conf
printf 'other=1\\n' > sub/f.conf
printf 'name=old\\n' > old.conf.bak
printf 'timeout is not here\\n' > notes.txt"""

SETUP4 = CLEAN + """
printf 'm004 kim\\nm001 lee\\nm007 park\\nm002 choi\\nm010 han\\nm003 seo\\n' > /srv/lab/members.txt
printf 'ORD-1 m001 1200\\nORD-2 m099 300\\nORD-3 m010 500\\nORD-4 m005 900\\nORD-5 m004 450\\nORD-6 m099 80\\nORD-7 m02 100\\nORD-8 m003 70\\n' > /srv/lab/orders.txt"""

SETUP5 = CLEAN + """
mkdir -p /srv/lab/v1/conf /srv/lab/v1/bin /srv/lab/v2/conf /srv/lab/v2/bin
printf 'port=8080\\nworkers=2\\n' > /srv/lab/v1/conf/app.conf
printf 'legacy=1\\n' > /srv/lab/v1/conf/old.conf
printf '#!/bin/sh\\necho start v1\\n' > /srv/lab/v1/bin/run.sh
printf 'readme\\n' > /srv/lab/v1/README
printf 'port=8080\\nworkers=4\\n' > /srv/lab/v2/conf/app.conf
printf 'cache=on\\n' > /srv/lab/v2/conf/extra.conf
printf '#!/bin/sh\\necho start v2\\n' > /srv/lab/v2/bin/run.sh
printf 'readme\\n' > /srv/lab/v2/README
chmod 755 /srv/lab/v1/bin/run.sh /srv/lab/v2/bin/run.sh
cp -a /srv/lab/v1 /srv/lab/prod"""

SETUP6 = CLEAN + """
cat > /srv/lab/count.sh <<'EOF'
#!/bin/bash
set -e
files=0
errors=0
while read -r line; do
  case "$line" in
    *ERROR*) ((errors++));;
  esac
  ((files++))
done < "$1"
echo "lines=$files errors=$errors"
EOF
printf 'start\\nERROR disk\\nok\\nERROR net\\nok\\ndone\\n' > /srv/lab/app.log
printf 'start\\nok\\ndone\\n' > /srv/lab/clean.log"""

SETUP8 = CLEAN + """
mkdir -p /srv/lab/app/bin /srv/lab/app/conf /srv/lab/bin
cat > /srv/lab/app/bin/tool.sh <<'EOF'
#!/bin/bash
here=$(dirname "$0")
. "$here/../conf/tool.conf"
echo "$greeting from app"
EOF
chmod 755 /srv/lab/app/bin/tool.sh
echo 'greeting=hello' > /srv/lab/app/conf/tool.conf
ln -s ../app/bin/tool.sh /srv/lab/bin/tool"""

b = SetBuilder(691, '텍스트·파일 도구 심화 손연습 3: 같은 체크섬의 tar.gz, 하드 링크 스냅샷, grep -L, join -v, 폴더 패치, set -e 함정, 링크로 불린 스크립트',
               '앞 단원에서 한 줄씩 읽어 본 도구를 운영에서 실제로 걸리는 함정과 함께 씁니다. 몇 번을 만들어도 바이트가 같은 tar.gz 만들기, 공간을 쓰지 않는 하드 링크 스냅샷과 제자리 수정의 함정, 필수 설정이 없는 파일 찾기(grep -L), 정렬 안 된 두 목록에서 짝 없는 줄 찾기(join -v), 추가·삭제된 파일이 섞인 폴더 패치, set -e 에서 말없이 죽는 카운터, 링크로 불려도 자기 설정을 찾는 스크립트를 해 봅니다.',
               'linux', '리눅스', 54, 28, '🧰',
               [{"title": "tar(1)", "url": "https://man7.org/linux/man-pages/man1/tar.1.html"},
                {"title": "cp(1)", "url": "https://man7.org/linux/man-pages/man1/cp.1.html"},
                {"title": "grep(1)", "url": "https://man7.org/linux/man-pages/man1/grep.1.html"},
                {"title": "join(1)", "url": "https://man7.org/linux/man-pages/man1/join.1.html"},
                {"title": "diff(1)", "url": "https://man7.org/linux/man-pages/man1/diff.1.html"},
                {"title": "bash(1)", "url": "https://man7.org/linux/man-pages/man1/bash.1.html"}], 691)

# 1
b.nt('몇 번을 만들어도 바이트가 같은 배포 묶음',
     '`/srv/lab/src/app` 을 배포용 `/srv/lab/release.tar.gz` 로 묶는 스크립트 `/srv/lab/build.sh` 를 만드세요 (인자 없이 `bash /srv/lab/build.sh`). 묶음 안의 경로는 `app/` 로 시작합니다.\n\n보안 팀이 "같은 소스에서 만든 묶음이면 **언제, 누가 만들어도 체크섬이 같아야** 한다"고 합니다. 소스 파일의 수정 시각이나 소유자가 달라지고 파일이 만들어진 순서가 달라져도 결과 파일이 똑같아야 하며, 묶음 안의 파일은 모두 **root 소유**로 보여야 하고, 항목은 **이름순**으로 들어 있어야 합니다. 소스 내용이 바뀌면 당연히 결과도 달라져야 합니다.\n\n채점은 소유자와 시각을 바꿔 가며 스크립트를 여러 번 실행해 봅니다.',
     '`tar` 에는 묶는 순서, 묶음에 기록하는 수정 시각, 소유자를 직접 정하는 옵션이 있습니다(`man tar`). 압축 단계에서도 시각이 들어갈 수 있으니 확인하세요. 같은 명령을 두 번 돌려 `sha256sum` 으로 비교해 보면 됩니다.',
     "cat > /srv/lab/build.sh <<'EOF'\ntar --sort=name --mtime='UTC 2026-01-01' --owner=0 --group=0 --numeric-owner -C /srv/lab/src -cf - app | gzip -n > /srv/lab/release.tar.gz\nEOF\nbash /srv/lab/build.sh\nsha256sum /srv/lab/release.tar.gz\n\n# --sort=name 은 만든 순서와 상관없이 이름순, --mtime 은 모든 항목의 시각을 고정, --owner/--group 은 소유자를 0(root)으로. gzip -n 은 헤더에 파일 이름과 시각을 넣지 않는다 (표준 입력으로 받으면 어차피 시각이 없지만, 파일을 따로 gzip 하면 들어간다)",
     SETUP1,
     [chk('스크립트가 있다', '[ -s /srv/lab/build.sh ]'),
      chk('소유자·시각·생성 순서가 달라도 결과가 같다',
          SRC1 + '; rm -f /srv/lab/release.tar.gz; bash /srv/lab/build.sh >/dev/null 2>&1 </dev/null; [ -s /srv/lab/release.tar.gz ] && sha256sum < /srv/lab/release.tar.gz > /tmp/.h1; '
          + SHAKE1 + '; sleep 2; rm -f /srv/lab/release.tar.gz; bash /srv/lab/build.sh >/dev/null 2>&1 </dev/null; [ -s /srv/lab/release.tar.gz ] && sha256sum < /srv/lab/release.tar.gz > /tmp/.h2; [ -s /tmp/.h1 ] && cmp -s /tmp/.h1 /tmp/.h2'),
      chk('묶음 안 경로가 app/ 로 시작하고 이름순이며 실행 권한이 남는다',
          SRC1 + '; rm -f /srv/lab/release.tar.gz; bash /srv/lab/build.sh >/dev/null 2>&1 </dev/null; tar -tzf /srv/lab/release.tar.gz > /tmp/.l1 2>/dev/null; printf "app/\\napp/a.txt\\napp/c.sh\\napp/sub/\\napp/sub/b.txt\\n" | cmp -s - /tmp/.l1 && tar -tvzf /srv/lab/release.tar.gz 2>/dev/null | grep -q "^-rwxr-xr-x .* app/c.sh$"'),
      chk('모든 항목이 root 소유로 보인다',
          SRC1 + '; rm -f /srv/lab/release.tar.gz; bash /srv/lab/build.sh >/dev/null 2>&1 </dev/null; tar -tvzf /srv/lab/release.tar.gz 2>/dev/null | awk \'{print $2}\' | sort -u > /tmp/.o1; [ -s /tmp/.o1 ] && { [ "$(cat /tmp/.o1)" = "root/root" ] || [ "$(cat /tmp/.o1)" = "0/0" ]; }'),
      chk('소스 내용이 바뀌면 묶음에도 반영된다',
          SRC1 + '; rm -f /srv/lab/release.tar.gz; bash /srv/lab/build.sh >/dev/null 2>&1 </dev/null; sha256sum < /srv/lab/release.tar.gz > /tmp/.h1; echo changed > /srv/lab/src/app/a.txt; rm -f /srv/lab/release.tar.gz; bash /srv/lab/build.sh >/dev/null 2>&1 </dev/null; sha256sum < /srv/lab/release.tar.gz > /tmp/.h2; ! cmp -s /tmp/.h1 /tmp/.h2 && [ "$(tar -xzOf /srv/lab/release.tar.gz app/a.txt 2>/dev/null)" = "changed" ]')])
# 2
b.nt('공간을 쓰지 않는 스냅샷 뜨고 설정만 바꾸기',
     '`/srv/lab/data` 를 고치기 전에 `/srv/lab/snap/2026-11-25` 라는 이름으로 **스냅샷**을 뜨려 합니다. `db.dump` 가 커서 파일을 통째로 또 복사하면 디스크가 낭비되니, **내용이 안 바뀐 파일은 디스크 공간을 새로 쓰지 않게** 하세요.\n\n그다음 `data/conf/app.conf` 의 `mode=prod` 를 `mode=maint` 로 바꾸세요. 스냅샷 안의 `app.conf` 는 **옛 값(`mode=prod`) 그대로** 남아 있어야 하고, 나머지 파일의 내용은 그대로여야 합니다.',
     '`cp` 에는 복사 대신 같은 파일을 가리키는 링크를 만들며 폴더를 재귀로 따라가는 옵션이 있습니다. 스냅샷 뒤에 파일을 고칠 때는 "같은 파일을 제자리에서 고치는지, 새 파일로 바꿔치기하는지"에 따라 스냅샷도 따라 바뀔 수 있습니다. `ls -li` 의 inode 번호로 확인하세요.',
     "cp -al /srv/lab/data /srv/lab/snap/2026-11-25\nsed -i 's/^mode=prod$/mode=maint/' /srv/lab/data/conf/app.conf\nls -li /srv/lab/data/db.dump /srv/lab/snap/2026-11-25/db.dump\ncat /srv/lab/snap/2026-11-25/conf/app.conf /srv/lab/data/conf/app.conf\n\n# cp -al 은 -a(속성 보존·재귀)에 -l(복사 대신 하드 링크)을 더한 것이라 폴더 구조만 새로 만들고 파일은 같은 inode 를 가리킨다. sed -i 는 새 파일을 만들어 바꿔치기해서 링크가 끊기고 스냅샷은 옛 내용을 지킨다. echo 'mode=maint' > app.conf 처럼 제자리에서 덮어쓰면 같은 inode 라 스냅샷까지 바뀐다",
     SETUP2,
     [chk('스냅샷에 파일이 모두 있다', 'cd /srv/lab/snap/2026-11-25 2>/dev/null && find . -type f | sort > /tmp/.f2 && printf "./conf/app.conf\\n./conf/net.conf\\n./db.dump\\n./logs/app.log\\n" | cmp -s - /tmp/.f2'),
      chk('바뀌지 않은 파일은 같은 파일(같은 inode)을 가리킨다', 'for f in db.dump conf/net.conf logs/app.log; do [ "$(stat -c %i /srv/lab/snap/2026-11-25/$f)" = "$(stat -c %i /srv/lab/data/$f)" ] || exit 1; done'),
      chk('실제 설정은 바뀌고 스냅샷은 옛 값이다', '[ "$(cat /srv/lab/data/conf/app.conf)" = "mode=maint" ] && [ "$(cat /srv/lab/snap/2026-11-25/conf/app.conf)" = "mode=prod" ]'),
      chk('나머지 내용은 그대로다', '[ "$(stat -c %s /srv/lab/data/db.dump)" = 20000 ] && [ "$(cat /srv/lab/data/conf/net.conf)" = "port=8080" ] && [ "$(cat /srv/lab/data/logs/app.log)" = "line1" ] && [ ! -L /srv/lab/snap/2026-11-25 ]')])
# 3
b.nt('필수 설정이 빠진 파일을 모두 찾는 스크립트',
     '`/srv/lab/conf.d` 의 설정 파일들 중 **`timeout=` 으로 시작하는 줄이 하나도 없는** 파일을 찾아야 합니다. (줄의 맨 앞에서 시작해야 하므로 `# timeout=30` 같은 주석이나 `mytimeout=5` 는 없는 것으로 칩니다.)\n\n폴더를 인자로 받아, 하위 폴더까지 뒤져 **`.conf` 로 끝나는 파일 중** 해당 줄이 없는 파일의 경로를 한 줄에 하나씩 출력하는 스크립트 `/srv/lab/nokey.sh` 를 만드세요 (`bash /srv/lab/nokey.sh 폴더`). `.conf.bak` 나 `.txt` 는 대상이 아닙니다. 채점은 다른 폴더(공백이 든 파일 이름 포함)로도 실행합니다.',
     '`grep` 은 맞는 줄이 있는 파일의 이름을 보여 주는 옵션과, 그 반대로 맞는 줄이 하나도 없는 파일의 이름을 보여 주는 옵션이 따로 있습니다. 폴더를 재귀로 돌면서 파일 이름 패턴으로 대상을 좁히는 옵션도 있습니다.',
     "cat > /srv/lab/nokey.sh <<'EOF'\ngrep -rL --include='*.conf' '^timeout=' \"$1\"\nEOF\nbash /srv/lab/nokey.sh /srv/lab/conf.d\n\n# -L 은 -l 의 반대(맞는 줄이 없는 파일 이름), -r 은 재귀, --include 는 이름 패턴으로 대상 제한. ^ 로 줄 맨 앞을 못 박아서 '# timeout=' 과 'mytimeout=' 이 빠진다. for f in $(find ...) 로 돌면 공백이 든 이름이 쪼개진다",
     SETUP3,
     [chk('스크립트가 있다', '[ -s /srv/lab/nokey.sh ]'),
      chk('주어진 폴더에서 필수 줄이 없는 .conf 만 나온다', 'bash /srv/lab/nokey.sh /srv/lab/conf.d 2>/dev/null </dev/null | sed "s#^/srv/lab/conf.d/##; s#^[.]/##" | LC_ALL=C sort > /tmp/.o3; printf "b.conf\\nc.conf\\nd.conf\\nsub/f.conf\\n" | cmp -s - /tmp/.o3'),
      chk('다른 폴더(공백이 든 이름, 깊은 폴더)에서도 맞는다',
          'rm -rf /tmp/.cd3; mkdir -p /tmp/.cd3/z/deep; cd /tmp/.cd3; printf "timeout=5\\n" > x.conf; printf "#timeout=5\\nname=y\\n" > y.conf; printf "name=w\\n" > z/deep/w.conf; printf "timeout=1\\nname=ok\\n" > z/deep/ok.conf; printf "name=s\\n" > "z/my app.conf"; printf "name\\n" > z/skip.log; '
          'bash /srv/lab/nokey.sh /tmp/.cd3 2>/dev/null </dev/null | sed "s#^/tmp/.cd3/##; s#^[.]/##" | LC_ALL=C sort > /tmp/.o3b; printf "y.conf\\nz/deep/w.conf\\nz/my app.conf\\n" | cmp -s - /tmp/.o3b')])
# 4
b.nt('회원 목록에 없는 번호로 들어온 주문 찾기',
     '`/srv/lab/members.txt`(`회원번호 이름`)와 `/srv/lab/orders.txt`(`주문번호 회원번호 금액`)가 있습니다. 두 파일 모두 **정렬되어 있지 않고**, 주문 파일에서 회원번호는 **둘째 칸**입니다.\n\n회원 목록에 **없는** 회원번호로 들어온 주문 줄을 출력하는 스크립트 `/srv/lab/orphans.sh` 를 만드세요 (`bash /srv/lab/orphans.sh 회원파일 주문파일`). 출력에는 해당 주문의 주문번호가 한 줄에 하나씩 들어 있어야 합니다 (칸 순서나 정렬 방식은 자유). `m02` 는 `m002` 와 다른 번호입니다. 채점은 다른 파일로도 실행합니다.',
     '두 파일을 공통 칸으로 맞붙이는 `join` 에는 짝이 없는 줄만 보여 주는 옵션이 있습니다. 어느 파일의 몇 번째 칸이 키인지 알려 주는 옵션도 필요합니다. `join` 은 두 입력이 키 기준으로 정렬되어 있어야 하니, 정렬한 사본을 임시 파일에 만들어 쓰세요.',
     "cat > /srv/lab/orphans.sh <<'EOF'\nt=$(mktemp -d)\nsort -k1,1 \"$1\" > $t/m\nsort -k2,2 \"$2\" > $t/o\njoin -v 2 -1 1 -2 2 $t/m $t/o\nrm -rf $t\nEOF\nbash /srv/lab/orphans.sh /srv/lab/members.txt /srv/lab/orders.txt\n\n# join -v 2 는 2번 파일(주문)에서 짝이 없는 줄만, -1 1 -2 2 는 1번 파일은 1칸·2번 파일은 2칸이 키. 출력은 키(회원번호)가 맨 앞으로 나온다. 정렬 기준과 join 의 기준(키 칸)이 같아야 하므로 sort -k2,2 로 맞춘다. 정렬 없이 쓰면 짝이 있는 줄을 없다고 하거나 경고가 난다",
     SETUP4,
     [chk('스크립트가 있다', '[ -s /srv/lab/orphans.sh ]'),
      chk('주어진 파일에서 짝 없는 주문만 나온다', 'bash /srv/lab/orphans.sh /srv/lab/members.txt /srv/lab/orders.txt 2>/dev/null </dev/null > /tmp/.o4; grep -o "ORD-[0-9]*" /tmp/.o4 | sort > /tmp/.n4; printf "ORD-2\\nORD-4\\nORD-6\\nORD-7\\n" | cmp -s - /tmp/.n4 && [ "$(wc -l < /tmp/.o4)" -eq 4 ]'),
      chk('다른 파일로도 맞는다', 'printf "x9 a\\nx1 b\\nx10 c\\n" > /tmp/.m4; printf "ORD-11 x1 5\\nORD-12 x2 5\\nORD-13 x10 5\\nORD-14 x9 1\\nORD-15 x11 1\\nORD-16 x1 7\\n" > /tmp/.r4; bash /srv/lab/orphans.sh /tmp/.m4 /tmp/.r4 2>/dev/null </dev/null > /tmp/.o4b; grep -o "ORD-[0-9]*" /tmp/.o4b | sort > /tmp/.n4b; printf "ORD-12\\nORD-15\\n" | cmp -s - /tmp/.n4b && [ "$(wc -l < /tmp/.o4b)" -eq 2 ]'),
      chk('원본 파일은 그대로다', '[ "$(wc -l < /srv/lab/members.txt)" -eq 6 ] && [ "$(head -n 1 /srv/lab/members.txt)" = "m004 kim" ] && [ "$(head -n 1 /srv/lab/orders.txt)" = "ORD-1 m001 1200" ]')])
# 5
b.nt('추가·삭제된 파일까지 담긴 폴더 패치로 운영을 올리기',
     '`/srv/lab/v1` 은 지금 운영 중인 버전이고 `/srv/lab/prod` 는 그 복사본, `/srv/lab/v2` 는 새 버전입니다. 두 버전 사이에는 **고쳐진 파일, 새로 생긴 파일, 사라진 파일**이 섞여 있습니다.\n\n1. v1 과 v2 의 모든 차이를 담은 패치 `/srv/lab/upgrade.patch` 를 만드세요. 운영 폴더에서 폴더 이름 한 단계를 떼고 적용하는 방식(`patch -p1`)으로 쓸 수 있는 모양이어야 합니다.\n2. 이 패치를 `/srv/lab/prod` 에 적용해서 `prod` 가 `v2` 와 같아지게 하세요.\n\n`v1`, `v2` 는 건드리지 마세요. 채점은 패치를 v1 의 새 복사본에도 적용해 봅니다.',
     '`diff` 에는 폴더를 재귀로 비교하는 옵션과 "없는 쪽 파일은 빈 파일로 보고" 새로 생긴 파일의 내용도 패치에 넣는 옵션이 있습니다. 두 폴더를 같은 위치에서 가리키면 패치에 `v1/...`, `v2/...` 접두어가 붙습니다. 적용은 대상 폴더를 지정해서 하세요.',
     "cd /srv/lab\ndiff -ruN v1 v2 > upgrade.patch\npatch -p1 -d /srv/lab/prod < upgrade.patch\ndiff -r v2 prod && echo same\n\n# -r 재귀, -u 읽기 쉬운 unified 형식, -N 없는 파일을 빈 파일로 취급(그래서 새 파일 내용이 들어가고, 사라진 파일은 삭제로 적용된다). -p1 은 v1/·v2/ 접두어 한 칸을 뗀다. -N 이 없으면 'Only in v2: ...' 로 새 파일이 패치에서 빠진다",
     SETUP5,
     [chk('v1, v2 는 그대로다', '[ "$(cat /srv/lab/v1/conf/old.conf)" = "legacy=1" ] && [ ! -e /srv/lab/v1/conf/extra.conf ] && [ "$(cat /srv/lab/v2/conf/extra.conf)" = "cache=on" ] && [ ! -e /srv/lab/v2/conf/old.conf ] && [ "$(cat /srv/lab/v1/conf/app.conf | tail -n 1)" = "workers=2" ]'),
      chk('패치를 v1 새 복사본에 적용하면 v2 와 같아진다', '[ -s /srv/lab/upgrade.patch ] && rm -rf /tmp/.p5 && cp -a /srv/lab/v1 /tmp/.p5 && patch -s -p1 -d /tmp/.p5 < /srv/lab/upgrade.patch >/dev/null 2>&1 && diff -r /srv/lab/v2 /tmp/.p5 >/dev/null 2>&1'),
      chk('운영 폴더가 v2 와 같아졌다', 'diff -r /srv/lab/v2 /srv/lab/prod >/dev/null 2>&1 && [ -x /srv/lab/prod/bin/run.sh ]'),
      chk('.orig, .rej 찌꺼기가 없다', '[ -z "$(find /srv/lab -name "*.orig" -o -name "*.rej")" ]')])
# 6
b.nt('아무 말 없이 죽는 카운터 스크립트 고치기',
     '`bash /srv/lab/count.sh /srv/lab/app.log` 를 실행하면 줄 수와 `ERROR` 가 든 줄 수를 `lines=6 errors=2` 처럼 출력해야 하는데, 아무 출력도 없이 끝납니다. (`echo $?` 로 보면 종료 코드가 1 입니다.)\n\n스크립트를 고쳐서 제대로 출력하게 하세요. 단, 맨 위의 **`set -e` 는 그대로 두어** 앞으로도 명령이 실패하면 스크립트가 멈추게 해야 합니다. 채점은 다른 로그 파일과 빈 파일로도 실행합니다.',
     '`set -x` 로 어디까지 가서 멈추는지 따라가 보세요. `((...))` 는 계산 결과가 0 이면 "실패"를 뜻하는 종료 코드를 돌려줍니다. 1씩 올리는 식은 처음(값이 0일 때)에 어떻게 되는지 생각해 보세요. 계산을 명령이 아니라 값으로 쓰는 방법도 있습니다.',
     "sed -i 's/^    \\*ERROR\\*) ((errors++));;/    *ERROR*) errors=$((errors+1));;/; s/^  ((files++))$/  files=$((files+1))/' /srv/lab/count.sh\nbash /srv/lab/count.sh /srv/lab/app.log\nbash /srv/lab/count.sh /srv/lab/clean.log\n\n# ((files++)) 는 증가 전의 값(0)을 식의 결과로 삼아 0 이면 종료 코드 1 이라, set -e 가 첫 반복에서 스크립트를 죽인다. files=$((files+1)) 은 대입이라 항상 성공이다. ((++files)) (증가 뒤 값 1) 나 ((files++)) || true 도 된다",
     SETUP6,
     [chk('스크립트가 있다', '[ -s /srv/lab/count.sh ]'),
      chk('주어진 로그에서 숫자가 맞게 나온다', 'bash /srv/lab/count.sh /srv/lab/app.log > /tmp/.o6 2>/dev/null </dev/null; [ "$(cat /tmp/.o6)" = "lines=6 errors=2" ]'),
      chk('에러가 없는 로그와 빈 파일에서도 맞는다', 'bash /srv/lab/count.sh /srv/lab/clean.log > /tmp/.o6a 2>/dev/null </dev/null; : > /tmp/.e6; bash /srv/lab/count.sh /tmp/.e6 > /tmp/.o6b 2>/dev/null </dev/null; [ "$(cat /tmp/.o6a)" = "lines=3 errors=0" ] && [ "$(cat /tmp/.o6b)" = "lines=0 errors=0" ]'),
      chk('set -e 는 그대로 살아 있다', 'grep -Eq "^set -[a-zA-Z]*e|errexit" /srv/lab/count.sh || exit 1; grep -q "^done < " /srv/lab/count.sh || exit 1; sed "s/^done < /false\\ndone < /" /srv/lab/count.sh > /tmp/.c6.sh; rm -f /tmp/.o6c; bash /tmp/.c6.sh /srv/lab/clean.log > /tmp/.o6c 2>/dev/null </dev/null; rc=$?; [ "$rc" -ne 0 ] && [ -f /tmp/.o6c ] && ! grep -q "lines=" /tmp/.o6c')])
# 7
b.nt('링크로 불려도 자기 설정을 찾는 스크립트',
     '`/srv/lab/app/bin/tool.sh` 는 자기 폴더 옆의 `../conf/tool.conf` 를 읽어 `hello from app` 을 출력하는 스크립트입니다. 직접 실행하면 되는데, `/srv/lab/bin/tool` (이 스크립트를 가리키는 심볼릭 링크)로 부르면 설정을 못 찾아 ` from app` 만 나옵니다.\n\n스크립트를 고쳐서 **어디에서 어떤 링크로 불러도**(링크의 링크도) 자기 **진짜 위치** 기준으로 설정을 찾게 하세요. 앱 폴더를 통째로 다른 곳에 복사해 두면 그 복사본이 **자기 옆의 설정**을 읽어야 하므로 `/srv/lab/app` 같은 절대 경로를 코드에 적어서는 안 됩니다.',
     '`$0` 은 사용자가 부른 이름(링크 이름일 수 있음)입니다. 링크가 몇 겹이든 끝까지 따라가 진짜 파일의 경로를 알려 주는 명령이 있습니다(`readlink`, `realpath` 의 옵션). 진짜 경로를 구한 뒤 그 폴더를 `dirname` 으로 얻으세요.',
     "sed -i 's|^here=.*|here=$(dirname \"$(readlink -f \"$0\")\")|' /srv/lab/app/bin/tool.sh\ncd /tmp && /srv/lab/bin/tool\n\n# readlink -f 는 링크를 끝까지(여러 겹이어도) 풀어 절대 경로를 준다. realpath 도 같다. readlink 만 쓰면 한 겹만 풀려 링크의 링크에서 틀리고, 상대 링크는 링크 폴더 기준으로 다시 풀어야 한다",
     SETUP8,
     [chk('스크립트가 실행 가능하다', '[ -x /srv/lab/app/bin/tool.sh ]'),
      chk('다른 폴더에서 링크로 불러도 된다', 'cd /tmp && /srv/lab/bin/tool > /tmp/.o8 2>/dev/null </dev/null; [ "$(cat /tmp/.o8)" = "hello from app" ]'),
      chk('링크의 링크로 불러도 된다', 'rm -rf /tmp/.l8; mkdir -p /tmp/.l8; ln -s /srv/lab/bin/tool /tmp/.l8/t2; cd / && /tmp/.l8/t2 > /tmp/.o8b 2>/dev/null </dev/null; [ "$(cat /tmp/.o8b)" = "hello from app" ]'),
      chk('통째로 옮긴 복사본은 자기 옆의 설정을 읽는다', 'rm -rf /tmp/.app8; mkdir -p /tmp/.l8; cp -a /srv/lab/app /tmp/.app8; echo greeting=bonjour > /tmp/.app8/conf/tool.conf; ln -sf /tmp/.app8/bin/tool.sh /tmp/.l8/t3; cd / && /tmp/.app8/bin/tool.sh > /tmp/.o8c 2>/dev/null </dev/null; /tmp/.l8/t3 > /tmp/.o8d 2>/dev/null </dev/null; [ "$(cat /tmp/.o8c)" = "bonjour from app" ] && [ "$(cat /tmp/.o8d)" = "bonjour from app" ]')])
# 9
b.choice('타임스탬프만 다른 연속 로그를 합쳐 세기', '로그 줄이 `Nov 25 10:00:01 app: retry failed` 처럼 앞의 세 칸(월 일 시각)만 다르고 뒤는 같은 줄로 연달아 반복됩니다. "같은 메시지가 연속으로 몇 번 나왔는지"를 줄 앞에 횟수를 붙여 합치려면 어떻게 할까요?',
         '`uniq` 가 비교를 시작할 위치를 정하는 옵션이 있습니다.',
         ['uniq -c -f 3 로 앞 세 칸은 건너뛴다', 'uniq -c 만 그대로 파이프에 붙여 쓴다', 'sort 로 먼저 정렬한 뒤 uniq -c 로 센다', 'uniq -d 로 중복된 줄만 골라서 본다'], 0,
         'uniq -f N 은 앞의 N 칸(공백으로 나뉜 필드)을 비교에서 건너뜁니다. 이 로그는 시각이 달라서 그냥 uniq -c 로는 한 줄도 합쳐지지 않습니다. sort 를 하면 연속이라는 순서 정보가 사라지고, -d 는 합치지 않고 중복된 줄을 한 번씩 보여 줄 뿐 횟수는 없습니다. 합쳐서 보여 주는 줄은 첫 줄(첫 시각)입니다.')
# 10
b.fill('짝이 없는 줄만 보기', '두 파일을 첫 칸 기준으로 맞붙이는 `join` 에서, **두 번째 파일에서 짝이 없는 줄만** 보려고 합니다. 빈칸을 채우세요.', '4번 실습에서 쓴 옵션입니다.',
       'join -{0} 2 -1 1 -2 2 members.sorted orders.sorted', ['v', 'a', 'o', 't', 'e'], [0],
       '-v 2 는 2번 파일에서 짝이 없는 줄만 보여 줍니다. -a 2 는 짝이 있는 줄까지 함께 보여 주면서 짝 없는 줄도 넣어 주고, -o 는 출력 칸 순서, -t 는 구분자, -e 는 빈 칸을 채울 글자를 정합니다. join 은 두 입력이 키 기준으로 정렬되어 있어야 합니다.')
# 11
b.order('스냅샷을 뜨고 안전하게 설정 바꾸기', '운영 폴더를 고치기 전에 **먼저 하드 링크 스냅샷을 뜨고**, 새 설정은 **임시 파일에 먼저 만든 뒤** 이름을 바꿔치기해 적용하고, **마지막으로** 스냅샷과 비교해 바뀐 것만 나오는지 확인하려 합니다. 이 순서대로 놓으세요.', '스냅샷과 임시 파일 중 어느 쪽이 먼저일까요?',
        ['mv conf/app.conf.new conf/app.conf 로 새 파일을 제자리에 바꿔치기한다', 'cp -al data snap/2026-11-25 로 하드 링크 스냅샷을 뜬다', 'sed 로 고친 내용을 conf/app.conf.new 에 쓴다', 'diff -r snap/2026-11-25 data 로 바뀐 것만 나오는지 확인한다'], [1, 2, 0, 3],
        '스냅샷은 링크만 만들기 때문에 고치기 전에 떠야 합니다. 새 내용은 임시 파일에 만든 뒤 mv 로 바꿔치기해야 새 inode 가 되어 스냅샷의 옛 파일이 그대로 남습니다 (제자리에서 덮어쓰면 스냅샷까지 바뀝니다). 마지막 diff -r 로 의도한 파일만 다른지 확인합니다.')

if __name__ == '__main__':
    preview(b)
