import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 799: Pod 수명주기·보안·네트워크 정책 손연습 6 (단원 61 채우기).
# 겹침 점검(DB 의 k8s 터미널 퀘스트 전부 + 선택형·채우기·순서 제목 + 단원 61 짝 세트 481·497·646·670·701·720·740·783 과 725·654·714·735·740 은 본문까지 읽음):
#  - 요청 예시로 받은 소재 중 이미 있는 것은 뺐다:
#      · 비루트 UID 고르기 = 646:4(runAsNonRoot + 번호 1000)        · 읽기 전용 루트 + 쓸 곳에 emptyDir = 720:1
#      · 느린 기동을 liveness 로 죽이는 문제 = 654:5(+487:6 startupProbe)  · preStop·유예 시간·롤아웃 중 끊김 = 783 전체·670:3
#      · init 이 서비스를 기다림 = 740:1                              · egress 기본 거부 + DNS + DB = 646:6·670:6·298·740:6
#      · init 의 requests 가 쿼터에 걸림 = 725:2                       · 끝나지 않는 Job(사이드카) = 701:7
#  - 이 세트의 새 각도(모두 "설정을 외워 쓰기"가 아니라 클러스터의 실제 상태·동작을 읽고 고치는 문제):
#      1 init 컨테이너 세 개의 "순서" 가 의존 관계와 어긋나 Init 에서 계속 실패한다 → 목록 순서를 바로잡는다(내용은 못 바꿈). 294·375·740:1 은 원인을 "읽기" 나 "서비스를 만들기" 였다.
#      2 "보안 점검 통과" 표시가 붙은 Pod 일곱 개 중 실제로 root 로 도는 것 찾기: Pod·컨테이너 수준 덮어쓰기, 둘째 컨테이너(사이드카)가 기본 root, runAsNonRoot 만 있어 못 뜬 Pod 까지.
#        481:5(누가 이길까)·481:9(jsonpath 로 설정 읽기)는 설정 값을 읽었다. 여기서는 프로세스의 실제 사용자(id -u)를 모든 컨테이너에서 확인한다.
#      3 egress 정책에 이름 조회 규칙이 "있는데도" 안 되는 이유: `to` 에 podSelector 만 쓰면 정책이 걸린 Pod 와 같은 네임스페이스에서만 고른다(kube-system 의 CoreDNS 는 안 잡힌다).
#        298·646·670 은 53 포트를 "목적지 제한 없이" 열었다. 여기서는 init 이 이 때문에 멈춘 Pod 를 풀고, 53 번을 아무 Pod 에나 열면 안 되는 조건까지 채점한다.
#      4 허용 규칙에 Pod IP(ipBlock /32)를 적어 두어 Deployment 재시작 뒤 막힘 → 라벨로 바꾼다. 새로 만든 Pod 로 행동을 채점한다. 646:2 는 ipBlock 의 except 만 다뤘다.
#      5 쿼터가 가득 찬 상태의 롤링 업데이트(maxSurge 1·maxUnavailable 0)가 새 Pod 를 못 만들어 멈춘다. 345/683:1 은 이미지 오류·퍼센트 계산, 714:2·725:2 는 개수/init 요청량이었다.
#      6 기본 거부(ingress+egress)에서 StatefulSet 피어끼리(kv-0 ↔ kv-1, 헤드리스 이름)를 열기: 받는 쪽 ingress 와 보내는 쪽 egress 둘 다 필요하고, 같은 라벨끼리만 열어야 한다.
#        720:2 는 ingress 만, 720:3 은 같은 네임스페이스 전체였다.
# 퀴즈: 쿼터에 막힌 롤아웃 읽기, 기본 거부에서 피어 접속(양쪽 규칙), maxSurge 값 채우기, 막힌 롤아웃을 풀어 가는 순서. 기존 제목(롤링 업데이트란·롤아웃 진행 보기·실패한 롤아웃 복구·정책은 합쳐진다 등)과 겹치지 않음.
# 샌드박스: 학습자는 edit 역할, PodSecurity baseline, 쿼터(pods 12·limits.cpu 4·requests.cpu 2 …)와 LimitRange etude-limits. 이미지는 busybox 만 쓴다(httpd·nslookup·wget 포함). 모든 Pod 는 terminationGracePeriodSeconds 1.
# NetworkPolicy 는 k3s 내장 컨트롤러가 집행한다(로컬 k3d 에서 정책 뒤 접속 거부를 확인). 정책이 반영되는 데 1~2초 걸려 열림 확인은 다시 시도하고, 막힘 확인은 열림 확인이 통과한 뒤에 한다.
# 5번은 k8s-session.ts 의 QUOTA_HARD limits.cpu=4 (Pod 8개 x 500m 로 쿼터를 꽉 채움)에 의존한다. 복제본을 0 으로 비웠다 올리는 풀이는 채점하지 못해 설명에 금지로만 적었다.
# 3번의 이름 서버 규칙은 kube-system namespaceSelector 만 써도 통과한다(CoreDNS 만 열리는 한 올바른 풀이로 받는다).
# 채점은 모두 상태·행동이다. 정답 값을 학습자가 읽을 수 있는 파일에 두지 않는다(2번 정답은 실행 중인 프로세스의 id 를 채점 때 다시 읽어 구한다).
# 학습자 셸의 기본 네임스페이스는 세션 네임스페이스($NS)다. 체크는 -n "$NS" 를 붙여 확실히 본다.

K = 'kubectl -n "$NS"'
CLEAN = ("rm -rf /tmp/*.txt /tmp/*.yaml /tmp/.t799*; "
         + K + " delete deployment,statefulset,networkpolicy,service --all --ignore-not-found --wait=false >/dev/null 2>&1; "
         "for i in $(seq 1 40); do " + K + " delete pod --all --grace-period=1 --wait=false >/dev/null 2>&1; "
         "[ -z \"$(" + K + " get pod -o name 2>/dev/null)\" ] && break; sleep 1; done")

# 지우는 중이 아닌 Pod 의 이름들(라벨 선택자 $1)
LIVE = lambda sel: (K + " get pod -l " + sel + " --no-headers -o custom-columns=N:.metadata.name,D:.metadata.deletionTimestamp 2>/dev/null"
                    " | awk '$2==\"<none>\"{print $1}'")
DJ = lambda name, path: K + f" get deployment {name} -o jsonpath='{{{path}}}' 2>/dev/null"
# 접속 확인: W 한 번(1초 제한), O 열릴 때까지 최대 3번, B 한 번이라도 막히면 성공
FUNCS = ('W() { kubectl exec -n "$NS" "$1" ${C:+-c "$C"} -- wget -q -T 1 -O /dev/null "http://$2/" >/dev/null 2>&1; }; '
         'O() { for i in 1 2 3; do W "$@" && return 0; sleep 1; done; return 1; }; ')

