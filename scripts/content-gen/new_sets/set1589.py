import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from ai_lab import SERVER, gsetup, task, pychk
from set1568 import PERF_DOCS
# 세트 1589: AI 단원 169 네 번째 세트. 퀴즈 2 + 실습 3: 채점 모델을 사람과 견주기(카파), 기준을 넘는 가장 싼 모델, 칸별 추출 정확도.
# 겹침: 1569 실습 1 은 두 프롬프트의 정답 비교, 실습 3 은 검색 평가. 여기는 채점자 자체의 평가, 비용까지 넣은 모델 고르기, 구조화 출력의 칸별 평가.

b = SetBuilder(1589, '성능 테스트와 평가 4: 채점 모델 믿어도 되나, 가장 싼 모델 고르기, 칸별 정확도',
               '평가 결과로 결정을 내리는 법을 다룹니다. 채점 모델이 사람과 얼마나 맞는지 우연을 빼고 재고, 정확도 기준을 넘는 모델 가운데 실제 비용이 가장 적은 것을 고르고, 문서에서 뽑은 값이 어느 칸에서 틀리는지 봅니다. '
               '퀴즈로 표본이 적을 때의 함정과 실제 사용 기록을 평가에 되돌려 쓰는 법을 짚습니다.',
               'linux-ai', 'AI', 169, 103, '⏱️', PERF_DOCS, 1589)
b.use_case = '모델을 바꾸거나 자동 채점을 들이기 전에 "이 채점을 믿어도 되나", "더 싼 모델로도 되나", "어느 항목이 자주 틀리나" 를 근거로 정할 수 있어요.'

b.choice('8개 맞던 것이 9개로',
         '질문 10개로 시험하니 옛 프롬프트는 8개, 새 프롬프트는 9개를 맞혔습니다. "새 프롬프트가 더 낫다" 고 말해도 될까요?',
         '질문 하나가 우연히 맞거나 틀리면 결과가 얼마나 바뀌나요?',
         ['아직 모른다, 질문을 더 늘려 본다', '그렇다, 정확도가 10%p 올랐다', '그렇다, 9개면 충분히 높다', '아니다, 옛것이 늘 더 낫다'], 0,
         '10개에서 한 개 차이는 우연으로도 쉽게 생깁니다. 질문을 수백 개로 늘리고, 두 프롬프트에 같은 질문을 써서 "옛것만 맞힌 것" 과 "새것만 맞힌 것" 의 수를 견주면 차이가 진짜인지 보입니다. 질문이 적을 때는 틀린 것을 하나하나 읽는 편이 더 많은 것을 알려 줍니다.')
b.choice('시험에서는 95점, 실제로는 불만',
         '정답 모음에서는 95점인데 실제 사용자는 "아니요, 그게 아니라" 를 자주 적습니다. 평가를 고치는 데 가장 도움이 되는 일은?',
         '시험 문제와 실제 질문이 다를 수 있습니다.',
         ['실제로 실패한 질문을 모음에 넣는다', '정답 모음을 더 쉽게 바꾼다', '점수를 소수점까지 적는다', '같은 시험을 여러 번 되풀이한다'], 0,
         '정답 모음이 실제 질문을 닮지 않으면 점수는 의미가 없습니다. 다시 물은 대화, 싫어요, 상담원 연결 같은 신호로 실패한 질문을 찾아 정답을 붙여 모음에 더하면, 고친 뒤 다시 망가지는 것도 막을 수 있습니다. 넣기 전에 이름, 연락처 같은 개인 정보는 지웁니다.')

