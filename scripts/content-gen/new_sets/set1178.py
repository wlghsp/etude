import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from algo_fn import fn
# 세트 1178: 알고리즘 단원 134(투 포인터와 윈도우) 심화. 객관식 2 + 빈칸 1 + 순서 1 + 코드 편집기 실습 3(퀴즈 먼저, 실습 뒤).
# 근거: 2026-12-15 Jiho 작업량 늘리기(알고리즘 세트 추가). 명세 docs/specs/spec_algorithm_category.md, 문제 글 형식 docs/specs/spec_code_editor_quests.md.
# 샌드박스 linux(python3 3.10). 학습자는 메서드 하나만 쓰고, 채점은 algo_fn 이 숨은 테스트·큰 입력으로 돌린다.
# 겹침: 1158 은 가장 몰린 5분·오류 3번 이하 최장 구간(터미널), 1159 는 연속 K 분 합 최대·처리율 제한·모든 노드가 보고한 최단 구간·차이 D 이하 쌍,
#   1169(단원 131)는 합이 K 인 구간·중복 없는 가장 긴 구간, 1172 는 이동 평균 경보·예산 조합 수·합이 B 이하인 묶음 수(fit_batches)·합 S 이상 최단 구간,
#   1174 grid_sum 은 서버×시간 2차원 누적 합(그래서 이 세트에는 2차원 누적 합을 두지 않는다).
#   여기서는 한 단계 깊게: 서로 다른 값이 K 종류 이하인 최장 구간(값마다 개수 사전, 0 이 되면 지우기), id 없는 두 로그를 허용 오차 안에서 시각으로 짝짓기(두 배열 투 포인터),
#   자정을 넘는 창도 후보인 원형 하루(86400초)에서 가장 붐비는 W 초(시각 문자열을 초 칸에 세고 % 로 감아 밀기)를 다룬다.
#   1159 busiest_window 는 일직선 배열의 연속 K 칸 최대 합이고, 여기 night_peak 는 끝과 처음이 이어지는 원형 창이며 답이 자정을 넘도록 큰 입력을 만들었다.
#   퀴즈는 자정을 넘는 점검 창(가장 적은 창, 실습은 가장 붐비는 창), 짝짓기에서 버려도 되는 쪽, 개수 사전의 키 지우기, 원형 창을 미는 순서.
# 큰 입력 실측(2026-12-15, 이 컨테이너 python 3.13, 한도 3초)은 각 Lab 주석.

# 실측: 바른 풀이 큰 입력 약 0.14초(답 5257칸, 20만 요청), 시작마다 집합으로 다시 늘려 보는 풀이는 timeout 30(40초에도 안 끝남)


b = SetBuilder(1178, '윈도우 심화: 사용자 K 명 이하 구간, 두 로그 시각 맞춰 짝짓기, 자정 넘는 가장 붐비는 창',
               '파이썬 함수를 써서 한 번 훑기를 한 단계 깊게 씁니다. 서로 다른 사용자가 K 명 이하인 가장 긴 구간(값마다 개수 세기), '
               '요청 id 가 없는 두 로그를 허용 오차 안에서 시각으로 짝짓기(두 목록 투 포인터), 자정을 넘는 창도 후보인 하루에서 가장 붐비는 W 초(원형 윈도)를 구합니다.'
               ' 퀴즈로 자정을 넘는 창과 원형 창을 미는 순서를 먼저 짚습니다.',
               'linux', '알고리즘', 134, 107, '🪟',
               [{"title": "Python 문서: collections.Counter", "url": "https://docs.python.org/3/library/collections.html#collections.Counter"},
                {"title": "Python 문서: 표현식(% 나머지 연산)", "url": "https://docs.python.org/3/reference/expressions.html#binary-arithmetic-operations"}], 1178)
b.advanced = True
b.use_case = '세션 분석, id 없는 두 로그의 대조, 자정을 넘는 야간 배치 피크 찾기처럼 구간을 묻는 질문을 큰 데이터에서도 한 번 훑기로 바로 답할 수 있어요.'

