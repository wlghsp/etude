import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 813: 메모리를 실제 값으로 읽고 고치기 — cgroup 사용량, 컨테이너가 모르는 한도, 메모리 볼륨, exec 의 몫, OOM 순서, 사본 시험 (단원 62 실습 9, 자원·kubectl 도구·Job·Service 심화).
# 측정(2026-11-27, 로컬 k3d v1.35.5+k3s1, 학습자 edit 역할, etude-k8s 의 kubectl v1.36.2):
#  - 실행 중인 Pod 에 임시 컨테이너를 붙이는 patch pods/ephemeralcontainers 는 can-i 는 yes 인데 실제로는 Forbidden. 제자리 자원 변경(pods/resize)도 Forbidden(cannot get resource "pods/resize").
#    그래서 임시 컨테이너·제자리 리사이즈 문제는 만들지 않고, 사본(--copy-to)만 쓴다.
#  - 컨테이너 cgroup 은 v2 이고 memory.oom.group=1 이다: 자식 프로세스 하나만 OOM 대상이어도 컨테이너 전체가 137/OOMKilled 로 죽는다(퀴즈 근거).
#  - memory.current 는 디스크 파일 캐시(file)까지 합쳐 한도 근처까지 차지만 OOM 은 나지 않는다. 메모리 볼륨(emptyDir medium: Memory)에 쓴 만큼은 shmem 이고 한도에 그대로 잡힌다(tmpfs2 실험: 20MB+50MB > 64Mi 로 OOMKilled).
#  - kubectl debug --copy-to --container=app --env=… 는 그 컨테이너의 env 목록을 통째로 바꾼다(주지 않은 원본 변수는 사본에서 사라진다). --set-image 또는 명령이 없으면 거부되고, baseline 네임스페이스에서는 --profile=baseline 이 필요하다.
#  - 컨테이너 안의 free 는 노드 전체(7.9GB) 메모리를 보여 주고, cgroup 의 memory.max 가 컨테이너 한도다. kubectl exec 로 띄운 명령도 그 컨테이너의 cgroup 에서 돈다(busybox sort 가 64Mi 컨테이너를 죽임).
#  - oom_score_adj: Burstable 은 1000 - 1000*(컨테이너 메모리 requests / 노드 메모리)(요청이 클수록 낮다), Guaranteed 는 -997. 이 네임스페이스는 LimitRange 가 기본값을 채워 BestEffort 가 없다.
# 겹침 점검(DB 의 k8s 터미널·퀴즈 전체, 같은 단원 170/178/182/299/301/302/500/725/771, 형제 파일 641~812):
#  - 339·23·11(OOMKilled 를 describe 로 보고 한도를 키우기)·483·500·654·756·805(재시작 사유·종료 코드·Pod 종류 가르기)·720(디스크 emptyDir sizeLimit 으로 쫓겨난 Pod)·351(LimitRange 기본값 읽기)·809(anon+shmem 으로 requests 맞추기, 쿼터)
#    ·725:1(CPU cgroup)·494(메모리 emptyDir 를 만들어 보기)·633/771(--copy-to 로 명령·이미지 바꾼 사본)은 이 세트가 건드리지 않는다. 사유 읽기와 "한도를 키워 고치기"는 한 과제도 없다.
#  1 한도에 붙은 Pod 셋 중 진짜 위험한 것: memory.current 가 가장 높은 쪽은 디스크 캐시라 안전하고, 메모리 볼륨(shmem)을 합쳐야 가장 위험한 Pod 가 나온다. 809 는 한 Pod 의 requests 값을 정하는 용도라 비교·순위는 다르다.
#  2 시작 스크립트가 free 로 힙을 정해 OOMKilled: 한도(128Mi)는 두고 ConfigMap 스크립트만 cgroup 한도에서 계산하게 고친다. 채점은 한도를 40Mi 로 바꾼 시험 Pod 에서 스크립트를 다시 돌려 하드코딩을 막는다.
#  3 사본에서 환경 변수 하나만 바꿔 먼저 시험하기: --env 가 env 목록을 통째로 바꾸는 함정. 633:4·771:6 은 명령·이미지를 바꾼 사본이다.
#  4 노드 메모리가 모자랄 때 먼저 죽을 Pod 순서를 /proc/1/oom_score_adj 로 읽기. 170·500:2 는 QoS 등급 이론/만들기, 690 은 리눅스 프로세스의 oom_score_adj 설정이다.
#  5 서비스 중인 Pod 안에서 큰 파일을 sort 로 집계하면 컨테이너가 죽는다: 집계는 안전하게(밖으로 흘려 보내기·메모리를 안 쓰는 집계). 497 은 파일 넣기, 484·771:5 는 cp 로 가져오기였다.
#  6 메모리 볼륨(medium: Memory)에 쓴 파일 때문에 OOMKilled: 한도·명령은 두고 볼륨 종류만 바꾼다. 494 는 마운트 만들기, 720 은 디스크 볼륨 한도 초과.
# 퀴즈: 자식 프로세스의 OOM(oom.group), memory.stat 의 anon, 사본 시험 순서. 130·170·299·339 의 선택지·빈칸과 다르다.
# 이미지는 busybox:1.36 만 쓴다(quest-images.txt 에 있음). 모든 Pod 의 종료 유예는 1초, CPU 한도는 100m 이하, 객체에는 라벨 lab=s813 을 붙이고 setup 이 먼저 치운다.

K = 'kubectl -n "$NS"'
CLEAN = ('rm -f /tmp/*.txt /tmp/ledger.yaml; '
         + K + ' delete pod api-try --ignore-not-found --grace-period=1 --wait=false >/dev/null 2>&1; '
         + K + ' delete deployment,pod,configmap -l lab=s813 --ignore-not-found --grace-period=1 --wait=true --timeout=60s >/dev/null 2>&1; '
         'for i in $(seq 1 30); do [ -z "$(' + K + ' get pods -l lab=s813 -o name 2>/dev/null)" ] && break; sleep 1; done\n')
RES = '    resources: {requests: {cpu: 10m, memory: 16Mi}, limits: {cpu: 100m, memory: 64Mi}}'

