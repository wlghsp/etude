import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1413: Git 단원 50(설정·패치·내부 구조) 실습 — 퀴즈 192(검색과 패치: format-patch·apply·am) 앞에 둔다. 터미널 5개, 퀴즈 없음.
# 근거: 2026-12-22 공개 분야 실습 빈틈 채우기(조정자 배정 1412·1413).
# 샌드박스 linux(etude-linux, git 2.34.1, Ubuntu 22.04). 학습자는 root. 기준값은 /var/tmp/.lab/ 에 둔다(위협 모델 안). 채점은 dash.
# 비교한 세트: 같은 단원 실습 486·655·664·684·697·715·731 전부, 같은 단원 퀴즈 168·180·188·192·320·323·325·326, 다른 단원 Git 실습 전체 제목(52~757),
#   같은 회차 형제 세트 1412(객체 손상·alternates·부분 복제·pre-receive·바이너리 패치)·1414. DB 전체에서 safe.directory·cover-letter·--base·apply -R·xfuncname·--include 검색.
# 겹치지 않게 고른 것:
#  1) 다른 사용자 소유 저장소의 dubious ownership: 시스템 설정의 safe.directory=* 를 걷고 실제 경로 하나만 허용(링크 경로는 안 맞음)
#     (655:1 은 safe.directory 값을 예로 든 '여러 값 중 하나만 지우기'일 뿐 소유권 검사는 다루지 않음.
#      93(Jenkins 운영, 단원 155) 의 'dubious ownership 오류 해결하기' 는 오류가 안내하는 대로 safe.directory 를 더하기만 함 → 여기는 넓게 허용한 * 를 걷어내고, 링크가 아닌 실제 경로 하나만 허용)
#  2) format-patch 2판: -v2, 표지 편지(--cover-letter), 기준 커밋(--base) (486·192 는 format-patch·am 기본, 731 은 am 충돌, 표지·판 번호·기준 커밋은 없음)
#  3) 커밋하지 않고 적용해 둔 패치만 git apply -R 로 걷어내고 그 뒤 손댄 수정은 살리기 (어디에도 없음, 659 는 리눅스 patch -R)
#  4) .gitattributes diff=이름 + diff.<이름>.xfuncname 으로 ini 파일 diff 머리에 섹션 이름 (684 는 textconv·merge 드라이버, 321 은 줄바꿈 속성)
#  5) 받은 패치 가운데 app/ 부분만 git apply --include/--exclude 로 적용 (715 는 --directory 로 하위 폴더 맞추기, 664 는 --reject, 655 는 --3way)

IDENT = "git config --global user.name tester && git config --global user.email tester@example.com && git config --global init.defaultBranch main"
CLEAN = "rm -rf /srv/lab /var/tmp/.lab /tmp/_* ~/.gitconfig; mkdir -p /srv/lab /var/tmp/.lab; " + IDENT + "\n"
L = '/var/tmp/.lab'

# 1: safe.directory
S1 = CLEAN + r"""git config --system --unset-all safe.directory 2>/dev/null; rm -f /srv/app
mkdir -p /srv/lab/shared && cd /srv/lab/shared
for r in app other; do
  git init -q $r && echo "# $r" > $r/README.md && git -C $r add . && git -C $r commit -qm "$r 시작 $(tr -dc a-z0-9 </dev/urandom | head -c 6)"
done
git -C app config safe.directory /srv/lab/shared/app
git -C app log -1 --format=%s > /var/tmp/.lab/1subj
chown -R 1500:1500 /srv/lab/shared
ln -s /srv/lab/shared/app /srv/app
git config --system --add safe.directory '*'
printf '#!/bin/sh\n# 배포 스크립트: 링크 경로로 저장소를 읽는다\ngit -C /srv/app log -1 --format=%%s\n' > /srv/lab/deploy.sh
"""
SAFE_CFG = "cd / && ! git config --show-scope --get-all safe.directory 2>/dev/null | awk '{print $2}' | grep -qx '[*]'"

