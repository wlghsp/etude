import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 696: Git 기초 손연습 3 — 폴더째 지우고 기록하기, 아직 추적 안 한 새 파일 점검, main..feature 의 내 커밋만 뽑기,
# 병합/일반 커밋 세기, 옛 태그 시점에서 빌드해 보고 돌아오기, 직전 브랜치로 돌아가기, 병합 커밋의 두 번째 부모, 이 저장소에서만 다른 작성자.
# 비교한 기존 터미널 세트(Git): 52(config·init·add/commit·diff·부분 커밋·log·.gitignore), 53(브랜치·병합·충돌), 54(clone·push·pull·fetch),
#  56(restore·amend·reset --soft·revert·stash·reflog·cherry-pick), 94·95·96, 365(log 필터·blame), 368(stash·tag), 373, 476·477, 486, 491, 495, 504,
#  625~628, 635, 640, 655, 656, 663, 664, 673, 674, 684, 685, 686.
# 새로운 점(터미널 기준):
#  1) git rm -r 로 폴더째 지우되 고치던 다른 파일은 커밋에서 빼기(95·96 은 rm --cached 추적 끊기만, 673 은 add -u)
#  2) 아직 추적 안 하는 새 파일을 ignore 규칙을 뺀 채 안쪽 폴더 파일까지 뽑기(96 은 무시 규칙 찾기, 373 은 clean)
#  3) main..feature 로 "내 브랜치에만 있는 커밋 제목" 뽑기(149 퀴즈뿐, 686 은 세 점 파일 목록)
#  4) 병합 커밋과 일반 커밋 개수를 따로 세기(685 는 --first-parent 요약)
#  5) 옛 태그 시점으로 가서 그 시점 코드를 실행해 보고 main 으로 돌아와 깨끗이 두기(95 는 detached 에서 만든 커밋 살리기, 655 는 태그 시점 파일 해시)
#  6) 직전 브랜치를 이름 없이 되짚어 돌아가기(switch -)(53 은 이름을 아는 이동)
#  7) 병합 커밋의 두 번째 부모(HEAD^2)가 가리키는 커밋 읽기(486 rev-parse 는 트리, 685 는 줄 단위)
#  8) 이 저장소에서만 다른 이름·이메일로 기록하기(52 는 전역 설정, 486 includeIf, 626 은 이미 남긴 커밋 고치기)
# 샌드박스 linux. 작업 저장소는 /tmp/w.

G = 'git -C /tmp/w'
INIT = """git config --global user.name tester && git config --global user.email tester@example.com && git config --global init.defaultBranch main
rm -rf /tmp/w /srv/lab /tmp/*.txt /tmp/*.out && mkdir -p /srv/lab
git init -q /tmp/w && cd /tmp/w
"""

b = SetBuilder(696, 'Git 기초 손연습 3: 폴더째 지우기, 새 파일 점검, 내 브랜치만의 커밋, 병합 커밋 세기, 옛 태그 시점 돌아보기, 직전 브랜치로 돌아가기, 병합의 두 번째 부모, 저장소별 작성자',
               '기초 명령을 익힌 뒤 일하다 보면 바로 마주치는 작은 상황들을 직접 해 봅니다. 폴더째 지우고 기록하기, 아직 추적하지 않는 새 파일 점검하기, 내 브랜치에만 있는 커밋 뽑기, 병합 커밋과 일반 커밋 따로 세기, 옛 릴리스 시점의 코드를 실행해 보고 돌아오기, 이름이 기억나지 않는 직전 브랜치로 돌아가기, 병합 커밋이 합쳐 들어온 쪽 읽기, 이 저장소에서만 다른 이름과 이메일로 기록하기까지 천천히 하나씩 따라 해 봅니다.',
               'linux', 'Git', 12, 40, '🧭',
               [{"title": "git rm 문서", "url": "https://git-scm.com/docs/git-rm"}, {"title": "git ls-files 문서", "url": "https://git-scm.com/docs/git-ls-files"}, {"title": "리비전 지정 방법(gitrevisions)", "url": "https://git-scm.com/docs/gitrevisions"}, {"title": "git config 문서", "url": "https://git-scm.com/docs/git-config"}], 696)

