import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1411: Git 단원 12(기초) 실습 — 터미널 5문제, 퀴즈 없음. 2026-12-22 공개 분야 실습 빈틈 채우기.
# 뒤에 둘 세트: 317(이력 비교, 변경 정리, stash, 원격 연결 한 줄씩 2/2 퀴즈). display_order 는 317 의 값(47)을 그대로 쓴다.
# 비교한 세트: 단원 12 전부(퀴즈 138·315·143·316·149·317·200·328, 실습 52·96·656·673·696·716·736)와 Git 분야 실습 전체를
#   도구 이름(stash show, add -p/--patch, --sort=-committerdate, --keep-index, --allow-empty)으로 조회했다. 형제 세트 1410 과도 겹치지 않게 나눴다.
#   - 673:7·10 은 stash 에 이름 붙여 나눠 치우기, 751:3(단원 17) 은 보관함에서 파일 하나 꺼내기, 495(단원 15) 는 stash -u·apply·branch
#     → 1번은 보관함을 꺼내지 않고 안의 변경을 패치로 내보내기(stash show -p). 터미널 문제에 stash show 가 없다.
#   - 52:8 은 파일 단위로 골라 커밋, 168·320(단원 50) 은 add -p 퀴즈뿐 → 2번은 한 파일 안의 수정 덩어리 하나만 골라 커밋(add -p)
#   - 696:6 은 직전 브랜치로 돌아가기, 716:5 는 태그를 버전 순 정렬 → 3번은 브랜치를 최근 커밋 순으로 정렬(--sort=-committerdate)
#   - 673:7 은 경로로 나눠 치우기, 726:8·640:7 은 고치던 중 브랜치 옮기기 → 4번은 스테이징한 것만 남겨 시험하고 커밋(stash --keep-index)
#   - 715:7(단원 50) 은 훅 시험에 --allow-empty 를 곁들여 씀 → 5번은 내용 변경 없는 커밋 자체를 만드는 상황(CI 다시 돌리기)
# 샌드박스 linux(etude-linux, git 2.34 — stash push --staged 는 2.35 부터라 쓰지 않는다). 작업 저장소는 /tmp/w. 기대값은 /var/tmp/.s1411* 에 남긴다.

G = 'git -C /tmp/w'
INIT = """rm -f /root/.gitconfig
git config --global user.name tester && git config --global user.email tester@example.com && git config --global init.defaultBranch main
rm -rf /tmp/w /srv/lab /tmp/chk* /var/tmp/.s1411* && mkdir -p /srv/lab
git init -q /tmp/w && cd /tmp/w
"""

b = SetBuilder(1411, 'Git 기초 손연습 7: 보관함 들여다보기, 덩어리 골라 커밋, 최근 브랜치 순서, 스테이징한 것만 시험, 빈 커밋',
               '기초 명령을 조금 더 손에 익힙니다. 보관함(stash)을 꺼내지 않고 안의 변경을 패치로 내보내기, 한 파일의 수정 중 일부만 골라 커밋하기, 최근에 작업한 브랜치부터 목록 보기, 스테이징한 내용만 남겨 두고 시험한 뒤 커밋하기, 코드 변경 없이 빈 커밋으로 CI 를 다시 돌리기까지 직접 해 봅니다.',
               'linux', 'Git', 12, 47, '🔰',
               [{"title": "git stash 문서", "url": "https://git-scm.com/docs/git-stash"}, {"title": "git add 문서 (-p)", "url": "https://git-scm.com/docs/git-add"},
                {"title": "git branch 문서 (--sort)", "url": "https://git-scm.com/docs/git-branch"}, {"title": "git commit 문서", "url": "https://git-scm.com/docs/git-commit"}], 1411)
b.use_case = '하던 작업이 섞여 있을 때 보관함 내용을 확인하고, 필요한 변경만 골라 커밋하고 시험하는 일상 작업에 바로 쓸 수 있어요.'

