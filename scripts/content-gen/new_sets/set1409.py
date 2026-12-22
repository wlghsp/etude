import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1409: 리눅스 단원 52(명령어 한 줄씩 2: 로그·쉘·텍스트)의 쉬운 실습. 2026-12-22 공개 분야 실습 빈틈 채우기.
# 단원 52 의 퀴즈(152·267 쉘 스크립트 조건, 150·266 텍스트 도구)에서 배운 조건문·grep·awk·tr 을 짧은 스크립트와 한 줄 명령으로 해 본다.
# 비교한 세트: 단원 52 전부(144·264·146·265·150·266·152·267·156·268 퀴즈, 641·651·662·679·689·698·718·738·795·812 실습)와
#   리눅스 분야 터미널 문제 제목 전체(1,037개)를 도구 이름으로 grep. 형제 세트 1408(로그 한 줄씩)과도 도구를 나눴다. 가까운 것과 다른 점:
#  - 1 허용 목록 검사: 156·268(grep -w 단어 단위)·659(grep -Fwf 목록으로 거르기)·691(설정이 빠진 파일 찾기). 줄 전체·글자 그대로(-x -F)로 이름 하나를 판정하는 스크립트는 없다.
#  - 2 칸 순서 바꾸기: 341(awk 한 칸)·344(cut -d -f, paste). cut 은 칸 순서를 못 바꾼다는 것과 awk OFS 로 CSV 를 다시 쓰는 일은 없다.
#  - 3 빈 결과면 파일을 남기지 않기: 152·267(-f·-z·-n 검사). [ -s ] 로 빈 파일을 가려 거짓 알림을 막는 일은 없다.
#  - 4 wc -l 에 붙는 파일 이름: 689([ $n > 5 ] 리다이렉션)·651(빈 인자)·718(점수 칸 글자 비교)은 다른 버그. "integer expression expected" 를 내는 wc -l 파일 출력은 없다.
#  - 5 숫자만 남겨 중복 없애기: 49·344(tr 로 글자 바꾸기)·15(sort -u). 형식이 섞인 값을 tr -d/-c 로 정규화한 뒤 중복을 세는 일은 없다.
# 샌드박스 etude-linux(Ubuntu 22.04, 학습자 root, awk 는 mawk). 기대값은 /var/tmp/.lab1409_N 에 남긴다(학습자가 root 라 읽을 수는 있지만 위협 모델 안).

CLEAN = "rm -rf /srv/lab /tmp/contacts.csv /tmp/phones_clean.txt /var/tmp/.lab1409_*; mkdir -p /srv/lab /var/tmp"

# 1: 이름이 일부만 맞아도, 점이 아무 글자로 읽혀도 통과시키는 허용 목록 검사
S1 = CLEAN + r'''
shuf -n 6 > /srv/lab/allow.txt <<'EOF'
j.kim
s.park
admin
deploy
ops-lead
m.lee
backup
monitor
EOF
head -n 1 /srv/lab/allow.txt > /var/tmp/.lab1409_1
cat > /srv/lab/allowed.sh <<'EOF'
#!/bin/bash
# 사용: allowed.sh 이름
# 이름이 /srv/lab/allow.txt 에 있으면 종료 코드 0, 없으면 1
grep -q "$1" /srv/lab/allow.txt
EOF
chmod +x /srv/lab/allowed.sh
'''

# 2: 사번,이름,부서 순서의 CSV
S2 = CLEAN + r'''
{ echo id,name,dept
  shuf -i 1000-9999 -n $(shuf -i 8-12 -n 1) | while read n; do
    echo "E$n,$(printf '김민수\n이서연\n박지훈\n최유진\n정하늘\n강도윤\n윤서아\n한지민\n오세훈\n임채원\n' | shuf -n 1),$(printf 'infra\ndev\nqa\nsec\n' | shuf -n 1)"
  done; } > /srv/lab/staff.csv
awk -F, -v OFS=, '{print $2, $1}' /srv/lab/staff.csv > /var/tmp/.lab1409_2
'''

