import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 701: Pod 수명주기·보안·네트워크 정책 손연습 3 (단원 61 채우기).
# 겹침 점검(기존 k8s 터미널 퀘스트 전부 + 선택형·채우기·순서 제목 + 형제 파일 set64x~set69x 대조):
#  - 481/632/646/670: runAsUser·readOnlyRootFilesystem·drop ALL·add·CapEff·fsGroup·runAsNonRoot 실패·restricted·privileged 거부·토큰 자동 마운트 끄기·QoS·deny-all·ipBlock·egress+DNS·ns+Pod AND·endPort·Running/Ready·서비스에서 빼기·SIGTERM 못 받는 Pod → 모두 뺐다.
#  - 198(선택형): runAsUser·runAsGroup·fsGroup 의 id 출력 → "파일의 그룹으로 열린 권한을 보조 그룹으로 푸는 실습"만 새로 썼다.
#  - 672(네이티브 사이드카: 앱보다 먼저 뜨기)·306(사이드카 만들기) → 여기서는 "사이드카 때문에 끝나지 않는 Job" 만 다룬다.
#  - 348/653(EndpointSlice 개수·게시), 499(create token), 683(토큰 자동 마운트 켜기), 26/492(preStop·--now) 와 다르다.
# 이 세트의 새 각도:
#  1 파일은 그룹으로만 읽힌다 → 보조 그룹(supplementalGroups 등)으로 읽게 고치기(채점은 실제 cat·stat)
#  2 PodSecurity baseline 이 거부하는 sysctl 가려내기(메시지 읽기) + 안전한 sysctl 은 /proc/sys 로 확인
#  3 audience·수명이 정해진 projected 서비스 어카운트 토큰 + 토큰(JWT) 가운데 조각 풀어 읽기(기본 토큰은 마운트하지 않음)
#  4 지우는 중(Terminating)인 Pod 가 EndpointSlice 에서 ready/serving/terminating 으로 어떻게 보이나
#  5 정책 8개 중 Pod 에 실제로 걸리는 것과 그 합집합 포트 읽기(matchExpressions 함정)
#  6 숫자 대신 포트 이름으로 NetworkPolicy 허용
#  7 사이드카 컨테이너 때문에 끝나지 않는 Job 을 네이티브 사이드카로 고치기
# NetworkPolicy 는 로컬 CNI 에서 강제되는지 보장할 수 없어 오브젝트 스펙만 채점한다.
# 학습자 네임스페이스는 PodSecurity baseline 이다(안전하지 않은 sysctl 은 admission 에서 거부된다).
# 학습자 셸의 기본 네임스페이스는 세션 네임스페이스($NS)다. 체크는 -n "$NS" 를 붙여 확실히 본다.

CLEAN = ("rm -rf /tmp/*.txt /tmp/*.yaml; "
         "kubectl delete deployment web -n \"$NS\" --ignore-not-found --wait=false >/dev/null 2>&1; "
         "kubectl delete job report -n \"$NS\" --ignore-not-found --wait=false >/dev/null 2>&1; "
         "kubectl delete service web -n \"$NS\" --ignore-not-found >/dev/null 2>&1; "
         "kubectl delete networkpolicy --all -n \"$NS\" --wait=false >/dev/null 2>&1; "
         "kubectl delete pod --all -n \"$NS\" --grace-period=1 --wait=false >/dev/null 2>&1; "
         "for i in $(seq 1 40); do [ \"$(kubectl get pod -n \"$NS\" -o name 2>/dev/null | wc -l)\" = 0 ] && break; sleep 1; done")
S0 = CLEAN + "\ntrue"

PODJ = lambda pod, path: f"kubectl get pod {pod} -n \"$NS\" -o jsonpath='{{{path}}}' 2>/dev/null"
NPJ = lambda name, path: f"kubectl get networkpolicy {name} -n \"$NS\" -o jsonpath='{{{path}}}' 2>/dev/null"
READY = lambda pod: '[ "$(' + PODJ(pod, '.status.conditions[?(@.type=="Ready")].status') + ')" = True ]'

# 1. 파일은 그룹 4004 만 읽을 수 있고, 앱 컨테이너는 사용자 1001·기본 그룹 2002 라서 못 읽는다
READER = CLEAN + """
cat > /tmp/reader.yaml <<'EOF'
apiVersion: v1
kind: Pod
metadata:
  name: reader
spec:
  securityContext:
    runAsUser: 1001
    runAsGroup: 2002
  initContainers:
  - name: prep
    image: busybox
    securityContext:
      runAsUser: 0
      runAsGroup: 0
    command: ["sh", "-c", "echo quarterly-report-ok > /data/report.txt && chown 0:4004 /data/report.txt && chmod 640 /data/report.txt"]
    volumeMounts:
    - {name: data, mountPath: /data}
  containers:
  - name: app
    image: busybox
    command: ["sh", "-c", "sleep 3600"]
    volumeMounts:
    - {name: data, mountPath: /data}
  volumes:
  - name: data
    emptyDir: {}
EOF
kubectl apply -n "$NS" -f /tmp/reader.yaml >/dev/null 2>&1
true"""

