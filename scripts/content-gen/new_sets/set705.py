import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 705: Git 브랜치와 병합 손연습(3) — 병합 전 충돌 점검, 수정 중인 채로 병합, 브랜치를 떠나지 않고 main 당기기, 공백만 다른 충돌, 커밋 하나 앞까지만 병합,
# 버그 커밋이 들어온 병합 커밋 찾기, 이력 없는 브랜치, 합쳐진 브랜치 한꺼번에 정리.
# 비교한 기존 터미널 세트(Git 전체): 53(switch -c·ff·병합 커밋·충돌 손으로 풀기·branch -d), 477(충돌 풀기·--abort·--ours/--theirs·-X theirs·-s ours·--ff-only·--no-ff·충돌 파일 목록·rerere),
#  686(--no-commit·merge-base·수정/삭제 충돌·octopus·squash 뒤 정리·unrelated histories·diff3·원격 브랜치 받기), 491(branch --merged 로 보기·branch -m·worktree), 495(push --delete·fetch --prune·set-upstream-to),
#  54(clone·pull·fetch·push 거절), 373(rebase·merge --squash·merge --abort), 368(stash·cherry-pick), 640(reset·ORIG_HEAD·revert), 626(push 한 병합 revert), 663(rebase autostash·worktree), 684(잠금 파일 병합 때 내 쪽 유지),
#  685·696(병합을 본줄기로 요약·병합 커밋 부모 읽기), 697(merge-file 3-way), 656(앞서고 뒤처진 수), 625(포크 upstream). 퀴즈는 168·176·322·324·328·491·686 의 병합 관련 문제까지 대조.
# 새로운 점: 1) 여러 브랜치 중 병합하면 충돌할 것만 골라내기(실제로 합치지 않고 점검; 477 은 충돌이 난 뒤 푸는 것)  2) 고치던 파일이 병합과 겹쳐 거절될 때 merge --autostash(663 은 rebase 쪽)
#  3) 다른 브랜치에 있는 채로 main 만 앞으로 당기기(fetch . 또는 branch -f; 54 는 pull 로 합치기)  4) 한쪽이 들여쓰기만 바꿔 생기는 충돌을 공백 무시 옵션으로 풀기(477 은 같은 줄 내용 충돌)
#  5) 브랜치의 끝이 아니라 중간 커밋까지만 병합(미완성 커밋 제외)  6) 버그 커밋이 main 에 들어온 병합 커밋을 --ancestry-path 로 찾기(696·685 는 병합 커밋 읽기·요약)
#  7) switch --orphan 으로 이력 없는 브랜치 만들기(686 의 unrelated histories 는 합치는 쪽)  8) 합쳐진 브랜치를 한꺼번에 지우되 main·릴리스 브랜치는 남기기(491 은 목록 보기, 495 는 원격 지우기).
# 샌드박스 linux. 작업 저장소는 /tmp/w.

G = 'git -C /tmp/w'
INIT = """git config --global user.name tester && git config --global user.email tester@example.com && git config --global init.defaultBranch main
rm -rf /tmp/w /tmp/clone /tmp/seed /srv/remote.git /srv/lab /tmp/*.txt && mkdir -p /srv/lab
"""

b = SetBuilder(705, 'Git 병합 손연습(3): 병합 전 충돌 점검, 수정 중인 채로 병합, main 만 당기기, 공백만 다른 충돌, 중간 커밋까지 병합, 병합 커밋 추적, 이력 없는 브랜치, 합쳐진 브랜치 정리',
               '여러 브랜치 가운데 합치면 충돌할 것만 미리 골라내고, 고치던 파일이 병합과 겹칠 때 작업을 지키며 합치고, 다른 브랜치에 있는 채로 main 만 앞으로 당기고, 들여쓰기만 바꿔 생긴 충돌을 풀고, 미완성 커밋 앞까지만 병합하고, 버그가 main 에 들어온 병합 커밋을 찾고, 이력 없는 새 브랜치를 만들고, 합쳐진 브랜치를 한꺼번에 정리하는 것까지 직접 해 봅니다.',
               'linux', 'Git', 14, 90, '🔀',
               [{"title": "git merge 문서", "url": "https://git-scm.com/docs/git-merge"}, {"title": "git switch 문서", "url": "https://git-scm.com/docs/git-switch"}, {"title": "git log 문서", "url": "https://git-scm.com/docs/git-log"}, {"title": "git branch 문서", "url": "https://git-scm.com/docs/git-branch"}], 705)

