import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 670: Pod 수명주기·보안·네트워크 정책 손연습 2 (단원 61 채우기).
# 겹침 점검(기존 k8s 터미널 퀘스트 전부 + 형제 파일 set645/647/653/654/666/667 대조):
#  - 481: capabilities drop ALL(만 설정), readOnlyRootFilesystem, runAsUser, deny-all(Ingress), 라벨 허용, jsonpath 로 설정 읽기 → 뺐다.
#  - 632: restricted 를 만족하는 Pod(drop ALL·seccomp·권한 상승 금지), 646: QoS·ipBlock·fsGroup·runAsNonRoot 실패·postStart 실패·egress+DNS·namespaceSelector AND podSelector → 뺐다.
#  - 26/492/220(선택형): terminationGracePeriodSeconds·preStop, --now, SIGTERM 유예 시간 → 설정·삭제 쪽은 뺐고, "PID 1 이 SIGTERM 을 못 받는 이유를 고치는" 쪽만 새로 썼다.
#  - 348/339/23/493: 준비 안 된 Pod 를 들어오게 고치기·exec readinessProbe 설계 → 반대 방향(멀쩡한 Pod 하나를 일부러 서비스에서 빼 두기)만 썼다.
#  - 654(컨테이너 재시작·liveness)·633(디버그)·653(EndpointSlice 게시)과도 다르다.
# 이 세트의 새 각도:
#  1 drop ALL 에 NET_BIND_SERVICE 하나만 add → 프로세스의 실제 CapEff 로 채점
#  2 비루트 Pod 는 add 해도 CapEff 가 0, CapBnd 에만 남는다(/proc/1/status 읽기)
#  3 PID 1 은 처리기를 등록한 신호만 받는다 → sleep/sh 가 SIGTERM 을 무시해 유예 시간을 다 기다리는 Pod 고치기(채점은 실제 SIGTERM 전송)
#  4 Running 인데 Ready 가 아닌 Pod 의 conditions 읽기(phase 와 Ready 는 다르다)
#  5 Pod 를 지우지 않고 서비스(EndpointSlice)에서만 빼 두기
#  6 egress 기본 거부 정책 + 별도 허용 정책(합집합)·DNS 를 kube-system 으로만
#  7 포트 범위(endPort)
# NetworkPolicy 는 로컬 CNI 에서 강제되는지 보장할 수 없어 오브젝트 스펙만 채점한다.
# 로컬 k3d 에서 확인: busybox 비루트는 ip_unprivileged_port_start=0 이라 80 포트를 그냥 열 수 있어서 "포트가 열리나"로는 채점하지 않고 CapEff 를 읽는다.
# 학습자 셸의 기본 네임스페이스는 세션 네임스페이스($NS)다. 체크는 -n "$NS" 를 붙여 확실히 본다.

CLEAN = ("rm -rf /tmp/*.txt /tmp/*.yaml; "
         "kubectl delete deployment web -n \"$NS\" --ignore-not-found --wait=true --timeout=60s >/dev/null 2>&1; "
         "kubectl delete service web -n \"$NS\" --ignore-not-found >/dev/null 2>&1; "
         "kubectl delete pod binder worker stubborn slowstart -n \"$NS\" --ignore-not-found --grace-period=1 --wait=true --timeout=60s >/dev/null 2>&1; "
         "kubectl delete pod -l probe=stubborn -n \"$NS\" --grace-period=1 --wait=false >/dev/null 2>&1; "
         "kubectl delete networkpolicy deny-egress allow-cache range-in -n \"$NS\" --ignore-not-found >/dev/null 2>&1")
S0 = CLEAN + "\ntrue"

WORKER = CLEAN + """
cat > /tmp/worker.yaml <<'EOF'
apiVersion: v1
kind: Pod
metadata:
  name: worker
spec:
  securityContext:
    runAsUser: 1000
  containers:
  - name: worker
    image: busybox
    command: ["sh", "-c", "sleep 3600"]
    securityContext:
      capabilities:
        drop: ["ALL"]
        add: ["NET_BIND_SERVICE"]
EOF
kubectl apply -n "$NS" -f /tmp/worker.yaml >/dev/null 2>&1
true"""

STUBBORN = CLEAN + """
cat > /tmp/stubborn.yaml <<'EOF'
apiVersion: v1
kind: Pod
metadata:
  name: stubborn
spec:
  terminationGracePeriodSeconds: 30
  containers:
  - name: app
    image: busybox
    command: ["sh", "-c", "sleep 3600"]
EOF
kubectl apply -n "$NS" -f /tmp/stubborn.yaml >/dev/null 2>&1
true"""

