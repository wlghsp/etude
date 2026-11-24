import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 627: Git 서브모듈 손연습. 근거: docs/research/content_gap_2026-11-19/gap_git.md 필수(서브모듈 손연습). 172·321 의 한 줄 퀴즈를 실제로 해 본다.
# 샌드박스 linux. 공용 라이브러리(/tmp/lib.git)와 앱(/tmp/app.git)을 로컬 bare 저장소로 흉내 낸다.
# Git 2.34.1(보안 패치)은 로컬 경로 서브모듈을 기본으로 막아서(transport 'file' not allowed) setup 에서 protocol.file.allow=always 를 켠다.

BASE = """git config --global user.name tester && git config --global user.email tester@example.com && git config --global init.defaultBranch main
git config --global protocol.file.allow always
rm -rf /tmp/lib.git /tmp/app.git /tmp/libdev /tmp/app /tmp/work /tmp/mate /tmp/*.txt /tmp/*.log
git init -q --bare /tmp/lib.git
git clone -q /tmp/lib.git /tmp/libdev 2>/dev/null
cd /tmp/libdev && printf 'lib v1\\n' > VERSION && git add . && git commit -qm 'lib v1' && git push -q origin main
git init -q --bare /tmp/app.git
git clone -q /tmp/app.git /tmp/app 2>/dev/null
cd /tmp/app && printf 'app\\n' > README.md && git add . && git commit -qm 'init' && git push -q origin main
cd /tmp
"""
WITH_SUB = "cd /tmp/app && git submodule -q add /tmp/lib.git libs/lib && git commit -qm 'add lib submodule' && git push -q origin main && cd /tmp\n"
LIB_V2 = "cd /tmp/libdev && printf 'lib v2\\n' > VERSION && git commit -qam 'lib v2' && git push -q origin main && cd /tmp\n"
CLONED = "git clone -q --recurse-submodules /tmp/app.git /tmp/work 2>/dev/null\n"
MATE_BUMP = ("git clone -q --recurse-submodules /tmp/app.git /tmp/mate 2>/dev/null && cd /tmp/mate && git submodule -q update --remote libs/lib && git add libs/lib && git commit -qm 'bump lib to v2' && git push -q origin main\n"
             "cd /tmp/work && git pull -q origin main 2>/dev/null; cd /tmp\n")

S1 = BASE + "true"
S2 = BASE + WITH_SUB + "true"
S3 = BASE + WITH_SUB + LIB_V2 + "true"
S4 = BASE + WITH_SUB + CLONED + LIB_V2 + MATE_BUMP + "true"
S5 = BASE + """cat > /tmp/sub_status.log <<'EOF'
 6f1c2d3a4b5c6d7e8f9a0b1c2d3e4f5a6b7c8d9e libs/auth (v1.4.0)
-0a1b2c3d4e5f6a7b8c9d0e1f2a3b4c5d6e7f8a9b libs/metrics
+9e8d7c6b5a4f3e2d1c0b9a8f7e6d5c4b3a2f1e0d libs/ui (v2.0.1-3-g9e8d7c6)
 1234567890abcdef1234567890abcdef12345678 vendor/proto (heads/main)
EOF
true"""
S6 = BASE + WITH_SUB + "true"

LIBHEAD = 'git --git-dir=/tmp/lib.git rev-parse main'
GITLINK = lambda repo, rev: f"git -C {repo} ls-tree {rev} libs/lib | awk '$1==\"160000\" {{print $3}}'"

b = SetBuilder(627, 'Git 서브모듈 손연습: 추가하기, 함께 복제하기, 새 버전으로 올리기, 팀원이 올린 버전 맞추기, 상태 읽기, 제거하기',
               '여러 저장소가 같이 쓰는 공용 라이브러리를 서브모듈로 넣으면, 부모 저장소는 라이브러리 파일이 아니라 **어느 커밋을 쓰는지(포인터)** 만 기록합니다. 서브모듈을 추가하고, 서브모듈째 복제하고, 라이브러리의 새 버전으로 포인터를 올리고, 팀원이 바꾼 포인터에 내 폴더를 맞추고, 상태 출력을 읽고, 서브모듈을 제거합니다. 이 실습은 원격을 로컬 경로(`/tmp/*.git`)로 흉내 내므로, 로컬 경로 서브모듈을 막는 보안 기본값을 미리 풀어 두었습니다(`protocol.file.allow`).',
               'linux', 'Git', 49, 992, '🧩',
               [{"title": "Pro Git: 서브모듈", "url": "https://git-scm.com/book/ko/v2/Git-%EB%8F%84%EA%B5%AC-%EC%84%9C%EB%B8%8C%EB%AA%A8%EB%93%88"}, {"title": "git submodule 문서", "url": "https://git-scm.com/docs/git-submodule"}], 3)

