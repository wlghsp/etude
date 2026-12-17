import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 946: k8s 단원 62 실습. 퀴즈 186·303(Service 와 Endpoints 심화) 바로 뒤, 심화 653 앞에 둔다.
# 근거: docs/research/k8s_books_2026-12-03.md 후보 10 (Networking and Kubernetes 4~5장의 "Service 뒤 엔드포인트 목록이 트래픽을 정한다" 관점 참고, 문장은 새로 씀).
# 학습자는 노드의 iptables 를 볼 수 없으므로, kube-proxy 가 읽는 입력(EndpointSlice 의 엔드포인트·ready 조건·포트)을 읽고 결과(실제 요청)를 확인하는 실습으로 만든다.
# 비교한 세트: 227(셀렉터 불일치 하나 고치기), 348(expose·EndpointSlice 개수·헤드리스), 494(sessionAffinity), 653(publishNotReadyAddresses),
#   701(지우는 중인 Pod 의 엔드포인트 조건), externalTrafficPolicy·이름 있는 targetPort 는 기존 세트에 있어 뺐다.
# 새 각도: ① 증상이 같은(응답 없음) Service 셋의 원인을 EndpointSlice 만 보고 가려내기(원인 배치는 실행마다 다름)
#   ② 가려낸 원인대로 셋을 모두 고치기  ③ Pod 를 지우지 않고 트래픽에서만 빼기(ready 조건, 또는 라벨 떼기).
# 이미지는 busybox:1.36 만 쓴다. Pod 는 terminationGracePeriodSeconds 1, CPU 요청 5m.

N = '-n "$NS"'
RES = 'resources: {requests: {cpu: 5m, memory: 8Mi}, limits: {cpu: 50m, memory: 32Mi}}'
CLEAN = ("rm -f /tmp/*.txt /tmp/.s946_*; "
         "kubectl delete deploy,svc,pod --all " + N + " --ignore-not-found --grace-period=1 --wait=true --timeout=90s >/dev/null 2>&1")

CLIENT = f"""cat <<'EOF' | kubectl apply {N} -f - >/dev/null
apiVersion: v1
kind: Pod
metadata: {{name: client, labels: {{role: client}}}}
spec:
  terminationGracePeriodSeconds: 1
  containers:
  - name: main
    image: busybox:1.36
    {RES}
    command: [sh, -c, 'exec sleep 7200']
EOF"""

# 1·2: Service 셋(orders·stock·users)에 원인 셋(셀렉터·준비 검사·포트)을 실행마다 다르게 하나씩 나눠 준다
TRIO = CLEAN + "\n" + CLIENT + f"""
i=0
for c in $(printf 'selector\\nreadiness\\nport\\n' | awk 'BEGIN{{srand()}} {{print rand(), $0}}' | sort | cut -d' ' -f2); do
  i=$((i+1)); n=$(echo orders stock users | cut -d' ' -f$i)
  sel=$n; probe=/tmp/ready; tp=8080
  case $c in selector) sel=$n-api;; readiness) probe=/tmp/healthy;; port) tp=9090;; esac
  cat <<EOF | kubectl apply {N} -f - >/dev/null
apiVersion: apps/v1
kind: Deployment
metadata: {{name: $n}}
spec:
  replicas: 1
  selector: {{matchLabels: {{app: $n}}}}
  template:
    metadata: {{labels: {{app: $n}}}}
    spec:
      terminationGracePeriodSeconds: 1
      containers:
      - name: web
        image: busybox:1.36
        {RES}
        command: [sh, -c, 'mkdir -p /www; echo $n > /www/index.html; touch /tmp/ready; exec httpd -f -p 8080 -h /www']
        ports: [{{containerPort: 8080}}]
        readinessProbe: {{exec: {{command: [cat, $probe]}}, periodSeconds: 1, failureThreshold: 1}}
---
apiVersion: v1
kind: Service
metadata: {{name: $n}}
spec:
  selector: {{app: $sel}}
  ports: [{{port: 80, targetPort: $tp}}]
EOF
done
sleep 2
kubectl wait --for=jsonpath='{{.status.phase}}'=Running pod -l app {N} --timeout=90s >/dev/null 2>&1
kubectl wait --for=condition=Ready pod/client {N} --timeout=90s >/dev/null 2>&1
sleep 3"""

