import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1202: 메시지 큐 단원 150(CDC 와 아웃박스) 실습 — Kafka Connect·Debezium 커넥터 장애 복구. 1123 뒤에 둔다.
# 근거: 2026-12-15 미들웨어 나누기 뒤 메시지 큐 실습 비율 23.8%. 백로그 gap_middleware.md 3차 후보
#   "Kafka Connect REST 로 커넥터 상태 읽고 복구", "Debezium 장기 중단 뒤 재동기화". 퀴즈 68 의 7·8번(FAILED 커넥터, 무효가 된 offset)을 손으로 해 본다.
# 샌드박스 linux: Kafka Connect 는 없다. REST 응답(JSON)·토픽 설명·SHOW BINARY LOGS 출력을 읽는 방식이다. JSON 은 python3 로 읽을 수 있다(이미지에 있음).
#   값은 실행마다 무작위이고 정답은 /var/tmp/.lab_answer 에 남긴다(학습자가 root 라 읽을 수 있지만 위협 모델 안이다).
# 비교한 세트: 68(퀴즈), 89(커넥터 설정 오타), 1123(진짜 MariaDB 로 binlog 설정·권한·이어 읽기), 1110(아웃박스). 겹치지 않게
#   커넥터는 RUNNING 인데 작업이 FAILED, 예외의 맨 안쪽 원인, 실패한 작업만 다시 시작, 내부 토픽 정리 정책, 지워진 binlog 를 가리키는 오프셋을 골랐다.

C = "/srv/connect"
PREP = f"rm -rf {C} /tmp/*.txt /tmp/*.sh /var/tmp/.lab_answer; mkdir -p {C}"


def put(path, text):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"


def same_sorted(f):
    return '[ -s /var/tmp/.lab_answer ] && [ "$(tr -s " \\t\\n" "\\n" < ' + f + ' | grep . | sort | tr "\\n" " ")" = "$(tr -s " \\t\\n" "\\n" < /var/tmp/.lab_answer | grep . | sort | tr "\\n" " ")" ]'


def first_line(f, n=1):
    return f'[ -s /var/tmp/.lab_answer ] && [ "$(grep . {f} | sed -n {n}p | tr -d " \\t")" = "$(sed -n {n}p /var/tmp/.lab_answer)" ]'


# 1: GET /connectors?expand=status. 커넥터는 RUNNING 인데 작업 하나가 FAILED 인 경우가 섞여 있다
STATUS = PREP + "; awk '" + r'''
BEGIN{ srand(); split("shop-orders shop-users billing-invoices audit-events mail-outbox", n, " "); ans=""; cnt=0;
  do { cnt=0; ans=""; for(i=1;i<=5;i++){ cs[i]=(rand()<0.15)? "FAILED" : "RUNNING"; nt[i]=1+int(rand()*3); bad[i]=0;
      for(t=0;t<nt[i];t++){ ts[i,t]=(rand()<0.3)? "FAILED" : "RUNNING"; if(ts[i,t]=="FAILED") bad[i]=1 } if(cs[i]=="FAILED") bad[i]=1;
      if(bad[i]){ cnt++; ans=ans n[i] "\n" } } } while(cnt<2 || cnt>3);
  f="/srv/connect/status.json"; printf "{" > f;
  for(i=1;i<=5;i++){ printf "%s\"%s\":{\"status\":{\"name\":\"%s\",\"connector\":{\"state\":\"%s\",\"worker_id\":\"connect-%d:8083\"},\"tasks\":[", (i>1? "," : ""), n[i], n[i], cs[i], 1+i%2 > f;
    for(t=0;t<nt[i];t++) printf "%s{\"id\":%d,\"state\":\"%s\",\"worker_id\":\"connect-%d:8083\"%s}", (t>0? "," : ""), t, ts[i,t], 1+(i+t)%2, (ts[i,t]=="FAILED"? ",\"trace\":\"org.apache.kafka.connect.errors.ConnectException: ...\"" : "") > f;
    printf "],\"type\":\"source\"}}" > f }
  print "}" > f; printf "%s", ans > "/var/tmp/.lab_answer" }' '''

