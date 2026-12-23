import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
from algo_fn import fn
# 세트 1152: 알고리즘 단원 131(해시와 집합) 첫 세트. 객관식 5 + 빈칸 2 + 순서 1 + 실습 2.
# 근거: 2026-12-09 Jiho "알고리즘 분야 작업 시작하자" → 계획안 "진행", "일단 파이썬으로만". 명세 docs/specs/spec_algorithm_category.md.
# 샌드박스 linux(python3 3.10). 실습 두 개는 python3 를 짧게 써서 파일 두 개를 대조하고(집합 연산), 사용자별로 묶어 센다(딕셔너리 안의 집합).
#   값은 setup 마다 무작위이고 기대값은 /var/tmp/.lab_* 에 남긴다(학습자가 root 라 읽을 수 있지만 위협 모델 안이다, 1115 와 같음).
# 겹침: 새 분야라 기존 세트 없음. 1153(같은 단원 코드 실습)은 숨은 입력으로 채점하는 프로그램을 쓰고, 이 세트는 연산의 뜻과 한 번 쓰는 대조·집계를 다룬다.
#   리눅스 세트의 sort | uniq -c, comm 은 셸 도구라 여기서는 python3 의 set·dict 로 같은 일을 한다(풀이에 셸 방법도 적는다).


b = SetBuilder(1152, '해시와 집합: 두 목록 대조하기, 세기, 같은 것끼리 묶기',
               '딕셔너리와 집합이 "있나 없나"를 왜 바로 답하는지, 차집합·교집합·대칭차로 두 목록을 대조하는 법, 무엇이 키가 될 수 있는지, Counter·defaultdict 로 세고 묶는 법을 익힙니다. '
               '실습에서는 서버 목록 두 벌을 대조하고, 로그인 기록에서 IP 를 여러 개 쓴 사용자를 찾습니다.',
               'linux', '알고리즘', 131, 30, '🧮',
               [{"title": "Python 문서: set, frozenset", "url": "https://docs.python.org/3/library/stdtypes.html#set-types-set-frozenset"},
                {"title": "Python 문서: collections", "url": "https://docs.python.org/3/library/collections.html"}], 1152)
b.use_case = '배포 전후 서버 목록, 두 시스템의 계정 목록처럼 큰 목록 두 개를 맞춰 볼 때 빠짐없이 빠르게 차이를 뽑을 수 있어요.'

b.choice('없어진 서버 고르기',
         '`before` 는 어제 자산 목록의 서버 이름 집합, `after` 는 오늘 목록의 집합입니다. **어제는 있었는데 오늘 없어진** 서버를 구하는 식은 무엇일까요?',
         '"before 에 있고 after 에 없는 것"을 나타내는 연산을 고르세요.',
         ['`before - after`', '`after - before`', '`before & after`', '`before ^ after`'], 0,
         '`before - after` 는 차집합으로 before 에만 있는 것입니다. `after - before` 는 새로 생긴 서버, `&` 는 둘 다에 있는 서버, `^` 는 어느 한쪽에만 있는 서버(없어진 것 + 생긴 것)입니다.')

b.choice('왜 집합의 in 은 빠를까',
         '서버 이름 100만 개가 든 집합에서 `"web-0042" in hosts` 가 리스트보다 훨씬 빠른 이유로 가장 알맞은 것은 무엇일까요?',
         '집합은 값을 어디에 넣을지 값 자체로 정합니다.',
         ['해시로 저장 위치를 계산해 그 자리만 본다', '값을 정렬해 두고 이진 탐색으로 찾는다', '넣은 순서대로 앞에서부터 하나씩 본다', '자주 찾는 값을 앞쪽으로 옮겨 두고 본다'], 0,
         '집합·딕셔너리는 해시 테이블이라 `hash(값)` 으로 자리를 계산해 거의 한 번에 찾습니다(평균 O(1)). 정렬과 이진 탐색은 O(log n) 인 다른 방법이고, '
         '앞에서부터 보는 것은 리스트의 O(n) 방식입니다. 대신 집합은 순서를 지키지 않으니 출력할 때는 정렬합니다.')