# 2: format-patch 2판
S2 = CLEAN + r"""git init -q /srv/lab/lib && cd /srv/lab/lib
t=$(tr -dc a-z0-9 </dev/urandom | head -c 6)
printf 'def fetch(url):\n    return get(url)\n' > net.py && printf '# lib %s\n' "$t" > README.md
git add . && git commit -qm 'Initial import'
echo "VERSION = '1.$(shuf -i 0-9 -n 1)'" > version.py && git add . && git commit -qm 'Add version file'
git switch -qc retry
printf 'MAX_DELAY = %s\n\ndef backoff(n):\n    return min(2 ** n, MAX_DELAY)\n' "$(shuf -i 20-60 -n 1)" > retry.py && git add . && git commit -qm 'retry: cap the backoff delay'
printf 'import random\n' | cat - retry.py > /tmp/_r && mv /tmp/_r retry.py && printf '\ndef jitter(d):\n    return d * random.uniform(0.5, 1.5)\n' >> retry.py && git commit -qam 'retry: add jitter'
printf 'from retry import backoff\n\ndef test_cap():\n    assert backoff(30) <= %s\n' "$(sed -n 's/^MAX_DELAY = //p' retry.py)" > test_retry.py && git add . && git commit -qm 'test: cover the backoff cap'
mkdir -p /srv/lab/out && git format-patch -q --cover-letter -o /srv/lab/out/v1 main
git rev-parse main > /var/tmp/.lab/2main; git rev-parse 'retry^{tree}' > /var/tmp/.lab/2tree
"""
V2 = '/srv/lab/out/v2'
SUBJS = ['retry: cap the backoff delay', 'retry: add jitter', 'test: cover the backoff cap']

# 3: 적용해 둔 패치만 걷어내기
S3 = CLEAN + r"""git init -q /srv/lab/svc && cd /srv/lab/svc
p=$(shuf -i 8000-8999 -n 1); w=$(shuf -i 2-9 -n 1)
{ echo 'import logging'; echo 'import os'; echo ''; echo 'log = logging.getLogger("svc")'; echo '';
  for i in $(seq 1 12); do echo "def step$i():"; echo "    return $i"; done; echo ''; echo 'def main():'; echo "    serve(port=$p)"; } > app.py
{ echo '[app]'; echo 'log_level=info'; for i in $(seq 1 8); do echo "opt$i=on"; done; echo "workers=$w"; echo 'timeout=30'; } > settings.ini
printf '#!/bin/sh\npython3 app.py\n' > run.sh
git add . && git commit -qm base
# 어제 받은 디버그 패치
sed -i 's/^log = logging.getLogger("svc")$/log = logging.getLogger("svc")\nlog.setLevel(logging.DEBUG)\nlog.debug("debug patch on")/' app.py
sed -i 's/^log_level=info$/log_level=debug/' settings.ini
printf 'def dump_env():\n    import os\n    print(dict(os.environ))\n' > debug_tools.py
mkdir -p /srv/lab/patches && git add -A && git diff --cached > /srv/lab/patches/debug.patch && git reset -q --hard
# 그 뒤 손댄 수정(정답 기준)
n=$(shuf -i 10000-19999 -n 1)
sed -i "s/^    serve(port=$p)\$/    serve(port=$n)/" app.py
sed -i "s/^workers=$w\$/workers=$((w + 10))/" settings.ini
echo "포트 $n 로 바꿈" > NOTES.txt
mkdir -p /var/tmp/.lab/3 && cp app.py settings.ini run.sh NOTES.txt /var/tmp/.lab/3/
git apply /srv/lab/patches/debug.patch
"""

