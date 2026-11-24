import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 686: Git 브랜치와 병합 손연습(2) — 커밋 직전에서 멈추는 병합, 갈라진 지점과 세 점 비교, 수정/삭제 충돌, 문어발(octopus) 병합,
# squash 후 브랜치가 안 지워질 때, 남남 이력 합치기, diff3 로 원래 값 읽기, 원격 브랜치에서 추적 브랜치 만들기.
# 비교한 기존 터미널 세트(Git): 53(switch -c·commit·branch 목록·ff·병합 커밋·충돌 손으로 풀기·branch -d), 477(충돌 손으로 풀기·merge --abort·--ours/--theirs·-X theirs·-s ours·--ff-only·--no-ff·충돌 파일 목록·rerere),
#  373(bisect·rebase·merge --squash 로 하나로 합치기·clean·alias·restore --source·rebase 충돌·merge --abort·log -S), 368(stash·tag·cherry-pick), 491(branch --merged 보기·branch -m·worktree·describe),
#  54·495(clone·push -u·set-upstream-to·push --delete·fetch --prune), 95(병합 중단·브랜치 되살리기), 626(push 한 병합 되돌리기), 656·663·664·673·674·655(첫 주·rebase·번들·분할 등).
# 새로운 점: 1) merge --no-commit 으로 병합 중 상태(MERGE_HEAD)에서 멈추기(477·53 은 곧바로 커밋까지 감)
#  2) merge-base 로 갈라진 지점을 찾고 main...feature(세 점)로 feature 쪽에서만 바뀐 파일 뽑기(두 점 비교와의 차이, 365·491 은 두 시점 비교)
#  3) 수정/삭제 충돌(한쪽은 지웠고 한쪽은 고침)을 git rm 으로 풀기(477 은 같은 줄 충돌)  4) 브랜치 셋을 한 번에 합치는 octopus 병합(부모 4개)
#  5) squash 병합 뒤 branch -d 가 거절되는 이유를 만나고 정리하기(373 은 합치기까지만)  6) 공통 조상 없는 저장소를 --allow-unrelated-histories 로 합치기
#  7) merge.conflictStyle=diff3 로 충돌 표시 안에서 원래(base) 값 읽기(324 는 퀴즈뿐)  8) 원격 브랜치만 있을 때 같은 이름으로 switch 해 추적 브랜치 만들기(54·495 는 올리는 쪽·수동 연결).
# 샌드박스 linux. 작업 저장소는 /tmp/w.

G = 'git -C /tmp/w'
INIT = """git config --global user.name tester && git config --global user.email tester@example.com && git config --global init.defaultBranch main
git config --global --unset merge.conflictStyle 2>/dev/null
rm -rf /tmp/w /tmp/other /tmp/clone /tmp/seed /srv/remote.git /srv/lab /tmp/*.txt && mkdir -p /srv/lab
"""
ADD = "git add . && git commit -qm"

b = SetBuilder(686, 'Git 병합 손연습(2): 커밋 전에 멈추는 병합, 갈라진 지점 찾기, 수정/삭제 충돌, 브랜치 셋 한 번에 합치기, squash 뒤 정리, 남남 저장소 합치기, 원래 값 읽기, 원격 브랜치 받기',
               '병합은 한 줄 명령으로 끝나는 날만 있지 않습니다. 커밋을 만들기 전에 결과를 살펴보려고 병합 중 상태에서 멈추고, 두 브랜치가 갈라진 지점과 한쪽에서만 바뀐 파일을 찾고, 한쪽은 파일을 지웠고 한쪽은 고친 충돌을 풀고, 브랜치 셋을 한 번에 합치고, squash 로 합친 브랜치가 왜 안 지워지는지 만나 보고, 서로 이력이 다른 저장소를 합치고, 충돌 표시 안에서 원래 값을 읽고, 원격에만 있는 브랜치로 작업을 시작하는 것까지 직접 해 봅니다.',
               'linux', 'Git', 14, 423, '🌿',
               [{"title": "git merge 문서", "url": "https://git-scm.com/docs/git-merge"}, {"title": "git merge-base 문서", "url": "https://git-scm.com/docs/git-merge-base"}, {"title": "git switch 문서", "url": "https://git-scm.com/docs/git-switch"}, {"title": "git config 의 merge.conflictStyle", "url": "https://git-scm.com/docs/git-config"}], 3)

