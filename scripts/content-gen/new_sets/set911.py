import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 911: 배치 작업 심화 실습 (시스템 설계 단원 94, 2026-12-03 사용자: "깊지만 실습이 없다면 ... 실습을 추가").
# 범위: docs/specs/spec_system_design_category.md "단원 추가 2 (2026-12-03)" 3번 행. 심화 규칙(docs/specs/spec_advanced_sets.md): 상황만 주고 방법은 고르게 한다, 힌트는 방향만.
# 셸 배치 스크립트와 파일만 쓴다(Redis 없음). 샌드박스 etude-linux: sh=dash, awk(mawk)·date(GNU) 있음, python3·jq·crontab 없음.
# 비교한 세트:
#  - 909(배치 판단 퀴즈): 1 늦게 들어오는 데이터(909:1), 2 나쁜 행의 비율(909:3), 3 날짜마다 끝남 표시로 이어 가는 다시 계산(909:5·8)을 손으로 한다. 퀴즈 보기 문장은 다시 쓰지 않는다.
#  - 910(배치 첫 실습): 임시 파일에 쓰고 바꿔 달기·날짜 입력·성공 기록 감시. 여기서는 그것을 전제로(스크립트에 이미 들어 있다) 여러 날짜·여러 줄·여러 번의 실행을 다룬다.
#  - 677·692·710(셸 작업 제어 실습): set -e·trap·flock 같은 셸 기법을 묻는다. 3번의 "set -e 로 첫 실패에서 멈춤" 은 고칠 대상일 뿐, 셸 기법이 아니라 실패한 날짜만 다시 하게 만드는 설계를 채점한다.
#  - 780(못 처리하는 메시지 따로 두기): 메시지 한 건씩이다. 2번은 파일 전체에서 깨진 줄의 비율로 결과를 낼지 정한다.
# 새 각도: 1 지난 며칠을 다시 만들어 늦은 데이터 반영 2 깨진 줄을 모으되 비율을 넘으면 결과를 내지 않음 3 끝난 날은 건너뛰고 실패한 날만 다시 하는 다시 계산
# 학습자는 root. 경로는 모두 절대 경로. 채점은 날짜(먼 해의 날짜)·광고 번호를 매번 새로 만들고, 고치지 말라고 한 스크립트는 다시 놓는다.

def put(path, text):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"

def up(t, files, dirs=(), extra=''):
    D = f'/srv/lab/{t}'
    return (f"rm -rf {D}; mkdir -p {D} " + ' '.join(f'{D}/{x}' for x in dirs) + '; '
            + '; '.join(put(f'{D}/{n}', x) for n, x in files)
            + '; chmod +x ' + ' '.join(f'{D}/{n}' for n, _ in files) + (('; ' + extra) if extra else ''))

b = SetBuilder(911, '배치 작업 심화 실습: 늦게 온 결제, 깨진 로그 몇 줄, 중간에 멈춘 1년 치 다시 계산',
               '집계가 끝난 뒤 들어온 결제가 영영 빠지고, 깨진 로그 한 줄에 집계 전체가 죽고, 지난 날짜를 다시 계산하다 한 날짜에서 멈추면 처음부터 다시 도는 문제를 직접 겪습니다. '
               '어떻게 고칠지는 상황을 보고 고르며, 채점은 늦은 데이터·깨진 줄의 비율·실패한 날짜를 바꿔 가며 여러 번 돌려 봅니다.',
               'linux', '시스템 설계', 94, 853, '🌙',
               [{"title": "Designing Data-Intensive Applications 10장: 일괄 처리 (Kleppmann)", "url": "https://dataintensive.net/"},
                {"title": "GNU coreutils: date 입력 형식 (상대 날짜)", "url": "https://www.gnu.org/software/coreutils/manual/html_node/Relative-items-in-date-strings.html"},
                {"title": "The AWK Manual: exit 문", "url": "https://www.gnu.org/software/gawk/manual/html_node/Exit-Statement.html"}], 911)
b.advanced = True
b.use_case = '늦은 데이터·깨진 입력·중간에 멈춘 다시 계산 때문에 배치 결과가 틀어질 때, 다시 돌려도 맞는 결과가 되게 스크립트를 고칠 수 있어요.'

