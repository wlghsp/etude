import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 645: k8s 워크로드와 설정 손연습 — Job podFailurePolicy, 이름 있는 두 포트 Service, Secret stringData, envFrom 겹침 우선순위,
# requests>limits 로 거부된 매니페스트 고치기, DaemonSet 이력·ControllerRevision, ConfigMap 수정 뒤 Pod 반영.
# 겹침 확인: category=k8s 의 terminal 퀘스트 제목 전체(세트 6~647)와 세트 236·497 의 퀴즈 제목을 대조했다.
#   뺀 주제(이미 있음): Job completions·backoffLimit·activeDeadline·ttl(22/233/483/493), CronJob suspend·--from·concurrencyPolicy(233/489/497/499),
#   selector 오타(23/227/348), HPA(22/494), set env --from(236/500), revisionHistoryLimit·strategy(26/496), named targetPort(499).
#   뺀 것(2차 점검): Deployment --to-revision(230/345/500), set resources(22/351), rollout pause·resume(26/345/496).
#   ConfigMap 수정 뒤 반영(33/236 에 있으나 여기서는 Pod 상태로 채점해 순서 실수를 잡는다).
# 이미지 받기는 기다리지 않는다. Running 이 필요한 확인은 학습자가 wait 로 기다리고, 체크는 결과 상태만 본다.

K = 'kubectl -n "$NS"'
CLEAN = "rm -rf /tmp/*.txt /tmp/*.yaml; "

b = SetBuilder(645, 'k8s 워크로드와 설정 손연습: Job podFailurePolicy, 이름 있는 두 포트, Secret stringData, envFrom 겹침 우선순위, 거부된 리소스 매니페스트 고치기, DaemonSet 이력, 설정 바꾼 뒤 반영',
               '단원에서 읽기로 배운 것을 직접 해 봅니다. 재시도해도 소용없는 실패에서 Job 을 바로 끝내기, 이름이 있는 두 포트를 가진 Service 만들기, 평문으로 쓰는 Secret(stringData) 적용하기, 같은 이름이 겹칠 때 환경 변수 우선순위 확인하기, requests 가 limits 보다 커서 거부된 매니페스트 고치기, DaemonSet 의 이력을 읽고 되돌리기, ConfigMap 을 바꾼 뒤 Pod 에 새 값 반영하기를 합니다.',
               'k8s', 'k8s', 7, 230, '🛠️',
               [{"title": "Jobs", "url": "https://kubernetes.io/docs/concepts/workloads/controllers/job/"}, {"title": "Secrets", "url": "https://kubernetes.io/docs/concepts/configuration/secret/"}, {"title": "DaemonSet", "url": "https://kubernetes.io/docs/concepts/workloads/controllers/daemonset/"}, {"title": "Service", "url": "https://kubernetes.io/docs/concepts/services-networking/service/"}], 645)


