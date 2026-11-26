import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 763: HPA 와 PodDisruptionBudget 운영 — 대상 이름 오타(FailedGetScale), 수동 scale 을 되돌리는 HPA, behavior(안정화 창·증가 속도),
# 최대치에 걸린 HPA(ScalingLimited), 없는 지표 API 를 쓰는 HPA(custom.metrics.k8s.io), Ready 가 아닌 Pod 를 막는 PDB(unhealthyPodEvictionPolicy), 아무것도 고르지 못하는 PDB(selector).
# 단원 9(운영과 트러블슈팅)의 선택형 주제(HPA 란·TARGETS unknown·PodDisruptionBudget)를 손으로 해 보는 세트. 이미지는 busybox:1.36 만 쓴다(받기가 빠르고 종료도 빠르다).
# 겹침 점검: DB 의 k8s 터미널 퀘스트 전체(세트 6~37, 224~236, 336~345, 351, 375, 383, 481~500, 512, 629~633 …)와 형제 파일 set641~set760 의 과제·퀴즈 제목·본문(autoscal/HorizontalPod/PodDisruptionBudget grep)을 대조했다.
#   HPA 기존: 22(autoscale 로 만들기), 494(autoscaling/v2 메모리 지표 YAML), 735(라벨 정리 대상으로만 등장), 750(CPU 독차지하는 앱 찾아 내리기), 147·292·293(선택형·순서: TARGETS unknown 원인·점검 순서).
#   PDB 기존: 26(PDB 만들기), 714(minAvailable 이 replicas 와 같아 막힌 eviction 을 minAvailable 을 낮춰 풀기), 671(오래된 apiVersion 의 PDB 파일), 178·301·79(허용 개수 계산·최소 개수 채우기·drain).
#   각 과제가 새로운 이유:
#   1 HPA 대상 이름 오타: 22·494 는 만들기, 293 은 순서형. 대상 Deployment 이름이 틀려 AbleToScale=False/FailedGetScale 이 되는 것을 조건에서 읽고 고치는 실습은 없음(grep FailedGetScale 0건).
#   2 수동 scale 이 되돌려지는 HPA: 33·694 는 scale 과 apply 의 replicas. HPA 가 min/max 로 replicas 를 되돌려 버려 HPA 쪽 범위를 고쳐야 하는 상황은 없음.
#   3 behavior: 22·494 는 behavior 없이 만든다. 안정화 창(stabilizationWindowSeconds)과 scaleUp 정책은 없음(grep stabilizationWindowSeconds 0건).
#   4 ScalingLimited: 부하가 걸린 Pod 로 TooManyReplicas 를 읽고 maxReplicas 를 올려 실제로 늘어나는 것까지 보는 실습은 없음(750 은 top 으로 앱 찾기·내리기).
#   5 없는 custom metrics API: 293 은 TARGETS unknown 의 점검 순서(metrics-server·requests)만. 예제를 복사한 Pods 지표 HPA 가 FailedGetPodsMetric 이 되는 것은 없음.
#   6 Ready 가 아닌 Pod 와 PDB: 714 는 Ready Pod 가 모두 PDB 에 묶여 minAvailable 을 낮춰 푸는 것. 이 과제는 minAvailable 은 그대로 두고 Ready 가 아닌 Pod 를 내보내는
#     unhealthyPodEvictionPolicy 를 다룬다(grep unhealthyPodEvictionPolicy 0건).
#   7 selector 가 틀린 PDB: 26 은 만들기. 대상이 0 개인(Total 0, NoPods) PDB 를 읽고 selector 를 고치는 실습은 없음.
# 샌드박스 한계: kubectl drain·node 조작은 안 된다(클러스터 범위). 대신 eviction API(pods/eviction)는 edit 역할로 되는 것을 확인해 사용한다. 지표 서버(metrics-server)는 k3s 에 있다.
#   HPA 는 지표가 15~30초 늦게 반영되므로 setup 이 필요한 상태(조건)가 생길 때까지 기다리고, 고친 뒤의 반영은 학습자가 기다린다(체크는 spec 과 짧은 확인만).
#   부하 Pod(과제 4)는 limits.cpu 100m, 최대 3 개로 작게 쓴다. 모든 Pod 는 terminationGracePeriodSeconds 1.

K = 'kubectl -n "$NS"'
def kk(s): return s.replace('@K', K)

CLEAN = kk(r"""rm -rf /tmp/*.txt /tmp/*.yaml /tmp/*.sh /tmp/.s763_*
@K delete hpa,pdb,deploy,svc --all --ignore-not-found --wait=false >/dev/null 2>&1
@K delete events --all >/dev/null 2>&1
for i in $(seq 1 60); do @K delete pod --all --grace-period=1 --wait=false >/dev/null 2>&1; [ -z "$(@K get pod -o name 2>/dev/null)" ] && break; sleep 1; done
""")
RES = '{requests: {cpu: 10m, memory: 8Mi}, limits: {cpu: 50m, memory: 32Mi}}'