SK1, SOL1 = task('kappa.py', r'''
import json, sys

rows = [json.loads(line) for line in open(sys.argv[1])]           # {"id": 1, "human": "pass", "judge": "fail"}
n = len(rows)
#[
#? TODO 1: agree = 사람과 채점 모델의 판정이 같은 비율
#= agree = 0
agree = sum(x["human"] == x["judge"] for x in rows) / n
#]
chance = 0                                                        # 서로 상관없이 찍어도 맞을 비율
for label in ("pass", "fail"):
    #[
    #? TODO 2: 사람이 label 을 준 비율 × 채점 모델이 label 을 준 비율을 chance 에 더한다
    #= pass
    h = sum(x["human"] == label for x in rows) / n
    j = sum(x["judge"] == label for x in rows) / n
    chance += h * j
    #]
#[
#? TODO 3: kappa = (agree - chance) / (1 - chance). chance 가 1 이면 0 으로 둔다
#= kappa = 0
kappa = (agree - chance) / (1 - chance) if chance < 1 else 0
#]
print(f"일치 {agree:.2f} 우연 {chance:.2f} 카파 {kappa:.2f}")
''', 'cd /srv/lab\npython3 kappa.py judge_a.jsonl\npython3 kappa.py judge_b.jsonl', '대부분이 pass 인 자료에서는 무조건 pass 라고 해도 일치율이 높다. 카파는 그 몫을 뺀다. 흔히 0.6 을 넘으면 쓸 만하다고 보지만 정해진 법칙은 아니다')
S1 = gsetup(r'''
n = 100; f = r.randint(8, 14); H = ['fail'] * f + ['pass'] * (n - f); r.shuffle(H)
a = ['pass'] * n; B = H[:]
for i in r.sample([i for i in range(n) if H[i] == 'pass'], r.randint(2, 5)): B[i] = 'fail'
B[r.choice([i for i in range(n) if H[i] == 'fail'])] = 'pass'
for x, J_ in (('a', a), ('b', B)): w(f'judge_{x}.jsonl', jl([{'id': i, 'human': h, 'judge': j} for i, (h, j) in enumerate(zip(H, J_), 1)]))
''', files={'kappa.py': SK1})
b.nt('채점 모델이 사람과 얼마나 맞는지 재기',
     '답을 자동으로 채점할 LLM 후보가 둘 있습니다. `/srv/lab/judge_a.jsonl`, `/srv/lab/judge_b.jsonl` 은 같은 답 100개를 사람(`human`)과 후보(`judge`)가 `pass`/`fail` 로 판정한 기록입니다. 두 후보 모두 사람과 90% 안팎으로 일치합니다. 그런데 한쪽은 무엇이든 `pass` 라고 합니다.\n\n'
     '우연히 맞은 몫을 뺀 값인 **코헨의 카파**를 `/srv/lab/kappa.py` 에 채우세요.\n1. `agree`: 두 판정이 같은 비율.\n2. `chance`: `pass` 와 `fail` 각각에 대해 (사람이 준 비율 × 채점 모델이 준 비율)을 더한 값.\n3. `kappa = (agree - chance) / (1 - chance)`. `chance` 가 1 이면 0.\n\n'
     '`python3 /srv/lab/kappa.py /srv/lab/judge_a.jsonl` 과 `judge_b.jsonl` 로 돌려 견주세요. 0 이면 찍은 것과 같고 1 이면 완전히 같습니다.\n\n'
     '파이썬 도움말: `sum(x["human"] == "pass" for x in rows)` 는 조건이 참인 줄의 수.',
     '비율은 모두 n 으로 나눈 값입니다. 무조건 pass 인 후보의 카파는 0 이 나와야 합니다.',
     SOL1, S1,
     [chk('두 후보의 일치율과 카파가 맞다', pychk('c1', r'''
def ref(f):
    R = jl(f); n = len(R); o = sum(x["human"] == x["judge"] for x in R) / n; e = sum(sum(x["human"] == l for x in R) * sum(x["judge"] == l for x in R) for l in ("pass", "fail")) / n / n
    return [o, e, (o - e) / (1 - e) if e < 1 else 0]
def got(f): return [float(x) for x in re.fullmatch(r"일치 (\S+) 우연 (\S+) 카파 (\S+)", out("kappa.py", f)).groups()]
for f in ("judge_a.jsonl", "judge_b.jsonl"): assert all(abs(a - z) < 0.011 for a, z in zip(got(f), ref(L + "/" + f)))
assert got("judge_a.jsonl")[2] == 0 and got("judge_b.jsonl")[2] > 0.5''')),
      chk('모두 pass 로 같아도 죽지 않고, 거꾸로 답하면 음수다', pychk('c2', r'''
W = lambda p: open("/tmp/.k.jsonl", "w").write("".join(json.dumps({"id": i, "human": h, "judge": j}) + "\n" for i, (h, j) in enumerate(p)))
W([("pass", "pass")] * 3); a = out("kappa.py", "/tmp/.k.jsonl"); W([("pass", "fail"), ("fail", "pass")]); z = out("kappa.py", "/tmp/.k.jsonl"); os.remove("/tmp/.k.jsonl")
assert a == "일치 1.00 우연 1.00 카파 0.00" and z == "일치 0.00 우연 0.50 카파 -1.00"'''))])

