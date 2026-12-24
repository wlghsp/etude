import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from algo_fn import jfn
# 세트 1793: 알고리즘 단원 213(문자열 검색) 대표 유형. 1347 뒤, 1763 앞.
b = SetBuilder(1793, '문자열 대표 유형: 돌려서 같은가, 두 번 이상 나온 조각, 앞과 뒤가 겹치는 길이, 앞에 붙여 회문 만들기',
               '실패 함수와 구르는 해시를 검색 말고 다른 데 써 봅니다. 글자열을 돌려 같아지는지, 같은 길이의 조각이 두 번 이상 나오는지, 앞부분이면서 뒷부분인 길이는 무엇인지, 가장 적게 붙여 회문을 만드는 법을 풉니다.',
               'linux', '알고리즘', 213, 213, '🔤',
               [{"title": "Wikipedia: Knuth–Morris–Pratt algorithm", "url": "https://en.wikipedia.org/wiki/Knuth%E2%80%93Morris%E2%80%93Pratt_algorithm"},
                {"title": "Wikipedia: Rolling hash", "url": "https://en.wikipedia.org/wiki/Rolling_hash"}], 1793)
b.use_case = '긴 로그나 기록에서 되풀이되는 조각과 겹치는 부분을, 글자를 처음부터 다시 견주지 않고 찾을 수 있어요.'

b.choice('이미 읽은 글자를 다시 읽지 않는 까닭',
         '`aaaaab` 를 찾는데 다섯 글자까지 맞고 여섯 번째에서 틀렸습니다. 단순한 방법은 한 칸 밀고 **처음부터 다시** 견줍니다. 이때 다시 읽는 글자에 대해 우리가 이미 아는 것은 무엇인가요?',
         '방금 다섯 글자가 맞았다는 것은 글의 그 다섯 글자가 무엇이라는 뜻인가요?',
         ['그 글자들이 모두 a 라는 것', '그 뒤에 b 가 온다는 것', '글 전체에 답이 없다는 것', '아무것도 알 수 없다'], 0,
         '맞은 만큼은 **찾는 글자열과 똑같으니** 글을 다시 보지 않아도 압니다. 그래서 얼마나 밀지는 글이 아니라 **찾는 글자열만 보고** 미리 계산해 둘 수 있습니다. 그 표가 KMP 의 실패 함수입니다. 실패했을 때 버리는 정보가 무엇인지 묻는 것이 빠른 알고리즘을 찾는 좋은 방법입니다.')

jfn(b, 'turned_same', '돌려서 같은 글자열인가', 'a, b',
    r'''
고리 모양 버퍼 두 개를 각각 아무 데서나 읽기 시작해 `a` 와 `b` 를 얻었습니다. `a` 의 **앞부분을 떼어 뒤에 붙여**(떼지 않아도 됨) `b` 를 만들 수 있으면 `True`, 없으면 `False` 를 반환하세요.
''', r'''
1 ≤ `a`, `b` 의 길이 ≤ 100,000 (영어 소문자)
''',
    [('abcde', 'cdeab'),
     ('aab', 'abb')],
    ['앞의 ab 를 떼어 뒤에 붙이면 cdeab 라 `True` 입니다.',
     '돌려도 글자의 개수는 그대로인데 b 의 수가 달라 `False` 입니다.'],
    'a 를 **두 번 이어 붙인** 글자열에는 a 를 돌린 모든 모양이 들어 있습니다. 그러니 길이가 같은지 보고, `a + a` 안에 b 가 있는지 찾으면 됩니다. 파이썬의 `in` 을 써도 되고, KMP 로 직접 찾아 보면 더 좋습니다.',
    r'''
def solution(a, b):
    if len(a) != len(b):
        return False
    fail = [0] * len(b)                     # b 의 실패 함수
    k = 0
    for i in range(1, len(b)):
        while k and b[i] != b[k]:
            k = fail[k - 1]
        if b[i] == b[k]:
            k += 1
        fail[i] = k
    k = 0
    for c in a + a:                         # a 를 두 번 이은 글에서 b 찾기
        while k and c != b[k]:
            k = fail[k - 1]
        if c == b[k]:
            k += 1
        if k == len(b):
            return True
    return False
''', r'''
O(n). return len(a) == len(b) and b in a + a 한 줄과 같은 답이다
한 칸씩 돌려 보며 견주면, 거의 같은 글자로 된 입력에서 O(n^2) 이 된다
''',
    r'''
def args(r):
    out = [('a', 'a'), ('a', 'b'), ('ab', 'aba'), ('abab', 'baba'), ('aaab', 'aaba')]
    for n in (5, 9, 30, 200):
        s = ''.join(r.choice('ab') for _ in range(n)); k = r.randrange(n); t = s[k:] + s[:k]
        i = r.randrange(n); out += [(s, t), (s, t[:i] + ('b' if t[i] == 'a' else 'a') + t[i + 1:])]
        u = list(s); r.shuffle(u); out.append((s, ''.join(u)))
    return out
''', r'''
def slow(a, b):
    if len(a) != len(b): return False
    for k in range(len(a)):
        if all(a[(k + i) % len(a)] == b[i] for i in range(len(b))): return True
    return False
''', r'''
def big_args(r):
    n = 100000; return ('a' * (n // 2) + 'b' + 'a' * (n // 2 - 1), 'a' * (n - 2) + 'bb')
''')

