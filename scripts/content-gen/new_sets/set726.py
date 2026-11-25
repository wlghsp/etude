import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 726: Git 브랜치와 병합 손연습(4) — 아직 고치지 않은 릴리스 브랜치 찾기, 충돌 난 병합 취소하되 고치던 파일 지키기, 양쪽이 같은 이름으로 새로 만든 파일(add/add),
# 양쪽이 같은 파일 이름을 다르게 바꾼 충돌(rename/rename), main 에서만 항상 병합 커밋, 병합 메시지에 커밋 목록 넣기, 덧붙이기만 하는 파일의 자동 병합(union), 고치던 중에 브랜치 옮기기.
# 비교한 기존 터미널 세트(Git 전체): 53(switch -c·ff·병합 커밋·충돌 손으로 풀기·branch -d), 477(충돌 손으로 풀기·--abort·--ours/--theirs·-X·-s ours·--ff-only·--no-ff 명령줄 옵션·rerere),
#  686(--no-commit·merge-base·수정/삭제 충돌·octopus·squash 정리·unrelated·diff3·원격 브랜치 받기), 705(충돌 브랜치 점검·--autostash·fetch .·공백 충돌·중간 커밋 병합·ancestry-path·orphan·합쳐진 브랜치 일괄 삭제),
#  491(branch --merged·branch -m·worktree), 640(reset·ORIG_HEAD 는 퀴즈·reflog 로 reset --hard 되살리기), 626(push 한 병합 revert), 684(merge 드라이버 keepmine·잠금 파일 내 쪽 유지), 697(tag --contains·merge-file),
#  715(add 까지 한 충돌 다시 풀기: checkout -m·resolve-undo), 704(git cherry), 696(병합 커밋 읽기), 373(rebase·squash), 663(rebase autostash), 721(서브모듈 충돌). 퀴즈는 155·168·176(branch --contains)·184·322·324·686·705 의 병합 관련 문제까지 대조.
# 새로운 점: 1) branch --no-contains 로 수정 커밋이 이력에 아직 없는 릴리스 브랜치 고르기(697 은 tag --contains, 176 은 branch --contains 퀴즈뿐, cherry-pick 복사본은 다른 커밋이라 안 쳐지는 함정)
#  2) 충돌로 멈춘 병합을 취소하되, 병합 전에 고치던 다른 파일의 커밋 안 한 수정은 지키기(640 의 reset --hard 는 수정을 날린다, 477·373 의 merge --abort 는 수정 없는 상태. reset --hard 가 함정)
#  3) add/add 충돌: 같은 경로에 서로 다른 새 파일 → 단계 번호(:2/:3)로 한쪽을 다른 이름으로 살리기(686 은 수정/삭제, 477 은 같은 줄 수정 충돌)
#  4) rename/rename 충돌: 양쪽이 같은 파일을 다른 이름으로 바꾸고 각자 고침 → 이름을 하나로 정해 두 수정 모두 살리기(686·477 에 이름 바꿈 충돌 없음)
#  5) branch.main.mergeoptions 로 main 에서만 항상 병합 커밋(477 --no-ff 는 명령줄 한 번, 324 merge.ff 는 퀴즈뿐이고 전체 브랜치에 적용)  6) merge --log 로 병합 메시지에 합쳐진 커밋 제목 넣기
#  7) merge=union 내장 병합 방식으로 CHANGELOG 류 덧붙이기 파일의 충돌 없애기(684 는 사용자 정의 드라이버 keepmine)  8) 고치던 파일이 걸려 브랜치를 못 옮길 때 switch -m(705 의 --autostash 는 병합 쪽, 663 은 rebase 쪽).
# 샌드박스 linux. 작업 저장소는 /tmp/w.

G = 'git -C /tmp/w'
INIT = """git config --global user.name tester && git config --global user.email tester@example.com && git config --global init.defaultBranch main
git config --global --unset-all merge.ff 2>/dev/null; git config --global --unset-all merge.log 2>/dev/null; git config --global --unset-all branch.main.mergeoptions 2>/dev/null
rm -rf /tmp/w /tmp/g1 /tmp/g2 /tmp/g3 /srv/lab /tmp/*.txt && mkdir -p /srv/lab
"""

