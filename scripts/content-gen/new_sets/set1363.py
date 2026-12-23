import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1363: 시스템 설계 단원 94(배치 작업) 쉬운 실습 — 퀴즈 909 바로 뒤(1079 앞)에 둔다. 실습 4개 + 퀴즈 2개(객관식·빈칸).
# 근거: 2026-12-16 Jiho "분야별로 실습 세트들의 빈틈 채우기 작업 하자 아직 공개안한 분야들이 빈틈 작업 한적은 없으니"(코디네이터 전달),
#   규칙(2026-12-02) "퀴즈로 배웠으면 실습을 해주는 구조". 909(늦게 들어온 주문·나쁜 행 한 줄·운영 DB 나눠 읽기·1년 치 다시 계산·키셋 빈칸)를
#   막 끝낸 사람이 같은 판단을 진짜 MariaDB 에서 손으로 해 본다.
# 비교한 세트(new_sets·migrations·02_content_snapshot 을 영어 명령과 한국어 표현으로 grep, 2026-12-16: OFFSET·id >·LIMIT 1000·키셋·rejects·깨진 줄·1%·
#   START TRANSACTION·DO SLEEP·INTERVAL 3 DAY·사흘·PAUSE·throttle·쉬었다):
#   908·909(퀴즈), 910(다시 돌리면 두 배·어제만 아는 작업·조용한 실패), 1079(flock·반쯤 쓴 파일·xargs -P·timeout·_SUCCESS),
#   911(심화, 파일·awk: 이틀 늦은 결제를 날짜 파일로 다시 쓰기, 깨진 줄을 rejects.txt 로 빼고 1% 넘으면 실패, _SUCCESS 로 건너뛰는 1년 치 다시 계산),
#   506:8(OFFSET 페이징 쿼리 하나를 키셋으로 — 성능), 561:5(오래된 행을 LIMIT 로 나눠 지우기), 1081(updated_at 증분 동기화의 같은 초).
#   겹치지 않게:
#   1 내보내기 루프가 OFFSET 이라 도는 사이 탈퇴한 회원만큼 뒤 회원을 건너뜀 → 마지막 번호 다음부터 1000행(키셋). 506:8 은 쿼리 하나의 속도, 909:7 은 빈칸이다.
#   2 정산 파일 적재: 깨진 줄에서 멈추며 앞 줄만 들어가 반쯤 적재 → 깨진 줄은 DB 의 rejects 표(줄 번호·원래 줄)로, 1% 넘으면 하나도 넣지 않고 실패, 넣을 때는 한 트랜잭션.
#     911:2 와 "1% 문턱" 은 같지만, 저기는 awk 집계 결과 파일이고 여기는 DB 적재의 반쯤 적재(트랜잭션)와 격리 표다. 그래서 문턱 빈칸(911:5)은 넣지 않았다.
#   3 늦게 들어온 주문 때문에 사흘 치를 다시 집계하되, 다시 만드는 동안 대시보드가 빈 날을 보지 않게 한 트랜잭션으로, 마감된 날은 건드리지 않게.
#     911:1 은 날짜 파일을 다시 쓰는 쪽이라 트랜잭션·읽는 쪽 시야가 없다.
#   4 다시 계산이 운영 DB 를 쉬지 않고 두드림 → 날짜 사이에 쉬고, 멈춤 표시 파일(gh-ost 의 throttle flag file 과 같은 생각)이 있으면 기다리기.
#     911:3 은 끝난 날짜 건너뛰기, 1079:3 은 동시에 4개다.
# 샌드박스 linux-db(etude-linux-db: ubuntu 22.04, sh=dash, MariaDB 10.6 REPEATABLE-READ, sql_mode STRICT_TRANS_TABLES). setup 이 DBUP 으로 MariaDB 를 띄운다.
#   채점은 매번 무작위 크기·번호·날짜로 데이터를 다시 만들거나 따로 넣고 학습자 스크립트를 돌린 뒤 결과 행과 시각 기록을 본다(재실행 가능, 끝에 지움).
#   3번은 대시보드 흉내 읽기를 0.05초마다 돌려 빈 날이 보이는지 보고, 4번은 day.sh 가 남기는 ms 시각으로 쉰 시간과 멈춤을 본다. 학습자는 root. 채점은 dash.

def put(path, text):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"

def setup(t, files, sql, extra=''):
    D = f'/srv/lab/{t}'
    return (DBUP + f"; umask 022; rm -rf {D}; mkdir -p {D}; " + '; '.join(put(f'{D}/{n}', x) for n, x in files)
            + '; chmod +x ' + ' '.join(f'{D}/{n}' for n, x in files if n.endswith('.sh'))
            + f"; echo {base64.b64encode(sql.encode()).decode()} | base64 -d | mariadb" + (('; ' + extra) if extra else ''))

RND = "r=$(od -An -N4 -tu4 /dev/urandom | tr -d ' '); "

b = SetBuilder(1363, '배치 실습 4: 도는 사이 건너뛴 회원, 깨진 줄에 반쯤 들어간 정산, 사흘 치 다시 집계, 쉬어 가며 다시 계산',
               '앞 퀴즈에서 고른 배치 판단을 진짜 MariaDB 에서 해 봅니다. 내보내기를 마지막 번호 다음부터 1000행씩 읽게 고치고, 깨진 줄은 격리 표에 모으며 1% 를 넘으면 '
               '하나도 넣지 않게 하고, 늦게 들어온 주문까지 사흘 치를 한 트랜잭션으로 다시 집계하고, 다시 계산이 날짜 사이에 쉬고 멈춤 표시를 따르게 합니다.',
               'linux-db', '시스템 설계', 94, 0, '📦',
               [{"title": "MariaDB: Pagination Optimization (키셋)", "url": "https://mariadb.com/kb/en/pagination-optimization/"},
                {"title": "MariaDB: START TRANSACTION", "url": "https://mariadb.com/kb/en/start-transaction/"},
                {"title": "MariaDB: InnoDB Lock Modes", "url": "https://mariadb.com/kb/en/innodb-lock-modes/"},
                {"title": "gh-ost: throttle (flag file)", "url": "https://github.com/github/gh-ost/blob/master/doc/throttle.md"}], 1363)
b.use_case = '운영 DB 에서 큰 표를 나눠 읽고, 깨진 줄이 섞인 파일을 안전하게 넣고, 늦은 데이터까지 다시 집계하고, 운영을 해치지 않게 다시 계산할 때 그대로 쓸 수 있어요.'