# ---------------------------------------------------------------- 1 지난 며칠을 다시 만들기
DAILY1 = ("#!/bin/sh\n# 일별 결제 집계. 매일 새벽 \"어제\" 날짜로 실행. 사용: daily.sh 날짜(YYYY-MM-DD)   결과: report/날짜.txt 에 \"건수 합계\"\n"
          "# events.log 한 줄: \"결제날짜 결제시각 금액\"  예) 2026-12-02 23:58 12000\n"
          "# 결제사가 결과를 늦게 주면 그 결제는 며칠 뒤에야 events.log 끝에 붙는다(결제날짜는 원래 날짜 그대로).\n"
          "D=/srv/lab/a1\n"
          "d=$1\n"
          "grep \"^$d \" $D/events.log | awk '{n++; s += $3} END {print n + 0, s + 0}' > $D/report/$d.tmp\n"
          "mv $D/report/$d.tmp $D/report/$d.txt\n")
S1 = up('a1', [('daily.sh', DAILY1)], ['report'],
        "printf '2026-11-29 10:00 100\\n2026-11-30 09:00 200\\n2026-12-01 08:00 300\\n2026-11-29 23:59 40\\n' > /srv/lab/a1/events.log")
W1 = '/srv/lab/a1/daily.sh'
E1 = '/srv/lab/a1/events.log'
R1 = '/srv/lab/a1/report'
# 채점용 날짜: 먼 해(2041~)의 아무 날. d0 이 실행 날짜, d1·d2 는 하루·이틀 전, d3 은 사흘 전
DAYS1 = ('base=$(date -d "2041-01-01 +$(( 1$(date +%N) % 3000 )) day" +%F); '
         'd0=$base; d1=$(date -d "$base -1 day" +%F); d2=$(date -d "$base -2 day" +%F); d3=$(date -d "$base -3 day" +%F); '
         f'sed -i "/^20[4-9]/d" {E1}; rm -f {R1}/$d0.txt {R1}/$d1.txt {R1}/$d2.txt {R1}/$d3.txt; ')