# 1
b.nt('재시도해도 소용없는 실패는 바로 끝내기',
     '`/tmp/picky.yaml` 은 이름이 `picky` 인 Job 입니다. 컨테이너가 종료 코드 **42**(설정 오류라 몇 번을 다시 해도 같은 결과)로 끝나는데, `backoffLimit: 6` 이라 6번이나 다시 시도합니다. **종료 코드 42 가 나오면 재시도 없이 Job 을 바로 실패로 끝내도록** 파일을 고쳐 적용하세요. Job 이 실패로 끝날 때까지 기다린 뒤 끝내세요. (Job 의 규칙은 만든 뒤 고칠 수 없습니다. 이미 적용했다면 먼저 Job 을 지우고 다시 만드세요.)',
     'Job spec 에는 실패한 Pod 의 종료 코드를 보고 Job 을 어떻게 할지 정하는 규칙 목록 항목이 있습니다(참고 문서). 이 규칙을 쓰려면 Pod 의 restartPolicy 가 Never 여야 합니다.',
     "cat > /tmp/picky.yaml <<'EOF'\napiVersion: batch/v1\nkind: Job\nmetadata:\n  name: picky\nspec:\n  backoffLimit: 6\n  podFailurePolicy:\n    rules:\n    - action: FailJob\n      onExitCodes:\n        containerName: main\n        operator: In\n        values: [42]\n  template:\n    spec:\n      restartPolicy: Never\n      containers:\n      - name: main\n        image: busybox\n        command: [\"sh\", \"-c\", \"exit 42\"]\nEOF\nkubectl apply -n $NS -f /tmp/picky.yaml\nkubectl wait --for=condition=failed job/picky -n $NS --timeout=120s\nkubectl get job picky -n $NS -o jsonpath='{.status.failed} {.status.conditions[0].reason}'\n\n# 실패한 Pod 는 1개뿐이고 사유는 PodFailurePolicy. 규칙이 없으면 backoff 간격을 두고 7개까지 실패 Pod 가 쌓인다",
     CLEAN + K + " delete job picky --ignore-not-found --wait=false >/dev/null 2>&1\n"
     + "cat > /tmp/picky.yaml <<'EOF'\napiVersion: batch/v1\nkind: Job\nmetadata:\n  name: picky\nspec:\n  backoffLimit: 6\n  template:\n    spec:\n      restartPolicy: Never\n      containers:\n      - name: main\n        image: busybox\n        command: [\"sh\", \"-c\", \"exit 42\"]\nEOF",
     [chk('Job 이 있다', K + ' get job picky >/dev/null 2>&1'),
      chk('종료 코드로 Job 을 끝내는 규칙이 있다', '[ "$(' + K + ' get job picky -o jsonpath="{.spec.podFailurePolicy.rules[0].action}")" = FailJob ]'),
      chk('규칙 때문에 Job 이 실패로 끝났다', '[ "$(' + K + " get job picky -o jsonpath='{.status.conditions[?(@.type==\"Failed\")].reason}')\" = PodFailurePolicy ]"),
      chk('다시 시도하지 않았다', '[ "$(' + K + ' get job picky -o jsonpath="{.status.failed}")" = 1 ]')])
# 2
b.nt('이름 있는 두 포트를 가진 Service',
     'Deployment `gate` 의 Pod 는 80 번 포트로 응답합니다. Service `gate-svc` 를 만들어 **두 포트**를 열어 주세요. 포트 `http`(번호 80)와 포트 `metrics`(번호 9090)이고, 둘 다 Pod 의 80 번 포트로 보냅니다. 포트에 이름을 붙이고, `gate` 의 Pod 를 고르도록 하세요.',
     '포트를 둘 이상 가진 Service 는 포트마다 이름이 있어야 합니다. `kubectl expose` 는 포트 하나만 다루므로 YAML 이 편합니다. `port` 는 Service 가 받는 번호, `targetPort` 는 Pod 로 보내는 번호입니다.',
     "cat > /tmp/svc.yaml <<'EOF'\napiVersion: v1\nkind: Service\nmetadata:\n  name: gate-svc\nspec:\n  selector:\n    app: gate\n  ports:\n  - name: http\n    port: 80\n    targetPort: 80\n  - name: metrics\n    port: 9090\n    targetPort: 80\nEOF\nkubectl apply -n $NS -f /tmp/svc.yaml\nkubectl get svc gate-svc -n $NS\n\n# 포트가 둘 이상이면 name 이 필수다(없으면 apply 가 거부된다). port 는 Service 쪽, targetPort 는 Pod 쪽 번호",
     CLEAN + K + " delete service gate-svc --ignore-not-found --wait=false >/dev/null 2>&1; " + K + " delete deployment gate --ignore-not-found --wait=false >/dev/null 2>&1\n" + K + " create deployment gate --image=nginx >/dev/null",
     [chk('Service 가 gate 의 Pod 를 고른다', '[ "$(' + K + ' get svc gate-svc -o jsonpath="{.spec.selector.app}")" = gate ]'),
      chk('http 포트가 맞다', '[ "$(' + K + " get svc gate-svc -o jsonpath='{.spec.ports[?(@.name==\"http\")].port}->{.spec.ports[?(@.name==\"http\")].targetPort}')\" = '80->80' ]"),
      chk('metrics 포트가 맞다', '[ "$(' + K + " get svc gate-svc -o jsonpath='{.spec.ports[?(@.name==\"metrics\")].port}->{.spec.ports[?(@.name==\"metrics\")].targetPort}')\" = '9090->80' ]")])
