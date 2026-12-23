import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1414: Git 단원 49(이력 다듬기 심화) 실습 — 퀴즈 161(이력 다듬기·rebase 충돌·병합 되돌리기) 앞에 둔다. 터미널 5개, 퀴즈 없음.
# 근거: 2026-12-22 공개 분야 실습 빈틈 채우기(조정자 배정 1414).
# 샌드박스 linux(etude-linux, git 2.34.1 — rebase --update-refs 없음, git-subtree·filter-branch 있음). 학습자는 root. 기준값은 /var/tmp/.lab/ 에 둔다. 채점은 dash.
# 비교한 세트: 같은 단원 실습 476·627·663·674·704·721·741 전부, 같은 단원 퀴즈 161·172·176·319·321·322, 다른 단원 Git 실습 전체 제목(52~757),
#   특히 626(작성자)·495(amend --author)·731(.mailmap)·686(관계없는 이력 합치기)·704(이력에서 파일 지우기·폴더 떼어내기)·664·180(notes), 같은 회차 형제 세트 1412·1413.
# 겹치지 않게 고른 것:
#  1) 이력 전체에서 한 사람의 개인 메일만 작성자·커미터 따로 고치고 주석 태그도 따라오게 (495·626 은 마지막 커밋 amend --author, 731 은 .mailmap 으로 표시만, 704 는 파일 지우기)
#  2) 다른 저장소를 하위 폴더로 이력째 들여오기(git subtree add 또는 read-tree --prefix) (686 은 관계없는 이력을 맨 위에 병합, 704 는 반대로 폴더 떼어내기, 서브모듈 세트들은 포인터)
#  3) main 이 앞서 갔어도 기준점은 그대로 두고 커밋만 하나로 정리(rebase --keep-base) (476 squash·--onto 는 기준을 옮김)
#  4) rebase 로 잃은 notes 를 옛 커밋에서 새 커밋으로 옮기고 notes.rewriteRef 로 앞으로는 따라오게 (664·180 은 notes 붙이기·push, 이력 재작성과의 관계는 없음)
#  5) 빠뜨린 커밋을 이력 중간에 끼워 넣기(rebase 목록의 break) (674 쪼개기, 741 변경을 앞 커밋으로 옮기기, 끼워 넣기는 없음)

IDENT = "git config --global user.name tester && git config --global user.email tester@example.com && git config --global init.defaultBranch main"
CLEAN = "rm -rf /srv/lab /var/tmp/.lab /tmp/_* ~/.gitconfig; mkdir -p /srv/lab /var/tmp/.lab; " + IDENT + "\n"
L = '/var/tmp/.lab'

# 1: 작성자 메일 고치기
S1 = CLEAN + r"""git init -q /srv/lab/proj && cd /srv/lab/proj
c() { GIT_AUTHOR_NAME="$1" GIT_AUTHOR_EMAIL="$2" GIT_COMMITTER_NAME="$3" GIT_COMMITTER_EMAIL="$4" GIT_AUTHOR_DATE="2026-10-0$5T10:00:00+0900" GIT_COMMITTER_DATE="2026-10-0$5T11:00:00+0900" git commit -qm "$6"; }
K='Kim Minji'; KL=kim@laptop.local; D='Dana Park'; DE=dana@example.com
w() { echo "$1 $(tr -dc a-z0-9 </dev/urandom | head -c 6)" >> "$2"; git add "$2"; }
w init README.md; c "$D" $DE "$D" $DE 1 '처음 구조'
w parser src.txt; c "$K" $KL "$K" $KL 2 '파서 추가'
w docs README.md; c "$D" $DE "$D" $DE 3 '설명 보강'
w fix src.txt; c "$K" $KL "$D" $DE 4 '파서 경계값 수정'
w cli cli.txt; c "$K" $KL "$K" $KL 5 '명령줄 도구'
GIT_COMMITTER_NAME="$D" GIT_COMMITTER_EMAIL=$DE git tag -a v1.0 -m '첫 릴리스'
w log cli.txt; c "$D" $DE "$K" $KL 6 '로그 옵션'
w test test.txt; c "$K" $KL "$K" $KL 7 '시험 추가'
git log --reverse --format='%T|%s|%an|%at|%ae|%cn|%ce' main | sed 's/kim@laptop.local/kim@example.com/g' > /var/tmp/.lab/1want
git log -1 --format='%T|%s' v1.0 > /var/tmp/.lab/1tag
"""
LOG1 = "git log --reverse --format='%T|%s|%an|%at|%ae|%cn|%ce' main"

