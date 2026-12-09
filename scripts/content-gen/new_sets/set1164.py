import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1164: 알고리즘 단원 137(구간과 탐욕) 첫 세트. 객관식 5 + 빈칸 2 + 순서 1 + 실습 2.
# 근거: 2026-12-09 Jiho "진행"(남은 6단원). 명세 docs/specs/spec_algorithm_category.md.
# 샌드박스 linux(python3 3.10). 실습 두 개:
#   1) 여러 팀의 점검 시간대를 시작순으로 정렬해 겹치거나 맞닿은 것을 합친다.
#   2) 세션 로그(로그인·로그아웃)를 사건으로 펼쳐 시간순으로 훑어(스위프) 동시 접속이 가장 많던 순간과 그 수를 구한다.
#   값은 setup 마다 무작위이고 기대값은 /var/tmp/.lab_* 에 남긴다(학습자가 root 라 읽을 수 있지만 위협 모델 안이다, 1115 와 같음).
# 겹침: 722(DB)가 SQL 로 같은 방의 겹치는 예약 쌍을 찾는다(쌍 찾기, 맞닿음 제외). 여기서는 겹침을 합치기, 동시 개수 최대(스위프),
#   탐욕 선택(끝나는 시각순)과 탐욕이 틀리는 경우를 다룬다. 같은 단원 1165 는 코드 실습이다.

MERGE_GEN = r'''import random
r = random.Random()
teams = ['infra', 'db', 'net', 'storage', 'security', 'app']
def hm(m):
    return f'{m // 60:02d}:{m % 60:02d}' if m < 1440 else '24:00'
def merge(rows, touch=True, use_max=True):
    out = []
    for s, e, _ in sorted(rows):
        if out and (s <= out[-1][1] if touch else s < out[-1][1]):
            out[-1][1] = max(out[-1][1], e) if use_max else e
        else:
            out.append([s, e])
    return out
# 맞닿는 것과 품는 것을 넣고, "맞닿음을 따로 둠(<)"과 "끝을 덮어씀(max 없음)" 두 실수가 모두 답을 바꿀 때까지 다시 만든다
for _ in range(200):
    rows = []
    for _ in range(40):
        s = r.randint(0, 1440 - 30)
        rows.append((s, min(1440, s + r.choice([15, 30, 30, 45, 60, 90, 120])), r.choice(teams)))
    s, e, _ = rows[0]
    rows.append((e, min(1440, e + 30), 'net'))
    s, e, _ = rows[1]
    if e - s >= 30:
        rows.append((s + 5, e - 5, 'app'))
    good = merge(rows)
    if good != merge(rows, touch=False) and good != merge(rows, use_max=False):
        break
r.shuffle(rows)
open('/root/algo/maint.txt', 'w').write(''.join(f'{t} {hm(s)} {hm(e)}\n' for s, e, t in rows))
open('/var/tmp/.lab_merged', 'w').write(''.join(f'{hm(s)} {hm(e)}\n' for s, e in good))
'''
MERGE_SETUP = (f"rm -f /root/algo/maint.txt /tmp/merged.txt /var/tmp/.lab_merged && mkdir -p /root/algo && "
               f"echo {base64.b64encode(MERGE_GEN.encode()).decode()} | base64 -d > /var/tmp/.lab_gen.py && python3 /var/tmp/.lab_gen.py; rc=$?; rm -f /var/tmp/.lab_gen.py; exit $rc")

