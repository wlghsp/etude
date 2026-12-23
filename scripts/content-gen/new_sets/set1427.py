import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1427: 자원·kubectl 도구·Job·Service 심화(단원 62) 실습 전용 — 지켜보고 기다리는 kubectl. 실습 5개(퀴즈 없음). 뒤에 둘 세트: 302(로그와 디버깅 도구 2/2).
# 비교한 세트: 단원 62 의 233·484·492·500·653·671·702·725·771·813·946 과 퀴즈 174/300(wait)·178/301(Job)·182/302(로그),
#   k8s 분야 전체 실습 제목·풀이(DB 에서 뽑아 명령 이름으로 검색): 487:8(logs -l --prefix 로 보기만), 713:5(--timestamps 로 두 줄 간격),
#   725:5(job/이름 은 Pod 하나, -l 은 Pod 마다 10줄), 725:6·942:2(Job 끝 기다리기), 499:6(wait --for=delete), 499:7(원본 파일로 replace --force),
#   19:10·500:3 등(-w 로 지켜보기), 233(Job 만들기·로그·실패 이유).
#   같은 회차 형제 세트: 1429(logs --since 로 최근 10초, logs -f | grep -m1 로 한 Pod 의 줄 기다리기), 1431(실패한 Job 만 치우기·가장 오래 걸린 Job — 그래서 이 둘은 뺐다).
# 겹치지 않게 고른 것(풀이 검색 결과 0건: --max-log-requests, --since-time, --output-watch-events, --for=create, controller-uid):
#   ① Pod 7개 로그를 동시에 따라 보기: -f 는 5개 넘으면 거부된다(--max-log-requests), 이어서 쌓이는지 채점이 새 줄을 찍어 확인
#   ② 배포 시각(한국 시각, 절대 시각) 이후의 로그만 고르기: --since-time (1429 는 지금부터 거꾸로 몇 초 --since, 713:5 는 시각을 붙여 간격 계산)
#   ③ Pod 가 지워지고 새로 생기는 사건을 종류와 함께 기록: get -w --output-watch-events (기존 -w 는 상태 바뀜 보기만)
#   ④ 아직 없는 Secret 이 생길 때까지 기다리는 스크립트: wait --for=create (기존 wait 는 condition·delete·jsonpath)
#   ⑤ 원본 파일 없이 끝난 Job 을 같은 이름으로 다시 돌리기: get -o yaml 에 든 controller-uid 셀렉터·라벨이 create 를 막는다 (499:7 은 깨끗한 원본 파일)
# 샌드박스 사실(이 클러스터 k3s v1.36.2, kubectl v1.36.2 에서 확인): -f -l 로 Pod 6개 이상이면 "maximum allowed concurrency is 5" 오류,
#   -f 없이 -l 은 제한 없음. 컨테이너 PID 1 의 표준 출력(/proc/1/fd/1)에 쓴 줄은 kubectl logs 에 나온다. --since-time 은 +09:00 시각도 받는다.
#   --output-watch-events 는 -o name 에서는 사건 종류를 찍지 않고 기본 표에서는 EVENT 칸을 찍는다. wait --for=create 는 이미 있으면 바로 끝난다.
#   get job -o yaml 을 지우고 create 하면 "`selector` not auto-generated" 와 controller-uid 라벨 오류, controller-uid 줄만 빼면 만들어진다.
# 기대값은 setup 이 /var/tmp/.lab1427 에 남기거나 채점이 그때 만든다. 쿼터(pods 12) 때문에 매 setup 이 앞 워크로드와 백그라운드 kubectl 을 치운다. 실습은 $NS 네임스페이스.

DOCS = [{"title": "kubectl logs", "url": "https://kubernetes.io/docs/reference/kubectl/generated/kubectl_logs/"},
        {"title": "kubectl get (--watch, --output-watch-events)", "url": "https://kubernetes.io/docs/reference/kubectl/generated/kubectl_get/"},
        {"title": "kubectl wait", "url": "https://kubernetes.io/docs/reference/kubectl/generated/kubectl_wait/"},
        {"title": "Job 의 셀렉터 지정", "url": "https://kubernetes.io/docs/concepts/workloads/controllers/job/#specifying-your-own-pod-selector"}]

