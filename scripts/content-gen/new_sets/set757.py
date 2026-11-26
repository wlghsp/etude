import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 757: Git 브랜치와 병합 손연습(5) — 원격에서 사라진 브랜치의 로컬 정리, 충돌 없이 합쳐졌는데 깨진 결과 고치기, 양쪽 목록 수정을 모두 살리며 충돌 풀기,
# 줄바꿈 때문에 파일 전체가 충돌, 원격 기본 브랜치 이름이 바뀐 뒤 따라가기, 파일 이름과 겹치는 브랜치 이름.
# 비교한 기존 터미널 세트(Git 전체): 53(switch -c·ff·병합 커밋·충돌 손으로 풀기·branch -d), 477(충돌 풀기·--abort·--ours/--theirs·-X theirs·-s ours·--ff-only·--no-ff·rerere),
#  686(--no-commit·merge-base·수정/삭제 충돌·octopus·squash 뒤 정리·unrelated·diff3·원격 브랜치 받기), 705(충돌 점검·--autostash·fetch .·공백 충돌·중간 커밋 병합·ancestry-path·orphan·합쳐진 브랜치 일괄 삭제),
#  726(--no-contains·merge --abort 하되 수정 지키기·add/add·rename/rename·mergeoptions·--log·union·switch -m), 491(branch --merged·branch -m 기본), 495(push --delete·fetch --prune·set-upstream-to),
#  626(원격 추적 브랜치만 prune·병합 revert), 673(init 기본 브랜치 이름·원격 이름 바꾸기), 697(원격 기본 브랜치·릴리스 커밋 알아내기), 655(add --renormalize 로 줄바꿈 정리),
#  684(merge 드라이버), 54·94·625·628(clone·pull·push·PR), 373·476·663·674(rebase·squash), 640·751(reset·revert·복구), 715(충돌 다시 풀기), 731(충돌 단계 뽑기), 746·685(검색).
#  퀴즈는 318(사라진 원격 브랜치 정리 채우기)·320(브랜치 이름 바꾸기 채우기)·324·626·686·705·726 의 병합 관련 문제까지 대조.
# 새로운 점: 1) 원격에서 지워진 브랜치의 "로컬 브랜치"를 `: gone]` 표시로 가려 합쳐진 것만 지우기(626:2 는 원격 추적 브랜치 prune, 495 는 원격 쪽 삭제, 705:8 은 합쳐진 브랜치 일괄 삭제라 upstream 상태를 안 봄. 합쳐진 것·안 지워진 원격·로컬 전용 브랜치를 함정으로 둠)
#  2) 충돌 없이 깨끗하게 합쳐졌지만 실행하면 깨지는 "의미상 충돌"을 합친 뒤 시험해 고치기(477·53 은 줄 충돌, 686:2 는 갈라진 지점 비교)
#  3) 한쪽이 지운 목록 항목이 상대 쪽 추가 줄과 맞닿아 충돌할 때 지운 것은 그대로 두고 추가만 살리기(686:3 은 수정/삭제 파일 충돌, 726:7 은 union 자동 병합, 477 은 값이 다른 줄)
#  4) 한쪽이 줄바꿈(CRLF→LF)을 통째로 바꿔 파일 전체가 충돌할 때 병합 전략 옵션으로 양쪽 수정을 살리기(655 는 이미 있는 파일의 add --renormalize, 705:4 는 들여쓰기만 다른 충돌)
#  5) 원격의 기본 브랜치 이름이 master→main 으로 바뀐 뒤 로컬 이름·추적·origin/HEAD·옛 흔적을 정리하고 내 커밋을 새 main 에 합치기(673 은 새 저장소의 이름, 697 은 읽기만, 495 는 upstream 수동 지정)
#  6) `release` 브랜치가 있어서 `release/2.0` 을 못 만드는 이름 충돌(디렉터리/파일 ref 충돌)을 이름을 옮겨 풀기(491·320 은 이름 바꾸기 기본만, 이 충돌은 DB 에 없음).
# 샌드박스 linux. 작업 저장소는 /tmp/w(원격 흉내는 /srv/lab/origin.git).

