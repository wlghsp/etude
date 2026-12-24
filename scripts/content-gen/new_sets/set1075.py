import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1075: 시스템 설계 단원 81(운영을 위한 설계) 실습 2 — 운영 장치를 직접 만든다. 837 뒤에 둔다.
# 근거: 2026-12-05 실습 비율 보강(Jiho "진행하시죠", 시스템 설계 19.3% → 29% 목표). 단원 81 은 18%(퀴즈 789·832, 실습 837).
# 비교한 세트: 789(에러 예산·호출할 신호·킬 스위치·설정 단계 반영 퀴즈), 832(SLO·어디서 느린지·사고 뒤 퀴즈),
#   837(접속 로그로 오류율·p95·남은 에러 예산 재기).
#   겹치지 않게: 두 시간 창의 소진 속도(burn rate)로 호출할지 정하기, 사용자 번호 해시로 일부에게만 켜기(같은 사람은 늘 같게, 늘려도 켜진 사람 유지),
#   재배포 없이 끄는 킬 스위치(플래그 저장소가 죽어도 화면은 뜸), 배포 기록과 오류 급증을 맞춰 원인 버전 찾기를 다룬다.
#   837 은 "남은 예산" 한 번 재기, 여기는 "얼마나 빨리 쓰는가" 로 호출 판단이다.
# 샌드박스 linux(etude-linux, redis 6.0). 학습자는 root. 데이터는 실행마다 무작위로 만들고 기대값은 /srv/.lab* 에 남긴다.

def put(path, text):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"

def setup(body, files=()):
    s = "rm -rf /srv/lab /srv/.lab* /tmp/*.txt; mkdir -p /srv/lab"
    for n, x in files:
        s += '; ' + put(f'/srv/lab/{n}', x) + f'; chmod +x /srv/lab/{n}'
    return s + '; ' + put('/srv/.lab_s.sh', 'set -e\ncd /srv/lab\n' + body) + "; sh /srv/.lab_s.sh; rc=$?; rm -f /srv/.lab_s.sh; [ $rc = 0 ]"

RND = "$(od -An -tu4 -N4 /dev/urandom | tr -d ' ')"
PORT = 6451
R = f'redis-cli -p {PORT}'
REDIS_UP = (f"{R} shutdown nosave >/dev/null 2>&1; sleep 0.3; redis-server --port {PORT} --bind 127.0.0.1 --save '' --appendonly no --dir /tmp --daemonize yes >/dev/null; "
            f"i=0; while ! {R} ping >/dev/null 2>&1 && [ $i -lt 100 ]; do sleep 0.1; i=$((i+1)); done")

b = SetBuilder(1075, '에러 예산 경보와 킬 스위치 실습: 에러 예산 소진 속도로 호출하기, 일부에게만 켜기, 킬 스위치, 사고 원인 버전 찾기',
               '서비스를 운영하는 장치를 직접 만듭니다. 두 시간 창의 에러 예산 소진 속도로 지금 사람을 깨울지 정하고, 새 기능을 사용자 번호 해시로 10%에게만 켜고, '
               '재배포 없이 느린 추천을 끄는 킬 스위치를 달고, 배포 기록과 오류 급증 시각을 맞춰 사고를 낸 버전을 찾습니다.',
               'linux', '시스템 설계', 81, 0, '🛠️',
               [{"title": "Google SRE Workbook: Alerting on SLOs", "url": "https://sre.google/workbook/alerting-on-slos/"},
                {"title": "Martin Fowler: Feature Toggles", "url": "https://martinfowler.com/articles/feature-toggles.html"},
                {"title": "cksum(1)", "url": "https://man7.org/linux/man-pages/man1/cksum.1.html"}], 1075)
b.use_case = '장애 알림 기준, 단계적 기능 공개, 긴급 끄기 스위치, 사고 원인 찾기를 운영 첫날부터 갖춰 둘 수 있어요.'

