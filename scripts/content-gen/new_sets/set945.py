import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 945: k8s 단원 65 실습. 사이드카 패턴 실습 944 뒤에 둔다.
# 근거: docs/research/k8s_books_2026-12-03.md 후보 7 (KP 10장 Singleton Service 관점 참고, 문장은 새로 씀). 사용자(2026-12-03) "깊지만 실습이 없다면 실습을 추가".
# 학습 계정 권한(맥 스튜디오 k3d v1.35, 2026-12-03 확인): 기본 edit 에 coordination.k8s.io/leases 의 모든 동작이 있어 자기 네임스페이스에서 Lease 를 만들고 고칠 수 있다.
# 비교한 세트: Lease·리더 선출은 기존 세트에 0건. 496(Recreate 옵션), 683(Recreate 와 퍼센트 롤링)은 전략 필드 자체를 다룬다.
# 새 각도: "한 번에 하나만 돌아야 하는 앱" 이라는 목적으로 Recreate 고르기, 만료된 Lease 를 다른 후보가 넘겨받기(holder·renewTime·transitions),
#   Lease 로 지금 리더를 찾아 그 Pod 를 지워 넘김 시험하기.
# 허점(받아들임): 2번은 학습자가 kubectl 로 후보 역할을 대신한다. 실제 리더 선출은 앱이 client-go 등으로 같은 일을 한다(설명에 적음).
# 이미지는 quest-images.txt 의 busybox:1.36 만 쓴다. 모든 Pod 는 terminationGracePeriodSeconds 1, CPU 요청 5m.

N = '-n "$NS"'
CLEAN = ("rm -f /tmp/*.txt; "
         "kubectl delete deploy,pod,lease --all " + N + " --ignore-not-found --grace-period=1 --wait=true --timeout=90s >/dev/null 2>&1")
RES = 'resources: {requests: {cpu: 5m, memory: 8Mi}, limits: {cpu: 50m, memory: 32Mi}}'

# 1: 롤링 업데이트로 둔 하나짜리 Deployment
SCHED = CLEAN + f"""
cat <<'EOF' | kubectl apply {N} -f - >/dev/null
apiVersion: apps/v1
kind: Deployment
metadata: {{name: scheduler}}
spec:
  replicas: 1
  strategy: {{type: RollingUpdate, rollingUpdate: {{maxSurge: 1, maxUnavailable: 0}}}}
  selector: {{matchLabels: {{app: scheduler}}}}
  template:
    metadata: {{labels: {{app: scheduler}}}}
    spec:
      terminationGracePeriodSeconds: 1
      containers:
      - name: main
        image: busybox:1.36
        {RES}
        command: [sleep, '7200']
EOF"""

# 2: 10분 전에 갱신이 끊긴 Lease (기간 15초라 이미 만료)
OLD = "$(date -u -d @$(( $(date +%s) - 600 )) +%Y-%m-%dT%H:%M:%S.000000Z)"
EXPIRED = CLEAN + f"""
t={OLD}
cat <<EOF | kubectl apply {N} -f - >/dev/null
apiVersion: coordination.k8s.io/v1
kind: Lease
metadata: {{name: report-leader}}
spec:
  holderIdentity: pod-a
  leaseDurationSeconds: 15
  acquireTime: "$t"
  renewTime: "$t"
  leaseTransitions: 3
EOF"""
LGET = "kubectl get lease report-leader " + N + " -o jsonpath="

# 3: 무작위 이름 Pod 셋 중 하나가 리더로 적힌 Lease
def pod(name):
    return f"""cat <<EOF | kubectl apply {N} -f - >/dev/null
apiVersion: v1
kind: Pod
metadata: {{name: {name}, labels: {{app: sync}}}}
spec:
  terminationGracePeriodSeconds: 1
  containers:
  - name: main
    image: busybox:1.36
    {RES}
    command: [sleep, '7200']
EOF"""
RAND = "$(head -c 2 /dev/urandom | od -An -tx1 | tr -dc 0-9a-f)"
LEADER = (CLEAN + f"\np1=sync-a-{RAND}; p2=sync-b-{RAND}; p3=sync-c-{RAND}\n" + pod('$p1') + "\n" + pod('$p2') + "\n" + pod('$p3') + "\n"
          "case $(( $(od -An -tu1 -N1 /dev/urandom | tr -dc 0-9) % 3 )) in 0) L=$p1;; 1) L=$p2;; *) L=$p3;; esac\n"
          "now=$(date -u +%Y-%m-%dT%H:%M:%S.000000Z)\n"
          f"""cat <<EOF | kubectl apply {N} -f - >/dev/null
apiVersion: coordination.k8s.io/v1
kind: Lease
metadata: {{name: sync-leader}}
spec:
  holderIdentity: $L
  leaseDurationSeconds: 3600
  acquireTime: "$now"
  renewTime: "$now"
EOF
echo "$p1 $p2 $p3" > /tmp/.s945_pods; echo "$L" > /tmp/.s945_leader
kubectl wait --for=condition=Ready pod -l app=sync {N} --timeout=90s >/dev/null 2>&1""")

