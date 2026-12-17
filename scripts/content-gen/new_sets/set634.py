import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 634: InnoDB 핵심 설정과 물리 백업. 근거: docs/research/content_gap_2026-11-19/gap_db.md 권장 6(mariadb-backup·binlog 정리), 권장 8(InnoDB 핵심 설정)
# 선행: 513(버퍼 풀을 지표로 살핌), 559(VARIABLES 와 STATUS), 508(binlog PITR). 버퍼 풀 온라인 변경·읽기 전용 변수·내구성 설정·.ibd 파일은 MariaDB 10.6 에서 직접 확인했다(2026-11-24).
# mariadb-backup 은 DB 실습 이미지에 없어 절차와 원리를 문제로 다룬다.

RESET = DBUP + "; mariadb -e 'SET GLOBAL innodb_buffer_pool_size=134217728; SET GLOBAL innodb_flush_log_at_trx_commit=1; DROP DATABASE IF EXISTS shop' >/dev/null 2>&1; rm -f /tmp/*.txt"
SHOP = RESET + "; mariadb -e 'CREATE DATABASE shop; CREATE TABLE shop.orders (id INT AUTO_INCREMENT PRIMARY KEY, amount INT NOT NULL) ENGINE=InnoDB'"

V = lambda name: f"mariadb -N -e 'SELECT @@{name}'"

b = SetBuilder(634, 'InnoDB 핵심 설정과 물리 백업: 버퍼 풀 크기, 재시작이 필요한 설정, 커밋 내구성, 테이블별 파일, mariadb-backup 절차',
               'InnoDB 의 성능과 안전은 몇 가지 설정이 좌우합니다. 버퍼 풀 크기를 읽고 서버를 멈추지 않고 바꾸고, 실행 중에 바꿀 수 없는 설정을 알아보고, 커밋할 때 디스크에 얼마나 확실히 남길지(내구성)를 바꿔 보고, 테이블마다 따로 생기는 데이터 파일을 찾습니다. 큰 DB 를 빠르게 백업하는 물리 백업(mariadb-backup)의 절차도 익힙니다.',
               'linux-db', '데이터베이스', 20, 999, '⚙️',
               [{"title": "InnoDB 시스템 변수", "url": "https://mariadb.com/kb/en/innodb-system-variables/"}, {"title": "InnoDB 버퍼 풀", "url": "https://mariadb.com/kb/en/innodb-buffer-pool/"}, {"title": "mariadb-backup 개요", "url": "https://mariadb.com/kb/en/mariabackup-overview/"}], 11)

b.nt('버퍼 풀 크기 읽기', 'InnoDB 는 자주 읽는 데이터와 인덱스를 메모리의 **버퍼 풀**에 올려 둡니다. 지금 서버의 `innodb_buffer_pool_size` 를 **MB 단위 정수**로 `/tmp/bp.txt` 에 저장하세요. (값은 바이트 단위로 나옵니다)',
     '설정값은 `SELECT @@변수이름` 으로 읽습니다. 1MB 는 1024×1024 바이트입니다.',
     "mariadb -N -e 'SELECT @@innodb_buffer_pool_size'\nmariadb -N -e 'SELECT @@innodb_buffer_pool_size DIV 1024 DIV 1024' > /tmp/bp.txt\ncat /tmp/bp.txt\n\n# DB 전용 서버라면 보통 메모리의 50~70% 를 준다. 기본값 128MB 는 운영에는 대개 작다",
     RESET, [chk('저장한 값이 맞다', '[ "$(tr -d "[:space:]" < /tmp/bp.txt)" = "$(( $(' + V('innodb_buffer_pool_size') + ') / 1048576 ))" ]')])

b.nt('서버를 멈추지 않고 버퍼 풀 늘리기', '버퍼 풀이 작아 디스크 읽기가 많습니다. 서버를 다시 시작하지 않고 `innodb_buffer_pool_size` 를 **256MB** 로 늘리세요. 바꾼 뒤 크기 조정이 끝났다는 상태 메시지를 `/tmp/resize.txt` 에 저장하세요. (`Innodb_buffer_pool_resize_status`)',
     '전역 설정을 바꾸는 SET 문을 쓰고, 값은 바이트로 줍니다. 크기 조정 상태는 STATUS 에서 읽습니다.',
     "mariadb -e 'SET GLOBAL innodb_buffer_pool_size = 256*1024*1024'\nsleep 2\nmariadb -N -e \"SHOW GLOBAL STATUS LIKE 'Innodb_buffer_pool_resize_status'\" > /tmp/resize.txt\ncat /tmp/resize.txt\n\n# 크기는 innodb_buffer_pool_chunk_size(기본 128MB)의 배수로 맞춰진다. SET GLOBAL 은 재시작하면 사라지므로 설정 파일에도 적어야 한다",
     RESET, [chk('버퍼 풀이 256MB 다', '[ "$(' + V('innodb_buffer_pool_size') + ')" = 268435456 ]'),
             chk('크기 조정이 끝났다는 메시지를 저장했다', 'grep -q "Completed resizing" /tmp/resize.txt')])

