import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from algo_fn import jfn
# 세트 1778: 알고리즘 단원 218(확률적 자료구조와 무작위) 첫 실습 3개. 이론 1334 와 실습 1768 사이.
# 무작위 문제의 답이 하나로 정해지게, 뽑힌 난수를 인자로 준다.
b = SetBuilder(1778, '무작위 첫 실습: 고르게 섞기, 무게대로 뽑기, 끝을 모르는 흐름에서 뽑기',
               '무작위를 쓰는 대표 방법 세 가지를 손으로 써 봅니다. 답을 견줄 수 있도록 난수는 이미 뽑아 두었습니다. 뽑힌 수를 어떻게 써야 모두에게 같은 기회가 가는지에만 집중하면 됩니다.',
               'linux', '알고리즘', 218, 218, '🌱',
               [{"title": "Wikipedia: Fisher–Yates shuffle", "url": "https://en.wikipedia.org/wiki/Fisher%E2%80%93Yates_shuffle"},
                {"title": "Wikipedia: Reservoir sampling", "url": "https://en.wikipedia.org/wiki/Reservoir_sampling"}], 1778)
b.use_case = '당번을 공평하게 섞고, 서버 성능에 맞춰 요청을 나누고, 끝없이 흐르는 로그에서 표본을 고르게 뽑을 수 있어요.'

jfn(b, 'fair_shuffle', '피셔-예이츠: 고르게 섞기', 'items, picks',
    r'''
목록을 고르게 섞는 피셔-예이츠 방법입니다. 맨 뒤 자리부터 앞으로 오며, 그 자리와 **그 자리까지(자신 포함) 중 뽑힌 자리**를 맞바꿉니다.

난수는 이미 뽑혀 있습니다. `picks[0]` 은 맨 뒤 자리에서 쓸 자리 번호, `picks[1]` 은 그 앞 자리에서 쓸 번호입니다. 자리 1 까지 하면 끝입니다. 섞은 목록을 반환하세요.
''', r'''
1 ≤ `items` 의 길이 ≤ 1,000
`picks` 의 길이는 `items` 의 길이 − 1
자리 i 에서 쓸 번호는 0 이상 i 이하
''',
    [(['kim', 'lee', 'park', 'choi'], [1, 0, 1]),
     (['kim'], [])],
    ['- 자리 3 과 1 을 바꿔 kim, choi, park, lee\n- 자리 2 와 0 을 바꿔 park, choi, kim, lee\n- 자리 1 은 자신과 바꿔 그대로: `park`, `choi`, `kim`, `lee`',
     '한 명이라 바꿀 것이 없어 `kim` 그대로입니다.'],
    '자리 i 는 맨 뒤 `n - 1` 에서 1 까지 내려오고, `picks` 는 앞에서부터 하나씩 씁니다. 파이썬에서는 `out[i], out[j] = out[j], out[i]` 로 두 자리를 한 번에 바꿀 수 있습니다.',
    r'''
def solution(items, picks):
    out = items[:]
    i = len(out) - 1                   # 맨 뒤 자리부터
    for j in picks:
        #< 자리 i 와 j 를 맞바꾸고 i 를 한 칸 앞으로 옮기기 | pass
        out[i], out[j] = out[j], out[i]
        i -= 1
        #>
    return out
''', r'''
O(n). 뽑을 수 있는 번호의 가짓수가 n x (n-1) x … x 2 = n! 이라 모든 순서가 같은 확률로 나온다
자리마다 늘 0 ~ n-1 에서 뽑으면 어떤 순서가 더 자주 나온다. 실무에서는 random.shuffle 을 쓴다
''',
    r'''
def args(r):
    f = lambda n: (['s%d' % i for i in range(n)], [r.randint(0, i) for i in range(n - 1, 0, -1)])
    return [(['a', 'b'], [0]), (['a', 'b'], [1]), f(5), f(30), f(1000)]
''', r'''
def slow(items, picks):
    left, tail = items[:], []
    for j in picks:
        tail.append(left[j]); last = left.pop()
        if j < len(left): left[j] = last
    return left + tail[::-1]
''')

