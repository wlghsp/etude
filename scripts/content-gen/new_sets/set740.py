import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 740: Pod 수명주기·보안·네트워크 정책 손연습 5 (단원 61 채우기).
# 겹침 점검(DB 의 k8s 터미널·선택형·채우기·순서 제목 전체 + 형제 파일 set64x~set73x 의 과제·퀴즈 제목, 단원 61 짝 세트 497·646·670·701·720·735 는 본문까지 읽음):
#  - 25/481/646/670/701/720: NetworkPolicy 는 만들기·읽기·스펙 채점이었다(deny-all, 라벨 허용, ipBlock, egress+DNS, endPort, 포트 이름, policyTypes, 라벨 오타·포트 불일치).
#    → 여기서는 "정책이 실제로 어떤 접속을 막는가"를 Pod 안에서 직접 접속해 보는 방식(행동)으로 채점하는 새 각도만 쓴다.
#      (로컬 k3d 의 k3s 내장 정책 컨트롤러가 정책을 집행하는 것을 확인했다: deny 정책 뒤 접속이 거부됨. 운영 클러스터도 같은 k3d/k3s 다.)
#  - 632(restricted 를 만족하는 Pod 스펙)·701(sysctl 거부): seccomp 의 Unconfined 거부와 "실제 프로세스 상태(/proc/1/status)"는 없었다.
#  - 701:1(보조 그룹으로 읽는 파일)·646:3(fsGroup 으로 쓰기)·489:7(Secret defaultMode): "Secret 볼륨의 파일 주인은 root 라 비루트가 못 읽는다 → fsGroup + 그룹 읽기 모드" 조합은 없었다.
#  - 375:7·294(Init 에서 멈춘 Pod 원인 읽기)·735:4(init 으로 설정 완성): 의존하는 서비스가 생길 때까지 기다리는 init 을 "서비스를 만들어" 푸는 과제는 없었다.
#  - 666:1(문제 Pod 를 Deployment 에서 빼기)·670:5(서비스에서만 빼기): 라벨 하나로 서비스에서 빼면서 정책으로 들어오고 나가는 접속까지 막는 격리는 없었다.
#  - 646:6·670:6(egress 기본 거부 + DNS 허용): API 서버(컨트롤 플레인 주소)로 나가는 길을 여는 과제와 ClusterIP 가 정책에 안 보이는 현상은 없었다.
# 차이 정리: 740:3 은 Secret 볼륨 파일이 root 소유(0400)라 701:1 의 supplementalGroups 로는 풀리지 않고(파일 그룹이 바뀌지 않음), fsGroup 이 파일 그룹을 정하고 그룹 읽기 비트를 더하는 것을 다룬다.
#   646:3 은 fsGroup 으로 "쓰기", 489:7 은 defaultMode 로 "소유자만 읽게" 였다. 740:2 는 632:7 의 restricted 스펙 작성과 달리 baseline 이 거부하는 Unconfined 를 고치고 /proc 로 실제 프로세스 상태를 확인한다.
# 새 각도:
#  1 Init:2/3 에서 멈춘 Pod: 로그로 기다리는 서비스 이름을 알아내 서비스를 만들면 Pod 는 그대로 풀린다(DNS 부정 캐시 때문에 최대 30초 기다림)
#  2 baseline 이 거부하는 seccomp Unconfined 를 고쳐 올리고, 프로세스의 Seccomp·NoNewPrivs 값을 /proc 으로 확인
#  3 Secret 파일(root 소유, 0400)을 비루트 앱이 못 읽는다 → 비루트·"다른 사용자 읽기 금지"를 지키며 fsGroup 으로 풀기
#  4 수상한 Pod 하나를 지우지 않고 라벨로 격리(서비스에서 빠짐 + 들어오고 나가는 접속 차단), 나머지는 영향 없음(실제 접속으로 채점)
#  5 같은 Pod 의 포트마다 허용 대상이 다르다: 규칙 하나에 from·ports 를 몰아 쓰면 곱집합이 된다(실제 접속 6가지로 채점)
#  6 egress 정책을 건 Pod 가 API 서버에 못 붙는다: ClusterIP 가 아니라 노드(컨트롤 플레인) 주소:6443 을 열어야 한다
# 퀴즈: kubelet 의 프로브와 정책, Completed Pod 와 pods 쿼터(두 사실 모두 k3d 에서 확인), seccomp type, 격리 조사 순서.
# 샌드박스: 학습자는 edit 역할, PodSecurity baseline, 쿼터(pods 12 …)와 LimitRange etude-limits. 이미지는 busybox·nginx(curl 포함)만 쓴다. 모든 Pod 는 terminationGracePeriodSeconds 1.
# 정책 집행에는 몇 초가 걸릴 수 있어 막힘/열림 확인은 최대 3번 다시 시도한다. 접속 확인은 15초 제한 안에 끝나게 -T 2 를 쓴다.
# 학습자 셸의 기본 네임스페이스는 세션 네임스페이스($NS)다. 체크는 -n "$NS" 를 붙여 확실히 본다.

K = 'kubectl -n "$NS"'
CLEAN = ("rm -rf /tmp/*.txt /tmp/*.yaml /tmp/.t740*; "
         + K + " delete networkpolicy,service,deployment,secret --all --ignore-not-found --wait=false >/dev/null 2>&1; "
         "for i in $(seq 1 40); do " + K + " delete pod --all --grace-period=1 --wait=false >/dev/null 2>&1; "
         "[ -z \"$(" + K + " get pod -o name 2>/dev/null)\" ] && break; sleep 1; done")
