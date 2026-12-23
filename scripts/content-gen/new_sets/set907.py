import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 907: 형식 바꾸기와 호환 심화 실습 (시스템 설계 단원 93, 2026-12-03 사용자: "깊지만 실습이 없다면 실습을 추가할 수 있다면 실습을 추가해주면 좋을거 같습니다").
# 범위: docs/specs/spec_system_design_category.md "단원 추가 2 (2026-12-03)" 2번 행. 906(쉬운 실습)의 다음 단계로, 형식 버전으로 옛 이벤트 다시 읽기, 받는 쪽 계약 검사, 옛 API 를 끄기 전 남은 호출자 세기를 손으로 한다.
# 비교한 세트:
#  - 904:5(1년 전 이벤트를 형식 버전으로 바꿔 읽기)·905:4(계약 테스트)·905:1·8(옛 API 를 끄기 전 호출자 세기): 같은 판단을 스크립트로 만든다. 퀴즈 보기 문장은 다시 쓰지 않는다.
#  - 906:2(옛 이름과 새 이름 함께 읽기): 1번은 이름이 아니라 형식 버전에 따라 단위까지 바꿔 읽는다.
#  - 833·837(접속 로그에서 요청 수·오류율 세기): 3번은 날짜 구간과 경로 버전으로 호출자(API 키)를 골라내는 것이라 세는 대상이 다르다.
# 심화 세트다(b.advanced): 풀이가 여러 줄이고 셸 반복문·awk 를 쓴다. 샌드박스에 jq 가 없어 메시지는 "이름=값" 줄로 둔다.
# 학습자는 root (etude-linux). 경로는 모두 절대 경로. 채점은 이벤트·메시지를 매번 새로 만든다(3번은 고정 로그).

def put(path, text):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"

def up(t, files, extra=''):
    D = f'/srv/lab/{t}'
    return (f"rm -rf {D}; mkdir -p {D}; " + '; '.join(put(f'{D}/{n}', x) for n, x in files)
            + ''.join(f'; chmod +x {D}/{n}' for n, x in files if n.endswith('.sh')) + (('; ' + extra) if extra else ''))

b = SetBuilder(907, '형식 바꾸기 심화 실습: 형식 버전으로 옛 이벤트 다시 읽기, 받는 팀의 계약 검사, 옛 API 를 부르는 호출자 찾기',
               '형식이 두 번 바뀐 주문 이벤트로 매출을 다시 계산하다 옛 이벤트가 빠지고, 생산자가 필드를 빼서 받는 팀이 깨지고, 끄려는 옛 API 를 아직 누가 부르는지 모르는 문제를 직접 다룹니다. '
               '형식 버전에 따라 옛 이벤트를 지금 형식(단위 포함)으로 바꿔 읽고, 받는 팀마다 적어 둔 필드로 생산자 메시지를 검사하는 스크립트를 쓰고, 접속 로그에서 최근 v1 호출자를 골라냅니다.',
               'linux', '시스템 설계', 93, 849, '🔀',
               [{"title": "Designing Data-Intensive Applications 4장: 인코딩과 진화 (Kleppmann)", "url": "https://dataintensive.net/"},
                {"title": "Pact: consumer-driven contract testing", "url": "https://docs.pact.io/"},
                {"title": "RFC 8594: The Sunset HTTP Header Field", "url": "https://www.rfc-editor.org/rfc/rfc8594.html"}], 907)
b.advanced = True
b.use_case = '형식이 바뀐 옛 이벤트를 다시 읽거나, 필드를 빼기 전에 받는 팀을 검사하거나, 옛 API 를 끄기 전에 남은 호출자를 직접 찾을 수 있어요.'

# ---------------------------------------------------------------- 1 형식 버전으로 옛 이벤트 다시 읽기
REBUILD1 = ("#!/bin/sh\n# 주문 이벤트(events.log)를 처음부터 다시 읽어 원 단위 매출 합계를 total.txt 에 적는다. 사용: rebuild.sh\n"
            "# 지금 형식(ver=2): ver=2 id=주문번호 amount=원\n"
            "D=/srv/lab/g1\n"
            "sum=0\n"
            "while read -r line; do\n"
            "  ver=; amount=; price=\n"
            "  for kv in $line; do\n"
            "    case ${kv%%=*} in\n"
            "      ver) ver=${kv#*=} ;;\n"
            "      amount) amount=${kv#*=} ;;\n"
            "      price) price=${kv#*=} ;;\n"
            "    esac\n"
            "  done\n"
            "  if [ \"$ver\" != 2 ]; then echo \"모르는 형식 건너뜀: $line\" >&2; continue; fi\n"
            "  sum=$((sum + amount))\n"
            "done < $D/events.log\n"
            "echo $sum > $D/total.txt\n")
