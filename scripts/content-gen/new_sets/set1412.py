import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1412: Git 단원 50(설정·패치·내부 구조) 실습 — 퀴즈 180(훅·bundle·잃은 커밋) 앞에 둔다. 터미널 5개, 퀴즈 없음.
# 근거: 2026-12-22 공개 분야 실습 빈틈 채우기(조정자 배정 1412·1413).
# 샌드박스 linux(etude-linux, git 2.34.1, Ubuntu 22.04). 학습자는 root. 기준값은 /var/tmp/.lab/ 에 둔다(위협 모델 안). 채점은 dash.
# 비교한 세트: 같은 단원 실습 486·655·664·684·697·715·731 전부, 같은 단원 퀴즈 168·180·188·192·320·323·325·326,
#   다른 단원 Git 실습 전체 제목(52~757), 배포 파이프라인 1458(얕은 복제·describe), DB 전체에서 alternates·blob:none·pre-receive·binary 패치 검색.
# 겹치지 않게 고른 것:
#  1) 망가진(손상된) 느슨한 객체를 fsck 로 찾고 다른 복제본에서 그 객체만 되살리기 (664 는 잃은 커밋 구조, 655 는 gc·count-objects, 손상 복구는 없음)
#  2) --reference 로 만든 복제가 참조 저장소에 기대는 것(objects/info/alternates)을 끊고 독립시키기 (어디에도 없음, 741 의 --reference 는 서브모듈 얕게 받기 맥락)
#  3) blob 없이 부분 복제(--filter=blob:none, file://)하고 아직 받지 않은 blob 세기 (200·1458 은 --depth 얕은 복제, 부분 복제는 없음)
#  4) 서버 쪽 pre-receive 훅으로 1MiB 넘는 파일이 든 push 를 거부, 중간 커밋에만 있는 것도 (180 퀴즈는 훅 개념, 664 는 클라이언트 pre-push, 715 는 post-receive 배포)
#  5) 그림 파일이 든 변경을 패치로 옮기기: git diff 패치의 "Binary files differ" 를 바이너리 패치로 (486·697·715·731 은 글자 파일 패치)

IDENT = "git config --global user.name tester && git config --global user.email tester@example.com && git config --global init.defaultBranch main"
CLEAN = "rm -rf /srv/lab /var/tmp/.lab /tmp/_* ~/.gitconfig; mkdir -p /srv/lab /var/tmp/.lab; " + IDENT + "\n"
L = '/var/tmp/.lab'

# 1: 망가진 객체
S1 = CLEAN + r"""git init -q /srv/lab/app && cd /srv/lab/app
rnd() { tr -dc a-z0-9 </dev/urandom | head -c 8; }
printf '# app\n' > README.md
printf '[db]\nhost=db1\npool=%s\n' "$(rnd)" > config.ini
git add . && git commit -qm '처음 설정'
printf '[db]\nhost=db1\npool=%s\ntimeout=%s\n' "$(rnd)" "$(rnd)" > config.ini && git commit -qam 'DB 시간 제한 추가'
printf 'run: ./app %s\n' "$(rnd)" > Procfile && git add . && git commit -qm 'Procfile 추가'
git clone -q --no-local /srv/lab/app /srv/lab/backup
printf '[db]\nhost=db2\npool=%s\ntimeout=%s\n' "$(rnd)" "$(rnd)" > config.ini && git commit -qam 'DB 서버 이전'
printf '# app %s\n' "$(rnd)" > README.md && git commit -qam '설명 고침'
h=$(git rev-parse HEAD~3:config.ini)
f=.git/objects/$(echo $h | cut -c1-2)/$(echo $h | cut -c3-)
s=$(stat -c %s $f); chmod u+w $f; head -c $s /dev/urandom > $f; chmod 444 $f
echo $h > /var/tmp/.lab/1obj; git rev-parse HEAD > /var/tmp/.lab/1head
"""

