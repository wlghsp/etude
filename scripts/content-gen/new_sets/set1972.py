import sys, os, random; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from design_kit import *
from skel_sol import skel
# 세트 1972: 시스템 설계 단원 252(일관성과 정족수) 실습 2. 주인이 여럿이거나 바뀔 때 무엇을 믿을까. docs/specs/spec_system_design_category.md "단원 추가 3".
# 겹침: 펜싱 토큰(861·1059)은 잠금의 번호, 916~919 는 전환 절차. 여기서는 합칠 수 있는 셈과 과반이 가진 기록·임기.
MERGE = '''
# 사용: python3 /srv/lab/merge.py 내기록 받은기록...      기록은 "지역 그지역이더한수" 이다
import sys
mine = {}
for path in sys.argv[1:]:
    for line in open(path):
        region, n = line.split()
        #[ mine[region] 을 지금 가진 수 mine.get(region, 0) 과 받은 수 int(n) 가운데 큰 것으로 바꾼다. 더하면 안 된다
        #> 지역마다의 수는 늘기만 하니 큰 것이 새것이다. 같은 기록을 두 번 받아도, 순서가 바뀌어도 결과가 같다
        #| mine[region] = mine.get(region, 0) + int(n)
        mine[region] = max(mine.get(region, 0), int(n))
        #]
print(' '.join(f'{r}={n}' for r, n in sorted(mine.items())), '합계', sum(mine.values()))
'''
COMMIT = '''
# 사용: python3 /srv/lab/commit.py 서버마다_받은_마지막_번호...      (주 서버 자신의 것도 넣는다)
import sys
have = [int(x) for x in sys.argv[1:]]
need = len(have) // 2 + 1                # 과반
#[ need 대 이상이 가진 가장 큰 번호를 sure 에 넣는다. 큰 것부터 세우면(sorted(have, reverse=True)) need 번째 값이다
#> 큰 순서로 세워 need 번째에 있는 번호는 앞의 서버들도 모두 가지고 있다
#| sure = max(have)
sure = sorted(have, reverse=True)[need - 1]
#]
print(f'서버 {len(have)}대, 과반 {need}대. {sure}번까지 확정. 아직 확정 아님: {max(have) - sure}건')
'''
TERM = '''
# 사용: python3 /srv/lab/follow.py 받은메시지      줄마다 "임기 보낸서버 번호 값". 주 서버가 바뀔 때마다 임기가 1 오른다
import sys
term, log, refused = 0, {}, 0
for line in open(sys.argv[1]):
    t, sender, index, value = line.split()
    t, index = int(t), int(index)
    #[ 메시지의 임기 t 가 지금 아는 임기 term 보다 작으면 refused 를 1 올리고 continue 로 넘어간다
    #> 물러난 줄 모르는 옛 주 서버의 말이다. 새 주 서버를 한 번이라도 만났으면 옛 임기의 말은 듣지 않는다
    if t < term:
        refused += 1
        continue
    #]
    term = t
    log[index] = (value, sender)
for i in sorted(log):
    print(f'{i}번 {log[i][0]} ({log[i][1]})')
print(f'지금 임기 {term}, 거절 {refused}건')
'''
MSG = '3 A 1 price=100\n3 A 2 price=110\n4 B 3 price=120\n3 A 3 price=90\n4 B 4 price=130\n3 A 4 price=80\n'
def grade(script, ref, label, src):
    from skel_sol import _parse
    full = '\n'.join(_parse(ref)[1])
    return py(label, f"""
import random, subprocess, sys, tempfile
r = random.Random(); d = tempfile.mkdtemp()
open(d + '/ref.py', 'w').write({full!r})
def f(name, rows):
    open(d + '/' + name, 'w').write(''.join(rows)); return d + '/' + name
def run(s, a):
    x = subprocess.run([sys.executable, s, *a], capture_output=True, text=True, timeout=8)
    return x.stdout.split() if x.returncode == 0 else None
{src}
for a in A:
    want, got = run(d + '/ref.py', a), run({script!r}, a)
    if not got or want != got: sys.exit(1)
""")
b = SetBuilder(1972, '주인이 여럿이거나 바뀔 때의 실습: 두 지역의 수 합치기, 과반이 가진 번호, 물러난 주 서버의 말',
               '서버 여러 대가 같은 답에 이르려면 규칙이 필요합니다. 합칠 때 두 번 세지 않는 규칙, 확정됐다고 말해도 되는 규칙, 옛 주인의 말을 거절하는 규칙을 한 줄씩 채워 봅니다.',
               'linux', '시스템 설계', 252, 0, '🗳️',
               [{"title": "The Raft Consensus Algorithm", "url": "https://raft.github.io/"},
                {"title": "CRDT.tech", "url": "https://crdt.tech/"}], 1972)
