import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 664: 단원 50(설정·패치·내부 구조)의 짝 실습 3. 공용 훅 폴더+pre-push, bundle 전체/증분 전달, notes, fsck 로 잃은 커밋 구조,
# cat-file --batch-check 로 객체 종류 세기, pack-refs 와 packed-refs 읽기, apply --reject.
# 비교한 기존 Git 터미널 세트: 52·53·54·56·94·95(-S, 브랜치 되살리기=reflog)·96·365·368·373·476·477·491(pre-commit 훅, archive, worktree)·495·504·625~628·635·
#  640(reset·revert·fsck 로 날린 blob 찾기)·486(show-origin·alias·includeIf·insteadOf·format-patch·am·apply·rev-parse·cat-file·update-ref)·
#  655(config --unset·eol·apply --3way·hash 한 개·update-index·commit-msg 훅·gc·info/exclude)·656(기초).
# 새로운 점(일부러 486·655 주제는 피했다):
#  1) core.hooksPath 로 공용 훅 폴더를 쓰고 pre-push 로 main 직접 push 만 막기(491·655 는 pre-commit·commit-msg, push 훅은 퀴즈 180 뿐)
#  2) git bundle --all 로 저장소를 파일 하나로 만들어 복제(퀴즈 180·323 뿐, 터미널 없음)
#  3) 증분 번들: 받는 쪽이 가진 지점 이후만 담아 pull(선행 조건 확인)
#  4) git notes 로 옛 커밋에 메모(해시 불변, 터미널 없음)
#  5) 640 은 fsck 로 "파일(blob)" 을 찾았다. 여기는 reflog 까지 지운 뒤 "커밋" 을 찾아 브랜치로 구조(95 는 reflog 로 되살림)
#  6) cat-file --batch-all-objects --batch-check 로 객체 종류 세기: 경량/주석 태그 차이(486·655 는 객체 하나씩 보기)
#  7) pack-refs --all 과 .git/packed-refs 읽기(486 의 update-ref·for-each-ref 와 다름)
#  8) apply --reject 로 일부 덩어리만 적용되고 .rej 가 남는 상황 수습(655 는 --3way)
# 샌드박스 linux. 작업 폴더는 /srv/lab 아래. 체크는 git -C 로 본다.

IDENT = "git config --global user.name tester && git config --global user.email tester@example.com && git config --global init.defaultBranch main"
CLEAN = "rm -rf /srv/lab /tmp/*.txt /tmp/rchk.git /tmp/scratch /tmp/_bc.out; mkdir -p /srv/lab; " + IDENT + "\n"

# 1: 공용 훅 폴더 + pre-push
HOOK = CLEAN + r"""git init -q --bare /srv/lab/remote.git
git init -q /srv/lab/work && cd /srv/lab/work
git remote add origin /srv/lab/remote.git
echo 1 > app.txt && git add . && git commit -qm '초기 버전' && git push -q origin main
git rev-parse HEAD > /srv/lab/init.sha
echo 2 >> app.txt && git commit -qam '두 번째 변경'
mkdir /srv/lab/hooks
printf '#!/bin/sh\nwhile read l_ref l_sha r_ref r_sha; do\n  if [ "$r_ref" = refs/heads/main ]; then echo "main 직접 push 금지" >&2; exit 1; fi\ndone\nexit 0\n' > /srv/lab/hooks/pre-push
"""
HOOKCP = "rm -rf /tmp/rchk.git; cp -r /srv/lab/remote.git /tmp/rchk.git; cd /srv/lab/work"

# 2: 번들 전체
BUNDLE = CLEAN + r"""git init -q /srv/lab/src && cd /srv/lab/src
echo 1 > a.txt && git add . && git commit -qm '첫 커밋' && git tag v1.0
echo 2 >> a.txt && git commit -qam '두 번째 커밋'
git switch -qc feature && echo f > f.txt && git add . && git commit -qm '기능 작업' && git switch -q main
"""

# 3: 증분 번들
INCR = CLEAN + r"""git init -q /srv/lab/hq && cd /srv/lab/hq
echo 1 > a.txt && git add . && git commit -qm '첫 릴리스'
echo 2 >> a.txt && git commit -qam '버그 수정' && git tag v1.0
cd /srv/lab && git clone -q hq office && git -C office remote remove origin
cd /srv/lab/hq
echo 3 >> a.txt && git commit -qam '기능 추가'
echo 4 >> a.txt && git commit -qam '문구 수정'
"""