SESS_GEN = r'''import random
r = random.Random()
def hms(t):
    return f'{t // 3600:02d}:{t % 3600 // 60:02d}:{t % 60:02d}'
def peak(rows, out_first):
    ev = sorted([(s, 1 if out_first else 0) for s, e in rows] + [(e, 0 if out_first else 1) for s, e in rows])
    cur = best = 0
    at = None
    for t, k in ev:
        cur += 1 if k == (1 if out_first else 0) else -1
        if cur > best:
            best, at = cur, t
    return at, best
# 로그아웃과 같은 초에 로그인하는 세션을 여럿 넣고, 같은 초를 겹친다고 잘못 세면 답이 달라지는 데이터가 나올 때까지 다시 만든다
for _ in range(50):
    rows = []
    for i in range(3000):
        s = r.randint(8 * 3600, 19 * 3600)
        rows.append((s, s + r.randint(60, 3 * 3600)))
    for _ in range(600):
        s, e = r.choice(rows)
        rows.append((e, e + r.randint(60, 1800)))
    good = peak(rows, True)
    if good != peak(rows, False):
        break
r.shuffle(rows)
open('/root/algo/sessions.txt', 'w').write(''.join(f'user{r.randint(1, 900):03d} {hms(s)} {hms(e)}\n' for s, e in rows))
open('/var/tmp/.lab_peak_sess', 'w').write(f'{hms(good[0])} {good[1]}\n')
'''
SESS_SETUP = (f"rm -f /root/algo/sessions.txt /tmp/peak_sessions.txt /var/tmp/.lab_peak_sess && mkdir -p /root/algo && "
              f"echo {base64.b64encode(SESS_GEN.encode()).decode()} | base64 -d > /var/tmp/.lab_gen.py && python3 /var/tmp/.lab_gen.py; rc=$?; rm -f /var/tmp/.lab_gen.py; exit $rc")


def same(f, h):
    """빈 줄과 줄 끝 공백을 빼고 기대값과 같은지"""
    return f'[ -s {h} ] && [ "$(sed "s/[ \\t]*$//" {f} 2>/dev/null | grep .)" = "$(grep . {h})" ]'


b = SetBuilder(1164, '구간과 탐욕: 겹치는 시간 합치기, 동시에 몇 개, 그때그때 최선으로 고르기',
               '시작과 끝이 있는 구간을 시작순으로 정렬해 합치는 법, 시작·끝을 사건으로 펼쳐 시간순으로 훑는 스위프, 끝나는 시각이 이른 것부터 고르는 탐욕 선택과 '
               '탐욕이 틀리는 경우를 익힙니다. 터미널에서는 여러 팀의 점검 시간대를 합치고, 세션 로그에서 동시 접속이 가장 많던 순간을 찾습니다.',
               'linux', '알고리즘', 137, 150, '⏱️',
               [{"title": "Python 문서: Sorting HOW TO", "url": "https://docs.python.org/3/howto/sorting.html"}], 1164)
b.use_case = '점검 시간 합치기, 회의실·라이선스가 동시에 몇 개 필요한지, 한정된 시간에 작업을 가장 많이 넣기를 정확한 규칙으로 계산할 수 있어요.'

b.choice('합치기 전에 할 일',
         '점검 시간대 목록에서 겹치는 것들을 합치려 합니다. 한 번 훑으며 합치려면 먼저 무엇을 해야 할까요?',
         '훑는 동안 "지금 합치고 있는 구간"과 다음 구간만 비교하려면?',
         ['시작 시각순으로 정렬한다', '끝 시각순으로 정렬한다', '길이순으로 정렬한다', '정렬하지 않아도 된다'], 0,
         '시작순으로 정렬하면 다음 구간이 지금 구간과 겹치지 않는 순간, 뒤의 어떤 구간도 지금 구간과 겹치지 않음이 보장돼 한 번 훑기(O(N log N))로 끝납니다. '
         '끝순 정렬은 앞에서 시작한 긴 구간이 뒤에 나와 이미 내보낸 구간과 다시 겹칠 수 있고, 길이순은 순서와 상관없으며, 정렬하지 않으면 쌍마다 비교해 O(N²) 입니다.')