# ---------------------------------------------------------------- 1 OFFSET 내보내기가 건너뛴 회원
D1 = '/srv/lab/k1'
EXPORT1 = f'''#!/bin/sh
# 파트너사로 보낼 동의 회원 목록. 사용: export.sh 출력파일   (한 줄: 번호<탭>이메일, 번호 순)
D={D1}
off=0
: > "$1"
while :; do
  mariadb -N crm -e "SELECT id, email FROM members WHERE agreed = 1 ORDER BY id LIMIT 1000 OFFSET $off" > /tmp/page.txt
  [ -s /tmp/page.txt ] || break
  cat /tmp/page.txt >> "$1"
  $D/between.sh     # 묶음 사이에 할 일(운영 DB 를 쉬게 함). 지우지 마세요
  off=$((off + 1000))
done
'''
BETWEEN1 = '#!/bin/sh\n# 묶음 사이에 할 일. 지금은 잠깐 쉰다(채점은 이 파일을 바꿔 놓고 돌린다)\nsleep 0.2\n'
WITHDRAW1 = f'''#!/bin/sh
# 내보내기가 도는 사이 탈퇴가 일어나는 것을 흉내 낸다: 묶음 사이마다 번호가 가장 작은 동의 회원 30명을 지운다
mariadb crm -e "DELETE FROM members WHERE agreed = 1 ORDER BY id LIMIT 30"
'''
MKDATA1 = ("DELETE FROM members; INSERT INTO members SELECT seq * 3 - seq % 2, CONCAT('u', seq, '@example.com'), IF(seq % 5 = 0, 0, 1) FROM seq_1_to_")
SQL1 = ("DROP DATABASE IF EXISTS crm; CREATE DATABASE crm; USE crm;\n"
        "CREATE TABLE members (id INT PRIMARY KEY, email VARCHAR(60) NOT NULL, agreed TINYINT NOT NULL) ENGINE=InnoDB;\n"
        + MKDATA1 + "5200;\n")
S1 = setup('k1', [('export.sh', EXPORT1), ('between.sh', BETWEEN1), ('withdraw.sh', WITHDRAW1)], SQL1, f"cp {D1}/between.sh /var/tmp/.lab_k1_between")
SOL1 = f'''cd {D1}; cp between.sh /tmp/b.bak; cp withdraw.sh between.sh
mariadb -N crm -e "SELECT COUNT(*) FROM members WHERE agreed = 1"; ./export.sh /tmp/out.txt; wc -l < /tmp/out.txt
mariadb -N crm -e "SELECT COUNT(*) FROM members WHERE agreed = 1"    # 끝까지 남은 회원보다 적게 내보냈다
cp /tmp/b.bak between.sh
cat > {D1}/export.sh <<'EOF'
#!/bin/sh
# 파트너사로 보낼 동의 회원 목록. 사용: export.sh 출력파일   (한 줄: 번호<탭>이메일, 번호 순)
D={D1}
last=0
: > "$1"
while :; do
  mariadb -N crm -e "SELECT id, email FROM members WHERE agreed = 1 AND id > $last ORDER BY id LIMIT 1000" > /tmp/page.txt
  [ -s /tmp/page.txt ] || break
  cat /tmp/page.txt >> "$1"
  last=$(tail -1 /tmp/page.txt | cut -f1)
  $D/between.sh     # 묶음 사이에 할 일(운영 DB 를 쉬게 함). 지우지 마세요
done
EOF
mariadb crm -e "{MKDATA1}5200"; cp withdraw.sh between.sh; ./export.sh /tmp/out.txt; cp /tmp/b.bak between.sh
wc -l < /tmp/out.txt; mariadb -N crm -e "SELECT COUNT(*) FROM members WHERE agreed = 1"

# OFFSET 은 "앞에서 몇 행 건너뛰기" 라, 도는 사이 앞쪽 행이 지워지면 아직 안 읽은 행이 그만큼 앞으로 당겨져 건너뛰어진다(넣어지면 두 번 읽힌다)
# 마지막으로 읽은 번호 다음부터(id > last) 읽으면 앞쪽이 바뀌어도 상관없고, 기본 키로 바로 찾아가서 뒤로 갈수록 느려지지도 않는다
# 묶음 사이에 쉬면 운영 DB 가 다른 요청을 처리할 틈이 생긴다'''
G1 = (RND + f'D={D1}; n=$((4000 + r % 2000)); O=/tmp/.k1_out; C=/tmp/.k1_calls; rm -f $O $C; '
      f'mariadb crm -e "{MKDATA1}$n"; '
      'mariadb -N crm -e "SELECT id, email FROM members WHERE agreed = 1 ORDER BY id" > /tmp/.k1_all; '
      'printf \'#!/bin/sh\\nwc -l < /tmp/.k1_out >> /tmp/.k1_calls\\nmariadb crm -e "DELETE FROM members WHERE agreed = 1 ORDER BY id LIMIT 30"\\n\' > $D/between.sh; chmod +x $D/between.sh; '
      f'timeout 12 $D/export.sh $O >/dev/null 2>&1; cp /var/tmp/.lab_k1_between $D/between.sh; '
      'mariadb -N crm -e "SELECT id FROM members WHERE agreed = 1 ORDER BY id" > /tmp/.k1_live; ')
b.nt('내보내기가 도는 사이 탈퇴가 생기자 뒤쪽 회원이 빠졌다',
     f'파트너사로 보낼 동의 회원 목록을 운영 DB 에서 `{D1}/export.sh 출력파일` 로 만듭니다(DB `crm`, 표 `members`). 한꺼번에 읽지 않으려고 1000명씩 나눠 읽는데, '
     '`LIMIT 1000 OFFSET n` 으로 읽어서 도는 사이 탈퇴(행 삭제)가 생기면 **아직 읽지 않은 회원이 빠집니다**.\n\n'
     f'- 지금 상태 확인: `cd {D1}; cp between.sh /tmp/b.bak; cp withdraw.sh between.sh; ./export.sh /tmp/out.txt; cp /tmp/b.bak between.sh; '
     'wc -l < /tmp/out.txt; mariadb -N crm -e "SELECT COUNT(*) FROM members WHERE agreed = 1"` '
     '(`withdraw.sh` 는 묶음 사이마다 번호가 가장 작은 동의 회원 30명을 지워 탈퇴를 흉내 냅니다. 끝까지 남은 회원보다 적게 나옵니다. 다시 해 보려면 이 문제를 다시 시작하세요)\n\n'
     '`export.sh` 를 고쳐 **앞 묶음에서 읽은 마지막 회원 번호 다음부터 1000명씩** 읽게 하세요.\n\n'
     '- 출력 모양(`번호<탭>이메일`, 번호 순)은 그대로이고, 같은 회원이 두 번 나오면 안 됩니다. 끝까지 탈퇴하지 않은 동의 회원은 모두 나와야 합니다.\n'
     '- 묶음마다 `between.sh` 를 부르는 것은 그대로 둡니다. `between.sh` 는 채점이 바꿔 놓고 돌리니 고치지 마세요.\n\n'
     '채점은 회원 수를 바꿔 표를 다시 만들고, 묶음 사이마다 탈퇴를 일으키며 내보내기를 돌려 봅니다.',
     '`OFFSET` 은 "앞에서 몇 행 건너뛰기" 입니다. 앞쪽 행이 지워져도 흔들리지 않는 다음 묶음의 시작점으로 무엇을 기억해 두면 될지 생각해 보세요. '
     '`tail -1 파일` 은 마지막 줄을, `cut -f1` 은 탭으로 나뉜 첫 칸을 꺼냅니다(`mariadb -N` 의 칸 구분은 탭입니다).',
     SOL1, S1,
     [chk('도는 사이 탈퇴가 생겨도 남은 회원이 빠짐없이 한 번씩 나온다',
          G1 + '[ -s $O ] && cut -f1 $O > /tmp/.k1_got && sort -n -c -u /tmp/.k1_got 2>/dev/null && sort /tmp/.k1_got > /tmp/.k1_gs && sort /tmp/.k1_live > /tmp/.k1_ls && '
          '[ -z "$(comm -23 /tmp/.k1_ls /tmp/.k1_gs)" ] && [ -z "$(grep -vxFf /tmp/.k1_all $O)" ]'),
      chk('1000명씩 나눠 읽고 묶음마다 between.sh 를 부른다',
          G1 + '[ -s $C ] && awk \'{ d = $1 - p; p = $1; if (d > m) m = d; if (d < 0) bad = 1 } END { exit !(NR >= 3 && m == 1000 && !bad) }\' $C')])

