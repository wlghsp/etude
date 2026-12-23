import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 735: 워크로드와 설정 손연습 7 (단원 7). 앞 손연습 세트: 487, 645, 666, 682, 694, 712 (같은 단원), 725·730(지난 두 라운드 k8s).
# 단원 7 퀴즈(132·134·136·145·147·289~293)의 ConfigMap·Secret·프로브·워크로드 주제를 "막혔을 때 어떻게 푸는가"로 해 보는 세트. (Helm 은 단원 11 몫이라 뺐다.)
# 비교한 것: DB 의 k8s 터미널·퀴즈 제목 전체, set64x~set73x 파일의 과제·퀴즈 제목(731~737 에는 k8s 세트가 없다).
#   가장 가까운 기존 것: 487·645·694·712(설정 주입·envFrom·ConfigMap 반영·쓰는 곳 찾기), 375·22(init 컨테이너 기본), 136·493·654·339(프로브 종류·타이밍·죽는 이유),
#   37·33(두 컨테이너 Pod 의 localhost 통신), 682·497(StatefulSet 볼륨·Parallel·partition), 20·336·289·492(라벨로 Pod 지우기·네임스페이스 정리·api-resources 나열), 649·669(리눅스 쪽 CRLF).
#   소스 검색 결과(CRLF 의 ConfigMap 스크립트 / 연쇄 재시작 / HOSTNAME 번호로 역할 고르기 / httpHeaders / Address in use / part-of 라벨로 여러 종류 지우기): k8s 쪽 0건이었다.
# 과제가 새로운 이유:
#   1 윈도 줄바꿈(CRLF)이 든 스크립트를 ConfigMap 으로 올려 Pod 가 계속 죽는 문제 (649·669·650 은 리눅스 파일·git 쪽, k8s 는 없음)
#   2 DB 점검을 생존 프로브에 걸어 DB 장애 때 Pod 가 연쇄 재시작되는 설계 문제 (136 은 개념 선택형, 493·654 는 종류·타이밍)
#   3 StatefulSet Pod 이름의 번호로 역할(primary/replica)별 설정을 고르기 (682 는 Pod 번호로 부르기, 497 은 Parallel·partition)
#   4 init 컨테이너로 ConfigMap 틀 + Secret 비밀번호 → 설정 파일 완성. 비밀번호에 / 가 들어 있어 sed 구분 글자를 골라야 한다 (375 는 init 기본 동작, 494 projected 는 한 폴더에 모으기만)
#   5 프로브가 Host 헤더 없이 404 를 받아 Ready 가 안 되는 문제 (136·493·654 는 경로·포트·타이밍; httpHeaders 는 처음)
#   6 한 Pod 안의 두 컨테이너가 같은 포트를 열려다 한쪽이 죽는 문제 (37·375 는 localhost 통신 성공 사례)
#   7 라벨 하나로 get all 이 안 보여 주는 종류까지 지우기, 이름만 비슷한 다른 앱은 남기기 (20·336 은 Pod 한 종류, 492 는 종류 나열만)
# 사실 확인(k3s v1.35, busybox:1.36): CR 이 든 sleep 3600 은 "invalid number" 로 죽는다 / 같은 포트를 연 두 번째 httpd 는 "bind: Address already in use" 로 종료(exit 1)하고 Pod 는 READY 1/2, STATUS Error 로 남는다 /
#   CronJob 이름 53자는 거부, 52자는 통과, Deployment 53자는 통과 / subPathExpr 은 $(ENV) 를 풀고 subPath 는 풀지 않는다.
# 샌드박스 한계: 학습자 edit 역할로 만들 수 있는 것만 쓴다(PVC 는 만들기만, 마운트하지 않아 Pending). 이미지는 busybox:1.36 과 nginx(노드에 있음)만 쓴다.
# 쿼터(pods 12, requests.cpu 2 …)가 빠듯해 Pod 는 적게 만들고 모두 terminationGracePeriodSeconds 1. 매 setup 이 앞 과제의 오브젝트를 이름으로 치운다.

K = 'kubectl -n "$NS"'
H = 'helm -n "$NS"'
CLEAN = ('rm -rf /tmp/lab /tmp/*.txt /tmp/*.yaml /tmp/*.sh /tmp/.s735_*; '
         + K + ' delete deploy app web portal catalog shop-archive reporter orders --ignore-not-found --wait=false >/dev/null 2>&1; '
         + K + ' delete sts node --ignore-not-found --wait=false >/dev/null 2>&1; '
         + K + ' delete pod warmup --ignore-not-found --grace-period=1 --wait=false >/dev/null 2>&1; '
         + K + ' delete svc portal catalog shop-legacy node --ignore-not-found >/dev/null 2>&1; '
         + K + ' delete cm app-tpl web-conf cart-env shop-notes job-script roles --ignore-not-found >/dev/null 2>&1; '
         + K + ' delete secret db-cred payment-key shop-token --ignore-not-found >/dev/null 2>&1; '
         + K + ' delete pvc search-index shop-old --ignore-not-found --wait=false >/dev/null 2>&1; '
         + K + ' delete ingress storefront --ignore-not-found >/dev/null 2>&1; '
         + K + ' delete networkpolicy shop-isolate --ignore-not-found >/dev/null 2>&1; '
         + K + ' delete cronjob nightly-sync --ignore-not-found >/dev/null 2>&1; '
         + K + ' delete sa shop-runner --ignore-not-found >/dev/null 2>&1; '
         + K + ' delete hpa catalog --ignore-not-found >/dev/null 2>&1\n')

DOCS = [{"title": "ConfigMap 을 볼륨으로 쓰기", "url": "https://kubernetes.io/docs/concepts/configuration/configmap/#using-configmaps-as-files-from-a-pod"},
        {"title": "프로브 설정 (liveness·readiness·httpGet)", "url": "https://kubernetes.io/docs/tasks/configure-pod-container/configure-liveness-readiness-startup-probes/"},
        {"title": "StatefulSet 의 Pod 이름과 번호", "url": "https://kubernetes.io/docs/concepts/workloads/controllers/statefulset/#pod-identity"},
        {"title": "init 컨테이너", "url": "https://kubernetes.io/docs/concepts/workloads/pods/init-containers/"},
        {"title": "한 Pod 의 컨테이너가 나누는 네트워크", "url": "https://kubernetes.io/docs/concepts/workloads/pods/#pod-networking"},
        {"title": "라벨과 셀렉터", "url": "https://kubernetes.io/docs/concepts/overview/working-with-objects/labels/"},
        {"title": "볼륨 마운트의 subPathExpr", "url": "https://kubernetes.io/docs/concepts/storage/volumes/#using-subpath-with-expanded-environment-variables"}]

b = SetBuilder(735, 'k8s 워크로드·설정 손연습 7: CRLF 스크립트 ConfigMap, DB 장애 때 연쇄 재시작하는 프로브, Pod 번호로 고르는 설정, init 으로 설정 완성, 프로브의 Host 헤더, 한 Pod 안의 포트 충돌, 라벨로 모든 종류 정리',
               '막혔을 때 푸는 방법을 해 봅니다. 윈도 줄바꿈이 든 스크립트를 ConfigMap 으로 올려 계속 죽는 Pod 고치기, DB 가 끊길 때 Pod 가 연달아 재시작되지 않게 프로브 역할 나누기, StatefulSet Pod 번호로 역할별 설정 고르기, '
               'init 컨테이너로 ConfigMap 틀과 Secret 비밀번호를 합친 설정 파일 만들기, 이름으로 불러야만 200 을 주는 서버의 프로브 고치기, 같은 포트를 열려다 죽는 두 컨테이너 고치기, 라벨 하나로 앱의 모든 종류 오브젝트 정리하기를 직접 해 봅니다.',
               'k8s', 'k8s', 7, 90, '🧩', DOCS, 735)