b = SetBuilder(945, '하나만 돌아야 하는 앱 실습: Recreate 로 겹치지 않게, 만료된 Lease 넘겨받기, 리더 Pod 를 지워 넘김 시험',
               '정기 작업 스케줄러처럼 **동시에 둘이 돌면 안 되는 앱**을 다룹니다. 업데이트 중에도 겹치지 않게 Deployment 전략을 고르고, 리더를 정하는 데 쓰는 **Lease** 를 직접 읽고 고쳐 봅니다. Lease 는 "지금 누가 잠금을 쥐고 있고 언제 마지막으로 갱신했는지" 를 적어 두는 작은 오브젝트예요.',
               'k8s', 'k8s', 65, 0, '👑',
               [{"title": "Lease", "url": "https://kubernetes.io/docs/concepts/architecture/leases/"},
                {"title": "Deployment 전략", "url": "https://kubernetes.io/docs/concepts/workloads/controllers/deployment/#strategy"},
                {"title": "kubectl patch", "url": "https://kubernetes.io/docs/reference/kubectl/generated/kubectl_patch/"}], 945)
b.use_case = '중복 실행되면 안 되는 스케줄러·배치를 여러 벌 띄울 때, 지금 누가 일하고 있는지와 넘김이 되는지 확인할 때 써요.'

# 1
b.nt('업데이트 중에도 둘이 겹치지 않게 하기',
     'Deployment `scheduler` 가 업데이트할 때도 **Pod 가 동시에 둘이 되지 않게** 배포 전략을 바꾸세요. 지금은 롤링 업데이트라 새 Pod 가 뜬 뒤에 옛 Pod 가 내려가서, 잠깐 둘이 함께 돕니다.',
     '`spec.strategy.type` 을 옛 것을 먼저 모두 내리고 새것을 띄우는 전략으로 바꿉니다. 이때 `rollingUpdate` 설정은 함께 지워야 합니다. `kubectl patch deploy scheduler -p \'{"spec":{"strategy":{"type":"…","rollingUpdate":null}}}\'` 처럼 쓰세요.',
     "kubectl patch deploy scheduler -p '{\"spec\":{\"strategy\":{\"type\":\"Recreate\",\"rollingUpdate\":null}}}'\n"
     "kubectl get deploy scheduler -o jsonpath='{.spec.strategy}'; echo\n\n"
     "# Recreate 는 업데이트 때 잠깐 Pod 가 하나도 없는 시간이 생기는 대신 둘이 겹치지 않는다. 노드 장애 같은 상황까지 막으려면 앱이 Lease 같은 잠금을 함께 쓴다",
     SCHED,
     [chk('겹치지 않는 전략으로 바꿨다', '[ "$(kubectl get deploy scheduler ' + N + ' -o jsonpath=\'{.spec.strategy.type}\' 2>/dev/null)" = Recreate ]'),
      chk('복제본은 하나 그대로다', '[ "$(kubectl get deploy scheduler ' + N + ' -o jsonpath=\'{.spec.replicas}\' 2>/dev/null)" = 1 ]')])

# 2
b.nt('만료된 Lease 넘겨받기',
     'Lease `report-leader` 를 후보 `pod-b` 가 넘겨받게 고치세요. 지금 주인 `pod-a` 는 10분 전에 갱신이 끊겼고 기간(`leaseDurationSeconds`)은 15초라 이미 만료됐습니다. 넘겨받을 때는 **주인(`holderIdentity`)을 `pod-b` 로, 갱신 시각(`renewTime`)을 지금으로, 넘김 횟수(`leaseTransitions`)를 하나 늘립니다.**',
     '`kubectl get lease report-leader -o yaml` 로 지금 값을 보세요. 시각은 `date -u +%Y-%m-%dT%H:%M:%S.000000Z` 모양으로 씁니다. `kubectl patch lease report-leader --type=merge -p \'{"spec":{...}}\'` 로 세 필드를 한 번에 바꾸세요.',
     "kubectl get lease report-leader -o yaml\n"
     "now=$(date -u +%Y-%m-%dT%H:%M:%S.000000Z)\n"
     "kubectl patch lease report-leader --type=merge -p \"{\\\"spec\\\":{\\\"holderIdentity\\\":\\\"pod-b\\\",\\\"renewTime\\\":\\\"$now\\\",\\\"acquireTime\\\":\\\"$now\\\",\\\"leaseTransitions\\\":4}}\"\n\n"
     "# 리더 선출 라이브러리(client-go 의 leaderelection 등)는 이 일을 자동으로 한다: 주인이 기간 안에 갱신하지 못하면 다른 후보가 resourceVersion 을 맞춰 넘겨받고, 동시에 둘이 고치면 한쪽만 성공한다",
     EXPIRED,
     [chk('주인을 바꿨다', '[ "$(' + LGET + '\'{.spec.holderIdentity}\' 2>/dev/null)" = pod-b ]'),
      chk('갱신 시각이 지금이다', 'r=$(' + LGET + '\'{.spec.renewTime}\' 2>/dev/null | cut -c1-19 | tr T " "); [ -n "$r" ] && d=$(( $(date -u +%s) - $(date -u -d "$r" +%s) )); [ "${d:-999}" -ge -60 ] && [ "${d:-999}" -le 300 ]'),
      chk('넘김 횟수가 하나 늘었다', '[ "$(' + LGET + '\'{.spec.leaseTransitions}\' 2>/dev/null)" = 4 ]')])

