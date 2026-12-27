import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from algo_fn import jfn
# 세트 1843: 코딩 인터뷰 단원 222. 시간 제한 세트라 풀이는 맞히거나 마친 뒤에 보인다. docs/specs/spec_coding_interview.md
b = SetBuilder(1843, '모의 코딩 인터뷰 11 (45분, 2문제)',
               '45분 동안 두 문제를 힌트 없이 풉니다. 두 문제 모두 글은 짧습니다. 예시의 설명을 손으로 따라가 본 뒤 시작하세요. 옆에 면접관이 있다고 생각하고, 되물을 것과 방법을 소리 내어 말한 뒤 쓰세요. 맞히거나 마치면 풀이가 열립니다.',
               'linux', '코딩 인터뷰', 222, 1025, '🎯',
               [{"title": "Python 문서: 자료 구조", "url": "https://docs.python.org/ko/3/tutorial/datastructures.html"}], 1843)
b.time_limit = 45 * 60
b.use_case = '짧은 요구일수록 빠진 조건을 먼저 확인하고, 내 답이 맞는 까닭을 예시로 보여 줄 수 있어요.'

jfn(b, 'even_streak', '이긴 날과 진 날이 같은 기간', 'results',
    r'''
날마다의 경기 결과가 `results` 에 한 글자씩 있습니다. `W` 는 이김, `L` 은 짐, `D` 는 비김입니다.

이어진 며칠을 골라 그 안의 **이긴 날과 진 날의 수가 같게** 하려고 합니다. 비긴 날은 몇 번 들어가도 됩니다. 가장 긴 기간은 **며칠**인가요?
''', r'''
0 ≤ `results` 의 길이 ≤ 200,000
''',
    [('WWLDLW',),
     ('WDDW',),
     ('LLL',)],
    ['처음 다섯 날에 이긴 날 둘, 진 날 둘, 비긴 날 하나가 있어 `5` 입니다. 여섯 날을 모두 고르면 셋과 둘이라 안 됩니다.',
     '가운데 이틀은 이긴 날과 진 날이 모두 0 이라 `2` 입니다.',
     '하루를 골라도 진 날이 하나 많습니다. 아무 날도 고를 수 없어 `0` 입니다.'],
    '첫날부터 이기면 1 을 더하고 지면 1 을 빼 보세요. 어떤 두 날의 값이 같다면 그 사이에는 무슨 일이 있었나요?',
    r'''
def solution(results):
    first_seen = {0: 0}                      # 이긴 수 - 진 수 -> 처음 그 값이 된 때(지난 날 수)
    lead = 0
    longest = 0
    for day, result in enumerate(results, 1):
        lead += {'W': 1, 'L': -1, 'D': 0}[result]
        if lead in first_seen:
            longest = max(longest, day - first_seen[lead])
        else:
            first_seen[lead] = day           # 가장 이른 때만 남긴다. 그래야 가장 길다
    return longest
''', r'''
시간 O(n), 메모리 O(n)
인터뷰에서라면
- 느린 답: 시작하는 날마다 뒤로 가며 센다. O(n²) 이라 200억 번이다
- 줄인 까닭: 차이가 같은 두 때의 사이에는 이긴 날과 진 날이 같다. "구간 찾기" 가 "본 적 있나" 로 바뀐다
- 창을 넓히고 좁히는 방법은 통하지 않는다. 넓히면 차이가 커질 수도 줄 수도 있어 언제 좁힐지 정할 수 없다
- {0: 0} 을 빠뜨리면 첫날부터 시작하는 기간을 놓친다
''',
    r'''
def args(r):
    out = [('',), ('D',), ('W',), ('WL',), ('DWD',), ('WWWLLL',)]
    for n, k in ((6, 'WLD'), (10, 'WL'), (15, 'WWLD'), (40, 'WWL'), (200, 'WL'), (300, 'WLLD')): out.append((''.join(r.choice(k) for _ in range(n)),))
    return out
''', r'''
def slow(s):
    best = 0
    for i in range(len(s)):
        d = 0
        for j in range(i, len(s)):
            d += (s[j] == 'W') - (s[j] == 'L')
            if d == 0: best = max(best, j - i + 1)
    return best
''', r'''
def big_args(r): return ('W' * 120000 + 'L' * 80000,)
''')

