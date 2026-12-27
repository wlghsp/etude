import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from algo_fn import jfn
# 세트 1841: 코딩 인터뷰 단원 222. 시간 제한 세트라 풀이는 맞히거나 마친 뒤에 보인다. docs/specs/spec_coding_interview.md
b = SetBuilder(1841, '모의 코딩 인터뷰 9 (45분, 2문제)',
               '45분 동안 두 문제를 힌트 없이 풉니다. 두 문제 모두 값이 서로를 가리키는 모양으로 주어집니다. 그림을 그리며 시작하세요. 옆에 면접관이 있다고 생각하고, 되물을 것과 방법을 소리 내어 말한 뒤 쓰세요. 맞히거나 마치면 풀이가 열립니다.',
               'linux', '코딩 인터뷰', 222, 1019, '🔗',
               [{"title": "Python 문서: 자료 구조", "url": "https://docs.python.org/ko/3/tutorial/datastructures.html"}], 1841)
b.time_limit = 45 * 60
b.use_case = '서로를 가리키며 이어진 자료를 만났을 때, 그림부터 그리고 차분하게 풀어 갈 수 있어요.'

jfn(b, 'weave_ends', '앞에서 하나, 뒤에서 하나', 'values',
    r'''
칸마다 값 하나와 **다음 칸**만 아는 줄이 있습니다. 첫 칸 `head` 만 받습니다.

줄을 **맨 앞, 맨 뒤, 앞에서 둘째, 뒤에서 둘째** … 차례로 다시 이으세요. 값을 고쳐 쓰지 말고 칸의 `next` 만 바꿉니다. `reorder(head)` 를 채우면 되고, 돌려줄 것은 없습니다. 맨 앞 칸은 그대로 맨 앞입니다.

`Solution` 은 `values` 로 줄을 만들고, `reorder` 를 부른 뒤, 이어진 차례대로 값을 읽어 반환합니다. 그대로 두세요. 채점은 이 반환값만 봅니다.
''', r'''
1 ≤ `values` 의 길이 ≤ 100,000
면접관의 조건: 추가 메모리는 거의 쓰지 않는다 (채점하지 않음)
''',
    [([1, 2, 3, 4, 5],),
     ([7, 8, 9, 6],)],
    ['1, 5, 2, 4 를 차례로 잇고 가운데 3 이 남습니다.',
     '7, 6, 8, 9 입니다. 칸이 짝수면 가운데 둘이 끝에 옵니다.'],
    '뒤에서부터 오려면 뒤쪽 절반의 화살표가 거꾸로여야 합니다. 가운데는 어떻게 찾나요?',
    r'''
class Node:
    def __init__(self, value):
        self.value = value
        self.next = None


def reorder(head):
    #< 화살표(next)만 바꿔 다시 잇는다 | pass
    slow = fast = head                       # 1. 가운데 찾기: 하나는 한 칸씩, 하나는 두 칸씩
    while fast.next and fast.next.next:
        slow = slow.next
        fast = fast.next.next

    back, slow.next = slow.next, None        # 2. 앞뒤로 끊고 뒤쪽을 뒤집기
    turned = None
    while back:
        rest = back.next                     # 화살표를 바꾸기 전에 다음 칸을 적어 둔다
        back.next = turned
        turned, back = back, rest

    front = head                             # 3. 하나씩 번갈아 끼우기
    while turned:
        after, rest = front.next, turned.next
        front.next, turned.next = turned, after
        front, turned = after, rest
    #>


def solution(values):
    head = tail = Node(values[0])
    for value in values[1:]:
        tail.next = Node(value)
        tail = tail.next
    reorder(head)
    answer = []
    while head and len(answer) <= len(values):    # 돌고 도는 줄이면 여기서 멈춘다
        answer.append(head.value)
        head = head.next
    return answer
''', r'''
시간 O(n), 추가 메모리 O(1)
인터뷰에서라면
- 세 가지 작은 일로 나눠 말한다. 가운데 찾기, 뒤집기, 번갈아 끼우기. 저마다 따로 확인할 수 있다
- 화살표를 바꾸기 전에 그 화살표가 가리키던 칸을 적어 둔다. 적지 않으면 뒤의 줄을 통째로 잃는다
- 쉬운 답: 칸을 모두 목록에 담고 양 끝에서 잇는다. 메모리 O(n). 먼저 이것을 말하고 줄여 가도 좋다
- 앞쪽 끝을 끊지 않으면 줄이 돌고 돌아 끝나지 않는다. 칸 한 개, 두 개일 때를 꼭 돌려 본다
''',
    r'''
def args(r): return [([1],), ([1, 2],), ([1, 2, 3],), ([5, 5, 5, 1],)] + [([r.randint(-99, 99) for _ in range(n)],) for n in (6, 7, 20, 51, 300)]
''', r'''
def slow(v):
    out = []
    while v:
        out.append(v[0]); v = v[1:]
        for last in v: pass                  # 뒤에서 하나 쓸 때마다 끝까지 걸어간다
        if v: out.append(last); v = v[:-1]
    return out
''', r'''
def big_args(r): return ([r.randint(-10 ** 6, 10 ** 6) for _ in range(100000)],)
''')