# 1
b.nt('커밋 직전에서 병합 멈추기',
     '`/tmp/w` 의 main 과 feature 브랜치는 서로 갈라져 있습니다. feature 를 main 에 합치되, **병합 커밋을 바로 만들지 말고** 결과를 눈으로 확인할 수 있게 **병합이 진행 중인 상태로 멈춰 두세요.** feature 의 변경이 스테이징에 올라와 있어야 하고, main 의 커밋은 아직 늘어나지 않아야 합니다.',
     '병합 명령에는 합치기까지만 하고 커밋은 하지 않게 하는 옵션이 있습니다(참고 문서). squash 와는 다릅니다. squash 는 병합 중 상태를 남기지 않습니다.',
     "cd /tmp/w\ngit merge --no-commit feature\ngit status --short\ngit diff --cached --stat\n\n# 지금은 병합 중 상태다. 마음에 들면 git commit, 아니면 git merge --abort",
     INIT + r"""git init -q /tmp/w && cd /tmp/w
printf 'a\n' > app.txt && git add . && git commit -qm init
git switch -q -c feature && printf 'new\n' > feature.txt && git add . && git commit -qm 'feat: add feature'
git switch -q main && printf 'm\n' > main.txt && git add . && git commit -qm 'docs: main note'
git rev-parse feature > /srv/lab/feature.sha; git rev-parse main > /srv/lab/main.sha
""",
     [chk('병합이 진행 중인 상태다', '[ "$(cat /tmp/w/.git/MERGE_HEAD)" = "$(cat /srv/lab/feature.sha)" ]'),
      chk('main 에 새 커밋은 아직 없다', '[ "$(' + G + ' rev-parse HEAD)" = "$(cat /srv/lab/main.sha)" ] && [ "$(' + G + ' branch --show-current)" = main ]'),
      chk('feature 의 변경이 스테이징에 올라와 있다', G + ' diff --cached --name-only | grep -qx feature.txt')])
# 2
b.nt('갈라진 지점과 feature 에서만 바뀐 파일',
     '`/tmp/w` 의 feature 브랜치는 어느 커밋에서 main 과 갈라졌고, 그 뒤 main 도 계속 전진했습니다. 두 가지를 파일로 남기세요.\n\n- 두 브랜치가 갈라진 **공통 조상 커밋의 해시**를 `/tmp/fork.txt` 에 (7자리 이상)\n- 갈라진 뒤 **feature 에서만** 바뀐 파일 이름을 한 줄에 하나씩 `/tmp/feature-files.txt` 에 (main 쪽에서 바뀐 파일은 섞이면 안 됩니다)',
     '공통 조상을 바로 알려 주는 명령이 있습니다. 파일 목록은 두 브랜치를 그냥 비교하면 main 의 변경까지 섞여 나오니, 공통 조상과 feature 를 비교하는 표기를 찾아보세요(참고 문서).',
     "cd /tmp/w\ngit merge-base main feature > /tmp/fork.txt\ngit diff --name-only main...feature > /tmp/feature-files.txt\ncat /tmp/fork.txt /tmp/feature-files.txt\n\n# main...feature (점 세 개)는 '공통 조상 ↔ feature' 를 비교한다. 점 두 개(main..feature)나 main feature 는 두 끝을 그대로 비교해 main 쪽 변경까지 나온다",
     INIT + r"""git init -q /tmp/w && cd /tmp/w
printf 'x\n' > base.txt && printf 's1\n' > shared.txt && git add . && git commit -qm init
printf "c\n" > common.txt && git add . && git commit -qm "common: second"
git rev-parse HEAD > /srv/lab/fork.sha
git switch -q -c feature && printf 'r\n' > report.txt && git add . && git commit -qm 'feat: report' && printf 's2\n' > shared.txt && git commit -qam 'feat: tune shared'
printf 'f\n' > f3.txt && git add . && git commit -qm 'feat: f3'
git switch -q main && printf 'm1\n' > m1.txt && git add . && git commit -qm 'main 1' && printf 'o\n' > other.txt && git add . && git commit -qm 'main 2'
printf 'm3\n' > m3.txt && git add . && git commit -qm 'main 3'
""",
     [chk('공통 조상 해시를 적었다', 'h=$(tr -d "[:space:]" < /tmp/fork.txt); [ "${#h}" -ge 7 ] && [ "$(' + G + ' rev-parse "$h^{commit}" 2>/dev/null)" = "$(cat /srv/lab/fork.sha)" ]'),
      chk('feature 쪽에서만 바뀐 파일 목록이다', '[ "$(sort /tmp/feature-files.txt | tr "\\n" " ")" = "f3.txt report.txt shared.txt " ]')])
