import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 671: 자원·kubectl 도구·Job 심화 2 (단원 62). 앞 세트: 653(requests 합산·get --raw·StatefulSet Service·prune·Job 표·parallelism patch), 484/499(patch·wait·cp), 492(apply·can-i 한 항목·api-resources), 493(Job backoffLimit·Indexed).
# 비교한 기존 k8s 터미널 세트: 19/342/484(explain 한 필드·dry-run=client·diff), 647(diff), 492(auth can-i 한 가지 물음·api-resources --namespaced), 636(RBAC 만들기·can-i --as), 493(Indexed Job 번호 받기·backoffLimit),
#   26/347(diff), 227/23(Service 셀렉터·Deployment 고치기), 351(기본값 채움은 LimitRange), 645(podFailurePolicy), 653·666·667(형제 세트 제목 확인).
# 새 점(DB·set6xx 의 solution 에서 explain --recursive / can-i --list / dry-run=server / v1beta1 / view-last-applied / backoffLimitPerIndex 검색 결과 0건):
#   ① kubectl explain --recursive 로 같은 이름 필드가 두 곳(Job 레벨·Pod 레벨 activeDeadlineSeconds)에 있음을 찾아 전체 경로 적기(484 는 경로를 아는 필드 하나의 설명)
#   ② apply --dry-run=server -o yaml 로 서버가 채우는 기본값 보기(클라이언트 dry-run 에는 없음, 오브젝트는 만들어지지 않음)
#   ③ 클라이언트 검사는 통과하지만 서버만 거부하는 두 가지 오류(Deployment 템플릿의 restartPolicy: Never, maxSurge·maxUnavailable 둘 다 0) 읽고 고쳐 apply
#   ④ 없어진 apiVersion(batch/v1beta1·policy/v1beta1) 의 "no matches for kind" 를 api-resources 로 고치기
#   ⑤ apply 가 기록한 마지막 적용본(view-last-applied)과 손으로 바꾼 지금 값, 다시 고친 파일, 세 가지가 다름을 구분해 읽기
#   ⑥ Indexed Job + backoffLimitPerIndex: 한 칸의 실패가 나머지를 막지 않고 completedIndexes/failedIndexes 로 남음
#   ⑦ auth can-i --list 로 내 권한 표를 읽어 resourcequotas 에 쓸 수 있는 동사 찾기(492 는 can-i 로 한 가지 물음, 636 은 --as 로 남의 권한)
# 학습자 edit 역할은 Endpoints·EndpointSlice 를 만들 수 없어(653 메모) selector 없는 Service 는 제외. 파드는 replicas 0 이나 busybox 로 작게. 이미지 받기는 기다리지 않는다. 실습은 $NS 네임스페이스.

DOCS = [{"title": "kubectl explain", "url": "https://kubernetes.io/docs/reference/kubectl/generated/kubectl_explain/"},
        {"title": "서버 쪽 dry-run", "url": "https://kubernetes.io/docs/reference/using-api/api-concepts/#dry-run"},
        {"title": "API 폐기 가이드", "url": "https://kubernetes.io/docs/reference/using-api/deprecation-guide/"},
        {"title": "Job (Indexed·backoffLimitPerIndex)", "url": "https://kubernetes.io/docs/concepts/workloads/controllers/job/"},
        {"title": "kubectl auth can-i", "url": "https://kubernetes.io/docs/reference/kubectl/generated/kubectl_auth/kubectl_auth_can-i/"}]

b = SetBuilder(671, 'kubectl 도구 깊이 쓰기: 필드 경로 찾기, 서버 dry-run, 없어진 apiVersion, 마지막 적용본, 칸별 재시도 Job, 내 권한 표',
               '자원을 만들고 보는 것 너머, kubectl 이 주는 도구를 직접 써 봅니다. explain --recursive 로 같은 이름의 필드가 어디에 있는지 찾기, 서버 쪽 dry-run 으로 기본값 보기와 서버만 잡는 오류 고치기, 없어진 apiVersion 고치기, 마지막으로 apply 한 내용 읽기, 칸마다 따로 재시도하는 Indexed Job, 내 권한 표(can-i --list) 읽기를 해 봅니다.',
               'k8s', 'k8s', 62, 259, '🔧', DOCS, 5)

