import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1408: 리눅스 단원 52(명령어 한 줄씩 2: 로그·쉘·텍스트)의 쉬운 실습. 2026-12-22 공개 분야 실습 빈틈 채우기.
# 단원 52 의 퀴즈(144·264 로그, 156·268 텍스트 도구 심화)에서 배운 grep·awk·tail 을 로그 파일에 한 줄씩 직접 써 본다.
# 비교한 세트: 단원 52 전부(144·264·146·265·150·266·152·267·156·268 퀴즈, 641·651·662·679·689·698·718·738·795·812 실습)와
#   리눅스 분야 터미널 문제 제목 전체(1,037개)를 도구 이름으로 grep. 가까운 것과 다른 점:
#  - 1 처음·마지막 ERROR 시각: 651(두 시각 사이 자르기)·662(앞뒤 문맥·시간대 집계)·795(언제부터 늘었나)는 구간·집계. 여기는 grep -m1 과 tail -n 1 로 첫·끝 한 줄.
#  - 2 파일별 ERROR 수: 341(grep -c 한 파일)·48(grep -r 줄 찾기). 여러 파일에 grep -c 를 주면 "파일:개수" 로 나오고 0 인 파일도 남는다는 것은 없다.
#  - 3 User-Agent 순위: 15·341(IP·상태 코드 칸, 공백 구분)·734(CSV 따옴표 안 쉼표). 따옴표로 묶인 공백 든 칸을 awk -F'"' 로 꺼내는 일은 없다.
#  - 4 마지막 칸 합계: 341·642(고정 위치 칸 합계). 줄마다 칸 수가 달라 $NF 로만 꺼낼 수 있는 경우는 없다.
#  - 5 줄 수와 나온 횟수: 48·341(grep -c 줄 수)·480(grep -o 뽑기). 한 줄에 여러 번 나온 낱말에서 grep -c 와 grep -o | wc -l 의 차이를 직접 재는 일은 없다.
# 샌드박스 etude-linux(Ubuntu 22.04, 학습자 root, awk 는 mawk). 시스템 로그가 없어 /srv/lab 의 샘플 로그로 한다.
# 답 값은 setup 이 실행마다 무작위로 만들고 기대값은 /var/tmp/.lab1408_N 에 남긴다(학습자가 root 라 읽을 수는 있지만 위협 모델 안).

CLEAN = "rm -rf /srv/lab /tmp/first_last.txt /tmp/counts.txt /tmp/ua.txt /tmp/total.txt /tmp/lines.txt /tmp/times.txt /var/tmp/.lab1408_*; mkdir -p /srv/lab /var/tmp"

# 1: 시각이 늘어나는 앱 로그. ERROR 는 처음·끝 몇십 줄 안쪽에서 시작하고 끝난다
S1 = CLEAN + r'''
seed=$(shuf -i 1-999999 -n 1)
awk -v s=$seed 'BEGIN{srand(s); n=200+int(rand()*60); f=15+int(rand()*40); l=n-15-int(rand()*40); t=3600*(1+int(rand()*6))+int(rand()*3000)
 split("db pool ok|request served|cache refreshed|user login|health check passed|retry scheduled",m,"|")
 split("payment gateway timeout|disk write failed|upstream returned 502|lock wait exceeded",e,"|")
 for(i=1;i<=n;i++){t+=1+int(rand()*40); lv="INFO"; msg=m[1+int(rand()*6)]
  if(i==f||i==l||(i>f&&i<l&&rand()<0.05)){lv="ERROR"; msg=e[1+int(rand()*4)]} else if(rand()<0.15){lv="WARN"; msg="slow response " int(rand()*900) "ms"}
  printf "2026-12-22 %02d:%02d:%02d %s %s\n", int(t/3600), int((t%3600)/60), t%60, lv, msg}}' > /srv/lab/app.log
awk '$3=="ERROR"{if(a=="")a=$1" "$2; b=$1" "$2} END{print a; print b}' /srv/lab/app.log > /var/tmp/.lab1408_1
'''

