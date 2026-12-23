import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1433: k8s 단원 63(롤아웃·Pod 스펙·Kustomize·ConfigMap) 실습 — 퀴즈 305(롤아웃 제어와 설정 주입 2/2) 자리에 둔다(최종 순서는 리드가 정한다). 실습 5개(퀴즈 없음).
# 근거: 2026-12-22 공개 분야 실습 빈틈 채우기(/tmp/fill/brief.md, k8s_add.md).
# 비교한 세트: 단원 63 전부(190·304·194·305·198·306·202·307·205·308 퀴즈, 631·494·345·792·940·683·482·647·941·703·667·730·814 실습),
#   k8s 분야 롤아웃 실습 전체(230·6·33·496·500·645·713·756·824·943), ownerReferences(483:8·487:1), 라벨로 재시작(703:7), pause(26:4·345:8·496), DaemonSet 되돌리기(645:6).
#   DB 에서 deployment.kubernetes.io/revision·restartedAt·updatedReplicas·init 컨테이너의 set image 를 쓰는 실습은 없었다.
#   겹치지 않게 고른 것:
#   - 1번: 483:8·487:1 은 Pod 의 주인(ReplicaSet→Deployment)을 거슬러 오르기만 한다. 345:4·792 는 rollout history 로 옛 리비전의 내용을 읽는다.
#     여기는 반대로 Deployment 의 리비전 번호에서 그 ReplicaSet(revision 어노테이션)과 pod-template-hash 를 찾아, 롤아웃 중에 섞인 Pod 중 새 버전만 고른다.
#     (2026-12-22 손질) setup 이 옛 리비전 Pod 하나를 다시 만들게 해, 나이(AGE)로 가장 새 Pod 둘을 고르는 짐작은 틀린다.
#   - 2번: 345:1·824:5 는 Deployment 하나의 rollout status 를 기다린다. 여기는 READY 가 모두 2/2 로 보이는 Deployment 넷 중 롤아웃이 끝나지 않은 것을 가려낸다
#     (UP-TO-DATE·updatedReplicas 를 읽거나 rollout status 에 짧은 timeout). 원인(이미지·readiness)은 묻지 않는다.
#   - 3번: 230·703:7 등은 rollout restart 를 실행한다. 여기는 이미 일어난 재시작을 Pod 템플릿의 kubectl.kubernetes.io/restartedAt 으로 찾아낸다
#     (환경 변수를 바꿔 리비전만 늘어난 Deployment 가 섞여 있어 리비전 번호로는 못 가린다).
#   - 4번: 23:1·33·339:2 는 앱 컨테이너 이미지 오타를 고친다. 여기는 Init:ErrImagePull 에서 init 컨테이너 이름을 찾아 그 이미지만 set image 로 바꾼다
#     (* 나 다른 컨테이너까지 바꾸면 실패, undo 로는 목표 이미지가 안 된다).
#   - 5번: 345:8·496 은 pause 한 Deployment 하나에 변경을 모았다가 resume 한다. 여기는 다른 팀과 섞인 네임스페이스에서 라벨로 고른 Deployment 여럿을
#     한 번에 멈추고(배포 동결), 멈춘 뒤에 변경을 넣어 Pod 가 바뀌지 않게 하는 순서를 본다(resume 하지 않는다). 겹침(받아들임): pause 가 템플릿 변경을 붙잡는다는 개념은 같다.
# 샌드박스 사실(etude-k8s, k3s v1.36.2 에서 확인 2026-12-22):
#   - minReadySeconds 3600(+progressDeadlineSeconds 7200, 이보다 작으면 거부된다)으로 바꾼 뒤 템플릿을 바꾸면 maxSurge 3·maxUnavailable 0·replicas 3 에서 옛 3 + 새 3 으로 멈추고, 모든 Pod 가 READY 1/1 이다.
#   - 실패하는 새 Pod 가 하나 생긴 replicas 2 Deployment 는 READY 2/2, UP-TO-DATE 1 로 보이고 rollout status 는 시간 초과로 끝난다.
#   - rollout restart 는 Pod 템플릿에 kubectl.kubernetes.io/restartedAt 어노테이션을 넣는다. 멈춘 Deployment 에는 restart 가 거부된다.
#   - init 컨테이너 이미지 오타는 새 Pod 를 Init:ErrImagePull 로 두고 옛 Pod 가 남는다. set image 에 init 컨테이너 이름을 주면 그 이미지만 바뀐다.
#   - pause 한 뒤 set image 하면 새 ReplicaSet 이 생기지 않고 Pod 가 그대로다.
# 이미지는 quest-images.txt 의 busybox:1.36·busybox:1.37 만 쓴다(busybox:1.366 은 일부러 없는 태그). 모든 Pod 는 grace 1초, CPU 요청 5m.
# 값은 실행마다 무작위이고 기대값은 /var/tmp/.lab1433/ 에 둔다(학습자가 읽을 수 있지만 위협 모델 안). 채점은 클러스터에서 다시 계산할 수 있는 것은 다시 계산한다.
L = '/var/tmp/.lab1433'
N = '-n "$NS"'
RES = '{requests: {cpu: 5m, memory: 8Mi}, limits: {cpu: 50m, memory: 32Mi}}'


