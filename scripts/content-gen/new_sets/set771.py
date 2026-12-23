import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 771: kubectl 로 막힌 곳 들여다보기 (단원 62: 자원·kubectl 도구·Job·Service 심화). 앞 세트: 182/302(logs·exec·cp·port-forward·events·debug 퀴즈), 633(debug 와 임시 컨테이너).
# 학습자 권한(edit)으로 실행 중인 Pod 에 임시 컨테이너를 붙일 수 없다(2026-11-27 다시 확인: patch pods/ephemeralcontainers 가 Forbidden). 그래서 임시 컨테이너 문제는 만들지 않는다.
#
# 겹침 점검 (k8s 터미널 문제 전체와 비교, 세트 641~768 의 파일도 읽음):
#  1 지워진 Pod 의 이벤트: 20:8 / 487:7 / 500:3 은 '살아 있는 Pod 의 이벤트 걸러 보기'. 여기서는 Pod 가 이미 없고(describe·logs 불가) 이벤트에만 남은 포트·컨테이너를 읽는다. 756:2 는 살아 있는 Pod 의 재시작 이유 분류.
#  2 재시작 전 로그: 339:3 은 CrashLoop 중인 단일 컨테이너 Pod. 여기서는 지금은 멀쩡한 Pod 의 두 컨테이너 중 재시작한 쪽의 이전 실행 로그(현재 로그에는 없다).
#  3 컨테이너별 준비 상태: 654:2 는 재시작하는 컨테이너 찾기, 735:6 은 포트 충돌 고치기. 여기서는 재시작한 컨테이너(함정)와 준비 안 된 컨테이너(재시작 0)가 다르다.
#  4 port-forward: 13:5 / 494:1 은 Service·Pod 의 공개 포트 접속. 여기서는 Pod 안 127.0.0.1 에만 열린 관리 포트(Service 에 없음).
#  5 kubectl cp: 484:7 은 파일 하나 꺼내기, 756:5 는 컨테이너 둘 중 지정. 여기서는 회전된 로그 폴더(압축 포함)를 통째로 가져와 로컬에서 세 파일을 합쳐 분석한다.
#  6 debug --copy-to: 633:4 는 명령을 sleep 으로 바꿔 살리기. 여기서는 --set-image 로 같은 설정·볼륨 그대로 새 이미지를 먼저 돌려 본다.
# 퀴즈는 182/302/633 의 logs·port-forward·debug 문항과 다른 각도(Service 대상 port-forward 의 Pod 고정, 컨테이너 상태 jsonpath 필터, 재시작 뒤 원인 추적 순서).
#
# 환경 함정(2026-11-27 측정): busybox sh 가 PID 1 인 컨테이너(sh -c '...; sleep 7200')에서 kubectl exec 로 띄운 명령의 백그라운드(고아) 프로세스가 끝나면, PID 1 셸의 sleep 대기가 끝나 0 으로 종료되고 컨테이너가 재시작된다.
# 그래서 이 세트의 모든 다줄 스크립트는 마지막을 exec sleep 7200 으로 끝낸다(sleep 이 PID 1).

NSA = '-n "$NS"'
RES = '    resources: {requests: {cpu: 10m, memory: 8Mi}, limits: {cpu: 50m, memory: 32Mi}}'
RESN = '    resources: {requests: {cpu: 10m, memory: 16Mi}, limits: {cpu: 50m, memory: 64Mi}}'

CLEAN = ('rm -rf /tmp/*.txt /tmp/evidence; '
         'kubectl delete pod sentry ledger courier gateway ingest billing report report-try -n "$NS" --ignore-not-found --grace-period=1 --wait=true --timeout=45s >/dev/null 2>&1; '
         'kubectl delete service billing -n "$NS" --ignore-not-found >/dev/null 2>&1; '
         'kubectl delete configmap billing-conf report-conf -n "$NS" --ignore-not-found >/dev/null 2>&1')