# 3: ERROR 가 없어도 빈 보고 파일을 만들어 알림이 가는 스크립트
S3 = CLEAN + r'''
cat > /srv/lab/report.sh <<'EOF'
#!/bin/bash
# 사용: report.sh 로그파일
# ERROR 줄을 /srv/lab/out/report.txt 에 모은다. 감시 도구는 이 파일이 "있으면" 담당자에게 알림을 보낸다.
mkdir -p /srv/lab/out
grep ERROR "$1" > /srv/lab/out/report.txt
EOF
chmod +x /srv/lab/report.sh
printf '10:00:01 INFO start\n10:00:02 INFO request ok\n10:00:09 INFO request ok\n' > /srv/lab/quiet.log
printf '10:00:01 INFO start\n10:00:03 ERROR db timeout\n10:00:05 INFO request ok\n10:00:07 ERROR db timeout\n' > /srv/lab/noisy.log
'''

# 4: wc -l 출력에 파일 이름이 붙어 숫자 비교가 깨지는 스크립트
S4 = CLEAN + r'''
cat > /srv/lab/queue_check.sh <<'EOF'
#!/bin/bash
# 대기열 파일이 100 줄을 넘으면 ALERT, 아니면 OK 를 출력한다
n=$(wc -l /srv/lab/queue.txt)
if [ "$n" -gt 100 ]; then
  echo ALERT
else
  echo OK
fi
EOF
chmod +x /srv/lab/queue_check.sh
seq 1 $(shuf -i 20-180 -n 1) | sed 's/^/job-/' > /srv/lab/queue.txt
'''

# 5: 같은 번호가 여러 형식으로 섞인 연락처 목록
S5 = CLEAN + r'''
shuf -i 10000000-99999999 -n $(shuf -i 9-14 -n 1) | sed 's/^/010/' > /var/tmp/.lab1409_5.raw
awk -v s=$(shuf -i 1-999999 -n 1) 'BEGIN{srand(s)} {k=1+int(rand()*3); for(i=0;i<k;i++){a=substr($0,1,3); b=substr($0,4,4); c=substr($0,8,4); f=int(rand()*5)
  if(f==0) print a "-" b "-" c; else if(f==1) print $0; else if(f==2) print a " " b " " c; else if(f==3) print a "." b "." c; else print "(" a ") " b "-" c}}' /var/tmp/.lab1409_5.raw | shuf > /srv/lab/phones.txt
sort -u /var/tmp/.lab1409_5.raw > /var/tmp/.lab1409_5; rm -f /var/tmp/.lab1409_5.raw
'''

b = SetBuilder(1409, '쉘·텍스트 한 줄씩 손연습: 정확한 이름만 통과시키기, 칸 순서 바꾸기, 빈 보고 파일 없애기, wc -l 비교 고치기, 숫자만 남겨 중복 없애기',
               '짧은 쉘 스크립트와 텍스트 도구에서 자주 만나는 작은 함정을 직접 고쳐 봅니다. 이름 일부만 맞아도 통과하는 허용 목록 검사, cut 으로는 안 되는 칸 순서 바꾸기, '
               '결과가 없어도 빈 파일을 남겨 알림이 가는 스크립트, 파일 이름이 붙은 wc -l 결과로 숫자를 비교하는 스크립트, 형식이 섞인 전화번호의 중복 정리를 다룹니다.',
               'linux', '리눅스', 52, 64, '🧰',
               [{"title": "GNU grep 매뉴얼 — 일치 제어(-x, -F)", "url": "https://www.gnu.org/software/grep/manual/grep.html#Matching-Control"},
                {"title": "GNU awk 사용자 안내서 — 출력 구분자(OFS)", "url": "https://www.gnu.org/software/gawk/manual/html_node/Output-Separators.html"},
                {"title": "Bash 조건식(-s 등)", "url": "https://www.gnu.org/software/bash/manual/html_node/Bash-Conditional-Expressions.html"},
                {"title": "coreutils wc", "url": "https://www.gnu.org/software/coreutils/manual/html_node/wc-invocation.html"},
                {"title": "coreutils tr", "url": "https://www.gnu.org/software/coreutils/manual/html_node/tr-invocation.html"}], 1409)
