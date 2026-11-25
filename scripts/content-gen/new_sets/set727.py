import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 727: MariaDB 운영 실습 3 (단원 20 "MariaDB 운영 기초" 의 세 번째 실습 짝). 앞의 짝은 set665, set707.
# 비교한 세트(데이터베이스 분야 터미널·퀴즈 전체, 형제 세트 set64x~set726 제목 포함):
#  - 665 (계정별 접속 수 제한, max_statement_time, SET GLOBAL+설정 파일, --where 부분 덤프, PK 없는 표, SMALLINT 확장, read_only, KILL USER)
#  - 707 (계정 이전 SQL, 구조만 덤프, 온전한 백업 고르기, 일반 로그, 이벤트로 정리 만들기, 변수 출처, sql_mode, ACCOUNT LOCK)
#  - 507 (계정·권한·ROLE·비밀번호 바꾸기), 524 (인젝션·bind-address·위험 계정·TLS·파일 권한), 109/415/508 (덤프·복원·PITR), 513/514 (폭주 세션·에러 로그·복구),
#    506/402 (슬로우 로그 켜기·요약), 559 (상태 지표), 560 (문자셋), 561 (온라인 DDL·CSV), 634 (버퍼 풀·SET GLOBAL 한계), 158/332 (운영 SQL 개념)
# 이 세트의 새 각도(앞선 두 짝과 겹치지 않는 운영 일):
#  1 DEFINER 계정이 없는 서버에 덤프 복원: 복원은 오류 없이 끝나는데 뷰·프로시저·트리거를 쓰는 순간 실패 (707 은 구조 덤프, 109 는 복원 성공만 본다)
#  2 max_allowed_packet 보다 큰 행이 든 덤프 복원: 중간에 끊김 (665/634 는 변수를 바꾸는 법, 여기는 증상에서 원인 변수를 찾는다)
#  3 wait_timeout: 앱 스크립트가 "Server has gone away" (현재 세션이 아니라 새 접속에만 적용되는 SET GLOBAL 의 특성, 665 의 영구화와 다름)
#  4 슬로우 로그 파일 보관·새로 시작 (mv 만 하면 서버는 옛 파일에 계속 쓴다. 402/506 은 켜기·요약)
#  5 server_audit 플러그인으로 접속 이력만 남기기 (감사 로그는 어느 세트에도 없음, 524 는 점검 위주)
#  6 비밀번호 만료 정책 도입: 사람 계정은 만료, 서비스 계정은 예외 (507 은 비밀번호 바꾸기만)
#  7 정체 모를 이벤트가 행을 지운다: 코멘트가 아닌 본문으로 범인을 찾아 끄기 (707 은 이벤트를 만드는 문제)
#  8 MyISAM 표를 전부 InnoDB 로 (스토리지 엔진 점검·변환, 시스템 표와 의도된 MEMORY 표는 제외)
# 객관식(MyISAM 이 갑작스러운 종료에 약한 이유), 빈칸(계정만 만료 제외), 순서(엔진 변환 작업 순서)

def put(path, text):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"

KILL = "for id in $(mariadb -N -e \"SELECT id FROM information_schema.processlist WHERE id<>CONNECTION_ID() AND user<>'system user'\"); do mariadb -e \"KILL $id\" >/dev/null 2>&1; done"
# 이 세트가 바꿀 수 있는 서버 상태(변수·플러그인·로그 파일)를 매 과제 시작 때 처음 값으로 되돌린다
GLRESET = ("mariadb -e 'SET GLOBAL event_scheduler=OFF; SET GLOBAL max_allowed_packet=16777216; SET GLOBAL wait_timeout=28800; SET GLOBAL default_password_lifetime=0; "
           "SET GLOBAL slow_query_log=0; SET GLOBAL long_query_time=10' >/dev/null 2>&1; "
           "[ \"$(mariadb -N -e \"SELECT COUNT(*) FROM information_schema.plugins WHERE plugin_name='SERVER_AUDIT'\")\" = 0 ] || { mariadb -e 'SET GLOBAL server_audit_logging=OFF'; mariadb -e \"UNINSTALL SONAME 'server_audit'\"; } >/dev/null 2>&1; "
           "mariadb -e \"SET GLOBAL slow_query_log_file='$(hostname)-slow.log'\"; "
           "rm -rf /var/log/mysql/audit.log* /var/log/mysql/slow-query.log /var/log/mysql/archive /srv/restore /srv/migrate /opt/nightly /var/tmp/.pk_* /var/tmp/.hb_* /var/tmp/.slow_* /var/tmp/.ev_* /var/tmp/.eng_* /var/tmp/.pw_*; "
           "mkdir -p /var/log/mysql; chown mysql:mysql /var/log/mysql 2>/dev/null; true")
RESET_SQL = """DROP DATABASE IF EXISTS shop; DROP DATABASE IF EXISTS shop_new; DROP DATABASE IF EXISTS shop_restored; DROP DATABASE IF EXISTS crm; DROP DATABASE IF EXISTS inventory;
DROP USER IF EXISTS 'chkro'@'localhost'; DROP USER IF EXISTS 'chkdml'@'localhost'; DROP USER IF EXISTS 'cronjob'@'localhost'; DROP USER IF EXISTS 'probe'@'localhost';
DROP USER IF EXISTS 'alice'@'localhost'; DROP USER IF EXISTS 'bob'@'localhost'; DROP USER IF EXISTS 'carol'@'localhost'; DROP USER IF EXISTS 'svc'@'localhost'; DROP USER IF EXISTS 'olduser'@'%';
CREATE DATABASE shop CHARACTER SET utf8mb4;
CREATE USER 'chkro'@'localhost'; GRANT SELECT, EXECUTE ON shop_new.* TO 'chkro'@'localhost';
CREATE USER 'chkdml'@'localhost'; GRANT SELECT, INSERT, UPDATE, DELETE ON shop_new.* TO 'chkdml'@'localhost';
"""
def base(extra_sql='', extra_sh=''):
    return (DBUP + "; " + KILL + "; " + GLRESET + "; " + put('/tmp/.s.sql', RESET_SQL + extra_sql) + "; mariadb < /tmp/.s.sql; rm -f /tmp/.s.sql; "
            + CLEAN + "; " + extra_sh)

