import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 732: SQL 데이터 바꾸기 실습 3 (단원 45 "SQL 3 · 데이터 바꾸기" 의 네 번째 실습 짝). 앞선 짝은 set367, set561(일부), set687, set717.
# 비교한 세트(데이터베이스 분야 터미널·퀴즈 전체 + 형제 세트 set64x~set727 제목과 퀴즈):
#  - 367(손연습), 687(UPDATE ... JOIN 스테이징 가격, 서브쿼리 DELETE, 최근 5건 남기기, UPDATE ... ORDER BY LIMIT 큐, 카운터 누적 업서트, INSERT IGNORE, --safe-updates, RETURNING)
#  - 717(열 모양이 다른 보관 표로 옮기기, LAST_INSERT_ID, 두 열 맞바꾸기, UNIQUE 순번 밀기, 최신값만 남기는 업서트, 키 없는 표에 없는 것만 넣기,
#        UPDATE IGNORE 로 계정 합치기, 재귀 CTE 로 빠진 날짜 채우기 / 퀴즈: 다중 행 INSERT 의 LAST_INSERT_ID, ROW_COUNT 빈칸, NOT NULL 열 추가 순서)
#  - 561(오래된 행 배치 삭제), 637(원자적 갱신, FOR UPDATE, 중복 주문 정리+UNIQUE), 638(SKIP LOCKED), 159/333(개념 퀴즈), 502/557/558(트랜잭션·격리·락),
#    372/509/522(CASE 는 SELECT 로만), 374/523(RANK 등 윈도 함수는 SELECT 로만), 657/675/706/722(조회 쿼리), 727(MyISAM -> InnoDB 순서)
# 이 세트의 새 각도(모두 SQL 파일 하나로 푸는 데이터 변경이며, 문장 안의 평가 규칙과 '조회에서 배운 도구를 UPDATE/INSERT/DELETE 에 쓰기'에 초점):
#  1 CASE 한 문장으로 등급별 다른 비율 올리기: ELSE 를 빠뜨리면 나머지 행이 NULL 이 되는 함정, 반올림, NULL 금액·비활성 행 제외 (CASE 는 SELECT 로만 있었다)
#  2 부모 표의 집계 열(댓글 수·마지막 댓글 시각) 다시 계산: 자식이 하나도 없는 행도 0/NULL 로 되돌리기 (717-2 는 새 주문 한 건의 합계)
#  3 기기별 최근 2건만 남기고 지우기: 윈도 함수(ROW_NUMBER)를 파생 표로 감싸 DELETE (687 은 전체 최근 5건, 동점·id 순서 불일치)
#  4 리그별 순위 열 채우기: 윈도 함수 RANK 결과를 UPDATE 로 저장, 점수 없는 선수는 순위 비우기 (374/523 은 조회만)
#  5 가로로 늘어선 점수 열을 세로 표로 옮기기: SELECT ... UNION ALL 을 INSERT 에 연결, 0점과 NULL(미응시)의 구분 (717 은 같은 모양 표로 옮기기)
#  6 코드 값 정리: 공백·대소문자·빈 문자열을 고치되 실제로 바뀐 행만 rev 올리기 (PAD SPACE·대소문자 무시 비교는 <> 로 차이를 못 잡는다)
#  7 월별 일련번호 이어서 발급: INSERT ... SELECT 에 ROW_NUMBER 와 기존 최대 번호를 더하기 (UNIQUE 충돌 없이, 달마다 이어 붙이기)
#  8 허용 목록 동기화: 원본에 없어진 행만 지우고 새 행은 넣되 수동 등록 행은 건드리지 않기, 원본 목록의 중복 때문에 생기는 1062 (717-6 은 넣기만, 637 은 UNIQUE 걸기)
# 객관식(ON DUPLICATE KEY UPDATE 가 돌려주는 영향 행 수), 빈칸(0 아래로 내려가지 않게 빼기), 순서(FK 가 걸린 탈퇴 회원 데이터 지우기)
# 채점은 717 과 같은 방식: SQL 을 /tmp/qN.sql 로 저장 -> DML 전용 계정(chkdml, --binary-mode, 실행 시간 상한 5초, timeout)으로 '처음 데이터'와 '다른 데이터'에서 각각 실행해
#  정답 SQL 을 실행한 결과 표 상태와 비교. 비교 전에 chkdml 접속을 모두 끊고, \! \. 클라이언트 명령은 막으며, 정답·임시 파일은 모든 경로에서 지운다.

def put(path, text): return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"
def esc(v): return 'NULL' if v is None else (str(v) if isinstance(v, int) else "'" + v + "'")
def rows(t, data, cols=''): return f"INSERT INTO {t} {cols} VALUES " + ','.join('(' + ','.join(esc(v) for v in r) + ')' for r in data) + ';'
HEAD = ("CREATE USER IF NOT EXISTS 'chkdml'@'localhost'; GRANT SELECT,INSERT,UPDATE,DELETE,CREATE TEMPORARY TABLES ON shop.* TO 'chkdml'@'localhost'; "
        "GRANT USAGE ON *.* TO 'chkdml'@'localhost' WITH MAX_STATEMENT_TIME 5; "
        "DROP DATABASE IF EXISTS shop; CREATE DATABASE shop CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci; USE shop; ")
TABLES = "SELECT table_name FROM information_schema.tables WHERE table_schema='shop' ORDER BY 1; "
GUARD = r'^[[:space:]]*\\[!.]'
KILL = "for i in $(mariadb -N -e \"SELECT id FROM information_schema.processlist WHERE user='chkdml'\"); do mariadb -e \"KILL $i\" >/dev/null 2>&1; done; "

