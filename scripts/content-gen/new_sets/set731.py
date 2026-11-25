import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 731: 단원 50(설정·패치·내부 구조)의 짝 실습 7. SSH 서명 커밋, 주소·포트별 http 설정(--get-urlmatch), worktree 별 설정(extensions.worktreeConfig),
# .mailmap 으로 이력은 두고 저자 집계만 합치기, init.templateDir 로 새 저장소마다 훅·무시 규칙, 충돌 중 인덱스 단계(:1:/:2:/:3:)로 세 버전 꺼내기,
# 패치 시리즈 am 도중 충돌 풀고 이어 적용, remote.pushDefault 로 가져오기·올리기 원격 나누기.
# 비교한 기존 Git 터미널 세트: 52·53·54·56·94·95·96·365·368·373·476·477·486·491·495·504·625~628·635·640·655·656·663·664·673·674·684·685·686·696·697·704·705·715·716·721·726
#  (같은 단원 짝 실습 486·655·664·684·697·715 전부, 같은 단원 퀴즈 168·180·188·192·320·323·325·326, DB 의 Git 퀴즈 전체 제목, 서로 옆에서 쓰는 set727·set732 제목).
# 새로운 점:
#  1) SSH 키로 커밋 서명하고 검증까지: gpg.format=ssh, signingkey, 허용 서명자 파일, amend 로 기존 커밋에 서명 (663 은 Signed-off-by 꼬리말뿐 암호 서명이 아님, 504 는 키 쌍 만들기·접속)
#  2) http.<주소>.* 주소별 설정과 --get-urlmatch: 포트가 다르면 따로 써야 하는 점, 프록시 우회, 인증서 검증을 한 호스트만 끄기 (188 은 includeIf·insteadOf, 684 는 config --type·pushInsteadOf, 635 는 ssh 오류 읽기)
#  3) extensions.worktreeConfig 와 config --worktree: 같은 저장소의 작업 폴더마다 다른 이메일 (172·491·663·674·704 는 worktree 추가·삭제·잠금·복구 뿐 설정은 없음, 486 includeIf 는 폴더 경로 기준)
#  4) .mailmap: 커밋은 한 글자도 고치지 않고 shortlog 집계만 사람 기준으로 합치기, 동명이인 분리 (491 shortlog -sn 은 그대로 읽기, 704 는 이력 재작성)
#  5) init.templateDir: git init·clone 으로 만드는 모든 저장소에 훅과 info/exclude 자동 배포 (491·655·664·715 는 이미 있는 저장소 한 곳에 훅 설치, 664 는 core.hooksPath 공용 폴더)
#  6) 충돌 중 인덱스 1·2·3 단계에서 공통 조상·우리·상대 버전을 파일로 뽑기, 양쪽 추가(add/add) 파일은 공통 조상이 없음 (686 은 diff3 표시 읽기·한쪽 삭제 충돌, 715 는 checkout -m, 697 은 merge-file)
#  7) 패치 시리즈(format-patch 3개)를 git am -3 으로 적용하다 둘째에서 충돌 → 풀고 am --continue 로 셋째까지 (486 은 충돌 없는 am, 664 는 apply --reject, 655 는 apply --3way, 326 퀴즈는 am --abort 정리)
#  8) remote.pushDefault: 가져오기는 원본·push 는 내 포크, 새 브랜치도 그대로 (625 는 upstream 추가와 명시적 push, 56 은 --no-track)
# 샌드박스 linux. 작업 폴더는 /srv/lab 아래.

IDENT = "git config --global user.name tester && git config --global user.email tester@example.com && git config --global init.defaultBranch main"
CLEAN = "rm -rf /srv/lab /tmp/_* ~/.gitconfig; mkdir -p /srv/lab; " + IDENT + "\n"

# 1: SSH 서명
SIGN = CLEAN + r"""mkdir -p /srv/lab/keys
ssh-keygen -q -t ed25519 -N '' -C dev -f /srv/lab/keys/dev
ssh-keygen -q -t ed25519 -N '' -C legacy -f /srv/lab/keys/legacy
git init -q /srv/lab/rel && cd /srv/lab/rel
t=$(date +%s%N); printf 'build=%s\n' "$t" > VERSION
git add . && git commit -qm 'release 1.0'
git rev-parse 'HEAD^{tree}' > /srv/lab/.tree
"""
SR = '/srv/lab/rel'
SIGNER = 'K=$(cut -d" " -f1,2 /srv/lab/keys/dev.pub); echo "tester@example.com $K" > /tmp/_as; '

# 2: 주소별 http 설정
HTTP = CLEAN + r"""git config --global http.proxy http://old-proxy.example.com:8080
git config --global http.sslVerify false
git config --global core.editor true
"""

# 3: worktree 별 설정
WT = CLEAN + r"""git init -q /srv/lab/app && cd /srv/lab/app && git commit -q --allow-empty -m init
git worktree add -q -b hotfix /srv/lab/app-hotfix
"""
WA, WH = '/srv/lab/app', '/srv/lab/app-hotfix'
WID = "git -C %s var GIT_AUTHOR_IDENT | sed 's/^[^<]*<\\([^>]*\\)>.*/\\1/'"

