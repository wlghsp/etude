import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 756: k8s 컨테이너 실행·Deployment 읽기 5 — 만든 직후엔 Pod 가 아직 없어서 실패하는 배포 스크립트 고치기, 재시작한 Pod 의 이유 가려내기(점검에 죽은 것 vs 스스로 137 로 끝난 것),
# 라벨로 고른 Deployment 여럿의 앱 컨테이너 이미지만 올리기, Deployment 현황을 한 줄씩 보고하는 스크립트, 컨테이너가 둘인 Pod 에서 폴더 주고받기(cp -c).
# 단원 64(컨테이너 실행·재시작·Deployment 읽기)의 퀴즈 주제를 손으로 해 보는 세트. 이미지 받기는 기다리지 않는다(busybox:1.36·1.37 만 쓴다).
# 앞 세트: 654(fieldRef·restartCount·컨테이너만 재시작·emptyDir·FallbackToLogsOnError·성급한 liveness·Available 조건), 672(RS 순서·exec 종료 코드 스크립트·재시작 순위·digest·네이티브 사이드카·selector),
#   695(exec 따옴표·128+N 신호·두 컨테이너 set image·Pod 없는 Deployment 이벤트·run 옵션·attach), 713(default-container·Pod 전부에서 값 모으기·env 하나 지우기·Pod 이미지 제자리 교체·--timestamps·StartError/127·파일이 기준).
#   그 밖에 483(command/args·lastState·ownerReferences), 493(Job·프로브·postStart), 496(Recreate·pause·minReadySeconds), 484(cp 기본·patch), 497(exec -i·enableServiceLinks), 345(scale --current-replicas·rollout status),
#   666(입양·Pod 빼기), 703($(VAR) 순서)·740·750(DB 의 k8s 터미널·선택형·채우기·순서 제목 전체와 형제 파일 set641~set752 의 과제·퀴즈 제목)을 대조했다. 각 과제가 새로운 이유:
#   1 만든 직후 기다리기: 174·211·310 은 kubectl wait 의 출력·종료 코드·조건 이름(선택형·채우기), 499 는 wait --for=delete, 345 는 rollout status 로 진행 읽기. 만든 직후엔 Pod 가 아직 없어
#     `wait pod -l` 이 "no matching resources found" 로 실패하는 것(grep "no matching resources" 0건)과 그것을 피하는 스크립트(성공·시간 초과를 종료 코드로)는 없음.
#   2 재시작 이유 가려내기: 339·483·500 은 lastState 의 종료 코드·이유 읽기, 695 는 128+N 로 신호 읽기, 654 는 성급한 liveness 의 지연 늘리기. 종료 코드가 같은 137 인 두 Pod 를
#     Killing 이벤트("failed liveness probe")로 가르고 프로브가 있는데도 스스로 끝난 Pod 를 따로 짚는 건 없음(grep Killing 0건).
#   3 라벨로 고른 Deployment 여럿의 set image: 230·695 는 이름으로 하나씩, 336 은 라벨 선택자 읽기·삭제. -l 로 Deployment 여럿을 한 번에 올리되 같은 Pod 의 다른 컨테이너(*= 가 건드림)와 라벨이 다른 것은 두는 건 없음.
#   4 준비된 Pod 없는 Deployment 현황: 190 은 "jsonpath 에서 없는 필드" 선택형, 653·351·750 은 값 하나·합계·top. readyReplicas 가 0 일 때 필드가 사라지는 것을 스크립트로 풀고 새 Deployment 에도 도는지 채점하는 건 없음.
#   5 cp -c: 484 는 컨테이너 하나 Pod 의 파일 한 개 내려받기, 182 는 선택형(방향), 497 은 exec -i. 컨테이너가 둘이라 -c 없이는 실패하는 폴더 내려받기와 올리기는 없음(grep "cp -c" 0건).
# 샌드박스 한계: 학습자는 edit 역할이라 pods/resize(제자리 자원 조정)가 막혀 있어 쓰지 않았다. 모든 Pod 는 terminationGracePeriodSeconds 1, 작은 requests·limits(쿼터와 CPU 부하 때문). 이미지는 busybox 만.
# 퀴즈: Deployment 에는 Ready 조건이 없다(wait), 필드 값으로 기다리기(채우기), 보조 컨테이너의 폴더 가져오기 순서.
# 6(모두 내렸다 되돌리기)은 712 와 겹쳐 뺐다.

K = 'kubectl -n "$NS"'
def kk(s): return s.replace('@K', K)

