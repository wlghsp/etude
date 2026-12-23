import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 676: 단원 54(텍스트·파일 도구 심화)의 짝 실습. 퀴즈로만 본 tar 변형·목록 읽기, 상대 링크, paste, cut, mv -n, 인자 해석 루프를 직접 해 본다.
# 비교한 기존 세트(리눅스 terminal 전체 + 형제 세트 643~667): 338(tar czf/tzf/xzf -C/--exclude, cp -a), 344(paste 옆으로 붙이기·cut -d -f·sort -t -k), 370(ln -s/readlink/하드링크),
#   479(shift 합·getopts), 480·659(sort/uniq/join/comm/grep), 643(split 나눴다 합치기·seq), 648(증분 tar·번호 백업·mktemp·${%}), 650(ln -sfn 로 current 교체·묶음에서 파일 하나 복구),
#   658(dd·tail -n -3·printf 정렬), 659(zip -x·touch -r·patch), 660~662(배열·glob·awk 합계).
# 새 각도: 1) tar --exclude-from(파일) + --transform(안의 최상위 폴더 이름만 바꿈), 2) tar -tv 출력에서 권한·소유자 읽기(풀지 않고),
#   3) tar --strip-components 로 일부만 풀기, 4) ln -r 상대 링크(폴더째 옮겨도 살아남게, 폴더를 가리키는 링크 덮어쓰기 함정), 5) paste -sd 로 줄 잇기(스크립트, 입력이 바뀌어도),
#   6) 고정폭 파일 cut -c / --complement, 7) mv -n 으로 덮어쓰지 않고 옮기기, 8) getopts 없이 shift·"$@" 로 긴 옵션 해석.
# 학습자는 root (etude-linux, Ubuntu 22.04, GNU tar 1.34). 체크는 결과를 파일로 받고 상태를 되돌린다.

CLEAN = "rm -rf /srv/lab /tmp/x /tmp/*.txt /tmp/*.bak; mkdir -p /srv/lab"

PROJ = CLEAN + r"""
mkdir -p /srv/lab/proj/src /srv/lab/proj/node_modules/x /srv/lab/proj/logs
echo main > /srv/lab/proj/src/main.sh
echo cfg > /srv/lab/proj/config.ini
echo dep > /srv/lab/proj/node_modules/x/i.js
echo log > /srv/lab/proj/logs/a.log
echo tmp > /srv/lab/proj/src/main.sh.swp
printf 'node_modules\nlogs\n*.swp\n' > /srv/lab/exclude.lst"""

ARCH_BUILD = r"""
mkdir -p /srv/lab/b/app-2.0/conf /srv/lab/b/app-2.0/bin /srv/lab/b/app-2.0/data
echo 'password=x' > /srv/lab/b/app-2.0/conf/db.ini; chmod 600 /srv/lab/b/app-2.0/conf/db.ini
echo 'port=80' > /srv/lab/b/app-2.0/conf/app.ini; chmod 644 /srv/lab/b/app-2.0/conf/app.ini
printf '#!/bin/sh\necho run\n' > /srv/lab/b/app-2.0/bin/run; chmod 755 /srv/lab/b/app-2.0/bin/run
echo 'select 1;' > /srv/lab/b/app-2.0/data/seed.sql; chmod 640 /srv/lab/b/app-2.0/data/seed.sql
touch -d '2026-01-05 10:00:00' /srv/lab/b/app-2.0/conf/db.ini /srv/lab/b/app-2.0/conf/app.ini
cd /srv/lab/b"""

TARLIST = CLEAN + ARCH_BUILD + r"""
tar -cf /srv/lab/release.tar --owner=deploy:1500 --group=deploy:1500 app-2.0/conf app-2.0/data
tar -rf /srv/lab/release.tar --owner=ops:1600 --group=ops:1600 app-2.0/bin
cd /; rm -rf /srv/lab/b"""

TARPART = CLEAN + ARCH_BUILD + r"""
tar -czf /srv/lab/release.tgz app-2.0
cd /; rm -rf /srv/lab/b; mkdir /srv/lab/etc-app"""

SITE = CLEAN + r"""
mkdir -p /srv/lab/site/releases/v2/conf /srv/lab/site/shared/certs
echo pem > /srv/lab/site/shared/certs/site.pem
echo 'MODE=prod' > /srv/lab/site/shared/app.env
ln -s /srv/lab/site/shared/certs/site.pem /srv/lab/site/releases/v2/conf/site.pem
ln -s /srv/lab/site/shared/app.env /srv/lab/site/releases/v2/.env"""