# 4: mailmap
MAIL = CLEAN + r"""git init -q /srv/lab/team && cd /srv/lab/team
n=0
c() { n=$((n+1)); echo "line $n" >> log.txt; git add log.txt
  GIT_AUTHOR_NAME="$1" GIT_AUTHOR_EMAIL="$2" GIT_COMMITTER_NAME="$1" GIT_COMMITTER_EMAIL="$2" git commit -qm "work $n"; }
c 'minsu kim' minsu@old.example.com
c 'Dana Park' dana.park@example.com
c 'Jin Lee' jin.lee@example.com
c 'mskim' ms.kim@example.com
c 'Jin Lee' jin.lee@partner.example.net
c 'minsu kim' minsu@old.example.com
c 'jlee' jin.lee@example.com
c 'Minsu Kim' minsu.kim@example.com
c 'ci-bot' ci@example.com
c 'mskim' ms.kim@example.com
c 'Jin Lee' jin.lee@example.com
c 'Dana Park' dana.park@example.com
c 'minsu kim' minsu@old.example.com
c 'Jin Lee' jin.lee@partner.example.net
c 'Minsu Kim' minsu.kim@example.com
c 'Jin Lee' jin.lee@example.com
git rev-parse HEAD > /srv/lab/.orig
"""
MR = '/srv/lab/team'
WANT_MAIL = r"""printf '2\tDana Park <dana.park@example.com>\n4\tJin Lee <jin.lee@example.com>\n2\tJin Lee <jin.lee@partner.example.net>\n7\tMinsu Kim <minsu.kim@example.com>\n1\tci-bot <ci@example.com>\n' | sort"""
SHORT = "o=$(cat /srv/lab/.orig); rm -rf /tmp/_c; git clone -q " + MR + " /tmp/_c >/dev/null 2>&1; git -C /tmp/_c shortlog -sne $o | sed 's/^ *//' | sort > /tmp/_sl; "

# 5: 템플릿
TPL = CLEAN + r"""mkdir -p /srv/lab/std
cat > /srv/lab/std/pre-commit <<'X'
#!/bin/sh
if git diff --cached -U0 | grep -q '^+.*DO-NOT-COMMIT'; then
  echo 'DO-NOT-COMMIT 표시가 있는 변경은 커밋할 수 없습니다' >&2
  exit 1
fi
X
chmod 644 /srv/lab/std/pre-commit
git init -q /srv/lab/old && cd /srv/lab/old && echo hi > README && git add . && git commit -qm init
md5sum /srv/lab/std/pre-commit > /srv/lab/.sum
"""

# 6: 충돌 중 인덱스 단계
STG = CLEAN + r"""git init -q /srv/lab/net && cd /srv/lab/net
t=$(date +%s%N | tail -c 7)
printf '# net-%s\nport=80\npool=5\nlog=info\n' "$t" > app.conf
git add . && git commit -qm base
git switch -qc feature
printf '# net-%s\nport=9090\npool=20\nlog=info\n' "$t" > app.conf; printf 'route=beta-%s\n' "$t" > routes.conf
git add . && git commit -qm 'feature: 포트, 풀, 라우트'
printf '# net-%s\nport=9091\npool=30\nlog=info\n' "$t" > app.conf; printf 'route=gamma-%s\n' "$t" > routes.conf
git commit -qam 'feature: 그 뒤 추가 수정'
git switch -q main
printf '# net-%s\nport=8080\npool=5\nlog=warn\n' "$t" > app.conf; printf 'route=stable-%s\n' "$t" > routes.conf
git add . && git commit -qm 'main: 포트, 로그, 라우트'
git merge feature~1 >/dev/null 2>&1 || true
md5sum app.conf routes.conf > /srv/lab/.sum
"""
NR = '/srv/lab/net'
BASEV = f'git -C {NR} show $(git -C {NR} merge-base main feature~1):app.conf'

# 7: am 시리즈
AM = CLEAN + r"""git init -q /srv/lab/_src && cd /srv/lab/_src
printf '# app\nworkers=2\nlog=info\n\n[net]\nport=80\n\n[db]\npool=5\n' > app.conf
git add . && git commit -qm base && git tag base
c() { GIT_AUTHOR_NAME="$1" GIT_AUTHOR_EMAIL="$2" GIT_AUTHOR_DATE="$3" git commit -qam "$4"; }
printf '# 변경 기록\n' > CHANGELOG.md; git add CHANGELOG.md
GIT_AUTHOR_NAME=Dana GIT_AUTHOR_EMAIL=dana@example.com GIT_AUTHOR_DATE='2026-11-02T09:00:00+0000' git commit -qm 'docs: 변경 기록 파일 추가'
sed -i 's/^workers=2/workers=8/' app.conf; c Eun eun@example.com '2026-11-03T10:30:00+0000' 'perf: 워커 수를 8로'
sed -i 's/^pool=5/pool=20/' app.conf; c Frank frank@example.com '2026-11-04T14:15:00+0000' 'perf: DB 풀을 20으로'
git format-patch -q -3 -o /srv/lab/inbox HEAD
git clone -q /srv/lab/_src /srv/lab/site 2>/dev/null && cd /srv/lab/site && git reset -q --hard base
sed -i 's/^workers=2/workers=4/; s/^log=info/log=warn/' app.conf && git commit -qam 'ops: 로컬 튜닝'
git rev-parse HEAD > /srv/lab/.local
rm -rf /srv/lab/_src
"""
AR = '/srv/lab/site'
AMLOG = f"git -C {AR} log -3 --reverse --format='%an|%ae|%at|%s'"
WANT_AM = r"""printf 'Dana|dana@example.com|%s|docs: 변경 기록 파일 추가\nEun|eun@example.com|%s|perf: 워커 수를 8로\nFrank|frank@example.com|%s|perf: DB 풀을 20으로\n' "$(date -u -d '2026-11-02 09:00:00' +%s)" "$(date -u -d '2026-11-03 10:30:00' +%s)" "$(date -u -d '2026-11-04 14:15:00' +%s)" """

