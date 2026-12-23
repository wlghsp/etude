import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from ai_lab import SERVER, gsetup, task, pychk
from set1572 import FMT_DOCS
# 세트 1573: AI 단원 161 네 번째 세트. 퀴즈 2 + 실습 3: 결론만 뽑기, 잘린 JSON, 여러 건 한 번에 분류하고 빠진 것만 다시 묻기.
# 겹침: 1550 실습 3 은 max_tokens 를 손으로 늘린다. 여기서는 잘린 답을 코드가 알아채 늘려 다시 부른다. 1559 의 "다시 묻기" 는 값이 틀렸을 때, 여기는 항목이 빠졌을 때.

b = SetBuilder(1573, '프롬프트와 구조화 출력 4: 결론만 뽑기, 잘린 JSON, 빠진 항목 다시 묻기',
               '근거와 함께 온 답에서 결론만 안전하게 꺼내고, 길이 때문에 잘린 JSON 을 알아채 다시 받고, 문의 여러 건을 한 번에 분류하면서 빠진 것만 다시 묻습니다. '
               '퀴즈로 근거와 결론의 순서, 프롬프트를 고칠 때 남길 기록을 짚습니다.',
               'linux-ai', 'AI', 161, 23, '🧾', FMT_DOCS, 1573)
b.use_case = '하루 수천 건을 LLM 으로 분류·추출하는 작업에서 "가끔 JSON 이 깨져요, 몇 건이 사라졌어요" 를 코드가 스스로 알아채고 메우게 할 수 있어요.'

b.choice('근거와 결론, 어느 키를 먼저 쓰게 할까',
         '모델에게 `{"reason": 근거, "label": 결론}` 을 JSON 으로 쓰게 하려 합니다. reason 을 label 보다 앞에 두는 까닭은?',
         '모델은 답을 앞에서부터 차례로 씁니다.',
         ['근거를 쓴 뒤 결론을 정하게 된다', 'JSON 은 키를 이름순으로 써야 한다', '앞에 둔 키는 토큰 값이 더 싸다', '앞의 키만 스키마 검사를 받는다'], 0,
         '모델은 앞에 쓴 글을 보며 다음 글을 씁니다. 결론을 먼저 쓰면 근거는 이미 정한 결론에 맞춘 변명이 되기 쉽고, 근거를 먼저 쓰면 그것을 보고 결론을 고릅니다(따로 생각을 거친 뒤 답하는 모델에서는 차이가 작을 수 있다). '
         'JSON 에는 키 순서 규칙이 없고, 순서에 따라 값이 싸지거나 검사가 빠지지도 않습니다.')
b.choice('어제부터 분류가 이상하다',
         '프롬프트를 여러 사람이 수시로 고칩니다. "어제부터 분류가 이상해요" 라는 신고가 왔을 때 원인을 가장 빨리 찾게 해 주는 기록은?',
         '이상한 답 하나를 보고 무엇을 되짚어야 하는지 생각해 보세요.',
         ['답마다 남긴 프롬프트 버전', '하루 동안의 전체 요청 수', '모델 회사의 공지 메일함', '사용자가 쓴 브라우저 종류'], 0,
         '답마다 어떤 프롬프트 버전과 모델로 만들었는지 적혀 있으면, 이상한 답이 어느 버전부터 나오는지 바로 보이고 그 전 버전으로 되돌릴 수 있습니다. 그래서 프롬프트도 코드처럼 저장소에 두고 버전을 붙입니다. '
         '요청 수나 브라우저 종류로는 분류가 달라진 까닭을 알 수 없고, 공지는 우리 쪽 변경을 알려 주지 않습니다.')

SK1, SOL1 = task('decide.py', r'''
import re, sys
from openai import OpenAI

client = OpenAI()
SYSTEM = "고객 문의를 환불·교환·수리 가운데 하나로 정한다. 근거를 먼저 쓰고, 결론은 <answer>환불</answer> 처럼 표식 안에 쓴다."
r = client.chat.completions.create(model="etude-mini", temperature=0, messages=[
    {"role": "system", "content": SYSTEM}, {"role": "user", "content": sys.argv[1]}])
text = r.choices[0].message.content
#[
#? TODO: text 에서 <answer> 와 </answer> 사이의 글만 뽑아 앞뒤 공백을 떼고 찍는다.
#?       표식이 없거나 환불·교환·수리가 아니면 "결론 없음" 을 표준 오류로 찍고 종료 코드 2 로 끝낸다.
#= print(text)
m = re.search(r"<answer>(.*?)</answer>", text, re.S)
label = m.group(1).strip() if m else ""
if label not in ("환불", "교환", "수리"):
    print("결론 없음", file=sys.stderr)
    sys.exit(2)
print(label)
#]
''', '''cd /srv/lab
while read -r q; do echo "$q -> $(python3 decide.py "$q") (exit $?)"; done < questions.txt''',
                 '근거 글에는 다른 라벨 이름도 나온다. 글 전체에서 낱말을 찾지 말고 정해 둔 표식 안만 읽고, 표식이 없으면 실패로 다룬다')
