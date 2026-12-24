import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1076: 시스템 설계 단원 77(비동기와 큐) 실습 3 — 큐를 둘러싼 정책을 셸로 직접 만든다. 781 뒤에 둔다.
# 근거: 2026-12-05 실습 비율 보강(Jiho "진행하시죠", 시스템 설계 19.3% → 29% 목표). 단원 77 은 22%(퀴즈 779·780, 실습 828·781).
# 비교한 세트: 779·780(큐로 뺄 단계·재시도 간격·멱등 키·DLQ·소비 지연 퀴즈), 828(바로 응답·작업자 늘리기·실패 시 다시 넣기),
#   781(원장 두 번·죽었다 살아난 작업자·뒤를 막는 메시지), 1053(미들웨어: Redis 리스트 작업 큐·지연 재시도·밀린 큐), 1040(Stream DLQ).
#   겹치지 않게: 재시도 간격을 지수로 늘리되 상한과 무작위(지터) 주기, 큐가 가득 차면 받지 않고 바쁘다고 알리기(배압),
#   같은 주문의 이벤트는 같은 파티션에 넣어 순서 지키기, DLQ 에서 다시 보낼 것만 골라 되돌리기를 다룬다.
# 샌드박스 linux(etude-linux). 큐는 디렉터리의 파일로 흉내 낸다. 데이터는 실행마다 무작위로 만든다.

def put(path, text):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"

def setup(body='', files=()):
    s = "rm -rf /srv/lab /srv/.lab* /tmp/*.txt; mkdir -p /srv/lab"
    for n, x in files:
        s += '; ' + put(f'/srv/lab/{n}', x) + f'; chmod +x /srv/lab/{n}'
    if body:
        s += '; ' + put('/srv/.lab_s.sh', 'set -e\ncd /srv/lab\n' + body) + "; sh /srv/.lab_s.sh; rc=$?; rm -f /srv/.lab_s.sh; [ $rc = 0 ]"
    return s

RND = "$(od -An -tu4 -N4 /dev/urandom | tr -d ' ')"

b = SetBuilder(1076, '밀린 큐와 순서 지키기 실습: 재시도 간격에 상한과 지터, 가득 찬 큐의 배압, 주문별 순서를 지키는 파티션, DLQ 골라 되돌리기',
               '큐를 둘러싼 정책을 셸로 직접 만듭니다. 재시도 간격을 두 배씩 늘리되 상한과 무작위 흔들기(지터)를 넣고, 큐가 가득 차면 받지 않고 바쁘다고 알리고, '
               '같은 주문의 이벤트가 같은 파티션에 순서대로 들어가게 나누고, 실패 보관함(DLQ)에서 다시 보내도 되는 것만 골라 큐로 되돌립니다.',
               'linux', '시스템 설계', 77, 0, '📬',
               [{"title": "AWS Architecture Blog: Exponential Backoff And Jitter", "url": "https://aws.amazon.com/blogs/architecture/exponential-backoff-and-jitter/"},
                {"title": "Amazon SQS: dead-letter queue redrive", "url": "https://docs.aws.amazon.com/AWSSimpleQueueService/latest/SQSDeveloperGuide/sqs-dead-letter-queues.html"},
                {"title": "Kafka: partitions and ordering", "url": "https://kafka.apache.org/documentation/#intro_concepts_and_terms"}], 1076)
b.use_case = '재시도 폭주, 넘치는 큐, 뒤섞인 주문 이벤트, 쌓여만 가는 실패 메시지를 운영에서 직접 정리할 수 있어요.'