# 1
b.nt('합치면 충돌할 브랜치만 골라내기',
     '`/tmp/w` 의 main 에 합칠 후보 브랜치가 여섯 개 있습니다. 오늘 합치기 전에, **합치면 충돌이 나는 브랜치**가 어느 것인지만 알아야 합니다. 충돌이 나는 브랜치 이름을 한 줄에 하나씩 `/tmp/conflicts.txt` 에 적으세요.\n\n점검이 끝났을 때 main 은 시작할 때와 똑같아야 하고(커밋이 늘면 안 됩니다), 병합이 진행 중인 상태나 지저분한 작업 폴더가 남아 있으면 안 됩니다.',
     '실제로 합쳐 보고 결과를 본 뒤 원래대로 돌려 놓는 방법이 있습니다. 같은 파일을 건드렸다고 모두 충돌하는 것은 아닙니다. 브랜치마다 하나씩 시험해 보세요.',
     "cd /tmp/w\nfor br in ui-theme api-retry docs-fix cfg-pool i18n-ko perf-cache; do\n  if git merge --no-commit --no-ff $br >/dev/null 2>&1; then :; else echo $br >> /tmp/conflicts.txt; fi\n  git merge --abort 2>/dev/null || git reset -q --hard\ndone\ncat /tmp/conflicts.txt\n\n# 충돌 없이 끝난 시험 병합도 커밋 직전에 멈춰 있으므로 --abort 로 되돌려야 다음 브랜치를 시험할 수 있다. (git reset --hard 도 같은 효과)",
     INIT + r"""git init -q /tmp/w && cd /tmp/w
i=1; while [ $i -le 6 ]; do printf 'a%s\n' $i >> app.txt; printf 'k%s=%s\n' $i $i >> conf.txt; i=$((i+1)); done
i=1; while [ $i -le 12 ]; do printf 'r%s\n' $i >> README.md; i=$((i+1)); done
git add . && git commit -qm init
for n in ui-theme cfg-pool i18n-ko api-retry docs-fix perf-cache; do git branch $n; done
git switch -q ui-theme && sed -i 's/^k1=1$/k1=dark/' conf.txt && git commit -qam 'ui: dark theme'
git switch -q cfg-pool && sed -i 's/^a2$/a2-pool/' app.txt && git commit -qam 'cfg: pool size'
git switch -q i18n-ko && sed -i 's/^k5=5$/k5=ko/' conf.txt && git commit -qam 'i18n: ko'
git switch -q api-retry && printf 'retry=3\n' > retry.txt && git add . && git commit -qm 'api: retry'
git switch -q docs-fix && sed -i 's/^r10$/r10-fixed/' README.md && git commit -qam 'docs: fix typo'
git switch -q perf-cache && sed -i 's/^a6$/a6-cache/' app.txt && git commit -qam 'perf: cache'
git switch -q main
sed -i 's/^a2$/a2-main/' app.txt && sed -i 's/^k1=1$/k1=main/' conf.txt && sed -i 's/^r1$/r1-main/' README.md && git commit -qam 'main: tweaks'
git rev-parse main > /srv/lab/main.sha
""",
     [chk('충돌이 나는 브랜치 이름만 골라 적었다', 'sed "s/[[:space:]]*$//" /tmp/conflicts.txt | grep -v "^$" | sort | tr "\\n" "," > /tmp/c.out; [ "$(cat /tmp/c.out)" = "cfg-pool,ui-theme," ]'),
      chk('main 은 시작할 때와 같다', '[ "$(' + G + ' rev-parse main)" = "$(cat /srv/lab/main.sha)" ] && [ "$(' + G + ' branch --show-current)" = main ]'),
      chk('병합 중 상태나 변경이 남아 있지 않다', '[ ! -e /tmp/w/.git/MERGE_HEAD ] && [ -z "$(' + G + ' status --porcelain)" ]')])
