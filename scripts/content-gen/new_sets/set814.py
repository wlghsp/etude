import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 814: 롤아웃·Pod 스펙·Kustomize·ConfigMap 실습 — 설정이 바뀌어도 반영되지 않거나, 업데이트가 조용히 멈추는 사고를 실제 상태로 풀어 내기.
# 단원 63 (롤아웃·Pod 스펙·Kustomize·ConfigMap) 의 손연습 세트. 표시 순서 90, pos_seed 814.
#
# 겹침 확인 (DB 의 k8s terminal 전부 + new_sets 의 set7xx·set80x 제목과 본문):
#  - 이 단원에는 이미 같은 주제 실습이 많다: 629:4·791:2(subPath·환경 변수는 갱신되지 않는다), 645·236·33·712(ConfigMap 을 고치고 rollout restart·체크섬), 703:6(undo 는 ConfigMap 을 되돌리지 않는다),
#    792(멈춘 Deployment·리비전 차이·이력 부족·진행 기한·조용히 무시되는 images/patches·쌓이는 해시 ConfigMap), 345/496/500(history --revision·minReadySeconds·change-cause), 667(해시 끄기·replacements),
#    647:6·703:3(깨진 kustomization), 682·487(immutable Secret/ConfigMap 만들기), 497(StatefulSet partition), 683(퍼센트·Recreate), 764·799:7·730:1(볼륨·쿼터 때문에 막히는 롤아웃), 694(사이드카 patch).
#    그래서 아래 일곱 가지는 위 어느 것과도 원인과 고치는 길이 다른 것만 골랐다.
#  - 1번: 볼륨으로 받은 ConfigMap 은 파일이 이미 새 값인데 **프로세스가 옛 값을 쥐고 있다**. 629:4·791:2 는 파일이 안 바뀌는 쪽(subPath·env)이다. 여기서는 재시작하지 않고 모든 Pod 의 프로세스에 신호를 보낸다.
#  - 2번: StatefulSet(OrderedReady) 업데이트가 뒤쪽 Pod 에서 멈춘 뒤 **템플릿을 고쳐도 죽은 Pod 는 저절로 교체되지 않는다**. 497 은 partition 으로 일부만 올리기, 682 는 생성 순서 때문에 멈춘 StatefulSet 이다.
#  - 3번: **required podAntiAffinity + maxUnavailable 0** 이어서 새 Pod 를 둘 자리가 없는 롤링 업데이트. 26 은 antiAffinity 를 거는 법, 703:5 는 지킬 수 없는 nodeAffinity, 799:7·730:1 은 쿼터, 764 는 볼륨이다.
#  - 4번: ConfigMap 볼륨의 **이름 오타 + optional: true** 로 앱이 오류 없이 기본값으로 뜬다. 497 은 optional env 만들기, 791:1 은 env 키 문제다.
#  - 5번: `kubectl patch --type merge` 가 containers **목록을 통째로 바꿔** 사이드카·명령·환경 변수가 사라진 롤아웃을 되돌리고 올바른 방식으로 다시 올린다. 484·694 는 올바른 patch 를 하는 쪽이다.
#  - 6번: kustomize 로 만든 해시 ConfigMap 을 Deployment 와 **다른 곳에서 따로 적용**해 이름 참조가 이어지지 않는다. 667:3 은 해시를 끄는 쪽, 703:3 은 폴더 밖 파일, 792:7 은 쌓인 ConfigMap 정리다.
#  - 7번: `disableNameSuffixHash` + `immutable` 을 함께 써서 **값을 바꾸면 apply 가 거부**되는 경우를 해시를 되살려 고치고, 이전 설정으로 undo 가 되게 남긴다. 487·682 는 immutable 을 만드는 쪽이다.
#  - 퀴즈: preferred 안티어피니티는 지킬 수 없으면 무시된다(노드 하나에 셋 모두 뜸, 클러스터에서 확인), HUP 신호, StatefulSet 복구 순서(고친 뒤 죽은 Pod 를 지운다, 순서를 바꾸면 다시 죽는 것을 확인).
#  - 측정한 사실: 이미 떠 있는 옛 Pod 의 required 안티어피니티가 새 Pod 를 계속 막으므로 required→preferred 만 바꿔서는 3번 업데이트가 끝나지 않는다(v1.35.5). 볼륨 파일은 감시 방식으로 1~2초 안에 갱신됐다.
#
# 실행 환경: 학습자 셸은 etude-k8s 컨테이너(kubectl 1.36, kustomize 5.8, md5sum·awk 있음, python3·jq 없음). 이미지는 busybox:1.36·1.37 만 쓴다(quest-images.txt 에 있음).
# 세션 쿼터와 LimitRange 는 k8s-session.ts 의 값(pods 12, requests.cpu 2). 모든 Pod 는 terminationGracePeriodSeconds 1, 요청은 기본 50m 라 작다.
# 이 세트는 노드가 하나든 여럿이든 돌아가게 3번은 복제본 수를 스케줄 가능한 노드 수로 정한다. 값(토큰)은 $NS 에서 계산해 실행마다 다르다. 설정 값의 정답은 학습자가 고칠 수 있는 오브젝트에서 읽지 않고 $NS 로 다시 계산한다.

DOCS = [{"title": "ConfigMap 이 갱신되는 방식 (볼륨과 환경 변수)", "url": "https://kubernetes.io/docs/concepts/configuration/configmap/#mounted-configmaps-are-updated-automatically"},
        {"title": "StatefulSet 롤링 업데이트와 강제 롤백", "url": "https://kubernetes.io/docs/concepts/workloads/controllers/statefulset/#forced-rollback"},
        {"title": "Deployment 롤링 업데이트 (maxSurge, maxUnavailable)", "url": "https://kubernetes.io/docs/concepts/workloads/controllers/deployment/#rolling-update-deployment"},
        {"title": "Pod 간 안티어피니티", "url": "https://kubernetes.io/docs/concepts/scheduling-eviction/assign-pod-node/#inter-pod-affinity-and-anti-affinity"},
        {"title": "Kustomize 로 설정 관리하기 (configMapGenerator)", "url": "https://kubernetes.io/docs/tasks/manage-kubernetes-objects/kustomization/"}]

