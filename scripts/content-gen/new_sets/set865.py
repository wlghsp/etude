import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 865: 트래픽 급증과 요청 한도 첫 실습 (시스템 설계 새 단원 87, 2026-12-02 사용자 요청 "가장 자주 부딪히는 문제 순서로", "쉬운거부터 해도 좋습니다").
# 범위: docs/specs/spec_system_design_category.md "단원 추가 (2026-12-02)" 2번 행. 쉬운 실습 규칙(26회차): 과제 하나에 개념 하나, 첫 문장이 할 일, 힌트가 명령을 짚음, 풀이 1~3줄.
# 소재(공개 API, 보고서 만들기, 로그인)는 사용자가 정하지 않아 추정으로 골랐다.
# 비교한 세트:
#  - 785(서버마다 따로 센 한도가 5배로 새는 문제, Retry-After 헤더 이름 빈칸): 공유 카운터와 헤더 이름은 다시 묻지 않는다. 여기서는 한도 자체(창, 동시 처리 수, 실패 횟수)를 직접 만든다.
#  - 787:9(한도 확인용 Redis 가 죽었을 때 열기/닫기)·788(처리자 풀 분리): 2번의 동시 처리 한도는 풀을 나누는 것이 아니라 한 API 의 동시 실행 수를 세어 넘치면 바로 거절하는 것이다.
#  - 862(중복 처리 실습, 같은 Redis 명령 SET NX 등): INCR·DECR·EXPIRE 를 셈에 쓰는 점이 다르다.
# 새 각도: 1 사용자별 5초에 5번 2 동시에 3개까지만 처리하고 넘치면 바로 거절 3 로그인 실패 5번이면 10분 잠금
# 학습자는 root (etude-linux). 경로는 모두 절대 경로. 채점은 동시에·연달아 보낸 요청의 응답과 걸린 시간으로 판단한다.

def put(path, text):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"

PORT = 6388
RC = f'redis-cli -p {PORT}'

def up(t, files):
    D = f'/srv/lab/{t}'
    return (f"{RC} shutdown nosave >/dev/null 2>&1; sleep 0.3; rm -rf {D}; mkdir -p {D}; "
            f"redis-server --port {PORT} --bind 127.0.0.1 --save '' --appendonly no --dir /tmp --daemonize yes >/dev/null; "
            f"i=0; while ! {RC} ping >/dev/null 2>&1 && [ $i -lt 100 ]; do sleep 0.1; i=$((i+1)); done; "
            + '; '.join(put(f'{D}/{n}', x) for n, x in files)
            + '; chmod +x ' + ' '.join(f'{D}/{n}' for n, _ in files))

def ms():
    return '$(($(date +%s%N)/1000000))'

b = SetBuilder(865, '요청 한도 첫 실습: 사용자별 5초에 5번, 동시에 3개까지, 로그인 실패 5번이면 잠금',
               '공개 API 를 한 사용자가 쉬지 않고 부르거나, 느린 보고서 요청이 한꺼번에 몰리거나, 누군가 비밀번호를 계속 바꿔 넣는 상황을 직접 겪습니다. '
               'Redis 의 `INCR`·`DECR`·`EXPIRE` 한두 줄로 한도를 만들고, 한도마다 무엇을 세는지(시간 창 안의 요청 수, 지금 처리 중인 수, 실패 횟수) 확인합니다.',
               'linux', '시스템 설계', 87, 829, '🚦',
               [{"title": "Redis INCR 명령 (속도 제한 패턴)", "url": "https://redis.io/docs/latest/commands/incr/"},
                {"title": "Redis EXPIRE 명령", "url": "https://redis.io/docs/latest/commands/expire/"},
                {"title": "RFC 6585: 429 Too Many Requests", "url": "https://www.rfc-editor.org/rfc/rfc6585.html#section-4"}], 865)
b.use_case = '한 사용자나 봇이 API 를 너무 많이 부르거나 느린 요청이 몰릴 때, 사용자별·동시 처리·실패 횟수 한도를 직접 걸 수 있어요.'

