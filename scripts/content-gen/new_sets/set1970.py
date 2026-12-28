import sys, os, random; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from design_kit import *
from skel_sol import skel
# 세트 1970: 시스템 설계 단원 252(일관성과 정족수) 쉬운 첫 실습. 복제본 다섯 개에서 몇 곳에 쓰고 몇 곳에서 읽을까. docs/specs/spec_system_design_category.md "단원 추가 3".
# 겹침: 1697(제품의 일관성 수준에서 성공하는 요청 가리기). 여기서는 겹침이 왜 필요한지 모든 경우를 돌려 보고, 낡은 복제본을 읽을 때 고친다.
READ = '''
# 사용: python3 /srv/lab/read.py 열쇠 복제본...      복제본 파일은 "열쇠 판 값" 이다. 판이 클수록 새것이다
import sys
key, nodes = sys.argv[1], sys.argv[2:]
answers = []
for path in nodes:
    for line in open(path):
        k, ver, value = line.split()
        if k == key:
            answers.append((int(ver), value))
            print(f'  {path.split("/")[-1]}: {ver}판 {value}')
if not answers:
    sys.exit('없음')
#[ answers 에서 판이 가장 큰 것을 best 로 고른다. max() 를 쓴다. (판, 값) 짝은 앞의 것부터 견준다
#> 먼저 온 답이 아니라 판이 가장 큰 답이 새것이다
#| best = answers[0]
best = max(answers)
#]
print(f'{key} = {best[1]} ({best[0]}판)')
'''
ALL = '''
# 사용: python3 /srv/lab/all.py N W R      W 곳에 쓴 뒤 R 곳에서 읽는 모든 경우를 돌려 본다
import sys
from itertools import combinations
N, W, R = map(int, sys.argv[1:4])
total = stale = 0
for wrote in combinations(range(N), W):        # 새 값을 받은 복제본들
    for read in combinations(range(N), R):     # 읽을 때 답한 복제본들
        total += 1
        #[ 읽은 곳 read 와 쓴 곳 wrote 에 함께 든 복제본이 하나도 없으면 stale 을 1 올린다. set(a) & set(b) 가 비었는지 본다
        #> 한 곳이라도 겹치면 그곳이 새 판을 알려 준다. 하나도 안 겹칠 때만 낡은 값을 읽는다
        if not set(wrote) & set(read):
            stale += 1
        #]
print(f'N={N} W={W} R={R}: {total}가지 가운데 낡은 값을 읽는 경우 {stale}가지')
'''
REPAIR = '''
# 사용: python3 /srv/lab/repair.py 열쇠 복제본...      읽으면서 낡은 복제본을 고친다
import sys
key, nodes = sys.argv[1], sys.argv[2:]
def load(path): return {k: (int(v), x) for k, v, x in map(str.split, open(path))}
def save(path, d): open(path, 'w').write(''.join(f'{k} {v} {x}\\n' for k, (v, x) in sorted(d.items())))
data = {p: load(p) for p in nodes}
best = max(d.get(key, (0, '')) for d in data.values())
fixed = 0
for path, d in data.items():
    #[ 이 복제본의 판이 best 의 판보다 작으면 d[key] 를 best 로 바꾸고 save(path, d) 로 적은 뒤 fixed 를 1 올린다. 없는 열쇠는 0판으로 친다
    #> 읽느라 이미 답을 견줬으니, 뒤처진 곳에 새 값을 돌려주는 일은 거의 공짜다
    #| pass
    if d.get(key, (0, ''))[0] < best[0]:
        d[key] = best
        save(path, d)
        fixed += 1
    #]
print(f'{key} = {best[1]} ({best[0]}판), 고친 복제본 {fixed}곳')
'''
V = {'cart': [(6, 'apple'), (7, 'apple,milk'), (7, 'apple,milk'), (6, 'apple'), (7, 'apple,milk')],
     'name': [(3, 'minji')] * 5, 'theme': [(1, 'dark'), None, (2, 'light'), (2, 'light'), (1, 'dark')]}