# 2: 실패한 작업의 trace. 바깥 예외는 일반적이고 맨 안쪽 Caused by 가 원인이다
CAUSES = [
    ("com.github.shyiko.mysql.binlog.network.AuthenticationException: Access denied for user 'cdc'@'192.0.2.15' (using password: YES)", "com.github.shyiko.mysql.binlog.network.AuthenticationException"),
    ("com.github.shyiko.mysql.binlog.network.ServerException: Could not find first log file name in binary log index file", "com.github.shyiko.mysql.binlog.network.ServerException"),
    ("java.net.ConnectException: Connection refused", "java.net.ConnectException"),
]
TRACE_TMPL = """org.apache.kafka.connect.errors.ConnectException: An exception occurred in the change event producer. This connector will be stopped.
\tat io.debezium.pipeline.ErrorHandler.setProducerThrowable(ErrorHandler.java:85)
\tat io.debezium.connector.mysql.MySqlStreamingChangeEventSource$ReaderThreadLifecycleListener.onCommunicationFailure(MySqlStreamingChangeEventSource.java:1240)
\tat java.base/java.lang.Thread.run(Thread.java:840)
Caused by: io.debezium.DebeziumException: Error reading binlog
\tat io.debezium.connector.mysql.MySqlStreamingChangeEventSource.wrap(MySqlStreamingChangeEventSource.java:1194)
\t... 3 more
Caused by: %s
\tat com.github.shyiko.mysql.binlog.BinaryLogClient.connect(BinaryLogClient.java:574)
\t... 4 more
"""
TRACE = PREP + "; i=$(awk 'BEGIN{srand(); print int(rand()*3)}')" + "".join(
    f"; [ $i = {k} ] && {{ {put(C + '/trace.txt', TRACE_TMPL % c)}; echo {cls} > /var/tmp/.lab_answer; }}" for k, (c, cls) in enumerate(CAUSES)) + "; true"

# 3: 실패한 작업만 다시 시작하는 명령. 커넥터 이름은 무작위
RESTART = PREP + "; awk '" + r'''
BEGIN{ srand(); split("shop-orders billing-invoices audit-events", n, " "); k=n[int(rand()*3)+1]; t=int(rand()*3);
  printf "{\"name\":\"%s\",\"connector\":{\"state\":\"RUNNING\",\"worker_id\":\"connect-1:8083\"},\"tasks\":[", k > "/srv/connect/one.json";
  for(i=0;i<3;i++) printf "%s{\"id\":%d,\"state\":\"%s\",\"worker_id\":\"connect-%d:8083\"}", (i? "," : ""), i, (i==t? "FAILED" : "RUNNING"), 1+i%2 > "/srv/connect/one.json";
  print "],\"type\":\"source\"}" > "/srv/connect/one.json"; print k "\n" t > "/var/tmp/.lab_answer" }' '''


def restart_ok():
    # 줄 끝 역슬래시로 이은 줄을 합치고 # 뒤를 지운 뒤, curl 이 든 줄이 하나이고 명령을 잇지 않으며(; && | 뒤로 돌리기 &) restart 가 한 번만 나오는
    # POST 요청이 (그 실패 작업 하나) 또는 (그 커넥터의 실패한 것만) 을 다시 시작해야 한다
    body = "sed -e ':a' -e '/\\\\$/N; s/\\\\\\n//; ta' /tmp/restart.sh | sed 's/#.*//' | grep curl"
    k = 'k=$(sed -n 1p /var/tmp/.lab_answer); t=$(sed -n 2p /var/tmp/.lab_answer)'
    return (k + '; L=$(' + body + '); [ "$(printf "%s\\n" "$L" | grep -c curl)" = 1 ] && ! printf "%s" "$L" | grep -Eq ";|[|]|&&|&[[:space:]]*$|[[:space:]]&[[:space:]]" && '
            '[ "$(printf "%s" "$L" | grep -o restart | wc -l)" = 1 ] && printf "%s" "$L" | grep -Eq -- "(-X[[:space:]]*|--request[[:space:]]+)POST" && '
            '{ printf "%s" "$L" | grep -q -- "/connectors/$k/tasks/$t/restart" || '
            '{ printf "%s" "$L" | grep -E -- "[\\"\'][^ ]*/connectors/$k/restart[?][^ ]*[\\"\']" | grep -- "includeTasks=true" | grep -q -- "onlyFailed=true"; }; }')


