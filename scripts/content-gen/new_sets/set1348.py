import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from algo_fn import fn
# 세트 1348: 알고리즘 단원 200(배열·연결 리스트·해시 테이블의 속) 첫 실습 3개. 이론 1316 과 실습 1750 사이.
# 겹침: 1750:3 은 개방 주소법과 재해시, 1161:3·1305 는 큐를 도구로 쓰기. 여기는 원형 버퍼·동적 배열·체이닝의 속을 직접 만든다.
b = SetBuilder(1348, '자료구조 속 첫 실습: 원형 버퍼, 늘어나는 배열, 사슬로 잇는 해시',
               '파이썬이 대신 해 주던 일을 직접 만들어 봅니다. 크기가 정해진 배열로 최근 기록만 남기는 원형 버퍼, 꽉 찰 때마다 옮겨 담는 배열의 복사 횟수, 같은 칸에 온 이름을 목록으로 잇는 해시 테이블입니다. 핵심 몇 줄만 채우면 됩니다.',
               'linux', '알고리즘', 200, 200, '🧱',
               [{"title": "Wikipedia: Circular buffer", "url": "https://en.wikipedia.org/wiki/Circular_buffer"},
                {"title": "Wikipedia: Dynamic array", "url": "https://en.wikipedia.org/wiki/Dynamic_array"},
                {"title": "Wikipedia: Hash table", "url": "https://en.wikipedia.org/wiki/Hash_table"}], 1348)
b.use_case = '리스트와 딕셔너리가 왜 빠르고 언제 느려지는지, 만든 사람의 눈으로 설명할 수 있어요.'

fn(b, 'ring', '최근 기록만 남기는 원형 버퍼', 'size, items',
    r'''
칸이 `size` 개인 배열에 기록 `items` 를 0번 칸부터 차례로 담습니다. 끝 칸 다음은 다시 0번 칸이고, 다 차면 **가장 오래된 기록을 덮어씁니다**. 모두 담은 뒤의 배열을 0번 칸부터 그대로 반환하세요. 빈 칸은 `"-"` 로 둡니다.

`append` 나 `pop` 은 쓰지 않고, 배열의 칸에 값을 넣기만 합니다.
''', r'''
1 ≤ `size` ≤ 100
1 ≤ `items` 의 길이 ≤ 1,000
''',
    [(3, ['a', 'b', 'c', 'd', 'e']),
     (4, ['a', 'b'])],
    ['a, b, c 로 다 찬 뒤 d 가 0번 칸의 a 를, e 가 1번 칸의 b 를 덮어씁니다. 그래서 `d`, `e`, `c` 입니다.',
     '두 칸만 차서 `a`, `b` 뒤는 `-` 입니다.'],
    '`t` 번째(0부터) 기록은 `t % size` 번 칸에 들어갑니다. size 가 3 이면 0, 1, 2 다음에 다시 0 이 됩니다.',
    r'''
def solution(size, items):
    buf = ['-'] * size
    #< items 를 buf 의 알맞은 칸에 차례로 담기
    for t in range(len(items)):
        buf[t % size] = items[t]
    #>
    return buf
''', r'''
기록 하나에 O(1). 배열 크기가 늘지 않아 오래 켜 두어도 메모리가 그대로다
가장 오래된 기록은 다음에 덮어쓸 칸에 있다. 로그의 최근 N 개를 남길 때 이렇게 한다
''',
    gen=r'''
def cases():
    r = random.Random(1)
    def g(s, n): return '%d %s\n' % (s, ' '.join('e%d' % r.randint(0, 99) for _ in range(n)))
    return ['1 x\n', '1 x y z\n', '4 a b\n', '3 a b c\n', '3 a b c d\n', g(5, 12), g(7, 14), g(100, 1000), g(100, 37)]
''',
    read='(int(t[0]), t[1:])', show='" ".join(map(str, r))', big=False,
    brute=r'''
import sys, io, contextlib
def solve(x):
    import sys
    sys.stdin, out = io.StringIO(x), io.StringIO()
    with contextlib.redirect_stdout(out):
        import sys
        d = sys.stdin.read().split()
        if d:
            s, buf, pos, age = int(d[0]), {}, 0, []
            for x in d[1:]:
                if pos in buf: age.remove(pos)
                buf[pos] = x; age.append(pos); pos = pos + 1 if pos + 1 < s else 0
            print(*[buf.get(i, '-') for i in range(s)]); print(*[buf[i] for i in age])
    return out.getvalue()
_s = solve
def solve(x): return _s(x).strip().split('\n')[0]
''')

