import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1425: k8s 기초(단원 6) 쉬운 실습 4 — Pod 를 띄우고, 상태를 읽고, 안을 들여다보는 기본기. 실습 5개(퀴즈 없음).
# 근거: 2026-12-22 빈틈 채우기(공개 분야 실습 보강). 퀴즈 130·288(YAML 필드와 Pod 상태 읽기) 뒤에 둔다(display_order 44).
# 비교한 세트: 단원 6 의 823·798·948·1103·1104, 단원 60 의 6·19·20·33·224·336·342·824, 그리고 같은 도구를 쓰는 깊은 단원
#   (695 run --env, 339:6·211·672 replace --force, 493:5 readinessProbe 만들기, 756:2 재시작 이유, 735 포트 충돌, 881:2 라벨 없는 Pod).
# 겹치지 않게 고른 것:
#  1 kubectl run 한 줄에 --labels·--env 를 붙여 요청서대로 띄우기(6:3·823:4 는 이미지만). 단원 64 의 695:5(run 한 줄에 라벨·env·포트·command)와 각도가 같다 — 단원 6 입문용 반복으로 남김, 리드 판단.
#  2 STATUS 는 Running 인데 READY 0/1 인 Pod 가려내기(1103:1 은 Running 이 아닌 고장 넷, 493:5 는 프로브를 만드는 쪽).
#  3 Pod 의 환경 변수는 고칠 수 없다는 오류를 읽고, YAML 로 받아 다시 만들기(라벨·어노테이션은 그대로). 339:6·672 는 단원 64 의 CrashLoop 고치기.
#  4 Pod 넷 중 오류 로그를 남긴 Pod 찾기: logs deploy/ 는 Pod 하나만 본다는 것과 -l --prefix(823:3 은 deploy/ 로 한 Pod 의 로그, 1426:4 는 exec 로 Pod 마다 파일,
#    487:8 은 --prefix 로 보기만, 725:5 는 단원 62 의 Pod 마다 10줄 제한). 처음 초안의 '마지막 종료 코드'는 500:7·339:4 와 같아 리뷰 뒤 바꿨다(2026-12-22).
#  3 은 단원 64 의 942:3(고쳐 둔 파일로 다시 만들기)과 달리 클러스터에서 YAML 을 받아 고친다.
#  5 선언한 containerPort 와 달리 앱이 실제로 듣는 포트를 Pod 안에서 찾기(Service targetPort 문제 227·348 은 Service 쪽에서 본다).
# 기대값은 setup 이 /var/tmp/.lab1425 에 남기고 체크가 비교한다(학습자가 고치는 /tmp 에서 계산하지 않는다).
# 샌드박스 사실(측정, 이 클러스터 kubectl v1.36.2·k3s v1.36.2): Pod 의 env 를 set env 로 바꾸면 "pod updates may not change fields" 로 거부된다,
#   replace --force 는 지운 뒤 다시 만든다, busybox:1.36·nginx:1.27-alpine 에 netstat 이 있다, 학습 계정은 pods/exec 가 된다.
# 이미지는 busybox:1.36, nginx:1.27-alpine 만 쓴다. 모든 Pod 는 terminationGracePeriodSeconds 1, 작은 requests·limits.

N = '-n "$NS"'
LAB = '/var/tmp/.lab1425'
CLEAN = ("rm -f /tmp/*.txt /tmp/*.yaml; rm -rf " + LAB + "; mkdir -p " + LAB + "; "
         "kubectl delete deploy,svc,pod --all " + N + " --ignore-not-found --grace-period=1 --wait=true --timeout=90s >/dev/null 2>&1")
RES = 'resources: {requests: {cpu: 5m, memory: 8Mi}, limits: {cpu: 50m, memory: 32Mi}}'
HEX = "$(head -c 3 /dev/urandom | od -An -tx1 | tr -d ' \\n')"
DOCS = [{"title": "kubectl run", "url": "https://kubernetes.io/docs/reference/kubectl/generated/kubectl_run/"},
        {"title": "Pod 의 수명주기", "url": "https://kubernetes.io/docs/concepts/workloads/pods/pod-lifecycle/"},
        {"title": "Liveness, Readiness, Startup 프로브", "url": "https://kubernetes.io/docs/tasks/configure-pod-container/configure-liveness-readiness-startup-probes/"},
        {"title": "kubectl replace", "url": "https://kubernetes.io/docs/reference/kubectl/generated/kubectl_replace/"},
        {"title": "kubectl logs", "url": "https://kubernetes.io/docs/reference/kubectl/generated/kubectl_logs/"}]