# 2
b.nt('고치던 파일과 겹치는 병합',
     '`/tmp/w` 의 main 에서 `notes.txt` 를 **고치는 중**(아직 커밋하지 않음)인데, 동료의 `feature` 브랜치도 같은 파일의 다른 줄을 바꿨습니다. 지금 `git merge feature` 를 치면 내 수정이 덮어써진다며 거절됩니다.\n\n**내 수정을 잃지 않고** feature 를 main 에 합치세요. 끝났을 때 내 수정은 **커밋하지 않은 채 작업 폴더에 그대로** 있어야 하고, 임시로 치워 둔 것이 남아 있으면 안 됩니다.',
     '수정을 직접 치웠다 되돌리는 방법도 되지만, 병합 명령에 그 과정을 알아서 해 주는 옵션이 있습니다. 옵션을 쓰면 병합 직전에 치우고 병합 뒤에 되돌립니다.',
     "cd /tmp/w\ngit merge feature             # error: Your local changes ... would be overwritten by merge\ngit merge --autostash --no-edit feature  # 치우고 → 병합하고 → 되돌린다\ngit status --short             # M notes.txt (내 수정은 커밋 안 된 채)\ngit stash list                 # 비어 있다\n\n# 손으로 하려면 git stash → git merge feature → git stash pop. 같은 결과다",
     INIT + r"""git init -q /tmp/w && cd /tmp/w
i=1; while [ $i -le 8 ]; do printf 'line%s\n' $i >> notes.txt; i=$((i+1)); done
printf 'v1\n' > app.txt && git add . && git commit -qm init
git switch -q -c feature && sed -i 's/^line7$/line7-feature/' notes.txt && git commit -qam 'docs: line7' && git switch -q main
printf 'v2\n' > app.txt && git commit -qam 'app: v2'
sed -i 's/^line1$/line1 [내 메모]/' notes.txt
""",
     [chk('feature 가 합쳐졌다', G + ' merge-base --is-ancestor feature HEAD && [ "$(' + G + ' branch --show-current)" = main ]'),
      chk('내 수정은 커밋되지 않은 채 남아 있다', 'grep -q "내 메모" /tmp/w/notes.txt && ! ' + G + ' show HEAD:notes.txt | grep -q "내 메모" && ' + G + ' show HEAD:notes.txt | grep -qx line7-feature'),
      chk('작업 폴더에 feature 의 변경도 들어 있고 치워 둔 것이 없다', 'grep -qx line7-feature /tmp/w/notes.txt && [ -z "$(' + G + ' stash list)" ] && [ ! -e /tmp/w/.git/MERGE_HEAD ]')])
# 3
b.nt('작업하던 브랜치를 떠나지 않고 main 당기기',
     '`/tmp/clone` 에서 `topic` 브랜치에 있고, `README.md` 를 고치는 중입니다(커밋 안 함). 방금 원격 소식을 받아 와서 로컬 `main` 은 `origin/main` 보다 **뒤처져** 있습니다.\n\n`topic` 에서 **벗어나지 않고**, 내 수정도 그대로 둔 채로, **로컬 main 만** `origin/main` 위치까지 앞으로 당기세요. `topic` 브랜치 자체는 바뀌면 안 됩니다.',
     'main 으로 갔다 와도 되지만 작업 중인 파일이 걸릴 수 있습니다. 지금 브랜치에 그대로 있는 채로 다른 브랜치만 앞으로 옮기는 방법을 찾아 보세요.',
     "cd /tmp/clone\ngit log --oneline main..origin/main    # 뒤처진 커밋\ngit fetch . origin/main:main          # 지금 있는 저장소 안에서 main 을 빨리감기로만 갱신\ngit log --oneline -1 main\ngit status -sb                        # 여전히 topic, README.md 는 수정 중\n\n# git fetch origin main:main 도 같다. 빨리감기가 아닌 갱신은 거절된다(안전). 강제로 옮기려면 git branch -f main origin/main",
     INIT + r"""git init -q /tmp/seed && cd /tmp/seed
i=1; while [ $i -le 8 ]; do printf 'r%s\n' $i >> README.md; i=$((i+1)); done
git add . && git commit -qm init
git init -q --bare /srv/remote.git && git remote add origin /srv/remote.git && git push -q origin main
git clone -q /srv/remote.git /tmp/clone
sed -i 's/^r1$/r1-team/' README.md && git commit -qam 'docs: title' && printf 'x\n' > extra.txt && git add . && git commit -qm 'feat: extra' && git push -q origin main
cd /tmp/clone && git switch -q -c topic && printf 't\n' > topic.txt && git add . && git commit -qm 'topic: start'
git fetch -q origin
sed -i 's/^r8$/r8 [내 수정]/' README.md
git rev-parse topic > /srv/lab/topic.sha; git rev-parse origin/main > /srv/lab/origin.sha
""",
     [chk('로컬 main 이 origin/main 위치까지 왔다', '[ "$(git -C /tmp/clone rev-parse main)" = "$(cat /srv/lab/origin.sha)" ]'),
      chk('topic 브랜치에 그대로 있고 topic 은 바뀌지 않았다', '[ "$(git -C /tmp/clone branch --show-current)" = topic ] && [ "$(git -C /tmp/clone rev-parse topic)" = "$(cat /srv/lab/topic.sha)" ]'),
      chk('고치던 README.md 수정이 남아 있다', 'grep -q "내 수정" /tmp/clone/README.md && ! git -C /tmp/clone show HEAD:README.md | grep -q "내 수정"')])
