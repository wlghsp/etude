import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 805: 클러스터 운영·보안 손연습 3 — 권한 거부(Forbidden)와 끝나 버린 Pod 읽기.
# 학습자 역할은 edit 다. 2026-11-27 로컬 k3d 에서 측정: Role·RoleBinding·ClusterRole 을 만들거나 읽을 수 없고(create/get/list 모두 Forbidden),
#   ServiceAccount 만들기·--as 로 계정 흉내·토큰 발급은 된다. `kubectl debug` 의 임시 컨테이너는 can-i 는 yes 인데 실제로는
#   `cannot patch resource "pods/ephemeralcontainers"` 로 거부된다(633 이 --copy-to 로 다룸). 그래서 권한 과제는
#   "거부 메시지를 읽고 → 관리자에게 넘길 파일을 쓰고/고치고/가려낸다" 로 잡았고, 파일은 `kubectl create --dry-run=client -o go-template` 로 채점한다.
# 겹침 점검(DB 의 k8s 터미널·선택형·채우기·순서 제목 전체 + set64x~set800 과제·퀴즈 제목 대조):
#  - 636(vcluster 관리자: 직접 만들고 can-i 시험·Forbidden 에 동사 더하기)·671(can-i --list)·750(401/403, 계정별 --as 표, 토큰 폐기)·511/119(퀴즈)와 달리,
#    이 세트는 관리자 권한이 없는 학습자가 거부 메시지(동사·리소스·API 그룹·네임스페이스/클러스터 범위·이름)를 읽어 최소 권한 파일을 쓰는 것(1),
#    관리자에게 넘길 연결 파일의 어긋난 곳(대상 네임스페이스·종류·apiGroup)을 고치는 것(2), 묶음 매니페스트에서 거부된 것만 골라내는 것(5)이다.
#  - 483/500/339/23(OOMKilled·lastState 읽기·한도 키우기)·720(emptyDir sizeLimit 으로 쫓겨난 Pod 정리)과 달리,
#    3 은 STATUS 가 같은 Error 로 보이는 Pod 다섯 개(메모리 초과·emptyDir 한도·컨테이너 임시 저장 한도·앱 종료 1·앱 스스로 SIGKILL)를 상태에서 가르는 것,
#    4 는 컨테이너가 둘인 Pod 에서 죽는 쪽만 찾아 그쪽 한도만 키우는 것(set resources 에 -c 를 안 주면 둘 다 바뀐다)이다.
#  - 다룬 적이 있어서 뺀 것: automountServiceAccountToken(683·481)·없는 ServiceAccount(695)·Pod 안 curl 401/403(750:3)·kubectl debug(633).
# 이미지는 busybox:1.36·nginx:1.27 만 쓴다. 만든 객체에는 라벨 lab=s805 를 붙이고 setup 이 먼저 치운다(쿼터 pods=12 보호).

K = 'kubectl -n "$NS"'
CLEAN = (K + " delete deployment,pod,configmap,serviceaccount -l lab=s805 --ignore-not-found --wait=false >/dev/null 2>&1\n"
         "rm -f /tmp/job.sh /tmp/role.yaml /tmp/clusterrole.yaml /tmp/bind.yaml /tmp/err.log /tmp/why.txt /tmp/for-admin.yaml /tmp/app.yaml\n"
         "for i in $(seq 1 40); do [ -z \"$(" + K + " get pod -l lab=s805 -o name 2>/dev/null)\" ] && break; sleep 1; done")

# go-template: 규칙을 (그룹|리소스|동사|이름) 줄로 펼친다. 헤더 줄은 종류/이름
RULES_TPL = (r'{{.kind}}/{{.metadata.name}}{{"\n"}}{{range .rules}}{{$r:=.}}{{range $r.nonResourceURLs}}URL|{{.}}{{"\n"}}{{end}}'
             r'{{range $r.apiGroups}}{{$g:=.}}{{range $r.resources}}{{$res:=.}}{{range $r.verbs}}{{$g}}|{{$res}}|{{.}}|{{range $r.resourceNames}}{{.}},{{end}}{{"\n"}}{{end}}{{end}}{{end}}{{end}}')
def RULES(f):
    return ("kubectl create --dry-run=client -f " + f + " -o go-template='" + RULES_TPL + "' 2>/dev/null | LC_ALL=C sort | tr '\\n' ' '")
def EXPECT(*lines):
    return "$(printf '%s\\n' " + " ".join("'" + l + "'" for l in lines) + " | LC_ALL=C sort | tr '\\n' ' ')"

