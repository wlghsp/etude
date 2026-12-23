import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1129: 시스템 설계 단원 90(검색) 실습 3 — 1078 뒤에 둔다. 실습 4개(퀴즈 없음).
# 근거: 2026-12-15 Jiho "작업 계속 진행하자" / "병렬로 에이전트 돌려서 작업량을 늘려줘"(코디네이터 전달). 단원 90 은 실습 29.2%(874·1078 의 7문제).
# 비교한 세트: 872(따로 둘까·늦은 반영·자동 완성·한국어 단어 나누기 퀴즈), 873(엉뚱한 순서·오타와 다른 말·볼 수 없는 문서·엔진이 멈출 때 퀴즈),
#   874(셸로 색인 만들기·AND 검색·고친 문서의 색인), 1078(TF-IDF·인기순 자동 완성·동의어·권한 먼저 거르기, 셸), 1081(updated_at 증분 동기화·소프트 삭제 전파),
#   802(FULLTEXT 는 ALTER 의 LOCK 판정 재료로만 나옴), 564(replica 쓰기). FULLTEXT·MATCH AGAINST·innodb_ft_* 를 다루는 실습·퀴즈는 없다
#   (new_sets·migrations·스냅숏·운영 DB 의 quest 를 MATCH/AGAINST/FULLTEXT/전문 검색/불용어/min_token 으로 확인).
#   겹치지 않게: 셸로 만든 작은 엔진(874·1078)이 아니라 DB 에 들어 있는 전문 검색 인덱스를 다룬다 — LIKE '%단어%' 의 엉뚱한 결과와 전체 훑기를
#   FULLTEXT 로 바꾸기, 두 글자 단어가 안 찾아지는 최소 토큰 길이(설정·재시작·인덱스 다시 만들기), 불용어 목록에 든 단어(will) 살리기,
#   검색창의 +·-·"구문" 이 자연어 모드에서는 연산자가 아니라는 것(불리언 모드)을 다룬다.
# 샌드박스 linux-db(MariaDB 10.6.23, mysqld_safe 로 띄움, my_print_defaults 있음). 기대값은 /var/tmp/.lab_ft* (위협 모델 안). 채점은 dash.
# 확인한 동작(10.6.23): InnoDB FULLTEXT 는 모든 행에 든 단어도 찾는다(50% 규칙 없음). MATCH 의 열 목록이 인덱스와 다르면 ERROR 1191.
#   innodb_ft_min_token_size 를 바꾸고 재시작만 하면 두 글자 단어는 계속 0건이고, OPTIMIZE TABLE(표를 다시 만듦)이나 인덱스를 다시 만들면 찾아진다.
#   기본 불용어 36개(the 가 두 번)에 will·with·the·about 이 있다. SET GLOBAL innodb_ft_server_stopword_table 은 그 뒤에 만드는 인덱스부터 적용된다.
#   DROP INDEX 와 ADD FULLTEXT 를 ALTER 한 문장에 쓰면 새 불용어 목록이 적용되지 않았다(최소 길이는 적용됨). 두 문장이나 OPTIMIZE TABLE 은 적용된다.
#   자연어 모드에서 'redis -cluster "connection pool"' 은 cluster 문서를 오히려 맨 위에 둔다. 구문 "connection pool" 은 pooling·순서가 바뀐 글은 잡지 않는다.

CNFD = '/etc/mysql/mariadb.conf.d'
STOP = ("mariadb-admin shutdown >/dev/null 2>&1; for i in $(seq 1 30); do mariadb-admin ping >/dev/null 2>&1 || break; sleep 0.5; done; "
        f"rm -f {CNFD}/9*.cnf /var/tmp/.lab_ft*; rm -rf /srv/search; mkdir -p /srv/search; ")
RESTART = ("mariadb-admin shutdown; for i in $(seq 1 30); do mariadb-admin ping >/dev/null 2>&1 || break; sleep 0.5; done\n"
           "nohup mysqld_safe >/dev/null 2>&1 &\nfor i in $(seq 1 60); do mariadb -e 'select 1' >/dev/null 2>&1 && break; sleep 0.5; done\n")