G = 'git -C /tmp/w'
INIT = """git config --global user.name tester && git config --global user.email tester@example.com && git config --global init.defaultBranch main
git config --global --unset-all merge.ff 2>/dev/null; git config --global --unset-all pull.ff 2>/dev/null; git config --global --unset-all pull.rebase 2>/dev/null
rm -rf /tmp/w /tmp/o2 /tmp/c1 /tmp/c.* /srv/lab && mkdir -p /srv/lab
"""
ADD = "git add . && git commit -qm"

b = SetBuilder(757, 'Git 병합 손연습(5): 사라진 원격의 로컬 브랜치 정리, 깨끗이 합쳐졌는데 깨진 결과, 양쪽 목록 수정을 살리며 충돌 풀기, 줄바꿈으로 파일 전체가 충돌, 기본 브랜치 이름 변경 따라가기, 겹치는 브랜치 이름',
               '원격에서 이미 지워진 브랜치 중 합쳐진 것만 로컬에서 정리하고, 충돌 없이 합쳐졌지만 실행하면 깨지는 결과를 시험해 고치고, 한쪽이 지운 목록 항목을 살리지 않게 충돌을 풀고, 줄바꿈이 통째로 바뀐 브랜치를 병합하고, 원격 기본 브랜치 이름이 바뀐 뒤 내 저장소를 따라가게 하고, 파일처럼 이미 있는 브랜치 이름과 겹칠 때 이름을 옮기는 것까지 직접 해 봅니다.',
               'linux', 'Git', 14, 90, '🌿',
               [{"title": "git branch 문서", "url": "https://git-scm.com/docs/git-branch"}, {"title": "git merge 문서", "url": "https://git-scm.com/docs/git-merge"}, {"title": "git remote 문서", "url": "https://git-scm.com/docs/git-remote"}, {"title": "git config 문서", "url": "https://git-scm.com/docs/git-config"}], 757)

