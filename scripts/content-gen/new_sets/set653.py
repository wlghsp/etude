import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 653: kubectl 도구·Job·Service 심화 손연습 (단원 62). 앞 세트: 170/299(자원), 174/300(편집·조회), 178/301(Job), 182/302(로그·디버깅), 186/303(Service), 484, 500, 348.
# 비교한 기존 k8s 터미널 세트: 22/233/493(Job 만들기·completions·backoffLimit·Indexed), 645(podFailurePolicy), 348(expose·EndpointSlice 개수·헤드리스 DNS),
#   494(sessionAffinity·port-forward), 224/500/19/646(jsonpath·custom-columns Pod 표), 484/499(wait·cp·patch), 487/492(field-selector·apply 기본), 351(requests 설정·QoS), 227(셀렉터 불일치).
# 새 점: ① Pod 여러 개의 requests 를 jsonpath range + awk 로 합산(351 은 설정·QoS 읽기뿐)  ② kubectl get --raw 로 API 경로 직접 읽기(원본 JSON, kind=ConfigMapList)
#   ③ StatefulSet 의 Pod 하나만 고르는 Service(statefulset.kubernetes.io/pod-name 라벨; 348 은 expose·selector 고치기뿐, 497 은 StatefulSet 정책). 학습자 edit 역할은 Endpoints·EndpointSlice 를 만들 수 없어 selector 없는 Service 는 제외  ④ publishNotReadyAddresses 헤드리스(Ready 아닌 Pod 가 목록에서 ready 로 보임)
#   ⑤ apply --prune -l 로 폴더에서 뺀 파일의 오브젝트만 정리(492 는 apply·--cascade·field-selector 삭제)  ⑥ Job 대상 custom-columns 표(비어 있는 값 <none> 처리)
#   ⑦ 이미 도는 Job 의 parallelism 을 patch 로 올리기(233·493 은 만들 때 지정).
# 이미지 받기는 기다리지 않는다. Pod 가 필요한 체크는 상태(스펙·status)만 보고, 오래 기다리지 않는다. 실습은 `$NS` 네임스페이스.

DOCS = [{"title": "kubectl get --raw", "url": "https://kubernetes.io/docs/reference/kubectl/generated/kubectl_get/"},
        {"title": "Service (selector 없는 Service)", "url": "https://kubernetes.io/docs/concepts/services-networking/service/"},
        {"title": "kubectl apply --prune", "url": "https://kubernetes.io/docs/tasks/manage-kubernetes-objects/declarative-config/"},
        {"title": "Job", "url": "https://kubernetes.io/docs/concepts/workloads/controllers/job/"}]

def clean(extra=''):
    return ("rm -rf /tmp/*.txt /tmp/*.json /tmp/*.yaml /tmp/app; " + extra).strip()

# ---------- 1. 요청량 합계 ----------
S1 = clean("kubectl delete pod req-a req-b req-c req-d -n $NS --ignore-not-found --grace-period=1 --wait=true --timeout=60s >/dev/null 2>&1") + """
s=$(date +%s)
A=$((100 + s % 9 * 10)); B=$((60 + s / 7 % 8 * 10)); C=$((30 + s / 3 % 5 * 5)); D=$((20 + s % 4 * 5))
mk() { # 이름 팀 요청량1 [요청량2]
  { echo "apiVersion: v1"; echo "kind: Pod"; echo "metadata: {name: $1, labels: {team: $2}}"; echo "spec:"; echo "  containers:"
    echo "  - {name: main, image: busybox, command: [sh, -c, 'sleep 3600'], resources: {requests: {cpu: $3, memory: 16Mi}, limits: {cpu: $3, memory: 32Mi}}}"
    [ -n "$4" ] && echo "  - {name: side, image: busybox, command: [sh, -c, 'sleep 3600'], resources: {requests: {cpu: $4, memory: 16Mi}, limits: {cpu: $4, memory: 32Mi}}}"
  } | kubectl apply -n $NS -f - >/dev/null
}
mk req-a billing ${A}m; mk req-b billing ${B}m; mk req-c billing ${C}m ${D}m; mk req-d other 100m
true"""
SUM = r"""kubectl get pods -n $NS -l team=billing -o jsonpath='{range .items[*].spec.containers[*]}{.resources.requests.cpu}{"\n"}{end}' | tr -d m | awk '{s+=$1} END{print s+0}'"""