# 2: 서버 다섯 대의 로그. 한 대는 ERROR 가 없고, 회전된 옛 파일(.log.1)도 섞여 있다
S2 = CLEAN + r'''
mkdir -p /srv/lab/logs && cd /srv/lab/logs
zero=$(printf 'web1\nweb2\napi1\napi2\nbatch\n' | shuf -n 1)
for h in web1 web2 api1 api2 batch; do
  k=$(shuf -i 1-25 -n 1); [ $h = $zero ] && k=0
  awk -v s=$(shuf -i 1-999999 -n 1) -v k=$k 'BEGIN{srand(s); n=60+int(rand()*40); for(i=1;i<=n;i++){lv=(i<=k)?"ERROR":"INFO"; print lv}}' | shuf |
    awk '{t=36000+NR*7; printf "2026-12-22 %02d:%02d:%02d %s %s\n", int(t/3600), int((t%3600)/60), t%60, $1, ($1=="ERROR")?"request failed":"request ok"}' > $h.log
done
printf '2026-12-21 23:59:01 ERROR old failure\n2026-12-21 23:59:02 ERROR old failure\n' > web1.log.1
grep -c ERROR *.log > /var/tmp/.lab1408_2
'''

# 3: nginx combined 형식 접속 로그. User-Agent 는 따옴표 안에 공백이 든 칸이다
S3 = CLEAN + r'''
set -- $(shuf -i 5-60 -n 5)
{
 i=0
 for ua in 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120.0 Safari/537.36' \
           'Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 Mobile/15E148 Safari/604.1' \
           'Mozilla/5.0 (compatible; Googlebot/2.1; +http://www.google.com/bot.html)' \
           'Apache-HttpClient/4.5.14 (Java/17.0.9)' 'Python/3.10 aiohttp/3.9.1'; do
   i=$((i+1)); eval c=\$$i
   seq 1 $c | sed "s|.*|$ua|"
 done
} | shuf | awk -v s=$(shuf -i 1-999999 -n 1) 'BEGIN{srand(s); split("/|/api/orders|/api/login|/healthz|/static/app.js|/api/items?page=2",p,"|")}
 {t=36000+NR*3; printf "10.0.%d.%d - - [22/Dec/2026:%02d:%02d:%02d +0900] \"GET %s HTTP/1.1\" %d %d \"-\" \"%s\"\n", int(rand()*4), 2+int(rand()*200), int(t/3600), int((t%3600)/60), t%60, p[1+int(rand()*6)], (rand()<0.9)?200:404, 200+int(rand()*5000), $0}' > /srv/lab/access.log
awk -F'"' '{print $6}' /srv/lab/access.log | sort | uniq -c | sort -rn | head -n 1 | sed 's/^ *[0-9]* //' > /var/tmp/.lab1408_3
'''

# 4: 작업 기록. 작업 이름의 낱말 수가 달라 칸 수가 줄마다 다르고, 마지막 칸이 걸린 초다
S4 = CLEAN + r'''
awk -v s=$(shuf -i 1-999999 -n 1) 'BEGIN{srand(s); split("report|backup db|rotate app logs|sync files to nas|clean tmp cache dirs now",j,"|"); n=20+int(rand()*20); t=7200
 for(i=1;i<=n;i++){t+=60+int(rand()*600); printf "2026-12-22 %02d:%02d:%02d job %s done took %d\n", int(t/3600), int((t%3600)/60), t%60, j[1+int(rand()*5)], 1+int(rand()*900)}}' > /srv/lab/jobs.log
awk '{s+=$NF} END{print s}' /srv/lab/jobs.log > /var/tmp/.lab1408_4
'''

