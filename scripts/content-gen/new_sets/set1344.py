import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from algo_kit import first
# 세트 1344: 알고리즘 단원 217(수학) 첫 실습 4개. 이론 1333 과 실습 1767 사이.
# 겹침: 1767 은 큰 수 체·역원·행렬 거듭제곱. 빠른 거듭제곱은 1339 half_power 에 있어 여기서는 뺐다. 진법은 다른 세트에 없다.
b = SetBuilder(1344, '수학 첫 실습: 최대공약수, 소인수분해, 체, 진법',
               '알고리즘 문제에 자주 나오는 수학 네 가지를 직접 써 봅니다. 유클리드 호제법으로 최대공약수와 최소공배수를 구하고, 수를 소인수로 쪼개고, 에라토스테네스의 체로 소수를 걸러 내고, 십진수를 다른 진법으로 바꿉니다. 입력을 읽는 코드는 써 두었습니다.',
               'linux', '알고리즘', 217, 217, '🔢',
               [{"title": "Wikipedia: Euclidean algorithm", "url": "https://en.wikipedia.org/wiki/Euclidean_algorithm"},
                {"title": "Wikipedia: Sieve of Eratosthenes", "url": "https://en.wikipedia.org/wiki/Sieve_of_Eratosthenes"}], 1344)
b.use_case = '두 주기 작업이 언제 다시 겹치는지, 짧은 주소의 글자가 어떻게 번호가 되는지 같은 문제를 계산으로 풀 수 있어요.'

first(b, chk, 'gcd_lcm', '최대공약수와 최소공배수',
      '두 배치 작업이 각각 a 분, b 분마다 돕니다. 줄마다 `a b` 가 주어질 때 **최대공약수**와 **최소공배수**(둘이 다시 함께 도는 데 걸리는 분)를 빈칸으로 띄워 출력하세요.\n\n유클리드 호제법을 씁니다. `(a, b)` 의 최대공약수는 `(b, a 를 b 로 나눈 나머지)` 의 최대공약수와 같습니다. 나머지가 0 이 될 때까지 되풀이합니다.\n\n입력 크기: 1,000줄 이하, 1 ≤ a, b ≤ 10¹²',
      'b 가 0 이 아닌 동안 a 자리에는 b 를, b 자리에는 나머지를 넣습니다. 끝났을 때 남은 a 가 최대공약수입니다. 파이썬에서는 두 변수를 한 줄에서 함께 바꿀 수 있습니다. 1부터 하나씩 나눠 보면 10¹² 번이라 끝나지 않습니다. 최소공배수는 두 수의 곱을 최대공약수로 나눈 값입니다.',
      '''
import sys

def gcd(a, b):
    #< 나머지가 0 이 될 때까지 되풀이하기
    while b:
        a, b = b, a % b
    #>
    return a

def main():
    for line in sys.stdin.read().splitlines():
        a, b = map(int, line.split())
        g = gcd(a, b)
        print(g, a // g * b)

main()
''',
      '두 걸음마다 수가 반보다 작아져 O(log b)\na 가 b 보다 작아도 첫 걸음에서 저절로 자리가 바뀐다. 파이썬에는 math.gcd 와 math.lcm 이 있다',
      '12 18\n7 5\n',
      '''
def cases():
    r = random.Random(1)
    def g(n, m): return ''.join('%d %d\\n' % (r.randint(1, m), r.randint(1, m)) for _ in range(n))
    return ['1 1\\n', '6 6\\n', '1 1000000000000\\n', '1000000000000 999999999999\\n', '12 4\\n4 12\\n', g(100, 60), g(1000, 10**12)]
''',
      '''
import sys, math
for l in sys.stdin.read().splitlines():
    a, b = map(int, l.split()); print(math.gcd(a, b), a * b // math.gcd(a, b))
''', why='12 와 18 은 6 으로 나뉘고, 36분마다 다시 겹칩니다. 7 과 5 는 1 뿐이라 35분입니다')

first(b, chk, 'factorize', '소인수로 쪼개기',
      '줄마다 수 n 이 하나씩 주어집니다. n 을 소수의 곱으로 나타내 작은 것부터 빈칸으로 띄워 출력하세요. 같은 소수가 여러 번 곱해지면 그만큼 되풀이해 적습니다.\n\n2부터 차례로 나눠 보되, 나누는 수 p 가 `p × p > n` 이 되면 멈춥니다. 그때 남은 n 이 1 보다 크면 그것도 소수입니다.\n\n입력 크기: 50줄 이하, 2 ≤ n ≤ 10⁹',
      'p 로 나누어떨어지는 동안 계속 나눠야 같은 소수가 여러 번 나옵니다. 나눌 때마다 n 이 작아지므로 멈추는 조건도 지금의 n 으로 봅니다. p 가 소수인지 확인하지 않아도 됩니다. 4로 나눌 차례에는 2가 이미 다 빠져 있습니다.',
      '''
import sys

def factors(n):
    found = []
    p = 2
    while p * p <= n:
        #< n 이 p 로 나누어떨어지는 동안 p 를 적고 n 을 나누기
        while n % p == 0:
            found.append(p)
            n //= p
        #>
        p += 1
    if n > 1:                          # 남은 수는 소수
        found.append(n)
    return found

def main():
    for word in sys.stdin.read().split():
        print(*factors(int(word)))

main()
''',
      'O(√n). n 이 10⁹ 이면 많아야 31,623번 나눠 본다\n마지막의 n > 1 을 빠뜨리면 14 에서 7 이, 13 에서 13 이 사라진다',
      '60\n14\n13\n',
      '''
def cases():
    r = random.Random(2)
    return ['2\\n', '4\\n', '1024\\n', '999999937\\n', '999950884\\n', '1000000000\\n', '6\\n9\\n25\\n49\\n'] + ['\\n'.join(str(r.randint(2, m)) for _ in range(50)) + '\\n' for m in (100, 10**9)]
''',
      '''
import sys
P = [p for p in range(2, 31700) if all(p % q for q in range(2, int(p ** .5) + 1))]
for w in sys.stdin.read().split():
    n = int(w); o = []
    for p in P:
        while n % p == 0: o.append(p); n //= p
    if n > 1: o.append(n)
    print(*o)
''', why='60 = 2 × 2 × 3 × 5 입니다. 13 은 소수라 자기 자신만 나옵니다')