jfn(b, 'repeated_pieces', '두 번 이상 나온 조각', 'text, size',
    r'''
글자열 `text` 에서 길이가 `size` 인 **이어진 조각** 가운데 두 번 이상 나온 것을 모두 찾으세요. 겹쳐서 나온 것도 따로 셉니다.

그런 조각을 겹치지 않게 글자 순서로 담아 반환하세요.
''', r'''
1 ≤ `size` ≤ `text` 의 길이 ≤ 100,000
`size` ≤ 50
''',
    [('abcabcab', 3),
     ('aaaa', 2)],
    ['`abc` 는 0, 3 번째에서, `bca` 는 1, 4 번째에서, `cab` 는 2, 5 번째에서 시작해 두 번씩 나옵니다.',
     '`aa` 가 겹쳐서 세 번 나옵니다. 답에는 한 번만 담습니다.'],
    '모든 시작 자리의 조각을 하나씩 딕셔너리에 세면 됩니다. 두 자리씩 짝지어 견주면 너무 느립니다. 조각이 아주 길면 조각을 만드는 것도 부담이라, 한 칸 밀 때 앞 글자를 빼고 뒤 글자를 더하는 **구르는 해시**로 바꿉니다.',
    r'''
def solution(text, size):
    count = Counter(text[i:i + size] for i in range(len(text) - size + 1))
    return sorted(piece for piece, c in count.items() if c > 1)
''', r'''
O(n x size). 구르는 해시를 쓰면 자리마다 O(1) 로 줄어 size 가 커도 O(n) 이다
해시가 같다고 글자열이 같은 것은 아니니, 해시로 후보를 고른 뒤 한 번은 직접 견줘야 한다
''',
    r'''
def args(r): return [('a', 1), ('ab', 1), ('abab', 4)] + [(''.join(r.choice(abc) for _ in range(n)), k) for n, abc, k in ((12, 'ab', 3), (30, 'abc', 3), (200, 'abcd', 4), (1000, 'ab', 9))]
''', r'''
def slow(t, k):
    out = set()
    for i in range(len(t) - k + 1):
        for j in range(i + 1, len(t) - k + 1):
            if t[i:i + k] == t[j:j + k]: out.add(t[i:i + k])
    return sorted(out)
''', r'''
def big_args(r): return (''.join(r.choice('abcd') for _ in range(100000)), 9)
''')

b.choice('해시가 같으면 글도 같을까',
         '조각의 해시를 **0 ~ 9,999** 사이의 수로 만들었습니다. 서로 다른 조각이 몇 개쯤 모이면, 어느 둘의 해시가 우연히 같을 가능성이 절반을 넘을까요?',
         '생일이 같은 두 사람이 있을 가능성은 23명만 모여도 절반을 넘습니다. 1년은 365일인데도요.',
         ['120개쯤', '5,000개쯤', '10,000개쯤', '9,999개를 넘어야'], 0,
         '하나를 정해 두고 같은 것을 찾는 것이 아니라 **모든 두 개의 쌍**에서 하나만 겹쳐도 되기 때문입니다. 120개면 쌍이 약 7,000개입니다. 대략 가짓수의 제곱근 근처에서 겹치기 시작합니다. 그래서 32비트 해시(43억)도 8만 개쯤이면 위험하고, 견줄 것이 많으면 64비트 이상을 쓰거나 마지막에 글을 직접 견줍니다.')