# 4: Connect 내부 토픽의 정리 정책. offsets·configs·status 는 compact 여야 한다
INTERNAL = PREP + "; awk '" + r'''
BEGIN{ srand(); split("connect-configs connect-offsets connect-status", n, " "); ans="";
  do { ans=""; for(i=1;i<=3;i++){ p[i]=(rand()<0.45)? "delete" : "compact"; if(p[i]=="delete") ans=ans n[i] "\n" } } while(ans=="");
  f="/srv/connect/topics.txt";
  for(i=1;i<=3;i++){ pc=(i==1)? 1 : (i==2? 25 : 5);
    id=""; for(z=0;z<22;z++) id=id substr("ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-_", int(rand()*64)+1, 1);
    printf "Topic: %s\tTopicId: %s\tPartitionCount: %d\tReplicationFactor: 3\tConfigs: cleanup.policy=%s,min.insync.replicas=2\n", n[i], id, pc, p[i] > f;
    for(q=0;q<pc && q<3;q++) printf "\tTopic: %s\tPartition: %d\tLeader: %d\tReplicas: %d,%d,%d\tIsr: %d,%d,%d\n", n[i], q, 1+q%3, 1+q%3, 1+(q+1)%3, 1+(q+2)%3, 1+q%3, 1+(q+1)%3, 1+(q+2)%3 > f }
  printf "Topic: orders\tTopicId: %s\tPartitionCount: 6\tReplicationFactor: 3\tConfigs: cleanup.policy=delete,retention.ms=604800000\n", "Qm9yZGVyc1RvcGljSWQwMQ" > f;
  printf "%s", ans > "/var/tmp/.lab_answer" }' '''

# 5: 커넥터가 저장한 binlog 위치와 서버에 남은 binlog 목록
BINLOG = PREP + "; awk '" + r'''
BEGIN{ srand(); split("shop-orders:db-shop billing-invoices:db-billing audit-events:db-audit", n, " "); ans=""; o="/srv/connect/offsets.txt";
  do { ans=""; for(i=1;i<=3;i++){ first[i]=100+int(rand()*50); last[i]=first[i]+3+int(rand()*4); g=(rand()<0.5); off[i]=g? first[i]-1-int(rand()*5) : first[i]+int(rand()*(last[i]-first[i]+1)); gone[i]=g; split(n[i], a, ":"); if(g) ans=ans a[1] "\n" } } while(ans=="");
  print "# connect-offsets 토픽에서 읽은 커넥터별 마지막 위치 (키 TAB 값)" > o;
  for(i=1;i<=3;i++){ split(n[i], a, ":");
    printf "[\"%s\",{\"server\":\"%s\"}]\t{\"ts_sec\":1765700000,\"file\":\"mysql-bin.%06d\",\"pos\":%d}\n", a[1], a[2], off[i], 4+int(rand()*90000) > o;
    f="/srv/connect/binlogs-" a[2] ".txt"; printf "+------------------+-----------+\n| Log_name         | File_size |\n+------------------+-----------+\n" > f;
    for(b=first[i];b<=last[i];b++) printf "| mysql-bin.%06d | %9d |\n", b, 1000000+int(rand()*99000000) > f;
    printf "+------------------+-----------+\n" > f }
  printf "%s", ans > "/var/tmp/.lab_answer" }' '''