b.use_case = '운영 스크립트의 검사·보고·알림이 엉뚱하게 통과하거나 오류를 낼 때, 흔한 원인을 알아보고 한 줄로 고칠 수 있어요.'

# 1
b.nt('이름 일부만 맞아도 통과하는 허용 목록 검사 고치기',
     '`/srv/lab/allowed.sh 이름` 은 `/srv/lab/allow.txt`(한 줄에 이름 하나)에 그 이름이 있으면 종료 코드 0, 없으면 1 을 돌려주는 검사 스크립트입니다. '
     '그런데 목록에 `admin` 만 있어도 `adm` 이 통과하고, `.*` 처럼 점이 든 이름을 넣으면 목록에 없는 이름인데도 통과합니다.\n\n'
     '`/srv/lab/allowed.sh` 를 고쳐 **목록의 한 줄과 글자 하나까지 똑같은 이름일 때만** 0 을, 아니면 1 을 돌려주게 하세요. 화면에는 아무것도 출력하지 않습니다. 목록 파일은 그대로 두세요.',
     '`grep` 에는 줄 전체가 맞을 때만 일치로 보는 옵션과, 패턴을 정규식이 아니라 글자 그대로 보는 옵션이 있습니다. 정규식에서 `.` 은 아무 글자 하나라는 점을 떠올려 보세요.',
     "cat /srv/lab/allow.txt\nbash /srv/lab/allowed.sh adm; echo $?   # 고치기 전: 0\n"
     "sed -i 's/grep -q \"\\$1\"/grep -qxF -- \"$1\"/' /srv/lab/allowed.sh\ncat /srv/lab/allowed.sh\n"
     "bash /srv/lab/allowed.sh adm; echo $?\nbash /srv/lab/allowed.sh \"$(head -n 1 /srv/lab/allow.txt)\"; echo $?\n\n"
     "# -x 는 줄 전체 일치, -F 는 글자 그대로(점·별표를 특수 문자로 보지 않음), -- 는 이름이 - 로 시작해도 옵션으로 읽지 않게 한다",
     S1,
     [chk('목록에 있는 이름은 통과하고 아무것도 출력하지 않는다', 'n=$(cat /var/tmp/.lab1409_1); out=$(bash /srv/lab/allowed.sh "$n" </dev/null 2>&1) && [ -z "$out" ]'),
      chk('정확히 같은 이름만 0, 일부만 맞거나 점이 다른 이름은 1 이다',
          'cp /srv/lab/allow.txt /var/tmp/.lab1409_1a; printf "j.kim\\nadmin\\nops-lead\\n" > /srv/lab/allow.txt; r=""; '
          'for a in j.kim admin ops-lead jxkim adm admin2 kim ".*" ops "j.ki."; do bash /srv/lab/allowed.sh "$a" </dev/null >/dev/null 2>&1; r="$r$?"; done; '
          'cp /var/tmp/.lab1409_1a /srv/lab/allow.txt; [ "$r" = "0001111111" ]')])

# 2
b.nt('cut 으로는 안 되는 칸 순서 바꾸기',
     '`/srv/lab/staff.csv` 는 `사번,이름,부서` 순서의 CSV 이고 첫 줄은 머리글(`id,name,dept`)입니다. 연락처 시스템에 올리려면 **이름이 먼저** 와야 합니다.\n\n'
     '각 줄을 `이름,사번` 두 칸으로 바꿔 `/tmp/contacts.csv` 에 저장하세요. 머리글도 같은 규칙으로 `name,id` 가 되어야 하고, 줄 순서는 원래대로 둡니다.',
     '`cut -f2,1` 처럼 번호를 거꾸로 적어도 `cut` 은 원래 칸 순서대로 냅니다. `awk` 로 칸을 원하는 순서로 출력하되, 칸 사이에 쉼표가 들어가게 하는 변수를 정해 주세요.',
     "cut -d, -f2,1 /srv/lab/staff.csv | head -3   # id,name 그대로다\n"
     "awk -F, -v OFS=, '{print $2, $1}' /srv/lab/staff.csv > /tmp/contacts.csv\ncat /tmp/contacts.csv\n\n"
     "# -F, 는 읽을 때 나누는 글자, OFS 는 print 에서 쉼표(,)로 나열한 칸 사이에 넣는 글자다. OFS 를 안 주면 공백으로 이어진다",
     S2,
     [chk('/tmp/contacts.csv 를 저장했다', '[ -s /tmp/contacts.csv ]'),
      chk('모든 줄이 이름,사번 순서이고 줄 순서가 그대로다', '[ "$(tr -d "\\r" < /tmp/contacts.csv | grep .)" = "$(cat /var/tmp/.lab1409_2)" ]')])

