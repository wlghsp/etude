import sys, os, random; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from design_kit import *
from skel_sol import skel
# 세트 1968: 시스템 설계 단원 251(저장소 고르기) 실습 2. 파일이 여러 개가 된 덧붙이는 저장소. docs/specs/spec_system_design_category.md "단원 추가 3".
# 겹침: 1722(제품의 컴팩션 전략 읽기)·1334(블룸 필터 이론 퀴즈). 여기서는 찾기·건너뛰기·합치기를 직접 채운다.
rnd = random.Random(1968)
def tables(n=8, keys=3000, per=600):
    out = []
    for t in range(n):
        ks = sorted(rnd.sample(range(keys), per))
        out.append(''.join(f'k{k:05d} {"-" if rnd.random() < 0.05 else rnd.randint(100, 999)}\n' for k in ks))
    return out
T = tables()
def fix(t, k, v):   # 문제에 나오는 열쇠를 정해 둔다. v=None 이면 뺀다
    L = [x for x in T[t].splitlines(True) if not x.startswith(k + ' ')]
    if v: L.append(f'{k} {v}\n')
    T[t] = ''.join(sorted(L))
for t in range(8):
    for k in ('k00042', 'k00077', 'k01500'): fix(t, k, None)
fix(1, 'k00042', '111'); fix(5, 'k00042', '555'); fix(2, 'k00077', '222'); fix(6, 'k00077', '-')
FIND = '''
# 사용: python3 /srv/lab/find.py 열쇠 파일...      파일은 오래된 것부터 준다. 값이 - 이면 지웠다는 표시다
import sys
key, files = sys.argv[1], sys.argv[2:]
opened, value = 0, None
#[ 새 파일부터 보도록 files 를 뒤집는다. reversed() 를 쓴다
#> 같은 열쇠가 여러 파일에 있으면 새 파일의 것이 맞다
#| order = files
order = reversed(files)
#]
for path in order:
    opened += 1
    table = dict(line.split() for line in open(path))
    if key in table:
        value = table[key]
        #[ 찾았으면 더 오래된 파일은 볼 까닭이 없다. 반복을 멈춘다
        #> 지웠다는 표시(-)를 만났을 때도 멈춰야 한다. 더 내려가면 지우기 전의 값이 되살아난다
        #| pass
        break
        #]
print(f'{key} = {"없음" if value in (None, "-") else value}  (연 파일 {opened}개)')
'''
BLOOM = '''
# 사용: python3 /srv/lab/bloom.py 물을열쇠목록 파일...
import sys, zlib
BITS = 8000                        # 파일마다 8,000칸(1KB)
def spots(key):                    # 열쇠 하나가 칠하는 칸 네 개
    return [zlib.crc32(f'{i}{key}'.encode()) % BITS for i in range(4)]
tables = []
for path in sys.argv[2:]:
    keys, marks = {line.split()[0] for line in open(path)}, set()
    for key in keys:
        marks.update(spots(key))   # 칠한다
    tables.append((keys, marks))
opened = wasted = found = 0
for key in open(sys.argv[1]).read().split():
    for keys, marks in tables:
        #[ spots(key) 의 네 칸이 모두 marks 에 칠해져 있을 때만 maybe 가 True 가 되게 한다. all() 을 쓴다
        #> 한 칸이라도 비어 있으면 이 열쇠를 넣은 적이 없다. 그 파일은 열지 않아도 된다
        #| maybe = True
        maybe = all(s in marks for s in spots(key))
        #]
        if not maybe:
            continue
        opened += 1
        if key in keys: found += 1
        else: wasted += 1
print(f'연 파일 {opened}번 (찾음 {found}, 헛걸음 {wasted})')
'''
MERGE = '''
# 사용: python3 /srv/lab/merge.py 새파일 파일...      정렬된 파일들을 한 번에 훑어 합친다. 파일은 오래된 것부터 준다
import sys, heapq
def rows(path, age):               # (열쇠, -새로운 정도, 값). 같은 열쇠면 새 파일의 줄이 먼저 나온다
    for line in open(path):
        key, value = line.split()
        yield key, -age, value
streams = [rows(p, age) for age, p in enumerate(sys.argv[2:])]
last, kept, total = None, 0, 0
with open(sys.argv[1], 'w') as out:
    for key, _, value in heapq.merge(*streams):   # 모든 파일에서 가장 작은 열쇠부터 하나씩 꺼낸다
        total += 1
        #[ 바로 앞에서 다룬 열쇠(last)와 같으면 더 오래된 값이니 continue 로 건너뛴다
        #> 정렬되어 있으니 같은 열쇠는 붙어서 나온다. 바로 앞 하나만 기억하면 된다
        if key == last:
            continue
        #]
        last = key
        if value == '-':           # 모든 파일을 합치는 중이라 지운 표시도 버린다
            continue
        out.write(f'{key} {value}\\n'); kept += 1
print(f'{total}줄 -> {kept}줄')
'''
FILES = [(f'/srv/lab/t{i + 1}.txt', t) for i, t in enumerate(T)]
def grade(script, ref, label, bloom=False, merge=False):
    from skel_sol import _parse
    full = '\n'.join(_parse(ref)[1])
    return py(label, f"""
import random, subprocess, sys, tempfile
r = random.Random(); d = tempfile.mkdtemp(); P = []
top, per = (3000, 700) if {bloom} else (300, 120)
for t in range(5):
    p = f'{{d}}/t{{t}}'; P.append(p)
    ks = sorted(r.sample(range(top), per))
    open(p, 'w').write(''.join(f'k{{k:05d}} {{"-" if r.random() < 0.3 else r.randint(100, 999)}}\\n' for k in ks))
open(d + '/q', 'w').write('\\n'.join(f'k{{r.randint(0, 9000):05d}}' for _ in range(900)))
open(d + '/ref.py', 'w').write({full!r})
A = [[d + '/q', *P]] if {bloom} else [[d + '/out', *P]] if {merge} else [[f'k{{k:05d}}', *P] for k in r.sample(range(300), 25)]
def run(s, a):
    x = subprocess.run([sys.executable, s, *a], capture_output=True, text=True, timeout=8)
    return (x.stdout, open(a[0]).read() if {merge} else '') if x.returncode == 0 else None
for a in A:
    want, got = run(d + '/ref.py', a), run({script!r}, a)
    if got is None or want != got: sys.exit(1)
""")
b = SetBuilder(1968, '파일이 여덟 개가 된 저장소 실습: 새것부터 찾기, 없는 파일은 열지 않기, 한 번에 훑어 합치기',
               '덧붙이는 저장소는 시간이 지나면 정렬된 파일 여러 개가 됩니다. 읽기를 빠르게 하는 세 가지 장치를 한 줄씩 채워 넣고, 여는 파일의 수가 어떻게 줄어드는지 봅니다.',
               'linux', '시스템 설계', 251, 0, '🗄️',
               [{"title": "RocksDB Wiki: Bloom Filter", "url": "https://github.com/facebook/rocksdb/wiki/RocksDB-Bloom-Filter"},
                {"title": "Python: heapq.merge", "url": "https://docs.python.org/ko/3/library/heapq.html#heapq.merge"}], 1968)
