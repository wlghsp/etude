import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1370: 시스템 설계 단원 91(여러 고객사 나눠 쓰기) 쉬운 실습 — 퀴즈 876 바로 뒤에 둔다. 실습 4개 + 객관식 1 + 빈칸 1(emit 은 형식 3종 이상).
# 근거: 2026-12-16 Jiho "분야별로 실습 세트들의 빈틈 채우기 작업 하자 아직 공개안한 분야들이 빈틈 작업 한적은 없으니",
#   규칙(2026-12-02) "퀴즈로 배웠으면 실습을 해주는 구조". 876 의 주제 가운데 단원 안 실습(877·1072·1252)이 다루지 않은 것:
#   계약이 끝난 고객사의 데이터가 어느 표에 있는지 찾고(876:4·7), 외래 키 순서대로 지운 뒤 0행을 증명하고, 고객사별 키를 없애 백업 속 데이터를 읽을 수 없게
#   만들고(876:4 의 정답), 고객사 → DB 를 코드 대신 목록 표로 찾기(876:1).
#   876:2(500개 DB 스키마 변경)는 1072:3, 876:3(주소의 고객사 ID)은 877:2, 876:5(흩어진 사용량)는 1072:4 에 이미 실습이 있어 다루지 않는다.
# 겹침 점검(2026-12-16): 분야(시스템 설계) 전체 실습 문제 제목 288개와 new_sets·migrations 를 고객사/tenant, 지우/삭제, AES_ENCRYPT, 암호화 키,
#   information_schema.columns, ACCOUNT LOCK, tenant_db/route 로 grep.
#   - 1252:3(큰 고객사를 전용 DB 로 옮기기): 데이터 옮기기와 외래 키 복사다. 여기 4번은 옮긴 뒤 앱이 어느 DB 로 갈지를 코드가 아닌 표에서 찾는 일이다.
#   - 1072:1(고객사 전용 뷰·계정)·1072:2(한 고객사만 되살리기)·1057:1(월 파티션 지우기)·1081:5(소프트 삭제 전파): 고객사 하나를 모든 표에서 지우고 증명하는 일은 없다.
#   - 707:8(ACCOUNT LOCK + KILL USER): 접근 막기는 이미 있어 넣지 않았다. AES_ENCRYPT 를 쓰는 실습은 분야 전체에 없다.
#   - 747·963·1001(일반 외래 키·삭제 순서): DB 분야의 외래 키 기초다. 여기는 tenant 열이 없는 자식 표까지 따라가 한 고객사만 지우는 데 쓴다.
# 샌드박스 linux-db(MariaDB 10.6, DBUP 의 mysqld_safe 로 띄움, 바이너리 로그 꺼짐). 학습자는 root. 고객사·행 수·키는 실행마다 무작위.
#   기대값은 /var/tmp/.lab_* (위협 모델 안, 1252 와 같음).
#   3번 키 남음 검사는 셸·mariadb 기록(*_history)은 뺀다. 키를 손으로 붙여 넣은 학습자가 기록 때문에 실패하지 않게(리뷰 권고). 파일 사본은 그대로 잡는다.
#   자식 행의 부모는 seq % 부모수 + 1 로 고른다. (seq * 7) % np 처럼 곱하면 np 가 7 의 배수일 때 한 고객사에 작업이 0개가 되어 setup 이 실패했다(verify 3회 중 1회).

def put(path, text):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"

def setup(body):
    return (DBUP + "; umask 022; rm -rf /srv/lab /srv/keys /srv/app /srv/backup /var/tmp/.lab_* /tmp/*.txt /tmp/*.sql; mkdir -p /srv/lab; "
            "for d in $(mariadb -N -e \"SHOW DATABASES LIKE 't\\_%'\"); do mariadb -e \"DROP DATABASE $d\"; done; "
            "mariadb -e 'DROP DATABASE IF EXISTS saas; DROP DATABASE IF EXISTS catalog; DROP DATABASE IF EXISTS restore_check; CREATE DATABASE saas'; "
            + put('/var/tmp/.lab_s.sh', 'set -e\numask 022\ncd /srv/lab\n' + body) + "; sh /var/tmp/.lab_s.sh; rc=$?; rm -f /var/tmp/.lab_s.sh; [ $rc = 0 ]")

def rnd(lo, span):
    return f"$(( $(od -An -tu2 -N2 /dev/urandom | tr -d ' ') % {span} + {lo} ))"

def same(sql, f, db='saas'):
    return f'[ "$(mariadb -N {db} -e "{sql}" 2>/dev/null)" = "$(cat {f})" ]'