# 1 지수 백오프 + 지터
BACK1 = "#!/bin/sh\n# 몇 번째 재시도인지 받아 기다릴 밀리초를 출력한다. 사용: backoff.sh 재시도횟수(0부터)\necho 1000\n"
S1 = setup(files=[('backoff.sh', BACK1)])
def samples(n, k): return f'for i in $(seq 1 {k}); do /srv/lab/backoff.sh {n}; done'
INRANGE = 'awk -v hi={hi} \'!($1 ~ /^[0-9]+$/) || $1 > hi {{bad=1}} END {{exit bad}}\''
b.nt('재시도 간격을 두 배씩 늘리되 상한과 지터 넣기',
     '결제 서버가 잠깐 멈추면 모든 작업자가 **1초마다 동시에** 다시 보내서, 서버가 살아나자마자 몰린 요청에 다시 쓰러집니다. 기다릴 시간을 정하는 `/srv/lab/backoff.sh 재시도횟수` 가 지금은 늘 `1000` 을 출력합니다.\n\n'
     '다음처럼 고치세요. 재시도 횟수 n(0부터)에 대해 상한 = min(30000, 100 × 2ⁿ) 밀리초로 하고, 실제로 기다릴 시간은 **0 이상 상한 이하의 무작위 정수**(full jitter)로 출력합니다.\n\n'
     '- n=0 이면 0~100, n=3 이면 0~800, n 이 아무리 커도 0~30000\n- 같은 n 이라도 부를 때마다 값이 흩어져야 함',
     'dash 에는 `$RANDOM` 이 없습니다. `od -An -tu4 -N4 /dev/urandom` 으로 무작위 수를 얻어 `% (상한+1)` 을 하세요. 2ⁿ 은 n 이 크면 넘치니 상한에 닿으면 더 곱하지 않게 반복문으로 계산합니다.',
     "cat > /srv/lab/backoff.sh <<'EOF'\n#!/bin/sh\nn=$1; cap=100; i=0\nwhile [ $i -lt $n ] && [ $cap -lt 30000 ]; do cap=$((cap * 2)); i=$((i + 1)); done\n"
     "[ $cap -gt 30000 ] && cap=30000\nr=$(od -An -tu4 -N4 /dev/urandom | tr -d ' ')\necho $((r % (cap + 1)))\nEOF\n"
     "for n in 0 3 10 60; do /srv/lab/backoff.sh $n; done\n\n"
     "# 두 배씩 늘리면 서버가 회복할 시간을 벌고, 상한이 없으면 몇 시간씩 기다리게 된다. 지터가 없으면 같은 순간에 실패한 작업자들이 같은 순간에 다시 몰린다",
     S1,
     [chk('n=0 은 0~100, n=3 은 0~800 안에서 나온다', samples(0, 30) + ' | ' + INRANGE.format(hi=100) + ' && ' + samples(3, 30) + ' | ' + INRANGE.format(hi=800)),
      chk('아무리 많이 재시도해도 30000 을 넘지 않는다', samples(40, 20) + ' | ' + INRANGE.format(hi=30000) + ' && ' + samples(200, 5) + ' | ' + INRANGE.format(hi=30000)),
      chk('n 이 커지면 기다림도 길어진다(상한까지)', f'a=$({samples(12, 30)} | awk \'{{s+=$1}} END {{print int(s/NR)}}\'); [ $a -ge 5000 ] && [ $a -le 25000 ]'),
      chk('같은 n 이라도 값이 흩어진다(지터)', f'[ $({samples(5, 30)} | sort -u | wc -l) -ge 10 ]')])

# 2 배압
ENQ2 = ("#!/bin/sh\n# 작업 넣기. 사용: enqueue.sh 내용\n# 큐는 /srv/lab/queue 디렉터리, 작업 하나가 파일 하나다\n"
        "f=/srv/lab/queue/$(date +%s%N).job\necho \"$1\" > $f\necho ok\n")
