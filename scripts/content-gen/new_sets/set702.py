import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 702: 자원·kubectl 도구·Job·Service 심화 3 (단원 62). 앞 세트: 170/299(자원), 174/300(편집·조회), 178/301(Job), 182/302(로그), 186/303(Service), 653·671(같은 단원 손연습 1·2).
# 비교한 기존 k8s 터미널 세트: 493(Job Indexed 번호 받기·backoffLimit)·671(backoffLimitPerIndex)·653(StatefulSet Service·prune·parallelism patch), 497(StatefulSet subdomain·SERVICE_HOST),
#   500(jsonpath range·go-template 한 번), 336/300(라벨 붙이기·-L), 492(apply·--cascade·field-selector), 666(prune apply·adopt), 671(view-last-applied·dry-run=server),
#   348/227/23(Service 셀렉터 불일치 고치기), 496(generateName — 이번에 빼 버림), 644~700번대 형제 세트 제목 확인(654·666·667·670·672·682·683·694·695).
# 새 점(DB 와 set6xx 의 solution/title 검색 결과 0건 확인):
#   ① Indexed Job 의 Pod 가 `<job>-<번호>.<서비스>` 이름으로 서로를 찾기(completionMode + subdomain; 493 은 번호 받기뿐, 497 은 StatefulSet)
#   ② Job successPolicy: 필요한 칸(succeededIndexes)만 성공하면 느린 칸을 기다리지 않고 SuccessCriteriaMet (v1.33+ GA; 671 은 칸별 재시도)
#   ③ 키에 점이 든 라벨(app.kubernetes.io/version)의 값을 jsonpath 이스케이프로 뽑기(500 은 단순 필드 경로, 336 은 -L 로 보기만)
#   ④ kubectl set image·label·set env 를 --local 로 파이프 연결해 클러스터에 닿지 않고 파일만 고치기(set/label 은 보통 클러스터 오브젝트를 바꾼다)
#   ⑤ 폴더 트리 apply -R 과 delete -R -f -l (파일에 적힌 것 중 라벨이 맞는 것만 지움; 파일에 없는 같은 라벨 오브젝트는 남음)
#   ⑥ create 로 만든 오브젝트에 처음 apply: 마지막 적용 기록이 없어 파일에서 빠진 환경 변수가 남는다(666 은 prune, 671 은 기록 읽기)
#   ⑦ Service selector 에서 버전 라벨을 빼 두 Deployment 의 Pod 를 한 Service 뒤에 묶기(카나리 비율은 Pod 수; 227/348 은 라벨 불일치 고치기)
# 이미지 받기는 기다리지 않는다(Pod 가 필요한 체크는 상태만 보고, 해결 명령에서 rollout status/wait 으로 기다린다). 실습은 $NS 네임스페이스.

DOCS = [{"title": "Job (Indexed·Pod 간 통신)", "url": "https://kubernetes.io/docs/concepts/workloads/controllers/job/"},
        {"title": "Job successPolicy", "url": "https://kubernetes.io/docs/concepts/workloads/controllers/job/#success-policy"},
        {"title": "JSONPath 지원", "url": "https://kubernetes.io/docs/reference/kubectl/jsonpath/"},
        {"title": "kubectl set image", "url": "https://kubernetes.io/docs/reference/kubectl/generated/kubectl_set/kubectl_set_image/"},
        {"title": "선언형 오브젝트 관리 (apply)", "url": "https://kubernetes.io/docs/tasks/manage-kubernetes-objects/declarative-config/"},
        {"title": "Service", "url": "https://kubernetes.io/docs/concepts/services-networking/service/"}]

b = SetBuilder(702, 'Job 칸끼리 이름으로 부르기·성공 기준, 점이 든 라벨 읽기, --local 로 파일만 고치기, 폴더째 적용, create 로 만든 것의 apply, Service 로 두 버전 묶기',
               '같은 단원의 앞 손연습과 겹치지 않는 새 도구를 써 봅니다. Indexed Job 의 Pod 끼리 이름으로 서로 찾기, 일부 칸만 성공하면 Job 을 성공으로 치는 successPolicy, 키에 점이 든 라벨 값을 jsonpath 로 뽑기, 클러스터를 건드리지 않고 파일만 고치는 --local, 폴더 트리를 한 번에 적용하고 라벨로 골라 지우기, create 로 만든 오브젝트를 처음 apply 할 때의 함정, Service 하나로 두 버전의 Pod 를 묶어 비율을 Pod 수로 정하기를 해 봅니다.',
               'k8s', 'k8s', 62, 90, '🧩', DOCS, 702)