NODES = [(f'/srv/lab/n{i + 1}.txt', ''.join(f'{k} {v[i][0]} {v[i][1]}\n' for k, v in V.items() if v[i])) for i in range(5)]
def grade(script, ref, label, kind):
    from skel_sol import _parse
    full = '\n'.join(_parse(ref)[1])
    return py(label, f"""
import random, subprocess, sys, tempfile, os, shutil
r = random.Random(); d = tempfile.mkdtemp()
def make(dst):
    os.makedirs(dst, exist_ok=True)
    return [f'{{dst}}/n{{i}}.txt' for i in range(5)]
src = make(d + '/src')
for p in src: open(p, 'w').write(''.join(f'k{{k}} {{v}} v{{v}}\\n' for k in range(6) for v in [r.randint(1, 12)] if k == 0 or r.random() < 0.8))
open(d + '/ref.py', 'w').write({full!r})
def run(s, a, dst):
    if {kind!r} != 'all':
        shutil.rmtree(d + '/w', ignore_errors=True); shutil.copytree(d + '/src', d + '/w')
        a = [a[0]] + [x.replace('/src/', '/w/') for x in a[1:]]
    x = subprocess.run([sys.executable, s, *a], capture_output=True, text=True, timeout=8)
    after = [sorted(open(x).read().split('\\n')) for x in a[1:]] if {kind!r} == 'repair' else 0
    return (x.stdout, after) if x.returncode == 0 else None
A = [['5', '3', '3'], ['5', '2', '3'], ['5', '1', '1'], ['3', '2', '2'], ['4', '2', '2']] if {kind!r} == 'all' else [[f'k{{i}}', *r.sample(src, m)] for i in range(6) for m in (3, 5)]
for a in A:
    want, got = run(d + '/ref.py', a, 1), run({script!r}, a, 2)
    if want != got: sys.exit(1)
""")
b = SetBuilder(1970, '복제본 다섯 곳에서 몇 곳에 쓰고 몇 곳에서 읽을까',
               '같은 값을 다섯 곳에 둡니다. 그런데 다섯 곳 모두의 답을 기다리면 하나만 느려도 모두가 느려집니다. 몇 곳만 기다리고도 **방금 쓴 값을 꼭 읽을 수 있을까요?** 모든 경우를 돌려 보며 규칙을 찾아봅니다.',
               'linux', '시스템 설계', 252, 0, '🤝',
               [{"title": "Amazon Dynamo 논문 소개", "url": "https://www.allthingsdistributed.com/2007/10/amazons_dynamo.html"},
                {"title": "Python: itertools.combinations", "url": "https://docs.python.org/ko/3/library/itertools.html#itertools.combinations"}], 1970)
b.use_case = '"복제본이 있으니 안전하다" 를 넘어서, 몇 대가 죽어도 읽고 쓸 수 있는지와 낡은 값을 볼 수 있는지를 셈할 수 있어요.'
b.nt('먼저 온 답을 믿지 말고 새 답을 고르기',
     '`/srv/lab/n1.txt` ~ `n5.txt` 는 복제본 다섯 곳입니다. 줄마다 `열쇠 판 값` 이고, 값을 바꿀 때마다 판이 1 올라갑니다. 복제본 몇 곳은 최근 쓰기를 놓쳤습니다.\n\n'
     '`/srv/lab/read.py` 는 여러 곳의 답을 받아 놓고 **처음 온 답**을 씁니다. 판이 가장 큰 답을 고르게 고치세요. 그다음 `cart` 를 `n1 n2 n4` 에서 읽을 때와 `n1 n4` 에서 읽을 때의 답을 견줘 보세요.',
     '`max([(6, "a"), (7, "b")])` 는 `(7, "b")` 입니다.',
     '\n\n# 세 곳에서 읽으면 7판, n1 과 n4 만 읽으면 둘 다 놓친 곳이라 6판이 나온다.\n# 고르는 방법이 옳아도, 물어본 곳에 새 값이 하나도 없으면 알 길이 없다. 몇 곳에 물어야 안전할까? 다음 문제에서 센다\n',
     setup(*NODES), [grade('/srv/lab/read.py', READ, '여러 답 가운데 판이 가장 큰 값을 고른다', 'read')])
b.nt('모든 경우를 돌려 규칙 찾기',
     '복제본 N 곳 가운데 W 곳이 "썼습니다" 라고 답하면 쓰기를 성공으로 치고, R 곳의 답을 받아 읽습니다. `/srv/lab/all.py` 는 쓴 곳과 읽은 곳의 **모든 조합**을 돌려 낡은 값을 읽는 경우를 셉니다.\n\n'
     '세는 줄을 채운 뒤 아래 네 가지를 돌려 보세요. 낡은 값이 **한 번도 나오지 않는** 것은 어떤 때인가요?\n\n```\npython3 /srv/lab/all.py 5 3 3\npython3 /srv/lab/all.py 5 2 3\npython3 /srv/lab/all.py 5 4 2\npython3 /srv/lab/all.py 5 1 1\n```',
     '두 집합에 함께 든 것은 `set(wrote) & set(read)` 입니다.',
     '\n\n# 0 이 나오는 것은 3+3 과 4+2 다. 둘 다 5 보다 크다. 2+3 은 딱 5 라서 안 겹치는 경우가 10가지 있다.\n# W + R > N 이면 쓴 곳과 읽은 곳이 반드시 한 곳은 겹친다. 다섯 자리에 여섯 명을 앉히면 누군가는 겹쳐 앉는 것과 같다\n',
     setup(*NODES), [grade('/srv/lab/all.py', ALL, '겹치지 않는 경우의 수를 바르게 센다', 'all')])