HOSTS = CLEAN + r"""
printf '# production\napp1.example.com\napp2.example.com\n\n# staging\napp3.example.com\n' > /srv/lab/hosts.txt"""

STAFF = CLEAN + r"""
{ printf '%-6s%-14s%-10s%8s\n' E0001 'Kim Minsu' Dev 4200000
  printf '%-6s%-14s%-10s%8s\n' E0002 'Lee Jiwoo' Ops 4800000
  printf '%-6s%-14s%-10s%8s\n' E0003 'Park Hana' Dev 5100000
  printf '%-6s%-14s%-10s%8s\n' E0004 'Choi Yuna' QA 3900000; } > /srv/lab/staff.dat"""

MOVE = CLEAN + r"""
mkdir -p /srv/lab/incoming /srv/lab/archive
echo old-a > /srv/lab/archive/a.log; echo old-b > /srv/lab/archive/b.log
echo new-a > /srv/lab/incoming/a.log; echo new-b > /srv/lab/incoming/b.log
echo new-c > /srv/lab/incoming/c.log; echo new-d > /srv/lab/incoming/d.log
echo new-e > '/srv/lab/incoming/e f.log'"""

b = SetBuilder(676, '파일 도구 손연습: tar 로 이름 바꿔 묶기와 일부만 풀기, 상대 링크, paste·cut, 덮어쓰지 않고 옮기기, 인자 해석',
               '앞 단원에서 읽어 본 텍스트·파일 도구를 터미널에서 직접 써 봅니다. tar 로 제외 목록을 적용하고 안의 폴더 이름을 바꿔 묶고, 풀지 않고 권한·소유자를 읽고, 일부만 골라 풀고, 폴더째 옮겨도 살아 있는 상대 심볼릭 링크로 바꾸고, paste 로 줄을 이어 설정 줄을 만들고, 고정폭 파일에서 열을 잘라 내고, mv -n 으로 덮어쓰지 않고 옮기고, getopts 없이 shift 와 "$@" 로 긴 옵션을 해석하는 작은 명령을 만듭니다.',
               'linux', '리눅스', 54, 65, '🧰',
               [{"title": "GNU tar Manual", "url": "https://www.gnu.org/software/tar/manual/tar.html"},
                {"title": "ln(1)", "url": "https://man7.org/linux/man-pages/man1/ln.1.html"},
                {"title": "paste(1)", "url": "https://man7.org/linux/man-pages/man1/paste.1.html"},
                {"title": "cut(1)", "url": "https://man7.org/linux/man-pages/man1/cut.1.html"},
                {"title": "mv(1)", "url": "https://man7.org/linux/man-pages/man1/mv.1.html"}], 2)

# 1
b.nt('제외 목록을 파일로 주고, 묶음 안의 폴더 이름 바꾸기',
     '`/srv/lab/proj` 폴더를 `/srv/lab/release.tgz`(gzip tar) 로 묶어 배포하려 합니다. 조건은 세 가지입니다.\n\n- `/srv/lab/exclude.lst` 에 적힌 패턴에 맞는 것은 **묶지 않기** (파일 목록을 읽게 하세요)\n- 묶음 **안의 최상위 폴더 이름**은 `proj` 가 아니라 `app-1.4` 로\n- 디스크의 원본 `/srv/lab/proj` 는 **이름도 내용도 그대로**',
     '제외 패턴을 파일에서 읽는 옵션과, 묶을 때 경로를 정규식처럼 바꿔 저장하는 옵션이 각각 있습니다. 풀어서 확인하지 말고 목록 보기로 결과를 점검해 보세요.',
     "tar -czf /srv/lab/release.tgz --exclude-from=/srv/lab/exclude.lst --transform='s,^proj,app-1.4,' -C /srv/lab proj\ntar -tzf /srv/lab/release.tgz\n\n# --exclude-from 은 패턴을 한 줄에 하나씩 적은 파일을 읽는다. --transform 은 저장되는 이름만 sed 식으로 바꾸고 원본 폴더는 건드리지 않는다. 원본을 mv 로 바꿔 묶으면 원본 이름이 달라져 버린다",
     PROJ, [chk('묶음 안의 모든 경로가 app-1.4 아래에 있다', r'''tar -tzf /srv/lab/release.tgz > /tmp/l1.txt 2>/dev/null; [ -s /tmp/l1.txt ] && ! grep -qvE '^app-1\.4(/|$)' /tmp/l1.txt && grep -qx 'app-1.4/src/main.sh' /tmp/l1.txt && grep -qx 'app-1.4/config.ini' /tmp/l1.txt'''),
            chk('제외 목록에 적힌 것은 들어 있지 않다', r'''tar -tzf /srv/lab/release.tgz > /tmp/l1.txt 2>/dev/null; [ -s /tmp/l1.txt ] && ! grep -qE 'node_modules|logs|\.swp' /tmp/l1.txt'''),
            chk('원본 폴더는 그대로다', r'''[ "$(cat /srv/lab/proj/src/main.sh 2>/dev/null)" = main ] && [ -f /srv/lab/proj/node_modules/x/i.js ] && [ -f /srv/lab/proj/logs/a.log ] && [ ! -e /srv/lab/app-1.4 ]''')])