def clean(extra=''):
    return ("rm -rf /tmp/*.txt /tmp/*.yaml /tmp/manifests; " + extra).strip()

# ---------- 1. Indexed Job 의 Pod 끼리 이름으로 ----------
S1 = clean("kubectl delete job crew -n $NS --ignore-not-found --wait=true --timeout=60s >/dev/null 2>&1; kubectl delete svc workers -n $NS --ignore-not-found >/dev/null 2>&1") + """
kubectl apply -n $NS -f - >/dev/null <<'EOF'
apiVersion: v1
kind: Service
metadata:
  name: workers
spec:
  clusterIP: None
  selector:
    job-name: crew
EOF
cat > /tmp/crew.yaml <<'EOF'
apiVersion: batch/v1
kind: Job
metadata:
  name: crew
spec:
  completions: 2
  parallelism: 2
  backoffLimit: 0
  template:
    spec:
      restartPolicy: Never
      terminationGracePeriodSeconds: 1
      containers:
      - name: member
        image: busybox
        command:
        - sh
        - -c
        - |
          if [ "$JOB_COMPLETION_INDEX" = 0 ]; then sleep 25; exit 0; fi
          i=0
          until ping -c1 -W1 crew-0.workers >/dev/null 2>&1; do
            i=$((i+1)); [ $i -gt 20 ] && exit 1; sleep 1
          done
EOF
true"""
b.nt('Job 의 Pod 끼리 이름으로 서로 찾기',
     '`/tmp/crew.yaml` 은 Pod 두 개짜리 Job `crew` 입니다. 0번째 Pod 는 25초쯤 떠 있고, 1번째 Pod 는 그동안 `crew-0.workers` 라는 이름으로 0번째 Pod 에 ping 을 보내 봅니다. 이 이름이 풀려야 1번째 Pod 가 성공합니다.\n\n이 네임스페이스에는 `job-name=crew` 인 Pod 를 고르는 헤드리스 Service `workers` 가 이미 있습니다. 그런데 지금 파일을 그대로 적용하면 Job 이 실패합니다.\n\n**점검 명령(`command`)은 바꾸지 말고** 파일을 고쳐서 Job `crew` 가 성공으로 끝나게 하세요. (끝나기까지 30초쯤 걸립니다. 이미 만들어 둔 Job 은 템플릿을 바꿀 수 없으니 지우고 다시 만듭니다.)',
     '1번째 Pod 가 실패하는 까닭은 `crew-0.workers` 라는 이름이 풀리지 않아서입니다. Pod 마다 번호를 받아 번호가 이름에 들어가려면 Job 의 방식을, 그 이름이 Service 아래에 놓이려면 Pod 쪽 설정을 봐야 합니다.',
     """kubectl apply -n $NS -f /tmp/crew.yaml
kubectl get job,pod -n $NS      # 1번째 Pod 가 Error 로 끝나고 Job 은 Failed
kubectl delete job crew -n $NS --wait=true
# completionMode: Indexed (Pod 이름·호스트 이름에 번호가 들어간다), template.spec.subdomain: workers (헤드리스 Service 이름)
sed -i 's/^  completions: 2/  completionMode: Indexed\\n  completions: 2/; s/^    spec:/    spec:\\n      subdomain: workers/' /tmp/crew.yaml
kubectl apply -n $NS -f /tmp/crew.yaml
kubectl wait -n $NS --for=condition=complete job/crew --timeout=90s

# Indexed Job 은 Pod 의 호스트 이름을 <job>-<번호> 로 정하고, subdomain 이 헤드리스 Service 이름과 같으면 <job>-<번호>.<서비스> 로 DNS 가 풀린다""",
     S1, [chk('Job crew 가 두 칸 모두 성공으로 끝났다', '[ "$(kubectl get job crew -n "$NS" -o jsonpath=\'{.status.succeeded}\')" = 2 ]'),
          chk('Pod 가 칸 번호를 받는 방식으로 만들어졌다', '[ "$(kubectl get job crew -n "$NS" -o jsonpath=\'{.spec.completionMode}\')" = Indexed ]'),
          chk('Pod 이름이 Service 와 같은 도메인 아래에 놓인다', '[ "$(kubectl get job crew -n "$NS" -o jsonpath=\'{.spec.template.spec.subdomain}\')" = workers ]'),
          chk('점검 명령은 원래 그대로다', 'c=$(kubectl get job crew -n "$NS" -o jsonpath=\'{.spec.template.spec.containers[0].command}\'); echo "$c" | grep -q "ping -c1 -W1 crew-0.workers" && echo "$c" | grep -q "exit 1" && echo "$c" | grep -q "sleep 25" && echo "$c" | grep -q "i -gt 20"')])