# ---------- 2. get --raw ----------
S2 = clean("kubectl delete cm raw-1 raw-2 raw-3 raw-x -n $NS --ignore-not-found --wait=false >/dev/null 2>&1") + """
for n in raw-1 raw-2 raw-3; do kubectl create cm $n -n $NS --from-literal=k=v >/dev/null; kubectl label cm $n lab=raw -n $NS >/dev/null; done
kubectl create cm raw-x -n $NS --from-literal=k=v >/dev/null; kubectl label cm raw-x lab=other -n $NS >/dev/null
true"""

# ---------- 3. StatefulSet 의 Pod 하나만 고르는 Service ----------
S3 = clean("kubectl delete svc db-primary db -n $NS --ignore-not-found --wait=false >/dev/null 2>&1; kubectl delete sts db -n $NS --ignore-not-found --wait=true --timeout=90s >/dev/null 2>&1") + """
kubectl apply -n $NS -f - >/dev/null <<'EOF'
apiVersion: v1
kind: Service
metadata: {name: db}
spec:
  clusterIP: None
  selector: {app: db}
  ports:
  - port: 80
---
apiVersion: apps/v1
kind: StatefulSet
metadata: {name: db}
spec:
  serviceName: db
  replicas: 2
  podManagementPolicy: Parallel
  selector:
    matchLabels: {app: db}
  template:
    metadata:
      labels: {app: db}
    spec:
      containers:
      - {name: db, image: nginx, ports: [{containerPort: 80}], resources: {requests: {cpu: 20m, memory: 32Mi}, limits: {cpu: 50m, memory: 64Mi}}}
EOF
true"""
SLICE = "kubectl get endpointslice -n $NS -l kubernetes.io/service-name=db-primary -o jsonpath='{%s}' 2>/dev/null"

# ---------- 4. publishNotReadyAddresses ----------
S4 = clean("kubectl delete svc slow-hl -n $NS --ignore-not-found --wait=false >/dev/null 2>&1; kubectl delete pod slow -n $NS --ignore-not-found --grace-period=1 --wait=true --timeout=60s >/dev/null 2>&1") + """
kubectl apply -n $NS -f - >/dev/null <<'EOF'
apiVersion: v1
kind: Pod
metadata: {name: slow, labels: {app: slow}}
spec:
  containers:
  - name: slow
    image: busybox
    command: [sh, -c, 'sleep 3600']
    resources: {requests: {cpu: 20m, memory: 32Mi}, limits: {cpu: 50m, memory: 64Mi}}
    readinessProbe:
      exec: {command: [test, -f, /tmp/ready]}
      periodSeconds: 5
EOF
true"""

# ---------- 5. apply --prune ----------
S5 = clean("kubectl delete cm site-a site-b site-manual site-other -n $NS --ignore-not-found >/dev/null 2>&1") + """
mkdir -p /tmp/app
mkcm() { printf 'apiVersion: v1\\nkind: ConfigMap\\nmetadata:\\n  name: %s\\n  labels: {stack: %s}\\ndata:\\n  ver: "1"\\n' "$1" "$2" > "$3"; }
mkcm site-a lab /tmp/app/cm-a.yaml; mkcm site-b lab /tmp/app/cm-b.yaml; mkcm site-other other /tmp/other.yaml
kubectl apply -n $NS -f /tmp/app >/dev/null; kubectl apply -n $NS -f /tmp/other.yaml >/dev/null
kubectl create cm site-manual -n $NS --from-literal=ver=1 >/dev/null; kubectl label cm site-manual stack=lab -n $NS >/dev/null
true"""
CM = lambda n, path: f"kubectl get cm {n} -n $NS -o jsonpath='{{{path}}}' 2>/dev/null"

