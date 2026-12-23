import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1070: 시스템 설계 단원 75(어림 계산과 병목) 실습 2 — 측정 기록에서 병목 숫자를 직접 뽑는다. 833 뒤에 둔다.
# 근거: 2026-12-05 실습 비율 보강(Jiho "진행하시죠", 시스템 설계 19.3% → 29% 목표). 단원 75 는 16%(퀴즈 774·775, 실습 833).
#   번호: 1050~1059 를 다 써서 1070~1099 를 쓴다(1063~1069 는 OpenStack 몫).
# 비교한 세트: 774(사용자 수·디스크·대역폭·메모리 어림 퀴즈), 775(처리량·동시 처리·풀 크기·병목 퀴즈), 833(접속 로그로 평균·피크 초당 요청·서버 대수·쓰기 비율),
#   839(느린 화면의 단계별 시간, 심화).
#   겹치지 않게: 요청 기록으로 평균 동시 처리 수 구하기(리틀의 법칙), 부하 시험 결과에서 처리량이 멈추는 지점 찾기,
#   쿼리 기록으로 필요한 DB 연결 수 어림, 캐시에 올릴 데이터 크기를 표본으로 어림을 다룬다. 833 은 요청 "수", 여기는 "시간·크기" 다.
# 샌드박스 linux(etude-linux). 데이터는 실행마다 무작위로 만들고, 기대값은 setup 이 같은 식으로 계산해 /srv/.lab* 에 남긴다.

def put(path, text):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"

def setup(body):
    return ("rm -rf /srv/lab /srv/.lab* /tmp/*.txt; mkdir -p /srv/lab; " + put('/srv/.lab_s.sh', 'set -e\ncd /srv/lab\n' + body)
            + "; sh /srv/.lab_s.sh; rc=$?; rm -f /srv/.lab_s.sh; [ $rc = 0 ]")

def num_is(path, ans):
    return f'[ "$(tr -d "[:space:]" < {path} 2>/dev/null)" = "$(cat {ans})" ]'

RND = "$(od -An -tu4 -N4 /dev/urandom | tr -d ' ')"

b = SetBuilder(1070, '어림 계산 실습 2: 평균 동시 처리 수, 처리량이 멈추는 지점, 필요한 DB 연결 수, 캐시에 올릴 크기',
               '측정 기록에서 설계에 필요한 숫자를 `awk`·`wc` 로 직접 뽑습니다. 요청 기록으로 평균 몇 건이 동시에 처리 중인지(리틀의 법칙) 구하고, '
               '부하 시험 결과에서 처리량이 더 오르지 않는 지점을 찾고, 쿼리 시간 기록으로 피크에 필요한 DB 연결 수를 어림하고, 표본으로 전체 데이터를 메모리에 올릴 때의 크기를 셉니다.',
               'linux', '시스템 설계', 75, 0, '🧮',
               [{"title": "Little's law", "url": "https://en.wikipedia.org/wiki/Little%27s_law"},
                {"title": "awk(1p)", "url": "https://man7.org/linux/man-pages/man1/awk.1p.html"},
                {"title": "HikariCP: About Pool Sizing", "url": "https://github.com/brettwooldridge/HikariCP/wiki/About-Pool-Sizing"}], 1070)
b.use_case = '서버·연결 풀·캐시 크기를 정할 때 감이 아니라 측정 기록에서 뽑은 숫자로 근거를 댈 수 있어요.'