# 3
b.nt('지금 리더 Pod 를 찾아 지우기',
     'Lease `sync-leader` 에 적힌 **지금 리더 Pod** 를 찾아 그 Pod 만 지우세요. 리더가 갑자기 사라졌을 때 넘김이 되는지 시험하려는 것입니다. Pod `sync-…` 셋은 이름이 무작위이고, 리더가 아닌 Pod 는 남겨 둡니다.',
     'Lease 의 `spec.holderIdentity` 에 리더 이름이 있습니다. `kubectl get lease sync-leader -o jsonpath=\'{.spec.holderIdentity}\'` 로 읽어 `kubectl delete pod` 에 넘기세요.',
     "kubectl get lease sync-leader -o jsonpath='{.spec.holderIdentity}'; echo\n"
     "kubectl delete pod $(kubectl get lease sync-leader -o jsonpath='{.spec.holderIdentity}') --grace-period=1\n"
     "kubectl get pods -l app=sync\n\n"
     "# 실제 앱이라면 남은 Pod 중 하나가 Lease 기간이 지난 뒤 넘겨받는다. 기간이 길수록 장애 뒤 공백이 길고, 짧을수록 갱신 요청이 잦다",
     LEADER,
     [chk('리더 Pod 가 없다', 'l=$(cat /tmp/.s945_leader 2>/dev/null); [ -n "$l" ] && ! kubectl get pod "$l" ' + N + ' >/dev/null 2>&1'),
      chk('나머지 Pod 는 남아 있다', 'l=$(cat /tmp/.s945_leader); n=0; for p in $(cat /tmp/.s945_pods); do [ "$p" = "$l" ] && continue; kubectl get pod "$p" ' + N + ' >/dev/null 2>&1 && n=$((n+1)); done; [ "$n" = 2 ]')])

b.choice('replicas 1 만으로는 부족한 까닭',
         '정기 작업 스케줄러를 `replicas: 1` 인 Deployment 로 띄웠습니다. 그래도 **잠깐 둘이 동시에 돌 수 있는** 때로 알맞은 것은?',
         '1번에서 바꾸기 전 전략을 떠올려 보세요.',
         ["롤링 업데이트 중 새 Pod 가 뜬 뒤 옛 Pod 가 내려가기 전", "kubectl get pods 로 목록을 조회해 Pod 정보를 다시 읽어 올 때", "Pod 의 readinessProbe 가 실패해 Service 에서 잠시 빠졌을 때", "Service 가 없어 스케줄러 Pod 를 가리키는 주소가 정해지지 않았을 때"], 0,
         '롤링 업데이트(maxSurge 1)는 새 Pod 를 먼저 띄우고 옛 Pod 를 내리므로 잠깐 둘이 돕니다. Recreate 로 막을 수 있지만, 노드와 연락이 끊겨 옛 Pod 가 살아 있는 채로 새 Pod 가 뜨는 경우까지 막으려면 앱이 Lease 같은 잠금을 함께 씁니다. 나머지 보기는 Pod 수와 상관이 없습니다.')

b.fill('리더 이름이 적힌 필드', 'Lease 에서 **지금 잠금을 쥔 후보의 이름**을 읽는 jsonpath 입니다. 빈칸을 채우세요.', '3번에서 읽은 필드입니다.',
       "kubectl get lease sync-leader -o jsonpath='{.spec.{0}}'", ['holderIdentity', 'leader', 'owner', 'holder'], [0],
       'Lease 의 `spec.holderIdentity` 에 지금 주인의 이름이, `renewTime` 에 마지막 갱신 시각이, `leaseDurationSeconds` 에 갱신 없이 버틸 수 있는 기간이 들어 있습니다.')

if __name__ == '__main__':
    preview(b)
