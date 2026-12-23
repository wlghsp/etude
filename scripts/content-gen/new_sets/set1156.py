import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
from algo_fn import fn
# 세트 1156: 알고리즘 단원 133(이진 탐색) 첫 세트. 객관식 5 + 빈칸 2 + 순서 1 + 실습 2.
# 근거: 2026-12-09 Jiho "진행"(남은 6단원). 명세 docs/specs/spec_algorithm_category.md.
# 샌드박스 linux(python3 3.10). 실습 두 개:
#   1) 한 번에 0.5초 걸리는 점검(check_build N)으로 빌드 1~2000 중 처음 깨진 빌드를 찾는다. 하나씩 하면 최악 1000초, 절반씩이면 11번. 호출 기록으로 20번 이하인지 본다.
#   2) 시각순으로 정렬된 로그 20만 줄에서 시간 구간의 줄 수를 센다(bisect).
#   값은 setup 마다 무작위이고 기대값은 /var/tmp/.lab_* 에 남긴다(학습자가 root 라 읽을 수 있지만 위협 모델 안이다, 1115 와 같음).
# 겹침: Git 분야가 git bisect 를 이미 다룬다(373 bisect run·log -S, 149 순서 문제, 746 skip, 95 객관식). 그래서 git 명령은 묻지 않고,
#   점검 스크립트를 직접 절반씩 부르는 반복문(경계·호출 횟수)과 bisect 모듈만 다룬다. git bisect 는 해설에 한 줄로만 잇는다.

BISECT_GEN = r'''import os, random
r = random.Random()
bad = r.randint(300, 1990)
os.makedirs('/root/algo/builds', exist_ok=True)
open('/root/algo/builds/check_build', 'w').write(f"""#!/bin/sh
# 빌드 번호 N 의 산출물을 받아 점검한다(0.5초 걸림). 통과하면 종료 코드 0, 깨졌으면 1. 1 <= N <= 2000
n="$1"
case "$n" in ''|*[!0-9]*) echo "usage: check_build N" >&2; exit 2;; esac
[ "$n" -ge 1 ] && [ "$n" -le 2000 ] || {{ echo "no such build: $n" >&2; exit 2; }}
echo "$n" >> /var/tmp/.lab_calls
sleep 0.5
[ "$n" -lt {bad} ] && exit 0
exit 1
""")
os.chmod('/root/algo/builds/check_build', 0o755)
open('/var/tmp/.lab_bad', 'w').write(f'{bad}\n')
'''
BISECT_SETUP = (f"rm -rf /root/algo/builds /tmp/first_bad.txt /var/tmp/.lab_bad /var/tmp/.lab_calls && mkdir -p /root/algo && "
                f"echo {base64.b64encode(BISECT_GEN.encode()).decode()} | base64 -d > /var/tmp/.lab_gen.py && python3 /var/tmp/.lab_gen.py; rc=$?; rm -f /var/tmp/.lab_gen.py; exit $rc")


def same(f, h):
    """빈 줄과 줄 끝 공백을 빼고 기대값과 같은지"""
    return f'[ -s {h} ] && [ "$(sed "s/[ \\t]*$//" {f} 2>/dev/null | grep .)" = "$(grep . {h})" ]'


b = SetBuilder(1156, '이진 탐색: 절반씩 줄여 경계 찾기, 처음 깨진 빌드와 시간 구간',
               '정렬된 데이터에서 "처음으로 조건이 바뀌는 곳"을 절반씩 줄여 찾는 법을 익힙니다. bisect_left·bisect_right 의 차이, 구간의 개수 세기, 경계 실수, '
               '답을 직접 절반씩 줄여 찾는 방법을 다루고, 실습에서 느린 점검을 절반씩 불러 처음 깨진 빌드를 찾고, 정렬된 로그에서 시간 구간을 찾습니다.',
               'linux', '알고리즘', 133, 70, '🔍',
               [{"title": "Python 문서: bisect", "url": "https://docs.python.org/3/library/bisect.html"},
                {"title": "Python 문서: 정렬된 리스트 검색", "url": "https://docs.python.org/3/library/bisect.html#searching-sorted-lists"}], 1156)
b.use_case = '언제부터 깨졌는지, 몇 시부터 몇 시까지 몇 건인지를 처음부터 다 훑지 않고 몇 번 만에 짚어 낼 수 있어요.'