# ---------------------------------------------------------------- 2 깨진 줄에서 반쯤 들어간 정산 파일
D2 = '/srv/lab/k2'
LOAD2 = '''#!/bin/sh
# 결제사 정산 파일을 pay.payments 에 넣는다. 사용: load.sh 파일   (한 줄: 주문번호,결제일,금액)
sed 's/^\\(.*\\),\\(.*\\),\\(.*\\)$/INSERT INTO payments VALUES (\\1, '"'"'\\2'"'"', \\3);/' "$1" | mariadb pay
'''
# 정산 파일 만들기: 사용 mkfile.sh 파일 줄수 깨진줄수 시작번호  (깨진 줄은 앞 1/3 뒤에 흩어 넣는다)
MKFILE2 = r'''#!/bin/sh
awk -v n=$2 -v k=$3 -v s=$4 -v seed=$5 'BEGIN { srand(seed); split("x%d,2026-12-01,500|%d,2026-12-01|%d,2026/12/01,300|%d,2026-12-01,5O0|%d,,700|%d,2026-12-01,700,9|%d;2026-12-01;800", bad, "|")
  while (c < k) { p = int(n / 3) + 1 + int(rand() * (n - n / 3)); if (!(p in at)) { at[p] = 1; c++ } }
  for (i = 1; i <= n; i++) if (i in at) printf bad[1 + (j++ % 7)] "\n", s + i; else printf "%d,2026-12-%02d,%d\n", s + i, 1 + i % 28, 1000 + (i * 37) % 9000 }' > "$1"
'''
SQL2 = ("DROP DATABASE IF EXISTS pay; CREATE DATABASE pay; USE pay;\n"
        "CREATE TABLE payments (order_id BIGINT PRIMARY KEY, paid_on DATE NOT NULL, amount INT NOT NULL) ENGINE=InnoDB;\n"
        "CREATE TABLE rejects (file VARCHAR(100) NOT NULL, line_no INT NOT NULL, raw VARCHAR(300) NOT NULL, PRIMARY KEY (file, line_no)) ENGINE=InnoDB;\n")
S2 = setup('k2', [('load.sh', LOAD2), ('mkfile.sh', MKFILE2)], SQL2,
           f"mkdir -p {D2}/in; {D2}/mkfile.sh {D2}/in/settle_1201.csv 2000 7 70000 11; {D2}/mkfile.sh {D2}/in/settle_1202.csv 1500 40 80000 12; "
           f"md5sum {D2}/mkfile.sh > /var/tmp/.lab_k2_md5")
SOL2 = f'''cd {D2}; ./load.sh in/settle_1201.csv; echo $?; mariadb -N pay -e "SELECT COUNT(*) FROM payments"; wc -l < in/settle_1201.csv   # 깨진 줄 앞까지만 들어갔다
mariadb pay -e "DELETE FROM payments"
cat > {D2}/load.sh <<'EOF'
#!/bin/sh
# 결제사 정산 파일을 pay.payments 에 넣는다. 사용: load.sh 파일   (한 줄: 주문번호,결제일,금액)
f=$1; name=$(basename "$f")
ok='^[0-9]+,[0-9]{{4}}-[0-9]{{2}}-[0-9]{{2}},[0-9]+$'
total=$(wc -l < "$f")
grep -nvE "$ok" "$f" > /tmp/bad.txt          # "줄번호:원래 줄"
bad=$(wc -l < /tmp/bad.txt)
# 깨진 줄은 결과와 상관없이 격리 표에 남긴다
sed "s/^\\([0-9]*\\):\\(.*\\)$/INSERT INTO rejects VALUES ('$name', \\1, '\\2');/" /tmp/bad.txt | mariadb pay || exit 1
if [ $((bad * 100)) -gt "$total" ]; then
  echo "깨진 줄 $bad / $total 줄: 1% 를 넘어 넣지 않음" >&2
  exit 1
fi
# 좋은 줄은 한 트랜잭션으로: 중간에 실패하면 하나도 남지 않는다
{{ echo "START TRANSACTION;"
  grep -E "$ok" "$f" | sed 's/^\\(.*\\),\\(.*\\),\\(.*\\)$/INSERT INTO payments VALUES (\\1, '"'"'\\2'"'"', \\3);/'
  echo "COMMIT;"; }} | mariadb pay
EOF
./load.sh in/settle_1201.csv; echo $?; ./load.sh in/settle_1202.csv; echo $?
mariadb pay -e "SELECT COUNT(*) FROM payments; SELECT file, COUNT(*) FROM rejects GROUP BY file"

# 깨진 줄 하나에 전체가 멈추면 하루치가 빈다. 그렇다고 조용히 버리면 수집기가 망가져도 모른다. 따로 모아 두고(누가 언제든 볼 수 있게) 나머지로 진행한다
# 깨진 비율이 문턱을 넘으면 파일 자체가 이상한 것이니 아무것도 넣지 않고 실패로 알린다
# 줄마다 자동 커밋하며 넣으면 중간 실패 때 앞 줄만 남는다. 한 트랜잭션으로 넣으면 "전부 아니면 하나도" 다'''
G2 = (RND + f'D={D2}; s=$(( (r % 90000 + 10000) * 10000 )); F=/tmp/.k2_$s.csv; N=$(basename $F); '
      "cnt() { mariadb -N pay -e \"SELECT COUNT(*) FROM payments WHERE order_id > $s AND order_id <= $s + 2000\"; }; "
      "rj() { mariadb -N pay -e \"SELECT CONCAT(line_no, ':', raw) FROM rejects WHERE file = '$N' ORDER BY line_no\"; }; "
      "rmk() { mariadb pay -e \"DELETE FROM payments WHERE order_id > $s AND order_id <= $s + 2000; DELETE FROM rejects WHERE file = '$N'\"; rm -f $F; }; "
      f'md5sum -c --quiet /var/tmp/.lab_k2_md5 >/dev/null 2>&1 || exit 1; ')