b = SetBuilder(1425, 'k8s 기초 손연습 4: 요청서대로 Pod 띄우기, Running 인데 준비 안 된 Pod, 고칠 수 없는 Pod 다시 만들기, 오류 낸 Pod 찾기, 실제로 듣는 포트',
               'Pod 를 띄우고 상태를 읽는 기본기를 쉬운 실습으로 익힙니다. kubectl run 한 줄에 라벨과 환경 변수를 붙이고, Running 인데 준비되지 않은 Pod 를 READY 칸으로 가려내고, '
               '실행 중에는 바꿀 수 없는 Pod 를 YAML 로 받아 다시 만들고, Pod 여러 개의 로그에서 오류를 낸 Pod 를 찾고, 앱이 실제로 듣는 포트를 Pod 안에서 찾습니다.',
               'k8s', 'k8s', 6, 44, '🧰', DOCS, 1425)
b.use_case = '요청받은 대로 Pod 를 띄우고, 준비 안 된 Pod·오류 낸 Pod·포트가 어긋난 Pod 를 kubectl 로 직접 확인하는 첫 점검을 손에 익혀요.'

# ---------- 1. 요청서대로 kubectl run ----------
REQ = (CLEAN + "\nteam=team-" + HEX + "\ngreet=hello-" + HEX + "\n"
       "printf 'Pod 이름: greeter\\n이미지: nginx:1.27-alpine\\n라벨: app=greeter, team=%s\\n환경 변수: GREETING=%s\\n' \"$team\" \"$greet\" > /tmp/request.txt\n"
       "echo \"$team\" > " + LAB + "/team; echo \"$greet\" > " + LAB + "/greet")
b.nt('요청서대로 kubectl run 한 줄로 Pod 띄우기',
     '옆 팀이 `/tmp/request.txt` 에 Pod 요청서를 남겼습니다. YAML 파일을 쓰지 말고 `kubectl run` 한 줄로 요청서대로 Pod 를 띄우세요. 라벨 두 개와 환경 변수 하나가 모두 붙어 있어야 합니다.',
     '`kubectl run --help` 의 옵션 목록에서 라벨을 붙이는 옵션과 환경 변수를 넣는 옵션을 찾아보세요. 라벨이 여러 개면 쉼표로 잇습니다.',
     "cat /tmp/request.txt\n"
     "team=$(sed -n 's/.*team=//p' /tmp/request.txt)\n"
     "greet=$(sed -n 's/.*GREETING=//p' /tmp/request.txt)\n"
     "kubectl run greeter --image=nginx:1.27-alpine --labels=\"app=greeter,team=$team\" --env=\"GREETING=$greet\"\n"
     "kubectl wait --for=condition=ready pod/greeter --timeout=60s\n"
     "kubectl get pod greeter --show-labels\n"
     "kubectl exec greeter -- printenv GREETING\n\n"
     "# 값을 직접 보고 쳐도 된다: kubectl run greeter --image=nginx:1.27-alpine --labels=app=greeter,team=... --env=GREETING=...\n"
     "# --labels 를 주지 않으면 kubectl run 은 run=greeter 라벨 하나만 붙인다\n"
     "# --env 는 여러 번 쓸 수 있다(--env=A=1 --env=B=2)",
     REQ,
     [chk('Pod greeter 가 요청한 이미지와 라벨로 떠 있다',
          '[ "$(kubectl get pod greeter ' + N + ' -o jsonpath=\'{.spec.containers[0].image} {.metadata.labels.app} {.metadata.labels.team}\' 2>/dev/null)" = "nginx:1.27-alpine greeter $(cat ' + LAB + '/team)" ]'),
      chk('컨테이너에 요청한 환경 변수가 들어 있다',
          'g=$(kubectl get pod greeter ' + N + ' -o jsonpath=\'{.spec.containers[0].env[?(@.name=="GREETING")].value}\' 2>/dev/null); [ -n "$g" ] && [ "$g" = "$(cat ' + LAB + '/greet)" ]')])

