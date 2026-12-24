import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from algo_fn import jfn
# 세트 1801: 알고리즘 단원 131(해시) 첫 실습 3개. 이론 1152 와 실습 1153 사이.
b = SetBuilder(1801, '해시 첫 실습: 글자 세기, 혼자인 글자 찾기, 같은 것끼리 묶기',
               '딕셔너리로 하는 세 가지 기본 동작을 핵심 줄만 채워 봅니다. 열쇠마다 개수를 세고, 센 것을 보고 다시 훑고, 열쇠마다 목록을 만들어 묶습니다. 뒤의 해시 문제는 거의 모두 이 셋을 섞은 것입니다.',
               'linux', '알고리즘', 131, 131, '🌱',
               [{"title": "Python: Mapping Types — dict", "url": "https://docs.python.org/3/library/stdtypes.html#mapping-types-dict"},
                {"title": "Wikipedia: Hash table", "url": "https://en.wikipedia.org/wiki/Hash_table"}], 1801)
b.use_case = '목록을 여러 번 훑지 않고 한 번만 훑으며 세고, 찾고, 묶는 코드를 쓸 수 있어요.'

jfn(b, 'same_letters', '글자를 섞으면 같아질까', 'a, b',
    r'''
두 글자열 `a` 와 `b` 가 있습니다. a 의 글자 **순서만 바꿔서** b 를 만들 수 있으면 `True`, 없으면 `False` 를 반환하세요.
''', r'''
1 ≤ `a`, `b` 의 길이 ≤ 50,000 (영어 소문자)
''',
    [('listen', 'silent'),
     ('aab', 'abb')],
    ['두 쪽 모두 e, i, l, n, s, t 가 하나씩이라 `True` 입니다.',
     'a 가 두 번과 한 번으로 달라 `False` 입니다.'],
    'a 를 훑으며 글자마다 1 을 더하고, b 를 훑으며 1 을 빼세요. 모두 짝이 맞으면 전부 0 이 됩니다. `count.get(c, 0)` 은 c 가 없을 때 0 을 줍니다.',
    r'''
def solution(a, b):
    count = {}                              # 글자 -> 남은 개수
    for c in a:
        #< a 의 글자마다 개수를 1 늘리기 | pass
        count[c] = count.get(c, 0) + 1
        #>
    for c in b:
        #< b 의 글자마다 개수를 1 줄이기 | pass
        count[c] = count.get(c, 0) - 1
        #>
    return all(n == 0 for n in count.values())
''', r'''
O(n). 정렬해서 견주면 O(n log n), 글자를 하나씩 찾아 지우면 O(n^2) 이다
Counter(a) == Counter(b) 한 줄로도 된다
''',
    r'''
def args(r):
    out = [('a', 'a'), ('a', 'b'), ('ab', 'a'), ('a', 'aa'), ('abc', 'cab')]
    for n in (5, 20, 200):
        s = [r.choice('abcd') for _ in range(n)]; t = s[:]; r.shuffle(t); out += [(''.join(s), ''.join(t)), (''.join(s), ''.join(t[:-1] + ['e']))]
    return out
''', r'''
def slow(a, b):
    b = list(b)
    for c in a:
        if c not in b: return False
        b.remove(c)
    return not b
''')

jfn(b, 'first_alone', '처음으로 혼자인 글자', 'text',
    r'''
글자열 `text` 에서 **딱 한 번만** 나온 글자 가운데 가장 앞에 있는 것의 자리(0 부터)를 반환하세요. 그런 글자가 없으면 -1 입니다.
''', r'''
1 ≤ `text` 의 길이 ≤ 100,000 (영어 소문자)
''',
    [('noon at'.replace(' ', ''),),
     ('abab',)],
    ['`noonat` 에서 n 과 o 는 두 번씩 나오고 a 가 처음으로 혼자라 `4` 입니다.',
     'a 와 b 가 모두 두 번이라 `-1` 입니다.'],
    '앞에서부터 보면서는 그 글자가 뒤에 또 나올지 알 수 없습니다. 그래서 **두 번** 훑습니다. 처음에는 개수를 모두 세고, 다시 앞에서부터 보며 개수가 1 인 첫 자리를 찾습니다.',
    r'''
def solution(text):
    count = Counter(text)                   # 글자 -> 나온 횟수
    for i, c in enumerate(text):
        #< 개수가 1 인 첫 글자의 자리를 반환하기 | pass
        if count[c] == 1:
            return i
        #>
    return -1
''', r'''
두 번 훑어도 O(n). 글자마다 text.count 를 부르면 O(n^2) 이다
"먼저 모두 세고, 다시 훑으며 고른다" 는 아주 자주 쓰는 꼴이다
''',
    r'''
def args(r): return [('a',), ('aa',), ('aab',), ('baa',), ('abcabcd',)] + [(''.join(r.choice(abc) for _ in range(n)),) for n, abc in ((6, 'abc'), (12, 'abcdef'), (40, 'abcdefghijklmnopqrstuvwxyz'), (60, 'abcdefghijklmnopqrstuvwxyz'), (500, 'ab'))]
''', r'''
def slow(t):
    for i in range(len(t)):
        if all(t[i] != t[j] for j in range(len(t)) if j != i): return i
    return -1
''')