WEB = CLEAN + """
cat > /tmp/web.yaml <<'EOF'
apiVersion: apps/v1
kind: Deployment
metadata:
  name: web
spec:
  replicas: 2
  selector:
    matchLabels: {app: web}
  template:
    metadata:
      labels: {app: web}
    spec:
      containers:
      - name: web
        image: busybox
        command: ["sh", "-c", "touch /tmp/ready; sleep 3600"]
        readinessProbe:
          exec:
            command: ["test", "-f", "/tmp/ready"]
          periodSeconds: 2
          failureThreshold: 1
---
apiVersion: v1
kind: Service
metadata:
  name: web
spec:
  selector: {app: web}
  ports:
  - port: 80
    targetPort: 80
EOF
kubectl apply -n "$NS" -f /tmp/web.yaml >/dev/null 2>&1
true"""

SLOW = CLEAN + """
cat > /tmp/slowstart.yaml <<'EOF'
apiVersion: v1
kind: Pod
metadata:
  name: slowstart
spec:
  containers:
  - name: app
    image: busybox
    command: ["sh", "-c", "sleep 3600"]
    readinessProbe:
      exec:
        command: ["sh", "-c", "exit 1"]
      periodSeconds: 2
EOF
kubectl apply -n "$NS" -f /tmp/slowstart.yaml >/dev/null 2>&1
true"""

PODJ = lambda pod, path: f"kubectl get pod {pod} -n \"$NS\" -o jsonpath='{{{path}}}' 2>/dev/null"
NPJ = lambda name, path: f"kubectl get networkpolicy {name} -n \"$NS\" -o jsonpath='{{{path}}}' 2>/dev/null"
READY = lambda pod: '[ "$(' + PODJ(pod, '.status.conditions[?(@.type=="Ready")].status') + ')" = True ]'
CAPEFF = lambda pod: 'kubectl exec ' + pod + ' -n "$NS" -- grep CapEff /proc/1/status 2>/dev/null | awk \'{print $2}\''
CAPBND = lambda pod: 'kubectl exec ' + pod + ' -n "$NS" -- grep CapBnd /proc/1/status 2>/dev/null | awk \'{print $2}\''
# 서비스 web 의 EndpointSlice 를 "Pod이름 ready여부" 줄로
EPS = 'kubectl get endpointslice -n "$NS" -l kubernetes.io/service-name=web -o jsonpath=\'{range .items[*].endpoints[*]}{.targetRef.name} {.conditions.ready}{"\\n"}{end}\' 2>/dev/null'
# 정책 web 의 egress 규칙을 "podSelector앱|네임스페이스이름|포트들/프로토콜들" 줄로
ERULES = ('kubectl get networkpolicy allow-cache -n "$NS" -o jsonpath=\'{range .spec.egress[*]}{.to[*].podSelector.matchLabels.app}|'
          '{.to[*].namespaceSelector.matchLabels.kubernetes\\.io/metadata\\.name}|{.ports[*].port}/{.ports[*].protocol}{"\\n"}{end}\' 2>/dev/null')

# SIGTERM 시험: 학습자 Pod 의 이미지·명령을 그대로 복제한 시험 Pod 를 띄워 PID 1 에 SIGTERM 을 보내 본다(학습자 Pod 는 건드리지 않아 여러 번 채점해도 된다)
_SJ = lambda path: "kubectl get pod stubborn -n \"$NS\" -o jsonpath='{" + path + "}' 2>/dev/null"
_TJ = lambda path: "kubectl get pod \"$P\" -n \"$NS\" -o jsonpath='{" + path + "}' 2>/dev/null"
SIGTEST = ('P=stubborn-p$$; spec="$(kubectl get pod stubborn -n "$NS" -o jsonpath=\'{.spec.containers[0].image}{"\\n"}{.spec.containers[0].command}{"\\n"}{.spec.containers[0].args}{"\\n"}\' 2>/dev/null)"; '
           'img="$(echo "$spec" | sed -n 1p)"; cmd="$(echo "$spec" | sed -n 2p)"; args="$(echo "$spec" | sed -n 3p)"; '
           '[ -n "$cmd" ] || cmd="[]"; [ -n "$args" ] || args="[]"; '
           'printf "apiVersion: v1\\nkind: Pod\\nmetadata:\\n  name: %s\\n  labels: {probe: stubborn}\\nspec:\\n  containers:\\n  - name: app\\n    image: %s\\n    command: %s\\n    args: %s\\n" "$P" "$img" "$cmd" "$args" | kubectl apply -n "$NS" -f - >/dev/null 2>&1; '
           'kubectl wait --for=jsonpath=\'{.status.phase}\'=Running pod/"$P" -n "$NS" --timeout=5s >/dev/null 2>&1; sleep 1; '
           'kubectl exec "$P" -n "$NS" -- kill -TERM 1 >/dev/null 2>&1; ok=1; '
           'for i in 1 2 3 4; do sleep 1; t="$(' + _TJ('.status.containerStatuses[0].state.terminated.reason}{.status.containerStatuses[0].lastState.terminated.reason') + ')"; if [ -n "$t" ]; then ok=0; break; fi; done; '
           'kubectl delete pod "$P" -n "$NS" --grace-period=1 --wait=false >/dev/null 2>&1; [ $ok = 0 ]')

