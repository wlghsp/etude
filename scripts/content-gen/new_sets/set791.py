import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 791: 설정이 Pod 에 닿지 않거나 엉뚱하게 닿을 때 — 실행되지 않는 정기 작업, 실행되지 않는 설정 스크립트(권한·줄 끝),
# envFrom 접두사 오타, ConfigMap 을 바꿔도 낡은 값을 보는 경로, apply 가 지우지 못하는 환경 변수, 흔적 없이 사라지는 실패한 Job.
# 목적: 단원 7(워크로드와 설정)의 실습 비중을 높인다. 이벤트·describe·로그·실제 Pod 안의 값에서 원인을 읽고 가장 작은 수정만 한다.
# 비교한 세트와 새로운 점:
#  1 nightly(Forbid): 233/297/489/499/682(concurrencyPolicy·history·Replace)는 "설정을 만드는" 문제. 여기는 설정 오류로 멈춘 이전 Job 이
#    Forbid 때문에 이후 모든 실행을 막는 연쇄를 읽는다(CreateContainerConfigError 236/629/23 는 Pod 하나만, Job·CronJob 층위가 아님).
#    CronJob 이 직접 만든 Job 만 active 로 센다는 점 때문에 setup 이 실제 스케줄 실행을 기다린다.
#  2 runner: 489/740 은 Secret defaultMode/권한(읽기). 여기는 ConfigMap 에 담은 스크립트의 실행 비트(RunContainerError, permission denied).
#  3 billing: 487/500 은 envFrom prefix 를 "만드는" 문제, 497 은 optional. 여기는 앱 로그가 요구하는 이름과 Pod 의 실제 환경 변수를 대조해
#    접두사 오타(밑줄 빠짐)를 찾는 진단(Pod 는 Running 이라 상태만 봐서는 모른다).
#  4 api/worker/gateway: 629(subPath)·645·33·236(ConfigMap 고치고 재시작)은 "한 Pod 에 반영". 여기는 같은 ConfigMap 을 쓰는 세 Deployment 중
#    낡은 값을 보는 쪽만 가려내 그것만 다시 시작한다(필요 없는 재시작 금지).
#  5 shop: 666/694/671 은 파일에서 지운 "오브젝트"·replicas·last-applied. 여기는 kubectl set env 로 클러스터에만 붙은 환경 변수가
#    apply·diff 로는 보이지도 지워지지도 않는 함정을 찾는다.
#  6 sync-orders: 499 는 한도 값을 정하는 문제. 여기는 한도 0 때문에 실패한 Job·Pod 가 몇 초 만에 사라져 원인을 볼 수 없는 증상에서 시작한다.
#  7 cleaner: 629/646 은 spec 문제. 여기는 파일이 있는데 "no such file" 이 나는 CRLF(데이터 문제)로, ConfigMap 내용을 고쳐 재시작한다.
# 학습자 네임스페이스는 $NS, 샌드박스는 python3·jq 없음. 이미지는 busybox:1.36 만 쓴다(quest-images.txt 에 있음).

CLEAN = ("rm -rf /tmp/lab /tmp/*.txt /tmp/*.yaml /tmp/*.sh /tmp/*.log; mkdir -p /tmp/lab; "
         "kubectl delete cronjob/nightly cronjob/sync-orders deploy/billing deploy/shop deploy/api deploy/worker deploy/gateway deploy/cleaner "
         "pod/runner cm/report-cfg cm/db-conf cm/cache-conf cm/banner cm/runner-scripts cm/cleanup-script -n $NS "
         "--ignore-not-found --grace-period=1 --wait=true --timeout=80s >/dev/null 2>&1; "
         "kubectl delete job -n $NS --all --wait=true --timeout=60s >/dev/null 2>&1")

READY = lambda kind, name: f'[ "$(kubectl get {kind} {name} -n "$NS" -o jsonpath=\'{{.status.conditions[?(@.type=="Ready")].status}}\' 2>/dev/null)" = True ]'
# 한 Deployment 의 Running 인 Pod 이름 하나 (Terminating 은 STATUS 열이 달라 걸러진다)
PODOF = lambda app: f'kubectl get pods -n "$NS" -l app={app} --no-headers 2>/dev/null | awk \'$3=="Running"{{print $1; exit}}\''

b = SetBuilder(791, '설정이 Pod 에 닿지 않을 때: 멈춘 정기 작업, 실행 안 되는 스크립트, 접두사 오타, 낡은 값, 파일에 없는 환경 변수',
               '설정을 만들 줄 아는 것과, 설정이 제대로 닿았는지 확인하는 것은 다릅니다. 설정 키 하나가 빠져 이전 실행이 안 끝나는 바람에 멈춘 정기 작업, ConfigMap 에 담은 스크립트가 시작조차 못 하는 이유(실행 권한, 줄 끝 문자), envFrom 접두사 오타, 같은 ConfigMap 을 바꿨는데 어떤 Deployment 만 낡은 값을 보는지, apply 로는 지워지지 않는 환경 변수, 실패한 Job 의 흔적이 사라질 때의 대응까지 이벤트·로그·실제 Pod 안의 값을 읽어 가며 가장 작은 수정으로 고쳐 봅니다.',
               'k8s', 'k8s', 7, 90, '🧩',
               [{"title": "ConfigMap", "url": "https://kubernetes.io/docs/concepts/configuration/configmap/"}, {"title": "CronJob", "url": "https://kubernetes.io/docs/concepts/workloads/controllers/cron-jobs/"}, {"title": "Pod 에 환경 변수 전달하기", "url": "https://kubernetes.io/docs/tasks/inject-data-application/define-environment-variable-container/"}, {"title": "Kubernetes 오브젝트 선언적 관리", "url": "https://kubernetes.io/docs/tasks/manage-kubernetes-objects/declarative-config/"}], 791)