b.choice('작업을 가장 많이 넣기',
         '서버 한 대에 시간이 정해진 배치 작업들을 넣습니다. 겹치는 작업은 함께 못 돌립니다. **작업 수를 가장 많게** 하려면 어떤 기준으로 골라 나가야 할까요?',
         '어떤 작업을 고르면 남은 시간이 가장 많이 남을까요?',
         ['끝나는 시각이 가장 이른 작업부터', '시작 시각이 가장 이른 작업부터', '가장 짧은 작업부터', '다른 작업과 가장 적게 겹치는 작업부터'], 0,
         '가장 일찍 끝나는 작업을 고르면 남은 시간이 가장 많이 남고, 어떤 최적 해의 첫 작업도 이것으로 바꿔 끼울 수 있어 탐욕이 최적입니다. '
         '일찍 시작하지만 하루 종일 걸리는 작업, 짧지만 두 작업 사이에 걸쳐 둘을 막는 작업이 있으면 다른 기준은 틀립니다. 가장 적게 겹치는 것부터 고르는 기준에도 반례가 있습니다.')

b.choice('탐욕이 틀리는 경우',
         '내부 포인트로 비용을 낼 때 단위가 **1, 3, 4** 포인트입니다. 6 포인트를 가장 적은 개수로 맞추려고 "가장 큰 단위부터 최대한" 고르는 탐욕을 썼습니다. 결과는 어떨까요?',
         '탐욕으로 고른 것과 다른 조합을 직접 세어 보세요.',
         ['4+1+1 로 3개를 고르지만 3+3 의 2개가 최적이다', '3+3 으로 2개를 골라 탐욕도 최적을 낸다', '4+1+1 로 3개를 고르고 이것이 가장 적다', '4 를 고른 뒤 남은 2 를 못 만든다고 멈춘다'], 0,
         '큰 것부터 고르면 4 → 남은 2 → 1+1 로 3개입니다. 3+3 이면 2개라 탐욕이 틀립니다. 탐욕은 "지금 최선이 전체 최선"임이 증명될 때만 맞고, 아니면 모든 금액에 대해 최소 개수를 표로 채우는 방법(동적 계획법)을 씁니다. '
         '1, 5, 10, 50 처럼 단위가 배수로 이어지면 탐욕이 맞습니다.')

b.choice('동시에 몇 개가 필요한가',
         '회의 목록(시작, 끝)으로 **회의실이 최소 몇 개** 필요한지 구하려 합니다. 알맞은 방법은 무엇일까요?',
         '어느 순간 동시에 열려 있는 회의 수를 생각해 보세요.',
         ['동시에 열린 회의 수의 최댓값을 구한다', '회의 수를 그대로 방 수로 답한다', '서로 겹치는 회의 쌍이 몇 개인지 센다', '가장 긴 회의 길이를 하루 길이로 나눈다'], 0,
         '필요한 방 수는 동시에 열린 회의 수의 최댓값입니다. 사건을 시간순으로 훑으며 +1/-1 을 누적하면 O(N log N) 에 구합니다(스위프). 회의 수는 겹치지 않으면 과하고, '
         '긴 회의 A 하나에 서로 안 겹치는 B·C·D 가 차례로 겹치면 겹치는 쌍은 3개지만 방은 2개면 됩니다.')

b.choice('같은 시각의 시작과 끝',
         '세션이 [로그인, 로그아웃) 처럼 로그아웃 시각에는 이미 나간 것으로 칩니다. 사건을 `(시각, +1 또는 -1)` 로 만들어 정렬할 때, 같은 시각에 로그아웃(-1)과 로그인(+1)이 함께 있으면 어떻게 놓아야 할까요?',
         '같은 초에 한 명이 나가고 한 명이 들어오면 그 순간 동시 접속은 늘어난 것일까요?',
         ['-1 을 먼저 놓는다', '+1 을 먼저 놓는다', '순서는 결과에 영향이 없다', '같은 시각의 사건은 하나를 버린다'], 0,
         '나간 뒤에 들어오는 것으로 처리해야 그 순간을 겹친다고 세지 않습니다. 튜플 정렬은 둘째 값을 비교해 `(t, -1)` 이 `(t, 1)` 보다 앞이라 따로 할 일이 없습니다. +1 을 먼저 놓으면 최댓값이 그 초의 로그아웃 수만큼까지 부풀 수 있습니다. '
         '구간을 [시작, 끝] 으로 양 끝 포함으로 본다면 반대로 +1 을 먼저 놓습니다. 규칙을 먼저 정하는 것이 핵심입니다.')

