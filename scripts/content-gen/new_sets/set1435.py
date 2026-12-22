import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1435: k8s 단원 61(Pod 수명주기·보안·네트워크 정책) 실습 — 수명주기 쪽. 퀴즈 294(Pod 수명주기·이미지 정책·라벨 셀렉터 (2/2)) 자리에 둔다(최종 순서는 리드가 정한다). 실습 5개(퀴즈 없음).
# 근거: 2026-12-22 공개 분야 실습 빈틈 채우기(/tmp/fill/brief.md, k8s_add.md).
# 비교한 세트: 단원 61 전부(151·294·153·295·157·296·163·297·166·298 퀴즈, 25·236·481·497·646·670·701·720·740·783·799·881·882·943 실습)와
#   k8s 분야 실습 제목 전체(약 1,050문항). 특히 375:2(Init 에서 멈춘 원인 컨테이너), 26·670:3·783:5(종료 유예·SIGTERM), 492(finalizer 로 멈춘 Terminating),
#   499(wait --for=delete, replace --force), 512:4(쓰는 중인 PVC 삭제), 682(다시 만들어도 남는 볼륨), 703(PVC 보존 정책), 646:1·813(QoS 읽기·OOM 순서),
#   336·881(라벨 셀렉터), 496(rollout pause), 702(두 버전을 고르는 Service).
#   겹치지 않게 고른 것:
#   - 1번: 기동이 느린 Pod 를 status 의 시각(startTime, Initialized, Ready 조건 시각)으로 나눠 재는 일. 시각을 읽는 실습은 없었다.
#     (2026-12-22 리뷰 반영) sleep 초를 컨테이너 안에서 뽑아 Pod 명령에 숫자가 드러나지 않게 했다. 기대값은 체크가 status 시각으로 다시 계산한다.
#   - 2번: 유예 시간이 긴 Pod 가 Terminating 에 오래 머물러 같은 이름으로 다시 못 띄우는 상황. 26·670·783 은 유예를 줄이도록 고치고, 492 는 finalizer 다.
#     여기는 이미 지우는 중인 Pod 를 API 에서 바로 지우고(--force) 같은 이름으로 다시 띄운다.
#   - 3번: StatefulSet 의 Pod 하나만 빈 새 볼륨으로 다시 띄우기(PVC 를 먼저 지우고 Pod 를 지움). 512:4 는 지운 PVC 가 Terminating 인 것만, 682 는 볼륨이 남는 것만 본다.
#   - 4번: Deployment 의 셀렉터 라벨을 바꾸기(셀렉터는 바꿀 수 없어 다시 만들고, --cascade=orphan 이면 남는 옛 ReplicaSet·Pod 를 정리, Service 셀렉터도 함께).
#     217:14 는 같은 사실을 묻는 퀴즈, 499:7 은 Job 템플릿의 replace --force, 348:11 은 Service 셀렉터만 바꿔 버전을 넘긴다. Deployment 셀렉터를 옮기는 실습은 없다.
#     (2026-12-22 손질) 처음 4번은 '멈춘 롤아웃에서 pod-template-hash 로 새 버전 Pod 고르기' 였으나 형제 세트 1433:1 과 같은 상황·기법이라 바꿨다.
#   - 5번: Pod 를 Guaranteed 로 만들기. 646:1 은 QoS 를 읽기만 한다. 여기는 LimitRange 가 준비(init) 컨테이너에도 기본값을 채워 Burstable 로 남는 함정까지 고친다.
#     겹침(받아들임): 351:6(컨테이너 하나의 requests·limits 를 같게)·500:2(새 Pod 를 값을 주어 Guaranteed 로) 도 Guaranteed 만들기다.
#     이 문제는 값을 적지 않은 사이드카·init 컨테이너에 LimitRange 기본값이 들어가 Burstable 로 남는 것을 찾는 각도라 남긴다.
# 클러스터(k3s v1.36.2, 2026-12-22)에서 확인: 학습자(edit)는 pods/status 를 patch 할 수 없다(Forbidden, auth can-i 는 yes 라고 답함). 이미 지우는 중인 Pod 에
#   --grace-period=1 만 주고 다시 지우면 deletionGracePeriodSeconds 는 1 이 되지만 Pod 는 끝나지 않았고(5분 넘게 Running), --grace-period=0 --force 는 바로 지운다. 쓰는 중인 PVC 를 지우면 Pod 를 지울 때까지 Terminating 이고, Pod 를 지우면 StatefulSet 이
#   새 PVC 로 Pod 를 다시 만든다(약 5초). init 컨테이너에 resources 를 안 적으면 LimitRange 기본값(50m/64Mi, 500m/256Mi)이 들어가 Pod 가 Burstable 이 된다.
#   Deployment 의 spec.selector 를 apply 로 바꾸면 'spec.selector: Invalid value: ...: field is immutable' 로 거부되고, 같은 파일의 Service 는 먼저 바뀐다.
#   delete deploy --cascade=orphan 뒤 새 셀렉터로 만들면 옛 ReplicaSet(주인 없음)과 그 Pod 가 남는다. 학습자 권한으로 endpointslice 를 읽을 수 있다.
# 샌드박스 k8s(학습자 네임스페이스, edit, baseline, 쿼터 pods 12·limits.cpu 4). 이미지는 busybox:1.36 만 쓴다. 모든 Pod 에 작은 requests·limits 를 적는다.
# 기대값·처음 상태는 /var/tmp/.lab1435/ 에 둔다(학습자가 root 라 읽을 수 있지만 위협 모델 안). NetworkPolicy 는 이 세트에서 쓰지 않는다.

