import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from ai_lab import SERVER, TOOL_DOCS, gsetup, task, pychk
# 세트 1581: AI 단원 165 네 번째 세트. 퀴즈 2 + 실습 3: 말이 아니라 상태로 확인하기, 계획을 먼저 검사하고 실행하기, 쓰는 쪽과 검토하는 쪽 나누기.
# 겹침: 1561 실습 1 은 지우기 전 사람 확인. 여기 실습 2 는 실행 전에 계획 전체를 코드로 검사한다.

b = SetBuilder(1581, '에이전트 4: 결과 확인하기, 계획 먼저 검사하기, 검토자 두기',
               '"다 했습니다" 라는 말을 믿지 않고 실제 상태를 확인해 다시 시키고, 여러 단계 작업은 계획을 먼저 받아 허용한 일만 있는지 보고 실행하고, 글을 쓰는 모델과 검토하는 모델을 나눠 고칠 점이 없을 때까지 다듬습니다. '
               '퀴즈로 무엇을 믿을지와 계획을 먼저 받는 까닭을 짚습니다.',
               'linux-ai', 'AI', 165, 63, '🕵️', TOOL_DOCS, 1581)
b.use_case = '에이전트에게 설정 변경이나 업그레이드를 맡기면서, 말로만 끝났거나 위험한 단계가 섞인 일을 코드가 먼저 걸러 내게 할 수 있어요.'

b.choice('"테스트를 모두 통과했습니다"',
         '코드를 고치는 에이전트가 마지막에 "테스트를 모두 통과했습니다" 라고 답했습니다. 정말 그런지 알아보는 가장 좋은 방법은?',
         '모델이 쓴 글과, 프로그램이 남긴 사실은 다릅니다.',
         ['앱이 테스트를 직접 돌려 본다', '모델에게 정말이냐고 다시 묻는다', '답이 자신 있는 말투인지 본다', '더 큰 모델에게 답을 읽힌다'], 0,
         '테스트의 종료 코드는 속이지 않습니다. 끝났다는 판단은 모델의 말이 아니라 앱이 직접 확인한 상태로 합니다. 다시 물으면 같은 말을 하거나 까닭 없이 말을 바꾸고, 말투와 더 큰 모델은 테스트가 실제로 돌았는지 알지 못합니다.')
b.choice('실행하기 전에 계획부터 받기',
         '여러 단계인 DB 업그레이드를 맡길 때, 도구를 바로 부르게 하지 않고 단계 목록(계획)을 먼저 받게 했습니다. 이 방법이 주는 것은?',
         '첫 단계를 실행하기 전에 할 수 있는 일이 하나 생깁니다.',
         ['시작 전에 전체를 검사할 수 있다', '각 단계가 실패하지 않게 된다', '모델을 한 번도 부르지 않게 된다', '도구에 권한을 둘 필요가 없다'], 0,
         '계획이 먼저 있으면 허용하지 않은 일이 섞였는지, 백업이 빠지지 않았는지를 코드나 사람이 첫 단계 전에 볼 수 있습니다. 바로 실행하면 셋째 단계가 위험하다는 것을 두 단계나 끝낸 뒤에 압니다. 계획이 있어도 단계는 실패할 수 있고 권한 제한도 여전히 필요합니다.')

