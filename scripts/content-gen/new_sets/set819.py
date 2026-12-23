import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 819: 배치 작업과 가용성 실습 — 점검(eviction)과 정기 작업이 만드는 사고를 실제 클러스터 상태로 풀어 내기.
# 단원 7 (워크로드와 설정) 의 손연습 세트. 표시 순서 90, pos_seed 819.
#
# 겹침 확인 (DB 의 k8s terminal 전부 + new_sets 의 set6xx~set815 제목과 본문, grep: PodDisruptionBudget / eviction / podFailurePolicy / DisruptionTarget /
#   concurrencyPolicy / activeDeadlineSeconds / Indexed / "create job" / startingDeadlineSeconds / timeZone / revisionHistoryLimit):
#  - PDB 기존: 26(만들기), 714:4(minAvailable 이 replicas 와 같아 막힌 eviction 을 낮춰 풀기), 763:6(Ready 가 아닌 Pod, unhealthyPodEvictionPolicy), 763:7(selector 가 틀려 Total 0),
#    178/301/79/714 퀴즈(허용 개수 계산·최소 개수·PDB 가 지켜 주는 것), 763 퀴즈(롤링 업데이트는 PDB 를 지킬까).
#  - Job/CronJob 기존: 22/233/493(만들기·backoffLimit·Indexed 번호·activeDeadlineSeconds 로 포기시키기), 653/671/702/725(parallelism patch·칸별 재시도·successPolicy·여러 칸 로그 모으기),
#    645/653(podFailurePolicy 는 종료 코드 기준), 701:7(사이드카 때문에 끝나지 않는 Job), 808:6(backoffLimit 이 모두 소진), 809:4(쿼터 때문에 Pod 없는 Job), 489/499/682:7/791:1·6(Forbid 만들기·Replace·Forbid 연쇄·이력 0),
#    297/497 순서 퀴즈(겹침 막기·멈췄다 재개), 792:4(revisionHistoryLimit 이 낮아 되돌리지 못하는 배포). timeZone·startingDeadlineSeconds 는 499 가 만들기를 다룬다.
#  - 그래서 새 과제는 아래 여섯이다. 모두 "무엇을 설정하나"가 아니라 "실제로 이렇게 동작한다"를 겪고 고치는 사고 풀이이며, 채점은 실제 eviction 요청·실제 Job·실제 Pod 로 한다.
#  1 한 Pod 를 두 PDB 가 고르면 eviction API 는 보호 여부를 따지기 전에 오류를 낸다(이 사실은 문서에 한 줄뿐). 763:7 은 아무도 못 고르는 PDB, 714:4 는 하나가 너무 센 PDB 였다.
#  2 PDB 의 minAvailable 을 비율로, maxUnavailable 을 숫자로 적어도 Job 의 Pod 에는 쓸 수 없다(Job 이 scale 하위 리소스가 없음 → SyncFailed). 정수 minAvailable 만 된다. 기존 PDB 과제는 모두 Deployment.
#  3 쌓인 CronJob Pod 가 네임스페이스 쿼터(pods)를 다 써서 다른 Deployment 가 늘지 못한다: 영향 범위를 읽고, 쌓인 실행을 치우고, 재발 방지(겹침 정책 + Job 전체 마감)까지 한다. 489/791:1 은 정책 만들기·연쇄, 809:4 는 Pod 가 없는 Job 이다.
#  4 Job 의 activeDeadlineSeconds 는 Pod 하나가 아니라 Job 전체(여러 번에 나눠 도는 시간 포함)에 걸린다. 한 칸은 3초인데 DeadlineExceeded 로 일부 칸만 끝난 Job 을 병렬 수·마감으로 고친다. 493 은 오래 걸리는 Job 을 포기시키는 만들기.
#  5 점검(eviction)으로 쫓겨난 Pod 는 Job 의 실패 횟수를 한 번에 소진시킨다(backoffLimit 0). podFailurePolicy 의 DisruptionTarget 규칙으로 무시시킨다. 645 는 종료 코드 기준 규칙이다.
#  6 kubectl create job --from=cronjob/... 로 만든 Job 은 CronJob 의 Forbid 를 받지 않고 status.active 에도 들어가지 않는다(UnexpectedJob). 그래서 진행 중인 실행이 있는지 Job 쪽에서 읽어 거부하는 수동 실행 스크립트를 쓴다.
#  - 퀴즈: PDB 비율 반올림(같은 50% 라도 minAvailable 과 maxUnavailable 이 허용 개수가 다르다, 5개 Deployment 에서 측정), 비워도 되는 개수를 담은 status 필드, 점검 중 PDB 를 지키며 Pod 를 내보내는 순서.
#
# 샌드박스 사실(측정): 학습자 역할은 pods/eviction create 가 된다(실제 eviction 201/429 확인). PDB 생성·CronJob·Job 생성은 된다. cronjobs/status patch 는 can-i 와 달리 Forbidden 이라 CronJob 의 상태 시각은 만들 수 없다.
#   쿼터에 limits.cpu=4 가 있어 한도를 적지 않은 Pod(기본 한도 500m)는 8개가 한계다. 3번은 Pod 12개를 쓰려고 작은 한도(50m)를 명시했다. 2번 Job 은 채점이 Pod 를 내보내도 실패 횟수로 끝나지 않게 backoffLimit 50 을 둔다.
#   그래서 startingDeadlineSeconds 처럼 실제 예약 시각을 기다려야 하는 동작은 실습으로 만들지 않았다(퀴즈 개념만 다룬다). 쿼터는 pods=12 라서 3번이 이를 쓴다.
#   PDB 는 Pod 가 Ready 가 되기 전에 만들면 상태가 갱신되지 않는 경우가 있어(측정) setup 은 Pod 가 Ready 가 된 뒤에 PDB 를 만든다.
# 실행 환경: 학습자 셸은 etude-k8s 컨테이너(busybox ash). python3·jq 없음. 이미지는 busybox:1.36 만 쓴다(quest-images.txt 에 있음). 모든 Pod 는 terminationGracePeriodSeconds 1.

DOCS = [{"title": "Specifying a Disruption Budget for your Application", "url": "https://kubernetes.io/docs/tasks/run-application/configure-pdb/"},
        {"title": "API-initiated Eviction", "url": "https://kubernetes.io/docs/concepts/scheduling-eviction/api-eviction/"},
        {"title": "Handling retriable and non-retriable pod failures with Pod failure policy", "url": "https://kubernetes.io/docs/tasks/job/pod-failure-policy/"},
        {"title": "CronJob", "url": "https://kubernetes.io/docs/concepts/workloads/controllers/cron-jobs/"},
        {"title": "Jobs", "url": "https://kubernetes.io/docs/concepts/workloads/controllers/job/"}]

b = SetBuilder(819, '워크로드와 설정 실습: 배치 작업과 가용성 — 두 PDB 가 겹친 eviction, Job 에는 비율 PDB 가 안 된다, 쌓인 CronJob 이 막은 확장, Job 전체 마감, 점검에 쫓겨난 Job, 수동 실행이 겹칠 때',
               '어려운 실습이에요. 막히면 힌트와 풀이를 보며 따라 해도 완료로 인정돼요. 노드 점검(eviction)과 정기 작업이 만드는 사고를 실제 상태로 풀어 봅니다. 한 Pod 를 PDB 둘이 고를 때와 Job 의 Pod 를 PDB 로 지킬 때의 오류를 읽고, 쌓인 CronJob 때문에 다른 Deployment 가 늘지 못하는 상황을 정리하고, Job 전체에 걸리는 마감과 점검으로 쫓겨난 Pod 가 Job 을 실패시키는 문제를 고치고, 수동 실행이 예약 실행과 겹치지 않게 하는 스크립트를 씁니다.',
               'k8s', 'k8s', 7, 90, '🛡️', DOCS, 819)