# 원인은 오브젝트 스펙에서 다시 계산한다(정답 파일을 남기지 않는다)
TRUTH = ('for s in orders stock users; do '
         'sel=$(kubectl get svc $s ' + N + ' -o jsonpath=\'{.spec.selector.app}\' 2>/dev/null) || exit 1; '
         'tp=$(kubectl get svc $s ' + N + ' -o jsonpath=\'{.spec.ports[0].targetPort}\' 2>/dev/null) || exit 1; '
         'd=$(kubectl get deploy $s ' + N + ' -o jsonpath=\'{.spec.template.spec.containers[0].readinessProbe.exec.command[1]} {.spec.template.spec.containers[0].ports[0].containerPort}\' 2>/dev/null) || exit 1; '
         'pr=${d% *}; cp=${d#* }; '
         'if [ "$sel" != "$s" ]; then c=selector; elif [ "$pr" != /tmp/ready ]; then c=readiness; '
         'e=$(kubectl get endpointslice -l kubernetes.io/service-name=$s ' + N + ' -o jsonpath=\'{range .items[*].endpoints[*]}{.conditions.ready} {end}\' 2>/dev/null) || exit 1; '
         '[ -n "$e" ] && ! echo "$e" | grep -q true || exit 1; '
         'elif [ -n "$tp" ] && [ "$tp" != "$cp" ]; then c=port; else exit 1; fi; '
         'grep -qx "$s $c" /tmp/causes.txt || exit 1; done')

# 한 번 exec 로 셋을 부르고, 전체 9초 안에서만 다시 해 본다(체크 제한 15초)
ANSWER_ALL = ('end=$(( $(date +%s) + 9 )); want=$(printf "orders\\nstock\\nusers"); '
              'while [ "$(date +%s)" -lt "$end" ]; do '
              'o=$(kubectl exec client ' + N + ' -- sh -c \'for s in orders stock users; do wget -qO- -T 1 http://$s; done\' 2>/dev/null); '
              '[ "$o" = "$want" ] && exit 0; sleep 1; done; exit 1')

# 3: 복제본 셋인 echo 에서 하나를 골라 둔다
ECHO = CLEAN + "\n" + CLIENT + f"""
cat <<'EOF' | kubectl apply {N} -f - >/dev/null
apiVersion: apps/v1
kind: Deployment
metadata: {{name: echo}}
spec:
  replicas: 3
  selector: {{matchLabels: {{app: echo}}}}
  template:
    metadata: {{labels: {{app: echo}}}}
    spec:
      terminationGracePeriodSeconds: 1
      containers:
      - name: web
        image: busybox:1.36
        {RES}
        command: [sh, -c, 'mkdir -p /www; hostname > /www/index.html; touch /tmp/ready; exec httpd -f -p 8080 -h /www']
        readinessProbe: {{exec: {{command: [cat, /tmp/ready]}}, periodSeconds: 1, failureThreshold: 1}}
---
apiVersion: v1
kind: Service
metadata: {{name: echo}}
spec:
  selector: {{app: echo}}
  ports: [{{port: 80, targetPort: 8080}}]
EOF
kubectl rollout status deploy/echo {N} --timeout=90s >/dev/null 2>&1
kubectl wait --for=condition=Ready pod/client {N} --timeout=90s >/dev/null 2>&1
kubectl get pod -l app=echo {N} -o name | awk 'BEGIN{{srand()}} {{a[NR]=$0}} END{{print a[int(rand()*NR)+1]}}' | cut -d/ -f2 > /tmp/target.txt
kubectl get pod "$(cat /tmp/target.txt)" {N} -o jsonpath='{{.metadata.uid}}' > /tmp/.s946_uid
kubectl get pod -l app=echo {N} -o jsonpath='{{range .items[*]}}{{.metadata.uid}}{{"\\n"}}{{end}}' | grep -vx "$(cat /tmp/.s946_uid)" > /tmp/.s946_others
sleep 2"""
TARGET = '"$(cat /tmp/target.txt)"'
SAMPLE = "kubectl exec client " + N + " -- sh -c 'for i in 1 2 3 4 5 6; do wget -qO- -T 1 http://echo; done' 2>/dev/null"
# 대상 Pod 의 엔드포인트(원래 UID)가 ready=true 로 남아 있으면 실패. 목록에서 빠졌거나(라벨 방법) ready=false 면 통과
EPS = "kubectl get endpointslice -l kubernetes.io/service-name=echo " + N + " -o jsonpath='{range .items[*].endpoints[*]}{.targetRef.uid} {.conditions.ready}{\"\\n\"}{end}' 2>/dev/null"