b.nt('깨진 줄 하나에서 멈추며 정산이 반쯤만 들어갔다',
     f'결제사가 매일 보내는 정산 파일(`주문번호,결제일,금액`)을 `{D2}/load.sh 파일` 이 DB `pay` 의 `payments` 표에 넣습니다. 줄마다 INSERT 를 만들어 넣기 때문에, '
     '파일 중간에 깨진 줄이 있으면 거기서 오류로 멈추고 **그 앞의 줄만 들어간 채** 끝납니다. 다시 돌리면 이미 들어간 줄이 중복 오류를 냅니다.\n\n'
     f'- 지금 상태 확인: `cd {D2}; ./load.sh in/settle_1201.csv; echo $?; mariadb -N pay -e "SELECT COUNT(*) FROM payments"; wc -l < in/settle_1201.csv`\n'
     '- 시험할 파일은 `in/` 에 둘 있습니다. 넣은 것을 지우려면 `mariadb pay -e "DELETE FROM payments; DELETE FROM rejects"`.\n\n'
     '`load.sh` 를 고쳐 다음을 지키게 하세요.\n\n'
     '- 올바른 줄은 `숫자,YYYY-MM-DD,숫자` 세 칸입니다. 그 밖의 줄(칸 수가 다르거나, 숫자 자리에 글자가 있거나, 날짜 모양이 다른 줄)은 깨진 줄입니다. 깨진 줄에 따옴표는 없습니다.\n'
     '- 깨진 줄은 `rejects` 표에 `(파일 이름, 줄 번호, 원래 줄)` 로 남깁니다. 파일 이름은 경로를 뺀 이름(`basename`)이고, 줄 번호는 1부터 셉니다. 넣든 안 넣든 남깁니다.\n'
     '- 깨진 줄이 전체 줄 수의 **1% 를 넘으면** `payments` 에는 한 줄도 넣지 않고 종료 코드 1 로 끝냅니다.\n'
     '- 1% 이하이면 올바른 줄을 **모두 한 트랜잭션으로** 넣고 종료 코드 0 으로 끝냅니다.\n'
     '- 모양은 올바르지만 DB 가 거절하는 줄(예: 파일 안에 같은 주문번호가 두 번)이 있으면, `payments` 에는 한 줄도 남지 않고 0 이 아닌 종료 코드로 끝나야 합니다.\n\n'
     '채점은 처음 보는 주문번호로 1000줄쯤 되는 파일을 만들어 깨진 줄이 딱 1% 일 때, 1% 를 조금 넘을 때, 중간에 주문번호가 겹치는 줄이 있을 때를 넣어 봅니다.',
     '`grep -E` 에 줄 전체 모양(`^...$`)을 주면 올바른 줄만, `-v` 를 더하면 깨진 줄만 고를 수 있고, `-n` 을 붙이면 앞에 `줄번호:` 가 붙습니다. '
     '셸의 `$(( ))` 는 정수만 다루니 "1% 를 넘는다" 는 `깨진수 * 100 > 전체수` 로 비교하세요. 넣을 INSERT 들을 `START TRANSACTION;` 과 `COMMIT;` 사이에 두고 '
     '`mariadb` 한 번에 보내면, 중간에 오류가 나도 클라이언트가 커밋 전에 멈춰 하나도 남지 않습니다.',
     SOL2, S2,
     [chk('깨진 줄이 1% 이하면 나머지를 모두 넣고 깨진 줄을 rejects 에 남긴다',
          G2 + f'$D/mkfile.sh $F 1000 10 $s $((r % 1000)); grep -nvE "^[0-9]+,[0-9]{{4}}-[0-9]{{2}}-[0-9]{{2}},[0-9]+$" $F > /tmp/.k2_exp; '
          f'$D/load.sh $F >/dev/null 2>&1; rc=$?; c=$(cnt); j=$(rj); rmk; [ $rc = 0 ] && [ "$c" = 990 ] && [ "$j" = "$(cat /tmp/.k2_exp)" ]'),
      chk('1% 를 넘으면 하나도 넣지 않고 실패하며, 깨진 줄은 남긴다',
          G2 + f'$D/mkfile.sh $F 1000 11 $s $((r % 1000)); '
          f'$D/load.sh $F >/dev/null 2>&1; rc=$?; c=$(cnt); j=$(rj | wc -l); rmk; [ $rc = 1 ] && [ "$c" = 0 ] && [ "$j" = 11 ]'),
      chk('DB 가 중간 줄을 거절하면 앞 줄도 남기지 않고 실패한다',
          G2 + f'$D/mkfile.sh $F.t 1000 5 $s $((r % 1000)); awk -v at=$((500 + r % 400)) \'NR == 1 {{ f = $0 }} {{ print }} NR == at {{ print f }}\' $F.t > $F; rm -f $F.t; '
          f'$D/load.sh $F >/dev/null 2>&1; rc=$?; c=$(cnt); rmk; [ $rc != 0 ] && [ "$c" = 0 ]')])

# ---------------------------------------------------------------- 3 사흘 치 다시 집계, 빈 날 안 보이게
D3 = '/srv/lab/k3'
ROLLUP3 = '''#!/bin/sh
# 매일 00:10 에 전날 매출을 sales.daily 에 다시 만든다. 사용: rollup.sh 실행날짜(YYYY-MM-DD)
d=$(date -d "$1 -1 day" +%F)
mariadb sales -e "
DELETE FROM daily WHERE day = '$d';
DO SLEEP(0.5);  -- 무거운 집계 흉내(지우지 마세요)
INSERT INTO daily SELECT DATE(created_at), COUNT(*), SUM(amount) FROM orders
  WHERE created_at >= '$d' AND created_at < '$d' + INTERVAL 1 DAY GROUP BY DATE(created_at);"
'''
WATCH3 = '''#!/bin/sh
# 대시보드 흉내: 0.05초마다 daily 의 행 수를 찍는다. 사용: watch.sh 시작날짜 끝날짜(끝 미포함)   (Ctrl+C 로 멈춤)
while :; do mariadb -N sales -e "SELECT COUNT(*) FROM daily WHERE day >= '$1' AND day < '$2'"; sleep 0.05; done
'''
SQL3 = ("DROP DATABASE IF EXISTS sales; CREATE DATABASE sales; USE sales;\n"
        "CREATE TABLE orders (id INT AUTO_INCREMENT PRIMARY KEY, created_at DATETIME NOT NULL, amount INT NOT NULL, KEY (created_at)) ENGINE=InnoDB;\n"
        "CREATE TABLE daily (day DATE PRIMARY KEY, cnt INT NOT NULL, revenue BIGINT NOT NULL) ENGINE=InnoDB;\n"
        "INSERT INTO orders (created_at, amount) SELECT '2026-12-01' + INTERVAL (seq * 7919) % (15 * 86400) SECOND, 1000 + seq * 13 % 9000 FROM seq_1_to_3000;\n"
        "INSERT INTO daily SELECT DATE(created_at), COUNT(*), SUM(amount) FROM orders WHERE created_at < '2026-12-10' GROUP BY DATE(created_at);\n"
        "-- 집계가 돈 뒤에 늦게 들어온 주문\n"
        "INSERT INTO orders (created_at, amount) VALUES ('2026-12-07 23:58:00', 5000), ('2026-12-08 12:00:00', 7000), ('2026-12-08 23:59:00', 3000);\n")