b.nt('서브모듈 추가하기', '`/tmp/app` 에 공용 라이브러리 저장소 `/tmp/lib.git` 을 **`libs/lib` 경로의 서브모듈**로 추가하고, 제목이 `add lib submodule` 인 커밋을 만드세요. (push 는 하지 않습니다)',
     '서브모듈 명령에 저장소 주소와 넣을 경로를 줍니다. 추가하면 설정 파일 하나와 경로 하나가 함께 스테이징됩니다.',
     "cd /tmp/app\ngit submodule add /tmp/lib.git libs/lib\ngit status --short\ngit commit -m 'add lib submodule'\n\n# .gitmodules 에 경로와 주소가 기록되고, libs/lib 은 파일이 아니라 커밋 해시 하나(모드 160000)로 기록된다",
     S1, [chk('커밋한 .gitmodules 에 경로와 주소가 있다', 'git -C /tmp/app show HEAD:.gitmodules > /tmp/gm.txt 2>/dev/null && git config -f /tmp/gm.txt --get-regexp "^submodule\\..*\\.path$" | grep -q " libs/lib$" && git config -f /tmp/gm.txt --get-regexp "^submodule\\..*\\.url$" | grep -q " /tmp/lib.git$"'),
          chk('커밋에 서브모듈 포인터가 들어 있다', '[ "$(' + GITLINK('/tmp/app', 'HEAD') + ')" = "$(' + LIBHEAD + ')" ]'),
          chk('커밋 제목이 맞다', '[ "$(git -C /tmp/app log -1 --format=%s)" = "add lib submodule" ]')])

b.nt('서브모듈째 복제하기', '`/tmp/app.git` 에는 서브모듈 `libs/lib` 이 들어 있습니다. 이 저장소를 `/tmp/work` 로 복제하되, **서브모듈의 파일까지** 받아 `/tmp/work/libs/lib/VERSION` 이 보이게 하세요. (그냥 복제하면 `libs/lib` 폴더가 비어 있습니다)',
     '복제할 때 서브모듈까지 받는 옵션을 주거나, 복제한 뒤 서브모듈을 초기화하고 받아 오는 명령을 쓰세요.',
     "git clone --recurse-submodules /tmp/app.git /tmp/work\ncat /tmp/work/libs/lib/VERSION\n\n# 이미 복제했다면 cd /tmp/work && git submodule update --init 으로 같은 결과를 얻는다",
     S2, [chk('서브모듈 파일이 내려왔다', '[ "$(cat /tmp/work/libs/lib/VERSION 2>/dev/null)" = "lib v1" ]'),
          chk('서브모듈이 기록된 커밋을 가리킨다', '[ "$(git -C /tmp/work/libs/lib rev-parse HEAD 2>/dev/null)" = "$(' + GITLINK('/tmp/work', 'HEAD') + ')" ]')])

b.nt('라이브러리 새 버전으로 올리기', '공용 라이브러리 `/tmp/lib.git` 의 main 에 새 버전(`lib v2`)이 올라왔습니다. `/tmp/app` 의 서브모듈 `libs/lib` 을 **라이브러리 main 의 최신 커밋**으로 옮기고, 그 포인터 변경을 제목 `bump lib to v2` 로 커밋해 `/tmp/app.git` 에 push 하세요.',
     '서브모듈을 원격의 최신으로 옮기는 옵션이 있습니다. 옮긴 뒤 부모 저장소에서는 경로 하나가 바뀐 것으로 보입니다.',
     "cd /tmp/app\ngit submodule update --remote libs/lib\ngit diff --submodule\ngit add libs/lib\ngit commit -m 'bump lib to v2'\ngit push origin main\n\n# 서브모듈 안에서 git -C libs/lib pull 을 해도 된다. 어느 쪽이든 부모에서 add·commit 해야 포인터가 기록된다",
     S3, [chk('원격 앱의 포인터가 라이브러리 최신을 가리킨다', '[ "$(git --git-dir=/tmp/app.git ls-tree main libs/lib | awk \'$1=="160000" {print $3}\')" = "$(' + LIBHEAD + ')" ]'),
          chk('커밋 제목이 맞다', '[ "$(git --git-dir=/tmp/app.git log -1 --format=%s main)" = "bump lib to v2" ]')])