def put(path, text):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"


CLEAN = (f"rm -rf /tmp/*.txt /tmp/*.yaml {L}; mkdir -p {L}; "
         "kubectl delete deploy --all " + N + " --cascade=foreground --wait=true --timeout=90s >/dev/null 2>&1; "
         "kubectl delete pod --all " + N + " --grace-period=1 --wait=true --timeout=60s >/dev/null 2>&1; true\n")


def setup(body):
    head = ('set -e\nrnd() { od -An -N2 -tu2 /dev/urandom | tr -d " "; }\n'
            'pick2() { case $(( $(rnd) % 6 )) in 0) echo "$1 $2";; 1) echo "$1 $3";; 2) echo "$1 $4";; 3) echo "$2 $3";; 4) echo "$2 $4";; *) echo "$3 $4";; esac; }\n')
    return CLEAN + put(f'{L}/.s.sh', head + body) + f' && NS="$NS" sh {L}/.s.sh; rc=$?; rm -f {L}/.s.sh; exit $rc'


DOCS = [{"title": "Deployment", "url": "https://kubernetes.io/docs/concepts/workloads/controllers/deployment/"},
        {"title": "kubectl rollout", "url": "https://kubernetes.io/docs/reference/kubectl/generated/kubectl_rollout/"},
        {"title": "Init 컨테이너", "url": "https://kubernetes.io/docs/concepts/workloads/pods/init-containers/"}]

b = SetBuilder(1433, '롤아웃 읽고 다루기 손연습: 새 리비전의 Pod, 끝나지 않은 롤아웃, 재시작 흔적, init 컨테이너 이미지, 배포 동결',
               '배포가 진행 중이거나 막혔을 때 지금 상태를 읽고 다뤄 봅니다. 섞여 있는 Pod 중 새 버전만 골라내고, READY 만 보면 멀쩡한 Deployment 중 롤아웃이 끝나지 않은 것을 찾고, 누가 rollout restart 를 했는지 흔적을 읽고, init 컨테이너 이미지만 고치고, 라벨로 고른 Deployment 를 한꺼번에 멈춰 변경을 쌓아 둡니다.',
               'k8s', 'k8s', 63, 133, '🚀', DOCS, 1433)
b.use_case = '배포 중에 어느 Pod 가 새 버전인지, 어느 Deployment 가 아직 덜 끝났는지 확인하고, 배포 동결처럼 롤아웃을 붙잡아 둘 때 써요.'

