import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 684: 단원 50(설정·패치·내부 구조)의 짝 실습 4. .gitattributes 로 diff·merge·archive 동작 바꾸기, config --type 정규화,
# pushInsteadOf, ls-tree 로 파일 모드 읽기, update-index --chmod, git replace --graft.
# 비교한 기존 Git 터미널 세트: 52·53·54·56·94·95·96·365·368·373·476·477·491(pre-commit, archive 기본, worktree)·495·504·625~628·635·
#  640(reset·revert·fsck)·486(show-origin·alias·includeIf·insteadOf·format-patch·am·apply·rev-parse·cat-file·update-ref)·
#  655(config --unset·eol 정규화·apply --3way·hash-object+update-index --cacheinfo·commit-msg 훅·gc·info/exclude)·656(ls-tree --name-only 로 파일명만)·
#  663·664(hooksPath·bundle·notes·fsck·count-objects·packed-refs·apply --reject)·673·674.
# 새로운 점:
#  1) diff 드라이버(textconv): 바이너리 취급되는 .dat 의 diff 를 글자로 읽기. 655 의 .gitattributes 는 eol 정규화뿐
#  2) merge 드라이버: 잠금 파일은 늘 내 쪽을 유지하고 나머지는 정상 병합(477 은 -s ours·-X 같은 명령줄 전략, 속성 기반 아님)
#  3) export-ignore + git archive: 테스트 폴더를 뺀 배포 tarball (491 은 현재 상태 압축만, export-ignore 없음)
#  4) config --type=int/bool 로 단위·표기가 다른 값을 정규화해 읽기 (486·655 는 출처·삭제)
#  5) pushInsteadOf: 받기는 https 그대로, 올리기만 ssh 로 (486 의 insteadOf 는 양쪽을 줄여 쓰기, 504 는 set-url)
#  6) ls-tree 의 모드 열을 읽어 실행 권한이 있는 파일 찾기 (작업 폴더는 모두 644 라 ls -l 로는 알 수 없음)
#  7) update-index --chmod=+x 로 파일 시스템을 건드리지 않고 커밋된 모드만 바꾸기 (655 의 update-index 는 --cacheinfo)
#  8) git replace --graft 로 이력을 고쳐 쓰지 않고 앞쪽 이력만 안 보이게 하기 (640 은 reset, 476 은 rebase 로 고쳐 씀)
# 샌드박스 linux. 작업 폴더는 /srv/lab 아래. 체크는 git -C 로 본다.

IDENT = "git config --global user.name tester && git config --global user.email tester@example.com && git config --global init.defaultBranch main"
CLEAN = "rm -rf /srv/lab /tmp/*.txt /tmp/_*.out ~/.gitconfig; mkdir -p /srv/lab; " + IDENT + "\n"

# 1: textconv
G1 = 'git -C /srv/lab/data'
TEXTCONV = CLEAN + r"""git init -q /srv/lab/data && cd /srv/lab/data
printf '#!/bin/sh\ntr "\\000" "\\n" < "$1"\n' > /srv/lab/nul2nl && chmod +x /srv/lab/nul2nl
printf 'item\000widget\000price\000100\000' > price.dat
git add . && git commit -qm '가격표 추가'
printf 'item\000widget\000price\000150\000' > price.dat
wc -c < price.dat > /srv/lab/size.txt
"""

# 2: merge 드라이버
G2 = 'git -C /srv/lab/web'
MERGE = CLEAN + r"""git init -q /srv/lab/web && cd /srv/lab/web
printf 'title=old\nm1\nm2\nm3\nm4\nend=old\n' > app.txt
printf 'libx 1.0\n' > lock.txt
git add . && git commit -qm 'base'
git switch -qc feature
printf 'title=NEW\nm1\nm2\nm3\nm4\nend=old\n' > app.txt
printf 'libx 2.0\n' > lock.txt
git commit -qam '기능 브랜치: 제목과 라이브러리 2.0'
git switch -q main
printf 'title=old\nm1\nm2\nm3\nm4\nend=NEW\n' > app.txt
printf 'libx 1.1\n' > lock.txt
git commit -qam 'main: 끝줄과 라이브러리 1.1'
"""

