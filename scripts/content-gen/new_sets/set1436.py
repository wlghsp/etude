import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1436: k8s 단원 61(Pod 수명주기·보안·네트워크 정책) 실습 — 보안·정책 쪽. 퀴즈 298(NetworkPolicy 기초 (2/2)) 자리에 둔다(최종 순서는 리드가 정한다). 실습 5개(퀴즈 없음).
# 근거: 2026-12-22 공개 분야 실습 빈틈 채우기(/tmp/fill/brief.md, k8s_add.md).
# 비교한 세트: 단원 61 전부(퀴즈 151·294·153·295·157·296·163·297·166·298, 실습 25·236·481·497·646·670·701·720·740·783·799·881·882·943)와 k8s 분야 실습 제목 전체,
#   특히 632:4·5(baseline 에 거부된 Deployment 의 FailedCreate), 487:9·492:8(serviceAccountName 지정·바꾸기), 882:3·1000:5(토큰 넣지 않기), 493:9·672(태그별 pull 정책, digest 고정),
#   714:7(평문 비밀 값을 가진 Deployment 찾기), 750(토큰 Secret 폐기), 701:5(Pod 하나에 걸리는 정책 가려내기), 720:7(egress 만 적은 정책의 policyTypes),
#   481:7·8(라벨 허용, 잘못된 포트 patch), 670:7(포트 범위), 701:6(포트 이름), 740:5(포트마다 다른 허용).
#   겹치지 않게 고른 것:
#   - 1번: 없는 ServiceAccount 를 가리키는 Deployment. 632 는 Pod Security 거부다. 여기는 계정을 만들어도 ReplicaSet 이 다시 시도하는 간격이 길어져
#     한동안 Pod 가 안 생기는 것까지 겪고, 만든 계정은 토큰을 넣지 않게 한다.
#   - 2번: 태그 없음·latest 이미지를 쓰는 Pod 를 준비(init) 컨테이너까지 훑어 찾는 감사. 493·672 는 Pod 하나의 pull 정책·digest 다.
#     겹침(받아들임, 2026-12-22): 같은 회차 1430:3 도 init·사이드카까지 이미지를 훑지만 정해진 이미지 이름을 Deployment 정의에서 찾는다. 여기는 태그 없음·latest 를 가려 읽는 것(docker.io/library/ 가 붙은 이름 포함)이 중심이다.
#   - 3번: 들어오는 접속이 아무 정책에도 걸리지 않은(격리되지 않은) Pod 를 모두 찾는 감사. 701:5 는 반대 방향(Pod 하나 → 걸리는 정책)이다.
#     egress 만 막는 정책, policyTypes 를 안 적은 egress 정책, NotIn 과 라벨이 없는 Pod 를 함정으로 둔다.
#   - 4번: 포트를 적지 않아 모든 포트를 여는 허용 규칙을 Service 가 쓰는 포트 하나로 좁히기(targetPort 가 포트 이름). 481:8 은 틀린 포트 번호를 고친다.
#   - 5번: 비밀번호를 바꾸기 전에 Secret 하나를 쓰는 Pod 를 모두 찾기(env·envFrom·볼륨·projected·init). 같은 이름의 ConfigMap 과 옛 Secret 을 함정으로 둔다. 같은 감사는 없었다.
# NetworkPolicy 강제 여부: 이 검증 클러스터(k3s v1.36.2)에서는 기본 거부 뒤 접속이 거부되는 것을 확인했다. 운영 k3s 는 코드상 집행으로 보이나 직접 확인하지 않았으므로
#   (docs/STATE.md), 3·4번은 정책 스펙만 채점하고 실제 접속으로 채점하지 않는다.
# 클러스터에서 확인(2026-12-22): 없는 ServiceAccount 로 90초 동안 FailedCreate 가 15번 난 뒤 계정을 만들면 Pod 가 생기기까지 약 75초 걸렸다(재시도 간격이 늘어난 것으로 보이나 버전·설정에 따라 다를 수 있다).
#   rollout restart 로 새 ReplicaSet 이 생기면 바로 만든다.
# 샌드박스 k8s(학습자 네임스페이스, edit, baseline, 쿼터 pods 12). 이미지는 busybox(1.36·1.37·latest)만 쓴다. 기대값·처음 상태는 /var/tmp/.lab1436/ 에 둔다.

K = 'kubectl -n "$NS"'
L = '/var/tmp/.lab1436'
RES = 'resources: {requests: {cpu: 5m, memory: 8Mi}, limits: {cpu: 50m, memory: 32Mi}}'