# 4
b.nt('들여쓰기만 바뀌어 생긴 충돌 풀기',
     '`/tmp/w` 에서 main 은 `site.conf` 의 들여쓰기를 공백 2칸에서 4칸으로 **전부** 바꿨고, feature 는 같은 파일의 내용 두 줄을 바꿨습니다. feature 를 main 에 합치면 줄마다 충돌이 납니다. 내용 충돌은 하나도 없고 **공백 차이** 때문입니다.\n\nfeature 를 main 에 합쳐 **충돌 표시가 없는 상태로** 병합 커밋을 만드세요. feature 의 두 줄 변경이 모두 반영되어야 하고, 공백(들여쓰기)은 어느 쪽 것이어도 괜찮습니다.',
     '손으로 일일이 풀 수도 있지만, 병합 명령에 공백 차이를 무시하도록 알려 주는 옵션이 있습니다(참고 문서의 전략 옵션). 풀다 만 충돌이 남아 있으면 먼저 정리해 주세요.',
     "cd /tmp/w\ngit merge feature                              # CONFLICT: 공백만 달라서\ngit merge --abort\ngit merge -Xignore-space-change feature --no-edit\ncat site.conf\n\n# -Xignore-all-space 도 된다. 이미 충돌이 난 뒤라면 git checkout --conflict=merge 로 표시를 다시 만들 수도 있지만, 처음부터 옵션을 주는 편이 깔끔하다",
     INIT + r"""git init -q /tmp/w && cd /tmp/w
printf 'server {\n  listen 80;\n  root /srv/www;\n  index index.html;\n  access_log off;\n  keepalive 30;\n  gzip on;\n  charset utf-8;\n}\n' > site.conf
git add . && git commit -qm init
git switch -q -c feature && sed -i 's/listen 80/listen 8080/; s/gzip on/gzip off/' site.conf && git commit -qam 'ops: port and gzip'
git switch -q main && sed -i 's/^  /    /' site.conf && git commit -qam 'style: 4-space indent'
""",
     [chk('feature 가 합쳐진 병합 커밋이다', G + ' merge-base --is-ancestor feature HEAD && [ "$(' + G + ' rev-list --parents -n1 HEAD | wc -w)" = 3 ] && [ ! -e /tmp/w/.git/MERGE_HEAD ] && [ -z "$(' + G + ' status --porcelain)" ]'),
      chk('충돌 표시가 남아 있지 않다', '! grep -qE "^(<<<<<<<|=======|>>>>>>>)" /tmp/w/site.conf'),
      chk('feature 의 두 줄 변경이 반영됐고 나머지는 그대로다', 'sed "s/^[[:space:]]*//" /tmp/w/site.conf > /tmp/c.out; printf "server {\\nlisten 8080;\\nroot /srv/www;\\nindex index.html;\\naccess_log off;\\nkeepalive 30;\\ngzip off;\\ncharset utf-8;\\n}\\n" > /tmp/e.out; cmp -s /tmp/c.out /tmp/e.out')])