# ---------- 2. Running 인데 준비 안 된 Pod ----------
READY = CLEAN + """
cat <<EOF | kubectl apply """ + N + """ -f - >/dev/null
apiVersion: apps/v1
kind: Deployment
metadata: {name: api}
spec:
  replicas: 4
  selector: {matchLabels: {app: api}}
  template:
    metadata: {labels: {app: api}}
    spec:
      terminationGracePeriodSeconds: 1
      containers:
      - name: main
        image: busybox:1.36
        command: [sleep, "7200"]
        """ + RES + """
        readinessProbe: {exec: {command: [test, -f, /tmp/ready]}, periodSeconds: 1}
EOF
for i in $(seq 90); do [ "$(kubectl get pods """ + N + """ -l app=api --field-selector=status.phase=Running --no-headers 2>/dev/null | wc -l)" -eq 4 ] && break; sleep 1; done
k=$(( $(od -An -N1 -tu1 /dev/urandom) % 2 + 1 ))
kubectl get pods """ + N + """ -l app=api -o jsonpath='{range .items[*]}{.metadata.name}{"\\n"}{end}' | shuf > /tmp/.p
head -n $k /tmp/.p | sort > """ + LAB + """/notready
for p in $(tail -n +$((k + 1)) /tmp/.p); do kubectl exec $p """ + N + """ -- touch /tmp/ready; done
rm -f /tmp/.p
for i in $(seq 30); do [ "$(kubectl get pods """ + N + """ -l app=api -o jsonpath='{.items[*].status.containerStatuses[0].ready}' | tr ' ' '\\n' | grep -c true)" -eq $((4 - k)) ] && break; sleep 1; done"""
b.nt('Running 인데 준비되지 않은 Pod 가려내기',
     'Deployment `api` 의 Pod 넷은 모두 STATUS 가 `Running` 입니다. 그런데 그중 일부는 준비 점검(readiness)을 통과하지 못해 요청을 받지 못하고 있습니다. '
     '준비되지 않은 Pod 의 이름을 한 줄에 하나씩 `/tmp/notready.txt` 에 쓰세요. Pod 는 고치지 않습니다.',
     '`kubectl get pods` 표에서 STATUS 말고 READY 칸(`준비된 컨테이너 수/전체`)을 보세요. 이유는 `kubectl describe pod` 의 Events 에 나옵니다.',
     "kubectl get pods -l app=api\n"
     "# READY 가 0/1 인 줄의 이름만 고른다\n"
     "kubectl get pods -l app=api --no-headers | awk '$2 == \"0/1\" {print $1}' > /tmp/notready.txt\n"
     "cat /tmp/notready.txt\n"
     "kubectl describe pod $(head -1 /tmp/notready.txt) | grep -i readiness\n\n"
     "# STATUS Running 은 컨테이너 프로세스가 돌고 있다는 뜻일 뿐이다. 요청을 받을 수 있는지는 READY 로 본다\n"
     "# 준비되지 않은 Pod 는 Service 의 Endpoints 에서 빠져 요청을 받지 않는다\n"
     "# jsonpath 로 보려면: kubectl get pods -l app=api -o jsonpath='{range .items[*]}{.metadata.name} {.status.containerStatuses[0].ready}{\"\\n\"}{end}'",
     READY,
     [chk('준비되지 않은 Pod 목록이 맞다',
          '[ -s ' + LAB + '/notready ] && [ "$(grep . /tmp/notready.txt 2>/dev/null | tr -d "[:blank:]\\r" | sed "s|^pod/||" | sort -u)" = "$(cat ' + LAB + '/notready)" ]')])