b = SetBuilder(1427, '지켜보고 기다리는 kubectl 손연습: Pod 일곱 개 로그 함께 따라 보기, 배포 시각 이후 로그만, 지워지고 생기는 Pod 기록, Secret 이 생길 때까지 기다리기, 원본 없이 Job 다시 돌리기',
               '장애 대응과 배포 스크립트에서 자주 하는 "지켜보기·기다리기" kubectl 작업을 직접 해 봅니다. Pod 여러 개의 로그를 한 터미널에서 따라 보다 걸리는 동시 스트림 제한을 풀고, '
               '배포한 시각 이후의 로그만 골라 읽고, Pod 가 지워지고 새로 생기는 순간을 사건 종류와 함께 기록하고, 아직 없는 Secret 이 생길 때까지 기다리는 스크립트를 만들고, '
               '원본 파일이 없는 Job 을 같은 이름으로 다시 돌립니다.',
               'k8s', 'k8s', 62, 119, '🧰', DOCS, 1427)
b.use_case = '여러 Pod 의 로그나 Pod 변화를 한꺼번에 지켜보고, 배포 스크립트가 필요한 오브젝트를 기다리게 하고, 끝난 Job 을 다시 돌릴 때 써요.'

H = '/var/tmp/.lab1427'
RES = 'resources: {requests: {cpu: 10m, memory: 16Mi}, limits: {cpu: 50m, memory: 32Mi}}'
# 앞 과제가 남긴 워크로드와 백그라운드 kubectl 을 치운다(쿼터 pods 12). Pod 가 사라질 때까지 기다린다.
WIPE = ("pkill -f '^kubectl (logs|proxy|get|wait)' 2>/dev/null; "
        'kubectl -n "$NS" delete deploy,sts,ds,job,cronjob,svc --all --ignore-not-found --wait=false >/dev/null 2>&1; '
        'for i in $(seq 1 60); do kubectl -n "$NS" delete pod --all --grace-period=1 --wait=false >/dev/null 2>&1; '
        '[ -z "$(kubectl -n "$NS" get pod -o name 2>/dev/null)" ] && break; sleep 1; done; ')

def clean():
    return ("rm -rf /tmp/*.txt /tmp/*.yaml /tmp/*.log /tmp/*.sh " + H + "; mkdir -p " + H + "; " + WIPE).strip()

# ---------- 1. Pod 일곱 개의 로그를 함께 따라 보기 ----------
S1 = clean() + """
kubectl apply -n "$NS" -f - >/dev/null <<EOF
apiVersion: apps/v1
kind: Deployment
metadata: {name: chat}
spec:
  replicas: 7
  selector:
    matchLabels: {app: chat}
  template:
    metadata:
      labels: {app: chat}
    spec:
      terminationGracePeriodSeconds: 1
      containers:
      - name: main
        image: busybox:1.36
        command: [sh, -c, 'echo "chat server ready"; exec sleep 7200']
        """ + RES + """
EOF
kubectl rollout status deploy/chat -n "$NS" --timeout=150s >/dev/null 2>&1
true"""
FOLLOW_CHK = ('t=f$(cut -c1-8 /proc/sys/kernel/random/uuid); pods=$(kubectl get pods -n "$NS" -l app=chat --field-selector=status.phase=Running -o name | sed "s#^pod/##"); '
              'n=$(echo "$pods" | grep -c .); [ "$n" -ge 6 ] || exit 1; '
              'for p in $pods; do kubectl exec -n "$NS" "$p" -- sh -c "echo probe-$t > /proc/1/fd/1" >/dev/null 2>&1; done; '
              'i=0; while [ $i -lt 16 ]; do ok=0; for p in $pods; do grep -F "probe-$t" /tmp/chat.log 2>/dev/null | grep -qF "$p" && ok=$((ok+1)); done; '
              '[ "$ok" = "$n" ] && exit 0; i=$((i+1)); sleep 0.5; done; exit 1')
