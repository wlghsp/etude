import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1428: 자원·kubectl 도구·Job·Service 심화(단원 62) 실습 전용 — Service 고치기, 기본값 점검, API 직접 부르기. 실습 5개(퀴즈 없음). 뒤에 둘 세트: 303(Service 와 Endpoints 심화 2/2).
# 비교한 세트: 단원 62 의 233·484·492·500·653·671·702·725·771·813·946 과 퀴즈 170/299(자원)·186/303(Service),
#   k8s 분야 전체 실습 제목·풀이(DB 에서 뽑아 명령 이름으로 검색): 489:4·499:9(이름 있는 포트로 연결), 946(EndpointSlice 로 응답 없는 원인), 653:3·4(헤드리스·준비 안 된 주소),
#   494:6(sessionAffinity), 489:3(ExternalName), 351:7(기본값이 채워진 Pod 하나 읽기)·720:5·809:2(LimitRange·요청 없이 한도만), 653:2·750:6·947:2(get --raw 로 읽기), 714:6(managedFields 읽기).
# 겹치지 않게 고른 것(풀이 검색 결과 0건: Required value(Service 포트 이름), protocol UDP 인 Service, --clusterip/spec.clusterIP, limit-ranger, kubectl proxy):
#   ① 포트가 하나뿐인 Service 에 포트를 더하면 두 포트 모두 이름이 필요하다(지우지 않고 고치기)
#   ② UDP 로 받는 Service 에 protocol 을 적지 않아 메시지가 사라진다 (기존 UDP 는 NetworkPolicy 의 DNS 허용뿐)
#   ③ 지워진 Service 를 하드코딩된 옛 ClusterIP 그대로 되살리기(spec.clusterIP 지정)
#   ④ 네임스페이스 기본값(LimitRange)에 기대는 Deployment 고르기 — Pod 는 모두 값이 차 있고, 한도만 적은 경우는 요청이 API 기본값으로 채워진다(351:7 은 Pod 하나의 값 읽기)
#   ⑤ kubectl 없이 API 로 쓰기: kubectl proxy + curl 로 scale 하위 자원 PATCH (기존은 get --raw 읽기뿐), managedFields 의 관리자 이름으로 확인
# 샌드박스 사실(이 클러스터 k3s v1.36.2, kubectl v1.36.2 에서 확인): 포트 하나 더하기 → "spec.ports[0].name: Required value", busybox udpsvd 로 UDP 수신,
#   TCP 로만 적힌 Service 로 보낸 UDP 는 사라지고 protocol: UDP 로 바꾸면 도착, 지운 Service 의 ClusterIP 를 곧바로 --clusterip 로 다시 받을 수 있음,
#   Pod 에 kubernetes.io/limit-ranger 어노테이션이 붙음(한도만 적은 컨테이너는 붙지 않음), curl 로 scale 을 PATCH 하면 managedFields 관리자가 curl.
# 기대값은 setup 이 /var/tmp/.lab1428 에 남기고 체크가 비교한다. 쿼터(pods 12, services 10) 때문에 매 setup 이 앞 워크로드를 치운다. 실습은 $NS 네임스페이스.

DOCS = [{"title": "Service (여러 포트·프로토콜)", "url": "https://kubernetes.io/docs/concepts/services-networking/service/#multi-port-services"},
        {"title": "Service 의 ClusterIP 지정", "url": "https://kubernetes.io/docs/concepts/services-networking/service/#choosing-your-own-ip-address"},
        {"title": "LimitRange 기본값", "url": "https://kubernetes.io/docs/concepts/policy/limit-range/"},
        {"title": "kubectl proxy 로 API 쓰기", "url": "https://kubernetes.io/docs/tasks/extend-kubernetes/http-proxy-access-api/"},
        {"title": "scale 하위 자원", "url": "https://kubernetes.io/docs/reference/kubernetes-api/workload-resources/deployment-v1/#replace-scale-of-the-specified-deployment"}]

b = SetBuilder(1428, 'Service·기본값·API 손연습: 포트 하나 더하기, UDP 로 받는 Service, 옛 ClusterIP 그대로 되살리기, 기본값에 기대는 Deployment 찾기, curl 로 복제본 바꾸기',
               '운영 중인 Service 를 지우지 않고 포트를 더하고, UDP 로 로그를 받는 Service 를 고치고, 실수로 지운 Service 를 설정에 박힌 옛 IP 그대로 되살립니다. '
               '네임스페이스 기본값(LimitRange)에 기대는 Deployment 를 골라내고, kubectl 없이 API 를 curl 로 불러 복제본 수를 바꿔 봅니다.',
               'k8s', 'k8s', 62, 122, '🧰', DOCS, 1428)