b.nt('실행 중에 바꿀 수 없는 설정', '쓰기가 많아 redo 로그 파일(`innodb_log_file_size`)도 키우려 합니다(이 서버는 MariaDB 10.6 입니다). 2번처럼 `SET GLOBAL` 로 256MB 로 바꿔 보고, 그 **오류 메시지**를 `/tmp/err.txt` 에 저장하세요.',
     '2번과 같은 방법으로 실행하되, 표준 오류를 파일로 보내세요.',
     "mariadb -e 'SET GLOBAL innodb_log_file_size = 256*1024*1024' 2> /tmp/err.txt\ncat /tmp/err.txt\n\n# 읽기 전용 변수는 설정 파일([mariadb] 절)에 적고 서버를 다시 시작해야 바뀐다. 어떤 변수가 실행 중에 바뀌는지는 문서의 Dynamic 항목으로 확인한다. innodb_log_file_size 는 10.9 부터 실행 중에도 바뀐다",
     RESET, [chk('읽기 전용이라는 오류를 저장했다', 'grep -q "read only variable" /tmp/err.txt'),
             chk('값은 바뀌지 않았다', '[ "$(' + V('innodb_log_file_size') + ')" != 268435456 ]')])

b.nt('대량 적재 동안 커밋 내구성 낮추기', '`innodb_flush_log_at_trx_commit` 은 커밋마다 redo 로그를 디스크에 얼마나 확실히 남길지 정합니다(1 = 커밋마다 디스크에 기록, 2 = 커밋마다 OS 까지만 넘기고 디스크 기록은 1초마다). 한 번만 하는 대량 적재를 빠르게 하려고 **2** 로 낮추세요. 그다음 `shop.orders` 에 행 1000개를 넣으세요(`amount` 는 아무 값). 적재가 끝나면 설정을 **다시 1** 로 되돌리세요.',
     '전역 설정을 바꾸는 SET 문을 쓰세요. 행 1000개는 `seq` 로 INSERT 문을 만들어 한 번에 넘기거나, 여러 행을 한 INSERT 에 담으면 빠릅니다.',
     "mariadb -e 'SET GLOBAL innodb_flush_log_at_trx_commit = 2'\nseq 1000 | awk '{print \"INSERT INTO shop.orders (amount) VALUES (\" $1 \");\"}' | mariadb\nmariadb -e 'SET GLOBAL innodb_flush_log_at_trx_commit = 1'\nmariadb -N -e 'SELECT COUNT(*) FROM shop.orders; SELECT @@innodb_flush_log_at_trx_commit'\n\n# 2 로 두면 MariaDB 가 죽어도 데이터는 OS 에 남지만, 서버(OS)가 꺼지면 최근 1초 안팎의 커밋을 잃을 수 있다. 그래서 적재가 끝나면 1 로 되돌린다",
     SHOP, [chk('행이 1000개 들어갔다', '[ "$(mariadb -N -e \'SELECT COUNT(*) FROM shop.orders\')" = 1000 ]'),
            chk('설정을 원래대로 되돌렸다', '[ "$(' + V('innodb_flush_log_at_trx_commit') + ')" = 1 ]')])

b.nt('테이블마다 생기는 데이터 파일', '`innodb_file_per_table` 이 켜져 있으면 InnoDB 테이블마다 자기 데이터 파일(`.ibd`)이 데이터 디렉터리 아래에 생깁니다. `shop.orders` 의 **데이터 파일 전체 경로**를 `/tmp/ibd.txt` 에 저장하세요. (예: `/어딘가/DB이름/테이블이름.ibd`)',
     '데이터 디렉터리 위치는 서버 설정에서 읽을 수 있습니다. 그 아래에 DB 이름의 폴더가 있습니다.',
     "mariadb -N -e 'SELECT @@innodb_file_per_table, @@datadir'\nls $(mariadb -N -e 'SELECT @@datadir')shop/\necho \"$(mariadb -N -e 'SELECT @@datadir')shop/orders.ibd\" > /tmp/ibd.txt\ncat /tmp/ibd.txt\n\n# 테이블별 파일이면 DROP·TRUNCATE·OPTIMIZE 로 지운 공간이 OS 로 돌아온다. 공유 테이블스페이스(ibdata1)에 넣으면 파일이 줄지 않는다",
     SHOP, [chk('저장한 경로의 파일이 있다', '[ -f "$(tr -d "[:space:]" < /tmp/ibd.txt)" ]'),
            chk('경로가 맞다', '[ "$(tr -d "[:space:]" < /tmp/ibd.txt | sed "s#//*#/#g")" = "$(' + V('datadir') + ' | sed "s#//*#/#g")shop/orders.ibd" ]')])