b = SetBuilder(726, 'Git 병합 손연습(4): 수정이 아직 없는 릴리스 찾기, 빨리감기 병합 취소, 같은 이름의 새 파일 충돌, 이름 바꿈 충돌, main 에서만 병합 커밋, 병합 메시지에 커밋 목록, 덧붙이기 파일 자동 병합, 고치던 중 브랜치 옮기기',
               '릴리스 브랜치 중 긴급 수정이 이력에 아직 없는 것만 찾고, 여러 커밋이 한꺼번에 들어온 빨리감기 병합을 취소하고, 양쪽이 같은 이름으로 새로 만든 파일과 같은 파일의 이름을 다르게 바꾼 충돌을 풀고, main 에서만 항상 병합 커밋이 만들어지게 정하고, 병합 메시지에 합쳐진 커밋 제목을 남기고, 덧붙이기만 하는 파일이 충돌하지 않게 규칙을 정하고, 고치던 중에 다른 브랜치로 옮겨 가는 것까지 직접 해 봅니다.',
               'linux', 'Git', 14, 90, '🧭',
               [{"title": "git branch 문서", "url": "https://git-scm.com/docs/git-branch"}, {"title": "git merge 문서", "url": "https://git-scm.com/docs/git-merge"}, {"title": "git switch 문서", "url": "https://git-scm.com/docs/git-switch"}, {"title": "gitattributes 의 merge 속성", "url": "https://git-scm.com/docs/gitattributes"}], 726)

# 1
b.nt('긴급 수정이 아직 없는 릴리스 브랜치 찾기',
     '결제 시간 초과를 고친 커밋의 해시가 `/tmp/fix.txt` 에 적혀 있습니다. `/tmp/w` 의 `release/` 아래 브랜치 가운데, 이 커밋이 **이력에 아직 들어 있지 않은** 브랜치의 이름을 한 줄에 하나씩 `/tmp/todo.txt` 에 적으세요. 수정을 복사(cherry-pick)해 넣은 브랜치는 내용은 있어도 그 커밋 자체가 이력에 있는 것은 아니니 목록에 들어갑니다. 저장소는 건드리지 마세요.',
     '브랜치 목록을 보는 명령에는 특정 커밋을 이력에 가진 브랜치만(또는 갖지 않은 브랜치만) 걸러 주는 옵션이 있습니다. 이름 패턴으로 범위도 좁힐 수 있습니다.',
     "cd /tmp/w\ngit branch --no-contains $(cat /tmp/fix.txt) 'release/*' | sed 's/^[ *]*//' > /tmp/todo.txt\ncat /tmp/todo.txt\n\n# --contains 는 반대(그 커밋이 이력에 있는 브랜치). 제목이 같은 커밋을 복사(cherry-pick)해 넣은 브랜치는 해시가 달라 --no-contains 목록에 남는다",
     INIT + r"""git init -q /tmp/w && cd /tmp/w
printf 'base\n' > app.txt && git add . && git commit -qm init
git branch release/1.0; git branch release/1.2
git switch -q -c release/1.1 && printf 'r11\n' > r11.txt && git add . && git commit -qm 'chore: 1.1 notes' && git switch -q main
git switch -q -c feature/search && printf 's\n' > search.txt && git add . && git commit -qm 'feat: search' && git switch -q main
git switch -q -c hotfix/pay && printf 'fix\n' > pay.txt && git add . && git commit -qm 'fix: 결제 시간 초과' && git rev-parse HEAD > /tmp/fix.txt && git switch -q main
git merge -q --no-ff hotfix/pay -m 'Merge hotfix/pay'
git switch -q release/1.2 && git merge -q --no-ff main -m 'Merge main into 1.2'
git switch -q -c release/1.3 main~1
git cherry-pick -x "$(cat /tmp/fix.txt)" >/dev/null && printf 'r13\n' > r13.txt && git add . && git commit -qm 'chore: 1.3 notes'
git switch -q -c release/1.4 main~1 && git cherry-pick -x "$(cat /tmp/fix.txt)" >/dev/null
git switch -q main && git branch release/2.0
git for-each-ref refs/heads > /srv/lab/refs.txt
""",
     [chk('수정이 아직 없는 릴리스 브랜치만 적었다', 'sed "s/[[:space:]]*$//" /tmp/todo.txt | grep -v "^$" | sort | tr "\\n" "," > /tmp/c.out; [ "$(cat /tmp/c.out)" = "release/1.0,release/1.1,release/1.3,release/1.4," ]'),
      chk('브랜치와 현재 위치는 그대로다', G + ' for-each-ref refs/heads | cmp -s - /srv/lab/refs.txt && [ "$(' + G + ' branch --show-current)" = main ] && [ -z "$(' + G + ' status --porcelain)" ]')])