b = SetBuilder(1202, 'Kafka Connect 커넥터 복구 손연습: RUNNING 뒤에 숨은 실패 작업, 맨 안쪽 원인, 실패한 것만 다시 시작, 내부 토픽 정리 정책, 지워진 binlog',
               'CDC 커넥터가 멈췄을 때 Kafka Connect REST 응답과 오류 기록, 내부 토픽 설정, 원본 DB 의 binlog 목록을 읽고 무엇을 다시 시작하고 무엇을 다시 맞춰야 하는지 정합니다. 이 실습 환경에는 Kafka Connect 가 없어서 실제 응답과 출력을 읽습니다.',
               'linux', '메시지 큐', 150, 119, '🔌',
               [{"title": "Kafka Connect REST API", "url": "https://kafka.apache.org/documentation/#connect_rest"},
                {"title": "Kafka Connect: 분산 모드 내부 토픽 설정", "url": "https://kafka.apache.org/documentation/#connect_running"},
                {"title": "Debezium MySQL 커넥터: snapshot.mode", "url": "https://debezium.io/documentation/reference/stable/connectors/mysql.html#mysql-property-snapshot-mode"}], 1202)
b.use_case = 'CDC 파이프라인이 조용히 멈췄을 때 실패한 작업과 원인을 찾고, 다시 시작으로 될 일과 다시 동기화해야 할 일을 구분할 수 있어요.'

# 1
b.nt('RUNNING 뒤에 숨은 실패 작업',
     f'CDC 결과가 일부 테이블만 들어오지 않습니다. Kafka Connect 의 `curl -s localhost:8083/connectors?expand=status` 응답이 `{C}/status.json` 에 있습니다. 커넥터 자체나 작업(tasks) 중 하나라도 `FAILED` 인 커넥터 이름을 한 줄에 하나씩 `/tmp/failed.txt` 에 쓰세요.',
     '커넥터의 state 가 RUNNING 이어도 작업 하나가 FAILED 일 수 있습니다. 한 줄짜리 JSON 이라 `python3 -m json.tool 파일` 로 펼쳐 보면 읽기 쉽습니다. python3 로 읽으려면 `python3 -c \'import json; d=json.load(open("파일")); ...\'` 처럼 씁니다.',
     f"python3 -m json.tool {C}/status.json | head -40\npython3 -c 'import json; d=json.load(open(\"{C}/status.json\")); [print(k) for k,v in d.items() if v[\"status\"][\"connector\"][\"state\"]==\"FAILED\" or any(t[\"state\"]==\"FAILED\" for t in v[\"status\"][\"tasks\"])]' > /tmp/failed.txt\ncat /tmp/failed.txt\n\n# 커넥터 상태만 보는 감시는 작업 실패를 놓친다. 작업 하나가 테이블 몇 개를 맡으므로 그 테이블만 조용히 멈춘다.\n# 감시는 커넥터와 작업 상태를 모두 본다",
     STATUS,
     [chk('/tmp/failed.txt 를 썼다', '[ -s /tmp/failed.txt ]'),
      chk('실패가 있는 커넥터를 모두, 그것만 골랐다', same_sorted('/tmp/failed.txt'))])

# 2
b.nt('예외의 맨 안쪽 원인',
     f'실패한 작업의 `trace` 를 펼친 내용이 `{C}/trace.txt` 에 있습니다. 맨 위 예외는 "커넥터를 멈춘다" 는 말뿐입니다. 진짜 원인인 맨 안쪽 예외의 클래스 이름(패키지 포함, 콜론 앞까지)을 `/tmp/cause.txt` 에 쓰세요.',
     '`Caused by:` 줄이 여러 개면 마지막 것이 가장 안쪽 원인입니다.',
     f"grep 'Caused by' {C}/trace.txt\ngrep 'Caused by' {C}/trace.txt | tail -n 1 | sed 's/^Caused by: //; s/:.*//' > /tmp/cause.txt\ncat /tmp/cause.txt\n\n# 인증 실패면 커넥터 계정의 비밀번호·접속 허용 주소를 보고, 연결 거부면 DB 상태를 본다. 원인을 고치지 않고 다시 시작하면 같은 자리에서 또 멈춘다.\n# 'Could not find first log file' 은 저장된 binlog 가 서버에서 지워졌다는 뜻이라 다시 시작으로는 풀리지 않는다(5번)",
     TRACE,
     [chk('/tmp/cause.txt 가 한 줄이다', '[ -s /tmp/cause.txt ] && [ "$(grep -c . /tmp/cause.txt)" = 1 ]'),
      chk('맨 안쪽 예외 클래스다', first_line('/tmp/cause.txt'))])