# 1 소진 속도
S1 = setup(r'''now=1764907200
echo $now > now.txt
awk -v s=''' + RND + r''' -v now=$now 'BEGIN{srand(s); sc=int(rand()*3)
  for(t=now-7200; t<now-2; t++){
    if((t>=now-3602 && t<=now-3598) || (t>=now-302 && t<=now-298)) continue
    p=0.0003
    if(sc==0 && t>=now-240) p=0.03
    if(sc==1 && t>=now-3000) p=0.025
    if(sc==2 && t>=now-3000 && t<now-1200) p=0.04
    n=2+int(rand()*3)
    for(i=0;i<n;i++) printf "%d %d\n", t, (rand()<p)?500:200
  } }' > access.log
awk -v now=$now '$1>=now-3600 && $1<now {h++; if($2>=500) he++} $1>=now-300 && $1<now {m++; if($2>=500) me++}
  END{bh=he/h/0.001; bm=me/m/0.001; printf "%.4f %.4f %s\n", bh, bm, (bh>14.4 && bm>14.4)?"page":"ok"}' access.log > /srv/.lab_ans
''')
B1 = "set -- $(cat /srv/.lab_ans); "
def near(line, val):
    return (B1 + f'g=$(sed -n "s/^{line} //p" /tmp/burn.txt 2>/dev/null | tr -d "[:space:]"); [ -n "$g" ] && '
            f'awk -v g="$g" -v e="{val}" \'BEGIN{{d=g-e; if(d<0)d=-d; exit !(g ~ /^[0-9.]+$/ && d<=0.15)}}\'')
b.nt('에러 예산을 얼마나 빨리 쓰는지 보고 지금 사람을 깨울지 정하기',
     '`/srv/lab/access.log` 는 최근 두 시간의 요청 기록입니다(`유닉스시각 상태코드`). 지금 시각은 `/srv/lab/now.txt` 에 있습니다. 이 서비스의 목표는 **요청의 99.9% 성공**이라, 실패해도 되는 몫(에러 예산)은 0.1% 입니다.\n\n'
     '**소진 속도** = 그 기간의 오류율(5xx 비율) ÷ 0.001 입니다. 1이면 예산을 딱 맞게 쓰는 속도, 14.4 면 한 달 예산의 2% 를 한 시간에 쓰는 속도입니다. '
     '지금 시각 바로 전 **1시간**(`지금-3600 ≤ 시각 < 지금`)과 **5분**(`지금-300 ≤ 시각 < 지금`)의 소진 속도를 구하고, **둘 다 14.4 보다 크면** `page`, 아니면 `ok` 로 정해 `/tmp/burn.txt` 에 이렇게 쓰세요.\n\n'
     '```\n1h 소진속도\n5m 소진속도\npage 또는 ok\n```\n\n숫자는 소수 첫째 자리까지면 됩니다.',
     '`awk -v now=$(cat /srv/lab/now.txt)` 로 넘긴 뒤, 두 조건으로 각각 전체 수와 500 이상 수를 셉니다. 1시간만 보면 이미 끝난 장애에도 깨우고, 5분만 보면 잠깐 튄 것에도 깨웁니다. 둘 다 높을 때만 지금 진행 중인 큰 장애입니다.',
     "now=$(cat /srv/lab/now.txt)\n"
     "awk -v now=$now '$1>=now-3600 && $1<now {h++; if($2>=500) he++} $1>=now-300 && $1<now {m++; if($2>=500) me++}\n"
     "  END {bh=he/h/0.001; bm=me/m/0.001; printf \"1h %.1f\\n5m %.1f\\n%s\\n\", bh, bm, (bh>14.4 && bm>14.4) ? \"page\" : \"ok\"}' /srv/lab/access.log > /tmp/burn.txt\ncat /tmp/burn.txt\n\n"
     "# 긴 창은 '정말 많이 쓰고 있나', 짧은 창은 '지금도 계속되나' 를 본다. 둘 다 넘을 때만 호출하면 끝난 장애나 잠깐 튄 오류로 밤에 깨우지 않는다",
     S1,
     [chk('1시간 소진 속도가 맞다', near('1h', '$1')),
      chk('5분 소진 속도가 맞다', near('5m', '$2')),
      chk('호출 판단이 맞다', B1 + '[ "$(sed -n 3p /tmp/burn.txt 2>/dev/null | tr -d "[:space:]")" = "$3" ]')])

# 2 일부에게만 켜기
FLAG2 = ("#!/bin/sh\n# 새 장바구니를 켤지 정한다. 사용: flag.sh 사용자번호 → on 또는 off\n"
         "pct=$(sed -n 's/^newcart=//p' /srv/lab/rollout.conf)\n"
         "r=$(od -An -tu2 -N2 /dev/urandom | tr -d ' ')\n"
         "if [ $((r % 100)) -lt $pct ]; then echo on; else echo off; fi\n")