K = 'kubectl -n "$NS"'
L = '/var/tmp/.lab1435'
RES = 'resources: {requests: {cpu: 5m, memory: 8Mi}, limits: {cpu: 50m, memory: 32Mi}}'

CLEAN = ("rm -rf /tmp/*.txt /tmp/*.yaml " + L + "; mkdir -p " + L + "\n"
         + K + " delete deploy,rs,sts,svc,job --all --ignore-not-found --wait=false >/dev/null 2>&1\n"
         + K + " delete pod --all --grace-period=0 --force --wait=false >/dev/null 2>&1\n"
         "for i in $(seq 1 40); do [ -z \"$(" + K + " get pod -o name 2>/dev/null)\" ] && break; sleep 1; done\n"
         + K + " delete pvc --all --ignore-not-found --wait=false >/dev/null 2>&1\n"
         "for i in $(seq 1 30); do [ -z \"$(" + K + " get pvc -o name 2>/dev/null)\" ] && break; sleep 1; done\n"
         "rnd() { echo $(( $(od -An -tu2 -N2 /dev/urandom | tr -d ' ') % $1 )); }\n")

J = lambda kind, name, path: K + f" get {kind} {name} -o jsonpath='{{{path}}}' 2>/dev/null"

# ---------------------------------------------------------------- 1. 기동 시간 나눠 재기
S1 = CLEAN + f"""cat <<'EOF' | {K} apply -f - >/dev/null
apiVersion: v1
kind: Pod
metadata:
  name: api
  labels: {{app: api}}
spec:
  terminationGracePeriodSeconds: 1
  initContainers:
  - name: fetch
    image: busybox:1.36
    {RES}
    command: [sh, -c, 'echo fetching models; sleep $(( $(od -An -N1 -tu1 /dev/urandom) % 7 + 3 )); echo done']
  containers:
  - name: app
    image: busybox:1.36
    {RES}
    command: [sh, -c, 'echo warming up; sleep $(( $(od -An -N1 -tu1 /dev/urandom) % 7 + 3 )); touch /tmp/ready; echo ready; exec sleep 7200']
    readinessProbe: {{exec: {{command: [test, -f, /tmp/ready]}}, periodSeconds: 1}}
EOF
{K} wait --for=condition=Ready pod/api --timeout=90s >/dev/null 2>&1
{J('pod', 'api', '.metadata.uid')} > {L}/uid"""

# 시각(2026-12-22T01:54:13Z) → 초. busybox date 는 T·Z 를 못 읽어 바꾼다
TS = lambda expr: '$(date -u -d "$(' + expr + ' | cut -c1-19 | tr T " ")" +%s)'
T_START = TS(J('pod', 'api', '.status.startTime'))
T_INIT = TS(J('pod', 'api', '{.status.conditions[?(@.type=="Initialized")].lastTransitionTime}'[1:-1]))
T_READY = TS(J('pod', 'api', '{.status.conditions[?(@.type=="Ready")].lastTransitionTime}'[1:-1]))
GET = lambda key: "awk '$1==\"" + key + "\"{print $2}' /tmp/startup.txt | tr -d '[:space:]'"