# 1
b.nt('폴더째 지우고 기록하기',
     '`/tmp/w` 의 `legacy` 폴더는 더 이상 쓰지 않습니다. 폴더와 안의 파일을 **작업 폴더와 Git 양쪽에서 지우고**, 그 삭제만 담은 커밋을 하나 남기세요. 단, `src/main.txt` 는 지금 고치던 중이라 **이 커밋에 들어가면 안 되고**, 고친 내용도 그대로 남아 있어야 합니다.',
     'Git 에는 지우는 일과 그 기록 준비를 함께 해 주는 전용 명령이 있습니다. 커밋할 때 어떤 파일이 담기는지도 꼭 확인하세요.',
     "cd /tmp/w\ngit status --short\ngit rm -r legacy\ngit commit -m 'chore: remove legacy folder'\ngit status --short     # M src/main.txt 만 남는다\n\n# git rm -r 는 rm -r + 삭제 스테이징. commit -a 를 쓰면 고치던 src/main.txt 까지 따라 들어간다",
     INIT + r"""printf 'readme\n' > README.md && mkdir legacy src
printf 'old a\n' > legacy/a.txt && printf 'old b\n' > legacy/b.txt && printf 'main1\n' > src/main.txt
git add . && git commit -qm init
printf 'main1\nmain2\n' > src/main.txt
""",
     [chk('legacy 폴더가 저장소와 작업 폴더에서 모두 사라졌다', '[ "$(' + G + ' ls-tree -r --name-only HEAD | LC_ALL=C sort | tr "\\n" " ")" = "README.md src/main.txt " ] && [ ! -e /tmp/w/legacy ] && [ "$(' + G + ' rev-list --count HEAD)" = 2 ]'),
      chk('고치던 src/main.txt 는 커밋에 들어가지 않았다', '[ "$(' + G + ' show HEAD:src/main.txt)" = main1 ] && [ "$(' + G + ' show HEAD:README.md)" = readme ]'),
      chk('고친 내용은 작업 폴더에 남아 있다', 'grep -qx main2 /tmp/w/src/main.txt && [ "$(' + G + ' status --porcelain)" = " M src/main.txt" ]')])
# 2
b.nt('아직 추적하지 않는 새 파일 점검하기',
     '커밋하기 전에 빠뜨린 새 파일이 없는지 점검하려 합니다. `/tmp/w` 에서 **Git 이 아직 추적하지 않는 새 파일**(`.gitignore` 로 무시되는 파일은 제외)의 경로를 한 줄에 하나씩 `/tmp/new.txt` 에 적으세요. **안쪽 폴더에 있는 파일도 하나하나** 나와야 합니다. 저장소 상태는 바꾸지 마세요(add·commit 금지).',
     '`git status --short` 에서 `??` 로 시작하는 줄이 새 파일입니다. 그런데 폴더 하나가 통째로 새로 생기면 폴더 이름 하나로 뭉쳐 보일 수 있습니다. 그렇지 않게 펼쳐 보는 옵션이나, 파일 목록 전용 명령을 찾아보세요.',
     "cd /tmp/w\ngit status --short     # docs/ 가 폴더로 뭉쳐 보인다\ngit ls-files --others --exclude-standard > /tmp/new.txt\ncat /tmp/new.txt\n\n# 같은 일: git status -s -uall | grep '^??' | cut -c4-\n# --exclude-standard 가 없으면 .gitignore 로 무시되는 debug.log 같은 파일도 섞인다",
     INIT + r"""printf '*.log\nbuild/\n' > .gitignore && printf 'a\n' > app.txt && mkdir src && printf 'x\n' > src/app.js
git add . && git commit -qm init
printf 'a2\n' >> app.txt
mkdir docs build && printf 'n\n' > notes.md && printf 'n\n' > src/new.js && printf 'd\n' > docs/draft.md
printf 'l\n' > debug.log && printf 'b\n' > build/out.bin
git status --porcelain -uall > /srv/lab/st
""",
     [chk('새 파일 경로만 정확히 적었다', '[ "$(LC_ALL=C sort /tmp/new.txt | tr "\\n" " ")" = "docs/draft.md notes.md src/new.js " ]'),
      chk('저장소 상태를 바꾸지 않았다', G + ' status --porcelain -uall > /tmp/st.now; cmp -s /tmp/st.now /srv/lab/st && [ "$(' + G + ' rev-list --count HEAD)" = 1 ]')])