def clean(extra=''):
    return ("rm -rf /tmp/*.txt /tmp/*.yaml; " + extra).strip()

# ---------- 1. explain --recursive ----------
S1 = clean()
b.nt('같은 이름의 필드가 두 군데',
     'CronJob 안에는 `activeDeadlineSeconds` 라는 이름의 필드가 **두 군데** 있습니다. 하나는 Job 이 도는 시간 전체를 제한하고, 다른 하나는 Pod 하나의 실행 시간을 제한합니다.\n\n두 필드의 **전체 경로**를 `/tmp/paths.txt` 에 한 줄에 하나씩 저장하세요. 경로는 CronJob 바로 아래에서 시작합니다. (예: `spec.…`)',
     '`kubectl explain` 에 CronJob 을 주고 하위를 모두 펼치는 옵션을 붙인 뒤, 이름으로 걸러 보세요. 들여쓰기를 따라 위로 올라가며 경로를 이어 붙입니다.',
     "kubectl explain cronjob --recursive | grep -n activeDeadlineSeconds\nkubectl explain cronjob --recursive | sed -n '40,80p'   # 들여쓰기로 부모를 찾는다\nprintf '%s\\n' spec.jobTemplate.spec.activeDeadlineSeconds spec.jobTemplate.spec.template.spec.activeDeadlineSeconds > /tmp/paths.txt\nkubectl explain cronjob.spec.jobTemplate.spec.template.spec.activeDeadlineSeconds\n\n# 같은 이름이라도 jobTemplate.spec(Job) 과 jobTemplate.spec.template.spec(Pod) 는 다른 필드다",
     S1, [chk('경로 파일이 있다', '[ -s /tmp/paths.txt ]'),
          chk('두 필드의 경로를 정확히 적었다',
              'got=$(tr "A-Z" "a-z" < /tmp/paths.txt | sed "s/^[[:space:]]*//;s/[[:space:]]*$//;s/^\\.//;s/^cronjobs\\{0,1\\}\\.//;s/^\\.//;/^$/d" | sort -u); '
              'want=$(printf "%s\\n" spec.jobtemplate.spec.activedeadlineseconds spec.jobtemplate.spec.template.spec.activedeadlineseconds | sort -u); [ "$got" = "$want" ]')])

# ---------- 2. dry-run=server ----------
S2 = clean("kubectl delete deploy web -n $NS --ignore-not-found --wait=true --timeout=60s >/dev/null 2>&1") + """
cat > /tmp/web.yaml <<'EOF'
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
true"""
b.nt('서버가 채워 주는 기본값 보기',
     '`/tmp/web.yaml` 은 몇 줄 안 되는 Deployment 입니다. 이 파일을 적용하면 API 서버가 **파일에 없는 값을 기본값으로 채워** 넣습니다.\n\n**클러스터에는 아무것도 만들지 않고** 서버가 채운 결과 전체를 YAML 로 `/tmp/defaulted.yaml` 에 저장하세요. (`web` Deployment 가 만들어져 있으면 안 됩니다.)',
     '적용하는 명령에 "실제로 저장하지 말고 서버에서 처리만 해 보라"는 dry-run 옵션이 있습니다. 처리를 어디서 하느냐에 따라 결과가 달라집니다.',
     "kubectl apply -f /tmp/web.yaml -n $NS --dry-run=server -o yaml > /tmp/defaulted.yaml\ncat /tmp/defaulted.yaml | grep -E 'revisionHistoryLimit|progressDeadlineSeconds|dnsPolicy'\nkubectl get deploy web -n $NS\n\n# --dry-run=client 는 파일 내용만 되풀이하고, server 는 기본값(revisionHistoryLimit: 10, progressDeadlineSeconds: 600 …)이 채워진 결과를 돌려준다. 오브젝트는 만들어지지 않는다",
     S2, [chk('결과 파일이 있다', 'grep -q "^kind: Deployment" /tmp/defaulted.yaml'),
          chk('서버가 채운 기본값이 들어 있다', 'grep -q "^  revisionHistoryLimit: 10$" /tmp/defaulted.yaml && grep -q "^  progressDeadlineSeconds: 600$" /tmp/defaulted.yaml && grep -q "^      dnsPolicy: ClusterFirst$" /tmp/defaulted.yaml && grep -q "^      terminationGracePeriodSeconds: 30$" /tmp/defaulted.yaml && grep -q "^        imagePullPolicy: Always$" /tmp/defaulted.yaml'),
          chk('실제로 만든 것을 꺼낸 결과가 아니다', 'grep -q "^status: {}" /tmp/defaulted.yaml && ! grep -q resourceVersion /tmp/defaulted.yaml'),
          chk('클러스터에 web 이 만들어지지 않았다', '! kubectl get deploy web -n "$NS" >/dev/null 2>&1')])