# 3: export-ignore
G3 = 'git -C /srv/lab/app'
ARCHIVE = CLEAN + r"""git init -q /srv/lab/app && cd /srv/lab/app
mkdir src tests docs-internal
printf '#!/bin/sh\necho hello\n' > src/main.sh
printf 'sample app\n' > README.md
printf '#!/bin/sh\ntrue\n' > tests/test_main.sh
printf '내부 설계 메모\n' > docs-internal/design.md
git add . && git commit -qm '앱 1.0'
"""

# 4: config --type
TYPE = CLEAN + r"""n=$(( $(date +%s) % 90 + 10 ))
git config --global http.postBuffer ${n}k
if [ $((n % 2)) -eq 0 ]; then git config --global deploy.autoPush on; else git config --global deploy.autoPush off; fi
"""

# 5: pushInsteadOf
PUSHI = CLEAN + r"""git init -q /srv/lab/app && git -C /srv/lab/app remote add origin https://git.example.com/team/app.git
git init -q /srv/lab/lib && git -C /srv/lab/lib remote add origin https://git.example.com/team/lib.git
"""

# 6: 실행 권한 찾기
G6 = 'git -C /srv/lab/repo'
FINDX = CLEAN + r"""git init -q /srv/lab/repo && cd /srv/lab/repo
mkdir tools scripts
printf 'readme\n' > README.md
printf '#!/bin/sh\necho build\n' > scripts/run.sh
printf '#!/bin/sh\necho deploy\n' > tools/deploy
printf '#!/bin/sh\necho run\n' > tools/run
chmod 644 README.md scripts/run.sh tools/deploy && chmod 755 tools/run
ln -s ../README.md tools/readme-link
git add . && git commit -qm '도구 모음'
chmod 644 README.md scripts/run.sh tools/deploy tools/run
git config core.fileMode false
"""

# 7: update-index --chmod
G7 = 'git -C /srv/lab/win'
CHMOD = CLEAN + r"""git init -q /srv/lab/win && cd /srv/lab/win
git config core.fileMode false
printf '#!/bin/sh\necho deploy\n' > deploy.sh
printf 'notes\n' > notes.txt
git add . && git commit -qm '배포 스크립트 추가'
git rev-parse HEAD:deploy.sh > /srv/lab/blob.sha
"""

# 8: replace --graft
G8 = 'git -C /srv/lab/old'
REPLACE = CLEAN + r"""git init -q /srv/lab/old && cd /srv/lab/old
echo 1 > a.txt && git add . && git commit -qm 'svn: 초기 가져오기'
echo 2 >> a.txt && git commit -qam 'svn: r2~r400 한꺼번에'
echo 3 >> a.txt && git commit -qam '정리: 구조 재편'
git rev-parse HEAD > /srv/lab/cut.sha
echo 4 >> a.txt && git commit -qam '기능 A'
echo 5 >> a.txt && git commit -qam '기능 B'
git rev-parse HEAD > /srv/lab/tip.sha
"""

b = SetBuilder(684, 'Git 속성과 내부 구조 손연습: diff·merge 드라이버, export-ignore 배포본, config 타입, 파일 모드, replace',
               '.gitattributes 와 config 로 git 의 동작 방식을 바꾸는 법을 손으로 익힙니다. 바이너리처럼 보이는 파일의 diff 를 글자로 읽고, 잠금 파일은 병합 때 늘 내 쪽을 유지하게 하고, 테스트를 뺀 배포 tarball 을 만듭니다. 단위가 다른 설정값을 정규화해서 읽고, 받기와 올리기 주소를 다르게 하고, 저장된 파일 모드를 읽고 고치고, 앞쪽 이력을 고쳐 쓰지 않고 가려 봅니다.',
               'linux', 'Git', 50, 458, '🧩',
               [{"title": "gitattributes 문서", "url": "https://git-scm.com/docs/gitattributes"}, {"title": "git archive 문서", "url": "https://git-scm.com/docs/git-archive"}, {"title": "git config 문서", "url": "https://git-scm.com/docs/git-config"}, {"title": "git update-index 문서", "url": "https://git-scm.com/docs/git-update-index"}, {"title": "git replace 문서", "url": "https://git-scm.com/docs/git-replace"}], 1)

