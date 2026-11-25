import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 720: Pod 수명주기·보안·네트워크 정책 손연습 4 (단원 61 채우기).
# 겹침 점검(기존 k8s 터미널 퀘스트 전부 + 선택형·채우기·순서 제목 + 형제 파일 set64x~set71x 대조):
#  - 481/632/670/701/646: runAsUser·readOnlyRootFilesystem 켜기·drop ALL·add·CapEff·fsGroup·sysctl·restricted·privileged/hostPath/hostNetwork 거부·deny-all·ipBlock·egress+DNS·endPort·포트 이름·정책 걸림 읽기
#    → 이 세트는 "읽기 전용을 켠 뒤 앱이 죽는 것을 고치기" 쪽만 다룬다(481 은 플래그만 켰다).
#  - 496(shareProcessNamespace)·633(debug --copy-to)·492(finalizer)·423(finalizer 퀴즈)·683(토큰 마운트)·632(PodSecurity 거부): 모두 뺐다.
#  - 654(성급한 liveness)·339/23(readiness 파일·경로 오타)·493(exec readiness 설계): 점검 명령이 "느려서" 시간 안에 못 끝나는 경우(timeoutSeconds)는 없었다.
#  - 351(LimitRange 상한 초과)·714(쿼터가 막은 생성): requests 만 적었을 때 LimitRange 의 기본 limit 이 requests 보다 작아져 거부되는 경우는 없었다.
#  - 130(Evicted 퀴즈)·170(OOMKilled): emptyDir sizeLimit 초과로 쫓겨난(Evicted) Pod 를 직접 겪고 정리하는 실습은 없었다.
#  - 481/670/701/646: NetworkPolicy 는 만들기·읽기였다. 이미 걸린 정책의 라벨·포트 어긋남 고치기, 빈 podSelector 의 범위, policyTypes 기본값 함정은 없었다.
# 이 세트의 새 각도:
#  1 읽기 전용 루트에서 nginx 가 죽는다 → 로그가 가리키는 경로마다 쓰기 가능한 임시 공간을 붙이기(읽기 전용은 유지)
#  2 허용 정책이 있는데도 막히는 이유: from 라벨 오타 + 포트 불일치(실제로 열린 포트와 대조)
#  3 같은 네임스페이스 Pod 에게만 열기: 빈 podSelector(namespaceSelector 와의 차이)
#  4 emptyDir sizeLimit 을 넘겨 쫓겨난 Pod: 이벤트로 이름 확인, 한도 고치기, Failed Pod 정리(field-selector)
#  5 requests 만 크게 적으면 LimitRange 기본 limit 이 더 작아 거부된다
#  6 exec 점검이 timeoutSeconds(기본 1초)보다 오래 걸려 Ready 가 안 된다
#  7 egress 만 적은 정책은 policyTypes 를 안 적으면 Ingress 도 격리한다
# NetworkPolicy 는 로컬 CNI 에서 강제되는지 보장할 수 없어 오브젝트 스펙만 채점한다(2번은 라벨 셀렉터를 실제 Pod 에 대어 보고, 포트는 backend 가 실제로 LISTEN 하는 포트와 대조한다).
# 퀴즈: NetworkPolicy 와 port-forward(로컬 k3d 에서 정책이 걸린 Pod 에 port-forward 가 통하는 것을 확인함), emptyDir 한도 필드, 쫓겨나는 과정 순서. 기존 퀴즈 제목과 겹치지 않음.
# 샌드박스: 학습자는 edit 역할, PodSecurity baseline, 쿼터(pods 12·requests.cpu 2 등)와 LimitRange etude-limits(기본 limit cpu 500m·memory 256Mi, max cpu 1·memory 1Gi) 가 있다.
# 4번은 kubelet 의 볼륨 사용량 집계 주기(1분) 때문에 쫓겨나기까지 1분쯤 걸려, 설명에 기다리라고 적었다. 채점 쪽은 기다리지 않는다.
# 학습자 셸의 기본 네임스페이스는 세션 네임스페이스($NS)다. 체크는 -n "$NS" 를 붙여 확실히 본다.

K = 'kubectl -n "$NS"'
CLEAN = ("rm -rf /tmp/*.txt /tmp/*.yaml /tmp/.t4start; "
         + K + " delete deployment,networkpolicy --all --ignore-not-found --wait=false >/dev/null 2>&1; "
         "for i in $(seq 1 40); do " + K + " delete pod --all --grace-period=1 --wait=false >/dev/null 2>&1; "
         "[ -z \"$(" + K + " get pod -o name 2>/dev/null)\" ] && break; sleep 1; done")
S0 = CLEAN + "\ntrue"

DJ = lambda name, path: f"kubectl get deployment {name} -n \"$NS\" -o jsonpath='{{{path}}}' 2>/dev/null"
PODJ = lambda pod, path: f"kubectl get pod {pod} -n \"$NS\" -o jsonpath='{{{path}}}' 2>/dev/null"
NPJ = lambda name, path: f"kubectl get networkpolicy {name} -n \"$NS\" -o jsonpath='{{{path}}}' 2>/dev/null"
SELSED = "sed 's/[{}\"]//g; s/:/=/g'"


def DEPLOY_READY(name):
    return ('ok=1; for i in 1 2 3 4 5 6 7 8; do if [ "$(' + DJ(name, '.spec.replicas} {.status.replicas} {.status.updatedReplicas} {.status.readyReplicas')
            + ')" = "1 1 1 1" ]; then ok=0; break; fi; sleep 1; done; [ $ok = 0 ]')


