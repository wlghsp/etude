import sys, os, json; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from ai_lab import L, LOG, SERVER, put, conf, setup, logq
# 세트 1558: AI 단원 161(프롬프트와 구조화 출력) 첫 세트. 객관식 4 + 빈칸 1 + 순서 1 + 실습 2.
# 근거: 명세 docs/specs/spec_ai_category.md. LLM 답을 프로그램이 읽을 수 있게(JSON) 받는 법: 역할, JSON 모드, 코드 블록에 싸인 JSON.
# 샌드박스 linux-ai. 서버 규칙: JSON 모드(response_format)면 JSON 한 덩어리, 아니면 사람에게 하듯 글이나 ```json 코드 블록. 요청 기록에 response_format 종류가 남는다.
# 겹침: 1559(실습 2)는 답의 꼴을 정하는 라벨 목록, 검증·재요청, 프롬프트 주입.

FMT_DOCS = [{"title": "OpenAI API 문서: Structured Outputs / JSON mode", "url": "https://platform.openai.com/docs/guides/structured-outputs"}]
b = SetBuilder(1558, '프롬프트와 구조화 출력 1: 역할, JSON 모드, 코드 블록 걷어 내기',
               'LLM 의 답을 사람이 아니라 프로그램이 읽어야 할 때 필요한 기초를 익힙니다. 퀴즈로 system·user 역할, 예시를 넣는 프롬프트, JSON 모드가 보장하는 것과 못 하는 것, 추출 작업의 temperature 를 짚고, '
               'curl 로 장애 티켓을 JSON 으로 분류받아 jq 로 읽고, 코드 블록(```json)에 싸인 답 때문에 멈추는 파이썬 추출 스크립트를 고칩니다.',
               'linux-ai', 'AI', 161, 20, '🧾', FMT_DOCS, 1558)
b.use_case = '티켓 분류·메일에서 값 뽑기처럼 LLM 결과를 스크립트가 이어 받는 자동화를 만들 때, 답을 늘 같은 JSON 꼴로 받고 깨진 답에서 멈추지 않게 할 수 있어요.'

b.choice('system 메시지의 자리',
         '"답은 늘 JSON 으로, 키는 category·priority" 같은 규칙을 어디에 두는 것이 알맞나요?',
         '대화 내내 지켜야 하는 규칙과, 그때그때 바뀌는 입력을 나눠 보세요.',
         ['system 에, 입력은 user 에', 'user 메시지 맨 끝에 매번 붙여 쓰기', 'assistant 메시지로 미리 답해 두기', '요청마다 바뀌는 user 입력 앞에만'], 0,
         '역할·말투·출력 형식처럼 늘 지킬 규칙은 system(또는 developer) 메시지에, 처리할 입력은 user 메시지에 둡니다. 규칙과 입력이 섞이지 않아 관리가 쉽고, 입력 안의 글이 규칙인 척하는 것도 덜 먹힙니다. '
         'assistant 메시지는 앞선 답(또는 예시 답)을 담는 자리이고, 규칙을 user 입력에 섞으면 입력이 바뀔 때마다 규칙도 흔들립니다.')
b.choice('예시를 넣는 프롬프트',
         '분류 결과의 꼴이 들쭉날쭉합니다("네트워크", "network 문제", "NW"). 프롬프트에 "입력 → 답" 예시 두세 개를 넣으면 기대할 수 있는 효과는?',
         '모델은 앞에 나온 꼴을 따라 하려는 경향이 있습니다.',
         ['예시와 같은 꼴로 답하기 쉬워진다', '모델이 예시를 학습해 영구히 바뀐다', '컨텍스트 토큰이 줄어 비용이 줄어든다', '예시가 있으면 JSON 모드가 저절로 꺼진다'], 0,
         '예시를 넣는 것(few-shot)은 답의 꼴·라벨 이름을 맞추는 데 효과가 큽니다. 모델 자체가 학습되는 것이 아니라 그 요청 안에서만 따라 할 뿐이고, 예시만큼 입력 토큰이 늘어납니다. '
         '허용 라벨 목록을 system 에 적는 것과 함께 쓰면 더 안정적입니다(1559).')
b.choice('JSON 모드가 보장하는 것',
         '`response_format: {"type": "json_object"}`(JSON 모드)를 켰습니다. 이것만으로 보장되는 것은?',
         '"JSON 문법" 과 "내가 원하는 키·값" 은 다른 이야기입니다.',
         ['답이 JSON 문법에 맞는 글이다', '정해 둔 키가 빠짐없이 들어 있다', '값이 허용된 라벨 가운데 하나다', '숫자 값이 늘 정수로 들어 있다'], 0,
         'JSON 모드는 문법에 맞는 JSON 을 돌려주게 할 뿐, 키 이름·필수 키·값의 범위까지 맞춰 주지는 않습니다. 그래서 받은 뒤 코드로 검사하고, 어긋나면 다시 요청하거나 실패로 처리합니다. '
         '스키마를 함께 주는 Structured Outputs(json_schema)는 키·타입까지 맞추지만, 업무 규칙(예: 금액이 0 보다 크다)은 여전히 코드가 확인합니다.')