# 2
b.nt('충돌 난 병합을 취소하되 고치던 파일은 지키기',
     '`/tmp/w` 의 main 에서 `notes.txt` 를 **고치던 중**(커밋 안 함)에 `git merge feature` 를 쳤더니 `app.conf` 에서 충돌이 났고, 지금 병합이 **멈춰 있습니다.** 이번 병합은 포기하기로 했습니다. **병합이 시작되기 전 상태로** 돌아가되, 고치던 `notes.txt` 의 수정은 **커밋하지 않은 채로 그대로** 남겨야 합니다. 브랜치 위치는 바뀌면 안 됩니다.',
     '변경을 모두 버리는 강한 되돌리기는 고치던 파일까지 날립니다. 병합이 진행 중일 때만 쓸 수 있는, 병합 전 상태로 되돌려 주는 전용 방법이 있습니다.',
     "cd /tmp/w\ngit status --short        # UU app.conf 와 M notes.txt\ngit merge --abort         # 병합 전 상태로. 병합 전부터 있던 수정은 남는다\ngit status --short        # M notes.txt\n\n# git reset --merge 도 같은 일을 한다. git reset --hard 는 notes.txt 의 수정까지 버린다",
     INIT + r"""git init -q /tmp/w && cd /tmp/w
i=1; while [ $i -le 6 ]; do printf 'n%s\n' $i >> notes.txt; i=$((i+1)); done
printf 'timeout=30\nretries=3\n' > app.conf && git add . && git commit -qm init
git switch -q -c feature && sed -i 's/^timeout=30$/timeout=45/' app.conf && git commit -qam 'ops: timeout 45'
git switch -q main && sed -i 's/^timeout=30$/timeout=60/' app.conf && git commit -qam 'ops: timeout 60'
git rev-parse main > /srv/lab/main.sha; cp app.conf /srv/lab/app.main
sed -i 's/^n3$/n3 [내 메모]/' notes.txt
git merge feature >/dev/null 2>&1; true
""",
     [chk('병합이 더는 진행 중이 아니고 main 위치는 그대로다', '[ ! -e /tmp/w/.git/MERGE_HEAD ] && [ "$(' + G + ' rev-parse main)" = "$(cat /srv/lab/main.sha)" ] && [ "$(' + G + ' branch --show-current)" = main ]'),
      chk('충돌 났던 파일이 병합 전 내용으로 돌아왔다', 'cmp -s /tmp/w/app.conf /srv/lab/app.main && ! ' + G + ' ls-files -u | grep -q .'),
      chk('고치던 notes.txt 수정은 커밋되지 않은 채 남아 있다', 'grep -q "내 메모" /tmp/w/notes.txt && [ "$(' + G + ' status --porcelain)" = " M notes.txt" ]')])