def dep(name, replicas, extra_labels='', cmd='"sleep 3600"', res=RES, probe=''):
    return f"""apiVersion: apps/v1
kind: Deployment
metadata: {{name: {name}}}
spec:
  replicas: {replicas}
  selector: {{matchLabels: {{app: {name}{extra_labels}}}}}
  template:
    metadata: {{labels: {{app: {name}{extra_labels}}}}}
    spec:
      terminationGracePeriodSeconds: 1
      containers:
      - name: main
        image: busybox:1.36
        command: [sh, -c, {cmd}]
        resources: {res}
{probe}"""

def hpa(name, target, mn, mx, metrics):
    return f"""apiVersion: autoscaling/v2
kind: HorizontalPodAutoscaler
metadata: {{name: {name}}}
spec:
  scaleTargetRef: {{apiVersion: apps/v1, kind: Deployment, name: {target}}}
  minReplicas: {mn}
  maxReplicas: {mx}
  metrics:
{metrics}"""

CPU60 = """  - type: Resource
    resource: {name: cpu, target: {type: Utilization, averageUtilization: 60}}
"""
CPU50 = CPU60.replace('60', '50')

def apply(*docs):
    return kk("@K apply -f - >/dev/null <<'EOF'\n" + "---\n".join(docs) + "EOF\n")

# HPA 한 줄 요약: 대상/최소/최대/목표 사용률
HL = K + r""" get hpa -o jsonpath='{range .items[*]}{.spec.scaleTargetRef.kind}/{.spec.scaleTargetRef.name} {.spec.minReplicas} {.spec.maxReplicas} {.spec.metrics[*].resource.target.averageUtilization}{"\n"}{end}'"""
COND = lambda hpa_name, typ, field: K + f""" get hpa {hpa_name} -o jsonpath='{{.status.conditions[?(@.type=="{typ}")].{field}}}'"""
def WAIT_COND(hpa_name, typ, field, val, n):
    return kk(f'for i in $(seq 1 {n}); do ' + COND(hpa_name, typ, field) + f' 2>/dev/null | grep -q {val} && break; sleep 1; done\n')
def REPLICAS_GE(dep_name, n, secs=8):
    return f'for i in $(seq 1 {secs}); do r=$(' + K + f' get deploy {dep_name} -o jsonpath=\'{{.spec.replicas}}\' 2>/dev/null); [ -n "$r" ] && [ "$r" -ge {n} ] && exit 0; sleep 1; done; exit 1'

DOCS = [{"title": "HorizontalPodAutoscaler 연습", "url": "https://kubernetes.io/docs/tasks/run-application/horizontal-pod-autoscale-walkthrough/"},
        {"title": "HPA 동작 방식(안정화 창·behavior)", "url": "https://kubernetes.io/docs/concepts/workloads/autoscaling/horizontal-pod-autoscale/"},
        {"title": "PodDisruptionBudget 설정", "url": "https://kubernetes.io/docs/tasks/run-application/configure-pdb/"},
        {"title": "API 시작 축출(eviction)", "url": "https://kubernetes.io/docs/concepts/scheduling-eviction/api-eviction/"}]

b = SetBuilder(763, 'HPA 와 PDB 운영 손연습: 대상 이름 오타, scale 을 되돌리는 HPA, behavior, 최대치에 걸린 HPA, 없는 지표 API, Ready 가 아닌 Pod 를 막는 PDB, 아무것도 못 고르는 PDB',
               '자동으로 Pod 수를 맞추는 HPA 와 Pod 를 내보낼 때 최소 개수를 지켜 주는 PodDisruptionBudget 이 잘 안 될 때를 직접 겪고 읽고 고칩니다. 대상 Deployment 이름이 틀린 HPA 의 조건 읽기, 손으로 scale 해도 되돌리는 HPA 의 범위 고치기, 늘리기·줄이기 속도를 정하는 behavior, 부하가 있는데 최대치에 걸려 못 늘어나는 HPA, 이 클러스터에 없는 지표 API 를 쓰는 HPA, Ready 가 아닌 Pod 를 eviction 으로 내보내지 못하게 막는 PDB 와 아무 Pod 도 고르지 못하는 PDB 를 다룹니다.',
               'k8s', 'k8s', 9, 90, '📈', DOCS, 763)