CLEAN = kk(r"""rm -rf /tmp/*.txt /tmp/*.yaml /tmp/*.sh /tmp/out /tmp/out2 /tmp/.s756_*
@K delete deploy,job,cronjob,svc --all --ignore-not-found --wait=false >/dev/null 2>&1
@K delete sa -l lab=s756 --ignore-not-found --wait=false >/dev/null 2>&1
@K delete events --all >/dev/null 2>&1
for i in $(seq 1 60); do @K delete pod --all --grace-period=1 --wait=false >/dev/null 2>&1; [ -z "$(@K get pod -o name 2>/dev/null)" ] && break; sleep 1; done
""")
RES = '{requests: {cpu: 10m, memory: 8Mi}, limits: {cpu: 50m, memory: 32Mi}}'
UIDS = kk("@K get deploy -l lab=s756 -o jsonpath='{range .items[*]}{.metadata.name} {.metadata.uid}{\"\\n\"}{end}' > /tmp/.s756_uids\n")

b = SetBuilder(756, 'k8s 컨테이너 실행·Deployment 읽기 5: 만든 직후 기다리기, 재시작한 이유 가려내기, 라벨로 고른 Deployment 이미지 올리기, Deployment 현황 보고 스크립트, 컨테이너 둘 Pod 의 폴더 주고받기',
               'Pod 가 아직 없는 때문에 실패하는 배포 스크립트 고치기, 종료 코드가 같은 137 인 Pod 를 이벤트로 가려 점검에 죽은 것과 스스로 끝난 것 찾기, 라벨로 고른 Deployment 여럿의 앱 컨테이너 이미지만 한 번에 올리기, Deployment 현황을 한 줄씩 보고하는 스크립트 만들기, 컨테이너가 둘인 Pod 의 폴더 가져오기와 파일 올리기를 직접 해 봅니다.',
               'k8s', 'k8s', 64, 90, '🔧',
               [{"title": "kubectl wait", "url": "https://kubernetes.io/docs/reference/kubectl/generated/kubectl_wait/"}, {"title": "Deployment", "url": "https://kubernetes.io/docs/concepts/workloads/controllers/deployment/"}, {"title": "Pod 수명 주기", "url": "https://kubernetes.io/docs/concepts/workloads/pods/pod-lifecycle/"}, {"title": "kubectl cp", "url": "https://kubernetes.io/docs/reference/kubectl/generated/kubectl_cp/"}, {"title": "kubectl set image", "url": "https://kubernetes.io/docs/reference/kubectl/generated/kubectl_set/kubectl_set_image/"}], 756)

# 1
LATE_YAML = """apiVersion: apps/v1
kind: Deployment
metadata:
  name: $n
  labels: {lab: s756}
spec:
  replicas: 2
  selector: {matchLabels: {app: $n}}
  template:
    metadata: {labels: {app: $n}}
    spec:
      serviceAccountName: $n-sa
      terminationGracePeriodSeconds: 1
      containers:
      - name: main
        image: busybox:1.36
        command: ["sleep", "3600"]
        resources: """ + RES + "\n"