# ---- 1·2 공통: 고객사 넷이 같이 쓰는 saas. tasks·comments 에는 tenant 열이 없고, files 는 열 이름이 owner_tenant 다
SAAS = (f"nu={rnd(40, 30)}\nnp={rnd(20, 15)}\nnt={rnd(120, 80)}\nnc={rnd(200, 120)}\nnf={rnd(30, 20)}\nna={rnd(60, 40)}\nfx={rnd(0, 2)}\n" + r'''t=$(printf 'acme\nbeta\ngamma\ndelta\n' | shuf -n1)
echo $t > /srv/lab/churned.txt
mariadb saas -e "
CREATE TABLE plans (code VARCHAR(10) PRIMARY KEY, seats INT NOT NULL) ENGINE=InnoDB;
INSERT INTO plans VALUES ('free', 3), ('team', 20), ('biz', 200);
CREATE TABLE users (id INT PRIMARY KEY, tenant VARCHAR(20) NOT NULL, email VARCHAR(60) NOT NULL, KEY (tenant)) ENGINE=InnoDB;
INSERT INTO users SELECT seq, ELT(seq % 4 + 1, 'acme', 'beta', 'gamma', 'delta'), CONCAT('user', seq, '@example.com') FROM seq_1_to_$nu;
CREATE TABLE projects (id INT PRIMARY KEY, tenant VARCHAR(20) NOT NULL, name VARCHAR(40) NOT NULL, KEY (tenant)) ENGINE=InnoDB;
INSERT INTO projects SELECT seq, ELT(seq % 4 + 1, 'acme', 'beta', 'gamma', 'delta'), CONCAT('proj-', seq) FROM seq_1_to_$np;
CREATE TABLE tasks (id INT PRIMARY KEY, project_id INT NOT NULL, title VARCHAR(60) NOT NULL,
  CONSTRAINT fk_tasks_project FOREIGN KEY (project_id) REFERENCES projects (id)) ENGINE=InnoDB;
INSERT INTO tasks SELECT seq, seq % $np + 1, CONCAT('task-', seq) FROM seq_1_to_$nt;
CREATE TABLE comments (id INT PRIMARY KEY, task_id INT NOT NULL, body VARCHAR(100) NOT NULL,
  CONSTRAINT fk_comments_task FOREIGN KEY (task_id) REFERENCES tasks (id)) ENGINE=InnoDB;
INSERT INTO comments SELECT seq, seq % $nt + 1, CONCAT('comment-', seq) FROM seq_1_to_$nc;
CREATE TABLE files (id INT PRIMARY KEY, owner_tenant VARCHAR(20) NOT NULL, path VARCHAR(100) NOT NULL, uploaded_by INT NOT NULL,
  CONSTRAINT fk_files_user FOREIGN KEY (uploaded_by) REFERENCES users (id)) ENGINE=InnoDB;
INSERT INTO files SELECT f.seq, u.tenant, CONCAT('/files/', u.tenant, '/', f.seq, '.pdf'), u.id FROM seq_1_to_$nf f JOIN users u ON u.id = f.seq % $nu + 1;
CREATE TABLE audit_log (id INT PRIMARY KEY, tenant VARCHAR(20) NOT NULL, action VARCHAR(40) NOT NULL, KEY (tenant)) ENGINE=InnoDB;
INSERT INTO audit_log SELECT seq, ELT(seq % 4 + 1, 'acme', 'beta', 'gamma', 'delta'), ELT(seq % 3 + 1, 'login', 'export', 'invite') FROM seq_1_to_$na;"
# 절반은 그 고객사의 파일이 없다(목록에 files 가 빠지는 경우)
[ $fx = 0 ] && mariadb saas -e "DELETE FROM files WHERE owner_tenant = '$t'"
mariadb -N saas -e "
SELECT 'audit_log', COUNT(*) FROM audit_log WHERE tenant = '$t'
UNION ALL SELECT 'comments', COUNT(*) FROM comments c JOIN tasks k ON k.id = c.task_id JOIN projects p ON p.id = k.project_id WHERE p.tenant = '$t'
UNION ALL SELECT 'files', COUNT(*) FROM files WHERE owner_tenant = '$t'
UNION ALL SELECT 'projects', COUNT(*) FROM projects WHERE tenant = '$t'
UNION ALL SELECT 'tasks', COUNT(*) FROM tasks k JOIN projects p ON p.id = k.project_id WHERE p.tenant = '$t'
UNION ALL SELECT 'users', COUNT(*) FROM users WHERE tenant = '$t'" | awk '$2 > 0' | tr '\t' ' ' > /var/tmp/.lab_where
mariadb -N saas -e "
SELECT COUNT(*), SUM(CRC32(CONCAT_WS('|', id, tenant, email))) FROM users WHERE tenant <> '$t';
SELECT COUNT(*), SUM(CRC32(CONCAT_WS('|', id, tenant, name))) FROM projects WHERE tenant <> '$t';
SELECT COUNT(*), SUM(CRC32(CONCAT_WS('|', k.id, k.project_id, k.title))) FROM tasks k JOIN projects p ON p.id = k.project_id WHERE p.tenant <> '$t';
SELECT COUNT(*), SUM(CRC32(CONCAT_WS('|', c.id, c.task_id, c.body))) FROM comments c JOIN tasks k ON k.id = c.task_id JOIN projects p ON p.id = k.project_id WHERE p.tenant <> '$t';
SELECT COUNT(*), SUM(CRC32(CONCAT_WS('|', id, owner_tenant, path, uploaded_by))) FROM files WHERE owner_tenant <> '$t';
SELECT COUNT(*), SUM(CRC32(CONCAT_WS('|', id, tenant, action))) FROM audit_log WHERE tenant <> '$t';
SELECT COUNT(*), SUM(seats) FROM plans;" > /var/tmp/.lab_others
[ $(wc -l < /var/tmp/.lab_where) -ge 5 ]
''')
OTHERS = ('t=$(cat /srv/lab/churned.txt); [ "$(mariadb -N saas -e "'
          "SELECT COUNT(*), SUM(CRC32(CONCAT_WS('|', id, tenant, email))) FROM users WHERE tenant <> '$t'; "
          "SELECT COUNT(*), SUM(CRC32(CONCAT_WS('|', id, tenant, name))) FROM projects WHERE tenant <> '$t'; "
          "SELECT COUNT(*), SUM(CRC32(CONCAT_WS('|', k.id, k.project_id, k.title))) FROM tasks k JOIN projects p ON p.id = k.project_id WHERE p.tenant <> '$t'; "
          "SELECT COUNT(*), SUM(CRC32(CONCAT_WS('|', c.id, c.task_id, c.body))) FROM comments c JOIN tasks k ON k.id = c.task_id JOIN projects p ON p.id = k.project_id WHERE p.tenant <> '$t'; "
          "SELECT COUNT(*), SUM(CRC32(CONCAT_WS('|', id, owner_tenant, path, uploaded_by))) FROM files WHERE owner_tenant <> '$t'; "
          "SELECT COUNT(*), SUM(CRC32(CONCAT_WS('|', id, tenant, action))) FROM audit_log WHERE tenant <> '$t'; "
          'SELECT COUNT(*), SUM(seats) FROM plans;" 2>/dev/null)" = "$(cat /var/tmp/.lab_others)" ]')
def norm(f):
    return f'"$(grep . {f} 2>/dev/null | tr -s " \\t" "  " | sed "s/^ //; s/ $//")"'