jfn(b, 'twin_branch', '어딘가에 똑같은 것이 또 있는 가지', 'nodes',
    r'''
나무의 마디가 `nodes` 에 있습니다. `nodes[i]` 는 `[이름, 왼쪽 마디, 오른쪽 마디]` 이고, 없으면 `-1` 입니다. 0 번이 맨 위입니다.

어떤 마디와 그 아래에 달린 **모두**를 합쳐 가지라고 합니다. 두 가지는 모양이 같고 같은 자리의 이름이 모두 같을 때 똑같습니다. 왼쪽과 오른쪽이 바뀌면 다른 가지입니다.

나무에 **둘 이상 있는 똑같은 가지** 가운데 가장 큰 것의 마디 수를 반환하세요. 그런 가지가 없으면 `0` 입니다.
''', r'''
1 ≤ `nodes` 의 길이 ≤ 50,000
이름은 영어 소문자 1 ~ 5 글자
맨 위에서 어느 마디까지든 300 걸음을 넘지 않음
''',
    [([['a', 1, 2], ['b', 3, 4], ['c', 5, -1], ['d', -1, -1], ['e', -1, -1], ['b', 6, 7], ['d', -1, -1], ['e', -1, -1]],),
     ([['a', 1, 2], ['b', 3, -1], ['b', -1, 4], ['c', -1, -1], ['c', -1, -1]],),
     ([['a', 1, -1], ['b', -1, -1]],)],
    ['1 번 가지와 5 번 가지가 모두 b 아래 왼쪽에 d, 오른쪽에 e 입니다. 마디가 셋이라 `3` 입니다.',
     '두 b 는 c 가 달린 쪽이 달라 서로 다릅니다. c 하나짜리 가지는 둘이라 `1` 입니다.',
     '똑같은 가지가 없어 `0` 입니다.'],
    '가지 하나를 다 설명하려면 무엇이 필요한가요? 왼쪽 가지와 오른쪽 가지가 전에 본 어느 것과 같은지 이미 안다면요?',
    r'''
def solution(nodes):
    numbers = {(): 0}                        # 가지의 모양 -> 번호. 똑같은 가지는 같은 번호를 받는다
    seen = set()
    best = 0

    def walk(i):                             # i 번 가지의 번호와 마디 수
        nonlocal best
        if i == -1:
            return 0, 0
        name, left, right = nodes[i]
        left_number, left_size = walk(left)
        right_number, right_size = walk(right)
        shape = (name, left_number, right_number)
        number = numbers.setdefault(shape, len(numbers))
        size = left_size + right_size + 1
        if number in seen:
            best = max(best, size)
        seen.add(number)
        return number, size

    walk(0)
    return best
''', r'''
시간 O(n), 메모리 O(n)
인터뷰에서라면
- 느린 답: 모든 두 마디를 골라 아래까지 견준다. 쌍이 12억 개다
- 첫 번째로 줄이기: 가지를 글자열로 적어 집합에서 찾는다. 좋은 답이지만 깊은 나무에서는 글자열이 길어진다
- 한 번 더: 아래 가지를 번호 하나로 바꾼다. 그러면 가지마다 (이름, 왼쪽 번호, 오른쪽 번호) 셋만 견주면 된다
- 글자열로 적을 때 빈자리를 빼먹으면 두 번째 예시의 두 b 가 같아진다
- 이어질 질문: "왼쪽과 오른쪽이 바뀐 것도 같다고 하면?" 두 번호를 작은 것부터 적는다
''',
    r'''
def mk(r, n, names, w, copy):
    t = [[r.choice(names), -1, -1]]; free = [(0, 1), (0, 2)]
    while len(t) < n:
        p, s = free.pop(r.randrange(max(0, len(free) - w), len(free))); src = r.randrange(len(t)) if r.random() < copy else -1
        todo = [(src, p, s)]; end = len(t)
        while todo:
            q, p, s = todo.pop(); i = len(t); t[p][s] = i; t.append([r.choice(names) if q < 0 else t[q][0], -1, -1])
            for k in (1, 2):
                c = t[q][k] if q >= 0 else -1
                if 0 <= c < end and len(t) < n + 40: todo.append((c, i, k))
                else: free.append((i, k))
    return (t,)
def args(r): return [([['a', -1, -1]],), ([['a', 1, 2], ['a', -1, -1], ['a', -1, -1]],), ([['ab', 1, 2], ['a', -1, 3], ['a', 4, -1], ['b', -1, -1], ['b', -1, -1]],)] + [mk(r, *x) for x in ((5, 'ab', 9, 0), (9, 'ab', 9, .2), (15, 'abc', 5, .3), (30, 'abcd', 9, .3), (60, ['ab', 'a', 'b', 'ba'], 30, .2), (150, 'abc', 99, .1), (200, 'abcdefgh', 99, .2))]
''', r'''
def slow(t):
    def same(a, b): return a == b == -1 or (a >= 0 and b >= 0 and t[a][0] == t[b][0] and same(t[a][1], t[b][1]) and same(t[a][2], t[b][2]))
    def size(a): return 0 if a < 0 else 1 + size(t[a][1]) + size(t[a][2])
    best = 0
    for a in range(len(t)):
        for b in range(a):
            if same(a, b): best = max(best, size(a))
    return best
''', r'''
def big_args(r): return mk(r, 49900, 'abcdefgh', 10 ** 9, .01)
''')

if __name__ == '__main__':
    preview(b)