# 1
b.nt('보관함을 꺼내지 않고 안의 변경을 패치로 저장하기',
     '`/tmp/w` 에는 보관함(stash)이 세 개 있습니다. 그중 메시지가 **"로그 정리"** 인 보관함의 변경을 동료에게 보여 주려고 합니다. 그 보관함의 변경을 **꺼내지 않고** diff(패치) 형식 그대로 `/srv/lab/log.patch` 에 저장하세요.\n\n'
     '보관함 세 개는 그대로 남아 있어야 하고, 지금 고치고 있는 작업 폴더의 파일도 건드리지 않습니다.',
     '`git stash list` 로 "로그 정리" 가 몇 번째(`stash@{번호}`)인지 먼저 찾으세요. 보관함에 든 변경을 보여 주기만 하는 하위 명령은 `git stash show` 입니다. 기본은 바뀐 파일 요약만 보여 주므로 diff 전체를 보려면, `git diff` 나 `git log` 에서 패치를 볼 때 쓰는 옵션을 `git stash show` 에도 그대로 줄 수 있습니다.',
     "cd /tmp/w\ngit stash list                           # stash@{N}: On main: 로그 정리 를 찾는다\nn=$(git stash list | grep -n '로그 정리' | cut -d: -f1)\ngit stash show -p \"stash@{$((n-1))}\" > /srv/lab/log.patch\ncat /srv/lab/log.patch\ngit stash list                           # 셋 다 그대로\n\n# git stash show 는 기본으로 --stat 요약만, -p 를 주면 보관할 때의 HEAD 대비 diff 전체를 보여 준다\n# pop·apply 와 달리 작업 폴더도 보관함 목록도 바꾸지 않는다",
     INIT + r"""printf 'level=info\nformat=text\n' > log.conf; printf 'size=64\n' > cache.conf; printf 'q=\n' > search.conf
git add . && git commit -qm init
r=$(od -An -N2 -tu2 /dev/urandom | tr -d ' ')
mk() { case $1 in
  log) printf 'level=warn\nformat=json\nrotate=%s\n' "$r" > log.conf; git stash push -q -m '로그 정리' ;;
  cache) printf 'size=%s\n' "$r" > cache.conf; printf 'level=debug\nformat=text\n' > log.conf; git stash push -q -m '캐시 튜닝' ;;
  search) printf 'q=%s\n' "$r" > search.conf; git stash push -q -m '검색 실험' ;;
esac; }
for k in $(printf 'log\ncache\nsearch\n' | shuf); do mk $k; done
git stash list --format=%H > /var/tmp/.s1411l
git rev-parse "stash@{$(( $(git stash list | grep -n '로그 정리' | cut -d: -f1) - 1 ))}" > /var/tmp/.s1411t
printf 'size=1\n' > cache.conf
md5sum log.conf cache.conf search.conf > /var/tmp/.s1411w
""",
     [chk('패치를 보관할 때의 상태에 적용하면 그 보관함의 내용이 된다', 's=$(cat /var/tmp/.s1411t); rm -rf /tmp/chk.a /tmp/chk.b; mkdir -p /tmp/chk.a /tmp/chk.b; ' + G + ' archive "$s^1" | tar -x -C /tmp/chk.a && ' + G + ' archive "$s" | tar -x -C /tmp/chk.b && [ -s /srv/lab/log.patch ] && (cd /tmp/chk.a && git apply /srv/lab/log.patch >/dev/null 2>&1) && diff -r /tmp/chk.a /tmp/chk.b >/dev/null'),
      chk('보관함 세 개가 그대로 남아 있다', '[ "$(' + G + ' stash list --format=%H)" = "$(cat /var/tmp/.s1411l)" ]'),
      chk('작업 폴더의 파일은 그대로다', '(cd /tmp/w && md5sum -c --status /var/tmp/.s1411w) && [ "$(' + G + ' status --porcelain)" = " M cache.conf" ]')])