# 앞 과제가 남긴 워크로드를 모두 치운다(쿼터와 Pod 개수가 걸린 과제들이다). Pod 가 사라질 때까지 기다린다.
WIPE = ('kubectl -n "$NS" delete deploy,sts,ds,job,cronjob,svc,pdb --all --ignore-not-found --wait=false >/dev/null 2>&1; '
        'kubectl -n "$NS" delete cm settle-tuning --ignore-not-found >/dev/null 2>&1; '
        'for i in $(seq 1 45); do kubectl -n "$NS" delete pod --all --grace-period=1 --wait=false >/dev/null 2>&1; '
        '[ -z "$(kubectl -n "$NS" get pod -o name 2>/dev/null)" ] && break; sleep 1; done; ')

def clean(extra=''):
    return ("rm -rf /tmp/*.txt /tmp/*.yaml /tmp/*.sh /tmp/.s819_*; " + WIPE + extra).strip()

# 학습자가 eviction 을 시험해 보는 도구(kubectl drain 이 Pod 마다 보내는 요청과 같다). $NS 는 이 파일을 쓸 때 실제 이름으로 바뀐다.
EVICT_SH = r'''cat > /tmp/evict.sh <<'EOS'
#!/bin/sh
# 사용법: sh /tmp/evict.sh Pod이름   (eviction API 로 Pod 하나를 내보낸다. kubectl drain 이 하는 요청과 같다)
printf '{"apiVersion":"policy/v1","kind":"Eviction","metadata":{"name":"%s","namespace":"$NS"}}' "$1" | kubectl create --raw "/api/v1/namespaces/$NS/pods/$1/eviction" -f -
echo
EOS
'''

# 채점용 도구: ev POD (eviction 요청, 응답 본문을 출력), rdy 라벨 개수 초 (Ready 인 Pod 가 개수만큼 될 때까지 기다린다)
EVF = r'''ev() { printf '{"apiVersion":"policy/v1","kind":"Eviction","metadata":{"name":"%s","namespace":"%s"}}' "$1" "$NS" | kubectl create --raw "/api/v1/namespaces/$NS/pods/$1/eviction" -f - 2>&1; }; '''
RDY = r'''rdy() { for i in $(seq 1 $3); do [ "$(kubectl -n "$NS" get pods -l "$1" --no-headers 2>/dev/null | awk '$2=="1/1" && $3=="Running"' | wc -l)" = "$2" ] && return 0; sleep 1; done; return 1; }; '''
# 살아 있는(Running, 지워지는 중이 아닌) Pod 이름 하나
ONE = r'''one() { kubectl -n "$NS" get pods -l "$1" --no-headers 2>/dev/null | awk '$3=="Running"{print $1; exit}'; }; '''

def dep(name, replicas, labels, extra=''):
    sel = ', '.join(f'{k}: {v}' for k, v in labels.items())
    return f'''apiVersion: apps/v1
kind: Deployment
metadata: {{name: {name}}}
spec:
  replicas: {replicas}
  selector: {{matchLabels: {{app: {name}}}}}
  template:
    metadata: {{labels: {{{sel}}}}}
    spec:
      terminationGracePeriodSeconds: 1
      containers:
      - name: app
        image: busybox:1.36
        command: ["sleep","7200"]
        resources: {{requests: {{cpu: 10m, memory: 16Mi}}, limits: {{cpu: 50m, memory: 32Mi}}}}
{extra}'''

def apply_docs(*docs):
    return 'kubectl apply -n "$NS" -f - >/dev/null <<\'EOF\'\n' + '---\n'.join(docs) + 'EOF\n'

# ---------- 1. 한 Pod 를 PDB 둘이 고를 때 ----------
# catalog(Pod 3개)는 라벨 app=catalog, tier=backend. catalog-budget(maxUnavailable 1)은 app 으로, tier-budget(minAvailable 2)은 tier 로 같은 Pod 를 고른다.
# ledger 는 따로 PDB 하나(ledger-budget)를 가진 대조군이다. PDB 는 Pod 가 Ready 가 된 뒤에 만든다.
S1 = clean() + '\n' + apply_docs(dep('catalog', 3, {'app': 'catalog', 'tier': 'backend'}), dep('ledger', 2, {'app': 'ledger', 'tier': 'data'})) + r'''
kubectl -n "$NS" rollout status deploy/catalog --timeout=90s >/dev/null 2>&1
kubectl -n "$NS" rollout status deploy/ledger --timeout=90s >/dev/null 2>&1
kubectl apply -n "$NS" -f - >/dev/null <<'EOF'
apiVersion: policy/v1
kind: PodDisruptionBudget
metadata: {name: catalog-budget}
spec: {maxUnavailable: 1, selector: {matchLabels: {app: catalog}}}
---
apiVersion: policy/v1
kind: PodDisruptionBudget
metadata: {name: tier-budget}
spec: {minAvailable: 2, selector: {matchLabels: {tier: backend}}}
---
apiVersion: policy/v1
kind: PodDisruptionBudget
metadata: {name: ledger-budget}
spec: {minAvailable: 1, selector: {matchLabels: {app: ledger}}}
EOF
for i in $(seq 1 40); do
  n=$(kubectl -n "$NS" get pdb -o jsonpath='{range .items[*]}{.status.currentHealthy}{"\n"}{end}' 2>/dev/null | grep -c .)
  [ "$n" = 3 ] && break; sleep 1
done
''' + EVICT_SH + 'true'

CAT_EV1 = (EVF + RDY + ONE +
           'rdy app=catalog 3 9 || exit 1; for t in 1 2 3 4 5 6 7; do p=$(one app=catalog); [ -n "$p" ] || { sleep 1; continue; }; r=$(ev "$p"); '
           'case "$r" in *\'"code":201\'*) exit 0;; *) sleep 1;; esac; done; exit 1')
CAT_EV2 = (EVF + ONE +
           'p=$(one app=catalog); [ -n "$p" ] || exit 1; r=$(ev "$p"); case "$r" in *TooManyRequests*) exit 0;; esac; exit 1')
b.nt('catalog Pod 를 eviction 으로 내보내려는데 거부도 허용도 아닌 오류가 난다',
     '노드 점검 때문에 Deployment `catalog`(Pod 3개)의 Pod 를 하나 내보내려 합니다. `kubectl get pdb` 로 보면 PodDisruptionBudget 은 분명히 걸려 있고 ALLOWED DISRUPTIONS 도 숫자로 나옵니다. 그런데 `sh /tmp/evict.sh Pod이름` (kubectl drain 이 Pod 마다 보내는 eviction 요청과 같습니다)을 실행하면 "너무 많은 요청" 같은 거부가 아니라 **오류**가 납니다.\n\n'
     '원인을 읽고 고쳐서 아래 두 가지가 모두 되게 하세요.\n\n'
     '- `catalog` 의 Pod 하나는 eviction 으로 내보낼 수 있다.\n'
     '- 그 직후에 두 번째 Pod 를 내보내려 하면 **거부**된다. (catalog 는 항상 2개 이상 떠 있어야 합니다. 보호를 통째로 없애면 안 됩니다.)\n\n'
     '`ledger` Deployment 와 그 PDB 는 건드리지 마세요. 채점은 실제로 eviction 을 보내 보므로 Pod 하나가 교체됩니다.',
     '오류 메시지를 끝까지 읽어 보세요. 문장이 하나의 Pod 에 대해 무엇이 둘이라고 말합니다. 어느 오브젝트가 이 Pod 를 고르는지는 `kubectl describe pdb` 의 Selector 와 `kubectl get pod --show-labels` 를 맞춰 보면 알 수 있습니다.',
     "kubectl get pdb\nkubectl get pod --show-labels\nkubectl describe pdb catalog-budget | grep -i selector\nkubectl describe pdb tier-budget | grep -i selector      # 같은 Pod 3개를 라벨 다른 방식으로 고른다\n"
     "sh /tmp/evict.sh $(kubectl get pod -l app=catalog -o name | head -n 1 | cut -d/ -f2)      # Error ... more than one PodDisruptionBudget (오류만 나고 Pod 는 그대로)\n"
     "kubectl delete pdb tier-budget\nkubectl wait pdb/catalog-budget --for=jsonpath='{.status.disruptionsAllowed}'=1 --timeout=30s\nkubectl get pdb      # catalog-budget 하나만 남아 ALLOWED DISRUPTIONS 1\n\n"
     "# eviction 하위 리소스는 한 Pod 에 PDB 가 둘 이상이면 어느 쪽을 따를지 정하지 못해 아예 거부한다. 같은 보호(최소 2개)를 두 번 적었으므로 하나만 남기면 된다. 둘 다 지우면 보호가 없어진다",
     S1, [chk('catalog Pod 하나를 eviction 으로 내보낼 수 있다', CAT_EV1),
          chk('곧바로 두 번째 Pod 를 내보내려 하면 거부된다', CAT_EV2),
          chk('ledger 와 catalog 의 Deployment, ledger 의 PDB 는 그대로다',
              '[ "$(kubectl -n "$NS" get pdb ledger-budget -o jsonpath=\'{.spec.minAvailable}\' 2>/dev/null)" = 1 ] && [ "$(kubectl -n "$NS" get deploy ledger -o jsonpath=\'{.spec.replicas}\' 2>/dev/null)" = 2 ] && '
              '[ "$(kubectl -n "$NS" get deploy catalog -o jsonpath=\'{.spec.replicas}\' 2>/dev/null)" = 3 ]')])