b.choice('값 뽑기 작업의 temperature',
         '메일에서 거래처·금액·기한을 뽑아 JSON 으로 받는 배치입니다. temperature 는 어떻게 두는 것이 알맞나요?',
         '같은 메일을 다시 돌렸을 때 결과가 달라져도 괜찮은 작업인지 생각해 보세요.',
         ['0 에 가깝게 두어 늘 같게', '1.5 이상으로 올려 다양하게', '요청마다 무작위로 바꿔서', '값 뽑기에서는 의미가 없다'], 0,
         '추출·분류처럼 정답이 하나인 작업은 temperature 를 0 에 가깝게 두어 같은 입력에 같은 결과가 나오게 합니다(1551 의 분류 실습과 같은 이유). '
         '높은 temperature 는 문구를 다양하게 만들 때 쓰며, 추출에서는 값이 흔들리고 꼴이 깨질 가능성만 커집니다.')
b.fill('JSON 모드로 부르기',
       '파이썬 SDK 로 JSON 모드를 켜고, 받은 글을 파이썬 사전으로 바꾸는 코드입니다. 빈칸을 채우세요.',
       '응답 꼴을 정하는 매개변수 이름과, JSON 글을 읽는 함수입니다.',
       'r = client.chat.completions.create(model="etude-mini", messages=messages,\n                                   {0}={"type": "json_object"}, temperature=0)\ndata = json.{1}(r.choices[0].message.content)',
       ['response_format', 'loads', 'output_type', 'dumps', 'format', 'load'], [0, 1],
       'JSON 모드는 `response_format={"type": "json_object"}` 로 켭니다. 받은 답은 글(str)이므로 `json.loads` 로 사전으로 바꿉니다. '
       '`json.dumps` 는 반대로 사전을 글로, `json.load` 는 파일에서 읽습니다. 바꾼 뒤에는 필요한 키와 값을 코드로 확인합니다.')
b.order('LLM 으로 값을 뽑아 저장하기',
        '메일 한 통에서 LLM 으로 값을 뽑아 DB 에 넣기까지, 안전한 순서로 놓으세요.',
        '모델의 답은 받은 그대로 믿지 않습니다.',
        ['필요한 키와 값의 범위를 코드로 확인한다',
         '규칙은 system, 메일은 user 에 넣어 JSON 모드로 보낸다',
         '확인을 통과한 값만 DB 에 넣는다',
         '받은 글을 json.loads 로 읽는다'],
        [1, 3, 0, 2],
        '요청(system 규칙 + user 입력, JSON 모드) → 글을 JSON 으로 읽기 → 키·값 검사 → 통과한 것만 저장. 읽기나 검사에서 실패하면 오류를 알려 주며 한 번 다시 묻거나, 사람이 볼 목록으로 넘깁니다(1559).')

# ---- 실습 1: curl + JSON 모드로 티켓 분류
TICKETS = [('db-01 서버 디스크 사용률이 97% 입니다. 로그가 계속 쌓이고 있어요.', 'storage', 'high'),
           ('새로 온 직원이 VPN 에 접속하지 못합니다. 내일 첫 출근이에요.', 'network', 'medium'),
           ('사내 위키 로그인 화면 글자가 조금 깨져 보입니다.', 'auth', 'low'),
           ('결제 API 응답이 5초 넘게 걸리고 시간 초과가 늘고 있습니다.', 'network', 'high')]
SYS1 = '너는 장애 티켓 분류기다. 답은 JSON 하나로만 한다. 키: category(storage, network, auth, other 가운데 하나), priority(high, medium, low 가운데 하나).'
PROSE = {'storage': '디스크가 거의 다 찬 상황으로 보입니다. 저장 공간 쪽 문제이고 꽤 급해 보여요. 오래된 로그부터 정리해 보세요.',
         'network': '접속·연결 쪽 문제로 보입니다. 상황에 따라 급할 수도 있으니 네트워크 담당에게 먼저 알려 주세요.',
         'auth': '로그인 화면 문제로 보이는데, 급한 일은 아닌 것 같습니다.'}
RULES1 = []
for t, c, p in TICKETS:
    key = t.split()[0]
    RULES1.append({'if': {'json': True, 'match': key}, 'say': json.dumps({'category': c, 'priority': p})})
    RULES1.append({'if': {'json': False, 'match': key}, 'say': PROSE[c]})