b = SetBuilder(814, '롤아웃·설정 실습 8: 파일은 새 값인데 앱은 옛 값, 고쳐도 교체되지 않는 StatefulSet Pod, 둘 자리가 없는 롤링 업데이트, 조용히 기본값으로 뜨는 앱, 사라진 사이드카, 이어지지 않는 해시 이름, 거부되는 immutable 설정',
               '설정과 롤아웃 사고를 실제 클러스터 상태에서 읽어 고칩니다. ConfigMap 파일은 바뀌었는데 프로세스가 옛 값을 쥔 앱, 템플릿을 고쳐도 죽은 Pod 가 그대로인 StatefulSet, 안티어피니티 때문에 멈춘 롤링 업데이트, 볼륨 이름 오타로 기본값으로 뜨는 앱, 병합 patch 가 지운 사이드카, Deployment 와 따로 만들어져 이름이 이어지지 않는 해시 ConfigMap, immutable 때문에 거부되는 kustomize 를 직접 다룹니다.',
               'k8s', 'k8s', 63, 90, '🧩', DOCS, 814)

K = 'kubectl -n "$NS"'
# 앞 과제가 남긴 것을 모두 치운다(쿼터·Pod 개수가 걸린다). Pod 가 사라질 때까지 기다린다.
WIPE = ('rm -rf /tmp/lab /tmp/*.txt /tmp/*.yaml /tmp/*.sh; '
        + K + ' delete deploy,sts,ds,job,cronjob,svc,pdb --all --ignore-not-found --wait=false >/dev/null 2>&1; '
        'for i in $(seq 1 45); do ' + K + ' delete pod --all --grace-period=1 --wait=false >/dev/null 2>&1; '
        '[ -z "$(' + K + ' get pod -o name 2>/dev/null)" ] && break; sleep 1; done; '
        'for x in $(' + K + ' get configmap -o name 2>/dev/null | grep -v kube-root-ca.crt); do ' + K + ' delete "$x" --ignore-not-found --wait=false >/dev/null 2>&1; done; ')
LIVE = 'live() { ' + K + ' get pod -l "$1" --field-selector=status.phase=Running -o jsonpath=\'{range .items[*]}{.metadata.name}{" "}{.metadata.deletionTimestamp}{"\\n"}{end}\' 2>/dev/null | awk \'NF==1{print $1}\'; }; '
# 실행마다 다른 값: $NS 에서 계산한다 (학습자가 읽는 파일에 정답을 두지 않는다)
TOK = 'T=$(printf %s "$NS" | md5sum | cut -c1-6); '

# ---------- 1. 파일은 새 값인데 앱은 옛 값 ----------
# 앱은 시작할 때 한 번 읽어 /tmp/active 에 적고, HUP 을 받으면 다시 읽는다. 볼륨 파일이 새 값이 될 때까지 setup 이 기다린다(감시 방식이라 보통 바로다).
S1 = WIPE + TOK + r'''
kubectl -n "$NS" create configmap pricing-conf --from-literal=tier=silver-$T >/dev/null
kubectl -n "$NS" apply -f - >/dev/null <<'EOF'
apiVersion: apps/v1
kind: Deployment
metadata: {name: pricing}
spec:
  replicas: 2
  selector: {matchLabels: {app: pricing}}
  template:
    metadata: {labels: {app: pricing}}
    spec:
      terminationGracePeriodSeconds: 1
      volumes: [{name: conf, configMap: {name: pricing-conf}}]
      containers:
      - name: app
        image: busybox:1.36
        volumeMounts: [{name: conf, mountPath: /etc/pricing}]
        command:
        - sh
        - -c
        - |
          load() { t=$(cat /etc/pricing/tier); echo "reload tier=$t"; echo "$t" > /tmp/active; }
          t=$(cat /etc/pricing/tier); echo "boot tier=$t"; echo "$t" > /tmp/active
          trap load HUP
          while :; do sleep 1; done
EOF
kubectl -n "$NS" rollout status deploy/pricing --timeout=90s >/dev/null
kubectl -n "$NS" patch configmap pricing-conf --type merge -p "{\"data\":{\"tier\":\"gold-$T\"}}" >/dev/null
for i in $(seq 1 80); do
  n=0; for p in $(kubectl -n "$NS" get pod -l app=pricing -o name); do [ "$(kubectl -n "$NS" exec "$p" -- cat /etc/pricing/tier 2>/dev/null)" = "gold-$T" ] && n=$((n+1)); done
  [ "$n" = 2 ] && break; sleep 2
done
true'''
PODS1 = 'pods() { ' + K + ' get pod -l app=pricing --field-selector=status.phase=Running -o jsonpath=\'{range .items[*]}{.metadata.name}{" "}{.metadata.deletionTimestamp}{"\\n"}{end}\' 2>/dev/null | awk \'NF==1{print $1}\'; }; '
b.nt('ConfigMap 을 고쳤고 Pod 안의 파일도 새 값인데 앱은 옛 값을 쓴다',
     'Deployment `pricing`(Pod 2개)은 ConfigMap `pricing-conf` 를 볼륨으로 `/etc/pricing` 에 붙여 읽습니다. 방금 ConfigMap 의 `tier` 값을 바꿨고, Pod 안 `/etc/pricing/tier` 파일에는 이미 새 값이 보입니다. 그런데 앱이 실제로 쓰는 값(앱이 `/tmp/active` 에 적어 둡니다)은 옛 값 그대로입니다.\n\n'
     '앱 문서에는 "설정이 바뀌면 프로세스에 다시 읽으라는 신호를 보내면 되고, 재시작은 필요 없다"고 적혀 있습니다. **Pod 를 다시 만들거나 Deployment 를 고치지 말고**, 두 Pod 모두 새 값을 쓰게 하세요.',
     '파일이 이미 새 값이라는 것은 쿠버네티스 쪽 일은 끝났다는 뜻입니다. 앱이 어떤 신호에 어떻게 반응하는지는 Pod 를 만든 명세에서 읽을 수 있고, 컨테이너의 첫 프로세스(PID 1)에 신호를 보내려면 컨테이너 안에서 명령을 실행해야 합니다. Pod 는 둘입니다.',
     "kubectl get pod -l app=pricing\nkubectl exec deploy/pricing -- cat /etc/pricing/tier /tmp/active     # 파일은 gold-…, 앱이 쥔 값은 silver-…\nkubectl get deploy pricing -o jsonpath='{.spec.template.spec.containers[0].command[2]}'   # trap load HUP: 이 앱은 HUP 을 받으면 다시 읽는다\n"
     "for p in $(kubectl get pod -l app=pricing -o name); do kubectl exec $p -- kill -HUP 1; done\nsleep 2\nfor p in $(kubectl get pod -l app=pricing -o name); do kubectl exec $p -- cat /tmp/active; done\nkubectl logs -l app=pricing --prefix --tail=3\n\n"
     "# 볼륨으로 붙인 ConfigMap 은 kubelet 이 파일을 바꿔 주지만, 파일을 다시 읽을지는 앱이 정한다. 이 앱은 HUP 에 반응하므로 Pod 마다 PID 1 에 HUP 을 보낸다. Pod 를 새로 만들면 \"재시작 없이\" 조건을 어긴다",
     S1, [chk('두 Pod 가 모두 앱이 쓰는 값으로 ConfigMap 의 새 값을 쥐고 있다',
              TOK + PODS1 + 'n=0; for p in $(pods); do [ "$(' + K + ' exec "$p" -- cat /tmp/active 2>/dev/null)" = "gold-$T" ] || exit 1; n=$((n+1)); done; [ "$n" = 2 ]'),
          chk('Pod 를 다시 만들지 않았다',
              TOK + PODS1 + 'n=0; for p in $(pods); do l=$(' + K + ' logs "$p" 2>/dev/null); echo "$l" | grep -q "^boot tier=silver-$T$" && echo "$l" | grep -q "^reload tier=gold-$T$" || exit 1; [ "$(' + K + ' get pod "$p" -o jsonpath=\'{.status.containerStatuses[0].restartCount}\')" = 0 ] || exit 1; n=$((n+1)); done; [ "$n" = 2 ]'),
          chk('Deployment 와 ConfigMap 은 그대로다',
              TOK + '[ "$(' + K + ' get deploy pricing -o jsonpath=\'{.metadata.generation}\')" = 1 ] && [ "$(' + K + ' get configmap pricing-conf -o jsonpath=\'{.data.tier}\')" = "gold-$T" ]')])