# ---- 1 세 Pod: 디스크 캐시(memory.current 최고), 프로세스 메모리(익명 메모리 최고), 메모리 볼륨+프로세스(한도 대비 최고). 역할은 실행마다 돌아간다
S1 = CLEAN + r'''
t=$(date +%s); k=$((t % 3)); j=$((t % 5))
case $k in 0) NC=billing; NA=search; NR=mailer;; 1) NC=search; NA=mailer; NR=billing;; *) NC=mailer; NA=billing; NR=search;; esac
kubectl apply -n "$NS" -f - <<YAML >/dev/null
apiVersion: v1
kind: Pod
metadata: {name: $NC, labels: {lab: s813}}
spec:
  terminationGracePeriodSeconds: 1
  containers:
  - name: app
    image: busybox:1.36
    command:
    - sh
    - -c
    - |
      dd if=/dev/zero of=/tmp/blob bs=1M count=170 2>/dev/null
      exec sleep 7200
    resources: {requests: {cpu: 10m, memory: 16Mi}, limits: {cpu: 100m, memory: 128Mi}}
---
apiVersion: v1
kind: Pod
metadata: {name: $NA, labels: {lab: s813}}
spec:
  terminationGracePeriodSeconds: 1
  containers:
  - name: app
    image: busybox:1.36
    command:
    - awk
    - BEGIN{x=sprintf("%$((50 + j))000000s","a"); system("exec sleep 7200")}
    resources: {requests: {cpu: 10m, memory: 16Mi}, limits: {cpu: 100m, memory: 96Mi}}
---
apiVersion: v1
kind: Pod
metadata: {name: $NR, labels: {lab: s813}}
spec:
  terminationGracePeriodSeconds: 1
  containers:
  - name: app
    image: busybox:1.36
    command:
    - sh
    - -c
    - |
      dd if=/dev/zero of=/cache/part bs=1M count=$((28 + j)) 2>/dev/null
      exec awk 'BEGIN{x=sprintf("%14000000s","a"); system("exec sleep 7200")}'
    volumeMounts: [{name: cache, mountPath: /cache}]
    resources: {requests: {cpu: 10m, memory: 16Mi}, limits: {cpu: 100m, memory: 64Mi}}
  volumes: [{name: cache, emptyDir: {medium: Memory, sizeLimit: 60Mi}}]
YAML
st() { kubectl exec -n "$NS" "$1" -- awk -v f="$2" '$1==f{print $2}' /sys/fs/cgroup/memory.stat 2>/dev/null; }
for i in $(seq 1 60); do
  a=$(st $NA anon); r=$(st $NR shmem); c=$(st $NC file)
  [ "${a:-0}" -gt 40000000 ] && [ "${r:-0}" -gt 20000000 ] && [ "${c:-0}" -gt 100000000 ] && break
  sleep 1
done
true'''

R1 = r'''r() { max=$(kubectl exec "$1" -n "$NS" -- cat /sys/fs/cgroup/memory.max 2>/dev/null); use=$(kubectl exec "$1" -n "$NS" -- awk '$1=="anon"||$1=="shmem"{s+=$2} END{print s+0}' /sys/fs/cgroup/memory.stat 2>/dev/null); [ "${max:-0}" -gt 0 ] 2>/dev/null && echo "$1 $((use * 100 / max))"; }
exp=$(for p in billing search mailer; do r $p; done | sort -k2 -rn | head -1); [ -n "$exp" ]; '''

# ---- 2 scorer: 시작 스크립트가 free(노드 전체 메모리)로 힙을 정해 OOMKilled. 한도는 128Mi 로 고정
S2 = CLEAN + r'''
kubectl apply -n "$NS" -f - <<'YAML' >/dev/null
apiVersion: v1
kind: ConfigMap
metadata: {name: scorer-conf, labels: {lab: s813}}
data:
  start.sh: |
    #!/bin/sh
    # 메모리의 4분의 1 을 힙으로 쓴다
    total=$(free -m | awk '/^Mem:/ {print $2}')
    heap=$((total / 4))
    echo "heap=${heap}MB"
    exec awk -v mb="$heap" 'BEGIN{x=sprintf("%" mb*1000000 "s", "a"); system("exec sleep 7200")}'
---
apiVersion: apps/v1
kind: Deployment
metadata: {name: scorer, labels: {lab: s813}}
spec:
  replicas: 1
  selector: {matchLabels: {app: scorer}}
  template:
    metadata: {labels: {app: scorer, lab: s813}}
    spec:
      terminationGracePeriodSeconds: 1
      containers:
      - name: app
        image: busybox:1.36
        command: ["sh", "/conf/start.sh"]
        volumeMounts: [{name: conf, mountPath: /conf}]
        resources: {requests: {cpu: 10m, memory: 16Mi}, limits: {cpu: 100m, memory: 128Mi}}
      volumes: [{name: conf, configMap: {name: scorer-conf}}]
YAML
for i in $(seq 1 60); do
  [ "$(kubectl get pods -n "$NS" -l app=scorer -o jsonpath='{.items[0].status.containerStatuses[0].lastState.terminated.reason}' 2>/dev/null)" = OOMKilled ] && break
  sleep 1
done
true'''

# 채점에서 쓰는 시험 Pod: 학습자가 고친 같은 ConfigMap 스크립트를 한도 40Mi 에서 다시 돌려 본다
HC = r'''hc() { kubectl delete pod heapcheck -n "$NS" --ignore-not-found --grace-period=1 --wait=true --timeout=20s >/dev/null 2>&1; }
trap hc EXIT; hc
kubectl apply -n "$NS" -f - >/dev/null 2>&1 <<'YAML'
apiVersion: v1
kind: Pod
metadata: {name: heapcheck, labels: {lab: s813}}
spec:
  terminationGracePeriodSeconds: 1
  restartPolicy: Never
  containers:
  - name: app
    image: busybox:1.36
    command: ["sh", "/conf/start.sh"]
    volumeMounts: [{name: conf, mountPath: /conf}]
    resources: {requests: {cpu: 10m, memory: 16Mi}, limits: {cpu: 100m, memory: 24Mi}}
  volumes: [{name: conf, configMap: {name: scorer-conf}}]
YAML
ok=0
for i in 1 2 3 4 5 6 7 8; do
  ph=$(kubectl get pod heapcheck -n "$NS" -o jsonpath='{.status.phase}' 2>/dev/null)
  if [ "$ph" = Running ]; then
    for j in 1 2 3; do
      max=$(kubectl exec heapcheck -n "$NS" -- cat /sys/fs/cgroup/memory.max 2>/dev/null)
      an=$(kubectl exec heapcheck -n "$NS" -- awk '$1=="anon"{print $2}' /sys/fs/cgroup/memory.stat 2>/dev/null)
      if [ "${max:-0}" -gt 0 ] 2>/dev/null; then pc=$((an * 100 / max)); [ $pc -ge 20 ] && [ $pc -le 85 ] && { ok=1; break; }; fi
      sleep 1
    done
    break
  fi
  [ "$ph" = Failed ] && break
  sleep 1
done
[ $ok = 1 ]'''