# 3
b.nt('같은 이름으로 새로 만든 파일 둘 다 살리기',
     '`/tmp/w` 에서 main 과 `feature` 가 둘 다 `conf/app.yml` 을 **새로 만들었는데** 내용이 서로 다릅니다. feature 를 main 에 합치되, main 의 것은 `conf/app.yml` 로 그대로 두고 **feature 의 것은 `conf/app-feature.yml` 이라는 이름으로** 함께 남기세요(두 파일 모두 원래 내용 그대로). 병합 커밋까지 만들어야 합니다.',
     '병합하면 충돌 때문에 파일에 양쪽 내용이 섞인 표시가 생깁니다. 충돌 중에는 인덱스가 각 쪽 버전을 따로 들고 있고, 번호로 꺼내 볼 수 있습니다(`git show :번호:경로`). 표시가 섞인 파일을 편집하는 것보다 쉽습니다.',
     "cd /tmp/w\ngit merge feature                      # CONFLICT (add/add)\ngit show :3:conf/app.yml > conf/app-feature.yml   # 3번 = 합쳐 오는 쪽(feature)\ngit checkout --ours conf/app.yml        # 2번 = 내 쪽(main) 그대로\ngit add conf/app.yml conf/app-feature.yml\ngit commit --no-edit\n\n# :1 은 공통 조상인데 add/add 에는 없다. checkout --theirs 로 feature 쪽을 파일에 꺼내 cp 해도 같다",
     INIT + r"""git init -q /tmp/w && cd /tmp/w
printf 'base\n' > base.txt && git add . && git commit -qm init
git switch -q -c feature && mkdir conf && printf 'mode: fast\nport: 9000\nlog: warn\n' > conf/app.yml && git add . && git commit -qm 'feat: app.yml (feature)'
git switch -q main && mkdir conf && printf 'mode: safe\nport: 8000\nlog: info\n' > conf/app.yml && git add . && git commit -qm 'feat: app.yml (main)'
git rev-parse main:conf/app.yml > /srv/lab/ours.blob; git rev-parse feature:conf/app.yml > /srv/lab/theirs.blob
""",
     [chk('feature 가 합쳐진 병합 커밋이다', '[ "$(' + G + ' branch --show-current)" = main ] && ' + G + ' merge-base --is-ancestor feature HEAD && [ "$(' + G + ' rev-list --parents -n1 HEAD | wc -w)" = 3 ]'),
      chk('main 의 파일은 app.yml 로, feature 의 파일은 app-feature.yml 로 남았다', '[ "$(' + G + ' rev-parse HEAD:conf/app.yml)" = "$(cat /srv/lab/ours.blob)" ] && [ "$(' + G + ' rev-parse HEAD:conf/app-feature.yml)" = "$(cat /srv/lab/theirs.blob)" ]'),
      chk('병합이 깔끔히 끝났다', '[ ! -e /tmp/w/.git/MERGE_HEAD ] && [ -z "$(' + G + ' status --porcelain)" ]')])
# 4
b.nt('같은 파일의 이름을 다르게 바꾼 충돌',
     '`/tmp/w` 의 낡은 `util.txt` 를 main 은 `tools.txt` 로, `reorg` 브랜치는 `helpers.txt` 로 **이름을 바꾸고** 각자 한 줄씩 고쳤습니다. reorg 를 main 에 병합하세요. 팀 결정은 최종 이름이 **`helpers.txt`** 이고, **양쪽의 수정이 모두** 들어 있어야 합니다. 마지막에 `util.txt`·`tools.txt` 는 없어야 하고 병합 커밋이 만들어져야 합니다.',
     '그냥 병합하면 같은 파일을 두 이름으로 바꿨다며 충돌합니다. 손으로 내용을 합치기보다, 병합하기 전에 main 쪽 이름을 reorg 쪽에 맞춰 두면 어떨까요?',
     "cd /tmp/w\ngit merge reorg            # CONFLICT (rename/rename)\ngit merge --abort\ngit mv tools.txt helpers.txt\ngit commit -m 'rename: tools.txt -> helpers.txt'\ngit merge --no-edit reorg   # 이제 양쪽이 같은 이름이라 수정이 자동으로 합쳐진다\nhead -1 helpers.txt; tail -1 helpers.txt\n\n# 이미 충돌한 상태에서 git merge-file 이나 :2:/:3: 버전을 손으로 합쳐도 결과는 같다",
     INIT + r"""git init -q /tmp/w && cd /tmp/w
i=1; while [ $i -le 30 ]; do printf 'line %s\n' $i >> util.txt; i=$((i+1)); done; printf 'keep\n' > keep.txt
git add . && git commit -qm init
git switch -q -c reorg && git mv util.txt helpers.txt && sed -i 's/^line 30$/line 30 reorg/' helpers.txt && git commit -qam 'refactor: helpers'
git switch -q main && git mv util.txt tools.txt && sed -i 's/^line 1$/line 1 main/' tools.txt && git commit -qam 'refactor: tools'
""",
     [chk('reorg 가 합쳐진 병합 커밋이다', '[ "$(' + G + ' branch --show-current)" = main ] && ' + G + ' merge-base --is-ancestor reorg HEAD && [ "$(' + G + ' rev-list --parents -n1 HEAD | wc -w)" = 3 ]'),
      chk('파일 이름이 helpers.txt 로 하나가 됐다', '[ "$(' + G + ' ls-tree -r --name-only HEAD | tr "\\n" " ")" = "helpers.txt keep.txt " ]'),
      chk('두 수정이 모두 들어 있다', G + ' show HEAD:helpers.txt > /tmp/c.out; [ "$(wc -l < /tmp/c.out)" = 30 ] && [ "$(head -1 /tmp/c.out)" = "line 1 main" ] && [ "$(tail -1 /tmp/c.out)" = "line 30 reorg" ] && [ "$(sed -n 15p /tmp/c.out)" = "line 15" ]'),
      chk('병합이 깔끔히 끝났다', '[ ! -e /tmp/w/.git/MERGE_HEAD ] && [ -z "$(' + G + ' status --porcelain)" ]')])