b.nt('결제사가 늦게 준 결제가 이미 끝난 날의 집계에서 빠졌다',
     f'결제사가 결제 결과를 **최대 이틀** 늦게 줍니다. `{W1}` 를 고쳐서, 날짜 하나로 실행하면 **늦게 들어온 결제까지 반영된 맞는 결과**가 남게 하세요. 몇 번을 다시 돌려도 결과는 같아야 합니다.\n\n'
     f'- 지금 상태 확인: `{W1} 2026-11-29; cat {R1}/2026-11-29.txt` (`2 140`). 이틀 뒤 늦은 결제가 붙고 다음 실행이 돈 뒤에도 11월 29일 결과는 그대로입니다: '
     f'`echo "2026-11-29 23:58 5" >> {E1}; {W1} 2026-12-01; cat {R1}/2026-11-29.txt`\n'
     '- 매일 새벽 실행은 입력으로 어제 날짜 하나만 줍니다. 결과 파일의 형식(`건수 합계`)은 그대로입니다.\n'
     '- 채점은 먼 해의 날짜들로 결제를 넣고, 늦은 결제를 붙여 가며 날짜를 바꿔 여러 번 돌려 봅니다. 사흘 이상 지난 날의 결과는 건드리지 않아야 합니다.',
     '늦은 결제 때문에 어느 날짜의 결과가 틀려지는지 보세요. GNU `date` 는 `date -d "2026-12-01 -2 day" +%F` 처럼 날짜를 셈합니다.',
     f"cat > {W1} <<'EOF'\n"
     "#!/bin/sh\n"
     "D=/srv/lab/a1\n"
     "for i in 2 1 0; do\n"
     "  d=$(date -d \"$1 -$i day\" +%F)\n"
     "  grep \"^$d \" $D/events.log | awk '{n++; s += $3} END {print n + 0, s + 0}' > $D/report/$d.tmp\n"
     "  mv $D/report/$d.tmp $D/report/$d.txt\n"
     "done\n"
     "EOF\n"
     f"{W1} 2026-12-01; cat {R1}/2026-11-29.txt\n\n"
     "# 늦게 오는 정도(이틀)만큼 지난 날짜를 매 실행마다 다시 만들어 덮어쓰면, 늦은 결제가 붙은 다음 실행에서 그날 결과가 고쳐진다. 결과를 덮어쓰므로 같은 날을 여러 번 만들어도 두 번 더해지지 않는다",
     S1, [chk('실행 날짜의 결제가 집계된다',
              DAYS1 + f'printf "$d0 10:00 70\\n$d0 11:00 30\\n" >> {E1}; {W1} $d0 >/dev/null 2>&1; [ "$(cat {R1}/$d0.txt 2>/dev/null)" = "2 100" ]'),
          chk('하루·이틀 늦게 들어온 결제가 다음 실행에서 반영된다',
              DAYS1 + f'printf "$d2 09:00 11\\n$d1 09:00 22\\n" >> {E1}; {W1} $d1 >/dev/null 2>&1; '
              f'printf "$d2 23:59 4\\n$d1 23:58 3\\n$d0 01:00 8\\n" >> {E1}; {W1} $d0 >/dev/null 2>&1; '
              f'[ "$(cat {R1}/$d2.txt 2>/dev/null)" = "2 15" ] && [ "$(cat {R1}/$d1.txt 2>/dev/null)" = "2 25" ] && [ "$(cat {R1}/$d0.txt 2>/dev/null)" = "1 8" ]'),
          chk('같은 날짜로 여러 번 돌려도 결과가 같다',
              DAYS1 + f'printf "$d1 09:00 6\\n$d0 09:00 7\\n" >> {E1}; {W1} $d0 >/dev/null 2>&1; {W1} $d0 >/dev/null 2>&1; {W1} $d0 >/dev/null 2>&1; '
              f'[ "$(cat {R1}/$d1.txt 2>/dev/null)" = "1 6" ] && [ "$(cat {R1}/$d0.txt 2>/dev/null)" = "1 7" ]'),
          chk('사흘 지난 날의 결과는 건드리지 않는다',
              DAYS1 + f'echo "$d3 09:00 9" >> {E1}; echo keep > {R1}/$d3.txt; {W1} $d0 >/dev/null 2>&1; [ "$(cat {R1}/$d3.txt)" = keep ]')])

# ---------------------------------------------------------------- 2 깨진 줄 비율
CLICK2 = ("#!/bin/sh\n# 광고 클릭 집계. 사용: clicks.sh 로그파일   결과: out/clicks.txt 에 \"광고ID 클릭수\" (광고ID 순)\n"
          "# 로그 한 줄: \"시각 광고ID 사용자ID\"  예) 2026-12-02T10:00:01 ad17 u9\n"
          "# 정상 줄: 칸이 정확히 3개이고, 둘째 칸이 ad 뒤에 숫자만 오는 것\n"
          "D=/srv/lab/a2\n"
          "awk 'NF != 3 || $2 !~ /^ad[0-9]+$/ { print \"깨진 줄 \" NR \": \" $0 > \"/dev/stderr\"; exit 1 }\n"
          "     { c[$2]++ }\n"
          "     END { for (a in c) print a, c[a] }' \"$1\" > $D/out/clicks.tmp || exit 1\n"
          "sort -o $D/out/clicks.tmp $D/out/clicks.tmp\n"
          "mv $D/out/clicks.tmp $D/out/clicks.txt\n")
GEN2 = ("#!/bin/sh\n# 연습용 로그 만들기. 사용: gen.sh 정상줄수 > 파일\n"
        "awk -v n=$1 'BEGIN { for (i = 1; i <= n; i++) printf \"2026-12-02T10:%02d:%02d ad%d u%d\\n\", i % 60, i % 37, i % 7, i }'\n")