b = SetBuilder(1370, '고객사 나눠 쓰기 첫 실습: 계약이 끝난 고객사의 데이터 찾기·지우기·증명, 키를 없애 백업까지 못 읽게, 고객사 → DB 목록 표',
               '계약이 끝난 고객사의 데이터를 진짜 MariaDB 에서 정리합니다. 고객사 열이 없는 자식 표까지 따라가 어디에 몇 행이 있는지 찾고, 외래 키 순서대로 지운 뒤 0행을 증명합니다. '
               '고객사별 키로 암호화한 데이터는 키를 없애 백업 속 사본까지 읽을 수 없게 만들고, 고객사가 어느 DB 를 쓰는지는 코드 대신 목록 표에서 찾게 바꿉니다.',
               'linux-db', '시스템 설계', 91, 0, '🏢',
               [{"title": "MariaDB: Information Schema COLUMNS Table", "url": "https://mariadb.com/kb/en/information-schema-columns-table/"},
                {"title": "MariaDB: Foreign Keys", "url": "https://mariadb.com/kb/en/foreign-keys/"},
                {"title": "MariaDB: AES_ENCRYPT", "url": "https://mariadb.com/kb/en/aes_encrypt/"},
                {"title": "AWS SaaS Lens: Tenant offboarding", "url": "https://docs.aws.amazon.com/wellarchitected/latest/saas-lens/saas-lens.html"}], 1370)
b.use_case = '계약이 끝난 고객사의 데이터를 빠짐없이 찾아 지우고 증명하며, 백업 속 사본과 고객사별 DB 위치까지 정리할 수 있어요.'

# ---------------------------------------------------------------- 1 어디에 있나
b.nt('계약이 끝난 고객사의 데이터가 어느 표에 몇 행 있는지 찾기',
     '`saas` 데이터베이스는 고객사 `acme`·`beta`·`gamma`·`delta` 가 같이 씁니다. 계약이 끝난 고객사 이름은 `/srv/lab/churned.txt` 에 있습니다. 지우기 전에 먼저 **그 고객사의 데이터가 어디에 몇 행 있는지** 목록을 만듭니다.\n\n'
     '- 고객사 열 이름이 모든 표에서 `tenant` 인 것은 아닙니다.\n'
     '- `tasks`, `comments` 처럼 고객사 열이 **없는** 표도 있습니다. 이런 표는 외래 키로 이어진 부모 표를 따라가야 어느 고객사의 행인지 알 수 있습니다.\n'
     '- `plans` 처럼 고객사와 상관없는 공용 표도 있습니다.\n\n'
     '그 고객사의 행이 **1개 이상 있는 표만**, 한 줄에 `표이름 행수` 로 **표 이름 순서대로** `/tmp/where.txt` 에 쓰세요.',
     '열 이름은 `SELECT table_name, column_name FROM information_schema.columns WHERE table_schema = \'saas\' AND column_name LIKE \'%tenant%\'` 로 찾고, '
     '고객사 열이 없는 표는 `SHOW CREATE TABLE tasks\\G` 의 `FOREIGN KEY ... REFERENCES` 를 보고 부모와 `JOIN` 해서 셉니다(`comments → tasks → projects`).',
     "t=$(cat /srv/lab/churned.txt)\n"
     "mariadb saas -e \"SELECT table_name, column_name FROM information_schema.columns WHERE table_schema = 'saas' AND column_name LIKE '%tenant%'\"\n"
     "mariadb saas -e \"SELECT table_name, column_name, referenced_table_name FROM information_schema.key_column_usage WHERE table_schema = 'saas' AND referenced_table_name IS NOT NULL\"\n"
     "mariadb -N saas -e \"\n"
     "  SELECT 'audit_log', COUNT(*) FROM audit_log WHERE tenant = '$t'\n"
     "  UNION ALL SELECT 'comments', COUNT(*) FROM comments c JOIN tasks k ON k.id = c.task_id JOIN projects p ON p.id = k.project_id WHERE p.tenant = '$t'\n"
     "  UNION ALL SELECT 'files', COUNT(*) FROM files WHERE owner_tenant = '$t'\n"
     "  UNION ALL SELECT 'projects', COUNT(*) FROM projects WHERE tenant = '$t'\n"
     "  UNION ALL SELECT 'tasks', COUNT(*) FROM tasks k JOIN projects p ON p.id = k.project_id WHERE p.tenant = '$t'\n"
     "  UNION ALL SELECT 'users', COUNT(*) FROM users WHERE tenant = '$t'\" | awk '$2 > 0' > /tmp/where.txt\ncat /tmp/where.txt\n\n"
     "# 'tenant 열이 있는 표' 만 보면 자식 표와 이름이 다른 열을 놓친다. 지우기 전 목록이 곧 나중에 낼 삭제 확인서의 범위다",
     setup(SAAS),
     [chk('목록이 맞다', f'[ {norm("/tmp/where.txt")} = "$(cat /var/tmp/.lab_where)" ]'),
      chk('데이터는 아직 그대로다', OTHERS + ' && [ "$(mariadb -N saas -e "SELECT COUNT(*) FROM users WHERE tenant = \'$t\'")" -gt 0 ]')])

# ---------------------------------------------------------------- 2 지우고 증명
FKS = "SELECT COUNT(*) FROM information_schema.referential_constraints WHERE constraint_schema = 'saas'"
LEFT = ("t=$(cat /srv/lab/churned.txt); [ \"$(mariadb -N saas -e \""
        "SELECT (SELECT COUNT(*) FROM users WHERE tenant = '$t') + (SELECT COUNT(*) FROM projects WHERE tenant = '$t') "
        "+ (SELECT COUNT(*) FROM files WHERE owner_tenant = '$t') + (SELECT COUNT(*) FROM audit_log WHERE tenant = '$t') "
        "+ (SELECT COUNT(*) FROM tasks WHERE project_id NOT IN (SELECT id FROM projects)) "
        "+ (SELECT COUNT(*) FROM comments WHERE task_id NOT IN (SELECT id FROM tasks)) "
        "+ (SELECT COUNT(*) FROM files WHERE uploaded_by NOT IN (SELECT id FROM users))\" 2>/dev/null)\" = 0 ]")