# ---------------------------------------------------------------- 1. 읽기 전용 루트에서 죽는 nginx
SITE_YAML = """cat > /tmp/site.yaml <<'EOF'
apiVersion: apps/v1
kind: Deployment
metadata:
  name: site
spec:
  replicas: 1
  selector:
    matchLabels:
      app: site
  template:
    metadata:
      labels:
        app: site
    spec:
      containers:
      - name: web
        image: nginx
        ports:
        - containerPort: 80
        securityContext:
          readOnlyRootFilesystem: true
        readinessProbe:
          httpGet:
            path: /
            port: 80
          periodSeconds: 2
EOF
"""
SITE = (CLEAN + "\n" + SITE_YAML + K + " apply -f /tmp/site.yaml >/dev/null 2>&1\n"
        "for i in $(seq 1 40); do n=\"$(" + K + " get pod -l app=site -o jsonpath='{.items[0].status.containerStatuses[0].restartCount}' 2>/dev/null)\"; "
        "[ -n \"$n\" ] && [ \"$n\" -ge 1 ] && break; sleep 1; done\ntrue")

SITE_HASH = 'kubectl get replicaset -n "$NS" -l app=site -o jsonpath=\'{range .items[?(@.status.readyReplicas==1)]}{.metadata.labels.pod-template-hash}{end}\' 2>/dev/null'
SITE_VOLMOUNTS = DJ('site', '.spec.template.spec.containers[0].volumeMounts[*].name')

# ---------------------------------------------------------------- 2. 허용 정책이 안 먹는 이유
POLICY_PODS = """kubectl apply -n "$NS" -f - <<'EOF' >/dev/null
apiVersion: v1
kind: Pod
metadata:
  name: backend
  labels:
    app: backend
spec:
  terminationGracePeriodSeconds: 1
  containers:
  - name: web
    image: nginx
    ports:
    - containerPort: 80
---
apiVersion: v1
kind: Pod
metadata:
  name: frontend
  labels:
    app: frontend
spec:
  terminationGracePeriodSeconds: 1
  containers:
  - name: client
    image: busybox
    command: ["sh", "-c", "sleep 3600"]
---
apiVersion: v1
kind: Pod
metadata:
  name: stranger
  labels:
    app: stranger
spec:
  terminationGracePeriodSeconds: 1
  containers:
  - name: client
    image: busybox
    command: ["sh", "-c", "sleep 3600"]
---
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: default-deny
spec:
  podSelector: {}
  policyTypes:
  - Ingress
---
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: allow-frontend
spec:
  podSelector:
    matchLabels:
      app: backend
  policyTypes:
  - Ingress
  ingress:
  - from:
    - podSelector:
        matchLabels:
          app: front-end
    ports:
    - protocol: TCP
      port: 8080
EOF
kubectl wait --for=condition=ready pod/backend pod/frontend pod/stranger -n "$NS" --timeout=60s >/dev/null 2>&1
"""
POLICY = CLEAN + "\n" + POLICY_PODS + "true"

SRC_SEL = NPJ('allow-frontend', '.spec.ingress[0].from[0].podSelector.matchLabels') + ' | ' + SELSED
TGT_SEL = NPJ('allow-frontend', '.spec.podSelector.matchLabels') + ' | ' + SELSED
LISTEN = ('kubectl exec backend -n "$NS" -- cat /proc/net/tcp /proc/net/tcp6 2>/dev/null')

# ---------------------------------------------------------------- 3. 같은 네임스페이스만


# ---------------------------------------------------------------- 4. 쫓겨난 Pod
COLLECTOR_YAML = """cat > /tmp/collector.yaml <<'EOF'
apiVersion: apps/v1
kind: Deployment
metadata:
  name: collector
spec:
  replicas: 1
  selector:
    matchLabels:
      app: collector
  template:
    metadata:
      labels:
        app: collector
    spec:
      terminationGracePeriodSeconds: 5
      containers:
      - name: app
        image: busybox
        command: ["sh", "-c", "dd if=/dev/zero of=/scratch/data bs=1M count=50 2>/dev/null; echo wrote; sleep 3600"]
        volumeMounts:
        - name: scratch
          mountPath: /scratch
      volumes:
      - name: scratch
        emptyDir:
          sizeLimit: 20Mi
EOF
"""
COLLECTOR = CLEAN + "\n" + COLLECTOR_YAML + "date -u +%Y-%m-%dT%H:%M:%SZ > /tmp/.t4start\n" + K + " apply -f /tmp/collector.yaml >/dev/null 2>&1\ntrue"
EVICT_EV = ('n="$(tr -d "[:space:]" < /tmp/evicted.txt 2>/dev/null)"; s="$(cat /tmp/.t4start 2>/dev/null)"; [ -n "$n" ] && [ -n "$s" ] && '
            'kubectl get events -n "$NS" --field-selector reason=Evicted -o jsonpath=\'{range .items[*]}{.involvedObject.name} {.metadata.creationTimestamp}{"\\n"}{end}\' 2>/dev/null '
            '| awk -v n="$n" -v s="$s" \'$1==n && $2>=s{f=1} END{exit !f}\'')
SIZELIMIT = DJ('collector', '.spec.template.spec.volumes[*].emptyDir.sizeLimit')

