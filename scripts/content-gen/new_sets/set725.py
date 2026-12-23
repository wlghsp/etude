import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 725: 자원·kubectl 도구·Job·Service 심화 4 (단원 62). 앞 세트: 170/299(자원), 174/300(편집·조회), 178/301(Job), 182/302(로그), 186/303(Service), 484·492·500·653·671·702(같은 단원 손연습).
# 비교한 기존 k8s 터미널 세트(DB 전체 + set64x~72x 파일 제목·퀴즈 대조): 351(requests·limits 설정·QoS·쿼터 Used·쿼터 때문에 일부만 뜨는 Deployment), 714(4개 중 3개만 뜨는 Deployment·Service 개수 쿼터),
#   653(Pod 요청량 합산), 720(emptyDir 한도로 쫓겨난 Pod), 339/23(OOMKilled), 487(logs -l --prefix), 233/493(Job 만들기·Indexed 번호·backoffLimit), 645/653(wait --for=condition=failed 를 결과를 아는 Job 에 쓴 것),
#   194·211(replace 의 Conflict 는 선택형만), 422(SRV 레코드 이름 형식은 선택형만), 489/499/701(이름 있는 포트·NodePort), 634 이후 형제 세트(702 Indexed Job DNS·671 can-i 등).
# 새 점(DB·set6xx/7xx 의 solution/title 에서 cpu.max·nr_throttled·kubectl plugin·kuberc·max-log-requests·SRV 질의·has been modified 실습 검색 결과 0건):
#   ① 컨테이너 안 cgroup 파일에서 CPU 한도(마이크로초)와 스로틀링 횟수(nr_throttled)를 읽기 (170/299 는 개념 선택형뿐, 351 은 spec 으로 읽기)
#   ② initContainer 의 큰 요청이 Pod 전체의 요청량을 정해 쿼터에 걸리는 Deployment (351/714 는 앱 컨테이너 합·개수 문제; 유효 요청량 = max(init 중 최대, 앱 합) 규칙은 처음)
#   ③ kubectl 플러그인 만들기: kubectl-<이름> 규칙(밑줄이 대시로), PATH, plugin list (kubectl 확장은 처음)
#   ④ 오래된 resourceVersion 의 파일로 replace 가 Conflict 로 막혔을 때 동료의 변경을 지키며 반영 (499 는 불변 필드 --force; 194 는 선택형)
#   ⑤ Job 여러 칸의 로그 모으기: logs job/이름 은 Pod 하나만, -l 은 Pod 마다 기본 10줄만 (487 은 Deployment Pod 의 --prefix 보기)
#   ⑥ 성공이든 실패든 끝나는 쪽을 기다리는 스크립트: wait 의 여러 --for 는 AND 라서 실패한 Job 에서 끝나지 않는다 (653/645 는 결과를 미리 아는 Job 에 하나씩)
#   ⑦ 이름 붙은 포트의 SRV 레코드를 Pod 안에서 질의해 읽기 (422 는 이름 형식 선택형, 489/499 는 포트 이름으로 연결)
# 제외한 후보: pods/resize 로 제자리 자원 변경(edit 역할은 get 이 없어 kubectl patch --subresource 가 Forbidden), NodePort 고정 번호(클러스터 전체에서 공유돼 학습자끼리 충돌),
#   kubectl top(metrics 가 아직 없음), Endpoints 직접 만들기(edit 역할은 Endpoints 를 만들 수 없음).
# 샌드박스 사실: 이미지는 busybox:1.36 만 쓴다(SRV 질의는 1.36 이상의 nslookup 이 된다. 최신 태그가 아닌 1.28 은 -type 옵션이 없다). cgroup 파일은 v2(cpu.max·cpu.stat)·v1(cpu.cfs_quota_us) 둘 다 읽는다.
#   nr_periods 는 놀고 있어도 1초에 한 번쯤 늘어서 채점에 쓰지 않고, nr_throttled 만 일이 끝난 뒤 멈춘다. busybox date 는 %N 을 지원하지 않아 uuid 를 쓴다.
# 쿼터(pods 12, requests.cpu 2 …)에 걸리는 과제가 있어 매 setup 이 앞 워크로드를 모두 치우고 Pod 가 사라질 때까지 기다린다. 실습은 $NS 네임스페이스.

DOCS = [{"title": "kubectl 플러그인", "url": "https://kubernetes.io/docs/tasks/extend-kubectl/kubectl-plugins/"},
        {"title": "Pod 의 자원 계산 (init 컨테이너)", "url": "https://kubernetes.io/docs/concepts/workloads/pods/init-containers/#resource-sharing-within-containers"},
        {"title": "컨테이너 자원 관리 (CPU 한도·스로틀링)", "url": "https://kubernetes.io/docs/concepts/configuration/manage-resources-containers/"},
        {"title": "Job", "url": "https://kubernetes.io/docs/concepts/workloads/controllers/job/"},
        {"title": "kubectl logs", "url": "https://kubernetes.io/docs/reference/kubectl/generated/kubectl_logs/"},
        {"title": "Service 의 DNS (SRV 레코드)", "url": "https://kubernetes.io/docs/concepts/services-networking/dns-pod-service/#srv-records"}]

