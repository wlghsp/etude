import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1422: 데이터베이스 단원 30(SQL 1 · 조회) 쉬운 실습 — 상담 티켓 표를 묶어서 요약하기. 실습 5개, 퀴즈 없음. 세트 330(집계와 묶기 2/2) 뒤에 둔다.
# 근거: 2026-12-22 공개 분야 실습 빈틈 채우기(리드 배정). 단원 30 의 집계 실습은 675·752(함정·심화)뿐이고, 쉬운 손연습은 단원 44 의 366 에 COUNT·SUM·GROUP BY 한 열·HAVING COUNT 정도다.
# 샌드박스 linux-db(etude-linux-db, MariaDB 10.6). setup 이 매번 RAND() 로 티켓 60행을 새로 만들어 답이 실행마다 다르다.
# 비교한 세트(데이터베이스 터미널 전체 제목 grep): 366(COUNT·SUM 한 줄, 도시별 고객 수, 2건 이상 HAVING, JOIN 합계), 657:7(COUNT 세 가지), 675(묶기 전후 거르기·월별 피벗·그룹별 최신 한 건·도메인별 인원),
#   752:3·6(주 단위·영업일 일매출), 509:8(ROUND·AVG), 706(조인 뒤 집계·GROUP_CONCAT), 722(소계), 964:2(날짜별 고유 방문자 합의 함정), 140·330(집계 개념 퀴즈), 1421(같은 회차 형제: 행 고르기·정렬).
# 겹치지 않게 고른 것: 1 그룹마다 SUM 과 MAX 를 함께(366 은 전체 한 줄 COUNT·SUM), 2 두 열로 묶기(기존은 한 열), 3 DATETIME 을 DATE() 로 잘라 날짜별로 묶기(752 는 주·영업일 경계의 함정),
#   4 묶은 결과를 건수로 정렬해 상위 3명(366:11 은 행 하나, 675:8 은 행 상위 동점), 5 WHERE 로 거른 뒤 묶어 COUNT 와 날짜 MIN(675:1 은 WHERE 대 HAVING 선택이 핵심).
# 채점: 세트 1421 과 같다. 학습자 SQL 을 SELECT 권한만 있는 계정으로 실행해 정답 쿼리와 비교하고, 새 행을 끼워 넣어 다시 비교한다. 표 체크섬은 /var/tmp/.lab_desk_sum.
DB = 'desk'
SETSQL = ("DROP DATABASE IF EXISTS desk; CREATE DATABASE desk CHARACTER SET utf8mb4; USE desk; "
 "DROP USER IF EXISTS 'chkro'@'localhost'; CREATE USER 'chkro'@'localhost'; GRANT SELECT ON desk.* TO 'chkro'@'localhost'; "
 "CREATE TABLE tickets (id INT PRIMARY KEY, team VARCHAR(10) NOT NULL, assignee VARCHAR(10) NOT NULL, priority VARCHAR(10) NOT NULL, "
 "status VARCHAR(10) NOT NULL, opened_at DATETIME NOT NULL, minutes_spent INT NOT NULL) ENGINE=InnoDB; "
 "CREATE TEMPORARY TABLE r AS SELECT seq AS id, FLOOR(RAND()*4) AS t, FLOOR(RAND()*6) AS a, FLOOR(RAND()*3) AS p, RAND() AS s, "
 "FLOOR(RAND()*7) AS d, FLOOR(RAND()*86400) AS sec, 5+FLOOR(RAND()*240) AS m FROM seq_1_to_60; "
 "INSERT INTO tickets SELECT id, ELT(t+1, 'infra', 'app', 'data', 'sec'), ELT(a+1, 'ari', 'bom', 'chan', 'dana', 'eun', 'jin'), "
 "ELT(p+1, 'low', 'normal', 'high'), IF(s < 0.35, 'open', 'closed'), TIMESTAMP('2026-12-01') + INTERVAL d DAY + INTERVAL sec SECOND, m FROM r; "
 # 정답이 비지 않게 몇 행은 정해 둔다(나머지는 무작위)
 "UPDATE tickets SET status = 'open' WHERE id IN (5, 40); UPDATE tickets SET status = 'closed' WHERE id IN (6, 41);")
