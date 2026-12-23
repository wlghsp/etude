import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from ai_lab import L, LOG, DOCS, SERVER, put, conf, setup, logq
# 세트 1550: AI 단원 160(LLM API 기초) 첫 세트. 객관식 4 + 빈칸 1 + 순서 1 + 실습 3.
# 근거: 2026-12-17 Jiho "AI 분야를 빼놓고 갈수는 없을듯" → 제안 "진행". 명세 docs/specs/spec_ai_category.md.
# 샌드박스 linux-ai: 실습용 가짜 LLM 서버. 이 서버의 토큰 규칙(한글 글자·영어 단어·숫자 한 자리·기호 하나가 1토큰)은 진짜 토크나이저와 다르다.
#   그래서 퀴즈는 "토큰이 단위다, 한국어가 더 든다, 입력+출력이 한도 안에 들어야 한다" 처럼 공급자에 상관없는 사실만 묻고, 숫자 계산은 문제에 준 값으로 한다.
# 실습은 curl·jq 로 API 를 직접 부른다. jq -n --arg, jq -r, -d @파일 은 이 분야에서 처음 나오므로 설명에서 한 줄로 소개한다.
# 겹침: 새 분야라 기존 세트 없음. 1551(같은 단원 실습 2)은 비용 계산·컨텍스트 초과·429 재시도·temperature 재현을 다룬다.

CURL = ('curl -s $OPENAI_BASE_URL/chat/completions -H "Authorization: Bearer $OPENAI_API_KEY" '
        '-H "Content-Type: application/json" -d @/tmp/req.json')

b = SetBuilder(1550, 'LLM API 기초 1: 첫 호출, 토큰, 잘린 답',
               '채팅 API 를 curl 로 직접 불러 봅니다. 요청 JSON(model·messages)을 만들고 응답에서 답 글과 사용량(usage)을 꺼내고, '
               '같은 뜻의 한국어·영어 글이 토큰을 얼마나 다르게 쓰는지 세어 보고, max_tokens 때문에 중간에 끊긴 답을 finish_reason 으로 알아채 고칩니다. '
               '퀴즈로 토큰·컨텍스트 한도·temperature·비용 어림을 먼저 짚습니다.',
               'linux-ai', 'AI', 160, 10, '🤖', DOCS, 1550)
b.use_case = '사내 도구에 LLM API 를 붙일 때, 요청·응답 모양과 토큰이 요금·길이 한도를 정한다는 것을 알고 첫 연동과 장애 확인을 직접 할 수 있어요.'

b.choice('요금과 길이 한도를 세는 단위',
         'LLM API 의 요금과 "한 번에 넣을 수 있는 길이" 를 셀 때 쓰는 단위는 무엇인가요?',
         '응답의 usage 항목에 무엇이 적혀 있는지 떠올려 보세요.',
         ['토큰 수', '글자 수', '단어 수', '요청 횟수'], 0,
         '요금과 컨텍스트 한도는 모두 토큰으로 셉니다. 응답의 `usage` 에 입력(prompt_tokens)·출력(completion_tokens) 토큰이 나옵니다. '
         '토큰은 글자나 단어와 1:1 이 아니어서, 같은 뜻이라도 언어와 표기에 따라 토큰 수가 달라집니다(보통 한국어가 영어보다 많이 듭니다). '
         '요청 횟수로 매기는 한도(분당 요청 수)도 있지만 요금과 길이는 토큰 기준입니다.')
b.choice('한도 8,000 토큰 모델이 요청을 거절했다',
         '컨텍스트 한도가 8,000 토큰인 모델에, 쌓인 대화 기록 7,500 토큰을 보내면서 max_tokens 를 1,000 으로 주었더니 '
         '`context_length_exceeded` 오류가 났습니다. 바로 할 수 있는 조치로 맞는 것은?',
         '입력과 출력이 함께 들어가야 하는 자리가 몇 토큰인지 더해 보세요.',
         ['오래된 대화나 max_tokens 를 줄인다',
          'temperature 를 0 으로 낮춰 답을 줄인다',
          '몇 초 기다렸다가 같은 요청을 다시 보낸다',
          'stream 을 켜서 답을 조각으로 나눠 받는다'], 0,
         '입력 7,500 + 답 자리 1,000 = 8,500 이라 한도 8,000 을 넘습니다. 대화 앞부분을 잘라 내거나(요약해 넣기도 한다) max_tokens 를 줄여야 합니다. '
         'temperature 는 답의 무작위성일 뿐 길이 한도와 상관없고, 같은 요청을 다시 보내도 같은 이유로 거절됩니다. '
         'stream 은 받는 방식만 바꿀 뿐 토큰 수는 그대로입니다.')
