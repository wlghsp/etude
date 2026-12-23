import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1394: 시스템 설계 단원 86(중복 처리 막기) 쉬운 실습 4 — 퀴즈 861 뒤, 1085(실습 3) 바로 뒤(100 동시성 기본기 앞)에 둔다. 실습 4개 + 퀴즈 2개(객관식·빈칸).
# 근거: 2026-12-22 Jiho "계속 하자", "여러분야를 채워도 될듯"(시스템 설계 실습 비율 37.3%, 다른 비공개 분야 대부분 47% 이상),
#   규칙(2026-12-02) "퀴즈로 배웠으면 실습을 해주는 구조". 860·861 에서 퀴즈로만 고른 판단 넷을 손으로 한다:
#   860:6(브로커의 "정확히 한 번" 은 바깥 문자 발송까지 덮지 않는다 → 사업자 요청 키), 861:1(작업이 잠금 만료보다 길어지면 작업 중 연장, 잃으면 멈춤),
#   861:3(결제 호출이 시간 초과면 요청 키를 지우지 않고 결과를 조회), 860:1(유일 인덱스에 걸린 두 번째 가입을 "이미 가입" 으로).
# 겹침 점검(2026-12-22, 분야 전체 실습 제목 + 다른 분야 같은 도구, new_sets·migrations·02_content_snapshot 을 영어 명령과 한국어 표현으로 grep:
#   Idempotency-Key·요청 키·문자·exactly-once·정확히 한 번·pexpire·연장·임대·EVAL·토큰·시간 초과·timeout·조회·lookup·1062·이미 가입·UNIQUE):
#   862(요청 키 SET NX·쿠폰 경쟁·결제 실패 때 키 지우기), 1059(중복 계정 정리 뒤 유일 인덱스·웹훅 event_id·같은 키 다른 내용과 처리 중),
#   1085(내용 해시·24시간 기억·하루 한 번 메일·하드 링크), 100·115(flock·mkdir 잠금·재시도·처리 기록), 1051(DB 분야: 토큰 잠금 잡기·내 잠금만 풀기·펜싱·재고),
#   1253:1(큐 작업 파일 임대를 touch 로 늘리기), 1362:3(사가: 시간 초과로 UNKNOWN 인 주문을 결제사 조회 파일로 정리), 1076·1112(재시도 백오프·429).
#   겹치지 않게:
#   1 바깥 사업자에게 메시지 ID 로 요청 키를 보냄(사업자가 거름). 862·1059 는 우리 쪽이 키로 거르는 쪽이다.
#   2 Redis 잠금을 작업 중에 "내 토큰일 때만" 늘리고, 잃으면 남은 단계를 멈춤. 1051:2 는 내 잠금만 풀기, 1051:3 은 저장 쪽 펜싱, 1253:1 은 파일 임대 touch 다.
#   3 요청 키의 수명: 시간 초과면 지우지 않고 다음 요청에서 결제사에 물어 정함. 862:3 은 실패면 지우기, 1362:3 은 사가의 정리 작업이 조회 결과 파일을 반영하는 것이다.
#   4 SELECT 로 먼저 보지 않고 INSERT 해서 1062 를 "already" 로. 1059:1 은 이미 생긴 중복 정리와 인덱스 만들기다.
# 샌드박스 linux-db(etude-linux-db: MariaDB 10.6, redis 6.0.16, perl(IO::Socket::INET), curl, sh=dash, python3 없음). DB 는 setup 이 DBUP 로 띄운다. 학습자는 root.
#   문자 사업자·결제사는 perl 흉내 서버와 스크립트로 둔다(실제 바깥 API 없음). 사업자 쪽 기록은 /var/lib/sms, /var/lib/pay 에 있다.

def put(path, text):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"

def up(t, files, extra=''):
    D = f'/srv/lab/{t}'
    return (f"umask 022; rm -rf {D}; mkdir -p {D}; " + '; '.join(put(f'{D}/{n}', x) for n, x in files)
            + '; chmod +x ' + ' '.join(f'{D}/{n}' for n, x in files if n.endswith('.sh')) + (('; ' + extra) if extra else ''))

def redis(port):
    return (f"redis-cli -p {port} shutdown nosave >/dev/null 2>&1; sleep 0.2; redis-server --port {port} --bind 127.0.0.1 --save '' --appendonly no --daemonize yes >/dev/null; "
            f"i=0; while ! redis-cli -p {port} ping >/dev/null 2>&1 && [ $i -lt 30 ]; do sleep 0.1; i=$((i+1)); done")

RND = "r=$(od -An -N4 -tu4 /dev/urandom | tr -d ' '); "

b = SetBuilder(1394, '중복 처리 실습 4: 브로커가 다시 준 문자, 작업보다 먼저 풀리는 잠금, 시간 초과 뒤 지운 요청 키, 동시에 누른 가입',
               '앞 퀴즈에서 고른 판단을 Redis·MariaDB·흉내 사업자로 해 봅니다. 문자 사업자에 메시지 ID 로 요청 키를 보내고, 오래 걸리는 작업 중에 내 잠금만 늘리고, '
               '결제 시간 초과 뒤에는 요청 키를 지우지 않고 결제사에 묻고, 유일 인덱스에 걸린 두 번째 가입을 "이미 가입" 으로 바꿉니다.',
               'linux-db', '시스템 설계', 86, 0, '🔁',
               [{"title": "Redis SET (NX, PX)", "url": "https://redis.io/docs/latest/commands/set/"},
                {"title": "Redis EVAL", "url": "https://redis.io/docs/latest/commands/eval/"},
                {"title": "IETF 초안: The Idempotency-Key HTTP Header Field", "url": "https://datatracker.ietf.org/doc/draft-ietf-httpapi-idempotency-key-header/"},
                {"title": "MariaDB Error 1062 (Duplicate entry)", "url": "https://mariadb.com/kb/en/mariadb-error-codes/"}], 1394)
b.use_case = '큐 소비자가 바깥 API 를 부를 때, 분산 잠금으로 긴 작업을 돌릴 때, 결제 시간 초과를 처리할 때, 가입·등록에서 중복 오류를 다룰 때 그대로 쓸 수 있어요.'