# 2: 참조 저장소에 기대는 복제
S2 = CLEAN + r"""git init -q --bare /srv/lab/upstream.git
git clone -q /srv/lab/upstream.git /srv/lab/_w 2>/dev/null && cd /srv/lab/_w
for i in 1 2 3 4; do head -c 20000 /dev/urandom | base64 > data$i.txt; git add . && git commit -qm "data $i"; done
git push -q origin main && cd / && rm -rf /srv/lab/_w
git clone -q --mirror /srv/lab/upstream.git /srv/lab/mirror.git
git clone -q --reference /srv/lab/mirror.git file:///srv/lab/upstream.git /srv/lab/work
cd /srv/lab/work && echo "local $(date +%s%N)" > local.txt && git add . && git commit -qm '로컬 작업'
git rev-parse HEAD > /var/tmp/.lab/2head
git -C /srv/lab/mirror.git for-each-ref | md5sum > /var/tmp/.lab/2mirror
"""
HIDE = 'mv /srv/lab/mirror.git /srv/lab/.mirror_hidden && '

# 3: 부분 복제
S3 = CLEAN + r"""git init -q --bare /srv/lab/server.git && git -C /srv/lab/server.git config uploadpack.allowFilter true
git clone -q /srv/lab/server.git /srv/lab/_w 2>/dev/null && cd /srv/lab/_w
n=$(shuf -i 4-7 -n 1); i=0
while [ $i -lt $n ]; do i=$((i+1))
  for f in logo.bin banner.bin; do [ $(shuf -i 0-1 -n 1) = 1 ] || [ $i = 1 ] && head -c 30000 /dev/urandom > $f; done
  echo "release $i $(date +%s%N)" > NOTES.md
  git add . && git commit -qm "디자인 $i판"
done
git push -q origin main && cd / && rm -rf /srv/lab/_w
S=/srv/lab/server.git
git -C $S rev-list --objects --all | cut -d' ' -f1 | git -C $S cat-file --batch-check='%(objecttype) %(objectname)' | awk '$1=="blob"{print $2}' | sort -u > /tmp/_all
git -C $S ls-tree -r main | awk '{print $3}' | sort -u > /tmp/_tip
comm -23 /tmp/_all /tmp/_tip | wc -l > /var/tmp/.lab/3n; rm -f /tmp/_all /tmp/_tip
git -C $S rev-parse main > /var/tmp/.lab/3head
"""
TH = '/srv/lab/thin'
MISS = f"git -C {TH} rev-list --objects --all --missing=print 2>/dev/null | grep -c '^?'"

# 4: 서버 훅
S4 = CLEAN + r"""git init -q --bare /srv/lab/central.git
git clone -q /srv/lab/central.git /srv/lab/dev 2>/dev/null && cd /srv/lab/dev
echo '# central' > README.md && git add . && git commit -qm init && git push -q origin main
git switch -qc old-feature && echo x > x.txt && git add . && git commit -qm x && git push -q origin old-feature && git switch -q main
"""
P4 = 'rm -rf /tmp/_s /tmp/_d; cp -a /srv/lab/central.git /tmp/_s && git clone -q /tmp/_s /tmp/_d 2>/dev/null && cd /tmp/_d && '
E4 = '; r=$?; cd /; rm -rf /tmp/_s /tmp/_d; [ $r = 0 ]'
SRVMAIN = 'git -C /tmp/_s rev-parse main'