# ---------- 2. 고쳐도 교체되지 않는 StatefulSet Pod ----------
# FEED=broken 이면 컨테이너가 죽는다. 업데이트는 번호가 큰 쪽부터라 ledger-2 가 먼저 바뀌어 멈춘다(앞 두 Pod 는 옛 템플릿으로 정상).
S2 = WIPE + r'''
kubectl -n "$NS" apply -f - >/dev/null <<'EOF'
apiVersion: v1
kind: Service
metadata: {name: ledger}
spec: {clusterIP: None, selector: {app: ledger}, ports: [{port: 80}]}
---
apiVersion: apps/v1
kind: StatefulSet
metadata: {name: ledger}
spec:
  serviceName: ledger
  replicas: 3
  selector: {matchLabels: {app: ledger}}
  template:
    metadata: {labels: {app: ledger}}
    spec:
      terminationGracePeriodSeconds: 1
      containers:
      - name: app
        image: busybox:1.36
        env: [{name: FEED, value: stable}]
        command: ["sh","-c","[ \"$FEED\" = broken ] && { echo feed broken; sleep 1; exit 1; }; touch /tmp/ok; exec sleep 7200"]
        readinessProbe: {exec: {command: ["test","-f","/tmp/ok"]}, periodSeconds: 2}
EOF
kubectl -n "$NS" rollout status sts/ledger --timeout=120s >/dev/null
kubectl -n "$NS" set env sts/ledger FEED=broken >/dev/null
for i in $(seq 1 60); do
  [ "$(kubectl -n "$NS" get pod ledger-2 -o jsonpath='{.status.containerStatuses[0].restartCount}' 2>/dev/null)" -ge 1 ] 2>/dev/null && break; sleep 1
done
true'''
SG = 'g() { ' + K + ' get sts ledger -o jsonpath="$1" 2>/dev/null; }; '
b.nt('StatefulSet 업데이트가 ledger-2 에서 멈췄다: 값을 되돌렸는데도 계속 죽는다',
     '`$NS` 의 StatefulSet `ledger`(Pod 3개)의 컨테이너 환경 변수 `FEED` 를 바꿔 배포했더니 `ledger-2` 가 계속 죽고(`CrashLoopBackOff`) 업데이트가 끝나지 않습니다. `ledger-0`·`ledger-1` 은 옛 설정으로 정상입니다.\n\n'
     '`FEED` 를 **바꾸기 전 값**으로 되돌리면 끝날 줄 알았는데, 그렇게 해도 `ledger-2` 는 여전히 죽습니다. 세 Pod 가 모두 Ready 이고 **모두 StatefulSet 의 현재 설정대로** 돌게 하세요. StatefulSet 을 지우고 다시 만들지는 마세요.',
     '바꾸기 전 값은 StatefulSet 의 이전 리비전에서 읽을 수 있습니다. 템플릿을 고친 뒤에도 `ledger-2` 가 어떤 리비전으로 만들어진 Pod 인지 `kubectl get pod --show-labels` 로 비교해 보고, StatefulSet 컨트롤러가 준비되지 않은 Pod 를 어떻게 다루는지 생각해 보세요.',
     "kubectl rollout status sts/ledger --timeout=10s      # Waiting for 1 pods to be ready...\nkubectl get pods -l app=ledger --show-labels | cut -c1-120\nkubectl logs ledger-2                                  # feed broken\nkubectl rollout history sts/ledger --revision=1 | grep -A1 FEED\n"
     "kubectl set env sts/ledger FEED=stable\nsleep 5\nkubectl get pod ledger-2                               # 여전히 CrashLoopBackOff: 옛(깨진) 템플릿으로 만든 Pod 다\n"
     "kubectl delete pod ledger-2\nkubectl rollout status sts/ledger --timeout=120s\nkubectl get pods -l app=ledger\n\n"
     "# OrderedReady StatefulSet 은 준비되지 않은 Pod 를 스스로 교체하지 않고 그 Pod 가 Ready 가 되길 기다린다. 템플릿을 고쳐도 죽은 Pod 는 깨진 리비전 그대로이므로 직접 지워야 새 템플릿으로 다시 만들어진다(공식 문서의 forced rollback)",
     S2, [chk('세 Pod 가 모두 StatefulSet 의 현재 리비전으로 Ready 다',
             SG + 'rv=$(g \'{.status.updateRevision}\'); [ -n "$rv" ] && [ "$(g \'{.status.currentRevision}\')" = "$rv" ] && [ "$(g \'{.status.readyReplicas}/{.status.updatedReplicas}/{.status.replicas}\')" = 3/3/3 ] && [ "$(' + K + ' get pod -l app=ledger,controller-revision-hash="$rv" --field-selector=status.phase=Running -o name | wc -l)" = 3 ]'),
          chk('환경 변수가 바꾸기 전 값이다',
              SG + '[ "$(g \'{.spec.template.spec.containers[0].env[?(@.name=="FEED")].value}\')" = stable ]'),
          chk('StatefulSet 을 지우고 다시 만들지 않았다', SG + '[ "$(g \'{.metadata.generation}\')" -ge 3 ]')])