jfn(b, 'fill_signs', '사이에 기호를 넣어 목표 만들기', 'digits, target',
    r'''
숫자로만 된 글자열 `digits` 의 글자 사이마다 `+` 를 넣거나, `-` 를 넣거나, **아무것도 넣지 않습니다.** 아무것도 넣지 않으면 이웃한 숫자가 이어져 한 수가 됩니다.

셈한 값이 `target` 이 되는 식을 **모두** 담아 사전 순서로 반환하세요. 하나도 없으면 빈 목록입니다.

- 두 자리 이상인 수는 `0` 으로 시작할 수 없습니다. `0` 하나는 괜찮습니다.
- 맨 앞에는 기호를 넣지 않습니다.
''', r'''
1 ≤ `digits` 의 길이 ≤ 9
-10^9 ≤ `target` ≤ 10^9
사전 순서는 파이썬의 `sorted` 와 같음 (`+`, `-`, 숫자의 차례)
''',
    [('1234', 10),
     ('105', 5),
     ('99', 5)],
    ['`1+2+3+4` 하나입니다. `12-3+4` 는 13, `1+23-4` 는 20 입니다.',
     '`10-5` 는 5 입니다. `1+05` 처럼 0 으로 시작하는 수는 쓸 수 없고, `1+0+5` 는 6, `1-0+5` 도 6 입니다.',
     '`9+9`, `9-9`, `99` 모두 5 가 아닙니다.'],
    '앞에서부터 수 하나를 정하고 나머지를 같은 방법으로 풉니다. 다음으로 넘어갈 때 무엇을 들고 가야 하나요?',
    r'''
def solution(digits, target):
    answer = []

    def place(start, text, total):               # start 부터 남음, 지금까지의 식과 값
        if start == len(digits):
            if total == target:
                answer.append(text)
            return
        for end in range(start + 1, len(digits) + 1):
            part = digits[start:end]
            if len(part) > 1 and part[0] == '0': # 더 늘려도 0 으로 시작하니 그만둔다
                break
            if start == 0:
                place(end, part, int(part))
            else:
                place(end, text + '+' + part, total + int(part))
                place(end, text + '-' + part, total - int(part))

    place(0, '', 0)
    return sorted(answer)
''', r'''
경우의 수는 3^(글자 수 - 1). 9 글자면 6,561 가지라 모두 해 봐도 된다
인터뷰에서라면
- "모두 담아" 라는 말과 작은 길이가 신호다. 먼저 경우의 수를 말하고, 그래도 되는지 확인받는다
- 무엇을 고르는지(다음 수를 어디까지), 언제 끝나는지, 무엇을 들고 가는지. 이 셋을 말하면 코드가 거의 정해진다
- 다 만든 식을 eval 로 셈해도 답은 맞는다. 0 으로 시작하는 수를 따로 걸러야 하고, 남이 준 글을 eval 에 넣는 것은 위험하다고 덧붙인다
- 이어질 질문: "곱하기도 넣을 수 있다면?" 마지막에 더한 수를 함께 들고 가다가, 그것을 빼고 곱한 값을 다시 더한다
''',
    r'''
def args(r):
    out = [('0', 0), ('5', 4), ('00', 0), ('1000', 1), ('123', 123), ('10203', 6), ('999', -9)]
    for n in (3, 4, 5, 6, 7, 8): 
        d = ''.join(r.choice('0123456789') for _ in range(n)); out.append((d, r.randint(-9, 9))); out.append((d, sum(map(int, d))))
    return out
''', r'''
from itertools import product
import re
def slow(d, t):
    out = []
    for p in product(['', '+', '-'], repeat=len(d) - 1):
        e = d[0] + ''.join(a + b for a, b in zip(p, d[1:])); ns = re.findall('[+-]?[0-9]+', e)
        if all(len(x.lstrip('+-')) == 1 or x.lstrip('+-')[0] != '0' for x in ns) and sum(map(int, ns)) == t: out.append(e)
    return sorted(out)
''')

if __name__ == '__main__':
    preview(b)