# 5: 바이너리 패치
S5 = CLEAN + r"""head -c 3000 /dev/urandom > /var/tmp/.lab/logo0
t=$(tr -dc a-z0-9 </dev/urandom | head -c 6)
for r in design site; do
  git init -q /srv/lab/$r && cd /srv/lab/$r
  cp /var/tmp/.lab/logo0 logo.png; printf '# 우리 가게\n소개: 동네 빵집 %s\n' "$t" > README.md
  git add . && git commit -qm '처음 화면'
done
git -C /srv/lab/site bundle create -q /var/tmp/.lab/5base.bundle HEAD main 2>/dev/null
git -C /srv/lab/site rev-parse main > /var/tmp/.lab/5base
cd /srv/lab/design
head -c 3500 /dev/urandom > logo.png; printf '# 우리 가게\n소개: 아침 7시에 여는 동네 빵집 %s\n' "$t" > README.md
git commit -qam '로고 교체와 소개 문구 수정'
git rev-parse 'HEAD^{tree}' > /var/tmp/.lab/5tree
mkdir -p /srv/lab/out && git diff HEAD~1 > /srv/lab/out/logo.patch
rm -f /var/tmp/.lab/logo0
"""
SUBJ5 = '로고 교체와 소개 문구 수정'

b = SetBuilder(1412, 'Git 내부 구조 손연습: 망가진 객체 되살리기, 참조 저장소에서 독립시키기, blob 없이 부분 복제, 서버 훅으로 큰 파일 막기, 그림이 든 변경을 패치로',
               '디스크 오류로 망가진 객체를 fsck 로 찾아 다른 복제본에서 되살리고, 참조 저장소에 기대어 만든 복제를 혼자 설 수 있게 바꿉니다. '
               '큰 파일이 쌓인 저장소를 파일 내용(blob) 없이 부분 복제해 아직 받지 않은 객체를 세어 보고, 서버 저장소에 훅을 걸어 1MiB 넘는 파일이 든 push 를 막습니다. '
               '마지막으로 그림 파일 때문에 적용되지 않는 패치를 고쳐 다른 저장소로 변경을 옮깁니다.',
               'linux', 'Git', 50, 101, '🧬',
               [{"title": "git fsck 문서", "url": "https://git-scm.com/docs/git-fsck"},
                {"title": "git repack 문서", "url": "https://git-scm.com/docs/git-repack"},
                {"title": "gitrepository-layout 문서 (objects/info/alternates)", "url": "https://git-scm.com/docs/gitrepository-layout"},
                {"title": "부분 복제 (partial clone)", "url": "https://git-scm.com/docs/partial-clone"},
                {"title": "git rev-list 문서 (--missing)", "url": "https://git-scm.com/docs/git-rev-list"},
                {"title": "githooks 문서 (pre-receive)", "url": "https://git-scm.com/docs/githooks"},
                {"title": "git diff 문서 (--binary)", "url": "https://git-scm.com/docs/git-diff"}], 1412)
b.use_case = '저장소가 깨졌거나 너무 무겁거나, 서버에 큰 파일이 자꾸 올라올 때 Git 이 객체를 어떻게 저장하고 주고받는지 알고 직접 손볼 수 있어요.'