# 8: pushDefault
PUSH = CLEAN + r"""git init -q --bare /srv/lab/upstream.git; git init -q --bare /srv/lab/fork.git
git clone -q /srv/lab/upstream.git /srv/lab/work 2>/dev/null; cd /srv/lab/work
echo a > a.txt && git add . && git commit -qm base && git push -q origin main 2>/dev/null
git switch -qc feature origin/main && echo b > b.txt && git add . && git commit -qm 'feat: 새 기능'
"""
PW = '/srv/lab/work'

b = SetBuilder(731, 'Git 설정·패치·내부 구조 손연습 7: SSH 서명, 주소별 http 설정, 작업 폴더별 설정, .mailmap, 템플릿 폴더, 충돌 중 세 버전 꺼내기, 충돌 나는 패치 시리즈, push 원격 나누기',
               'SSH 키로 커밋에 서명하고 검증까지 해 보고, 접속 주소와 포트마다 다른 프록시·인증서 설정을 걸고, 같은 저장소의 작업 폴더마다 다른 이메일을 쓰게 합니다. 이력은 건드리지 않고 .mailmap 으로 저자 집계만 합치고, 템플릿 폴더로 새 저장소마다 훅을 자동으로 넣고, 충돌이 난 채로 공통 조상·우리 쪽·상대 쪽 버전을 파일로 꺼내고, 충돌이 나는 패치 시리즈를 풀며 끝까지 적용하고, 가져오기는 원본에서 올리기는 내 포크로 나누어 설정해 봅니다.',
               'linux', 'Git', 50, 90, '🔏',
               [{"title": "git commit 문서 (서명 옵션)", "url": "https://git-scm.com/docs/git-commit"}, {"title": "git config 문서", "url": "https://git-scm.com/docs/git-config"}, {"title": "git worktree 문서", "url": "https://git-scm.com/docs/git-worktree"}, {"title": "gitmailmap 문서", "url": "https://git-scm.com/docs/gitmailmap"}, {"title": "git init 문서 (TEMPLATE DIRECTORY)", "url": "https://git-scm.com/docs/git-init"}, {"title": "git merge 문서 (HOW CONFLICTS ARE PRESENTED)", "url": "https://git-scm.com/docs/git-merge"}, {"title": "git am 문서", "url": "https://git-scm.com/docs/git-am"}, {"title": "git push 문서", "url": "https://git-scm.com/docs/git-push"}], 731)

# 1
b.nt('릴리스 커밋에 SSH 키로 서명하고 검증되게 하기',
     f'`{SR}` 의 맨 위 커밋 `release 1.0` 은 서명이 없는 커밋입니다. 회사 규칙에 따라 **`/srv/lab/keys/dev` 키(비공개 키 파일)로 서명**해야 합니다. GPG 는 쓰지 않고 SSH 키로 합니다. 다음을 모두 만족시키세요. (1) 이 커밋을 **제목과 내용은 그대로** 서명된 커밋으로 바꾼다(커밋을 새로 하나 더 만들지 않는다). (2) 이 저장소에서 `git verify-commit HEAD` 가 **추가 옵션 없이** 성공한다(검증에 쓸 목록 파일은 직접 만듭니다. 서명자 이메일은 `tester@example.com`). (3) 앞으로 이 저장소에서 `git commit` 을 하면 **따로 옵션을 주지 않아도 자동으로 서명**된다. 같은 폴더의 `legacy` 키는 쓰지 않습니다.',
     'git 은 서명할 때 쓸 프로그램의 종류를 설정으로 정하고, 서명 키도 설정으로 정합니다. 검증하려면 "이 키는 믿는다"는 목록 파일이 필요하고 그 위치도 설정으로 알려 줍니다. ssh-keygen 의 allowed signers 형식은 `주체 키종류 공개키` 한 줄입니다(참고 문서).',
     f"""cd {SR}
git config gpg.format ssh
git config user.signingkey /srv/lab/keys/dev
echo "tester@example.com $(cut -d' ' -f1,2 /srv/lab/keys/dev.pub)" > /srv/lab/allowed_signers
git config gpg.ssh.allowedSignersFile /srv/lab/allowed_signers
git config commit.gpgsign true
git commit -q --amend --no-edit
git verify-commit HEAD
git log -1 --show-signature

# user.signingkey 에는 비공개 키 파일 경로를 쓴다(공개키 경로를 쓰면 ssh-agent 가 필요하다). amend 에 -S 를 붙여도 같고, commit.gpgsign 이 켜져 있으면 amend 도 자동으로 서명한다""",
     SIGN, [chk('마지막 커밋이 dev 키 서명으로 검증된다', SIGNER + f'git -C {SR} -c gpg.format=ssh -c gpg.ssh.allowedSignersFile=/tmp/_as verify-commit HEAD > /tmp/_v 2>&1; r=$?; rm -f /tmp/_as /tmp/_v; [ $r = 0 ]'),
            chk('제목과 내용은 그대로이고 커밋은 하나뿐이다', f'cd {SR} && [ "$(git log -1 --format=%s)" = "release 1.0" ] && [ "$(git rev-parse HEAD^{{tree}})" = "$(cat /srv/lab/.tree)" ] && [ "$(git rev-list --count HEAD)" = 1 ]'),
            chk('추가 옵션 없이 검증 명령이 성공한다', f'cd {SR} && git verify-commit HEAD > /tmp/_v 2>&1; r=$?; rm -f /tmp/_v; [ $r = 0 ]'),
            chk('새 커밋도 옵션 없이 자동으로 서명된다', SIGNER + f'rm -rf /tmp/_c; cp -a {SR} /tmp/_c && cd /tmp/_c && git commit -q --allow-empty -m probe >/dev/null 2>&1; git -c gpg.format=ssh -c gpg.ssh.allowedSignersFile=/tmp/_as verify-commit HEAD > /tmp/_v 2>&1; r=$?; cd /; rm -rf /tmp/_c /tmp/_as /tmp/_v; [ $r = 0 ]')])
