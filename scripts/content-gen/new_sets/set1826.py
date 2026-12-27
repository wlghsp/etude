import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from algo_fn import jfn
# 세트 1826: 코딩 인터뷰 단원 224. 시간 제한 세트라 풀이는 맞히거나 마친 뒤에 보인다. docs/specs/spec_coding_interview.md
b = SetBuilder(1826, '몸풀기 모의 인터뷰 2 (30분, 2문제)',
               '30분 동안 쉬운 문제 두 개를 힌트 없이 풉니다. 문제는 쉽지만 되물을 것이 하나씩 숨어 있습니다. 되물을 것과 방법을 먼저 소리 내어 말한 뒤 쓰세요. 맞히거나 마치면 풀이가 열립니다.',
               'linux', '코딩 인터뷰', 224, 1008, '🌿',
               [{"title": "Python 문서: 자료 구조", "url": "https://docs.python.org/ko/3/tutorial/datastructures.html"}], 1826)
b.time_limit = 30 * 60
b.use_case = '쉬워 보이는 요구 사항에서도 "없을 때는?", "반대쪽도 확인했나?" 를 먼저 떠올릴 수 있어요.'

jfn(b, 'live_total', '취소와 두 배가 있는 점수판', 'calls',
    r'''
점수판에 부르는 말이 차례로 `calls` 에 있습니다.

- `"5"`, `"-3"` 같은 숫자: 그 점수를 새로 적습니다.
- `"double"`: **마지막에 적힌 점수**의 두 배를 새로 적습니다.
- `"cancel"`: 마지막에 적힌 점수를 지웁니다.

적힌 점수가 없을 때의 `double` 과 `cancel` 은 무시합니다. 말을 하나 들을 때마다의 **합계**를 차례대로 담아 반환하세요.
''', r'''
1 ≤ `calls` 의 길이 ≤ 200,000
숫자는 -100 이상 100 이하이고, `double` 이 이어지는 것은 20번을 넘지 않음
''',
    [(['5', 'double', 'cancel', '-3'],),
     (['cancel', '4', 'double', 'double', 'cancel', 'cancel', 'double'],)],
    ['5 를 적어 5, 10 을 더 적어 15, 10 을 지워 5, -3 을 적어 2 입니다.',
     '처음 cancel 은 지울 것이 없어 0 입니다. 4, 8, 16 을 적고 둘을 지우면 4 가 남고, 다시 두 배인 8 을 적어 12 입니다.'],
    '지우면 그 앞의 점수가 다시 "마지막" 이 됩니다. 합계를 매번 처음부터 더해야 할까요?',
    r'''
def solution(calls):
    scores = []
    total = 0
    answer = []
    for call in calls:
        if call == 'cancel':
            if scores:
                total -= scores.pop()
        elif call == 'double':
            if scores:
                scores.append(scores[-1] * 2)
                total += scores[-1]
        else:
            scores.append(int(call))
            total += scores[-1]
        answer.append(total)
    return answer
''', r'''
시간 O(n), 메모리 O(n)
인터뷰에서라면
- 먼저 묻기: 적힌 점수가 없을 때 취소하면? 취소한 것도 다시 취소할 수 있나?
- 느린 답: 말마다 sum(scores). 맞지만 O(n²). 바뀐 만큼만 더하고 빼면 된다
- 이어질 질문: "가장 높은 점수도 함께 보여 주세요." 점수를 적을 때 그때까지의 최고점을 나란히 적어 두면 지울 때 저절로 되돌아간다
''',
    r'''
def args(r):
    out = [(['double'],), (['cancel', 'cancel'],), (['7'],), (['3', 'cancel', 'double', '2'],)]
    for n, p in ((8, .3), (15, .5), (40, .4), (300, .3), (500, .55)):
        a, run = [], 0
        for _ in range(n):
            c = r.choice(['double', 'cancel', 'cancel']) if r.random() < p else str(r.randint(-100, 100))
            run = run + 1 if c == 'double' else 0
            a.append('cancel' if run > 5 else c); run = 0 if run > 5 else run
        out.append((a,))
    return out
''', r'''
def slow(calls):
    return [sum(play(calls[:i + 1])) for i in range(len(calls))]
def play(calls):
    s = []
    for c in calls:
        if c == 'cancel': s = s[:-1]
        elif c == 'double': s = s + [s[-1] * 2] if s else s
        else: s = s + [int(c)]
    return s
''', r'''
def big_args(r): return ([str(r.randint(-100, 100)) for _ in range(200000)],)
''')