b.nt('Pod 일곱 개의 로그를 한 화면에서 따라 보기',
     '채팅 서버 Deployment `chat` 은 Pod 가 7개입니다. 간헐적인 오류가 어느 Pod 에서 나는지 잡으려고, 7개 Pod 의 로그를 **한 명령으로 동시에 따라 보며** `/tmp/chat.log` 에 계속 쌓아 두려고 합니다.\n\n'
     '- 각 줄 앞에는 **어느 Pod 의 줄인지** 표시돼야 합니다.\n'
     '- 명령은 끄지 말고 **백그라운드로 켜 둔 채** 두세요. 채점은 7개 Pod 모두에 새 줄을 하나씩 찍고, 그 줄이 몇 초 안에 Pod 이름과 함께 `/tmp/chat.log` 에 들어오는지 봅니다.\n'
     '- 이미 찍힌 로그를 한 번 받아 두는 것으로는 안 됩니다. 새로 생기는 줄을 따라가야 합니다.',
     '`kubectl logs -f` 는 끝내지 않고 새로 생기는 줄을 계속 따라 보여 줍니다. 라벨로 여러 Pod 를 고르는 `-l` 과 함께 쓰면 Pod 가 많을 때 오류가 나는데, 오류 메시지가 알려 주는 옵션(`kubectl logs --max-log-requests` 는 동시에 여는 로그 스트림 수)을 읽어 보세요. 줄 앞에 Pod 이름을 붙이는 옵션은 `--prefix` 입니다. 명령 끝에 `&` 를 붙이면 터미널을 계속 쓸 수 있습니다.',
     "kubectl get pods -n $NS -l app=chat\n"
     "kubectl logs -f -l app=chat -n $NS          # error: you are attempting to follow 7 log streams, but maximum allowed concurrency is 5\n"
     "nohup kubectl logs -f -l app=chat -n $NS --prefix --max-log-requests=10 > /tmp/chat.log 2>&1 &\n"
     "sleep 3; head -3 /tmp/chat.log               # [pod/chat-xxxx/main] chat server ready\n\n"
     "# -f 로 따라 볼 때 kubectl 은 기본으로 스트림 5개까지만 연다. Pod 가 그보다 많으면 --max-log-requests 로 한도를 올린다. -f 가 없으면 이 제한에 걸리지 않지만 새 줄을 따라가지 않는다",
     S1, [chk('Pod 마다 새로 찍힌 줄이 Pod 이름과 함께 몇 초 안에 쌓인다', FOLLOW_CHK)])