b = SetBuilder(725, 'kubectl 도구·Job·자원·Service 손연습 4: cgroup 스로틀링 읽기, init 컨테이너와 쿼터, kubectl 플러그인, replace 충돌, 여러 칸 Job 로그 모으기, Job 종료 기다리기, SRV 질의',
               '같은 단원의 앞 손연습과 겹치지 않는 도구를 써 봅니다. 컨테이너 안의 cgroup 파일에서 CPU 한도와 스로틀링 횟수 읽기, initContainer 때문에 쿼터에 걸린 Deployment 고치기, kubectl 에 내 명령(플러그인) 더하기, 오래된 파일로 replace 하다 Conflict 가 났을 때 동료의 변경을 지키기, 여러 칸 Job 의 로그를 빠짐없이 모으기, 성공이든 실패든 끝나는 Job 을 기다리는 스크립트, 포트 이름으로 DNS 에게 포트 번호를 묻는 SRV 질의를 해 봅니다.',
               'k8s', 'k8s', 62, 90, '🧰', DOCS, 725)

# 앞 과제가 남긴 워크로드를 모두 치운다(쿼터·Pod 개수가 걸린 과제가 있다). Pod 가 사라질 때까지 기다린다.
WIPE = ('kubectl -n "$NS" delete deploy,sts,ds,job,cronjob,svc,pdb --all --ignore-not-found --wait=false >/dev/null 2>&1; '
        'for i in $(seq 1 45); do kubectl -n "$NS" delete pod --all --grace-period=1 --wait=false >/dev/null 2>&1; '
        '[ -z "$(kubectl -n "$NS" get pod -o name 2>/dev/null)" ] && break; sleep 1; done; ')

def clean(extra=''):
    return ("rm -rf /tmp/*.txt /tmp/*.yaml /tmp/*.sh /tmp/bin; " + WIPE + extra).strip()

# ---------- 1. cgroup 에서 CPU 한도와 스로틀링 읽기 ----------
# 한도(200~400m)와 일하는 시간(8~14초)은 실행 시각으로 정한다. 일이 끝나면 nr_throttled 가 멈추고 최종 값은 실행마다 다르다.
S1 = clean() + """
n=$(date +%s)
case $((n % 4)) in 0) L=200;; 1) L=250;; 2) L=300;; *) L=400;; esac
S=$((8 + n / 7 % 7))
kubectl apply -n "$NS" -f - >/dev/null <<EOF
apiVersion: v1
kind: Pod
metadata: {name: crunch}
spec:
  terminationGracePeriodSeconds: 1
  containers:
  - name: main
    image: busybox:1.36
    command: [sh, -c, "timeout $S sh -c 'while :; do :; done'; sleep 3600"]
    resources:
      requests: {cpu: 50m, memory: 16Mi}
      limits: {cpu: ${L}m, memory: 64Mi}
EOF
true"""
QUOTA_LIVE = r'''kubectl exec -n "$NS" crunch -- sh -c 'if [ -f /sys/fs/cgroup/cpu.max ]; then cut -d" " -f1 /sys/fs/cgroup/cpu.max; else cat /sys/fs/cgroup/cpu/cpu.cfs_quota_us; fi' 2>/dev/null'''
THR_LIVE = r'''kubectl exec -n "$NS" crunch -- sh -c 'f=/sys/fs/cgroup/cpu.stat; [ -f $f ] || f=/sys/fs/cgroup/cpu/cpu.stat; grep "^nr_throttled " $f' 2>/dev/null'''
b.nt('컨테이너 안에서 읽는 CPU 한도와 스로틀링 횟수',
     'Pod `crunch` 는 시작하자마자 잠깐 동안 CPU 를 있는 대로 쓰다가 그 뒤로는 쉽니다. 이 Pod 의 CPU 한도(limits)가 컨테이너 **안에서는 어떤 값으로 보이는지**, 그리고 한도 때문에 실행이 **몇 번 붙잡혔는지** 컨테이너 안의 파일에서 읽어 저장하세요.\n\n'
     '- `/tmp/quota.txt`: 컨테이너 안에서 본 CPU 한도. 100ms 를 한 주기로 할 때 주기마다 쓸 수 있는 시간(마이크로초) **숫자 하나만** (예: 한도가 100m 이면 10000)\n'
     '- `/tmp/throttled.txt`: 한도 때문에 붙잡힌 주기의 수가 적힌 `nr_throttled` 줄 **하나만**\n\n'
     'Pod 가 일하는 동안에는 두 번째 숫자가 계속 늘어납니다. 일이 끝나 더 늘지 않을 때의 값을 저장하세요.',
     '컨테이너 안의 `/sys/fs/cgroup` 아래에 CPU 관련 파일이 있습니다(`ls` 로 이름을 훑어 보세요). 한도는 `max` 가 들어간 파일, 붙잡힌 횟수는 `stat` 가 들어간 파일에서 찾습니다. 값을 두 번 읽어 같은지 보면 일이 끝났는지 알 수 있습니다.',
     "kubectl wait pod/crunch -n $NS --for=condition=Ready --timeout=90s\n"
     "kubectl exec crunch -n $NS -- ls /sys/fs/cgroup | grep -i cpu\n"
     "kubectl exec crunch -n $NS -- cat /sys/fs/cgroup/cpu.max      # 예: 25000 100000 (한도 250m → 100ms 주기에 25000µs)\n"
     "kubectl exec crunch -n $NS -- cut -d' ' -f1 /sys/fs/cgroup/cpu.max > /tmp/quota.txt\n"
     "prev=; i=0; while [ $i -lt 40 ]; do cur=$(kubectl exec crunch -n $NS -- grep '^nr_throttled ' /sys/fs/cgroup/cpu.stat); [ -n \"$cur\" ] && [ \"$cur\" = \"$prev\" ] && break; prev=$cur; i=$((i+1)); sleep 2; done\n"
     "echo \"$cur\" > /tmp/throttled.txt\ncat /tmp/quota.txt /tmp/throttled.txt\n\n"
     "# 한도 250m 는 cgroup 의 cpu.max 에서 '25000 100000' 이 된다. 일하는 동안은 nr_throttled 가 늘다가 쉬기 시작하면 멈춘다 (cgroup v1 이면 cpu.cfs_quota_us 와 cpu/cpu.stat)",
     S1, [chk('컨테이너 안에서 본 CPU 한도 숫자가 저장돼 있다',
              'q=$(' + QUOTA_LIVE + '); got=$(tr -d " \\t\\r\\n" < /tmp/quota.txt 2>/dev/null); [ -n "$q" ] && [ "$q" != max ] && [ "$got" = "$q" ]'),
          chk('붙잡힌 횟수 줄이 일이 끝난 뒤의 값과 같다',
              'live=$(' + THR_LIVE + '); n=${live#nr_throttled }; [ -n "$live" ] && [ "$n" -gt 0 ] && [ "$(tr -s " \\t\\r\\n" " " < /tmp/throttled.txt 2>/dev/null | sed "s/ *$//")" = "$live" ]')])