jfn(b, 'group_hosts', '앞 이름이 같은 서버끼리 묶기', 'hosts',
    r'''
서버 이름이 `hosts` 에 `web-01` 처럼 있습니다. `-` **앞의 이름이 같은 것끼리** 묶어 목록의 목록으로 반환하세요.

묶음은 처음 나온 순서대로, 묶음 안의 서버도 나온 순서대로 둡니다.
''', r'''
1 ≤ `hosts` 의 길이 ≤ 50,000
이름마다 `-` 는 하나이고, 앞뒤에 글자가 하나 이상 있습니다
''',
    [(['web-01', 'db-01', 'web-02', 'mq-01', 'db-02'],),
     (['a-1'],)],
    ['앞 이름이 web, db, mq 순서로 처음 나와 세 묶음이 됩니다.',
     '하나뿐이라 묶음도 하나입니다.'],
    '앞 이름을 열쇠로, 서버 목록을 값으로 하는 딕셔너리를 만드세요. 처음 보는 열쇠면 빈 목록부터 넣고, 그다음은 언제나 끝에 붙입니다. 파이썬의 딕셔너리는 넣은 순서를 기억합니다.',
    r'''
def solution(hosts):
    groups = {}                             # 앞 이름 -> 서버 목록
    for host in hosts:
        kind = host.split('-')[0]
        #< 처음 보는 이름이면 빈 목록을 만들고, 그 목록에 host 붙이기 | pass
        if kind not in groups:
            groups[kind] = []
        groups[kind].append(host)
        #>
    return list(groups.values())
''', r'''
O(n). defaultdict(list) 를 쓰면 처음 보는 열쇠를 검사하는 줄이 필요 없다
무엇을 열쇠로 삼을지만 바꾸면 날짜별, 상태별, 글자를 정렬한 것별로도 묶을 수 있다
''',
    r'''
def args(r): return [(['a-1', 'ab-1', 'a-2'],), (['x-1', 'x-1'],)] + [([r.choice(['web', 'db', 'mq', 'we', 'api'][:k]) + '-%02d' % r.randint(1, 30) for _ in range(n)],) for n, k in ((5, 2), (12, 4), (60, 5), (300, 5))]
''', r'''
def slow(h):
    out = []
    for x in h:
        for g in out:
            if g[0][:g[0].index('-')] == x[:x.index('-')]: g.append(x); break
        else: out.append([x])
    return out
''')

b.choice('생각해 보기: 100만 번 물어볼 것인가, 한 번 훑을 것인가',
         '사용자 100만 명의 목록 `users` 와 주문 100만 건이 있습니다. 주문마다 사용자의 등급을 붙이려고 `for u in users: if u["id"] == order["user"]` 로 찾았습니다. 한 건에 0.05초면 끝나는데 무엇이 문제일까요?',
         '한 건에 0.05초를 100만 번 하면 며칠일까요?',
         ['한 건은 빨라도 전체는 반나절이 넘는다', '주문이 사용자보다 많으면 틀린 답이 나온다', '한 건에 0.05초면 전체도 몇 초면 끝난다', '사용자 목록을 정렬하지 않아 찾지 못한다'], 0,
         '0.05초 × 100만 = 5만 초, 약 14시간입니다. 먼저 `{id: 사용자}` 딕셔너리를 한 번 만들면(1초 안팎) 그 뒤로는 주문마다 바로 찾습니다. 화면 하나에서 시험할 때는 빨라 보이는 코드가 배치에서 터지는 까닭입니다. **안쪽에서 찾는 일이 있으면 바깥이 몇 번 도는지**를 함께 보세요. 데이터베이스에서 목록을 가져온 뒤 하나마다 다시 질의하는 실수도 모양이 같습니다.')

if __name__ == '__main__':
    preview(b)