# ---------------------------------------------------------------- 1 문자 사업자에 요청 키
D1 = '/srv/lab/k1'
SMS1 = r'''# 문자 발송 사업자 흉내(127.0.0.1:8601). POST /sms (to=, text=). 머리글 Idempotency-Key 가 이미 받은 키면 보내지 않고 duplicate 로 답한다.
# 실제로 보낸 문자는 /var/lib/sms/sent.log 에, 받은 요청은 /var/lib/sms/req.log 에("키 또는 -" 한 줄) 남는다.
use strict; use IO::Socket::INET; use Fcntl qw(:flock);
my $V = '/var/lib/sms';
my $s = IO::Socket::INET->new(LocalAddr => '127.0.0.1', LocalPort => 8601, Listen => 64, ReuseAddr => 1) or die "listen: $!";
$SIG{CHLD} = 'IGNORE';
while (my $c = $s->accept) {
  if (fork) { close $c; next }
  my ($key, $len) = ('', 0); my $first = <$c>;
  while (my $l = <$c>) { last if $l =~ /^\r?\n$/; $key = $1 if $l =~ /^Idempotency-Key:\s*(\S+)/i; $len = $1 if $l =~ /^Content-Length:\s*(\d+)/i }
  my $body = ''; read($c, $body, $len) if $len;
  my %f; for (split /&/, $body) { my ($k, $v) = split /=/, $_, 2; $v //= ''; $v =~ s/\+/ /g; $v =~ s/%([0-9A-Fa-f]{2})/chr hex $1/ge; $f{$k} = $v }
  open(my $lk, '>', "$V/.lock"); flock($lk, LOCK_EX);
  my $dup = 0;
  if ($key ne '') { if (open(my $k, '<', "$V/keys")) { while (<$k>) { chomp; $dup = 1 if $_ eq $key } close $k } }
  open(my $rq, '>>', "$V/req.log"); print $rq (($key ne '') ? $key : '-'), "\n"; close $rq;
  unless ($dup) {
    if ($key ne '') { open(my $k, '>>', "$V/keys"); print $k "$key\n"; close $k }
    open(my $o, '>>', "$V/sent.log"); print $o "$f{to} $f{text}\n"; close $o;
  }
  close $lk;
  my $r = $dup ? "duplicate\n" : "sent\n";
  print $c "HTTP/1.1 200 OK\r\nContent-Type: text/plain\r\nContent-Length: " . length($r) . "\r\nConnection: close\r\n\r\n$r";
  close $c; exit 0;
}
'''
WORKER1 = '''#!/bin/sh
# 큐 소비자: 메시지 하나를 받아 손님에게 문자를 보낸다. 사용: worker.sh 메시지ID 주문번호 받는사람 종류(confirm|ship)
# 브로커는 이 스크립트가 끝난 뒤 확인 응답(ack)을 보내고, 그 전에 소비자가 죽으면 같은 메시지(같은 메시지ID)를 다시 준다.
curl -s -X POST --data-urlencode "to=$3" --data-urlencode "text=order $2 $4" http://127.0.0.1:8601/sms
'''
S1 = up('k1', [('sms.pl', SMS1), ('worker.sh', WORKER1)],
        f"pkill -f '^perl {D1}/sms.pl' 2>/dev/null; sleep 0.2; rm -rf /var/lib/sms; mkdir -p /var/lib/sms; : > /var/lib/sms/sent.log; : > /var/lib/sms/req.log; : > /var/lib/sms/keys; "
        f"nohup perl {D1}/sms.pl >/dev/null 2>&1 & i=0; while ! nc -z 127.0.0.1 8601 2>/dev/null && [ $i -lt 30 ]; do sleep 0.1; i=$((i+1)); done")
SOL1 = f'''cd {D1}; ./worker.sh m1001 o77 u42 confirm; ./worker.sh m1001 o77 u42 confirm; cat /var/lib/sms/sent.log    # 같은 메시지를 다시 받자 문자가 두 번 갔다
cat > {D1}/worker.sh <<'EOF'
#!/bin/sh
# 큐 소비자: 메시지 하나를 받아 손님에게 문자를 보낸다. 사용: worker.sh 메시지ID 주문번호 받는사람 종류(confirm|ship)
# 브로커는 이 스크립트가 끝난 뒤 확인 응답(ack)을 보내고, 그 전에 소비자가 죽으면 같은 메시지(같은 메시지ID)를 다시 준다.
curl -s -X POST -H "Idempotency-Key: $1" --data-urlencode "to=$3" --data-urlencode "text=order $2 $4" http://127.0.0.1:8601/sms
EOF
: > /var/lib/sms/sent.log
./worker.sh m1002 o78 u42 confirm; ./worker.sh m1002 o78 u42 confirm; ./worker.sh m1003 o78 u42 ship; cat /var/lib/sms/sent.log

# 브로커의 "정확히 한 번" 은 브로커 안(또는 같은 트랜잭션에 묶인 저장소)까지다. 문자를 보낸 뒤 ack 전에 죽으면 다시 받아 또 보낸다
# 문자는 보낸 뒤 취소할 수 없는 바깥 부작용이라, 사업자가 같은 요청을 알아보게 메시지마다 같은 요청 키를 보낸다(다시 받아도 메시지 ID 는 같다)
# 주문번호를 키로 쓰면 같은 주문의 다른 문자(배송 시작)까지 막힌다. 부를 때마다 새로 만든 무작위 키는 다시 받은 메시지를 알아보지 못한다'''
G1 = (RND + f'D={D1}; V=/var/lib/sms; nc -z 127.0.0.1 8601 || exit 1; m0=$(wc -l < $V/sent.log); q0=$(wc -l < $V/req.log); '
      'O=o$r; U=c$r; M1=m$r-1; M2=m$r-2; M3=m$r-3; ')
b.nt('브로커가 같은 메시지를 다시 주자 손님에게 문자가 두 번 갔다',
     f'큐 소비자 `{D1}/worker.sh 메시지ID 주문번호 받는사람 종류` 는 메시지마다 문자 발송 사업자(`http://127.0.0.1:8601/sms`)를 불러 문자를 보냅니다. '
     '브로커 설명서에는 "정확히 한 번 전달" 이라고 적혀 있지만, 소비자가 문자를 보낸 뒤 확인 응답 전에 죽으면 브로커는 **같은 메시지ID 로** 같은 메시지를 다시 줍니다. '
     '한 주문에는 주문 확인(`confirm`)과 배송 시작(`ship`) 문자가 따로 갑니다. 사업자는 `Idempotency-Key` 머리글로 같은 키가 다시 오면 보내지 않고 `duplicate` 로 답합니다.\n\n'
     f'- 지금 상태 확인: `cd {D1}; ./worker.sh m1001 o77 u42 confirm; ./worker.sh m1001 o77 u42 confirm; cat /var/lib/sms/sent.log` '
     '(사업자가 실제로 보낸 문자는 `/var/lib/sms/sent.log`, 받은 요청의 키는 `/var/lib/sms/req.log` 에 남습니다)\n\n'
     '`worker.sh` 를 고쳐, 같은 메시지를 몇 번 다시 받아도 문자는 한 번만 가고, 같은 주문이라도 다른 메시지의 문자는 각각 가게 하세요. '
     '사업자에게 보내는 요청마다 요청 키를 붙여야 합니다.\n\n'
     '`curl -H "이름: 값"` 은 요청에 머리글을 더합니다. 채점은 처음 보는 메시지ID·주문번호로 같은 메시지를 여러 번, 같은 주문의 다른 메시지를 따로 보내 봅니다.',
     '요청 키는 "같은 요청" 일 때만 같고 다른 요청이면 달라야 합니다. 다시 받은 메시지와 처음 받은 메시지에서 똑같은 값이 무엇인지, '
     '같은 주문의 다른 문자와는 무엇이 다른지 인자를 보고 고르세요.',
     SOL1, S1,
     [chk('같은 메시지를 다시 받아도 문자는 한 번만 간다',
          G1 + 'for i in 1 2 3; do timeout 5 $D/worker.sh $M1 $O $U confirm >/dev/null 2>&1; done; '
          'n=$(tail -n +$((m0 + 1)) $V/sent.log | grep -cx "$U order $O confirm"); nk=$(tail -n +$((q0 + 1)) $V/req.log | grep -cx -- "-"); '
          '[ "$n" = 1 ] && [ "$nk" = 0 ]'),
      chk('같은 주문이라도 다른 메시지의 문자는 각각 간다',
          G1 + 'timeout 5 $D/worker.sh $M2 $O $U confirm >/dev/null 2>&1; timeout 5 $D/worker.sh $M3 $O $U ship >/dev/null 2>&1; timeout 5 $D/worker.sh $M3 $O $U ship >/dev/null 2>&1; '
          'a=$(tail -n +$((m0 + 1)) $V/sent.log | grep -cx "$U order $O confirm"); s=$(tail -n +$((m0 + 1)) $V/sent.log | grep -cx "$U order $O ship"); '
          'nk=$(tail -n +$((q0 + 1)) $V/req.log | grep -cx -- "-"); [ "$a" = 1 ] && [ "$s" = 1 ] && [ "$nk" = 0 ]')])