S2 = up('a2', [('clicks.sh', CLICK2), ('gen.sh', GEN2)], ['out'],
        "/srv/lab/a2/gen.sh 997 > /srv/lab/a2/today.log; printf '2026-12-02T11:00:00 ad\\nbroken\\n2026-12-02T11:00:01 ad3 u1 x\\n' >> /srv/lab/a2/today.log; "
        "/srv/lab/a2/gen.sh 50 > /tmp/a2.ok; /srv/lab/a2/clicks.sh /tmp/a2.ok")
W2 = '/srv/lab/a2/clicks.sh'
O2 = '/srv/lab/a2/out/clicks.txt'
J2 = '/srv/lab/a2/rejects.txt'
RESET2 = put('/srv/lab/a2/gen.sh', GEN2) + '; chmod +x /srv/lab/a2/gen.sh; '
# 채점용 로그: 정상 g 줄(광고 번호는 매번 새로) + 깨진 k 줄. 정답 집계는 /tmp/a2.want, 깨진 줄은 /tmp/a2.bad
def log2(g, k):
    return (RESET2 + f'm=$(( 1$(date +%N) % 900 + 100 )); '
            f'awk -v n={g} -v m=$m \'BEGIN {{ for (i = 1; i <= n; i++) printf "2026-12-03T09:%02d:00 ad%d u%d\\n", i % 60, m + i % 5, i }}\' > /tmp/a2.good; '
            f'awk -v k={k} \'BEGIN {{ for (i = 1; i <= k; i++) {{ if (i % 3 == 0) print "x" i; else if (i % 3 == 1) printf "2026-12-03T10:00:00 adx%d u1\\n", i; else printf "2026-12-03T10:00:00 ad%d u1 extra\\n", i }} }}\' > /tmp/a2.bad; '
            'awk \'NR % 50 == 1 { while ((getline l < "/tmp/a2.bad") > 0) { print l; break } } { print }\' /tmp/a2.good > /tmp/a2.log; '
            'while read l; do grep -qxF "$l" /tmp/a2.log || echo "$l" >> /tmp/a2.log; done < /tmp/a2.bad; '
            'awk \'{ print $2 }\' /tmp/a2.good | sort | uniq -c | awk \'{ print $2, $1 }\' | sort > /tmp/a2.want; ')
OLD2 = f'echo "ad0 1" > {O2}; '
b.nt('깨진 로그 세 줄 때문에 클릭 집계 전체가 실패한다',
     f'`{W2}` 를 고쳐서 **깨진 줄은 `{J2}` 에 모으고 나머지로 집계**하게 하세요. 다만 깨진 줄이 **전체 줄의 1% 를 넘으면** 결과를 내지 말고 1 로 끝내야 합니다.\n\n'
     f'- 지금 상태 확인: `{W2} /srv/lab/a2/today.log; echo $?; cat {O2}` (1000줄 중 깨진 3줄 때문에 1 로 끝나고 결과는 어제 것 그대로입니다)\n'
     f'- `{J2}` 에는 이번 실행의 깨진 줄을 원래 모양 그대로 한 줄씩 남깁니다. 결과를 냈든 안 냈든 남기고, 실행마다 새로 씁니다.\n'
     f'- 결과를 내지 않을 때는 `{O2}` 가 이전 결과 그대로여야 합니다. 1% 와 같으면 결과를 냅니다.\n'
     '- 채점은 줄 수와 깨진 줄 수를 바꾼 로그를 만들어 돌려 봅니다. `gen.sh` 는 고치지 않습니다.',
     '1% 를 넘는지는 파일을 끝까지 읽은 뒤에야 알 수 있습니다. awk 는 `print > "파일"` 로 줄을 다른 파일에 쓸 수 있습니다.',
     f"cat > {W2} <<'EOF'\n"
     "#!/bin/sh\n"
     "D=/srv/lab/a2\n"
     "awk -v rej=$D/rejects.txt 'BEGIN { printf \"\" > rej }\n"
     "     NF != 3 || $2 !~ /^ad[0-9]+$/ { print > rej; bad++; next }\n"
     "     { c[$2]++ }\n"
     "     END { for (a in c) print a, c[a]; if (bad * 100 > NR) { print \"깨진 줄 \" bad \"/\" NR > \"/dev/stderr\"; exit 1 } }' \"$1\" > $D/out/clicks.tmp || exit 1\n"
     "sort -o $D/out/clicks.tmp $D/out/clicks.tmp\n"
     "mv $D/out/clicks.tmp $D/out/clicks.txt\n"
     "EOF\n"
     f"{W2} /srv/lab/a2/today.log; echo $?; cat {J2}; head -3 {O2}\n\n"
     "# 몇 줄 때문에 전체를 버리지 않되, 깨진 비율이 크면 입력 자체가 잘못된 것이니 틀린 결과를 내보내지 않는다. 모아 둔 깨진 줄로 원인을 찾는다",
     S2, [chk('깨진 줄이 1% 이하면 나머지로 집계하고 0 으로 끝난다',
              log2(997, 3) + f'{OLD2}{W2} /tmp/a2.log >/dev/null 2>&1 && sort {O2} | cmp -s - /tmp/a2.want'),
          chk('깨진 줄을 원래 모양 그대로 모은다',
              log2(497, 3) + f'rm -f {J2}; {W2} /tmp/a2.log >/dev/null 2>&1; sort /tmp/a2.bad > /tmp/a2.bads; [ "$(wc -l < {J2})" = 3 ] && sort {J2} | cmp -s - /tmp/a2.bads'),
          chk('깨진 줄이 1% 를 넘으면 결과를 내지 않고 1 로 끝난다',
              log2(189, 11) + f'{OLD2}{W2} /tmp/a2.log >/dev/null 2>&1; r=$?; [ $r = 1 ] && [ "$(cat {O2})" = "ad0 1" ] && [ "$(wc -l < {J2})" = 11 ]'),
          chk('깨진 줄이 꼭 1% 면 결과를 낸다',
              log2(990, 10) + f'{OLD2}{W2} /tmp/a2.log >/dev/null 2>&1 && sort {O2} | cmp -s - /tmp/a2.want')])