# ---- 1 지워진 Pod: 점검 실패 이벤트만 남긴다. 실패하는 컨테이너와 포트는 실행마다 다르다. 함께 도는 ledger 는 다른 포트로 실패한다(걸러 보지 않으면 헷갈린다)
S1 = CLEAN + r'''
t=$(date +%s)
P=$((21000 + t % 7000)); D=$((P + 211))
FI=; FR=
PROBE="    livenessProbe:
      tcpSocket: {port: $P}
      initialDelaySeconds: 1
      periodSeconds: 2
      failureThreshold: 1"
if [ $((t % 2)) -eq 0 ]; then FR="$PROBE"; else FI="$PROBE"; fi
kubectl apply -n "$NS" -f - <<YAML >/dev/null
apiVersion: v1
kind: Pod
metadata: {name: sentry}
spec:
  terminationGracePeriodSeconds: 1
  containers:
  - name: intake
    image: busybox:1.36
    command: ["sleep", "7200"]
''' + RES + r'''
$FI
  - name: relay
    image: busybox:1.36
    command: ["sleep", "7200"]
''' + RES + r'''
$FR
---
apiVersion: v1
kind: Pod
metadata: {name: ledger}
spec:
  terminationGracePeriodSeconds: 1
  containers:
  - name: worker
    image: busybox:1.36
    command: ["sleep", "7200"]
''' + RES + r'''
    livenessProbe:
      tcpSocket: {port: $D}
      initialDelaySeconds: 1
      periodSeconds: 2
      failureThreshold: 1
YAML
for i in $(seq 1 90); do
  kubectl get events -n "$NS" --field-selector involvedObject.name=sentry,reason=Unhealthy -o name 2>/dev/null | grep -q . && break
  sleep 1
done
kubectl delete pod sentry -n "$NS" --grace-period=1 --wait=true --timeout=60s >/dev/null 2>&1
true'''

EV1 = 'kubectl get events -n "$NS" --field-selector involvedObject.name=sentry,reason=Unhealthy'

# ---- 2 재시작한 뒤 멀쩡한 Pod: shipper(앞)는 한 번도 재시작하지 않는다. 죽은 쪽은 app 이고, 첫 실행의 오류 줄은 이전 로그에만 있다
S2 = CLEAN + r'''
kubectl apply -n "$NS" -f - <<'YAML' >/dev/null
apiVersion: v1
kind: Pod
metadata: {name: courier}
spec:
  containers:
  - name: shipper
    image: busybox:1.36
    command: ["sh", "-c", "while true; do echo heartbeat; sleep 5; done"]
''' + RES + r'''
  - name: app
    image: busybox:1.36
    command:
    - sh
    - -c
    - |
      if [ ! -f /state/seen ]; then
        touch /state/seen
        echo "boot: connecting to upstream"
        echo "fatal: upstream refused handshake ticket=$(date +%s%N | md5sum | cut -c1-10)"
        exit 3
      fi
      echo "boot: resumed, all good"
      exec sleep 7200
''' + RES + r'''
    volumeMounts: [{name: state, mountPath: /state}]
  volumes: [{name: state, emptyDir: {}}]
YAML
for i in $(seq 1 90); do
  [ "$(kubectl get pod courier -n "$NS" -o jsonpath='{.status.containerStatuses[?(@.name=="app")].restartCount}' 2>/dev/null)" = 1 ] && \
  [ "$(kubectl get pod courier -n "$NS" -o jsonpath='{.status.containerStatuses[?(@.name=="app")].ready}' 2>/dev/null)" = true ] && break
  sleep 1
done
true'''

# ---- 3 gateway: edge 는 한 번 재시작했지만 지금은 멀쩡하고(함정), auth 가 재시작 없이 준비되지 못한다. auth 는 시작할 때 잠금 id 를 /tmp/lock 에 쓴다(실행마다 다름)
S3 = CLEAN + r'''
kubectl apply -n "$NS" -f - <<'YAML' >/dev/null
apiVersion: v1
kind: Pod
metadata: {name: gateway}
spec:
  containers:
  - name: edge
    image: busybox:1.36
    command: ["sh", "-c", "if [ ! -f /state/seen ]; then touch /state/seen; exit 1; fi; exec sleep 7200"]
''' + RES + r'''
    volumeMounts: [{name: state, mountPath: /state}]
  - name: auth
    image: busybox:1.36
    command: ["sh", "-c", "date +%s%N | md5sum | cut -c1-8 > /tmp/lock; exec sleep 7200"]
''' + RES + r'''
    readinessProbe:
      exec: {command: ["sh", "-c", "echo \"lock held by $(cat /tmp/lock)\"; exit 1"]}
      periodSeconds: 3
  - name: metrics
    image: busybox:1.36
    command: ["sleep", "7200"]
''' + RES + r'''
  volumes: [{name: state, emptyDir: {}}]
YAML
for i in $(seq 1 90); do
  [ "$(kubectl get pod gateway -n "$NS" -o jsonpath='{.status.containerStatuses[?(@.name=="edge")].restartCount}' 2>/dev/null)" = 1 ] && \
  [ "$(kubectl get pod gateway -n "$NS" -o jsonpath='{.status.containerStatuses[?(@.name=="edge")].ready}' 2>/dev/null)" = true ] && \
  kubectl get events -n "$NS" --field-selector involvedObject.name=gateway,reason=Unhealthy -o name 2>/dev/null | grep -q . && break
  sleep 1
done
true'''