# 3
b.nt('한쪽은 지우고 한쪽은 고친 충돌',
     '`/tmp/w` 에서 cleanup 브랜치는 낡은 `notes.txt` 를 **지웠고**, main 은 같은 파일에 한 줄을 **더했습니다.** 팀에서는 "그 파일은 필요 없다"고 정했습니다. main 에서 cleanup 을 합쳐 **파일이 없어진 채로** 병합을 끝내세요(병합 커밋이 만들어져야 합니다).',
     '병합하면 같은 줄이 아니라 "한쪽은 삭제, 한쪽은 수정" 충돌이 납니다. `git status` 가 어느 쪽이 지웠는지 알려 줍니다. 삭제를 받아들이려면 그 파일을 어떻게 처리하면 될지 생각해 보세요.',
     "cd /tmp/w\ngit merge cleanup        # CONFLICT (modify/delete)\ngit status --short        # UD: 상대(cleanup)가 지움\ngit rm notes.txt\ngit commit --no-edit\ngit log --oneline --graph\n\n# 파일을 남기기로 했다면 git add notes.txt 로 고른 뒤 같은 방식으로 커밋한다",
     INIT + r"""git init -q /tmp/w && cd /tmp/w
printf 'keep\n' > keep.txt && printf 'old note\n' > notes.txt && git add . && git commit -qm init
git switch -q -c cleanup && git rm -q notes.txt && git commit -qm 'chore: remove notes'
git switch -q main && printf 'new line\n' >> notes.txt && git commit -qam 'docs: update notes'
""",
     [chk('cleanup 이 합쳐진 병합 커밋이다', G + ' merge-base --is-ancestor cleanup HEAD && [ "$(' + G + ' rev-list --parents -n1 HEAD | wc -w)" = 3 ]'),
      chk('notes.txt 가 사라졌고 다른 파일은 남았다', '[ ! -e /tmp/w/notes.txt ] && ! ' + G + ' cat-file -e HEAD:notes.txt 2>/dev/null && ' + G + ' cat-file -e HEAD:keep.txt'),
      chk('병합이 깔끔히 끝났다', '[ ! -e /tmp/w/.git/MERGE_HEAD ] && [ -z "$(' + G + ' status --porcelain)" ]')])
# 4
b.nt('브랜치 셋을 한 번에 합치기',
     '`/tmp/w` 에는 서로 다른 파일만 만든 브랜치 `topic-a`, `topic-b`, `topic-c` 가 있습니다. 하나씩 세 번 병합하지 말고, **main 에서 한 번의 병합 커밋으로 셋을 모두** 합치세요. 그러면 병합 커밋 하나에 부모가 네 개(main 과 세 브랜치)가 됩니다.',
     '병합 명령은 브랜치 이름을 여러 개 받을 수 있습니다. 충돌이 없을 때만 이 방식이 동작합니다.',
     "cd /tmp/w\ngit merge topic-a topic-b topic-c -m 'merge: 세 주제 한꺼번에'\ngit log --oneline --graph\ngit cat-file -p HEAD   # parent 줄이 네 개\n\n# 이런 병합을 octopus 병합이라 한다. 충돌이 나면 멈추지 않고 실패하므로 그럴 땐 하나씩 합친다",
     INIT + r"""git init -q /tmp/w && cd /tmp/w
printf 'base\n' > base.txt && git add . && git commit -qm init
for n in a b c; do git switch -q -c topic-$n && printf '%s\n' $n > $n.txt && git add . && git commit -qm "feat: $n" && git switch -q main; done
printf 'm\n' > main.txt && git add . && git commit -qm 'docs: main'
""",
     [chk('main 의 맨 위가 부모 넷인 한 번의 병합이다', '[ "$(' + G + ' branch --show-current)" = main ] && [ "$(' + G + ' rev-list --parents -n1 HEAD | wc -w)" = 5 ]'),
      chk('세 브랜치가 모두 합쳐졌다', G + ' merge-base --is-ancestor topic-a HEAD && ' + G + ' merge-base --is-ancestor topic-b HEAD && ' + G + ' merge-base --is-ancestor topic-c HEAD'),
      chk('세 파일이 모두 있고 작업이 깔끔하다', 'for f in a b c; do ' + G + ' cat-file -e HEAD:$f.txt || exit 1; done; [ -z "$(' + G + ' status --porcelain)" ]')])
