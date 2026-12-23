import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from ai_lab import L, LOG, DOCS, SERVER, put, conf, setup, logq
# 세트 1551: AI 단원 160(LLM API 기초) 실습 2. 실습만 4개(1550 의 퀴즈 뒤에서 손으로 다시 한다).
# 근거: 명세 docs/specs/spec_ai_category.md. 1550 퀴즈의 비용 어림·컨텍스트 초과·temperature 를 실제 파일·스크립트로 다룬다.
# 샌드박스 linux-ai. 429 재시도는 OpenAI 파이썬 SDK 의 재시도(Retry-After 를 따름)를 쓴다. 파이썬은 이 분야에서 처음이라 고칠 곳만 짚고 나머지는 주어진다.
# 겹침: 1550(첫 호출·토큰 세기·max_tokens 잘림)과 다른 각도: 하루 기록으로 비용 합계, 대화가 길어져 생기는 400, 몰릴 때의 429, 흔들리는 분류.

CURL_H = '-H "Authorization: Bearer $OPENAI_API_KEY" -H "Content-Type: application/json"'

b = SetBuilder(1551, 'LLM API 기초 2 (실습): 비용 합계, 길어진 대화, 429 재시도, 흔들리는 답',
               'LLM API 를 붙인 스크립트를 운영하며 자주 만나는 네 가지를 직접 고칩니다. 하루 요청 기록과 가격표로 모델별 비용을 합하고, '
               '대화 기록이 쌓여 컨텍스트 한도를 넘는 채팅 스크립트를 최근 대화만 보내게 고치고, 요청이 몰려 429 를 받는 파이썬 스크립트에 SDK 재시도를 켜고, '
               '돌릴 때마다 결과가 달라지는 분류 스크립트를 늘 같은 답이 나오게 만듭니다.',
               'linux-ai', 'AI', 160, 11, '🤖', DOCS, 1551)
b.use_case = 'LLM 을 붙인 배치·챗봇이 "어제 비용이 왜 늘었지, 왜 가끔 400·429 가 나지, 왜 결과가 매번 다르지" 할 때 기록을 읽고 바로 고칠 수 있어요.'

# ---- 실습 1: 하루 요청 기록으로 모델별 비용
PRICE = ('# 모델        입력(100만 토큰당 달러)  출력(100만 토큰당 달러)\n'
         'etude-mini   0.50   1.50\n'
         'etude-large  3.00   12.00\n')
GEN = r'''import json, random
r = random.Random()
cost = {'etude-mini': 0.0, 'etude-large': 0.0}
P = {'etude-mini': (0.5, 1.5), 'etude-large': (3.0, 12.0)}
with open('/srv/lab/yesterday.jsonl', 'w') as f:
    for i in range(r.randint(400, 700)):
        m = r.choice(['etude-mini'] * 4 + ['etude-large'])
        st = r.choice([200] * 18 + [429, 500])
        pt, ct = r.randint(200, 6000), r.randint(20, 900)
        rec = {'t': 1797000000 + i * 37, 'model': m, 'status': st}
        if st == 200:
            rec.update(prompt_tokens=pt, completion_tokens=ct)
            cost[m] += pt / 1e6 * P[m][0] + ct / 1e6 * P[m][1]
        f.write(json.dumps(rec) + '\n')
with open('/var/tmp/.lab_cost', 'w') as f:
    for m in ('etude-mini', 'etude-large'):
        f.write(f'{m} {cost[m]:.6f}\n')
'''
S1 = setup(conf([]), put('/var/tmp/.g.py', GEN) + ' && python3 /var/tmp/.g.py && rm -f /var/tmp/.g.py',
           files={f'{L}/pricing.txt': PRICE})
NEAR = lambda m: (f'a=$(awk \'$1 == "{m}" {{print $2}}\' {L}/cost.txt); e=$(awk \'$1 == "{m}" {{print $2}}\' /var/tmp/.lab_cost); '
                  f'[ -n "$a" ] && awk -v a="$a" -v e="$e" \'BEGIN {{d = a - e; if (d < 0) d = -d; exit !(a ~ /^[0-9]+\\.[0-9][0-9]$/ && d <= 0.006)}}\'')