def put(path, text): return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"
SETUP = (DBUP + "; " + put('/var/tmp/.lab_desk.sql', SETSQL) + "; mariadb < /var/tmp/.lab_desk.sql && "
         "mariadb -N desk -e 'CHECKSUM TABLE tickets' > /var/tmp/.lab_desk_sum; " + CLEAN)
RESET = "DELETE FROM tickets WHERE id>=9000;"
DATA_SAME = chk('티켓 표의 데이터가 처음 그대로다', "mariadb -N desk -e 'CHECKSUM TABLE tickets' | cmp -s - /var/tmp/.lab_desk_sum")

def same(label, qf, ref, extra=None, srt=False):
    """저장한 SQL(qf)의 결과가 정답 쿼리(ref)의 결과와 같은지. extra 가 있으면 새 행을 끼워 넣고 다시 비교한 뒤 되돌린다 (세트 657 과 같은 방식)."""
    pre = put('/tmp/chk_ref.sql', ref) + '; rm -f /tmp/chk_a.out /tmp/chk_b.out; '
    run = (f"mariadb -N {DB} < /tmp/chk_ref.sql > /tmp/chk_b.out; if grep -Eiq '^[[:space:]]*([\\][!.]|(system|source)([^a-z0-9_]|$))' {qf}; then : > /tmp/chk_a.out; "
           f"else mariadb --binary-mode -uchkro -N {DB} < {qf} > /tmp/chk_a.out 2>/dev/null; fi; ")
    if srt: run += "sort /tmp/chk_a.out -o /tmp/chk_a.out; sort /tmp/chk_b.out -o /tmp/chk_b.out; "
    cmpc = "[ -s /tmp/chk_b.out ] && cmp -s /tmp/chk_a.out /tmp/chk_b.out"
    if extra is None:
        return chk(label, pre + run + cmpc)
    return chk(label, pre + put('/tmp/chk_extra.sql', extra) + f"; mariadb {DB} < /tmp/chk_extra.sql; " + run + cmpc + f"; r=$?; mariadb {DB} -e '{RESET}'; [ $r = 0 ]")

def row(i, team, who, pr, st, at, m): return f"({i},'{team}','{who}','{pr}','{st}','{at}',{m})"

b = SetBuilder(1422, 'SQL 집계 기초 실습: 그룹마다 합계와 최댓값, 두 열로 묶기, 날짜별로 세기, 상위 3명, 거른 뒤 묶기',
               '상담 티켓 표(`desk.tickets`)로 팀장이 자주 묻는 숫자를 GROUP BY 로 직접 뽑아 봅니다. 팀마다 쓴 시간의 합계와 최댓값, 팀과 우선순위 두 열로 묶은 건수, 접수 시각을 날짜로 잘라 날짜별 건수, 해결 건수가 많은 담당자 3명, 아직 열린 티켓만 골라 팀별 건수와 가장 오래된 접수 시각까지 다룹니다. 티켓 데이터는 문제를 열 때마다 새로 만들어지고, 채점은 저장한 SQL 을 직접 실행해 정답과 비교합니다.',
               'linux-db', '데이터베이스', 30, 96, '📊',
               [{"title": "GROUP BY", "url": "https://mariadb.com/kb/en/group-by/"}, {"title": "집계 함수", "url": "https://mariadb.com/kb/en/aggregate-functions/"}, {"title": "DATE()", "url": "https://mariadb.com/kb/en/date-function/"}], 2)
b.use_case = '티켓·주문 표에서 "팀별 합계와 최대", "팀·우선순위별 건수", "날짜별 접수 수", "해결 많이 한 3명", "열린 건만 팀별로" 같은 요약 숫자를 GROUP BY 한 문장으로 뽑아 줄 수 있어요.'
COMMON = ('\n\n`desk` 데이터베이스의 `tickets` 표를 씁니다. 먼저 `mariadb desk -e "DESCRIBE tickets"` 와 `mariadb desk -e "SELECT * FROM tickets LIMIT 5"` 로 열과 값을 보세요. '
          '`status` 는 `open`(진행 중) 또는 `closed`(해결)이고, `minutes_spent` 는 그 티켓에 쓴 시간(분)입니다. 티켓 데이터는 문제를 열 때마다 새로 만들어집니다.\n\n'
          '쿼리를 파일로 저장하면 채점이 `mariadb -N desk < 파일` 로 직접 실행해 정답 쿼리의 결과와 비교합니다. '
          '먼저 `mariadb desk < 파일` 로 실행해 결과를 확인해 보세요. 결과 값을 손으로 적은 파일은 데이터가 바뀌면 틀립니다.')