S2 = setup('mkdir -p queue\nn=$(( $(od -An -tu2 -N2 /dev/urandom | tr -d " ") % 40 + 80 ))\nfor i in $(seq 1 $n); do echo old$i > queue/$(printf %05d $i).job; done\n', [('enqueue.sh', ENQ2)])
FILL2 = 'rm -f /srv/lab/queue/*.job; for i in $(seq 1 {n}); do echo f$i > /srv/lab/queue/f$(printf %05d $i).job; done; '
b.nt('큐가 가득 차면 받지 말고 바쁘다고 알리기(배압)',
     '작업자가 멈춘 사이 `/srv/lab/enqueue.sh` 가 계속 작업을 받아 큐 디렉터리(`/srv/lab/queue`, 작업 하나가 `.job` 파일 하나)가 디스크를 채웠습니다. 큐 크기를 **200개**로 제한하려 합니다.\n\n'
     '`enqueue.sh` 를 고쳐서 큐에 `.job` 이 이미 **200개 이상**이면 넣지 않고 `busy` 를 출력하고 **종료 코드 1** 로 끝나게 하세요. 그보다 적으면 지금처럼 넣고 `ok` 를 출력합니다(종료 코드 0). 보내는 쪽은 `busy` 를 받으면 나중에 다시 보내거나 사용자에게 "잠시 후" 를 알립니다.',
     '`ls /srv/lab/queue | grep -c "\\.job$"` 또는 `find /srv/lab/queue -name "*.job" | wc -l` 로 셉니다. `[ $n -ge 200 ]` 이면 `echo busy; exit 1`.',
     "cat > /srv/lab/enqueue.sh <<'EOF'\n#!/bin/sh\nn=$(find /srv/lab/queue -name '*.job' | wc -l)\nif [ $n -ge 200 ]; then echo busy; exit 1; fi\n"
     "f=/srv/lab/queue/$(date +%s%N).job\necho \"$1\" > $f\necho ok\nEOF\n/srv/lab/enqueue.sh hello; echo $?\n\n"
     "# 끝없는 큐는 문제를 늦게, 더 크게 드러낸다. 한도를 두면 넘치는 순간 보내는 쪽이 알게 되어 속도를 줄이거나 다른 길로 보낼 수 있다(배압)",
     S2,
     [chk('200개가 차 있으면 busy 와 종료 코드 1, 파일은 늘지 않는다', FILL2.format(n=200) + 'o=$(/srv/lab/enqueue.sh x); r=$?; [ "$o" = busy ] && [ $r = 1 ] && [ $(ls /srv/lab/queue | grep -c "\\.job$") = 200 ]'),
      chk('199개면 넣고 ok 와 종료 코드 0', FILL2.format(n=199) + 'o=$(/srv/lab/enqueue.sh y); r=$?; [ "$o" = ok ] && [ $r = 0 ] && [ $(ls /srv/lab/queue | grep -c "\\.job$") = 200 ] && grep -qx y /srv/lab/queue/*.job'),
      chk('계속 보내도 200개를 넘지 않는다', FILL2.format(n=190) + 'for i in $(seq 1 30); do /srv/lab/enqueue.sh z$i >/dev/null; done; [ $(ls /srv/lab/queue | grep -c "\\.job$") = 200 ]')])

# 3 파티션
S3 = setup(r'''awk -v s=''' + RND + r''' 'BEGIN{srand(s); split("a b c d e f g h k m n p q r s t", L, " ")
  for(i=0;i<60;i++){ id="ord-" L[1+int(rand()*16)] L[1+int(rand()*16)] int(rand()*900+100); ids[i]=id; st[id]=0 }
  split("created paid packed shipped delivered", E, " ")
  for(k=0;k<1500;k++){ id=ids[int(rand()*60)]; if(st[id]>=5) continue; st[id]++; printf "%d %s %s\n", k+1, id, E[st[id]] } }' > events.log
''')
b.nt('같은 주문의 이벤트는 같은 파티션에, 순서대로',
     '`/srv/lab/events.log` 는 주문 이벤트가 들어온 순서대로 쌓인 기록입니다(`순번 주문번호 이벤트`). 작업자 4개가 나눠 처리하도록 파티션 파일 4개(`/srv/lab/part/0` ~ `/srv/lab/part/3`)로 나누려 합니다.\n\n'
     '각 줄을 그대로 파티션 파일에 옮기되, **같은 주문의 이벤트는 모두 같은 파티션에, 원래 순서대로** 들어가야 합니다(주문마다 `paid` 가 `created` 보다 먼저 처리되면 안 됨). 한 파티션에 몰리지 않게 **각 파티션이 전체 줄의 5% 이상**을 받아야 합니다. 빠지거나 겹치는 줄이 없어야 합니다.',
     '`awk` 에서 주문번호를 파티션 번호로 바꾸는 함수가 필요합니다. 처음 본 주문번호에 `p[id] = (n++) % 4` 처럼 번호를 돌려 붙이면, 같은 주문은 늘 같은 파티션입니다. 실제 큐(Kafka 등)는 키의 해시를 파티션 수로 나눈 나머지를 씁니다. 출력은 `print > ("/srv/lab/part/" p[id])` 처럼 보냅니다.',
     "mkdir -p /srv/lab/part; rm -f /srv/lab/part/*\nawk '!($2 in p) {p[$2] = (n++) % 4} {print > (\"/srv/lab/part/\" p[$2])}' /srv/lab/events.log\nwc -l /srv/lab/part/*\n\n"
     "# 순서는 파티션 안에서만 지켜진다. 그래서 순서가 필요한 단위(주문)를 키로 삼아 한 파티션에 모은다. 키 하나가 너무 크면 그 파티션만 밀리니, 키를 고를 때 쏠림도 본다",
     S3,
     [chk('빠지거나 겹친 줄이 없다', '[ -d /srv/lab/part ] && [ "$(cat /srv/lab/part/0 /srv/lab/part/1 /srv/lab/part/2 /srv/lab/part/3 2>/dev/null | sort -n | md5sum)" = "$(sort -n /srv/lab/events.log | md5sum)" ] && [ $(ls /srv/lab/part | wc -l) = 4 ]'),
      chk('같은 주문은 한 파티션에 원래 순서대로 있다',
          'for k in 0 1 2 3; do awk -v k=$k \'{print $2, k}\' /srv/lab/part/$k; done 2>/dev/null | sort -u | awk \'{c[$1]++} END {for (i in c) if (c[i] > 1) exit 1}\' && '
          'for k in 0 1 2 3; do awk \'{if (($2 in l) && $1 <= l[$2]) bad=1; l[$2]=$1} END {exit bad}\' /srv/lab/part/$k || exit 1; done'),
      chk('각 파티션이 5% 이상을 받는다', 't=$(wc -l < /srv/lab/events.log); for k in 0 1 2 3; do [ $(( $(wc -l < /srv/lab/part/$k) * 20 )) -ge $t ] || exit 1; done')])

