import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 809: 스케줄링과 워크로드 실습 — 만들어지지도 배치되지도 않는 워크로드를 이벤트와 상태로 가려 읽기.
# 단원 65 (스케줄링과 워크로드 실습), 열 개 세트 중 여섯 번째 손연습. 표시 순서 90, pos_seed 809.
#
# 의존: 세션 쿼터와 LimitRange 는 backend/src/services/k8s-session.ts 의 QUOTA_HARD(pods=12, requests.cpu=2, requests.memory=2Gi,
#   limits.cpu=4, limits.memory=4Gi, persistentvolumeclaims=4, requests.storage=5Gi)와 LIMIT_RANGE(기본 요청 50m/64Mi, 기본 한도 500m/256Mi,
#   컨테이너당 최대 1코어/1Gi)다. 이 값이 바뀌면 아래 숫자(남는 양 계산)가 어긋나므로 이 세트를 다시 확인해야 한다. 이 세트는 그 파일을 고치지 않는다.
#   학습자는 노드를 바꿀 수 없다(노드 읽기만 가능). 그래서 Insufficient cpu/memory 대신 쿼터가 같은 모양(요청이 큰 워크로드)을 만든다.
#
# 겹침 확인 (DB 의 k8s terminal 전부 + new_sets 의 set7xx·set80x 제목 확인):
#  - 351:8·9(LimitRange 상한 초과, 쿼터로 일부만 뜸), 714:2(4개 중 3개만), 725:2(init 컨테이너 요청 합산), 799:7(쿼터가 찬 롤아웃), 730:1(maxSurge 와 pods 쿼터),
#    720:5(requests 만 적어 LimitRange 와 충돌), 695:4(Pod 없는 Deployment 는 ReplicaSet 이벤트), 223/314(nodeSelector·nodeName·PVC Pending),
#    703:5(지킬 수 없는 affinity), 512·33·764:6(PVC Pending), 489:8·682(StatefulSet 볼륨), 499/645(DaemonSet 전략·롤백), 233·497(Job/CronJob 기본) 와 겹치지 않게 골랐다.
#  - 1번: 원인이 서로 다른 네 워크로드를 한꺼번에 놓고 "어느 쪽 이벤트가 어떤 종류의 사유인지" 가르는 진단(고치기가 아니라 분류). 기존은 모두 한 원인을 고친다.
#    분류 기준은 실행 때 실제 오브젝트의 메시지에서 다시 읽고(이름과 원인의 짝은 실행마다 돌아간다), 학습자가 고칠 수 있는 값은 기준으로 쓰지 않는다.
#  - 2번: 요청을 적은 적 없는 Deployment 가 쿼터에 걸리는 이유(limits 만 적으면 requests 가 limits 로 채워짐)를 Pod 에서 읽고, 실제 사용량(cgroup)을 재서 그에 맞게 줄인다.
#    351:9 는 값을 "줄여라" 만 요구한다. 여기서는 실제 사용량 이상·세 배 이하인지 Pod 안의 커널 값으로 채점해, 너무 낮춰 피하는 길을 막는다. (limits 만 쓰면 requests 가 같아진다는 선택 퀴즈 299 와는 손으로 겪어 본다는 점이 다르다.)
#  - 3번: DaemonSet 은 Pending Pod 도 이벤트도 없이 DESIRED 가 0 이 된다(배치 조건이 nodeAffinity 라 NODE SELECTOR 열에도 안 보인다). 기존 Pending 과제는 모두 Pod 가 있다.
#  - 4번: Deployment 가 아닌 Job 에서의 같은 모양. 사유가 ReplicaSet 이 아니라 Job 이벤트에 남고 Pod 가 하나도 없다. 쿼터를 잡고 있는 다른 워크로드(cache)는 줄이지 않고 Job 쪽을 맞춘다.
#  - 5번: StatefulSet 의 volumeClaimTemplates 는 고칠 수 없고, StatefulSet 을 지워도 Pending PVC 가 남아 옛 StorageClass 를 붙든다. (33·512 는 PVC 하나, 489 는 정상 StatefulSet.)
#  - 6번: kubectl apply --dry-run=server 가 Pod 는 쿼터·LimitRange·PriorityClass·필드 검증까지 대신 판정해 준다는 것을 써서 배포 전 점검 스크립트를 만든다. (671 은 선택 퀴즈.)
#  - 퀴즈: 사유 이벤트가 붙는 오브젝트(StatefulSet), DaemonSet 상태 필드 읽기, 쿼터로 일부만 뜬 Deployment 를 실제 사용량에 맞춰 고치는 순서(295 의 순서 문제는 값 고르기 없이 쿼터 확인·삭제를 다룬다).
#
# 실행 환경: 학습자 셸은 etude-k8s 컨테이너. python3·jq 없음. 이미지는 busybox:1.36 만 쓴다(quest-images.txt 에 있음). 모든 Pod 는 terminationGracePeriodSeconds 1 이라 정리가 빠르다.

DOCS = [{"title": "Resource Quotas", "url": "https://kubernetes.io/docs/concepts/policy/resource-quotas/"},
        {"title": "Limit Ranges", "url": "https://kubernetes.io/docs/concepts/policy/limit-range/"},
        {"title": "DaemonSet", "url": "https://kubernetes.io/docs/concepts/workloads/controllers/daemonset/"},
        {"title": "StatefulSet 볼륨 (PersistentVolumeClaim retention)", "url": "https://kubernetes.io/docs/concepts/workloads/controllers/statefulset/"},
        {"title": "Assigning Pods to Nodes", "url": "https://kubernetes.io/docs/concepts/scheduling-eviction/assign-pod-node/"}]

b = SetBuilder(809, '스케줄링과 워크로드 실습 6: 안 뜨는 워크로드 네 가지 사유 가르기, 실제 사용량에 맞춘 요청량, Pod 도 이벤트도 없는 DaemonSet, Job 이 만들지 못한 Pod, 고칠 수 없는 StatefulSet 볼륨 템플릿, 서버에 물어보는 배포 전 점검',
               'Pod 가 Pending 이 아니라 아예 만들어지지 않는 경우와, 만들어졌지만 배치되지 못하는 경우를 이벤트와 상태에서 읽어 봅니다. 쿼터·LimitRange·노드 조건·볼륨 때문에 안 뜨는 네 워크로드를 가르고, 요청한 적 없는 메모리가 쿼터를 채우는 Deployment 를 실제 사용량에 맞추고, 이벤트가 없는 DaemonSet, Pod 가 하나도 없는 Job, 템플릿을 못 고치는 StatefulSet, 만들기 전에 서버에게 물어보는 점검 스크립트를 직접 다룹니다.',
               'k8s', 'k8s', 65, 90, '🧭', DOCS, 809)