jfn(b, 'weighted_pick', '무게대로 뽑기', 'weights, draws',
    r'''
서버마다 받을 몫이 `weights` 에 있습니다. 몫이 3 인 서버는 1 인 서버보다 세 배 자주 뽑혀야 합니다.

0 이상 몫의 합 미만인 난수가 `draws` 에 있습니다. 서버 0 이 처음 `weights[0]` 개의 수를, 서버 1 이 그다음 `weights[1]` 개의 수를 맡는 식으로 나눌 때, 난수마다 뽑힌 **서버 번호**를 담은 리스트를 반환하세요.
''', r'''
1 ≤ `weights` 의 길이 ≤ 1,000
0 ≤ 몫 ≤ 1,000 (합은 1 이상)
''',
    [([3, 1, 2], [0, 2, 3, 5]),
     ([0, 5], [0])],
    ['0~2 는 서버 0, 3 은 서버 1, 4~5 는 서버 2 입니다. 그래서 `0`, `0`, `1`, `2` 입니다.',
     '몫이 0 인 서버 0 은 맡은 수가 없어 서버 `1` 입니다.'],
    '몫을 앞에서부터 더한 `edges` 는 각 서버가 맡은 수의 **끝 다음 값**입니다. 난수 d 의 주인은 `edges` 에서 d 보다 **큰** 값이 처음 나오는 자리입니다. `bisect_right(edges, d)` 가 그 자리를 줍니다.',
    r'''
def solution(weights, draws):
    #< 몫을 앞에서부터 더한 표 만들기 | edges = []
    edges = list(accumulate(weights))
    #>
    answer = []
    for d in draws:
        #< d 의 주인 번호를 담기 | pass
        answer.append(bisect_right(edges, d))
        #>
    return answer
''', r'''
표를 만드는 데 O(n), 뽑을 때마다 O(log n)
bisect_left 를 쓰면 난수가 경계값(3)일 때 앞 서버로 잘못 간다. 실무에서는 random.choices(…, weights=…) 가 같은 일을 한다
''',
    r'''
def args(r):
    out = [([1], [0]), ([2, 0, 0, 1], [0, 1, 2])]
    for n, m in ((4, 6), (20, 9), (1000, 1000)):
        w = [r.randint(0, m) for _ in range(n)] + [1]
        out.append((w, [r.randrange(sum(w)) for _ in range(200)] + [0, sum(w) - 1]))
    return out
''', r'''
def slow(w, ds):
    out = []
    for d in ds:
        for i, x in enumerate(w):
            if d < x: out.append(i); break
            d -= x
    return out
''')

jfn(b, 'reservoir', '저수지 표집: 끝을 모르는 흐름에서 k 개', 'logs, k, picks',
    r'''
로그가 몇 줄인지 모르는 채로 한 줄씩 흘러옵니다. 저장할 자리는 `k` 개뿐인데, 끝났을 때 모든 줄이 같은 확률로 남아 있어야 합니다.

- 처음 k 줄은 그대로 자리 0 ~ k − 1 에 둡니다.
- 그 뒤 i 번째 줄(0 부터 셈)이 오면 0 이상 i 이하의 난수를 뽑습니다. 난수가 **k 보다 작으면** 그 번호의 자리를 새 줄로 바꾸고, 아니면 버립니다.

난수는 `picks` 에 차례로 있습니다. 끝났을 때 자리의 내용을 반환하세요.
''', r'''
1 ≤ `k` ≤ 100
0 ≤ `logs` 의 길이 ≤ 2,000
`picks` 의 길이는 k 줄이 지난 뒤 남은 줄 수
''',
    [(['a', 'b', 'c', 'd', 'e'], 2, [1, 3, 0]),
     (['a'], 3, [])],
    ['- 처음 두 줄로 a, b\n- c 의 난수 1: 자리 1 을 바꿔 a, c\n- d 의 난수 3: 2 이상이라 버림\n- e 의 난수 0: 자리 0 을 바꿔 `e`, `c`',
     '줄이 자리보다 적어 `a` 만 남습니다.'],
    'k 번째 줄(0 부터 셈)이 `picks[0]` 을 씁니다. 그래서 i 번째 줄의 난수는 `picks[i - k]` 입니다.',
    r'''
def solution(logs, k, picks):
    kept = []
    for i, line in enumerate(logs):
        #< 처음 k 줄은 담고, 그 뒤로는 난수가 k 보다 작을 때만 그 자리를 바꾸기 | pass
        if i < k:
            kept.append(line)
        else:
            j = picks[i - k]
            if j < k:
                kept[j] = line
        #>
    return kept
''', r'''
한 번 훑고 메모리는 k 줄뿐이다
i 번째 줄까지 왔을 때 어느 줄이든 남아 있을 확률은 k / (i + 1) 로 같다. 줄 수를 미리 몰라도 되는 까닭이다
''',
    r'''
def args(r):
    f = lambda n, k: (['L%d' % i for i in range(n)], k, [r.randint(0, i) for i in range(k, n)])
    return [([], 2, []), f(2, 2), f(6, 1), f(10, 3), f(50, 20), f(2000, 100)]
''', r'''
def slow(logs, k, picks):
    out = []
    for s in range(min(k, len(logs))):
        hit = [i for i, j in enumerate(picks) if j == s]
        out.append(logs[k + hit[-1]] if hit else logs[s])
    return out
''')

b.choice('나올 수 없는 순서',
         '난수 생성기의 시작값(시드)이 **32비트**라 약 43억 가지입니다. 이것으로 피셔-예이츠를 돌려 **13명**의 순서를 섞습니다. 13명을 세우는 방법은 약 62억 가지입니다. 무엇을 알 수 있나요?',
         '같은 시드에서는 늘 같은 순서가 나옵니다. 시드 하나가 만들 수 있는 순서는 몇 개인가요?',
         ['절대 나오지 않는 순서가 있다', '모든 순서가 같은 확률로 나온다', '같은 순서가 두 번 나올 수 없다', '섞는 데 62억 번이 걸린다'], 0,
         '시드마다 순서 하나가 정해지니 많아야 43억 가지 순서만 나옵니다. 섞는 방법이 옳아도 **난수의 원천이 작으면** 나머지 약 19억 가지는 영영 나오지 않습니다. 실제로 온라인 카드 게임이 이 약점으로 다음 패를 읽힌 일이 있습니다. 파이썬의 `random` 은 시드를 훨씬 크게 쓰지만 예측할 수 있어, 추첨이나 보안에는 `secrets` 나 `random.SystemRandom` 을 씁니다.')

if __name__ == '__main__':
    preview(b)