b.use_case = '"과반이 동의했다", "임기가 바뀌었다" 는 말이 나오는 장애 기록을 읽고 무엇이 지켜졌는지 설명할 수 있어요.'
b.advanced = True
b.nt('같은 소식을 두 번 들어도 틀리지 않는 셈',
     '좋아요를 서울과 도쿄에서 저마다 받고, 가끔 서로의 기록을 주고받습니다. 기록에는 **지역마다** 그 지역이 더한 수를 따로 적습니다.\n\n```\n서울이 가진 기록 seoul.txt     도쿄가 보낸 기록 tokyo.txt\nseoul 120                     seoul 100\ntokyo 80                      tokyo 95\n```\n\n'
     '지금 `/srv/lab/merge.py` 는 받은 수를 **더해서** 부풀립니다. 맞게 합치도록 고치고, 도쿄의 기록을 한 번 받을 때와 **두 번** 받을 때의 합계가 같은지 보세요.',
     '도쿄가 아는 "서울 100" 은 서울이 이미 아는 120 보다 새로운 소식일까요?',
     '\n\n# 합계는 120 + 95 = 215 이고 두 번 받아도 그대로다. 네트워크가 같은 메시지를 다시 보내도 걱정이 없다.\n# 좋아요 취소처럼 줄어드는 일이 있으면 이 규칙이 깨진다. 더한 수와 뺀 수를 따로 적어 저마다 큰 것을 고르고 마지막에 뺀다\n',
     setup(('/srv/lab/seoul.txt', 'seoul 120\ntokyo 80\n'), ('/srv/lab/tokyo.txt', 'seoul 100\ntokyo 95\n')),
     [grade('/srv/lab/merge.py', MERGE, '여러 번, 다른 순서로 받아도 바르게 합친다', '''
fs = [f(f'g{i}', [f'{z} {r.randint(1, 500)}\\n' for z in 'abcd' if r.random() < 0.8] + ['e 3\\n']) for i in range(4)]
A = [r.choices(fs, k=5) for _ in range(5)]''')])
b.nt('몇 번까지 확정됐다고 말해도 될까',
     '주 서버가 번호를 매긴 기록을 다른 서버들에 보냅니다. 서버 다섯 대가 받은 마지막 번호는 주 서버부터 `9 7 9 4 6` 입니다. 주 서버가 지금 사라져도 **절대 잃지 않는** 것은 몇 번까지일까요?\n\n'
     '과반(3대)이 가진 기록은, 나중에 어떤 3대가 모여 새 주 서버를 뽑아도 그 가운데 한 대는 가지고 있습니다. 그리고 새 주 서버는 모인 서버 가운데 기록이 가장 앞선 서버가 맡습니다. (이 기록은 모두 지금 주 서버가 뽑힌 뒤에 쓴 것이라고 합시다.) `/srv/lab/commit.py` 는 지금 가장 큰 번호를 확정으로 치고 있습니다. 고친 뒤 다섯 대와, 서버 하나가 9번까지 따라온 `9 9 9 4 6` 을 견줘 보세요.',
     '큰 것부터 세우면 9 9 7 6 4 입니다. 세 번째에 있는 번호를 가진 서버는 몇 대인가요?',
     '\n\n# 첫 경우는 7번까지다. 9번을 가진 서버는 두 대뿐이라 그 둘이 사라지면 없던 일이 된다.\n# 한 대만 더 따라오면 9번까지 확정된다. 가장 느린 서버(4번)는 결과에 영향을 주지 않는다. 과반만 기다리면 되는 까닭이다\n',
     setup(),
     [grade('/srv/lab/commit.py', COMMIT, '서버 수가 달라도 과반이 가진 번호를 찾는다', 'A = [[str(r.randint(1, 40)) for _ in range(n)] for n in (3, 4, 5, 7) for _ in range(6)]')])
