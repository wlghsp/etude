import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from algo_kit import first
# 세트 1338: 알고리즘 단원 203(비트 연산) 첫 실습 4개. 이론 1319 와 실습 1753 사이. 핵심 몇 줄만 채운다.
# 겹침: 1753 은 비트를 문제에 응용(차이·조합 용량·부분집합 전파), 여기는 연산 하나씩.
b = SetBuilder(1338, '비트 연산 첫 실습: 켜고 끄기, 세기, XOR, 조합 훑기',
               '비트 연산을 하나씩 손에 익힙니다. 비트 하나를 켜고 끄고 뒤집고, 켜진 비트를 세고, XOR 로 짝 없는 번호를 찾고, 0부터 2ⁿ - 1 까지 세며 모든 조합을 훑습니다. 입력을 읽는 코드는 써 두었으니 핵심 몇 줄만 채우면 됩니다.',
               'linux', '알고리즘', 203, 203, '💡',
               [{"title": "Python 문서: 정수의 비트 연산", "url": "https://docs.python.org/3/library/stdtypes.html#bitwise-operations-on-integer-types"}], 1338)
b.use_case = '파일 권한, 서브넷 마스크, 기능 플래그처럼 수 하나에 여러 스위치를 담은 값을 직접 읽고 고칠 수 있어요.'

first(b, chk, 'flags', '기능 플래그 켜고 끄기',
      '서비스의 기능 32개를 정수 하나 `flags` 로 관리합니다. k번 기능은 k번 비트(오른쪽 끝이 0번)입니다. 처음 값은 0 이고, 줄마다 명령이 하나씩 들어옵니다.\n\n- `on k`: k번 비트를 1 로\n- `off k`: k번 비트를 0 으로\n- `flip k`: k번 비트를 뒤집기\n- `ask k`: 켜져 있으면 `yes`, 꺼져 있으면 `no` 출력\n\n모든 명령이 끝나면 마지막 줄에 `flags` 를 십진수로 출력하세요.\n\n입력 크기: 명령 1,000줄 이하, 0 ≤ k ≤ 31',
      '`bit = 1 << k` 는 k번 비트만 1 인 수입니다. 켜기는 OR `|`, 뒤집기는 XOR `^`, 물어보기는 AND `&` 입니다. 끄기는 k번만 0 이고 나머지가 1 인 `~bit` 와 AND 하면 됩니다. 이미 꺼진 것을 꺼도 그대로여야 하니 빼기로 하면 안 됩니다.',
      '''
import sys

def main():
    lines = sys.stdin.read().splitlines()
    if not lines:
        return
    flags = 0
    for line in lines:
        cmd, k = line.split()
        bit = 1 << int(k)              # k번 비트만 1 인 수
        #< cmd 에 따라 flags 를 고치거나 yes·no 출력하기 | pass
        if cmd == 'on':
            flags |= bit
        elif cmd == 'off':
            flags &= ~bit
        elif cmd == 'flip':
            flags ^= bit
        else:
            print('yes' if flags & bit else 'no')
        #>
    print(flags)

main()
''',
      'flags & bit 는 1 이 아니라 bit 자신이 나온다. == 1 로 견주면 0번 비트에서만 맞는다',
      'on 0\non 3\nask 3\noff 0\noff 1\nask 0\nflip 2\n',
      '''
def cases():
    r = random.Random(1)
    def g(n): return ''.join('%s %d\\n' % (r.choice(['on', 'off', 'flip', 'ask']), r.randint(0, 31)) for _ in range(n))
    return ['ask 5\\n', 'off 4\\n', 'on 31\\nask 31\\n', 'on 2\\non 2\\nask 2\\n', g(20), g(200), g(1000)]
''',
      '''
import sys
s, t = set(), sys.stdin.read().split()
for c, k in zip(t[::2], t[1::2]):
    k = int(k)
    if c == 'on': s.add(k)
    elif c == 'off': s.discard(k)
    elif c == 'flip': s ^= {k}
    else: print('yes' if k in s else 'no')
if t: print(sum(2 ** k for k in s))
''', why='0번과 3번을 켜 9, 0번을 꺼 8, 1번은 원래 꺼져 있어 그대로, 2번을 뒤집어 8 + 4 = 12 입니다')