# ---------- 3. 고칠 수 없는 Pod 다시 만들기 ----------
RECREATE = CLEAN + "\nowner=ops-" + HEX + "\necho \"$owner\" > " + LAB + "/owner\n" + """cat <<EOF | kubectl apply """ + N + """ -f - >/dev/null
apiVersion: v1
kind: Pod
metadata:
  name: worker
  labels: {app: worker, tier: batch}
  annotations: {owner: $owner}
spec:
  terminationGracePeriodSeconds: 1
  containers:
  - name: main
    image: busybox:1.36
    command: [sleep, "7200"]
    """ + RES + """
    env:
    - {name: MODE, value: normal}
    - {name: LOG_LEVEL, value: info}
EOF
kubectl wait --for=condition=ready pod/worker """ + N + """ --timeout=90s >/dev/null 2>&1
kubectl get pod worker """ + N + """ -o jsonpath='{.metadata.uid}' > """ + LAB + "/uid"
b.nt('바꿀 수 없는 Pod 를 YAML 로 받아 다시 만들기',
     'Deployment 없이 혼자 떠 있는 Pod `worker` 의 환경 변수 `MODE` 를 `normal` 에서 `maintenance` 로 바꿔야 합니다. 먼저 `kubectl set env pod/worker MODE=maintenance` 를 실행해 보고 오류 메시지를 읽으세요.\n\n'
     '그다음 지금 Pod 의 정의를 YAML 로 받아 `MODE` 만 고친 뒤 Pod 를 다시 만드세요. 라벨, 어노테이션, 다른 환경 변수(`LOG_LEVEL`)는 그대로 남아야 하고, 새 Pod 가 Running 이어야 합니다.',
     '오류 메시지에 실행 중인 Pod 에서 바꿀 수 있는 필드가 나옵니다. `kubectl get pod worker -o yaml > 파일` 로 받아 고친 뒤, `kubectl replace` 의 `--force` 옵션(지우고 다시 만들기)이나 delete 뒤 apply 로 다시 만듭니다.',
     "kubectl set env pod/worker MODE=maintenance   # Forbidden: pod updates may not change fields other than ... image ...\n"
     "kubectl get pod worker -o yaml > /tmp/worker.yaml\n"
     "sed -i 's/value: normal/value: maintenance/' /tmp/worker.yaml\n"
     "grep -A1 'name: MODE' /tmp/worker.yaml\n"
     "kubectl replace --force -f /tmp/worker.yaml\n"
     "kubectl wait --for=condition=ready pod/worker --timeout=60s\n"
     "kubectl get pod worker -o jsonpath='{.spec.containers[0].env}{\"\\n\"}'\n\n"
     "# 실행 중인 Pod 는 이미지 등 몇 가지 말고는 고칠 수 없다. 그래서 보통 Pod 를 직접 띄우지 않고 Deployment 로 띄운다(Deployment 는 고치면 Pod 를 새로 만든다)\n"
     "# replace --force 는 지운 뒤 새로 만든다. 다시 만드는 동안 잠깐 Pod 가 없다\n"
     "# get -o yaml 에 붙은 status·uid·resourceVersion 은 다시 만들 때 서버가 새로 정한다",
     RECREATE,
     [chk('새로 만든 worker 의 MODE 가 바뀌었고 LOG_LEVEL 은 그대로다',
          'e=$(kubectl get pod worker ' + N + ' -o jsonpath=\'{.spec.containers[0].env[?(@.name=="MODE")].value} {.spec.containers[0].env[?(@.name=="LOG_LEVEL")].value}\' 2>/dev/null); [ "$e" = "maintenance info" ] && '
          '[ "$(kubectl get pod worker ' + N + ' -o jsonpath=\'{.metadata.uid}\' 2>/dev/null)" != "$(cat ' + LAB + '/uid)" ]'),
      chk('라벨과 어노테이션이 그대로 남았다',
          '[ "$(kubectl get pod worker ' + N + ' -o jsonpath=\'{.metadata.labels.app} {.metadata.labels.tier} {.metadata.annotations.owner}\' 2>/dev/null)" = "worker batch $(cat ' + LAB + '/owner)" ]'),
      chk('새 Pod 가 Running 이다',
          '[ "$(kubectl get pod worker ' + N + ' -o jsonpath=\'{.status.phase}\' 2>/dev/null)" = Running ]')])