# 5
b.nt('squash 로 합친 브랜치 정리하기',
     '`/tmp/w` 의 `feature/search` 브랜치에는 커밋이 세 개 있습니다. 이 작업을 **main 에 커밋 하나로** 합치세요(병합 커밋이 아니라 부모가 하나인 보통 커밋). 그 뒤 **feature/search 브랜치를 지우세요.** 합치고 나서 `git branch -d` 로 지워 보면 어떤 일이 생기는지도 직접 보게 됩니다.',
     '여러 커밋을 하나로 합쳐 들이는 병합 옵션이 있습니다. 이 방식은 합친 뒤 직접 커밋해야 합니다. 브랜치가 안 지워진다면 메시지를 읽어 보세요. 지우기 전에 정말 내용이 main 에 들어갔는지 확인하는 습관을 들입니다.',
     "cd /tmp/w\ngit merge --squash feature/search\ngit commit -m 'feat: 검색 기능'\ngit branch -d feature/search   # 거절된다: not fully merged\ngit show --stat HEAD           # 내용이 들어갔는지 확인한 뒤\ngit branch -D feature/search\n\n# squash 커밋은 feature 의 커밋을 부모로 잇지 않아서 git 은 아직 합쳐지지 않은 브랜치로 본다. -D 는 내용을 직접 확인한 뒤에만 쓴다",
     INIT + r"""git init -q /tmp/w && cd /tmp/w
printf 'v1\n' > app.txt && git add . && git commit -qm init
git switch -q -c feature/search && printf 's1\n' > search.txt && git add . && git commit -qm 'feat: search skeleton' && printf 's2\n' >> search.txt && git commit -qam 'feat: search query' && printf 'doc\n' > search.md && git add . && git commit -qm 'docs: search guide'
git switch -q main && printf 'n\n' > notice.txt && git add . && git commit -qm 'docs: notice'
""",
     [chk('main 에 보통 커밋 하나만 늘었다', '[ "$(' + G + ' rev-list --count main)" = 3 ] && [ "$(' + G + ' rev-list --merges --count main)" = 0 ] && [ "$(' + G + ' branch --show-current)" = main ]'),
      chk('feature 의 내용이 main 에 들어왔다', '[ "$(' + G + ' show HEAD:search.txt | tail -1)" = s2 ] && ' + G + ' cat-file -e HEAD:search.md && ' + G + ' cat-file -e HEAD:notice.txt'),
      chk('feature/search 브랜치가 없다', '! ' + G + ' show-ref --verify -q refs/heads/feature/search && [ -z "$(' + G + ' status --porcelain)" ]')])
# 6
b.nt('이력이 다른 저장소 합치기',
     '`/tmp/w` 의 앱 저장소에 `/tmp/other` 저장소(문서만 모아 둔 별개의 저장소, 브랜치 main)의 이력을 **그대로 이어 붙이려** 합니다. 두 저장소는 공통 조상이 없습니다. `/tmp/w` 의 main 에 other 의 이력을 가져와 **병합 커밋으로** 합치세요.',
     '일반 병합은 공통 조상이 없으면 거절합니다. 다른 저장소의 브랜치는 `git fetch 경로 브랜치` 로 가져올 수 있고, 합칠 때 그 거절을 풀어 주는 옵션이 있습니다.',
     "cd /tmp/w\ngit fetch /tmp/other main\ngit merge FETCH_HEAD            # fatal: refusing to merge unrelated histories\ngit merge --allow-unrelated-histories --no-edit FETCH_HEAD\ngit log --oneline --graph\n\n# 한 번에 하려면 git pull --no-rebase --allow-unrelated-histories /tmp/other main",
     INIT + r"""git init -q /tmp/w && cd /tmp/w
printf 'app\n' > app.txt && git add . && git commit -qm 'init app'
git init -q /tmp/other && cd /tmp/other
printf 'docs\n' > docs.txt && git add . && git commit -qm 'docs: first'
git rev-parse HEAD > /srv/lab/other.sha
""",
     [chk('other 의 이력이 w 의 이력에 들어왔다', G + ' merge-base --is-ancestor "$(cat /srv/lab/other.sha)" HEAD'),
      chk('main 위의 병합 커밋이다', '[ "$(' + G + ' branch --show-current)" = main ] && [ "$(' + G + ' rev-list --parents -n1 HEAD | wc -w)" = 3 ]'),
      chk('두 저장소의 파일이 모두 있고 깔끔하다', G + ' cat-file -e HEAD:app.txt && ' + G + ' cat-file -e HEAD:docs.txt && [ -z "$(' + G + ' status --porcelain)" ]')])