# 1
b.nt('TARGETS 가 <unknown> 이고 REPLICAS 가 0 인 HPA',
     'HPA `catalog-hpa` 는 Deployment `catalog` 의 Pod 를 CPU 사용률에 맞춰 늘리고 줄여야 합니다. 그런데 `kubectl get hpa` 에서 TARGETS 가 `<unknown>` 이고 REPLICAS 는 0 입니다.\n\n'
     '1. HPA 의 **조건(conditions)** 중 `AbleToScale` 이 `False` 인 이유(**reason** 한 단어)를 `/tmp/reason.txt` 에 저장하세요. (고치기 전에 읽어야 합니다. 고치면 조건이 바뀝니다)\n'
     '2. 원인을 고쳐 HPA 가 `catalog` 를 다루게 하세요. HPA 의 최소·최대 Pod 수와 목표 CPU 사용률은 그대로 두세요.',
     '`kubectl describe hpa 이름` 의 Conditions 나 `-o jsonpath` 로 `status.conditions` 를 읽을 수 있습니다. 메시지에 HPA 가 찾으려던 대상이 적혀 있습니다. HPA 가 가리키는 대상은 `spec.scaleTargetRef` 입니다.',
     "kubectl get hpa catalog-hpa\nkubectl describe hpa catalog-hpa            # Conditions 에서 AbleToScale False / FailedGetScale\nkubectl get hpa catalog-hpa -o jsonpath='{.status.conditions[?(@.type==\"AbleToScale\")].reason}' > /tmp/reason.txt\ncat /tmp/reason.txt\nkubectl get deploy                          # 진짜 이름 확인\nkubectl patch hpa catalog-hpa --type=merge -p '{\"spec\":{\"scaleTargetRef\":{\"name\":\"catalog\"}}}'\nkubectl get hpa catalog-hpa\n\n# 메시지: deployments.apps \"catalogue\" not found. 대상 이름이 틀리면 HPA 는 지표를 읽기도 전에 멈춘다. 고치면 몇 초 뒤 TARGETS 가 숫자로 바뀐다",
     CLEAN + apply(dep('catalog', 2), dep('search', 1), hpa('catalog-hpa', 'catalogue', 2, 5, CPU60)) + WAIT_COND('catalog-hpa', 'AbleToScale', 'reason', 'FailedGetScale', 40),
     [chk('조건에서 읽은 이유를 저장했다', '[ "$(tr -d " \\r\\n" < /tmp/reason.txt 2>/dev/null)" = FailedGetScale ]'),
      chk('HPA 가 catalog 를 가리키고 범위와 목표는 그대로다', HL + ' | grep -qx "Deployment/catalog 2 5 60"'),
      chk('다른 Deployment 는 그대로 있다', K + ' get deploy search -o name >/dev/null 2>&1')])

# 2
b.nt('scale 로 늘려도 곧 줄어드는 Deployment',
     'Deployment `web` 에는 HPA `web` 이 걸려 있습니다. 행사 기간 동안 `web` 을 **항상 5개 이상** 으로 두고 싶어 `kubectl scale deploy web --replicas=5` 를 해 보세요. 잠시 뒤 Pod 수가 다시 줄어듭니다.\n\n'
     'HPA 를 **지우지 말고**, HPA 의 범위를 고쳐 **최소 5개, 최대 8개** 로 만드세요. 목표 CPU 사용률은 그대로 두고, Pod 가 5개 이상으로 맞춰지는 것까지 확인하세요. (HPA 가 반영하는 데 15초쯤 걸립니다)',
     '`kubectl get deploy web -w` 를 열어 두고 scale 해 보면 누가 개수를 되돌리는지 보입니다. 개수를 정하는 쪽은 HPA 라서, 범위를 정하는 필드(`spec` 아래의 최소·최대)를 바꿉니다.',
     "kubectl scale deploy web --replicas=5\nsleep 15; kubectl get deploy web   # 곧 3 으로 되돌아간다 (직접 할 때는 -w 로 지켜보다 Ctrl+C)\nkubectl get hpa web           # MINPODS 1, MAXPODS 3\nkubectl patch hpa web --type=merge -p '{\"spec\":{\"minReplicas\":5,\"maxReplicas\":8}}'\nfor i in $(seq 1 40); do [ \"$(kubectl get deploy web -o jsonpath='{.spec.replicas}')\" -ge 5 ] && break; sleep 2; done\nkubectl get hpa web; kubectl get deploy web\n\n# HPA 가 있는 Deployment 의 replicas 는 HPA 가 정한다. 손으로 정한 값은 max 를 넘으면 max 로, min 에 못 미치면 min 으로 되돌려진다. 최소를 올리면 평소 부하가 없어도 5개를 유지한다",
     CLEAN + apply(dep('web', 1), hpa('web', 'web', 1, 3, CPU60)) + kk("@K rollout status deploy/web --timeout=60s >/dev/null 2>&1\ntrue\n"),
     [chk('HPA 는 남아 있고 범위가 5~8 이며 목표는 그대로다', HL + ' | grep -qx "Deployment/web 5 8 60"'),
      chk('Deployment 의 Pod 수가 5개 이상으로 맞춰졌다', REPLICAS_GE('web', 5))])