# ---------- 2. Job 의 Pod 를 지키는 PDB ----------
# reindex Job(Pod 4개, 끝나지 않는 작업, backoffLimit 50 — 채점이 Pod 를 내보내도 Job 이 실패하지 않게)에 minAvailable: 75% 인 PDB. Job 은 scale 하위 리소스가 없어 비율은 SyncFailed 다.
S2 = clean() + r'''
kubectl apply -n "$NS" -f - >/dev/null <<'EOF'
apiVersion: batch/v1
kind: Job
metadata: {name: reindex}
spec:
  completions: 4
  parallelism: 4
  backoffLimit: 50
  template:
    metadata: {labels: {app: reindex}}
    spec:
      restartPolicy: Never
      terminationGracePeriodSeconds: 1
      containers:
      - name: worker
        image: busybox:1.36
        command: ["sleep","7200"]
EOF
for i in $(seq 1 90); do [ "$(kubectl -n "$NS" get pods -l app=reindex --no-headers 2>/dev/null | awk '$2=="1/1" && $3=="Running"' | wc -l)" = 4 ] && break; sleep 1; done
kubectl apply -n "$NS" -f - >/dev/null <<'EOF'
apiVersion: policy/v1
kind: PodDisruptionBudget
metadata: {name: reindex-budget}
spec: {minAvailable: 75%, selector: {matchLabels: {app: reindex}}}
EOF
for i in $(seq 1 40); do [ "$(kubectl -n "$NS" get pdb reindex-budget -o jsonpath='{.status.conditions[?(@.type=="DisruptionAllowed")].reason}' 2>/dev/null)" = SyncFailed ] && break; sleep 1; done
''' + EVICT_SH + 'true'

# Job 의 Pod 는 내보내 버리면 Job 컨트롤러가 실패 재시도 지연(10초, 20초, 40초…)을 두고 다시 만든다(측정). 채점을 되풀이하면 Pod 가 모자란 채로 남으므로 이 과제는 실제로 내보내지 않고
# dryRun eviction(PDB 검사는 실제와 같게 거치고 Pod 와 예산은 그대로 둔다. 측정: 201 이어도 Pod 4개 유지, 허용 개수 1 유지)으로 시험한다.
EVDRY = r'''evd() { printf '{"apiVersion":"policy/v1","kind":"Eviction","metadata":{"name":"%s","namespace":"%s"},"deleteOptions":{"dryRun":["All"]}}' "$1" "$NS" | kubectl create --raw "/api/v1/namespaces/$NS/pods/$1/eviction" -f - 2>&1; }; '''
JOB_EV1 = (EVDRY + ONE +
           'for t in 1 2 3 4; do p=$(one app=reindex); [ -n "$p" ] || { sleep 1; continue; }; r=$(evd "$p"); '
           'case "$r" in *\'"code":201\'*) exit 0;; *) sleep 1;; esac; done; exit 1')
JOB_EV2 = ('for t in 1 2 3; do [ "$(kubectl -n "$NS" get pdb -o jsonpath=\'{.items[*].status.disruptionsAllowed}\' 2>/dev/null)" = 1 ] && exit 0; sleep 1; done; exit 1')
b.nt('Job 의 Pod 4개가 모두 Ready 인데 PDB 의 ALLOWED DISRUPTIONS 가 0 이다',
     'Job `reindex` 의 작업 Pod 4개 중 **3개는 항상 남아 있도록** PodDisruptionBudget `reindex-budget`(`minAvailable: 75%`)을 만들었습니다. 그런데 Pod 가 모두 Ready 인데도 `kubectl get pdb` 의 ALLOWED DISRUPTIONS 가 **0** 입니다. 이대로는 노드 점검 때 어느 Pod 도 내보낼 수 없습니다.\n\n'
     '원인을 읽고 고쳐서 아래 두 가지가 모두 되게 하세요. (`sh /tmp/evict.sh Pod이름` 으로 eviction 을 시험해 볼 수 있습니다.)\n\n'
     '- `reindex` 의 Pod 하나는 eviction 으로 내보낼 수 있다.\n'
     '- 한 번에 내보낼 수 있는 Pod 는 정확히 하나다. 즉 ALLOWED DISRUPTIONS 가 1 이다. (3개 이상은 항상 남아 있어야 합니다.)\n\n'
     'Job 은 건드리지 마세요(병렬 수·완료 수 그대로). 채점은 Pod 를 실제로 지우지 않고 확인만 하는 eviction(dry-run)을 보내 봅니다.',
     '`kubectl describe pdb reindex-budget` 의 Conditions 에 이유와 메시지가 적혀 있습니다. 비율뿐 아니라 `maxUnavailable: 1` 도 같은 SyncFailed 가 되니, Pod 를 직접 세는 정수 `minAvailable` 을 쓰세요. 비율로 적은 값을 계산하려면 컨트롤러가 "전체 Pod 수" 를 어디서 알아내야 하는지, 그 오브젝트가 무엇을 지원하는지 읽어 보세요.',
     "kubectl get pdb reindex-budget\nkubectl describe pdb reindex-budget | grep -A3 -i conditions     # SyncFailed ... does not implement the scale subresource\n"
     "kubectl patch pdb reindex-budget --type=merge -p '{\"spec\":{\"minAvailable\":3}}'\nkubectl wait pdb/reindex-budget --for=jsonpath='{.status.disruptionsAllowed}'=1 --timeout=30s\nkubectl get pdb reindex-budget      # ALLOWED DISRUPTIONS 1\n\n"
     "# 비율(%)이나 maxUnavailable 은 \"전체 Pod 수\"를 알아야 계산되는데, PDB 컨트롤러는 Pod 를 만든 상위 오브젝트(Deployment·StatefulSet 등 scale 하위 리소스가 있는 것)에서 그 수를 읽는다. Job 은 scale 하위 리소스가 없어 SyncFailed 가 된다. 정수 minAvailable 은 Pod 를 직접 세므로 Job 의 Pod 에도 쓸 수 있다",
     S2, [chk('Pod 하나를 eviction 으로 내보낼 수 있다', JOB_EV1),
          chk('한 번에 내보낼 수 있는 Pod 가 정확히 하나로 정해져 있다', JOB_EV2),
          chk('Job 은 그대로다 (병렬 4, 완료 4)',
              '[ "$(kubectl -n "$NS" get job reindex -o jsonpath=\'{.spec.parallelism} {.spec.completions}\' 2>/dev/null)" = "4 4" ]')])

