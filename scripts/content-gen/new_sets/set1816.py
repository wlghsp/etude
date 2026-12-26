import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from algo_fn import jfn
# 세트 1816: 코딩 인터뷰 단원 222(모의 코딩 인터뷰) 4번. 시간 제한 세트라 풀이는 맞히거나 마친 뒤에 보인다. 제목과 글에 유형 이름을 적지 않는다. docs/specs/spec_coding_interview.md
b = SetBuilder(1816, '모의 코딩 인터뷰 4 (45분, 2문제)',
               '45분 동안 두 문제를 힌트 없이 풉니다. 어려운 방법은 없지만 작은 규칙을 빠뜨리기 쉽습니다. 옆에 면접관이 있다고 생각하고, 되물을 것과 방법을 소리 내어 말한 뒤 쓰세요. 맞히거나 마치면 풀이가 열립니다.',
               'linux', '코딩 인터뷰', 222, 1014, '🔤',
               [{"title": "Python 문서: 자료 구조", "url": "https://docs.python.org/ko/3/tutorial/datastructures.html"}], 1816)
b.time_limit = 45 * 60
b.use_case = '까다로운 규칙이 여러 개인 요구 사항을 빠뜨리지 않고 옮겨 적고, 경계에서 하나씩 어긋나는 실수를 미리 잡을 수 있어요.'

jfn(b, 'column_name', '스프레드시트 열 이름', 'number',
    r'''
스프레드시트의 열은 `A`, `B`, … `Z`, `AA`, `AB`, … `AZ`, `BA`, … `ZZ`, `AAA` 로 이어집니다. 1 번째 열이 `A` 입니다.

`number` 번째 열의 이름을 반환하세요.
''', r'''
1 ≤ `number` ≤ 10^15
''',
    [(28,),
     (52,)],
    ['26 번째가 Z, 27 번째가 AA 이니 28 번째는 `AB` 입니다.',
     '27 ~ 52 번째가 AA ~ AZ 라 52 번째는 `AZ` 입니다.'],
    '26 으로 나눈 나머지로 끝 글자를 정하는데, 0 을 뜻하는 글자가 없습니다. 1 을 먼저 빼고 나누면 어떻게 되나요?',
    r'''
def solution(number):
    letters = []
    while number > 0:
        number, rest = divmod(number - 1, 26)    # 1 ~ 26 을 0 ~ 25 로 옮겨 나눈다
        letters.append(chr(ord('A') + rest))
    return ''.join(reversed(letters))            # 끝 글자부터 나왔으니 뒤집는다
''', r'''
시간 O(log n)
인터뷰에서라면
- "26진법이네요" 에서 멈추지 말고 다른 점을 말한다. 0 에 해당하는 글자가 없다
- 손으로 돌릴 것: 26(Z), 27(AA), 52(AZ), 53(BA). 1 을 빼지 않으면 26 에서 바로 틀린다
- 이어질 질문: 거꾸로 이름을 번호로 바꾸기. 글자마다 `값 = 값 * 26 + (글자의 순서)` 를 되풀이한다
''',
    r'''
def args(r): return [(1,), (26,), (27,), (53,), (676,), (702,), (703,), (18278,), (18279,), (10 ** 15,)] + [(r.randint(1, 10 ** e),) for e in (3, 5, 8, 12, 15)]
''', r'''
def slow(n):
    size = 1
    while n > 26 ** size: n -= 26 ** size; size += 1
    n -= 1; out = ''
    for p in range(size - 1, -1, -1): out += 'ABCDEFGHIJKLMNOPQRSTUVWXYZ'[n // 26 ** p]; n %= 26 ** p
    return out
''')

jfn(b, 'fit_lines', '양쪽을 맞춘 문단', 'words, width',
    r'''
낱말 `words` 를 차례대로 한 줄에 `width` 글자씩 채워 문단을 만듭니다. 모든 줄의 길이는 딱 `width` 입니다.

- 한 줄에는 낱말 사이를 한 칸 이상 띄우고 **들어가는 만큼 많이** 넣습니다.
- 남는 빈칸은 낱말 사이에 고르게 나눕니다. 딱 나눠지지 않으면 **왼쪽 사이부터** 한 칸씩 더 넣습니다.
- 낱말이 하나뿐인 줄과 **마지막 줄**은 한 칸씩만 띄우고, 남는 자리는 줄 끝에 빈칸으로 채웁니다.

줄을 위에서부터 담아 반환하세요.
''', r'''
1 ≤ `words` 의 길이 ≤ 1,000
1 ≤ 낱말의 길이 ≤ `width` ≤ 100
''',
    [(['the', 'log', 'is', 'full', 'again'], 12),
     (['a', 'longword', 'b', 'c'], 8)],
    ['첫 줄은 the, log, is 로 8글자에 빈칸 4개를 둘로 나눠 두 칸씩입니다. 마지막 줄은 한 칸만 띄우고 끝을 채웁니다.',
     'a 와 longword 는 한 줄에 들어가지 않아 혼자 서고 끝을 채웁니다. 마지막 줄은 `b c` 뒤에 빈칸 다섯입니다.'],
    '두 가지 일로 나누세요. 이번 줄에 들어갈 낱말 고르기와, 고른 낱말로 줄 하나 만들기입니다.',
    r'''
def solution(words, width):
    def make(line, last):
        gaps = len(line) - 1
        if last or gaps == 0:
            return ' '.join(line).ljust(width)
        spaces = width - sum(map(len, line))
        each, extra = divmod(spaces, gaps)           # 앞의 extra 군데는 한 칸 더
        text = line[0]
        for i, word in enumerate(line[1:]):
            text += ' ' * (each + (1 if i < extra else 0)) + word
        return text

    answer = []
    line, letters = [], 0                            # 이번 줄의 낱말과 글자 수
    for word in words:
        if letters + len(line) + len(word) > width:  # 사이 빈칸은 적어도 낱말 수만큼
            answer.append(make(line, False))
            line, letters = [], 0
        line.append(word)
        letters += len(word)
    answer.append(make(line, True))
    return answer
''', r'''
시간 O(전체 글자 수)
인터뷰에서라면
- 규칙이 많은 문제는 먼저 일을 나눈다. "줄에 들어갈 낱말 고르기" 와 "줄 하나 만들기" 를 함수로 가르면 하나씩 확인할 수 있다
- 넘치는지 볼 때 빈칸을 잊기 쉽다. 이미 낱말이 m 개면 새 낱말까지 사이가 m 군데다
- 손으로 돌릴 것: 낱말 하나뿐인 줄, 딱 맞는 줄, 마지막 줄에 낱말이 하나인 경우
''',
    r'''
def args(r):
    out = [(['a'], 1), (['a'], 4), (['ab', 'cd'], 5), (['ab', 'cd'], 4), (['a', 'b', 'c', 'd', 'e'], 6)]
    for n, w in ((6, 10), (10, 12), (15, 16), (40, 20), (200, 37), (1000, 100)): out.append(([''.join(r.choice('abcdef') for _ in range(r.randint(1, min(w, 9)))) for _ in range(n)], w))
    return out
''', r'''
def slow(words, width):
    out = []
    while words:
        k = 1
        while k < len(words) and len(' '.join(words[:k + 1])) <= width: k += 1
        line, words = words[:k], words[k:]
        if words and k > 1:
            g = 0; line = line[:]
            while sum(map(len, line)) < width: line[g] += ' '; g = (g + 1) % (k - 1)
            out.append(''.join(line))
        else:
            s = ' '.join(line); out.append(s + ' ' * (width - len(s)))
    return out
''')

if __name__ == '__main__':
    preview(b)