# ---------------------------------------------------------------- 5. requests 만 적은 Pod
HEAVY = CLEAN + """
cat > /tmp/heavy.yaml <<'EOF'
apiVersion: v1
kind: Pod
metadata:
  name: heavy
spec:
  terminationGracePeriodSeconds: 1
  containers:
  - name: app
    image: nginx
    resources:
      requests:
        cpu: 800m
        memory: 128Mi
EOF
true"""
MILLI = ('awk -v v="$x" \'BEGIN{ if (v == "") {print -1} else if (v ~ /m$/) {sub(/m$/,"",v); print v+0} else {print v*1000} }\'')

# ---------------------------------------------------------------- 6. 느린 점검 명령
REPORTER_YAML = """cat > /tmp/reporter.yaml <<'EOF'
apiVersion: apps/v1
kind: Deployment
metadata:
  name: reporter
spec:
  replicas: 1
  selector:
    matchLabels:
      app: reporter
  template:
    metadata:
      labels:
        app: reporter
    spec:
      terminationGracePeriodSeconds: 1
      containers:
      - name: app
        image: busybox
        command: ["sh", "-c", "sleep 3600"]
        readinessProbe:
          exec:
            command: ["sh", "-c", "sleep 2; echo ok"]
          periodSeconds: 5
EOF
"""
REPORTER = (CLEAN + "\n" + REPORTER_YAML + K + " apply -f /tmp/reporter.yaml >/dev/null 2>&1\n"
            "for i in $(seq 1 30); do " + K + " get events --field-selector reason=Unhealthy -o jsonpath='{.items[*].message}' 2>/dev/null | grep -q 'timed out' && break; sleep 1; done\ntrue")

# ---------------------------------------------------------------- 7. policyTypes 기본값
EGRESS_YAML = """cat > /tmp/api-egress.yaml <<'EOF'
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: api-egress
spec:
  podSelector:
    matchLabels:
      app: api
  egress:
  - to:
    - podSelector:
        matchLabels:
          app: cache
    ports:
    - protocol: TCP
      port: 6379
EOF
"""
EGRESS = CLEAN + "\n" + EGRESS_YAML + K + " apply -f /tmp/api-egress.yaml >/dev/null 2>&1\ntrue"
EGRESS_RULES = ('kubectl get networkpolicy api-egress -n "$NS" -o jsonpath=\'{range .spec.egress[*]}{range .to[*]}{.podSelector.matchLabels.app}{.namespaceSelector}{.ipBlock}{end}|{range .ports[*]}{.port}/{.protocol}{end}{"\\n"}{end}\' 2>/dev/null')

b = SetBuilder(720, 'Pod 수명주기·보안·네트워크 정책 손연습 4: 읽기 전용 루트 고치기, 허용 정책이 막히는 이유, 같은 네임스페이스만 허용, 쫓겨난 Pod, requests 와 기본 limit 충돌, 느린 점검 명령, policyTypes 기본값',
               'Pod 를 안전하게 돌리면서 생기는 문제를 직접 고칩니다. 루트 파일시스템을 읽기 전용으로 잠갔더니 죽는 웹서버 고치기, 허용 정책을 걸었는데도 막히는 이유(라벨과 포트) 찾기, 같은 네임스페이스의 Pod 에게만 열기, 임시 볼륨 한도를 넘겨 쫓겨난 Pod 겪고 정리하기, requests 만 적었더니 기본 limit 때문에 거부되는 Pod, 점검 명령이 느려 Ready 가 되지 못하는 Pod, 나가는 접속만 제한하려다 들어오는 접속까지 막은 정책을 해 봅니다. 실습은 `$NS` 네임스페이스에서 합니다.',
               'k8s', 'k8s', 61, 90, '🛡️',
               [{"title": "Pod 와 컨테이너의 보안 컨텍스트", "url": "https://kubernetes.io/docs/tasks/configure-pod-container/security-context/"}, {"title": "Pod 의 라이프사이클", "url": "https://kubernetes.io/docs/concepts/workloads/pods/pod-lifecycle/"}, {"title": "NetworkPolicy", "url": "https://kubernetes.io/docs/concepts/services-networking/network-policies/"}, {"title": "LimitRange", "url": "https://kubernetes.io/docs/concepts/policy/limit-range/"}, {"title": "Liveness, Readiness, Startup 프로브 설정", "url": "https://kubernetes.io/docs/tasks/configure-pod-container/configure-liveness-readiness-startup-probes/"}], 720)