# 5
b.nt('main 에서만 항상 병합 커밋 만들기',
     '`/tmp/w` 에서 팀 규칙이 정해졌습니다. **main 브랜치에 합칠 때는** 빨리감기가 가능한 경우에도 항상 병합 커밋을 남깁니다(누가 언제 합쳤는지 보이게). 다른 브랜치에 합칠 때는 지금처럼 가능하면 빨리감기로 합쳐지게 둡니다. 매번 옵션을 입력하지 않아도 평소 `git merge 브랜치` 한 줄만으로 이렇게 동작하도록 이 저장소에 설정하세요.',
     '설정 키 이름에 브랜치 이름이 들어가는 항목이 있습니다. 모든 브랜치에 적용되는 설정으로는 "다른 브랜치는 평소대로" 조건을 지키지 못합니다.',
     "cd /tmp/w\ngit config branch.main.mergeoptions --no-ff\ngit config --get branch.main.mergeoptions\n\n# merge.ff=false 는 모든 브랜치에 적용돼 조건에 안 맞는다. 설정은 .git/config 에 [branch \"main\"] 아래 mergeoptions 로 남는다",
     INIT + r"""git init -q /tmp/w && cd /tmp/w
printf 'base\n' > base.txt && git add . && git commit -qm init
""",
     [chk('이 저장소의 설정만으로 main 에서 합치면 병합 커밋이 된다', 'export HOME=/tmp/nohome GIT_CONFIG_NOSYSTEM=1 GIT_AUTHOR_NAME=t GIT_AUTHOR_EMAIL=t@e.com GIT_COMMITTER_NAME=t GIT_COMMITTER_EMAIL=t@e.com; rm -rf /tmp/g1; cp -a /tmp/w /tmp/g1; cd /tmp/g1 && git switch -q main && git switch -q -c f1 && printf x > x.txt && git add . && git commit -qm x && git switch -q main && git merge --no-edit f1 > /tmp/g1.out 2>&1; r=$(git rev-list --parents -n1 HEAD | wc -w); cd /; rm -rf /tmp/g1 /tmp/g1.out; [ "$r" = 3 ]'),
      chk('다른 브랜치에서는 빨리감기로 합쳐진다', 'export HOME=/tmp/nohome GIT_CONFIG_NOSYSTEM=1 GIT_AUTHOR_NAME=t GIT_AUTHOR_EMAIL=t@e.com GIT_COMMITTER_NAME=t GIT_COMMITTER_EMAIL=t@e.com; rm -rf /tmp/g2; cp -a /tmp/w /tmp/g2; cd /tmp/g2 && git switch -q -c dev && git switch -q -c f2 && printf y > y.txt && git add . && git commit -qm y && git switch -q dev && git merge --no-edit f2 > /tmp/g2.out 2>&1; r=$(git rev-list --parents -n1 HEAD | wc -w); cd /; rm -rf /tmp/g2 /tmp/g2.out; [ "$r" = 2 ]'),
      chk('저장소 내용은 건드리지 않았다', '[ "$(' + G + ' rev-list --count --all)" = 1 ] && [ -z "$(' + G + ' status --porcelain)" ]')])