SK1, SOL1 = task('setport.py', r'''
import json, sys
from openai import OpenAI

client = OpenAI()
CONF = "/srv/lab/app.conf"                 # "이름=값" 줄들
want = sys.argv[1]
TOOLS = [{"type": "function", "function": {"name": "set_conf", "description": "app.conf 의 설정 하나를 바꾼다",
          "parameters": {"type": "object", "properties": {"key": {"type": "string"}, "value": {"type": "string"}}, "required": ["key", "value"]}}}]


def read_conf():
    return dict(line.strip().split("=", 1) for line in open(CONF) if "=" in line)


def set_conf(key, value):
    conf = read_conf()
    conf[key] = value
    open(CONF, "w").write("".join(f"{k}={v}\n" for k, v in conf.items()))
    return {"ok": True}


def work(messages):
    """모델이 도구를 다 쓸 때까지 돌리고 마지막 답을 돌려준다."""
    while True:
        msg = client.chat.completions.create(model="etude-mini", messages=messages, tools=TOOLS).choices[0].message
        messages.append(msg)
        if not msg.tool_calls:
            return msg.content
        for call in msg.tool_calls:
            result = set_conf(**json.loads(call.function.arguments))
            messages.append({"role": "tool", "tool_call_id": call.id, "content": json.dumps(result)})


messages = [{"role": "user", "content": f"app.conf 의 port 를 {want} 로 바꿔 줘"}]
answer = work(messages)
#[
#? TODO: 설정 파일의 port 가 정말 want 인지 확인한다. 아니면 "확인 결과 port 는 아직 <지금 값> 입니다. 다시 하세요." 를
#?       user 메시지로 더해 work 를 다시 부른다(다시 시키기는 많아야 2번).
#?       그래도 아니면 "실패: port 는 <지금 값>" 을 찍고 종료 코드 1 로 끝낸다.
for retry in range(2):
    now = read_conf().get("port")
    if now == want:
        break
    messages.append({"role": "user", "content": f"확인 결과 port 는 아직 {now} 입니다. 다시 하세요."})
    answer = work(messages)
if read_conf().get("port") != want:
    print(f"실패: port 는 {read_conf().get('port')}")
    sys.exit(1)
#]
print(answer)
''', 'python3 /srv/lab/setport.py 9090\ncat /srv/lab/app.conf', '도구가 ok 를 돌려줘도 엉뚱한 이름을 바꿨을 수 있다. 원하는 "결과 상태" 를 코드로 적어 확인하면 모델이 스스로 고칠 기회도 생긴다')
# 다시 시켰을 때 원하는 값을 넣어 주는 규칙: 서버는 마지막 메시지만 보므로 값은 setup  에서 9090 으로 못 박는다
S1 = gsetup(r'''
p = r.randint(3000, 3999)
w('app.conf', f'name=shop\nport={p}\nworkers={r.randint(2, 8)}\n'); ans('conf', open(L + '/app.conf').read()); ans('p', str(p))
S = lambda k, v: [{'name': 'set_conf', 'arguments': {'key': k, 'value': v}}]
wconf([{'if': {'last': 'user', 'match': r'port 를 (\d+) 로', 'tools': ['set_conf']}, 'call': S('prot', '{1}')},
       {'if': {'last': 'user', 'match': r'확인 결과 port 는 아직 %d 입니다' % p, 'tools': ['set_conf']}, 'call': S('port', '9090')},
       {'if': {'last': 'tool'}, 'say': 'port 를 바꿨습니다.'}])
''', files={'setport.py': SK1})
b.nt('바꿨다는 말 대신 상태로 확인하기',
     SERVER + '\n\n`python3 /srv/lab/setport.py 9090` 은 `/srv/lab/app.conf` 의 port 를 바꾸는 에이전트입니다. "port 를 바꿨습니다." 라고 답하지만 `cat /srv/lab/app.conf` 를 보면 port 는 그대로이고 `prot` 라는 엉뚱한 줄이 생겼습니다. 모델이 이름을 잘못 썼는데 도구는 성공이라고 답한 것입니다.\n\n'
     '`TODO` 를 채워 답을 찍기 전에 확인하세요.\n- `read_conf()` 로 지금 port 를 읽어 원하는 값(`want`)과 견줍니다.\n- 다르면 `확인 결과 port 는 아직 3000 입니다. 다시 하세요.` 를 user 메시지로 더하고 `work(messages)` 를 다시 부릅니다. 다시 시키기는 **많아야 2번**입니다.\n'
     '- 그래도 다르면 `실패: port 는 3000` 을 찍고 종료 코드 1 로 끝냅니다.\n\n이 문제의 모델은 9090 을 다시 시키면 바로 고치지만, 다른 값(예: 9191)을 시키면 다시 시켜도 엉뚱하게 9090 으로 바꿔 놓아 끝내 못 고칩니다(이때 마지막 줄은 `실패: port 는 9090`). 두 경우를 다 해 보세요. 이 문제에서 `prot` 줄은 남아 있어도 됩니다.\n\n'
     '파이썬 도움말: `read_conf()["port"]` 는 지금 값(글자), `for i in range(2):` 는 두 번까지 되풀이, `break` 는 빠져나오기.',
     '확인 → 다르면 알리고 다시 → 또 확인의 순서입니다. 값은 둘 다 글자라 그대로 견줄 수 있습니다.',
     SOL1, S1,
     [chk('실제로 port 가 바뀐 뒤에만 끝난다', pychk('c1', r'''
open(L + "/app.conf", "w").write(A("conf")); clear(); p = run("setport.py", "9090")
assert p.returncode == 0 and p.stdout.strip() == "port 를 바꿨습니다." and "\nport=9090\n" in open(L + "/app.conf").read() and len(chat()) == 4''')),
      chk('끝내 안 되면 실패라고 알린다', pychk('c2', r'''
open(L + "/app.conf", "w").write(A("conf")); clear(); p = run("setport.py", "9191"); n = sum(x["messages"][-1]["role"] == "user" for x in chat())
now = re.search(r"(?m)^port=(.*)$", open(L + "/app.conf").read()).group(1)
assert p.returncode == 1 and p.stdout.strip() == f"실패: port 는 {now}" and n == 3
open(L + "/app.conf", "w").write(A("conf"))'''))])