# 2
s2 = r"""printf '# 서버 설정\n' > server.conf
printf 'port=8080\n' >> server.conf
i=1; while [ $i -le 20 ]; do printf 'opt%s=on\n' $i >> server.conf; i=$((i+1)); done
printf 'debug=false\n' >> server.conf
git add . && git commit -qm init
p=$(( 9000 + $(od -An -N1 -tu1 /dev/urandom | tr -d ' ') ))
sed "s/^port=8080$/port=$p/" server.conf > /var/tmp/.s1411p
sed -e "s/^port=8080$/port=$p/" -e 's/^debug=false$/debug=true/' server.conf > server.conf.new && mv server.conf.new server.conf
md5sum server.conf > /var/tmp/.s1411m
stat -c '%i %Y' server.conf > /var/tmp/.s1411st
"""
b.nt('한 파일의 수정 중 일부만 골라 커밋하기',
     '`/tmp/w` 의 `server.conf` 에서 두 군데를 고쳤습니다. 하나는 커밋할 **포트 번호 변경**(`port=`)이고, 다른 하나는 문제를 찾으려고 잠깐 켜 둔 **`debug=true`** 입니다.\n\n'
     '포트 변경**만** 메시지 `포트 변경` 으로 커밋하세요. `debug=true` 는 커밋에 들어가면 안 되고, 작업 폴더에는 그대로 남아 있어야 합니다(파일을 고쳤다 되돌리지 말고 Git 으로 골라 담아 보세요). **`server.conf` 를 편집기로 열어 저장만 해도 파일이 바뀐 것으로 보고 채점에 실패합니다.**',
     '`git add` 에는 파일 안의 변경 덩어리(hunk)를 하나씩 보여 주며 담을지 물어보는 옵션이 있습니다(`git add -h` 에서 patch). 덩어리마다 `y`(담기)·`n`(건너뛰기)으로 답합니다. 담은 뒤 `git diff --cached` 로 확인하세요.',
     "cd /tmp/w\ngit diff                          # 덩어리 두 개: port, debug\ngit add -p server.conf            # port 덩어리는 y, debug 덩어리는 n\ngit diff --cached                 # port 만 담겼다\ngit commit -m '포트 변경'\ngit diff                          # debug=true 는 남아 있다\n\n# 두 변경이 가까이 붙어 한 덩어리로 보이면 s(split) 로 쪼갠다. ? 를 누르면 쓸 수 있는 답이 모두 나온다",
     INIT + s2,
     [chk('커밋이 하나 늘었고 메시지가 맞다', '[ "$(' + G + ' rev-list --count HEAD)" = 2 ] && [ "$(' + G + ' log -1 --format=%s)" = "포트 변경" ]'),
      chk('커밋된 파일에는 포트 변경만 들어 있다', G + ' show HEAD:server.conf > /tmp/chk.c 2>/dev/null && cmp -s /tmp/chk.c /var/tmp/.s1411p'),
      chk('작업 폴더의 파일은 손대지 않아 debug=true 가 커밋되지 않은 채 남아 있다', '(cd /tmp/w && md5sum -c --status /var/tmp/.s1411m) && [ "$(stat -c "%i %Y" /tmp/w/server.conf)" = "$(cat /var/tmp/.s1411st)" ] && [ "$(' + G + ' status --porcelain)" = " M server.conf" ]')])
b.Q[-1]['verify'] = "cd /tmp/w\nprintf 'y\\nn\\n' | git add -p server.conf\ngit commit -m '포트 변경'"

