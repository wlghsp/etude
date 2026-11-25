import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 715: 단원 50(설정·패치·내부 구조)의 짝 실습 6. 자격 증명 도우미 스크립트, push 로 배포하는 서버 훅, 이력 전체에서 가장 큰 blob 찾기,
# export-subst 로 tarball 에 버전 새기기, core.fileMode, 패치를 하위 폴더에 적용(--directory·--exclude), prepare-commit-msg 훅, 잘못 푼 충돌 되돌려 다시 풀기.
# 비교한 기존 Git 터미널 세트: 52·53·54·56·94·95·96·365·368·373·476·477·486·491·495·504·625~628·635·640·655·656·663·664·673·674·684·685·686·696·697·704·705
#  (같은 단원 짝 실습 486·655·664·684·697 전부, 같은 단원 퀴즈 168·180·188·192·320·323·325·326, 그리고 DB 의 Git 퀴즈 전체 제목).
# 새로운 점:
#  1) 자격 증명 도우미를 직접 짜기: 토큰 파일을 읽어 `git credential fill` 에 응답, 호스트별 범위 지정, 토큰 교체에도 따라가기 (504 는 store 도우미 켜기·키 쌍, 635 는 인증 오류 읽기)
#  2) 서버(bare) 저장소의 post-receive 훅으로 push 하면 배포 폴더가 갱신 (664 는 클라이언트 쪽 공용 훅 pre-push, 655 는 commit-msg, 491 은 pre-commit)
#  3) rev-list --objects 와 cat-file --batch-check 를 이어 모든 이력에서 가장 큰 blob 의 경로 찾기 (664 는 객체 종류별 개수·한 줄 요약, 현재 작업 폴더의 du·find 로는 못 찾는 지워진 파일이 답)
#  4) .gitattributes export-subst + $Format:...$ 로 git archive 결과에만 해시·describe 새기기 (684 는 export-ignore, 491 은 archive 자체, 491 describe 는 현재 위치 문자열)
#  5) core.fileMode: 권한이 뒤섞인 작업 폴더에서 이 저장소만 mode 변경을 무시하되 내용 변경은 계속 보이게 (684 는 update-index --chmod 로 저장된 모드를 바꾸는 반대 방향)
#  6) git apply --directory·--exclude: 단독 저장소에서 만든 패치를 모노레포 하위 폴더에 맞춰 적용, 맞지 않는 파일만 제외 (486 은 같은 위치 apply, 664 는 --reject, 697 은 --no-index 와 -p 로 접두 떼기)
#  7) prepare-commit-msg 훅으로 브랜치 이름의 티켓 번호를 제목 앞에 자동으로 붙이기, amend 때 중복 방지 (655 는 commit-msg 로 번호 없으면 거부)
#  8) 충돌을 잘못 풀고 git add 까지 한 파일을 checkout -m 으로 충돌 상태로 되돌려 다시 풀기 (477 은 처음 충돌 풀기·ours/theirs, 686 은 diff3 마커 읽기, 95 는 병합 중단)
# 샌드박스 linux. 작업 폴더는 /srv/lab 아래.

IDENT = "git config --global user.name tester && git config --global user.email tester@example.com && git config --global init.defaultBranch main"
CLEAN = "rm -rf /srv/lab /tmp/_* ~/.gitconfig; mkdir -p /srv/lab; " + IDENT + "\n"

# 1: 자격 증명 도우미
CRED = CLEAN + r"""mkdir -p /srv/lab/secret
printf 'ci-5c7e1d90\n' > /srv/lab/secret/token
"""
CRED_PRE = "export GIT_TERMINAL_PROMPT=0; unset GIT_ASKPASS SSH_ASKPASS; cd /; "


def fill(host, out):
    return "printf 'protocol=https\\nhost=" + host + "\\n\\n' | git credential fill > " + out + " 2>&1"


# 2: 배포 훅
DEPLOY = CLEAN + r"""git init -q --bare /srv/lab/site.git
git clone -q /srv/lab/site.git /srv/lab/work 2>/dev/null
cd /srv/lab/work && echo '<h1>v1</h1>' > index.html && git add . && git commit -qm 'v1' && git push -q origin main 2>/dev/null
mkdir -p /srv/lab/www
"""
CLONE = "o=$(git -C /srv/lab/site.git rev-parse main); rm -rf /tmp/_c; git clone -q /srv/lab/site.git /tmp/_c 2>/dev/null; cd /tmp/_c; "