b.nt('어제 하루 비용을 모델별로 합하기',
     '`/srv/lab/yesterday.jsonl` 은 어제 하루 동안의 API 요청 기록입니다(한 줄에 요청 하나, JSON). 가격표는 `/srv/lab/pricing.txt` 입니다.\n\n'
     '모델별 하루 비용(달러)을 **소수 둘째 자리**까지 반올림해 `/srv/lab/cost.txt` 에 아래처럼 저장하세요. 실패한 요청(status 가 200 이 아닌 줄)은 요금이 매겨지지 않으며 토큰 항목도 없습니다.\n\n'
     '```\netude-mini 1.23\netude-large 4.56\n```\n\n'
     '도움말: `jq -r \'select(조건) | [.a, .b] | @tsv\' 파일` 은 조건에 맞는 줄에서 값들을 탭으로 이어 한 줄씩 찍습니다(JSON 줄 여러 개를 줄마다 따로 읽는다). '
     '합계는 awk 로 모읍니다(`awk \'{s[$1] += $2} END {for (k in s) printf "%s %.2f\\n", k, s[k]}\'`).',
     '토큰 수 × (100만 토큰당 가격) ÷ 1,000,000 을 입력과 출력에 따로 계산해 더합니다.',
     'jq -r \'select(.status == 200) | [.model, .prompt_tokens, .completion_tokens] | @tsv\' /srv/lab/yesterday.jsonl \\\n'
     '  | awk \'NR == FNR { if ($1 !~ /^#/) { pin[$1] = $2; pout[$1] = $3 }; next }\n'
     '         { s[$1] += $2 / 1e6 * pin[$1] + $3 / 1e6 * pout[$1] }\n'
     '         END { for (m in s) printf "%s %.2f\\n", m, s[m] }\' /srv/lab/pricing.txt - > /srv/lab/cost.txt\ncat /srv/lab/cost.txt\n\n'
     '# 출력 단가가 입력보다 3~4배 비싸고, 큰 모델은 요청 수가 적어도 비용의 큰 몫을 차지한다',
     S1,
     [chk('etude-mini 비용이 맞다', NEAR('etude-mini')),
      chk('etude-large 비용이 맞다', NEAR('etude-large'))])

