import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 655: 단원 50(설정·패치·내부 구조)의 짝 실습. 설정 한 줄만 골라 지우기, .gitattributes 줄바꿈 정리, 충돌하는 패치 --3way, blob 해시 찾기, 인덱스 직접 쓰기, commit-msg 훅, gc, info/exclude.
# 비교한 기존 세트(Git 터미널 전체): 52(config user·ignore), 56, 94~96(.gitignore·check-ignore 규칙 찾기), 365·368·373(alias·clean 등), 476, 477, 486(show-origin·alias·includeIf·insteadOf·format-patch·am·apply·rev-parse/cat-file 트리·update-ref),
#   491(pre-commit FIXME 훅·archive·describe), 495, 504, 625~628, 635, 640(reset·fsck).
# 새로운 점: 1) 여러 값 키에서 값 하나만 골라 지우기(486 은 출처·별칭), 2) .gitattributes 로 CRLF 를 LF 로 정규화하고 바이너리는 지키기(626 은 diff 만 봄),
#   3) 컨텍스트가 어긋난 패치를 apply --3way 로 합치기(486 은 깨끗한 apply), 4) 옛 태그 시점의 blob 해시와 내용 꺼내기(486 은 트리 해시),
#   5) hash-object -w + update-index --cacheinfo 로 작업 폴더 없이 인덱스 쓰기, 6) commit-msg 훅(491 은 pre-commit), 7) count-objects 와 gc 로 loose→pack, 8) .git/info/exclude 로 개인 무시(96 은 .gitignore).
# 샌드박스 linux. 저장소는 /tmp/proj. 홈 설정은 ~/.gitconfig.

G = 'git -C /tmp/proj'
IDENT = "git config --global user.name tester && git config --global user.email tester@example.com && git config --global init.defaultBranch main && git config --global core.autocrlf false\n"
CLEAN = "rm -rf /tmp/proj /srv/lab /tmp/*.txt /tmp/*.patch /tmp/*.ini* /tmp/chk /tmp/co.out; mkdir -p /srv/lab\n"

# 1. 전역 설정에 safe.directory 가 세 개
CFG = "rm -f ~/.gitconfig\n" + IDENT + "git config --global --add safe.directory /srv/a && git config --global --add safe.directory /srv/old && git config --global --add safe.directory /srv/b\n"

# 2. CRLF 로 커밋된 파일
CRLF = CLEAN + IDENT + """git init -q /tmp/proj && cd /tmp/proj
printf 'echo start\\r\\necho done\\r\\n' > run.sh
printf 'port=80\\r\\n' > app.conf
printf '\\000\\r\\n\\000' > logo.bin
git add . && git commit -qm 'import from windows'
git hash-object logo.bin > /srv/lab/logo.sha
"""

# 3. 컨텍스트가 어긋난 패치
PATCH = CLEAN + IDENT + """git init -q /tmp/proj && cd /tmp/proj
printf '[server]\\nport=80\\nhost=a\\ntimeout=5\\nlog=info\\n[db]\\npool=5\\n' > settings.ini
git add . && git commit -qm base
printf '[server]\\nport=8080\\nhost=a\\ntimeout=5\\nlog=info\\n[db]\\npool=5\\n' > settings.ini
git diff > /tmp/port.patch
git checkout -q -- settings.ini
printf '[server]\\nport=80\\nhost=a\\ntimeout=30\\nlog=info\\n[db]\\npool=5\\n' > settings.ini
git commit -qam 'timeout 30'
"""

# 4. 옛 태그 시점의 파일
HIST = CLEAN + IDENT + """git init -q /tmp/proj && cd /tmp/proj && mkdir conf
printf 'workers=2\\nlog=warn\\n' > conf/app.ini
printf 'host=db1\\n' > conf/db.ini
git add . && git commit -qm 'v1' && git tag v1
printf 'workers=8\\nlog=info\\n' > conf/app.ini && git commit -qam 'tune app'
printf 'host=db2\\n' > conf/db.ini && git commit -qam 'move db'
echo x > README && git add . && git commit -qm readme
"""

# 5. 커밋 하나짜리 저장소
ONE = CLEAN + IDENT + """git init -q /tmp/proj && cd /tmp/proj
echo hello > README && git add . && git commit -qm init
"""