# ---------------------------------------------------------------- 3 끝난 날은 건너뛰고 실패한 날만 다시
BUILD3 = ("#!/bin/sh\n# 날짜 하나의 집계를 out/날짜/ 에 새로 만든다(이 파일은 고치지 않는다). 사용: build.sh 날짜\n"
          "# 원본이 망가진 날짜(broken.txt 에 적힌 날짜)는 part-1 만 쓰고 실패한다.\n"
          "D=/srv/lab/a3\n"
          "echo $1 >> $D/runs.log\n"
          "rm -rf $D/out/$1; mkdir -p $D/out/$1\n"
          "echo \"part1 $1\" > $D/out/$1/part-1\n"
          "sleep 0.2\n"
          "if grep -qx \"$1\" $D/broken.txt 2>/dev/null; then echo \"$1 원본 오류\" >&2; exit 1; fi\n"
          "echo \"part2 $1\" > $D/out/$1/part-2\n")
BACK3 = ("#!/bin/sh\n# 지난 날짜 다시 계산. 사용: backfill.sh 시작날짜 끝날짜   (YYYY-MM-DD, 끝 날짜 포함)\n"
         "D=/srv/lab/a3\n"
         "set -e\n"
         "d=$1\n"
         "end=$(date -d \"$2 +1 day\" +%F)\n"
         "while [ \"$d\" != \"$end\" ]; do\n"
         "  $D/build.sh $d\n"
         "  d=$(date -d \"$d +1 day\" +%F)\n"
         "done\n")
S3 = up('a3', [('build.sh', BUILD3), ('backfill.sh', BACK3)], ['out'], 'echo 2026-11-03 > /srv/lab/a3/broken.txt; : > /srv/lab/a3/runs.log')
W3 = '/srv/lab/a3/backfill.sh'
A3 = '/srv/lab/a3'
# 채점: 먼 해의 다섯 날 d1..d5. 고치지 말라 한 build.sh 는 다시 놓고, runs.log 를 비운다
DAYS3 = (put(f'{A3}/build.sh', BUILD3) + f'; chmod +x {A3}/build.sh; : > {A3}/runs.log; '
         'b=$(date -d "2041-01-01 +$(( 1$(date +%N) % 3000 )) day" +%F); '
         'd1=$b; d2=$(date -d "$b +1 day" +%F); d3=$(date -d "$b +2 day" +%F); d4=$(date -d "$b +3 day" +%F); d5=$(date -d "$b +4 day" +%F); '
         f'rm -rf {A3}/out/$d1 {A3}/out/$d2 {A3}/out/$d3 {A3}/out/$d4 {A3}/out/$d5; ')