b.nt('계약이 끝난 고객사의 데이터를 지우고 0행을 증명하기',
     '앞 문제와 같은 `saas` 에서, `/srv/lab/churned.txt` 의 고객사 데이터를 **모든 표에서** 지우세요. 다른 고객사의 행과 공용 표 `plans` 는 그대로 둡니다.\n\n'
     '- 외래 키는 끄지 마세요(`FOREIGN_KEY_CHECKS=0` 금지). 자식 행이 남아 있으면 부모 행이 지워지지 않으니, **자식 표부터** 지웁니다.\n'
     '- 다 지운 뒤 삭제 확인서에 붙일 증명을 `/tmp/proof.txt` 에 쓰세요. 지우기 전 그 고객사의 행이 있던 표마다 한 줄씩 `표이름 남은행수` 를 **표 이름 순서대로** 적습니다(남은 행수는 지운 뒤 다시 센 값).',
     '어느 표에 있었는지는 앞 문제처럼 찾습니다. 지우는 순서는 `SHOW CREATE TABLE 표` 의 `FOREIGN KEY ... REFERENCES 부모표` 를 보고, 다른 표가 가리키는 표일수록 나중에 지웁니다. '
     '고객사 열이 없는 표는 `DELETE c FROM comments c JOIN tasks k ON ... JOIN projects p ON ... WHERE p.tenant = ...` 처럼 부모와 이어서 지웁니다. 증명은 지운 뒤 같은 세기 쿼리를 다시 돌린 결과입니다.',
     "t=$(cat /srv/lab/churned.txt)\n"
     "COUNT=\"SELECT 'audit_log', COUNT(*) FROM audit_log WHERE tenant = '$t'\n"
     "  UNION ALL SELECT 'comments', COUNT(*) FROM comments c JOIN tasks k ON k.id = c.task_id JOIN projects p ON p.id = k.project_id WHERE p.tenant = '$t'\n"
     "  UNION ALL SELECT 'files', COUNT(*) FROM files WHERE owner_tenant = '$t'\n"
     "  UNION ALL SELECT 'projects', COUNT(*) FROM projects WHERE tenant = '$t'\n"
     "  UNION ALL SELECT 'tasks', COUNT(*) FROM tasks k JOIN projects p ON p.id = k.project_id WHERE p.tenant = '$t'\n"
     "  UNION ALL SELECT 'users', COUNT(*) FROM users WHERE tenant = '$t'\"\n"
     "mariadb -N saas -e \"$COUNT\" | awk '$2 > 0 {print $1}' > /tmp/had.txt\n"
     "mariadb saas -e \"START TRANSACTION;\n"
     "  DELETE c FROM comments c JOIN tasks k ON k.id = c.task_id JOIN projects p ON p.id = k.project_id WHERE p.tenant = '$t';\n"
     "  DELETE k FROM tasks k JOIN projects p ON p.id = k.project_id WHERE p.tenant = '$t';\n"
     "  DELETE FROM projects WHERE tenant = '$t';\n"
     "  DELETE FROM files WHERE owner_tenant = '$t';\n"
     "  DELETE FROM users WHERE tenant = '$t';\n"
     "  DELETE FROM audit_log WHERE tenant = '$t';\n  COMMIT;\"\n"
     "mariadb -N saas -e \"$COUNT\" | grep -wFf /tmp/had.txt > /tmp/proof.txt\ncat /tmp/proof.txt\n\n"
     "# 외래 키를 끄고 부모부터 지우면 고객사 열이 없는 자식 행이 주인 없이 남아 아무도 못 찾는다. 증명은 '지웠다' 는 말이 아니라 지운 뒤 다시 센 0 이다",
     setup(SAAS),
     [chk('그 고객사의 행이 어느 표에도 남지 않았다', LEFT),
      chk('다른 고객사의 행과 공용 표는 그대로다', OTHERS),
      chk('외래 키가 그대로 있다', f'[ "$(mariadb -N -e "{FKS}")" = 3 ]'),
      chk('증명 파일이 지우기 전 목록의 표마다 0 이다',
          f'[ {norm("/tmp/proof.txt")} = "$(awk \'{{print $1, 0}}\' /var/tmp/.lab_where)" ]')])