def put(path, text):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"


def sql(text):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d | mariadb"


def boot(text):
    return STOP + DBUP + "; " + sql(text)


# 학습자 SQL 파일을 EXPLAIN 해서 fulltext 로 읽는지 본다(한 문장, 끝의 ; 는 뗀다)
def explain_ft(db, path):
    return (f"q=$(tr '\\n' ' ' < {path} | sed 's/;[[:space:]]*$//'); "
            f"mariadb -N {db} -e \"EXPLAIN $q\" 2>/dev/null | awk -F'\\t' '$4==\"fulltext\"' | grep -q .")


def same_ids(db, path, exp):
    return (f"[ -s {exp} ] && [ \"$(mariadb -N {db} < {path} 2>/dev/null | sort -n | md5sum)\" = \"$(sort -n {exp} | md5sum)\" ]")


def count(db, tbl, word, mode=''):
    return f"$(mariadb -N {db} -e \"SELECT COUNT(*) FROM {tbl} WHERE MATCH(title, body) AGAINST('{word}'{mode})\" 2>/dev/null)"


b = SetBuilder(1129, '검색 실습 3: DB 의 전문 검색 인덱스 — LIKE 대신 FULLTEXT, 안 찾아지는 두 글자 단어, 불용어에 걸린 단어, 검색창의 + - "구문"',
               '검색 엔진을 따로 두기 전에 흔히 쓰는 DB 의 전문 검색(MariaDB FULLTEXT)을 직접 다룹니다. LIKE \'%단어%\' 가 엉뚱한 글까지 찾는 검색을 '
               'FULLTEXT 로 바꾸고, 두 글자 단어와 불용어 목록에 든 단어가 안 찾아지는 이유를 설정과 인덱스에서 찾아 고치고, 검색창의 + - "구문" 이 '
               '뜻대로 동작하게 합니다.',
               'linux-db', '시스템 설계', 90, 0, '🔎',
               [{"title": "MariaDB: Full-Text Index Overview", "url": "https://mariadb.com/kb/en/full-text-index-overview/"},
                {"title": "MariaDB: InnoDB Full-Text Indexes (innodb_ft_min_token_size)", "url": "https://mariadb.com/kb/en/innodb-full-text-indexes/"},
                {"title": "MariaDB: Full-Text Index Stopwords", "url": "https://mariadb.com/kb/en/full-text-index-stopwords/"},
                {"title": "MariaDB: MATCH AGAINST", "url": "https://mariadb.com/kb/en/match-against/"}], 1129)
b.use_case = '게시판 검색이 엉뚱한 글까지 찾거나, "go"·"will" 같은 단어로는 아무것도 안 나오거나, 빼라고 한 단어가 든 글이 맨 위에 올 때 DB 검색 설정과 쿼리를 고칠 수 있어요.'

# ---------------------------------------------------------------- 1 LIKE '%port%' → FULLTEXT
S1 = boot("""DROP DATABASE IF EXISTS kb; CREATE DATABASE kb; USE kb;
CREATE TABLE gen AS SELECT seq AS id, FLOOR(RAND()*7) AS t, FLOOR(RAND()*12) AS tt FROM seq_1_to_3000;
CREATE TABLE docs(id INT PRIMARY KEY, title VARCHAR(100) NOT NULL, body TEXT NOT NULL) ENGINE=InnoDB;
INSERT INTO docs SELECT id,
  IF(tt=0, 'port forwarding guide', CONCAT('note ', id)),
  ELT(t+1, 'open port 8080 on the firewall', 'weekly report for the sales team', 'contact support before noon',
           'export the table as csv', 'new portal login page', 'which port does the agent listen on', 'airport shuttle schedule')
FROM gen;
""") + "; mariadb -N kb -e 'SELECT id FROM gen WHERE t IN (0,5) OR tt=0 ORDER BY id' > /var/tmp/.lab_ft1; mariadb kb -e 'DROP TABLE gen'; " + \
    put('/srv/search/find.sql', "SELECT id FROM docs WHERE title LIKE '%port%' OR body LIKE '%port%' ORDER BY id;\n")