# 3
b.nt('내 브랜치에만 있는 커밋 제목 뽑기',
     '`/tmp/w` 에서 `feature/search` 브랜치를 따서 작업하다가 main 으로 나왔는데, main 에도 그 사이 새 커밋이 생겼습니다. PR 설명에 쓰려고 **`feature/search` 에만 있는 커밋들의 제목**(해시 없이 제목만)을 한 줄에 하나씩 `/tmp/mine.txt` 에 적으세요. 두 브랜치가 원래부터 함께 가진 커밋과 main 에만 있는 커밋은 들어가면 안 됩니다. 저장소 상태는 바꾸지 마세요.',
     '`git log` 에는 범위를 쓸 수 있습니다. "A 에는 없고 B 에는 있는" 커밋만 고르는 표기를 찾아보세요. 제목만 뽑는 출력 형식 옵션도 있습니다.',
     "cd /tmp/w\ngit log main..feature/search --format=%s > /tmp/mine.txt\ncat /tmp/mine.txt\n\n# main..feature/search = main 에는 없고 feature/search 에는 있는 커밋. 순서를 뒤집은 feature/search..main 은 반대쪽을 보여 준다\n# --reverse 를 붙이면 오래된 것부터 나온다(순서는 상관없다)",
     INIT + r"""printf 'base\n' > app.txt && git add . && git commit -qm 'init: first commit'
git switch -qc feature/search
printf '1\n' > s1.txt && git add . && git commit -qm 'search: add query box'
printf '2\n' > s2.txt && git add . && git commit -qm 'search: highlight matches'
printf '3\n' > s3.txt && git add . && git commit -qm 'search: add empty state'
git switch -q main
printf 'm\n' > m.txt && git add . && git commit -qm 'docs: update changelog'
git rev-parse HEAD > /srv/lab/head
""",
     [chk('제목 세 개를 정확히 적었다', '[ "$(LC_ALL=C sort /tmp/mine.txt | tr "\\n" "|")" = "search: add empty state|search: add query box|search: highlight matches|" ]'),
      chk('저장소는 그대로다', '[ "$(' + G + ' rev-parse HEAD)" = "$(cat /srv/lab/head)" ] && [ "$(' + G + ' branch --show-current)" = main ] && [ -z "$(' + G + ' status --porcelain)" ]')])
# 4
b.nt('병합 커밋과 일반 커밋 따로 세기',
     '`/tmp/w` 의 main 이력에는 병합 커밋과 일반 커밋이 섞여 있습니다. 월간 보고용으로 **병합 커밋의 수와 일반 커밋의 수**를 `/tmp/count.txt` 에 **"병합수 일반수"**(숫자 둘, 공백으로 구분) 형태로 적으세요. 이력 전체(main 에서 닿는 모든 커밋)를 기준으로 합니다.',
     '`git log` 나 `git rev-list` 에는 병합 커밋만 고르거나 빼는 옵션이 있고, 개수만 세는 옵션도 있습니다.',
     "cd /tmp/w\ngit log --oneline --graph\ngit rev-list --count --merges HEAD > /tmp/m\ngit rev-list --count --no-merges HEAD > /tmp/n\necho \"$(cat /tmp/m) $(cat /tmp/n)\" > /tmp/count.txt\ncat /tmp/count.txt\n\n# --merges 는 부모가 둘 이상인 커밋만, --no-merges 는 그것을 뺀다. 둘을 더하면 전체 커밋 수",
     INIT + r"""printf 'base\n' > app.txt && git add . && git commit -qm base
git switch -qc f1
printf '1\n' > a1.txt && git add . && git commit -qm a1
printf '2\n' > a2.txt && git add . && git commit -qm a2
git switch -q main
printf 'm\n' > m1.txt && git add . && git commit -qm m1
git merge -q --no-ff -m 'merge f1' f1
git switch -qc f2
printf 'b\n' > b1.txt && git add . && git commit -qm b1
git switch -q main
printf 'm\n' > m2.txt && git add . && git commit -qm m2
git merge -q --no-ff -m 'merge f2' f2
printf 'm\n' > m3.txt && git add . && git commit -qm m3
git rev-parse HEAD > /srv/lab/head
""",
     [chk('두 수가 맞다', '[ "$(tr -s "[:space:]" " " < /tmp/count.txt | sed "s/^ //; s/ *$//")" = "2 7" ]'),
      chk('저장소는 그대로다', '[ "$(' + G + ' rev-parse HEAD)" = "$(cat /srv/lab/head)" ] && [ -z "$(' + G + ' status --porcelain)" ]')])