# 2: 다른 저장소를 하위 폴더로
S2 = CLEAN + r"""git init -q /srv/lab/libjson && cd /srv/lab/libjson
for i in 1 2 3; do echo "/* json v$i $(tr -dc a-z0-9 </dev/urandom | head -c 6) */" >> json.c; echo "int json_v$i(void);" >> json.h; git add . && git commit -qm "libjson $i"; done
echo '# libjson' > README.md && git add . && git commit -qm 'libjson 설명'
git rev-parse HEAD > /var/tmp/.lab/2lib; git rev-parse 'HEAD^{tree}' > /var/tmp/.lab/2libtree
git init -q /srv/lab/app && cd /srv/lab/app
printf 'int main(void) { return 0; }\n' > main.c && echo '# app' > README.md && git add . && git commit -qm 'app 시작'
printf 'all:\n\tcc -o app main.c\n' > Makefile && git add . && git commit -qm 'Makefile'
git rev-parse HEAD > /var/tmp/.lab/2app
"""
A2 = '/srv/lab/app'

# 3: --keep-base
S3 = CLEAN + r"""git init -q --bare /srv/lab/origin.git
git clone -q /srv/lab/origin.git /srv/lab/_s 2>/dev/null && cd /srv/lab/_s
for i in 1 2 3; do echo "core $i" >> core.txt; git add . && git commit -qm "core $i"; done; git push -q origin main
git clone -q /srv/lab/origin.git /srv/lab/w 2>/dev/null && cd /srv/lab/w
git rev-parse HEAD > /var/tmp/.lab/3base
git switch -qc payment-retry
t=$(tr -dc a-z0-9 </dev/urandom | head -c 6)
echo "retry=3 # $t" > payment.txt && git add . && git commit -qm 'WIP'
echo "backoff=2" >> payment.txt && git commit -qam '재시도 간격'
sed -i 's/retry=3/retry=5/' payment.txt && git commit -qam 'fix typo'
echo "test retry $t" > payment_test.txt && git add . && git commit -qm 'tests'
git rev-parse 'HEAD^{tree}' > /var/tmp/.lab/3tree
cd /srv/lab/_s && for i in 4 5; do echo "core $i" >> core.txt; git commit -qam "core $i"; done; git push -q origin main; cd / && rm -rf /srv/lab/_s
cd /srv/lab/w && git fetch -q origin && git branch -f main origin/main
git rev-parse main > /var/tmp/.lab/3main
"""
W3 = '/srv/lab/w'

# 4: notes 와 rebase
S4 = CLEAN + r"""git init -q /srv/lab/rv && cd /srv/lab/rv
echo base > base.txt && git add . && git commit -qm base
git switch -qc topic
for s in '캐시 키 정리' '만료 시간 설정' '캐시 통계'; do
  echo "$s $(tr -dc a-z0-9 </dev/urandom | head -c 6)" >> cache.txt && git add . && git commit -qm "$s"
  git notes add -m "Reviewed-by: $(printf 'dana\njin\nminsu\n' | shuf -n 1)@example.com ($(tr -dc a-z0-9 </dev/urandom | head -c 5))"
done
git log --reverse --format='%s|%N' main..topic | grep . > /var/tmp/.lab/4want
git switch -q main && echo more > more.txt && git add . && git commit -qm 'main 진행'
git switch -q topic && git rebase -q main
git rev-parse 'topic^{tree}' > /var/tmp/.lab/4tree; git rev-parse main > /var/tmp/.lab/4main
"""
R4 = '/srv/lab/rv'
NOTES4 = "git log --reverse --format='%s|%N' main..topic | grep ."