# 3
BEH_GET = K + r""" get hpa web -o jsonpath='{.spec.behavior.scaleDown.stabilizationWindowSeconds} {.spec.behavior.scaleUp.selectPolicy}{"\n"}{range .spec.behavior.scaleUp.policies[*]}{.type} {.value} {.periodSeconds}{"\n"}{end}'"""
b.nt('줄이기는 천천히, 늘리기는 한 걸음씩: behavior',
     'HPA `web` 은 부하가 잠깐 줄 때마다 Pod 를 줄였다가 다시 늘리는 일이 잦습니다. HPA 에 속도 규칙(`behavior`)을 추가하세요.\n\n'
     '- 줄일 때: 최근 **10분** 동안 계산된 필요 개수 중 **가장 큰 값**을 따르게 한다(안정화 창 10분)\n'
     '- 늘릴 때: **60초마다 Pod 를 최대 2개씩만** 더하게 한다\n\n'
     'HPA 의 최소·최대 Pod 수와 목표 CPU 사용률은 그대로 두세요.',
     '`kubectl explain hpa.spec.behavior` 로 하위 필드를 찾아보세요. `scaleDown` 과 `scaleUp` 아래에 각각 어떤 규칙이 있는지 나옵니다. 정책에는 종류(Pods 또는 Percent)·값·기간이 필요합니다.',
     "kubectl explain hpa.spec.behavior --recursive | head -30\nkubectl patch hpa web --type=merge -p '{\"spec\":{\"behavior\":{\"scaleDown\":{\"stabilizationWindowSeconds\":600},\"scaleUp\":{\"policies\":[{\"type\":\"Pods\",\"value\":2,\"periodSeconds\":60}]}}}}'\nkubectl get hpa web -o yaml | grep -A12 behavior\n\n# 줄일 때는 기본으로도 최근 5분(300초)의 가장 큰 권장 값을 따른다. 여기서는 10분으로 늘렸다. 늘릴 때는 기본으로 빠르게(100% 또는 4개 중 큰 쪽) 늘리므로 정책으로 속도를 제한한다",
     CLEAN + apply(dep('web', 2), hpa('web', 'web', 2, 6, CPU60)),
     [chk('HPA 의 범위와 목표는 그대로다', HL + ' | grep -qx "Deployment/web 2 6 60"'),
      chk('줄일 때의 안정화 창이 정해져 있다', '[ "$(' + BEH_GET + ' | sed -n 1p | cut -d" " -f1)" = 600 ]'),
      chk('늘리는 속도가 정확히 그 정책 하나로 제한되어 있다', '[ "$(' + BEH_GET + ' | tail -n +2 | grep -c .)" = 1 ] && ' + BEH_GET + ' | tail -n +2 | grep -qx "Pods 2 60"'),
      chk('늘리기가 꺼져 있지 않다', '[ "$(' + BEH_GET + ' | sed -n 1p | cut -d" " -f2)" != Disabled ]')])

# 4
b.nt('부하가 계속인데 더 늘어나지 않는 HPA',
     'Deployment `burner` 의 Pod 는 CPU 를 계속 씁니다(Pod 하나가 한도 100m 를 꽉 채웁니다). HPA `burner` 의 목표 CPU 사용률은 50% 인데, `kubectl get hpa burner` 를 보면 사용률이 목표를 한참 넘는데도 Pod 가 1개에서 늘어나지 않습니다.\n\n'
     '1. HPA 의 조건 중 `ScalingLimited` 의 **reason 한 단어**를 `/tmp/limited.txt` 에 저장하세요. (먼저 읽어 저장한 뒤 고치세요. 고치면 이유가 바뀝니다. 부하 Pod 가 뜬 뒤 처음 1분쯤은 TARGETS 가 `<unknown>` 일 수 있습니다.)\n'
     '2. 원인을 고쳐 Pod 가 더 늘어나게 하세요. 늘어나도 **최대 3개** 까지만 되게 하고, 최소 Pod 수와 목표 CPU 사용률은 그대로 두세요. Pod 가 2개 이상이 된 것까지 확인하세요. (HPA 가 반영하는 데 15~30초 걸립니다)',
     '`kubectl describe hpa burner` 의 Conditions 에서 `ScalingLimited` 줄을 보세요. 메시지가 어떤 값이 어떤 값보다 크다고 말해 주는지 읽으면 고칠 필드가 보입니다.',
     "kubectl get hpa burner                      # TARGETS 가 200%/50% 인데 REPLICAS 는 1\nkubectl describe hpa burner                 # ScalingLimited True / TooManyReplicas\nkubectl get hpa burner -o jsonpath='{.status.conditions[?(@.type==\"ScalingLimited\")].reason}' > /tmp/limited.txt\ncat /tmp/limited.txt\nkubectl patch hpa burner --type=merge -p '{\"spec\":{\"maxReplicas\":3}}'\nfor i in $(seq 1 60); do [ \"$(kubectl get deploy burner -o jsonpath='{.spec.replicas}')\" -ge 2 ] && break; sleep 2; done\nkubectl get hpa burner\n\n# TooManyReplicas: 계산한 필요 개수(여기서는 4)가 maxReplicas(1)보다 커서 max 로 잘렸다는 뜻이다. max 를 3 으로 올리면 3개까지 늘어난다",
     CLEAN + apply(dep('burner', 1, cmd='"while :; do :; done"', res='{requests: {cpu: 50m, memory: 8Mi}, limits: {cpu: 100m, memory: 32Mi}}'), hpa('burner', 'burner', 1, 1, CPU50)) + WAIT_COND('burner', 'ScalingLimited', 'status', 'True', 90),
     [chk('조건에서 읽은 이유를 저장했다', '[ "$(tr -d " \\r\\n" < /tmp/limited.txt 2>/dev/null)" = TooManyReplicas ]'),
      chk('HPA 의 최대가 3 이고 최소와 목표는 그대로다', HL + ' | grep -qx "Deployment/burner 1 3 50"'),
      chk('Pod 가 2개 이상으로 늘어났다', REPLICAS_GE('burner', 2))])