# 6
b.nt('병합 메시지에 합쳐진 커밋 제목 남기기',
     '`/tmp/w` 의 `feature` 에는 커밋이 네 개 있습니다. 릴리스 노트를 쓸 때 쓰려고, feature 를 main 에 합치는 **병합 커밋의 메시지 본문에 합쳐진 커밋 네 개의 제목이 한 줄씩 들어가게** 하세요. 병합 커밋(부모 둘)이어야 하고, 제목을 손으로 옮겨 적지 말고 git 이 만들어 주게 하세요.',
     '병합 명령과 설정에 병합 메시지에 합쳐진 커밋 요약을 덧붙이는 옵션이 있습니다. 기본 병합 메시지에는 브랜치 이름뿐입니다.',
     "cd /tmp/w\ngit merge --log --no-edit feature\ngit log -1 --format=%B\n\n# 계속 쓰려면 git config merge.log true. 숫자를 주면(--log=3) 그 개수까지만 넣는다. 기본 20개",
     INIT + r"""git init -q /tmp/w && cd /tmp/w
printf 'base\n' > base.txt && git add . && git commit -qm init
git switch -q -c feature
printf 'p\n' > p.txt && git add . && git commit -qm 'feat: 주문 목록 페이지'
printf 'q\n' > q.txt && git add . && git commit -qm 'fix: 날짜 정렬 오류'
printf 'r\n' > r.txt && git add . && git commit -qm 'perf: 목록 캐시'
printf 's\n' > s.txt && git add . && git commit -qm 'docs: 사용법'
git switch -q main && printf 'n\n' > notice.txt && git add . && git commit -qm 'chore: notice'
""",
     [chk('병합 커밋이다', '[ "$(' + G + ' branch --show-current)" = main ] && ' + G + ' merge-base --is-ancestor feature HEAD && [ "$(' + G + ' rev-list --parents -n1 HEAD | wc -w)" = 3 ]'),
      chk('본문에 커밋 네 개의 제목이 모두 들어 있다', G + ' log -1 --format=%B > /tmp/msg.out; for t in "feat: 주문 목록 페이지" "fix: 날짜 정렬 오류" "perf: 목록 캐시" "docs: 사용법"; do grep -qF "$t" /tmp/msg.out || exit 1; done'),
      chk('제목이 한 줄에 하나씩 들어 있다', G + ' log -1 --format=%B > /tmp/msg.out; grep -qx "\\* feature:" /tmp/msg.out && n=$(grep -cE "^[[:space:]]*(\\*[[:space:]]*)?(feat|fix|perf|docs): " /tmp/msg.out); [ "$n" = 4 ] && [ -z "$(' + G + ' status --porcelain)" ]')])
# 7
b.nt('덧붙이기만 하는 파일이 충돌하지 않게 하기',
     '`/tmp/w` 의 `CHANGELOG.md` 는 모두가 맨 끝에 줄을 **덧붙이기만** 하는 파일이라, 두 사람이 동시에 덧붙이면 매번 충돌합니다. main 과 `notes` 브랜치도 같은 자리에 서로 다른 줄을 덧붙인 상태입니다. 앞으로 이 파일은 **양쪽이 덧붙인 줄을 모두 남기며 알아서 합쳐지도록** 저장소에 규칙을 정해 두고, `notes` 를 main 에 병합하세요(충돌 표시 없이, 병합 커밋으로).',
     '파일 종류별로 병합 방식을 정하는 속성 파일이 있습니다. 병합 방식 중에는 양쪽 줄을 모두 남기는 내장 방식이 있어서 따로 프로그램을 등록하지 않아도 됩니다. 규칙은 병합하기 전에 있어야 합니다.',
     "cd /tmp/w\nprintf 'CHANGELOG.md merge=union\\n' > .gitattributes\ngit add .gitattributes && git commit -m 'chore: CHANGELOG 는 union 병합'\ngit merge --no-edit notes\ncat CHANGELOG.md\n\n# .git/info/attributes 에 적어도 동작한다(커밋되지 않는 개인 규칙). union 은 줄의 순서를 보장하지 않으니 순서가 중요한 파일에는 쓰지 않는다",
     INIT + r"""git init -q /tmp/w && cd /tmp/w
printf '# Changelog\n- 2.0 첫 공개\n' > CHANGELOG.md && printf 'app\n' > app.txt && git add . && git commit -qm init
git switch -q -c notes && printf -- '- 2.1 알림 기능 (notes)\n' >> CHANGELOG.md && git commit -qam 'docs: notes changelog'
git switch -q main && printf -- '- 2.1 로그인 개선 (main)\n' >> CHANGELOG.md && git commit -qam 'docs: main changelog'
""",
     [chk('notes 가 합쳐진 병합 커밋이고 양쪽 줄이 모두 있다', '[ "$(' + G + ' branch --show-current)" = main ] && ' + G + ' merge-base --is-ancestor notes HEAD && [ "$(' + G + ' rev-list --parents -n1 HEAD | wc -w)" = 3 ] && grep -qF "(notes)" /tmp/w/CHANGELOG.md && grep -qF "(main)" /tmp/w/CHANGELOG.md && ! grep -qE "^(<<<<<<<|=======|>>>>>>>)" /tmp/w/CHANGELOG.md && [ -z "$(' + G + ' status --porcelain)" ]'),
      chk('앞으로도 같은 자리에 덧붙인 두 줄이 충돌 없이 합쳐진다', 'rm -rf /tmp/g3; cp -a /tmp/w /tmp/g3; cd /tmp/g3 && git switch -q -c t1 && printf -- "- 3.0 t1\\n" >> CHANGELOG.md && git commit -qam t1 && git switch -q main && printf -- "- 3.0 m1\\n" >> CHANGELOG.md && git commit -qam m1 && git merge --no-edit t1 > /tmp/g3.out 2>&1; r=$?; a=$(grep -c "3.0 t1" CHANGELOG.md); c=$(grep -c "3.0 m1" CHANGELOG.md); cd /; rm -rf /tmp/g3 /tmp/g3.out; [ "$r" = 0 ] && [ "$a" = 1 ] && [ "$c" = 1 ]')])