TREE = lambda d: 'cd /tmp/lab && find ' + d + ' -type f | sort | xargs md5sum | md5sum'

# ---------- 1. CRLF 스크립트 ConfigMap ----------
S1 = CLEAN + r"""t=$(date +%s)
mkdir -p /tmp/lab
printf '#!/bin/sh\r\necho "ready-%s"\r\ntouch /tmp/ready\r\nsleep 3600\r\n' $t > /tmp/lab/run.sh
cp /tmp/lab/run.sh /tmp/.s735_run
kubectl create configmap job-script -n "$NS" --from-file=run.sh=/tmp/lab/run.sh >/dev/null
kubectl apply -n "$NS" -f - >/dev/null <<'EOF'
apiVersion: apps/v1
kind: Deployment
metadata: {name: reporter}
spec:
  replicas: 1
  strategy: {type: Recreate}
  selector: {matchLabels: {app: reporter}}
  template:
    metadata: {labels: {app: reporter}}
    spec:
      terminationGracePeriodSeconds: 1
      containers:
      - name: main
        image: busybox:1.36
        command: [sh, /scripts/run.sh]
        volumeMounts:
        - {name: script, mountPath: /scripts}
      volumes:
      - name: script
        configMap: {name: job-script}
EOF
for i in $(seq 1 45); do r=$(kubectl get pod -n "$NS" -l app=reporter -o jsonpath='{.items[0].status.containerStatuses[0].restartCount}' 2>/dev/null); case "$r" in [1-9]*) break;; esac; sleep 1; done
true"""
RJ = lambda p: K + ' get deploy reporter -o jsonpath=\'' + p + '\' 2>/dev/null'
b.nt('스크립트는 그대로인데 매번 오류를 내며 계속 재시작하는 Pod',
     '동료가 준 스크립트 `/tmp/lab/run.sh` 를 ConfigMap `job-script` 로 올려 Deployment `reporter` 가 `sh /scripts/run.sh` 로 실행하게 했습니다. 동료의 PC 에서는 잘 돌았다는데, 여기서는 Pod 가 계속 재시작합니다.\n\n'
     '원인을 찾아 **ConfigMap 안의 스크립트를 고쳐서** 끝까지 실행되게 하세요(Deployment 의 실행 명령으로 우회하지 않습니다).\n\n'
     '- 스크립트가 하는 일(명령과 출력 글자)은 바꾸지 않습니다.\n'
     '- Deployment 는 ConfigMap `job-script` 에서 스크립트를 가져오는 구성을 그대로 씁니다.',
     'Pod 의 로그와 `describe` 에서 오류 메시지를 읽어 보세요. 메시지에 인용된 값이 눈에 보이는 글자와 똑같은지 의심해 보고, 파일 안의 보이지 않는 글자를 드러내는 도구를 찾아 보세요. ConfigMap 을 고친 뒤에는 이미 떠 있는 Pod 가 새 내용을 언제 받는지도 생각해 보세요.',
     "kubectl logs -n $NS deploy/reporter --previous                  # sleep: invalid number '3600\\r' (줄 끝에 눈에 안 보이는 \\r)\n"
     "cat -A /tmp/lab/run.sh                                           # 줄마다 ^M\n"
     "tr -d '\\r' < /tmp/lab/run.sh > /tmp/lab/run.fixed.sh\n"
     "kubectl create configmap job-script -n $NS --from-file=run.sh=/tmp/lab/run.fixed.sh --dry-run=client -o yaml | kubectl replace -f -\n"
     "kubectl rollout restart deploy/reporter -n $NS\nkubectl rollout status deploy/reporter -n $NS --timeout=90s\nkubectl logs -n $NS deploy/reporter\n\n"
     "# 윈도 파일은 줄 끝이 \\r\\n 이라 sh 가 명령 끝에 \\r 을 붙여 읽는다(sleep 3600\\r). ConfigMap 볼륨의 파일은 한참 뒤에야 갱신되므로 rollout restart 로 새 Pod 를 띄운다. 키 이름(run.sh)은 --from-file 이 파일 이름에서 가져온다",
     S1, [chk('Deployment reporter 가 새 Pod 로 준비됐다', '[ "$(' + RJ('{.status.readyReplicas}') + ')" = 1 ] && [ "$(' + RJ('{.status.updatedReplicas}') + ')" = 1 ] && [ "$(' + RJ('{.status.replicas}') + ')" = 1 ]'),
          chk('Pod 안의 스크립트가 줄 끝 문자만 정리된 원래 내용이다',
              '[ "$(' + K + ' exec deploy/reporter -- cat /scripts/run.sh 2>/dev/null)" = "$(tr -d \'\\r\' < /tmp/.s735_run)" ]'),
          chk('스크립트가 끝까지 실행됐다',
              'w=$(tr -d \'\\r\' < /tmp/.s735_run | sed -n \'s/^echo "\\(ready-[0-9]*\\)"$/\\1/p\'); [ -n "$w" ] && ' + K + ' exec deploy/reporter -- test -f /tmp/ready && ' + K + ' logs deploy/reporter 2>/dev/null | grep -qxF "$w"'),
          chk('스크립트는 ConfigMap job-script 에서 가져온다', RJ('{.spec.template.spec.volumes[*].configMap.name}') + ' | grep -qx job-script')])