b.choice('딕셔너리 키가 될 수 없는 것',
         '(서버, 포트) 별로 연결 수를 세려고 `count[...] += 1` 을 씁니다. 키로 쓰면 **TypeError: unhashable type** 이 나는 것은 무엇일까요?',
         '안의 값이 나중에 바뀔 수 있는 자료형은 해시 값을 정할 수 없습니다.',
         ["`['web-01', 443]` (list)", "`('web-01', 443)` (tuple)", "`'web-01:443'` (str)", "`frozenset({'web-01', 443})` (frozenset)"], 0,
         'list 는 바뀔 수 있어 해시할 수 없으니 키가 못 됩니다. tuple·str·frozenset 은 바뀌지 않아 키가 됩니다. 여러 값을 묶은 키는 보통 tuple 로 씁니다. '
         '단 frozenset 은 순서를 버리니 (서버, 포트) 처럼 순서가 의미 있는 키에는 tuple 이 맞습니다.')

b.fill('가장 많이 나온 것 N 개',
       '`Counter` 로 센 IP 중 가장 많이 나온 **5개**를 (IP, 횟수) 목록으로 받는 코드입니다. 빈칸을 고르세요.',
       '"가장 흔한"을 뜻하는 메서드 이름입니다.',
       'from collections import Counter\ncount = Counter(ips)\ntop = count.{0}(5)',
       ['most_common', 'items', 'values', 'elements'], [0],
       '`most_common(n)` 은 횟수가 큰 것부터 n 개를 (값, 횟수) 로 돌려줍니다. `items()` 는 순서 없는 전체, `values()` 는 횟수만, `elements()` 는 값을 횟수만큼 펼친 것입니다. '
       '횟수가 같을 때의 순서까지 정하려면 `sorted(count.items(), key=lambda t: (-t[1], t[0]))` 처럼 직접 정렬합니다.')

b.fill('키마다 목록으로 묶기',
       '배포 기록을 서비스별로 묶으려고 합니다. 처음 보는 서비스에서도 바로 `append` 할 수 있게 빈칸을 고르세요.',
       '키가 없으면 빈 목록을 만들어 주는 기본값 공장을 넘깁니다.',
       'from collections import defaultdict\nby_service = defaultdict({0})\nfor svc, version in deploys:\n    by_service[svc].append(version)',
       ['list', 'int', 'set', 'dict'], [0],
       '`defaultdict(list)` 는 없는 키를 처음 쓸 때 빈 리스트를 만들어 줍니다. `int` 는 0 으로 시작하는 세기, `set` 은 중복 없는 묶기, `dict` 는 한 단계 더 들어간 딕셔너리에 씁니다. '
       '여기서는 배포 순서를 남겨야 하니 list 입니다.')

b.choice('출력 순서가 매번 다르다',
         '두 목록의 차이를 `for h in set(a) - set(b): print(h)` 로 찍어 매일 보고서로 남깁니다. 어제와 오늘 보고서를 `diff` 로 비교하니 내용이 같은데도 줄 순서가 달라 차이가 많이 나옵니다. 가장 알맞은 고침은 무엇일까요?',
         '집합은 순서를 약속하지 않습니다.',
         ['`sorted(set(a) - set(b))` 로 찍는다', '리스트로 바꿔 `in` 으로 하나씩 비교한다', '파이썬을 끄지 않고 계속 켜 둔 채 돌린다', '`set(b) - set(a)` 로 순서를 바꿔 뺀다'], 0,
         '집합의 반복 순서는 해시와 넣은 순서에 따라 달라질 수 있어 보고서에는 정렬해 찍습니다. 리스트 `in` 은 순서는 지키지만 O(n²) 으로 느려지고, '
         '프로세스를 계속 돌리는 것은 해결이 아니며, `b - a` 는 다른 질문(새로 생긴 것)의 답입니다.')