S0 = CLEAN + "\ntrue"

PODJ = lambda pod, path: K + f" get pod {pod} -o jsonpath='{{{path}}}' 2>/dev/null"
READY_ALL = K + " wait --for=condition=Ready pod --all --timeout=90s >/dev/null 2>&1"

# 접속 확인 함수: W 한 번 접속, O 열릴 때까지(최대 3번), B 막힐 때까지(최대 3번)
FUNCS = ('W() { kubectl exec -n "$NS" "$1" -- wget -q -T 2 -O /dev/null "http://$2:$3/" >/dev/null 2>&1; }; '
         'O() { for i in 1 2 3; do W "$@" && return 0; sleep 1; done; return 1; }; '
         'B() { for i in 1 2 3; do W "$@" || return 0; sleep 1; done; return 1; }; '
         'P() { for i in 1 2; do W "$@" && return 0; sleep 1; done; return 1; }; ')
IP = lambda pod: '"$(' + PODJ(pod, '.status.podIP') + ')"'

# ---------------------------------------------------------------- 1. 기다리는 init
REPORT_YAML = """cat > /tmp/.t740report.yaml <<'EOF'
apiVersion: v1
kind: Pod
metadata:
  name: report
  labels:
    app: report
spec:
  terminationGracePeriodSeconds: 1
  initContainers:
  - name: prep
    image: busybox
    command: ["sh", "-c", "echo prepared"]
  - name: wait-db
    image: busybox
    env:
    - name: NS
      valueFrom:
        fieldRef:
          fieldPath: metadata.namespace
    command: ["sh", "-c", "until nslookup db.$NS.svc.cluster.local >/dev/null 2>&1; do echo waiting for db.$NS.svc; sleep 2; done"]
  - name: wait-upstream
    image: busybox
    env:
    - name: NS
      valueFrom:
        fieldRef:
          fieldPath: metadata.namespace
    command: ["sh", "-c", "until nslookup WANT.$NS.svc.cluster.local >/dev/null 2>&1; do echo waiting for WANT.$NS.svc; sleep 2; done"]
  containers:
  - name: app
    image: busybox
    command: ["sh", "-c", "echo report started; sleep 3600"]
EOF
"""
S1 = (CLEAN + "\n" + REPORT_YAML +
      "case $(( $(date +%s) % 4 )) in 0) W=cache;; 1) W=queue;; 2) W=search;; *) W=mailer;; esac\n"
      "echo $W > /tmp/.t740want\n"
      + K + " create service clusterip db --tcp=5432:5432 >/dev/null 2>&1\n"
      "sed \"s/WANT/$W/g\" /tmp/.t740report.yaml | " + K + " apply -f - >/dev/null 2>&1\n"
      "for i in $(seq 1 60); do [ -n \"$(" + PODJ('report', '.status.initContainerStatuses[2].state.running.startedAt') + ")\" ] && break; sleep 1; done\n"
      + PODJ('report', '.metadata.uid') + " > /tmp/.t740uid\ntrue")

# ---------------------------------------------------------------- 2. seccomp
AGENT_YAML = """cat > /tmp/agent.yaml <<'EOF'
apiVersion: v1
kind: Pod
metadata:
  name: agent
  labels:
    app: agent
spec:
  terminationGracePeriodSeconds: 1
  securityContext:
    seccompProfile:
      type: Unconfined   # 디버깅하려고 껐던 설정
  containers:
  - name: agent
    image: busybox
    command: ["sh", "-c", "sleep 3600"]
EOF
"""
S2 = CLEAN + "\n" + AGENT_YAML + "true"
AGENT_POD = K + ' get pod -l app=agent -o jsonpath=\'{.items[?(@.status.phase=="Running")].metadata.name}\' 2>/dev/null | awk \'{print $1}\''
AGENT_STATUS = lambda key: ('p="$(' + AGENT_POD + ')"; [ -n "$p" ] && [ "$(kubectl exec -n "$NS" "$p" -- grep "^' + key + ':" /proc/1/status 2>/dev/null | awk \'{print $2}\')" = ')

# ---------------------------------------------------------------- 3. Secret 파일 권한
BILLING_YAML = """cat > /tmp/billing.yaml <<'EOF'
apiVersion: v1
kind: Pod
metadata:
  name: billing
  labels:
    app: billing
spec:
  terminationGracePeriodSeconds: 1
  securityContext:
    runAsUser: 1000
    runAsGroup: 1000
    runAsNonRoot: true
  containers:
  - name: app
    image: busybox
    command: ["sh", "-c", "cat /etc/creds/password && echo && sleep 3600"]
    volumeMounts:
    - name: creds
      mountPath: /etc/creds
      readOnly: true
  volumes:
  - name: creds
    secret:
      secretName: db-pass
      defaultMode: 0400
EOF
"""
S3 = (CLEAN + "\n" + BILLING_YAML
      + K + " create secret generic db-pass --from-literal=password=pw-$(date +%s%N) >/dev/null 2>&1\n"
      + K + " apply -f /tmp/billing.yaml >/dev/null 2>&1\n"
      "for i in $(seq 1 40); do [ \"$(" + PODJ('billing', '.status.containerStatuses[0].restartCount') + ")\" -ge 1 ] 2>/dev/null && break; "
      "[ \"$(" + PODJ('billing', '.status.phase') + ")\" = Failed ] && break; sleep 1; done\ntrue")