# 5: 중간에 커밋 끼워 넣기
S5 = CLEAN + r"""git init -q /srv/lab/db && cd /srv/lab/db
echo '# db' > README.md && git add . && git commit -qm init
git switch -qc orders && mkdir -p migrations api
t=$(tr -dc a-z0-9 </dev/urandom | head -c 6)
echo "CREATE TABLE users (id INT PRIMARY KEY); -- $t" > migrations/001_users.sql && git add . && git commit -qm '스키마: users 표'
echo "CREATE TABLE orders (id INT PRIMARY KEY, user_id INT, created_at DATETIME); -- $t" > migrations/002_orders.sql && git add . && git commit -qm '스키마: orders 표'
echo "SELECT * FROM orders WHERE user_id = ? ORDER BY created_at -- $t" > api/orders_get.py && git add . && git commit -qm 'API: 주문 조회'
echo "INSERT INTO orders (user_id, created_at) VALUES (?, NOW()) -- $t" > api/orders_post.py && echo '- 주문 API' >> README.md && git add . && git commit -qm 'API: 주문 생성'
mkdir -p /srv/lab/inbox && echo "CREATE INDEX idx_orders_user_created ON orders (user_id, created_at); -- $t $(shuf -i 100-999 -n 1)" > /srv/lab/inbox/003_orders_index.sql
pid() { git show "$1" | git patch-id --stable | cut -d' ' -f1; }
git switch -q --detach orders~2 && cp /srv/lab/inbox/003_orders_index.sql migrations/ && git add . && git commit -qm '스키마: orders 인덱스'
{ for c in orders~3 orders~2 HEAD orders~1 orders; do echo "$(git log -1 --format=%s $c)|$(pid $c)"; done; } > /var/tmp/.lab/5want
git switch -q orders
git rev-parse main > /var/tmp/.lab/5main
"""
PIDS5 = 'cd /srv/lab/db && for c in $(git rev-list --reverse main..orders); do echo "$(git log -1 --format=%s $c)|$(git show $c | git patch-id --stable | cut -d" " -f1)"; done'

b = SetBuilder(1414, 'Git 이력 다듬기 심화 손연습 6: 이력 전체의 개인 메일 고치기, 다른 저장소를 하위 폴더로 들여오기, 기준점 그대로 커밋 합치기, rebase 로 잃은 메모 되찾기, 빠뜨린 커밋 끼워 넣기',
               '공개 전에 이력 전체에 남은 개인 메일을 작성자·커미터 따로 고치고 태그까지 따라오게 합니다. 다른 저장소를 하위 폴더로 이력째 들여오고, '
               'main 이 앞서 가도 리뷰 기준점은 그대로 둔 채 커밋을 하나로 합칩니다. rebase 뒤 사라진 리뷰 메모(notes)를 새 커밋으로 옮기고 앞으로는 따라오게 설정하며, '
               '빠뜨린 커밋을 이력 한가운데에 끼워 넣습니다.',
               'linux', 'Git', 49, 85, '🪡',
               [{"title": "git filter-branch 문서", "url": "https://git-scm.com/docs/git-filter-branch"},
                {"title": "git rebase 문서", "url": "https://git-scm.com/docs/git-rebase"},
                {"title": "git subtree 설명 (contrib)", "url": "https://github.com/git/git/blob/master/contrib/subtree/git-subtree.txt"},
                {"title": "git read-tree 문서", "url": "https://git-scm.com/docs/git-read-tree"},
                {"title": "git notes 문서", "url": "https://git-scm.com/docs/git-notes"}], 1414)
b.use_case = '저장소를 공개하거나 합치기 전, 또는 리뷰 중인 브랜치를 정리할 때 이력의 내용은 지키면서 모양과 정보만 바로잡을 수 있어요.'