b = SetBuilder(799, 'Pod 수명주기·보안·네트워크 정책 손연습 6: 순서가 틀린 Init, 실제로 root 로 도는 Pod, 이름 조회가 안 열린 egress 정책, IP 에 묶인 허용 규칙, 쿼터에 막힌 롤아웃, StatefulSet 끼리의 접속',
               '앞 손연습에서 하지 않은 장애를 클러스터의 실제 상태에서 읽고 고칩니다. 의존 관계와 어긋난 init 컨테이너 순서 바로잡기, "보안 점검 통과" 표시가 붙은 Pod 중 실제로 root 로 도는 것 찾기, 이름 조회 규칙이 있는데도 Init 에서 멈춘 Pod 풀기, Pod IP 에 묶인 허용 규칙을 라벨로 바꾸기, 쿼터가 가득 차 멈춘 롤링 업데이트 풀기, 기본 거부 아래에서 StatefulSet Pod 끼리 서로 접속하게 하기를 해 봅니다.',
               'k8s', 'k8s', 61, 90, '🧱',
               [{"title": "Init 컨테이너", "url": "https://kubernetes.io/docs/concepts/workloads/pods/init-containers/"},
                {"title": "Pod 와 컨테이너의 보안 컨텍스트", "url": "https://kubernetes.io/docs/tasks/configure-pod-container/security-context/"},
                {"title": "네트워크 정책", "url": "https://kubernetes.io/docs/concepts/services-networking/network-policies/"},
                {"title": "리소스 쿼터", "url": "https://kubernetes.io/docs/concepts/policy/resource-quotas/"},
                {"title": "Deployment 의 롤링 업데이트", "url": "https://kubernetes.io/docs/concepts/workloads/controllers/deployment/#rolling-update-deployment"}], 799)

# ---------------------------------------------------------------- 1. 순서가 틀린 init
def ledger_yaml(order):
    inits = {
        'fetch-schema': '''      - name: fetch-schema
        image: busybox
        command: ["sh", "-c", "echo fetched >> /work/steps; echo 'CREATE TABLE ledger' > /work/schema.sql"]
        volumeMounts:
        - name: work
          mountPath: /work''',
        'apply-schema': '''      - name: apply-schema
        image: busybox
        command: ["sh", "-c", "[ -s /work/schema.sql ] || { echo 'apply-schema: /work/schema.sql is missing' >&2; exit 1; }; echo applied >> /work/steps"]
        volumeMounts:
        - name: work
          mountPath: /work''',
        'warm-cache': '''      - name: warm-cache
        image: busybox
        command: ["sh", "-c", "grep -q applied /work/steps || { echo 'warm-cache: schema is not applied yet' >&2; exit 1; }; echo warmed >> /work/steps"]
        volumeMounts:
        - name: work
          mountPath: /work''',
    }
    return f'''apiVersion: apps/v1
kind: Deployment
metadata:
  name: ledger
spec:
  replicas: 1
  selector:
    matchLabels:
      app: ledger
  template:
    metadata:
      labels:
        app: ledger
    spec:
      terminationGracePeriodSeconds: 1
      volumes:
      - name: work
        emptyDir: {{}}
      initContainers:
''' + '\n'.join(inits[n] for n in order) + '''
      containers:
      - name: app
        image: busybox
        command: ["sh", "-c", "cat /work/steps; exec sleep 3600"]
        volumeMounts:
        - name: work
          mountPath: /work
'''

S1 = (CLEAN + "\ncat > /tmp/ledger.yaml <<'EOF'\n" + ledger_yaml(['apply-schema', 'warm-cache', 'fetch-schema']) + "EOF\n"
      + K + " apply -f /tmp/ledger.yaml >/dev/null 2>&1\n"
      "for i in $(seq 1 45); do s=$(" + K + " get pod -l app=ledger -o jsonpath='{.items[0].status.initContainerStatuses[0].state.terminated.exitCode}{.items[0].status.initContainerStatuses[0].state.waiting.reason}' 2>/dev/null); "
      "case \"$s\" in *1*|*BackOff*) break;; esac; sleep 1; done\ntrue")
# 이름·이미지·명령의 지문(순서와 무관). 처음 정의의 값
FP = K + (" get deployment ledger -o jsonpath='{range .spec.template.spec.initContainers[*]}{.name}|{.image}|{.command}{\"\\n\"}{end}"
          "{range .spec.template.spec.containers[*]}{.name}|{.image}|{.command}{\"\\n\"}{end}' 2>/dev/null | sort | sha256sum | cut -d' ' -f1")
FP_EXPECT = 'ec773ecb59e103fa8e0fbb784ebaf4bb510f65bf4cb32015fd70bf06640aa85d'
LEDGER_OK = ('ok=1; for i in 1 2 3 4 5 6 7 8; do [ "$(' + DJ('ledger', '.spec.replicas} {.status.replicas} {.status.updatedReplicas} {.status.readyReplicas')
             + ')" = "1 1 1 1" ] && ok=0 && break; sleep 1; done; [ $ok = 0 ]')
LEDGER_POD = LIVE('app=ledger') + ' | head -n 1'

b.nt('새 Pod 가 준비 단계에서 계속 실패한다',
     'Deployment `ledger`(`/tmp/ledger.yaml`)의 Pod 가 `Init:Error` → `Init:CrashLoopBackOff` 를 오가며 앱 컨테이너를 시작하지 못합니다. 이 Pod 는 준비 컨테이너(init) 세 개가 모두 일을 끝내야 앱이 뜹니다.\n\n'
     '준비 컨테이너 세 개의 **이름·이미지·명령은 바꾸지 말고** Deployment 를 고쳐서 새 Pod 가 `Ready` 가 되게 하세요. 새 Pod 가 뜰 때까지 기다린 뒤 끝내세요. (앱 컨테이너는 시작하면 준비 기록 `/work/steps` 를 그대로 출력합니다. 방법은 자유입니다.)',
     '실패하는 준비 컨테이너의 로그(`kubectl logs Pod이름 -c 컨테이너이름`)가 무엇이 없다고 하는지 읽고, 그것을 누가 만드는지 정의에서 찾아보세요. 준비 컨테이너가 어떤 규칙으로 실행되는지는 init 컨테이너 문서에 있습니다.',
     "kubectl get pod -l app=ledger\n"
     "P=$(kubectl get pod -l app=ledger -o jsonpath='{.items[0].metadata.name}')\n"
     "kubectl logs $P -c apply-schema        # /work/schema.sql is missing\n"
     "grep -n 'schema.sql' /tmp/ledger.yaml  # fetch-schema 가 만든다. 그런데 목록에서 apply-schema 보다 뒤에 있다\n"
     "cat > /tmp/ledger.yaml <<'EOF'\n" + ledger_yaml(['fetch-schema', 'apply-schema', 'warm-cache']) + "EOF\n"
     "kubectl apply -f /tmp/ledger.yaml\nkubectl rollout status deploy/ledger --timeout=90s\n"
     "kubectl logs deploy/ledger -c app\n\n"
     "# init 컨테이너는 목록에 적힌 순서대로 하나씩 실행되고, 앞 것이 성공해야 다음 것이 시작된다. 내용은 그대로 두고 순서만 의존 관계(만들기 → 적용 → 데우기)에 맞췄다. 새 Pod 의 기록은 fetched applied warmed 가 된다",
     S1, [chk('Deployment 의 Pod 한 개가 Ready 다', LEDGER_OK),
          chk('준비 컨테이너 세 개가 모두 정상 종료했다', 'p=$(' + LEDGER_POD + '); [ -n "$p" ] && [ "$(' + K + ' get pod "$p" -o jsonpath=\'{range .status.initContainerStatuses[*]}{.state.terminated.exitCode}{" "}{end}\' 2>/dev/null)" = "0 0 0 " ]'),
          chk('앱 컨테이너가 본 준비 기록이 남아 있다', 'p=$(' + LEDGER_POD + '); [ -n "$p" ] && [ "$(kubectl exec -n "$NS" "$p" -c app -- cat /work/steps 2>/dev/null | tr "\\n" " ")" = "fetched applied warmed " ]'),
          chk('준비 컨테이너와 앱 컨테이너의 이름·이미지·명령은 그대로다', '[ "$(' + FP + ')" = ' + FP_EXPECT + ' ]')])