# 앞 과제가 남긴 워크로드를 모두 치운다(쿼터·Pod 개수가 걸린 과제들이다). Pod 가 사라질 때까지 기다린다.
WIPE = ('kubectl -n "$NS" delete deploy,sts,ds,job,cronjob,svc,pdb --all --ignore-not-found --wait=false >/dev/null 2>&1; '
        'for i in $(seq 1 45); do kubectl -n "$NS" delete pod --all --grace-period=1 --wait=false >/dev/null 2>&1; '
        '[ -z "$(kubectl -n "$NS" get pod -o name 2>/dev/null)" ] && break; sleep 1; done; '
        'kubectl -n "$NS" delete pvc --all --ignore-not-found --wait=false >/dev/null 2>&1; '
        'for i in $(seq 1 30); do [ -z "$(kubectl -n "$NS" get pvc -o name 2>/dev/null)" ] && break; sleep 1; done; ')

def clean(extra=''):
    return ("rm -rf /tmp/*.txt /tmp/*.yaml /tmp/*.sh /tmp/pods; " + WIPE + extra).strip()

# 컨테이너 YAML 조각을 짧게 쓰려고
BB = 'image: busybox:1.36\n        command: ["sleep","7200"]'

# ---------- 1. 안 뜨는 워크로드 네 가지 ----------
# front(요청 600m x3 = 1800m)가 쿼터의 CPU 를 거의 채운다. 남는 200m 에 nodeSelector 와 볼륨 Deployment 의 Pod(각 50m)는 들어가고
# 쿼터 Deployment(300m)는 못 들어간다. LimitRange 는 쿼터보다 먼저 판정하므로 한도 1500m 인 Deployment 는 LimitRange 사유로 거부된다.
# 이름 네 개와 원인 네 개의 짝은 실행 시각으로 돌아간다. 채점은 실제 오브젝트의 메시지에서 다시 읽는다.
S1 = clean() + r'''
r=$(( $(date +%s) % 4 ))
nm() { case $(( ($1 + r) % 4 )) in 0) echo ledger;; 1) echo mailer;; 2) echo render;; *) echo search;; esac; }
Q=$(nm 0); L=$(nm 1); N=$(nm 2); V=$(nm 3)
kubectl apply -n "$NS" -f - >/dev/null <<EOF
apiVersion: apps/v1
kind: Deployment
metadata: {name: front}
spec:
  replicas: 3
  selector: {matchLabels: {app: front}}
  template:
    metadata: {labels: {app: front}}
    spec:
      terminationGracePeriodSeconds: 1
      containers:
      - name: app
        image: busybox:1.36
        command: ["sleep","7200"]
        resources: {requests: {cpu: 600m}, limits: {cpu: 600m}}
EOF
for i in $(seq 1 30); do [ "$(kubectl -n "$NS" get pods -l app=front -o name | wc -l)" -ge 3 ] && break; sleep 1; done
kubectl apply -n "$NS" -f - >/dev/null <<EOF
apiVersion: apps/v1
kind: Deployment
metadata: {name: $Q}
spec:
  replicas: 1
  selector: {matchLabels: {app: $Q}}
  template:
    metadata: {labels: {app: $Q}}
    spec:
      terminationGracePeriodSeconds: 1
      containers:
      - name: app
        image: busybox:1.36
        command: ["sleep","7200"]
        resources: {requests: {cpu: 300m}, limits: {cpu: 300m}}
---
apiVersion: apps/v1
kind: Deployment
metadata: {name: $L}
spec:
  replicas: 1
  selector: {matchLabels: {app: $L}}
  template:
    metadata: {labels: {app: $L}}
    spec:
      terminationGracePeriodSeconds: 1
      containers:
      - name: app
        image: busybox:1.36
        command: ["sleep","7200"]
        resources: {requests: {cpu: 100m}, limits: {cpu: 1500m}}
---
apiVersion: apps/v1
kind: Deployment
metadata: {name: $N}
spec:
  replicas: 1
  selector: {matchLabels: {app: $N}}
  template:
    metadata: {labels: {app: $N}}
    spec:
      terminationGracePeriodSeconds: 1
      nodeSelector: {pool.example.com/dedicated: payments}
      containers:
      - name: app
        image: busybox:1.36
        command: ["sleep","7200"]
---
apiVersion: v1
kind: PersistentVolumeClaim
metadata: {name: store}
spec:
  storageClassName: fast-ssd
  accessModes: [ReadWriteOnce]
  resources: {requests: {storage: 1Gi}}
---
apiVersion: apps/v1
kind: Deployment
metadata: {name: $V}
spec:
  replicas: 1
  selector: {matchLabels: {app: $V}}
  template:
    metadata: {labels: {app: $V}}
    spec:
      terminationGracePeriodSeconds: 1
      volumes: [{name: d, persistentVolumeClaim: {claimName: store}}]
      containers:
      - name: app
        image: busybox:1.36
        command: ["sleep","7200"]
        volumeMounts: [{name: d, mountPath: /data}]
EOF
for i in $(seq 1 40); do
  a=$(kubectl -n "$NS" get rs -o jsonpath='{.items[*].status.conditions[*].type}' 2>/dev/null | grep -o ReplicaFailure | wc -l)
  p=$(kubectl -n "$NS" get pods -o jsonpath='{range .items[*]}{.status.conditions[?(@.type=="PodScheduled")].status}{"\n"}{end}' 2>/dev/null | grep -c False)
  [ "$a" = 2 ] && [ "$p" = 2 ] && break; sleep 1
done
true'''

