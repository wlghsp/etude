import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 640: Git 되돌리기 손연습 — reset 세 모드, ORIG_HEAD, 특정 커밋의 파일 하나 복원, 여러 커밋 한 번에 revert, revert 충돌, fsck 로 잃은 파일 찾기.
# 근거: docs/specs/spec_unit_split_round5.md (되돌리기와 복구 단원 3개 → 채우기). 56(restore·reset --soft·revert·stash·reflog 기본), 95·626(상황집)과 겹치지 않게 했다.
# 샌드박스 linux. 저장소는 /tmp/proj. 체크는 git -C /tmp/proj 로 본다.

G = 'git -C /tmp/proj'
BASE = """git config --global user.name tester && git config --global user.email tester@example.com && git config --global init.defaultBranch main
rm -rf /tmp/proj /tmp/*.txt
git init -q /tmp/proj && cd /tmp/proj
printf 'port=80\\n' > config.txt && printf 'v1\\n' > app.txt && git add . && git commit -qm 'v1: 처음 설정' && git tag v1
printf 'port=8080\\ndebug=true\\n' > config.txt && git commit -qam 'config: 포트 8080'
printf 'v2\\n' > app.txt && git commit -qam 'app: v2'
printf 'v3\\n' > app.txt && printf 'port=9090\\ndebug=true\\n' > config.txt && git commit -qam 'app v3, 포트 9090'
"""
# HEAD 에서 n 번째 앞 커밋의 제목
SUBJ = lambda ref: G + f" log -1 --format=%s {ref}"

b = SetBuilder(640, 'Git 되돌리기 손연습: reset 세 모드 비교, 직전 위치로 되살리기, 파일 하나만 옛 버전으로, 여러 커밋 한 번에 revert, revert 충돌, 잃은 파일 찾기',
               '되돌리는 방법은 여러 가지이고, 무엇을 남기고 무엇을 버리는지가 다릅니다. reset 의 soft·mixed·hard 가 커밋·스테이징·작업 폴더 중 어디까지 되돌리는지 직접 비교하고, reset --hard 직후 직전 위치로 되살리기, 특정 커밋의 파일 하나만 옛 내용으로 꺼내기, 이미 공유한 커밋 여러 개를 revert 하나로 되돌리기, revert 충돌 풀기, 커밋하지 않고 날린 파일을 fsck 로 찾기까지 손으로 해 봅니다.',
               'linux', 'Git', 17, 441, '⏪',
               [{"title": "git reset 문서", "url": "https://git-scm.com/docs/git-reset"}, {"title": "git restore 문서", "url": "https://git-scm.com/docs/git-restore"}, {"title": "git revert 문서", "url": "https://git-scm.com/docs/git-revert"}, {"title": "git fsck 문서", "url": "https://git-scm.com/docs/git-fsck"}], 2)

# 1
b.nt('커밋만 취소하고 변경은 작업 폴더에',
     '`/tmp/proj` 의 마지막 커밋 "app v3, 포트 9090" 을 **커밋만 취소**하세요. 바꾼 내용(app.txt, config.txt)은 **작업 폴더에 그대로** 남기되, **스테이징에는 올라가 있지 않아야** 합니다. 다시 나눠서 커밋하려는 것입니다.',
     'reset 의 세 모드(soft·mixed·hard)는 커밋·스테이징·작업 폴더 중 어디까지 되돌리는지가 다릅니다. "스테이징까지는 되돌리고 파일은 남기는" 모드를 고르세요.',
     "cd /tmp/proj\ngit reset HEAD~1        # 기본이 --mixed\ngit status --short\ncat app.txt config.txt\n\n# --soft: 커밋만 취소(스테이징에 남음) / --mixed: 스테이징도 취소(파일은 남음) / --hard: 파일까지 버림",
     BASE, [chk('마지막 커밋이 취소됐다', '[ "$(' + SUBJ('HEAD') + ')" = "app: v2" ]'),
            chk('바꾼 내용이 작업 폴더에 남았다', 'grep -qx v3 /tmp/proj/app.txt && grep -qx port=9090 /tmp/proj/config.txt'),
            chk('스테이징에는 아무것도 없다', '[ -z "$(' + G + ' diff --cached --name-only)" ]')])
