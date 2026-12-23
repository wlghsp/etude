import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 836: 장애 격리와 회복 첫 실습 (시스템 설계 단원 80 의 쉬운 짝 실습, 2026-12-02 사용자 요청 "시스템 설계 보강" 3회차: 단원마다 3세트 이상).
# 쉬운 실습 규칙(26회차): 과제 하나에 개념 하나, 첫 문장이 할 일, 힌트가 명령을 짚음, 풀이 1~3줄. 심화 실습 788 보다 앞에 둔다.
# 소재(쇼핑몰 상품 화면의 추천 목록, 결제의 은행 연동)는 사용자가 정하지 않아 추정으로 골랐다. 실제 HTTP 대신 셸 스크립트로 의존 서비스를 흉내 낸다.
# 비교한 세트:
#  - 788(심화: haproxy 뒤 앱의 /health 멈춤, 처리자 풀 분리, 재시도 폭, 서킷 브레이커): 여러 안전장치를 실제 앱에 건다. 여기서는 그 앞 단계 세 가지(타임아웃, 기본값, 재시도 횟수)를 한 줄씩 직접 넣는다.
#  - 787(판단 퀴즈: 타임아웃 예산, 재시도 폭, 브레이커, 풀 분리, 성능 저하 화면): 숫자와 판단. 여기서는 그 판단의 가장 작은 실행을 손으로 한다. 787:8(상품 목록과 결제 직전 화면의 성능 저하)의 답은 미리 알려 주지 않는다.
#  - 829:3(공유 저장소에 남기는 부가 기록이 실패해도 상품 목록은 내기): 실패를 무시하는 한 줄. 여기서는 느려서 끝나지 않는 의존(타임아웃)과 대신 보여 줄 값(기본값)을 다룬다.
# 새 각도: 1 끝나지 않는 추천 호출에 타임아웃 2 추천이 실패하면 기본 목록 3 끝없이 다시 부르는 결제에 재시도 횟수 상한
# 학습자는 root (etude-linux). 경로는 모두 절대 경로. 채점은 의존 스크립트(reco.sh, bank.sh)를 채점 쪽에서 다시 놓고(학습자가 고친 의존은 믿지 않는다) 응답 시간·출력·호출 횟수로 판단한다.

def put(path, text):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"

def up(t, files, extra=''):
    D = f'/srv/lab/{t}'
    return (f"rm -rf {D}; mkdir -p {D}; " + '; '.join(put(f'{D}/{n}', x) for n, x in files)
            + '; chmod +x ' + ' '.join(f'{D}/{n}' for n, _ in files) + (('; ' + extra) if extra else ''))

RECO_OK = "#!/bin/sh\n# 추천 서비스(흉내): 정상\necho '마우스, 손목 받침'\n"
RECO_SLOW = "#!/bin/sh\n# 추천 서비스(흉내): 응답하지 않고 붙들고 있다\nsleep 30\necho '마우스, 손목 받침'\n"
RECO_ERR = "#!/bin/sh\n# 추천 서비스(흉내): 오류를 돌려준다\necho 'reco: 503 Service Unavailable' >&2\nexit 1\n"

def reco(t, body):
    return put(f'/srv/lab/{t}/reco.sh', body) + f'; chmod +x /srv/lab/{t}/reco.sh; '

def ms():
    return '$(($(date +%s%N)/1000000))'

def timed(t, limit_ms, extra_test):
    """page.sh 를 불러 limit_ms 안에 끝나고 상품 줄과 extra_test 를 만족하는지 본다(최대 5초 기다림)"""
    return (f"s={ms()}; out=$(timeout 5 /srv/lab/{t}/page.sh 2>/dev/null); e=$(({ms()} - s)); "
            f"[ $e -lt {limit_ms} ] && echo \"$out\" | grep -qx '상품: 무선 키보드 39,000원' && {extra_test}")