# 1
b.nt('바이너리로만 보이는 파일의 diff 를 글자로',
     '`/srv/lab/data` 의 `price.dat` 는 값 사이를 NUL 문자로 구분한 데이터 파일이라 `git diff` 가 "Binary files differ" 라고만 합니다. 가격이 100 에서 150 으로 바뀐 것을 `git diff` 가 **줄 단위 글자로 보여 주도록** 설정하세요. 파일 자체는 NUL 형식 그대로 둡니다. NUL 을 줄바꿈으로 바꿔 출력하는 변환 스크립트 `/srv/lab/nul2nl` 이 이미 있습니다(파일 경로를 인자로 받습니다).',
     'diff 를 보여 주기 전에 파일을 다른 글자로 바꿔 주는 외부 명령을 연결하는 기능이 있습니다. 이름 붙인 diff 설정과, 어떤 파일이 그 설정을 쓰는지 알려 주는 속성 두 곳이 필요합니다(참고 문서).',
     "cd /srv/lab/data\nprintf '*.dat diff=nul\\n' > .gitattributes\ngit config diff.nul.textconv /srv/lab/nul2nl\ngit diff\n\n# diff=이름 속성이 파일을 그 이름의 드라이버에 연결하고, textconv 가 diff 용 글자 사본을 만든다. 저장된 파일은 그대로다",
     TEXTCONV, [chk('git diff 가 더 이상 Binary 라고 하지 않는다', G1 + ' diff > /tmp/_d.out 2>&1; [ -s /tmp/_d.out ] && ! grep -q "^Binary files" /tmp/_d.out'),
                chk('가격 변화가 줄 단위로 보인다', G1 + ' diff > /tmp/_d.out 2>&1; grep -qx -e "-100" /tmp/_d.out && grep -qx -e "+150" /tmp/_d.out'),
                chk('파일은 NUL 형식 그대로다', '[ "$(wc -c < /srv/lab/data/price.dat)" = "$(cat /srv/lab/size.txt)" ] && [ "$(tr -d "\\000" < /srv/lab/data/price.dat | wc -c)" -lt "$(wc -c < /srv/lab/data/price.dat)" ]')])
# 2
b.nt('잠금 파일은 병합 때 내 쪽을 유지',
     '`/srv/lab/web` 의 main 에서 `feature` 브랜치를 병합하려 합니다. `app.txt` 는 서로 다른 줄을 바꿔서 자동으로 합쳐지지만, `lock.txt`(의존성 잠금 파일)는 양쪽이 같은 줄을 바꿔서 늘 충돌합니다. 앞으로 **`lock.txt` 는 병합 때 항상 현재 브랜치(main) 쪽 내용을 유지**하게 설정하고, `feature` 를 병합하세요. 충돌 표시는 남지 않아야 하고, `app.txt` 에는 양쪽 변경이 모두 들어 있어야 합니다.',
     '-s·-X 같은 명령줄 옵션은 병합 전체에 적용됩니다. 특정 파일만 다르게 다루려면 병합 드라이버를 만들어 그 파일에 연결해야 합니다. 드라이버는 "합쳐진 결과를 현재 쪽 파일에 쓰는" 명령이고, 아무것도 쓰지 않고 성공하면 현재 쪽이 그대로 남습니다.',
     "cd /srv/lab/web\nprintf 'lock.txt merge=keepmine\\n' > .gitattributes\ngit config merge.keepmine.driver true\ngit merge feature -m 'feature 병합'\ncat lock.txt app.txt\n\n# 드라이버 명령이 성공(true)하면서 현재 쪽 파일(%A)을 건드리지 않으므로 lock.txt 는 main 내용 그대로 남는다. app.txt 는 평소처럼 자동 병합된다",
     MERGE, [chk('병합 커밋이 만들어졌다', '[ "$(' + G2 + ' rev-list --parents -1 HEAD | wc -w)" = 3 ] && [ "$(' + G2 + ' rev-parse HEAD^2)" = "$(' + G2 + ' rev-parse feature)" ]'),
             chk('lock.txt 는 main 쪽 내용이고 충돌이 없다', '[ "$(cat /srv/lab/web/lock.txt)" = "libx 1.1" ] && [ -z "$(' + G2 + ' ls-files -u)" ] && ! grep -q "^<<<<<<<" /srv/lab/web/lock.txt'),
             chk('app.txt 에는 양쪽 변경이 모두 있다', 'grep -qx title=NEW /srv/lab/web/app.txt && grep -qx end=NEW /srv/lab/web/app.txt'),
             chk('lock.txt 에 병합 드라이버가 걸려 있다', 'cd /srv/lab/web && ! git check-attr merge -- lock.txt | grep -q "unspecified$" && [ -n "$(git config --get-regexp "^merge\\..*\\.driver$")" ]')])