# ---------------------------------------------------------------- 2 작업 중 잠금 연장
D2 = '/srv/lab/k2'
P2 = 6602
JOB2 = f'''#!/bin/sh
# 정산 작업. 여러 서버의 cron 이 함께 부르지만 잠금을 잡은 한 곳만 돈다. 사용: job.sh 토큰(서버마다 다른 글)
# 단계마다 steps.log 에 "토큰 단계" 를 남긴다. 평소 단계 4개가 1.2초면 끝나 잠금 만료(1.5초)를 넉넉히 잡았는데, DB 가 느린 날은 단계마다 0.8초씩 걸린다.
D={D2}; R="redis-cli -p {P2}"; T=$1
[ "$($R set lock:settle $T nx px 1500)" = OK ] || {{ echo "busy"; exit 1; }}
for step in 1 2 3 4; do
  sleep $(cat $D/step_sec)                       # 한 단계 일하기(흉내)
  echo "$T $step" >> $D/steps.log
done
$D/unlock.sh $T                                  # 내 잠금일 때만 푼다
echo "done"
'''
UNLOCK2 = f'''#!/bin/sh
# 값이 내 토큰일 때만 잠금을 지운다. 사용: unlock.sh 토큰
redis-cli -p {P2} eval "if redis.call('get', KEYS[1]) == ARGV[1] then return redis.call('del', KEYS[1]) else return 0 end" 1 lock:settle "$1" >/dev/null
'''
S2 = up('k2', [('job.sh', JOB2), ('unlock.sh', UNLOCK2)], redis(P2) + f"; echo 0.8 > {D2}/step_sec; : > {D2}/steps.log; md5sum {D2}/unlock.sh > /var/tmp/.lab_k2_md5")
SOL2 = f'''cd {D2}; cat step_sec
./job.sh A & sleep 1.7; ./job.sh B; wait; cat steps.log     # 1.5초에 A 의 잠금이 풀려 B 가 함께 돈다
: > steps.log
cat > {D2}/job.sh <<'EOF'
#!/bin/sh
# 정산 작업. 여러 서버의 cron 이 함께 부르지만 잠금을 잡은 한 곳만 돈다. 사용: job.sh 토큰(서버마다 다른 글)
# 단계마다 steps.log 에 "토큰 단계" 를 남긴다. 평소 단계 4개가 1.2초면 끝나 잠금 만료(1.5초)를 넉넉히 잡았는데, DB 가 느린 날은 단계마다 0.8초씩 걸린다.
D={D2}; R="redis-cli -p {P2}"; T=$1
[ "$($R set lock:settle $T nx px 1500)" = OK ] || {{ echo "busy"; exit 1; }}
for step in 1 2 3 4; do
  ok=$($R eval "if redis.call('get', KEYS[1]) == ARGV[1] then return redis.call('pexpire', KEYS[1], ARGV[2]) else return 0 end" 1 lock:settle $T 1500)
  [ "$ok" = 1 ] || {{ echo "lost lock"; exit 3; }}   # 잠금을 잃었으면 남은 단계를 하지 않는다
  sleep $(cat $D/step_sec)                       # 한 단계 일하기(흉내)
  echo "$T $step" >> $D/steps.log
done
$D/unlock.sh $T                                  # 내 잠금일 때만 푼다
echo "done"
EOF
./job.sh A & sleep 1.7; ./job.sh B; wait; cat steps.log
: > steps.log; ./job.sh A & sleep 1; redis-cli -p {P2} set lock:settle Z px 5000; wait; cat steps.log; redis-cli -p {P2} get lock:settle

# 작업이 만료보다 길어질 수 있으면 작업 중에 잠금을 늘린다. 늘리기 전에 값이 내 토큰인지 Redis 안에서 함께 봐야 남의 잠금을 늘리지 않는다
# 늘리기가 실패하면 이미 다른 서버가 잡았을 수 있으니, 남은 일을 하지 않고 곧바로 멈춘다
# 만료를 아주 길게 잡으면 서버가 죽었을 때 잠금이 오래 남고, 만료 없는 잠금은 영영 남는다'''
G2 = (RND + f'D={D2}; R="redis-cli -p {P2}"; md5sum -c --quiet /var/tmp/.lab_k2_md5 >/dev/null 2>&1 || exit 1; cp $D/step_sec /tmp/.k2_sec; echo 0.8 > $D/step_sec; '
      '$R del lock:settle >/dev/null; : > $D/steps.log; A=a$r; B=b$r; ')
