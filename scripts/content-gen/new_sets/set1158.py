import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1158: 알고리즘 단원 134(투 포인터와 윈도우) 첫 세트. 객관식 5 + 빈칸 2 + 순서 1 + 실습 2.
# 근거: 2026-12-09 Jiho "진행"(남은 6단원). 명세 docs/specs/spec_algorithm_category.md.
# 샌드박스 linux(python3 3.10). 실습 두 개:
#   1) 하루치 요청 로그에서 요청이 가장 몰린 5분 구간(시작 시각과 건수)을 두 포인터로 찾는다.
#   2) 요청 5만 줄에서 오류가 3번 이하인 가장 긴 연속 구간의 길이를 찾는다(조건을 넘으면 왼쪽을 당긴다).
#   값은 setup 마다 무작위이고 기대값은 /var/tmp/.lab_* 에 남긴다(학습자가 root 라 읽을 수 있지만 위협 모델 안이다, 1115 와 같음).
# 겹침: 728(리눅스)이 awk 로 "W 초 안에 N 번 이상 실패한 IP"(IP 마다 슬라이딩 윈도)를 다룬다. 여기서는 IP 구분 없이 가장 몰린 구간 하나,
#   조건(오류 수)을 지키는 가장 긴 구간을 다룬다. 처리율 제한(시스템 설계 1071·863)의 고정 윈도 경계 문제는 묻지 않는다.
#   같은 단원 1159(코드 실습)는 숨은 입력·큰 입력으로 채점하는 프로그램이다.

PEAK_GEN = r'''import random
r = random.Random()
ts = []
for _ in range(30000):
    ts.append(r.randint(9 * 3600, 18 * 3600 - 1))
c = r.randint(10 * 3600, 17 * 3600)
for _ in range(r.randint(400, 700)):
    ts.append(c + r.randint(0, 420))
ts.sort()
paths = ['/api/orders', '/api/users', '/api/search', '/login', '/api/cart']
def hms(t):
    return f'{t // 3600:02d}:{t % 3600 // 60:02d}:{t % 60:02d}'
open('/root/algo/day.log', 'w').write(''.join(f'2026-12-09T{hms(t)} GET {r.choice(paths)} 200\n' for t in ts))
best, bs, j = 0, None, 0
for i in range(len(ts)):
    if i and ts[i] == ts[i - 1]:
        continue
    while j < len(ts) and ts[j] < ts[i] + 300:
        j += 1
    if j - i > best:
        best, bs = j - i, ts[i]
open('/var/tmp/.lab_peak', 'w').write(f'{hms(bs)} {best}\n')
'''
PEAK_SETUP = (f"rm -f /root/algo/day.log /tmp/peak5m.txt /var/tmp/.lab_peak && mkdir -p /root/algo && "
              f"echo {base64.b64encode(PEAK_GEN.encode()).decode()} | base64 -d > /var/tmp/.lab_gen.py && python3 /var/tmp/.lab_gen.py; rc=$?; rm -f /var/tmp/.lab_gen.py; exit $rc")

OK_GEN = r'''import random
r = random.Random()
p = r.choice([0.01, 0.015, 0.02])
st = [500 if r.random() < p else 200 for _ in range(50000)]
open('/root/algo/req.log', 'w').write(''.join(f'id={i + 1} status={s}\n' for i, s in enumerate(st)))
best, left, bad = 0, 0, 0
for right, s in enumerate(st):
    bad += s == 500
    while bad > 3:
        bad -= st[left] == 500
        left += 1
    best = max(best, right - left + 1)
open('/var/tmp/.lab_ok', 'w').write(f'{best}\n')
'''
OK_SETUP = (f"rm -f /root/algo/req.log /tmp/longest_ok.txt /var/tmp/.lab_ok && mkdir -p /root/algo && "
            f"echo {base64.b64encode(OK_GEN.encode()).decode()} | base64 -d > /var/tmp/.lab_gen.py && python3 /var/tmp/.lab_gen.py; rc=$?; rm -f /var/tmp/.lab_gen.py; exit $rc")


def same(f, h):
    """빈 줄과 줄 끝 공백을 빼고 기대값과 같은지"""
    return f'[ -s {h} ] && [ "$(sed "s/[ \\t]*$//" {f} 2>/dev/null | grep .)" = "$(grep . {h})" ]'


