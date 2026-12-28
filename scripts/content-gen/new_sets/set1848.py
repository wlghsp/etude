import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from plain_sol import plain
from case_kit import lab
# 세트 1848: 코딩 인터뷰 단원 221. 코드가 아니라 테스트를 쓴다. 적은 수의 테스트로 숨은 틀린 코드를 모두 떨어뜨려야 통과. docs/specs/spec_coding_interview.md
b = SetBuilder(1848, '틀린 코드를 잡는 테스트: 숨어 있는 틀린 코드를 몇 개로 다 잡을까',
               '"이 함수를 어떻게 시험하시겠어요?" 는 거의 모든 코딩 면접에 나옵니다. 규칙만 보고 테스트를 적으면, 보이지 않는 틀린 코드 여러 개에 돌려 몇 개를 잡았는지 알려 줍니다. 테스트 수가 정해져 있어 하나하나가 일을 해야 합니다.',
               'linux', '코딩 인터뷰', 221, 1006, '🪤',
               [{"title": "Python 문서: unittest", "url": "https://docs.python.org/ko/3/library/unittest.html"}], 1848)
b.use_case = '규칙을 읽고 틀리기 쉬운 자리를 먼저 떠올려, 테스트 몇 개로 실수를 막을 수 있어요.'

b.choice('모든 줄을 지나간 테스트',
         '비밀번호는 **8글자 이상**이어야 합니다. 이 테스트 두 개는 함수의 **모든 줄**을 지나가 커버리지가 100% 입니다. 둘 다 통과합니다.\n\n```\ndef long_enough(password):\n    if len(password) > 8:\n        return True\n    return False\n\nassert long_enough("correct-horse") == True\nassert long_enough("abc") == False\n```\n\n이 100% 가 말해 주는 것은 무엇인가요?',
         '딱 8글자일 때 이 코드는 무엇을 돌려주나요? 그것을 본 테스트가 있나요?',
         ['모든 줄이 규칙에 맞게 짜였다는 것', '한 번도 안 돌아간 줄은 없다는 것', '어떤 비밀번호에도 답이 맞다는 것', '테스트를 더 쓸 필요가 없다는 것'], 1,
         '`>` 는 `>=` 여야 해서 딱 8글자가 틀립니다. 그런데도 줄은 모두 지나갔습니다. 커버리지는 **안 돌아간 곳**을 찾아 줄 뿐, 돌아간 곳이 맞는지는 모릅니다. 테스트가 좋은지는 "이 코드를 살짝 망가뜨리면 테스트가 알아채나?" 로 봅니다. 아래 실습이 바로 그것입니다.')