b.order('두 시스템의 계정 대조 순서',
        'LDAP 계정 목록과 서비스 DB 의 계정 목록(각 수십만 개)을 대조해, 퇴사자 계정이 서비스에 남아 있는지 찾으려고 합니다. 알맞은 순서로 카드를 놓으세요.',
        '비교하기 전에 두 쪽 값의 모양을 같게 만들어야 합니다.',
        ['서비스 쪽 집합에서 LDAP 쪽 집합을 뺀다', '두 목록을 각각 읽어 온다', '결과를 정렬해 보고서로 남긴다', '아이디를 같은 모양(소문자, 앞뒤 공백 제거)으로 맞춰 집합에 넣는다'],
        [1, 3, 0, 2],
        '읽고 → 정규화해 집합으로 만들고 → `서비스 - LDAP` 차집합으로 서비스에만 남은 계정을 뽑고 → 정렬해 남깁니다. 정규화를 빼먹으면 `Kim` 과 `kim ` 이 다른 계정으로 보여 엉뚱한 결과가 나옵니다.')

b.choice('같은 파일 찾기',
         '백업 폴더의 파일 50만 개 중 **내용이 똑같은** 파일끼리 묶으려고 합니다. 가장 알맞은 방법은 무엇일까요?',
         '모든 쌍을 비교하지 않고 한 번 훑기로 끝내는 방법을 고르세요.',
         ['내용의 sha256 을 키로 경로를 모은다', '모든 파일 쌍을 cmp 로 하나씩 비교한다', '파일 이름이 같은 것끼리 한데 묶는다', '수정 시각이 같은 것끼리 한데 묶는다'], 0,
         '내용의 해시를 키로 모으면 파일마다 한 번 읽어 O(n) 으로 묶입니다. 모든 쌍 비교는 약 1,250억 쌍이라 끝나지 않습니다. 이름·수정 시각은 내용과 상관없어 다른 파일이 섞이거나 같은 파일을 놓칩니다. '
         '먼저 크기로 나누고 크기가 같은 것만 해시하면 읽는 양도 줄어듭니다.')

fn(b, 'server_diff', '서버 목록 두 벌 대조하기', 'before, after',
    r'''
배포 전 서버 목록 `before` 와 배포 후 목록 `after` 가 순서 없이 있습니다. **새로 생긴 서버**와 **없어진 서버**를 각각 이름순 리스트로 만들어 `[새로 생긴 것, 없어진 것]` 을 반환하세요.
''', r'''
0 ≤ 목록의 길이 ≤ 60,000
한 목록 안에 같은 이름은 없음
''',
    [(['web-1', 'web-2', 'db-1'], ['db-1', 'web-3', 'web-2', 'api-1']),
     (['web-1'], ['web-1'])],
    ['- 새로 생긴 것: after 에만 있는 `api-1`, `web-3`\n- 없어진 것: before 에만 있는 `web-1`',
     '달라진 것이 없어 빈 리스트 두 개입니다.'],
    '두 목록을 집합으로 바꾸면 `after - before` 가 after 에만 있는 것입니다. 집합에는 순서가 없으니 마지막에 `sorted` 로 정렬하세요.',
    r'''
def solution(before, after):
    before, after = set(before), set(after)
    return [sorted(after - before), sorted(before - after)]
''', r'''
집합 차는 O(n), 정렬은 결과에 대해 한 번
리스트에서 하나씩 `in` 으로 찾으면 O(n²) 이다
''',
    gen=r'''
def make(r, n):
    pool = [f'{p}-{i:05d}' for p in ('web', 'api', 'db') for i in range(n)]
    keep = r.sample(pool, 2 * n)
    a, b = keep[:n], keep[n // 10:n + n // 20]
    r.shuffle(b)
    return json.dumps([a, b])
def cases():
    r = random.Random(1)
    return [json.dumps([[], []]), json.dumps([[], ['a']]), json.dumps([['b', 'a'], []])] + [make(r, r.randint(3, 60)) for _ in range(6)]
def big(): return make(random.Random(2), 57000)
''',
    read='json.loads(s)', show='json.dumps(r)',
    brute=r'''
# 큰 입력의 시간도 잰다
import json
def solve(x):
    a, b = json.loads(x)
    return json.dumps([sorted(h for h in b if h not in a), sorted(h for h in a if h not in b)])
''')