# 1
b.nt('읽기 전용 루트에서 죽는 웹서버 고치기',
     '`/tmp/site.yaml` 의 Deployment `site`(nginx 1개)는 보안을 위해 컨테이너의 루트 파일시스템을 읽기 전용으로 잠가 두었는데, Pod 가 계속 죽고 다시 시작합니다. (`kubectl get pods` 로 확인하세요)\n\n루트 파일시스템은 **계속 읽기 전용**으로 둔 채, 앱이 실제로 쓰는 곳에만 쓰기 가능한 공간을 붙여 `site` 를 Ready 로 만드세요. 한 번 고쳐도 다른 곳에서 또 막힐 수 있으니, 새 Pod 가 한 번도 죽지 않고 Ready 가 될 때까지 확인합니다.\n\n노드의 디렉터리를 가져다 붙이는 방법은 쓸 수 없고, 이미지와 readinessProbe 는 그대로 둡니다.',
     '컨테이너 로그의 마지막 오류가 어느 경로에 쓰지 못했는지 알려 줍니다. 그 경로마다 Pod 와 함께 사라지는 임시 공간을 붙이세요. 한 번에 안 풀리면 새 Pod 의 로그를 다시 보세요.',
     "kubectl logs deploy/site -n $NS | tail -3\ncat > /tmp/site.yaml <<'EOF'\napiVersion: apps/v1\nkind: Deployment\nmetadata:\n  name: site\nspec:\n  replicas: 1\n  selector:\n    matchLabels:\n      app: site\n  template:\n    metadata:\n      labels:\n        app: site\n    spec:\n      containers:\n      - name: web\n        image: nginx\n        ports:\n        - containerPort: 80\n        securityContext:\n          readOnlyRootFilesystem: true\n        readinessProbe:\n          httpGet:\n            path: /\n            port: 80\n          periodSeconds: 2\n        volumeMounts:\n        - name: cache\n          mountPath: /var/cache/nginx\n        - name: run\n          mountPath: /var/run\n      volumes:\n      - name: cache\n        emptyDir: {}\n      - name: run\n        emptyDir: {}\nEOF\nkubectl apply -n $NS -f /tmp/site.yaml\nkubectl rollout status deploy/site -n $NS --timeout=120s\n\n# 처음 로그는 /var/cache/nginx 에 쓰지 못한다고 한다. 거기에 임시 볼륨을 붙이면 이번에는 /run/nginx.pid(/var/run)에서 막힌다. 두 곳을 모두 붙이면 뜬다. 루트는 읽기 전용 그대로라 다른 곳에는 쓸 수 없다",
     SITE, [chk('Deployment 가 새 설정으로 모두 준비됐다', DEPLOY_READY('site')),
            chk('루트 파일시스템은 읽기 전용 설정 그대로다', '[ "$(' + DJ('site', '.spec.template.spec.containers[0].securityContext.readOnlyRootFilesystem') + ')" = true ]'),
            chk('실제로 루트에는 쓸 수 없다', 'p="$(kubectl get pod -n "$NS" -l "app=site,pod-template-hash=$(' + SITE_HASH + ')" -o jsonpath=\'{.items[0].metadata.name}\' 2>/dev/null)"; [ -n "$p" ] && [ "$(kubectl exec "$p" -n "$NS" -- sh -c \'touch /etc/rw-test 2>/dev/null && echo rw || echo ro\' 2>/dev/null)" = ro ]'),
            chk('쓰기 위해 붙인 공간은 노드 디스크가 아닌 Pod 전용 임시 공간이다', 'm="$(' + SITE_VOLMOUNTS + ')"; [ -n "$m" ] && for n in $m; do [ -n "$(kubectl get deployment site -n "$NS" -o jsonpath="{.spec.template.spec.volumes[?(@.name==\\"$n\\")].emptyDir}" 2>/dev/null)" ] || exit 1; done'),
            chk('이미지와 점검 설정은 그대로다', '[ "$(' + DJ('site', '.spec.template.spec.containers[0].image') + ')" = nginx ] && [ "$(' + DJ('site', '.spec.template.spec.containers[0].readinessProbe.httpGet.port') + ')" = 80 ]'),
            chk('새 Pod 가 한 번도 죽지 않았다', '[ "$(kubectl get pod -n "$NS" -l "app=site,pod-template-hash=$(' + SITE_HASH + ')" -o jsonpath=\'{range .items[*]}{.status.containerStatuses[0].restartCount}{end}\' 2>/dev/null)" = 0 ]')])