# ---------- 6. Job 표 ----------
S6 = clean("kubectl delete job rep-1 rep-2 rep-bad other-job -n $NS --ignore-not-found --wait=true --timeout=60s >/dev/null 2>&1") + """
mkjob() { # 이름 라벨 완료수 병렬수 명령 [backoff]
  printf 'apiVersion: batch/v1\\nkind: Job\\nmetadata:\\n  name: %s\\n  labels: {lab: %s}\\nspec:\\n  completions: %s\\n  parallelism: %s\\n  backoffLimit: %s\\n  template:\\n    spec:\\n      restartPolicy: Never\\n      containers:\\n      - {name: c, image: busybox, command: [sh, -c, "%s"], resources: {requests: {cpu: 20m, memory: 32Mi}, limits: {cpu: 50m, memory: 64Mi}}}\\n' "$1" "$2" "$3" "$4" "${6:-3}" "$5" | kubectl apply -n $NS -f - >/dev/null
}
mkjob rep-1 rep 1 1 'echo hi'; mkjob rep-2 rep 3 1 'echo hi'; mkjob rep-bad rep 1 1 'exit 1' 0; mkjob other-job other 1 1 'echo hi'
true"""
JT = "kubectl get jobs -n $NS -l lab=rep -o custom-columns=JOB:.metadata.name,DONE:.status.succeeded,FAILED:.status.failed"

# ---------- 7. Job parallelism ----------
S7 = clean("kubectl delete job crunch -n $NS --ignore-not-found --wait=true --timeout=60s >/dev/null 2>&1") + """
kubectl apply -n $NS -f - >/dev/null <<'EOF'
apiVersion: batch/v1
kind: Job
metadata: {name: crunch}
spec:
  completions: 6
  parallelism: 1
  template:
    spec:
      restartPolicy: Never
      containers:
      - {name: c, image: busybox, command: [sh, -c, 'sleep 300'], resources: {requests: {cpu: 20m, memory: 32Mi}, limits: {cpu: 50m, memory: 64Mi}}}
EOF
kubectl get job crunch -n $NS -o jsonpath='{.metadata.uid}' > /tmp/.crunch-uid
true"""

b = SetBuilder(653, 'kubectl 도구·Job·Service 손연습: 요청량 합산, get --raw, StatefulSet Pod 하나만 고르는 Service, 준비 안 된 주소 공개, apply --prune, Job 표와 parallelism',
               '단원에서 배운 도구를 한 단계 더 써 봅니다. Pod 여러 개의 CPU 요청량을 합산하고, kubectl 로 API 경로를 직접 읽고, StatefulSet 의 Pod 하나만 고르는 Service 를 만들고, 준비 안 된 Pod 의 주소까지 공개하는 헤드리스 Service 를 만들고, 폴더에서 뺀 파일의 오브젝트만 apply --prune 으로 정리하고, Job 상태를 표로 뽑고, 이미 도는 Job 의 병렬 수를 올립니다. 실습은 `$NS` 네임스페이스에서 합니다.',
               'k8s', 'k8s', 62, 257, '🧰', DOCS, 5)

b.nt('Pod 여러 개의 CPU 요청량 합치기',
     '`team=billing` 라벨이 붙은 Pod 들(컨테이너가 둘인 Pod 도 있습니다)의 **CPU requests 를 모두 더한 값**을 밀리코어 숫자만(단위 `m` 는 빼고) `/tmp/total.txt` 에 저장하세요. `team=other` Pod 는 합산하지 않습니다. 요청량은 실습마다 달라집니다.',
     'jsonpath 의 range 로 컨테이너마다 값을 한 줄씩 뽑은 뒤, 단위 글자를 떼고 awk 로 더해 보세요.',
     "kubectl get pods -n $NS -l team=billing -o jsonpath='{range .items[*].spec.containers[*]}{.name} {.resources.requests.cpu}{\"\\n\"}{end}'\n" + SUM + " > /tmp/total.txt\ncat /tmp/total.txt\n\n# 컨테이너 단위로 펼쳐야 두 컨테이너짜리 Pod 의 값이 빠지지 않는다. 스케줄러는 Pod 안 모든 컨테이너 requests 의 합으로 노드를 고른다",
     S1, [chk('합계가 맞다', 'exp=$(' + SUM + '); [ -s /tmp/total.txt ] && [ "$(tr -d "[:space:]" < /tmp/total.txt)" = "$exp" ] && [ "$exp" -gt 0 ]'),
          chk('Pod 를 건드리지 않았다', '[ "$(kubectl get pods -n $NS -l team=billing --no-headers 2>/dev/null | wc -l | tr -d " ")" = 3 ]')])