# ---------- 3. 쌓인 CronJob 이 막은 Deployment 확장 ----------
# rebuild-index CronJob 은 겹침 정책이 기본(Allow)이고 마감이 없다. 지난밤부터 외부 호출에서 멈춘 실행 9개가 Pod 9개로 쌓여 pods 쿼터(12)를 storefront(3) 와 함께 다 채웠다.
# storefront 를 5개로 늘리려는 ReplicaSet 은 exceeded quota 로 막힌다. 실행 9개는 setup 이 kubectl create job --from 으로 만들어 둔다(예약을 기다리지 않는다).
S3 = clean() + '\n' + apply_docs(dep('storefront', 3, {'app': 'storefront'}), '''apiVersion: batch/v1
kind: CronJob
metadata: {name: rebuild-index}
spec:
  schedule: "10 4 * * *"
  jobTemplate:
    metadata: {labels: {app: rebuild-index}}
    spec:
      backoffLimit: 0
      template:
        metadata: {labels: {app: rebuild-index}}
        spec:
          restartPolicy: Never
          terminationGracePeriodSeconds: 1
          containers:
          - name: rebuild
            image: busybox:1.36
            command: ["sh","-c","echo rebuilding; sleep 7200"]
            resources: {requests: {cpu: 10m, memory: 16Mi}, limits: {cpu: 50m, memory: 32Mi}}
''') + r'''
kubectl -n "$NS" rollout status deploy/storefront --timeout=90s >/dev/null 2>&1
for i in 1 2 3 4 5 6 7 8 9; do kubectl -n "$NS" create job rebuild-index-2911300$i --from=cronjob/rebuild-index >/dev/null; done
for i in $(seq 1 60); do [ "$(kubectl -n "$NS" get pods --no-headers 2>/dev/null | awk '$3=="Running"' | wc -l)" = 12 ] && break; sleep 1; done
kubectl -n "$NS" scale deploy/storefront --replicas=5 >/dev/null
for i in $(seq 1 40); do kubectl -n "$NS" get rs -l app=storefront -o jsonpath='{.items[*].status.conditions[*].type}' 2>/dev/null | grep -q ReplicaFailure && break; sleep 1; done
true'''
b.nt('storefront 를 5개로 늘렸는데 3개에서 멈춘다: 네임스페이스에는 야간 작업 Pod 가 가득하다',
     '`storefront` Deployment 를 `kubectl scale` 로 **5개**로 늘렸는데 Pod 는 3개에서 더 늘지 않습니다. 같은 네임스페이스에는 CronJob `rebuild-index`(매일 04:10, 정상일 때는 **길어야 1분** 걸리는 색인 작업)가 있고, 지난밤부터 외부 호출에서 멈춘 실행들이 끝나지 않고 있습니다.\n\n'
     '아래를 모두 만족하게 고치세요.\n\n'
     '- `storefront` 가 5개 모두 Ready 다. (스케일을 되돌리지 않습니다.)\n'
     '- 멈춘 `rebuild-index` 실행(Job 과 Pod)은 모두 정리한다. CronJob 자체와 일정(매일 04:10)은 그대로 두고 멈추지도(suspend) 않는다.\n'
     '- 같은 일이 되풀이되지 않게 한다: 앞 실행이 끝나지 않았으면 새 실행을 겹쳐 시작하지 않고, 한 번의 실행은 정상 시간(1분)에 여유를 둔 뒤에는 강제로 끝나게 한다. 실행 시간 제한은 **90초 이상 30분 이하**로 정합니다.',
     '`kubectl describe quota` 의 Used 와 Hard 를 비교하고, `kubectl get pods` 에서 누가 자리를 차지하는지 보세요. 정리한 뒤에는 CronJob 의 `spec` 에서 겹침을 다루는 필드와 Job 전체의 시간 제한을 정하는 필드를 `kubectl explain cronjob.spec` 로 찾을 수 있습니다.',
     "kubectl describe quota | grep -i pods            # pods 12 / 12\nkubectl get pods -l app=rebuild-index           # 멈춘 실행 9개\nkubectl describe rs -l app=storefront | grep -i quota\n"
     "kubectl delete job -l app=rebuild-index          # 멈춘 실행(Job 과 그 Pod)을 한꺼번에 정리\n"
     "kubectl patch cronjob rebuild-index --type=merge -p '{\"spec\":{\"concurrencyPolicy\":\"Forbid\",\"jobTemplate\":{\"spec\":{\"activeDeadlineSeconds\":300}}}}'\n"
     "kubectl rollout status deploy/storefront --timeout=90s\nkubectl get deploy storefront\nkubectl get cronjob rebuild-index\n\n"
     "# Allow(기본)는 앞 실행이 끝나지 않아도 새 실행을 시작해 Pod 가 쌓인다. Forbid 는 건너뛰고 Replace 는 옛 실행을 지우고 새로 시작한다. activeDeadlineSeconds 는 Job 이 시작한 뒤 그 시간이 지나면 Pod 를 끝내고 Job 을 실패로 만든다",
     S3, [chk('storefront 5개가 모두 Ready 다',
              'for i in $(seq 1 10); do [ "$(kubectl -n "$NS" get deploy storefront -o jsonpath=\'{.spec.replicas} {.status.readyReplicas}\' 2>/dev/null)" = "5 5" ] && exit 0; sleep 1; done; exit 1'),
          chk('멈춘 실행의 Job 과 Pod 가 남아 있지 않다',
              '[ "$(kubectl -n "$NS" get pods -l app=rebuild-index --no-headers 2>/dev/null | wc -l)" = 0 ] && [ "$(kubectl -n "$NS" get jobs -l app=rebuild-index --no-headers 2>/dev/null | wc -l)" = 0 ]'),
          chk('앞 실행이 끝나지 않으면 새 실행이 겹쳐 시작하지 않는다',
              'c=$(kubectl -n "$NS" get cronjob rebuild-index -o jsonpath=\'{.spec.concurrencyPolicy}\' 2>/dev/null); [ "$c" = Forbid ] || [ "$c" = Replace ]'),
          chk('한 번의 실행에 시간 제한이 있다',
              'd=$(kubectl -n "$NS" get cronjob rebuild-index -o jsonpath=\'{.spec.jobTemplate.spec.activeDeadlineSeconds}\' 2>/dev/null); [ -n "$d" ] && [ "$d" -ge 90 ] && [ "$d" -le 1800 ]'),
          chk('CronJob 은 일정 그대로 켜져 있다',
              '[ "$(kubectl -n "$NS" get cronjob rebuild-index -o jsonpath=\'{.spec.schedule}|{.spec.suspend}\' 2>/dev/null)" = "10 4 * * *|" ] || [ "$(kubectl -n "$NS" get cronjob rebuild-index -o jsonpath=\'{.spec.schedule}|{.spec.suspend}\' 2>/dev/null)" = "10 4 * * *|false" ]')])