# ---------- 1. 새 리비전의 Pod 가려내기 ----------
P1 = r'''V1=v$(rnd); V2=v$(rnd); V3=v$(rnd)
cat <<EOF | kubectl apply -n "$NS" -f - >/dev/null
apiVersion: apps/v1
kind: Deployment
metadata: {name: api}
spec:
  replicas: 3
  strategy: {rollingUpdate: {maxSurge: 3, maxUnavailable: 0}}
  selector: {matchLabels: {app: api}}
  template:
    metadata: {labels: {app: api}}
    spec:
      terminationGracePeriodSeconds: 1
      containers:
      - name: app
        image: busybox:1.36
        command: [sleep, "7200"]
        env: [{name: VERSION, value: "$V1"}]
        resources: RES
EOF
kubectl rollout status deploy/api -n "$NS" --timeout=120s >/dev/null
kubectl set env deploy/api -n "$NS" VERSION=$V2 >/dev/null
kubectl rollout status deploy/api -n "$NS" --timeout=120s >/dev/null
kubectl patch deploy api -n "$NS" -p '{"spec":{"minReadySeconds":3600,"progressDeadlineSeconds":7200}}' >/dev/null
kubectl set env deploy/api -n "$NS" VERSION=$V3 >/dev/null
for i in $(seq 1 90); do [ "$(kubectl get deploy api -n "$NS" -o jsonpath='{.status.updatedReplicas}/{.status.readyReplicas}')" = 3/6 ] && break; sleep 1; done
kubectl get rs -n "$NS" -l app=api -o jsonpath='{range .items[*]}{.metadata.name} {.metadata.annotations.deployment\.kubernetes\.io/revision}{"\n"}{end}' | awk '$2==3{print $1}' > LAB/p1.rs
[ -s LAB/p1.rs ]
# 옛 리비전 Pod 하나를 다시 만들게 해 '가장 새 Pod = 새 버전' 이 아니게 한다
oh=$(kubectl get rs -n "$NS" -l app=api -o jsonpath='{range .items[*]}{.metadata.annotations.deployment\.kubernetes\.io/revision} {.metadata.labels.pod-template-hash}{"\n"}{end}' | awk '$1==2{print $2}')
kubectl delete pod -n "$NS" $(kubectl get pods -n "$NS" -l app=api,pod-template-hash=$oh -o jsonpath='{.items[0].metadata.name}') --wait=true >/dev/null
for i in $(seq 1 60); do [ "$(kubectl get pods -n "$NS" -l app=api -o jsonpath='{range .items[*]}{.status.containerStatuses[0].ready}{.metadata.deletionTimestamp}{"\n"}{end}' | grep -cx true)" = 6 ] && break; sleep 1; done
'''.replace('RES', RES).replace('LAB', L)
REV = r"{.metadata.annotations.deployment\.kubernetes\.io/revision}"
b.nt('섞여 있는 Pod 중 새 버전만 골라내기',
     'Deployment `api`(복제본 3)에 세 번째 버전을 내보내는 중입니다. 새 버전이 "사용 가능"으로 인정되기까지 오래 걸리게 설정돼 있어서 지금은 **옛 버전과 새 버전 Pod 가 함께** 떠 있고, 모두 `READY 1/1` 로 보입니다.\n\n'
     '지금 배포 중인 **가장 최근 리비전**에 속한 Pod 의 이름을 `/tmp/new-pods.txt` 에 한 줄에 하나씩 저장하세요. 롤아웃은 건드리지 않습니다(되돌리거나 다시 시작하지 않음).',
     'Deployment 가 만든 ReplicaSet 마다 리비전 번호가 어노테이션으로 붙어 있습니다(`kubectl get rs -o yaml` 에서 `revision` 을 찾아보세요). 그 ReplicaSet 의 Pod 는 이름 가운데와 `pod-template-hash` 라벨에 같은 해시를 가집니다.',
     "kubectl get deploy api -o jsonpath='" + REV + "'; echo        # 지금 리비전 번호(3)\n"
     "kubectl get rs -l app=api -o jsonpath='{range .items[*]}{.metadata.name} " + REV + " {.metadata.labels.pod-template-hash}{\"\\n\"}{end}'\n"
     "rev=$(kubectl get deploy api -o jsonpath='" + REV + "')\n"
     "h=$(kubectl get rs -l app=api -o jsonpath='{range .items[*]}" + REV + " {.metadata.labels.pod-template-hash}{\"\\n\"}{end}' | awk -v r=\"$rev\" '$1==r{print $2}')\n"
     "kubectl get pods -l app=api,pod-template-hash=$h -o jsonpath='{range .items[*]}{.metadata.name}{\"\\n\"}{end}' > /tmp/new-pods.txt\n"
     "cat /tmp/new-pods.txt\n\n"
     "# Deployment 는 템플릿이 바뀔 때마다 ReplicaSet 을 하나 만들고 deployment.kubernetes.io/revision 에 리비전 번호를 적는다.\n"
     "# 그 ReplicaSet 의 Pod 는 pod-template-hash 라벨로 묶인다. READY 나 이미지만 보면 같은 버전처럼 보여도 해시로 가를 수 있다",
     setup(P1),
     [chk('롤아웃은 그대로 진행 중이다',
          f'rs=$(cat {L}/p1.rs 2>/dev/null); [ -n "$rs" ] && [ "$(kubectl get deploy api ' + N + " -o jsonpath='" + REV + "' 2>/dev/null)\" = 3 ] && "
          '[ "$(kubectl get rs "$rs" ' + N + " -o jsonpath='" + REV + "/{.status.replicas}' 2>/dev/null)\" = 3/3 ] && "
          '[ "$(kubectl get deploy api ' + N + " -o jsonpath='{.status.updatedReplicas}/{.status.replicas}' 2>/dev/null)\" = 3/6 ]"),
      chk('/tmp/new-pods.txt 가 새 리비전의 Pod 목록과 같다',
          f'rs=$(cat {L}/p1.rs 2>/dev/null); h=$(kubectl get rs "$rs" ' + N + " -o jsonpath='{.metadata.labels.pod-template-hash}' 2>/dev/null); [ -n \"$h\" ] || exit 1; "
          'e=$(kubectl get pods ' + N + " -l app=api,pod-template-hash=$h -o jsonpath='{range .items[*]}{.metadata.name}{\"\\n\"}{end}' 2>/dev/null | sort); "
          "g=$(sed 's#^pod/##; s/[[:space:]]//g' /tmp/new-pods.txt 2>/dev/null | grep -v '^$' | sort); "
          '[ "$(echo "$e" | grep -c .)" = 3 ] && [ "$e" = "$g" ]')])