fn(b, 'grow_copy', '늘어나는 배열이 복사하는 횟수', 'n',
    r'''
빈 배열에 값을 하나씩 `n` 번 붙입니다. 배열은 1칸으로 시작하고, 꽉 찼을 때 또 붙이려 하면 더 큰 자리를 잡아 **들어 있던 값을 모두 복사**합니다.

칸을 늘리는 두 방법의 복사 횟수 합을 `[두 배씩, 10칸씩]` 으로 반환하세요. 붙이는 과정을 그대로 흉내 내면 됩니다.
''', r'''
1 ≤ `n` ≤ 10,000
''',
    [(5,),
     (100,)],
    ['- 두 배씩: 1칸, 2칸, 4칸이 찰 때마다 복사해 1 + 2 + 4 = `7`\n- 10칸씩: 1칸이 찼을 때 11칸으로 늘리며 `1`',
     '- 두 배씩: 1 + 2 + 4 + 8 + 16 + 32 + 64 = `127`\n- 10칸씩: 1 + 11 + 21 + … + 91 = `460`\n\nn 이 커질수록 차이가 벌어집니다.'],
    '값이 `used` 개, 칸이 `room` 개입니다. 붙이기 전에 `used == room` 이면 `copied` 에 `used` 를 더하고 `room` 을 늘립니다. 두 방법은 늘리는 식만 다르므로 함수 `grow` 를 넘겨받아 씁니다.',
    r'''
def copies(n, grow):
    """n 번 붙이는 동안 복사한 값의 수. grow(room) 은 새 칸 수를 준다"""
    used, room, copied = 0, 1, 0
    for _ in range(n):
        #< 꽉 찼으면 복사 횟수를 더하고 칸을 늘리기
        if used == room:
            copied += used
            room = grow(room)
        #>
        used += 1                      # 값 하나 붙이기
    return copied

def solution(n):
    return [copies(n, lambda room: room * 2), copies(n, lambda room: room + 10)]
''', r'''
두 배씩이면 1 + 2 + 4 + … 라 합이 2n 을 넘지 않는다. 붙이기 한 번에 평균 두 번도 안 복사하니 평균 O(1) 이다
10칸씩이면 1 + 11 + 21 + … 라 약 n²/20 이다. n = 10,000 에서 두 배는 16,383, 10칸씩은 약 500만이다
''',
    gen=r'''
def cases():
    r = random.Random(2)
    return ['1\n', '2\n', '3\n', '11\n12\n', '8\n9\n', '\n'.join(str(r.randint(1, 10000)) for _ in range(20)) + '\n']
_c = cases
def cases(): return [x + "\n" for c in _c() for x in c.split()][:30]
''',
    read='(int(t[0]),)', show='" ".join(map(str, r))', big=False,
    brute=r'''
import sys
for w in sys.stdin.read().split():
    n = int(w)
    print(sum(2 ** i for i in range(20) if 2 ** i < n), sum(range(1, n, 10)))
''')

fn(b, 'chaining', '같은 칸에 오면 잇는 해시 테이블', 'm, names',
    r'''
칸이 `m` 개인 해시 테이블에 이름을 차례로 넣습니다. 이름이 갈 칸은 **글자 번호의 합을 `m` 으로 나눈 나머지**입니다(`ord` 로 구한 값의 합). 같은 칸에 온 이름은 그 칸의 목록 **뒤에** 잇고, 이미 있는 이름은 다시 넣지 않습니다.

다 넣은 뒤의 테이블을 0번 칸부터, 칸마다 이름 리스트로 반환하세요.
''', r'''
1 ≤ `m` ≤ 50
1 ≤ `names` 의 길이 ≤ 500
''',
    [(4, ['web', 'db', 'web', 'cache', 'bew']),
     (2, ['a', 'b'])],
    ['- `web`(318)과 `bew`(318), `db`(198)는 4 로 나눈 나머지가 모두 2 라 2번 칸에 차례로 이어짐\n- 두 번째 web 은 이미 있어 넣지 않음\n- `cache`(496)는 나머지 0 이라 0번 칸',
     '`a` 는 97 이라 1번 칸, `b` 는 98 이라 0번 칸입니다.'],
    '칸 번호 i 는 구해 두었습니다. 그 칸의 목록 `table[i]` 안에 이름이 있는지 보고(`in`), 없을 때만 `append` 로 뒤에 붙입니다. 다른 칸은 볼 필요가 없습니다.',
    r'''
def solution(m, names):
    table = [[] for _ in range(m)]
    for name in names:
        i = sum(ord(c) for c in name) % m
        #< table[i] 에 name 이 없으면 뒤에 잇기 | pass
        if name not in table[i]:
            table[i].append(name)
        #>
    return table
''', r'''
칸 하나만 보면 되니 이름이 고르게 퍼지면 O(1), 한 칸에 몰리면 O(n)
web 과 bew 처럼 글자가 같으면 합도 같다. 실제 해시 함수는 글자의 자리까지 섞어 이런 쏠림을 줄인다
''',
    gen=r'''
def cases():
    r = random.Random(3)
    def g(m, n, k): return '%d %s\n' % (m, ' '.join(''.join(r.choice('abcdxyz01') for _ in range(r.randint(1, k))) for _ in range(n)))
    return ['1 a\n', '3 a a a\n', '1 a b c b\n', '5 abc cba bca abc\n', g(4, 12, 2), g(50, 40, 6), g(13, 500, 2), g(50, 500, 5)]
''',
    read='(int(t[0]), t[1:])', show='"\\n".join(" ".join(x) or "-" for x in r)', big=False,
    brute=r'''
import sys, io, contextlib
def solve(x):
    import sys
    sys.stdin, out = io.StringIO(x), io.StringIO()
    with contextlib.redirect_stdout(out):
        import sys
        d = sys.stdin.read().split()
        if d:
            m, seen, cnt = int(d[0]), [], 0
            h = lambda s: sum(s.encode()) % m
            for x in d[1:]:
                ch = [y for y in seen if h(y) == h(x)]
                if x in ch: cnt += ch.index(x) + 1
                else: cnt += len(ch); seen.append(x)
            for i in range(m): print(' '.join(y for y in seen if h(y) == i) or '-')
            print(cnt)
    return out.getvalue()
_s = solve
def solve(x): return '\n'.join(_s(x).strip().split('\n')[:-1])
''')

if __name__ == '__main__':
    preview(b)