def grade(qf, inits, ref, dump):
    pre = f"if grep -Eiq '{GUARD}' {qf}; then rm -f /tmp/.c_*; exit 1; fi; " + put('/tmp/.c_ref.sql', ref) + '; ' + put('/tmp/.c_dump.sql', TABLES + dump) + '; '
    body = ''
    for init in inits:
        body += put('/tmp/.c_init.sql', HEAD + init) + '; '
        body += "mariadb < /tmp/.c_init.sql && mariadb -N shop < /tmp/.c_dump.sql > /tmp/.c_i.out; mariadb -N shop < /tmp/.c_ref.sql > /tmp/.c_b.out 2>/dev/null; mariadb -N shop < /tmp/.c_dump.sql >> /tmp/.c_b.out; "
        body += "mariadb < /tmp/.c_init.sql; "
        body += f"timeout 6 mariadb --binary-mode -uchkdml -N shop < {qf} > /dev/null 2>&1; " + KILL
        body += ": > /tmp/.c_a.out; mariadb -N shop < /tmp/.c_dump.sql >> /tmp/.c_a.out; "
    return pre, body
def check(label, qf, k, inits, ref, dump):
    pre, body = grade(qf, [inits[k]], ref, dump)
    restore = KILL + put('/tmp/.c_init.sql', HEAD + inits[0]) + '; mariadb < /tmp/.c_init.sql; '
    return chk(label, pre + body + '[ -s /tmp/.c_b.out ] && ! cmp -s /tmp/.c_i.out /tmp/.c_b.out && cmp -s /tmp/.c_a.out /tmp/.c_b.out; r=$?; ' + restore + 'rm -f /tmp/.c_*; [ $r = 0 ]')
def states(qf, inits, ref, dump, labels):
    return [check(labels[k], qf, k, inits, ref, dump) for k in range(len(inits))]
def setup(init): return DBUP + "; " + put('/tmp/.s_init.sql', HEAD + init) + "; mariadb < /tmp/.s_init.sql; rm -f /tmp/.s_init.sql; " + CLEAN
L2 = ['지금 데이터에서 결과 표가 정답과 같다', '다른 데이터로 바꿔도 결과 표가 정답과 같다']
def present(n): return chk('SQL 파일이 있다', f'[ -s /tmp/q{n}.sql ]')

b = SetBuilder(732, 'SQL 데이터 바꾸기 실습 3: CASE 로 올리기, 집계 열 다시 계산, 그룹별 N건 남기기, 순위 열 채우기, 가로를 세로로, 값 정리, 번호 이어 발급, 목록 동기화',
               '조회에서 배운 도구를 데이터를 바꾸는 SQL 에 직접 씁니다. CASE 한 문장으로 등급별 다른 비율 올리기, 자식이 없는 행까지 집계 열 다시 계산하기, 기기별 최근 2건만 남기고 지우기, 윈도 함수로 순위 열 채우기, 가로로 늘어선 점수를 세로 표로 옮기기, 실제로 바뀐 행만 표시하며 코드 값 정리하기, 이미 발급된 번호 뒤로 일련번호 이어 붙이기, 수동 등록 행은 두고 허용 목록 동기화하기를 다룹니다. SQL 을 파일로 저장하면 채점이 처음 데이터와 다른 데이터에서 각각 실행해 정답과 결과 표를 비교합니다.',
               'linux-db', '데이터베이스', 45, 90, '🛠️',
               [{"title": "UPDATE", "url": "https://mariadb.com/kb/en/update/"}, {"title": "INSERT ... SELECT", "url": "https://mariadb.com/kb/en/insert-select/"}, {"title": "DELETE", "url": "https://mariadb.com/kb/en/delete/"}, {"title": "Window Functions", "url": "https://mariadb.com/kb/en/window-functions/"}], 732)
COMMON = '\n\n`shop` 데이터베이스에서 작업합니다. SQL 을 파일로 저장하면 채점이 **표를 처음 상태로 되돌린 뒤** 그 파일을 변경 권한만 가진 계정으로 실행해, 정답 SQL 을 실행한 결과 표와 비교합니다. 연습하다 데이터가 바뀌어도 걱정하지 마세요. 값을 손으로 적은 SQL 은 데이터가 달라지면 틀립니다.'

# ---- 1 CASE raise
def I1(data): return "CREATE TABLE employees (id INT PRIMARY KEY, name VARCHAR(12) NOT NULL, level TINYINT NOT NULL, salary INT NULL, active TINYINT NOT NULL) ENGINE=InnoDB; " + rows('employees', data)
I1s = [I1([(1,'kim',1,3150000,1),(2,'lee',2,4150000,1),(3,'park',3,5250000,1),(4,'choi',4,6350000,1),(5,'han',1,None,1),(6,'yoon',2,3850000,0),(7,'seo',0,2750000,1),(8,'oh',3,4455000,1),(9,'jang',1,2999000,1),(10,'shin',5,7050000,1)]),
       I1([(21,'a',3,3333000,1),(22,'b',1,4010000,0),(23,'c',1,4415000,1),(24,'d',2,None,1),(25,'e',4,5500000,1),(26,'f',2,2625000,1),(27,'g',1,3775000,1)])]