# ---------- 2. 배포 시각 이후의 로그만 ----------
# 2초 간격으로 9줄을 찍고 멈춘다. 배포 시각은 k-1 번째 줄 바로 다음 정각 초다(k-1 번째 줄과는 1초 안, k 번째 줄과는 1초 넘게 떨어진다. 2026-12-22 측정 예: 58.93초 줄 뒤 59초).
S2 = clean() + """
kubectl apply -n "$NS" -f - >/dev/null <<'EOF'
apiVersion: v1
kind: Pod
metadata: {name: api}
spec:
  terminationGracePeriodSeconds: 1
  containers:
  - name: main
    image: busybox:1.36
    command: [sh, -c, 'i=0; while [ $i -lt 9 ]; do echo "GET /orders id=$(cut -c1-8 /proc/sys/kernel/random/uuid) status=200"; i=$((i+1)); sleep 2; done; exec sleep 7200']
    """ + RES + """
EOF
kubectl wait --for=condition=Ready pod/api -n "$NS" --timeout=90s >/dev/null 2>&1
for i in $(seq 1 40); do [ "$(kubectl logs api -n "$NS" 2>/dev/null | grep -c '^GET ')" = 9 ] && break; sleep 1; done
kubectl logs api -n "$NS" --timestamps > """ + H + """/all.txt
k=$(( 3 + $(od -An -N1 -tu1 /dev/urandom | tr -d ' ') % 5 ))
prev=$(sed -n "$((k-1))p" """ + H + """/all.txt | cut -c1-19)
e=$(( $(date -u -D '%Y-%m-%dT%H:%M:%S' -d "$prev" +%s) + 1 ))
echo "배포 완료 시각: $(date -u -d @$((e + 32400)) +%Y-%m-%dT%H:%M:%S)+09:00 (한국 시각)" > /tmp/deploy.txt
sed -n "$k,\\$p" """ + H + """/all.txt | sed 's/.* id=\\([0-9a-f]*\\) .*/\\1/' > """ + H + """/after.txt
true"""
b.nt('배포 시각 이후에 들어온 요청만 골라내기',
     'Pod `api` 의 로그에는 요청 한 건마다 `GET /orders id=<요청 id> status=200` 줄이 찍혀 있습니다(앱이 시각을 찍지 않습니다). 새 설정을 배포한 시각이 `/tmp/deploy.txt` 에 **한국 시각**으로 적혀 있습니다.\n\n'
     '**배포 시각과 같거나 그 뒤에** 로그에 찍힌 요청의 id 만 `/tmp/after.txt` 에 한 줄에 하나씩 저장하세요(예: `1b5fa6d3`). 배포 전에 찍힌 요청은 넣지 않습니다.\n\n'
     '- 로그 줄은 이미 다 찍혔고 더 늘지 않습니다.',
     '`kubectl logs` 는 각 줄이 언제 찍혔는지 알고 있습니다. `kubectl logs --help` 에서 시각을 기준으로 줄을 거르는 옵션을 찾아보세요(`kubectl logs --since-time` 은 그 시각 이후의 줄만 보여 줍니다). 이 옵션은 `+09:00` 처럼 시간대가 붙은 시각도 받습니다. 시각을 붙여 보는 `--timestamps` 는 UTC 로 찍힙니다.',
     "cat /tmp/deploy.txt\n"
     "T=$(grep -o '[0-9-]*T[0-9:]*+09:00' /tmp/deploy.txt)\n"
     "kubectl logs api -n $NS --timestamps | head -3                    # 2026-..Z GET /orders id=... (UTC)\n"
     "kubectl logs api -n $NS --since-time=\"$T\" --timestamps          # 배포 시각 이후 줄만\n"
     "kubectl logs api -n $NS --since-time=\"$T\" | sed 's/.* id=\\([0-9a-f]*\\) .*/\\1/' > /tmp/after.txt\ncat /tmp/after.txt\n\n"
     "# --since-time 은 시각을 RFC3339 로 받는다(+09:00 도 된다). 로그 시각은 kubelet 이 줄을 받은 때이고 --timestamps 는 UTC 로 보여 준다. 한국 시각과 바로 비교하면 9시간 어긋난다",
     S2, [chk('배포 뒤의 요청 id 만 빠짐없이 저장돼 있다',
              '[ -s ' + H + '/after.txt ] && [ "$(tr -d " \\r\\t" 2>/dev/null < /tmp/after.txt | grep -v "^$" | sort)" = "$(sort ' + H + '/after.txt)" ]')])