PICK1 = r'''import random
T = %s
t, c, p = random.choice(T)
open('/srv/lab/ticket.txt', 'w').write(t + '\n')
open('/var/tmp/.lab_cat', 'w').write(c)
open('/var/tmp/.lab_pri', 'w').write(p)
''' % repr(TICKETS)
S1 = setup(conf(RULES1), put('/var/tmp/.g.py', PICK1) + ' && python3 /var/tmp/.g.py && rm -f /var/tmp/.g.py', files={f'{L}/system.txt': SYS1 + '\n'})
b.nt('티켓을 JSON 으로 분류받기',
     SERVER + '\n\n'
     '`/srv/lab/ticket.txt` 의 장애 티켓을 분류해 `/srv/lab/result.json` 에 저장하려 합니다. 시스템 프롬프트는 `/srv/lab/system.txt` 에 있습니다(키 category·priority 의 JSON 으로 답하라는 규칙).\n\n'
     '1. 먼저 system.txt 를 system 메시지, 티켓을 user 메시지로 해서 `etude-mini` 에 보내 보세요. 사람에게 하듯 글로 답합니다(프롬프트에 "JSON 으로" 라고 써도 모델이 늘 지키지는 않습니다).\n'
     '2. 같은 요청에 `"response_format": {"type": "json_object"}` 를 더해 JSON 모드로 보내고, 답(`choices[0].message.content`)을 `/srv/lab/result.json` 에 저장하세요. `jq .category /srv/lab/result.json` 이 값을 읽어야 합니다.\n\n'
     'jq 도움말: `jq -n --rawfile s 파일 --rawfile t 파일 \'{model: "etude-mini", messages: [{role: "system", content: $s}, {role: "user", content: $t}]}\'` 로 본문을 만들고, '
     '`+ {response_format: {type: "json_object"}}` 를 붙이면 키가 더해집니다. 답 글을 그대로 파일로: `jq -r \'.choices[0].message.content\'`.',
     'JSON 모드를 켜면 답 글 자체가 JSON 입니다. jq -r 로 꺼내 파일에 쓰면 그 파일을 다시 jq 로 읽을 수 있습니다.',
     r'''cd /srv/lab
jq -n --rawfile s system.txt --rawfile t ticket.txt '{model: "etude-mini", messages: [{role: "system", content: $s}, {role: "user", content: $t}]}' > /tmp/req.json
curl -s $OPENAI_BASE_URL/chat/completions -H "Authorization: Bearer $OPENAI_API_KEY" -H "Content-Type: application/json" -d @/tmp/req.json | jq -r '.choices[0].message.content'   # 글로 답한다
jq '. + {response_format: {type: "json_object"}}' /tmp/req.json > /tmp/req_json.json
curl -s $OPENAI_BASE_URL/chat/completions -H "Authorization: Bearer $OPENAI_API_KEY" -H "Content-Type: application/json" -d @/tmp/req_json.json \
  | jq -r '.choices[0].message.content' > result.json
jq . result.json

# 프롬프트의 "JSON 으로" 는 부탁이고, JSON 모드는 API 차원의 약속이다(문법만). 키·값이 맞는지는 받은 쪽이 확인한다''',
     S1,
     [chk('result.json 의 category·priority 가 맞다', f'jq -e --arg c "$(cat /var/tmp/.lab_cat)" --arg p "$(cat /var/tmp/.lab_pri)" \'.category == $c and .priority == $p\' {L}/result.json'),
      chk('티켓을 JSON 모드로 보냈다', logq('any(.[]; .path == "/v1/chat/completions" and .status == 200 and .response_format == "json_object" and ([.messages[]? | select(.role == "system") | .content | strings] | join(" ") | contains("분류기")))'))])

# ---- 실습 2: 코드 블록에 싸인 JSON
MAILS = [('acme', '안녕하세요, 에이크미입니다. 12월 클라우드 사용료 1,250,000원 청구서를 보내 드립니다. 납부 기한은 2027-01-10 입니다.', 'ACME', 1250000, '2027-01-10'),
         ('blue', '블루네트웍스 회선 요금 안내: 이번 달 금액 330,000원, 2026-12-31 까지 입금 부탁드립니다.', 'BlueNetworks', 330000, '2026-12-31'),
         ('cobalt', '코발트보안 백신 연간 구독 갱신 금액은 2,400,000원이며 기한은 2027-01-20 입니다.', 'CobaltSec', 2400000, '2027-01-20')]