# 2. 세 sysctl 중 하나는 baseline 이 거부한다
TUNED = CLEAN + """
cat > /tmp/tuned.yaml <<'EOF'
apiVersion: v1
kind: Pod
metadata:
  name: tuned
spec:
  securityContext:
    sysctls:
    - {name: net.ipv4.ip_local_port_range, value: "40000 40100"}
    - {name: net.core.somaxconn, value: "1024"}
    - {name: net.ipv4.tcp_fin_timeout, value: "20"}
  containers:
  - name: app
    image: busybox
    command: ["sh", "-c", "sleep 3600"]
EOF
true"""

# 4. SIGTERM 을 무시하는 앱 + 유예 시간 150초 → 지우면 오래 Terminating 으로 남는다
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
      terminationGracePeriodSeconds: 150
      containers:
      - name: web
        image: busybox
        command: ["sleep", "3600"]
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
EPS = ('kubectl get endpointslice -n "$NS" -l kubernetes.io/service-name=web -o jsonpath=\'{range .items[*].endpoints[*]}'
       '{.targetRef.name} {.conditions.ready} {.conditions.serving} {.conditions.terminating}{"\\n"}{end}\' 2>/dev/null')

# 5. 정책 8개와 Pod target(app=db, tier=data, env=prod). 걸리는 것: alder birch cedar dogwood ginkgo, 열린 ingress 포트 합집합: 5432 6379 9187
POLICIES = CLEAN + """
cat > /tmp/policies.yaml <<'EOF'
apiVersion: v1
kind: Pod
metadata:
  name: target
  labels: {app: db, tier: data, env: prod}
spec:
  containers:
  - name: app
    image: busybox
    command: ["sh", "-c", "sleep 3600"]
---
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata: {name: alder}
spec:
  podSelector:
    matchLabels: {app: db}
  policyTypes: [Ingress]
  ingress:
  - from:
    - podSelector:
        matchLabels: {app: web}
    ports:
    - {protocol: TCP, port: 5432}
---
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata: {name: birch}
spec:
  podSelector:
    matchLabels: {tier: data}
  policyTypes: [Ingress]
  ingress:
  - from:
    - podSelector:
        matchLabels: {app: monitor}
    ports:
    - {protocol: TCP, port: 9187}
---
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata: {name: cedar}
spec:
  podSelector: {}
  policyTypes: [Ingress]
---
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata: {name: dogwood}
spec:
  podSelector:
    matchExpressions:
    - {key: app, operator: In, values: [cache, db]}
  policyTypes: [Ingress]
  ingress:
  - from:
    - podSelector:
        matchLabels: {app: web}
    ports:
    - {protocol: TCP, port: 6379}
---
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata: {name: elm}
spec:
  podSelector:
    matchLabels: {app: db, env: dev}
  policyTypes: [Ingress]
  ingress:
  - from:
    - podSelector:
        matchLabels: {app: web}
    ports:
    - {protocol: TCP, port: 8080}
---
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata: {name: fir}
spec:
  podSelector:
    matchExpressions:
    - {key: env, operator: NotIn, values: [prod, stage]}
  policyTypes: [Ingress]
  ingress:
  - from:
    - podSelector:
        matchLabels: {app: web}
    ports:
    - {protocol: TCP, port: 7000}
---
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata: {name: ginkgo}
spec:
  podSelector:
    matchLabels: {app: db}
  policyTypes: [Egress]
  egress:
  - to:
    - namespaceSelector:
        matchLabels:
          kubernetes.io/metadata.name: kube-system
    ports:
    - {protocol: UDP, port: 53}
---
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata: {name: hazel}
spec:
  podSelector:
    matchExpressions:
    - {key: team, operator: Exists}
  policyTypes: [Ingress]
  ingress:
  - from:
    - podSelector:
        matchLabels: {app: web}
    ports:
    - {protocol: TCP, port: 4000}
EOF
kubectl apply -n "$NS" -f /tmp/policies.yaml >/dev/null 2>&1
true"""

# 6. 이름 붙은 포트를 가진 Pod
API = CLEAN + """
kubectl apply -n "$NS" -f - >/dev/null 2>&1 <<'EOF'
apiVersion: v1
kind: Pod
metadata:
  name: api
  labels: {app: api}
spec:
  containers:
  - name: api
    image: busybox
    command: ["sh", "-c", "sleep 3600"]
    ports:
    - {name: serve, containerPort: 8080}
    - {name: stats, containerPort: 9090}
EOF
true"""

# 7. 사이드카가 계속 돌아 끝나지 않는 Job
REPORT = CLEAN + """
cat > /tmp/report.yaml <<'EOF'
apiVersion: batch/v1
kind: Job
metadata:
  name: report
spec:
  backoffLimit: 0
  template:
    spec:
      restartPolicy: Never
      containers:
      - name: job
        image: busybox
        command: ["sh", "-c", "echo working; sleep 5; echo done"]
      - name: logship
        image: busybox
        command: ["sh", "-c", "while true; do date; sleep 5; done"]
EOF
kubectl apply -n "$NS" -f /tmp/report.yaml >/dev/null 2>&1
true"""
JOBJ = lambda path: "kubectl get job report -n \"$NS\" -o jsonpath='{" + path + "}' 2>/dev/null"

# 토큰 가운데 조각(내용) 풀기: 점으로 나눈 둘째 조각, URL 안전 문자를 되돌려 base64 로 푼다(패딩 경고는 버린다)
TOKCLAIMS = 'kubectl exec biller -n "$NS" -- cat /var/run/billing/token 2>/dev/null | cut -d. -f2 | tr \'_-\' \'/+\' | awk \'{n=length($0)%4; s=$0; if(n==2) s=s"=="; else if(n==3) s=s"="; print s}\' | base64 -d 2>/dev/null'