# ---------- 2. initContainer 가 정하는 Pod 요청량 ----------
CRAWLER = """cat > /tmp/crawler.yaml <<'EOF'
apiVersion: apps/v1
kind: Deployment
metadata:
  name: crawler
spec:
  replicas: 5
  strategy:
    type: Recreate
  selector:
    matchLabels: {app: crawler}
  template:
    metadata:
      labels: {app: crawler}
    spec:
      terminationGracePeriodSeconds: 1
      initContainers:
      - name: warmup
        image: busybox:1.36
        command: [sh, -c, "sleep 2"]
        resources:
          requests: {cpu: 450m, memory: 32Mi}
          limits: {cpu: 450m, memory: 64Mi}
      containers:
      - name: app
        image: busybox:1.36
        command: [sleep, "3600"]
        resources:
          requests: {cpu: 100m, memory: 32Mi}
          limits: {cpu: 200m, memory: 64Mi}
EOF
kubectl apply -n "$NS" -f /tmp/crawler.yaml >/dev/null
for i in $(seq 1 60); do [ "$(kubectl get deploy crawler -n "$NS" -o jsonpath='{.status.readyReplicas}')" = 4 ] && break; sleep 1; done
true"""
S2 = clean() + "\n" + CRAWLER
DJ = lambda path: 'kubectl get deploy crawler -n "$NS" -o jsonpath=\'' + path + '\''
b.nt('요청량을 다 더해도 들어갈 텐데 5개 중 4개만 뜨는 Deployment',
     'Deployment `crawler`(`/tmp/crawler.yaml`)는 복제본이 5개인데 4개만 Ready 입니다(배포 전략이 Recreate 라서 고쳐 적용하면 바로 새로 뜹니다). 앱 컨테이너 `app` 의 CPU 요청은 100m 라서 5개를 다 더해도 500m 뿐이고, 네임스페이스 쿼터(requests.cpu 2)에 한참 못 미치는데도 다섯 번째 Pod 가 만들어지지 못합니다.\n\n'
     '원인을 찾아 **복제본 5개가 모두 Ready** 가 되게 고치세요.\n\n'
     '- 복제본은 5개 그대로, 앱 컨테이너 `app` 의 requests·limits 도 그대로 둡니다.\n'
     '- Pod 가 시작할 때 먼저 도는 준비용 컨테이너는 지우지 말고 그대로 둡니다(설정 값만 바꿀 수 있습니다).',
     'ReplicaSet 의 이벤트(`kubectl describe rs`)에 쿼터 오류가 `requested:` 값과 함께 나옵니다. 그 값이 앱 컨테이너 하나의 요청과 같은지 보세요. Pod 하나가 쿼터에서 차지하는 요청량을 어떻게 계산하는지는 init 컨테이너 문서에 있습니다.',
     "kubectl get deploy crawler -n $NS                     # 4/5\n"
     "kubectl describe rs -n $NS | grep -i quota            # requested: requests.cpu=450m  ← 앱 컨테이너는 100m 인데?\n"
     "kubectl get deploy crawler -n $NS -o jsonpath='{.spec.template.spec.initContainers[0].resources}'\n"
     "kubectl set resources deploy/crawler -n $NS --containers=warmup --requests=cpu=100m --limits=cpu=100m\n"
     "kubectl rollout status deploy/crawler -n $NS --timeout=120s\nkubectl get deploy crawler -n $NS\n\n"
     "# Pod 의 요청량 = max(init 컨테이너 중 가장 큰 값, 앱 컨테이너 합). init 은 순서대로 하나씩만 돌고 끝나기 때문이다. 450m 짜리 init 이 있어 Pod 마다 450m 로 계산됐다",
     S2, [chk('복제본은 5개 그대로다', '[ "$(' + DJ('{.spec.replicas}') + ')" = 5 ]'),
          chk('5개가 모두 새 설정으로 Ready 다', '[ "$(' + DJ('{.status.readyReplicas}') + ')" = 5 ] && [ "$(' + DJ('{.status.updatedReplicas}') + ')" = 5 ] && [ "$(' + DJ('{.status.replicas}') + ')" = 5 ]'),
          chk('앱 컨테이너의 요청과 한도는 그대로다',
              '[ "$(' + DJ('{.spec.template.spec.containers[?(@.name=="app")].resources.requests.cpu}') + ')" = 100m ] && [ "$(' + DJ('{.spec.template.spec.containers[?(@.name=="app")].resources.limits.cpu}') + ')" = 200m ] && '
              '[ "$(' + DJ('{.spec.template.spec.containers[?(@.name=="app")].resources.requests.memory}') + ')" = 32Mi ] && [ "$(' + DJ('{.spec.template.spec.containers[?(@.name=="app")].resources.limits.memory}') + ')" = 64Mi ]'),
          chk('준비용 컨테이너는 지우지 않았다', '[ "$(' + DJ('{.spec.template.spec.initContainers[*].name}') + ')" = warmup ] && ' + DJ('{.spec.template.spec.initContainers[0].command}') + ' | grep -q "sleep 2"')])