b.choice('이진 탐색을 쓸 수 있는 조건',
         '다음 중 이진 탐색으로 **바로** 찾을 수 없는 것은 무엇일까요?',
         '이진 탐색은 가운데를 보고 "왼쪽 절반/오른쪽 절반" 중 하나를 버릴 수 있어야 합니다.',
         ['도착 순서대로 쌓인 로그에서 응답 시간이 900ms 인 줄', '시각순으로 쌓인 로그에서 10시 15분이 처음 나오는 줄', '정렬된 IP 구간표에서 어떤 IP 가 든 구간', '어느 빌드부터 테스트가 깨졌는지(그 뒤로 계속 깨짐)'], 0,
         '도착 순서 로그는 응답 시간 기준으로 정렬돼 있지 않아 가운데를 봐도 어느 쪽을 버릴지 알 수 없습니다(한 번 훑거나 먼저 정렬해야 합니다). '
         '시각순 로그, 정렬된 구간표, "한 번 깨지면 계속 깨지는" 빌드 기록은 모두 한쪽 방향으로 정렬된 조건이라 절반씩 버릴 수 있습니다.')

b.fill('처음으로 x 이상인 위치',
       '정렬된 리스트 `times` 에서 **처음으로 x 이상**인 원소의 위치를 구합니다. 빈칸을 고르세요.',
       'x 와 같은 값이 있으면 그 값들의 **왼쪽 끝**을 돌려주는 함수입니다.',
       'import bisect\ni = bisect.{0}(times, x)',
       ['bisect_left', 'bisect_right', 'insort', 'index'], [0],
       '`bisect_left` 는 x 를 넣어도 정렬이 유지되는 가장 왼쪽 자리, 곧 처음으로 x 이상인 위치입니다. `bisect_right` 는 같은 값들의 오른쪽 끝(처음으로 x 보다 큰 위치), '
       '`insort` 는 정렬을 유지하며 넣기, `list.index` 는 앞에서부터 훑는 O(n) 입니다.')

b.choice('같은 값이 몇 개인지',
         '정렬된 리스트 `xs` 에 값 500 이 몇 개 들었는지 O(log n) 으로 세려고 합니다. 알맞은 식은 무엇일까요?',
         '500 들의 왼쪽 끝과 오른쪽 끝을 각각 구하면 됩니다.',
         ['`bisect_right(xs, 500) - bisect_left(xs, 500)`', '`bisect_left(xs, 500) - bisect_right(xs, 500)`', '`bisect_left(xs, 501) - bisect_left(xs, 499)`', '`xs.count(500)`'], 0,
         '오른쪽 끝(처음으로 500 보다 큰 위치)에서 왼쪽 끝(처음으로 500 이상인 위치)을 빼면 500 의 개수입니다. 반대로 빼면 음수, '
         '499·501 로 하면 499 이상 501 미만이라 499 까지 함께 세어 틀리고(정수라면 `bisect_left(xs, 501) - bisect_left(xs, 500)` 이어야 합니다), `count` 는 O(n) 입니다. 구간 [a, b) 의 개수도 `bisect_left(xs, b) - bisect_left(xs, a)` 로 같은 방식입니다.')

b.choice('절반씩이면 몇 번',
         '마지막으로 괜찮았던 빌드와 지금 사이에 빌드가 **1,000개** 있습니다. 가운데 빌드를 점검해 절반씩 줄여 가며 처음 깨진 빌드를 찾으면 점검을 대략 몇 번 하게 될까요?',
         '한 번 돌릴 때마다 후보가 절반으로 줄어듭니다.',
         ['약 10번', '약 100번', '약 500번', '약 1,000번'], 0,
         '2¹⁰ = 1024 라 절반씩 10번이면 한 커밋이 남습니다. 앞에서부터 하나씩 돌리면 최악 1,000번입니다. 단 "한 번 깨지면 그 뒤로 계속 깨진다"는 조건이 맞아야 합니다. '
         '중간에 고쳐졌다 다시 깨지면 엉뚱한 빌드를 가리킵니다. 커밋 단위로 이 일을 해 주는 것이 `git bisect` 입니다.')

b.choice('끝나지 않는 이진 탐색',
         '"처음으로 `ok(i)` 가 거짓이 되는 i" 를 찾는 코드가 가끔 끝나지 않습니다. `ok` 는 앞쪽에서 참, 어느 지점부터 거짓입니다. 원인으로 알맞은 것은 무엇일까요?\n\n'
         '```python\nlo, hi = 0, n\nwhile lo < hi:\n    mid = (lo + hi) // 2\n    if ok(mid):\n        lo = mid\n    else:\n        hi = mid\n```',
         'lo 와 hi 가 1 차이일 때 mid 가 무엇이 되는지 따라가 보세요.',
         ['참일 때 `lo = mid` 라서 범위가 줄지 않는다', '`hi = mid` 를 `hi = mid - 1` 로 써야 한다', '`mid` 를 `(lo + hi + 1) // 2` 로 구해야 한다', '`while lo < hi` 를 `lo <= hi` 로 써야 한다'], 0,
         'lo=3, hi=4 면 mid=3 이고, ok(3) 이 참이면 lo=3 그대로라 영원히 돕니다. mid 가 참이면 답은 mid 보다 뒤이므로 `lo = mid + 1` 이 맞습니다. '
         '`hi = mid - 1` 은 mid 가 답일 때 답을 버리고, mid 를 올림으로 바꾸면 이번엔 hi 쪽이 줄지 않을 수 있으며, `<=` 는 lo=hi 에서 또 돕니다. 경계를 줄 때 "mid 를 남길지 버릴지"를 먼저 정합니다.')