b.nt('"port" 로 찾으면 report·support·airport 글까지 나온다',
     '사내 위키(`kb.docs`, 제목 `title`·본문 `body`)의 검색 쿼리는 `/srv/search/find.sql` 입니다. 앱은 이 파일을 `mariadb -N kb < /srv/search/find.sql` 로 돌려 '
     '나온 `id` 를 보여 줍니다. "port" 로 찾으면 report, support, export, portal, airport 가 든 글까지 섞여 나오고, 글이 늘수록 느려진다는 말도 나옵니다.\n\n'
     '**제목과 본문에 낱말 port 가 들어 있는 글만** 나오도록 고치세요.\n\n'
     '- `docs` 에 제목과 본문을 함께 덮는 FULLTEXT 인덱스를 만듭니다.\n'
     '- `/srv/search/find.sql` 은 그 인덱스로 찾는 SELECT 한 문장으로 바꾸고, 지금처럼 `id` 한 열만 냅니다(순서는 상관없습니다).\n'
     '- 글은 고치거나 지우지 않습니다.',
     '`EXPLAIN` 으로 지금 쿼리가 몇 행을 읽는지(`type` 칸) 봅니다. `LIKE \'%port%\'` 는 글자 조각을 찾으니 report 도 맞고, 앞에 % 가 있어 인덱스를 못 씁니다. '
     '전문 검색 인덱스는 글을 낱말로 잘라 둡니다. `MATCH(...) AGAINST(...)` 의 열 목록은 FULLTEXT 인덱스의 열 목록과 같아야 합니다.',
     "cd /srv/search; cat find.sql\n"
     "mariadb kb -e \"EXPLAIN SELECT id FROM docs WHERE title LIKE '%port%' OR body LIKE '%port%'\"   # type=ALL: 모든 행을 읽는다\n"
     "mariadb kb -e 'ALTER TABLE docs ADD FULLTEXT KEY ft_title_body (title, body)'\n"
     "printf \"SELECT id FROM docs WHERE MATCH(title, body) AGAINST('port') ORDER BY id;\\n\" > find.sql\n"
     "mariadb kb -e \"EXPLAIN $(sed 's/;$//' find.sql)\"   # type=fulltext\n"
     "mariadb -N kb < find.sql | wc -l\n\n"
     "# FULLTEXT 는 낱말 단위라 report·airport 는 port 로 잡히지 않는다. 대신 ports·porting 같은 변형도 잡지 않는다(어간 추출 없음)\n"
     "# MATCH(body) 만 쓰면 (title, body) 인덱스와 열 목록이 달라 ERROR 1191 이다",
     S1,
     [chk('docs 에 제목·본문을 함께 덮는 FULLTEXT 인덱스가 있다',
          "mariadb -N -e \"SELECT GROUP_CONCAT(column_name ORDER BY column_name) FROM information_schema.statistics "
          "WHERE table_schema='kb' AND table_name='docs' AND index_type='FULLTEXT' GROUP BY index_name\" 2>/dev/null | grep -qx 'body,title'"),
      chk('find.sql 이 낱말 port 가 든 글만 정확히 낸다', same_ids('kb', '/srv/search/find.sql', '/var/tmp/.lab_ft1')),
      chk('find.sql 이 FULLTEXT 인덱스로 찾는다(EXPLAIN type=fulltext)', explain_ft('kb', '/srv/search/find.sql')),
      chk('글은 3000개 그대로다', '[ "$(mariadb -N kb -e \'SELECT COUNT(*) FROM docs\' 2>/dev/null)" = 3000 ]')])