# 4: notes
NOTES = CLEAN + r"""git init -q /srv/lab/app && cd /srv/lab/app
for s in '저장소 초기화' '결제 모듈 추가' '로그인 화면' '문구 수정'; do echo "$s" >> log.txt && git add . && git commit -qm "$s"; done
git rev-parse HEAD > /srv/lab/head.sha
"""

# 5: fsck 로 잃은 커밋
LOST = CLEAN + r"""git init -q /srv/lab/shop && cd /srv/lab/shop
echo a > shop.txt && git add . && git commit -qm '상점 시작'
echo b >> shop.txt && git commit -qam '목록 화면'
git switch -qc wip && printf 'card=ready\n' > payment.txt && git add . && git commit -qm 'wip: 결제 모듈 초안'
git rev-parse HEAD > /srv/lab/.wip.sha
git switch -q main && git branch -qD wip
git reflog expire --expire=now --expire-unreachable=now --all
"""

# 6: 객체 종류 세기
TYPES = CLEAN + r"""git init -q /srv/lab/rel && cd /srv/lab/rel
for i in 1 2 3; do echo $i >> r.txt && git add . && git commit -qm "릴리스 준비 $i"; done
git tag build-1 HEAD~2 && git tag build-2 HEAD~1 && git tag build-3 HEAD
git tag -a v1.0 -m '첫 릴리스' HEAD~2 && git tag -a v2.0 -m '두 번째 릴리스' HEAD
"""

# 7: pack-refs
REFS = CLEAN + r"""git init -q /srv/lab/refs && cd /srv/lab/refs
echo 1 > a.txt && git add . && git commit -qm '첫 커밋' && git tag v1
git branch release && git branch dev
echo 2 >> a.txt && git commit -qam '두 번째 커밋'
git switch -q release && echo r >> a.txt && git commit -qam '릴리스 준비' && git switch -q main
"""

# 8: apply --reject
REJ = CLEAN + r"""mkdir /tmp/scratch && cd /tmp/scratch && git init -q
printf '[server]\nport=80\nhost=0.0.0.0\nworkers=2\ntimeout=30\n[log]\nlevel=info\nfile=/var/log/app.log\nrotate=daily\n[cache]\nbackend=memory\nttl=60\nsize=100\n' > config.ini
git add . && git commit -qm base
sed -e 's/^port=80$/port=8080/' -e 's/^ttl=60$/ttl=300/' config.ini > c2 && mv c2 config.ini
git diff > /srv/lab/change.patch
cp config.ini /srv/lab/.expected.ini
git init -q /srv/lab/site && cd /srv/lab/site
printf '[server]\nport=80\nhost=0.0.0.0\nworkers=2\ntimeout=30\n[log]\nlevel=info\nfile=/var/log/app.log\nrotate=daily\n[cache]\nbackend=memory\nttl=120\nsize=100\n' > config.ini
git add . && git commit -qm '캐시 ttl 120 으로 조정'
"""

b = SetBuilder(664, 'Git 설정·패치·내부 구조 손연습 3: 공용 훅으로 main push 막기, 번들로 오프라인 전달, notes 메모, 잃은 커밋 구조, 객체 종류 세기, packed-refs, 일부만 맞는 패치',
               '앞선 손연습에서 다루지 않은 도구를 터미널에서 직접 해 봅니다. 공용 훅 폴더에 pre-push 를 걸어 main 으로의 직접 push 만 막고, 인터넷 없이 저장소와 새 커밋을 번들 파일로 옮기고, 커밋을 건드리지 않고 notes 로 메모를 붙이고, reflog 까지 지운 뒤에도 fsck 로 잃은 커밋을 찾아 브랜치로 살리고, cat-file 로 객체 종류를 세고, ref 를 packed-refs 로 묶어 읽고, 일부 덩어리만 맞는 패치를 --reject 로 수습합니다.',
               'linux', 'Git', 50, 456, '🧰',
               [{"title": "githooks 문서", "url": "https://git-scm.com/docs/githooks"}, {"title": "git bundle 문서", "url": "https://git-scm.com/docs/git-bundle"},
                {"title": "git notes 문서", "url": "https://git-scm.com/docs/git-notes"}, {"title": "git fsck 문서", "url": "https://git-scm.com/docs/git-fsck"},
                {"title": "git cat-file 문서", "url": "https://git-scm.com/docs/git-cat-file"}, {"title": "git pack-refs 문서", "url": "https://git-scm.com/docs/git-pack-refs"},
                {"title": "git apply 문서", "url": "https://git-scm.com/docs/git-apply"}], 3)