FMT1 = ("형식 기록 (주문 이벤트)\n"
        "ver=1 (작년 3월까지): ver=1 id=주문번호 price=금액   ← price 는 천 원 단위 (price=12 는 12,000원)\n"
        "ver=2 (지금):        ver=2 id=주문번호 amount=금액  ← amount 는 원 단위\n")
S1 = up('g1', [('rebuild.sh', REBUILD1), ('FORMATS.txt', FMT1)],
        'printf "ver=1 id=1 price=12\\nver=2 id=2 amount=3500\\nver=1 id=3 price=5\\n" > /srv/lab/g1/events.log')
RB1 = '/srv/lab/g1/rebuild.sh'
# 채점: 버전이 섞인 이벤트를 무작위로 만들고 기대 합계를 함께 계산한다
GEN1 = ("s=$(date +%N | sed 's/^0*//'); s=${s:-7}; exp=0; : > /srv/lab/g1/events.log; i=0; while [ $i -lt 12 ]; do i=$((i+1)); "
        "v=$(( (s / (i+1)) % 2 + 1 )); a=$(( (s / (i+3)) % 90 + 1 )); "
        "if [ $v = 1 ]; then echo \"ver=1 id=$i price=$a\" >> /srv/lab/g1/events.log; exp=$((exp + a * 1000)); "
        "else echo \"ver=2 id=$i amount=$a\" >> /srv/lab/g1/events.log; exp=$((exp + a)); fi; done; "
        "echo \"ver=1 id=98 price=1\" >> /srv/lab/g1/events.log; echo \"ver=2 id=99 amount=1\" >> /srv/lab/g1/events.log; exp=$((exp + 1001)); ")
b.nt('매출을 처음부터 다시 계산하니 옛 형식 이벤트가 빠졌다',
     f'`{RB1}` 를 고쳐서 **`ver=1` 이벤트를 지금 형식으로 바꿔 함께 더하게** 하세요. `ver=1` 의 `price` 는 천 원 단위라 원으로 바꿔야 합니다(`price=12` 는 12,000원).\n\n'
     '- 형식 기록은 `/srv/lab/g1/FORMATS.txt` 에 있습니다. 이벤트 원본(`events.log`)은 고치지 않습니다.\n'
     f'- 지금 상태 확인: `{RB1}; cat /srv/lab/g1/total.txt` (지금은 3500. 맞는 합계는 12000 + 3500 + 5000 = 20500)\n'
     '- 채점은 두 형식이 섞인 이벤트를 새로 만들어 합계를 봅니다. 모르는 버전은 지금처럼 건너뜁니다.',
     '건너뛰기 전에 옛 버전 이벤트를 지금 형식으로 바꿔 주면, 아래의 더하는 줄은 그대로 쓸 수 있습니다. 이름과 단위가 둘 다 다르다는 점을 잊지 마세요.',
     f"sed -i '/^  if \\[ \"$ver\" != 2 \\]/i \\  if [ \"$ver\" = 1 ]; then amount=$((price * 1000)); ver=2; fi' {RB1}\n"
     f"{RB1}; cat /srv/lab/g1/total.txt\n\n"
     "# 이벤트에 형식 버전이 있으면, 원본을 고쳐 쓰지 않고 읽을 때 옛 버전을 지금 형식으로 올려 읽는다. 이름만이 아니라 단위처럼 뜻이 바뀐 것도 이 변환에서 맞춘다",
     S1, [chk('두 형식이 섞인 이벤트의 원 단위 합계가 맞다',
              GEN1 + f'{RB1} >/dev/null 2>&1; [ "$(cat /srv/lab/g1/total.txt)" = "$exp" ]'),
          chk('모르는 버전의 이벤트는 더하지 않는다',
              GEN1 + f'echo "ver=9 id=100 price=5 amount=5" >> /srv/lab/g1/events.log; {RB1} >/dev/null 2>&1; [ "$(cat /srv/lab/g1/total.txt)" = "$exp" ]')])