R1 = "UPDATE employees SET salary = CASE WHEN level = 1 THEN ROUND(salary * 1.05, -3) WHEN level IN (2, 3) THEN ROUND(salary * 1.03, -3) ELSE salary END WHERE active = 1 AND salary IS NOT NULL;"
D1 = "SELECT id, name, level, active, IFNULL(salary,'~') FROM employees ORDER BY id;"
b.nt('등급별로 다른 비율로 연봉 올리기: CASE 한 문장',
     '`employees` 의 연봉(`salary`)을 한 번에 올립니다. **재직 중인(`active` 가 1) 직원**만 대상이고, 등급(`level`)에 따라 비율이 다릅니다.\n\n- 등급 1: 5% 인상\n- 등급 2 와 3: 3% 인상\n- 그 밖의 등급(0 이하 또는 4 이상): 그대로\n\n올린 금액은 **천 원 단위로 반올림**해 저장합니다. 연봉이 비어 있는(NULL) 직원과 재직 중이 아닌 직원은 값을 건드리지 않습니다. 등급이 몇 개인지 알려 주는 표는 없으니 위 규칙대로 한 문장으로 써서 `/tmp/q1.sql` 에 저장하세요.' + COMMON,
     '조건에 따라 값을 고르는 식(CASE)과 반올림 함수(ROUND)를 살펴보세요. ROUND 의 두 번째 인자에 음수를 주면 어떻게 되는지 SELECT 로 먼저 실험하고, 어느 등급에도 안 걸리는 행이 CASE 를 거치면 어떤 값이 되는지도 읽어 보세요.',
     "cat > /tmp/q1.sql <<'EOF'\nUPDATE employees\nSET salary = CASE\n  WHEN level = 1 THEN ROUND(salary * 1.05, -3)\n  WHEN level IN (2, 3) THEN ROUND(salary * 1.03, -3)\n  ELSE salary\nEND\nWHERE active = 1 AND salary IS NOT NULL;\nEOF\nmariadb shop < /tmp/q1.sql\nmariadb shop -e 'SELECT * FROM employees'\n\n# CASE 에 ELSE 가 없으면 어느 WHEN 에도 안 걸린 행의 값이 NULL 이 된다. WHERE 로 대상을 좁혔어도 CASE 가 적용되는 행 안에서는 모든 경우를 다뤄야 한다. 정수 열에 소수를 넣으면 반올림되지만 천 원 단위는 ROUND(값, -3) 으로 명시해야 한다",
     setup(I1s[0]), [present(1)] + states('/tmp/q1.sql', I1s, R1, D1, L2))

# ---- 2 recompute counts
def I2(posts, comments):
    return ("CREATE TABLE posts (id INT PRIMARY KEY, title VARCHAR(20) NOT NULL, comment_count INT NOT NULL DEFAULT 0, last_comment_at DATETIME NULL) ENGINE=InnoDB; "
            "CREATE TABLE comments (id INT AUTO_INCREMENT PRIMARY KEY, post_id INT NOT NULL, created_at DATETIME NOT NULL, hidden TINYINT NOT NULL DEFAULT 0) ENGINE=InnoDB; "
            + rows('posts', posts) + rows('comments', comments, '(post_id, created_at, hidden)'))
I2s = [I2([(1,'welcome',9,'2026-01-01 00:00:00'),(2,'faq',2,'2026-10-02 10:00:00'),(3,'notice',5,'2026-10-03 10:00:00'),(4,'event',0,None),(5,'draft',3,'2026-10-05 10:00:00'),(6,'poll',1,'2026-10-06 10:00:00')],
          [(1,'2026-11-01 09:00:00',0),(1,'2026-11-03 09:00:00',0),(1,'2026-11-05 09:00:00',1),(2,'2026-11-02 09:00:00',1),(2,'2026-11-04 09:00:00',1),(4,'2026-11-06 09:00:00',0),(4,'2026-11-07 09:00:00',0),(4,'2026-11-08 09:00:00',0),(6,'2026-11-09 09:00:00',0),(99,'2026-11-09 10:00:00',0)]),
       I2([(31,'a',4,'2026-11-01 00:00:00'),(32,'b',0,None),(33,'c',7,'2026-11-02 00:00:00'),(34,'d',1,'2026-11-03 00:00:00')],
          [(32,'2026-11-10 08:00:00',0),(32,'2026-11-11 08:00:00',0),(33,'2026-11-12 08:00:00',1),(34,'2026-11-13 08:00:00',0),(34,'2026-11-14 08:00:00',0),(34,'2026-11-15 08:00:00',0),(34,'2026-11-16 08:00:00',1)])]
R2 = ("UPDATE posts p SET comment_count = (SELECT COUNT(*) FROM comments c WHERE c.post_id = p.id AND c.hidden = 0), "
      "last_comment_at = (SELECT MAX(c.created_at) FROM comments c WHERE c.post_id = p.id AND c.hidden = 0);")
D2 = "SELECT id, comment_count, IFNULL(last_comment_at,'~') FROM posts ORDER BY id; SELECT COUNT(*) FROM comments;"
b.nt('게시글의 댓글 수와 마지막 댓글 시각 다시 계산하기: 댓글이 없는 글까지',
     '게시글 표 `posts` 에는 화면 속도를 위해 `comment_count`(댓글 수)와 `last_comment_at`(마지막 댓글 시각)이 **미리 계산해 저장**돼 있는데, 장애로 값이 어긋났습니다. 모든 게시글의 두 값을 `comments` 표에서 다시 계산해 맞추세요.\n\n- 세는 대상은 `hidden` 이 0 인 댓글뿐입니다.\n- 보이는 댓글이 하나도 없는 글은 `comment_count` 가 0, `last_comment_at` 이 NULL 이어야 합니다. (지금 저장된 값이 틀려 있을 수 있습니다.)\n- `comments` 는 고치지 않습니다.\n\n`/tmp/q2.sql` 에 저장하세요.' + COMMON,
     '게시글마다 값을 구하는 방법이 몇 가지 있습니다. 어떤 방법이든 마지막에 "댓글이 없는 글"의 두 열이 어떻게 되는지를 SELECT 로 먼저 눈으로 확인하세요.',
     "cat > /tmp/q2.sql <<'EOF'\nUPDATE posts p\nSET comment_count = (SELECT COUNT(*) FROM comments c WHERE c.post_id = p.id AND c.hidden = 0),\n    last_comment_at = (SELECT MAX(c.created_at) FROM comments c WHERE c.post_id = p.id AND c.hidden = 0);\nEOF\nmariadb shop < /tmp/q2.sql\nmariadb shop -e 'SELECT * FROM posts'\n\n# 상관 서브쿼리는 행마다 값을 만들므로 댓글이 없는 글도 COUNT 0, MAX NULL 이 된다. UPDATE ... JOIN (SELECT post_id, COUNT(*) ... GROUP BY) 로 하면 댓글 없는 글은 JOIN 에서 빠져 옛 값이 그대로 남는다(LEFT JOIN + COALESCE 로 막을 수 있다)",
     setup(I2s[0]), [present(2)] + states('/tmp/q2.sql', I2s, R2, D2, L2))

