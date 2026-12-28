import sys, os, random; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from design_kit import *
from skel_sol import skel
# 세트 1974: 시스템 설계 단원 254(흐르는 데이터 집계) 쉬운 첫 실습. 일어난 시각, 두 번 온 기록, 더할 수 없는 수, 상위 목록 합치기. docs/specs/spec_system_design_category.md "단원 추가 3".
# 겹침: 1699·1709(SQL 로 창 만들기), 908~911(하루 배치), 780 류 멱등. 여기서는 "더해도 되는 수인가" 와 늦게 도착한 기록의 자리.
rnd = random.Random(1974)
def events(n=600):
    out = []
    for i in range(n):
        at = rnd.randint(0, 299)                     # 0~299분에 일어남
        late = rnd.choice([0] * 12 + [1, 2, 3, 40, 90])
        out.append((at + late, i, at, f'u{rnd.randint(1, 90)}'))
    out += [(a + 1, i, at, u) for a, i, at, u in rnd.sample(out, 40)]   # 다시 보낸 것
    out.sort()
    hm = lambda m: f'{9 + m // 60:02d}:{m % 60:02d}'
    return ''.join(f'{hm(a)} e{i:04d} {hm(at)} {u}\n' for a, i, at, u in out)
EV = events()
HOUR = '''
# 사용: python3 /srv/lab/hour.py 기록      줄마다 "도착시각 번호 일어난시각 사용자"
import sys
from collections import Counter
count, seen = Counter(), set()
for line in open(sys.argv[1]):
    arrived, event, happened, user = line.split()
    #[ 이미 본 번호(event)면 continue 로 건너뛰고, 아니면 seen 에 넣는다
    #> 답을 못 받은 앱이 같은 기록을 다시 보냈다. 번호가 같으면 한 번만 센다
    #| pass
    if event in seen:
        continue
    seen.add(event)
    #]
    #[ 도착한 시각 arrived 가 아니라 일어난 시각 happened 의 시(앞 두 글자)로 hour 를 정한다
    #> 지하철에서 10시에 누른 것은 11시에 도착해도 10시의 일이다
    #| hour = arrived[:2]
    hour = happened[:2]
    #]
    count[hour] += 1
for hour in sorted(count):
    print(f'{hour}시 {count[hour]}건')
print('합계', sum(count.values()))
'''
UNIQ = '''
# 사용: python3 /srv/lab/people.py 서버1 서버2 ...      파일마다 방문한 사용자가 한 줄에 하나씩
import sys
parts = [set(open(p).read().split()) for p in sys.argv[1:]]
for path, users in zip(sys.argv[1:], parts):
    print(f'{path.split("/")[-1]}: {len(users)}명')
#[ 서버마다의 수를 더하지 말고, 집합을 모두 합친 뒤(set().union(*parts)) 센 수를 total 에 넣는다
#> 두 서버에 모두 들른 사람은 합집합에서 한 번만 남는다
#| total = sum(len(users) for users in parts)
total = len(set().union(*parts))
#]
print(f'모두 {total}명')
'''
TOP = '''
# 사용: python3 /srv/lab/top.py 보낼개수 서버1 서버2 ...      파일은 "상품 판매수". 서버마다 상위 몇 개만 보내 합친다
import sys
from collections import Counter
k, paths = int(sys.argv[1]), sys.argv[2:]
merged = Counter()
for path in paths:
    counts = Counter({name: int(n) for name, n in map(str.split, open(path))})
    #[ 이 서버의 상위 k 개(counts.most_common(k))를 하나씩 merged 에 더한다
    #> most_common 은 (이름, 수) 짝을 큰 것부터 준다. 같은 상품이 여러 서버에 있으면 더해진다
    #| pass
    for name, n in counts.most_common(k):
        merged[name] += n
    #]
for name, n in merged.most_common(3):
    print(name, n)
'''
A = [set(f'u{i}' for i in rnd.sample(range(1, 400), 180)) for _ in range(3)]
SRV = [dict(camera=500, tv=480, phone=470, laptop=300, mouse=40), dict(tablet=520, watch=490, phone=460, laptop=280, camera=30), dict(speaker=510, desk=495, phone=455, laptop=310, tablet=20)]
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
b = SetBuilder(1974, '흘러오는 기록 세기: 늦게 온 기록의 자리, 더하면 틀리는 수, 상위 목록 합치기',
               '기록이 끊임없이 흘러옵니다. 세기만 하면 될 것 같은데 **늦게 오고, 두 번 오고, 여러 서버에 나뉘어** 옵니다. 숫자가 어떻게 틀어지는지 먼저 보고, 한 줄씩 고칩니다.',
               'linux', '시스템 설계', 254, 0, '🌊',
               [{"title": "Apache Flink: Timely Stream Processing", "url": "https://nightlies.apache.org/flink/flink-docs-stable/docs/concepts/time/"},
                {"title": "Python: collections.Counter", "url": "https://docs.python.org/ko/3/library/collections.html#collections.Counter"}], 1974)