FEE = '''
# [주문 금액, 회원인가, 섬인가, 기대하는 배송비]
cases = [
]
'''
fee_screen = lab(b, 'fee', '배송비 규칙: 여섯 개로 여덟 개 잡기',
    '''배송비 규칙입니다.

- 기본은 `3000` 원입니다.
- 주문 금액이 `30000` 원 **이상**이면 기본 배송비가 없습니다. 회원은 `20000` 원 **이상**이면 없습니다.
- 섬이면 `3000` 원이 **더** 붙습니다. 기본 배송비가 없어도 붙습니다.
- 주문 금액이 `0` 원이면 보낼 것이 없으니 무엇이든 `0` 원입니다.

이 규칙대로 짠 코드 하나와, 저마다 한 곳이 틀린 코드 **여덟 개**가 숨어 있습니다. `fee.py` 의 `cases` 에 테스트를 **여섯 개까지** 적어 틀린 코드를 모두 잡으세요. 하나는 `[주문 금액, 회원인가, 섬인가, 기대하는 배송비]` 이고, 뒤의 둘은 `True` 나 `False` 입니다.

`실행` 을 누르면 몇 개를 잡았는지 알려 줍니다. 어떤 코드인지는 알려 주지 않습니다.''',
    '규칙의 문장마다 "이 말을 잘못 읽은 사람은 어떻게 짤까?" 를 떠올리세요. 규칙에 나온 숫자는 저마다 바로 그 값과 바로 옆 값이 궁금합니다. 테스트 하나에 조건 두 개를 담으면 한 번에 둘을 잡습니다.',
    '''
    def f(total, member, island):
        if total == 0: return 0
        base = 0 if total >= (20000 if member else 30000) else 3000
        return base + (3000 if island else 0)
    ''',
    ['''
    def f(total, member, island):
        if total == 0: return 0
        base = 0 if total > (20000 if member else 30000) or (member and total == 20000) else 3000
        return base + (3000 if island else 0)
    ''', '''
    def f(total, member, island):
        if total == 0: return 0
        base = 0 if total >= 30000 or (member and total > 20000) else 3000
        return base + (3000 if island else 0)
    ''', '''
    def f(total, member, island):
        if total == 0: return 0
        base = 0 if total >= 20000 else 3000
        return base + (3000 if island else 0)
    ''', '''
    def f(total, member, island):
        if total == 0: return 0
        if total >= (20000 if member else 30000): return 0
        return 3000 + (3000 if island else 0)
    ''', '''
    def f(total, member, island):
        if total == 0: return 0
        if island: return 3000
        return 0 if total >= (20000 if member else 30000) else 3000
    ''', '''
    def f(total, member, island):
        base = 0 if total >= (20000 if member else 30000) else 3000
        return base + (3000 if island else 0)
    ''', '''
    def f(total, member, island):
        if total == 0: return 3000 if island else 0
        base = 0 if total >= (20000 if member else 30000) else 3000
        return base + (3000 if island else 0)
    ''', '''
    def f(total, member, island):
        if total == 0: return 0
        base = 0 if member or total >= 30000 else 3000
        return base + (3000 if island else 0)
    '''],
    FEE, '''[
    [30000, False, True, 3000],
    [20000, True, False, 0],
    [29999, False, False, 3000],
    [19999, True, True, 6000],
    [0, False, True, 0],
]''', 6, 3, '주문 금액, 회원인가, 섬인가', ['t', 'm', 'i'], "type(t) is int and t >= 0 and type(m) is bool and type(i) is bool",
    '''# 규칙의 숫자마다 바로 그 값과 하나 모자란 값을 넣는다
# 30000 이상: 딱 30000. 섬을 함께 넣어 "기본이 없어도 붙는다" 까지 한 번에 본다
# 29999: 회원이 아닌데 회원 규칙을 쓰는 코드를 잡는다 (20000 과 30000 사이)
# 19999 에 섬: 회원이면 무조건 없애는 코드와, 더하지 않고 바꿔 버리는 코드를 함께 잡는다
# 0 에 섬: 빈 주문을 안 본 코드와, 봤지만 섬 값은 받는 코드를 함께 잡는다
```edit /root/tests/fee.py
 cases = [
+    [30000, False, True, 3000],
+    [20000, True, False, 0],
+    [29999, False, False, 3000],
+    [19999, True, True, 6000],
+    [0, False, True, 0],
 ]
```
# 다섯 개로 다 잡힌다. 하나가 남으면 가장 흔한 주문(기본 배송비)을 넣어 사람이 읽기 좋게 한다''')