# 3
b.nt('평문으로 적는 Secret',
     '`/tmp/secret.yaml` 로 Secret `api-key` 를 만들려는데 `kubectl apply` 가 오류를 냅니다. 토큰 값은 `s3cret-value` 이고, **직접 base64 로 바꾸지 않고** 파일을 고쳐서 적용하세요. 적용된 뒤 Secret 에 저장된 `token` 이 `s3cret-value` 여야 합니다.',
     '`data` 아래 값은 base64 여야 합니다. Secret 에는 평문으로 써도 저장할 때 알아서 바꿔 주는 다른 필드가 있습니다.',
     "kubectl apply -n $NS -f /tmp/secret.yaml   # 오류: illegal base64\nsed -i 's/^data:/stringData:/' /tmp/secret.yaml\nkubectl apply -n $NS -f /tmp/secret.yaml\nkubectl get secret api-key -n $NS -o jsonpath='{.data.token}' | base64 -d; echo\n\n# stringData 는 쓰기 전용 편의 필드다. 저장될 때 base64 로 바뀌어 data 에 들어가고, get -o yaml 에는 stringData 가 보이지 않는다",
     CLEAN + K + " delete secret api-key --ignore-not-found >/dev/null 2>&1\n"
     + "cat > /tmp/secret.yaml <<'EOF'\napiVersion: v1\nkind: Secret\nmetadata:\n  name: api-key\ntype: Opaque\ndata:\n  token: s3cret-value\nEOF",
     [chk('Secret 이 있다', K + ' get secret api-key >/dev/null 2>&1'),
      chk('파일에서 data 를 stringData 로 고쳤다', "v=$(grep -v '^[[:space:]]*#' /tmp/secret.yaml); echo \"$v\" | grep -q '^stringData:' && ! echo \"$v\" | grep -q '^data:'"),
      chk('저장된 토큰이 맞다', '[ "$(' + K + ' get secret api-key -o jsonpath="{.data.token}" | base64 -d)" = s3cret-value ]')])
# 4
b.nt('같은 이름이 겹치면 누가 이길까',
     'ConfigMap `base` 와 Secret `override` 에 모두 `LEVEL` 이라는 키가 있습니다 (값은 각각 `from-configmap`, `from-secret`). Pod `probe` 를 만들어 **`echo $LEVEL` 을 한 번 출력하고 끝나게** 하세요(이미지 `busybox`, restartPolicy `Never`). 환경 변수는 `env` 로 직접 적지 말고 **두 리소스 모두 `envFrom` 으로** 가져오되, 출력되는 값이 **`from-secret`** 이 되도록 하세요. 끝난 뒤 로그로 확인하세요.',
     '키가 겹치면 `envFrom` 목록에서 어느 쪽 값이 남는지 규칙이 있습니다. 한 번 만들어 보고 로그를 보면서 순서를 정해도 됩니다. Pod 의 envFrom 은 만든 뒤 고칠 수 없으니 바꿀 때는 지우고 다시 만드세요.',
     "cat > /tmp/probe.yaml <<'EOF'\napiVersion: v1\nkind: Pod\nmetadata:\n  name: probe\nspec:\n  restartPolicy: Never\n  containers:\n  - name: probe\n    image: busybox\n    command: [\"sh\", \"-c\", \"echo $LEVEL\"]\n    envFrom:\n    - configMapRef:\n        name: base\n    - secretRef:\n        name: override\nEOF\nkubectl apply -n $NS -f /tmp/probe.yaml\nkubectl wait --for=jsonpath='{.status.phase}'=Succeeded pod/probe -n $NS --timeout=120s\nkubectl logs probe -n $NS\n\n# 같은 키가 여러 envFrom 에 있으면 목록에서 뒤에 오는 쪽이 이긴다. (env 로 직접 적은 값은 envFrom 보다 우선한다)",
     CLEAN + K + " delete pod probe --ignore-not-found --grace-period=1 --wait=true --timeout=60s >/dev/null 2>&1; " + K + " delete configmap base --ignore-not-found >/dev/null 2>&1; " + K + " delete secret override --ignore-not-found >/dev/null 2>&1\n"
     + K + " create configmap base --from-literal=LEVEL=from-configmap >/dev/null\n" + K + " create secret generic override --from-literal=LEVEL=from-secret >/dev/null",
     [chk('Pod 가 끝까지 실행됐다', '[ "$(' + K + ' get pod probe -o jsonpath="{.status.phase}")" = Succeeded ]'),
      chk('ConfigMap 다음에 Secret 순서로 envFrom 에 넣었다', '[ "$(' + K + " get pod probe -o jsonpath='{range .spec.containers[0].envFrom[*]}{.configMapRef.name}{.secretRef.name} {end}')\" = 'base override ' ]"),
      chk('값을 직접 적지 않고 환경 변수를 출력한다', 'c=$(' + K + " get pod probe -o jsonpath='{.spec.containers[0].command} {.spec.containers[0].args}'); echo \"$c\" | grep -q LEVEL && ! echo \"$c\" | grep -q from-secret"),
      chk('env 로 직접 적지 않았다', '[ -z "$(' + K + ' get pod probe -o jsonpath="{.spec.containers[0].env}")" ]'),
      chk('출력된 값이 원하는 쪽이다', K + ' logs probe 2>/dev/null | grep -qx from-secret')])