# ---- 4 billing: 공개 화면은 8080(Service 80), 관리 화면은 127.0.0.1:9100(Service 에 없음). 관리 화면의 값은 시작할 때 만들어진다
S4 = CLEAN + r'''
kubectl apply -n "$NS" -f - <<'YAML' >/dev/null
apiVersion: v1
kind: ConfigMap
metadata: {name: billing-conf}
data:
  default.conf: |
    server { listen 8080; location / { return 200 "public\n"; } }
    server { listen 127.0.0.1:9100; root /srv/admin; }
---
apiVersion: v1
kind: Pod
metadata: {name: billing, labels: {app: billing}}
spec:
  containers:
  - name: app
    image: nginx:1.27
    command: ["sh", "-c", "mkdir -p /srv/admin; date +%s%N | md5sum | cut -c1-12 > /srv/admin/status.txt; exec nginx -g 'daemon off;'"]
''' + RESN + r'''
    volumeMounts: [{name: conf, mountPath: /etc/nginx/conf.d}]
  volumes: [{name: conf, configMap: {name: billing-conf}}]
---
apiVersion: v1
kind: Service
metadata: {name: billing}
spec:
  selector: {app: billing}
  ports: [{port: 80, targetPort: 8080}]
YAML
kubectl wait --for=condition=ready pod/billing -n "$NS" --timeout=60s >/dev/null 2>&1
true'''

# ---- 5 ingest: 접속 기록을 파일로만 남긴다(로그는 한 줄). 500 을 가장 많이 낸 클라이언트는 세 파일을 합쳐야 나온다
#   X(정답) 500: 5+5+5=15 / Y: 첫 파일에서만 9 / Z: 둘째 파일에서만 10 / W: 셋째 파일 500 이 8, 둘째 파일에 503 이 9(5xx 로 세면 W 가 1등) / V: 정상 요청이 가장 많다
S5 = CLEAN + r'''
kubectl apply -n "$NS" -f - <<'YAML' >/dev/null
apiVersion: v1
kind: Pod
metadata: {name: ingest}
spec:
  containers:
  - name: app
    image: busybox:1.36
    command:
    - sh
    - -c
    - |
      mkdir -p /var/log/app
      cd /var/log/app
      S=$(date +%s)
      set -- $(awk -v s="$S" 'BEGIN{srand(s); n=split("192.0.2.11 192.0.2.23 192.0.2.37 192.0.2.48 192.0.2.52 192.0.2.64",a," "); for(i=n;i>1;i--){j=int(rand()*i)+1;t=a[i];a[i]=a[j];a[j]=t}; for(i=1;i<=n;i++) printf "%s ", a[i]}')
      X=$1; Y=$2; Z=$3; W=$4; V=$5
      gen() {
        awk -v seed="$S" -v day="$2" -v plan="$3" -v pool="$1" 'BEGIN{
          srand(seed + day); np = split(plan, pl, ","); nn = split(pool, ip, " ")
          for (i = 1; i <= np; i++) { split(pl[i], f, ":"); for (k = 0; k < f[3]; k++) line(f[1], f[2]) }
          for (k = 0; k < 90; k++) { c = (rand() < 0.5) ? ip[5] : ip[int(rand() * 6) + 1]; st = (rand() < 0.1) ? 404 : 200; line(c, st) }
        }
        function line(c, st) { printf "2026-11-%02d %02d:%02d:%02d %s GET /api/item/%d %d\n", day, 9 + int(rand() * 9), int(rand() * 60), int(rand() * 60), c, int(rand() * 900), st }' | sort > "$4"
      }
      POOL="$X $Y $Z $W $V 192.0.2.99"
      gen "$POOL" 23 "$X:500:5,$Y:500:9" app.log
      gen "$POOL" 22 "$X:500:5,$Z:500:10,$W:503:9" app.log.1
      gen "$POOL" 21 "$X:500:5,$W:500:8" app.log.2
      gzip app.log.2
      echo "ingest started"
      exec sleep 7200
''' + RES + r'''
YAML
kubectl wait --for=condition=ready pod/ingest -n "$NS" --timeout=60s >/dev/null 2>&1
for i in $(seq 1 30); do kubectl exec ingest -n "$NS" -- test -f /var/log/app/app.log.2.gz >/dev/null 2>&1 && break; sleep 1; done
true'''

# ---- 6 report: 설정 값은 ConfigMap(실행마다 다름), 엔진 버전은 이미지가 정한다
S6 = CLEAN + r'''
kubectl create configmap report-conf -n "$NS" --from-literal=mode="nightly-$(date +%s)" >/dev/null
kubectl apply -n "$NS" -f - <<'YAML' >/dev/null
apiVersion: v1
kind: Pod
metadata: {name: report, labels: {app: report}}
spec:
  containers:
  - name: app
    image: busybox:1.36
    command: ["sh", "-c", "echo \"engine=$(busybox | head -1 | cut -d' ' -f2) mode=$(cat /conf/mode)\"; exec sleep 7200"]
''' + RES + r'''
    volumeMounts: [{name: conf, mountPath: /conf}]
  volumes: [{name: conf, configMap: {name: report-conf}}]
YAML
kubectl wait --for=condition=ready pod/report -n "$NS" --timeout=60s >/dev/null 2>&1
true'''

