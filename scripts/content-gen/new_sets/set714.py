import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 714: 클러스터 운영·보안 — 개수·용량 쿼터가 막은 생성 읽고 풀기, PDB 가 막은 eviction, 서버 쪽 적용의 필드 소유권 충돌, managedFields 읽기, 평문 비밀 점검.
# 겹침 점검(세트 22/26/227/233/236/351/481/487/492/494/499/500/632/636/645/646/666/670/671/672/683/694/695/701/702 및 형제 세트 제목·퀴즈 대조):
#  1 Service 개수 쿼터(services=10)가 막은 생성: 351 은 CPU·메모리 쿼터에 걸린 Deployment·상한(LimitRange) 초과 Deployment·Used/Hard 읽기였다. 개수 쿼터 오류를 읽고 엔드포인트 없는 Service 를 가려 지워 자리를 내는 정리 작업은 새 실습.
#  2 쿼터가 걸린 자원 이름 읽기: 351 은 Used/Hard 값 읽기와 고치기, 295 는 순서형 퀴즈. ReplicaSet 상태에서 막힌 자원 이름만 읽어 내는 것은 읽기 전용 과제로 따로 둔다.
#  3 저장 용량 쿼터(requests.storage 5Gi): 남은 용량을 계산해 PVC 크기를 정하는 실습은 없음(351 은 CPU·메모리만).
#  4 PDB 가 막은 eviction     : 26 은 PDB 만들기, 178/301/79 는 선택형. 막힌 eviction 을 PDB 를 고쳐 풀고 eviction API 로 내보내는 실습은 없음.
#  5 SSA 필드 충돌            : 492 는 --field-manager 로 적용만. 충돌 오류를 읽고 --force-conflicts 로 소유권을 가져오는 것은 새 실습.
#  6 managedFields 읽기       : 694/695 는 managedFields 로 채점만 함(학습자가 읽는 과제 아님). 필드 소유 관리자를 찾는 점검은 새 실습.
#  7 평문 비밀 점검           : 12/645 는 Secret 만들기·base64. 여러 Deployment 의 env 에서 평문 비밀 값을 찾아내는 점검은 새 실습.
# 퀴즈: PDB 와 직접 delete(178 은 허용 개수 계산), --force-conflicts(492 에 선택형 없음), SSA 충돌 처리 순서(295 는 quota 순서)는 겹치지 않음.
# 샌드박스: 학습자는 edit 역할(ResourceQuota·LimitRange 생성 불가)이지만 etude-quota·etude-limits 가 이미 있어 읽을 수 있다. 이미지는 nginx 만 쓴다(종료가 빨라 grace 문제가 없다).
# 쿼터(pods 12, requests.cpu 2, requests.memory 2Gi, services 10, pvc 4, requests.storage 5Gi)를 위해 매 과제 setup 이 앞 워크로드·Service·PVC 를 치우고 Pod 가 사라질 때까지 기다린다.

K = 'kubectl -n "$NS"'
CLEAN = ("rm -rf /tmp/*.txt /tmp/*.yaml /tmp/*.json /tmp/.web.uid; "
         + K + " delete deploy,pdb,svc,pvc --all --ignore-not-found --wait=false >/dev/null 2>&1; "
         + K + " delete secret db-cred --ignore-not-found >/dev/null 2>&1; "
         "for i in $(seq 1 60); do " + K + " delete pod --all --grace-period=1 --wait=false >/dev/null 2>&1; "
         "[ -z \"$(" + K + " get pod -o name 2>/dev/null)\" ] && break; sleep 1; done; sleep 2")

# 1: Service 10개 한도. 열 개 중 엔드포인트가 없는(없는 라벨을 고르는) Service 가 두 개 섞여 있고 위치는 실행 시각으로 정해진다.
SVCSETUP = """cat > /tmp/new-svc.yaml <<'EOF'
apiVersion: v1
kind: Service
metadata:
  name: checkout
spec:
  selector: {app: front}
  ports:
  - port: 80
EOF
kubectl create deployment front --image=nginx -n "$NS" >/dev/null 2>&1
kubectl rollout status deploy/front -n "$NS" --timeout=60s >/dev/null 2>&1
n=$(date +%s); a=$((n % 10)); b=$(((n + 3) % 10))
for i in 0 1 2 3 4 5 6 7 8 9; do
  sel=front; if [ $i -eq $a ] || [ $i -eq $b ]; then sel=gone; fi
  printf 'apiVersion: v1\\nkind: Service\\nmetadata:\\n  name: svc-%s\\nspec:\\n  selector: {app: %s}\\n  ports:\\n  - port: 80\\n' "$i" "$sel" | kubectl apply -n "$NS" -f - >/dev/null 2>&1
done
true"""
S1 = CLEAN + "\n" + SVCSETUP
SELS = K + " get svc -o jsonpath='{range .items[*]}{.spec.selector.app}{\"\\n\"}{end}'"