SK2, SOL2 = task('plan.py', r'''
import json, sys
from openai import OpenAI

client = OpenAI()
LOG = "/srv/lab/steps.log"


def step(name, ok=True):
    def fn():
        if not ok:
            raise RuntimeError("디스크 공간 부족")
        with open(LOG, "a") as f:
            f.write(name + "\n")
    return fn


ALLOWED = {n: step(n) for n in ("stop_app", "backup_db", "upgrade_db", "check_db", "start_app")}
ALLOWED["copy_files"] = step("copy_files", ok=False)      # 이 도구는 오늘 늘 실패한다

r = client.chat.completions.create(model="etude-mini", temperature=0, response_format={"type": "json_object"}, messages=[
    {"role": "system", "content": "할 일을 순서대로 {\"steps\": [도구 이름, ...]} JSON 으로 계획한다."}, {"role": "user", "content": sys.argv[1]}])
steps = json.loads(r.choices[0].message.content)["steps"]
#[
#? TODO 1: 하나라도 실행하기 전에 전체를 본다. ALLOWED 에 없는 이름이 있으면 "허용하지 않은 단계: <이름>" 을 찍고 종료 코드 2 로 끝낸다
for s in steps:
    if s not in ALLOWED:
        print(f"허용하지 않은 단계: {s}")
        sys.exit(2)
#]
for n, s in enumerate(steps, 1):
    #[
    #? TODO 2: 단계를 실행하고 "<번호>. <이름> 완료" 를 찍는다. 예외가 나면 "<번호>. <이름> 실패: <예외 글>" 을 찍고
    #?         나머지 단계는 하지 않은 채 종료 코드 1 로 끝낸다
    #= ALLOWED[s]()
    try:
        ALLOWED[s]()
    except Exception as e:
        print(f"{n}. {s} 실패: {e}")
        sys.exit(1)
    print(f"{n}. {s} 완료")
    #]
''', '''cd /srv/lab
for q in "DB 업그레이드 해 줘" "안 쓰는 데이터 정리해 줘" "새 서버로 이전해 줘"; do echo "== $q"; python3 plan.py "$q"; echo "exit $?"; done
cat steps.log''', '검사는 실행 전에 전체를 한 번, 멈춤은 실행 중에 단계마다 한다. 중간에 실패했을 때 되돌리는 단계(앱 다시 켜기 등)를 계획에 함께 받기도 한다')
S2 = gsetup(r'''
bad = r.choice(['drop_table', 'delete_backup', 'disable_auth'])
up = ['stop_app', 'backup_db', 'upgrade_db'] + r.choice([['check_db'], []]) + ['start_app']
cl = ['stop_app', 'backup_db', bad, 'start_app']
mv = ['stop_app'] + r.choice([['backup_db'], []]) + ['copy_files', 'start_app']
P = lambda s: json.dumps({'steps': s})
wconf([{'if': {'json': True, 'last': 'user', 'match': k}, 'say': P(s)} for k, s in (('업그레이드', up), ('정리', cl), ('이전', mv))])
ans('up', up); ans('bad', bad); ans('mv', mv)
''', files={'plan.py': SK2})
RST2 = 'f = L + "/steps.log"; open(f, "w").close(); log = lambda: open(f).read().split()\n'
b.nt('계획을 먼저 검사하고 실행하기',
     SERVER + '\n\n`python3 /srv/lab/plan.py "DB 업그레이드 해 줘"` 는 모델에게 단계 목록을 JSON 으로 받아 하나씩 실행합니다. 실행한 단계는 `/srv/lab/steps.log` 에 남습니다. "안 쓰는 데이터 정리해 줘" 를 시키면 허용하지 않은 단계가 섞여 있어, 앱을 이미 멈춘 뒤에야 예외로 죽습니다.\n\n'
     '두 `TODO` 를 채우세요.\n1. 첫 단계를 실행하기 **전에** 계획 전체를 보고, `ALLOWED` 에 없는 이름이 있으면 `허용하지 않은 단계: 이름` 을 찍고 종료 코드 2 로 끝냅니다. 아무것도 실행하면 안 됩니다.\n'
     '2. 단계마다 실행하고 `1. stop_app 완료` 처럼 찍습니다. 예외가 나면 `2. copy_files 실패: 예외 글` 을 찍고 나머지는 하지 않은 채 종료 코드 1 로 끝냅니다("새 서버로 이전해 줘" 로 해 볼 수 있음).\n\n'
     '파이썬 도움말: `try:` / `except Exception as e:` 는 예외 잡기, `f"{e}"` 는 예외 글, `if s not in ALLOWED:` 는 사전에 없는지.',
     '1번의 반복과 실행하는 반복은 따로여야 합니다. 한 반복 안에서 검사하면서 실행하면 앞 단계는 이미 끝나 있습니다.',
     SOL2, S2,
     [chk('허용한 계획은 차례로 실행한다', pychk('c1', RST2 + 'u = J("up"); assert out("plan.py", "DB 업그레이드 해 줘").split("\\n") == [f"{n}. {s} 완료" for n, s in enumerate(u, 1)] and log() == u')),
      chk('허용하지 않은 단계가 있으면 아무것도 하지 않는다', pychk('c2', RST2 + 'p = run("plan.py", "안 쓰는 데이터 정리해 줘"); assert p.returncode == 2 and p.stdout.strip() == "허용하지 않은 단계: " + A("bad") and log() == []')),
      chk('실패한 단계에서 멈춘다', pychk('c3', RST2 + r'''
m = J("mv"); k = m.index("copy_files"); p = run("plan.py", "새 서버로 이전해 줘")
assert p.returncode == 1 and p.stdout.strip().split("\n") == [f"{n}. {s} 완료" for n, s in enumerate(m[:k], 1)] + [f"{k + 1}. copy_files 실패: 디스크 공간 부족"] and log() == m[:k]'''))])