b = SetBuilder(771, 'kubectl 로 막힌 곳 들여다보기: 지워진 Pod 의 이벤트, 재시작 전 로그, 컨테이너별 준비 상태, Pod 안에만 열린 포트, 로그 파일 가져오기, 사본으로 새 이미지 시험',
               'Pod 가 이상할 때 이미지에 도구가 없거나, Pod 가 이미 지워졌거나, 문제가 로그 대신 파일에 남아 있으면 `kubectl get` 만으로는 답이 안 나옵니다. 지워진 Pod 의 이벤트 읽기, 재시작 전에 죽은 컨테이너의 로그 읽기, 컨테이너 셋 중 준비되지 않은 하나 가려내기, Service 에 없는 Pod 안 관리 화면에 터널 열기, 기록 폴더를 통째로 가져와 분석하기, 운영 Pod 는 그대로 두고 사본으로 새 이미지 시험하기를 직접 해 봅니다. 이 실습 환경은 실행 중인 Pod 에 임시 컨테이너를 붙일 권한이 없어 사본 방식을 씁니다. 실습은 `$NS` 네임스페이스에서 합니다.',
               'k8s', 'k8s', 62, 90, '🔎',
               [{"title": "kubectl debug", "url": "https://kubernetes.io/docs/reference/kubectl/generated/kubectl_debug/"},
                {"title": "포트 포워딩으로 앱에 접근하기", "url": "https://kubernetes.io/docs/tasks/access-application-cluster/port-forward-access-application-cluster/"},
                {"title": "kubectl cp", "url": "https://kubernetes.io/docs/reference/kubectl/generated/kubectl_cp/"},
                {"title": "kubectl logs", "url": "https://kubernetes.io/docs/reference/kubectl/generated/kubectl_logs/"}], 771)

# 1
b.nt('지워진 Pod 가 왜 재시작했는지 알고 싶을 때',
     '조금 전에 Pod `sentry` 를 지웠습니다(`kubectl get pod sentry` 는 NotFound). 이 Pod 에는 컨테이너가 둘 있었고, 그중 **한 컨테이너가 살아 있는지 점검(liveness)에 실패해** 재시작되곤 했습니다. 두 가지를 알아내 파일에 저장하세요.\n\n- `/tmp/container.txt`: 점검에 실패한 **컨테이너 이름**\n- `/tmp/port.txt`: 점검이 연결하려던 **포트 번호** (숫자만)\n\n같은 네임스페이스에는 비슷하게 점검에 실패하는 다른 Pod(`ledger`)도 돌고 있으니 헷갈리지 마세요.',
     'Pod 가 없어도 쿠버네티스가 그 Pod 에 대해 남긴 기록은 한동안 조회할 수 있습니다. 대상 이름으로 걸러 보세요.',
     'kubectl get pod sentry -n "$NS"          # NotFound: describe 도 logs 도 쓸 수 없다\n'
     'kubectl get events -n "$NS" --field-selector involvedObject.name=sentry\n'
     'kubectl get events -n "$NS" --field-selector involvedObject.name=sentry,reason=Unhealthy -o jsonpath=\'{.items[0].message}\' | sed \'s/.*:\\([0-9][0-9]*\\): .*/\\1/\' > /tmp/port.txt\n'
     'kubectl get events -n "$NS" --field-selector involvedObject.name=sentry,reason=Unhealthy -o jsonpath=\'{.items[0].involvedObject.fieldPath}\' | sed \'s/.*{\\(.*\\)}.*/\\1/\' > /tmp/container.txt\n'
     'cat /tmp/port.txt /tmp/container.txt\n\n'
     '# Unhealthy 이벤트의 메시지에 "dial tcp IP:포트: connect: connection refused" 가 있고, 이벤트의 대상 칸(fieldPath)에 spec.containers{컨테이너} 가 남는다. 객체는 지워져도 이벤트는 남는다',
     S1, [chk('점검 실패 컨테이너 이름을 저장했다', 'exp=$(' + EV1 + ' -o jsonpath=\'{.items[0].involvedObject.fieldPath}\' | sed \'s/.*{\\(.*\\)}.*/\\1/\'); [ -n "$exp" ] && [ "$(tr -d "[:space:]" < /tmp/container.txt)" = "$exp" ]'),
          chk('점검이 연결하려던 포트를 저장했다', 'exp=$(' + EV1 + ' -o jsonpath=\'{.items[0].message}\' | sed \'s/.*:\\([0-9][0-9]*\\): .*/\\1/\'); [ -n "$exp" ] && [ "$(tr -d "[:space:]" < /tmp/port.txt)" = "$exp" ]')])