b.nt('만든 직후에 기다리면 실패하는 배포 스크립트 고치기',
     '배포 스크립트 `/tmp/up.sh` 는 `sh /tmp/up.sh 매니페스트파일 [제한시간(초)]` 로 씁니다. 파일을 `apply` 한 뒤 Pod 가 준비될 때까지 기다렸다가 끝나야 하는데, apply 직후에 돌리면 가끔 `error: no matching resources found` 로 실패합니다(Pod 가 아직 만들어지기 전이라서). `/tmp/web.yaml` 로 돌려 보세요. 스크립트를 고쳐서 다음을 모두 지키게 하세요.\n\n- 파일에 적힌 Deployment 의 Pod 가 **모두 준비되면** 종료 코드 0 으로 끝난다(Pod 가 몇 초 늦게 만들어져도 기다린다)\n- 제한시간(두 번째 인자, 없으면 60초) 안에 준비되지 않으면 **0 이 아닌 종료 코드**로 스스로 끝난다\n- 특정 이름이나 라벨을 스크립트에 박아 두지 않아, 어떤 Deployment 파일로도 동작한다',
     '`apply` 가 끝났다고 Pod 가 있는 건 아닙니다. Deployment 가 ReplicaSet 을 만들고, 그것이 Pod 를 만드는 데 시간이 걸립니다. Pod 를 라벨로 찾는 대신 Deployment 자체의 진행 상태를 기다리는 방법을 찾아보세요. 파일에 적힌 오브젝트를 가리키는 옵션도 있습니다.',
     "cat /tmp/up.sh\ncat > /tmp/up.sh <<'EOF'\n#!/bin/sh\n# 사용법: sh /tmp/up.sh 매니페스트파일 [제한시간(초)]\nkubectl apply -f \"$1\" >/dev/null || exit 1\nkubectl rollout status -f \"$1\" --timeout=\"${2:-60}s\"\nEOF\nsh /tmp/up.sh /tmp/web.yaml 60\necho \"종료 코드 $?\"\n\n# Pod 를 라벨로 고르는 wait 는 Pod 가 하나도 없는 순간 \"no matching resources found\" 로 바로 실패한다. Deployment 의 롤아웃 상태(또는 Available 조건)를 기다리면 Pod 가 만들어지는 시간도 함께 기다리고, 제한시간이 지나면 0 이 아닌 코드로 끝난다.",
     CLEAN + kk(r"""cat > /tmp/web.yaml <<'EOF'
apiVersion: apps/v1
kind: Deployment
metadata:
  name: web
  labels: {lab: s756}
spec:
  replicas: 2
  selector: {matchLabels: {app: web}}
  template:
    metadata: {labels: {app: web}}
    spec:
      terminationGracePeriodSeconds: 1
      containers:
      - name: main
        image: busybox:1.36
        command: ["sleep", "3600"]
        resources: """ + RES + r"""
EOF
cat > /tmp/up.sh <<'EOF'
#!/bin/sh
# 사용법: sh /tmp/up.sh 매니페스트파일 [제한시간(초)]
kubectl apply -f "$1" >/dev/null || exit 1
kubectl wait --for=condition=Ready pod -l app=web --timeout="${2:-60}s"
EOF
"""),
     [chk('배포 스크립트가 있다', '[ -s /tmp/up.sh ]'),
      chk('Pod 가 몇 초 늦게 만들어지는 Deployment 도 모두 준비된 뒤에 성공으로 끝난다',
          kk(r"""T=$(date +%s); D=$(( T % 2 + 2 )); n=ship-$T
@K delete deploy -l lab=s756 --ignore-not-found --wait=false >/dev/null 2>&1
cat > /tmp/.s756_g.yaml <<EOF
""" + LATE_YAML + r"""EOF
( sleep $D; @K create sa $n-sa >/dev/null 2>&1; @K label sa $n-sa lab=s756 >/dev/null 2>&1 ) >/dev/null 2>&1 &
timeout 11 sh /tmp/up.sh /tmp/.s756_g.yaml 10 >/dev/null 2>&1; rc=$?
wait
r=$(@K get deploy $n -o jsonpath='{.status.readyReplicas}' 2>/dev/null)
@K delete deploy $n --ignore-not-found --wait=false >/dev/null 2>&1; @K delete sa $n-sa --ignore-not-found --wait=false >/dev/null 2>&1; rm -f /tmp/.s756_g.yaml
[ "$rc" = 0 ] && [ "$r" = 2 ]""")),
      chk('제한시간 안에 준비되지 않으면 0 이 아닌 종료 코드로 스스로 끝난다',
          kk(r"""T=$(date +%s); n=stuck-$T
cat > /tmp/.s756_b.yaml <<EOF
""" + LATE_YAML + r"""EOF
timeout 6 sh /tmp/up.sh /tmp/.s756_b.yaml 2 >/dev/null 2>&1; rc=$?
@K delete deploy $n --ignore-not-found --wait=false >/dev/null 2>&1; rm -f /tmp/.s756_b.yaml
[ "$rc" != 0 ] && [ "$rc" != 143 ]"""))])