# 5
b.nt('예제를 복사해 만든 HPA 가 동작하지 않을 때',
     '인터넷 예제를 복사해 HPA `shop` 을 만들었더니 TARGETS 가 `<unknown>/100` 이고 Pod 수를 조절하지 못합니다. CPU 지표가 아니라 **초당 요청 수** 지표를 쓰도록 되어 있습니다.\n\n'
     '1. HPA 의 조건 `ScalingActive` 의 메시지에서 HPA 가 찾지 못한 **API 이름**(`metrics.k8s.io` 로 끝나는 것)을 `/tmp/api.txt` 에 저장하세요. (먼저 읽어 저장한 뒤 고치세요. 고치면 이유가 바뀝니다.)\n'
     '2. 이 클러스터에서 실제로 가져올 수 있는 지표로 바꿔 HPA 가 일할 수 있게 하세요. HPA 의 최소·최대 Pod 수는 그대로 두세요.',
     '`kubectl describe hpa shop` 의 Conditions 와 Events 에 오류 메시지가 있습니다. 클러스터에서 `kubectl top pod` 로 볼 수 있는 종류의 지표(CPU·메모리)는 어떤 형태(`type`)로 적는지 `kubectl explain hpa.spec.metrics` 로 찾아보세요.',
     "kubectl describe hpa shop\nkubectl get hpa shop -o jsonpath='{.status.conditions[?(@.type==\"ScalingActive\")].message}' | grep -o '[a-z]*[.]metrics[.]k8s[.]io' | head -n 1 > /tmp/api.txt\ncat /tmp/api.txt\nkubectl patch hpa shop --type=json -p '[{\"op\":\"replace\",\"path\":\"/spec/metrics\",\"value\":[{\"type\":\"Resource\",\"resource\":{\"name\":\"cpu\",\"target\":{\"type\":\"Utilization\",\"averageUtilization\":60}}}]}]'\nkubectl get hpa shop\n\n# 사용자 지정 지표(Pods·Object·External)는 Prometheus Adapter 같은 어댑터가 custom.metrics.k8s.io 를 제공해야 쓸 수 있다. 이 클러스터에는 metrics-server 의 metrics.k8s.io(CPU·메모리)만 있다",
     CLEAN + apply(dep('shop', 2), hpa('shop', 'shop', 2, 4, """  - type: Pods
    pods:
      metric: {name: http_requests_per_second}
      target: {type: AverageValue, averageValue: "100"}
""")) + WAIT_COND('shop', 'ScalingActive', 'reason', 'FailedGetPodsMetric', 60),
     [chk('찾지 못한 API 이름을 저장했다', 'grep -q "custom[.]metrics[.]k8s[.]io" /tmp/api.txt 2>/dev/null'),
      chk('HPA 가 shop 을 가리키고 범위는 그대로다', K + r""" get hpa -o jsonpath='{range .items[*]}{.spec.scaleTargetRef.name} {.spec.minReplicas} {.spec.maxReplicas}{"\n"}{end}' | grep -qx "shop 2 4" """),
      chk('이 클러스터가 제공하는 종류의 지표만 남았다', 't=$(' + K + ' get hpa shop -o jsonpath=\'{.spec.metrics[*].type}\' 2>/dev/null); [ -n "$t" ] && for x in $t; do case $x in Resource|ContainerResource) ;; *) exit 1;; esac; done; exit 0')])

