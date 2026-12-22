import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from algo_kit import first
# 세트 1343: 알고리즘 단원 211(동적 계획법의 여러 모양) 첫 실습 3개. 이론 1327 과 실습 1761 사이.
# 겹침: 1761 diff_lines 는 되짚기까지 하는 큰 입력, 여기는 표를 그대로 찍어 눈으로 보는 작은 입력. 마지막 선택을 상태에 넣는 문제는 다른 세트에 없다.
b = SetBuilder(1343, '두 문자열과 상태: 동적 계획법 한 걸음 더',
               '표가 두 방향으로 커지는 동적 계획법을 작은 크기로 익힙니다. 두 문자열의 최장 공통 부분열 표를 직접 찍어 보고, 같은 모양에서 편집 거리를 구하고, 마지막에 무엇을 골랐는지를 상태에 넣어 이웃끼리 겹치지 않는 가장 싼 배치를 찾습니다. 점화식 몇 줄만 채우면 됩니다.',
               'linux', '알고리즘', 211, 211, '🧮',
               [{"title": "Wikipedia: Longest common subsequence", "url": "https://en.wikipedia.org/wiki/Longest_common_subsequence"},
                {"title": "Wikipedia: Edit distance", "url": "https://en.wikipedia.org/wiki/Edit_distance"}], 1343)
b.use_case = 'diff 가 달라진 줄을 찾는 원리와, 오타를 고쳐 주는 "혹시 이것인가요?" 가 가까운 낱말을 고르는 원리를 이해할 수 있어요.'

first(b, chk, 'lcs_table', '최장 공통 부분열의 표 찍기',
      '두 낱말에서 **순서를 지키며** 똑같이 고를 수 있는 가장 긴 글자 수를 구합니다. 이어져 있지 않아도 됩니다. `config` 와 `cfg` 라면 c, f, g 로 3 입니다.\n\n표 `d[i][j]` 의 뜻은 "첫 낱말의 앞 i 글자와 둘째 낱말의 앞 j 글자만 봤을 때의 답" 입니다. **표를 통째로** 출력하세요. 0글자인 줄과 칸도 포함하므로 (첫 낱말 길이 + 1) 줄입니다. 맨 오른쪽 아래가 답입니다.\n\n입력은 낱말 두 개입니다.\n\n입력 크기: 낱말 길이 1 이상 30 이하',
      '두 낱말의 i번째와 j번째 글자(코드로는 `a[i-1]`, `b[j-1]`)가 같으면 둘 다 고릅니다: `d[i-1][j-1] + 1`. 다르면 둘 중 하나는 안 쓰는 것이니 `d[i-1][j]` 와 `d[i][j-1]` 가운데 큰 쪽입니다.',
      '''
import sys

def main():
    data = sys.stdin.read().split()
    if not data:
        return
    a, b = data
    d = [[0] * (len(b) + 1) for _ in range(len(a) + 1)]   # 0글자인 줄과 칸은 0
    for i in range(1, len(a) + 1):
        for j in range(1, len(b) + 1):
            #< 글자가 같을 때와 다를 때로 나눠 d[i][j] 구하기 | pass
            if a[i - 1] == b[j - 1]:
                d[i][j] = d[i - 1][j - 1] + 1
            else:
                d[i][j] = max(d[i - 1][j], d[i][j - 1])
            #>
    for row in d:
        print(*row)

main()
''',
      'O(두 길이의 곱). 길이가 1만씩이면 1억 칸이라 파이썬으로는 느리다\n글자 대신 줄을 견주면 diff 가 된다. 공통 부분열에 든 줄은 그대로 둔 줄이고 나머지가 지우거나 넣은 줄이다',
      'logs dogs\n',
      '''
def cases():
    r = random.Random(1)
    def w(n, k): return ''.join(r.choice('abcdefgh'[:k]) for _ in range(n))
    return ['a a\\n', 'a b\\n', 'abc cba\\n', 'x xxxx\\n', w(8, 3) + ' ' + w(6, 3) + '\\n', w(20, 2) + ' ' + w(25, 2) + '\\n', w(30, 8) + '\\n' + w(30, 8) + '\\n']
''',
      '''
import sys
from bisect import bisect_left
s = sys.stdin.read().split()
if s:
    a, b = s
    def lcs(x, y):  # 가장 긴 증가 부분열로
        t = []
        for c in x:
            for j in [j for j in range(len(y) - 1, -1, -1) if y[j] == c]:
                k = bisect_left(t, j); t[k:k + 1] = [j]
        return len(t)
    for i in range(len(a) + 1): print(*[lcs(a[:i], b[:j]) for j in range(len(b) + 1)])
''', why='o, g, s 세 글자가 공통이라 맨 끝이 3 입니다')