# ---------- 3. 서버만 잡는 오류 ----------
S3 = clean("kubectl delete deploy api -n $NS --ignore-not-found --wait=true --timeout=60s >/dev/null 2>&1") + """
cat > /tmp/api.yaml <<'EOF'
apiVersion: apps/v1
kind: Deployment
metadata:
  name: api
spec:
  replicas: 2
  selector:
    matchLabels: {app: api}
  strategy:
    type: RollingUpdate
    rollingUpdate: {maxSurge: 0, maxUnavailable: 0}
  template:
    metadata:
      labels: {app: api}
    spec:
      restartPolicy: Never
      containers:
      - name: api
        image: nginx
EOF
true"""
LASTAPP = "kubectl get deploy api -n \"$NS\" -o jsonpath='{.metadata.annotations.kubectl\\.kubernetes\\.io/last-applied-configuration}'"
b.nt('파일은 멀쩡해 보이는데 서버가 거부한다',
     '`/tmp/api.yaml` 을 `kubectl apply --dry-run=client -f /tmp/api.yaml` 로 검사하면 통과하지만, 실제로 적용하면 서버가 거부합니다. 거부 메시지를 읽고 **파일을 고쳐서 `apply` 로 `api` Deployment 를 만드세요.** 복제본은 2개 그대로 둡니다.\n\n(`kubectl create deployment` 로 새로 만들지 말고 이 파일을 고쳐서 적용합니다.)',
     '서버에서 처리해 보는 dry-run 으로 돌리면 오류가 한꺼번에 나옵니다. 메시지의 필드 이름이 가리키는 곳을 파일에서 찾으세요. 오류는 하나가 아닙니다.',
     "kubectl apply -f /tmp/api.yaml -n $NS --dry-run=client     # 통과\nkubectl apply -f /tmp/api.yaml -n $NS --dry-run=server     # 거부: restartPolicy Never, maxUnavailable 0\nsed -i '/restartPolicy: Never/d; s/maxUnavailable: 0/maxUnavailable: 1/' /tmp/api.yaml\nkubectl apply -f /tmp/api.yaml -n $NS\n\n# 클라이언트 검사는 문법·스키마까지, 규칙(Deployment 의 Pod 는 항상 다시 시작, 두 값이 함께 0 금지)은 서버만 안다",
     S3, [chk('api Deployment 가 만들어졌다', 'kubectl get deploy api -n "$NS" >/dev/null 2>&1'),
          chk('파일을 apply 해서 만들었다', LASTAPP + ' | grep -q \'"name":"api"\' && ' + LASTAPP + ' | grep -q \'"replicas":2\''),
          chk('복제본은 2개 그대로다', '[ "$(kubectl get deploy api -n "$NS" -o jsonpath=\'{.spec.replicas}\')" = 2 ]'),
          chk('서버 규칙에 맞는다', '[ "$(kubectl get deploy api -n "$NS" -o jsonpath=\'{.spec.template.spec.restartPolicy}\')" = Always ]')])