# ---- 3 keep latest 2 per device
def I3(data): return "CREATE TABLE device_logs (id INT PRIMARY KEY, device VARCHAR(10) NOT NULL, logged_at DATETIME NOT NULL, seq INT NOT NULL, msg VARCHAR(10)) ENGINE=InnoDB; " + rows('device_logs', data)
I3s = [I3([(1,'sw1','2026-11-10 10:00:00',11,'a'),(2,'sw1','2026-11-12 10:00:00',12,'b'),(3,'sw1','2026-11-11 10:00:00',13,'c'),(4,'sw1','2026-11-11 10:00:00',14,'d'),(5,'sw1','2026-11-09 10:00:00',15,'e'),
           (6,'sw2','2026-11-01 10:00:00',21,'f'),(7,'sw2','2026-11-02 10:00:00',22,'g'),(8,'rt1','2026-11-05 10:00:00',31,'h'),(9,'rt1','2026-11-03 10:00:00',32,'i'),(10,'rt1','2026-11-04 10:00:00',34,'j'),(11,'rt1','2026-11-04 10:00:00',33,'k'),(12,'fw1','2026-10-30 10:00:00',41,'l')]),
       I3([(41,'x','2026-11-20 00:00:00',51,'a'),(40,'x','2026-11-19 00:00:00',52,'b'),(39,'x','2026-11-21 00:00:00',53,'c'),(38,'y','2026-11-01 00:00:00',61,'d'),(37,'y','2026-11-01 00:00:00',62,'e'),(36,'y','2026-11-01 00:00:00',63,'f'),(35,'y','2026-10-01 00:00:00',64,'g'),
           (34,'z','2026-11-22 00:00:00',71,'h'),(30,'w','2026-11-02 00:00:00',81,'i'),(31,'w','2026-11-02 00:00:00',82,'j'),(32,'w','2026-11-02 00:00:00',83,'k'),(33,'w','2026-11-01 00:00:00',84,'l')])]
R3 = "DELETE FROM device_logs WHERE id IN (SELECT id FROM (SELECT id, ROW_NUMBER() OVER (PARTITION BY device ORDER BY logged_at DESC, seq DESC) AS rn FROM device_logs) t WHERE rn > 2);"
D3 = "SELECT id, device, logged_at, seq, msg FROM device_logs ORDER BY id;"
b.nt('장비마다 최근 로그 2건만 남기고 지우기',
     '`device_logs` 에 장비(`device`)별 상태 로그가 쌓입니다. **장비마다 가장 최근 2건만 남기고** 나머지를 지우려 합니다. 최근 순서는 `logged_at` 이 늦은 쪽이 앞이고, 시각이 같으면 `seq`(장비가 붙인 일련번호)가 큰 쪽이 더 최근입니다. (`id` 순서는 최근 순서와 아무 관계가 없습니다.) 로그가 2건 이하인 장비는 그대로 둡니다.\n\n장비 이름이나 개수를 SQL 에 적지 말고 `/tmp/q3.sql` 에 저장하세요.' + COMMON,
     '"전체에서 몇 건"이 아니라 "묶음마다 몇 번째"를 알아야 합니다. 먼저 SELECT 로 행마다 묶음 안의 순번을 붙여 보세요. 그 결과를 지우기에 연결할 때 같은 표를 지우면서 읽는 문제가 생기면 오류 메시지를 읽고 해결하세요.',
     "cat > /tmp/q3.sql <<'EOF'\nDELETE FROM device_logs\nWHERE id IN (\n  SELECT id FROM (\n    SELECT id, ROW_NUMBER() OVER (PARTITION BY device ORDER BY logged_at DESC, seq DESC) AS rn\n    FROM device_logs\n  ) t WHERE rn > 2\n);\nEOF\nmariadb shop < /tmp/q3.sql\nmariadb shop -e 'SELECT * FROM device_logs ORDER BY device, logged_at DESC, seq DESC'\n\n# 윈도 함수는 WHERE 에 직접 쓸 수 없어 파생 표로 감싼 뒤 rn 으로 거른다. 정렬에 seq 를 보조 기준으로 넣지 않으면 시각이 같은 행 중 무엇을 지울지가 매번 달라질 수 있다",
     setup(I3s[0]), [present(3)] + states('/tmp/q3.sql', I3s, R3, D3, L2))

# ---- 4 rank column
def I4(data): return "CREATE TABLE players (id INT PRIMARY KEY, league VARCHAR(10) NOT NULL, name VARCHAR(10) NOT NULL, score INT NULL, rank_no INT NULL) ENGINE=InnoDB; " + rows('players', data, '(id, league, name, score, rank_no)')
I4s = [I4([(1,'gold','ann',90,7),(2,'gold','bob',85,7),(3,'gold','cat',90,7),(4,'gold','dan',None,3),(5,'gold','eve',70,None),(6,'silver','fay',60,1),(7,'silver','gus',60,1),(8,'silver','hal',60,1),(9,'silver','ian',55,9),(10,'bronze','jun',None,None),(11,'bronze','kay',10,4)]),
       I4([(21,'blue','a',5,None),(22,'blue','b',8,2),(23,'blue','c',8,2),(24,'blue','d',8,2),(25,'blue','e',1,2),(26,'red','f',100,None),(27,'red','g',None,5),(28,'red','h',99,5)])]