def built(d):  # 날짜 하나가 다 만들어지고 끝남 표시가 있다
    return f'[ -e {A3}/out/{d}/part-2 ] && [ -e {A3}/out/{d}/_SUCCESS ]'
b.nt('1년 치 다시 계산이 한 날짜에서 멈추고, 다시 돌리면 처음부터 돈다',
     f'`{W3}` 를 고쳐서 **다 만든 날짜는 `out/날짜/_SUCCESS` 로 표시하고, 다시 돌리면 표시가 있는 날은 건너뛰게** 하세요. 한 날짜가 실패해도 나머지 날짜는 계속 만들고, '
     f'실패한 날짜는 `{A3}/failed.txt` 에 한 줄씩 남긴 뒤 1 로 끝냅니다. 모두 성공하면 `failed.txt` 는 비어 있고 0 으로 끝냅니다.\n\n'
     f'- 날짜 하나는 `{A3}/build.sh 날짜` 가 `out/날짜/` 에 새로 만듭니다. 원본이 망가진 날짜는 `part-1` 만 쓰고 실패합니다. `build.sh` 는 고치지 않습니다(채점이 다시 놓습니다).\n'
     f'- 지금 상태 확인: `{W3} 2026-11-01 2026-11-05; echo $?; cat {A3}/runs.log; ls {A3}/out` (11월 3일에서 멈춥니다). '
     f'`: > {A3}/broken.txt` 로 원본을 고친 뒤 다시 돌리면 1일부터 다시 만듭니다.\n'
     '- 채점은 먼 해의 날짜로 실패할 날을 바꿔 가며 여러 번 돌리고, `runs.log` 로 날짜마다 몇 번 만들었는지 셉니다.',
     '지금은 `set -e` 때문에 첫 실패에서 끝납니다. 끝남 표시를 남기는 때와, 표시가 없는 날짜(반쯤 만들다 실패한 날 포함)를 어떻게 다룰지 정해 보세요.',
     f"cat > {W3} <<'EOF'\n"
     "#!/bin/sh\n"
     "D=/srv/lab/a3\n"
     ": > $D/failed.txt\n"
     "d=$1\n"
     "end=$(date -d \"$2 +1 day\" +%F)\n"
     "while [ \"$d\" != \"$end\" ]; do\n"
     "  if [ ! -e $D/out/$d/_SUCCESS ]; then\n"
     "    if $D/build.sh $d; then touch $D/out/$d/_SUCCESS; else echo $d >> $D/failed.txt; fi\n"
     "  fi\n"
     "  d=$(date -d \"$d +1 day\" +%F)\n"
     "done\n"
     "[ ! -s $D/failed.txt ]\n"
     "EOF\n"
     f"{W3} 2026-11-01 2026-11-05; echo $?; cat {A3}/failed.txt\n"
     f": > {A3}/broken.txt; {W3} 2026-11-01 2026-11-05; echo $?; cat {A3}/runs.log\n\n"
     "# 끝남 표시는 그날 일이 다 끝난 뒤에만 남긴다. 표시가 없는 날은 반쯤 만들다 죽은 날이어도 처음부터 다시 만들고, 표시가 있는 날은 건너뛰므로 다시 돌리면 실패한 날만 다시 한다",
     S3, [chk('한 날짜가 실패해도 나머지를 만들고, 실패한 날짜를 남기고 1 로 끝난다',
              DAYS3 + f'echo $d3 > {A3}/broken.txt; {W3} $d1 $d5 >/dev/null 2>&1; r=$?; [ $r = 1 ] && [ "$(cat {A3}/failed.txt 2>/dev/null)" = "$d3" ] && '
              f'{built("$d1")} && {built("$d2")} && {built("$d4")} && {built("$d5")} && [ ! -e {A3}/out/$d3/_SUCCESS ]'),
          chk('원본을 고쳐 다시 돌리면 실패한 날짜만 다시 만들고 0 으로 끝난다',
              DAYS3 + f'echo $d2 > {A3}/broken.txt; {W3} $d1 $d5 >/dev/null 2>&1; : > {A3}/broken.txt; {W3} $d1 $d5 >/dev/null 2>&1; r=$?; '
              f'[ $r = 0 ] && [ ! -s {A3}/failed.txt ] && [ "$(grep -cx "$d2" {A3}/runs.log)" = 2 ] && [ "$(grep -cx "$d4" {A3}/runs.log)" = 1 ] && [ "$(wc -l < {A3}/runs.log)" = 6 ] && {built("$d2")}'),
          chk('끝남 표시 없이 반쯤 남은 날짜는 다시 만든다',
              DAYS3 + f': > {A3}/broken.txt; mkdir -p {A3}/out/$d4; echo "part1 $d4" > {A3}/out/$d4/part-1; {W3} $d4 $d5 >/dev/null 2>&1 && {built("$d4")} && [ "$(grep -cx "$d4" {A3}/runs.log)" = 1 ]'),
          chk('다 끝난 범위를 다시 돌리면 아무 날짜도 다시 만들지 않는다',
              DAYS3 + f': > {A3}/broken.txt; {W3} $d1 $d3 >/dev/null 2>&1; : > {A3}/runs.log; {W3} $d1 $d3 >/dev/null 2>&1 && [ ! -s {A3}/runs.log ] && {built("$d1")} && {built("$d3")}')])