b.use_case = '대시보드의 숫자가 왜 어제와 다른지, 서버마다의 수를 더해도 되는지 바로 짚을 수 있어요.'
b.nt('10시의 일은 10시에',
     '`/srv/lab/events.txt` 는 앱이 보낸 기록입니다. 지하철처럼 끊긴 곳에서 누른 것은 한참 뒤에 도착하고, 답을 못 받은 앱은 같은 기록을 한 번 더 보냅니다.\n\n```\n도착시각 번호  일어난시각 사용자\n11:12    e0231 09:42     u17\n```\n\n'
     '`/srv/lab/hour.py` 는 시간마다 몇 건인지 세는데, 지금은 **도착한 시각**으로 세고 **두 번 온 것도 두 번** 셉니다. 둘을 고치고, 고치기 전과 뒤에 13시 뒤의 숫자가 어떻게 달라지는지 보세요.',
     '번호 `event` 가 이미 `seen` 에 있으면 건너뜁니다. 시각은 `09:42` 의 앞 두 글자가 시입니다.',
     '\n\n# 고치기 전에는 640건이었고 일이 일어나지도 않은 14시와 15시에도 건수가 있었다. 고친 뒤에는 600건이고 9시부터 13시까지만 있다.\n# 대신 새 고민이 생긴다. 11시 12분에 "9시" 의 수가 바뀌었다. 9시의 수는 언제 확정할까? 이 단원의 다음 세트에서 다룬다\n',
     setup(('/srv/lab/events.txt', EV)), [grade('/srv/lab/hour.py', HOUR, '다른 기록도 일어난 시각으로 한 번씩만 센다', '''
rows = []
for i in range(300):
    m = r.randint(0, 500); l = m + r.choice((0, 0, 1, 70))
    rows.append(f'{8 + l // 60:02d}:{l % 60:02d} e{i} {8 + m // 60:02d}:{m % 60:02d} u{r.randint(1, 9)}\\n')
for x in r.sample(rows, 50):
    h, m = map(int, x[:5].split(':')); m += h * 60 + 2; rows.append(f'{m // 60:02d}:{m % 60:02d}' + x[5:])
A = [[f('e', rows)]]''')])
b.nt('더하면 안 되는 수',
     '오늘 방문한 **사람 수**를 서버 세 대가 저마다 셌습니다. `/srv/lab/s1.txt`, `s2.txt`, `s3.txt` 에는 서버마다 들른 사용자가 한 줄에 하나씩 있습니다.\n\n'
     '`/srv/lab/people.py` 는 세 수를 더해 540명이라고 합니다. 그런데 회원은 모두 399명뿐입니다. 맞게 세도록 고치세요.',
     '한 사람이 서버 세 곳에 모두 들렀다면 몇 번 세어야 할까요?',
     '\n\n# 요청 수는 더해도 되지만 사람 수는 더하면 안 된다. 월요일의 사람 수와 화요일의 사람 수도 마찬가지다.\n# 맞게 세려면 수가 아니라 "누구인지" 를 넘겨야 해서 데이터가 커진다. 조금 틀려도 되면 합칠 수 있는 작은 요약(HyperLogLog)을 넘긴다\n',
     setup(*[(f'/srv/lab/s{i + 1}.txt', '\n'.join(sorted(x)) + '\n') for i, x in enumerate(A)]),
     [grade('/srv/lab/people.py', UNIQ, '다른 방문 기록에서도 한 사람을 한 번만 센다', "A = [[f(f's{i}', [f'u{r.randint(1, 60)}\\n' for _ in range(50)]) for i in range(3)]]")])