# 8. 개인 파일이 섞인 저장소
NOISE = CLEAN + IDENT + """rm -f ~/.config/git/ignore
git init -q /tmp/proj && cd /tmp/proj
echo app > app.txt && git add . && git commit -qm init
echo swap > notes.swp && echo log > scratch.log && mkdir .idea && echo x > .idea/workspace.xml
"""

# 7. 커밋 25개 (객체가 낱개로 흩어짐)
LOOSE = CLEAN + IDENT + """git init -q /tmp/proj && cd /tmp/proj
i=1; while [ $i -le 25 ]; do echo "line $i" >> log.txt; git add .; git commit -qm "c$i"; i=$((i+1)); done
git count-objects | awk '{print $1}' > /srv/lab/loose0
"""

b = SetBuilder(655, 'Git 설정·패치·내부 구조 손연습 2: 설정 값 하나만 지우기, 줄바꿈 정리, 어긋난 패치 3-way 적용, 객체 직접 다루기, 커밋 메시지 훅, gc, 개인 무시 규칙',
               '설정 파일에서 값 하나만 골라 지우고, .gitattributes 로 윈도우 줄바꿈이 섞인 파일을 정리하고(바이너리는 지키면서), 컨텍스트가 어긋나 그냥은 안 들어가는 패치를 3-way 로 합칩니다. 옛 태그 시점의 파일을 해시로 꺼내고, 작업 폴더 없이 hash-object 와 update-index 로 커밋을 만들고, 커밋 메시지 규칙을 강제하는 훅과 흩어진 객체를 묶는 gc, 저장소에 남기지 않는 개인 무시 규칙까지 터미널에서 직접 해 봅니다.',
               'linux', 'Git', 50, 454, '🧩',
               [{"title": "git config 문서", "url": "https://git-scm.com/docs/git-config"},
                {"title": "gitattributes 문서", "url": "https://git-scm.com/docs/gitattributes"},
                {"title": "git apply 문서", "url": "https://git-scm.com/docs/git-apply"},
                {"title": "git update-index 문서", "url": "https://git-scm.com/docs/git-update-index"},
                {"title": "githooks 문서", "url": "https://git-scm.com/docs/githooks"},
                {"title": "git gc 문서", "url": "https://git-scm.com/docs/git-gc"}], 3)

# 1
b.nt('여러 값 중 하나만 지우기',
     '전역 설정(`~/.gitconfig`)에 `safe.directory` 가 `/srv/a`, `/srv/old`, `/srv/b` 세 개 들어 있습니다. 지금은 쓰지 않는 **`/srv/old` 하나만** 지우세요. 나머지 두 개와 사용자 이름·이메일은 그대로 남아야 합니다.',
     '같은 키에 값이 여러 개일 때는 키 이름만 주면 어느 값인지 몰라 오류가 납니다. 지울 값을 가리킬 방법이 있습니다(참고 문서의 `--unset` 항목).',
     "git config --global --get-all safe.directory\ngit config --global --fixed-value --unset safe.directory /srv/old\ngit config --global --get-all safe.directory\n\n# 값이 정규식으로 해석되는 형태(--unset safe.directory '^/srv/old$')도 된다. --unset-all 은 세 개를 모두 지운다",
     CFG, [chk('/srv/old 가 사라졌다', '! git config --global --get-all safe.directory | grep -qx /srv/old'),
           chk('나머지 두 값은 남았다', '[ "$(git config --global --get-all safe.directory | tr "\\n" " ")" = "/srv/a /srv/b " ]'),
           chk('다른 설정은 그대로다', '[ "$(git config --global user.name)" = tester ] && [ "$(git config --global user.email)" = tester@example.com ]')])