# 3
b.nt('ERROR 가 없으면 보고 파일을 남기지 않기',
     '`/srv/lab/report.sh 로그파일` 은 로그의 ERROR 줄을 `/srv/lab/out/report.txt` 에 모읍니다. 감시 도구는 이 파일이 **있기만 하면** 담당자에게 알림을 보내는데, '
     '지금은 ERROR 가 하나도 없어도 빈 `report.txt` 가 생겨 밤마다 거짓 알림이 갑니다.\n\n'
     '`/srv/lab/report.sh` 를 고쳐 주세요.\n'
     '- ERROR 줄이 있으면 지금처럼 그 줄들을 `report.txt` 에 씁니다.\n'
     '- ERROR 줄이 없으면 `report.txt` 가 **없어야** 합니다(전에 만든 것이 남아 있어도 지웁니다).\n\n'
     '`/srv/lab/noisy.log`(ERROR 있음)와 `/srv/lab/quiet.log`(없음)로 시험해 볼 수 있습니다.',
     '결과를 일단 파일에 쓴 뒤, 파일이 비어 있지 않은지 검사하는 `[ ]` 조건으로 남길지 지울지 정하면 됩니다. `-f` 는 파일이 있는지만 보니 빈 파일도 참입니다.',
     "cat > /srv/lab/report.sh <<'EOF'\n#!/bin/bash\n# 사용: report.sh 로그파일\nmkdir -p /srv/lab/out\n"
     "grep ERROR \"$1\" > /srv/lab/out/report.txt\nif [ ! -s /srv/lab/out/report.txt ]; then\n  rm -f /srv/lab/out/report.txt\nfi\nEOF\n"
     "bash /srv/lab/report.sh /srv/lab/noisy.log; cat /srv/lab/out/report.txt\nbash /srv/lab/report.sh /srv/lab/quiet.log; ls /srv/lab/out\n\n"
     "# [ -s 파일 ] 은 파일이 있고 크기가 0 보다 클 때 참이다. grep -q 로 먼저 있는지 보고 쓰는 방법도 된다",
     S3,
     [chk('ERROR 가 있으면 그 줄들만 report.txt 에 쓴다',
          't=E$(shuf -i 1000-9999 -n 1); printf "a INFO x\\nb ERROR $t one\\nc INFO y\\nd ERROR $t two\\n" > /var/tmp/.lab1409_3; rm -rf /srv/lab/out; '
          'bash /srv/lab/report.sh /var/tmp/.lab1409_3 </dev/null >/dev/null 2>&1; [ "$(cat /srv/lab/out/report.txt 2>/dev/null)" = "$(grep ERROR /var/tmp/.lab1409_3)" ]'),
      chk('ERROR 가 없으면 남아 있던 report.txt 까지 없어진다',
          'printf "a INFO x\\nb ERROR z\\n" > /var/tmp/.lab1409_3e; printf "a INFO x\\nb INFO y\\n" > /var/tmp/.lab1409_3q; bash /srv/lab/report.sh /var/tmp/.lab1409_3e </dev/null >/dev/null 2>&1; [ -s /srv/lab/out/report.txt ] && '
          'bash /srv/lab/report.sh /var/tmp/.lab1409_3q </dev/null >/dev/null 2>&1; [ ! -e /srv/lab/out/report.txt ]')])