# 4: ini 섹션 머리
S4 = CLEAN + r"""git init -q /srv/lab/conf && cd /srv/lab/conf
for s in server database cache payment mail; do
  echo "[$s]"; for k in host port user timeout retries pool_size log_level buffer; do echo "$k=$(tr -dc a-z0-9 </dev/urandom | head -c 5)"; done; echo
done > settings.ini
git add . && git commit -qm 'settings'
sed -i '/^\[payment\]/,/^$/ s/^retries=.*/retries=9/' settings.ini
"""
def HDR(sec, key):
    return (f"rm -rf /tmp/_c; cp -a /srv/lab/conf /tmp/_c && cd /tmp/_c && git checkout -q -- settings.ini && "
            f"sed -i '/^\\[{sec}\\]/,/^$/ s/^{key}=.*/{key}=changed/' settings.ini && "
            f"h=$(git diff -U1 -- settings.ini | grep '^@@' | head -1); cd /; rm -rf /tmp/_c; echo \"$h\" | grep -q '^@@ .* @@ \\[{sec}\\]$'")

# 5: 패치 일부만 적용
S5 = CLEAN + r"""git init -q /srv/lab/mono && cd /srv/lab/mono && mkdir -p app docs tests
t=$(tr -dc a-z0-9 </dev/urandom | head -c 6)
printf 'def run():\n    return "core-%s"\n' "$t" > app/core.py
printf 'def clamp(x, lo, hi):\n    return max(lo, min(x, hi))\n' > app/util.py
printf '# 안내서\n\n설치: make install\n' > docs/guide.md
printf 'from app.core import run\n\ndef test_run():\n    assert run()\n' > tests/test_core.py
git add . && git commit -qm base
# 바깥 저장소에서 만든 패치
v=$(shuf -i 2-9 -n 1)
printf 'from app.retry import attempts\n\ndef run():\n    return "core-%s x%s" %% attempts()\n' "$t" "$v" > app/core.py
printf 'def clamp(x, lo, hi):\n    if lo > hi:\n        raise ValueError("lo > hi")\n    return max(lo, min(x, hi))\n' > app/util.py
printf 'def attempts():\n    return %s\n' "$v" > app/retry.py
printf '# 안내서\n\n설치: make install\n재시도 횟수는 %s 번입니다.\n' "$v" > docs/guide.md
printf 'from app.core import run\n\ndef test_run():\n    assert "x%s" in run()\n' "$v" > tests/test_core.py
mkdir -p /srv/lab/inbox /var/tmp/.lab/5 && git add -A && git diff --cached > /srv/lab/inbox/upstream.patch
cp app/core.py app/util.py app/retry.py /var/tmp/.lab/5/ && git reset -q --hard
# 우리 쪽 안내서는 이미 다르게 고쳐 둠
printf '# 사내 안내서\n\n설치: ./install.sh\n' > docs/guide.md && git commit -qam '사내용 안내서'
"""

b = SetBuilder(1413, 'Git 설정·패치 손연습: 남의 저장소 소유권 검사, 패치 2판과 표지 편지, 적용해 둔 패치만 걷어내기, 섹션 이름이 보이는 diff, 패치에서 일부 폴더만 적용',
               '다른 사용자 소유의 저장소를 쓸 때 걸리는 소유권 검사를 넓게 끄지 않고 꼭 필요한 경로만 허용합니다. '
               '리뷰를 반영한 패치 시리즈를 판 번호와 표지 편지, 기준 커밋을 달아 다시 내보내고, 커밋하지 않고 적용해 둔 패치만 걷어내 그 뒤 손댄 수정은 살립니다. '
               '설정 파일의 diff 머리에 섹션 이름이 보이게 하고, 바깥에서 받은 패치에서 필요한 폴더만 골라 적용합니다.',
               'linux', 'Git', 50, 107, '📮',
               [{"title": "git config 문서 (safe.directory)", "url": "https://git-scm.com/docs/git-config#Documentation/git-config.txt-safedirectory"},
                {"title": "git format-patch 문서", "url": "https://git-scm.com/docs/git-format-patch"},
                {"title": "git apply 문서", "url": "https://git-scm.com/docs/git-apply"},
                {"title": "gitattributes 문서 (Defining a custom hunk-header)", "url": "https://git-scm.com/docs/gitattributes"}], 1413)