# ---------- 2. successPolicy ----------
S2 = clean("kubectl delete job quorum -n $NS --ignore-not-found --wait=true --timeout=60s >/dev/null 2>&1") + """
cat > /tmp/quorum.yaml <<'EOF'
apiVersion: batch/v1
kind: Job
metadata:
  name: quorum
spec:
  completionMode: Indexed
  completions: 4
  parallelism: 4
  backoffLimit: 0
  template:
    spec:
      restartPolicy: Never
      terminationGracePeriodSeconds: 1
      containers:
      - name: worker
        image: busybox
        command:
        - sh
        - -c
        - |
          case "$JOB_COMPLETION_INDEX" in
            0|2) echo done; exit 0;;
            *) sleep 3600;;
          esac
EOF
true"""
b.nt('필요한 칸만 성공하면 Job 을 성공으로',
     '`/tmp/quorum.yaml` 의 Job `quorum` 은 칸이 네 개(0~3)입니다. 0번과 2번 칸은 곧바로 성공하고, 1번과 3번 칸은 한 시간 동안 끝나지 않는 느린 작업입니다.\n\n이 Job 은 **0번과 2번 칸이 성공하면 느린 칸을 기다리지 않고 성공 기준을 채운 것으로** 쳐야 합니다. 파일을 고쳐 적용하고, 한 번 적용한 뒤 몇 초 안에 그렇게 되는지 확인하세요. **작업 명령(`command`)은 바꾸지 마세요.** 파일을 적용하기 전에 이미 Job `quorum` 이 있으면 지우고 다시 만드세요. (이 문제 시작 때는 Job 이 없습니다.)',
     'Job 스펙에는 "어떤 칸이 성공하면 전체를 성공으로 보겠다"는 기준을 적는 곳이 있습니다. `kubectl explain job.spec` 에서 비슷한 이름을 찾아 보세요.',
     """kubectl explain job.spec.successPolicy.rules
# spec 에 아래를 더한다
#   successPolicy:
#     rules:
#     - succeededIndexes: "0,2"
sed -i 's/^  backoffLimit: 0/  backoffLimit: 0\\n  successPolicy:\\n    rules:\\n    - succeededIndexes: "0,2"/' /tmp/quorum.yaml
kubectl apply -n $NS -f /tmp/quorum.yaml
kubectl wait -n $NS --for=condition=SuccessCriteriaMet job/quorum --timeout=60s
kubectl get job quorum -n $NS

# 느린 칸의 Pod 는 정리(종료)되고, Job 은 SuccessCriteriaMet 뒤 Complete 가 된다. succeededCount: 2 처럼 개수로 적을 수도 있다""",
     S2, [chk('성공 기준이 채워졌다고 Job 이 알린다', 'kubectl get job quorum -n "$NS" -o jsonpath=\'{.status.conditions[?(@.type=="SuccessCriteriaMet")].status}\' | grep -qx True'),
          chk('느린 칸을 기다려서 끝난 것이 아니다', '[ "$(kubectl get job quorum -n "$NS" -o jsonpath=\'{.status.conditions[?(@.type=="SuccessCriteriaMet")].reason}\')" = SuccessPolicy ]'),
          chk('성공으로 센 칸은 빠른 두 칸이다', '[ "$(kubectl get job quorum -n "$NS" -o jsonpath=\'{.status.completedIndexes}\')" = 0,2 ]'),
          chk('작업 명령은 원래 그대로다', 'c=$(kubectl get job quorum -n "$NS" -o jsonpath=\'{.spec.template.spec.containers[0].command}\'); echo "$c" | grep -q "sleep 3600" && echo "$c" | grep -q "0|2) echo done"')])