# 2
b.nt('재시작한 Pod 의 이유 가려내기: 점검 때문인가 스스로 끝난 건가',
     'Pod `batch-a` `batch-b` `batch-c` 가 모두 한 번 이상 재시작했습니다(계속 재시작할 수 있습니다). 이유는 제각각입니다. Pod 를 지우거나 고치지 말고 원인을 읽어서 두 파일을 만드세요(Pod 이름만 한 줄).\n\n- `/tmp/probe.txt`: kubelet 이 **살아 있는지 점검(liveness probe)에 실패했다며 컨테이너를 죽여** 재시작된 Pod\n- `/tmp/crash.txt`: 점검과 상관없이 컨테이너가 **스스로 종료 코드 137 로 끝나서** 재시작된 Pod\n- `/tmp/path.txt`: 점검에 실패한 Pod 의 점검이 **찾으려던 파일 경로**(이벤트에 나온 그대로)',
     '종료 코드가 137 인 Pod 가 둘이라 종료 코드와 이유만으로는 가려지지 않습니다. Pod 설정에 점검이 적혀 있다는 것만으로도 부족합니다. kubelet 이 컨테이너를 죽일 때 Pod 이벤트에 남기는 문장을 읽어 보세요.',
     "kubectl get pods -n $NS\nfor p in batch-a batch-b batch-c; do\n  echo \"== $p\"\n  kubectl get pod $p -n $NS -o jsonpath='{.status.containerStatuses[0].lastState.terminated.reason} {.status.containerStatuses[0].lastState.terminated.exitCode}{\"\\n\"}'\n  kubectl get events -n $NS --field-selector involvedObject.name=$p -o custom-columns=REASON:.reason,MESSAGE:.message --no-headers\ndone\nfor p in batch-a batch-b batch-c; do\n  if kubectl get events -n $NS --field-selector involvedObject.name=$p,reason=Killing -o jsonpath='{.items[*].message}' | grep -q liveness; then echo $p > /tmp/probe.txt; fi\ndone\nfor p in batch-a batch-b batch-c; do\n  c=$(kubectl get pod $p -n $NS -o jsonpath='{.status.containerStatuses[0].lastState.terminated.exitCode}')\n  [ \"$c\" = 137 ] && [ \"$p\" != \"$(cat /tmp/probe.txt)\" ] && echo $p > /tmp/crash.txt\ndone\nkubectl get events -n $NS --field-selector reason=Unhealthy -o jsonpath='{.items[*].message}' | grep -o '/tmp/hb-[0-9]*' | head -1 > /tmp/path.txt\ncat /tmp/probe.txt /tmp/crash.txt /tmp/path.txt\n\n# 점검 때문에 죽인 컨테이너와 스스로 137 로 끝난 컨테이너는 종료 코드·이유(Error 137)가 같다. 구별은 이벤트의 Killing(\"failed liveness probe, will be restarted\") 로 한다. 종료 코드가 1 인 Pod 는 둘 다 아니다.",
     CLEAN + kk(r"""T=$(date +%s)
case $(( T % 3 )) in 0) A=probe; B=exit; C=plain;; 1) A=plain; B=probe; C=exit;; *) A=exit; B=plain; C=probe;; esac
mk() { # 이름 종류
  case $2 in
    probe) CMD='["sh", "-c", "touch /tmp/hb-$T; sleep 3; rm /tmp/hb-$T; sleep 3600"]'; PR='{exec: {command: ["cat", "/tmp/hb-$T"]}, initialDelaySeconds: 1, periodSeconds: 2, failureThreshold: 1}';;
    exit) CMD='["sh", "-c", "touch /tmp/hb-x$T; sleep 3; exit 137"]'; PR='{exec: {command: ["cat", "/tmp/hb-x$T"]}, initialDelaySeconds: 30, periodSeconds: 30}';;
    *) CMD='["sh", "-c", "sleep 3; exit 1"]'; PR='null';;
  esac
  @K apply -f - >/dev/null <<EOF
apiVersion: v1
kind: Pod
metadata:
  name: $1
  labels: {lab: s756}
spec:
  terminationGracePeriodSeconds: 1
  containers:
  - name: main
    image: busybox:1.36
    command: $CMD
    livenessProbe: $PR
    resources: """ + RES + r"""
EOF
}
mk batch-a $A; mk batch-b $B; mk batch-c $C
for i in $(seq 1 50); do
  ok=0; for p in batch-a batch-b batch-c; do r=$(@K get pod $p -o jsonpath='{.status.containerStatuses[0].restartCount}' 2>/dev/null); [ "${r:-0}" -ge 1 ] && ok=$((ok+1)); done
  [ $ok = 3 ] && @K get events --field-selector reason=Killing -o jsonpath='{.items[*].message}' 2>/dev/null | grep -q liveness && break
  sleep 1
done
@K get pod -l lab=s756 -o jsonpath='{range .items[*]}{.metadata.name} {.metadata.uid}{"\n"}{end}' > /tmp/.s756_uids
"""),
     [chk('Pod 세 개가 처음 그대로다(지우거나 다시 만들지 않았다)', kk(r"""bad=0; [ "$(wc -l < /tmp/.s756_uids)" = 3 ] || bad=1; while read n u; do [ "$(@K get pod $n -o jsonpath='{.metadata.uid}' 2>/dev/null)" = "$u" ] || bad=1; done < /tmp/.s756_uids; [ $bad = 0 ]""")),
      chk('점검에 실패해 죽임을 당한 Pod 이름이 맞다', kk(r"""e=''; for p in batch-a batch-b batch-c; do @K get events --field-selector involvedObject.name=$p,reason=Killing -o jsonpath='{.items[*].message}' 2>/dev/null | grep -q liveness && e=$p; done; g=$(tr -d '[:space:]' < /tmp/probe.txt 2>/dev/null); [ -n "$e" ] && [ "$g" = "$e" ]""")),
      chk('스스로 137 로 끝난 Pod 이름이 맞다', kk(r"""e=''; for p in batch-a batch-b batch-c; do c=$(@K get pod $p -o jsonpath='{.status.containerStatuses[0].lastState.terminated.exitCode}' 2>/dev/null); @K get events --field-selector involvedObject.name=$p,reason=Killing -o jsonpath='{.items[*].message}' 2>/dev/null | grep -q liveness && continue; [ "$c" = 137 ] && e=$p; done; g=$(tr -d '[:space:]' < /tmp/crash.txt 2>/dev/null); [ -n "$e" ] && [ "$g" = "$e" ]""")),
      chk('점검이 찾으려던 파일 경로가 맞다', kk(r"""e=''; for p in batch-a batch-b batch-c; do m=$(@K get events --field-selector involvedObject.name=$p,reason=Unhealthy -o jsonpath='{.items[*].message}' 2>/dev/null | grep -o '/tmp/hb-[0-9]*' | head -1); @K get events --field-selector involvedObject.name=$p,reason=Killing -o jsonpath='{.items[*].message}' 2>/dev/null | grep -q liveness && e=$m; done; g=$(tr -d '[:space:]' < /tmp/path.txt 2>/dev/null); [ -n "$e" ] && [ "$g" = "$e" ]"""))])