# 3
b.nt('테스트를 뺀 배포 tarball',
     '`/srv/lab/app` 의 HEAD 로 배포용 압축 파일 `/srv/lab/app-1.0.tar.gz` 를 만드세요. 풀면 최상위 폴더가 `app-1.0/` 이어야 하고, **`tests/` 와 `docs-internal/` 은 들어 있지 않아야** 합니다. 저장소에서 폴더를 지우지는 않습니다. 다음 배포 때도 같은 규칙이 자동으로 적용되도록 **저장소에 규칙을 남기고**(커밋), 그 커밋으로 만드세요.',
     '압축 파일에 넣지 않을 경로를 알려 주는 속성이 있습니다. 속성은 압축할 커밋 안에 들어 있어야 반영됩니다. 압축 파일 이름과 최상위 폴더 이름은 archive 의 옵션으로 정합니다.',
     "cd /srv/lab/app\nprintf 'tests export-ignore\\ndocs-internal export-ignore\\n' > .gitattributes\ngit add .gitattributes && git commit -m 'archive 에서 테스트와 내부 문서 제외'\ngit archive --prefix=app-1.0/ -o /srv/lab/app-1.0.tar.gz HEAD\ntar tzf /srv/lab/app-1.0.tar.gz\n\n# .gitattributes 의 export-ignore 는 git archive 가 읽는다. 속성이 커밋에 들어 있어야 그 커밋을 압축할 때 적용된다",
     ARCHIVE, [chk('압축 파일에 앱 파일이 app-1.0/ 아래로 들어 있다', 'tar tzf /srv/lab/app-1.0.tar.gz > /tmp/_l.out 2>/dev/null; grep -qx "app-1.0/src/main.sh" /tmp/_l.out && grep -qx "app-1.0/README.md" /tmp/_l.out'),
               chk('tests 와 docs-internal 은 빠졌다', '[ -s /tmp/_l.out ] || tar tzf /srv/lab/app-1.0.tar.gz > /tmp/_l.out 2>/dev/null; [ -s /tmp/_l.out ] && ! grep -q "tests" /tmp/_l.out && ! grep -q "docs-internal" /tmp/_l.out'),
               chk('압축 파일이 현재 HEAD 로 만든 것이다', '[ "$(gunzip -c /srv/lab/app-1.0.tar.gz 2>/dev/null | git get-tar-commit-id)" = "$(' + G3 + ' rev-parse HEAD)" ]'),
               chk('규칙이 커밋돼 있고 폴더는 저장소에 그대로 있다', G3 + ' show HEAD:.gitattributes | grep -q export-ignore && ' + G3 + ' ls-tree -r --name-only HEAD | grep -q "^tests/" && ' + G3 + ' ls-tree -r --name-only HEAD | grep -q "^docs-internal/"')])
