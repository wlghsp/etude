import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from algo_fn import jfn
# 세트 1901: 알고리즘 단원 240(복잡도 판단 1) 2 — 짧은 한 줄 뒤에 숨은 반복. 실습은 모두 답은 맞지만 느린 코드를 고친다.
# 겹침: 1151 은 list 의 in, count, pop(0), 정렬 되풀이를 다룬다. 여기서는 자르기(slice), 앞부분의 max, 넣을 때마다 다시 정렬을 다룬다.
b = SetBuilder(1901, '한 줄 뒤에 숨은 반복: 자르기, 앞부분의 최댓값, 넣을 때마다 정렬',
               '코드에 for 가 하나뿐인데도 느린 까닭을 찾습니다. 짧은 한 줄이 안에서 목록 전체를 복사하거나 훑는 일이 많습니다. 답은 맞지만 느린 코드 세 개를 고치며, 줄마다 "이 줄은 몇 칸을 만지나" 를 묻는 습관을 들입니다.',
               'linux', '알고리즘', 240, 241, '🔎',
               [{"title": "Python wiki: TimeComplexity", "url": "https://wiki.python.org/moin/TimeComplexity"}], 1901)
b.use_case = 'for 문이 하나뿐인데 느린 코드에서 목록을 통째로 복사하거나 다시 훑는 한 줄을 찾아 고칠 수 있어요.'

b.choice('한 글자씩 떼어 내기',
         '글자 10만 개짜리 문자열을 앞에서부터 한 글자씩 처리합니다. `s = s[1:]` 이 **새로 옮겨 적는 글자**는 모두 몇 개쯤일까요?\n\n```python\nwhile s:\n    use(s[0])\n    s = s[1:]\n```',
         '처음에는 99,999글자를 새로 적고, 다음에는 99,998글자를 적습니다.',
         ['약 50억 개', '약 10만 개', '약 20만 개', '약 170만 개'], 0,
         '99,999 + 99,998 + … + 1 ≈ 100,000² / 2 = **50억** 글자입니다. 자르기는 남은 부분을 **새로 복사**합니다. `for c in s` 나 자리 번호 `i += 1` 을 쓰면 10만 번이면 끝납니다. '
         '재귀 함수에 `f(s[1:])` 처럼 잘라 넘기는 코드도 똑같습니다. 자르는 대신 "어디부터" 라는 번호를 넘기세요.')

jfn(b, 'batch_totals', '묶음으로 나눠 보내기', 'items, size',
    r'''
전송할 파일의 크기가 `items` 에 차례로 있습니다. 앞에서부터 `size` 개씩 묶어 보내고, 마지막 묶음은 모자랄 수 있습니다. **묶음마다 크기의 합**을 차례로 반환하는 함수입니다.

편집기의 코드는 답은 맞지만 느립니다. 파일이 40만 개이고 묶음이 작으면 끝나지 않습니다. 같은 답을 내면서 빨리 끝나게 고치세요.
''', r'''
0 ≤ `items` 의 길이 ≤ 400,000
1 ≤ `size` ≤ 400,000
0 ≤ 파일의 크기 ≤ 1,000,000
''',
    [([3, 1, 4, 1, 5], 2), ([7, 7], 5)],
    ['[3, 1], [4, 1], [5] 로 묶어 합은 `[4, 5, 5]` 입니다.', '두 개가 한 묶음에 들어가 `[14]` 입니다.'],
    '묶음 하나를 보낼 때마다 `items = items[size:]` 가 몇 개를 새로 옮겨 적는지 세어 보세요. 목록은 그대로 두고 **어디부터 볼지**만 옮기면 됩니다. `range(0, n, size)` 를 떠올려 보세요.',
    r'''
def solution(items, size):
    answer = []
    for start in range(0, len(items), size):
        answer.append(sum(items[start:start + size]))   # 자른 만큼만 복사한다
    return answer
''', r'''
묶음의 길이를 모두 더하면 n 이라 O(n). 고치기 전에는 묶음마다 남은 것 전부를 복사해 O(n² / size) 다
자르기가 나쁜 것은 아니다. items[start:start + size] 처럼 꼭 볼 만큼만 자르면 어차피 할 일과 같은 크기다
''',
    r'''
def args(r):
    out = [([], 3), ([5], 1), ([1, 2, 3], 1), ([1, 2, 3, 4], 2), ([0, 0, 0], 400000)]
    for _ in range(15):
        out.append(([r.randint(0, 99) for _ in range(r.randint(1, 40))], r.randint(1, 9)))
    return out
''', r'''
def slow(items, size):
    out = []
    while items:
        out.append(sum(items[:size])); items = items[size:]
    return out
''', r'''
def big_args(r): return ([r.randint(0, 10 ** 6) for _ in range(400000)], 1)
''', start=r'''
def solution(items, size):
    answer = []
    while items:
        answer.append(sum(items[:size]))
        items = items[size:]
    return answer
''')