# 1 ─ 멈춘 정기 작업
NIGHTLY = CLEAN + """
kubectl create configmap report-cfg -n $NS --from-literal=recipient=team@example.com >/dev/null
kubectl apply -n $NS -f - >/dev/null <<'EOF'
apiVersion: batch/v1
kind: CronJob
metadata:
  name: nightly
spec:
  schedule: "* * * * *"
  concurrencyPolicy: Forbid
  jobTemplate:
    spec:
      backoffLimit: 2
      template:
        spec:
          restartPolicy: Never
          containers:
          - name: report
            image: busybox:1.36
            command: ["sh", "-c", "echo sending report to $RECIPIENT"]
            env:
            - name: RECIPIENT
              valueFrom:
                configMapKeyRef:
                  name: report-cfg
                  key: RECIPIENT
EOF
# CronJob 이 직접 만든 첫 Job 이 설정 오류로 멈출 때까지 기다린다(다음 분 경계까지 최대 60초 + 시작 몇 초)
for i in $(seq 1 85); do
  kubectl get pods -n $NS -o jsonpath='{.items[*].status.containerStatuses[*].state.waiting.reason}' 2>/dev/null | grep -q CreateContainerConfigError && break
  sleep 1
done
true"""
STUCK = '[ -z "$(kubectl get pods -n "$NS" -o jsonpath=\'{.items[*].status.containerStatuses[*].state.waiting.reason}\' 2>/dev/null | grep CreateContainerConfigError)" ]'
b.nt('정기 작업이 어느 날부터 실행되지 않는다',
     '`$NS` 의 CronJob `nightly` 는 매 분 보고서를 보내도록 만들어 두었는데, **한동안 새 실행이 하나도 생기지 않습니다.** 원인을 찾아 고치세요.\n\n- CronJob 의 `concurrencyPolicy` 와 일정(`suspend` 포함)은 **바꾸지 않습니다.**\n- 보고서 설정은 계속 ConfigMap `report-cfg` 에서 받아야 합니다.\n- 고친 뒤 이전 실행이 마저 끝나고, 새 실행도 정상으로 끝나야 합니다.',
     '`get cronjob` 의 ACTIVE 열과 `get jobs`, 그 Job 의 Pod 를 차례로 따라가 보세요. 이전 실행이 왜 끝나지 않는지는 Pod 의 이벤트에 적혀 있습니다.',
     "kubectl get cronjob nightly\nkubectl get jobs\nkubectl get pods\nkubectl describe pods | grep -i \"find key\"\n# couldn't find key RECIPIENT in ConfigMap ... : 키 이름의 대소문자가 다르다\nkubectl patch configmap report-cfg --type merge -p '{\"data\":{\"RECIPIENT\":\"team@example.com\"}}'\nkubectl wait --for=condition=complete job --all --timeout=60s\n\n# 설정 오류로 멈춘 Pod 는 '실패' 로 세어지지 않아 Job 이 끝나지 않고, Forbid 때문에 이후 실행이 모두 건너뛰어진다",
     NIGHTLY, [chk('정기 작업의 겹침 금지와 일정 설정이 그대로다', '[ "$(kubectl get cronjob nightly -n "$NS" -o jsonpath=\'{.spec.concurrencyPolicy}{"|"}{.spec.suspend}{"|"}{.spec.schedule}\')" = "Forbid||* * * * *" ] || [ "$(kubectl get cronjob nightly -n "$NS" -o jsonpath=\'{.spec.concurrencyPolicy}{"|"}{.spec.suspend}{"|"}{.spec.schedule}\')" = "Forbid|false|* * * * *" ]'),
              chk('보고서 설정은 계속 ConfigMap 에서 받는다', 'kubectl get cronjob nightly -n "$NS" -o jsonpath=\'{..configMapKeyRef.name}{..configMapRef.name}\' | grep -q report-cfg'),
              chk('멈춰 있는 Pod 가 없다', STUCK),
              chk('새로 만든 실행이 끝까지 성공하고 받는 사람이 로그에 찍힌다', 'j=chk-$$; kubectl create job "$j" --from=cronjob/nightly -n "$NS" >/dev/null 2>&1 && kubectl wait --for=condition=complete "job/$j" -n "$NS" --timeout=9s >/dev/null 2>&1 && kubectl logs "job/$j" -n "$NS" 2>/dev/null | grep -q team@example.com; r=$?; kubectl delete job "$j" -n "$NS" --wait=false >/dev/null 2>&1; [ $r -eq 0 ]')])