S2 = setup('', [('flag.sh', FLAG2)]) + '; echo newcart=10 > /srv/lab/rollout.conf'
ON = 'for i in $(seq 1 200); do [ "$(/srv/lab/flag.sh u$i)" = on ] && echo u$i; done'
b.nt('새 기능을 사용자 10%에게만 켜기: 같은 사람은 늘 같게',
     '새 장바구니를 `/srv/lab/rollout.conf` 의 `newcart=퍼센트` 만큼의 사용자에게만 켜려고 합니다. `/srv/lab/flag.sh 사용자번호` 가 `on`/`off` 를 알려 주는데, 지금은 부를 때마다 주사위를 굴려서 같은 사람이 새로 고침할 때마다 장바구니가 바뀝니다.\n\n'
     '`flag.sh` 를 고쳐서 다음을 지키게 하세요.\n\n'
     '- 같은 사용자는 몇 번을 물어도 같은 답\n- 켜지는 사용자가 대략 설정한 퍼센트만큼\n- 퍼센트를 올리면 **이미 켜진 사용자는 계속 켜진 채**로 새 사용자가 더해짐',
     '사용자 번호를 해시해 0~99 의 칸에 넣고, 칸 번호가 퍼센트보다 작으면 켭니다. `printf \'%s\' "newcart:$1" | cksum | cut -d" " -f1` 이 늘 같은 숫자를 줍니다. 기능 이름을 섞어야 기능마다 다른 사람들이 먼저 켜집니다.',
     "cat > /srv/lab/flag.sh <<'EOF'\n#!/bin/sh\npct=$(sed -n 's/^newcart=//p' /srv/lab/rollout.conf)\n"
     "h=$(printf '%s' \"newcart:$1\" | cksum | cut -d' ' -f1)\n"
     "if [ $((h % 100)) -lt $pct ]; then echo on; else echo off; fi\nEOF\n"
     "for i in $(seq 1 1000); do /srv/lab/flag.sh u$i; done | sort | uniq -c\n\n"
     "# 칸 번호가 고정이라 10% → 30% 로 올리면 0~9 칸 사람은 그대로 켜져 있고 10~29 칸이 더해진다. 문제가 생기면 다시 0 으로 내려 바로 끈다",
     S2,
     [chk('같은 사용자는 늘 같은 답이다', 'for i in $(seq 1 20); do a=$(/srv/lab/flag.sh u$i); for k in 1 2; do [ "$(/srv/lab/flag.sh u$i)" = "$a" ] || exit 1; done; done'),
      chk('10% 쯤 켜진다', f'echo newcart=10 > /srv/lab/rollout.conf; n=$({ON} | wc -l); [ $n -ge 8 ] && [ $n -le 34 ]'),
      chk('퍼센트를 올려도 켜진 사람은 그대로이고 더 늘어난다',
          f'echo newcart=10 > /srv/lab/rollout.conf; {ON} | sort > /tmp/.a2; echo newcart=30 > /srv/lab/rollout.conf; {ON} | sort > /tmp/.b2; echo newcart=10 > /srv/lab/rollout.conf; '
          'r=0; [ -z "$(comm -23 /tmp/.a2 /tmp/.b2)" ] || r=1; n=$(wc -l < /tmp/.b2); [ $n -ge 38 ] && [ $n -le 85 ] || r=1; rm -f /tmp/.a2 /tmp/.b2; [ $r = 0 ]')])