b.choice('자정을 넘는 점검 창',
         '하루 1440분의 분당 요청 수 `xs` 가 있습니다. 요청이 **가장 적은 연속 120분**을 점검 창으로 고르는데, 23:00~00:59 처럼 **자정을 넘는 구간도 후보**입니다. 알맞은 방법은 무엇일까요?',
         '23:59 다음 칸은 몇 번 칸일까요?',
         ['`i % 1440` 으로 감아 읽으며 민다', '자정에서 끊고 0~1439 안에서만 창을 민다', '`xs` 를 정렬해 작은 값 120개를 더한다', '23:00~00:59 창 하나만 더 본다'], 0,
         '원형 윈도는 끝에서 처음으로 이어 읽으면 됩니다. 첫 120칸 합에서 시작해 `i` 를 120 부터 1440+119 직전까지 늘리며 `s += xs[i % 1440] - xs[(i - 120) % 1440]` 하면 '
         '시작점 1440개를 모두 O(1) 씩 봅니다(배열을 두 번 이어 붙인 것과 같음). 자정에서 끊으면 22:01~23:59 에 시작하는 119개 창을 놓치고, 23:00 시작 창 하나만 더 보면 그중 118개를 여전히 놓치며, 정렬하면 연속이 깨집니다.')

b.choice('짝이 없는 쪽 먼저 버리기',
         '시각순으로 정렬된 앱 로그 `app` 과 LB 로그 `lb` 를 허용 오차 D 안에서 짝짓습니다. 포인터가 `app[i]`, `lb[j]` 를 가리키는데 `lb[j] < app[i] - D` 입니다. 다음 동작은 무엇일까요?',
         '`app[i]` 뒤의 요청들은 `app[i]` 보다 이를까요, 늦을까요?',
         ['`j` 만 다음 칸으로', '`i` 만 다음 칸으로', '`i` 와 `j` 를 함께 다음 칸으로', '`j` 를 0 으로 되돌리고 다시 찾기'], 0,
         '`app` 이 시각순이라 `app[i]` 뒤의 요청은 모두 `app[i]` 와 같거나 늦습니다. `lb[j]` 는 지금 요청에도 D 이상 이르니 뒤의 어떤 요청과도 짝이 될 수 없어 버려도 됩니다(짝 없는 LB). '
         '`i` 를 넘기면 `app[i]` 가 뒤의 `lb` 와 짝이 될 기회를 잃고, 둘 다 넘기면 `app[i]` 가 뒤의 LB 와 짝이 될 기회를 잃으며(`lb[j]` 는 짝이 아니니 짝으로 세지도 않아야 함), 되돌리면 O(N·M) 입니다. 반대로 `lb[j] > app[i] + D` 면 `i` 를 넘깁니다.')

b.fill('요청이 500건뿐이라면',
       '하루를 1초짜리 86,400칸으로 만들어 미는 방법은 요청이 500건뿐이어도 86,400칸을 모두 봅니다. 요청이 적을 때는 **요청에서 시작하는 창만** 보면 됩니다. 자정을 넘는 창도 볼 수 있게, 정렬한 시각(초) 뒤에 **다음 날의 같은 시각**을 이어 붙입니다. 빈칸을 채우세요.',
       '오늘 00:00:10 은 10 입니다. 내일 00:00:10 은 몇 초로 적어야 오늘의 모든 시각보다 뒤에 올까요?',
       'times.sort()\nn = len(times)\nlong = times + [t + {0} for t in times]\nright = 0\nfor left in range({1}):\n    while right < left + n and long[right] < long[left] + W:\n        right += 1\n    best = max(best, right - left)',
       ['86400', 'n', 'W', '3600', '2 * n'], [0, 1],
       '하루는 86,400초라 다음 날의 시각은 모두 `t + 86400` 입니다. 이렇게 펴 놓으면 23:59:50 에 시작한 창이 다음 날 00:00:10 까지 자연스럽게 이어집니다. 시작은 오늘 것 `n` 개만 보면 됩니다. 다음 날에서 시작하는 창은 오늘 창의 되풀이입니다. '
       '두 끝이 앞으로만 가니 정렬을 빼면 약 3n 걸음, 500건이면 1,500걸음쯤입니다. 거꾸로 요청이 1,000만 건이면 86,400칸에 세는 쪽이 정렬보다 쌉니다. **n 과 칸 수 중 어느 쪽이 작은가**로 고릅니다.')

