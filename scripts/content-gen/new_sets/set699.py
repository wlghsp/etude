import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 699: 단원 54(텍스트·파일 도구 심화)의 다섯 번째 짝 실습. 퀴즈에서 글로만 본 tar·zip·diff·realpath·split·iconv 를 "운영 스크립트가 실제로 부딪히는 상황"으로 해 본다.
# 비교한 기존 세트 (리눅스 terminal 전체 + 형제 세트 641~697 파일의 과제·퀴즈 제목):
#  - 338(tar czf/xzf/--exclude), 648(증분 tar·mktemp·comm), 659(zip -x 로 만들기·패치 왕복·sort -V), 676(--exclude-from·--transform·-tv·--strip-components·ln -r),
#    691(재현 가능한 tar.gz·cp -al·grep -L·join -v·diff -ruN·set -e·readlink -f), 660(diff -rq 로 바뀐 파일), 688(권한만 바뀐 파일), 643(split 바이트 나눴다 합치기),
#    650(tar -xO 한 파일 복구·current 링크 바꾸기), 669(BOM·CRLF·바이트 수), 677(rm 안전 스크립트), 193/277(realpath·readlink -f 퀴즈), 285/274(split 퀴즈), 655/659/664(.rej 수습 — 이번엔 제외)와 겹치지 않게 골랐다.
#  1) 링크 너머의 실제 파일까지 담아 보내는 묶음: 650 은 current 링크를 바꾸는 쪽, 338·676 은 일반 묶기. 여기는 링크가 든 폴더를 받는 쪽 서버에 없는 경로까지 풀어 담아야 한다(tar -h).
#  2) 표시 파일이 든 폴더를 통째로 건너뛰는 백업: 338·676 의 --exclude(이름 패턴)와 달리, 어떤 이름의 폴더인지 모르는 트리에서 표시 파일(.nobackup)만 보고 판단한다(--exclude-tag-all).
#  3) 생성 시각 주석·공백만 다른 파일을 가리는 폴더 비교: 660 의 diff -rq(전부 다른 파일)·688(권한)과 달리 diff -w -B -I 로 "의미 있는 변경만" 남긴다.
#  4) 업로드 이름이 기준 폴더 밖으로 나가는지 판정: 193 의 realpath/readlink -f 퀴즈는 링크 풀기만. 여기는 없는 경로(-m), .. 접근, 폴더 안 심볼릭 링크 탈출, 이름이 비슷한 이웃 폴더를 막는 경로 가두기다.
#  5) 머리글을 매 조각에 붙여 나누기: 643 은 바이트로 나눠 합치기, 285 는 퀴즈, 690 은 awk 로 호스트별 분리. 여기는 줄 수로 나누되 조각마다 머리글을 붙이고 번호는 01 부터다.
#  6) EUC-KR CSV 를 UTF-8 로 바꾸되 이미 UTF-8 인 것은 그대로: 669 의 BOM·CRLF·글자 수는 이미 UTF-8 안에서의 이야기라 문자 인코딩 변환(iconv)은 새 것이다.
#  7) 비밀 파일이 든 zip 을 고쳐 만들기: 659 의 zip -x 는 새로 만들기. 여기는 이미 만든 zip 을 -d/-u/-FS 로 고치며, 갱신하면 뺀 비밀이 다시 들어가는 함정이 있다.
#  퀴즈 3개(--exclude-tag 의 남는 것, diff -I, iconv 변환 순서)는 카테고리 전체 퀴즈와 겹치지 않는 주제다. EUC-KR 변환 과제(6)는 형제 세트 698·700 이 같은 주제를 내려놓아 이 세트가 유일하게 맡는다.
# 학습자는 root (etude-linux, Ubuntu 22.04, GNU tar 1.34, coreutils 8.32). 체크는 결과를 파일로 받고, 상태를 건드리면 되돌린다. 임시 파일은 /tmp/.x 처럼 점으로 시작한다.

CLEAN = "rm -rf /srv/lab /tmp/.[a-z]*; mkdir -p /srv/lab"

SETUP1 = CLEAN + """
mkdir -p /srv/lab/deploy/releases/v2/bin /srv/lab/deploy/releases/v3/bin /srv/lab/deploy/releases/v3/lib /srv/lab/shared/conf
printf 'echo old\\n' > /srv/lab/deploy/releases/v2/bin/run.sh
printf 'echo v3\\n' > /srv/lab/deploy/releases/v3/bin/run.sh
chmod 755 /srv/lab/deploy/releases/v3/bin/run.sh
printf 'core=3\\n' > /srv/lab/deploy/releases/v3/lib/core.txt
printf 'mode: prod\\n' > /srv/lab/shared/conf/app.yml
printf 'pool: 5\\n' > /srv/lab/shared/conf/db.yml
ln -s /srv/lab/shared/conf /srv/lab/deploy/releases/v3/config
ln -s releases/v3 /srv/lab/deploy/current"""

# 2: 같은 모양의 트리를 체크에서 다시 만들 때 쓴다
TREE2A = ("rm -rf /srv/lab/data; mkdir -p /srv/lab/data/app/cache /srv/lab/data/media/thumbs /srv/lab/data/media/orig /srv/lab/data/nobackup /srv/lab/data/docs /srv/lab/data/tmp-build/deep; "
          "cd /srv/lab/data; echo m > app/main.txt; echo x > app/cache/x.tmp; : > app/cache/.nobackup; echo t > media/thumbs/t1.jpg; : > media/thumbs/.nobackup; echo o > media/orig/o1.jpg; "
          "echo k > nobackup/keep.txt; echo r > docs/readme.txt; echo n > docs/notes.nobackup.txt; echo y > tmp-build/deep/y.o; : > tmp-build/.nobackup")