R4 = "UPDATE players p LEFT JOIN (SELECT id, RANK() OVER (PARTITION BY league ORDER BY score DESC) AS r FROM players WHERE score IS NOT NULL) x ON x.id = p.id SET p.rank_no = x.r;"
D4 = "SELECT id, league, IFNULL(score,'~'), IFNULL(rank_no,'~') FROM players ORDER BY id;"
b.nt('리그별 순위를 열에 저장하기: 동점은 같은 순위',
     '`players` 의 `rank_no` 열에 **리그(`league`)별 순위**를 저장하려 합니다. 점수(`score`)가 높을수록 1위이고, **동점은 같은 순위**를 주며 그 다음 순위는 동점자 수만큼 건너뜁니다. (예: 90, 90, 85 점이면 1, 1, 3.) 점수가 비어 있는(NULL) 선수는 순위가 없는 것이므로 `rank_no` 를 **비웁니다(NULL)**. 지금 열에 들어 있는 값은 오래돼 틀려 있습니다.\n\n모든 행의 `rank_no` 가 위 규칙대로 되도록 `/tmp/q4.sql` 에 저장하세요.' + COMMON,
     '순위를 조회로 구하는 방법은 이미 배웠습니다. 그 결과를 표의 열에 저장하려면 결과 표와 원래 표를 행마다 이어야 합니다. 점수가 없는 선수의 옛 순위가 어떻게 되는지 마지막에 SELECT 로 확인하세요.',
     "cat > /tmp/q4.sql <<'EOF'\nUPDATE players p\nLEFT JOIN (\n  SELECT id, RANK() OVER (PARTITION BY league ORDER BY score DESC) AS r\n  FROM players WHERE score IS NOT NULL\n) x ON x.id = p.id\nSET p.rank_no = x.r;\nEOF\nmariadb shop < /tmp/q4.sql\nmariadb shop -e 'SELECT * FROM players ORDER BY league, rank_no'\n\n# JOIN 이 아니라 LEFT JOIN 이어야 점수 없는 선수도 대상에 들어가 rank_no 가 NULL 로 지워진다. 윈도 함수 대신 SET rank_no = 1 + (SELECT COUNT(*) FROM players o WHERE o.league = p.league AND o.score > p.score) 로 구해도 되지만 NULL 점수 행은 따로 WHERE/CASE 로 처리해야 한다",
     setup(I4s[0]), [present(4)] + states('/tmp/q4.sql', I4s, R4, D4, L2))

# ---- 5 wide -> long
def I5(wide): return ("CREATE TABLE quiz_wide (student_id INT PRIMARY KEY, name VARCHAR(10) NOT NULL, q1 INT NULL, q2 INT NULL, q3 INT NULL) ENGINE=InnoDB; "
                      "CREATE TABLE quiz_long (student_id INT NOT NULL, q_no TINYINT NOT NULL, score INT NOT NULL, PRIMARY KEY (student_id, q_no)) ENGINE=InnoDB; " + rows('quiz_wide', wide))
I5s = [I5([(1,'kim',10,0,7),(2,'lee',None,5,None),(3,'park',0,0,0),(4,'choi',None,None,None),(5,'han',8,None,9),(6,'yoon',3,6,None)]),
       I5([(11,'a',None,2,4),(12,'b',9,None,None),(13,'c',0,None,0),(14,'d',1,1,1)])]
R5 = ("INSERT INTO quiz_long (student_id, q_no, score) SELECT student_id, 1, q1 FROM quiz_wide WHERE q1 IS NOT NULL UNION ALL SELECT student_id, 2, q2 FROM quiz_wide WHERE q2 IS NOT NULL "
      "UNION ALL SELECT student_id, 3, q3 FROM quiz_wide WHERE q3 IS NOT NULL;")
D5 = "SELECT student_id, q_no, score FROM quiz_long ORDER BY 1, 2; SELECT COUNT(*) FROM quiz_wide;"
b.nt('가로로 늘어선 점수를 세로 표로 옮기기: 응시하지 않은 칸은 건너뛰기',
     '퀴즈 점수가 `quiz_wide` 에 학생 한 행, 문제 한 열(`q1`, `q2`, `q3`)로 들어 있습니다. 새 표 `quiz_long`(`student_id`, `q_no`, `score`)은 **점수 하나가 한 행**입니다. 예를 들어 학생 7 의 `q2` 점수가 4 면 (7, 2, 4) 한 행입니다.\n\n- `quiz_long` 은 지금 비어 있습니다. 모든 학생의 모든 점수를 옮기세요.\n- **응시하지 않은 칸(NULL)은 행으로 만들지 않습니다.** 0점은 응시한 점수이므로 옮깁니다.\n- `quiz_wide` 는 고치지 않습니다.\n\n`/tmp/q5.sql` 에 저장하세요.' + COMMON,
     '문제 번호마다 한 번씩 조회한 결과를 아래로 이어 붙이는 방법이 있습니다. 합친 조회가 몇 행을 내는지 INSERT 전에 SELECT 로 세어 보세요. 0 과 NULL 이 조건에서 어떻게 다루어지는지도 확인하세요.',
     "cat > /tmp/q5.sql <<'EOF'\nINSERT INTO quiz_long (student_id, q_no, score)\nSELECT student_id, 1, q1 FROM quiz_wide WHERE q1 IS NOT NULL\nUNION ALL\nSELECT student_id, 2, q2 FROM quiz_wide WHERE q2 IS NOT NULL\nUNION ALL\nSELECT student_id, 3, q3 FROM quiz_wide WHERE q3 IS NOT NULL;\nEOF\nmariadb shop < /tmp/q5.sql\nmariadb shop -e 'SELECT * FROM quiz_long ORDER BY 1, 2'\n\n# INSERT 하나에 SELECT ... UNION ALL ... 을 붙이면 된다(UNION 이 아니라 UNION ALL: 같은 점수끼리 합쳐지면 안 된다). WHERE q1 처럼 값을 그대로 조건에 쓰면 0점이 빠지고, WHERE q1 > 0 도 같다. NULL 만 거르려면 IS NOT NULL",
     setup(I5s[0]), [present(5)] + states('/tmp/q5.sql', I5s, R5, D5, L2))