b.order('자정 넘는 창을 미는 순서',
        '`HH:MM:SS` 요청 시각들에서 하루(86400초) 중 가장 붐비는 W 초를 찾습니다. 23:50:00 에 시작해 자정을 넘는 창도 후보입니다. 한 번 훑기로 푸는 순서대로 놓으세요.',
        '세어 둔 칸이 있어야 첫 창의 합을 구하고, 첫 창의 합이 있어야 밀 수 있습니다.',
        ['시작 `s` 를 1 부터 86399 까지 옮기며 `(s+W-1) % 86400` 칸을 더하고 `s-1` 칸을 뺀다', '시각마다 초로 바꿔 86400칸 배열에 요청 수를 센다',
         '합이 더 클 때만 답을 바꾸고, 다 밀면 시작 초를 `HH:MM:SS` 로 바꿔 찍는다', '00:00:00 에 시작하는 창, 곧 0~W-1 칸의 합을 구한다'],
        [1, 3, 0, 2],
        '세고 → 첫 창 합 → 밀기 → 답 고르기입니다. 들어오는 칸을 `% 86400` 으로 감아 읽어 23:59:59 다음이 00:00:00 이 되게 하면 자정을 넘는 창도 O(1) 에 봅니다. '
        '시작은 86400개만 보면 되고(그 뒤는 같은 창의 반복), 더 클 때만(>) 바꿔야 같은 수면 이른 시작이 남습니다. 전체 O(요청 수 + 86400).')


fn(b, 'k_users', '접속 사용자가 K 명 이하인 가장 긴 구간', 'k, users',
    r'''
요청을 보낸 사용자가 `users` 에 차례로 들어 있습니다. **서로 다른 사용자가 `k` 명 이하**인 연속 구간 가운데 가장 긴 것을 찾아 `[길이, 시작 위치]` 를 반환하세요. 위치는 1부터 셉니다. 길이가 같으면 가장 이른 것입니다.
''', r'''
1 ≤ `k`
1 ≤ `users` 의 길이 ≤ 200,000
''',
    [(2, ['kim', 'lee', 'kim', 'park', 'park', 'lee', 'park']),
     (1, ['a', 'b', 'b'])],
    ['두 명까지 담을 수 있습니다.\n\n- 1~3번째 kim, lee, kim → 길이 3. 다음 park 을 넣으면 세 명\n- 3~5번째 kim, park, park → 길이 3\n- 4~7번째 park, park, lee, park → 길이 4\n\n가장 긴 것은 `[4, 4]` 입니다.',
     '한 명만 담을 수 있으니 b, b 가 가장 깁니다. 길이 2, 시작 2 입니다.'],
    '오른쪽 끝을 한 칸씩 늘리며 사용자별 개수 사전에 더하고, 사전의 키 수가 K 를 넘는 동안 왼쪽 끝 사용자의 개수를 줄이며 당기세요. 개수가 0 이 되면 키를 지워야 키 수가 사용자 수입니다. 시작마다 집합을 새로 만들어 늘려 보면 20만 요청 × 구간 길이 수천입니다.',
    r'''
def solution(k, users):
    count = {}                          # 구간 안의 사용자별 요청 수
    left = 0
    best, start = 0, 0
    for right, u in enumerate(users):
        count[u] = count.get(u, 0) + 1
        while len(count) > k:
            v = users[left]
            count[v] -= 1
            if count[v] == 0:
                del count[v]
            left += 1
        if right - left + 1 > best:
            best, start = right - left + 1, left + 1
    return [best, start]
''', r'''
왼쪽·오른쪽 끝이 앞으로만 가서 O(N). 키 수 = 서로 다른 사용자 수라 0 이 된 키는 꼭 지운다
더 길 때만(>) 고쳐서 길이가 같으면 앞의 구간이 남는다
''',
    gen=r'''
def cases():
    r = random.Random(11781)
    cs = ['2\n', '1\nu1\n', '1\na\nb\n', '2\na\nb\na\nc\nc\n', '5\na\nb\na\n', '1\nx\nx\nx\ny\ny\ny\n', '2\na\nb\nc\na\nb\nc\n',
          '3\na\nb\nc\nd\na\nb\nc\nd\nd\nd\n']
    cs.append('3\n' + ''.join(f'u{r.randint(1, 6)}\n' for _ in range(60)))
    cs.append('10\n' + ''.join(f'u{i // 40 + r.randint(0, 8)}\n' for i in range(3000)))
    return cs
def big():
    r = random.Random(11782)
    return '40\n' + ''.join(f'user{i // 500 + r.randint(0, 30)}\n' for i in range(200000))
''',
    read='(int(t[0]), t[1:]) if len(t) > 1 else None', show='" ".join(map(str, r))',
    brute=r'''
def solve(inp):
    ls = inp.split('\n')
    k = int(ls[0])
    us = [x.strip() for x in ls[1:] if x.strip()]
    cnt, left, best = {}, 0, (0, 0)
    for r, u in enumerate(us):
        cnt[u] = cnt.get(u, 0) + 1
        while len(cnt) > k:
            v = us[left]
            cnt[v] -= 1
            if cnt[v] == 0: del cnt[v]
            left += 1
        if r - left + 1 > best[0]: best = (r - left + 1, left + 1)
    return f'{best[0]} {best[1]}'
''')