# ---------------------------------------------------------------- 1 사용자별 고정 창
API1 = ("#!/bin/sh\n# 공개 API. 사용: api.sh 사용자\n"
        "D=/srv/lab/l1\n"
        f"R=\"{RC}\"\n"
        "echo \"200 $1 의 날씨: 맑음\"\n")
S1 = up('l1', [('api.sh', API1)])
# 5초 창의 앞쪽(0~2초)에서 시작해, 고정 창·첫 요청부터 세는 창 어느 쪽이든 한 창 안에서 끝나게 한다
ALIGN = 'while [ $(( $(date +%s) % 5 )) -gt 2 ]; do sleep 0.2; done; '
SEVEN = ALIGN + 'u=u$(date +%N); ok=0; for i in 1 2 3 4 5 6 7; do /srv/lab/l1/api.sh $u | grep -q "^200 " && ok=$((ok+1)); done; '
b.nt('한 사용자가 API 를 쉬지 않고 부른다',
     '`/srv/lab/l1/api.sh` 를 고쳐서 **사용자마다 5초에 5번까지만** 답하고, 넘으면 `429` 로 시작하는 줄을 출력하고 실패(0 이 아닌 종료 코드)로 끝나게 하세요. 다른 사용자는 서로 영향을 받지 않아야 하고, 5초가 지나면 다시 부를 수 있어야 합니다.\n\n'
     f'- Redis 는 `{RC}` 로 씁니다.\n'
     '- 지금 상태 확인: `for i in $(seq 1 8); do /srv/lab/l1/api.sh mina; done` 가 여덟 번 모두 답합니다.\n'
     '- 채점은 한 사용자로 일곱 번을 연달아 부르고, 다른 사용자와 5초 뒤를 봅니다.',
     '`INCR 키` 는 키의 숫자를 1 올리고 올린 값을 돌려줍니다(키가 없으면 1). 처음 올렸을 때(값이 1)만 `EXPIRE 키 5` 로 5초 뒤 사라지게 하면 "5초 창" 이 됩니다. '
     '`echo "200 ...` 줄 앞에 `n=$($R incr "rl:$1"); [ "$n" = 1 ] && $R expire "rl:$1" 5 >/dev/null; [ "$n" -gt 5 ] && { echo "429 too many requests"; exit 1; }` 를 넣어 보세요.',
     "sed -i '/^echo \"200/i n=$($R incr \"rl:$1\"); [ \"$n\" = 1 ] \\&\\& $R expire \"rl:$1\" 5 >/dev/null; [ \"$n\" -gt 5 ] \\&\\& { echo \"429 too many requests\"; exit 1; }' /srv/lab/l1/api.sh\n"
     "for i in $(seq 1 8); do /srv/lab/l1/api.sh mina; done\n\n"
     "# 사용자마다 따로 세니 한 사람이 몰아 불러도 다른 사람은 그대로 쓴다. 이 방식(고정 창)은 창이 바뀌는 순간 앞뒤로 몰아 부르면 짧은 시간에 한도의 두 배까지 지나갈 수 있다",
     S1, [chk('한 사용자는 5초에 5번까지만 답을 받는다', SEVEN + '[ $ok -eq 5 ]'),
          chk('넘은 요청은 429 를 받고 실패로 끝난다', SEVEN + 'out=$(/srv/lab/l1/api.sh $u); r=$?; [ $r -ne 0 ] && echo "$out" | grep -q "^429"'),
          chk('다른 사용자는 영향을 받지 않는다', SEVEN + '/srv/lab/l1/api.sh v$(date +%N) | grep -q "^200 "'),
          chk('5초가 지나면 다시 부를 수 있다', SEVEN + 'sleep 6; /srv/lab/l1/api.sh $u | grep -q "^200 "')])

# ---------------------------------------------------------------- 2 동시 처리 한도
REPORT2 = ("#!/bin/sh\n# 보고서 만들기: 한 번에 1초씩 CPU 를 많이 쓴다. 사용: report.sh 사용자\n"
           "D=/srv/lab/l2\n"
           f"R=\"{RC}\"\n"
           "sleep 1                            # 보고서 계산\n"
           "echo \"200 $1 의 보고서\"\n")