# ---------- 4. Job 전체에 걸리는 마감 ----------
# thumbs: Indexed 8칸을 한 번에 한 칸씩(parallelism 1) 돈다. 칸 하나는 sleep 3 이라 Pod 시작까지 5초쯤 걸려 마감 14초에는 두세 칸만 끝나고 DeadlineExceeded 로 실패한다.
S4 = clean() + r'''
cat > /tmp/thumbs.yaml <<'EOF'
apiVersion: batch/v1
kind: Job
metadata: {name: thumbs}
spec:
  completionMode: Indexed
  completions: 8
  parallelism: 1
  backoffLimit: 0
  activeDeadlineSeconds: 14
  template:
    spec:
      restartPolicy: Never
      terminationGracePeriodSeconds: 1
      containers:
      - name: thumb
        image: busybox:1.36
        command: ["sh","-c","sleep 3; echo \"thumb $JOB_COMPLETION_INDEX done\""]
EOF
kubectl apply -n "$NS" -f /tmp/thumbs.yaml >/dev/null
for i in $(seq 1 45); do [ "$(kubectl -n "$NS" get job thumbs -o jsonpath='{.status.conditions[?(@.type=="Failed")].status}' 2>/dev/null)" = True ] && break; sleep 1; done
true'''
SECS = r'''secs() { date -u -D '%Y-%m-%dT%H:%M:%SZ' -d "$1" +%s; }; '''
# 부하가 있을 때 로그·Pod 조회가 한 번 실패해도 통과할 수 있게 같은 검사를 최대 3번 시도한다(틀린 답은 3번 모두 실패한다). 본문은 서브셸에서 돌아 exit 가 그 시도만 끝낸다.
def rt(c): return 'for t in 1 2 3; do ( ' + c + ' ) && exit 0; sleep 1; done; exit 1'
b.nt('칸 하나는 3초인데 Job 이 시간 초과로 실패하고 일부 칸만 끝났다',
     '`/tmp/thumbs.yaml` 로 만든 Job `thumbs` 는 썸네일 8개를 **한 번에 한 칸씩** 만듭니다(칸 번호 0~7, 칸 하나는 3초쯤 걸립니다). 그런데 Job 이 실패로 끝났고 8칸 중 일부만 성공했습니다. 이 Job 이 왜 실패했는지 읽고, **8칸 모두 성공**하게 다시 돌리세요.\n\n'
     '- 칸 하나가 하는 일(명령)과 칸 수(8)는 바꾸지 않습니다. 칸마다 걸리는 시간을 줄여서는 안 됩니다.\n'
     '- 멈춘 Pod 를 막는 시간 제한은 남겨 두되(없애지 않습니다) 8칸이 실제로 끝나는 데 충분해야 합니다. 시간 제한은 600초 이하로 정합니다.\n'
     '- 이미 끝난 Job 은 고쳐서 되살릴 수 없습니다. 같은 이름 `thumbs` 로 다시 만들어 끝까지 성공시키세요.',
     '`kubectl describe job thumbs` 의 Conditions 와 `kubectl get job thumbs -o yaml` 의 status 에서 몇 칸이 끝났고 왜 멈췄는지 읽어 보세요. 시간 제한이 "Pod 하나" 가 아니라 무엇에 걸리는지, 칸을 한 번에 몇 개씩 돌리는지와 함께 계산해 보면 됩니다.',
     "kubectl get job thumbs\nkubectl get job thumbs -o jsonpath='{.status.conditions[*].reason}{\"\\n\"}{.status.completedIndexes}{\"\\n\"}'      # DeadlineExceeded, 끝난 칸 0-1 처럼 일부\n"
     "kubectl delete job thumbs\nsed -i -e 's/parallelism: 1/parallelism: 4/' -e 's/activeDeadlineSeconds: 14/activeDeadlineSeconds: 300/' /tmp/thumbs.yaml\nkubectl apply -f /tmp/thumbs.yaml\n"
     "kubectl wait --for=condition=complete job/thumbs --timeout=120s\nkubectl get job thumbs\nkubectl logs -l job-name=thumbs --tail=1\n\n"
     "# activeDeadlineSeconds 는 Job 이 시작한 뒤 Job 전체에 걸리는 시간이다. 한 번에 한 칸씩 8칸을 돌면 칸당 7초쯤(Pod 시작 포함)씩 걸려 병렬 1 이면 55초 가까이 필요하므로 14초에서 끊긴다. 병렬 수를 올려 몇 번에 나눠 돌지 줄이거나 시간 제한을 늘리면 된다",
     S4, [chk('Job thumbs 가 Complete 이고 칸 8개가 모두 성공했다',
              rt('[ "$(kubectl -n "$NS" get job thumbs -o jsonpath=\'{.status.conditions[?(@.type=="Complete")].status} {.status.completedIndexes} {.spec.completions} {.spec.completionMode}\' 2>/dev/null)" = "True 0-7 8 Indexed" ]')),
          chk('칸마다 완료 줄이 한 번씩 남아 있다',
              rt('u=$(kubectl -n "$NS" get job thumbs -o jsonpath=\'{.metadata.uid}\' 2>/dev/null); [ -n "$u" ] || exit 1; kubectl -n "$NS" logs -l batch.kubernetes.io/controller-uid=$u --tail=3 > /tmp/.s819_thumbs 2>/dev/null; r=0; for i in 0 1 2 3 4 5 6 7; do [ "$(grep -cx "thumb $i done" /tmp/.s819_thumbs)" = 1 ] || r=1; done; rm -f /tmp/.s819_thumbs; exit $r')),
          chk('칸 하나가 하는 일의 시간을 줄이지 않았다',
              rt(SECS + 'u=$(kubectl -n "$NS" get job thumbs -o jsonpath=\'{.metadata.uid}\' 2>/dev/null); [ -n "$u" ] || exit 1; n=0; for t in $(kubectl -n "$NS" get pods -l batch.kubernetes.io/controller-uid=$u -o jsonpath=\'{range .items[*]}{.status.containerStatuses[0].state.terminated.startedAt},{.status.containerStatuses[0].state.terminated.finishedAt}{"\\n"}{end}\' 2>/dev/null); do '
              'a=$(secs "${t%,*}"); z=$(secs "${t#*,}"); [ $((z-a)) -ge 3 ] || exit 1; n=$((n+1)); done; [ "$n" = 8 ]')),
          chk('시간 제한은 남아 있다',
              'd=$(kubectl -n "$NS" get job thumbs -o jsonpath=\'{.spec.activeDeadlineSeconds}\' 2>/dev/null); [ -n "$d" ] && [ "$d" -ge 1 ] && [ "$d" -le 600 ]')])

# ---------- 5. 점검으로 쫓겨난 Pod 가 Job 을 실패시킨다 ----------
# etl-nightly(backoffLimit 0, 끝나지 않는 긴 작업)로 만든 Job 의 Pod 를 setup 이 eviction 으로 내보내 etl-nightly-manual 을 Failed(BackoffLimitExceeded)로 만들어 둔다.
# 채점은 CronJob 에서 새 Job(probe)을 만들어 Pod 가 뜨면 실제로 eviction 을 보내 본다(측정: podFailurePolicy 의 Ignore + DisruptionTarget 이면 실패 횟수에 세지 않고, Never/OnFailure·backoffLimit 0 에서는 곧바로 Failed 가 된다).
S5 = clean() + '\n' + EVF + RDY + ONE + r'''
kubectl apply -n "$NS" -f - >/dev/null <<'EOF'
apiVersion: batch/v1
kind: CronJob
metadata: {name: etl-nightly}
spec:
  schedule: "30 2 * * *"
  jobTemplate:
    spec:
      backoffLimit: 0
      template:
        metadata: {labels: {app: etl-nightly}}
        spec:
          restartPolicy: Never
          terminationGracePeriodSeconds: 1
          containers:
          - name: etl
            image: busybox:1.36
            command: ["sh","-c","echo loading; sleep 7200"]
EOF
kubectl -n "$NS" create job etl-nightly-manual --from=cronjob/etl-nightly >/dev/null
rdy job-name=etl-nightly-manual 1 30
p=$(one job-name=etl-nightly-manual); [ -n "$p" ] && ev "$p" >/dev/null
for i in $(seq 1 30); do [ "$(kubectl -n "$NS" get job etl-nightly-manual -o jsonpath='{.status.conditions[?(@.type=="Failed")].status}' 2>/dev/null)" = True ] && break; sleep 1; done
''' + EVICT_SH + 'true'
PROBE = (EVF + RDY + ONE +
         't=probe$(date +%s); kubectl -n "$NS" create job $t --from=cronjob/etl-nightly >/dev/null 2>&1 || exit 1; '
         'fin() { kubectl -n "$NS" delete job $t --wait=false >/dev/null 2>&1; }; trap fin EXIT; '
         'rdy job-name=$t 1 7 || exit 1; p=$(one job-name=$t); [ -n "$p" ] || exit 1; r=$(ev "$p"); case "$r" in *\'"code":201\'*) ;; *) exit 1;; esac; '
         'for i in 1 2 3 4 5; do sleep 1; o=$(kubectl -n "$NS" get job $t -o jsonpath=\'{.status.failed}|{.status.conditions[*].type}\' 2>/dev/null); '
         'case "$o" in "|"|"|Complete"*) ;; *) exit 1;; esac; done; exit 0')