b = SetBuilder(701, 'Pod 수명주기·보안·네트워크 정책 손연습 3: 보조 그룹으로 파일 읽기, 거부된 sysctl, 대상·수명이 정해진 토큰, 내려가는 Pod 의 엔드포인트, 정책 걸림 읽기, 포트 이름 허용, 끝나지 않는 Job',
               'Pod 를 안전하게 돌리고 깔끔하게 끝내는 일을 직접 해 봅니다. 그룹으로만 열린 파일을 root 없이 읽게 만들기, PodSecurity 가 거부하는 sysctl 가려내기, 특정 서비스용으로 대상과 수명이 정해진 서비스 어카운트 토큰 받아 내용 읽기, 지우는 중인 Pod 가 서비스 엔드포인트에서 어떻게 보이는지 읽기, 여러 NetworkPolicy 중 Pod 에 걸리는 것 가려내기, 숫자 대신 포트 이름으로 접속 허용하기, 사이드카 때문에 끝나지 않는 Job 고치기를 합니다. 실습은 `$NS` 네임스페이스에서 합니다.',
               'k8s', 'k8s', 61, 90, '🧱',
               [{"title": "Pod 와 컨테이너의 보안 컨텍스트", "url": "https://kubernetes.io/docs/tasks/configure-pod-container/security-context/"}, {"title": "sysctl 사용하기", "url": "https://kubernetes.io/docs/tasks/administer-cluster/sysctl-cluster/"}, {"title": "Projected 서비스 어카운트 토큰", "url": "https://kubernetes.io/docs/concepts/storage/projected-volumes/#serviceaccounttoken"}, {"title": "EndpointSlice", "url": "https://kubernetes.io/docs/concepts/services-networking/endpoint-slices/"}, {"title": "NetworkPolicy", "url": "https://kubernetes.io/docs/concepts/services-networking/network-policies/"}, {"title": "사이드카 컨테이너", "url": "https://kubernetes.io/docs/concepts/workloads/pods/sidecar-containers/"}], 701)

# 1
b.nt('그룹으로만 열린 파일 읽기',
     '`/tmp/reader.yaml` 로 Pod `reader` 가 만들어져 있습니다. 준비 컨테이너(`prep`)가 `/data/report.txt` 를 만들고 소유 그룹과 권한을 정해 둡니다. 앱 컨테이너(`app`)는 일반 사용자(1001, 기본 그룹 2002)로 돌며 `/data/report.txt` 를 **읽으려 하면 Permission denied** 가 납니다. (Pod 가 뜬 뒤 확인해 보세요)\n\n다음 조건을 지키며 앱 컨테이너가 파일을 읽을 수 있게 고치세요.\n- 파일의 소유 그룹과 권한은 **준비 컨테이너가 정한 그대로** 둔다 (권한을 풀어 주는 것은 안 됨)\n- 앱 컨테이너를 root 로 돌리지 않는다\n\n고친 Pod 는 이름이 `reader` 로 Ready 여야 합니다.',
     '`kubectl exec reader -c app -- ls -ln /data` 로 파일의 그룹 번호를 보세요. 프로세스가 가진 그룹은 securityContext 로 정합니다. Pod 의 securityContext 는 만든 뒤에는 바꿀 수 없습니다.',
     "kubectl wait --for=condition=ready pod/reader -n $NS --timeout=120s\nkubectl exec reader -n $NS -c app -- ls -ln /data\nkubectl exec reader -n $NS -c app -- id\nkubectl delete pod reader -n $NS --grace-period=1\ncat > /tmp/reader.yaml <<'EOF'\napiVersion: v1\nkind: Pod\nmetadata:\n  name: reader\nspec:\n  securityContext:\n    runAsUser: 1001\n    runAsGroup: 2002\n    supplementalGroups: [4004]\n  initContainers:\n  - name: prep\n    image: busybox\n    securityContext:\n      runAsUser: 0\n      runAsGroup: 0\n    command: [\"sh\", \"-c\", \"echo quarterly-report-ok > /data/report.txt && chown 0:4004 /data/report.txt && chmod 640 /data/report.txt\"]\n    volumeMounts:\n    - {name: data, mountPath: /data}\n  containers:\n  - name: app\n    image: busybox\n    command: [\"sh\", \"-c\", \"sleep 3600\"]\n    volumeMounts:\n    - {name: data, mountPath: /data}\n  volumes:\n  - name: data\n    emptyDir: {}\nEOF\nkubectl apply -n $NS -f /tmp/reader.yaml\nkubectl wait --for=condition=ready pod/reader -n $NS --timeout=120s\nkubectl exec reader -n $NS -c app -- cat /data/report.txt\n\n# 파일은 root:4004 에 640 이다. 앱의 사용자(1001)도 기본 그룹(2002)도 아니라 못 읽는다. supplementalGroups 로 프로세스에 그룹 4004 를 더해 주면 그룹 권한(r--)으로 읽힌다. Pod 의 securityContext 는 못 바꾸므로 지우고 다시 만든다",
     READER, [chk('Pod 가 Ready 다', READY('reader')),
              chk('앱 컨테이너는 root 가 아니다', 'u="$(kubectl exec reader -n "$NS" -c app -- id -u 2>/dev/null)"; [ -n "$u" ] && [ "$u" != 0 ]'),
              chk('파일의 소유 그룹과 권한은 그대로다', '[ "$(kubectl exec reader -n "$NS" -c app -- stat -c "%a %g" /data/report.txt 2>/dev/null)" = "640 4004" ]'),
              chk('앱 컨테이너가 파일을 읽을 수 있다', 'kubectl exec reader -n "$NS" -c app -- cat /data/report.txt 2>/dev/null | grep -q quarterly-report-ok')])