b.use_case = '공유 서버의 남의 저장소를 다루거나, 패치를 메일·파일로 주고받으며 리뷰할 때 설정과 패치 도구를 정확하게 골라 쓸 수 있어요.'

# 1
b.nt('남이 만든 저장소의 소유권 검사를 꼭 필요한 곳만 풀기',
     '`/srv/lab/shared/app` 과 `/srv/lab/shared/other` 는 배포 계정(uid 1500)이 소유한 저장소입니다. root 로 git 을 쓰면 "dubious ownership" 오류가 나서, 예전에 누군가 **시스템 설정**에 모든 경로를 허용하는 값을 넣어 두었습니다. '
     '보안 점검에서 이 값이 지적됐습니다. 다음처럼 정리하세요. (1) 모든 경로를 허용하는 값을 없앤다. (2) root 가 `app` 저장소는 계속 쓸 수 있어야 한다. 배포 스크립트 `sh /srv/lab/deploy.sh` 는 링크 경로 `/srv/app` 으로 이 저장소를 읽으며, 이 스크립트가 성공해야 한다. '
     '(3) `other` 저장소는 root 에게 다시 거부되어야 한다. 저장소 파일의 소유자는 바꾸지 않습니다.',
     '`git config --show-origin --get-all safe.directory` 로 이 값이 어느 파일에 들어 있는지부터 보세요. 시스템 설정은 `git config --system` 으로 다루고, 같은 키의 값 여러 개 가운데 일부를 지울 때는 `git config --unset-all` 에 값 패턴을 함께 줍니다. 이 설정은 저장소 안쪽 설정 파일에 적으면 무시되고 사용자·시스템 설정에서만 읽힙니다. '
     '오류 메시지에 나오는 경로를 잘 보세요. 링크를 따라간 실제 경로와 비교합니다.',
     r"""git config --show-origin --get-all safe.directory
git config --system --unset-all safe.directory '^[*]$'
sh /srv/lab/deploy.sh
git config --global --add safe.directory /srv/lab/shared/app
sh /srv/lab/deploy.sh
git -C /srv/app status                      # root 로 status 를 돌려도(.git/index 가 다시 써져도) 채점에는 영향 없다
git -C /srv/lab/shared/other log -1 || echo "other 는 거부됨(정상)"

# 링크 경로(/srv/app)를 적으면 맞지 않는다. git 은 링크를 따라간 실제 경로로 비교하고, 오류 메시지도 그 경로를 알려 준다
# 저장소 안 .git/config 에 적은 safe.directory 는 처음부터 무시되고 있었다""",
     S1, [chk('모든 경로를 허용하는 값이 남아 있지 않다', SAFE_CFG),
          chk('배포 스크립트가 링크 경로로 저장소를 읽는다', f's=$(sh /srv/lab/deploy.sh 2>/dev/null) && [ "$s" = "$(cat {L}/1subj)" ] && [ -n "$s" ] && [ "$(cd / && git -C /srv/app log -1 --format=%s 2>/dev/null)" = "$s" ]'),
          chk('다른 저장소는 거부된다', 'cd / && ! git -C /srv/lab/shared/other log -1 >/dev/null 2>&1 && git -C /srv/lab/shared/other log -1 2>&1 | grep -q dubious'),
          chk('저장소 파일의 소유자는 그대로다', '[ -z "$(find /srv/lab/shared ! -path "*/.git/*" ! -uid 1500 | head -1)" ] && [ -L /srv/app ]')])