SK2, SOL2 = task('pick.py', r'''
import json, sys

target = float(sys.argv[1])                                       # 넘어야 할 정확도 (예: 0.9)
rows = [json.loads(line) for line in open("/srv/lab/results.jsonl")]
# {"model": "small", "id": 1, "correct": true, "prompt_tokens": 310, "completion_tokens": 42}
price = json.load(open("/srv/lab/price.json"))                    # 모델 -> {"input": 100만 토큰당 원, "output": 100만 토큰당 원}

table = []                                                        # [(모델, 정확도, 1000건 비용), ...]
for model in sorted(price):
    mine = [x for x in rows if x["model"] == model]
    #[
    #? TODO 1: accuracy(맞힌 비율)와 cost(이 모델로 1000건을 처리할 때의 비용, 원)를 구한다.
    #?         요청 하나의 비용 = 입력 토큰 × input 단가 / 1000000 + 출력 토큰 × output 단가 / 1000000
    #= accuracy, cost = 0, 0
    accuracy = sum(x["correct"] for x in mine) / len(mine)
    total = sum(x["prompt_tokens"] * price[model]["input"] + x["completion_tokens"] * price[model]["output"] for x in mine) / 1_000_000
    cost = total / len(mine) * 1000
    #]
    table.append((model, accuracy, cost))
    print(f"{model}: 정확도 {accuracy:.2f}, 1000건에 {cost:.0f}원")
#[
#? TODO 2: 정확도가 target 이상인 것 가운데 cost 가 가장 작은 모델의 이름을 best 에 둔다. 하나도 없으면 None
#= best = None
passed = [x for x in table if x[1] >= target]
best = min(passed, key=lambda x: x[2])[0] if passed else None
#]
print("고른 모델:", best or "없음")
''', 'cd /srv/lab; cat price.json; python3 pick.py 0.9; python3 pick.py 0.99', '단가가 싼 모델도 답을 길게 쓰면 비싸진다. 단가표가 아니라 내 질문으로 잰 토큰 수로 견준다. 지연 시간 기준도 같은 방법으로 더할 수 있다')
S2 = gsetup(r'''
# talky 는 단가는 싸지만 답이 길어 mid 보다 비싸다. small 은 가장 싸지만 기준에 못 미친다. large 는 가장 정확하고 비싸다
M = {'small': (.80, 40, 100, 400), 'talky': (.92, 600, 300, 900), 'mid': (.94, 45, 500, 2000), 'large': (.97, 60, 4000, 16000)}
R = []; p = {}
for m, (acc, o, i_, o_) in M.items():
    k = r.uniform(.95, 1.05); p[m] = {'input': round(i_ * k), 'output': round(o_ * k)}; n = 100; good = round(acc * n) + r.randint(-1, 1)
    c = [True] * good + [False] * (n - good); r.shuffle(c)
    R += [{'model': m, 'id': i, 'correct': c[i], 'prompt_tokens': r.randint(280, 340), 'completion_tokens': round(o * r.uniform(.8, 1.2))} for i in range(n)]
r.shuffle(R); w('results.jsonl', jl(R)); w('price.json', json.dumps(p, indent=1))
''', files={'pick.py': SK2})
REF = r'''
P = json.load(open(L + "/price.json")); R = jl(L + "/results.jsonl"); T = {}
for m in P:
    x = [z for z in R if z["model"] == m]; T[m] = (sum(z["correct"] for z in x) / len(x), sum(z["prompt_tokens"] * P[m]["input"] + z["completion_tokens"] * P[m]["output"] for z in x) / len(x) / 1000)
'''
b.nt('기준을 넘는 가장 싼 모델 고르기',
     '모델 네 개에 같은 질문 100개를 풀린 결과가 `/srv/lab/results.jsonl` 에 있습니다. 줄마다 맞았는지(`correct`)와 실제로 쓴 토큰 수가 있습니다. `/srv/lab/price.json` 은 모델마다 **100만 토큰당** 입력·출력 단가(원)입니다. 단가는 지어낸 값입니다.\n\n'
     '`python3 /srv/lab/pick.py 0.9` 가 정확도 0.9 이상인 모델 가운데 가장 싼 것을 고르게 두 `TODO` 를 채우세요.\n1. 모델마다 정확도와 **1000건을 처리할 때의 비용**을 구합니다. 요청마다 입력과 출력의 단가가 다릅니다.\n2. 기준을 넘는 모델 가운데 비용이 가장 작은 것의 이름을 `best` 에 둡니다. 없으면 `None`.\n\n'
     '단가표만 보고 골랐을 때와 결과가 같은지 견주어 보세요.\n\n파이썬 도움말: `sum(x["correct"] for x in mine)` 은 맞힌 수, `min(목록, key=lambda x: x[2])` 는 셋째 값이 가장 작은 것, `passed` 가 비었을 때 `min` 을 부르면 예외가 납니다.',
     '비용 합계를 요청 수로 나눠 한 건 비용을 구하고 1000 을 곱하세요.',
     SOL2, S2,
     [chk('모델마다 정확도와 비용이 맞다', pychk('c1', REF + r'''
g = {m: (float(a), float(c)) for m, a, c in re.findall(r"(?m)^(\w+): 정확도 (\S+), 1000건에 (\d+)원$", out("pick.py", "0.9"))}
assert set(g) == set(P) and all(abs(g[m][0] - T[m][0]) < 0.006 and abs(g[m][1] - T[m][1]) <= 1 for m in P)''')),
      chk('기준을 넘는 가장 싼 모델을 고른다', pychk('c2', REF + r'''
for t in ("0.7", "0.9", "0.955", "1.01"):
    ok = [m for m in P if T[m][0] >= float(t)]; assert out("pick.py", t).split("\n")[-1] == "고른 모델: " + (min(ok, key=lambda m: T[m][1]) if ok else "없음")'''))])