# ---------- 4. 없어진 apiVersion ----------
S4 = clean("kubectl delete cronjob nightly -n $NS --ignore-not-found --wait=true --timeout=60s >/dev/null 2>&1; kubectl delete pdb web-pdb -n $NS --ignore-not-found --wait=true --timeout=60s >/dev/null 2>&1") + """
cat > /tmp/old.yaml <<'EOF'
apiVersion: batch/v1beta1
kind: CronJob
metadata:
  name: nightly
spec:
  schedule: "0 3 * * *"
  jobTemplate:
    spec:
      template:
        spec:
          restartPolicy: OnFailure
          containers:
          - name: job
            image: busybox
            command: ["sh", "-c", "echo hi"]
---
apiVersion: policy/v1beta1
kind: PodDisruptionBudget
metadata:
  name: web-pdb
spec:
  minAvailable: 1
  selector:
    matchLabels: {app: web}
EOF
true"""
LASTOF = lambda kind, name: f"kubectl get {kind} {name} -n \"$NS\" -o jsonpath='{{.metadata.annotations.kubectl\\.kubernetes\\.io/last-applied-configuration}}'"
b.nt('오래된 apiVersion 파일 고치기',
     '예전 문서에서 가져온 `/tmp/old.yaml`(CronJob `nightly` 와 PodDisruptionBudget `web-pdb`)을 `kubectl apply -f` 로 적용하면 `no matches for kind ... in version ...` 오류가 납니다. 이 클러스터가 **지금 내주는 apiVersion** 을 찾아 파일을 고치고, **파일을 apply 해서** 두 오브젝트를 만드세요.',
     '오류 메시지의 kind 가 어느 그룹에 속하는지, 그 그룹을 서버가 어떤 버전으로 내주는지 보여 주는 명령이 있습니다. 그룹 이름을 걸러 보세요.',
     "kubectl apply -f /tmp/old.yaml -n $NS      # no matches for kind \"CronJob\" in version \"batch/v1beta1\"\nkubectl api-resources --api-group=batch\nkubectl api-resources --api-group=policy\nsed -i 's|batch/v1beta1|batch/v1|; s|policy/v1beta1|policy/v1|' /tmp/old.yaml\nkubectl apply -f /tmp/old.yaml -n $NS\n\n# api-resources 의 APIVERSION 열이 지금 서버가 내주는 버전이다. v1beta1 은 1.25 에서 사라졌다",
     S4, [chk('CronJob nightly 가 만들어졌다', 'kubectl get cronjob nightly -n "$NS" >/dev/null 2>&1'),
          chk('PodDisruptionBudget web-pdb 가 만들어졌다', 'kubectl get pdb web-pdb -n "$NS" >/dev/null 2>&1'),
          chk('둘 다 apply 로 만들었고 새 버전이다', LASTOF('cronjob', 'nightly') + ' | grep -q \'"apiVersion":"batch/v1"\' && ' + LASTOF('cronjob', 'nightly') + ' | grep -q \'"schedule":\' && ' + LASTOF('pdb', 'web-pdb') + ' | grep -q \'"apiVersion":"policy/v1"\' && ' + LASTOF('pdb', 'web-pdb') + ' | grep -q \'"minAvailable":1\''),
          chk('내용은 그대로다', '[ "$(kubectl get cronjob nightly -n "$NS" -o jsonpath=\'{.spec.schedule}\')" = "0 3 * * *" ] && [ "$(kubectl get pdb web-pdb -n "$NS" -o jsonpath=\'{.spec.minAvailable}\')" = 1 ]')])