b.nt('API 경로를 직접 읽기',
     '`kubectl get` 은 내부에서 API 서버의 경로를 부릅니다. 그 경로를 직접 불러, 내 네임스페이스에서 `lab=raw` 라벨이 붙은 ConfigMap 목록의 **원본 응답(JSON)** 을 `/tmp/raw.json` 에 저장하세요. (`get cm -o json` 으로 만든 출력이 아니라 API 가 준 응답 그대로여야 합니다.)',
     'kubectl get 에는 사람이 읽는 표 대신 API 경로를 그대로 부르는 옵션이 있습니다. 경로는 /api/v1/namespaces/… 형태이고, 라벨 조건은 쿼리 문자열로 붙입니다.',
     "kubectl get --raw \"/api/v1/namespaces/$NS/configmaps?labelSelector=lab%3Draw\" > /tmp/raw.json\ncat /tmp/raw.json; echo\n\n# -o json 은 kubectl 이 List 로 다시 감싼 것이고, --raw 는 서버가 준 ConfigMapList 그대로다. -v=6 을 붙이면 kubectl get 이 부르는 경로가 보인다",
     S2, [chk('API 서버가 준 목록 응답이다', 'grep -q \'"kind":"ConfigMapList"\' /tmp/raw.json && grep -q \'"items":\\[\' /tmp/raw.json && grep -q \'"resourceVersion":"[0-9]\' /tmp/raw.json'),
          chk('lab=raw 인 ConfigMap 이 모두 들어 있다', 'grep -q \'"name":"raw-1"\' /tmp/raw.json && grep -q \'"name":"raw-2"\' /tmp/raw.json && grep -q \'"name":"raw-3"\' /tmp/raw.json'),
          chk('다른 라벨은 들어 있지 않다', '! grep -q \'"name":"raw-x"\' /tmp/raw.json')])

b.nt('StatefulSet 의 Pod 하나만 고르는 Service',
     'StatefulSet `db`(Pod 2개: `db-0`, `db-1`)가 있고, 기존 헤드리스 Service `db` 는 두 Pod 를 모두 고릅니다. 쓰기는 `db-0` 하나만 받아야 해서, **오직 `db-0` 로만 보내는 Service `db-primary`**(포트 80)를 만들어 주세요. Pod 에 직접 라벨을 붙이지 말고, StatefulSet 이 Pod 마다 자동으로 붙여 주는 라벨을 쓰세요.',
     'kubectl get pod db-0 --show-labels 로 Pod 마다 자동으로 붙는 라벨을 보세요. 그중 Pod 이름을 값으로 갖는 라벨이 있습니다.',
     "kubectl get pod db-0 -n $NS --show-labels\nkubectl apply -n $NS -f - <<'EOF'\napiVersion: v1\nkind: Service\nmetadata:\n  name: db-primary\nspec:\n  selector:\n    statefulset.kubernetes.io/pod-name: db-0\n  ports:\n  - port: 80\nEOF\nsleep 3\nkubectl get endpointslice -n $NS -l kubernetes.io/service-name=db-primary\n\n# 그 라벨은 StatefulSet 컨트롤러가 Pod 마다 붙인다(값 = Pod 이름). Pod 가 다시 만들어져도 같은 이름이면 같은 라벨이라 Service 가 계속 같은 Pod 를 가리킨다",
     S3, [chk('Service db-primary 가 있고 포트는 80 이다', '[ "$(kubectl get svc db-primary -n $NS -o jsonpath=\'{.spec.ports[0].port}\' 2>/dev/null)" = 80 ]'),
          chk('Pod 가 준비된 뒤 엔드포인트가 정확히 하나다', 'for i in 1 2 3 4 5 6 7 8 9 10; do n=$(' + SLICE % '.items[*].endpoints[*].addresses[*]' + ' | wc -w | tr -d " "); [ "$n" = 1 ] && exit 0; sleep 1; done; exit 1'),
          chk('Service 가 StatefulSet 이 붙여 주는 Pod 별 라벨로 고른다', 'kubectl get svc db-primary -n $NS -o jsonpath=\'{.spec.selector}\' 2>/dev/null | grep -Eq "statefulset.kubernetes.io/pod-name|apps.kubernetes.io/pod-index"'),
          chk('그 주소가 db-0 의 IP 다', 'ip=$(kubectl get pod db-0 -n $NS -o jsonpath=\'{.status.podIP}\' 2>/dev/null); [ -n "$ip" ] && [ "$(' + SLICE % '.items[*].endpoints[*].addresses[*]' + ' | tr -d " ")" = "$ip" ]')])