# ---- 실습 2: 길어진 대화가 컨텍스트 한도를 넘는다
CHAT = r'''#!/bin/bash
# 사용: chat.sh "질문"  — 쌓인 대화(history.json)에 질문을 붙여 보내고, 답을 찍은 뒤 질문과 답을 기록에 붙인다
set -e
H=/srv/lab/history.json
Q="$1"
jq --arg q "$Q" '. + [{role: "user", content: $q}]' $H > /tmp/msgs.json
jq -n --slurpfile m /tmp/msgs.json '{model: "etude-mini", messages: $m[0]}' > /tmp/chat_req.json
curl -s $OPENAI_BASE_URL/chat/completions -H "Authorization: Bearer $OPENAI_API_KEY" \
  -H "Content-Type: application/json" -d @/tmp/chat_req.json > /tmp/chat_res.json
A=$(jq -er '.choices[0].message.content' /tmp/chat_res.json) || { echo "API 오류: $(jq -r .error.message /tmp/chat_res.json)" >&2; exit 1; }
jq --arg q "$Q" --arg a "$A" '. + [{role: "user", content: $q}, {role: "assistant", content: $a}]' $H > $H.new && mv $H.new $H
echo "$A"
'''
HIST = r'''import json, random
r = random.Random()
topics = ['디스크 알림', '배포 일정', '인증서 만료', '백업 확인', 'DB 느린 쿼리', '로그 보관', '방화벽 규칙', '계정 정리']
msgs = [{'role': 'system', 'content': '너는 운영팀 비서다. 짧고 정확하게 답한다.'}]
for i in range(18):
    t = r.choice(topics)
    msgs.append({'role': 'user', 'content': f'{t} 건 어떻게 됐는지 정리해 줘. 지난번에 말한 내용도 함께 알려 줘.'})
    msgs.append({'role': 'assistant', 'content': f'{t} 건은 담당자가 확인했고 오늘 오후까지 처리하기로 했습니다. 지난번 내용과 달라진 점은 없습니다.'})
json.dump(msgs, open('/srv/lab/history.json', 'w'), ensure_ascii=False, indent=1)
'''
S2 = setup(conf([{'if': {'last': 'user', 'match': '오늘 할 일'}, 'say': '오늘 할 일은 __TODO__ 입니다.'}],
                models={'etude-mini': {'context': 600}}),
           put('/var/tmp/.g.py', HIST) + r''' && python3 /var/tmp/.g.py && rm -f /var/tmp/.g.py
T=$(shuf -n1 -e 인증서_교체 백업_복원_훈련 디스크_증설 로그_정리 계정_점검)
sed -i "s/__TODO__/$T/" /srv/lab/llm.json
echo "$T" > /var/tmp/.lab_todo; jq length /srv/lab/history.json > /var/tmp/.lab_hlen
chmod 755 /srv/lab/chat.sh''', files={f'{L}/chat.sh': CHAT})
b.nt('길어진 대화가 거절될 때: 최근 대화만 보내기',
     SERVER + ' 이 문제의 `etude-mini` 는 컨텍스트 한도가 **600 토큰**입니다.\n\n'
     '`/srv/lab/chat.sh "질문"` 은 지금까지의 대화(`/srv/lab/history.json`, 메시지 목록)에 질문을 붙여 통째로 보내는 스크립트입니다. '
     '대화가 쌓여 이제 `bash /srv/lab/chat.sh "오늘 할 일 알려 줘"` 가 오류로 끝납니다. 오류 메시지를 확인하고 스크립트를 고치세요.\n\n'
     '- 보낼 때는 **첫 메시지(system, 비서 역할 지시)는 늘 남기고, 그 뒤로는 새 질문을 포함한 최근 메시지 6개만** 보냅니다(합쳐 7개).\n'
     '- `history.json` 에는 지금처럼 모든 대화를 계속 쌓습니다(지우거나 줄이지 않는다).\n\n'
     '고친 뒤 `bash /srv/lab/chat.sh "오늘 할 일 알려 줘"` 를 한 번 실행하세요.\n\n'
     '도움말: jq 에서 `.[0]` 은 첫 항목, `.[-6:]` 은 끝의 6개, `[.[0]] + .[-6:]` 은 둘을 이은 목록입니다.',
     '보낼 목록(/tmp/msgs.json)을 만드는 줄이나 요청 JSON 을 만드는 줄 중 한 곳에서 목록을 줄이면 됩니다.',
     "sed -i 's|jq --arg q \"$Q\" \\x27. + \\[{role: \"user\", content: $q}\\]\\x27 $H > /tmp/msgs.json|jq --arg q \"$Q\" \\x27. + [{role: \"user\", content: $q}] \\| [.[0]] + .[-6:]\\x27 $H > /tmp/msgs.json|' /srv/lab/chat.sh\n"
     'grep -n msgs.json /srv/lab/chat.sh\nbash /srv/lab/chat.sh "오늘 할 일 알려 줘"\n\n'
     '# 오류: context_length_exceeded. 대화 기록은 앱이 들고 다니므로 무엇을 보낼지도 앱이 정한다.\n'
     '# 역할 지시(system)는 남기고 오래된 대화를 덜어 낸다. 더 나아가면 옛 대화를 요약 한 줄로 바꿔 넣기도 한다',
     S2,
     [chk('고친 스크립트로 질문하면 답이 온다', f'q="오늘 할 일 알려 줘 $RANDOM"; [ "$(bash {L}/chat.sh "$q" 2>/dev/null)" = "오늘 할 일은 $(cat /var/tmp/.lab_todo) 입니다." ]'),
      chk('보낸 목록이 system 첫 메시지 + 최근 6개다',
          logq('[.[] | select(.status == 200)] | last | (.messages | length == 7 and .[0].role == "system" and (.[-1].content | test("오늘 할 일")))')),
      chk('history.json 에 대화를 계속 쌓는다', f'[ "$(jq length {L}/history.json)" -ge $(( $(cat /var/tmp/.lab_hlen) + 2 )) ]')])