G2END = 'cp /tmp/.k2_sec $D/step_sec; $R del lock:settle >/dev/null; '
b.nt('정산이 잠금 만료보다 오래 걸리자 다른 서버가 함께 돌았다',
     f'정산 작업 `{D2}/job.sh 토큰` 은 Redis(`redis-cli -p 6602`) 잠금 `lock:settle` 을 토큰으로 1.5초 만료로 잡은 한 서버만 돌고, 끝나면 내 잠금일 때만 풉니다(`unlock.sh`). '
     '평소에는 단계 4개가 1.2초면 끝나는데, DB 가 느린 날은 단계마다 0.8초(`step_sec`)가 걸려 1.5초에 잠금이 풀리고, 다른 서버가 잠금을 잡아 같은 정산을 함께 돌았습니다.\n\n'
     f'- 지금 상태 확인: `cd {D2}; ./job.sh A & sleep 1.7; ./job.sh B; wait; cat steps.log` (A 와 B 의 단계가 섞여 남습니다)\n\n'
     '`job.sh` 를 고쳐 다음을 지키게 하세요. 만료 1.5초는 그대로 둡니다(서버가 죽으면 곧 풀려야 합니다). `unlock.sh` 는 고치지 않습니다.\n\n'
     '- 각 단계를 시작하기 전에, 잠금 값이 **아직 내 토큰이면** 만료를 다시 1.5초로 늘립니다.\n'
     '- 늘리지 못했으면(잠금이 사라졌거나 남의 것) 남은 단계를 하지 않고 `lost lock` 을 찍고 종료 코드 3 으로 끝냅니다. 남의 잠금은 건드리지 않습니다.\n\n'
     '"값 확인과 늘리기" 사이에 잠금이 바뀔 수 없게 Redis 안에서 한 번에 하세요. `unlock.sh` 가 쓰는 `eval` 짧은 스크립트가 같은 모양입니다'
     '(`redis.call(\'pexpire\', 키, 밀리초)` 는 만료를 밀리초로 다시 정하고 1 을 돌려줍니다). '
     '채점은 처음 보는 토큰으로 작업을 돌리면서 작업 중의 남은 만료 시간(`pttl`)을 보고 다른 서버가 잡아 보게 하고, 중간에 잠금을 남이 가져간 경우도 만듭니다.',
     '`unlock.sh` 의 스크립트에서 `del` 을 `pexpire` 로 바꾸고 인자로 1500 을 더 넘기면 "내 것이면 늘리기" 가 됩니다. '
     '`ok=$(redis-cli ... eval ...)` 로 받은 값이 1 이 아니면 잠금을 잃은 것입니다.',
     SOL2, S2,
     [chk('느린 날에도 작업이 끝날 때까지 다른 서버가 잡지 못하고, 끝나면 풀린다',
          G2 + '( timeout 8 $D/job.sh $A > /tmp/.k2_a 2>&1 & echo $! > /tmp/.k2_apid ); sleep 1.9; PT=$($R pttl lock:settle); ob=$(timeout 3 $D/job.sh $B 2>&1); '
          'i=0; while ! grep -q "^done" /tmp/.k2_a && [ $i -lt 40 ]; do sleep 0.1; i=$((i+1)); done; '
          'S=$(grep -c "^$A [1-4]$" $D/steps.log); SB=$(grep -c "^$B " $D/steps.log); L=$($R exists lock:settle); ' + G2END +
          '[ "$ob" = busy ] && [ "$S" = 4 ] && [ "$SB" = 0 ] && grep -q "^done" /tmp/.k2_a && [ "$L" = 0 ] && [ "$PT" -gt 0 ] && [ "$PT" -le 1500 ]'),
      chk('잠금을 잃으면 남은 단계를 하지 않고 멈추며, 남의 잠금은 그대로 둔다',
          G2 + '( timeout 8 $D/job.sh $A > /tmp/.k2_a 2>&1; echo "rc=$?" >> /tmp/.k2_a ) & sleep 1.1; $R set lock:settle z$r px 6000 >/dev/null; '
          'i=0; while ! grep -q "^rc=" /tmp/.k2_a && [ $i -lt 50 ]; do sleep 0.1; i=$((i+1)); done; '
          'S=$(grep -c "^$A " $D/steps.log); V=$($R get lock:settle); T=$($R pttl lock:settle); ' + G2END +
          'grep -q "^lost lock" /tmp/.k2_a && grep -qx "rc=3" /tmp/.k2_a && [ "$S" -le 2 ] && [ "$V" = "z$r" ] && [ "$T" -le 6000 ] && [ "$T" -gt 3000 ]')])

# ---------------------------------------------------------------- 3 시간 초과면 키를 지우지 않고 묻기
D3 = '/srv/lab/k3'
P3 = 6603
PAY3 = '''#!/bin/sh
# 결제사 승인 API 흉내. 사용: pay.sh 주문번호 금액   출력: approved | declined | timeout
# 결과는 /var/lib/pay/next 에 적힌 대로 한 번 쓰인다(approve, decline, timeout_charged = 승인됐는데 응답이 사라짐, timeout_lost = 요청이 닿지 않음).
V=/var/lib/pay; mode=$(head -n 1 $V/next 2>/dev/null); sed -i 1d $V/next 2>/dev/null; mode=${mode:-approve}
echo "$1" >> $V/calls.log
case $mode in
  approve) echo "$1 $2" >> $V/ledger; echo approved ;;
  decline) echo declined ;;
  timeout_charged) echo "$1 $2" >> $V/ledger; sleep 1; echo timeout ;;
  timeout_lost) sleep 1; echo timeout ;;
esac
'''
LOOKUP3 = '''#!/bin/sh
# 결제사 조회 API 흉내(몇 번 불러도 안전). 사용: lookup.sh 주문번호   출력: paid 또는 none
grep -q "^$1 " /var/lib/pay/ledger && echo paid || echo none
'''
ORDER3 = f'''#!/bin/sh
# 결제 요청 API. 앱은 응답을 못 받으면 같은 요청 키로 다시 보낸다. 사용: order.sh 요청키 금액
# 출력: ok 주문번호 | declined | checking(결과 확인 중, 잠시 뒤 같은 키로 다시) | busy(처리 중)
# 요청 키 값: pending:주문번호 (처리 중) | done:주문번호 (결제됨)
D={D3}; R="redis-cli -p {P3}"; K=idem:$1
v=$($R get $K)
case "$v" in
  done:*) echo "ok ${{v#done:}}"; exit 0 ;;
  pending:*) echo busy; exit 0 ;;
esac
n=$($R incr order:seq)
[ "$($R set $K pending:$n nx ex 86400)" = OK ] || {{ echo busy; exit 0; }}
res=$(/srv/lab/k3/pay.sh $n $2)
case $res in
  approved) $R set $K done:$n ex 86400 >/dev/null; echo "ok $n" ;;
  *) $R del $K >/dev/null; echo declined ;;            # 실패하면 키를 지워 다시 시도할 수 있게
esac
'''
S3 = (up('k3', [('pay.sh', PAY3), ('lookup.sh', LOOKUP3), ('order.sh', ORDER3)], redis(P3))
      + f"; rm -rf /var/lib/pay; mkdir -p /var/lib/pay; : > /var/lib/pay/ledger; : > /var/lib/pay/calls.log; : > /var/lib/pay/next; "
      f"md5sum {D3}/pay.sh {D3}/lookup.sh > /var/tmp/.lab_k3_md5")