# 2
b.nt('reset --hard 직후 되살리기',
     '동료가 `/tmp/proj` 에서 방금 `git reset --hard HEAD~2` 를 실행해 커밋 두 개가 사라졌습니다. 바로 직전 상태(커밋 "app v3, 포트 9090" 이 맨 위)로 **되살리세요.**\n\n이번에는 reflog 를 뒤지지 말고, reset 이 직전 위치를 적어 두는 **특별한 이름**을 써 보세요.',
     'reset·merge·rebase 같은 큰 이동은 직전의 HEAD 를 `.git` 안의 특별한 참조에 적어 둡니다. `ls /tmp/proj/.git` 으로 이름을 찾아보세요.',
     "cd /tmp/proj\ncat .git/ORIG_HEAD\ngit reset --hard ORIG_HEAD\ngit log --oneline\n\n# ORIG_HEAD 는 마지막 '큰 이동' 직전 위치 하나만 기억한다. 그 뒤에 또 reset 하면 덮이므로, 더 오래전 것은 reflog 로 찾는다",
     BASE + "git reset -q --hard HEAD~2\n", [chk('맨 위 커밋이 돌아왔다', '[ "$(' + SUBJ('HEAD') + ')" = "app v3, 포트 9090" ]'),
                                                chk('파일 내용도 돌아왔다', 'grep -qx v3 /tmp/proj/app.txt')])
# 3
b.nt('파일 하나만 옛 버전으로',
     '`/tmp/proj` 의 config.txt 만 **태그 v1 때 내용**으로 되돌리고 싶습니다. 커밋 이력과 app.txt 는 그대로 두고, config.txt 를 v1 내용으로 바꿔 **스테이징까지** 해 두세요(커밋은 하지 않습니다).',
     '`git restore` 에 내용을 가져올 커밋을 지정하는 옵션과, 작업 폴더뿐 아니라 스테이징에도 반영하는 옵션이 있습니다(참고 문서).',
     "cd /tmp/proj\ngit restore --source=v1 --staged --worktree -- config.txt\ngit status --short\ncat config.txt\n\n# 예전 방식으로는 git checkout v1 -- config.txt 도 같은 일을 한다(작업 폴더와 스테이징을 함께 바꾼다)",
     BASE, [chk('config.txt 가 v1 내용이다', 'grep -qx port=80 /tmp/proj/config.txt'),
            chk('스테이징에도 반영됐다', '[ "$(' + G + ' diff --cached --name-only)" = config.txt ] && [ "$(' + G + ' show :config.txt)" = port=80 ]'),
            chk('이력과 app.txt 는 그대로다', '[ "$(' + SUBJ('HEAD') + ')" = "app v3, 포트 9090" ] && grep -qx v3 /tmp/proj/app.txt')])
# 4
b.nt('이미 공유한 커밋 세 개를 revert 하나로',
     '`/tmp/proj` 의 v1 뒤 커밋 세 개가 모두 잘못됐다고 합니다. 이미 공유한 이력이라 지우면 안 됩니다. **세 커밋을 되돌리는 커밋을 하나만** 새로 만들어, 파일 내용이 v1 때와 같아지게 하세요. (커밋 메시지는 자유)',
     'revert 에는 여러 커밋을 한 번에 줄 수 있고, 커밋하지 않고 변경만 쌓아 두는 옵션이 있습니다(참고 문서).',
     "cd /tmp/proj\ngit revert --no-commit v1..HEAD\ngit commit -m 'v1 이후 변경 모두 되돌리기'\ngit log --oneline\ngit diff v1 HEAD   # 아무것도 안 나오면 v1 과 같다\n\n# v1..HEAD 는 v1 은 빼고 그 뒤 커밋들이다. --no-commit 으로 되돌리기를 모아 한 커밋으로 남긴다. 이력은 지우지 않으므로 공유 브랜치에서도 안전하다",
     BASE, [chk('되돌리기 커밋이 하나만 늘었다', '[ "$(' + G + ' rev-list --count HEAD)" = 5 ] && [ "$(' + SUBJ('HEAD~1') + ')" = "app v3, 포트 9090" ]'),
            chk('파일 내용이 v1 과 같다', G + ' diff --quiet v1 HEAD'),
            chk('작업이 깔끔히 끝났다', '[ -z "$(' + G + ' status --porcelain)" ]')])