# ---------- 3. 둘 자리가 없는 롤링 업데이트 ----------
# 복제본 수 = 스케줄 가능한 노드 수, required podAntiAffinity(노드마다 하나), maxSurge 1 / maxUnavailable 0. 새 Pod 는 둘 노드가 없어 Pending, 옛 Pod 는 그대로.
NODES = r'''nodes() { kubectl get nodes -o jsonpath='{range .items[*]}{.metadata.name}{" "}{range .spec.taints[*]}{.key}={.effect},{end}{"\n"}{end}' 2>/dev/null | awk '{bad=0; n=split($2,a,","); for(i=1;i<=n;i++){ if(a[i] ~ /=(NoSchedule|NoExecute)$/ && a[i] !~ /^node\.kubernetes\.io\//) bad=1 } if(!bad) c++} END{print c+0}'; }; '''
S3 = WIPE + NODES + r'''
N=$(nodes)
kubectl -n "$NS" apply -f - >/dev/null <<EOF
apiVersion: apps/v1
kind: Deployment
metadata: {name: gateway}
spec:
  replicas: $N
  strategy:
    type: RollingUpdate
    rollingUpdate: {maxSurge: 1, maxUnavailable: 0}
  selector: {matchLabels: {app: gateway}}
  template:
    metadata: {labels: {app: gateway}}
    spec:
      terminationGracePeriodSeconds: 1
      affinity:
        podAntiAffinity:
          requiredDuringSchedulingIgnoredDuringExecution:
          - topologyKey: kubernetes.io/hostname
            labelSelector: {matchLabels: {app: gateway}}
      containers:
      - name: app
        image: busybox:1.36
        env: [{name: RELEASE, value: "1"}]
        command: ["sh","-c","echo release=\$RELEASE; exec sleep 7200"]
EOF
kubectl -n "$NS" rollout status deploy/gateway --timeout=120s >/dev/null
kubectl -n "$NS" set env deploy/gateway RELEASE=2 >/dev/null
for i in $(seq 1 40); do
  p=$(kubectl -n "$NS" get pods -o jsonpath='{range .items[*]}{.status.conditions[?(@.type=="PodScheduled")].status}{"\n"}{end}' 2>/dev/null | grep -c False)
  [ "$p" -ge 1 ] && break; sleep 1
done
true'''
SD = 'D() { ' + K + ' get deploy gateway -o jsonpath="$1" 2>/dev/null; }; '
b.nt('새 버전을 올렸는데 새 Pod 는 Pending 이고 옛 Pod 가 하나도 내려가지 않는다',
     'Deployment `gateway` 의 환경 변수 `RELEASE` 를 `2` 로 바꿔 올렸는데 `kubectl rollout status` 가 끝나지 않습니다. 새 Pod 는 `Pending` 이고, 옛 Pod 들은 전부 떠 있는 채 그대로입니다. 노드 자원은 넉넉합니다.\n\n'
     '이 Deployment 는 앞으로의 업데이트에서도 **막히지 않게** 고쳐서, 업데이트(`RELEASE=2`)가 끝나게 하세요.\n\n'
     '- 복제본 수는 그대로 둡니다. 같은 앱의 Pod 가 한 노드에 몰리지 않게 하려는 **의도는 남기세요**(그 설정을 통째로 지우면 안 됩니다).\n'
     '- 노드는 바꿀 수 없습니다.',
     'Pending Pod 의 이벤트에 어떤 규칙 때문에 둘 자리가 없는지 나옵니다. 롤링 업데이트가 "새 Pod 를 먼저 띄우고 옛 Pod 를 내리는" 순서를 지킨다는 점과 그 규칙을 함께 보세요. 고치는 길은 하나가 아닙니다. 고친 뒤에도 새 Pod 가 Pending 으로 오래 남으면 스케줄러가 다시 시도하지 않는 것이니, 그 Pod 를 지워 Deployment 가 다시 만들게 해 보세요.',
     "kubectl get deploy gateway\nkubectl get pods -l app=gateway\nkubectl describe pod -l app=gateway | grep -A3 FailedScheduling    # didn't match pod anti-affinity rules\nkubectl get nodes\nkubectl get deploy gateway -o jsonpath='{.spec.strategy}{\"\\n\"}{.spec.template.spec.affinity}{\"\\n\"}'\n"
     "kubectl patch deploy gateway -p '{\"spec\":{\"strategy\":{\"rollingUpdate\":{\"maxSurge\":0,\"maxUnavailable\":1}}}}'\nkubectl rollout status deploy/gateway --timeout=120s\nkubectl get pods -l app=gateway\n\n"
     "# 고친 뒤에도 새 Pod 가 Pending 으로 계속 남으면(예: required 를 preferred 로 낮추고 maxUnavailable 을 올린 경우) 스케줄러가 다시 시도하지 않은 것이다. kubectl delete pod 로 그 Pending Pod 를 지우면 Deployment 가 다시 만들고 곧 뜬다.\n# 노드마다 하나만 허용(required 안티어피니티)인데 복제본 수가 노드 수와 같으면, 옛 Pod 를 내리기 전에는 새 Pod 가 놓일 노드가 없다. maxUnavailable 이 0 이면 옛 Pod 를 내릴 수 없어 영원히 막힌다. "
     "maxUnavailable 을 1 로 두고 maxSurge 를 0 으로 하면 옛 Pod 하나를 내린 뒤 그 자리에 새 Pod 가 뜬다. Recreate 로 바꾸는 것도 되지만 순간 중단을 허용하는 선택이다. required 를 preferred 로만 낮추는 것은 이 업데이트를 끝내지 못한다(이미 떠 있는 옛 Pod 의 required 규칙이 새 Pod 를 계속 막는다)",
     S3, [chk('복제본 수는 스케줄 가능한 노드 수 그대로다', NODES + SD + '[ "$(D \'{.spec.replicas}\')" = "$(nodes)" ] && [ "$(nodes)" -ge 1 ]'),
          chk('같은 앱 Pod 를 노드마다 흩으려는 설정이 남아 있다',
              SD + 'a=$(D \'{.spec.template.spec.affinity.podAntiAffinity}\'); echo "$a" | grep -q "kubernetes.io/hostname" && echo "$a" | grep -q gateway'),
          chk('다음 업데이트도 막히지 않는 설정이다',
              NODES + SD + 'R=$(D \'{.spec.replicas}\'); t=$(D \'{.spec.strategy.type}\'); req=$(D \'{.spec.template.spec.affinity.podAntiAffinity.requiredDuringSchedulingIgnoredDuringExecution}\'); mu=$(D \'{.spec.strategy.rollingUpdate.maxUnavailable}\'); '
              '[ "$t" = Recreate ] && exit 0; [ -z "$req" ] && exit 0; '
              'v=$(echo "${mu:-25%}" | awk -v r="$R" \'{ if ($0 ~ /%$/) { p=$0; sub(/%/,"",p); print int(r*p/100) } else print $0+0 }\'); [ "$v" -ge 1 ]'),
          chk('RELEASE=2 로 모든 Pod 가 새로 떠서 Ready 다',
              NODES + SD + 'R=$(D \'{.spec.replicas}\'); [ "$(D \'{.status.updatedReplicas}/{.status.availableReplicas}/{.status.replicas}\')" = "$R/$R/$R" ] && [ "$(D \'{.spec.template.spec.containers[0].env[?(@.name=="RELEASE")].value}\')" = 2 ] && [ -z "$(' + K + ' get pods -l app=gateway --field-selector=status.phase=Pending -o name)" ]')])