SETUP2 = CLEAN + "; " + TREE2A
TREE2B = ("rm -rf /tmp/.b2; mkdir -p '/tmp/.b2/my files/x y' '/tmp/.b2/my files/big' '/tmp/.b2/my files/big2/sub' '/tmp/.b2/my files/k'; cd '/tmp/.b2/my files'; "
          "echo a > a.txt; echo z > 'x y/z.txt'; echo v > big/v.bin; : > big/.nobackup; echo s > big2/sub/s.bin; : > big2/sub/.nobackup; echo n > k/n.txt")

SETUP3 = CLEAN + """
mkdir -p /srv/lab/old/conf /srv/lab/old/sub/deep /srv/lab/new/conf /srv/lab/new/sub/deep
cd /srv/lab
printf '# generated at 2026-11-01 10:00\\nport=80\\nname=a\\n' > old/conf/a.conf
printf '# generated at 2026-11-20 08:30\\nport=80\\nname=a\\n' > new/conf/a.conf
printf 'port=80\\n\\tworkers = 4\\nname=b\\n' > old/conf/b.conf
printf 'port=80\\n    workers = 4\\n\\nname=b\\n' > new/conf/b.conf
printf 'mode=prod\\nlevel=info\\n' > old/conf/c.conf
printf 'mode=prod\\nlevel=debug\\n' > new/conf/c.conf
printf 'Port=80\\n' > old/conf/g.conf
printf 'port=80\\n' > new/conf/g.conf
printf 'keep=1\\n' > old/conf/h.conf
printf 'keep=1\\n' > new/conf/h.conf
printf '# generated at 2026-11-01 10:00\\nkey=1\\n' > old/sub/deep/d.ini
printf '# generated at 2026-11-20 08:30\\nkey=2\\n' > new/sub/deep/d.ini
printf 'gone\\n' > old/sub/e.txt
printf 'fresh\\n' > new/sub/f.txt"""

SETUP4 = CLEAN + """
mkdir -p /srv/lab/up/docs /srv/lab/up-old /srv/lab/outside
ln -s /srv/lab/outside /srv/lab/up/shortcut
ln -s docs /srv/lab/up/self
ln -s ../up-old /srv/lab/up/inlink
ln -s /srv/lab/nowhere/q /srv/lab/up/dangle"""

SETUP5 = CLEAN + """
printf 'id,item,qty\\n' > /srv/lab/orders.csv
for i in 1 2 3 4 5 6 7 8 9 10; do printf '%s,item%s,%s\\n' $i $i $((i*3)) >> /srv/lab/orders.csv; done"""

SETUP6 = CLEAN + """
mkdir -p /srv/lab/legacy
cd /srv/lab/legacy
printf '이름,도시\\n김철수,서울\\n홍길동,부산\\n' | iconv -f UTF-8 -t EUC-KR > members.csv
printf '지점,담당\\n강남,이영희\\n' > branch.csv
printf 'id,code\\n1,a\\n' > codes.csv
printf '메모\\n' | iconv -f UTF-8 -t EUC-KR > note.txt"""

SETUP7 = CLEAN + """
mkdir -p /srv/lab/site/config
cd /srv/lab
echo 'old index' > site/index.html
echo 'about us' > site/about.html
echo 'KEY=1' > site/.env
echo 'secret' > site/config/secrets.txt
echo 'port=80' > site/config/site.conf
touch -d '2026-11-01 09:00:00' site/index.html site/about.html site/.env site/config/secrets.txt site/config/site.conf site/config site
zip -qr site.zip site
echo 'new index' > site/index.html
echo 'news' > site/news.html
rm site/about.html"""

b = SetBuilder(699, '텍스트·파일 도구 심화 손연습 4: 링크를 풀어 묶기, 표시 폴더 건너뛰기, 서식만 다른 파일 가리기, 경로 가두기, 머리글 붙여 나누기, 인코딩 바꾸기, zip 고쳐 만들기',
               '앞 단원에서 한 줄씩 읽어 본 도구를 운영 스크립트가 실제로 부딪히는 상황에서 씁니다. 링크가 든 배포 폴더를 받는 서버에서도 풀리게 묶기, .nobackup 표시가 있는 폴더만 건너뛰는 백업, 생성 시각 주석과 공백만 다른 파일을 빼고 비교하기, 업로드 이름이 기준 폴더를 벗어나는지 막기, 머리글을 붙여 CSV 나누기, EUC-KR 파일을 UTF-8 로 바꾸기, 비밀 파일이 든 zip 을 고쳐 만들기를 해 봅니다.',
               'linux', '리눅스', 54, 90, '🧪',
               [{"title": "tar(1)", "url": "https://man7.org/linux/man-pages/man1/tar.1.html"},
                {"title": "diff(1)", "url": "https://man7.org/linux/man-pages/man1/diff.1.html"},
                {"title": "realpath(1)", "url": "https://man7.org/linux/man-pages/man1/realpath.1.html"},
                {"title": "split(1)", "url": "https://man7.org/linux/man-pages/man1/split.1.html"},
                {"title": "iconv(1)", "url": "https://man7.org/linux/man-pages/man1/iconv.1.html"},
                {"title": "zip(1)", "url": "https://man7.org/linux/man-pages/man1/zip.1.html"}], 699)