# 3 킬 스위치
APP3 = "#!/bin/sh\n# 홈 화면을 그린다\necho '== 홈 =='\necho '주문: 3건'\n/srv/lab/recommend.sh\necho '== 끝 =='\n"
REC3 = "#!/bin/sh\n# 추천 서비스 호출(요즘 느리다)\nsleep 2\necho '추천: 등산화, 바람막이'\n"
S3 = setup('', [('app.sh', APP3), ('recommend.sh', REC3)]) + '; ' + REDIS_UP
def ms(): return '$(($(date +%s%N) / 1000000))'
b.nt('재배포 없이 느린 추천을 끄는 킬 스위치',
     f'`/srv/lab/app.sh` 는 홈 화면을 그리는데, 중간에 부르는 추천 서비스(`/srv/lab/recommend.sh`)가 느려져 홈 전체가 2초씩 걸립니다. 다음에 이런 일이 생기면 코드 배포 없이 추천을 끌 수 있게 하려 합니다.\n\n'
     f'`app.sh` 를 고쳐서, Redis(`{R}`)의 `flag:recommend` 값이 `off` 이면 추천 서비스를 **부르지 않고** `추천: 잠시 쉬어요` 를 출력하게 하세요. 값이 없거나 `off` 가 아니면 지금처럼 추천을 부릅니다. '
     '**플래그 저장소(Redis)가 죽어 있어도** 홈 화면은 끝까지 그려야 하고, 그때는 평소처럼 추천을 부릅니다.',
     f'`f=$({R} get flag:recommend 2>/dev/null)` 로 읽으면 Redis 가 죽었을 때 빈 값이 됩니다. `[ "$f" = off ]` 일 때만 끄면 저장소가 죽어도 평소대로 동작합니다.',
     "cat > /srv/lab/app.sh <<'EOF'\n#!/bin/sh\necho '== 홈 =='\necho '주문: 3건'\n"
     f"f=$({R} get flag:recommend 2>/dev/null)\n"
     "if [ \"$f\" = off ]; then echo '추천: 잠시 쉬어요'; else /srv/lab/recommend.sh; fi\necho '== 끝 =='\nEOF\n"
     f"{R} set flag:recommend off; time /srv/lab/app.sh\n{R} del flag:recommend; /srv/lab/app.sh\n\n"
     "# 킬 스위치는 장애 때 쓰는 것이라 스위치 자체가 장애의 원인이 되면 안 된다. 저장소가 죽으면 안전한 기본값으로 동작하고, 매 요청 원격 조회가 부담이면 몇 초씩 캐시한다",
     S3,
     [chk('off 면 추천을 부르지 않고 바로 그린다',
          f'{R} set flag:recommend off >/dev/null; s={ms()}; o=$(/srv/lab/app.sh 2>&1); e={ms()}; {R} del flag:recommend >/dev/null; '
          'echo "$o" | grep -q "추천: 잠시 쉬어요" && ! echo "$o" | grep -q 등산화 && echo "$o" | grep -q "== 끝 ==" && [ $((e - s)) -lt 1000 ]'),
      chk('값이 없거나 on 이면 평소처럼 추천한다',
          f'{R} del flag:recommend >/dev/null; /srv/lab/app.sh 2>/dev/null | grep -q 등산화 && {R} set flag:recommend on >/dev/null && /srv/lab/app.sh 2>/dev/null | grep -q 등산화; r=$?; {R} del flag:recommend >/dev/null; [ $r = 0 ]'),
      chk('Redis 가 죽어도 홈을 끝까지 그린다',
          f'{R} set flag:recommend off >/dev/null; {R} shutdown nosave >/dev/null 2>&1; sleep 0.3; o=$(/srv/lab/app.sh 2>/dev/null); {REDIS_UP}; '
          'echo "$o" | grep -q 등산화 && echo "$o" | grep -q "== 끝 =="')])