# 4
b.nt('단위와 표기가 제각각인 설정값 읽기',
     '전역 설정(`~/.gitconfig`)에 `http.postBuffer` 가 `64k` 같은 **킬로 단위 표기**로, `deploy.autoPush` 가 `on`/`off` 같은 **불리언 별칭**으로 들어 있습니다. 배포 스크립트에 넘길 값으로 쓰려고 합니다. `http.postBuffer` 를 **바이트 숫자**로 `/tmp/bytes.txt` 에, `deploy.autoPush` 를 **true 또는 false** 로 `/tmp/autopush.txt` 에 저장하세요. 설정 파일의 원래 표기는 바꾸지 않습니다.',
     'config 로 읽을 때 값의 종류를 알려 주면 git 이 단위와 별칭을 해석해서 정규형으로 출력해 줍니다(참고 문서). 두 값은 종류가 다릅니다.',
     "git config --global --type=int http.postBuffer > /tmp/bytes.txt\ngit config --global --type=bool deploy.autoPush > /tmp/autopush.txt\ncat /tmp/bytes.txt /tmp/autopush.txt\n\n# --type=int 는 k·m·g 접미사를 풀어 숫자로, --type=bool 은 on·off·yes·no·1·0 을 true·false 로 바꿔 준다. 값이 그 종류가 아니면 오류로 알려 주므로 검증에도 쓴다",
     TYPE, [chk('바이트 숫자가 저장됐다', '[ "$(cat /tmp/bytes.txt 2>/dev/null)" = "$(git config --global --type=int http.postBuffer)" ] && [ "$(cat /tmp/bytes.txt)" -gt 1000 ]'),
            chk('true 나 false 가 저장됐다', '[ "$(cat /tmp/autopush.txt 2>/dev/null)" = "$(git config --global --type=bool deploy.autoPush)" ]'),
            chk('설정 파일의 원래 표기는 그대로다', 'git config --global http.postBuffer | grep -q "^[0-9]*k$" && git config --global deploy.autoPush | grep -Eq "^(on|off)$"')])
# 5
b.nt('받기는 https, 올리기만 ssh',
     '이 컴퓨터의 저장소 `/srv/lab/app`, `/srv/lab/lib` 는 모두 `https://git.example.com/team/...` 를 origin 으로 씁니다. **받기(fetch)는 그대로 https** 로 두고, **올리기(push)만 `ssh://git@git.example.com/team/...`** 로 가게 하세요. 저장소마다 push 주소를 따로 달지 말고, **설정 한 곳(전역)** 에서 이 서버로 가는 모든 push 에 적용되게 합니다.',
     'url 설정 아래에는 "이 접두사로 시작하는 주소를 다른 접두사로 바꿔 쓴다"는 규칙이 있는데, 받을 때와 올릴 때를 구분해서 적용하는 변형도 있습니다(참고 문서).',
     "git config --global url.ssh://git@git.example.com/.pushInsteadOf https://git.example.com/\ngit -C /srv/lab/app remote get-url --push origin\ngit -C /srv/lab/app remote get-url origin\n\n# pushInsteadOf 는 push 때만 주소를 바꾼다. insteadOf 는 받기와 올리기 모두 바꾼다. 개별 저장소의 remote.origin.pushurl 은 그 저장소만의 설정이라 여러 곳에 쓰기 번거롭다",
     PUSHI, [chk('app 의 push 주소가 ssh 로 바뀐다', '[ "$(git -C /srv/lab/app remote get-url --push origin)" = ssh://git@git.example.com/team/app.git ]'),
             chk('lib 의 push 주소도 바뀐다', '[ "$(git -C /srv/lab/lib remote get-url --push origin)" = ssh://git@git.example.com/team/lib.git ]'),
             chk('받기 주소는 https 그대로다', '[ "$(git -C /srv/lab/app remote get-url origin)" = https://git.example.com/team/app.git ] && [ "$(git -C /srv/lab/lib remote get-url origin)" = https://git.example.com/team/lib.git ]'),
             chk('전역 규칙이고 저장소별 pushurl 은 쓰지 않았다', 'git config --global --get-regexp "pushinsteadof" >/dev/null && ! git -C /srv/lab/app config --local --get remote.origin.pushurl >/dev/null 2>&1 && ! git -C /srv/lab/lib config --local --get remote.origin.pushurl >/dev/null 2>&1')])
