import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 697: 단원 50(설정·패치·내부 구조)의 짝 실습 5. 커밋 해시 재현, clean 필터로 비밀 가리기, diff --no-index 패치, ls-remote, 꼬리말 읽기,
# tag --contains, merge-file 3-way, GIT_DIR/GIT_WORK_TREE 분리(dotfiles).
# 비교한 기존 Git 터미널 세트: 52·53·54·56·94·95·96·365·368·373·476·477·486·491·495·504·625~628·635·640·655·656·663·664·673·674·684·685·686
#  (그리고 같은 단원의 퀴즈 168·180·188·192·320·323·325·326, 형제 세트 696 은 다른 단원이라 겹침 없음).
# 새로운 점:
#  1) 작성자·커미터·두 시각을 환경 변수로 정해 같은 커밋 해시를 재현 (673 은 날짜로 거르기, 655 plumbing 은 해시 계산 아님)
#  2) clean 필터: 커밋되는 내용에서만 비밀 값을 가리고 작업 폴더에는 남김 (655 .gitattributes 는 eol 정규화, 684 는 diff·merge 드라이버)
#  3) git diff --no-index 로 저장소가 아닌 두 폴더의 패치를 만들어 -p 접두로 세 번째 폴더에 적용 (486 의 format-patch·apply 는 저장소 안)
#  4) ls-remote: 받지 않고 원격 기본 브랜치(--symref)와 주석 태그가 가리키는 커밋(^{}) 읽기 (원격 확인은 54·625 의 remote -v·fetch 뿐)
#  5) 꼬리말(trailers) 형식 읽기: 본문 속 비슷한 줄과 다른 키를 걸러 Ticket 값만 모으기 (491 shortlog·365 log 필터와 다름)
#  6) tag --contains 로 수정이 포함된 릴리스 태그만 찾기 (373 은 -S, 491 은 describe 로 가까운 태그, 684 replace 는 이력 가리기)
#  7) git merge-file 로 저장소 밖 설정 파일 3-way 병합, 충돌 줄은 내 값 (655 apply --3way 는 패치, 477 은 저장소 병합)
#  8) --git-dir + --work-tree 분리: 홈 폴더 안에 .git 을 만들지 않고 설정 파일만 추적하는 bare 저장소 (664 은 --git-dir 를 읽기에만 사용)
# 참고: 3번은 site 전용 파일(local.ini)을 남기게 해 통째 교체를 막았지만, 덮어쓰는 cp -a 로 파일별 복사하는 우회는 남아 있다.
# 샌드박스 linux. 작업 폴더는 /srv/lab 아래.

IDENT = "git config --global user.name tester && git config --global user.email tester@example.com && git config --global init.defaultBranch main"
CLEAN = "rm -rf /srv/lab /tmp/_* ~/.gitconfig; mkdir -p /srv/lab; " + IDENT + "\n"

# 1: 해시 재현
G1 = 'git -C /srv/lab/replica'
REPL = CLEAN + r"""git init -q /srv/lab/replica
git init -q /srv/lab/_t && cd /srv/lab/_t
echo 'hello etude' > hello.txt && git add hello.txt
GIT_AUTHOR_NAME='Kim Dev' GIT_AUTHOR_EMAIL=kim@example.com GIT_AUTHOR_DATE='2024-03-05T09:00:00+0900' GIT_COMMITTER_NAME='Kim Dev' GIT_COMMITTER_EMAIL=kim@example.com GIT_COMMITTER_DATE='2024-03-05T09:00:00+0900' git commit -q -m 'initial import'
git rev-parse HEAD > /srv/lab/want.sha
cd /srv/lab && rm -rf /srv/lab/_t
"""

# 2: clean 필터
G2 = 'git -C /srv/lab/svc'
FILTER = CLEAN + r"""git init -q /srv/lab/svc && cd /srv/lab/svc
printf 'port=8080\napi_key=sk-test-98f3a1\nlog=info\n' > app.conf
printf 'real\n' > /srv/lab/_marker
"""

