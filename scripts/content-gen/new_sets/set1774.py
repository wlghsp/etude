import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from algo_fn import jfn
# 세트 1774: 알고리즘 단원 212(트라이) 첫 실습 3개. 이론 1328 과 실습 1762 사이.
# 겹침: 1762 는 자동 완성·비트 트라이·짧은 해시. 여기는 넣기·찾기·앞부분 세기의 뼈대.
b = SetBuilder(1774, '트라이 첫 실습: 글자마다 내려가며 넣고, 찾고, 세기',
               '트라이를 딕셔너리로 직접 만들어 봅니다. 글자마다 한 칸씩 내려가며 단어를 넣고 찾기, 지나간 단어 수를 적어 두어 앞부분 세기, 가장 짧은 어근에서 멈추기까지 핵심 몇 줄만 채우면 됩니다.',
               'linux', '알고리즘', 212, 212, '🌱',
               [{"title": "Wikipedia: Trie", "url": "https://en.wikipedia.org/wiki/Trie"}], 1774)
b.use_case = '자동 완성, 경로 규칙, 금지어 목록처럼 "앞부분이 같은 것" 을 다루는 코드를 직접 짜고 읽을 수 있어요.'

jfn(b, 'trie_words', '트라이에 넣고 찾기', 'words, queries',
    r'''
명령어 목록 `words` 를 트라이에 넣은 뒤, `queries` 의 글자열마다 목록에 **똑같은 단어가 있는지** 답합니다. 앞부분만 같은 것은 없는 것입니다.

질문마다 `True` 또는 `False` 를 담은 리스트를 반환하세요.
''', r'''
0 ≤ `words` 의 길이 ≤ 500
1 ≤ 글자열의 길이 ≤ 20 (영어 소문자)
''',
    [(['get', 'gem', 'git'], ['git', 'ge', 'gets']),
     ([], ['ls'])],
    ['- `git`: g, i, t 로 내려가고 끝 표시가 있어 `True`\n- `ge`: 내려갈 수는 있지만 끝 표시가 없어 `False`\n- `gets`: t 아래에 s 가 없어 `False`',
     '넣은 단어가 없어 `False` 입니다.'],
    '마디는 딕셔너리이고, 열쇠는 다음 글자, 값은 다음 마디입니다. 넣을 때는 글자가 없으면 빈 마디 `{}` 를 만들고 내려갑니다. 찾을 때는 글자가 없으면 그 자리에서 끝입니다. 다 내려왔어도 끝 표시 `END` 가 있어야 단어입니다.',
    r'''
END = '$'                              # 여기서 끝나는 단어가 있다는 표시

def solution(words, queries):
    root = {}
    for word in words:
        node = root
        for c in word:
            #< 글자 c 의 마디가 없으면 만들고, 그 마디로 내려가기 | pass
            if c not in node:
                node[c] = {}
            node = node[c]
            #>
        node[END] = True

    def find(word):
        node = root
        #< 글자마다 내려가고, 끝까지 갔으면 끝 표시가 있는지 반환하기 | return None
        for c in word:
            if c not in node:
                return False
            node = node[c]
        return END in node
        #>

    return [find(q) for q in queries]
''', r'''
넣기와 찾기 모두 단어의 길이만큼 걸리고, 단어가 몇 개인지와는 상관없다
''',
    r'''
def args(r):
    f = lambda k: ''.join(r.choice('ab') for _ in range(r.randint(1, k)))
    return [(['a'], ['a', 'aa', 'b']), (['aa'], ['a'])] + [([f(k) for _ in range(n)], [f(k) for _ in range(n + 5)]) for n, k in ((4, 3), (20, 5), (500, 9))]
''', r'''
def slow(w, q): return [any(x == y for y in w) for x in q]
''')

jfn(b, 'prefix_users', '앞부분이 같은 단어 수', 'names, prefixes',
    r'''
사용자 이름이 `names` 에 있습니다. `prefixes` 의 글자열마다 그것으로 **시작하는 이름이 몇 개**인지 세어 리스트로 반환하세요.

같은 이름이 두 번 있으면 둘로 셉니다. 이름 전체가 앞부분과 똑같은 것도 셉니다.
''', r'''
0 ≤ `names` 의 길이 ≤ 1,000
1 ≤ 글자열의 길이 ≤ 20 (영어 소문자)
''',
    [(['kim', 'kang', 'lee', 'kim'], ['k', 'kim', 'z']),
     (['a'], ['ab'])],
    ['- `k`: kim, kang, kim 으로 `3`\n- `kim`: 두 번 있어 `2`\n- `z`: 없어 `0`',
     '이름이 앞부분보다 짧아 `0` 입니다.'],
    '이름을 넣으며 내려갈 때 **지나간 마디마다** `count` 를 1씩 늘려 두면, 그 마디 아래에 있는 이름 수가 됩니다. 질문할 때는 앞부분을 따라 내려가 그 마디의 `count` 를 읽기만 하면 됩니다.',
    r'''
class Node:
    def __init__(self):
        self.next = {}                 # 글자 -> 마디
        self.count = 0                 # 이 마디를 지나간 이름 수

def solution(names, prefixes):
    root = Node()
    for name in names:
        node = root
        for c in name:
            if c not in node.next:
                node.next[c] = Node()
            node = node.next[c]
            #< 이 마디를 지나갔다고 적기
            node.count += 1
            #>

    answer = []
    for prefix in prefixes:
        node = root
        for c in prefix:
            node = node.next.get(c)
            if node is None:           # 내려갈 곳이 없다
                break
        #< 마디까지 갔으면 그 수를, 못 갔으면 0 을 answer 에 담기 | pass
        answer.append(node.count if node else 0)
        #>
    return answer
''', r'''
질문마다 앞부분의 길이만큼만 걸린다. 이름을 모두 견주면 질문마다 이름 수만큼 걸린다
''',
    r'''
def args(r):
    f = lambda k: ''.join(r.choice('abc') for _ in range(r.randint(1, k)))
    return [([], ['a']), (['ab', 'ab'], ['a', 'ab', 'abc'])] + [([f(k) for _ in range(n)], [f(k) for _ in range(n + 3)]) for n, k in ((5, 3), (40, 5), (1000, 8))]
''', r'''
def slow(names, ps): return [sum(x.startswith(p) for x in names) for p in ps]
''')