# 2 ─ 실행 비트가 없는 스크립트
RUNNER = CLEAN + """
cat > /tmp/lab/run.sh <<'EOF'
#!/bin/sh
echo "runner up: ready-4f2a"
exec sleep 7200
EOF
kubectl create configmap runner-scripts -n $NS --from-file=run.sh=/tmp/lab/run.sh >/dev/null
rm -f /tmp/lab/run.sh
cat > /tmp/lab/runner.yaml <<'EOF'
apiVersion: v1
kind: Pod
metadata:
  name: runner
spec:
  terminationGracePeriodSeconds: 1
  containers:
  - name: runner
    image: busybox:1.36
    command: ["/scripts/run.sh"]
    volumeMounts:
    - name: scripts
      mountPath: /scripts
  volumes:
  - name: scripts
    configMap:
      name: runner-scripts
EOF
kubectl apply -n $NS -f /tmp/lab/runner.yaml >/dev/null
for i in $(seq 1 40); do
  kubectl get pod runner -n $NS -o jsonpath='{.status.containerStatuses[0].state.waiting.reason}' 2>/dev/null | grep -q RunContainerError && break
  sleep 1
done
true"""
RUNNER_MD5 = '1a358690486d69053ff0d656d8aa1be7'
b.nt('ConfigMap 의 스크립트를 실행하려는데 컨테이너가 시작하지 못한다',
     'Pod `runner` 는 ConfigMap `runner-scripts` 를 `/scripts` 로 붙이고 그 안의 `run.sh` 를 실행하도록 `/tmp/lab/runner.yaml` 로 만들었는데, 컨테이너가 시작하지 못하고 계속 오류로 남습니다.\n\nPod 를 **고쳐서** `Ready` 로 만들고, `run.sh` 가 실제로 실행되어 로그에 `runner up: ` 줄이 남게 하세요.\n\n- ConfigMap `runner-scripts` 의 스크립트 내용은 **바꾸지 않습니다.**\n- 이미지는 그대로 `busybox:1.36` 입니다.',
     '시작하지 못한 이유는 Pod 의 상태 메시지나 이벤트에 한 줄로 적힙니다. ConfigMap 을 볼륨으로 붙인 파일은 기본으로 어떤 권한을 갖는지 떠올려 보세요. 컨테이너 스펙은 만든 뒤 바꿀 수 없는 부분이 많습니다.',
     "kubectl get pod runner\nkubectl describe pod runner | grep -A3 -i 'permission denied'\n# exec: \"/scripts/run.sh\": permission denied : 볼륨의 파일이 실행 권한 없이(0644) 붙었다\nsed -i 's/^      name: runner-scripts$/      name: runner-scripts\\n      defaultMode: 0755/' /tmp/lab/runner.yaml    # configMap 아래에 defaultMode 를 더한다\nkubectl delete pod runner --grace-period=1 --wait=true\nkubectl apply -f /tmp/lab/runner.yaml\nkubectl wait --for=condition=Ready pod/runner --timeout=60s\nkubectl logs runner\n\n# (대안) command 를 [\"sh\", \"/scripts/run.sh\"] 로 바꿔도 된다. 둘 다 스크립트 내용은 그대로다",
     RUNNER, [chk('Pod 가 Ready 다', READY('pod', 'runner')),
              chk('스크립트가 실행되어 로그에 남았다', 'kubectl logs runner -n "$NS" 2>/dev/null | grep -qx "runner up: ready-4f2a"'),
              chk('ConfigMap 의 스크립트를 쓰고 내용은 그대로다', '[ "$(kubectl get pod runner -n "$NS" -o jsonpath=\'{.spec.volumes[*].configMap.name}\' 2>/dev/null)" = runner-scripts ] && c=$(kubectl get pod runner -n "$NS" -o jsonpath=\'{.spec.containers[0].command[*]}\' 2>/dev/null) && [ -z "$(kubectl get pod runner -n "$NS" -o jsonpath=\'{.spec.containers[0].args[*]}\' 2>/dev/null)" ] && { [ "$c" = /scripts/run.sh ] || [ "$c" = "sh /scripts/run.sh" ] || [ "$c" = "/bin/sh /scripts/run.sh" ]; } && [ "$(kubectl get cm runner-scripts -n "$NS" -o jsonpath=\'{.data.run\\.sh}\' 2>/dev/null | md5sum | cut -c1-32)" = ' + RUNNER_MD5 + ' ]')])

# 3 ─ envFrom 접두사 오타
BILLING = CLEAN + """
kubectl create configmap db-conf -n $NS --from-literal=HOST=db.example.com --from-literal=PORT=5432 >/dev/null
kubectl create configmap cache-conf -n $NS --from-literal=HOST=cache.example.com --from-literal=PORT=6379 >/dev/null
kubectl apply -n $NS -f - >/dev/null <<'EOF'
apiVersion: apps/v1
kind: Deployment
metadata:
  name: billing
spec:
  replicas: 2
  selector:
    matchLabels: {app: billing}
  template:
    metadata:
      labels: {app: billing}
    spec:
      terminationGracePeriodSeconds: 1
      containers:
      - name: app
        image: busybox:1.36
        command:
        - sh
        - -c
        - |
          while true; do
            miss=""
            for v in DB_HOST DB_PORT CACHE_HOST CACHE_PORT; do
              eval "x=\\${$v:-}"
              [ -n "$x" ] || miss="$miss $v"
            done
            if [ -z "$miss" ]; then echo "config ok db=$DB_HOST:$DB_PORT cache=$CACHE_HOST:$CACHE_PORT"; else echo "config missing:$miss"; fi
            sleep 5
          done
        envFrom:
        - prefix: DB
          configMapRef:
            name: db-conf
        - prefix: CACHE_
          configMapRef:
            name: cache-conf
EOF
kubectl rollout status deploy/billing -n $NS --timeout=80s >/dev/null 2>&1
for i in $(seq 1 20); do
  kubectl logs deploy/billing -n $NS 2>/dev/null | grep -q 'config missing' && break
  sleep 1
done
true"""
BILL_OK = ('for p in $(kubectl get pods -n "$NS" -l app=billing --no-headers 2>/dev/null | awk \'$3=="Running"{print $1}\'); do '
           'kubectl logs "$p" -n "$NS" 2>/dev/null | tail -n 1; done')