# 5: 한 줄에 timeout 이 여러 번 나오기도 하는 연결 로그
S5 = CLEAN + r'''
awk -v s=$(shuf -i 1-999999 -n 1) 'BEGIN{srand(s); n=40+int(rand()*30)
 for(i=1;i<=n;i++){r=rand(); h="10.0.0." (2+int(rand()*50)) ":5432"
  if(r<0.45) printf "conn %s ok\n", h
  else if(r<0.75) printf "conn %s timeout\n", h
  else if(r<0.9) printf "conn %s retry 1 timeout, retry 2 timeout, giving up\n", h
  else printf "conn %s retry 1 timeout, retry 2 timeout, retry 3 timeout, giving up\n", h}}' > /srv/lab/net.log
{ grep -c timeout /srv/lab/net.log; grep -o timeout /srv/lab/net.log | wc -l; } > /var/tmp/.lab1408_5
'''

b = SetBuilder(1408, '로그 한 줄씩 손연습: 처음과 마지막 오류 시각, 파일별 오류 수, 가장 많은 User-Agent, 마지막 칸 합계, 줄 수와 나온 횟수',
               '로그 파일에서 자주 묻는 것을 명령 한두 줄로 답해 봅니다. 처음과 마지막 ERROR 가 찍힌 시각, 서버별 로그 파일의 ERROR 수, '
               '접속 로그에서 가장 많이 들어온 User-Agent, 줄마다 칸 수가 다른 기록의 마지막 칸 합계, 그리고 "몇 줄에 나왔나" 와 "몇 번 나왔나" 의 차이를 직접 셉니다.',
               'linux', '리눅스', 52, 67, '🔎',
               [{"title": "GNU grep 매뉴얼", "url": "https://www.gnu.org/software/grep/manual/grep.html"},
                {"title": "GNU awk 사용자 안내서 — 필드", "url": "https://www.gnu.org/software/gawk/manual/html_node/Fields.html"},
                {"title": "nginx log_format (combined)", "url": "https://nginx.org/en/docs/http/ngx_http_log_module.html#log_format"},
                {"title": "coreutils tail", "url": "https://www.gnu.org/software/coreutils/manual/html_node/tail-invocation.html"}], 1408)
b.use_case = '장애 보고를 쓸 때 "언제 처음 났고 언제 멈췄나, 어느 서버가 몇 번, 누가 많이 들어왔나" 를 로그에서 바로 뽑아 답할 수 있어요.'

# 1
b.nt('처음과 마지막 ERROR 가 찍힌 시각',
     '`/srv/lab/app.log` 는 한 줄이 `날짜 시각 레벨 메시지` 인 로그이고, 시간 순서대로 쌓여 있습니다(예: `2026-12-22 03:14:07 ERROR disk write failed`).\n\n'
     '장애 보고에 쓰려고 합니다. 레벨이 `ERROR` 인 줄 가운데 **맨 처음 줄의 날짜와 시각**을 첫 줄에, **맨 마지막 줄의 날짜와 시각**을 둘째 줄에 적어 `/tmp/first_last.txt` 에 저장하세요. '
     '각 줄은 `2026-12-22 03:14:07` 처럼 날짜와 시각만 있어야 합니다(레벨·메시지는 빼기).',
     '`grep` 에는 처음 몇 개만 찾고 멈추는 옵션이 있고, 마지막 한 줄은 `tail` 로 고를 수 있습니다. 앞의 두 칸만 남기는 것은 `cut` 이나 `awk` 로 합니다.',
     "grep -m 1 ' ERROR ' /srv/lab/app.log\ngrep ' ERROR ' /srv/lab/app.log | tail -n 1\n"
     "{ grep -m 1 ' ERROR ' /srv/lab/app.log; grep ' ERROR ' /srv/lab/app.log | tail -n 1; } | cut -d' ' -f1,2 > /tmp/first_last.txt\ncat /tmp/first_last.txt\n\n"
     "# grep -m 1 은 첫 일치에서 읽기를 멈춰 큰 로그에서도 빠르다. 로그가 시간 순이라 첫 일치가 가장 이른 시각이다",
     S1,
     [chk('두 줄을 저장했다', '[ "$(grep -c . /tmp/first_last.txt 2>/dev/null)" = 2 ]'),
      chk('처음과 마지막 ERROR 의 날짜·시각이 맞다', '[ "$(sed "s/[[:space:]]*$//" /tmp/first_last.txt | grep .)" = "$(cat /var/tmp/.lab1408_1)" ]')])