# ---------------------------------------------------------------- 2. 실제로 root 로 도는 Pod
S2 = CLEAN + r'''
seed=$(( $(date +%s) % 7 ))
gen() {
  n=$1; role=$2
  echo "---"
  echo "apiVersion: v1"; echo "kind: Pod"; echo "metadata:"; echo "  name: $n"
  echo "  annotations:"; echo "    security-review: passed"
  echo "spec:"; echo "  terminationGracePeriodSeconds: 1"
  case $role in
    0) printf '  securityContext:\n    runAsUser: 1000\n';;
    2) printf '  securityContext:\n    runAsUser: 0\n';;
    3) printf '  securityContext:\n    runAsNonRoot: true\n    runAsUser: 1000\n';;
    4) printf '  securityContext:\n    runAsUser: 0\n';;
    5) printf '  securityContext:\n    runAsNonRoot: true\n';;
  esac
  echo "  containers:"
  echo "  - name: app"; echo "    image: busybox"; echo '    command: ["sleep", "3600"]'
  echo "    resources:"; printf '      requests: {cpu: 5m, memory: 8Mi}\n      limits: {cpu: 50m, memory: 32Mi}\n'
  case $role in
    0) printf '    securityContext:\n      runAsUser: 0\n';;
    2) printf '    securityContext:\n      readOnlyRootFilesystem: true\n      allowPrivilegeEscalation: false\n      capabilities:\n        drop: ["ALL"]\n';;
    4) printf '    securityContext:\n      runAsUser: 65534\n';;
    6) printf '    securityContext:\n      runAsUser: 1000\n';;
  esac
  if [ $role = 6 ]; then
    echo "  - name: log-shipper"; echo "    image: busybox"; echo '    command: ["sleep", "3600"]'
    echo "    resources:"; printf '      requests: {cpu: 5m, memory: 8Mi}\n      limits: {cpu: 50m, memory: 32Mi}\n'
  fi
}
i=0
for n in auth billing catalog gateway inventory search worker; do
  gen $n $(( (i + seed) % 7 ))
  i=$((i+1))
done > /tmp/.t799pods.yaml
kubectl apply -n "$NS" -f /tmp/.t799pods.yaml >/dev/null 2>&1
rm -f /tmp/.t799pods.yaml
for i in $(seq 1 60); do
  [ "$(kubectl get pod -n "$NS" --field-selector=status.phase=Running --no-headers 2>/dev/null | wc -l)" -ge 6 ] && break; sleep 1
done
true'''
ROOTS = ('truth() { for p in $(' + K + ' get pod -o jsonpath=\'{range .items[?(@.status.phase=="Running")]}{.metadata.name}{"\\n"}{end}\' 2>/dev/null); do '
         'r=0; for c in $(' + K + ' get pod "$p" -o jsonpath=\'{.spec.containers[*].name}\' 2>/dev/null); do '
         'u=$(kubectl exec -n "$NS" "$p" -c "$c" -- id -u 2>/dev/null); [ "$u" = 0 ] && r=1; done; [ $r = 1 ] && echo "$p"; done | sort; }; ')

b.nt('"보안 점검 통과" 표시가 붙은 Pod 중 실제로 root 로 도는 것',
     '이 네임스페이스의 Pod 일곱 개에는 모두 어노테이션 `security-review: passed`(보안 점검 통과)가 붙어 있습니다. 그런데 정말 그런지 확인해 달라는 요청이 왔습니다.\n\n'
     '**컨테이너 중 하나라도 사용자 번호 0(root)으로 실행 중인 Pod** 의 이름을 `/tmp/root_pods.txt` 에 한 줄에 하나씩 저장하세요. 지금 **실행 중(Running)인 Pod** 만 대상입니다. Pod 는 고치거나 지우지 마세요. (읽기만 하는 점검입니다)',
     '설정에 적힌 값만 읽으면 놓치는 경우가 있습니다(Pod 수준과 컨테이너 수준의 덮어쓰기, 컨테이너가 둘인 Pod, 시작하지 못한 Pod). 프로세스가 실제로 어떤 사용자로 도는지는 컨테이너 안에서 `id` 로 물어볼 수 있습니다. 컨테이너가 둘 이상이면 `-c` 로 하나씩 고르세요.',
     "kubectl get pod\nfor p in $(kubectl get pod -o jsonpath='{range .items[?(@.status.phase==\"Running\")]}{.metadata.name}{\"\\n\"}{end}'); do\n"
     "  for c in $(kubectl get pod $p -o jsonpath='{.spec.containers[*].name}'); do\n"
     "    echo \"$p/$c uid=$(kubectl exec $p -c $c -- id -u)\"\n  done\ndone\n"
     "for p in $(kubectl get pod -o jsonpath='{range .items[?(@.status.phase==\"Running\")]}{.metadata.name}{\"\\n\"}{end}'); do\n"
     "  r=0\n  for c in $(kubectl get pod $p -o jsonpath='{.spec.containers[*].name}'); do\n"
     "    [ \"$(kubectl exec $p -c $c -- id -u)\" = 0 ] && r=1\n  done\n  [ $r = 1 ] && echo $p\ndone | sort > /tmp/root_pods.txt\ncat /tmp/root_pods.txt\n\n"
     "# 컨테이너 수준 설정이 Pod 수준을 이긴다. 설정이 없으면 이미지 기본 사용자(busybox 는 root)다. runAsNonRoot 만 있고 사용자 번호가 없으면 root 이미지는 시작조차 못 한다(Running 이 아니다). 컨테이너가 둘이면 둘 다 본다",
     S2, [chk('이름 목록 파일이 있다', '[ -s /tmp/root_pods.txt ]'),
          chk('Pod 는 고치거나 지우지 않았다(일곱 개 모두 그대로, 실행 중인 것은 여섯 개)', '[ "$(' + K + ' get pod --no-headers 2>/dev/null | wc -l)" = 7 ] && [ "$(' + K + ' get pod --field-selector=status.phase=Running --no-headers 2>/dev/null | wc -l)" = 6 ] && [ "$(' + K + ' get pod -o jsonpath=\'{.items[*].metadata.annotations.security-review}\' 2>/dev/null)" = "passed passed passed passed passed passed passed" ] && { mn=; mx=; for t in $(' + K + ' get pod -o jsonpath=\'{range .items[*]}{.metadata.creationTimestamp}{"\\n"}{end}\' 2>/dev/null); do e=$(echo $t | sed "s/.*T//; s/Z//" | awk -F: \'{print $1*3600+$2*60+$3}\'); [ -z "$mn" ] || [ $e -lt $mn ] && mn=$e; [ -z "$mx" ] || [ $e -gt $mx ] && mx=$e; done; [ -n "$mn" ] && { d=$((mx - mn)); [ $d -le 10 ] || [ $d -ge 86390 ]; }; }'),
          chk('저장한 목록이 실제로 root 로 도는 Pod 와 정확히 같다', ROOTS + 't=$(truth); [ "$(echo "$t" | wc -l)" = 4 ] && [ "$(sed "s#^pod/##" /tmp/root_pods.txt | tr -d " \\r" | sed "/^$/d" | sort -u)" = "$t" ]')])