b.use_case = 'Service 포트·프로토콜·IP 때문에 생기는 연결 문제를 지우지 않고 고치고, 자원 값을 안 적은 워크로드를 점검하고, kubectl 없는 스크립트에서 API 를 부를 때 써요.'

H = '/var/tmp/.lab1428'
RES = 'resources: {requests: {cpu: 10m, memory: 16Mi}, limits: {cpu: 50m, memory: 32Mi}}'
WIPE = ("pkill -f '^kubectl (logs|proxy)' 2>/dev/null; "
        'kubectl -n "$NS" delete deploy,sts,ds,job,cronjob,svc --all --ignore-not-found --wait=false >/dev/null 2>&1; kubectl -n "$NS" delete cm batch-config --ignore-not-found >/dev/null 2>&1; '
        'for i in $(seq 1 60); do kubectl -n "$NS" delete pod --all --grace-period=1 --wait=false >/dev/null 2>&1; '
        '[ -z "$(kubectl -n "$NS" get pod -o name 2>/dev/null)" ] && break; sleep 1; done; ')

def clean():
    return ("rm -rf /tmp/*.txt /tmp/*.yaml /tmp/*.log " + H + "; mkdir -p " + H + "; " + WIPE).strip()

def pod(name, cmd, labels='', env=''):
    return ("apiVersion: v1\nkind: Pod\nmetadata:\n  name: " + name + "\n" + ("  labels: {" + labels + "}\n" if labels else '') +
            "spec:\n  terminationGracePeriodSeconds: 1\n  containers:\n  - name: main\n    image: busybox:1.36\n" + env +
            "    command: [sh, -c, '" + cmd + "']\n    " + RES + "\n")

def deploy(name, labels, cmd, env='', extra=''):
    return ("apiVersion: apps/v1\nkind: Deployment\nmetadata: {name: " + name + "}\nspec:\n  replicas: 1\n  selector:\n    matchLabels: {" + labels + "}\n"
            "  template:\n    metadata:\n      labels: {" + labels + "}\n    spec:\n      terminationGracePeriodSeconds: 1\n      containers:\n"
            "      - name: main\n        image: busybox:1.36\n" + env + "        command: [sh, -c, '" + cmd + "']\n" + extra + "        " + RES + "\n")