S1 = gsetup(r'''
Q = ['화면이 깨져서 왔어요', '사이즈가 작아요', '마음이 바뀌었어요', '전원이 안 켜져요']
Z = ['환불', '교환', '수리']
rules, exp = [], {}
for q in Q:
    a = r.choice(Z); o = [z for z in Z if z != a]
    say = f'근거: 이 문의는 {o[0]} 처럼 보이지만 규정을 보면 {o[1]} 도 아닙니다.\n<answer>{r.choice(["", " ", chr(10)])}{a}{r.choice(["", " "])}</answer>'
    rules.append({'if': {'last': 'user', 'match': q}, 'say': say}); exp[q] = a
rules += [{'if': {'last': 'user', 'match': '포장'}, 'say': '환불이 맞을 것 같습니다만 확실하지 않습니다.'},
          {'if': {'last': 'user', 'match': '색이'}, 'say': '근거: 규정에 없습니다.\n<answer>담당자 확인</answer>'}]
wconf(rules); w('questions.txt', '\n'.join(Q + ['포장이 찢어졌어요', '색이 달라요']) + '\n')
ans('exp', exp)
''', files={'decide.py': SK1})
b.nt('근거가 붙은 답에서 결론만 꺼내기',
     SERVER + '\n\n`python3 /srv/lab/decide.py "사이즈가 작아요"` 는 모델에게 근거를 먼저 쓰고 결론을 `<answer>…</answer>` 안에 쓰게 합니다. 지금은 받은 글을 통째로 찍어, 뒤에 붙은 프로그램이 쓸 수 없습니다.\n\n'
     '`TODO` 를 채우세요.\n- 표식 안의 글만 앞뒤 공백·줄바꿈을 떼고 찍습니다(`교환` 한 낱말).\n'
     '- 표식이 없거나 그 안이 `환불`, `교환`, `수리` 가 아니면 `결론 없음` 을 표준 오류로 찍고 종료 코드 2 로 끝냅니다.\n\n'
     '해 볼 문의는 `/srv/lab/questions.txt` 에 있습니다. 근거 글에 다른 라벨 이름이 섞여 있는 것을 눈여겨보세요.\n\n'
     '파이썬 도움말: `m = re.search(r"<a>(.*?)</a>", 글, re.S)` 는 `<a>` 와 `</a>` 사이를 찾습니다(`re.S` 는 줄바꿈도 넘어가기). 찾으면 `m.group(1)` 이 그 사이의 글, 못 찾으면 `m` 이 None 입니다. `글.strip()` 은 앞뒤 공백 떼기.',
     '못 찾은 경우를 먼저 처리하지 않으면 m.group 에서 예외가 납니다. 종료 코드가 1 이 아니라 2 여야 합니다.',
     SOL1, S1,
     [chk('문의마다 결론만 찍는다', pychk('c1', 'for q, a in J("exp").items(): assert out("decide.py", q) == a')),
      chk('표식이 없거나 엉뚱한 결론이면 종료 코드 2', pychk('c2', r'''
for q in ("포장이 찢어졌어요", "색이 달라요"):
    p = run("decide.py", q); assert p.returncode == 2 and not p.stdout.strip() and "결론 없음" in p.stderr'''))])