CLEAN = ("rm -rf /tmp/*.txt /tmp/*.yaml " + L + "; mkdir -p " + L + "\n"
         + K + " delete deploy,svc,networkpolicy,job --all --ignore-not-found --wait=false >/dev/null 2>&1\n"
         + K + " delete configmap/db-cred secret/db-cred secret/db-cred-old --ignore-not-found >/dev/null 2>&1\n"
         + K + " delete serviceaccount report-bot ledger-bot audit-bot mailer-bot --ignore-not-found >/dev/null 2>&1\n"
         + K + " delete pod --all --grace-period=0 --force --wait=false >/dev/null 2>&1\n"
         "for i in $(seq 1 40); do [ -z \"$(" + K + " get pod -o name 2>/dev/null)\" ] && break; sleep 1; done\n"
         "rnd() { echo $(( $(od -An -tu2 -N2 /dev/urandom | tr -d ' ') % $1 )); }\n")

J = lambda kind, name, path: K + f" get {kind} {name} -o jsonpath='{{{path}}}' 2>/dev/null"

# Pod 이름·uid·라벨·이미지를 한 줄씩. setup 직후 사본과 같아야 "그대로 두었다"
SNAP = K + " get pod -o jsonpath='{range .items[*]}{.metadata.name} {.metadata.uid} {.metadata.labels} {.spec.initContainers[*].image} {.spec.containers[*].image}{\"\\n\"}{end}' 2>/dev/null | sort"
SAME_PODS = '[ -s ' + L + '/snap ] && [ "$(' + SNAP + ')" = "$(cat ' + L + '/snap)" ]'
ANSWER = lambda f: '[ -s ' + f + ' ] && [ "$(tr -s " \\t" "\\n\\n" < ' + f + ' | grep -v "^$" | sed "s#^pods\\\\{0,1\\\\}/##" | sort -u | tr "\\n" " ")" = "$(sort -u ' + L + '/want | tr "\\n" " ")" ]'

def pod_yaml(name, labels='', init='', main_image='busybox:1.36', extra_main='', vols=''):
    """setup 안에서 쓰는 Pod YAML(heredoc, $변수 풀림)."""
    lab = f"  labels: {{{labels}}}\n" if labels else ''
    ini = (f"  initContainers:\n  - name: init\n    image: {init}\n    {RES}\n    command: [sh, -c, 'true']\n" if init else '')
    return (f"cat <<EOF | {K} apply -f - >/dev/null\napiVersion: v1\nkind: Pod\nmetadata:\n  name: {name}\n{lab}spec:\n  terminationGracePeriodSeconds: 1\n{ini}"
            f"  containers:\n  - name: main\n    image: {main_image}\n    {RES}\n    command: [sh, -c, 'exec sleep 7200']\n{extra_main}{vols}EOF\n")

# ---------------------------------------------------------------- 1. 없는 ServiceAccount
S1 = CLEAN + f"""set -- report-bot ledger-bot audit-bot mailer-bot; shift $(rnd 4); SA=$1; echo $SA > {L}/sa
cat <<EOF | {K} apply -f - >/dev/null
apiVersion: apps/v1
kind: Deployment
metadata: {{name: reporter}}
spec:
  replicas: 1
  selector: {{matchLabels: {{app: reporter}}}}
  template:
    metadata: {{labels: {{app: reporter}}}}
    spec:
      serviceAccountName: $SA
      terminationGracePeriodSeconds: 1
      containers:
      - name: main
        image: busybox:1.36
        {RES}
        command: [sh, -c, 'echo sending daily report; exec sleep 7200']
EOF
for i in $(seq 1 20); do {K} get events --field-selector reason=FailedCreate -o name 2>/dev/null | grep -q . && break; sleep 1; done"""

LIVE_POD = K + " get pod -l app=reporter -o jsonpath='{range .items[*]}{.metadata.deletionTimestamp}|{.metadata.name}{\"\\n\"}{end}' 2>/dev/null | awk -F'|' '$1==\"\"{print $2}' | head -1"
TOKEN = '/var/run/secrets/kubernetes.io/serviceaccount/token'