# 1
b.nt('공용 훅 폴더로 main 직접 push 막기',
     '`/srv/lab/work` 는 `/srv/lab/remote.git` 이 원격입니다. 팀 규칙은 "main 으로 바로 push 하지 않는다" 인데, 팀 공용 훅 폴더 `/srv/lab/hooks` 에 이미 그 규칙을 지키는 `pre-push` 파일이 있습니다. 이 저장소가 그 폴더의 훅을 쓰도록 만드세요. 설정이 끝나면 **main 으로의 push 는 막히고, 다른 이름의 브랜치로의 push 는 그대로 됩니다.** (훅 파일 내용은 고치지 않습니다)',
     '훅은 기본적으로 저장소 안 `.git` 의 훅 폴더에서 찾습니다. 다른 폴더를 가리키는 설정이 있고, 훅 파일은 실행할 수 있어야 합니다.',
     "cd /srv/lab/work\ngit config core.hooksPath /srv/lab/hooks\nchmod +x /srv/lab/hooks/pre-push\ngit push origin main              # main 직접 push 금지 → 거절\ngit push origin HEAD:refs/heads/hotfix   # 다른 이름은 통과\n\n# 훅 폴더를 통째로 바꾸므로 .git/hooks 의 훅은 더 이상 쓰이지 않는다. 실행 권한이 없으면 훅은 조용히 무시되고 push 가 그대로 간다",
     HOOK, [chk('이 저장소가 공용 훅 폴더를 가리킨다', 'cd /srv/lab/work && [ "$(cd "$(git config --get core.hooksPath)" 2>/dev/null && pwd -P)" = /srv/lab/hooks ]'),
            chk('main 으로의 push 가 막힌다', HOOKCP + ' && ! git push -q /tmp/rchk.git main >/tmp/p1.txt 2>&1 && [ "$(git --git-dir=/tmp/rchk.git rev-parse main)" = "$(cat /srv/lab/init.sha)" ]; r=$?; rm -rf /tmp/rchk.git; exit $r'),
            chk('다른 브랜치로의 push 는 된다', HOOKCP + ' && git push -q /tmp/rchk.git HEAD:refs/heads/hotfix >/tmp/p2.txt 2>&1 && git --git-dir=/tmp/rchk.git rev-parse -q --verify refs/heads/hotfix >/dev/null; r=$?; rm -rf /tmp/rchk.git; exit $r')])
# 2
b.nt('인터넷 없이 저장소를 통째로 옮기기',
     '인터넷이 안 되는 망으로 `/srv/lab/src` 저장소를 옮겨야 합니다. USB 에 담을 파일 하나 `/srv/lab/transfer.bundle` 을 만드세요. **main 뿐 아니라 feature 브랜치와 태그 v1.0 도 모두** 들어가야 합니다. 그다음 받는 쪽이라 생각하고 그 파일에서 `/srv/lab/copy` 로 저장소를 복제하세요.',
     'git 에는 저장소의 이력을 파일 하나로 묶어 주는 명령이 있고, 그 파일은 원격 주소처럼 복제에 쓸 수 있습니다. 담을 ref 를 정해 주지 않으면 일부만 들어갑니다.',
     "cd /srv/lab/src\ngit bundle create /srv/lab/transfer.bundle --all\ngit bundle verify /srv/lab/transfer.bundle\ngit bundle list-heads /srv/lab/transfer.bundle\ncd /srv/lab && git clone transfer.bundle copy\ngit -C copy branch -r ; git -C copy tag\n\n# main 만 지정하면 feature 와 태그는 빠진다. --all 대신 --branches --tags 도 된다",
     BUNDLE, [chk('번들 파일이 온전하다', 'git -C /srv/lab/src bundle verify /srv/lab/transfer.bundle >/dev/null 2>&1'),
              chk('번들 파일에서 복제했다', 'git -C /srv/lab/copy config --get remote.origin.url | grep -q "transfer\\.bundle$"'),
              chk('브랜치와 태그가 모두 따라왔다', 'S=/srv/lab/src; C=/srv/lab/copy; [ "$(git -C $C rev-parse origin/feature)" = "$(git -C $S rev-parse feature)" ] && [ "$(git -C $C rev-parse v1.0)" = "$(git -C $S rev-parse v1.0)" ] && [ "$(git -C $C rev-parse origin/main)" = "$(git -C $S rev-parse main)" ]')])