# 5
b.nt('미완성 커밋 앞까지만 병합하기',
     '`/tmp/w` 의 `export-v2` 브랜치에는 커밋이 세 개 있는데, **마지막 커밋은 아직 미완성**(제목이 wip 로 시작)이라 오늘 배포에 넣으면 안 됩니다. 앞의 두 커밋만 main 에 **병합 커밋으로** 합치세요.\n\n`export-v2` 브랜치 자체는 그대로 두어야 합니다(내일 이어서 작업합니다).',
     '병합 명령은 브랜치 이름뿐 아니라 커밋을 가리키는 어떤 표기든 받습니다. 원하는 지점을 가리키는 방법을 로그에서 찾아 보세요.',
     "cd /tmp/w\ngit log --oneline export-v2     # 맨 위가 wip 커밋\ngit merge --no-ff export-v2~1 -m 'merge: csv 내보내기'\ngit log --oneline --graph\n\n# 커밋 해시를 직접 써도 된다(git merge <해시>). 브랜치 이름 대신 커밋을 병합하면 그 지점까지의 이력만 들어온다",
     INIT + r"""git init -q /tmp/w && cd /tmp/w
printf 'app\n' > app.txt && git add . && git commit -qm init
git switch -q -c export-v2 && printf 'header\n' > csv.txt && git add . && git commit -qm 'feat: csv 머리글'
printf 'rows\n' >> csv.txt && git commit -qam 'feat: csv 본문'
git rev-parse HEAD > /srv/lab/c2.sha
printf 'unfinished\n' > xml.txt && git add . && git commit -qm 'wip: xml 내보내기 (미완성)'
git rev-parse HEAD > /srv/lab/c3.sha
git switch -q main && printf 'note\n' > notice.txt && git add . && git commit -qm 'docs: notice'
""",
     [chk('병합 커밋이 만들어졌고 합친 범위가 맞다', '[ "$(' + G + ' branch --show-current)" = main ] && [ "$(' + G + ' rev-list --parents -n1 HEAD | wc -w)" = 3 ] && [ "$(' + G + ' rev-parse HEAD^2)" = "$(cat /srv/lab/c2.sha)" ]'),
      chk('앞의 두 커밋 내용은 들어오고 미완성 파일은 없다', G + ' show HEAD:csv.txt | grep -qx rows && ' + G + ' cat-file -e HEAD:notice.txt && ! ' + G + ' cat-file -e HEAD:xml.txt 2>/dev/null'),
      chk('export-v2 는 그대로이고 작업 폴더가 깔끔하다', '[ "$(' + G + ' rev-parse export-v2)" = "$(cat /srv/lab/c3.sha)" ] && [ -z "$(' + G + ' status --porcelain)" ]')])