# 4
b.choice('2주 늦게 들어온 환불 한 건',
         '1번 실습처럼 매 실행마다 지난 이틀을 다시 만듭니다. 그런데 결제사 장애로 2주 전 날짜의 환불 한 건이 오늘에야 들어왔습니다. 이런 일은 1년에 두세 번입니다. 어떻게 할까요?',
         '어떤 방법이 매일의 비용이 되는지 보세요.',
         ['평소처럼 이틀만 다시 만들고, 이번 일은 그 날짜만 입력으로 주어 따로 다시 돌린다',
          '이런 일이 또 올 수 있으니, 매 실행마다 지난 14일을 다시 만들도록 범위를 늘린다',
          '2주 지난 결제는 그날 집계에 넣지 않고 오늘 날짜의 집계에 더해 넣는다',
          '이틀이 지난 날짜의 집계는 확정된 것으로 보고, 늦은 환불은 무시한다'], 0,
         '날짜를 입력으로 받고 결과를 덮어쓰는 작업이라, 드문 큰 늦음은 그 날짜만 골라 다시 돌리면 맞는 값이 됩니다. 평소의 늦음에 맞춘 이틀 범위는 그대로 둡니다. '
         '범위를 14일로 늘리면 1년에 두세 번을 위해 매일 일곱 배의 일을 합니다. 오늘 날짜에 더하면 두 날 모두 틀리고, 무시하면 매출과 실제 돈이 맞지 않습니다.')