# ---------------------------------------------------------------- 2 두 글자 단어: innodb_ft_min_token_size
S2 = boot("""DROP DATABASE IF EXISTS dev; CREATE DATABASE dev; USE dev;
CREATE TABLE gen AS SELECT seq AS id, FLOOR(RAND()*6) AS t FROM seq_1_to_2000;
CREATE TABLE posts(id INT PRIMARY KEY, title VARCHAR(100) NOT NULL, body TEXT NOT NULL, FULLTEXT KEY ft_title_body (title, body)) ENGINE=InnoDB;
INSERT INTO posts SELECT id, CONCAT('post ', id),
  ELT(t+1, 'go client for the billing api', 'tuning ai model latency', 'go and ai in one service',
           'django admin tips', 'going live checklist', 'kotlin coroutine guide')
FROM gen;
""") + ("; mariadb -N dev -e 'SELECT SUM(t IN (0,2)) FROM gen' > /var/tmp/.lab_ft2go; mariadb -N dev -e 'SELECT SUM(t IN (1,2)) FROM gen' > /var/tmp/.lab_ft2ai; "
        "mariadb -N dev -e 'SELECT SUM(t=5) FROM gen' > /var/tmp/.lab_ft2kt; mariadb dev -e 'DROP TABLE gen'")

b.nt('"go" 와 "ai" 로 찾으면 글이 하나도 안 나온다',
     '개발 블로그(`dev.posts`)에는 제목·본문 FULLTEXT 인덱스 `ft_title_body` 가 있고 "kotlin", "django" 같은 단어는 잘 찾아집니다. 그런데 '
     '`MATCH(title, body) AGAINST(\'go\')` 와 `AGAINST(\'ai\')` 는 0건입니다. 두 단어가 든 글은 분명히 있습니다.\n\n'
     '**두 글자 단어도 찾아지게** 서버 설정과 인덱스를 고치세요. 설정은 **재시작해도 유지되게** `/etc/mysql/mariadb.conf.d/` 의 설정 파일에 두고, '
     '서버를 재시작해 지금 도는 서버에도 적용합니다. 글은 고치거나 지우지 않습니다.\n\n'
     '서버를 끌 때는 `mariadb-admin shutdown`, 켤 때는 `nohup mysqld_safe >/dev/null 2>&1 &` 를 쓰고 접속될 때까지 몇 초 기다립니다.',
     '`SHOW VARIABLES LIKE \'innodb_ft%\'` 에서 몇 글자부터 낱말로 색인하는지 봅니다. 이 값은 `SET GLOBAL` 로 못 바꿉니다. '
     '그리고 이미 만든 인덱스는 **만들 때의 규칙**으로 잘라 둔 낱말만 갖고 있습니다. 설정만 바꾸고 다시 찾아보세요.',
     "mariadb -e \"SHOW VARIABLES LIKE 'innodb_ft_min_token_size'\"   # 3: 세 글자 미만은 색인하지 않는다\n"
     "printf '[mysqld]\\ninnodb_ft_min_token_size=2\\n' > /etc/mysql/mariadb.conf.d/90-fulltext.cnf\n"
     "chmod 644 /etc/mysql/mariadb.conf.d/90-fulltext.cnf    # 누구나 쓸 수 있는 설정 파일은 MariaDB 가 무시한다\n"
     + RESTART +
     "mariadb dev -e \"SELECT COUNT(*) FROM posts WHERE MATCH(title, body) AGAINST('go')\"   # 아직 0: 인덱스는 옛 규칙으로 만들어졌다\n"
     "mariadb dev -e 'OPTIMIZE TABLE posts'    # InnoDB 는 표를 다시 만들며 FULLTEXT 인덱스도 새 규칙으로 다시 만든다\n"
     "mariadb dev -e \"SELECT COUNT(*) FROM posts WHERE MATCH(title, body) AGAINST('go'); SELECT COUNT(*) FROM posts WHERE MATCH(title, body) AGAINST('ai')\"\n\n"
     "# 인덱스를 지우고 다시 만들어도(ALTER TABLE posts DROP INDEX ft_title_body; 다음에 ADD FULLTEXT ...) 된다. 큰 표라면 다시 만드는 동안의 부하를 생각해 한가한 때 한다\n"
     "# 짧은 낱말까지 색인하면 인덱스가 커진다. 꼭 필요한 길이까지만 낮춘다",
     S2,
     [chk('"go" 가 든 글이 모두 찾아진다', f'[ "{count("dev", "posts", "go")}" = "$(cat /var/tmp/.lab_ft2go)" ]'),
      chk('"ai" 가 든 글이 모두 찾아진다', f'[ "{count("dev", "posts", "ai")}" = "$(cat /var/tmp/.lab_ft2ai)" ]'),
      chk('지금 서버와 설정 파일 모두 두 글자부터 색인한다',
          'v=$(my_print_defaults --mysqld 2>/dev/null | tr "-" "_" | grep "^__innodb_ft_min_token_size=" | tail -1 | cut -d= -f2); '
          '[ -n "$v" ] && [ "$v" -le 2 ] && [ "$(mariadb -N -e "SELECT @@innodb_ft_min_token_size" 2>/dev/null)" -le 2 ]'),
      chk('글은 2000개 그대로이고 다른 단어도 그대로 찾아진다',
          f'[ "$(mariadb -N dev -e "SELECT COUNT(*) FROM posts" 2>/dev/null)" = 2000 ] && [ "{count("dev", "posts", "kotlin")}" = "$(cat /var/tmp/.lab_ft2kt)" ]')])