b.nt('어느 서버에서도 1등이 아니었는데',
     '서버 세 대가 상품별 판매 수를 세고, 저마다 **상위 k 개만** 보내 전체 1, 2, 3등을 정합니다. 파일은 `/srv/lab/a.txt`, `b.txt`, `c.txt` 입니다.\n\n'
     '`/srv/lab/top.py` 의 합치는 줄을 채우고, 먼저 `k = 2` 로 돌린 뒤 `k = 5`(모두 보냄)로 돌려 보세요. `phone` 은 어디에 있었나요?',
     '`counts.most_common(k)` 를 하나씩 돌며 `merged[name] += n` 을 합니다.',
     '\n\n# k=2 에서는 tablet 이 1등이지만, 모두 보내면 phone 이 1385 로 압도적인 1등이다. phone 은 모든 서버에서 3등이라 한 번도 보내지지 않았다.\n# 넉넉히 보내면(예: 3등을 알고 싶을 때 서버마다 100개) 틀릴 일이 크게 줄지만 없어지지는 않는다.\n# 같은 상품이 늘 같은 서버로 가게 나누고, 알고 싶은 순위만큼(3등까지면 3개) 보내면 언제나 맞다\n',
     setup(*[(f'/srv/lab/{n}.txt', ''.join(f'{k} {v}\n' for k, v in s.items())) for n, s in zip('abc', SRV)]),
     [grade('/srv/lab/top.py', TOP, '다른 판매 수도 서버마다 상위 k 개만 더한다', '''
A = []
for k in ('1', '2', '4', '9'):
    fs = [f(f's{k}{i}', [f'p{j} {n}\\n' for j, n in enumerate(r.sample(range(1, 9999), 8))]) for i in range(3)]
    A.append([k, *fs])''')])
b.fill('더해도 되는 수, 안 되는 수',
       '1분마다 구해 둔 값으로 **1시간의 값**을 만들려고 합니다. 저마다 어떻게 해야 할까요?',
       '평균은 두 가지를 함께 남겨 두면 합칠 수 있습니다.',
       '요청 수는 {0}, 가장 큰 응답 시간은 {1}, 평균 응답 시간은 {2}. 1분마다의 p99 는 어떻게 해도 정확한 1시간의 p99 가 되지 않는다.', ['60개를 더한다', '60개 가운데 가장 큰 것을 고른다', '합과 건수를 따로 더한 뒤 나눈다', '60개를 더해 60으로 나눈다', '가장 마지막 것을 쓴다'], [0, 1, 2],
       '1분마다의 평균을 다시 평균 내면, 한가한 1분과 바쁜 1분을 똑같이 칩니다. 합과 건수를 남기면 맞습니다. p99 는 구간별 건수로 남겨 두면 비슷하게 합칠 수 있습니다. 집계표를 설계할 때는 "**이 값들을 나중에 합칠 수 있나?**" 를 먼저 묻습니다.')
b.choice('어제의 숫자가 오늘 바뀌었다',
         '어제의 방문 수가 어제 밤에는 10,000 이었는데 오늘 아침에 보니 10,120 입니다. 팀장이 "숫자가 왜 바뀌나요? 믿을 수가 없네요" 라고 합니다. 늦게 온 기록 때문이라는 것은 확인했습니다. 가장 좋은 대응은 무엇일까요?',
         '숫자가 바뀌는 것이 잘못인가요, 바뀔 수 있다는 것을 몰랐던 것이 잘못인가요?',
         ['늦게 온 기록은 오늘의 방문으로 센다. 그러면 지나간 날의 숫자는 절대 바뀌지 않는다', '늦게 온 기록을 버린다. 한 번 보여 준 숫자는 바뀌지 않아야 믿을 수 있다', '어제의 숫자에 늘 1.2% 를 더해 미리 맞춰 둔다. 해 보니 늦는 양이 날마다 비슷했으니 거의 정확하고, 아침에 바뀌지도 않는다', '확정되는 시각을 정해 화면에 적는다. 그 전에는 "집계 중" 으로 보이고, 그 뒤에 온 것은 따로 센다'], 3,
         '숫자가 언제까지 바뀔 수 있는지를 **약속으로 보여 주는 것**입니다. "다음 날 낮 12시에 확정" 이라고 적고, 그 뒤에 온 기록은 버리지 말고 몇 건인지 따로 세어 둡니다. 그 수가 늘면 확정 시각을 다시 정합니다.\n\n'
         '- 오늘의 방문으로 세면 어제도 오늘도 틀립니다. 도착한 양을 재는 것이 목적(서버 부하)이라면 맞습니다.\n- 1.2% 를 더하는 것은 어림입니다. 지하철 파업이 있던 날에는 크게 틀립니다. "예상" 이라고 적는다면 쓸 수 있습니다.')
skel(b, {1: dict(file='/srv/lab/hour.py', code=HOUR, runs=['python3 /srv/lab/hour.py /srv/lab/events.txt']),
         2: dict(file='/srv/lab/people.py', code=UNIQ, runs=['cd /srv/lab; python3 people.py s1.txt s2.txt s3.txt']),
         3: dict(file='/srv/lab/top.py', code=TOP, runs=['cd /srv/lab; python3 top.py 2 a.txt b.txt c.txt', 'cd /srv/lab; python3 top.py 5 a.txt b.txt c.txt'])})
if __name__ == '__main__':
    preview(b)