# 1
b.nt('원격에서 지워진 브랜치를 로컬에서 정리하기',
     '`/tmp/w` 의 `origin` 에서 팀원들이 다 쓴 브랜치 몇 개를 지웠습니다. 로컬 브랜치 중 **원격에서 이미 지워졌고, main 에도 이미 합쳐진** 브랜치만 로컬에서 지우세요. 원격에서 지워졌더라도 main 에 합쳐지지 않은 브랜치와, 원격에 아직 있거나 원격에 올린 적 없는 브랜치는 그대로 두어야 하고, 원격 저장소는 건드리지 않습니다.',
     '원격 상황을 새로 받아 와야 어느 브랜치가 사라졌는지 알 수 있습니다. 브랜치를 자세히 보여 주는 옵션이 각 브랜치의 연결 상태도 알려 줍니다. 지울 때 쓰는 명령은 합쳐지지 않았으면 스스로 거절합니다.',
     "cd /tmp/w\ngit fetch --prune\ngit branch -vv          # [origin/...: gone] 이 붙은 것이 원격에서 지워진 브랜치\nfor b in $(git for-each-ref --format='%(refname:short) %(upstream:track)' refs/heads | sed -n 's/ \\[gone\\]$//p'); do git branch -d \"$b\" || true; done\ngit branch\n\n# -d 는 합쳐지지 않은 브랜치를 거절해 준다(-D 로 밀어붙이면 원격에서도 사라진 커밋을 잃을 수 있다). --merged 로만 지우면 원격에 아직 있는 브랜치와 로컬 전용 브랜치까지 지우게 된다",
     INIT + r"""git init -q --bare /srv/lab/origin.git
git clone -q /srv/lab/origin.git /tmp/w 2>/dev/null; cd /tmp/w
printf 'base\n' > app.txt && git add . && git commit -qm init && git push -q -u origin main 2>/dev/null
mk() { git switch -q -c "$1"; printf '%s\n' "$1" > "$(echo "$1" | tr / _).txt"; git add .; git commit -qm "$1 작업"; }
mk ana/login && git push -q -u origin ana/login 2>/dev/null; git switch -q main; git merge -q --no-ff ana/login -m 'Merge ana/login'
mk ana/export && git push -q -u origin ana/export 2>/dev/null; git switch -q main; git merge -q --no-ff ana/export -m 'Merge ana/export'
mk ben/csv && git push -q -u origin ben/csv 2>/dev/null; git switch -q main; git merge -q --no-ff ben/csv -m 'Merge ben/csv'
mk cho/theme; git switch -q main; git merge -q --no-ff cho/theme -m 'Merge cho/theme'
mk dev/spike && git push -q -u origin dev/spike 2>/dev/null; git switch -q main
mk ben/report && git push -q -u origin ben/report 2>/dev/null; printf 'more\n' >> ben_report.txt; git commit -qam 'ben/report 추가 작업'; git switch -q main
git push -q origin main 2>/dev/null
git clone -q /srv/lab/origin.git /tmp/o2 2>/dev/null && git -C /tmp/o2 push -q origin --delete ana/login ana/export dev/spike ben/report 2>/dev/null
rm -rf /tmp/o2
""",
     [chk('원격에서 지워졌고 합쳐진 로컬 브랜치가 정리됐다', '! ' + G + ' rev-parse --verify -q refs/heads/ana/login >/dev/null && ! ' + G + ' rev-parse --verify -q refs/heads/ana/export >/dev/null'),
      chk('그 밖의 브랜치는 하나도 지워지지 않았다', '[ "$(' + G + ' for-each-ref --format="%(refname:short)" refs/heads | sort | tr "\\n" " ")" = "ben/csv ben/report cho/theme dev/spike main " ] && [ "$(' + G + ' rev-list --count main..ben/report)" = 2 ] && [ "$(' + G + ' rev-list --count main..dev/spike)" = 1 ]'),
      chk('원격 저장소는 그대로다', '[ "$(git -C /srv/lab/origin.git for-each-ref --format="%(refname:short)" refs/heads | sort | tr "\\n" " ")" = "ben/csv main " ]')])