# ---------------------------------------------------------------- 3 불용어에 걸린 will
S3 = boot("""DROP DATABASE IF EXISTS law; CREATE DATABASE law; USE law;
CREATE TABLE gen AS SELECT seq AS id, FLOOR(RAND()*6) AS t FROM seq_1_to_2000;
CREATE TABLE docs(id INT PRIMARY KEY, title VARCHAR(100) NOT NULL, body TEXT NOT NULL, FULLTEXT KEY ft_title_body (title, body)) ENGINE=InnoDB;
INSERT INTO docs SELECT id, CONCAT('case ', id),
  ELT(t+1, 'last will and testament of the client', 'draft will for review', 'deed of the house',
           'power of attorney form', 'willing buyer agreement', 'trust and estate plan with notes')
FROM gen;
""") + "; mariadb -N law -e 'SELECT SUM(t IN (0,1)) FROM gen' > /var/tmp/.lab_ft3; mariadb law -e 'DROP TABLE gen'"

b.nt('상속 사건 문서에서 "will"(유언장)로 찾으면 0건이다',
     '법무팀 문서함(`law.docs`, 제목·본문 FULLTEXT 인덱스 `ft_title_body`)에서 `MATCH(title, body) AGAINST(\'will\')` 이 0건입니다. '
     '"testament", "deed" 는 잘 찾아집니다. will 은 세 글자 이상이라 최소 길이 문제도 아닙니다.\n\n'
     '**"will" 이 든 글이 모두 찾아지게** 고치세요. 조건은 이렇습니다.\n\n'
     '- will 만 살리고 **나머지 기본 불용어(the, with, about 등)는 계속 검색에서 빠지게** 둡니다. 불용어 검사 자체를 끄지 않습니다.\n'
     '- 바꾼 설정은 **재시작해도 유지되게** `/etc/mysql/mariadb.conf.d/` 의 설정 파일에도 적고, 지금 도는 서버에도 적용합니다.\n'
     '- 글은 고치거나 지우지 않습니다.',
     'InnoDB 는 기본 불용어 목록(`information_schema.INNODB_FT_DEFAULT_STOPWORD`)에 든 낱말을 색인하지도, 검색어로 쓰지도 않습니다. '
     '자기 목록을 쓰려면 `value VARCHAR` 열 하나인 InnoDB 표를 만들어 `innodb_ft_server_stopword_table` 에 `db이름/표이름` 으로 알려 줍니다. '
     '바뀐 목록은 그 뒤에 **만드는 인덱스**부터 적용됩니다.',
     "mariadb -e 'SELECT value FROM information_schema.INNODB_FT_DEFAULT_STOPWORD'    # will 이 들어 있다\n"
     "mariadb law -e \"CREATE TABLE ft_stopwords (value VARCHAR(30)) ENGINE=InnoDB;\n"
     "  INSERT INTO ft_stopwords SELECT DISTINCT value FROM information_schema.INNODB_FT_DEFAULT_STOPWORD WHERE value <> 'will'\"\n"
     "mariadb -e \"SET GLOBAL innodb_ft_server_stopword_table = 'law/ft_stopwords'\"\n"
     "printf '[mysqld]\\ninnodb_ft_server_stopword_table=law/ft_stopwords\\n' > /etc/mysql/mariadb.conf.d/90-stopwords.cnf\n"
     "chmod 644 /etc/mysql/mariadb.conf.d/90-stopwords.cnf\n"
     "mariadb law -e \"SELECT COUNT(*) FROM docs WHERE MATCH(title, body) AGAINST('will')\"   # 아직 0: 인덱스는 옛 목록으로 만들어졌다\n"
     "mariadb law -e 'ALTER TABLE docs DROP INDEX ft_title_body; ALTER TABLE docs ADD FULLTEXT KEY ft_title_body (title, body)'\n"
     "# 주의: DROP INDEX 와 ADD FULLTEXT 를 ALTER 한 문장에 같이 쓰면 이 서버(10.6)에서는 새 불용어 목록이 적용되지 않았다. 두 문장으로 나누거나 OPTIMIZE TABLE docs\n"
     "mariadb law -e \"SELECT COUNT(*) FROM docs WHERE MATCH(title, body) AGAINST('will'); SELECT COUNT(*) FROM docs WHERE MATCH(title, body) AGAINST('the')\"\n\n"
     "# 설정 파일에 적은 표는 서버가 켜질 때 있어야 한다. 표를 지우거나 이름을 바꾸면 설정도 같이 바꾼다\n"
     "# innodb_ft_enable_stopword=OFF 로 끄면 the·of 까지 색인돼 인덱스가 커지고 흔한 낱말이 순위를 흐린다\n"
     "# willing 은 다른 낱말이라 will 로 찾아지지 않는다",
     S3,
     [chk('"will" 이 든 글이 모두 찾아진다', f'[ "{count("law", "docs", "will")}" = "$(cat /var/tmp/.lab_ft3)" ]'),
      chk('다른 불용어(the·with)는 여전히 검색에서 빠진다',
          'for w in the with about; do [ "$(mariadb -N law -e "SELECT COUNT(*) FROM docs WHERE MATCH(title, body) AGAINST(\'$w\')" 2>/dev/null)" = 0 ] || exit 1; done'),
      chk('지금 서버와 설정 파일이 같은 불용어 표를 쓰고, 그 표에 will 이 없다',
          't=$(mariadb -N -e "SELECT @@innodb_ft_server_stopword_table" 2>/dev/null); [ -n "$t" ] && [ "$t" != NULL ] || exit 1; '
          'v=$(my_print_defaults --mysqld 2>/dev/null | grep -i "^--innodb.ft.server.stopword.table=" | tail -1 | cut -d= -f2-); [ "$v" = "$t" ] || exit 1; '
          'tb=$(echo "$t" | tr "/" "."); [ "$(mariadb -N -e "SELECT COUNT(*) FROM $tb WHERE value=\'will\'" 2>/dev/null)" = 0 ] && '
          '[ "$(mariadb -N -e "SELECT COUNT(*) FROM $tb WHERE value=\'the\'" 2>/dev/null)" -ge 1 ]'),
      chk('글은 2000개 그대로다', '[ "$(mariadb -N law -e \'SELECT COUNT(*) FROM docs\' 2>/dev/null)" = 2000 ]')])