# 원인 판정: 같은 앱 라벨의 ReplicaSet·Pod 조건 메시지에서 읽는다
DERIVE = r'''d() { m=$(kubectl -n "$NS" get rs,pod -l app="$1" -o jsonpath='{.items[*].status.conditions[*].message}' 2>/dev/null); case "$m" in *"exceeded quota"*) echo quota;; *"maximum cpu usage"*|*"maximum memory usage"*) echo limit;; *"node affinity"*|*"node(s) didn't match"*) echo node;; *"unbound immediate"*) echo volume;; esac; }; '''
b.nt('다섯 Deployment 중 넷이 뜨지 못한다: 사유를 네 가지로 가르기',
     '`$NS` 에 Deployment 다섯 개가 있습니다. `front` 는 정상이고, `ledger`·`mailer`·`render`·`search` 는 각각 **서로 다른 이유**로 뜨지 못합니다(Ready 가 0). 넷 모두 `kubectl apply` 는 성공했습니다.\n\n'
     '이유는 아래 네 가지 중 하나씩입니다. 각 Deployment 가 어느 쪽인지 가려 `/tmp/why.txt` 에 **한 줄에 하나씩** `이름 분류` 로 적으세요. (예: `front ok` 같은 줄은 필요 없고, 네 줄만 적습니다.)\n\n'
     '- `quota`: 네임스페이스 전체 합계 한도 때문에 Pod 를 만들지 못한다\n'
     '- `limit`: 컨테이너 하나가 넘을 수 없는 상한 때문에 Pod 를 만들지 못한다\n'
     '- `node`: Pod 는 만들어졌지만 조건에 맞는 노드가 없어 배치되지 못한다\n'
     '- `volume`: Pod 는 만들어졌지만 연결할 볼륨이 준비되지 않아 배치되지 못한다\n\n'
     '이름과 이유의 짝은 시작할 때마다 달라집니다. **아무것도 고치지 말고 읽기만** 하세요.',
     'Pod 가 아예 없는 쪽과 Pending Pod 가 있는 쪽으로 먼저 나눠 보세요. 앞쪽은 Deployment 가 아니라 한 단계 아래 오브젝트의 이벤트에, 뒤쪽은 Pod 의 이벤트에 사유가 있습니다. 앞쪽 둘은 사유 문장에 나오는 단어가 서로 다릅니다.',
     "kubectl get deploy\nkubectl get pods\nkubectl get events --field-selector type=Warning | cut -c1-200\nfor n in ledger mailer render search; do\n  m=$(kubectl get rs,pod -l app=$n -o jsonpath='{.items[*].status.conditions[*].message}')\n"
     "  case \"$m\" in *'exceeded quota'*) w=quota;; *'maximum cpu usage'*) w=limit;; *\"node affinity\"*) w=node;; *'unbound immediate'*) w=volume;; esac\n  echo \"$n $w\"\ndone > /tmp/why.txt\ncat /tmp/why.txt\n\n"
     "# Pod 가 없으면 ReplicaSet 의 FailedCreate(exceeded quota 는 합계, maximum cpu usage 는 컨테이너 상한), Pod 가 Pending 이면 FailedScheduling(node affinity/selector 는 노드 조건, unbound immediate PersistentVolumeClaims 는 볼륨)",
     S1, [chk('네 Deployment 의 이름이 한 줄에 하나씩 있다', '[ "$(awk \'NF>=2 && $1 ~ /^(ledger|mailer|render|search)$/{print $1}\' /tmp/why.txt | sort | tr "\\n" " ")" = "ledger mailer render search " ]'),
          chk('각 줄의 분류가 실제 이벤트의 사유와 맞다',
              DERIVE + 'for n in ledger mailer render search; do g=$(awk -v n=$n \'$1==n{print tolower($2)}\' /tmp/why.txt | head -1); e=$(d $n); [ -n "$e" ] && [ "$g" = "$e" ] || exit 1; done'),
          chk('네 Deployment 를 고치지 않고 그대로 두었다',
              '[ "$(kubectl -n "$NS" get deploy -o name | grep -c -E "ledger|mailer|render|search")" = 4 ] && [ -z "$(kubectl -n "$NS" get deploy ledger mailer render search -o jsonpath=\'{.items[*].status.readyReplicas}\' 2>/dev/null)" ]')])

# ---------- 2. 실제 사용량에 맞춘 메모리 요청 ----------
# indexer: limits.memory 만 900Mi 로 적었다. requests 가 limits 로 채워져 Pod 하나가 900Mi 를 요청한다(쿼터 2Gi 에는 2개만 들어간다).
# 컨테이너는 시작하면 메모리 볼륨에 128MiB 짜리 파일을 쓰고 준비 완료를 알린다(준비 파일이 생겨야 Ready). 전략은 Recreate 라 고친 값이 바로 적용된다.
S2 = clean() + r'''
kubectl apply -n "$NS" -f - >/dev/null <<'EOF'
apiVersion: apps/v1
kind: Deployment
metadata: {name: indexer}
spec:
  replicas: 3
  strategy: {type: Recreate}
  selector: {matchLabels: {app: indexer}}
  template:
    metadata: {labels: {app: indexer}}
    spec:
      terminationGracePeriodSeconds: 1
      volumes: [{name: cache, emptyDir: {medium: Memory, sizeLimit: 400Mi}}]
      containers:
      - name: app
        image: busybox:1.36
        command: ["sh","-c","dd if=/dev/zero of=/cache/blob bs=1M count=128 2>/dev/null; touch /cache/done; exec sleep 7200"]
        volumeMounts: [{name: cache, mountPath: /cache}]
        readinessProbe: {exec: {command: ["test","-f","/cache/done"]}, initialDelaySeconds: 1, periodSeconds: 2}
        resources: {limits: {memory: 900Mi}}
EOF
for i in $(seq 1 40); do kubectl -n "$NS" get rs -o jsonpath='{.items[*].status.conditions[*].message}' 2>/dev/null | grep -q 'exceeded quota' && [ "$(kubectl -n "$NS" get pods -l app=indexer -o name | wc -l)" = 2 ] && break; sleep 1; done
true'''