# ---------------------------------------------------------------- 2. Terminating 에 머무는 Pod
LEGACY_YAML = f"""cat > /tmp/legacy.yaml <<'EOF'
apiVersion: v1
kind: Pod
metadata:
  name: legacy
  labels: {{app: legacy}}
spec:
  terminationGracePeriodSeconds: 3600
  containers:
  - name: main
    image: busybox:1.36
    {RES}
    command: [sh, -c, 'trap "" TERM; echo serving; sleep 1500']
EOF"""
S2 = CLEAN + LEGACY_YAML + f"""
{K} apply -f /tmp/legacy.yaml >/dev/null
{K} wait --for=condition=Ready pod/legacy --timeout=90s >/dev/null 2>&1
{J('pod', 'legacy', '.metadata.uid')} > {L}/uid
{K} delete pod legacy --wait=false >/dev/null 2>&1
for i in 1 2 3 4 5; do [ -n "$({J('pod', 'legacy', '.metadata.deletionTimestamp')})" ] && break; sleep 1; done"""

# ---------------------------------------------------------------- 3. StatefulSet 의 Pod 하나만 새 볼륨으로
S3 = CLEAN + f"""cat <<'EOF' | {K} apply -f - >/dev/null
apiVersion: v1
kind: Service
metadata: {{name: db}}
spec: {{clusterIP: None, selector: {{app: db}}, ports: [{{port: 5432}}]}}
---
apiVersion: apps/v1
kind: StatefulSet
metadata: {{name: db}}
spec:
  serviceName: db
  replicas: 2
  selector: {{matchLabels: {{app: db}}}}
  template:
    metadata: {{labels: {{app: db}}}}
    spec:
      terminationGracePeriodSeconds: 1
      containers:
      - name: main
        image: busybox:1.36
        {RES}
        command: [sh, -c, 'exec sleep 7200']
        volumeMounts: [{{name: data, mountPath: /data}}]
  volumeClaimTemplates:
  - metadata: {{name: data}}
    spec: {{accessModes: [ReadWriteOnce], resources: {{requests: {{storage: 16Mi}}}}}}
EOF
{K} rollout status sts/db --timeout=150s >/dev/null 2>&1
tok=seg$(od -An -tx4 -N4 /dev/urandom | tr -d ' '); echo $tok > {L}/tok
{K} exec db-0 -- sh -c "echo ok > /data/$tok"
{K} exec db-1 -- sh -c 'echo "page 7 checksum mismatch" > /data/CORRUPT'
{J('pod', 'db-0', '.metadata.uid')} > {L}/pod0
{J('pvc', 'data-db-0', '.metadata.uid')} > {L}/pvc0
{J('pvc', 'data-db-1', '.metadata.uid')} > {L}/pvc1"""

# ---------------------------------------------------------------- 4. Deployment 의 셀렉터 라벨 바꾸기
S4 = CLEAN + f"""R=$(( $(rnd 2) + 2 )); echo $R > {L}/rep
cat > /tmp/shop.yaml <<EOF
apiVersion: apps/v1
kind: Deployment
metadata: {{name: shop}}
spec:
  replicas: $R
  selector:
    matchLabels: {{app: shop}}
  template:
    metadata:
      labels: {{app: shop}}
    spec:
      terminationGracePeriodSeconds: 1
      containers:
      - name: main
        image: busybox:1.36
        {RES}
        command: [sh, -c, 'echo shop up; exec sleep 7200']
---
apiVersion: v1
kind: Service
metadata: {{name: shop}}
spec:
  selector: {{app: shop}}
  ports: [{{port: 80, targetPort: 8080}}]
EOF
{K} apply -f /tmp/shop.yaml >/dev/null
{K} rollout status deploy/shop --timeout=120s >/dev/null 2>&1"""

NEWSEL = '{"app.kubernetes.io/name":"shop"}'
# 지우는 중이 아니고 옛 라벨이나 새 라벨이 붙은 Pod 마다: 이름 주인종류/주인이름
LIVE_PODS = K + " get pod -o jsonpath='{range .items[*]}{.metadata.name}|{.metadata.ownerReferences[0].kind}/{.metadata.ownerReferences[0].name}|{.metadata.labels.app}|{.metadata.labels.app\\.kubernetes\\.io/name}|{.metadata.deletionTimestamp}{\"\\n\"}{end}' 2>/dev/null | awk -F'|' '$5==\"\" && ($3==\"shop\" || $4==\"shop\") {print $1\" \"$2}'"
SHOP_RS = K + " get rs -o jsonpath='{range .items[?(@.metadata.ownerReferences[0].name==\"shop\")]}ReplicaSet/{.metadata.name}{\"\\n\"}{end}' 2>/dev/null"
SLICE = K + " get endpointslice -l kubernetes.io/service-name=shop -o jsonpath='{range .items[*].endpoints[*]}{.targetRef.name} {.conditions.ready}{\"\\n\"}{end}' 2>/dev/null"