# 7
b.nt('충돌 표시 안에서 원래 값 읽기',
     '`/tmp/w` 의 병합이 `conf.txt` 의 timeout 줄에서 충돌해 **멈춰 있습니다.** main 은 60, tune 은 45 로 바꿨는데, 둘이 바꾸기 **전의 원래 값**을 알아야 누구 값이 맞는지 판단할 수 있습니다. 지금의 충돌 표시에는 양쪽 값만 보입니다.\n\n충돌 표시 방식을 `diff3` 로 바꾸고 `conf.txt` 의 충돌 표시를 **다시 만들어** 원래 값이 보이게 한 뒤, 그 숫자만 `/tmp/base.txt` 에 적으세요. 충돌은 풀지 말고 그대로 둡니다.',
     '`merge.conflictStyle` 설정이 표시 방식을 정합니다. 설정을 바꿔도 이미 만들어진 충돌 표시는 그대로이니, 충돌 중인 파일을 다시 만드는 방법을 찾아보세요.',
     "cd /tmp/w\ngit config merge.conflictStyle diff3\ngit checkout --merge conf.txt   # 충돌 표시를 새 방식으로 다시 만든다\ncat conf.txt                   # ||||||| 아래가 원래 값\nprintf '30\\n' > /tmp/base.txt\n\n# 참고: git show :1:conf.txt 로도 원래 버전을 볼 수 있지만, 이 문제는 충돌 표시 자체에 원래 값이 보이게 하는 것이 목표다",
     INIT + r"""git init -q /tmp/w && cd /tmp/w
printf 'name=svc\ntimeout=30\nretries=3\n' > conf.txt && git add . && git commit -qm init
git switch -q -c tune && sed -i 's/timeout=30/timeout=45/' conf.txt && git commit -qam 'ops: tune timeout 45'
git switch -q main && sed -i 's/timeout=30/timeout=60/' conf.txt && git commit -qam 'ops: raise timeout 60'
git merge tune >/dev/null 2>&1; true
""",
     [chk('충돌 표시에 원래 값 구간이 생겼다', 'sed -n "/^|||||||/,/^=======/p" /tmp/w/conf.txt | grep -qx timeout=30'),
      chk('원래 값을 적었다', '[ "$(tr -d "[:space:]" < /tmp/base.txt)" = 30 ]'),
      chk('충돌은 풀지 않고 그대로다', '[ -e /tmp/w/.git/MERGE_HEAD ] && ' + G + ' ls-files -u | grep -q conf.txt')])
# 8
b.nt('원격에만 있는 브랜치로 작업 시작',
     '`/tmp/clone` 은 `/srv/remote.git` 을 방금 복제한 저장소입니다. 동료가 올려 둔 브랜치 `feature/report` 에서 이어서 작업하려 합니다. 내 쪽에는 아직 그 이름의 브랜치가 없습니다. **같은 이름의 내 브랜치를 만들어 그 위로 옮겨 가세요.** 이 브랜치는 `origin/feature/report` 를 **추적**해서, 나중에 `git pull`·`git push` 만 쳐도 알아서 짝이 맞아야 합니다.',
     '`git branch -a` 로 원격 쪽 브랜치 이름을 볼 수 있습니다. 원격 추적 브랜치를 출발점으로 삼아 새 브랜치를 만들면 추적 관계가 자동으로 맺힙니다. 이름만 주는 방법도 있습니다.',
     "cd /tmp/clone\ngit branch -a\ngit switch feature/report       # 같은 이름의 원격 브랜치를 찾아 추적 브랜치를 자동 생성\ngit status -sb                  # ## feature/report...origin/feature/report\n\n# 명시하려면: git switch -c feature/report --track origin/feature/report. 출발점 없이 git switch -c feature/report 만 하면 main 에서 따고 추적도 없다",
     INIT + r"""git init -q /tmp/seed && cd /tmp/seed
printf 'app\n' > app.txt && git add . && git commit -qm init
git init -q --bare /srv/remote.git
git remote add origin /srv/remote.git && git push -q origin main
git switch -q -c feature/report && printf 'rep\n' > report.txt && git add . && git commit -qm 'feat: report' && git push -q origin feature/report
git clone -q /srv/remote.git /tmp/clone
""",
     [chk('feature/report 위에 있다', '[ "$(git -C /tmp/clone branch --show-current)" = feature/report ]'),
      chk('원격 브랜치를 추적한다', '[ "$(git -C /tmp/clone rev-parse --abbrev-ref feature/report@{u} 2>/dev/null)" = origin/feature/report ]'),
      chk('동료의 커밋 위에서 시작했다', '[ "$(git -C /tmp/clone rev-parse HEAD)" = "$(git -C /tmp/clone rev-parse origin/feature/report)" ] && [ -f /tmp/clone/report.txt ]')])
