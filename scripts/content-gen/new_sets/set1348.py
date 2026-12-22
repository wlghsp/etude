import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from algo_kit import first
# 세트 1348: 알고리즘 단원 200(배열·연결 리스트·해시 테이블의 속) 첫 실습 3개. 이론 1316 과 실습 1750 사이.
# 겹침: 1750:3 은 개방 주소법과 재해시, 1161:3·1305 는 큐를 도구로 쓰기. 여기는 원형 버퍼·동적 배열·체이닝의 속을 직접 만든다.
b = SetBuilder(1348, '자료구조 속 첫 실습: 원형 버퍼, 늘어나는 배열, 사슬로 잇는 해시',
               '파이썬이 대신 해 주던 일을 직접 만들어 봅니다. 크기가 정해진 배열로 최근 기록만 남기는 원형 버퍼, 꽉 찰 때마다 옮겨 담는 배열의 복사 횟수, 같은 칸에 온 이름을 목록으로 잇는 해시 테이블입니다. 핵심 몇 줄만 채우면 됩니다.',
               'linux', '알고리즘', 200, 200, '🧱',
               [{"title": "Wikipedia: Circular buffer", "url": "https://en.wikipedia.org/wiki/Circular_buffer"},
                {"title": "Wikipedia: Dynamic array", "url": "https://en.wikipedia.org/wiki/Dynamic_array"},
                {"title": "Wikipedia: Hash table", "url": "https://en.wikipedia.org/wiki/Hash_table"}], 1348)
b.use_case = '리스트와 딕셔너리가 왜 빠르고 언제 느려지는지, 만든 사람의 눈으로 설명할 수 있어요.'

first(b, chk, 'ring', '최근 기록만 남기는 원형 버퍼',
      '칸이 size 개인 배열에 기록을 차례로 담습니다. 다 차면 **가장 오래된 기록을 덮어씁니다**. 끝 칸 다음은 0번 칸입니다. 모두 담은 뒤 첫 줄에 **배열의 칸 그대로**(0번 칸부터, 빈 칸은 `-`), 둘째 줄에 남은 기록을 **오래된 것부터** 출력하세요.\n\n입력 첫 낱말은 size, 나머지는 기록들입니다. `buf` 에 담는 부분과 오래된 것부터 읽는 부분을 채웁니다. 목록의 `append` 나 `pop` 은 쓰지 않습니다.\n\n입력 크기: 1 ≤ size ≤ 100, 기록 1개 이상 1,000개 이하',
      '`t` 번째(0부터) 기록은 `t % size` 번 칸에 들어갑니다. 기록이 모두 n 개면 남아 있는 것은 `max(0, n - size)` 번째부터 n - 1 번째까지입니다. 그 기록들이 어느 칸에 있는지도 같은 식으로 구합니다.',
      '''
import sys

def main():
    data = sys.stdin.read().split()
    if not data:
        return
    size, items = int(data[0]), data[1:]
    n = len(items)
    buf = ['-'] * size
    order = []                         # 오래된 것부터
    #< items 를 buf 에 담고, 남은 기록을 buf 에서 오래된 것부터 꺼내 order 를 만들기
    for t in range(n):
        buf[t % size] = items[t]
    order = [buf[t % size] for t in range(max(0, n - size), n)]
    #>
    print(*buf)
    print(*order)

main()
''',
      '담기는 늘 O(1) 이고 메모리는 size 칸에서 늘지 않는다\n커널 로그(dmesg)가 이 모양이라 오래된 줄부터 사라진다. 네트워크 카드의 수신 버퍼도 원형으로 돌지만, 가득 차면 덮어쓰지 않고 새 패킷을 버린다. 파이썬에서는 collections.deque(maxlen=size) 가 같은 일을 한다',
      '3 a b c d e\n',
      '''
def cases():
    r = random.Random(1)
    def g(s, n): return '%d %s\\n' % (s, ' '.join('e%d' % r.randint(0, 99) for _ in range(n)))
    return ['1 x\\n', '1 x y z\\n', '4 a b\\n', '3 a b c\\n', '3 a b c d\\n', g(5, 12), g(7, 14), g(100, 1000), g(100, 37)]
''',
      '''
import sys
d = sys.stdin.read().split()
if d:
    s, buf, pos, age = int(d[0]), {}, 0, []
    for x in d[1:]:
        if pos in buf: age.remove(pos)
        buf[pos] = x; age.append(pos); pos = pos + 1 if pos + 1 < s else 0
    print(*[buf.get(i, '-') for i in range(s)]); print(*[buf[i] for i in age])
''', why='d 가 0번 칸의 a 를, e 가 1번 칸의 b 를 덮어씁니다. 가장 오래된 것은 c 입니다')