b.use_case = '저장소의 설정에서 블룸 필터나 합치기(컴팩션)를 만났을 때, 켜면 무엇이 좋아지고 무엇을 내주는지 알 수 있어요.'
b.nt('새 파일부터, 찾으면 멈추기',
     '`/srv/lab/t1.txt`(가장 오래됨)부터 `t8.txt`(가장 새것)까지 여덟 파일이 있습니다. 줄마다 `열쇠 값` 이고, 값이 `-` 이면 **지웠다**는 표시입니다. 같은 열쇠가 여러 파일에 있으면 새 파일의 것이 맞습니다.\n\n'
     '`/srv/lab/find.py` 는 지금 여덟 파일을 모두 엽니다. 새 파일부터 보고, 찾으면 멈추게 고치세요. `k00042`, `k00077`(지운 열쇠), `k01500`(한 번도 없던 열쇠)을 찾아 연 파일의 수를 견줘 보세요.',
     '`-` 를 만났을 때도 "찾은 것" 입니다. 지웠다는 답을 찾았으니까요.',
     '\n\n# k00042 는 t6 에 있어 세 개, k00077 은 t7 에서 지웠다는 표시를 만나 두 개만 열고 끝났다. 없던 열쇠는 여덟 개를 모두 열었다.\n# 없는 것을 찾는 값이 가장 비싸다. 다음 문제에서 줄인다\n',
     setup(*FILES), [grade('/srv/lab/find.py', FIND, '다른 파일들에서도 바른 값을 가장 적게 열고 찾는다')])
b.nt('없는 파일은 열지 않기',
     '`/srv/lab/ask.txt` 의 열쇠 500개를 여덟 파일에서 찾습니다. 지금 `/srv/lab/bloom.py` 는 4,000번 파일을 여는데, 대부분은 열어 봐야 없습니다.\n\n'
     '파일마다 8,000칸짜리 표를 메모리에 두고, 파일을 만들 때 열쇠마다 정해진 **네 칸**을 칠해 두었습니다. 네 칸이 모두 칠해진 파일만 열도록 고치세요. **찾은 수가 그대로인지**도 확인하세요.',
     '`spots(key)` 가 네 칸의 번호를 줍니다. `all(... for s in spots(key))` 는 모두 참일 때만 참입니다.',
     '\n\n# 4,000번이 300번 아래로 줄고, 찾은 수는 그대로다. 칠해지지 않은 칸이 하나라도 있으면 정말로 없기 때문에 놓치는 일이 없다.\n# 헛걸음이 조금 남는 것은 다른 열쇠들이 우연히 네 칸을 모두 칠한 경우다. 칸을 늘리면 헛걸음이 줄고 메모리가 는다.\n# 파일 하나에 1KB 로 디스크를 수천 번 덜 읽는다. 하지만 "k00100 부터 k00200 까지" 같은 범위 질문에는 도움이 안 된다\n',
     setup(*FILES, ('/srv/lab/ask.txt', '\n'.join(f'k{rnd.randint(0, 9000):05d}' for _ in range(500)) + '\n')), [grade('/srv/lab/bloom.py', BLOOM, '다른 파일들에서도 꼭 필요한 것만 연다', bloom=True)])