BILL_POD = K + ' get pod -l app=billing -o jsonpath=\'{.items[?(@.status.phase=="Running")].metadata.name}\' 2>/dev/null | awk \'{print $1}\''
SECRET_VAL = K + ' get secret db-pass -o jsonpath=\'{.data.password}\' 2>/dev/null | base64 -d'

# ---------------------------------------------------------------- 4. 라벨로 격리
CARTS = """cat > /tmp/.t740base.yaml <<'EOF'
apiVersion: v1
kind: Pod
metadata:
  name: db
  labels:
    app: db
spec:
  terminationGracePeriodSeconds: 1
  containers:
  - name: db
    image: nginx
EOF
sus=$(( $(date +%s) % 3 ))
i=0
for n in a b c; do
  msg='heartbeat ok'
  if [ $i = $sus ]; then msg='ALERT unknown outbound connection to 203.0.113.9:4444'; echo cart-$n > /tmp/.t740sus; fi
  cat >> /tmp/.t740base.yaml <<EOF2
---
apiVersion: v1
kind: Pod
metadata:
  name: cart-$n
  labels:
    app: cart
spec:
  terminationGracePeriodSeconds: 1
  containers:
  - name: cart
    image: busybox
    command: ["sh", "-c", "echo '$msg'; mkdir -p /www; echo ok > /www/index.html; exec httpd -f -p 8080 -h /www"]
EOF2
  i=$((i+1))
done
"""
S4 = (CLEAN + "\n" + CARTS
      + K + " apply -f /tmp/.t740base.yaml >/dev/null 2>&1\n"
      + K + " create service clusterip cart --tcp=80:8080 >/dev/null 2>&1\n"
      + READY_ALL + "\n"
      + K + ' get pod "$(cat /tmp/.t740sus)" -o jsonpath=\'{.metadata.uid}\' > /tmp/.t740uid\ntrue')
SUS = 'SUS=$(cat /tmp/.t740sus 2>/dev/null); '
HEALTHY = 'H=""; for n in cart-a cart-b cart-c; do [ "$n" != "$SUS" ] && H="$H $n"; done; set -- $H; H1=$1; H2=$2; '
SUSIP = 'SIP="$(' + K + ' get pod "$SUS" -o jsonpath=\'{.status.podIP}\' 2>/dev/null)"; DBIP="$(' + K + ' get pod db -o jsonpath=\'{.status.podIP}\' 2>/dev/null)"; '

# ---------------------------------------------------------------- 5. 포트마다 다른 허용
def pod_yaml(name, app, cmd):
    return f"""---
apiVersion: v1
kind: Pod
metadata:
  name: {name}
  labels:
    app: {app}
spec:
  terminationGracePeriodSeconds: 1
  containers:
  - name: c
    image: busybox
    command: ["sh", "-c", "{cmd}"]
"""

MATRIX_YAML = ("cat > /tmp/.t740m.yaml <<'EOF'\n"
               + pod_yaml('backend', 'backend', 'mkdir -p /www; echo ok > /www/index.html; httpd -p 8080 -h /www; exec httpd -f -p 9100 -h /www')[4:]
               + pod_yaml('shop', 'shop', 'sleep 3600') + pod_yaml('prom', 'prom', 'sleep 3600') + pod_yaml('guest', 'guest', 'sleep 3600')
               + """---
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: default-deny
spec:
  podSelector:
    matchLabels:
      app: backend
  policyTypes:
  - Ingress
EOF
""")
S5 = CLEAN + "\n" + MATRIX_YAML + K + " apply -f /tmp/.t740m.yaml >/dev/null 2>&1\n" + READY_ALL + "\ntrue"
BIP = 'BIP=' + IP('backend') + '; '

# ---------------------------------------------------------------- 6. API 서버로 나가는 길
EGRESS_YAML = """cat > /tmp/.t740e.yaml <<'EOF'
apiVersion: v1
kind: Pod
metadata:
  name: agent
  labels:
    app: agent
spec:
  terminationGracePeriodSeconds: 1
  containers:
  - name: agent
    image: nginx
---
apiVersion: v1
kind: Pod
metadata:
  name: other
  labels:
    app: other
spec:
  terminationGracePeriodSeconds: 1
  containers:
  - name: other
    image: nginx
---
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: agent-egress
spec:
  podSelector:
    matchLabels:
      app: agent
  policyTypes:
  - Egress
  egress:
  - to:
    - namespaceSelector:
        matchLabels:
          kubernetes.io/metadata.name: kube-system
      podSelector:
        matchLabels:
          k8s-app: kube-dns
    ports:
    - protocol: UDP
      port: 53
    - protocol: TCP
      port: 53
EOF
"""
S6 = CLEAN + "\n" + EGRESS_YAML + K + " apply -f /tmp/.t740e.yaml >/dev/null 2>&1\n" + READY_ALL + "\ntrue"
API = ('A() { kubectl exec -n "$NS" agent -- curl -sk -m 3 -o /dev/null -w "%{http_code}" https://kubernetes.default.svc/version 2>/dev/null; }; ')