# ---------- 1. 포트 하나 더하기 ----------
S1 = clean() + """
P=p$(cut -c1-6 /proc/sys/kernel/random/uuid); M=m$(cut -c1-6 /proc/sys/kernel/random/uuid)
echo "$P" > """ + H + """/page; echo "$M" > """ + H + """/metric
kubectl apply -n "$NS" -f - >/dev/null <<EOF
""" + deploy('api', 'app: api', 'mkdir -p /www /m; echo "page $P" > /www/index.html; echo "requests_total{build=\\"$M\\"} 42" > /m/metrics; httpd -p 8080 -h /www; exec httpd -f -p 9100 -h /m',
             extra='        ports: [{name: http, containerPort: 8080}, {name: metrics, containerPort: 9100}]\n') + "---\n" + \
     pod('client', 'exec sleep 7200') + """---
apiVersion: v1
kind: Service
metadata: {name: api}
spec:
  selector: {app: api}
  ports:
  - {port: 80, targetPort: 8080}
EOF
kubectl rollout status deploy/api -n "$NS" --timeout=90s >/dev/null 2>&1
kubectl wait --for=condition=Ready pod/client -n "$NS" --timeout=90s >/dev/null 2>&1
kubectl get svc api -n "$NS" -o jsonpath='{.metadata.uid}' > """ + H + """/uid
true"""
# 포트를 바꾼 직후에는 kube-proxy 규칙이 1~2초 늦게 생긴다. 몇 번 다시 해 본다
RETRY = lambda c: 'i=0; while [ $i -lt 4 ]; do if ' + c + '; then exit 0; fi; i=$((i+1)); sleep 1; done; exit 1'
WG = lambda url: 'kubectl exec -n "$NS" client -- wget -qO- -T 2 ' + url + ' 2>/dev/null'
b.nt('Service 를 지우지 않고 포트 하나 더하기',
     'Deployment `api` 의 Pod 는 8080 포트로 웹 페이지를, **9100 포트로 지표(`/metrics`)를** 냅니다. 그런데 Service `api` 에는 80 → 8080 포트 하나뿐이라 지표 수집기가 `api:9100` 으로 닿지 못합니다.\n\n'
     'Service `api` 에 **9100 → 9100 포트를 이름 `metrics` 로** 더하세요.\n\n'
     '- 다른 팀이 쓰고 있는 Service 라서 **지웠다 다시 만들지 않습니다**(고쳐서 반영합니다).\n'
     '- 80 포트로는 지금처럼 웹 페이지가 나와야 합니다.\n'
     '- 확인은 Pod `client` 안에서 `wget -qO- http://api:9100/metrics` 처럼 해 볼 수 있습니다.',
     '`kubectl edit` 이나 `kubectl patch` 로 `spec.ports` 목록에 항목을 더해 보세요. 거절되면 메시지가 어느 칸(`spec.ports[0]`)에 무엇이 없다고 하는지 읽어 보세요. 포트가 둘 이상인 Service 에서는 각 포트를 무엇으로 구별할까요?',
     "kubectl get svc api -n $NS -o jsonpath='{.spec.ports}{\"\\n\"}'       # 이름 없는 포트 하나\n"
     "kubectl patch svc api -n $NS --type json -p '[{\"op\":\"add\",\"path\":\"/spec/ports/-\",\"value\":{\"name\":\"metrics\",\"port\":9100,\"targetPort\":9100}}]'\n"
     "# → spec.ports[0].name: Required value (원래 포트에도 이름이 있어야 한다)\n"
     "kubectl patch svc api -n $NS --type json -p '[{\"op\":\"add\",\"path\":\"/spec/ports/0/name\",\"value\":\"http\"},{\"op\":\"add\",\"path\":\"/spec/ports/-\",\"value\":{\"name\":\"metrics\",\"port\":9100,\"targetPort\":9100}}]'\n"
     "sleep 2\nkubectl exec client -n $NS -- wget -qO- http://api/\nkubectl exec client -n $NS -- wget -qO- http://api:9100/metrics\n\n"
     "# 포트가 하나면 이름을 비워도 되지만 둘 이상이면 모든 포트에 서로 다른 이름이 있어야 한다. 그래서 새 포트만 이름을 붙여 더하면 원래 포트 때문에 거절된다",
     S1, [chk('Service 를 지우지 않고 고쳤다', '[ "$(kubectl get svc api -n "$NS" -o jsonpath=\'{.metadata.uid}\' 2>/dev/null)" = "$(cat ' + H + '/uid)" ]'),
          chk('9100 포트가 metrics 라는 이름으로 있다', '[ "$(kubectl get svc api -n "$NS" -o jsonpath=\'{.spec.ports[?(@.name=="metrics")].port}\')" = 9100 ]'),
          chk('80 포트로는 여전히 웹 페이지가 나온다', RETRY('[ "$(' + WG('http://api:80/') + ')" = "page $(cat ' + H + '/page)" ]')),
          chk('9100 포트로 지표가 나온다', RETRY(WG('http://api:9100/metrics') + ' | grep -qF "build=\\"$(cat ' + H + '/metric)\\""'))])

# ---------- 2. UDP 로 받는 Service ----------
SINK = 'udpsvd 0 5140 sh -c "head -n1 > /proc/1/fd/1" & exec sleep 7200'
SENDER = 'while :; do echo "<14>app: heartbeat $(date +%T)" | nc -u -w1 logsink 514; sleep 3; done'
S2 = clean() + """
kubectl apply -n "$NS" -f - >/dev/null <<'EOF'
""" + deploy('sink', 'app: sink', SINK, extra='        ports: [{name: syslog, containerPort: 5140, protocol: UDP}]\n') + "---\n" + pod('sender', SENDER) + """---
apiVersion: v1
kind: Service
metadata: {name: logsink}
spec:
  selector: {app: sink}
  ports:
  - {name: syslog, port: 514, targetPort: 5140}
EOF
kubectl rollout status deploy/sink -n "$NS" --timeout=90s >/dev/null 2>&1
kubectl wait --for=condition=Ready pod/sender -n "$NS" --timeout=90s >/dev/null 2>&1
true"""
UDP_CHK = ('t=u$(cut -c1-8 /proc/sys/kernel/random/uuid); kubectl exec -n "$NS" sender -- sh -c "echo \\"<14>check: $t\\" | nc -u -w1 logsink 514" >/dev/null 2>&1; '
           'i=0; while [ $i -lt 10 ]; do kubectl logs -n "$NS" -l app=sink --tail=-1 2>/dev/null | grep -qF "check: $t" && exit 0; i=$((i+1)); sleep 0.5; done; exit 1')