# 2
b.nt('풀지 않고 권한과 소유자 읽기',
     '`/srv/lab/release.tar` 는 누가 만들었는지 모르는 배포 묶음입니다. **풀지 말고** 안의 목록(자세히 보기)만 읽어 다음 두 가지를 알아내세요.\n\n- 소유자만 읽고 쓸 수 있고 그룹·기타 사용자는 아무 권한이 없는 **파일 하나**의 묶음 안 경로를 `/tmp/secret_path.txt` 에\n- `bin/run` 파일의 **소유자 이름**을 `/tmp/run_owner.txt` 에 (이름만)',
     '목록을 보는 옵션에 자세히 보기 옵션을 더하면 `ls -l` 처럼 권한과 소유자가 나옵니다. 권한 문자열 아홉 칸을 하나씩 읽어 보세요.',
     "tar -tvf /srv/lab/release.tar\ntar -tvf /srv/lab/release.tar | awk '$1 == \"-rw-------\" {print $6}' > /tmp/secret_path.txt\ntar -tvf /srv/lab/release.tar | awk '$6 ~ /bin\\/run$/ {split($2, o, \"/\"); print o[1]}' > /tmp/run_owner.txt\ncat /tmp/secret_path.txt /tmp/run_owner.txt\n\n# 둘째 칸은 소유자/그룹. 묶음 안의 소유자는 이 서버에 없는 계정일 수도 있다. 풀기 전에 목록으로 이상한 경로·권한을 보는 습관이 안전하다",
     TARLIST, [chk('권한이 600 인 파일의 경로를 저장했다', r'''[ "$(tr -d ' \r\n' < /tmp/secret_path.txt 2>/dev/null)" = app-2.0/conf/db.ini ]'''),
               chk('bin/run 의 소유자 이름을 저장했다', r'''[ "$(tr -d ' \r\n' < /tmp/run_owner.txt 2>/dev/null)" = ops ]'''),
               chk('묶음을 풀지 않았다', r'''[ -f /srv/lab/release.tar ] && [ -z "$(find /srv /tmp /root -name db.ini -o -name seed.sql 2>/dev/null)" ]''')])
# 3
b.nt('바깥 폴더 이름 없이 설정만 골라 풀기',
     '`/srv/lab/release.tgz` 안은 `app-2.0/conf/…`, `app-2.0/bin/…`, `app-2.0/data/…` 구조입니다. 이 중 **`conf` 아래 파일만** `/srv/lab/etc-app` 에 풀어서 `/srv/lab/etc-app/conf/db.ini`, `/srv/lab/etc-app/conf/app.ini` 가 되게 하세요. 맨 바깥 `app-2.0` 폴더는 만들지 말고, `bin`·`data` 는 풀지 마세요. `db.ini` 의 원래 권한(600)과 수정 시각도 묶음에 든 그대로여야 합니다.',
     '풀 때 경로 앞쪽 몇 단계를 떼어 내는 옵션이 있고, 묶음 안에서 원하는 경로만 뒤에 적어 고를 수 있습니다. 떼기 전의 경로로 골라야 한다는 점에 주의하세요.',
     "tar -xzf /srv/lab/release.tgz -C /srv/lab/etc-app --strip-components=1 app-2.0/conf\nfind /srv/lab/etc-app -type f -exec ls -l {} +\n\n# 고르는 이름(app-2.0/conf)은 묶음 안의 원래 경로이고, --strip-components=1 은 풀 때 앞 한 단계(app-2.0)를 떼어 낸다. -C 는 풀 위치. root 로 풀면 묶음 안의 권한이 그대로 복원된다",
     TARPART, [chk('conf 의 두 파일이 맞는 위치에 있다', r'''[ "$(cat /srv/lab/etc-app/conf/app.ini 2>/dev/null)" = port=80 ] && [ "$(cat /srv/lab/etc-app/conf/db.ini 2>/dev/null)" = password=x ]'''),
               chk('app-2.0·bin·data 는 만들지 않았다', r'''[ -d /srv/lab/etc-app/conf ] && [ ! -e /srv/lab/etc-app/app-2.0 ] && [ ! -e /srv/lab/etc-app/bin ] && [ ! -e /srv/lab/etc-app/data ] && [ "$(find /srv/lab/etc-app -type f | wc -l)" -eq 2 ]'''),
               chk('db.ini 권한과 수정 시각이 묶음 그대로다', r'''[ "$(stat -c %a /srv/lab/etc-app/conf/db.ini 2>/dev/null)" = 600 ] && [ "$(stat -c %Y /srv/lab/etc-app/conf/db.ini 2>/dev/null)" = "$(date -d '2026-01-05 10:00:00' +%s)" ]''')])