# ---------- 3. kubectl 플러그인 ----------
S3 = clean() + """
for i in 1 2 3; do kubectl run batch-$i -n "$NS" --image=busybox:1.36 --restart=Never -- sleep 3600 >/dev/null 2>&1; done
true"""
KP = 'K=$(command -v kubectl); '
b.nt('kubectl 에 내 명령 더하기',
     '`kubectl pod-count` 라고 치면 **현재 네임스페이스의 Pod 개수**가 숫자 하나로 출력되는 명령을 kubectl 에 직접 더하세요. `kubectl pod-count 네임스페이스이름` 처럼 이름을 주면 그 네임스페이스의 Pod 개수를 셉니다.\n\n'
     '- 만든 파일은 `/tmp/bin` 폴더에 두세요. 채점은 이 폴더를 PATH 맨 앞에 두고 `kubectl pod-count` 를 실행해 봅니다.\n'
     '- 출력은 개수 숫자뿐입니다. (지금 네임스페이스에는 Pod 가 몇 개 있습니다.)',
     'kubectl 은 이름이 정해진 규칙을 따르는 실행 파일을 PATH 에서 찾으면 하위 명령으로 써 줍니다. `kubectl plugin list` 로 어떤 파일이 인식되는지 확인할 수 있고, 파일 이름에서 `-` 와 `_` 는 다르게 취급됩니다. 실행 권한과 첫 줄의 인터프리터 지정(shebang)도 잊지 마세요. (`plugin list` 는 PATH 의 없는 폴더 경고를 낼 수 있지만 무시해도 됩니다.)',
     "mkdir -p /tmp/bin\ncat > /tmp/bin/kubectl-pod_count <<'EOF'\n#!/bin/sh\n# 인자가 있으면 그 네임스페이스, 없으면 지금 네임스페이스\nif [ -n \"$1\" ]; then ns=\"-n $1\"; fi\nkubectl get pods $ns -o name | wc -l\nEOF\nchmod +x /tmp/bin/kubectl-pod_count\n"
     "PATH=/tmp/bin:$PATH kubectl plugin list\nPATH=/tmp/bin:$PATH kubectl pod-count\nPATH=/tmp/bin:$PATH kubectl pod-count $NS\n\n"
     "# 파일 이름이 kubectl-pod-count 면 'kubectl pod count' (두 단어) 가 된다. 한 단어 pod-count 로 부르려면 kubectl-pod_count 처럼 밑줄을 쓴다",
     S3, [chk('kubectl 이 pod-count 를 명령으로 실행한다', KP + 'PATH=/tmp/bin:$PATH $K pod-count >/dev/null 2>&1'),
          chk('이름 없이 부르면 지금 네임스페이스의 Pod 수만 출력한다',
              KP + 'exp=$($K get pods -n "$NS" -o name | wc -l | tr -d " "); out=$(PATH=/tmp/bin:$PATH $K pod-count 2>/dev/null | tr -d " "); [ "$exp" -ge 3 ] && [ "$out" = "$exp" ]'),
          chk('네임스페이스 이름을 주면 그 네임스페이스를 센다',
              KP + 'exp=$($K get pods -n "$NS" -o name | wc -l | tr -d " "); a=$(PATH=/tmp/bin:$PATH $K pod-count "$NS" 2>/dev/null | tr -d " "); o=$(PATH=/tmp/bin:$PATH $K pod-count default 2>/dev/null | tr -d " "); [ "$a" = "$exp" ] && [ "$o" != "$exp" ]'),
          chk('개수는 부를 때마다 새로 센다',
              KP + 't=$(cut -c1-6 /proc/sys/kernel/random/uuid); $K run chk-$t -n "$NS" --image=busybox:1.36 --restart=Never -- sleep 30 >/dev/null 2>&1; exp=$($K get pods -n "$NS" -o name | wc -l | tr -d " "); out=$(PATH=/tmp/bin:$PATH $K pod-count 2>/dev/null | tr -d " "); $K delete pod chk-$t -n "$NS" --force --grace-period=0 >/dev/null 2>&1; [ -n "$out" ] && [ "$out" = "$exp" ]')])