b = SetBuilder(1158, '투 포인터와 윈도우: 구간을 밀며 한 번에 훑기, 가장 몰린 5분과 오류 3번 이하 최장 구간',
               '연속 구간의 합·개수를 매번 새로 세지 않고 한쪽에서 더하고 다른 쪽에서 빼며 밀고 가는 법, 정렬된 두 끝에서 좁혀 오는 법, '
               '조건을 넘으면 왼쪽을 당기는 가변 윈도와 그 비용(O(N))을 익힙니다. 터미널에서는 하루치 로그에서 요청이 가장 몰린 5분을 찾고, 오류가 3번 이하인 가장 긴 연속 구간을 찾습니다.',
               'linux', '알고리즘', 134, 90, '🪟',
               [{"title": "Python 문서: collections.deque", "url": "https://docs.python.org/3/library/collections.html#collections.deque"}], 1158)
b.use_case = '"가장 몰린 5분", "오류가 거의 없던 가장 긴 시간"처럼 연속 구간을 묻는 질문을 로그를 한 번만 훑어 답할 수 있어요.'

b.choice('윈도를 한 칸 밀 때',
         '분당 요청 수 N 개에서 **연속 K 분의 합**이 가장 큰 곳을 찾습니다. 구간을 한 칸씩 밀 때마다 K 개를 다시 더하면 O(N·K) 입니다. 더 빠른 방법은 무엇일까요?',
         '한 칸 밀면 구간에서 바뀌는 값은 몇 개일까요?',
         ['들어온 값을 더하고 나간 값을 뺀다', '구간마다 K 개를 정렬한 뒤 더한다', 'K 를 절반으로 나눠 두 번 더한다', '구간 합을 모두 집합에 넣어 둔다'], 0,
         '한 칸 밀면 오른쪽에 하나 들어오고 왼쪽에서 하나 나갈 뿐이라 `s += x[i] - x[i - K]` 한 번이면 됩니다. 전체 O(N) 입니다. 정렬은 합과 상관없이 비용만 늘고, '
         '반으로 나눠도 O(N·K) 그대로이며, 집합은 구간 합을 구하는 데 도움이 되지 않습니다.')

b.choice('두 끝에서 좁혀 오기',
         '**오름차순으로 정렬된** 작업 크기 목록에서 합이 정확히 T 인 두 작업을 찾습니다. 왼쪽 끝 `i`, 오른쪽 끝 `j` 에서 시작해 `xs[i] + xs[j]` 가 **T 보다 작으면** 어떻게 해야 할까요?',
         '합을 키우려면 어느 쪽 값을 바꿔야 할까요?',
         ['`i` 를 오른쪽으로 한 칸 옮긴다', '`j` 를 왼쪽으로 한 칸 옮긴다', '`i` 와 `j` 를 함께 한 칸씩 옮긴다', '`i` 를 처음으로 되돌리고 `j` 를 옮긴다'], 0,
         '합이 작으면 더 큰 값이 필요하고, `i` 를 오른쪽으로 옮기면 xs[i] 가 커집니다. `j` 를 왼쪽으로 옮기면 합이 더 작아지고, 둘 다 옮기면 답을 건너뛸 수 있으며, 되돌리면 O(N²) 로 돌아갑니다. '
         '`xs[i] + xs[j] < T` 이면 `xs[i]` 는 남은 가장 큰 값 `xs[j]` 와 더해도 모자라니, 남은 어떤 짝과도 T 가 될 수 없어 버려도 됩니다. 정렬이 전제입니다.')

b.choice('안쪽에 while 이 있는데 O(N)',
         '"오류가 K 번 이하인 가장 긴 구간"을 찾는 코드입니다. 바깥 `for` 안에 `while` 이 또 있습니다. 전체 시간은 어떻게 될까요?\n\n'
         '```python\nleft = bad = best = 0\nfor right in range(n):\n    bad += err[right]\n    while bad > K:\n        bad -= err[left]\n        left += 1\n    best = max(best, right - left + 1)\n```',
         '`left` 는 몇 번까지 늘어날 수 있을까요? 줄어드는 일이 있나요?',
         ['O(N)', 'O(N²)', 'O(N log N)', 'O(N·K)'], 0,
         '`left` 는 뒤로 가지 않고 0 에서 n 까지 한 방향으로만 움직이므로 안쪽 `while` 은 **모든 바퀴를 합쳐** 최대 N 번 돕니다. `right` 도 N 번이라 합쳐 O(N) 입니다. '
         '반복문이 두 겹이라고 O(N²) 인 것은 아닙니다. 안쪽이 매번 처음부터 다시 시작할 때만 그렇습니다.')