b.nt('UDP 로 보낸 로그가 도착하지 않는 Service 고치기',
     'Pod `sender` 는 3초마다 syslog 한 줄을 Service `logsink` 의 **514 포트로 UDP 로** 보냅니다. 받는 쪽 Deployment `sink` 는 5140 포트(UDP)로 받은 줄을 자기 로그에 찍습니다. 그런데 `kubectl logs deploy/sink` 에 아무것도 나오지 않습니다.\n\n'
     '`sender` 가 보낸 줄이 `sink` 의 로그에 찍히게 고치세요.\n\n'
     '- 보내는 쪽(`sender`)과 받는 쪽(`sink`)은 그대로 둡니다. 이름 `logsink` 와 포트 514 도 그대로입니다.\n'
     '- 채점은 `sender` 안에서 `logsink:514` 로 UDP 줄을 하나 보내 보고, 그 줄이 `sink` 로그에 찍히는지 봅니다.',
     'Service 의 포트 항목을 `-o yaml` 로 보면 적지 않은 칸에도 기본값이 채워져 있습니다. 받는 Pod 의 포트 정의와 칸을 하나씩 맞대어 보세요. Pod IP 로 직접 보내면 도착하는지 비교해 보는 것도 방법입니다.',
     "kubectl logs deploy/sink -n $NS                       # 비어 있다\n"
     "kubectl get svc logsink -n $NS -o jsonpath='{.spec.ports}{\"\\n\"}'   # protocol 이 TCP (적지 않아 기본값)\n"
     "kubectl get deploy sink -n $NS -o jsonpath='{.spec.template.spec.containers[0].ports}{\"\\n\"}'   # 받는 쪽은 UDP\n"
     "kubectl patch svc logsink -n $NS --type json -p '[{\"op\":\"replace\",\"path\":\"/spec/ports/0/protocol\",\"value\":\"UDP\"}]'\n"
     "sleep 7; kubectl logs deploy/sink -n $NS | tail -3      # <14>app: heartbeat ...\n\n"
     "# Service 포트의 protocol 기본값은 TCP 다. UDP 로 받는 서비스는 protocol: UDP 를 적어야 kube-proxy 가 UDP 규칙을 만든다. TCP 로만 적혀 있으면 UDP 데이터그램은 아무 데도 전달되지 않고 오류도 없다",
     S2, [chk('Service 이름과 포트 번호는 그대로다', '[ "$(kubectl get svc logsink -n "$NS" -o jsonpath=\'{.spec.ports[*].port}\' 2>/dev/null)" = 514 ]'),
          chk('보내는 쪽과 받는 쪽은 그대로다',
              '[ "$(kubectl get pod sender -n "$NS" -o jsonpath=\'{.spec.containers[0].command[2]}\' 2>/dev/null)" = \'' + SENDER + '\' ] && '
              '[ "$(kubectl get deploy sink -n "$NS" -o jsonpath=\'{.spec.template.spec.containers[0].command[2]}\' 2>/dev/null)" = \'' + SINK + '\' ]'),
          chk('logsink:514 로 보낸 UDP 줄이 받는 쪽 로그에 찍힌다', UDP_CHK)])