first(b, chk, 'grow_copy', '늘어나는 배열이 복사하는 횟수',
      '빈 배열에 값을 하나씩 n 번 붙입니다. 칸이 꽉 찼을 때 또 붙이려 하면 더 큰 자리를 잡고 **들어 있던 값을 모두 복사**합니다. 두 방법의 복사 횟수 합을 빈칸으로 띄워 출력하세요. 둘 다 1칸으로 시작합니다.\n\n- 첫째 방법: 칸 수를 **두 배로** 늘리기\n- 둘째 방법: 칸 수를 **10칸씩** 늘리기\n\n입력은 줄마다 n 하나입니다. 붙이는 과정을 그대로 흉내 내면 됩니다.\n\n입력 크기: 20줄 이하, 1 ≤ n ≤ 10,000',
      '값이 `used` 개, 칸이 `room` 개입니다. 붙이기 전에 `used == room` 이면 `copied` 에 `used` 를 더하고 `room` 을 늘립니다. 두 방법은 늘리는 식만 다르므로 함수 `grow` 를 넘겨받아 씁니다.',
      '''
import sys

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

def main():
    for word in sys.stdin.read().split():
        n = int(word)
        print(copies(n, lambda room: room * 2), copies(n, lambda room: room + 10))

main()
''',
      '두 배씩이면 1 + 2 + 4 + … 라 합이 2n 을 넘지 않는다. 붙이기 한 번에 평균 두 번도 안 복사하니 평균 O(1) 이다\n10칸씩이면 1 + 11 + 21 + … 라 약 n²/20 이다. n = 10,000 에서 두 배는 16,383, 10칸씩은 약 500만이다',
      '5\n100\n10000\n',
      '''
def cases():
    r = random.Random(2)
    return ['1\\n', '2\\n', '3\\n', '11\\n12\\n', '8\\n9\\n', '\\n'.join(str(r.randint(1, 10000)) for _ in range(20)) + '\\n']
''',
      '''
import sys
for w in sys.stdin.read().split():
    n = int(w)
    print(sum(2 ** i for i in range(20) if 2 ** i < n), sum(range(1, n, 10)))
''', why='5번 붙이면 두 배 쪽은 1 + 2 + 4 = 7번, 10칸 쪽은 1번(1칸에서 11칸으로) 복사합니다')

first(b, chk, 'chaining', '같은 칸에 오면 잇는 해시 테이블',
      '칸이 m 개인 해시 테이블에 이름을 차례로 넣습니다. 이름이 갈 칸은 **글자 번호의 합을 m 으로 나눈 나머지**입니다(`ord` 로 구한 값의 합). 같은 칸에 온 이름은 그 칸의 목록 **뒤에** 잇습니다. 이미 있는 이름은 다시 넣지 않습니다.\n\n칸마다 한 줄씩 0번부터 이름을 빈칸으로 띄워 출력하고(빈 칸은 `-`), 마지막 줄에 넣는 동안 **이름끼리 비교한 횟수**를 출력하세요. 넣을 때마다 그 칸의 이름을 앞에서부터 비교하고, 같은 것을 만나면 거기서 멈춥니다.\n\n입력 첫 낱말은 m, 나머지는 이름들입니다.\n\n입력 크기: 1 ≤ m ≤ 50, 이름 500개 이하',
      '칸 번호를 구한 뒤 `table[i]` 안을 앞에서부터 돌며 비교할 때마다 `compared` 를 늘립니다. 같은 이름을 만나면 `break`, 끝까지 없었으면 뒤에 붙입니다. 파이썬의 `for … else` 를 쓰면 "끝까지 돌았을 때만" 을 바로 쓸 수 있습니다.',
      '''
import sys

def main():
    data = sys.stdin.read().split()
    if not data:
        return
    m, names = int(data[0]), data[1:]
    table = [[] for _ in range(m)]
    compared = 0
    for name in names:
        i = sum(ord(c) for c in name) % m
        #< table[i] 에서 name 을 찾아 보고(비교 횟수 세기), 없으면 뒤에 잇기 | pass
        for other in table[i]:
            compared += 1
            if other == name:
                break
        else:
            table[i].append(name)
        #>
    for chain in table:
        print(*chain if chain else '-')
    print(compared)

main()
''',
      '이름이 고르게 퍼지면 칸마다 n / m 개라 비교가 적다. m 이 1 이면 그냥 목록과 같아 O(n²) 이다\n글자 합은 좋은 해시가 아니다. ab1 과 ba1 처럼 글자 순서만 다른 이름이 모두 같은 칸에 온다',
      '4 web db web cache bew\n',
      '''
def cases():
    r = random.Random(3)
    def g(m, n, k): return '%d %s\\n' % (m, ' '.join(''.join(r.choice('abcdxyz01') for _ in range(r.randint(1, k))) for _ in range(n)))
    return ['1 a\\n', '3 a a a\\n', '1 a b c b\\n', '5 abc cba bca abc\\n', g(4, 12, 2), g(50, 40, 6), g(13, 500, 2), g(50, 500, 5)]
''',
      '''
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
''', why='web 과 bew 는 글자가 같아 한 칸에 모입니다. 두 번째 web 은 web 과 견줘 이미 있음을 압니다')

if __name__ == '__main__':
    preview(b)