# 1 리틀의 법칙
S1 = setup(r'''awk -v s=''' + RND + r''' 'BEGIN{srand(s); t=1764900000000; for(i=0;i<6000;i++){ t+=int(rand()*21); d=40+int(rand()*rand()*900); if(rand()<0.02) d+=3000; printf "%.0f %d GET /api/items %d\n", t, d, 200 } }' > requests.log
awk '{sum+=$2} END{printf "%d\n", sum/60000}' requests.log > /srv/.lab_ans
first=$(head -1 requests.log | cut -d" " -f1); last=$(tail -1 requests.log | cut -d" " -f1)
[ $((last - first)) -lt 65000 ] && [ $((last - first)) -gt 52000 ]
''')
b.nt('요청 기록으로 평균 몇 건이 동시에 처리 중인지 구하기',
     '`/srv/lab/requests.log` 는 API 서버의 **60초** 동안의 요청 기록입니다. 한 줄이 요청 하나이고 모양은 `시작시각(밀리초) 걸린시간(밀리초) 방식 경로 상태` 입니다.\n\n'
     '이 60초 동안 서버에서 **평균 몇 건이 동시에 처리 중**이었는지 구해(관찰 시간은 60초로 계산) `/tmp/inflight.txt` 에 정수(소수점 아래 버림)로 쓰세요. 스레드 풀 크기를 정하는 근거로 씁니다.',
     '리틀의 법칙: 평균 동시 처리 수 = 초당 요청 수 × 평균 처리 시간(초). 같은 뜻으로 "모든 요청의 걸린 시간을 더한 값 ÷ 관찰한 시간" 입니다. `awk \'{sum += $2} END {print sum / 60000}\'` 처럼 밀리초 단위를 맞추세요.',
     "awk '{n++; sum += $2} END {printf \"요청 %d, 초당 %.1f, 평균 %.0fms\\n\", n, n/60, sum/n}' /srv/lab/requests.log\n"
     "awk '{sum += $2} END {printf \"%d\\n\", sum / 60000}' /srv/lab/requests.log > /tmp/inflight.txt\ncat /tmp/inflight.txt\n\n"
     "# 초당 약 100건 × 평균 약 0.3초 = 동시에 약 30건. 풀이 이보다 작으면 줄이 생긴다. 2% 의 3초짜리 느린 요청이 평균을 크게 끌어올린다는 것도 보인다",
     S1, [chk('평균 동시 처리 수가 맞다', num_is('/tmp/inflight.txt', '/srv/.lab_ans'))])

# 2 처리량이 멈추는 지점
S2 = setup(r'''awk -v s=''' + RND + r''' 'BEGIN{srand(s); cap=400+int(rand()*400); lat=20+int(rand()*30);
  print "concurrency,rps,p99_ms";
  for(c=5;c<=200;c+=5){ r=c*1000/lat; if(r>cap) r=cap*(1-(c*1000/lat-cap)/(cap*40)); r=int(r*(0.99+rand()*0.02)); p=int(c*1000/(r>0?r:1)*1.8); printf "%d,%d,%d\n", c, r, p } }' > loadtest.csv
awk -F, 'NR>2 && !done { if ($2 <= prev * 1.05) { print pc; done=1 } } NR>1 { prev=$2; pc=$1 }' loadtest.csv > /srv/.lab_ans
[ -s /srv/.lab_ans ]
''')
b.nt('부하 시험에서 처리량이 더 오르지 않는 지점 찾기',
     '`/srv/lab/loadtest.csv` 는 동시 사용자 수(`concurrency`)를 5씩 늘려 가며 잰 부하 시험 결과입니다(`rps` 초당 처리 건수, `p99_ms` 느린 쪽 응답 시간).\n\n'
     '동시 사용자를 늘렸는데 **처리량이 바로 앞 단계보다 5% 넘게 오르지 않는 첫 단계**가 오면, 그 **바로 앞 단계의 동시 사용자 수**가 이 서버의 한계 지점입니다. 그 수를 `/tmp/knee.txt` 에 쓰세요. 그 뒤로 p99 가 어떻게 되는지도 보세요.',
     '`head -20 /srv/lab/loadtest.csv` 로 보면 `rps` 가 줄마다 크게 오르다가 거의 멈추는 곳이 있습니다. 그 줄의 바로 앞 줄이 답입니다. 5% 넘게 올랐는지는 앞 줄의 `rps` 에 1.05 를 곱한 값과 견줍니다.',
     "head -40 /srv/lab/loadtest.csv\n"
     "awk -F, 'NR > 2 && !done { if ($2 <= prev * 1.05) { print pc; done = 1 } } NR > 1 { prev = $2; pc = $1 }' /srv/lab/loadtest.csv > /tmp/knee.txt\ncat /tmp/knee.txt\n\n"
     "# 한계를 넘으면 처리량은 그대로(또는 조금 줄고)인데 줄 선 시간만 늘어 p99 가 치솟는다. 운영은 이 지점보다 여유 있게(보통 60~70%) 잡는다",
     S2, [chk('처리량이 멈추기 직전의 동시 사용자 수가 맞다', num_is('/tmp/knee.txt', '/srv/.lab_ans'))])