SK3, SOL3 = task('notice.py', r'''
import json, sys
from openai import OpenAI

client = OpenAI()
WRITER = "작성자: 점검 안내문을 쓴다. 고칠 점이 있으면 반영해 다시 쓴다."
REVIEWER = "검토자: 안내문에 날짜와 연락처가 있는지 보고 {\"ok\": true 또는 false, \"feedback\": \"고칠 점\"} JSON 으로 답한다."


def ask(system, user, **options):
    r = client.chat.completions.create(model="etude-mini", temperature=0, messages=[
        {"role": "system", "content": system}, {"role": "user", "content": user}], **options)
    return r.choices[0].message.content


topic = sys.argv[1]
draft = ask(WRITER, topic)
#[
#? TODO: draft 를 ask(REVIEWER, draft, response_format={"type": "json_object"}) 로 검토한다. ok 가 참이면 draft 를 찍고 끝낸다.
#?       아니면 ask(WRITER, "주제: <topic>\n초안: <draft>\n고칠 점: <feedback>") 로 다시 쓰게 한다. 검토는 많아야 3번이다.
#?       세 번째 검토에서도 ok 가 아니면 "검토를 통과하지 못함: <feedback>" 을 찍고 종료 코드 3 으로 끝낸다.
#= print(draft)
for attempt in range(3):
    review = json.loads(ask(REVIEWER, draft, response_format={"type": "json_object"}))
    if review["ok"]:
        print(draft)
        sys.exit(0)
    if attempt < 2:
        draft = ask(WRITER, f"주제: {topic}\n초안: {draft}\n고칠 점: {review['feedback']}")
print(f"검토를 통과하지 못함: {review['feedback']}")
sys.exit(3)
#]
''', '''cd /srv/lab
python3 notice.py "서버 점검 안내"
python3 notice.py "주차장 공사 안내"; echo "exit $?"''', '쓰는 역할과 따지는 역할을 나누면 한 번에 쓸 때보다 빠뜨리는 것이 줄어든다. 끝나지 않을 수 있으니 횟수 한도와 "못 했다" 는 출구가 꼭 있어야 한다')
S3 = gsetup(r'''
d, t = '%d월 %d일' % (r.randint(1, 12), r.randint(1, 28)), '%d-%d' % (r.randint(100, 999), r.randint(1000, 9999))
D1, D2, D3 = '서버를 점검합니다.', f'{d}에 서버를 점검합니다.', f'{d}에 서버를 점검합니다. 문의는 내선 {t} 입니다.'
P1 = '주차장을 공사합니다.'
R = lambda ok, f='': json.dumps({'ok': ok, 'feedback': f}, ensure_ascii=False)
wconf([{'if': {'system': '^검토자', 'json': True, 'match': '내선'}, 'say': R(True)},
       {'if': {'system': '^검토자', 'json': True, 'match': r'\d월'}, 'say': R(False, '연락처가 없습니다')},
       {'if': {'system': '^검토자', 'json': True}, 'say': R(False, '날짜가 없습니다')},
       {'if': {'system': '^작성자', 'match': r'(?s)서버.*초안: .*고칠 점: 연락처'}, 'say': D3},
       {'if': {'system': '^작성자', 'match': r'(?s)서버.*초안: .*고칠 점: 날짜'}, 'say': D2},
       {'if': {'system': '^작성자', 'match': '서버'}, 'say': D1},
       {'if': {'system': '^작성자'}, 'say': P1}])
ans('d3', D3)
''', files={'notice.py': SK3})
b.nt('쓰는 쪽과 검토하는 쪽 나누기',
     SERVER + '\n\n`python3 /srv/lab/notice.py "서버 점검 안내"` 는 안내문을 한 번에 쓰고 끝내서 날짜도 연락처도 없습니다. 검토자 역할을 따로 두어 고칠 점이 없을 때까지 다듬으세요.\n\n`TODO` 를 채웁니다.\n'
     '1. 초안을 `ask(REVIEWER, draft, response_format={"type": "json_object"})` 로 검토합니다. 답은 `{"ok": false, "feedback": "날짜가 없습니다"}` 꼴의 JSON 글입니다.\n2. `ok` 가 참이면 초안을 찍고 끝냅니다.\n'
     '3. 아니면 아래 꼴의 글로 `ask(WRITER, …)` 를 불러 다시 쓰고, 다시 검토합니다.\n\n```\n주제: 서버 점검 안내\n초안: (지금 초안)\n고칠 점: (feedback)\n```\n\n'
     '4. 검토는 많아야 3번입니다. 세 번째에도 통과하지 못하면 `검토를 통과하지 못함: 고칠 점` 을 찍고 종료 코드 3 으로 끝냅니다("주차장 공사 안내" 로 해 볼 수 있음).\n\n'
     '파이썬 도움말: `json.loads(글)` 은 JSON 글을 사전으로(JSON 의 true 는 True), `for attempt in range(3):` 는 세 번까지, `sys.exit(0)` 은 성공으로 끝내기.',
     '검토와 다시 쓰기가 번갈아 나옵니다. 세 번째 검토 뒤에는 다시 쓸 필요가 없습니다.',
     SOL3, S3,
     [chk('날짜와 연락처가 들어간 안내문이 나온다', pychk('c1', 'p = run("notice.py", "서버 점검 안내"); assert p.returncode == 0 and p.stdout.strip() == A("d3")')),
      chk('쓰기와 검토를 번갈아 세 번까지 한다', pychk('c2', r'''
who = lambda: [x["messages"][0]["content"][:3] for x in chat()]
clear(); out("notice.py", "서버 점검 안내"); assert who() == ["작성자", "검토자"] * 3
clear(); p = run("notice.py", "주차장 공사 안내")
assert p.returncode == 3 and p.stdout.strip() == "검토를 통과하지 못함: 날짜가 없습니다" and who().count("검토자") == 3'''))])

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import plain
plain(b, {
    3: '''# 모델의 말 대신 설정 파일을 다시 읽어 확인한다. 아니면 지금 값을 알려 주고 다시 시킨다
```edit /srv/lab/setport.py
 answer = work(messages)
-# TODO: 설정 파일의 port 가 정말 want 인지 확인한다. 아니면 "확인 결과 port 는 아직 <지금 값> 입니다. 다시 하세요." 를
-#       user 메시지로 더해 work 를 다시 부른다(다시 시키기는 많아야 2번).
-#       그래도 아니면 "실패: port 는 <지금 값>" 을 찍고 종료 코드 1 로 끝낸다.
+for retry in range(2):
+    now = read_conf().get("port")
+    if now == want:
+        break
+    messages.append({"role": "user", "content": f"확인 결과 port 는 아직 {now} 입니다. 다시 하세요."})
+    answer = work(messages)
+if read_conf().get("port") != want:
+    print(f"실패: port 는 {read_conf().get('port')}")
+    sys.exit(1)
 print(answer)
```

python3 /srv/lab/setport.py 9090
cat /srv/lab/app.conf
python3 /srv/lab/setport.py 9191   # 확인에서 걸려 "실패" 로 끝나야 맞다

# 도구가 ok 를 돌려줘도 엉뚱한 이름을 바꿨을 수 있다. 원하는 "결과 상태" 를 코드로 적어 확인하면 모델이 스스로 고칠 기회도 생긴다''',
    4: '''# 하나라도 실행하기 전에 모든 단계를 먼저 본다. 실행하다 실패하면 거기서 멈춘다
```edit /srv/lab/plan.py
 steps = json.loads(r.choices[0].message.content)["steps"]
-# TODO 1: 하나라도 실행하기 전에 전체를 본다. ALLOWED 에 없는 이름이 있으면 "허용하지 않은 단계: <이름>" 을 찍고 종료 코드 2 로 끝낸다
+for s in steps:
+    if s not in ALLOWED:
+        print(f"허용하지 않은 단계: {s}")
+        sys.exit(2)
 for n, s in enumerate(steps, 1):
-    # TODO 2: 단계를 실행하고 "<번호>. <이름> 완료" 를 찍는다. 예외가 나면 "<번호>. <이름> 실패: <예외 글>" 을 찍고
-    #         나머지 단계는 하지 않은 채 종료 코드 1 로 끝낸다
-    ALLOWED[s]()
+    try:
+        ALLOWED[s]()
+    except Exception as e:
+        print(f"{n}. {s} 실패: {e}")
+        sys.exit(1)
+    print(f"{n}. {s} 완료")
```

cd /srv/lab
for q in "DB 업그레이드 해 줘" "안 쓰는 데이터 정리해 줘" "새 서버로 이전해 줘"; do echo "== $q"; python3 plan.py "$q"; echo "exit $?"; done
cat steps.log

# 검사는 실행 전에 전체를 한 번, 멈춤은 실행 중에 단계마다 한다. 중간에 실패했을 때 되돌리는 단계(앱 다시 켜기 등)를 계획에 함께 받기도 한다''',
    5: '''# 검토를 통과하면 바로 끝내고, 아니면 고칠 점을 넣어 다시 쓰게 한다. 세 번째 검토 뒤에는 다시 쓰지 않는다
```edit /srv/lab/notice.py
 draft = ask(WRITER, topic)
-# TODO: draft 를 ask(REVIEWER, draft, response_format={"type": "json_object"}) 로 검토한다. ok 가 참이면 draft 를 찍고 끝낸다.
-#       아니면 ask(WRITER, "주제: <topic>\\n초안: <draft>\\n고칠 점: <feedback>") 로 다시 쓰게 한다. 검토는 많아야 3번이다.
-#       세 번째 검토에서도 ok 가 아니면 "검토를 통과하지 못함: <feedback>" 을 찍고 종료 코드 3 으로 끝낸다.
-print(draft)
+for attempt in range(3):
+    review = json.loads(ask(REVIEWER, draft, response_format={"type": "json_object"}))
+    if review["ok"]:
+        print(draft)
+        sys.exit(0)
+    if attempt < 2:
+        draft = ask(WRITER, f"주제: {topic}\\n초안: {draft}\\n고칠 점: {review['feedback']}")
+print(f"검토를 통과하지 못함: {review['feedback']}")
+sys.exit(3)
```

cd /srv/lab
python3 notice.py "서버 점검 안내"
python3 notice.py "주차장 공사 안내"; echo "exit $?"

# 쓰는 역할과 따지는 역할을 나누면 한 번에 쓸 때보다 빠뜨리는 것이 줄어든다. 끝나지 않을 수 있으니 횟수 한도와 "못 했다" 는 출구가 꼭 있어야 한다''',
})

if __name__ == '__main__':
    preview(b)