SK2, SOL2 = task('hosts.py', r'''
import json, sys
from openai import OpenAI

client = OpenAI()
messages = [{"role": "system", "content": "점검 글에 나온 서버 이름을 {\"hosts\": [...]} JSON 으로 뽑는다."},
            {"role": "user", "content": open(sys.argv[1]).read().strip()}]
max_tokens = 30
#[
#? TODO: 답이 길이 때문에 잘렸으면(finish_reason 이 "length") max_tokens 를 두 배로 늘려 다시 부른다.
#?       잘리지 않은 답이 올 때까지 되풀이하되, max_tokens 가 300 을 넘게 되면 부르지 말고
#?       "답이 너무 깁니다" 를 표준 오류로 찍고 종료 코드 2 로 끝낸다.
#= r = client.chat.completions.create(model="etude-mini", temperature=0, max_tokens=max_tokens, messages=messages, response_format={"type": "json_object"})
while True:
    r = client.chat.completions.create(model="etude-mini", temperature=0, max_tokens=max_tokens, messages=messages, response_format={"type": "json_object"})
    if r.choices[0].finish_reason != "length":
        break
    max_tokens *= 2
    if max_tokens > 300:
        print("답이 너무 깁니다", file=sys.stderr)
        sys.exit(2)
#]
for h in json.loads(r.choices[0].message.content)["hosts"]:
    print(h)
''', '''cd /srv/lab
python3 hosts.py small.txt; python3 hosts.py many.txt; python3 hosts.py toomany.txt; echo "exit $?"
jq -c '[.max_tokens, .finish_reason]' /var/log/etude-ai/requests.jsonl''',
                 '잘린 JSON 을 고쳐 읽으려 하지 말고 finish_reason 으로 먼저 거른다. 끝없이 늘리지 않도록 위쪽 한도도 함께 둔다')
S2 = gsetup(r'''
def hosts(n): return ['web-%d%d' % (r.randint(1, 9), i) for i in range(10, 10 + n)]
H = {'small': hosts(2), 'many': hosts(r.randint(8, 14)), 'toomany': hosts(60)}
rules = []
for k, h in H.items():
    w(k + '.txt', f'[{k}] 점검 대상: ' + ' '.join(h) + '\n')
    rules.append({'if': {'last': 'user', 'match': r'^\[%s\]' % k}, 'say': json.dumps({'hosts': h})})
wconf(rules)
ans('h', H); ans('tok', {k: count_tokens(json.dumps({'hosts': h})) for k, h in H.items()})
''', files={'hosts.py': SK2})
b.nt('길이 때문에 잘린 JSON 다시 받기',
     SERVER + '\n\n`python3 /srv/lab/hosts.py 파일` 은 점검 글에서 서버 이름을 JSON 으로 뽑습니다. `small.txt` 는 되지만 서버가 많은 `many.txt` 에서는 답이 `max_tokens`(30)에서 잘려 `json.loads` 가 예외로 죽습니다.\n\n'
     '`TODO` 를 채우세요.\n- `r.choices[0].finish_reason` 이 `"length"` 면 잘린 답입니다. `max_tokens` 를 두 배로 늘려 다시 부르고, 잘리지 않은 답이 올 때까지 되풀이합니다.\n'
     '- 늘린 값이 300 을 넘으면 더 부르지 말고 `답이 너무 깁니다` 를 표준 오류로 찍고 종료 코드 2 로 끝냅니다(`toomany.txt`).\n\n'
     '파이썬 도움말: `while True:` 는 계속 되풀이, `break` 는 되풀이 끝내기, `max_tokens *= 2` 는 두 배로. 보낸 요청은 `jq -c ".max_tokens" /var/log/etude-ai/requests.jsonl` 로 볼 수 있습니다(`-c` 는 한 줄로 찍기).',
     '되풀이 안에서 부르고, 잘리지 않았으면 빠져나오고, 잘렸으면 늘린 뒤 한도를 확인하는 순서입니다.',
     SOL2, S2,
     [chk('서버가 많은 글에서도 이름을 빠짐없이 뽑는다', pychk('c1', 'for k in ("small", "many"): assert out("hosts.py", k + ".txt").split() == J("h")[k]')),
      chk('잘릴 때만 두 배씩 늘려 다시 부른다', pychk('c2', r'''
for k in ("small", "many"):
    e = [30]
    while e[-1] < J("tok")[k]: e.append(e[-1] * 2)
    clear(); out("hosts.py", k + ".txt"); assert [x["max_tokens"] for x in chat()] == e''')),
      chk('한도를 넘으면 멈추고 알린다', pychk('c3', r'''
clear(); p = run("hosts.py", "toomany.txt")
assert p.returncode == 2 and "답이 너무 깁니다" in p.stderr and [x["max_tokens"] for x in chat()] == [30, 60, 120, 240]'''))])