# 3
b.nt('실패한 작업만 다시 시작',
     f'원인을 고쳤습니다. `{C}/one.json` 은 그 커넥터 하나의 `GET /connectors/<이름>/status` 응답입니다. 잘 돌고 있는 다른 작업은 건드리지 않고 실패한 작업만 다시 시작하는 `curl` 명령 한 줄을 `/tmp/restart.sh` 에 쓰세요(Connect 주소는 `localhost:8083`). 이 환경에는 Connect 가 없으므로 실행하지 않고 파일에 쓰기만 합니다. Connect REST 는 작업 하나를 다시 시작하는 `POST /connectors/<이름>/tasks/<작업 id>/restart` 와, 커넥터째 다시 시작하는 `POST /connectors/<이름>/restart`(Kafka 3.0 부터 `includeTasks`·`onlyFailed` 쿼리를 붙일 수 있음)를 제공합니다.',
     '응답의 tasks 에서 FAILED 인 작업의 id 를 찾아 작업 단위 경로에 넣으세요. curl 로 POST 를 보내려면 `-X POST` 를 붙입니다.',
     f"python3 -m json.tool {C}/one.json\nk=$(python3 -c 'import json; print(json.load(open(\"{C}/one.json\"))[\"name\"])')\nt=$(python3 -c 'import json; print([x[\"id\"] for x in json.load(open(\"{C}/one.json\"))[\"tasks\"] if x[\"state\"]==\"FAILED\"][0])')\necho \"curl -s -X POST localhost:8083/connectors/$k/tasks/$t/restart\" > /tmp/restart.sh\ncat /tmp/restart.sh\n\n# 또는: curl -s -X POST 'localhost:8083/connectors/<이름>/restart?includeTasks=true&onlyFailed=true'\n# 옵션 없이 /connectors/<이름>/restart 를 부르면 커넥터 인스턴스만 다시 시작하고 실패한 작업은 그대로 남는다(Kafka 3.0 전 동작과 같음)",
     RESTART,
     [chk('/tmp/restart.sh 에 curl 명령이 한 줄 있다', '[ -s /tmp/restart.sh ] && [ "$(grep -v "^[[:space:]]*#" /tmp/restart.sh | grep -c curl)" = 1 ]'),
      chk('그 커넥터의 실패한 작업만 다시 시작하는 POST 요청이다', restart_ok())])

# 4
b.nt('Connect 내부 토픽의 정리 정책',
     f'새로 만든 Connect 클러스터의 워커가 `ConfigException: ... cleanup.policy ... compact` 오류를 남기고 뜨지 않습니다. Connect 가 쓰는 내부 토픽(configs·offsets·status)을 누군가 손으로 미리 만들었는데, 그 `kafka-topics --describe` 결과가 `{C}/topics.txt` 에 있습니다. 정리 정책이 잘못된 내부 토픽 이름을 한 줄에 하나씩 `/tmp/bad_policy.txt` 에 쓰세요.',
     '내부 토픽은 키마다 마지막 값만 남기는 `compact` 여야 합니다. `delete` 는 보관 기간이 지나면 키와 상관없이 지웁니다. 내부 토픽이 아닌 토픽은 고르지 않습니다.',
     f"grep -o '^Topic: connect-[^[:space:]]*.*cleanup.policy=[a-z]*' {C}/topics.txt\nawk '/^Topic: connect-/ && /cleanup.policy=delete/ {{print $2}}' {C}/topics.txt > /tmp/bad_policy.txt\ncat /tmp/bad_policy.txt\n\n# delete 정책이면 보관 기간이 지나 오프셋·설정이 지워질 수 있어서, 워커는 시작할 때 configs·offsets 토픽의 정책을 확인하고 compact 가 아니면 뜨지 않는다. status 토픽도 문서가 compact 를 요구한다.\n# 바로잡기: kafka-configs --alter --entity-type topics --entity-name connect-offsets --add-config cleanup.policy=compact",
     INTERNAL,
     [chk('/tmp/bad_policy.txt 를 썼다', '[ -s /tmp/bad_policy.txt ]'),
      chk('정리 정책이 잘못된 내부 토픽을 모두, 그것만 골랐다', same_sorted('/tmp/bad_policy.txt'))])