# 바이트로 바꾸기(Ki·Mi·Gi·K·M·G·단위 없음)
TOBYTES = r'''tob() { awk -v v="$1" 'BEGIN{u=v; sub(/^[0-9.]+/,"",u); n=v+0; if(u=="Ki")n*=1024; else if(u=="Mi")n*=1048576; else if(u=="Gi")n*=1073741824; else if(u=="k"||u=="K")n*=1000; else if(u=="M")n*=1000000; else if(u=="G")n*=1000000000; else if(u=="m")n/=1000; printf "%d", n}'; }; '''
# 살아 있는 Pod(지워지는 중 제외) 이름
LIVE = r'''live() { kubectl -n "$NS" get pods -l app=indexer -o jsonpath='{range .items[*]}{.metadata.name} {.metadata.deletionTimestamp} {.status.phase}{"\n"}{end}' 2>/dev/null | awk 'NF==2 && $2=="Running"{print $1}'; }; '''
USE = r'''use() { kubectl -n "$NS" exec "$1" -- cat /sys/fs/cgroup/memory.stat 2>/dev/null | awk '$1=="anon"||$1=="shmem"{s+=$2} END{print s+0}'; }; '''
b.nt('복제본 3개 중 2개만 뜨는데 메모리 요청은 적은 적이 없다',
     'Deployment `indexer` 는 복제본이 3개인데 2개만 Ready 입니다(배포 전략이 Recreate 라서 고쳐 적용하면 바로 새로 뜹니다). 이 Deployment 의 YAML 에는 메모리 **`limits`** 만 있고 **`requests`** 는 적혀 있지 않은데도 쿼터에 걸립니다. 앱은 시작하면 메모리에 캐시 파일을 하나 쓰고 그 크기만큼의 메모리를 계속 씁니다.\n\n'
     '복제본 3개가 모두 Ready 가 되게 고치세요.\n\n'
     '- 복제본은 3개 그대로 두고, 캐시 데이터를 줄이거나 지우지 않습니다.\n'
     '- 메모리 `requests` 는 **Pod 가 실제로 쓰는 양 이상, 세 배 이하**가 되게 정합니다. 채점은 Pod 안에서 실제 사용량을 재서 비교합니다. 캐시 크기만 딱 맞춰 적으면 프로세스가 쓰는 몫만큼 모자라니 조금 여유를 두세요.',
     '쿼터 오류의 `requested:` 값을 Deployment YAML 이 아니라 만들어진 Pod 의 `resources` 와 맞춰 보세요. 실제 사용량은 컨테이너 안의 cgroup 파일(`/sys/fs/cgroup/memory.stat` 의 anon·shmem)에서 읽을 수 있습니다.',
     "kubectl get deploy indexer\nkubectl describe rs -l app=indexer | grep -i quota          # requested: requests.memory=900Mi\nkubectl get pod -l app=indexer -o jsonpath='{.items[0].spec.containers[0].resources}'   # Pod 에는 requests 가 한도와 같게 채워져 있다\n"
     "p=$(kubectl get pod -l app=indexer -o name | head -1)\nkubectl exec $p -- cat /sys/fs/cgroup/memory.stat | grep -E '^(anon|shmem) '   # 약 128MiB\n"
     "kubectl set resources deploy/indexer --requests=memory=192Mi\nkubectl rollout status deploy/indexer --timeout=150s\nkubectl get deploy indexer\n\n"
     "# limits 만 적으면 requests 가 limits 와 같게 채워져 Pod 마다 900Mi 를 요청한 것으로 센다. 실제로는 128MiB 쯤 쓰므로 requests 를 그 위(여유 포함)로 적는다",
     S2, [chk('복제본 3개가 모두 새 설정으로 Ready 다',
              'D() { kubectl -n "$NS" get deploy indexer -o jsonpath="$1" 2>/dev/null; }; [ "$(D \'{.spec.replicas}\')" = 3 ] && [ "$(D \'{.status.readyReplicas}\')" = 3 ] && [ "$(D \'{.status.updatedReplicas}\')" = 3 ] && [ "$(D \'{.status.replicas}\')" = 3 ]'),
          chk('Pod 마다 캐시 데이터를 그대로 들고 있다',
              LIVE + 'n=0; for p in $(live); do [ "$(kubectl -n "$NS" exec "$p" -- stat -c %s /cache/blob 2>/dev/null)" = 134217728 ] || exit 1; n=$((n+1)); done; [ "$n" = 3 ]'),
          chk('메모리 요청이 실제 사용량 이상 세 배 이하다',
              TOBYTES + LIVE + USE + 'n=0; for p in $(live); do r=$(tob "$(kubectl -n "$NS" get pod "$p" -o jsonpath=\'{.spec.containers[0].resources.requests.memory}\')"); u=$(use "$p"); [ "$u" -ge 100000000 ] && [ "$r" -ge "$u" ] && [ "$r" -le $((u*3)) ] || exit 1; n=$((n+1)); done; [ "$n" = 3 ]')])