# 2
b.nt('윈도우 줄바꿈을 저장소에서 정리하기',
     '`/tmp/proj` 에 윈도우에서 가져온 `run.sh`, `app.conf` 가 **줄 끝 CRLF 로** 커밋돼 있어서 diff 가 지저분합니다. 저장소 안의 내용이 **LF 로 정리된 새 커밋**을 만드세요.\n\n사람마다 설정이 달라도 같은 결과가 나오도록 **저장소 안에 규칙 파일을 남겨야** 하고, 줄바꿈 글자가 섞여 있는 **바이너리 `logo.bin` 은 한 바이트도 바뀌면 안 됩니다.**',
     '줄바꿈 처리는 저장소에 커밋하는 속성 파일로 정합니다. 규칙을 넣은 뒤 이미 커밋된 파일에도 적용하려면 `git add` 에 다시 정규화하는 옵션이 필요합니다.',
     "cd /tmp/proj\nprintf '* text=auto eol=lf\\n' > .gitattributes\ngit add --renormalize .\ngit add .gitattributes\ngit commit -m 'LF 로 줄바꿈 정리'\ngit show HEAD:run.sh | od -c | head\n\n# text=auto 는 git 이 텍스트인지 판단해 바이너리는 건드리지 않는다. 규칙만 추가하고 renormalize 를 안 하면 이미 커밋된 파일은 그대로 CRLF 다",
     CRLF, [chk('새 커밋이 생겼다', '[ "$(' + G + ' rev-list --count HEAD)" -ge 2 ]'),
            chk('저장소 안의 두 파일에 줄바꿈 규칙이 적용된다', '' + G + ' ls-tree --name-only HEAD | grep -qx .gitattributes && cd /tmp/proj && ! ' + G + ' check-attr text -- run.sh app.conf | grep -q unspecified'),
            chk('커밋된 내용에 CR 이 없다', '[ "$(' + G + ' show HEAD:run.sh | tr -cd "\\r" | wc -c)" = 0 ] && [ "$(' + G + ' show HEAD:app.conf | tr -cd "\\r" | wc -c)" = 0 ] && [ "$(' + G + ' show HEAD:run.sh)" = "$(printf "echo start\\necho done")" ] && [ "$(' + G + ' show HEAD:app.conf)" = port=80 ]'),
            chk('바이너리는 그대로다', '[ "$(' + G + ' rev-parse HEAD:logo.bin)" = "$(cat /srv/lab/logo.sha)" ]'),
            chk('작업이 깔끔히 끝났다', '[ -z "$(' + G + ' status --porcelain)" ]')])
# 3
b.nt('어긋난 패치를 3-way 로 합치기',
     '`/tmp/port.patch` 는 `settings.ini` 의 포트를 8080 으로 바꾸는 패치입니다. 그런데 패치를 받은 사이에 `/tmp/proj` 에서 같은 파일의 `timeout` 줄이 바뀌어(커밋 "timeout 30"), 그냥 적용하면 거부됩니다. 직접 적용해 보고 실패를 확인한 뒤, **두 변경이 모두 들어가도록** 합치세요(충돌 표시나 `.rej` 파일이 남으면 안 되고, 결과는 **스테이징**까지 올라가 있어야 합니다. 커밋은 하지 않습니다).',
     '`git apply` 는 패치가 만들어질 때의 파일 내용과 지금 내용을 비교해 합칠 수 있는 옵션이 있습니다. 그 옵션은 결과를 인덱스에도 올립니다.',
     "cd /tmp/proj\ngit apply --check /tmp/port.patch   # 실패\ngit apply --3way /tmp/port.patch\ncat settings.ini\ngit status --short\n\n# --3way 는 패치의 index 줄에 적힌 원래 blob 이 저장소에 있어야 쓸 수 있다. 같은 줄을 둘 다 바꿨다면 충돌 표시가 남아 손으로 풀어야 한다",
     PATCH, [chk('포트 변경이 들어갔다', 'grep -qx port=8080 /tmp/proj/settings.ini'),
             chk('기존 timeout 변경도 남았다', 'grep -qx timeout=30 /tmp/proj/settings.ini'),
             chk('충돌 표시·거부 파일이 없다', '! grep -q "^[<>=][<>=][<>=]" /tmp/proj/settings.ini && [ -z "$(find /tmp/proj -name "*.rej" -o -name "*.orig" | grep -v /.git/)" ]'),
             chk('결과가 스테이징에 올라가 있고 커밋은 그대로다', '[ "$(' + G + ' diff --cached --name-only)" = settings.ini ] && [ "$(' + G + ' rev-list --count HEAD)" = 2 ] && [ -z "$(' + G + ' diff --name-only)" ]')])