# 4
b.nt('폴더째 옮겨도 살아 있는 상대 링크로 바꾸기',
     '`/srv/lab/site/releases/v2` 안에 파일 링크가 두 개 있는데 둘 다 **절대 경로**입니다: `conf/site.pem`(→ `shared/certs/site.pem`)과 `.env`(→ `shared/app.env`). 사이트 폴더를 통째로 다른 곳에 복사하면 링크가 원래 위치를 가리켜 깨집니다. 두 링크를 **같은 파일을 가리키는 상대 링크**로 바꾸세요. (링크 자리에 파일을 복사해 넣으면 안 됩니다.)',
     '링크를 만들 때 대상을 링크가 놓일 위치 기준의 상대 경로로 계산해 주는 옵션이 있습니다. 두 링크는 깊이가 다르니 결과를 `ls -l` 로 확인하세요.',
     "ln -sfr /srv/lab/site/shared/certs/site.pem /srv/lab/site/releases/v2/conf/site.pem\nln -sfr /srv/lab/site/shared/app.env /srv/lab/site/releases/v2/.env\nls -l /srv/lab/site/releases/v2/conf/site.pem /srv/lab/site/releases/v2/.env\n\n# -r 은 링크가 놓일 폴더를 기준으로 상대 경로를 계산해 저장한다 (conf 안은 ../../../shared/..., v2 바로 아래는 ../../shared/...). realpath --relative-to 로 같은 값을 직접 구할 수도 있다",
     SITE, [chk('두 링크 모두 상대 경로 링크다', r'''[ -L /srv/lab/site/releases/v2/conf/site.pem ] && [ -L /srv/lab/site/releases/v2/.env ] && t1=$(readlink /srv/lab/site/releases/v2/conf/site.pem) && t2=$(readlink /srv/lab/site/releases/v2/.env) && case $t1 in /*) exit 1;; esac && case $t2 in /*) exit 1;; esac'''),
            chk('원래 파일을 그대로 가리킨다', r'''[ "$(readlink -f /srv/lab/site/releases/v2/conf/site.pem)" = /srv/lab/site/shared/certs/site.pem ] && [ "$(readlink -f /srv/lab/site/releases/v2/.env)" = /srv/lab/site/shared/app.env ] && [ "$(cat /srv/lab/site/releases/v2/.env)" = MODE=prod ]'''),
            chk('다른 곳으로 복사해도 링크가 살아 있다', r'''rm -rf /tmp/x; mkdir /tmp/x; cp -a /srv/lab/site /tmp/x/moved; [ "$(readlink -f /tmp/x/moved/releases/v2/conf/site.pem)" = /tmp/x/moved/shared/certs/site.pem ] && [ "$(cat /tmp/x/moved/releases/v2/.env 2>/dev/null)" = MODE=prod ]; s=$?; rm -rf /tmp/x; exit $s''')])