# 2
b.nt('리뷰를 반영한 패치 시리즈를 2판으로 다시 보내기',
     '`/srv/lab/lib` 의 `retry` 브랜치(main 위의 커밋 3개)를 지난주에 패치 1판으로 보냈고(`/srv/lab/out/v1/`), 리뷰를 반영해 다시 보내려 합니다. '
     '`/srv/lab/out/v2/` 폴더에 다음과 같이 **2판 패치 시리즈**를 만드세요. (1) 커밋 3개 각각의 패치와 **표지 편지**를 담고, 메일 제목 머리가 `[PATCH v2 1/3]` 처럼 2판 표시가 되게 한다(파일 이름에도 판 표시가 붙는다). '
     '(2) 표지 편지 제목은 `[PATCH v2 0/3] Clean up retry logic` 이고, 본문에 설명 한 줄 이상을 적어 자리표시 문구(`*** ... ***`)가 남지 않게 한다. '
     '(3) 받는 사람이 어느 커밋 위에 적용해야 하는지 알 수 있게 **기준 커밋(main) 정보**를 넣는다.',
     '`git format-patch -v`(판 번호), `git format-patch --cover-letter`(표지 편지), `git format-patch --base`(기준 커밋)를 문서에서 찾아보세요. 표지 편지에는 제목·본문 자리표시 문구가 들어가니, 만든 뒤 파일을 고치면 됩니다.',
     r"""cd /srv/lab/lib
git format-patch -v2 --cover-letter --base=main -o /srv/lab/out/v2 main
c=/srv/lab/out/v2/v2-0000-cover-letter.patch
sed -i 's/[*][*][*] SUBJECT HERE [*][*][*]/Clean up retry logic/; s/[*][*][*] BLURB HERE [*][*][*]/Cap the backoff delay, add jitter, and test the cap (review comments from v1)./' $c
ls /srv/lab/out/v2
grep -h -E '^Subject|^base-commit' /srv/lab/out/v2/*

# 브랜치 설명(branch.retry.description)을 적어 두고 --cover-from-description=subject 를 주면 표지 편지 제목·본문을 그 설명에서 가져온다
# base-commit: 줄은 받는 사람이 git am 전에 맞는 커밋으로 옮겨 갈 수 있게 해 준다""",
     S2, [chk('2판 파일 네 개가 판 표시가 붙은 이름으로 있다', f'[ "$(ls {V2}/*.patch 2>/dev/null | wc -l)" = 4 ] && [ "$(ls {V2} | grep -c "^v2-000[0-3]-.*[.]patch$")" = 4 ]'),
          chk('표지 편지의 제목·본문·기준 커밋이 맞다', f'c=$(ls {V2}/v2-0000-*.patch) && grep -qx "Subject: \\[PATCH v2 0/3\\] Clean up retry logic" $c && ! grep -q "[*][*][*] .* [*][*][*]" $c && awk "h == 0 && NF == 0 {{ h = 1; next }} h == 1 && /^[^ ].* [(][0-9]+[)]:/ {{ exit }} h == 1 && NF > 0 {{ ok = 1 }} END {{ exit !ok }}" $c && grep -qx "base-commit: $(cat {L}/2main)" $c'),
          chk('패치 제목이 2판 표시와 순서대로 붙어 있다', ' && '.join(f'grep -qx "Subject: \\[PATCH v2 {i}/3\\] {s}" {V2}/v2-000{i}-*.patch' for i, s in enumerate(SUBJS, 1))),
          chk('패치를 main 에 적용하면 retry 와 같은 결과다', f'rm -rf /tmp/_a; git clone -q /srv/lab/lib /tmp/_a 2>/dev/null && cd /tmp/_a && git checkout -q --detach $(cat {L}/2main) && git am -q {V2}/v2-000[1-3]-*.patch >/dev/null 2>&1 && [ "$(git rev-parse "HEAD^{{tree}}")" = "$(cat {L}/2tree)" ] && [ "$(git rev-list --count HEAD)" = 5 ]; r=$?; cd /; rm -rf /tmp/_a; [ $r = 0 ]')])
