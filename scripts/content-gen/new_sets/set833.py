import sys, os, math; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 833: 어림 계산 첫 실습 (시스템 설계 단원 75 "어림 계산과 병목" 의 쉬운 짝 실습, 2026-12-02 사용자 요청 "시스템 설계 보강" 2회차, 명세 단원 1 "로그에서 초당 요청 수 세기").
# 쉬운 실습 규칙(26회차): 과제 하나에 개념 하나, 첫 문장이 할 일, 힌트가 명령을 짚음, 풀이 1~3줄.
# 비교한 세트:
#  - 774·775(어림 계산 퀴즈: 하루 사용자 → 초당 요청, 피크 배수, 저장량, 대역폭, 리틀의 법칙): 숫자를 주고 계산하게 한다. 여기서는 실제 접속 로그에서 그 숫자를 직접 센다.
#  - 리눅스 로그 세트(15 로그와 텍스트 처리, 47·49 sort·uniq·wc 등): 명령 연습이 목적. 여기서는 같은 명령으로 "평균 대 피크", "피크로 서버 수 정하기", "읽기·쓰기 비율" 이라는 설계 숫자를 뽑는다.
# 새 각도: 1 평균 초당 요청 수 2 가장 바쁜 1초의 요청 수 3 피크로 필요한 서버 수(올림) 4 쓰기 요청 비율
# 로그는 setup 이 정해진 식으로 만든다(무작위 없음). 기대값은 같은 식을 이 파일에서 계산해 상수로 채점한다(학습자가 로그를 고쳐도 기대값은 그대로).
# 학습자는 root (etude-linux). 경로는 모두 절대 경로.

LOG = '/srv/lab/logs/access.log'
PER_SERVER = 20

def count(s):
    n = 2 + (s * 7) % 5
    if 1800 <= s < 1860:   # 09:30 대의 1분 동안 몰림
        n += 30 + (s * 13) % 17
    return n

def method(s, k):
    return 'POST' if (s + k) % 9 == 0 else 'GET'

TOTAL = sum(count(s) for s in range(3600))
PEAK = max(count(s) for s in range(3600))
POSTS = sum(1 for s in range(3600) for k in range(count(s)) if method(s, k) == 'POST')
AVG = TOTAL // 3600
SERVERS = math.ceil(PEAK / PER_SERVER)
WPCT = POSTS * 100 // TOTAL
assert SERVERS > math.ceil(TOTAL / 3600 / PER_SERVER)   # 평균으로 셈하면 틀리게 나와야 한다
assert AVG != PEAK and SERVERS not in (AVG, PEAK)

# setup 의 awk 가 위와 같은 식으로 로그를 만든다
GEN = ("awk 'BEGIN { for (s = 0; s < 3600; s++) { n = 2 + (s * 7) % 5; if (s >= 1800 && s < 1860) n += 30 + (s * 13) % 17; "
       "t = sprintf(\"2026-12-01T09:%02d:%02d\", int(s / 60), s % 60); "
       "for (k = 0; k < n; k++) { m = ((s + k) % 9 == 0) ? \"POST\" : \"GET\"; p = (m == \"POST\") ? \"/orders\" : sprintf(\"/products/%d\", (s + k) % 50); "
       f"printf \"%s %s %s 200\\n\", t, m, p }} }} }}' > {LOG}")
SETUP = f"rm -rf /srv/lab/logs /tmp/avg.txt /tmp/peak.txt /tmp/servers.txt /tmp/write_pct.txt; mkdir -p /srv/lab/logs; {GEN}"

def num_is(path, v):
    return f'[ "$(tr -d "[:space:]" < {path} 2>/dev/null)" = "{v}" ]'

b = SetBuilder(833, '어림 계산 첫 실습: 접속 로그에서 평균·피크 요청 수와 서버 대수 세기',
               '쇼핑몰 웹 서버의 한 시간 치 접속 로그에서 설계에 필요한 숫자를 직접 셉니다. 평균 초당 요청 수, 가장 바쁜 1초의 요청 수, 피크를 버티는 데 필요한 서버 대수, 쓰기 요청의 비율을 '
               '`wc`·`cut`·`uniq`·`grep` 같은 명령 한두 줄로 뽑고, 평균만 보면 왜 틀리는지 숫자로 확인합니다.',
               'linux', '시스템 설계', 75, 802, '🧾',
               [{"title": "uniq(1)", "url": "https://man7.org/linux/man-pages/man1/uniq.1.html"},
                {"title": "cut(1)", "url": "https://man7.org/linux/man-pages/man1/cut.1.html"},
                {"title": "wc(1)", "url": "https://man7.org/linux/man-pages/man1/wc.1.html"}], 833)