# ---------- 3. 점이 든 라벨 키 ----------
S3 = clean("kubectl delete cm -n $NS -l lab=catalog --ignore-not-found --wait=false >/dev/null 2>&1; sleep 1") + """
m=$(( $(date +%s) % 5 + 2 ))
mk() { kubectl create cm "$1" -n "$NS" >/dev/null && kubectl label cm "$1" -n "$NS" lab=catalog "app.kubernetes.io/name=$2" "app.kubernetes.io/version=$3" >/dev/null; }
mk invoice-api billing 1.$m.0
mk invoice-worker billing 1.$((m+1)).4
mk ledger billing 2.$m.1
mk portal web 3.$((m+2)).0
mk cache-front web 1.$m.0
true"""
EXP3 = 'kubectl get cm -n "$NS" -l app.kubernetes.io/name=billing -L app.kubernetes.io/version --no-headers | awk \'{print $1, $4}\' | sort'
b.nt('점이 들어 있는 라벨 키의 값 뽑기',
     'ConfigMap 몇 개에 `app.kubernetes.io/name` 과 `app.kubernetes.io/version` 라벨이 붙어 있습니다. 이 중 **`app.kubernetes.io/name` 이 `billing` 인 것만**, 이름과 `app.kubernetes.io/version` 라벨 값을 `이름 버전` 한 줄씩 `/tmp/versions.txt` 에 저장하세요. (예: `이름 1.2.0`)\n\n`jsonpath` 로 뽑거나, 열로 펼쳐 awk 로 걸러도 좋습니다. 라벨 값은 오갈 때마다 바뀌니 직접 읽어서 적어야 합니다.',
     'jsonpath 는 점(`.`)을 필드 경로의 구분자로 읽습니다. 키 이름 속의 점은 구분자가 아니라고 알려 주는 방법이 있습니다.',
     """kubectl get cm -n $NS -l app.kubernetes.io/name=billing -o jsonpath='{range .items[*]}{.metadata.name} {.metadata.labels.app\\.kubernetes\\.io/version}{"\\n"}{end}' > /tmp/versions.txt
cat /tmp/versions.txt

# 키 속의 점은 \\. 로 이스케이프한다. 이스케이프하지 않으면 .labels.app → .kubernetes → .io 로 읽어 값이 비어 나온다. -L app.kubernetes.io/version 로 열을 펼쳐 awk '{print $1, $4}' 해도 같은 결과""",
     S3, [chk('결과 파일이 있다', '[ -s /tmp/versions.txt ]'),
          chk('billing 이름의 ConfigMap 이 모두, 값과 함께 적혀 있다', 'got=$(tr "=:\\t" "   " < /tmp/versions.txt | awk \'NF==2{print $1, $2}\' | sort); want=$(' + EXP3 + '); [ -n "$want" ] && [ "$got" = "$want" ]'),
          chk('다른 이름의 ConfigMap 은 섞이지 않았다', '! grep -Eq "portal|cache-front" /tmp/versions.txt')])