SYS2 = '메일에서 거래처(vendor, 영문 이름), 금액(amount, 원 단위 정수), 기한(due, YYYY-MM-DD)을 뽑아 JSON 하나로 답한다.'
RULES2 = []
for _, text, v, a, d in MAILS:
    js = json.dumps({'vendor': v, 'amount': a, 'due': d})
    key = text.split()[0].rstrip(',')
    RULES2.append({'if': {'json': True, 'match': key}, 'say': js})
    RULES2.append({'if': {'json': False, 'match': key}, 'say': '메일에서 뽑은 값입니다.\n\n```json\n' + json.dumps({'vendor': v, 'amount': a, 'due': d}, indent=2) + '\n```'})
EXTRACT = '''import csv, glob, json
from openai import OpenAI

SYSTEM = %r
client = OpenAI()
rows = []
for path in sorted(glob.glob('/srv/lab/mails/*.txt')):
    r = client.chat.completions.create(model="etude-mini", temperature=0, messages=[
        {"role": "system", "content": SYSTEM},
        {"role": "user", "content": open(path).read()}])
    text = r.choices[0].message.content
    data = json.loads(text)            # 여기서 멈춘다
    rows.append([data["vendor"], data["amount"], data["due"]])

with open('/srv/lab/invoices.csv', 'w', newline='') as f:
    w = csv.writer(f)
    w.writerow(["vendor", "amount", "due"])
    w.writerows(rows)
print(len(rows), "rows")
''' % SYS2
EXP_CSV = 'vendor,amount,due\r\n' + ''.join(f'{v},{a},{d}\r\n' for _, _, v, a, d in sorted(MAILS))  # csv.writer 의 줄 끝은 \r\n
S2 = setup(conf(RULES2), put('/var/tmp/.lab_csv', EXP_CSV), files={**{f'{L}/mails/{n}.txt': t + '\n' for n, t, *_ in MAILS}, f'{L}/extract.py': EXTRACT})
b.nt('```json 으로 싸인 답 때문에 멈추는 스크립트',
     SERVER + '\n\n'
     '`python3 /srv/lab/extract.py` 는 `/srv/lab/mails/` 의 청구 메일마다 거래처·금액·기한을 LLM 으로 뽑아 `/srv/lab/invoices.csv` 에 쓰는 스크립트인데, `json.loads` 에서 `JSONDecodeError` 로 멈춥니다. '
     '`text` 를 찍어 보면 모델이 사람에게 보여 주듯 설명 한 줄과 ` ```json ` 코드 블록으로 답하고 있습니다.\n\n'
     '스크립트를 고쳐 세 메일 모두 csv 에 들어가게 하세요. 방법은 둘 다 실무에서 씁니다: **JSON 모드를 켜거나**(1번 실습), 받은 글에서 첫 `{` 부터 마지막 `}` 까지만 잘라 읽기. 채점은 csv 를 지우고 스크립트를 다시 돌려 봅니다.\n\n'
     '파이썬 도움말: `text[text.find("{"): text.rfind("}") + 1]` 은 첫 `{` 부터 마지막 `}` 까지의 글이다.',
     'JSON 모드는 create(...) 에 response_format={"type": "json_object"} 를 더하면 됩니다. 두 방법을 함께 써도 됩니다.',
     r'''python3 - <<'EOF'
p = '/srv/lab/extract.py'
s = open(p).read()
s = s.replace('model="etude-mini", temperature=0, messages=[', 'model="etude-mini", temperature=0, response_format={"type": "json_object"}, messages=[')
open(p, 'w').write(s)
EOF
python3 /srv/lab/extract.py && cat /srv/lab/invoices.csv

# JSON 모드가 없는 모델·API 도 있어 "중괄호 부분만 자르기" 를 함께 두기도 한다. 어느 쪽이든 읽은 뒤 키·값 검사는 따로 한다''',
     S2,
     [chk('스크립트를 다시 돌리면 세 메일이 csv 에 들어간다', f'rm -f {L}/invoices.csv && (cd {L} && timeout 30 python3 extract.py >/dev/null 2>&1) && diff -q {L}/invoices.csv /var/tmp/.lab_csv >/dev/null'),
      chk('메일마다 LLM 에 물어 뽑았다', logq('(map(select(.path == "/v1/chat/completions" and .status == 200)) | length) >= 3'))])

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import plain
plain(b, {
    8: '''# response_format 을 주면 ```json 표식 없이 JSON 만 온다
```edit /srv/lab/extract.py
 for path in sorted(glob.glob('/srv/lab/mails/*.txt')):
-    r = client.chat.completions.create(model="etude-mini", temperature=0, messages=[
+    r = client.chat.completions.create(model="etude-mini", temperature=0, response_format={"type": "json_object"}, messages=[
         {"role": "system", "content": SYSTEM},
```

python3 /srv/lab/extract.py && cat /srv/lab/invoices.csv

# JSON 모드가 없는 모델·API 도 있어 "중괄호 부분만 자르기" 를 함께 두기도 한다. 어느 쪽이든 읽은 뒤 키·값 검사는 따로 한다''',
})