b.fill('시작 시각으로 정렬',
       '구간 목록 `iv` 의 각 항목은 `(시작, 끝)` 입니다. 합치기 전에 시작 시각순으로 정렬합니다. 빈칸을 고르세요.',
       '튜플에서 시작 시각은 몇 번째 칸인가요?',
       'iv.sort(key=lambda x: x[{0}])',
       ['0', '1', '-1', '2'], [0],
       '`x[0]` 이 시작입니다. 튜플은 그냥 `iv.sort()` 만 해도 시작, 그다음 끝 순으로 정렬됩니다. `x[1]`·`x[-1]` 은 끝 시각 기준, `x[2]` 는 범위 밖입니다.')

b.fill('합칠 때 끝을 고르기',
       '지금 합치는 구간의 끝 `cur_end` 와 겹치는 새 구간 `(s, e)` 를 합칩니다. 새 구간이 지금 구간 안에 쏙 들어가는 경우도 맞게 빈칸을 고르세요.',
       '둘 중 더 늦게 끝나는 쪽이 합친 구간의 끝입니다.',
       'if s <= cur_end:\n    cur_end = {0}(cur_end, e)',
       ['max', 'min', 'sum', 'abs'], [0],
       '`max(cur_end, e)` 여야 새 구간이 안에 들어갈 때(e < cur_end) 끝이 줄지 않습니다. 그냥 `cur_end = e` 로 쓰면 바로 그 경우에 끝이 당겨지는 흔한 실수가 생깁니다. `min` 은 같은 실수, `sum`·`abs` 는 시각이 아닙니다.')

b.order('겹치는 구간 합치기',
        '구간 목록을 합치는 순서입니다. 순서대로 놓으세요.',
        '정렬하고, 첫 구간을 쥐고, 다음 구간마다 늘이거나 내보내고, 마지막에 쥔 것을 내보냅니다.',
        ['첫 구간을 "지금 구간"으로 쥔다', '구간을 시작 시각순으로 정렬한다', '쥐고 있던 마지막 구간을 결과에 넣는다',
         '다음 구간마다, 시작이 지금 끝 이하면 끝을 늘이고 아니면 지금 구간을 결과에 넣고 새 구간을 쥔다'],
        [1, 0, 3, 2],
        '정렬 → 첫 구간을 쥠 → 나머지를 하나씩 보며 늘이거나 내보내고 새로 쥠 → 끝나면 쥐고 있던 것을 내보냅니다. 마지막 단계를 빼먹으면 맨 끝 구간이 사라집니다. '
        '"이하"로 비교하면 10:00 에 끝나고 10:00 에 시작하는 맞닿은 구간도 합쳐집니다(미만이면 따로 둡니다).')