# 2
b.nt('사내 서버는 프록시 없이, 그 밖은 새 프록시로, 인증서 검증은 시험 서버만 끄기',
     '이 컴퓨터의 git 전역 설정에는 낡은 프록시 `http://old-proxy.example.com:8080` 이 있고, 인증서 검증도 모든 곳에서 꺼져 있습니다(임시로 껐던 것). 다음처럼 **전역 설정**을 정리하세요. (1) 기본 프록시는 `http://proxy.example.com:3128` 로 바꾼다. (2) `https://git.corp.example.com` 과 `https://wiki.corp.example.com` 은 프록시를 **거치지 않는다**. 두 서버 모두 기본 포트(443)와 **8443 포트** 둘 다에서 접속합니다. 같은 `corp.example.com` 아래의 다른 호스트(예: `ci.corp.example.com`)는 기본 프록시를 씁니다. (3) 인증서 검증은 **`https://test.example.com` 에서만** 끄고 나머지 모든 곳에서는 켠다.',
     'git config 에는 접속 주소별로 값을 따로 정해 두는 형태의 키가 있습니다(문서 git config 의 http.<url>.* 설명). 어떤 주소에 어떤 값이 적용되는지는 값을 묻는 옵션 중 주소를 받는 것으로 직접 확인할 수 있습니다.',
     r"""git config --global http.proxy http://proxy.example.com:3128
for h in git wiki; do
  git config --global "http.https://$h.corp.example.com/.proxy" ""
  git config --global "http.https://$h.corp.example.com:8443/.proxy" ""
done
git config --global --unset http.sslVerify
git config --global 'http.https://test.example.com/.sslVerify' false
git config --get-urlmatch http.proxy https://git.corp.example.com:8443/x.git
git config --get-urlmatch http.sslVerify https://test.example.com/a

# 설정 주소에 포트를 쓰지 않으면 기본 포트에만 맞는다. 값이 빈 프록시는 '프록시 없음'이다""",
     HTTP, [chk('사내 두 서버는 두 포트 모두 프록시를 거치지 않는다', 'for u in https://git.corp.example.com/team/app.git https://git.corp.example.com:8443/x.git https://wiki.corp.example.com/a https://wiki.corp.example.com:8443/b; do v=$(git config --get-urlmatch http.proxy "$u"); [ $? = 0 ] && [ -z "$v" ] || exit 1; done'),
            chk('그 밖의 주소는 새 기본 프록시를 쓴다', 'for u in https://ci.corp.example.com/x https://github.example.org/a https://example.com/ https://wiki.corp.example.com.example.net/z; do v=$(git config --get-urlmatch http.proxy "$u"); [ "$v" = http://proxy.example.com:3128 ] || exit 1; done'),
            chk('인증서 검증은 시험 서버에서만 꺼져 있다', 'v=$(git config --type=bool --get-urlmatch http.sslVerify https://test.example.com/a/b.git); [ "$v" = false ] || exit 1; for u in https://example.com/ https://git.corp.example.com/x https://api.example.com/ https://test.example.com.example.net/; do v=$(git config --type=bool --get-urlmatch http.sslVerify "$u"); [ "$v" = false ] && exit 1; done; exit 0')])
# 3
b.nt('같은 저장소의 작업 폴더마다 다른 이메일로 커밋하기',
     f'`{WA}` 저장소에는 작업 폴더가 둘 있습니다. 본 폴더 `{WA}`(main 브랜치)와 긴급 수정용으로 따로 연결한 `{WH}`(hotfix 브랜치)입니다. 개발 일은 `dev@example.com`, 긴급 수정은 운영팀 주소 `ops@example.com` 으로 커밋 작성자 이메일이 남아야 합니다. **작업 폴더마다 다른 이메일**이 적용되게 설정하세요. 두 폴더가 서로의 설정을 덮어쓰면 안 되고, 앞으로 이 저장소에 새로 연결하는 작업 폴더나 다른 저장소는 기존처럼 전역 이메일을 써야 합니다. 브랜치 이름이 아니라 **작업 폴더**에 따라 정해져야 합니다.',
     '저장소 설정 파일은 모든 작업 폴더가 함께 읽습니다. 작업 폴더마다 따로 읽는 설정 파일을 쓰게 하려면 저장소에서 먼저 켜 둘 것이 있고, git config 에도 그 범위를 가리키는 옵션이 있습니다(문서 git worktree 의 CONFIGURATION FILE).',
     f"""cd {WA}
git config extensions.worktreeConfig true
git config --worktree user.email dev@example.com
git -C {WH} config --worktree user.email ops@example.com
git -C {WA} var GIT_AUTHOR_IDENT
git -C {WH} var GIT_AUTHOR_IDENT

# 확장을 켜지 않고 --worktree 를 쓰면 작업 폴더가 둘 이상일 때 git 이 거부한다. --local 로 쓰면 모든 작업 폴더에 같이 적용된다""",
     WT, [chk('본 폴더에서는 개발용 이메일, 긴급 수정 폴더에서는 운영팀 이메일이 쓰인다', f'[ "$({WID % WA})" = dev@example.com ] && [ "$({WID % WH})" = ops@example.com ]'),
          chk('긴급 수정 폴더가 다른 브랜치로 옮겨 가도 이메일은 따라온다', f'git -C {WH} switch -q --detach >/dev/null 2>&1; e=$({WID % WH}); git -C {WH} switch -q hotfix >/dev/null 2>&1; [ "$e" = ops@example.com ]'),
          chk('저장소 공통 설정에는 이메일이 적혀 있지 않다', f'! git -C {WA} config --local --get user.email >/dev/null 2>&1'),
          chk('새로 연결한 작업 폴더는 전역 이메일을 쓴다', f'git -C {WA} worktree add -q --detach /srv/lab/_t3 >/dev/null 2>&1; e=$(git -C /srv/lab/_t3 var GIT_AUTHOR_IDENT | sed \'s/^[^<]*<\\([^>]*\\)>.*/\\1/\'); git -C {WA} worktree remove --force /srv/lab/_t3 >/dev/null 2>&1; rm -rf /srv/lab/_t3; [ "$e" = tester@example.com ]')])