b = SetBuilder(727, 'MariaDB 운영 실습 3: 정의자 없는 복원, 큰 행 복원, 접속 끊김, 로그 보관, 감사 로그, 비밀번호 만료 정책, 범인 이벤트, 엔진 변환',
               '운영 중인 MariaDB 에서 겪는 문제를 직접 풀어 봅니다. 옛 서버의 계정이 없는 새 서버에 덤프를 복원하고, 한도보다 큰 행이 든 덤프를 복원하고, 야간 스크립트의 접속이 끊기는 이유를 찾고, 커진 슬로우 로그를 보관하고 새로 시작합니다. 또 접속 이력만 남는 감사 로그를 켜고, 비밀번호 만료 정책을 서비스 계정만 빼고 적용하고, 행을 지우는 이벤트를 찾아 끄고, MyISAM 표를 InnoDB 로 바꿉니다.',
               'linux-db', '데이터베이스', 20, 90, '🛠️',
               [{"title": "mariadb-dump", "url": "https://mariadb.com/kb/en/mariadb-dump/"}, {"title": "서버 감사 플러그인", "url": "https://mariadb.com/kb/en/mariadb-audit-plugin/"},
                {"title": "ALTER USER (비밀번호 만료)", "url": "https://mariadb.com/kb/en/alter-user/"}, {"title": "ALTER TABLE ... ENGINE", "url": "https://mariadb.com/kb/en/alter-table/"}], 727)

# ---------------------------------------------------------------- 1 정의자 없는 복원
LEGACY = """-- MariaDB dump 10.19  Distrib 10.6, for debian-linux-gnu
/*!40101 SET @OLD_CHARACTER_SET_CLIENT=@@CHARACTER_SET_CLIENT */;
/*!40101 SET NAMES utf8mb4 */;
DROP TABLE IF EXISTS `members`;
CREATE TABLE `members` (`id` int(11) NOT NULL, `name` varchar(30) NOT NULL, `tier` varchar(10) NOT NULL, PRIMARY KEY (`id`)) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
INSERT INTO `members` VALUES (1,'kim','gold'),(2,'lee','silver'),(3,'park','gold');
DROP TABLE IF EXISTS `member_audit`;
CREATE TABLE `member_audit` (`id` int(11) NOT NULL AUTO_INCREMENT, `member_id` int(11) NOT NULL, PRIMARY KEY (`id`)) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
DELIMITER ;;
/*!50003 CREATE*/ /*!50017 DEFINER=`olduser`@`%`*/ /*!50003 TRIGGER `trg_members_ai` AFTER INSERT ON `members` FOR EACH ROW INSERT INTO member_audit (member_id) VALUES (NEW.id) */;;
DELIMITER ;
/*!50001 CREATE ALGORITHM=UNDEFINED */
/*!50013 DEFINER=`olduser`@`%` SQL SECURITY DEFINER */
/*!50001 VIEW `v_gold` AS select `members`.`id` AS `id`,`members`.`name` AS `name` from `members` where `members`.`tier` = 'gold' */;
DELIMITER ;;
CREATE DEFINER=`olduser`@`%` PROCEDURE `p_count`() READS SQL DATA BEGIN SELECT COUNT(*) FROM members; END ;;
CREATE DEFINER=`olduser`@`%` FUNCTION `f_label`(t VARCHAR(10)) RETURNS varchar(20) CHARSET utf8mb4 DETERMINISTIC RETURN CONCAT('T-', UPPER(t)) ;;
DELIMITER ;
-- Dump completed
"""
b.nt('복원은 성공했는데 뷰가 안 열린다: 옛 서버 계정이 없을 때',
     '옛 서버에서 뜬 덤프 `/srv/migrate/legacy_shop.sql` 을 새 서버의 `shop_new` 데이터베이스(없으니 새로 만드세요)에 복원하려 합니다. 표와 데이터뿐 아니라 **뷰, 프로시저, 함수, 트리거**가 들어 있습니다.\n\n복원 명령 자체는 오류 없이 끝나는데, 막상 뷰를 조회하거나 프로시저를 부르고 새 행을 넣으면 오류가 납니다. 옛 서버에서 이 객체들을 만든 계정 `olduser` 가 **새 서버에는 없고, 앞으로도 만들지 않습니다.** (아무나 접속할 수 있는 계정을 늘리고 싶지 않기 때문입니다.)\n\n`shop_new` 에서 표 데이터, 뷰 `v_gold`, 프로시저 `p_count`, 함수 `f_label`, 트리거가 모두 정상으로 동작하게 만드세요.',
     '오류 메시지가 가리키는 것은 데이터가 아니라 객체마다 적혀 있는 "누구 권한으로 실행하는가" 입니다. 덤프 파일을 읽어 그 부분을 찾아보세요.',
     "mariadb -e 'CREATE DATABASE shop_new'\nsed 's/DEFINER=`olduser`@`%`//' /srv/migrate/legacy_shop.sql | mariadb shop_new\nmariadb shop_new -e 'SELECT * FROM v_gold; CALL p_count(); SELECT f_label(\"abc\")'",
     base('', "mkdir -p /srv/migrate; " + put('/srv/migrate/legacy_shop.sql', LEGACY)),
     [chk('shop_new 의 표와 데이터가 원래대로 들어 있다', "[ \"$(mariadb -N -e \"SELECT CONCAT(COUNT(*),'/',SUM(id)) FROM shop_new.members\" 2>/dev/null)\" = 3/6 ] && mariadb -N -e 'SELECT COUNT(*) FROM shop_new.member_audit' >/dev/null 2>&1"),
      chk('읽기 계정이 뷰, 프로시저, 함수를 문제없이 쓴다',
          "a=$(mariadb -uchkro -N shop_new -e 'SELECT GROUP_CONCAT(id ORDER BY id) FROM v_gold' 2>/dev/null); b=$(mariadb -uchkro -N shop_new -e 'CALL p_count()' 2>/dev/null); c=$(mariadb -uchkro -N shop_new -e \"SELECT f_label('abc')\" 2>/dev/null); "
          "[ \"$a\" = 1,3 ] && [ \"$b\" = 3 ] && [ \"$c\" = T-ABC ]"),
      chk('새 회원을 넣으면 트리거가 감사 행을 남긴다',
          "mariadb -uchkdml shop_new -e \"INSERT INTO members VALUES (90,'tmp','x')\" >/dev/null 2>&1; r=$?; n=$(mariadb -uchkdml -N shop_new -e 'SELECT COUNT(*) FROM member_audit WHERE member_id=90' 2>/dev/null); "
          "mariadb -uchkdml shop_new -e 'DELETE FROM member_audit WHERE member_id=90; DELETE FROM members WHERE id=90' >/dev/null 2>&1; [ $r = 0 ] && [ \"$n\" = 1 ]"),
      chk('옛 서버의 계정을 새로 만들어 해결하지 않았다', "[ \"$(mariadb -N -e \"SELECT COUNT(*) FROM mysql.user WHERE user='olduser'\")\" = 0 ]")])