# 2
b.nt('서버별 로그 파일마다 ERROR 줄 수 세기',
     '`/srv/lab/logs` 에는 서버 다섯 대의 로그(`web1.log`, `web2.log`, `api1.log`, `api2.log`, `batch.log`)가 있습니다. 회전된 옛 파일(`web1.log.1`)도 있지만 그건 세지 않습니다.\n\n'
     '`.log` 파일마다 `ERROR` 가 든 줄의 수를 `파일이름:개수` 꼴로 한 줄에 하나씩 `/tmp/counts.txt` 에 저장하세요(예: `web1.log:3`). '
     '**ERROR 가 하나도 없는 파일도 `:0` 으로 적어야** 합니다. 줄 순서는 상관없습니다.',
     '`grep -c` 에 파일을 여러 개 주면 파일마다 개수를 따로 냅니다. 파일 이름만 나오게 하려면 그 폴더 안에서 실행해 보세요.',
     "cd /srv/lab/logs\ngrep -c ERROR *.log\ngrep -c ERROR *.log > /tmp/counts.txt\ncat /tmp/counts.txt\n\n"
     "# 파일을 여러 개 주면 grep -c 는 '파일:개수' 로 내고 0 인 파일도 빠뜨리지 않는다. 합계만 보면(cat *.log | grep -c) 어느 서버인지 알 수 없다.\n"
     "# *.log 는 web1.log.1 과 맞지 않는다",
     S2,
     [chk('파일마다 한 줄씩 다섯 줄이다', '[ "$(grep -c . /tmp/counts.txt 2>/dev/null)" = 5 ]'),
      chk('파일별 개수가 맞다(0 인 파일 포함)', '[ "$(sed "s#^.*/##" /tmp/counts.txt | tr -d " \\r" | grep . | sort)" = "$(sort /var/tmp/.lab1408_2)" ]')])

# 3
b.nt('접속 로그에서 가장 많이 들어온 User-Agent',
     '`/srv/lab/access.log` 는 nginx 기본(combined) 형식의 접속 로그입니다. 줄 끝의 큰따옴표로 묶인 칸이 접속한 프로그램(User-Agent)이고, 그 안에는 공백이 여러 개 들어 있습니다.\n\n'
     '```\n10.0.1.23 - - [22/Dec/2026:10:00:03 +0900] "GET /api/orders HTTP/1.1" 200 1532 "-" "Python/3.10 aiohttp/3.9.1"\n```\n\n'
     '가장 많이 나온 User-Agent **문자열 전체**를 `/tmp/ua.txt` 에 한 줄로 저장하세요. 큰따옴표와 개수는 빼고 문자열만 적습니다.',
     '공백으로 칸을 나누면 User-Agent 가 여러 칸으로 쪼개집니다. `awk -F` 로 칸을 나누는 글자를 큰따옴표로 바꾸면 몇 번째 칸이 될지 세어 보세요. 개수 세기는 `sort | uniq -c | sort -rn` 입니다.',
     "awk '{print $12}' /srv/lab/access.log | sort | uniq -c | sort -rn | head -3   # 공백 기준이면 \"Mozilla/5.0 처럼 첫 낱말까지만 나온다\n"
     "awk -F'\"' '{print $6}' /srv/lab/access.log | sort | uniq -c | sort -rn | head -3\n"
     "awk -F'\"' '{print $6}' /srv/lab/access.log | sort | uniq -c | sort -rn | head -n 1 | sed 's/^ *[0-9]* //' > /tmp/ua.txt\ncat /tmp/ua.txt\n\n"
     "# 큰따옴표로 나누면 $2 가 요청 줄, $4 가 Referer, $6 이 User-Agent 다. 요청 줄의 경로도 같은 방법으로 안전하게 꺼낼 수 있다",
     S3,
     [chk('한 줄을 저장했다', '[ "$(grep -c . /tmp/ua.txt 2>/dev/null)" = 1 ]'),
      chk('가장 많이 나온 User-Agent 문자열 전체다', '[ "$(grep . /tmp/ua.txt | sed "s/^[[:space:]]*//;s/[[:space:]]*$//")" = "$(cat /var/tmp/.lab1408_3)" ]')])