# ---------- 2. 생존 프로브와 준비 프로브의 역할 ----------
S2 = CLEAN + r"""kubectl apply -n "$NS" -f - >/dev/null <<'EOF'
apiVersion: apps/v1
kind: Deployment
metadata: {name: orders}
spec:
  replicas: 2
  strategy: {type: Recreate}
  selector: {matchLabels: {app: orders}}
  template:
    metadata: {labels: {app: orders}}
    spec:
      terminationGracePeriodSeconds: 1
      containers:
      - name: app
        image: busybox:1.36
        command: [sh, -c, "touch /tmp/self-ok /tmp/db-ok; sleep 3600"]
        livenessProbe:
          exec: {command: [sh, -c, "test -f /tmp/self-ok && test -f /tmp/db-ok"]}
          initialDelaySeconds: 3
          periodSeconds: 3
          failureThreshold: 2
        readinessProbe:
          exec: {command: [test, -f, /tmp/self-ok]}
          periodSeconds: 2
EOF
kubectl rollout status deploy/orders -n "$NS" --timeout=60s >/dev/null 2>&1
true"""
OJ = lambda p: K + ' get deploy orders -o jsonpath=\'' + p + '\' 2>/dev/null'
# 프로브의 exec 명령을 NUL 로 나눠 그대로 꺼내(go-template) 실행 중인 Pod 안에서 돌려 본다. 파일을 지웠다 바로 되살리는 한 번의 exec 로 세 상태를 본다.
# 출력: "<둘 다 있음: 생존 준비> <db-ok 없음: 생존 준비> <self-ok 없음: 생존>" 의 종료 코드 다섯 개
BEH = r"""p=$(kubectl -n "$NS" get pod -l app=orders --field-selector=status.phase=Running -o jsonpath='{.items[0].metadata.name}' 2>/dev/null); [ -n "$p" ] || exit 1
tpl() { kubectl -n "$NS" get deploy orders -o go-template='{{range .spec.template.spec.containers}}{{range .'"$1"'.exec.command}}{{.}}{{"\x00"}}{{end}}{{end}}' 2>/dev/null | base64 | tr -d '\n'; }
L=$(tpl livenessProbe); R=$(tpl readinessProbe)
[ ${#L} -gt 8 ] && [ ${#R} -gt 8 ] || exit 1
out=$(kubectl -n "$NS" exec "$p" -- sh -c '
printf %s "$1" | base64 -d > /tmp/.pl; printf %s "$2" | base64 -d > /tmp/.pr
r() { xargs -0 sh -c "\"\$@\"" _ < "$1" >/dev/null 2>&1; echo $?; }
a=$(r /tmp/.pl); b=$(r /tmp/.pr)
rm -f /tmp/db-ok; c=$(r /tmp/.pl); d=$(r /tmp/.pr); touch /tmp/db-ok
rm -f /tmp/self-ok; e=$(r /tmp/.pl); touch /tmp/self-ok
rm -f /tmp/.pl /tmp/.pr
echo "$a $b $c $d $e"' _ "$L" "$R" 2>/dev/null)
"""
b.nt('DB 가 끊기면 모든 Pod 가 한꺼번에 재시작되는 Deployment',
     'Deployment `orders` 의 Pod 컨테이너에서 파일 `/tmp/self-ok` 는 **앱 프로세스가 살아 있는 동안**, 파일 `/tmp/db-ok` 는 **DB 에 연결된 동안**만 있다고 칩니다(DB 가 끊기면 `/tmp/db-ok` 가 사라집니다). 지금은 DB 에 장애가 나면 Pod 들이 줄줄이 **재시작**되어, 장애가 풀려도 한참 불안정합니다.\n\n'
     '고치는 목표: DB 가 끊기면 Pod 는 **재시작되지 않고 트래픽만 받지 않게**, 앱 프로세스 자체가 죽은 것은 **재시작**으로 복구되게 하세요. 두 파일은 위 의미 그대로 쓰고, 앱의 시작 명령은 바꾸지 않습니다. 두 점검은 지금처럼 exec 명령으로 파일을 확인하는 방식을 유지합니다. 복제본 2개가 모두 준비돼야 합니다.',
     '`kubectl describe pod` 로 컨테이너에 걸린 점검들이 각각 무엇을 보는지 읽어 보세요. Pod 하나에서 `/tmp/db-ok` 를 지워 보면(`kubectl exec`) 지금 구성에서 어떤 일이 일어나는지 볼 수 있습니다. 점검마다 실패했을 때 일어나는 일이 다릅니다.',
     "kubectl exec -n $NS deploy/orders -- rm /tmp/db-ok      # DB 가 끊긴 척\nsleep 10; kubectl get pod -n $NS -l app=orders           # RESTARTS 가 늘어난다 (생존 프로브가 db-ok 까지 점검하기 때문)\n"
     "kubectl patch deploy orders -n $NS --type=json -p '[\n"
     "  {\"op\":\"replace\",\"path\":\"/spec/template/spec/containers/0/livenessProbe/exec/command\",\"value\":[\"test\",\"-f\",\"/tmp/self-ok\"]},\n"
     "  {\"op\":\"replace\",\"path\":\"/spec/template/spec/containers/0/readinessProbe/exec/command\",\"value\":[\"sh\",\"-c\",\"test -f /tmp/self-ok && test -f /tmp/db-ok\"]}]'\n"
     "kubectl rollout status deploy/orders -n $NS --timeout=90s\n\n"
     "# 생존 프로브 실패는 컨테이너 재시작, 준비 프로브 실패는 Service 에서 빼기만 한다. 외부 의존(DB)은 준비 프로브로, 앱 자신의 생존만 생존 프로브로 본다. DB 점검을 생존 프로브에 걸면 DB 장애가 모든 Pod 의 재시작으로 번진다",
     S2, [chk('복제본 2개가 새 설정으로 준비됐다', '[ "$(' + OJ('{.status.readyReplicas}') + ')" = 2 ] && [ "$(' + OJ('{.status.updatedReplicas}') + ')" = 2 ] && [ "$(' + OJ('{.status.replicas}') + ')" = 2 ]'),
          chk('DB 가 끊겨도 재시작되지 않고, 앱이 죽으면 재시작되는 생존 점검이다', BEH + 'set -- $out; [ "$#" = 5 ] && [ "$1" = 0 ] && [ "$3" = 0 ] && [ "$5" != 0 ]'),
          chk('DB 가 끊기면 트래픽만 받지 않는 준비 점검이다', BEH + 'set -- $out; [ "$#" = 5 ] && [ "$2" = 0 ] && [ "$4" != 0 ]'),
          chk('앱의 시작 명령은 그대로다', '[ "$(' + OJ('{.spec.template.spec.containers[0].command[2]}') + ')" = "touch /tmp/self-ok /tmp/db-ok; sleep 3600" ]')])

