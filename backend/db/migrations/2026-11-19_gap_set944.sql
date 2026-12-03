-- 세트 944. 여러 번 실행해도 안전하다 (NOT EXISTS 가드). 원본: scripts/content-gen 의 세트 정의(502~504 는 gen_pilot_sets.py, 그 밖은 new_sets/set944.py). 새 설치는 02_content_snapshot.sql. docs/specs/spec_pilot_gap_sets.md
INSERT INTO quest_set (id, title, description, sandbox_type, category)
SELECT 944, '사이드카 패턴 실습: 필요한 로그만 내보내는 어댑터, 끝나지 않는 Job 을 네이티브 사이드카로 고치기', '한 Pod 에 도우미 컨테이너를 붙이는 방법을 실습합니다. 앱은 그대로 두고 옆 컨테이너가 로그를 골라 내보내는 **어댑터**를 붙이고, 로그 사이드카 때문에 끝나지 않는 Job 을 **네이티브 사이드카**(init 컨테이너 + `restartPolicy: Always`)로 고쳐 끝나게 합니다.', 'k8s', 'k8s'
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest_set WHERE id = 944);
UPDATE quest_set SET display_order = 0, unit_id = (SELECT id FROM unit WHERE id = 65), icon = '🛵' WHERE id = 944;
ALTER TABLE quest_set ADD COLUMN IF NOT EXISTS use_case VARCHAR(255) NULL;
UPDATE quest_set SET use_case = '고칠 수 없는 앱의 로그나 출력을 옆 컨테이너로 다듬거나, 로그 수집 컨테이너가 붙은 배치 작업이 끝나지 않을 때 써요.' WHERE id = 944;

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 944, 1, '오류 줄만 내보내는 어댑터 붙이기', '`/tmp/shop.yaml` 의 Pod `shop` 에 컨테이너 `adapter` 를 더해 만드세요. `adapter` 는 앱이 쓰는 `/var/log/app/app.log` 를 계속 따라 읽으며 **`level=error` 가 든 줄만** 자기 표준 출력으로 내보내야 합니다. 그러면 `kubectl logs shop -c adapter` 로 오류만 볼 수 있습니다. 앱 컨테이너 `app` 은 고치지 않습니다.', '`adapter` 도 같은 볼륨 `logs` 를 `/var/log/app` 에 마운트합니다. 명령은 `tail -F 파일 2>/dev/null | awk ''/level=error/ {print; fflush()}''` 처럼 씁니다(파일이 생기기 전 tail 의 안내가 섞이지 않게 2>/dev/null)(grep 은 파이프 뒤에서 출력을 모아 두었다 내보낼 수 있어 awk 의 fflush 로 바로 내보냅니다). 파일 끝에 컨테이너를 덧붙인 뒤 `kubectl apply -f` 하세요.', 'cat >> /tmp/shop.yaml <<''EOF''
  - name: adapter
    image: busybox:1.36
    volumeMounts: [{name: logs, mountPath: /var/log/app}]
    command: [sh, -c, ''tail -F /var/log/app/app.log 2>/dev/null | awk "/level=error/ {print; fflush()}"'']
EOF
kubectl apply -f /tmp/shop.yaml
kubectl wait --for=condition=Ready pod/shop --timeout=60s
sleep 5; kubectl logs shop -c adapter