# 3: no-index 패치
NOIDX = CLEAN + r"""cd /srv/lab && mkdir -p rel-1.0/conf rel-1.0/bin
printf 'port=8080\nmode=prod\nlog=info\n' > rel-1.0/conf/app.ini
printf '#!/bin/sh\necho start v1.0\n' > rel-1.0/bin/run.sh
printf 'to be removed\n' > rel-1.0/legacy.txt
printf 'thanks\n' > rel-1.0/README
cp -r rel-1.0 rel-1.1 && cp -r rel-1.0 site
printf 'port=9090\nmode=prod\nlog=warn\n' > rel-1.1/conf/app.ini
printf '#!/bin/sh\necho start v1.1\n' > rel-1.1/bin/run.sh
rm rel-1.1/legacy.txt
printf 'max=100\n' > rel-1.1/conf/limits.ini
find rel-1.0 rel-1.1 -type f | sort | xargs md5sum > /srv/lab/.sums
printf 'host=a1\n' > site/conf/local.ini
"""

# 4: ls-remote
REMOTE = CLEAN + r"""git init -q -b trunk /srv/lab/_w && cd /srv/lab/_w
echo 1 > a.txt && git add . && git commit -qm 'c1'
git tag v2.0-rc1
echo 2 >> a.txt && git commit -qam 'c2'
git switch -qc dev && echo 3 >> a.txt && git commit -qam 'dev 작업'
git switch -q trunk && echo 4 >> a.txt && git commit -qam 'c4'
git tag -a v2.0 -m 'release 2.0'
cd /srv/lab && git clone -q --bare /srv/lab/_w /srv/lab/remote.git && rm -rf /srv/lab/_w
"""

# 5: 꼬리말
G5 = 'git -C /srv/lab/ops'
TRAILERS = CLEAN + r"""git init -q /srv/lab/ops && cd /srv/lab/ops
git commit -q --allow-empty -F - <<'EOF'
로그 회전 주기 조정

보관 기간을 14일에서 7일로 줄였습니다.

Ticket: OPS-1101
EOF
git commit -q --allow-empty -F - <<'EOF'
디스크 알림 임계값 상향

Ticket: OPS-1180
Ticket: OPS-1203
Reviewed-by: Lee <lee@example.com>
EOF
git commit -q --allow-empty -F - <<'EOF'
백업 스크립트 수정

지난번 Ticket: OPS-9999 에서 이어지는 작업입니다.

자세한 내용은 위키를 보세요.

Related-Ticket: OPS-7777
EOF
git commit -q --allow-empty -m '오타 수정'
git commit -q --allow-empty -F - <<'EOF'
DNS 캐시 비우기 절차 반영

Ticket: OPS-5555 (참고용으로만 적음)

세부 절차를 문서에 반영했습니다.

Fixes: OPS-8888
EOF
git commit -q --allow-empty -F - <<'EOF'
인증서 갱신

Ticket: OPS-1207
Ticket: OPS-1101
EOF
"""

# 6: tag --contains
G6 = 'git -C /srv/lab/rel'
CONTAINS = CLEAN + r"""git init -q /srv/lab/rel && cd /srv/lab/rel
echo 1 > f && git add . && git commit -qm 'init'
echo 2 >> f && git commit -qam 'feat: login'
git tag v1.0
git switch -qc hotfix && echo h >> f && git commit -qam 'fix: log path typo' && git tag v1.0.1
git switch -q main
echo 3 >> f && git commit -qam 'feat: list sorting' && git tag v1.1
echo 4 >> f && git commit -qam 'fix: payment timeout handling' && git tag v1.2
echo 5 >> f && git commit -qam 'feat: search' && git tag v1.3
echo 6 >> f && git commit -qam 'feat: export' && git tag v2.0
git rev-parse main > /srv/lab/main.sha
"""

# 7: merge-file
MFILE = CLEAN + r"""cd /srv/lab && mkdir cfg && cd cfg
printf 'listen=80\n# worker pool\nworkers=2\n# request timeout (sec)\ntimeout=30\n# logging\nlog_level=info\n# cache\ncache=off\n' > base.conf
printf 'listen=8080\n# worker pool\nworkers=2\n# request timeout (sec)\ntimeout=60\n# logging\nlog_level=info\n# cache\ncache=off\n' > mine.conf
printf 'listen=80\n# worker pool\nworkers=4\n# request timeout (sec)\ntimeout=45\n# logging\nlog_level=warn\n# cache\ncache=off\ntls=on\n' > vendor.conf
md5sum base.conf mine.conf vendor.conf > /srv/lab/.sums
"""