b = SetBuilder(836, '장애 격리 첫 실습: 끝나지 않는 호출에 타임아웃, 실패하면 기본값, 재시도는 세 번까지',
               '쇼핑몰의 상품 화면은 추천 서비스를, 결제는 은행 연동을 부릅니다. 추천 서비스가 응답하지 않아 상품 화면까지 멈추거나, 추천이 실패하면 빈칸이 보이거나, 은행이 멈춘 동안 결제가 끝없이 다시 부르는 문제를 '
               '스크립트 한 줄씩 고치며, 의존 서비스의 장애가 내 서비스로 번지지 않게 막는 기본 장치를 확인합니다.',
               'linux', '시스템 설계', 80, 819, '🧯',
               [{"title": "timeout(1)", "url": "https://man7.org/linux/man-pages/man1/timeout.1.html"},
                {"title": "AWS Builders' Library: Timeouts, retries, and backoff with jitter", "url": "https://aws.amazon.com/builders-library/timeouts-retries-and-backoff-with-jitter/"}], 836)
b.use_case = '다른 서비스가 느려지거나 멈출 때 내 화면까지 멈추지 않게, 타임아웃·기본값·재시도 횟수를 넣을 수 있어요.'

# ---------------------------------------------------------------- 1 타임아웃
PAGE1 = ("#!/bin/sh\n# 상품 화면: 상품 정보에 추천 목록을 붙여 보여 준다\n"
         "D=/srv/lab/f1\n"
         "echo '상품: 무선 키보드 39,000원'\n"
         "r=$($D/reco.sh)\n"
         "echo \"추천: $r\"\n")
S1 = up('f1', [('page.sh', PAGE1), ('reco.sh', RECO_SLOW)])
b.nt('추천 서비스가 응답하지 않자 상품 화면까지 멈췄다',
     '`/srv/lab/f1/page.sh` 가 추천 서비스(`reco.sh`)를 **최대 1초만 기다리게** 고치세요. 추천 서비스가 응답하지 않아도 상품 화면은 2초 안에 떠야 하고, 추천 서비스가 정상이면 추천 목록도 그대로 보여야 합니다.\n\n'
     '- 지금 상태 확인: `time /srv/lab/f1/page.sh` 가 30초 동안 끝나지 않습니다(Ctrl+C 로 멈추세요).\n'
     '- 추천 서비스(`reco.sh`)는 다른 팀 것이라 고칠 수 없습니다. 채점은 응답하지 않는 추천과 정상인 추천을 채점 쪽에서 다시 놓고 봅니다.',
     '`timeout 1 명령` 은 명령이 1초 안에 끝나지 않으면 멈춥니다. `r=$($D/reco.sh)` 줄을 `r=$(timeout 1 $D/reco.sh)` 로 바꿔 보세요.',
     "sed -i 's#^r=$($D/reco.sh)#r=$(timeout 1 $D/reco.sh)#' /srv/lab/f1/page.sh\n"
     "time /srv/lab/f1/page.sh\n\n"
     "# 타임아웃이 없으면 의존 서비스가 멈춘 만큼 내 요청도 멈추고, 요청이 쌓여 내 서비스 전체가 멈춘다. 1초는 추천이 평소 걸리는 시간보다 넉넉하게 잡은 값이다",
     S1, [chk('추천이 응답하지 않아도 상품 화면이 2초 안에 뜬다', reco('f1', RECO_SLOW) + timed('f1', 2000, 'true')),
          chk('추천이 정상이면 추천 목록이 보인다', reco('f1', RECO_OK) + timed('f1', 2000, "echo \"$out\" | grep -qx '추천: 마우스, 손목 받침'"))])