SOL3 = f'''cd {D3}; echo timeout_charged > /var/lib/pay/next; ./order.sh key1 5000; ./order.sh key1 5000; cat /var/lib/pay/ledger    # 같은 키로 두 번 결제됐다
: > /var/lib/pay/ledger; redis-cli -p {P3} flushall >/dev/null
cat > {D3}/order.sh <<'EOF'
#!/bin/sh
# 결제 요청 API. 앱은 응답을 못 받으면 같은 요청 키로 다시 보낸다. 사용: order.sh 요청키 금액
# 출력: ok 주문번호 | declined | checking(결과 확인 중, 잠시 뒤 같은 키로 다시) | busy(처리 중)
# 요청 키 값: pending:주문번호 (처리 중) | done:주문번호 (결제됨) | unknown:주문번호 (시간 초과로 결과를 모름)
D={D3}; R="redis-cli -p {P3}"; K=idem:$1
v=$($R get $K)
case "$v" in
  done:*) echo "ok ${{v#done:}}"; exit 0 ;;
  pending:*) echo busy; exit 0 ;;
  unknown:*)
    n=${{v#unknown:}}
    if [ "$($D/lookup.sh $n)" = paid ]; then             # 결제사에 먼저 묻는다
      $R set $K done:$n ex 86400 >/dev/null; echo "ok $n"; exit 0
    fi
    # 결제되지 않았으면 같은 주문번호로 다시 결제. 값이 아직 unknown:n 일 때만 pending:n 으로 바꾼다(두 요청이 함께 와도 한쪽만 결제)
    ok=$($R eval "if redis.call('get', KEYS[1]) == ARGV[1] then redis.call('set', KEYS[1], ARGV[2], 'ex', 86400) return 1 else return 0 end" 1 $K unknown:$n pending:$n)
    [ "$ok" = 1 ] || {{ echo busy; exit 0; }} ;;
  *)
    n=$($R incr order:seq)
    [ "$($R set $K pending:$n nx ex 86400)" = OK ] || {{ echo busy; exit 0; }} ;;
esac
res=$($D/pay.sh $n $2)
case $res in
  approved) $R set $K done:$n ex 86400 >/dev/null; echo "ok $n" ;;
  timeout) $R set $K unknown:$n ex 86400 >/dev/null; echo checking ;;   # 결과를 모르니 키를 지우지 않는다
  *) $R del $K >/dev/null; echo declined ;;
esac
EOF
echo timeout_charged > /var/lib/pay/next; ./order.sh key1 5000; ./order.sh key1 5000; cat /var/lib/pay/ledger
printf 'timeout_lost\\napprove\\n' > /var/lib/pay/next; ./order.sh key2 7000; ./order.sh key2 7000; cat /var/lib/pay/ledger

# 시간 초과는 실패가 아니라 결과를 모르는 상태다. 키를 지우면 실제로는 결제됐는데 손님이 다시 눌러 두 번 결제된다
# 키를 지우지 않고 "확인 중" 으로 두고, 같은 키로 다시 오면 결제사 조회 API 로 먼저 묻는다. 결제됐으면 그 결과를, 아니면 같은 주문번호로 다시 결제한다
# 다시 결제하기 전에 키를 unknown 에서 pending 으로 바꾸는 일은 "아직 unknown 일 때만" Redis 안에서 한 번에 한다. 그냥 SET 하면 같은 키로 함께 온 두 요청이 둘 다 결제한다
# 거절처럼 결과가 확실한 실패만 키를 지워 다시 시도하게 한다'''
G3 = (RND + f'D={D3}; R="redis-cli -p {P3}"; V=/var/lib/pay; md5sum -c --quiet /var/tmp/.lab_k3_md5 >/dev/null 2>&1 || exit 1; K=k$r; A=$((1000 + r % 9000)); '
      'l0=$(wc -l < $V/ledger); c0=$(wc -l < $V/calls.log); ')
b.nt('결제가 시간 초과로 끝나자 요청 키를 지워 손님이 두 번 결제됐다',
     f'결제 요청 API `{D3}/order.sh 요청키 금액` 은 요청 키를 먼저 잡고(Redis `redis-cli -p 6603`, `idem:요청키`) 결제사(`pay.sh`)를 부릅니다. '
     '승인이 아니면 키를 지워 손님이 다시 시도할 수 있게 하는데, 오늘은 결제사 호출이 **시간 초과**로 끝났고, 결제사에서는 실제로 결제가 됐습니다. '
     '앱이 같은 키로 다시 보내자 새 결제가 또 나갔습니다. 결제사는 주문번호로 결제 결과를 묻는 조회 API(`lookup.sh 주문번호` → `paid`/`none`)를 줍니다.\n\n'
     '- 흉내 결제사: `/var/lib/pay/next` 에 다음 결과를 한 줄씩 적어 둘 수 있습니다(`approve`, `decline`, `timeout_charged` = 승인됐는데 응답이 사라짐, `timeout_lost` = 요청이 닿지 않음). '
     '실제 결제는 `/var/lib/pay/ledger` 에, 승인 호출은 `/var/lib/pay/calls.log` 에 남습니다.\n'
     f'- 지금 상태 확인: `cd {D3}; echo timeout_charged > /var/lib/pay/next; ./order.sh key1 5000; ./order.sh key1 5000; cat /var/lib/pay/ledger`\n\n'
     '`order.sh` 를 고쳐 다음을 지키게 하세요. 다른 스크립트는 고치지 않습니다.\n\n'
     '- 결제사가 `timeout` 이면 키를 지우지 않고 값을 `unknown:주문번호` 로 바꾸고 `checking` 을 찍습니다.\n'
     '- 같은 키로 다시 왔는데 값이 `unknown:주문번호` 면, 먼저 `lookup.sh 주문번호` 로 묻습니다. `paid` 면 결제사를 다시 부르지 않고 키를 `done:주문번호` 로 바꾸고 `ok 주문번호`, '
     '`none` 이면 키를 `pending:주문번호` 로 바꾸고 **같은 주문번호로** 다시 결제해 결과대로 답합니다. 이때 바꾸기는 **값이 아직 `unknown:주문번호` 일 때만** 하고'
     '(같은 키로 두 요청이 함께 와도 한쪽만 결제하게, 값 확인과 바꾸기를 `eval` 로 Redis 안에서 한 번에), 바꾸지 못했으면 `busy` 를 찍습니다.\n'
     '- 거절(`declined`)은 지금처럼 키를 지우고, 이미 `done` 인 키는 지금처럼 `ok 주문번호` 입니다.\n\n'
     '채점은 처음 보는 요청 키로 네 가지 결과를 차례로 만들어 결제 기록(`ledger`)과 승인 호출 수를 봅니다.',
     '지금 `case "$v" in` 에 `unknown:*)` 갈래를 더하고, 결제 결과를 나누는 아래쪽 `case $res in` 에 `timeout)` 갈래를 더하면 됩니다. '
     '`unknown` 에서 다시 결제할 때는 새 번호를 받지 말고 `${v#unknown:}` 로 꺼낸 주문번호를 그대로 쓰세요.',
     SOL3, S3,
     [chk('승인됐는데 응답이 사라진 결제는 다시 결제하지 않고 조회로 끝낸다',
          G3 + 'echo timeout_charged > $V/next; o1=$(timeout 5 $D/order.sh $K $A); v1=$($R get idem:$K); o2=$(timeout 5 $D/order.sh $K $A); o3=$(timeout 5 $D/order.sh $K $A); '
          'n=${v1#unknown:}; l=$(tail -n +$((l0 + 1)) $V/ledger | wc -l); c=$(tail -n +$((c0 + 1)) $V/calls.log | wc -l); : > $V/next; '
          '[ "$o1" = checking ] && [ "$v1" = "unknown:$n" ] && [ -n "$n" ] && [ "$o2" = "ok $n" ] && [ "$o3" = "ok $n" ] && [ "$l" = 1 ] && [ "$c" = 1 ] && [ "$($R get idem:$K)" = "done:$n" ]'),
      chk('요청이 닿지 않은 결제는 같은 주문번호로 다시 결제한다',
          G3 + 'printf "timeout_lost\\napprove\\n" > $V/next; o1=$(timeout 5 $D/order.sh $K $A); v1=$($R get idem:$K); o2=$(timeout 5 $D/order.sh $K $A); '
          'n=${v1#unknown:}; L=$(tail -n +$((l0 + 1)) $V/ledger); c=$(tail -n +$((c0 + 1)) $V/calls.log | sort -u); : > $V/next; '
          '[ "$o1" = checking ] && [ -n "$n" ] && [ "$o2" = "ok $n" ] && [ "$L" = "$n $A" ] && [ "$c" = "$n" ]'),
      chk('거절된 결제는 지금처럼 키를 지워 다시 시도할 수 있다',
          G3 + 'printf "decline\\napprove\\n" > $V/next; o1=$(timeout 5 $D/order.sh $K $A); e=$($R exists idem:$K); o2=$(timeout 5 $D/order.sh $K $A); : > $V/next; '
          '[ "$o1" = declined ] && [ "$e" = 0 ] && echo "$o2" | grep -q "^ok [0-9][0-9]*$"')])