# 1
b.nt('이력 전체에 남은 개인 메일을 고치고 태그도 따라오게 하기',
     '`/srv/lab/proj` 를 사외에 공개하기 전에 보니, **Kim Minji** 가 개인 노트북 메일 `kim@laptop.local` 로 남긴 커밋이 여럿 있습니다. 작성자(author)로 남은 것도 있고, 다른 사람의 커밋을 대신 반영한 커미터(committer)로 남은 것도 있습니다. '
     '`main` 의 **모든 커밋에서 이 메일을 `kim@example.com` 으로** 바꾸세요. 작성자와 커미터를 각각 따로 판단해 이 메일인 쪽만 바꾸고, 이름·작성 시각·메시지·파일 내용과 다른 사람(Dana Park)의 정보는 그대로 둡니다. '
     '`.mailmap` 처럼 보여 주기만 바꾸는 것이 아니라 이력 자체를 고쳐야 합니다. 주석 태그 `v1.0` 도 **고친 이력의 같은 커밋**을 가리키는 주석 태그(메시지 `첫 릴리스`)로 남아야 합니다.',
     '이력 전체의 커밋 정보를 환경 변수로 받아 고쳐 쓰는 `git filter-branch --env-filter` 가 있습니다(경고를 끄는 환경 변수도 문서에 있음). 작성자와 커미터는 서로 다른 변수입니다. '
     '태그는 이름을 그대로 두는 태그 이름 필터를 주어야 새 커밋으로 따라옵니다. 새로 쓰기 전 원래 ref 는 `refs/original/` 아래에 백업으로 남습니다.',
     r"""cd /srv/lab/proj
git log --format='%h %an <%ae> / %cn <%ce> %s' --all
export FILTER_BRANCH_SQUELCH_WARNING=1
git filter-branch -f --env-filter '
if [ "$GIT_AUTHOR_EMAIL" = kim@laptop.local ]; then GIT_AUTHOR_EMAIL=kim@example.com; export GIT_AUTHOR_EMAIL; fi
if [ "$GIT_COMMITTER_EMAIL" = kim@laptop.local ]; then GIT_COMMITTER_EMAIL=kim@example.com; export GIT_COMMITTER_EMAIL; fi
' --tag-name-filter cat -- --all
git log --format='%h %an <%ae> / %cn <%ce> %s' main
git cat-file -p v1.0 | head -6

# 확인이 끝나면 백업 ref 는 git update-ref -d refs/original/refs/heads/main 처럼 지운다
# --tag-name-filter cat 이 없으면 v1.0 은 고치기 전의 옛 커밋을 그대로 가리킨다""",
     S1, [chk('main 의 모든 커밋에서 메일만 바뀌고 나머지는 그대로다', f'cd /srv/lab/proj && [ "$({LOG1})" = "$(cat {L}/1want)" ]'),
          chk('브랜치와 태그 어디에도 개인 메일이 남지 않았다', 'cd /srv/lab/proj && ! git log $(git for-each-ref --format="%(refname)" refs/heads refs/tags) --format="%ae %ce" | grep -q laptop'),
          chk('v1.0 은 고친 이력의 같은 커밋을 가리키는 주석 태그다', f'cd /srv/lab/proj && [ "$(git cat-file -t v1.0)" = tag ] && [ "$(git tag -l --format="%(contents:subject)" v1.0)" = "첫 릴리스" ] && git merge-base --is-ancestor "v1.0^{{commit}}" main && [ "$(git log -1 --format="%T|%s" "v1.0^{{commit}}")" = "$(cat {L}/1tag)" ] && ! git log -1 --format="%ae %ce" "v1.0^{{commit}}" | grep -q laptop')])