fn(b, 'multi_ip', 'IP 를 여러 개 쓴 사용자 찾기', 'logins',
    r'''
로그인 기록 `logins` 에 `[사용자, IP]` 가 있습니다. 서로 다른 IP 를 **3개 이상** 쓴 사용자를 찾아 `[사용자, IP 개수]` 로 반환하세요.

IP 개수가 많은 사용자부터, 같으면 사용자 이름순입니다.
''', r'''
0 ≤ `logins` 의 길이 ≤ 100,000
''',
    [([['kim', '10.0.0.1'], ['lee', '10.0.0.9'], ['kim', '10.0.0.2'], ['kim', '10.0.0.1'], ['lee', '10.0.0.9'], ['kim', '10.0.0.3'], ['lee', '10.0.0.8']],),
     ([['b', '1.1.1.1'], ['a', '1.1.1.1'], ['b', '1.1.1.2'], ['a', '1.1.1.2'], ['b', '1.1.1.3'], ['a', '1.1.1.3']],)],
    ['- kim: 네 번 들어왔지만 10.0.0.1 이 두 번이라 서로 다른 IP 는 `3` 개\n- lee: 서로 다른 IP 가 2개뿐이라 빠짐\n\n`["kim", 3]` 하나입니다.',
     '둘 다 `3` 개라 이름순으로 `a`, `b` 입니다.'],
    '사용자마다 IP 의 **집합**을 모으면 같은 IP 로 여러 번 들어와도 한 번만 셉니다. `defaultdict(set)` 을 쓰면 처음 보는 사용자도 바로 `add` 할 수 있습니다. 정렬 키는 `(-개수, 이름)` 입니다.',
    r'''
from collections import defaultdict

def solution(logins):
    ips = defaultdict(set)
    for user, ip in logins:
        ips[user].add(ip)                      # 같은 IP 는 한 번만 남는다
    rows = [[user, len(s)] for user, s in ips.items() if len(s) >= 3]
    return sorted(rows, key=lambda x: (-x[1], x[0]))
''', r'''
키(사용자)마다 집합(IP)으로 묶으면 중복이 저절로 빠진다. 전체 O(N)
계정 탈취가 의심되거나 여럿이 함께 쓰는 계정을 찾을 때 자주 하는 집계다
''',
    gen=r'''
def make(r, n, users, ips):
    return json.dumps([[f'user{r.randint(1, users):03d}', f'10.0.{r.randint(0, 3)}.{r.randint(1, ips)}'] for _ in range(n)])
def cases():
    r = random.Random(1)
    return ['[]', '[["a", "1.1.1.1"]]'] + [make(r, r.randint(20, 300), r.randint(5, 80), r.randint(1, 5)) for _ in range(8)]
def big(): return make(random.Random(2), 100000, 900, 60)
''',
    read='[json.loads(s)]', show='json.dumps(r)',
    brute=r'''
import json
def solve(x):
    pairs = {tuple(p) for p in json.loads(x)}
    out = []
    for u in {p[0] for p in pairs}:
        k = sum(1 for p in pairs if p[0] == u)
        if k >= 3: out.append((1000000 - k, u, k))
    return json.dumps([[u, k] for _, u, k in sorted(out)])
''')

if __name__ == '__main__':
    preview(b)