# ---------------------------------------------------------------- 2. 태그 없음·latest 이미지 감사
# 종류: c0 깨끗함, c1 깨끗함(init 1.37, 주 이미지 docker.io/library), m0 주 이미지 태그 없음, m1 주 이미지 latest, i0 init 태그 없음, i1 init latest
S2 = CLEAN + f"""set -- $(printf '%s\\n' alpha bravo charlie delta echo foxtrot | shuf)
kinds="$(printf '%s\\n' i$(rnd 2) m$(rnd 2) c0 c1 | shuf) $(printf '%s\\n' c0 c1 m0 m1 i0 i1 | shuf | head -2)"
: > {L}/want
for k in $kinds; do
  n=$1; shift; init=''; img=busybox:1.36
  case $k in
    c1) init=busybox:1.37; img=docker.io/library/busybox:1.36;;
    m0) img=busybox;; m1) img=busybox:latest;;
    i0) init=busybox;; i1) init=docker.io/library/busybox:latest; img=busybox:1.37;;
  esac
  case $k in c*) ;; *) echo $n >> {L}/want;; esac
  if [ -n "$init" ]; then
{pod_yaml('$n', 'app: $n', '$init', '$img')}  else
{pod_yaml('$n', 'app: $n', '', '$img')}  fi
done
{K} wait --for=condition=Ready pod --all --timeout=90s >/dev/null 2>&1
{SNAP} > {L}/snap"""

# ---------------------------------------------------------------- 3. 격리되지 않은 Pod 감사
POLICIES = f"""cat <<'EOF' | {K} apply -f - >/dev/null
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata: {{name: front-only}}
spec:
  podSelector: {{matchLabels: {{app: web}}}}
  policyTypes: [Ingress]
  ingress:
  - from: [{{podSelector: {{matchLabels: {{tier: front}}}}}}]
---
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata: {{name: data-in}}
spec:
  podSelector:
    matchExpressions: [{{key: tier, operator: In, values: [db, cache]}}]
  policyTypes: [Ingress]
  ingress:
  - from: [{{podSelector: {{matchLabels: {{app: api}}}}}}]
---
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata: {{name: batch-out}}
spec:
  podSelector: {{matchLabels: {{app: batch}}}}
  policyTypes: [Egress]
  egress:
  - to: [{{podSelector: {{matchLabels: {{tier: db}}}}}}]
---
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata: {{name: report-out}}
spec:
  podSelector: {{matchLabels: {{app: report}}}}
  egress:
  - to: [{{podSelector: {{matchLabels: {{tier: db}}}}}}]
---
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata: {{name: not-dev}}
spec:
  podSelector:
    matchExpressions: [{{key: env, operator: NotIn, values: [dev]}}]
  policyTypes: [Ingress]
  ingress:
  - from: [{{podSelector: {{matchLabels: {{tier: front}}}}}}]
EOF
"""
# 격리 안 됨(u*): app 이 api·batch, tier 가 front·없음, env=dev. 함정(d*): report 는 policyTypes 없이 egress 만 → Ingress 도 격리, env 라벨 없음 → NotIn 에 걸림,
#   batch 이고 env=prod → batch-out 은 egress 만이지만 not-dev 가 격리, web, cache
S3 = CLEAN + POLICIES + f"""set -- $(printf '%s\\n' p1 p2 p3 p4 p5 p6 | shuf)
k=$(( $(rnd 2) + 2 ))
kinds="ub $(printf '%s\\n' ua ub uf | shuf | head -$(( k - 1 ))) dr dn $(printf '%s\\n' dp dw dc | shuf | head -$(( 4 - k )))"
: > {L}/want
for t in $kinds; do
  n=$1; shift
  case $t in
    ua) lab='app: api, env: dev';; ub) lab='app: batch, env: dev';; uf) lab='app: api, tier: front, env: dev';;
    dr) lab='app: report, tier: front, env: dev';; dn) lab='app: api, tier: front';; dp) lab='app: batch, env: prod';;
    dw) lab='app: web, env: dev';; dc) lab='app: api, tier: cache, env: dev';;
  esac
  case $t in u*) echo $n >> {L}/want;; esac
{pod_yaml('$n', '$lab')}done
{K} wait --for=condition=Ready pod --all --timeout=90s >/dev/null 2>&1
{SNAP} > {L}/snap
{K} get networkpolicy -o jsonpath='{{range .items[*]}}{{.metadata.name}} {{.spec}}{{"\\n"}}{{end}}' | md5sum > {L}/np"""

NP_SAME = '[ "$(' + K + ' get networkpolicy -o jsonpath=\'{range .items[*]}{.metadata.name} {.spec}{"\\n"}{end}\' 2>/dev/null | md5sum)" = "$(cat ' + L + '/np)" ]'

