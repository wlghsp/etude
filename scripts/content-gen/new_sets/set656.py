import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 656: Git 기초 손연습 — "입사 첫 주" 상황으로 status 짧게 읽기, 제목+본문 커밋 메시지, 빠뜨린 파일 amend --no-edit,
# 지운 파일만 골라 복구, git mv, git show 로 옛 값 읽기, 태그에서 브랜치 따기, 앞섬/뒤처짐 읽기.
# 비교한 기존 터미널 세트(Git): 52(config·init·add/commit·diff·부분 커밋·log·.gitignore), 53(브랜치·병합·충돌), 54(clone·remote·push·pull·fetch),
#  56(restore·restore --staged·amend 메시지 고치기·reset --soft·revert·stash·reflog·cherry-pick), 94(첫 push 흐름), 95(.gitignore 추적 끊기·-S), 96, 365(log 필터·blame),
#  368(stash·tag), 373(bisect·rebase·clean·alias), 476·477(rebase·병합), 486·491·495·504·625~628·635·640.
# 새로운 점: 1) status -s 두 글자 코드(MM/AM)를 읽어 "스테이징 뒤 또 고친 파일" 가려내기(52·365 는 diff 로 보기만 함)
#  2) 한 줄 제목 + 빈 줄 + 본문 형식의 메시지를 새 브랜치에서 남기기(52 는 -m 한 줄)  3) 빠뜨린 파일을 amend --no-edit 로 같은 커밋에 넣기(56 은 메시지 고치기만)
#  4) 지운 파일 하나만 복구하되 다른 파일의 고친 내용은 지키기(56 은 고친 내용 버리기)  5) git mv 로 이름 바꾸기(터미널 세트 없음, 149 에 퀴즈만)
#  6) 커밋을 열어 "바꾸기 전 값" 읽기(95·373 은 커밋을 찾기만)  7) 태그를 출발점으로 브랜치 따기(53 은 항상 HEAD 에서)
#  8) 앞섬/뒤처짐 개수 읽기(54 는 push·pull 하는 쪽).
# 샌드박스 linux. 작업 저장소는 /tmp/w.

G = 'git -C /tmp/w'
INIT = """git config --global user.name tester && git config --global user.email tester@example.com && git config --global init.defaultBranch main
rm -rf /tmp/w /tmp/mate /srv/remote.git /srv/lab /tmp/*.txt && mkdir -p /srv/lab
git init -q /tmp/w && cd /tmp/w
"""

b = SetBuilder(656, 'Git 첫 주 손연습: 짧은 status 읽기, 제목과 본문이 있는 커밋, 빠뜨린 파일 합치기, 지운 파일 복구, 이름 바꾸기, 옛 값 읽기, 태그에서 브랜치 따기',
               '처음 Git 을 쓰는 첫 주에 자주 만나는 상황을 직접 해 봅니다. 한 줄 status 의 글자 코드 읽기, 제목과 본문이 있는 커밋 메시지 남기기, 파일 하나를 빠뜨린 커밋에 합치기, 실수로 지운 파일만 되살리기, git mv 로 이름 바꾸기, 커밋을 열어 바꾸기 전 값 읽기, 릴리스 태그에서 긴급 수정 브랜치 따기, 내 브랜치가 원격보다 몇 개 앞서고 뒤처지는지 읽기까지, 천천히 하나씩 따라 해 봅니다.',
               'linux', 'Git', 12, 414, '🌱',
               [{"title": "git status 문서", "url": "https://git-scm.com/docs/git-status"}, {"title": "git commit 문서", "url": "https://git-scm.com/docs/git-commit"}, {"title": "git mv 문서", "url": "https://git-scm.com/docs/git-mv"}, {"title": "git show 문서", "url": "https://git-scm.com/docs/git-show"}], 3)