b.nt('팀원이 올린 버전에 맞추기', '팀원이 서브모듈을 v2 로 올린 커밋을 push 했고, 나는 `/tmp/work` 에서 `git pull` 까지 했습니다. 그런데 `git status` 를 보면 `libs/lib` 이 바뀐 것으로 나오고 `libs/lib/VERSION` 은 아직 `lib v1` 입니다. pull 은 포인터만 바꾸고 서브모듈 폴더는 옮기지 않기 때문입니다. **서브모듈 폴더를 부모가 기록한 커밋으로 맞추세요.** (부모 저장소에 새 커밋은 만들지 않습니다)',
     '부모가 기록한 커밋으로 서브모듈을 옮기는 명령은 `--remote` 없이 씁니다.',
     "cd /tmp/work\ngit status --short\ngit submodule update\ncat libs/lib/VERSION\ngit status --short\n\n# 이때 git add libs/lib 으로 커밋하면 팀원이 올린 버전을 옛 버전으로 되돌리는 사고가 난다. pull 할 때마다 맞추려면 git pull --recurse-submodules",
     S4, [chk('서브모듈이 부모가 기록한 커밋에 있다', '[ "$(git -C /tmp/work/libs/lib rev-parse HEAD)" = "$(' + GITLINK('/tmp/work', 'HEAD') + ')" ]'),
          chk('서브모듈 파일이 새 버전이다', '[ "$(cat /tmp/work/libs/lib/VERSION)" = "lib v2" ]'),
          chk('부모 저장소에 새 커밋을 만들지 않았다', '[ "$(git -C /tmp/work rev-parse HEAD)" = "$(git --git-dir=/tmp/app.git rev-parse main)" ]')])

b.nt('서브모듈 상태 읽기', '`/tmp/sub_status.log` 는 서브모듈이 여럿인 저장소의 `git submodule status` 출력입니다. 줄 맨 앞의 한 글자는 서브모듈 상태를 뜻합니다(공백=맞음, `-`=초기화 안 됨, `+`=부모가 기록한 커밋과 다름). **초기화되지 않은 서브모듈의 경로**를 `/tmp/uninit.txt` 에, **기록과 다른 커밋에 있는 서브모듈의 경로**를 `/tmp/moved.txt` 에 저장하세요. (경로만)',
     '줄의 첫 글자를 기준으로 고르고, 경로는 해시 다음 칸에 있습니다.',
     "cat /tmp/sub_status.log\ngrep '^-' /tmp/sub_status.log | awk '{print $2}' > /tmp/uninit.txt\ngrep '^+' /tmp/sub_status.log | awk '{print $2}' > /tmp/moved.txt\ncat /tmp/uninit.txt /tmp/moved.txt\n\n# - 는 git submodule update --init 으로, + 는 의도한 변경이면 add·commit, 아니면 git submodule update 로 맞춘다",
     S5, [chk('초기화 안 된 경로가 맞다', '[ "$(cat /tmp/uninit.txt)" = libs/metrics ]'),
          chk('기록과 다른 경로가 맞다', '[ "$(cat /tmp/moved.txt)" = libs/ui ]')])

b.nt('서브모듈 제거하기', '`/tmp/app` 에서 더 쓰지 않는 서브모듈 `libs/lib` 을 제거하고, 제목이 `remove lib submodule` 인 커밋을 만드세요. 제거한 뒤에는 `.gitmodules` 에 그 서브모듈 항목이 없어야 합니다.',
     '일반 파일을 Git 에서 지울 때 쓰는 명령이 서브모듈 경로도 처리합니다. 실행 뒤 `.gitmodules` 가 어떻게 바뀌었는지 확인하세요.',
     "cd /tmp/app\ngit rm libs/lib\ncat .gitmodules\ngit commit -m 'remove lib submodule'\n\n# git rm 이 .gitmodules 의 항목도 지운다. 남은 .git/modules/libs/lib 은 다시 추가할 때를 위한 사본이며, 완전히 지우려면 rm -rf .git/modules/libs/lib",
     S6, [chk('커밋에 서브모듈 포인터가 없다', '[ -z "$(git -C /tmp/app ls-tree HEAD libs/lib)" ]'),
          chk('.gitmodules 에 항목이 없다', '! git -C /tmp/app config -f .gitmodules --get-regexp "^submodule\\..*\\.path$" 2>/dev/null | grep -q " libs/lib$"'),
          chk('커밋 제목이 맞다', '[ "$(git -C /tmp/app log -1 --format=%s)" = "remove lib submodule" ]')])