# ---------- 4. --local ----------
S4 = clean("kubectl delete deploy web -n $NS --ignore-not-found --wait=false >/dev/null 2>&1") + """
cat > /tmp/dep.yaml <<'EOF'
apiVersion: apps/v1
kind: Deployment
metadata:
  name: web
spec:
  replicas: 3
  selector:
    matchLabels:
      app: web
  template:
    metadata:
      labels:
        app: web
    spec:
      containers:
      - name: web
        image: nginx:1.25
      - name: log
        image: busybox
        command: ["sh", "-c", "sleep 3600"]
EOF
true"""
b.nt('클러스터는 그대로 두고 파일만 고치기',
     '`/tmp/dep.yaml` 은 컨테이너가 둘(`web`, `log`)인 Deployment 파일입니다. **클러스터에는 아무것도 만들거나 바꾸지 않고** 이 파일을 다음처럼 고친 결과를 `/tmp/out.yaml` 에 저장하세요.\n\n- `web` 컨테이너 이미지를 `nginx:1.27` 로\n- Deployment 자체에 라벨 `team=blue` 추가\n- `web` 컨테이너에만 환경 변수 `LOG_LEVEL=debug` 추가\n\n원본 `/tmp/dep.yaml` 은 그대로 두세요. 고쳐진 YAML 은 kubectl 이 직접 출력한 것이어야 합니다.',
     '이미지·라벨·환경 변수를 바꾸는 kubectl 명령은 보통 클러스터의 오브젝트를 고칩니다. 그 명령들에 "서버로 보내지 말고 입력 파일에만 적용하라"는 옵션이 있고, 결과는 출력 형식 옵션으로 받습니다. 한 명령의 출력을 다음 명령의 입력(`-f -`)으로 이어 보세요.',
     """kubectl set image -f /tmp/dep.yaml web=nginx:1.27 --local -o yaml \\
  | kubectl label -f - team=blue --local -o yaml \\
  | kubectl set env -f - --containers=web LOG_LEVEL=debug --local -o yaml > /tmp/out.yaml
cat /tmp/out.yaml
kubectl get deploy web -n $NS      # NotFound — 클러스터에는 닿지 않았다

# --local 은 서버 없이 입력 파일의 오브젝트에만 적용한다. -o yaml 로 결과를 받아 다음 명령으로 넘기면 연달아 고칠 수 있다""",
     S4, [chk('결과 파일이 있다', 'grep -q "^kind: Deployment" /tmp/out.yaml'),
          chk('web 이미지만 새 버전이고 log 이미지는 그대로다', 'v=$(kubectl create -f /tmp/out.yaml --dry-run=client -o jsonpath=\'{.spec.template.spec.containers[?(@.name=="web")].image} {.spec.template.spec.containers[?(@.name=="log")].image}\'); [ "$v" = "nginx:1.27 busybox" ]'),
          chk('Deployment 에 라벨이 붙었다', '[ "$(kubectl create -f /tmp/out.yaml --dry-run=client -o jsonpath=\'{.metadata.labels.team}\')" = blue ]'),
          chk('환경 변수가 web 컨테이너에만 들어 있다', '[ "$(kubectl create -f /tmp/out.yaml --dry-run=client -o jsonpath=\'{.spec.template.spec.containers[?(@.name=="web")].env[0].name}={.spec.template.spec.containers[?(@.name=="web")].env[0].value}\')" = LOG_LEVEL=debug ] && [ -z "$(kubectl create -f /tmp/out.yaml --dry-run=client -o jsonpath=\'{.spec.template.spec.containers[?(@.name=="log")].env}\')" ]'),
          chk('kubectl 이 출력한 형식이다(손으로 고친 파일이 아니다)', 'grep -q "^status: {}" /tmp/out.yaml && grep -q "^      - env:" /tmp/out.yaml && grep -q "^      - command:" /tmp/out.yaml'),
          chk('원본 파일과 클러스터는 그대로다', 'grep -q "nginx:1.25" /tmp/dep.yaml && ! grep -q team /tmp/dep.yaml && ! kubectl get deploy web -n "$NS" >/dev/null 2>&1')])

# ---------- 5. apply -R / delete -R -f -l ----------
S5 = clean("kubectl delete cm app-config web-settings db-settings scratch-data cache-warm other-temp -n $NS --ignore-not-found --wait=true --timeout=60s >/dev/null 2>&1") + """
mkdir -p /tmp/manifests/base /tmp/manifests/apps/web /tmp/manifests/apps/db
cat > /tmp/manifests/app-config.yaml <<'EOF'
apiVersion: v1
kind: ConfigMap
metadata:
  name: app-config
data:
  mode: prod
EOF
cat > /tmp/manifests/base/cache-warm.yaml <<'EOF'
apiVersion: v1
kind: ConfigMap
metadata:
  name: cache-warm
  labels:
    stage: temp
data:
  keys: "100"
EOF
cat > /tmp/manifests/apps/web/web-settings.yml <<'EOF'
apiVersion: v1
kind: ConfigMap
metadata:
  name: web-settings
  labels:
    stage: live
data:
  port: "8080"
EOF
cat > /tmp/manifests/apps/db/db-settings.json <<'EOF'
{"apiVersion": "v1", "kind": "ConfigMap", "metadata": {"name": "db-settings", "labels": {"stage": "live"}}, "data": {"pool": "10"}}
EOF
cat > /tmp/manifests/apps/db/scratch-data.yaml <<'EOF'
apiVersion: v1
kind: ConfigMap
metadata:
  name: scratch-data
  labels:
    stage: temp
data:
  rows: "5"
EOF
echo "배포 메모 (YAML 이 아님)" > /tmp/manifests/NOTES.txt
kubectl create cm other-temp -n $NS --from-literal=owner=someone >/dev/null
kubectl label cm other-temp -n $NS stage=temp >/dev/null
true"""
b.nt('폴더 트리를 한 번에 적용하고 임시 표시만 지우기',
     '`/tmp/manifests` 폴더에는 하위 폴더 여러 개에 나뉘어 ConfigMap 파일이 들어 있습니다(YAML 과 JSON 이 섞여 있고, 안 쓰는 메모 파일도 있습니다).\n\n1. 폴더 안의 **모든** 오브젝트를 `apply` 로 클러스터에 적용하세요.\n2. 그 파일들에 적힌 오브젝트 중 **`stage=temp` 라벨이 붙은 것만** 지우세요.\n\n클러스터에는 파일에 없는 `other-temp` 라는 ConfigMap 도 같은 `stage=temp` 라벨을 달고 있습니다. 이것은 다른 사람의 것이니 **남겨 두어야** 합니다.',
     '`-f` 에 폴더를 주면 그 폴더 바로 아래 파일만 읽습니다. 하위 폴더까지 읽게 하는 옵션이 있습니다. 지울 때도 같은 파일 묶음을 가리키되, 라벨로 골라 낼 수 있습니다.',
     """kubectl apply -n $NS -R -f /tmp/manifests
kubectl delete -n $NS -R -f /tmp/manifests -l stage=temp
kubectl get cm -n $NS --show-labels

# apply -f 폴더 는 하위 폴더를 건너뛰므로 -R(--recursive) 이 필요하다. 확장자가 .yaml/.yml/.json 이 아닌 파일은 무시된다.
# delete -f 에 -l 을 함께 주면 파일에 적힌 오브젝트 중 라벨이 맞는 것만 지운다. kubectl delete cm -l stage=temp 라고 하면 other-temp 까지 지워진다""",
     S5, [chk('폴더 안의 오브젝트가 모두 적용됐다', 'kubectl get cm app-config web-settings db-settings -n "$NS" >/dev/null 2>&1'),
          chk('apply 로 적용했다는 기록이 남아 있다', 'for n in app-config web-settings db-settings; do kubectl get cm $n -n "$NS" -o jsonpath=\'{.metadata.annotations.kubectl\\.kubernetes\\.io/last-applied-configuration}\' | grep -q "$n" || exit 1; done'),
          chk('임시 표시가 붙은 파일 속 오브젝트는 지워졌다', '! kubectl get cm scratch-data -n "$NS" >/dev/null 2>&1 && ! kubectl get cm cache-warm -n "$NS" >/dev/null 2>&1'),
          chk('파일에 없는 임시 표시 오브젝트는 남아 있다', 'kubectl get cm other-temp -n "$NS" >/dev/null 2>&1')])