# ---------------------------------------------------------------- 4. 모든 포트를 여는 허용 규칙 좁히기
S4 = CLEAN + f"""P=$(( $(rnd 900) + 8000 )); A=$(( $(rnd 900) + 9000 )); echo $P > {L}/port
cat <<EOF | {K} apply -f - >/dev/null
apiVersion: v1
kind: Pod
metadata:
  name: api
  labels: {{app: api}}
spec:
  terminationGracePeriodSeconds: 1
  containers:
  - name: main
    image: busybox:1.36
    {RES}
    ports: [{{name: http, containerPort: $P}}, {{name: admin, containerPort: $A}}]
    command: [sh, -c, 'mkdir -p /www; echo api > /www/index.html; httpd -p $A -h /www; exec httpd -f -p $P -h /www']
---
apiVersion: v1
kind: Pod
metadata:
  name: web
  labels: {{app: web}}
spec:
  terminationGracePeriodSeconds: 1
  containers:
  - name: main
    image: busybox:1.36
    {RES}
    command: [sh, -c, 'exec sleep 7200']
---
apiVersion: v1
kind: Service
metadata: {{name: api}}
spec:
  selector: {{app: api}}
  ports: [{{port: 80, targetPort: http}}]
---
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata: {{name: api-allow}}
spec:
  podSelector: {{matchLabels: {{app: api}}}}
  policyTypes: [Ingress]
  ingress:
  - from: [{{podSelector: {{matchLabels: {{app: web}}}}}}]
EOF
{K} wait --for=condition=Ready pod --all --timeout=90s >/dev/null 2>&1"""

NPJ = lambda path: J('networkpolicy', 'api-allow', path)

# ---------------------------------------------------------------- 5. Secret 을 쓰는 Pod 찾기
# 쓰는 것(w*): w1 env secretKeyRef, w2 envFrom secretRef, w3 secret 볼륨, w4 projected 볼륨, w5 init 의 env secretKeyRef
# 안 쓰는 것(d*): d1 같은 이름 ConfigMap 의 키, d2 옛 Secret 볼륨, d3 같은 이름 ConfigMap 을 envFrom, d4 옛 Secret 의 키
S5 = CLEAN + f"""pw=$(od -An -tx4 -N8 /dev/urandom | tr -d ' ')
{K} create secret generic db-cred --from-literal=password=$pw >/dev/null
{K} create secret generic db-cred-old --from-literal=password=old-$pw >/dev/null
{K} create configmap db-cred --from-literal=password=see-secret --from-literal=host=db.internal >/dev/null
set -- $(printf '%s\\n' billing mailer cms search report audit | shuf)
kinds="w$(( $(rnd 2) + 4 )) w$(( $(rnd 3) + 1 )) d1 d$(( $(rnd 2) * 2 + 2 )) $(printf '%s\\n' w1 w2 w3 w4 w5 d1 d2 d3 d4 | shuf | head -2)"
: > {L}/want
for t in $kinds; do
  n=$1; shift; init=''; env=''; vol=''
  case $t in
    w1) env='    env: [{{name: DB_PASSWORD, valueFrom: {{secretKeyRef: {{name: db-cred, key: password}}}}}}]';;
    w2) env='    envFrom: [{{secretRef: {{name: db-cred}}}}]';;
    w3) env='    volumeMounts: [{{name: cred, mountPath: /etc/cred, readOnly: true}}]'; vol='  volumes: [{{name: cred, secret: {{secretName: db-cred}}}}]';;
    w4) env='    volumeMounts: [{{name: all, mountPath: /etc/app, readOnly: true}}]'; vol='  volumes: [{{name: all, projected: {{sources: [{{configMap: {{name: db-cred}}}}, {{secret: {{name: db-cred, items: [{{key: password, path: db-password}}]}}}}]}}}}]';;
    w5) init='yes'; env='    env: [{{name: DB_HOST, valueFrom: {{configMapKeyRef: {{name: db-cred, key: host}}}}}}]';;
    d1) env='    env: [{{name: DB_PASSWORD, valueFrom: {{configMapKeyRef: {{name: db-cred, key: password}}}}}}]';;
    d2) env='    volumeMounts: [{{name: cred, mountPath: /etc/cred, readOnly: true}}]'; vol='  volumes: [{{name: cred, secret: {{secretName: db-cred-old}}}}]';;
    d3) env='    envFrom: [{{configMapRef: {{name: db-cred}}}}]';;
    d4) env='    env: [{{name: DB_PASSWORD, valueFrom: {{secretKeyRef: {{name: db-cred-old, key: password}}}}}}]';;
  esac
  case $t in w*) echo $n >> {L}/want;; esac
  if [ -n "$init" ]; then ini="  initContainers:
  - name: migrate
    image: busybox:1.36
    {RES}
    env: [{{name: DB_PASSWORD, valueFrom: {{secretKeyRef: {{name: db-cred, key: password}}}}}}]
    command: [sh, -c, 'echo migrating']"; else ini=''; fi
  cat <<EOF | {K} apply -f - >/dev/null
apiVersion: v1
kind: Pod
metadata:
  name: $n
  labels: {{app: $n}}
spec:
  terminationGracePeriodSeconds: 1
$ini
  containers:
  - name: main
    image: busybox:1.36
    {RES}
    command: [sh, -c, 'exec sleep 7200']
$env
$vol
EOF
done
{K} wait --for=condition=Ready pod --all --timeout=90s >/dev/null 2>&1
{SNAP} > {L}/snap"""