# ---------- 4. 조용히 기본값으로 뜨는 앱 ----------
# 볼륨이 가리키는 ConfigMap 이름에 오타가 있고 optional: true 라 Pod 는 정상으로 뜬다. 앱은 파일이 없으면 기본값(7)으로 뜬다.
S4 = WIPE + r'''
V=$(( 0x$(printf %s "$NS" | md5sum | cut -c1-2) % 60 + 30 ))
kubectl -n "$NS" create configmap reports-settings --from-literal=retention_days=$V >/dev/null
kubectl -n "$NS" apply -f - >/dev/null <<'EOF'
apiVersion: apps/v1
kind: Deployment
metadata: {name: reports}
spec:
  replicas: 1
  selector: {matchLabels: {app: reports}}
  template:
    metadata: {labels: {app: reports}}
    spec:
      terminationGracePeriodSeconds: 1
      volumes: [{name: settings, configMap: {name: report-settings, optional: true}}]
      containers:
      - name: app
        image: busybox:1.36
        volumeMounts: [{name: settings, mountPath: /etc/reports}]
        command:
        - sh
        - -c
        - |
          if [ -f /etc/reports/retention_days ]; then R=$(cat /etc/reports/retention_days); echo "settings loaded retention_days=$R"
          else R=7; echo "settings not found, using defaults retention_days=7"; fi
          echo "$R" > /tmp/retention
          exec sleep 7200
EOF
kubectl -n "$NS" rollout status deploy/reports --timeout=90s >/dev/null
true'''
SR = 'V=$(( 0x$(printf %s "$NS" | md5sum | cut -c1-2) % 60 + 30 )); R() { ' + K + ' get deploy reports -o jsonpath="$1" 2>/dev/null; }; '
b.nt('보고서 앱이 오류 없이 떴는데 보관 기간이 설정한 값이 아니라 기본값이다',
     'Deployment `reports`(Pod 1개)는 ConfigMap 의 `retention_days` 를 `/etc/reports` 파일로 읽어 보관 기간을 정합니다. Pod 는 `Running` 이고 이벤트에도 경고가 없는데, 앱이 쓰는 보관 기간(`/tmp/retention`)은 ConfigMap 에 적은 값이 아니라 7일입니다.\n\n'
     '원인을 찾아 고쳐서 앱이 **ConfigMap 에 적힌 값**으로 뜨게 하세요. 같은 실수가 다음에 생기면 **Pod 가 조용히 뜨지 않고 바로 눈에 띄게** 만들어 두세요. ConfigMap 의 내용은 바꾸지 않습니다.',
     '앱 로그의 첫 줄과 Pod 안 `/etc/reports` 폴더가 무엇을 말해 주는지 보세요. 그다음 Pod 명세의 볼륨이 가리키는 이름을 `kubectl get configmap` 의 이름과 글자 단위로 견줘 보세요. 볼륨 항목에 "없어도 된다"는 뜻의 필드가 있습니다.',
     "kubectl logs deploy/reports                                  # settings not found, using defaults\nkubectl exec deploy/reports -- ls -la /etc/reports           # 비어 있다\nkubectl get configmap\nkubectl get deploy reports -o jsonpath='{.spec.template.spec.volumes}{\"\\n\"}'   # name: report-settings, optional: true\n"
     "kubectl patch deploy reports --type json -p '[{\"op\":\"replace\",\"path\":\"/spec/template/spec/volumes/0/configMap\",\"value\":{\"name\":\"reports-settings\"}}]'\nkubectl rollout status deploy/reports --timeout=90s\nsleep 3\nkubectl logs -l app=reports --tail=2      # settings loaded retention_days=… (옛 Pod 는 곧 사라진다)\n\n"
     "# optional: true 인 ConfigMap 볼륨은 이름이 틀려도(없어도) Pod 가 정상으로 뜨고 폴더만 빈다. 이름을 고치면서 optional 을 함께 지우면(JSON patch 로 configMap 객체를 통째로 교체) 다음에 이름이 틀릴 때 Pod 가 ContainerCreating 에서 멈춰 바로 눈에 띈다",
     S4, [chk('볼륨이 실제 있는 ConfigMap 을 가리킨다', SR + '[ "$(R \'{.spec.template.spec.volumes[0].configMap.name}\')" = reports-settings ]'),
          chk('없어도 조용히 넘어가게 하는 설정이 남아 있지 않다', SR + '[ "$(R \'{.spec.template.spec.volumes[0].configMap.optional}\')" != true ]'),
          chk('앱이 ConfigMap 의 값으로 떠 있다',
              SR + LIVE + 'n=0; for p in $(live app=reports); do [ "$(' + K + ' exec "$p" -- cat /tmp/retention 2>/dev/null)" = "$V" ] && ' + K + ' logs "$p" 2>/dev/null | grep -q "^settings loaded retention_days=$V$" || exit 1; n=$((n+1)); done; [ "$n" = 1 ]'),
          chk('ConfigMap 의 내용은 그대로다', SR + '[ "$(' + K + ' get configmap reports-settings -o jsonpath=\'{.data.retention_days}\')" = "$V" ]')])