# ---------------------------------------------------------------- 2 받는 팀의 계약 검사
PROD2 = ("#!/bin/sh\n# 주문 이벤트 생산자가 내보내는 메시지 예시 한 줄을 출력한다. 사용: producer.sh\n"
         "echo \"id=7 amount=12000 currency=KRW member=42 memo=문앞\"\n")
CHECK2 = ("#!/bin/sh\n# 계약 검사: producer.sh 의 메시지에, 받는 팀마다 contracts/팀이름.txt 에 적은 필드(한 줄에 하나)가 모두 있는지 본다.\n"
          "# 빠진 것이 있으면 \"팀이름 필드\" 를 한 줄씩 출력하고 종료 코드 1, 모두 있으면 종료 코드 0. 사용: check.sh\n"
          "D=/srv/lab/g2\n"
          "msg=$($D/producer.sh)\n"
          "# 여기를 채우세요\n")
S2 = up('g2', [('producer.sh', PROD2), ('check.sh', CHECK2)],
        'mkdir -p /srv/lab/g2/contracts; printf "id\\namount\\n" > /srv/lab/g2/contracts/settle.txt; printf "id\\nmember\\nmemo\\n" > /srv/lab/g2/contracts/delivery.txt; printf "member\\n" > /srv/lab/g2/contracts/point.txt')
CK2 = '/srv/lab/g2/check.sh'
def prod(line):
    return put('/srv/lab/g2/producer.sh', f'#!/bin/sh\necho "{line}"\n') + '; chmod +x /srv/lab/g2/producer.sh; '
# 계약 파일도 채점이 새로 놓는다(팀 이름·필드를 바꿔 하드코딩을 막는다)
def contracts(t):
    return (f'rm -f /srv/lab/g2/contracts/*.txt; printf "id\\namount\\n" > /srv/lab/g2/contracts/settle{t}.txt; printf "id\\nmember\\nmemo\\n" > /srv/lab/g2/contracts/delivery{t}.txt; '
            f'printf "member\\n" > /srv/lab/g2/contracts/point{t}.txt; ')
b.nt('필드를 뺐더니 배송 팀이 깨졌다: 빼기 전에 받는 팀을 검사하기',
     f'`{CK2}` 를 완성해서 **생산자 메시지에 받는 팀마다 적어 둔 필드가 모두 있는지 검사하게** 하세요. 빠진 것이 있으면 `팀이름 필드` 를 한 줄씩 출력하고 종료 코드 1, 모두 있으면 아무것도 출력하지 않고 종료 코드 0 입니다.\n\n'
     '- 받는 팀의 계약은 `/srv/lab/g2/contracts/팀이름.txt` 에 필드 이름이 한 줄에 하나씩 있습니다(지금은 settle·delivery·point).\n'
     '- 메시지는 `/srv/lab/g2/producer.sh` 가 출력하는 `이름=값` 한 줄입니다. 값에는 공백이 없습니다.\n'
     f'- 확인: `{CK2}; echo $?` (지금 생산자는 모든 필드를 내보내므로 0 이어야 합니다). 채점은 필드를 뺀 생산자와 다른 이름의 계약 파일로도 돌려 봅니다.',
     '계약 파일 하나가 팀 하나입니다. 팀마다 필드를 하나씩 메시지와 대조하고, 하나라도 빠졌는지 기억해 두었다가 마지막에 종료 코드를 정합니다. `memo` 를 찾을 때 `xmemo=` 나 `memo2=` 가 걸리지 않게 하세요.',
     "cat >> /srv/lab/g2/check.sh <<'EOF'\nfail=0\nfor f in $D/contracts/*.txt; do\n  team=$(basename $f .txt)\n  while read -r field; do\n"
     "    case \" $msg \" in *\" $field=\"*) ;; *) echo \"$team $field\"; fail=1 ;; esac\n  done < $f\ndone\nexit $fail\nEOF\n"
     f"{CK2}; echo $?\n\n"
     "# 받는 쪽이 실제로 쓰는 필드를 계약으로 적어 두면, 보내는 쪽은 바꾸기 전에 누가 깨지는지 알 수 있다. 검사는 배포 전에 자동으로 돌린다",
     S2, [chk('모든 필드가 있으면 아무것도 출력하지 않고 성공한다',
              contracts('$(date +%N | cut -c1-3)') + prod('id=7 amount=12000 currency=KRW member=42 memo=x') + f'out=$({CK2} 2>/dev/null); rc=$?; [ $rc = 0 ] && [ -z "$out" ]'),
          chk('빠진 필드를 쓰는 팀과 필드를 모두 출력하고 실패한다',
              't=$(date +%N | cut -c1-3); ' + contracts('$t') + prod('id=7 amount=12000 currency=KRW') + f'out=$({CK2} 2>/dev/null); rc=$?; '
              '[ $rc = 1 ] && [ "$(echo "$out" | sort)" = "$(printf "delivery$t member\\ndelivery$t memo\\npoint$t member\\n" | sort)" ]'),
          chk('이름이 비슷한 다른 필드를 있는 것으로 보지 않는다',
              't=$(date +%N | cut -c1-3); ' + contracts('$t') + prod('id=7 amount=1 member_old=42 xmemo=a memo2=b') + f'out=$({CK2} 2>/dev/null); rc=$?; '
              '[ $rc = 1 ] && echo "$out" | grep -qx "delivery$t memo" && echo "$out" | grep -qx "point$t member"')])