SK3, SOL3 = task('batch.py', r'''
import json, sys
from openai import OpenAI

client = OpenAI()
items = [json.loads(line) for line in open("/srv/lab/inbox.jsonl")]      # {"id": "t01", "text": "..."}


def classify(batch):
    """문의 여러 건을 한 요청으로 보내 {id: 라벨} 을 받는다. 모델이 몇 건을 빠뜨릴 수 있다."""
    user = "\n".join(f"{x['id']}: {x['text']}" for x in batch)
    r = client.chat.completions.create(model="etude-mini", temperature=0, response_format={"type": "json_object"}, messages=[
        {"role": "system", "content": "문의마다 id 와 라벨을 {\"id\": \"라벨\"} JSON 으로 답한다."}, {"role": "user", "content": user}])
    return json.loads(r.choices[0].message.content)


labels = {}
#[
#? TODO: 아직 라벨이 없는 문의만 모아 classify 로 보내기를 되풀이한다(많아야 4번). 다 받으면 바로 멈춘다.
#?       받은 답에서 보낸 적 없는 id 는 버린다.
#= labels = classify(items)
known = {x["id"] for x in items}
for attempt in range(4):
    missing = [x for x in items if x["id"] not in labels]
    if not missing:
        break
    labels.update({k: v for k, v in classify(missing).items() if k in known})
#]
json.dump(labels, open("/srv/lab/labels.json", "w"), ensure_ascii=False, sort_keys=True)
print(f"{len(items)}건 가운데 {len(labels)}건 분류")
''', '''cd /srv/lab
python3 batch.py && jq -c . labels.json
jq -r '.messages[1].content | split("\\n") | length' /var/log/etude-ai/requests.jsonl''',
                 '여러 건을 묶으면 규칙 글을 한 번만 보내 싸지만, 빠지거나 지어낸 id 가 섞인다. 보낸 id 와 받은 id 를 늘 견준다')