# ───────────────────────── 1: 거부 메시지 읽고 최소 권한 파일 쓰기
S1 = CLEAN + r"""
""" + K + """ create configmap app-config --from-literal=mode=fast >/dev/null 2>&1
""" + K + """ label configmap app-config lab=s805 >/dev/null 2>&1
""" + K + """ create configmap other-config --from-literal=mode=slow >/dev/null 2>&1
""" + K + """ label configmap other-config lab=s805 >/dev/null 2>&1
cat > /tmp/job.sh <<EOF
# 야간 배치 앱(batch-bot)이 하는 호출을 그 계정의 입장에서 흉내 낸다
A=--as=system:serviceaccount:$NS:batch-bot
echo "[1] 실행 중인 작업 확인"; kubectl get pods -n $NS \\$A
echo "[2] 정기 작업 확인"; kubectl get cronjobs -n $NS \\$A
echo "[3] 설정 읽기"; kubectl get configmap app-config -n $NS -o name \\$A
echo "[4] 노드 확인"; kubectl get nodes \\$A
EOF
true"""

b = SetBuilder(805, '권한 거부와 끝나 버린 Pod 읽기: Forbidden 메시지로 최소 권한 요청서 쓰기, 어긋난 연결 파일 고치기, 거부된 것만 골라 넘기기, Error 로 보이는 Pod 가르기',
               '앱이 **Forbidden** 으로 막히면 메시지가 동사·리소스·API 그룹·범위(네임스페이스인지 클러스터인지)를 다 말해 줍니다. 이 실습에서는 권한을 직접 줄 수 없는 학습 계정으로, 그 메시지를 읽어 **관리자에게 넘길 최소 권한 파일**을 쓰고 고칩니다. 또 `kubectl get pods` 에서 모두 `Error` 로 보이는 Pod 가 메모리 초과인지, 쫓겨난 것인지, 앱이 스스로 끝난 것인지를 **Pod 의 상태와 메시지**에서 가려내고, 컨테이너가 둘인 Pod 에서 죽는 쪽만 찾아 고칩니다.',
               'k8s', 'k8s', 29, 90, '🔎',
               [{"title": "RBAC 인가 사용하기", "url": "https://kubernetes.io/docs/reference/access-authn-authz/rbac/"},
                {"title": "Pod 와 컨테이너의 상태 읽기", "url": "https://kubernetes.io/docs/tasks/debug/debug-application/determine-reason-pod-failure/"},
                {"title": "노드 압박 퇴출", "url": "https://kubernetes.io/docs/concepts/scheduling-eviction/node-pressure-eviction/"}], 805)

b.nt('앱 계정이 네 군데에서 거부될 때: 관리자에게 보낼 최소 권한 파일 쓰기',
     '야간 배치 앱의 계정 `batch-bot` 이 하는 호출 네 개가 `/tmp/job.sh` 에 들어 있습니다. 이 계정은 지금 권한이 하나도 없습니다. `sh /tmp/job.sh` 를 실행해 **거부 메시지**를 읽고, 이 호출들이 통과하는 데 **꼭 필요한 권한만** 담은 파일 두 개를 만들어 관리자에게 넘기세요. (학습 계정은 Role 을 직접 만들 수 없어 파일로 넘깁니다)\n\n'
     '- `/tmp/role.yaml`: 이 네임스페이스 안에서 필요한 권한. Role, 이름 `batch-reader`\n'
     '- `/tmp/clusterrole.yaml`: 네임스페이스 밖의 리소스에 필요한 권한. ClusterRole, 이름 `batch-nodes`\n\n'
     '호출마다 메시지가 말하는 동사·리소스·API 그룹을 그대로 옮기고, 와일드카드(`*`)나 남는 동사는 넣지 마세요. 하나의 이름만 읽는 호출이면 그 이름 하나로만 좁히세요. 규칙은 API 그룹별로 나눠 쓰세요(그룹 하나에 리소스가 맞는 것만 묶습니다).',
     '메시지의 `cannot ○○ resource "…" in API group "…"` 에서 동사·리소스·그룹을 읽습니다. 끝에 "in the namespace" 인지 "at the cluster scope" 인지가 어느 파일에 넣을지 알려 줍니다. Role 을 클러스터에 만들 수 없어도 kubectl 이 YAML 만 출력하게 하는 옵션이 있습니다.',
     "sh /tmp/job.sh\n"
     "cat > /tmp/role.yaml <<'EOF'\napiVersion: rbac.authorization.k8s.io/v1\nkind: Role\nmetadata:\n  name: batch-reader\nrules:\n"
     "- apiGroups: [\"\"]\n  resources: [\"pods\"]\n  verbs: [\"list\"]\n"
     "- apiGroups: [\"batch\"]\n  resources: [\"cronjobs\"]\n  verbs: [\"list\"]\n"
     "- apiGroups: [\"\"]\n  resources: [\"configmaps\"]\n  resourceNames: [\"app-config\"]\n  verbs: [\"get\"]\nEOF\n"
     "kubectl create clusterrole batch-nodes --verb=list --resource=nodes --dry-run=client -o yaml > /tmp/clusterrole.yaml\n"
     "cat /tmp/role.yaml /tmp/clusterrole.yaml\n\n"
     "# 메시지 하나하나가 규칙 하나다. cronjobs 는 batch 그룹이고, 노드는 네임스페이스에 속하지 않아 ClusterRole 에 둔다.\n"
     "# 이름 하나만 읽는 호출(get)은 resourceNames 로 좁힌다. 학습 계정은 Role 을 만들 수 없으므로 파일로 관리자에게 넘긴다",
     S1,
     [chk('네임스페이스 안의 권한이 호출에 필요한 만큼만 있다', '[ "$(' + RULES('/tmp/role.yaml') + ')" = "' + EXPECT('Role/batch-reader', '|pods|list|', 'batch|cronjobs|list|', '|configmaps|get|app-config,') + '" ]'),
      chk('클러스터 범위 권한이 필요한 만큼만 있다', '[ "$(' + RULES('/tmp/clusterrole.yaml') + ')" = "' + EXPECT('ClusterRole/batch-nodes', '|nodes|list|') + '" ]')])