# 5
b.nt('revert 충돌 풀기',
     '`/tmp/proj` 에서 커밋 "config: 포트 8080" 만 되돌리려고 하면, 그 뒤 커밋이 같은 줄을 9090 으로 바꿔서 **충돌**이 납니다. 그 커밋은 `debug=true` 줄도 함께 넣었습니다. 직접 revert 를 시작해 충돌을 만나고, config.txt 를 **포트는 지금 값(port=9090)을 지키고, 그 커밋이 넣은 debug=true 줄만 빼는** 쪽으로 풀어 revert 를 끝내세요.',
     'revert 도 병합처럼 충돌이 나면 멈춥니다. 파일을 원하는 내용으로 고치고 `git add` 한 뒤, revert 를 이어서 끝내는 옵션을 씁니다. 메시지 편집기(vi)가 열리면 `:wq` 로 저장하고 나오면 됩니다.',
     "cd /tmp/proj\ngit log --oneline\ngit revert --no-edit HEAD~2      # 'config: 포트 8080' 되돌리기 → 충돌\nprintf 'port=9090\\n' > config.txt   # 포트는 지키고 debug 줄은 뺀다\ngit add config.txt\ngit -c core.editor=true revert --continue\ngit log --oneline -2\n\n# 풀기 어려우면 git revert --abort 로 시작 전으로 돌아간다",
     BASE, [chk('되돌리기 커밋이 생겼다', SUBJ('HEAD') + ' | grep -q "^Revert \\"config: 포트 8080\\""'),
            chk('포트는 지키고 그 커밋이 넣은 줄은 뺐다', '[ "$(cat /tmp/proj/config.txt)" = port=9090 ] && [ "$(' + G + ' show HEAD:config.txt)" = port=9090 ]'),
            chk('revert 가 끝났다', '[ ! -e /tmp/proj/.git/REVERT_HEAD ] && [ -z "$(' + G + ' status --porcelain)" ]')])
# 6
b.nt('커밋 안 하고 날린 파일 찾기',
     '`/tmp/proj` 에서 동료가 새 파일 secret-plan.txt 를 만들어 `git add` 까지 했는데, 커밋하기 전에 `git reset --hard` 를 해 버려 파일이 사라졌습니다. 커밋이 없어서 reflog 에도 없습니다.\n\n하지만 `git add` 한 순간 내용이 저장소에 저장됐습니다. 그 내용을 찾아 `/tmp/recovered.txt` 에 저장하세요.',
     '어느 커밋에도 연결되지 않은 객체(dangling)를 찾는 점검 명령이 있습니다(참고 문서). 나온 blob 의 내용은 `git show 해시` 나 `git cat-file -p 해시` 로 봅니다.',
     "cd /tmp/proj\ngit fsck --lost-found\n# dangling blob <해시> 가 보인다\nh=$(git fsck --lost-found 2>/dev/null | awk '/dangling blob/{print $3}' | head -1)\ngit show $h\ngit show $h > /tmp/recovered.txt\n\n# add 한 적이 있는 내용만 살릴 수 있다. 한 번도 add 하지 않고 지운 파일은 git 이 모른다",
     BASE + "printf 'Q4 plan: move to new region\\n' > secret-plan.txt && git add secret-plan.txt && git reset -q --hard\n",
     [chk('찾은 내용을 저장했다', '[ -s /tmp/recovered.txt ]'),
      chk('사라진 파일의 내용 그대로다', '[ "$(cat /tmp/recovered.txt)" = "Q4 plan: move to new region" ]')])
# 7
b.choice('작업 중인 변경을 지키며 옮기기', '커밋하지 않은 변경이 작업 폴더에 있는 채로 브랜치를 한 커밋 뒤로 옮기려 합니다. 그 변경은 **지키면서** 옮기고, 지킬 수 없으면(옮기면서 같은 파일이 바뀌어야 하면) **아무것도 바꾸지 않고 멈추는** reset 모드는?', '1번 실습의 세 모드는 지키지 못하면 버리거나(hard) 섞어 둡니다(soft·mixed). 멈춰서 알려 주는 모드가 따로 있습니다.',
         ['--keep', '--hard', '--soft', '--mixed'], 0,
         '`--keep` 은 커밋하지 않은 변경을 지키면서 브랜치와 파일을 옮기고, 그 변경과 부딪히는 파일이 있으면 오류로 멈춥니다. `--hard` 는 묻지 않고 그 변경까지 버리고, `--soft`·`--mixed` 는 파일을 건드리지 않아 옮긴 커밋의 내용과 작업 중인 변경이 작업 폴더에 섞입니다. 실수로 작업을 날리기 쉬운 `--hard` 대신 쓸 수 있는 안전한 선택입니다.')
