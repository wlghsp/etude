import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from algo_fn import jfn
# 세트 1805: 알고리즘 단원 135(스택·큐) 첫 실습 3개. 이론 1160 과 실습 1161 사이.
b = SetBuilder(1805, '스택과 큐 첫 실습: 만나면 사라지는 짝, 최근 기록만 남기는 줄, 다음으로 큰 값',
               '스택과 큐로 하는 기본 동작을 핵심 줄만 채워 봅니다. 맨 위와 견줘 지우거나 쌓고, 앞에서 낡은 것을 빼고, 답을 기다리는 것들을 쌓아 두었다가 한꺼번에 답합니다.',
               'linux', '알고리즘', 135, 135, '🌱',
               [{"title": "Python: collections.deque", "url": "https://docs.python.org/3/library/collections.html#collections.deque"},
                {"title": "Wikipedia: Stack (abstract data type)", "url": "https://en.wikipedia.org/wiki/Stack_(abstract_data_type)"}], 1805)
b.use_case = '가장 최근 것과 견주는 일, 오래된 것부터 버리는 일을 뒤져 보지 않고 바로 하는 코드를 쓸 수 있어요.'

jfn(b, 'vanish_pairs', '이웃한 같은 글자 지우기', 'text',
    r'''
글자열 `text` 에서 **이웃한 같은 글자 둘**이 있으면 함께 지웁니다. 지운 뒤 새로 이웃이 된 것도 같으면 또 지웁니다.

더 지울 것이 없을 때의 글자열을 반환하세요. 어떤 순서로 지워도 결과는 같습니다.
''', r'''
1 ≤ `text` 의 길이 ≤ 100,000 (영어 소문자)
''',
    [('abbaca',),
     ('aaa',)],
    ['bb 를 지우면 aaca 가 되고, 새로 만난 aa 를 지워 `ca` 입니다.',
     '둘만 지우고 하나가 남아 `a` 입니다.'],
    '지금까지 남은 글자를 스택에 두면, 새 글자가 견줄 상대는 언제나 **맨 위**입니다. 같으면 맨 위를 빼고 새 글자도 버립니다. 다르면 쌓습니다. 새로 이웃이 되는 일도 스택이 저절로 처리합니다.',
    r'''
def solution(text):
    stack = []                              # 지금까지 남은 글자들
    for c in text:
        #< 맨 위와 같으면 빼고, 아니면 쌓기 | stack.append(c)
        if stack and stack[-1] == c:
            stack.pop()
        else:
            stack.append(c)
        #>
    return ''.join(stack)
''', r'''
O(n). 지울 때마다 글자열을 새로 만들고 처음부터 보면 O(n^2) 이다
괄호 짝 맞추기도 "맨 위와 짝이면 뺀다" 는 똑같은 꼴이다
''',
    r'''
def args(r): return [('a',), ('aa',), ('abba',), ('abab',), ('aabbcc',)] + [(''.join(r.choice(abc) for _ in range(n)),) for n, abc in ((8, 'ab'), (15, 'ab'), (30, 'abc'), (200, 'ab'), (300, 'abcd'))]
''', r'''
def slow(t):
    i = 0
    while i + 1 < len(t):
        if t[i] == t[i + 1]: t = t[:i] + t[i + 2:]; i = 0
        else: i += 1
    return t
''')

jfn(b, 'recent_calls', '최근 window 초의 요청 수', 'times, window',
    r'''
요청이 들어온 시각(초)이 이른 것부터 `times` 에 있습니다. 요청이 들어올 때마다 **그 시각을 포함해 최근 `window` 초** 안의 요청 수를 셉니다. 시각이 t 면 t - window 보다 **뒤**의 것만 셉니다.

요청마다 센 수를 차례로 담아 반환하세요.
''', r'''
1 ≤ `times` 의 길이 ≤ 100,000, 1 ≤ `window` ≤ 1,000,000
0 ≤ 시각 ≤ 10^9, 같은 시각이 있을 수 있습니다
''',
    [([1, 3, 4, 8], 3),
     ([5, 5], 1)],
    ['- 1: 하나라 `1`\n- 3: 0 보다 뒤인 1, 3 으로 `2`\n- 4: 1 보다 뒤인 3, 4 로 `2`\n- 8: 5 보다 뒤인 8 하나라 `1`',
     '첫 요청에서 `1`, 둘째 요청에서 `2` 입니다.'],
    '시각이 이른 것이 늘 앞에 있으니 낡은 것도 **앞에만** 있습니다. 새 요청을 뒤에 넣고, 맨 앞이 낡았으면 뺍니다. 낡지 않은 것이 앞에 나오면 뒤는 볼 필요가 없습니다. `deque` 의 `popleft()` 는 앞에서 빼도 빠릅니다.',
    r'''
def solution(times, window):
    queue = deque()                         # 최근 window 초 안의 시각들
    answer = []
    for t in times:
        queue.append(t)
        #< 맨 앞이 낡은 동안(t - window 이하) 앞에서 빼기 | pass
        while queue[0] <= t - window:
            queue.popleft()
        #>
        answer.append(len(queue))
    return answer
''', r'''
모두 O(n). 시각 하나는 한 번 들어가고 많아야 한 번 나온다
API 의 요청 수 제한을 이 방법으로 하면, 사용자마다 최근 시각들을 기억해야 해서 메모리가 든다
''',
    r'''
def args(r): return [([0], 1), ([1, 2, 3], 1), ([1, 2, 3], 2)] + [(sorted(r.randint(0, h) for _ in range(n)), w) for n, h, w in ((6, 9, 3), (20, 30, 5), (100, 200, 20), (300, 100, 9))]
''', r'''
def slow(ts, w):
    return [sum(1 for j in range(i + 1) if ts[j] > ts[i] - w) for i in range(len(ts))]
''', r'''
def big_args(r): return (sorted(r.randint(0, 10 ** 6) for _ in range(100000)), 900000)
''')