b.nt('Pod 는 Running 인데 앱이 설정을 찾지 못한다',
     'Deployment `billing`(Pod 2개)은 문제없이 `Running` 인데, 앱 로그는 설정이 없다고 계속 알립니다. 앱은 `DB_HOST`, `DB_PORT`, `CACHE_HOST`, `CACHE_PORT` 네 환경 변수를 읽습니다. 설정은 ConfigMap `db-conf` 와 `cache-conf` 에서 `envFrom` 으로 받습니다.\n\n로그와 Pod 안의 실제 환경 변수를 견주어 원인을 찾아, **Deployment 만 고쳐서** 모든 Pod 의 로그가 `config ok` 로 시작하게 하세요.\n\n- 두 ConfigMap 의 내용은 **바꾸지 않습니다.**\n- 환경 변수를 `env` 로 직접 적지 않고 ConfigMap 에서 받습니다.',
     '`kubectl logs` 에 앱이 찾지 못하는 이름이 나옵니다. 같은 Pod 에서 `env` 를 읽어 지금 어떤 이름들이 실제로 만들어졌는지 보세요.',
     "kubectl logs deploy/billing | tail -2\nkubectl exec deploy/billing -- env | grep -E 'HOST|PORT'\n# DBHOST, DBPORT, CACHE_HOST ... : db-conf 쪽 접두사에 밑줄이 빠져 DB + HOST = DBHOST 가 되었다\nkubectl patch deploy billing --type json -p '[{\"op\":\"replace\",\"path\":\"/spec/template/spec/containers/0/envFrom/0/prefix\",\"value\":\"DB_\"}]'\nkubectl rollout status deploy/billing\nkubectl logs deploy/billing | tail -1",
     BILLING, [chk('새 Pod 들이 모두 준비되어 로그가 설정 정상이다', 'kubectl rollout status deploy/billing -n "$NS" --timeout=6s >/dev/null 2>&1 && n=$(' + BILL_OK + ' | grep -cx "config ok db=db.example.com:5432 cache=cache.example.com:6379"); [ "${n:-0}" -ge 2 ]'),
              chk('두 ConfigMap 의 내용은 그대로다', '[ "$(kubectl get cm db-conf -n "$NS" -o jsonpath=\'{.data}\' 2>/dev/null)" = \'{"HOST":"db.example.com","PORT":"5432"}\' ] && [ "$(kubectl get cm cache-conf -n "$NS" -o jsonpath=\'{.data}\' 2>/dev/null)" = \'{"HOST":"cache.example.com","PORT":"6379"}\' ]'),
              chk('Deployment 가 두 ConfigMap 을 envFrom 으로 받고 값을 직접 적지 않았다', 'e=$(kubectl get deploy billing -n "$NS" -o jsonpath=\'{.spec.template.spec.containers[0].envFrom[*].configMapRef.name}\' 2>/dev/null); echo "$e" | grep -qw db-conf && echo "$e" | grep -qw cache-conf && ! kubectl get deploy billing -n "$NS" -o jsonpath=\'{range .spec.template.spec.containers[0].env[*]}{.name}={.value}{"\\n"}{end}\' 2>/dev/null | grep -Eq "^(DB_|CACHE_).*=."')])

