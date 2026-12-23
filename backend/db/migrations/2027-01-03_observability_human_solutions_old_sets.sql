-- 관측 분야의 옛 세트 88, 90, 103, 104 실습 14문제의 화면 풀이를 사람이 하는 순서로 바꾸고, 고칠 파일이 있는 문제에 파일 편집기를 붙인다.
-- 검증용 정답은 backend/verify/set88.json, set90.json, set103.json, set104.json 에 그대로 있다. 여러 번 실행해도 안전하다.

UPDATE quest SET solution = '# advertised.listeners 는 클라이언트가 다시 접속할 때 쓰는 주소다. 0.0.0.0 으로는 접속할 수 없다
```edit /tmp/lab/server.properties
 listeners=INTERNAL://0.0.0.0:9092
-advertised.listeners=INTERNAL://0.0.0.0:9092
+advertised.listeners=INTERNAL://broker1.example.com:9092
```

# listeners 의 0.0.0.0 은 모든 주소에서 듣겠다는 뜻이라 그대로 둔다',
  code_editor = '{"kind": "file", "files": ["/tmp/lab/server.properties"], "runs": []}'
WHERE quest_set_id = 88 AND order_index = 7;

UPDATE quest SET solution = '# 이름에 retention(보관)이 든 줄을 찾는다
grep retention /tmp/lab/server.properties

```edit /tmp/lab/server.properties
-log.retention.hours=168
+log.retention.hours=720
```

# 값을 바꾼 뒤에는 브로커를 순차 재시작해 적용한다 (한꺼번에 재시작 금지)',
  code_editor = '{"kind": "file", "files": ["/tmp/lab/server.properties"], "runs": []}'
WHERE quest_set_id = 88 AND order_index = 8;

UPDATE quest SET solution = '# Xms 는 처음 크기, Xmx 는 최대 크기다
```edit /tmp/lab/jvm.options
 ## heap
--Xms512m
+-Xms2g
 -Xmx2g
```

# 두 값이 같으면 실행 중에 힙을 늘리고 줄이는 비용이 없다',
  code_editor = '{"kind": "file", "files": ["/tmp/lab/jvm.options"], "runs": []}'
WHERE quest_set_id = 88 AND order_index = 9;

UPDATE quest SET solution = '# 위의 job 과 같은 들여쓰기로 끝에 더한다
```edit /tmp/lab/prometheus.yml
   - job_name: "prometheus"
     static_configs:
       - targets: ["localhost:9090"]
+  - job_name: "node"
+    static_configs:
+      - targets: ["app.example.com:9100"]
```

# 적용 전에는 promtool check config 로 문법을 검사한다',
  code_editor = '{"kind": "file", "files": ["/tmp/lab/prometheus.yml"], "runs": []}'
WHERE quest_set_id = 88 AND order_index = 10;

UPDATE quest SET solution = '# code 가 5 로 시작하는 줄의 끝 값을 더한다
grep ''code="5'' /tmp/lab/metrics.txt
echo $((12 + 3)) > /tmp/lab/errors.txt
cat /tmp/lab/errors.txt

# 줄이 많으면 awk 로 더한다: awk ''/code="5/ {s += $2} END {print s}'' /tmp/lab/metrics.txt
# 레이블이 다르면 별개의 시계열이다. 여기서는 5xx 시계열의 값을 합쳤다'
WHERE quest_set_id = 90 AND order_index = 7;

UPDATE quest SET solution = '# up 은 수집에 성공하면 1, 실패하면 0 이다
```edit /tmp/lab/rules.yml
       - alert: InstanceDown
-        expr: up == 1
+        expr: up == 0
         for: 5m
```

# 알림은 이상 상태를 조건으로 건다',
  code_editor = '{"kind": "file", "files": ["/tmp/lab/rules.yml"], "runs": []}'
WHERE quest_set_id = 90 AND order_index = 9;