b.nt('준비 안 된 Pod 의 주소까지 공개하기',
     'Pod `slow` 는 준비 확인(readinessProbe)이 계속 실패해 **Ready 가 아닙니다.** (Pod 는 고치지 마세요.) 그래도 이 Pod 의 주소가 DNS 로 조회되게, `app=slow` 를 고르는 **헤드리스 Service `slow-hl`**(포트 80)을 만들되 **준비되지 않은 주소도 공개**하도록 하세요. 부트스트랩 중인 멤버끼리 서로 찾아야 하는 클러스터형 앱에서 쓰는 설정입니다.',
     'Service 스펙에 Ready 가 아닌 주소도 공개하라고 알리는 필드가 있습니다. kubectl explain svc.spec 에서 찾아 보세요. 헤드리스는 clusterIP 를 None 으로 둡니다.',
     "kubectl apply -n $NS -f - <<'EOF'\napiVersion: v1\nkind: Service\nmetadata:\n  name: slow-hl\nspec:\n  clusterIP: None\n  publishNotReadyAddresses: true\n  selector:\n    app: slow\n  ports:\n  - port: 80\nEOF\nsleep 3\nkubectl get endpointslice -n $NS -l kubernetes.io/service-name=slow-hl -o yaml | grep -A3 conditions\n\n# 이 필드가 없으면 Ready 가 아닌 Pod 의 엔드포인트는 ready: false 로 표시되고 일반 Service 의 트래픽 대상에서 빠진다",
     S4, [chk('헤드리스이고 app=slow 를 고른다', '[ "$(kubectl get svc slow-hl -n $NS -o jsonpath=\'{.spec.clusterIP}\' 2>/dev/null)" = None ] && [ "$(kubectl get svc slow-hl -n $NS -o jsonpath=\'{.spec.selector.app}\')" = slow ]'),
          chk('준비 안 된 주소도 공개하는 Service 다', '[ "$(kubectl get svc slow-hl -n $NS -o jsonpath=\'{.spec.publishNotReadyAddresses}\' 2>/dev/null)" = true ]'),
          chk('Pod 는 여전히 Ready 가 아니다', '[ "$(kubectl get pod slow -n $NS -o jsonpath=\'{.status.conditions[?(@.type=="Ready")].status}\' 2>/dev/null)" = False ]'),
          chk('그런데 엔드포인트는 ready 로 올라 있다', 'for i in 1 2 3 4 5 6 7 8; do v=$(kubectl get endpointslice -n $NS -l kubernetes.io/service-name=slow-hl -o jsonpath=\'{.items[*].endpoints[*].conditions.ready}\' 2>/dev/null); [ "$v" = true ] && exit 0; sleep 1; done; exit 1')])

b.nt('폴더에서 뺀 파일의 오브젝트만 정리하기',
     '`/tmp/app` 폴더의 `cm-a.yaml`, `cm-b.yaml` 은 이미 `kubectl apply -f /tmp/app` 으로 적용돼 있습니다(두 ConfigMap 모두 `stack: lab` 라벨). 이제 **b 는 쓰지 않게 됐고 a 의 `ver` 는 `"2"` 가 됩니다.** `cm-b.yaml` 을 폴더에서 지우고 `cm-a.yaml` 의 ver 를 `"2"` 로 고친 뒤, **한 번의 apply 로** 둘 다 반영하세요(b 를 `kubectl delete` 로 따로 지우지 말고 apply 가 정리하게 합니다). 이름이 `site-manual`(손으로 만듦, 같은 라벨)과 `site-other`(다른 라벨)인 ConfigMap 은 그대로 남아야 합니다. 내 권한은 이 네임스페이스 안뿐이라 권한 오류가 나면 지울 범위를 더 좁혀 보세요.',
     'apply 에도 입력에서 사라진 것을 정리하는 방법이 있습니다(`kubectl apply --help`). 무엇을 정리 대상으로 볼지 범위를 좁혀야 합니다.',
     "rm /tmp/app/cm-b.yaml\nsed -i 's/ver: \"1\"/ver: \"2\"/' /tmp/app/cm-a.yaml\nkubectl apply -n $NS -f /tmp/app --prune -l stack=lab --prune-allowlist=core/v1/ConfigMap\nkubectl get cm -n $NS -l 'stack in (lab,other)'\n\n# 학습자 권한은 네임스페이스 안뿐이라 --prune-allowlist 로 지울 종류(core/v1/ConfigMap)를 정해야 오류 없이 끝난다. --prune 은 이전 apply 기록(last-applied)이 있는 것 중 입력에 없는 것만 지운다. 손으로 만든 site-manual 은 기록이 없어 남는다. 실수로 --all 을 쓰면 라벨이 다른 apply 오브젝트까지 지워질 수 있어 -l 을 꼭 붙인다",
     S5, [chk('폴더에서 b 를 뺐고 a 는 ver 2 로 고쳤다', '[ ! -e /tmp/app/cm-b.yaml ] && grep -Eq \'ver: *["\'"\'"\']2["\'"\'"\']\' /tmp/app/cm-a.yaml'),
          chk('a 가 apply 로 새 값이 반영됐다', '[ "$(' + CM('site-a', '.data.ver') + ')" = 2 ] && ' + CM('site-a', '.metadata.annotations') + ' | grep -q last-applied'),
          chk('b 가 사라졌다', '! kubectl get cm site-b -n $NS >/dev/null 2>&1'),
          chk('손으로 만든 것과 다른 라벨의 것은 남아 있다', 'kubectl get cm site-manual site-other -n $NS >/dev/null 2>&1')])