# 5
b.nt('지워진 binlog 를 가리키는 오프셋',
     f'주말 내내 멈춰 있던 CDC 커넥터 세 개를 다시 시작하려 합니다. 커넥터마다 마지막으로 읽은 binlog 위치가 `{C}/offsets.txt` 에, 원본 DB 서버마다 지금 남아 있는 binlog 목록(`SHOW BINARY LOGS`)이 `{C}/binlogs-서버이름.txt` 에 있습니다. 저장된 binlog 파일이 서버에서 이미 지워져 다시 시작만으로는 이어 읽을 수 없는 커넥터 이름을 한 줄에 하나씩 `/tmp/resync.txt` 에 쓰세요.',
     '오프셋 줄의 키에 커넥터 이름과 서버 이름이, 값에 file 이 있습니다. 그 서버의 목록에 같은 파일 이름이 있는지 보세요.',
     f"cat {C}/offsets.txt\ngrep -v '^#' {C}/offsets.txt | while IFS=\"$(printf '\\t')\" read -r key val; do\n  name=$(echo \"$key\" | sed 's/^\\[\"\\([^\"]*\\)\".*/\\1/'); server=$(echo \"$key\" | sed 's/.*\"server\":\"\\([^\"]*\\)\".*/\\1/')\n  file=$(echo \"$val\" | sed 's/.*\"file\":\"\\([^\"]*\\)\".*/\\1/')\n  grep -q \"$file\" {C}/binlogs-$server.txt || echo $name\ndone > /tmp/resync.txt\ncat /tmp/resync.txt\n\n# DB 가 binlog 를 보관 기간(binlog_expire_logs_seconds) 뒤에 지우면 커넥터는 그 자리부터 읽을 수 없다. 이런 커넥터는 다시 스냅숏을 떠야 한다.\n# 커넥터가 멈출 수 있는 시간보다 binlog 보관 기간을 길게 잡고, 커넥터 중단을 알림으로 받는다",
     BINLOG,
     [chk('/tmp/resync.txt 를 썼다', '[ -s /tmp/resync.txt ]'),
      chk('다시 동기화가 필요한 커넥터를 모두, 그것만 골랐다', same_sorted('/tmp/resync.txt'))])

b.choice('지워진 binlog 에서 멈춘 커넥터 되살리기',
         'Debezium MySQL 커넥터가 `Could not find first log file name in binary log index file` 로 멈췄습니다. binlog 보관 기간이 지나 저장된 위치의 파일이 지워졌습니다. 알맞은 대응은?',
         '저장된 위치부터 이어 읽는 것은 이제 불가능합니다. 빠진 구간의 변경을 어떻게 다시 얻을지 생각해 보세요.',
         ['스냅숏을 다시 떠서 현재 상태를 맞춘 뒤, 지금 남은 binlog 부터 이어 읽게 한다',
          '커넥터를 그대로 다시 시작하면 다음 binlog 부터 알아서 이어 읽으므로 빠진 것이 없다',
          '오프셋을 지금 서버의 가장 오래된 binlog 로 손으로 바꿔 이어 읽게 하면 빠진 것이 없다',
          'DB 의 binlog 보관 기간을 늘리면 지워진 파일이 다시 생긴다'], 0,
         '지워진 binlog 에 있던 변경은 어디에서도 다시 읽을 수 없습니다. 오프셋을 남은 파일로 옮기면 멈춰 있던 동안의 변경이 조용히 빠집니다. 보관 기간을 늘려도 이미 지운 파일은 돌아오지 않습니다. 그래서 스냅숏으로 현재 상태를 다시 맞추고(Debezium 의 snapshot.mode 를 when_needed 등으로 두거나 오프셋을 지우고 새로 시작) 그 시점부터 이어 읽습니다. 받는 쪽은 같은 행이 다시 와도 괜찮게(멱등) 만들어 둡니다.')