# ---- 3 api: 앱 컨테이너 env 하나(TIMEOUT_MS)가 너무 작아 계속 죽는다. 다른 env 는 실행마다 다른 값
S3 = CLEAN + r'''
t=$(date +%s%N | md5sum | cut -c1-6)
kubectl apply -n "$NS" -f - <<YAML >/dev/null
apiVersion: v1
kind: Pod
metadata: {name: api, labels: {lab: s813}}
spec:
  terminationGracePeriodSeconds: 1
  containers:
  - name: app
    image: busybox:1.36
    env:
    - {name: MODE, value: prod}
    - {name: REGION, value: "ap-$t"}
    - {name: TIMEOUT_MS, value: "50"}
    command:
    - sh
    - -c
    - |
      echo "region=\$REGION mode=\$MODE timeout=\$TIMEOUT_MS"
      if [ "\$TIMEOUT_MS" -lt 500 ]; then echo "fatal: upstream timeout too small"; exit 1; fi
      exec sleep 7200
''' + RES + r'''
  - name: side
    image: busybox:1.36
    command: ["sleep", "7200"]
''' + RES + r'''
YAML
for i in $(seq 1 60); do
  [ "$(kubectl get pod api -n "$NS" -o jsonpath='{.status.containerStatuses[?(@.name=="app")].restartCount}' 2>/dev/null)" -ge 1 ] 2>/dev/null && break
  sleep 1
done
true'''

ENV3 = r'''e() { kubectl get pod "$1" -n "$NS" -o jsonpath='{range .spec.containers[?(@.name=="app")].env[*]}{.name}={.value}{"\n"}{end}' 2>/dev/null; }
'''

# ---- 4 Pod 넷: 요청 크기가 다른 Burstable 셋과 요청=한도인 Guaranteed 하나. 이름은 실행마다 돌아간다
S4 = CLEAN + r'''
t=$(date +%s); k=$((t % 4))
case $k in 0) A=pay; B=cart; C=feed; D=sync;; 1) A=cart; B=feed; C=sync; D=pay;; 2) A=feed; B=sync; C=pay; D=cart;; *) A=sync; B=pay; C=cart; D=feed;; esac
mk() { kubectl apply -n "$NS" -f - >/dev/null <<YAML
apiVersion: v1
kind: Pod
metadata: {name: $1, labels: {lab: s813}}
spec:
  terminationGracePeriodSeconds: 1
  containers:
  - name: app
    image: busybox:1.36
    command: ["sleep", "7200"]
    resources: {requests: {cpu: $3, memory: $2}, limits: {cpu: $4, memory: $5}}
YAML
}
mk $A 24Mi 10m 100m 64Mi
mk $B 160Mi 10m 100m 320Mi
mk $C 480Mi 10m 100m 640Mi
mk $D 96Mi 50m 50m 96Mi
for i in $(seq 1 60); do
  [ "$(kubectl get pods -n "$NS" -l lab=s813 --field-selector=status.phase=Running -o name 2>/dev/null | grep -c .)" = 4 ] && break
  sleep 1
done
true'''

R4 = r'''o() { for p in pay cart feed sync; do echo "$(kubectl exec "$p" -n "$NS" -- cat /proc/1/oom_score_adj 2>/dev/null) $p"; done | sort -rn | awk '{print $2}'; }
exp=$(o | tr '\n' ' '); [ "$(echo $exp | wc -w)" = 4 ]; '''

# ---- 5 ledger: 서비스 중인 Pod(한도 64Mi, 평소 30MB 사용)의 /data/events.log(100만 줄)에서 가장 많이 나온 클라이언트 구하기. 안에서 sort 하면 컨테이너가 죽는다
LEDGER = r'''apiVersion: v1
kind: Pod
metadata: {name: ledger, labels: {lab: s813}}
spec:
  terminationGracePeriodSeconds: 1
  containers:
  - name: app
    image: busybox:1.36
    env: [{name: SEED, value: "SEEDVAL"}]
    command:
    - sh
    - -c
    - |
      mkdir -p /data
      awk -v seed="$SEED" 'BEGIN{srand(seed); off = int(rand() * 7); n=split("192.0.2.11 192.0.2.23 192.0.2.37 192.0.2.48 192.0.2.52 192.0.2.64 192.0.2.71", a, " "); for (i = 0; i < 20000; i++) {r = int(rand() * 100); c = (r < 21) ? 1 : (r < 40) ? 2 : (r < 57) ? 3 : (r < 72) ? 4 : (r < 85) ? 5 : (r < 94) ? 6 : 7; printf "%s %d\n", a[(c + off) % 7 + 1], 200 + int(rand() * 4) * 100}}' > /data/seed.log
      for i in $(seq 1 50); do cat /data/seed.log; done > /data/events.log
      rm /data/seed.log
      touch /data/ready
      exec awk 'BEGIN{x=sprintf("%30000000s","a"); system("exec sleep 7200")}'
    resources: {requests: {cpu: 10m, memory: 32Mi}, limits: {cpu: 150m, memory: 64Mi}}
'''
S5 = CLEAN + "cat > /tmp/ledger.yaml.tpl <<'YAML'\n" + LEDGER + r'''YAML
sed "s/SEEDVAL/$(date +%s)/" /tmp/ledger.yaml.tpl > /tmp/ledger.yaml; rm -f /tmp/ledger.yaml.tpl
kubectl apply -n "$NS" -f /tmp/ledger.yaml >/dev/null
for i in $(seq 1 60); do
  kubectl exec ledger -n "$NS" -- sh -c 'test -f /data/ready && [ "$(awk "\$1==\"anon\"{print \$2}" /sys/fs/cgroup/memory.stat)" -gt 25000000 ]' >/dev/null 2>&1 && break
  sleep 1
done
true'''

R5 = r'''exp=$(kubectl exec ledger -n "$NS" -- cat /data/events.log 2>/dev/null | awk '{c[$1]++} END{for (k in c) print c[k], k}' | sort -rn | head -1); [ -n "$exp" ]; '''

