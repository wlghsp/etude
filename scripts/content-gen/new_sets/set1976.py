import sys, os, random; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from design_kit import *
from skel_sol import skel
# 세트 1976: 시스템 설계 단원 254(흐르는 데이터 집계) 실습 2. 창을 닫는 시각, 고친 수를 받는 쪽, 죽어도 맞는 수. docs/specs/spec_system_design_category.md "단원 추가 3".
# 겹침: 1699:7(제때 온 것과 늦게 온 것 가르기, SQL), 1709(재전송 건너뛰기). 여기서는 닫는 시각이 나아가는 규칙과 상태 저장.
rnd = random.Random(1976)
WIN = '''
# 사용: python3 /srv/lab/window.py 기록      줄마다 "일어난분 값", 도착한 순서대로. 5분 창으로 더한다
import sys
SIZE, LATE = 5, 3          # 5분 창, 3분까지 늦는 것을 기다린다
mark = 0                   # 여기 앞의 일은 다 왔다고 치는 시각
open_, dropped = {}, 0     # 창의 시작 -> 합
for line in open(sys.argv[1]):
    t, value = map(int, line.split())
    start = t // SIZE * SIZE
    if start + SIZE <= mark:            # 이미 닫은 창의 기록이다
        dropped += 1
        continue
    open_[start] = open_.get(start, 0) + value
    #[ mark 를 (t - LATE) 로 나아가게 한다. 단, 늦게 온 기록 때문에 뒤로 가면 안 된다. max() 를 쓴다
    #> 지금까지 본 가장 늦은 시각에서 3분을 뺀 때까지는 다 왔다고 친다. 한 번 나아간 시각은 돌아오지 않는다
    #| mark = t
    mark = max(mark, t - LATE)
    #]
    #[ 끝나는 시각(s + SIZE)이 mark 보다 작거나 같은 창 s 만 done 에 고른다
    #> 창의 끝까지 다 왔다고 칠 수 있을 때만 닫는다
    #| done = [s for s in open_ if s < mark]
    done = [s for s in open_ if s + SIZE <= mark]
    #]
    for s in sorted(done):
        print(f'{s}~{s + SIZE}분 합계 {open_.pop(s)}')
print(f'아직 열린 창 {len(open_)}개, 늦어서 못 센 기록 {dropped}건')
'''
SINK = '''
# 사용: python3 /srv/lab/sink.py 결과      줄마다 "창 판 합계". 늦은 기록이 오면 판을 올려 고친 합계를 다시 보낸다
import sys
table = {}                 # 창 -> (판, 합계)
for line in open(sys.argv[1]):
    window, version, total = line.split()
    version, total = int(version), int(total)
    old = table.get(window, (0, 0))
    #[ 받은 판이 가진 판 old[0] 보다 클 때만 table[window] 를 (version, total) 로 바꾼다. 더하지 않는다
    #> 보낸 것은 "더할 수" 가 아니라 "이 창의 지금 합계" 다. 판을 견주면 두 번 오거나 순서가 바뀌어도 맞다
    #| table[window] = (version, old[1] + total)
    if version > old[0]:
        table[window] = (version, total)
    #]
for window in sorted(table):
    print(window, table[window][1])
print('모두', sum(t for _, t in table.values()))
'''
SAVE = '''
# 사용: python3 /srv/lab/count.py 기록 상태파일      100줄마다 상태를 저장한다. CRASH=3 을 주면 세 번째 고비에서 죽는다
import sys, os, json
path, state_path = sys.argv[1:3]
crash_at, step = int(os.environ.get('CRASH', 0)), 0
def crash():                            # 실제로는 언제 죽을지 모른다
    global step
    step += 1
    if step == crash_at:
        print('죽음!'); sys.stdout.flush(); os._exit(1)
def put(state):                         # 새 파일에 다 쓴 뒤 이름을 바꿔, 반만 쓰인 상태가 남지 않는다
    with open(state_path + '.new', 'w') as f:
        json.dump(state, f)
    os.replace(state_path + '.new', state_path)
    crash()                             # 저장한 바로 뒤가 가장 위험한 고비다
state = json.load(open(state_path)) if os.path.exists(state_path) else {'count': 0, 'offset': 0}
count, offset = state['count'], state['offset']
lines = open(path).read().split()
for i in range(offset, len(lines)):
    count += int(lines[i])
    if (i + 1) % 100 == 0 or i + 1 == len(lines):
        #[ 아래 두 줄을 put() 한 번으로 바꾼다. count 와, 다음에 읽을 자리 offset(i + 1)을 함께 담는다
        #> 둘이 한 파일에 한 번에 들어가니, 언제 죽어도 "여기까지 읽은 합계" 가 맞다
        #| put({'count': count, 'offset': offset})
        #| put({'count': count, 'offset': i + 1})
        put({'count': count, 'offset': i + 1})
        #]
        offset = i + 1
print(f'{offset}줄까지 읽음, 합계 {count}')
'''
def flow(n=220):
    out, t = [], 0
    for _ in range(n):
        t += rnd.choice((0, 0, 0, 1))
        out.append(f'{max(0, t - rnd.choice([0] * 6 + [1, 2, 3] + ([9] if rnd.random() < 0.2 else [])))} {rnd.randint(1, 9)}\n')
    return ''.join(out)