b.choice('늘 같은 답이 필요할 때',
         '문의 글을 "결제·배송·기타" 셋 중 하나로 분류하는 배치 작업입니다. 같은 글을 다시 돌리면 같은 분류가 나와야 합니다. 요청에 줄 설정으로 맞는 것은?',
         '답을 고를 때 무작위성을 정하는 값이 무엇인지 떠올려 보세요.',
         ['temperature 를 0 으로 둔다', 'max_tokens 를 크게 둔다', 'stream 을 켜 둔다', '더 큰 모델로 바꾼다'], 0,
         'temperature 는 다음 토큰을 고를 때의 무작위성입니다. 0 이면 가장 그럴듯한 쪽만 골라 같은 입력에 거의 같은 답이 나옵니다(진짜 모델은 0 이어도 아주 드물게 달라질 수 있어 seed 를 함께 주기도 한다). '
         'max_tokens 는 답 길이의 상한, stream 은 받는 방식이고, 큰 모델도 temperature 가 높으면 답이 흔들립니다.')
b.choice('하루 비용 어림',
         '가격표: 입력 100만 토큰당 0.5달러, 출력 100만 토큰당 1.5달러. 하루 20,000 번 호출하고, 한 번에 평균 입력 1,500 토큰·출력 300 토큰을 씁니다. 하루 비용은?',
         '입력과 출력을 따로 곱한 뒤 더하세요. 100만 = 1,000,000 입니다.',
         ['24달러', '18달러', '54달러', '15달러'], 0,
         '입력 20,000 × 1,500 = 3,000만 토큰 → 30 × 0.5 = 15달러, 출력 20,000 × 300 = 600만 토큰 → 6 × 1.5 = 9달러, 합 24달러입니다. '
         '18달러는 모두 입력 가격으로, 54달러는 모두 출력 가격으로 센 값이고, 15달러는 입력만 센 값입니다. 출력 단가가 보통 더 비싸서 답 길이를 줄이는 것이 비용에 크게 듭니다.')
b.fill('curl 요청 머리글',
       'API 키를 머리글에 실어 채팅 API 를 부르는 curl 명령입니다. 빈칸을 채우세요.',
       '키 앞에 붙는 인증 방식 이름과, 본문이 JSON 이라는 표시입니다.',
       'curl -s $OPENAI_BASE_URL/chat/completions \\\n  -H "Authorization: {0} $OPENAI_API_KEY" \\\n  -H "Content-Type: {1}" \\\n  -d \'{"model": "etude-mini", "messages": [{"role": "user", "content": "안녕"}]}\'',
       ['Bearer', 'application/json', 'Basic', 'text/plain', 'Token', 'application/x-www-form-urlencoded'], [0, 1],
       'OpenAI 형식 API 는 `Authorization: Bearer <키>` 머리글로 키를 받습니다. 본문은 JSON 이므로 `Content-Type: application/json` 입니다. '
       '`Basic` 은 아이디:비밀번호를 base64 로 싣는 다른 방식이고, form 형식으로 보내면 서버가 본문을 JSON 으로 읽지 못합니다.')
b.order('대화를 이어 가는 순서',
        '채팅 API 는 앞 대화를 기억하지 않습니다(요청마다 독립). 사용자의 두 번째 질문에 앞 대화를 이어서 답하게 하려면 앱이 할 일을 순서대로 놓으세요.',
        '서버가 아니라 앱이 기록을 들고 다닌다는 점에서 시작하세요.',
        ['응답의 choices[0].message(assistant 답)를 messages 끝에 붙인다',
         '첫 질문을 role user 로 messages 에 넣어 요청을 보낸다',
         '쌓인 messages 전체를 담아 다시 요청을 보낸다',
         '두 번째 질문을 role user 로 messages 끝에 붙인다'],
        [1, 0, 3, 2],
        '서버는 요청 하나만 보고 답하므로 앞 대화는 앱이 messages 에 쌓아 매번 함께 보냅니다: 첫 질문 → 답을 assistant 로 붙임 → 두 번째 질문을 붙임 → 전체를 다시 보냄. '
        '그래서 대화가 길어질수록 입력 토큰(비용)이 늘고 언젠가 컨텍스트 한도에 닿습니다(1551 에서 다룬다).')