b.nt('Job 상태를 표로 뽑기',
     '라벨 `lab=rep` 인 Job 세 개(`rep-1`, `rep-2`, `rep-bad`)가 돌고 있습니다. (`other-job` 은 다른 라벨입니다.) 모두 끝난 뒤, 이 Job 들의 **이름·성공 수·실패 수**를 열 이름 `JOB`, `DONE`, `FAILED` 로 표시한 표를 `/tmp/jobs.txt` 에 저장하세요. 값이 없는 칸은 도구가 채우는 대로 둡니다.',
     '열 이름과 필드를 직접 정하는 출력 형식이 있습니다. 성공 수·실패 수는 Job 의 status 아래에 있고, 끝나기 전에 저장하면 비어 있습니다. 끝날 때까지 기다리는 명령도 있습니다.',
     "kubectl wait --for=condition=complete job/rep-1 job/rep-2 -n $NS --timeout=120s\nkubectl wait --for=condition=failed job/rep-bad -n $NS --timeout=120s\n" + JT + " > /tmp/jobs.txt\ncat /tmp/jobs.txt\n\n# 한 번도 없는 값은 0 이 아니라 <none> 으로 나온다(필드 자체가 없기 때문). 스크립트로 읽을 때 빈 칸 처리에 주의",
     S6, [chk('열 이름이 JOB DONE FAILED 다', '[ "$(head -1 /tmp/jobs.txt | tr -s " ")" = "JOB DONE FAILED" ]'),
          chk('Job 이 모두 끝난 뒤의 값이다', 'x=$(' + JT + ' | tr -s " "); echo "$x" | grep -qx "rep-2 3 <none>" && echo "$x" | grep -qx "rep-bad <none> 1"'),
          chk('lab=rep 인 Job 만 담겼다', '[ "$(' + JT + ' | awk \'{$1=$1}1\')" = "$(awk \'{$1=$1}1\' /tmp/jobs.txt)" ] && ! grep -q other-job /tmp/jobs.txt')])

b.nt('돌고 있는 Job 의 병렬 수 올리기',
     'Job `crunch` 는 총 6번 성공해야 끝나는데 한 번에 Pod 1개씩만 돕니다. 지금 이대로 두고, **한 번에 3개씩** 돌도록 병렬 수만 바꾸세요. (총 완료 횟수는 그대로 두고, Job 을 지우고 다시 만들지 말고 지금 도는 Job 을 고치세요.)',
     'Job 의 병렬 수는 만든 뒤에도 바꿀 수 있는 필드입니다. 한 줄 패치로 바꿔 보세요.',
     "kubectl get job crunch -n $NS\nkubectl patch job crunch -n $NS -p '{\"spec\":{\"parallelism\":3}}'\nsleep 3\nkubectl get pods -n $NS -l job-name=crunch\n\n# parallelism 은 바꿀 수 있지만 completions 는 보통 만든 뒤 바꿀 수 없고(Indexed Job 은 1.31 부터 예외), selector 도 불변이다. 병렬 수를 낮추면 이미 도는 Pod 는 끝까지 돈다",
     S7, [chk('병렬 수가 3 이고 완료 횟수는 6 이다', '[ "$(kubectl get job crunch -n $NS -o jsonpath=\'{.spec.parallelism}\' 2>/dev/null)" = 3 ] && [ "$(kubectl get job crunch -n $NS -o jsonpath=\'{.spec.completions}\')" = 6 ]'),
          chk('Job 을 새로 만들지 않고 고쳤다', '[ -s /tmp/.crunch-uid ] && [ "$(kubectl get job crunch -n $NS -o jsonpath=\'{.metadata.uid}\' 2>/dev/null)" = "$(cat /tmp/.crunch-uid)" ]'),
          chk('실제로 Pod 3개가 동시에 돈다', 'for i in 1 2 3 4 5 6 7 8; do [ "$(kubectl get job crunch -n $NS -o jsonpath=\'{.status.active}\' 2>/dev/null)" = 3 ] && exit 0; sleep 1; done; exit 1')])