# 2
b.nt('허용 정책을 걸었는데도 막히는 이유 찾기',
     '`frontend` Pod 가 `backend` Pod 의 웹 서비스에 접속할 수 있어야 합니다. 이 네임스페이스에는 정책이 둘 있습니다. `default-deny`(들어오는 접속을 기본으로 모두 막음)와 `allow-frontend`(frontend 를 들여보내려고 만든 허용 정책)입니다. 그런데 허용 정책을 걸고도 접속이 안 된다는 제보입니다.\n\n`allow-frontend` 를 읽고 **잘못된 곳을 모두** 고치세요. 고친 뒤에는 frontend 만 backend 의 웹 포트로 들어올 수 있고, `stranger` Pod 는 계속 막혀야 합니다. `default-deny` 는 지우지 않습니다.\n\n(이 환경에서 트래픽이 실제로 막히는지는 채점하지 않고 정책의 내용을 Pod 와 대조해 봅니다. 라벨은 `matchLabels` 로 적으세요)',
     '정책의 대상과 허용 대상은 라벨로 Pod 를 고르고, 포트는 받는 쪽 Pod 가 실제로 여는 포트여야 합니다. describe 로 정책을 읽고 Pod 의 라벨과 포트를 나란히 대조하세요.',
     "kubectl describe networkpolicy allow-frontend -n $NS\nkubectl get pod -n $NS --show-labels\nkubectl get pod backend -n $NS -o jsonpath='{.spec.containers[0].ports[0].containerPort}'; echo\nkubectl patch networkpolicy allow-frontend -n $NS --type=json -p '[{\"op\":\"replace\",\"path\":\"/spec/ingress/0/from/0/podSelector/matchLabels/app\",\"value\":\"frontend\"},{\"op\":\"replace\",\"path\":\"/spec/ingress/0/ports/0/port\",\"value\":80}]'\nkubectl describe networkpolicy allow-frontend -n $NS\n\n# 허용 대상 라벨이 app=front-end 로 오타였고(frontend 가 맞다), 포트도 nginx 가 여는 80 이 아니라 8080 이었다. 둘 다 맞아야 열린다. default-deny 를 지우면 stranger 도 들어오니 지우지 않는다",
     POLICY, [chk('두 정책이 그대로 있고 기본 거부는 건드리지 않았다', '[ "$(kubectl get networkpolicy -n "$NS" -o name 2>/dev/null | wc -l | tr -d " ")" = 2 ] && [ "$(' + NPJ('default-deny', '.spec.podSelector') + ')" = "{}" ] && [ -z "$(' + NPJ('default-deny', '.spec.ingress') + ')" ] && [ "$(' + NPJ('default-deny', '.spec.policyTypes[*]') + ')" = Ingress ]'),
              chk('허용 정책이 고르는 대상은 backend 하나다', 't="$(' + TGT_SEL + ')"; [ -n "$t" ] && [ "$(kubectl get pod -n "$NS" -l "$t" -o name 2>/dev/null)" = pod/backend ]'),
              chk('허용하는 쪽은 frontend 하나만 고른다', '[ "$(kubectl get networkpolicy allow-frontend -n "$NS" -o jsonpath=\'{range .spec.ingress[*].from[*]}x{end}\' 2>/dev/null)" = x ] && s="$(' + SRC_SEL + ')" && [ -n "$s" ] && [ "$(kubectl get pod -n "$NS" -l "$s" -o name 2>/dev/null)" = pod/frontend ]'),
              chk('Pod 선택 말고 다른 곳(IP 대역·다른 네임스페이스)은 열지 않는다', '[ -z "$(' + NPJ('allow-frontend', '.spec.ingress[0].from[0].ipBlock') + ')" ] && { ns="$(' + NPJ('allow-frontend', '.spec.ingress[0].from[0].namespaceSelector.matchLabels') + ' | ' + SELSED + ')"; [ -z "$ns" ] || [ "$ns" = "kubernetes.io/metadata.name=$NS" ]; }'),
              chk('허용 포트는 backend 가 실제로 여는 포트 하나다', '[ "$(kubectl get networkpolicy allow-frontend -n "$NS" -o jsonpath=\'{range .spec.ingress[*].ports[*]}x{end}\' 2>/dev/null)" = x ] && pr="$(' + NPJ('allow-frontend', '.spec.ingress[0].ports[0].protocol') + ')" && { [ -z "$pr" ] || [ "$pr" = TCP ]; } && p="$(' + NPJ('allow-frontend', '.spec.ingress[0].ports[0].port') + ')" && h="$(printf "%04X" "$p" 2>/dev/null)" && [ -n "$h" ] && ' + LISTEN + ' | grep -Eq " [0-9A-F]+:$h [0-9A-F]+:[0-9A-F]+ 0A "')])

# 3
b.nt('같은 네임스페이스의 Pod 에게만 열기',
     'NetworkPolicy `same-ns` 를 만드세요.\n\n- 이 네임스페이스의 **모든 Pod** 가 대상이다. 종류는 들어오는 접속(Ingress)\n- 허용: **이 네임스페이스 안의 Pod** 에서 오는 접속만. 다른 네임스페이스의 Pod 나 바깥에서 오는 접속은 허용하지 않는다\n- 포트는 가리지 않는다\n\n(정책의 내용을 채점합니다. 대상과 허용 쪽 모두 **전체를 뜻하는 선택자** 를 쓰는데, 어떤 종류의 선택자를 쓰느냐에 따라 범위가 달라집니다)',
     '선택자를 비워 두면 "전부"를 뜻합니다. 허용하는 쪽에 Pod 선택자와 네임스페이스 선택자 중 무엇을 쓰느냐에 따라 "같은 네임스페이스의 모든 Pod" 인지 "클러스터의 모든 Pod" 인지가 갈립니다.',
     "cat > /tmp/same-ns.yaml <<'EOF'\napiVersion: networking.k8s.io/v1\nkind: NetworkPolicy\nmetadata:\n  name: same-ns\nspec:\n  podSelector: {}\n  policyTypes:\n  - Ingress\n  ingress:\n  - from:\n    - podSelector: {}\nEOF\nkubectl apply -n $NS -f /tmp/same-ns.yaml\nkubectl describe networkpolicy same-ns -n $NS\n\n# from 에 podSelector: {} 만 쓰면 정책이 속한 네임스페이스의 모든 Pod 다. namespaceSelector: {} 를 쓰면 모든 네임스페이스의 Pod, from 항목 자체를 비우면(- {}) 어디서 오든 허용이다",
     S0, [chk('모든 Pod 를 고르고 들어오는 방향만 다룬다', '[ "$(' + NPJ('same-ns', '.spec.podSelector') + ')" = "{}" ] && [ "$(' + NPJ('same-ns', '.spec.policyTypes[*]') + ')" = Ingress ]'),
          chk('허용 규칙이 하나이고 허용 대상도 하나다', '[ "$(kubectl get networkpolicy same-ns -n "$NS" -o jsonpath=\'{range .spec.ingress[*]}r{range .from[*]}x{end}{end}\' 2>/dev/null)" = rx ]'),
          chk('허용 대상은 이 네임스페이스의 모든 Pod 다', '[ "$(' + NPJ('same-ns', '.spec.ingress[0].from[0].podSelector') + ')" = "{}" ]'),
          chk('다른 네임스페이스나 IP 대역은 열지 않는다', '[ -z "$(' + NPJ('same-ns', '.spec.ingress[0].from[0].namespaceSelector') + ')" ] && [ -z "$(' + NPJ('same-ns', '.spec.ingress[0].from[0].ipBlock') + ')" ]'),
          chk('포트를 따로 가리지 않는다', '[ -z "$(' + NPJ('same-ns', '.spec.ingress[0].ports') + ')" ]')])