# 5
b.nt('옛 릴리스 시점의 코드로 빌드해 보고 돌아오기',
     '고객이 "v1.0 에서는 됐는데요" 라고 합니다. `/tmp/w` 에서 **`v1.0` 태그 시점의 코드**로 `sh /tmp/w/build.sh` 를 실행하고, 그 **출력을 `/tmp/v1.out` 에 저장**하세요. 확인이 끝나면 **다시 main 브랜치로 돌아와** 작업 폴더를 깨끗한 상태로 두세요. 새 커밋은 만들지 않습니다.',
     '태그를 가리켜 이동하면 브랜치 위가 아닌 "분리된 HEAD" 상태가 됩니다. 이동하는 명령에 그 의도를 알리는 옵션이 있을 수 있습니다. 스크립트를 돌리는 시점에 어느 커밋에 있었는지가 출력에 담겨 있습니다.',
     "cd /tmp/w\ngit switch --detach v1.0\nsh /tmp/w/build.sh > /tmp/v1.out\ncat /tmp/v1.out\ngit switch main\ngit status\n\n# 태그로 가면 브랜치가 아니라 그 커밋에 직접 서게 된다(detached HEAD). 둘러보기만 할 때는 괜찮고, 끝나면 브랜치로 돌아온다",
     INIT + r"""printf 'echo "build v1.0 at $(git -C /tmp/w rev-parse --short HEAD)"\n' > build.sh
git add . && git commit -qm 'release 1.0' && git tag v1.0
printf 'echo "build 2.0-dev at $(git -C /tmp/w rev-parse --short HEAD)"\n' > build.sh
git commit -qam 'feat: start 2.0 work'
printf 'x\n' > extra.txt && git add . && git commit -qm 'feat: add extra'
git rev-parse HEAD > /srv/lab/head
""",
     [chk('v1.0 시점에서 실행한 출력이 저장되어 있다', '[ "$(cat /tmp/v1.out)" = "build v1.0 at $(' + G + ' rev-parse --short v1.0^{commit})" ]'),
      chk('main 브랜치로 돌아와 있고 작업 폴더가 깨끗하다', '[ "$(' + G + ' branch --show-current)" = main ] && [ -z "$(' + G + ' status --porcelain)" ]'),
      chk('커밋과 태그는 그대로다', '[ "$(' + G + ' rev-parse HEAD)" = "$(cat /srv/lab/head)" ] && [ "$(' + G + ' rev-list --count HEAD)" = 3 ] && [ "$(' + G + ' tag | tr "\\n" " ")" = "v1.0 " ]')])
# 6
b.nt('직전에 있던 브랜치로 이름 없이 돌아가기',
     '`/tmp/w` 에서 `wip/` 로 시작하는 브랜치 두 개를 오가며 일하다가 지금은 main 에 나와 있습니다. 급한 일을 마쳤으니 **main 으로 나오기 직전에 있던 브랜치**로 돌아가, 그 브랜치의 **마지막 커밋 제목**을 `/tmp/last.txt` 에 적으세요. 브랜치 이름은 기억나지 않습니다. 커밋은 만들지 마세요.',
     '이동 기록(reflog)에는 "어디서 어디로 옮겼는지"가 남습니다. 직전 위치로 한 번에 돌아가는 짧은 표기도 있습니다.',
     "cd /tmp/w\ngit branch -v          # 후보가 둘이다\ngit switch -\ngit log -1 --format=%s > /tmp/last.txt\ncat /tmp/last.txt\n\n# git switch - 는 직전 브랜치로 돌아간다(cd - 와 같은 느낌). git reflog 에서 'moving from wip/... to main' 을 읽어도 알 수 있다",
     INIT + r"""printf 'base\n' > app.txt && git add . && git commit -qm base
git switch -qc wip/zk-4821
printf '2\n' > c.txt && git add . && GIT_COMMITTER_DATE='2021-01-01T10:00:00' git commit -qm 'wip: cache invalidation half-done' --date='2021-01-01T10:00:00'
git switch -q main
git switch -qc wip/zk-1177
printf '1\n' > r.txt && git add . && GIT_COMMITTER_DATE='2020-01-01T10:00:00' git commit -qm 'wip: retry logic draft' --date='2020-01-01T10:00:00'
git switch -q main
""",
     [chk('직전 브랜치로 돌아와 있다', '[ "$(' + G + ' branch --show-current)" = wip/zk-1177 ] && [ -z "$(' + G + ' status --porcelain)" ]'),
      chk('마지막 커밋 제목을 적었다', '[ "$(cat /tmp/last.txt)" = "wip: retry logic draft" ]'),
      chk('커밋은 늘지 않았다', '[ "$(' + G + ' rev-list --count --all)" = 3 ]')])