S3 = setup('k3', [('rollup.sh', ROLLUP3), ('watch.sh', WATCH3)], SQL3)
SOL3 = f'''cd {D3}; mariadb sales -e "SELECT * FROM daily WHERE day >= '2026-12-05'"
./watch.sh 2026-12-07 2026-12-10 & sleep 0.3; ./rollup.sh 2026-12-10; sleep 0.3; kill $!    # 다시 만드는 동안 행 수가 줄어 보인다
cat > {D3}/rollup.sh <<'EOF'
#!/bin/sh
# 매일 00:10 에 전날 매출을 sales.daily 에 다시 만든다. 사용: rollup.sh 실행날짜(YYYY-MM-DD)
s=$(date -d "$1 -3 day" +%F)
mariadb sales -e "
START TRANSACTION;
DELETE FROM daily WHERE day >= '$s' AND day < '$1';
DO SLEEP(0.5);  -- 무거운 집계 흉내(지우지 마세요)
INSERT INTO daily SELECT DATE(created_at), COUNT(*), SUM(amount) FROM orders
  WHERE created_at >= '$s' AND created_at < '$1' GROUP BY DATE(created_at);
COMMIT;"
EOF
./watch.sh 2026-12-07 2026-12-10 & sleep 0.3; ./rollup.sh 2026-12-10; sleep 0.3; kill $!
mariadb sales -e "SELECT * FROM daily WHERE day >= '2026-12-05'"

# 늦게 들어오는 데이터가 있으면, 한 번 집계로 끝내지 말고 늦을 수 있는 기간만큼 매번 다시 만든다. 그보다 오래된 날은 마감된 숫자라 건드리지 않는다
# 지우고 다시 넣는 사이 읽는 쪽은 빈 날을 본다. 한 트랜잭션 안에서 지우고 넣으면, 읽는 쪽은 커밋 전까지 옛 숫자를, 커밋 뒤에는 새 숫자를 본다(MVCC)
# 주문이 다 취소된 날은 다시 넣을 행이 없어 사라진다. "있으면 고치기"(ON DUPLICATE KEY UPDATE)만 하면 그런 날의 옛 숫자가 남는다
# 표 전체를 새로 만들 때는 새 표를 채운 뒤 RENAME TABLE 로 한순간에 바꾸는 방법(1081 의 2번)이 맞다. 여기서는 마감된 날은 그대로 두고 사흘 치 행만 바꾸므로, 표를 통째로 바꾸지 않고 한 트랜잭션 안에서 그 행들만 바꾼다'''
G3 = (RND + 'R=$(date -d "2025-03-10 +$((r % 200)) day" +%F); dy() { date -d "$R $1 day" +%F; }; '
      "o() { mariadb sales -e \"INSERT INTO orders (created_at, amount) VALUES ('$(dy $1) $2', $3)\"; }; "
      "mark() { for k in -5 -4 -3 -2 -1 0; do mariadb sales -e \"INSERT INTO daily VALUES ('$(dy $k)', 999, 1)\"; done; }; "
      "tru() { mariadb -N sales -e \"SELECT COUNT(*), SUM(amount) FROM orders WHERE DATE(created_at) = '$(dy $1)'\" | tr '\\t' ' '; }; "
      "got() { mariadb -N sales -e \"SELECT CONCAT(cnt, ' ', revenue) FROM daily WHERE day = '$(dy $1)'\"; }; "
      "rm3() { mariadb sales -e \"DELETE FROM orders WHERE created_at >= '$(dy -6)' AND created_at < '$(dy 2)'; DELETE FROM daily WHERE day >= '$(dy -6)' AND day < '$(dy 2)'\"; }; "
      f"grep -q '^DO SLEEP(0.5);' {D3}/rollup.sh || exit 1; ")
b.nt('늦게 들어온 주문이 빠진 집계, 다시 만드는 동안 빈 날을 보는 대시보드',
     f'`{D3}/rollup.sh 실행날짜` 는 매일 00:10 에 돌아 전날 하루의 매출을 `sales.daily`(`day`, `cnt`, `revenue`)에 지우고 다시 넣습니다. 문제가 둘 있습니다.\n\n'
     '1. 주문 기록은 결제사 사정으로 **최대 사흘** 늦게 들어옵니다. 전날만 다시 만들어서, 그 전 이틀에 늦게 들어온 주문이 집계에서 빠집니다.\n'
     '2. 지우고 다시 넣는 사이(무거운 집계 동안) 대시보드가 `daily` 를 읽으면 **그 날짜들이 사라진 것처럼** 보입니다.\n\n'
     f'- 지금 상태 확인: `cd {D3}; ./watch.sh 2026-12-07 2026-12-10 & sleep 0.3; ./rollup.sh 2026-12-10; sleep 0.3; kill $!` '
     '(`watch.sh` 는 대시보드처럼 0.05초마다 그 기간의 행 수를 찍습니다), `mariadb sales -e "SELECT * FROM daily WHERE day >= \'2026-12-05\'"`\n\n'
     '`rollup.sh` 를 고쳐 다음을 지키게 하세요.\n\n'
     '- 실행날짜의 **사흘 전부터 전날까지**(실행날짜가 12-10 이면 12-07·12-08·12-09)를 `orders` 에서 모두 다시 만듭니다. 그 기간에 주문이 하나도 없는 날은 행이 없어야 합니다.\n'
     '- 그보다 오래된 날은 마감된 숫자라 바꾸지 않습니다. 실행날짜 당일도 건드리지 않습니다.\n'
     '- 다시 만드는 동안에도 대시보드는 언제나 옛 숫자 아니면 새 숫자를 보고, 날짜가 빠진 모습은 보지 않아야 합니다. 읽는 쪽이 기다리지 않아야 합니다(대시보드는 그동안에도 0.05초마다 답을 받아야 합니다).\n'
     '- `DO SLEEP(0.5);` 줄은 지우지 마세요.\n\n'
     '채점은 처음 보는 날짜에 주문과 옛 집계를 넣고 `rollup.sh` 를 돌리면서 대시보드처럼 읽어 봅니다.',
     '`date -d "날짜 -3 day" +%F` 는 사흘 전 날짜를 줍니다. 기간은 "시작 이상, 실행날짜 미만" 으로 잡으면 경계가 깔끔합니다. '
     '빈 날이 보이지 않게 하는 쪽은, 다른 연결이 커밋 전의 바뀐 내용을 볼 수 있는지 떠올려 보세요.',
     SOL3, S3,
     [chk('사흘 치를 늦은 주문까지 다시 만들고, 주문이 없어진 날은 지우고, 마감된 날은 그대로 둔다',
          G3 + 'o -5 10:00:00 100; o -4 10:00:00 200; o -3 09:00:00 $((r % 900 + 100)); o -3 23:59:30 700; o -1 00:00:00 50; o -1 13:00:00 $((r % 77 + 1)); o 0 08:00:00 9; mark; '
          f'{D3}/rollup.sh $R >/dev/null 2>&1; '
          'x="$(got -5)|$(got -4)|$(got -3)|$(got -2)|$(got -1)|$(got 0)"; y="999 1|999 1|$(tru -3)||$(tru -1)|999 1"; rm3; [ "$x" = "$y" ]'),
      chk('다시 만드는 동안 대시보드에 빠진 날이 보이지 않는다',
          G3 + 'for k in -3 -2 -1; do o $k 10:00:00 $((r % 500 + 10)); o $k 20:00:00 300; done; mark; '
          f'( {D3}/rollup.sh $R >/dev/null 2>&1; echo done > /tmp/.k3_done ) & rm -f /tmp/.k3_done /tmp/.k3_seen; i=0; '
          'while [ ! -f /tmp/.k3_done ] && [ $i -lt 100 ]; do mariadb -N sales -e "SELECT COUNT(*) FROM daily WHERE day >= \'$(dy -3)\' AND day < \'$R\'" >> /tmp/.k3_seen; sleep 0.05; i=$((i+1)); done; '
          'wait; x="$(got -3)|$(got -2)|$(got -1)"; y="$(tru -3)|$(tru -2)|$(tru -1)"; rm3; '
          '[ "$(sort -u /tmp/.k3_seen)" = 3 ] && [ "$(wc -l < /tmp/.k3_seen)" -ge 5 ] && [ "$x" = "$y" ]')])