# ---------------------------------------------------------------- 2 max_allowed_packet
GEN_PL = r"""my $t = shift;
open(F, ">/srv/restore/docs.sql") or die;
print F "CREATE TABLE docs (id INT PRIMARY KEY, title VARCHAR(40), body LONGTEXT);\n";
print F "INSERT INTO docs VALUES (1,'readme','short note');\n";
print F "INSERT INTO docs VALUES (2,'manual','", $t, "A" x 20000000, "');\n";
close(F);
"""
PK_SH = ("mkdir -p /srv/restore; t=tok$(date +%s%N); echo $t > /var/tmp/.pk_tok; " + put('/var/tmp/.pk_gen.pl', GEN_PL) + "; perl /var/tmp/.pk_gen.pl $t; rm -f /var/tmp/.pk_gen.pl; md5sum /srv/restore/docs.sql > /var/tmp/.pk_sum")
b.nt('덤프를 복원하다 중간에 끊긴다: 큰 문서가 든 표',
     '`/srv/restore/docs.sql` 은 문서 표 `docs` 의 덤프입니다. `shop_restored` 데이터베이스(아직 없으니 새로 만드세요)에 복원하세요. (`mariadb shop_restored < /srv/restore/docs.sql`)\n\n그런데 복원이 도중에 끊기고 오류가 납니다. 파일이 깨진 것은 아니고, 마지막 문서 한 건이 아주 큽니다. **파일은 고치지 않고** 두 행이 모두 들어가게 만드세요. 서버를 재시작하지 않습니다.',
     '오류 메시지가 접속 시간 초과 때와 똑같이 보이지만 원인은 다릅니다. 서버가 한 번에 받을 수 있는 요청 한 건의 크기에는 한도가 있습니다. 바꾼 뒤 새로 여는 접속부터 적용되는 값입니다.',
     "mariadb -e 'SET GLOBAL max_allowed_packet = 67108864; CREATE DATABASE shop_restored'\nmariadb shop_restored < /srv/restore/docs.sql\nmariadb -N shop_restored -e 'SELECT id, LENGTH(body) FROM docs'",
     base('', PK_SH),
     [chk('작은 행과 큰 행, 두 행이 모두 들어 있다', "[ \"$(mariadb -N -e 'SELECT COUNT(*) FROM shop_restored.docs' 2>/dev/null)\" = 2 ] && [ \"$(mariadb -N -e \"SELECT title FROM shop_restored.docs WHERE id=1\" 2>/dev/null)\" = readme ]"),
      chk('큰 행이 한 글자도 잘리지 않았다',
          "t=$(cat /var/tmp/.pk_tok 2>/dev/null); [ -n \"$t\" ] && [ \"$(mariadb -N -e \"SELECT LENGTH(body) = 20000000 + LENGTH('$t') AND LEFT(body, LENGTH('$t')) = '$t' AND RIGHT(body, 5) = 'AAAAA' FROM shop_restored.docs WHERE id=2\" 2>/dev/null)\" = 1 ]"),
      chk('덤프 파일은 처음 그대로다', "md5sum -c /var/tmp/.pk_sum >/dev/null 2>&1")])