# ---------------------------------------------------------------- 3. 이름 조회 규칙이 있는데도 Init 에서 멈춘 Pod
EGRESS_YAML = '''apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: report-egress
spec:
  podSelector:
    matchLabels:
      app: report
  policyTypes:
  - Egress
  egress:
  - to:
    - podSelector:
        matchLabels:
          app: db
    ports:
    - protocol: TCP
      port: 8080
  - to:
    - podSelector:
        matchLabels:
          k8s-app: kube-dns
    ports:
    - protocol: UDP
      port: 53
    - protocol: TCP
      port: 53
'''
S3 = CLEAN + r'''
cat > /tmp/.t799base.yaml <<'EOF'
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
    image: busybox
    command: ["sh", "-c", "mkdir -p /www; echo ok > /www/index.html; exec httpd -f -p 8080 -h /www"]
---
apiVersion: v1
kind: Pod
metadata:
  name: cache
  labels:
    app: cache
spec:
  terminationGracePeriodSeconds: 1
  containers:
  - name: cache
    image: busybox
    command: ["sh", "-c", "mkdir -p /www; echo ok > /www/index.html; exec httpd -f -p 8080 -h /www"]
---
apiVersion: v1
kind: Pod
metadata:
  name: tool
  labels:
    app: tool
spec:
  terminationGracePeriodSeconds: 1
  containers:
  - name: tool
    image: busybox
    command: ["sh", "-c", "mkdir -p /www; echo ok > /www/index.html; exec httpd -f -p 53 -h /www"]
EOF
kubectl apply -n "$NS" -f /tmp/.t799base.yaml >/dev/null 2>&1
rm -f /tmp/.t799base.yaml
kubectl create service clusterip db -n "$NS" --tcp=8080:8080 >/dev/null 2>&1
cat > /tmp/report-egress.yaml <<'EOF'
''' + EGRESS_YAML + r'''EOF
cat > /tmp/report.yaml <<'EOF'
apiVersion: apps/v1
kind: Deployment
metadata:
  name: report
spec:
  replicas: 1
  selector:
    matchLabels:
      app: report
  template:
    metadata:
      labels:
        app: report
    spec:
      terminationGracePeriodSeconds: 1
      initContainers:
      - name: wait-db
        image: busybox
        env:
        - name: NS
          valueFrom:
            fieldRef:
              fieldPath: metadata.namespace
        command: ["sh", "-c", "sleep 6; until nslookup db.$NS.svc.cluster.local >/dev/null 2>&1 && wget -q -T 2 -O /dev/null http://db:8080/; do echo waiting for db; sleep 2; done"]
      containers:
      - name: app
        image: busybox
        command: ["sh", "-c", "echo report started; exec sleep 3600"]
EOF
kubectl wait -n "$NS" --for=condition=Ready pod/db pod/cache pod/tool --timeout=60s >/dev/null 2>&1
kubectl apply -n "$NS" -f /tmp/report-egress.yaml >/dev/null 2>&1
sleep 2
kubectl apply -n "$NS" -f /tmp/report.yaml >/dev/null 2>&1
for t in 1 2 3; do
  for i in $(seq 1 30); do
    [ -n "$(kubectl logs -n "$NS" deploy/report -c wait-db 2>/dev/null | head -n 1)" ] && break; sleep 1
  done
  kubectl get pod -n "$NS" -l app=report -o jsonpath='{.items[0].status.initContainerStatuses[0].state.running.startedAt}' 2>/dev/null | grep -q . && break
  kubectl delete pod -n "$NS" -l app=report --grace-period=1 >/dev/null 2>&1; sleep 2
done
true'''
REPORT_POD = LIVE('app=report') + ' | head -n 1'
b.nt('db 는 멀쩡히 떠 있는데 Init 에서 기다리기만 하는 Pod',
     'Deployment `report`(`/tmp/report.yaml`)의 Pod 는 앱을 시작하기 전에 init 컨테이너 `wait-db` 가 서비스 `db`(포트 8080)에 접속되는지 확인하며 기다립니다. `db` Pod 와 서비스는 정상인데 `report` Pod 는 `Init:0/1` 에서 멈춰 있습니다.\n\n'
     '이 Pod 는 NetworkPolicy `report-egress`(`/tmp/report-egress.yaml`)로 **나가는 접속**이 제한돼 있습니다. 제한은 유지한 채 Pod 가 `Running` 이 되게 하세요. 나가는 접속은 `db` 의 8080 과 이름을 풀 때 필요한 클러스터의 이름 서버로만 열려 있어야 하고, 다른 Pod 로는 어떤 포트로도 나가지 못해야 합니다. Deployment 는 고칠 필요가 없습니다. Pod 가 `Ready` 가 될 때까지 기다린 뒤 끝내세요.',
     '`report` 와 같은 라벨(`app=report`)을 단 임시 Pod 를 띄워 이름 조회(`nslookup`)와 `wget` 을 직접 해 보면 같은 처지에서 어디서 막히는지 알 수 있습니다. 정책의 `to` 에 적은 선택자가 어디에 있는 Pod 를 고르는지는 네트워크 정책 문서에서 확인하세요.',
     "kubectl get pod -l app=report\nkubectl logs deploy/report -c wait-db | tail -2\nkubectl get pod -n kube-system -l k8s-app=kube-dns --show-labels | head -3\n"
     "# 이름 조회 규칙의 to 가 podSelector 만 있어 정책이 걸린 Pod 와 같은 네임스페이스에서만 CoreDNS 를 찾는다. 네임스페이스도 함께 고른다(같은 항목 안에 두 선택자 = AND)\n"
     "cat > /tmp/report-egress.yaml <<'EOF'\n" + EGRESS_YAML.replace("""    - podSelector:
        matchLabels:
          k8s-app: kube-dns""", """    - namespaceSelector:
        matchLabels:
          kubernetes.io/metadata.name: kube-system
      podSelector:
        matchLabels:
          k8s-app: kube-dns""") + "EOF\n"
     "kubectl apply -f /tmp/report-egress.yaml\nkubectl wait --for=condition=Ready pod -l app=report --timeout=90s\nkubectl get pod -l app=report",
     S3, [chk('report Pod 가 Init 을 마치고 Ready 다', 'ok=1; for i in 1 2 3 4 5 6 7 8 9 10; do [ "$(' + DJ('report', '.spec.replicas} {.status.replicas} {.status.updatedReplicas} {.status.readyReplicas') + ')" = "1 1 1 1" ] && ok=0 && break; sleep 1; done; [ $ok = 0 ]'),
          chk('Pod 안에서 이름으로 db 에 접속된다', FUNCS + 'p=$(' + REPORT_POD + '); [ -n "$p" ] && C=app && for i in 1 2 3; do kubectl exec -n "$NS" "$p" -c app -- nslookup db.$NS.svc.cluster.local >/dev/null 2>&1 && W "$p" db:8080 && exit 0; sleep 1; done; exit 1'),
          chk('db 가 아닌 Pod 로는 나가지 못한다', FUNCS + 'p=$(' + REPORT_POD + '); ip=$(' + K + ' get pod cache -o jsonpath=\'{.status.podIP}\' 2>/dev/null); [ -n "$p" ] && [ -n "$ip" ] && C=app && ! W "$p" "$ip:8080"'),
          chk('이름 서버가 아닌 Pod 의 53 번 포트로도 나가지 못한다', FUNCS + 'p=$(' + REPORT_POD + '); ip=$(' + K + ' get pod tool -o jsonpath=\'{.status.podIP}\' 2>/dev/null); [ -n "$p" ] && [ -n "$ip" ] && C=app && ! W "$p" "$ip:53"')])