# ---------------------------------------------------------------- 5. Guaranteed 로 만들기
S5 = CLEAN + f"""C=$(( ($(rnd 4) + 2) * 10 ))m; M=$(( ($(rnd 4) + 2) * 16 ))Mi; echo "$C $M" > {L}/app
cat > /tmp/ledger.yaml <<EOF
apiVersion: apps/v1
kind: Deployment
metadata:
  name: ledger
spec:
  replicas: 1
  selector:
    matchLabels: {{app: ledger}}
  template:
    metadata:
      labels: {{app: ledger}}
    spec:
      terminationGracePeriodSeconds: 1
      initContainers:
      - name: migrate
        image: busybox:1.36
        command: [sh, -c, 'echo migrating schema; sleep 1']
      containers:
      - name: app
        image: busybox:1.36
        command: [sh, -c, 'echo ledger up; exec sleep 7200']
        resources:
          requests: {{cpu: $C, memory: $M}}
          limits: {{cpu: $C, memory: $M}}
      - name: log
        image: busybox:1.36
        command: [sh, -c, 'exec sleep 7200']
EOF
{K} apply -f /tmp/ledger.yaml >/dev/null
{K} rollout status deploy/ledger --timeout=120s >/dev/null 2>&1"""

DEP = lambda path: J('deploy', 'ledger', path)
LIVE_QOS = K + " get pod -l app=ledger -o jsonpath='{range .items[*]}{.metadata.deletionTimestamp}|{.status.qosClass}{\"\\n\"}{end}' 2>/dev/null | awk -F'|' '$1==\"\"{print $2}' | sort -u"

b = SetBuilder(1435, 'Pod 수명주기 현장 작업: 기동 시간 나눠 재기, 지우는 중에 멈춘 Pod, StatefulSet 한 Pod 만 새 볼륨으로, 셀렉터 라벨 바꾸기, Guaranteed 만들기',
               'Pod 가 만들어져 준비되고, 지워지고, 다시 만들어지는 과정에서 현장에서 자주 만나는 일을 직접 합니다. 느린 기동을 단계별 시각으로 나눠 재고, 지우는 중에 오래 머무는 Pod 를 끝내고, StatefulSet 의 Pod 하나만 빈 볼륨으로 다시 띄우고, 바꿀 수 없는 Deployment 셀렉터를 새 라벨로 옮기고, QoS 를 Guaranteed 로 맞춥니다.',
               'k8s', 'k8s', 61, 84, '🔄',
               [{"title": "Pod 수명주기", "url": "https://kubernetes.io/docs/concepts/workloads/pods/pod-lifecycle/"},
                {"title": "StatefulSet", "url": "https://kubernetes.io/docs/concepts/workloads/controllers/statefulset/"},
                {"title": "Pod 의 QoS 등급", "url": "https://kubernetes.io/docs/concepts/workloads/pods/pod-qos/"}], 1435)
b.use_case = '"Pod 가 왜 늦게 뜨나요", "같은 이름으로 다시 못 띄워요", "이 복제본만 데이터를 새로 받게 해 주세요" 같은 요청을 처리할 때 써요.'