b = SetBuilder(740, 'Pod 수명주기·보안·네트워크 정책 손연습 5: 기다리는 Init, 시스템 호출 필터, 비루트와 Secret 파일, 라벨로 격리, 포트별 허용, API 서버 egress',
               '앞 손연습 세트에서 하지 않은 것들을 이어 갑니다. 서비스가 생기길 기다리며 Init 에 멈춘 Pod 풀기, baseline 이 거부하는 seccomp 설정을 고치고 실제 프로세스 상태로 확인하기, 비루트 앱이 root 소유 Secret 파일을 읽게 하기, 수상한 Pod 를 지우지 않고 라벨로 격리하기, 같은 Pod 의 포트마다 허용 대상 다르게 하기, egress 정책 때문에 API 서버에 못 붙는 Pod 고치기를 직접 접속해 보며 해 봅니다.',
               'k8s', 'k8s', 61, 90, '🔒',
               [{"title": "Init 컨테이너", "url": "https://kubernetes.io/docs/concepts/workloads/pods/init-containers/"}, {"title": "Pod 와 컨테이너의 보안 컨텍스트", "url": "https://kubernetes.io/docs/tasks/configure-pod-container/security-context/"}, {"title": "네트워크 정책", "url": "https://kubernetes.io/docs/concepts/services-networking/network-policies/"}, {"title": "Pod 보안 표준", "url": "https://kubernetes.io/docs/concepts/security/pod-security-standards/"}], 740)

# 1
b.nt('필요한 서비스가 생길 때까지 Init 에서 기다리는 Pod',
     'Pod `report` 는 앱을 시작하기 전에 init 컨테이너 둘이 "필요한 서비스가 생겼는지" 확인하며 기다립니다. 지금 `Init:2/3` 에서 멈춰 있습니다.\n\n**Pod 를 지우거나 다시 만들지 않고** 기다리는 서비스를 찾아 만들어 주어서 `report` 가 Running 이 되게 하세요. (서비스는 포트 하나짜리면 충분합니다.) 서비스를 만든 뒤 Pod 가 알아채기까지 DNS 캐시 때문에 30초쯤 걸릴 수 있으니 `kubectl wait` 로 Ready 가 될 때까지 기다린 다음 채점하세요.',
     'Pod 의 상태와 어느 init 컨테이너가 돌고 있는지는 describe 로, 그 컨테이너가 무엇을 기다리는지는 그 컨테이너의 로그에서 볼 수 있습니다.',
     "kubectl get pod report\nkubectl logs report -c wait-upstream | tail -1\nW=$(kubectl logs report -c wait-upstream | tail -1 | awk '{print $3}' | cut -d. -f1)\nkubectl create service clusterip \"$W\" --tcp=80:80\nkubectl wait --for=condition=Ready pod/report --timeout=90s\nkubectl get pod report\n\n# init 컨테이너는 차례로 하나씩 끝나야 다음으로 간다. 세 개 중 둘이 끝나 Init:2/3, 마지막 init 이 서비스 이름이 풀릴 때까지 반복한다. 서비스가 생기면 Pod 를 건드리지 않아도 알아서 진행된다",
     S1, [chk('Pod 가 기다리던 서비스가 만들어졌다', '[ -n "$(' + K + ' get service "$(cat /tmp/.t740want)" -o name 2>/dev/null)" ]'),
          chk('Pod 가 Init 을 마치고 Running 이다', 'for i in 1 2 3 4 5 6; do [ "$(' + PODJ('report', '.status.phase') + ')" = Running ] && [ "$(' + PODJ('report', '.status.conditions[?(@.type=="Ready")].status') + ')" = True ] && exit 0; sleep 1; done; exit 1'),
          chk('Pod 를 다시 만들지 않고 풀었다', '[ -s /tmp/.t740uid ] && [ "$(' + PODJ('report', '.metadata.uid') + ')" = "$(cat /tmp/.t740uid)" ]'),
          chk('처음부터 있던 서비스는 그대로다', '[ -n "$(' + K + ' get service db -o name 2>/dev/null)" ]')])