# ---------------------------------------------------------------- 4. IP 에 묶인 허용 규칙
STORE_YAML = r'''cat > /tmp/.t799store.yaml <<'EOF'
apiVersion: v1
kind: Pod
metadata:
  name: store
  labels:
    app: store
spec:
  terminationGracePeriodSeconds: 1
  containers:
  - name: store
    image: busybox
    command: ["sh", "-c", "mkdir -p /www; echo ok > /www/index.html; exec httpd -f -p 8080 -h /www"]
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
  - name: stranger
    image: busybox
    command: ["sleep", "3600"]
---
apiVersion: apps/v1
kind: Deployment
metadata:
  name: shop
spec:
  replicas: 1
  selector:
    matchLabels:
      app: shop
  template:
    metadata:
      labels:
        app: shop
    spec:
      terminationGracePeriodSeconds: 1
      containers:
      - name: shop
        image: busybox
        command: ["sleep", "3600"]
EOF
'''
S4 = CLEAN + "\n" + STORE_YAML + r'''
kubectl apply -n "$NS" -f /tmp/.t799store.yaml >/dev/null 2>&1
rm -f /tmp/.t799store.yaml
kubectl create service clusterip store -n "$NS" --tcp=8080:8080 >/dev/null 2>&1
kubectl wait -n "$NS" --for=condition=Ready pod --all --timeout=60s >/dev/null 2>&1
kubectl rollout status deploy/shop -n "$NS" --timeout=60s >/dev/null 2>&1
for t in 1 2 3; do
  old=$(kubectl get pod -n "$NS" -l app=shop -o jsonpath='{.items[0].status.podIP}')
  cat > /tmp/store-in.yaml <<EOF
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: default-deny-in
spec:
  podSelector: {}
  policyTypes:
  - Ingress
---
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: store-in
spec:
  podSelector:
    matchLabels:
      app: store
  policyTypes:
  - Ingress
  ingress:
  - from:
    - ipBlock:
        cidr: $old/32
    ports:
    - protocol: TCP
      port: 8080
EOF
  kubectl apply -n "$NS" -f /tmp/store-in.yaml >/dev/null 2>&1
  kubectl rollout restart deploy/shop -n "$NS" >/dev/null 2>&1
  sleep 2
  kubectl rollout status deploy/shop -n "$NS" --timeout=60s >/dev/null 2>&1
  new=$(kubectl get pod -n "$NS" -l app=shop --no-headers -o custom-columns=N:.metadata.name,D:.metadata.deletionTimestamp,I:.status.podIP | awk '$2=="<none>"{print $3}' | head -n 1)
  [ -n "$new" ] && [ "$new" != "$old" ] && break
done
for i in $(seq 1 10); do
  p=$(kubectl get pod -n "$NS" -l app=shop --no-headers -o custom-columns=N:.metadata.name,D:.metadata.deletionTimestamp | awk '$2=="<none>"{print $1}' | head -n 1)
  kubectl exec -n "$NS" "$p" -- wget -q -T 1 -O /dev/null http://store:8080/ >/dev/null 2>&1 || break; sleep 1
done
true'''
SHOP_POD = LIVE('app=shop') + ' | head -n 1'
b.nt('Deployment 를 재시작한 뒤부터 store 에 접속하지 못하는 shop',
     '이 네임스페이스에는 Pod `store`(8080)와 서비스 `store`, Deployment `shop`, Pod `stranger` 가 있고, 정책 `default-deny-in`(들어오는 접속을 모두 거부)과 `store-in`(store 로 들어오는 8080 접속 허용)이 걸려 있습니다(`/tmp/store-in.yaml`). `shop` 은 `store` 에 접속해야 하고 `stranger` 는 접속하면 안 됩니다.\n\n'
     '어제까지는 `shop` 이 잘 접속했는데 `shop` 을 재시작(재배포)한 뒤부터 접속이 안 됩니다. 원인을 찾아 고치세요. 고친 뒤에는 `shop` 의 Pod 가 **몇 번을 다시 만들어져도** 계속 접속되어야 하고, `stranger` 는 계속 막혀야 하며, `default-deny-in` 은 그대로 둡니다.',
     '`shop` Pod 의 IP(`kubectl get pod -o wide`)와 정책의 허용 규칙(`kubectl describe networkpolicy store-in`)을 나란히 놓고 보세요. Pod 가 다시 만들어져도 변하지 않는 것은 무엇인지 생각해 보세요.',
     "kubectl get pod -l app=shop -o wide          # 지금 IP\nkubectl describe networkpolicy store-in        # 허용 대상이 어떤 IP 인가\n"
     "kubectl patch networkpolicy store-in --type=json -p '[{\"op\":\"replace\",\"path\":\"/spec/ingress/0/from/0\",\"value\":{\"podSelector\":{\"matchLabels\":{\"app\":\"shop\"}}}}]'\n"
     "kubectl exec deploy/shop -- wget -q -T 2 -O- http://store:8080/\n\n"
     "# 허용 규칙이 옛 Pod 의 IP(/32) 하나였다. Pod 는 다시 만들어질 때마다 새 IP 를 받으므로 라벨(podSelector)로 고른다. 모두 막는 정책은 그대로 두고 허용 쪽만 바꿨다",
     S4, [chk('지금 떠 있는 shop Pod 가 store 에 이름으로 접속된다', FUNCS + 'p=$(' + SHOP_POD + '); [ -n "$p" ] && O "$p" store:8080'),
          chk('새로 만든 shop Pod 도 store 에 접속된다', 'n=chk$(date +%s%N | tail -c 7); L=$(' + K + ' get deployment shop -o go-template=\'{{range $k,$v := .spec.template.metadata.labels}}{{$k}}={{$v}},{{end}}\' 2>/dev/null)etude-check=799; ' + K + ' delete pod -l etude-check=799 --ignore-not-found --grace-period=1 --wait=false >/dev/null 2>&1; '
              + K + ' run $n --image=busybox --restart=Never --labels="$L" --command -- sh -c \'for i in 1 2 3 4; do wget -q -T 1 -O /dev/null http://store:8080/ && exit 0; sleep 1; done; exit 1\' >/dev/null 2>&1; '
              'r=1; for i in $(seq 1 10); do s=$(' + K + ' get pod $n -o jsonpath=\'{.status.phase}\' 2>/dev/null); [ "$s" = Succeeded ] && r=0 && break; [ "$s" = Failed ] && break; sleep 1; done; '
              + K + ' delete pod $n --ignore-not-found --grace-period=1 --wait=false >/dev/null 2>&1; [ $r = 0 ]'),
          chk('shop 이 아닌 stranger 는 store 에 접속하지 못한다', FUNCS + '! W stranger store:8080'),
          chk('모두 막는 정책은 그대로다', '[ "$(' + K + ' get networkpolicy default-deny-in -o jsonpath=\'{.spec.podSelector}{.spec.policyTypes}{.spec.ingress}\' 2>/dev/null)" = "{}[\\"Ingress\\"]" ]')])