# 4
b.nt('옛 태그 시점의 파일 해시와 내용',
     '`/tmp/proj` 에서 태그 `v1` 때의 `conf/app.ini` 가 어떤 내용이었는지 확인하려 합니다. 작업 폴더는 건드리지 말고\n\n- 그 시점 파일의 **blob 해시**를 `/tmp/blob.txt` 에\n- 그 시점 파일의 **내용**을 `/tmp/app.ini.v1` 에\n\n저장하세요. (해시는 40자 전체여도, 7자 이상 줄여 써도 됩니다)',
     '`태그:경로` 꼴로 쓰면 그 시점의 파일을 가리킵니다. 해시를 알려 주는 명령과 객체 내용을 보여 주는 명령이 각각 있습니다.',
     "cd /tmp/proj\ngit rev-parse v1:conf/app.ini > /tmp/blob.txt\ngit cat-file -p $(cat /tmp/blob.txt) > /tmp/app.ini.v1\ncat /tmp/app.ini.v1\n\n# 같은 내용의 파일은 언제나 같은 blob 해시다. git show v1:conf/app.ini 로도 내용을 볼 수 있다. HEAD:conf/app.ini 의 해시는 내용이 바뀌었으므로 다르다",
     HIST, [chk('v1 시점 파일의 해시를 적었다', 'h=$(tr -d "[:space:]" < /tmp/blob.txt); [ ${#h} -ge 7 ] && [ "$(' + G + ' rev-parse --verify -q "$h^{blob}")" = "$(' + G + ' rev-parse v1:conf/app.ini)" ]'),
            chk('v1 시점의 내용을 저장했다', '[ "$(cat /tmp/app.ini.v1)" = "$(printf "workers=2\\nlog=warn")" ]'),
            chk('작업 폴더는 그대로다', '[ -z "$(' + G + ' status --porcelain)" ] && grep -qx workers=8 /tmp/proj/conf/app.ini')])
# 5
b.nt('파일 없이 인덱스로 커밋하기',
     '`/tmp/proj` 에 **작업 폴더에 파일을 만들지 않고**, 내용이 `release 1.2` 인 파일 `notes/release.txt` 를 커밋에 넣으세요. `git add` 대신 객체를 직접 저장하고 인덱스에 이름을 붙이는 방식입니다. 커밋 메시지는 자유이고, 끝난 뒤에도 작업 폴더에 `notes` 폴더가 없어야 합니다.',
     '먼저 내용을 객체(blob)로 저장해 해시를 얻습니다(표준입력으로 줄 수 있습니다). 그다음 인덱스에 "이 모드·이 해시를 이 경로로" 직접 써 넣는 명령이 있습니다.',
     "cd /tmp/proj\nh=$(echo 'release 1.2' | git hash-object -w --stdin)\ngit update-index --add --cacheinfo 100644,$h,notes/release.txt\ngit ls-files -s\ngit commit -m '릴리스 노트 추가'\ngit status --short   # 작업 폴더에는 없으니 ' D notes/release.txt' 로 보인다\n\n# git add 는 '파일을 읽어 hash-object -w 하고 update-index' 를 한 번에 해 주는 명령이다",
     ONE, [chk('커밋에 파일이 들어갔다', '[ "$(' + G + ' show HEAD:notes/release.txt)" = "release 1.2" ]'),
           chk('새 커밋이 하나 늘었다', '[ "$(' + G + ' rev-list --count HEAD)" = 2 ]'),
           chk('작업 폴더에는 notes 가 없다', '[ ! -e /tmp/proj/notes ]')])