fn(b, 'log_join', '앱 로그와 LB 로그를 시각으로 짝짓기', 'app, lb, d',
    r'''
앱 로그와 로드밸런서(LB) 로그를 시각으로 짝지으려고 합니다. `app` 에는 `[시각(ms), 요청 id]`, `lb` 에는 시각(ms)만 들어 있고 둘 다 **시각순**입니다.

앱 요청을 앞에서부터 보며, 아직 짝이 없는 LB 기록 가운데 요청 시각과의 차이가 **`d` 이하**인 가장 이른 것과 짝짓습니다. LB 기록 하나는 한 번만 짝이 됩니다.

**짝을 찾지 못한 요청의 id** 를 차례로 반환하세요.
''', r'''
0 ≤ `app`, `lb` 의 길이 ≤ 160,000
0 ≤ `d`
''',
    [([[1000, 'r1'], [1030, 'r2'], [1200, 'r3'], [1500, 'r4'], [1510, 'r5']], [980, 1045, 1300, 1490, 1700], 50),
     ([[10, 'a'], [11, 'b']], [10], 5)],
    ['- r1(1000): 980 과 차이 20 → 짝\n- r2(1030): 1045 와 차이 15 → 짝\n- r3(1200): 다음 기록 1300 은 차이 100 → 짝 없음\n- r4(1500): 1300 은 너무 이르고 1490 은 차이 10 → 짝\n- r5(1510): 남은 1700 은 차이 190 → 짝 없음',
     'LB 기록이 하나뿐이고 먼저 온 a 가 가져갑니다. b 는 짝이 없습니다.'],
    '두 로그에 포인터를 하나씩 두고 앞으로만 미세요. LB 쪽이 너무 이르면 LB 포인터만, 짝이 되면 둘 다, 너무 늦으면 앱 쪽만 넘깁니다. 시각순이라 한 번 지나친 기록은 다시 볼 일이 없습니다. 요청마다 LB 로그를 처음부터 훑으면 15만 × 15만입니다.',
    r'''
def solution(app, lb, d):
    j = 0
    missed = []
    for t, id_ in app:
        while j < len(lb) and lb[j] < t - d:    # 너무 이른 기록은 뒤 요청과도 맞지 않는다
            j += 1
        if j < len(lb) and lb[j] <= t + d:
            j += 1
        else:
            missed.append(id_)
    return missed
''', r'''
두 포인터가 앞으로만 가서 O(N + M). 이른 LB 를 버려도 되는 이유: 뒤 요청은 더 늦어 그 LB 와는 더 멀다
허용 오차 폭이 모두 같으면 '남은 것 중 가장 이른 LB' 를 주는 이 규칙이 짝 수를 가장 많게 만든다
''',
    gen=r'''
def gen(r, n, d, gap):
    t, app, lb = 0, [], []
    for i in range(n):
        t += r.randint(0, gap)
        app.append((t, f'req{i:06d}'))
        x = r.random()
        if x < 0.06: continue
        if x < 0.10: lb.append(t + r.choice([-1, 1]) * r.randint(d + 1, 3 * d))
        else: lb.append(t + r.randint(-d, d))
        if r.random() < 0.03: lb.append(t + r.randint(-3 * d, 3 * d))
    lb.sort()
    return f'{len(app)} {len(lb)} {d}\n' + ''.join(f'{a} {b}\n' for a, b in app) + ''.join(f'{x}\n' for x in lb)
def cases():
    r = random.Random(11783)
    cs = ['0 0 10\n', '1 0 10\n100 r1\n', '0 2 10\n5\n9\n', '1 1 10\n100 r1\n110\n', '1 1 10\n100 r1\n111\n', '1 1 10\n100 r1\n90\n',
          '2 1 50\n100 a\n120 b\n130\n', '2 2 50\n100 a\n100 b\n100\n100\n', '3 3 5\n10 a\n20 b\n30 c\n4\n26\n36\n']
    cs += [gen(r, 30, 20, 30), gen(r, 3000, 50, 40)]
    return cs
def big():
    return gen(random.Random(11784), 150000, 50, 60)
''',
    read='(lambda n, m, d: ([[int(x.split()[0]), x.split()[1]] for x in L[1:1+n]], I(L[1+n:1+n+m]), d))(*I(t[:3]))', show='"\\n".join(map(str, r))',
    brute=r'''
def solve(inp):
    ls = inp.split('\n')
    n, m, d = map(int, ls[0].split())
    app = [ls[1 + i].split() for i in range(n)]
    lb = [int(ls[1 + n + j]) for j in range(m)]
    j, matched, miss = 0, 0, []
    for t, rid in app:
        t = int(t)
        while j < m and lb[j] < t - d: j += 1
        if j < m and lb[j] <= t + d:
            matched += 1; j += 1
        else:
            miss.append(rid)
    return '\n'.join([f'{matched} {n - matched} {m - matched}'] + miss)
_s = solve
def solve(x): return '\n'.join(_s(x).split('\n')[1:])
''')