# 3: 가장 큰 blob
BIG = CLEAN + r"""git init -q /srv/lab/repo && cd /srv/lab/repo
mkdir -p data assets backup
printf 'id,name\n1,a\n' > data/export.csv; echo '# billing' > README.md
git add . && git commit -qm 'init'
yes 'row,alpha,beta,gamma' | head -c 614400 > data/export.csv
yes 'frame-bytes-0123456789' | head -c 300000 > assets/video.bin
yes 'INSERT INTO t VALUES (1);' | head -c 600000 > backup/old-dump.sql
git add . && git commit -qm '전체 덤프와 자산 추가'
printf 'id,name\n1,a\n2,b\n' > data/export.csv
git rm -q backup/old-dump.sql
git commit -qam '덤프 정리, export 다시 작게'
git switch -qc wip
mkdir models; yes 'w0w1w2w3w4' | head -c 450000 > models/weights.bin
git add . && git commit -qm 'wip: 모델 가중치'
git switch -q main
git for-each-ref > /srv/lab/.refs
"""

# 4: export-subst
ARCH = CLEAN + r"""git init -q /srv/lab/app && cd /srv/lab/app
mkdir bin; printf '#!/bin/sh\necho run\n' > bin/run.sh
printf 'commit: (unset)\nversion: (unset)\n' > VERSION.txt
git add . && git commit -qm 'init'
git tag -a v1.4 -m 'release 1.4'
echo 'v2 준비' > NOTES.txt; git add . && git commit -qm 'notes'
echo more >> NOTES.txt; git commit -qam 'more notes'
git rev-list --count HEAD > /srv/lab/.n
"""
ARC = "rm -rf /tmp/_c; git clone -q /srv/lab/app /tmp/_c 2>/dev/null && cd /tmp/_c && git commit -q --allow-empty -m probe && git archive HEAD | tar -xO VERSION.txt > /tmp/_v.txt 2>/dev/null; "

# 5: core.fileMode
MODE = CLEAN + r"""git init -q /srv/lab/site && cd /srv/lab/site && mkdir bin conf
printf '#!/bin/sh\necho deploy\n' > bin/deploy.sh; printf 'echo help\n' > bin/helper.sh; printf 'k=1\n' > conf/app.conf; printf 'memo\n' > notes.txt
chmod 755 bin/deploy.sh; chmod 644 bin/helper.sh conf/app.conf notes.txt
git add . && git commit -qm 'init' && git rev-parse HEAD > /srv/lab/.head
chmod 644 bin/deploy.sh; chmod 755 bin/helper.sh conf/app.conf notes.txt
printf 'memo\n오늘 수정\n' > notes.txt
git init -q /srv/lab/tools && cd /srv/lab/tools && printf '#!/bin/sh\n' > run.sh && chmod 644 run.sh && git add . && git commit -qm 'init' && chmod 755 run.sh
"""

# 6: apply --directory
PATCH = CLEAN + r"""git init -q /srv/lab/_lib && cd /srv/lab/_lib && mkdir src tests
printf 'a\nb\nc\n' > src/util.sh; printf 'p1\np2\n' > src/parse.sh; printf 'old\n' > src/legacy.sh; printf 't1\n' > tests/t1.sh; printf 'doc v1\n' > README.md
git add . && git commit -qm base && git tag base
printf 'a\nB\nc\n' > src/util.sh; printf 'p1\np2\np3\n' > src/parse.sh; printf 't1\nt2\n' > tests/t1.sh; printf 'doc v2\n' > README.md; printf 'log\n' > src/log.sh
git rm -q src/legacy.sh; git add . && git commit -qm change
git diff base HEAD > /srv/lab/libfoo.patch
cd /srv/lab && rm -rf /srv/lab/_lib
git init -q /srv/lab/mono && cd /srv/lab/mono && mkdir -p vendor/libfoo/src vendor/libfoo/tests vendor/other/src
printf 'a\nb\nc\n' > vendor/libfoo/src/util.sh; printf 'p1\np2\n' > vendor/libfoo/src/parse.sh; printf 'old\n' > vendor/libfoo/src/legacy.sh
printf 't1\n' > vendor/libfoo/tests/t1.sh; printf 'mono doc\n' > vendor/libfoo/README.md; printf 'z\n' > vendor/other/src/util.sh
git add . && git commit -qm 'vendor libfoo 1.0' && git rev-parse HEAD > /srv/lab/.head
md5sum /srv/lab/libfoo.patch > /srv/lab/.sum
"""
M = '/srv/lab/mono'

# 7: prepare-commit-msg
HOOK = CLEAN + r"""git init -q /srv/lab/proj && cd /srv/lab/proj
git commit -q --allow-empty -m 'init'
git branch feature/OPS-123-timeout; git branch fix/OPS-77-null-check
git rev-parse main > /srv/lab/.base
"""
HK = "cd /srv/lab/proj; b=$(cat /srv/lab/.base); "