# ---------- 4. 여러 Pod 중 오류를 낸 Pod 찾기 ----------
ERRS = CLEAN + """
cat <<'EOF' | kubectl apply """ + N + """ -f - >/dev/null
apiVersion: apps/v1
kind: Deployment
metadata: {name: shop}
spec:
  replicas: 4
  selector: {matchLabels: {app: shop}}
  template:
    metadata: {labels: {app: shop}}
    spec:
      terminationGracePeriodSeconds: 1
      containers:
      - name: main
        image: busybox:1.36
        command: [sh, -c, 'echo "shop started"; exec sleep 7200']
        """ + RES + """
EOF
kubectl rollout status deploy/shop """ + N + """ --timeout=120s >/dev/null 2>&1
k=$(( $(od -An -N1 -tu1 /dev/urandom) % 2 + 1 ))
kubectl get pods """ + N + """ -l app=shop -o jsonpath='{range .items[*]}{.metadata.name}{"\\n"}{end}' | shuf > /tmp/.p
head -n $k /tmp/.p | sort > """ + LAB + """/errpods
for p in $(cat /tmp/.p); do
  o=$(( $(od -An -N2 -tu2 /dev/urandom) % 9000 + 1000 ))
  if grep -qx "$p" """ + LAB + """/errpods; then m="ERROR payment gateway timeout order=$o"; else m="INFO payment ok order=$o"; fi
  kubectl exec $p """ + N + """ -- sh -c "echo 'GET /health 200' > /proc/1/fd/1; echo '$m' > /proc/1/fd/1; echo 'GET /health 200' > /proc/1/fd/1"
done
rm -f /tmp/.p
for i in $(seq 20); do [ "$(kubectl logs """ + N + """ -l app=shop 2>/dev/null | grep -c '^ERROR')" -eq $k ] && break; sleep 1; done"""
b.nt('Pod 넷 중 오류를 남긴 Pod 찾기',
     'Deployment `shop` 의 Pod 넷 중 일부가 결제 오류를 로그에 남겼습니다(`ERROR` 로 시작하는 줄). `kubectl logs deploy/shop` 으로 한 번 보고 끝내면 오류가 안 보일 수도 있습니다. '
     '오류를 남긴 Pod 의 이름을 한 줄에 하나씩 `/tmp/errpods.txt` 에 쓰세요. Pod 는 고치지 않습니다.',
     '`kubectl logs deploy/shop` 이 맨 위에 찍는 안내(`Found 4 pods, using ...`)를 읽어 보세요. 라벨로 여러 Pod 의 로그를 한꺼번에 보려면 `-l`, 줄마다 어느 Pod 의 줄인지 붙이려면 `--prefix` 를 씁니다.',
     "kubectl logs deploy/shop          # Found 4 pods, using pod/shop-xxxx : Pod 하나만 본다\n"
     "kubectl logs -l app=shop --prefix\n"
     "kubectl logs -l app=shop --prefix | grep 'ERROR'\n"
     "# [pod/shop-xxxx-yyyy/main] ERROR ... 의 pod/ 와 / 사이가 Pod 이름이다\n"
     "kubectl logs -l app=shop --prefix | grep 'ERROR' | sed 's|^\\[pod/\\([^/]*\\)/.*|\\1|' | sort -u > /tmp/errpods.txt\n"
     "cat /tmp/errpods.txt\n\n"
     "# Pod 마다 하나씩 봐도 된다: for p in $(kubectl get pods -l app=shop -o name); do echo $p; kubectl logs $p | grep ERROR; done\n"
     "# Deployment 의 Pod 는 같은 이미지라도 받은 요청이 달라 로그가 다르다. kubectl logs deploy/이름 은 그중 하나만 고른다\n"
     "# -l 로 여러 Pod 를 볼 때는 Pod 마다 마지막 10줄만 보여 준다. 더 보려면 --tail=-1(전부) 처럼 늘린다",
     ERRS,
     [chk('오류를 남긴 Pod 목록이 맞다',
          '[ -s ' + LAB + '/errpods ] && [ "$(grep . /tmp/errpods.txt 2>/dev/null | tr -d "[:blank:]\\r" | sed "s|^pod/||" | sort -u)" = "$(cat ' + LAB + '/errpods)" ]')])

