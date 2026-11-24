import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 625: 포크와 upstream 으로 기여하기. 근거: docs/research/content_gap_2026-11-19/gap_git.md 필수(팀 흐름·포크·upstream 동기화)
# 샌드박스 linux. 원본 저장소(/tmp/upstream.git), 내 포크(/tmp/fork.git), 내 작업 폴더(/tmp/work)를 로컬 bare 저장소로 흉내 낸다.
# /tmp/maint 는 원본 관리자의 작업 폴더다(원본에 새 커밋을 올리는 역할).

BASE = """git config --global user.name tester && git config --global user.email tester@example.com && git config --global init.defaultBranch main
rm -rf /tmp/upstream.git /tmp/fork.git /tmp/work /tmp/maint /tmp/*.txt
git init -q --bare /tmp/upstream.git
git clone -q /tmp/upstream.git /tmp/maint 2>/dev/null
cd /tmp/maint && printf 'app\\n' > README.md && git add . && git commit -qm 'init' && git push -q origin main
git clone -q --bare /tmp/upstream.git /tmp/fork.git
git clone -q /tmp/fork.git /tmp/work
cd /tmp/maint && printf 'v2\\n' >> README.md && git commit -qam 'update readme' && printf 'x\\n' > api.txt && git add api.txt && git commit -qm 'add api' && git push -q origin main
cd /tmp
"""
ADD_UP = "git -C /tmp/work remote add upstream /tmp/upstream.git\n"
SYNCED = ADD_UP + "cd /tmp/work && git fetch -q upstream && git merge -q --ff-only upstream/main && git push -q origin main && cd /tmp\n"
FEATURE = "cd /tmp/work && git switch -q -c feature/login && printf 'login\\n' > login.txt && git add login.txt && git commit -qm 'add login' && git push -q -u origin feature/login 2>/dev/null && cd /tmp\n"
UP_AHEAD = "cd /tmp/maint && printf 'typo fixed\\n' > typo.txt && git add typo.txt && git commit -qm 'fix typo' && git push -q origin main && cd /tmp\n"
MERGED = ("cd /tmp/maint && git fetch -q /tmp/fork.git feature/login && git merge -q --no-ff -m 'Merge pull request #1 from tester/feature/login' FETCH_HEAD && git push -q origin main && cd /tmp\n")

S1 = BASE + "true"
S2 = BASE + ADD_UP + "true"
S4 = BASE + SYNCED + "true"
S5 = BASE + SYNCED + FEATURE + UP_AHEAD + "true"
S6 = BASE + SYNCED + FEATURE + MERGED + "true"

UP = 'git --git-dir=/tmp/upstream.git'
FK = 'git --git-dir=/tmp/fork.git'

b = SetBuilder(625, '포크와 upstream 으로 기여하기: 원본 따라가기, 기능 브랜치로 PR 준비, 앞서간 원본 위로 다시 올리기, 병합 뒤 정리',
               '오픈소스나 권한이 나뉜 팀에서는 원본 저장소에 직접 push 하지 못하고, 내 사본(포크)에 올린 브랜치로 PR(병합 요청)을 보냅니다. 원본을 upstream 으로 연결하고, 원본의 새 커밋을 받아 내 포크를 맞추고, 기능 브랜치를 올리고, 그 사이 원본이 앞서가면 브랜치를 다시 올리고, PR 이 병합된 뒤 정리하는 흐름을 로컬 저장소로 직접 해 봅니다.',
               'linux', 'Git', 15, 990, '🍴',
               [{"title": "Pro Git: 프로젝트에 기여하기", "url": "https://git-scm.com/book/ko/v2/GitHub-%ED%94%84%EB%A1%9C%EC%A0%9D%ED%8A%B8%EC%97%90-%EA%B8%B0%EC%97%AC%ED%95%98%EA%B8%B0"}, {"title": "git push 문서", "url": "https://git-scm.com/docs/git-push"}, {"title": "git remote 문서", "url": "https://git-scm.com/docs/git-remote"}], 9)