# ---------- 5. 마지막 적용본 ----------
S5 = clean("kubectl delete deploy shop -n $NS --ignore-not-found --wait=true --timeout=60s >/dev/null 2>&1") + """
s=$(date +%s); case $((s % 3)) in 0) A=1.24;; 1) A=1.25;; *) A=1.26;; esac
cat > /tmp/shop.yaml <<EOF
apiVersion: apps/v1
kind: Deployment
metadata:
  name: shop
spec:
  replicas: 0
  selector:
    matchLabels: {app: shop}
  template:
    metadata:
      labels: {app: shop}
    spec:
      containers:
      - name: web
        image: nginx:$A
EOF
kubectl apply -n $NS -f /tmp/shop.yaml >/dev/null
case $((s / 3 % 3)) in 0) L=1.27;; 1) L=1.29;; *) L=1.30;; esac
kubectl set image deploy/shop web=nginx:$L -n $NS >/dev/null
sed -i "s|nginx:$A|nginx:1.28|" /tmp/shop.yaml
true"""
APPLIED = "kubectl get deploy shop -n \"$NS\" -o jsonpath='{.metadata.annotations.kubectl\\.kubernetes\\.io/last-applied-configuration}' | grep -o '\"image\":\"[^\"]*\"' | head -1 | cut -d'\"' -f4"
b.nt('마지막으로 apply 한 내용 읽기',
     'Deployment `shop` 은 파일로 `apply` 해서 만들었는데, 그 뒤 누군가 `kubectl set image` 로 이미지를 손으로 바꿨고, 파일(`/tmp/shop.yaml`)도 그 사이 다음 배포용으로 고쳐 놓았습니다. 그래서 **세 가지 이미지가 모두 다릅니다.**\n\n- **마지막으로 `apply` 한 내용**의 이미지를 `/tmp/applied.txt` 에\n- **지금 클러스터에서 쓰는** 이미지를 `/tmp/live.txt` 에\n\n각각 저장하세요. (이미지 이름과 태그만)',
     '`apply` 는 적용한 내용을 오브젝트 어노테이션에 남겨 둡니다. apply 명령의 하위 명령에 그 내용을 바로 보여 주는 것이 있습니다. 지금 값은 오브젝트의 템플릿에서 읽습니다.',
     "kubectl apply view-last-applied deploy/shop -n $NS | grep image: | awk '{print $NF}' > /tmp/applied.txt\nkubectl get deploy shop -n $NS -o jsonpath='{.spec.template.spec.containers[0].image}' > /tmp/live.txt\ncat /tmp/applied.txt /tmp/live.txt; grep image: /tmp/shop.yaml\n\n# 마지막 적용본(어노테이션 last-applied-configuration)·지금 값·파일, 세 가지가 서로 다를 수 있다. 다음 apply 는 이 셋을 비교해 무엇을 바꿀지 정한다",
     S5, [chk('마지막 적용본의 이미지를 저장했다', '[ -s /tmp/applied.txt ] && [ "$(tr -d " \\n\\r" < /tmp/applied.txt)" = "$(' + APPLIED + ')" ]'),
          chk('지금 쓰는 이미지를 저장했다', '[ -s /tmp/live.txt ] && [ "$(tr -d " \\n\\r" < /tmp/live.txt)" = "$(kubectl get deploy shop -n "$NS" -o jsonpath=\'{.spec.template.spec.containers[0].image}\')" ]')])