# 2
b.nt('거부된 seccomp 설정을 고쳐 올리고 프로세스에서 확인하기',
     '개발팀이 쓰던 `/tmp/agent.yaml`(Pod `agent`)을 클러스터에 올려야 합니다. 보안 점검 기준은 둘입니다.\n\n- 컨테이너 프로세스에 시스템 호출 필터가 걸려 있어야 한다\n- 프로세스가 실행 중에 권한을 더 얻을 수 없어야 한다\n\n파일을 그대로 올리면 어떻게 되는지 보고, 두 기준을 모두 만족하도록 고쳐 올려 Running 까지 만드세요. 채점은 컨테이너 안에서 PID 1 의 상태 파일 `/proc/1/status` 를 직접 읽습니다.',
     '거부 메시지는 어느 필드가 문제인지 알려 줍니다. 두 기준에 해당하는 필드는 `kubectl explain pod.spec.securityContext` 와 `kubectl explain pod.spec.containers.securityContext` 에서 찾아 보세요. 상태 파일에는 Seccomp, NoNewPrivs 로 시작하는 줄이 있습니다.',
     "kubectl apply -f /tmp/agent.yaml        # Forbidden: seccompProfile ... Unconfined\ncat > /tmp/agent.yaml <<'EOF'\napiVersion: v1\nkind: Pod\nmetadata:\n  name: agent\n  labels:\n    app: agent\nspec:\n  terminationGracePeriodSeconds: 1\n  securityContext:\n    seccompProfile:\n      type: RuntimeDefault\n  containers:\n  - name: agent\n    image: busybox\n    command: [\"sh\", \"-c\", \"sleep 3600\"]\n    securityContext:\n      allowPrivilegeEscalation: false\nEOF\nkubectl apply -f /tmp/agent.yaml\nkubectl wait --for=condition=Ready pod/agent --timeout=60s\nkubectl exec agent -- grep -E '^(Seccomp|NoNewPrivs):' /proc/1/status\n\n# Seccomp: 2 는 필터 모드, NoNewPrivs: 1 은 권한 상승 차단이다. 필터를 끈 Unconfined 는 baseline 이 거부한다. 필드를 지우기만 하면 Seccomp: 0 이라 기준을 못 채운다",
     S2, [chk('Pod 가 Running 이다', 'for i in 1 2 3 4 5 6; do [ -n "$(' + AGENT_POD + ')" ] && exit 0; sleep 1; done; exit 1'),
          chk('프로세스에 시스템 호출 필터가 걸려 있다', AGENT_STATUS('Seccomp') + '2 ]'),
          chk('프로세스가 실행 중 권한을 더 얻지 못한다', AGENT_STATUS('NoNewPrivs') + '1 ]')])
# 3
b.nt('비루트 앱이 읽지 못하는 Secret 파일',
     'Pod `billing` 은 비루트(uid 1000)로 실행되고, Secret `db-pass` 를 `/etc/creds/password` 로 읽다가 `Permission denied` 로 계속 죽습니다. 원본 파일은 `/tmp/billing.yaml` 입니다.\n\n다음을 모두 지키면서 Pod 가 Running 이 되게 고치세요.\n\n- 컨테이너는 계속 비루트로 실행한다\n- 파일은 소유 그룹 밖의 다른 사용자는 읽을 수 없게 둔다\n- 마운트 경로(`/etc/creds`)는 그대로 둔다\n\nPod 의 보안 설정은 실행 중에 바꿀 수 없으니 지우고 다시 만드는 방법을 쓰세요.',
     '오류는 `kubectl logs` 에 있습니다. Secret 볼륨 안 파일의 주인과 그룹, 그리고 그 파일에 접근하는 프로세스가 속한 그룹은 Pod 의 보안 설정으로 정해집니다. `kubectl explain pod.spec.securityContext` 에서 볼륨 파일의 그룹과 관련된 필드를 찾아 보세요.',
     "kubectl logs billing\nsed -i 's/runAsNonRoot: true/runAsNonRoot: true\\n    fsGroup: 1000/' /tmp/billing.yaml\nkubectl replace --force -f /tmp/billing.yaml\nkubectl wait --for=condition=Ready pod/billing --timeout=60s\nkubectl exec billing -- ls -lnL /etc/creds/password\n\n# Secret 볼륨의 파일은 root 소유다. fsGroup 을 주면 파일의 그룹이 그 값이 되고 그룹 읽기 권한이 더해져(0400 이 0440 으로 보인다) 그룹에 속한 비루트 프로세스가 읽는다. 0444 로 모두에게 여는 것은 요구에 어긋난다",
     S3, [chk('Pod 가 Running 이다', 'for i in 1 2 3 4 5 6 7 8; do [ -n "$(' + BILL_POD + ')" ] && exit 0; sleep 1; done; exit 1'),
          chk('컨테이너가 비루트로 돈다', 'p="$(' + BILL_POD + ')"; u="$(kubectl exec -n "$NS" "$p" -- id -u 2>/dev/null)"; [ -n "$u" ] && [ "$u" != 0 ]'),
          chk('앱이 Secret 파일의 내용을 읽을 수 있다', 'p="$(' + BILL_POD + ')"; [ -n "$p" ] && [ "$(kubectl exec -n "$NS" "$p" -- cat /etc/creds/password 2>/dev/null)" = "$(' + SECRET_VAL + ')" ] && [ -n "$(' + SECRET_VAL + ')" ]'),
          chk('파일은 소유 그룹 밖의 다른 사용자가 읽을 수 없다', 'p="$(' + BILL_POD + ')"; m="$(kubectl exec -n "$NS" "$p" -- stat -Lc %a /etc/creds/password 2>/dev/null)"; case "$m" in ""|*[!0-9]*) exit 1;; *0) exit 0;; *) exit 1;; esac')])
