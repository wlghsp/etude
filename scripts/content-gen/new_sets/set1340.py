import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from algo_kit import first
# 세트 1340: 알고리즘 단원 205(완전 탐색·백트래킹) 첫 실습 3개. 이론 1321 과 실습 1755 사이.
# 겹침: 1338 all_subsets 는 비트로 모든 부분집합, 여기는 고르고 들어가고 되돌리는 재귀. 1755 는 규칙·합·예산이 붙은 응용.
b = SetBuilder(1340, '백트래킹 첫 실습: 고르고, 들어가고, 되돌리기',
               '모든 경우를 빠짐없이, 겹치지 않게 만드는 코드를 처음부터 써 봅니다. n 개에서 k 개를 고르는 조합, 짝이 맞는 괄호 문자열, 비용이 가장 적은 순서를 같은 뼈대 하나로 만듭니다. 입력을 읽는 코드는 써 두었으니 재귀의 가운데 몇 줄만 채우면 됩니다.',
               'linux', '알고리즘', 205, 205, '🧭',
               [{"title": "Wikipedia: Backtracking", "url": "https://en.wikipedia.org/wiki/Backtracking"}], 1340)
b.use_case = '점검 조합이나 배포 순서처럼 경우가 많지 않은 문제를, 빠뜨린 경우 없이 모두 만들어 비교할 수 있어요.'

first(b, chk, 'pick_k', 'n 명에서 k 명 고르기',
      '당번 후보 n 명에서 k 명을 고르는 **모든 조합**을 출력하세요. 이름은 입력에 나온 순서를 지키고, 앞 사람을 먼저 고르는 조합부터 한 줄에 하나씩 출력합니다. 고르는 순서는 상관없으니 `kim lee` 와 `lee kim` 은 같은 조합이고 앞의 것만 나옵니다.\n\n입력 첫 줄은 k, 둘째 줄은 이름들입니다.\n\n입력 크기: 1 ≤ k ≤ n ≤ 12',
      '`start` 부터 뒤의 사람만 고르면 같은 조합이 두 번 나오지 않습니다. i번을 고르면 다음은 `i + 1` 부터 봅니다. 고르기(`append`), 들어가기(`go`), 되돌리기(`pop`) 세 줄이 한 묶음입니다.',
      '''
import sys

def main():
    data = sys.stdin.read().split()
    if not data:
        return
    k, names = int(data[0]), data[1:]
    picked = []

    def go(start):
        if len(picked) == k:           # 다 골랐으면 출력
            print(*picked)
            return
        for i in range(start, len(names)):
            #< i번을 고르고, 그 뒤에서 더 고르러 들어가고, 되돌리기 | pass
            picked.append(names[i])
            go(i + 1)
            picked.pop()
            #>

    go(0)

main()
''',
      '되돌리기를 빠뜨리면 picked 가 계속 길어져 첫 조합 뒤부터 틀린다\n파이썬의 itertools.combinations(names, k) 가 같은 순서로 만들어 준다',
      '2\nkim lee park choi\n',
      '''
def cases():
    return ['1\\na\\n', '1\\nb a c\\n', '3\\nx y z\\n', '3\\ne d c b a\\n', '6\\n' + ' '.join('p%d' % i for i in range(12)) + '\\n']
''',
      '''
import sys
from itertools import combinations
d = sys.stdin.read().split()
if d:
    for c in combinations(d[1:], int(d[0])): print(*c)
''', why='4명에서 2명을 고르는 방법은 6가지입니다')