# 1
b.nt('기동이 느린 Pod 의 시간을 단계별로 나눠 재기',
     'Pod `api` 가 뜨는 데 오래 걸린다는 신고가 왔습니다. 준비 컨테이너(init) 단계와 앱이 준비되기까지의 단계 중 어디서 시간을 쓰는지 Pod 의 status 에 남은 시각으로 재세요.\n\n'
     '- `init` 단계: Pod 가 시작된 시각(`status.startTime`)부터 `Initialized` 조건이 참이 된 시각까지\n'
     '- `app` 단계: `Initialized` 조건이 참이 된 시각부터 `Ready` 조건이 참이 된 시각까지\n\n'
     '두 값을 초 단위 정수로 `/tmp/startup.txt` 에 아래 꼴로 적으세요. Pod 는 지우거나 다시 만들지 마세요.\n\n```\ninit 7\napp 4\n```',
     '`kubectl get pod api -o yaml` 의 `status` 아래에 `startTime` 과 `conditions` 가 있습니다. 조건마다 `lastTransitionTime` 이 그 조건이 바뀐 시각입니다. 시각은 초까지 나오니 빼서 계산하면 됩니다.',
     "kubectl get pod api -o jsonpath='{.status.startTime}{\"\\n\"}{range .status.conditions[*]}{.type} {.lastTransitionTime}{\"\\n\"}{end}'\n"
     "st=$(kubectl get pod api -o jsonpath='{.status.startTime}')\n"
     "in=$(kubectl get pod api -o jsonpath='{.status.conditions[?(@.type==\"Initialized\")].lastTransitionTime}')\n"
     "rd=$(kubectl get pod api -o jsonpath='{.status.conditions[?(@.type==\"Ready\")].lastTransitionTime}')\n"
     "# busybox date 는 T·Z 가 붙은 시각을 못 읽어 '2026-12-22 01:54:13' 꼴로 바꿔 초로 만든다\n"
     "st=$(date -u -d \"$(echo $st | cut -c1-19 | tr T ' ')\" +%s)\n"
     "in=$(date -u -d \"$(echo $in | cut -c1-19 | tr T ' ')\" +%s)\n"
     "rd=$(date -u -d \"$(echo $rd | cut -c1-19 | tr T ' ')\" +%s)\n"
     "printf 'init %s\\napp %s\\n' $((in - st)) $((rd - in)) > /tmp/startup.txt\ncat /tmp/startup.txt\n\n"
     "# describe 의 Start Time 은 지역 시간으로 나오고 조건의 시각은 보여 주지 않는다. 단계별 시각은 status 에 있다. init 이 길면 받는 자료·마이그레이션을, app 이 길면 앱 준비 과정과 readinessProbe 간격을 본다",
     S1,
     [chk('Pod 를 그대로 두었다', 'u=$(' + J('pod', 'api', '.metadata.uid') + '); [ -n "$u" ] && [ "$u" = "$(cat ' + L + '/uid)" ]'),
      chk('init 단계 시간이 맞다', 'v=$(' + GET('init') + '); [ -n "$v" ] && [ "$v" = "$(( ' + T_INIT + ' - ' + T_START + ' ))" ]'),
      chk('app 단계 시간이 맞다', 'v=$(' + GET('app') + '); [ -n "$v" ] && [ "$v" = "$(( ' + T_READY + ' - ' + T_INIT + ' ))" ]')])

# 2
b.nt('지우는 중(Terminating)에 멈춘 Pod 를 끝내고 같은 이름으로 다시 띄우기',
     'Pod `legacy` 를 지웠는데 `Terminating` 에서 끝나지 않습니다. 이 Pod 는 종료 유예 시간이 길고 종료 신호를 무시해서, 그대로 두면 한참 뒤에야 사라집니다. 같은 이름의 Pod 를 지금 바로 다시 띄워야 합니다.\n\n'
     '- 남아 있는 `legacy` 를 지금 끝내세요.\n'
     '- `/tmp/legacy.yaml`(처음 띄울 때 쓴 파일)로 같은 이름의 Pod 를 다시 만들어 준비(Ready)되게 하세요. 파일 내용은 바꾸지 마세요.',
     '같은 이름은 옛 Pod 가 API 에서 사라진 뒤에야 만들 수 있습니다. `kubectl delete --force` 는 노드에서 끝났는지 확인하지 않고 API 에서 바로 지우는 옵션입니다. 함께 줘야 하는 유예 시간 값은 `kubectl delete --help` 에서 찾아보세요.',
     "kubectl get pod legacy                     # STATUS Terminating\nkubectl get pod legacy -o jsonpath='{.metadata.deletionTimestamp} {.metadata.deletionGracePeriodSeconds}{\"\\n\"}'\n"
     "kubectl delete pod legacy --grace-period=0 --force   # 종료 확인을 기다리지 않고 API 에서 바로 지운다\n"
     "kubectl apply -f /tmp/legacy.yaml\nkubectl wait --for=condition=Ready pod/legacy --timeout=90s\n\n"
     "# 검증 환경에서는 이미 종료를 시작한 Pod 에 --grace-period=1 만 주어 다시 지우면 deletionGracePeriodSeconds 는 1 로 바뀌어도 Pod 가 끝나지 않았다. 버전·런타임에 따라 다를 수 있다.\n"
     "# --force 는 노드에서 컨테이너가 끝났는지 확인하지 않고 API 에서만 지운다. 옛 컨테이너는 노드에서 한동안 더 돌 수 있으니, 같은 데이터를 쓰는 StatefulSet 의 Pod 에는 조심해서 쓴다",
     S2,
     [chk('옛 Pod 는 사라지고 새 Pod 가 있다', 'u=$(' + J('pod', 'legacy', '.metadata.uid') + '); [ -n "$u" ] && [ "$u" != "$(cat ' + L + '/uid)" ]'),
      chk('새 Pod 는 지우는 중이 아니고 준비됐다', '[ -z "$(' + J('pod', 'legacy', '.metadata.deletionTimestamp') + ')" ] && [ "$(' + J('pod', 'legacy', '{.status.conditions[?(@.type=="Ready")].status}'[1:-1]) + ')" = True ]'),
      chk('파일 내용 그대로 만들었다', '[ "$(' + J('pod', 'legacy', '.spec.terminationGracePeriodSeconds') + ')" = 3600 ] && ' + J('pod', 'legacy', '.spec.containers[0].command[2]') + ' | grep -q "sleep 1500"')])

