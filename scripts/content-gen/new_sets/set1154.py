import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1154: 알고리즘 단원 132(정렬과 Top-K) 첫 세트. 객관식 5 + 빈칸 2 + 순서 1 + 실습 2.
# 근거: 2026-12-09 Jiho "진행"(남은 6단원). 명세 docs/specs/spec_algorithm_category.md.
# 샌드박스 linux(python3 3.10). 실습 두 개는 python3 를 짧게 써서 가장 느린 요청 N 개를 뽑고, 여러 키로 정렬한다.
#   값은 setup 마다 무작위이고 기대값은 /var/tmp/.lab_* 에 남긴다(학습자가 root 라 읽을 수 있지만 위협 모델 안이다, 1115 와 같음).
# 겹침: 리눅스 세트의 sort -k·-n·-r 는 셸 정렬이다. 여기서는 정렬 키·안정 정렬·힙을 다루고 풀이에 셸 방법을 함께 적는다.
#   같은 단원 1155(코드 실습)는 숨은 입력으로 채점하는 프로그램이고, 이 세트는 키 고르기와 한 번 쓰는 정렬을 다룬다.

SLOW_GEN = r'''import random
r = random.Random()
paths = ['/api/orders', '/api/users', '/api/search', '/api/cart', '/login', '/health', '/api/items', '/api/pay']
lines, rows = [], []
for i in range(5000):
    p = r.choice(paths)
    ms = r.randint(3, 900) if r.random() < 0.97 else r.randint(900, 9000)
    lines.append(f'2026-12-09T10:{i // 100 % 60:02d}:{i % 60:02d} GET {p} 200 {ms}ms')
    rows.append((ms, p))
top = sorted(set(rows), key=lambda t: (-t[0], t[1]))
ms_vals = sorted({ms for ms, p in rows}, reverse=True)
# 동점이 섞이도록 상위 근처에 같은 시간을 하나 넣는다
k = r.randint(1, 3)
lines.append(f'2026-12-09T11:00:00 GET /api/aaa 200 {ms_vals[k]}ms')
rows.append((ms_vals[k], '/api/aaa'))
r.shuffle(lines)
open('/root/algo/access.log', 'w').write('\n'.join(lines) + '\n')
top = sorted(rows, key=lambda t: (-t[0], t[1]))[:5]
open('/var/tmp/.lab_top5', 'w').write(''.join(f'{ms} {p}\n' for ms, p in top))
'''
SLOW_SETUP = (f"rm -f /root/algo/access.log /tmp/top5.txt /var/tmp/.lab_top5 && mkdir -p /root/algo && "
              f"echo {base64.b64encode(SLOW_GEN.encode()).decode()} | base64 -d > /var/tmp/.lab_gen.py && python3 /var/tmp/.lab_gen.py; rc=$?; rm -f /var/tmp/.lab_gen.py; exit $rc")

RANK_GEN = r'''import random
r = random.Random()
teams = ['infra', 'data', 'platform', 'security', 'app']
names = r.sample(['kim', 'lee', 'park', 'choi', 'jung', 'kang', 'cho', 'yoon', 'jang', 'lim', 'han', 'oh', 'seo', 'shin', 'kwon', 'hwang', 'ahn', 'song', 'ryu', 'hong'], 20)
rows = []
for n in names:
    rows.append((n, r.choice(teams), r.randint(40, 100)))
# 같은 팀 같은 점수를 하나 이상 만든다
a, b = r.sample(range(20), 2)
rows[b] = (rows[b][0], rows[a][1], rows[a][2])
r.shuffle(rows)
open('/root/algo/scores.csv', 'w').write('name,team,score\n' + ''.join(f'{n},{t},{s}\n' for n, t, s in rows))
out = sorted(rows, key=lambda x: (x[1], -x[2], x[0]))
open('/var/tmp/.lab_ranked', 'w').write('name,team,score\n' + ''.join(f'{n},{t},{s}\n' for n, t, s in out))
'''
RANK_SETUP = (f"rm -f /root/algo/scores.csv /tmp/ranked.csv /var/tmp/.lab_ranked && mkdir -p /root/algo && "
              f"echo {base64.b64encode(RANK_GEN.encode()).decode()} | base64 -d > /var/tmp/.lab_gen.py && python3 /var/tmp/.lab_gen.py; rc=$?; rm -f /var/tmp/.lab_gen.py; exit $rc")