# 8: dotfiles
DOTS = CLEAN + r"""mkdir -p /srv/lab/home/.config/app /srv/lab/home/downloads
printf 'export EDITOR=vi\n' > /srv/lab/home/.bashrc
printf 'set number\n' > /srv/lab/home/.vimrc
printf 'theme=dark\n' > /srv/lab/home/.config/app/settings.toml
printf 'remember the milk\n' > /srv/lab/home/notes.txt
printf 'big file\n' > /srv/lab/home/downloads/setup.bin
"""

b = SetBuilder(697, 'Git 설정·패치·내부 구조 손연습 5: 해시 재현, clean 필터, 저장소 밖 패치와 병합, ls-remote, 꼬리말, 홈 폴더 설정 추적',
               '커밋 해시가 무엇으로 정해지는지 직접 같은 해시를 만들며 확인하고, clean 필터로 비밀 값을 가린 채 커밋합니다. 저장소가 아닌 폴더끼리 패치를 만들어 적용하고 설정 파일을 3-way 로 병합합니다. 받지 않고 원격의 기본 브랜치와 릴리스 커밋을 읽고, 커밋 꼬리말에서 티켓 번호를 모으고, 수정이 들어간 릴리스 태그를 찾고, 홈 폴더에 .git 을 만들지 않고 설정 파일만 추적해 봅니다.',
               'linux', 'Git', 50, 40, '🔬',
               [{"title": "git commit-tree·환경 변수 문서", "url": "https://git-scm.com/docs/git-commit-tree"}, {"title": "gitattributes 문서", "url": "https://git-scm.com/docs/gitattributes"}, {"title": "git diff 문서", "url": "https://git-scm.com/docs/git-diff"}, {"title": "git ls-remote 문서", "url": "https://git-scm.com/docs/git-ls-remote"}, {"title": "git interpret-trailers 문서", "url": "https://git-scm.com/docs/git-interpret-trailers"}, {"title": "git merge-file 문서", "url": "https://git-scm.com/docs/git-merge-file"}], 697)

# 1
b.nt('동료가 보낸 해시와 똑같은 커밋 만들기',
     '동료가 `/srv/lab/want.sha` 에 적힌 해시의 커밋을 만들었다고 알려 줬습니다. 내용을 들은 대로 `/srv/lab/replica`(빈 저장소, 브랜치 main)에서 직접 만들어 **해시가 정확히 같아지게** 하세요. 파일은 `hello.txt` 하나이고 내용은 `hello etude` 한 줄(끝에 줄바꿈)입니다. 작성자와 커미터는 모두 `Kim Dev <kim@example.com>`, 두 시각은 모두 `2024-03-05 09:00:00 +0900`, 커밋 메시지는 `initial import` 입니다.',
     '커밋 해시는 내용뿐 아니라 작성자·커미터 이름과 메일, 두 시각까지 섞어 계산합니다. 이 값들을 명령 한 번에만 덮어쓰는 환경 변수가 있습니다(참고 문서).',
     "cd /srv/lab/replica\necho 'hello etude' > hello.txt\ngit add hello.txt\nGIT_AUTHOR_NAME='Kim Dev' GIT_AUTHOR_EMAIL=kim@example.com GIT_AUTHOR_DATE='2024-03-05T09:00:00+0900' GIT_COMMITTER_NAME='Kim Dev' GIT_COMMITTER_EMAIL=kim@example.com GIT_COMMITTER_DATE='2024-03-05T09:00:00+0900' git commit -m 'initial import'\ncat /srv/lab/want.sha\ngit rev-parse HEAD\n\n# --author·--date 는 작성자 쪽만 바꾼다. 커미터와 커미터 시각까지 같아야 해시가 같으므로 환경 변수를 쓴다",
     REPL, [chk('main 의 해시가 want.sha 와 같다', '[ "$(' + G1 + ' rev-parse main 2>/dev/null)" = "$(cat /srv/lab/want.sha)" ] && [ -n "$(cat /srv/lab/want.sha)" ]'),
            chk('커밋은 하나뿐이고 작업 폴더가 깨끗하다', '[ "$(' + G1 + ' rev-list --count main 2>/dev/null)" = 1 ] && [ -z "$(' + G1 + ' status --porcelain)" ]')])