# ---------- 5. patch 가 사이드카와 명령을 지운 롤아웃 ----------
# 누군가 `kubectl patch --type merge` 로 이미지만 바꾸려고 containers 목록을 적었다. 병합 patch 는 목록을 통째로 바꾸므로 logger 와 app 의 명령·환경 변수가 사라진다.
# minReadySeconds 3: 명령 없는 busybox 는 곧바로 끝나 계속 재시작하므로, 잠깐 Ready 로 보이는 순간이 "사용 가능"으로 세어져 롤아웃이 진행되는 일을 막는다. 옛 Pod 는 그대로 서비스 중이다.
S5 = WIPE + TOK + r'''
cat <<'EOF' | sed "s/__T__/$T/" | kubectl -n "$NS" apply -f - >/dev/null
apiVersion: apps/v1
kind: Deployment
metadata: {name: portal}
spec:
  replicas: 2
  minReadySeconds: 3
  strategy:
    type: RollingUpdate
    rollingUpdate: {maxSurge: 1, maxUnavailable: 0}
  selector: {matchLabels: {app: portal}}
  template:
    metadata: {labels: {app: portal}}
    spec:
      terminationGracePeriodSeconds: 1
      containers:
      - name: app
        image: busybox:1.36
        env: [{name: TIER, value: __T__}]
        command: ["sh","-c","echo tier=$TIER; exec sleep 7200"]
      - name: logger
        image: busybox:1.36
        command: ["sleep","7200"]
EOF
kubectl -n "$NS" rollout status deploy/portal --timeout=120s >/dev/null
kubectl -n "$NS" patch deploy portal --type merge -p '{"spec":{"template":{"spec":{"containers":[{"name":"app","image":"busybox:1.37"}]}}}}' >/dev/null
for i in $(seq 1 60); do kubectl -n "$NS" get pods 2>/dev/null | grep -q -E 'CrashLoopBackOff|Completed|Error' && break; sleep 1; done
true'''
SP = 'P() { ' + K + ' get deploy portal -o jsonpath="$1" 2>/dev/null; }; '
b.nt('이미지를 한 줄만 바꿨다는데 새 Pod 가 계속 재시작하고 롤아웃이 끝나지 않는다',
     'Deployment `portal`(Pod 2개)의 컨테이너 `app` 의 이미지를 `busybox:1.37` 로 올리려고 누가 patch 를 하나 적용했습니다. 그 뒤 `kubectl rollout status` 가 끝나지 않고, 새 Pod 는 계속 재시작합니다. 옛 Pod 두 개가 서비스를 이어 가는 중입니다.\n\n'
     '`app` 의 이미지는 `busybox:1.37` 로 올리되, 원래 있던 것들은 **하나도 잃지 않고** Pod 2개가 모두 새 버전으로 정상 서비스하게 하세요. (앱은 시작하면 자기 환경 변수 `TIER` 를 로그에 한 줄 적습니다.)',
     '새 Pod 의 컨테이너 목록과 옛 Pod 의 컨테이너 목록을 견줘 보세요. 그 patch 가 어떤 종류였는지는 로그가 아니라 Deployment 의 현재 명세와 이전 리비전을 보면 알 수 있습니다. 이미 망가진 템플릿 위에 이미지만 다시 바꿔서는 사라진 것이 돌아오지 않습니다.',
     "kubectl get pods -l app=portal\nkubectl get pod -l app=portal -o jsonpath='{range .items[*]}{.metadata.name}{\" \"}{.spec.containers[*].name}{\"\\n\"}{end}'   # 새 Pod 는 app 하나뿐\n"
     "kubectl rollout history deploy/portal\nkubectl rollout history deploy/portal --revision=1 | grep -E 'Image|TIER|Command' \nkubectl rollout undo deploy/portal --to-revision=1\nkubectl rollout status deploy/portal --timeout=120s\n"
     "kubectl set image deploy/portal app=busybox:1.37\nkubectl rollout status deploy/portal --timeout=120s\nkubectl logs -l app=portal -c app --prefix\n\n"
     "# --type merge 는 목록(containers)을 필드 단위로 합치지 않고 통째로 바꾼다. 그래서 logger 가 지워지고 app 의 명령과 환경 변수도 사라졌다(명령이 없는 busybox 는 곧바로 끝난다). 먼저 undo 로 온전한 템플릿으로 돌아간 뒤 set image(또는 이름으로 짝짓는 strategic patch)로 이미지만 바꾼다",
     S5, [chk('app 의 이미지가 새 버전이다', SP + '[ "$(P \'{.spec.template.spec.containers[?(@.name=="app")].image}\')" = busybox:1.37 ]'),
          chk('컨테이너가 app 과 logger 둘 다 남아 있다', SP + '[ "$(P \'{.spec.template.spec.containers[*].name}\' | tr " " "\\n" | sort | tr "\\n" " ")" = "app logger " ]'),
          chk('Pod 2개가 모두 새 템플릿으로 사용 가능하다', SP + '[ "$(P \'{.status.updatedReplicas}/{.status.availableReplicas}/{.status.replicas}\')" = 2/2/2 ]'),
          chk('app 이 환경 변수 TIER 를 원래 값으로 쓰고 있다',
              TOK + LIVE + 'n=0; for p in $(live app=portal); do ' + K + ' logs "$p" -c app 2>/dev/null | grep -q "^tier=$T$" || exit 1; n=$((n+1)); done; [ "$n" = 2 ]')])

