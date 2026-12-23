import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from ai_lab import SERVER, gsetup, task, pychk, jeq
# 세트 1572: AI 단원 161(프롬프트와 구조화 출력) 세 번째 세트. 퀴즈 3 + 실습 3: JSON 스키마, 예시 붙이기, 긴 문서 나눠 요약.
# 겹침: 1558 은 JSON 모드, 1559 는 허용 라벨 목록. 여기서는 스키마로 모양을 정하고, 예시로 답의 꼴을 맞춘다.
# 서버는 스키마를 검사하지 않는다(기록에 형식 이름만 남는다). 그래서 학습자의 스키마는 채점이 좋은 예·나쁜 예로 직접 검사한다.

FMT_DOCS = [{"title": "OpenAI API 문서: Structured Outputs", "url": "https://platform.openai.com/docs/guides/structured-outputs"}]
b = SetBuilder(1572, '프롬프트와 구조화 출력 3: JSON 스키마, 예시, 긴 문서 나눠 요약',
               '답의 모양을 JSON 스키마로 못 박고, 예시 몇 개로 답의 꼴을 맞추고, 한 번에 들어가지 않는 회의록은 나눠 요약한 뒤 합칩니다. '
               '퀴즈로 JSON 모드와 스키마의 차이, 예시를 고르는 법을 먼저 짚습니다.',
               'linux-ai', 'AI', 161, 22, '🧾', FMT_DOCS, 1572)
b.use_case = 'LLM 이 만든 JSON 을 다른 프로그램이 바로 받아 쓰게 하고, 모델 한도를 넘는 긴 회의록·보고서도 빠뜨리는 부분 없이 요약할 수 있어요.'

b.choice('JSON 모드에 스키마를 더하면',
         'JSON 모드(json_object) 대신 strict 를 켠 json_schema 로 요청했습니다. 새로 보장되는 것은?',
         'JSON 모드는 "JSON 이다" 까지만 지켜 줍니다.',
         ['정한 키와 타입을 지킨다', '값의 내용이 사실과 맞다', '답을 만드는 토큰이 공짜다', '입력 글의 길이 한도가 없다'], 0,
         'strict 한 json_schema 는 정해 둔 키·타입·허용 값(enum) 의 모양을 지키게 합니다. 하지만 금액을 잘못 읽는 것처럼 "모양은 맞고 내용이 틀린" 답은 여전히 나올 수 있어 값 검사는 따로 합니다. '
         '토큰 비용과 길이 한도는 그대로입니다. 길이 때문에 답이 잘리거나 모델이 거절한 경우도 따로 처리해야 합니다.')
b.choice('예시 다섯 개가 모두 "결제"',
         '문의 분류 프롬프트에 예시를 다섯 개 넣었는데 모두 답이 "결제" 였습니다. 그 뒤 애매한 문의가 거의 "결제" 로 나옵니다. 알맞은 고침은?',
         '모델은 예시에서 꼴만이 아니라 답의 비율도 흉내 냅니다.',
         ['라벨을 고루 섞고 애매한 예도 넣는다', '결제 예시를 다섯 개 더 넣어 늘린다', '예시의 답을 모두 빈칸으로 바꾼다', 'temperature 를 올려 답을 흩뜨린다'], 0,
         '예시가 한 라벨에 쏠리면 모델도 그쪽으로 기웁니다. 라벨마다 하나씩, 특히 헷갈리기 쉬운 경계 사례를 넣는 것이 좋습니다. 같은 라벨을 더 넣으면 쏠림이 커지고, 답이 없는 예시는 가르치는 것이 없습니다. '
         'temperature 를 올리면 틀리는 방향만 무작위가 됩니다.')
b.fill('스키마로 답의 모양 정하기',
       '우선순위(priority)가 셋 중 하나이고, 정하지 않은 키는 받지 않는 JSON 스키마입니다. 빈칸을 채우세요.',
       '허용 값의 목록을 뜻하는 말과, 적지 않은 키를 허용할지 정하는 값입니다.',
       '{\n  "type": "object",\n  "properties": {"priority": {"type": "string", "{0}": ["high", "normal", "low"]}},\n  "required": ["priority"],\n  "additionalProperties": {1}\n}',
       ['enum', 'false', 'values', 'true', 'pattern'], [0, 1],
       '`enum` 은 그 값들 가운데 하나만 허용합니다. `additionalProperties: false` 는 적지 않은 키를 막습니다(OpenAI 의 strict 모드는 이 값을 false 로 두라고 요구한다). `pattern` 은 정규식 하나를 받는 키라 목록을 넣을 수 없습니다.')