# ---- 6 previewer: 메모리 볼륨에 50MB 를 쓰고 20MB 를 잡는다(한도 64Mi). 볼륨 종류만 바꾸면 된다
S6 = CLEAN + r'''
kubectl apply -n "$NS" -f - <<'YAML' >/dev/null
apiVersion: apps/v1
kind: Deployment
metadata: {name: previewer, labels: {lab: s813}}
spec:
  replicas: 1
  selector: {matchLabels: {app: previewer}}
  template:
    metadata: {labels: {app: previewer, lab: s813}}
    spec:
      terminationGracePeriodSeconds: 1
      containers:
      - name: app
        image: busybox:1.36
        command:
        - sh
        - -c
        - |
          dd if=/dev/zero of=/cache/render.bin bs=1M count=50 2>/dev/null
          echo "cached $(wc -c < /cache/render.bin)"
          exec awk 'BEGIN{x=sprintf("%20000000s","a"); system("exec sleep 7200")}'
        volumeMounts: [{name: cache, mountPath: /cache}]
        resources: {requests: {cpu: 10m, memory: 16Mi}, limits: {cpu: 100m, memory: 64Mi}}
      volumes: [{name: cache, emptyDir: {medium: Memory, sizeLimit: 80Mi}}]
YAML
for i in $(seq 1 60); do
  [ "$(kubectl get pods -n "$NS" -l app=previewer -o jsonpath='{.items[0].status.containerStatuses[0].lastState.terminated.reason}' 2>/dev/null)" = OOMKilled ] && break
  sleep 1
done
true'''

# 가장 새 Pod(지워지는 중이 아닌 것)
NEWEST6 = r'''p=$(kubectl get pods -n "$NS" -l app=previewer --sort-by=.metadata.creationTimestamp -o jsonpath='{range .items[*]}{.metadata.name} {.metadata.deletionTimestamp}{"\n"}{end}' 2>/dev/null | awk 'NF==1{n=$1} END{print n}'); [ -n "$p" ]; '''

b = SetBuilder(813, '메모리를 실제 값으로 읽고 고치기: cgroup 사용량, free 가 속이는 한도, 메모리 볼륨, exec 가 쓰는 몫, 먼저 죽을 Pod, 사본으로 환경 변수 시험',
               '`kubectl top` 이나 `describe` 의 OOMKilled 만으로는 부족한 장면을 직접 해 봅니다. 한도에 붙어 보이는 Pod 셋 중 정말 위험한 하나를 컨테이너 안 cgroup 값으로 가려내기, 노드 전체 메모리를 보고 힙을 정하는 시작 스크립트를 한도에 맞게 고치기, 노드가 모자랄 때 먼저 죽을 Pod 순서 읽기, 서비스 중인 Pod 안에서 큰 파일을 집계하다 앱을 죽이지 않기, 메모리 볼륨 때문에 죽는 Pod 고치기, 사본 Pod 에서 환경 변수 하나만 바꿔 먼저 시험하기를 합니다. 이 실습 환경은 실행 중인 Pod 에 임시 컨테이너를 붙일 권한이 없어 사본 방식을 씁니다. 실습은 `$NS` 네임스페이스에서 합니다.',
               'k8s', 'k8s', 62, 90, '🧠',
               [{"title": "컨테이너 자원 관리 (requests 와 limits)", "url": "https://kubernetes.io/docs/concepts/configuration/manage-resources-containers/"},
                {"title": "쿠버네티스의 cgroup v2", "url": "https://kubernetes.io/docs/concepts/architecture/cgroups/"},
                {"title": "Pod 의 QoS 등급", "url": "https://kubernetes.io/docs/concepts/workloads/pods/pod-qos/"},
                {"title": "kubectl debug", "url": "https://kubernetes.io/docs/reference/kubectl/generated/kubectl_debug/"}], 813)

# 1
b.nt('한도에 붙은 Pod 셋 중 정말 위험한 것',
     'Pod `billing`, `search`, `mailer` 는 메모리 한도가 서로 다릅니다. `kubectl top` 은 쓰지 않고(실습 환경에서는 값이 늦게 나옵니다) **각 컨테이너 안의 cgroup 파일**로 재서, 이미 한도에 가장 가까운 Pod 를 찾으려 합니다. 단 디스크 파일을 읽고 쓰며 쌓인 캐시처럼 **메모리가 모자라면 커널이 스스로 비워 주는 몫은 빼고**, 비워 줄 수 없는 몫(프로세스가 잡은 메모리와 메모리 위에 만든 파일)만 센다고 합시다.\n\n한도 대비 그 몫이 가장 큰 Pod 의 이름과 비율(%, 소수점 아래는 버림)을 `/tmp/risk.txt` 에 `이름 비율` 한 줄로 저장하세요. (예: `web 41`) 비율은 오차 6 이내면 됩니다.',
     '컨테이너 안에서 읽을 수 있는 한도 파일과, 사용량을 종류별로 나눠 적은 파일이 있습니다. 한 종류만 보지 말고 비워 줄 수 없는 종류를 모두 더하세요. 노드 전체 값을 보여 주는 명령은 이 일에 맞지 않습니다.',
     'for p in billing search mailer; do\n'
     '  echo "== $p"\n'
     '  kubectl exec $p -n "$NS" -- cat /sys/fs/cgroup/memory.max /sys/fs/cgroup/memory.current\n'
     '  kubectl exec $p -n "$NS" -- grep -E \'^(anon|file|shmem) \' /sys/fs/cgroup/memory.stat\n'
     'done\n'
     '# 한도 대비 (anon + shmem) 비율을 한 줄씩 만들고, 가장 큰 한 줄을 저장한다\n'
     'for p in billing search mailer; do\n'
     '  max=$(kubectl exec $p -n "$NS" -- cat /sys/fs/cgroup/memory.max)\n'
     '  use=$(kubectl exec $p -n "$NS" -- awk \'$1=="anon"||$1=="shmem"{s+=$2} END{print s+0}\' /sys/fs/cgroup/memory.stat)\n'
     '  echo "$p $((use * 100 / max))"\n'
     'done | sort -k2 -rn | head -1 > /tmp/risk.txt\n'
     'cat /tmp/risk.txt\n\n'
     '# memory.current 가 가장 높은 Pod 는 디스크 파일 캐시(file)가 찬 것이라 위험하지 않다. 메모리 볼륨에 쓴 파일은 shmem(file 에도 포함)으로 한도에 그대로 잡힌다',
     S1, [chk('가장 위험한 Pod 의 이름을 저장했다', R1 + 'set -- $(cat /tmp/risk.txt 2>/dev/null); [ $# -ge 1 ] && [ "$1" = "${exp% *}" ]'),
          chk('그 Pod 의 한도 대비 비율을 오차 6 이내로 적었다', R1 + 'set -- $(cat /tmp/risk.txt 2>/dev/null); n=${2%\\%}; [ -n "$n" ] && [ "$n" -ge 0 ] 2>/dev/null && d=$((n - ${exp#* })) && [ ${d#-} -le 6 ]')])