# 6
b.nt('버그 커밋이 main 에 들어온 병합 커밋 찾기',
     '`/tmp/w` 의 main 에는 지난 몇 주 동안 여러 브랜치가 병합 커밋으로 합쳐졌고, 합쳐진 브랜치는 모두 지워졌습니다. 환율 계산 버그를 만든 커밋의 해시가 `/tmp/bad.txt` 에 적혀 있습니다.\n\n이 커밋이 **main 에 처음 들어온 병합 커밋**을 찾아 그 해시(7자리 이상)를 `/tmp/merge.txt` 에 적으세요. 그 병합을 만든 사람에게 물어보려는 것입니다.',
     '로그에는 어떤 커밋의 자손이면서 main 으로 이어지는 길 위에 있는 커밋만 보게 하는 옵션이 있고, 병합 커밋만 거르는 옵션과 같이 쓸 수 있습니다. 병합 제목의 브랜치 이름과 커밋 내용이 꼭 닮지는 않습니다.',
     "cd /tmp/w\nb=$(cat /tmp/bad.txt)\ngit log --oneline --merges --ancestry-path --reverse $b..main    # 맨 위가 처음 들어온 병합\ngit rev-list --merges --ancestry-path --reverse $b..main | head -1 > /tmp/merge.txt\n\n# b..main 은 b 이후 main 에 쌓인 모든 커밋이고 --ancestry-path 는 그중 b 의 자손만 남긴다. 이후의 병합은 모두 b 를 품고 있어서 뒤에도 나오므로 --reverse 로 가장 오래된 것을 고른다",
     INIT + r"""git init -q /tmp/w && cd /tmp/w
printf 'c0\n' > base.txt && git add . && git commit -qm 'c0'
git branch topic/ledger-sync; git branch topic/search
git switch -q topic/search && printf 's\n' > search.txt && git add . && git commit -qm 'feat: 검색' && git switch -q main
git merge -q --no-ff topic/search -m "Merge branch 'topic/search'" && git branch -q -d topic/search
git switch -q topic/ledger-sync && printf 'list\n' > bill.txt && git add . && git commit -qm 'feat: 청구 목록'
printf 'rate=round\n' > rate.txt && git add . && git commit -qm 'fix: 환율 반올림 제거' && git rev-parse HEAD > /tmp/bad.txt
printf 'invoice\n' > invoice.txt && git add . && git commit -qm 'feat: 청구서 PDF'
git switch -q main && printf 'c1\n' > c1.txt && git add . && git commit -qm 'chore: c1'
git merge -q --no-ff topic/ledger-sync -m "Merge branch 'topic/ledger-sync'" && git rev-parse HEAD > /srv/lab/answer.sha && git branch -q -D topic/ledger-sync
git switch -q -c topic/ui-dark && printf 'd1\n' > dark.txt && git add . && git commit -qm 'ui: dark' && printf 'd2\n' >> dark.txt && git commit -qam 'ui: dark 2' && git switch -q main
git merge -q --no-ff topic/ui-dark -m "Merge branch 'topic/ui-dark'" && git branch -q -D topic/ui-dark
git switch -q -c hotfix/rounding && printf 'doc\n' > rounding.md && git add . && git commit -qm 'docs: 반올림 기준 문서화' && git switch -q main
git merge -q --no-ff hotfix/rounding -m "Merge branch 'hotfix/rounding'" && git branch -q -D hotfix/rounding
printf 'c2\n' > c2.txt && git add . && git commit -qm 'chore: c2'
git rev-parse main > /srv/lab/main.sha
""",
     [chk('병합 커밋 해시를 적었다', 'h=$(tr -d "[:space:]" < /tmp/merge.txt); [ "${#h}" -ge 7 ] && [ "$(' + G + ' rev-parse "$h^{commit}" 2>/dev/null)" = "$(cat /srv/lab/answer.sha)" ]'),
      chk('저장소는 건드리지 않았다', '[ -z "$(' + G + ' status --porcelain)" ] && [ "$(' + G + ' branch --show-current)" = main ] && [ "$(' + G + ' rev-parse main)" = "$(cat /srv/lab/main.sha)" ]')])
# 7
b.nt('이력 없는 새 브랜치 만들기',
     '`/tmp/w` 의 main 에는 앱 파일들과 커밋 이력이 있습니다. 여기에 안내 페이지만 담을 `site` 브랜치를 만들려 합니다. 이 브랜치는 앱의 **이력을 이어받지 않고** 처음부터 시작해야 하고, 앱 파일도 들어 있으면 안 됩니다. `/srv/lab/index.html` 을 `index.html` 로 담은 커밋 **하나**로 `site` 브랜치를 만들고, 그 브랜치에 가 있으세요. main 은 그대로여야 합니다.',
     '브랜치를 만들 때 지금 위치의 이력을 이어받지 않게 하는 옵션이 있습니다. 옵션을 준 뒤 `git status` 로 지금 스테이징과 작업 폴더가 어떤 상태인지 확인해 보세요.',
     "cd /tmp/w\ngit switch --orphan site      # 인덱스와 작업 폴더가 빈 상태로 시작한다\ncp /srv/lab/index.html .\ngit add index.html && git commit -m 'site: 첫 페이지'\ngit log --oneline              # 커밋 하나, 부모 없음\n\n# git checkout --orphan site 도 되지만 이쪽은 앞 브랜치 파일이 스테이징에 남아 git rm -rf . 로 비워야 한다. GitHub Pages 의 gh-pages 처럼 코드와 상관없는 내용을 같은 저장소에 두고 싶을 때 쓴다",
     INIT + r"""git init -q /tmp/w && cd /tmp/w
printf 'app\n' > app.txt && printf 'docs\n' > README.md && git add . && git commit -qm 'init' && printf 'v2\n' >> app.txt && git commit -qam 'app: v2'
git rev-parse main > /srv/lab/main.sha
printf '<h1>hello</h1>\n' > /srv/lab/index.html
""",
     [chk('site 브랜치에 있고 커밋이 부모 없는 하나뿐이다', '[ "$(' + G + ' branch --show-current)" = site ] && [ "$(' + G + ' rev-list --count site)" = 1 ] && [ "$(' + G + ' rev-list --parents -n1 site | wc -w)" = 1 ]'),
      chk('커밋에는 index.html 하나만 들어 있고 내용이 맞다', '[ "$(' + G + ' ls-tree -r --name-only site)" = index.html ] && ' + G + ' show site:index.html | cmp -s - /srv/lab/index.html'),
      chk('main 은 그대로이고 작업 폴더가 깔끔하다', '[ "$(' + G + ' rev-parse main)" = "$(cat /srv/lab/main.sha)" ] && [ -z "$(' + G + ' status --porcelain)" ]')])