# ---------- 4. 오래된 파일로 replace 하면 ----------
S4 = clean() + """
kubectl create -n "$NS" -f - >/dev/null <<'EOF'
apiVersion: apps/v1
kind: Deployment
metadata:
  name: report
  annotations:
    owner: team-a
spec:
  replicas: 2
  selector:
    matchLabels: {app: report}
  template:
    metadata:
      labels: {app: report}
    spec:
      terminationGracePeriodSeconds: 1
      containers:
      - {name: c, image: "busybox:1.36", command: [sleep, "3600"]}
EOF
kubectl rollout status deploy/report -n "$NS" --timeout=90s >/dev/null 2>&1
kubectl get deploy report -n "$NS" -o yaml > /tmp/report.yaml
rv="rev-$(cut -c1-8 /proc/sys/kernel/random/uuid)"
kubectl annotate deploy report -n "$NS" last-reviewed="$rv" >/dev/null
kubectl create cm report-baseline -n "$NS" --from-literal=rev="$rv" --dry-run=client -o yaml | kubectl apply -n "$NS" -f - >/dev/null
true"""
RJ = lambda path: 'kubectl get deploy report -n "$NS" -o jsonpath=\'' + path + '\''
b.nt('오래된 파일로 replace 했더니 거절당한 Deployment',
     '`/tmp/report.yaml` 은 Deployment `report` 를 아까 `kubectl get -o yaml` 로 받아 둔 파일입니다. 이 파일에서 `replicas` 만 4 로 고쳐 `kubectl replace -f` 로 반영하려는데 거절됩니다. 그 사이 동료가 이 Deployment 에 어노테이션을 하나 달아 두었습니다.\n\n'
     '**동료가 단 어노테이션을 지우지 말고** 복제본을 4개로 바꾸세요. 반영은 반드시 `kubectl replace` 로 합니다.',
     '거절 메시지가 무엇이 달라졌다고 하는지 읽어 보세요. 파일 안에 "내가 본 버전"을 가리키는 값이 있습니다. 그 값을 지워서 통과시키면 동료의 변경은 어떻게 될까요?',
     "kubectl replace -n $NS -f /tmp/report.yaml      # (replicas 를 4 로 고친 뒤) Conflict: the object has been modified\n"
     "kubectl get deploy report -n $NS -o yaml > /tmp/report.yaml     # 최신 상태를 다시 받는다 (동료의 어노테이션 포함)\n"
     "sed -i 's/^  replicas: 2/  replicas: 4/' /tmp/report.yaml\n"
     "kubectl replace -n $NS -f /tmp/report.yaml\n"
     "kubectl get deploy report -n $NS -o jsonpath='{.spec.replicas} {.metadata.annotations.last-reviewed}{\"\\n\"}'\n\n"
     "# 파일에 적힌 metadata.resourceVersion 이 서버의 최신 값과 다르면 replace 는 Conflict 로 거절한다. 그 줄을 지워 억지로 통과시키면 동료가 단 어노테이션이 파일에 없으니 덮어써서 사라진다",
     S4, [chk('복제본이 4개다', '[ "$(' + RJ('{.spec.replicas}') + ')" = 4 ]'),
          chk('동료가 단 어노테이션이 남아 있다', '[ -n "$(' + RJ('{.metadata.annotations.last-reviewed}') + ')" ] && [ "$(' + RJ('{.metadata.annotations.last-reviewed}') + ')" = "$(kubectl get cm report-baseline -n "$NS" -o jsonpath=\'{.data.rev}\')" ]'),
          chk('원래 있던 어노테이션도 남아 있다', '[ "$(' + RJ('{.metadata.annotations.owner}') + ')" = team-a ]'),
          chk('replace 로 반영했다', 'kubectl get deploy report -n "$NS" --show-managed-fields -o jsonpath=\'{.metadata.managedFields[*].manager}\' | tr " " "\\n" | grep -qx kubectl-replace')])

# ---------- 5. 여러 칸 Job 의 로그 모으기 ----------
S5 = clean() + """
kubectl apply -n "$NS" -f - >/dev/null <<'EOF'
apiVersion: batch/v1
kind: Job
metadata:
  name: tally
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
      - name: c
        image: busybox:1.36
        command:
        - sh
        - -c
        - |
          code=$(cut -c1-6 /proc/sys/kernel/random/uuid)
          echo "result idx=$JOB_COMPLETION_INDEX code=$code"
          i=1
          while [ $i -le 20 ]; do echo "progress $i"; i=$((i+1)); done
EOF
kubectl wait --for=condition=complete job/tally -n "$NS" --timeout=60s >/dev/null 2>&1
true"""
b.nt('여러 칸 Job 의 결과 줄을 빠짐없이 모으기',
     'Job `tally` 의 네 칸(Pod 네 개)은 각자 `result idx=<번호> code=<코드>` 로 시작하는 줄을 **맨 처음에 한 줄** 찍고, 그 뒤에 진행 상황 줄을 여러 줄 찍은 다음 끝났습니다.\n\n'
     '네 칸의 `result` 줄 네 개를 `/tmp/results.txt` 에 모으세요. (줄 앞에 Pod 이름 표시가 붙어도 됩니다.) 아직 끝나지 않았으면 끝날 때까지 기다린 뒤 읽습니다.',
     '`kubectl logs job/이름` 이 어느 Pod 의 로그를 보여 주는지 출력 맨 위의 안내를 읽어 보세요. 라벨로 Pod 여러 개를 한꺼번에 읽을 때는 Pod 마다 보여 주는 줄 수에 기본 제한이 있는지 `kubectl logs --help` 에서 확인하세요.',
     "kubectl wait --for=condition=complete job/tally -n $NS --timeout=90s\n"
     "kubectl logs job/tally -n $NS | head -3                 # Found 4 pods, using pod/... 하나뿐\n"
     "kubectl logs -l job-name=tally -n $NS | grep -c '^result'   # 0 — Pod 마다 기본 10줄만\n"
     "kubectl logs -l job-name=tally -n $NS --tail=-1 | grep '^result ' > /tmp/results.txt\ncat /tmp/results.txt\n\n"
     "# job/이름 은 Pod 하나만 골라 보여 주고, -l 로 여러 Pod 를 읽으면 Pod 마다 마지막 10줄(--tail 기본값)만 나온다. --tail=-1 이면 전부 나온다",
     S5, [chk('네 칸의 결과 줄이 모두 저장돼 있다',
              'n=0; miss=0; for p in $(kubectl get pods -n "$NS" -l job-name=tally -o name); do l=$(kubectl logs -n "$NS" $p --tail=-1 2>/dev/null | grep "^result "); n=$((n+1)); [ -n "$l" ] && grep -qF "$l" /tmp/results.txt 2>/dev/null || miss=1; done; [ "$n" = 4 ] && [ "$miss" = 0 ]')])