# 1
b.nt('디스크 오류로 망가진 객체 하나 되살리기',
     '`/srv/lab/app` 저장소가 있는 디스크에 오류가 있었습니다. 평소 명령은 되는 것 같지만, 옛 버전을 꺼내 보려 하면 오류가 납니다. '
     '**저장소 점검 명령이 아무 오류 없이 끝나도록** 고치세요. 다행히 며칠 전에 만들어 둔 복제본 `/srv/lab/backup` 이 있습니다. '
     '다만 그 복제본은 최근 커밋 두 개가 없는 옛 상태이니, `app` 을 복제본으로 바꿔치기하면 안 됩니다. `app` 의 브랜치와 커밋은 지금 그대로 남아야 합니다.',
     '먼저 저장소 전체를 점검하는 `git fsck --full` 로 어느 객체가 망가졌는지 해시를 확인하세요. 느슨한(loose) 객체는 `.git/objects/해시 앞 2글자/나머지` 파일 하나입니다. '
     '망가진 파일을 치운 뒤, 같은 해시의 내용을 다른 저장소에서 꺼내 이 저장소의 객체로 다시 써 넣으면 됩니다(`cat-file`, `hash-object -w`).',
     r"""cd /srv/lab/app
git fsck --full
h=$(git fsck --full 2>&1 | sed -n 's/^missing blob \([0-9a-f]\{40\}\).*/\1/p' | head -1)
mv .git/objects/$(echo $h | cut -c1-2)/$(echo $h | cut -c3-) /tmp/broken-object
git -C /srv/lab/backup cat-file blob $h | git hash-object -w --stdin
git fsck --full && echo 정상

# 망가진 파일을 그대로 두면 fsck 는 계속 오류를 낸다. 같은 내용을 다시 쓰면 같은 해시가 나오므로 그 자리에 정확히 되살아난다
# 복제본의 pack 파일을 .git/objects/pack/ 에 복사해 넣는 방법도 같은 효과가 있다""",
     S1, [chk('저장소 점검이 오류 없이 끝난다', f'cd /srv/lab/app && git fsck --full > /tmp/_f 2>&1; r=$?; grep -qiE "^(error|missing|bad|broken)" /tmp/_f && r=1; rm -f /tmp/_f; [ $r = 0 ]'),
          chk('망가졌던 옛 버전을 다시 꺼낼 수 있다', f'cd /srv/lab/app && h=$(cat {L}/1obj) && [ "$(git cat-file blob $h 2>/dev/null | git hash-object --stdin)" = "$h" ]'),
          chk('최근 커밋까지 그대로다', f'cd /srv/lab/app && [ "$(git rev-parse main)" = "$(cat {L}/1head)" ] && [ "$(git rev-list --count main)" = 5 ]')])
# 2
b.nt('참조 저장소에 기대는 복제를 혼자 설 수 있게 하기',
     '`/srv/lab/work` 는 받는 시간을 줄이려고 `/srv/lab/mirror.git` 을 **참조 저장소로 지정해** 복제한 것입니다(그 뒤 로컬 커밋도 하나 했습니다). '
     '그런데 `mirror.git` 은 다음 주에 정리될 예정입니다. 그때 `work` 가 망가지지 않도록, **`work` 가 더 이상 `mirror.git` 에 기대지 않게** 만드세요. '
     '`work` 를 지우고 다시 복제하지 말고 이 폴더를 고칩니다(로컬 커밋과 브랜치는 그대로). `mirror.git` 은 다른 사람도 쓰니 지우거나 바꾸지 않습니다.',
     '참조 저장소로 복제하면 객체를 복사하지 않고, 저장소 안쪽의 한 파일에 "객체는 저기서 찾아라" 하고 경로만 적어 둡니다(문서 gitrepository-layout 의 objects/info 부분). '
     '그 연결을 끊기 전에, 빌려 쓰던 객체까지 모두 이 저장소의 pack 으로 다시 묶어 두어야 합니다. `git repack -a` 는 닿는 객체를 모두 한 pack 에 담고, `git repack -d` 는 그 뒤 필요 없어진 옛 pack 을 지웁니다(빌린 객체를 빼는 옵션도 있으니 문서를 보세요). 확인은 참조 저장소를 잠시 다른 이름으로 옮겨 놓고 점검해 보면 됩니다.',
     r"""cd /srv/lab/work
cat .git/objects/info/alternates
git repack -a -d
rm .git/objects/info/alternates
git count-objects -v
mv /srv/lab/mirror.git /tmp/m && git fsck --full && git log --oneline | head -3; mv /tmp/m /srv/lab/mirror.git

# repack -a 는 빌려 쓰던 객체까지 이 저장소의 pack 에 담는다(-l 을 주면 빌린 객체는 빼므로 쓰면 안 된다)
# 처음부터 독립 복제를 원하면 git clone --reference 경로 --dissociate 를 쓴다""",
     S2, [chk('참조 저장소 연결이 끊겨 있다', '[ ! -s /srv/lab/work/.git/objects/info/alternates ]'),
          chk('참조 저장소가 없어도 점검과 이력 읽기가 된다', HIDE + 'cd /srv/lab/work && git fsck --full >/tmp/_f 2>&1 && ! grep -qiE "^(error|missing)" /tmp/_f && git log -p --all >/dev/null 2>&1 && git rev-list --objects --all | cut -d" " -f1 | git cat-file --batch-check >/tmp/_b 2>&1 && ! grep -q missing /tmp/_b; r=$?; rm -f /tmp/_f /tmp/_b; cd /; mv /srv/lab/.mirror_hidden /srv/lab/mirror.git; [ $r = 0 ]'),
          chk('로컬 커밋이 그대로다', f'[ "$(git -C /srv/lab/work rev-parse HEAD)" = "$(cat {L}/2head)" ]'),
          chk('참조 저장소는 그대로 남아 있다', f'[ -d /srv/lab/mirror.git ] && [ "$(git -C /srv/lab/mirror.git for-each-ref | md5sum)" = "$(cat {L}/2mirror)" ]')])
