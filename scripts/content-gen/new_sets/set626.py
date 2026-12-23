import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 626: Git 상황집 2 — 원격·병합 사고에서 빠져나오기. 근거: docs/research/content_gap_2026-11-19/gap_git.md 필수(Git 상황집 2)
# 샌드박스 linux. 원격은 로컬 bare 저장소(/tmp/remote.git), 내 작업 폴더는 /tmp/proj, 팀원 작업 폴더는 /tmp/mate.
# 세트 56·95 가 퀴즈로만 다룬 원격 사고(병합 되돌리기, 강제 push)와 새 사고(작성자, 줄바꿈, 지워진 원격 브랜치, 지운 stash)를 직접 겪는다.

BASE = """git config --global user.name tester && git config --global user.email tester@example.com && git config --global init.defaultBranch main
rm -rf /tmp/remote.git /tmp/proj /tmp/mate /tmp/*.txt /tmp/*.log
git init -q --bare /tmp/remote.git
git clone -q /tmp/remote.git /tmp/proj 2>/dev/null
cd /tmp/proj && printf 'app\\n' > README.md && git add . && git commit -qm 'init' && git push -q origin main
"""

S1 = BASE + """cd /tmp/proj
git switch -q -c feature && printf 'bad\\n' > bad.txt && git add bad.txt && git commit -qm 'add bad feature'
git switch -q main && printf 'good\\n' > good.txt && git add good.txt && git commit -qm 'add good'
git merge -q --no-ff -m 'Merge feature' feature && git push -q origin main
git branch -q -D feature
cd /tmp
true"""

S2 = BASE + """cd /tmp/proj
for f in a b c; do printf '%s\\n' $f > $f.txt; git add $f.txt; git commit -qm "add $f"; done
git push -q origin main
git reset -q --hard HEAD~2 && git push -q -f origin main 2>/dev/null
cd /tmp
true"""

S3 = BASE + """cd /tmp/proj
printf 'report\\n' > report.txt && git add report.txt && git commit -qm 'add report'
cd /tmp
true"""

S4 = BASE + """cd /tmp/proj
printf 'host=db1\\nport=3306\\ntimeout=30\\nuser=app\\nlog=info\\n' > app.conf && git add app.conf && git commit -qm 'add app.conf' && git push -q origin main
sed -i 's/^timeout=30$/timeout=60/' app.conf
sed -i 's/$/\\r/' app.conf
cd /tmp
true"""

S5 = BASE + """cd /tmp/proj
for br in feature/a feature/b; do git switch -q -c $br main && printf '%s\\n' $br > f.txt && git add f.txt && git commit -qm "work $br" && git push -q origin $br; done
git switch -q main
git clone -q /tmp/remote.git /tmp/mate 2>/dev/null && git -C /tmp/mate push -q origin --delete feature/a
git -C /tmp/proj branch -q -D feature/a feature/b
cd /tmp
true"""

S6 = BASE + """cd /tmp/proj
printf 'half done\\n' > wip.txt && git add wip.txt
git stash push -q -m 'wip login'
git stash drop > /tmp/drop.log
cd /tmp
true"""

R = 'git --git-dir=/tmp/remote.git'

b = SetBuilder(626, 'Git 상황집 2: 원격·병합 사고에서 빠져나오기 — 병합 되돌리기, 잘못된 강제 push, 작성자, 줄바꿈, 지워진 원격 브랜치, 지운 stash',
               '이미 원격에 올린 뒤에 생긴 사고는 혼자 쓰는 저장소보다 조심해서 풀어야 합니다. 잘못 병합해 push 한 기능을 이력을 지우지 않고 되돌리고, 실수한 강제 push 로 사라진 커밋을 되살리고, 잘못된 메일로 남긴 커밋을 고치고, 줄바꿈 문자 때문에 파일 전체가 바뀐 것처럼 보이는 diff 를 바로잡고, 원격에서 지워진 브랜치를 정리하고, 실수로 지운 stash 를 되살립니다.',
               'linux', 'Git', 17, 991, '🚑',
               [{"title": "git revert 문서", "url": "https://git-scm.com/docs/git-revert"}, {"title": "git reflog 문서", "url": "https://git-scm.com/docs/git-reflog"}, {"title": "gitattributes 문서", "url": "https://git-scm.com/docs/gitattributes"}, {"title": "git stash 문서", "url": "https://git-scm.com/docs/git-stash"}], 5)