b = SetBuilder(946, 'Service 뒤의 엔드포인트 읽기: 응답 없는 원인 가려내기, 고치기, 한 Pod 만 빼기',
               '앞 퀴즈에서 읽은 Service 와 EndpointSlice 를 직접 읽어 봅니다. kube-proxy 는 EndpointSlice 에 ready 로 올라온 주소와 포트로만 요청을 보내요. 똑같이 "응답 없음"인 Service 셋의 원인을 EndpointSlice 로 가려내 고치고, Pod 하나를 지우지 않고 트래픽에서만 빼 봅니다.',
               'k8s', 'k8s', 62, 0, '🧭',
               [{"title": "EndpointSlice", "url": "https://kubernetes.io/docs/concepts/services-networking/endpoint-slices/"},
                {"title": "Service", "url": "https://kubernetes.io/docs/concepts/services-networking/service/"},
                {"title": "Debug Services", "url": "https://kubernetes.io/docs/tasks/debug/debug-application/debug-service/"}], 946)
b.use_case = '"Service 로 접속이 안 돼요" 문의를 받았을 때 Pod 로그보다 먼저 EndpointSlice 를 읽어 원인을 좁히고, 문제 Pod 를 지우지 않고 트래픽에서만 빼 조사할 때 써요.'

# 1
b.nt('응답 없는 Service 셋의 원인 가려내기',
     'Service `orders`, `stock`, `users` 는 모두 Pod `client` 에서 `wget http://이름` 으로 부르면 응답이 없습니다. 원인은 Service 마다 하나씩, 셋이 모두 다릅니다.\n\n'
     '- `selector`: Service 의 셀렉터에 맞는 Pod 가 없다\n- `readiness`: Pod 는 잡히지만 준비 검사를 통과하지 못했다\n- `port`: Pod 는 준비됐지만 Service 가 엉뚱한 포트로 보낸다\n\n'
     '각 Service 의 원인을 `/tmp/causes.txt` 에 `orders port` 처럼 한 줄에 하나씩 적으세요. 아직 고치지는 마세요.',
     '`kubectl get endpointslice -l kubernetes.io/service-name=orders -o yaml` 에서 `endpoints` 가 비었는지, `conditions.ready` 가 무엇인지, `ports` 의 번호가 컨테이너가 듣는 포트(8080)와 같은지 보세요.',
     "for s in orders stock users; do\n"
     "  echo \"== $s\"\n"
     "  kubectl get endpointslice -l kubernetes.io/service-name=$s \\\n"
     "    -o jsonpath='{range .items[*]}ports={.ports[*].port} {range .endpoints[*]}{.addresses[0]} ready={.conditions.ready} {end}{end}'; echo\n"
     "done\n\n"
     "# 엔드포인트가 하나도 없으면 selector, 있는데 ready=false 면 readiness, ready=true 인데 포트가 8080 이 아니면 port\n"
     "# 읽은 결과대로 적는다. 예:\n"
     "#   orders selector\n#   stock port\n#   users readiness\n"
     "for s in orders stock users; do\n"
     "  e=$(kubectl get endpointslice -l kubernetes.io/service-name=$s -o jsonpath='{range .items[*].endpoints[*]}{.conditions.ready} {end}')\n"
     "  if [ -z \"$e\" ]; then c=selector; elif ! echo \"$e\" | grep -q true; then c=readiness; else c=port; fi\n"
     "  echo \"$s $c\"\n"
     "done > /tmp/causes.txt\n"
     "cat /tmp/causes.txt",
     TRIO,
     [chk('세 줄을 적었다', '[ "$(grep -c . /tmp/causes.txt 2>/dev/null)" = 3 ]'),
      chk('세 Service 의 원인을 모두 맞혔다', TRUTH)])