# 3
b.nt('큰 파일이 쌓인 저장소를 파일 내용 없이 받기',
     '`/srv/lab/server.git` 에는 디자인 파일(`logo.bin`, `banner.bin`)이 판마다 새로 커밋되어 이력이 무겁습니다. 지금 버전만 쓰면 되므로, '
     '이 저장소를 `/srv/lab/thin` 에 **옛 파일 내용(blob)은 받지 않는 부분 복제**로 받으세요(커밋·폴더 구조는 모두 받고, 꺼내 둔 main 의 파일 내용만 받는 방식). 서버는 이런 요청을 허용하도록 설정돼 있습니다. '
     '그런 다음 `thin` 에서 **아직 받지 않은 blob 이 몇 개인지** 세어 그 숫자만 `/srv/lab/missing.txt` 에 적으세요. 다 받아 버리면 안 됩니다.',
     '`git clone --filter` 옵션을 찾아보세요. 같은 컴퓨터의 경로로 복제할 때는 git 이 필터를 무시하고 경고를 내니, 경고를 잘 읽어 보세요. '
     '없는 객체를 받아 오지 않고 "없다"고 표시만 하며 객체 목록을 뽑는 `git rev-list --missing` 옵션이 있습니다(값은 문서에서 고르세요).',
     r"""git clone --filter=blob:none file:///srv/lab/server.git /srv/lab/thin
cd /srv/lab/thin
git config --get remote.origin.promisor
git rev-list --objects --all --missing=print | grep -c '^?' > /srv/lab/missing.txt
cat /srv/lab/missing.txt

# 경로(/srv/lab/server.git)로 복제하면 "--filter is ignored in local clones; use file:// instead" 경고와 함께 전부 받는다
# --missing=print 는 없는 객체를 받아 오지 않고 ? 를 붙여 보여 준다. git log -p 처럼 옛 내용을 읽으면 그때 서버에서 받아 온다""",
     S3, [chk('부분 복제로 받은 저장소다', f'[ "$(git -C {TH} config --get remote.origin.promisor)" = true ] && [ "$(git -C {TH} config --get remote.origin.partialclonefilter)" = blob:none ] && [ "$(git -C {TH} rev-parse HEAD)" = "$(cat {L}/3head)" ] && [ -s {TH}/logo.bin ]'),
          chk('옛 파일 내용은 아직 받지 않은 상태다', f'[ "$({MISS})" = "$(cat {L}/3n)" ]'),
          chk('적은 숫자가 맞다', f'[ -s /srv/lab/missing.txt ] && [ "$(tr -d " \\n\\r" < /srv/lab/missing.txt)" = "$(cat {L}/3n)" ]')])