# ---------------------------------------------------------------- 3 키를 없애 백업까지 못 읽게
S3 = setup(f"t=$(printf 'acme\\nbeta\\ngamma\\n' | shuf -n1)\n" + r'''echo $t > /srv/lab/churned.txt
mkdir -p /srv/keys /srv/app/keycache /srv/backup
mariadb saas -e "CREATE TABLE notes (id INT PRIMARY KEY, tenant VARCHAR(20) NOT NULL, body_enc VARBINARY(255) NOT NULL, KEY (tenant)) ENGINE=InnoDB"
id=0
for x in acme beta gamma; do
  head -c 18 /dev/urandom | base64 | tr '+/' 'xy' > /srv/keys/$x.key
  cp /srv/keys/$x.key /srv/app/keycache/$x.key
  n=$(( $(od -An -tu2 -N2 /dev/urandom | tr -d ' ') % 20 + 8 ))
  k=$(cat /srv/keys/$x.key)
  mariadb saas -e "INSERT INTO notes SELECT $id + seq, '$x', AES_ENCRYPT(CONCAT('$x note ', seq), '$k') FROM seq_1_to_$n"
  id=$((id + 100))
  echo "$x $n" >> /var/tmp/.lab_counts
done
chmod 600 /srv/keys/*.key /srv/app/keycache/*.key
mariadb-dump saas notes > /srv/backup/saas-notes-2026-12-01.sql
cat /srv/keys/$t.key > /var/tmp/.lab_key
awk -v t=$t '{print $1, ($1 == t) ? 0 : $2}' /var/tmp/.lab_counts > /var/tmp/.lab_shred
mariadb -N saas -e "SELECT COUNT(*), SUM(CRC32(CONCAT_WS('|', id, tenant, HEX(body_enc)))) FROM notes WHERE tenant <> '$t'" > /var/tmp/.lab_keep
sha256sum /srv/keys/*.key /srv/app/keycache/*.key | grep -v "/$t.key" > /var/tmp/.lab_keysum
''')
NOKEY = ('k=$(cat /var/tmp/.lab_key); [ -n "$k" ] && ! grep -rqsF --exclude=".lab_*" --exclude="*_history" "$k" /srv /root /tmp /home /etc /var/tmp /var/backups 2>/dev/null')
b.nt('고객사별 키를 없애 백업 속 데이터까지 읽을 수 없게 하기',
     '`saas.notes` 의 메모 본문(`body_enc`)은 고객사마다 다른 키로 암호화되어 있습니다(`AES_ENCRYPT(본문, 키)`, 읽을 때는 `AES_DECRYPT(body_enc, 키)`). '
     '키는 DB 밖의 키 저장소 `/srv/keys/고객사.key` 에 있고, 앱 서버가 빠르게 쓰려고 `/srv/app/keycache/` 에 사본을 둡니다. '
     '`/srv/backup/` 의 백업은 90일 보관 규칙 때문에 고치거나 지울 수 없습니다.\n\n'
     '계약이 끝난 고객사(`/srv/lab/churned.txt`)에 대해:\n\n'
     '1. `notes` 에서 그 고객사의 행을 지웁니다.\n'
     '2. 그 고객사의 키를 **어디에도 남지 않게** 없앱니다. 다른 고객사의 키는 그대로 둡니다.\n'
     '3. 백업을 새 데이터베이스 `restore_check` 에 복원하고, **지금 남아 있는 키 파일**로 고객사마다 복호화되는 행 수를 세어 `/tmp/shred.txt` 에 `고객사 행수` 로 고객사 이름 순서대로 쓰세요(키가 없는 고객사는 0).\n\n'
     '백업 파일은 고치지 않습니다.',
     '복원은 `mariadb -e "CREATE DATABASE restore_check"; mariadb restore_check < 백업파일`. 복호화되는지는 `AES_DECRYPT(body_enc, \'키\') IS NOT NULL` 로 셉니다. '
     '키의 사본이 어디 있는지는 설명에 나온 두 폴더를 `ls` 로 보고, 남았는지는 `grep -rlF "$(cat 키파일)" /srv` 처럼 키 내용으로 찾아 확인합니다(키를 지우기 전에 값을 변수에 담아 두세요).',
     "t=$(cat /srv/lab/churned.txt); k=$(cat /srv/keys/$t.key)\n"
     "mariadb saas -e \"DELETE FROM notes WHERE tenant = '$t'\"\n"
     "rm -f /srv/keys/$t.key /srv/app/keycache/$t.key\n"
     "grep -rlF \"$k\" /srv; unset k          # 아무것도 안 나와야 한다\n"
     "mariadb -e 'CREATE DATABASE restore_check'\nmariadb restore_check < /srv/backup/saas-notes-2026-12-01.sql\n"
     ": > /tmp/shred.txt\n"
     "for x in $(mariadb -N restore_check -e 'SELECT DISTINCT tenant FROM notes ORDER BY tenant'); do\n"
     "  if [ -f /srv/keys/$x.key ]; then\n"
     "    n=$(mariadb -N restore_check -e \"SELECT COUNT(*) FROM notes WHERE tenant = '$x' AND AES_DECRYPT(body_enc, '$(cat /srv/keys/$x.key)') IS NOT NULL\")\n"
     "  else n=0; fi\n  echo \"$x $n\" >> /tmp/shred.txt\ndone\ncat /tmp/shred.txt\n\n"
     "# 백업은 DB 전체 단위라 한 고객사만 골라 지울 수 없다. 고객사마다 다른 키로 암호화해 두고 그 키를 없애면, 백업 속 사본은 남아도 아무도 읽을 수 없다(crypto-shredding). "
     "키가 백업에 함께 들어가거나 사본이 한 곳이라도 남으면 소용없다",
     S3,
     [chk('그 고객사의 메모는 지우고 다른 고객사의 메모는 그대로다',
          't=$(cat /srv/lab/churned.txt); [ "$(mariadb -N saas -e "SELECT COUNT(*) FROM notes WHERE tenant = \'$t\'")" = 0 ] && '
          + same("SELECT COUNT(*), SUM(CRC32(CONCAT_WS('|', id, tenant, HEX(body_enc)))) FROM notes WHERE tenant <> '$t'", '/var/tmp/.lab_keep')),
      chk('그 고객사의 키가 어디에도 남지 않았다', NOKEY),
      chk('다른 고객사의 키와 사본은 그대로다', 'sha256sum -c --quiet /var/tmp/.lab_keysum >/dev/null 2>&1'),
      chk('백업을 restore_check 에 복원했다',
          '[ "$(mariadb -N restore_check -e "SELECT COUNT(*) FROM notes" 2>/dev/null)" = "$(awk \'{s+=$2} END{print s}\' /var/tmp/.lab_counts)" ]'),
      chk('고객사별로 복호화되는 행 수가 맞다', f'[ {norm("/tmp/shred.txt")} = "$(cat /var/tmp/.lab_shred)" ]')])

# ---------------------------------------------------------------- 4 고객사 → DB 목록 표
APP4 = ("#!/bin/sh\n# 사용: invoices.sh 고객사  → \"청구서건수 합계\"\n"
        "case \"$1\" in\n  omega) db=t_omega ;;\n  *) db=saas ;;\nesac\n"
        "mariadb -N \"$db\" -e \"SELECT COUNT(*), COALESCE(SUM(amount), 0) FROM invoices WHERE tenant = '$1'\" | tr '\\t' ' '\n")