S3 = gsetup(r'''
T = {'환불이 안 돼요': '결제', '택배가 안 와요': '배송', '로그인이 안 돼요': '계정', '영수증 주세요': '결제', '주소를 바꿀래요': '배송', '비밀번호를 잊었어요': '계정',
     '쿠폰이 안 먹어요': '결제', '상자가 젖었어요': '배송', '탈퇴할래요': '계정', '영업시간이 언제예요': '기타'}
n = r.randint(8, 10); ids = ['t%02d' % i for i in range(1, n + 1)]
txt = dict(zip(ids, r.sample(sorted(T), n)))
lab = {i: T[txt[i]] for i in ids}
m = sorted(r.sample(ids[1:], 3)); a, b_, c = r.sample(m, 3)
w('inbox.jsonl', jl([{'id': i, 'text': txt[i]} for i in ids]))
first = {i: lab[i] for i in ids if i not in m}; first['t99'] = '결제'
J_ = lambda d: json.dumps(d, ensure_ascii=False)
wconf([{'if': {'last': 'user', 'match': r'(?m)^%s:' % ids[0]}, 'say': J_(first)},
       {'if': {'last': 'user', 'match': r'(?m)^%s:' % a}, 'say': J_({a: lab[a], b_: lab[b_]})},
       {'if': {'last': 'user', 'match': r'(?m)^%s:' % c}, 'say': J_({c: lab[c]})}], fallback='{}')
ans('lab', lab); ans('sizes', [n, 3, 1])
''', files={'batch.py': SK3})
b.nt('한 번에 분류하고 빠진 것만 다시 묻기',
     SERVER + '\n\n문의를 한 건씩 보내면 같은 규칙 글을 매번 보내야 해서 비쌉니다. `/srv/lab/batch.py` 는 `inbox.jsonl` 의 문의를 한 요청에 모두 담아 `{"t01": "결제", …}` 로 받습니다. '
     '그런데 돌려 보면 몇 건이 빠지고, 보낸 적 없는 `t99` 도 끼어 있습니다.\n\n'
     '`TODO` 를 채우세요.\n- 아직 라벨이 없는 문의**만** 다시 `classify` 로 보내기를 되풀이합니다. 많아야 모두 4번이고, 다 받으면 바로 멈춥니다.\n- 받은 답에서 `inbox.jsonl` 에 없는 id 는 버립니다.\n\n'
     '결과는 스크립트가 `/srv/lab/labels.json` 에 씁니다. 파이썬 도움말: `[x for x in items if x["id"] not in labels]` 는 조건에 맞는 것만 모으기, `labels.update(사전)` 은 합치기, `{k: v for k, v in 사전.items() if 조건}` 은 거른 사전, `for i in range(4):` 는 네 번 되풀이.',
     '되풀이할 때마다 "아직 없는 것" 을 새로 구하세요. 그 목록이 비면 끝입니다.',
     SOL3, S3,
     [chk('모든 문의에 라벨이 있고 없던 id 는 없다', pychk('c1', 'os.path.exists(L + "/labels.json") and os.remove(L + "/labels.json"); out("batch.py")\nassert json.load(open(L + "/labels.json")) == J("lab")')),
      chk('두 번째부터는 빠진 문의만 보낸다', pychk('c2', 'clear(); out("batch.py")\nassert [len(x["messages"][-1]["content"].strip().split("\\n")) for x in chat()] == J("sizes")'))])

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import plain
plain(b, {
    3: '''# 두 표식 사이만 꺼낸다. (.*?) 는 가장 가까운 닫는 표식까지고, re.S 는 줄이 바뀌어도 이어 찾게 한다
```edit /srv/lab/decide.py
 text = r.choices[0].message.content
-# TODO: text 에서 <answer> 와 </answer> 사이의 글만 뽑아 앞뒤 공백을 떼고 찍는다.
-#       표식이 없거나 환불·교환·수리가 아니면 "결론 없음" 을 표준 오류로 찍고 종료 코드 2 로 끝낸다.
-print(text)
+m = re.search(r"<answer>(.*?)</answer>", text, re.S)
+label = m.group(1).strip() if m else ""
+if label not in ("환불", "교환", "수리"):
+    print("결론 없음", file=sys.stderr)
+    sys.exit(2)
+print(label)
```

cd /srv/lab
while read -r q; do echo "$q -> $(python3 decide.py "$q") (exit $?)"; done < questions.txt

# 근거 글에는 다른 라벨 이름도 나온다. 글 전체에서 낱말을 찾지 말고 정해 둔 표식 안만 읽고, 표식이 없으면 실패로 다룬다''',
    4: '''# 요청을 반복문 안에 넣는다. finish_reason 이 length 가 아니면 다 온 것이라 빠져나온다
```edit /srv/lab/hosts.py
 max_tokens = 30
-# TODO: 답이 길이 때문에 잘렸으면(finish_reason 이 "length") max_tokens 를 두 배로 늘려 다시 부른다.
-#       잘리지 않은 답이 올 때까지 되풀이하되, max_tokens 가 300 을 넘게 되면 부르지 말고
-#       "답이 너무 깁니다" 를 표준 오류로 찍고 종료 코드 2 로 끝낸다.
-r = client.chat.completions.create(model="etude-mini", temperature=0, max_tokens=max_tokens, messages=messages, response_format={"type": "json_object"})
+while True:
+    r = client.chat.completions.create(model="etude-mini", temperature=0, max_tokens=max_tokens, messages=messages, response_format={"type": "json_object"})
+    if r.choices[0].finish_reason != "length":
+        break
+    max_tokens *= 2
+    if max_tokens > 300:
+        print("답이 너무 깁니다", file=sys.stderr)
+        sys.exit(2)
 for h in json.loads(r.choices[0].message.content)["hosts"]:
```

cd /srv/lab
python3 hosts.py small.txt; python3 hosts.py many.txt; python3 hosts.py toomany.txt; echo "exit $?"
jq -c '[.max_tokens, .finish_reason]' /var/log/etude-ai/requests.jsonl

# 잘린 JSON 을 고쳐 읽으려 하지 말고 finish_reason 으로 먼저 거른다. 끝없이 늘리지 않도록 위쪽 한도도 함께 둔다''',
    5: '''# 돌 때마다 아직 라벨이 없는 것만 모아 보낸다. 보낸 적 없는 id 는 걸러 낸다
```edit /srv/lab/batch.py
 labels = {}
-# TODO: 아직 라벨이 없는 문의만 모아 classify 로 보내기를 되풀이한다(많아야 4번). 다 받으면 바로 멈춘다.
-#       받은 답에서 보낸 적 없는 id 는 버린다.
-labels = classify(items)
+known = {x["id"] for x in items}
+for attempt in range(4):
+    missing = [x for x in items if x["id"] not in labels]
+    if not missing:
+        break
+    labels.update({k: v for k, v in classify(missing).items() if k in known})
 json.dump(labels, open("/srv/lab/labels.json", "w"), ensure_ascii=False, sort_keys=True)
```

cd /srv/lab
python3 batch.py && jq -c . labels.json
jq -r '.messages[1].content | split("\\n") | length' /var/log/etude-ai/requests.jsonl

# 여러 건을 묶으면 규칙 글을 한 번만 보내 싸지만, 빠지거나 지어낸 id 가 섞인다. 보낸 id 와 받은 id 를 늘 견준다''',
})

if __name__ == '__main__':
    preview(b)