b.nt('push 한 병합 되돌리기', '`/tmp/proj` 의 main 에 `feature` 브랜치를 병합한 커밋(`Merge feature`)을 이미 원격에 push 했는데, 그 기능(`bad.txt`)이 문제를 일으킵니다. 다른 사람이 이미 받아 갔을 수 있으므로 **이력을 지우지 말고**, 병합으로 들어온 변경만 되돌리는 새 커밋을 만들어 원격 main 에 push 하세요. (main 에 따로 들어온 `good.txt` 는 남깁니다)',
     '병합 커밋은 부모가 둘이라, 되돌릴 때 어느 부모 쪽을 기준으로 남길지 번호로 알려 줘야 합니다. `git log --graph` 로 병합 커밋을 찾아보세요.',
     "cd /tmp/proj\ngit log --oneline --graph -5\ngit revert -m 1 --no-edit HEAD\ngit push origin main\n\n# -m 1 은 첫 번째 부모(병합할 때 있던 main)를 기준으로 남기고, 두 번째 부모(feature)에서 들어온 변경을 되돌린다",
     S1, [chk('원격 main 에 bad.txt 가 없다', '! ' + R + ' cat-file -e main:bad.txt 2>/dev/null'),
          chk('원격 main 에 good.txt 가 남아 있다', R + ' cat-file -e main:good.txt'),
          chk('병합 커밋이 이력에 남아 있다', R + ' log --format=%s main | grep -qx "Merge feature"')])

b.nt('실수한 강제 push 되살리기', '`/tmp/proj` 에서 커밋 두 개를 버리려고 `reset --hard HEAD~2` 를 하고 `push -f` 까지 했는데, 버리면 안 되는 커밋이었습니다. 지금 원격 main 에서 `add b`, `add c` 가 사라졌습니다. 내 저장소에 남은 기록을 이용해 **main 을 강제 push 전 상태로 되돌리고** 원격 main 에도 다시 올리세요.',
     '브랜치가 지나온 위치는 저장소의 기록에 남아 있습니다. 그 기록에서 reset 바로 전 위치를 찾으세요.',
     "cd /tmp/proj\ngit reflog -5\ngit reset --hard main@{1}\ngit push origin main\n\n# reflog 는 내 저장소에만 있다. 원격에서 사라진 커밋은 그 커밋을 가진 사람(push 한 사람이나 미리 받아 둔 팀원)의 저장소에서만 되살릴 수 있다",
     S2, [chk('원격 main 의 마지막 커밋이 강제 push 전과 같다', '[ "$(' + R + ' log -1 --format=%s main)" = "add c" ]'),
          chk('사라졌던 커밋이 모두 돌아왔다', R + ' log --format=%s main | grep -qx "add b" && ' + R + ' log --format=%s main | grep -qx "add c"')])

b.nt('잘못된 메일로 남긴 커밋 고치기', '`/tmp/proj` 는 회사 메일 `me@example.com` 으로 커밋해야 하는 저장소인데, 전역 설정(`tester@example.com`)으로 마지막 커밋 `add report` 를 만들었습니다. 아직 push 하지 않았습니다. **이 저장소에만** `user.email` 을 `me@example.com` 으로 설정하고, 마지막 커밋의 작성자 메일도 고치세요. (전역 설정은 그대로, 커밋 제목과 내용도 그대로)',
     '설정 범위를 정하는 옵션이 있습니다. 마지막 커밋은 고쳐 쓸 수 있고, 그때 작성자를 지금 설정으로 다시 정하는 옵션이 있습니다.',
     "cd /tmp/proj\ngit config user.email me@example.com\ngit commit --amend --reset-author --no-edit\ngit log -1 --format='%an <%ae> %s'\n\n# git config 는 범위를 주지 않으면 --local(이 저장소)이다. 이미 push 한 커밋이면 이력이 바뀌므로 함께 쓰는 브랜치에서는 하지 않는다",
     S3, [chk('이 저장소의 메일이 회사 메일이다', '[ "$(git -C /tmp/proj config --local user.email)" = me@example.com ]'),
          chk('마지막 커밋의 작성자 메일이 회사 메일이다', '[ "$(git -C /tmp/proj log -1 --format=%ae)" = me@example.com ]'),
          chk('전역 설정은 그대로다', '[ "$(git config --global user.email)" = tester@example.com ]'),
          chk('커밋 제목과 내용이 그대로다', '[ "$(git -C /tmp/proj log -1 --format=%s)" = "add report" ] && [ "$(git -C /tmp/proj show HEAD:report.txt)" = report ] && [ "$(git -C /tmp/proj rev-list --count HEAD)" = 2 ]')])