# ---------- 6. 성공이든 실패든 끝나는 쪽을 기다리기 ----------
S6 = clean() + """
n=$(date +%s)
for j in pre-a pre-b; do
  c=0; if [ $j = pre-a ] && [ $((n % 2)) = 0 ]; then c=1; fi; if [ $j = pre-b ] && [ $((n % 2)) = 1 ]; then c=1; fi
  kubectl apply -n "$NS" -f - >/dev/null 2>&1 <<EOF
apiVersion: batch/v1
kind: Job
metadata: {name: $j}
spec:
  backoffLimit: 0
  template:
    spec:
      restartPolicy: Never
      terminationGracePeriodSeconds: 1
      containers:
      - {name: c, image: "busybox:1.36", command: [sh, -c, "exit $c"]}
EOF
done
for i in $(seq 1 60); do
  k=0; for j in pre-a pre-b; do [ -n "$(kubectl get job $j -n "$NS" -o jsonpath='{.status.conditions[?(@.status=="True")].type}' 2>/dev/null)" ] && k=$((k+1)); done
  [ $k = 2 ] && break; sleep 1
done
true"""
def jobcheck(code, want, endpath):
    return ('j=jw-$(cut -c1-6 /proc/sys/kernel/random/uuid); d=$((1 + $(od -An -N1 -tu1 /dev/urandom | tr -d " ") % 2))\n'
            'kubectl apply -n "$NS" -f - >/dev/null 2>&1 <<EOF\n'
            'apiVersion: batch/v1\nkind: Job\nmetadata: {name: $j}\nspec:\n  backoffLimit: 0\n  template:\n    spec:\n      restartPolicy: Never\n      terminationGracePeriodSeconds: 1\n'
            '      containers:\n      - {name: c, image: "busybox:1.36", command: [sh, -c, "sleep $d; exit ' + code + '"]}\nEOF\n'
            'timeout 12 sh /tmp/jobwait.sh "$j" >/tmp/.jw.out 2>/dev/null\n'
            'now=$(date +%s); out=$(tail -1 /tmp/.jw.out | tr -d " \\r"); rm -f /tmp/.jw.out\n'
            'ts=$(kubectl get job "$j" -n "$NS" -o jsonpath=\'' + endpath + '\')\n'
            'end=$(date -u -D "%Y-%m-%dT%H:%M:%SZ" -d "$ts" +%s 2>/dev/null)\n'
            'kubectl delete job "$j" -n "$NS" --wait=false >/dev/null 2>&1\n'
            '[ "$out" = ' + want + ' ] && [ -n "$end" ] && [ $((now - end)) -le 4 ]')
b.nt('성공이든 실패든 끝나면 알려 주는 Job 대기 스크립트',
     '배포 스크립트가 Job 하나를 돌리고 **끝나는 즉시** 결과를 알아야 합니다. `/tmp/jobwait.sh` 를 만드세요. `sh /tmp/jobwait.sh Job이름` 으로 실행하면 그 Job 이 끝날 때까지 기다렸다가 성공했으면 `Complete`, 실패했으면 `Failed` 한 단어만 출력하고 끝나야 합니다. (이미 끝난 Job 에도 같게 동작합니다. 네임스페이스는 지금 네임스페이스입니다.)\n\n'
     '- 실패하는 Job 에서도 몇 초 안에 끝나야 합니다. 채점은 1~2초(무작위) 동안 돌다가 성공하는 Job 과 실패하는 Job 을 각각 새로 만들어 스크립트를 실행해 보고, Job 이 끝난 뒤 몇 초 안에 답이 나오는지 봅니다. 이미 끝나 있는 Job `pre-a`, `pre-b` 에는 기다리지 않고 바로 답이 나와야 합니다.\n'
     '- 이름이나 Pod 이름에 기대지 말고 Job 의 상태를 보세요. (Job 은 `backoffLimit: 0` 이라 한 번 실패하면 바로 실패로 끝납니다.)',
     '한 가지 신호만 기다리면 다른 쪽 결과일 때 끝나지 않습니다. 정해진 시간만 기다리는 방식도 Job 이 얼마나 걸릴지 모르니 맞지 않습니다. 둘 중 먼저 오는 쪽을 알아내는 방법을 찾아 보세요.',
     "cat > /tmp/jobwait.sh <<'EOF'\n#!/bin/sh\n# 성공(Complete)이든 실패(Failed)든 먼저 오는 쪽을 알려 준다\njob=$1\nwhile :; do\n"
     "  s=$(kubectl get job \"$job\" -o jsonpath='{.status.conditions[?(@.type==\"Complete\")].status}')\n"
     "  f=$(kubectl get job \"$job\" -o jsonpath='{.status.conditions[?(@.type==\"Failed\")].status}')\n"
     "  [ \"$s\" = True ] && { echo Complete; exit 0; }\n  [ \"$f\" = True ] && { echo Failed; exit 0; }\n  sleep 1\ndone\nEOF\n"
     "kubectl create job ok --image=busybox:1.36 -- sh -c 'sleep 1'\nsh /tmp/jobwait.sh ok\n\n"
     "# kubectl wait --for=condition=complete --for=condition=failed 는 '둘 중 하나' 가 아니라 '둘 다' 라서 끝나지 않는다. 실패한 Job 에 complete 만 기다리면 timeout 까지 붙잡힌다. 상태를 읽어 먼저 오는 쪽을 고른다",
     S6, [chk('성공으로 끝나는 Job 에는 끝난 직후 Complete 를 출력한다', jobcheck('0', 'Complete', '{.status.completionTime}')),
          chk('실패로 끝나는 Job 에는 끝난 직후 Failed 를 출력한다', jobcheck('1', 'Failed', '{.status.conditions[?(@.type=="Failed")].lastTransitionTime}')),
          chk('이미 끝나 있는 Job 두 개에는 기다리지 않고 바로 답한다',
              'for j in pre-a pre-b; do f=$(kubectl get job $j -n "$NS" -o jsonpath=\'{.status.conditions[?(@.type=="Failed")].status}\'); w=Complete; [ "$f" = True ] && w=Failed; timeout 3 sh /tmp/jobwait.sh $j >/tmp/.jw2.out 2>/dev/null; o=$(tail -1 /tmp/.jw2.out | tr -d " \\r"); rm -f /tmp/.jw2.out; [ "$o" = $w ] || exit 1; done')])