# ---------------------------------------------------------------- 3 wait_timeout
HB_SH_TEXT = """#!/bin/sh
# 야간 하트비트: 점검 조회, 잠시 다른 일(3초), 기록
{
  echo "SELECT COUNT(*) FROM shop.heartbeat;"
  sleep 3
  echo "INSERT INTO shop.heartbeat (note) VALUES ('nightly');"
  echo "SELECT 'recorded';"
} | mariadb -ucronjob -pCron_pw_2 -N
"""
HB_SETUP = """CREATE TABLE shop.heartbeat (id INT AUTO_INCREMENT PRIMARY KEY, note VARCHAR(20) NOT NULL) ENGINE=InnoDB;
CREATE USER 'cronjob'@'localhost' IDENTIFIED BY 'Cron_pw_2'; GRANT SELECT, INSERT ON shop.heartbeat TO 'cronjob'@'localhost';
"""
HB_SH = ("mkdir -p /opt/nightly; " + put('/opt/nightly/heartbeat.sh', HB_SH_TEXT) + "; md5sum /opt/nightly/heartbeat.sh > /var/tmp/.hb_sum; mariadb -e 'SET GLOBAL wait_timeout=2'")
b.nt('야간 스크립트가 중간에 접속을 잃는다: Server has gone away',
     '`/opt/nightly/heartbeat.sh` 는 DB 에 접속해 조회한 뒤, 잠시 다른 일(3초)을 하고, 같은 접속으로 한 줄을 기록합니다. 직접 실행해 보면 기록 단계에서 `Server has gone away` 로 실패합니다. 어제까지는 잘 됐고, 스크립트와 계정은 그대로입니다.\n\n**스크립트 파일은 고치지 않고** 이 스크립트가 끝까지 성공하도록 서버 쪽 설정을 바꾸세요. 서버를 재시작하지 않습니다.',
     '접속이 갑자기 끊긴 것이 아니라 서버가 한가한 접속을 정리했을 가능성을 의심해 보세요. 서버 변수 중 "아무 요청이 없는 시간" 에 관한 것을 찾아보세요. 이미 열려 있는 세션이 아니라 새로 맺는 접속에 적용됩니다.',
     "sh /opt/nightly/heartbeat.sh   # 2006 오류\nmariadb -N -e \"SHOW VARIABLES LIKE '%timeout%'\"\nmariadb -e 'SET GLOBAL wait_timeout = 600'\nsh /opt/nightly/heartbeat.sh   # recorded",
     base(HB_SETUP, HB_SH),
     [chk('야간 스크립트가 끝까지 성공하고 기록이 한 줄 늘어난다',
          "n0=$(mariadb -N -e 'SELECT COUNT(*) FROM shop.heartbeat'); sh /opt/nightly/heartbeat.sh >/var/tmp/.hb_out 2>&1 </dev/null; r=$?; n1=$(mariadb -N -e 'SELECT COUNT(*) FROM shop.heartbeat'); "
          "rm -f /var/tmp/.hb_out; [ $r = 0 ] && [ $((n1 - n0)) = 1 ]"),
      chk('스크립트 파일은 처음 그대로다', "md5sum -c /var/tmp/.hb_sum >/dev/null 2>&1")])

# ---------------------------------------------------------------- 4 슬로우 로그 보관
SLOW_OLD = """# Time: 261124  2:15:01
# User@Host: app[app] @ localhost []
# Thread_id: 41  Schema: shop  QC_hit: No
# Query_time: 4.201331  Lock_time: 0.000112  Rows_sent: 1  Rows_examined: 52000
SET timestamp=1795572901;
SELECT COUNT(*) FROM shop.orders WHERE note LIKE '%OLDTOK%';
# Time: 261124  2:40:17
# User@Host: report[report] @ localhost []
# Thread_id: 57  Schema: shop  QC_hit: No
# Query_time: 7.883014  Lock_time: 0.000090  Rows_sent: 12  Rows_examined: 91000
SET timestamp=1795574417;
SELECT customer_id, SUM(amount) FROM shop.orders GROUP BY customer_id /* OLDTOK */;
"""
SLOW_SH = ("mkdir -p /var/log/mysql/archive; " + put('/var/tmp/.slow_orig', SLOW_OLD) + "; t=$(date +%s); sed \"s/OLDTOK/OLD$t/\" /var/tmp/.slow_orig > /var/tmp/.slow_orig2; mv /var/tmp/.slow_orig2 /var/tmp/.slow_orig; "
           "cp /var/tmp/.slow_orig /var/log/mysql/slow-query.log; chown mysql:mysql /var/log/mysql/slow-query.log; chmod 660 /var/log/mysql/slow-query.log; "
           "mariadb -e \"SET GLOBAL long_query_time=1; SET GLOBAL slow_query_log_file='/var/log/mysql/slow-query.log'; SET GLOBAL slow_query_log=1\"")
b.nt('커진 슬로우 로그를 보관하고 새로 시작하기',
     '슬로우 쿼리 로그 `/var/log/mysql/slow-query.log` 가 쌓이기만 해서 매달 정리해야 합니다. 이번 달 기록은 지우지 말고 `/var/log/mysql/archive/` 폴더에 **보관**(파일 이름은 자유, 압축해도 됩니다)하고, 서버는 같은 경로 `/var/log/mysql/slow-query.log` 에 **새 파일로 다시 기록**하게 하세요.\n\n- 서버는 계속 켜 둔 채로 하고, 슬로우 로그 설정(켜짐, 경로)은 바꾸지 않습니다.\n- 보관한 파일에는 옛 기록이 **빠짐없이** 있어야 합니다.\n\n채점은 새로운 느린 쿼리를 하나 실행해, 그 기록이 원래 경로의 파일에만 들어가는지 봅니다.',
     '파일 이름을 바꾸는 것만으로 서버가 새 파일에 쓰기 시작하지는 않습니다. 서버가 로그 파일을 다시 열게 하는 방법이 따로 있습니다.',
     "mv /var/log/mysql/slow-query.log /var/log/mysql/archive/slow-202611.log\nmariadb -e 'FLUSH SLOW LOGS'\nls -l /var/log/mysql /var/log/mysql/archive",
     base('', SLOW_SH),
     [chk('옛 기록이 빠짐없이 보관 폴더에 있고, 원래 경로에는 남아 있지 않다',
          "n=$(wc -l < /var/tmp/.slow_orig); a=$(zcat -f /var/log/mysql/archive/* 2>/dev/null | grep -cFxf /var/tmp/.slow_orig); [ \"$n\" -gt 0 ] && [ \"$a\" -ge \"$n\" ] && ! grep -q 'OLD[0-9]' /var/log/mysql/slow-query.log 2>/dev/null"),
      chk('새 느린 쿼리가 원래 경로의 파일에만 기록된다',
          "t=$(date +%s%N); mariadb -e \"SELECT SLEEP(1.2), 'PRB$t'\" >/dev/null 2>&1; grep -qF \"PRB$t\" /var/log/mysql/slow-query.log 2>/dev/null && ! zcat -f /var/log/mysql/archive/* 2>/dev/null | grep -qF \"PRB$t\""),
      chk('슬로우 로그 설정은 그대로 켜져 있다', "[ \"$(mariadb -N -e 'SELECT @@global.slow_query_log, @@global.slow_query_log_file')\" = \"$(printf '1\\t/var/log/mysql/slow-query.log')\" ]")])