# ---- 실습 1: 스키마 쓰기
EX_PY = r'''import json, sys
from openai import OpenAI

client = OpenAI()
schema = json.load(open("/srv/lab/schema.json"))
text = open("/srv/lab/ticket.txt").read().strip()
r = client.chat.completions.create(
    model="etude-mini", temperature=0,
    messages=[{"role": "system", "content": "티켓에서 값을 뽑는다."}, {"role": "user", "content": text}],
    response_format={"type": "json_schema", "json_schema": {"name": "ticket", "strict": True, "schema": schema}})
print(r.choices[0].message.content)
'''
S1 = gsetup(r'''
teams = r.sample(['network', 'storage', 'database', 'security', 'platform'], 3)
team, host, n = r.choice(teams), 'web-%02d' % r.randint(1, 40), r.randint(2, 60)
w('teams.txt', '\n'.join(teams) + '\n')
w('ticket.txt', f'{host} 서버가 응답이 느립니다. {n}명이 불편을 겪고 있어요. {team} 팀에서 봐 주세요.\n')
t = {'team': team, 'host': host, 'affected': n}
wconf([{'if': {'last': 'user', 'json': True}, 'say': json.dumps(t, ensure_ascii=False)}], fallback='네, 티켓을 확인했습니다.')
ans('ticket', t); ans('teams', teams)
''', files={'extract.py': EX_PY})
MINI = r'''
s = json.load(open(L + "/schema.json"))
def ok(s, v):
    t = s.get("type")
    T = {"object": dict, "string": str, "integer": int, "number": (int, float), "array": list, "boolean": bool}
    if t is not None and (not isinstance(v, T[t]) or (t in ("integer", "number") and isinstance(v, bool))): return False
    if "enum" in s and v not in s["enum"]: return False
    if isinstance(v, dict):
        P = s.get("properties", {})
        if any(k not in v for k in s.get("required", [])): return False
        if s.get("additionalProperties") is False and any(k not in P for k in v): return False
        return all(ok(P[k], v[k]) for k in v if k in P)
    return True
teams = J("teams"); good = {"team": teams[0], "host": "web-01", "affected": 3}
'''
b.nt('답의 모양을 스키마로 못 박기',
     SERVER + '\n\n`/srv/lab/extract.py` 는 티켓(`ticket.txt`)에서 값을 뽑을 때 `/srv/lab/schema.json` 의 JSON 스키마를 함께 보냅니다. 이 스키마 파일을 직접 써야 합니다. 답은 객체 하나이고 키는 셋입니다.\n\n'
     '- `team`: 문자열. `/srv/lab/teams.txt` 에 적힌 세 팀 이름 가운데 하나만\n- `host`: 문자열\n- `affected`: 정수(불편을 겪는 사람 수)\n- 세 키는 모두 꼭 있어야 하고, 다른 키는 허용하지 않습니다.\n\n'
     '스키마를 쓴 뒤 `python3 /srv/lab/extract.py > /srv/lab/ticket.json` 으로 결과를 저장하세요.\n\n'
     '도움말: 스키마의 틀은 `{"type": "object", "properties": {"키": {"type": "string"}}, "required": [...], "additionalProperties": false}` 이고 정수는 `"type": "integer"`, 허용 값 목록은 `"enum": [...]` 입니다. '
     '`jq . 파일` 로 JSON 이 깨지지 않았는지 확인하세요. 이 실습 서버는 스키마로 답을 검사하지는 않아서, 채점이 여러분의 스키마에 맞는 값과 틀린 값을 넣어 봅니다.',
     '팀 이름은 teams.txt 를 보고 그대로 적습니다. required 에 세 키를 모두 넣었는지 보세요.',
     r'''cd /srv/lab
jq -n --rawfile t teams.txt '{
  type: "object",
  properties: {
    team: {type: "string", enum: ($t | split("\n") | map(select(. != "")))},
    host: {type: "string"},
    affected: {type: "integer"}
  },
  required: ["team", "host", "affected"],
  additionalProperties: false
}' > schema.json
cat schema.json
python3 extract.py > ticket.json && cat ticket.json

# 스키마는 LLM 과 받는 프로그램 사이의 약속이다. 허용 값은 enum, 빠지면 안 되는 키는 required 로 적는다''',
     S1,
     [chk('맞는 값은 스키마를 통과한다', pychk('c1', MINI + 'assert all(ok(s, dict(good, team=t)) for t in teams)')),
      chk('빠진 키·다른 타입·모르는 팀·남는 키는 걸러진다', pychk('c2', MINI + r'''
bad = [dict(good, team="cafeteria"), dict(good, affected="3"), dict(good, affected=2.5), dict(good, host=1), dict(good, note="x")]
bad += [{k: v for k, v in good.items() if k != d} for d in good]
assert ok(s, good) and not any(ok(s, x) for x in bad)''')),
      chk('스키마와 함께 요청해 뽑은 값을 저장했다', jeq('ticket.json', 'ticket') + ' && ' + pychk('c3', 'assert any(x.get("response_format") == "json_schema" and x["status"] == 200 for x in chat())'))])