b.nt('한 번에 훑어 합치기',
     '파일 여덟 개를 하나로 합치면 찾을 때 하나만 열면 됩니다. 파일이 메모리보다 커도 되도록, `/srv/lab/merge.py` 는 여덟 파일을 **동시에 앞에서부터** 읽으며 가장 작은 열쇠를 하나씩 꺼냅니다.\n\n'
     '그런데 지금은 같은 열쇠의 옛 값까지 모두 적습니다. 열쇠마다 **가장 새로운 값 하나만** 남도록 고치고, 여덟 파일을 `/srv/lab/all.txt` 로 합쳐 보세요.',
     '같은 열쇠는 새 파일의 것이 먼저 나옵니다. 바로 앞에서 다룬 열쇠가 `last` 에 있습니다.',
     '\n\n# 4,800줄쯤이 2,400줄쯤으로 줄었다. 메모리에는 파일마다 한 줄씩만 들고 있었다. 정렬해 둔 덕이다.\n# 지운 열쇠도 last 에 적은 뒤 건너뛴다. 그러지 않으면 더 오래된 파일의 값이 되살아난다.\n# 합치는 동안에는 옛 파일과 새 파일이 함께 있어 디스크가 거의 두 배 필요하다\n',
     setup(*FILES), [grade('/srv/lab/merge.py', MERGE, '다른 파일들을 합쳐도 열쇠마다 새 값 하나만 남는다', merge=True)])
b.choice('합치기를 얼마나 자주 할까',
         '합치기를 아주 부지런히 하도록 설정을 바꾸자, 읽기는 조금 빨라졌는데 낮의 쓰기가 느려졌습니다. 이 서비스는 **쓰기가 읽기의 열 배**입니다. 어떻게 생각해야 할까요?',
         '합치기는 디스크를 읽고 다시 씁니다. 그 디스크를 누가 함께 쓰고 있나요?',
         ['합치기와 쓰기가 디스크를 나눠 쓴다. 덜 자주 합쳐 쓰기에 자리를 내주고, 늘어난 파일은 블룸 필터로 견딘다', '합치기를 아예 끈다. 쓰기가 많은 서비스에서는 블룸 필터만 있으면 파일이 수천 개가 되어도 읽기와 디스크에 아무 문제가 없다', '설정은 옳다. 파일이 하나뿐일 때가 언제나 가장 좋으니 쓰기가 느린 것은 받아들인다', '쓰기가 느려진 것은 합치기와 상관없다. 합치기는 메모리에서 하는 일이다'], 0,
         '합치기는 미뤄 둔 쓰기의 값을 치르는 일입니다. 부지런히 하면 읽기가 좋아지고 디스크를 더 씁니다. 게으르게 하면 거꾸로입니다. **읽기, 쓰기, 디스크 공간** 가운데 둘을 좋게 하면 하나가 나빠지니, 이 서비스에 흔한 쪽을 편들어 줍니다.\n\n'
         '- 아예 끄면 헌 값이 영영 쌓이고, 범위 질문은 블룸 필터의 도움을 받지 못해 파일 수천 개를 모두 봅니다.\n- 읽기가 대부분인 서비스라면 부지런한 합치기가 맞습니다.')
b.fill('제자리에서 고치는 저장소와 견주기',
       '앞의 실습에서 본 성질로 두 저장소를 견줘 빈칸을 채우세요.',
       '덧붙이는 저장소는 언제 부지런히 일하고 언제 여러 곳을 보나요?',
       '쓰기가 아주 많고 대부분 최근 것을 찾는다면 {0} 저장소가, 같은 줄을 자주 읽고 범위 질문과 트랜잭션이 많다면 {1} 저장소가 보통 유리하다. 어느 쪽이든 마지막에는 {2} 정한다.', ['덧붙이고 나중에 합치는', '제자리에서 고치는', '메모리에만 두는', '우리 질문을 넣고 재 본 숫자로', '이름이 더 알려진 것으로'], [0, 1, 3],
       '"보통" 이라는 말이 중요합니다. 메모리에 다 들어가는 크기에서는 차이가 거의 없고, 제품마다 부족한 쪽을 메우는 장치가 있습니다. 원리는 **무엇을 재 볼지** 알려 주고, 정하는 것은 잰 숫자입니다.')
F = ' '.join(p for p, _ in FILES)
skel(b, {1: dict(file='/srv/lab/find.py', code=FIND, runs=[f'cd /srv/lab; for k in k00042 k00077 k01500; do python3 find.py $k t?.txt; done']),
         2: dict(file='/srv/lab/bloom.py', code=BLOOM, runs=['cd /srv/lab; python3 bloom.py ask.txt t?.txt']),
         3: dict(file='/srv/lab/merge.py', code=MERGE, runs=['cd /srv/lab; python3 merge.py all.txt t?.txt'])})
if __name__ == '__main__':
    preview(b)