# 2
b.nt('노드 메모리를 보고 힙을 정하는 앱이 한도에서 죽는다',
     'Deployment `scorer` 의 Pod 는 시작할 때 ConfigMap `scorer-conf` 의 스크립트 `start.sh` 를 실행합니다. 이 스크립트가 힙 크기(`heap=…MB` 로 출력)를 정해 그만큼 메모리를 잡는데, Pod 는 시작하자마자 OOMKilled 로 반복 재시작합니다. 메모리 한도는 **128Mi 로 고정**이고 Deployment 의 명령(`sh /conf/start.sh`)과 한도는 바꾸면 안 됩니다.\n\n**ConfigMap 의 스크립트만** 고쳐서, Pod 가 재시작 없이 돌게 하세요. 힙은 컨테이너 메모리 한도의 20~85% 사이가 되어야 하고, 한도가 다른 Pod(채점이 24Mi 로 시험합니다)에서 같은 스크립트를 돌려도 그 한도에 맞아야 합니다. `heap=…MB` 를 출력하는 줄과 마지막 `exec awk …` 줄은 그대로 둡니다.',
     '스크립트가 메모리 크기를 어디서 읽는지 보고, Pod 로그의 `heap=…MB` 를 한도 128Mi 와 비교해 보세요. 컨테이너 자신의 한도는 `/sys/fs/cgroup` 아래 파일에서 읽을 수 있습니다. 고친 ConfigMap 은 새로 뜨는 Pod 부터 반영됩니다.',
     'kubectl get cm scorer-conf -n "$NS" -o jsonpath=\'{.data.start\\.sh}\'\n'
     'kubectl exec deploy/scorer -n "$NS" -- sh -c \'free -m | head -2; cat /sys/fs/cgroup/memory.max\'   # free 는 노드 전체, memory.max 가 컨테이너 한도 (Pod 가 죽는 중이면 몇 번 다시 시도)\n'
     'kubectl apply -n "$NS" -f - <<\'EOF\'\n'
     'apiVersion: v1\n'
     'kind: ConfigMap\n'
     'metadata:\n'
     '  name: scorer-conf\n'
     '  labels: {lab: s813}\n'
     'data:\n'
     '  start.sh: |\n'
     '    #!/bin/sh\n'
     '    # 컨테이너 메모리 한도의 절반을 힙으로 쓴다\n'
     '    limit=$(cat /sys/fs/cgroup/memory.max)\n'
     '    heap=$((limit / 1048576 / 2))\n'
     '    echo "heap=${heap}MB"\n'
     '    exec awk -v mb="$heap" \'BEGIN{x=sprintf("%" mb*1000000 "s", "a"); system("exec sleep 7200")}\'\n'
     'EOF\n'
     'kubectl rollout restart deploy/scorer -n "$NS"\n'
     'kubectl rollout status deploy/scorer -n "$NS" --timeout=90s\n'
     'kubectl logs deploy/scorer -n "$NS"\n\n'
     '# 한도를 올리는 것은 답이 아니다: 노드 메모리가 8GB 이면 4분의 1 은 약 2GB 라 올릴 수 있는 최대(1Gi)로도 모자란다. 스크립트가 한도를 스스로 읽게 해야 한도가 바뀌어도 맞는다',
     S2, [chk('Deployment 의 명령과 메모리 한도는 그대로다', '[ "$(' + K + ' get deploy scorer -o jsonpath=\'{.spec.template.spec.containers[0].resources.limits.memory}\')" = 128Mi ] && [ "$(' + K + ' get deploy scorer -o jsonpath=\'{.spec.template.spec.containers[0].command}\')" = \'["sh","/conf/start.sh"]\' ]'),
          chk('서비스 Pod 가 재시작 없이 한도 안에서 메모리를 잡고 돈다',
              r'''p=$(kubectl get pods -n "$NS" -l app=scorer --sort-by=.metadata.creationTimestamp -o jsonpath='{range .items[*]}{.metadata.name} {.metadata.deletionTimestamp}{"\n"}{end}' 2>/dev/null | awk 'NF==1{n=$1} END{print n}'); [ -n "$p" ] || exit 1
ok=0
for i in 1 2 3 4 5; do
  rc=$(kubectl get pod "$p" -n "$NS" -o jsonpath='{.status.containerStatuses[0].restartCount} {.status.containerStatuses[0].state.running.startedAt}' 2>/dev/null)
  if [ "${rc%% *}" = 0 ] && [ -n "${rc#* }" ]; then
    max=$(kubectl exec "$p" -n "$NS" -- cat /sys/fs/cgroup/memory.max 2>/dev/null)
    an=$(kubectl exec "$p" -n "$NS" -- awk '$1=="anon"{print $2}' /sys/fs/cgroup/memory.stat 2>/dev/null)
    if [ "${max:-0}" -gt 0 ] 2>/dev/null; then pc=$((an * 100 / max)); [ $pc -ge 20 ] && [ $pc -le 85 ] && ok=1; fi
    [ $ok = 1 ] && break
  fi
  sleep 1
done
[ $ok = 1 ]'''),
          chk('한도가 다른 시험 Pod 에서도 스크립트가 한도에 맞게 메모리를 잡는다', HC)])