# 1
b.nt('링크 너머의 실제 파일까지 담아 보내는 묶음',
     '`/srv/lab/deploy/current` 는 `releases/v3` 를 가리키는 링크이고, 그 안의 `config` 도 `/srv/lab/shared/conf` 를 가리키는 링크입니다. 이 상태로 묶어 다른 서버에 풀면 링크만 있고 가리키는 곳이 없어 깨집니다 (받는 서버에는 `/srv/lab/shared` 가 없습니다).\n\n`/srv/lab/deploy` 로 이동하지 않고도 어디서든 `bash /srv/lab/pack.sh` 로 `/srv/lab/current-pack.tar.gz` 를 만드는 스크립트 `/srv/lab/pack.sh` 를 작성하세요. 묶음 안의 경로는 `current/` 로 시작하고, **링크가 하나도 없이 실제 파일과 폴더만** 들어 있어야 합니다. 옛 릴리스(`v2`)는 들어가면 안 됩니다. 채점은 `shared` 의 설정을 바꾼 뒤 다시 실행해 묶음에 반영되는지도 봅니다.',
     '`tar` 에는 링크를 만났을 때 링크 자체가 아니라 링크가 가리키는 파일·폴더를 담게 하는 옵션이 있습니다(`man tar` 에서 symlink 로 찾아 보세요). 묶은 뒤에는 `tar -tvf` 로 맨 앞 글자(`l` 은 링크)를 확인하세요.',
     "cat > /srv/lab/pack.sh <<'EOF'\ntar -h -C /srv/lab/deploy -czf /srv/lab/current-pack.tar.gz current\nEOF\nbash /srv/lab/pack.sh\ntar -tvzf /srv/lab/current-pack.tar.gz\n\n# -h(--dereference)는 링크를 링크로 담지 않고 가리키는 내용을 담는다. -C 로 위치를 고정해서 어디서 실행해도 같은 이름(current/...)이 나온다. 이 묶음은 링크 안의 내용을 복사해 담는 것이라 shared 가 바뀌면 다음 묶음에 반영된다",
     SETUP1,
     [chk('스크립트가 있다', '[ -s /srv/lab/pack.sh ]'),
      chk('묶음 안에 current 아래의 파일·폴더만 정확히 들어 있다',
          'rm -f /srv/lab/current-pack.tar.gz; cd /tmp && bash /srv/lab/pack.sh >/dev/null 2>&1 </dev/null; tar -tzf /srv/lab/current-pack.tar.gz 2>/dev/null | sed "s#/\\$##" | LC_ALL=C sort > /tmp/.l1; '
          'printf "current\\ncurrent/bin\\ncurrent/bin/run.sh\\ncurrent/config\\ncurrent/config/app.yml\\ncurrent/config/db.yml\\ncurrent/lib\\ncurrent/lib/core.txt\\n" | cmp -s - /tmp/.l1'),
      chk('묶음 안에 링크가 하나도 없고 실행 권한은 남는다',
          'tar -tvzf /srv/lab/current-pack.tar.gz > /tmp/.v1 2>/dev/null; [ -s /tmp/.v1 ] && ! grep -q "^[lh]" /tmp/.v1 && grep -q "^-rwxr-xr-x .* current/bin/run.sh$" /tmp/.v1'),
      chk('shared 의 설정을 바꾸고 다시 만들면 새 내용이 담긴다',
          'echo "mode: changed" > /srv/lab/shared/conf/app.yml; rm -f /srv/lab/current-pack.tar.gz; cd / && bash /srv/lab/pack.sh >/dev/null 2>&1 </dev/null; X=$(tar -xzOf /srv/lab/current-pack.tar.gz current/config/app.yml 2>/dev/null); echo "mode: prod" > /srv/lab/shared/conf/app.yml; [ "$X" = "mode: changed" ]')])
# 2
b.nt('표시 파일이 든 폴더만 통째로 건너뛰는 백업',
     '백업 대상 폴더에는 다시 만들 수 있는 캐시·빌드 결과 폴더가 여기저기 섞여 있고, 그런 폴더에는 **`.nobackup` 이라는 빈 파일**이 들어 있습니다. 폴더 이름은 제각각이라 이름으로는 가릴 수 없습니다.\n\n`bash /srv/lab/backup.sh 원본폴더 결과파일.tar.gz` (원본 폴더는 `/srv/lab/data`)로 원본 폴더를 묶는 스크립트 `/srv/lab/backup.sh` 를 만드세요. 묶음 안의 경로는 원본 폴더의 **이름**으로 시작해야 하고, `.nobackup` 이 든 폴더는 **그 안의 모든 것과 폴더 자체, 표시 파일까지 묶음에 없어야** 합니다 (더 깊은 곳에 표시가 있어도 같습니다). 이름만 비슷한 폴더·파일(`nobackup` 폴더, `notes.nobackup.txt`)은 표시가 아니므로 묶습니다. 원본은 그대로 두세요. 채점은 모양이 다른 폴더(이름에 공백 포함)로도 실행합니다.',
     '`tar` 에는 "어떤 이름의 파일이 들어 있는 폴더"를 보고 건너뛰는 종류의 제외 옵션이 있습니다. 같은 계열 옵션이 몇 가지 있고 "폴더 자체와 표시 파일을 남기느냐"가 다르니 `man tar` 의 설명을 읽고 고르세요.',
     "cat > /srv/lab/backup.sh <<'EOF'\ntar --exclude-tag-all=.nobackup -czf \"$2\" -C \"$(dirname \"$1\")\" \"$(basename \"$1\")\"\nEOF\nbash /srv/lab/backup.sh /srv/lab/data /tmp/data.tgz\ntar -tzf /tmp/data.tgz\n\n# --exclude-tag-all=FILE 은 FILE 이 든 폴더를 폴더째 건너뛴다. --exclude-tag 는 폴더와 표시 파일만 남기고 내용만 뺀다. -C 와 basename 으로 묶음 안의 경로를 원본 폴더 이름으로 시작하게 한다",
     SETUP2,
     [chk('스크립트가 있다', '[ -s /srv/lab/backup.sh ]'),
      chk('표시된 폴더만 빠지고 나머지는 묶인다',
          TREE2A + '; rm -f /tmp/.o2.tgz; bash /srv/lab/backup.sh /srv/lab/data /tmp/.o2.tgz >/dev/null 2>&1 </dev/null; tar -tzf /tmp/.o2.tgz 2>/dev/null | sed "s#/\\$##" | LC_ALL=C sort > /tmp/.l2; '
          'printf "data\\ndata/app\\ndata/app/main.txt\\ndata/docs\\ndata/docs/notes.nobackup.txt\\ndata/docs/readme.txt\\ndata/media\\ndata/media/orig\\ndata/media/orig/o1.jpg\\ndata/nobackup\\ndata/nobackup/keep.txt\\n" | cmp -s - /tmp/.l2'),
      chk('다른 모양의 폴더(공백 이름·깊은 표시)에서도 맞는다',
          TREE2B + '; rm -f /tmp/.o2b.tgz; bash /srv/lab/backup.sh "/tmp/.b2/my files" /tmp/.o2b.tgz >/dev/null 2>&1 </dev/null; tar -tzf /tmp/.o2b.tgz 2>/dev/null | sed "s#/\\$##" | LC_ALL=C sort > /tmp/.l2b; '
          'printf "my files\\nmy files/a.txt\\nmy files/big2\\nmy files/k\\nmy files/k/n.txt\\nmy files/x y\\nmy files/x y/z.txt\\n" | LC_ALL=C sort | cmp -s - /tmp/.l2b'),
      chk('원본은 그대로다', '[ -f "/tmp/.b2/my files/big/.nobackup" ] && [ -f "/tmp/.b2/my files/big/v.bin" ] && [ -f /srv/lab/data/app/cache/x.tmp ] && [ -f /srv/lab/data/app/cache/.nobackup ] && [ -f /srv/lab/data/tmp-build/deep/y.o ]')])