S2 = up('l2', [('report.sh', REPORT2)])
SIX = ('o=/tmp/.r_$$; s=' + ms() + '; for i in 1 2 3 4 5 6; do ( a=' + ms() + '; /srv/lab/l2/report.sh u$i > $o.$i; echo $? $((' + ms() + ' - a)) >> $o.$i ) & done; wait; '
       'ok=$(grep -l "^200 " $o.? | wc -l); rej=$(grep -l "^503" $o.? | wc -l); slowrej=0; '
       'for f in $o.?; do grep -q "^503" $f && [ $(tail -n 1 $f | cut -d" " -f2) -gt 500 ] && slowrej=1; done; rm -f $o.?; ')
b.nt('보고서 요청이 한꺼번에 몰려 서버가 멈춘다',
     '`/srv/lab/l2/report.sh` 를 고쳐서 **동시에 3개까지만 처리하고, 4번째부터는 기다리지 말고 바로 `503` 으로 시작하는 줄을 출력하고 실패로** 끝나게 하세요. 처리가 끝나면 그 자리는 다시 비어야 합니다.\n\n'
     f'- 보고서 하나는 1초 걸립니다. Redis 는 `{RC}` 로 씁니다.\n'
     '- 지금 상태 확인: `for i in $(seq 1 6); do /srv/lab/l2/report.sh u$i & done; wait` 가 여섯 개를 모두 동시에 처리합니다.\n'
     '- 채점은 여섯 요청을 동시에 보낸 뒤, 끝나고 나서 다시 보냅니다.',
     '지금 처리 중인 수를 세면 됩니다. 시작할 때 `INCR`, 끝날 때 `DECR` 하고, `INCR` 한 값이 3 보다 크면 바로 `DECR` 하고 거절합니다. '
     '`sleep 1` 줄 앞에 `n=$($R incr inflight); [ "$n" -gt 3 ] && { $R decr inflight >/dev/null; echo "503 busy"; exit 1; }` 를, `echo "200 ...` 줄 앞에 `$R decr inflight >/dev/null` 을 넣어 보세요.',
     "sed -i '/^sleep 1/i n=$($R incr inflight); [ \"$n\" -gt 3 ] \\&\\& { $R decr inflight >/dev/null; echo \"503 busy\"; exit 1; }' /srv/lab/l2/report.sh\n"
     "sed -i '/^echo \"200/i $R decr inflight >/dev/null' /srv/lab/l2/report.sh\n"
     "for i in $(seq 1 6); do /srv/lab/l2/report.sh u$i & done; wait\n\n"
     "# 초당 몇 번이 아니라 '지금 몇 개 처리 중인가' 를 센다. 요청 하나가 오래 걸리면 초당 한도로는 처리자가 바닥나는 것을 막지 못한다. 실제로는 처리 중 죽어도 자리가 돌아오게 만료나 정리 장치를 함께 둔다",
     S2, [chk('동시 여섯 요청 가운데 셋만 처리되고 셋은 바로 거절된다', f'{RC} del inflight >/dev/null; {SIX}[ $ok -eq 3 ] && [ $rej -eq 3 ] && [ $slowrej -eq 0 ]'),
          chk('끝나면 자리가 비어 다시 셋을 처리한다', f'{RC} del inflight >/dev/null; {SIX}{SIX}[ $ok -eq 3 ] && [ $rej -eq 3 ]')])

# ---------------------------------------------------------------- 3 로그인 실패 한도
LOGIN3 = ("#!/bin/sh\n# 로그인. 사용: login.sh 사용자 비밀번호 (모든 사용자의 비밀번호는 open-sesame 로 흉내 낸다)\n"
          "D=/srv/lab/l3\n"
          f"R=\"{RC}\"\n"
          "if [ \"$2\" != open-sesame ]; then\n"
          "  echo \"401 비밀번호가 틀렸습니다\"; exit 1\n"
          "fi\n"
          "echo \"200 $1 로그인\"\n")