first(b, chk, 'sieve', '에라토스테네스의 체',
      'n 이하의 소수를 모두 찾아 첫 줄에 **개수**, 둘째 줄에 **가장 큰 것 5개**를 작은 것부터 빈칸으로 띄워 출력하세요. 소수가 5개보다 적으면 있는 만큼 출력합니다.\n\n체는 이렇게 합니다. 2부터 차례로 보며, 아직 지워지지 않은 수 p 는 소수입니다. 그러면 p 의 배수를 모두 지웁니다. `alive[x]` 가 `True` 면 아직 지워지지 않은 것입니다.\n\n입력은 n 하나입니다.\n\n입력 크기: 2 ≤ n ≤ 200,000',
      'p 의 배수는 `range(p * p, n + 1, p)` 로 돌면 됩니다. p × p 보다 작은 배수는 더 작은 소수의 배수라 이미 지워졌습니다. `range(2 * p, …)` 도 답은 같습니다. p 자신을 지우지 않게 조심하세요.',
      '''
import sys

def main():
    data = sys.stdin.read().split()
    if not data:
        return
    n = int(data[0])
    alive = [True] * (n + 1)
    alive[0] = alive[1] = False
    for p in range(2, n + 1):
        if p * p > n:
            break
        if alive[p]:
            #< p 의 배수를 모두 False 로 | pass
            for m in range(p * p, n + 1, p):
                alive[m] = False
            #>
    primes = [x for x in range(n + 1) if alive[x]]
    print(len(primes))
    print(*primes[-5:])

main()
''',
      'O(n log log n) 이라 거의 n 에 비례한다. 수마다 소수인지 따로 확인하면 O(n√n)\n한 번 만들어 두면 n 이하의 어떤 수든 소수인지 바로 답할 수 있다',
      '30\n',
      '''
def cases():
    return ['2\\n', '3\\n', '4\\n', '9\\n', '25\\n', '121\\n', '997\\n', '10000\\n', '200000\\n']
''',
      '''
import sys
d = sys.stdin.read().split()
if d:
    P = []
    for x in range(2, int(d[0]) + 1):
        for p in P:
            if p * p > x: P.append(x); break
            if x % p == 0: break
        else: P.append(x)
    print(len(P)); print(*P[-5:])
''', why='2, 3, 5, 7, 11, 13, 17, 19, 23, 29 로 10개입니다')

first(b, chk, 'to_base', '다른 진법으로 바꾸기',
      '줄마다 `x k` 가 주어집니다. 십진수 x 를 **k 진법**으로 바꿔 출력하세요. 10 부터는 소문자 a, b, c … 를 씁니다. 0 은 `0` 입니다.\n\n짧은 주소 서비스는 1, 2, 3 … 으로 붙인 번호를 이렇게 큰 진법으로 바꿔 짧은 글자로 만듭니다.\n\n입력 크기: 1,000줄 이하, 0 ≤ x ≤ 10¹⁵, 2 ≤ k ≤ 36',
      'x 를 k 로 나눈 **나머지가 맨 오른쪽 자리**이고, 몫을 다시 나누면 그다음 자리가 나옵니다. 몫이 0 이 될 때까지 되풀이하면 오른쪽 자리부터 나오니 마지막에 뒤집습니다.',
      '''
import sys

DIGITS = '0123456789abcdefghijklmnopqrstuvwxyz'

def convert(x, k):
    if x == 0:
        return '0'
    out = []
    #< 나머지에 맞는 글자를 out 에 담고 x 를 나누기를 되풀이하기
    while x:
        out.append(DIGITS[x % k])
        x //= k
    #>
    return ''.join(reversed(out))

def main():
    for line in sys.stdin.read().splitlines():
        x, k = map(int, line.split())
        print(convert(x, k))

main()
''',
      '자릿수만큼 돌므로 O(log x)\n거꾸로 k 진법을 십진수로 되돌릴 때는 왼쪽부터 "지금까지 값 x k + 이번 자리" 를 되풀이한다. 파이썬의 int("ff", 16) 이 그 일을 한다',
      '10 2\n255 16\n125 36\n',
      '''
def cases():
    r = random.Random(4)
    return ['0 2\\n', '1 36\\n', '35 36\\n36 36\\n', '1000000000000000 2\\n', ''.join('%d %d\\n' % (r.randint(0, 10**r.randint(1, 15)), r.randint(2, 36)) for _ in range(1000))]
''',
      '''
import sys
for l in sys.stdin.read().splitlines():
    x, k = map(int, l.split()); p = 1
    while p * k <= x: p *= k
    s = ''
    while p: s += '0123456789abcdefghijklmnopqrstuvwxyz'[x // p]; x %= p; p //= k
    print(s)
''', why='125 = 3 × 36 + 17 이고 17 은 h 라 3h 입니다')

if __name__ == '__main__':
    preview(b)