# 9
b.choice('squash 한 브랜치가 병합된 것으로 안 보이는 이유', '`git merge --squash feature` 로 합치고 커밋한 뒤 `git branch --merged main` 을 쳤더니 `feature` 가 목록에 **없습니다.** 내용은 main 에 분명히 들어 있습니다. 왜일까요?', '5번 실습에서 `git branch -d` 가 거절당한 이유와 같습니다. git 이 "병합됐다"고 판단하는 근거가 무엇인지 떠올려 보세요.',
         ['새 커밋이 feature 의 커밋을 부모로 잇지 않아 git 이 안 합친 것으로 보기 때문이다', 'squash 는 변경 내용을 가져오지 않고 커밋 개수만 줄이기 때문에 합쳐진 것이 없다', '--merged 는 원격에 push 한 브랜치만 목록에 보여 주는 옵션이기 때문이다', 'squash 로 합친 브랜치는 이름이 자동으로 바뀌어 다른 이름으로 나오기 때문이다'], 0,
         '`branch --merged` 와 `branch -d` 는 브랜치 끝 커밋이 현재 브랜치의 **조상인지**(이력으로 이어져 있는지)를 봅니다. squash 는 변경 내용만 새 커밋 하나로 들이고 feature 의 커밋을 부모로 삼지 않아서, 내용은 들어왔어도 git 은 아직 합쳐지지 않은 브랜치로 판단합니다. 내용이 들어갔음을 직접 확인한 뒤 `git branch -D` 로 지우면 됩니다. 확인 없이 `-D` 부터 쓰면 정말 안 합쳐진 작업도 날릴 수 있습니다.')
# 10
b.fill('feature 에서만 바뀐 파일 뽑기', 'main 과 feature 가 갈라진 지점부터 **feature 에서만** 바뀐 파일 이름을 뽑는 명령을 완성하세요.', '2번 실습에서 main 쪽 변경이 섞이지 않게 하는 표기를 썼습니다.',
       'git diff --name-only main{0}feature', ['...', '..', '--', '^'], [0],
       '점 세 개(`main...feature`)는 두 브랜치의 공통 조상과 feature 를 비교합니다. 그래서 갈라진 뒤 main 에서 바뀐 파일은 나오지 않고, 병합하면 들어올 feature 쪽 변경만 보입니다. 점 두 개는 `git diff` 에서 두 끝을 그대로 비교하는 것과 같아 main 쪽 변경까지 섞여 나옵니다. `--` 는 경로를 구분하는 표기이고 `^` 는 부모를 가리킵니다.')
# 11
b.order('squash 로 합친 뒤 브랜치 지우기', '기능 브랜치의 커밋 여러 개를 main 에 커밋 하나로 합치고 브랜치를 정리하는 순서입니다. 커밋하기 전에 합쳐진 내용을 확인하고, 마지막 단계는 `git branch -d` 가 거절하므로 내용을 확인한 뒤 강제로 지우는 것입니다. 올바른 순서로 놓으세요.', '합친 변경은 커밋하기 전에는 스테이징에만 올라와 있습니다.',
        ['git commit 으로 합친 내용을 커밋 하나로 남긴다', 'git branch -D 로 기능 브랜치를 강제로 지운다', 'git switch main 으로 합칠 브랜치에 가 있는다', 'git merge --squash 기능브랜치 로 변경을 들인다', 'git diff --cached 로 들어온 내용을 확인한다'], [2, 3, 4, 0, 1],
        'main 으로 가서 `--squash` 로 변경을 스테이징에 들이고, 커밋 전에 `git diff --cached` 로 확인한 다음 커밋 하나로 남깁니다. 마지막에 브랜치를 지우는데, squash 는 커밋을 부모로 잇지 않아 `-d` 가 거절하므로 내용이 들어간 것을 확인한 뒤 `-D` 를 씁니다.')

if __name__ == '__main__':
    preview(b)