# 7
b.nt('병합 커밋이 합쳐 들어온 쪽 읽기',
     '`/tmp/w` 의 HEAD 는 `feature/export` 를 main 에 합친 **병합 커밋**입니다. 병합 커밋의 부모는 둘인데, 이 중 **main 이 아닌 쪽(합쳐 들어온 쪽, 두 번째 부모)이 가리키는 커밋의 제목**을 `/tmp/p2.txt` 에 적으세요. 저장소 상태는 바꾸지 마세요.',
     '`HEAD~1` 은 첫 번째 부모를 따라가는 표기입니다. 병합 커밋의 "몇 번째 부모"를 고르는 다른 기호가 있습니다. `git log --graph` 로 모양을 먼저 봐도 좋습니다.',
     "cd /tmp/w\ngit log --oneline --graph\ngit log -1 --format=%s HEAD^2 > /tmp/p2.txt\ncat /tmp/p2.txt\n\n# HEAD^1 은 병합하던 때 서 있던 쪽(main), HEAD^2 는 합쳐 들어온 쪽. git show HEAD^2 처럼 쓴다",
     INIT + r"""printf 'base\n' > app.txt && git add . && git commit -qm base
git switch -qc feature/export
printf '1\n' > csv.txt && git add . && git commit -qm 'export: add csv writer'
printf '2\n' > hdr.txt && git add . && git commit -qm 'export: add header row'
git switch -q main
printf 'd\n' > deps.txt && git add . && git commit -qm 'chore: bump deps'
git merge -q --no-ff -m "Merge branch 'feature/export'" feature/export
git branch -q -d feature/export
git rev-parse HEAD > /srv/lab/head
""",
     [chk('두 번째 부모의 커밋 제목을 적었다', '[ "$(cat /tmp/p2.txt)" = "export: add header row" ]'),
      chk('저장소는 그대로다', '[ "$(' + G + ' rev-parse HEAD)" = "$(cat /srv/lab/head)" ] && [ "$(' + G + ' branch --show-current)" = main ] && [ -z "$(' + G + ' status --porcelain)" ]')])
# 8
b.nt('이 저장소에서만 다른 이름과 이메일로 기록하기',
     '지금 이 컴퓨터의 전역 Git 설정은 사내 계정(`tester`)입니다. 그런데 `/tmp/w` 는 외부 협력사와 쓰는 저장소라, **이 저장소에서만** 작성자를 이름 **Partner Kim**, 이메일 **kim@partner.example.com** 으로 남겨야 합니다. 전역 설정은 건드리지 말고, `README.md` 맨 끝에 `hello` 한 줄을 더해 **커밋 하나**를 남기세요.',
     '`git config` 는 적용 범위가 여러 가지입니다. 전역(`--global`)이 아니라 이 저장소에만 적용되는 범위를 고르면 됩니다. 커밋하기 전에 설정해 두어야 합니다.',
     "cd /tmp/w\ngit config --local user.name 'Partner Kim'\ngit config --local user.email kim@partner.example.com\nprintf 'hello\\n' >> README.md\ngit commit -am 'docs: add greeting'\ngit log -1 --format='%an <%ae>'\ngit config --global user.email     # 여전히 tester@example.com\n\n# --local 은 이 저장소의 .git/config 에 저장된다. --global 을 쓰면 모든 저장소에 적용되어 다른 곳에도 영향을 준다",
     INIT + r"""printf '# Partner project\n' > README.md && git add . && git commit -qm init
""",
     [chk('새 커밋의 작성자가 지정한 이름과 이메일이다', '[ "$(' + G + ' rev-list --count HEAD)" = 2 ] && [ "$(' + G + ' log -1 --format="%an|%ae|%cn|%ce")" = "Partner Kim|kim@partner.example.com|Partner Kim|kim@partner.example.com" ]'),
      chk('이 저장소의 설정으로 저장되어 있다', '[ "$(' + G + ' config --local user.name)" = "Partner Kim" ] && [ "$(' + G + ' config --local user.email)" = kim@partner.example.com ]'),
      chk('전역 설정은 그대로다', '[ "$(git config --global user.name)" = tester ] && [ "$(git config --global user.email)" = tester@example.com ]'),
      chk('README.md 끝에 hello 한 줄이 더해졌다', '[ "$(' + G + ' show HEAD:README.md | tail -n 1)" = hello ] && [ "$(' + G + ' diff --name-only HEAD~1 HEAD)" = README.md ] && [ -z "$(' + G + ' status --porcelain)" ]')])