b.nt('읽는 김에 뒤처진 곳 고치기',
     '`n1` 과 `n4` 의 `cart` 는 6판에 머물러 있습니다. 아무도 다시 쓰지 않으면 영영 낡은 채입니다. 그런데 읽을 때 우리는 이미 여러 곳의 판을 견줘 봅니다.\n\n'
     '`/srv/lab/repair.py` 가 읽으면서 뒤처진 복제본에 새 값을 적어 주도록 고치세요. `cart` 와 `theme`(한 곳에는 아예 없음)을 다섯 곳에서 읽어 보고, 한 번 더 읽어 고칠 곳이 0 이 되는지 보세요.',
     '`d.get(key, (0, ""))[0]` 은 이 복제본이 가진 판입니다. 없으면 0 입니다.',
     '\n\n# 처음에는 cart 2곳, theme 3곳을 고치고 두 번째에는 0곳이다.\n# 읽히지 않는 열쇠는 이 방법으로 고쳐지지 않는다. 그래서 실제 저장소는 뒤에서 모든 열쇠를 천천히 견주는 일도 함께 한다\n',
     setup(*NODES), [grade('/srv/lab/repair.py', REPAIR, '뒤처진 복제본만 새 값으로 고친다', 'repair')])
b.fill('몇 대가 죽어도 될까',
       '복제본 5곳이 있고 죽은 복제본은 답하지 않습니다. 먼저 W=3, R=3 일 때, 그다음 W=5, R=1 일 때를 셈하세요.',
       '쓰기는 3곳의 답이 필요합니다. 5곳 가운데 몇 곳이 없어도 3곳이 남나요? 둘째와 셋째 칸은 W=5, R=1 일 때입니다.',
       '{0} 까지 죽어도 읽고 쓸 수 있다. W=5, R=1 로 바꾸면 읽기는 빠르지만 {1}만 죽어도 {2}', ['2곳', '3곳', '한 곳', '쓰기를 할 수 없다', '읽기를 할 수 없다'], [0, 2, 3],
       'W=5, R=1 도 5 + 1 > 5 이니 낡은 값은 없습니다. 읽기는 한 곳만 물으면 되어 아주 빠릅니다. 대신 쓰기는 다섯 곳이 **모두** 살아 있어야 합니다. 한 달에 한 번 바꾸고 1초에 만 번 읽는 설정이라면 고를 만합니다. W 와 R 은 "무엇을 더 자주 하고, 무엇이 멈추면 더 곤란한가" 로 정합니다.')
b.choice('다섯 곳에서 여섯 곳으로',
         '복제본 5곳에 W=3, R=3 으로 잘 쓰고 있습니다. 더 튼튼하게 하려고 복제본을 **6곳**으로 늘리고 W 와 R 은 그대로 두었습니다. 무슨 일이 생길까요?',
         'W + R 과 N 을 다시 견줘 보세요.',
         ['세 곳까지 죽어도 읽고 쓸 수 있고, 새 값도 언제나 읽는다. 순수하게 더 튼튼해진 것이다', '여섯 곳 모두가 답해야 해서 읽기와 쓰기가 느려진다', '3 + 3 이 6 보다 크지 않아, 방금 쓴 값을 못 읽는 경우가 생긴다', '아무것도 달라지지 않고 디스크만 더 쓴다'], 2,
         '쓴 곳이 1·2·3번, 읽은 곳이 4·5·6번이면 하나도 겹치지 않습니다. 6곳에서 다시 겹치게 하려면 W=4, R=3 처럼 합이 7 이 되어야 합니다. 그러면 쓰기는 2곳까지만 죽어도 되니 **5곳일 때보다 튼튼해지지 않습니다**. 그래서 이런 저장소의 복제본은 보통 3, 5 같은 홀수입니다.\n\n'
         '- 세 곳이 죽어도 읽고 쓸 수 있다는 말은 맞습니다. 그 대신 약속(새 값 읽기)을 잃었습니다. 낡은 값이 괜찮은 데이터라면 나쁘지 않은 거래입니다.')
N = ' '.join(f'n{i}.txt' for i in range(1, 6))
skel(b, {1: dict(file='/srv/lab/read.py', code=READ, runs=['cd /srv/lab; python3 read.py cart n1.txt n2.txt n4.txt', 'cd /srv/lab; python3 read.py cart n1.txt n4.txt']),
         2: dict(file='/srv/lab/all.py', code=ALL, runs=['cd /srv/lab; for a in "5 3 3" "5 2 3" "5 4 2" "5 1 1"; do python3 all.py $a; done']),
         3: dict(file='/srv/lab/repair.py', code=REPAIR, runs=[f'cd /srv/lab; for k in cart theme cart theme; do python3 repair.py $k n?.txt; done'])})
if __name__ == '__main__':
    preview(b)