# 4
b.nt('한도를 넘겨 쫓겨난 Pod 겪고 정리하기',
     'Deployment `collector`(`/tmp/collector.yaml`)의 앱은 시작하자마자 임시 볼륨 `/scratch` 에 50MiB 를 쓰고 쉽니다. 이 볼륨에는 크기 한도가 걸려 있습니다. 적용한 지 **1분쯤 지나면** Pod 가 쫓겨나고 새 Pod 가 만들어집니다. (`kubectl get pods -w` 로 지켜보세요)\n\n쫓겨난 Pod 를 직접 확인한 뒤 다음을 하세요.\n\n1. 쫓겨난 Pod 의 이름을 `/tmp/evicted.txt` 에 저장한다. 사유와 메시지도 읽어 본다\n2. 한도는 두되 앱이 쓰는 양을 감당하도록 Deployment 를 고쳐, Pod 1개가 Ready 로 계속 돌게 한다. 앱의 명령은 바꾸지 않는다\n3. 쫓겨나서 남아 있는 Pod 를 모두 지운다. 돌고 있는 정상 Pod 는 지우면 안 된다',
     '쫓겨난 Pod 는 목록에서 Error 나 비슷한 상태로 남아 있고, describe 나 jsonpath 로 status 의 이유와 메시지를 읽을 수 있습니다. 끝난 Pod 를 한꺼번에 고를 때는 단계(phase)를 기준으로 골라 보세요.',
     "for i in $(seq 1 120); do p=$(kubectl get pod -n $NS -l app=collector --field-selector=status.phase=Failed -o jsonpath='{.items[0].metadata.name}' 2>/dev/null); [ -n \"$p\" ] && break; sleep 2; done\nkubectl get pod $p -n $NS -o jsonpath='{.status.reason}: {.status.message}{\"\\n\"}'\necho $p > /tmp/evicted.txt\nsed -i 's/sizeLimit: 20Mi/sizeLimit: 100Mi/' /tmp/collector.yaml\nkubectl apply -n $NS -f /tmp/collector.yaml\nkubectl rollout status deploy/collector -n $NS --timeout=120s\nkubectl delete pod -n $NS --field-selector=status.phase=Failed\nkubectl get pods -n $NS\n\n# 사유는 Evicted, 메시지는 'Usage of EmptyDir volume \"scratch\" exceeds the limit \"20Mi\"' 다. kubelet 이 볼륨 사용량을 1분 간격으로 모아서 쫓아내기까지 시간이 걸린다. 쫓겨난 Pod 는 Failed 로 남아 목록을 어지럽히므로 phase=Failed 로 골라 지운다",
     COLLECTOR, [chk('쫓겨난 Pod 의 이름을 저장했다', EVICT_EV),
                 chk('Deployment 가 새 설정으로 Pod 1개를 Ready 로 돌린다', DEPLOY_READY('collector')),
                 chk('볼륨 한도는 두되 앱이 쓰는 양보다 크다', 'v="$(' + SIZELIMIT + ')"; [ -n "$v" ] && awk -v v="$v" \'BEGIN{n=v+0; u=v; sub(/^[0-9.]+/,"",u); m=1; if(u=="Ki")m=1024; else if(u=="Mi")m=1048576; else if(u=="Gi")m=1073741824; else if(u=="K"||u=="k")m=1000; else if(u=="M")m=1000000; else if(u=="G")m=1000000000; exit !(n*m>=60*1048576)}\''),
                 chk('앱의 명령은 그대로다', DJ('collector', '.spec.template.spec.containers[0].command[2]') + ' | grep -q "count=50"'),
                 chk('쫓겨나서 남은 Pod 가 없다', '[ -z "$(kubectl get pod -n "$NS" --field-selector=status.phase=Failed -o name 2>/dev/null)" ]')])