# 3
b.nt('새 커밋만 담은 번들로 지점 저장소 갱신',
     '본사 저장소 `/srv/lab/hq` 에는 태그 v1.0 이후 커밋 두 개가 더 생겼습니다. 지점 저장소 `/srv/lab/office` 는 v1.0 까지만 가지고 있고, 본사와는 연결되어 있지 않습니다. **v1.0 이후의 새 커밋만 담은** 번들 `/srv/lab/update.bundle` 을 만들어(전체 이력을 다시 담지 않습니다), 지점 저장소의 main 이 본사 main 과 같은 커밋이 되게 하세요.',
     '번들에도 "이 지점 이후만" 이라는 범위를 줄 수 있고, 그런 번들은 받는 쪽에 그 지점이 있어야 풀립니다. 받는 쪽에서는 파일 경로를 원격처럼 써서 가져옵니다.',
     "cd /srv/lab/hq\ngit bundle create /srv/lab/update.bundle v1.0..main\ncd /srv/lab/office\ngit bundle verify /srv/lab/update.bundle   # 필요한 앞선 커밋이 있는지 확인\ngit pull /srv/lab/update.bundle main\ngit log --oneline\n\n# 번들 앞머리에 '-해시' 로 적힌 줄이 선행 조건이다. 받는 쪽에 그 커밋이 없으면 verify 가 실패한다",
     INCR, [chk('번들 파일이 있고 선행 조건이 달려 있다', 'head -c 2000 /srv/lab/update.bundle > /tmp/hdr.txt 2>/dev/null; grep -aq "^-[0-9a-f]\\{40\\}" /tmp/hdr.txt'),
            chk('번들이 지점 저장소에서 풀리고 거기서 가져왔다', 'git -C /srv/lab/office bundle verify /srv/lab/update.bundle >/dev/null 2>&1 && grep -q "update\\.bundle" /srv/lab/office/.git/FETCH_HEAD'),
            chk('지점 main 이 본사 main 과 같다', '[ "$(git -C /srv/lab/office rev-parse HEAD)" = "$(git -C /srv/lab/hq rev-parse main)" ]')])
# 4
b.nt('옛 커밋에 리뷰 메모 붙이기',
     '`/srv/lab/app` 에서 커밋 "결제 모듈 추가" 에 `리뷰 완료: 김대리` 라는 메모를 붙이세요. 이미 팀이 가져간 이력이라 **커밋 해시가 바뀌면 안 되고**(메시지를 고치지 않습니다), 메모는 **그 커밋 하나에만** 붙어야 합니다.',
     '커밋 객체 밖에 따로 메모를 저장해 주는 명령이 있습니다. 대상 커밋을 지정하지 않으면 맨 위 커밋에 붙습니다.',
     "cd /srv/lab/app\nh=$(git log --grep='결제 모듈 추가' -1 --format=%H)\ngit notes add -m '리뷰 완료: 김대리' $h\ngit notes show $h\ngit log --oneline --notes\n\n# 메모는 refs/notes/commits 에 따로 저장되어 커밋 해시가 그대로다. 이 ref 는 push 할 때 따로 올려야 한다",
     NOTES, [chk('그 커밋에 메모가 붙었다', 'A=/srv/lab/app; [ "$(git -C $A notes show $(git -C $A log --grep="결제 모듈 추가" -1 --format=%H) 2>/dev/null)" = "리뷰 완료: 김대리" ]'),
             chk('커밋 이력은 그대로다', '[ "$(git -C /srv/lab/app rev-parse HEAD)" = "$(cat /srv/lab/head.sha)" ]'),
             chk('메모는 그 커밋 하나에만 있다', '[ "$(git -C /srv/lab/app notes list | wc -l)" -eq 1 ]')])