# 3
b.nt('생성 시각과 공백만 다른 파일은 빼고 진짜 바뀐 파일 찾기',
     '`/srv/lab/old` 와 `/srv/lab/new` 는 설정 폴더의 이전·이후 모양입니다. 설정 생성기가 맨 윗줄에 `# generated at 날짜 시각` 주석을 매번 새로 쓰고, 들여쓰기가 탭에서 공백으로 바뀌거나 빈 줄이 늘기도 해서 `diff -rq` 로 비교하면 거의 모든 파일이 "다르다"고 나옵니다.\n\n**의미가 바뀐 파일**만 골라 **폴더 기준 상대 경로를 한 줄에 하나씩** 출력하는 스크립트 `/srv/lab/realdiff.sh` 를 만드세요 (`bash /srv/lab/realdiff.sh 옛폴더 새폴더`, 순서는 자유). 맨 앞이 `# generated at` 으로 시작하는 줄의 차이, 공백의 양·종류만 다른 줄(앞에 공백이 생겼거나 칸 사이 공백이 달라진 줄은 같은 줄), 빈 줄만 늘고 준 것은 무시합니다. 한쪽에만 있는 파일은 바뀐 것으로 칩니다. 대소문자가 다르면 바뀐 것입니다. 채점은 다른 폴더로도 실행합니다.',
     '`diff` 에는 공백의 양을 무시하는 옵션, 빈 줄만 달라진 것을 무시하는 옵션, 그리고 정규식에 맞는 줄에서만 일어난 차이를 무시하는 옵션이 있습니다. 파일이 한쪽에 없으면 `diff` 는 오류 코드를 돌려줍니다. 정규식은 줄 맨 앞을 못 박아야 비슷한 다른 줄을 무시하지 않습니다.',
     "cat > /srv/lab/realdiff.sh <<'EOF'\n( cd \"$1\" && find . -type f; cd \"$2\" && find . -type f ) | sed 's#^\\./##' | sort -u | while read -r f; do\n  diff -q -w -B -I '^# generated at' \"$1/$f\" \"$2/$f\" >/dev/null 2>&1 || echo \"$f\"\ndone\nEOF\nbash /srv/lab/realdiff.sh /srv/lab/old /srv/lab/new\n\n# -w 는 공백의 양·종류, -B 는 빈 줄, -I 는 정규식에 맞는 줄만 달라진 변경을 무시한다. 한쪽에 없는 파일은 diff 가 종료 코드 2 를 내므로 || 로 같이 잡힌다. '^# generated at' 처럼 줄 맨 앞을 못 박지 않으면 'generated at' 이 든 다른 줄의 진짜 변경까지 무시한다",
     SETUP3,
     [chk('스크립트가 있다', '[ -s /srv/lab/realdiff.sh ]'),
      chk('주어진 폴더에서 의미가 바뀐 파일만 나온다',
          'bash /srv/lab/realdiff.sh /srv/lab/old /srv/lab/new 2>/dev/null </dev/null | sed "s#^\\./##" | LC_ALL=C sort > /tmp/.o3; printf "conf/c.conf\\nconf/g.conf\\nsub/deep/d.ini\\nsub/e.txt\\nsub/f.txt\\n" | cmp -s - /tmp/.o3'),
      chk('다른 폴더(공백 이름, 비슷한 문구의 진짜 변경)에서도 맞는다',
          'rm -rf /tmp/.c3; mkdir -p "/tmp/.c3/o/my dir" "/tmp/.c3/n/my dir"; cd /tmp/.c3; printf "# generated at 1\\na=1\\n" > "o/my dir/a b.conf"; printf "# generated at 2\\n\\na=1  \\n" > "n/my dir/a b.conf"; '
          'printf "x=1\\n" > o/x.cfg; printf "  x=1\\n" > n/x.cfg; printf "a=1\\ngenerated at home=1\\n" > o/y.cfg; printf "a=1\\ngenerated at home=2\\n" > n/y.cfg; printf "only=1\\n" > n/n.cfg; '
          'bash /srv/lab/realdiff.sh /tmp/.c3/o /tmp/.c3/n 2>/dev/null </dev/null | sed "s#^\\./##" | LC_ALL=C sort > /tmp/.o3b; printf "n.cfg\\ny.cfg\\n" | cmp -s - /tmp/.o3b')])