# 8: 잘못 푼 충돌
CONF = CLEAN + r"""git init -q /srv/lab/ac && cd /srv/lab/ac
printf '# network\nport=80\n# limits\ntimeout=10\n# workers\nworkers=2\n# logging\nlog=info\n' > app.conf
git add . && git commit -qm base
git switch -qc feature
printf '# network\nport=9090\n# limits\ntimeout=30\n# workers\nworkers=2\n# logging\nlog=debug\n' > app.conf
git commit -qam 'feature: 포트, 타임아웃, 로그'
git switch -q main
printf '# network\nport=8080\n# limits\ntimeout=10\n# workers\nworkers=4\n# logging\nlog=warn\n' > app.conf
git commit -qam 'main: 포트, 워커, 로그'
git merge feature >/dev/null 2>&1 || true
git show :2:app.conf > app.conf
git add app.conf
git rev-parse feature > /srv/lab/.feat
"""
WANT8 = r'''printf '# network\nport=8080\n# limits\ntimeout=30\n# workers\nworkers=4\n# logging\nlog=debug' '''

b = SetBuilder(715, 'Git 설정·패치·내부 구조 손연습 6: 자격 증명 도우미, push 로 배포하는 훅, 가장 큰 객체 찾기, export-subst, fileMode, 하위 폴더 패치, 커밋 메시지 훅, 잘못 푼 충돌',
               '토큰 파일을 읽어 주는 자격 증명 도우미를 직접 만들고, push 하면 서버의 배포 폴더가 갱신되는 훅을 걸고, 이력 전체에서 저장소를 부풀린 가장 큰 파일을 찾습니다. tarball 에 커밋 해시와 버전을 새기고, 권한이 뒤섞인 폴더에서 mode 변경만 무시하고, 다른 저장소에서 만든 패치를 하위 폴더에 맞춰 적용하고, 브랜치 이름의 티켓 번호를 커밋 제목에 자동으로 붙이고, 잘못 풀고 git add 까지 한 충돌을 다시 처음 상태로 되돌려 풀어 봅니다.',
               'linux', 'Git', 50, 90, '🧰',
               [{"title": "git credential 문서", "url": "https://git-scm.com/docs/git-credential"}, {"title": "githooks 문서", "url": "https://git-scm.com/docs/githooks"}, {"title": "git rev-list 문서", "url": "https://git-scm.com/docs/git-rev-list"}, {"title": "gitattributes 문서", "url": "https://git-scm.com/docs/gitattributes"}, {"title": "git config 문서", "url": "https://git-scm.com/docs/git-config"}, {"title": "git apply 문서", "url": "https://git-scm.com/docs/git-apply"}, {"title": "git checkout 문서", "url": "https://git-scm.com/docs/git-checkout"}], 715)

# 1
b.nt('토큰 파일에서 비밀번호를 꺼내 주는 자격 증명 도우미 만들기',
     'CI 서버에서 `https://git.example.com` 에 접속할 때 사용자 이름은 `ci-bot`, 비밀번호는 `/srv/lab/secret/token` 파일에 한 줄로 적힌 토큰을 써야 합니다. 이 토큰은 정기적으로 **새 값으로 바뀝니다**. 비밀번호를 설정 파일에 직접 적지 않고, **이 컴퓨터 전체(전역) 설정**에서 git 이 파일을 그때그때 읽어 오게 만드세요. 이 토큰은 **git.example.com 에만** 나가야 하고 다른 서버에는 나가면 안 됩니다.',
     'git 은 사용자 이름과 비밀번호가 필요할 때 설정된 "도우미" 프로그램에 물어봅니다. 도우미는 어떤 동작을 하라는 인자를 받고, 표준 입력으로 접속 정보를 받으며, `이름=값` 줄로 답합니다. 설정 키에 접속 주소를 끼워 넣으면 그 주소에만 적용됩니다(참고 문서).',
     r"""mkdir -p /srv/lab/bin
cat > /srv/lab/bin/token-helper.sh <<'X'
#!/bin/sh
[ "$1" = get ] || exit 0
echo username=ci-bot
echo "password=$(cat /srv/lab/secret/token)"
X
chmod +x /srv/lab/bin/token-helper.sh
git config --global 'credential.https://git.example.com.helper' /srv/lab/bin/token-helper.sh
printf 'protocol=https\nhost=git.example.com\n\n' | GIT_TERMINAL_PROMPT=0 git credential fill

# 도우미는 get(요청)·store(저장)·erase(삭제) 중 하나를 첫 인자로 받는다. 읽어 오기만 하는 도우미는 get 에만 답하고 나머지는 조용히 끝낸다
# 설정 키를 credential.helper 로만 쓰면 모든 서버에 같은 토큰이 나가므로, 주소를 키에 넣어 범위를 좁힌다""",
     CRED, [chk('git.example.com 에 사용자 이름과 현재 토큰이 나온다', CRED_PRE + fill('git.example.com', '/tmp/_c1') + "; grep -qx 'username=ci-bot' /tmp/_c1 && [ \"$(grep '^password=' /tmp/_c1)\" = \"password=$(cat /srv/lab/secret/token)\" ]; r=$?; rm -f /tmp/_c1; [ $r = 0 ]"),
            chk('토큰 파일이 바뀌면 새 토큰이 나온다', CRED_PRE + "old=$(cat /srv/lab/secret/token); n=ci-$(date +%s%N); echo $n > /srv/lab/secret/token; " + fill('git.example.com', '/tmp/_c2') + "; grep -qx \"password=$n\" /tmp/_c2; r=$?; echo $old > /srv/lab/secret/token; rm -f /tmp/_c2; [ $r = 0 ]"),
            chk('다른 서버에는 이 토큰이 나가지 않는다', CRED_PRE + fill('other.example.org', '/tmp/_c3') + "; ! grep -q '^password=' /tmp/_c3; r=$?; rm -f /tmp/_c3; [ $r = 0 ]")])