# ---------- 3. Pod 도 이벤트도 없는 DaemonSet ----------
# log-agent 는 필수 nodeAffinity 로 아무 노드에도 없는 라벨을 요구한다. DaemonSet 은 Pod 를 만들지 않으므로 Pending Pod 도 이벤트도 없고 DESIRED 는 0 이다.
S3 = clean() + r'''
kubectl apply -n "$NS" -f - >/dev/null <<'EOF'
apiVersion: apps/v1
kind: DaemonSet
metadata: {name: metrics-agent}
spec:
  selector: {matchLabels: {app: metrics-agent}}
  template:
    metadata: {labels: {app: metrics-agent}}
    spec:
      terminationGracePeriodSeconds: 1
      containers:
      - name: agent
        image: busybox:1.36
        command: ["sleep","7200"]
---
apiVersion: apps/v1
kind: DaemonSet
metadata: {name: log-agent}
spec:
  selector: {matchLabels: {app: log-agent}}
  template:
    metadata: {labels: {app: log-agent}}
    spec:
      terminationGracePeriodSeconds: 1
      affinity:
        nodeAffinity:
          requiredDuringSchedulingIgnoredDuringExecution:
            nodeSelectorTerms:
            - matchExpressions:
              - {key: pool.example.com/logging, operator: In, values: ["enabled"]}
      containers:
      - name: agent
        image: busybox:1.36
        command: ["sleep","7200"]
EOF
for i in $(seq 1 30); do [ "$(kubectl -n "$NS" get ds log-agent -o jsonpath='{.status.observedGeneration}' 2>/dev/null)" = 1 ] && [ "$(kubectl -n "$NS" get ds metrics-agent -o jsonpath='{.status.desiredNumberScheduled}' 2>/dev/null)" -ge 1 ] && break; sleep 1; done
true'''
# 스케줄 가능한 노드 수: 학습자가 읽을 수 있는 노드 목록에서 직접 센다(DaemonSet 이 자동으로 견디는 node.kubernetes.io 계열 taint 는 무시)
NODES = r'''nodes() { kubectl get nodes -o jsonpath='{range .items[*]}{.metadata.name}{" "}{range .spec.taints[*]}{.key}={.effect},{end}{"\n"}{end}' 2>/dev/null | awk '{bad=0; n=split($2,a,","); for(i=1;i<=n;i++){ if(a[i] ~ /=(NoSchedule|NoExecute)$/ && a[i] !~ /^node\.kubernetes\.io\//) bad=1 } if(!bad) c++} END{print c+0}'; }; '''
b.nt('로그 수집 DaemonSet 의 Pod 가 하나도 없는데 Pending 도 이벤트도 없다',
     '`$NS` 에 DaemonSet 이 둘 있습니다. `metrics-agent` 는 노드마다 Pod 가 하나씩 떠 있는데, `log-agent` 는 같은 노드들에서 돌아야 하는데도 `kubectl get pods` 에 Pod 가 **하나도 없습니다**. Pending Pod 도 없고 `kubectl get events` 에도 `log-agent` 에 관한 이벤트는 없습니다.\n\n'
     '`log-agent` 가 **스케줄 가능한 모든 노드에서 하나씩 Ready** 가 되게 고치세요. `metrics-agent` 는 건드리지 마세요. (노드는 바꿀 수 없습니다.)',
     'DaemonSet 은 Pod 를 "만들어 두고 기다리지" 않습니다. 맞는 노드가 있어야 그 노드 몫의 Pod 를 만듭니다. `kubectl get ds` 의 DESIRED 를 두 DaemonSet 에서 비교하고, 배치 조건은 `get ds` 의 열이 아니라 Pod 템플릿 전체에서 읽으세요. 노드가 실제로 가진 라벨은 노드 목록에서 볼 수 있습니다.',
     "kubectl get ds                                    # log-agent 는 DESIRED 0\nkubectl get ds log-agent -o yaml | grep -A8 affinity\nkubectl get nodes --show-labels | tr ',' '\\n' | grep -E 'logging|os='   # 노드에는 이 라벨이 없다\n"
     "kubectl patch ds log-agent --type json -p '[{\"op\":\"remove\",\"path\":\"/spec/template/spec/affinity\"}]'\nkubectl rollout status ds/log-agent --timeout=120s\nkubectl get ds\n\n"
     "# DESIRED 는 \"Pod 를 띄워야 하는 노드 수\"다. 조건에 맞는 노드가 0 개면 Pod 도 이벤트도 생기지 않는다. NODE SELECTOR 열은 nodeSelector 만 보여 주어 nodeAffinity 는 보이지 않는다",
     S3, [chk('log-agent 가 스케줄 가능한 모든 노드에서 Ready 다',
              NODES + 'g() { kubectl -n "$NS" get ds log-agent -o jsonpath="$1" 2>/dev/null; }; e=$(nodes); [ "$e" -ge 1 ] && [ "$(g \'{.status.desiredNumberScheduled}\')" = "$e" ] && [ "$(g \'{.status.numberReady}\')" = "$e" ]'),
          chk('Pod 가 DaemonSet 이 만든 것이다',
              '[ "$(kubectl -n "$NS" get pods -l app=log-agent -o jsonpath=\'{range .items[*]}{.metadata.ownerReferences[0].kind}{"\\n"}{end}\' 2>/dev/null | sort -u)" = DaemonSet ]'),
          chk('metrics-agent 는 건드리지 않았다', '[ "$(kubectl -n "$NS" get ds metrics-agent -o jsonpath=\'{.metadata.generation}\' 2>/dev/null)" = 1 ]')])

# ---------- 4. CronJob 이 만든 Job 에 Pod 가 없다 ----------
# cache(요청 900Mi x2 = 1800Mi)가 메모리 쿼터를 거의 채운다. nightly-report 의 Job Pod 는 600Mi 를 요청해 남는 248Mi 에 못 들어간다.
# 사유는 ReplicaSet 이 아니라 Job 의 이벤트(FailedCreate)에 남는다. cache 는 그 크기가 필요해서 줄일 수 없다.
S4 = clean() + r'''
kubectl apply -n "$NS" -f - >/dev/null <<'EOF'
apiVersion: apps/v1
kind: Deployment
metadata: {name: cache}
spec:
  replicas: 2
  selector: {matchLabels: {app: cache}}
  template:
    metadata: {labels: {app: cache}}
    spec:
      terminationGracePeriodSeconds: 1
      containers:
      - name: app
        image: busybox:1.36
        command: ["sleep","7200"]
        resources: {requests: {memory: 900Mi}, limits: {memory: 900Mi}}
---
apiVersion: batch/v1
kind: CronJob
metadata: {name: nightly-report}
spec:
  schedule: "0 3 * * *"
  jobTemplate:
    spec:
      template:
        spec:
          restartPolicy: Never
          containers:
          - name: report
            image: busybox:1.36
            command: ["sh","-c","echo report done"]
            resources: {requests: {memory: 600Mi}, limits: {memory: 600Mi}}
EOF
for i in $(seq 1 30); do [ "$(kubectl -n "$NS" get pods -l app=cache -o name | wc -l)" = 2 ] && break; sleep 1; done
kubectl -n "$NS" create job manual-1 --from=cronjob/nightly-report >/dev/null
for i in $(seq 1 30); do kubectl -n "$NS" get events --field-selector reason=FailedCreate,involvedObject.kind=Job -o name 2>/dev/null | grep -q . && break; sleep 1; done
true'''
b.nt('정기 작업이 만든 Job 에 Pod 가 하나도 없다',
     '`$NS` 의 CronJob `nightly-report` 를 오늘 한 번 직접 돌려 보려고 `manual-1` Job 을 만들었습니다. 그런데 Job 은 `0/1` 에서 움직이지 않고, `kubectl get pods` 에는 이 Job 의 Pod 가 **하나도 없습니다**(Pending 도 아닙니다).\n\n'
     '고쳐서 `nightly-report` 가 다시 **끝까지 성공**하게 하세요.\n\n'
     '- 같은 네임스페이스의 Deployment `cache` 는 지금 크기(복제본 2, 요청 메모리 그대로)가 필요합니다. 줄이거나 지우지 마세요.\n'
     '- 고친 뒤에는 CronJob 에서 Job 을 새로 하나 돌려 성공하는 것까지 확인하세요. (옛 `manual-1` 은 템플릿을 바꿀 수 없으니 그대로 두거나 지워도 됩니다.)',
     'Deployment 의 Pod 가 안 만들어지면 사유가 ReplicaSet 에 남았듯이, Job 은 Job 자신의 이벤트에 남습니다. 쿼터를 누가 얼마나 쓰고 있는지도 같이 보세요. 이미 만든 Job 의 Pod 설계는 못 바꾸니, 틀을 만드는 쪽을 고치고 거기서 새로 돌립니다.',
     "kubectl describe job manual-1 | tail -4        # exceeded quota ... requests.memory\nkubectl describe quota                          # requests.memory 1800Mi / 2Gi (cache 가 쓰는 중)\n"
     "kubectl set resources cronjob/nightly-report --requests=memory=64Mi --limits=memory=64Mi\nkubectl create job manual-2 --from=cronjob/nightly-report\nkubectl wait --for=condition=complete job/manual-2 --timeout=90s\nkubectl get job\n\n"
     "# 남는 메모리 요청량은 2Gi - 1800Mi = 248Mi 다. 보고서 스크립트는 echo 한 줄이므로 600Mi 가 필요 없다. 쿼터를 쥔 cache 를 줄이는 것은 서비스에 영향을 주는 선택이다",
     S4, [chk('cache 는 줄이지 않았다',
              'C() { kubectl -n "$NS" get deploy cache -o jsonpath="$1" 2>/dev/null; }; [ "$(C \'{.spec.replicas}\')" = 2 ] && [ "$(C \'{.status.readyReplicas}\')" = 2 ] && [ "$(C \'{.spec.template.spec.containers[0].resources.requests.memory}\')" = 900Mi ]'),
          chk('CronJob 에서 돌린 Job 이 끝까지 성공한 적이 있다',
              'kubectl -n "$NS" get jobs -o jsonpath=\'{range .items[*]}{.metadata.name} {.metadata.ownerReferences[0].kind}/{.metadata.ownerReferences[0].name} {.status.succeeded}{"\\n"}{end}\' 2>/dev/null | grep -v "^zzchk-" | grep -q " CronJob/nightly-report 1$"'),
          chk('CronJob 을 지금 돌려도 Pod 가 만들어져 성공한다',
              't=zzchk-$(date +%s); kubectl -n "$NS" create job "$t" --from=cronjob/nightly-report >/dev/null 2>&1 || exit 1; kubectl -n "$NS" wait --for=condition=complete job/"$t" --timeout=10s >/dev/null 2>&1; s=$(kubectl -n "$NS" get job "$t" -o jsonpath=\'{.status.succeeded}\' 2>/dev/null); kubectl -n "$NS" delete job "$t" --wait=false >/dev/null 2>&1; [ "$s" = 1 ]')])