# ---------- 3. StatefulSet Pod 번호로 설정 고르기 ----------
S3 = CLEAN + r"""t=$(date +%s)
kubectl create configmap roles -n "$NS" --from-literal=primary.conf="role=primary-$t" --from-literal=replica.conf="role=replica-$t" >/dev/null
kubectl get cm roles -n "$NS" -o jsonpath='{.data}' | md5sum > /tmp/.s735_roles
kubectl apply -n "$NS" -f - >/dev/null <<'EOF'
apiVersion: v1
kind: Service
metadata: {name: node}
spec:
  clusterIP: None
  selector: {app: node}
  ports: [{port: 80}]
EOF
true"""
NJ = lambda p: K + ' get sts node -o jsonpath=\'' + p + '\' 2>/dev/null'
b.nt('Pod 번호에 따라 다른 설정 파일을 받는 StatefulSet',
     'ConfigMap `roles` 에는 설정 파일이 둘 있습니다. `primary.conf`(번호가 **0** 인 Pod 용)와 `replica.conf`(**나머지** Pod 용). Headless Service `node` 는 이미 있습니다.\n\n'
     'StatefulSet `node`(복제본 2개, 이미지 `busybox:1.36`, 컨테이너는 `sleep` 으로 계속 떠 있음)를 만들어, 각 Pod 가 **자기 번호에 맞는 설정 파일**을 `/etc/role.conf` 로 갖게 하세요.\n\n'
     '- `node-0` 의 `/etc/role.conf` 는 `primary.conf` 와, `node-1` 의 것은 `replica.conf` 와 내용이 같아야 합니다.\n'
     '- 설정 내용을 YAML 에 직접 적지 않고 ConfigMap 에서 가져옵니다. ConfigMap 은 바꾸지 않습니다.\n'
     '- 복제본을 나중에 늘려도 같은 방식으로 동작해야 합니다(Pod 마다 YAML 을 따로 쓰지 않습니다).',
     'Pod 의 이름은 StatefulSet 이 정한 번호로 끝납니다. 컨테이너가 시작할 때 그 번호를 알아내 어느 파일을 복사할지 정하는 방법은 여러 가지입니다(컨테이너 안에서 알아내거나, Pod 의 정보를 환경 변수·파일로 받는 방법). StatefulSet 은 Pod 를 번호순으로 하나씩 띄우니 기다려야 합니다.',
     "cat > /tmp/node.yaml <<'EOF'\napiVersion: apps/v1\nkind: StatefulSet\nmetadata: {name: node}\nspec:\n  serviceName: node\n  replicas: 2\n  selector: {matchLabels: {app: node}}\n  template:\n    metadata: {labels: {app: node}}\n    spec:\n      terminationGracePeriodSeconds: 1\n      containers:\n      - name: main\n        image: busybox:1.36\n"
     "        command:\n        - sh\n        - -c\n        - |\n          n=${HOSTNAME##*-}\n          if [ \"$n\" = 0 ]; then cp /roles/primary.conf /etc/role.conf; else cp /roles/replica.conf /etc/role.conf; fi\n          sleep 3600\n"
     "        volumeMounts:\n        - {name: roles, mountPath: /roles}\n      volumes:\n      - name: roles\n        configMap: {name: roles}\nEOF\n"
     "kubectl apply -n $NS -f /tmp/node.yaml\nkubectl rollout status sts/node -n $NS --timeout=120s\nkubectl exec -n $NS node-0 -- cat /etc/role.conf\nkubectl exec -n $NS node-1 -- cat /etc/role.conf\n\n"
     "# Pod 의 hostname 은 node-0, node-1 처럼 번호로 끝난다. ${HOSTNAME##*-} 가 마지막 - 뒤의 번호만 남긴다. 번호가 0 이면 primary, 아니면 replica 를 복사하면 복제본을 늘려도 같은 YAML 로 동작한다",
     S3, [chk('StatefulSet node 의 복제본 2개가 모두 준비됐다', '[ "$(' + NJ('{.spec.replicas}') + ')" = 2 ] && [ "$(' + NJ('{.status.readyReplicas}') + ')" = 2 ]'),
          chk('node-0 의 /etc/role.conf 가 primary.conf 와 같다',
              '[ "$(' + K + ' exec node-0 -- cat /etc/role.conf 2>/dev/null)" = "$(' + K + ' get cm roles -o jsonpath=\'{.data.primary\\.conf}\')" ]'),
          chk('node-1 의 /etc/role.conf 가 replica.conf 와 같다',
              '[ "$(' + K + ' exec node-1 -- cat /etc/role.conf 2>/dev/null)" = "$(' + K + ' get cm roles -o jsonpath=\'{.data.replica\\.conf}\')" ]'),
          chk('설정 내용을 YAML 에 적지 않고 ConfigMap roles 에서 가져온다',
              't=$(' + K + ' get cm roles -o jsonpath=\'{.data.replica\\.conf}\' | sed \'s/^role=replica-//\'); [ -n "$t" ] && ! ' + K + ' get sts node -o yaml | grep -qF -- "-$t" && '
              'for q in \'{.spec.template.spec.volumes[*].configMap.name}\' \'{.spec.template.spec.volumes[*].projected.sources[*].configMap.name}\' \'{.spec.template.spec.containers[*].env[*].valueFrom.configMapKeyRef.name}\' '
              '\'{.spec.template.spec.containers[*].envFrom[*].configMapRef.name}\' \'{.spec.template.spec.initContainers[*].env[*].valueFrom.configMapKeyRef.name}\' \'{.spec.template.spec.initContainers[*].envFrom[*].configMapRef.name}\'; do '
              + K + ' get sts node -o jsonpath="$q" 2>/dev/null | tr " " "\\n" | grep -qx roles && exit 0; done; exit 1'),
          chk('파일은 Pod 가 시작될 때 만들어졌다(나중에 손으로 쓴 것이 아니다)',
              'for p in node-0 node-1; do ' + K + ' exec $p -- sh -c \'u=$(cut -d. -f1 /proc/uptime); s=$(awk "{print int(\\$22/100)}" /proc/1/stat); n=$(date +%s); m=$(stat -c %Y /etc/role.conf); '
              '[ -n "$m" ] && [ $(( (u - s) - (n - m) )) -le 8 ]\' 2>/dev/null || exit 1; done'),
          chk('ConfigMap roles 는 그대로다', '[ "$(' + K + ' get cm roles -o jsonpath=\'{.data}\' | md5sum)" = "$(cat /tmp/.s735_roles)" ]')])