# 6
b.nt('저장소에 실행 파일로 기록된 것은?',
     '`/srv/lab/repo` 는 파일 권한을 무시하는 환경에서 받은 작업 폴더라 `ls -l` 로는 모두 똑같이 보입니다. **HEAD 커밋에 실행 파일(모드 100755)로 기록된 파일**이 하나 있습니다. 그 파일의 저장소 기준 경로를 `/tmp/exec.txt` 에 한 줄로 적으세요.',
     '커밋된 트리의 각 항목은 모드·종류·해시·경로로 기록됩니다. 트리를 풀어서 모드 열을 볼 수 있는 명령이 있습니다. 모드 100644 는 일반 파일이고, 120000 은 다른 종류입니다.',
     "cd /srv/lab/repo\ngit ls-tree -r HEAD\ngit ls-tree -r HEAD | awk '$1==\"100755\" {print $4}' > /tmp/exec.txt\ncat /tmp/exec.txt\n\n# git ls-files -s 도 같은 모드를 보여 준다(스테이징 기준). 100644 일반, 100755 실행, 120000 심볼릭 링크, 160000 서브모듈이다",
     FINDX, [chk('실행 파일의 경로가 적혀 있다', '[ "$(cat /tmp/exec.txt 2>/dev/null)" = "$(' + G6 + ' ls-tree -r HEAD | awk \'$1==\"100755\" {print $4}\')" ] && [ -n "$(cat /tmp/exec.txt)" ]'),
            chk('한 줄뿐이다', '[ "$(wc -l < /tmp/exec.txt 2>/dev/null)" = 1 ]')])
# 7
b.nt('파일은 건드리지 않고 저장된 모드만 실행 가능으로',
     '`/srv/lab/win` 은 파일 권한을 구분하지 못하는 환경이라 `core.fileMode=false` 이고, `deploy.sh` 가 일반 파일(100644)로 커밋돼 있습니다. 이 환경에서는 `chmod +x` 를 해도 git 이 알아채지 못합니다. `deploy.sh` 가 **저장소에 실행 파일(100755)로 기록**되게 새 커밋을 하나 만드세요. 내용은 바꾸지 않고, `notes.txt` 의 모드도 그대로 둡니다.',
     '작업 폴더의 권한을 보지 않고 인덱스에 기록된 모드를 직접 바꾸는 방법이 있습니다(참고 문서). 바꾼 인덱스를 커밋하면 됩니다.',
     "cd /srv/lab/win\ngit update-index --chmod=+x deploy.sh\ngit commit -m 'deploy.sh 를 실행 파일로'\ngit ls-tree HEAD\n\n# git add --chmod=+x deploy.sh 도 같다. 둘 다 작업 폴더의 실제 권한은 바꾸지 않고 인덱스의 모드만 바꾼다",
     CHMOD, [chk('deploy.sh 가 100755 로 기록됐다', '[ "$(' + G7 + ' ls-tree HEAD deploy.sh | cut -c1-6)" = 100755 ]'),
             chk('notes.txt 모드와 deploy.sh 내용은 그대로다', '[ "$(' + G7 + ' ls-tree HEAD notes.txt | cut -c1-6)" = 100644 ] && [ "$(' + G7 + ' rev-parse HEAD:deploy.sh)" = "$(cat /srv/lab/blob.sha)" ]'),
             chk('커밋이 하나 늘었고 깨끗하다', '[ "$(' + G7 + ' rev-list --count HEAD)" = 2 ] && [ -z "$(' + G7 + ' status --porcelain)" ]')])
# 8
b.nt('이력을 고쳐 쓰지 않고 앞쪽만 가리기',
     '`/srv/lab/old` 의 이력 5개 중 앞의 두 개("svn: ..." 커밋)는 옛 시스템에서 가져온 쓸모없는 덩어리입니다. 이미 공유된 이력이라 **커밋 해시를 바꾸면 안 됩니다**(main 의 맨 위 해시가 그대로여야 함). 대신 이 컴퓨터에서 `git log` 가 **"정리: 구조 재편" 커밋을 맨 처음 커밋으로** 보여 주도록, 그 커밋에서 부모를 떼어 낸 대체 커밋을 만드세요.',
     '객체를 다른 객체로 바꿔 읽게 하는 기능이 있고, 그중에는 특정 커밋의 부모만 새로 정해서 대체 커밋을 만들어 주는 형태가 있습니다(참고 문서). 원래 객체는 지워지지 않습니다.',
     "cd /srv/lab/old\ngit log --oneline\ngit replace --graft $(cat /srv/lab/cut.sha)\ngit log --oneline\ngit --no-replace-objects log --oneline   # 원래 이력은 그대로\n\n# --graft 뒤에 부모를 적지 않으면 그 커밋은 루트(부모 없음)로 보인다. 결과는 refs/replace/ 에 저장되고, 이력을 고쳐 쓰는 rebase 와 달리 해시가 바뀌지 않는다",
     REPLACE, [chk('git log 로는 세 개만 보인다', '[ "$(' + G8 + ' rev-list --count main)" = 3 ]'),
               chk('main 맨 위 해시는 그대로다', '[ "$(' + G8 + ' rev-parse main)" = "$(cat /srv/lab/tip.sha)" ]'),
               chk('가장 오래된 보이는 커밋이 "정리: 구조 재편" 이다', '[ "$(' + G8 + ' log --format=%s main | tail -1)" = "정리: 구조 재편" ]'),
               chk('원래 이력은 지워지지 않았다', '[ "$(' + G8 + ' --no-replace-objects rev-list --count main)" = 5 ]'),
               chk('그 커밋에 대한 대체 기록이 하나 있다', '[ "$(' + G8 + ' for-each-ref refs/replace | wc -l)" = 1 ] && ' + G8 + ' rev-parse --verify -q "refs/replace/$(cat /srv/lab/cut.sha)" >/dev/null')])