# 9
b.choice('HEAD~2 와 HEAD^2', '병합 커밋 위에서 `HEAD~2` 와 `HEAD^2` 는 비슷해 보이지만 가리키는 곳이 다릅니다. 올바르게 설명한 것은?', '물결(~)은 "몇 칸 거슬러 올라가나", 모자(^)는 "몇 번째 부모인가" 입니다.',
         ['HEAD~2 는 첫 부모를 따라 두 칸 위로, HEAD^2 는 병합의 두 번째 부모', 'HEAD~2 는 병합의 두 번째 부모, HEAD^2 는 첫 부모를 따라 두 칸 위', 'HEAD~2 와 HEAD^2 는 어떤 경우에도 같은 커밋을 가리킨다', 'HEAD~2 는 지금 브랜치, HEAD^2 는 다른 브랜치의 맨 위 커밋'], 0,
         '`~N` 은 첫 번째 부모를 따라 N 칸 거슬러 올라가고, `^N` 은 병합 커밋의 N 번째 부모를 고릅니다. 일반 커밋은 부모가 하나라 `HEAD^1` 과 `HEAD~1` 이 같지만, 병합 커밋에서는 `HEAD^2` 가 합쳐 들어온 쪽을 가리킵니다.')
# 10
b.fill('새 파일 목록 뽑기', '아직 추적하지 않는 파일 중 **`.gitignore` 로 무시되는 것은 빼고** 경로만 나열하는 명령을 완성하세요.', '2번 실습에서 쓴 옵션입니다.',
       'git ls-files --others {0}', ['--exclude-standard', '--ignored', '--cached', '--deleted', '--modified'], [0],
       '`--others` 는 추적하지 않는 파일을 나열하고, `--exclude-standard` 는 `.gitignore` 같은 표준 무시 규칙에 걸린 파일을 뺍니다. `--cached` 는 추적 중인 파일, `--deleted` 는 지워진 파일, `--modified` 는 고친 파일을 보여 주고, `--ignored` 는 `--exclude-standard` 와 함께 써야 하고, 그러면 오히려 무시되는 파일만 나열합니다.')
# 11
b.order('폴더를 Git 에서 지우고 기록하는 순서', '더 이상 쓰지 않는 폴더 `legacy` 를 저장소에서 없애려 합니다. 추적 중인 폴더인지부터 확인하고 시작합니다. 삭제 상태 확인은 커밋하기 전에 한 번만 합니다. 올바른 순서로 놓으세요.', '확인하고, 지우고, 상태를 보고, 기록하는 흐름입니다.',
        ['git commit -m 으로 삭제를 기록한다', 'git ls-files legacy 로 추적 중인 폴더인지 확인한다', 'git status 로 삭제가 스테이징되었는지 확인한다', 'git rm -r legacy 로 폴더를 지운다', 'git log --stat -1 로 기록된 내용을 확인한다'], [1, 3, 2, 0, 4],
        '추적 중인지 확인하고(`ls-files`) 폴더를 지운 뒤(`rm -r`), 삭제가 스테이징되었는지 보고(`status`) 커밋하고(`commit`) 마지막으로 기록된 내용을 확인합니다(`log --stat -1`). `git rm` 은 삭제를 스테이징까지 해 주므로 따로 add 할 필요가 없습니다.')

if __name__ == '__main__':
    preview(b)
