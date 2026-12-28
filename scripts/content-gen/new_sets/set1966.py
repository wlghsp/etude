import sys, os, random; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from design_kit import *
from skel_sol import skel
# 세트 1966: 시스템 설계 단원 251(저장소 고르기) 쉬운 첫 실습. 덧붙이기만 하는 저장소를 세 조각으로 만들어 본다. docs/specs/spec_system_design_category.md "단원 추가 3".
# 겹침: 제품 조작(NoSQL·시계열 분야 1697·1707·1722)은 하지 않는다. 여기서는 "왜 쓰기가 빠르고 읽기가 비싼가" 의 원리만.
rnd = random.Random(1966)
def log(n=20000, keys=200):
    v, out = {}, []
    for i in range(n):
        k = f'user{rnd.randint(1, keys):03d}'
        if rnd.random() < 0.02: out.append(f'DEL {k}\n'); v.pop(k, None)
        else: v[k] = rnd.randint(1000, 9999); out.append(f'SET {k} {v[k]}\n')
    out += ['SET user007 1111\n', 'SET user042 4242\n', 'DEL user007\n']
    v['user042'] = 4242; v.pop('user007', None)
    return ''.join(out), v
LOG, LIVE = log()
GET = '''
# 사용: python3 /srv/lab/get.py 기록파일 열쇠
import sys
path, key = sys.argv[1:3]
value = '없음'
read = 0
for line in open(path):
    read += 1
    part = line.split()             # ['SET', 'user042', '4242'] 또는 ['DEL', 'user042']
    if part[1] != key:
        continue
    #[ SET 이면 value 를 part[2] 로 바꾸고, DEL 이면 value 를 '없음' 으로 되돌린다. 멈추지 말고 끝까지 읽는다
    #> 같은 열쇠가 여러 번 나오면 가장 나중 줄이 맞다. 지운 것도 한 줄로 적혀 있다
    #| value = part[-1]; break
    if part[0] == 'SET':
        value = part[2]
    else:
        value = '없음'
    #]
print(f'{key} = {value}  (읽은 줄 {read})')
'''
IDX = '''
# 사용: python3 /srv/lab/index.py 기록파일 열쇠...
import sys
path, keys = sys.argv[1], sys.argv[2:]
index = {}                          # 열쇠 -> 그 열쇠의 마지막 줄이 시작하는 자리(바이트)
with open(path, 'rb') as f:
    while True:
        at = f.tell()               # 지금 줄이 시작하는 자리
        line = f.readline()
        if not line:
            break
        key = line.split()[1].decode()
        #[ index 에 이 열쇠의 자리 at 을 적는다. 이미 있으면 덮어쓴다
        #> 나중 줄의 자리로 덮어쓰므로 index 에는 언제나 마지막 줄의 자리만 남는다
        index[key] = at
        #]
    #| 
    read = 0
    for key in keys:
        #[ f.seek() 으로 이 열쇠의 자리로 바로 간다
        #> 파일이 아무리 길어도 찾을 때마다 한 줄만 읽는다
        #| f.seek(0)
        f.seek(index[key])
        #]
        part = f.readline().decode().split()
        read += 1
        print(f'{key} = {part[2] if part[0] == "SET" else "없음"}')
print(f'기억한 열쇠 {len(index)}개, 찾을 때 읽은 줄 {read}')
'''.replace('    #| \n', '')
COMPACT = '''
# 사용: python3 /srv/lab/compact.py 기록파일 새파일
import sys
last = {}                           # 열쇠 -> 그 열쇠의 마지막 줄
count = 0
for line in open(sys.argv[1]):
    count += 1
    last[line.split()[1]] = line
with open(sys.argv[2], 'w') as out:
    for key in sorted(last):
        #[ 마지막 줄이 DEL 인 열쇠는 건너뛴다. startswith() 로 확인한다
        #> 앞의 기록을 모두 합쳤으니 지웠다는 표시까지 버려도 되살아날 값이 없다
        if last[key].startswith('DEL'):
            continue
        #]
        out.write(last[key])
kept = sum(1 for _ in open(sys.argv[2]))
print(f'{count}줄 -> {kept}줄')
'''
GEN = '''
rows = []
for i in range(400):
    k = f'k{r.randint(1, 30)}'
    rows.append(f'DEL {k}\\n' if r.random() < 0.2 else f'SET {k} {r.randint(1, 999)}\\n')
'''
def grade(script, ref, label, args):
    from skel_sol import _parse
    full = '\n'.join(_parse(ref)[1])
    return py(label, f"""
import random, subprocess, sys, tempfile
r = random.Random(){GEN}
d = tempfile.mkdtemp(); p = d + '/log'
rows += ['SET k77 5\\n', 'SET k78 6\\n', 'DEL k77\\n', 'SET k78 8\\n']
r.shuffle(rows); rows += ['SET k1 9\\n', 'DEL k2\\n']
open(p, 'w').write(''.join(rows)); open(d + '/ref.py', 'w').write({full!r})
def run(s, a):
    x = subprocess.run([sys.executable, s, p, *a], capture_output=True, text=True, timeout=8)
    out = d + '/out'
    return (x.stdout, open(out).read() if out in a else '') if x.returncode == 0 else None
for a in {args}:
    a = [t.replace('OUT', d + '/out') for t in a]
    want = run(d + '/ref.py', a); got = run({script!r}, a)
    if got is None or got != want: sys.exit(1)
""")