# ---------- 5. 실제로 듣는 포트 ----------
PORT = CLEAN + """
cat <<'EOF' | kubectl apply """ + N + """ -f - >/dev/null
apiVersion: v1
kind: Pod
metadata: {name: legacy-web, labels: {app: legacy-web}}
spec:
  terminationGracePeriodSeconds: 1
  containers:
  - name: main
    image: busybox:1.36
    command: [sh, -c, 'mkdir -p /www && echo ok > /www/index.html && exec httpd -f -h /www -p $(( $(od -An -N2 -tu2 /dev/urandom) % 1000 + 8000 ))']
    ports: [{containerPort: 80}]
    """ + RES + """
EOF
kubectl wait --for=condition=ready pod/legacy-web """ + N + """ --timeout=90s >/dev/null 2>&1
for i in $(seq 20); do p=$(kubectl exec legacy-web """ + N + """ -- netstat -tln 2>/dev/null | awk '$6 == "LISTEN" {n = split($4, a, ":"); print a[n]; exit}'); [ -n "$p" ] && break; sleep 1; done
echo "$p" > """ + LAB + "/port"
b.nt('앱이 실제로 듣는 포트를 Pod 안에서 찾기',
     'Pod `legacy-web` 의 YAML 에는 `containerPort: 80` 이 적혀 있지만, 다른 Pod 에서 80 포트로 접속하면 연결이 거부됩니다. 앱이 시작할 때 포트를 스스로 정하는 옛 프로그램이라 YAML 과 다를 수 있습니다. '
     '컨테이너 **안에서** 앱이 실제로 듣고(LISTEN) 있는 TCP 포트 번호를 찾아 `/tmp/port.txt` 에 쓰세요.',
     '`kubectl exec Pod이름 -- 명령` 으로 컨테이너 안에서 명령을 실행합니다. busybox 에는 듣는 소켓을 보여 주는 `netstat` 이 있습니다(`-t` TCP, `-l` 듣는 것만, `-n` 숫자로).',
     "kubectl get pod legacy-web -o jsonpath='{.spec.containers[0].ports}{\"\\n\"}'   # 적혀 있는 것은 80\n"
     "kubectl exec legacy-web -- netstat -tln\n"
     "# 주소 칸(0.0.0.0:포트 또는 :::포트)의 마지막 : 뒤가 포트다\n"
     "kubectl exec legacy-web -- netstat -tln | awk '$6 == \"LISTEN\" {n = split($4, a, \":\"); print a[n]; exit}' > /tmp/port.txt\n"
     "cat /tmp/port.txt\n\n"
     "# containerPort 는 설명(문서)에 가깝다. 적지 않아도 앱은 그 포트를 듣고, 적어도 앱이 다른 포트를 들으면 소용없다\n"
     "# 프로세스 명령줄로도 볼 수 있다: kubectl exec legacy-web -- ps\n"
     "# Service 의 targetPort 는 앱이 실제로 듣는 이 포트와 맞아야 한다",
     PORT,
     [chk('적은 포트가 앱이 듣는 포트다',
          '[ -n "$(cat ' + LAB + '/port)" ] && [ "$(tr -d "[:space:]" < /tmp/port.txt 2>/dev/null)" = "$(cat ' + LAB + '/port)" ]')])

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    1: EX + '''cat /tmp/request.txt

# 요청서의 값을 옵션 자리에 그대로 옮긴다. 라벨 두 개는 쉼표로 잇는다
kubectl run greeter --image=nginx:1.27-alpine --labels=app=greeter,team=team-3fa1c2 --env=GREETING=hello-9b04de
kubectl wait --for=condition=ready pod/greeter --timeout=60s

# 라벨과 환경 변수가 요청서와 같은지 확인한다
kubectl get pod greeter --show-labels
kubectl exec greeter -- printenv GREETING

# --labels 를 주지 않으면 kubectl run 은 run=greeter 라벨 하나만 붙인다
# --env 는 여러 번 쓸 수 있다(--env=A=1 --env=B=2)''',
    4: EX + '''# Found 4 pods, using pod/... 라고 나온다. Pod 하나만 본다는 뜻이다
kubectl logs deploy/shop

# 라벨로 네 Pod 를 함께 보고, 줄마다 어느 Pod 의 것인지 붙인다
kubectl logs -l app=shop --prefix | grep ERROR

# [pod/shop-6c9d7f5b8-k2x4p/main] 에서 pod/ 와 / 사이가 Pod 이름이다. 나온 이름을 모두 한 줄에 하나씩 적는다
printf '%s\\n' shop-6c9d7f5b8-k2x4p shop-6c9d7f5b8-zt8qm > /tmp/errpods.txt
cat /tmp/errpods.txt

# Deployment 의 Pod 는 같은 이미지라도 받은 요청이 달라 로그가 다르다. kubectl logs deploy/이름 은 그중 하나만 고른다
# -l 로 여러 Pod 를 볼 때는 Pod 마다 마지막 10줄만 보여 준다. 더 보려면 --tail=-1(전부) 처럼 늘린다''',
    5: EX + '''# 적혀 있는 포트는 80 이다
kubectl get pod legacy-web -o jsonpath='{.spec.containers[0].ports}{"\\n"}'

# 실제로 듣는 포트를 본다. LISTEN 줄의 주소 칸에서 마지막 : 뒤가 포트다
kubectl exec legacy-web -- netstat -tln

echo 8437 > /tmp/port.txt

# containerPort 는 설명(문서)에 가깝다. 적지 않아도 앱은 그 포트를 듣고, 적어도 앱이 다른 포트를 들으면 소용없다
# 프로세스 명령줄로도 볼 수 있다: kubectl exec legacy-web -- ps
# Service 의 targetPort 는 앱이 실제로 듣는 이 포트와 맞아야 한다''',
})

if __name__ == '__main__':
    preview(b)