# 4
b.nt('업로드 이름이 기준 폴더 밖으로 나가는지 막는 검사',
     '업로드 처리 스크립트가 `기준폴더/받은이름` 에 파일을 쓰기 전에 **그 위치가 정말 기준 폴더 안인지** 확인해야 합니다. 받은 이름에는 `../` 가 들어 있을 수도 있고, 기준 폴더 안의 링크가 바깥을 가리킬 수도 있으며, 아직 만들지 않은 경로일 수도 있습니다.\n\n`bash /srv/lab/inside.sh 기준폴더 받은이름` 이 **안이면 종료 코드 0, 밖이면 1** 로 끝나는 스크립트 `/srv/lab/inside.sh` 를 만드세요. `/srv/lab/up` 이 기준 폴더이고, 이웃에 이름이 비슷한 `/srv/lab/up-old`, 바깥을 가리키는 링크(`shortcut`, 아직 없는 곳을 가리키는 `dangle`, 이웃 폴더를 가리키는 `inlink`)가 `/srv/lab/up` 안에 있습니다. 받은 이름이 기준 폴더 자체(`.`)를 가리키면 안으로 칩니다. 기준 폴더는 끝에 `/` 가 붙거나 링크를 거쳐 와도 같은 곳으로 보아야 합니다. 출력은 필요 없습니다. 채점은 여러 이름과 다른 기준 폴더로 실행합니다.',
     '"문자열이 `/srv/lab/up` 으로 시작하는가"만 보면 이웃 폴더에 속습니다. 경로를 `.`·`..`·링크까지 풀어 진짜 위치로 만드는 명령에는 "없는 경로도 이어서 계산해 주는" 모드가 있습니다. 비교는 경로를 폴더 단위로 맞춰 해야 합니다.',
     "cat > /srv/lab/inside.sh <<'EOF'\nbase=$(realpath -m -- \"$1\")\ntarget=$(realpath -m -- \"$1/$2\")\ncase \"$target/\" in\n  \"$base\"/*) exit 0;;\nesac\nexit 1\nEOF\nbash /srv/lab/inside.sh /srv/lab/up docs/a.txt; echo $?\nbash /srv/lab/inside.sh /srv/lab/up ../up-old/x; echo $?\n\n# realpath -m 은 없는 경로도 계산하고 ..·링크를 푼다. 끝에 / 를 붙여 \"$base\"/* 와 맞춰야 /srv/lab/up-old 가 /srv/lab/up 안으로 취급되지 않는다",
     SETUP4,
     [chk('스크립트가 있다', '[ -s /srv/lab/inside.sh ]'),
      chk('여러 이름의 안·밖을 가린다',
          ': > /tmp/.r4; for n in docs/a.txt ../up-old/x docs/../../outside/p docs/../notes.txt shortcut/p.txt self/new.txt ../../etc/passwd a/b/../../c inlink/x shortcut/../docs/a dangle .; do bash /srv/lab/inside.sh /srv/lab/up "$n" >/dev/null 2>&1 </dev/null; printf "%s " $? >> /tmp/.r4; done; [ "$(cat /tmp/.r4)" = "0 1 1 0 1 0 1 0 1 1 1 0 " ]'),
      chk('링크를 거쳐 온 기준 폴더와 끝의 /, 공백이 든 이름도 맞는다',
          'ln -sfn /srv/lab/up /tmp/.base4; : > /tmp/.r4b; bash /srv/lab/inside.sh /tmp/.base4/ "docs/a b.txt" >/dev/null 2>&1 </dev/null; printf "%s " $? >> /tmp/.r4b; bash /srv/lab/inside.sh /tmp/.base4/ shortcut/x >/dev/null 2>&1 </dev/null; printf "%s " $? >> /tmp/.r4b; '
          'bash /srv/lab/inside.sh /tmp/.base4 ../up-old/x >/dev/null 2>&1 </dev/null; printf "%s " $? >> /tmp/.r4b; bash /srv/lab/inside.sh /tmp/.base4/ x/../../up/ok >/dev/null 2>&1 </dev/null; printf "%s " $? >> /tmp/.r4b; [ "$(cat /tmp/.r4b)" = "0 1 1 0 " ]'),
      chk('전혀 다른 기준 폴더에서도 맞는다',
          'rm -rf /tmp/.base4b; mkdir -p /tmp/.base4b/in/sub /tmp/.base4b/in-old /tmp/.base4b/out; ln -s ../out /tmp/.base4b/in/lnk; ln -s sub /tmp/.base4b/in/ok; ln -s /tmp/.base4b/none/q /tmp/.base4b/in/dang; : > /tmp/.r4d; '
          'for n in sub/a ../in-old/a lnk/a ok/new dang/z ../out/x . sub/../../in/q; do bash /srv/lab/inside.sh /tmp/.base4b/in "$n" >/dev/null 2>&1 </dev/null; printf "%s " $? >> /tmp/.r4d; done; [ "$(cat /tmp/.r4d)" = "0 1 1 0 1 1 0 0 " ]'),
      chk('상대 경로로 준 기준 폴더도 맞는다',
          'cd /srv/lab; : > /tmp/.r4c; bash /srv/lab/inside.sh up docs/z >/dev/null 2>&1 </dev/null; printf "%s " $? >> /tmp/.r4c; bash /srv/lab/inside.sh up ../up-old/z >/dev/null 2>&1 </dev/null; printf "%s " $? >> /tmp/.r4c; [ "$(cat /tmp/.r4c)" = "0 1 " ]')])