# 4
SKEL4 = r"""cat > /srv/lab/pre-receive.skel <<'SKEL'
#!/bin/sh
# push 를 받기 직전에 도는 훅. 표준 입력으로 '옛해시 새해시 ref이름' 줄을 받는다
while read old new ref; do
  # 브랜치를 지우는 push 는 새해시가 0 으로만 되어 있다. 검사하지 않고 넘어간다
  [ "$new" = 0000000000000000000000000000000000000000 ] && continue

  # 이번 push 로 새로 들어오는 객체마다 '종류 크기 경로' 한 줄 (파일의 종류는 blob)
  list=$(git rev-list --objects "$new" --not --all | git cat-file --batch-check='%(objecttype) %(objectsize) %(rest)')

  big=""        # TODO 1: list 에서 1048576 바이트보다 큰 blob 줄만 남긴다
  if false; then   # TODO 2: 남은 줄이 있을 때만 거부한다
    echo "거부: $ref 에 1MiB 넘는 파일이 있습니다: $big" >&2
    exit 1
  fi
done
exit 0
SKEL
"""
b.nt('서버 훅으로 1MiB 넘는 파일이 든 push 막기',
     '팀 공용 저장소 `/srv/lab/central.git` 에 누가 큰 덤프 파일을 올려 저장소가 무거워진 일이 있었습니다. 서버 저장소에 훅을 걸어, '
     '**push 에 들어 있는 어느 커밋에든 1MiB(1048576바이트)를 넘는 파일이 있으면 그 push 를 거부**하게 하세요. '
     '큰 파일을 넣었다가 바로 다음 커밋에서 지운 경우도 이력에는 남으니 막아야 하고, 새 브랜치를 처음 올릴 때도 같습니다. '
     '정확히 1048576바이트까지는 허용합니다. 브랜치를 지우는 push 는 막지 않습니다. 거부할 때는 이유를 한 줄 보여 주세요.\n\n'
     '뼈대가 `/srv/lab/pre-receive.skel` 에 있습니다. 새로 들어오는 객체의 목록까지는 만들어 두었으니, **`TODO` 가 붙은 두 줄만** 고쳐 훅 자리에 두면 됩니다.',
     '서버에서 push 를 받기 직전에 돌고, 실패로 끝나면 push 전체를 거부하는 훅이 있습니다(문서 githooks). 이 훅은 표준 입력으로 `옛해시 새해시 ref이름` 줄을 받습니다. '
     '뼈대의 `list` 에는 `종류 크기 경로` 줄이 들어 있습니다. awk 는 첫 칸을 `$1`, 둘째 칸을 `$2` 로 부르고 `조건 && 조건` 에 맞는 줄만 남길 수 있습니다. '
     '셸에서 글자가 비어 있지 않은지는 `[ -n "$변수" ]` 로 봅니다. 훅은 저장소의 `hooks` 폴더에 정해진 이름으로 두고 실행 권한을 줘야 돕니다.',
     r"""cat > /srv/lab/central.git/hooks/pre-receive <<'HOOK'
#!/bin/sh
zero=0000000000000000000000000000000000000000
while read old new ref; do
  [ "$new" = "$zero" ] && continue
  big=$(git rev-list --objects "$new" --not --all |
        git cat-file --batch-check='%(objecttype) %(objectsize) %(rest)' |
        awk '$1 == "blob" && $2 > 1048576 { print $3 " (" $2 " bytes)" }')
  if [ -n "$big" ]; then
    echo "거부: $ref 에 1MiB 넘는 파일이 있습니다: $big" >&2
    exit 1
  fi
done
exit 0
HOOK
chmod +x /srv/lab/central.git/hooks/pre-receive
cd /srv/lab/dev && head -c 2000000 /dev/urandom > dump.bin && git add dump.bin && git commit -qm dump && git push origin main
git reset -q --hard HEAD~1

# 훅이 도는 동안 새 객체는 임시 공간에 있고, --not --all 은 서버에 이미 있는 ref 에서 닿는 것을 빼 준다
# 맨 끝 커밋의 파일만 보면 '넣었다가 지운' 경우를 놓친다""",
     S4 + SKEL4, [chk('맨 끝 커밋에 큰 파일이 있으면 거부한다', P4 + f'head -c 1500000 /dev/urandom > big.bin && git add big.bin && git commit -qm big && ! git push -q origin main >/dev/null 2>&1 && [ "$({SRVMAIN})" = "$(git rev-parse HEAD~1)" ]' + E4),
          chk('넣었다가 다음 커밋에서 지운 큰 파일도 거부한다', P4 + f'head -c 1200000 /dev/urandom > big.bin && git add big.bin && git commit -qm big && git rm -q big.bin && git commit -qm rm && ! git push -q origin main >/dev/null 2>&1 && [ "$({SRVMAIN})" = "$(git rev-parse HEAD~2)" ]' + E4),
          chk('새 브랜치를 처음 올릴 때도 거부한다', P4 + 'git switch -qc feat && head -c 1100000 /dev/urandom > big.bin && git add big.bin && git commit -qm big && ! git push -q origin feat >/dev/null 2>&1 && ! git -C /tmp/_s rev-parse -q --verify refs/heads/feat >/dev/null' + E4),
          chk('1MiB 까지의 파일과 브랜치 지우기는 허용한다', P4 + f'head -c 1048576 /dev/urandom > ok.bin && head -c 300000 /dev/urandom > small.bin && git add . && git commit -qm ok && git push -q origin main >/dev/null 2>&1 && [ "$({SRVMAIN})" = "$(git rev-parse HEAD)" ] && git push -q origin --delete old-feature >/dev/null 2>&1 && ! git -C /tmp/_s rev-parse -q --verify refs/heads/old-feature >/dev/null' + E4)])