# 2
b.nt('셋 모두 응답하게 고치기',
     '1번과 같은 Service 셋이 다시 만들어졌습니다(원인 배치는 새로 섞였어요). 셋 모두 Pod `client` 에서 `wget -qO- http://이름` 으로 부르면 자기 이름(`orders` 등)을 돌려주게 고치세요. 컨테이너는 8080 에서 듣고, 준비 검사는 `/tmp/ready` 파일이 있어야 통과합니다.',
     '셀렉터와 포트는 Service 를, 준비 검사는 Deployment 의 Pod 템플릿을 고칩니다. `kubectl edit` 나 `kubectl patch` 를 쓰세요. Pod 의 준비 검사는 Pod 를 직접 고칠 수 없고, Deployment 를 고치면 새 Pod 로 바뀝니다.',
     "# 1번처럼 EndpointSlice 로 원인을 먼저 찾은 뒤, 원인마다 하나씩 고친다\n"
     "# 셀렉터:   kubectl patch svc 이름 -p '{\"spec\":{\"selector\":{\"app\":\"이름\"}}}'\n"
     "# 포트:     kubectl patch svc 이름 -p '{\"spec\":{\"ports\":[{\"port\":80,\"targetPort\":8080}]}}'\n"
     "# 준비검사: kubectl patch deploy 이름 --type=json -p '[{\"op\":\"replace\",\"path\":\"/spec/template/spec/containers/0/readinessProbe/exec/command/1\",\"value\":\"/tmp/ready\"}]'\n"
     "# 아래는 세 가지를 모든 Service 에 적용하는 예다(이미 맞는 값이면 바뀌지 않는다)\n"
     "for s in orders stock users; do\n"
     "  kubectl patch svc $s -p \"{\\\"spec\\\":{\\\"selector\\\":{\\\"app\\\":\\\"$s\\\"},\\\"ports\\\":[{\\\"port\\\":80,\\\"targetPort\\\":8080}]}}\"\n"
     "  kubectl patch deploy $s --type=json -p '[{\"op\":\"replace\",\"path\":\"/spec/template/spec/containers/0/readinessProbe/exec/command/1\",\"value\":\"/tmp/ready\"}]'\n"
     "done\n"
     "for s in orders stock users; do kubectl rollout status deploy/$s --timeout=60s; done\n"
     "sleep 2\n"
     "for s in orders stock users; do kubectl exec client -- wget -qO- -T 2 http://$s; done",
     TRIO,
     [chk('세 Service 가 모두 자기 이름으로 응답한다', ANSWER_ALL)])

# 3
b.nt('Pod 하나를 지우지 않고 트래픽에서만 빼기',
     'Service `echo` 뒤에 Pod 셋이 있고, 각 Pod 는 자기 이름을 돌려줍니다. 그중 `/tmp/target.txt` 에 적힌 Pod 가 이상해 조사하려고 해요. 이 Pod 를 **지우거나 다시 만들지 말고**, `echo` 로 오는 요청만 이 Pod 로 가지 않게 하세요. 나머지 Pod 는 계속 요청을 받아야 합니다.',
     '이 Pod 의 준비 검사는 컨테이너 안 `/tmp/ready` 파일을 봅니다. 준비 검사에 실패한 Pod 는 EndpointSlice 에 남지만 ready=false 가 되어 요청을 받지 않아요. Pod 의 라벨을 바꿔 셀렉터에서 빠지게 하는 방법도 있습니다.',
     "p=$(cat /tmp/target.txt)\n"
     "kubectl exec $p -- rm /tmp/ready\n"
     "sleep 3\n"
     "kubectl get endpointslice -l kubernetes.io/service-name=echo \\\n"
     "  -o jsonpath='{range .items[*].endpoints[*]}{.targetRef.name} ready={.conditions.ready}{\"\\n\"}{end}'\n"
     "kubectl exec client -- sh -c 'for i in $(seq 10); do wget -qO- -T 2 http://echo; done'\n\n"
     "# 다른 방법: kubectl label pod $p app=debug --overwrite\n"
     "#   셀렉터에서 빠져 Service 와 ReplicaSet 둘 다 이 Pod 를 놓는다. ReplicaSet 이 새 Pod 를 하나 더 만들고, 뺀 Pod 는 조사가 끝나면 직접 지워야 한다\n"
     "# 돌려놓기: kubectl exec $p -- touch /tmp/ready",
     ECHO,
     [chk('그 Pod 가 그대로 살아 있다', 'u=$(kubectl get pod ' + TARGET + ' ' + N + ' -o jsonpath=\'{.metadata.uid} {.metadata.deletionTimestamp}\' 2>/dev/null); [ -n "$u" ] && [ "$u" = "$(cat /tmp/.s946_uid 2>/dev/null) " ]'),
      chk('그 Pod 로는 요청이 가지 않는다', 'u=$(cat /tmp/.s946_uid 2>/dev/null); [ -n "$u" ] && e=$(' + EPS + ') && [ -n "$e" ] && ! echo "$e" | grep -qx "$u true"'),
      chk('다른 Pod 들은 계속 요청을 받는다', '[ "$(grep -c . /tmp/.s946_others 2>/dev/null)" = 2 ] || exit 1; e=$(' + EPS + ') || exit 1; '
          'for x in $(cat /tmp/.s946_others); do echo "$e" | grep -qx "$x true" || exit 1; done; sleep 1; o=$(' + SAMPLE + '); [ "$(echo "$o" | grep -c .)" -ge 5 ] && ! echo "$o" | grep -qx ' + TARGET)])