# 3
SHOP_MK = r"""mk() { # 이름 suite 보조컨테이너(1/0)
  S=''
  [ "$3" = 1 ] && S='
      - name: tail
        image: busybox:1.36
        command: ["sleep", "3600"]
        resources: """ + RES + r"""'
  @K apply -f - >/dev/null <<EOF
apiVersion: apps/v1
kind: Deployment
metadata:
  name: $1
  labels: {lab: s756, suite: $2}
spec:
  replicas: 1
  selector: {matchLabels: {app: $1}}
  template:
    metadata: {labels: {app: $1}}
    spec:
      terminationGracePeriodSeconds: 1
      containers:
      - name: app
        image: busybox:1.36
        command: ["sleep", "3600"]
        resources: """ + RES + r"""$S
EOF
}
"""
REV = "{.metadata.annotations.deployment\\.kubernetes\\.io/revision}"
b.nt('라벨로 고른 Deployment 여럿의 앱 이미지만 한 번에 올리기',
     '라벨 `suite=shop` 이 붙은 Deployment 가 여러 개 있습니다(`kubectl get deploy --show-labels`, Running 이 될 때까지 기다리세요). 이들 Pod 의 **앱 컨테이너 `app`** 의 이미지를 `busybox:1.37` 로 올리세요. 조건은 다음과 같습니다.\n\n- 같은 Pod 에 함께 든 다른 컨테이너의 이미지는 그대로 둔다\n- `suite=shop` 이 아닌 Deployment 는 이름이 비슷해도 건드리지 않는다\n- 각 Deployment 의 롤아웃은 **한 번씩만** 일어난다(지우고 다시 만들지 않는다)\n\n새 Pod 가 모두 준비될 때까지 기다리세요.',
     '이미지를 바꾸는 명령은 이름 대신 라벨 선택자로 여러 Deployment 를 한 번에 고를 수 있습니다. 컨테이너를 가리키는 자리에 모든 컨테이너를 뜻하는 기호도 쓸 수 있지만, 그러면 어떤 컨테이너까지 바뀌는지 먼저 생각해 보세요.',
     "kubectl get deploy -n $NS --show-labels\nkubectl set image deployments -l suite=shop app=busybox:1.37 -n $NS\nfor d in $(kubectl get deploy -n $NS -l suite=shop -o name); do kubectl rollout status $d -n $NS --timeout=120s; done\nkubectl get deploy -n $NS -o custom-columns=NAME:.metadata.name,IMAGES:.spec.template.spec.containers[*].image\n\n# -l 로 Deployment 여럿을 한 번에 고르고 컨테이너 이름(app)으로 바꿀 컨테이너를 정한다. \"*=이미지\" 로 하면 같은 Pod 의 보조 컨테이너(tail)까지 바뀐다. 이름이 shop- 으로 시작해도 라벨이 다른 것(shop-legacy)은 고르지 않는다.",
     CLEAN + kk(SHOP_MK) + kk(r"""mk shop-web shop 0; mk shop-api shop 0; mk shop-jobs shop 1; mk shop-legacy legacy 0; mk blog blog 0
for d in shop-web shop-api shop-jobs shop-legacy blog; do @K rollout status deploy/$d --timeout=90s >/dev/null 2>&1; done
""") + UIDS,
     [chk('suite=shop 인 Deployment 셋의 app 컨테이너가 새 이미지다', kk(r"""n=0; for d in shop-web shop-api shop-jobs; do [ "$(@K get deploy $d -o jsonpath='{.spec.template.spec.containers[?(@.name=="app")].image}' 2>/dev/null)" = busybox:1.37 ] && n=$((n+1)); done; [ $n = 3 ]""")),
      chk('같은 Pod 의 다른 컨테이너와 라벨이 다른 Deployment 는 그대로다', kk(r"""[ "$(@K get deploy shop-jobs -o jsonpath='{.spec.template.spec.containers[?(@.name=="tail")].image}' 2>/dev/null)" = busybox:1.36 ] && [ "$(@K get deploy shop-legacy -o jsonpath='{.spec.template.spec.containers[0].image}' 2>/dev/null)" = busybox:1.36 ] && [ "$(@K get deploy blog -o jsonpath='{.spec.template.spec.containers[0].image}' 2>/dev/null)" = busybox:1.36 ] && [ "$(@K get deploy shop-legacy -o jsonpath='""" + REV + r"""' 2>/dev/null)" = 1 ] && [ "$(@K get deploy blog -o jsonpath='""" + REV + r"""' 2>/dev/null)" = 1 ]""")),
      chk('처음의 Deployment 이고 롤아웃이 한 번씩만 일어났다', kk(r"""bad=0; while read n u; do [ "$(@K get deploy $n -o jsonpath='{.metadata.uid}' 2>/dev/null)" = "$u" ] || bad=1; done < /tmp/.s756_uids; for d in shop-web shop-api shop-jobs; do [ "$(@K get deploy $d -o jsonpath='""" + REV + r"""' 2>/dev/null)" = 2 ] || bad=1; done; [ $bad = 0 ]""")),
      chk('새 Pod 가 모두 준비됐다', kk(r"""bad=0; for d in shop-web shop-api shop-jobs; do [ "$(@K get deploy $d -o jsonpath='{.status.updatedReplicas} {.status.readyReplicas} {.status.replicas}' 2>/dev/null)" = "1 1 1" ] || bad=1; [ "$(@K get deploy $d -o jsonpath='{.status.observedGeneration}' 2>/dev/null)" = "$(@K get deploy $d -o jsonpath='{.metadata.generation}' 2>/dev/null)" ] || bad=1; done; [ $bad = 0 ]"""))])