# 5
b.nt('머리글을 매 조각에 붙여 CSV 나누기',
     '`/srv/lab/orders.csv` 는 첫 줄이 머리글인 큰 CSV 입니다. 이것을 여러 사람이 나눠 처리하도록 일정한 줄 수로 잘라 보내려 하는데, 조각마다 **머리글이 맨 위에** 있어야 열어 볼 수 있습니다.\n\n`bash /srv/lab/chunk.sh 입력파일 출력폴더 N` 으로 데이터 줄을 **N 줄씩** 나눠 `출력폴더/part-01.csv`, `part-02.csv`, … 로 쓰는 스크립트 `/srv/lab/chunk.sh` 를 만드세요 (출력 폴더가 없으면 만듭니다). 각 조각은 머리글 + 데이터 N 줄이고, 마지막 조각만 모자랄 수 있으며, **빈 조각이 생기면 안 됩니다**. 조각을 번호 순서로 이어 붙이면(머리글 제외) 원래 데이터와 같아야 합니다. 출력 폴더에는 `part-NN.csv` 외의 임시 파일이 남으면 안 됩니다. 채점은 다른 파일·다른 N 으로도 실행합니다.',
     '`split` 은 줄 수로 나누고 번호 접미사를 붙일 수 있지만, 머리글까지 같이 나누면 첫 조각에만 머리글이 있게 됩니다. 머리글을 뺀 데이터만 `split` 에 넣는 방법과, 조각을 쓸 때 각 조각 앞에 머리글을 붙이는 방법이 있습니다. 번호가 0 이 아니라 1 부터 시작하는지 확인하세요.',
     "cat > /srv/lab/chunk.sh <<'EOF'\nmkdir -p \"$2\"\nh=$(head -n 1 \"$1\")\ntail -n +2 \"$1\" | split -l \"$3\" -d -a 2 --numeric-suffixes=1 - \"$2/tmp-\"\nfor f in \"$2\"/tmp-*; do\n  n=${f##*tmp-}\n  { echo \"$h\"; cat \"$f\"; } > \"$2/part-$n.csv\"\n  rm \"$f\"\ndone\nEOF\nbash /srv/lab/chunk.sh /srv/lab/orders.csv /tmp/out 4\nwc -l /tmp/out/*\n\n# 머리글(첫 줄)을 변수에 담고, 데이터(tail -n +2)만 split -l 로 나눈 뒤 조각마다 머리글을 앞에 붙여 새 이름으로 쓴다. --numeric-suffixes=1 로 01 부터 시작한다. --filter 로 조각을 쓸 때 바로 머리글을 붙이는 방법도 된다",
     SETUP5,
     [chk('스크립트가 있다', '[ -s /srv/lab/chunk.sh ]'),
      chk('데이터 10줄을 4줄씩 나누면 세 조각이다',
          'rm -rf /tmp/.k5; bash /srv/lab/chunk.sh /srv/lab/orders.csv /tmp/.k5 4 >/dev/null 2>&1 </dev/null; ls /tmp/.k5 2>/dev/null | tr "\\n" " " > /tmp/.n5; [ "$(cat /tmp/.n5)" = "part-01.csv part-02.csv part-03.csv " ] || exit 1; '
          'c=""; for f in /tmp/.k5/part-*.csv; do c="$c$(wc -l < $f) "; done; [ "$c" = "5 5 3 " ]'),
      chk('조각마다 머리글이 맨 위에 있고, 이어 붙이면 원래 데이터다',
          'for f in /tmp/.k5/part-*.csv; do [ "$(head -n 1 $f)" = "id,item,qty" ] || exit 1; tail -n +2 $f; done > /tmp/.d5; tail -n +2 /srv/lab/orders.csv | cmp -s - /tmp/.d5'),
      chk('다른 파일(딱 나누어떨어짐, 한 조각)에서도 맞는다',
          'rm -rf /tmp/.k5b /tmp/.k5c; printf "h1,h2\\na,1\\nb,2\\nc,3\\nd,4\\ne,5\\nf,6\\ng,7\\nh,8\\n" > /tmp/.s5; bash /srv/lab/chunk.sh /tmp/.s5 /tmp/.k5b 4 >/dev/null 2>&1 </dev/null; ls /tmp/.k5b | tr "\\n" " " > /tmp/.n5b; [ "$(cat /tmp/.n5b)" = "part-01.csv part-02.csv " ] || exit 1; '
          'c=""; for f in /tmp/.k5b/part-*.csv; do [ "$(head -n 1 $f)" = "h1,h2" ] || exit 1; c="$c$(wc -l < $f) "; done; [ "$c" = "5 5 " ] || exit 1; '
          'printf "h1,h2\\na,1\\nb,2\\n" > /tmp/.s5c; bash /srv/lab/chunk.sh /tmp/.s5c /tmp/.k5c 5 >/dev/null 2>&1 </dev/null; ls /tmp/.k5c | tr "\\n" " " > /tmp/.n5c; [ "$(cat /tmp/.n5c)" = "part-01.csv " ] && [ "$(wc -l < /tmp/.k5c/part-01.csv)" -eq 3 ]'),
      chk('줄 수가 나누어떨어지지 않는 파일을 3줄씩 나눠도 맞는다',
          'rm -rf /tmp/.k5d; printf "p,q\\n1,a\\n2,b\\n3,c\\n4,d\\n5,e\\n6,f\\n7,g\\n" > /tmp/.s5d; bash /srv/lab/chunk.sh /tmp/.s5d /tmp/.k5d 3 >/dev/null 2>&1 </dev/null; ls /tmp/.k5d | tr "\\n" " " > /tmp/.n5d; [ "$(cat /tmp/.n5d)" = "part-01.csv part-02.csv part-03.csv " ] || exit 1; '
          'c=""; for f in /tmp/.k5d/part-*.csv; do [ "$(head -n 1 $f)" = "p,q" ] || exit 1; c="$c$(wc -l < $f) "; tail -n +2 $f; done > /tmp/.d5d; [ "$c" = "4 4 2 " ] && tail -n +2 /tmp/.s5d | cmp -s - /tmp/.d5d')])