# 8
b.choice('ORIG_HEAD 로 되살릴 수 없는 때', '방금 `git reset --hard HEAD~2` 를 한 뒤, 무엇을 하면 `ORIG_HEAD` 로 그 직전 상태를 되살릴 수 **없게** 될까요?', 'ORIG_HEAD 가 무엇을 기억하는지 2번 실습을 떠올려 보세요.',
         ["그 뒤에 git reset 을 한 번 더 실행했다", "git status 로 작업 트리와 스테이징 상태를 다시 확인했다", "git log --oneline 으로 남은 커밋 이력을 훑어봤다", "새 파일을 만들어 저장만 하고 아직 add 는 하지 않았다"], 0,
         'ORIG_HEAD 는 마지막 reset·merge·rebase 직전의 위치 **하나**만 기억해서, 그 뒤 또 reset 하면 덮입니다. 그래도 reflog 에는 이동 기록이 남아 있으니 `git reflog` 에서 원하는 위치를 찾아 되살릴 수 있습니다. 보기만 하는 명령이나 커밋하지 않은 파일 작업은 ORIG_HEAD 를 바꾸지 않습니다.')
# 9
b.fill('특정 커밋의 파일 하나만 꺼내기', '태그 v1 의 config.txt 내용을 작업 폴더뿐 아니라 **스테이징에도** 함께 가져오는 명령을 완성하세요.', '3번 실습에서 반영할 곳을 두 군데 정했습니다.',
       'git restore --source=v1 {0} --worktree -- config.txt', ['--staged', '--hard', '--theirs', '--merge', '--cached'], [0],
       '`--source=v1` 은 내용을 가져올 커밋을, `--staged` 와 `--worktree` 는 반영할 곳을 정합니다. `--staged` 를 빼면 작업 폴더만 바뀌고, `--source` 를 빼면 스테이징(또는 HEAD)에서 가져옵니다. `--hard` 는 reset, `--cached` 는 rm·diff 의 옵션이고, `--theirs`·`--merge` 는 충돌 중 파일을 다룰 때 씁니다.')
# 10
b.order('여러 커밋을 revert 하나로 되돌리는 순서', '공유 브랜치에서 최근 커밋 몇 개를 되돌리는 커밋 하나를 만드는 순서입니다. 결과 확인은 커밋하기 전에 합니다. 올바른 순서로 놓으세요.', '되돌리기를 모은 다음에 커밋합니다.',
        ['git push 로 공유한다', 'git log 로 되돌릴 범위의 시작과 끝을 확인한다', 'git revert --no-commit 시작..끝 으로 되돌리기를 모은다', '커밋하기 전에 git diff 로 원하는 상태가 됐는지 확인한다', 'git commit 으로 되돌리기 커밋 하나를 만든다'], [1, 2, 3, 4, 0],
        '범위를 확인하고, `--no-commit` 으로 되돌리기를 모은 뒤 결과를 확인하고 한 번 커밋해 공유합니다. reset 과 달리 이력을 지우지 않아 다른 사람의 작업과 부딪히지 않습니다. 중간에 충돌이 나면 고치고 `git add` 한 뒤 `git revert --continue` 로 이어 갑니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import plain
plain(b, {
    6: '''cd /tmp/proj

# 어디에도 연결되지 않은 객체를 찾는다. 'dangling blob 해시' 가 보인다
git fsck --lost-found

# 그 해시의 내용을 확인하고 저장한다
git show 61dd26a
git show 61dd26a > /tmp/recovered.txt

# add 한 적이 있는 내용만 살릴 수 있다. 한 번도 add 하지 않고 지운 파일은 git 이 모른다''',
})

if __name__ == '__main__':
    preview(b)