jfn(b, 'border_lengths', '앞부분이면서 뒷부분인 길이', 'text',
    r'''
글자열 `text` 의 **앞 k 글자와 뒤 k 글자가 같은** 모든 길이 k 를 작은 것부터 담아 반환하세요. 전체 길이도 넣습니다.
''', r'''
1 ≤ `text` 의 길이 ≤ 200,000 (영어 소문자)
''',
    [('ababcababab',),
     ('abc',)],
    ['앞과 뒤가 ab(`2`), abab(`4`) 로 같고, 전체 `11` 도 같습니다.',
     '전체와 자기 자신만 같아 `3` 하나입니다.'],
    '실패 함수의 마지막 값은 "전체보다 짧으면서 앞부분이자 뒷부분인 **가장 긴** 길이" 입니다. 그다음으로 긴 것은 그 앞부분의 실패 함수 값입니다. 이렇게 0 이 될 때까지 따라가면 모두 나옵니다.',
    r'''
def solution(text):
    n = len(text)
    fail = [0] * n
    k = 0
    for i in range(1, n):
        while k and text[i] != text[k]:
            k = fail[k - 1]
        if text[i] == text[k]:
            k += 1
        fail[i] = k
    answer = []
    k = n
    while k:
        answer.append(k)
        k = fail[k - 1]                     # 그다음으로 긴 것
    return answer[::-1]
''', r'''
O(n). 길이마다 잘라서 견주면 a 만 이어진 글에서 n^2 / 2 글자를 읽는다
전체 길이에서 두 번째로 긴 길이를 뺀 값은 글이 되풀이되는 주기의 후보다
''',
    r'''
def args(r):
    out = [('a',), ('aa',), ('aaaa',), ('abab',), ('aabaa',), ('abacaba',)]
    for n in (6, 20, 60):
        s = ''.join(r.choice('ab') for _ in range(n)); out += [(s,), (s[:n // 2] + s[:n // 2],), (s * 3 + s[:2],)]
    return out
''', r'''
def slow(t):
    out = []
    for k in range(1, len(t) + 1):
        i = 0
        while i < k and t[i] == t[len(t) - k + i]: i += 1
        if i == k: out.append(k)
    return out
''', r'''
def big_args(r): return ('a' * 200000,)
''')

jfn(b, 'front_mirror', '앞에만 붙여 회문 만들기', 'text',
    r'''
글자열 `text` 의 **앞에만** 글자를 붙여 앞뒤로 읽어도 같은 글자열을 만들려 합니다. 만들 수 있는 가장 **짧은** 글자열을 반환하세요.
''', r'''
0 ≤ `text` 의 길이 ≤ 50,000 (영어 소문자)
''',
    [('aacecaaa',),
     ('abcd',)],
    ['앞의 aacecaa 가 이미 회문이라 남은 a 하나만 앞에 붙여 `aaacecaaa` 입니다.',
     '회문인 앞부분이 a 하나뿐이라 bcd 를 뒤집어 붙여 `dcbabcd` 입니다.'],
    '붙이는 글자를 가장 적게 하려면 text 의 **가장 긴 회문 앞부분**을 찾아야 합니다. 앞부분이 회문이라는 것은 뒤집은 글자열의 뒷부분과 같다는 뜻입니다. `text + "#" + 뒤집은 text` 의 실패 함수 마지막 값이 바로 그 길이입니다. `#` 이 왜 필요한지도 생각해 보세요.',
    r'''
def solution(text):
    back = text[::-1]
    s = text + '#' + back                   # # 이 없으면 text 보다 긴 길이가 나올 수 있다
    fail = [0] * len(s)
    k = 0
    for i in range(1, len(s)):
        while k and s[i] != s[k]:
            k = fail[k - 1]
        if s[i] == s[k]:
            k += 1
        fail[i] = k
    return back[:len(text) - fail[-1]] + text
''', r'''
O(n). 긴 앞부분부터 하나씩 뒤집어 견주면 O(n^2) 이다. 파이썬의 문자열 견주기가 빨라 이 크기에서는 그래도 통과할 수 있다
"앞부분이면서 뒷부분" 을 묻는 문제로 바꾸면 실패 함수 하나로 끝난다
''',
    r'''
def args(r): return [('',), ('a',), ('ab',), ('aba',), ('aabba',), ('abab',)] + [(''.join(r.choice('ab') for _ in range(n)),) for n in (6, 9, 14, 40)] + [('a' * 300 + 'b' + 'a' * 200,)]
''', r'''
def slow(t):
    for k in range(len(t) + 1):
        s = t[len(t) - k:][::-1] + t
        if all(s[i] == s[-1 - i] for i in range(len(s) // 2)): return s
''')

b.choice('찾는 글자열이 길수록 빠르다',
         '100만 글자에서 단어 하나를 찾습니다. 어떤 검색 방법은 단어의 **맨 끝 글자부터** 견주고, 글의 그 글자가 단어에 아예 없으면 단어 길이만큼 한 번에 건너뜁니다. 글의 글자 **대부분이 단어에 없는 글자**일 때, 단어가 5글자일 때와 50글자일 때 어느 쪽이 빠를까요?',
         '한 번 어긋날 때 건너뛰는 거리가 얼마인지 생각해 보세요.',
         ['50글자일 때가 더 빠르다', '5글자일 때가 더 빠르다', '늘 똑같이 100만 번 읽는다', '5글자일 때가 꼭 10배 빠르다'], 0,
         '거의 매번 50글자를 건너뛰어, 50글자마다 한 글자만 봐서 약 2만 글자로 끝납니다. **글을 다 읽지 않고도** 없다고 말할 수 있다는 뜻입니다. 보이어-무어 방법이고, `grep` 이 긴 낱말을 놀랄 만큼 빨리 찾는 까닭입니다. 로그에서 무언가를 찾을 때 짧은 낱말보다 길고 드문 글자열을 주는 편이 나은 이유이기도 합니다.')

if __name__ == '__main__':
    preview(b)