# ---------- 2. 끝나지 않은 롤아웃 찾기 ----------
P2 = r'''set -- $(pick2 web cart search mail); S1=$1; S2=$2
for d in web cart search mail; do
cat <<EOF | kubectl apply -n "$NS" -f - >/dev/null
apiVersion: apps/v1
kind: Deployment
metadata: {name: $d}
spec:
  replicas: 2
  selector: {matchLabels: {app: $d}}
  template:
    metadata: {labels: {app: $d}}
    spec:
      terminationGracePeriodSeconds: 1
      containers:
      - name: app
        image: busybox:1.36
        command: [sleep, "7200"]
        env: [{name: MODE, value: normal}]
        readinessProbe:
          exec: {command: [sh, -c, '[ "\$MODE" != broken ]']}
          periodSeconds: 2
        resources: RES
EOF
done
for d in web cart search mail; do kubectl rollout status deploy/$d -n "$NS" --timeout=120s >/dev/null; done
H=""; for d in web cart search mail; do [ "$d" = "$S1" ] || [ "$d" = "$S2" ] || { H=$d; break; }; done
kubectl set image deploy/$S1 -n "$NS" app=busybox:1.366 >/dev/null
kubectl set env deploy/$S2 -n "$NS" MODE=broken >/dev/null
kubectl set env deploy/$H -n "$NS" NOTE=r$(rnd) >/dev/null
kubectl rollout status deploy/$H -n "$NS" --timeout=120s >/dev/null
for d in $S1 $S2; do for i in $(seq 1 60); do [ "$(kubectl get deploy $d -n "$NS" -o jsonpath='{.status.updatedReplicas}/{.status.replicas}')" = 1/3 ] && break; sleep 1; done; done
for i in $(seq 1 20); do kubectl get pods -n "$NS" -l app=$S2 -o jsonpath='{.items[*].status.containerStatuses[0].state.running}' | grep -q startedAt && break; sleep 1; done
printf '%s\n%s\n' $S1 $S2 | sort > LAB/p2
'''.replace('RES', RES).replace('LAB', L)
b.nt('READY 는 다 2/2 인데 끝나지 않은 롤아웃 찾기',
     'Deployment 네 개(`web`, `cart`, `search`, `mail`, 모두 복제본 2)가 있고, 방금 그중 몇 개에 새 버전을 내보냈습니다. `kubectl get deploy` 의 `READY` 는 넷 다 `2/2` 라서 다 끝난 것처럼 보이지만, **롤아웃이 끝나지 않은** Deployment 가 있습니다.\n\n'
     '롤아웃이 끝나지 않은 Deployment 의 이름을 `/tmp/stuck.txt` 에 한 줄에 하나씩 저장하세요. 원인을 고치지는 않습니다.',
     '`READY` 는 준비된 Pod 수일 뿐이라 옛 버전 Pod 도 셉니다. `UP-TO-DATE`(새 템플릿으로 만든 Pod 수)를 함께 보거나, Deployment 마다 `kubectl rollout status` 에 짧은 `--timeout` 을 주고 종료 코드를 보세요.',
     "kubectl get deploy        # UP-TO-DATE 가 복제본 수(2)보다 작은 것을 본다\n"
     "for d in web cart search mail; do\n"
     "  kubectl rollout status deploy/$d --timeout=3s >/dev/null 2>&1 || echo $d\n"
     "done > /tmp/stuck.txt\n"
     "cat /tmp/stuck.txt\n\n"
     "# READY 는 옛 Pod 까지 센 준비된 수라서 롤아웃이 막혀도 2/2 로 보인다. 롤아웃이 끝나려면 새 템플릿의 Pod 가 복제본 수만큼 준비되고\n"
     "# 옛 Pod 가 모두 사라져야 한다(UP-TO-DATE = AVAILABLE = 복제본 수, 전체 Pod 도 그 수). rollout status 가 이 조건을 기다려 준다",
     setup(P2),
     [chk('네 Deployment 가 모두 남아 있다', '[ "$(kubectl get deploy web cart search mail ' + N + ' --no-headers 2>/dev/null | wc -l)" = 4 ]'),
      chk('/tmp/stuck.txt 의 이름이 맞다',
          f"[ -s {L}/p2 ] && g=$(tr -d ' \\t\\r' < /tmp/stuck.txt 2>/dev/null | sed 's#^deployment[^/]*/##' | grep -v '^$' | sort -u) && [ \"$g\" = \"$(cat {L}/p2)\" ]")])

