import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from algo_kit import first
# 세트 1347: 알고리즘 단원 213(문자열 찾기) 첫 실습 3개. 이론 1329 와 실습 1763 사이.
# 겹침: 1763 은 KMP·회문·접미사 배열·아호코라식을 큰 입력으로. 여기는 단순 검색의 비교 횟수, 실패 함수 표, 구르는 해시 값 자체.
b = SetBuilder(1347, '문자열 찾기 첫 실습: 단순 검색, 실패 함수, 구르는 해시',
               '글에서 낱말을 찾는 방법을 단순한 것부터 만듭니다. 한 칸씩 밀며 비교하는 검색이 몇 번 비교하는지 세고, KMP 의 실패 함수 표를 채우고, 한 글자 밀 때 해시를 새로 구하지 않고 고치는 구르는 해시를 씁니다. 핵심 몇 줄만 채우면 됩니다.',
               'linux', '알고리즘', 213, 213, '🔎',
               [{"title": "Wikipedia: Knuth–Morris–Pratt algorithm", "url": "https://en.wikipedia.org/wiki/Knuth%E2%80%93Morris%E2%80%93Pratt_algorithm"},
                {"title": "Wikipedia: Rolling hash", "url": "https://en.wikipedia.org/wiki/Rolling_hash"}], 1347)
b.use_case = 'grep 이나 편집기의 찾기가 어떻게 빠른지, 백업 도구가 바뀐 조각을 어떻게 찾는지 원리를 알고 쓸 수 있어요.'

first(b, chk, 'naive_find', '한 칸씩 밀며 찾기',
      '글에서 낱말이 나오는 자리를 모두 찾습니다. 낱말을 글의 0번 자리부터 한 칸씩 밀어 놓고, 앞 글자부터 차례로 비교하다 **다르면 바로 멈춥니다**. 첫 줄에 나온 자리들을(없으면 `-1`), 둘째 줄에 글자를 **비교한 횟수**를 출력하세요. 다른 글자를 만난 비교도 한 번으로 셉니다. 겹쳐 나온 것도 모두 찾습니다.\n\n입력은 빈칸 없는 글과 낱말입니다.\n\n입력 크기: 글 1,000자 이하, 낱말은 글보다 길지 않음',
      '자리 i 마다 j 를 0 부터 늘리며 `text[i + j]` 와 `word[j]` 를 비교합니다. 비교할 때마다 먼저 `count` 를 늘리고, 다르면 `break` 합니다. 끝까지 같았는지는 같은 글자 수가 낱말 길이와 같은지로 알 수 있습니다.',
      '''
import sys

def main():
    data = sys.stdin.read().split()
    if not data:
        return
    text, word = data
    found, count = [], 0
    for i in range(len(text) - len(word) + 1):
        same = 0                       # 이 자리에서 같은 글자 수
        #< 앞 글자부터 비교하며 count 와 same 을 고치고, 다르면 멈추기
        for j in range(len(word)):
            count += 1
            if text[i + j] != word[j]:
                break
            same += 1
        #>
        if same == len(word):
            found.append(i)
    print(*found if found else [-1])
    print(count)

main()
''',
      '보통 글에서는 첫 글자에서 거의 갈려 글 길이만큼만 비교한다\n나쁜 경우 O(글 x 낱말)이다. aaaa…ab 에서 aaab 를 찾으면 자리마다 끝까지 비교한다. 이 낭비를 없애는 것이 KMP 다',
      'abababc abab\n',
      '''
def cases():
    r = random.Random(1)
    def g(n, m, k): return ''.join(r.choice('abc'[:k]) for _ in range(n)) + ' ' + ''.join(r.choice('abc'[:k]) for _ in range(m)) + '\\n'
    return ['a a\\n', 'a b\\n', 'abc abc\\n', 'aaaaaa aa\\n', 'a' * 999 + 'b ' + 'a' * 30 + 'b\\n', g(20, 3, 2), g(200, 4, 2), g(1000, 5, 3)]
''',
      '''
import sys, os
d = sys.stdin.read().split()
if d:
    t, w = d; f = [i for i in range(len(t)) if t.startswith(w, i)]
    print(*f or [-1])
    print(sum(min(len(w), len(os.path.commonprefix([t[i:], w])) + 1) for i in range(len(t) - len(w) + 1)))
''', why='0번과 2번에서 나옵니다. 0번 4번, 1번 1번, 2번 4번, 3번 1번으로 모두 10번 비교합니다')