# ---------------------------------------------------------------- 4 1062 를 "이미 가입" 으로
D4 = '/srv/lab/k4'
SIGNUP4 = '''#!/bin/sh
# 회원 가입 API. 사용: signup.sh 이메일   출력: created(새로 가입) | already(이미 가입된 이메일) | error
e=$(mariadb -N club -e "SELECT COUNT(*) FROM members WHERE email = '$1'")
if [ "$e" != 0 ]; then echo already; exit 0; fi
sleep 0.3                                                # 비밀번호 해시 만들기(흉내)
mariadb club -e "INSERT INTO members (email) VALUES ('$1')" 2>/dev/null
echo created
'''
CLUB4 = ("mariadb -e \"DROP DATABASE IF EXISTS club; CREATE DATABASE club; USE club; "
         "CREATE TABLE members (id INT AUTO_INCREMENT PRIMARY KEY, email VARCHAR(100) NOT NULL, UNIQUE KEY uq_email (email)) ENGINE=InnoDB; "
         "INSERT INTO members (email) VALUES ('mina@example.com'), ('jun@example.com');\"")
S4 = DBUP + '; ' + CLUB4 + '; ' + up('k4', [('signup.sh', SIGNUP4)])
SOL4 = f'''cd {D4}; for i in 1 2 3; do ./signup.sh ari@example.com & done; wait; mariadb club -e "SELECT * FROM members"   # created 가 세 번인데 행은 하나
cat > {D4}/signup.sh <<'EOF'
#!/bin/sh
# 회원 가입 API. 사용: signup.sh 이메일   출력: created(새로 가입) | already(이미 가입된 이메일) | error
sleep 0.3                                                # 비밀번호 해시 만들기(흉내)
err=$(mariadb club -e "INSERT INTO members (email) VALUES ('$1')" 2>&1) && {{ echo created; exit 0; }}
case "$err" in
  *"ERROR 1062"*) echo already ;;                        # 유일 인덱스가 막은 두 번째 가입
  *) echo error ;;
esac
EOF
for i in 1 2 3; do ./signup.sh bo@example.com & done; wait; ./signup.sh mina@example.com; mariadb club -e "SELECT * FROM members"

# 먼저 SELECT 로 보고 INSERT 하면, 동시에 온 요청들이 모두 "없음" 을 보고 INSERT 해서 사이의 틈을 막을 수 없다
# 유일 인덱스는 DB 가 넣는 순간 검사하므로 두 번째 INSERT 가 1062(Duplicate entry)로 거절된다. 앱은 이 오류를 "이미 가입" 으로 바꿔 답한다
# 넣기가 실패했는데 created 라고 답하면, 손님은 가입된 줄 알지만 비밀번호가 다른 첫 요청의 것으로 남는다'''
G4 = RND + f'D={D4}; E=s$r@example.com; '
b.nt('가입 버튼을 동시에 누른 세 요청이 모두 "가입됐습니다" 를 받았다',
     f'회원 가입 API `{D4}/signup.sh 이메일` 은 같은 이메일이 있는지 `SELECT` 로 보고 없으면 넣습니다(DB `club`, 표 `members`, `email` 에 유일 인덱스 `uq_email` 이 이미 있음). '
     '가입 버튼을 빠르게 여러 번 누르면 요청들이 모두 "없음" 을 보고 넣기를 시도합니다. 유일 인덱스 덕에 행은 하나만 생기지만, 스크립트는 넣기가 실패해도 `created` 라고 답합니다.\n\n'
     f'- 지금 상태 확인: `cd {D4}; for i in 1 2 3; do ./signup.sh ari@example.com & done; wait; mariadb club -e "SELECT * FROM members"`\n\n'
     '`signup.sh` 를 고쳐 다음을 지키게 하세요.\n\n'
     '- 먼저 `SELECT` 로 보지 않고 바로 넣습니다. 넣기가 성공하면 `created`, 유일 인덱스에 걸려 거절되면(오류 1062) `already`, 그 밖의 오류면 `error` 를 찍습니다.\n'
     '- 동시에 같은 이메일로 여러 번 불러도 `created` 는 딱 한 번입니다.\n\n'
     '`mariadb` 는 실패하면 종료 코드가 0 이 아니고, 오류 글(`ERROR 1062 (23000) ... Duplicate entry ...`)을 표준 오류로 냅니다. '
     '채점은 처음 보는 이메일로 동시에 여러 번 부르고, 이미 있는 이메일과 DB 가 넣기를 거절하는 다른 오류도 만들어 봅니다.',
     '`err=$(mariadb ... 2>&1)` 처럼 오류 글까지 받아 두면, 실패했을 때 `case "$err" in *"ERROR 1062"*) ... ;; esac` 로 어떤 오류인지 나눌 수 있습니다. '
     '`명령 && { 성공 처리; exit 0; }` 꼴로 성공한 경우를 먼저 끝내면 아래에는 실패한 경우만 남습니다.',
     SOL4, S4,
     [chk('동시에 누른 같은 이메일은 하나만 created, 나머지는 already',
          G4 + 'for i in 1 2 3 4 5 6; do ( timeout 6 $D/signup.sh $E > /tmp/.k4_$i 2>&1 & ); done; '
          'i=0; while [ "$(cat /tmp/.k4_[1-6] 2>/dev/null | wc -l)" -lt 6 ] && [ $i -lt 60 ]; do sleep 0.1; i=$((i+1)); done; '
          'c=$(cat /tmp/.k4_[1-6] | grep -cx created); a=$(cat /tmp/.k4_[1-6] | grep -cx already); rows=$(mariadb -N club -e "SELECT COUNT(*) FROM members WHERE email = \'$E\'"); '
          'o=$(timeout 5 $D/signup.sh mina@example.com); rm -f /tmp/.k4_[1-6]; mariadb club -e "DELETE FROM members WHERE email = \'$E\'"; '
          '[ "$c" = 1 ] && [ "$a" = 5 ] && [ "$rows" = 1 ] && [ "$o" = already ]'),
      chk('다른 오류는 already 로 숨기지 않는다',
          G4 + 'L=$(printf "x%.0s" $(seq 1 120))@example.com; o1=$(timeout 5 $D/signup.sh $L); o2=$(timeout 5 $D/signup.sh $E); '
          'mariadb club -e "DELETE FROM members WHERE email = \'$E\'"; [ "$o1" = error ] && [ "$o2" = created ]')])