# 2
b.nt('다른 저장소를 하위 폴더로 이력째 들여오기',
     f'`{A2}` 에서 쓰던 라이브러리를 별도 저장소 `/srv/lab/libjson` 에서 관리했는데, 이제 하나로 합치기로 했습니다. **libjson 의 `main` 전체를 `{A2}` 의 `vendor/libjson/` 폴더로** 들여오세요. '
     '서브모듈로 연결하는 것도, 파일만 복사하는 것도 아니고 **libjson 의 커밋 이력이 app 이력에 함께 들어와야** 합니다(나중에 `git log` 로 라이브러리의 옛 커밋을 볼 수 있게). '
     'app 의 원래 파일(`main.c`, `Makefile`, `README.md`)은 그대로 맨 위에 남아야 하고, libjson 의 파일이 맨 위에 섞이면 안 됩니다.',
     '두 이력을 병합하되 상대 쪽 파일을 하위 폴더에 놓는 방법이 필요합니다. git 에 함께 들어 있는 `git subtree` 의 add 명령이 이 일을 한 번에 하고(`git subtree --prefix` 로 들어갈 폴더를 정함), '
     '직접 하려면 상대 브랜치를 받아 와서 "병합은 하되 내용은 우리 것 그대로"로 시작한 뒤 상대 트리를 하위 폴더로 읽어 들이는 명령(`read-tree --prefix`)을 씁니다.',
     f"""cd {A2}
git subtree add --prefix=vendor/libjson /srv/lab/libjson main
git log --oneline --graph | head -10
ls vendor/libjson

# 직접 하는 방법:
#   git fetch /srv/lab/libjson main
#   git merge -s ours --no-commit --allow-unrelated-histories FETCH_HEAD
#   git read-tree --prefix=vendor/libjson/ -u FETCH_HEAD
#   git commit -m 'libjson 을 vendor/libjson 으로 들여오기'
# --squash 를 주면 이력 없이 한 커밋으로만 들어온다""",
     S2, [chk('vendor/libjson 의 내용이 libjson 과 똑같다', f'cd {A2} && [ "$(git rev-parse HEAD:vendor/libjson 2>/dev/null)" = "$(cat {L}/2libtree)" ]'),
          chk('libjson 과 app 의 커밋이 모두 이력에 들어 있다', f'cd {A2} && git merge-base --is-ancestor "$(cat {L}/2lib)" HEAD && git merge-base --is-ancestor "$(cat {L}/2app)" HEAD'),
          chk('app 의 원래 파일은 그대로이고 맨 위에 라이브러리 파일이 없다', f'cd {A2} && git diff --quiet "$(cat {L}/2app)" HEAD -- . ":(exclude)vendor" && ! git cat-file -e HEAD:json.c 2>/dev/null && git diff HEAD --quiet && [ -f vendor/libjson/json.h ]')])
# 3
b.nt('main 이 앞서 갔어도 기준점은 그대로 두고 커밋 하나로 합치기',
     f'`{W3}` 의 `payment-retry` 브랜치(커밋 4개: `WIP`, `재시도 간격`, `fix typo`, `tests`)는 리뷰 중입니다. 리뷰어가 "커밋을 하나로 합쳐 달라, 다만 **갈라져 나온 지점은 그대로** 두어 달라(main 의 새 변경을 섞으면 다시 처음부터 봐야 한다)"고 했습니다. '
     f'그사이 `main` 은 커밋 두 개가 더 앞서 있습니다. `payment-retry` 를 **원래 갈라진 커밋 바로 위의 커밋 하나**로 정리하고 메시지를 `결제 재시도 추가` 로 하세요. 파일 내용은 지금과 같아야 하고, `main` 은 건드리지 않습니다.',
     '`git rebase -i main` 을 그냥 하면 기준이 main 의 최신 커밋으로 옮겨집니다. rebase 에는 "기준은 지금 갈라진 지점 그대로" 로 하는 옵션이 있습니다(문서 git rebase). '
     '대화형 목록은 `GIT_SEQUENCE_EDITOR` 에 sed 를 주어 고칠 수 있습니다. 갈라진 지점은 `git merge-base` 로 볼 수 있습니다.',
     f"""cd {W3}
git merge-base main payment-retry
GIT_SEQUENCE_EDITOR="sed -i '2,\\$ s/^pick/fixup/'" git rebase -i --keep-base main
git commit --amend -q -m '결제 재시도 추가'
git log --oneline --graph --all | head -8

# git reset --soft $(git merge-base main HEAD) 뒤 git commit 으로 합쳐도 결과는 같다""",
     S3, [chk('갈라진 지점 바로 위의 커밋 하나다', f'cd {W3} && [ "$(git rev-parse payment-retry~1)" = "$(cat {L}/3base)" ] && [ "$(git rev-list --count $(cat {L}/3base)..payment-retry)" = 1 ]'),
          chk('메시지와 파일 내용이 맞다', f'cd {W3} && [ "$(git log -1 --format=%s payment-retry)" = "결제 재시도 추가" ] && [ "$(git rev-parse "payment-retry^{{tree}}")" = "$(cat {L}/3tree)" ]'),
          chk('main 은 그대로다', f'cd {W3} && [ "$(git rev-parse main)" = "$(cat {L}/3main)" ] && [ "$(git rev-parse origin/main)" = "$(cat {L}/3main)" ]')])