b.choice('논리 백업과 물리 백업', '데이터가 수백 GB 인 DB 를 매일 백업하고, 장애 때 빨리 되살리려 합니다. `mariadb-dump`(논리 백업) 대신 `mariadb-backup`(물리 백업)을 고르는 가장 큰 이유는?', '하나는 SQL 문을 만들고, 다른 하나는 데이터 파일을 그대로 복사합니다.',
         ['파일을 그대로 복사해 백업과 복원이 훨씬 빠르다', '결과가 SQL 문이라 다른 DB 제품으로 옮기기 쉽다', '테이블 하나만 골라 사람이 읽고 고치기 쉽다', '백업 파일이 언제나 원본보다 훨씬 작게 만들어진다'], 0,
         '물리 백업은 데이터 파일을 복사하므로 큰 DB 에서 백업·복원이 빠릅니다. 논리 백업(dump)은 SQL 문이라 옮기고 고치기 쉽지만, 복원할 때 모든 행을 다시 넣고 인덱스를 다시 만들어 오래 걸립니다.')

b.choice('prepare 가 필요한 이유', '`mariadb-backup --backup` 으로 만든 백업을 바로 데이터 디렉터리에 복사하면 안 되고, 먼저 `--prepare` 를 해야 하는 이유는?', '서버가 쓰는 중에 파일을 복사했다는 점을 생각해 보세요.',
         ["복사하는 동안 바뀐 내용(redo 로그)을 적용해 파일을 한 시점에 맞춘다", "백업 파일을 압축해 저장 공간을 줄이고 다른 서버로 보내는 전송을 빠르게 한다", "백업에 든 계정 비밀번호를 지워 다른 서버에서도 그대로 쓸 수 있게 한다", "테이블마다 SQL 문을 만들어 사람이 내용을 확인하고 골라 복원하게 한다"], 0,
         '백업은 서버가 쓰는 동안 파일을 복사하므로 파일마다 시점이 다릅니다. `--prepare` 는 함께 복사한 redo 로그를 적용해 모든 파일을 한 시점의 일관된 상태로 맞춥니다. 하지 않으면 복원한 서버가 깨진 상태로 뜰 수 있습니다.')

b.choice('innodb_flush_log_at_trx_commit 값', '결제처럼 커밋한 데이터를 서버가 갑자기 꺼져도 절대 잃으면 안 되는 DB 에 알맞은 `innodb_flush_log_at_trx_commit` 값은?', '커밋한 데이터를 디스크에 얼마나 확실히 남기는지의 정도를 생각해 보세요.',
         ['1', '2', '0', '10'], 0,
         '1 은 커밋마다 redo 로그를 디스크에 기록해 가장 안전합니다. 2 는 OS 까지만 넘겨 서버(OS)가 꺼지면 최근 1초 안팎을 잃을 수 있고, 0 은 MariaDB 가 죽어도 잃을 수 있습니다. 10 은 범위(0~3)를 벗어나 경고와 함께 3 으로 잘립니다.')

b.fill('설정 파일에 영구로 적기', '`SET GLOBAL` 로 늘린, 자주 읽는 데이터를 메모리에 올려 두는 영역의 크기를 재시작 뒤에도 유지하려고 설정 파일에 적습니다. 빈칸을 채우세요.', '2번 실습에서 바꾼 변수의 이름입니다.',
       '[mariadb]\n{0} = 256M', ['innodb_buffer_pool_size', 'innodb_log_file_size', 'innodb_flush_log_at_trx_commit', 'max_connections'], [0],
       '`innodb_buffer_pool_size` 가 버퍼 풀 크기입니다. `SET GLOBAL` 은 메모리에만 반영되므로 설정 파일에도 적어야 재시작 뒤에 유지됩니다. `innodb_log_file_size` 는 redo 로그 크기, `max_connections` 는 연결 한도입니다.')

b.order('mariadb-backup 으로 복원하기', '어젯밤 `mariadb-backup --backup` 으로 받은 백업으로 서버를 되살리려 합니다. **서비스가 멈춰 있는 시간을 줄이려고, 서버를 멈추기 전에 할 수 있는 일은 먼저 합니다.** 올바른 순서로 놓으세요.', '각 단계가 서버 데이터 디렉터리를 건드리는지, 백업 디렉터리만 다루는지 구분해 보세요.',
        ['서버를 멈추고 데이터 디렉터리를 비운다', '--prepare 로 백업을 한 시점에 맞춘다', '파일 주인을 mysql 로 바꾸고 서버를 시작한다', '--copy-back 으로 백업을 데이터 디렉터리에 넣는다'], [1, 0, 3, 2],
        'prepare 는 백업 디렉터리만 다루므로 서버를 멈추기 전에 먼저 합니다. 그다음 서버를 멈춰 데이터 디렉터리를 비우고, copy-back 으로 넣은 뒤, 파일 주인을 mysql 로 바꿔 서버를 시작합니다.')

if __name__ == '__main__':
    preview(b)