first(b, chk, 'edit_steps', '몇 번 고치면 같아질까',
      '사용자가 친 명령과 등록된 명령이 주어집니다. 한 번에 **글자 하나를 넣거나, 지우거나, 다른 글자로 바꿀** 수 있습니다. 친 명령을 등록된 명령으로 만드는 가장 적은 횟수(편집 거리)를 구해, 가장 가까운 등록 명령과 그 횟수를 빈칸으로 띄워 출력하세요. 횟수가 같으면 먼저 나온 명령입니다.\n\n입력 첫 낱말이 사용자가 친 명령, 나머지가 등록된 명령들입니다. 명령을 고르는 부분은 써 두었으니 거리를 구하는 함수의 가운데만 채우세요.\n\n입력 크기: 등록된 명령 1개 이상 30개 이하, 길이 1 이상 20 이하',
      '표 `d[i][j]` 는 "a 의 앞 i 글자를 b 의 앞 j 글자로 만드는 가장 적은 횟수" 입니다. 마지막 글자가 같으면 `d[i-1][j-1]` 그대로입니다. 다르면 바꾸기 `d[i-1][j-1]`, 지우기 `d[i-1][j]`, 넣기 `d[i][j-1]` 가운데 가장 작은 것에 1 을 더합니다.',
      '''
import sys

def distance(a, b):
    d = [[0] * (len(b) + 1) for _ in range(len(a) + 1)]
    for i in range(len(a) + 1):
        d[i][0] = i                    # 모두 지우기
    for j in range(len(b) + 1):
        d[0][j] = j                    # 모두 넣기
    for i in range(1, len(a) + 1):
        for j in range(1, len(b) + 1):
            #< 마지막 글자가 같을 때와 다를 때로 나눠 d[i][j] 구하기 | pass
            if a[i - 1] == b[j - 1]:
                d[i][j] = d[i - 1][j - 1]
            else:
                d[i][j] = min(d[i - 1][j - 1], d[i - 1][j], d[i][j - 1]) + 1
            #>
    return d[len(a)][len(b)]

def main():
    words = sys.stdin.read().split()
    if not words:
        return
    typed = words[0]
    best = min(words[1:], key=lambda w: distance(typed, w))   # 같으면 먼저 나온 것
    print(best, distance(typed, best))

main()
''',
      '한 쌍에 O(두 길이의 곱)\n앞 문제와 표 모양은 같고, 0글자 줄과 칸의 처음 값과 점화식만 다르다. 처음 값을 0 으로 두면 답이 너무 작게 나온다',
      'comit\ncheckout commit config clone\n',
      '''
def cases():
    r = random.Random(2)
    def w(m): return ''.join(r.choice('abcd') for _ in range(r.randint(1, m)))
    return ['a a\\n', 'a b\\n', 'abc xabc abcx abx\\n', 'status stats start statsu\\n', 'aaaa b\\n', 'zz abcdefg hijk\\n'] + [w(20) + '\\n' + ' '.join(w(20) for _ in range(30)) + '\\n' for _ in range(5)]
''',
      '''
import sys
from functools import lru_cache
@lru_cache(None)
def f(a, b):
    if not a or not b: return len(a) + len(b)
    if a[0] == b[0]: return f(a[1:], b[1:])
    return 1 + min(f(a[1:], b[1:]), f(a[1:], b), f(a, b[1:]))
w = sys.stdin.read().split()
if w:
    d, i = min((f(w[0], x), i) for i, x in enumerate(w[1:]))
    print(w[1 + i], d)
''', why='comit 에 m 하나를 넣으면 commit 입니다. clone 이나 config 로 만들려면 더 많이 고쳐야 합니다')