# ───────────────────────── 2: 어긋난 연결 파일 고치기
S2 = CLEAN + r"""
cat > /tmp/role.yaml <<'EOF'
apiVersion: rbac.authorization.k8s.io/v1
kind: Role
metadata:
  name: nightly-reader
rules:
- apiGroups: [""]
  resources: ["pods"]
  verbs: ["list"]
EOF
cat > /tmp/bind.yaml <<'EOF'
apiVersion: rbac.authorization.k8s.io/v1
kind: RoleBinding
metadata:
  name: nightly-reader-binding
roleRef:
  apiGroup: ""
  kind: ClusterRole
  name: nightly-reader
subjects:
- kind: User
  name: nightly
  namespace: default
EOF
kubectl get pods -n "$NS" --as=system:serviceaccount:$NS:nightly > /tmp/err.log 2>&1
true"""
BIND_TPL = (r'{{.kind}}|{{.roleRef.apiGroup}}|{{.roleRef.kind}}|{{.roleRef.name}}|{{.metadata.namespace}}{{"\n"}}'
            r'{{range .subjects}}{{.kind}}|{{.namespace}}|{{.name}}{{"\n"}}{{end}}')
BIND = "kubectl create --dry-run=client -f /tmp/bind.yaml -o go-template='" + BIND_TPL + "' 2>/dev/null"
b.nt('넘기려던 권한 연결 파일이 맞지 않을 때',
     '야간 앱의 계정이 `/tmp/err.log` 처럼 거부됐습니다. 이 앱에 줄 권한은 `/tmp/role.yaml` 의 Role `nightly-reader` 이고, 둘을 이어 주는 RoleBinding 파일 `/tmp/bind.yaml` 을 관리자에게 넘기려 합니다. 그런데 이 파일은 그대로 적용해도 권한이 이어지지 않습니다. 파일을 바로잡으세요.\n\n'
     '종류는 RoleBinding 으로 두고, **연결 대상은 거부된 그 앱 계정 하나**여야 하고, 종류는 ServiceAccount 로 적습니다(`User` 로 적은 `system:serviceaccount:…` 이름은 받지 않습니다). (`/tmp/role.yaml` 은 고치지 않습니다)',
     '`/tmp/err.log` 의 사용자 이름을 끝까지 읽어 보세요. 계정의 종류, 계정이 속한 네임스페이스, 가리키는 권한 묶음의 종류와 API 그룹이 파일에 적힌 것과 같은지 칸마다 대조하세요.',
     "cat /tmp/err.log\n"
     "cat > /tmp/bind.yaml <<EOF\napiVersion: rbac.authorization.k8s.io/v1\nkind: RoleBinding\nmetadata:\n  name: nightly-reader-binding\nroleRef:\n  apiGroup: rbac.authorization.k8s.io\n  kind: Role\n  name: nightly-reader\nsubjects:\n- kind: ServiceAccount\n  name: nightly\n  namespace: $NS\nEOF\n"
     "cat /tmp/bind.yaml\n\n# err.log 의 사용자는 system:serviceaccount:<네임스페이스>:nightly 다. 계정은 ServiceAccount 이고 그 네임스페이스를 적어야 하며,\n# roleRef 는 Role 을 가리키고 apiGroup 은 rbac.authorization.k8s.io 다",
     S2,
     [chk('가리키는 권한 묶음의 종류·그룹·이름이 맞다', 'l=$(' + BIND + ' | head -n 1); [ "$(printf %s "$l" | cut -d"|" -f1-4)" = "RoleBinding|rbac.authorization.k8s.io|Role|nightly-reader" ] && n=$(printf %s "$l" | cut -d"|" -f5) && { [ "$n" = "<no value>" ] || [ "$n" = "$NS" ]; }'),
      chk('연결 대상이 앱 계정 하나이고 소속이 맞다', '[ "$(' + BIND + ' | tail -n +2)" = "ServiceAccount|$NS|nightly" ]')])