# ---- 실습 1: 첫 호출. 질문 파일의 사번에 따라 답이 정해진다
S1 = setup(conf([{'if': {'last': 'user', 'match': '사번 ([0-9]+)'}, 'say': '사번 {1} 님의 오늘 확인 코드는 __CODE__ 입니다.'},
                 {'if': {'last': 'user', 'match': '^안녕'}, 'say': '안녕하세요! 실습 서버입니다.'}]),
           r'''ID=$(( 10000 + RANDOM % 89999 )); CODE="K$(( 100 + RANDOM % 899 ))-$(( 10 + RANDOM % 89 ))"
sed -i "s/__CODE__/$CODE/" /srv/lab/llm.json
echo "사번 $ID 의 오늘 확인 코드를 알려 주세요." > /srv/lab/question.txt
echo "사번 $ID 님의 오늘 확인 코드는 $CODE 입니다." > /var/tmp/.lab_ans''')
b.nt('첫 API 호출: 질문 보내고 답만 저장하기',
     SERVER + '\n\n`/srv/lab/question.txt` 의 질문을 모델 `etude-mini` 에 user 메시지로 그대로 보내고, 응답에서 **답 글만** `/srv/lab/answer.txt` 에 저장하세요.\n\n'
     '도움말(이 분야에서 처음 쓰는 도구):\n'
     '- 요청 JSON 만들기: `jq -n --arg q "글" \'{model: "etude-mini", messages: [{role: "user", content: $q}]}\' > /tmp/req.json` — `--arg` 로 넘긴 값은 따옴표·줄바꿈이 있어도 JSON 문자열로 바르게 들어갑니다. 파일 내용은 `"$(cat 파일)"` 로 넘깁니다.\n'
     f'- 보내기: `{CURL}` — `-d @파일` 은 파일 내용을 본문으로 보냅니다.\n'
     '- 응답 읽기: 응답 JSON 끝에 `| jq .` 을 붙이면 보기 좋게, `| jq -r \'.경로\'` 는 그 값만 따옴표 없이 꺼냅니다.\n\n'
     '연습으로 먼저 `안녕` 을 보내 응답 JSON 전체를 보고, 답 글이 어디 있는지 찾아보세요.',
     '응답의 `choices` 는 목록입니다. 첫 번째 항목 안의 message 를 보세요.',
     'jq -n --arg q "$(cat /srv/lab/question.txt)" \'{model: "etude-mini", messages: [{role: "user", content: $q}]}\' > /tmp/req.json\n'
     + CURL + ' | jq -r \'.choices[0].message.content\' > /srv/lab/answer.txt\ncat /srv/lab/answer.txt\n\n'
     '# 답 글은 choices[0].message.content, 사용량은 usage 에 있다',
     S1,
     [chk('답 파일이 있다', f'[ -s {L}/answer.txt ]'),
      chk('저장한 글이 서버의 답과 같다(따옴표·JSON 없이 글만)', f'[ "$(cat {L}/answer.txt)" = "$(cat /var/tmp/.lab_ans)" ]'),
      chk('etude-mini 가 질문 파일 그대로의 user 메시지를 받았다',
          f'[ -s {LOG} ] && jq -se --rawfile q {L}/question.txt \'any(.[]; .status == 200 and .model == "etude-mini" and .messages[-1].role == "user" and .messages[-1].content == ($q | rtrimstr("\\n")))\' {LOG} >/dev/null')])