# 4
b.nt('이력은 그대로 두고 저자 집계만 사람 기준으로 합치기',
     f'`{MR}` 의 이력에는 같은 사람이 이름·이메일을 바꿔 가며 남긴 커밋이 섞여 있어, `git shortlog -sne` 가 한 사람을 여러 줄로 보여 줍니다. 다음 기준으로 집계가 합쳐져 보이게 하세요. **Minsu Kim** 은 `minsu@old.example.com`, `ms.kim@example.com`, `minsu.kim@example.com` 세 이메일을 썼고 올바른 표기는 `Minsu Kim <minsu.kim@example.com>` 입니다. **Jin Lee** 는 `jin.lee@example.com` 에서 이름을 `jlee` 로 남긴 커밋이 있고 올바른 표기는 `Jin Lee <jin.lee@example.com>` 입니다. `jin.lee@partner.example.net` 의 `Jin Lee` 는 협력사의 **다른 사람**이니 합치면 안 됩니다. 이미 있는 커밋은 **한 글자도 고치거나 해시를 바꾸면 안 되고**, 설정은 저장소에 커밋해서 이 저장소를 복제한 사람도 같은 집계를 보게 합니다.',
     '저장소 맨 위 폴더에 두는 특별한 이름의 파일이 있습니다. 한 줄에 "올바른 이름과 이메일", 그 뒤에 "바꿀 이메일"을 적습니다. 이름만 고칠 때와 이메일까지 고칠 때 줄 모양이 다릅니다(참고 문서).',
     f"""cd {MR}
cat > .mailmap <<'X'
Minsu Kim <minsu.kim@example.com> <minsu@old.example.com>
Minsu Kim <minsu.kim@example.com> <ms.kim@example.com>
Jin Lee <jin.lee@example.com>
X
git add .mailmap && git commit -qm 'chore: .mailmap 추가'
git shortlog -sne HEAD

# 이름만 틀린 경우는 '올바른이름 <이메일>' 한 줄로, 이메일이 다른 경우는 '올바른이름 <올바른이메일> <옛이메일>' 로 쓴다. 이력은 그대로이고 출력할 때만 바뀐다""",
     MAIL, [chk('.mailmap 이 저장소에 커밋돼 있다', f'cd {MR} && git ls-files --error-unmatch .mailmap >/dev/null 2>&1 && git diff HEAD --quiet -- .mailmap'),
            chk('이미 있던 커밋은 그대로다', f'cd {MR} && git merge-base --is-ancestor "$(cat /srv/lab/.orig)" HEAD'),
            chk('복제해 보면 같은 사람이 한 줄로 합쳐져 있다', SHORT + f'{WANT_MAIL} > /tmp/_want; cmp -s /tmp/_sl /tmp/_want; r=$?; rm -rf /tmp/_c /tmp/_sl /tmp/_want; [ $r = 0 ]'),
            chk('협력사의 동명이인은 따로 센다', SHORT + 'grep -q "^2.Jin Lee <jin.lee@partner.example.net>$" /tmp/_sl; r=$?; rm -rf /tmp/_c /tmp/_sl; [ $r = 0 ]')])