b = SetBuilder(1436, 'Pod 보안·네트워크 정책 점검 현장 작업: 없는 서비스 계정, latest 이미지 찾기, 격리되지 않은 Pod, 모든 포트를 여는 규칙, Secret 을 쓰는 Pod',
               '보안 점검에서 자주 받는 일을 돌고 있는 네임스페이스에서 직접 합니다. 없는 서비스 계정 때문에 Pod 가 안 생기는 Deployment 를 살리고, 태그 없이·latest 로 이미지를 쓰는 Pod 와 어떤 정책에도 걸리지 않은 Pod 를 찾고, 모든 포트를 여는 허용 규칙을 좁히고, 비밀번호를 바꾸기 전에 그 Secret 을 쓰는 Pod 를 모두 찾습니다.',
               'k8s', 'k8s', 61, 100, '🛡️',
               [{"title": "ServiceAccount 설정", "url": "https://kubernetes.io/docs/tasks/configure-pod-container/configure-service-account/"},
                {"title": "NetworkPolicy", "url": "https://kubernetes.io/docs/concepts/services-networking/network-policies/"},
                {"title": "Secret", "url": "https://kubernetes.io/docs/concepts/configuration/secret/"}], 1436)
b.use_case = '보안 점검표의 "latest 이미지 금지", "모든 Pod 는 정책으로 격리", "비밀번호 교체 영향 범위" 같은 항목을 실제 네임스페이스에서 확인하고 고칠 때 써요.'

# 1
b.nt('없는 서비스 계정 때문에 Pod 가 생기지 않는 Deployment 살리기',
     'Deployment `reporter` 를 적용했는데 Pod 가 하나도 생기지 않습니다. 원인을 찾아 Pod 가 뜨게 하세요.\n\n'
     '- Deployment 가 쓰기로 한 서비스 계정 이름은 바꾸지 마세요(권한 설정이 그 이름에 맞춰져 있습니다).\n'
     '- 이 앱은 쿠버네티스 API 를 부르지 않으니, 새로 만드는 계정은 **토큰을 자동으로 넣지 않게** 만드세요.\n'
     '- 끝나면 `reporter` Pod 1개가 준비(Ready)돼 있고, 그 Pod 안에 API 토큰 파일이 없어야 합니다.',
     'Pod 를 만드는 쪽은 ReplicaSet 이라 그 이벤트에 실패 이유가 남습니다(`kubectl describe rs -l app=reporter`). 계정을 만든 뒤에도 Pod 가 한참 안 생기면, ReplicaSet 이 실패할 때마다 다시 시도하는 간격을 늘려 왔기 때문일 수 있습니다. 기다리지 말고 Deployment 를 다시 시작해 보세요.',
     "kubectl get deploy,rs,pod -l app=reporter\nkubectl describe rs -l app=reporter | tail -3      # serviceaccount \"...\" not found\n"
     "sa=$(kubectl get deploy reporter -o jsonpath='{.spec.template.spec.serviceAccountName}')\n"
     "kubectl create serviceaccount $sa\nkubectl patch serviceaccount $sa -p '{\"automountServiceAccountToken\": false}'\n"
     "kubectl rollout restart deploy/reporter\nkubectl rollout status deploy/reporter --timeout=120s\n"
     "kubectl exec deploy/reporter -- ls /var/run/secrets/kubernetes.io/serviceaccount   # 없다고 나오면 토큰이 안 들어간 것\n\n"
     "# 검증 환경에서는 90초 동안 실패한 뒤 계정을 만들었을 때 Pod 가 생기기까지 약 75초 걸렸다(버전·런타임에 따라 다를 수 있다). rollout restart 는 새 ReplicaSet 을 만들어 바로 다시 시도하게 한다",
     S1,
     [chk('Deployment 의 계정 이름을 그대로 두었다', '[ "$(' + J('deploy', 'reporter', '.spec.template.spec.serviceAccountName') + ')" = "$(cat ' + L + '/sa)" ]'),
      chk('계정이 토큰을 자동으로 넣지 않는다', '[ "$(' + J('serviceaccount', '"$(cat ' + L + '/sa)"', '.automountServiceAccountToken') + ')" = false ] && [ "$(' + J('deploy', 'reporter', '.spec.template.spec.automountServiceAccountToken') + ')" != true ]'),
      chk('Pod 가 준비됐다', '[ "$(' + J('deploy', 'reporter', '.status.readyReplicas') + ')" = 1 ] && [ "$(' + J('deploy', 'reporter', '.status.availableReplicas') + ')" = 1 ]'),
      chk('Pod 안에 API 토큰이 없다', 'p=$(' + LIVE_POD + '); [ -n "$p" ] && [ "$(' + J('pod', '$p', '.spec.serviceAccountName') + ')" = "$(cat ' + L + '/sa)" ] && ' + K + ' exec "$p" -- test ! -e ' + TOKEN)])