# 4
b.nt('수상한 Pod 를 지우지 않고 격리하기',
     'Pod `cart-a`, `cart-b`, `cart-c` 는 서비스 `cart` 로 손님을 받습니다. 그중 하나의 로그에 알 수 없는 곳으로 나가는 접속을 알리는 경고가 찍혔습니다. 조사를 위해 **Pod 를 지우지 말고** 격리하세요.\n\n- 그 Pod 는 서비스 `cart` 의 대상에서 빠진다\n- 그 Pod 로 들어오는 접속과 그 Pod 에서 나가는 접속이 모두 막힌다\n- 나머지 두 Pod 는 아무 영향이 없다(Pod `db` 에 계속 접속할 수 있다)\n\n채점은 Pod 안에서 실제로 접속해 봅니다.',
     '서비스가 Pod 를 고르는 기준과, 정책이 Pod 를 고르는 기준은 둘 다 라벨입니다. 먼저 어느 Pod 인지 로그로 찾으세요. 격리 대상이 한 곳뿐이라는 점에 맞는 선택자를 쓰세요.',
     "for p in cart-a cart-b cart-c; do echo \"$p: $(kubectl logs $p | head -1)\"; done\nSUS=$(for p in cart-a cart-b cart-c; do kubectl logs $p | grep -q ALERT && echo $p; done)\ncat <<'EOF' | kubectl apply -f -\napiVersion: networking.k8s.io/v1\nkind: NetworkPolicy\nmetadata:\n  name: quarantine\nspec:\n  podSelector:\n    matchLabels:\n      quarantine: \"true\"\n  policyTypes:\n  - Ingress\n  - Egress\nEOF\nkubectl label pod \"$SUS\" quarantine=true app=cart-isolated --overwrite\nkubectl get pod --show-labels\nkubectl get endpointslice -l kubernetes.io/service-name=cart\n\n# 허용 규칙이 없는 정책은 들어오고 나가는 길을 모두 막는다. app 라벨을 바꾸면 서비스가 그 Pod 를 더는 고르지 않는다. Pod 는 살아 있어 로그와 프로세스를 그대로 조사할 수 있다",
     S4, [chk('수상한 Pod 가 지워지지 않고 그대로 실행 중이다', SUS + '[ -s /tmp/.t740uid ] && [ "$(' + K + ' get pod "$SUS" -o jsonpath=\'{.metadata.uid}\' 2>/dev/null)" = "$(cat /tmp/.t740uid)" ] && [ "$(' + K + ' get pod "$SUS" -o jsonpath=\'{.status.phase}\' 2>/dev/null)" = Running ]'),
          chk('수상한 Pod 가 서비스 cart 의 대상에서 빠졌다', SUS + SUSIP + 'ips="$(' + K + ' get endpointslice -l kubernetes.io/service-name=cart -o jsonpath=\'{.items[*].endpoints[*].addresses[*]}\' 2>/dev/null)"; [ -n "$SIP" ] && [ -n "$ips" ] && ! echo " $ips " | grep -q " $SIP "'),
          chk('수상한 Pod 에서 나가는 접속이 막혔다', FUNCS + SUS + SUSIP + '[ -n "$DBIP" ] && B "$SUS" "$DBIP" 80'),
          chk('다른 Pod 에서 수상한 Pod 로 들어오는 접속이 막혔다', FUNCS + SUS + HEALTHY + SUSIP + '[ -n "$SIP" ] && B "$H1" "$SIP" 8080'),
          chk('나머지 두 Pod 는 영향 없이 db 에 접속한다', FUNCS + SUS + HEALTHY + SUSIP + '[ -n "$DBIP" ] && P "$H1" "$DBIP" 80 && P "$H2" "$DBIP" 80')])
# 5
b.nt('같은 Pod 의 포트마다 허용 대상 다르게 열기',
     'Pod `backend` 는 앱 포트 8080 과 지표 포트 9100 을 함께 엽니다. 들어오는 접속을 모두 막는 정책 `default-deny` 가 걸려 있습니다. 이 정책은 그대로 두고 허용 정책을 더해, 다음 길만 열리게 하세요.\n\n- `shop` Pod 는 8080 에만 접속한다\n- `prom` Pod 는 9100 에만 접속한다\n- `guest` Pod 는 어느 포트도 접속하지 못한다\n\n채점은 Pod 안에서 6가지 접속을 실제로 해 봅니다.',
     '만든 정책을 실제 접속으로 시험해 보고, 막혀야 할 길이 열려 있다면 규칙을 어떻게 묶었는지 되짚어 보세요.',
     "cat > /tmp/allow.yaml <<'EOF'\napiVersion: networking.k8s.io/v1\nkind: NetworkPolicy\nmetadata:\n  name: allow-by-port\nspec:\n  podSelector:\n    matchLabels:\n      app: backend\n  policyTypes:\n  - Ingress\n  ingress:\n  - from:\n    - podSelector:\n        matchLabels:\n          app: shop\n    ports:\n    - port: 8080\n  - from:\n    - podSelector:\n        matchLabels:\n          app: prom\n    ports:\n    - port: 9100\nEOF\nkubectl apply -f /tmp/allow.yaml\nIP=$(kubectl get pod backend -o jsonpath='{.status.podIP}')\nkubectl exec shop -- wget -q -T 2 -O- http://$IP:8080/\nkubectl exec shop -- wget -q -T 2 -O- http://$IP:9100/ || echo blocked\n\n# 규칙은 서로 더해지지만(합집합) 한 규칙 안의 from × ports 는 모든 조합이 열린다. shop 과 prom 을 한 규칙에, 8080 과 9100 을 한 규칙에 몰아 쓰면 shop 이 9100 에도 닿는다",
     S5, [chk('열려야 할 두 길(shop→앱 포트, prom→지표 포트)이 열렸다', FUNCS + BIP + '[ -n "$BIP" ] && O shop "$BIP" 8080 && O prom "$BIP" 9100'),
          chk('서로 상대의 포트는 막혀 있다', FUNCS + BIP + '[ -n "$BIP" ] && B shop "$BIP" 9100 && B prom "$BIP" 8080'),
          chk('guest 는 어느 포트도 접속하지 못한다', FUNCS + BIP + '[ -n "$BIP" ] && B guest "$BIP" 8080 && B guest "$BIP" 9100')])