b.choice('조건을 넘었을 때',
         '같은 문제에서 오른쪽 끝을 넣었더니 구간의 오류가 K 번을 넘었습니다. 다음으로 할 일로 알맞은 것은 무엇일까요?',
         '구간을 버리지 않고 "조건을 다시 지킬 때까지만" 줄입니다.',
         ['오류가 K 번 이하가 될 때까지 왼쪽 끝을 한 칸씩 당긴다', '왼쪽 끝을 오른쪽 끝 바로 뒤로 옮겨 처음부터 다시 센다', '오른쪽 끝을 한 칸 되돌린다', '지금까지의 최장 길이를 0 으로 되돌린다'], 0,
         '왼쪽을 조건이 맞을 때까지만 당기면 지금 오른쪽 끝에서 가능한 가장 긴 구간이 남습니다. 처음부터 다시 세면 앞쪽의 멀쩡한 부분을 버려 답을 놓치고, 오른쪽을 되돌리면 같은 자리에서 끝없이 돌며, '
         '최장 길이는 지금까지 찾은 답이라 지우면 안 됩니다.')

b.choice('정렬부터 해야 하나',
         '**정렬되지 않은** 작업 크기 N 개에서 합이 T 인 두 작업이 있는지 **한 번만** 확인합니다. 두 끝에서 좁혀 오는 방법을 쓰면 전체 시간은 어떻게 될까요?',
         '두 끝에서 좁혀 오는 방법에는 전제가 있습니다.',
         ['O(N log N): 정렬이 먼저 필요하다', 'O(N): 양 끝에서 좁히기만 하면 된다', 'O(N), 메모리 O(1): 정렬 없이 된다', 'O(N²): 두 포인터는 모든 쌍을 본다'], 0,
         '두 끝에서 좁혀 오는 논리는 정렬이 전제라 먼저 O(N log N) 을 씁니다. 좁히기 자체는 O(N) 입니다. 정렬 없이 한 번에 하려면 본 값을 집합에 넣고 `T - x` 가 있는지 보는 O(N) 방법이 있습니다(해시 단원). '
         '이미 정렬돼 있거나 정렬이 다른 용도로도 필요하면, 두 포인터가 집합보다 메모리를 덜 씁니다.')

b.fill('최근 K 개만 남기는 큐',
       '들어오는 응답 시간 중 **최근 100개**만 들고 있으려 합니다. 100개가 넘으면 가장 오래된 값이 자동으로 빠지게 빈칸을 고르세요.',
       '덱을 만들 때 최대 길이를 주는 인자입니다.',
       'from collections import deque\nrecent = deque({0}=100)\nrecent.append(ms)',
       ['maxlen', 'size', 'limit', 'capacity'], [0],
       '`deque(maxlen=100)` 은 꽉 찬 상태에서 `append` 하면 반대쪽(가장 오래된 값)을 버립니다. 양 끝 넣고 빼기가 O(1) 이라 윈도에 알맞습니다. 리스트의 `pop(0)` 은 O(N) 입니다. '
       '`size`·`limit`·`capacity` 인자는 없습니다.')

b.fill('고정 윈도의 합 고치기',
       '길이 K 윈도의 합 `s` 를 한 칸 밀어 `i` 번째 값으로 끝나는 윈도의 합으로 고칩니다(i ≥ K). 빈칸을 고르세요.',
       '새 윈도에서 빠지는 값은 몇 칸 앞에 있나요?',
       's += xs[i] - xs[i - {0}]',
       ['K', '1', 'K - 1', '0'], [0],
       '`i` 로 끝나는 길이 K 윈도는 `i-K+1 .. i` 이고, 직전 윈도는 `i-K .. i-1` 입니다. 빠지는 값은 `xs[i - K]` 입니다. `1` 이면 바로 앞 값을 빼서 합이 틀리고, `K - 1` 은 아직 윈도 안에 있는 값입니다.')

b.order('조건을 지키는 가장 긴 구간',
        '"오류 K 번 이하인 가장 긴 연속 구간"을 찾을 때, 오른쪽 끝을 한 칸 늘리는 한 바퀴를 순서대로 놓으세요.',
        '넣고, 조건을 맞추고, 그다음에 기록합니다.',
        ['구간 길이로 최장 기록을 고친다', '오른쪽 끝 값을 구간에 넣는다(오류면 수를 하나 늘린다)', '오류 수가 K 이하가 될 때까지 왼쪽 끝을 당긴다', '오른쪽 끝을 다음 칸으로 옮긴다'],
        [1, 2, 0, 3],
        '넣고 → 조건이 깨졌으면 왼쪽을 당겨 되돌리고 → 이제 조건을 지키는 구간이니 길이를 기록하고 → 다음 칸으로 갑니다. 기록을 왼쪽 당기기보다 먼저 하면 조건을 어긴 구간이 답으로 들어갑니다.')