# ---------- 3. rollout restart 흔적 읽기 ----------
P3 = r'''set -- $(pick2 billing orders search notify); R1=$1; R2=$2
for d in billing orders search notify; do
cat <<EOF | kubectl apply -n "$NS" -f - >/dev/null
apiVersion: apps/v1
kind: Deployment
metadata: {name: $d}
spec:
  replicas: 1
  selector: {matchLabels: {app: $d}}
  template:
    metadata: {labels: {app: $d}}
    spec:
      terminationGracePeriodSeconds: 1
      containers:
      - name: app
        image: busybox:1.36
        command: [sleep, "7200"]
        resources: RES
EOF
done
for d in billing orders search notify; do kubectl rollout status deploy/$d -n "$NS" --timeout=120s >/dev/null; done
E=""; for d in notify search orders billing; do [ "$d" = "$R1" ] || [ "$d" = "$R2" ] || { E=$d; break; }; done
kubectl rollout restart deploy/$R1 -n "$NS" >/dev/null
kubectl set env deploy/$E -n "$NS" CACHE_SIZE=$(( $(rnd) % 900 + 100 )) >/dev/null
kubectl rollout restart deploy/$R2 -n "$NS" >/dev/null
for d in $R1 $R2 $E; do kubectl rollout status deploy/$d -n "$NS" --timeout=120s >/dev/null; done
printf '%s\n%s\n' $R1 $R2 | sort > LAB/p3
'''.replace('RES', RES).replace('LAB', L)
b.nt('누가 rollout restart 를 했는지 흔적 읽기',
     'Deployment 네 개(`billing`, `orders`, `search`, `notify`)가 있습니다. 조금 전 누군가 그중 몇 개를 `kubectl rollout restart` 로 다시 시작했고, 다른 하나는 환경 변수를 바꿔 새로 배포했다고 합니다. 지금은 모두 정상입니다.\n\n'
     '**`rollout restart` 로 다시 시작된** Deployment 의 이름을 `/tmp/restarted.txt` 에 한 줄에 하나씩 저장하세요. 환경 변수를 바꿔 새로 배포한 것은 넣지 않습니다.',
     '`rollout restart` 는 Pod 템플릿을 아주 조금 바꿔서 새 Pod 를 띄웁니다. 무엇을 바꾸는지 `kubectl get deploy 이름 -o yaml` 의 `spec.template.metadata` 아래를 보세요. 리비전 번호는 환경 변수를 바꿔도 늘어나서 구별에 쓸 수 없습니다.',
     "kubectl get deploy billing -o jsonpath='{.spec.template.metadata.annotations}'; echo   # 하나씩 본다\n"
     "for d in billing orders search notify; do\n"
     "  t=$(kubectl get deploy $d -o jsonpath='{.spec.template.metadata.annotations.kubectl\\.kubernetes\\.io/restartedAt}')\n"
     "  [ -n \"$t\" ] && echo $d\n"
     "done > /tmp/restarted.txt\n"
     "cat /tmp/restarted.txt\n\n"
     "# rollout restart 는 Pod 템플릿에 kubectl.kubernetes.io/restartedAt 어노테이션(실행한 시각)을 넣는다. 템플릿이 바뀌었으니 새 ReplicaSet 이 생기고 Pod 가 교체된다.\n"
     "# 이 값은 다음 배포에도 그대로 남으므로, '마지막 재시작 시각'을 알고 싶을 때도 여기를 본다",
     setup(P3),
     [chk('네 Deployment 가 모두 남아 있다', '[ "$(kubectl get deploy billing orders search notify ' + N + ' --no-headers 2>/dev/null | wc -l)" = 4 ]'),
      chk('/tmp/restarted.txt 의 이름이 맞다',
          f"[ -s {L}/p3 ] && g=$(tr -d ' \\t\\r' < /tmp/restarted.txt 2>/dev/null | sed 's#^deployment[^/]*/##' | grep -v '^$' | sort -u) && [ \"$g\" = \"$(cat {L}/p3)\" ]")])