SPAN = '''
# [시간대 목록, 합친 결과]
cases = [
]
'''
span_screen = lab(b, 'spans', '시간대 합치기: 세 개로 일곱 개 잡기',
    '''시간대 `[시작, 끝]` 의 목록을 받아 합치는 함수입니다.

- 겹치거나 **맞닿은** 시간대(`[1, 3]` 과 `[3, 5]`)는 하나로 합칩니다.
- 받은 목록의 차례는 섞여 있을 수 있습니다.
- 합친 것은 시작이 빠른 차례로 돌려줍니다. 받은 것이 없으면 빈 목록입니다.

이번에는 틀린 코드가 **일곱 개**인데 테스트는 **세 개까지**입니다. `spans.py` 의 `cases` 에 `[시간대 목록, 합친 결과]` 를 적으세요. 예를 들면 `[[[1, 2]], [[1, 2]]]` 입니다. 시작은 끝보다 작습니다.''',
    '테스트 하나에 여러 상황을 담아야 합니다. 뒤섞인 차례, 맞닿음, 통째로 안긴 시간대, 떨어진 시간대가 한 목록에 함께 있을 수 있습니다. 끝을 잘못 고르는 코드는 긴 시간대 안에 짧은 것이 **통째로** 들어 있을 때 드러납니다.',
    '''
    def f(spans):
        out = []
        for s, e in sorted(spans):
            if out and s <= out[-1][1]: out[-1][1] = max(out[-1][1], e)
            else: out.append([s, e])
        return out
    ''',
    ['''
    def f(spans):
        out = []
        for s, e in spans:
            if out and s <= out[-1][1]: out[-1] = [min(out[-1][0], s), max(out[-1][1], e)]
            else: out.append([s, e])
        return sorted(out)
    ''', '''
    def f(spans):
        out = []
        for s, e in sorted(spans):
            if out and s < out[-1][1]: out[-1][1] = max(out[-1][1], e)
            else: out.append([s, e])
        return out
    ''', '''
    def f(spans):
        out = []
        for s, e in sorted(spans):
            if out and s <= out[-1][1]: out[-1][1] = e
            else: out.append([s, e])
        return out
    ''', '''
    def f(spans):
        out, cur = [], None
        for s, e in sorted(spans):
            if cur and s <= cur[1]: cur[1] = max(cur[1], e)
            else:
                if cur: out.append(cur)
                cur = [s, e]
        return out
    ''', '''
    def f(spans):
        spans = sorted(spans)
        out, cur = [], spans[0]
        for s, e in spans[1:]:
            if s <= cur[1]: cur[1] = max(cur[1], e)
            else: out.append(cur); cur = [s, e]
        return out + [cur]
    ''', '''
    def f(spans):
        out = []
        for s, e in sorted(spans):
            if out and s <= out[-1][1] + 1: out[-1][1] = max(out[-1][1], e)
            else: out.append([s, e])
        return out
    ''', '''
    def f(spans):
        out = []
        for s, e in sorted(spans, key=lambda x: x[1]):
            if out and s <= out[-1][1]: out[-1] = [min(out[-1][0], s), e]
            else: out.append([s, e])
        return out
    '''],
    SPAN, '''[
    [[], []],
    [[[7, 9], [1, 6], [2, 3], [9, 12], [4, 5]], [[1, 6], [7, 12]]],
]''', 3, 1, '시간대 목록', ['x'], "type(x) is list and all(type(p) is list and len(p) == 2 and all(type(v) is int for v in p) and p[0] < p[1] for p in x)",
    '''# 빈 목록은 다른 것과 섞을 수 없으니 하나를 쓴다
# 나머지를 한 목록에 모은다: 차례가 섞였고, [2, 3] 과 [4, 5] 는 [1, 6] 에 안겼고, [7, 9] 와 [9, 12] 는 맞닿았고, 6 과 7 은 떨어졌다
```edit /root/tests/spans.py
 cases = [
+    [[], []],
+    [[[7, 9], [1, 6], [2, 3], [9, 12], [4, 5]], [[1, 6], [7, 12]]],
 ]
```
# 6 과 7 을 붙여 둔 까닭: 정수라서 "하나 차이도 맞닿은 것" 으로 짠 코드가 있을 수 있다
# 실무에서는 이렇게 욱여넣지 않고 나눠 쓴다. 무엇이 깨졌는지 이름만 보고 알 수 있어야 하기 때문이다. 여기서는 어떤 상황이 있는지 모두 떠올리는 연습이다''')