b = SetBuilder(670, 'Pod 수명주기·보안·네트워크 정책 손연습 2: 필요한 capability 하나만, 비루트의 실제 권한, SIGTERM 못 받는 Pod, Running 과 Ready, 서비스에서만 빼기, egress 기본 거부와 허용, 포트 범위',
               'Pod 를 안전하게 돌리고 안전하게 끝내는 일을 직접 확인합니다. drop ALL 로 모두 뺀 뒤 필요한 capability 하나만 더하고 프로세스에 실제로 켜진 권한을 읽기, 비루트 프로세스는 add 해도 권한이 켜지지 않는 것 보기, PID 1 이 SIGTERM 을 받지 못해 지울 때마다 유예 시간을 다 기다리는 Pod 고치기, Running 인데 Ready 가 아닌 Pod 의 상태 읽기, Pod 를 지우지 않고 서비스에서만 빼 두기, 나가는 접속을 기본으로 막고 필요한 곳만 여는 NetworkPolicy 두 개, 포트 범위(endPort) 허용을 해 봅니다. 실습은 `$NS` 네임스페이스에서 합니다.',
               'k8s', 'k8s', 61, 245, '🔐',
               [{"title": "Pod 와 컨테이너의 보안 컨텍스트", "url": "https://kubernetes.io/docs/tasks/configure-pod-container/security-context/"}, {"title": "Pod 의 종료", "url": "https://kubernetes.io/docs/concepts/workloads/pods/pod-lifecycle/#pod-termination"}, {"title": "Pod 상태와 conditions", "url": "https://kubernetes.io/docs/concepts/workloads/pods/pod-lifecycle/#pod-conditions"}, {"title": "NetworkPolicy", "url": "https://kubernetes.io/docs/concepts/services-networking/network-policies/"}], 6)

# 1
b.nt('필요한 권한 하나만 더하기',
     '앞에서 배운 drop ALL 에 더해 필요한 것 하나만 켜는 연습입니다. Pod `binder` 를 `$NS` 에 만드세요. 이미지 `busybox`, 명령 `sleep 3600`, 컨테이너 이름 `binder` 입니다.\n\n- **루트(사용자 0)** 로 돌되, 리눅스 capability 중 **1024 미만 포트를 열 수 있는 권한(`NET_BIND_SERVICE`) 하나만** 가진다\n- 실행 중 권한 상승(setuid 등)은 막는다\n\n설정만이 아니라 **프로세스에 실제로 켜진 권한이 그 하나뿐**이어야 합니다. 채점은 Pod 안의 `/proc/1/status` 를 읽습니다.',
     '컨테이너의 securityContext 에서 기본 권한을 전부 빼는 것과 필요한 것을 더하는 것은 서로 다른 필드입니다. 모두 뺀 뒤에 더하세요.',
     "kubectl apply -n $NS -f - <<'EOF'\napiVersion: v1\nkind: Pod\nmetadata:\n  name: binder\nspec:\n  containers:\n  - name: binder\n    image: busybox\n    command: [\"sh\", \"-c\", \"sleep 3600\"]\n    securityContext:\n      allowPrivilegeEscalation: false\n      capabilities:\n        drop: [\"ALL\"]\n        add: [\"NET_BIND_SERVICE\"]\nEOF\nkubectl wait --for=condition=ready pod/binder -n $NS --timeout=120s\nkubectl exec binder -n $NS -- grep -E 'CapEff|NoNewPrivs' /proc/1/status\n\n# CapEff 가 0000000000000400 이면 켜진 권한이 비트 10(NET_BIND_SERVICE) 하나뿐이다. drop 없이 add 만 하면 기본 권한 위에 더해져 값이 훨씬 커진다",
     S0, [chk('Pod 가 Ready 다', READY('binder')),
          chk('이미지와 명령이 그대로다', '[ "$(' + PODJ('binder', '.spec.containers[0].image') + ')" = busybox ] && [ "$(' + PODJ('binder', '.spec.containers[0].command[2]') + ')" = "sleep 3600" ]'),
          chk('루트로 돈다', '[ "$(kubectl exec binder -n "$NS" -- id -u 2>/dev/null)" = 0 ]'),
          chk('기본 권한을 모두 빼고 필요한 것만 더했다', PODJ('binder', '.spec.containers[0].securityContext.capabilities.drop[*]') + ' | grep -qw ALL && [ "$(' + PODJ('binder', '.spec.containers[0].securityContext.capabilities.add[*]') + ')" = NET_BIND_SERVICE ]'),
          chk('권한 상승을 막았다', '[ "$(' + PODJ('binder', '.spec.containers[0].securityContext.allowPrivilegeEscalation') + ')" = false ]'),
          chk('프로세스에 켜진 권한이 하나뿐이다', '[ "$(' + CAPEFF('binder') + ')" = 0000000000000400 ]')])