# 2
b.nt('재시작한 뒤 멀쩡해 보이는 Pod: 죽기 전에 남긴 줄',
     'Pod `courier` 는 컨테이너가 둘이고 지금은 Running 입니다. 그런데 컨테이너 하나가 시작 직후 한 번 오류를 내고 끝나 재시작된 적이 있습니다. 그때 앱이 남긴 오류 줄에 `ticket=` 뒤로 **발급 번호**가 적혀 있습니다. 그 번호(`=` 뒤의 값만)를 `/tmp/ticket.txt` 에 저장하세요.',
     '컨테이너마다 재시작 횟수가 따로 기록됩니다. 재시작한 쪽을 먼저 찾고, 그 컨테이너의 이전 실행 로그를 보는 옵션을 쓰세요.',
     'kubectl get pod courier -n "$NS" -o jsonpath=\'{range .status.containerStatuses[*]}{.name} {.restartCount}{"\\n"}{end}\'   # app 1, shipper 0\n'
     'kubectl logs courier -n "$NS" -c app                 # 지금 실행의 로그: resumed 만 보인다\n'
     'kubectl logs courier -n "$NS" -c app --previous | sed -n \'s/.*ticket=//p\' > /tmp/ticket.txt\n'
     'cat /tmp/ticket.txt\n\n'
     '# 이전 실행의 로그는 직전 컨테이너 하나분만 남는다. -c 를 빼면 기본 컨테이너(shipper)를 보게 되어 --previous 가 실패한다',
     S2, [chk('Pod 가 한 번 재시작한 상태다', '[ "$(kubectl get pod courier -n "$NS" -o jsonpath=\'{.status.containerStatuses[?(@.name=="app")].restartCount}\')" -ge 1 ]'),
          chk('발급 번호를 저장했다', 'exp=$(kubectl logs courier -n "$NS" -c app --previous 2>/dev/null | sed -n \'s/.*ticket=//p\' | head -1); [ -n "$exp" ] && [ "$(tr -d "[:space:]" < /tmp/ticket.txt)" = "$exp" ]')])

# 3
b.nt('READY 가 2/3 에서 멈춘 Pod: 어느 컨테이너가 준비되지 않았나',
     'Pod `gateway` 의 READY 가 `2/3` 에서 올라가지 않습니다. 컨테이너는 셋이고, 그중 하나는 과거에 재시작한 적도 있습니다. 아래 두 가지를 파일에 저장하세요.\n\n- `/tmp/notready.txt`: **준비되지 않은** 컨테이너의 이름\n- `/tmp/lock.txt`: 그 컨테이너가 시작할 때 `/tmp/lock` 파일에 적어 둔 **잠금 번호**',
     '컨테이너마다 ready 와 재시작 횟수가 따로 기록됩니다. 번호는 그 컨테이너 안에서 읽거나 점검 실패 기록에서 찾을 수 있습니다.',
     'kubectl get pod gateway -n "$NS" -o jsonpath=\'{range .status.containerStatuses[*]}{.name} ready={.ready} restarts={.restartCount}{"\\n"}{end}\'\n'
     'kubectl get pod gateway -n "$NS" -o jsonpath=\'{range .status.containerStatuses[?(@.ready==false)]}{.name}{end}\' > /tmp/notready.txt\n'
     'kubectl exec gateway -n "$NS" -c auth -- cat /tmp/lock > /tmp/lock.txt\n'
     'cat /tmp/notready.txt /tmp/lock.txt\n\n'
     '# 재시작한 컨테이너(edge)는 지금 멀쩡하고, 재시작이 없는 auth 가 준비 점검에 실패 중이다. 점검 실패 메시지는 이벤트("lock held by …")에도 남는다',
     S3, [chk('준비되지 않은 컨테이너 이름을 저장했다', 'exp=$(kubectl get pod gateway -n "$NS" -o jsonpath=\'{range .status.containerStatuses[?(@.ready==false)]}{.name}{end}\'); [ -n "$exp" ] && [ "$(tr -d "[:space:]" < /tmp/notready.txt)" = "$exp" ]'),
          chk('잠금 번호를 저장했다', 'exp=$(kubectl exec gateway -n "$NS" -c auth -- cat /tmp/lock 2>/dev/null | tr -d "[:space:]"); [ -n "$exp" ] && [ "$(tr -d "[:space:]" < /tmp/lock.txt)" = "$exp" ]')])