# 1
REF1 = "SELECT team, SUM(minutes_spent), MAX(minutes_spent) FROM tickets GROUP BY team ORDER BY team"
b.nt('팀마다 쓴 시간: 합계와 가장 오래 걸린 한 건',
     '팀장 회의에서 팀별로 **티켓에 쓴 시간(`minutes_spent`)의 합계**와, **한 티켓에 가장 오래 쓴 시간**을 보고 싶어 합니다. 상태(`open`·`closed`)와 상관없이 모든 티켓을 셉니다.\n\n'
     '한 줄에 (팀, 시간 합계, 가장 큰 시간) 세 열이 나오게, 팀 이름 알파벳 순서로 뽑는 SQL 을 `/tmp/q1.sql` 에 저장하세요.' + COMMON,
     '팀마다 한 줄이 나오게 묶는 절이 필요합니다. 묶은 다음에는 SELECT 에 합계와 최댓값을 구하는 집계 함수를 함께 적을 수 있습니다.',
     "cat > /tmp/q1.sql <<'EOF'\nSELECT team, SUM(minutes_spent), MAX(minutes_spent) FROM tickets GROUP BY team ORDER BY team;\nEOF\nmariadb -N desk < /tmp/q1.sql\n\n"
     "# 집계 함수는 묶음마다 한 번씩 계산된다. GROUP BY 없이 쓰면 표 전체가 한 묶음이라 한 줄만 나온다",
     SETUP, [chk('SQL 파일이 있다', '[ -s /tmp/q1.sql ]'), DATA_SAME,
             same('실행 결과(순서까지)가 정답과 같다', '/tmp/q1.sql', REF1),
             same('새 티켓이 들어와도 같다', '/tmp/q1.sql', REF1,
                  extra="INSERT INTO tickets VALUES " + ','.join([row(9001, 'infra', 'ari', 'low', 'open', '2026-12-03 10:00:00', 999), row(9002, 'aaa', 'ari', 'low', 'closed', '2026-12-03 10:00:00', 7),
                                                                  row(9003, 'aaa', 'bom', 'low', 'closed', '2026-12-03 10:00:00', 8)]) + ";")])
# 2
REF2 = "SELECT team, priority, COUNT(*) FROM tickets GROUP BY team, priority ORDER BY team, priority"
b.nt('팀과 우선순위 두 열로 묶기',
     '팀마다 우선순위(`priority`: `low`·`normal`·`high`)별로 티켓이 몇 건인지 한 표로 보고 싶습니다. 팀 하나에 우선순위 세 가지가 있으니, **(팀, 우선순위) 조합마다** 한 줄이 나와야 합니다. 티켓이 없는 조합은 나오지 않아도 됩니다.\n\n'
     '한 줄에 (팀, 우선순위, 건수) 세 열을 뽑고, **팀 알파벳 순서**, 같은 팀 안에서는 **우선순위 글자의 알파벳 순서**로 정렬하는 SQL 을 `/tmp/q2.sql` 에 저장하세요.' + COMMON,
     '묶는 기준 열을 쉼표로 둘 적으면 두 값이 모두 같은 행끼리 한 묶음이 됩니다. 정렬도 기준을 쉼표로 이어 씁니다.',
     "cat > /tmp/q2.sql <<'EOF'\nSELECT team, priority, COUNT(*) FROM tickets GROUP BY team, priority ORDER BY team, priority;\nEOF\nmariadb -N desk < /tmp/q2.sql\n\n"
     "# GROUP BY team 만 쓰면 팀마다 한 줄이라 우선순위가 섞인다. 글자 순서라 high, low, normal 순으로 나온다",
     SETUP, [chk('SQL 파일이 있다', '[ -s /tmp/q2.sql ]'), DATA_SAME,
             same('실행 결과(순서까지)가 정답과 같다', '/tmp/q2.sql', REF2),
             same('새 티켓이 들어와도 같다', '/tmp/q2.sql', REF2,
                  extra="INSERT INTO tickets VALUES " + ','.join([row(9001, 'infra', 'ari', 'urgent', 'open', '2026-12-03 10:00:00', 9), row(9002, 'aaa', 'ari', 'low', 'closed', '2026-12-03 10:00:00', 7),
                                                                  row(9003, 'aaa', 'bom', 'high', 'closed', '2026-12-03 10:00:00', 8), row(9004, 'aaa', 'bom', 'high', 'open', '2026-12-03 10:00:00', 8)]) + ";")])