b.choice('부모 저장소가 기록하는 것', '서브모듈을 넣은 부모 저장소의 커밋에서, 서브모듈 경로(`libs/lib`) 자리에는 무엇이 기록될까요?', '부모 저장소에서 `git ls-tree HEAD` 로 서브모듈 경로를 보면 알 수 있습니다.',
         ['서브모듈이 쓸 커밋의 해시 하나', '서브모듈의 모든 파일 사본', '서브모듈 저장소의 주소만', '서브모듈의 최신 브랜치 이름'], 0,
         '부모는 서브모듈 경로에 커밋 해시 하나(모드 160000)를 기록합니다. 주소는 `.gitmodules` 에 따로 있고, 파일은 서브모듈 저장소에 있습니다. 그래서 라이브러리가 새 버전이 돼도 부모가 포인터를 올려 커밋하기 전까지는 예전 버전을 씁니다.')

b.choice('pull 뒤 서브모듈이 바뀐 것으로 보일 때', '팀원이 서브모듈 버전을 올린 커밋을 pull 했더니 `git status` 에 서브모듈 경로가 바뀐 것으로 나옵니다. 이 상태에서 `git add` 와 커밋을 하면 어떻게 될까요?', '지금 서브모듈 폴더가 가리키는 커밋이 새 버전인지 옛 버전인지 생각해 보세요.',
         ['팀원이 올린 버전을 내 폴더의 옛 버전으로 되돌린다', '팀원이 올린 버전이 내 폴더에도 자동으로 받아진다', '서브모듈이 부모 저장소에서 완전히 제거된다', '아무 변화가 없는 빈 커밋이 만들어진다'], 0,
         'pull 은 포인터만 새 버전으로 바꾸고 서브모듈 폴더는 옛 커밋에 둡니다. 그 상태를 add 하면 옛 커밋이 다시 기록돼 팀원의 업데이트를 되돌립니다. 먼저 `git submodule update` 로 맞춥니다.')

b.choice('서브모듈이 맞는 경우', '서브모듈을 쓰기에 가장 알맞은 경우는?', '서브모듈은 다른 저장소의 특정 커밋을 고정해 함께 쓰는 방법입니다.',
         ['다른 팀 저장소의 정해진 버전을 그대로 고정해 함께 쓸 때', '같은 저장소 안 폴더끼리 파일을 자주 서로 복사해야 할 때', '패키지 관리자가 있는 언어에서 버전별 라이브러리를 받을 때', '큰 바이너리 파일을 저장소 밖에 따로 보관하고 싶을 때'], 0,
         '서브모듈은 별도 저장소의 특정 커밋을 고정해 넣을 때 씁니다. 패키지 관리자가 있으면 그쪽이 버전 관리가 쉽고, 큰 바이너리는 LFS 같은 도구가 맞습니다.')

b.fill('서브모듈까지 복제', '서브모듈이 있는 저장소를 복제하면서 서브모듈 파일까지 한 번에 받으려 합니다. 빈칸을 채우세요.', '하위 모듈까지 되풀이해 처리한다는 뜻의 옵션입니다.',
       'git clone --{0} /tmp/app.git /tmp/work', ['recurse-submodules', 'mirror', 'bare', 'single-branch'], [0],
       '`--recurse-submodules` 는 복제 뒤 서브모듈을 초기화하고 받아 옵니다. `--mirror`·`--bare` 는 작업 폴더 없는 저장소를 만들고, `--single-branch` 는 한 브랜치만 받습니다.')

b.order('라이브러리 새 버전 반영', '앱 저장소에서 서브모듈 라이브러리를 새 버전으로 올려 팀에 공유하려 합니다. 올바른 순서로 놓으세요.', '각 단계가 앞 단계의 결과물을 필요로 하는지 따져 보세요.',
        ['바뀐 서브모듈 경로를 스테이징한다', '부모 저장소를 원격에 push 한다', '서브모듈을 라이브러리 원격의 최신으로 옮긴다', '포인터 변경을 커밋한다'], [2, 0, 3, 1],
        '서브모듈을 새 커밋으로 옮기고(`update --remote`), 부모에서 그 경로를 add 하고, 커밋하고, push 합니다. 팀원은 pull 뒤 `git submodule update` 로 맞춥니다.')

if __name__ == '__main__':
    preview(b)