# 6
UNHEALTHY = kk(r"""@K rollout status deploy/api --timeout=90s >/dev/null 2>&1
for p in $(@K get pod -l app=api -o name | head -n 2); do @K exec "$p" -- rm -f /tmp/ready >/dev/null 2>&1; done
for i in $(seq 1 30); do n=$(@K get pod -l app=api --no-headers | awk '$2=="0/1"' | wc -l); [ "$n" = 2 ] && break; sleep 1; done
@K get pod -l app=api --no-headers | awk '$2=="0/1"{print $1}' | while read -r n; do echo "$n $(@K get pod "$n" -o jsonpath='{.metadata.uid}')"; done > /tmp/.s763_brokenuids
@K get pod -l app=api --no-headers | awk '$2=="1/1"{print $1}' | head -n 1 > /tmp/.s763_keepname
@K get pod "$(cat /tmp/.s763_keepname)" -o jsonpath='{.metadata.uid}' > /tmp/.s763_keepuid
cat > /tmp/evict.sh <<'EOS'
#!/bin/sh
# 사용법: sh /tmp/evict.sh Pod이름   (eviction API 로 Pod 를 내보낸다. kubectl drain 이 하는 방식과 같다)
printf '{"apiVersion":"policy/v1","kind":"Eviction","metadata":{"name":"%s","namespace":"%s"}}' "$1" "$NS" | kubectl create --raw "/api/v1/namespaces/$NS/pods/$1/eviction" -f -
echo
EOS
true
""")
API_YAML = dep('api', 3, cmd='"touch /tmp/ready; sleep 3600"', probe="""        readinessProbe: {exec: {command: [test, -f, /tmp/ready]}, periodSeconds: 2}
""")
PDB = lambda sel: f"""apiVersion: policy/v1
kind: PodDisruptionBudget
metadata: {{name: api-pdb}}
spec:
  minAvailable: 2
  selector:
    matchLabels: {sel}
"""
b.nt('Ready 가 아닌 Pod 도 PDB 에 막혀 내보내지 못할 때',
     'Deployment `api` 는 Pod 3개 중 **둘이 Ready 가 아닙니다**(`0/1`). PodDisruptionBudget `api-pdb` 는 `minAvailable: 2` 입니다. 노드 점검을 위해 **Ready 가 아닌 Pod 두 개**를 eviction 으로 내보내고 새 Pod 로 교체하려 합니다.\n\n'
     '`sh /tmp/evict.sh Pod이름` 으로 내보내 보세요. 지금은 거부됩니다. 거부 이유를 읽고, **`minAvailable` 은 그대로 두고 PDB 를 지우지도 않은 채** 이 Pod 들을 내보낼 수 있게 PDB 를 고쳐서 두 Pod 를 내보내세요. 멀쩡한(Ready) Pod 는 건드리지 마세요. 새로 뜬 Pod 가 모두 Ready 가 되는 것까지 확인하세요.',
     '`kubectl get pdb api-pdb` 의 ALLOWED DISRUPTIONS 와 `kubectl describe pdb` 를 보세요. 이미 Ready 가 모자란 상태에서 Ready 가 아닌 Pod 를 어떻게 다룰지 정하는 필드를 `kubectl explain pdb.spec` 에서 찾을 수 있습니다.',
     "kubectl get pod -l app=api                 # 둘이 0/1\nkubectl get pdb api-pdb                    # ALLOWED DISRUPTIONS 0\nkubectl get pod -l app=api --no-headers | awk '$2==\"0/1\"{print $1}' | head -n 1 | xargs sh /tmp/evict.sh   # TooManyRequests\nkubectl explain pdb.spec.unhealthyPodEvictionPolicy\nkubectl patch pdb api-pdb --type=merge -p '{\"spec\":{\"unhealthyPodEvictionPolicy\":\"AlwaysAllow\"}}'\nfor p in $(kubectl get pod -l app=api --no-headers | awk '$2==\"0/1\"{print $1}'); do sh /tmp/evict.sh $p; done\nsleep 8; kubectl get pod -l app=api       # 새 Pod 가 1/1 이 된다\n\n# 기본 정책(IfHealthyBudget)은 Ready 가 이미 보장 수보다 모자라면 Ready 가 아닌 Pod 도 내보내지 못한다. AlwaysAllow 는 Ready 가 아닌 Pod 는 예산과 상관없이 내보내게 해 준다(Ready 인 Pod 는 여전히 예산을 지킨다)",
     CLEAN + apply(API_YAML, PDB('{app: api}')) + UNHEALTHY,
     [chk('PDB 의 보장 수는 그대로이고 Ready 가 아닌 Pod 에 대한 규칙이 바뀌었다',
          '[ "$(' + K + ' get pdb api-pdb -o jsonpath=\'{.spec.minAvailable} {.spec.unhealthyPodEvictionPolicy}\' 2>/dev/null)" = "2 AlwaysAllow" ]'),
      chk('멀쩡하던 Pod 는 그대로 남아 있다',
          '[ -s /tmp/.s763_keepuid ] && [ "$(' + K + ' get pod "$(cat /tmp/.s763_keepname)" -o jsonpath=\'{.metadata.uid}\' 2>/dev/null)" = "$(cat /tmp/.s763_keepuid)" ]'),
      chk('Ready 가 아니던 두 Pod 는 새 Pod 로 교체되었다',
          '[ "$(wc -l < /tmp/.s763_brokenuids 2>/dev/null)" = 2 ] && while read -r n u; do c=$(' + K + ' get pod "$n" -o jsonpath=\'{.metadata.uid}\' 2>/dev/null); [ "$c" != "$u" ] || exit 1; done < /tmp/.s763_brokenuids'),
      chk('Pod 3개가 모두 Ready 다',
          'for i in 1 2 3 4 5 6 7 8; do o=$(' + K + ' get pod -l app=api --no-headers 2>/dev/null); '
          '[ "$(echo "$o" | wc -l)" = 3 ] && [ "$(echo "$o" | awk \'$2=="1/1" && $3=="Running"\' | wc -l)" = 3 ] && exit 0; sleep 1; done; exit 1')])