# 4 원인 버전
S4 = setup(r'''awk -v s=''' + RND + r''' 'BEGIN{srand(s); t0=1764800000-1764800000%60; nh=6; bad=3+int(rand()*4)
  for(v=0; v<9; v++){
    for(i=1;i<=nh;i++) ord[i]=i
    for(i=nh;i>1;i--){ j=1+int(rand()*i); x=ord[i]; ord[i]=ord[j]; ord[j]=x }
    for(i=1;i<=nh;i++){ h=ord[i]; at=t0+v*7200+(i-1)*180+int(rand()*60); land[v,h]=at
      printf "%d deploy host=web%d version=v1.%d\n", at, h, 40+v > "deploys.log" } }
  first=0
  for(m=t0; m<t0+9*7200; m+=60){
    for(h=1;h<=nh;h++){
      c=int(rand()*4)
      if(land[bad,h]+60<=m && m<land[bad+1,h]) c=25+int(rand()*40)
      printf "%d host=web%d 5xx=%d\n", m, h, c > "errors.log"
      if(c>=20 && (first==0 || m<first)) first=m } }
  printf "v1.%d %d\n", 40+bad, first > "/srv/.lab_ans" }'
''')
b.nt('배포 기록과 오류 급증을 맞춰 사고를 낸 버전 찾기',
     '사고 회고를 씁니다. `/srv/lab/deploys.log` 는 하루 동안의 배포 기록(`유닉스시각 deploy host=서버 version=버전`)이고, 서버마다 한 대씩 차례로 배포했습니다. '
     '`/srv/lab/errors.log` 는 서버별 분당 5xx 개수(`분시작시각 host=서버 5xx=개수`)입니다. 분당 5xx 가 **20개 이상**이면 급증으로 봅니다.\n\n'
     '급증을 일으킨 버전과, 처음 급증한 분의 시작 시각을 `/tmp/culprit.txt` 에 `버전 시각` 한 줄로 쓰세요(예: `v1.44 1764812340`).',
     '처음 급증한 줄을 찾고(`awk -F"5xx=" \'$2>=20\' | sort -n | head -1`), 그 서버에 그 시각 직전에 배포된 버전을 deploys.log 에서 찾습니다. 다른 서버들도 그 버전이 들어간 뒤 급증했다가 다음 버전에서 멈췄는지 보면 확신할 수 있습니다.',
     "cd /srv/lab\nfirst=$(awk -F'5xx=' '$2 >= 20' errors.log | sort -n | head -1)\necho \"$first\"\n"
     "t=$(echo \"$first\" | cut -d' ' -f1); h=$(echo \"$first\" | cut -d' ' -f2)\n"
     "v=$(awk -v t=$t -v h=$h '$3 == h && $1 <= t' deploys.log | sort -n | tail -1 | sed 's/.*version=//')\n"
     "echo \"$v $t\" > /tmp/culprit.txt; cat /tmp/culprit.txt\n\n"
     "# 한 대씩 배포하면 어느 서버부터 문제가 생겼는지가 바로 원인 버전을 가리킨다. 모든 서버에서 '배포 뒤 시작, 다음 배포에서 멈춤' 이 맞는지 확인하고 회고에 남긴다",
     S4, [chk('원인 버전과 처음 급증한 시각이 맞다', '[ "$(grep . /tmp/culprit.txt 2>/dev/null | head -1 | tr -s " " | sed "s/ *$//")" = "$(cat /srv/.lab_ans)" ]')])

b.choice('1시간 창만 보고 호출하면 생기는 일',
         '에러 예산 소진 속도를 **1시간 창 하나**로만 보고 14.4 를 넘으면 호출하게 했습니다. 30분 동안 크게 났던 장애가 20분 전에 이미 끝났습니다. 지금 생기는 일은?',
         '1시간 창 안에는 이미 끝난 30분이 그대로 들어 있습니다.',
         ['끝난 장애 때문에 지금도 계속 호출이 울린다', '장애가 끝나자마자 호출이 멈춘다', '1시간 창은 장애를 아예 못 잡는다', '호출이 울리기까지 하루가 걸린다'], 0,
         '긴 창은 끝난 장애를 한동안 품고 있어서 호출이 늦게 멈춥니다. 짧은 창(5분)이 함께 넘을 때만 호출하면 "지금도 진행 중" 인 장애에만 울립니다. 반대로 짧은 창만 쓰면 잠깐 튄 오류에도 울립니다.')