# 3
b.nt('StatefulSet 의 Pod 하나만 빈 새 볼륨으로 다시 띄우기',
     'StatefulSet `db` 의 두 번째 복제본 `db-1` 의 데이터가 망가졌습니다(`/data/CORRUPT`). 이 복제본은 다시 뜨면 다른 복제본에서 데이터를 새로 받으므로, `db-1` 만 **빈 새 볼륨**으로 다시 띄우면 됩니다.\n\n'
     '- `db-1` 이 새로 만든 빈 볼륨(PVC `data-db-1`)으로 다시 떠서 준비(Ready)되게 하세요.\n'
     '- `db-0` 과 그 볼륨(`data-db-0`)은 건드리지 마세요. StatefulSet 의 복제본 수(2)도 그대로입니다.\n\n'
     '파일만 지우는 것은 답이 아닙니다(망가진 곳이 파일 하나라는 보장이 없습니다).',
     'StatefulSet 은 Pod 를 지우면 **같은 이름의 PVC** 로 다시 붙여 띄웁니다. 그러니 Pod 만 지우면 옛 볼륨이 그대로 붙습니다. 쓰는 중인 PVC 를 지우면 어떻게 되는지 `kubectl get pvc` 로 보면서, 순서를 생각해 보세요.',
     "kubectl get pod,pvc -l app=db              # PVC 는 volumeClaimTemplates 의 이름-Pod 이름\nkubectl get pvc\n"
     "kubectl delete pvc data-db-1 --wait=false   # 쓰는 중이라 Terminating 으로 기다린다 (pvc-protection)\n"
     "kubectl delete pod db-1                     # Pod 가 사라지면 PVC 도 지워지고, StatefulSet 이 새 PVC 로 db-1 을 다시 만든다\n"
     "sleep 5; kubectl rollout status sts/db --timeout=120s\nkubectl get pvc\nkubectl exec db-1 -- ls -la /data\n\n"
     "# 순서를 바꿔 Pod 를 먼저 지우면 StatefulSet 이 옛 PVC 로 곧바로 다시 띄워 PVC 를 지울 수 없게 된다. 이때는 PVC 를 지우고 Pod 를 한 번 더 지운다",
     S3,
     [chk('db-0 과 그 볼륨을 그대로 두었다', '[ "$(' + J('pod', 'db-0', '.metadata.uid') + ')" = "$(cat ' + L + '/pod0)" ] && [ "$(' + J('pvc', 'data-db-0', '.metadata.uid') + ')" = "$(cat ' + L + '/pvc0)" ] && ' + K + ' exec db-0 -- test -f /data/$(cat ' + L + '/tok)'),
      chk('복제본 수가 그대로다', '[ "$(' + J('sts', 'db', '.spec.replicas') + ')" = 2 ]'),
      chk('data-db-1 이 새로 만든 볼륨이다', 'u=$(' + J('pvc', 'data-db-1', '.metadata.uid') + '); [ -n "$u" ] && [ "$u" != "$(cat ' + L + '/pvc1)" ] && [ "$(' + J('pvc', 'data-db-1', '.status.phase') + ')" = Bound ]'),
      chk('db-1 이 빈 새 볼륨으로 준비됐다', '[ "$(' + J('pod', 'db-1', '{.status.conditions[?(@.type=="Ready")].status}'[1:-1]) + ')" = True ] && [ "$(' + J('pod', 'db-1', '{.spec.volumes[?(@.name=="data")].persistentVolumeClaim.claimName}'[1:-1]) + ')" = data-db-1 ] && ' + K + ' exec db-1 -- test ! -e /data/CORRUPT')])