# ---------------------------------------------------------------- 2 기본값
PAGE2 = PAGE1.replace('/srv/lab/f1', '/srv/lab/f2').replace('r=$($D/reco.sh)', 'r=$(timeout 1 $D/reco.sh)')
S2 = up('f2', [('page.sh', PAGE2), ('reco.sh', RECO_ERR)])
DEF = '추천: 지금 인기 상품 보기'
b.nt('추천이 실패하면 "추천:" 뒤가 빈칸으로 나온다',
     f'`/srv/lab/f2/page.sh` 를 고쳐서 **추천 서비스가 실패하거나 1초 안에 답하지 않으면 추천 자리에 `지금 인기 상품 보기` 를 보여 주게** 하세요. 추천 서비스가 정상이면 추천 목록을 그대로 보여야 합니다.\n\n'
     '- 지금 상태 확인: `/srv/lab/f2/page.sh` 의 마지막 줄이 `추천: ` 으로 비어 있습니다.\n'
     f'- 고친 뒤에는 실패할 때 마지막 줄이 정확히 `{DEF}` 여야 합니다. 채점은 오류를 내는 추천, 응답하지 않는 추천, 정상 추천을 차례로 놓고 봅니다.',
     '명령이 실패하면(`timeout` 이 멈춘 것도 실패) `||` 뒤가 실행됩니다. `r=$(timeout 1 $D/reco.sh)` 줄 끝에 `|| r=\'지금 인기 상품 보기\'` 를 붙여 보세요.',
     "sed -i \"s#^r=\\$(timeout 1 \\$D/reco.sh)\\$#& || r='지금 인기 상품 보기'#\" /srv/lab/f2/page.sh\n"
     "/srv/lab/f2/page.sh\n\n"
     "# 추천처럼 없어도 되는 기능은 실패하면 기본값으로 대신해 화면 전체를 살린다. 결제 금액처럼 틀리면 안 되는 값은 기본값으로 대신하지 않고 실패를 알린다",
     S2, [chk('추천이 오류를 내면 기본 문구가 보인다', reco('f2', RECO_ERR) + timed('f2', 2000, f"echo \"$out\" | tail -n 1 | grep -qx '{DEF}'")),
          chk('추천이 응답하지 않아도 기본 문구가 보인다', reco('f2', RECO_SLOW) + timed('f2', 2000, f"echo \"$out\" | tail -n 1 | grep -qx '{DEF}'")),
          chk('추천이 정상이면 추천 목록이 보인다', reco('f2', RECO_OK) + timed('f2', 2000, "echo \"$out\" | tail -n 1 | grep -qx '추천: 마우스, 손목 받침'"))])

# ---------------------------------------------------------------- 3 재시도 횟수
PAY3 = ("#!/bin/sh\n# 결제: 은행 연동을 부르고, 실패하면 될 때까지 다시 부른다. 사용: pay.sh 주문번호\n"
        "D=/srv/lab/f3\n"
        "n=0\n"
        "until $D/bank.sh \"$1\"; do\n"
        "  n=$((n+1))\n"
        "  sleep 0.2\n"
        "done\n"
        "echo \"결제 완료: $1\"\n")
BANK_DOWN = "#!/bin/sh\n# 은행 연동(흉내): 점검 중이라 계속 실패한다. 부를 때마다 calls.log 에 남는다\necho \"$1\" >> /srv/lab/f3/calls.log\necho 'bank: 503 점검 중' >&2\nexit 1\n"
BANK_ONCE = ("#!/bin/sh\n# 은행 연동(흉내): 같은 주문의 첫 시도는 실패하고 두 번째부터 성공한다\necho \"$1\" >> /srv/lab/f3/calls.log\n"
             "[ -f /srv/lab/f3/.tried_$1 ] && exit 0\ntouch /srv/lab/f3/.tried_$1\necho 'bank: 잠깐 바쁨' >&2\nexit 1\n")
S3 = up('f3', [('pay.sh', PAY3), ('bank.sh', BANK_DOWN)], ': > /srv/lab/f3/calls.log')

def bank(body):
    return put('/srv/lab/f3/bank.sh', body) + '; chmod +x /srv/lab/f3/bank.sh; '