# 쿼터: 짝수 초는 CPU, 홀수 초는 메모리가 걸리는 버전(4개 중 4번째가 막힌다). Recreate 라 고쳐 적용하면 바로 교체된다.
BATCH = """n=$(date +%s)
if [ $((n % 2)) -eq 0 ]; then RES='requests: {cpu: 600m, memory: 64Mi}
          limits: {cpu: 600m, memory: 128Mi}'; else RES='requests: {cpu: 100m, memory: 600Mi}
          limits: {cpu: 200m, memory: 600Mi}'; fi
cat > /tmp/batch.yaml <<EOF
apiVersion: apps/v1
kind: Deployment
metadata:
  name: batch
spec:
  replicas: 4
  strategy:
    type: Recreate
  selector:
    matchLabels: {app: batch}
  template:
    metadata:
      labels: {app: batch}
    spec:
      containers:
      - name: worker
        image: nginx
        resources:
          $RES
EOF
kubectl apply -n "$NS" -f /tmp/batch.yaml >/dev/null 2>&1
for i in $(seq 1 40); do kubectl get rs -n "$NS" -o jsonpath='{.items[*].status.conditions[*].message}' 2>/dev/null | grep -q 'exceeded quota' && kubectl get events -n "$NS" --field-selector reason=FailedCreate -o name 2>/dev/null | grep -q . && break; sleep 1; done
true"""
S2 = CLEAN + "\n" + BATCH
# 막힌 자원 = RS 의 ReplicaFailure 메시지 끝의 "limited: 자원=값"
BLOCKED = (K + " get rs -o jsonpath='{.items[*].status.conditions[*].message}' | sed -n 's/.*limited: \\([^=]*\\)=.*/\\1/p' | head -n 1")

PVCSETUP = """n=$(date +%s); used=$((n % 3 + 1))
cat > /tmp/pvc.yaml <<'EOF'
apiVersion: v1
kind: PersistentVolumeClaim
metadata:
  name: reports
spec:
  accessModes: [ReadWriteOnce]
  resources:
    requests:
      storage: 5Gi
EOF
printf 'apiVersion: v1\\nkind: PersistentVolumeClaim\\nmetadata:\\n  name: data1\\nspec:\\n  accessModes: [ReadWriteOnce]\\n  resources:\\n    requests:\\n      storage: %sGi\\n' "$used" | kubectl apply -n "$NS" -f - >/dev/null 2>&1
for i in $(seq 1 20); do [ "$(kubectl get quota etude-quota -n "$NS" -o jsonpath='{.status.used.requests\\.storage}' 2>/dev/null)" = "${used}Gi" ] && break; sleep 1; done
true"""
S3 = CLEAN + "\n" + PVCSETUP

PDBSETUP = """cat > /tmp/api.yaml <<'EOF'
apiVersion: apps/v1
kind: Deployment
metadata:
  name: api
spec:
  replicas: 2
  selector:
    matchLabels: {app: api}
  template:
    metadata:
      labels: {app: api}
    spec:
      containers:
      - name: api
        image: nginx
EOF
cat > /tmp/api-pdb.yaml <<'EOF'
apiVersion: policy/v1
kind: PodDisruptionBudget
metadata:
  name: api-pdb
spec:
  minAvailable: 2
  selector:
    matchLabels: {app: api}
EOF
kubectl apply -n "$NS" -f /tmp/api.yaml >/dev/null 2>&1
kubectl rollout status deploy/api -n "$NS" --timeout=90s >/dev/null 2>&1
kubectl apply -n "$NS" -f /tmp/api-pdb.yaml >/dev/null 2>&1
for i in $(seq 1 30); do [ "$(kubectl get pdb api-pdb -n "$NS" -o jsonpath='{.status.expectedPods}' 2>/dev/null)" = 2 ] && break; sleep 1; done
P=$(kubectl get pod -n "$NS" -l app=api -o jsonpath='{.items[0].metadata.name}')
printf '{"apiVersion":"policy/v1","kind":"Eviction","metadata":{"name":"%s","namespace":"%s"}}\\n' "$P" "$NS" > /tmp/evict.json
true"""
S4 = CLEAN + "\n" + PDBSETUP
EVPOD = "grep -o '\"name\":\"[^\"]*\"' /tmp/evict.json | head -n 1 | cut -d'\"' -f4"