# 4
b.nt('wc -l 결과로 숫자 비교가 깨지는 스크립트 고치기',
     '`/srv/lab/queue_check.sh` 는 대기열 파일 `/srv/lab/queue.txt` 가 **100 줄을 넘으면** `ALERT`, 아니면 `OK` 를 출력하려고 만든 스크립트입니다. '
     '그런데 실행하면 `integer expression expected` 오류가 나고 줄 수와 상관없이 늘 `OK` 만 나옵니다.\n\n'
     '원인을 찾아 스크립트를 고치세요. 고친 뒤에는 오류 없이 줄 수에 맞는 한 단어만 출력해야 합니다(정확히 100 줄이면 `OK`).',
     '`wc -l` 이 출력하는 줄 전체를 그대로 화면에 찍어 보세요. 숫자 말고 무엇이 붙어 있나요? 파일 이름을 인자로 주지 않고 입력으로 넘기면 출력이 달라집니다.',
     "bash /srv/lab/queue_check.sh\nwc -l /srv/lab/queue.txt     # 숫자 뒤에 파일 이름이 붙는다\nwc -l < /srv/lab/queue.txt   # 숫자만\n"
     "sed -i 's#n=$(wc -l /srv/lab/queue.txt)#n=$(wc -l < /srv/lab/queue.txt)#' /srv/lab/queue_check.sh\ncat /srv/lab/queue_check.sh\nbash /srv/lab/queue_check.sh\n\n"
     "# [ \"$n\" -gt 100 ] 에 \"57 /srv/lab/queue.txt\" 가 들어가 정수가 아니라는 오류가 나고, if 는 실패로 보고 else(OK)로 간다.\n"
     "# 입력 리다이렉션(<)으로 넘기면 wc 는 파일 이름을 모르므로 숫자만 낸다",
     S4,
     [chk('줄 수에 맞게 OK·ALERT 를 오류 없이 출력한다',
          'cp /srv/lab/queue.txt /var/tmp/.lab1409_4; r=""; for k in 7 100 101 250 99; do seq 1 $k > /srv/lab/queue.txt; '
          'o=$(bash /srv/lab/queue_check.sh 2>/var/tmp/.lab1409_4e </dev/null); [ -s /var/tmp/.lab1409_4e ] && o="$o+err"; r="$r$o "; done; '
          'cp /var/tmp/.lab1409_4 /srv/lab/queue.txt; [ "$r" = "OK OK ALERT ALERT OK " ]')])

# 5
b.nt('형식이 섞인 전화번호를 숫자만 남겨 중복 없애기',
     '`/srv/lab/phones.txt` 는 여러 사람이 손으로 모은 연락처 목록이라 같은 번호가 `010-1234-5678`, `01012345678`, `010 1234 5678`, `010.1234.5678`, `(010) 1234-5678` 처럼 제각각 적혀 있습니다.\n\n'
     '번호마다 **숫자만 남긴 꼴**(`01012345678`)로 바꾸고, 중복을 없애 정렬한 목록을 한 줄에 하나씩 `/tmp/phones_clean.txt` 에 저장하세요.',
     '`tr` 은 글자를 바꾸는 것 말고도 지정한 글자를 지우거나, 지정한 글자 **말고 나머지**를 고르게 할 수 있습니다. 줄바꿈까지 지우면 모든 번호가 한 줄로 붙으니 줄바꿈은 남기세요.',
     "sort -u /srv/lab/phones.txt | head   # 형식이 달라 같은 번호가 따로 남는다\n"
     "tr -cd '0-9\\n' < /srv/lab/phones.txt | sort -u > /tmp/phones_clean.txt\ncat /tmp/phones_clean.txt\nwc -l < /tmp/phones_clean.txt\n\n"
     "# -d 는 지울 글자, -c 는 그 집합을 뒤집는다. 그래서 -cd '0-9\\n' 은 숫자와 줄바꿈 말고 다 지운다. sed 's/[^0-9]//g' 도 같은 결과다",
     S5,
     [chk('/tmp/phones_clean.txt 를 저장했다', '[ -s /tmp/phones_clean.txt ]'),
      chk('숫자만 남긴 번호가 중복 없이 정렬되어 모두 있다', '[ "$(tr -d "\\r" < /tmp/phones_clean.txt | grep .)" = "$(cat /var/tmp/.lab1409_5)" ]')])

if __name__ == '__main__':
    preview(b)