b.choice('--prune 이 지우는 것은?',
         '폴더의 파일 하나를 지운 뒤 `kubectl apply -f 폴더 --prune -l app=shop` 을 실행했습니다. 이 명령이 지우는 것으로 맞는 것은?',
         '정리할 대상을 고를 때 무엇을 기준으로 삼는지 떠올려 보세요.',
         ['전에 apply 로 만들었고 app=shop 라벨이 있으며 이번 입력에 없는 것', 'app=shop 라벨이 붙은 모든 오브젝트(손으로 만든 것도 포함해서)', '폴더에 없는 이름의 오브젝트 전부(라벨과 상관없이 모두 지운다)', '삭제한 파일과 이름이 같은 오브젝트만(라벨과 상관없이 지운다)'], 0,
         '`--prune` 은 이전 apply 기록(last-applied)이 있고, `-l` 조건에 맞으며, 이번 입력에 없는 오브젝트만 지웁니다. 손으로 만든 오브젝트는 기록이 없어 남고, 라벨이 다르면 범위 밖입니다. 그래서 `-l` 이나 `--all` 중 하나를 반드시 줘야 하고, 지울 종류는 `--prune-allowlist` 로 좁힐 수 있습니다(권한이 네임스페이스 안뿐이면 이렇게 해야 오류 없이 끝납니다).')

b.fill('Job 표의 성공 수 칸', 'Job 마다 지금까지 성공한 Pod 수를 DONE 열로 보여 주는 명령을 완성하세요.', 'Job 의 status 아래에서 성공한 수를 뜻하는 필드를 찾아보세요.',
       'kubectl get jobs -o custom-columns=JOB:.metadata.name,DONE:{0}', ['.status.succeeded', '.spec.completions', '.status.completionTime', '.status.failed', '.status.active'], [0],
       '`.status.succeeded` 가 지금까지 성공한 Pod 수입니다. `.spec.completions` 는 목표 횟수, `.status.active` 는 지금 도는 Pod 수, `.status.completionTime` 은 끝난 시각, `.status.failed` 는 실패한 Pod 수입니다. 성공한 적이 없으면 이 필드가 없어 `<none>` 으로 나옵니다.')

b.order('폴더 정리 배포의 순서', '새로 만든 설정 폴더를 **처음으로** 클러스터에 올리고, 얼마 뒤 그중 ConfigMap 하나를 더 쓰지 않게 되어 클러스터에서도 지우려 합니다. 처음 올리는 일부터 정리 확인까지 순서대로 놓으세요.', '정리는 "이미 적용된 것"과 "이번 입력"을 견줘서 일어납니다. 견줄 두 가지가 각각 어떻게 만들어지는지 생각해 보세요.',
         ['kubectl apply -f 폴더 --prune -l 라벨 로 다시 적용한다', '폴더 전체를 apply 해 현재 상태를 클러스터에 올린다', '쓰지 않는 오브젝트의 파일을 폴더에서 삭제한다', 'kubectl get 으로 라벨 조건에 남은 오브젝트를 확인한다'], [1, 2, 0, 3],
         '먼저 폴더가 apply 로 적용돼 기록(last-applied)이 남아야 합니다. 그다음 파일을 지우고, 라벨로 범위를 좁힌 `--prune` 으로 다시 적용하면 입력에서 사라진 오브젝트만 지워집니다. 마지막으로 남은 것을 확인합니다.')

if __name__ == '__main__':
    preview(b)