first(b, chk, 'no_repeat', '이웃과 다른 구역에 두기',
      '서버 n 대를 차례로 구역 A, B, C 중 하나에 둡니다. 서버마다 구역별 비용이 다릅니다. **바로 앞 서버와 같은 구역에는 둘 수 없을 때** 비용 합의 최솟값을 출력하세요.\n\n서버 i 까지의 가장 싼 합 하나만 적어 두면 부족합니다. 다음 서버가 어디에 갈 수 있는지 알려면 **마지막 서버를 어디 뒀는지**가 필요하기 때문입니다. 그래서 `best` 에 값을 세 개 둡니다: 마지막 서버가 A, B, C 일 때의 가장 싼 합입니다.\n\n입력 첫 줄은 n, 다음 n 줄은 A, B, C 의 비용입니다.\n\n입력 크기: 1 ≤ n ≤ 1,000, 비용은 0 이상 1,000 이하',
      '새 서버를 A 에 두려면 앞 서버는 B 나 C 였습니다. 그러니 `best` 의 그 두 값 중 작은 것에 이번 비용을 더합니다. B 와 C 도 같은 모양입니다. `best` 를 하나씩 바로 고치면 뒤의 계산이 새 값을 쓰게 되니 `new` 에 따로 담으세요.',
      '''
import sys

def main():
    data = list(map(int, sys.stdin.read().split()))
    if not data:
        return
    n = data[0]
    rows = [data[1 + 3 * i:4 + 3 * i] for i in range(n)]
    best = rows[0]                     # 첫 서버를 A, B, C 에 뒀을 때
    for row in rows[1:]:
        new = [0, 0, 0]
        #< new[0], new[1], new[2] 를 best 와 row 로 구하기
        new[0] = min(best[1], best[2]) + row[0]
        new[1] = min(best[0], best[2]) + row[1]
        new[2] = min(best[0], best[1]) + row[2]
        #>
        best = new
    print(min(best))

main()
''',
      'O(n x 구역 수²)\n식이 세워지지 않으면 상태에 정보를 하나 더 넣어 본다. 여기서는 "마지막에 고른 것" 이 그 정보다',
      '3\n1 5 6\n1 9 4\n7 2 3\n',
      '''
def cases():
    r = random.Random(3)
    def g(n, m): return '%d\\n' % n + ''.join('%d %d %d\\n' % tuple(r.randint(0, m) for _ in range(3)) for _ in range(n))
    return ['1\\n5 3 4\\n', '2\\n1 9 9\\n1 9 9\\n', '3\\n0 0 0\\n0 0 0\\n0 0 0\\n', g(4, 9), g(8, 9), g(50, 100), g(1000, 1000)]
''',
      '''
import sys, heapq
d = list(map(int, sys.stdin.read().split()))
if d:
    n, h, seen = d[0], [(0, 0, -1)], set()
    while h:
        s, i, p = heapq.heappop(h)
        if i == n: print(s); break
        if (i, p) in seen: continue
        seen.add((i, p))
        for k in range(3):
            if k != p: heapq.heappush(h, (s + d[1 + 3 * i + k], i + 1, k))
''', why='A, C, B 로 두면 1 + 4 + 2 = 7 입니다. 둘째 서버의 가장 싼 A 는 첫 서버와 같아 쓸 수 없습니다')

if __name__ == '__main__':
    preview(b)