UPDATE quest SET solution = '# YAML 은 들여쓰기가 구조다. for 는 expr 와 같은 깊이여야 한다
```edit /tmp/rules.yml
         expr: up == 0
+        for: 5m
         labels:
```

# 5분 동안 계속 실패할 때만 울린다',
  code_editor = '{"kind": "file", "files": ["/tmp/rules.yml"], "runs": []}'
WHERE quest_set_id = 103 AND order_index = 9;

UPDATE quest SET solution = '# 줄 끝의 값이 0 인 줄이 수집에 실패한 타깃이다
grep '' 0$'' /tmp/up.txt

cat > /tmp/down.txt <<''EOF''
10.0.0.6:9100
10.0.0.8:9104
EOF

# up 은 수집에 성공하면 1, 실패하면 0 이다'
WHERE quest_set_id = 103 AND order_index = 10;

UPDATE quest SET solution = 'cat /tmp/hist.txt

# 전체(+Inf)가 100 이니 95% 는 95 다. 누적이 처음으로 95 이상이 되는 줄은 le="1"(97)이다
echo 1 > /tmp/p95.txt

# 버킷은 누적이라 위에서부터 차례로 견주면 된다'
WHERE quest_set_id = 103 AND order_index = 11;

UPDATE quest SET solution = '# critical 을 잡는 자식 경로는 있는데 받는 곳이 기본과 같다
```edit /tmp/alertmanager.yml
     - matchers: [severity="critical"]
-      receiver: team-mail
+      receiver: oncall
 receivers:
```

# 자식 route 의 receiver 가 우선하고, 매치되지 않으면 부모의 기본 receiver 로 간다',
  code_editor = '{"kind": "file", "files": ["/tmp/alertmanager.yml"], "runs": []}'
WHERE quest_set_id = 103 AND order_index = 12;

UPDATE quest SET solution = '# 실제로 듣고 있는 포트를 본다
ss -ltn
curl -s localhost:9100

```edit /tmp/prometheus.yml
     static_configs:
-      - targets: ["localhost:9101"]
+      - targets: ["localhost:9100"]
```

# connection refused: 설정에 적은 포트에서 듣는 프로세스가 없다',
  code_editor = '{"kind": "file", "files": ["/tmp/prometheus.yml"], "runs": []}'
WHERE quest_set_id = 104 AND order_index = 8;

UPDATE quest SET solution = '# 실제로 있는 job 값은 api 와 web 이다
cat /tmp/metrics.txt

```edit /tmp/query.txt
-rate(http_requests_total{job="api-server",code="500"}[5m])
+rate(http_requests_total{job="api",code="500"}[5m])
```

# 셀렉터가 맞는 시계열이 없으면 오류 없이 빈 결과가 나온다',
  code_editor = '{"kind": "file", "files": ["/tmp/query.txt"], "runs": []}'
WHERE quest_set_id = 104 AND order_index = 10;

UPDATE quest SET solution = '# 알림에 붙는 severity 는 critical 이다
grep severity /tmp/rules.yml

```edit /tmp/alertmanager.yml
   routes:
-    - matchers: [severity="page"]
+    - matchers: [severity="critical"]
       receiver: oncall
```

# 알림의 레이블 값과 라우트 matchers 가 일치해야 수신자로 간다',
  code_editor = '{"kind": "file", "files": ["/tmp/alertmanager.yml"], "runs": []}'
WHERE quest_set_id = 104 AND order_index = 11;

UPDATE quest SET solution = '# 5번째 줄의 = 가 뜻밖이라고 한다
cat /tmp/check.out

```edit /tmp/rules.yml
       - alert: InstanceDown
-        expr: up = 0
+        expr: up == 0
         for: 5m
```

# PromQL 비교 연산자: ==, !=, >, <, >=, <=  (단일 = 는 문법 오류)',
  code_editor = '{"kind": "file", "files": ["/tmp/rules.yml"], "runs": []}'
WHERE quest_set_id = 104 AND order_index = 12;