S3 = up('l3', [('login.sh', LOGIN3)])
FAIL5 = 'u=u$(date +%N); for i in 1 2 3 4 5; do /srv/lab/l3/login.sh $u wrong$i >/dev/null; done; '
b.nt('누군가 한 계정의 비밀번호를 쉬지 않고 바꿔 넣는다',
     '`/srv/lab/l3/login.sh` 를 고쳐서 **한 계정에 비밀번호가 5번 틀리면 10분(600초) 동안 그 계정을 잠그게** 하세요. 잠긴 동안에는 맞는 비밀번호여도 `423` 으로 시작하는 줄을 출력하고 실패로 끝나야 합니다. 틀린 횟수가 5번이 안 되면 맞는 비밀번호로 로그인돼야 하고, 다른 계정은 영향을 받지 않아야 합니다.\n\n'
     f'- 틀린 횟수는 Redis 의 `fail:사용자` 키에 셉니다(채점이 이 키의 만료를 봅니다). Redis 는 `{RC}` 로 씁니다.\n'
     '- 지금 상태 확인: `for i in $(seq 1 7); do /srv/lab/l3/login.sh mina x$i; done; /srv/lab/l3/login.sh mina open-sesame` 이 마지막에 로그인됩니다.',
     '비밀번호를 보기 **전에** 잠겼는지 봐야 합니다. `if` 줄 앞에 `[ "$($R get "fail:$1")" -ge 5 ] 2>/dev/null && { echo "423 잠긴 계정"; exit 1; }` 를 넣고, '
     '틀렸을 때 `echo "401 ...` 앞에 `$R incr "fail:$1" >/dev/null; $R expire "fail:$1" 600 >/dev/null;` 를 넣어 보세요.',
     "sed -i '/^if \\[/i [ \"$($R get \"fail:$1\")\" -ge 5 ] 2>/dev/null \\&\\& { echo \"423 잠긴 계정\"; exit 1; }' /srv/lab/l3/login.sh\n"
     "sed -i 's#^  echo \"401#  $R incr \"fail:$1\" >/dev/null; $R expire \"fail:$1\" 600 >/dev/null; echo \"401#' /srv/lab/l3/login.sh\n"
     "for i in $(seq 1 7); do /srv/lab/l3/login.sh mina x$i; done; /srv/lab/l3/login.sh mina open-sesame\n\n"
     "# 계정마다 실패만 세어 잠그면 비밀번호 맞히기가 사실상 막힌다. 다만 남이 일부러 틀려서 내 계정을 잠글 수 있어, 실제로는 IP 기준 한도와 추가 확인(보안 문자 등)을 함께 쓴다",
     S3, [chk('5번 틀리면 맞는 비밀번호도 423 으로 막힌다', FAIL5 + 'out=$(/srv/lab/l3/login.sh $u open-sesame); r=$?; [ $r -ne 0 ] && echo "$out" | grep -q "^423"'),
          chk('4번까지 틀린 것은 맞는 비밀번호로 로그인된다', 'u=u$(date +%N); for i in 1 2 3 4; do /srv/lab/l3/login.sh $u wrong$i >/dev/null; done; /srv/lab/l3/login.sh $u open-sesame | grep -q "^200 "'),
          chk('다른 계정은 영향을 받지 않는다', FAIL5 + '/srv/lab/l3/login.sh v$(date +%N) open-sesame | grep -q "^200 "'),
          chk('잠금은 10분 뒤 풀리게 만료가 있다', FAIL5 + f't=$({RC} ttl fail:$u); [ "$t" -gt 500 ] 2>/dev/null && [ "$t" -le 600 ]')])

# 4
b.choice('5초에 5번인데 어떤 사용자는 1초 안에 10번 답을 받았다',
         '1번 실습처럼 "사용자마다 5초 창에 5번" 을 시계 기준 창(0~4초, 5~9초, …)으로 셉니다. 한 사용자가 4.9초에 5번, 5.0초에 5번을 불러 0.1초 사이에 10번 답을 받았습니다. 이런 짧은 몰림까지 막아야 한다면?',
         '창이 바뀌는 순간 카운터가 0 으로 돌아갑니다.',
         ['최근 5초 동안의 요청을 세는 미끄러지는 창으로 바꾼다', '창을 5초에서 50초로 늘리고, 한도도 그만큼 50번으로 늘린다', '한도를 5번에서 3번으로 줄인다', '창이 바뀌는 순간에는 모든 요청을 거절한다'], 0,
         '시계 기준 창은 창의 끝과 다음 창의 시작에 몰아 부르면 짧은 시간에 한도의 두 배가 지나갑니다. "지금부터 거꾸로 5초" 를 세는 미끄러지는 창(요청 시각을 모아 두거나, 두 창을 비율로 섞는 방식)은 어느 순간을 잡아도 5초에 5번을 넘지 않습니다. '
         '창을 늘리면 경계 몰림이 더 커지고(50번씩 두 번), 한도를 줄이면 평소 사용자도 막히며, 경계에서 모두 거절하면 정상 요청이 이유 없이 실패합니다.')