# 6
b.nt('옛 EUC-KR 파일만 UTF-8 로 바꿔 옮기기',
     '`/srv/lab/legacy` 에는 옛 시스템이 내보낸 `.csv` 파일들이 있습니다. 대부분 **EUC-KR** 로 저장되어 있어 요즘 도구에서 열면 글자가 깨지는데, 일부는 이미 **UTF-8** 이고 영문만 든 것도 있습니다.\n\n`bash /srv/lab/to_utf8.sh 원본폴더 대상폴더` 로 원본 폴더의 **`.csv` 파일만** 모두 UTF-8 로 만들어 같은 이름으로 대상 폴더에 쓰는 스크립트 `/srv/lab/to_utf8.sh` 를 만드세요. 이미 UTF-8 인 파일은 내용이 그대로여야 하고(글자가 깨지거나 사라지면 안 됩니다), 원본은 건드리지 않으며, `.csv` 가 아닌 파일은 옮기지 않습니다. 대상 폴더가 없으면 만드세요. 채점은 다른 폴더(공백이 든 파일 이름)로도 실행합니다.',
     '문자 인코딩을 바꿔 주는 명령은 원래 인코딩과 바꿀 인코딩을 옵션으로 받습니다. 그 명령은 잘못된 바이트를 만나면 오류 코드로 끝나므로, 같은 인코딩 사이의 "변환"으로 파일이 이미 유효한지 시험해 볼 수 있습니다.',
     "cat > /srv/lab/to_utf8.sh <<'EOF'\nmkdir -p \"$2\"\nfor f in \"$1\"/*.csv; do\n  n=${f##*/}\n  if iconv -f UTF-8 -t UTF-8 \"$f\" > /dev/null 2>&1; then\n    cp \"$f\" \"$2/$n\"\n  else\n    iconv -f EUC-KR -t UTF-8 \"$f\" > \"$2/$n\"\n  fi\ndone\nEOF\nbash /srv/lab/to_utf8.sh /srv/lab/legacy /tmp/utf8out\ncat /tmp/utf8out/members.csv\n\n# iconv -f 원래 -t 바꿀 은 인코딩 변환. 이미 UTF-8 인 파일을 EUC-KR 로 읽으면 깨지거나 오류가 나므로, UTF-8 -> UTF-8 로 시험해서 성공하면 그대로 복사한다. 영문만 든 파일은 두 인코딩에서 같은 바이트라 어느 쪽이든 같다",
     SETUP6,
     [chk('스크립트가 있다', '[ -s /srv/lab/to_utf8.sh ]'),
      chk('.csv 만 대상 폴더에 생기고 내용이 올바른 UTF-8 이다',
          'rm -rf /tmp/.u6; bash /srv/lab/to_utf8.sh /srv/lab/legacy /tmp/.u6 >/dev/null 2>&1 </dev/null; ls /tmp/.u6 2>/dev/null | tr "\\n" " " > /tmp/.n6; [ "$(cat /tmp/.n6)" = "branch.csv codes.csv members.csv " ] || exit 1; '
          'printf "이름,도시\\n김철수,서울\\n홍길동,부산\\n" | cmp -s - /tmp/.u6/members.csv && printf "지점,담당\\n강남,이영희\\n" | cmp -s - /tmp/.u6/branch.csv && printf "id,code\\n1,a\\n" | cmp -s - /tmp/.u6/codes.csv'),
      chk('원본은 EUC-KR 그대로다',
          'printf "이름,도시\\n김철수,서울\\n홍길동,부산\\n" | iconv -f UTF-8 -t EUC-KR | cmp -s - /srv/lab/legacy/members.csv && [ -f /srv/lab/legacy/note.txt ] && [ "$(ls /srv/lab/legacy | wc -l)" -eq 4 ]'),
      chk('다른 폴더(공백이 든 이름)에서도 맞는다',
          'rm -rf /tmp/.g6; mkdir -p /tmp/.g6/in; printf "항목,금액\\n식비,1000\\n" | iconv -f UTF-8 -t EUC-KR > "/tmp/.g6/in/월 보고.csv"; printf "코드,설명\\n7,완료\\n" > /tmp/.g6/in/utf.csv; printf "a,b\\n" > /tmp/.g6/in/en.csv; '
          'bash /srv/lab/to_utf8.sh /tmp/.g6/in /tmp/.g6/out >/dev/null 2>&1 </dev/null; printf "항목,금액\\n식비,1000\\n" | cmp -s - "/tmp/.g6/out/월 보고.csv" && printf "코드,설명\\n7,완료\\n" | cmp -s - /tmp/.g6/out/utf.csv && printf "a,b\\n" | cmp -s - /tmp/.g6/out/en.csv && [ "$(ls /tmp/.g6/out | wc -l)" -eq 3 ]')])