# 3
b.nt('어제 적용해 둔 패치만 걷어내고 오늘 수정은 살리기',
     '`/srv/lab/svc` 에 어제 문제를 추적하려고 디버그 패치 `/srv/lab/patches/debug.patch` 를 **커밋하지 않고** 적용해 두었습니다. 그 뒤 오늘 같은 파일의 다른 곳(포트, workers 값)도 고쳤고 메모 파일 `NOTES.txt` 도 새로 만들었습니다. '
     '이제 디버그가 끝났으니 **그 패치가 바꾼 것만** 없애세요. 패치가 새로 만든 파일도 사라져야 하고, 오늘 손댄 수정과 `NOTES.txt` 는 그대로 남아야 합니다. 커밋은 하지 않습니다.',
     '패치를 적용하는 명령에는 반대로(거꾸로) 적용하는 `git apply -R` 옵션이 있습니다. 먼저 `--check` 와 함께 돌려 보면 실제로 바꾸지 않고 적용 가능한지만 확인할 수 있습니다. '
     '`git checkout -- 파일` 은 그 파일의 오늘 수정까지 모두 되돌리니 쓰면 안 됩니다.',
     r"""cd /srv/lab/svc
git status --short
git apply -R --check /srv/lab/patches/debug.patch
git apply -R /srv/lab/patches/debug.patch
git status --short
git diff

# -R 은 패치의 + 와 - 를 바꿔 적용한다. 새 파일을 만든 패치를 거꾸로 적용하면 그 파일이 지워진다
# 패치의 앞뒤 문맥이 그대로라 오늘 고친 다른 줄과 겹치지 않는다""",
     S3, [chk('패치가 바꾼 것은 모두 없어졌다', '[ ! -e /srv/lab/svc/debug_tools.py ] && ! grep -q "DEBUG\\|debug patch" /srv/lab/svc/app.py && grep -qx "log_level=info" /srv/lab/svc/settings.ini'),
          chk('오늘 손댄 수정과 메모는 그대로다', f'cd /srv/lab/svc && for f in app.py settings.ini run.sh NOTES.txt; do cmp -s $f {L}/3/$f || exit 1; done'),
          chk('커밋은 하지 않았다', '[ "$(git -C /srv/lab/svc rev-list --count HEAD)" = 1 ]')])
# 4
b.nt('설정 파일 diff 머리에 섹션 이름이 보이게 하기',
     '`/srv/lab/conf/settings.ini` 는 `[server]`, `[payment]` 같은 섹션마다 비슷한 키가 반복되는 파일입니다. `git diff` 로 보면 `retries=9` 처럼 바뀐 줄만 보여서 **어느 섹션의 값인지** 알 수 없습니다(지금도 한 줄 바꿔 두었으니 직접 보세요). '
     '이 저장소에서 `*.ini` 파일의 diff 를 볼 때, 각 덩어리 머리줄(`@@ ... @@` 뒤)에 그 줄이 속한 섹션 줄(예: `[payment]`)이 나오게 하세요. '
     '어느 파일에 적용할지는 **팀원도 같이 쓰도록 저장소에 커밋**하고, 섹션 줄을 알아보는 규칙은 이 저장소 설정에 둡니다. 앞으로 새로 만드는 다른 `.ini` 파일에도 똑같이 적용되어야 합니다.',
     '`@@` 뒤에 나오는 줄을 git 은 "함수 이름 줄"이라고 부릅니다. 파일 종류마다 이것을 찾는 규칙을 정할 수 있는데, 파일과 규칙 이름을 잇는 것은 속성 파일이고 규칙 자체(정규식)는 설정입니다(문서 gitattributes 의 "Defining a custom hunk-header").',
     r"""cd /srv/lab/conf
git diff
echo '*.ini diff=ini' > .gitattributes
git add .gitattributes && git commit -qm 'ini 파일 diff 머리에 섹션 표시'
git config diff.ini.xfuncname '^\[.*\]'
git diff

# 기본 규칙은 영문자로 시작하는 줄을 함수 이름으로 보므로 key=value 줄이 대신 나온다. '[' 로 시작하는 섹션 줄은 기본 규칙에 맞지 않는다""",
     S4, [chk('payment 섹션의 값을 바꾸면 머리에 섹션 이름이 나온다', HDR('payment', 'buffer')),
          chk('다른 섹션에서도 그 섹션 이름이 나온다', HDR('mail', 'pool_size')),
          chk('파일 지정이 저장소에 커밋돼 있다', 'cd /srv/lab/conf && f=$(git ls-files | grep "gitattributes$" | head -1) && [ -n "$f" ] && git diff --quiet HEAD -- "$f" && [ -n "$(git check-attr diff -- x.ini | sed -n "s/^x.ini: diff: //p" | grep -v "^unspecified$\\|^set$\\|^unset$")" ]'),
          chk('새로 만든 다른 ini 파일에도 적용된다', 'rm -rf /tmp/_c; cp -a /srv/lab/conf /tmp/_c && cd /tmp/_c && { printf "[alpha]\\n"; for i in 1 2 3 4 5 6; do echo "k$i=v"; done; printf "\\n[beta]\\n"; for i in 1 2 3 4 5 6; do echo "k$i=v"; done; } > extra.ini && git add extra.ini && git commit -qm x >/dev/null 2>&1 && sed -i "/^\\[beta\\]/,\\$ s/^k5=v/k5=w/" extra.ini && h=$(git diff -U1 -- extra.ini | grep "^@@" | head -1); cd /; rm -rf /tmp/_c; echo "$h" | grep -q "^@@ .* @@ \\[beta\\]$"')])