# 2
b.nt('push 하면 서버의 배포 폴더가 갱신되게 하기',
     '`/srv/lab/site.git` 은 서버의 bare 저장소(브랜치 main)이고, 웹 서버는 `/srv/lab/www` 폴더를 서비스합니다. 지금은 push 해도 www 에는 아무것도 반영되지 않습니다. 개발자가 **main 에 push 하면 www 폴더에 그 최신 내용이 자동으로 풀리게** 하세요. www 안에는 `.git` 폴더가 생기면 안 되고(웹으로 노출됩니다), 다른 브랜치를 push 해도 www 는 바뀌면 안 됩니다. `/srv/lab/work` 는 개발자의 복제본입니다(origin 이 서버 저장소).',
     '서버 저장소는 push 를 받은 직후에 실행해 주는 스크립트를 가질 수 있습니다. 어느 폴더에 어떤 이름으로 두는지, 실행 권한이 필요한지 문서(githooks)에서 찾아보세요. 저장소 폴더와 작업 폴더를 따로 지정하는 옵션이 있습니다.',
     r"""cat > /srv/lab/site.git/hooks/post-receive <<'X'
#!/bin/sh
git --work-tree=/srv/lab/www --git-dir=/srv/lab/site.git checkout -f main
X
chmod +x /srv/lab/site.git/hooks/post-receive
cd /srv/lab/work && echo '<h1>v2</h1>' > index.html && git commit -qam v2 && git push -q origin main
cat /srv/lab/www/index.html; ls -a /srv/lab/www

# post-receive 는 push 를 받은 뒤 서버에서 실행된다. 항상 main 의 내용을 풀기 때문에 다른 브랜치를 push 해도 www 는 그대로다
# git archive main | tar -x -C /srv/lab/www 도 같은 효과다. 훅 파일에 실행 권한이 없으면 조용히 건너뛴다""",
     DEPLOY, [chk('main 에 push 하면 www 에 새 내용이 풀린다', "t=T$(date +%s%N); " + CLONE + "mkdir -p css; echo $t > index.html; echo $t > css/site.css; git add .; git commit -qm probe; git push -q origin main >/dev/null 2>&1; [ \"$(cat /srv/lab/www/index.html 2>/dev/null)\" = $t ] && [ \"$(cat /srv/lab/www/css/site.css 2>/dev/null)\" = $t ]; r=$?; git push -q -f origin $o:main >/dev/null 2>&1; git push -q origin :draft >/dev/null 2>&1; rm -rf /tmp/_c; [ $r = 0 ]"),
              chk('다른 브랜치를 push 해도 www 는 그대로다', "t=T$(date +%s%N); " + CLONE + "echo $t > index.html; git commit -qam probe; git push -q origin main >/dev/null 2>&1; git checkout -qb draft; echo draft-$t > index.html; git commit -qam draft; git push -q origin draft >/dev/null 2>&1; [ \"$(cat /srv/lab/www/index.html 2>/dev/null)\" = $t ]; r=$?; git push -q -f origin $o:main >/dev/null 2>&1; git push -q origin :draft >/dev/null 2>&1; rm -rf /tmp/_c; [ $r = 0 ]"),
              chk('www 에 .git 이 없다', '[ -d /srv/lab/www ] && [ ! -e /srv/lab/www/.git ]')])