# ---- 6 normalize codes, rev only where changed
def I6(data): return "CREATE TABLE parts (id INT PRIMARY KEY, code VARCHAR(20) NULL, rev INT NOT NULL DEFAULT 0) ENGINE=InnoDB; " + rows('parts', data)
I6s = [I6([(1,'AB-100',0),(2,' ab-101',2),(3,'ab-102',0),(4,'AB_103 ',1),(5,'',0),(6,None,3),(7,'   ',0),(8,'Cd-200 ',0),(9,'CD-201',5),(10,'cd_202',0),(11,'AB-104  ',0)]),
       I6([(31,'x-1',0),(32,'X-2',0),(33,'x_3',0),(34,' X-4 ',0),(35,'',1),(36,'X-5 ',0),(37,None,0)])]
NEW6 = "NULLIF(UPPER(TRIM(REPLACE(code, '_', '-'))), '')"
R6 = f"UPDATE parts SET code = {NEW6}, rev = rev + 1 WHERE NOT (BINARY code <=> BINARY {NEW6});"
D6 = "SELECT id, IFNULL(code,'~'), rev FROM parts ORDER BY id;"
b.nt('부품 코드 정리하기: 앞뒤 공백, 소문자, 밑줄, 빈 값 (바뀐 행만 rev 올리기)',
     '`parts` 의 `code` 열에 사람이 손으로 넣은 값이 섞여 있습니다. 다음 규칙으로 **모든 코드를 정리**하세요.\n\n- 앞뒤 공백을 없앱니다.\n- 모두 대문자로 바꿉니다.\n- 밑줄(`_`)은 하이픈(`-`)으로 바꿉니다.\n- 정리하고 나서 **빈 문자열이 되는 값은 NULL** 로 바꿉니다.\n- 원래 NULL 인 값은 그대로 NULL 입니다.\n\n그리고 `rev`(수정 횟수)는 **코드가 실제로 달라진 행만** 1 올립니다. 이미 깨끗한 행은 `rev` 도 그대로여야 합니다. 대소문자만 다르거나 끝 공백만 다른 행도 "달라진" 행입니다. `/tmp/q6.sql` 에 저장하세요.' + COMMON,
     '문자열 함수(TRIM, UPPER, REPLACE)와 값을 NULL 로 바꿔 주는 NULLIF 를 살펴보세요. 먼저 SELECT 로 "정리한 값"을 보고, "정리 전과 같은가"를 비교할 때 이 표의 비교가 대소문자와 끝 공백을 어떻게 다루는지 연습으로 확인하세요. NULL 이 낀 비교도 주의하세요.',
     "cat > /tmp/q6.sql <<'EOF'\nUPDATE parts\nSET code = NULLIF(UPPER(TRIM(REPLACE(code, '_', '-'))), ''), rev = rev + 1\nWHERE NOT (BINARY code <=> BINARY NULLIF(UPPER(TRIM(REPLACE(code, '_', '-'))), ''));\nEOF\nmariadb shop < /tmp/q6.sql\nmariadb shop -e 'SELECT * FROM parts'\n\n# 이 표의 문자열 비교는 대소문자를 구분하지 않고(ci) 끝 공백도 무시하므로 'ab' <> 'AB ' 는 거짓이다. 그래서 일반 <> 로는 달라진 행을 못 찾는다. BINARY(또는 CAST(... AS BINARY))로 바이트를 비교한다. COLLATE utf8mb4_bin 은 대소문자는 구분하지만 PAD SPACE 라 끝 공백 차이를 못 잡는다. NULL 이 낀 비교는 <=> (NULL 안전 같음) 으로 한다",
     setup(I6s[0]), [present(6)] + states('/tmp/q6.sql', I6s, R6, D6, L2))

# ---- 7 continue invoice numbers
def I7(inv, q):
    return ("CREATE TABLE invoices (id INT AUTO_INCREMENT PRIMARY KEY, month CHAR(7) NOT NULL, seq INT NOT NULL, customer_id INT NOT NULL, amount INT NOT NULL, UNIQUE KEY uq_month_seq (month, seq)) ENGINE=InnoDB; "
            "CREATE TABLE billing_queue (customer_id INT NOT NULL, month CHAR(7) NOT NULL, amount INT NOT NULL) ENGINE=InnoDB; "
            + rows('invoices', inv, '(month, seq, customer_id, amount)') + rows('billing_queue', q))
I7s = [I7([('2026-10',1,5,1000),('2026-10',2,6,2000),('2026-11',1,7,3000),('2026-11',2,8,4000),('2026-11',3,9,5000)],
          [(42,'2026-11',7000),(10,'2026-11',1500),(31,'2026-11',9900),(20,'2026-12',3300),(8,'2026-12',4400),(4,'2026-10',2200)]),
       I7([('2026-09',4,1,100),('2026-09',7,2,200),('2026-12',1,3,300)],
          [(9,'2026-09',10),(3,'2026-09',20),(5,'2026-11',30),(1,'2026-11',40),(7,'2026-12',50)])]