# 2
b.nt('거부된 sysctl 가려내기',
     '`/tmp/tuned.yaml` 은 Pod `tuned` 에 커널 설정(sysctl) 세 개를 주는 파일입니다. 그대로 `kubectl apply` 하면 **네임스페이스의 보안 수준(PodSecurity)이 Pod 를 거부**합니다.\n\n1. 거부 메시지를 읽고 **거부된 sysctl 의 이름**을 `/tmp/forbidden.txt` 에 저장하세요.\n2. 파일에서 그 설정만 빼고, 나머지 두 설정은 그대로 둔 채로 Pod `tuned` 를 Ready 로 만드세요.\n\n나머지 두 값은 Pod 안에서 실제로 적용되어 있어야 합니다.',
     'apply 가 돌려주는 오류 문장 끝에 이유와 이름이 있습니다. 이름이 비슷해 보인다고 안전한 것은 아니니 메시지가 알려 주는 것만 빼세요.',
     "kubectl apply -n $NS -f /tmp/tuned.yaml\necho net.core.somaxconn > /tmp/forbidden.txt\nsed -i '/net.core.somaxconn/d' /tmp/tuned.yaml\ncat /tmp/tuned.yaml\nkubectl apply -n $NS -f /tmp/tuned.yaml\nkubectl wait --for=condition=ready pod/tuned -n $NS --timeout=120s\nkubectl exec tuned -n $NS -- cat /proc/sys/net/ipv4/ip_local_port_range /proc/sys/net/ipv4/tcp_fin_timeout\n\n# 'forbidden sysctls (net.core.somaxconn)' — 쿠버네티스가 안전하다고 허용하는 sysctl 은 몇 개뿐이고(예: ip_local_port_range, tcp_fin_timeout), 나머지는 같은 노드의 다른 Pod 에 영향을 줄 수 있어 baseline 에서 거부된다. sysctl 은 Pod 단위(spec.securityContext.sysctls)로만 줄 수 있다",
     TUNED, [chk('거부된 sysctl 의 이름을 저장했다', '[ "$(tr -d "[:space:]" < /tmp/forbidden.txt)" = net.core.somaxconn ]'),
             chk('Pod 가 Ready 다', READY('tuned')),
             chk('로컬 포트 범위가 파일에 적은 값으로 적용됐다', '[ "$(kubectl exec tuned -n "$NS" -- cat /proc/sys/net/ipv4/ip_local_port_range 2>/dev/null | awk \'{print $1" "$2}\')" = "40000 40100" ]'),
             chk('연결 정리 시간이 파일에 적은 값으로 적용됐다', '[ "$(kubectl exec tuned -n "$NS" -- cat /proc/sys/net/ipv4/tcp_fin_timeout 2>/dev/null)" = 20 ]')])