b.nt('원본을 upstream 으로 연결하기', '원본 프로젝트 `/tmp/upstream.git` 을 포크해 내 사본 `/tmp/fork.git` 을 만들었고, 그 포크를 `/tmp/work` 에 복제했습니다. 지금 `/tmp/work` 의 원격은 내 포크(`origin`)뿐입니다. 원본의 새 커밋을 받을 수 있도록 `/tmp/work` 에 원본 저장소를 **`upstream` 이라는 이름의 원격**으로 추가하세요. (`origin` 은 그대로)',
     '원격을 추가하는 하위 명령에 이름과 주소를 차례로 줍니다. 결과는 `git remote -v` 로 확인하세요.',
     "cd /tmp/work\ngit remote add upstream /tmp/upstream.git\ngit remote -v\n\n# origin = 내가 push 할 수 있는 포크, upstream = 읽기만 하는 원본. 이름은 관례일 뿐이지만 대부분의 안내가 이 이름을 쓴다",
     S1, [chk('upstream 이 원본을 가리킨다', '[ "$(git -C /tmp/work remote get-url upstream 2>/dev/null | sed -e "s#^file://##" -e "s#/*\\$##")" = /tmp/upstream.git ]'),
          chk('origin 은 그대로 포크다', '[ "$(git -C /tmp/work remote get-url origin)" = /tmp/fork.git ]')])

b.nt('원본에 새로 생긴 커밋 보기', '`/tmp/work` 에 `upstream` 원격이 연결돼 있습니다. 포크한 뒤로 원본에 커밋이 더 올라왔습니다. 원본의 최신 상태를 받아 오되 **내 main 에는 아직 합치지 말고**, 원본 main 에만 있고 내 main 에는 없는 커밋의 **제목**을 최신순으로 한 줄에 하나씩 `/tmp/new.txt` 에 저장하세요.',
     '먼저 upstream 의 내용을 받아 오기만 하는 명령을 쓰세요. 그다음 `git log` 에 "내 main 에는 없고 upstream/main 에는 있는" 범위를 주고, 제목만 나오게 형식을 정하세요.',
     "cd /tmp/work\ngit fetch upstream\ngit log --format=%s main..upstream/main > /tmp/new.txt\ncat /tmp/new.txt\n\n# A..B 는 B 에는 있고 A 에는 없는 커밋이다. fetch 는 upstream/main 만 움직이고 내 main 은 건드리지 않는다",
     S2, [chk('커밋 목록이 맞다', '[ "$(cat /tmp/new.txt)" = "$(printf "add api\\nupdate readme")" ]'),
          chk('내 main 은 아직 그대로다', '[ "$(git -C /tmp/work rev-parse main)" = "$(' + FK + ' rev-parse main)" ]')])

b.nt('내 main 을 원본에 맞추고 포크에도 올리기', '이제 `/tmp/work` 의 main 을 원본(`upstream`) main 과 같게 만들고, 그 결과를 내 포크(`origin`)의 main 에도 올리세요. 내 main 에는 따로 만든 커밋이 없으므로 병합 커밋 없이 앞으로 당기기만 하면 됩니다.',
     '받아 온 원본 main 으로 내 main 을 앞으로 당기는(fast-forward) 방법을 쓰세요. 그다음 포크로 push 합니다.',
     "cd /tmp/work\ngit fetch upstream\ngit switch main\ngit merge --ff-only upstream/main\ngit push origin main\n\n# --ff-only 는 앞으로 당길 수 없으면(내 main 에 다른 커밋이 있으면) 멈춘다. 그때 원인을 보고 rebase 할지 정한다",
     S2, [chk('내 main 이 원본 main 과 같다', '[ "$(git -C /tmp/work rev-parse main)" = "$(' + UP + ' rev-parse main)" ]'),
          chk('포크 main 도 원본 main 과 같다', '[ "$(' + FK + ' rev-parse main)" = "$(' + UP + ' rev-parse main)" ]')])