# ---------------------------------------------------------------- 5 감사 로그
AUD_RUN = ("t=$(date +%s%N); id=$(mariadb -uprobe -N -e \"SELECT CONNECTION_ID(), 'qtok$t'\" 2>/dev/null | cut -f1); "
           "mariadb -e \"CREATE DATABASE chk_aud$t; DROP DATABASE chk_aud$t\" >/dev/null 2>&1; sleep 0.3; f=/var/log/mysql/audit.log; ")
b.nt('누가 언제 접속했는지만 남기는 감사 로그',
     '보안 점검 때문에 **누가 언제 DB 에 접속했는지** 기록을 남기라는 요청이 왔습니다. 단, 사람들이 보낸 **SQL 문장 내용은 기록하면 안 됩니다.** (개인정보가 로그에 남기 때문입니다.)\n\n서버를 재시작하지 않고 접속 이력(접속과 접속 종료)이 `/var/log/mysql/audit.log` 에 쌓이게 만드세요. 이 서버에는 필요한 플러그인 파일이 이미 들어 있습니다.\n\n채점은 `probe` 계정으로 접속해 보고, 그 접속이 로그에 있는지와 문장 내용이 로그에 없는지를 봅니다.',
     '서버에 파일은 있지만 아직 켜지지 않은 감사용 플러그인이 있습니다. 설치한 뒤, 무엇을 기록할지(사건의 종류)와 어디에 기록할지, 켜기 순으로 정합니다.',
     "mariadb -e \"INSTALL SONAME 'server_audit'\"\nmariadb -e \"SET GLOBAL server_audit_events='CONNECT'\"\nmariadb -e \"SET GLOBAL server_audit_file_path='/var/log/mysql/audit.log'\"\nmariadb -e 'SET GLOBAL server_audit_logging=ON'\nmariadb -uprobe -e 'SELECT 1'; cat /var/log/mysql/audit.log",
     base("CREATE USER 'probe'@'localhost';\n"),
     [chk('probe 의 접속이 감사 로그에 기록된다', AUD_RUN + "[ -n \"$id\" ] && grep -q \",probe,[^,]*,$id,[0-9]*,CONNECT,\" $f 2>/dev/null"),
      chk('문장 내용(조회·구조 변경)은 로그에 남지 않는다', AUD_RUN + "[ -s $f ] && grep -q ',CONNECT,' $f && ! grep -q \"qtok$t\" $f && ! grep -q \"chk_aud$t\" $f")])

# ---------------------------------------------------------------- 6 비밀번호 만료 정책
PW_SETUP = """CREATE USER 'alice'@'localhost' IDENTIFIED BY 'Alice_pw_1'; CREATE USER 'bob'@'localhost' IDENTIFIED BY 'Bob_pw_1'; CREATE USER 'carol'@'localhost' IDENTIFIED BY 'Carol_pw_1'; CREATE USER 'svc'@'localhost' IDENTIFIED BY 'Svc_pw_4';
GRANT SELECT ON shop.* TO 'alice'@'localhost'; GRANT SELECT ON shop.* TO 'bob'@'localhost'; GRANT SELECT ON shop.* TO 'carol'@'localhost'; GRANT SELECT ON shop.* TO 'svc'@'localhost';
UPDATE mysql.global_priv SET priv=JSON_SET(priv,'$.password_last_changed',UNIX_TIMESTAMP()-200*86400) WHERE host='localhost' AND user IN ('alice','bob');
UPDATE mysql.global_priv SET priv=JSON_SET(priv,'$.password_last_changed',UNIX_TIMESTAMP()-300*86400) WHERE host='localhost' AND user='svc';
UPDATE mysql.global_priv SET priv=JSON_SET(priv,'$.password_last_changed',UNIX_TIMESTAMP()-10*86400) WHERE host='localhost' AND user='carol';
FLUSH PRIVILEGES;
"""
PWT = "mariadb -u%s -p%s -N -e 'SELECT 1' >/var/tmp/.pw_out 2>&1; r=$?; "
b.nt('비밀번호 90일 정책을 도입하되 서비스 계정만 빼기',
     '보안 정책으로 **모든 계정의 비밀번호는 90일마다 바꿔야** 합니다. 이 서버에는 사람 계정 `alice`, `bob`, `carol` 과 앱이 쓰는 서비스 계정 `svc` 가 있습니다. 앱은 비밀번호를 코드에 박아 두고 쓰므로 **`svc` 는 만료되어 앱이 멈추면 안 됩니다.** `svc` 의 비밀번호도 바꾸지 마세요.\n\n서버 전체에 90일 정책을 적용하되(서버를 재시작하지 않습니다) `svc` 만 만료에서 빼세요. 정책을 켜는 순간, 마지막으로 바꾼 지 90일이 지난 계정은 바로 만료됩니다.\n\n채점은 각 계정으로 로그인해 보고, 만료된 계정이 겪는 오류를 확인합니다.',
     '서버 전체의 기본 수명을 정하는 변수가 있고, 계정마다 그것을 따르지 않게 하는 옵션이 따로 있습니다. 정책을 켜기 전에 어떤 계정이 막힐지 먼저 생각해 보세요.',
     "mariadb -e \"ALTER USER 'svc'@'localhost' PASSWORD EXPIRE NEVER\"\nmariadb -e 'SET GLOBAL default_password_lifetime = 90'\nmariadb -usvc -pSvc_pw_4 -e 'SELECT 1'      # 되어야 함\nmariadb -ualice -pAlice_pw_1 -e 'SELECT 1'   # ERROR 1820",
     base(PW_SETUP),
     [chk('서비스 계정과 비밀번호를 최근에 바꾼 계정은 그대로 접속된다',
          (PWT % ('svc', 'Svc_pw_4')) + "r1=$r; " + (PWT % ('carol', 'Carol_pw_1')) + "r2=$r; rm -f /var/tmp/.pw_out; [ $r1 = 0 ] && [ $r2 = 0 ]"),
      chk('90일이 지난 사람 계정은 비밀번호를 바꾸기 전에는 쓸 수 없다',
          (PWT % ('alice', 'Alice_pw_1')) + "r1=$r; grep -q 1820 /var/tmp/.pw_out; g1=$?; " + (PWT % ('bob', 'Bob_pw_1')) + "r2=$r; grep -q 1820 /var/tmp/.pw_out; g2=$?; rm -f /var/tmp/.pw_out; [ $r1 -ne 0 ] && [ $r2 -ne 0 ] && [ $g1 = 0 ] && [ $g2 = 0 ]"),
      chk('서버 전체의 기본 수명이 90일이다', "[ \"$(mariadb -N -e 'SELECT @@global.default_password_lifetime')\" = 90 ]")])