# 4
b.nt('rebase 로 사라진 리뷰 메모를 되찾고 앞으로는 따라오게 하기',
     f'`{R4}` 의 `topic` 브랜치 커밋 3개에는 리뷰어가 `git notes` 로 단 메모(`Reviewed-by: ...`)가 하나씩 있었습니다. 방금 `git rebase main` 으로 topic 을 main 위로 옮겼더니 **새 커밋에서 메모가 모두 사라졌습니다**. '
     '(1) 옛 커밋에 붙어 있던 메모를 각각 **대응하는 새 커밋**에 다시 붙이세요(내용은 한 글자도 바꾸지 않음). (2) 앞으로 이 저장소에서 rebase 나 `commit --amend` 로 커밋을 고쳐 쓰면 **메모가 새 커밋으로 자동으로 따라오게** 설정하세요. topic 의 커밋과 내용은 지금 그대로 둡니다.',
     '옛 커밋은 사라지지 않았습니다. 브랜치가 rebase 전에 가리키던 곳은 reflog(`topic@{1}`)로 찾을 수 있습니다. 메모를 다른 커밋으로 복사하는 notes 하위 명령이 있고, '
     '고쳐 쓸 때 어떤 notes 를 옮길지 정하는 설정이 있습니다(문서 git notes 의 CONFIGURATION, 기본값으로는 꺼져 있음).',
     f"""cd {R4}
git log --oneline topic@{{1}} -4
git rev-list --reverse topic@{{1}} ^main > /tmp/old
git rev-list --reverse topic ^main > /tmp/new
paste -d' ' /tmp/old /tmp/new | while read o n; do git notes copy $o $n; done
git config notes.rewriteRef refs/notes/commits
git log --format='%h %s%n  %N' main..topic

# notes.rewrite.rebase 와 notes.rewrite.amend 는 기본이 true 지만 notes.rewriteRef 를 정하지 않으면 아무것도 옮기지 않는다
# 옛 커밋에서 main 에 이미 있던 base 는 ^main 으로 빠진다""",
     S4, [chk('새 커밋마다 원래 메모가 붙어 있다', f'cd {R4} && [ "$({NOTES4})" = "$(cat {L}/4want)" ]'),
          chk('topic 의 커밋과 내용은 그대로다', f'cd {R4} && [ "$(git rev-parse "topic^{{tree}}")" = "$(cat {L}/4tree)" ] && [ "$(git rev-parse main)" = "$(cat {L}/4main)" ] && [ "$(git rev-list --count main..topic)" = 3 ] && git merge-base --is-ancestor main topic'),
          chk('다시 rebase 해도 메모가 따라온다', f'rm -rf /tmp/_c; cp -a {R4} /tmp/_c && cd /tmp/_c && git switch -q topic 2>/dev/null; git rebase -q -f main >/dev/null 2>&1 && w=$({NOTES4}); cd /; rm -rf /tmp/_c; [ "$w" = "$(cat {L}/4want)" ]'),
          chk('amend 로 고쳐 써도 메모가 따라온다', f'rm -rf /tmp/_c; cp -a {R4} /tmp/_c && cd /tmp/_c && git switch -q topic 2>/dev/null; git commit -q --amend -m changed >/dev/null 2>&1 && w=$(git notes show HEAD 2>/dev/null); cd /; rm -rf /tmp/_c; [ "$w" = "$(tail -1 {L}/4want | cut -d"|" -f2-)" ]')])