# ---------------------------------------------------------------- 3 옛 API 를 부르는 호출자 찾기
LOG3 = """2026-11-20T09:12:03 key=k-alpha GET /v1/payments/31 200
2026-11-21T10:00:00 key=k-delta GET /v1/payments/32 200
2026-11-25T23:59:59 key=k-echo POST /v1/payments 201
2026-11-26T00:00:00 key=k-bravo GET /v1/payments/40 200
2026-11-27T08:30:11 key=k-alpha GET /v2/payments/41 200
2026-11-28T14:02:45 key=k-charlie POST /v1/payments 401
2026-11-29T16:20:00 key=k-delta GET /v2/payments/50 200
2026-11-30T11:11:11 key=k-bravo GET /v1/payments/51 200
2026-12-01T09:00:00 key=k-golf GET /v2/payments?from=/v1/legacy 200
2026-12-02T18:45:00 key=k-foxtrot GET /v10/health 200
2026-12-02T19:00:00 key=k-charlie GET /v1/payments/60 200
2026-12-03T07:30:00 key=k-hotel GET /v1/refunds/7 404
"""
S3 = up('g3', [('access.log', LOG3)])
b.nt('v1 을 끄기 전에 최근 7일 동안 v1 을 부른 호출자를 찾기',
     '`/srv/lab/g3/access.log` 에서 **2026-11-26 00:00:00 부터 지금까지 `/v1/` 으로 시작하는 경로를 부른 API 키를, 겹치지 않게 정렬해 한 줄에 하나씩** `/srv/lab/g3/remaining.txt` 에 저장하세요(`key=` 는 빼고 `k-bravo` 처럼).\n\n'
     '- 한 줄은 `시각 key=키 메서드 경로 상태` 입니다. 실패한 호출(4xx)도 아직 v1 을 부르고 있다는 뜻이니 셉니다.\n'
     '- 경로가 `/v1/` 로 **시작하는** 것만 셉니다. `/v10/` 이나 다른 경로의 물음표 뒤에 `/v1/` 이 든 것은 아닙니다.\n'
     '- 시각은 같은 형식의 문자열이라 문자열 비교(`>=`)로 앞뒤를 가릴 수 있습니다.',
     '한 줄의 칸 가운데 시각과 경로 두 칸으로 줄을 고르고, 키 칸을 다듬어 겹치지 않게 정렬하면 됩니다.',
     "awk '$1 >= \"2026-11-26T00:00:00\" && $4 ~ /^\\/v1\\// { sub(/^key=/, \"\", $2); print $2 }' /srv/lab/g3/access.log | sort -u > /srv/lab/g3/remaining.txt\n"
     "cat /srv/lab/g3/remaining.txt\n\n"
     "# 옛 버전을 끄는 날의 영향은 지금 그것을 부르는 호출자로 정해진다. 공지 대상이 아니라 실제 호출 기록에서 남은 호출자를 뽑아 직접 연락하고, 다시 세어 0 이 된 뒤에 끈다",
     S3, [chk('저장한 키 목록이 맞다',
              'printf "k-bravo\\nk-charlie\\nk-hotel\\n" | cmp -s - /srv/lab/g3/remaining.txt')])