R7 = ("INSERT INTO invoices (month, seq, customer_id, amount) SELECT q.month, COALESCE((SELECT MAX(i.seq) FROM invoices i WHERE i.month = q.month), 0) + ROW_NUMBER() OVER (PARTITION BY q.month ORDER BY q.customer_id), q.customer_id, q.amount FROM billing_queue q;")
D7 = "SELECT month, seq, customer_id, amount FROM invoices ORDER BY month, seq; SELECT COUNT(*) FROM billing_queue;"
b.nt('청구서 번호 이어 발급하기: 이미 나간 번호 뒤부터, 달마다 따로',
     '`billing_queue` 에 이번에 발행할 청구가 쌓여 있고, 발행한 청구서는 `invoices` 에 `month`(예: 2026-11)와 그 달의 일련번호 `seq` 로 저장됩니다. (`month`, `seq`) 는 **UNIQUE** 입니다.\n\n큐의 모든 행을 `invoices` 에 넣으세요. 번호 규칙은 이렇습니다.\n\n- 달마다 따로 셉니다. 그 달에 이미 발급된 번호가 있으면 **가장 큰 번호 바로 다음**부터 이어 붙이고, 하나도 없으면 1 부터 시작합니다. (중간에 빈 번호가 있어도 최댓값 기준입니다.)\n- 같은 달에 새로 넣는 행끼리는 `customer_id` 가 작은 순서로 번호를 받습니다.\n\n`billing_queue` 는 고치지 않습니다. `/tmp/q7.sql` 에 저장하세요.' + COMMON,
     '새 행 하나하나가 "자기 달의 몇 번째 새 행인지"와 "그 달의 기존 최댓값"을 알아야 합니다. 두 값을 따로 SELECT 로 구해 보고 합쳐서 INSERT 에 연결하세요. 한 달만 맞게 쓰고 끝내면 다른 달에서 UNIQUE 충돌이 납니다.',
     "cat > /tmp/q7.sql <<'EOF'\nINSERT INTO invoices (month, seq, customer_id, amount)\nSELECT q.month,\n       COALESCE((SELECT MAX(i.seq) FROM invoices i WHERE i.month = q.month), 0)\n         + ROW_NUMBER() OVER (PARTITION BY q.month ORDER BY q.customer_id),\n       q.customer_id, q.amount\nFROM billing_queue q;\nEOF\nmariadb shop < /tmp/q7.sql\nmariadb shop -e 'SELECT * FROM invoices ORDER BY month, seq'\n\n# 윈도 함수 ROW_NUMBER 로 새 행끼리의 순번을, 서브쿼리 MAX 로 기존 최댓값을 구해 더한다. 달마다 PARTITION BY 해야 한다. 기존 번호가 없는 달은 MAX 가 NULL 이므로 COALESCE(..., 0). COUNT(*) 로 기존 행 수를 쓰면 중간이 비어 있을 때 번호가 겹친다",
     setup(I7s[0]), [present(7)] + states('/tmp/q7.sql', I7s, R7, D7, L2))

# ---- 8 sync allow list
def I8(fw, ap): return ("CREATE TABLE firewall_allow (ip VARCHAR(20) PRIMARY KEY, origin VARCHAR(10) NOT NULL) ENGINE=InnoDB; CREATE TABLE approved_ips (ip VARCHAR(20) NOT NULL, note VARCHAR(10)) ENGINE=InnoDB; "
                        + rows('firewall_allow', fw) + rows('approved_ips', ap))
I8s = [I8([('192.0.2.10','sync'),('192.0.2.11','sync'),('192.0.2.12','manual'),('192.0.2.13','sync'),('198.51.100.7','manual'),('198.51.100.8','sync')],
          [('192.0.2.10','a'),('192.0.2.14','b'),('192.0.2.14','dup'),('192.0.2.12','c'),('198.51.100.9','d'),('198.51.100.8','e')]),
       I8([('203.0.113.1','sync'),('203.0.113.2','manual'),('203.0.113.3','sync')],
          [('203.0.113.4','a'),('203.0.113.4','b'),('203.0.113.4','c'),('203.0.113.2','d'),('203.0.113.5','e')])]
R8 = ("DELETE FROM firewall_allow WHERE origin = 'sync' AND ip NOT IN (SELECT ip FROM approved_ips); "
      "INSERT INTO firewall_allow (ip, origin) SELECT DISTINCT a.ip, 'sync' FROM approved_ips a WHERE NOT EXISTS (SELECT 1 FROM firewall_allow f WHERE f.ip = a.ip);")
D8 = "SELECT ip, origin FROM firewall_allow ORDER BY ip; SELECT COUNT(*) FROM approved_ips;"
b.nt('허용 IP 목록 동기화하기: 수동으로 넣은 행은 건드리지 않고',
     '방화벽 허용 표 `firewall_allow`(`ip` 가 기본키)를 승인 목록 `approved_ips` 와 **동기화**합니다. 없어진 것은 지우고 새것은 넣되, 손으로 넣은 행은 지키는 것이 핵심입니다. `origin` 이 `sync` 인 행은 동기화로 들어온 행이고, `manual` 은 운영자가 손으로 넣은 행입니다.\n\n- 승인 목록에 **없어진** `sync` 행은 지웁니다.\n- 승인 목록에 있는데 허용 표에 **없는** IP 는 `origin` 을 `sync` 로 해서 넣습니다.\n- `manual` 행은 승인 목록에 있든 없든 **절대 건드리지 않습니다.** 승인 목록에 있는 IP 가 이미 `manual` 로 있으면 새로 넣지 않습니다.\n- 승인 목록 `approved_ips` 는 키가 없는 표라 **같은 IP 가 여러 줄**일 수 있습니다.\n\n일을 마치면 허용 표가 위 규칙대로 되어 있어야 합니다. `/tmp/q8.sql` 에 저장하세요.' + COMMON,
     '지우는 일과 넣는 일은 서로 다른 문장입니다. 넣는 문장이 1062 로 멈추면 어떤 IP 때문인지 오류 메시지를 읽고, 그 IP 가 승인 목록에 어떻게 들어 있는지 SELECT 로 확인하세요.',
     "cat > /tmp/q8.sql <<'EOF'\nDELETE FROM firewall_allow\nWHERE origin = 'sync' AND ip NOT IN (SELECT ip FROM approved_ips);\nINSERT INTO firewall_allow (ip, origin)\nSELECT DISTINCT a.ip, 'sync' FROM approved_ips a\nWHERE NOT EXISTS (SELECT 1 FROM firewall_allow f WHERE f.ip = a.ip);\nEOF\nmariadb shop < /tmp/q8.sql\nmariadb shop -e 'SELECT * FROM firewall_allow ORDER BY ip'\n\n# DELETE 는 origin = sync 로 좁혀 manual 을 지키고, INSERT 는 이미 있는 IP(manual 포함)를 NOT EXISTS 로 빼며 DISTINCT 로 승인 목록의 중복을 하나로 합친다. 둘 중 하나라도 빠지면 1062(Duplicate entry)로 문장 전체가 취소된다. INSERT IGNORE 로도 되지만 오류를 숨기므로 조건으로 푸는 편이 안전하다",
     setup(I8s[0]), [present(8)] + states('/tmp/q8.sql', I8s, R8, D8, L2))