# 2
b.nt('태그 없이 또는 latest 로 이미지를 쓰는 Pod 찾기',
     '보안 점검 규칙에 "이미지는 버전 태그를 붙여 쓴다(태그 없음·`latest` 금지)" 가 있습니다. 같은 태그가 다른 내용을 가리킬 수 있어, 언제 받느냐에 따라 다른 이미지가 뜨기 때문입니다.\n\n'
     '이 네임스페이스의 Pod 6개 중 **어느 컨테이너든**(준비 컨테이너 포함) 태그가 없거나 `latest` 인 이미지를 쓰는 Pod 의 이름을 `/tmp/latest.txt` 에 한 줄에 하나씩 적으세요. 이번에는 고치지 말고 찾기만 합니다.',
     '`kubectl get pod` 의 기본 출력에는 이미지가 안 나옵니다. jsonpath 의 `range` 로 Pod 마다 이름과 `spec.containers[*].image`, `spec.initContainers[*].image` 를 한 줄에 펼쳐 보세요. `docker.io/library/` 가 앞에 붙은 이름도 태그는 맨 끝의 `:` 뒤입니다.',
     "kubectl get pod -o jsonpath='{range .items[*]}{.metadata.name}{\"\\t\"}{.spec.initContainers[*].image} {.spec.containers[*].image}{\"\\n\"}{end}'\n"
     "kubectl get pod -o jsonpath='{range .items[*]}{.metadata.name}{\"\\t\"}{.spec.initContainers[*].image} {.spec.containers[*].image}{\"\\n\"}{end}' |\n"
     "  awk -F'\\t' '{ n=split($2, a, \" \"); for (i=1; i<=n; i++) { img=a[i]; sub(/.*\\//, \"\", img); if (img !~ /:/ || img ~ /:latest$/) { print $1; break } } }' > /tmp/latest.txt\ncat /tmp/latest.txt\n\n"
     "# 마지막 / 뒤만 보고 태그를 가린다(레지스트리 주소의 포트 :5000 을 태그로 잘못 읽지 않게). 태그가 없거나 latest 면 imagePullPolicy 기본값도 Always 가 된다. 준비 컨테이너는 STATUS 에도 잘 안 드러나 빠뜨리기 쉽다",
     S2,
     [chk('Pod 를 그대로 두었다', SAME_PODS),
      chk('찾은 Pod 목록이 맞다', ANSWER('/tmp/latest.txt'))])