# 4
b.nt('Service 에 없는 관리 화면의 값 읽기',
     'Pod `billing` 은 공개 화면(Service `billing`, 포트 80)과 별도로, 운영자용 **관리 화면**을 Pod 안의 `127.0.0.1:9100` 에서만 엽니다. Service 에는 이 포트가 없고, 내 터미널은 클러스터 밖이라 Pod 안의 주소로 바로 닿지 않습니다. **Pod 안으로 들어가지 말고(exec 없이), Pod 나 Service 설정은 바꾸지 말고** 내 터미널에서 이 관리 화면의 `/status.txt` 내용을 가져와 `/tmp/status.txt` 에 저장하세요.',
     'Pod 에 직접 터널을 열어 내 컴퓨터의 포트를 Pod 안의 포트로 이어 주는 명령이 있습니다. 터널을 열어 둔 채 다른 곳에서 접속하고, 다 쓰면 터널을 끝내세요.',
     'kubectl port-forward pod/billing 19100:9100 -n "$NS" >/dev/null 2>&1 &\n'
     'pf=$!\n'
     'for i in 1 2 3 4 5 6 7 8 9 10; do curl -sf localhost:19100/status.txt > /tmp/status.txt && break; sleep 1; done\n'
     'kill $pf\n'
     'cat /tmp/status.txt\n\n'
     '# port-forward 는 kubelet 이 Pod 의 네트워크 안에서 연결을 만들어 주기 때문에, 127.0.0.1 에만 열린 포트에도 닿는다. 다른 Pod 나 Service 를 거쳐서는 닿지 않는 포트다',
     S4, [chk('관리 화면의 값을 저장했다', 'exp=$(kubectl exec billing -n "$NS" -c app -- cat /srv/admin/status.txt 2>/dev/null | tr -d "[:space:]"); [ -n "$exp" ] && [ "$(tr -d "[:space:]" < /tmp/status.txt)" = "$exp" ]'),
          chk('관리 포트는 여전히 Pod 안에서만 열려 있다', 'kubectl get configmap billing-conf -n "$NS" -o jsonpath=\'{.data.default\\.conf}\' | grep -q "listen 127.0.0.1:9100" && [ "$(kubectl get service billing -n "$NS" -o jsonpath=\'{.spec.ports[*].port}\')" = 80 ]')])

# 5
b.nt('로그에는 한 줄뿐인 Pod: 파일로 남긴 접속 기록에서 범인 찾기',
     'Pod `ingest` 의 `kubectl logs` 는 한 줄뿐입니다. 이 앱은 접속 기록을 `/var/log/app` 폴더에 파일(`app.log`, 그리고 날짜가 지난 `app.log.1`, 압축된 `app.log.2.gz`)로 남깁니다. 한 줄은 `날짜 시각 클라이언트주소 메서드 경로 상태코드` 입니다.\n\n사흘 동안 상태 코드가 **정확히 500** 인 요청을 가장 많이 만든 클라이언트를 찾으려 합니다. 이 폴더를 **내 터미널의 `/tmp/evidence` 로 가져와서** 분석하고, 그 클라이언트 주소를 `/tmp/client.txt` 에 저장하세요. (가져온 파일은 지우지 마세요)',
     'Pod 안의 폴더를 내 터미널로 복사하는 명령이 있습니다. 오래된 기록은 압축돼 있고, 파일이 셋이라 한 파일만 봐서는 합계를 알 수 없습니다.',
     'kubectl logs ingest -n "$NS"\n'
     'kubectl cp -n "$NS" ingest:/var/log/app /tmp/evidence\n'
     'ls /tmp/evidence\n'
     'cd /tmp/evidence\n'
     '(cat app.log app.log.1; zcat app.log.2.gz) | grep \' 500$\' | cut -d\' \' -f3 | sort | uniq -c | sort -rn | head -3\n'
     '(cat app.log app.log.1; zcat app.log.2.gz) | grep \' 500$\' | cut -d\' \' -f3 | sort | uniq -c | sort -rn | head -1 | tr -s \' \' | cut -d\' \' -f3 > /tmp/client.txt\n\n'
     '# 파일마다 1등이 다르다(한 파일만 보면 틀린다). grep \' 500$\' 로 상태 코드를 정확히 맞춘다: 503 같은 다른 5xx 는 세지 않는다',
     S5, [chk('기록 파일을 내 터미널로 가져왔다', r'''pod() { kubectl exec ingest -n "$NS" -- "$@"; }; m() { md5sum | cut -d' ' -f1; }; ok=1
for f in app.log app.log.1; do w=$(pod cat /var/log/app/$f | m); g=$(find /tmp/evidence -name "$f" -type f 2>/dev/null | head -1 | xargs -r cat | m); [ "$w" = "$g" ] || ok=0; done
g=$(find /tmp/evidence -name app.log.2.gz -type f 2>/dev/null | head -1)
if [ -n "$g" ]; then w=$(pod cat /var/log/app/app.log.2.gz | m); [ "$w" = "$(m < "$g")" ] || ok=0
else w=$(pod zcat /var/log/app/app.log.2.gz | m); g=$(find /tmp/evidence -name app.log.2 -type f 2>/dev/null | head -1 | xargs -r cat | m); [ "$w" = "$g" ] || ok=0; fi
[ $ok = 1 ]'''),
          chk('500 을 가장 많이 만든 클라이언트를 저장했다', r'''exp=$(kubectl exec ingest -n "$NS" -- sh -c 'cd /var/log/app; (cat app.log app.log.1; zcat app.log.2.gz) | grep " 500\$" | cut -d" " -f3 | sort | uniq -c | sort -rn | head -1' | tr -s ' ' | cut -d' ' -f3); [ -n "$exp" ] && [ "$(tr -d "[:space:]" < /tmp/client.txt)" = "$exp" ]''')])