b.order('처음 깨진 빌드를 절반씩 찾기',
        '빌드 lo 는 괜찮고 빌드 hi 는 깨졌다는 것을 압니다(그 사이 어딘가부터 계속 깨짐). 처음 깨진 빌드를 찾는 반복 한 바퀴를 순서대로 놓으세요.',
        '"괜찮은 쪽 끝"과 "깨진 쪽 끝"이 늘 하나씩 남도록 범위를 줄입니다. 먼저 끝났는지부터 봅니다.',
        ['점검 결과에 따라 lo 또는 hi 를 mid 로 옮긴다', 'hi - lo 가 1 이면 멈추고 hi 를 답으로 한다', 'mid = (lo + hi) // 2 를 정한다', 'check_build mid 로 점검한다'],
        [1, 2, 3, 0],
        '끝났는지(lo 와 hi 가 붙었는지) 보고, 가운데를 정하고, 점검하고, 괜찮으면 lo = mid, 깨졌으면 hi = mid 로 옮깁니다. lo 는 늘 괜찮고 hi 는 늘 깨진 빌드라, 둘이 붙으면 hi 가 처음 깨진 빌드입니다. '
        'mid 를 버리지 않고 끝으로 삼기 때문에 lo = mid + 1 같은 경계 실수가 없습니다.')

b.fill('가운데 위치 구하기',
       '이진 탐색에서 lo 와 hi 사이의 가운데 **정수** 위치를 구합니다. 빈칸을 고르세요.',
       '나눗셈 결과를 정수로 내림하는 연산자입니다.',
       'mid = (lo + hi) {0} 2',
       ['//', '/', '%', '**'], [0],
       '`//` 는 내림 나눗셈이라 정수 위치가 나옵니다. `/` 는 3.5 같은 실수가 나와 리스트 위치로 쓸 수 없고, `%` 는 나머지, `**` 는 거듭제곱입니다. '
       '파이썬 정수는 넘치지 않아 `(lo + hi) // 2` 로 충분합니다(다른 언어에서는 `lo + (hi - lo) / 2` 로 넘침을 피합니다).')

b.choice('답을 절반씩 줄여 찾기',
         '작업 2만 개를 순서대로 서버 한 대가 처리합니다. 처리량을 초당 c 로 정하면 걸리는 시간을 바로 계산할 수 있고, c 가 클수록 시간은 줄어듭니다. **1시간 안에 끝나는 가장 작은 c** 를 찾는 가장 알맞은 방법은 무엇일까요?',
         'c 에 따라 "1시간 안에 끝나나?"의 답이 어느 지점에서 거짓→참으로 한 번만 바뀝니다.',
         ['c 의 범위를 절반씩 줄이며 "1시간 안에 끝나나"를 확인한다', 'c 를 1부터 하나씩 올리며 확인한다', '모든 c 에 대해 시간을 계산해 표로 만든 뒤 고른다', 'c 를 무작위로 여러 번 골라 가장 작은 것을 쓴다'], 0,
         '조건이 c 에 대해 한 번만 바뀌면(단조) 답 자체를 이진 탐색할 수 있습니다. 범위가 1~100만이면 약 20번 확인으로 끝납니다. 하나씩 올리면 최악 100만 번, 표 만들기도 같고, 무작위는 가장 작은 값을 보장하지 않습니다.')