# ---- 실습 3: 몰리면 429. SDK 재시도
ASK = '''from openai import OpenAI

# max_retries: 실패(429·5xx·연결 오류)했을 때 SDK 가 스스로 다시 보내는 횟수
client = OpenAI(max_retries=0)

with open('/srv/lab/questions.txt') as f:
    questions = [line.strip() for line in f if line.strip()]

for q in questions:
    r = client.chat.completions.create(model="etude-mini", messages=[{"role": "user", "content": q}])
    print(r.choices[0].message.content)
'''
S3 = setup(conf([{'if': {'last': 'user', 'match': '([0-9]+)번 문의'}, 'say': '{1}번 문의 답변 완료'}], rate={'requests': 3, 'per_s': 2}),
           r'''S=$(( 100 + RANDOM % 800 ))
for i in 1 2 3 4 5 6 7 8; do echo "$(( S + i ))번 문의를 처리해 주세요"; done > /srv/lab/questions.txt
for i in 1 2 3 4 5 6 7 8; do echo "$(( S + i ))번 문의 답변 완료"; done > /var/tmp/.lab_ans''', files={f'{L}/ask.py': ASK})
b.nt('요청이 몰리면 429: SDK 재시도 켜기',
     SERVER + ' 이 문제의 서버는 키마다 **2초에 3번**까지만 받고, 넘치면 `429 Too Many Requests` 와 함께 몇 초 뒤에 다시 보내라는 `Retry-After` 머리글을 돌려줍니다.\n\n'
     '`/srv/lab/ask.py` 는 `questions.txt` 의 문의 8개를 차례로 보내는 파이썬 스크립트입니다(OpenAI 공식 파이썬 SDK 사용). `python3 /srv/lab/ask.py` 로 돌리면 몇 개 답한 뒤 `RateLimitError` 로 멈춥니다.\n\n'
     '스크립트를 고쳐 **8개 모두 답을 받게** 하고, 고친 스크립트를 한 번 실행하세요. 질문을 빼거나 서버 설정을 바꾸면 안 됩니다.\n\n'
     '참고: SDK 는 429·5xx 를 받으면 서버가 알려 준 `Retry-After` 만큼(없으면 조금씩 늘리며) 기다렸다가 같은 요청을 다시 보내는 기능이 있습니다. '
     '스크립트에서는 그 기능이 꺼져 있습니다. 파이썬 파일은 `vi` 로 고치고, `#` 뒤는 주석입니다.',
     '클라이언트를 만드는 줄의 주석을 읽어 보세요.',
     "sed -i 's/OpenAI(max_retries=0)/OpenAI(max_retries=5)/' /srv/lab/ask.py\npython3 /srv/lab/ask.py\n\n"
     '# SDK 가 429 의 Retry-After 를 읽고 기다렸다가 다시 보낸다. 직접 짤 때도 같은 규칙: Retry-After 를 따르고, 없으면 지수 백오프 + 무작위 지연,\n'
     '# 횟수 상한을 둔다(끝없이 재시도하면 몰림이 더 심해진다). 400 처럼 다시 보내도 안 되는 오류는 재시도하지 않는다',
     S3,
     [chk('스크립트가 8개 모두 답을 받는다', f'[ "$(cd {L} && timeout 14 python3 ask.py 2>/dev/null)" = "$(cat /var/tmp/.lab_ans)" ]'),
      chk('질문 파일은 그대로 8개다', f'[ "$(grep -c 번 {L}/questions.txt)" = 8 ]'),
      chk('429 를 받고 다시 보내 성공했다', logq('(map(select(.status == 429)) | length > 0) and (map(select(.status == 200)) | length >= 8)'))])