INV = "CREATE TABLE invoices (id INT AUTO_INCREMENT PRIMARY KEY, tenant VARCHAR(20) NOT NULL, amount INT NOT NULL, KEY (tenant)) ENGINE=InnoDB"
S4 = setup(r'''mkdir -p /srv/app
''' + put('/srv/app/invoices.sh', APP4) + r'''
chmod +x /srv/app/invoices.sh
for d in saas t_omega t_beta; do mariadb -e "CREATE DATABASE IF NOT EXISTS $d"; mariadb $d -e "''' + INV + r'''"; done
fill() { n=$(( $(od -An -tu2 -N2 /dev/urandom | tr -d ' ') % 30 + 10 )); mariadb $1 -e "INSERT INTO invoices (tenant, amount) SELECT '$2', seq * $3 % 900 + 100 FROM seq_1_to_$n"; }
fill saas acme 7; fill saas gamma 11; fill saas delta 13; fill t_omega omega 17
# beta 는 어제 t_beta 로 옮겼다. 옮긴 뒤 t_beta 에 새 청구서가 더 들어왔고, saas 에는 옮기기 전의 옛 행이 아직 남아 있다(정리는 다음 주)
fill saas beta 19; mariadb t_beta -e "INSERT INTO invoices (tenant, amount) SELECT tenant, amount FROM saas.invoices WHERE tenant = 'beta'"; fill t_beta beta 23
for x in acme gamma delta; do echo "$x saas"; done > /var/tmp/.lab_map; echo "beta t_beta" >> /var/tmp/.lab_map; echo "omega t_omega" >> /var/tmp/.lab_map
while read x d; do echo "$x $(mariadb -N $d -e "SELECT COUNT(*), SUM(amount) FROM invoices WHERE tenant = '$x'" | tr '\t' ' ')"; done < /var/tmp/.lab_map > /var/tmp/.lab_inv
''')
ALL4 = ('r=0; while read x c s; do [ "$(sh /srv/app/invoices.sh $x 2>/dev/null | tr -s " \\t" "  " | sed "s/^ //; s/ $//")" = "$c $s" ] || r=1; done < /var/tmp/.lab_inv; [ $r = 0 ]')
NEW4 = ('z=zz$(od -An -tu2 -N2 /dev/urandom | tr -d " "); n=$(( $(od -An -tu2 -N2 /dev/urandom | tr -d " ") % 20 + 3 )); '
        'mariadb -e "CREATE DATABASE t_$z; USE t_$z; CREATE TABLE t_$z.' + INV.replace('CREATE TABLE ', '') + '; '
        'INSERT INTO t_$z.invoices (tenant, amount) SELECT \'$z\', seq FROM seq_1_to_$n; '
        'INSERT INTO catalog.tenant_db (tenant, db_name) VALUES (\'$z\', \'t_$z\')" 2>/dev/null; '
        'o=$(sh /srv/app/invoices.sh $z 2>/dev/null | tr -s " \\t" "  " | sed "s/^ //; s/ $//"); '
        'mariadb -e "DELETE FROM catalog.tenant_db WHERE tenant = \'$z\'; DROP DATABASE t_$z" 2>/dev/null; '
        '[ "$o" = "$n $(( n * (n + 1) / 2 ))" ]')
b.nt('고객사가 쓰는 DB 를 코드 대신 목록 표에서 찾기',
     '`/srv/app/invoices.sh 고객사` 는 그 고객사의 청구서 건수와 합계를 보여 줍니다. 어느 고객사가 어느 DB 를 쓰는지가 **스크립트 안의 `case` 문**에 적혀 있어서, '
     '고객사를 옮길 때마다 코드를 고쳐 배포해야 합니다. 어제 `beta` 를 전용 DB `t_beta` 로 옮겼는데 코드를 아직 못 고쳐서, `beta` 는 `saas` 에 남은 옛 행을 보고 있습니다.\n\n'
     '1. `catalog` 데이터베이스에 표 `tenant_db (tenant VARCHAR(20) PRIMARY KEY, db_name VARCHAR(64) NOT NULL)` 를 만들고 지금 고객사 다섯 곳을 넣으세요: '
     '`acme`·`gamma`·`delta` → `saas`, `omega` → `t_omega`, `beta` → `t_beta`.\n'
     '2. `invoices.sh` 가 DB 를 이 표에서 찾게 고치세요. 스크립트 안에 고객사 이름이나 `t_...` DB 이름이 남으면 안 됩니다.\n'
     '3. 표에 **없는** 고객사를 물으면 아무것도 출력하지 말고 0 이 아닌 종료 코드로 끝나야 합니다(엉뚱하게 `saas` 를 보면 안 됩니다).\n\n'
     '채점은 표에 새 고객사와 새 DB 를 넣어 보고, 코드를 고치지 않아도 그 DB 를 읽는지 봅니다.',
     '`db=$(mariadb -N -e "SELECT db_name FROM catalog.tenant_db WHERE tenant = \'$1\'")` 로 찾고, `[ -n "$db" ] || exit 1` 로 빈 값을 막습니다. '
     '그 뒤의 조회는 지금처럼 `mariadb -N "$db" -e ...` 입니다.',
     "mariadb -e \"CREATE DATABASE catalog;\n"
     "  CREATE TABLE catalog.tenant_db (tenant VARCHAR(20) PRIMARY KEY, db_name VARCHAR(64) NOT NULL);\n"
     "  INSERT INTO catalog.tenant_db VALUES ('acme', 'saas'), ('gamma', 'saas'), ('delta', 'saas'), ('omega', 't_omega'), ('beta', 't_beta')\"\n"
     "cat > /srv/app/invoices.sh <<'EOF'\n#!/bin/sh\n# 사용: invoices.sh 고객사  → \"청구서건수 합계\"\n"
     "db=$(mariadb -N -e \"SELECT db_name FROM catalog.tenant_db WHERE tenant = '$1'\")\n"
     "[ -n \"$db\" ] || { echo \"알 수 없는 고객사: $1\" >&2; exit 1; }\n"
     "mariadb -N \"$db\" -e \"SELECT COUNT(*), COALESCE(SUM(amount), 0) FROM invoices WHERE tenant = '$1'\" | tr '\\t' ' '\nEOF\n"
     "for x in acme beta gamma delta omega nosuch; do echo \"$x: $(sh /srv/app/invoices.sh $x)\"; done\n\n"
     "# 고객사 → DB 를 표에 두면 옮기기는 행 하나를 바꾸는 일이 된다. 실제 서비스는 이 표를 몇 초씩 캐시하고, 옮기는 동안에는 그 고객사의 쓰기를 잠시 막는다",
     S4,
     [chk('목록 표에 다섯 고객사가 맞게 들어 있다',
          '[ "$(mariadb -N -e "SELECT tenant, db_name FROM catalog.tenant_db WHERE tenant IN (\'acme\',\'beta\',\'gamma\',\'delta\',\'omega\') ORDER BY tenant" 2>/dev/null | tr "\\t" " ")" = "$(sort /var/tmp/.lab_map)" ]'),
      chk('다섯 고객사의 청구서를 제 DB 에서 읽는다', ALL4),
      chk('표에 새로 넣은 고객사도 코드 수정 없이 읽는다', NEW4),
      chk('표에 없는 고객사는 아무것도 내지 않고 실패한다',
          'o=$(sh /srv/app/invoices.sh nosuch$(od -An -tu2 -N2 /dev/urandom | tr -d " ") 2>/dev/null); rc=$?; [ $rc != 0 ] && [ -z "$o" ]'),
      chk('스크립트에 고객사 이름과 전용 DB 이름이 없다', '[ -f /srv/app/invoices.sh ] && ! grep -qwE "acme|beta|gamma|delta|omega|t_omega|t_beta" /srv/app/invoices.sh')])