jfn(b, 'shortest_root', '가장 짧은 공통 이름으로 줄이기', 'groups, hosts',
    r'''
서버 이름을 묶음 이름으로 줄여 보여 주려 합니다. 묶음 이름이 `groups` 에, 서버 이름이 `hosts` 에 있습니다.

서버 이름이 어떤 묶음 이름으로 **시작하면** 그 묶음 이름으로 바꾸고, 맞는 것이 여럿이면 **가장 짧은 것**으로 바꿉니다. 맞는 것이 없으면 그대로 둡니다. 바꾼 이름을 차례로 담아 반환하세요.
''', r'''
0 ≤ `groups` 의 길이 ≤ 500
1 ≤ `hosts` 의 길이 ≤ 1,000
1 ≤ 이름의 길이 ≤ 20 (영어 소문자)
''',
    [(['web', 'we', 'db'], ['webseoul', 'dbmain', 'cache']),
     (['mail'], ['mai'])],
    ['- `webseoul`: `web` 과 `we` 중 짧은 `we`\n- `dbmain`: `db`\n- `cache`: 맞는 묶음이 없어 `cache` 그대로',
     '이름이 묶음 이름보다 짧아 `mai` 그대로입니다.'],
    '트라이를 따라 내려가다가 **처음 만난 끝 표시**가 가장 짧은 묶음입니다. 내려가기 전에 글자가 있는지 보고, 없으면 멈춥니다. `host[:i + 1]` 은 i 번째 글자까지의 앞부분입니다.',
    r'''
def solution(groups, hosts):
    root = {}
    for word in groups:
        node = root
        for c in word:
            node = node.setdefault(c, {})   # 없으면 빈 마디를 만들고 내려간다
        node['$'] = True                    # 묶음 이름의 끝

    def shorten(host):
        node = root
        #< 한 글자씩 내려가다 끝 표시를 만나면 거기까지의 앞부분을 반환하기
        for i, c in enumerate(host):
            if c not in node:
                break
            node = node[c]
            if '$' in node:
                return host[:i + 1]
        #>
        return host

    return [shorten(h) for h in hosts]
''', r'''
서버 이름마다 많아야 이름의 길이만큼 걸린다. 묶음이 몇 개든 같다
''',
    r'''
def args(r):
    f = lambda a, k: ''.join(r.choice('abc') for _ in range(r.randint(a, k)))
    return [([], ['a']), (['a'], ['a', 'ba']), (['ab', 'abc'], ['abcd'])] + [([f(2, k) for _ in range(n)], [f(1, k + 3) for _ in range(2 * n)]) for n, k in ((3, 3), (10, 4), (500, 9))]
''', r'''
def slow(g, hosts): return [min([x for x in g if h.startswith(x)], key=len, default=h) for h in hosts]
''')

b.choice('단어가 늘면 마디도 똑같이 늘까',
         '영어 소문자로 된 8글자 단어 **100만 개**를 트라이에 넣었습니다. 뿌리에서 **딱 세 칸** 내려온 층에는 마디가 많아야 몇 개 있을까요?',
         '세 칸 내려온 마디 하나는 "앞 세 글자" 하나와 같습니다. 앞 세 글자는 몇 가지나 있을 수 있나요?',
         ['17,576개', '1,000,000개', '3,000,000개', '78개'], 0,
         '앞 세 글자의 가짓수 26 × 26 × 26 = 17,576 을 넘을 수 없습니다. 단어가 1억 개가 되어도 이 층은 그대로입니다. 위쪽 층은 많은 단어가 **함께 쓰고**, 마디가 늘어나는 곳은 단어마다 갈라지는 아래쪽입니다. 그래서 앞부분이 비슷한 단어가 많을수록 트라이가 메모리를 아낍니다.')

if __name__ == '__main__':
    preview(b)