# ---------- 4. init 컨테이너로 설정 파일 완성 ----------
S4 = CLEAN + r"""t=$(date +%s)
kubectl create secret generic db-cred -n "$NS" --from-literal=password="Qw/$t" >/dev/null
printf 'host=db.example.com\nport=3306\nuser=app\npassword=__DB_PASSWORD__\n' > /tmp/app.conf.tpl
kubectl create configmap app-tpl -n "$NS" --from-file=app.conf.tpl=/tmp/app.conf.tpl >/dev/null
rm -f /tmp/app.conf.tpl
kubectl get cm app-tpl -n "$NS" -o jsonpath='{.data}' | md5sum > /tmp/.s735_tpl
true"""
APPJ = lambda p: K + ' get deploy app -o jsonpath=\'' + p + '\' 2>/dev/null'
b.nt('비밀번호가 들어간 설정 파일을 Pod 안에서 완성하기',
     'ConfigMap `app-tpl` 에는 설정 틀 `app.conf.tpl` 이, Secret `db-cred` 에는 DB 비밀번호(`password` 키)가 있습니다. 틀의 `__DB_PASSWORD__` 자리를 비밀번호로 바꾼 설정 파일을 앱이 읽게 하세요.\n\n'
     'Deployment `app`(복제본 1개)을 만들어 다음을 만족시키세요.\n'
     '- 컨테이너 목록의 **첫 번째** 컨테이너(앱)가 `/conf/app.conf` 로 완성된 설정 파일을 읽을 수 있습니다. 틀의 나머지 줄은 그대로여야 합니다.\n'
     '- 완성은 앱이 시작되기 **전에** Pod 안에서 끝납니다.\n'
     '- 비밀번호를 YAML 파일·ConfigMap·명령 줄에 **직접 적지 않습니다.** Secret 에서만 가져옵니다.\n'
     '- 이미지는 `busybox:1.36`, 앱은 `sleep 3600` 으로 둡니다.\n'
     '- ConfigMap 과 Secret 은 바꾸지 않습니다.',
     '앱보다 먼저 도는 컨테이너와 앱 컨테이너가 같은 임시 폴더(emptyDir)를 나눠 쓰게 할 수 있습니다. Secret 의 값은 환경 변수나 볼륨으로 가져올 수 있습니다. 문자를 바꾸는 도구를 쓰기 전에, 비밀번호에 어떤 글자가 들어 있는지 먼저 읽어서(`kubectl get secret -o jsonpath` 와 `base64 -d`) 확인해 보세요.',
     "cat > /tmp/app.yaml <<'EOF'\napiVersion: apps/v1\nkind: Deployment\nmetadata: {name: app}\nspec:\n  replicas: 1\n  selector: {matchLabels: {app: app}}\n  template:\n    metadata: {labels: {app: app}}\n    spec:\n"
     "      terminationGracePeriodSeconds: 1\n      initContainers:\n      - name: render\n        image: busybox:1.36\n        env:\n        - name: DB_PASSWORD\n          valueFrom: {secretKeyRef: {name: db-cred, key: password}}\n"
     "        command: [sh, -c, 'sed \"s|__DB_PASSWORD__|$DB_PASSWORD|\" /tpl/app.conf.tpl > /conf/app.conf']\n        volumeMounts:\n        - {name: tpl, mountPath: /tpl}\n        - {name: conf, mountPath: /conf}\n"
     "      containers:\n      - name: app\n        image: busybox:1.36\n        command: [sleep, \"3600\"]\n        volumeMounts:\n        - {name: conf, mountPath: /conf}\n"
     "      volumes:\n      - name: tpl\n        configMap: {name: app-tpl}\n      - name: conf\n        emptyDir: {}\nEOF\n"
     "kubectl apply -n $NS -f /tmp/app.yaml\nkubectl rollout status deploy/app -n $NS --timeout=90s\nkubectl exec -n $NS deploy/app -- cat /conf/app.conf\n\n"
     "# 비밀번호에 / 가 들어 있어 sed 의 s/…/…/ 형태로는 'unterminated s' 오류가 난다. 구분 글자를 | 로 바꾼다. init 컨테이너가 emptyDir 에 파일을 만들고 끝나면 앱 컨테이너가 같은 폴더를 읽는다. 비밀번호는 secretKeyRef 로만 들어온다",
     S4, [chk('Deployment app 이 새 설정으로 준비됐다', '[ "$(' + APPJ('{.status.readyReplicas}') + ')" = 1 ] && [ "$(' + APPJ('{.status.updatedReplicas}') + ')" = 1 ] && [ "$(' + APPJ('{.status.replicas}') + ')" = 1 ]'),
          chk('앱 컨테이너의 /conf/app.conf 가 틀에 Secret 의 비밀번호를 넣은 모습이다',
              'pw=$(' + K + ' get secret db-cred -o jsonpath=\'{.data.password}\' | base64 -d); c=$(' + APPJ('{.spec.template.spec.containers[0].name}') + '); [ -n "$pw" ] && [ -n "$c" ] && '
              '[ "$(' + K + ' exec deploy/app -c "$c" -- cat /conf/app.conf 2>/dev/null)" = "$(printf \'host=db.example.com\\nport=3306\\nuser=app\\npassword=%s\\n\' "$pw")" ]'),
          chk('비밀번호가 Deployment 와 ConfigMap 에 적혀 있지 않다',
              'pw=$(' + K + ' get secret db-cred -o jsonpath=\'{.data.password}\' | base64 -d); [ -n "$pw" ] && ! ' + K + ' get deploy app -o yaml | grep -qF -- "$pw" && ! ' + K + ' get cm app-tpl -o yaml | grep -qF -- "$pw"'),
          chk('앱보다 먼저 도는 컨테이너가 Secret 에서 비밀번호를 가져온다',
              'ic=$(' + APPJ('{.spec.template.spec.initContainers}') + '); [ -n "$ic" ] || exit 1; echo "$ic" | grep -q db-cred && exit 0; '
              'v=$(' + APPJ('{.spec.template.spec.volumes[?(@.secret.secretName=="db-cred")].name}') + '); [ -n "$v" ] && echo "$ic" | grep -q "name.:.$v."'),
          chk('앞서 도는 컨테이너와 앱 컨테이너가 같은 임시 폴더를 나눠 쓴다',
              'for e in $(' + APPJ('{.spec.template.spec.volumes[?(@.emptyDir)].name}') + '); do '
              'i=$(' + APPJ('{.spec.template.spec.initContainers[*].volumeMounts[*].name}') + '); a=$(' + APPJ('{.spec.template.spec.containers[0].volumeMounts[*].name}') + '); '
              'echo " $i " | grep -q " $e " && echo " $a " | grep -q " $e " && exit 0; done; exit 1'),
          chk('ConfigMap 의 틀은 그대로다', '[ "$(' + K + ' get cm app-tpl -o jsonpath=\'{.data}\' | md5sum)" = "$(cat /tmp/.s735_tpl)" ]')])

# ---------- 5. 프로브의 Host 헤더 ----------
S5 = CLEAN + r"""kubectl apply -n "$NS" -f - >/dev/null <<'EOF'
apiVersion: v1
kind: ConfigMap
metadata: {name: web-conf}
data:
  default.conf: |
    server {
      listen 80 default_server;
      return 404;
    }
    server {
      listen 80;
      server_name app.example.com;
      location = /healthz { return 200 "ok\n"; }
      location / { return 200 "hello\n"; }
    }
---
apiVersion: apps/v1
kind: Deployment
metadata: {name: web}
spec:
  replicas: 1
  strategy: {type: Recreate}
  selector: {matchLabels: {app: web}}
  template:
    metadata: {labels: {app: web}}
    spec:
      terminationGracePeriodSeconds: 1
      containers:
      - name: nginx
        image: nginx
        ports: [{containerPort: 80}]
        volumeMounts:
        - {name: conf, mountPath: /etc/nginx/conf.d}
        readinessProbe:
          httpGet: {path: /healthz, port: 80}
          periodSeconds: 3
          failureThreshold: 2
        livenessProbe:
          httpGet: {path: /healthz, port: 80}
          initialDelaySeconds: 25
          periodSeconds: 5
          failureThreshold: 3
      volumes:
      - name: conf
        configMap: {name: web-conf}
EOF
kubectl get cm web-conf -n "$NS" -o jsonpath='{.data.default\.conf}' | md5sum > /tmp/.s735_conf
for i in $(seq 1 50); do [ "$(kubectl get pod -n "$NS" -l app=web -o jsonpath='{.items[0].status.phase}' 2>/dev/null)" = Running ] && break; sleep 1; done
true"""
WEBJ = lambda p: K + ' get deploy web -o jsonpath=\'' + p + '\' 2>/dev/null'
b.nt('프로브가 404 를 받아 Ready 가 되지 못하는 웹 서버',
     'Deployment `web` 의 Pod 가 Running 인데 READY 가 0/1 이고, 시간이 지나면 재시작 횟수도 늘어납니다. nginx 설정은 ConfigMap `web-conf` 에 있는데, 다른 팀과 같이 쓰는 설정이라 **바꾸지 않습니다.**\n\n'
     'Deployment 쪽을 고쳐서 Pod 가 **Ready** 가 되고 그대로 안정적으로 유지되게 하세요.\n\n'
     '- 프로브가 점검하는 경로(`/healthz`)는 그대로 둡니다.\n'
     '- 프로브를 지우거나 끄는 것(예: 포트만 보는 방식으로 바꾸기)은 고친 것으로 치지 않습니다.',
     'Pod 의 이벤트(`describe`)에 프로브가 받은 응답 코드가 나옵니다. 서버 설정에서 이 경로가 어떤 요청에 200 을 주는지 읽고, `kubectl explain` 으로 httpGet 프로브가 요청에 더 실을 수 있는 것을 찾아보세요. 프로브는 준비용과 생존용 두 개가 걸려 있습니다.',
     "kubectl describe pod -n $NS -l app=web | grep -i probe         # Readiness probe failed: HTTP probe failed with statuscode: 404\n"
     "kubectl get cm web-conf -n $NS -o jsonpath='{.data.default\\.conf}'   # app.example.com 이라는 이름으로 부를 때만 /healthz 가 200\n"
     "kubectl patch deploy web -n $NS --type=json -p '[\n"
     "  {\"op\":\"add\",\"path\":\"/spec/template/spec/containers/0/readinessProbe/httpGet/httpHeaders\",\"value\":[{\"name\":\"Host\",\"value\":\"app.example.com\"}]},\n"
     "  {\"op\":\"add\",\"path\":\"/spec/template/spec/containers/0/livenessProbe/httpGet/httpHeaders\",\"value\":[{\"name\":\"Host\",\"value\":\"app.example.com\"}]}]'\n"
     "kubectl rollout status deploy/web -n $NS --timeout=90s\n\n"
     "# nginx 는 Host 헤더로 서버 블록을 고른다. 프로브는 기본으로 Pod IP 를 Host 로 보내 default_server(404)에 걸린다. httpGet 의 httpHeaders 로 Host 를 직접 정해 준다. 생존 프로브도 고치지 않으면 Ready 가 된 뒤 재시작을 반복한다",
     S5, [chk('Deployment web 이 새 설정으로 준비됐다', '[ "$(' + WEBJ('{.status.readyReplicas}') + ')" = 1 ] && [ "$(' + WEBJ('{.status.updatedReplicas}') + ')" = 1 ] && [ "$(' + WEBJ('{.status.replicas}') + ')" = 1 ]'),
          chk('준비 프로브가 /healthz 를 점검하되 서버가 받아 주는 요청이 되도록 고쳐졌다',
              'p=$(' + WEBJ('{.spec.template.spec.containers[0].readinessProbe}') + '); g=$(' + WEBJ('{.spec.template.spec.containers[0].readinessProbe.httpGet.path}') + '); '
              '{ [ -z "$g" ] || [ "$g" = /healthz ]; } && echo "$p" | grep -q "/healthz" && echo "$p" | grep -q "app\\.example\\.com" && ! echo "$p" | grep -q tcpSocket'),
          chk('생존 프로브도 같은 방식으로 고쳐졌다',
              'p=$(' + WEBJ('{.spec.template.spec.containers[0].livenessProbe}') + '); g=$(' + WEBJ('{.spec.template.spec.containers[0].livenessProbe.httpGet.path}') + '); '
              '{ [ -z "$g" ] || [ "$g" = /healthz ]; } && echo "$p" | grep -q "/healthz" && echo "$p" | grep -q "app\\.example\\.com" && ! echo "$p" | grep -q tcpSocket'),
          chk('ConfigMap web-conf 는 그대로다', '[ "$(' + K + ' get cm web-conf -o jsonpath=\'{.data.default\\.conf}\' | md5sum)" = "$(cat /tmp/.s735_conf)" ]')])