b.nt('파일 전체가 바뀐 것처럼 보이는 diff', '`/tmp/proj/app.conf` 에서 3번째 줄(`timeout`) 하나만 고쳤는데, `git diff` 는 파일의 **모든 줄**이 바뀌었다고 합니다. 편집기가 줄 끝 문자를 Windows 형식(CRLF)으로 바꿔 저장했기 때문입니다. **실제 수정은 살리고** 줄 끝 문자만 원래(LF)대로 되돌려, `git diff` 에 3번째 줄만 바뀐 것으로 나오게 하세요. (작업 폴더에서만 고치고 `git add`·커밋은 하지 않습니다)',
     '`cat -A` 로 줄 끝에 보이지 않는 문자가 있는지 보세요. 각 줄 끝의 그 문자만 지우면 됩니다.',
     "cd /tmp/proj\ngit diff --stat\ncat -A app.conf | head -3\nsed -i 's/\\r$//' app.conf\ngit diff\n\n# 팀 전체에 같은 규칙을 걸려면 저장소에 .gitattributes(예: * text=auto)를 둔다. 개인 설정 core.autocrlf 는 사람마다 다를 수 있다",
     S4, [chk('줄 끝에 CR 문자가 없다', '[ -s /tmp/proj/app.conf ] && ! grep -q "$(printf "\\r")" /tmp/proj/app.conf'),
          chk('실제 수정이 남아 있다', '[ "$(sed -n 3p /tmp/proj/app.conf)" = timeout=60 ]'),
          chk('diff 에 한 줄만 바뀌었다', '[ "$(git -C /tmp/proj diff --numstat -- app.conf)" = "$(printf "1\\t1\\tapp.conf")" ]')])

b.nt('원격에서 지워진 브랜치 정리', '팀원이 다 쓴 원격 브랜치 `feature/a` 를 지웠는데, `/tmp/proj` 에서 `git branch -r` 을 보면 `origin/feature/a` 가 아직 남아 있습니다. 원격에서 지워진 브랜치의 **원격 추적 브랜치만** 정리하세요. (원격에 남아 있는 `origin/feature/b` 는 그대로)',
     '받아 오기를 할 때, 원격에 더 이상 없는 원격 추적 브랜치를 함께 지우는 옵션이 있습니다.',
     "cd /tmp/proj\ngit branch -r\ngit fetch --prune\ngit branch -r\n\n# git remote prune origin 도 같은 일을 한다. 늘 정리하려면 git config fetch.prune true",
     S5, [chk('지워진 원격 브랜치의 추적 브랜치가 없다', '! git -C /tmp/proj rev-parse --verify -q refs/remotes/origin/feature/a >/dev/null'),
          chk('남아 있는 원격 브랜치는 그대로다', 'git -C /tmp/proj rev-parse --verify -q refs/remotes/origin/feature/b >/dev/null')])

b.nt('실수로 지운 stash 되살리기', '`/tmp/proj` 에서 하던 작업(`wip.txt`)을 stash 에 넣어 두었는데, 실수로 `git stash drop` 을 해 버렸습니다. 그때 화면에 나온 메시지가 `/tmp/drop.log` 에 남아 있습니다. 지운 stash 의 변경을 **작업 폴더에 다시 꺼내** `wip.txt` 를 되살리세요.',
     'drop 메시지에 지운 stash 의 커밋 해시가 적혀 있습니다. stash 를 꺼내는 명령은 stash 이름 대신 해시도 받습니다.',
     "cd /tmp/proj\ncat /tmp/drop.log\nsha=$(sed -n 's/.*(\\([0-9a-f]*\\)).*/\\1/p' /tmp/drop.log)\ngit stash apply \"$sha\"\ncat wip.txt\n\n# 메시지를 놓쳤다면 git fsck --unreachable | grep commit 으로 주인 없는 커밋을 찾아 git show 로 확인한다. gc 로 지워지기 전까지만 가능하다. 내용을 손으로 다시 쓰는 것은 되살리기가 아니다",
     S6, [chk('작업 폴더에 wip.txt 가 돌아왔다', '[ "$(cat /tmp/proj/wip.txt 2>/dev/null)" = "half done" ]')])

b.choice('되돌린 병합을 다시 넣을 때', '앞에서 `revert -m 1` 로 되돌린 `feature` 를 고친 뒤 다시 main 에 넣으려고 같은 브랜치를 다시 merge 했더니, 예전 변경이 들어오지 않았습니다. 이유와 해결로 알맞은 것은?', 'revert 가 병합 기록까지 지우는지 생각해 보세요.',
         ['예전 커밋은 이미 병합된 것으로 보므로 revert 커밋을 다시 revert 한다', 'merge 가 실패한 것이므로 --force 로 다시 merge 하면 된다', 'revert 커밋이 브랜치를 지웠으므로 feature 를 새로 만들어야 한다', 'reflog 가 비어 있어서이므로 gc 를 먼저 실행한 뒤 merge 한다'], 0,
         'revert 는 변경만 되돌릴 뿐 병합 기록은 남기므로, Git 은 feature 의 예전 커밋이 이미 main 에 있다고 봅니다. 다시 넣으려면 revert 커밋을 revert 한 뒤 새 수정을 병합합니다.')