# 3
b.nt('이력 전체에서 가장 큰 파일 찾기',
     '`/srv/lab/repo` 가 어느 날부터 복제하는 데 오래 걸립니다. **모든 브랜치와 이력을 통틀어** 내용(blob) 크기가 가장 컸던 파일이 어느 경로에 있었는지 찾아, **경로와 그 내용의 크기(바이트)** 를 공백 하나로 구분해 한 줄로 `/srv/lab/big.txt` 에 적으세요. 작업 폴더에 지금 있는 파일만 보면 안 됩니다. 이력은 고쳐 쓰거나 지우지 않습니다.',
     '이력에 있는 모든 객체를 경로 이름과 함께 나열하는 옵션이 있고, 그 목록을 받아 객체의 크기를 알려 주는 명령이 있습니다(참고 문서). 크기가 큰 순서로 정렬해 보세요. 디스크에 압축 저장된 크기와 내용의 크기는 다릅니다.',
     r"""cd /srv/lab/repo
git rev-list --objects --all | git cat-file --batch-check='%(objecttype) %(objectname) %(objectsize) %(rest)' | awk '$1=="blob"' | sort -k3 -n | tail -3
echo 'data/export.csv 614400' > /srv/lab/big.txt
cat /srv/lab/big.txt

# rev-list --objects --all 는 모든 브랜치의 객체와 그 경로를 한 줄씩 낸다. 마지막 줄이 가장 큰 blob 이다. 지금 작업 폴더의 파일(du, find)만 보면 이력에서 작게 바뀐 파일이나 다른 브랜치의 파일을 놓친다""",
     BIG, [chk('경로와 크기가 한 줄로 적혀 있다', 'sed "s/[[:space:]][[:space:]]*/ /g;s/^ //;s/ \\$//" /srv/lab/big.txt > /tmp/_b 2>/dev/null; [ "$(grep -c . /srv/lab/big.txt 2>/dev/null)" = 1 ] && [ "$(cat /tmp/_b)" = "data/export.csv 614400" ]; r=$?; rm -f /tmp/_b; [ $r = 0 ]'),
            chk('이력과 브랜치는 그대로다', 'cd /srv/lab/repo && git for-each-ref > /tmp/_r && cmp -s /tmp/_r /srv/lab/.refs && [ -z "$(git status --porcelain)" ]; r=$?; rm -f /tmp/_r; [ $r = 0 ]')])
# 4
b.nt('tarball 에만 커밋 해시와 버전 새기기',
     '`/srv/lab/app` 의 `VERSION.txt` 에는 `commit: (unset)` 과 `version: (unset)` 두 줄이 있습니다. 릴리스 담당자가 `git archive` 로 tarball 을 만들 때, **그 tarball 안의** `VERSION.txt` 에서 `commit:` 줄은 그 커밋의 짧은 해시로, `version:` 줄은 `git describe` 가 그 커밋에 대해 알려 주는 문자열과 똑같이 채워지게 하세요. 새 커밋을 만들 때마다 값이 자동으로 따라가야 하고, 다른 사람이 저장소를 복제해 tarball 을 만들어도 같아야 합니다. 설정은 커밋해서 남기세요.',
     '속성 파일로 어떤 파일에 "내보낼 때 치환" 동작을 켤 수 있고, 파일 안에는 커밋 정보를 끼워 넣는 형식의 자리표시자를 적습니다(참고 문서의 export-subst 와 pretty 형식). describe 에 해당하는 자리표시자도 있습니다.',
     r"""cd /srv/lab/app
echo 'VERSION.txt export-subst' > .gitattributes
printf 'commit: $Format:%%h$\nversion: $Format:%%(describe)$\n' > VERSION.txt
git add .gitattributes VERSION.txt
git commit -m 'tarball 에 버전 새기기'
git archive HEAD | tar -xO VERSION.txt
git describe

# export-subst 는 git archive 가 파일을 내보낼 때만 $Format:...$ 를 치환한다. 작업 폴더의 VERSION.txt 는 자리표시자 그대로다
# 속성을 .git/info/attributes 에 넣으면 복제한 쪽에는 없으므로, 커밋하는 .gitattributes 에 둔다""",
     ARCH, [chk('tarball 의 commit 줄이 그 커밋의 해시다', ARC + 's=$(git -C /tmp/_c rev-parse --short HEAD); grep -qx "commit: $s" /tmp/_v.txt; r=$?; rm -rf /tmp/_c /tmp/_v.txt; [ $r = 0 ]'),
            chk('tarball 의 version 줄이 describe 와 같다', ARC + 'grep -qx "version: $(git -C /tmp/_c describe)" /tmp/_v.txt; r=$?; rm -rf /tmp/_c /tmp/_v.txt; [ $r = 0 ]'),
            chk('치환되지 않은 자리표시자가 남지 않는다', ARC + '[ -s /tmp/_v.txt ] && ! grep -q "Format" /tmp/_v.txt; r=$?; rm -rf /tmp/_c /tmp/_v.txt; [ $r = 0 ]'),
            chk('설정이 커밋돼 있고 작업 폴더가 깨끗하다', 'cd /srv/lab/app && [ -z "$(git status --porcelain)" ] && [ "$(git rev-list --count HEAD)" -gt "$(cat /srv/lab/.n)" ]')])