# 4 ─ 같은 ConfigMap, 세 가지 길
BANNER = CLEAN + """
kubectl create configmap banner -n $NS --from-literal=msg=v1 >/dev/null
for d in api worker gateway; do
  case $d in
    api) USE='        env:
        - name: MSG
          valueFrom:
            configMapKeyRef: {name: banner, key: msg}'; MOUNT='' ;;
    worker) USE=''; MOUNT='        volumeMounts:
        - {name: b, mountPath: /conf}' ;;
    gateway) USE=''; MOUNT='        volumeMounts:
        - {name: b, mountPath: /legacy/msg, subPath: msg}' ;;
  esac
  kubectl apply -n $NS -f - >/dev/null <<EOF
apiVersion: apps/v1
kind: Deployment
metadata:
  name: $d
spec:
  replicas: 1
  selector:
    matchLabels: {app: $d}
  template:
    metadata:
      labels: {app: $d}
    spec:
      terminationGracePeriodSeconds: 1
      containers:
      - name: app
        image: busybox:1.36
        command: ["sh", "-c", "exec sleep 7200"]
$USE
$MOUNT
      volumes:
      - name: b
        configMap:
          name: banner
EOF
done
for d in api worker gateway; do kubectl rollout status deploy/$d -n $NS --timeout=80s >/dev/null 2>&1; done
sleep 2
kubectl patch configmap banner -n $NS --type merge -p '{"data":{"msg":"v2"}}' >/dev/null
# 마운트한 폴더의 파일이 새 값으로 바뀔 때까지 기다린다(kubelet 이 동기화하는 시간, 최대 100초)
for i in $(seq 1 100); do
  p=$(kubectl get pods -n $NS -l app=worker --no-headers | awk '$3=="Running"{print $1; exit}')
  [ "$(kubectl exec $p -n $NS -- cat /conf/msg 2>/dev/null)" = v2 ] && break
  sleep 1
done
true"""
CM_MSG = 'echo v2'
b.nt('ConfigMap 을 바꿨는데 일부 Deployment 만 낡은 값을 쓴다',
     'ConfigMap `banner` 의 `msg` 를 방금 `v1` 에서 `v2` 로 바꿨습니다. 이 값을 쓰는 Deployment `api`, `worker`, `gateway` 가 있습니다. 셋은 각자 다른 방식(환경 변수 `MSG`, 폴더 `/conf` 마운트, 파일 하나만 `/legacy/msg` 로 마운트)으로 하나씩 읽습니다. 어느 것이 어느 방식인지는 Deployment 를 보고 확인하세요.\n\n세 곳에서 실제로 보이는 값을 확인해, **여전히 `v1` 을 보는 Deployment 의 이름**을 `/tmp/restart.txt` 에 한 줄에 하나씩 적고, **그 Deployment 만** 다시 시작해 `v2` 를 보게 하세요. 새 값을 이미 보는 Deployment 의 Pod 는 건드리지 않습니다.',
     '`kubectl exec` 로 각 Pod 안에서 환경 변수와 파일을 직접 읽어 보세요. 각 방식이 ConfigMap 의 변경을 언제 보는지 떠올려 보면 어느 쪽을 다시 시작해야 할지 알 수 있습니다.',
     "kubectl exec deploy/api -- sh -c 'echo $MSG'        # v1 (환경 변수는 시작 때 한 번만 읽는다)\nkubectl exec deploy/worker -- cat /conf/msg           # v2 (폴더 마운트는 바뀐 걸 따라간다)\nkubectl exec deploy/gateway -- cat /legacy/msg        # v1 (subPath 는 따라가지 않는다)\nprintf 'api\\ngateway\\n' > /tmp/restart.txt\nkubectl rollout restart deploy/api deploy/gateway\nkubectl rollout status deploy/api\nkubectl rollout status deploy/gateway",
     BANNER, [chk('다시 시작이 필요했던 Deployment 이름만 적었다', '[ "$(sed \'s/^[[:space:]]*//;s/[[:space:]]*$//\' /tmp/restart.txt 2>/dev/null | sed \'/^$/d\' | sort | tr \'\\n\' \' \')" = "api gateway " ]'),
              chk('api 는 새 값을 환경 변수로 본다', 'kubectl rollout status deploy/api -n "$NS" --timeout=8s >/dev/null 2>&1; p=$(' + PODOF('api') + '); [ -n "$p" ] && [ "$(kubectl exec "$p" -n "$NS" -- sh -c \'echo $MSG\' 2>/dev/null)" = "$(' + CM_MSG + ')" ]'),
              chk('gateway 는 새 값을 파일로 본다', 'kubectl rollout status deploy/gateway -n "$NS" --timeout=8s >/dev/null 2>&1; p=$(' + PODOF('gateway') + '); [ -n "$p" ] && [ "$(kubectl exec "$p" -n "$NS" -- cat /legacy/msg 2>/dev/null)" = "$(' + CM_MSG + ')" ]'),
              chk('worker 는 다시 시작하지 않았다', 'p=$(' + PODOF('worker') + '); [ -n "$p" ] && [ "$(kubectl exec "$p" -n "$NS" -- cat /conf/msg 2>/dev/null)" = v2 ] && [ "$(kubectl get deploy worker -n "$NS" -o jsonpath=\'{.metadata.annotations.deployment\\.kubernetes\\.io/revision}\' 2>/dev/null)" = 1 ] && pt=$(date -u -d "$(kubectl get pod "$p" -n "$NS" -o jsonpath=\'{.metadata.creationTimestamp}\' | sed \'s/T/ /;s/Z//\')" +%s) && rt=$(date -u -d "$(kubectl get rs -n "$NS" -l app=worker -o jsonpath=\'{.items[0].metadata.creationTimestamp}\' | sed \'s/T/ /;s/Z//\')" +%s) && [ "$((pt - rt))" -le 8 ]'),
              chk('ConfigMap 은 v2 그대로다', '[ "$(kubectl get cm banner -n "$NS" -o jsonpath=\'{.data}\' 2>/dev/null)" = \'{"msg":"v2"}\' ]')])