# ---------- 3. Pod 가 사라지고 생기는 순간 기록하기 ----------
S3 = clean() + """
kubectl apply -n "$NS" -f - >/dev/null <<'EOF'
apiVersion: apps/v1
kind: Deployment
metadata: {name: orders}
spec:
  replicas: 3
  selector:
    matchLabels: {app: orders}
  template:
    metadata:
      labels: {app: orders}
    spec:
      terminationGracePeriodSeconds: 1
      containers:
      - name: main
        image: busybox:1.36
        command: [sleep, "7200"]
        """ + RES + """
EOF
kubectl rollout status deploy/orders -n "$NS" --timeout=90s >/dev/null 2>&1
true"""
# 채점이 Pod 하나를 지우고, 그 Pod 의 DELETED 줄과 새로 생긴 Pod 의 ADDED 줄이 사건 종류와 함께 기록되는지 본다
WATCH_CHK = ('before=$(kubectl get pods -n "$NS" -l app=orders -o name | sed "s#^pod/##"); '
             'p=$(kubectl get pods -n "$NS" -l app=orders --field-selector=status.phase=Running -o name | head -1 | sed "s#^pod/##"); [ -n "$p" ] || exit 1; '
             'kubectl delete pod "$p" -n "$NS" --grace-period=1 --wait=false >/dev/null 2>&1; '
             'i=0; while [ $i -lt 22 ]; do sleep 0.5; i=$((i+1)); '
             'grep -Eq "^DELETED[[:space:]]+$p([[:space:]]|$)" /tmp/pod-events.log 2>/dev/null || continue; '
             'for n in $(grep -E "^ADDED[[:space:]]" /tmp/pod-events.log | awk \'{print $2}\'); do echo "$before" | grep -qx "$n" || exit 0; done; done; exit 1')
b.nt('Pod 가 사라지고 새로 생기는 순간을 사건 종류와 함께 기록하기',
     'Deployment `orders` 의 Pod 가 가끔 사라졌다가 새로 생긴다는 제보가 있습니다. 언제 어떤 Pod 가 지워지고 새로 생기는지 남기려고, `app=orders` Pod 의 변화를 **계속 지켜보며** `/tmp/pod-events.log` 에 쌓아 두려 합니다.\n\n'
     '- 각 줄에 **무슨 일이 있었는지(사건 종류: 생김·바뀜·지워짐)** 가 Pod 이름과 함께 보여야 합니다. kubectl 의 기본 표 모양으로 남기세요(한 줄에 사건 종류, 이름 순서).\n'
     '- 명령은 **백그라운드로 켜 둔 채** 두세요. 채점은 Pod 하나를 지운 뒤, 그 Pod 가 지워진 줄과 대신 새로 생긴 Pod 의 줄이 몇 초 안에 기록되는지 봅니다.',
     '`kubectl get` 에 `--watch`(`-w`)를 붙이면 끝나지 않고 바뀔 때마다 줄을 더 찍습니다. 하지만 기본 출력에는 그 줄이 생김인지 지워짐인지가 없습니다. `kubectl get --help` 에서 watch 사건의 종류를 함께 찍는 옵션(`kubectl get --output-watch-events`)을 찾아보세요. 명령 끝의 `&` 로 백그라운드에 둡니다.',
     "timeout 5 kubectl get pods -n $NS -l app=orders -w          # 바뀔 때마다 줄이 늘지만 무슨 사건인지는 없다 (손으로는 Ctrl+C 로 끈다)\n"
     "nohup kubectl get pods -n $NS -l app=orders --watch --output-watch-events > /tmp/pod-events.log 2>&1 &\n"
     "sleep 2; cat /tmp/pod-events.log                           # EVENT  NAME ... / ADDED  orders-xxxx ...\n"
     "kubectl delete pod -n $NS $(kubectl get pods -n $NS -l app=orders -o name | head -1 | cut -d/ -f2) --grace-period=1\n"
     "sleep 3; tail -5 /tmp/pod-events.log                       # MODIFIED ... / DELETED orders-xxxx / ADDED orders-yyyy\n\n"
     "# --watch 는 처음에 지금 목록을 찍고 그 뒤 바뀐 것만 찍는다. --output-watch-events 를 붙이면 맨 앞에 ADDED·MODIFIED·DELETED 칸이 생긴다. 지워진 Pod 는 DELETED 로, 컨트롤러가 대신 만든 Pod 는 ADDED 로 남는다",
     S3, [chk('지운 Pod 와 새로 생긴 Pod 가 사건 종류와 함께 몇 초 안에 기록된다', WATCH_CHK)])