# ---- 실습 2: 예시 붙이기
SK2, SOL2 = task('label.py', r'''
import json, sys
from openai import OpenAI

client = OpenAI()
examples = [json.loads(line) for line in open("/srv/lab/examples.jsonl")]     # {"text": "...", "label": "NET-..."}
system = "장애 신고를 분류 코드 하나로 답한다."
#[
#? TODO: 예시마다 "입력: <text>" 줄과 "답: <label>" 줄을 만들어 system 끝에 줄바꿈으로 이어 붙인다
for e in examples:
    system += f"\n입력: {e['text']}\n답: {e['label']}"
#]
r = client.chat.completions.create(model="etude-mini", temperature=0, messages=[
    {"role": "system", "content": system}, {"role": "user", "content": sys.argv[1]}])
print(r.choices[0].message.content)
''', 'python3 /srv/lab/label.py "사내망이 자꾸 끊겨요"\ntail -1 /var/log/etude-ai/requests.jsonl | jq -r \'.messages[0].content\'',
                 '코드 이름처럼 말로 설명하기 어려운 꼴은 예시 두세 개가 긴 설명보다 잘 통한다. 예시도 입력 토큰이라 꼭 필요한 만큼만 넣는다')
S2 = gsetup(r'''
C = {'망': 'NET-%d' % r.randint(100, 999), '디스크': 'DSK-%d' % r.randint(100, 999), '로그인': 'ACC-%d' % r.randint(100, 999)}
X = {'망': '회의실 망이 느려요', '디스크': '디스크가 꽉 찼대요', '로그인': '로그인 화면이 안 떠요'}
ks = list(C); r.shuffle(ks)
w('examples.jsonl', jl([{'text': X[k], 'label': C[k]} for k in ks]))
rules = []
for k in ks:
    rules.append({'if': {'last': 'user', 'match': k, 'system': '입력: ' + X[k] + r'\n답: ' + C[k]}, 'say': C[k]})
    rules.append({'if': {'last': 'user', 'match': k}, 'say': f'{k} 관련 장애로 보입니다. 담당자에게 전달하겠습니다.'})
wconf(rules)
ans('code', C)
''', files={'label.py': SK2})
b.nt('예시로 답의 꼴 맞추기',
     SERVER + '\n\n`python3 /srv/lab/label.py "사내망이 자꾸 끊겨요"` 는 장애 신고를 회사의 분류 코드로 답해야 하는데, 모델은 우리 코드 체계를 몰라 문장으로 답합니다.\n\n'
     '`/srv/lab/examples.jsonl` 에 신고와 코드의 예시가 세 개 있습니다. `TODO` 를 채워 예시마다 아래처럼 두 줄을 만들어 system 메시지 끝에 붙이세요.\n\n'
     '```\n입력: 회의실 망이 느려요\n답: NET-123\n```\n\n'
     '이렇게 프롬프트에 "입력과 답" 의 예를 넣는 방법을 few-shot(예시 몇 개) 이라고 합니다. "디스크 경고가 떠요", "로그인이 막혔어요" 로도 해 보세요.\n\n'
     '파이썬 도움말: `for e in examples:` 로 하나씩 보고, `f"입력: {e[\'text\']}"` 처럼 값을 끼워 넣고, `"\\n"` 은 줄바꿈, `system += 글` 은 끝에 붙이기.',
     '보낸 system 글은 요청 기록의 messages 에서 볼 수 있습니다. 줄 모양이 위 보기와 같은지 견주어 보세요.',
     SOL2, S2,
     [chk('세 종류의 신고에 코드만 답한다', pychk('c1', r'''
C = J("code")
for k, q in (("망", "사내망이 자꾸 끊겨요"), ("디스크", "디스크 경고가 떠요"), ("로그인", "로그인이 막혔어요")):
    assert out("label.py", q) == C[k]''')),
      chk('예시 세 개가 모두 system 에 들어갔다', pychk('c2', r'''
clear(); out("label.py", "사내망이 자꾸 끊겨요")
s = chat()[-1]["messages"][0]
assert s["role"] == "system" and all(f"입력: {e['text']}\n답: {e['label']}" in s["content"] for e in jl(L + "/examples.jsonl"))'''))])