# ---------- 4. init 컨테이너 이미지만 고치기 ----------
P4 = r'''cat <<EOF | kubectl apply -n "$NS" -f - >/dev/null
apiVersion: apps/v1
kind: Deployment
metadata: {name: worker}
spec:
  replicas: 1
  selector: {matchLabels: {app: worker}}
  template:
    metadata: {labels: {app: worker}}
    spec:
      terminationGracePeriodSeconds: 1
      initContainers:
      - {name: fetch, image: "busybox:1.36", command: [echo, fetched], resources: RES}
      - {name: migrate, image: "busybox:1.36", command: [echo, migrated], resources: RES}
      containers:
      - name: app
        image: busybox:1.36
        command: [sleep, "7200"]
        resources: RES
EOF
kubectl rollout status deploy/worker -n "$NS" --timeout=120s >/dev/null
kubectl set image deploy/worker -n "$NS" migrate=busybox:1.366 >/dev/null
for i in $(seq 1 60); do kubectl get pods -n "$NS" -l app=worker --no-headers 2>/dev/null | grep -q 'Init:' && break; sleep 1; done
kubectl get deploy worker -n "$NS" -o jsonpath='{.metadata.uid}' > LAB/p4.uid
'''.replace('RES', RES).replace('LAB', L)
WG = "kubectl get deploy worker " + N + " -o jsonpath="
b.nt('Init 에서 멈춘 새 Pod: init 컨테이너 이미지만 고치기',
     'Deployment `worker` 에 새 버전을 내보냈는데 새 Pod 가 `Init:` 으로 시작하는 상태에서 넘어가지 못하고, 옛 Pod 가 계속 일하고 있습니다. 이번 배포에서 바뀐 것은 **init 컨테이너 하나의 이미지**이고, 원래 의도한 이미지는 `busybox:1.37` 이었는데 태그를 잘못 적었다고 합니다.\n\n'
     '문제가 된 init 컨테이너를 찾아 **그 컨테이너의 이미지만** `busybox:1.37` 로 고치고 롤아웃이 끝날 때까지 기다리세요. 다른 컨테이너(init 포함)의 이미지는 그대로 두고, Deployment 를 지우고 다시 만들지 않습니다.',
     '`kubectl describe pod` 의 Init Containers 부분이나 Events 에서 이미지를 받지 못한 컨테이너 이름을 찾습니다. `kubectl set image` 는 `컨테이너이름=이미지` 로 쓰고, init 컨테이너 이름도 그대로 받습니다.',
     "kubectl get pods -l app=worker\n"
     "kubectl describe pod -l app=worker | grep -A3 -E 'migrate:|fetch:' | head -20   # 이미지와 상태를 본다\n"
     "kubectl get deploy worker -o jsonpath='{range .spec.template.spec.initContainers[*]}{.name}={.image}{\"\\n\"}{end}'\n"
     "kubectl set image deploy/worker migrate=busybox:1.37\n"
     "kubectl rollout status deploy/worker --timeout=120s\n\n"
     "# Pod 상태 Init:ErrImagePull / Init:ImagePullBackOff 는 init 컨테이너가 이미지를 못 받았다는 뜻이다.\n"
     "# set image 는 이름이 맞는 컨테이너만 바꾼다(init 포함). '*=이미지' 로 쓰면 모든 컨테이너가 바뀌고, rollout undo 는 옛 태그로 돌아갈 뿐이다",
     setup(P4),
     [chk('문제의 init 컨테이너가 의도한 이미지다', '[ "$(' + WG + "'{.spec.template.spec.initContainers[?(@.name==\"migrate\")].image}' 2>/dev/null)\" = busybox:1.37 ]"),
      chk('다른 컨테이너의 이미지는 그대로다', '[ "$(' + WG + "'{.spec.template.spec.initContainers[?(@.name==\"fetch\")].image}/{.spec.template.spec.containers[?(@.name==\"app\")].image}' 2>/dev/null)\" = busybox:1.36/busybox:1.36 ]"),
      chk('Deployment 를 다시 만들지 않았다', f'[ "$(' + WG + "'{.metadata.uid}' 2>/dev/null)\" = \"$(cat " + L + '/p4.uid 2>/dev/null)" ]'),
      chk('롤아웃이 끝났다', 'kubectl rollout status deploy/worker ' + N + ' --timeout=8s >/dev/null 2>&1')])