# 5
b.nt('호스트 목록을 쉼표로 이어 설정 줄 만들기',
     '`/srv/lab/hosts.txt` 에는 `#` 로 시작하는 설명 줄, 빈 줄, 그리고 호스트 이름이 한 줄에 하나씩 들어 있습니다. 설명 줄과 빈 줄을 뺀 호스트 이름들을 **쉼표로 이어** `ALLOWED_HOSTS=a,b,c` 한 줄(맨 끝에 쉼표 없이)로 `/srv/lab/allowed.env` 에 쓰는 스크립트 `/srv/lab/mkenv.sh` 를 만들고 **한 번 실행**해 두세요. hosts.txt 가 바뀌어도 그대로 쓸 수 있어야 합니다.',
     '여러 줄을 한 줄로 잇는 명령에 구분 문자를 지정하는 옵션이 있습니다. 먼저 필요 없는 줄을 걸러 낸 결과를 그 명령의 입력으로 넘겨 보세요.',
     "cat > /srv/lab/mkenv.sh <<'EOF'\n#!/bin/bash\nhosts=$(grep -Ev '^(#|$)' /srv/lab/hosts.txt | paste -sd, -)\necho \"ALLOWED_HOSTS=$hosts\" > /srv/lab/allowed.env\nEOF\nbash /srv/lab/mkenv.sh\ncat /srv/lab/allowed.env\n\n# paste -s 는 모든 줄을 한 줄로 잇고 -d 는 이을 때 쓸 구분 문자. 마지막에 쉼표가 남지 않는 것이 tr '\\n' ',' 보다 편하다",
     HOSTS, [chk('실행해 둔 결과가 한 줄로 맞다', r'''[ "$(cat /srv/lab/allowed.env 2>/dev/null)" = 'ALLOWED_HOSTS=app1.example.com,app2.example.com,app3.example.com' ] && [ "$(wc -l < /srv/lab/allowed.env)" -eq 1 ]'''),
             chk('hosts.txt 가 바뀌어도 맞게 만든다', r'''cp /srv/lab/hosts.txt /tmp/hosts.bak; printf '# a\nz1.example.com\n\n# b\nz2.example.com\n' > /srv/lab/hosts.txt; rm -f /srv/lab/allowed.env; bash /srv/lab/mkenv.sh >/dev/null 2>&1; got=$(cat /srv/lab/allowed.env 2>/dev/null); cp /tmp/hosts.bak /srv/lab/hosts.txt; bash /srv/lab/mkenv.sh >/dev/null 2>&1; [ "$got" = 'ALLOWED_HOSTS=z1.example.com,z2.example.com' ]''')])
# 6
b.nt('고정폭 파일에서 급여 칸만 빼기',
     '`/srv/lab/staff.dat` 는 칸 구분자 없이 **글자 위치**로 칸을 나눈 고정폭 파일입니다: 1~6번째 글자는 사번, 7~20번째는 이름(공백이 들어 있음), 21~30번째는 부서, 31~38번째는 급여입니다. 외부에 줄 파일이므로 다음 두 파일을 만드세요.\n\n- `/srv/lab/public.dat`: 급여 칸만 빼고 **나머지 칸 모양은 그대로**\n- `/srv/lab/names.txt`: 이름만 한 줄에 하나씩 (앞뒤 공백 없이)',
     '공백으로 칸을 나누는 도구는 이름 안의 공백 때문에 잘못 자릅니다. 글자 위치로 자르는 옵션을 쓰세요. 지정한 범위를 빼고 나머지를 남기는 방법도 있습니다.',
     "cut -c1-30 /srv/lab/staff.dat > /srv/lab/public.dat    # 또는 cut --complement -c31-38\ncut -c7-20 /srv/lab/staff.dat | sed 's/ *$//' > /srv/lab/names.txt\ncat /srv/lab/public.dat /srv/lab/names.txt\n\n# cut -c 는 글자 위치, -f 는 구분자로 나눈 칸. 이름에 공백이 있는 고정폭 파일에 awk '{print $2}' 를 쓰면 이름이 잘린다. GNU cut 의 --complement 는 지정한 범위의 나머지를 고른다",
     STAFF, [chk('급여 칸만 빠지고 나머지는 그대로다', r'''[ "$(sed 's/[[:space:]]*$//' /srv/lab/public.dat 2>/dev/null)" = "$(cut -c1-30 /srv/lab/staff.dat | sed 's/[[:space:]]*$//')" ] && [ "$(wc -l < /srv/lab/public.dat)" -eq 4 ]'''),
         chk('이름만 한 줄씩 저장했다', r'''[ "$(sed 's/^[[:space:]]*//; s/[[:space:]]*$//' /srv/lab/names.txt 2>/dev/null)" = "$(printf 'Kim Minsu\nLee Jiwoo\nPark Hana\nChoi Yuna')" ]'''),
         chk('원본은 그대로다', r'''[ "$(wc -l < /srv/lab/staff.dat)" -eq 4 ] && grep -q '4200000' /srv/lab/staff.dat''')])