# 2
b.nt('add 했는데 켜지지 않는 권한',
     '`/tmp/worker.yaml` 의 Pod `worker` 는 사용자 번호 1000 으로 돌고, 컨테이너 securityContext 에 `drop: ["ALL"]` 과 `add: ["NET_BIND_SERVICE"]` 가 있습니다. (Ready 가 될 때까지 기다린 뒤 하세요)\n\n설정에는 권한이 있는데, **프로세스에 실제로 켜진 권한**은 어떤지 Pod 안에서 읽으세요. PID 1 의 `/proc/1/status` 에서 다음 두 값(16자리 16진수 그대로)을 저장합니다.\n\n- `CapEff`(지금 켜진 권한) → `/tmp/eff.txt`\n- `CapBnd`(켤 수 있는 권한의 상한) → `/tmp/bnd.txt`',
     'kubectl exec 로 PID 1 의 status 파일을 읽어 필요한 줄만 골라 값만 잘라내세요.',
     "kubectl wait --for=condition=ready pod/worker -n $NS --timeout=120s\nkubectl exec worker -n $NS -- grep Cap /proc/1/status\nkubectl exec worker -n $NS -- grep CapEff /proc/1/status | awk '{print $2}' > /tmp/eff.txt\nkubectl exec worker -n $NS -- grep CapBnd /proc/1/status | awk '{print $2}' > /tmp/bnd.txt\ncat /tmp/eff.txt /tmp/bnd.txt\n\n# CapBnd 에는 NET_BIND_SERVICE(0x400)가 남지만 CapEff 는 0 이다. 루트가 아닌 프로세스는 add 한 권한이 자동으로 켜지지 않는다. 설정만 믿지 말고 프로세스가 실제로 가진 것을 읽는다",
     WORKER, [chk('CapEff 를 저장했다', 'live="$(' + CAPEFF('worker') + ')"; [ -n "$live" ] && [ "$(tr -d "[:space:]" < /tmp/eff.txt)" = "$live" ]'),
              chk('CapBnd 를 저장했다', 'live="$(' + CAPBND('worker') + ')"; [ -n "$live" ] && [ "$(tr -d "[:space:]" < /tmp/bnd.txt)" = "$live" ]')])

# 3
b.nt('SIGTERM 을 못 받아 늦게 끝나는 Pod',
     '`/tmp/stubborn.yaml` 의 Pod `stubborn` 은 지울 때마다 종료 유예 시간(30초)을 끝까지 기다립니다. 컨테이너의 PID 1 이 SIGTERM 을 받아도 끝나지 않기 때문입니다. (PID 1 은 처리 방법을 등록한 신호만 받습니다)\n\n**SIGTERM 을 받으면 바로 끝나도록** 고쳐서 Pod `stubborn` 을 다시 만들어 Ready 로 만드세요. 이미지는 `busybox`, 그대로 오래 사는 앱(`sleep 3600` 을 돌림)입니다. 유예 시간을 줄여서 때우는 것은 고치는 것이 아닙니다.\n\n채점은 Pod 안에서 PID 1 에 SIGTERM 을 보내 컨테이너가 끝나는지 봅니다. (컨테이너는 재시작 정책에 따라 다시 뜹니다)',
     '신호를 받는 쪽이 어디인지, 그 프로세스가 신호를 어떻게 처리하도록 되어 있는지 생각해 보세요. 컨테이너 설정은 만든 뒤에 바꿀 수 없습니다.',
     "kubectl exec stubborn -n $NS -- grep SigCgt /proc/1/status\nkubectl delete pod stubborn -n $NS --grace-period=1\ncat > /tmp/stubborn.yaml <<'EOF'\napiVersion: v1\nkind: Pod\nmetadata:\n  name: stubborn\nspec:\n  terminationGracePeriodSeconds: 30\n  containers:\n  - name: app\n    image: busybox\n    command: [\"sh\", \"-c\", \"trap 'exit 0' TERM; sleep 3600 & wait\"]\nEOF\ncat /tmp/stubborn.yaml\nkubectl apply -n $NS -f /tmp/stubborn.yaml\nkubectl wait --for=condition=ready pod/stubborn -n $NS --timeout=120s\n\n# trap 으로 TERM 처리기를 등록하고, sleep 을 백그라운드로 돌려 wait 로 기다리면 신호가 오는 즉시 처리된다. 그냥 sleep 만 앞에서 돌리면 sleep 이 끝나야 trap 이 실행된다. 앱이 신호 처리를 하지 못하면 컨테이너에 init 프로세스를 넣는 방법도 있다",
     STUBBORN, [chk('Pod 가 Ready 다', READY('stubborn')),
                chk('이미지가 그대로다', '[ "$(' + PODJ('stubborn', '.spec.containers[0].image') + ')" = busybox ]'),
                chk('SIGTERM 을 받으면 컨테이너가 끝난다', SIGTEST)])