# 3
b.nt('최근에 작업한 브랜치부터 목록 보기',
     '`/tmp/w` 에는 브랜치가 여럿 있어서 `git branch` 로는 이름 순으로만 보여 어디서 최근에 일했는지 헷갈립니다. 브랜치 이름을 **마지막 커밋이 가장 최근인 것부터** 한 줄에 하나씩 `/srv/lab/recent.txt` 에 저장하세요. 한 줄에는 브랜치 이름 하나만 둡니다(`git branch` 가 붙이는 앞의 `*` 표시와 공백은 있어도 되지만, 해시나 커밋 제목은 넣지 않습니다). 정렬 기준은 `refname`(이름), `committerdate`(커밋 시각) 같은 필드 이름으로 줍니다.',
     '`git branch` 에는 정렬 기준을 주는 옵션이 있습니다(`git branch -h`). 정렬 키는 `refname`, `committerdate` 같은 필드 이름이고, 키 앞에 `-` 를 붙이면 반대(최근 것 먼저) 순서가 됩니다. 커밋 제목까지 보여 주는 `-v` 는 붙이지 마세요.',
     "cd /tmp/w\ngit branch --sort=-committerdate                                   # 최근 커밋 순\ngit branch --sort=-committerdate --format='%(refname:short)' > /srv/lab/recent.txt\ncat /srv/lab/recent.txt\n\n# committerdate 는 커밋된 시각이다. -v 를 더하면 마지막 커밋 제목도 보인다\n# git for-each-ref --sort=-committerdate --format='%(refname:short)' refs/heads 도 같은 목록이다",
     INIT + r"""printf 'base\n' > f.txt && git add . && GIT_AUTHOR_DATE='2026-01-05T10:00:00' GIT_COMMITTER_DATE='2026-01-05T10:00:00' git commit -qm base
while :; do
  printf 'main\nfeature/login\nfix/typo\nfeature/search\nchore/deps\nexp/cache\n' | shuf > /var/tmp/.s1411e
  [ "$(LC_ALL=C sort /var/tmp/.s1411e)" != "$(cat /var/tmp/.s1411e)" ] && break
done
for br in $(cat /var/tmp/.s1411e); do [ "$br" = main ] || git branch "$br"; done
d=1; for br in $(tac /var/tmp/.s1411e); do
  d=$((d + 1 + $(od -An -N1 -tu1 /dev/urandom | tr -d ' ') % 4))
  git switch -q "$br" && printf '%s\n' "$br" >> f.txt
  t=$(printf '2026-02-%02dT10:00:00' $d)
  GIT_AUTHOR_DATE=$t GIT_COMMITTER_DATE=$t git commit -qam "work on $br"
done
git switch -q main
""",
     [chk('저장한 목록이 최근 커밋 순서와 같다', '[ -s /srv/lab/recent.txt ] && sed -e "s/^[*+]//" -e "s/^[[:space:]]*//" -e "s/[[:space:]]*$//" /srv/lab/recent.txt | grep -v "^$" > /tmp/chk.r && cmp -s /tmp/chk.r /var/tmp/.s1411e'),
      chk('줄마다 브랜치 이름만 있다', '[ -s /srv/lab/recent.txt ] && ! grep -qvE "^[*+]?[[:space:]]*[A-Za-z/]+[[:space:]]*$" /srv/lab/recent.txt')])