# 7
b.nt('이미 있는 파일은 덮어쓰지 않고 옮기기',
     '`/srv/lab/incoming` 의 파일을 모두 `/srv/lab/archive` 로 옮기려 합니다. 그런데 `archive` 에 **같은 이름의 파일이 이미 있으면 그 파일을 덮어쓰면 안 됩니다**(보관본이 사라지므로). 겹치는 이름의 새 파일은 `incoming` 에 남겨 두고 사람이 따로 확인합니다. 겹치지 않는 파일은 모두 옮기세요. 이름에 공백이 있는 파일도 있습니다.',
     '`mv` 에 이미 있는 대상을 덮어쓰지 않게 하는 옵션이 있습니다. 파일을 한 개씩 확인하지 않아도 한 번에 처리됩니다.',
     "mv -n /srv/lab/incoming/* /srv/lab/archive/\nls /srv/lab/incoming /srv/lab/archive\n\n# -n(--no-clobber)은 대상에 이미 있으면 그 파일은 건너뛰고 원본을 그대로 둔다. 쓰는 도구 버전에 따라 건너뛴 경우 종료 코드가 달라질 수 있으니 스크립트에서는 결과를 따로 확인한다. cp -n 후 rm 으로 지우면 겹친 파일까지 사라진다",
     MOVE, [chk('보관본은 덮어쓰이지 않았다', r'''[ "$(cat /srv/lab/archive/a.log 2>/dev/null)" = old-a ] && [ "$(cat /srv/lab/archive/b.log 2>/dev/null)" = old-b ]'''),
            chk('겹치지 않는 파일은 모두 옮겼다', r'''[ "$(cat /srv/lab/archive/c.log 2>/dev/null)" = new-c ] && [ "$(cat /srv/lab/archive/d.log 2>/dev/null)" = new-d ] && [ "$(cat '/srv/lab/archive/e f.log' 2>/dev/null)" = new-e ]'''),
            chk('겹친 새 파일은 incoming 에 남아 있다', r'''[ "$(ls /srv/lab/incoming | tr '\n' ' ')" = 'a.log b.log ' ] && [ "$(cat /srv/lab/incoming/a.log)" = new-a ] && [ "$(cat /srv/lab/incoming/b.log)" = new-b ]''')])