# 3
REF3 = "SELECT CAST(opened_at AS DATE), COUNT(*) FROM tickets GROUP BY CAST(opened_at AS DATE) ORDER BY 1"
b.nt('날짜별 접수 건수: 시각을 잘라 날짜로 묶기',
     '하루에 티켓이 몇 건씩 들어오는지 보려 합니다. 접수 시각(`opened_at`)은 `2026-12-03 14:22:09` 처럼 **초 단위까지** 들어 있어서, 이 열로 그냥 묶으면 거의 모든 티켓이 따로따로 한 줄이 됩니다.\n\n'
     '한 줄에 (날짜, 그날 접수된 건수) 두 열을 날짜 순서로 뽑는 SQL 을 `/tmp/q3.sql` 에 저장하세요. 날짜 열은 `2026-12-03` 모양이어야 합니다.' + COMMON,
     '날짜·시각 값에서 날짜 부분만 꺼내는 함수가 있습니다. 그 함수를 씌운 값으로 묶고, 같은 식으로 SELECT 에도 적으세요.',
     "cat > /tmp/q3.sql <<'EOF'\nSELECT DATE(opened_at) AS day, COUNT(*) FROM tickets GROUP BY DATE(opened_at) ORDER BY day;\nEOF\nmariadb -N desk < /tmp/q3.sql\n\n"
     "# GROUP BY opened_at 은 초까지 같은 행끼리만 묶는다. DATE() 가 시각을 떼어 낸 값이라 같은 날 접수된 티켓이 한 묶음이 된다",
     SETUP, [chk('SQL 파일이 있다', '[ -s /tmp/q3.sql ]'), DATA_SAME,
             same('실행 결과(순서까지)가 정답과 같다', '/tmp/q3.sql', REF3),
             same('새 티켓이 들어와도 같다', '/tmp/q3.sql', REF3,
                  extra="INSERT INTO tickets VALUES " + ','.join([row(9001, 'infra', 'ari', 'low', 'open', '2026-12-03 23:59:59', 9), row(9002, 'app', 'ari', 'low', 'closed', '2026-12-04 00:00:00', 7),
                                                                  row(9003, 'app', 'bom', 'high', 'closed', '2026-11-20 09:00:00', 8), row(9004, 'app', 'bom', 'high', 'open', '2026-11-20 18:30:00', 8)]) + ";")])