# ---------- 6. 한 Pod 안의 포트 충돌 ----------
S6 = CLEAN + r"""t=$(date +%s)
echo $t > /tmp/.s735_tok
W="      - name: web
        image: busybox:1.36
        command: [sh, -c, 'mkdir -p /www && echo web-$t > /www/index.html && exec httpd -f -p 80 -h /www']
"
S="      - name: status
        image: busybox:1.36
        command: [sh, -c, 'mkdir -p /www && echo status-$t > /www/index.html && exec httpd -f -p 80 -h /www']
"
if [ $((t % 2)) = 0 ]; then C="$W$S"; else C="$S$W"; fi
kubectl apply -n "$NS" -f - >/dev/null <<EOF
apiVersion: apps/v1
kind: Deployment
metadata: {name: portal}
spec:
  replicas: 1
  strategy: {type: Recreate}
  selector: {matchLabels: {app: portal}}
  template:
    metadata: {labels: {app: portal}}
    spec:
      terminationGracePeriodSeconds: 1
      containers:
${C}---
apiVersion: v1
kind: Service
metadata: {name: portal}
spec:
  selector: {app: portal}
  ports: [{port: 80, targetPort: 80}]
EOF
for i in $(seq 1 45); do r=$(kubectl get pod -n "$NS" -l app=portal -o jsonpath='{.items[0].status.containerStatuses[*].restartCount}' 2>/dev/null); case "$r" in *[1-9]*) break;; esac; sleep 1; done
true"""
PJ = lambda p: K + ' get deploy portal -o jsonpath=\'' + p + '\' 2>/dev/null'
PORTS = (K + ' exec deploy/portal -c web -- netstat -tln 2>/dev/null | awk \'NR>2{n=split($4,a,":"); print a[n]}\' | sort -un')
b.nt('READY 1/2 에서 멈춘 Pod: 컨테이너 둘 중 하나가 계속 죽는다',
     'Deployment `portal` 의 Pod 에는 컨테이너가 둘(`web`, `status`) 들어 있는데, READY 가 1/2 에서 올라가지 않고 재시작 횟수가 늘어납니다. 컨테이너마다 작은 웹 서버가 하나씩 돌며 `web` 은 사이트를, `status` 는 상태 페이지를 내보냅니다.\n\n'
     'Pod 의 두 컨테이너가 **모두 Ready** 가 되게 고치세요.\n\n'
     '- Service `portal` 은 그대로입니다(80 → 컨테이너 80). `web` 은 계속 80 포트로 자기 응답을 냅니다.\n'
     '- 두 컨테이너는 모두 남고, 각자의 응답 내용도 그대로입니다.',
     '죽는 컨테이너의 로그(재시작했다면 `--previous` 도)를 읽어 보세요. 한 Pod 안의 컨테이너들이 네트워크를 어떻게 나눠 쓰는지 떠올리면 원인이 보입니다. 어느 컨테이너가 죽는지는 시작 순서에 달려 있어, 둘 중 어느 쪽을 고쳐야 하는지는 과제의 조건으로 판단하세요.',
     "kubectl get pod -n $NS -l app=portal                       # READY 1/2\n"
     "kubectl logs -n $NS deploy/portal -c status --previous      # 죽는 쪽 로그: httpd: bind: Address already in use (먼저 열린 쪽이 80 을 차지한다. 죽는 쪽의 이름은 실행마다 다르다)\n"
     "t=$(kubectl get deploy portal -n $NS -o yaml | grep -o 'echo status-[0-9]*' | head -1 | cut -d- -f2)\n"
     "i=$(kubectl get deploy portal -n $NS -o jsonpath='{range .spec.template.spec.containers[*]}{.name}{\"\\n\"}{end}' | grep -n '^status$' | cut -d: -f1); i=$((i-1))\n"
     "# status 컨테이너의 command 에서 포트를 80 에서 8080 으로 바꾼다 (web 은 Service 가 가리키는 80 을 그대로 쓴다)\n"
     "kubectl patch deploy portal -n $NS --type=json -p \"[{\\\"op\\\":\\\"replace\\\",\\\"path\\\":\\\"/spec/template/spec/containers/$i/command\\\",\\\"value\\\":[\\\"sh\\\",\\\"-c\\\",\\\"mkdir -p /www && echo status-$t > /www/index.html && exec httpd -f -p 8080 -h /www\\\"]}]\"\n"
     "kubectl rollout status deploy/portal -n $NS --timeout=90s\n\n"
     "# 한 Pod 의 컨테이너는 네트워크(IP·포트)를 함께 쓰므로 둘이 같은 포트를 열 수 없다. 컨테이너가 죽는 이유는 이미지가 아니라 포트 충돌이다",
     S6, [chk('Pod 의 두 컨테이너가 모두 Ready 다',
              '[ "$(' + PJ('{.status.readyReplicas}') + ')" = 1 ] && [ "$(' + PJ('{.status.updatedReplicas}') + ')" = 1 ] && [ "$(' + PJ('{.status.replicas}') + ')" = 1 ] && '
              '[ "$(' + K + ' get pod -l app=portal -o jsonpath=\'{.items[*].status.containerStatuses[*].ready}\' 2>/dev/null)" = "true true" ]'),
          chk('web 컨테이너가 80 포트에서 자기 응답을 낸다', 't=$(cat /tmp/.s735_tok); [ "$(' + K + ' exec deploy/portal -c web -- wget -qO- -T 3 http://127.0.0.1:80/ 2>/dev/null)" = "web-$t" ]'),
          chk('status 컨테이너가 80 이 아닌 포트에서 자기 응답을 낸다',
              't=$(cat /tmp/.s735_tok); o=$(' + PORTS + ' | grep -vx 80 | head -1); [ -n "$o" ] && [ "$(' + K + ' exec deploy/portal -c web -- wget -qO- -T 3 http://127.0.0.1:$o/ 2>/dev/null)" = "status-$t" ]'),
          chk('Service 와 컨테이너 구성은 그대로다',
              '[ "$(' + PJ('{.spec.template.spec.containers[*].name}') + ' | tr " " "\\n" | sort | tr "\\n" " ")" = "status web " ] && [ "$(' + K + ' get svc portal -o jsonpath=\'{.spec.ports[0].port}/{.spec.ports[0].targetPort}\' 2>/dev/null)" = 80/80 ]')])