# 8
b.nt('고치던 중에 다른 브랜치로 옮겨 가기',
     '`/tmp/w` 의 main 에서 `app.conf` 를 **고치는 중**(커밋 안 함, 로그 수준 줄)입니다. 그런데 `dev` 브랜치에서 급한 확인을 해야 해서 `git switch dev` 를 쳤더니 내 수정이 덮어써진다며 거절됩니다.\n\n**내 수정을 잃지 않고** `dev` 로 옮겨 가세요. 끝났을 때 dev 에 있고, 내 수정은 **커밋하지 않은 채 작업 폴더에** 그대로 있어야 하며(dev 의 변경과 함께), 임시로 치워 둔 것이 남아 있으면 안 됩니다.',
     '수정을 치웠다 되돌리는 방법도 되지만, 브랜치를 옮기는 명령에 현재 수정을 새 브랜치에 병합해 가져가는 옵션이 있습니다. 파일의 같은 줄만 겹치지 않으면 깔끔하게 따라옵니다.',
     "cd /tmp/w\ngit switch dev        # error: Your local changes ... would be overwritten by checkout\ngit switch -m dev     # 현재 수정을 dev 의 파일에 3-way 로 합쳐서 가져간다\ngit status --short    # M app.conf\ngit stash list        # 비어 있다\n\n# git stash → git switch dev → git stash pop 도 같은 결과다. 같은 줄이 겹치면 -m 은 충돌 표시를 남긴다",
     INIT + r"""git init -q /tmp/w && cd /tmp/w
printf 'name=svc\ntimeout=30\nretries=3\nport=8080\nhost=0.0.0.0\nuser=app\npool=5\nmode=prod\nlog=info\nend=1\n' > app.conf && printf 'v1\n' > app.txt
git add . && git commit -qm init
git switch -q -c dev && sed -i 's/^timeout=30$/timeout=45/' app.conf && git commit -qam 'ops: dev timeout' && git switch -q main
sed -i 's/^log=info$/log=debug/' app.conf
git rev-parse main > /srv/lab/main.sha; git rev-parse dev > /srv/lab/dev.sha
""",
     [chk('dev 브랜치에 있고 두 브랜치는 그대로다', '[ "$(' + G + ' branch --show-current)" = dev ] && [ "$(' + G + ' rev-parse dev)" = "$(cat /srv/lab/dev.sha)" ] && [ "$(' + G + ' rev-parse main)" = "$(cat /srv/lab/main.sha)" ]'),
      chk('내 수정과 dev 의 변경이 작업 폴더에 함께 있다', 'grep -qx log=debug /tmp/w/app.conf && grep -qx timeout=45 /tmp/w/app.conf && ! grep -qE "^(<<<<<<<|=======|>>>>>>>)" /tmp/w/app.conf'),
      chk('수정은 커밋되지 않았고 치워 둔 것도 없다', G + ' show HEAD:app.conf | grep -qx log=info && [ -z "$(' + G + ' stash list)" ] && [ "$(' + G + ' status --porcelain)" = " M app.conf" ]')])