# 2
b.nt('비밀 값은 커밋에서만 가리고 작업 폴더에는 남기기',
     '`/srv/lab/svc` 의 `app.conf` 에는 `api_key=` 줄에 진짜 키가 들어 있고, 이 파일은 로컬 서버가 실제로 읽기 때문에 **작업 폴더의 내용은 바꾸면 안 됩니다**. 그래도 저장소에는 키가 한 글자도 남으면 안 됩니다. `api_key=` 줄의 값을 다른 글자로 바꿔서 기록되게 하는 필터를 만들고, `.gitattributes` 와 `app.conf` 를 커밋하세요. 커밋한 뒤에도 `git status` 는 깨끗해야 합니다.',
     '파일을 인덱스에 넣을 때 내용을 한 번 걸러 주는 외부 명령을 속성으로 연결하는 기능이 있습니다. 이름 붙인 필터 설정과, 어떤 파일이 그 필터를 쓰는지 알려 주는 속성 두 곳이 필요합니다. 필터 명령은 표준 입력을 읽어 표준 출력으로 냅니다.',
     "cd /srv/lab/svc\nprintf 'app.conf filter=mask\\n' > .gitattributes\ngit config filter.mask.clean \"sed 's/^api_key=.*/api_key=__REDACTED__/'\"\ngit config filter.mask.smudge cat\ngit add .gitattributes app.conf\ngit commit -m '설정 파일 추가'\ngit show HEAD:app.conf\ncat app.conf\n\n# clean 은 작업 폴더 → 저장소 방향(add 때), smudge 는 저장소 → 작업 폴더 방향(checkout 때)이다. 작업 폴더 파일은 그대로라서 status 도 깨끗하다",
     FILTER, [chk('커밋된 app.conf 에 키가 없고 api_key 줄은 남아 있다', G2 + ' show HEAD:app.conf > /tmp/_h.out 2>&1; grep -q "^api_key=" /tmp/_h.out && ! grep -q "sk-test-98f3a1" /tmp/_h.out && grep -qx "port=8080" /tmp/_h.out'),
              chk('저장소 이력 어디에도 키가 없다', G2 + ' log --all -p > /tmp/_l.out 2>&1; [ -s /tmp/_l.out ] && ! grep -q "sk-test-98f3a1" /tmp/_l.out'),
              chk('작업 폴더의 app.conf 는 진짜 키 그대로다', 'grep -qx "api_key=sk-test-98f3a1" /srv/lab/svc/app.conf'),
              chk('필터가 속성과 설정으로 연결돼 있다', 'f=$(' + G2 + ' check-attr filter app.conf | sed "s/.*: //"); [ -n "$f" ] && [ "$f" != unspecified ] && [ -n "$(' + G2 + ' config --get "filter.$f.clean")" ] && ' + G2 + ' show HEAD:.gitattributes >/dev/null 2>&1'),
              chk('커밋 뒤 status 가 깨끗하다', '[ -z "$(' + G2 + ' status --porcelain)" ] && [ "$(' + G2 + ' rev-list --count HEAD 2>/dev/null)" -ge 1 ]')])