# 9
b.choice('replace 한 결과를 동료도 보려면', '`git replace --graft` 로 앞쪽 이력을 가린 저장소를 동료가 `git clone` 으로 받으면, 동료의 `git log` 에서 앞쪽 이력은 어떻게 보일까요?', '8번 실습에서 대체 기록이 어디에 저장됐는지 떠올려 보세요.',
         ['여전히 보인다. 대체 기록은 따로 받아야 한다', '가려진 채로 보인다. clone 이 대체 기록도 복사해 준다', '병합할 때만 가려지고 평소 log 에는 다 보인다', '가려진 쪽은 서버에서 지워져 받아지지 않는다'], 0,
         '대체 기록은 `refs/replace/` 아래 참조로 저장되는데, 기본 clone·fetch 는 이 참조를 가져오지 않습니다. 동료에게도 보이게 하려면 `git push origin "refs/replace/*"` 로 올리고 `git fetch origin "refs/replace/*:refs/replace/*"` 로 받아야 합니다. 원래 객체는 지워지지 않으므로 서버에는 전체 이력이 그대로 있습니다.')
# 10
b.fill('인덱스의 모드만 실행 가능으로', 'deploy.sh 의 **작업 폴더 권한은 건드리지 않고** 인덱스에 기록된 모드만 실행 가능으로 바꾸는 명령을 완성하세요.', '7번 실습을 떠올려 보세요. 파일 권한을 구분하지 못하는 환경이었습니다.',
       'git update-index {0} deploy.sh', ['--chmod=+x', '--add', '--assume-unchanged', '--refresh', '--skip-worktree'], [0],
       '`--chmod=+x` 는 인덱스의 모드를 100755 로 바꿉니다(`-x` 는 100644). 이후 커밋하면 저장소에 실행 파일로 기록됩니다. `--add` 는 새 파일을 인덱스에 올릴 때, `--assume-unchanged` 와 `--skip-worktree` 는 변경 검사를 건너뛸 때, `--refresh` 는 stat 정보를 새로 읽을 때 씁니다.')
# 11
b.order('테스트를 뺀 배포 tarball 만드는 순서', 'export-ignore 로 테스트 폴더를 뺀 배포본을 만드는 순서입니다. archive 는 **커밋에 들어 있는 속성**만 따른다는 점에 주의하고, 결과 확인은 맨 마지막에 합니다. 올바른 순서로 놓으세요.', '속성이 커밋에 들어간 다음에 압축합니다.',
        ['tar tzf 로 압축 파일 목록을 확인한다', '.gitattributes 를 git add 하고 커밋한다', 'git archive 로 접두 폴더를 붙여 압축 파일을 만든다', '.gitattributes 에 제외할 경로와 export-ignore 를 적는다'], [3, 1, 2, 0],
        '제외 규칙을 적고, 커밋하고, 그 커밋을 `git archive` 로 압축한 뒤 목록을 확인합니다. 규칙을 커밋하기 전에 압축하면 규칙이 반영되지 않고, 확인은 만든 뒤에야 할 수 있습니다.')

if __name__ == '__main__':
    preview(b)