# 4
b.nt('스테이징한 것만 남겨 두고 시험한 뒤 커밋하기',
     '`/tmp/w` 의 `calc.sh` 에서 덧셈 오류를 고쳐 **스테이징**했고, 그와 별개로 `util.sh` 에 아직 덜 된 실험을 하고 있습니다(스테이징 안 함). 커밋하기 전에 시험 스크립트 `sh /srv/lab/test.sh` 를 돌려야 하는데, 지금 작업 폴더 그대로 돌리면 덜 된 실험 때문에 실패합니다.\n\n'
     '**스테이징한 내용만 작업 폴더에 남긴 상태**에서 시험을 돌려 통과(PASS)를 확인한 뒤, 스테이징한 것만 메시지 `덧셈 오류 수정` 으로 커밋하세요. 끝나면 `util.sh` 의 실험은 작업 폴더에 다시 돌아와 있어야 하고 보관함은 비어 있어야 합니다. 시험 스크립트는 고치지 않습니다(돌린 결과가 `/srv/lab/test.log` 에 쌓입니다).',
     '`git stash` 에는 스테이징한 것은 그대로 두고 나머지 변경만 치우는 옵션이 있습니다(`git stash -h` 에서 index 가 들어간 옵션). 시험·커밋 뒤에는 치운 것을 다시 꺼내고 보관함에서 지우세요.',
     "cd /tmp/w\ngit status --short          # M  calc.sh (스테이징),  M util.sh (실험)\nsh /srv/lab/test.sh         # FAIL: 실험이 섞여 있다\ngit stash push --keep-index # 스테이징한 것은 두고 나머지만 치운다\nsh /srv/lab/test.sh         # PASS\ngit commit -m '덧셈 오류 수정'\ngit stash pop               # util.sh 의 실험이 돌아오고 보관함에서 지워진다\ngit status --short\n\n# --keep-index(-k) 로 치운 보관함에는 스테이징한 변경도 함께 담기지만, 그 변경은 이미 커밋에 들어가 있어 pop 할 때 충돌 없이 겹친다",
     INIT + r"""cat > util.sh <<'EOF'
fmt() { echo "$1"; }
EOF
cat > calc.sh <<'EOF'
. "$(dirname "$0")/util.sh"
fmt $(( $1 - $2 ))
EOF
git add . && git commit -qm init
cat > /srv/lab/test.sh <<'EOF'
cd /tmp/w || exit 1
h=$(cat calc.sh util.sh | md5sum | cut -c1-32)
if [ "$(sh calc.sh 2 3)" = 5 ] && [ "$(sh calc.sh 10 7)" = 17 ]; then r=PASS; else r=FAIL; fi
echo "$r $h $(date +%s)" | tee -a /srv/lab/test.log
[ $r = PASS ]
EOF
md5sum /srv/lab/test.sh > /var/tmp/.s1411x
sed -i 's/\$1 - \$2/$1 + $2/' calc.sh && git add calc.sh
r=$(od -An -N2 -tu2 /dev/urandom | tr -d ' ')
printf 'fmt() { echo "결과[%s]: $1"; }\n' "$r" > util.sh
md5sum util.sh > /var/tmp/.s1411u
git ls-files -s calc.sh > /var/tmp/.s1411c
""",
     [chk('커밋이 하나 늘었고 스테이징했던 고침만 들어갔다', '[ "$(' + G + ' rev-list --count HEAD)" = 2 ] && [ "$(' + G + ' log -1 --format=%s)" = "덧셈 오류 수정" ] && [ "$(' + G + ' rev-parse HEAD:calc.sh)" = "$(awk "{print \\$2}" /var/tmp/.s1411c)" ] && [ "$(' + G + ' diff --name-only HEAD~1 HEAD)" = calc.sh ]'),
      chk('커밋하기 전에, 커밋한 내용 그대로의 작업 폴더에서 시험이 통과했다', 'md5sum -c --status /var/tmp/.s1411x && h=$(' + G + ' show HEAD:calc.sh HEAD:util.sh | md5sum | cut -c1-32) && ct=$(' + G + ' log -1 --format=%ct) && awk -v h="$h" -v ct="$ct" \'$1 == "PASS" && $2 == h && $3 + 0 <= ct + 0 { ok = 1 } END { exit !ok }\' /srv/lab/test.log'),
      chk('util.sh 의 실험이 작업 폴더에 돌아왔고 보관함은 비었다', '(cd /tmp/w && md5sum -c --status /var/tmp/.s1411u) && [ "$(' + G + ' status --porcelain)" = " M util.sh" ] && [ -z "$(' + G + ' stash list)" ]')])