# ---- choice / fill / order
b.choice('여러 행 업서트의 영향 행 수 합계', "`counters` 표에 `name` 이 UNIQUE 인 행 ('a', 5) 와 ('b', 7) 이 있습니다. `INSERT INTO counters (name, hits) VALUES ('a', 9), ('c', 1), ('b', 7) ON DUPLICATE KEY UPDATE hits = VALUES(hits)` 를 한 문장으로 실행했습니다. 'a' 는 값이 바뀌고, 'c' 는 새 행이며, 'b' 는 충돌했지만 값이 그대로입니다. 결과의 `N rows affected` 에서 N 은?",
         '새로 넣은 행, 바꾼 행, 충돌했지만 그대로인 행이 각각 얼마를 더하는지 규칙을 떠올려 보세요.',
         ['3: 1 + 2 + 0', '2: 바뀐 행 수만', '4: 건드린 모든 행', '1: 새로 들어간 행만'], 0,
         'ON DUPLICATE KEY UPDATE 는 행마다 새로 넣으면 1, 기존 행을 실제로 바꾸면 2, 충돌했지만 값이 그대로이면 0 을 더합니다. 이 문장은 \'c\' 가 1, \'a\' 가 2, \'b\' 가 0 이라 합계 3 입니다(실제 MariaDB 에서 확인). 그래서 N 으로 "몇 행이 바뀌었나"를 읽으면 틀립니다. 합계에서 새 행과 바뀐 행을 따로 가려내려면 문장을 나눠 실행해야 합니다.')
b.fill('재고를 0 밑으로 내려가지 않게 빼기', '`stock` 열이 정수(INT)인 `items` 표에서 `id = 1` 상품의 재고를 5 줄이되, 남은 재고가 5 보다 적어도 **결과가 0 보다 작아지지 않게** 하려 합니다. 재고가 3 이면 0 이 되고 12 면 7 이 됩니다. 빈칸을 채우세요.', '여러 값 중 가장 큰 쪽(또는 작은 쪽)을 고르는 함수 계열을 떠올려 보세요. 어느 쪽이 "0 밑으로 안 내려가게" 하는지 생각해 보세요.',
       "UPDATE items SET stock = {0}(stock - 5, 0) WHERE id = 1;", ['GREATEST', 'LEAST', 'MAX', 'COALESCE', 'IFNULL'], [0],
       '`GREATEST(a, b)` 는 인자 중 가장 큰 값을 돌려주므로 `stock - 5` 가 음수면 0 이 됩니다. `LEAST` 는 반대로 항상 0 이하로 만들어 버립니다. `MAX` 는 여러 행을 묶는 집계 함수라 이 자리에서 두 값을 비교하는 용도가 아닙니다. `COALESCE`/`IFNULL` 은 NULL 일 때 대체 값을 주는 함수라 음수를 막지 못합니다. (열이 UNSIGNED 면 `stock - 5` 자체가 범위 오류가 나므로 정수 열일 때의 방법입니다.)')
b.order('FK 가 걸린 탈퇴 회원의 데이터를 오류 없이 지우는 순서', '`order_items` 는 `orders` 를, `orders` 는 `members` 를 외래 키로 참조하고 모두 기본 동작(부모를 먼저 지우면 거부)입니다. 탈퇴 회원 한 명의 데이터를 모두 지우려 합니다. **지울 대상은 트랜잭션을 열기 전에 눈으로 확인**하고, 지우는 도중 오류가 나면 아무것도 지워지지 않아야 합니다. 올바른 순서로 놓으세요.', '참조하는 쪽부터 사라져야 참조당하는 쪽을 지울 수 있고, 확정은 모두 끝난 뒤입니다.',
        ['그 회원의 orders 를 지운다', 'COMMIT 으로 확정한다', '지울 회원과 딸린 주문 건수를 SELECT 로 확인한다', 'START TRANSACTION 으로 트랜잭션을 연다', '그 회원 주문의 order_items 를 지운다', '그 회원 행을 members 에서 지운다'], [2, 3, 4, 0, 5, 1],
        '먼저 SELECT 로 대상을 눈으로 확인하고, 트랜잭션을 열어 가장 아래 자식(`order_items`) → 그 부모(`orders`) → 가장 위 부모(`members`) 순으로 지운 뒤 COMMIT 합니다. 부모를 먼저 지우면 외래 키가 1451 로 거부하고, 중간에 오류가 나도 ROLLBACK 으로 전부 되돌릴 수 있도록 트랜잭션 안에서 지웁니다. (`ON DELETE CASCADE` 가 걸려 있으면 부모만 지워도 되지만, 의도치 않은 연쇄 삭제를 피하려고 일부러 쓰지 않는 곳도 많습니다.)')

if __name__ == '__main__':
    preview(b)