# 5
b.nt('reflog 까지 지워진 커밋 구조하기',
     '`/srv/lab/shop` 에서 동료가 wip 브랜치의 커밋 "wip: 결제 모듈 초안" 을 브랜치째 지웠고, reflog 도 정리해 버렸습니다. `git log --all` 이나 `git reflog` 로는 보이지 않습니다. 저장소 안에 객체는 아직 남아 있습니다. 그 커밋을 찾아 **`rescued`** 라는 브랜치로 되살리세요. (main 은 그대로 둡니다)',
     '어느 이름에도 연결되지 않은 객체를 찾아 주는 점검 명령이 있습니다. 찾은 커밋 해시에 브랜치 이름을 붙이면 됩니다.',
     "cd /srv/lab/shop\ngit fsck --lost-found | grep commit\n# dangling commit <해시>\nh=$(git fsck --lost-found 2>/dev/null | awk '/dangling commit/{print $3}')\ngit show $h\ngit branch rescued $h\ngit log --oneline rescued\n\n# 640 의 fsck 는 add 만 한 blob 을 찾았다. 커밋은 branch 로 이름만 붙이면 이력이 통째로 돌아온다. gc 가 돌면 이 객체도 사라진다",
     LOST, [chk('rescued 브랜치가 있다', 'git -C /srv/lab/shop rev-parse -q --verify refs/heads/rescued >/dev/null'),
            chk('잃었던 그 커밋이다', '[ "$(git -C /srv/lab/shop rev-parse -q --verify refs/heads/rescued)" = "$(cat /srv/lab/.wip.sha)" ] && [ "$(git -C /srv/lab/shop show rescued:payment.txt)" = "card=ready" ]'),
            chk('main 은 그대로다', '[ "$(git -C /srv/lab/shop log -1 --format=%s main)" = "목록 화면" ]')])
# 6
b.nt('객체 종류별로 세어 태그의 정체 밝히기',
     '`/srv/lab/rel` 에는 태그가 다섯 개 있습니다(`git tag` 로 보입니다). 하지만 그중 일부는 **이름표(ref)일 뿐 객체가 아닙니다.** 저장소의 모든 객체를 종류별로 훑어, 종류가 **tag 인 객체가 몇 개인지** 숫자만 `/tmp/tag-objects.txt` 에 적으세요. 또 태그 `v2.0` 이 가리키는 **태그 객체 자신의 해시**(커밋 해시가 아닙니다)를 `/tmp/v2-tag.txt` 에 적으세요.',
     '모든 객체를 한 줄에 하나씩 "해시 종류 크기" 로 보여 주는 cat-file 옵션 조합이 있습니다. 태그 이름을 해시로 바꿀 때는 어디까지 따라가 풀지 정할 수 있습니다.',
     "cd /srv/lab/rel\ngit cat-file --batch-all-objects --batch-check > /tmp/all.out\ncut -d' ' -f2 /tmp/all.out | sort | uniq -c\nawk '$2==\"tag\"{c++} END{print c}' /tmp/all.out > /tmp/tag-objects.txt\ngit rev-parse v2.0 > /tmp/v2-tag.txt\n\n# 경량 태그(build-*)는 .git/refs/tags 의 파일일 뿐 객체가 없다. 주석 태그(-a)만 tag 객체가 생긴다. v2.0^{commit} 은 커밋 해시다",
     TYPES, [chk('tag 객체 수를 적었다', 'cd /srv/lab/rel && git cat-file --batch-all-objects --batch-check > /tmp/_bc.out && n=$(awk \'$2=="tag"{c++} END{print c+0}\' /tmp/_bc.out) && [ "$(tr -d " \\n" < /tmp/tag-objects.txt)" = "$n" ]; r=$?; rm -f /tmp/_bc.out; exit $r'),
             chk('v2.0 태그 객체의 해시를 적었다', '[ "$(tr -d " \\n" < /tmp/v2-tag.txt)" = "$(git -C /srv/lab/rel rev-parse v2.0)" ]')])