# 3
b.nt('저장소가 아닌 두 폴더의 차이를 패치로 만들어 적용하기',
     '`/srv/lab` 에는 릴리스 폴더 `rel-1.0` 과 `rel-1.1`(둘 다 git 저장소가 아닙니다)이 있고, 운영 서버 폴더 `site` 는 아직 1.0 과 똑같습니다. 1.0 에서 1.1 로 가는 **패치 파일 `/srv/lab/up.patch`** 를 만들고, 그 패치를 `site` 에 적용해 `site` 가 1.1 과 똑같아지게 하세요(파일 추가·삭제도 포함됩니다). `site/conf/local.ini` 는 이 서버에만 있는 설정이라 반드시 남겨 두세요. `rel-1.0` 과 `rel-1.1` 은 건드리지 않습니다.',
     'git diff 에는 저장소 밖의 두 경로를 그대로 비교하는 모드가 있습니다. 패치 안의 경로 앞부분(접두 폴더)이 몇 단계인지 세어 보고, 적용할 때 그만큼 떼어 내야 합니다.',
     "cd /srv/lab\ngit diff --no-index rel-1.0 rel-1.1 > up.patch\nhead -5 up.patch\ncd site\ngit apply -p2 ../up.patch\ndiff -r -x local.ini /srv/lab/site /srv/lab/rel-1.1\n\n# 패치 경로는 a/rel-1.0/conf/app.ini 형태라 앞의 두 단계(a/ 와 rel-1.0/)를 -p2 로 뗀다. 차이가 있으면 diff 가 종료 코드 1 을 내므로 >로 받아도 파일은 만들어진다. patch -p2 < ../up.patch 도 같은 결과다",
     NOIDX, [chk('패치를 새 1.0 사본에 적용하면 1.1 이 된다', 'ok=1; for p in 0 1 2 3; do rm -rf /tmp/_t; cp -r /srv/lab/rel-1.0 /tmp/_t; if [ -s /srv/lab/up.patch ] && (cd /tmp/_t && git apply -p$p /srv/lab/up.patch >/dev/null 2>&1) && git diff --no-index --quiet /tmp/_t /srv/lab/rel-1.1; then ok=0; fi; done; rm -rf /tmp/_t; [ $ok = 0 ]'),
               chk('site 가 (서버 전용 파일만 빼고) 1.1 과 똑같고 그 파일은 남아 있다', 'diff -r -x local.ini /srv/lab/site /srv/lab/rel-1.1 >/dev/null 2>&1 && [ "$(cat /srv/lab/site/conf/local.ini 2>/dev/null)" = "host=a1" ]'),
               chk('원본 두 폴더는 그대로다', 'cd /srv/lab && find rel-1.0 rel-1.1 -type f | sort | xargs md5sum | cmp -s - /srv/lab/.sums')])
# 4
b.nt('받지 않고 원격의 기본 브랜치와 릴리스 커밋 알아내기',
     '`/srv/lab/remote.git` 은 서버에 있는 저장소라고 생각하세요. **저장소를 복제하거나 받지 않고** 두 가지를 알아내 적으세요. (1) 이 원격의 기본 브랜치 이름(예: `main` 처럼 브랜치 이름만)을 `/srv/lab/branch.txt` 에, (2) 주석 태그 `v2.0` 이 **실제로 가리키는 커밋의 해시**를 `/srv/lab/rel.txt` 에 한 줄씩 적습니다.',
     '원격의 참조 목록만 읽어 오는 명령이 있고, 옵션을 주면 HEAD 가 어느 브랜치를 가리키는지도 함께 보여 줍니다. 주석 태그는 목록에 줄이 두 개로 나타나는 경우가 있습니다. 태그 객체의 해시와 커밋의 해시는 다릅니다.',
     "cd /srv/lab\ngit ls-remote --symref remote.git HEAD\ngit ls-remote remote.git 'refs/tags/*'\necho trunk > branch.txt\ngit ls-remote remote.git 'refs/tags/v2.0^{}' | cut -f1 > rel.txt\ncat branch.txt rel.txt\n\n# ref: refs/heads/trunk HEAD 줄이 기본 브랜치다(--symref). 주석 태그는 refs/tags/v2.0 (태그 객체)과 refs/tags/v2.0^{} (가리키는 커밋) 두 줄이고, 커밋은 ^{} 줄이다",
     REMOTE, [chk('기본 브랜치 이름이 한 줄로 적혀 있다', '[ -n "$(cat /srv/lab/branch.txt 2>/dev/null)" ] && [ "$(cat /srv/lab/branch.txt)" = "$(git -C /srv/lab/remote.git symbolic-ref --short HEAD)" ] && [ "$(wc -l < /srv/lab/branch.txt)" = 1 ]'),
              chk('v2.0 이 가리키는 커밋의 해시가 적혀 있다', '[ -n "$(cat /srv/lab/rel.txt 2>/dev/null)" ] && [ "$(cat /srv/lab/rel.txt)" = "$(git -C /srv/lab/remote.git rev-parse "v2.0^{commit}")" ] && [ "$(wc -l < /srv/lab/rel.txt)" = 1 ]'),
              chk('저장소를 복제해 두지 않았다', '[ "$(find /srv/lab /tmp /root -maxdepth 3 \\( -name .git -o -name "*.git" \\) 2>/dev/null | wc -l)" = 1 ]')])