# 5
b.fill('깨진 줄이 1% 를 넘는지 보기',
       '2번 실습의 awk `END` 에서 깨진 줄 수 `bad` 가 전체의 1% 를 넘으면 실패로 끝내려 합니다. 빈칸에 들어갈 것을 고르세요.',
       '`END` 에서 전체 줄 수를 알려 주는 awk 변수입니다.',
       'END { if (bad * 100 > {0}) exit 1 }', ['NR', 'NF', 'FNR + 1', '$0'], [0],
       '`NR` 은 지금까지 읽은 줄 수라 `END` 에서는 전체 줄 수입니다. `bad * 100 > NR` 은 "깨진 줄이 1% 를 넘는다" 를 나눗셈 없이 정수로 비교한 것입니다. '
       '`NF` 는 한 줄의 칸 수이고 `$0` 은 한 줄의 내용이라 전체 줄 수가 아니며, `FNR + 1` 은 줄 수보다 하나 커서 기준이 어긋납니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import plain
plain(b, {
    1: '''# 어제 하루만이 아니라 그 앞의 이틀까지 사흘 치를 다시 센다
```edit /srv/lab/a1/daily.sh
 D=/srv/lab/a1
-d=$1
-grep "^$d " $D/events.log | awk '{n++; s += $3} END {print n + 0, s + 0}' > $D/report/$d.tmp
-mv $D/report/$d.tmp $D/report/$d.txt
+for i in 2 1 0; do
+  d=$(date -d "$1 -$i day" +%F)
+  grep "^$d " $D/events.log | awk '{n++; s += $3} END {print n + 0, s + 0}' > $D/report/$d.tmp
+  mv $D/report/$d.tmp $D/report/$d.txt
+done
```

/srv/lab/a1/daily.sh 2026-12-01; cat /srv/lab/a1/report/2026-11-29.txt

# 늦게 오는 정도(이틀)만큼 지난 날짜를 매 실행마다 다시 만들어 덮어쓰면, 늦은 결제가 붙은 다음 실행에서 그날 결과가 고쳐진다. 결과를 덮어쓰므로 같은 날을 여러 번 만들어도 두 번 더해지지 않는다''',
    2: '''# 깨진 줄에서 멈추지 말고 rejects.txt 로 옮기고 센다. 끝에서 깨진 줄이 1% 를 넘었을 때만 실패로 끝낸다
```edit /srv/lab/a2/clicks.sh
 D=/srv/lab/a2
-awk 'NF != 3 || $2 !~ /^ad[0-9]+$/ { print "깨진 줄 " NR ": " $0 > "/dev/stderr"; exit 1 }
+awk -v rej=$D/rejects.txt 'BEGIN { printf "" > rej }
+     NF != 3 || $2 !~ /^ad[0-9]+$/ { print > rej; bad++; next }
      { c[$2]++ }
-     END { for (a in c) print a, c[a] }' "$1" > $D/out/clicks.tmp || exit 1
+     END { for (a in c) print a, c[a]; if (bad * 100 > NR) { print "깨진 줄 " bad "/" NR > "/dev/stderr"; exit 1 } }' "$1" > $D/out/clicks.tmp || exit 1
 sort -o $D/out/clicks.tmp $D/out/clicks.tmp
```

/srv/lab/a2/clicks.sh /srv/lab/a2/today.log; echo $?; cat /srv/lab/a2/rejects.txt; head -3 /srv/lab/a2/out/clicks.txt

# 몇 줄 때문에 전체를 버리지 않되, 깨진 비율이 크면 입력 자체가 잘못된 것이니 틀린 결과를 내보내지 않는다. 모아 둔 깨진 줄로 원인을 찾는다''',
    3: '''# 한 날짜가 실패해도 멈추지 말고 failed.txt 에 적고 넘어간다. 성공한 날짜에는 _SUCCESS 를 남겨 다음 실행이 건너뛰게 한다
```edit /srv/lab/a3/backfill.sh
 D=/srv/lab/a3
-set -e
+: > $D/failed.txt
 d=$1
```

```edit /srv/lab/a3/backfill.sh
 while [ "$d" != "$end" ]; do
-  $D/build.sh $d
+  if [ ! -e $D/out/$d/_SUCCESS ]; then
+    if $D/build.sh $d; then touch $D/out/$d/_SUCCESS; else echo $d >> $D/failed.txt; fi
+  fi
   d=$(date -d "$d +1 day" +%F)
 done
+[ ! -s $D/failed.txt ]
```

/srv/lab/a3/backfill.sh 2026-11-01 2026-11-05; echo $?; cat /srv/lab/a3/failed.txt
: > /srv/lab/a3/broken.txt; /srv/lab/a3/backfill.sh 2026-11-01 2026-11-05; echo $?; cat /srv/lab/a3/runs.log

# 끝남 표시는 그날 일이 다 끝난 뒤에만 남긴다. 표시가 없는 날은 반쯤 만들다 죽은 날이어도 처음부터 다시 만들고, 표시가 있는 날은 건너뛰므로 다시 돌리면 실패한 날만 다시 한다'''
})

if __name__ == '__main__':
    preview(b)