# SSA: release-bot 이 replicas 2 로 먼저 관리하고 있다
SSASETUP = """cat > /tmp/web-bot.yaml <<'EOF'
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
      containers:
      - name: web
        image: nginx
EOF
sed 's/replicas: 2/replicas: 5/' /tmp/web-bot.yaml > /tmp/web.yaml
kubectl apply -n "$NS" --server-side --field-manager=release-bot -f /tmp/web-bot.yaml >/dev/null 2>&1
rm -f /tmp/web-bot.yaml
kubectl get deploy web -n "$NS" -o jsonpath='{.metadata.uid}' > /tmp/.web.uid
true"""
S5 = CLEAN + "\n" + SSASETUP
MGR = lambda deploy, field: (K + f" get deploy {deploy} --show-managed-fields -o jsonpath='{{range .metadata.managedFields[*]}}{{.manager}}{{\" \"}}{{.operation}}{{\" \"}}{{.fieldsV1}}{{\"\\n\"}}{{end}}' | grep '\"f:{field}\":'")

# managedFields: image 를 가져간 도구가 세 가지 중 하나로 바뀐다
OWNSETUP = """cat > /tmp/shop-bot.yaml <<'EOF'
apiVersion: apps/v1
kind: Deployment
metadata:
  name: shop
spec:
  replicas: 3
  selector:
    matchLabels: {app: shop}
  template:
    metadata:
      labels: {app: shop}
    spec:
      containers:
      - name: web
        image: nginx
EOF
kubectl apply -n "$NS" --server-side --field-manager=release-bot -f /tmp/shop-bot.yaml >/dev/null 2>&1
n=$(date +%s)
case $((n % 3)) in
  0) kubectl set image deploy/shop web=nginx:alpine -n "$NS" >/dev/null 2>&1 ;;
  1) kubectl patch deploy shop -n "$NS" -p '{"spec":{"template":{"spec":{"containers":[{"name":"web","image":"nginx:alpine"}]}}}}' >/dev/null 2>&1 ;;
  2) sed 's/replicas: 3/replicas: 3/; s#image: nginx#image: nginx:alpine#' /tmp/shop-bot.yaml > /tmp/shop-canary.yaml
     kubectl apply -n "$NS" --server-side --force-conflicts --field-manager=canary-bot -f /tmp/shop-canary.yaml >/dev/null 2>&1 ;;
esac
kubectl scale deploy/shop --replicas=2 -n "$NS" >/dev/null 2>&1
kubectl label deploy/shop team=storefront -n "$NS" >/dev/null 2>&1
rm -f /tmp/shop-bot.yaml /tmp/shop-canary.yaml
true"""
S6 = CLEAN + "\n" + OWNSETUP
OWNER = MGR('shop', 'image') + " | awk '{print $1}'"

# 평문 비밀 점검: 네 Deployment 중 어느 것이 평문인지는 실행 시각으로 정해진다(1~14, 전부 평문·전부 안전은 없음)
LEAKSETUP = """kubectl create secret generic db-cred -n "$NS" --from-literal=password=placeholder >/dev/null 2>&1
n=$(( $(date +%s) % 14 + 1 ))
mk() {
  if [ $(( n / $3 % 2 )) -eq 1 ]; then E="- name: $2
          value: \\"s3cr3t-$1\\""; else E="- name: $2
          valueFrom:
            secretKeyRef: {name: db-cred, key: password}"; fi
  cat <<EOF | kubectl apply -n "$NS" -f - >/dev/null 2>&1
apiVersion: apps/v1
kind: Deployment
metadata:
  name: $1
spec:
  replicas: 1
  selector:
    matchLabels: {app: $1}
  template:
    metadata:
      labels: {app: $1}
    spec:
      containers:
      - name: main
        image: nginx
        env:
        - name: $4
          value: "$5"
        $E
EOF
}
mk billing DB_PASSWORD 1 LOG_LEVEL info
mk mailer SMTP_TOKEN 2 MAIL_FROM alert@example.com
mk cms CLIENT_SECRET 4 CACHE_TTL 300
mk search API_TOKEN 8 SEARCH_PORT 9200
true"""
S7 = CLEAN + "\n" + LEAKSETUP
LEAKY = (K + " get deploy -o jsonpath='{range .items[*]}{.metadata.name}{\"\\t\"}{range .spec.template.spec.containers[*].env[*]}{.name}={.value};{end}{\"\\n\"}{end}' "
         "| awk -F'\\t' '$2 ~ /(PASSWORD|TOKEN|SECRET)=[^;]+;/ {print $1}' | sort")