# 5
b.nt('권한이 뒤섞인 폴더에서 mode 변경은 무시하기',
     '`/srv/lab/site` 를 USB 로 옮겼더니 파일 권한이 뒤섞였습니다. `git status` 에 파일이 거의 다 수정된 것으로 나오는데 실제로 내용을 고친 것은 `notes.txt` 뿐입니다. **파일 권한은 건드리지 말고**(그대로 두고), 커밋도 하지 않고, 이 저장소에서 `git status` 가 **내용이 바뀐 파일만** 보여 주게 하세요. 다른 저장소(`/srv/lab/tools`)는 영향을 받으면 안 됩니다.',
     '저장소 설정에는 "실행 권한 비트의 차이를 변경으로 볼지"를 정하는 키가 있습니다(참고 문서). 어느 범위(이 저장소만 / 전역)에 쓰는지에 주의하세요.',
     r"""cd /srv/lab/site
git status --short          # 권한만 다른 파일까지 M 으로 나온다
git config core.fileMode false
git status --short          # notes.txt 만 남는다

# --global 로 쓰면 다른 저장소의 진짜 권한 변경까지 가려진다. 파일을 chmod 로 되돌리거나 mode 변경을 커밋하면 문제를 없애는 대신 파일이나 이력이 바뀐다""",
     MODE, [chk('내용이 바뀐 파일만 변경으로 나온다', 'cd /srv/lab/site && git status --porcelain > /tmp/_s; [ "$(cat /tmp/_s)" = " M notes.txt" ]; r=$?; rm -f /tmp/_s; [ $r = 0 ]'),
           chk('내용을 고친 다른 파일은 여전히 변경으로 보인다', 'cd /srv/lab/site && cp -p conf/app.conf /tmp/_bak && echo k=2 >> conf/app.conf; git status --porcelain > /tmp/_s2; cp -p /tmp/_bak conf/app.conf; rm -f /tmp/_bak; grep -q "conf/app.conf" /tmp/_s2; r=$?; rm -f /tmp/_s2; [ $r = 0 ]'),
           chk('파일 권한과 이력은 그대로다', 'cd /srv/lab/site && [ "$(stat -c %a bin/deploy.sh conf/app.conf bin/helper.sh notes.txt | tr "\\n" " ")" = "644 755 755 755 " ] && [ "$(git rev-parse HEAD)" = "$(cat /srv/lab/.head)" ] && [ -z "$(git diff --cached --name-only)" ]'),
           chk('다른 저장소에는 영향이 없다', 'cd /srv/lab/tools && git status --porcelain > /tmp/_s3; [ "$(cat /tmp/_s3)" = " M run.sh" ]; r=$?; rm -f /tmp/_s3; [ $r = 0 ]')])
# 6
b.nt('다른 저장소에서 만든 패치를 하위 폴더에 맞춰 적용하기',
     '`libfoo` 라이브러리를 직접 고친 개발자가 만든 패치 `/srv/lab/libfoo.patch` 가 있습니다. 이 패치는 libfoo 저장소의 맨 위에서 만든 것이라 경로가 `src/util.sh`, `tests/t1.sh`, `README.md` 처럼 시작합니다. 우리 모노레포 `/srv/lab/mono` 에서는 libfoo 가 `vendor/libfoo/` 아래에 들어 있습니다. 패치의 변경(수정·추가·삭제)을 **`vendor/libfoo/` 아래에 반영**하세요. 단, `README.md` 는 우리 쪽 내용이 달라 맞지 않으니 **그 파일만 빼고** 나머지를 적용합니다. 작업 폴더에만 반영하고 커밋은 하지 않으며, 패치 파일은 고치지 않습니다.',
     'git apply 에는 패치 안의 모든 경로 앞에 폴더를 붙여 주는 옵션과, 특정 파일의 변경만 건너뛰는 옵션이 있습니다(참고 문서). 건너뛸 파일 이름을 줄 때 어떤 경로 기준으로 비교되는지 직접 확인해 보세요.',
     r"""cd /srv/lab/mono
git apply --directory=vendor/libfoo --exclude=vendor/libfoo/README.md /srv/lab/libfoo.patch
git status --short
cat vendor/libfoo/src/util.sh

# --directory 는 패치 경로 앞에 폴더를 붙인다. --exclude 는 붙인 뒤의 경로와 비교한다. 하위 폴더 안으로 들어가 git apply 를 실행하면 그 폴더 밖 경로로 시작하는 변경은 조용히 건너뛰어 아무것도 적용되지 않는다. GNU patch -p1 은 폴더 안에서 쓸 수 있다""",
     PATCH, [chk('패치의 변경이 vendor/libfoo 안에 반영됐다', f'cd {M}/vendor/libfoo && [ "$(cat src/util.sh)" = "$(printf "a\\nB\\nc")" ] && [ "$(cat src/parse.sh)" = "$(printf "p1\\np2\\np3")" ] && [ "$(cat tests/t1.sh)" = "$(printf "t1\\nt2")" ] && [ "$(cat src/log.sh)" = log ] && [ ! -e src/legacy.sh ]'),
            chk('README.md 와 다른 폴더는 그대로다', f'[ "$(cat {M}/vendor/libfoo/README.md)" = "mono doc" ] && [ "$(cat {M}/vendor/other/src/util.sh)" = z ]'),
            chk('엉뚱한 위치가 생기지 않았고 이력과 패치는 그대로다', f'[ ! -e {M}/src ] && [ ! -e {M}/tests ] && [ ! -e {M}/README.md ] && [ "$(git -C {M} rev-parse HEAD)" = "$(cat /srv/lab/.head)" ] && md5sum -c /srv/lab/.sum >/dev/null 2>&1')])