FLOW = flow()
NUM = [rnd.randint(1, 9) for _ in range(1000)]
RES = '09:00 1 120\n09:05 1 80\n09:00 2 135\n09:10 1 60\n09:05 2 95\n09:05 2 95\n09:05 1 80\n09:00 3 140\n'
def grade(script, ref, label, src, crash=False):
    from skel_sol import _parse
    full = '\n'.join(_parse(ref)[1])
    return py(label, f"""
import random, subprocess, sys, tempfile, os
r = random.Random(); d = tempfile.mkdtemp()
open(d + '/ref.py', 'w').write({full!r})
def f(name, rows):
    open(d + '/' + name, 'w').write(''.join(rows)); return d + '/' + name
def run(s, a, env=None):
    x = subprocess.run([sys.executable, s, *a], capture_output=True, text=True, timeout=8, env=dict(os.environ, **(env or {{}})))
    return x.stdout.split() if x.returncode == 0 else None
{src}
""")
EQ = '''
for a in A:
    want, got = run(d + '/ref.py', a), run('%s', a)
    if not got or want != got: sys.exit(1)'''
b = SetBuilder(1976, '흐르는 집계를 만들어 보기: 창을 닫는 시각, 고친 수 받기, 죽었다 살아나도 맞는 합계',
               '흐르는 집계에서 사고가 잦은 세 곳을 직접 채웁니다. 늦은 기록을 기다렸다 창을 닫고, 고쳐서 다시 온 수를 바르게 받고, 도중에 죽여도 합계가 맞게 만듭니다.',
               'linux', '시스템 설계', 254, 0, '🚰',
               [{"title": "Apache Flink: Generating Watermarks", "url": "https://nightlies.apache.org/flink/flink-docs-stable/docs/dev/datastream/event-time/generating_watermarks/"},
                {"title": "Python: os.replace", "url": "https://docs.python.org/ko/3/library/os.html#os.replace"}], 1976)