b.choice('사전에서 느린 확인 하나',
         '`owner` 는 서버 이름에서 담당자로 가는 사전이고 100만 개가 들어 있습니다. 반복 안에 두면 **느려지는** 확인은 무엇인가요?',
         '사전이 바로 찾아 주는 것은 열쇠인가요, 값인가요?',
         ['`name in owner`', '`name in owner.keys()`', '`person in owner.values()`', '`owner.get(name) is not None`'], 2,
         '사전은 **열쇠**로만 바로 찾습니다. `.keys()` 와 `.get()` 도 열쇠를 해시로 찾으므로 빠릅니다. `.values()` 에서 찾기는 담당자를 하나씩 모두 견줘 최대 100만 번입니다. '
         '담당자로 자주 찾아야 하면 `set(owner.values())` 를 반복 **밖에서** 한 번 만들거나, 담당자에서 서버로 가는 사전을 하나 더 둡니다.')

jfn(b, 'below_peak', '지금까지의 최고치에서 얼마나 내려왔나', 'values',
    r'''
날마다의 처리량이 `values` 에 있습니다. 날마다 **그날까지의 최고치(그날 포함)에서 그날 값을 뺀 것**을 차례로 반환하는 함수입니다.

편집기의 코드는 답은 맞지만 느립니다. 20만 일이면 끝나지 않습니다. 같은 답을 내면서 빨리 끝나게 고치세요.
''', r'''
1 ≤ `values` 의 길이 ≤ 200,000
0 ≤ 처리량 ≤ 1,000,000,000
''',
    [([5, 3, 8, 6],), ([1, 2, 3],)],
    ['최고치는 차례로 5, 5, 8, 8 입니다. 그날 값을 빼면 `[0, 2, 0, 2]` 입니다.', '날마다 최고치를 새로 쓰니 모두 `0` 입니다.'],
    '`max(values[:i + 1])` 은 첫날부터 다시 훑습니다. 어제까지의 최고치를 알고 있다면, 오늘까지의 최고치를 아는 데 필요한 비교는 몇 번인가요?',
    r'''
def solution(values):
    answer = []
    peak = values[0]
    for x in values:
        peak = max(peak, x)         # 어제까지의 최고치와 오늘 값, 둘만 견준다
        answer.append(peak - x)
    return answer
''', r'''
날마다 비교 한 번이라 O(n). 고치기 전에는 자르기와 max 가 모두 i 칸을 만져 O(n²) 이다
앞부분의 합, 최솟값, 개수도 같다. 바로 앞의 답에 오늘 하나만 더하면 되는지 먼저 물어본다. itertools.accumulate(values, max) 도 같은 일을 한다
''',
    r'''
def args(r):
    out = [([7],), ([3, 3, 3],), ([9, 8, 7],), ([0, 5, 0, 5],)]
    for _ in range(16):
        out.append(([r.randint(0, 30) for _ in range(r.randint(2, 40))],))
    return out
''', r'''
def slow(values):
    return [max(values[:i + 1]) - values[i] for i in range(len(values))]
''', r'''
def big_args(r): return ([r.randint(0, 10 ** 9) for _ in range(200000)],)
''', start=r'''
def solution(values):
    answer = []
    for i in range(len(values)):
        answer.append(max(values[:i + 1]) - values[i])
    return answer
''')

b.choice('찾자마자 멈추는가',
         '숫자 100만 개에 음수가 있는지 봅니다. 마침 **맨 앞 숫자가 음수**일 때, 가와 나가 확인하는 숫자는 각각 몇 개인가요?\n\n```python\n# 가\nif any(x < 0 for x in nums): ...\n# 나\nif [x for x in nums if x < 0]: ...\n```',
         '나는 if 를 따지기 전에 대괄호 안의 목록부터 다 만들어야 합니다.',
         ['가 1개, 나 100만 개', '둘 다 1개', '둘 다 100만 개', '가 100만 개, 나 1개'], 0,
         '`any` 는 참이 나오는 순간 멈추고, 대괄호는 목록을 **끝까지 만든 뒤에야** 비었는지 봅니다. 하지만 음수가 하나도 없으면 가도 100만 개를 다 봅니다. 그래서 가장 나쁜 경우는 둘 다 O(n) 입니다. '
         '`any([x < 0 for x in nums])` 처럼 대괄호를 넣으면 가의 장점이 사라집니다. 작은 시험에서 빨랐던 코드가 "찾는 것이 없는" 데이터에서 느려지는 것도 이 때문입니다.')