# ---------- 6. 이어지지 않는 해시 ConfigMap 이름 ----------
# ConfigMap 은 kustomize 생성기(이름 끝에 해시), Deployment 는 따로 kubectl apply -f. Deployment 는 이름이 해시 없는 billing-conf 를 가리켜 ConfigMap 을 찾지 못한다.
S6 = WIPE + r'''
mkdir -p /tmp/lab/billing/config /tmp/lab/billing/app
cat > /tmp/lab/billing/config/kustomization.yaml <<'EOF'
configMapGenerator:
- name: billing-conf
  literals:
  - CURRENCY=KRW
EOF
cat > /tmp/lab/billing/app/deployment.yaml <<'EOF'
apiVersion: apps/v1
kind: Deployment
metadata:
  name: billing
spec:
  replicas: 1
  selector:
    matchLabels:
      app: billing
  template:
    metadata:
      labels:
        app: billing
    spec:
      terminationGracePeriodSeconds: 1
      containers:
      - name: app
        image: busybox:1.36
        command: ["sh", "-c", "echo currency=$CURRENCY; exec sleep 7200"]
        envFrom:
        - configMapRef:
            name: billing-conf
EOF
kubectl -n "$NS" apply -k /tmp/lab/billing/config >/dev/null
kubectl -n "$NS" apply -f /tmp/lab/billing/app/deployment.yaml >/dev/null
for i in $(seq 1 40); do kubectl -n "$NS" get pods 2>/dev/null | grep -q CreateContainerConfigError && break; sleep 1; done
true'''
SB = 'B() { ' + K + ' get deploy billing -o jsonpath="$1" 2>/dev/null; }; '
b.nt('ConfigMap 은 분명히 만들어져 있는데 Pod 가 설정을 찾지 못해 시작하지 못한다',
     '`/tmp/lab/billing` 에서 설정은 `config` 폴더(kustomize)로, 앱은 `app/deployment.yaml` 로 각각 적용했습니다. `kubectl get configmap` 에는 설정이 분명히 있는데 Deployment `billing` 의 Pod 는 시작하지 못하고 `CreateContainerConfigError` 로 남습니다.\n\n'
     '고쳐서 Pod 가 `Ready` 가 되게 하세요(앱은 시작하면 `currency=` 줄을 로그에 적습니다).\n\n'
     '- 설정을 바꾸면 Pod 가 자동으로 새로 뜨는 지금의 성질(ConfigMap 이름 끝의 해시)은 **지키세요.** 해시를 없애지 마세요.\n'
     '- ConfigMap 을 손으로 만들어 이름을 맞추지 말고, 두 파일을 **kustomize 로 한 번에** 적용할 수 있는 상태로 만드세요.',
     '이벤트가 어떤 이름의 ConfigMap 을 찾는지, 실제 ConfigMap 의 이름과 견줘 보세요. kustomize 는 한 번의 빌드 안에서 ConfigMap 을 가리키는 곳을 찾아 이름을 따라 바꿔 주는데, 따로 적용한 파일에는 그 일이 일어날 수 없습니다.',
     "kubectl get pods\nkubectl describe pod -l app=billing | grep -i -E 'configmap|Error'     # configmap \"billing-conf\" not found\nkubectl get configmap                                                   # billing-conf-xxxxxxxxxx\n"
     "cat > /tmp/lab/billing/kustomization.yaml <<'EOF'\nresources:\n- config\n- app/deployment.yaml\nEOF\nkubectl kustomize /tmp/lab/billing | grep -E 'name: billing-conf|kind:'\n"
     "kubectl apply -k /tmp/lab/billing\nkubectl rollout status deploy/billing --timeout=90s\nsleep 3\nkubectl logs -l app=billing --tail=2      # currency=KRW (옛 Pod 는 곧 사라진다)\n\n"
     "# 생성기는 이름 끝에 내용 해시를 붙이고, 같은 빌드에 들어 있는 Deployment 의 참조도 따라 바꿔 준다. Deployment 를 따로 apply 하면 참조가 옛 이름(billing-conf) 그대로여서 찾지 못한다. 둘을 한 kustomization 에 묶으면 참조가 해시 이름으로 바뀐다",
     S6, [chk('Deployment 가 해시 이름이 붙은 ConfigMap 을 가리키고 그것이 실제로 있다',
             SB + 'n=$(B \'{.spec.template.spec.containers[0].envFrom[0].configMapRef.name}\'); echo "$n" | grep -q -E "^billing-conf-[a-z0-9]{10}$" && [ "$(' + K + ' get configmap "$n" -o jsonpath=\'{.data.CURRENCY}\')" = KRW ]'),
          chk('Pod 가 Ready 이고 설정 값을 쓰고 있다',
              SB + '[ "$(B \'{.status.readyReplicas}/{.status.updatedReplicas}/{.status.replicas}\')" = 1/1/1 ] && ' + K + ' logs deploy/billing 2>/dev/null | grep -q "^currency=KRW$"'),
          chk('폴더의 kustomization 이 지금 클러스터의 Deployment 와 ConfigMap 을 그대로 만들어 낸다',
              'ok=1; for f in $(find /tmp/lab -name kustomization.yaml 2>/dev/null); do d=$(dirname "$f"); kubectl kustomize "$d" 2>/dev/null | grep -q "^kind: Deployment" && kubectl diff -k "$d" >/dev/null 2>&1 && ok=0; done; exit $ok')])

# ---------- 7. immutable 설정이 값 변경을 거부한다 ----------
# disableNameSuffixHash + immutable: 같은 이름의 ConfigMap 을 바꿀 수 없어 apply 가 거부된다. 해시를 되살려(새 이름) 올리고 옛 ConfigMap 은 undo 를 위해 남긴다.
S7 = WIPE + r'''
mkdir -p /tmp/lab/settings
cat > /tmp/lab/settings/deployment.yaml <<'EOF'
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
      terminationGracePeriodSeconds: 1
      containers:
      - name: app
        image: busybox:1.36
        command: ["sh", "-c", "echo level=$LOG_LEVEL; exec sleep 7200"]
        envFrom:
        - configMapRef:
            name: shop-settings
EOF
cat > /tmp/lab/settings/kustomization.yaml <<'EOF'
resources:
- deployment.yaml
configMapGenerator:
- name: shop-settings
  literals:
  - LOG_LEVEL=info
generatorOptions:
  disableNameSuffixHash: true
  immutable: true
EOF
kubectl -n "$NS" apply -k /tmp/lab/settings >/dev/null
kubectl -n "$NS" rollout status deploy/shop --timeout=120s >/dev/null
sed -i 's/LOG_LEVEL=info/LOG_LEVEL=debug/' /tmp/lab/settings/kustomization.yaml
true'''
SS = 'S() { ' + K + ' get deploy shop -o jsonpath="$1" 2>/dev/null; }; '
b.nt('설정 파일의 값만 바꿨는데 apply 가 오류로 거부된다',
     '`/tmp/lab/settings` 는 Deployment `shop`(Pod 2개)과 ConfigMap 을 kustomize 로 적용하는 폴더입니다. 로그 수준을 `info` 에서 `debug` 로 올리려고 `kustomization.yaml` 의 값을 이미 `debug` 로 바꿨는데, `kubectl apply -k /tmp/lab/settings` 가 오류로 거부됩니다. 지금 Pod 들은 `info` 로 돌고 있습니다.\n\n'
     '고쳐서 **두 Pod 모두 `debug` 로** 돌게 하세요.\n\n'
     '- ConfigMap 은 계속 **바꿀 수 없는(immutable) 것**으로 둡니다.\n'
     '- 문제가 생기면 **옛 설정(`info`)으로 `rollout undo`** 해서 돌아갈 수 있어야 합니다. 옛 ConfigMap 을 지우거나 내용을 덮어쓰지 마세요.\n'
     '- 폴더(`kustomization.yaml`)가 앞으로도 클러스터와 같은 상태를 만들어 내야 합니다.',
     '오류 메시지가 어떤 오브젝트의 어떤 필드를 거부하는지 읽어 보세요. 같은 이름의 ConfigMap 을 고칠 수 없다면 "다른 이름으로 올리고 Deployment 가 그 이름을 가리키게" 하면 됩니다. kustomize 는 그 일을 대신 해 주는 기능이 있는데, 지금 파일에서 그 기능을 누가 꺼 두었습니다.',
     "kubectl apply -k /tmp/lab/settings           # ... field is immutable when `immutable` is set\ncat /tmp/lab/settings/kustomization.yaml\n"
     "cat > /tmp/lab/settings/kustomization.yaml <<'EOF'\nresources:\n- deployment.yaml\nconfigMapGenerator:\n- name: shop-settings\n  literals:\n  - LOG_LEVEL=debug\ngeneratorOptions:\n  immutable: true\nEOF\n"
     "kubectl apply -k /tmp/lab/settings\nkubectl rollout status deploy/shop --timeout=120s\nkubectl get configmap\nsleep 3\nkubectl logs -l app=shop --prefix --tail=1      # level=debug (옛 Pod 는 곧 사라진다)\n\n"
     "# disableNameSuffixHash 가 켜져 있으면 값이 바뀌어도 ConfigMap 이름이 같아, immutable 인 오브젝트를 바꾸려다 거부된다. 그 옵션을 빼면 내용 해시가 붙은 새 ConfigMap(shop-settings-…)이 만들어지고 Deployment 가 그것을 가리켜 롤링된다. 옛 shop-settings 는 그대로 남아 있어 rollout undo 가 된다(apply -k 는 옛 것을 지우지 않는다)",
     S7, [chk('두 Pod 가 모두 debug 로 돌고 있다',
              SS + LIVE + '[ "$(S \'{.status.updatedReplicas}/{.status.availableReplicas}/{.status.replicas}\')" = 2/2/2 ] && n=0 && for p in $(live app=shop); do ' + K + ' logs "$p" 2>/dev/null | grep -q "^level=debug$" || exit 1; n=$((n+1)); done; [ "$n" = 2 ]'),
          chk('새 설정이 바꿀 수 없는 ConfigMap 으로 올라가 있다',
              SS + 'n=$(S \'{.spec.template.spec.containers[0].envFrom[0].configMapRef.name}\'); [ -n "$n" ] && [ "$(' + K + ' get configmap "$n" -o jsonpath=\'{.data.LOG_LEVEL}/{.immutable}\')" = debug/true ]'),
          chk('옛 리비전이 가리키는 설정이 그대로 남아 있다',
              K + ' get rs -l app=shop -o jsonpath=\'{range .items[*]}{.metadata.annotations.deployment\\.kubernetes\\.io/revision}{" "}{.spec.template.spec.containers[0].envFrom[0].configMapRef.name}{"\\n"}{end}\' 2>/dev/null | awk \'$1==1{print $2}\' > /tmp/.s814_old; o=$(cat /tmp/.s814_old); rm -f /tmp/.s814_old; '
              '[ -n "$o" ] && [ "$(' + K + ' get configmap "$o" -o jsonpath=\'{.data.LOG_LEVEL}\' 2>/dev/null)" = info ]'),
          chk('폴더의 kustomization 이 지금 클러스터와 같은 상태를 만들어 낸다', 'kubectl kustomize /tmp/lab/settings 2>/dev/null | grep -q "^kind: Deployment" && kubectl diff -k /tmp/lab/settings >/dev/null 2>&1')])