# 4
b.nt('셀렉터 라벨을 바꿔야 하는 Deployment 옮기기',
     '팀의 라벨 규칙이 바뀌어, 앱을 고르는 라벨을 `app: shop` 에서 **`app.kubernetes.io/name: shop`** 으로 바꾸기로 했습니다. Deployment `shop` 과 Service `shop` 은 `/tmp/shop.yaml` 로 만들었습니다.\n\n'
     '- Deployment `shop` 의 셀렉터(`spec.selector.matchLabels`)와 Service `shop` 의 셀렉터를 **새 라벨 하나만** 쓰게 바꾸고, Pod 에도 그 라벨이 붙게 하세요.\n'
     '- 끝나면 Deployment 의 Pod 가 지금과 같은 수만큼 준비돼 있고, Service 가 그 Pod 들을 골라야 합니다.\n'
     '- 옛 라벨로 만들어진 Pod 가 **주인 없이 남지 않게** 정리하세요.\n\n'
     '파일만 고쳐 `kubectl apply` 해 보면 무엇이 거부되는지 먼저 확인해 보세요.',
     'Deployment 의 셀렉터는 만든 뒤 바꿀 수 없습니다(`field is immutable`). 셀렉터가 다른 Deployment 는 새로 만들어야 하니 옛 것을 지우고 다시 만듭니다. `kubectl delete --cascade=orphan` 으로 옛 Pod 를 남겨 둔 채 바꾸면 끊김은 줄지만, 남은 ReplicaSet 과 Pod 는 직접 지워야 합니다.',
     "kubectl get deploy shop -o jsonpath='{.spec.selector}{\"\\n\"}'\n"
     "sed -i 's#app: shop#app.kubernetes.io/name: shop#' /tmp/shop.yaml\n"
     "kubectl apply -f /tmp/shop.yaml          # Service 는 바뀌고 Deployment 는 field is immutable 로 거부된다\n"
     "kubectl delete deploy shop --cascade=orphan   # 옛 Pod 는 그대로 둔 채 Deployment 만 지운다\n"
     "kubectl apply -f /tmp/shop.yaml\n"
     "kubectl rollout status deploy/shop --timeout=120s\n"
     "kubectl delete rs -l app=shop           # 주인을 잃은 옛 ReplicaSet 과 그 Pod 를 지운다\n"
     "kubectl get pod --show-labels\n"
     "kubectl get endpointslice -l kubernetes.io/service-name=shop\n\n"
     "# --cascade=orphan 없이 지우면 Pod 도 함께 지워져 새 Pod 가 뜰 때까지 Service 뒤가 빈다.\n"
     "# 옛 ReplicaSet 을 남겨 두면 새 Deployment 가 고르지 않는 옛 Pod 가 계속 돈다(셀렉터가 달라 입양되지 않는다)",
     S4,
     [chk('Deployment 가 새 라벨 하나로 고르고 Pod 가 모두 준비됐다',
          '[ "$(' + J('deploy', 'shop', '.spec.selector') + ')" = \'{"matchLabels":' + NEWSEL + '}\' ] && r=$(cat ' + L + '/rep) && '
          '[ "$(' + J('deploy', 'shop', '{.spec.replicas}/{.status.readyReplicas}/{.status.updatedReplicas}/{.status.replicas}'[1:-1]) + ')" = "$r/$r/$r/$r" ]'),
      chk('Service 가 새 라벨로 Deployment 의 Pod 를 모두 고른다',
          '[ "$(' + J('svc', 'shop', '.spec.selector') + ')" = \'' + NEWSEL + '\' ] || exit 1; r=$(cat ' + L + '/rep); '
          'for i in 1 2 3 4 5 6; do o=$(' + LIVE_PODS + '); rs=$(' + SHOP_RS + '); '
          'e=$(echo "$o" | awk \'NF==2\' | while read n w; do echo "$rs" | grep -qx "$w" && echo "$n"; done | sort); '
          'g=$(' + SLICE + ' | awk \'$2=="true"{print $1}\' | sort); '
          '[ "$(echo "$e" | grep -c .)" = "$r" ] && [ "$e" = "$g" ] && exit 0; sleep 1; done; exit 1'),
      chk('옛 라벨로 만든 Pod 가 남아 있지 않다',
          'r=$(cat ' + L + '/rep); for i in 1 2 3 4 5 6; do o=$(' + LIVE_PODS + '); rs=$(' + SHOP_RS + '); '
          'a=$(echo "$o" | awk \'NF==2\' | grep -c .); m=$(echo "$o" | awk \'NF==2\' | while read n w; do echo "$rs" | grep -qx "$w" && echo "$n"; done | grep -c .); '
          '[ "$a" = "$r" ] && [ "$m" = "$r" ] && exit 0; sleep 1; done; exit 1')])