# 9
b.choice('--no-contains 목록에 복사해 넣은 수정이 남는 이유', '`git branch --no-contains <수정 커밋>` 으로 릴리스 브랜치를 걸렀더니, 같은 제목의 수정을 `cherry-pick` 으로 이미 넣어 둔 `release/1.3` 이 **목록에 나옵니다.** 왜일까요?', '1번 실습에서 목록에 들어갔던 브랜치를 떠올려 보세요. git 이 "들어 있다"를 무엇으로 판단하는지 생각해 보면 됩니다.',
         ['내용은 같지만 해시가 다른 새 커밋이 만들어져 원래 커밋은 이력에 없기 때문이다', 'cherry-pick 으로 넣은 커밋은 브랜치에 기록되지 않고 작업 폴더에만 적용되기 때문이다', '--no-contains 는 제목이 같은 커밋이 둘 이상이면 모두 목록에서 빼기 때문이다', '릴리스 브랜치는 이름 때문에 --no-contains 검사를 항상 건너뛰기 때문이다'], 0,
         '`--contains`/`--no-contains` 는 커밋 **해시가 브랜치의 이력(조상)에 있는지**로 판단합니다. cherry-pick 은 같은 변경을 담은 새 커밋을 만들어 부모와 시각이 달라 해시가 다르므로, 내용은 들어 있어도 원래 커밋은 이력에 없는 것으로 봅니다. 그래서 복사해 넣은 브랜치도 `--no-contains` 목록에 남습니다. 내용 기준으로 따지려면 `git cherry` 처럼 변경 내용으로 비교하는 도구를 씁니다.')
# 10
b.fill('양쪽 줄을 모두 남기는 병합 방식', '`CHANGELOG.md` 처럼 덧붙이기만 하는 파일을 병합할 때 양쪽이 덧붙인 줄을 **모두 남기는** git 내장 병합 방식을 `.gitattributes` 에 정하는 줄을 완성하세요.', '7번 실습에서 적은 규칙을 떠올려 보세요.',
       'CHANGELOG.md merge={0}', ['union', 'ours', 'theirs', 'binary'], [0],
       '`merge=union` 은 충돌이 나는 구간에서 양쪽 줄을 모두 남기는 내장 방식입니다(순서는 보장하지 않습니다). `ours`·`theirs` 라는 이름의 내장 방식은 없고 쓰려면 사용자 정의 드라이버를 따로 등록해야 합니다. `binary` 는 내용을 합치지 않고 충돌로 두는 방식입니다.')
# 11
b.order('이름 바꿈 충돌을 이름부터 맞춰 푸는 순서', '`main` 이 `util.txt` 를 `tools.txt` 로, 합칠 브랜치가 `helpers.txt` 로 이름을 바꿔 **이름 바꿈 충돌로 병합이 막힌 상태**입니다. 팀 결정에 따라 합칠 브랜치의 이름(`helpers.txt`)으로 통일하며, 마지막 단계는 다시 병합하는 것입니다. 올바른 순서로 놓으세요.', '지금 병합이 어떤 상태인지부터 생각해 보세요.',
        ['git merge 브랜치 로 다시 병합한다', 'git mv tools.txt helpers.txt 로 이름을 맞춘다', 'git merge --abort 로 막힌 병합을 취소한다', 'git commit 으로 이름 바꾼 것을 커밋한다'], [2, 1, 3, 0],
        '충돌 난 병합은 먼저 `--abort` 로 취소해야 새 커밋을 만들 수 있습니다. 그다음 main 쪽 이름을 합칠 브랜치와 같게 `git mv` 하고 커밋한 뒤 다시 병합하면, 양쪽이 같은 이름이라 각자의 수정이 자동으로 합쳐집니다.')

if __name__ == '__main__':
    preview(b)