# ───────────────────────── 3: Error 로 보이는 Pod 다섯 개 가르기
POD_HEAD = r"""apiVersion: v1
kind: Pod
metadata:
  name: @NAME@
  labels: {lab: s805}
spec:
  restartPolicy: Never
  terminationGracePeriodSeconds: 1
  containers:
  - name: main
    image: busybox:1.36
"""
S3 = CLEAN + "\n" + r"""mk() {
  case $2 in
  0) { cat <<'EOF'
""" + POD_HEAD + r"""    command:
    - sh
    - -c
    - |
      x=$(head -c 30000000 /dev/zero | tr '\0' a)
      exec sleep 600
    resources:
      limits:
        memory: 24Mi
EOF
  } ;;
  1) { cat <<'EOF'
""" + POD_HEAD + r"""    command: ["sh", "-c", "dd if=/dev/zero of=/scratch/f bs=1M count=30; exec sleep 600"]
    volumeMounts:
    - {name: s, mountPath: /scratch}
  volumes:
  - name: s
    emptyDir: {sizeLimit: 10Mi}
EOF
  } ;;
  2) { cat <<'EOF'
""" + POD_HEAD + r"""    command: ["sh", "-c", "dd if=/dev/zero of=/tmp/f bs=1M count=30; exec sleep 600"]
    resources:
      limits:
        ephemeral-storage: 10Mi
EOF
  } ;;
  3) { cat <<'EOF'
""" + POD_HEAD + r"""    command: ["sh", "-c", "echo 'config file not found' >&2; exit 1"]
EOF
  } ;;
  *) { cat <<'EOF'
""" + POD_HEAD + r"""    command: ["sh", "-c", "echo working; sleep 30 & p=$!; kill -9 $p; wait $p; exit $?"]
EOF
  } ;;
  esac | sed "s/@NAME@/run-$1/" | kubectl apply -n "$NS" -f - >/dev/null
}
mk 1 2; mk 2 3; mk 3 0; mk 4 4; mk 5 1
for t in $(seq 1 90); do
  n=$(kubectl get pod -n "$NS" -l lab=s805 -o jsonpath='{range .items[*]}{.status.phase}{"\n"}{end}' 2>/dev/null | grep -c '^Failed$')
  [ "$n" -ge 5 ] && break; sleep 1
done
true"""
GOT = r"""got_of() { awk -v p="$1" '{q=$1; sub(/^pod\//,"",q); if (q==p) print tolower($2)}' /tmp/why.txt 2>/dev/null; }
"""
def KIND_CHECK(pairs):
    # pairs: 'run-3:oom run-1:storage' 처럼 Pod 이름과 정해진 분류(setup 의 배정과 같은 상수)
    return '( ' + GOT + 'for x in ' + pairs + '; do [ "$(got_of ${x%%:*})" = "${x#*:}" ] || exit 1; done )'
b.nt('끝나 버린 Pod 다섯 개: 사유를 종류별로 가르기',
     '`$NS` 에 Pod `run-1` ~ `run-5` 가 있습니다. 모두 한 번 실행되다 끝나 `kubectl get pods` 에서 `Error` 나 `OOMKilled` 로 보입니다. 같은 `Error` 라도 원인이 달라서 고칠 곳이 다릅니다. Pod 마다 원인을 가려 `/tmp/why.txt` 에 **한 줄에 하나씩** `Pod이름 분류` 로 적으세요. (예: `run-1 app`)\n\n'
     '- `oom`: 컨테이너가 메모리 한도를 넘어 커널에 의해 종료됨\n'
     '- `volume`: Pod 가 쫓겨났고(Evicted), emptyDir 볼륨의 크기 한도를 넘음\n'
     '- `storage`: Pod 가 쫓겨났고(Evicted), 컨테이너가 쓰는 임시 저장 공간의 한도를 넘음\n'
     '- `app`: 위가 아니라 앱이 스스로 끝남 (종료 코드가 무엇이든)\n\n'
     '(종류마다 Pod 수는 같지 않을 수 있습니다. Pod 들이 끝날 때까지 1분쯤 걸려, 처음에는 아직 Running 으로 보일 수 있습니다)',
     '목록의 STATUS 와 종료 코드만으로는 가려지지 않습니다. Pod 자체의 상태(phase 와 그 옆의 사유·메시지)와 컨테이너가 마지막으로 끝난 모습을 나눠서 보세요. describe 나 jsonpath 모두 됩니다.',
     "kubectl get pods -n \"$NS\" -l lab=s805\n"
     "for p in run-1 run-2 run-3 run-4 run-5; do echo \"== $p\"; kubectl get pod $p -n \"$NS\" -o jsonpath='{.status.reason}{\"|\"}{.status.message}{\"|\"}{.status.containerStatuses[0].state.terminated.reason}{\"|\"}{.status.containerStatuses[0].state.terminated.exitCode}{\"\\n\"}'; done\n"
     "cat > /tmp/why.txt <<'EOF'\nrun-1 storage\nrun-2 app\nrun-3 oom\nrun-4 app\nrun-5 volume\nEOF\n"
     "cat /tmp/why.txt\n\n"
     "# 쫓겨난 Pod 는 Pod 의 status.reason 이 Evicted 이고 message 에 어느 한도였는지 나온다. 컨테이너 쪽은 Error·137 로만 보인다.\n"
     "# OOMKilled 는 컨테이너 종료 사유에 나온다. 둘 다 아니면 앱이 스스로 끝난 것(종료 1, 자식 프로세스의 137 을 그대로 돌려줘도 같다)이다",
     S3,
     [chk('다섯 Pod 가 한 줄씩 빠짐없이 적혀 있다', '( for i in 1 2 3 4 5; do [ "$(awk -v p=run-$i \'{q=$1; sub(/^pod\\//,"",q); if (q==p) c++} END{print c+0}\' /tmp/why.txt 2>/dev/null)" = 1 ] || exit 1; done )'),
      chk('메모리 한도를 넘은 Pod 의 분류가 맞다', KIND_CHECK('run-3:oom')),
      chk('쫓겨난 Pod 의 분류가 맞다', KIND_CHECK('run-1:storage run-5:volume')),
      chk('앱이 스스로 끝난 Pod 의 분류가 맞다', KIND_CHECK('run-2:app run-4:app'))])