# ---- 실습 2: 같은 뜻의 한국어·영어 안내문 토큰 세기
PAIRS = [
    ('오늘 밤 열한 시부터 새벽 한 시까지 결제 서버 점검이 있습니다. 그동안 카드 결제가 되지 않습니다.',
     'Payment servers will be under maintenance from 11 PM to 1 AM tonight. Card payments will not work during this time.'),
    ('비밀번호를 다섯 번 틀리면 계정이 삼십 분 동안 잠깁니다. 잠긴 동안에는 관리자에게 문의하세요.',
     'If you enter a wrong password five times, your account will be locked for thirty minutes. Contact an administrator while it is locked.'),
    ('새 버전 배포는 내일 오전 열 시에 시작합니다. 배포 중에는 화면이 잠깐 느려질 수 있습니다.',
     'Deployment of the new version starts tomorrow at 10 AM. Screens may be slow for a moment during the deployment.'),
]
S2 = setup(conf([]), 'N=$(( RANDOM % 3 ))\n' + ''.join(
    f'if [ $N = {i} ]; then {put(L + "/notice_ko.txt", ko + chr(10))}; {put(L + "/notice_en.txt", en + chr(10))}; fi\n' for i, (ko, en) in enumerate(PAIRS)),
    after=r'''for f in ko en; do jq -Rs '{text: .}' /srv/lab/notice_$f.txt | curl -sf http://127.0.0.1:8080/tokenize -d @- | jq -r .count > /var/tmp/.lab_$f; done
grep -qxE '[0-9]+' /var/tmp/.lab_ko && grep -qxE '[0-9]+' /var/tmp/.lab_en''')
b.nt('한국어와 영어의 토큰 수 비교',
     SERVER + '\n\n같은 내용의 안내문이 한국어(`/srv/lab/notice_ko.txt`)와 영어(`/srv/lab/notice_en.txt`)로 있습니다. '
     '이 서버의 토큰 세기 API 로 두 파일의 토큰 수를 세어 `/srv/lab/tokens.txt` 에 아래처럼 두 줄로 저장하세요(숫자는 센 값).\n\n'
     '```\nko 12\nen 7\n```\n\n'
     '토큰 세기 API: `POST http://127.0.0.1:8080/tokenize` 에 `{"text": "글"}` 을 보내면 `{"count": 토큰 수, "tokens": [...]}` 이 옵니다(이 서버는 키가 필요 없음). '
     '파일 전체를 JSON 문자열로 만들려면 `jq -Rs \'{text: .}\' 파일` 을 씁니다(`-R` 은 글을 그대로, `-s` 는 여러 줄을 하나로 읽는다). '
     'curl 은 `-d @-` 로 앞 명령의 출력을 본문으로 받습니다.\n\n'
     '이 서버는 한글 한 글자, 영어 단어 하나, 숫자 한 자리, 기호 하나를 각각 토큰 하나로 셉니다. 진짜 모델의 토크나이저는 규칙이 다르지만 "같은 뜻이면 한국어가 토큰을 더 쓴다" 는 경향은 같습니다.',
     '`tokens` 목록도 함께 보면 무엇을 한 토큰으로 셌는지 보입니다.',
     'for f in ko en; do\n  n=$(jq -Rs \'{text: .}\' /srv/lab/notice_$f.txt | curl -s http://127.0.0.1:8080/tokenize -d @- | jq -r .count)\n  echo "$f $n"\ndone > /srv/lab/tokens.txt\ncat /srv/lab/tokens.txt\n\n'
     '# 같은 뜻인데 한국어 쪽 토큰이 더 많다 = 같은 일을 시켜도 입력 비용과 컨텍스트 사용량이 더 든다',
     S2,
     [chk('두 줄이다', f'[ "$(grep -c . {L}/tokens.txt)" = 2 ]'),
      chk('ko 줄의 값이 맞다', f'grep -qx "ko $(cat /var/tmp/.lab_ko)" {L}/tokens.txt'),
      chk('en 줄의 값이 맞다', f'grep -qx "en $(cat /var/tmp/.lab_en)" {L}/tokens.txt')])

# ---- 실습 3: max_tokens 때문에 끊기는 요약
SUMMARY = ('__ID__ 장애는 디스크가 가득 차 결제 서버의 로그 쓰기가 멈추면서 시작됐습니다. 담당자가 오래된 로그를 지우고 서비스를 다시 띄워 사십 분 만에 복구했습니다. '
           '재발을 막으려고 로그 보관 기간을 칠 일로 줄이고 디스크 사용량 알림을 팔십 퍼센트에 걸었습니다.')
SUMSH = r'''#!/bin/bash
# 장애 보고서(/srv/lab/report.txt)를 요약해 달라고 요청하고 답 글을 찍는다
jq -n --rawfile r /srv/lab/report.txt '{
  model: "etude-mini",
  max_tokens: 20,
  messages: [
    {role: "system", content: "장애 보고서를 세 문장으로 요약한다."},
    {role: "user", content: $r}
  ]
}' > /tmp/sum_req.json
curl -s $OPENAI_BASE_URL/chat/completions -H "Authorization: Bearer $OPENAI_API_KEY" \
  -H "Content-Type: application/json" -d @/tmp/sum_req.json > /tmp/sum_res.json
jq -r '.choices[0].message.content' /tmp/sum_res.json
'''
S3 = setup(conf([{'if': {'system': '요약'}, 'say': SUMMARY}]),
           r'''ID="INC-$(( 1000 + RANDOM % 8999 ))"
sed -i "s/__ID__/$ID/" /srv/lab/llm.json
chmod 755 /srv/lab/summarize.sh
printf '%s\n' "[$ID] 03:12 결제 서버 응답 없음 알림" "03:15 디스크 사용률 100%, 로그 쓰기 실패 확인" "03:40 오래된 로그 삭제, 서비스 재시작" "03:52 정상 응답 확인" > /srv/lab/report.txt
jq -r '.rules[0].say' /srv/lab/llm.json > /var/tmp/.lab_sum''',
           files={f'{L}/summarize.sh': SUMSH})