# 4
b.nt('Running 인데 Ready 가 아닌 Pod',
     'Pod `slowstart` 는 `Running` 인데 `READY` 가 `0/1` 입니다. (뜰 때까지 기다린 뒤 하세요) 두 가지를 저장하세요.\n\n- Pod 의 단계(phase) → `/tmp/phase.txt` (값만)\n- Pod 의 conditions 중 **status 가 `False` 인 것의 type 이름** → `/tmp/false.txt` (한 줄에 하나)',
     'describe 의 Conditions 표나 status.conditions 를 jsonpath 필터로 보세요. phase 는 status 바로 아래 필드입니다.',
     "kubectl wait --for=jsonpath='{.status.phase}'=Running pod/slowstart -n $NS --timeout=120s\nkubectl describe pod slowstart -n $NS | grep -A8 Conditions\nkubectl get pod slowstart -n $NS -o jsonpath='{.status.phase}' > /tmp/phase.txt\nkubectl get pod slowstart -n $NS -o jsonpath='{range .status.conditions[?(@.status==\"False\")]}{.type}{\"\\n\"}{end}' > /tmp/false.txt\ncat /tmp/phase.txt /tmp/false.txt\n\n# phase 는 Pending·Running·Succeeded·Failed 같은 큰 단계다. Running 은 컨테이너가 돌고 있다는 뜻이지 트래픽을 받을 준비가 됐다는 뜻이 아니다. 준비 여부는 Ready 와 ContainersReady 가 따로 말해 준다",
     SLOW, [chk('단계를 저장했다', '[ "$(' + PODJ('slowstart', '.status.phase') + ')" = Running ] && [ "$(tr -d "[:space:]" < /tmp/phase.txt)" = Running ]'),
            chk('False 인 conditions 의 이름을 저장했다', 'live="$(kubectl get pod slowstart -n "$NS" -o jsonpath=\'{range .status.conditions[?(@.status=="False")]}{.type}{"\\n"}{end}\' 2>/dev/null | sort)"; [ -n "$live" ] && [ "$(sed "s/[[:space:]]//g" /tmp/false.txt | grep -v "^$" | sort)" = "$live" ]')])