# ---- 실습 3: 나눠 요약하고 합치기
SK3, SOL3 = task('minutes.py', r'''
from openai import OpenAI

client = OpenAI()


def ask(system, user):
    r = client.chat.completions.create(model="etude-mini", temperature=0, messages=[
        {"role": "system", "content": system}, {"role": "user", "content": user}])
    return r.choices[0].message.content


text = open("/srv/lab/minutes.txt").read().strip()
#[
#? TODO: 글을 빈 줄로 나눈 구간마다 ask("구간 요약: 결정만 한 줄로", 구간) 을 부르고,
#?       받은 요약을 줄바꿈으로 이어 ask("구간 요약을 합쳐 정리한다", 이은 글) 로 최종 답을 받는다
#= final = ask("구간 요약: 결정만 한 줄로", text)
parts = [p for p in text.split("\n\n") if p.strip()]
notes = [ask("구간 요약: 결정만 한 줄로", p) for p in parts]
final = ask("구간 요약을 합쳐 정리한다", "\n".join(notes))
#]
print(final)
''', 'python3 /srv/lab/minutes.py | tee /srv/lab/final.txt',
                 '구간마다 요약(map)하고 그 요약들을 합치는(reduce) 방법이다. 구간 요약은 서로 기대지 않아 동시에 보낼 수도 있다')