# 6
b.nt('운영 Pod 는 그대로 두고 새 이미지로 먼저 돌려 보기',
     'Pod `report` 는 `busybox:1.36` 으로 서비스 중이고, 시작할 때 엔진 버전과 설정 값(ConfigMap `report-conf` 를 `/conf` 에 마운트)을 한 줄로 출력합니다. 새 이미지 `busybox:1.37` 로 올려도 되는지 보려고 합니다. **`report` 는 건드리지 말고**, 같은 설정과 볼륨을 그대로 가진 **사본 Pod `report-try`** 를 만들되 앱 컨테이너(`app`)의 이미지만 `busybox:1.37` 로 바꾸세요. 사본이 Ready 가 되면 사본이 **출력한 그 줄**을 `/tmp/try.txt` 에 저장하세요.',
     '`kubectl debug` 의 도움말에서 Pod 의 사본을 새 이름으로 만드는 옵션과 컨테이너의 이미지를 바꾸는 옵션을 찾아보세요. 사본이 Ready 가 될 때까지(새 이미지를 받는 동안) 기다린 뒤 로그를 보세요. 이 네임스페이스의 보안 수준을 넘는다는 오류가 나면 도움말의 프로필 옵션을 보세요.',
     'kubectl debug report -n "$NS" --copy-to=report-try --set-image=app=busybox:1.37\n'
     'kubectl wait --for=condition=ready pod/report-try -n "$NS" --timeout=120s\n'
     'for i in 1 2 3 4 5 6 7 8 9 10; do kubectl logs report-try -n "$NS" | head -1 > /tmp/try.txt; [ -s /tmp/try.txt ] && break; sleep 1; done   # Ready 직후에는 로그가 아직 비어 있을 수 있다\n'
     'cat /tmp/try.txt\n\n'
     '# 사본은 원래 Pod 의 명령·볼륨·환경을 그대로 복사하고 --set-image 로 지정한 컨테이너의 이미지만 바꾼다. 원래 Pod 는 재시작도 변경도 없다\n'
     '# --container=app 을 함께 주면 디버그 프로필이 적용되어 baseline 네임스페이스에서는 SYS_PTRACE 때문에 거부된다(--profile=baseline 을 더하면 된다)',
     S6, [chk('원본과 같은 설정으로 새 이미지를 쓰는 사본이 있다', '[ "$(kubectl get pod report-try -n "$NS" -o jsonpath=\'{.spec.containers[?(@.name=="app")].image}\')" = busybox:1.37 ] && [ "$(kubectl get pod report-try -n "$NS" -o jsonpath=\'{.spec.volumes[*].configMap.name}\')" = report-conf ] && [ "$(kubectl get pod report-try -n "$NS" -o jsonpath=\'{.spec.containers[?(@.name=="app")].command}\')" = "$(kubectl get pod report -n "$NS" -o jsonpath=\'{.spec.containers[?(@.name=="app")].command}\')" ]'),
          chk('원래 Pod 는 그대로다', '[ "$(kubectl get pod report -n "$NS" -o jsonpath=\'{.spec.containers[0].image} {.status.containerStatuses[0].restartCount} {.status.containerStatuses[0].ready}\')" = "busybox:1.36 0 true" ]'),
          chk('사본이 출력한 줄을 저장했다', 'mode=$(kubectl get configmap report-conf -n "$NS" -o jsonpath=\'{.data.mode}\'); line=$(kubectl logs report-try -n "$NS" 2>/dev/null | head -1); [ -n "$mode" ] && [ -n "$line" ] && echo "$line" | grep -q "mode=$mode" && grep -qxF "$line" /tmp/try.txt')])