# ---------- 3. 지워진 Service 를 옛 ClusterIP 로 ----------
S3 = clean() + """
PP=$((15400 + $(od -An -N1 -tu1 /dev/urandom | tr -d ' ') % 90))
T=t$(cut -c1-6 /proc/sys/kernel/random/uuid)
echo "$T" > """ + H + """/token
kubectl apply -n "$NS" -f - >/dev/null <<EOF
""" + deploy('ledger-primary', 'app: ledger, role: primary', 'mkdir -p /w; echo "primary $T" > /w/index.html; exec httpd -f -p $PP -h /w',
             extra='        ports: [{name: pg, containerPort: $PP}]\n') + "---\n" + \
     deploy('ledger-replica', 'app: ledger, role: replica', 'mkdir -p /w; echo replica > /w/index.html; exec httpd -f -p $PP -h /w',
            extra='        ports: [{name: pg, containerPort: $PP}]\n') + """---
apiVersion: v1
kind: Service
metadata: {name: ledger}
spec:
  selector: {app: ledger, role: primary}
  ports:
  - {name: pg, port: 5432, targetPort: pg}
EOF
for i in $(seq 1 20); do IP=$(kubectl get svc ledger -n "$NS" -o jsonpath='{.spec.clusterIP}' 2>/dev/null); [ -n "$IP" ] && break; sleep 1; done
echo "$IP" > """ + H + """/ip
kubectl delete svc ledger -n "$NS" >/dev/null
kubectl create configmap batch-config -n "$NS" --from-literal=LEDGER_ADDR="$IP:5432" --from-literal=LEDGER_ROLE=primary >/dev/null
kubectl apply -n "$NS" -f - >/dev/null <<'EOF'
""" + pod('batch', 'while :; do if wget -qO- -T 2 "http://$LEDGER_ADDR/" >/dev/null 2>&1; then echo "$(date +%T) ledger ok"; else echo "$(date +%T) ledger unreachable: $LEDGER_ADDR"; fi; sleep 3; done',
          env='    envFrom: [{configMapRef: {name: batch-config}}]\n') + """EOF
kubectl rollout status deploy/ledger-primary -n "$NS" --timeout=90s >/dev/null 2>&1
kubectl rollout status deploy/ledger-replica -n "$NS" --timeout=90s >/dev/null 2>&1
kubectl wait --for=condition=Ready pod/batch -n "$NS" --timeout=90s >/dev/null 2>&1
true"""
IPF = H + '/ip'
b.nt('실수로 지운 Service 를 옛 IP 그대로 되살리기',
     '누군가 Service `ledger` 를 지웠습니다. 정산 배치 Pod `batch` 는 옛날 방식대로 Service 이름이 아니라 **IP 와 포트**를 설정(ConfigMap `batch-config` 의 `LEDGER_ADDR`)으로 받아 접속하는데, 그 뒤로 `kubectl logs batch` 에 `unreachable` 만 찍힙니다. 배치 설정은 지금 바꿀 수 없습니다.\n\n'
     '**같은 이름 `ledger`, 설정에 적힌 그 IP·포트**로 Service 를 다시 만들어 `batch` 가 다시 닿게 하세요.\n\n'
     '- 지워진 Service 는 쓰기를 받는 **primary** Pod(Deployment `ledger-primary`)만 골랐습니다. replica Pod 로는 보내지 않습니다.\n'
     '- Pod 가 실제로 여는 포트는 Pod 정의에서 확인하세요.',
     'Service 의 ClusterIP 는 보통 자동으로 정해지지만, 비어 있는 주소라면 만들 때 직접 정할 수도 있습니다(`spec.clusterIP`, `kubectl create service clusterip` 의 `--clusterip`). Pod 의 라벨과 포트 이름·번호는 `kubectl get pods --show-labels`, `kubectl get deploy ... -o yaml` 로 볼 수 있습니다.',
     "kubectl logs batch -n $NS | tail -2                         # ledger unreachable: 10.43.x.y:5432\n"
     "kubectl get cm batch-config -n $NS -o jsonpath='{.data.LEDGER_ADDR}{\"\\n\"}'\n"
     "kubectl get pods -n $NS --show-labels                       # app=ledger,role=primary / role=replica\n"
     "kubectl get deploy ledger-primary -n $NS -o jsonpath='{.spec.template.spec.containers[0].ports}{\"\\n\"}'   # 이름 pg, 154xx\n"
     "IP=$(kubectl get cm batch-config -n $NS -o jsonpath='{.data.LEDGER_ADDR}' | cut -d: -f1)\n"
     "cat > /tmp/ledger.yaml <<EOF\napiVersion: v1\nkind: Service\nmetadata: {name: ledger}\nspec:\n  clusterIP: $IP\n  selector: {app: ledger, role: primary}\n  ports:\n  - {name: pg, port: 5432, targetPort: pg}\nEOF\n"
     "kubectl apply -n $NS -f /tmp/ledger.yaml\nsleep 7; kubectl logs batch -n $NS | tail -2                # ledger ok\n\n"
     "# spec.clusterIP 에 비어 있는 서비스 대역 주소를 적으면 그 IP 로 만들어진다. 한 번 정해진 ClusterIP 는 바꿀 수 없으니 처음 만들 때 적는다. targetPort 는 포트 이름(pg)이나 Pod 의 포트 번호로 적는다",
     S3, [chk('ledger Service 가 설정에 적힌 IP 로 있다', '[ -s ' + IPF + ' ] && [ "$(kubectl get svc ledger -n "$NS" -o jsonpath=\'{.spec.clusterIP}\' 2>/dev/null)" = "$(cat ' + IPF + ')" ]'),
          chk('설정에 적힌 IP·포트로 primary Pod 의 응답을 받는다',
              '[ "$(kubectl exec -n "$NS" batch -- wget -qO- -T 3 "http://$(cat ' + IPF + '):5432/" 2>/dev/null)" = "primary $(cat ' + H + '/token)" ]'),
          chk('replica Pod 는 고르지 않는다',
              'ips=$(kubectl get endpointslice -n "$NS" -l kubernetes.io/service-name=ledger -o jsonpath=\'{.items[*].endpoints[*].addresses[*]}\'); '
              'p=$(kubectl get pods -n "$NS" -l app=ledger,role=primary -o jsonpath=\'{.items[*].status.podIP}\'); [ -n "$ips" ] && [ "$ips" = "$p" ]')])