# 7
b.nt('비밀 파일이 든 채 만든 zip 고쳐 만들기',
     '`/srv/lab/site.zip` 은 `/srv/lab/site` 폴더를 묶은 배포용 zip 인데, 실수로 **`site/.env` 와 `site/config/secrets.txt`** 까지 들어가 버렸습니다. 그 뒤 작업 폴더에서는 `index.html` 이 바뀌었고, `news.html` 이 생겼고, `about.html` 은 지워졌습니다 (비밀 파일 두 개는 작업 폴더에 계속 있어야 합니다).\n\n`site.zip` 을 고쳐서 **작업 폴더의 현재 파일(비밀 두 개 제외)과 내용이 똑같은 zip** 으로 만드세요. 비밀 파일은 zip 어디에도 없어야 하고, 지워진 `about.html` 도 zip 에서 빠져야 합니다. zip 은 `unzip -t` 로 검사했을 때 정상이어야 합니다.',
     '`zip` 에는 만들어진 zip 에서 항목을 빼는 동작, 바뀐 것·새 것만 갱신하는 동작, 작업 폴더 기준으로 zip 안을 맞추는(없는 파일은 빼는) 동작이 있습니다(`man zip`). 갱신하는 명령은 폴더에 있는 파일을 전부 다시 훑으니, 방금 뺀 파일이 어떻게 되는지 `unzip -l` 로 꼭 확인하세요.',
     "cd /srv/lab\nzip -FS -qr site.zip site -x 'site/.env' 'site/config/secrets.txt'\nunzip -l site.zip\n\n# -FS(filesync)는 작업 폴더에 없는 항목은 zip 에서 빼고, 바뀐 파일은 갱신하고, 새 파일은 넣는다. -x 로 비밀 파일을 제외해야 한다. zip -d 로 비밀만 빼고 zip -ur 로 갱신하면 갱신이 .env 를 새 파일로 보고 다시 넣어 버린다 (-x 를 같이 줘야 하고, 지워진 about.html 은 -u 로는 빠지지 않아 zip -d 도 해야 한다)",
     SETUP7,
     [chk('zip 이 정상이다', 'unzip -tq /srv/lab/site.zip >/dev/null 2>&1'),
      chk('zip 안에 들어 있는 파일이 작업 폴더의 공개 파일과 정확히 같다',
          'unzip -Z1 /srv/lab/site.zip 2>/dev/null | grep -v "/$" | LC_ALL=C sort > /tmp/.z7; printf "site/config/site.conf\\nsite/index.html\\nsite/news.html\\n" | cmp -s - /tmp/.z7'),
      chk('내용도 작업 폴더의 현재 내용이다',
          '[ "$(unzip -p /srv/lab/site.zip site/index.html 2>/dev/null)" = "new index" ] && [ "$(unzip -p /srv/lab/site.zip site/news.html 2>/dev/null)" = "news" ] && [ "$(unzip -p /srv/lab/site.zip site/config/site.conf 2>/dev/null)" = "port=80" ]'),
      chk('작업 폴더의 비밀 파일은 그대로 남아 있다', '[ "$(cat /srv/lab/site/.env)" = "KEY=1" ] && [ "$(cat /srv/lab/site/config/secrets.txt)" = "secret" ] && [ "$(cat /srv/lab/site/index.html)" = "new index" ]')])
# 8
b.choice('--exclude-tag 로 묶으면 표시된 폴더는', '`tar czf out.tgz --exclude-tag=.nobackup data` 로 묶었습니다. `data/cache` 폴더 안에 `.nobackup` 파일과 `a.tmp`, `b.tmp` 가 있습니다. 묶음 안에서 `data/cache` 는 어떻게 될까요?',
         '`--exclude-tag` 계열 옵션 이름의 접미사가 다르면 동작이 달라집니다.',
         ['폴더와 .nobackup 은 남고 a.tmp, b.tmp 만 빠진다', '폴더가 .nobackup 까지 통째로 묶음에서 빠진다', '빈 폴더만 남고 .nobackup 도 a.tmp, b.tmp 와 함께 빠진다', '옵션 이름이 완전하지 않아 tar 가 오류로 멈춘다'], 0,
         '--exclude-tag=FILE 은 FILE 이 든 폴더의 내용을 빼되 폴더 자체와 FILE 은 남깁니다 (풀면 표시 파일이 든 빈 폴더가 생겨 "여기는 백업 제외"라는 기록이 남는 셈). --exclude-tag-under 는 FILE 도 빼고 폴더만 남기며, --exclude-tag-all 은 폴더째 아무것도 남기지 않습니다. 표시 파일만 빼는 옵션은 없습니다.')
# 9
b.fill('정규식에 맞는 줄의 차이만 무시', '두 설정 파일을 비교하는데 `# generated at` 으로 시작하는 줄만 다른 경우는 "같은 파일"로 보려 합니다. 빈칸에 알맞은 옵션 글자를 채우세요.', '무시할 줄을 정규식으로 지정하는 옵션입니다.',
       "diff -{0} '^# generated at' old.conf new.conf", ['I', 'w', 'B', 'i', 'q'], [0],
       "-I 정규식 은 맞는 줄에서만 일어난 변경을 무시합니다 (한 변경 덩어리의 모든 줄이 맞아야 합니다). -w 는 공백, -B 는 빈 줄, -i 는 대소문자 차이를 무시하고, -q 는 내용 대신 \"다르다\"는 사실만 알려 줍니다.")
# 10
b.order('옛 인코딩 파일을 안전하게 UTF-8 로 바꾸는 순서', '`report.csv`(EUC-KR) 를 UTF-8 로 바꿔 제자리에 두려 합니다. 어떤 변환보다 **원본 사본이 먼저**여야 하고, **원본 자리를 바꾸는 일은 맨 마지막**입니다. 변환본은 만든 다음에야 검사할 수 있습니다. 이 순서대로 놓으세요.', '실패해도 원본이 남아 있게 하려면 어떤 단계가 앞에 와야 할까요?',
        ['iconv -f UTF-8 -t UTF-8 report.csv.new > /dev/null 로 변환본이 올바른 UTF-8 인지 확인한다', 'mv report.csv.new report.csv 로 변환본을 제자리에 놓는다', 'cp -p report.csv report.csv.bak 로 원본 사본을 남긴다', 'iconv -f EUC-KR -t UTF-8 report.csv > report.csv.new 로 변환본을 만든다'], [2, 3, 0, 1],
        '원본 사본이 있으면 어느 단계가 틀려도 되돌릴 수 있습니다. 변환은 바로 원본에 덮어쓰지 않고 새 파일에 해서, 검사가 통과했을 때만 mv 로 바꿔치기합니다 (> 로 같은 파일에 쓰면 변환 도중 원본이 비어 버립니다).')

if __name__ == '__main__':
    preview(b)
