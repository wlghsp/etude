import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from algo_fn import jfn
# 세트 1827: 코딩 인터뷰 단원 224. 시간 제한 세트라 풀이는 맞히거나 마친 뒤에 보인다. docs/specs/spec_coding_interview.md
b = SetBuilder(1827, '몸풀기 모의 인터뷰 3 (30분, 2문제)',
               '30분 동안 쉬운 문제 두 개를 힌트 없이 풉니다. 쓴 뒤에 손으로 한 번 돌려 볼 시간까지 남겨 보세요. 되물을 것과 방법을 먼저 소리 내어 말한 뒤 쓰세요. 맞히거나 마치면 풀이가 열립니다.',
               'linux', '코딩 인터뷰', 224, 1009, '🍀',
               [{"title": "Python 문서: 자료 구조", "url": "https://docs.python.org/ko/3/tutorial/datastructures.html"}], 1827)
b.time_limit = 30 * 60
b.use_case = '반복문이 끝난 뒤에 남는 마지막 하나를 잊지 않고, 먼저 써야 할 것과 아껴야 할 것을 까닭과 함께 말할 수 있어요.'

jfn(b, 'squeeze_text', '되풀이를 숫자로 줄이기', 'text',
    r'''
같은 글자가 이어지면 `글자 + 이어진 수` 로 줄입니다. 하나뿐이면 숫자를 붙이지 않습니다.

`text` 를 줄인 글자열을 반환하세요.
''', r'''
0 ≤ `text` 의 길이 ≤ 100,000 (영어 소문자)
''',
    [('aaabccd',),
     ('zzzzzzzzzzzz',)],
    ['a 셋은 `a3`, b 는 하나라 그대로, c 둘은 `c2`, d 는 그대로입니다.',
     'z 가 열둘이라 `z12` 입니다.'],
    '글자가 바뀌는 순간에 앞의 묶음을 적습니다. 마지막 묶음은 언제 적나요?',
    r'''
def solution(text):
    parts = []
    start = 0
    for i in range(1, len(text) + 1):
        if i == len(text) or text[i] != text[start]:    # 끝에 닿았거나 글자가 바뀌었다
            count = i - start
            parts.append(text[start] + (str(count) if count > 1 else ''))
            start = i
    return ''.join(parts)
''', r'''
시간 O(n), 메모리 O(n)
인터뷰에서라면
- 가장 흔한 실수: 마지막 묶음을 빠뜨린다. 반복을 한 번 더 돌리거나, 끝난 뒤에 한 번 더 적는다
- 글자열에 += 로 붙이면 붙일 때마다 복사할 수 있다. 목록에 모아 한 번에 잇는다고 말한다
- 이어질 질문: "되돌리는 함수도 써 주세요." 숫자가 두 자리 이상일 수 있고, 원래 글에 숫자가 있으면 되돌릴 수 없다
''',
    r'''
def args(r):
    out = [('',), ('a',), ('aa',), ('abc',), ('aab',), ('abb',)]
    for n, k in ((8, 2), (20, 2), (60, 3), (300, 2)): out.append((''.join(r.choice('abc'[:k]) for _ in range(n)),))
    out.append((''.join(c * r.randint(1, 130) for c in 'qwerty'),))
    return out
''', r'''
from itertools import groupby
def slow(t):
    out = ''
    for c, g in groupby(t):
        n = len(list(g)); out += c + ('' if n == 1 else str(n))
    return out
''')

jfn(b, 'change_ok', '거스름돈이 떨어지는 손님', 'bills',
    r'''
푸드트럭에서 5,000원짜리 핫도그만 팝니다. 손님이 한 줄로 서서 **한 사람이 하나씩** 삽니다. `bills` 는 손님이 차례로 내는 지폐로 `5000`, `10000`, `20000` 가운데 하나입니다. 처음에는 돈통이 비어 있습니다.

거스름돈을 정확히 줄 수 없는 손님을 만나면 장사를 멈춥니다. **그 전까지 판 핫도그의 수**를 반환하세요. 거스름돈을 어떻게 섞어 줄지는 가장 많이 팔 수 있게 고릅니다.
''', r'''
0 ≤ `bills` 의 길이 ≤ 100,000
''',
    [([5000, 5000, 10000, 20000, 20000],),
     ([5000, 5000, 5000, 10000, 20000, 10000],),
     ([10000, 5000],)],
    ['세 번째 손님에게 5,000원, 네 번째 손님에게 10,000원과 5,000원을 주면 5,000원짜리가 없습니다. 다섯 번째 손님에게 줄 돈이 모자라 `4` 입니다.',
     '20,000원 손님에게 10,000원과 5,000원을 주면 5,000원짜리가 하나 남아 마지막 손님에게도 줄 수 있습니다. `6` 입니다.',
     '첫 손님에게 줄 5,000원이 없어 `0` 입니다.'],
    '20,000원을 받았을 때 줄 수 있는 방법이 둘입니다. 어느 지폐를 아껴 두어야 나중에 쓸모가 많을까요?',
    r'''
def solution(bills):
    five = ten = 0
    for sold, bill in enumerate(bills):
        if bill == 5000:
            five += 1
        elif bill == 10000:
            if five == 0:
                return sold
            five -= 1
            ten += 1
        elif ten and five:          # 5,000원짜리를 아끼려고 10,000원짜리부터 쓴다
            ten -= 1
            five -= 1
        elif five >= 3:
            five -= 3
        else:
            return sold
    return len(bills)
''', r'''
시간 O(n), 메모리 O(1)
인터뷰에서라면
- 까닭을 말하는 것이 핵심이다. 10,000원짜리는 20,000원 손님에게만 쓸 수 있고, 5,000원짜리는 누구에게나 쓸 수 있다. 쓸모가 적은 것부터 쓴다
- 20,000원짜리는 거스름돈으로 쓸 일이 없어 세지 않는다
- 이어질 질문: "값이 7,000원이고 지폐가 더 여러 가지라면?" 그때는 늘 큰 것부터 주는 것이 맞는지 다시 따져야 한다
''',
    r'''
def args(r):
    out = [([],), ([20000],), ([5000, 20000],), ([5000, 5000, 5000, 20000, 5000, 10000],)]
    for n, w in ((8, (5, 3, 2)), (10, (5, 3, 2)), (12, (6, 2, 2)), (12, (5, 2, 3)), (16, (6, 3, 2)), (18, (7, 3, 2))): out.append(([5000] * 3 + r.choices([5000, 10000, 20000], w, k=n),))
    return out
''', r'''
def slow(bills, i=0, f=0, t=0):
    if i == len(bills): return i
    b = bills[i]
    if b == 5000: return slow(bills, i + 1, f + 1, t)
    if b == 10000: return slow(bills, i + 1, f - 1, t + 1) if f else i
    return max([i] + ([slow(bills, i + 1, f - 1, t - 1)] if f and t else []) + ([slow(bills, i + 1, f - 3, t)] if f > 2 else []))
''')

if __name__ == '__main__':
    preview(b)