# ---------- 4. 기본값에 기대는 Deployment 찾기 ----------
# 여섯 Deployment 에 자원 적는 방식 여섯 가지를 실행마다 섞어 준다. 기본값에 기대는 것은 넷(아무것도 없음, 요청만, CPU 한도 빠짐, 사이드카에 없음).
R_FULL = '        resources: {requests: {cpu: 20m, memory: 32Mi}, limits: {cpu: 100m, memory: 64Mi}}\n'
VARIANTS = {
    'full': R_FULL,
    'limits': '        resources: {limits: {cpu: 100m, memory: 64Mi}}\n',
    'none': '',
    'reqonly': '        resources: {requests: {cpu: 20m, memory: 32Mi}}\n',
    'partial': '        resources: {requests: {cpu: 20m, memory: 32Mi}, limits: {memory: 64Mi}}\n',
    'sidecar': R_FULL + '      - name: log-agent\n        image: busybox:1.36\n        command: [sleep, "7200"]\n',
}
NAMES = ['web', 'worker', 'cache', 'mailer', 'search', 'gateway']
S4 = clean() + "\nmkdir -p " + H + "/v\n" + "".join("cat > " + H + "/v/" + v + " <<'EOF'\n" + VARIANTS[v] + "EOF\n" for v in VARIANTS) + """
vs=$(for v in full limits none reqonly partial sidecar; do echo "$(od -An -N2 -tu2 /dev/urandom | tr -d ' ') $v"; done | sort -n | cut -d' ' -f2)
set -- $vs
: > """ + H + """/rely
for n in """ + ' '.join(NAMES) + """; do
  v=$1; shift
  { printf 'apiVersion: apps/v1\\nkind: Deployment\\nmetadata: {name: %s}\\nspec:\\n  replicas: 1\\n  selector:\\n    matchLabels: {app: %s}\\n  template:\\n    metadata:\\n      labels: {app: %s}\\n    spec:\\n      terminationGracePeriodSeconds: 1\\n      containers:\\n      - name: main\\n        image: busybox:1.36\\n        command: [sleep, "7200"]\\n' $n $n $n; cat """ + H + """/v/$v; } | kubectl apply -n "$NS" -f - >/dev/null
  case $v in full|limits) ;; *) echo $n >> """ + H + """/rely;; esac
done
rm -rf """ + H + """/v
for n in """ + ' '.join(NAMES) + """; do kubectl rollout status deploy/$n -n "$NS" --timeout=90s >/dev/null 2>&1; done
true"""
b.nt('네임스페이스 기본값에 기대고 있는 Deployment 고르기',
     '이 네임스페이스에는 컨테이너가 자원 값을 적지 않으면 기본값을 채워 주는 LimitRange `etude-limits` 가 있습니다. 다음 달 기본값을 낮출 예정이라, **기본값에 기대고 있는 Deployment** 를 미리 찾아 담당자에게 알리려 합니다.\n\n'
     'Deployment 6개 중, 컨테이너 하나라도 CPU·메모리의 요청(requests)이나 한도(limits) 값을 **LimitRange 가 채워 준** Deployment 의 이름을 `/tmp/defaults.txt` 에 한 줄에 하나씩 저장하세요(순서는 상관없습니다).\n\n'
     '- 돌고 있는 Pod 를 보면 모든 컨테이너에 네 값이 다 차 있습니다. 어느 값을 누가 채웠는지 가려야 합니다.\n'
     '- 컨테이너가 둘인 Deployment 도 있습니다.',
     '`kubectl get limitrange etude-limits -o yaml` 로 기본값을 보고, Deployment 의 Pod 템플릿(`-o yaml`)에 적힌 값과 Pod 에 실제로 들어간 값을 비교해 보세요. 한도만 적고 요청을 안 적은 컨테이너의 요청은 LimitRange 가 아닌 다른 규칙으로 채워집니다. Pod 의 어노테이션(`metadata.annotations`)에도 단서가 있습니다.',
     "kubectl get limitrange etude-limits -n $NS -o yaml | grep -A8 limits:\n"
     "kubectl get deploy -n $NS -o custom-columns=NAME:.metadata.name,RES:.spec.template.spec.containers[*].resources\n"
     "kubectl get pods -n $NS -o jsonpath='{range .items[*]}{.metadata.labels.app}{\"\\t\"}{.metadata.annotations.kubernetes\\.io/limit-ranger}{\"\\n\"}{end}'\n"
     "kubectl get pods -n $NS -o jsonpath='{range .items[*]}{.metadata.labels.app}{\"\\t\"}{.metadata.annotations.kubernetes\\.io/limit-ranger}{\"\\n\"}{end}' | awk -F'\\t' '$2!=\"\"{print $1}' | sort -u > /tmp/defaults.txt\n"
     "cat /tmp/defaults.txt\n\n"
     "# LimitRanger 는 값을 채우면 Pod 에 kubernetes.io/limit-ranger 어노테이션을 남긴다(무엇을 어느 컨테이너에 채웠는지). 한도만 적은 컨테이너는 요청이 한도와 같은 값으로 먼저 채워져서 LimitRange 가 손대지 않는다. CPU 한도만 빠진 컨테이너, 사이드카만 비어 있는 Pod 도 기본값에 기댄다",
     S4, [chk('기본값에 기대는 Deployment 목록이 맞다',
              '[ -s ' + H + '/rely ] && [ "$(tr -d " \\r\\t" 2>/dev/null < /tmp/defaults.txt | grep -v "^$" | sort -u)" = "$(sort ' + H + '/rely)" ]')])