# 2
b.nt('충돌 없이 합쳐졌는데 실행하면 깨지는 결과 고치기',
     '`/tmp/w` 의 main 에 `rename-api`(함수 이름을 바꾼 브랜치)와 `report`(리포트 스크립트를 새로 추가한 브랜치)를 모두 합치세요. 합친 뒤에는 `sh /tmp/w/all.sh` 가 **오류 없이 끝나야** 하고, 그때 출력은 세 줄이어야 합니다. 합친 결과는 모두 커밋하세요. `lib.sh`·`app.sh`·`all.sh` 는 고치지 않습니다.',
     '두 브랜치는 서로 다른 파일을 고쳐 줄 충돌은 나지 않을 수 있습니다. 그래도 합친 뒤에 실제로 돌려 봐야 알 수 있는 문제가 있습니다. 오류 메시지가 어느 스크립트를 가리키는지 읽어 보세요.',
     "cd /tmp/w\ngit merge --no-edit rename-api\ngit merge --no-edit report\nsh all.sh || true         # 리포트 스크립트가 옛 함수 이름 greet 을 부른다고 실패\nsed -i 's/greet/say_hello/' tools/report.sh\nsh all.sh\ngit commit -qam 'tools: 바뀐 함수 이름으로 호출'\n\n# 줄이 겹치지 않아 충돌 없이 합쳐져도 의미가 어긋날 수 있다. lib.sh 에 greet 별명을 되살리는 방법은 이름을 바꾼 목적을 지우므로 쓰지 않는다. 합치기 전에 --no-commit 으로 멈춰 고친 뒤 커밋해도 같은 결과다",
     INIT + r"""git init -q /tmp/w && cd /tmp/w && mkdir tools
printf 'greet() { echo "안녕하세요, $1"; }\n' > lib.sh
printf '. ./lib.sh\ngreet "$1"\n' > app.sh
printf 'echo "도구 준비 완료"\n' > tools/clock.sh
printf 'cd "$(dirname "$0")" || exit 1\nfor s in app.sh tools/*.sh; do sh "$s" 지민 || exit 1; done\n' > all.sh
git add . && git commit -qm 'init'
git switch -q -c rename-api && printf 'say_hello() { echo "안녕하세요, $1"; }\n' > lib.sh && printf '. ./lib.sh\nsay_hello "$1"\n' > app.sh && git commit -qam 'lib: greet 를 say_hello 로 이름 변경'
git switch -q main && git switch -q -c report && printf '. ./lib.sh\necho "리포트: $(greet "$1")"\n' > tools/report.sh && git add . && git commit -qm 'tools: 리포트 스크립트 추가'
git switch -q main
""",
     [chk('두 브랜치가 모두 main 에 합쳐졌다', G + ' merge-base --is-ancestor rename-api main && ' + G + ' merge-base --is-ancestor report main && [ "$(' + G + ' branch --show-current)" = main ]'),
      chk('all.sh 가 오류 없이 끝나고 출력이 맞다', 'cd /tmp/w && timeout 10 sh /tmp/w/all.sh > /tmp/c.out 2>&1; rc=$?; printf "안녕하세요, 지민\\n도구 준비 완료\\n리포트: 안녕하세요, 지민\\n" > /tmp/c.exp; cmp -s /tmp/c.out /tmp/c.exp; r2=$?; rm -f /tmp/c.out /tmp/c.exp; [ $rc = 0 ] && [ $r2 = 0 ]'),
      chk('이름 바꾼 쪽 파일은 그대로고 고친 내용은 커밋됐다', 'cd /tmp/w && c=$(git log --all -1 --format=%H --grep="say_hello 로 이름 변경") && git diff --quiet $c HEAD -- lib.sh app.sh && ! grep -q greet tools/report.sh && ! grep -q greet lib.sh && grep -qF "lib.sh" tools/report.sh && grep -qF "say_hello " tools/report.sh && [ -z "$(git status --porcelain)" ] && git diff --quiet "$(git rev-list --max-parents=0 HEAD)" HEAD -- all.sh')])