b.use_case = '서버를 몇 대 둘지 정해야 할 때, 접속 로그에서 평균과 피크 요청 수를 직접 세어 숫자로 근거를 댈 수 있어요.'

LOGDESC = (f'로그 `{LOG}` 는 09:00:00 부터 09:59:59 까지 한 시간 치이고, 한 줄이 요청 하나입니다. 줄은 시각 순서이며 모양은 `2026-12-01T09:30:05 GET /products/12 200` 처럼 시각, 방식, 경로, 상태 코드입니다.')

# 1
b.nt('한 시간 로그의 평균 초당 요청 수',
     f'접속 로그의 **평균 초당 요청 수**를 구해 `/tmp/avg.txt` 에 숫자만 적으세요(소수점 아래는 버립니다).\n\n- {LOGDESC}\n- 한 시간은 3,600초입니다.',
     '`wc -l < 파일` 은 줄 수(= 요청 수)만 숫자로 보여 줍니다. 셸의 `$(( 식 ))` 으로 나누면 소수점 아래가 버려집니다. 예: `echo $(( $(wc -l < 파일) / 3600 ))`',
     f"echo $(( $(wc -l < {LOG}) / 3600 )) > /tmp/avg.txt\ncat /tmp/avg.txt\n\n# 한 시간 요청 수 {TOTAL} 를 3600 초로 나눈 값. 평균은 몰리는 순간을 감춘다",
     SETUP, [chk('평균 초당 요청 수가 맞다', num_is('/tmp/avg.txt', AVG))])
# 2
b.nt('가장 바쁜 1초에 몇 건이 왔나',
     f'접속 로그에서 **요청이 가장 많았던 1초의 요청 수**(피크)를 구해 `/tmp/peak.txt` 에 숫자만 적으세요.\n\n- {LOGDESC}\n- 같은 시각(초)이 적힌 줄이 그 1초에 온 요청입니다.',
     '`cut -d" " -f1 파일` 로 시각만 뽑고, `uniq -c` 로 같은 시각이 몇 줄인지 셉니다(줄이 시각 순서라 바로 셀 수 있음). `sort -rn | head -n 1` 로 가장 큰 것을 고르세요.',
     f"cut -d' ' -f1 {LOG} | uniq -c | sort -rn | head -n 1\n"
     f"cut -d' ' -f1 {LOG} | uniq -c | sort -rn | head -n 1 | awk '{{print $1}}' > /tmp/peak.txt\n\n"
     f"# 평균은 {AVG} 인데 가장 바쁜 1초는 {PEAK} 건이다. 09:30 대의 1분 동안 몰렸다",
     SETUP, [chk('피크 1초의 요청 수가 맞다', num_is('/tmp/peak.txt', PEAK))])
# 3
b.nt('피크를 버티려면 서버가 몇 대 필요할까',
     f'서버 한 대가 **초당 {PER_SERVER}건**까지 처리할 수 있을 때, 이 로그의 가장 바쁜 1초를 버티는 데 필요한 **서버 대수**를 `/tmp/servers.txt` 에 숫자만 적으세요(모자라면 안 되니 올림합니다).\n\n'
     f'- {LOGDESC}\n- 피크는 이 문제에서 다시 구합니다(앞 문제의 파일은 새 환경에 없습니다). 평균으로 셈하면 몇 대가 나오는지도 비교해 보세요.',
     f'피크 ÷ {PER_SERVER} 를 올림합니다. 셸 정수 나눗셈은 버림이라, 올림은 `$(( (피크 + {PER_SERVER - 1}) / {PER_SERVER} ))` 처럼 나누는 수보다 1 작은 값을 더해 나눕니다.',
     f"p=$(cut -d' ' -f1 {LOG} | uniq -c | sort -rn | head -n 1 | awk '{{print $1}}')\n"
     f"echo $(( (p + {PER_SERVER - 1}) / {PER_SERVER} )) > /tmp/servers.txt\ncat /tmp/servers.txt\n\n"
     f"# 평균({AVG})으로 셈하면 {math.ceil(AVG / PER_SERVER)}대지만 피크({PEAK})를 버티려면 {SERVERS}대가 필요하다. 한 대가 빠질 때까지 버티려면 한 대를 더 둔다",
     SETUP, [chk('필요한 서버 대수가 맞다', num_is('/tmp/servers.txt', SERVERS))])