# ---------------------------------------------------------------- 7 범인 이벤트
EV_SETUP = """CREATE TABLE shop.orders (id INT AUTO_INCREMENT PRIMARY KEY, status VARCHAR(10) NOT NULL, created_at DATETIME NOT NULL) ENGINE=InnoDB;
INSERT INTO shop.orders (status, created_at) VALUES ('PENDING', NOW() - INTERVAL 2 HOUR), ('PAID', NOW() - INTERVAL 1 DAY), ('PENDING', NOW() - INTERVAL 3 DAY), ('PAID', NOW());
CREATE TABLE shop.orders_archive (id INT PRIMARY KEY, status VARCHAR(10), created_at DATETIME) ENGINE=InnoDB;
CREATE TABLE shop.tmp_files (id INT AUTO_INCREMENT PRIMARY KEY, created_at DATETIME NOT NULL) ENGINE=InnoDB;
CREATE TABLE shop.carts (id INT AUTO_INCREMENT PRIMARY KEY, updated_at DATETIME NOT NULL) ENGINE=InnoDB;
CREATE TABLE shop.daily_stats (d DATE PRIMARY KEY, cnt INT) ENGINE=InnoDB;
CREATE EVENT shop.ev_ops_01 ON SCHEDULE EVERY 1 MINUTE STARTS NOW() + INTERVAL 1 MINUTE COMMENT 'orders rollup' DO REPLACE INTO shop.daily_stats SELECT CURDATE(), COUNT(*) FROM shop.orders;
CREATE EVENT shop.ev_ops_02 ON SCHEDULE EVERY 1 MINUTE STARTS NOW() + INTERVAL 1 MINUTE COMMENT 'orders temp files' DO DELETE FROM shop.tmp_files WHERE created_at < NOW() - INTERVAL 1 DAY;
CREATE EVENT shop.ev_ops_03 ON SCHEDULE EVERY 1 MINUTE STARTS NOW() + INTERVAL 1 MINUTE COMMENT 'temp files cleanup' DO DELETE FROM shop.orders WHERE status = 'PENDING' AND created_at < NOW() - INTERVAL 1 HOUR;
CREATE EVENT shop.ev_ops_04 ON SCHEDULE EVERY 1 DAY STARTS NOW() + INTERVAL 1 DAY COMMENT 'orders archive purge' DO DELETE FROM shop.orders_archive WHERE created_at < NOW() - INTERVAL 400 DAY;
CREATE EVENT shop.ev_ops_05 ON SCHEDULE EVERY 1 MINUTE STARTS NOW() + INTERVAL 1 MINUTE COMMENT 'cart cleanup' DO DELETE FROM shop.carts WHERE updated_at < NOW() - INTERVAL 30 DAY;
"""
EVSNAP = "mariadb -N -e \"SELECT event_name, MD5(CONCAT(event_definition, interval_value, interval_field, IFNULL(event_comment,''))) FROM information_schema.events WHERE event_schema='shop' ORDER BY 1\""
EV_SH = ("mariadb -e 'SET GLOBAL event_scheduler=ON'; for i in $(seq 1 20); do [ \"$(mariadb -N -e 'SELECT @@event_scheduler')\" = ON ] && break; sleep 0.3; done; " + EVSNAP + " > /var/tmp/.ev_ref")
b.nt('주문이 1분마다 사라진다: 범인 이벤트 찾아 끄기',
     '`shop.orders` 에서 결제 전(`PENDING`) 주문이 **1분마다** 조금씩 사라진다는 제보가 있습니다. 이 서버에는 여러 팀이 만든 예약 이벤트(`shop` 안에 5개)가 돌고 있고, 누가 만들었는지 기록이 없습니다. 이벤트에 붙은 설명(comment)은 믿을 수 없습니다.\n\n`orders` 의 행을 지우는 이벤트를 찾아 **지우지 말고 꺼 두세요**(나중에 원인을 조사해야 합니다). 다른 이벤트는 계속 돌아야 하고, 이벤트 내용은 바꾸지 않으며, 이벤트 스케줄러 자체도 끄지 않습니다.',
     '이벤트 목록(이름·주기·설명)만으로는 무엇을 하는지 알 수 없습니다. 이벤트가 실제로 실행하는 문장 본문을 볼 수 있는 방법을 찾아보세요. 끄는 것과 지우는 것은 다릅니다.',
     "mariadb -N -e \"SELECT event_name, event_definition FROM information_schema.events WHERE event_schema='shop'\"\nmariadb -e 'ALTER EVENT shop.ev_ops_03 DISABLE'\nmariadb -e 'SHOW EVENTS FROM shop'",
     base(EV_SETUP, EV_SH),
     [chk('orders 를 지우던 이벤트가 꺼진 채로 남아 있다', "[ \"$(mariadb -N -e \"SELECT status FROM information_schema.events WHERE event_schema='shop' AND event_name='ev_ops_03'\")\" = DISABLED ]"),
      chk('다른 이벤트 네 개는 모두 켜져 있다', "[ \"$(mariadb -N -e \"SELECT COUNT(*) FROM information_schema.events WHERE event_schema='shop' AND event_name<>'ev_ops_03' AND status='ENABLED'\")\" = 4 ]"),
      chk('이벤트 내용과 주기는 바뀌지 않았고 스케줄러는 계속 켜져 있다',
          EVSNAP + " > /var/tmp/.ev_now; cmp -s /var/tmp/.ev_now /var/tmp/.ev_ref; r=$?; rm -f /var/tmp/.ev_now; [ $r = 0 ] && [ \"$(mariadb -N -e 'SELECT @@global.event_scheduler')\" = ON ]")])