b.fill('기능을 켤 사용자를 고정하는 해시',
       '사용자 번호로 0~99 칸을 정해 칸 번호가 퍼센트보다 작으면 켭니다. 같은 사람은 늘 같은 칸에 들어가야 합니다. 빈칸을 고르세요.',
       '같은 입력에 늘 같은 숫자를 주는 명령입니다.',
       'h=$(printf \'%s\' "newcart:$1" | {0} | cut -d\' \' -f1); [ $((h % 100)) -lt $pct ]',
       ['cksum', 'shuf -n1', 'date +%s', 'od -An -tu2 -N2 /dev/urandom'], [0],
       '`cksum` 은 입력이 같으면 늘 같은 체크섬을 줍니다. `shuf`, 시각, `/dev/urandom` 은 부를 때마다 달라져 같은 사람의 화면이 새로 고침마다 바뀝니다. 기능 이름(`newcart:`)을 섞으면 기능마다 먼저 켜지는 사용자가 달라 같은 사람들만 늘 실험 대상이 되지 않습니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    1: EX + '''cat /srv/lab/now.txt

# 1시간 창의 시작은 1764907200 - 3600 = 1764903600, 5분 창의 시작은 1764907200 - 300 = 1764906900 이다. 창마다 상태 코드별 개수를 센다
awk '$1 >= 1764903600 && $1 < 1764907200' /srv/lab/access.log | cut -d' ' -f2 | sort | uniq -c
awk '$1 >= 1764906900 && $1 < 1764907200' /srv/lab/access.log | cut -d' ' -f2 | sort | uniq -c

# 첫 명령에서 500 이 215개, 200 이 10565개, 둘째 명령에서 500 이 15개, 200 이 855개로 나왔다. 오류율을 0.001 로 나눈다
awk 'BEGIN { print 215 / (215 + 10565) / 0.001; print 15 / (15 + 855) / 0.001 }'

# 둘 다 14.4 보다 크면 page, 하나라도 아니면 ok 다. 이 예시는 둘 다 커서 page 다. 내 숫자로 다시 정한다
printf '1h 19.9\\n5m 17.2\\npage\\n' > /tmp/burn.txt
cat /tmp/burn.txt

# 긴 창은 '정말 많이 쓰고 있나', 짧은 창은 '지금도 계속되나' 를 본다. 둘 다 넘을 때만 호출하면 끝난 장애나 잠깐 튄 오류로 밤에 깨우지 않는다''',
    2: '''# 무작위 값 대신 사용자 번호의 체크섬을 쓴다. 같은 사람은 늘 같은 값이 나온다
```edit /srv/lab/flag.sh
 pct=$(sed -n 's/^newcart=//p' /srv/lab/rollout.conf)
-r=$(od -An -tu2 -N2 /dev/urandom | tr -d ' ')
-if [ $((r % 100)) -lt $pct ]; then echo on; else echo off; fi
+h=$(printf '%s' "newcart:$1" | cksum | cut -d' ' -f1)
+if [ $((h % 100)) -lt $pct ]; then echo on; else echo off; fi
```

for i in $(seq 1 1000); do /srv/lab/flag.sh u$i; done | sort | uniq -c

# 칸 번호가 고정이라 10% → 30% 로 올리면 0~9 칸 사람은 그대로 켜져 있고 10~29 칸이 더해진다. 문제가 생기면 다시 0 으로 내려 바로 끈다''',
    3: '''# 추천을 부르기 전에 Redis 의 flag:recommend 를 보고, off 면 부르지 않는다. Redis 가 죽어 값이 비면 평소처럼 부른다
```edit /srv/lab/app.sh
 echo '주문: 3건'
-/srv/lab/recommend.sh
+f=$(redis-cli -p 6451 get flag:recommend 2>/dev/null)
+if [ "$f" = off ]; then echo '추천: 잠시 쉬어요'; else /srv/lab/recommend.sh; fi
 echo '== 끝 =='
```

redis-cli -p 6451 set flag:recommend off; time /srv/lab/app.sh
redis-cli -p 6451 del flag:recommend; /srv/lab/app.sh

# 킬 스위치는 장애 때 쓰는 것이라 스위치 자체가 장애의 원인이 되면 안 된다. 저장소가 죽으면 안전한 기본값으로 동작하고, 매 요청 원격 조회가 부담이면 몇 초씩 캐시한다''',
    4: EX + '''cd /srv/lab

# 5xx 가 20 이상(두 자리는 2~9 로 시작, 또는 세 자리)인 줄 가운데 처음 몇 줄을 본다. 기록은 시각 순서다
grep -E '5xx=([2-9][0-9]|[0-9]{3})' errors.log | head -5

# 맨 처음은 1764836100 의 host=web6 다. 그 서버의 배포 가운데 그 시각 바로 앞에 있는 것을 찾는다
grep host=web6 deploys.log
echo 'v1.45 1764836100' > /tmp/culprit.txt; cat /tmp/culprit.txt

# 한 대씩 배포하면 어느 서버부터 문제가 생겼는지가 바로 원인 버전을 가리킨다. 모든 서버에서 '배포 뒤 시작, 다음 배포에서 멈춤' 이 맞는지 확인하고 회고에 남긴다''',
})

if __name__ == '__main__':
    preview(b)