# 3
b.nt('양쪽 목록 수정을 모두 살리며 충돌 풀기',
     '`/tmp/w` 의 `allowed_hosts.txt` 는 알파벳 순으로 정렬된 허용 호스트 목록입니다. main 에서 한 일과 `feature/login-host` 에서 한 일이 서로 달라, 이 브랜치를 main 에 병합하면 충돌이 납니다. **두 브랜치가 의도한 변화를 모두 살려** 병합을 마치세요. 목록은 정렬된 채로, 줄마다 중복 없이, 충돌 표시 없이 남아야 합니다.',
     '충돌 표시에는 양쪽이 가진 내용만 나옵니다. 어느 쪽이 무엇을 왜 했는지는 두 브랜치의 커밋 메시지와 변경 내용에 적혀 있습니다. 갈라지기 전 모습과 비교해 보세요.',
     "cd /tmp/w\ngit log --oneline --all -- allowed_hosts.txt\ngit merge feature/login-host         # 충돌\ngit diff | head -20\ngit show main --stat\n# main 은 legacy 를 폐기해 지웠고, feature 는 그 옆에 login 을 더했다 -> 지운 것은 지운 채로, 더한 것은 살린다\nprintf 'api.example.com\\nbatch.example.com\\nlogin.example.com\\nmail.example.com\\nmonitor.example.com\\nweb.example.com\\n' > allowed_hosts.txt\ngit add allowed_hosts.txt && git commit -qm 'Merge feature/login-host'\n\n# 충돌 구간에 보이는 줄을 모두 남기면 지운 항목이 되살아나고, -X ours 는 추가한 항목이, -X theirs 는 지운 상태가 사라진다",
     INIT + r"""git init -q /tmp/w && cd /tmp/w
printf 'api.example.com\nbatch.example.com\nlegacy.example.com\nmail.example.com\nweb.example.com\n' > allowed_hosts.txt && git add . && git commit -qm 'init: 허용 호스트 목록'
git switch -q -c feature/login-host && printf 'api.example.com\nbatch.example.com\nlegacy.example.com\nlogin.example.com\nmail.example.com\nweb.example.com\n' > allowed_hosts.txt && git commit -qam 'allowed_hosts: 로그인 서버 추가'
git switch -q main && printf 'api.example.com\nbatch.example.com\nmail.example.com\nmonitor.example.com\nweb.example.com\n' > allowed_hosts.txt && git commit -qam 'allowed_hosts: 폐기한 legacy 서버를 빼고 모니터링 서버 추가'
""",
     [chk('feature/login-host 가 병합 커밋으로 합쳐졌다', G + ' merge-base --is-ancestor feature/login-host HEAD && [ "$(' + G + ' rev-list --parents -n1 HEAD | wc -w)" = 3 ] && [ ! -e /tmp/w/.git/MERGE_HEAD ] && [ "$(' + G + ' branch --show-current)" = main ]'),
      chk('목록이 의도한 대로 정렬된 채 남았다', 'printf "api.example.com\\nbatch.example.com\\nlogin.example.com\\nmail.example.com\\nmonitor.example.com\\nweb.example.com\\n" > /tmp/c.exp; ' + G + ' show HEAD:allowed_hosts.txt > /tmp/c.out; cmp -s /tmp/c.out /tmp/c.exp; r=$?; rm -f /tmp/c.out /tmp/c.exp; [ $r = 0 ] && [ -z "$(' + G + ' status --porcelain)" ]')])
# 4
b.nt('파일 전체가 충돌한 병합에서 양쪽 수정 살리기',
     '`/tmp/w` 의 main 에서 `servers.conf` 의 몇 줄을 고쳤고, `tidy-conf` 브랜치는 이 파일에 줄 하나를 더하고 정리 작업도 했습니다. 두 브랜치가 고친 줄은 겹치지 않는데도 `tidy-conf` 를 병합하면 파일 **전체**가 충돌로 나옵니다. main 이 고친 줄과 `tidy-conf` 가 더한 줄을 **모두 살려** 병합을 마치세요. 충돌 표시는 남지 않아야 하고, 병합 결과 `servers.conf` 의 줄바꿈은 **모두 LF** 여야 합니다(CR 이 섞이면 안 됩니다).',
     '`git diff tidy-conf` 처럼 줄 끝 글자를 볼 수 있는 방법으로 두 브랜치의 파일이 무엇이 다른지 먼저 확인해 보세요. 충돌만 없애는 것으로는 부족하고 줄바꿈이 섞이지 않아야 합니다. 병합 명령에는 전략에 넘기는 옵션이 있고, 그중에 이런 경우를 위한 것이 있습니다.',
     "cd /tmp/w\ngit merge --no-edit -X renormalize tidy-conf\nfile servers.conf 2>/dev/null; od -c servers.conf | head -3\ngit log --oneline --graph\n\n# tidy-conf 가 CRLF 를 LF 로 바꿔 모든 줄이 달라 보이는 것이 원인. -X renormalize 는 합치기 전에 양쪽 줄바꿈을 같게 맞춰 비교한다. -X ignore-space-at-eol 같은 공백 무시 옵션은 충돌은 없애지만 main 쪽 줄의 CR 이 그대로 남아 CR 줄과 LF 줄이 섞인다. 손으로 풀려면 한쪽 파일을 고른 뒤 다른 쪽의 수정 세 곳을 직접 다시 적고 줄바꿈을 맞춰야 한다",
     INIT + r"""git init -q /tmp/w && cd /tmp/w
i=1; : > servers.conf; while [ $i -le 24 ]; do printf 'server app%02d.example.com port=%d\r\n' $i $((8000+i)) >> servers.conf; i=$((i+1)); done
git add . && git commit -qm 'init: 서버 설정'
git switch -q -c tidy-conf && printf '* text=auto\n' > .gitattributes && perl -i -pe 's/\r$//' servers.conf && printf 'server app25.example.com port=8025\n' >> servers.conf && git add . && git commit -qm 'conf: 줄바꿈 정리와 app25 추가'
git switch -q main && perl -i -pe 's/port=(8005|8012|8020)\r$/"port=".($1+1000)."\r"/e' servers.conf && git commit -qam 'conf: 세 서버 포트 변경'
""",
     [chk('tidy-conf 가 병합 커밋으로 합쳐졌다', G + ' merge-base --is-ancestor tidy-conf HEAD && [ "$(' + G + ' rev-list --parents -n1 HEAD | wc -w)" = 3 ] && [ ! -e /tmp/w/.git/MERGE_HEAD ] && [ "$(' + G + ' branch --show-current)" = main ]'),
      chk('main 의 수정과 추가된 줄이 모두 있고 줄바꿈이 통일됐다', 'i=1; : > /tmp/c.exp; while [ $i -le 25 ]; do p=$((8000+i)); case $i in 5|12|20) p=$((9000+i));; esac; printf "server app%02d.example.com port=%d\\n" $i $p >> /tmp/c.exp; i=$((i+1)); done; cmp -s /tmp/w/servers.conf /tmp/c.exp; r=$?; rm -f /tmp/c.exp; [ $r = 0 ] && [ -z "$(' + G + ' status --porcelain)" ]')])