# 5
b.nt('requests 만 적었더니 거부되는 Pod',
     '`/tmp/heavy.yaml` 의 Pod `heavy` 는 CPU 를 0.8 코어(`800m`)는 **요청해야** 하는 앱입니다. 그런데 `kubectl apply -f /tmp/heavy.yaml` 이 거부됩니다. 오류 메시지를 읽고 고쳐서 Pod 를 Ready 로 만드세요.\n\n요청량(`requests`)을 줄여서 피하면 안 됩니다. 이 네임스페이스에서는 컨테이너 하나가 쓸 수 있는 CPU 가 최대 1코어로 정해져 있습니다.',
     '오류가 말하는 "cpu limit" 은 내가 적지 않았는데 어디서 온 값일까요? 이 네임스페이스에서 기본값을 채워 넣는 객체를 읽어 보세요.',
     "kubectl apply -n $NS -f /tmp/heavy.yaml\nkubectl get limitrange etude-limits -n $NS -o yaml | grep -A8 limits:\ncat > /tmp/heavy.yaml <<'EOF'\napiVersion: v1\nkind: Pod\nmetadata:\n  name: heavy\nspec:\n  terminationGracePeriodSeconds: 1\n  containers:\n  - name: app\n    image: nginx\n    resources:\n      requests:\n        cpu: 800m\n        memory: 128Mi\n      limits:\n        cpu: 900m\n        memory: 256Mi\nEOF\nkubectl apply -n $NS -f /tmp/heavy.yaml\nkubectl wait --for=condition=ready pod/heavy -n $NS --timeout=120s\n\n# limits 를 안 적으면 LimitRange 가 기본 limit(cpu 500m)을 넣는데, 요청(800m)이 limit 보다 크면 안 되므로 거부된다. limits 를 요청 이상(최대 1코어 이하)으로 직접 적는다",
     HEAVY, [chk('Pod 가 Ready 다', '[ "$(' + PODJ('heavy', '.status.conditions[?(@.type=="Ready")].status') + ')" = True ]'),
             chk('이미지는 그대로다', '[ "$(' + PODJ('heavy', '.spec.containers[0].image') + ')" = nginx ]'),
             chk('CPU 요청량은 줄이지 않았다', '[ "$(' + PODJ('heavy', '.spec.containers[0].resources.requests.cpu') + ')" = 800m ]'),
             chk('CPU 한도를 직접 정했고 요청 이상 1코어 이하다', 'x="$(' + PODJ('heavy', '.spec.containers[0].resources.limits.cpu') + ')"; m="$(' + MILLI + ')"; [ "$m" -ge 800 ] && [ "$m" -le 1000 ]')])

# 6
b.nt('점검 명령이 느려서 Ready 가 되지 못하는 Pod',
     '`/tmp/reporter.yaml` 의 Deployment `reporter` 는 readinessProbe 로 **명령을 실행**해서 준비 여부를 봅니다. 점검 명령은 일부러 시간이 걸리는 무거운 검사(`sleep 2` 를 포함)이고, 명령 자체는 문제없이 끝납니다. 그런데 Pod 가 계속 `0/1` 입니다.\n\n원인을 찾아 Deployment 를 고쳐 `1/1` 로 만드세요. 점검 명령의 내용은 그대로 두고, 프로브를 지우거나 다른 종류로 바꾸면 안 됩니다.',
     'describe 의 Events 에서 `Readiness probe failed` 뒤에 붙은 문구를 읽으세요. 프로브에는 "얼마나 기다릴지"를 정하는 필드가 따로 있습니다.',
     "kubectl describe pod -n $NS -l app=reporter | grep -i 'probe failed'\ncat > /tmp/reporter.yaml <<'EOF'\napiVersion: apps/v1\nkind: Deployment\nmetadata:\n  name: reporter\nspec:\n  replicas: 1\n  selector:\n    matchLabels:\n      app: reporter\n  template:\n    metadata:\n      labels:\n        app: reporter\n    spec:\n      terminationGracePeriodSeconds: 1\n      containers:\n      - name: app\n        image: busybox\n        command: [\"sh\", \"-c\", \"sleep 3600\"]\n        readinessProbe:\n          exec:\n            command: [\"sh\", \"-c\", \"sleep 2; echo ok\"]\n          periodSeconds: 5\n          timeoutSeconds: 5\nEOF\nkubectl apply -n $NS -f /tmp/reporter.yaml\nkubectl rollout status deploy/reporter -n $NS --timeout=120s\n\n# 이벤트에 'command timed out ... after 1s' 라고 나온다. 프로브의 timeoutSeconds 기본값은 1초라, 2초 걸리는 점검은 명령이 성공해도 시간 초과로 실패로 센다. timeoutSeconds 를 점검 시간보다 크게 늘린다(period 보다 길어도 되지만 보통은 맞춘다)",
     REPORTER, [chk('Deployment 가 새 설정으로 모두 준비됐다', DEPLOY_READY('reporter')),
                chk('점검은 여전히 같은 명령을 실행하는 방식이다', DJ('reporter', '.spec.template.spec.containers[0].readinessProbe.exec.command[2]') + ' | grep -q "sleep 2"'),
                chk('점검에 주는 시간이 명령이 걸리는 시간보다 길다', 't="$(' + DJ('reporter', '.spec.template.spec.containers[0].readinessProbe.timeoutSeconds') + ')"; [ -n "$t" ] && [ "$t" -ge 3 ] 2>/dev/null')])