# ---------------------------------------------------------------- 4 쉬어 가며 다시 계산, 멈춤 표시 따르기
D4 = '/srv/lab/k4'
DAY4 = f'''#!/bin/sh
# 하루 치 집계를 운영 DB 에서 다시 만든다(무거운 질의). 사용: day.sh 날짜   (시작·끝 시각을 ms 로 run.log 에 남긴다)
D={D4}
echo "start $1 $(date +%s%3N)" >> $D/run.log
mariadb hist -e "START TRANSACTION; DELETE FROM daily WHERE day = '$1'; DO SLEEP(0.1);
  INSERT INTO daily SELECT DATE(created_at), COUNT(*), SUM(amount) FROM orders WHERE created_at >= '$1' AND created_at < '$1' + INTERVAL 1 DAY GROUP BY 1; COMMIT"
echo "end $1 $(date +%s%3N)" >> $D/run.log
'''
BACKFILL4 = f'''#!/bin/sh
# 지난 날짜들의 집계를 다시 만든다. 사용: backfill.sh 시작날짜 끝날짜 (끝 포함)
D={D4}
d=$1
while [ "$(date -d "$d" +%s)" -le "$(date -d "$2" +%s)" ]; do
  $D/day.sh $d
  d=$(date -d "$d +1 day" +%F)
done
'''
SQL4 = ("DROP DATABASE IF EXISTS hist; CREATE DATABASE hist; USE hist;\n"
        "CREATE TABLE orders (id INT AUTO_INCREMENT PRIMARY KEY, created_at DATETIME NOT NULL, amount INT NOT NULL, KEY (created_at)) ENGINE=InnoDB;\n"
        "CREATE TABLE daily (day DATE PRIMARY KEY, cnt INT NOT NULL, revenue BIGINT NOT NULL) ENGINE=InnoDB;\n"
        "INSERT INTO orders (created_at, amount) SELECT '2025-01-01' + INTERVAL (seq * 7919) % (400 * 86400) SECOND, 1000 + seq * 13 % 9000 FROM seq_1_to_20000;\n")
S4 = setup('k4', [('day.sh', DAY4), ('backfill.sh', BACKFILL4)], SQL4, f"md5sum {D4}/day.sh > /var/tmp/.lab_k4_md5")
SOL4 = f'''cd {D4}; rm -f run.log; ./backfill.sh 2025-02-01 2025-02-04; cat run.log    # 끝나자마자 다음 날짜가 시작된다
cat > {D4}/backfill.sh <<'EOF'
#!/bin/sh
# 지난 날짜들의 집계를 다시 만든다. 사용: backfill.sh 시작날짜 끝날짜 (끝 포함)
D={D4}
d=$1
while [ "$(date -d "$d" +%s)" -le "$(date -d "$2" +%s)" ]; do
  while [ -e $D/PAUSE ]; do sleep 0.2; done    # 멈춤 표시가 있는 동안은 시작하지 않는다
  $D/day.sh $d
  sleep 0.5                                    # 운영 DB 가 다른 요청을 처리할 틈
  d=$(date -d "$d +1 day" +%F)
done
EOF
rm -f run.log; ./backfill.sh 2025-02-01 2025-02-04; cat run.log
rm -f run.log; ./backfill.sh 2025-02-05 2025-02-07 & sleep 0.3; touch PAUSE; sleep 2; cat run.log; rm PAUSE; wait; cat run.log

# 다시 계산은 급하지 않은 일이다. 쉬지 않고 돌면 운영 DB 의 CPU·디스크·잠금을 계속 차지해 주문 화면이 느려진다. 날짜(묶음) 사이에 쉬면 그 틈에 운영 요청이 처리된다
# 운영이 바쁠 때 사람이 파일 하나로 잠시 세울 수 있게 해 두면, 작업을 죽이고 다시 시작하지 않아도 된다(gh-ost 의 throttle flag file 과 같은 생각)
# 표시는 날짜 하나를 시작하기 전에 본다. 하던 날짜를 중간에 멈추면 그 날의 트랜잭션이 잠금을 쥔 채 길어진다'''
G4 = (RND + f'D={D4}; md5sum -c --quiet /var/tmp/.lab_k4_md5 >/dev/null 2>&1 || exit 1; rm -f $D/PAUSE $D/run.log; '
      'S=$(date -d "2025-01-01 +$((r % 300)) day" +%F); dy() { date -d "$S $1 day" +%F; }; '
      "ms() { awk -v w=\"$1 $2\" '$1\" \"$2 == w { print $3; exit }' $D/run.log 2>/dev/null; }; ")
b.nt('1년 치 다시 계산이 쉬지 않고 돌아 운영 DB 가 느려졌다',
     f'지난 날짜들의 집계를 `{D4}/backfill.sh 시작날짜 끝날짜` 로 다시 만듭니다. 날짜 하나는 `day.sh 날짜` 가 운영 DB(`hist`)에서 무거운 질의로 다시 만들고, '
     f'시작·끝 시각(ms)을 `{D4}/run.log` 에 남깁니다. 지금은 한 날짜가 끝나자마자 다음 날짜를 시작해 운영 DB 가 쉴 틈이 없고, 주문 화면이 느려져도 작업을 세울 방법이 '
     '프로세스를 죽이는 것뿐입니다.\n\n'
     f'- 지금 상태 확인: `cd {D4}; rm -f run.log; ./backfill.sh 2025-02-01 2025-02-04; cat run.log`\n\n'
     '`backfill.sh` 를 고쳐 다음을 지키게 하세요. `day.sh` 는 고치지 않습니다.\n\n'
     '- 날짜 하나를 끝내면 **0.5초 쉰 뒤** 다음 날짜로 갑니다.\n'
     f'- 날짜 하나를 **시작하기 전에** `{D4}/PAUSE` 파일이 있으면, 없어질 때까지 0.2초마다 확인하며 기다렸다가 시작합니다. 하던 날짜는 끝까지 합니다.\n'
     '- 날짜는 지금처럼 시작날짜부터 끝날짜까지 하나씩, 차례로 한 번씩 합니다.\n\n'
     '채점은 처음 보는 날짜 구간으로 돌려 날짜 사이의 간격을 재고, 첫 날짜가 끝난 직후 `PAUSE` 를 만들었다가 1초 넘게 뒤에 지워 봅니다.',
     '`[ -e 파일 ]` 은 파일이 있으면 참입니다. "없어질 때까지 기다리기" 는 `while [ -e 파일 ]; do sleep 0.2; done` 꼴의 작은 반복입니다. '
     '쉬기와 멈춤 확인을 반복문 안 어디에 둘지는 "끝낸 뒤 쉬고, 시작 전에 확인" 순서를 그대로 따라가 보세요.',
     SOL4, S4,
     [chk('날짜를 차례로 한 번씩 하고, 날짜 사이마다 0.5초쯤 쉰다',
          G4 + f'timeout 12 $D/backfill.sh $S $(dy 4) >/dev/null 2>&1; '
          'ok=$(awk -v a="$(dy 0) $(dy 1) $(dy 2) $(dy 3) $(dy 4)" \'BEGIN { n = split(a, want, " ") } '
          '{ if ($1 == "start") { if ($2 != want[++s]) bad = 1; if (s > 1 && ($3 - e < 450 || $3 - e > 1500)) bad = 1 } else e = $3 } '
          'END { print (s == n && !bad) ? 1 : 0 }\' $D/run.log); rm -f $D/run.log; [ "$ok" = 1 ]'),
      chk('시작 전에 멈춤 표시가 있으면 지워질 때까지 기다렸다가 이어 간다',
          G4 + f'( timeout 12 $D/backfill.sh $S $(dy 2) >/dev/null 2>&1 & ); i=0; '
          'while [ -z "$(ms end $(dy 0))" ] && [ $i -lt 100 ]; do sleep 0.02; i=$((i+1)); done; touch $D/PAUSE; sleep 1.3; '
          'early=$(ms start $(dy 1)); rm -f $D/PAUSE; i=0; while [ -z "$(ms end $(dy 2))" ] && [ $i -lt 100 ]; do sleep 0.05; i=$((i+1)); done; '
          'e0=$(ms end $(dy 0)); s1=$(ms start $(dy 1)); e2=$(ms end $(dy 2)); rm -f $D/run.log; '
          '[ -n "$e0" ] && [ -z "$early" ] && [ -n "$s1" ] && [ -n "$e2" ] && [ $((s1 - e0)) -ge 1300 ]')])