# ---------------------------------------------------------------- 5. 쿼터에 막힌 롤아웃
def ship_yaml(v):
    return f'''apiVersion: apps/v1
kind: Deployment
metadata:
  name: ship
spec:
  replicas: 8
  strategy:
    type: RollingUpdate
    rollingUpdate:
      maxSurge: 1
      maxUnavailable: 0
  selector:
    matchLabels:
      app: ship
  template:
    metadata:
      labels:
        app: ship
    spec:
      terminationGracePeriodSeconds: 1
      containers:
      - name: app
        image: busybox
        env:
        - name: VERSION
          value: {v}
        command: ["sh", "-c", "echo version $VERSION; exec sleep 3600"]
        resources:
          requests:
            cpu: 10m
            memory: 16Mi
          limits:
            cpu: 500m
            memory: 32Mi
'''
S5 = (CLEAN + "\ncat > /tmp/.t799ship1.yaml <<'EOF'\n" + ship_yaml('v1') + "EOF\ncat > /tmp/ship.yaml <<'EOF'\n" + ship_yaml('v2') + "EOF\n"
      + K + " apply -f /tmp/.t799ship1.yaml >/dev/null 2>&1\nrm -f /tmp/.t799ship1.yaml\n"
      + K + " rollout status deploy/ship --timeout=120s >/dev/null 2>&1\n"
      + K + " apply -f /tmp/ship.yaml >/dev/null 2>&1\n"
      "for i in $(seq 1 40); do " + K + " get rs -o jsonpath='{range .items[*]}{.status.conditions[*].reason}{\"\\n\"}{end}' 2>/dev/null | grep -q FailedCreate && break; sleep 1; done\ntrue")
SHIP_OK = ('ok=1; for i in 1 2 3 4 5 6 7 8; do [ "$(' + DJ('ship', '.spec.replicas} {.status.replicas} {.status.updatedReplicas} {.status.readyReplicas} {.status.availableReplicas')
           + ')" = "8 8 8 8 8" ] && ok=0 && break; sleep 1; done; [ $ok = 0 ]')
b.nt('환경 변수를 바꿔 롤아웃을 걸었는데 새 Pod 가 하나도 생기지 않는다',
     'Deployment `ship`(Pod 8개, `/tmp/ship.yaml`)의 환경 변수 `VERSION` 을 `v1` 에서 `v2` 로 바꿔 적용했는데, `kubectl get deployment ship` 의 `UP-TO-DATE` 가 `0` 에서 움직이지 않습니다. 서비스는 옛 Pod 8개가 계속 받고 있습니다.\n\n'
     '원인을 찾아 고쳐서 Pod 8개가 모두 새 설정(`v2`)으로 `Ready` 가 되게 하세요. 조건: 복제본은 8개 그대로(0 개로 비우지 마세요), Pod 하나의 CPU limit(`500m`)도 그대로, 롤링 업데이트 방식을 유지해 서비스가 끊기지 않게 하고, Deployment 를 지우고 다시 만들지 않습니다. 끝까지 롤아웃된 것을 확인한 뒤 끝내세요.',
     '새 Pod 를 만드는 것은 ReplicaSet 입니다. 새 ReplicaSet 의 이벤트(`kubectl describe rs`)와 네임스페이스 쿼터(`kubectl describe quota`)를 나란히 보세요. 롤링 업데이트가 새 Pod 와 옛 Pod 를 어떤 순서로 바꾸는지 정하는 값은 Deployment 의 strategy 에 있습니다.',
     "kubectl get deployment ship\nkubectl get rs\nkubectl describe rs | grep -i quota        # exceeded quota ... limits.cpu\nkubectl describe quota                      # limits.cpu 4 / 4 (옛 Pod 8개 x 500m)\n"
     "kubectl patch deployment ship -p '{\"spec\":{\"strategy\":{\"rollingUpdate\":{\"maxSurge\":0,\"maxUnavailable\":1}}}}'\n"
     "kubectl rollout status deployment/ship --timeout=120s\nkubectl get deployment ship\n\n"
     "# maxSurge 1 은 새 Pod 를 먼저 하나 더 띄워 9개가 되게 하는데, 옛 Pod 8개가 limits.cpu 쿼터(4 = 500m x 8)를 다 쓰고 있어 새 Pod 가 거부된다. maxUnavailable 0 이라 옛 Pod 를 먼저 줄이지도 못해 교착이다. maxSurge 0 + maxUnavailable 1 이면 옛 Pod 를 하나 내리고 그 자리에 새 Pod 를 띄운다",
     S5, [chk('복제본 8개가 모두 새 설정으로 Ready 다', SHIP_OK),
          chk('Pod 가 모두 VERSION=v2 로 떠 있다', '[ "$(' + K + ' get pod -l app=ship -o jsonpath=\'{range .items[*]}{.spec.containers[0].env[?(@.name=="VERSION")].value}{"\\n"}{end}\' 2>/dev/null | sort | uniq -c | tr -s " ")" = " 8 v2" ]'),
          chk('Pod 하나의 CPU limit 은 그대로이고 롤링 업데이트 방식이다', '[ "$(' + DJ('ship', '.spec.template.spec.containers[0].resources.limits.cpu} {.spec.strategy.type') + ')" = "500m RollingUpdate" ]'),
          chk('Deployment 를 지우고 다시 만들지 않았다(개정 번호 2 이상)', 'r=$(' + K + ' get deployment ship -o jsonpath=\'{.metadata.annotations.deployment\\.kubernetes\\.io/revision}\' 2>/dev/null); [ "${r:-0}" -ge 2 ] 2>/dev/null')])