# 5
b.nt('커밋 꼬리말에서 티켓 번호만 모으기',
     '`/srv/lab/ops` 의 커밋 메시지 맨 끝에는 `Ticket: OPS-번호` 형태의 **꼬리말(trailer)** 이 붙은 커밋이 여럿 있습니다(한 커밋에 둘 이상일 수도 있습니다). 어떤 커밋은 본문 중간에 비슷한 글자가 있거나 다른 이름의 꼬리말(`Related-Ticket:` 등)이 있는데, 이것들은 티켓이 아닙니다. 진짜 `Ticket` 꼬리말의 값만 **중복 없이, 오름차순으로, 한 줄에 하나씩** `/srv/lab/tickets.txt` 에 적으세요.',
     'log 의 출력 형식 자리표시자 중에 꼬리말만 뽑는 것이 있고, 키를 지정하고 값만 받는 옵션이 있습니다(참고 문서). 결과에는 빈 줄이 섞일 수 있습니다.',
     "cd /srv/lab/ops\ngit log --format='%(trailers:key=Ticket,valueonly)' | sed '/^$/d' | sort -u > /srv/lab/tickets.txt\ncat /srv/lab/tickets.txt\n\n# grep Ticket: 으로는 본문 속 글자와 Related-Ticket 도 잡힌다. %(trailers) 는 메시지 끝의 꼬리말 단락만 해석하고 key= 로 이름이 정확히 같은 것만 고른다",
     TRAILERS, [chk('Ticket 꼬리말 값만 중복 없이 정렬돼 있다', '[ "$(cat /srv/lab/tickets.txt 2>/dev/null)" = "$(printf "OPS-1101\\nOPS-1180\\nOPS-1203\\nOPS-1207")" ]'),
                chk('저장소 이력은 그대로다', '[ "$(' + G5 + ' rev-list --count HEAD)" = 6 ] && [ -z "$(' + G5 + ' status --porcelain)" ]')])
# 6
b.nt('이 수정이 들어간 릴리스 태그만 찾기',
     '`/srv/lab/rel` 에는 릴리스 태그가 여섯 개(v1.0, v1.0.1, v1.1, v1.2, v1.3, v2.0) 있고, `v1.0.1` 은 v1.0 에서 갈라진 긴급 수정 브랜치(hotfix)에 달려 있습니다. 메시지가 `fix: payment timeout handling` 인 커밋을 **이력에 포함하고 있는 릴리스 태그**만 골라 이름을 한 줄에 하나씩 `/srv/lab/tags.txt` 에 적으세요. 저장소는 바꾸지 않습니다.',
     '먼저 그 커밋의 해시를 찾으세요. 태그 이름을 모두 보여 주는 명령 가운데, 특정 커밋을 조상으로 가진 것만 걸러 주는 옵션이 있습니다.',
     "cd /srv/lab/rel\nfix=$(git log --format=%H --grep='payment timeout')\ngit tag --contains $fix > /srv/lab/tags.txt\ncat /srv/lab/tags.txt\n\n# git branch --contains 의 태그 버전이다. v1.0·v1.1 은 그 커밋보다 앞이고, v1.0.1 은 갈라진 가지라 포함하지 않는다. 태그 이름 순서는 사전순이라 v1.2 v1.3 v2.0 으로 나온다",
     CONTAINS, [chk('포함한 태그만 한 줄에 하나씩 적혀 있다', '[ "$(sort /srv/lab/tags.txt 2>/dev/null)" = "$(printf "v1.2\\nv1.3\\nv2.0")" ]'),
                chk('저장소는 그대로다', '[ "$(' + G6 + ' tag | wc -l)" = 6 ] && [ "$(' + G6 + ' rev-parse main)" = "$(cat /srv/lab/main.sha)" ] && [ -z "$(' + G6 + ' status --porcelain)" ]')])