# 5
b.nt('requests 가 limits 보다 커서 거부될 때',
     '`/tmp/api.yaml` 로 Deployment `api` 를 올리려는데 `kubectl apply` 가 거부됩니다. 오류 메시지를 읽고, **limits 는 그대로 두고** 파일의 requests 를 고쳐서 적용하세요. requests 는 CPU `100m`, 메모리 `64Mi` 가 되어야 합니다.',
     '오류 메시지에 어느 값이 어느 값보다 크다고 나옵니다. requests 는 최소 보장량이라 limits 를 넘을 수 없습니다. 파일을 고친 뒤 다시 적용하세요.',
     "kubectl apply -n $NS -f /tmp/api.yaml   # Invalid value: \"500m\": must be less than or equal to cpu limit\nsed -i 's/cpu: 500m/cpu: 100m/; s/memory: 64Mi/memory: 64Mi/' /tmp/api.yaml\ngrep -n -A6 resources /tmp/api.yaml\nkubectl apply -n $NS -f /tmp/api.yaml\nkubectl get deployment api -n $NS -o jsonpath='{.spec.template.spec.containers[0].resources}'\n\n# requests 는 스케줄러가 자리를 찾는 기준, limits 는 넘을 수 없는 상한이다. requests > limits 이면 API 서버가 만들기 전에 거부한다. 거부되면 Deployment 자체가 생기지 않는다",
     CLEAN + K + " delete deployment api --ignore-not-found --wait=false >/dev/null 2>&1\n"
     + "cat > /tmp/api.yaml <<'EOF'\napiVersion: apps/v1\nkind: Deployment\nmetadata:\n  name: api\nspec:\n  replicas: 1\n  selector:\n    matchLabels:\n      app: api\n  template:\n    metadata:\n      labels:\n        app: api\n    spec:\n      containers:\n      - name: api\n        image: nginx\n        resources:\n          requests:\n            cpu: 500m\n            memory: 64Mi\n          limits:\n            cpu: 200m\n            memory: 128Mi\nEOF",
     [chk('Deployment 가 만들어졌다', K + ' get deployment api >/dev/null 2>&1'),
      chk('limits 는 그대로다', '[ "$(' + K + ' get deployment api -o jsonpath="{.spec.template.spec.containers[0].resources.limits.cpu}-{.spec.template.spec.containers[0].resources.limits.memory}")" = 200m-128Mi ]'),
      chk('requests 가 맞다', '[ "$(' + K + ' get deployment api -o jsonpath="{.spec.template.spec.containers[0].resources.requests.cpu}-{.spec.template.spec.containers[0].resources.requests.memory}")" = 100m-64Mi ]'),
      chk('파일도 고쳐져 있다', "grep -q 'cpu: 100m' /tmp/api.yaml && ! grep -q 'cpu: 500m' /tmp/api.yaml")])