# ---------- 7. 라벨로 모든 종류 정리 ----------
S7 = CLEAN + r"""L=app.kubernetes.io/part-of
kubectl apply -n "$NS" -f - >/dev/null <<'EOF'
apiVersion: apps/v1
kind: Deployment
metadata: {name: catalog}
spec:
  replicas: 0
  selector: {matchLabels: {app: catalog}}
  template:
    metadata: {labels: {app: catalog}}
    spec:
      terminationGracePeriodSeconds: 1
      containers: [{name: c, image: "busybox:1.36", command: [sleep, "3600"]}]
---
apiVersion: v1
kind: Service
metadata: {name: catalog}
spec:
  selector: {app: catalog}
  ports: [{port: 80}]
---
apiVersion: v1
kind: ConfigMap
metadata: {name: cart-env}
data: {mode: prod}
---
apiVersion: v1
kind: Secret
metadata: {name: payment-key}
stringData: {key: dummy}
---
apiVersion: v1
kind: PersistentVolumeClaim
metadata: {name: search-index}
spec:
  accessModes: [ReadWriteOnce]
  resources: {requests: {storage: 1Gi}}
---
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata: {name: shop-isolate}
spec:
  podSelector: {matchLabels: {app: catalog}}
  policyTypes: [Ingress]
---
apiVersion: v1
kind: ServiceAccount
metadata: {name: shop-runner}
---
apiVersion: apps/v1
kind: Deployment
metadata: {name: shop-archive, labels: {app.kubernetes.io/part-of: billing}}
spec:
  replicas: 0
  selector: {matchLabels: {app: archive}}
  template:
    metadata: {labels: {app: archive}}
    spec:
      terminationGracePeriodSeconds: 1
      containers: [{name: c, image: "busybox:1.36", command: [sleep, "3600"]}]
---
apiVersion: v1
kind: Service
metadata: {name: shop-legacy, labels: {app.kubernetes.io/part-of: shop2}}
spec:
  selector: {app: archive}
  ports: [{port: 80}]
---
apiVersion: v1
kind: ConfigMap
metadata: {name: shop-notes, labels: {app.kubernetes.io/part-of: shop-archive}}
data: {memo: keep}
---
apiVersion: v1
kind: Secret
metadata: {name: shop-token}
stringData: {key: dummy}
---
apiVersion: v1
kind: PersistentVolumeClaim
metadata: {name: shop-old, labels: {app.kubernetes.io/part-of: billing}}
spec:
  accessModes: [ReadWriteOnce]
  resources: {requests: {storage: 1Gi}}
EOF
kubectl create ingress storefront -n "$NS" --rule="shop.example.com/*=catalog:80" >/dev/null
kubectl create cronjob nightly-sync -n "$NS" --image=busybox:1.36 --schedule="0 3 * * *" -- true >/dev/null
kubectl patch cronjob nightly-sync -n "$NS" -p '{"spec":{"suspend":true}}' >/dev/null
kubectl autoscale deploy catalog -n "$NS" --max=2 >/dev/null
kubectl apply -n "$NS" -f - >/dev/null <<'EOF'
apiVersion: v1
kind: Pod
metadata: {name: warmup}
spec:
  terminationGracePeriodSeconds: 1
  containers: [{name: c, image: "busybox:1.36", command: [sleep, "3600"]}]
EOF
for r in deploy/catalog svc/catalog cm/cart-env secret/payment-key pvc/search-index networkpolicy/shop-isolate sa/shop-runner ingress/storefront cronjob/nightly-sync hpa/catalog pod/warmup; do
  kubectl label -n "$NS" $r $L=shop >/dev/null
  echo "$r $(kubectl get -n "$NS" $r -o jsonpath='{.metadata.uid}')" >> /tmp/.s735_uids
done
true"""
KINDS = 'deploy,svc,cm,secret,pvc,ingress,networkpolicy,cronjob,sa,hpa,pod,job,sts,ds,pdb'
b.nt('앱 하나에 속한 모든 종류의 오브젝트를 라벨로 골라 지우기',
     '앱 `shop` 을 정리합니다. 이 앱의 오브젝트에는 라벨 `app.kubernetes.io/part-of=shop` 이 붙어 있고, 종류는 여러 가지입니다. **이 라벨이 붙은 오브젝트를 모두**(어떤 종류든) 지우세요.\n\n'
     '- 이름이 `shop` 으로 시작해도 라벨이 다르거나 없는 것은 다른 앱의 것이니 **지우면 안 됩니다.**\n'
     '- 네임스페이스를 통째로 지우거나 `--all` 로 지우지 마세요.',
     '`kubectl get all` 에는 ConfigMap·Secret 처럼 나오지 않는 종류가 있습니다. 이 네임스페이스에서 목록을 볼 수 있는 자원 종류를 먼저 나열하고, 지우기 전에 같은 라벨 조건으로 조회해 대상을 확인하세요.',
     "L=app.kubernetes.io/part-of=shop\n"
     "kubectl api-resources --namespaced --verbs=list -o name | tr '\\n' ' '     # 종류 이름들\n"
     "kubectl get " + KINDS + " -n $NS -l $L                                  # 지우기 전에 같은 조건으로 확인\n"
     "kubectl delete " + KINDS + " -n $NS -l $L\n"
     "kubectl get " + KINDS + " -n $NS --show-labels\n\n"
     "# kubectl get all 은 Pod·Service·Deployment·CronJob·HPA 같은 일부 종류만 보여 준다. ConfigMap·Secret·PVC·Ingress·NetworkPolicy·ServiceAccount 는 종류를 직접 적어야 보이고 지워진다. 이름이 비슷한 다른 앱의 것은 라벨 값이 달라 선택되지 않는다",
     S7, [chk('라벨이 붙은 오브젝트가 어느 종류에도 남아 있지 않다',
              '[ "$(' + K + ' get ' + KINDS + ' -l app.kubernetes.io/part-of=shop -o name 2>/dev/null | wc -l | tr -d " ")" = 0 ]'),
          chk('라벨을 떼는 것이 아니라 오브젝트가 실제로 지워졌다',
              '[ -s /tmp/.s735_uids ] && while read -r r u; do c=$(' + K + ' get $r -o jsonpath=\'{.metadata.uid}\' 2>/dev/null); '
              'd=$(' + K + ' get $r -o jsonpath=\'{.metadata.deletionTimestamp}\' 2>/dev/null); [ "$c" != "$u" ] || [ -n "$d" ] || exit 1; done < /tmp/.s735_uids'),
          chk('이름만 비슷하거나 라벨이 다른 오브젝트는 모두 남아 있다',
              K + ' get deploy/shop-archive svc/shop-legacy cm/shop-notes secret/shop-token pvc/shop-old >/dev/null 2>&1 && '
              '[ "$(' + K + ' get deploy shop-archive -o jsonpath=\'{.metadata.labels.app\\.kubernetes\\.io/part-of}\')" = billing ] && '
              '[ "$(' + K + ' get cm shop-notes -o jsonpath=\'{.metadata.labels.app\\.kubernetes\\.io/part-of}\')" = shop-archive ]')])