# 6
b.nt('커밋 메시지에 티켓 번호가 없으면 막기',
     '팀 규칙은 "커밋 메시지에 `ABC-123` 같은 **티켓 번호(대문자 영문-숫자)** 가 있어야 한다" 입니다. `/tmp/proj` 에서 이 규칙을 어기면 **커밋이 거부되는 훅**을 만드세요. 티켓 번호가 맨 앞이든 끝에 괄호로 있든 통과해야 합니다.',
     '메시지가 정해진 뒤에 호출되는 훅이 있고, 메시지가 담긴 파일의 경로를 첫 인자로 받습니다. 훅은 `.git/hooks` 에 이름이 정확해야 하고 실행 권한이 있어야 합니다.',
     "cd /tmp/proj\ncat > .git/hooks/commit-msg <<'EOF'\n#!/bin/sh\nif ! grep -Eq '[A-Z]+-[0-9]+' \"$1\"; then\n  echo '커밋 메시지에 티켓 번호(예: ABC-123)가 필요합니다' >&2\n  exit 1\nfi\nEOF\nchmod +x .git/hooks/commit-msg\n\n# 종료 코드가 0 이 아니면 커밋이 취소된다. 훅 파일은 커밋되지 않는 .git 안에 있어서 팀에 퍼뜨리려면 core.hooksPath 같은 방법이 필요하다",
     ONE, [chk('규칙을 어긴 메시지는 거부된다', 'rm -rf /tmp/chk && cp -a /tmp/proj /tmp/chk && cd /tmp/chk && echo 1 >> README && git add README && ! git commit -qm "fix login" >/dev/null 2>&1 && ! git commit -qm "ABC12 no dash" >/dev/null 2>&1 && ! git commit -qm "abc-12 lower" >/dev/null 2>&1; r=$?; rm -rf /tmp/chk; [ $r = 0 ]'),
           chk('티켓 번호가 있으면 통과한다', 'rm -rf /tmp/chk && cp -a /tmp/proj /tmp/chk && cd /tmp/chk && echo 1 >> README && git add README && git commit -qm "ABC-12 fix login" >/dev/null 2>&1 && echo 2 >> README && git add README && git commit -qm "fix login (PAY-345)" >/dev/null 2>&1; r=$?; rm -rf /tmp/chk; [ $r = 0 ]'),
           chk('훅이 실행 가능하다', '[ -x /tmp/proj/.git/hooks/commit-msg ]')])
# 7
b.nt('흩어진 객체를 묶고 개수 세기',
     '`/tmp/proj` 는 커밋을 25개 쌓아서 객체가 낱개 파일(loose)로 흩어져 있습니다. 먼저 **낱개 객체가 몇 개인지 숫자만** `/tmp/before.txt` 에 적고, 저장소를 정리해 **낱개 객체를 팩 파일로 묶으세요.** 이력은 그대로 25개여야 합니다.',
     '개수를 세는 명령에 자세히 보는 옵션이 있습니다. 묶는 일은 저장소 유지보수 명령 하나로 됩니다(참고 문서).',
     "cd /tmp/proj\ngit count-objects            # 75 objects ... (낱개 개수)\ngit count-objects | awk '{print $1}' > /tmp/before.txt\ngit count-objects -v\ngit gc\ngit count-objects -v        # count: 0, in-pack: 75, packs: 1\n\n# git repack -ad 도 낱개를 팩으로 묶는다. gc 는 repack 에 더해 오래된 접근 불가 객체를 정리하고 packed-refs 도 만든다",
     LOOSE, [chk('묶기 전 낱개 개수를 적었다', '[ "$(tr -dc 0-9 < /tmp/before.txt 2>/dev/null)" = "$(cat /srv/lab/loose0)" ]'),
             chk('낱개 객체가 없고 팩으로 묶였다', 'cd /tmp/proj && git count-objects -v > /tmp/co.out; c=$(awk \'$1=="count:"{print $2}\' /tmp/co.out); p=$(awk \'$1=="in-pack:"{print $2}\' /tmp/co.out); k=$(awk \'$1=="packs:"{print $2}\' /tmp/co.out); [ "$c" = 0 ] && [ "$k" -ge 1 ] && [ "$p" -ge "$(cat /srv/lab/loose0)" ]'),
             chk('이력은 온전하다', '[ "$(' + G + ' rev-list --count HEAD)" = 25 ] && ' + G + ' fsck --no-dangling >/dev/null 2>&1')])