b = SetBuilder(714, '클러스터 운영·보안 점검: 쿼터에 막힌 생성 읽고 풀기, PDB 가 막은 eviction, 필드 소유권 충돌, 평문 비밀 찾기',
               '배포가 "안 된다"고 할 때 운영자가 보는 곳을 직접 짚어 봅니다. 네임스페이스 쿼터(Service 개수, 저장 용량, CPU·메모리)에 걸린 생성을 읽고 풀기, PodDisruptionBudget 이 막은 eviction 풀기, 서버 쪽 적용(server-side apply)에서 필드 소유권이 부딪힐 때와 managedFields 로 누가 바꿨는지 찾기, 여러 Deployment 의 환경 변수에서 평문으로 적힌 비밀 값을 찾아내는 점검을 해 봅니다.',
               'k8s', 'k8s', 29, 90, '🛡️',
               [{"title": "LimitRange", "url": "https://kubernetes.io/docs/concepts/policy/limit-range/"}, {"title": "리소스 쿼터", "url": "https://kubernetes.io/docs/concepts/policy/resource-quotas/"}, {"title": "중단 예산(PDB)", "url": "https://kubernetes.io/docs/tasks/run-application/configure-pdb/"}, {"title": "API 시작 축출(eviction)", "url": "https://kubernetes.io/docs/concepts/scheduling-eviction/api-eviction/"}, {"title": "서버 쪽 적용(server-side apply)", "url": "https://kubernetes.io/docs/reference/using-api/server-side-apply/"}], 714)

# 1
b.nt('Service 를 더 만들 수 없을 때',
     '새 Service `checkout`(`/tmp/new-svc.yaml`, Pod `front` 를 고릅니다)을 `kubectl apply` 로 만들려는데 거부됩니다. 이 네임스페이스에는 Service 개수 한도가 있습니다.\n\n지금 있는 Service 중에는 **고르는 Pod 가 하나도 없어 아무 데도 연결되지 않은 것**이 섞여 있습니다. 그런 것만 정리해 자리를 만들고 `checkout` 을 만드세요. 쓰고 있는 Service 는 하나도 지우면 안 됩니다.',
     '거부 메시지에서 한도와 지금 사용량을 읽으세요. Service 마다 실제로 연결된 Pod 주소가 있는지는 엔드포인트 목록에서 볼 수 있습니다.',
     "kubectl apply -f /tmp/new-svc.yaml          # exceeded quota: ... services=10\nkubectl get endpoints                       # ENDPOINTS 가 <none> 인 Service 가 연결 안 된 것\nkubectl get svc -o jsonpath='{range .items[*]}{.metadata.name}{\"=\"}{.spec.selector.app}{\"\\n\"}{end}'   # 고르는 라벨(app)이 front 가 아닌 것이 비어 있는 Service\nkubectl delete svc $(kubectl get endpoints | awk '$2==\"<none>\" {print $1}' | head -n 1)   # 비어 있는 것 하나\nkubectl apply -f /tmp/new-svc.yaml\n\n# 개수 쿼터(services=10)는 CPU·메모리와 달리 객체 수를 센다. 하나를 지우면 바로 한 칸이 난다",
     S1, [chk('checkout 이 만들어졌다', K + ' get svc checkout -o name >/dev/null 2>&1'),
          chk('쓰던 Service 는 모두 남아 있다', '[ "$(' + SELS + ' | grep -cx front)" = 9 ]'),
          chk('연결 안 된 Service 를 정리했다', '[ "$(' + SELS + ' | grep -cx gone)" -le 1 ]')])