# 5
b.nt('빠뜨린 커밋을 이력 한가운데에 끼워 넣기',
     '`/srv/lab/db` 의 `orders` 브랜치에는 `스키마: users 표` → `스키마: orders 표` → `API: 주문 조회` → `API: 주문 생성` 네 커밋이 있습니다. 리뷰에서 "주문 조회 API 가 쓰는 인덱스를 만드는 마이그레이션이 빠졌다"는 지적을 받았습니다. '
     '받은 파일 `/srv/lab/inbox/003_orders_index.sql` 을 `migrations/003_orders_index.sql` 로 추가하는 커밋(메시지 `스키마: orders 인덱스`)을 **`스키마: orders 표` 바로 다음, `API: 주문 조회` 바로 앞**에 끼워 넣으세요. '
     '다른 네 커밋은 메시지와 변경 내용이 그대로여야 하고(새 파일이 뒤 커밋에 섞여 들어가면 안 됨), `main` 은 건드리지 않습니다.',
     '대화형 rebase 의 목록에는 `pick` 말고도 그 자리에서 **멈추기만** 하는 명령과, 커밋을 적용한 뒤 멈추는 명령이 있습니다. 멈춘 자리에서 새 커밋을 만들고 이어 가면 그 커밋이 그 위치에 들어갑니다. '
     '목록은 `GIT_SEQUENCE_EDITOR` 에 sed 를 주어 고칠 수 있습니다.',
     r"""cd /srv/lab/db
git log --oneline main..orders
GIT_SEQUENCE_EDITOR="sed -i '2a break'" git rebase -i main
cp /srv/lab/inbox/003_orders_index.sql migrations/
git add migrations/003_orders_index.sql
git commit -q -m '스키마: orders 인덱스'
git rebase --continue
git log --oneline --stat main..orders

# 목록 둘째 줄(pick 스키마: orders 표) 뒤에 break 를 넣었다. 그 줄을 edit 로 바꿔도 같은 자리에서 멈춘다""",
     S5, [chk('커밋 다섯 개가 바라는 순서로 있다', 'cd /srv/lab/db && [ "$(git log --reverse --format=%s main..orders | tr "\\n" "/")" = "스키마: users 표/스키마: orders 표/스키마: orders 인덱스/API: 주문 조회/API: 주문 생성/" ]'),
          chk('커밋마다 변경 내용이 맞다', f'[ "$({PIDS5})" = "$(cat {L}/5want)" ]'),
          chk('main 은 그대로이고 작업 폴더가 깨끗하다', f'cd /srv/lab/db && [ "$(git rev-parse main)" = "$(cat {L}/5main)" ] && git merge-base --is-ancestor main orders && [ "$(git symbolic-ref -q --short HEAD)" = orders ] && git diff HEAD --quiet')])

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    4: '''cd /srv/lab/rv

# rebase 전의 커밋 셋과 지금의 커밋 셋을 나란히 본다. 메시지가 같은 것끼리 짝이다
git log --oneline -3 'topic@{1}'
git log --oneline -3 topic

''' + EX + '''# 짝마다 옛 커밋의 메모를 새 커밋으로 복사한다
git notes copy 3426ca5 e110510
git notes copy 9e508f4 6f996f7
git notes copy 424e739 84e4f18

# 앞으로는 rebase 와 amend 때 메모가 따라오게 한다
git config notes.rewriteRef refs/notes/commits
git log --format='%h %s%n  %N' main..topic

# notes.rewrite.rebase 와 notes.rewrite.amend 는 기본이 true 지만 notes.rewriteRef 를 정하지 않으면 아무것도 옮기지 않는다''',
})

if __name__ == '__main__':
    preview(b)