SK3, SOL3 = task('fields.py', r'''
import json, re
from openai import OpenAI

client = OpenAI()
gold = [json.loads(line) for line in open("/srv/lab/gold.jsonl")]        # {"text": 영수증 글, "date": "2026-03-05", "amount": 12000, "vendor": "한빛문구"}
FIELDS = ("date", "amount", "vendor")


def norm(field, value):
    """적는 꼴만 다른 값을 같은 값으로 맞춘다. 값이 없으면(None) 빈 글."""
    if value is None:
        return ""
    text = str(value).strip()
    #[
    #? TODO 1: amount 는 숫자만 남긴 글("12,000원" -> "12000"), date 는 "2026.3.5" 나 "2026-03-05" 를 모두 "2026-03-05" 로,
    #?         vendor 는 빈칸을 모두 뺀 글로 돌려준다
    #= return text
    if field == "amount":
        return re.sub(r"\D", "", text)
    if field == "date":
        return "-".join(x.zfill(2) for x in re.findall(r"\d+", text))
    return text.replace(" ", "")
    #]


right = {f: 0 for f in FIELDS}
for n, g in enumerate(gold, 1):
    r = client.chat.completions.create(model="etude-mini", temperature=0, response_format={"type": "json_object"}, messages=[
        {"role": "system", "content": "영수증에서 date, amount, vendor 를 JSON 으로 뽑는다."}, {"role": "user", "content": g["text"]}])
    got = json.loads(r.choices[0].message.content)
    #[
    #? TODO 2: 칸마다 norm 한 값이 정답과 같으면 right[칸] 을 1 늘리고, 다르면 "<번호> <칸>: <뽑은 값> (정답 <정답>)" 을 찍는다.
    #?         got 에 칸이 없을 수도 있다
    for f in FIELDS:
        if norm(f, got.get(f)) == norm(f, g[f]):
            right[f] += 1
        else:
            print(f"{n} {f}: {got.get(f)} (정답 {g[f]})")
    #]
for f in FIELDS:
    print(f"{f} {right[f]}/{len(gold)}")
''', 'python3 /srv/lab/fields.py', '전체 정확도 하나로는 고칠 곳이 안 보인다. 칸마다 재면 "금액은 믿어도 되고 상호는 사람이 본다" 처럼 나눠 쓸 수 있다. 꼴만 다른 값을 틀렸다고 세면 모델이 억울하게 낮게 나온다')
S3 = gsetup(r'''
import re
V = ['한빛문구', '새봄식당', '바른택배', '모두상사', '푸른주유소', '늘봄카페', '온누리서점', '다온철물']; r.shuffle(V); G, R = [], []; bad = {'date': 0, 'amount': 0, 'vendor': 0}
E = ['vendor', 'vendor', 'amount', 'none', 'date', 'miss', None, None]; r.shuffle(E); msg = []
for i, (v, e) in enumerate(zip(V, E), 1):
    m, d, a = r.randint(1, 9), r.randint(1, 9), r.randint(11, 99) * 1000; iso = f'2026-{m:02d}-{d:02d}'
    text = f'[{v}] {m}월 {d}일 결제 {a:,}원 (부가세 {a // 11:,}원)'; G.append({'text': text, 'date': iso, 'amount': a, 'vendor': v})
    g = {'date': r.choice([iso, f'2026.{m}.{d}', f'2026. {m}. {d}.']), 'amount': r.choice([a, f'{a:,}원', f'{a}']), 'vendor': r.choice([v, v[:2] + ' ' + v[2:]])}
    if e == 'vendor': g['vendor'] = v[:2]
    if e == 'amount': g['amount'] = f'{a // 11:,}원'
    if e == 'date': g['date'] = f'2026.{m}.{d + 10}'
    if e == 'none': g['amount'] = None
    if e == 'miss': del g['date']
    for f in ('date', 'amount', 'vendor'):
        if e == f or (e, f) in (('none', 'amount'), ('miss', 'date')): bad[f] += 1; msg.append(f'{i} {f}: {g.get(f)} (정답 {G[-1][f]})')
    R.append({'if': {'json': True, 'last': 'user', 'match': '^' + re.escape(f'[{v}]')}, 'say': json.dumps(g, ensure_ascii=False)})
w('gold.jsonl', jl(G)); wconf(R); ans('o', '\n'.join(msg + [f'{f} {8 - bad[f]}/8' for f in ('date', 'amount', 'vendor')]))
''', files={'fields.py': SK3})
b.nt('뽑은 값이 어느 칸에서 틀리는지 보기',
     SERVER + '\n\n`/srv/lab/fields.py` 는 영수증 8장에서 날짜, 금액, 상호를 LLM 으로 뽑아 정답(`/srv/lab/gold.jsonl`)과 견줍니다. 모델은 `12,000원`, `2026.3.5` 처럼 적는 꼴이 제각각이라 그대로 견주면 맞는 것도 틀렸다고 나옵니다.\n\n두 `TODO` 를 채우세요.\n'
     '1. `norm(칸, 값)`: 꼴을 맞춥니다.\n   - `amount`: 숫자만 남긴 글(`12,000원` → `12000`)\n   - `date`: `2026.3.5`, `2026. 3. 5.`, `2026-03-05` → 모두 `2026-03-05`\n   - `vendor`: 빈칸을 모두 뺀 글\n'
     '2. 영수증마다 세 칸을 정답과 견줘 맞으면 `right[칸]` 을 1 늘리고, 다르면 `3 vendor: 한빛 (정답 한빛문구)` 꼴로 찍습니다. 칸이 아예 빠진 답도 있습니다(이때 뽑은 값은 `None` 으로 찍힘).\n\n'
     '파이썬 도움말: `re.sub(r"\\D", "", 글)` 은 숫자 아닌 것 지우기, `re.findall(r"\\d+", 글)` 은 숫자 덩어리 목록, `"3".zfill(2)` 는 `"03"`, `"-".join(목록)`, `got.get(f)` 는 없으면 None.',
     '정답 쪽에도 norm 을 써야 합니다. 정답의 amount 는 글이 아니라 숫자입니다. 찍을 때는 norm 하기 전의 값을 씁니다.',
     SOL3, S3,
     [chk('틀린 칸과 칸별 정확도가 맞다', pychk('c1', 'assert out("fields.py") == A("o")')),
      chk('norm 이 꼴만 다른 값을 같게 만든다', pychk('c2', r'''
sys.path.insert(0, L); import io, contextlib
with contextlib.redirect_stdout(io.StringIO()): import fields
n = fields.norm
assert n("amount", "1,234,000 원") == n("amount", 1234000) == "1234000" and n("date", "2026. 12. 7.") == n("date", "2026-12-07") == "2026-12-07" and n("vendor", " 새 봄 식당") == "새봄식당" and n("date", None) == ""'''))])

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import plain
plain(b, {
    3: '''# True 는 1 로 더해져 맞은 수가 된다. 우연히 맞을 비율은 라벨마다 두 비율을 곱해 더한다
```edit /srv/lab/kappa.py
 n = len(rows)
-# TODO 1: agree = 사람과 채점 모델의 판정이 같은 비율
-agree = 0
+agree = sum(x["human"] == x["judge"] for x in rows) / n
 chance = 0                                                        # 서로 상관없이 찍어도 맞을 비율
 for label in ("pass", "fail"):
-    # TODO 2: 사람이 label 을 준 비율 × 채점 모델이 label 을 준 비율을 chance 에 더한다
-    pass
-# TODO 3: kappa = (agree - chance) / (1 - chance). chance 가 1 이면 0 으로 둔다
-kappa = 0
+    h = sum(x["human"] == label for x in rows) / n
+    j = sum(x["judge"] == label for x in rows) / n
+    chance += h * j
+kappa = (agree - chance) / (1 - chance) if chance < 1 else 0
 print(f"일치 {agree:.2f} 우연 {chance:.2f} 카파 {kappa:.2f}")
```

cd /srv/lab
python3 kappa.py judge_a.jsonl
python3 kappa.py judge_b.jsonl

# 대부분이 pass 인 자료에서는 무조건 pass 라고 해도 일치율이 높다. 카파는 그 몫을 뺀다. 흔히 0.6 을 넘으면 쓸 만하다고 보지만 정해진 법칙은 아니다''',
    4: '''# 정확도와 1000건 비용을 구하고, 목표를 넘은 모델 가운데 가장 싼 것을 고른다
```edit /srv/lab/pick.py
     mine = [x for x in rows if x["model"] == model]
-    # TODO 1: accuracy(맞힌 비율)와 cost(이 모델로 1000건을 처리할 때의 비용, 원)를 구한다.
-    #         요청 하나의 비용 = 입력 토큰 × input 단가 / 1000000 + 출력 토큰 × output 단가 / 1000000
-    accuracy, cost = 0, 0
+    accuracy = sum(x["correct"] for x in mine) / len(mine)
+    total = sum(x["prompt_tokens"] * price[model]["input"] + x["completion_tokens"] * price[model]["output"] for x in mine) / 1_000_000
+    cost = total / len(mine) * 1000
     table.append((model, accuracy, cost))
     print(f"{model}: 정확도 {accuracy:.2f}, 1000건에 {cost:.0f}원")
-# TODO 2: 정확도가 target 이상인 것 가운데 cost 가 가장 작은 모델의 이름을 best 에 둔다. 하나도 없으면 None
-best = None
+passed = [x for x in table if x[1] >= target]
+best = min(passed, key=lambda x: x[2])[0] if passed else None
 print("고른 모델:", best or "없음")
```

cd /srv/lab; cat price.json; python3 pick.py 0.9; python3 pick.py 0.99

# 단가가 싼 모델도 답을 길게 쓰면 비싸진다. 단가표가 아니라 내 질문으로 잰 토큰 수로 견준다. 지연 시간 기준도 같은 방법으로 더할 수 있다''',
    5: '''# 견주기 전에 두 값의 모양을 맞춘다. \\D 는 숫자가 아닌 글자, zfill(2) 는 3 을 03 으로 만든다
```edit /srv/lab/fields.py
     text = str(value).strip()
-    # TODO 1: amount 는 숫자만 남긴 글("12,000원" -> "12000"), date 는 "2026.3.5" 나 "2026-03-05" 를 모두 "2026-03-05" 로,
-    #         vendor 는 빈칸을 모두 뺀 글로 돌려준다
-    return text
+    if field == "amount":
+        return re.sub(r"\\D", "", text)
+    if field == "date":
+        return "-".join(x.zfill(2) for x in re.findall(r"\\d+", text))
+    return text.replace(" ", "")
 
```

# 칸이 빠져 있어도 멈추지 않게 get 으로 꺼낸다
```edit /srv/lab/fields.py
     got = json.loads(r.choices[0].message.content)
-    # TODO 2: 칸마다 norm 한 값이 정답과 같으면 right[칸] 을 1 늘리고, 다르면 "<번호> <칸>: <뽑은 값> (정답 <정답>)" 을 찍는다.
-    #         got 에 칸이 없을 수도 있다
+    for f in FIELDS:
+        if norm(f, got.get(f)) == norm(f, g[f]):
+            right[f] += 1
+        else:
+            print(f"{n} {f}: {got.get(f)} (정답 {g[f]})")
 for f in FIELDS:
```

python3 /srv/lab/fields.py

# 전체 정확도 하나로는 고칠 곳이 안 보인다. 칸마다 재면 "금액은 믿어도 되고 상호는 사람이 본다" 처럼 나눠 쓸 수 있다. 꼴만 다른 값을 틀렸다고 세면 모델이 억울하게 낮게 나온다''',
})

if __name__ == '__main__':
    preview(b)