b.nt('기능 브랜치로 PR 준비하기', '`/tmp/work` 의 main 은 원본과 같은 최신 상태입니다. 원본에 보낼 기능은 main 이 아니라 **기능 브랜치**에서 만듭니다. main 에서 `feature/login` 브랜치를 만들어 `login.txt`(내용 `login`)를 추가하고 제목이 `add login` 인 커밋을 만든 뒤, 그 브랜치를 **내 포크에 올리면서 추적 연결**까지 하세요. (원본에는 올리지 않습니다)',
     '브랜치를 만들며 옮겨 가고, 커밋한 뒤, 처음 push 할 때 추적 연결 옵션을 함께 주세요.',
     "cd /tmp/work\ngit switch -c feature/login\nprintf 'login\\n' > login.txt\ngit add login.txt\ngit commit -m 'add login'\ngit push -u origin feature/login\n\n# 실제로는 이어서 GitHub·GitLab 화면에서 포크의 feature/login 을 원본 main 으로 보내는 PR(MR)을 만든다",
     S4, [chk('포크에 기능 브랜치가 있고 마지막 커밋 제목이 맞다', '[ "$(' + FK + ' log -1 --format=%s feature/login 2>/dev/null)" = "add login" ]'),
          chk('기능 브랜치가 최신 원본 main 에서 갈라졌다', '[ "$(' + FK + ' rev-parse feature/login~1 2>/dev/null)" = "$(' + UP + ' rev-parse main)" ]'),
          chk('기능 브랜치에 login.txt 가 있다', '[ "$(' + FK + ' show feature/login:login.txt 2>/dev/null)" = login ]'),
          chk('원본에는 올리지 않았다', '! ' + UP + ' rev-parse --verify -q feature/login >/dev/null'),
          chk('로컬 브랜치가 포크의 브랜치를 추적한다', '[ "$(git -C /tmp/work rev-parse --abbrev-ref feature/login@{upstream} 2>/dev/null)" = origin/feature/login ]')])

b.nt('앞서간 원본 위로 브랜치 다시 올리기', 'PR 을 기다리는 사이 원본 main 에 새 커밋(`fix typo`)이 올라왔고, 관리자가 "최신 main 위로 다시 올려 달라"고 했습니다. `/tmp/work` 의 `feature/login` 을 **최신 원본 main 위로 rebase** 하고, 포크의 `feature/login` 을 갱신하세요. 이미 올린 브랜치의 이력이 바뀌므로 강제 push 가 필요한데, 그 사이 다른 사람이 포크 브랜치에 올린 것이 있으면 덮어쓰지 않는 **안전한 강제 push** 를 쓰세요. (병합 커밋을 만들지 않습니다)',
     '먼저 원본을 받아 오고, 기능 브랜치에서 받아 온 원본 main 을 기준으로 rebase 하세요. 강제 push 옵션 중 원격이 내가 아는 상태일 때만 덮어쓰는 것을 고르세요.',
     "cd /tmp/work\ngit fetch upstream\ngit switch feature/login\ngit rebase upstream/main\ngit push --force-with-lease origin feature/login\n\n# --force-with-lease 는 원격 브랜치가 내가 마지막으로 본 위치일 때만 덮어쓴다. --force 는 확인 없이 덮어써 남의 커밋을 지울 수 있다",
     S5, [chk('포크 브랜치가 최신 원본 main 위에 있다', '[ "$(' + FK + ' rev-parse feature/login~1 2>/dev/null)" = "$(' + UP + ' rev-parse main)" ]'),
          chk('기능 커밋이 그대로 남아 있다', '[ "$(' + FK + ' log -1 --format=%s feature/login)" = "add login" ] && [ "$(' + FK + ' show feature/login:login.txt)" = login ]'),
          chk('병합 커밋이 없다', '[ "$(' + FK + ' rev-list --merges --count feature/login)" = 0 ]')])

b.nt('PR 이 병합된 뒤 정리하기', '관리자가 PR 을 병합해 원본 main 에 `feature/login` 의 내용이 들어갔습니다. `/tmp/work` 의 main 을 원본 main 에 맞추고 포크 main 에도 올린 뒤, 다 쓴 `feature/login` 브랜치를 **로컬과 포크 양쪽에서** 지우세요.',
     '동기화는 앞 문제와 같은 순서입니다. 원격 브랜치를 지우는 것도 push 의 한 형태입니다.',
     "cd /tmp/work\ngit switch main\ngit fetch upstream\ngit merge --ff-only upstream/main\ngit push origin main\ngit branch -d feature/login\ngit push origin --delete feature/login\n\n# branch -d 는 병합된 브랜치만 지운다(안전). 병합 커밋으로 들어갔으므로 main 에 포함돼 있어 -d 로 지워진다",
     S6, [chk('내 main 이 원본 main 과 같다', '[ "$(git -C /tmp/work rev-parse main)" = "$(' + UP + ' rev-parse main)" ]'),
          chk('포크 main 도 원본 main 과 같다', '[ "$(' + FK + ' rev-parse main)" = "$(' + UP + ' rev-parse main)" ]'),
          chk('로컬 기능 브랜치가 없다', '! git -C /tmp/work rev-parse --verify -q refs/heads/feature/login >/dev/null'),
          chk('포크의 기능 브랜치가 없다', '! ' + FK + ' rev-parse --verify -q refs/heads/feature/login >/dev/null')])