fn(b, 'night_peak', '자정 넘어 가장 붐비는 시간대', 'w, times',
    r'''
하루 동안의 요청 시각이 `times` 에 `"HH:MM:SS"` 로 순서 없이 들어 있습니다. 어느 시각부터 **`w` 초 동안** 들어온 요청이 가장 많은지 찾아 `[요청 수, 시작 시각]` 을 반환하세요.

23:59:59 다음은 다시 00:00:00 이고, 구간은 **자정을 넘어도** 됩니다. 요청 수가 같으면 시작 시각이 가장 이른(00:00:00 에 가까운) 것입니다.
''', r'''
1 ≤ `w` ≤ 86,400
0 ≤ `times` 의 길이 ≤ 200,000
''',
    [(600, ['08:00:00', '23:58:30', '00:03:00', '08:04:00', '12:00:00', '23:55:00', '00:01:10']),
     (10, ['00:00:05'])],
    ['600초는 10분입니다.\n\n- 08시 무렵: 08:00:00, 08:04:00 → 2개\n- 자정 무렵: 23:55:00, 23:58:30, 00:01:10, 00:03:00 → 4개\n\n00:03:00 까지 담으려면 23:53:01 부터 시작하면 됩니다. 이보다 이르면 00:03:00 이 빠집니다. 답은 4 와 `23:53:01` 입니다.',
     '00:00:00 부터 10초 동안에 이미 1개가 들어 있습니다. 가장 이른 시작이라 `00:00:00` 입니다.'],
    '시각을 초로 바꿔 86400칸 배열에 먼저 세세요. 첫 창 합을 구한 뒤 시작을 한 칸씩 밀며 들어오는 칸 `(s+W-1) % 86400` 을 더하고 나가는 칸을 빼면 자정을 넘는 창도 똑같이 O(1) 입니다. 자정에서 끊으면 밤 배치 피크를 놓치고, 시작마다 W 칸을 다시 더하면 86400 × 수만 칸입니다.',
    r'''
DAY = 86400

def solution(w, times):
    count = [0] * DAY                   # 초마다 들어온 요청 수
    for x in times:
        h, m, s = map(int, x.split(':'))
        count[h * 3600 + m * 60 + s] += 1
    now = sum(count[:w])
    best, start = now, 0
    for s in range(1, DAY):             # 시작을 1초씩 민다. 끝이 자정을 넘으면 앞으로 돌아온다
        now += count[(s + w - 1) % DAY] - count[s - 1]
        if now > best:
            best, start = now, s
    return [best, f'{start // 3600:02d}:{start // 60 % 60:02d}:{start % 60:02d}']
''', r'''
들어오는 칸만 % DAY 로 감아 읽으면 자정을 넘는 창도 같은 식으로 민다. 시작은 0~86399 만 보면 된다(그 뒤는 같은 창의 반복)
더 클 때만(>) 바꾸므로 요청수가 같으면 이른 시작이 남는다. W=86400 이면 모든 창이 같아 00:00:00
''',
    gen=r'''
def hms(t):
    return f'{t // 3600:02d}:{t // 60 % 60:02d}:{t % 60:02d}'
def gen(r, n, w, peak):
    ts = []
    for _ in range(n):
        if r.random() < 0.7: t = r.randrange(86400)
        else: t = int(r.gauss(peak, w / 2)) % 86400
        ts.append(hms(t))
    return f'{w}\n' + ''.join(t + '\n' for t in ts)
def cases():
    r = random.Random(11785)
    cs = ['600\n', '1\n00:00:00\n', '86400\n10:00:00\n23:59:59\n00:00:00\n', '86399\n12:00:00\n', '2\n23:59:59\n00:00:00\n',
          '3\n05:00:00\n05:00:01\n23:59:59\n00:00:01\n', '60\n10:00:00\n10:00:30\n20:00:00\n20:00:59\n', '10\n00:00:05\n00:00:05\n23:59:58\n']
    cs += [gen(r, 40, 300, 86300), gen(r, 3000, 1800, 1000), gen(r, 5000, 3600, 43000)]
    return cs
def big():
    return gen(random.Random(11786), 200000, 28800, 86000)
''',
    read='(int(t[0]), t[1:])', show='" ".join(map(str, r))',
    brute=r'''
def solve(inp):
    ls = inp.split('\n')
    w = int(ls[0])
    D = 86400
    c = [0] * D
    for x in ls[1:]:
        x = x.strip()
        if x:
            h, m, s = x.split(':')
            c[int(h) * 3600 + int(m) * 60 + int(s)] += 1
    cur = sum(c[:w])
    best, bs = cur, 0
    for s in range(1, D):
        cur += c[(s + w - 1) % D] - c[s - 1]
        if cur > best: best, bs = cur, s
    return f'{best} {bs // 3600:02d}:{bs // 60 % 60:02d}:{bs % 60:02d}'
''')

if __name__ == '__main__':
    preview(b)