# 8
b.nt('내 편집기 파일만 저장소에 남기지 않고 무시하기',
     '`/tmp/proj` 에 내 편집기가 만든 `notes.swp`, `scratch.log`, `.idea/` 폴더가 있어 `git status` 에 계속 보입니다. 이건 **내 컴퓨터만의 사정**이라 팀이 쓰는 `.gitignore` 를 만들거나 커밋하고 싶지 않습니다. 파일은 지우지 말고 `git status` 에서 보이지 않게 하세요.',
     '`.gitignore` 말고도, 이 저장소에서만 쓰고 커밋되지 않는 무시 목록 파일이 `.git` 안에 있습니다. 전체 저장소에 쓰는 개인 설정(전역) 방법도 있습니다.',
     "cd /tmp/proj\ngit status --short\nprintf 'notes.swp\\nscratch.log\\n.idea/\\n' >> .git/info/exclude\ngit status --short\ngit check-ignore -v notes.swp\n\n# .git/info/exclude 는 .gitignore 와 문법이 같지만 커밋·공유되지 않는다. 모든 저장소에서 쓰려면 core.excludesFile(기본 ~/.config/git/ignore) 에 적는다",
     NOISE, [chk('상태에서 보이지 않는다', '[ -z "$(' + G + ' status --porcelain)" ]'),
             chk('세 항목이 무시 규칙에 걸린다', 'cd /tmp/proj && git check-ignore -q notes.swp && git check-ignore -q scratch.log && git check-ignore -q .idea/workspace.xml'),
             chk('파일은 지우지 않았다', '[ -f /tmp/proj/notes.swp ] && [ -f /tmp/proj/scratch.log ] && [ -f /tmp/proj/.idea/workspace.xml ]'),
             chk('.gitignore 를 쓰지 않았고 이력도 그대로다', '[ -z "$(find /tmp/proj -name .gitignore -not -path "*/.git/*")" ] && [ "$(' + G + ' ls-files)" = app.txt ] && [ "$(' + G + ' rev-list --count HEAD)" = 1 ]')])
# 9
b.choice('--3way 가 필요로 하는 것', '`git apply --3way` 로 어긋난 패치를 합칠 수 있으려면, 무엇이 내 저장소에 있어야 할까요?', '3번 실습에서 패치 파일의 `index 해시..해시` 줄을 떠올려 보세요.',
         ['패치를 만들 때의 원래 파일 내용(blob)', '패치를 만든 사람의 원격 저장소 주소', '패치 파일과 같은 이름의 브랜치', '패치를 만든 사람의 사용자 이름 설정'], 0,
         '3-way 합치기는 "원래 파일", "내 현재 파일", "패치를 적용한 파일" 세 개를 비교합니다. 패치에 적힌 원래 blob 의 해시로 그 내용을 저장소에서 찾아야 하므로, 그 객체가 없으면 쓸 수 없고 일반 적용만 시도합니다. 원격 주소·브랜치 이름·작성자 이름은 합치는 데 쓰이지 않습니다.')
# 10
b.fill('인덱스에 직접 쓰기', '작업 폴더에 파일 없이, 이미 저장한 blob 해시 `$h` 를 인덱스에 `notes/release.txt` 라는 이름으로 올리는 명령을 완성하세요.', '5번 실습에서 모드, 해시, 경로를 한꺼번에 준 옵션입니다.',
       'git update-index --add {0} 100644,$h,notes/release.txt', ['--cacheinfo', '--info-only', '--index-info', '--assume-unchanged', '--refresh'], [0],
       '`--cacheinfo 모드,해시,경로` 는 파일을 읽지 않고 인덱스 항목을 그대로 쓰므로 작업 폴더에 파일이 없어도 되고, 값은 `=` 없이 공백 뒤에 붙입니다. `--index-info` 는 같은 정보를 표준입력으로 여러 줄 받는 옵션이라 뒤에 값을 붙이지 않고, `--info-only` 는 파일을 읽되 객체를 저장하지 않으며, `--assume-unchanged` 는 변경 감지를 끄고, `--refresh` 는 인덱스의 파일 정보를 새로 고칩니다.')
# 11
b.order('plumbing 명령으로 커밋 만들기', '`git add` 와 `git commit` 이 하는 일을 낮은 단계 명령으로 풀어 쓴 순서입니다. 마지막에 브랜치가 새 커밋을 가리키게 합니다. 올바른 순서로 놓으세요.', '각 단계의 결과물이 다음 단계의 재료가 됩니다.',
        ['update-ref 로 main 이 새 커밋을 가리키게 한다', 'hash-object -w 로 내용을 blob 으로 저장한다', 'update-index 로 그 blob 을 인덱스에 올린다', 'write-tree 로 인덱스에서 트리 객체를 만든다', 'commit-tree 로 그 트리를 가리키는 커밋 객체를 만든다'], [1, 2, 3, 4, 0],
        '객체를 만들어도 브랜치가 가리키지 않으면 `git log` 에 나타나지 않습니다. blob 저장, 인덱스 기록, 트리 생성, 커밋 생성 뒤 마지막으로 ref 를 옮겨야 이력에 연결되고, 이 과정을 `git add` 와 `git commit` 이 대신해 줍니다.')

if __name__ == '__main__':
    preview(b)