# ---------- 5. kubectl proxy 와 curl 로 복제본 바꾸기 ----------
S5 = clean() + """
N=$((3 + $(od -An -N1 -tu1 /dev/urandom | tr -d ' ') % 3))
echo "$N" > """ + H + """/n
echo "요청: Deployment worker 의 복제본을 $N 개로 (배포 서버 스크립트와 같은 방식: kubectl proxy 8001 + curl)" > /tmp/ticket.txt
kubectl apply -n "$NS" -f - >/dev/null <<'EOF'
""" + deploy('worker', 'app: worker', 'exec sleep 7200') + """EOF
kubectl rollout status deploy/worker -n "$NS" --timeout=90s >/dev/null 2>&1
true"""
WJ = lambda p: 'kubectl get deploy worker -n "$NS" -o jsonpath=\'' + p + '\' 2>/dev/null'
b.nt('kubectl 없이 API 를 불러 복제본 바꾸기',
     '배포 서버의 스크립트는 kubectl 명령 대신 **`kubectl proxy` 를 띄워 두고 `curl` 로 쿠버네티스 API 를 직접** 부릅니다. 스크립트를 고치기 전에 같은 요청을 손으로 해 보려 합니다. `/tmp/ticket.txt` 의 요청대로 Deployment `worker` 의 복제본 수를 바꾸세요.\n\n'
     '- `kubectl proxy` 를 **8001 포트로 백그라운드에 켜 둔 채** 두세요.\n'
     '- 복제본 수는 **curl 로** 바꿉니다(`kubectl scale`·`edit`·`patch` 는 쓰지 않습니다). 채점은 누가 복제본 수를 바꿨는지도 봅니다.\n'
     '- 바뀐 복제본이 모두 Ready 가 되어야 합니다.',
     '`kubectl proxy --port=8001 &` 을 켜면 `curl http://127.0.0.1:8001/...` 로 인증 없이 API 를 부를 수 있습니다. Deployment 의 API 경로는 `/apis/apps/v1/namespaces/<네임스페이스>/deployments/<이름>` 이고, 복제본 수만 다루는 `scale` 하위 경로가 있습니다. 먼저 GET 으로 모양을 보고, 바꿀 때는 PATCH 와 알맞은 `Content-Type` 헤더를 씁니다.',
     "cat /tmp/ticket.txt\nN=$(grep -o '[0-9][0-9]* 개' /tmp/ticket.txt | cut -d' ' -f1)\n"
     "nohup kubectl proxy --port=8001 >/tmp/proxy.log 2>&1 &\nsleep 1\n"
     "curl -s http://127.0.0.1:8001/apis/apps/v1/namespaces/$NS/deployments/worker/scale\n"
     "curl -s -X PATCH -H 'Content-Type: application/merge-patch+json' -d \"{\\\"spec\\\":{\\\"replicas\\\":$N}}\" http://127.0.0.1:8001/apis/apps/v1/namespaces/$NS/deployments/worker/scale\n"
     "kubectl rollout status deploy/worker -n $NS --timeout=90s\n"
     "kubectl get deploy worker -n $NS --show-managed-fields -o jsonpath='{range .metadata.managedFields[*]}{.manager} {.subresource}{\"\\n\"}{end}'   # curl scale\n\n"
     "# kubectl proxy 는 내 kubeconfig 의 인증을 대신 붙여 로컬 포트로 API 를 열어 준다. scale 하위 자원은 spec.replicas 만 다룬다. PATCH 는 본문 형식을 Content-Type 으로 알려야 한다(merge-patch+json). 서버는 요청한 프로그램 이름(User-Agent)을 managedFields 의 관리자 이름으로 남긴다",
     S5, [chk('kubectl proxy 가 8001 포트에서 API 를 열어 두고 있다', 'curl -s -m 3 http://127.0.0.1:8001/api 2>/dev/null | grep -q \'"versions"\''),
          chk('복제본 수가 요청대로이고 모두 Ready 다',
              'n=$(cat ' + H + '/n); [ -n "$n" ] && [ "$(' + WJ('{.spec.replicas}') + ')" = "$n" ] && [ "$(' + WJ('{.status.readyReplicas}') + ')" = "$n" ]'),
          chk('복제본 수를 curl 로 바꿨다',
              'kubectl get deploy worker -n "$NS" --show-managed-fields -o jsonpath=\'{range .metadata.managedFields[*]}{.manager}{"\\n"}{end}\' | grep -q "^curl"')])

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    5: EX + '''cat /tmp/ticket.txt

# 프록시를 백그라운드로 켜고, scale 하위 경로가 어떻게 생겼는지 먼저 읽어 본다
kubectl proxy --port=8001 >/tmp/proxy.log 2>&1 &
sleep 1
curl -s http://127.0.0.1:8001/apis/apps/v1/namespaces/$NS/deployments/worker/scale

# 같은 주소에 PATCH 로 바꿀 값만 보낸다
curl -s -X PATCH -H 'Content-Type: application/merge-patch+json' -d '{"spec":{"replicas":4}}' http://127.0.0.1:8001/apis/apps/v1/namespaces/$NS/deployments/worker/scale
kubectl rollout status deploy/worker -n $NS --timeout=90s

# kubectl proxy 는 내 kubeconfig 의 인증을 대신 붙여 로컬 포트로 API 를 열어 준다. scale 하위 자원은 spec.replicas 만 다룬다. PATCH 는 본문 형식을 Content-Type 으로 알려야 한다(merge-patch+json)
# 서버는 요청한 프로그램 이름(curl)을 managedFields 에 남긴다: kubectl get deploy worker -o yaml --show-managed-fields''',
})

if __name__ == '__main__':
    preview(b)