# 5
b.nt('Pod 를 지우지 않고 서비스에서만 빼 두기',
     '`/tmp/web.yaml` 로 Deployment `web`(Pod 2개)과 Service `web` 이 만들어져 있습니다. Pod 의 준비 여부(readiness)는 컨테이너 안의 **파일이 있는지**로 판단합니다. (`kubectl rollout status deployment/web` 로 둘 다 뜬 것을 확인한 뒤 하세요)\n\n한 Pod 를 **살려 둔 채로** 서비스의 엔드포인트에서만 빼 두고 살펴보려 합니다. Pod 하나를 골라 그렇게 만들고, 고른 Pod 의 이름을 `/tmp/drained.txt` 에 저장하세요. 다른 Pod 는 계속 서비스를 받아야 하고, Deployment 의 개수나 설정은 건드리지 않습니다. 고른 Pod 는 재시작되면 안 됩니다.',
     'describe 로 readinessProbe 가 무엇을 보는지 읽으세요. 그 조건을 한 Pod 안에서만 깨뜨리면 쿠버네티스가 그 Pod 를 준비 안 됨으로 표시하고 엔드포인트에서 뺍니다.',
     "kubectl rollout status deployment/web -n $NS --timeout=120s\nkubectl describe deployment web -n $NS | grep -i readiness\npod=$(kubectl get pod -n $NS -l app=web -o jsonpath='{.items[0].metadata.name}')\nkubectl exec $pod -n $NS -- rm /tmp/ready\necho $pod > /tmp/drained.txt\nkubectl wait --for=condition=ready=false pod/$pod -n $NS --timeout=60s\nkubectl get endpointslice -n $NS -l kubernetes.io/service-name=web -o jsonpath='{range .items[*].endpoints[*]}{.targetRef.name} {.conditions.ready}{\"\\n\"}{end}'\n\n# 파일을 다시 만들면(touch /tmp/ready) 곧 준비 상태로 돌아와 서비스를 받는다. 장애 Pod 를 지우면 새 Pod 가 떠서 증거가 사라지므로, 이렇게 빼 두고 살펴보는 방법이 있다. 라벨을 바꿔 빼는 방법도 있지만 그러면 Deployment 가 대신할 Pod 를 새로 만든다",
     WEB, [chk('고른 Pod 가 web 의 Pod 다', 'd="$(tr -d "[:space:]" < /tmp/drained.txt)"; [ -n "$d" ] && [ "$(kubectl get pod "$d" -n "$NS" -o jsonpath=\'{.metadata.labels.app}\' 2>/dev/null)" = web ]'),
           chk('그 Pod 는 살아 있지만 준비 상태가 아니다', 'd="$(tr -d "[:space:]" < /tmp/drained.txt)"; ok=1; for i in 1 2 3 4 5; do if [ -n "$d" ] && [ "$(' + PODJ('"$d"', '.status.phase') + ')" = Running ] && [ "$(' + PODJ('"$d"', '.status.conditions[?(@.type=="Ready")].status') + ')" = False ] && [ "$(' + PODJ('"$d"', '.status.containerStatuses[0].restartCount') + ')" = 0 ]; then ok=0; break; fi; sleep 1; done; [ $ok = 0 ]'),
           chk('서비스의 엔드포인트에서 빠졌다', 'd="$(tr -d "[:space:]" < /tmp/drained.txt)"; ok=1; for i in 1 2 3 4 5; do if [ -n "$d" ] && ! ' + EPS + ' | grep -q "^$d true$"; then ok=0; break; fi; sleep 1; done; [ $ok = 0 ]'),
           chk('다른 Pod 는 계속 서비스를 받는다', 'ok=1; for i in 1 2 3 4 5; do if [ "$(' + EPS + ' | grep -c " true$")" = 1 ]; then ok=0; break; fi; sleep 1; done; [ $ok = 0 ]'),
           chk('Deployment 는 그대로 2개다', '[ "$(kubectl get deployment web -n "$NS" -o jsonpath=\'{.spec.replicas}\' 2>/dev/null)" = 2 ] && [ "$(kubectl get deployment web -n "$NS" -o jsonpath=\'{.status.replicas}\' 2>/dev/null)" = 2 ]')])