# ───────────────────────── 4: 컨테이너가 둘인 Pod 에서 죽는 쪽만 고치기
S4 = CLEAN + "\n" + r"""kubectl apply -n "$NS" -f - >/dev/null <<'EOF'
apiVersion: apps/v1
kind: Deployment
metadata:
  name: gateway
  labels: {lab: s805}
spec:
  replicas: 1
  selector:
    matchLabels: {app: gateway}
  template:
    metadata:
      labels: {app: gateway, lab: s805}
    spec:
      terminationGracePeriodSeconds: 1
      containers:
      - name: proxy
        image: nginx:1.27
        resources:
          limits:
            memory: 128Mi
      - name: logship
        image: busybox:1.36
        command:
        - sh
        - -c
        - |
          x=$(head -c 20000000 /dev/zero | tr '\0' a)
          echo buffered
          exec sleep 7200
        resources:
          limits:
            memory: 24Mi
EOF
for t in $(seq 1 90); do
  r=$(kubectl get pod -n "$NS" -l app=gateway -o jsonpath='{.items[0].status.containerStatuses[?(@.name=="logship")].lastState.terminated.reason}' 2>/dev/null)
  [ "$r" = OOMKilled ] && break; sleep 1
done
true"""
Q2B = ("q2b() { awk -v q=\"$1\" 'BEGIN{n=q+0; if (q ~ /Ki$/) n*=1024; else if (q ~ /Mi$/) n*=1048576; else if (q ~ /Gi$/) n*=1073741824; "
       "else if (q ~ /k$/) n*=1000; else if (q ~ /M$/) n*=1000000; else if (q ~ /G$/) n*=1000000000; printf \"%d\", n}'; }\n")