# ---------------------------------------------------------------- 6. StatefulSet 피어
S6 = CLEAN + r'''
cat > /tmp/.t799kv.yaml <<'EOF'
apiVersion: v1
kind: Service
metadata:
  name: kv
spec:
  clusterIP: None
  selector:
    app: kv
  ports:
  - port: 8080
---
apiVersion: apps/v1
kind: StatefulSet
metadata:
  name: kv
spec:
  serviceName: kv
  replicas: 2
  podManagementPolicy: Parallel
  selector:
    matchLabels:
      app: kv
  template:
    metadata:
      labels:
        app: kv
    spec:
      terminationGracePeriodSeconds: 1
      containers:
      - name: kv
        image: busybox
        command: ["sh", "-c", "mkdir -p /www; hostname > /www/index.html; exec httpd -f -p 8080 -h /www"]
---
apiVersion: v1
kind: Pod
metadata:
  name: web
  labels:
    app: web
spec:
  terminationGracePeriodSeconds: 1
  containers:
  - name: web
    image: busybox
    command: ["sleep", "3600"]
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
  - name: stranger
    image: busybox
    command: ["sleep", "3600"]
---
apiVersion: v1
kind: Pod
metadata:
  name: intake
  labels:
    app: intake
spec:
  terminationGracePeriodSeconds: 1
  containers:
  - name: intake
    image: busybox
    command: ["sh", "-c", "mkdir -p /www; echo ok > /www/index.html; exec httpd -f -p 8080 -h /www"]
EOF
cat > /tmp/policies.yaml <<'EOF'
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: default-deny-all
spec:
  podSelector: {}
  policyTypes:
  - Ingress
  - Egress
---
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: allow-dns
spec:
  podSelector: {}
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
---
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: kv-from-web
spec:
  podSelector:
    matchLabels:
      app: kv
  policyTypes:
  - Ingress
  ingress:
  - from:
    - podSelector:
        matchLabels:
          app: web
    ports:
    - protocol: TCP
      port: 8080
---
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: web-to-kv
spec:
  podSelector:
    matchLabels:
      app: web
  policyTypes:
  - Egress
  egress:
  - to:
    - podSelector:
        matchLabels:
          app: kv
    ports:
    - protocol: TCP
      port: 8080
---
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: open-intake
spec:
  podSelector:
    matchLabels:
      app: intake
  policyTypes:
  - Ingress
  ingress:
  - ports:
    - protocol: TCP
      port: 8080
---
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: stranger-out
spec:
  podSelector:
    matchLabels:
      app: stranger
  policyTypes:
  - Egress
  egress:
  - {}
EOF
kubectl apply -n "$NS" -f /tmp/.t799kv.yaml >/dev/null 2>&1
rm -f /tmp/.t799kv.yaml
kubectl wait -n "$NS" --for=condition=Ready pod --all --timeout=90s >/dev/null 2>&1
kubectl apply -n "$NS" -f /tmp/policies.yaml >/dev/null 2>&1
for i in $(seq 1 10); do
  kubectl exec -n "$NS" kv-0 -- wget -q -T 1 -O /dev/null http://kv-1.kv:8080/ >/dev/null 2>&1 || break; sleep 1
done
true'''
PEERS_YAML = '''apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: kv-peers
spec:
  podSelector:
    matchLabels:
      app: kv
  policyTypes:
  - Ingress
  - Egress
  ingress:
  - from:
    - podSelector:
        matchLabels:
          app: kv
    ports:
    - protocol: TCP
      port: 8080
  egress:
  - to:
    - podSelector:
        matchLabels:
          app: kv
    ports:
    - protocol: TCP
      port: 8080
'''
b.nt('NetworkPolicy 를 걸었더니 StatefulSet 의 Pod 끼리 서로 접속하지 못한다',
     'StatefulSet `kv`(Pod `kv-0`, `kv-1`, 헤드리스 서비스 `kv`, 포트 8080)의 두 Pod 는 서로의 이름(`kv-1.kv`, `kv-0.kv`)으로 접속해 데이터를 주고받아야 합니다. 이 네임스페이스에는 `default-deny-all`(들어오고 나가는 접속 모두 거부), `allow-dns`(이름 조회 허용), `kv-from-web`·`web-to-kv`(`web` Pod 가 `kv` 에 접속하도록 허용)가 걸려 있습니다. 점검용 Pod `intake` 는 누구나 접속할 수 있고 `stranger` 는 어디로든 나갈 수 있게 열려 있습니다(`open-intake`, `stranger-out`). 정책은 모두 `/tmp/policies.yaml` 에 있습니다. 정책을 건 뒤로 `kv` Pod 끼리 접속이 안 됩니다.\n\n'
     '`kv-0` 과 `kv-1` 이 **서로의 이름으로 8080 에 접속**되게 하세요. 그 밖의 접속은 지금처럼 유지합니다: `web` 은 계속 `kv` 에 접속되고, `stranger` 는 `kv` 에 접속하지 못하며, `kv` 도 `intake` 로 나가지 못합니다. 기존 정책은 그대로 두고 필요한 정책을 더하세요.',
     '`kv-0` 안에서 `kv-1.kv` 로 `wget` 을 해 보고, 지금 걸린 정책들이 `kv` Pod 에 어떤 방향으로 걸리는지 `kubectl describe networkpolicy` 로 읽어 보세요.',
     "kubectl exec kv-0 -- wget -q -T 2 -O- http://kv-1.kv:8080/     # 막힘\nkubectl get networkpolicy\n"
     "cat > /tmp/peers.yaml <<'EOF'\n" + PEERS_YAML + "EOF\n"
     "kubectl apply -f /tmp/peers.yaml\nkubectl exec kv-0 -- wget -q -T 2 -O- http://kv-1.kv:8080/\nkubectl exec kv-1 -- wget -q -T 2 -O- http://kv-0.kv:8080/\n\n"
     "# 기본 거부가 들어오고 나가는 쪽 모두에 걸려 있다. kv 끼리는 받는 쪽(ingress)과 보내는 쪽(egress)을 둘 다 열어야 한다. 선택자는 app=kv 하나만 써서 같은 라벨끼리만 열었다(podSelector: {} 로 열면 stranger 도 들어온다)",
     S6, [chk('kv-0 에서 kv-1 로 이름으로 접속된다', FUNCS + 'C= O kv-0 kv-1.kv:8080'),
          chk('kv-1 에서 kv-0 으로 이름으로 접속된다', FUNCS + 'C= O kv-1 kv-0.kv:8080'),
          chk('web 은 계속 kv 에 접속된다', FUNCS + 'O web kv-0.kv:8080 && O web kv-1.kv:8080'),
          chk('kv 밖에서는 kv 로 들어오지 못하고, kv 가 나갈 수 있는 곳도 늘지 않았다', FUNCS + 'ip=$(' + K + ' get pod intake -o jsonpath=\'{.status.podIP}\' 2>/dev/null); [ -n "$ip" ] && O stranger "$ip:8080" && ! W stranger kv-0.kv:8080 && ! W stranger kv-1.kv:8080 && ! W kv-0 "$ip:8080" && ! W kv-1 "$ip:8080"'),
          chk('기존 정책 여섯 개는 그대로 있다', '[ "$(' + K + ' get networkpolicy default-deny-all allow-dns kv-from-web web-to-kv open-intake stranger-out --no-headers 2>/dev/null | wc -l)" = 6 ]')])