# 6
b.nt('나가는 접속 기본 거부와 허용을 따로',
     'NetworkPolicy 두 개를 만드세요. (이 환경에서 트래픽이 실제로 막히는지는 채점하지 않고 정책의 내용을 봅니다)\n\n**`deny-egress`**: 라벨 `tier=backend` 인 모든 Pod 의 **나가는 접속(Egress)을 기본으로 막는다.** policyTypes 는 Egress 만, 허용 규칙은 하나도 두지 않는다.\n\n**`allow-cache`**: 라벨 `app=client` 인 Pod(이 Pod 들은 `tier=backend` 도 달고 있습니다)가 나갈 수 있는 곳을 **딱 두 군데만** 연다. policyTypes 는 Egress 만.\n- 라벨 `app=cache` 인 Pod 의 TCP **6379**\n- 이름 조회(DNS): 네임스페이스 **`kube-system`** 의 Pod 로 가는 **53** 포트, UDP 와 TCP 둘 다 (네임스페이스는 이미 붙어 있는 이름 라벨 `kubernetes.io/metadata.name` 으로 고르세요)',
     '막는 정책은 선택만 하고 규칙을 비우면 됩니다. 여는 정책은 규칙이 두 개이고, 각 규칙은 목적지와 포트를 함께 가집니다. 목적지를 생략하면 어디든 열립니다.',
     "cat > /tmp/np.yaml <<'EOF'\napiVersion: networking.k8s.io/v1\nkind: NetworkPolicy\nmetadata:\n  name: deny-egress\nspec:\n  podSelector:\n    matchLabels:\n      tier: backend\n  policyTypes:\n  - Egress\n---\napiVersion: networking.k8s.io/v1\nkind: NetworkPolicy\nmetadata:\n  name: allow-cache\nspec:\n  podSelector:\n    matchLabels:\n      app: client\n  policyTypes:\n  - Egress\n  egress:\n  - to:\n    - podSelector:\n        matchLabels:\n          app: cache\n    ports:\n    - protocol: TCP\n      port: 6379\n  - to:\n    - namespaceSelector:\n        matchLabels:\n          kubernetes.io/metadata.name: kube-system\n    ports:\n    - protocol: UDP\n      port: 53\n    - protocol: TCP\n      port: 53\nEOF\nkubectl apply -n $NS -f /tmp/np.yaml\nkubectl describe networkpolicy -n $NS deny-egress allow-cache\n\n# 한 Pod 에 정책이 여러 개 걸리면 허용은 합집합이다. deny-egress 가 모두 막고, allow-cache 가 app=client 에게만 구멍을 낸다. 막는 정책에 규칙이 없다는 것이 '아무 데도 허용하지 않음'이다",
     S0, [chk('deny-egress: tier=backend 의 나가는 방향만 다룬다', '[ "$(' + NPJ('deny-egress', '.spec.podSelector.matchLabels.tier') + ')" = backend ] && [ "$(' + NPJ('deny-egress', '.spec.policyTypes[*]') + ')" = Egress ]'),
          chk('deny-egress: 허용 규칙이 하나도 없다', '[ -z "$(' + NPJ('deny-egress', '.spec.egress') + ')" ] && kubectl get networkpolicy deny-egress -n "$NS" >/dev/null 2>&1'),
          chk('allow-cache: app=client 의 나가는 방향만 다룬다', '[ "$(' + NPJ('allow-cache', '.spec.podSelector.matchLabels.app') + ')" = client ] && [ "$(' + NPJ('allow-cache', '.spec.policyTypes[*]') + ')" = Egress ]'),
          chk('allow-cache: cache Pod 의 TCP 6379 를 연다', ERULES + ' | awk -F"|" \'$1=="cache" && $2=="" && $3=="6379/TCP"{f=1} END{exit !f}\''),
          chk('allow-cache: kube-system 의 53 포트를 UDP·TCP 로 연다', ERULES + ' | awk -F"|" \'$1=="" && $2=="kube-system"{split($3,a,"/"); if (a[1] ~ /^(53 ?)+$/) {n=split(a[2],p," "); for(i=1;i<=n;i++) s[p[i]]=1}} END{exit !(s["UDP"] && s["TCP"])}\''),
          chk('allow-cache: 그 밖의 곳은 열지 않는다', ERULES + ' | awk -F"|" \'NF>0 && !(($1=="cache" && $2=="" && $3=="6379/TCP") || ($1=="" && $2=="kube-system" && $3 ~ /^(53 ?)+\\/(UDP|TCP)( (UDP|TCP))?$/)){bad=1} END{exit bad}\'')])

# 7
b.nt('포트 범위를 한 번에 열기',
     'NetworkPolicy `range-in` 을 만드세요.\n\n- 적용 대상: 라벨 `app=cache` 인 Pod, 종류는 **Ingress 만**\n- 허용: 라벨 `app=api` 인 Pod 에서 오는 TCP **6000 부터 6100 까지** (끝 포트도 포함)\n\n포트마다 규칙을 101개 쓰지 말고 **포트 범위 한 항목**으로 쓰세요.',
     '포트 항목에서 시작 포트를 `port` 에 쓰고, 끝 포트를 정하는 필드가 따로 있습니다.',
     "cat > /tmp/range.yaml <<'EOF'\napiVersion: networking.k8s.io/v1\nkind: NetworkPolicy\nmetadata:\n  name: range-in\nspec:\n  podSelector:\n    matchLabels:\n      app: cache\n  policyTypes:\n  - Ingress\n  ingress:\n  - from:\n    - podSelector:\n        matchLabels:\n          app: api\n    ports:\n    - protocol: TCP\n      port: 6000\n      endPort: 6100\nEOF\nkubectl apply -n $NS -f /tmp/range.yaml\nkubectl describe networkpolicy -n $NS range-in\n\n# endPort 는 port 와 함께 쓰고 port 보다 크거나 같아야 한다. 숫자 포트에만 쓸 수 있고 이름 붙은 포트에는 쓸 수 없다",
     S0, [chk('cache 에 들어오는 방향만 다룬다', '[ "$(' + NPJ('range-in', '.spec.podSelector.matchLabels.app') + ')" = cache ] && [ "$(' + NPJ('range-in', '.spec.policyTypes[*]') + ')" = Ingress ]'),
          chk('허용 대상이 app=api Pod 하나다', '[ "$(kubectl get networkpolicy range-in -n "$NS" -o jsonpath=\'{range .spec.ingress[*].from[*]}x{end}\' 2>/dev/null)" = x ] && [ "$(' + NPJ('range-in', '.spec.ingress[0].from[0].podSelector.matchLabels.app') + ')" = api ]'),
          chk('포트 범위 한 항목이다', '[ "$(kubectl get networkpolicy range-in -n "$NS" -o jsonpath=\'{range .spec.ingress[*].ports[*]}x{end}\' 2>/dev/null)" = x ]'),
          chk('범위가 6000~6100 이고 TCP 다', '[ "$(' + NPJ('range-in', '.spec.ingress[0].ports[0].port') + ')" = 6000 ] && [ "$(' + NPJ('range-in', '.spec.ingress[0].ports[0].endPort') + ')" = 6100 ] && [ "$(' + NPJ('range-in', '.spec.ingress[0].ports[0].protocol') + ')" = TCP ]')])