# 5
b.nt('기본 브랜치 이름이 바뀐 원격을 따라가기',
     '팀이 원격 저장소의 기본 브랜치를 `master` 에서 `main` 으로 바꿨고, 원격의 `master` 는 지워졌습니다. `/tmp/w` 는 아직 옛 `master` 에 있고, 아직 올리지 않은 내 커밋이 하나 있습니다. 로컬 브랜치 이름을 `main` 으로 바꿔 원격 `main` 을 따라가게 하고, 내 커밋과 원격의 새 커밋이 **모두 들어 있게** 합치세요. 옛 이름의 흔적(로컬 `master`, `origin/master`)은 남기지 말고, `origin/HEAD` 도 새 기본 브랜치를 가리키게 하세요. 원격 저장소는 건드리지 않습니다.',
     '브랜치 이름을 바꾸는 명령이 있고, 원격의 새 소식을 받을 때 사라진 브랜치를 정리하는 옵션도 있습니다. 새 브랜치를 어느 원격 브랜치와 짝지을지, 원격의 기본 브랜치 표시(origin/HEAD)를 어떻게 다시 맞출지도 찾아 보세요. 합칠 때 git 의 안내 메시지를 읽어 보세요.',
     "cd /tmp/w\ngit branch -m master main\ngit fetch --prune origin\ngit branch -u origin/main main\ngit remote set-head origin -a\ngit merge --no-edit origin/main\ngit status -sb\ngit branch -a\n\n# set-head -a 는 원격에 물어 origin/HEAD 를 다시 맞춘다. 이름만 바꾸고 fetch 하면 origin/master 가 남아 있고 upstream 이 gone 으로 보인다. 합칠 때 git pull 은 갈라진 이력을 어떻게 합칠지 정하라고 멈출 수 있어 merge 로 합쳐도 된다",
     INIT + r"""git init -q --bare -b master /srv/lab/origin.git
git init -q -b master /tmp/w && cd /tmp/w && git remote add origin /srv/lab/origin.git
printf 'v1\n' > app.txt && git add . && git commit -qm init && git push -q -u origin master 2>/dev/null
git clone -q /srv/lab/origin.git /tmp/o2 2>/dev/null && cd /tmp/o2 && git branch -m master main && printf 'branch main\n' > BRANCH.txt && git add . && git commit -qm 'docs: 기본 브랜치 안내' && git push -q origin main 2>/dev/null
git --git-dir=/srv/lab/origin.git symbolic-ref HEAD refs/heads/main && git push -q origin --delete master 2>/dev/null
cd /tmp/w && rm -rf /tmp/o2
t=$(date +%s%N); printf 'note %s\n' "$t" > note.txt && git add . && git commit -qm "memo: 로컬 메모 $t"
""",
     [chk('로컬 브랜치가 main 이 되고 원격 main 을 따라간다', '[ "$(' + G + ' branch --show-current)" = main ] && ! ' + G + ' rev-parse --verify -q refs/heads/master >/dev/null && [ "$(' + G + ' rev-parse --abbrev-ref main@{upstream} 2>/dev/null)" = origin/main ]'),
      chk('origin/HEAD 가 새 기본 브랜치를 가리키고 옛 이름 흔적이 없다', '[ "$(' + G + ' symbolic-ref refs/remotes/origin/HEAD 2>/dev/null)" = refs/remotes/origin/main ] && ! ' + G + ' rev-parse --verify -q refs/remotes/origin/master >/dev/null'),
      chk('내 커밋과 원격의 새 커밋이 모두 들어 있다', 'cd /tmp/w && tok=$(sed "s/^note //" note.txt) && git log main --format=%s | grep -qx "memo: 로컬 메모 $tok" && git merge-base --is-ancestor origin/main main && [ "$(git show main:BRANCH.txt)" = "branch main" ] && [ -z "$(git status --porcelain)" ]'),
      chk('원격 저장소는 그대로다', '[ "$(git -C /srv/lab/origin.git for-each-ref --format="%(refname)" refs/heads | tr "\\n" " ")" = "refs/heads/main " ] && [ "$(git -C /srv/lab/origin.git log -1 --format=%s main)" = "docs: 기본 브랜치 안내" ]')])