# 3
b.nt('어떤 정책에도 걸리지 않아 들어오는 접속이 열려 있는 Pod 찾기',
     '"모든 Pod 는 NetworkPolicy 로 들어오는 접속(Ingress)이 격리돼 있어야 한다" 는 점검 항목이 있습니다. 이 네임스페이스에는 Pod 6개와 NetworkPolicy 5개가 있습니다.\n\n'
     '들어오는 쪽으로 **어떤 정책에도 선택되지 않아 아무 곳에서나 접속할 수 있는** Pod 의 이름을 `/tmp/open.txt` 에 한 줄에 하나씩 적으세요. 정책과 Pod 는 고치지 마세요. 나가는 쪽(Egress)만 다루는 정책은 들어오는 접속을 막지 않습니다.',
     '정책마다 `podSelector`(어떤 Pod 를 고르는지)와 `policyTypes`(어느 방향을 격리하는지)를 보세요. `policyTypes` 를 적지 않고 만들면 API 서버가 채워 넣는 값(`kubectl get networkpolicy report-out -o yaml` 로 실제로 확인), 그리고 `NotIn` 이 그 라벨이 **없는** Pod 를 어떻게 다루는지가 함정입니다. Pod 라벨은 `--show-labels` 로 봅니다.',
     "kubectl get pod --show-labels\nkubectl get networkpolicy -o yaml | grep -E 'name:|podSelector|matchLabels|key:|operator|values|policyTypes|- Ingress|- Egress' \n"
     "kubectl describe networkpolicy | grep -E '^Name:|PodSelector|Policy Types'\n"
     "kubectl get networkpolicy report-out -o jsonpath='{.spec.policyTypes}{\"\\n\"}'   # 적지 않고 만들었는데 서버가 채웠다: [\"Ingress\",\"Egress\"]\n"
     "# 들어오는 쪽을 격리하는 정책: front-only(app=web), data-in(tier 가 db·cache), report-out(policyTypes 를 적지 않고 만들면 서버가 Ingress 를 채우고, egress 규칙이 있으면 Egress 도 채운다),\n"
     "#   not-dev(env 가 dev 가 아닌 Pod. env 라벨이 없는 Pod 도 NotIn 에 걸린다). batch-out 은 Egress 만이라 들어오는 접속은 그대로 열려 있다\n"
     "kubectl get pod -l 'app notin (web,report),tier notin (db,cache),env=dev' -o name | cut -d/ -f2 > /tmp/open.txt\ncat /tmp/open.txt\n\n"
     "# 셀렉터의 env=dev 는 env 라벨이 있고 값이 dev 인 Pod 만 고르므로 not-dev 에 걸리지 않는 Pod 와 같다",
     S3,
     [chk('정책과 Pod 를 그대로 두었다', NP_SAME + ' && ' + SAME_PODS),
      chk('찾은 Pod 목록이 맞다', ANSWER('/tmp/open.txt'))])

# 4
b.nt('모든 포트를 열어 둔 허용 규칙을 쓰는 포트 하나로 좁히기',
     'NetworkPolicy `api-allow` 는 `web` Pod 에서 `api` Pod 로 들어오는 접속을 허용하는데, 규칙에 포트를 적지 않아 `api` 의 **모든 포트**(관리용 포트 포함)가 `web` 에 열려 있습니다. `web` 이 실제로 쓰는 것은 Service `api` 가 보내는 포트뿐입니다.\n\n'
     '`api-allow` 를 고쳐 Service `api` 가 Pod 로 보내는 그 포트 하나만 열리게 하세요.\n\n- 허용 대상(`web` Pod)과 정책이 고르는 Pod(`api`)는 그대로 둡니다.\n- 정책을 새로 만들지 말고 `api-allow` 하나만 고칩니다.',
     'Service 의 `targetPort` 가 숫자가 아니라 **이름**일 수 있습니다. 그 이름이 Pod 의 어느 `containerPort` 인지 확인하세요. NetworkPolicy 의 `ports` 에는 숫자와 이름 어느 쪽이든 쓸 수 있고, 허용 규칙 안에서 `from` 과 나란히 둡니다.',
     "kubectl get svc api -o jsonpath='{.spec.ports[0].targetPort}{\"\\n\"}'                 # http (이름)\n"
     "kubectl get pod api -o jsonpath='{range .spec.containers[0].ports[*]}{.name}={.containerPort}{\"\\n\"}{end}'\n"
     "kubectl patch networkpolicy api-allow --type=json -p '[{\"op\":\"add\",\"path\":\"/spec/ingress/0/ports\",\"value\":[{\"protocol\":\"TCP\",\"port\":\"http\"}]}]'\n"
     "kubectl describe networkpolicy api-allow\n\n"
     "# port 에 숫자(위에서 본 http 의 containerPort)를 적어도 된다. ports 를 from 과 다른 규칙(- 로 새 항목)에 두면 \"web 에서 오는 모든 포트\" 또는 \"모두에게 그 포트\" 가 따로 열린다",
     S4,
     [chk('정책 하나가 같은 Pod 를 고른다', '[ "$(' + K + ' get networkpolicy -o name 2>/dev/null | tr -d " \\n")" = networkpolicy.networking.k8s.io/api-allow ] && [ "$(' + NPJ('.spec.podSelector.matchLabels.app') + ')" = api ] && [ -z "$(' + NPJ('.spec.podSelector.matchExpressions') + ')" ] && ' + NPJ('.spec.policyTypes') + ' | grep -q Ingress'),
      chk('허용 대상은 web Pod 그대로다', '[ "$(' + NPJ('{range .spec.ingress[*]}r{end}'[1:-1]) + ')" = r ] && [ "$(' + NPJ('{range .spec.ingress[*].from[*]}{.podSelector.matchLabels.app}|{.namespaceSelector}|{.ipBlock};{end}'[1:-1]) + ')" = "web||;" ]'),
      chk('Service 가 쓰는 포트 하나만 연다', 'p=$(cat ' + L + '/port); v=$(' + NPJ('{range .spec.ingress[*].ports[*]}{.port}|{.protocol}|{.endPort};{end}'[1:-1]) + '); [ -n "$p" ] && { [ "$v" = "$p|TCP|;" ] || [ "$v" = "http|TCP|;" ]; }')])