# 1
b.nt('스테이징한 뒤 또 고친 파일 찾기',
     '`/tmp/w` 에서 여러 파일을 만지다 보니 헷갈립니다. 어떤 파일은 `git add` 한 뒤에 **또 고쳐서**, 스테이징된 내용과 작업 폴더 내용이 서로 다릅니다. 이렇게 **스테이징된 변경과 스테이징 안 된 변경이 둘 다 있는 파일**의 이름만 한 줄에 하나씩 `/tmp/both.txt` 에 적으세요. 저장소 상태는 바꾸지 마세요(add·commit 금지).',
     '`git status --short` 는 파일마다 두 글자 코드를 보여 줍니다. 왼쪽은 스테이징 쪽, 오른쪽은 작업 폴더 쪽 상태입니다.',
     "cd /tmp/w\ngit status --short\n# 두 글자가 모두 공백이 아닌 파일 (MM, AM 같은 것)만 고른다\ngit status --short | grep '^[MA][MD]' | cut -c4- > /tmp/both.txt\ncat /tmp/both.txt\n\n# 왼쪽 글자 = 스테이징(다음 커밋에 들어갈 것), 오른쪽 글자 = 아직 add 안 한 변경",
     INIT + r"""for f in a b c d e; do printf '%s1\n' $f > $f.txt; done
git add . && git commit -qm init
printf 'a2\n' > a.txt && git add a.txt
printf 'b2\n' > b.txt && git add b.txt && printf 'b3\n' >> b.txt
printf 'c2\n' > c.txt
printf 'd2\n' > d.txt && git add d.txt && printf 'd3\n' >> d.txt
printf 'new\n' > new.txt && git add new.txt && printf 'new2\n' >> new.txt
git status --porcelain > /srv/lab/st
""",
     [chk('적은 파일 이름이 정확하다', '[ "$(sort /tmp/both.txt | tr "\\n" " ")" = "b.txt d.txt new.txt " ]'),
      chk('저장소 상태를 바꾸지 않았다', G + ' status --porcelain > /tmp/st.now; cmp -s /tmp/st.now /srv/lab/st')])
# 2
b.nt('제목과 본문이 있는 커밋을 새 브랜치에',
     '`/tmp/w` 의 README.md 에 `dont` 라는 오타가 있습니다. main 을 건드리지 말고 **새 브랜치 `fix/readme-typo`** 에서 오타를 고쳐 커밋하세요. 커밋 메시지는 **짧은 제목 한 줄(50자 이내) + 빈 줄 + 본문**(왜 고쳤는지 한두 문장) 형식으로 남깁니다.',
     '메시지는 제목, 빈 줄, 본문 순서입니다. `git commit -h` 로 메시지를 여러 문단으로 주는 방법을 찾아보세요.',
     "cd /tmp/w\ngit switch -c fix/readme-typo\nsed -i 's/dont/does not/' README.md\ngit commit -qam 'docs: README 문법 오타 수정' -m '설치 안내 문장에서 dont 를 does not 으로 고쳤습니다. 내용은 바뀌지 않습니다.'\ngit log -1 --format=%B\n\n# 제목은 한 줄로 짧게, 본문에는 무엇을 왜 바꿨는지 적는다. -m 을 한 번만 쓰면 제목만 남는다",
     INIT + r"""printf '# Demo app\n\nThis project dont work yet.\n' > README.md
git add . && git commit -qm init
""",
     [chk('fix/readme-typo 브랜치 위에 있고 main 은 그대로다', '[ "$(' + G + ' branch --show-current)" = fix/readme-typo ] && [ "$(' + G + ' rev-parse HEAD~1)" = "$(' + G + ' rev-parse main)" ] && [ "$(' + G + ' log -1 --format=%s main)" = init ]'),
      chk('README.md 만 고쳐 커밋했다', '[ "$(' + G + ' diff --name-only HEAD~1 HEAD)" = README.md ] && ' + G + ' show HEAD:README.md > /tmp/r.txt; grep -qxE "This project (does not|doesn.t) work yet\\." /tmp/r.txt && grep -qx "# Demo app" /tmp/r.txt && [ "$(wc -l < /tmp/r.txt)" = 3 ] && [ -z "$(' + G + ' status --porcelain)" ]'),
      chk('제목이 한 줄 50자 이내다', G + ' log -1 --format=%s | perl -CS -ne \'chomp; exit(length($_)==0 || length($_)>50)\''),
      chk('제목 다음에 빈 줄이 있고 본문이 있다', G + ' log -1 --format=%B > /tmp/msg.txt; [ -z "$(sed -n 2p /tmp/msg.txt)" ] && [ "$(sed -n 3,\\$p /tmp/msg.txt | tr -d "[:space:]" | perl -CS -ne \'print length\')" -ge 5 ]')])