# 7
b.nt('브랜치 이름의 티켓 번호를 커밋 제목에 자동으로 붙이기',
     '`/srv/lab/proj` 의 팀 규칙은 "커밋 제목 맨 앞에 티켓 번호를 `[OPS-9]` 같은 모양으로 붙인다" 입니다. 매번 직접 쓰기 번거로우니, **브랜치 이름에 `OPS-숫자` 가 들어 있으면** `git commit -m \'메시지\'` 를 할 때 제목 앞에 `[OPS-숫자] ` 가 자동으로 붙게 하세요(번호는 브랜치 이름에서 가져옵니다). 티켓 번호가 없는 브랜치(main 등)에서는 메시지를 그대로 둡니다. `git commit --amend --no-edit` 로 방금 커밋을 다시 만들어도 접두어가 두 번 붙으면 안 됩니다. 이 저장소에만 적용하면 됩니다.',
     '커밋 메시지 파일이 만들어진 직후, 편집기가 열리기 전에 git 이 실행해 주는 스크립트가 있습니다. 첫 인자가 메시지 파일의 경로이고 두 번째 인자는 메시지의 출처(-m 으로 줬는지, amend 인지 등)입니다(githooks 문서).',
     r"""cat > /srv/lab/proj/.git/hooks/prepare-commit-msg <<'X'
#!/bin/sh
[ "$2" = commit ] && exit 0
t=$(git symbolic-ref --short HEAD 2>/dev/null | grep -o '[A-Z][A-Z]*-[0-9][0-9]*' | head -1)
[ -n "$t" ] || exit 0
sed -i "1s/^/[$t] /" "$1"
X
chmod +x /srv/lab/proj/.git/hooks/prepare-commit-msg
cd /srv/lab/proj && git checkout -q feature/OPS-123-timeout && git commit -q --allow-empty -m 'try' && git log -1 --format=%s

# 두 번째 인자 commit 은 amend·-c·-C 처럼 기존 커밋의 메시지를 재사용하는 경우라 이미 접두어가 있다. 그대로 두면 amend 때 접두어가 두 번 붙는다""",
     HOOK, [chk('티켓 번호가 있는 브랜치에서는 제목 앞에 번호가 붙는다', HK + "git checkout -q feature/OPS-123-timeout && git commit -q --allow-empty -m 'add timeout' >/dev/null 2>&1; s=$(git log -1 --format=%s); git reset -q --hard $b; git checkout -q main; [ \"$s\" = '[OPS-123] add timeout' ]"),
           chk('다른 번호의 브랜치에서도 그 번호가 붙는다', HK + "n=$(date +%s%N | tail -c 5); git checkout -q -b topic/OPS-$n-x $b && git commit -q --allow-empty -m 'probe msg' >/dev/null 2>&1; s=$(git log -1 --format=%s); git checkout -q main; git branch -q -D topic/OPS-$n-x; [ \"$s\" = \"[OPS-$n] probe msg\" ]"),
           chk('티켓 번호가 없는 브랜치에서는 메시지를 그대로 둔다', HK + "git checkout -q main && git commit -q --allow-empty -m 'plain note' >/dev/null 2>&1; s=$(git log -1 --format=%s); git reset -q --hard $b; [ \"$s\" = 'plain note' ]"),
           chk('amend 를 해도 접두어가 중복되지 않는다', HK + "git checkout -q fix/OPS-77-null-check && git commit -q --allow-empty -m 'again' >/dev/null 2>&1; git commit -q --amend --allow-empty --no-edit >/dev/null 2>&1; s=$(git log -1 --format=%s); git reset -q --hard $b; git checkout -q main; [ \"$s\" = '[OPS-77] again' ]")])