# ---------- 6. create 로 만든 오브젝트에 apply ----------
S6 = clean("kubectl delete deploy shop -n $NS --ignore-not-found --wait=true --timeout=60s >/dev/null 2>&1") + """
cat > /tmp/shop-old.yaml <<'EOF'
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
      containers:
      - name: app
        image: nginx
        env:
        - name: LOG_LEVEL
          value: info
        - name: LEGACY_MODE
          value: "1"
EOF
kubectl create -n $NS -f /tmp/shop-old.yaml >/dev/null
rm -f /tmp/shop-old.yaml
cat > /tmp/shop.yaml <<'EOF'
apiVersion: apps/v1
kind: Deployment
metadata:
  name: shop
spec:
  replicas: 2
  selector:
    matchLabels:
      app: shop
  template:
    metadata:
      labels:
        app: shop
    spec:
      containers:
      - name: app
        image: nginx
        env:
        - name: LOG_LEVEL
          value: info
EOF
true"""
b.nt('create 로 만든 Deployment 를 파일로 넘겨받기',
     'Deployment `shop` 은 예전에 다른 파일로 `kubectl create` 해서 만들었고, 그 파일은 지워졌습니다. 이제 `/tmp/shop.yaml` 이 기준입니다. 이 파일에는 Pod 2개, 환경 변수 `LOG_LEVEL` 하나만 적혀 있습니다.\n\n클러스터의 `shop` 을 **이 파일과 똑같이 맞추세요.** 파일에 없는 환경 변수가 남아 있으면 안 됩니다. 그리고 앞으로 파일을 고쳐 `apply` 하면 빠진 항목이 지워지도록, **`apply` 가 기록해 두는 "마지막으로 적용한 내용"이 이 파일의 내용으로** 남게 하세요.',
     '파일을 적용해 보고 출력의 경고와 결과를 읽어 보세요. `apply` 는 자기가 기록해 둔 이전 적용본과 비교해 "지워진 것"을 알아냅니다. 그 기록이 없던 오브젝트에서는 어떻게 될까요?',
     """kubectl apply -n $NS -f /tmp/shop.yaml          # Warning: ...missing the kubectl.kubernetes.io/last-applied-configuration annotation
kubectl get deploy shop -n $NS -o jsonpath='{.spec.template.spec.containers[0].env[*].name}'   # LOG_LEVEL LEGACY_MODE — 남아 있다
kubectl set env deploy/shop LEGACY_MODE- -n $NS     # 남은 항목은 직접 지운다 (이 시점부터는 apply 기록이 있다)
kubectl apply -n $NS -f /tmp/shop.yaml
kubectl apply view-last-applied deploy/shop -n $NS

# create 로 만든 오브젝트에는 마지막 적용 기록이 없어, 첫 apply 는 파일에 있는 값만 더하고 빠진 필드는 지우지 못한다. create --save-config 로 만들었다면 기록이 있었을 것""",
     S6, [chk('Pod 개수가 파일과 같다', '[ "$(kubectl get deploy shop -n "$NS" -o jsonpath=\'{.spec.replicas}\')" = 2 ]'),
          chk('파일에 없는 환경 변수가 남아 있지 않다', '[ "$(kubectl get deploy shop -n "$NS" -o jsonpath=\'{.spec.template.spec.containers[0].env[*].name}\')" = LOG_LEVEL ]'),
          chk('마지막 적용 기록이 파일 내용이다', 'a=$(kubectl apply view-last-applied deploy/shop -n "$NS" 2>/dev/null); echo "$a" | grep -q "LOG_LEVEL" && echo "$a" | grep -q "replicas: 2" && ! echo "$a" | grep -q LEGACY_MODE')])