# 8
b.choice('정책이 둘 걸릴 때', '`tier=backend` 이면서 `app=client` 인 Pod 에 NetworkPolicy 두 개가 걸려 있습니다. `deny-egress`(Egress, 허용 규칙 없음)와 `allow-cache`(Egress, `app=cache` 의 TCP 6379 허용)입니다. 이 Pod 가 `app=cache` Pod 의 6379 와 다른 Pod 의 8080 으로 나갈 수 있는지는?', '정책의 허용 규칙은 서로 더해지는지, 겹치면 다툼이 있는지 생각해 보세요.',
         ['6379 는 나갈 수 있고 8080 은 막힌다', '둘 다 막힌다. 막는 정책이 먼저다', '둘 다 나갈 수 있다. 서로 충돌해 무시된다', '8080 은 나갈 수 있고 6379 는 막힌다'], 0,
         'NetworkPolicy 의 허용은 합집합입니다. 한 Pod 를 고르는 정책이 여러 개여도 거부 규칙이나 우선순위는 없고, 어느 한 정책이라도 허용한 접속만 나갈 수 있습니다. 규칙이 없는 deny-egress 는 아무것도 더하지 않으니 allow-cache 가 허용한 6379 만 열립니다.')

# 9
b.fill('필요한 권한만 더하기', '컨테이너가 기본 capability 를 모두 빼고 `NET_BIND_SERVICE` 하나만 더하도록 빈칸의 필드를 채우세요.', '빼는 필드의 짝이 되는 필드입니다.',
       'securityContext:\n  capabilities:\n    drop: ["ALL"]\n    {0}: ["NET_BIND_SERVICE"]', ['add', 'keep', 'allow', 'grant'], [0],
       '`drop` 으로 기본 권한을 모두 빼고 `add` 로 필요한 것만 더하는 것이 권장하는 방식입니다. `keep`, `allow`, `grant` 는 이 필드에 없는 이름입니다. 단, 루트가 아닌 사용자로 돌면 add 한 권한도 프로세스의 CapEff 에는 켜지지 않습니다.')

# 10
b.order('Pod 를 지울 때 일어나는 일', '`kubectl delete pod` 로 Pod 를 지우고, **컨테이너가 SIGTERM 에 끝나지 않아 유예 시간을 끝까지 기다리는 경우**에 일어나는 일입니다. 먼저 일어나는 것부터 순서대로 놓으세요. (preStop 훅이 설정되어 있다고 합시다)', '요청이 기록되고, 끝낼 기회를 주고, 그래도 안 되면 강제로 끝낸 뒤, 오브젝트가 지워지는 흐름입니다.',
        ['PID 1 에 SIGTERM 이 전달된다', 'Pod 오브젝트가 목록에서 사라진다', 'API 에 삭제가 기록되고 Pod 가 Terminating 으로 보인다', '유예 시간이 지나도 남은 프로세스에 SIGKILL 이 간다', 'preStop 훅이 실행된다'], [2, 4, 0, 3, 1],
        '삭제가 기록돼 Pod 가 Terminating 이 되고, preStop 훅이 먼저 돌고, 훅이 끝나면 SIGTERM 이 갑니다. 유예 시간 안에 끝나지 않으면 SIGKILL 로 강제 종료하고, 컨테이너가 모두 끝나야 Pod 오브젝트가 사라집니다. 유예 시간은 훅과 SIGTERM 대기를 합쳐 셉니다.')

if __name__ == '__main__':
    preview(b)