# 8
b.nt('getopts 없이 긴 옵션 해석하는 작은 명령',
     '`/srv/lab/pack.sh` 를 만드세요(bash 스크립트). `getopts`·`getopt` 는 쓰지 말고 **`while` 루프와 `shift`** 로 직접 인자를 해석합니다.\n\n- `--out 이름`: 다음 인자가 값. 기본값은 `out.tgz`\n- `-v` 또는 `--verbose`: 켜고 끄는 옵션(기본 꺼짐)\n- `--`: 이후는 `-` 로 시작해도 모두 파일 이름\n- 그 밖의 `-` 로 시작하는 인자: `unknown option: 그 인자` 를 오류 출력(stderr)에 쓰고 종료 코드 2 (**표준 출력에는 아무것도 쓰지 말고**)\n- 나머지는 파일 이름. 옵션은 파일 이름 앞뒤 어디에 와도 됩니다. 공백이 든 이름도 한 개로 다뤄야 합니다.\n\n출력은 `out=이름`, `verbose=yes`(또는 `no`), 그리고 파일마다 `file=이름` 한 줄씩 이 순서입니다.',
     '인자가 남아 있는 동안 도는 루프에서 첫 인자를 패턴으로 나눠 보고, 쓴 만큼 밀어냅니다. 파일 이름을 모을 때 공백이 든 이름이 쪼개지지 않으려면 따옴표와 목록 변수를 어떻게 쓸지 생각해 보세요.',
     "cat > /srv/lab/pack.sh <<'EOF'\n#!/bin/bash\nout=out.tgz; verbose=no; files=()\nwhile [ $# -gt 0 ]; do\n  case \"$1\" in\n    --out) out=$2; shift 2 ;;\n    -v|--verbose) verbose=yes; shift ;;\n    --) shift; files+=(\"$@\"); break ;;\n    -*) echo \"unknown option: $1\" >&2; exit 2 ;;\n    *) files+=(\"$1\"); shift ;;\n  esac\ndone\necho \"out=$out\"\necho \"verbose=$verbose\"\nfor f in \"${files[@]}\"; do echo \"file=$f\"; done\nEOF\nbash /srv/lab/pack.sh --out x.tgz -v 'a b' c\n\n# 값이 따로 붙는 옵션은 shift 2, 플래그는 shift. \"$@\" 는 인자를 하나씩 따로 보존한다. -- 처리가 없으면 -v 라는 이름의 파일을 다룰 수 없다",
     CLEAN, [chk('옵션과 파일을 섞어 줘도 맞게 읽는다', r'''rm -f /tmp/o1.txt /tmp/o2.txt; bash /srv/lab/pack.sh --out x.tgz -v 'a b' c > /tmp/o1.txt 2>/dev/null; bash /srv/lab/pack.sh f1 --verbose --out y.tgz > /tmp/o2.txt 2>/dev/null; [ "$(cat /tmp/o1.txt)" = "$(printf 'out=x.tgz\nverbose=yes\nfile=a b\nfile=c')" ] && [ "$(cat /tmp/o2.txt)" = "$(printf 'out=y.tgz\nverbose=yes\nfile=f1')" ]'''),
             chk('인자가 없거나 -- 뒤에 옵션 모양이 와도 맞다', r'''rm -f /tmp/o3.txt /tmp/o4.txt; bash /srv/lab/pack.sh > /tmp/o3.txt 2>/dev/null; bash /srv/lab/pack.sh -- --odd -v > /tmp/o4.txt 2>/dev/null; [ "$(cat /tmp/o3.txt)" = "$(printf 'out=out.tgz\nverbose=no')" ] && [ "$(cat /tmp/o4.txt)" = "$(printf 'out=out.tgz\nverbose=no\nfile=--odd\nfile=-v')" ]'''),
             chk('모르는 옵션은 오류 출력과 종료 코드 2 다', r'''rm -f /tmp/o5.txt /tmp/e5.txt; bash /srv/lab/pack.sh --bogus a > /tmp/o5.txt 2> /tmp/e5.txt; s=$?; [ $s -eq 2 ] && grep -q 'unknown option: --bogus' /tmp/e5.txt && [ ! -s /tmp/o5.txt ]'''),
             chk('getopts·getopt 를 쓰지 않았다', r'''[ -f /srv/lab/pack.sh ] && ! grep -v '^[[:space:]]*#' /srv/lab/pack.sh | grep -Eq '\\bgetopts?\\b' ''')])
# 9
b.choice('sort -k2 는 두 번째 칸만 비교할까', '`host:port:name` 모양의 줄을 `sort -t: -k2` 로 정렬했습니다. 두 번째 칸(port)이 같은 줄끼리의 순서가 입력 순서가 아니라 **세 번째 칸에 따라** 달라졌습니다. 왜 그럴까요?', '키 범위를 `-k시작,끝` 으로 쓸 때 끝을 생략하면 어디까지가 키일지 생각해 보세요.',
         ['2번째 칸부터 줄 끝까지가 키라서 3번째 칸도 비교에 들어간다', '2번째 칸만 키로 쓰지만 같은 칸끼리는 입력 순서가 뒤바뀐다', '-t: 를 쓰면 sort 는 각 줄을 처음부터 끝까지 통째로 비교한다', '2번째 글자 하나만 키로 쓰기 때문에 나머지 글자가 흔들린다'], 0,
         '`-k2` 는 "2번째 칸에서 시작해 줄 끝까지"를 키로 씁니다. 그래서 2번째 칸이 같으면 3번째 칸이 순서를 정합니다. 2번째 칸 하나만 키로 쓰려면 `-k2,2` 처럼 끝도 지정합니다. 이때 키가 같은 줄끼리 입력 순서를 지키고 싶다면 `-s`(안정 정렬)를 더해야 합니다. 안 그러면 sort 는 키가 같을 때 줄 전체를 마지막 기준으로 비교합니다.')
# 10
b.fill('줄 번호를 3칸 폭에 맞춰 붙이기', '체크리스트 파일 `todo.txt` 의 각 줄 앞에 번호를 붙이는데, 번호를 **3칸 폭**으로 맞추고 번호 뒤에 `: ` 를 붙이려 합니다. 빈칸을 채우세요.', '`nl` 의 옵션은 번호 폭, 번호와 줄 사이 구분 문자, 번호 형식, 번호를 붙일 줄의 종류 등을 각각 정합니다.',
       "nl {0}3 -s': ' todo.txt", ['-w', '-n', '-b', '-v', '-i'], [0],
       '`nl -w3` 은 번호가 차지하는 칸 수(width)를 3으로, `-s` 는 번호와 본문 사이에 넣을 문자열을 정합니다. `-n` 은 번호 정렬 형식(ln·rn·rz), `-b` 는 어떤 줄에 번호를 붙일지(a 전체, t 비어 있지 않은 줄), `-v` 는 시작 번호, `-i` 는 증가 간격입니다.')