# 4
INV_MK = r"""mk() { # 이름 복제본 이미지
  @K apply -f - >/dev/null <<EOF
apiVersion: apps/v1
kind: Deployment
metadata:
  name: $1
  labels: {lab: s756}
spec:
  replicas: $2
  selector: {matchLabels: {app: $1}}
  template:
    metadata: {labels: {app: $1}}
    spec:
      terminationGracePeriodSeconds: 1
      containers:
      - name: main
        image: $3
        command: ["sleep", "3600"]
        resources: """ + RES + r"""
EOF
}
exp() { @K get deploy -o jsonpath='{range .items[*]}{.metadata.name} {.spec.replicas} {.status.readyReplicas}{"\n"}{end}' 2>/dev/null | awk 'NF>=2{r=($3==""?0:$3); print $1, $2, r}'; }
"""
b.nt('Deployment 현황을 한 줄씩 보고하는 스크립트',
     '이 네임스페이스의 Deployment 현황을 보고하는 스크립트 `/tmp/report.sh` 를 만드세요(Pod 가 준비될 때까지 기다리세요). `sh /tmp/report.sh` 를 실행하면 **Deployment 마다 한 줄**, `이름 원하는개수 준비된개수` 를 공백으로 이어 **이름순**으로 출력해야 합니다. 준비된 Pod 가 하나도 없는 Deployment(복제본이 0 이거나 Pod 가 뜨지 못하는 것)도 준비된 개수를 `0` 으로 적습니다. 값을 직접 적어 넣지 말고 클러스터에서 읽으세요(채점할 때 Deployment 를 몇 개 더 만든 상태로도 돌려 봅니다). 지금 있는 Deployment 는 지우거나 바꾸지 마세요.',
     '`jsonpath` 로 읽으면 값이 없는 필드는 에러 없이 빈칸이 됩니다. 준비된 Pod 가 없을 때 Deployment 의 status 에 그 필드가 어떻게 되어 있는지 `-o yaml` 로 먼저 살펴보세요. 표 형식의 기본 출력에는 같은 정보가 어떻게 보이는지도 확인해 보세요.',
     "kubectl get deploy -n $NS\nkubectl get deploy -n $NS -o yaml | grep -c readyReplicas\ncat > /tmp/report.sh <<'EOF'\n#!/bin/sh\n# READY 열(준비된/원하는)은 0/2 처럼 0 도 적어 준다\nkubectl get deploy --no-headers | awk '{split($2, a, \"/\"); print $1, a[2], a[1]}'\nEOF\nsh /tmp/report.sh\n\n# jsonpath 로 {.status.readyReplicas} 를 읽으면 준비된 Pod 가 없는 Deployment 는 필드가 없어 빈칸이 된다. 표의 READY 열(0/2)을 쓰거나 jsonpath 결과의 빈칸을 0 으로 바꾸면 된다.",
     CLEAN + kk(INV_MK) + kk(r"""T=$(date +%s)
mk inv-a 2 busybox:1.36; mk inv-b 1 busybox:1.36; mk inv-c 1 registry.example.com/none/inv-$T:1; mk inv-d 0 busybox:1.36
@K rollout status deploy/inv-a --timeout=90s >/dev/null 2>&1; @K rollout status deploy/inv-b --timeout=90s >/dev/null 2>&1
"""),
     [chk('보고 스크립트가 있고 줄마다 세 칸이다', '[ -s /tmp/report.sh ] && [ "$(timeout 8 sh /tmp/report.sh 2>/dev/null | awk \'NF && NF!=3\' | wc -l)" = 0 ] && [ "$(timeout 8 sh /tmp/report.sh 2>/dev/null | awk \'NF\' | wc -l)" -ge 4 ]'),
      chk('지금의 모든 Deployment 가 이름순으로 맞게 한 줄씩 나온다(준비된 Pod 가 없는 것은 0)', kk(INV_MK) + r"""[ "$(timeout 8 sh /tmp/report.sh 2>/dev/null | awk 'NF==3{print $1, $2, $3}')" = "$(exp)" ] && [ -n "$(exp)" ]"""),
      chk('Deployment 가 새로 생겨도 같은 방식으로 맞게 나온다(값을 박아 두지 않았다)', kk(INV_MK) + kk(r"""T=$(date +%s); x=zz-off-$T; y=zz-bad-$T
mk $x 0 busybox:1.36; mk $y 1 registry.example.com/none/zz-$T:1
o=$(timeout 8 sh /tmp/report.sh 2>/dev/null | awk 'NF==3{print $1, $2, $3}'); e=$(exp)
@K delete deploy $x $y --ignore-not-found --wait=false >/dev/null 2>&1
[ -n "$e" ] && [ "$o" = "$e" ] && echo "$e" | grep -q "^$x 0 0$" && echo "$e" | grep -q "^$y 1 0$"
"""))])