b.use_case = '흐름 처리 도구의 워터마크, 업서트, 체크포인트라는 설정이 저마다 어떤 사고를 막는지 말로 설명할 수 있어요.'
b.advanced = True
b.nt('창을 언제 닫을까',
     '`/srv/lab/flow.txt` 는 도착한 순서대로 적힌 기록 220건입니다(`일어난분 값`). 5분마다 합계를 내는데, **3분까지 늦는 것**은 기다리기로 했습니다.\n\n'
     '지금 `/srv/lab/window.py` 는 기다리지 않고 닫아서, 같은 창이 여러 번 나오고 못 센 기록도 많습니다. 두 곳을 고치세요.\n\n- 닫는 기준 시각 `mark` 는 지금까지 본 가장 늦은 시각보다 3분 앞입니다. **뒤로 가지 않습니다.**\n- 창은 그 끝이 `mark` 에 닿았을 때 닫습니다.',
     '12분의 기록까지 봤다면 `mark` 는 9 입니다. 5~10분 창은 닫아도 될까요?',
     '\n\n# 창마다 합계가 한 번씩만 나오고, 못 센 것은 9분이나 늦게 온 몇 건뿐이다.\n# LATE 를 10 으로 바꿔 돌려 보면 못 센 것이 0 이 되는 대신 창이 더 늦게 닫히고 열린 창이 는다. 이 기준 시각을 워터마크라고 부른다\n',
     setup(('/srv/lab/flow.txt', FLOW)), [grade('/srv/lab/window.py', WIN, '다른 기록에서도 창을 제때 한 번만 닫는다', '''
A, t, rows = [], 0, []
for i in range(300):
    t += r.choice((0, 0, 1)); rows.append(f'{max(0, t - r.choice((0, 0, 0, 1, 2, 3, 5, 12)))} {r.randint(1, 9)}\\n')
A = [[f('w', rows)]]''' + EQ % '/srv/lab/window.py')])
b.nt('고친 수를 받는 쪽',
     '창을 닫은 뒤에 늦은 기록이 오면, 집계 쪽은 **고친 합계를 다시** 보냅니다. `/srv/lab/result.txt` 는 화면 쪽이 받은 결과입니다.\n\n```\n창    판 합계\n09:00 1  120\n09:00 2  135     ← 늦은 15가 더해진 새 합계\n```\n\n'
     '그런데 네트워크 때문에 같은 줄이 두 번 오기도 하고 옛 판이 나중에 오기도 합니다. 지금 `/srv/lab/sink.py` 는 받는 대로 더합니다. 창마다 **가장 새 판의 합계 하나**만 남기세요.',
     '`old[0]` 은 지금 가진 판입니다. 받은 판이 그보다 크지 않으면 아무것도 하지 않습니다.',
     '\n\n# 09:00 140, 09:05 95, 09:10 60, 모두 295 다.\n# "15를 더해라" 대신 "지금 합계는 135다" 를 보내면 몇 번을 받아도 결과가 같다. DB 라면 INSERT ... ON DUPLICATE KEY UPDATE 에 판을 견주는 조건을 붙인다\n',
     setup(('/srv/lab/result.txt', RES)), [grade('/srv/lab/sink.py', SINK, '겹치고 뒤섞인 결과에서도 새 판만 남긴다', '''
V = {(w, v): r.randint(10, 99) for w in 'abcde' for v in range(1, r.randint(2, 5))}
rows = [f'{w} {v} {n}\\n' for (w, v), n in V.items()] ; rows += r.sample(rows, 4); r.shuffle(rows)
A = [[f('s', rows)]]''' + EQ % '/srv/lab/sink.py')])
b.nt('도중에 죽여도 맞는 합계',
     '`/srv/lab/count.py` 는 숫자 1,000개를 더하면서 100줄마다 **합계**와 **다음에 읽을 자리**를 상태 파일에 저장합니다. 그런데 둘을 두 번에 나눠 저장합니다. 그 사이에서 죽여 보세요.\n\n'
     '```\ncd /srv/lab; rm -f state.json\nCRASH=3 python3 count.py num.txt state.json     # 도중에 죽는다\npython3 count.py num.txt state.json             # 이어서 센다\n'
     'awk \'{s += $1} END {print s}\' num.txt          # 진짜 합계\n```\n\n'
     '두 합계가 다른 것을 확인한 뒤, 언제 죽어도 맞도록 고치세요.',
     '`put()` 은 상태를 통째로 바꿉니다. 두 값을 한 번에 넣으면 그 사이라는 것이 없어집니다.',
     '\n\n# 고치기 전에는 100줄을 두 번 더해 합계가 더 크다. 고친 뒤에는 어디서 죽어도 진짜 합계와 같다.\n# 저장한 뒤에 죽기 전까지 센 것은 사라지지만, 자리도 함께 옛것이라 다시 읽어 센다. 다시 하는 것과 두 번 세는 것은 다르다\n',
     setup(('/srv/lab/num.txt', '\n'.join(map(str, NUM)) + '\n')),
     [grade('/srv/lab/count.py', SAVE, '여러 자리에서 죽였다 살려도 합계가 맞다', '''
xs = [r.randint(1, 50) for _ in range(730)]; p = f('n', [f'{x}\\n' for x in xs])
for k in range(1, 15):
    st = f'{d}/st{k}'
    run('/srv/lab/count.py', [p, st], {'CRASH': str(k)})
    got = run('/srv/lab/count.py', [p, st])
    if not got or got[-1] != str(sum(xs)): sys.exit(1)
import json
st = d + '/one'
run('/srv/lab/count.py', [p, st], {'CRASH': '3'})
if json.load(open(st)).get('offset') not in (200, 300): sys.exit(1)''')])
b.choice('바깥으로 나가는 일은 되돌릴 수 없다',
         '3번처럼 고쳐 합계는 언제나 맞습니다. 그런데 이 프로그램이 합계가 1만을 넘을 때 **문자 메시지**도 보냅니다. 도중에 죽었다 살아나면 문자가 두 번 갑니다. 왜 합계와 다르고, 어떻게 해야 할까요?',
         '문자를 보낸 일도 상태 파일을 옛것으로 되돌리면 없던 일이 되나요?',
         ['상태 저장이 늦어서 생긴다. 100줄이 아니라 한 줄마다 저장하면 문자도 절대 두 번 가지 않게 되고 합계도 더 정확해진다', '문자는 이 프로그램이 되돌릴 수 없는 바깥의 일이다. 창 이름으로 만든 번호를 함께 보내, 받는 쪽이 같은 번호를 거르게 한다', '문자 회사의 잘못이다. 다시 보내지 않는 회사로 바꾼다', '문자를 먼저 보내고 합계를 나중에 더하면 순서가 맞아, 어느 순간에 죽더라도 문자는 언제나 한 번만 간다'], 1,
         '합계는 우리 상태라 자리와 함께 옛것으로 돌아가고 다시 셉니다. 문자는 이미 떠났습니다. 다시 세면서 다시 보내는 것을 막으려면, 몇 번을 보내도 **같은 번호**가 붙어야 합니다. "알림:09:00 창" 처럼 내용에서 정해지는 번호면 됩니다.\n\n'
         '- 한 줄마다 저장해도 보내고 나서 저장하기 전의 틈이 남습니다. 게다가 저장이 100배로 늘어납니다.\n- 순서를 바꿔도 죽는 자리만 달라집니다.')