# 6
b.nt('이름이 겹쳐 못 만드는 브랜치 만들기',
     '`/tmp/w` 에 1.4 버전을 유지보수하는 `release` 브랜치(긴급 수정 커밋 포함)가 있고, 지금 그 브랜치에 있습니다. 새 버전 작업용으로 `release/2.0` 브랜치를 만들려는데 git 이 거절합니다. 옛 브랜치의 **커밋은 하나도 잃지 않고** 이름을 `release/1.x` 로 옮긴 뒤, `main` 에서 딴 `release/2.0` 을 만들어 `VERSION` 파일을 `2.0` 으로 고쳐 커밋하세요.',
     '먼저 `git branch release/2.0` 을 직접 실행해 오류 메시지를 읽어 보세요. 브랜치 이름에 들어 있는 `/` 가 저장되는 방식과 관련이 있습니다.',
     "cd /tmp/w\ngit branch release/2.0       # fatal: cannot lock ref ... 'refs/heads/release' exists\ngit branch -m release release/1.x\ngit switch -c release/2.0 main\nprintf '2.0\\n' > VERSION\ngit commit -qam 'release/2.0: 버전 2.0'\ngit branch\n\n# 브랜치는 .git/refs/heads 아래 파일로 저장돼서 release 가 파일이면 release/2.0 을 담을 폴더 release/ 를 만들 수 없다(반대로 release/1.x 가 있으면 release 라는 브랜치를 못 만든다). 지금 있는 브랜치의 이름도 branch -m 으로 바꿀 수 있다",
     INIT + r"""git init -q /tmp/w && cd /tmp/w
printf '1.4\n' > VERSION && git add . && git commit -qm init
git switch -q -c release && t=$(date +%s%N) && printf 'hotfix %s\n' "$t" > HOTFIX.txt && git add . && git commit -qm "release: 1.4 긴급 수정 $t"
git switch -q main && printf 'next\n' > NEXT.txt && git add . && git commit -qm 'main: 다음 버전 준비'
git switch -q release
""",
     [chk('옛 release 의 커밋이 release/1.x 로 그대로 남았다', 'cd /tmp/w && ! git rev-parse --verify -q refs/heads/release >/dev/null && tok=$(git show release/1.x:HOTFIX.txt | sed "s/^hotfix //") && git log -1 --format=%s release/1.x | grep -qF "$tok" && [ "$(git show release/1.x:VERSION)" = 1.4 ]'),
      chk('release/2.0 이 main 에서 따졌고 버전 하나만 고쳤다', 'cd /tmp/w && [ "$(git show release/2.0:VERSION)" = 2.0 ] && [ "$(git merge-base main release/2.0)" = "$(git rev-parse main)" ] && [ "$(git rev-list --count main..release/2.0)" = 1 ] && ! git cat-file -e release/2.0:HOTFIX.txt 2>/dev/null && [ "$(git log -1 --format=%s main)" = "main: 다음 버전 준비" ]')])