# 5
b.nt('비밀번호를 바꾸기 전에 그 Secret 을 쓰는 Pod 모두 찾기',
     'Secret `db-cred` 의 비밀번호를 바꿀 예정입니다. 바꾼 뒤 다시 시작해야 할 Pod 를 미리 알아야 합니다.\n\n'
     '이 네임스페이스의 Pod 6개 중 **Secret `db-cred` 를 쓰는** Pod 의 이름을 `/tmp/users.txt` 에 한 줄에 하나씩 적으세요. 환경 변수, 볼륨, 준비 컨테이너 등 어디서 쓰든 셉니다. 고치지 말고 찾기만 합니다.\n\n'
     '같은 이름의 **ConfigMap** `db-cred` 와 옛 Secret `db-cred-old` 도 있으니 헷갈리지 마세요.',
     '`kubectl get pod 이름 -o yaml | grep -n -B5 db-cred` 처럼 이름이 나오는 곳 바로 위의 필드를 보면 무엇을 가리키는지 압니다. `secretKeyRef`·`secretRef`·`secret:`(볼륨, projected 안의 secret 도) 는 Secret, `configMapKeyRef`·`configMapRef`·`configMap:` 은 ConfigMap 입니다.',
     "for p in $(kubectl get pod -o name); do echo \"== $p\"; kubectl get $p -o yaml | grep -B2 -E 'name: db-cred(-old)?$|secretName: db-cred' | grep -vE '^--$'; done\n"
     "for p in $(kubectl get pod -o name | cut -d/ -f2); do\n"
     "  kubectl get pod $p -o jsonpath='{.spec.initContainers[*].env[*].valueFrom.secretKeyRef.name} {.spec.containers[*].env[*].valueFrom.secretKeyRef.name} {.spec.containers[*].envFrom[*].secretRef.name} {.spec.volumes[*].secret.secretName} {.spec.volumes[*].projected.sources[*].secret.name}' |\n"
     "    tr ' ' '\\n' | grep -qx db-cred && echo $p\n"
     "done > /tmp/users.txt\ncat /tmp/users.txt\n\n"
     "# Secret 을 환경 변수로 받은 Pod 는 다시 시작해야 새 값을 본다. 볼륨(projected 포함)으로 받은 Pod 는 파일이 잠시 뒤 바뀌지만, 앱이 시작할 때 한 번만 읽으면 역시 다시 시작해야 한다",
     S5,
     [chk('Pod 를 그대로 두었다', SAME_PODS),
      chk('찾은 Pod 목록이 맞다', ANSWER('/tmp/users.txt'))])

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    3: EX + '''# Pod 의 라벨과, 정책마다 누구를 고르고 어느 방향을 막는지 나란히 본다
kubectl get pod --show-labels
kubectl describe networkpolicy | grep -E '^Name:|PodSelector|Policy Types'

# report-out 은 policyTypes 를 적지 않고 만들었는데 서버가 Ingress 도 채웠다
kubectl get networkpolicy report-out -o jsonpath='{.spec.policyTypes}{"\\n"}'

# 들어오는 쪽을 막는 정책은 넷이다. front-only(app=web), data-in(tier 가 db·cache), report-out(app=report), not-dev(env 가 dev 가 아닌 Pod)
# NotIn 은 env 라벨이 없는 Pod 도 고른다. batch-out 은 Egress 만이라 들어오는 접속을 막지 않는다
# Pod 를 하나씩 대어 보고 어디에도 걸리지 않는 것만 적는다
printf '%s\\n' p2 p5 > /tmp/open.txt
cat /tmp/open.txt

# 라벨 조건으로 한 번에 고를 수도 있다: kubectl get pod -l 'app notin (web,report),tier notin (db,cache),env=dev' 로 같은 결과가 나온다''',
})

if __name__ == '__main__':
    preview(b)