# ---------- 7. Service 로 두 버전 묶기 ----------
S7 = clean("kubectl delete deploy store-v1 store-v2 -n $NS --ignore-not-found --wait=true --timeout=60s >/dev/null 2>&1; kubectl delete svc store -n $NS --ignore-not-found >/dev/null 2>&1") + """
for v in 1 2; do
  r=3; [ $v = 2 ] && r=1
  kubectl apply -n $NS -f - >/dev/null <<EOF
apiVersion: apps/v1
kind: Deployment
metadata:
  name: store-v$v
spec:
  replicas: $r
  selector:
    matchLabels:
      app: store
      version: v$v
  template:
    metadata:
      labels:
        app: store
        version: v$v
    spec:
      containers:
      - name: web
        image: nginx
EOF
done
kubectl apply -n $NS -f - >/dev/null <<'EOF'
apiVersion: v1
kind: Service
metadata:
  name: store
spec:
  selector:
    app: store
    version: v1
  ports:
  - port: 80
EOF
true"""
EP7 = 'for i in 1 2 3 4 5 6; do n=$(kubectl get endpointslice -n "$NS" -l kubernetes.io/service-name=store -o jsonpath=\'{range .items[*].endpoints[*]}{.targetRef.name}{"\\n"}{end}\' | grep -c "^store-v%s-"); [ "$n" = %s ] && exit 0; sleep 1; done; exit 1'
b.nt('Service 하나로 새 버전도 받게 하기',
     'Deployment `store-v1`(Pod 3개, 라벨 `version=v1`)과 `store-v2`(Pod 1개, 라벨 `version=v2`)가 있고, Service `store` 는 지금 `v1` 의 Pod 만 가리킵니다. 새 버전 `v2` 도 **같은 Service 뒤에서 요청의 일부를 받게** 하세요. 두 Deployment 는 건드리지 않고, Service 만 고칩니다.\n\n(Pod 가 뜨는 데 시간이 걸리니 `kubectl rollout status` 로 확인하며 진행하세요.)',
     'Service 는 selector 에 적힌 라벨을 **모두** 가진 Pod 만 고릅니다. 두 버전의 Pod 가 공통으로 가진 라벨은 무엇일까요?',
     """kubectl rollout status deploy/store-v1 -n $NS; kubectl rollout status deploy/store-v2 -n $NS
kubectl get endpointslice -n $NS -l kubernetes.io/service-name=store     # 지금은 Pod 3개만
kubectl patch svc store -n $NS --type=json -p '[{"op":"remove","path":"/spec/selector/version"}]'
kubectl get endpointslice -n $NS -l kubernetes.io/service-name=store -o jsonpath='{range .items[*].endpoints[*]}{.targetRef.name}{"\\n"}{end}'

# selector 에서 version 을 빼면 두 Deployment 의 Pod 4개가 모두 대상이 된다. 요청은 Pod 수에 따라 흩어지므로 v2 는 대략 1/4 을 받는다 — replicas 로 비율을 조절한다""",
     S7, [chk('v1 Pod 3개가 모두 Service 의 대상이다', EP7 % (1, 3)),
          chk('v2 Pod 도 Service 의 대상이다', EP7 % (2, 1)),
          chk('Service 는 버전 구분 없이 Pod 를 고른다', '! kubectl get svc store -n "$NS" -o jsonpath=\'{.spec.selector}\' | grep -q version'),
          chk('두 Deployment 는 그대로다', '[ "$(kubectl get deploy store-v1 -n "$NS" -o jsonpath=\'{.spec.replicas}{.spec.template.metadata.labels.version}\')" = 3v1 ] && [ "$(kubectl get deploy store-v2 -n "$NS" -o jsonpath=\'{.spec.replicas}{.spec.template.metadata.labels.version}\')" = 1v2 ]')])