# 8
b.choice('원격이 지운 브랜치를 -d 로 지우려는데 거절될 때', '`git branch -vv` 에 `dev/spike  1a2b3c4 [origin/dev/spike: gone] 실험` 으로 나오는 브랜치를 `git branch -d dev/spike` 로 지우려 했더니 `The branch is not fully merged` 라며 거절됩니다. 현재 브랜치는 main 입니다. 이유로 알맞은 것은?', '1번 실습에서 지우지 않고 남겨 둔 브랜치를 떠올려 보세요. "합쳐졌는지"를 무엇과 견주는지가 핵심입니다.',
         ['원격 브랜치가 없어져 현재 브랜치와 견주는데, 그 커밋이 main 이력에 없기 때문이다', 'gone 표시 브랜치는 upstream 설정이 남아 있어 -D 로만 지울 수 있기 때문이다', '원격 추적 정보를 아직 정리하지 않아 합쳐졌는지 알아낼 수 없기 때문이다', '원격에서 지워진 브랜치는 git 이 보호 상태로 바꿔 두기 때문이다'], 0,
         '`git branch -d` 는 브랜치가 upstream 에 합쳐졌는지 보고, upstream 이 없거나 `gone` 이면 현재 브랜치(HEAD)에 합쳐졌는지로 판단합니다. 원격이 지워졌다고 안전해지는 것이 아니라, 그 브랜치의 커밋이 main 에 없으면 지우는 순간 그 커밋을 잃을 수 있어 거절하는 것입니다. 정말 버려도 되는 것을 확인한 뒤에만 `-D` 를 씁니다. 반대로 main 에 이미 합쳐진 gone 브랜치는 `-d` 로 그냥 지워집니다.')
# 7
b.order('이름이 겹친 브랜치를 옮기고 새 버전 브랜치에서 커밋하는 순서', '`release` 브랜치가 있어 `release/2.0` 을 만들 수 없는 저장소입니다. 옛 브랜치의 커밋은 `release/1.x` 로 옮겨 지키고, 새 버전의 `VERSION` 은 **새 브랜치 위에서** 고쳐 커밋합니다. 새 브랜치는 `main` 에서 땁니다. 올바른 순서로 놓으세요.', '각 명령이 무엇이 갖춰져 있어야 성공하는지 생각해 보세요.',
        ['git switch -c release/2.0 main 으로 새 브랜치를 만들어 옮겨 간다', 'git commit -am "VERSION 2.0" 으로 커밋한다', 'git branch -m release release/1.x 로 옛 브랜치 이름을 옮긴다', "printf '2.0\\n' > VERSION 으로 버전을 고친다"], [2, 0, 3, 1],
        '`release` 가 있는 동안에는 `release/2.0` 을 담을 폴더가 만들어지지 않아 이름 옮기기가 맨 앞입니다. 새 브랜치를 만들어 옮겨 간 뒤에 파일을 고쳐야 그 브랜치에 담기고, 고친 파일은 커밋해야 기록됩니다.')

if __name__ == '__main__':
    preview(b)