# ---------------------------------------------------------------- 퀴즈
b.choice('작업 중 잠금은 얼마나 자주 늘릴까',
         '2번 실습처럼 만료 1.5초짜리 잠금을 작업 중에 늘립니다. 단계 하나가 길게는 0.8초 걸리고, Redis 에 묻는 데도 가끔 수십 ms 가 걸립니다. 언제 늘리는 것이 맞을까요?',
         '늘리기 요청이 조금 늦게 닿아도 그 전에 잠금이 풀리면 안 됩니다.',
         ['만료보다 넉넉히 짧은 간격마다 늘린다',
          '만료와 같은 간격마다 늘려 요청을 줄인다',
          '작업이 다 끝난 뒤에 한 번만 늘린다',
          '만료보다 긴 간격마다 늘리고 만료를 믿는다'], 0,
         '늘리기는 잠금이 풀리기 전에 닿아야 하므로, 단계 시간과 Redis 지연이 겹쳐도 여유가 남게 만료보다 넉넉히 짧은 간격으로 늘립니다'
         '(2번 실습은 단계(길게는 0.8초)마다 늘려 1.5초 만료 안에 닿게 했습니다). '
         '만료와 같은 간격이면 조금만 늦어도 그 사이 풀리고, 만료보다 긴 간격이면 매번 풀린 뒤에 늘리려 하며(이미 남이 잡았을 수 있음), 끝난 뒤 한 번은 작업 중 만료를 막지 못합니다.')