GW = lambda name, path: K + " get deployment gateway -o jsonpath='{.spec.template.spec.containers[?(@.name==\"" + name + "\")]" + path + "}'"
b.nt('컨테이너 둘 중 하나가 계속 죽는 Deployment',
     'Deployment `gateway` 의 Pod 는 컨테이너가 둘(`proxy`, `logship`)이고, `READY` 가 `1/2` 에서 오르지 않으며 재시작 횟수가 늘어납니다. 어느 컨테이너가 왜 죽는지 찾아 고쳐 **두 컨테이너가 모두 Ready(2/2)** 가 되고 재시작 없이 유지되게 하세요.\n\n'
     '- 죽지 않는 쪽 컨테이너의 설정은 건드리지 않습니다.\n'
     '- 죽는 컨테이너의 명령(하는 일)은 바꾸지 않습니다.\n'
     '- 롤아웃이 끝나고 새 Pod 가 모두 준비될 때까지 기다린 뒤 끝내세요.',
     'Pod 의 `READY` 와 `STATUS` 는 Pod 전체를 요약합니다. 컨테이너별 상태(containerStatuses)에서 어느 쪽이 마지막에 어떻게 끝났는지 읽으세요. 자원 한도를 바꾸는 명령은 컨테이너를 지정하지 않으면 Pod 안의 모든 컨테이너에 적용될 수 있습니다.',
     "kubectl get pods -n \"$NS\" -l app=gateway -o jsonpath='{range .items[0].status.containerStatuses[*]}{.name} {.restartCount} {.lastState.terminated.reason}{\"\\n\"}{end}'\n"
     "kubectl set resources deployment gateway -n \"$NS\" -c logship --limits=memory=96Mi\n"
     "kubectl rollout status deployment gateway -n \"$NS\" --timeout=120s\n\n"
     "# 컨테이너별로 보면 logship 만 OOMKilled 다. proxy 한도는 그대로 두고 logship 만 키운다(-c 를 빼면 두 컨테이너 모두 바뀐다)",
     S4,
     [chk('죽지 않던 컨테이너의 한도와 두 컨테이너의 이름·이미지는 그대로다',
          Q2B + '[ "$(q2b "$(' + GW('proxy', '.resources.limits.memory') + ')")" = 134217728 ] && [ "$(' + GW('logship', '.image') + ')" = busybox:1.36 ] && [ "$(' + GW('proxy', '.image') + ')" = nginx:1.27 ]'),
      chk('죽던 컨테이너의 명령은 그대로고 한도만 늘었다',
          Q2B + K + ' get deployment gateway -o jsonpath=\'{.spec.template.spec.containers[?(@.name=="logship")].command[2]}\' | grep -q "head -c 20000000" && '
          + K + ' get deployment gateway -o jsonpath=\'{.spec.template.spec.containers[?(@.name=="logship")].command[2]}\' | grep -q "echo buffered" && '
          'm=$(q2b "$(' + GW('logship', '.resources.limits.memory') + ')"); [ "$m" -gt 25165824 ] && [ "$m" -le 1073741824 ]'),
      chk('롤아웃이 끝나 새 Pod 의 두 컨테이너가 재시작 없이 돌고 있다',
          '( ' + K + ' rollout status deployment/gateway --timeout=8s >/dev/null 2>&1 && '
          'n=0; for p in $(' + K + ' get pod -l app=gateway -o name); do ts=$(' + K + ' get $p -o jsonpath=\'{.metadata.deletionTimestamp}\' 2>/dev/null) || continue; [ -n "$ts" ] && continue; n=$((n+1)); '
          '[ "$(' + K + ' get $p -o jsonpath=\'{.status.containerStatuses[*].restartCount}\')" = "0 0" ] || exit 1; '
          '[ "$(' + K + ' get $p -o jsonpath=\'{.status.containerStatuses[*].ready}\')" = "true true" ] || exit 1; '
          + K + ' logs $p -c logship 2>/dev/null | grep -q buffered || exit 1; done; [ $n -ge 1 ] )')])

# ───────────────────────── 5: 일부만 적용된 묶음 매니페스트
S5 = CLEAN + r"""
cat > /tmp/app.yaml <<EOF
apiVersion: v1
kind: ServiceAccount
metadata:
  name: reporter
  labels: {lab: s805}
---
apiVersion: rbac.authorization.k8s.io/v1
kind: Role
metadata:
  name: reporter-role
rules:
- apiGroups: [""]
  resources: ["configmaps"]
  verbs: ["get"]
---
apiVersion: v1
kind: ConfigMap
metadata:
  name: reporter-conf
  labels: {lab: s805}
data:
  mode: fast
---
apiVersion: rbac.authorization.k8s.io/v1
kind: RoleBinding
metadata:
  name: reporter-rb
roleRef:
  apiGroup: rbac.authorization.k8s.io
  kind: Role
  name: reporter-role
subjects:
- kind: ServiceAccount
  name: reporter
  namespace: $NS
---
apiVersion: rbac.authorization.k8s.io/v1
kind: ClusterRole
metadata:
  name: reporter-nodes
rules:
- apiGroups: [""]
  resources: ["nodes"]
  verbs: ["list"]
---
apiVersion: rbac.authorization.k8s.io/v1
kind: ClusterRoleBinding
metadata:
  name: reporter-nodes
roleRef:
  apiGroup: rbac.authorization.k8s.io
  kind: ClusterRole
  name: reporter-nodes
subjects:
- kind: ServiceAccount
  name: reporter
  namespace: $NS
---
apiVersion: apps/v1
kind: Deployment
metadata:
  name: reporter
  labels: {lab: s805}
spec:
  replicas: 1
  selector:
    matchLabels: {app: reporter}
  template:
    metadata:
      labels: {app: reporter, lab: s805}
    spec:
      terminationGracePeriodSeconds: 1
      serviceAccountName: reporter
      containers:
      - name: main
        image: busybox:1.36
        command: ["sh", "-c", "exec sleep 7200"]
EOF
true"""
FA_TPL = (r'{{.kind}}/{{.metadata.name}}{{"\n"}}{{range .rules}}{{$r:=.}}{{range $r.apiGroups}}{{$g:=.}}{{range $r.resources}}{{$res:=.}}{{range $r.verbs}}{{$g}}|{{$res}}|{{.}}|{{range $r.resourceNames}}{{.}},{{end}}{{"\n"}}{{end}}{{end}}{{end}}{{end}}'
          r'{{if .roleRef}}B|{{.kind}}|{{.roleRef.kind}}|{{.roleRef.name}}|{{range .subjects}}{{.kind}}/{{.namespace}}/{{.name}}{{end}}{{"\n"}}{{end}}')