# 4
REF4 = "SELECT assignee, COUNT(*) FROM tickets WHERE status='closed' GROUP BY assignee ORDER BY COUNT(*) DESC, assignee DESC LIMIT 3"
b.nt('해결 건수 상위 3명: 묶은 결과를 건수로 정렬',
     '이번 주 칭찬 카드를 줄 담당자를 고르려 합니다. **해결된(`closed`) 티켓**만 세어, 담당자(`assignee`)별 해결 건수가 **많은 3명**을 뽑아야 합니다. 건수가 같으면 **담당자 이름의 알파벳 역순**(z 쪽이 먼저)으로 앞에 둡니다.\n\n'
     '한 줄에 (담당자, 해결 건수) 두 열, 위의 3줄만 나오는 SQL 을 `/tmp/q4.sql` 에 저장하세요. (순서까지 맞아야 함)' + COMMON,
     '먼저 해결된 티켓만 남기고, 담당자별로 묶어 센 다음, 그 건수로 큰 순서대로 정렬합니다. ORDER BY 에는 집계 함수나 그 결과 열의 별명을 쓸 수 있습니다.',
     "cat > /tmp/q4.sql <<'EOF'\nSELECT assignee, COUNT(*) AS solved FROM tickets WHERE status = 'closed' GROUP BY assignee ORDER BY solved DESC, assignee DESC LIMIT 3;\nEOF\nmariadb -N desk < /tmp/q4.sql\n\n"
     "# WHERE 는 묶기 전에 행을 거르고, ORDER BY·LIMIT 은 묶은 결과(담당자마다 한 줄)에 적용된다. 건수가 같으면 assignee DESC 로 이름 역순, 이 기준을 빼면 동점끼리의 순서는 정해지지 않는다",
     SETUP, [chk('SQL 파일이 있다', '[ -s /tmp/q4.sql ]'), DATA_SAME,
             same('실행 결과(순서까지)가 정답과 같다', '/tmp/q4.sql', REF4),
             same('새 티켓이 들어와도 같다', '/tmp/q4.sql', REF4,
                  extra="INSERT INTO tickets SELECT 9000+seq, 'app', 'zed', 'low', IF(seq<=8, 'closed', 'open'), '2026-12-03 10:00:00', 10 FROM seq_1_to_70; "
                        "INSERT INTO tickets SELECT 9100+seq, 'app', 'abe', 'low', 'open', '2026-12-03 10:00:00', 10 FROM seq_1_to_30; "
                        # 넷이 같은 건수로 1위를 다투게 한다(동점 기준 확인). 동점 기준이 없으면 MariaDB 가 내놓는 동점 순서는 실행마다 달랐다
                        + ' '.join(f"INSERT INTO tickets SELECT {9200 + k * 100}+seq, 'app', '{w}', 'low', 'closed', '2026-12-03 10:00:00', 10 FROM seq_1_to_50;" for k, w in enumerate(['kay', 'mo', 'pia', 'rex'])))])
# 5
REF5 = "SELECT team, COUNT(*), MIN(opened_at) FROM tickets WHERE status='open' GROUP BY team ORDER BY team"
b.nt('열린 티켓만 팀별로: 건수와 가장 오래된 접수 시각',
     '아침 점검에서 **아직 해결되지 않은(`open`) 티켓**만 보려 합니다. 팀마다 열린 티켓이 몇 건인지, 그리고 그중 **가장 먼저 접수된 티켓의 접수 시각**이 언제인지 알아야 오래 방치된 팀을 찾을 수 있습니다.\n\n'
     '한 줄에 (팀, 열린 티켓 수, 가장 이른 접수 시각) 세 열을 팀 알파벳 순서로 뽑는 SQL 을 `/tmp/q5.sql` 에 저장하세요. 열린 티켓이 없는 팀은 나오지 않아도 됩니다.' + COMMON,
     '행을 거르는 조건은 묶기 전에 적습니다. 가장 작은 값을 구하는 집계 함수는 숫자뿐 아니라 날짜·시각에도 쓸 수 있고, 시각은 이를수록 작습니다.',
     "cat > /tmp/q5.sql <<'EOF'\nSELECT team, COUNT(*), MIN(opened_at) FROM tickets WHERE status = 'open' GROUP BY team ORDER BY team;\nEOF\nmariadb -N desk < /tmp/q5.sql\n\n"
     "# MAX(opened_at) 은 가장 최근 접수다. WHERE 를 빼면 해결된 티켓까지 세어 건수도, 가장 이른 시각도 달라진다",
     SETUP, [chk('SQL 파일이 있다', '[ -s /tmp/q5.sql ]'), DATA_SAME,
             same('실행 결과(순서까지)가 정답과 같다', '/tmp/q5.sql', REF5),
             same('새 티켓이 들어와도 같다', '/tmp/q5.sql', REF5,
                  extra="INSERT INTO tickets VALUES " + ','.join([row(9001, 'infra', 'ari', 'low', 'open', '2026-11-01 08:00:00', 9), row(9002, 'app', 'ari', 'low', 'closed', '2026-10-01 00:00:00', 7),
                                                                  row(9003, 'aaa', 'bom', 'high', 'open', '2026-12-05 09:00:00', 8), row(9004, 'bbb', 'bom', 'high', 'closed', '2026-12-05 09:00:00', 8)]) + ";")])

if __name__ == '__main__':
    preview(b)