# 2
b.nt('4개 중 3개만 뜨는 Deployment: 무엇이 한도에 걸렸나',
     'Deployment `batch`(`/tmp/batch.yaml`)는 replicas 가 4 인데 Pod 는 3개만 떠 있습니다. 나머지 하나가 만들어지지 못한 까닭은 **네임스페이스 쿼터** 때문입니다.\n\n쿼터가 어떤 **자원**에서 걸렸는지, 쿼터에 적힌 항목 이름을 **그대로**(점으로 이어진 전체 이름) `/tmp/blocked.txt` 에 저장하세요.',
     'Pod 를 만드는 것은 ReplicaSet 입니다. 거기서 Pod 생성이 거부될 때의 사유가 이벤트와 상태에 남습니다.',
     "kubectl get deploy batch\nkubectl describe rs | tail\nkubectl get rs -o jsonpath='{.items[*].status.conditions[*].message}' | sed -n 's/.*limited: \\([^=]*\\)=.*/\\1/p' | head -n 1 > /tmp/blocked.txt\ncat /tmp/blocked.txt\n\n# 메시지 끝의 'limited: requests.cpu=2' 가 한도에 걸린 자원이다(쿼터 한도 값). 실행마다 cpu 일 수도 memory 일 수도 있다",
     S2, [chk('자원 이름을 저장했다', '[ -s /tmp/blocked.txt ]'),
          chk('쿼터에서 실제로 걸린 자원과 같다', 'b=$(' + BLOCKED + '); [ -n "$b" ] && [ "$(tr -d "[:space:]" < /tmp/blocked.txt)" = "$b" ]')])
# 3
b.nt('남은 저장 용량만큼 PVC 만들기',
     '이 네임스페이스에는 저장 용량 쿼터(`requests.storage`)가 있고, 이미 PVC `data1` 이 일부를 쓰고 있습니다. `/tmp/pvc.yaml` 의 PVC `reports` 는 5Gi 를 요청해 거부됩니다.\n\n`data1` 은 그대로 두고, `reports` 를 **쿼터가 허용하는 가장 큰 크기**로 고쳐 만드세요. (Gi 단위 정수로 맞습니다. 채점은 쿼터를 정확히 꽉 채웠는지 봅니다)',
     '쿼터 객체의 Hard 와 Used 에서 저장 용량 항목을 읽어 남은 양을 계산하세요.',
     "kubectl apply -f /tmp/pvc.yaml            # exceeded quota: ... requests.storage\nkubectl describe quota                    # requests.storage Used / Hard\nu=$(kubectl get quota etude-quota -o jsonpath='{.status.used.requests\\.storage}'); u=${u%Gi}   # 지금 쓰는 양 (실행마다 다르다)\nsed -i \"s/storage: 5Gi/storage: $((5-u))Gi/\" /tmp/pvc.yaml   # 남은 양 = 5Gi - 쓰는 양\nkubectl apply -f /tmp/pvc.yaml\n\n# 이미 만든 PVC 의 크기는 쿼터 Used 에 잡혀 있다. Hard - Used 가 새 PVC 가 쓸 수 있는 최대치다",
     S3, [chk('reports 가 만들어졌다', K + ' get pvc reports -o name >/dev/null 2>&1'),
          chk('data1 은 그대로 있다', K + ' get pvc data1 -o name >/dev/null 2>&1'),
          chk('저장 용량 쿼터가 정확히 가득 찼다', '[ -n "$(' + K + ' get quota etude-quota -o jsonpath=\'{.status.hard.requests\\.storage}\')" ] && [ "$(' + K + ' get quota etude-quota -o jsonpath=\'{.status.used.requests\\.storage}\')" = "$(' + K + ' get quota etude-quota -o jsonpath=\'{.status.hard.requests\\.storage}\')" ]')])