# 3
b.nt('운영 Pod 는 그대로 두고 환경 변수 하나만 바꾼 사본으로 먼저 시험하기',
     'Pod `api` 의 앱 컨테이너(`app`)는 환경 변수 `TIMEOUT_MS` 가 너무 작아 시작하자마자 종료 코드 1 로 끝나 반복 재시작합니다. 값을 `900` 으로 올리면 될 것 같은데, 운영 Pod 를 바로 고치지 말고 **사본 Pod `api-try`** 로 먼저 시험하려 합니다.\n\n- 사본에서는 `TIMEOUT_MS` 만 `500` 이상으로 바꾸고, 앱 컨테이너의 **나머지 환경 변수와 이미지, 명령, 다른 컨테이너는 원본과 똑같이** 둡니다.\n- 사본은 두 컨테이너 모두 Ready 로 재시작 없이 돌아야 합니다.\n- 원본 `api` 는 지우거나 바꾸지 않습니다(`TIMEOUT_MS` 는 50 그대로).',
     '`kubectl debug` 의 도움말에서 사본을 만드는 옵션을 찾아보세요. 거부 메시지가 나오면 그대로 따라가면 됩니다(보안 수준이나 이미지·명령 지정과 관련된 것입니다). 만든 사본의 환경 변수 목록을 원본과 나란히 놓고 비교해 보세요.',
     'kubectl get pod api -n "$NS" -o jsonpath=\'{range .spec.containers[?(@.name=="app")].env[*]}{.name}={.value}{"\\n"}{end}\'\n'
     'M=$(kubectl get pod api -n "$NS" -o jsonpath=\'{.spec.containers[?(@.name=="app")].env[?(@.name=="MODE")].value}\')\n'
     'R=$(kubectl get pod api -n "$NS" -o jsonpath=\'{.spec.containers[?(@.name=="app")].env[?(@.name=="REGION")].value}\')\n'
     '# --env 는 그 컨테이너의 환경 변수 목록을 통째로 바꾼다: 원본의 나머지 값도 다시 적어야 사본에 남는다\n'
     'kubectl debug api -n "$NS" --copy-to=api-try --container=app --profile=baseline --set-image=app=busybox:1.36 --env=TIMEOUT_MS=900 --env=MODE="$M" --env=REGION="$R"\n'
     'kubectl wait --for=condition=ready pod/api-try -n "$NS" --timeout=60s\n'
     'kubectl get pod api-try -n "$NS" -o jsonpath=\'{range .spec.containers[?(@.name=="app")].env[*]}{.name}={.value}{"\\n"}{end}\'\n'
     'kubectl logs api-try -n "$NS" -c app\n\n'
     '# 사본이 정상이면 원본 Deployment/Pod 에도 같은 값을 적용한다. 거부 메시지: 보안 수준(baseline)에서는 --profile=baseline, 사본에는 --set-image 나 명령이 꼭 필요하다',
     S3, [chk('원본 Pod 는 그대로 남아 있다', ENV3 + 'e api | grep -qx "TIMEOUT_MS=50" && [ "$(' + K + ' get pod api -o jsonpath=\'{.spec.containers[*].name}\')" = "app side" ]'),
          chk('사본의 앱 컨테이너는 환경 변수 하나만 다르고 나머지는 원본과 같다',
              ENV3 + r'''o=$(e api | grep -v '^TIMEOUT_MS=' | sort); c=$(e api-try | grep -v '^TIMEOUT_MS=' | sort); [ -n "$o" ] && [ "$o" = "$c" ] || exit 1
v=$(e api-try | sed -n 's/^TIMEOUT_MS=//p'); [ "$(e api-try | grep -c '^TIMEOUT_MS=')" = 1 ] && [ "$v" -ge 500 ] 2>/dev/null && [ "$(kubectl get pod api-try -n "$NS" -o jsonpath='{.spec.containers[?(@.name=="app")].image}')" = busybox:1.36 ] && cm() { kubectl get pod "$1" -n "$NS" -o jsonpath='{.spec.containers[?(@.name=="app")].command}|{.spec.containers[?(@.name=="app")].args}'; } && [ "$(cm api)" = "$(cm api-try)" ]'''),
          chk('사본이 두 컨테이너 모두 재시작 없이 Ready 다',
              r'''kubectl get pod api-try -n "$NS" -o jsonpath='{range .status.containerStatuses[*]}{.name} {.ready} {.restartCount}{"\n"}{end}' 2>/dev/null | sort | tr '\n' ';' | grep -qx 'app true 0;side true 0;' ''')])

# 4
b.nt('노드의 메모리가 모자라면 어느 Pod 가 먼저 죽을까',
     'Pod `pay`, `cart`, `feed`, `sync` 는 메모리 요청(requests)과 한도가 서로 다릅니다. 노드의 메모리가 정말 바닥나 커널이 프로세스를 죽여야 한다면, 각 컨테이너의 첫 프로세스(PID 1)가 가진 **OOM 조정 점수(`oom_score_adj`)** 가 높은 것부터 후보가 됩니다. 이 점수는 쿠버네티스가 정해서 넣어 둔 값입니다.\n\n실제 점수를 읽어서, **먼저 죽는 순서**(점수가 높은 Pod 부터)대로 Pod 이름을 `/tmp/order.txt` 에 한 줄에 하나씩 저장하세요.',
     '컨테이너 안에서 PID 1 의 정보를 보여 주는 가상 파일 시스템에 점수 파일이 있습니다. 네 Pod 를 같은 방법으로 읽어서 정렬하세요.',
     'for p in pay cart feed sync; do echo "$p $(kubectl exec $p -n "$NS" -- cat /proc/1/oom_score_adj)"; done\n'
     'for p in pay cart feed sync; do echo "$(kubectl exec $p -n "$NS" -- cat /proc/1/oom_score_adj) $p"; done | sort -rn | cut -d\' \' -f2 > /tmp/order.txt\n'
     'cat /tmp/order.txt\n\n'
     '# Guaranteed(요청=한도)는 -997 로 가장 나중에 죽고, Burstable 은 1000 - 1000×(메모리 요청 ÷ 노드 메모리) 라 요청이 작을수록 점수가 높아 먼저 죽는다',
     S4, [chk('먼저 죽는 순서대로 네 Pod 의 이름을 저장했다', R4 + 'got=$(tr -s " ,\\n" "\\n\\n\\n" < /tmp/order.txt 2>/dev/null | grep . | tr "\\n" " "); [ "$got" = "$exp" ]')])