# ---------------------------------------------------------------- 4 검색창의 + - "구문": 불리언 모드
S4 = boot("""DROP DATABASE IF EXISTS ops; CREATE DATABASE ops; USE ops;
CREATE TABLE gen AS SELECT seq AS id, FLOOR(RAND()*8) AS t FROM seq_1_to_1500;
CREATE TABLE runbooks(id INT PRIMARY KEY, title VARCHAR(100) NOT NULL, body TEXT NOT NULL, FULLTEXT KEY ft_title_body (title, body)) ENGINE=InnoDB;
INSERT INTO runbooks SELECT id, CONCAT('runbook ', id),
  ELT(t+1, 'tune the redis connection pool size', 'redis cluster connection pool limits', 'pool for each connection in redis',
           'postgres connection pool settings', 'redis connection pooling notes', 'Redis Connection Pool timeout',
           'redis sentinel failover', 'connection pool exhausted on redis cluster')
FROM gen;
""") + ("; mariadb -N ops -e 'SELECT id FROM gen WHERE t IN (0,5) ORDER BY id' > /var/tmp/.lab_ft4; mariadb ops -e 'DROP TABLE gen'; " +
        put('/srv/search/search.sql', "SELECT id FROM runbooks WHERE MATCH(title, body) AGAINST('redis -cluster \"connection pool\"') ORDER BY id;\n"))