# 5
b.nt('새로 만드는 모든 저장소에 훅과 무시 규칙이 자동으로 들어가게 하기',
     '회사 표준 훅 `/srv/lab/std/pre-commit` 이 있습니다(`DO-NOT-COMMIT` 라는 글자가 새로 들어간 변경은 커밋을 막는 훅이고, 실행 권한은 아직 없습니다). 앞으로 이 계정에서 `git init` 이나 `git clone` 으로 **새로 만드는 모든 저장소**에 (a) 이 훅이 **실행 가능한 상태**로 들어 있고 (b) 편집기 임시 파일 `*.swp` 와 개인 설정 `.env.local` 이 **기본으로 무시**되도록 하세요(무시 규칙은 저장소에 커밋되는 `.gitignore` 가 아니라 저장소 안쪽의 개인용 파일로). 이 템플릿 폴더는 `/srv/lab/git-template` 로 만듭니다. 표준 훅 원본 파일은 고치지 않고, 이미 있는 저장소 `/srv/lab/old` 는 그대로 둡니다.',
     'git init 은 저장소의 .git 안쪽을 만들 때 "템플릿 폴더"의 내용을 복사합니다. 복사되는 폴더 구조는 .git 안쪽의 구조와 같습니다. 템플릿 폴더의 위치는 설정으로 정하고, 복사 과정에서 파일 권한이 유지되는지도 확인하세요(문서 git init 의 TEMPLATE DIRECTORY).',
     r"""mkdir -p /srv/lab/git-template/hooks /srv/lab/git-template/info
cp /srv/lab/std/pre-commit /srv/lab/git-template/hooks/pre-commit
chmod +x /srv/lab/git-template/hooks/pre-commit
printf '*.swp\n.env.local\n' > /srv/lab/git-template/info/exclude
git config --global init.templateDir /srv/lab/git-template
git init /srv/lab/try && ls -l /srv/lab/try/.git/hooks/pre-commit /srv/lab/try/.git/info/exclude

# 템플릿 폴더 안에서 hooks/·info/ 의 위치가 .git 안과 같아야 한다. 훅은 템플릿에서 실행 권한을 줘야 복사된 훅도 실행된다""",
     TPL, [chk('git init 으로 만든 저장소에 실행 가능한 훅이 들어 있다', 'rm -rf /srv/lab/_n1; git init -q /srv/lab/_n1 >/dev/null 2>&1; [ -x /srv/lab/_n1/.git/hooks/pre-commit ]'),
           chk('그 훅이 실제로 나쁜 변경은 막고 보통 변경은 통과시킨다', 'rm -rf /srv/lab/_n1; git init -q /srv/lab/_n1 >/dev/null 2>&1; cd /srv/lab/_n1 && echo ok > a.txt && git add a.txt && git commit -qm a >/dev/null 2>&1 || exit 1; echo "x DO-NOT-COMMIT" > b.txt; git add b.txt; git commit -qm b >/dev/null 2>&1 && exit 1; exit 0'),
           chk('개인 파일은 무시되고 보통 파일은 무시되지 않는다', 'rm -rf /srv/lab/_n1; git init -q /srv/lab/_n1 >/dev/null 2>&1; cd /srv/lab/_n1 && git check-ignore -q notes.swp && git check-ignore -q .env.local && ! git check-ignore -q main.c && [ ! -e .gitignore ]'),
           chk('복제한 저장소에도 훅이 들어 있다', 'rm -rf /srv/lab/_n2; git clone -q /srv/lab/old /srv/lab/_n2 >/dev/null 2>&1; [ -x /srv/lab/_n2/.git/hooks/pre-commit ]'),
           chk('템플릿은 지정한 폴더에 있고 표준 훅 원본은 그대로다', '[ -x /srv/lab/git-template/hooks/pre-commit ] && [ ! -x /srv/lab/std/pre-commit ] && md5sum -c /srv/lab/.sum >/dev/null 2>&1')])
# 6
b.nt('충돌 난 채로 공통 조상·우리 쪽·상대 쪽 버전을 파일로 뽑기',
     f'`{NR}` 에서 main 에 feature 를 병합하다가 `app.conf` 와 `routes.conf` 에 충돌이 났습니다. 이 충돌을 **풀지도 중단하지도 말고**, 세 버전을 비교 도구에 넣을 수 있게 파일로 뽑아 두세요. `/srv/lab/out/` 아래(폴더가 없으면 만듭니다)에 다음 네 파일을 만듭니다. `app.base.conf`(`app.conf` 의 공통 조상 버전), `app.ours.conf`(지금 main 쪽 버전), `app.theirs.conf`(이번 병합에 들어오는 상대 쪽 버전), `routes.theirs.conf`(`routes.conf` 의 상대 쪽 버전). 충돌 표시가 들어 있는 작업 폴더의 파일은 그대로 둡니다. 주의: feature 브랜치는 병합을 시작한 뒤에도 한 커밋 더 앞서 있지만, 뽑아야 하는 것은 **이번 병합에 실제로 들어오는 쪽**의 버전입니다.',
     '병합이 충돌로 멈추면 git 은 충돌한 파일의 서로 다른 버전을 인덱스에 번호를 붙여 따로 보관합니다(문서 git merge 의 "HOW CONFLICTS ARE PRESENTED" 뒤쪽, 또는 git ls-files 의 --unmerged). 그 버전을 어떻게 가리키는지 찾아보세요.',
     f"""cd {NR}
git ls-files -u
mkdir -p /srv/lab/out
git show :1:app.conf > /srv/lab/out/app.base.conf
git show :2:app.conf > /srv/lab/out/app.ours.conf
git show :3:app.conf > /srv/lab/out/app.theirs.conf
git show :3:routes.conf > /srv/lab/out/routes.theirs.conf

# 양쪽에서 새로 만든 routes.conf 는 공통 조상이 없어서 1번 단계가 없다""",
     STG, [chk('app.conf 의 세 버전이 정확히 뽑혀 있다', f'cd {NR} && o=/srv/lab/out; {BASEV} > /tmp/_b && git show main:app.conf > /tmp/_o && git show feature~1:app.conf > /tmp/_t && cmp -s /tmp/_b $o/app.base.conf && cmp -s /tmp/_o $o/app.ours.conf && cmp -s /tmp/_t $o/app.theirs.conf; r=$?; rm -f /tmp/_b /tmp/_o /tmp/_t; [ $r = 0 ]'),
           chk('routes.conf 의 상대 쪽 버전이 정확히 뽑혀 있다', f'cd {NR} && git show feature~1:routes.conf > /tmp/_t && cmp -s /tmp/_t /srv/lab/out/routes.theirs.conf; r=$?; rm -f /tmp/_t; [ $r = 0 ]'),
           chk('병합은 충돌 상태 그대로 남아 있고 작업 폴더 파일도 그대로다', f'cd {NR} && [ -e .git/MERGE_HEAD ] && [ "$(git ls-files -u | wc -l)" -ge 4 ] && md5sum -c /srv/lab/.sum >/dev/null 2>&1')])