# ---------------------------------------------------------------- 퀴즈
b.choice('쿼터가 가득 찬 네임스페이스에서 롤아웃이 시작도 못 한다',
         'Deployment 의 복제본 6개가 네임스페이스 쿼터(`limits.cpu`)를 거의 다 쓰고 있습니다. 전략은 `maxSurge: 1`, `maxUnavailable: 0` 입니다. 새 이미지를 올렸더니 `kubectl rollout status` 가 오랫동안 `0 out of 6 new replicas have been updated` 에서 움직이지 않는데, 서비스는 계속 응답합니다. 가장 알맞은 설명은?',
         '롤링 업데이트가 새 Pod 와 옛 Pod 중 무엇을 먼저 바꾸는지, 그리고 Pod 를 만드는 쪽이 어디서 거부당하는지 떠올려 보세요.',
         ['새 Pod 를 먼저 더 띄워야 하는데 쿼터가 가득 차 못 만들고, 옛 Pod 도 못 줄인다',
          '새 이미지를 받지 못한 새 Pod 가 ImagePullBackOff 에 빠져, 옛 Pod 를 모두 지켜 두고 있다',
          '진행 기한이 지나기 전에는 롤아웃이 새 Pod 를 만들지 않도록 일부러 기다리고 있다',
          '롤링 업데이트는 쿼터와 무관하므로 컨트롤러 응답이 늦는 일시적인 지연일 뿐이다'], 0,
         '`maxSurge: 1` 은 옛 Pod 를 줄이기 전에 새 Pod 를 하나 더 만들어 두는 설정이고, `maxUnavailable: 0` 은 옛 Pod 를 먼저 줄일 수 없게 합니다. 쿼터가 가득 차면 새 ReplicaSet 의 Pod 생성이 `exceeded quota` 로 거부되어(`kubectl describe rs`) 양쪽이 서로를 기다리는 교착이 됩니다. 옛 Pod 가 계속 서비스하니 장애처럼 보이지 않는 것이 함정입니다. 이미지 오류였다면 새 Pod 가 만들어진 뒤 ImagePullBackOff 로 보였을 것이고, 진행 기한(progressDeadlineSeconds)은 멈춘 롤아웃을 실패로 표시할 뿐 대기시키는 값이 아닙니다.')
b.choice('기본 거부 아래에서 StatefulSet 의 두 Pod 가 서로 접속하지 못한다',
         '네임스페이스에 들어오는 접속과 나가는 접속을 모두 거부하는 정책(`podSelector: {}`)이 있습니다. 동료가 `kv` Pod(`app=kv`)가 `app=kv` 인 Pod 에서 오는 접속을 받도록 하는 **들어오는(ingress) 정책만** 추가했는데도 `kv-0` 에서 `kv-1` 로 접속이 안 됩니다(이름 조회는 이미 열려 있습니다). 원인으로 가장 알맞은 것은?',
         '접속 하나는 보내는 Pod 쪽과 받는 Pod 쪽 두 군데에서 각각 허용되어야 합니다.',
         ['보내는 쪽 `kv-0` 의 egress 가 기본 거부에 걸려 있어, 나가는 쪽도 열어야 한다',
          '같은 라벨끼리는 서로 선택할 수 없어서, 라벨을 `kv-0`, `kv-1` 로 각각 다르게 붙여야 한다',
          '헤드리스 서비스에는 정책이 적용되지 않아서, 서비스를 일반 ClusterIP 로 바꿔야 한다',
          '허용 정책을 하나 더 만들면 기본 거부가 덮어써서, 기본 거부 정책을 지워야 한다'], 0,
         '네트워크 정책은 Pod 마다 들어오는 쪽과 나가는 쪽을 따로 격리합니다. 기본 거부가 두 방향 모두에 걸려 있으면 받는 쪽의 ingress 허용만으로는 부족하고, 보내는 쪽 Pod 의 egress 허용이 따로 있어야 연결이 됩니다. 같은 라벨끼리 허용하는 것은 문제없고, 헤드리스 서비스 여부와 무관하며, 정책은 서로 덮어쓰지 않고 허용이 합쳐집니다.')
b.fill('컨테이너 안에서 실제 사용자 번호 확인',
       '컨테이너가 둘인 Pod `billing` 의 사이드카 `log-shipper` 가 실제로 **어떤 사용자 번호**로 도는지, 설정 파일이 아니라 컨테이너 안에서 직접 확인하려 합니다. 빈칸에 알맞은 명령을 고르세요.',
       '프로세스가 가진 값을 숫자로 묻는 명령입니다.',
       'kubectl exec billing -c log-shipper -- {0}', ['id -u', 'whoami', 'cat /etc/passwd', 'ps -p 1', 'env'], [0],
       '`id -u` 는 지금 프로세스의 사용자 번호(root 면 0)를 숫자로 돌려줍니다. `whoami` 는 이름만(번호가 아님), `/etc/passwd` 는 이미지에 있는 계정 목록일 뿐 지금 쓰는 사용자가 아니고, `ps -p 1` 과 `env` 도 사용자 번호를 알려 주지 않습니다. 컨테이너가 둘 이상이면 `-c` 로 고르지 않으면 기본 컨테이너만 보게 됩니다.')
b.order('쿼터에 막힌 롤아웃을 풀어 가는 순서',
        '새 이미지를 롤아웃했는데 진행이 멈춘 Deployment 를 조사해서 고치는 순서입니다. 각 단계는 앞 단계의 결과가 있어야 할 수 있습니다. 순서에 맞게 놓아 보세요.',
        '무엇을 알아야 다음 단계에서 무엇을 고칠지 정할 수 있는지 거꾸로 따라가 보세요.',
        ['위에서 확인한 쿼터 여유로 새 Pod 를 만들 수 있도록 strategy 의 maxSurge 와 maxUnavailable 을 고쳐 적용한다',
         '`kubectl rollout status` 로 롤아웃이 멈춰 있는 것을 확인한다',
         '이벤트에서 읽은 쿼터 항목이 정말 한도에 닿았는지 `kubectl describe quota` 로 확인한다',
         '`kubectl rollout status` 로 모든 복제본이 새 버전으로 바뀔 때까지 지켜본다',
         '새 ReplicaSet 의 이벤트(`kubectl describe rs`)에서 Pod 생성이 거부된 이유와 쿼터 항목을 읽는다'], [1, 4, 2, 0, 3],
        '멈춘 것을 확인하고, 새 ReplicaSet 의 이벤트에서 `exceeded quota` 라는 이유를 읽은 다음, 쿼터 사용량으로 정말 한도에 닿았는지 확인합니다. 그래야 새 Pod 를 먼저 더 띄우지 않도록 `maxSurge` 를 줄이는 처방을 고를 수 있고, 적용한 뒤에야 롤아웃이 끝나는 것을 지켜볼 수 있습니다.')

if __name__ == '__main__':
    preview(b)