# 5
b.nt('서비스 중인 Pod 안의 큰 로그를 집계하다 앱을 죽이지 않기',
     'Pod `ledger` 는 서비스 중이고 메모리 한도는 64Mi 입니다(평소 30MB 쯤 씁니다). 안의 `/data/events.log` 는 100만 줄이고, 한 줄은 `클라이언트주소 상태코드` 입니다. 이 파일에서 **가장 많이 나온 클라이언트 주소와 그 횟수**를 구해 `/tmp/top.txt` 에 공백으로 구분해 한 줄로 저장하세요. (순서는 어느 쪽이든 됩니다)\n\n`ledger` 의 앱 컨테이너는 **재시작되면 안 됩니다**(재시작 횟수 0 유지). 실수로 재시작시켰다면 `/tmp/ledger.yaml` 로 Pod 를 다시 만들어(`kubectl replace --force -f /tmp/ledger.yaml`) 상태를 되돌린 뒤 다시 하세요.',
     'kubectl exec 로 컨테이너 안에서 실행한 명령은 어느 메모리 한도를 쓰는지 생각해 보세요. 큰 입력을 한꺼번에 읽어 들이는 방식과, 한 줄씩 지나가며 세는 방식의 차이도 있습니다. 또는 파일을 밖으로 가져와 내 터미널에서 집계할 수도 있습니다.',
     'kubectl exec ledger -n "$NS" -- sh -c \'cat /sys/fs/cgroup/memory.max; grep -E "^(anon|file) " /sys/fs/cgroup/memory.stat; wc -c /data/events.log\'\n'
     '# 안에서 sort 로 모으면(예: cut | sort | uniq -c) 파일 전체를 메모리에 올려 한도를 넘고 컨테이너가 OOMKilled 로 재시작한다\n'
     '# 방법 1: 안에서 한 줄씩 지나가며 세기만 한다 (연관 배열의 크기는 클라이언트 수뿐)\n'
     'kubectl exec ledger -n "$NS" -- awk \'{c[$1]++} END{for (k in c) print c[k], k}\' /data/events.log | sort -rn | head -1 > /tmp/top.txt\n'
     '# 방법 2: 파일을 밖으로 흘려 보내 내 터미널에서 집계한다 (kubectl exec ledger -- cat /data/events.log | cut -d" " -f1 | sort | uniq -c | sort -rn | head -1)\n'
     'cat /tmp/top.txt\n'
     'kubectl get pod ledger -n "$NS" -o jsonpath=\'{.status.containerStatuses[0].restartCount}{"\\n"}\'',
     S5, [chk('가장 많이 나온 클라이언트와 횟수를 저장했다', R5 + 'set -- $(cat /tmp/top.txt 2>/dev/null); [ $# = 2 ] && { [ "$1 $2" = "$exp" ] || [ "$2 $1" = "$exp" ]; }'),
          chk('ledger 의 앱 컨테이너가 재시작 없이 돌고 있다', '[ "$(' + K + ' get pod ledger -o jsonpath=\'{.status.containerStatuses[0].restartCount} {.status.containerStatuses[0].ready}\')" = "0 true" ]')])

# 6
b.nt('앱이 쓰는 메모리는 20MB 인데 한도 64Mi 에서 OOMKilled',
     'Deployment `previewer` 의 앱은 시작하면 `/cache` 에 50MB 파일을 쓰고, 프로세스는 20MB 쯤만 메모리로 잡습니다. 그런데 메모리 한도 64Mi 인 Pod 가 OOMKilled 로 반복 재시작합니다. 한도(64Mi)와 앱의 명령은 **그대로 두고**, `/cache` 의 파일은 계속 쓰이도록 고쳐 Pod 가 재시작 없이 돌게 하세요.',
     'Pod 안에서 `/cache` 가 어떤 종류의 파일 시스템으로 붙어 있는지 확인해 보세요. 쓴 파일이 어느 메모리로 계산되는지는 cgroup 의 사용량 파일에서 볼 수 있습니다.',
     'kubectl get pod -l app=previewer -n "$NS" -o jsonpath=\'{.items[0].status.containerStatuses[0].lastState.terminated.reason}{"\\n"}\'\n'
     'kubectl get deploy previewer -n "$NS" -o jsonpath=\'{.spec.template.spec.volumes}{"\\n"}\'   # emptyDir 의 medium: Memory\n'
     '# 메모리 볼륨(tmpfs)에 쓴 파일은 컨테이너 메모리로 계산되어 20MB + 50MB 가 한도를 넘는다. 볼륨을 디스크로 바꾼다\n'
     'kubectl patch deploy previewer -n "$NS" --type=json -p=\'[{"op":"remove","path":"/spec/template/spec/volumes/0/emptyDir/medium"}]\'\n'
     'kubectl rollout status deploy/previewer -n "$NS" --timeout=90s\n'
     'kubectl logs deploy/previewer -n "$NS"\n'
     'kubectl exec deploy/previewer -n "$NS" -- sh -c \'grep " /cache " /proc/mounts; ls -l /cache\'\n\n'
     '# 디스크 위의 파일은 읽고 쓰며 쌓이는 캐시(file)라 메모리가 모자라면 커널이 비워 주므로 OOM 이 나지 않는다',
     S6, [chk('Deployment 의 한도와 앱의 명령은 그대로다', '[ "$(' + K + ' get deploy previewer -o jsonpath=\'{.spec.template.spec.containers[0].resources.limits.memory}\')" = 64Mi ] && ' + K + ' get deploy previewer -o jsonpath=\'{.spec.template.spec.containers[0].command[2]}\' | grep -q "count=50" && ' + K + ' get deploy previewer -o jsonpath=\'{.spec.template.spec.containers[0].command[2]}\' | grep -q "20000000"'),
          chk('Pod 가 재시작 없이 돌고 /cache 에 50MB 파일이 쓰였다',
              NEWEST6 + r'''ok=0
for i in 1 2 3 4 5 6 7 8; do
  rc=$(kubectl get pod "$p" -n "$NS" -o jsonpath='{.status.containerStatuses[0].restartCount} {.status.containerStatuses[0].state.running.startedAt}' 2>/dev/null)
  if [ "${rc%% *}" = 0 ] && [ -n "${rc#* }" ]; then
    sz=$(kubectl exec "$p" -n "$NS" -- sh -c 'wc -c < /cache/render.bin' 2>/dev/null)
    an=$(kubectl exec "$p" -n "$NS" -- awk '$1=="anon"{print $2}' /sys/fs/cgroup/memory.stat 2>/dev/null)
    [ "${sz:-0}" = 52428800 ] && [ "${an:-0}" -gt 15000000 ] && ok=1 && break
  fi
  sleep 1
done
[ $ok = 1 ]'''),
          chk('/cache 가 메모리 파일 시스템이 아니다', NEWEST6 + r'''kubectl exec "$p" -n "$NS" -- grep ' /cache ' /proc/mounts 2>/dev/null | grep -q . && ! kubectl exec "$p" -n "$NS" -- grep ' /cache ' /proc/mounts 2>/dev/null | grep -q tmpfs''')])