# 6
b.nt('DaemonSet 도 되돌릴 수 있다',
     'DaemonSet `agent` 의 이미지를 `busybox:1.36` 에서 `busybox:1.37` 로 올렸더니 문제가 생겼습니다. **이전 버전으로 되돌리고**, DaemonSet 의 이력이 **몇 개의 리비전**으로 저장되어 있는지 세어 `/tmp/n.txt` 에 저장하세요. (번호만)',
     'Deployment 의 rollout 명령은 DaemonSet 에도 같은 모양으로 씁니다. DaemonSet 의 리비전은 ReplicaSet 이 아니라 다른 종류의 오브젝트로 저장됩니다. 이름을 모르면 `kubectl api-resources` 로 찾아보세요.',
     "kubectl rollout history daemonset/agent -n $NS\nkubectl rollout undo daemonset/agent -n $NS\nkubectl get controllerrevisions -n $NS -l app=agent --no-headers | wc -l > /tmp/n.txt\ncat /tmp/n.txt\nkubectl get daemonset agent -n $NS -o jsonpath='{.spec.template.spec.containers[0].image}'\n\n# DaemonSet·StatefulSet 의 리비전은 ControllerRevision 으로 저장된다. 되돌려도 개수는 2 그대로이고, 옛 리비전이 맨 위 번호로 다시 올라온다",
     CLEAN + K + " delete daemonset agent --ignore-not-found --wait=false >/dev/null 2>&1\n"
     + "cat <<'EOF' | " + K + " apply -f - >/dev/null\napiVersion: apps/v1\nkind: DaemonSet\nmetadata:\n  name: agent\nspec:\n  selector:\n    matchLabels:\n      app: agent\n  template:\n    metadata:\n      labels:\n        app: agent\n    spec:\n      containers:\n      - name: agent\n        image: busybox:1.36\n        command: [\"sleep\", \"3600\"]\nEOF\nsleep 2\n"
     + K + " set image daemonset/agent agent=busybox:1.37 >/dev/null",
     [chk('지금 이전 이미지를 쓴다', '[ "$(' + K + ' get daemonset agent -o jsonpath="{.spec.template.spec.containers[0].image}")" = busybox:1.36 ]'),
      chk('리비전 개수를 저장했다', '[ -s /tmp/n.txt ]'),
      chk('저장한 개수가 실제와 같다', '[ "$(tr -dc 0-9 < /tmp/n.txt)" = "$(' + K + ' get controllerrevisions -l app=agent --no-headers | grep -c .)" ] && [ "$(tr -dc 0-9 < /tmp/n.txt)" -ge 2 ]')])
# 7
b.nt('ConfigMap 을 바꾸고 Pod 에 반영하기',
     'Deployment `greeter` 의 Pod 는 ConfigMap `banner` 의 `msg` 값을 **환경 변수**로 읽어 로그에 출력합니다. `msg` 를 `welcome` 으로 바꾸고, **떠 있는 Pod 들이 모두 새 값을 쓰게** 하세요. Deployment 는 지우고 다시 만들지 말고 서비스가 끊기지 않게 교체하세요. 끝나면 모든 Pod 의 로그가 `welcome` 이어야 합니다.',
     '환경 변수는 Pod 가 시작될 때 한 번만 읽습니다. 무엇을 먼저 하고 무엇을 나중에 해야 새 값이 들어가는지 생각해 보세요. Pod 가 준비될 때까지는 기다려야 합니다.',
     "kubectl create configmap banner -n $NS --from-literal=msg=welcome --dry-run=client -o yaml | kubectl apply -n $NS -f -\nkubectl rollout restart deployment/greeter -n $NS\nkubectl rollout status deployment/greeter -n $NS --timeout=120s\nkubectl logs deployment/greeter -n $NS\n\n# 환경 변수는 시작 때 한 번만 읽으므로 ConfigMap 만 바꾸면 기존 Pod 는 옛 값 그대로다. 순서도 중요하다: 재시작을 먼저 하면 새 Pod 가 옛 값을 읽는다. 볼륨으로 마운트한 ConfigMap 은 잠시 뒤 파일이 갱신된다(subPath 로 마운트한 파일은 예외)",
     CLEAN + K + " delete deployment greeter --ignore-not-found --wait=false >/dev/null 2>&1; " + K + " delete configmap banner --ignore-not-found >/dev/null 2>&1\n"
     + K + " create configmap banner --from-literal=msg=hello >/dev/null\n"
     + "cat <<'EOF' | " + K + " apply -f - >/dev/null\napiVersion: apps/v1\nkind: Deployment\nmetadata:\n  name: greeter\nspec:\n  replicas: 2\n  selector:\n    matchLabels:\n      app: greeter\n  template:\n    metadata:\n      labels:\n        app: greeter\n    spec:\n      containers:\n      - name: greeter\n        image: busybox\n        command: [\"sh\", \"-c\", \"echo $MSG; sleep 3600\"]\n        env:\n        - name: MSG\n          valueFrom:\n            configMapKeyRef:\n              name: banner\n              key: msg\nEOF\n"
     + K + " get deployment greeter -o jsonpath='{.metadata.uid}' > /tmp/.greeter_uid",
     [chk('ConfigMap 의 값이 바뀌었다', '[ "$(' + K + ' get configmap banner -o jsonpath="{.data.msg}")" = welcome ]'),
      chk('Deployment 는 지우고 다시 만든 것이 아니다', '[ "$(' + K + ' get deployment greeter -o jsonpath="{.metadata.uid}")" = "$(cat /tmp/.greeter_uid)" ]'),
      chk('Pod 가 새 값을 쓴다', 'pods=$(' + K + ' get pods -l app=greeter --no-headers | grep -v Terminating | awk \'{print $1}\'); [ "$(echo $pods | wc -w)" -ge 2 ] || exit 1; bad=0; for p in $pods; do [ "$(' + K + ' logs $p 2>/dev/null)" = welcome ] || bad=1; done; [ $bad = 0 ]')])