# 4
b.nt('요청 가운데 쓰기는 몇 퍼센트일까',
     f'접속 로그에서 **쓰기 요청(POST)이 전체의 몇 퍼센트**인지 구해 `/tmp/write_pct.txt` 에 숫자만 적으세요(소수점 아래는 버립니다).\n\n- {LOGDESC}\n- 읽기는 `GET`, 쓰기는 `POST` 입니다.',
     '`grep -c " POST " 파일` 은 POST 가 든 줄 수를 셉니다. 퍼센트는 `$(( 쓰기 * 100 / 전체 ))` 처럼 100 을 먼저 곱한 뒤 나눠야 0 이 되지 않습니다.',
     f"w=$(grep -c ' POST ' {LOG}); t=$(wc -l < {LOG})\necho $(( w * 100 / t )) > /tmp/write_pct.txt\ncat /tmp/write_pct.txt\n\n"
     "# 읽기가 대부분이면 읽기 쪽(캐시, 복제본)을 먼저 늘리는 것이 효과가 크다",
     SETUP, [chk('쓰기 비율이 맞다', num_is('/tmp/write_pct.txt', WPCT))])
# 5
b.choice('1분 단위로 묶어 세면 피크가 어떻게 보일까',
         '같은 로그를 1초가 아니라 **1분 단위**로 묶어 요청 수를 센 뒤, 가장 바쁜 1분의 요청 수를 60으로 나눠 "피크 초당 요청 수" 라고 보고했습니다. 이 값은 2번 실습에서 센 1초 피크와 비교해 어떨까요?',
         '1분 안에서도 바쁜 초와 한가한 초가 섞여 있습니다.',
         ['1초 피크보다 낮게 나와 가장 바쁜 순간에 서버가 모자랄 수 있다', '1초 피크와 늘 똑같이 나온다', '1초 피크보다 높게 나와 서버를 넉넉하게 잡게 된다', '1분 단위가 더 정확하니 1초 피크 대신 늘 이 값으로 서버 대수를 정해야 한다'], 0,
         '1분 동안의 합을 60으로 나누면 그 1분의 평균이 되어, 그 안의 가장 바쁜 1초보다 같거나 낮습니다. 넓게 묶을수록 몰림이 감춰지므로, 서버 대수처럼 순간을 버텨야 하는 숫자는 짧은 단위의 피크로 셉니다. '
         '1분 안의 모든 초가 똑같이 바쁠 때만 두 값이 같고, 높게 나오는 일은 없습니다. 1분 단위는 추세를 보거나 저장 공간을 줄일 때 쓸모 있습니다.')
# 6
b.fill('같은 줄이 몇 번 나왔는지 세기', '시각 순서로 된 로그에서 같은 시각이 몇 줄씩인지 세려고 합니다. 빈칸을 채우세요.', '세어(count) 주는 옵션입니다.',
       f"cut -d' ' -f1 {LOG} | uniq {{0}}", ['-c', '-d', '-u', '-i'], [0],
       '`uniq -c` 는 연달아 같은 줄을 하나로 줄이면서 앞에 개수를 붙입니다. `-d` 는 두 번 이상 나온 줄만, `-u` 는 한 번만 나온 줄만 보여 주고, `-i` 는 대소문자를 무시합니다. `uniq` 는 붙어 있는 같은 줄만 세므로 순서가 섞인 입력은 먼저 `sort` 합니다.')
# 7
b.order('로그에서 서버 대수를 어림하는 순서', '접속 로그 하나로 "서버가 몇 대 필요한가" 에 답하려 합니다. 순서대로 놓으세요.', '나눌 숫자가 먼저 있어야 나눌 수 있습니다.',
        ['서버 한 대의 처리량으로 나눠 올림한다', '1초 단위로 요청 수를 센다', '한 대가 빠져도 버티게 한 대를 더한다', '가장 바쁜 1초의 요청 수를 고른다'], [1, 3, 0, 2],
        '피크는 1초 단위로 센 값이 있어야 고를 수 있고, 나눌 숫자는 피크입니다. 한 대를 더하는 여유는 피크를 버티는 대수가 나온 뒤에 얹습니다.')

if __name__ == '__main__':
    preview(b)