# 5
b.fill('지금 처리 중인 수 줄이기', '2번 실습에서 보고서 하나를 끝낼 때, 처리 중인 수를 하나 줄입니다. 빈칸을 채우세요.', '늘리기(INCR)의 반대입니다.',
       f'{RC} {{0}} inflight', ['decr', 'incr', 'expire', 'del'], [0],
       '`DECR` 은 숫자를 1 줄입니다. `INCR` 은 늘리고, `EXPIRE` 는 만료를 걸고, `DEL` 은 키를 통째로 지워 다른 요청이 처리 중이어도 0 으로 만들어 버립니다(그러면 동시에 3개보다 많이 들어옵니다).')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import plain
plain(b, {
    1: '''# 사용자마다 부른 횟수를 세고, 첫 번째일 때 5초 만료를 건다. 5번을 넘으면 429 로 거절한다
```edit /srv/lab/l1/api.sh
 R="redis-cli -p 6388"
+n=$($R incr "rl:$1"); [ "$n" = 1 ] && $R expire "rl:$1" 5 >/dev/null; [ "$n" -gt 5 ] && { echo "429 too many requests"; exit 1; }
 echo "200 $1 의 날씨: 맑음"
```

for i in $(seq 1 8); do /srv/lab/l1/api.sh mina; done

# 사용자마다 따로 세니 한 사람이 몰아 불러도 다른 사람은 그대로 쓴다. 이 방식(고정 창)은 창이 바뀌는 순간 앞뒤로 몰아 부르면 짧은 시간에 한도의 두 배까지 지나갈 수 있다''',
    2: '''# 시작할 때 inflight 를 1 올리고 끝날 때 1 내린다. 올린 값이 3을 넘으면 도로 내리고 503 으로 거절한다
```edit /srv/lab/l2/report.sh
 R="redis-cli -p 6388"
+n=$($R incr inflight); [ "$n" -gt 3 ] && { $R decr inflight >/dev/null; echo "503 busy"; exit 1; }
 sleep 1                            # 보고서 계산
+$R decr inflight >/dev/null
 echo "200 $1 의 보고서"
```

for i in $(seq 1 6); do /srv/lab/l2/report.sh u$i & done; wait

# 초당 몇 번이 아니라 '지금 몇 개 처리 중인가' 를 센다. 요청 하나가 오래 걸리면 초당 한도로는 처리자가 바닥나는 것을 막지 못한다. 실제로는 처리 중 죽어도 자리가 돌아오게 만료나 정리 장치를 함께 둔다''',
    3: '''# 틀릴 때마다 횟수를 세고(10분 만료), 5번 이상이면 비밀번호를 보기 전에 막는다
```edit /srv/lab/l3/login.sh
 R="redis-cli -p 6388"
+[ "$($R get "fail:$1")" -ge 5 ] 2>/dev/null && { echo "423 잠긴 계정"; exit 1; }
 if [ "$2" != open-sesame ]; then
-  echo "401 비밀번호가 틀렸습니다"; exit 1
+  $R incr "fail:$1" >/dev/null; $R expire "fail:$1" 600 >/dev/null; echo "401 비밀번호가 틀렸습니다"; exit 1
 fi
```

for i in $(seq 1 7); do /srv/lab/l3/login.sh mina x$i; done; /srv/lab/l3/login.sh mina open-sesame

# 계정마다 실패만 세어 잠그면 비밀번호 맞히기가 사실상 막힌다. 다만 남이 일부러 틀려서 내 계정을 잠글 수 있어, 실제로는 IP 기준 한도와 추가 확인(보안 문자 등)을 함께 쓴다'''
})

if __name__ == '__main__':
    preview(b)