# ---- 실습 4: 돌릴 때마다 바뀌는 분류
CLS = r'''#!/bin/bash
# inbox.txt 의 문의를 한 줄씩 분류해 "분류<TAB>문의" 로 찍는다
while IFS= read -r line; do
  jq -n --arg q "$line" '{
    model: "etude-mini",
    temperature: 1.0,
    messages: [
      {role: "system", content: "문의를 결제, 배송, 기타 중 하나로 분류한다. 분류 이름만 답한다."},
      {role: "user", content: $q}
    ]
  }' > /tmp/cls_req.json
  label=$(curl -s $OPENAI_BASE_URL/chat/completions -H "Authorization: Bearer $OPENAI_API_KEY" \
    -H "Content-Type: application/json" -d @/tmp/cls_req.json | jq -r '.choices[0].message.content')
  printf '%s\t%s\n' "$label" "$line"
done < /srv/lab/inbox.txt
'''
INBOX = [('환불', '어제 결제한 금액을 환불받고 싶어요', '결제'), ('카드', '카드 결제가 두 번 됐어요', '결제'),
         ('도착', '주문한 물건이 아직 도착하지 않았어요', '배송'), ('송장', '송장 번호가 조회되지 않아요', '배송'),
         ('비밀번호', '비밀번호를 바꾸는 방법을 알려 주세요', '기타'), ('탈퇴', '회원 탈퇴는 어디서 하나요', '기타')]