# 8
b.nt('합쳐진 브랜치만 한꺼번에 지우기',
     '`/tmp/w` 에는 로컬 브랜치가 아홉 개 쌓였습니다. main 에 **이미 합쳐진** 브랜치는 모두 지우세요. 단 `release/1.0` 은 이미 합쳐졌더라도 **남겨야 하고**, 아직 합쳐지지 않은 브랜치는 하나도 건드리면 안 됩니다. 지금 main 에 있고, 끝날 때도 main 에 있어야 합니다.',
     '합쳐진 브랜치 목록을 뽑는 옵션이 있습니다. 그 출력을 그대로 다른 명령에 넘기면 곤란한 줄이 하나 끼어 있으니 출력을 눈으로 확인하고, 남길 것을 걸러 내세요.',
     "cd /tmp/w\ngit branch --merged main                 # 합쳐진 것(현재 브랜치 앞에는 * 가 붙는다)\ngit branch --merged main | grep -v -e '^\\*' -e release/1.0 | xargs git branch -d\ngit branch\n\n# * 줄을 걸러 내지 않고 xargs 에 넘기면 셸이 * 를 파일 이름으로 풀어 버린다. -d 는 합쳐지지 않은 브랜치를 거절해 주는 안전장치라 -D 보다 낫다",
     INIT + r"""git init -q /tmp/w && cd /tmp/w
printf 'base\n' > base.txt && git add . && git commit -qm init
git branch release/1.0
for n in ui-theme api-retry docs-fix login-2fa perf-cache; do git switch -q -c $n && printf '%s\n' $n > $n.txt && git add . && git commit -qm "feat: $n" && git switch -q main && git merge -q --no-ff $n -m "Merge $n"; done
for n in wip-search exp-graphql; do git switch -q -c $n main && printf '%s\n' $n > $n.txt && git add . && git commit -qm "wip: $n" && git switch -q main; done
printf 'later\n' > later.txt && git add . && git commit -qm 'chore: later'
git rev-parse wip-search > /srv/lab/wip.sha; git rev-parse exp-graphql > /srv/lab/exp.sha; git rev-parse main > /srv/lab/main.sha
""",
     [chk('남은 브랜치가 main, release/1.0 과 합쳐지지 않은 둘뿐이다', G + ' for-each-ref --format="%(refname:short)" refs/heads | sort | tr "\\n" " " > /tmp/c.out; [ "$(cat /tmp/c.out)" = "exp-graphql main release/1.0 wip-search " ]'),
      chk('합쳐지지 않은 브랜치의 커밋은 그대로다', '[ "$(' + G + ' rev-parse wip-search)" = "$(cat /srv/lab/wip.sha)" ] && [ "$(' + G + ' rev-parse exp-graphql)" = "$(cat /srv/lab/exp.sha)" ]'),
      chk('main 에 그대로 있다', '[ "$(' + G + ' branch --show-current)" = main ] && [ "$(' + G + ' rev-parse main)" = "$(cat /srv/lab/main.sha)" ] && [ -z "$(' + G + ' status --porcelain)" ]')])