CACHE = '''
# [용량, 일의 목록, get 마다 나온 값의 목록]
cases = [
]
'''
cache_screen = lab(b, 'cache', '기억이 있는 것 시험하기: 두 번에 일곱 개 잡기',
    '''**가장 오래 안 쓴 것**을 버리는 캐시입니다. 값을 기억하고 있어서, 입력 하나가 아니라 **일의 차례**로 시험해야 합니다.

- `["put", 이름, 수]`: 적습니다. 이미 있는 이름이면 값만 바꿉니다. 새 이름인데 꽉 차 있으면 **가장 오래 안 쓴 것** 하나를 버리고 적습니다.
- `["get", 이름]`: 값을 돌려줍니다. 없으면 `-1` 입니다.
- `put` 과 있는 이름의 `get` 은 모두 **쓴 것**으로 칩니다.

`cache.py` 의 `cases` 에 `[용량, 일의 목록, get 마다 나온 값의 목록]` 을 **두 개까지** 적어 틀린 코드 **일곱 개**를 모두 잡으세요. 예를 들면 `[1, [["put", "a", 5], ["get", "a"]], [5]]` 입니다. 용량은 1 이상입니다.''',
    '캐시 속은 보이지 않습니다. `get` 으로만 알 수 있으니, 버려졌어야 할 것과 **남아 있어야 할 것**을 둘 다 물어야 합니다. 용량이 작을수록 짧은 차례로 버리기를 일으킬 수 있습니다. 규칙의 "쓴 것" 이 두 가지인 것도 놓치지 마세요.',
    '''
    from collections import OrderedDict
    def f(size, ops):
        d, out = OrderedDict(), []
        for op, k, *v in ops:
            if op == 'get':
                if k in d: d.move_to_end(k); out.append(d[k])
                else: out.append(-1)
            else:
                if k not in d and len(d) == size: d.popitem(last=False)
                d[k] = v[0]; d.move_to_end(k)
        return out
    ''',
    [f'''
    from collections import OrderedDict
    def f(size, ops):
        d, out = OrderedDict(), []
        for op, k, *v in ops:
            if op == 'get':
                {g}
            else:
                {p}
        return out
    ''' for g, p in (
        ("out.append(d.get(k, -1))", "if k not in d and len(d) == size: d.popitem(last=False)\n                d[k] = v[0]; d.move_to_end(k)"),
        ("if k in d: d.move_to_end(k)\n                out.append(d.get(k, -1))", "if k not in d and len(d) == size: d.popitem(last=False)\n                d[k] = v[0]"),
        ("if k in d: d.move_to_end(k)\n                out.append(d.get(k, -1))", "if len(d) == size: d.popitem(last=False)\n                d[k] = v[0]; d.move_to_end(k)"),
        ("if k in d: d.move_to_end(k)\n                out.append(d.get(k, -1))", "if k not in d and len(d) == size + 1: d.popitem(last=False)\n                d[k] = v[0]; d.move_to_end(k)"),
        ("if k in d: d.move_to_end(k)\n                out.append(d.get(k, -1))", "if k not in d and len(d) == size: d.popitem()\n                d[k] = v[0]; d.move_to_end(k)"),
        ("if k in d: d.move_to_end(k)\n                out.append(d.get(k, -1))", "if k in d: d.move_to_end(k); continue\n                if len(d) == size: d.popitem(last=False)\n                d[k] = v[0]"),
        ("if k in d: d.move_to_end(k); out.append(d[k])\n                else:\n                    out.append(-1)\n                    if len(d) == size: d.popitem(last=False)\n                    d[k] = -1", "if k not in d and len(d) == size: d.popitem(last=False)\n                d[k] = v[0]; d.move_to_end(k)"))],
    CACHE, '''[
    [2, [["put", "a", 1], ["put", "b", 2], ["get", "a"], ["put", "c", 3], ["get", "b"], ["get", "a"], ["get", "c"]], [1, -1, 1, 3]],
    [2, [["put", "a", 1], ["put", "b", 2], ["put", "b", 9], ["get", "a"], ["get", "b"], ["put", "a", 5], ["put", "c", 3], ["get", "b"], ["get", "a"]], [1, 9, -1, 5]],
]''', 2, 2, '용량, 일의 목록', ['n', 'o'], "type(n) is int and n >= 1 and type(o) is list and all(type(x) is list and type(x[1]) is str and (x[0] == 'get' and len(x) == 2 or x[0] == 'put' and len(x) == 3 and type(x[2]) is int) for x in o)",
    '''# 첫째: 읽은 것도 쓴 것인가. a 를 읽어 두었으니 c 가 들어올 때 b 가 나가야 한다
#   끝에 없는 b, 남은 a, 새로 온 c 를 모두 묻는다. b 를 먼저 묻는 것은 "없는 것을 물으면 자리를 차지하는" 코드까지 잡으려는 것이다
# 둘째: 있는 이름에 다시 적기. 꽉 차 있어도 a 는 나가지 않고, b 의 값은 9 로 바뀐다
#   a 에 다시 적은 뒤 c 를 넣으면 b 가 나가야 한다. 적은 것도 쓴 것이기 때문이다
```edit /root/tests/cache.py
 cases = [
+    [2, [["put", "a", 1], ["put", "b", 2], ["get", "a"], ["put", "c", 3], ["get", "b"], ["get", "a"], ["get", "c"]], [1, -1, 1, 3]],
+    [2, [["put", "a", 1], ["put", "b", 2], ["put", "b", 9], ["get", "a"], ["get", "b"], ["put", "a", 5], ["put", "c", 3], ["get", "b"], ["get", "a"]], [1, 9, -1, 5]],
 ]
```
# 상태가 있는 것을 시험할 때는 "무엇이 나갔나" 와 "무엇이 남았나" 를 짝으로 묻는다. 하나만 물으면 둘 다 버리는 코드가 지나간다''')