# 7
b.nt('충돌이 나는 패치 시리즈를 끝까지 적용하기',
     f'동료들이 보낸 패치 세 개가 `/srv/lab/inbox/` 에 있습니다(파일 이름 순서대로 적용). `{AR}` 의 main 브랜치에 이 패치들을 **작성자·제목·작성 시각이 그대로 남게** 커밋으로 가져오세요. 둘째 패치는 우리가 로컬에서 먼저 바꾼 줄(`workers`, `log`)과 겹쳐 충돌이 납니다. 충돌 줄은 `workers` 는 **패치가 정한 값**을, `log` 는 **우리 쪽(로컬) 값**을 쓰고, 셋째 패치까지 모두 적용해 마칩니다. 맨 아래 로컬 커밋 `ops: 로컬 튜닝` 은 그대로 둡니다.',
     '여러 패치를 커밋으로 받는 명령은 맞지 않는 패치에서 멈춥니다. 어긋난 곳을 3-way 로 합쳐 충돌 표시를 남기게 하는 옵션이 있고, 풀어서 스테이징한 뒤에는 멈춘 작업을 이어가는 옵션이 있습니다(문서 git am).',
     f"""cd {AR}
git am -3 /srv/lab/inbox/*.patch
git status --short
# app.conf 의 충돌 표시를 지우고 workers=8, log=warn 으로 고친다
printf '# app\\nworkers=8\\nlog=warn\\n\\n[net]\\nport=80\\n\\n[db]\\npool=5\\n' > app.conf
git add app.conf
git am --continue
git log --format='%an %s' -4

# am 에 -3 이 없으면 맞지 않는 패치에서 그냥 실패하고 표시가 남지 않는다. 이어가는 대신 커밋을 직접 하면 패치의 작성자·시각이 사라진다""",
     AM, [chk('패치 세 개가 작성자·이메일·작성 시각·제목 그대로 커밋돼 있다', f'{AMLOG} > /tmp/_got; {WANT_AM} > /tmp/_want; cmp -s /tmp/_got /tmp/_want; r=$?; rm -f /tmp/_got /tmp/_want; [ $r = 0 ]'),
          chk('로컬 커밋은 그대로 맨 아래에 남아 있다', f'[ "$(git -C {AR} rev-parse HEAD~3)" = "$(cat /srv/lab/.local)" ]'),
          chk('설정 파일은 규칙대로 풀렸고 충돌 표시가 없다', f'cd {AR} && [ "$(cat app.conf)" = "$(printf "# app\\nworkers=8\\nlog=warn\\n\\n[net]\\nport=80\\n\\n[db]\\npool=20")" ] && [ -e CHANGELOG.md ] && [ "$(git show HEAD:app.conf)" = "$(cat app.conf)" ]'),
          chk('패치 적용 작업이 끝나 있고 작업 폴더가 깨끗하다', f'cd {AR} && [ ! -d .git/rebase-apply ] && [ -z "$(git status --porcelain)" ]')])
# 8
b.nt('가져오기는 원본에서, 올리기는 내 포크로 나눠 설정하기',
     f'`{PW}` 의 `origin` 은 회사 원본 저장소(`/srv/lab/upstream.git`)이고 쓰기 권한이 없다고 가정합니다. 내 포크는 `/srv/lab/fork.git` 입니다. 현재 `feature` 브랜치에 커밋이 하나 있고 이 브랜치는 `origin/main` 을 따라갑니다(**따라가는 대상은 바꾸지 않습니다**). 설정을 고쳐서 **가져오기(fetch·pull)는 계속 원본**에서 하고, 브랜치 이름을 따로 쓰지 않은 그냥 `git push` 는 **항상 내 포크**로 가게 하세요. 지금 `feature` 브랜치도 그 `git push` 로 포크에 올립니다. 앞으로 `origin/main` 에서 새로 딴 다른 브랜치도 마찬가지여야 하고, 원본에는 아무것도 올라가면 안 됩니다.',
     '내 포크를 원격으로 하나 더 추가해야 합니다. 그 뒤 올리기 대상으로 삼을 원격은 브랜치별 설정과 저장소 전체 설정 두 가지 길이 있는데, 새 브랜치에도 적용되려면 어느 쪽이어야 할지 생각해 보세요(문서 git config 의 remote.pushDefault).',
     f"""cd {PW}
git remote add mine /srv/lab/fork.git
git config remote.pushDefault mine
git push
git rev-parse --abbrev-ref feature@{{u}}
git -C /srv/lab/fork.git branch

# remote.pushDefault 는 올리기 원격만 바꾸고 따라가는 브랜치(upstream)는 그대로 둔다. git push -u mine feature 로 하면 feature 의 따라가는 대상이 포크로 바뀌어 조건에 어긋난다""",
     PUSH, [chk('포크에 feature 브랜치가 올라가 있다', f'[ "$(git -C /srv/lab/fork.git rev-parse -q --verify refs/heads/feature)" = "$(git -C {PW} rev-parse feature)" ]'),
            chk('원본에는 아무것도 올라가지 않았고 feature 가 따라가는 대상도 그대로다', f'[ "$(git -C /srv/lab/upstream.git for-each-ref --format="%(refname)" | tr "\\n" " ")" = "refs/heads/main " ] && [ "$(git -C {PW} rev-parse --abbrev-ref feature@{{u}})" = origin/main ]'),
            chk('새로 딴 브랜치도 그냥 push 하면 포크로만 간다', f't=zz$(date +%s%N); rm -rf /srv/lab/_c; cp -a {PW} /srv/lab/_c && cd /srv/lab/_c && git switch -q -c $t origin/main && git commit -q --allow-empty -m probe && timeout 10 git push -q >/dev/null 2>&1; a=$(git -C /srv/lab/fork.git rev-parse -q --verify refs/heads/$t); u=$(git -C /srv/lab/upstream.git rev-parse -q --verify refs/heads/$t); h=$(git rev-parse HEAD); git -C /srv/lab/fork.git update-ref -d refs/heads/$t; git -C /srv/lab/upstream.git update-ref -d refs/heads/$t; cd /; rm -rf /srv/lab/_c; [ "$a" = "$h" ] && [ -z "$u" ]')])