# 7
b.nt('ref 를 묶어서 packed-refs 에서 직접 읽기',
     '`/srv/lab/refs` 저장소의 브랜치와 태그는 지금 `.git/refs` 아래 **파일 하나씩**으로 저장돼 있습니다. 이 ref 들을 **브랜치까지 모두** `.git/packed-refs` 파일 하나로 묶어 `.git/refs/heads` 아래에는 파일이 남지 않게 하세요. 그런 다음 release 브랜치의 해시를 **packed-refs 파일에서 찾아** `/tmp/release.txt` 에 적으세요.',
     '기본 동작으로는 태그만 묶입니다. 브랜치까지 묶는 옵션을 쓰고, 묶은 뒤에는 풀린 ref 파일이 정리되는지 확인하세요.',
     "cd /srv/lab/refs\ngit pack-refs --all --prune\nfind .git/refs/heads -type f      # 아무것도 안 나온다\ncat .git/packed-refs\ngrep ' refs/heads/release$' .git/packed-refs | cut -d' ' -f1 > /tmp/release.txt\n\n# --all 없이 git pack-refs 만 하면 태그만 묶인다. 묶인 ref 도 rev-parse·branch 는 똑같이 읽는다. 브랜치를 새로 만들면 다시 파일 하나로 생긴다",
     REFS, [chk('브랜치 ref 가 packed-refs 로 묶였다', 'R=/srv/lab/refs/.git; [ -z "$(find $R/refs/heads -type f)" ] && grep -q " refs/heads/release$" $R/packed-refs && grep -q " refs/heads/dev$" $R/packed-refs'),
            chk('release 의 해시를 적었다', '[ "$(tr -d " \\n" < /tmp/release.txt)" = "$(git -C /srv/lab/refs rev-parse release)" ]'),
            chk('저장소가 정상으로 읽힌다', '[ "$(git -C /srv/lab/refs log -1 --format=%s release)" = "릴리스 준비" ] && [ "$(git -C /srv/lab/refs rev-parse HEAD)" = "$(git -C /srv/lab/refs rev-parse main)" ]')])
# 8
b.nt('일부 덩어리만 맞는 패치 수습하기',
     '`/srv/lab/site` 에 패치 `/srv/lab/change.patch` 를 적용해야 합니다. 패치는 config.ini 의 `port` 를 8080 으로, `ttl` 을 300 으로 바꿉니다. 그런데 그사이 누가 `ttl` 을 120 으로 바꿔 커밋해서 **ttl 덩어리는 맞지 않습니다.** 맞는 덩어리는 패치로 적용하고, 맞지 않는 덩어리는 직접 손으로 반영해 `port=8080`·`ttl=300` 이 둘 다 들어가게 하세요. 끝났을 때 **실패한 덩어리를 담은 임시 파일이 남아 있으면 안 됩니다.**',
     '패치 적용은 기본적으로 하나라도 안 맞으면 통째로 취소됩니다. 맞는 덩어리만 먼저 적용하고 안 맞는 것은 따로 파일로 남기는 옵션이 있습니다.',
     "cd /srv/lab/site\ngit apply --reject /srv/lab/change.patch   # port 덩어리만 적용되고 config.ini.rej 가 생긴다\ncat config.ini.rej                         # 못 들어간 ttl 덩어리\nsed -i 's/^ttl=120$/ttl=300/' config.ini\nrm config.ini.rej\ncat config.ini\n\n# 옵션 없이 git apply 하면 실패한 시점에 아무것도 적용하지 않는다(원자적). --3way 는 충돌 표시로 푸는 방법(655)이다",
     REJ, [chk('두 값이 모두 반영됐다', 'cmp -s /srv/lab/site/config.ini /srv/lab/.expected.ini'),
           chk('실패 조각 파일이 남지 않았다', '[ -z "$(find /srv/lab/site -path /srv/lab/site/.git -prune -o \\( -name "*.rej" -o -name "*.orig" \\) -print)" ]'),
           chk('패치 파일은 그대로다', 'grep -q "^+port=8080$" /srv/lab/change.patch && grep -q "^+ttl=300$" /srv/lab/change.patch')])