b.nt('점검 때문에 Pod 가 쫓겨나면 야간 작업이 재시도 없이 바로 실패한다',
     'CronJob `etl-nightly`(매일 02:30)가 만든 Job 이 어젯밤 노드 점검 중에 **바로 Failed** 가 됐습니다. 재현용으로 같은 방식으로 돌린 Job `etl-nightly-manual` 이 남아 있습니다. 이 작업은 진짜 오류가 나면 재시도하지 않고 바로 실패해야 하므로 `backoffLimit: 0` 이고, 이 값은 **그대로 두어야 합니다**.\n\n'
     '고쳐서, **점검(eviction)으로 Pod 가 쫓겨난 것은 실패 횟수에 세지 않고** Job 이 새 Pod 로 이어서 돌게 하세요. 진짜 실패는 여전히 한 번에 실패여야 합니다. `sh /tmp/evict.sh Pod이름` 으로 eviction 을 시험해 볼 수 있습니다.\n\n'
     '채점은 CronJob 에서 새 Job 을 만들어 그 Pod 를 실제로 내보내 봅니다. (이미 실패한 `etl-nightly-manual` 은 고칠 수 없으니 그대로 두어도 됩니다.)',
     '`kubectl explain job.spec` 에서 Pod 가 실패했을 때 어떻게 셀지 정하는 필드(podFailurePolicy)를 찾아보세요. 쫓겨난 Pod 는 종료 코드가 아니라 Pod 의 조건(conditions)에 DisruptionTarget 이라는 흔적이 남으므로, onPodConditions 로 Pod conditions 를 보고 가려내는 규칙을 씁니다. 그 필드는 CronJob 이 아니라 Job 틀(`jobTemplate`) 안에 넣습니다.',
     "kubectl patch cronjob etl-nightly --type=merge -p '{\"spec\":{\"jobTemplate\":{\"spec\":{\"podFailurePolicy\":{\"rules\":[{\"action\":\"Ignore\",\"onPodConditions\":[{\"type\":\"DisruptionTarget\",\"status\":\"True\"}]}]}}}}}'\n"
     "kubectl get cronjob etl-nightly -o jsonpath='{.spec.jobTemplate.spec.podFailurePolicy}{\"\\n\"}'\n"
     "kubectl get job etl-nightly-manual                       # Failed\nkubectl get job etl-nightly-manual -o jsonpath='{.status.conditions[*].reason}{\"\\n\"}'      # BackoffLimitExceeded\n"
     "kubectl explain job.spec.podFailurePolicy.rules.onPodConditions | head -n 12\n"
     "# (선택) 시험: 새 Job 을 만들고 Pod 를 내보내도 Job 이 실패하지 않는다\nkubectl create job etl-try --from=cronjob/etl-nightly\nkubectl wait --for=condition=ready pod -l job-name=etl-try --timeout=60s\nsh /tmp/evict.sh $(kubectl get pod -l job-name=etl-try -o name | cut -d/ -f2)\nsleep 5; kubectl get job etl-try      # failed 가 비어 있고 Running\nkubectl delete job etl-try\n\n"
     "# eviction 으로 쫓겨난 Pod 에는 DisruptionTarget 조건이 붙는다. Ignore 규칙은 그런 Pod 를 backoffLimit 에 세지 않고 새 Pod 로 대체한다. 같은 규칙에 onExitCodes 를 쓰면 종료 코드로만 가를 수 있어 점검으로 인한 종료와 앱 오류를 구분하지 못한다",
     S5, [chk('점검으로 내보낸 Pod 는 Job 의 실패로 세지 않는다 (CronJob 에서 만든 새 Job 으로 시험)', PROBE),
          chk('실패 횟수에 세지 않을 Pod 를 가려내는 규칙이 걸려 있다',
              '[ "$(kubectl -n "$NS" get cronjob etl-nightly -o jsonpath=\'{.spec.jobTemplate.spec.podFailurePolicy.rules[?(@.action=="Ignore")].onPodConditions[*].type}\' 2>/dev/null)" = DisruptionTarget ]'),
          chk('진짜 실패는 재시도하지 않는다 (backoffLimit 0)',
              '[ "$(kubectl -n "$NS" get cronjob etl-nightly -o jsonpath=\'{.spec.jobTemplate.spec.backoffLimit}\' 2>/dev/null)" = 0 ]')])

# ---------- 6. 수동 실행이 예약 실행과 겹칠 때 ----------
# settle-accounts(Forbid)는 정산을 돈다. 한 번 도는 시간은 ConfigMap settle-tuning 의 PAUSE 초(기본 1)라서 채점이 "오래 도는 실행"을 만들 수 있다.
# kubectl create job --from 으로 만든 Job 은 Forbid 를 받지 않고 CronJob 의 status.active 에도 들어가지 않는다(측정: UnexpectedJob 이벤트, status {}).
# 그래서 진행 중인 실행을 Job 쪽에서 읽어 거부하는 /tmp/run-now.sh 를 쓰게 한다.
S6 = clean() + '\n' + r'''
kubectl -n "$NS" create cm settle-tuning --from-literal=PAUSE=1 >/dev/null
kubectl apply -n "$NS" -f - >/dev/null <<'EOF'
apiVersion: batch/v1
kind: CronJob
metadata: {name: settle-accounts}
spec:
  schedule: "5 4 * * *"
  concurrencyPolicy: Forbid
  jobTemplate:
    metadata: {labels: {app: settle-accounts}}
    spec:
      template:
        metadata: {labels: {app: settle-accounts}}
        spec:
          restartPolicy: Never
          terminationGracePeriodSeconds: 1
          containers:
          - name: settle
            image: busybox:1.36
            command: ["sh","-c","sleep \"$PAUSE\"; echo \"settled $(date +%s)\""]
            env:
            - name: PAUSE
              valueFrom: {configMapKeyRef: {name: settle-tuning, key: PAUSE}}
EOF
kubectl -n "$NS" create job settle-accounts-2911270400 --from=cronjob/settle-accounts >/dev/null
for i in $(seq 1 30); do [ "$(kubectl -n "$NS" get job settle-accounts-2911270400 -o jsonpath='{.status.conditions[?(@.type=="Complete")].status}' 2>/dev/null)" = True ] && break; sleep 1; done
true'''
JOBS = 'kubectl -n "$NS" get jobs -l app=settle-accounts -o name 2>/dev/null | sort'
RUNNOW_A = (
    't=$(date +%s); h=settle-accounts-hold$t; : > /tmp/.s819_before; '
    'fin() { kubectl -n "$NS" delete job $h --wait=false >/dev/null 2>&1; ' + JOBS + ' > /tmp/.s819_now; '
    'for j in $(comm -13 /tmp/.s819_before /tmp/.s819_now); do kubectl -n "$NS" delete $j --wait=false >/dev/null 2>&1; done; '
    'kubectl -n "$NS" patch cm settle-tuning -p \'{"data":{"PAUSE":"1"}}\' >/dev/null 2>&1; rm -f /tmp/.s819_before /tmp/.s819_now /tmp/.s819_out; }; trap fin EXIT; '
    '[ -s /tmp/run-now.sh ] || exit 1; '
    'kubectl -n "$NS" patch cm settle-tuning -p \'{"data":{"PAUSE":"40"}}\' >/dev/null 2>&1 || exit 1; '
    'kubectl -n "$NS" create job $h --from=cronjob/settle-accounts >/dev/null 2>&1 || exit 1; '
    + RDY + 'rdy job-name=$h 1 8; for i in 1 2 3 4 5; do [ "$(kubectl -n "$NS" get job $h -o jsonpath=\'{.status.active}\' 2>/dev/null)" = 1 ] && break; sleep 1; done; ' + JOBS + ' > /tmp/.s819_before; '
    'timeout 5 sh /tmp/run-now.sh > /tmp/.s819_out 2>&1; rc=$?; ' + JOBS + ' > /tmp/.s819_now; '
    '[ "$rc" != 0 ] && [ "$rc" != 124 ] && cmp -s /tmp/.s819_before /tmp/.s819_now')