# 3 필요한 DB 연결 수
S3 = setup(r'''awk -v s=''' + RND + r''' 'BEGIN{srand(s); for(i=0;i<5000;i++){ d=2+int(rand()*rand()*60); if(rand()<0.03) d+=200+int(rand()*300); printf "q%05d %d\n", i, d } }' > queries.log
peak=$(( $(od -An -tu2 -N2 /dev/urandom | tr -d ' ') % 1500 + 1500 ))
echo $peak > peak_qps.txt
awk -v p=$peak '{sum+=$2; n++} END{x=p*(sum/n)/1000; y=int(x); if (x>y) y++; print y}' queries.log > /srv/.lab_ans
''')
b.nt('피크에 필요한 DB 연결 수 어림하기',
     '`/srv/lab/queries.log` 는 DB 쿼리 5,000건의 기록(`쿼리번호 걸린시간ms`)이고, `/srv/lab/peak_qps.txt` 는 피크 때 초당 쿼리 수입니다.\n\n'
     '연결 하나는 쿼리 하나가 끝나야 다음 쿼리를 보냅니다. 피크에 줄 서지 않으려면 **평균적으로 동시에 몇 개의 연결이 쓰이는지**를 구해, 올림한 정수를 `/tmp/pool.txt` 에 쓰세요.',
     '1번과 같은 리틀의 법칙입니다: 필요한 연결 수 = 초당 쿼리 수 × 평균 쿼리 시간(초). 평균은 `awk` 로 구하고, 올림은 정수 부분보다 크면 1 을 더해 만듭니다.',
     "p=$(cat /srv/lab/peak_qps.txt)\nawk -v p=$p '{sum += $2; n++} END {x = p * (sum / n) / 1000; y = int(x); if (x > y) y++; print y}' /srv/lab/queries.log > /tmp/pool.txt\ncat /tmp/pool.txt\n\n"
     "# 이 값은 평균이라 순간 몰림과 3% 의 느린 쿼리를 생각해 여유를 더한다. 그렇다고 풀을 크게만 잡으면 DB 의 CPU·디스크가 먼저 한계에 닿아 오히려 느려진다",
     S3, [chk('필요한 연결 수가 맞다', num_is('/tmp/pool.txt', '/srv/.lab_ans'))])