# ---------- 5. StatefulSet 볼륨 템플릿 ----------
S5 = clean() + r'''
cat > /tmp/queue.yaml <<'EOF'
apiVersion: v1
kind: Service
metadata: {name: queue}
spec:
  clusterIP: None
  selector: {app: queue}
  ports: [{port: 80}]
---
apiVersion: apps/v1
kind: StatefulSet
metadata: {name: queue}
spec:
  serviceName: queue
  replicas: 2
  selector: {matchLabels: {app: queue}}
  template:
    metadata: {labels: {app: queue}}
    spec:
      terminationGracePeriodSeconds: 1
      containers:
      - name: app
        image: busybox:1.36
        command: ["sh","-c","date >> /data/boot.log; exec sleep 7200"]
        volumeMounts: [{name: data, mountPath: /data}]
  volumeClaimTemplates:
  - metadata: {name: data}
    spec:
      storageClassName: fast-ssd
      accessModes: [ReadWriteOnce]
      resources: {requests: {storage: 1Gi}}
EOF
kubectl apply -n "$NS" -f /tmp/queue.yaml >/dev/null
for i in $(seq 1 30); do kubectl -n "$NS" get pod queue-0 -o jsonpath='{.status.conditions[?(@.type=="PodScheduled")].status}' 2>/dev/null | grep -q False && break; sleep 1; done
true'''
b.nt('StatefulSet 의 첫 Pod 가 Pending 에서 움직이지 않는다',
     '`/tmp/queue.yaml` 로 StatefulSet `queue`(복제본 2)를 만들었는데 `queue-0` 이 Pending 이고 `queue-1` 은 아예 없습니다. 각 Pod 는 자기 볼륨을 `/data` 에 붙여 씁니다.\n\n'
     '원인을 찾아 고쳐서 **두 Pod 가 모두 Ready** 가 되게 하세요. 볼륨은 계속 Pod 마다 따로 쓰고, 이 클러스터에서 실제로 만들어지는 StorageClass 를 쓰게 합니다. (StorageClass 는 만들 수 없고, 이 계정으로는 목록도 볼 수 없습니다.)',
     '`kubectl apply` 로 고친 YAML 을 다시 넣어 보면 StatefulSet 이 어떤 필드를 거부하는지 알려 줍니다. StatefulSet 을 지운 뒤에도 남는 것이 있는지 `get pvc` 로 확인하세요. 쓸 이름을 모르면 이름을 적지 않으면 어떻게 되는지 떠올려 보세요.',
     "kubectl get pods,pvc\nkubectl describe pvc data-queue-0 | tail -4          # storageclass \"fast-ssd\" not found\nsed -i '/storageClassName: fast-ssd/d' /tmp/queue.yaml\nkubectl apply -f /tmp/queue.yaml                   # volumeClaimTemplates 는 바꿀 수 없다는 오류\n"
     "kubectl delete sts queue\nkubectl delete pvc data-queue-0                      # StatefulSet 을 지워도 PVC 는 남아 옛 StorageClass 를 붙든다\nkubectl apply -f /tmp/queue.yaml\nkubectl rollout status sts/queue --timeout=150s\nkubectl get pvc\n\n"
     "# volumeClaimTemplates 는 만든 뒤 고칠 수 없어서 StatefulSet 을 다시 만든다. PVC 는 StatefulSet 이 지워져도 남으므로 Pending 인 PVC 도 지워야 새 템플릿으로 다시 만들어진다",
     S5, [chk('두 Pod 가 모두 Ready 다',
              'S() { kubectl -n "$NS" get sts queue -o jsonpath="$1" 2>/dev/null; }; [ "$(S \'{.spec.replicas}\')" = 2 ] && [ "$(S \'{.status.readyReplicas}\')" = 2 ] && [ "$(S \'{.status.updatedReplicas}\')" = 2 ]'),
          chk('두 PVC 가 연결을 마쳤다',
              'for p in data-queue-0 data-queue-1; do [ "$(kubectl -n "$NS" get pvc $p -o jsonpath=\'{.status.phase}\' 2>/dev/null)" = Bound ] || exit 1; done'),
          chk('StatefulSet 의 볼륨 템플릿도 고쳐져 새 복제본도 같은 규칙을 쓴다',
              't=$(kubectl -n "$NS" get sts queue -o jsonpath=\'{.spec.volumeClaimTemplates[0].spec.storageClassName}\' 2>/dev/null); c=$(kubectl -n "$NS" get pvc data-queue-1 -o jsonpath=\'{.spec.storageClassName}\' 2>/dev/null); [ "$(kubectl -n "$NS" get sts queue -o jsonpath=\'{.spec.volumeClaimTemplates[0].metadata.name}\' 2>/dev/null)" = data ] && [ "$(kubectl -n "$NS" get sts queue -o jsonpath=\'{.spec.template.spec.containers[0].volumeMounts[?(@.mountPath=="/data")].name}\' 2>/dev/null)" = data ] && [ "$t" != fast-ssd ] && { [ -z "$t" ] || [ "$t" = "$c" ]; }')])