# 3
b.nt('빠뜨린 파일을 방금 커밋에 합치기',
     '`/tmp/w` 에서 "feat: add login script" 를 커밋했는데, 같이 넣어야 할 설정 파일 `login.conf` 를 빠뜨렸습니다. 아직 push 전입니다. **새 커밋을 늘리지 말고** 메시지도 그대로 둔 채, 그 커밋에 `login.conf` 를 **합쳐 넣으세요.**',
     '`git commit --amend` 는 직전 커밋을 다시 만듭니다. 메시지를 바꾸지 않고 편집기도 열지 않게 하는 옵션이 있습니다(`git commit -h` 로 찾아보세요).',
     "cd /tmp/w\ngit status --short\ngit add login.conf\ngit commit --amend --no-edit\ngit show --stat HEAD\n\n# amend 는 커밋을 새로 만들어 바꿔치기한다(해시가 달라진다). push 하기 전 내 커밋에만 쓴다",
     INIT + r"""printf 'init\n' > README.md && git add . && git commit -qm init
printf 'echo login\n' > login.sh && git add login.sh && git commit -qm 'feat: add login script'
printf 'user=admin\n' > login.conf
git rev-parse HEAD > /srv/lab/orig && git rev-parse HEAD~1 > /srv/lab/parent
""",
     [chk('커밋 수와 메시지는 그대로다', '[ "$(' + G + ' rev-list --count HEAD)" = 2 ] && [ "$(' + G + ' log -1 --format=%s)" = "feat: add login script" ] && [ "$(' + G + ' rev-parse HEAD~1)" = "$(cat /srv/lab/parent)" ]'),
      chk('그 커밋 안에 login.conf 가 들어갔다', '[ "$(' + G + ' ls-tree -r --name-only HEAD | LC_ALL=C sort | tr "\\n" " ")" = "README.md login.conf login.sh " ]'),
      chk('커밋이 다시 만들어졌고 작업 폴더는 깨끗하다', '[ "$(' + G + ' rev-parse HEAD)" != "$(cat /srv/lab/orig)" ] && [ -z "$(' + G + ' status --porcelain)" ]')])
# 4
b.nt('지운 파일만 되살리기',
     '`/tmp/w` 에서 정리하다가 `notes.txt` 를 실수로 지웠습니다(아직 커밋 전). 한편 `todo.txt` 는 **고쳐 둔 내용이 있어서 잃으면 안 됩니다.** `notes.txt` 만 마지막 커밋의 내용으로 되살리세요.',
     '모든 변경을 한꺼번에 버리는 방법은 `todo.txt` 의 작업도 날립니다. 되살릴 파일을 이름으로 지정하세요.',
     "cd /tmp/w\ngit status --short     # D notes.txt, M todo.txt\ngit restore notes.txt\ngit status --short     # M todo.txt 만 남는다\n\n# git checkout -- notes.txt 도 같은 일을 한다. git restore . 처럼 점을 쓰면 todo.txt 의 변경도 사라진다",
     INIT + r"""printf 'meeting at 10\n' > notes.txt && printf 'first\n' > todo.txt && printf 'echo hi\n' > deploy.sh
git add . && git commit -qm init
rm notes.txt && printf 'second-edit\n' >> todo.txt
""",
     [chk('notes.txt 가 원래 내용으로 돌아왔다', '[ "$(cat /tmp/w/notes.txt)" = "meeting at 10" ] && [ -z "$(' + G + ' status --porcelain -- notes.txt)" ]'),
      chk('todo.txt 에 고쳐 둔 내용이 남아 있다', 'grep -qx second-edit /tmp/w/todo.txt && [ "$(' + G + ' diff HEAD --name-only)" = todo.txt ]'),
      chk('커밋은 늘지 않았다', '[ "$(' + G + ' rev-list --count HEAD)" = 1 ]')])