# 4 캐시에 올릴 크기
S4 = setup(r'''total=$(( $(od -An -tu2 -N2 /dev/urandom | tr -d ' ') % 400000 + 800000 ))
echo $total > total_items.txt
awk -v s=''' + RND + r''' 'BEGIN{srand(s); for(i=1;i<=2000;i++){ n=int(rand()*rand()*1500); d=""; for(j=0;j<n;j+=10) d=d "abcdefghij"; printf "{\"id\":%d,\"name\":\"item%d\",\"price\":%d,\"desc\":\"%s\"}\n", i, i, 1000+i, d } }' > sample.jsonl
awk -v t=$total '{b+=length($0)+1} END{print int(t*(b/NR)/1048576)}' sample.jsonl > /srv/.lab_ans
''')
b.nt('상품 전체를 캐시에 올리면 몇 MB 일까',
     '상품 정보를 통째로 Redis 에 올릴지 정하려 합니다. `/srv/lab/sample.jsonl` 은 상품 2,000개를 무작위로 뽑은 표본(한 줄에 상품 하나, 줄바꿈 포함 그대로 저장한다고 봅니다)이고, `/srv/lab/total_items.txt` 는 전체 상품 수입니다.\n\n'
     '표본의 **상품 하나당 평균 바이트**로 전체 상품의 크기를 어림해 **MB(1MB = 1,048,576바이트) 단위 정수(버림)**로 `/tmp/cache_mb.txt` 에 쓰세요.',
     '표본 전체 바이트는 `wc -c`, 줄 수는 `wc -l` 입니다. 전체 크기 = 전체 상품 수 × (표본 바이트 ÷ 표본 줄 수). 셸 정수 셈으로 하면 곱하기를 먼저 해야 덜 잘립니다: `$(( total * bytes / lines / 1048576 ))`.',
     "t=$(cat /srv/lab/total_items.txt); b=$(wc -c < /srv/lab/sample.jsonl); n=$(wc -l < /srv/lab/sample.jsonl)\necho $(( t * b / n / 1048576 )) > /tmp/cache_mb.txt\ncat /tmp/cache_mb.txt\n\n"
     "# 실제 Redis 는 키·자료 구조 오버헤드로 이보다 더 쓴다(작은 값일수록 비율이 크다). 어림한 값의 1.5~2배를 잡고 서버 메모리와 비교한다",
     S4, [chk('어림한 크기가 맞다(±1MB)',
              'a=$(tr -d "[:space:]" < /tmp/cache_mb.txt 2>/dev/null); e=$(cat /srv/.lab_ans); [ -n "$a" ] && [ "$a" -ge $((e - 1)) ] 2>/dev/null && [ "$a" -le $((e + 1)) ]')])

b.choice('평균 처리 시간이 두 배가 되면',
         '초당 요청 수는 그대로인데 DB 가 느려져 요청 하나의 평균 처리 시간이 0.2초에서 0.4초로 늘었습니다. 서버에서 동시에 처리 중인 요청 수는 어떻게 될까요?',
         '리틀의 법칙: 동시 처리 수 = 초당 요청 수 × 평균 처리 시간.',
         ['두 배로 늘어 스레드·연결 풀이 먼저 바닥날 수 있다', '초당 요청 수가 같으니 그대로다', '절반으로 준다', '처리 시간과 동시 처리 수는 관계가 없다'], 0,
         '도착률이 같고 머무는 시간이 두 배면 동시에 머무는 요청도 두 배입니다. 풀이 그 수보다 작으면 줄이 생겨 응답이 더 느려지고, 느려진 만큼 다시 동시 처리 수가 늘어나는 악순환이 됩니다. 그래서 느린 의존 서비스에는 타임아웃을 둡니다.')

b.fill('리틀의 법칙',
       '평균 동시 처리 수(L)를 구하는 식의 빈칸을 고르세요. λ 는 초당 도착하는 요청 수, W 는 요청 하나가 머무는 평균 시간(초)입니다.',
       '도착하는 속도와 머무는 시간을 어떻게 묶어야 "동시에 있는 수" 가 될지 단위로 따져 보세요(건/초 와 초).',
       'L = λ {0} W',
       ['×', '÷', '+', '−'], [0],
       '리틀의 법칙은 L = λ × W 입니다(건/초 × 초 = 건). 초당 100건이 평균 0.3초 머물면 동시에 30건입니다. 큐·풀·서버 대수 어림에 두루 쓰입니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    2: EX + '''head -20 /srv/lab/loadtest.csv

# rps 가 줄마다 크게 오르다가 멈추는 곳을 찾는다
# 30명일 때 603, 35명일 때 600 로 5% 넘게 오르지 않았다. 그 바로 앞 단계가 한계다
echo 30 > /tmp/knee.txt

# 한계를 넘으면 처리량은 그대로(또는 조금 줄고)인데 줄 선 시간만 늘어 p99 가 치솟는다. 운영은 이 지점보다 여유 있게(보통 60~70%) 잡는다''',
})

if __name__ == '__main__':
    preview(b)