# 5 ─ 파일에는 없고 클러스터에만 있는 환경 변수
SHOP = CLEAN + """
cat > /tmp/lab/shop.yaml <<'EOF'
apiVersion: apps/v1
kind: Deployment
metadata:
  name: shop
spec:
  replicas: 1
  selector:
    matchLabels: {app: shop}
  template:
    metadata:
      labels: {app: shop}
    spec:
      terminationGracePeriodSeconds: 1
      containers:
      - name: web
        image: busybox:1.36
        command: ["sh", "-c", "exec sleep 7200"]
        env:
        - {name: LOG_LEVEL, value: info}
        - {name: REGION, value: kr}
EOF
kubectl apply -n $NS -f /tmp/lab/shop.yaml >/dev/null
kubectl rollout status deploy/shop -n $NS --timeout=60s >/dev/null 2>&1
# 누군가 명령으로 환경 변수를 바꾸고 둘을 더했다. 이후 파이프라인이 파일을 다시 apply 해 LOG_LEVEL 은 돌아왔다
kubectl set env deploy/shop -n $NS LOG_LEVEL=debug TRACE_SQL=on FEATURE_BETA=1 >/dev/null
kubectl rollout status deploy/shop -n $NS --timeout=60s >/dev/null 2>&1
kubectl apply -n $NS -f /tmp/lab/shop.yaml >/dev/null
kubectl rollout status deploy/shop -n $NS --timeout=60s >/dev/null 2>&1
true"""
SHOP_ENV = 'kubectl get deploy shop -n "$NS" -o jsonpath=\'{range .spec.template.spec.containers[0].env[*]}{.name}={.value}{"\\n"}{end}\' 2>/dev/null | sort | tr "\\n" " "'
b.nt('파일을 다시 apply 해도 클러스터가 파일과 다르게 동작한다',
     '`/tmp/lab/shop.yaml` 은 Deployment `shop` 의 정본이고, 배포 파이프라인은 이 파일을 `kubectl apply` 합니다. 그런데 클러스터의 `shop` 은 파일과 다르게 동작하고(로그가 너무 많이 나옵니다), 파일을 다시 apply 해도, `kubectl diff` 로 비교해도 차이가 나오지 않습니다.\n\n파일에는 없는데 **클러스터의 `shop` 에만 있는 환경 변수의 이름**을 `/tmp/extra.txt` 에 한 줄에 하나씩 적고, 클러스터의 환경 변수를 파일과 똑같이 만드세요.\n\n- `/tmp/lab/shop.yaml` 은 **고치지 않습니다.**\n- Deployment 를 지우고 다시 만들지 않습니다.',
     '파일과 클러스터가 같다고 생각하기 전에, 클러스터에서 실제 환경 변수 목록을 직접 읽어 파일과 나란히 놓고 보세요. apply 가 무엇을 기준으로 바꾸고 지우는지 생각해 보세요.',
     "cat /tmp/lab/shop.yaml\nkubectl get deploy shop -o jsonpath='{range .spec.template.spec.containers[0].env[*]}{.name}={.value}{\"\\n\"}{end}'\nprintf 'FEATURE_BETA\\nTRACE_SQL\\n' > /tmp/extra.txt\nkubectl set env deploy/shop TRACE_SQL- FEATURE_BETA-\nkubectl rollout status deploy/shop\n\n# apply 는 \"지난번 apply 한 내용\" 에 있던 항목만 지운다. set env 로 붙은 변수는 거기 없어서 파일에 없어도 남고, kubectl diff 도 보여 주지 않는다\n# (대안: kubectl replace -f /tmp/lab/shop.yaml 은 파일 내용으로 통째로 바꾼다)",
     SHOP, [chk('클러스터에만 있던 환경 변수 이름을 적었다', '[ "$(sed \'s/^[[:space:]]*//;s/[[:space:]]*$//\' /tmp/extra.txt 2>/dev/null | sed \'/^$/d\' | sort | tr \'\\n\' \' \')" = "FEATURE_BETA TRACE_SQL " ]'),
            chk('클러스터의 환경 변수가 파일과 같다', '[ "$(' + SHOP_ENV + ')" = "LOG_LEVEL=info REGION=kr " ]'),
            chk('파일은 그대로고 Deployment 를 새로 만들지 않았다', 'grep -q "LOG_LEVEL, value: info" /tmp/lab/shop.yaml && grep -q "REGION, value: kr" /tmp/lab/shop.yaml && ! grep -Eq "TRACE_SQL|FEATURE_BETA" /tmp/lab/shop.yaml && [ "$(kubectl get deploy shop -n "$NS" -o jsonpath=\'{.metadata.annotations.deployment\\.kubernetes\\.io/revision}\' 2>/dev/null)" -ge 4 ]'),
            chk('Pod 도 새 설정으로 떠 있다', 'kubectl rollout status deploy/shop -n "$NS" --timeout=8s >/dev/null 2>&1; p=$(' + PODOF('shop') + '); [ -n "$p" ] && [ "$(kubectl exec "$p" -n "$NS" -- env 2>/dev/null | grep -E "^(LOG_LEVEL|REGION|TRACE_SQL|FEATURE_BETA)=" | sort | tr "\\n" " ")" = "LOG_LEVEL=info REGION=kr " ]')])