jfn(b, 'third_largest', '지금까지 세 번째로 큰 값', 'values',
    r'''
경매 입찰가가 `values` 에 들어온 순서대로 있습니다. 하나 들어올 때마다 **그때까지 들어온 값 중 세 번째로 큰 값**을 적습니다. 아직 세 개가 안 되면 `-1` 입니다. 같은 값도 따로 셉니다. 적은 값을 차례로 담아 반환하는 함수입니다.

편집기의 코드는 답은 맞지만 느립니다. 입찰이 20만 건이면 끝나지 않습니다. 같은 답을 내면서 빨리 끝나게 고치세요.
''', r'''
1 ≤ `values` 의 길이 ≤ 200,000
1 ≤ 입찰가 ≤ 1,000,000,000
''',
    [([4, 9, 4, 7, 10],), ([5, 5],)],
    ['- 두 개까지는 `-1`\n- 4, 9, 4 → 세 번째는 4\n- 7 이 들어와 9, 7, 4 → 4\n- 10 이 들어와 10, 9, 7 → 7\n\n`[-1, -1, 4, 4, 7]` 입니다.',
     '세 개가 되지 않아 모두 `-1` 입니다.'],
    '값이 하나 늘 때마다 모두를 다시 세웁니다. 답을 정하는 데 필요한 것은 몇 개뿐일까요? 네 번째 아래로 밀려난 값이 나중에 다시 세 번째가 될 수 있는지 생각해 보세요. 될 수 없다면 버려도 됩니다.',
    r'''
def solution(values):
    top = []                        # 지금까지 큰 것 셋, 큰 것부터
    answer = []
    for x in values:
        top.append(x)
        top.sort(reverse=True)      # 많아야 네 개를 세운다
        top = top[:3]
        answer.append(top[2] if len(top) == 3 else -1)
    return answer
''', r'''
값마다 많아야 네 개만 만지므로 O(n). 정렬이 있어도 크기가 늘지 않으면 비싸지 않다
세 번째가 아니라 k 번째이고 k 가 크면 크기 k 인 최소 힙을 쓴다. 값마다 O(log k) 다
''',
    r'''
def args(r):
    out = [([1],), ([1, 2, 3],), ([3, 2, 1],), ([2, 2, 2, 2],), ([1, 2, 3, 4, 5, 6],)]
    for _ in range(15):
        out.append(([r.randint(1, 25) for _ in range(r.randint(2, 30))],))
    return out
''', r'''
def slow(values):
    out = []
    for i in range(len(values)):
        s = sorted(values[:i + 1])
        out.append(s[-3] if i >= 2 else -1)
    return out
''', r'''
def big_args(r): return ([r.randint(1, 10 ** 9) for _ in range(200000)],)
''', start=r'''
def solution(values):
    seen = []
    answer = []
    for x in values:
        seen.append(x)
        seen.sort()
        answer.append(seen[-3] if len(seen) >= 3 else -1)
    return answer
''')

b.fill('줄마다 만지는 칸 수 적기',
       '`rows` 에 줄이 n 개 있습니다. 주석에 그 줄이 **한 번 실행될 때** 만지는 칸 수를 적으려 합니다. 이 순간 `done` 에는 k 개가 들어 있습니다. 빈칸을 채우세요.',
       '`+` 는 두 목록을 이어 **새 목록**을 만듭니다. `append` 는 있던 목록의 끝에 하나를 붙입니다.',
       'for row in rows:\n    done = done + [row]     # {0}\n    log.append(row)         # {1}\n    last = done[-1]         # 1칸',
       ['k + 1칸', '1칸', 'n × n칸', '0칸'], [0, 1],
       '`done + [row]` 는 k 개를 모두 새 목록에 옮기고 하나를 더 적어 **k + 1칸**입니다. 줄마다 k 가 0, 1, 2, … 로 늘어 모두 더하면 n²/2 입니다. `append` 는 평균 1칸이라 모두 n 입니다. '
       '`done += [row]` 는 있던 목록에 붙이므로 `append` 와 같습니다. 글자 하나 차이로 O(n) 과 O(n²) 이 갈립니다.')

if __name__ == '__main__':
    preview(b)