# 5
b.nt('컨테이너가 둘인 Pod 에서 폴더 가져오고 파일 올리기',
     'Pod `batch` 에는 컨테이너가 둘 있습니다(Running 이 될 때까지 기다리세요). 폴더 `/work/out`(하위 폴더 포함 파일 4개)은 **그중 한 컨테이너 안에만** 있습니다. 두 가지를 하세요.\n\n1. 그 폴더의 파일을 내 터미널의 `/tmp/out` 으로 가져오세요(`/tmp/out/r1.txt` 처럼 바로 들어 있게, 하위 폴더 구조는 그대로).\n2. 내 터미널의 `/tmp/note.txt` 를 **같은 컨테이너**의 `/work/in/note.txt` 로 보내세요.\n\nPod 는 지우지 말고 `/tmp/note.txt` 도 고치지 마세요.',
     '컨테이너를 정하지 않으면 kubectl 은 첫 번째 컨테이너를 고릅니다. 파일이 어느 컨테이너에 있는지부터 찾아보세요. 복사 명령은 컨테이너를 고르는 옵션을 받습니다.',
     "kubectl get pod batch -n $NS -o jsonpath='{.spec.containers[*].name}'\nkubectl exec batch -n $NS -c reporter -- ls /work\nkubectl cp batch:/work/out /tmp/out -c reporter -n $NS\nkubectl cp /tmp/note.txt batch:/work/in/note.txt -c reporter -n $NS\nfind /tmp/out -type f\nkubectl exec batch -n $NS -c reporter -- cat /work/in/note.txt\n\n# -c 를 빼면 첫 번째 컨테이너(prep)에서 찾아 \"tar: /work/out: No such file or directory\" 가 나온다. 폴더는 대상 경로(/tmp/out)에 내용이 바로 풀린다.",
     CLEAN + kk(r"""T=$(date +%s | tail -c 7)
echo "note-$T" > /tmp/note.txt
md5sum < /tmp/note.txt > /tmp/.s756_md5
sed "s/@T@/$T/g" <<'EOF' | @K apply -f - >/dev/null
apiVersion: v1
kind: Pod
metadata:
  name: batch
  labels: {lab: s756}
spec:
  terminationGracePeriodSeconds: 1
  containers:
  - name: prep
    image: busybox:1.36
    command: ["sleep", "3600"]
    resources: """ + RES + r"""
  - name: reporter
    image: busybox:1.36
    command: ["sh", "-c", "mkdir -p /work/out/daily /work/in; for n in 1 2 3; do echo line-@T@-$n > /work/out/r$n.txt; done; echo daily-@T@ > /work/out/daily/d.txt; sleep 3600"]
    resources: """ + RES + r"""
EOF
@K wait --for=condition=Ready pod/batch --timeout=90s >/dev/null 2>&1
for i in $(seq 1 30); do @K exec batch -c reporter -- test -f /work/out/daily/d.txt >/dev/null 2>&1 && break; sleep 1; done
@K get pod batch -o jsonpath='{.metadata.uid}' > /tmp/.s756_uid
"""),
     [chk('Pod 가 처음 그대로다', kk(r"""u=$(@K get pod batch -o jsonpath='{.metadata.uid}' 2>/dev/null); [ -n "$u" ] && [ "$u" = "$(cat /tmp/.s756_uid)" ] && [ "$(@K get pod batch -o jsonpath='{.status.containerStatuses[*].restartCount}' 2>/dev/null)" = "0 0" ]""")),
      chk('폴더의 파일 4개가 /tmp/out 에 구조 그대로, 내용까지 같다', kk(r"""bad=0; [ "$(find /tmp/out -type f 2>/dev/null | sort | tr '\n' ' ')" = "/tmp/out/daily/d.txt /tmp/out/r1.txt /tmp/out/r2.txt /tmp/out/r3.txt " ] || bad=1; for f in r1.txt r2.txt r3.txt daily/d.txt; do [ "$(cat /tmp/out/$f 2>/dev/null)" = "$(@K exec batch -c reporter -- cat /work/out/$f 2>/dev/null)" ] || bad=1; done; [ $bad = 0 ]""")),
      chk('/tmp/note.txt 가 같은 컨테이너의 /work/in/note.txt 로 들어갔다', kk(r"""[ "$(md5sum < /tmp/note.txt)" = "$(cat /tmp/.s756_md5)" ] && [ "$(@K exec batch -c reporter -- cat /work/in/note.txt 2>/dev/null)" = "$(cat /tmp/note.txt)" ]""")),
      chk('다른 컨테이너에는 올리지 않았다', kk(r"""@K exec batch -c prep -- sh -c 'test ! -e /work' >/dev/null 2>&1"""))])