# 3
b.nt('대상과 수명이 정해진 전용 토큰',
     'Pod `biller` 를 만드세요. 이미지 `busybox`, 컨테이너 이름 `biller`, 명령 `sleep 3600` 입니다.\n\n- Pod 에 **기본 서비스 어카운트 토큰은 넣지 않는다** (`/var/run/secrets/kubernetes.io/serviceaccount/token` 이 없어야 함)\n- 대신 **결제 서비스 전용 토큰**을 `/var/run/billing/token` 파일로 넣는다. 이 토큰은 **대상(audience)이 `billing.example.com`**, **유효 시간이 1800초** 로 발급받습니다.\n\n그다음 Pod 안의 토큰을 풀어서 **`sub`(토큰의 주인) 값**만 `/tmp/sub.txt` 에 저장하세요.',
     '서비스 어카운트 토큰을 볼륨으로 넣는 방식(projected)이 있습니다. 토큰(JWT)은 점(.)으로 나뉜 세 조각이고, 가운데 조각이 내용입니다. `-` 와 `_` 는 base64 의 `+` 와 `/` 로 바꿔서 풀어야 하고, 길이가 맞지 않으면 끝 글자가 잘릴 수 있으니 패딩(`=`)이 필요할 수 있습니다.',
     "cat > /tmp/biller.yaml <<'EOF'\napiVersion: v1\nkind: Pod\nmetadata:\n  name: biller\nspec:\n  automountServiceAccountToken: false\n  containers:\n  - name: biller\n    image: busybox\n    command: [\"sh\", \"-c\", \"sleep 3600\"]\n    volumeMounts:\n    - {name: billing, mountPath: /var/run/billing, readOnly: true}\n  volumes:\n  - name: billing\n    projected:\n      sources:\n      - serviceAccountToken:\n          audience: billing.example.com\n          expirationSeconds: 1800\n          path: token\nEOF\nkubectl apply -n $NS -f /tmp/biller.yaml\nkubectl wait --for=condition=ready pod/biller -n $NS --timeout=120s\nkubectl exec biller -n $NS -- cat /var/run/billing/token | cut -d. -f2 | tr '_-' '/+' | awk '{n=length($0)%4; s=$0; if(n==2) s=s\"==\"; else if(n==3) s=s\"=\"; print s}' | base64 -d 2>/dev/null\necho\nkubectl exec biller -n $NS -- cat /var/run/billing/token | cut -d. -f2 | tr '_-' '/+' | awk '{n=length($0)%4; s=$0; if(n==2) s=s\"==\"; else if(n==3) s=s\"=\"; print s}' | base64 -d 2>/dev/null | grep -o '\"sub\":\"[^\"]*\"' | cut -d'\"' -f4 > /tmp/sub.txt\ncat /tmp/sub.txt\n\n# aud(받는 서비스)와 exp-iat(수명 1800초)가 요청한 값 그대로다. 기본 토큰은 어느 서비스에나 내밀 수 있는 만능 열쇠에 가깝지만, 이 토큰은 billing 서비스만 받아 준다. sub 는 system:serviceaccount:네임스페이스:default",
     S0, [chk('Pod 가 Ready 다', READY('biller')),
          chk('기본 서비스 어카운트 토큰은 들어 있지 않다', '! kubectl exec biller -n "$NS" -- test -e /var/run/secrets/kubernetes.io/serviceaccount/token 2>/dev/null && kubectl exec biller -n "$NS" -- true 2>/dev/null'),
          chk('전용 토큰의 대상이 정해진 서비스 하나다', TOKCLAIMS + ' | grep -q \'"aud":\\["billing.example.com"\\]\''),
          chk('전용 토큰의 유효 시간이 정해진 값이다', 'c="$(' + TOKCLAIMS + ')"; e="$(echo "$c" | grep -o \'"exp":[0-9]*\' | cut -d: -f2)"; i="$(echo "$c" | grep -o \'"iat":[0-9]*\' | cut -d: -f2)"; [ -n "$e" ] && [ -n "$i" ] && [ $((e - i)) = 1800 ]'),
          chk('토큰의 sub 값을 저장했다', 's="$(' + TOKCLAIMS + ' | grep -o \'"sub":"[^"]*"\' | cut -d\'"\' -f4)"; [ -n "$s" ] && [ "$(tr -d "[:space:]" < /tmp/sub.txt)" = "$s" ]')])

# 4
b.nt('지우는 중인 Pod 는 엔드포인트에서 어떻게 보일까',
     '`/tmp/web.yaml` 로 Deployment `web`(Pod 2개)과 Service `web` 이 만들어져 있습니다. 이 앱은 SIGTERM 에 반응하지 않고, 종료 유예 시간은 150초입니다. (`kubectl rollout status deployment/web` 로 둘 다 뜬 것을 확인한 뒤 하세요)\n\nPod 하나를 **지우고**, 그 Pod 가 아직 `Terminating` 인 동안 서비스의 **EndpointSlice** 에서 그 Pod 의 상태를 읽으세요.\n\n- 지운 Pod 의 이름 → `/tmp/gone.txt`\n- 그 Pod 의 `ready`, `serving`, `terminating` 값을 이 순서대로 공백으로 이어 한 줄로 → `/tmp/cond.txt`\n\nDeployment 의 개수나 설정은 건드리지 않습니다.',
     '삭제 명령은 Pod 가 사라질 때까지 기다리는 것이 기본입니다. 기다리지 않는 옵션을 쓰세요. 서비스의 EndpointSlice 는 서비스 이름 라벨로 찾을 수 있고, 엔드포인트마다 conditions 아래에 세 값이 있습니다.',
     "kubectl rollout status deployment/web -n $NS --timeout=120s\npod=$(kubectl get pod -n $NS -l app=web -o jsonpath='{.items[0].metadata.name}')\nkubectl delete pod $pod -n $NS --wait=false\necho $pod > /tmp/gone.txt\nsleep 2\nkubectl get pods -n $NS -l app=web\nkubectl get endpointslice -n $NS -l kubernetes.io/service-name=web -o jsonpath='{range .items[*].endpoints[*]}{.targetRef.name} {.conditions.ready} {.conditions.serving} {.conditions.terminating}{\"\\n\"}{end}' | awk -v p=$pod '$1==p{print $2, $3, $4}' > /tmp/cond.txt\ncat /tmp/cond.txt\n\n# false true true: ready 는 false 라 새 요청은 가지 않지만, serving 이 true 라 이미 들어온 요청을 끝까지 처리할 수 있고 terminating 이 true 다. 쿠버네티스는 지우는 Pod 를 목록에서 바로 없애지 않고 '새 요청만 받지 않는' 상태로 남겨 둔다",
     WEB, [chk('지운 Pod 가 아직 Terminating 이다', 'd="$(tr -d "[:space:]" < /tmp/gone.txt)"; [ -n "$d" ] && [ "$(' + PODJ('"$d"', '.metadata.labels.app') + ')" = web ] && [ -n "$(' + PODJ('"$d"', '.metadata.deletionTimestamp') + ')" ]'),
           chk('그 Pod 의 엔드포인트 상태 세 값을 읽어 저장했다', 'd="$(tr -d "[:space:]" < /tmp/gone.txt)"; ok=1; for i in 1 2 3 4 5; do live="$(' + EPS + ' | awk -v p="$d" \'$1==p{print $2, $3, $4}\')"; if [ -n "$d" ] && [ -n "$live" ] && [ "$(tr -s "[:space:]" " " < /tmp/cond.txt | sed "s/^ //; s/ $//")" = "$live" ]; then ok=0; break; fi; sleep 1; done; [ $ok = 0 ]'),
           chk('Deployment 는 그대로 2개다', '[ "$(kubectl get deployment web -n "$NS" -o jsonpath=\'{.spec.replicas}\' 2>/dev/null)" = 2 ]')])