# 7
b.nt('나가는 것만 제한했는데 들어오는 접속까지 막힌 정책',
     '`/tmp/api-egress.yaml` 의 NetworkPolicy `api-egress` 는 `app=api` Pod 가 **나갈 수 있는 곳**을 `app=cache` Pod 의 TCP 6379 로만 제한하려고 만든 것입니다. 이미 적용돼 있습니다. 그런데 이 정책을 걸고 나서 **다른 Pod 가 api 에 접속하지 못한다**는 제보가 들어왔습니다.\n\n원인을 찾아 정책을 고치세요. api 가 나갈 수 있는 곳의 제한(cache 6379)은 그대로 유지하고, 들어오는 접속은 이 정책 때문에 막히지 않게 합니다.',
     '`kubectl describe networkpolicy` 의 Policy Types 줄을 보세요. 정책이 어느 방향을 다룰지는 규칙을 적은 방향만이 아니라 정책이 정하는 필드로도 정해집니다.',
     "kubectl describe networkpolicy api-egress -n $NS\ncat > /tmp/api-egress.yaml <<'EOF'\napiVersion: networking.k8s.io/v1\nkind: NetworkPolicy\nmetadata:\n  name: api-egress\nspec:\n  podSelector:\n    matchLabels:\n      app: api\n  policyTypes:\n  - Egress\n  egress:\n  - to:\n    - podSelector:\n        matchLabels:\n          app: cache\n    ports:\n    - protocol: TCP\n      port: 6379\nEOF\nkubectl apply -n $NS -f /tmp/api-egress.yaml\nkubectl describe networkpolicy api-egress -n $NS | grep -i 'policy types'\n\n# policyTypes 를 적지 않으면 Ingress 는 항상, Egress 는 egress 규칙이 있을 때 들어간다. 그래서 egress 만 적은 정책도 api 의 들어오는 접속을 모두 격리(허용 규칙 없음)한다. 나가는 방향만 다루려면 policyTypes: [Egress] 를 명시한다",
     EGRESS, [chk('정책이 고르는 대상은 그대로 api 다', '[ "$(' + NPJ('api-egress', '.spec.podSelector.matchLabels.app') + ')" = api ]'),
              chk('이 정책은 들어오는 접속을 막지 않는다', 't="$(' + NPJ('api-egress', '.spec.policyTypes[*]') + ')"; [ "$t" = Egress ] || { [ "$t" = "Ingress Egress" ] && [ "$(kubectl get networkpolicy api-egress -n "$NS" -o jsonpath=\'{range .spec.ingress[*]}x{end}\' 2>/dev/null)" = x ] && [ "$(' + NPJ('api-egress', '.spec.ingress[0]') + ')" = "{}" ]; }'),
              chk('나가는 규칙은 cache 의 6379 하나뿐이다', '[ "$(' + EGRESS_RULES + ')" = "cache|6379/TCP" ]')])

# 8
b.choice('NetworkPolicy 와 port-forward',
         '`app=db` Pod 에 들어오는 접속을 모두 막는 NetworkPolicy(Ingress, 허용 규칙 없음)가 걸려 있습니다. 이때 내 PC 에서 `kubectl port-forward pod/db 5432:5432` 로 접속하면 어떻게 될까요?',
         '정책이 다루는 트래픽이 어디서 어디로 가는 것인지, port-forward 는 어떤 길로 Pod 에 닿는지 떠올려 보세요.',
         ['정책이 들어오는 접속을 모두 막으므로 거부된다', '허용 규칙을 정책에 더해 주어야만 접속이 가능하다', '접속된다. Pod 사이 트래픽이 아니라서 정책이 걸러 내지 않는다', 'API 서버가 있는 노드에서 오는 접속만 허용하면 접속된다'], 2,
         'port-forward 는 API 서버와 kubelet 을 거쳐 Pod 의 네트워크 안으로 터널을 뚫는 방식이라, Pod 에서 Pod 로 오가는 트래픽에 적용되는 NetworkPolicy 가 걸러 내지 않습니다. 그래서 정책이 걸린 Pod 에도 접속되고, 정책이 잘 먹는지 확인하려면 다른 Pod 에서 접속해 봐야 합니다.')

# 9
b.fill('emptyDir 의 크기 한도', '`emptyDir` 볼륨이 쓸 수 있는 크기에 한도를 거는 필드를 채우세요. 이 한도를 넘으면 Pod 가 쫓겨납니다.', 'medium 과 나란히 쓰는 필드입니다.',
       'volumes:\n- name: scratch\n  emptyDir:\n    {0}: 100Mi', ['sizeLimit', 'limit', 'maxSize', 'capacity'], [0],
       '`emptyDir.sizeLimit` 이 임시 볼륨의 크기 한도입니다. 한도를 넘게 쓰면 kubelet 이 Pod 를 Evicted 로 쫓아냅니다. `limit`, `maxSize`, `capacity` 는 emptyDir 에 없는 필드입니다. 컨테이너가 쓰는 임시 공간 전체는 `resources.limits.ephemeral-storage` 로 따로 제한합니다.')

# 10
b.order('쫓겨나는 과정', 'Deployment 가 만든 Pod 가 emptyDir 한도보다 많은 데이터를 써서 쫓겨나고, 서비스가 다시 정상으로 돌아오기까지 일어나는 일입니다. 먼저 일어나는 것부터 순서대로 놓으세요.', '원인이 생기고, 그것을 알아채고, 조치하고, 부족해진 개수를 채우는 흐름입니다.',
        ['ReplicaSet 이 살아 있는 Pod 가 모자란 것을 보고 새 Pod 를 만든다', 'kubelet 이 Pod 를 Failed 로 표시하고 사유를 Evicted 로 남긴다', '새 Pod 가 한도 안에서 문제없이 돌아 Deployment 가 다시 정상이 된다', 'Pod 의 컨테이너가 emptyDir 에 한도보다 많은 데이터를 쓴다', 'kubelet 이 볼륨 사용량을 점검하다 한도 초과를 알아챈다'], [3, 4, 1, 0, 2],
        '컨테이너가 한도보다 많이 쓰면 kubelet 이 주기적인 볼륨 사용량 점검에서 이를 알아채고, Pod 를 Failed 로 만들며 사유를 Evicted 로 남깁니다. 그러면 ReplicaSet 은 살아 있는 Pod 가 모자란 것을 보고 새 Pod 를 만듭니다. 쫓겨난 Pod 는 Failed 로 남고, 원인(한도)을 고치지 않으면 새 Pod 도 같은 일을 겪습니다.')

if __name__ == '__main__':
    preview(b)