# 5
b.nt('코드 변경 없이 빈 커밋으로 CI 다시 돌리기',
     '`/tmp/w` 의 마지막 커밋을 올렸더니 CI 가 일시적인 네트워크 오류로 실패했습니다. 이 프로젝트의 CI 는 새 커밋이 생겨야 다시 돕니다. **파일 내용은 하나도 바꾸지 않은** 커밋을 메시지 `ci: 다시 실행` 으로 하나 만드세요.\n\n'
     '작업 폴더에서 고치던 `notes.txt` 는 이번 커밋에 넣지 않고 고친 채로 둡니다. 마지막 커밋을 고쳐 쓰는(amend) 것이 아니라 새 커밋을 더해야 합니다.',
     '스테이징한 변경이 없으면 `git commit` 은 "no changes added to commit" 하며 거부합니다. 그래도 **커밋에 담을 변경이 비어 있는 것을 허락하는** 옵션이 있습니다. 이 옵션은 `git commit -h` 목록에 나오지 않고 이 터미널에는 man 문서도 없으니, 이름을 직접 떠올려 보세요: "허락하다"와 "비어 있는"을 뜻하는 영어 두 단어를 하이픈으로 이은 긴 옵션입니다(참고 문서 git commit 에서도 찾을 수 있습니다). `-a` 를 붙이면 고치던 파일까지 들어가니 주의하세요.',
     "cd /tmp/w\ngit commit -m 'ci: 다시 실행'                 # no changes added to commit ... 로 거부된다(notes.txt 는 고쳤지만 스테이징하지 않았다)\ngit commit --allow-empty -m 'ci: 다시 실행'\ngit show --stat HEAD                         # 바뀐 파일이 없다\ngit status --short                           #  M notes.txt 그대로\n\n# 빈 커밋의 트리는 부모 커밋의 트리와 같다. 스테이징해 둔 변경이 있었다면 --allow-empty 여도 그 변경은 커밋에 들어가니 먼저 git status 로 확인한다",
     INIT + r"""printf 'echo build\n' > build.sh; printf 'memo\n' > notes.txt
git add . && git commit -qm init
printf 'echo build\necho test\n' > build.sh && git commit -qam 'test 단계 추가'
git rev-parse HEAD > /var/tmp/.s1411h
r=$(od -An -N2 -tu2 /dev/urandom | tr -d ' ')
printf 'memo\n할 일 %s\n' "$r" > notes.txt
md5sum notes.txt > /var/tmp/.s1411n
""",
     [chk('기존 커밋 위에 새 커밋이 하나 생겼고 메시지가 맞다', '[ "$(' + G + ' rev-parse HEAD~1 2>/dev/null)" = "$(cat /var/tmp/.s1411h)" ] && [ "$(' + G + ' log -1 --format=%s)" = "ci: 다시 실행" ]'),
      chk('새 커밋은 파일 내용을 하나도 바꾸지 않았다', '[ "$(' + G + ' rev-parse "HEAD^{tree}")" = "$(' + G + ' rev-parse "HEAD~1^{tree}")" ]'),
      chk('고치던 notes.txt 는 커밋되지 않은 채 그대로다', '(cd /tmp/w && md5sum -c --status /var/tmp/.s1411n) && [ "$(' + G + ' status --porcelain)" = " M notes.txt" ]')])

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    1: '''cd /tmp/w

# '로그 정리' 가 몇 번째 stash 인지 본다
git stash list

''' + EX + '''# 그 번호의 변경을 diff 로 저장한다 (-p 가 없으면 바뀐 파일 요약만 나온다)
git stash show -p 'stash@{1}' > /srv/lab/log.patch
cat /srv/lab/log.patch

# git stash show 는 기본으로 --stat 요약만, -p 를 주면 보관할 때의 HEAD 대비 diff 전체를 보여 준다
# pop·apply 와 달리 작업 폴더도 보관함 목록도 바꾸지 않는다''',
})

if __name__ == '__main__':
    preview(b)