# 11
b.order('출처가 불분명한 tar 묶음을 안전하게 풀기', '인터넷에서 받은 `.tgz` 묶음을 서버에 풀려고 합니다. 먼저 **풀기 전에 안에 어떤 경로가 들어 있는지** 보고(절대 경로나 `..` 가 있는지), 그다음 풀 폴더를 준비하고, 풀고, 마지막으로 결과를 확인하는 순서로 놓으세요.', '풀기 전에 할 일과 푼 뒤에 할 일을 먼저 나눠 보세요. 풀 폴더가 있어야 -C 가 동작합니다.',
        ['tar -xzf 로 -C 옵션을 줘서 준비한 폴더에 푼다', 'ls -lR 로 풀린 파일의 위치와 권한을 확인한다', 'mkdir 로 비어 있는 풀 폴더를 만든다', 'tar -tzf 로 풀지 않고 안의 경로 목록을 읽는다'], [3, 2, 0, 1],
        '먼저 `tar -tzf` 로 목록을 읽어 절대 경로나 `../` 로 바깥에 쓰는 항목이 없는지 봅니다. 문제가 없으면 비어 있는 폴더를 만들고 `-C` 로 그 안에만 풉니다. 마지막으로 `ls -lR` 로 의도한 위치와 권한으로 풀렸는지 확인합니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import plain
plain(b, {
    2: '''# 풀지 않고 목록만 자세히 본다. 첫 칸이 권한, 둘째 칸이 소유자/그룹이다
tar -tvf /srv/lab/release.tar

# 권한이 -rw------- 인 파일과 bin/run 의 소유자를 적는다
echo app-2.0/conf/db.ini > /tmp/secret_path.txt
echo ops > /tmp/run_owner.txt

# 묶음 안의 소유자는 이 서버에 없는 계정일 수도 있다. 풀기 전에 목록으로 경로와 권한을 보는 습관이 안전하다''',
})

# 뼈대에서 핵심 줄만 채우기 (skel_sol.py)
from skel_sol import skel
skel(b, {
    8: dict(file='/srv/lab/pack.sh', runs=["bash /srv/lab/pack.sh --out x.tgz -v 'a b' c", 'bash /srv/lab/pack.sh a -- -v', 'bash /srv/lab/pack.sh --what; echo $?'], end='getopts 는 -v 같은 한 글자 옵션만 읽는다. 긴 옵션은 이렇게 직접 읽거나 다른 언어의 도구를 쓴다', code=r'''
#!/bin/bash
out=out.tgz
verbose=no
files=()                       # 파일 이름을 담는 배열. 더할 때는 files+=("$1")
while [ $# -gt 0 ]; do         # 인자가 남아 있는 동안
  case "$1" in
    -v|--verbose) verbose=yes; shift ;;
    #[ --out 이면 다음 인자를 out 에 담고 인자 두 개를 밀어낸다 (shift 2)
    #> 값이 따로 붙는 옵션은 옵션과 값, 두 칸을 함께 없앤다
    --out) out=$2; shift 2 ;;
    #]
    #[ -- 이면 shift 로 떼고, 남은 인자("$@")를 모두 files 에 더한 뒤 break 로 끝낸다
    #> -- 뒤는 - 로 시작해도 파일 이름이다. "$@" 는 공백이 든 이름도 하나씩 지킨다
    --) shift; files+=("$@"); break ;;
    #]
    #[ 그 밖에 - 로 시작하는 것(-*)은 표준 오류(>&2)에 알리고 exit 2 한다
    #> 위에서 걸리지 않은 - 는 모두 모르는 옵션이다. case 는 위에서부터 견준다
    -*) echo "unknown option: $1" >&2; exit 2 ;;
    #]
    *) files+=("$1"); shift ;;
  esac
done
echo "out=$out"
echo "verbose=$verbose"
for f in "${files[@]}"; do echo "file=$f"; done
'''),
})

if __name__ == '__main__':
    preview(b)