b.nt('여러 팀의 점검 시간대 합치기',
     '`/root/algo/maint.txt` 의 줄 모양은 `db 09:30 10:15` 로, 팀과 점검 시작·끝(같은 날, `24:00` 은 자정)입니다. 겹치거나 품거나 **맞닿은(10:00 에 끝나고 10:00 에 시작)** 시간대는 하나로 합칩니다.\n\n'
     '합친 시간대를 시작순으로 `시작 끝` 꼴(예: `09:30 11:00`)로 한 줄씩 `/tmp/merged.txt` 에 적으세요.',
     '시각을 분으로 바꿔 `(시작, 끝)` 을 모으고, 시작순으로 정렬한 뒤 "시작이 지금 끝 **이하**면 끝을 `max` 로 늘이고, 아니면 내보내기" 를 하세요. 출력할 때 다시 `HH:MM` 으로 바꿉니다(1440 분은 `24:00`). '
     '`HH:MM` 문자열은 자릿수가 같아 문자열 정렬도 시간 순서지만, 끝을 비교·`max` 할 때도 같은 꼴인지 주의하세요.',
     "python3 - <<'EOF' > /tmp/merged.txt\ndef m(s):\n    h, mi = s.split(':')\n    return int(h) * 60 + int(mi)\n\niv = []\nfor line in open('/root/algo/maint.txt'):\n    _, s, e = line.split()\n    iv.append((m(s), m(e)))\niv.sort()\nout = []\n"
     "for s, e in iv:\n    if out and s <= out[-1][1]:\n        out[-1][1] = max(out[-1][1], e)\n    else:\n        out.append([s, e])\nfor s, e in out:\n    print(f'{s // 60:02d}:{s % 60:02d} {e // 60:02d}:{e % 60:02d}')\nEOF\ncat /tmp/merged.txt\n\n"
     "# out[-1] 이 '지금 쥔 구간'이라 마지막 구간을 따로 내보낼 필요가 없는 꼴이다\n"
     "# 1440 분은 24 시 00 분으로 그대로 찍힌다. 다른 구간 안에 든 구간은 max 덕분에 끝을 당기지 않는다",
     MERGE_SETUP,
     [chk('합친 시간대가 규칙대로 있다', same('/tmp/merged.txt', '/var/tmp/.lab_merged'))])

b.nt('동시 접속이 가장 많던 순간',
     '`/root/algo/sessions.txt` 의 줄 모양은 `user042 09:12:30 10:40:05` 로, 사용자·로그인·로그아웃 시각(같은 날)입니다. 세션은 **로그아웃 시각에는 이미 나간 것**으로 칩니다(같은 초에 나가고 들어오면 겹치지 않음).\n\n'
     '동시 접속 수가 가장 많았던 값과 그 값에 **처음 다다른 시각**을 `시각 수` 꼴(예: `14:03:11 187`)로 `/tmp/peak_sessions.txt` 에 적으세요.',
     '세션마다 `(로그인, +1)`, `(로그아웃, -1)` 사건을 만들어 정렬하고, 차례로 더하며 최댓값이 **커질 때만** 시각을 기록하세요. 튜플 정렬은 같은 시각에서 -1 을 먼저 놓아 규칙과 맞습니다. '
     '시각마다 모든 세션을 확인하면 3천 세션 × 수만 초로 느리고, 같은 초 처리도 어긋나기 쉽습니다.',
     "python3 - <<'EOF' > /tmp/peak_sessions.txt\ndef sec(s):\n    h, m, x = map(int, s.split(':'))\n    return h * 3600 + m * 60 + x\n\nev = []\nfor line in open('/root/algo/sessions.txt'):\n    _, a, b = line.split()\n    ev.append((sec(a), 1))\n    ev.append((sec(b), -1))\nev.sort()\n"
     "cur = best = 0\nat = None\nfor t, d in ev:\n    cur += d\n    if cur > best:\n        best, at = cur, t\nprint(f'{at // 3600:02d}:{at % 3600 // 60:02d}:{at % 60:02d} {best}')\nEOF\ncat /tmp/peak_sessions.txt\n\n"
     "# 스위프: 구간을 사건으로 펼쳐 시간순으로 한 번 훑는다. O(N log N)\n"
     "# 라이선스 동시 사용 수, 회의실 수, 동시 연결 상한 점검이 모두 이 모양이다",
     SESS_SETUP,
     [chk('가장 많은 동시 접속 수와 처음 다다른 시각이 맞다', same('/tmp/peak_sessions.txt', '/var/tmp/.lab_peak_sess'))])

if __name__ == '__main__':
    preview(b)