# 5
b.nt('Pod 에 걸리는 정책 가려내기',
     '`/tmp/policies.yaml` 로 Pod `target` 과 NetworkPolicy 8개가 만들어져 있습니다. 정책 이름만 봐서는 무엇이 걸리는지 알 수 없습니다.\n\n- Pod `target` 에 **적용되는 정책**(Pod 선택 조건에 이 Pod 가 걸리는 것, 들어오는 쪽이든 나가는 쪽이든)의 이름을 한 줄에 하나씩 → `/tmp/applied.txt`\n- 그 정책들이 **들어오는 접속(Ingress)을 허용하며 연 포트 번호**를 중복 없이, 작은 수부터 한 줄에 하나씩 → `/tmp/ports.txt`\n\n정책 자체는 고치지 마세요.',
     'Pod 의 라벨을 먼저 확인하세요. 정책의 Pod 선택은 라벨 일치(matchLabels)뿐 아니라 `In`, `NotIn`, `Exists` 같은 식(matchExpressions)으로도 쓸 수 있고, 빈 선택은 모든 Pod 입니다.',
     "kubectl get pod target -n $NS --show-labels\nkubectl describe networkpolicy -n $NS | grep -E '^Name:|PodSelector|Allowing|To Port|Policy Types'\necho '--'\nprintf 'alder\\nbirch\\ncedar\\ndogwood\\nginkgo\\n' > /tmp/applied.txt\nprintf '5432\\n6379\\n9187\\n' > /tmp/ports.txt\n\n# target 은 app=db tier=data env=prod. alder(app=db)·birch(tier=data)·cedar(모든 Pod)·dogwood(app 이 cache 또는 db)·ginkgo(app=db, 나가는 방향) 가 걸린다. elm 은 env=dev 라, fir 은 env 가 prod·stage 가 아니어야 해서, hazel 은 team 라벨이 있어야 해서 걸리지 않는다. cedar 는 허용 규칙이 없어 포트를 더하지 않는다. 열린 포트 = 5432, 9187, 6379 의 합집합",
     POLICIES, [chk('정책 8개를 그대로 두었다', '[ "$(kubectl get networkpolicy -n "$NS" --no-headers 2>/dev/null | wc -l | tr -d " ")" = 8 ]'),
                chk('걸리는 정책 이름을 저장했다', '[ -s /tmp/applied.txt ] && [ "$(sed "s/[[:space:]]//g" /tmp/applied.txt | grep -v "^$" | sort | tr "\\n" " ")" = "alder birch cedar dogwood ginkgo " ]'),
                chk('열린 포트를 작은 수부터 저장했다', '[ -s /tmp/ports.txt ] && [ "$(sed "s/[[:space:]]//g" /tmp/ports.txt | grep -v "^$" | tr "\\n" " ")" = "5432 6379 9187 " ]')])

# 6
b.nt('숫자 대신 포트 이름으로 허용하기',
     'Pod `api`(라벨 `app=api`)는 포트 두 개에 이름을 붙여 열어 둡니다. NetworkPolicy `stats-in` 을 만드세요.\n\n- 적용 대상: 라벨 `app=api` 인 Pod, 종류는 **Ingress 만**\n- 허용: 같은 네임스페이스의 라벨 `app=monitor` 인 Pod 에서 오는 **통계용 포트(9090 번)** 로의 TCP 접속 하나뿐\n\n포트는 번호(9090)가 아니라 **Pod 에 붙은 그 포트의 이름**으로 쓰세요. 포트 번호가 바뀌어도 정책을 고치지 않아도 되게 하려는 것입니다.',
     '`kubectl get pod api -o yaml` 에서 ports 에 붙은 이름을 찾으세요. NetworkPolicy 의 port 칸에는 숫자 대신 그 이름을 문자열로 쓸 수 있습니다.',
     "kubectl get pod api -n $NS -o jsonpath='{.spec.containers[0].ports}'\ncat > /tmp/stats.yaml <<'EOF'\napiVersion: networking.k8s.io/v1\nkind: NetworkPolicy\nmetadata:\n  name: stats-in\nspec:\n  podSelector:\n    matchLabels:\n      app: api\n  policyTypes:\n  - Ingress\n  ingress:\n  - from:\n    - podSelector:\n        matchLabels:\n          app: monitor\n    ports:\n    - protocol: TCP\n      port: stats\nEOF\nkubectl apply -n $NS -f /tmp/stats.yaml\nkubectl describe networkpolicy -n $NS stats-in\n\n# 포트 이름은 Pod 의 containerPort 이름과 맞춰 풀린다. 앱이 8080→8081 처럼 번호를 바꿔도 이름이 같으면 정책은 그대로 쓸 수 있다",
     API, [chk('api Pod 의 들어오는 방향만 다룬다', '[ "$(' + NPJ('stats-in', '.spec.podSelector.matchLabels.app') + ')" = api ] && [ "$(' + NPJ('stats-in', '.spec.policyTypes[*]') + ')" = Ingress ]'),
           chk('허용 대상이 같은 네임스페이스의 app=monitor Pod 하나다', '[ "$(kubectl get networkpolicy stats-in -n "$NS" -o jsonpath=\'{range .spec.ingress[*].from[*]}x{end}\' 2>/dev/null)" = x ] && [ "$(' + NPJ('stats-in', '.spec.ingress[0].from[0].podSelector.matchLabels.app') + ')" = monitor ] && [ -z "$(' + NPJ('stats-in', '.spec.ingress[0].from[0].namespaceSelector') + ')" ] && [ -z "$(' + NPJ('stats-in', '.spec.ingress[0].from[0].ipBlock') + ')" ]'),
           chk('포트 항목이 하나뿐이고 포트 번호가 아닌 이름으로 적었다', '[ "$(kubectl get networkpolicy stats-in -n "$NS" -o jsonpath=\'{range .spec.ingress[*].ports[*]}x{end}\' 2>/dev/null)" = x ] && [ "$(' + NPJ('stats-in', '.spec.ingress[0].ports[0].port') + ')" = stats ]'),
           chk('TCP 다', 'p="$(' + NPJ('stats-in', '.spec.ingress[0].ports[0].protocol') + ')"; [ -z "$p" ] || [ "$p" = TCP ]')])