b.nt('느린 점검을 절반씩 불러 처음 깨진 빌드 찾기',
     '`/root/algo/builds/check_build N` 은 빌드 N(1~2000)을 점검하는 데 **0.5초** 걸리고, 통과하면 종료 코드 0, 깨졌으면 1 입니다. 빌드 1 은 괜찮고 빌드 2000 은 깨졌으며, 어느 빌드부터 그 뒤로 계속 깨집니다.\n\n'
     '**처음으로 깨진 빌드 번호**를 `/tmp/first_bad.txt` 에 적으세요. 하나씩 다 부르면 최악 15분이 넘습니다. `check_build` 는 **20번 이하**로만 부르세요(부른 기록이 남습니다).',
     'lo=1(괜찮음), hi=2000(깨짐)에서 시작해 `hi - lo > 1` 인 동안 가운데를 점검하고, 괜찮으면 lo, 깨졌으면 hi 를 가운데로 옮기세요. 끝나면 hi 가 답입니다. '
     '셸이라면 `if /root/algo/builds/check_build $mid; then ...` 처럼 종료 코드로 나누고, 파이썬이라면 `subprocess.run([...]).returncode` 를 봅니다.',
     "lo=1; hi=2000\nwhile [ $((hi - lo)) -gt 1 ]; do\n  mid=$(( (lo + hi) / 2 ))\n  if /root/algo/builds/check_build $mid; then lo=$mid; else hi=$mid; fi\ndone\necho $hi > /tmp/first_bad.txt\ncat /tmp/first_bad.txt\n\n"
     "# 2000 개를 11번(2^11 = 2048) 점검으로 찾는다. lo 는 늘 괜찮은 빌드, hi 는 늘 깨진 빌드로 유지하는 것이 경계 실수를 막는 요령\n"
     "# 커밋 단위로 같은 일을 하는 것이 git bisect run 이다(Git 분야 세트 373)",
     BISECT_SETUP,
     [chk('처음 깨진 빌드 번호가 맞다', same('/tmp/first_bad.txt', '/var/tmp/.lab_bad')),
      chk('점검을 20번 이하로 불렀다', 'n=$(grep -c . /var/tmp/.lab_calls 2>/dev/null); [ -n "$n" ] && [ "$n" -ge 1 ] && [ "$n" -le 20 ]')])

fn(b, 'log_lines', '정렬된 로그에서 시간 구간 찾기', 'times, start, end',
    r'''
로그 줄의 시각 `times` 가 이른 것부터 있습니다. 시각은 모두 `"10:15:03"` 꼴이라 글자 순서가 곧 시간 순서입니다.

**`start` 이상 `end` 미만**인 로그의 첫 줄과 마지막 줄 번호(1부터)를 `[첫 줄, 마지막 줄]` 로 반환하세요. 그런 줄이 없으면 빈 리스트입니다.
''', r'''
0 ≤ `times` 의 길이 ≤ 200,000
`start` < `end`
''',
    [(['10:14:58', '10:15:00', '10:15:00', '10:17:31', '10:20:00'], '10:15:00', '10:20:00'),
     (['09:00:00', '11:00:00'], '10:00:00', '10:30:00')],
    ['10:15:00 은 시작에 들고 10:20:00 은 "미만" 이라 빠집니다. 2번째 줄부터 4번째 줄까지라 `[2, 4]` 입니다.',
     '두 줄 사이에 구간이 놓여 해당하는 줄이 없습니다.'],
    '`bisect_left(times, x)` 는 x 이상인 값이 처음 나오는 자리(0부터)입니다. `start` 와 `end` 로 한 번씩 부르면 구간의 앞과 바로 뒤가 나옵니다. 끝이 "미만" 이라 둘 다 `bisect_left` 입니다.',
    r'''
from bisect import bisect_left

def solution(times, start, end):
    first = bisect_left(times, start)          # start 이상인 첫 자리
    stop = bisect_left(times, end)             # end 이상인 첫 자리
    return [first + 1, stop] if first < stop else []
''', r'''
시작과 끝을 한 번씩 이진 탐색: O(log N). 로그가 1억 줄이어도 서른 번 안에 찾는다
앞에서부터 훑어도 답은 같지만, 같은 로그에 여러 번 물으면 차이가 커진다
''',
    gen=r'''
def hms(t): return f'{t // 3600:02d}:{t % 3600 // 60:02d}:{t % 60:02d}'
def make(r, n, w):
    a = r.randint(0, 60000); ts = sorted(r.randint(a, a + w) for _ in range(n))
    s, e = sorted(r.sample(range(max(0, a - w // 5), a + w + w // 5 + 2), 2))
    if n and r.random() < .5: s = r.choice(ts)
    if s >= e: e = s + 1
    return json.dumps([[hms(t) for t in ts], hms(s), hms(e)])
def cases():
    r = random.Random(1)
    return ['[[], "10:00:00", "11:00:00"]'] + [make(r, r.randint(1, 40), r.choice([10, 60, 4000])) for _ in range(14)]
def big(): return make(random.Random(2), 200000, 20000)
''',
    read='json.loads(s)', show='str(r)',
    brute=r'''
import json
def solve(x):
    ts, s, e = json.loads(x)
    k = [i for i, t in enumerate(ts, 1) if s <= t < e]
    return str([k[0], k[-1]] if k else [])
''')

if __name__ == '__main__':
    preview(b)