b = SetBuilder(1966, '덧붙이기만 하는 저장소 만들어 보기: 마지막 값 찾기, 자리 기억하기, 헌 줄 비우기',
               '많은 저장소가 값을 고치지 않고 **파일 끝에 덧붙입니다**. 왜 그럴까요? 그리고 그 값은 누가 치를까요? 짧은 파이썬 세 개를 고쳐 가며 저장소의 속을 만들어 봅니다.',
               'linux', '시스템 설계', 251, 0, '📼',
               [{"title": "Bitcask: A Log-Structured Hash Table (논문)", "url": "https://riak.com/assets/bitcask-intro.pdf"},
                {"title": "Python 자습서: 파일을 읽고 쓰기", "url": "https://docs.python.org/ko/3/tutorial/inputoutput.html#reading-and-writing-files"}], 1966)
b.use_case = '저장소를 고를 때 "쓰기가 빠르다" 는 말 뒤에 무엇이 비싸지는지 스스로 물을 수 있어요.'
b.nt('같은 열쇠가 여러 번 적혀 있다',
     '`/srv/lab/data.log` 는 고치는 일이 없는 저장소의 파일입니다. 값을 바꿀 때도, 지울 때도 **끝에 한 줄을 덧붙입니다**.\n\n```\nSET user042 3001\nSET user042 4242\nDEL user007\n```\n\n'
     '`/srv/lab/get.py` 는 열쇠 하나의 지금 값을 찾습니다. 그런데 처음 만난 줄에서 멈춰 **옛날 값**을 답합니다. 지금 값을 답하도록 고치세요. 지워진 열쇠는 `없음` 이어야 합니다.',
     '마지막에 나온 줄이 지금의 상태입니다. 그러려면 끝까지 읽어야 합니다.',
     '\n\n# user042 는 4242, user007 은 없음이다. 그런데 하나를 찾으려고 2만 줄을 모두 읽었다.\n# 쓰기는 끝에 한 줄이라 아주 싸고, 읽기가 그 값을 치르고 있다. 다음 문제에서 읽기를 고친다\n',
     setup(('/srv/lab/data.log', LOG)), [grade('/srv/lab/get.py', GET, '다른 기록에서도 지금 값을 답한다', "[['k77'], ['k78'], ['k1'], ['k2'], ['k5'], ['zz']]")])
b.nt('자리를 기억해 한 줄만 읽기',
     f'열쇠마다 **마지막 줄이 시작하는 자리**를 메모리에 기억해 두면, 찾을 때 그 자리로 바로 갈 수 있습니다. `/srv/lab/index.py` 를 고쳐 `user042`, `user007` 을 한 줄씩만 읽고 답하게 하세요.\n\n'
     '기억하는 것은 값이 아니라 자리입니다. 값 하나가 1MB 라도 기억하는 크기는 같습니다.',
     '`at` 은 지금 읽은 줄이 시작하는 자리입니다. `f.seek(자리)` 다음의 `readline()` 은 그 자리에서부터 읽습니다.',
     '\n\n# 두 개를 찾는 데 두 줄만 읽었다. 대신 열쇠마다 자리 하나를 메모리에 둔다. 열쇠가 메모리보다 많아지면 이 방법은 끝난다.\n# 서버가 다시 시작하면 메모리의 자리표가 사라져, 파일을 처음부터 읽어 다시 만들어야 한다\n',
     setup(('/srv/lab/data.log', LOG)), [grade('/srv/lab/index.py', IDX, '다른 기록에서도 자리로 바로 가 지금 값을 답한다', "[['k77', 'k78', 'k1', 'k2', 'k5']]")])