b.nt('중간에 끊기는 요약 고치기',
     SERVER + '\n\n`/srv/lab/summarize.sh` 는 장애 보고서를 요약해 달라고 요청하는 스크립트인데, 실행하면 요약이 문장 중간에서 끊깁니다.\n\n'
     '1. 스크립트를 실행하고 응답 전체(`/tmp/sum_res.json`)를 보세요. 답이 왜 끝났는지 알려 주는 `finish_reason` 값을 `/srv/lab/reason.txt` 에 저장하세요.\n'
     '2. 요약 전체가 오도록 `summarize.sh` 를 고치세요. 비용 상한으로 쓰는 답 길이 상한(`max_tokens`)은 지우지 말고 **200 이하**로 두세요.\n'
     '3. 고친 스크립트의 출력을 `/srv/lab/summary.txt` 에 저장하세요.\n\n'
     '응답의 `usage.completion_tokens` 는 답에 쓴 토큰 수입니다. 파일은 `vi` 나 `sed -i \'s/옛/새/\' 파일` 로 고칩니다.',
     '끊긴 답과 끝까지 간 답은 finish_reason 이 다릅니다. 요약 전체가 몇 토큰인지는 /tokenize 로 셀 수 있습니다.',
     'bash /srv/lab/summarize.sh\njq -r \'.choices[0].finish_reason\' /tmp/sum_res.json > /srv/lab/reason.txt   # length: max_tokens 에서 잘렸다\n'
     'sed -i \'s/max_tokens: 20,/max_tokens: 200,/\' /srv/lab/summarize.sh\nbash /srv/lab/summarize.sh > /srv/lab/summary.txt\njq -r \'.choices[0].finish_reason\' /tmp/sum_res.json   # stop: 답을 다 썼다\n\n'
     '# max_tokens 는 답 길이(=출력 비용)의 상한이다. 너무 작으면 답이 잘리고 finish_reason 이 length 가 된다',
     S3,
     [chk('reason.txt 에 처음 끝난 이유가 있다', f'[ "$(tr -d "[:space:]" < {L}/reason.txt)" = length ]'),
      chk('summary.txt 가 요약 전체다', f'[ "$(cat {L}/summary.txt)" = "$(cat /var/tmp/.lab_sum)" ]'),
      chk('고친 스크립트가 요약 전체를 받는다', f'[ "$(bash {L}/summarize.sh 2>/dev/null)" = "$(cat /var/tmp/.lab_sum)" ]'),
      chk('마지막 요청의 max_tokens 가 200 이하다', logq('[.[] | select(.status == 200)] | last | (.max_tokens // 99999) <= 200'))])

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    8: EX + '''# 토큰 세기 API 에 파일을 하나씩 보내 count 를 읽는다
jq -Rs '{text: .}' /srv/lab/notice_ko.txt | curl -s http://127.0.0.1:8080/tokenize -d @- | jq .count
jq -Rs '{text: .}' /srv/lab/notice_en.txt | curl -s http://127.0.0.1:8080/tokenize -d @- | jq .count
# 화면에 나온 두 숫자를 적는다
echo "ko 41" > /srv/lab/tokens.txt
echo "en 24" >> /srv/lab/tokens.txt

# 같은 뜻인데 한국어 쪽 토큰이 더 많다 = 같은 일을 시켜도 입력 비용과 컨텍스트 사용량이 더 든다''',
    9: '''bash /srv/lab/summarize.sh
# 답이 끝난 까닭을 본다. length 는 max_tokens 에 걸려 잘렸다는 뜻이다
jq -r '.choices[0].finish_reason' /tmp/sum_res.json
echo length > /srv/lab/reason.txt

# 답에 쓸 수 있는 토큰을 늘린다
```edit /srv/lab/summarize.sh
   model: "etude-mini",
-  max_tokens: 20,
+  max_tokens: 200,
   messages: [
```

bash /srv/lab/summarize.sh > /srv/lab/summary.txt
cat /srv/lab/summary.txt
# 이번에는 stop: 답을 다 썼다
jq -r '.choices[0].finish_reason' /tmp/sum_res.json

# max_tokens 는 답 길이(=출력 비용)의 상한이다. 너무 작으면 답이 잘리고 finish_reason 이 length 가 된다''',
})