# 6 ─ 사라지는 실패 기록
SYNC = CLEAN + """
cat > /tmp/lab/sync.yaml <<'EOF'
apiVersion: batch/v1
kind: CronJob
metadata:
  name: sync-orders
spec:
  schedule: "0 3 * * *"
  successfulJobsHistoryLimit: 0
  failedJobsHistoryLimit: 0
  jobTemplate:
    spec:
      backoffLimit: 0
      template:
        spec:
          restartPolicy: Never
          containers:
          - name: sync
            image: busybox:1.36
            command: ["sh", "-c", "echo starting sync; echo \\"upstream refused the request, ticket $(date +%s%N)\\"; exit 3"]
EOF
kubectl apply -n $NS -f /tmp/lab/sync.yaml >/dev/null
true"""
SYNC_JOBS = 'kubectl get jobs -n "$NS" -o jsonpath=\'{range .items[*]}{.metadata.name}{" "}{.metadata.ownerReferences[0].name}{"\\n"}{end}\' 2>/dev/null | awk \'$2=="sync-orders"{print $1}\''
b.nt('실패했다는 알림은 오는데 Job 도 로그도 남아 있지 않다',
     '매일 새벽 3시에 도는 CronJob `sync-orders`(`/tmp/lab/sync.yaml`)가 실패한다는 알림이 왔습니다. 그런데 `kubectl get jobs`, `kubectl get pods` 를 봐도 아무것도 없어 원인을 볼 수 없습니다.\n\n실패한 실행이 **남도록 CronJob 을 고치고**, 지금 한 번 직접 실행해(일정을 기다리지 마세요) 로그의 **마지막 줄**을 `/tmp/why.txt` 에 저장하세요.\n\n- 일정과 컨테이너 명령은 바꾸지 않습니다.',
     'CronJob 은 끝난 Job 을 몇 개까지 남길지 정하는 필드가 있습니다. 기본값과 지금 값을 비교해 보세요. 한 번 실행해 볼 때는 그 CronJob 의 작업 틀을 그대로 쓰는 `create job` 옵션을 쓰면 됩니다.',
     "kubectl get cronjob sync-orders -o yaml | grep -i historylimit\n# failedJobsHistoryLimit: 0 : 실패한 Job 도 끝나자마자 지워진다. 파일의 값을 1 이상으로 고친다\nsed -i 's/failedJobsHistoryLimit: 0/failedJobsHistoryLimit: 1/' /tmp/lab/sync.yaml\nkubectl apply -f /tmp/lab/sync.yaml\nkubectl create job run-1 --from=cronjob/sync-orders\nkubectl wait --for=condition=failed job/run-1 --timeout=60s\nkubectl get pods\nkubectl logs job/run-1 | tail -n 1 > /tmp/why.txt\ncat /tmp/why.txt",
     SYNC, [chk('실패한 실행을 남기도록 정해졌다', 'v=$(kubectl get cronjob sync-orders -n "$NS" -o jsonpath=\'{.spec.failedJobsHistoryLimit}\' 2>/dev/null); [ -z "$v" ] || [ "$v" -ge 1 ]'),
            chk('일정과 컨테이너 명령은 그대로다', '[ "$(kubectl get cronjob sync-orders -n "$NS" -o jsonpath=\'{.spec.schedule}{"|"}{.spec.jobTemplate.spec.template.spec.containers[0].command[2]}\' 2>/dev/null | md5sum | cut -c1-32)" = bfb5e339f50544a7a130cdace9cc46a2 ]'),
            chk('저장한 줄이 남아 있는 실패한 실행의 로그와 같다', 'w=$(tail -n 1 /tmp/why.txt 2>/dev/null | tr -d "\\r"); [ -n "$w" ] && ' + SYNC_JOBS + ' | while read j; do l=$(kubectl logs "job/$j" -n "$NS" 2>/dev/null | tail -n 1); [ "$l" = "$w" ] && echo match; done | grep -q match')])

# 7 ─ 줄 끝이 CRLF 인 스크립트
CLEANER = CLEAN + """
printf '#!/bin/sh\\r\\necho "cleaner up: ready-91c3"\\r\\nexec sleep 7200\\r\\n' > /tmp/lab/cleanup.sh
kubectl create configmap cleanup-script -n $NS --from-file=cleanup.sh=/tmp/lab/cleanup.sh >/dev/null
rm -f /tmp/lab/cleanup.sh
kubectl apply -n $NS -f - >/dev/null <<'EOF'
apiVersion: apps/v1
kind: Deployment
metadata:
  name: cleaner
spec:
  replicas: 1
  selector:
    matchLabels: {app: cleaner}
  template:
    metadata:
      labels: {app: cleaner}
    spec:
      terminationGracePeriodSeconds: 1
      containers:
      - name: cleaner
        image: busybox:1.36
        command: ["/scripts/cleanup.sh"]
        volumeMounts:
        - {name: scripts, mountPath: /scripts}
      volumes:
      - name: scripts
        configMap:
          name: cleanup-script
          defaultMode: 0755
EOF
for i in $(seq 1 60); do
  kubectl logs deploy/cleaner -n $NS 2>/dev/null | grep -q 'no such file' && break
  sleep 1
done
true"""
b.nt('스크립트 파일이 분명히 있는데 "no such file" 로 죽는다',
     'Deployment `cleaner` 의 Pod 가 계속 재시작합니다. ConfigMap `cleanup-script` 를 `/scripts` 로 마운트해 `/scripts/cleanup.sh` 를 실행하는데, 로그에는 그 파일이 **없다**는 오류가 나옵니다. 파일은 분명히 마운트되어 있고 실행 권한도 있습니다.\n\n원인을 찾아 고쳐서 `cleaner` 가 정상으로 떠 있고 로그에 `cleaner up: ` 줄이 남게 하세요.\n\n- Deployment 의 명령과 마운트 방식은 **바꾸지 않습니다.**',
     '오류 메시지는 "스크립트 파일" 이 아니라 그 파일 첫 줄이 가리키는 실행기(인터프리터)를 못 찾을 때도 같게 나옵니다. 보이지 않는 문자가 섞였는지 `od -c` 처럼 글자를 하나씩 보여 주는 도구로 ConfigMap 의 값을 들여다보세요.',
     "kubectl logs deploy/cleaner | tail -2\nkubectl get cm cleanup-script -o jsonpath='{.data.cleanup\\.sh}' | od -c | head\n# \\r \\n : 줄 끝이 윈도우식(CRLF)이라 첫 줄이 '#!/bin/sh\\r' 이 되어 그런 실행기가 없다는 오류가 난다\nkubectl get cm cleanup-script -o jsonpath='{.data.cleanup\\.sh}' | tr -d '\\r' > /tmp/cleanup.sh\nkubectl create configmap cleanup-script --from-file=cleanup.sh=/tmp/cleanup.sh --dry-run=client -o yaml | kubectl replace -f -\nkubectl rollout restart deploy/cleaner\nkubectl rollout status deploy/cleaner\nkubectl logs deploy/cleaner",
     CLEANER, [chk('스크립트에서 CR 문자가 사라졌다', 'kubectl get cm cleanup-script -n "$NS" -o jsonpath=\'{.data.cleanup\\.sh}\' 2>/dev/null | grep -q "cleaner up: ready-91c3" && ! kubectl get cm cleanup-script -n "$NS" -o jsonpath=\'{.data.cleanup\\.sh}\' 2>/dev/null | grep -q "$(printf \'\\r\')"'),
              chk('Pod 가 Ready 이고 로그에 스크립트가 실행된 줄이 있다', 'kubectl rollout status deploy/cleaner -n "$NS" --timeout=8s >/dev/null 2>&1; t="cleaner up: ready-91c3"; p=$(' + PODOF('cleaner') + '); [ -n "$t" ] && [ -n "$p" ] && kubectl logs "$p" -n "$NS" 2>/dev/null | grep -qx "$t"'),
              chk('Deployment 의 명령과 마운트는 그대로다', '[ "$(kubectl get deploy cleaner -n "$NS" -o jsonpath=\'{.spec.template.spec.containers[0].command[*]}{"|"}{.spec.template.spec.containers[0].volumeMounts[0].mountPath}{"|"}{.spec.template.spec.volumes[0].configMap.name}\' 2>/dev/null)" = "/scripts/cleanup.sh|/scripts|cleanup-script" ]')])