b.nt('요청이 가장 몰린 5분 찾기',
     '`/root/algo/day.log` 는 시각순으로 정렬된 하루치 요청 로그입니다. 줄 모양은 `2026-12-09T13:05:42 GET /api/orders 200` 이고, 같은 초에 여러 줄이 있을 수 있습니다.\n\n'
     '어떤 요청 시각 s 에서 시작하는 5분 구간 **[s, s+300초)** 중 요청이 가장 많은 구간을 찾아 `시작시각 건수` 로 `/tmp/peak5m.txt` 에 적으세요. 예: `13:02:17 812`. '
     '건수가 같은 구간이 여럿이면 **가장 이른 시작**입니다.',
     '시각을 초로 바꾼 목록 `ts` 를 만들고, 시작 `i` 마다 `ts[j] < ts[i] + 300` 인 동안 `j` 를 앞으로만 밀면 건수는 `j - i` 입니다. `i` 가 늘어도 `j` 를 되돌리지 않습니다. '
     '같은 초가 여럿이면 그중 첫 줄에서 시작해야 그 초의 요청을 모두 셉니다. `bisect_left(ts, ts[i] + 300) - i` 로 세도 됩니다.',
     "python3 - <<'EOF' > /tmp/peak5m.txt\nts = []\nfor line in open('/root/algo/day.log'):\n    h, m, s = map(int, line[11:19].split(':'))\n    ts.append(h * 3600 + m * 60 + s)\n"
     "best, start, j = 0, None, 0\nfor i in range(len(ts)):\n    if i and ts[i] == ts[i - 1]:\n        continue\n    while j < len(ts) and ts[j] < ts[i] + 300:\n        j += 1\n    if j - i > best:\n        best, start = j - i, ts[i]\n"
     "print(f'{start // 3600:02d}:{start % 3600 // 60:02d}:{start % 60:02d} {best}')\nEOF\ncat /tmp/peak5m.txt\n\n"
     "# i 와 j 가 둘 다 앞으로만 가서 O(N). 시작마다 5분을 처음부터 세면 O(N·구간 크기)\n"
     "# 같은 초의 둘째 줄부터 시작하면 그 초의 앞 요청을 빼고 세므로 건너뛴다. '>' 비교라 동점이면 먼저 찾은(이른) 시작이 남는다",
     PEAK_SETUP,
     [chk('가장 몰린 5분의 시작과 건수가 맞다', same('/tmp/peak5m.txt', '/var/tmp/.lab_peak'))])

b.nt('오류가 3번 이하인 가장 긴 구간',
     '`/root/algo/req.log` 는 요청 5만 줄이고 줄 모양은 `id=1234 status=200` 입니다(오류는 `status=500`).\n\n'
     '**오류가 3번 이하**로 들어 있는 가장 긴 **연속된 줄** 구간의 길이(줄 수)를 `/tmp/longest_ok.txt` 에 적으세요(숫자만).',
     '오른쪽 끝을 한 줄씩 늘리며 구간의 오류 수를 세고, 3을 넘으면 3 이하가 될 때까지 왼쪽 끝을 당기세요. 그때마다 `right - left + 1` 로 최장 길이를 고칩니다. '
     '시작마다 다시 세는 대신 두 끝을 앞으로만 미는 것이 이 단원의 요령입니다.',
     "python3 - <<'EOF' > /tmp/longest_ok.txt\nerr = [line.rstrip().endswith('status=500') for line in open('/root/algo/req.log')]\nleft = bad = best = 0\n"
     "for right in range(len(err)):\n    bad += err[right]\n    while bad > 3:\n        bad -= err[left]\n        left += 1\n    best = max(best, right - left + 1)\nprint(best)\nEOF\ncat /tmp/longest_ok.txt\n\n"
     "# 다른 풀이: 오류 줄 번호 목록 e 의 앞뒤에 -1 과 N 을 덧붙이고, e[k] 와 e[k+4] 사이(양 끝 제외) 길이 e[k+4] - e[k] - 1 의 최대\n"
     "# 가변 윈도는 '조건을 지키는 가장 긴/짧은 구간' 문제의 기본형이다",
     OK_SETUP,
     [chk('가장 긴 구간의 길이가 맞다', same('/tmp/longest_ok.txt', '/var/tmp/.lab_ok'))])

if __name__ == '__main__':
    preview(b)