# 7
b.nt('ALLOWED DISRUPTIONS 가 0 이고 Total 도 0 인 PDB',
     'Deployment `api`(Pod 3개)를 한 번에 하나만 내려가게 지켜 줄 PodDisruptionBudget `api-pdb`(`minAvailable: 2`)를 만들었습니다. 그런데 `kubectl describe pdb api-pdb` 를 보면 Total 이 0 이고, 점검 때 Pod 를 내보내도 아무 보호가 없습니다.\n\n'
     '원인을 찾아 고쳐서 PDB 가 **`api` 의 Pod 3개만** 보호하게 하세요. (같은 네임스페이스의 `docs` Deployment 의 Pod 는 보호 대상이 아닙니다.) `minAvailable` 은 그대로 두고, Deployment 는 건드리지 마세요. 고친 뒤 ALLOWED DISRUPTIONS 가 1 이 되는 것까지 확인하세요.',
     '`kubectl describe pdb` 의 Selector 줄과 Events 를 읽고, Pod 가 가진 라벨(`kubectl get pod --show-labels`)과 하나씩 맞춰 보세요. PDB 도 Service 처럼 라벨로 Pod 를 고릅니다.',
     "kubectl describe pdb api-pdb               # Selector: app=api,tier=back  Total 0, Events: NoPods\nkubectl get pod --show-labels\nkubectl patch pdb api-pdb --type=merge -p '{\"spec\":{\"selector\":{\"matchLabels\":{\"app\":\"api\",\"tier\":\"backend\"}}}}'\nsleep 3; kubectl get pdb api-pdb            # ALLOWED DISRUPTIONS 1\n\n# 선택하는 Pod 가 없는 PDB 는 오류 없이 만들어지고 아무것도 지키지 않는다. 아무 문제도 없는 것처럼 보이므로 ALLOWED DISRUPTIONS 와 Total(expectedPods) 로 확인한다",
     CLEAN + apply(dep('api', 3, extra_labels=', tier: backend'), dep('docs', 2), PDB('{app: api, tier: back}')) + kk("@K rollout status deploy/api --timeout=60s >/dev/null 2>&1\n@K rollout status deploy/docs --timeout=60s >/dev/null 2>&1\ntrue\n"),
     [chk('PDB 가 모두 api 의 Pod 3개만 보호하고 하나는 내려가도 된다',
          'for i in 1 2 3 4 5 6 7 8; do o=$(' + K + ' get pdb -o jsonpath=\'{range .items[*]}{.spec.minAvailable} {.status.expectedPods} {.status.disruptionsAllowed}{"\\n"}{end}\' 2>/dev/null); '
          '[ -n "$o" ] && [ "$(echo "$o" | grep -vcx "2 3 1")" = 0 ] && exit 0; sleep 1; done; exit 1'),
      chk('Deployment 와 Pod 의 라벨은 그대로다',
          '[ "$(' + K + ' get deploy api -o jsonpath=\'{.spec.template.metadata.labels.app} {.spec.template.metadata.labels.tier}\' 2>/dev/null)" = "api backend" ] && '
          '[ "$(' + K + ' get pod -l app=api,tier=backend --no-headers 2>/dev/null | wc -l)" = 3 ] && [ "$(' + K + ' get pod -l app=api --no-headers 2>/dev/null | wc -l)" = 3 ]')])

# 8 (choice)
b.choice('부하가 끝났는데도 Pod 가 몇 분 동안 줄지 않는다',
         'HPA 를 만든 뒤 설정은 건드리지 않았습니다. 부하가 끝나 CPU 사용률이 0% 로 떨어졌는데도 HPA 가 Pod 를 몇 분 동안 줄이지 않습니다. 가장 알맞은 이유는?',
         '늘릴 때와 줄일 때 HPA 가 얼마나 서두르는지 떠올려 보세요. 조건에 어떤 이름으로 나타나는지도 찾아보세요.',
         ['줄일 때는 기본으로 최근 5분의 가장 큰 계산값을 따라 서둘러 줄이지 않는다', 'metrics-server 가 5분에 한 번만 지표를 모아서 사용률이 늦게 반영된다', 'minReplicas 는 지금 떠 있는 Pod 수로 자동으로 맞춰져서 줄일 수 없다', 'Deployment 의 롤링 업데이트가 끝나야 HPA 가 줄이기를 시작한다'], 0,
         'HPA 는 부하가 잠깐 줄 때마다 Pod 를 줄였다가 다시 늘리는 흔들림을 막으려고, **줄일 때는 안정화 창(기본 300초)** 동안의 권장 개수 중 가장 큰 값을 따릅니다. 조건에 `ScaleDownStabilized`(최근 권장값이 지금보다 높아 가장 높은 값을 적용 중) 로 나타납니다. 늘릴 때는 기본으로 안정화 창이 없습니다. 창은 `behavior.scaleDown.stabilizationWindowSeconds` 로 바꿉니다. '
         'metrics-server 는 15초 안팎으로 지표를 모으고, `minReplicas` 는 설정한 값 그대로이며, 롤링 업데이트와는 관계없이 따로 판단합니다.')