jfn(b, 'same_code', '글자만 바꾼 암호일까', 'plain, coded',
    r'''
글자를 다른 글자로 바꾸는 암호가 있습니다. 규칙은 두 가지입니다.

- 같은 글자는 늘 같은 글자로 바뀝니다.
- 다른 글자 둘이 **같은 글자로 바뀌지 않습니다.** 자기 자신으로 바뀌는 것은 괜찮습니다.

`plain` 이 이 암호로 `coded` 가 될 수 있으면 `True`, 아니면 `False` 를 반환하세요.
''', r'''
1 ≤ `plain` 의 길이 = `coded` 의 길이 ≤ 200,000 (영어 소문자)
''',
    [('noon', 'abba'),
     ('noon', 'aaaa'),
     ('paper', 'title')],
    ['n 은 a 로, o 는 b 로 바꾸면 되어 `True` 입니다.',
     'n 과 o 가 모두 a 로 바뀌어야 해서 `False` 입니다.',
     'p 는 t, a 는 i, e 는 l, r 는 e 로 바꾸면 되어 `True` 입니다.'],
    '앞에서 뒤로 가는 표 하나로 충분한가요? 두 번째 예시를 넣어 보세요.',
    r'''
def solution(plain, coded):
    forward, backward = {}, {}
    for a, b in zip(plain, coded):
        if forward.setdefault(a, b) != b:      # 이미 다른 글자로 바뀌기로 했다
            return False
        if backward.setdefault(b, a) != a:     # 다른 글자가 이미 b 를 쓰고 있다
            return False
    return True
''', r'''
시간 O(n). 표의 크기는 글자 가짓수(26)를 넘지 않는다
인터뷰에서라면
- 가장 흔한 실수: 한쪽 방향만 확인한다. noon 과 aaaa 를 스스로 떠올려 보여 주면 좋다
- 짧은 답: len(set(plain)) == len(set(coded)) == len(set(zip(plain, coded))). 왜 맞는지 말할 수 있을 때만 쓴다
- 이어질 질문: "낱말 만 개를 같은 암호끼리 묶어 주세요." 글자를 처음 나온 차례의 번호로 바꾸면(noon 은 0110) 그것이 묶는 열쇠가 된다
''',
    r'''
def args(r):
    out = [('a', 'z'), ('ab', 'aa'), ('aa', 'ab'), ('abc', 'bca'), ('abab', 'baba')]
    for n, k, bad in ((6, 3, 0), (8, 4, 1), (30, 8, 0), (30, 8, 1), (300, 26, 0), (300, 26, 1), (300, 25, 2)):
        al = 'abcdefghijklmnopqrstuvwxyz'; to = r.sample(al, 26); s = [r.choice(al[:k]) for _ in range(n)]; c = [to[al.index(x)] for x in s]
        if bad == 1: i = r.randrange(n); c[i] = r.choice([x for x in al if x != c[i]])
        if bad == 2: c = [to[0] if x == to[1] else x for x in c]
        out.append((''.join(s), ''.join(c)))
    return out
''', r'''
def slow(p, c): return all((p[i] == p[j]) == (c[i] == c[j]) for i in range(len(p)) for j in range(i))
''', r'''
def big_args(r):
    s = ''.join(r.choice('abcdefghij') for _ in range(200000)); return (s, s.translate(str.maketrans('abcdefghij', 'jihgfedcba')))
''')

if __name__ == '__main__':
    preview(b)