OID = 'id=o$(date +%N)'
calls = '$(grep -cx "$id" /srv/lab/f3/calls.log)'
b.nt('은행이 점검 중인데 결제가 끝없이 다시 부른다',
     '`/srv/lab/f3/pay.sh` 를 고쳐서 **은행 연동을 모두 3번까지만 부르고**(처음 1번 + 다시 2번), 그래도 실패하면 `결제 실패: 주문번호` 를 출력하고 실패(0 이 아닌 종료 코드)로 끝나게 하세요. 중간에 성공하면 지금처럼 `결제 완료: 주문번호` 로 끝나야 합니다.\n\n'
     '- 지금 상태 확인: `timeout 3 /srv/lab/f3/pay.sh a1; grep -c a1 /srv/lab/f3/calls.log` 로 3초 동안 몇 번 불렀는지 보세요.\n'
     '- 은행 연동(`bank.sh`)은 고칠 수 없습니다. 채점은 계속 실패하는 은행과 한 번만 실패하는 은행을 채점 쪽에서 다시 놓고, `calls.log` 의 호출 횟수를 셉니다.',
     '실패할 때마다 `n` 이 1씩 늘어납니다. `n=$((n+1))` 다음 줄에 `[ $n -ge 3 ] && { echo "결제 실패: $1"; exit 1; }` 를 넣으면 세 번째 실패에서 멈춥니다.',
     "sed -i '/n=$((n+1))/a \\  [ $n -ge 3 ] \\&\\& { echo \"결제 실패: $1\"; exit 1; }' /srv/lab/f3/pay.sh\n"
     "/srv/lab/f3/pay.sh a1; echo \"종료 코드 $?\"; grep -c a1 /srv/lab/f3/calls.log\n\n"
     "# 끝없는 재시도는 멈춘 은행에 요청을 쌓아 회복을 늦추고, 결제 요청도 끝나지 않는다. 실제로는 다시 부를 때마다 기다리는 시간을 늘리고(백오프) 조금씩 흩뜨린다",
     S3, [chk('은행이 계속 실패하면 3번 부르고 실패로 끝난다', bank(BANK_DOWN) + f'{OID}; out=$(timeout 5 /srv/lab/f3/pay.sh $id); r=$?; '
                                                          f'[ $r -ne 0 ] && [ $r -ne 124 ] && [ {calls} -eq 3 ] && echo "$out" | grep -qx "결제 실패: $id"'),
          chk('한 번 실패한 뒤 성공하면 결제가 끝난다', bank(BANK_ONCE) + f'{OID}; out=$(timeout 5 /srv/lab/f3/pay.sh $id) && [ {calls} -eq 2 ] && echo "$out" | grep -qx "결제 완료: $id"')])

# 4
b.choice('추천 타임아웃을 몇 초로 잡을까',
         '추천 서비스는 평소 0.1초, 바쁜 시간에도 0.3초 안에 답합니다. 상품 화면 전체는 1초 안에 떠야 하고, 상품 정보를 읽는 데 0.2초쯤 걸립니다. 추천 호출의 타임아웃으로 가장 알맞은 것은?',
         '평소 응답 시간보다는 넉넉하고, 화면 전체의 마감보다는 짧아야 합니다.',
         ['0.5초', '0.05초', '3초', '타임아웃 없이 기다린다'], 0,
         '0.5초는 바쁜 시간의 응답(0.3초)보다 넉넉하고, 상품 정보(0.2초)를 더해도 화면 마감 1초 안에 듭니다. 0.05초는 평소 응답(0.1초)보다 짧아 정상일 때도 매번 기본값이 나옵니다. '
         '3초나 무한 대기는 추천이 멈췄을 때 화면 마감을 넘기고, 기다리는 요청이 쌓여 서버 전체가 느려집니다.')