b.choice('origin 과 upstream', '포크로 기여하는 작업 폴더에서 `origin` 과 `upstream` 의 관례적인 역할로 알맞은 것은?', '어느 쪽에 내가 쓰기 권한이 있는지 생각해 보세요.',
         ['origin 은 push 하는 내 포크, upstream 은 받아만 오는 원본', 'origin 은 받아만 오는 원본, upstream 은 push 하는 내 포크', '둘 다 내 포크이고 이름만 다르게 붙인 별칭이다', '둘 다 원본이고 upstream 은 백업용 주소다'], 0,
         '포크를 복제하면 origin 이 내 포크가 됩니다. 원본은 쓰기 권한이 없으니 upstream 으로 추가해 fetch 만 하고, 내 작업은 origin 에 push 한 뒤 PR 로 보냅니다.')

b.choice('리뷰 지적을 반영할 때', 'PR 을 보냈더니 리뷰어가 수정을 요청했습니다. 가장 일반적인 반영 방법은?', 'PR 은 특정 커밋이 아니라 브랜치를 가리킵니다.',
         ['같은 기능 브랜치에 커밋을 더해 포크에 push 한다', 'PR 을 닫고 다른 이름의 브랜치로 새 PR 을 만든다', '원본 main 에 직접 수정 커밋을 push 한다', '리뷰어에게 수정한 파일을 따로 보내 반영을 부탁한다'], 0,
         'PR 은 브랜치를 가리키므로 같은 브랜치에 커밋을 더해 push 하면 PR 에 자동으로 반영됩니다. 이력을 정리하라는 요청이 있으면 rebase 후 --force-with-lease 로 올립니다.')

b.choice('force-with-lease 를 쓰는 이유', '이미 올린 기능 브랜치를 rebase 한 뒤 `--force` 대신 `--force-with-lease` 로 push 하는 이유로 알맞은 것은?', '두 옵션 모두 이력을 덮어씁니다. 차이는 덮어쓰기 전에 무엇을 확인하느냐입니다.',
         ['원격이 내가 마지막으로 본 상태일 때만 덮어써 남의 커밋을 보호한다', '강제 push 를 해도 원격의 이전 커밋을 영원히 보관해 준다', '권한이 없는 원본 저장소에도 강제로 push 할 수 있게 해 준다', 'rebase 로 생긴 충돌을 push 하면서 자동으로 풀어 준다'], 0,
         '`--force-with-lease` 는 원격 브랜치가 내가 마지막으로 fetch 한 위치와 같을 때만 덮어씁니다. 그 사이 다른 사람이 push 했다면 거절되므로 남의 커밋을 지우는 사고를 막습니다.')

b.fill('안전한 강제 push', '포크의 `feature/login` 을 덮어쓰되, 그 사이 다른 사람이 올린 커밋이 있으면 거절되게 하려 합니다. 빈칸을 채우세요.', '덮어쓰기 전에 원격이 내가 본 상태인지 확인하는 옵션입니다.',
       'git push --{0} origin feature/login', ['force-with-lease', 'force', 'set-upstream', 'all'], [0],
       '`--force-with-lease` 는 원격이 예상한 위치일 때만 덮어씁니다. `--force` 는 확인 없이 덮어쓰고, `--set-upstream` 은 추적 연결, `--all` 은 모든 브랜치를 올립니다.')

b.order('포크로 기여하는 흐름', '처음 보는 오픈소스 프로젝트에 수정 하나를 기여하려 합니다. 원본에 쓰기 권한은 없습니다. 올바른 순서로 놓으세요.', '내 사본이 있어야 복제할 수 있고, 올린 브랜치가 있어야 병합을 요청할 수 있습니다.',
        ['기능 브랜치에서 커밋하고 포크에 push 한다', '포크를 내 PC 로 복제한다', '원본을 포크해 내 계정에 사본을 만든다', '포크의 브랜치로 원본에 PR 을 만든다', '작업 전에 원본을 upstream 원격으로 추가해 최신 상태를 받을 준비를 한다'], [2, 1, 4, 0, 3],
        '포크 → 복제 → upstream 추가 → 기능 브랜치 작업·push → PR 순서입니다. upstream 을 먼저 연결해 두어야 작업 전에 원본의 최신 상태를 받아 브랜치를 만들 수 있습니다.')

if __name__ == '__main__':
    preview(b)