# 7 choice
b.choice('OOM 대상이 자식 프로세스 하나뿐일 때',
         '컨테이너의 PID 1(셸)은 메모리를 거의 쓰지 않고, 그 셸이 실행한 **자식 프로세스 하나**가 한도를 넘게 메모리를 잡아 OOM Killer 의 대상이 됐습니다. 이 클러스터(쿠버네티스 v1.35, cgroup v2)에서 이 컨테이너에는 어떤 일이 생길까요?',
         '컨테이너를 하나의 묶음으로 보고 OOM 을 처리하는지 프로세스별로 처리하는지 생각해 보세요.',
         ['컨테이너의 모든 프로세스가 함께 죽고 OOMKilled 로 재시작한다', '자식만 죽고 PID 1 은 계속 돌아서 컨테이너는 재시작하지 않는다', '자식만 죽고 컨테이너 상태에는 OOMKilled 가 남지만 재시작은 없다', 'PID 1 이 종료 신호를 받아 종료 코드 0 으로 컨테이너가 끝난다'], 0,
         '이 클러스터에서는 kubelet 이 컨테이너의 cgroup 에 `memory.oom.group=1` 을 넣어 두어서, OOM 이 나면 자식 하나만이 아니라 컨테이너의 모든 프로세스를 함께 죽입니다. 컨테이너는 종료 코드 137, 사유 OOMKilled 로 끝나 재시작 정책에 따라 다시 시작합니다. 컨테이너 안에서 `cat /sys/fs/cgroup/memory.oom.group` 으로 1 인 것을 확인할 수 있습니다. 그래서 앱 로그에 아무 오류가 없어도 OOMKilled 로 재시작할 수 있습니다.')

# 8 fill
b.fill('비워 줄 수 없는 메모리의 항목', '컨테이너 안에서 프로세스가 직접 잡은 메모리(힙·스택 등, 메모리가 모자라도 커널이 그냥 비울 수 없는 몫)가 얼마인지 `memory.stat` 에서 한 줄만 보려 합니다. 빈칸의 항목 이름을 채우세요.', '파일 시스템 캐시가 아닌, 프로세스의 메모리를 가리키는 이름입니다.',
       "grep '^{0} ' /sys/fs/cgroup/memory.stat", ['anon', 'file', 'inactive_file', 'kernel'], [0],
       '`anon` 이 프로세스가 직접 잡은 메모리입니다. `file` 과 `inactive_file` 은 파일 캐시라 모자라면 커널이 비워 주고, `kernel` 은 커널 자료구조 몫입니다. 메모리 볼륨(tmpfs)에 쓴 파일은 `shmem` 으로 따로 잡히므로 위험도를 볼 때는 `anon` 과 `shmem` 을 함께 봅니다.')

# 9 order
b.order('사본에서 먼저 시험한 뒤 원본에 반영하는 순서',
        'Deployment `api` 의 Pod 가 환경 변수 값 하나 때문에 계속 죽습니다. 값을 고치기 전에 사본 Pod 에서 먼저 시험하려 합니다. 다음 다섯 단계를 순서대로 놓으세요.\n\n- 사본에는 원본의 나머지 환경 변수도 모두 같게 넣어야 하므로, 원본의 값을 **먼저 읽어 둡니다**.\n- 원본에는 **사본에서 정상으로 확인된 값만** 적용합니다.\n- 사본은 원본에 적용한 새 Pod 가 정상으로 도는 것까지 **보고 난 뒤에** 정리합니다.',
        '각 단계가 앞 단계의 결과를 필요로 하는지 따져 보세요.',
        ['원본 Deployment 에 같은 값을 적용하고 새 Pod 가 뜨는 것을 기다린다', '값만 다르게 한 사본 Pod 를 만든다', '사본 Pod 를 지운다', '원본 Pod 의 환경 변수 목록을 읽는다', '사본 Pod 가 재시작 없이 Ready 가 되는지 확인한다'], [3, 1, 4, 0, 2],
        '원본의 환경 변수를 읽어야 사본에 나머지 값을 그대로 옮길 수 있고, 사본이 정상으로 도는 것을 확인한 뒤에 같은 값을 원본에 적용합니다. 사본은 원본의 새 Pod 가 정상인 것까지 본 다음에 지웁니다. 사본이 아직 필요한 동안(확인 전에)은 지우지 않습니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    1: EX + '''# Pod 마다 한도(memory.max)와 종류별 사용량을 본다. 비워 줄 수 없는 몫은 anon(프로세스가 잡은 메모리)과 shmem(메모리 위에 만든 파일)이다
for p in billing search mailer; do
  echo "== $p"
  kubectl exec $p -n $NS -- cat /sys/fs/cgroup/memory.max
  kubectl exec $p -n $NS -- grep -E '^(anon|file|shmem) ' /sys/fs/cgroup/memory.stat
done

# Pod 마다 (anon + shmem) × 100 ÷ 한도 를 계산한다. billing, search, mailer 순서다
echo $(( (1048576 + 0) * 100 / 134217728 ))
echo $(( (53477376 + 0) * 100 / 100663296 ))
echo $(( (15204352 + 31457280) * 100 / 67108864 ))

# 가장 큰 Pod 의 이름과 비율을 적는다
echo "mailer 69" > /tmp/risk.txt

# memory.current 가 가장 높은 Pod 는 디스크 파일 캐시(file)가 찬 것이라 위험하지 않다. 메모리 볼륨에 쓴 파일은 shmem(file 에도 포함)으로 한도에 그대로 잡힌다''',
    2: '''# 스크립트는 free 로 메모리를 읽어 그 4분의 1 을 힙으로 잡는다
kubectl get cm scorer-conf -n $NS -o yaml

# 로그의 heap 이 한도 128Mi 보다 훨씬 크다. free 는 컨테이너 안에서도 노드 전체의 메모리를 보여 주기 때문이다. 컨테이너의 한도는 /sys/fs/cgroup/memory.max 에 있다
kubectl logs deploy/scorer -n $NS

# vi 가 열리면 맨 위 data 아래 start.sh 의 두 줄만 고치고 :wq 로 저장한다 (아래 annotations 에 보이는 같은 스크립트는 기록이라 고치지 않는다)
#   total=$(free -m | awk ...)  →  total=$(( $(cat /sys/fs/cgroup/memory.max) / 1048576 ))
#   heap=$((total / 4))         →  heap=$((total / 2))
kubectl edit cm scorer-conf -n $NS

# 고친 ConfigMap 은 새로 뜨는 Pod 부터 반영된다
kubectl rollout restart deploy/scorer -n $NS
kubectl rollout status deploy/scorer -n $NS --timeout=90s
kubectl logs deploy/scorer -n $NS

# 한도를 올리는 것은 답이 아니다: 노드 메모리가 8GB 이면 4분의 1 은 약 2GB 라 올릴 수 있는 최대(1Gi)로도 모자란다. 스크립트가 한도를 스스로 읽게 해야 한도가 바뀌어도 맞는다''',
})

if __name__ == '__main__':
    preview(b)