# ---------------------------------------------------------------- 퀴즈
b.choice('다시 계산 중에 복제본이 뒤처지기 시작했다',
         '4번 실습처럼 날짜 사이에 0.5초씩 쉬며 다시 계산합니다. 그런데 이 작업이 쓰는 표가 복제본으로도 넘어가, 도는 동안 복제 지연이 30초까지 늘었고 '
         '복제본에서 읽는 "내 주문 내역" 화면에 방금 한 주문이 안 보인다는 문의가 들어왔습니다. 평소 복제 지연은 1초 안팎입니다. 어떻게 바꿀까요?',
         '고정된 쉬는 시간이 지금 상황에 맞는지, 무엇을 보고 속도를 정해야 하는지 생각해 보세요.',
         ['날짜마다 시작 전에 복제 지연을 보고, 기준을 넘으면 줄 때까지 기다린다',
          '쉬는 시간을 없애고 최대한 빨리 끝내, 복제 지연이 생기는 시간을 짧게 만든다',
          '복제본에서 읽는 화면을 모두 원본에서 읽게 바꿔, 지연이 화면에 보이지 않게 한다',
          '다시 계산이 끝날 때까지 복제를 멈춰 두고, 끝난 뒤에 한꺼번에 따라잡게 한다'], 0,
         '쉬는 시간을 고정해 두면 운영이 얼마나 힘든지와 상관없이 같은 속도로 밀어붙입니다. 복제 지연처럼 "운영이 감당하고 있는지" 를 보여 주는 값을 날짜(묶음)마다 보고, '
         '넘으면 기다리게 하면 작업 속도가 운영 상태에 맞춰집니다(gh-ost·pt-online-schema-change 가 하는 방식). 쉬지 않고 빨리 돌면 지연이 더 커지고, '
         '모든 읽기를 원본으로 돌리면 원본이 무거워지며, 복제를 멈추면 지연이 오히려 계속 쌓입니다.')