# 4
b.nt('PDB 가 막은 eviction 풀고 Pod 내보내기',
     'Deployment `api`(replicas 2)에는 PodDisruptionBudget `api-pdb` 가 걸려 있습니다. 노드 점검을 하려면 Pod 하나를 **eviction 요청**으로 내보내야 하는데, `/tmp/evict.json` 의 요청이 거부됩니다. (`kubectl delete pod` 로 지우지 마세요. 점검 도구가 하는 방식대로 내보내야 합니다)\n\nPDB 가 왜 막는지 읽고, **PDB 는 남겨 둔 채** 한 번에 하나는 내려도 되게 고친 다음 그 Pod 를 eviction 으로 내보내세요. `api` 는 계속 Pod 2개를 유지해야 합니다.',
     'PDB 의 상태 표에서 지금 허용되는 중단 수와 그 이유를 읽으세요. eviction 은 Pod 의 하위 리소스(`eviction`)에 요청 파일을 보내는 방식이라, `kubectl create` 가 API 경로를 직접 받는 옵션(`--raw`)과 파일(`-f`)을 함께 쓰는 방법을 찾아보세요.',
     "kubectl get pdb api-pdb\nkubectl create --raw /api/v1/namespaces/$NS/pods/$(grep -o '\"name\":\"[^\"]*\"' /tmp/evict.json | head -n 1 | cut -d'\"' -f4)/eviction -f /tmp/evict.json   # 거부됨\nsed -i 's/minAvailable: 2/minAvailable: 1/' /tmp/api-pdb.yaml\nkubectl apply -f /tmp/api-pdb.yaml\nsleep 3; kubectl get pdb api-pdb     # ALLOWED DISRUPTIONS 1\nkubectl create --raw /api/v1/namespaces/$NS/pods/$(grep -o '\"name\":\"[^\"]*\"' /tmp/evict.json | head -n 1 | cut -d'\"' -f4)/eviction -f /tmp/evict.json\n\n# minAvailable 이 replicas 와 같으면 허용 중단이 0 이라 eviction 이 429 로 거부된다. 직접 delete 는 PDB 를 보지 않는다",
     S4, [chk('내보내려던 Pod 가 사라졌거나 종료 중이다', 'p=$(' + EVPOD + '); [ -n "$p" ] && { ' + K + ' get pod "$p" -o name >/dev/null 2>&1 && [ -n "$(' + K + ' get pod "$p" -o jsonpath=\'{.metadata.deletionTimestamp}\')" ] || ! ' + K + ' get pod "$p" -o name >/dev/null 2>&1; }'),
          chk('PDB 가 남아 있고 Pod 를 선택한다', '[ "$(' + K + ' get pdb -o jsonpath=\'{.items[*].status.expectedPods}\' | tr " " "\\n" | sort -n | tail -n 1)" -ge 2 ] 2>/dev/null'),
          chk('PDB 가 더는 중단을 전부 막지 않는다', K + ' get pdb -o jsonpath=\'{range .items[*]}{.status.desiredHealthy} {.status.expectedPods}{"\\n"}{end}\' | awk \'NF==2 && $1<$2 {ok=1} END{exit !ok}\''),
          chk('api 는 Pod 2개 이상을 유지한다', '[ "$(' + K + ' get deploy api -o jsonpath=\'{.spec.replicas}\')" -ge 2 ] 2>/dev/null')])
# 5
b.nt('서버 쪽 적용이 충돌할 때',
     '릴리스 봇(`release-bot`)이 Deployment `web` 을 서버 쪽 적용(server-side apply)으로 만들었고 replicas 는 2 입니다. 운영팀 매니페스트 `/tmp/web.yaml` 은 replicas 5 입니다.\n\n`/tmp/web.yaml` 을 필드 관리자 이름 `ops-team` 으로 서버 쪽 적용해 **replicas 를 5 로 만들고, 그 필드의 관리자도 `ops-team` 이 되게** 하세요. (`kubectl scale` 로 숫자만 바꾸는 것은 안 됩니다)',
     '처음 적용하면 오류가 날 수 있습니다. 오류는 어느 필드를 누가 갖고 있는지 알려 주니, 읽고 어떻게 풀지 판단하세요.',
     "kubectl apply --server-side --field-manager=ops-team -f /tmp/web.yaml     # conflict with \"release-bot\": .spec.replicas\nkubectl apply --server-side --field-manager=ops-team --force-conflicts -f /tmp/web.yaml\nkubectl get deploy web --show-managed-fields -o yaml | grep -B1 -A3 manager\n\n# 충돌은 다른 관리자가 가진 필드를 다른 값으로 적용할 때 난다. 가져오기로 정했으면 force 로 소유권을 옮긴다",
     S5, [chk('replicas 가 5 다', '[ "$(' + K + ' get deploy web -o jsonpath=\'{.spec.replicas}\')" = 5 ]'),
          chk('같은 Deployment 에 적용했다(지우고 다시 만들지 않았다)', '[ -s /tmp/.web.uid ] && [ "$(' + K + ' get deploy web -o jsonpath=\'{.metadata.uid}\')" = "$(cat /tmp/.web.uid)" ]'),
          chk('replicas 의 관리자가 ops-team 의 서버 쪽 적용이다', MGR('web', 'replicas') + ' | grep -q "^ops-team Apply"'),
          chk('이전 관리자는 replicas 를 더 갖지 않는다', '! ' + MGR('web', 'replicas') + ' | grep -q "^release-bot"')])