# 9 (choice)
b.choice('롤링 업데이트는 PDB 를 지킬까',
         'Pod 3개짜리 Deployment 에 `minAvailable: 3` 인 PDB 가 있어 `kubectl drain` 으로는 Pod 를 하나도 내보낼 수 없습니다. 이 상태에서 새 이미지로 `kubectl set image` 를 해 롤링 업데이트(기본 전략)를 하면 어떻게 될까요?',
         'PDB 가 막아 주는 "중단"이 어떤 경로로 일어나는 중단인지, 롤링 업데이트는 Pod 를 어떤 방식으로 바꾸는지 생각해 보세요.',
         ['업데이트는 막히지 않고 maxSurge·maxUnavailable 에 따라 진행된다', '새 Pod 가 Ready 가 될 때까지 옛 Pod 를 못 지워 업데이트가 한참 멈춰 있게 된다', 'PDB 의 허용 개수가 0 이라 set image 명령 자체가 오류로 거부된다', '업데이트는 되지만 끝나면 PDB 가 새 Pod 기준으로 자동으로 다시 만들어진다'], 0,
         'PDB 는 **eviction API 를 거치는 자발적 중단**(drain 등)만 지킵니다. 롤링 업데이트는 Deployment·ReplicaSet 컨트롤러가 Pod 를 직접 지우고 만들기 때문에 PDB 를 보지 않고 `maxSurge`·`maxUnavailable` 만 따릅니다(minAvailable 3 인 PDB 가 있는 3개짜리 Deployment 의 업데이트가 그대로 끝나는 것을 k3s v1.35 에서 확인). 그래서 PDB 로 업데이트 속도를 제한할 수는 없고, PDB 는 삭제되지도 갱신되지도 않으며 명령도 거부되지 않습니다.')

# 10 (fill)
b.fill('HPA 가 계산하는 Pod 수', 'HPA 는 `현재 Pod 수 × (현재 평균 사용률 ÷ 목표 사용률)` 을 **올림**해서 필요한 Pod 수를 정합니다. 빈칸에 알맞은 수를 고르세요.',
       '먼저 곱셈과 나눗셈을 하고, 소수가 나오면 올림하세요.',
       '현재 Pod 4개의 평균 CPU 사용률이 65%, 목표가 50%, maxReplicas 가 10 이면 HPA 가 목표로 삼는 Pod 수는 {0} 개다.', ['5', '6', '7', '8', '9'], [1],
       '4 × (65 ÷ 50) = 5.2 이고 **올림**해서 6 개입니다. 올림하는 것은 목표를 넘기지 않으려는 것입니다. 단, 현재 사용률과 목표의 비율이 1 에서 10% 이내이면(허용 오차) 계산 자체를 건너뛰고 지금 개수를 유지합니다. 계산 결과는 항상 minReplicas·maxReplicas 범위로 잘립니다.')

# 11 (order)
b.order('Pod 가 바빠져 HPA 가 Pod 를 늘려 주기까지', 'Pod 의 CPU 사용률이 목표를 넘어 HPA 가 Pod 를 늘려 주기까지 일어나는 일을 일어나는 순서대로 놓으세요.', '각 단계가 앞 단계의 결과를 읽어 쓴다는 점을 생각해 보세요.',
         ['HPA 컨트롤러가 현재 사용률과 목표를 비교해 필요한 Pod 수를 계산한다', 'ReplicaSet 이 모자란 Pod 를 만들고 스케줄러가 노드를 정한다', 'Pod 가 일을 하며 CPU 를 쓴다', 'HPA 가 Deployment 의 replicas 를 계산한 수로 바꾼다', 'metrics-server 가 kubelet 에서 Pod 의 CPU 사용량을 모아 둔다'], [2, 4, 0, 3, 1],
         '사용량이 생겨야 metrics-server 가 모을 수 있고, HPA 컨트롤러는 모아 둔 값을 15초마다 읽어 필요한 개수를 계산합니다. 계산한 수를 Deployment 의 replicas 로 반영하면, Deployment 가 ReplicaSet 의 개수를 바꾸고 그 ReplicaSet 이 Pod 를 만든 뒤 스케줄러가 노드를 정합니다. 그래서 부하가 생기고 새 Pod 가 실제로 일을 시작하기까지 보통 1분 안팎 걸립니다.')

if __name__ == '__main__':
    preview(b)