b.choice('ready=false 인 엔드포인트',
         'Pod 가 준비 검사에 실패하면 그 Service 의 EndpointSlice 에는 어떻게 나타날까요?',
         '3번에서 `rm /tmp/ready` 뒤에 EndpointSlice 를 어떻게 읽었는지 떠올려 보세요.',
         ["주소는 남고 ready 가 false 가 되며, kube-proxy 는 그 주소로 요청을 보내지 않는다", "Pod 가 다시 시작될 때까지 주소가 목록에서 바로 지워지고, kube-proxy 규칙에서도 빠진다", "주소와 ready=true 가 그대로 남고, kube-proxy 가 보낸 요청을 그 Pod 가 받아서 거절한다", "EndpointSlice 전체가 지워졌다가, Pod 가 다시 준비되면 컨트롤러가 새로 만든다"], 0,
         '준비 검사 실패는 Pod 를 재시작시키지 않고 트래픽에서만 뺍니다. EndpointSlice 에는 주소가 남고 `conditions.ready` 가 false 로 바뀌어, kube-proxy 같은 소비자가 이 조건을 보고 그 주소를 고르지 않아요. 그래서 1번에서 "엔드포인트는 있는데 ready=false" 와 "엔드포인트가 아예 없음"을 구별할 수 있었습니다.')

b.choice('라벨을 떼어 뺄 때 생기는 일',
         'Deployment(복제본 3)의 Pod 하나를 조사하려고 `kubectl label pod 그Pod app=debug --overwrite` 로 셀렉터 라벨을 바꿨습니다. 그 뒤 일어나는 일로 맞는 것은?',
         'Service 와 ReplicaSet 은 둘 다 같은 라벨로 Pod 를 고릅니다.',
         ["Service 와 ReplicaSet 에서 모두 빠져 새 Pod 가 하나 생기고, 뺀 Pod 는 직접 지워야 한다", "Service 에서만 빠지고, ReplicaSet 은 소유 관계가 남아 계속 그 Pod 를 3개 중 하나로 센다", "라벨이 바뀐 Pod 는 ReplicaSet 이 곧바로 지우고, 원래 라벨로 새 Pod 를 하나 만든다", "셀렉터에 쓰인 라벨은 Pod 를 만든 뒤 바꿀 수 없어 API 서버가 명령을 거부한다"], 0,
         'ReplicaSet 은 라벨이 맞는 Pod 만 자기 것으로 셉니다. 라벨이 바뀐 Pod 는 주인 없는 Pod 가 되어 그대로 남고, 개수를 채우려고 새 Pod 가 생겨요. 준비 검사로 빼는 방법은 Pod 수가 바뀌지 않지만 그 앱에 준비 상태를 바꿀 수단이 있어야 합니다.')

b.fill('Service 의 EndpointSlice 고르기', 'Service `orders` 의 EndpointSlice 만 보는 명령입니다. 빈칸을 채우세요.', 'EndpointSlice 는 이름이 Service 이름과 다를 수 있어 라벨로 고릅니다.',
       "kubectl get endpointslice -l {0}=orders", ['kubernetes.io/service-name', 'app', 'service', 'endpointslice.kubernetes.io/name'], [0],
       'EndpointSlice 의 이름은 `orders-x7k2p` 처럼 뒤에 글자가 붙고, 엔드포인트가 많으면 여러 개로 나뉩니다. 그래서 어느 Service 의 것인지는 `kubernetes.io/service-name` 라벨로 고릅니다.')

if __name__ == '__main__':
    preview(b)