b.choice('답을 모를 때의 테스트',
         '음식값을 여럿이 나누는 함수 `split(total, n)` 이 있습니다. 100원 단위로 나누고, 남는 돈은 앞사람부터 100원씩 더 냅니다. 큰 금액을 무작위로 천 번 넣어 보려는데 **기대하는 답을 일일이 적을 수 없습니다.** 어떤 것을 확인하면 될까요? `total` 은 늘 100의 배수입니다.',
         '어떤 `total` 과 `n` 을 넣어도 늘 참이어야 하는 것은 무엇인가요? 나누어떨어지지 않는 10,000원을 셋이 나눌 때를 떠올려 보세요.',
         ['모두 같은 금액을 낸다', '첫 사람이 마지막 사람보다 늘 100원을 더 낸다', '합이 `total` 이고, 차이는 많아야 100원이다', '사람이 하나 늘면 모두가 내는 돈이 100원씩 줄어든다'], 2,
         '**합이 그대로**이고 **고르게 나눴다**는 두 가지가 이 함수의 뜻입니다. 답을 몰라도 확인할 수 있고, 하나를 빠뜨리거나 두 번 더하는 실수는 거의 여기서 걸립니다. 10,000원을 셋이 나누면 3,400 / 3,300 / 3,300 이라 모두 같지는 않고, 딱 나눠지면 첫 사람과 마지막 사람이 같습니다. 정렬이라면 "차례가 맞고 들어간 것이 그대로 있다", 압축이라면 "풀면 처음과 같다" 가 이런 성질입니다. 면접에서 테스트를 물으면 예시 몇 개 뒤에 이 한마디를 더하세요.')

plain(b, {2: fee_screen, 3: span_screen, 4: cache_screen})

if __name__ == '__main__':
    preview(b)