# 8
b.nt('잘못 풀고 add 까지 한 충돌을 다시 풀기',
     '`/srv/lab/ac` 에서 main 에 feature 를 병합하다 `app.conf` 에 충돌이 났는데, 동료가 파일을 **main 쪽 내용으로 통째로 덮어쓰고 `git add` 까지** 해 버렸습니다. 병합 커밋은 아직 만들지 않았습니다. 그 바람에 feature 쪽에서 바꾼 값 일부가 사라졌습니다. 다음 규칙으로 `app.conf` 를 다시 풀고 병합을 마무리하세요. `port` 는 **main 쪽 값**, `log` 는 **feature 쪽 값**을 쓰고, 그 밖에 어느 한 쪽만 바꾼 줄은 **모두 살립니다**. 충돌 표시가 남으면 안 됩니다.',
     'git 은 병합 중에 파일을 풀기 전 상태(충돌 표시가 있는 상태)를 잠시 기억합니다. checkout(또는 restore)에 그 상태로 파일을 다시 만들어 주는 옵션이 있습니다(참고 문서). 그 뒤에는 처음 충돌을 풀 때와 같습니다.',
     r"""cd /srv/lab/ac
git status
git checkout -m -- app.conf       # 또는 git restore --merge app.conf
cat app.conf                      # 충돌 표시가 다시 나타난다
printf '# network\nport=8080\n# limits\ntimeout=30\n# workers\nworkers=4\n# logging\nlog=debug\n' > app.conf
git add app.conf
git commit --no-edit
git log --oneline --graph

# add 한 뒤에도 git 이 풀기 전 상태(resolve-undo)를 기억해서 되돌릴 수 있다. git show :1:app.conf :2: :3: 로 공통 조상·우리 쪽·상대 쪽을 직접 볼 수도 있다""",
     CONF, [chk('병합 커밋이 만들어졌고 feature 가 이력에 들어 있다', 'cd /srv/lab/ac && [ "$(git rev-list --parents -n1 HEAD | wc -w)" = 3 ] && [ ! -e .git/MERGE_HEAD ] && git merge-base --is-ancestor "$(cat /srv/lab/.feat)" HEAD'),
           chk('규칙대로 풀렸다', 'cd /srv/lab/ac && git show HEAD:app.conf > /tmp/_a; [ "$(cat /tmp/_a)" = "$(' + WANT8 + ')" ] && [ "$(cat app.conf)" = "$(cat /tmp/_a)" ] && ! grep -q "^[<=>]\\{7\\}" /tmp/_a; r=$?; rm -f /tmp/_a; [ $r = 0 ]'),
           chk('작업 폴더가 깨끗하다', '[ -z "$(git -C /srv/lab/ac status --porcelain)" ]')])
# 9
b.choice('$Format:%h$ 는 언제 해시로 바뀔까', '`.gitattributes` 에 `VERSION.txt export-subst` 를 넣고 파일 안에 `$Format:%h$` 를 적어 커밋했습니다. 이 줄이 짧은 해시로 **바뀌어 보이는 곳**은?', '4번 실습에서 작업 폴더의 VERSION.txt 를 열어 보면 어떻게 보였을까요?',
         ['git archive 가 만든 압축 파일 안에서만', '커밋할 때마다 작업 폴더의 그 파일에서', '브랜치를 옮기는 checkout 때마다', 'git add 로 스테이징하는 순간 저장소에서'], 0,
         '`export-subst` 는 `git archive` 가 파일을 내보낼 때만 `$Format:...$` 를 치환합니다. 저장소에 저장된 내용과 작업 폴더의 파일은 자리표시자 그대로이고, 그래서 커밋마다 해시가 달라져도 파일이 매번 바뀐 것으로 잡히지 않습니다. commit·checkout·add 는 이 치환을 하지 않습니다.')
# 10
b.fill('성공한 자격 증명을 저장하게 하기', '토큰으로 서버에 접속이 성공했습니다. 쓴 자격 증명이 맞았다고 도우미에게 알려 저장해 두게 하려면 표준 입력에 접속 정보와 사용자 이름·비밀번호를 넣고 아래 명령을 실행합니다. 빈칸을 채우세요.', 'git credential 의 하위 명령은 값을 요청하는 것, 맞았다고 알리는 것, 틀렸다고 알리는 것 셋입니다.',
       'git credential {0}', ['approve', 'reject', 'fill', 'store', 'erase'], [0],
       '`git credential approve` 는 쓴 자격 증명이 맞았다고 도우미에게 알려 저장하게 하고(도우미는 store 를 받음), `reject` 는 틀렸다고 알려 지우게 하며, `fill` 은 값을 요청합니다. `store` 와 `erase` 는 도우미가 받는 동작의 이름이고 `git credential` 의 하위 명령은 아닙니다.')
# 11
b.order('push 로 배포하는 서버 저장소 설정 순서', 'push 하면 서버의 배포 폴더가 갱신되도록 서버 저장소를 설정하고 시험하는 순서입니다. 훅을 시험하는 push 는 훅이 완성된 뒤에, 배포 폴더 확인은 시험 push 뒤에 합니다. 올바른 순서로 놓으세요.', '저장소 폴더가 있어야 훅 파일을 둘 수 있습니다.',
        ['작업 저장소에서 서버 저장소를 remote 로 추가하고 시험 push 를 한다', 'post-receive 파일을 만들고 배포 명령을 적는다', 'git init --bare 로 서버용 저장소 폴더를 만든다', '배포 폴더에 새 내용이 풀렸는지 확인한다', '완성한 훅 파일에 실행 권한을 준다'], [2, 1, 4, 0, 3],
        '서버 저장소 폴더를 만들고, 그 hooks 폴더에 post-receive 훅을 적은 뒤 실행 권한을 줍니다. 실행 권한이 없으면 git 이 훅을 건너뜁니다. 그다음 작업 저장소에서 push 해 보고, 마지막으로 배포 폴더의 내용을 확인합니다.')

if __name__ == '__main__':
    preview(b)