# ---------- 4. Secret 이 생길 때까지 기다리는 스크립트 ----------
S4 = clean() + """
kubectl delete secret -n "$NS" -l etude-lab=1427 --ignore-not-found >/dev/null 2>&1
true"""
# 채점이 스크립트를 먼저 띄우고 2~4초 뒤에 Secret 을 만든다. 만들기 전에는 끝나지 않아야 하고, 만든 뒤 몇 초 안에 지문을 찍고 0 으로 끝나야 한다
def wait_chk():
    return ('n=cert-$(cut -c1-6 /proc/sys/kernel/random/uuid); v=fp-$(cut -c1-8 /proc/sys/kernel/random/uuid); d=$((2 + $(od -An -N1 -tu1 /dev/urandom | tr -d " ") % 3)); '
            '[ -f /tmp/wait-cert.sh ] || exit 1; '
            'sh /tmp/wait-cert.sh "$n" > /tmp/.wc.out 2>/dev/null & pid=$!; sleep $d; '
            'st=$(cut -d" " -f3 /proc/$pid/stat 2>/dev/null); early=0; { [ -z "$st" ] || [ "$st" = Z ]; } && early=1; '
            'kubectl create secret generic "$n" -n "$NS" --from-literal=fingerprint="$v" >/dev/null 2>&1; kubectl label secret "$n" -n "$NS" etude-lab=1427 >/dev/null 2>&1; '
            'i=0; while [ $i -lt 12 ]; do st=$(cut -d" " -f3 /proc/$pid/stat 2>/dev/null); { [ -z "$st" ] || [ "$st" = Z ]; } && break; i=$((i+1)); sleep 0.5; done; '
            'pkill -P $pid 2>/dev/null; kill $pid 2>/dev/null; wait $pid; rc=$?; kubectl delete secret "$n" -n "$NS" --wait=false >/dev/null 2>&1; '
            '[ "$early" = 0 ] && [ "$rc" = 0 ] && [ "$(grep -v "^$" /tmp/.wc.out | tail -1 | tr -d " \\r")" = "$v" ]')
# 이미 있는 Secret 으로 부르면 3초 안에 지문을 찍고 0 으로 끝나야 한다(정해진 시간만 sleep 하는 스크립트를 막는다)
def exist_chk():
    return ('n=cert-$(cut -c1-6 /proc/sys/kernel/random/uuid); v=fp-$(cut -c1-8 /proc/sys/kernel/random/uuid); [ -f /tmp/wait-cert.sh ] || exit 1; '
            'kubectl create secret generic "$n" -n "$NS" --from-literal=fingerprint="$v" >/dev/null 2>&1; kubectl label secret "$n" -n "$NS" etude-lab=1427 >/dev/null 2>&1; '
            'sh /tmp/wait-cert.sh "$n" > /tmp/.wc.out 2>/dev/null & pid=$!; '
            'done=0; i=0; while [ $i -lt 6 ]; do sleep 0.5; i=$((i+1)); st=$(cut -d" " -f3 /proc/$pid/stat 2>/dev/null); { [ -z "$st" ] || [ "$st" = Z ]; } && { done=1; break; }; done; '
            'pkill -P $pid 2>/dev/null; kill $pid 2>/dev/null; wait $pid; rc=$?; kubectl delete secret "$n" -n "$NS" --wait=false >/dev/null 2>&1; '
            '[ "$done" = 1 ] && [ "$rc" = 0 ] && [ "$(grep -v "^$" /tmp/.wc.out | tail -1 | tr -d " \\r")" = "$v" ]')