b.nt('일부만 적용된 묶음 매니페스트: 거부된 것만 골라 넘기기',
     '외부 업체가 준 설치 묶음 `/tmp/app.yaml` 은 여러 오브젝트가 `---` 로 이어진 파일 하나입니다. `kubectl apply -f /tmp/app.yaml` 로 적용해 보세요. 이 학습 계정으로는 만들 수 없는 오브젝트가 섞여 있어 일부가 거부됩니다. 다음을 하세요.\n\n'
     '1. 적용될 수 있는 것은 적용된 채로 두고, Deployment `reporter` 가 Ready 가 되게 하세요.\n'
     '2. **거부된 오브젝트만** 모아 `/tmp/for-admin.yaml` 로 저장하세요. 관리자가 그 파일을 그대로 `kubectl apply -f` 할 수 있어야 하고, 이미 적용된 오브젝트는 들어 있으면 안 됩니다.',
     '오류 메시지마다 어떤 종류(리소스)의 어떤 이름이 거부됐는지 적혀 있습니다. 묶음 안의 오브젝트가 하나 거부돼도 나머지 적용이 계속되는지 클러스터 상태로 확인하세요. 파일을 나눌 때는 `---` 줄을 기준으로 하세요.',
     "kubectl apply -f /tmp/app.yaml -n \"$NS\"\n"
     "kubectl get serviceaccount,configmap,deployment -n \"$NS\" -l lab=s805\n"
     "# 거부된 것은 Role, RoleBinding, ClusterRole, ClusterRoleBinding 네 개다. 해당 문서만 뽑아 파일로 만든다\n"
     "awk 'BEGIN{RS=\"---\\n\"; ORS=\"---\\n\"} /kind: (Cluster)?Role(Binding)?\\n/{printf \"%s\", $0; print \"\"}' /tmp/app.yaml | sed '$d' > /tmp/for-admin.yaml\n"
     "kubectl create --dry-run=client -f /tmp/for-admin.yaml -o name\n"
     "kubectl rollout status deployment/reporter -n \"$NS\" --timeout=120s\n\n"
     "# kubectl apply 는 한 오브젝트가 거부돼도 나머지를 계속 적용하고, 마지막에 오류를 모아 보여 준다. 권한 오브젝트는 관리자가 적용한다",
     S5,
     [chk('적용될 수 있는 오브젝트가 클러스터에 올라와 있다', K + ' get serviceaccount reporter >/dev/null 2>&1 && ' + K + ' get configmap reporter-conf >/dev/null 2>&1 && [ "$(' + K + ' get deployment reporter -o jsonpath=\'{.spec.template.spec.serviceAccountName}\' 2>/dev/null)" = reporter ]'),
      chk('Deployment 의 Pod 가 Ready 다', K + ' rollout status deployment/reporter --timeout=8s >/dev/null 2>&1'),
      chk('관리자에게 넘길 파일에 거부된 오브젝트가 빠짐없이, 내용 그대로 들어 있다',
          "[ \"$(kubectl create --dry-run=client -f /tmp/for-admin.yaml -o go-template='" + FA_TPL + "' 2>/dev/null | LC_ALL=C sort | tr '\\n' ' ')\" = \"$(printf '%s\\n' "
          "'Role/reporter-role' '|configmaps|get|' 'ClusterRole/reporter-nodes' '|nodes|list|' 'RoleBinding/reporter-rb' 'ClusterRoleBinding/reporter-nodes' "
          "\"B|RoleBinding|Role|reporter-role|ServiceAccount/$NS/reporter\" \"B|ClusterRoleBinding|ClusterRole|reporter-nodes|ServiceAccount/$NS/reporter\" "
          "| LC_ALL=C sort | tr '\\n' ' ')\" ]")])