# 5
b.nt('git 으로 파일 이름 바꾸기',
     '`/tmp/w` 의 `run.sh` 를 `start.sh` 로 **이름을 바꾸세요.** Git 이 "삭제 + 새 파일" 이 아니라 **이름 바꾸기(rename)로 인식하는 상태**가 되어야 합니다. 커밋은 하지 않고 스테이징까지만 해 두세요.',
     '`git mv` 라는 전용 명령이 있습니다. Git 은 이전 이름의 삭제와 새 이름의 추가가 모두 스테이징되어야 이름 바꾸기로 인식합니다.',
     "cd /tmp/w\ngit mv run.sh start.sh\ngit status --short     # R  run.sh -> start.sh\n\n# git mv 는 mv + git add 를 한 번에 한다. 이름만 바뀌고 내용이 거의 같으면 이력을 따라갈 수 있다",
     INIT + r"""printf 'echo run\n' > run.sh && printf 'keep\n' > other.txt
git add . && git commit -qm init
""",
     [chk('파일 이름이 바뀌었고 내용은 같다', '[ ! -e /tmp/w/run.sh ] && [ "$(cat /tmp/w/start.sh)" = "echo run" ]'),
      chk('Git 이 이름 바꾸기로 인식한다', '[ "$(' + G + ' status --porcelain)" = "R  run.sh -> start.sh" ]'),
      chk('커밋은 하지 않았다', '[ "$(' + G + ' rev-list --count HEAD)" = 1 ]')])
# 6
b.nt('그 커밋은 값을 무엇에서 바꿨나',
     '`/tmp/w` 의 설정 파일 `app.conf` 의 timeout 이 여러 번 바뀌었습니다. 제목이 **"tune: timeout 90"** 인 커밋이 timeout 을 **바꾸기 전 값**이 얼마였는지 알아내 숫자만 `/tmp/old.txt` 에 적으세요.',
     '`git log --oneline` 으로 커밋을 찾은 뒤, 그 커밋이 무엇을 지우고(-) 무엇을 넣었는지(+) 보여 주는 명령으로 열어 보세요.',
     "cd /tmp/w\ngit log --oneline\ngit show --format= $(git log --format=%h --grep='timeout 90') | grep '^[-+]timeout'\ngit show --format= $(git log --format=%h --grep='timeout 90') | grep '^-timeout' | cut -d= -f2 > /tmp/old.txt\ncat /tmp/old.txt\n\n# git show 해시 는 그 커밋의 메시지와 변경(diff)을 보여 준다. - 줄이 바뀌기 전, + 줄이 바뀐 뒤",
     INIT + r"""printf 'timeout=30\nlevel=info\n' > app.conf && git add . && git commit -qm 'init: config'
printf 'timeout=45\nlevel=info\n' > app.conf && git commit -qam 'tune: timeout 45'
printf 'timeout=45\nlevel=info\nretries=3\n' > app.conf && git commit -qam 'feat: add retries'
printf 'timeout=90\nlevel=info\nretries=3\n' > app.conf && git commit -qam 'tune: timeout 90'
printf 'timeout=90\nlevel=debug\nretries=3\n' > app.conf && git commit -qam 'chore: debug level'
""",
     [chk('바꾸기 전 값을 적었다', '[ "$(tr -d "[:space:]" < /tmp/old.txt)" = 45 ]'),
      chk('저장소는 그대로다', '[ "$(' + G + ' rev-list --count HEAD)" = 5 ] && [ -z "$(' + G + ' status --porcelain)" ]')])