RUNNOW_B = (
    'for i in 1 2 3 4 5 6; do [ -z "$(kubectl -n "$NS" get jobs -l app=settle-accounts -o jsonpath=\'{range .items[*]}{.status.active}{end}\' 2>/dev/null)" ] && break; sleep 1; done; '
    + JOBS + ' > /tmp/.s819_before; s=$(date +%s); '
    'fin() { rm -f /tmp/.s819_before /tmp/.s819_now /tmp/.s819_out; }; trap fin EXIT; [ -s /tmp/run-now.sh ] || exit 1; '
    'timeout 11 sh /tmp/run-now.sh > /tmp/.s819_out 2>&1; rc=$?; ' + JOBS + ' > /tmp/.s819_now; '
    '[ "$rc" = 0 ] && [ "$(comm -13 /tmp/.s819_before /tmp/.s819_now | wc -l)" = 1 ] && '
    'e=$(sed -n \'s/^settled \\([0-9][0-9]*\\)$/\\1/p\' /tmp/.s819_out | tail -n 1) && [ -n "$e" ] && [ "$e" -ge "$s" ] && [ "$e" -le $((s+11)) ] && '
    '[ "$(kubectl -n "$NS" get $(comm -13 /tmp/.s819_before /tmp/.s819_now) -o jsonpath=\'{.status.conditions[?(@.type=="Complete")].status}\' 2>/dev/null)" = True ]')
b.nt('Forbid 로 막아 둔 정산 CronJob 이 수동 실행과 겹쳐 같은 정산이 동시에 두 번 돈다',
     'CronJob `settle-accounts`(매일 04:05, `concurrencyPolicy: Forbid`)는 정산을 돌립니다. 운영자가 급할 때 `kubectl create job 이름 --from=cronjob/settle-accounts` 로 손으로 돌리는데, 어제는 예약 실행이 도는 중에 수동 실행이 겹쳐 **같은 정산이 동시에 두 번** 돌았습니다. Forbid 를 걸어 뒀는데도 그랬습니다. (한 번 도는 시간은 ConfigMap `settle-tuning` 의 `PAUSE` 초로 줄여 둔 연습용 값입니다.)\n\n'
     '손으로 돌릴 때 쓰는 스크립트 `/tmp/run-now.sh` 를 만드세요. 이름 그대로 `sh /tmp/run-now.sh` 로 부릅니다.\n\n'
     '- `settle-accounts` 의 실행이 **진행 중**이면(예약이든 수동이든) 새 Job 을 만들지 않고, 이유를 한 줄 출력한 뒤 **0 이 아닌 종료 코드**로 끝낸다.\n'
     '- 진행 중인 것이 없으면(과거에 끝난 Job 이 남아 있어도 상관없다) Job 을 하나 만들어 끝날 때까지 기다리고, 그 Job 의 로그(`settled 숫자` 줄)를 출력한 뒤 종료 코드 0 으로 끝난다.\n\n'
     '뼈대 예시: `busy=$(진행 중인 Job 이름을 뽑는 명령)`, `if [ -n "$busy" ]; then echo 메시지; exit 1; fi`, 그다음 Job 만들기 → 기다리기 → 로그 출력.\n\n'
     '채점은 일부러 오래 도는 실행을 하나 만들어 두고 스크립트를 부른 다음, 끝난 상태에서 다시 부릅니다.',
     '진행 중인 Job 은 `kubectl get jobs -l app=settle-accounts` 의 ACTIVE 열(또는 `.status.active`)로 알 수 있습니다. `kubectl describe cronjob settle-accounts` 의 Events 와 `kubectl get cronjob settle-accounts -o yaml` 의 status 를 손으로 만든 Job 이 돌 때 비교해 보세요. 진행 중인지는 CronJob 이 아니라 Job 의 상태에서 읽는 편이 확실합니다. 이 CronJob 의 Job 들은 모두 같은 라벨을 가집니다.',
     "kubectl create job settle-accounts-try --from=cronjob/settle-accounts\nkubectl get cronjob settle-accounts -o jsonpath='{.status}{\"\\n\"}'      # 수동으로 만든 Job 은 active 목록에 들어가지 않는다\nkubectl describe cronjob settle-accounts | tail -n 4                      # UnexpectedJob: 컨트롤러가 만들지 않은 Job\nkubectl wait --for=condition=complete job/settle-accounts-try --timeout=60s\n"
     "kubectl get jobs -l app=settle-accounts -o jsonpath='{range .items[*]}{.metadata.name} {.status.active}{\"\\n\"}{end}'\n\n"
     "cat > /tmp/run-now.sh <<'EOF'\n#!/bin/sh\nbusy=$(kubectl get jobs -l app=settle-accounts -o jsonpath='{range .items[*]}{.metadata.name} {.status.active}{\"\\n\"}{end}' | awk 'NF==2 && $2>0 {print $1}')\n"
     "if [ -n \"$busy\" ]; then echo \"이미 진행 중인 실행이 있습니다: $busy\" >&2; exit 1; fi\nname=settle-accounts-manual-$(date +%s)\nkubectl create job \"$name\" --from=cronjob/settle-accounts >/dev/null\n"
     "kubectl wait --for=condition=complete \"job/$name\" --timeout=60s >/dev/null || exit 1\nkubectl logs \"job/$name\"\nEOF\nsh /tmp/run-now.sh\n\n"
     "# create job --from 은 CronJob 의 Job 틀로 Job 을 만들 뿐 CronJob 의 일정 로직을 거치지 않는다. 그래서 Forbid 도 status.active 도 이 Job 을 모른다(UnexpectedJob 이벤트). 진행 중인지는 Job 의 status.active(Pod 가 있는 동안 1)로 직접 읽는다",
     S6, [chk('진행 중인 실행이 있으면 새 Job 을 만들지 않고 0 이 아닌 코드로 끝난다', RUNNOW_A),
          chk('진행 중인 것이 없으면 Job 을 하나 만들어 끝까지 기다려 로그를 보여 주고 0 으로 끝난다', RUNNOW_B)])

# ---------- 퀴즈 ----------
b.choice('같은 50% 라도 minAvailable 과 maxUnavailable 은 허용 개수가 다르다',
         'Pod 가 5개이고 모두 Ready 인 Deployment 두 개가 있습니다. `a` 에는 `minAvailable: 50%` 인 PodDisruptionBudget 을, `b` 에는 `maxUnavailable: 50%` 인 PodDisruptionBudget 을 걸었습니다. 각 PDB 의 ALLOWED DISRUPTIONS(지금 동시에 내보낼 수 있는 Pod 수)는 얼마일까요?',
         '비율은 정수가 아니라서 올림이나 내림으로 정해야 합니다. 비율이 "남아야 하는 수" 에 붙는 경우와 "내려가도 되는 수" 에 붙는 경우를 따로 계산해 보세요.',
         ['a 는 2개, b 는 3개 (서로 다르다)', 'a 는 3개, b 는 2개 (서로 다르다)', '둘 다 2개 (5 의 절반 2.5 를 내림)', '둘 다 3개 (5 의 절반 2.5 를 올림)'], 0,
         '두 비율 모두 올림으로 계산합니다(실제 클러스터에서 측정). `minAvailable: 50%` 는 5 의 절반 2.5 를 올려 **3개는 남아야** 하므로 desiredHealthy 가 3, 내보낼 수 있는 수는 2 입니다. `maxUnavailable: 50%` 는 2.5 를 올려 **3개까지 내려가도** 되므로 desiredHealthy 가 2, 내보낼 수 있는 수는 3 입니다. 같은 50% 라도 어느 쪽에 붙였는지에 따라 보호 정도가 다르고, Pod 수가 홀수이면 차이가 납니다.')