def same(f, h):
    """빈 줄과 줄 끝 공백을 빼고 기대값과 같은지"""
    return f'[ -s {h} ] && [ "$(sed "s/[ \\t]*$//" {f} 2>/dev/null | grep .)" = "$(grep . {h})" ]'


b = SetBuilder(1154, '정렬과 Top-K: 무엇으로 정렬할지 정하고, 다 정렬하지 않고 위 N 개만 뽑기',
               '정렬 키를 여러 개 두는 법, 숫자를 글자로 정렬할 때의 함정, 안정 정렬, 다 정렬하지 않고 힙으로 위 N 개만 뽑는 법과 그 비용을 익힙니다. '
               '터미널에서는 접속 로그에서 가장 느린 요청 5개를 뽑고, 점수표를 팀·점수·이름 순으로 정렬합니다.',
               'linux', '알고리즘', 132, 50, '🏆',
               [{"title": "Python 문서: Sorting HOW TO", "url": "https://docs.python.org/3/howto/sorting.html"},
                {"title": "Python 문서: heapq", "url": "https://docs.python.org/3/library/heapq.html"}], 1154)
b.use_case = '가장 느린 요청, 가장 큰 파일, 팀별 순위처럼 "위에서 몇 개"를 뽑을 때 정렬 기준을 정확히 세우고 큰 데이터에서도 빠르게 뽑을 수 있어요.'

b.choice('두 가지 기준으로 정렬하기',
         '장애 목록 `incidents` 의 각 항목은 `(severity, started_at, title)` 입니다. **심각도가 높은 것부터**(숫자가 클수록 심각), 같으면 **먼저 시작한 것부터** 보려고 합니다. 알맞은 코드는 무엇일까요?',
         '두 기준의 방향이 서로 다릅니다. 하나만 뒤집으려면 숫자에 무엇을 하면 될까요?',
         ['`sorted(incidents, key=lambda x: (-x[0], x[1]))`', '`sorted(incidents, key=lambda x: (x[0], x[1]), reverse=True)`',
          '`sorted(incidents, key=lambda x: (x[1], -x[0]))`', '`sorted(incidents, key=lambda x: x[0], reverse=True)`'], 0,
         '튜플 키는 앞 값부터 비교합니다. 심각도에 `-` 를 붙이면 큰 것이 앞에 오고 시작 시각은 그대로 오름차순입니다. `reverse=True` 는 두 기준을 모두 뒤집어 늦게 시작한 것이 먼저 오고, '
         '키 순서를 바꾸면 시각이 먼저 기준이 되며, 심각도만 쓰면 같은 심각도 안의 순서가 정해지지 않습니다(안정 정렬이라 원래 순서가 남을 뿐입니다).')

b.choice('숫자가 이상하게 정렬된다',
         '파일 크기를 `["9", "120", "15", "1000"]` 처럼 읽은 문자열 그대로 `sorted()` 했습니다. 결과는 무엇일까요?',
         '문자열은 앞 글자부터 하나씩 비교합니다.',
         ['`["1000", "120", "15", "9"]`', '`["9", "15", "120", "1000"]`', '`["120", "15", "1000", "9"]`', '정렬하지 못하고 오류가 난다'], 0,
         '문자열 비교는 첫 글자 `1` < `9` 라 "1000", "120", "15" 가 "9" 보다 앞에 오고, 그 안에서는 둘째 글자로 비교합니다. 숫자 크기로 정렬하려면 `sorted(xs, key=int)` 처럼 키를 숫자로 바꿉니다. '
         '셸의 `sort` 에 `-n` 을 빼먹었을 때와 같은 실수입니다.')

b.fill('위에서 N 개만 뽑기',
       '응답 시간 수백만 개 중에서 **가장 큰 10개**만 필요합니다. 전체를 정렬하지 않고 뽑는 표준 라이브러리 함수입니다. 빈칸을 고르세요.',
       '"n 개의 가장 큰 것"을 뜻하는 이름입니다.',
       'import heapq\ntop10 = heapq.{0}(10, latencies)',
       ['nlargest', 'nsmallest', 'heappush', 'heapify'], [0],
       '`heapq.nlargest(k, xs)` 는 크기 k 인 힙만 유지하며 한 번 훑어 O(n log k) 로 위 k 개를 돌려줍니다. `nsmallest` 는 가장 작은 것, `heappush` 는 하나 넣기, `heapify` 는 리스트를 힙으로 바꾸기입니다. '
       '`key=` 도 줄 수 있어 `heapq.nlargest(10, rows, key=lambda r: r[1])` 처럼 씁니다.')