# ---------- 퀴즈 ----------
b.choice('preferred 안티어피니티와 노드가 하나뿐일 때',
         '같은 앱의 Pod 를 노드마다 흩으려고 Deployment 에 `preferredDuringSchedulingIgnoredDuringExecution` 안티어피니티(topologyKey `kubernetes.io/hostname`)를 걸었습니다. 노드가 **하나뿐**인 클러스터에서 복제본을 3개로 만들면 어떻게 될까요?',
         '"가능하면"이라는 말이 규칙의 강도에 대해 무엇을 알려 주는지 생각해 보세요.',
         ['노드가 하나여도 셋 모두 그 노드에 뜬다', '하나만 뜨고 나머지는 Pending 이다', '둘째부터 Pending 으로 계속 남는다', '복제본 수가 노드 수인 1 로 줄어든다'], 0,
         'preferred 는 "되도록" 지키는 선호 조건이라 지킬 수 없으면 무시하고 배치합니다. 노드가 하나면 셋 모두 그 노드에 뜹니다. 반드시 지켜야 하는 `required...` 였다면 둘째부터 `Pending`(didn\'t match pod anti-affinity rules)이 됩니다. 복제본 수는 컨트롤러가 임의로 줄이지 않습니다.')
b.fill('설정을 다시 읽으라는 신호', '데몬에게 "설정 파일을 다시 읽어 달라"고 요청할 때 관례로 쓰는 신호를 보내 Pod 의 첫 프로세스가 재시작 없이 설정을 갱신하게 하는 명령을 완성하세요.', 'PID 1 의 프로세스에게 컨테이너 안에서 신호를 보내는 명령입니다. 프로세스를 끝내는 신호가 아닙니다.',
       'kubectl exec POD -- kill -{0} 1', ['HUP', 'TERM', 'KILL', 'STOP'], [0],
       '`HUP` 은 많은 데몬(nginx·sshd 등)이 설정을 다시 읽는 신호로 씁니다(앱이 그렇게 만들어져 있어야 합니다). `TERM` 은 정상 종료, `KILL` 은 강제 종료(컨테이너가 재시작됨), `STOP` 은 프로세스를 멈춥니다.')
b.order('StatefulSet 업데이트가 뒤쪽 Pod 에서 멈췄을 때 복구하는 순서',
        'StatefulSet(Pod 3개, 기본 순서 관리)의 설정을 바꿔 올렸더니 `-2` 번 Pod 가 죽으며 업데이트가 멈췄습니다. 어느 Pod 가 멈췄는지는 아직 모르는 상태에서 시작합니다. 멈춘 Pod 는 지워지면 그 순간의 StatefulSet 템플릿으로 다시 만들어집니다. 처음 확인부터 마지막 확인까지 순서대로 놓으세요.',
        '무엇을 하려면 그 전에 무엇이 알려져 있거나 끝나 있어야 하는지만 생각하세요.',
        ['새 Pod 가 Ready 가 되고 모두 같은 리비전인지 확인한다', '멈춘 Pod 를 지운다', '문제가 된 설정을 바꾸기 전 값으로 되돌린다', '어느 Pod 가 어떤 상태로 멈췄는지 읽는다'], [3, 2, 1, 0],
        '먼저 멈춘 Pod 와 이유를 읽고, 템플릿을 고칩니다. 고친 뒤에 Pod 를 지워야 새(고친) 템플릿으로 다시 만들어집니다. 순서가 바뀌어 지우고 나서 고치면 다시 깨진 템플릿으로 만들어져 또 죽습니다. 마지막으로 모든 Pod 가 현재 리비전으로 Ready 인지 확인합니다.')

if __name__ == '__main__':
    preview(b)