b.choice('이력 한도가 1 인 CronJob 에서 손으로 만든 Job 은 얼마나 남을까',
         'CronJob `report` 의 `successfulJobsHistoryLimit` 은 1 이고 일정은 매일 새벽이라 오늘은 아직 예약 실행 전입니다. 운영자가 `kubectl create job r1 --from=cronjob/report` 처럼 `r1`, `r2`, `r3`, `r4` 를 하나씩 끝나기를 기다리며 차례로 만들었고 모두 성공으로 끝났습니다. 잠시 뒤 `kubectl get jobs` 에는 무엇이 남아 있을까요?',
         '손으로 만든 Job 이 CronJob 과 어떤 관계로 만들어지는지(`kubectl get job r1 -o yaml` 의 metadata)를 떠올려 보세요.',
         ['r4 하나만 남는다 (수동 Job 도 한도를 따른다)', 'r1~r4 네 개가 모두 남는다 (한도는 예약 실행만 센다)', 'r1 하나만 남는다 (먼저 끝난 Job 부터 보존한다)', 'r3 와 r4 두 개가 남는다 (최근 두 개를 유지한다)'], 0,
         'CronJob 에서 `create job --from` 으로 만든 Job 은 그 CronJob 을 owner 로 가지므로 이력 정리 대상입니다. 측정 결과 r1~r3 는 지워지고 최근 것 r4 만 남았습니다. 다만 같은 Job 이 CronJob 의 `status.active` 목록에는 들어가지 않아 `concurrencyPolicy: Forbid` 는 받지 않습니다(`kubectl describe cronjob` 의 UnexpectedJob 이벤트). 실패한 수동 Job 은 `failedJobsHistoryLimit` 을 따르므로, 원인을 읽어야 하는 Job 은 이력 한도를 넉넉히 두거나 지우기 전에 로그를 저장해 둡니다.')
b.fill('PDB 가 지금 더 내보내도 된다고 계산한 수 읽기',
       'PodDisruptionBudget `catalog-budget` 이 "지금 동시에 더 내보내도 되는 Pod 수" 를 상태(status)에 계산해 둡니다. `kubectl get pdb` 의 ALLOWED DISRUPTIONS 열과 같은 값입니다. 이 값이 0 이면 eviction 은 거부됩니다. 빈칸에는 status 필드 이름이 들어갑니다.',
       '`kubectl get pdb -o yaml` 의 status 에 숫자 필드가 여럿 있습니다. 그중 "허용" 에 해당하는 것을 고르세요.',
       "kubectl get pdb catalog-budget -o jsonpath='{.status.{0}}'", ['disruptionsAllowed', 'currentHealthy', 'desiredHealthy', 'expectedPods', 'observedGeneration'], [0],
       '`disruptionsAllowed` 가 지금 더 내보낼 수 있는 Pod 수이고 `kubectl get pdb` 의 ALLOWED DISRUPTIONS 열입니다. `currentHealthy` 는 지금 건강한(Ready) Pod 수, `desiredHealthy` 는 PDB 가 지켜야 하는 최소 수, `expectedPods` 는 PDB 가 보호하는 전체 Pod 수입니다. 대략 `disruptionsAllowed = currentHealthy - desiredHealthy` 이고 0 보다 작아지지는 않습니다.')
_o = ['kubectl get pdb 로 ALLOWED DISRUPTIONS 가 1 이상인지 본다',
      'Pod 하나를 eviction 으로 내보낸다',
      '대신 뜬 새 Pod 가 Ready 가 될 때까지 기다린다',
      'ALLOWED DISRUPTIONS 가 다시 1 이상으로 돌아왔는지 본다',
      '다음 Pod 를 eviction 으로 내보낸다']
_shuf = [3, 0, 4, 1, 2]
b.order('PDB 를 지키며 Deployment 의 Pod 를 하나씩 점검용으로 내보내는 순서',
        'Pod 3개짜리 Deployment 에 `maxUnavailable: 1` 인 PDB 가 걸려 있습니다. 점검을 위해 Pod 를 **두 개 연달아** 내보내려 합니다. 다음 규칙에 맞게 배열하세요.\n\n'
        '- 첫 요청 전에 허용 상태를 먼저 본다.\n'
        '- 허용 개수는 내보낸 Pod 를 대신할 새 Pod 가 Ready 가 된 뒤에야 회복된다.\n'
        '- 두 번째 요청은 허용 개수가 회복된 것을 확인한 뒤에 보낸다.',
        '요청을 보내기 전에 여유가 있는지 보고, 요청을 보낸 뒤에는 여유가 돌아오기를 기다렸다가 다음으로 넘어갑니다. 규칙 문장에 각 단계가 어디에 놓이는지 적혀 있습니다.',
        [_o[i] for i in _shuf], [_shuf.index(i) for i in range(5)],
        '허용 개수를 확인하고, eviction 으로 Pod 하나를 내보냅니다. 내보낸 Pod 를 대신할 새 Pod 가 생겨 Ready 가 될 때까지 기다린 뒤에야 허용 개수가 회복되므로, 회복을 확인한 다음 두 번째 Pod 를 내보냅니다. 기다리지 않고 두 번째를 보내면 PDB 가 거부(429)하고, 허용 개수를 확인하지 않으면 거부된 이유를 알 수 없습니다. 이 방식이 `kubectl drain` 이 Pod 마다 되풀이하는 일입니다.')

b.advanced = True

# 뼈대에서 핵심 줄만 채우기 (skel_sol.py)
from skel_sol import skel
skel(b, {
    6: dict(file='/tmp/run-now.sh', runs=['sh /tmp/run-now.sh'], desc=[('손으로 돌릴 때 쓰는 스크립트 `/tmp/run-now.sh` 를 만드세요.', '손으로 돌릴 때 쓰는 스크립트 `/tmp/run-now.sh` 를 완성하세요.'), ('뼈대 예시: `busy=$(진행 중인 Job 이름을 뽑는 명령)`, `if [ -n "$busy" ]; then echo 메시지; exit 1; fi`, 그다음 Job 만들기 → 기다리기 → 로그 출력.\n\n', '')], end='create job --from 은 CronJob 의 Job 틀로 Job 을 만들 뿐 CronJob 의 일정 로직을 거치지 않는다. 그래서 Forbid 도 status.active 도 이 Job 을 모른다(kubectl describe cronjob 의 UnexpectedJob 이벤트). 진행 중인지는 Job 의 status.active 로 직접 읽는다', code=r'''
#!/bin/sh
# 정산을 손으로 한 번 돌린다. 이미 도는 것이 있으면 만들지 않는다
#[ 지금 도는 Job 의 이름을 busy 에 담는다. 이 CronJob 의 Job 은 모두 라벨 app=settle-accounts 를 갖고, 도는 동안 .status.active 가 1 이다
#> CronJob 이 아니라 Job 의 상태를 본다. 손으로 만든 Job 은 CronJob 의 active 목록에 들어가지 않는다. jsonpath 의 ?( ) 는 조건에 맞는 항목만 고른다
#| busy=
busy=$(kubectl get jobs -l app=settle-accounts -o jsonpath='{.items[?(@.status.active==1)].metadata.name}')
#]
if [ -n "$busy" ]; then
  echo "이미 진행 중인 실행이 있습니다: $busy"
  exit 1
fi

name=settle-accounts-manual-$(date +%s)
#[ CronJob settle-accounts 를 틀로 삼아 이름이 $name 인 Job 을 만든다 (출력은 >/dev/null 로 버린다)
#> --from 은 CronJob 의 Job 틀을 그대로 가져와 지금 바로 돌린다
kubectl create job "$name" --from=cronjob/settle-accounts >/dev/null
#]
kubectl wait --for=condition=complete "job/$name" --timeout=60s >/dev/null || exit 1
kubectl logs "job/$name"
'''),
})

if __name__ == '__main__':
    preview(b)