# 7
b.nt('끝나지 않는 Job 고치기',
     '`/tmp/report.yaml` 로 Job `report` 가 만들어져 있습니다. 일하는 컨테이너(`job`)는 몇 초 뒤 끝나는데, 로그를 내보내는 컨테이너(`logship`)가 계속 돌아서 **Job 이 끝나지 않습니다.** (Pod 를 확인해 보세요)\n\n로그를 내보내는 컨테이너는 **일하는 동안 계속 살아 있어야 하고**, 일이 끝나면 Job 이 `Complete` 가 되어야 합니다. 두 컨테이너와 그 명령은 그대로 두고, 파일을 고쳐 Job `report` 를 다시 만든 뒤 `Complete` 가 될 때까지 기다리세요. (Job 의 Pod 템플릿은 만든 뒤에는 바꿀 수 없습니다)',
     '`kubectl get pod` 의 READY 열과 STATUS 를 보세요. 일반 컨테이너가 아닌, 앱보다 먼저 떠서 앱이 끝나면 함께 정리되는 방식의 보조 컨테이너가 있습니다.',
     "kubectl get pods -n $NS\nkubectl delete job report -n $NS --wait=false\ncat > /tmp/report.yaml <<'EOF'\napiVersion: batch/v1\nkind: Job\nmetadata:\n  name: report\nspec:\n  backoffLimit: 0\n  template:\n    spec:\n      restartPolicy: Never\n      initContainers:\n      - name: logship\n        image: busybox\n        restartPolicy: Always\n        command: [\"sh\", \"-c\", \"while true; do date; sleep 5; done\"]\n      containers:\n      - name: job\n        image: busybox\n        command: [\"sh\", \"-c\", \"echo working; sleep 5; echo done\"]\nEOF\nfor i in 1 2 3 4 5 6 7 8 9 10; do kubectl get job report -n $NS >/dev/null 2>&1 || break; sleep 1; done\nkubectl apply -n $NS -f /tmp/report.yaml\nkubectl wait --for=condition=complete job/report -n $NS --timeout=120s\nkubectl get pods -n $NS\n\n# 사이드카를 initContainers 에 두고 restartPolicy: Always 를 주면 앱(job)보다 먼저 떠서 계속 돌다가, 앱 컨테이너가 모두 끝나면 쿠버네티스가 종료시킨다. 일반 컨테이너로 두면 둘 다 끝나야 Pod 가 끝난다",
     REPORT, [chk('Job 이 Complete 다', '[ "$(' + JOBJ('.status.conditions[?(@.type=="Complete")].status') + ')" = True ]'),
              chk('로그 컨테이너는 앱보다 먼저 뜨는 보조 컨테이너로 남았다', '[ "$(' + JOBJ('.spec.template.spec.initContainers[?(@.name=="logship")].restartPolicy') + ')" = Always ] && [ "$(' + JOBJ('.spec.template.spec.containers[*].name') + ')" = job ]'),
              chk('두 컨테이너의 명령은 그대로다', '[ "$(' + JOBJ('.spec.template.spec.containers[?(@.name=="job")].command[2]') + ')" = "echo working; sleep 5; echo done" ] && [ "$(' + JOBJ('.spec.template.spec.initContainers[?(@.name=="logship")].command[2]') + ')" = "while true; do date; sleep 5; done" ]'),
              chk('일하는 컨테이너가 끝까지 일했고 로그 컨테이너도 일했다', 'kubectl logs job/report -n "$NS" -c job 2>/dev/null | grep -q done && [ -n "$(kubectl logs job/report -n "$NS" -c logship 2>/dev/null | head -1)" ]'),
              chk('시간 제한 같은 우회를 쓰지 않았다', '[ -z "$(' + JOBJ('.spec.activeDeadlineSeconds') + ')" ] && [ "$(' + JOBJ('.status.succeeded') + ')" = 1 ]')])