# 앱의 로그 형식은 그대로 두고, 바깥이 원하는 모양으로 바꾸는 일을 옆 컨테이너가 맡는다. 같은 생각으로 지표 형식을 바꾸는 어댑터도 흔하다', '["sh", "-c", "rm -f /tmp/*.txt /tmp/*.yaml; kubectl delete job,pod --all -n \\"$NS\\" --ignore-not-found --grace-period=1 --wait=true --timeout=90s >/dev/null 2>&1\\ncat > /tmp/shop.yaml <<''EOF''\\napiVersion: v1\\nkind: Pod\\nmetadata:\\n  name: shop\\nspec:\\n  terminationGracePeriodSeconds: 1\\n  volumes:\\n  - name: logs\\n    emptyDir: {}\\n  containers:\\n  - name: app\\n    image: busybox:1.36\\n    resources: {requests: {cpu: 5m, memory: 8Mi}, limits: {cpu: 50m, memory: 32Mi}}\\n    volumeMounts: [{name: logs, mountPath: /var/log/app}]\\n    command: [sh, -c, ''tok=$(head -c 4 /dev/urandom | od -An -tx1 | tr -dc 0-9a-f); i=0; while true; do i=$((i+1)); echo \\"level=info msg=ok n=$i\\" >> /var/log/app/app.log; if [ $((i % 3)) = 0 ]; then echo \\"level=error msg=pay-failed-$tok n=$i\\" >> /var/log/app/app.log; fi; sleep 1; done'']\\nEOF"]', '["sh", "-c", "( [ \\"$(kubectl get pod shop -n \\"$NS\\" -o jsonpath=''{.spec.containers[*].name}'' 2>/dev/null)\\" = \\"app adapter\\" ] && kubectl get pod shop -n \\"$NS\\" -o jsonpath=''{.spec.containers[0].command}'' | grep -q \\"level=info\\" ) && ( for i in 1 2 3 4 5 6 7 8; do e=$(kubectl exec shop -n \\"$NS\\" -c app -- grep -m1 level=error /var/log/app/app.log 2>/dev/null); [ -n \\"$e\\" ] && kubectl logs shop -n \\"$NS\\" -c adapter 2>/dev/null | grep -qxF \\"$e\\" && break; sleep 1; done; [ -n \\"$e\\" ] && kubectl logs shop -n \\"$NS\\" -c adapter 2>/dev/null | grep -qxF \\"$e\\" ) && ( a=$(kubectl logs shop -n \\"$NS\\" -c adapter 2>/dev/null | wc -l); sleep 5; b=$(kubectl logs shop -n \\"$NS\\" -c adapter 2>/dev/null | wc -l); [ \\"$b\\" -gt \\"$a\\" ] ) && ( [ -n \\"$(kubectl logs shop -n \\"$NS\\" -c adapter 2>/dev/null)\\" ] && ! kubectl logs shop -n \\"$NS\\" -c adapter 2>/dev/null | grep -qv \\"level=error\\" )"]', 'terminal', NULL, NULL, NULL, NULL, NULL, '[{"label": "app 은 그대로고 adapter 가 붙어 있다", "cmd": ["sh", "-c", "[ \\"$(kubectl get pod shop -n \\"$NS\\" -o jsonpath=''{.spec.containers[*].name}'' 2>/dev/null)\\" = \\"app adapter\\" ] && kubectl get pod shop -n \\"$NS\\" -o jsonpath=''{.spec.containers[0].command}'' | grep -q \\"level=info\\""]}, {"label": "adapter 가 앱의 오류 줄을 내보낸다", "cmd": ["sh", "-c", "for i in 1 2 3 4 5 6 7 8; do e=$(kubectl exec shop -n \\"$NS\\" -c app -- grep -m1 level=error /var/log/app/app.log 2>/dev/null); [ -n \\"$e\\" ] && kubectl logs shop -n \\"$NS\\" -c adapter 2>/dev/null | grep -qxF \\"$e\\" && break; sleep 1; done; [ -n \\"$e\\" ] && kubectl logs shop -n \\"$NS\\" -c adapter 2>/dev/null | grep -qxF \\"$e\\""]}, {"label": "새로 생기는 오류 줄도 계속 내보낸다", "cmd": ["sh", "-c", "a=$(kubectl logs shop -n \\"$NS\\" -c adapter 2>/dev/null | wc -l); sleep 5; b=$(kubectl logs shop -n \\"$NS\\" -c adapter 2>/dev/null | wc -l); [ \\"$b\\" -gt \\"$a\\" ]"]}, {"label": "오류가 아닌 줄은 내보내지 않는다", "cmd": ["sh", "-c", "[ -n \\"$(kubectl logs shop -n \\"$NS\\" -c adapter 2>/dev/null)\\" ] && ! kubectl logs shop -n \\"$NS\\" -c adapter 2>/dev/null | grep -qv \\"level=error\\""]}]', '[{"title": "사이드카 컨테이너", "url": "https://kubernetes.io/docs/concepts/workloads/pods/sidecar-containers/"}, {"title": "볼륨: emptyDir", "url": "https://kubernetes.io/docs/concepts/storage/volumes/#emptydir"}, {"title": "Job", "url": "https://kubernetes.io/docs/concepts/workloads/controllers/job/"}]'
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 944 AND order_index = 1);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 944, 2, '끝나지 않는 Job 을 네이티브 사이드카로 고치기', 'Job `backup` 이 끝나도록 `/tmp/backup.yaml` 을 고쳐 다시 만드세요. 지금은 본 작업 `main` 이 3초 만에 끝났는데도, 로그를 따라 읽는 `shipper` 가 일반 컨테이너라 멈추지 않아 Job 이 완료되지 않습니다. `shipper` 를 **네이티브 사이드카**로 바꾸면 `main` 이 끝날 때 함께 정리됩니다. `main` 의 명령은 고치지 않습니다.', '`shipper` 를 `containers` 에서 `initContainers` 로 옮기고 `restartPolicy: Always` 를 붙입니다(`kubectl explain pod.spec.initContainers.restartPolicy`). Job 의 Pod 템플릿은 고칠 수 없으니 `kubectl delete job backup` 뒤 다시 `apply` 하고, `kubectl wait --for=condition=complete job/backup` 으로 기다리세요.', 'kubectl delete job backup
cat > /tmp/backup.yaml <<''EOF''
apiVersion: batch/v1
kind: Job
metadata:
  name: backup