b.nt('Secret 이 만들어질 때까지 기다렸다가 읽는 스크립트',
     '인증서 발급 시스템이 Secret 을 **언제 만들어 줄지 모릅니다.** 배포 스크립트는 Secret 이 생길 때까지 기다렸다가 그 안의 `fingerprint` 값을 읽어 다음 단계로 넘겨야 합니다.\n\n'
     '`/tmp/wait-cert.sh` 를 만드세요. `sh /tmp/wait-cert.sh Secret이름` 으로 실행하면:\n\n'
     '1. 지금 네임스페이스에 그 이름의 Secret 이 **생길 때까지 기다리고**(이미 있으면 바로 넘어갑니다),\n'
     '2. 생기면 Secret 의 `fingerprint` 키 값을 **풀어서(디코드해서)** 마지막 줄에 출력하고 종료 코드 0 으로 끝납니다.\n\n'
     '- 채점은 스크립트를 먼저 실행해 두고 몇 초 뒤에 Secret 을 만듭니다. 만들기 전에 끝나면 안 되고, 만든 뒤에는 몇 초 안에 끝나야 합니다. Secret 을 먼저 만들어 두고 부르는 경우도 보는데, 이때는 2~3초 안에 끝나야 합니다.\n'
     '- 시험해 볼 때는 다른 터미널 없이도 `kubectl create secret generic test-cert --from-literal=fingerprint=abc` 를 뒤에서(`(sleep 5; 명령) &`) 실행해 보면 됩니다.',
     '`kubectl wait` 는 조건(`condition=...`)이나 삭제(`--for=delete`)뿐 아니라 **아직 없는 오브젝트가 생기는 것**도 기다릴 수 있습니다(`kubectl wait --for=create`). 기다리는 시간 한도(`--timeout`)를 넉넉히 주세요. Secret 의 값은 base64 로 들어 있으니 `-o jsonpath` 로 꺼낸 뒤 `base64 -d` 로 풉니다.',
     "cat > /tmp/wait-cert.sh <<'EOF'\n#!/bin/sh\n# 사용법: sh /tmp/wait-cert.sh Secret이름\n"
     "kubectl wait --for=create secret/\"$1\" --timeout=600s >/dev/null || exit 1\n"
     "kubectl get secret \"$1\" -o jsonpath='{.data.fingerprint}' | base64 -d\necho\nEOF\n"
     "(sleep 4; kubectl create secret generic test-cert -n $NS --from-literal=fingerprint=abc) &\n"
     "sh /tmp/wait-cert.sh test-cert          # 4초쯤 기다렸다가 abc\nkubectl delete secret test-cert -n $NS\n\n"
     "# --for=create 는 오브젝트가 생기면 끝나고, 이미 있으면 바로 끝난다. 정해진 시간만 sleep 하면 늦게 생기면 놓치고 일찍 생기면 시간을 버린다. Secret 의 data 는 base64 라서 풀어야 원래 값이 나온다",
     S4, [chk('Secret 이 생길 때까지 기다렸다가 풀어 낸 지문을 출력하고 끝난다', wait_chk()),
          chk('Secret 이 이미 있으면 기다리지 않고 바로 끝난다', exist_chk())])