# 4
b.nt('칸 수가 다른 줄에서 마지막 칸만 더하기',
     '`/srv/lab/jobs.log` 는 밤새 돈 작업 기록입니다. 작업 이름의 낱말 수가 제각각이라 줄마다 칸 수가 다르지만, **마지막 칸은 늘 작업이 걸린 시간(초)** 입니다.\n\n'
     '```\n2026-12-22 02:13:40 job report done took 37\n2026-12-22 02:20:05 job sync files to nas done took 845\n```\n\n'
     '모든 작업이 걸린 시간의 **합계(초, 숫자만)** 를 `/tmp/total.txt` 에 저장하세요.',
     '`awk` 에는 그 줄의 칸 수를 담은 변수가 있고, `$` 뒤에 그 변수를 쓰면 마지막 칸이 됩니다. 합계는 `END` 블록에서 출력합니다.',
     "awk '{print NF, $NF}' /srv/lab/jobs.log | head\nawk '{s += $NF} END {print s}' /srv/lab/jobs.log > /tmp/total.txt\ncat /tmp/total.txt\n\n"
     "# NF 는 칸 수, $NF 는 마지막 칸, $(NF-1) 은 끝에서 둘째 칸이다. 칸 번호를 고정하면($7) 이름이 긴 줄에서 엉뚱한 값을 더한다",
     S4,
     [chk('숫자 하나를 저장했다', 'grep -qxE "[[:space:]]*[0-9]+[[:space:]]*" /tmp/total.txt && [ "$(grep -c . /tmp/total.txt)" = 1 ]'),
      chk('합계가 맞다', '[ "$(tr -d " \\r\\n" < /tmp/total.txt)" = "$(cat /var/tmp/.lab1408_4)" ]')])

# 5
b.nt('timeout 이 나온 줄 수와 나온 횟수',
     '`/srv/lab/net.log` 는 DB 연결 기록입니다. 재시도한 줄에는 `timeout` 이 한 줄에 여러 번 나옵니다.\n\n'
     '```\nconn 10.0.0.7:5432 retry 1 timeout, retry 2 timeout, giving up\n```\n\n'
     '1. `timeout` 이 들어 있는 **줄의 수**를 `/tmp/lines.txt` 에 저장하세요.\n'
     '2. `timeout` 이 로그 전체에서 **나온 횟수**(한 줄에 세 번이면 3)를 `/tmp/times.txt` 에 저장하세요.\n\n'
     '둘 다 숫자만 적습니다.',
     '`grep -c` 는 맞은 **줄**을 셉니다. 맞은 부분을 하나씩 따로 출력하는 grep 옵션으로 뽑은 뒤 줄 수를 세면 나온 횟수가 됩니다.',
     "grep -c timeout /srv/lab/net.log > /tmp/lines.txt\ngrep -o timeout /srv/lab/net.log | wc -l > /tmp/times.txt\ncat /tmp/lines.txt /tmp/times.txt\n\n"
     "# grep -o 는 한 줄에서 맞은 곳마다 한 줄씩 출력한다. '에러가 몇 번 났나' 를 셀 때 줄 수와 횟수 중 무엇을 묻는지 먼저 정한다",
     S5,
     [chk('줄 수가 맞다', '[ "$(tr -d " \\r\\n" < /tmp/lines.txt 2>/dev/null)" = "$(sed -n 1p /var/tmp/.lab1408_5)" ]'),
      chk('나온 횟수가 맞다', '[ "$(tr -d " \\r\\n" < /tmp/times.txt 2>/dev/null)" = "$(sed -n 2p /var/tmp/.lab1408_5)" ]')])

if __name__ == '__main__':
    preview(b)