# 8 choice
b.choice('설정 오류로 멈춘 Pod 가 있는 Job',
         'Job 이 만든 Pod 가 `CreateContainerConfigError`(없는 ConfigMap 키를 참조) 로 멈춰 있습니다. Job 의 `backoffLimit` 은 기본값 6 입니다. 시간이 지나면 이 Job 은 어떻게 될까요?',
         '컨테이너가 한 번이라도 시작되어 실패한 것과, 시작조차 못 한 것을 Job 이 같게 세는지 생각해 보세요.',
         ['시작 못 한 Pod 는 실패로 안 세어 계속 실행 중이다', '6번 다시 시도한 뒤 Job 이 Failed 로 끝난다', '바로 Failed 로 표시되고 멈춘 Pod 는 지워진다', '몇 번 재시도한 뒤 건너뛰고 Complete 로 끝난다'], 0,
         '컨테이너가 시작되지 못한 Pod 는 실패한 Pod 로 세어지지 않아 `backoffLimit` 이 줄지 않습니다. 그래서 Job 은 `Running` 에 `failed` 도 0 인 채로 오래 남고, 그 Job 을 만든 CronJob 이 `concurrencyPolicy: Forbid` 면 이후 실행이 모두 건너뛰어집니다. 설정을 채워 주면 kubelet 이 곧 다시 시도해 끝납니다.')
# 9 fill
b.fill('스크립트로 실행할 ConfigMap 볼륨의 권한', 'ConfigMap 을 볼륨으로 붙인 파일을 컨테이너에서 직접 실행하려고 합니다. 파일의 권한은 **소유자는 읽기·쓰기·실행, 나머지는 읽기·실행**이어야 합니다. 빈칸에 들어갈 값은?',
       '권한 숫자는 YAML 에서 8진수로 쓰는 규칙이 있습니다. 쓰는 모양까지 살펴보세요.',
       "volumes:\n- name: scripts\n  configMap:\n    name: runner-scripts\n    defaultMode: {0}", ['0755', '755', '0644', '0700', '0777'], [0],
       '`0755` 는 소유자 rwx, 그룹·나머지 r-x 입니다. 앞의 `0` 이 8진수 표시이고, `755` 처럼 쓰면 10진수 755 로 읽혀 허용 범위(0777 = 511) 를 넘어 거부됩니다. 같은 이유로 `400` 은 거부되지 않고 10진수 400(8진수 0620)이 되어 엉뚱한 권한이 붙습니다. `0644` 는 실행 권한이 없어 `permission denied`, `0700` 은 소유자 외에는 읽지도 못하고, `0777` 은 누구나 쓸 수 있습니다.')
# 10 order
b.order('멈춘 정기 작업을 조사해 고치는 순서', 'CronJob 이 최근 실행 기록 없이 멈춰 있습니다(겹침 금지 설정, 보고서 설정은 ConfigMap 에서 받음). 아래 네 단계를 순서에 맞게 놓으세요.', '각 단계가 앞 단계에서 얻는 정보를 쓰는지 살펴보세요.',
         ['create job --from 으로 새 실행을 만들어 끝까지 성공하는지 확인한다', '그 Job 의 Pod 를 describe 해 이벤트에서 멈춘 이유를 읽는다', 'ConfigMap 에 빠진 키를 채운다', 'get cronjob·get jobs 로 끝나지 않은 Job 의 이름을 찾는다'], [3, 1, 2, 0],
         '먼저 어떤 Job 이 끝나지 않았는지 알아야 그 Pod 를 열 수 있고, 이벤트에서 이유(빠진 키)를 읽어야 무엇을 채울지 정해집니다. 채운 뒤에야 새 실행이 끝까지 성공하는지 확인할 수 있습니다.')

if __name__ == '__main__':
    preview(b)