b.fill('내 잠금이면 만료 늘리기',
       '2번 실습처럼 `lock:settle` 의 값이 내 토큰(`ARGV[1]`)일 때만 만료를 1500 밀리초(`ARGV[2]`)로 다시 정하려 합니다. 빈칸에 들어갈 Redis 명령을 고르세요.',
       '만료를 밀리초로 정하는 명령입니다. 값은 바꾸지 않습니다.',
       "redis-cli -p 6602 eval \"if redis.call('get', KEYS[1]) == ARGV[1] then return redis.call('{0}', KEYS[1], ARGV[2]) else return 0 end\" 1 lock:settle a7 1500",
       ['pexpire', 'expire', 'del', 'set'], [0],
       '`pexpire 키 밀리초` 는 값은 그대로 두고 만료만 밀리초 단위로 다시 정해, 잠금이 1.5초 더 살아 있게 합니다. '
       '`expire` 는 초 단위라 1500 이면 25분이 되어 서버가 죽었을 때 잠금이 너무 오래 남고, `del` 은 잠금을 풀어 버리며, `set` 은 값(토큰)을 1500 으로 바꿔 내 잠금을 잃습니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import plain
plain(b, {
    1: '''cd /srv/lab/k1; ./worker.sh m1001 o77 u42 confirm; ./worker.sh m1001 o77 u42 confirm; cat /var/lib/sms/sent.log    # 같은 메시지를 다시 받자 문자가 두 번 갔다

# 메시지 ID 를 Idempotency-Key 헤더로 함께 보낸다. 문자 서비스가 같은 키의 요청을 한 번만 보낸다
```edit /srv/lab/k1/worker.sh
 # 브로커는 이 스크립트가 끝난 뒤 확인 응답(ack)을 보내고, 그 전에 소비자가 죽으면 같은 메시지(같은 메시지ID)를 다시 준다.
-curl -s -X POST --data-urlencode "to=$3" --data-urlencode "text=order $2 $4" http://127.0.0.1:8601/sms
+curl -s -X POST -H "Idempotency-Key: $1" --data-urlencode "to=$3" --data-urlencode "text=order $2 $4" http://127.0.0.1:8601/sms
```

: > /var/lib/sms/sent.log
cd /srv/lab/k1 && ./worker.sh m1002 o78 u42 confirm; ./worker.sh m1002 o78 u42 confirm; ./worker.sh m1003 o78 u42 ship; cat /var/lib/sms/sent.log

# 브로커의 "정확히 한 번" 은 브로커 안(또는 같은 트랜잭션에 묶인 저장소)까지다. 문자를 보낸 뒤 ack 전에 죽으면 다시 받아 또 보낸다
# 문자는 보낸 뒤 취소할 수 없는 바깥 부작용이라, 사업자가 같은 요청을 알아보게 메시지마다 같은 요청 키를 보낸다(다시 받아도 메시지 ID 는 같다)
# 주문번호를 키로 쓰면 같은 주문의 다른 문자(배송 시작)까지 막힌다. 부를 때마다 새로 만든 무작위 키는 다시 받은 메시지를 알아보지 못한다''',
    2: '''cd /srv/lab/k2; cat step_sec
cd /srv/lab/k2; ./job.sh A & sleep 1.7; ./job.sh B; wait; cat steps.log     # 1.5초에 A 의 잠금이 풀려 B 가 함께 돈다
cd /srv/lab/k2 && : > steps.log

# 단계를 시작하기 전마다, 잠금 값이 아직 내 것($T)이면 만료를 다시 1.5초로 늘린다. 내 것이 아니면 남은 단계를 하지 않는다
```edit /srv/lab/k2/job.sh
 for step in 1 2 3 4; do
+  ok=$($R eval "if redis.call('get', KEYS[1]) == ARGV[1] then return redis.call('pexpire', KEYS[1], ARGV[2]) else return 0 end" 1 lock:settle $T 1500)
+  [ "$ok" = 1 ] || { echo "lost lock"; exit 3; }   # 잠금을 잃었으면 남은 단계를 하지 않는다
   sleep $(cat $D/step_sec)                       # 한 단계 일하기(흉내)
```

cd /srv/lab/k2; ./job.sh A & sleep 1.7; ./job.sh B; wait; cat steps.log
cd /srv/lab/k2; : > steps.log; ./job.sh A & sleep 1; redis-cli -p 6602 set lock:settle Z px 5000; wait; cat steps.log; redis-cli -p 6602 get lock:settle

# 작업이 만료보다 길어질 수 있으면 작업 중에 잠금을 늘린다. 늘리기 전에 값이 내 토큰인지 Redis 안에서 함께 봐야 남의 잠금을 늘리지 않는다
# 늘리기가 실패하면 이미 다른 서버가 잡았을 수 있으니, 남은 일을 하지 않고 곧바로 멈춘다
# 만료를 아주 길게 잡으면 서버가 죽었을 때 잠금이 오래 남고, 만료 없는 잠금은 영영 남는다''',
    4: '''cd /srv/lab/k4; for i in 1 2 3; do ./signup.sh ari@example.com & done; wait; mariadb club -e "SELECT * FROM members"   # created 가 세 번인데 행은 하나

# 먼저 조회하지 말고 바로 INSERT 하고, 그 결과로 답을 정한다. 1062 는 유일 인덱스가 겹치는 값을 막았다는 오류 번호다
```edit /srv/lab/k4/signup.sh
 # 회원 가입 API. 사용: signup.sh 이메일   출력: created(새로 가입) | already(이미 가입된 이메일) | error
-e=$(mariadb -N club -e "SELECT COUNT(*) FROM members WHERE email = '$1'")
-if [ "$e" != 0 ]; then echo already; exit 0; fi
 sleep 0.3                                                # 비밀번호 해시 만들기(흉내)
-mariadb club -e "INSERT INTO members (email) VALUES ('$1')" 2>/dev/null
-echo created
+err=$(mariadb club -e "INSERT INTO members (email) VALUES ('$1')" 2>&1) && { echo created; exit 0; }
+case "$err" in
+  *"ERROR 1062"*) echo already ;;                        # 유일 인덱스가 막은 두 번째 가입
+  *) echo error ;;
+esac
```

cd /srv/lab/k4; for i in 1 2 3; do ./signup.sh bo@example.com & done; wait; ./signup.sh mina@example.com; mariadb club -e "SELECT * FROM members"

# 먼저 SELECT 로 보고 INSERT 하면, 동시에 온 요청들이 모두 "없음" 을 보고 INSERT 해서 사이의 틈을 막을 수 없다
# 유일 인덱스는 DB 가 넣는 순간 검사하므로 두 번째 INSERT 가 1062(Duplicate entry)로 거절된다. 앱은 이 오류를 "이미 가입" 으로 바꿔 답한다
# 넣기가 실패했는데 created 라고 답하면, 손님은 가입된 줄 알지만 비밀번호가 다른 첫 요청의 것으로 남는다'''
})

# 뼈대에서 핵심 줄만 채우기 (skel_sol.py)
from skel_sol import skel
skel(b, {
    3: dict(file='/srv/lab/k3/order.sh', runs=['cd /srv/lab/k3; redis-cli -p 6603 del idem:key1 idem:key2 >/dev/null; : > /var/lib/pay/ledger; echo timeout_charged > /var/lib/pay/next; ./order.sh key1 5000; ./order.sh key1 5000; cat /var/lib/pay/ledger    # 결제는 한 줄', "cd /srv/lab/k3; redis-cli -p 6603 del idem:key2 >/dev/null; printf 'timeout_lost\\napprove\\n' > /var/lib/pay/next; ./order.sh key2 7000; ./order.sh key2 7000; cat /var/lib/pay/ledger"], hint='새 갈래는 바로 위의 `approved)` 줄과 같은 모양입니다: `결과) 할 일; echo 답 ;;`. 키 값을 바꾸는 명령은 `$R set $K done:$n ex 86400 >/dev/null` 처럼 씁니다. `unknown` 에서 다시 결제할 때는 새 번호를 받지 않고 `${v#unknown:}` 로 꺼낸 주문번호를 그대로 씁니다(이미 적혀 있습니다).', code=r'''
#!/bin/sh
# 결제 요청 API. 앱은 응답을 못 받으면 같은 요청 키로 다시 보낸다. 사용: order.sh 요청키 금액
# 출력: ok 주문번호 | declined | checking(결과 확인 중, 잠시 뒤 같은 키로 다시) | busy(처리 중)
# 요청 키 값: pending:주문번호 (처리 중) | done:주문번호 (결제됨) | unknown:주문번호 (시간 초과로 결과를 모름)
D=/srv/lab/k3; R="redis-cli -p 6603"; K=idem:$1
v=$($R get $K)
case "$v" in
  done:*) echo "ok ${v#done:}"; exit 0 ;;
  pending:*) echo busy; exit 0 ;;
  unknown:*)
    n=${v#unknown:}                                     # 지난번에 쓴 주문번호
    #[ $D/lookup.sh $n 이 paid 면 키를 done:$n 으로 바꾸고(ex 86400) "ok 주문번호" 를 찍고 끝낸다
    #> 결과를 모르면 다시 결제하기 전에 결제사에 먼저 묻는다
    if [ "$($D/lookup.sh $n)" = paid ]; then $R set $K done:$n ex 86400 >/dev/null; echo "ok $n"; exit 0; fi
    #]
    # 결제되지 않았다. 값이 아직 unknown:n 일 때만 pending:n 으로 바꾼다(확인과 바꾸기를 Redis 안에서 한 번에). 바꿨으면 1
    ok=$($R eval "if redis.call('get', KEYS[1]) == ARGV[1] then redis.call('set', KEYS[1], ARGV[2], 'ex', 86400) return 1 else return 0 end" 1 $K unknown:$n pending:$n)
    #[ ok 가 1 이 아니면 busy 를 찍고 끝낸다
    #> 같은 키로 함께 온 다른 요청이 먼저 바꾼 것이다. 결제는 그쪽이 한다
    [ "$ok" = 1 ] || { echo busy; exit 0; }
    #]
    ;;
  *)
    n=$($R incr order:seq)
    [ "$($R set $K pending:$n nx ex 86400)" = OK ] || { echo busy; exit 0; }
    ;;
esac
res=$($D/pay.sh $n $2)
case $res in
  approved) $R set $K done:$n ex 86400 >/dev/null; echo "ok $n" ;;
  #[ timeout 갈래를 더한다. 키를 지우지 않고 값을 unknown:$n 으로 바꾸고(ex 86400) checking 을 찍는다
  #> 시간 초과는 실패가 아니라 "모름" 이다. 키를 지우면 다음 요청이 새 결제를 낸다
  timeout) $R set $K unknown:$n ex 86400 >/dev/null; echo checking ;;
  #]
  *) $R del $K >/dev/null; echo declined ;;            # 실패하면 키를 지워 다시 시도할 수 있게
esac
'''),
})

if __name__ == '__main__':
    preview(b)