b.choice('메모리에 다 못 올리는 로그',
         '로그가 **10억 줄**이라 메모리에 다 올릴 수 없습니다. 가장 느린 요청 **100개**를 뽑으려면 어떻게 하는 것이 맞을까요?',
         '필요한 것은 위 100개뿐입니다. 지금까지 본 것 중 무엇만 기억하면 될까요?',
         ['한 줄씩 읽으며 크기 100 인 최소 힙만 유지한다', '모든 줄을 리스트에 담아 정렬한다', '줄마다 지금까지의 리스트 전체를 정렬한다', '파일을 100번 읽으며 매번 최댓값을 하나씩 뽑는다'], 0,
         '최소 힙에 100개만 두고, 새 값이 힙의 가장 작은 값보다 크면 바꿔 넣습니다(`heapq.heappushpop`). 메모리 O(100), 시간 O(n log 100) 입니다. '
         '전부 담으면 메모리가 모자라고, 줄마다 정렬하면 O(n² log n), 100번 읽으면 O(100n) 이라 디스크를 100번 훑습니다.')

b.choice('안정 정렬을 쓰는 법',
         '파이썬의 `sort` 는 **안정 정렬**입니다(키가 같으면 원래 순서를 지킴). 배포 기록을 **서비스 이름순**으로, 같은 서비스 안에서는 **시각순**으로 놓으려고 두 번 정렬합니다. 어떤 순서로 정렬해야 할까요?',
         '마지막에 한 정렬이 가장 큰 기준이 됩니다.',
         ['시각으로 먼저 정렬하고, 그다음 서비스 이름으로 정렬한다', '서비스 이름으로 먼저 정렬하고, 그다음 시각으로 정렬한다', '어느 순서로 해도 결과가 같다', '안정 정렬로는 두 기준을 맞출 수 없다'], 0,
         '두 번째 정렬(서비스 이름)이 큰 기준이 되고, 같은 서비스 안에서는 첫 번째 정렬(시각) 순서가 그대로 남습니다. 반대로 하면 마지막 정렬인 시각순이 되어 서비스가 섞입니다. '
         '보통은 `key=lambda d: (d.service, d.at)` 처럼 튜플 키 한 번으로 끝내고, 방향이 섞인 복잡한 기준일 때 이 방법을 씁니다.')

b.fill('큰 것부터 정렬하기',
       '디스크 사용량 `(경로, 바이트)` 목록을 바이트가 **큰 것부터** 정렬합니다. 빈칸을 고르세요.',
       '정렬 방향을 뒤집는 인자입니다.',
       'rows.sort(key=lambda r: r[1], {0}=True)',
       ['reverse', 'descending', 'desc', 'order'], [0],
       '`reverse=True` 가 내림차순입니다. 숫자 키라면 `key=lambda r: -r[1]` 도 같습니다. 파이썬의 `sort`·`sorted` 에 `descending`·`desc`·`order` 인자는 없습니다.')

b.order('힙으로 위 K 개 뽑기',
        '값을 하나씩 읽으며 가장 큰 K 개를 유지하는 방법입니다. 한 값을 처리하는 순서로 카드를 놓으세요(처음 K 개는 그냥 힙에 넣었다고 칩니다).',
        '힙의 맨 위(`heap[0]`)는 지금 들고 있는 K 개 중 가장 작은 값입니다.',
        ['더 크면 힙의 가장 작은 값을 새 값으로 바꾼다(아니면 버린다)', '다음 값을 읽는다', '새 값을 힙의 가장 작은 값과 비교한다', '이 값의 처리를 끝내고 다음 값으로 돌아간다'],
        [1, 2, 0, 3],
        '읽고 → 힙의 최솟값(K 개 중 꼴찌)과 비교하고 → 크면 꼴찌를 내보내고 넣고(`heapreplace`), 아니면 버린 뒤 → 다음 값으로 돌아갑니다. 힙 크기는 늘 K 라 한 값에 O(log K) 입니다. '
        '끝나면 힙에 남은 K 개를 정렬해 출력합니다.')