first(b, chk, 'failure_table', '실패 함수 표 채우기',
      '낱말의 각 자리 i 까지의 앞부분 `word[0..i]` 에서, **앞머리와 꼬리가 같은 가장 긴 길이**를 차례로 출력하세요. 전체 자신은 빼고 셉니다. `abab` 라면 앞머리 `ab` 와 꼬리 `ab` 가 같아 2 입니다.\n\nKMP 는 글자가 어긋났을 때 이 표를 보고 "이미 맞은 앞머리" 부터 이어서 비교합니다. 그래서 글을 되돌아가지 않습니다.\n\n입력은 낱말 하나입니다.\n\n입력 크기: 1자 이상 1,000자 이하',
      '바로 앞 자리의 길이 `k` 에서 시작합니다. 새 글자 `word[i]` 가 `word[k]` 와 같으면 k 를 하나 늘립니다. 다르면 **더 짧은 후보** `fail[k - 1]` 로 줄여 다시 비교하고, k 가 0 이 되면 그만둡니다.',
      '''
import sys

def main():
    data = sys.stdin.read().split()
    if not data:
        return
    word = data[0]
    fail = [0] * len(word)
    k = 0                              # 지금 맞아 있는 앞머리의 길이
    for i in range(1, len(word)):
        #< 어긋나는 동안 k 를 줄이고, 같으면 k 를 하나 늘려 적기 | pass
        while k > 0 and word[i] != word[k]:
            k = fail[k - 1]
        if word[i] == word[k]:
            k += 1
        fail[i] = k
        #>
    print(*fail)

main()
''',
      'O(낱말 길이). k 는 한 글자에 많아야 1 늘고, 줄어드는 횟수는 늘어난 횟수를 넘지 못한다\nif 대신 while 인 까닭: 한 번 줄인 후보도 어긋날 수 있다. aaab 의 마지막 글자에서 k 는 2, 1, 0 으로 두 번 줄어든다',
      'ababaca\n',
      '''
def cases():
    r = random.Random(2)
    return ['a\\n', 'aa\\n', 'ab\\n', 'aaab\\n', 'aabaaa\\n', 'abcabcabc\\n', 'aabaabaaa\\n', 'a' * 1000 + '\\n'] + [''.join(r.choice('ab') for _ in range(n)) + '\\n' for n in (12, 60, 300)]
''',
      '''
import sys
d = sys.stdin.read().split()
if d:
    w = d[0]
    print(*[next(k for k in range(i, -1, -1) if w[:k] == w[i + 1 - k:i + 1]) for i in range(len(w))])
''', why='ababa 까지는 앞머리 aba 와 꼬리 aba 가 같아 3 이고, c 가 오면 맞는 앞머리가 없어 0 입니다')

first(b, chk, 'rolling', '구르는 해시',
      '글에서 길이 k 인 조각마다 해시를 차례로 출력하세요. 글자의 값은 a = 1, b = 2, … z = 26 이고, 조각의 해시는 왼쪽 글자부터 `h = (h × 31 + 값) % 10007` 을 되풀이한 것입니다.\n\n첫 조각만 처음부터 계산하고, 다음부터는 **빠지는 글자를 빼고 들어오는 글자를 더해** 고치세요.\n\n입력 첫 낱말은 k, 둘째 낱말은 영어 소문자 글입니다.\n\n입력 크기: 1 ≤ k ≤ 글 길이 ≤ 2,000',
      '맨 왼쪽 글자는 31 이 k - 1 번 곱해져 있습니다. 그 값 `top = 31 의 (k-1) 제곱` 은 써 두었습니다. `h` 에서 `빠지는 값 × top` 을 빼고, 31 을 곱하고, 들어오는 값을 더한 뒤 10007 로 나눈 나머지를 남깁니다.',
      '''
import sys

MOD = 10007

def main():
    data = sys.stdin.read().split()
    if not data:
        return
    k = int(data[0])
    v = [ord(c) - 96 for c in data[1]]   # a=1 ... z=26
    top = pow(31, k - 1, MOD)
    h = 0
    for x in v[:k]:
        h = (h * 31 + x) % MOD
    out = [h]
    for i in range(k, len(v)):
        #< v[i-k] 를 빼고 v[i] 를 넣어 h 고치기 | pass
        h = ((h - v[i - k] * top) * 31 + v[i]) % MOD
        #>
        out.append(h)
    print(*out)

main()
''',
      '조각마다 O(1) 이라 글 전체가 O(글 길이). 조각마다 새로 구하면 O(글 x k)\n해시가 같아도 글자가 다를 수 있으니(충돌) 찾기에 쓸 때는 같은 자리만 실제 글자로 확인한다. 실제로는 훨씬 큰 나누는 수를 쓴다\n파이썬의 % 는 음수에서도 0 이상을 준다. 다른 언어에서는 나누는 수를 한 번 더해야 한다',
      '2 abcab\n',
      '''
def cases():
    r = random.Random(3)
    def g(k, n): return '%d %s\\n' % (k, ''.join(r.choice('abcxyz') for _ in range(n)))
    return ['1 a\\n', '1 az\\n', '3 zzz\\n', '3 zzzzz\\n', g(4, 10), g(20, 200), g(500, 2000)]
''',
      '''
import sys
d = sys.stdin.read().split()
if d:
    k, s = int(d[0]), d[1]
    print(*[sum((ord(c) - 96) * 31 ** (k - 1 - j) for j, c in enumerate(s[i:i + k])) % 10007 for i in range(len(s) - k + 1)])
''', why='ab 는 1 × 31 + 2 = 33 입니다. 마지막 ab 도 33 이라 같은 조각임을 해시로 알아챕니다')

if __name__ == '__main__':
    preview(b)