# 4 DLQ 되돌리기
S4 = setup(r'''mkdir -p queue dlq
awk -v s=''' + RND + r''' 'BEGIN{srand(s); for(i=1;i<=120;i++){ r=rand(); why=(r<0.5)?"timeout":(r<0.8)?"invalid_payload":(r<0.9)?"http_503":"unknown_user"
  f=sprintf("dlq/m%04d.job", i); printf "reason=%s\nbody=order-%d\n", why, i > f; close(f) } }'
grep -l -e '^reason=timeout$' -e '^reason=http_503$' dlq/*.job | sed 's#dlq/##' | sort > /srv/.lab_back
grep -L -e '^reason=timeout$' -e '^reason=http_503$' dlq/*.job | sed 's#dlq/##' | sort > /srv/.lab_stay
''')
b.nt('실패 보관함(DLQ)에서 다시 보내도 되는 것만 큐로 되돌리기',
     '결제 서버가 30분 멈춘 동안 실패한 메시지가 DLQ(`/srv/lab/dlq`, 메시지 하나가 `.job` 파일 하나)에 쌓였습니다. 파일 첫 줄의 `reason=` 이 실패 이유입니다. 이제 서버가 살아났습니다.\n\n'
     '잠깐의 장애로 실패한 것(`reason=timeout`, `reason=http_503`)만 큐 디렉터리 `/srv/lab/queue` 로 **옮기세요**(파일 이름·내용 그대로). 다시 보내도 또 실패할 것(`invalid_payload`, `unknown_user`)은 DLQ 에 그대로 남깁니다.',
     '`grep -l` 은 내용이 맞는 파일 이름만 출력합니다. `grep -l -e \'^reason=timeout$\' -e \'^reason=http_503$\' /srv/lab/dlq/*.job` 로 고른 파일을 `xargs mv -t /srv/lab/queue/` 로 옮깁니다.',
     "grep -l -e '^reason=timeout$' -e '^reason=http_503$' /srv/lab/dlq/*.job | xargs mv -t /srv/lab/queue/\nls /srv/lab/queue | wc -l; ls /srv/lab/dlq | wc -l\n\n"
     "# DLQ 를 통째로 되돌리면 고칠 수 없는 메시지가 다시 실패해 DLQ 로 돌아오고, 그 사이 큐를 막는다. 이유별로 나눠 일시적인 실패만 다시 보내고, 나머지는 원인을 고친 뒤 처리한다",
     S4,
     [chk('일시적 실패는 모두 큐로 옮겨졌다', '[ "$(ls /srv/lab/queue 2>/dev/null | sort)" = "$(cat /srv/.lab_back)" ] && [ -z "$(cd /srv/lab/queue && for f in *.job; do [ -f /srv/lab/dlq/$f ] && echo $f; done)" ]'),
      chk('다시 실패할 것은 DLQ 에 그대로 있다', '[ "$(ls /srv/lab/dlq | sort)" = "$(cat /srv/.lab_stay)" ]'),
      chk('옮긴 파일 내용이 그대로다', 'for f in $(cat /srv/.lab_back); do grep -qx "body=order-$(echo $f | sed "s/^m0*//; s/\\.job$//")" /srv/lab/queue/$f || exit 1; done')])