# 5
b.nt('그림 파일이 든 변경을 패치로 다른 저장소에 옮기기',
     f'`/srv/lab/design` 의 마지막 커밋 `{SUBJ5}` 는 `logo.png`(그림)와 `README.md` 를 바꿨습니다. 같은 내용으로 시작한 별도 저장소 `/srv/lab/site` 는 네트워크가 막힌 곳에 있어서 **패치 파일로만** 변경을 넘길 수 있습니다. '
     '동료가 `git diff HEAD~1 > /srv/lab/out/logo.patch` 로 패치를 만들어 site 에 적용해 봤지만 `logo.png` 에서 실패했습니다. '
     f'(1) `/srv/lab/out/logo.patch` 를 **site 의 처음 상태에 그대로 적용되는 패치**로 다시 만들고, (2) 그 패치로 site 에 같은 변경을 커밋 하나로 남기세요(제목 `{SUBJ5}`). '
     'site 에 파일을 직접 복사해 넣는 것이 아니라 패치가 제대로 동작해야 합니다.',
     '먼저 지금 패치 파일을 열어 `logo.png` 부분이 어떻게 적혀 있는지 보세요. git 의 diff 는 기본으로 바이너리 파일의 내용을 패치에 넣지 않습니다. '
     '바이너리 내용까지 담는 diff 옵션이 있고, 커밋을 메일 형식 패치로 내보내는 명령은 그 옵션을 기본으로 씁니다(문서 git diff 의 `--binary`). `git format-patch --stdout` 은 패치를 파일 대신 화면(표준 출력)으로 내보냅니다.',
     f"""cd /srv/lab/design
grep -n Binary /srv/lab/out/logo.patch
git format-patch -1 --stdout HEAD > /srv/lab/out/logo.patch
grep -c 'GIT binary patch' /srv/lab/out/logo.patch
cd /srv/lab/site && git am /srv/lab/out/logo.patch
git log --oneline -2

# git diff --binary HEAD~1 > 패치 로 만들고 site 에서 git apply --index 뒤 직접 커밋해도 된다
# 'Binary files differ' 줄만 있는 패치는 바뀐 내용이 없어서 적용할 수 없다""",
     S5, [chk('site 에 같은 변경이 커밋 하나로 들어가 있다', f'cd /srv/lab/site && [ "$(git rev-parse "HEAD^{{tree}}")" = "$(cat {L}/5tree)" ] && [ "$(git rev-parse HEAD~1)" = "$(cat {L}/5base)" ] && [ "$(git log -1 --format=%s)" = "{SUBJ5}" ] && git diff HEAD --quiet'),
          chk('패치 파일이 처음 상태에 그대로 적용된다', f'rm -rf /tmp/_p; git clone -q {L}/5base.bundle /tmp/_p 2>/dev/null && cd /tmp/_p && f=/srv/lab/out/logo.patch && [ -s $f ] && if head -1 $f | grep -q "^From "; then git am -q $f >/dev/null 2>&1; else git apply --index $f >/dev/null 2>&1 && git commit -qm p >/dev/null 2>&1; fi && [ "$(git rev-parse "HEAD^{{tree}}")" = "$(cat {L}/5tree)" ]; r=$?; cd /; rm -rf /tmp/_p; [ $r = 0 ]')])

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    1: '''cd /srv/lab/app

# 망가진 객체의 해시와 파일 경로가 나온다
git fsck --full

''' + EX + '''# 망가진 파일을 치운다. 폴더 이름이 해시의 앞 두 글자다
mv .git/objects/bc/79a5df147c6783b5d224d9030ef1a33c41dac9 /tmp/broken-object

# 복제본에서 같은 해시의 내용을 꺼내 이 저장소에 다시 써 넣는다. 같은 해시가 출력되면 맞게 들어간 것이다
git -C /srv/lab/backup cat-file blob bc79a5df147c6783b5d224d9030ef1a33c41dac9 | git hash-object -w --stdin
git fsck --full

# 망가진 파일을 그대로 두면 fsck 는 계속 오류를 낸다. 같은 내용을 다시 쓰면 같은 해시가 나오므로 그 자리에 정확히 되살아난다
# 복제본의 pack 파일을 .git/objects/pack/ 에 복사해 넣는 방법도 같은 효과가 있다''',
    4: '''# 뼈대를 훅 자리에 복사하고 실행 권한을 준다
cd /srv/lab/central.git/hooks
cp /srv/lab/pre-receive.skel pre-receive
chmod +x pre-receive

# vi pre-receive 로 열어 TODO 가 붙은 두 줄만 고친다
# 1) big= 줄: 종류(첫 칸)가 blob 이고 크기(둘째 칸)가 1048576 보다 큰 줄만 남긴다
# 2) if 줄: false 를 '남은 줄이 있으면' 이라는 조건으로 바꾼다
cat > pre-receive <<'HOOK'
#!/bin/sh
while read old new ref; do
  [ "$new" = 0000000000000000000000000000000000000000 ] && continue
  list=$(git rev-list --objects "$new" --not --all | git cat-file --batch-check='%(objecttype) %(objectsize) %(rest)')
  big=$(echo "$list" | awk '$1 == "blob" && $2 > 1048576')
  if [ -n "$big" ]; then
    echo "거부: $ref 에 1MiB 넘는 파일이 있습니다: $big" >&2
    exit 1
  fi
done
exit 0
HOOK

# 큰 파일을 올려 거부되는지 보고, 시험 커밋은 되돌린다
cd /srv/lab/dev
head -c 2000000 /dev/urandom > dump.bin
git add dump.bin
git commit -qm dump
git push origin main
git reset -q --hard HEAD~1

# 훅이 도는 동안 새 객체는 임시 공간에 있고, --not --all 은 서버에 이미 있는 ref 에서 닿는 것을 빼 준다
# 맨 끝 커밋의 파일만 보면 '넣었다가 지운' 경우를 놓친다''',
})

if __name__ == '__main__':
    preview(b)