# ---------- 5. 배포 동결 ----------
P5 = r'''set -- $(pick2 worker batch web search); X1=$1; X2=$2
for d in api worker batch web search; do
t=shop; [ "$d" = api ] || [ "$d" = "$X1" ] || [ "$d" = "$X2" ] && t=pay
cat <<EOF | kubectl apply -n "$NS" -f - >/dev/null
apiVersion: apps/v1
kind: Deployment
metadata: {name: $d, labels: {team: $t}}
spec:
  replicas: 1
  selector: {matchLabels: {app: $d}}
  template:
    metadata: {labels: {app: $d}}
    spec:
      terminationGracePeriodSeconds: 1
      containers:
      - name: app
        image: busybox:1.36
        command: [sleep, "7200"]
        resources: RES
EOF
echo $d >> LAB/p5.$t
done
for d in api worker batch web search; do kubectl rollout status deploy/$d -n "$NS" --timeout=120s >/dev/null; done
kubectl get pods -n "$NS" -l app=api -o jsonpath='{range .items[*]}{.metadata.name}{"\n"}{end}' | sort > LAB/p5.pods
[ -s LAB/p5.pods ]
'''.replace('RES', RES).replace('LAB', L)
b.nt('배포 동결: 한 팀의 Deployment 를 한꺼번에 멈추고 변경 쌓아 두기',
     '이 네임스페이스에는 두 팀의 Deployment 다섯 개(`api`, `worker`, `batch`, `web`, `search`)가 섞여 있고, 팀은 Deployment 의 `team` 라벨(`pay` 또는 `shop`)로 구분합니다. 결제팀(`team=pay`)이 지금부터 **배포 동결**에 들어갑니다.\n\n'
     '1. 결제팀 Deployment 를 **모두 일시 중지**하세요. 쇼핑팀 Deployment 는 멈추지 않습니다.\n'
     '2. 그다음 동결이 풀리면 나갈 변경으로, 결제팀 `api` 의 `app` 컨테이너 이미지를 `busybox:1.37` 로 바꿔 두세요.\n\n'
     '동결 중이므로 지금 떠 있는 `api` 의 Pod 는 **바뀌면 안 됩니다**(다시 시작하지 않음). 일시 중지를 풀지 않은 채로 끝냅니다.',
     '`kubectl rollout pause -l 라벨=값` 처럼 이름 대신 라벨로 여러 Deployment 를 한 번에 고를 수 있습니다. 순서가 중요합니다: 멈추기 전에 이미지를 바꾸면 그 순간 롤아웃이 시작됩니다.',
     "kubectl get deploy -L team\n"
     "kubectl rollout pause deploy -l team=pay\n"
     "kubectl set image deploy/api app=busybox:1.37\n"
     "kubectl get deploy -L team -o custom-columns=NAME:.metadata.name,TEAM:.metadata.labels.team,PAUSED:.spec.paused\n"
     "kubectl get rs -l app=api        # 새 ReplicaSet 이 생기지 않았다\n\n"
     "# 멈춘 Deployment 는 템플릿이 바뀌어도 새 ReplicaSet 을 만들지 않는다. 동결이 끝나면 kubectl rollout resume deploy -l team=pay 로 쌓인 변경이 한 번에 나간다.\n"
     "# 멈춘 상태에서는 rollout restart 도 거부된다",
     setup(P5),
     [chk('결제팀 Deployment 가 모두 멈춰 있다',
          f'[ -s {L}/p5.pay ] && for d in $(cat {L}/p5.pay); do [ "$(kubectl get deploy $d ' + N + " -o jsonpath='{.spec.paused}' 2>/dev/null)\" = true ] || exit 1; done"),
      chk('쇼핑팀 Deployment 는 멈추지 않았다',
          f'[ -s {L}/p5.shop ] && for d in $(cat {L}/p5.shop); do kubectl get deploy $d ' + N + ' >/dev/null 2>&1 && [ "$(kubectl get deploy $d ' + N + " -o jsonpath='{.spec.paused}' 2>/dev/null)\" != true ] || exit 1; done"),
      chk('api 의 템플릿에 다음 이미지가 들어가 있다',
          '[ "$(kubectl get deploy api ' + N + " -o jsonpath='{.spec.template.spec.containers[?(@.name==\"app\")].image}' 2>/dev/null)\" = busybox:1.37 ]"),
      chk('떠 있는 api 의 Pod 는 바뀌지 않았다',
          '[ "$(kubectl get pods ' + N + " -l app=api -o jsonpath='{range .items[*]}{.metadata.name}{\"\\n\"}{end}' 2>/dev/null | sort)\" = \"$(cat " + L + '/p5.pods 2>/dev/null)" ] && '
          '[ "$(kubectl get pods ' + N + " -l app=api -o jsonpath='{.items[*].spec.containers[0].image}' 2>/dev/null)\" = busybox:1.36 ]")])

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    1: EX + '''# ReplicaSet 마다 리비전 번호를 본다. 번호가 가장 큰 것이 지금 배포 중인 버전이다
kubectl describe rs -l app=api | grep -E '^Name:|deployment.kubernetes.io/revision:'

# 그 ReplicaSet 이름의 끝부분이 해시다. 같은 해시를 가진 Pod 만 고른다
kubectl get pods -l pod-template-hash=6b8d9f7c54
kubectl get pods -l pod-template-hash=6b8d9f7c54 --no-headers -o custom-columns=NAME:.metadata.name > /tmp/new-pods.txt
cat /tmp/new-pods.txt

# Deployment 는 템플릿이 바뀔 때마다 ReplicaSet 을 하나 만들고 deployment.kubernetes.io/revision 에 리비전 번호를 적는다
# 그 ReplicaSet 의 Pod 는 pod-template-hash 라벨로 묶인다. READY 나 이미지만 보면 같은 버전처럼 보여도 해시로 가를 수 있다''',
})

if __name__ == '__main__':
    preview(b)