# 7
b.nt('릴리스 태그에서 긴급 수정 브랜치 따기',
     '`/tmp/w` 의 main 은 이미 1.0 이후 개발이 진행 중이라, 지금 코드를 그대로 내보낼 수 없습니다. **릴리스 태그 `v1.0` 시점에서** 새 브랜치 `hotfix/1.0.1` 을 만들고, `app.txt` 의 오타 `versoin` 을 `version` 으로 고쳐 **커밋 하나**를 남기세요. 개발 중인 내용이 섞이면 안 됩니다.',
     '`git switch -c 새이름` 뒤에 출발점을 하나 더 쓸 수 있습니다. 태그 이름도 출발점이 됩니다.',
     "cd /tmp/w\ngit switch -c hotfix/1.0.1 v1.0\nsed -i 's/versoin/version/' app.txt\ngit commit -qam 'fix: version 오타 수정'\ngit log --oneline --graph --all\n\n# 출발점을 쓰지 않으면 지금 위치(main 의 맨 위)에서 갈라져 개발 중인 커밋이 따라온다",
     INIT + r"""printf 'versoin=1.0\n' > app.txt && git add . && git commit -qm 'release 1.0' && git tag v1.0
printf 'wip\n' > feature.txt && git add . && git commit -qm 'feat: start new feature'
printf 'wip2\n' >> feature.txt && git commit -qam 'feat: continue new feature'
git rev-parse main > /srv/lab/main
""",
     [chk('hotfix/1.0.1 이 v1.0 바로 위 커밋 하나다', G + ' rev-parse --verify -q hotfix/1.0.1 >/dev/null && [ "$(' + G + ' rev-parse hotfix/1.0.1~1)" = "$(' + G + ' rev-parse v1.0^{commit})" ]'),
      chk('개발 중인 내용은 섞이지 않았다', '! ' + G + ' ls-tree -r --name-only hotfix/1.0.1 | grep -qx feature.txt'),
      chk('오타가 고쳐졌다', G + ' show hotfix/1.0.1:app.txt | grep -qx "version=1.0"'),
      chk('main 은 그대로다', '[ "$(' + G + ' rev-parse main)" = "$(cat /srv/lab/main)" ]')])
# 8
b.nt('내 브랜치가 원격보다 몇 개 앞서고 뒤처졌나',
     '`/tmp/w` 의 main 은 원격(`origin`)과 갈라져 있습니다. 로컬에서 만든 커밋 중 **아직 push 안 한 것의 개수**와, 원격에는 있는데 **내가 아직 받지 않은 커밋의 개수**를 알아내 `/tmp/ab.txt` 에 **"앞선 수 뒤처진 수"**(숫자 둘, 공백으로 구분) 형태로 적으세요. 원격 정보는 이미 가져와 두었습니다. push 나 pull 은 하지 마세요.',
     '`git status -sb` 의 첫 줄에 `ahead`·`behind` 로 나옵니다. 그 숫자를 읽어 적으면 됩니다.',
     "cd /tmp/w\ngit status -sb | head -1     # ## main...origin/main [ahead 2, behind 1]\ngit rev-list --left-right --count main...origin/main > /tmp/ab.txt\ncat /tmp/ab.txt\n\n# ... 의 왼쪽(main)에만 있는 커밋 수가 앞선 수, 오른쪽(origin/main)에만 있는 커밋 수가 뒤처진 수. 먼저 fetch 로 원격 정보를 갱신해 두어야 정확하다",
     INIT.replace('git init -q /tmp/w && cd /tmp/w', 'rm -rf /tmp/w') + r"""cd /
git init -q --bare /srv/remote.git
git clone -q /srv/remote.git /tmp/w 2>/dev/null; cd /tmp/w
printf 'v1\n' > app.txt && git add . && git commit -qm base && git push -q origin main
git clone -q /srv/remote.git /tmp/mate && cd /tmp/mate
printf 'mate\n' > mate.txt && git add . && git commit -qm 'mate: add notes' && git push -q origin main
cd /tmp/w
printf 'a\n' > a.txt && git add . && git commit -qm 'local 1'
printf 'b\n' > b.txt && git add . && git commit -qm 'local 2'
git fetch -q origin
git rev-parse HEAD > /srv/lab/head && git rev-parse origin/main > /srv/lab/om
""",
     [chk('앞선 수와 뒤처진 수가 맞다', '[ "$(tr -s "[:space:]" " " < /tmp/ab.txt | sed "s/^ //; s/ *$//")" = "2 1" ]'),
      chk('push 나 pull 은 하지 않았다', '[ "$(' + G + ' rev-parse HEAD)" = "$(cat /srv/lab/head)" ] && [ "$(git -C /srv/remote.git rev-parse main)" = "$(cat /srv/lab/om)" ]')])