# 6
b.nt('누가 이미지를 바꿨나: managedFields 읽기',
     'Deployment `shop` 의 이미지가 어느 날 바뀌었는데 아무도 기억하지 못합니다. 쿠버네티스는 각 필드를 마지막으로 쓴 **관리자(manager)** 를 기록해 둡니다.\n\n컨테이너 `image` 필드를 지금 소유한 관리자의 이름을 `/tmp/owner.txt` 에 저장하세요. (이름 하나만. 레이블이나 replicas 를 바꾼 다른 도구가 섞여 있습니다)',
     '객체를 볼 때 관리 기록 필드까지 함께 내라는 옵션이 있습니다. 관리자마다 자기가 쓴 필드 목록이 따라옵니다.',
     "kubectl get deploy shop --show-managed-fields -o yaml | grep -A8 manager\nkubectl get deploy shop --show-managed-fields -o jsonpath='{range .metadata.managedFields[*]}{.manager}{\" \"}{.operation}{\" \"}{.fieldsV1}{\"\\n\"}{end}' | grep '\"f:image\":' | awk '{print $1}' > /tmp/owner.txt\ncat /tmp/owner.txt\n\n# 이름이 kubectl-set·kubectl-patch 이면 명령줄로, 그 밖의 이름이면 그 이름으로 서버 쪽 적용한 도구가 바꾼 것이다",
     S6, [chk('이름을 저장했다', '[ -s /tmp/owner.txt ]'),
          chk('image 필드의 소유 관리자와 같다', 'o=$(' + OWNER + '); [ -n "$o" ] && [ "$(tr -d "[:space:]" < /tmp/owner.txt)" = "$o" ]')])
# 7
b.nt('평문으로 적힌 비밀 값 찾기',
     '보안 점검입니다. 이 네임스페이스의 Deployment 4개(`billing`, `mailer`, `cms`, `search`) 중에는 **비밀번호·토큰·시크릿 이름의 환경 변수에 값을 평문(`value`)으로 직접 적어 둔** 것이 있고, Secret 을 참조(`valueFrom`)하는 안전한 것도 있습니다.\n\n평문으로 적어 둔 Deployment 의 이름을 `/tmp/leaky.txt` 에 한 줄에 하나씩 저장하세요. 이번에는 **고치지 말고 찾기만** 합니다.',
     '환경 변수 이름과 값을 Deployment 별로 한 줄에 펼쳐 보는 출력 형식을 써서 거르면 네 개를 눈으로 훑는 것보다 정확합니다.',
     "kubectl get deploy -o yaml | grep -B2 -A3 'name: .*\\(PASSWORD\\|TOKEN\\|SECRET\\)'\nkubectl get deploy -o jsonpath='{range .items[*]}{.metadata.name}{\"\\t\"}{range .spec.template.spec.containers[*].env[*]}{.name}={.value};{end}{\"\\n\"}{end}' | awk -F'\\t' '$2 ~ /(PASSWORD|TOKEN|SECRET)=[^;]+;/ {print $1}' | sort > /tmp/leaky.txt\ncat /tmp/leaky.txt\n\n# valueFrom.secretKeyRef 는 .value 가 비어 있다. LOG_LEVEL 같은 평범한 설정은 평문이어도 비밀이 아니다",
     S7, [chk('목록 파일이 있다', '[ -s /tmp/leaky.txt ]'),
          chk('평문 비밀이 든 Deployment 와 정확히 같다', 'want=$(' + LEAKY + '); [ -n "$want" ] && [ "$(sed "/^[[:space:]]*$/d" /tmp/leaky.txt | sort -u)" = "$want" ]')])