# 6
b.nt('egress 정책 때문에 API 서버에 못 붙는 Pod',
     'Pod `agent` 는 클러스터 API 서버(`https://kubernetes.default.svc`)에 접속해야 하는데, 나가는 접속을 제한하는 정책 `agent-egress` 가 걸린 뒤로 연결이 안 됩니다. 이름 조회는 되는데 응답이 없습니다.\n\n`kubectl exec agent -- curl -sk -m 3 https://kubernetes.default.svc/version` 에서 HTTP 응답이 오게(인증 오류 401 도 응답입니다) 고치세요. 단, 같은 네임스페이스의 Pod `other` 로 가는 길을 포함해 다른 곳은 계속 막혀 있어야 하고, 이름 조회도 계속 되어야 합니다.',
     '정책이 어떤 주소를 기준으로 막고 여는지 직접 시험해 보세요. API 서버의 위치는 노드 정보와 `kubectl config view` 에서 단서를 찾을 수 있습니다.',
     "IP=$(kubectl get nodes -o jsonpath='{.items[0].status.addresses[?(@.type==\"InternalIP\")].address}')\nkubectl config view --minify -o jsonpath='{.clusters[0].cluster.server}'   # 포트 6443\ncat > /tmp/api-egress.yaml <<EOF\napiVersion: networking.k8s.io/v1\nkind: NetworkPolicy\nmetadata:\n  name: agent-api\nspec:\n  podSelector:\n    matchLabels:\n      app: agent\n  policyTypes:\n  - Egress\n  egress:\n  - to:\n    - ipBlock:\n        cidr: $IP/32\n    ports:\n    - protocol: TCP\n      port: 6443\nEOF\nkubectl apply -f /tmp/api-egress.yaml\nkubectl exec agent -- curl -sk -m 3 -o /dev/null -w '%{http_code}\\n' https://kubernetes.default.svc/version\n\n# 서비스 주소(ClusterIP)를 열어도 소용없다. 정책은 서비스 변환 뒤의 실제 목적지(노드 IP:6443)를 본다. 정책은 합집합이라 기존 정책을 고치지 않고 규칙을 더해도 된다",
     S6, [chk('API 서버에서 HTTP 응답이 온다', API + 'for i in 1 2 3; do c="$(A)"; [ -n "$c" ] && [ "$c" != 000 ] && exit 0; sleep 1; done; exit 1'),
          chk('이름 조회는 여전히 된다', 'kubectl exec -n "$NS" agent -- getent hosts kubernetes.default.svc >/dev/null 2>&1'),
          chk('다른 곳으로 나가는 길은 막혀 있다', FUNCS.replace('wget -q -T 2 -O /dev/null', 'curl -s -m 2 -o /dev/null') + 'OIP=' + IP('other') + '; [ -n "$OIP" ] && B agent "$OIP" 80')])
# 7
b.choice('모두 막는 정책을 걸었는데 프로브는?',
         '이 클러스터(k3s 내장 정책 컨트롤러)에서 한 네임스페이스의 모든 Pod 에 들어오고 나가는 접속을 **모두 막는** NetworkPolicy(허용 규칙 없음)를 걸었습니다. `httpGet` readinessProbe 로 점검하던 Pod 는 어떻게 될까요?',
         '프로브 요청을 보내는 쪽이 누구인지, 정책이 다루는 길이 어디인지 떠올려 보세요.',
         ['프로브는 kubelet 이 보내므로 막히지 않고 Ready 가 유지된다', '프로브가 막혀 실패해 Pod 가 NotReady 가 되어 서비스에서 빠진다', '프로브가 막혀 실패해 컨테이너가 재시작을 계속 반복하게 된다', '이미 실행 중인 Pod 에는 정책이 적용되지 않아 변화가 없다'], 0,
         'readinessProbe 와 livenessProbe 요청은 Pod 가 아니라 그 노드의 kubelet 이 보냅니다. NetworkPolicy 는 Pod 와 Pod 사이 트래픽을 다루므로, 이 클러스터에서는 모두 막는 정책을 걸어도 프로브는 통과해 Pod 는 Ready 로 남습니다. 반면 다른 Pod 에서 오는 접속은 막혀 서비스로는 접속이 안 되니, "Ready 인데 접속이 안 되는" 상태가 됩니다. 정책은 이미 실행 중인 Pod 에도 바로 적용됩니다. 정책 구현에 따라 노드에서 오는 트래픽의 처리가 다를 수 있으니, 다른 CNI 에서는 문서를 확인해야 합니다.')