# ---------- 6. 칸별 재시도 Job ----------
S6 = clean("kubectl delete job shards -n $NS --ignore-not-found --wait=true --timeout=60s >/dev/null 2>&1")
b.nt('한 칸이 실패해도 나머지는 끝내는 Job',
     '조각 4개(번호 0~3)를 처리하는 Job `shards` 를 YAML 파일로 만들어 적용하세요. 컨테이너는 busybox 로, **번호 2 칸만 항상 실패**(종료 코드 1)하고 나머지는 성공합니다. 한 칸의 실패가 **그 칸에서만 끝나고 다른 칸의 처리를 멈추지 않아야** 합니다. 실패한 칸은 다시 시도하지 않습니다.\n\n기다림을 줄이려면 4개를 한꺼번에 돌리세요. 적용한 뒤 Job 이 끝날 때까지 기다려 두면 채점이 결과를 봅니다.',
     '칸마다 번호를 받는 방식(Indexed)에 칸별 재시도 한도 필드를 더합니다. 필드 이름은 `kubectl explain job.spec` 에서 찾을 수 있고, 실패 때 Pod 를 다시 띄우지 않는 재시작 정책이 필요합니다. 번호는 환경 변수로 들어옵니다.',
     "cat > /tmp/shards.yaml <<'EOF'\napiVersion: batch/v1\nkind: Job\nmetadata:\n  name: shards\nspec:\n  completionMode: Indexed\n  completions: 4\n  parallelism: 4\n  backoffLimitPerIndex: 0\n  template:\n    spec:\n      restartPolicy: Never\n      containers:\n      - name: w\n        image: busybox\n        command: [\"sh\", \"-c\", \"[ $JOB_COMPLETION_INDEX != 2 ]\"]\nEOF\nkubectl apply -f /tmp/shards.yaml -n $NS\nsleep 20\nkubectl get job shards -n $NS -o jsonpath='{.status.completedIndexes} {.status.failedIndexes}{\"\\n\"}'\n\n# completedIndexes 0,1,3 / failedIndexes 2. backoffLimitPerIndex 가 없으면 번호 2 가 backoffLimit 만큼 되풀이되고 Job 전체가 실패로 끝난다",
     S6, [chk('칸마다 번호를 받는 Job 이다', '[ "$(kubectl get job shards -n "$NS" -o jsonpath=\'{.spec.completionMode}\')" = Indexed ] && [ "$(kubectl get job shards -n "$NS" -o jsonpath=\'{.spec.completions}\')" = 4 ]'),
          chk('재시도 설정이 있다', '[ -n "$(kubectl get job shards -n "$NS" -o jsonpath=\'{.spec.backoffLimitPerIndex}\')" ]'),
          chk('성공한 칸이 0, 1, 3 이다', '[ "$(kubectl get job shards -n "$NS" -o jsonpath=\'{.status.completedIndexes}\' | sed "s/0-1/0,1/")" = "0,1,3" ]'),
          chk('실패한 칸이 2 로 기록됐다', '[ "$(kubectl get job shards -n "$NS" -o jsonpath=\'{.status.failedIndexes}\')" = 2 ]')])

# ---------- 7. can-i --list ----------
S7 = clean()
WANT7 = 'kubectl auth can-i --list -n "$NS" 2>/dev/null | sed -n \'s/^resourcequotas[[:space:]].*\\[\\([^]]*\\)\\][[:space:]]*$/\\1/p\' | tr " " "\\n" | sed "/^$/d" | sort -u'
b.nt('내 권한 표에서 쿼터의 동사 읽기',
     '내가 이 네임스페이스에서 **`resourcequotas`(ResourceQuota)로 할 수 있는 동사**를 알아내 `/tmp/quota_verbs.txt` 에 한 줄에 하나씩 저장하세요. (ResourceQuota 를 바꾸려는데 `forbidden` 이 나는 이유를 확인하는 상황입니다.)',
     '`kubectl auth can-i` 는 동사와 자원을 하나씩 물을 수도 있지만, 옵션을 하나 주면 내 권한 전체를 표로 보여 줍니다. 그 표에서 자원 이름 열을 찾아 보세요. 하위 자원(`/status`)이 붙은 줄과 헷갈리지 마세요.',
     "kubectl auth can-i --list -n $NS | grep -E '^(Resources|resourcequotas )'\nkubectl auth can-i --list -n $NS | awk '$1==\"resourcequotas\"'\nprintf '%s\\n' get list watch > /tmp/quota_verbs.txt\n\n# [get list watch] — 읽기만 된다. create·update·delete 는 목록에 없으니 쿼터는 바꿀 수 없다(관리자에게 요청). 표에 없는 자원은 아무 권한이 없다는 뜻이다",
     S7, [chk('동사 목록 파일이 있다', '[ -s /tmp/quota_verbs.txt ]'),
          chk('내 권한 표와 같은 동사다', 'got=$(tr -s " ,[]" "\\n" < /tmp/quota_verbs.txt | sed "/^$/d" | sort -u); want=$(' + WANT7 + '); [ -n "$want" ] && [ "$got" = "$want" ]')])