# ---------- 7. SRV 질의 ----------
S7 = clean() + """
n=$(date +%s)
A=$((5600 + n % 90)); M=$((15600 + n / 3 % 90)); X=$((9100 + n / 7 % 90))
kubectl apply -n "$NS" -f - >/dev/null <<EOF
apiVersion: v1
kind: Service
metadata: {name: queue}
spec:
  selector: {app: queue}
  ports:
  - {name: amqp, port: $A, targetPort: 7001}
  - {name: mgmt, port: $M, targetPort: 7002}
  - {name: metrics, port: $X, targetPort: 7003}
---
apiVersion: v1
kind: Pod
metadata: {name: broker, labels: {app: queue}}
spec:
  terminationGracePeriodSeconds: 1
  containers:
  - {name: c, image: "busybox:1.36", command: [sleep, "3600"]}
---
apiVersion: v1
kind: Pod
metadata: {name: probe}
spec:
  terminationGracePeriodSeconds: 1
  containers:
  - {name: c, image: "busybox:1.36", command: [sleep, "3600"]}
EOF
kubectl wait pod/broker pod/probe -n "$NS" --for=condition=Ready --timeout=60s >/dev/null 2>&1
for i in $(seq 1 20); do kubectl exec probe -n "$NS" -- nslookup -type=SRV _mgmt._tcp.queue.$NS.svc.cluster.local >/dev/null 2>&1 && break; sleep 1; done
true"""
b.nt('포트 이름으로 DNS 에게 포트 번호 묻기',
     'Service `queue` 는 이름 붙은 포트가 셋(`amqp`, `mgmt`, `metrics`)입니다. 클러스터 DNS 에게 **`mgmt` 포트의 SRV 레코드**를 물어, 응답에서 그 포트의 레코드 줄을 `/tmp/srv.txt` 에 저장하세요.\n\n'
     '- 클러스터 DNS 는 클러스터 안에서만 닿으니 Pod `probe` 안에서 질의하세요. (Pod `broker` 가 Ready 여야 레코드가 생깁니다.)\n'
     '- 결과가 아니라 **DNS 가 돌려준 줄**을 저장합니다.',
     'SRV 레코드 이름은 포트 이름과 프로토콜을 밑줄로 시작하는 두 조각으로 만들어 Service 이름 앞에 붙입니다. busybox 의 nslookup 은 검색 도메인을 붙여 주지 않으니 네임스페이스와 `svc.cluster.local` 까지 이름 전체를 쓰세요. 질의 종류는 `-type=` 옵션으로 정합니다.',
     "kubectl exec probe -n $NS -- nslookup -type=SRV _mgmt._tcp.queue.$NS.svc.cluster.local\n"
     "kubectl exec probe -n $NS -- nslookup -type=SRV _mgmt._tcp.queue.$NS.svc.cluster.local | grep 'service =' > /tmp/srv.txt\ncat /tmp/srv.txt\n\n"
     "# 응답: _mgmt._tcp.queue.<ns>.svc.cluster.local  service = 0 100 <Service 포트 번호> queue.<ns>.svc.cluster.local. 이름 있는 포트마다 레코드가 따로 있다. 이름 없이 queue.<ns>.svc... 만 물으면 포트 이름 없는 레코드들이 나온다",
     S7, [chk('mgmt 포트의 SRV 응답 줄이 저장돼 있다',
              'live=$(kubectl exec -n "$NS" probe -- nslookup -type=SRV _mgmt._tcp.queue.$NS.svc.cluster.local 2>/dev/null | grep "service =" | tr -s " \\t" " "); [ -n "$live" ] && tr -s " \\t" " " < /tmp/srv.txt 2>/dev/null | grep -qxF "$live"'),
          chk('응답 줄의 포트가 Service 의 mgmt 포트 번호와 같다',
              'p=$(kubectl get svc queue -n "$NS" -o jsonpath=\'{.spec.ports[?(@.name=="mgmt")].port}\'); [ -n "$p" ] && tr -s " \\t" " " < /tmp/srv.txt 2>/dev/null | grep -q "^_mgmt\\._tcp\\.queue\\.$NS\\.svc\\.cluster\\.local service = 0 100 $p queue\\.$NS\\.svc\\.cluster\\.local\\.\\{0,1\\}$"')])

# 8
b.choice('Pod 하나의 CPU 요청량 계산',
         'initContainer `prep`(CPU 요청 400m)과 앱 컨테이너 둘(각각 150m, 200m 요청)이 든 Pod 가 있습니다. 스케줄러와 ResourceQuota 가 이 Pod 의 CPU 요청량으로 치는 값은 얼마일까요?',
         'init 컨테이너는 앱 컨테이너와 같은 때에 돌까요, 순서대로 먼저 돌고 끝날까요?',
         ['400m', '350m', '750m', '550m'], 0,
         'init 컨테이너는 앱 컨테이너가 뜨기 전에 하나씩 차례로 돌고 끝납니다. 그래서 Pod 의 요청량은 **init 컨테이너 중 가장 큰 값**과 **앱 컨테이너 요청의 합** 가운데 큰 쪽입니다. 여기서는 init 400m 와 앱 합 350m 중 큰 400m 입니다. 앱 컨테이너 합이 450m 처럼 더 크면 그 값(450m)이 됩니다. 모두 더한 750m 도, 앱만 더한 350m 도 아닙니다.')