# 8
b.choice('토큰의 audience', '서비스 어카운트 토큰을 발급받을 때 audience 를 `billing.example.com` 으로 정했습니다. audience 의 역할로 알맞은 것은?', '토큰을 받아서 확인하는 쪽이 토큰의 어느 값과 자기 자신을 견주는지 생각해 보세요.',
         ["토큰을 받는 서비스를 정한다. 다른 audience 를 기다리는 서비스는 이 토큰을 거절한다", "토큰을 쓸 수 있는 네임스페이스를 정한다. 다른 네임스페이스의 Pod 는 이 토큰을 못 쓴다", "토큰을 발급할 서비스 어카운트를 정한다. 그 어카운트 이름이 audience 와 같아진다", "토큰을 쓸 수 있는 노드를 정한다. 다른 노드에서 도는 Pod 는 이 토큰을 쓰지 못한다"], 0,
         'audience(`aud`)는 이 토큰을 받아 줄 대상을 적어 둔 값입니다. 토큰을 확인하는 서비스는 `aud` 에 자기 이름이 있을 때만 받아들이므로, 전용 audience 로 발급한 토큰이 새어 나가도 다른 서비스에는 쓸 수 없습니다. 네임스페이스와 서비스 어카운트는 `sub` 와 토큰 안의 kubernetes.io 항목에 함께 담기고, 그 항목에는 Pod 와 노드 정보도 들어 있어 audience 와는 역할이 다릅니다.')

# 9
b.fill('Pod 에 커널 설정 주기', '컨테이너가 아니라 Pod 전체의 네트워크 커널 설정을 정하는 필드를 채우세요. 값은 `name` 과 `value` 짝의 목록입니다.', '컨테이너가 아니라 Pod 의 securityContext 아래에 쓰고, 이름은 복수형입니다.',
       'spec:\n  securityContext:\n    {0}:\n    - name: net.ipv4.tcp_fin_timeout\n      value: "20"', ['sysctls', 'kernelParams', 'tuning', 'systemctl'], [0],
       'Pod 의 `securityContext.sysctls` 에 `name`·`value` 목록으로 씁니다. sysctl 은 Pod 의 네임스페이스에 적용되므로 컨테이너 단위 필드는 없습니다. 쿠버네티스가 안전하다고 보는 것(`net.ipv4.tcp_fin_timeout` 등)만 기본으로 허용되고, 나머지는 거부됩니다. `kernelParams`, `tuning` 은 없는 필드이고 `systemctl` 은 서비스를 다루는 리눅스 명령입니다.')

# 10
b.order('거부된 sysctl 을 고치는 순서', 'Pod 파일을 apply 했더니 PodSecurity 가 거부했습니다. 원인을 찾아 고치고, 설정이 정말 적용됐는지 확인하기까지의 순서로 놓으세요.', '무엇이 거부됐는지 알아야 고칠 수 있고, 고쳐야 다시 만들 수 있고, 만들어져야 안을 볼 수 있습니다.',
        ['Pod 안에서 /proc/sys 의 값을 읽어 적용을 확인한다', '파일에서 그 sysctl 항목을 뺀다', '오류 메시지에서 거부된 sysctl 이름을 찾는다', '고친 파일로 kubectl apply 를 다시 한다', 'Pod 가 Ready 가 될 때까지 기다린다', 'kubectl apply 로 파일을 적용해 거부 메시지를 받는다'], [5, 2, 1, 3, 4, 0],
        '거부 메시지에 이유와 이름이 있으니 먼저 적용해 메시지를 받고, 거기서 거부된 sysctl 을 찾아 파일에서 뺍니다. 다시 apply 한 뒤 Pod 가 뜨기를 기다려 `kubectl exec` 로 `/proc/sys` 의 값을 읽으면 실제로 적용됐는지 알 수 있습니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    3: EX + '''cat > /tmp/biller.yaml <<'EOF'
apiVersion: v1
kind: Pod
metadata:
  name: biller
spec:
  automountServiceAccountToken: false
  containers:
  - name: biller
    image: busybox
    command: ["sh", "-c", "sleep 3600"]
    volumeMounts:
    - {name: billing, mountPath: /var/run/billing, readOnly: true}
  volumes:
  - name: billing
    projected:
      sources:
      - serviceAccountToken:
          audience: billing.example.com
          expirationSeconds: 1800
          path: token
EOF
kubectl apply -n $NS -f /tmp/biller.yaml
kubectl wait --for=condition=ready pod/biller -n $NS --timeout=120s

# 토큰의 가운데 조각을 풀어 읽는다. 패딩(=)이 없어 끝의 한두 글자가 잘리고 truncated input 이라고 나와도 sub 값은 다 보인다
kubectl exec biller -n $NS -- cat /var/run/billing/token | cut -d. -f2 | tr '_-' '/+' | base64 -d

# "sub":"..." 의 따옴표 안을 그대로 적는다
echo system:serviceaccount:user-7:default > /tmp/sub.txt

# aud(받는 서비스)와 exp-iat(수명 1800초)가 요청한 값 그대로다. 기본 토큰은 API 서버에 내미는 열쇠이고, 이 토큰은 billing 서비스만 받아 준다. sub 는 system:serviceaccount:네임스페이스:서비스 어카운트 이름이다''',
})

if __name__ == '__main__':
    preview(b)