# 7
b.nt('설정 파일을 3-way 로 병합하고 충돌 줄은 내 값으로',
     '`/srv/lab/cfg` 에 설정 파일 세 개가 있습니다. `base.conf` 는 처음 받은 기본값, `mine.conf` 는 내가 고친 것, `vendor.conf` 는 새 버전의 기본값입니다. 내 수정과 새 버전의 변경을 **모두 반영**하되, 양쪽이 같은 줄을 서로 다르게 고친 곳은 **내 값**을 쓴 결과를 `/srv/lab/cfg/merged.conf` 에 만드세요. 충돌 표시(`<<<<<<<` 등)가 남으면 안 되고, `mine.conf` 원본도 그대로 두세요.',
     '저장소 없이 파일 세 개를 3-way 로 합쳐 주는 명령이 있습니다. 충돌은 기본적으로 표시로 남기고, 충돌 구간을 한쪽으로 풀어 주는 옵션이 있습니다(참고 문서).',
     "cd /srv/lab/cfg\ngit merge-file --ours -p mine.conf base.conf vendor.conf > merged.conf\ncat merged.conf\n\n# 인자 순서는 현재(내 것) 기준 공통 조상 상대편이다. -p 가 없으면 mine.conf 가 덮어써진다. --ours 는 충돌 구간에서 내 쪽을 고른다. (cp 로 사본을 만든 뒤 사본에 대고 실행해도 된다)",
     MFILE, [chk('내 값과 새 버전 값이 알맞게 합쳐졌다', '[ "$(cat /srv/lab/cfg/merged.conf 2>/dev/null)" = "$(printf "listen=8080\\n# worker pool\\nworkers=4\\n# request timeout (sec)\\ntimeout=60\\n# logging\\nlog_level=warn\\n# cache\\ncache=off\\ntls=on")" ]'),
             chk('충돌 표시가 없다', '[ -s /srv/lab/cfg/merged.conf ] && ! grep -q "^[<=>]\\{7\\}" /srv/lab/cfg/merged.conf'),
             chk('세 원본 파일은 그대로다', 'cd /srv/lab/cfg && md5sum base.conf mine.conf vendor.conf | cmp -s - /srv/lab/.sums')])
# 8
b.nt('홈 폴더에 .git 을 만들지 않고 설정 파일만 추적하기',
     '`/srv/lab/home` 을 홈 폴더라고 생각하세요. `.bashrc`, `.vimrc`, `.config/app/settings.toml`, `notes.txt`, `downloads/` 가 있습니다. **홈 폴더 안에 `.git` 을 만들지 않고**, 저장소는 `/srv/lab/dots.git`(bare)에 두고 작업 폴더만 `/srv/lab/home` 으로 가리키게 하세요. 커밋에는 `.bashrc` 와 `.vimrc` **두 파일만** 넣고, 이 저장소에서 `status` 를 볼 때 나머지 잡동사니(추적하지 않는 파일)가 쏟아지지 않게 저장소 설정까지 해 두세요.',
     '저장소 폴더와 작업 폴더를 따로 지정하는 전역 옵션(또는 환경 변수) 두 가지가 있습니다. 상태 출력에서 추적하지 않는 파일을 숨기는 설정 키도 있습니다. 이 설정은 그 저장소 안에 저장해야 합니다.',
     "git init --bare /srv/lab/dots.git\nD='git --git-dir=/srv/lab/dots.git --work-tree=/srv/lab/home'\n$D config status.showUntrackedFiles no\ncd /srv/lab/home\n$D add .bashrc .vimrc\n$D commit -m '설정 파일 추가'\n$D status\n$D ls-tree -r --name-only HEAD\n\n# 별칭으로 만들어 두면 편하다 (alias dots='git --git-dir=$HOME/.dots.git --work-tree=$HOME'). showUntrackedFiles 를 no 로 해 두지 않으면 홈 폴더의 모든 파일이 untracked 로 나온다",
     DOTS, [chk('커밋에는 .bashrc 와 .vimrc 만 들어 있다', '[ "$(git --git-dir=/srv/lab/dots.git ls-tree -r --name-only HEAD 2>/dev/null | sort | tr "\\n" " ")" = ".bashrc .vimrc " ]'),
            chk('홈 폴더 안에 .git 이 없다', '[ ! -e /srv/lab/home/.git ] && [ -d /srv/lab/dots.git ]'),
            chk('작업 폴더를 지정해 status 를 보면 깨끗하다', '[ -z "$(git --git-dir=/srv/lab/dots.git --work-tree=/srv/lab/home status --porcelain 2>&1)" ] && git --git-dir=/srv/lab/dots.git rev-parse --verify -q HEAD >/dev/null'),
            chk('작업 폴더의 파일은 그대로다', 'grep -qx "export EDITOR=vi" /srv/lab/home/.bashrc && grep -qx "set number" /srv/lab/home/.vimrc && [ -f /srv/lab/home/notes.txt ]')])
