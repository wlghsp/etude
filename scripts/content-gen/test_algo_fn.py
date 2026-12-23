# 함수 문제 하네스(new_sets/algo_fn.py)의 동작 점검. root 와 setpriv 가 필요해 실습 이미지에서 돌린다:
#   docker run --rm --cpus=1 -v "$PWD":/w:ro -w /w etude-linux python3 -B scripts/content-gen/test_algo_fn.py
import ast, base64, gzip, json, os, re, subprocess, sys, unittest
D = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [D, os.path.join(D, 'new_sets')]
from gen_pilot_sets import SetBuilder
import algo_fn

B = SetBuilder(1, 't', 'd', 'linux', 'c', 1, 1, 'x', [], 1)
algo_fn.fn(B, 'half', '절반', 'nums, k', '절반을 반환하세요.', '없음', [([4, 2], 1), ([], 0)], ['a', 'b'], '힌트',
           'def solution(nums, k):\n    return [x / 2 + k for x in nums]', '설명',
           gen="def cases(): return ['1 2 3', '9']\ndef big(): return '5 ' * 1000", read='(I(t), 1)', brute='')
Q = B.Q[0]


def play(code, mode='grade'):
    f = Q['editor']['file']
    os.makedirs(os.path.dirname(f), exist_ok=True)
    if code is None:
        if os.path.exists(f): os.remove(f)
    else:
        with open(f, 'w') as h: h.write(code)
    cmd = Q['checks'][0]['cmd'] if mode == 'grade' else Q['editor']['run']
    r = subprocess.run(['sh', '-c', cmd], capture_output=True, text=True, timeout=30)
    return json.loads(r.stdout.strip().split('\n')[-1])['tests']


class Harness(unittest.TestCase):
    def test_right_answer(self):
        t = play('class Solution:\n    def half(self, nums, k):\n        return tuple(x * 0.5 + k for x in nums)')   # 튜플, 실수 계산 순서 차이
        self.assertEqual([x['group'] for x in t], ['예시', '예시', '숨은', '숨은', '큰 입력'])
        self.assertTrue(all(x['ok'] for x in t), t)

    def test_starter_and_nothing_fail(self):
        self.assertFalse(all(x['ok'] for x in play(Q['editor']['starter'])))
        self.assertEqual(play(None)[0]['why'], 'missing')
        self.assertEqual(play('def half(nums, k):\n    return []')[0]['why'], 'missing')
        self.assertEqual(play('class Solution:\n    def other(self, nums, k):\n        return []')[0]['why'], 'missing')

    def test_starter_is_class_with_type_hints(self):
        self.assertEqual(Q['editor']['starter'], 'class Solution:\n    def half(self, nums: List[int], k: int) -> List[float]:\n        ')
        F = algo_fn.Fn('sum_up', ['a'], [([[1, 'x']],)], '''
import sys
LIM = 3

def helper(v):
    return v

def solution(a):
    # solution(a) 를 다시 부른다
    return solution(a[1:]) + [helper(a[0])] if a else []''', 'def cases(): return []\ndef big(): return ""', '(t,)', '', 'str(r)', False)
        self.assertEqual(F.sol, '''import sys
LIM = 3

def helper(v):
    return v

class Solution:
    def sumUp(self, a: List[List[str | int]]) -> List[List[str | int]]:
        # self.sumUp(a) 를 다시 부른다
        return self.sumUp(a[1:]) + [helper(a[0])] if a else []
''')
        self.assertEqual(F.call([[[1, 'x'], [2, 'y']]]), [[2, 'y'], [1, 'x']])

    def test_hints(self):
        h = algo_fn._hint
        self.assertEqual([h([[]]), h([[], [1]]), h([1, None]), h([1, 2.5]), h([[[1], 'a']]), h([[1, [2]]]), h([True, 1])],
                         ['List', 'List[int]', 'Optional[int]', 'float', 'List', 'List', 'int | bool'])

    def test_example_only_answer_fails_and_shows_one_case(self):
        t = play('class Solution:\n    def half(self, nums, k):\n        return [3.0, 2.0] if nums else []')
        self.assertEqual([x['ok'] for x in t], [True, True, False, False, False])
        self.assertEqual((t[2]['input'], t[2]['want']), ([['nums', '[1, 2, 3]'], ['k', '1']], '[1.5, 2.0, 2.5]'))
        self.assertNotIn('input', t[3])

    def test_run_uses_examples_only_and_keeps_print(self):
        t = play('class Solution:\n    def half(self, nums, k):\n        print("보기", k)\n        return []', 'run')
        self.assertEqual([x['ok'] for x in t], [False, True])
        self.assertEqual((t[0]['rep'], t[0]['out']), ('[]', '보기 1\n'))

    def test_empty_body_says_what_to_do(self):
        t = play(Q['editor']['starter'], 'run')
        self.assertEqual(t[0]['why'], 'error')
        self.assertIn('2번째 줄의 함수 안쪽이 비어 있어요', t[0]['err'])
        self.assertNotIn('Traceback', t[0]['err'])
        t = play('class Solution:\n    def half(self, nums, k):\n        for x in nums:\n        return 1', 'run')   # 다른 문법 오류는 파이썬 글 그대로
        self.assertIn('IndentationError', t[0]['err'])

    def test_common_names_need_no_import(self):
        t = play('class Solution:\n    def half(self, nums: List[int], k: Optional[int]) -> List[float]:\n        d = defaultdict(int); q = deque(nums); h = []; heappush(h, inf); Counter(nums); bisect_left(nums, 1); bisect.bisect_left(nums, 1); heapq.heappop(h); collections.deque(); math.gcd(4, 2); cache; accumulate\n        assert pow(2, 3, 5) == 3\n        return [x / 2 + k for x in q]')
        self.assertTrue(all(x['ok'] for x in t), t)

    def test_error_points_at_learner_code(self):
        t = play('class Solution:\n    def half(self, nums, k):\n        return nums[99]', 'run')
        self.assertEqual(t[0]['why'], 'error')
        self.assertIn('line 3', t[0]['err'])
        self.assertIn('IndexError', t[0]['err'])
        self.assertNotIn('drv.py', t[0]['err'])

    def test_timeout_stops_the_rest(self):
        t = play('class Solution:\n    def half(self, nums, k):\n        while True: pass')
        self.assertEqual([x.get('why') for x in t], ['timeout'] + ['skipped'] * 4)

    def test_kind_of_value(self):
        self.assertEqual(play('class Solution:\n    def half(self, nums, k):\n        return {1, 2}', 'run')[0]['why'], 'type')
        self.assertFalse(algo_fn_same(1, True) or algo_fn_same(1.0, True))
        self.assertTrue(algo_fn_same([1.0000000001], [1]))

    def test_learner_runs_as_nobody(self):
        t = play('import os\nclass Solution:\n    def half(self, nums, k):\n        print(os.getuid())\n        return []', 'run')
        self.assertEqual(t[0]['out'].strip(), '65534')

    def test_run_command_does_not_hold_the_answer(self):
        harness = gzip.decompress(base64.b64decode(Q['editor']['run'].split('echo ')[1].split(' ')[0])).decode()
        cfg = json.loads(ast.literal_eval(re.search(r'^CFG = json.loads\((.*)\)$', harness, re.M).group(1)))
        self.assertEqual(set(cfg), {'file', 'method', 'params', 'driver', 'examples', 'limit'})


def algo_fn_same(a, b):
    ns = {}
    src = algo_fn.HARNESS
    exec(src[src.index('def same('):src.index('def limits(')], ns)
    return ns['same'](a, b)


if __name__ == '__main__':
    unittest.main()