b.nt('물러난 줄 모르는 주 서버',
     '주 서버 A(임기 3)의 네트워크가 잠깐 끊긴 사이에 B 가 새 주 서버(임기 4)로 뽑혔습니다. 다시 이어진 A 는 아직 자기가 주 서버인 줄 알고 기록을 보냅니다. `/srv/lab/msg.txt` 는 한 서버가 받은 메시지입니다.\n\n```\n임기 보낸서버 번호 값\n4    B       3    price=120\n3    A       3    price=90\n```\n\n'
     '지금 `/srv/lab/follow.py` 는 늦게 온 A 의 말로 B 의 기록을 덮어씁니다. 옛 임기의 메시지를 거절하도록 고치세요.',
     '`term` 은 지금까지 본 가장 큰 임기입니다.',
     '\n\n# 고치기 전에는 3번이 price=90, 4번이 price=80 이었다. 고친 뒤에는 120 과 130 이고 두 건을 거절했다.\n# A 는 과반에게 거절당하므로 자기 기록을 확정할 수 없다. 거절하는 답에 새 임기를 실어 보내면 A 도 물러난다.\n# 시계를 쓰지 않았다는 것이 중요하다. "누가 나중인가" 를 시각이 아니라 뽑을 때마다 오르는 번호로 정한다\n',
     setup(('/srv/lab/msg.txt', MSG)),
     [grade('/srv/lab/follow.py', TERM, '다른 메시지에서도 옛 임기의 말만 거절한다', '''
A = []
for _ in range(6):
    t, rows = 1, []
    for i in range(40):
        if r.random() < 0.15: t += 1
        rows.append(f'{max(1, t - r.choice((0, 0, 0, 1, 2)))} s{r.randint(1, 3)} {r.randint(1, 15)} v{r.randint(1, 99)}\\n')
    A.append([f(f'm{_}', rows)])''')])
b.choice('두 대만 남은 쪽의 주 서버',
         '서버 다섯 대가 2대와 3대로 갈라졌고, 주 서버는 **2대 쪽**에 있습니다. 2대 쪽의 앱이 주 서버에 쓰기를 보냈습니다. 올바르게 만든 시스템이라면 어떤 일이 벌어질까요?',
         '2대는 과반인가요? 3대 쪽에서는 그동안 무엇을 할 수 있나요?',
         ['주 서버가 살아 있으니 쓰기는 평소처럼 성공하고, 다시 이어지면 두 쪽의 쓰기를 시각 순서로 합쳐 하나로 만든다', '2대 쪽의 쓰기는 확정되지 못하고 기다리다 실패한다. 3대 쪽은 새 주 서버를 뽑아 계속 일한다', '다섯 대가 모두 이어질 때까지 양쪽이 모두 멈춘다', '2대 쪽은 확정하고 3대 쪽은 멈춘다. 주 서버가 있는 쪽이 옳다'], 1,
         '2대는 과반(3대)에 모자라 아무것도 확정하지 못합니다. 그래서 두 쪽이 서로 다른 값을 확정하는 일이 **생길 수 없습니다**. 3대 쪽은 임기를 올려 새 주 서버를 뽑고 일을 이어 갑니다. 다시 이어지면 2대 쪽의 확정되지 않은 기록은 버려지고 새 기록을 받습니다.\n\n'
         '- 시각으로 합치는 방식은 같은 좌석을 두 번 파는 일을 막지 못합니다.\n- 모두 멈출 필요는 없습니다. 서버를 다섯 대 두는 까닭이 이것입니다.')
b.fill('과반의 셈',
       '과반이 확정하는 시스템에서 서버 수를 정합니다.',
       '과반은 서버 수를 2로 나눈 몫에 1을 더한 값입니다. 죽어도 되는 수는 전체에서 과반을 뺀 값입니다.',
       '7대면 과반은 {0}, {1}까지 죽어도 된다. 그러나 쓰기마다 더 많은 서버의 답을 기다리므로 {2}', ['4대', '3대', '5대', '서버를 늘린다고 쓰기가 빨라지지는 않는다', '서버를 늘리는 만큼 쓰기가 빨라진다'], [0, 1, 3],
       '7 ÷ 2 = 3 에 1을 더해 **4대**, 7 − 4 = **3대**입니다. 과반으로 확정하는 저장소는 서버를 늘리면 튼튼해질 뿐 **더 많은 쓰기를 받지는 못합니다**. 모든 쓰기가 주 서버 하나를 지나고, 나머지는 같은 것을 받아 적습니다. 많은 쓰기를 받으려면 데이터를 나눠 저마다 다른 과반 묶음에 맡깁니다.')
skel(b, {1: dict(file='/srv/lab/merge.py', code=MERGE, runs=['cd /srv/lab; python3 merge.py seoul.txt tokyo.txt', 'cd /srv/lab; python3 merge.py seoul.txt tokyo.txt tokyo.txt']),
         2: dict(file='/srv/lab/commit.py', code=COMMIT, runs=['python3 /srv/lab/commit.py 9 7 9 4 6', 'python3 /srv/lab/commit.py 9 9 9 4 6']),
         3: dict(file='/srv/lab/follow.py', code=TERM, runs=['python3 /srv/lab/follow.py /srv/lab/msg.txt'])})
if __name__ == '__main__':
    preview(b)