# 5
b.choice('어떤 실패는 다시 부르지 않을까',
         '3번 실습의 결제처럼 실패하면 최대 3번까지 다시 부르게 했습니다. 은행 연동이 돌려주는 다음 실패 가운데 **다시 불러도 소용없는** 것은?',
         '같은 요청을 다시 보내면 결과가 바뀔 수 있는지 보세요.',
         ['"카드 번호가 잘못됨" 처럼 요청 내용이 틀린 실패', '"잠깐 바쁨, 잠시 뒤 다시 보내 주세요" 라는 실패', '은행의 응답이 오기 전에 연결이 끊어져 버린 실패', '"점검 중" 실패'], 0,
         '요청 내용이 틀린 실패는 같은 요청을 몇 번 보내도 똑같이 실패하므로 바로 실패를 알리는 것이 맞습니다(HTTP 로는 400 대 오류). 바쁨, 연결 끊김, 점검 중은 시간이 지나면 성공할 수 있는 실패라 횟수를 정해 다시 부를 만합니다. '
         '다만 연결이 끊긴 결제는 은행 쪽에서 이미 처리됐을 수 있어서, 다시 부를 때 같은 요청임을 알리는 키(멱등 키)를 함께 보내야 두 번 결제되지 않습니다.')
# 6
b.fill('1초 안에 끝나지 않으면 멈추기', '추천 서비스를 부를 때 최대 1초만 기다리려 합니다. 빈칸을 채우세요.', '명령을 시간 제한을 걸어 실행하는 명령입니다.',
       'r=$({0} 1 /srv/lab/f1/reco.sh)', ['timeout', 'sleep', 'wait', 'time'], [0],
       '`timeout 1 명령` 은 명령이 1초 안에 끝나지 않으면 멈추고 종료 코드 124 를 돌려줍니다. `sleep` 은 그냥 기다리기, `wait` 는 뒤에서 돌린 작업이 끝나길 기다리기, `time` 은 걸린 시간을 재기만 하고 멈추지 않습니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import plain
plain(b, {
    1: '''# 추천을 부르는 명령 앞에 timeout 1 을 붙여 1초만 기다린다
```edit /srv/lab/f1/page.sh
 echo '상품: 무선 키보드 39,000원'
-r=$($D/reco.sh)
+r=$(timeout 1 $D/reco.sh)
 echo "추천: $r"
```

time /srv/lab/f1/page.sh

# 타임아웃이 없으면 의존 서비스가 멈춘 만큼 내 요청도 멈추고, 요청이 쌓여 내 서비스 전체가 멈춘다. 1초는 추천이 평소 걸리는 시간보다 넉넉하게 잡은 값이다''',
    2: '''# 추천이 실패하면(시간 초과 포함) 대신 보일 글을 넣는다
```edit /srv/lab/f2/page.sh
 echo '상품: 무선 키보드 39,000원'
-r=$(timeout 1 $D/reco.sh)
+r=$(timeout 1 $D/reco.sh) || r='지금 인기 상품 보기'
 echo "추천: $r"
```

/srv/lab/f2/page.sh

# 추천처럼 없어도 되는 기능은 실패하면 기본값으로 대신해 화면 전체를 살린다. 결제 금액처럼 틀리면 안 되는 값은 기본값으로 대신하지 않고 실패를 알린다''',
    3: '''# 세 번 불러도 안 되면 실패를 알리고 끝낸다
```edit /srv/lab/f3/pay.sh
   n=$((n+1))
+  [ $n -ge 3 ] && { echo "결제 실패: $1"; exit 1; }
   sleep 0.2
```

timeout 5 /srv/lab/f3/pay.sh a2; echo "종료 코드 $?"; grep -c a2 /srv/lab/f3/calls.log   # 처음 돌리면 세 번만 불러 3 이 나온다

# 끝없는 재시도는 멈춘 은행에 요청을 쌓아 회복을 늦추고, 결제 요청도 끝나지 않는다. 실제로는 다시 부를 때마다 기다리는 시간을 늘리고(백오프) 조금씩 흩뜨린다'''
})

if __name__ == '__main__':
    preview(b)