# 7 choice
b.choice('Service 로 포트 포워딩을 켜 두면', 'Pod 가 둘인 Service `web` 에 `kubectl port-forward svc/web 8080:80` 을 켜 두고 `curl localhost:8080` 을 열 번 했습니다. 어떻게 될까요?',
         'kubectl 이 시작할 때 무엇을 고르는지, 그리고 이어진 대상이 사라지면 어떻게 될지 생각해 보세요.',
         ['한 Pod 만 열 번 모두 응답하고, 그 Pod 를 지우면 포워딩이 끊긴다', '두 Pod 가 번갈아 응답하고, 하나를 지워도 나머지로 이어진다', '두 Pod 가 번갈아 응답하지만, 하나를 지우면 포워딩이 끊긴다', '한 Pod 만 응답하지만, 그 Pod 를 지우면 다른 Pod 로 옮겨 간다'], 0,
         '`svc/web` 로 지정해도 kubectl 은 시작할 때 Service 뒤의 Pod 하나를 골라 그 Pod 로 터널을 만듭니다. 로컬에서 열 번 요청해도 같은 Pod 가 응답하고, 그 Pod 를 지우면 `lost connection to pod` 로 끝나며 다른 Pod 로 옮겨 가지 않습니다. 여러 Pod 에 고르게 나눠 보려면 클러스터 안에서 Service 이름으로 요청해야 합니다.')

# 8 fill
b.fill('준비되지 않은 컨테이너만 고르기', 'Pod `gateway` 의 컨테이너 중 `kubectl get pod` 의 READY 칸이 세는 값(준비 상태)이 `false` 인 것의 이름만 뽑으려 합니다. 빈칸을 채우세요.', 'READY 칸은 컨테이너 상태의 어느 필드와 같은 의미인지 떠올려 보세요.',
       "kubectl get pod gateway -o jsonpath='{range .status.containerStatuses[?(@.{0}==false)]}{.name}{end}'", ['ready', 'started', 'restartCount', 'image'], [0],
       '컨테이너 상태(`containerStatuses`)의 `ready` 가 READY 칸이 세는 값입니다. `started` 는 컨테이너가 시작됐는지, `restartCount` 는 재시작 횟수(숫자), `image` 는 이미지 이름이라 `==false` 로 준비 안 된 컨테이너를 고를 수 없습니다.')

# 9 order
b.order('재시작 없이 READY 가 오르지 않는 Pod 를 조사하는 순서', 'Pod 의 READY 가 `2/3` 에서 오르지 않는데 RESTARTS 는 0 입니다. 아래 다섯 단계를 순서대로 놓으세요.\n\n- 컨테이너별 준비 상태를 보는 것은 Pod 전체가 **재시작 없이 일부 컨테이너만 준비되지 않은 상태**임을 안 뒤에 합니다.\n- 준비 점검 설정은 컨테이너마다 달라서 **대상 컨테이너가 정해져야** 읽을 수 있습니다.\n- 점검 실패 메시지는 **점검이 무엇을 하는지** 알아야 뜻을 해석할 수 있습니다.\n- 컨테이너 안에서 직접 확인할 대상은 **실패 메시지가 가리킨 것**입니다.',
        '각 단계가 앞 단계의 어떤 결과를 필요로 하는지 따져 보세요.',
        ['점검 실패 메시지가 가리킨 파일이나 포트를 그 컨테이너 안에서 직접 확인한다', '그 컨테이너의 준비 점검(readinessProbe)이 무엇을 실행하는지 읽는다', 'READY 와 RESTARTS 로 Pod 전체의 상태를 본다', '이벤트에서 그 컨테이너의 점검 실패 메시지를 읽는다', '컨테이너별 ready 값에서 준비되지 않은 컨테이너를 고른다'], [2, 4, 1, 3, 0],
        'Pod 전체의 상태로 범위를 좁히고, 준비되지 않은 컨테이너를 고른 뒤, 그 컨테이너의 점검이 하는 일과 실패 메시지를 맞춰 읽고, 마지막으로 메시지가 가리킨 대상을 컨테이너 안에서 확인합니다. 재시작이 없으므로 이전 실행의 로그는 단서가 되지 않습니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    5: EX + '''kubectl logs ingest -n $NS

# 폴더를 통째로 내 터미널로 가져온다
kubectl cp -n $NS ingest:/var/log/app /tmp/evidence
cd /tmp/evidence
ls

# 압축된 파일은 풀어서 셋을 이어 붙이고, 500 으로 끝나는 줄의 주소(셋째 칸)를 센다
(cat app.log app.log.1; zcat app.log.2.gz) | grep ' 500$' | cut -d' ' -f3 | sort | uniq -c | sort -rn | head -3

echo 10.8.0.23 > /tmp/client.txt

# 파일마다 1등이 다르다(한 파일만 보면 틀린다). grep ' 500$' 로 상태 코드를 정확히 맞춘다: 503 같은 다른 5xx 는 세지 않는다''',
})

if __name__ == '__main__':
    preview(b)