spec:
  backoffLimit: 0
  template:
    spec:
      restartPolicy: Never
      terminationGracePeriodSeconds: 1
      volumes:
      - name: logs
        emptyDir: {}
      initContainers:
      - name: shipper
        image: busybox:1.36
        restartPolicy: Always
        resources: {requests: {cpu: 5m, memory: 8Mi}, limits: {cpu: 50m, memory: 32Mi}}
        volumeMounts: [{name: logs, mountPath: /logs}]
        command: [sh, -c, ''tail -F /logs/backup.log'']
      containers:
      - name: main
        image: busybox:1.36
        resources: {requests: {cpu: 5m, memory: 8Mi}, limits: {cpu: 50m, memory: 32Mi}}
        volumeMounts: [{name: logs, mountPath: /logs}]
        command: [sh, -c, ''echo backup start >> /logs/backup.log; sleep 3; echo backup done >> /logs/backup.log'']
EOF
kubectl apply -f /tmp/backup.yaml
kubectl wait --for=condition=complete job/backup --timeout=60s

# 일반 컨테이너가 하나라도 돌고 있으면 Pod 는 끝나지 않는다. 네이티브 사이드카는 앱 컨테이너보다 먼저 뜨고, 앱 컨테이너가 모두 끝나면 kubelet 이 정리해 Job 이 완료된다', '["sh", "-c", "rm -f /tmp/*.txt /tmp/*.yaml; kubectl delete job,pod --all -n \\"$NS\\" --ignore-not-found --grace-period=1 --wait=true --timeout=90s >/dev/null 2>&1\\ncat > /tmp/backup.yaml <<''EOF''\\napiVersion: batch/v1\\nkind: Job\\nmetadata:\\n  name: backup\\nspec:\\n  backoffLimit: 0\\n  template:\\n    spec:\\n      restartPolicy: Never\\n      terminationGracePeriodSeconds: 1\\n      volumes:\\n      - name: logs\\n        emptyDir: {}\\n      containers:\\n      - name: shipper\\n        image: busybox:1.36\\n        resources: {requests: {cpu: 5m, memory: 8Mi}, limits: {cpu: 50m, memory: 32Mi}}\\n        volumeMounts: [{name: logs, mountPath: /logs}]\\n        command: [sh, -c, ''tail -F /logs/backup.log'']\\n      - name: main\\n        image: busybox:1.36\\n        resources: {requests: {cpu: 5m, memory: 8Mi}, limits: {cpu: 50m, memory: 32Mi}}\\n        volumeMounts: [{name: logs, mountPath: /logs}]\\n        command: [sh, -c, ''echo backup start >> /logs/backup.log; sleep 3; echo backup done >> /logs/backup.log'']\\nEOF\\nkubectl apply -n \\"$NS\\" -f /tmp/backup.yaml >/dev/null\\nfor i in $(seq 1 60); do s=$(kubectl get pods -n \\"$NS\\" -l job-name=backup -o jsonpath=''{.items[0].status.containerStatuses[?(@.name==\\"main\\")].state.terminated.reason}'' 2>/dev/null); [ -n \\"$s\\" ] && break; sleep 1; done"]', '["sh", "-c", "( [ \\"$(kubectl get job backup -n \\"$NS\\" -o jsonpath=''{.spec.template.spec.initContainers[?(@.name==\\"shipper\\")].restartPolicy}'' 2>/dev/null)\\" = Always ] && [ \\"$(kubectl get job backup -n \\"$NS\\" -o jsonpath=''{.spec.template.spec.containers[*].name}'' 2>/dev/null)\\" = main ] ) && ( kubectl get job backup -n \\"$NS\\" -o jsonpath=''{.spec.template.spec.containers[0].command}'' 2>/dev/null | grep -q \\"sleep 3\\" ) && ( [ \\"$(kubectl get job backup -n \\"$NS\\" -o jsonpath=''{.status.succeeded}'' 2>/dev/null)\\" = 1 ] )"]', 'terminal', NULL, NULL, NULL, NULL, NULL, '[{"label": "shipper 가 네이티브 사이드카다", "cmd": ["sh", "-c", "[ \\"$(kubectl get job backup -n \\"$NS\\" -o jsonpath=''{.spec.template.spec.initContainers[?(@.name==\\"shipper\\")].restartPolicy}'' 2>/dev/null)\\" = Always ] && [ \\"$(kubectl get job backup -n \\"$NS\\" -o jsonpath=''{.spec.template.spec.containers[*].name}'' 2>/dev/null)\\" = main ]"]}, {"label": "main 의 명령은 그대로다", "cmd": ["sh", "-c", "kubectl get job backup -n \\"$NS\\" -o jsonpath=''{.spec.template.spec.containers[0].command}'' 2>/dev/null | grep -q \\"sleep 3\\""]}, {"label": "Job 이 완료됐다", "cmd": ["sh", "-c", "[ \\"$(kubectl get job backup -n \\"$NS\\" -o jsonpath=''{.status.succeeded}'' 2>/dev/null)\\" = 1 ]"]}]', '[{"title": "사이드카 컨테이너", "url": "https://kubernetes.io/docs/concepts/workloads/pods/sidecar-containers/"}, {"title": "볼륨: emptyDir", "url": "https://kubernetes.io/docs/concepts/storage/volumes/#emptydir"}, {"title": "Job", "url": "https://kubernetes.io/docs/concepts/workloads/controllers/job/"}]'
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 944 AND order_index = 2);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 944, 3, '앰배서더 컨테이너', '앱은 언제나 `localhost:6379` 로만 캐시에 붙도록 만들어져 있습니다. 환경마다 실제 캐시 주소·인증 방식이 다른데 앱 코드는 고치고 싶지 않습니다. 같은 Pod 에 붙일 도우미로 알맞은 것은?', '앱 대신 바깥과 이야기해 주는 "대리인" 입니다.', NULL, NULL, '[]', 'choice', '["앱 로그 형식을 바꾸는 어댑터 컨테이너", "localhost:6379 에서 받아 실제 캐시로 전달하는 프록시 컨테이너(앰배서더)", "앱보다 먼저 설정 파일을 만들고 끝나는 init 컨테이너", "실제 캐시 주소를 적은 hostAliases"]', 1, '앰배서더는 앱이 보기에는 localhost 의 서비스처럼 보이고, 실제로는 환경에 맞는 주소·인증·재시도로 바깥과 통신합니다. 어댑터는 반대로 앱의 출력을 바깥이 원하는 모양으로 바꾸고, init 컨테이너는 시작 전에 한 번만 돕니다. hostAliases 는 이름만 바꿀 뿐 인증 방식은 다루지 못합니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 944 AND order_index = 3);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 944, 4, '파이프 뒤에서 바로 내보내기', '어댑터가 오류 줄을 쌓아 두지 않고 **한 줄씩 바로** 내보내게 하는 awk 프로그램입니다. 빈칸을 채우세요.', '1번 풀이에서 print 뒤에 부른 함수입니다.', NULL, NULL, '[]', 'fill', '["fflush", "flush", "sync", "close"]', NULL, '출력이 터미널이 아니라 파이프나 파일이면 프로그램은 출력을 모아 두었다가 한꺼번에 내보내는 경우가 많습니다. awk 의 `fflush()` 는 모아 둔 출력을 바로 내보내서 `kubectl logs` 에 곧바로 보이게 합니다. GNU grep 이라면 `--line-buffered` 가 같은 역할을 합니다.', '[0]', 'tail -F /var/log/app/app.log | awk ''/level=error/ {print; {0}()}''', NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 944 AND order_index = 4);