# ---------------------------------------------------------------- 8 엔진 변환
ENG_SETUP = """CREATE DATABASE crm; CREATE DATABASE inventory;
CREATE TABLE shop.customers (id INT AUTO_INCREMENT PRIMARY KEY, name VARCHAR(30)) ENGINE=MyISAM;
INSERT INTO shop.customers (name) VALUES ('kim'),('lee'),('park'),('choi');
CREATE TABLE shop.orders (id INT AUTO_INCREMENT PRIMARY KEY, customer_id INT, amount INT) ENGINE=InnoDB;
INSERT INTO shop.orders (customer_id, amount) VALUES (1,100),(2,200),(1,300);
CREATE TABLE shop.session_cache (k VARCHAR(20) PRIMARY KEY, v VARCHAR(20)) ENGINE=MEMORY;
INSERT INTO shop.session_cache VALUES ('a','1'),('b','2');
CREATE TABLE crm.contacts (id INT AUTO_INCREMENT PRIMARY KEY, email VARCHAR(40), KEY k_email (email)) ENGINE=MyISAM;
INSERT INTO crm.contacts (email) VALUES ('a@example.com'),('b@example.com'),('c@example.com'),('d@example.com'),('e@example.com');
CREATE TABLE inventory.stock_moves (id BIGINT AUTO_INCREMENT PRIMARY KEY, sku VARCHAR(20), qty INT) ENGINE=MyISAM;
INSERT INTO inventory.stock_moves (sku, qty) VALUES ('s-1',5),('s-2',-3),('s-1',2),('s-3',9),('s-2',1),('s-3',-4);
CREATE TABLE inventory.items (id INT AUTO_INCREMENT PRIMARY KEY, sku VARCHAR(20)) ENGINE=InnoDB;
INSERT INTO inventory.items (sku) VALUES ('s-1'),('s-2'),('s-3');
"""
ENG_TABLES = "shop.customers shop.orders shop.session_cache crm.contacts inventory.stock_moves inventory.items"
SYSQ = "SELECT table_schema, table_name, engine FROM information_schema.tables WHERE table_type='BASE TABLE' AND table_schema IN ('mysql') ORDER BY 1,2,3"
ENG_SH = ("for t in " + ENG_TABLES + "; do echo \"$t $(mariadb -N -e \"SELECT COUNT(*) FROM $t\")\"; done > /var/tmp/.eng_ref; "
          "mariadb -N -e \"" + SYSQ + "\" > /var/tmp/.eng_sys")