b.fill('지우고 다시 넣는 동안 빈 날이 보이지 않게',
       '3번 실습처럼 사흘 치를 지우고 다시 넣습니다. 대시보드가 그 사이에 읽어도 기다리지 않고, 날짜가 빠진 모습도 보지 않게 빈칸을 채우세요.',
       '읽는 쪽을 막지 않으면서, 바뀐 내용을 한꺼번에 보이게 하는 방법입니다.',
       "{0};\nDELETE FROM daily WHERE day >= '2026-12-07' AND day < '2026-12-10';\nINSERT INTO daily SELECT ... ;\nCOMMIT;",
       ['START TRANSACTION', 'LOCK TABLES daily WRITE', 'SET autocommit = 1', 'FLUSH TABLES'], [0],
       '트랜잭션 안에서 지우고 넣으면 InnoDB 는 다른 연결의 읽기에 커밋 전 상태(옛 행)를 보여 주고, 커밋하는 순간 새 행이 한꺼번에 보입니다. 읽는 쪽은 기다리지 않습니다. '
       '`LOCK TABLES ... WRITE` 는 빈 모습을 보이지 않는 대신 읽는 쪽을 잠금이 풀릴 때까지 기다리게 하고, `autocommit = 1` 은 문장마다 커밋해 빈 날이 보입니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import plain
plain(b, {
    1: '''cd /srv/lab/k1; cp between.sh /tmp/b.bak; cp withdraw.sh between.sh
cd /srv/lab/k1 && mariadb -N crm -e "SELECT COUNT(*) FROM members WHERE agreed = 1"; ./export.sh /tmp/out.txt; wc -l < /tmp/out.txt
mariadb -N crm -e "SELECT COUNT(*) FROM members WHERE agreed = 1"    # 끝까지 남은 회원보다 적게 내보냈다
cd /srv/lab/k1 && cp /tmp/b.bak between.sh

# "앞에서 몇 개 건너뛰기"(OFFSET) 대신, 마지막으로 내보낸 회원 번호(last)보다 큰 것부터 읽는다
```edit /srv/lab/k1/export.sh
 D=/srv/lab/k1
-off=0
+last=0
 : > "$1"
 while :; do
-  mariadb -N crm -e "SELECT id, email FROM members WHERE agreed = 1 ORDER BY id LIMIT 1000 OFFSET $off" > /tmp/page.txt
+  mariadb -N crm -e "SELECT id, email FROM members WHERE agreed = 1 AND id > $last ORDER BY id LIMIT 1000" > /tmp/page.txt
   [ -s /tmp/page.txt ] || break
   cat /tmp/page.txt >> "$1"
+  last=$(tail -1 /tmp/page.txt | cut -f1)
   $D/between.sh     # 묶음 사이에 할 일(운영 DB 를 쉬게 함). 지우지 마세요
-  off=$((off + 1000))
 done
```

cd /srv/lab/k1 && cp between.sh /tmp/b.bak; mariadb crm -e "DELETE FROM members; INSERT INTO members SELECT seq * 3 - seq % 2, CONCAT('u', seq, '@example.com'), IF(seq % 5 = 0, 0, 1) FROM seq_1_to_5200"; cp withdraw.sh between.sh; ./export.sh /tmp/out.txt; cp /tmp/b.bak between.sh
wc -l < /tmp/out.txt; mariadb -N crm -e "SELECT COUNT(*) FROM members WHERE agreed = 1"

# OFFSET 은 "앞에서 몇 행 건너뛰기" 라, 도는 사이 앞쪽 행이 지워지면 아직 안 읽은 행이 그만큼 앞으로 당겨져 건너뛰어진다(넣어지면 두 번 읽힌다)
# 마지막으로 읽은 번호 다음부터(id > last) 읽으면 앞쪽이 바뀌어도 상관없고, 기본 키로 바로 찾아가서 뒤로 갈수록 느려지지도 않는다
# 묶음 사이에 쉬면 운영 DB 가 다른 요청을 처리할 틈이 생긴다''',
    3: '''cd /srv/lab/k3; mariadb sales -e "SELECT * FROM daily WHERE day >= '2026-12-05'"
cd /srv/lab/k3; ./watch.sh 2026-12-07 2026-12-10 & sleep 0.3; ./rollup.sh 2026-12-10; sleep 0.3; kill $!    # 다시 만드는 동안 행 수가 줄어 보인다

# 어제 하루 대신 최근 사흘(s 부터 실행 날짜 전까지)을 다시 만들고, 지우기와 넣기를 한 트랜잭션으로 묶는다
```edit /srv/lab/k3/rollup.sh
 # 매일 00:10 에 전날 매출을 sales.daily 에 다시 만든다. 사용: rollup.sh 실행날짜(YYYY-MM-DD)
-d=$(date -d "$1 -1 day" +%F)
+s=$(date -d "$1 -3 day" +%F)
 mariadb sales -e "
-DELETE FROM daily WHERE day = '$d';
+START TRANSACTION;
+DELETE FROM daily WHERE day >= '$s' AND day < '$1';
 DO SLEEP(0.5);  -- 무거운 집계 흉내(지우지 마세요)
 INSERT INTO daily SELECT DATE(created_at), COUNT(*), SUM(amount) FROM orders
-  WHERE created_at >= '$d' AND created_at < '$d' + INTERVAL 1 DAY GROUP BY DATE(created_at);"
+  WHERE created_at >= '$s' AND created_at < '$1' GROUP BY DATE(created_at);
+COMMIT;"
```

cd /srv/lab/k3; ./watch.sh 2026-12-07 2026-12-10 & sleep 0.3; ./rollup.sh 2026-12-10; sleep 0.3; kill $!
mariadb sales -e "SELECT * FROM daily WHERE day >= '2026-12-05'"

# 늦게 들어오는 데이터가 있으면, 한 번 집계로 끝내지 말고 늦을 수 있는 기간만큼 매번 다시 만든다. 그보다 오래된 날은 마감된 숫자라 건드리지 않는다
# 지우고 다시 넣는 사이 읽는 쪽은 빈 날을 본다. 한 트랜잭션 안에서 지우고 넣으면, 읽는 쪽은 커밋 전까지 옛 숫자를, 커밋 뒤에는 새 숫자를 본다(MVCC)
# 주문이 다 취소된 날은 다시 넣을 행이 없어 사라진다. "있으면 고치기"(ON DUPLICATE KEY UPDATE)만 하면 그런 날의 옛 숫자가 남는다
# 표 전체를 새로 만들 때는 새 표를 채운 뒤 RENAME TABLE 로 한순간에 바꾸는 방법(1081 의 2번)이 맞다. 여기서는 마감된 날은 그대로 두고 사흘 치 행만 바꾸므로, 표를 통째로 바꾸지 않고 한 트랜잭션 안에서 그 행들만 바꾼다''',
    4: '''cd /srv/lab/k4; rm -f run.log; ./backfill.sh 2025-02-01 2025-02-04; cat run.log    # 끝나자마자 다음 날짜가 시작된다

# 하루를 시작하기 전에 PAUSE 파일이 있으면 기다리고, 하루가 끝날 때마다 0.5초 쉰다
```edit /srv/lab/k4/backfill.sh
 while [ "$(date -d "$d" +%s)" -le "$(date -d "$2" +%s)" ]; do
+  while [ -e $D/PAUSE ]; do sleep 0.2; done    # 멈춤 표시가 있는 동안은 시작하지 않는다
   $D/day.sh $d
+  sleep 0.5                                    # 운영 DB 가 다른 요청을 처리할 틈
   d=$(date -d "$d +1 day" +%F)
```

cd /srv/lab/k4 && rm -f run.log; ./backfill.sh 2025-02-01 2025-02-04; cat run.log
cd /srv/lab/k4; rm -f run.log; ./backfill.sh 2025-02-05 2025-02-07 & sleep 0.3; touch PAUSE; sleep 2; cat run.log; rm PAUSE; wait; cat run.log

# 다시 계산은 급하지 않은 일이다. 쉬지 않고 돌면 운영 DB 의 CPU·디스크·잠금을 계속 차지해 주문 화면이 느려진다. 날짜(묶음) 사이에 쉬면 그 틈에 운영 요청이 처리된다
# 운영이 바쁠 때 사람이 파일 하나로 잠시 세울 수 있게 해 두면, 작업을 죽이고 다시 시작하지 않아도 된다(gh-ost 의 throttle flag file 과 같은 생각)
# 표시는 날짜 하나를 시작하기 전에 본다. 하던 날짜를 중간에 멈추면 그 날의 트랜잭션이 잠금을 쥔 채 길어진다'''
})

# 뼈대에서 핵심 줄만 채우기 (skel_sol.py)
from skel_sol import skel
skel(b, {
    2: dict(file='/srv/lab/k2/load.sh', runs=['mariadb pay -e "DELETE FROM payments; DELETE FROM rejects"; cd /srv/lab/k2 && ./load.sh in/settle_1201.csv; echo $?; ./load.sh in/settle_1202.csv; echo $?', 'mariadb pay -e "SELECT COUNT(*) FROM payments; SELECT file, COUNT(*) FROM rejects GROUP BY file"'], show='mariadb pay -e "DELETE FROM payments; DELETE FROM rejects"    # 앞에서 넣어 본 것을 지운다\ncd /srv/lab/k2 && ./load.sh in/settle_1201.csv; echo $?; ./load.sh in/settle_1202.csv; echo $?\nmariadb pay -e "SELECT COUNT(*) FROM payments; SELECT file, COUNT(*) FROM rejects GROUP BY file"', code=r'''
#!/bin/sh
# 결제사 정산 파일을 pay.payments 에 넣는다. 사용: load.sh 파일   (한 줄: 주문번호,결제일,금액)
f=$1; name=$(basename "$f")
ok='^[0-9]+,[0-9]{4}-[0-9]{2}-[0-9]{2},[0-9]+$'        # 올바른 줄의 모양(grep -E 로 쓴다)
total=$(wc -l < "$f")
# "1001,2026-12-01,5000" 을 INSERT 문장으로 바꾼다
to_insert() { sed 's/^\(.*\),\(.*\),\(.*\)$/INSERT INTO payments VALUES (\1, '"'"'\2'"'"', \3);/'; }

#[ 모양이 다른 줄만 "줄번호:원래 줄" 로 /tmp/bad.txt 에 담는다(grep 의 -E, -v, -n)
#> -v 는 맞지 않는 줄을, -n 은 줄 번호를 붙여 준다
#| : > /tmp/bad.txt
grep -nvE "$ok" "$f" > /tmp/bad.txt
#]
bad=$(wc -l < /tmp/bad.txt)
# 깨진 줄은 결과와 상관없이 rejects 표에 남긴다
sed "s/^\([0-9]*\):\(.*\)$/INSERT INTO rejects VALUES ('$name', \1, '\2');/" /tmp/bad.txt | mariadb pay || exit 1

#[ 깨진 줄이 전체의 1% 를 넘으면(깨진수 x 100 > 전체수) 1 로 끝낸다
if [ $((bad * 100)) -gt "$total" ]; then echo "깨진 줄 $bad / $total: 1% 를 넘어 넣지 않음" >&2; exit 1; fi
#]
{
  #[ 먼저 START TRANSACTION; 을 찍고, 모든 줄 대신 올바른 줄만(grep -E) to_insert 에 넘긴다
  #> 한 트랜잭션이면 중간에 오류가 나도 하나도 남지 않는다
  #| cat "$f" | to_insert
  echo "START TRANSACTION;"
  grep -E "$ok" "$f" | to_insert
  #]
  #[ 끝에 COMMIT; 을 찍는다
  echo "COMMIT;"
  #]
} | mariadb pay
'''),
})

if __name__ == '__main__':
    preview(b)