# 9
b.fill('플러그인 파일 이름의 구분 글자',
       '`kubectl pod-count` 라는 한 단어 명령으로 부르려고 PATH 의 실행 파일 이름을 `kubectl-pod{0}count` 로 지으려 합니다. 빈칸에 알맞은 글자를 고르세요.',
       '파일 이름의 `-` 는 명령의 단어를 가르고, 다른 글자가 명령 안의 `-` 로 바뀝니다.',
       'kubectl-pod{0}count', ['_', '-', '.', '+', '~'], [0],
       '플러그인 파일 이름에서 `-` 는 하위 명령 단어의 경계라서 `kubectl-pod-count` 는 `kubectl pod count`(두 단어)로 불립니다. 밑줄 `_` 는 명령 이름 안에서 `-` 로 바뀌어 `kubectl-pod_count` 가 `kubectl pod-count` 가 됩니다. 실행 권한이 있어야 하고 `kubectl plugin list` 로 인식되는지 볼 수 있습니다.')
# 10
b.order('오래된 파일의 replace 가 Conflict 로 막혔을 때',
        '며칠 전에 받아 둔 YAML 파일로 `kubectl replace -f` 를 했더니 "the object has been modified" 오류가 났습니다. 다른 사람이 올린 변경을 지우지 않고 내 변경만 반영하는 순서를 놓으세요.',
        '막힌 원인은 내 파일이 오래됐다는 것입니다. 파일을 고치기 전에 무엇을 해야 할까요?',
        ['`kubectl get -o yaml` 로 최신 오브젝트를 다시 받아 파일로 저장한다', '`kubectl replace -f` 로 반영하고, 값과 동료의 변경이 함께 있는지 확인한다', '받은 파일에서 내가 바꾸려던 값만 고친다', '오류 메시지에서 Conflict(오래된 resourceVersion)임을 읽는다'],
        [3, 0, 2, 1],
        '메시지에서 Conflict 임을 읽고, 최신 상태를 다시 받아야 동료의 변경이 파일에 들어옵니다. 그 파일에서 내 값만 고쳐 replace 하면 최신 resourceVersion 이 들어 있어 통과합니다. 마지막에 get 으로 내 변경과 동료의 변경이 둘 다 있는지 확인합니다. resourceVersion 줄을 지워 억지로 통과시키면 동료의 변경을 덮어씁니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    1: EX + '''kubectl wait pod/crunch -n $NS --for=condition=Ready --timeout=90s
kubectl exec crunch -n $NS -- ls /sys/fs/cgroup | grep cpu

# 앞의 숫자가 100ms(100000µs) 마다 쓸 수 있는 시간이다. 한도 250m 이면 25000
kubectl exec crunch -n $NS -- cat /sys/fs/cgroup/cpu.max
echo 25000 > /tmp/quota.txt

# 몇 초 간격으로 되풀이해 읽어, 숫자가 더 늘지 않으면 일이 끝난 것이다
kubectl exec crunch -n $NS -- grep nr_throttled /sys/fs/cgroup/cpu.stat
sleep 5
kubectl exec crunch -n $NS -- grep nr_throttled /sys/fs/cgroup/cpu.stat

# 멈췄으면 같은 명령의 결과를 저장한다
kubectl exec crunch -n $NS -- grep nr_throttled /sys/fs/cgroup/cpu.stat > /tmp/throttled.txt
cat /tmp/quota.txt /tmp/throttled.txt

# 한도 250m 는 cgroup 의 cpu.max 에서 '25000 100000' 이 된다. 일하는 동안은 nr_throttled 가 늘다가 쉬기 시작하면 멈춘다''',
})

# 뼈대에서 핵심 줄만 채우기 (skel_sol.py)
from skel_sol import skel
skel(b, {
    6: dict(file='/tmp/jobwait.sh', runs=['timeout 20 sh /tmp/jobwait.sh pre-a', 'timeout 20 sh /tmp/jobwait.sh pre-b'], desc=[('`/tmp/jobwait.sh` 를 만드세요.', '`/tmp/jobwait.sh` 를 완성하세요.')], code=r'''
#!/bin/sh
# 성공(Complete)이든 실패(Failed)든 먼저 오는 쪽을 알려 준다
job=$1
while :; do
  # 성공 조건이 True 인지 읽는다
  s=$(kubectl get job "$job" -o jsonpath='{.status.conditions[?(@.type=="Complete")].status}')
  #[ 같은 방법으로 실패 조건(Failed)이 True 인지 f 에 읽는다
  #> Job 은 끝나면 status.conditions 에 Complete 나 Failed 가 True 로 적힌다. 성공만 보면 실패한 Job 에서 끝나지 않는다
  #| f=
  f=$(kubectl get job "$job" -o jsonpath='{.status.conditions[?(@.type=="Failed")].status}')
  #]
  #[ s 가 True 면 Complete, f 가 True 면 Failed 를 출력하고 exit 0 으로 끝낸다
  #> 둘 중 먼저 True 가 된 쪽을 알린다. 아직 둘 다 비어 있으면 1초 쉬고 다시 본다
  if [ "$s" = True ]; then echo Complete; exit 0; fi
  if [ "$f" = True ]; then echo Failed; exit 0; fi
  #]
  sleep 1
done
'''),
})

if __name__ == '__main__':
    preview(b)