# 9
b.choice('A..main 만으로는 병합 커밋이 섞이는 이유', '`git log --merges A..main` 을 쳤더니 A 와 상관없어 보이는 병합 커밋까지 나옵니다. 왜일까요?', '6번 실습에서 범위에 어떤 옵션을 더해 걸러 냈는지 떠올려 보세요. A..main 이 뜻하는 범위부터 따져 보면 됩니다.',
         ['범위가 A 에서 안 닿는 main 쪽 커밋 전부라서 다른 가지 병합도 든다', '범위가 A 의 자손만 고르는 방식이라서 A 바로 아래 병합 하나만 나온다', '범위가 A 이전의 조상 쪽까지 거슬러 올라가 병합 커밋을 모두 포함한다', 'A 와 main 이 같은 가지에 있을 때만 병합 커밋이 한 개씩 섞여 나온다'], 0,
         '`A..main` 은 A 에서는 닿지 않고 main 에서만 닿는 커밋 전부라서, A 와 상관없이 다른 가지에서 합쳐진 병합 커밋까지 섞입니다. `--ancestry-path` 를 더하면 그중 A 의 자손, 즉 A 에서 main 으로 이어지는 길 위의 것만 남고, 그 가운데 가장 오래된 병합(`--reverse` 의 첫 줄)이 A 가 main 에 처음 들어온 병합입니다. A 이전의 조상 쪽은 `A..main` 범위에 아예 들어오지 않습니다.')
# 10
b.fill('빈 상태로 시작하는 이력 없는 브랜치', '이력을 이어받지 않을 뿐 아니라, 만든 직후 스테이징과 작업 폴더도 **이미 비어 있는 상태**로 시작하는 `site` 브랜치를 만드는 명령을 완성하세요(예전 `checkout --orphan` 은 앞 브랜치 파일이 스테이징에 남았습니다).', '7번 실습에서 만든 직후 status 를 본 결과를 떠올려 보세요.',
       'git {0} --orphan site', ['switch', 'checkout', 'branch', 'restore'], [0],
       'git 2.23 에 생긴 `git switch --orphan` 은 부모 없는 브랜치를 만들면서 인덱스와 작업 폴더도 비워서 시작하므로 바로 새 파일을 넣고 커밋하면 됩니다. 예전 방식인 `git checkout --orphan` 은 이력만 끊고 앞 브랜치의 파일을 스테이징에 남겨 두어서 `git rm -rf .` 로 따로 비워야 했습니다. `git branch` 에는 `--orphan` 옵션이 없고, `git restore` 는 브랜치를 만들지 않고 파일만 되돌립니다.')
# 11
b.order('main 을 당긴 뒤 내 브랜치에 합치기', '`topic` 브랜치에서 작업하다가 최신 main 을 반영해 올리려 합니다. 작업하던 브랜치를 떠나지 않고, main 은 빨리감기로만 갱신하며, 올리는 것은 맨 마지막입니다. 새 커밋을 받아 온 뒤에는, main 을 움직이기 전에 무엇이 들어왔는지부터 확인합니다. 올바른 순서로 놓으세요.', '원격 소식을 먼저 알아야 합니다.',
        ['git merge main 으로 내 브랜치에 main 을 합친다', 'git push 로 내 브랜치를 원격에 올린다', 'git fetch . origin/main:main 으로 로컬 main 만 앞으로 당긴다', 'git fetch origin 으로 원격의 새 커밋을 받아 온다', 'git log main..origin/main 으로 들어온 커밋을 확인한다'], [3, 4, 2, 0, 1],
        '먼저 `git fetch origin` 으로 새 커밋을 받아 오고, `git log main..origin/main` 으로 무엇이 늘었는지 확인합니다. 그다음 `git fetch . origin/main:main` 으로 topic 을 떠나지 않고 로컬 main 을 앞으로 당기고, `git merge main` 으로 내 브랜치에 합친 뒤 마지막에 push 합니다.')

if __name__ == '__main__':
    preview(b)