first(b, chk, 'brackets', '짝이 맞는 괄호 모두 만들기',
      '여는 괄호 n 개와 닫는 괄호 n 개로 만들 수 있는, **짝이 맞는** 문자열을 모두 출력하세요. 앞에서부터 어디까지 잘라 봐도 닫는 괄호가 여는 괄호보다 많으면 안 됩니다. 같은 자리에서는 `(` 를 먼저 놓는 것부터 한 줄에 하나씩 출력합니다.\n\n입력은 n 하나입니다. 다 만든 뒤에 걸러 내지 말고, **놓을 수 없는 글자는 처음부터 놓지 마세요**.\n\n입력 크기: 1 ≤ n ≤ 9',
      '지금까지 놓은 여는 괄호 수 `opened` 와 닫는 괄호 수 `closed` 를 들고 다닙니다. 여는 괄호는 `opened < n` 일 때, 닫는 괄호는 `closed < opened` 일 때만 놓을 수 있습니다.',
      '''
import sys

def main():
    data = sys.stdin.read().split()
    if not data:
        return
    n = int(data[0])

    def go(text, opened, closed):
        if len(text) == 2 * n:
            print(text)
            return
        #< 놓을 수 있는 글자마다 하나 붙여서 들어가기
        if opened < n:
            go(text + '(', opened + 1, closed)
        if closed < opened:
            go(text + ')', opened, closed + 1)
        #>

    go('', 0, 0)

main()
''',
      '글자를 붙인 새 문자열을 넘기므로 되돌릴 것이 없다. 목록을 고쳐 가며 쓰면 pop 이 필요하다\nn = 9 이면 문자열은 2¹⁸ = 262,144 개지만 짝이 맞는 것은 4,862 개다. 막힌 가지를 일찍 자르면 그만큼 덜 본다',
      '3\n',
      '''
def cases():
    return ['1\\n', '2\\n', '4\\n', '6\\n', '9\\n']
''',
      '''
import sys
from itertools import product
d = sys.stdin.read().split()
if d:
    for t in product('()', repeat=2 * int(d[0])):
        s = ''.join(t); x = s
        while '()' in x: x = x.replace('()', '')
        if not x: print(s)
''', why='여는 괄호를 많이 앞세운 ((())) 부터 나옵니다')

first(b, chk, 'best_order', '가장 싼 작업 순서',
      '작업 n 개를 모두 한 번씩 합니다. 작업 i 다음에 작업 j 를 하면 장비를 바꾸는 비용 `cost[i][j]` 가 듭니다. 첫 작업은 비용 없이 시작합니다. 비용 합이 가장 적은 순서를 찾아 첫 줄에 **비용 합**, 둘째 줄에 **순서**(0번부터 매긴 번호)를 출력하세요. 비용이 같은 순서가 여럿이면 앞 번호가 작은 순서입니다.\n\n입력 첫 줄은 n, 다음 n 줄은 비용표입니다.\n\n입력 크기: 1 ≤ n ≤ 7, 비용은 0 이상 100 이하',
      '아직 하지 않은 작업을 번호가 작은 것부터 하나씩 골라 들어갔다가 되돌립니다. 작은 번호부터 보니 비용이 **더 작을 때만** 답을 바꾸면 같은 비용에서 앞선 순서가 남습니다. 지금까지의 비용이 이미 `best[0]` 이상이면 더 들어갈 까닭이 없습니다.',
      '''
import sys

def main():
    data = list(map(int, sys.stdin.read().split()))
    if not data:
        return
    n = data[0]
    cost = [data[1 + i * n:1 + (i + 1) * n] for i in range(n)]
    best = [10 ** 9, []]               # 지금까지 가장 싼 비용과 그 순서
    order, used = [], [False] * n

    def go(spent):
        if spent >= best[0]:           # 이미 진 가지는 그만
            return
        if len(order) == n:
            best[0], best[1] = spent, order[:]
            return
        for j in range(n):
            if used[j]:
                continue
            step = cost[order[-1]][j] if order else 0
            #< j 를 순서에 넣고 표시하고, 들어갔다가, 둘 다 되돌리기 | pass
            order.append(j)
            used[j] = True
            go(spent + step)
            used[j] = False
            order.pop()
            #>

    go(0)
    print(best[0])
    print(*best[1])

main()
''',
      '순서는 n! 가지라 7개면 5,040, 10개면 약 360만, 15개면 1조를 넘는다. 15개쯤부터는 비트마스크 동적 계획법을 쓴다\norder[:] 로 복사해 두지 않으면 뒤에서 되돌릴 때 적어 둔 답도 함께 바뀐다',
      '3\n0 5 2\n4 0 9\n7 1 0\n',
      '''
def cases():
    r = random.Random(3)
    def g(n, m): return '%d\\n' % n + ''.join(' '.join(str(0 if i == j else r.randint(0, m)) for j in range(n)) + '\\n' for i in range(n))
    return ['1\\n0\\n', '2\\n0 3\\n3 0\\n', '3\\n0 0 0\\n0 0 0\\n0 0 0\\n', g(4, 3), g(5, 9), g(6, 2), g(7, 100), g(7, 100)]
''',
      '''
import sys
from itertools import permutations
d = list(map(int, sys.stdin.read().split()))
if d:
    n = d[0]
    c, p = min((sum(d[1 + a * n + b] for a, b in zip(p, p[1:])), p) for p in permutations(range(n)))
    print(c); print(*p)
''', why='0 → 2 는 2, 2 → 1 은 1 이라 합이 3 입니다')

if __name__ == '__main__':
    preview(b)