# 5
b.nt('정산 Pod 를 QoS Guaranteed 로 만들기',
     'Deployment `ledger` 의 Pod 는 노드 메모리가 모자랄 때 가장 늦게 쫓겨나도록 QoS 등급이 **Guaranteed** 여야 하는데, 지금은 `Burstable` 입니다(`kubectl get pod -l app=ledger -o jsonpath=\'{.items[*].status.qosClass}\'`).\n\n'
     'Deployment 를 고쳐 새 Pod 가 Guaranteed 가 되게 하세요. 파일 `/tmp/ledger.yaml` 을 고쳐 다시 적용해도 되고, 직접 고쳐도 됩니다.\n\n'
     '- 컨테이너와 준비 컨테이너는 빼지 말고, 이미지·명령도 그대로 둡니다.\n- `app` 컨테이너의 지금 requests·limits 값은 바꾸지 않습니다.\n- 끝나면 `ledger` Pod 1개가 준비(Ready)돼 있어야 합니다.',
     'Guaranteed 는 Pod 의 **모든** 컨테이너가 cpu·memory 모두 requests 와 limits 를 같은 값으로 가질 때만 붙습니다. 적지 않은 컨테이너에도 네임스페이스의 LimitRange 가 기본값을 채워 넣으니, 돌고 있는 Pod 를 `kubectl get pod -o yaml` 로 보면서 컨테이너마다 확인하세요.',
     "kubectl get pod -l app=ledger -o jsonpath='{range .items[*].spec.initContainers[*]}init {.name} {.resources}{\"\\n\"}{end}{range .items[*].spec.containers[*]}{.name} {.resources}{\"\\n\"}{end}'\n"
     "kubectl get limitrange -o yaml | grep -A6 limits:\n"
     "kubectl patch deploy ledger --type=json -p '[\n"
     "  {\"op\":\"add\",\"path\":\"/spec/template/spec/containers/1/resources\",\"value\":{\"requests\":{\"cpu\":\"10m\",\"memory\":\"16Mi\"},\"limits\":{\"cpu\":\"10m\",\"memory\":\"16Mi\"}}},\n"
     "  {\"op\":\"add\",\"path\":\"/spec/template/spec/initContainers/0/resources\",\"value\":{\"requests\":{\"cpu\":\"10m\",\"memory\":\"16Mi\"},\"limits\":{\"cpu\":\"10m\",\"memory\":\"16Mi\"}}}]'\n"
     "kubectl rollout status deploy/ledger --timeout=120s\nsleep 3   # 옛 Pod 가 사라질 때까지\nkubectl get pod -l app=ledger -o jsonpath='{.items[*].status.qosClass}{\"\\n\"}'\n\n"
     "# log 만 고치면 여전히 Burstable 이다. 준비 컨테이너 migrate 에도 LimitRange 가 requests 50m/64Mi, limits 500m/256Mi 를 넣어 값이 달라지기 때문이다. QoS 는 준비 컨테이너까지 보고 정한다",
     S5,
     [chk('Pod 가 준비됐고 롤아웃이 끝났다', '[ "$(' + DEP('.status.readyReplicas') + ')" = 1 ] && [ "$(' + DEP('.status.updatedReplicas') + ')" = 1 ] && [ "$(' + DEP('.status.replicas') + ')" = 1 ]'),
      chk('컨테이너 구성과 app 의 값이 그대로다', '[ "$(' + DEP('{range .spec.template.spec.initContainers[*]}{.name}:{.image} {end}{range .spec.template.spec.containers[*]}{.name}:{.image} {end}'[1:-1]) + ')" = "migrate:busybox:1.36 app:busybox:1.36 log:busybox:1.36 " ] && ' + DEP('.spec.template.spec.containers[0].command[2]') + ' | grep -q "ledger up" && set -- $(cat ' + L + '/app) && [ "$(' + DEP('{.spec.template.spec.containers[0].resources.requests.cpu} {.spec.template.spec.containers[0].resources.limits.cpu} {.spec.template.spec.containers[0].resources.requests.memory} {.spec.template.spec.containers[0].resources.limits.memory}'[1:-1]) + ')" = "$1 $1 $2 $2" ]'),
      chk('돌고 있는 Pod 가 Guaranteed 다', '[ "$(' + LIVE_QOS + ')" = Guaranteed ]')])

if __name__ == '__main__':
    preview(b)