b.fill('저장 간격 정하기',
       '1초에 5만 건을 세는 프로그램이 상태를 60초마다 저장합니다. 저장 한 번에 2초가 걸리고, 다시 켜진 뒤에는 밀린 것을 1초에 15만 건씩 읽을 수 있습니다. 저장 직전에 죽었다고 하고 빈칸을 채우세요.',
       '다시 세어야 하는 것은 마지막으로 저장한 뒤의 것입니다. 따라잡는 동안에도 새 기록이 1초에 5만 건씩 옵니다.',
       '다시 세는 것은 50,000 × 60 = {0}, 따라잡는 데는 300만 ÷ (15만 − 5만) = {1} 가 걸린다. 간격을 10초로 줄이면 따라잡기는 짧아지지만 {2}', ['300만 건', '30만 건', '30초', '20초', '일하는 시간의 20% 를 저장에 쓴다', '저장에 쓰는 시간도 함께 줄어든다'], [0, 2, 4],
       '밀린 것을 읽는 속도에서 **새로 오는 속도를 빼야** 합니다. 300만 ÷ 10만 = **30초**입니다(다시 켜는 시간은 뺐습니다). 읽는 속도가 1초에 5만 건뿐이라면 영영 따라잡지 못합니다. 간격 10초에 저장 2초면 **20%** 를 저장에 쓰니, 60초(약 3%)와 10초 사이에서 "몇 초 늦어도 되나" 로 정합니다.')
skel(b, {1: dict(file='/srv/lab/window.py', code=WIN, runs=['python3 /srv/lab/window.py /srv/lab/flow.txt']),
         2: dict(file='/srv/lab/sink.py', code=SINK, runs=['python3 /srv/lab/sink.py /srv/lab/result.txt']),
         3: dict(file='/srv/lab/count.py', code=SAVE, runs=['cd /srv/lab; rm -f state.json; CRASH=3 python3 count.py num.txt state.json; python3 count.py num.txt state.json', "awk '{s += $1} END {print s}' /srv/lab/num.txt"])})
if __name__ == '__main__':
    preview(b)