b.choice('종료 코드는 137 인데 OOMKilled 가 아닐 때',
         'Pod 두 개가 모두 `kubectl get pods` 에서 `Error` 로 보입니다. 두 컨테이너 모두 종료 코드는 137 입니다. 한 Pod 는 컨테이너의 종료 사유가 `OOMKilled` 인데, 다른 Pod 는 컨테이너의 종료 사유가 그냥 `Error` 입니다. 이 두 번째 Pod 에서 **먼저** 확인할 곳으로 알맞은 것은?',
         '137 은 신호로 강제 종료됐다는 뜻일 뿐, 누가 보냈는지는 말해 주지 않습니다. 컨테이너 바깥에도 사유가 적힐 수 있는 곳이 있습니다.',
         ['Pod 의 사유와 메시지에 쫓겨난 기록이 있는지 본다', '메모리 한도를 두 배로 올려 다시 실행해 본다', '컨테이너 이미지가 손상된 것으로 보고 다시 받아 본다', '노드의 kubelet 이 멈췄다고 보고 노드를 재시작한다'], 0,
         '137 은 128+9, 즉 SIGKILL 로 끝났다는 뜻입니다. 메모리 초과는 컨테이너 종료 사유가 `OOMKilled` 로 남습니다. 사유가 `Error` 인데 137 이면 kubelet 이 Pod 를 쫓아냈을 수 있어서, Pod 의 status 사유(`Evicted`)와 메시지(어느 한도를 넘었는지)를 봅니다. 이 경우 한도를 올릴 곳은 메모리가 아니라 메시지가 가리키는 emptyDir 크기나 임시 저장 공간입니다. 앱이 스스로 SIGKILL 을 보낸 경우도 137 이라, 쫓겨난 기록이 없으면 앱 로그로 넘어갑니다.')

b.fill('권한을 오브젝트 이름 하나로 좁히기', 'Role 규칙이 ConfigMap 중 `app-config` 하나만 읽게 하려 합니다. 규칙에서 대상 오브젝트의 이름을 좁히는 필드의 이름을 채우세요.', '`apiGroups`, `resources`, `verbs` 와 나란히 쓰는 필드입니다.',
       'rules:\n- apiGroups: [""]\n  resources: ["configmaps"]\n  {0}: ["app-config"]\n  verbs: ["get"]', ['resourceNames', 'resourceFilter', 'objectNames', 'resourceLabels'], [0],
       '`resourceNames` 에 이름을 적으면 그 이름의 오브젝트에만 규칙이 적용됩니다. 이름을 적은 규칙으로는 다른 ConfigMap(예: `other-config`)을 읽으려 하면 Forbidden 이 납니다. `resourceFilter`, `objectNames`, `resourceLabels` 는 규칙에 없는 필드입니다.')

b.order('묶음 매니페스트가 일부만 적용됐을 때',
        '학습 계정으로 여러 오브젝트가 든 설치 묶음을 적용했더니 일부가 거부됐습니다. 묶음을 적용한 뒤 처리하는 순서입니다. Pod 가 잘 도는지 확인하기 전에, 무엇이 거부됐는지 먼저 정리해 둡니다. 관리자에게 넘기는 파일은 올라간 것을 확인한 다음에 만듭니다. 권한을 시험하는 것은 관리자가 적용한 뒤에야 할 수 있습니다.',
        '각 단계가 앞 단계에서 얻은 정보를 쓰는지 따져 보세요.',
        ['관리자가 권한 오브젝트를 적용한 뒤 can-i 로 앱 계정의 권한을 시험한다', '묶음 매니페스트를 apply 한다', '거부된 오브젝트를 모아 관리자에게 넘길 파일을 만든다', '오류 메시지에서 거부된 오브젝트의 종류와 이름을 읽는다', '올라간 오브젝트와 Pod 가 정상인지 get 으로 확인한다'], [1, 3, 4, 2, 0],
        '먼저 apply 로 되는 것은 올립니다(한 오브젝트가 거부돼도 나머지는 계속 적용됩니다). 그 오류 메시지에서 거부된 종류와 이름을 읽어 정리하고, 올라간 것이 정상인지 확인한 뒤, 거부된 것만 파일로 모아 관리자에게 넘깁니다. 관리자가 적용하고 나서야 앱 계정으로 can-i 를 시험해 권한이 이어졌는지 봅니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import plain
plain(b, {
    5: '''# 거부된 것마다 Forbidden 오류가 나온다. Role, RoleBinding, ClusterRole, ClusterRoleBinding 네 개다
kubectl apply -f /tmp/app.yaml -n $NS

# 나머지는 적용됐는지 본다
kubectl get serviceaccount,configmap,deployment -n $NS -l lab=s805

# 사본에서 이미 적용된 ServiceAccount, ConfigMap, Deployment 문서를 지우고 저장한다 (--- 부터 다음 --- 앞까지가 문서 하나다. vi 에서는 dd 가 한 줄 지우기)
cp /tmp/app.yaml /tmp/for-admin.yaml
vi /tmp/for-admin.yaml

# 네 개만 남았고 문법이 맞는지 확인한다
kubectl create --dry-run=client -f /tmp/for-admin.yaml -o name
kubectl rollout status deployment/reporter -n $NS --timeout=120s

# kubectl apply 는 한 오브젝트가 거부돼도 나머지를 계속 적용하고, 마지막에 오류를 모아 보여 준다. 권한 오브젝트는 관리자가 적용한다''',
})

if __name__ == '__main__':
    preview(b)