# 9
b.choice('notes 의 메모는 push 하면?', '커밋에 `git notes add` 로 메모를 붙인 뒤 `git push origin main` 을 했습니다. 받는 쪽 팀원이 pull 했을 때 그 메모는 어떻게 될까요?', '4번 실습에서 메모가 커밋 객체 안이 아니라 어디에 저장됐는지 떠올려 보세요.',
         ["따로 refs/notes 를 지정해 올려야 한다", "커밋을 올리면 붙어 있던 메모도 항상 함께 올라가 받아진다", "메모가 커밋 메시지 끝에 합쳐져 같은 커밋으로 올라간다", "메모가 붙은 커밋이 있으면 원격 저장소가 push 를 거절한다"], 0,
         '메모는 커밋 객체가 아니라 `refs/notes/commits` 라는 별도의 ref 에 저장됩니다. 그래서 커밋 해시가 안 바뀌는 대신, 브랜치를 push 해도 메모는 따라가지 않습니다. `git push origin refs/notes/commits` 로 올리고 받는 쪽도 `git fetch origin refs/notes/commits:refs/notes/commits` 로 가져와야 합니다. 메시지에 합쳐지지도 않고, 메모 때문에 push 가 거절되지도 않습니다.')
# 10
b.fill('객체 이름·종류·크기만 한 줄씩', '저장소의 모든 객체(커밋·트리·blob·태그)를 내용은 빼고 **"해시 종류 크기" 한 줄씩** 보여 주는 명령을 완성하세요.', '6번 실습에서 쓴 두 옵션 중 뒤쪽입니다. 내용까지 출력하는 옵션과 헷갈리지 마세요.',
       'git cat-file --batch-all-objects {0}', ['--batch-check', '--batch', '-p', '-t', '--filters'], [0],
       '`--batch-all-objects` 는 대상을 "저장소의 모든 객체" 로 넓히고, `--batch-check` 는 객체마다 해시·종류·크기만 한 줄 출력합니다. `--batch` 는 내용까지 이어 출력하고, `-p`·`-t` 는 객체 하나를 인자로 받는 옵션이라 모든 객체를 훑는 데 쓰지 못합니다.')
# 11
b.order('번들로 새 커밋만 전달하는 순서', '인터넷이 안 되는 지점 저장소에 본사의 새 커밋만 번들 파일로 전달하는 순서입니다. 번들은 풀기 전에 받는 쪽에서 먼저 검증합니다. 올바른 순서로 놓으세요.', '무엇을 담을지 알아야 번들을 만들 수 있고, 번들을 푸는 건 맨 마지막입니다.',
        ['git pull 로 번들 파일에서 새 커밋을 가져온다', '본사에서 그 지점 이후만 담아 git bundle create 로 파일을 만든다', '받는 쪽에서 git bundle verify 로 필요한 앞선 커밋이 있는지 확인한다', '받는 쪽이 가진 마지막 태그나 커밋이 무엇인지 확인한다', '파일을 USB 등으로 받는 쪽에 옮긴다'], [3, 1, 4, 2, 0],
        '받는 쪽이 어디까지 가졌는지 알아야 그 이후만 담을 수 있습니다. 번들을 만들어 옮긴 뒤 받는 쪽에서 `verify` 로 선행 조건(앞선 커밋)이 있는지 확인하고 `pull` 이나 `fetch` 로 가져옵니다. 선행 조건이 없는 번들은 `verify` 에서 실패하므로, 풀기 전에 확인하면 엉뚱한 저장소에 적용하는 실수를 막을 수 있습니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    5: '''cd /srv/lab/shop

# 어디에도 연결되지 않은 커밋을 찾는다. 'dangling commit 해시' 가 보인다
git fsck --lost-found

''' + EX + '''# 찾던 커밋이 맞는지 보고 브랜치 이름을 붙인다
git show 5cb6800
git branch rescued 5cb6800
git log --oneline rescued

# 640 의 fsck 는 add 만 한 blob 을 찾았다. 커밋은 branch 로 이름만 붙이면 이력이 통째로 돌아온다. gc 가 돌면 이 객체도 사라진다''',
})

if __name__ == '__main__':
    preview(b)