# ---------- 5. 원본 파일 없이 끝난 Job 다시 돌리기 ----------
S5 = clean() + """
r=r$(cut -c1-6 /proc/sys/kernel/random/uuid)
kubectl apply -n "$NS" -f - >/dev/null <<EOF
apiVersion: batch/v1
kind: Job
metadata:
  name: migrate
  labels: {team: data}
spec:
  backoffLimit: 1
  template:
    metadata:
      labels: {app: migrate}
    spec:
      restartPolicy: Never
      terminationGracePeriodSeconds: 1
      containers:
      - name: main
        image: busybox:1.36
        env:
        - {name: SCHEMA_REV, value: "$r"}
        command: [sh, -c, 'echo "migrated schema to \\$SCHEMA_REV"']
        """ + RES + """
EOF
kubectl wait --for=condition=complete job/migrate -n "$NS" --timeout=90s >/dev/null 2>&1
echo "$r" > """ + H + """/rev
kubectl get job migrate -n "$NS" -o jsonpath='{.metadata.uid}' > """ + H + """/uid
true"""
MJ = lambda p: 'kubectl get job migrate -n "$NS" -o jsonpath=\'' + p + '\' 2>/dev/null'
b.nt('원본 파일이 없는 Job 을 같은 이름으로 한 번 더 돌리기',
     'Job `migrate` 는 DB 스키마 변경을 한 번 돌리고 성공으로 끝났습니다. 데이터를 다시 받아 와서 **같은 Job 을 같은 이름으로 한 번 더** 돌려야 하는데, 이 Job 을 만든 원본 YAML 파일은 남아 있지 않습니다.\n\n'
     '- 이름은 `migrate` 그대로, 설정(이미지·명령·환경 변수)은 지금 Job 과 똑같아야 합니다.\n'
     '- 새로 만든 Job 이 성공으로 끝나야 합니다.\n'
     '- Job 을 지우면 그 설정도 함께 사라지니 순서에 주의하세요. (설정을 잃었다면 문제를 다시 시작하세요.)',
     '클러스터에 있는 Job 의 YAML 을 받아 두고, 지운 뒤 그 파일로 만들어 보세요. 거절되면 오류 메시지가 가리키는 칸(셀렉터와 Pod 템플릿의 라벨)을 받아 둔 파일에서 찾아보세요. 그 값들은 누가 넣었고, 새 Job 에서도 같아야 할까요?',
     "kubectl get job migrate -n $NS -o yaml > /tmp/migrate.yaml\n"
     "kubectl delete job migrate -n $NS\n"
     "kubectl create -n $NS -f /tmp/migrate.yaml        # spec.selector: `selector` not auto-generated, labels[controller-uid]: must be '<새 uid>'\n"
     "grep -n controller-uid /tmp/migrate.yaml         # 셀렉터와 템플릿 라벨에 옛 Job 의 uid 가 박혀 있다\n"
     "grep -v controller-uid /tmp/migrate.yaml > /tmp/migrate2.yaml\n"
     "kubectl create -n $NS -f /tmp/migrate2.yaml\n"
     "kubectl wait --for=condition=complete job/migrate -n $NS --timeout=90s\nkubectl logs job/migrate -n $NS\n\n"
     "# Job 컨트롤러는 만들 때 자기 uid 로 셀렉터와 Pod 라벨(controller-uid)을 채운다. 받아 둔 YAML 에는 옛 uid 가 남아 있어서 새 Job 에 쓸 수 없다. 이 줄들을 빼면 새 uid 로 다시 채워진다",
     S5, [chk('같은 이름의 Job 이 새로 만들어졌다', 'u=$(' + MJ('{.metadata.uid}') + '); [ -n "$u" ] && [ "$u" != "$(cat ' + H + '/uid)" ]'),
          chk('새 Job 이 성공으로 끝났다', '[ "$(' + MJ('{.status.conditions[?(@.type=="Complete")].status}') + ')" = True ]'),
          chk('환경 변수가 원래 값 그대로이고 새 Pod 가 그 값으로 돌았다',
              'r=$(cat ' + H + '/rev); [ -n "$r" ] && [ "$(' + MJ('{.spec.template.spec.containers[0].env[?(@.name=="SCHEMA_REV")].value}') + ')" = "$r" ] && '
              'kubectl logs job/migrate -n "$NS" 2>/dev/null | grep -qx "migrated schema to $r"')])

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    2: EX + '''cat /tmp/deploy.txt

# 파일에 적힌 시각을 그대로 넣어, 그 시각 이후 줄만 본다. --timestamps 의 시각은 UTC 라 9시간 이르다
kubectl logs api -n $NS --since-time=2026-12-22T18:30:05+09:00 --timestamps

# id= 뒤의 값만 남겨 저장한다
kubectl logs api -n $NS --since-time=2026-12-22T18:30:05+09:00 | grep -o 'id=[0-9a-f]*' | cut -d= -f2 > /tmp/after.txt
cat /tmp/after.txt

# --since-time 은 시각을 RFC3339 로 받는다(+09:00 도 된다). 로그 시각은 kubelet 이 줄을 받은 때이고 --timestamps 는 UTC 로 보여 준다. 한국 시각과 바로 비교하면 9시간 어긋난다''',
})

if __name__ == '__main__':
    preview(b)