jfn(b, 'next_bigger', '오른쪽에서 처음 만나는 더 큰 값', 'values',
    r'''
`values` 의 자리마다 **오른쪽에서 처음 만나는 더 큰 값**을 담아 반환하세요. 없으면 -1 입니다.
''', r'''
1 ≤ `values` 의 길이 ≤ 100,000
0 ≤ 값 ≤ 10^9
''',
    [([2, 1, 5, 3, 4],),
     ([3, 3],)],
    ['2 와 1 은 `5` 를, 3 은 `4` 를 만나고, 5 와 4 는 더 큰 것이 없어 `-1` 입니다.',
     '같은 값은 더 큰 값이 아니라 둘 다 `-1` 입니다.'],
    '아직 답을 못 찾은 자리들을 스택에 쌓아 두세요. 새 값이 오면 **맨 위부터** 견줘, 새 값보다 작은 것들은 모두 답이 정해진 것이라 빼면서 적습니다. 더 큰 것을 만나면 그 아래는 더 크니 멈춥니다.',
    r'''
def solution(values):
    answer = [-1] * len(values)
    waiting = []                            # 아직 답이 없는 자리들. 값은 아래로 갈수록 크거나 같다
    for i, x in enumerate(values):
        #< 맨 위 자리의 값이 x 보다 작은 동안 빼면서 답을 x 로 적기 | pass
        while waiting and values[waiting[-1]] < x:
            answer[waiting.pop()] = x
        #>
        waiting.append(i)
    return answer
''', r'''
O(n). 안쪽에 while 이 있어도 자리 하나는 한 번 들어가고 한 번 나온다
"며칠 뒤에 더 더워지나", "몇 칸까지 보이나" 가 모두 이 꼴이다. 값 대신 자리의 차이를 적으면 된다
''',
    r'''
def args(r): return [([1],), ([1, 2],), ([5, 4, 3],), ([1, 2, 3],)] + [([r.randint(0, h) for _ in range(n)],) for n, h in ((6, 5), (12, 9), (50, 20), (300, 10 ** 9))]
''', r'''
def slow(v):
    out = []
    for i in range(len(v)):
        for j in range(i + 1, len(v)):
            if v[j] > v[i]: out.append(v[j]); break
        else: out.append(-1)
    return out
''', r'''
def big_args(r): return ([10 ** 6 - i for i in range(100000)],)
''')

b.choice('생각해 보기: 대기열이 길어지기만 한다면',
         '1초에 요청 100개가 들어오고 서버는 1초에 90개를 처리합니다. "밀리면 큐에 쌓아 두면 되지" 라며 큐를 아주 크게 만들었습니다. 한 시간 뒤에 들어온 요청은 얼마나 기다릴까요?',
         '1초에 10개씩 쌓입니다. 한 시간이면 몇 개이고, 그것을 1초에 90개씩 처리하면 몇 초인가요?',
         ['약 400초를 기다린다', '약 10초를 기다린다', '약 1초를 기다린다', '기다리지 않는다'], 0,
         '3만 6천 개가 앞에 있어 약 400초 뒤에야 차례가 옵니다. 사용자는 이미 떠났고 서버는 **아무도 기다리지 않는 답**을 만들고 있습니다. 큐는 잠깐 몰린 것을 펴 주지만, 들어오는 속도가 늘 더 빠르면 문제를 **늦출 뿐**입니다. 그래서 큐에 길이 제한을 두고 넘으면 바로 거절합니다. 이론에서 큐는 끝이 없지만 실제 큐에는 끝이 있어야 합니다.')

if __name__ == '__main__':
    preview(b)