# 8
b.choice('재시도해도 소용없는 실패', 'Job 의 컨테이너가 설정 파일이 잘못돼 종료 코드 42 로 끝납니다. 몇 번을 다시 해도 같은 결과입니다. 쓸데없는 재시도를 막고 Job 을 바로 실패로 끝내는 가장 알맞은 방법은?', '1번 실습에서 한 일입니다.',
         ["podFailurePolicy 에 종료 코드 42 일 때 FailJob 규칙을 둔다", "backoffLimit 을 더 크게 올려 재시도 사이 간격이 길어지게 한다", "restartPolicy 를 Always 로 바꿔 같은 Pod 안에서만 다시 시작하게 한다", "ttlSecondsAfterFinished 를 0 으로 두어 실패한 Pod 를 바로 끝낸다"], 0,
         '`podFailurePolicy` 는 실패한 Pod 의 종료 코드를 보고 Job 을 바로 실패시키거나(FailJob) 재시도 횟수에서 빼는 등의 규칙을 정합니다. backoffLimit 을 올리면 재시도만 늘고, Job 의 Pod 는 restartPolicy 가 Always 일 수 없으며, ttlSecondsAfterFinished 는 끝난 Job 을 치우는 시간일 뿐 실패 처리와 상관없습니다.')
# 9
b.fill('평문으로 쓰는 Secret 필드', 'Secret YAML 에서 값을 base64 로 바꾸지 않고 평문으로 적으려고 합니다. 빈칸에 들어갈 필드 이름은?', '3번 실습의 오류를 떠올려 보세요.',
       'apiVersion: v1\nkind: Secret\nmetadata:\n  name: api-key\n{0}:\n  token: s3cret-value', ['stringData', 'data', 'binaryData', 'plainData', 'immutable'], [0],
       '`stringData` 는 평문을 적으면 저장할 때 base64 로 바꿔 `data` 에 넣어 주는 쓰기 전용 필드입니다. `data` 는 base64 값만 받고, `binaryData` 는 ConfigMap 의 필드이며, `plainData` 는 없는 이름이고, `immutable` 은 값이 아니라 true/false 입니다.')
# 10
b.order('거부된 매니페스트를 고치는 순서', '파일로 Deployment 를 적용하는데 API 서버가 거부했습니다. 문제를 풀고 결과까지 확인하는 순서로 놓으세요.', '각 단계는 바로 앞 단계의 결과를 입력으로 씁니다.',
         ['kubectl get 으로 적용된 값이 의도와 같은지 확인한다', 'kubectl apply 를 했더니 오류가 나서 거부 사유를 읽는다', '다시 kubectl apply 로 적용한다', '오류가 가리킨 파일의 값을 고친다'], [1, 3, 2, 0],
         '거부 사유를 읽어야 무엇을 고칠지 알고, 고친 뒤에야 다시 적용할 수 있으며, 확인은 적용이 끝난 뒤에만 의미가 있습니다. 앞 단계의 결과가 다음 단계의 입력이므로 순서는 하나뿐입니다.')

if __name__ == '__main__':
    preview(b)