# 7
b.choice('이미 잘 돌아가는 Deployment 에 Ready 를 기다리면',
         'Deployment `web` 의 Pod 가 모두 준비된 상태입니다. `kubectl wait --for=condition=Ready deployment/web --timeout=5s` 를 실행하면 어떻게 될까요?',
         'Pod 의 상태와 Deployment 의 상태는 각각 다른 이름의 조건으로 나옵니다. Deployment 의 조건에 어떤 이름들이 있는지 떠올려 보세요.',
         ['`condition met` 가 바로 출력되고 종료 코드 0 으로 끝난다', 'Ready 조건이 없어서 5초 뒤에 시간 초과 오류로 끝나 버린다', 'Pod 가 모두 준비돼 있어도 새 Pod 가 뜰 때까지 계속 기다린다', 'Deployment 는 wait 대상이 아니라는 오류가 곧바로 난다'], 1,
         'Pod 에는 `Ready` 조건이 있지만 Deployment 의 조건은 `Available`·`Progressing` 입니다. 없는 조건을 기다리면 5초 뒤 `error: timed out waiting for the condition on deployments/web` 로 끝납니다. Deployment 를 기다리려면 `--for=condition=Available` 이나 `kubectl rollout status` 를 씁니다.')
# 8
b.fill('필드 값으로 기다리기', 'Pod `web` 의 단계(`phase`)가 `Running` 이 될 때까지 기다리려고 합니다. 조건 이름이 아니라 **필드 경로로 고른 값** 을 기다리는 형태입니다. 빈칸을 채우세요.', '조건 목록에 없는 값도 필드 경로로 직접 지정해 기다릴 수 있습니다.',
       "kubectl wait --for={0}='{.status.phase}'=Running pod/web", ['jsonpath', 'condition', 'field', 'status', 'phase'], [0],
       '`--for=jsonpath=\'{.status.phase}\'=Running` 처럼 `jsonpath=` 뒤에 필드 경로를, `=` 뒤에 기다릴 값을 씁니다. 조건(`condition=Ready`)에 없는 필드도 기다릴 수 있습니다. `condition=` 은 `status.conditions` 목록의 항목 이름을 기다릴 때 씁니다.')
# 9
b.order('보조 컨테이너에만 있는 폴더를 가져오는 순서', 'Pod 안의 **보조 컨테이너**에만 있는 폴더를 내 터미널로 가져오려고 합니다. 먼저 컨테이너 이름을 알아야 어느 컨테이너를 지정할지 정할 수 있고, 복사하기 전에 그 컨테이너 안에 폴더가 정말 있는지 확인하며, 복사한 결과는 원본과 견주어 마칩니다. 일어나야 하는 순서로 놓으세요.',
         '이름을 모르면 뒤의 명령에 쓸 수 없는 것부터, 결과를 견주려면 먼저 있어야 하는 것까지 의존 관계를 따라가 보세요.',
         ['`kubectl cp -c 컨테이너` 로 그 폴더를 내 터미널로 복사해 온다', '받은 파일의 내용을 컨테이너 안의 원본과 견주어 같은지 본다', '`kubectl get pod` 로 Pod 에 있는 컨테이너 이름 목록을 읽는다', '`kubectl exec -c 컨테이너` 로 그 안에 폴더와 파일이 들어 있는지 확인한다'], [2, 3, 0, 1],
         '컨테이너 이름을 읽어야 `-c` 로 지정할 수 있고, 어느 컨테이너에 폴더가 있는지는 exec 로 안을 들여다보고 확인합니다. 그다음 `kubectl cp -c` 로 복사하고, 마지막으로 원본과 내용을 견줍니다. `-c` 를 빼면 첫 번째 컨테이너에서 찾아 `tar: ... No such file or directory` 가 나옵니다.')

if __name__ == '__main__':
    preview(b)