b.nt('헌 줄 비우기',
     f'덧붙이기만 하니 파일이 끝없이 자랍니다. 열쇠는 200개뿐인데 {len(LOG.splitlines()):,}줄이나 됩니다. `/srv/lab/compact.py` 는 열쇠마다 마지막 줄만 새 파일에 옮깁니다.\n\n'
     '그런데 지워진 열쇠의 `DEL` 줄까지 옮기고 있습니다. **지워진 열쇠는 새 파일에 남지 않게** 고친 뒤, `/srv/lab/data.log` 를 정리해 보세요.',
     '마지막 줄이 `DEL` 로 시작하면 쓰지 않고 다음 열쇠로 넘어갑니다.',
     '\n\n# 2만 줄이 200줄 아래로 줄었다. 살아 있는 값은 그대로다.\n# DEL 을 버려도 되는 것은 앞의 기록을 "모두" 합쳤을 때뿐이다. 파일이 여러 개인데 새 파일만 합치면서 DEL 을 버리면, 옛 파일에 남은 값이 되살아난다\n',
     setup(('/srv/lab/data.log', LOG)), [grade('/srv/lab/compact.py', COMPACT, '다른 기록에서도 살아 있는 값만 남긴다', "[['OUT']]")])
b.fill('비우는 일의 값',
       '1초에 1MB 씩 새로 쓰는 저장소가 있습니다. 헌 줄을 비우면서 같은 값을 평균 **9번** 다시 옮겨 적습니다. 디스크는 1초에 모두 얼마를 쓰고, 디스크가 1초에 100MB 를 쓸 수 있다면 새 쓰기는 얼마까지 받을 수 있을까요?',
       '새로 쓰는 1과 옮겨 적는 9를 더하면 앱이 쓴 양의 몇 배인가요?',
       '디스크는 1초에 1 + 9 = {0} 를 쓴다. 디스크의 한계가 100MB 이면 새 쓰기로 받을 수 있는 것은 그 {1}뿐이다. 비우기는 {2} 하지 않으면 헌 줄이 쌓인다.', ['10MB', '9MB', '10분의 1', '9분의 1', '쓰는 만큼 꾸준히', '한 달에 한 번'], [0, 2, 4],
       '앱이 쓴 1MB 때문에 디스크가 10MB 를 쓰는 것을 "쓰기가 열 배로 불었다" 고 합니다. 그래서 디스크가 100MB 를 쓸 수 있어도 새 쓰기는 1초에 10MB 까지입니다. 덧붙이는 저장소의 쓰기는 빠르지만 **공짜가 아니라 뒤로 미룬 것**입니다. 미룬 일이 밀리면 읽을 파일이 늘어 읽기부터 느려집니다.')
b.choice('덧붙이기가 빠른 까닭',
         '같은 디스크에서 "끝에 덧붙이기" 가 "제자리에서 고치기" 보다 1초에 훨씬 많은 쓰기를 받습니다. 가장 큰 까닭은 무엇일까요?',
         '흩어진 1,000곳을 고칠 때와 한곳에 이어서 1,000줄을 적을 때, 디스크는 저마다 몇 군데를 찾아가야 하나요?',
         ['덧붙이는 파일은 압축되어 있어 디스크에 적는 바이트 수가 언제나 훨씬 적기 때문이다', '덧붙이면 디스크에 쓰지 않고 메모리에만 두기 때문이다', '여러 쓰기를 모아 이어진 자리에 한 번에 적을 수 있어, 흩어진 자리를 찾아다니지 않기 때문이다', '제자리에서 고치면 그 값을 읽는 사람들이 고치는 일이 끝날 때까지 모두 멈춰 기다려야 하기 때문이다'], 2,
         '제자리에서 고치려면 고칠 곳이 들어 있는 블록을 찾아 읽고, 바꾸고, 그 자리에 다시 적습니다. 1,000건이 흩어져 있으면 1,000번입니다. 덧붙이기는 1,000건을 모아 **이어진 자리에 한 번** 적습니다. 회전하는 디스크는 물론이고 SSD 도 작은 쓰기 여러 번보다 큰 쓰기 한 번을 잘합니다.\n\n'
         '- 압축은 덤으로 할 수 있지만 두 방식 모두 가능합니다.\n- 메모리에만 두면 전원이 꺼질 때 사라집니다. 저장소는 "저장됨" 을 알리기 전에 디스크에 적습니다.\n- 읽는 사람을 멈추지 않고 고치는 방법도 많이 씁니다.')
skel(b, {1: dict(file='/srv/lab/get.py', code=GET, runs=['python3 /srv/lab/get.py /srv/lab/data.log user042', 'python3 /srv/lab/get.py /srv/lab/data.log user007']),
         2: dict(file='/srv/lab/index.py', code=IDX, runs=['python3 /srv/lab/index.py /srv/lab/data.log user042 user007']),
         3: dict(file='/srv/lab/compact.py', code=COMPACT, runs=['python3 /srv/lab/compact.py /srv/lab/data.log /srv/lab/new.log'])})
if __name__ == '__main__':
    preview(b)