first(b, chk, 'count_ones', '켜진 비트 세기와 가장 낮은 1',
      '수마다 한 줄에 **켜진 비트의 수**와 **가장 낮은 1 이 몇 번 비트인지**를 빈칸으로 띄워 출력하세요. 0 은 켜진 비트가 없으니 `0 -1` 을 출력합니다.\n\n입력은 0 이상인 정수들이고 빈칸이나 줄바꿈으로 띄워져 있습니다. 파이썬의 `bin()` 으로 글자를 만들지 말고, 오른쪽 끝 비트를 보고 한 칸씩 밀면서 세어 보세요.\n\n입력 크기: 수 1,000개 이하, 0 ≤ x < 2⁶⁰',
      '`x & 1` 은 오른쪽 끝 비트이고, `x >>= 1` 은 모두 한 칸 오른쪽으로 밉니다. 지금 몇 번 비트를 보는지 `pos` 로 셉니다. 1 을 처음 만났을 때의 `pos` 가 가장 낮은 1 입니다.',
      '''
import sys

def count(x):
    ones = 0
    lowest = -1
    pos = 0
    #< x 가 0 이 될 때까지 오른쪽 끝 비트를 보고 한 칸씩 밀기
    while x:
        if x & 1:
            ones += 1
            if lowest == -1:
                lowest = pos
        x >>= 1
        pos += 1
    #>
    return ones, lowest

def main():
    for word in sys.stdin.read().split():
        print(*count(int(word)))

main()
''',
      '비트 길이만큼 돈다. x &= x - 1 은 가장 낮은 1 하나를 지우므로 그것을 되풀이하면 1 의 수만큼만 돈다\n가장 낮은 1 만 남기는 식은 x & -x 다',
      '12 255 0 1024\n',
      '''
def cases():
    r = random.Random(2)
    return ['0\\n', '1\\n', str(2**59) + '\\n', str(2**60 - 1) + '\\n', '\\n'.join(str(r.getrandbits(r.randint(1, 60))) for _ in range(300)) + '\\n']
''',
      '''
import sys
for w in sys.stdin.read().split():
    s = bin(int(w))[2:][::-1]
    print(s.count('1'), s.find('1'))
''', why='12 는 이진수로 1100 이라 1 이 두 개이고 가장 낮은 1 은 2번입니다. 1024 는 10번 하나뿐입니다')

first(b, chk, 'lonely_id', '짝 없는 접속 번호',
      '접속할 때와 끊을 때 같은 번호가 한 번씩 적힙니다. 그래서 끝난 접속은 번호가 **정확히 두 번** 나옵니다. 아직 끊지 않은 접속은 하나뿐이고 번호가 **한 번만** 나옵니다. 그 번호를 출력하세요.\n\n집합이나 사전에 번호를 담지 말고 **변수 하나**로 풀어 보세요.\n\n입력은 번호들이며 빈칸이나 줄바꿈으로 띄워져 있습니다.\n\n입력 크기: 번호 9,999개 이하, 0 ≤ 번호 < 2³¹',
      '`a ^ a` 는 0 이고 `a ^ 0` 은 a 입니다. XOR 은 순서를 바꿔도 결과가 같으니, 모두 XOR 하면 두 번 나온 번호끼리 지워집니다.',
      '''
import sys

def main():
    data = sys.stdin.read().split()
    if not data:
        return
    left = 0
    for word in data:
        #< 번호를 left 에 XOR 하기 | pass
        left ^= int(word)
        #>
    print(left)

main()
''',
      '시간 O(n), 메모리는 변수 하나라 O(1)\n짝이 없는 번호가 둘이면 둘의 XOR 만 남는다. 그때는 다른 비트 하나로 번호를 두 무리로 갈라 각각 XOR 한다',
      '7 3 9 3 7\n',
      '''
def cases():
    r = random.Random(3)
    def g(n):
        a = r.sample(range(2**31), n + 1); x = a[1:] * 2 + a[:1]; r.shuffle(x); return ' '.join(map(str, x)) + '\\n'
    return ['5\\n', '0 4 4\\n', '1 1 0\\n', g(3), g(40), g(4999)]
''',
      '''
import sys
from collections import Counter
for k, v in Counter(map(int, sys.stdin.read().split())).items():
    if v == 1: print(k)
''', why='7 과 3 은 두 번씩 나와 지워지고 9 만 남습니다')

first(b, chk, 'all_subsets', '수를 세며 모든 조합 훑기',
      '점검 항목 n 개에서 고를 수 있는 **모든 조합**을 출력합니다. 항목을 0번부터 번호 매기고, 0 부터 2ⁿ - 1 까지 세면서 k번 비트가 1 이면 k번 항목을 고른 것으로 봅니다.\n\n수가 작은 것부터 한 줄에 하나씩, 고른 항목을 번호가 작은 것부터 빈칸으로 띄워 출력하세요. 아무것도 고르지 않은 줄은 `-` 입니다.\n\n입력은 빈칸으로 띄운 항목 이름입니다.\n\n입력 크기: 1 ≤ n ≤ 10',
      '바깥 반복은 `mask` 를 0 부터 `(1 << n) - 1` 까지, 안쪽은 k 를 0 부터 n - 1 까지 돕니다. `mask & (1 << k)` 가 0 이 아니면 k번을 고른 것입니다.',
      '''
import sys

def main():
    names = sys.stdin.read().split()
    if not names:
        return
    n = len(names)
    for mask in range(1 << n):         # 0 부터 2ⁿ - 1 까지
        picked = []
        #< mask 에서 켜진 비트의 항목을 picked 에 담기
        for k in range(n):
            if mask & (1 << k):
                picked.append(names[k])
        #>
        print(*picked if picked else '-')

main()
''',
      '조합이 2ⁿ 개이고 조합마다 n 번 보므로 O(n x 2ⁿ). n 이 20 이면 약 2천만 번, 30 이면 300억 번이라 못 쓴다',
      'cpu mem disk\n',
      '''
def cases():
    return ['a\\n', 'b a\\n', 'x y z w\\n', ' '.join('k%d' % i for i in range(10)) + '\\n']
''',
      '''
import sys
a = sys.stdin.read().split()
if a:
    s = [[]]
    for x in a: s += [t + [x] for t in s]
    for t in s: print(' '.join(t) or '-')
''', why='3번째 줄까지는 0(없음), 1(0번), 2(1번)이고, 4번째 줄은 3 = 011 이라 0번과 1번을 고릅니다')

if __name__ == '__main__':
    preview(b)