b.choice('가장 큰 값 하나만',
         '로그 100만 줄에서 **가장 큰 응답 시간 하나**만 알면 됩니다. 가장 알맞은 것은 무엇일까요?',
         '하나만 필요하면 순서를 다 정할 필요가 없습니다.',
         ['`max(latencies)` 로 한 번 훑는다 (O(n))', '`sorted(latencies)[-1]` 로 정렬해 맨 끝을 본다', '`heapq.nlargest(1000, latencies)[0]` 를 쓴다', '값마다 나머지 전체와 비교해 가장 큰 것을 찾는다'], 0,
         '`max` 는 한 번 훑어 O(n) 입니다. 정렬은 O(n log n) 이라 더 느리고, 1000개를 뽑을 이유도 없으며, 값마다 전체와 비교하면 O(n²) 입니다. 위 1개는 max, 위 k 개는 힙, 전체 순서가 필요할 때만 정렬합니다.')

b.nt('가장 느린 요청 5개 뽑기',
     '`/root/algo/access.log` 의 줄 모양은 `2026-12-09T10:03:21 GET /api/orders 200 734ms` 입니다(마지막 칸이 응답 시간).\n\n'
     '응답 시간이 **가장 긴 요청 5개**를 `시간(ms 숫자만) 경로` 로, 긴 것부터 `/tmp/top5.txt` 에 적으세요. 시간이 같으면 **경로 문자열순**입니다. 예: `8812 /api/search`',
     '줄마다 마지막 칸에서 `ms` 를 떼고 정수로 바꿔 `(시간, 경로)` 를 모으세요. 정렬 키는 `(-시간, 경로)` 입니다. '
     '`heapq.nsmallest(5, rows, key=lambda t: (-t[0], t[1]))` 로 바로 뽑아도 됩니다. 셸이라면 awk 로 `시간 경로` 두 칸을 만든 뒤 `sort -k1,1nr -k2,2` 처럼 칸과 방향을 따로 줍니다.',
     "python3 - <<'EOF' > /tmp/top5.txt\nimport heapq\nrows = []\nfor line in open('/root/algo/access.log'):\n    f = line.split()\n    if len(f) < 5:\n        continue\n"
     "    rows.append((int(f[-1].rstrip('ms')), f[2]))\nfor ms, path in heapq.nsmallest(5, rows, key=lambda t: (-t[0], t[1])):\n    print(ms, path)\nEOF\ncat /tmp/top5.txt\n\n"
     "# 셸: awk '{sub(/ms$/, \"\", $5); print $5, $3}' /root/algo/access.log | sort -k1,1nr -k2,2 | head -5\n"
     "# 숫자 칸은 -n 으로, 방향은 칸마다 r 을 따로 붙인다. 동점 규칙을 안 정하면 돌릴 때마다 결과가 달라 보일 수 있다",
     SLOW_SETUP,
     [chk('가장 느린 요청 5개가 규칙대로 있다', same('/tmp/top5.txt', '/var/tmp/.lab_top5'))])

b.nt('점수표를 팀·점수·이름 순으로',
     '`/root/algo/scores.csv` 는 `name,team,score` 머리글이 있는 CSV 입니다. 머리글은 그대로 첫 줄에 두고, 나머지 줄을 **팀 이름순**, 같은 팀 안에서는 **점수가 높은 것부터**, 점수도 같으면 **이름순**으로 정렬해 `/tmp/ranked.csv` 에 쓰세요.',
     '`csv` 모듈이나 `split(",")` 으로 읽고, 점수는 `int` 로 바꿔 키 `(팀, -점수, 이름)` 으로 정렬하세요. 점수를 문자열로 두면 "100" 이 "40" 보다 앞에 오지 않습니다.',
     "python3 - <<'EOF'\nimport csv\nwith open('/root/algo/scores.csv') as f:\n    rows = list(csv.DictReader(f))\nrows.sort(key=lambda r: (r['team'], -int(r['score']), r['name']))\n"
     "with open('/tmp/ranked.csv', 'w') as f:\n    f.write('name,team,score\\n')\n    for r in rows:\n        f.write(f\"{r['name']},{r['team']},{r['score']}\\n\")\nEOF\ncat /tmp/ranked.csv\n\n"
     "# 셸: (head -1 scores.csv; tail -n +2 scores.csv | sort -t, -k2,2 -k3,3nr -k1,1) — 구분자 -t, 와 칸마다 방향\n"
     "# 키를 튜플로 한 번에 주면 방향이 섞여도(점수만 내림차순) 숫자에 - 를 붙여 해결된다",
     RANK_SETUP,
     [chk('머리글 아래 세 기준대로 정렬돼 있다', same('/tmp/ranked.csv', '/var/tmp/.lab_ranked'))])

if __name__ == '__main__':
    preview(b)