# ---------- 6. 서버에 물어보는 배포 전 점검 ----------
# hold(요청 500m/500Mi x3)가 쿼터의 일부를 잡고 있다. 채점은 그때그때 쿼터의 남는 양에서 파일을 만든다(정확히 들어가는 것, 조금 넘는 것 포함).
S6 = clean() + r'''
kubectl apply -n "$NS" -f - >/dev/null <<'EOF'
apiVersion: apps/v1
kind: Deployment
metadata: {name: hold}
spec:
  replicas: 3
  selector: {matchLabels: {app: hold}}
  template:
    metadata: {labels: {app: hold}}
    spec:
      terminationGracePeriodSeconds: 1
      containers:
      - name: app
        image: busybox:1.36
        command: ["sleep","7200"]
        resources: {requests: {cpu: 500m, memory: 500Mi}, limits: {cpu: 500m, memory: 500Mi}}
EOF
for i in $(seq 1 30); do [ "$(kubectl -n "$NS" get pods -l app=hold -o name | wc -l)" = 3 ] && break; sleep 1; done
mkdir -p /tmp/pods
mk() { cat > /tmp/pods/$1.yaml <<EOF
apiVersion: v1
kind: Pod
metadata: {name: $1}
spec:
  terminationGracePeriodSeconds: 1
  $5
  containers:
  - name: app
    image: busybox:1.36
    command: ["sleep","600"]
    resources: {requests: {cpu: $2, memory: $3}, limits: {cpu: $4, memory: $3}}
EOF
}
mk p1 100m 100Mi 200m ""
mk p2 900m 100Mi 900m ""
mk p3 100m 100Mi 2 ""
mk p4 100m 100Mi 200m "priorityClassName: nightly-batch"
true'''
GATE_CHECK = r'''q() { kubectl -n "$NS" get quota etude-quota -o jsonpath="$1" 2>/dev/null; }
cpu() { awk -v v="$1" 'BEGIN{ if (v ~ /m$/) { sub(/m$/,"",v); printf "%d", v } else printf "%d", v*1000 }'; }
mem() { awk -v v="$1" 'BEGIN{u=v; sub(/^[0-9.]+/,"",u); n=v+0; if(u=="Gi")n*=1024; else if(u=="Ki")n/=1024; else if(u=="")n/=1048576; printf "%d", n}'; }
rc=$(( $(cpu "$(q '{.status.hard.requests\.cpu}')") - $(cpu "$(q '{.status.used.requests\.cpu}')") ))
rm_=$(( $(mem "$(q '{.status.hard.requests\.memory}')") - $(mem "$(q '{.status.used.requests\.memory}')") ))
[ "$rc" -ge 300 ] && [ "$rm_" -ge 300 ] || exit 1
g=/tmp/.gate-$$; rm -rf $g; mkdir -p $g; t=$(date +%s)
mk() { printf 'apiVersion: v1\nkind: Pod\nmetadata:\n  name: %s\nspec:\n  %s\n  containers:\n  - name: app\n    image: busybox:1.36\n    command: ["sleep","60"]\n    resources:\n      requests: {cpu: %sm, memory: %sMi}\n      limits: {cpu: %s, memory: %sMi}\n' "$1" "$5" "$2" "$3" "$4" "$3" > $g/$6; }
before=$(kubectl -n "$NS" get pods -o name | wc -l)
kubectl -n "$NS" get pods --watch-only -o name > $g/w.log 2>&1 &
wp=$!
sleep 1
for v in 1 2; do
  d=$(( v * 50 ))
  rm -f $g/*.yaml
  mk ok1-$t-$v $((rc-d-50)) 100 $((rc-d))m "terminationGracePeriodSeconds: 1" ok-$v.yaml
  mk fit-$t-$v $rc $rm_ ${rc}m "terminationGracePeriodSeconds: 1" fit-$v.yaml
  mk cpu-$t-$v $((rc+d)) 100 $((rc+d))m "terminationGracePeriodSeconds: 1" cpu-$v.yaml
  mk mem-$t-$v 50 $((rm_+d)) 100m "terminationGracePeriodSeconds: 1" mem-$v.yaml
  if [ $v = 1 ]; then
    mk big-$t-$v 50 100 2 "terminationGracePeriodSeconds: 1" big-$v.yaml
    mk prio-$t-$v 50 100 100m "priorityClassName: ghost-$t" prio-$v.yaml
    printf 'apiVersion: v1\nkind: Pod\nmetadata:\n  name: typo-%s-%s\nspec:\n  restartPolicyy: Never\n  containers:\n  - name: app\n    image: busybox:1.36\n' $t $v > $g/typo-$v.yaml
    set -- $g/ok-1.yaml $g/cpu-1.yaml $g/fit-1.yaml $g/mem-1.yaml $g/big-1.yaml $g/prio-1.yaml $g/typo-1.yaml
    want="cpu-1.yaml mem-1.yaml big-1.yaml prio-1.yaml typo-1.yaml"
  else
    set -- $g/mem-2.yaml $g/fit-2.yaml $g/cpu-2.yaml $g/ok-2.yaml
    want="cpu-2.yaml mem-2.yaml"
  fi
  got=$(cd /tmp && timeout 6 sh /tmp/gate.sh "$@" 2>/dev/null | sed 's#.*/##; s/[[:space:]]*$//' | sort | tr '\n' ' ')
  exp=$(printf '%s\n' $want | sort | tr '\n' ' ')
  [ "$got" = "$exp" ] || { kill $wp 2>/dev/null; rm -rf $g; exit 1; }
done
sleep 1
kill $wp 2>/dev/null
made=$(grep -c -- "-$t-" $g/w.log)
rm -rf $g
[ "$made" = 0 ] && [ "$(kubectl -n "$NS" get pods -o name | wc -l)" = "$before" ]'''
b.nt('만들 수 없는 Pod 파일을 배포 전에 골라내기',
     '배포하기 전에 Pod 파일들을 점검하는 스크립트 `/tmp/gate.sh` 를 만드세요. `sh /tmp/gate.sh 파일1 파일2 ...` 로 부르면, 이 네임스페이스에서 **만들려고 하면 거부될 파일**의 경로만 **한 줄에 하나씩** 출력하고, 만들 수 있는 파일은 아무것도 출력하지 않습니다.\n\n'
     '- 실제로 Pod 를 만들면 안 됩니다. 점검만 합니다.\n'
     '- 거부되는 이유는 하나가 아닙니다. 연습용 파일 `/tmp/pods/p1.yaml`~`p4.yaml` 로 서로 다른 거부 이유를 직접 확인해 보세요.\n'
     '- 채점은 그때그때의 쿼터 남은 양에 맞춰 새 파일들을 만들어 스크립트를 돌립니다. 남은 양에 딱 맞는 파일은 만들 수 있습니다.',
     '`kubectl apply` 에는 실제로 만들지 않고 결과만 묻는 옵션이 두 가지 방식으로 있습니다. 어느 쪽이 쿼터와 LimitRange 를 알고 있는지 연습용 파일로 비교해 보세요. 명령의 종료 코드가 거부 여부를 알려 줍니다.',
     "for f in /tmp/pods/p*.yaml; do echo \"== $f\"; kubectl apply --dry-run=server -f $f 2>&1 | tail -1 | cut -c1-160; done\ncat > /tmp/gate.sh <<'EOF'\nfor f in \"$@\"; do\n  kubectl apply --dry-run=server -f \"$f\" >/dev/null 2>&1 || echo \"$f\"\ndone\nEOF\nsh /tmp/gate.sh /tmp/pods/p*.yaml\nkubectl get pods\n\n"
     "# --dry-run=client 는 서버에 묻지 않아 쿼터·LimitRange·PriorityClass 를 모른다. --dry-run=server 는 실제 만들 때와 같은 검증(필드 검증과 admission)을 거치고 저장만 하지 않는다. 종료 코드가 0 이 아니면 거부된 것이다",
     S6, [chk('스크립트가 있다', '[ -s /tmp/gate.sh ]'),
          chk('거부될 파일만 골라내고 아무것도 만들지 않는다', GATE_CHECK)])