b.choice('줄바꿈 규칙을 저장소에 두는 이유', '줄바꿈 문제를 막으려고 각자 `core.autocrlf` 를 설정하는 대신 저장소에 `.gitattributes` 를 커밋하는 이유로 알맞은 것은?', '각 설정이 어디에 저장되고, 다른 사람에게 어떻게 전달되는지 생각해 보세요.',
         ['저장소와 함께 배포돼 누가 받든 같은 규칙이 적용된다', '개인 설정보다 처리 속도가 빨라 큰 저장소에 유리하다', '이미 커밋된 파일의 줄바꿈을 과거 이력까지 고쳐 준다', 'Windows 에서만 읽히는 설정이라 리눅스 사용자는 영향이 없다'], 0,
         '`.gitattributes` 는 저장소에 커밋되므로 모든 사람에게 같은 규칙이 적용됩니다. `core.autocrlf` 는 사람마다 값이 달라 섞이면 다시 전체 줄이 바뀌는 diff 가 생깁니다. 과거 이력은 바꾸지 않습니다.')

b.choice('강제 push 로 사라진 커밋', '누군가 강제 push 로 원격 main 의 커밋 몇 개를 지웠습니다. 그 커밋을 되살릴 수 있는 곳으로 알맞은 것은?', '원격 저장소에는 reflog 가 없다고 가정합니다.',
         ["push 한 사람의 reflog 나 그 커밋을 받아 둔 팀원의 저장소", "원격 저장소가 강제 push 때마다 자동으로 만들어 두는 브랜치별 백업 폴더", "강제 push 를 실행한 명령의 출력에 그대로 담겨 남아 있는 커밋 내용", "어디에도 남지 않으므로 지워진 커밋을 처음부터 다시 만들어야 한다"], 0,
         '커밋은 그것을 가진 저장소에 남아 있습니다. push 한 사람은 reflog 로, 미리 fetch 해 둔 팀원은 origin/main 이나 자기 main 에서 찾아 다시 push 하면 됩니다.')

b.fill('병합 되돌리기의 부모 번호', '`/tmp/proj` 의 HEAD 는 main 에 `feature` 를 병합한 커밋입니다. 병합하기 전의 main 을 기준으로 남기고 feature 에서 들어온 변경을 되돌리려 합니다. 빈칸을 채우세요.', '병합 커밋의 부모 중 병합을 실행한 쪽(그때의 현재 브랜치)이 몇 번째로 기록되는지 떠올려 보세요.',
       'git revert -m {0} HEAD', ['1', '2', '0', '3'], [0],
       '병합을 실행한 브랜치(main)가 첫 번째 부모, 병합해 온 브랜치(feature)가 두 번째 부모입니다. `-m 1` 은 첫 번째 부모를 기준으로 두고 feature 쪽 변경을 되돌립니다. 부모가 둘뿐이라 0·3 은 오류입니다.')

b.order('강제 push 사고 복구 순서', '공유 브랜치 main 에 강제 push 사고가 났습니다. **피해가 더 커지지 않게 먼저 막은 뒤** 커밋을 되찾아 복구하고 팀에 알리는 순서로 놓으세요.', '되찾기 전에 다른 사람이 그 위에 더 올리지 않게 해야 합니다.',
        ['되찾은 위치로 브랜치를 되돌린다', '팀에 알려 main 에 push 를 멈추게 한다', '팀원에게 다시 받아 맞추라고 안내한다', 'reflog 나 팀원 저장소에서 사라진 커밋을 찾는다', '원격 main 에 다시 push 한다'], [1, 3, 0, 4, 2],
        '먼저 push 를 멈추게 해 피해를 막고, 사라진 커밋을 찾아 브랜치를 되돌리고, 원격에 다시 올린 뒤, 팀원이 각자 맞추게 안내합니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    6: '''cd /tmp/proj

# 괄호 안의 긴 글자가 지운 stash 의 커밋 해시다
cat /tmp/drop.log

''' + EX + '''# stash 이름 대신 해시를 줘서 꺼낸다 (앞 7글자만 적어도 된다)
git stash apply aa962b6
cat wip.txt

# 메시지를 놓쳤다면 git fsck --unreachable | grep commit 으로 주인 없는 커밋을 찾아 git show 로 확인한다. gc 로 지워지기 전까지만 가능하다. 내용을 손으로 다시 쓰는 것은 되살리기가 아니다''',
})

if __name__ == '__main__':
    preview(b)