# 9
b.choice('허용 서명자 목록의 첫 칸은 무엇과 비교될까', '`gpg.ssh.allowedSignersFile` 에 `ana@example.com ssh-ed25519 AAAA…` 한 줄만 있습니다. 커밋은 그 키로 서명됐지만 커밋의 작성자·커미터 이메일은 `bob@example.com` 입니다. 이 샌드박스의 git(2.34)에서 `git verify-commit` 은 어떻게 될까요?', '커밋의 이메일이 바뀌어도 서명은 그대로입니다. git 이 목록을 어떻게 이용하는지 생각해 보세요.',
         ['통과한다. 목록에서 서명 키만 찾아 보고 첫 칸 이메일은 비교하지 않는다', '실패한다. 커밋 작성자의 이메일이 목록의 첫 칸에 적혀 있지 않기 때문이다', '실패한다. 서명한 키와 작성자가 같은 사람이어야 한다', '실패한다. 커미터와 작성자의 이메일이 서로 달라 서명이 깨지기 때문이다'], 0,
         '2.34 의 git 은 `ssh-keygen -Y find-principals` 로 서명 키에 해당하는 줄을 목록에서 찾고, 그 줄의 첫 칸(주체)으로 서명을 검증합니다. 첫 칸이 커밋의 작성자·커미터 이메일과 같은지는 보지 않으므로 통과하고, 출력에 `ana@example.com` 의 서명이라고 나옵니다. 목록에 키가 없으면 "No principal matched" 로 실패하고, 목록 파일 설정 자체가 없으면 설정하라는 오류로 멈춥니다. 그래서 이 방식은 키가 믿을 만한지만 보증하고 "작성자가 누구인가"는 보증하지 않습니다.')
# 10
b.fill('양쪽이 새로 만든 파일에서 없는 단계', '병합이 충돌로 멈췄고, `routes.conf` 는 main 과 feature 가 **각자 처음 만든** 파일이라 충돌했습니다. 이 파일의 인덱스 단계 중 **존재하지 않아** `git show :{0}:routes.conf` 가 오류를 내는 번호를 채우세요.', '충돌한 파일에는 단계가 번호 순서대로 담기는데, 이 파일에는 어느 쪽의 기록이 없을지 생각해 보세요.',
       'git show :{0}:routes.conf', ['1', '2', '3'], [0],
       '충돌한 파일의 인덱스 단계는 1(공통 조상), 2(우리 쪽), 3(상대 쪽)입니다. 양쪽이 처음 만든 파일은 기준이 될 공통 조상이 없어 1 단계가 비어 있고, `git show :1:routes.conf` 는 "exists on disk, but not in the index" 류의 오류로 실패합니다. `git ls-files -u routes.conf` 로 보면 2 와 3 만 나옵니다.')
# 11
b.order('패치 시리즈를 am 으로 적용하다 충돌을 푸는 순서', '패치 여러 개를 적용하다 중간 패치에서 충돌이 났을 때 풀고 끝까지 마치는 순서입니다. 충돌한 파일 이름을 알아낸 뒤에 파일을 고치고, 모든 적용이 끝난 뒤에 결과 기록을 확인합니다. 올바른 순서로 놓으세요.', '충돌 표시를 지우기 전에 어느 파일인지 알아야 합니다.',
        ['풀어서 고친 파일을 스테이징한다', '패치 파일들을 3-way 합치기 옵션과 함께 적용하기 시작한다', '충돌 표시를 지우고 원하는 내용으로 파일을 고친다', '로그에서 작성자와 제목이 패치 그대로인지 확인한다', '멈춘 적용 작업을 이어서 진행한다', '상태를 보고 충돌한 파일이 무엇인지 알아낸다'], [1, 5, 2, 0, 4, 3],
        '적용을 시작하면 충돌한 패치에서 멈춥니다. 상태로 충돌 파일을 확인하고, 표시를 지워 원하는 내용으로 고친 뒤 스테이징하고, 이어가기를 실행하면 남은 패치가 마저 적용됩니다. 마지막에 로그로 작성자·제목이 보존됐는지 봅니다. 스테이징 없이 이어가면 아직 충돌 상태라며 거부됩니다.')

if __name__ == '__main__':
    preview(b)