# ---------- 퀴즈 ----------
b.choice('StatefulSet 의 Pod 를 만들지 못할 때 거부 사유는 어디에 남을까',
         'StatefulSet `db` 를 만들었는데 Pod `db-0` 이 하나도 생기지 않습니다. 컨테이너의 CPU 한도가 LimitRange 상한을 넘어서 서버가 Pod 생성을 거부한 상황입니다. 이 거부 사유(FailedCreate 이벤트)는 어디에서 읽을 수 있을까요?',
         'Deployment 는 ReplicaSet 을 거쳐 Pod 를 만듭니다. StatefulSet 은 어떤 구조인지 떠올려 보세요.',
         ['StatefulSet 오브젝트 자신의 이벤트', 'StatefulSet 이 만든 ReplicaSet 의 이벤트', 'Pod 가 없으니 이벤트도 남지 않는다', '네임스페이스에 있는 LimitRange 의 이벤트'], 0,
         'StatefulSet·DaemonSet·Job 은 컨트롤러가 Pod 를 직접 만들기 때문에 거부 사유가 **자기 자신**의 FailedCreate 이벤트에 남습니다(Deployment 만 ReplicaSet 을 거치므로 ReplicaSet 에 남습니다). Pod 가 없다고 흔적이 없는 것이 아니고, LimitRange 는 판정만 할 뿐 이벤트를 쓰지 않습니다.')
b.fill('DaemonSet 이 띄워야 하는 노드 수 읽기',
       'DaemonSet `log-agent` 의 Pod 가 하나도 없습니다. 컨트롤러가 "이 DaemonSet 은 몇 개 노드에서 Pod 를 띄워야 한다" 고 센 값을 뽑아 봅니다. 맞는 노드가 하나도 없으면 이 값은 0 입니다. 빈칸에는 상태 필드 이름이 들어갑니다.',
       '`kubectl get ds` 의 첫 숫자 열 이름을 떠올려 보세요.',
       'kubectl get ds log-agent -o custom-columns=NODES:.status.{0}', ['desiredNumberScheduled', 'currentNumberScheduled', 'numberReady', 'numberAvailable', 'updatedNumberScheduled'], [0],
       '`desiredNumberScheduled` 는 조건에 맞는 노드 수, 즉 Pod 가 있어야 할 노드 수이고 `kubectl get ds` 의 DESIRED 열입니다. `currentNumberScheduled` 는 지금 Pod 가 떠 있는 노드 수, `numberReady` 는 그중 준비된 수, `numberAvailable` 은 준비된 뒤 최소 시간을 넘긴 수, `updatedNumberScheduled` 는 최신 템플릿으로 도는 수입니다. 맞는 노드가 없으면 desired 가 0 이라 Pod 도 이벤트도 생기지 않습니다.')
_o = ['kubectl get deploy 로 READY 가 모자란 Deployment 를 찾는다',
      'ReplicaSet 이벤트에서 쿼터 오류가 어느 자원을 얼마나 요청했다고 하는지 읽는다',
      '그 자원을 Pod 가 실제로 얼마나 쓰는지 잰다',
      '요청량을 실제 사용량에 여유를 더한 값으로 고쳐 적용한다',
      '모든 복제본이 Ready 가 되는지 rollout status 로 확인한다']
_shuf = [3, 0, 4, 2, 1]
b.order('쿼터 때문에 일부만 뜨는 Deployment 를 실제 사용량에 맞추는 순서',
        '네임스페이스에 Deployment 가 여럿 있고 그중 어느 것이 복제본을 다 채우지 못하는지는 아직 모릅니다. 쿼터 오류가 알려 준 자원(CPU 인지 메모리인지)을 기준으로 실제 사용량을 재고, 그 값으로 고친 뒤 결과를 확인하려 합니다. 순서대로 놓으세요.',
        '값을 정하기 전에 무엇을 알아야 하는지, 고친 뒤에는 무엇을 봐야 하는지 생각해 보세요.',
        [_o[i] for i in _shuf], [_shuf.index(i) for i in range(5)],
        '모자란 Deployment 를 찾고, 사유가 적힌 ReplicaSet 이벤트로 어느 자원이 얼마나 부족한지 읽습니다. 그 자원의 실제 사용량을 재야 근거 있는 값을 정할 수 있고, 값을 고친 뒤에야 rollout status 로 모든 복제본이 뜨는지 확인할 수 있습니다. 사용량을 재지 않고 요청량만 줄이면 실제보다 낮게 적어 노드가 과하게 채워질 수 있습니다.')

if __name__ == '__main__':
    preview(b)