# 9
b.choice('amend 를 써도 되는 때', '`git commit --amend` 는 직전 커밋을 **새 커밋으로 바꿔치기**합니다(해시가 달라집니다). 다음 중 가장 안전하게 쓸 수 있는 상황은?', '바뀐 커밋을 이미 가진 사람이 있는지 생각해 보세요.',
         ['아직 push 하지 않은 내 커밋에 파일을 빠뜨렸다', '동료가 이미 pull 해 간 커밋의 오타를 고친다', '이미 병합된 공유 브랜치의 커밋을 고친다', '두 커밋 전의 커밋에 파일을 추가한다'], 0,
         'amend 는 커밋을 새로 만들어 바꾸기 때문에, 이미 push 해서 다른 사람이 받아 간 커밋을 고치면 이력이 갈라져 혼란이 생깁니다. push 전 내 로컬 커밋에만 쓰는 것이 안전합니다. 또 amend 는 **가장 최근 커밋** 하나만 고칠 수 있어서, 두 커밋 전의 커밋은 다른 방법(rebase 등)이 필요합니다.')
# 10
b.fill('메시지는 두고 파일만 합치기', '빠뜨린 파일을 `git add` 한 뒤, **커밋 메시지는 그대로 두고** 편집기도 열지 않은 채 직전 커밋에 합치는 명령을 완성하세요.', '3번 실습에서 쓴 옵션입니다.',
       'git commit --amend {0}', ['--no-edit', '--no-verify', '--allow-empty', '--squash', '--dry-run'], [0],
       '`--no-edit` 는 직전 커밋의 메시지를 그대로 쓰고 편집기를 열지 않습니다. `--no-verify` 는 커밋 전 훅을 건너뛰고, `--allow-empty` 는 변경 없는 커밋을 허용하며, `--dry-run` 은 실제로 커밋하지 않고 결과만 보여 줍니다. `--squash` 는 amend 와 함께 쓰는 옵션이 아닙니다.')
# 11
b.order('빠뜨린 파일을 직전 커밋에 합치는 순서', '방금 커밋했는데 파일 하나를 빠뜨렸고, 아직 push 전입니다. 빠뜨린 파일이 무엇인지 아직 모르는 상태에서 시작합니다. 빠뜨린 파일을 직전 커밋에 합치고 공유하는 순서입니다. 결과 확인은 amend 가 끝난 직후에 합니다. 올바른 순서로 놓으세요.', '무엇이 빠졌는지 알아내는 것부터 시작하고, 공유는 마지막입니다.',
        ['git push 로 공유한다', 'git status 로 빠뜨린 파일이 있는지 확인한다', 'git add 로 빠뜨린 파일을 스테이징한다', 'git commit --amend --no-edit 로 직전 커밋에 합친다', 'git show --stat 으로 그 커밋에 파일이 들어갔는지 확인한다'], [1, 2, 3, 4, 0],
        '빠뜨린 파일을 확인하고(`status`) 스테이징한 뒤(`add`) 직전 커밋에 합치고(`amend --no-edit`) 결과를 확인한 다음(`show --stat`) 마지막에 push 합니다. push 하기 전에 고치면 다른 사람의 이력에는 영향이 없습니다.')

if __name__ == '__main__':
    preview(b)