b.nt('검색창에 redis -cluster "connection pool" 을 넣었는데 cluster 문서가 나온다',
     '운영 문서(`ops.runbooks`, 제목·본문 FULLTEXT 인덱스 `ft_title_body`) 검색창은 입력을 그대로 `AGAINST(...)` 에 넣습니다. 지금 쿼리는 '
     '`/srv/search/search.sql` 이고 앱은 `mariadb -N ops < /srv/search/search.sql` 로 돌립니다. 사용자가 넣은 검색어는 '
     '`redis -cluster "connection pool"` 인데, cluster 문서도, redis 가 없는 postgres 문서도, "connection" 과 "pool" 이 떨어져 있는 글도 나옵니다.\n\n'
     '`/srv/search/search.sql` 을 고쳐 **redis 가 들어 있고, connection pool 이 붙어서 이 순서로 나오고, cluster 는 없는 문서**만 나오게 하세요.\n\n'
     '- FULLTEXT 인덱스로 찾는 SELECT 한 문장, `id` 한 열만 냅니다(순서는 상관없습니다).\n'
     '- 문서는 고치거나 지우지 않습니다.',
     '지금 쿼리를 그대로 돌려 맨 위에 어떤 글이 오는지 보세요. `AGAINST(\'...\')` 만 쓰면 자연어 모드라 + - "" 가 연산자로 읽히지 않습니다. '
     '연산자를 쓰려면 모드를 바꿔야 하고, 그 모드에서 아무 표시 없는 낱말은 "있으면 좋음" 입니다.',
     "cd /srv/search; mariadb ops -e \"SELECT id, body FROM runbooks WHERE MATCH(title, body) AGAINST('redis -cluster \\\"connection pool\\\"') LIMIT 5\"\n"
     "# 자연어 모드: 낱말 중 하나만 있어도 나오고, - 는 무시된다(cluster 문서가 오히려 위에 온다)\n"
     "cat > search.sql <<'EOF'\n"
     "SELECT id FROM runbooks WHERE MATCH(title, body) AGAINST('+redis -cluster +\"connection pool\"' IN BOOLEAN MODE) ORDER BY id;\n"
     "EOF\n"
     "mariadb ops -e \"EXPLAIN $(sed 's/;$//' search.sql)\"    # type=fulltext\n"
     "mariadb -N ops < search.sql | wc -l\n\n"
     "# +낱말: 꼭 있어야 함, -낱말: 있으면 뺌, \"구문\": 낱말이 붙어서 그 순서로. + 없이 'redis -cluster \"connection pool\"' 만 BOOLEAN 으로 돌리면 redis 하나만 있어도 나온다\n"
     "# 대소문자는 구분하지 않는다(Redis Connection Pool 도 맞음). pooling 은 pool 과 다른 낱말이다\n"
     "# 운영에서는 사용자가 넣은 * ( ) ~ 같은 연산자를 그대로 넘기지 말고 앱에서 허용할 연산자만 골라 만든다",
     S4,
     [chk('search.sql 이 조건에 맞는 문서만 정확히 낸다', same_ids('ops', '/srv/search/search.sql', '/var/tmp/.lab_ft4')),
      chk('search.sql 이 FULLTEXT 인덱스를 불리언 모드로 쓴다',
          explain_ft('ops', '/srv/search/search.sql') + " && grep -qi 'in[[:space:]]*boolean[[:space:]]*mode' /srv/search/search.sql"),
      chk('문서는 1500개 그대로다', '[ "$(mariadb -N ops -e \'SELECT COUNT(*) FROM runbooks\' 2>/dev/null)" = 1500 ]')])

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import plain
plain(b, {
    1: '''cd /srv/search; cat find.sql
mariadb kb -e "EXPLAIN SELECT id FROM docs WHERE title LIKE '%port%' OR body LIKE '%port%'"   # type=ALL: 모든 행을 읽는다
mariadb kb -e 'ALTER TABLE docs ADD FULLTEXT KEY ft_title_body (title, body)'

# LIKE 를 FULLTEXT 인덱스를 쓰는 MATCH ... AGAINST 로 바꾼다. 열 목록은 인덱스와 똑같이 (title, body) 로 적는다
```edit /srv/search/find.sql
-SELECT id FROM docs WHERE title LIKE '%port%' OR body LIKE '%port%' ORDER BY id;
+SELECT id FROM docs WHERE MATCH(title, body) AGAINST('port') ORDER BY id;
```

cd /srv/search && mariadb kb -e "EXPLAIN $(sed 's/;$//' find.sql)"   # type=fulltext
cd /srv/search && mariadb -N kb < find.sql | wc -l

# FULLTEXT 는 낱말 단위라 report·airport 는 port 로 잡히지 않는다. 대신 ports·porting 같은 변형도 잡지 않는다(어간 추출 없음)
# MATCH(body) 만 쓰면 (title, body) 인덱스와 열 목록이 달라 ERROR 1191 이다''',
    4: '''cd /srv/search; mariadb ops -e "SELECT id, body FROM runbooks WHERE MATCH(title, body) AGAINST('redis -cluster \\"connection pool\\"') LIMIT 5"
# 자연어 모드: 낱말 중 하나만 있어도 나오고, - 는 무시된다(cluster 문서가 오히려 위에 온다)

# BOOLEAN 모드로 바꾸고, 꼭 있어야 하는 말에 + 를 붙인다
```edit /srv/search/search.sql
-SELECT id FROM runbooks WHERE MATCH(title, body) AGAINST('redis -cluster "connection pool"') ORDER BY id;
+SELECT id FROM runbooks WHERE MATCH(title, body) AGAINST('+redis -cluster +"connection pool"' IN BOOLEAN MODE) ORDER BY id;
```

cd /srv/search && mariadb ops -e "EXPLAIN $(sed 's/;$//' search.sql)"    # type=fulltext
cd /srv/search && mariadb -N ops < search.sql | wc -l

# +낱말: 꼭 있어야 함, -낱말: 있으면 뺌, "구문": 낱말이 붙어서 그 순서로. + 없이 'redis -cluster "connection pool"' 만 BOOLEAN 으로 돌리면 redis 하나만 있어도 나온다
# 대소문자는 구분하지 않는다(Redis Connection Pool 도 맞음). pooling 은 pool 과 다른 낱말이다
# 운영에서는 사용자가 넣은 * ( ) ~ 같은 연산자를 그대로 넘기지 말고 앱에서 허용할 연산자만 골라 만든다'''
})

if __name__ == '__main__':
    preview(b)