# 5
b.nt('바깥에서 받은 패치에서 app 폴더 부분만 적용하기',
     '`/srv/lab/inbox/upstream.patch` 는 바깥 저장소에서 받은 패치로 `app/`, `docs/`, `tests/` 를 함께 바꿉니다. `/srv/lab/mono` 에 그대로 적용해 보면 우리가 이미 고쳐 둔 `docs/guide.md` 때문에 실패합니다. '
     '팀에서 정하길, 이번에는 **`app/` 아래의 변경만** 받기로 했습니다(안내서와 시험은 다른 팀이 따로 맞춥니다). 이 패치에서 `app/` 부분만 `mono` 의 작업 폴더에 적용하세요(새로 생기는 `app/` 파일 포함). '
     '`docs/`, `tests/` 는 지금 그대로 두고, 패치 파일은 고치지 않으며, 커밋은 하지 않습니다.',
     '`git apply --include` 와 `--exclude` 는 패치 안의 파일 가운데 경로 패턴에 맞는 것만 적용하거나 뺍니다(문서 git apply). 먼저 `git apply --stat` 로 패치가 어떤 파일을 바꾸는지 보고, `--check` 로 미리 시험해 보세요.',
     r"""cd /srv/lab/mono
git apply --stat /srv/lab/inbox/upstream.patch
git apply --check /srv/lab/inbox/upstream.patch
git apply --include='app/*' --check /srv/lab/inbox/upstream.patch
git apply --include='app/*' /srv/lab/inbox/upstream.patch
git status --short

# --exclude='docs/*' --exclude='tests/*' 로 빼도 된다. 패턴에 맞지 않는 파일은 조용히 건너뛴다""",
     S5, [chk('app 의 변경과 새 파일이 패치대로 들어가 있다', f'cd /srv/lab/mono && for f in core.py util.py retry.py; do cmp -s app/$f {L}/5/$f || exit 1; done'),
          chk('docs 와 tests 는 그대로다', 'cd /srv/lab/mono && git diff --quiet HEAD -- docs tests && [ -z "$(git ls-files --others --exclude-standard docs tests)" ] && [ -z "$(find . -name "*.rej" -o -name "*.orig" | head -1)" ]'),
          chk('커밋은 하지 않았고 패치 파일도 그대로다', 'cd /srv/lab/mono && [ "$(git rev-list --count HEAD)" = 2 ] && grep -q "^+++ b/docs/guide.md" /srv/lab/inbox/upstream.patch && grep -q "^+++ b/tests/test_core.py" /srv/lab/inbox/upstream.patch')])

if __name__ == '__main__':
    preview(b)