b.choice('외래 키 검사를 끄고 부모 표부터 지웠다',
         '한 고객사를 빨리 지우려고 `SET FOREIGN_KEY_CHECKS = 0` 을 한 뒤 `projects` 에서 그 고객사의 행부터 지웠습니다. `tasks` 와 `comments` 에는 고객사 열이 없습니다(외래 키 기본값, `ON DELETE` 지정 없음). 무슨 일이 생길까요?',
         '외래 키 검사를 끄면 DB 가 무엇을 하지 않게 되는지 생각해 보세요.',
         ['그 고객사의 작업과 댓글이 부모 없이 남아 고객사로 더는 찾을 수 없다',
          'DB 가 그 프로젝트에 딸린 작업과 댓글까지 자동으로 함께 지워 준다',
          '자식 행이 남아 있으니 DB 가 projects 의 삭제를 오류로 거절해 멈춘다',
          '외래 키를 따라가 다른 고객사의 작업과 댓글까지 잘못 지워지게 된다'], 0,
         '검사를 끄면 DB 는 부모가 사라져도 자식 행을 그대로 둡니다. 고객사 열이 없는 `tasks`·`comments` 는 부모 `projects` 를 따라가야만 어느 고객사의 것인지 알 수 있으니, '
         '부모가 지워진 뒤에는 그 고객사의 데이터인지 알 길이 없는 행으로 남습니다. 자동으로 함께 지우는 것은 `ON DELETE CASCADE` 를 건 경우뿐이고, '
         '삭제를 거절하는 것은 검사가 켜져 있을 때의 동작입니다. 다른 고객사의 행이 지워지지는 않습니다.')