b.choice('지터 없이 두 배씩만 늘리면',
         '결제 서버가 10초 멈춘 동안 작업자 500개가 동시에 실패했습니다. 재시도 간격은 0.1초·0.2초·0.4초… 로 두 배씩 늘지만 무작위 흔들기는 없습니다. 서버가 살아난 뒤 생길 일은?',
         '같은 순간에 실패한 작업자들의 다음 재시도 시각을 떠올려 보세요.',
         ['500개가 같은 순간에 몰려 재시도해 서버가 다시 버거워진다', '재시도가 고르게 흩어져 부드럽게 회복된다', '두 배씩 늘리므로 재시도가 영영 일어나지 않는다', '서버가 살아나면 큐가 자동으로 비워진다'], 0,
         '같은 순간에 실패한 작업자는 같은 간격표를 따르므로 같은 순간에 다시 몰립니다(물결처럼 반복). 기다릴 시간을 0~상한 사이 무작위로 뽑으면(full jitter) 재시도가 고르게 흩어집니다.')

b.fill('같은 주문을 늘 같은 파티션으로',
       'Kafka 같은 큐에서 같은 주문의 이벤트 순서를 지키려면 메시지를 보낼 때 무엇을 정해야 할까요? 빈칸을 고르세요.',
       '파티션은 이 값의 해시로 정해집니다.',
       '메시지의 {0} 를 주문 번호로 정해 보낸다',
       ['키', '타임스탬프', '헤더의 보낸 시각', '압축 방식'], [0],
       '키가 같으면 같은 파티션으로 가고, 순서는 파티션 안에서만 지켜집니다. 키 없이 보내면 메시지가 여러 파티션에 흩어져 `paid` 가 `created` 보다 먼저 처리될 수 있습니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import plain
plain(b, {
    1: '''# 기다릴 한도(cap)를 100ms 에서 시작해 재시도마다 두 배로 늘리고 30000 에서 멈춘다. 그 안에서 무작위 값을 고른다
```edit /srv/lab/backoff.sh
 # 몇 번째 재시도인지 받아 기다릴 밀리초를 출력한다. 사용: backoff.sh 재시도횟수(0부터)
-echo 1000
+n=$1; cap=100; i=0
+while [ $i -lt $n ] && [ $cap -lt 30000 ]; do cap=$((cap * 2)); i=$((i + 1)); done
+[ $cap -gt 30000 ] && cap=30000
+r=$(od -An -tu4 -N4 /dev/urandom | tr -d ' ')
+echo $((r % (cap + 1)))
```

for n in 0 3 10 60; do /srv/lab/backoff.sh $n; done

# 두 배씩 늘리면 서버가 회복할 시간을 벌고, 상한이 없으면 몇 시간씩 기다리게 된다. 지터가 없으면 같은 순간에 실패한 작업자들이 같은 순간에 다시 몰린다''',
    2: '''# 넣기 전에 큐의 작업 수를 세어, 200개 이상이면 busy 를 찍고 1 로 끝낸다
```edit /srv/lab/enqueue.sh
 # 큐는 /srv/lab/queue 디렉터리, 작업 하나가 파일 하나다
+n=$(find /srv/lab/queue -name '*.job' | wc -l)
+if [ $n -ge 200 ]; then echo busy; exit 1; fi
 f=/srv/lab/queue/$(date +%s%N).job
```

/srv/lab/enqueue.sh hello; echo $?

# 끝없는 큐는 문제를 늦게, 더 크게 드러낸다. 한도를 두면 넘치는 순간 보내는 쪽이 알게 되어 속도를 줄이거나 다른 길로 보낼 수 있다(배압)'''
})

if __name__ == '__main__':
    preview(b)