# ---------- 퀴즈 ----------
b.choice('이름이 53자인 CronJob 과 Deployment',
         '이름이 똑같이 53글자인 CronJob 과 Deployment 를 각각 만들려고 합니다(소문자와 숫자만 쓴 올바른 이름). 어느 쪽이 거부될까요?',
         'CronJob 은 일정이 되면 Job 을 만들고, 그 Job 의 이름은 CronJob 의 이름에서 따옵니다.',
         ['CronJob 만 거부된다. 만드는 Job 의 이름이 63자를 넘으면 안 되기 때문이다', 'Deployment 만 거부된다. ReplicaSet 이름의 해시까지 63자를 넘기 때문이다', '둘 다 거부된다. 오브젝트 이름은 종류와 관계없이 52자까지만 되기 때문이다', '둘 다 만들어진다. 오브젝트 이름은 종류와 관계없이 253자까지 되기 때문이다'], 0,
         'CronJob 은 일정마다 `CronJob이름-시각숫자` 라는 이름의 Job 을 만듭니다. Job 이름은 63자를 넘을 수 없어서, 접미사 자리를 빼고 CronJob 이름은 **52자까지**만 허용됩니다(k3s v1.35 에서 52자는 통과, 53자는 "must be no more than 52 characters" 로 거부됨을 확인). '
         'Deployment 는 이름이 53자여도 만들어집니다. 다만 `kubectl create deployment` 는 이름을 `app` 라벨 값으로도 쓰는데 라벨 값은 63자까지라서 그보다 긴 이름은 거부됩니다. 종류 전체에 52자 한도가 있는 것도, 모든 오브젝트가 253자까지 되는 것도 아닙니다.')
b.fill('Pod 이름으로 하위 폴더를 나누는 필드',
       '볼륨 하나를 Pod 여러 개가 함께 쓰는데, 각 Pod 가 자기 이름의 하위 폴더에만 쓰게 하려 합니다. 컨테이너에 `POD_NAME` 환경 변수(fieldRef 로 Pod 이름)를 정해 두었을 때, 빈칸에 알맞은 필드 이름을 고르세요.',
       '환경 변수 값을 풀어서 쓸 수 있는 필드는 이름이 달라서, 그냥 하위 폴더를 정하는 필드와는 구분됩니다.',
       'volumeMounts:\n- name: shared\n  mountPath: /out\n  {0}: $(POD_NAME)', ['subPath', 'subPathExpr', 'mountPathExpr', 'subPathFrom', 'pathExpr'], [1],
       '`subPathExpr` 은 값 안의 `$(ENV)` 를 컨테이너의 환경 변수로 바꾼 뒤 그 이름의 하위 폴더를 마운트합니다. 그냥 `subPath: $(POD_NAME)` 으로 쓰면 변수가 풀리지 않아 글자 그대로 `$(POD_NAME)` 이라는 폴더가 만들어집니다(k3s v1.35 에서 확인). '
       '`subPath` 와 `subPathExpr` 는 함께 쓸 수 없고, `mountPathExpr`·`subPathFrom`·`pathExpr` 는 없는 필드입니다.')
b.order('볼륨으로 마운트한 ConfigMap 의 파일이 새 내용으로 바뀌는 순서',
        '`/cfg` 에 마운트된 ConfigMap 의 `app.conf` 를 앱이 읽고 있습니다. ConfigMap 을 고쳐 저장한 뒤, kubelet 이 `/cfg` 안의 파일을 새 내용으로 바꿀 때 일어나는 일을 시간 순서대로 놓으세요. 앱은 그 사이에도 파일을 열 수 있고, 옛 내용이나 새 내용 중 한쪽만 온전하게 읽혀야 합니다.',
        '`ls -la /cfg` 로 마운트 폴더를 보면 `app.conf` 가 가리키는 곳이 보입니다. 가리키는 곳을 바꿀 때 무엇이 이미 있어야 하는지 생각해 보세요.',
        ['`..data_tmp` 라는 임시 링크가 새 폴더를 가리키도록 만들어진다', 'ConfigMap 을 고쳐 저장하고, kubelet 이 다음 동기화 때 변경을 알아챈다', '옛 시각 폴더가 지워진다', '새 내용이 시각이 붙은 새 폴더에 파일로 쓰여진다', '`..data_tmp` 가 `..data` 로 이름이 바뀌어 `..data` 가 새 폴더를 가리킨다'],
        [1, 3, 0, 4, 2],
        '볼륨 안의 `app.conf` 는 `..data/app.conf` 를 가리키는 링크이고, `..data` 는 시각이 붙은 폴더(`..2026_..`)를 가리키는 링크입니다. kubelet 은 새 내용을 먼저 새 시각 폴더에 완성하고, `..data_tmp` 링크를 만든 뒤 `..data` 로 이름을 바꾸는 **한 번의 rename** 으로 갈아 끼우고, 마지막에 옛 폴더를 지웁니다. '
        '그래서 앱은 중간 상태 없이 옛 내용 아니면 새 내용을 읽습니다(k3s v1.35 에서 inotify 로 확인: 새 폴더 생성, ..data_tmp 생성, ..data_tmp 이름 바꿈, 옛 폴더 삭제 순서). `subPath` 로 마운트한 파일은 이 링크를 거치지 않아 갱신되지 않습니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import plain
plain(b, {
    6: '''# READY 가 1/2 이다
kubectl get pod -n $NS -l app=portal

# 두 컨테이너의 로그를 본다. 죽는 쪽에 bind: Address already in use 가 있다 (어느 쪽이 죽는지는 실행마다 다르다)
kubectl logs -n $NS deploy/portal -c status --previous
kubectl logs -n $NS deploy/portal -c web --previous

# web 은 Service 가 가리키는 80 을 지켜야 하니 status 를 옮긴다
# vi 가 열리면 containers: 아래에서 name: status 인 쪽의 command 를 찾아 -p 80 을 -p 8080 으로 고치고 :wq 로 저장한다
# (맨 위 annotations 에 있는 비슷한 글은 기록이라 고쳐도 소용없다)
kubectl edit deploy portal -n $NS
kubectl rollout status deploy/portal -n $NS --timeout=90s
kubectl get pod -n $NS -l app=portal

# 한 Pod 의 컨테이너는 네트워크(IP·포트)를 함께 쓰므로 둘이 같은 포트를 열 수 없다. 컨테이너가 죽는 이유는 이미지가 아니라 포트 충돌이다''',
})

if __name__ == '__main__':
    preview(b)