# 4
b.choice('2번 계약 검사를 언제 돌릴까',
         '2번 실습의 계약 검사를 만들었습니다. 받는 팀들은 계약 파일을 자기 저장소에서 고치고, 주문 팀은 하루에도 몇 번 배포합니다. 검사를 언제 돌리는 것이 가장 효과적일까요?',
         '검사는 깨질 변경이 바깥으로 나가기 전에 걸러야 쓸모가 있습니다.',
         ['배포 단계마다 받는 팀들의 최신 계약으로 돌려, 실패하면 배포를 멈춘다',
          '한 달에 한 번 모든 팀이 모여 계약 파일을 함께 읽고 하나씩 손으로 확인한다',
          '배포가 끝난 뒤 하루에 한 번 돌려, 깨진 팀이 있으면 다음 날 알려 준다',
          '받는 팀이 오류를 신고했을 때만 돌려서, 어느 필드가 원인인지 찾는다'], 0,
         '검사는 깨질 변경이 나가기 전에 막아야 하니 배포 단계마다, 받는 팀의 최신 계약으로 돌리고 실패하면 배포를 멈춥니다. '
         '한 달에 한 번이면 그 사이 배포가 그대로 나가고, 배포 뒤나 신고 뒤에 돌리면 이미 받는 팀이 깨진 다음입니다.')
# 5
b.fill('시작 위치에서만 맞는 경로 패턴', '3번 실습처럼 경로가 `/v1/` 로 시작하는 줄만 고르려 합니다. 빈칸에 들어갈 정규식 기호를 고르세요.', '문자열의 맨 앞을 뜻하는 기호입니다.',
       "awk '$4 ~ /{0}\\/v1\\// { print $2 }' /srv/lab/g3/access.log", ['^', '$', '*', '.'], [0],
       '`^` 는 문자열의 맨 앞에 붙어, `/v1/` 이 경로의 시작에 있을 때만 맞습니다. 빼면 `?from=/v1/legacy` 처럼 중간에 든 것도 맞습니다. '
       '`$` 는 끝, `*` 는 앞 글자의 반복, `.` 은 아무 글자 하나라 시작을 고정하지 못합니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import plain
plain(b, {
    1: '''# 옛 형식(ver 1)은 원 단위인 price 에 1000 을 곱해 새 형식의 amount 로 맞춘다
```edit /srv/lab/g1/rebuild.sh
   done
+  if [ "$ver" = 1 ]; then amount=$((price * 1000)); ver=2; fi
   if [ "$ver" != 2 ]; then echo "모르는 형식 건너뜀: $line" >&2; continue; fi
```

/srv/lab/g1/rebuild.sh; cat /srv/lab/g1/total.txt

# 이벤트에 형식 버전이 있으면, 원본을 고쳐 쓰지 않고 읽을 때 옛 버전을 지금 형식으로 올려 읽는다. 이름만이 아니라 단위처럼 뜻이 바뀐 것도 이 변환에서 맞춘다'''
})

# 뼈대에서 핵심 줄만 채우기 (skel_sol.py)
from skel_sol import skel
skel(b, {
    2: dict(file='/srv/lab/g2/check.sh', runs=['/srv/lab/g2/check.sh; echo $?'], hint='글 안에 어떤 조각이 있는지는 `case "글" in *"조각"*) 있을 때 ;; *) 없을 때 ;; esac` 로 봅니다. 메시지 앞뒤에 빈칸을 붙여 두면 첫 필드도 같은 모양으로 찾을 수 있습니다.', code=r'''
#!/bin/sh
# 계약 검사: producer.sh 의 메시지에, 받는 팀마다 contracts/팀이름.txt 에 적은 필드(한 줄에 하나)가 모두 있는지 본다.
# 빠진 것이 있으면 "팀이름 필드" 를 한 줄씩 출력하고 종료 코드 1, 모두 있으면 종료 코드 0. 사용: check.sh
D=/srv/lab/g2
msg=$($D/producer.sh)                    # 예: id=7 amount=5000 memo=x
fail=0
for f in $D/contracts/*.txt; do
  team=$(basename $f .txt)
  while read -r field; do
    #[ " $msg " 에 " 필드=" 이 없으면 "팀이름 필드" 를 찍고 fail=1 로 바꾼다(case 의 *" $field="* 무늬)
    #> 앞에 빈칸, 뒤에 = 까지 붙여 찾아야 memo 를 찾을 때 xmemo= 나 memo2= 가 걸리지 않는다
    #| :
    case " $msg " in *" $field="*) ;; *) echo "$team $field"; fail=1 ;; esac
    #]
  done < $f
done
#[ 빠진 것이 있었는지(fail)를 종료 코드로 돌려준다
exit $fail
#]
'''),
})

if __name__ == '__main__':
    preview(b)