# ---------- 8. 선택 ----------
b.choice('두 버전의 Pod 를 한 Service 가 고를 때',
         'Service `store` 의 selector 가 `app=store` 하나뿐이고, 이 라벨을 v1 Pod 3개와 v2 Pod 1개가 모두 가지고 있습니다. 클라이언트가 이 Service 로 요청을 계속 보낼 때, 요청은 어떻게 나뉠까요?',
         'Service 가 요청을 나눌 때 무엇을 단위로 보는지 생각해 보세요.',
         ['v1 과 v2 가 정확히 번갈아 하나씩 받는다', 'Pod 4개에 흩어져 v2 가 대략 4분의 1 을 받는다', '가장 최근에 만든 Deployment 의 Pod 만 받는다', '두 Deployment 가 겹쳐 Service 가 오류를 낸다'], 1,
         'Service 는 Deployment 를 구분하지 않고 selector 에 맞는 **Pod 의 목록**(EndpointSlice)에 요청을 나눕니다. Pod 가 4개이므로 v2 의 Pod 한 개가 대략 4분의 1 을 받습니다(연결 단위로 흩어지므로 정확히 번갈아가지는 않습니다). 그래서 이 방식의 "카나리" 비율은 Pod 수로 조절합니다. 겹치는 selector 는 오류가 아니라 흔한 구성입니다.')
b.fill('클러스터에 닿지 않고 파일에만 적용하기',
       'Deployment 파일에 라벨을 붙인 결과를 서버로 보내지 않고 화면에 YAML 로 출력하려 합니다. 빈칸에 알맞은 옵션을 고르세요.',
       '명령이 어디에 적용되는지를 정하는 옵션을 떠올려 보세요.',
       'kubectl label -f dep.yaml team=blue {0} -o yaml', ['--local', '--overwrite', '--watch', '--all', '--record'], [0],
       '`--local` 은 클러스터와 통신하지 않고 `-f` 로 받은 파일의 오브젝트에만 명령을 적용합니다. `-o yaml` 과 함께 쓰면 고친 결과를 출력하므로 `kubectl set image` 같은 명령과 파이프로 이어 쓸 수 있습니다. `--overwrite` 는 이미 있는 라벨 값을 덮는 옵션, `--all` 은 대상을 전부로 늘리는 옵션이고, `--watch`·`--record` 는 label 에 맞지 않습니다.')
b.order('v1 3개로 서비스 중인 Service 에 v2 를 조금씩 올리는 순서',
        'Service `store` 가 selector `app=store` 로 v1 Deployment 의 Pod 3개를 가리키고 있습니다. 새 버전 v2 를 Deployment 로 올려 이 Service 에서 점점 더 받게 하고, 마지막에 v1 을 정리합니다. 각 단계는 앞 단계의 결과를 보고 진행합니다.',
        '각 단계가 앞 단계의 어떤 결과를 필요로 하는지 생각해 보세요.',
        ['Service 주소로 여러 번 요청해 v2 의 응답이 섞여 오는지 확인한다', 'v2 의 replicas 를 늘리고 v1 의 replicas 를 줄여 비율을 옮긴다', 'v2 Deployment 를 Pod 1개로 만든다', 'v1 Deployment 를 지운다', 'rollout status 로 v2 Pod 가 Ready 가 될 때까지 기다린다'], [2, 4, 0, 1, 3],
        '먼저 v2 를 Pod 1개로 올리고, Ready 가 될 때까지 기다립니다(준비 안 된 Pod 는 요청을 받지 못합니다). 그 다음 Service 로 요청을 보내 v2 응답이 섞이는지 확인한 뒤에야 replicas 비율을 옮깁니다. v1 Deployment 는 비율을 모두 옮기고 문제가 없음을 확인한 마지막에 지웁니다.')

if __name__ == '__main__':
    preview(b)