b.fill('필요할 때 스냅숏 다시 뜨기',
       'Debezium MySQL 커넥터 설정입니다. 저장된 오프셋이 없거나, 오프셋이 가리키는 binlog 가 서버에 더 이상 없으면 스냅숏부터 다시 뜨게 하려 합니다. 빈칸에 들어갈 값은?',
       '"필요할 때" 를 뜻하는 값입니다.',
       '"snapshot.mode": "{0}"',
       ['when_needed', 'initial', 'never', 'always_new'], [0],
       '`when_needed` 는 시작할 때 오프셋이 없거나 그 위치를 더 이상 읽을 수 없으면 스냅숏을 다시 뜹니다. `initial`(기본값)은 오프셋이 없을 때만 스냅숏을 뜨고, 지워진 위치를 가리키면 오류로 멈춥니다. `never` 는 스냅숏 없이 binlog 만 읽습니다(최신 버전 이름은 no_data). `always_new` 라는 값은 없습니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    1: EX + '''# 커넥터 이름(들여쓰기 네 칸)과 상태만 본다. 이름 아래 첫 state 가 커넥터, 더 들여 쓴 그 뒤의 state 가 작업이다
python3 -m json.tool /srv/connect/status.json | grep -E '^    "|"state"'

# 아래에 FAILED 가 하나라도 있는 이름을 적는다
cat > /tmp/failed.txt <<'EOF'
billing-invoices
mail-outbox
EOF

# 커넥터 상태만 보는 감시는 작업 실패를 놓친다. 작업 하나가 테이블 몇 개를 맡으므로 그 테이블만 조용히 멈춘다.
# 감시는 커넥터와 작업 상태를 모두 본다''',
    3: EX + '''# 커넥터 이름(name)과 state 가 FAILED 인 작업의 id 를 찾는다
python3 -m json.tool /srv/connect/one.json

echo 'curl -s -X POST localhost:8083/connectors/shop-orders/tasks/2/restart' > /tmp/restart.sh
cat /tmp/restart.sh

# 또는: curl -s -X POST 'localhost:8083/connectors/<이름>/restart?includeTasks=true&onlyFailed=true'
# 옵션 없이 /connectors/<이름>/restart 를 부르면 커넥터 인스턴스만 다시 시작하고 실패한 작업은 그대로 남는다(Kafka 3.0 전 동작과 같음)''',
    4: EX + '''# 토픽마다 첫 줄에 설정이 있다. connect- 로 시작하는데 cleanup.policy 가 compact 가 아닌 것을 찾는다
grep cleanup.policy /srv/connect/topics.txt

cat > /tmp/bad_policy.txt <<'EOF'
connect-configs
connect-status
EOF

# delete 정책이면 보관 기간이 지나 오프셋·설정이 지워질 수 있어서, 워커는 시작할 때 configs·offsets 토픽의 정책을 확인하고 compact 가 아니면 뜨지 않는다. status 토픽도 문서가 compact 를 요구한다.
# 바로잡기: kafka-configs --alter --entity-type topics --entity-name connect-offsets --add-config cleanup.policy=compact''',
    5: EX + '''# 커넥터마다 서버(server)와 마지막으로 읽은 파일(file)을 본다
cat /srv/connect/offsets.txt

# 서버마다 남아 있는 파일을 본다. 저장된 파일이 목록에 없는 커넥터를 적는다
grep -H mysql-bin /srv/connect/binlogs-*.txt

cat > /tmp/resync.txt <<'EOF'
shop-orders
audit-events
EOF

# DB 가 binlog 를 보관 기간(binlog_expire_logs_seconds) 뒤에 지우면 커넥터는 그 자리부터 읽을 수 없다. 이런 커넥터는 다시 스냅숏을 떠야 한다.
# 커넥터가 멈출 수 있는 시간보다 binlog 보관 기간을 길게 잡고, 커넥터 중단을 알림으로 받는다''',
})

if __name__ == '__main__':
    preview(b)