ORDER = {'결제': ['결제', '배송', '기타'], '배송': ['배송', '기타', '결제'], '기타': ['기타', '결제', '배송']}
S4 = setup(conf([{'if': {'last': 'user', 'match': k}, 'say': ORDER[lab]} for k, _, lab in INBOX]),
           'printf "%s\\n" ' + ' '.join(f'"{lab}\t{q}"' for _, q, lab in INBOX) + r''' | shuf -n 4 > /var/tmp/.lab_ans
cut -f2 /var/tmp/.lab_ans > /srv/lab/inbox.txt
chmod 755 /srv/lab/classify.sh''', files={f'{L}/classify.sh': CLS})
b.nt('돌릴 때마다 바뀌는 분류 고치기',
     SERVER + '\n\n`/srv/lab/classify.sh` 는 `inbox.txt` 의 문의를 결제·배송·기타 중 하나로 분류해 `분류<탭>문의` 로 찍습니다. '
     '그런데 같은 파일을 몇 번 돌려 보면 같은 문의의 분류가 바뀝니다.\n\n'
     '같은 문의에는 늘 같은(가장 그럴듯한) 분류가 나오도록 요청 설정을 고치고, 고친 스크립트의 출력을 `/srv/lab/labels.txt` 에 저장하세요.',
     '요청 JSON 에서 답을 고를 때의 무작위성을 정하는 값을 보세요.',
     "sed -i 's/temperature: 1.0,/temperature: 0,/' /srv/lab/classify.sh\nbash /srv/lab/classify.sh > /srv/lab/labels.txt\ncat /srv/lab/labels.txt\n\n"
     '# temperature 0: 매번 가장 그럴듯한 답만 고른다. 분류·추출처럼 정답이 하나인 일에 쓴다.\n'
     '# 진짜 모델은 0 이어도 아주 드물게 달라질 수 있어, 결과를 저장해 두고 seed 를 함께 주기도 한다',
     S4,
     [chk('labels.txt 가 맞다', f'[ "$(cat {L}/labels.txt)" = "$(cat /var/tmp/.lab_ans)" ]'),
      chk('세 번 돌려도 같은 결과다', f'for i in 1 2 3; do [ "$(bash {L}/classify.sh 2>/dev/null)" = "$(cat /var/tmp/.lab_ans)" ] || exit 1; done'),
      chk('요청의 temperature 가 0 이다', logq('[.[] | select(.status == 200)] | (length > 0 and all(.[-4:][]; .temperature == 0))'))])

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import plain
plain(b, {
    1: '''cat /srv/lab/pricing.txt
head -3 /srv/lab/yesterday.jsonl

# 성공한 요청만 "모델 입력토큰 출력토큰" 으로 뽑는다
jq -r 'select(.status == 200) | [.model, .prompt_tokens, .completion_tokens] | @tsv' /srv/lab/yesterday.jsonl > /tmp/ok.tsv
head -3 /tmp/ok.tsv

# 모델마다 토큰을 더해 가격표의 단가를 곱한다. 단가가 100만 토큰당이라 1000000 으로 나눈다
awk '$1 == "etude-mini" {i += $2; o += $3} END {printf "etude-mini %.2f\\n", (i * 0.50 + o * 1.50) / 1000000}' /tmp/ok.tsv > /srv/lab/cost.txt
awk '$1 == "etude-large" {i += $2; o += $3} END {printf "etude-large %.2f\\n", (i * 3.00 + o * 12.00) / 1000000}' /tmp/ok.tsv >> /srv/lab/cost.txt
cat /srv/lab/cost.txt

# 출력 단가가 입력보다 3~4배 비싸고, 큰 모델은 요청 수가 적어도 비용의 큰 몫을 차지한다''',
    2: '''bash /srv/lab/chat.sh "오늘 할 일 알려 줘"   # API 오류: 보낸 대화가 컨텍스트 한도를 넘었다

# 보낼 목록(msgs.json)에서만 첫 메시지와 끝의 6개를 남긴다. history.json 을 쌓는 줄은 그대로 둔다
```edit /srv/lab/chat.sh
 Q="$1"
-jq --arg q "$Q" '. + [{role: "user", content: $q}]' $H > /tmp/msgs.json
+jq --arg q "$Q" '. + [{role: "user", content: $q}] | [.[0]] + .[-6:]' $H > /tmp/msgs.json
 jq -n --slurpfile m /tmp/msgs.json '{model: "etude-mini", messages: $m[0]}' > /tmp/chat_req.json
```

bash /srv/lab/chat.sh "오늘 할 일 알려 줘"

# 오류: context_length_exceeded. 대화 기록은 앱이 들고 다니므로 무엇을 보낼지도 앱이 정한다.
# 역할 지시(system)는 남기고 오래된 대화를 덜어 낸다. 더 나아가면 옛 대화를 요약 한 줄로 바꿔 넣기도 한다''',
    3: '''# 429 를 받으면 SDK 가 기다렸다가 다시 보내게 횟수를 준다
```edit /srv/lab/ask.py
 # max_retries: 실패(429·5xx·연결 오류)했을 때 SDK 가 스스로 다시 보내는 횟수
-client = OpenAI(max_retries=0)
+client = OpenAI(max_retries=5)
```

python3 /srv/lab/ask.py

# SDK 가 429 의 Retry-After 를 읽고 기다렸다가 다시 보낸다. 직접 짤 때도 같은 규칙: Retry-After 를 따르고, 없으면 지수 백오프 + 무작위 지연,
# 횟수 상한을 둔다(끝없이 재시도하면 몰림이 더 심해진다). 400 처럼 다시 보내도 안 되는 오류는 재시도하지 않는다''',
    4: '''# temperature 가 높으면 답을 섞어 고른다. 0 이면 가장 그럴듯한 답만 고른다
```edit /srv/lab/classify.sh
     model: "etude-mini",
-    temperature: 1.0,
+    temperature: 0,
     messages: [
```

bash /srv/lab/classify.sh > /srv/lab/labels.txt
cat /srv/lab/labels.txt

# temperature 0: 매번 가장 그럴듯한 답만 고른다. 분류·추출처럼 정답이 하나인 일에 쓴다.
# 진짜 모델은 0 이어도 아주 드물게 달라질 수 있어, 결과를 저장해 두고 seed 를 함께 주기도 한다''',
})