S3 = gsetup(r'''
P = ['점심 식대를 올린다', '창고를 이전한다', '야간 배포를 멈춘다', '노트북을 교체한다', '채용을 두 명 늘린다', '백업 주기를 줄인다', '회의를 격주로 바꾼다', '보안 교육을 연다']
F = ['여러 의견이 오갔고 비용과 일정이 걱정이라는 말이 많았다', '지난 분기 자료를 함께 보며 이야기했다', '담당자가 배경을 길게 설명했다', '반대 의견도 있었지만 이유를 듣고 정리했다']
ps = r.sample(P, r.randint(5, 7))
def para(i, d):
    t = f'{i}번 안건. '
    for _ in range(4): t += r.choice(F) + '. '
    return t + f'\n결정: {d}({r.randint(1, 12)}월)'
ds = []
out = []
for i, d in enumerate(ps, 1):
    p = para(i, d); out.append(p); ds.append(p.split('결정: ')[1])
w('minutes.txt', '\n\n'.join(out) + '\n')
wconf([{'if': {'system': '합쳐', 'match': r'(?s)^((?:- [^\n]+\n?)+)$'}, 'say': '결정 모음\n{1}'},
       {'if': {'system': '구간 요약', 'match': r'결정: ([^\n]+)'}, 'say': '- {1}'}], models={'etude-mini': {'context': 300}})
ans('final', '결정 모음\n' + '\n'.join('- ' + d for d in ds)); ans('n', len(ps))
''', files={'minutes.py': SK3})
b.nt('긴 회의록을 나눠 요약하고 합치기',
     SERVER + ' 이 문제의 `etude-mini` 는 컨텍스트 한도가 **300 토큰**입니다.\n\n`/srv/lab/minutes.txt` 는 안건 여러 개가 적힌 회의록입니다. 안건은 빈 줄로 나뉘고 끝에 `결정: …` 줄이 있습니다. '
     '`python3 /srv/lab/minutes.py` 는 전체를 한 번에 보내 한도 초과로 멈춥니다. `TODO` 를 두 단계로 고치세요.\n\n'
     '1. 빈 줄로 나눈 구간마다 `ask("구간 요약: 결정만 한 줄로", 구간)` 을 부릅니다. 구간마다 `- 창고를 이전한다(3월)` 같은 한 줄이 옵니다.\n'
     '2. 받은 줄들을 순서대로 줄바꿈으로 이어 `ask("구간 요약을 합쳐 정리한다", 이은 글)` 로 최종 답을 받습니다.\n\n'
     '결과를 `/srv/lab/final.txt` 에 저장하세요. 파이썬 도움말: `text.split("\\n\\n")` 은 빈 줄로 나눈 목록, `"\\n".join(목록)` 은 줄바꿈으로 잇기, `[ask(…, p) for p in 목록]` 은 하나씩 부른 결과 목록.',
     '첫 단계가 끝난 뒤 목록에 무엇이 들었는지 print 로 확인하고 두 번째 단계로 가세요.',
     SOL3, S3,
     [chk('모든 안건의 결정이 순서대로 들어 있다', pychk('c1', 'assert open(L + "/final.txt").read().strip() == A("final") == out("minutes.py")')),
      chk('구간마다 한 번, 합치기 한 번을 한도 안에서 불렀다', pychk('c2', 'clear(); out("minutes.py")\nassert [x["status"] for x in chat()] == [200] * (J("n") + 1)'))])

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    4: EX + '''cd /srv/lab
cat teams.txt

# 도움말의 틀에 키 셋을 적는다. team 에는 teams.txt 의 이름 셋만 허용한다 (vi 로 적어도 된다)
cat > schema.json <<'EOF'
{
  "type": "object",
  "properties": {
    "team": {"type": "string", "enum": ["database", "security", "network"]},
    "host": {"type": "string"},
    "affected": {"type": "integer"}
  },
  "required": ["team", "host", "affected"],
  "additionalProperties": false
}
EOF
jq . schema.json
python3 extract.py > ticket.json
cat ticket.json

# 스키마는 LLM 과 받는 프로그램 사이의 약속이다. 허용 값은 enum, 빠지면 안 되는 키는 required 로 적는다''',
    5: '''# 예시마다 "입력" 과 "답" 두 줄을 system 끝에 붙인다
```edit /srv/lab/label.py
 system = "장애 신고를 분류 코드 하나로 답한다."
-# TODO: 예시마다 "입력: <text>" 줄과 "답: <label>" 줄을 만들어 system 끝에 줄바꿈으로 이어 붙인다
+for e in examples:
+    system += f"\\n입력: {e['text']}\\n답: {e['label']}"
 r = client.chat.completions.create(model="etude-mini", temperature=0, messages=[
```

python3 /srv/lab/label.py "사내망이 자꾸 끊겨요"
tail -1 /var/log/etude-ai/requests.jsonl | jq -r '.messages[0].content'

# 코드 이름처럼 말로 설명하기 어려운 꼴은 예시 두세 개가 긴 설명보다 잘 통한다. 예시도 입력 토큰이라 꼭 필요한 만큼만 넣는다''',
    6: '''# 빈 줄로 나눠 구간마다 요약하고, 요약들을 이어 한 번 더 정리한다
```edit /srv/lab/minutes.py
 text = open("/srv/lab/minutes.txt").read().strip()
-# TODO: 글을 빈 줄로 나눈 구간마다 ask("구간 요약: 결정만 한 줄로", 구간) 을 부르고,
-#       받은 요약을 줄바꿈으로 이어 ask("구간 요약을 합쳐 정리한다", 이은 글) 로 최종 답을 받는다
-final = ask("구간 요약: 결정만 한 줄로", text)
+parts = [p for p in text.split("\\n\\n") if p.strip()]
+notes = [ask("구간 요약: 결정만 한 줄로", p) for p in parts]
+final = ask("구간 요약을 합쳐 정리한다", "\\n".join(notes))
 print(final)
```

python3 /srv/lab/minutes.py | tee /srv/lab/final.txt

# 구간마다 요약(map)하고 그 요약들을 합치는(reduce) 방법이다. 구간 요약은 서로 기대지 않아 동시에 보낼 수도 있다''',
})

if __name__ == '__main__':
    preview(b)