# 8
b.choice('PDB 가 지켜 주는 것', 'Pod 3개짜리 Deployment 에 `minAvailable: 3` 인 PDB 가 있습니다. 같은 Pod 를 `kubectl delete pod` 로 직접 지우면 어떻게 될까요?', '"자발적 중단"이라는 말이 어떤 요청들을 가리키는지 떠올려 보세요.',
         ['PDB 와 상관없이 지워진다. PDB 는 eviction 요청(drain 등)에만 적용된다', '허용 중단이 0 이라서 429 오류로 거부된다', 'PDB 가 있으면 delete 는 모두 막혀서 PDB 를 지우기 전에는 Pod 를 못 지운다', '롤링 업데이트 중일 때만 PDB 가 적용되고 그 밖에는 지워진다'], 0,
         'PDB 는 drain·eviction API 처럼 **eviction 요청**을 받는 쪽에서 허용 개수를 지킵니다. `kubectl delete pod` 는 그 경로를 거치지 않아 막지 않고, 노드가 고장 나서 Pod 가 사라지는 것도 PDB 가 막을 수 없습니다. 그래서 점검 작업은 delete 대신 eviction 으로 해야 PDB 가 지켜집니다.')
# 9
b.fill('소유권을 가져오는 옵션', '서버 쪽 적용이 다른 관리자와 충돌해 실패했습니다. 충돌한 필드의 소유권까지 내가 가져가며 적용하려면 빈칸에 어떤 옵션을 넣을까요?', '충돌 오류 메시지가 해결 방법으로 제안하는 옵션입니다.',
       'kubectl apply --server-side --field-manager=ops-team {0} -f web.yaml', ['--force-conflicts', '--force', '--overwrite', '--prune', '--dry-run=server'], [0],
       '`--force-conflicts` 는 서버 쪽 적용에서 다른 관리자가 가진 필드를 덮어쓰며 소유권을 가져옵니다. `--force` 는 삭제 후 재생성을 하는 옵션이라 충돌과 무관하고, `--prune` 은 파일에 없는 리소스를 지우며, `--dry-run=server` 는 실제로 적용하지 않습니다. `kubectl apply` 에도 `--overwrite` 가 있지만 클라이언트 쪽 3-way 병합에서 변경 충돌을 덮어쓰는 옵션이라 서버 쪽 적용의 필드 충돌은 풀지 못합니다.')
# 10
b.order('서버 쪽 적용 충돌을 신중하게 마무리하는 순서', '서버 쪽 적용이 필드 충돌로 실패했습니다. 남의 필드를 함부로 덮어쓰지 않도록, 충돌을 풀고 결과까지 확인하는 순서로 놓으세요.', '덮어쓰기 전에 누구의 어떤 필드인지부터 알아야 합니다.',
         ['--force-conflicts 를 붙여 다시 적용한다', 'apply --server-side 로 적용해 충돌 메시지를 받는다', 'managedFields 로 필드 소유자가 바뀐 것을 확인한다', '그 필드를 내가 바꿔도 되는지 현재 관리자와 확인한다', '메시지가 알려 준 필드와 현재 소유 관리자를 읽는다'], [1, 4, 3, 0, 2],
         '충돌 메시지에서 필드와 소유 관리자를 읽고, 그 필드를 가져가도 되는지 상대와 정한 뒤에야 `--force-conflicts` 로 적용합니다. 마지막에 managedFields 로 소유자가 바뀌었는지 확인하면 이후 누가 바꿨는지 추적할 수 있습니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    3: EX + '''# exceeded quota 오류가 난다
kubectl apply -f /tmp/pvc.yaml

# requests.storage 의 Used 와 Hard 를 본다. Used 2Gi, Hard 5Gi 면 3Gi 가 남았다
kubectl describe quota

sed -i 's/storage: 5Gi/storage: 3Gi/' /tmp/pvc.yaml
kubectl apply -f /tmp/pvc.yaml
kubectl describe quota

# 이미 만든 PVC 의 크기는 쿼터 Used 에 잡혀 있다. Hard - Used 가 새 PVC 가 쓸 수 있는 최대치다''',
    7: EX + '''# Deployment 마다 이름이 비밀 같은 환경 변수를 본다. Secret 을 참조하면 값 자리에 <set to the key ... in secret ...> 이 나오고, 평문이면 값이 그대로 보인다
kubectl describe deploy | grep -E '^Name:|PASSWORD|TOKEN|SECRET'

# 값이 그대로 보이는 Deployment 의 이름을 적는다
printf '%s\\n' billing cms > /tmp/leaky.txt
cat /tmp/leaky.txt

# valueFrom.secretKeyRef 로 읽는 값은 Deployment 에 남지 않는다. LOG_LEVEL 같은 평범한 설정은 평문이어도 비밀이 아니다''',
})

if __name__ == '__main__':
    preview(b)