b.nt('서버에 남은 MyISAM 표를 전부 InnoDB 로',
     '서버 점검에서 **MyISAM 표**가 남아 있다는 지적을 받았습니다(갑자기 꺼지면 깨질 수 있고, 트랜잭션도 안 됩니다). `shop` 뿐 아니라 이 서버의 **모든 사용자 데이터베이스**에서 MyISAM 표를 찾아 **InnoDB 로 바꾸세요.** 데이터는 그대로여야 합니다.\n\n- `shop.session_cache` 는 일부러 `MEMORY` 로 만든 캐시 표이니 그대로 둡니다.\n- 서버 내부 데이터베이스(`mysql` 등)의 표는 건드리지 않습니다.\n- 어떤 데이터베이스에 어떤 표가 있는지는 알려 드리지 않습니다. 서버에게 물어보세요.',
     '서버가 가진 표 목록 정보에는 표마다 쓰는 엔진도 들어 있습니다. 많은 표를 일일이 쓰기보다, 그 정보로 변경 문장을 만들어 내는 방법을 생각해 보세요.',
     "mariadb -N -e \"SELECT CONCAT('ALTER TABLE \\`',table_schema,'\\`.\\`',table_name,'\\` ENGINE=InnoDB;') FROM information_schema.tables WHERE engine='MyISAM' AND table_schema NOT IN ('mysql','information_schema','performance_schema','sys')\" > /tmp/conv.sql\ncat /tmp/conv.sql\nmariadb < /tmp/conv.sql\nmariadb -N -e \"SELECT table_schema, table_name, engine FROM information_schema.tables WHERE table_schema IN ('shop','crm','inventory')\"",
     base(ENG_SETUP, ENG_SH),
     [chk('사용자 데이터베이스의 표가 모두 InnoDB 다(의도한 캐시 표 제외)',
          "[ \"$(mariadb -N -e \"SELECT COUNT(*) FROM information_schema.tables WHERE table_type='BASE TABLE' AND table_schema NOT IN ('mysql','information_schema','performance_schema','sys') AND engine NOT IN ('InnoDB','MEMORY')\")\" = 0 ] && "
          "[ \"$(mariadb -N -e \"SELECT COUNT(*) FROM information_schema.tables WHERE table_schema IN ('shop','crm','inventory') AND table_type='BASE TABLE' AND engine='InnoDB'\")\" = 5 ]"),
      chk('캐시 표는 MEMORY 로 남아 있다', "[ \"$(mariadb -N -e \"SELECT engine FROM information_schema.tables WHERE table_schema='shop' AND table_name='session_cache'\")\" = MEMORY ]"),
      chk('모든 표의 행 수가 그대로다', "for t in " + ENG_TABLES + "; do echo \"$t $(mariadb -N -e \"SELECT COUNT(*) FROM $t\" 2>/dev/null)\"; done > /var/tmp/.eng_now; cmp -s /var/tmp/.eng_now /var/tmp/.eng_ref; r=$?; rm -f /var/tmp/.eng_now; [ $r = 0 ]"),
      chk('서버 내부 데이터베이스의 표는 건드리지 않았다', "mariadb -N -e \"" + SYSQ + "\" > /var/tmp/.eng_now; cmp -s /var/tmp/.eng_now /var/tmp/.eng_sys; r=$?; rm -f /var/tmp/.eng_now; [ $r = 0 ]")])

# ---------------------------------------------------------------- 퀴즈
b.choice('MyISAM 표가 갑자기 꺼진 서버에서 위험한 이유',
         '전원 문제로 MariaDB 서버가 갑자기 꺼졌다가 다시 켜졌습니다. 같은 상황에서 InnoDB 표는 대부분 알아서 복구되는데, MyISAM 표는 "깨졌다(crashed)" 는 표시가 남고 수리가 필요한 경우가 있습니다. 가장 알맞은 이유는 무엇일까요?',
         '두 엔진이 쓰던 중이던 변경을 어떻게 기록해 두는지를 떠올려 보세요.',
         ['변경을 기록해 둔 복구용 로그가 없어서, 꺼진 순간의 표가 어중간해질 수 있다',
          '표 파일을 한 번에 한 접속만 열 수 있어서, 재시작해도 파일이 잠겨 있다',
          '인덱스를 메모리에만 두고 디스크에 쓰지 않아서, 재시작하면 사라진다',
          '표 전체에 읽기 잠금을 걸어 두어서, 꺼질 때 그 잠금이 영구히 남는다'], 0,
         'InnoDB 는 redo/undo 로그로 완료된 변경을 다시 적용하고 끝나지 않은 변경은 되돌려 시작 때 스스로 복구합니다. MyISAM 은 그런 로그와 트랜잭션이 없어, 쓰던 도중 꺼지면 데이터 파일과 인덱스 파일이 어긋난 채 남을 수 있고 `mariadb-check` 같은 수리가 필요합니다. 파일을 한 접속만 여는 것도, 인덱스를 메모리에만 두는 것도 아닙니다.')
b.fill('서버 전체 비밀번호 수명 정책 확인하기',
       '서버 전체에 적용된 비밀번호 만료 주기(일 수)를 확인하려 합니다. 이 서버의 변수 이름은 `default_password_` 로 시작합니다. 명령을 완성하세요.',
       '주기를 정하는 변수입니다. 계정별로 따로 정한 값이 아니라 서버 기본값입니다.',
       "SELECT @@global.default_password_{0}", ['lifetime', 'expire', 'days', 'interval', 'policy'], [0],
       '`default_password_lifetime` 이 서버 기본 만료 주기(일)이고 0 이면 만료가 없습니다. 계정마다 `PASSWORD EXPIRE` 옵션으로 이 값을 따르지 않게 할 수 있습니다. 나머지 이름의 변수는 없습니다.')
b.order('MyISAM 표를 InnoDB 로 바꾸는 작업 순서',
        '서버 곳곳의 MyISAM 표를 InnoDB 로 바꾸려 합니다. 무엇을 바꿀지 모른 채 시작하면 안 되고, 되돌릴 수단 없이 표를 바꾸면 안 됩니다. 또 모든 표를 한꺼번에 바꾸기 전에 하나로 먼저 시험해 보고, 그 결과를 확인한 뒤에 나머지를 진행합니다. 알맞은 순서로 놓으세요.',
        '표를 바꾸는 작업은 되돌리기 어렵습니다. 바꾸기 전에 필요한 것과 바꾼 뒤에 필요한 것을 나누어 보세요.',
        ['바꾼 표의 엔진과 행 수를 원래와 견줘 확인한다', '대상 표들을 덤프로 백업해 둔다', '가장 작은 표 하나만 ALTER TABLE ... ENGINE=InnoDB 로 먼저 바꿔 본다', 'information_schema.tables 로 InnoDB 가 아닌 표를 찾아 목록을 만든다', '나머지 표도 같은 방식으로 바꾼다'], [3, 1, 2, 0, 4],
        '대상 목록 확인 → 백업 → 작은 표 하나로 시험 → 엔진과 행 수 확인 → 나머지 전체 변환 순서입니다. 목록 없이 시작하면 빠뜨리는 표가 생기고, 백업 없이 ALTER 를 하면 문제가 났을 때 되돌릴 방법이 없습니다. 시험 결과를 확인하지 않고 전체를 바꾸면 문제를 한꺼번에 키웁니다.')

if __name__ == '__main__':
    preview(b)