b.fill('고객사 열이 들어 있는 표 찾기',
       '`saas` 의 모든 표에서 이름에 `tenant` 가 들어간 열(`tenant`, `owner_tenant` 등)을 찾으려 합니다. 빈칸을 고르세요.',
       '`%` 는 "아무 글자나 몇 개든" 을 뜻하는 와일드카드입니다.',
       "SELECT table_name, column_name FROM information_schema.columns WHERE table_schema = 'saas' AND column_name {0} '%tenant%'",
       ['LIKE', '=', 'IN', '<>'], [0],
       '`LIKE \'%tenant%\'` 는 앞뒤에 무엇이 붙든 `tenant` 가 들어 있는 이름을 찾습니다. `=` 는 글자 그대로 `%tenant%` 인 열만 찾아 아무것도 나오지 않고, '
       '`IN` 은 목록과 정확히 같은 값을, `<>` 는 그 반대를 찾습니다. 다만 이름에 tenant 가 없는 자식 표(`tasks` 등)는 이 쿼리로 안 잡히니 외래 키를 따로 따라가야 합니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    1: EX + '''cat /srv/lab/churned.txt

# 고객사 열이 있는 표와, 외래 키로 이어진 표를 찾는다
mariadb saas -e "SELECT table_name, column_name FROM information_schema.columns WHERE table_schema = 'saas' AND column_name LIKE '%tenant%'"
mariadb saas -e "SELECT table_name, column_name, referenced_table_name FROM information_schema.key_column_usage WHERE table_schema = 'saas' AND referenced_table_name IS NOT NULL"

# 고객사 열이 있는 표를 센다. files 만 열 이름이 owner_tenant 다
mariadb saas -e "SELECT COUNT(*) AS audit_log FROM audit_log WHERE tenant = 'gamma'; SELECT COUNT(*) AS files FROM files WHERE owner_tenant = 'gamma'; SELECT COUNT(*) AS projects FROM projects WHERE tenant = 'gamma'; SELECT COUNT(*) AS users FROM users WHERE tenant = 'gamma'"

# 고객사 열이 없는 tasks 와 comments 는 부모 표를 따라가 센다
mariadb saas -e "SELECT COUNT(*) AS tasks FROM tasks k JOIN projects p ON p.id = k.project_id WHERE p.tenant = 'gamma'"
mariadb saas -e "SELECT COUNT(*) AS comments FROM comments c JOIN tasks k ON k.id = c.task_id JOIN projects p ON p.id = k.project_id WHERE p.tenant = 'gamma'"

# 1개 이상 나온 표만 이름 순서대로 적는다
printf 'audit_log 19\\ncomments 70\\nfiles 8\\nprojects 8\\ntasks 31\\nusers 12\\n\\n' > /tmp/where.txt

# 'tenant 열이 있는 표' 만 보면 자식 표와 이름이 다른 열을 놓친다. 지우기 전 목록이 곧 나중에 낼 삭제 확인서의 범위다''',
    2: EX + '''# 지우기 전에 어느 표에 있는지 센다. 이 파일은 데이터를 지운 뒤 다시 셀 때도 쓴다
cat > /tmp/count.sql <<'EOF'
SELECT COUNT(*) AS audit_log FROM audit_log WHERE tenant = 'acme';
SELECT COUNT(*) AS comments FROM comments c JOIN tasks k ON k.id = c.task_id JOIN projects p ON p.id = k.project_id WHERE p.tenant = 'acme';
SELECT COUNT(*) AS files FROM files WHERE owner_tenant = 'acme';
SELECT COUNT(*) AS projects FROM projects WHERE tenant = 'acme';
SELECT COUNT(*) AS tasks FROM tasks k JOIN projects p ON p.id = k.project_id WHERE p.tenant = 'acme';
SELECT COUNT(*) AS users FROM users WHERE tenant = 'acme';
EOF
mariadb saas < /tmp/count.sql

# 자식 표부터 지운다: comments, tasks, projects 순서이고, files 는 users 보다 먼저다. audit_log 는 이어진 표가 없어 아무 때나 지워도 된다
mariadb saas -e "DELETE c FROM comments c JOIN tasks k ON k.id = c.task_id JOIN projects p ON p.id = k.project_id WHERE p.tenant = 'acme'"
mariadb saas -e "DELETE k FROM tasks k JOIN projects p ON p.id = k.project_id WHERE p.tenant = 'acme'"
mariadb saas -e "DELETE FROM projects WHERE tenant = 'acme'; DELETE FROM files WHERE owner_tenant = 'acme'; DELETE FROM users WHERE tenant = 'acme'; DELETE FROM audit_log WHERE tenant = 'acme'"

# 다시 세어 모두 0 인지 보고, 지우기 전에 1개 이상 있던 표만 적는다
mariadb saas < /tmp/count.sql
printf 'audit_log 0\\ncomments 0\\nfiles 0\\nprojects 0\\ntasks 0\\nusers 0\\n\\n' > /tmp/proof.txt

# 외래 키를 끄고 부모부터 지우면 고객사 열이 없는 자식 행이 주인 없이 남아 아무도 못 찾는다. 증명은 '지웠다' 는 말이 아니라 지운 뒤 다시 센 0 이다''',
    3: EX + '''cat /srv/lab/churned.txt; ls /srv/keys /srv/app/keycache

# 1. 떠난 고객사의 행을 지운다
mariadb saas -e "DELETE FROM notes WHERE tenant = 'gamma'"

# 2. 키를 변수에 담아 둔 뒤 두 폴더에서 지우고, 같은 내용이 남은 파일이 있는지 찾는다. 아무것도 안 나와야 한다
k=$(cat /srv/keys/gamma.key)
rm /srv/keys/gamma.key /srv/app/keycache/gamma.key
grep -rlF "$k" /srv; unset k

# 3. 백업을 새 데이터베이스에 복원하고, 키가 남은 고객사마다 읽히는 행을 센다
mariadb -e 'CREATE DATABASE restore_check'
mariadb restore_check < /srv/backup/saas-notes-2026-12-01.sql
mariadb restore_check -e "SELECT COUNT(*) FROM notes WHERE tenant = 'acme' AND AES_DECRYPT(body_enc, '$(cat /srv/keys/acme.key)') IS NOT NULL"
mariadb restore_check -e "SELECT COUNT(*) FROM notes WHERE tenant = 'beta' AND AES_DECRYPT(body_enc, '$(cat /srv/keys/beta.key)') IS NOT NULL"

# 나온 수를 고객사 이름 순서로 적는다. 키가 없는 gamma 는 0 이다
printf 'acme 17\\nbeta 21\\ngamma 0\\n' > /tmp/shred.txt; cat /tmp/shred.txt

# 백업은 DB 전체 단위라 한 고객사만 골라 지울 수 없다. 고객사마다 다른 키로 암호화해 두고 그 키를 없애면, 백업 속 사본은 남아도 아무도 읽을 수 없다(crypto-shredding). 키가 백업에 함께 들어가거나 사본이 한 곳이라도 남으면 소용없다''',
    4: '''mariadb -e "CREATE DATABASE catalog;
  CREATE TABLE catalog.tenant_db (tenant VARCHAR(20) PRIMARY KEY, db_name VARCHAR(64) NOT NULL);
  INSERT INTO catalog.tenant_db VALUES ('acme', 'saas'), ('gamma', 'saas'), ('delta', 'saas'), ('omega', 't_omega'), ('beta', 't_beta')"

# 코드에 적힌 고객사 목록 대신 방금 만든 표에서 DB 이름을 찾는다. 없는 고객사면 오류로 끝낸다
```edit /srv/app/invoices.sh
 # 사용: invoices.sh 고객사  → "청구서건수 합계"
-case "$1" in
-  omega) db=t_omega ;;
-  *) db=saas ;;
-esac
+db=$(mariadb -N -e "SELECT db_name FROM catalog.tenant_db WHERE tenant = '$1'")
+[ -n "$db" ] || { echo "알 수 없는 고객사: $1" >&2; exit 1; }
 mariadb -N "$db" -e "SELECT COUNT(*), COALESCE(SUM(amount), 0) FROM invoices WHERE tenant = '$1'" | tr '\\t' ' '
```

for x in acme beta gamma delta omega nosuch; do echo "$x: $(sh /srv/app/invoices.sh $x)"; done

# 고객사 → DB 를 표에 두면 옮기기는 행 하나를 바꾸는 일이 된다. 실제 서비스는 이 표를 몇 초씩 캐시하고, 옮기는 동안에는 그 고객사의 쓰기를 잠시 막는다''',
})

if __name__ == '__main__':
    preview(b)