# 8
b.choice('Completed 인 Pod 와 pods 쿼터', '네임스페이스에 `pods=12` 쿼터가 있습니다. 지금 실행 중인 Pod 1개와, 일을 마치고 `Completed` 로 남아 있는 Pod 3개가 있습니다. `kubectl describe quota` 의 pods 사용량은 어떻게 보일까요?',
         '쿼터가 세는 것이 "이름이 남아 있는 Pod" 인지 "자원을 쓰고 있는 Pod" 인지 생각해 보세요.',
         ['1 로 보인다. 끝난 Pod 는 쿼터에 세지 않는다', '4 로 보인다. 존재하는 Pod 는 모두 센다', '3 으로 보인다. 끝난 Pod 만 센다', '0 으로 보인다. 직접 만든 Pod 는 세지 않는다'], 0,
         'ResourceQuota 의 pods 는 종료 상태(Succeeded·Failed, 화면에는 Completed·Error)가 아닌 Pod 만 셉니다. 일을 마친 Pod 는 더 이상 자원을 쓰지 않기 때문입니다. 그래서 Job 이 남긴 Completed Pod 가 많아도 pods 쿼터를 막지는 않습니다. 다만 목록이 어수선해지니 `ttlSecondsAfterFinished` 등으로 치우는 것이 좋습니다.')
# 9
b.fill('규칙 하나에 출발지와 포트를 묶기', '`shop` Pod 만 8080 포트로 들어오게 하는 규칙입니다. 출발지 조건 아래, 허용할 포트 목록을 적는 필드를 채우세요.', '`from` 과 짝을 이루는 필드입니다. 출발지가 아니라 포트를 다룹니다.',
       'ingress:\n- from:\n  - podSelector:\n      matchLabels:\n        app: shop\n  {0}:\n  - port: 8080', ['ports', 'port', 'to', 'allow', 'protocols'], [0],
       '규칙 하나는 `from`(출발지)과 `ports`(포트)를 함께 가지며, 둘은 곱해져 "그 출발지들 × 그 포트들" 이 열립니다. `to` 는 egress 규칙의 목적지 필드이고 `port` 는 ports 목록 안의 항목 이름이며, `allow`·`protocols` 는 없는 필드입니다.')
# 10
b.order('수상한 Pod 를 조사하는 순서', '서비스 `cart` 의 Pod 하나에서 이상 징후가 나왔습니다. 규칙은 셋입니다. 격리는 어떤 경우에도 가장 먼저 합니다. Pod 안에 들어가 조사하기 전에 로그와 describe 를 남깁니다. 새 Pod 가 Ready 가 되기 전에는 격리한 Pod 를 지우지 않습니다. 먼저 하는 것부터 순서대로 놓으세요.', '피해를 막는 일, 증거를 지키는 일, 원인을 찾는 일, 고치는 일 사이의 선후를 생각해 보세요.',
        ['kubectl exec 로 Pod 안에 들어가 프로세스와 연결을 조사한다', '교체한 새 Pod 가 Ready 인 것을 보고 격리한 Pod 를 지운다', 'Pod 안에서 조사하기 전에 로그와 describe 결과를 파일로 남긴다', '라벨을 바꿔 Pod 를 서비스와 네트워크에서 격리한다', '원인을 고친 이미지로 새 Pod 를 띄운다'], [3, 2, 0, 4, 1],
        '격리는 피해가 번지는 것을 막는 일이라 항상 가장 먼저 합니다(저장하는 동안에도 접속은 계속되므로). 그다음 exec 로 들어가 상태를 건드리기 전에 로그와 describe 를 저장합니다. 그다음 Pod 안에서 원인을 조사하고, 원인을 고친 새 Pod 를 띄운 뒤, 새 Pod 가 Ready 인 것을 확인하고 나서야 격리한 Pod 를 지웁니다. 먼저 지우면 서비스 용량이 줄고 증거도 사라집니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    1: EX + '''kubectl get pod report

# 세 번째 init 컨테이너가 무엇을 기다리는지 로그로 본다. waiting for mailer.네임스페이스.svc 라면 서비스 mailer 가 필요하다
kubectl describe pod report | grep -A 1 'wait-'
kubectl logs report -c wait-upstream | tail -1

kubectl create service clusterip mailer --tcp=80:80
kubectl wait --for=condition=Ready pod/report --timeout=90s
kubectl get pod report

# init 컨테이너는 차례로 하나씩 끝나야 다음으로 간다. 세 개 중 둘이 끝나 Init:2/3, 마지막 init 이 서비스 이름이 풀릴 때까지 반복한다. 서비스가 생기면 Pod 를 건드리지 않아도 알아서 진행된다''',
    4: EX + '''# 로그에 ALERT 가 찍힌 Pod 를 찾는다
kubectl logs -l app=cart --prefix

# 라벨 quarantine=true 인 Pod 의 들어오고 나가는 길을 모두 막는 정책을 만든다
cat <<'EOF' | kubectl apply -f -
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: quarantine
spec:
  podSelector:
    matchLabels:
      quarantine: "true"
  policyTypes:
  - Ingress
  - Egress
EOF

# 그 Pod 에 격리 라벨을 달고, app 라벨을 바꿔 서비스 대상에서 뺀다
kubectl label pod cart-b quarantine=true app=cart-isolated --overwrite
kubectl get pod --show-labels
kubectl get endpointslice -l kubernetes.io/service-name=cart

# 허용 규칙이 없는 정책은 들어오고 나가는 길을 모두 막는다. app 라벨을 바꾸면 서비스가 그 Pod 를 더는 고르지 않는다. Pod 는 살아 있어 로그와 프로세스를 그대로 조사할 수 있다''',
})

if __name__ == '__main__':
    preview(b)