# 9
b.choice('merge-file 의 결과는 어디에 쓰일까', '`git merge-file mine.conf base.conf vendor.conf` 를 **옵션 없이** 실행하면 병합 결과는 어디에 저장될까요?', '7번 실습에서 mine.conf 원본을 지키려고 어떻게 했는지 떠올려 보세요.',
         ['첫 번째 파일 mine.conf 를 덮어쓴다', '화면(표준 출력)에만 나오고 파일은 그대로다', 'merged.conf 라는 새 파일이 만들어진다', '세 번째 파일 vendor.conf 를 덮어쓴다'], 0,
         '`git merge-file <현재> <기준> <상대>` 는 결과를 첫 번째 인자 파일에 직접 씁니다. 화면으로만 보려면 `-p`, 새 파일에 받으려면 `-p` 와 리다이렉트를 쓰고, 충돌 구간을 한쪽으로 풀려면 `--ours`·`--theirs`·`--union` 을 씁니다.')
# 10
b.fill('저장소 밖 두 경로의 차이 보기', 'git 저장소 폴더 안에서, 저장소 추적과 상관없는 폴더 `rel-1.0` 과 `rel-1.1` 의 차이를 비교하는 명령을 완성하세요. 옵션 없이 쓰면 두 이름은 저장소의 경로 필터로만 읽혀 아무것도 비교되지 않습니다.', '3번 실습에서 만든 패치를 떠올려 보세요.',
       'git diff {0} rel-1.0 rel-1.1', ['--no-index', '--cached', '--staged', '--stat', '--no-prefix'], [0],
       '`--no-index` 는 저장소 안이든 밖이든 파일 시스템의 두 경로를 그대로 비교합니다. `--cached`·`--staged` 는 인덱스와 HEAD 를 비교하고, `--stat` 은 출력 형식만, `--no-prefix` 는 패치 경로 앞의 a/ b/ 만 바꿀 뿐이라 두 이름은 여전히 경로 필터로 읽혀 비교되지 않습니다.')
# 11
b.order('홈 폴더 설정 파일을 추적하는 순서', '홈 폴더에 .git 을 만들지 않고 설정 파일만 추적하는 순서입니다. 홈 폴더에 잡동사니가 많으니, 처음 파일을 올리기 전에 상태 출력이 어지러워지지 않게 미리 손을 써 둡니다. 올바른 순서로 놓으세요.', '저장소가 있어야 설정을 저장할 수 있고, 기록은 맨 마지막입니다.',
        ['add 로 추적할 설정 파일만 골라 올린다', 'commit 으로 기록한다', 'git init --bare 로 저장소 폴더를 만든다', 'status.showUntrackedFiles 를 no 로 설정한다'], [2, 3, 0, 1],
        '저장소 폴더를 만들고, 그 저장소에 상태 출력 설정을 해 두고, 올릴 파일을 add 한 뒤 commit 합니다. 설정은 저장소가 있어야 저장할 수 있고, add 와 commit 은 항상 그 앞 단계가 끝난 뒤에 합니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    6: '''cd /srv/lab/rel

# 그 메시지의 커밋 해시를 찾는다
git log --oneline --grep='payment timeout'

''' + EX + '''# 그 커밋을 이력에 가진 태그만 적는다
git tag --contains 3f2a1bc > /srv/lab/tags.txt
cat /srv/lab/tags.txt

# git branch --contains 의 태그 버전이다. v1.0·v1.1 은 그 커밋보다 앞이고, v1.0.1 은 갈라진 가지라 포함하지 않는다. 태그 이름 순서는 사전순이라 v1.2 v1.3 v2.0 으로 나온다''',
})

if __name__ == '__main__':
    preview(b)