# 8
b.choice('서버 dry-run 으로만 드러나는 오류', '`kubectl apply --dry-run=client` 는 통과하는데 `--dry-run=server` 에서만 거부되는 문제로 알맞은 것은?', '파일 모양을 검사하는 것과 클러스터의 규칙을 검사하는 것을 나눠 생각해 보세요.',
         ["Deployment 의 Pod 템플릿에 restartPolicy: Never 를 적었다", "매핑 줄의 콜론이 빠지고 들여쓰기가 어긋나 YAML 문법이 깨져 있다", "매니페스트에 kind 줄이 빠져 어떤 종류의 오브젝트인지 알 수 없다", "kubectl apply -f 로 넘긴 파일 경로가 틀려 kubectl 이 파일을 찾지 못한다"], 0,
         'Deployment 의 Pod 는 항상 다시 시작해야 한다는 **API 서버의 검증 규칙**은 서버만 알아서, 서버 dry-run 에서야 거부됩니다(maxSurge·maxUnavailable 를 함께 0 으로 두는 것도 마찬가지). 문법 오류, kind 누락, 없는 파일은 kubectl 이 요청을 보내기 전에 이미 걸러냅니다. 서버 dry-run 은 오브젝트를 저장하지 않으면서 이런 규칙과 기본값 채우기를 모두 거치므로, 적용 전 점검에 알맞습니다.')
# 9
b.fill('내 권한 전체 보기', '이 네임스페이스에서 내가 할 수 있는 일을 표로 한꺼번에 보는 명령을 완성하세요.', '동사와 자원을 하나씩 묻는 대신, 전체 목록을 요청하는 옵션입니다.',
       'kubectl auth can-i {0} -n $NS', ['--list', '--verbs', '--watch', '--dry-run', '--output=wide'], [0],
       '`kubectl auth can-i --list` 는 자원마다 허용된 동사를 표로 보여 줍니다. `--verbs` 는 `api-resources` 의 옵션이고, `--watch` 와 `--dry-run` 은 can-i 에 없는 옵션입니다. 표에 없는 자원은 권한이 없다는 뜻입니다.')
# 10
b.order('no matches for kind 오류 대응 순서', '`apply` 가 `no matches for kind "CronJob" in version "batch/v1beta1"` 로 실패했습니다. 파일을 적용하기까지의 순서를 놓으세요. 실제 적용은 가장 마지막입니다.', '이 오류는 서버가 그 버전을 더 이상 내주지 않는다는 뜻입니다. 고치기 전에 무엇을 알아야 하는지 생각해 보세요.',
         ['api-resources 로 이 kind 가 속한 그룹과 서버가 내주는 버전을 확인한다', '파일의 apiVersion 을 확인한 버전으로 고친다', '--dry-run=server 로 서버가 받아들이는지 시험한 뒤 apply 한다', '오류 메시지에서 kind 와 apiVersion 을 읽는다'], [3, 0, 1, 2],
         '먼저 메시지에서 무엇이 안 맞는지(kind, apiVersion)를 읽고, `kubectl api-resources` 의 APIVERSION 열로 서버가 지금 내주는 버전을 찾습니다. 그 값으로 파일을 고친 뒤, 서버 dry-run 으로 받아들여지는지 보고 마지막에 실제로 apply 합니다.')

if __name__ == '__main__':
    preview(b)
