import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1426: k8s 기초(단원 6) 쉬운 실습 5 — 파일과 Deployment 로 일하는 기본기, Pod 를 하나씩 살피기, 사라진 Pod 의 흔적. 실습 5개(퀴즈 없음).
# 근거: 2026-12-22 빈틈 채우기(공개 분야 실습 보강). 퀴즈 46(kubectl 명령과 YAML 해부하기) 뒤에 둔다(display_order 48).
# 비교한 세트: 단원 6 의 823·798·948·1103·1104, 단원 60 의 6·19·20·33·224·336·342·824, 형제 세트 1425,
#   그리고 같은 도구를 쓰는 깊은 단원(735 라벨로 모든 종류 정리, 666 Pod 빼내기, 942:1·771:5 Pod 안 로그 파일, 798:2 Events 로 이미지 오류 읽기).
# 겹치지 않게 고른 것:
#  1 폴더째 apply 하고 get -f 로 그 파일들의 오브젝트만 보기(342:9 는 한 파일에 여러 문서, 948:4 는 파일 하나 고쳐 apply, 단원 62 의 702:5 는 하위 폴더까지 -R 적용 뒤 라벨로 골라 지우기 — 여기는 입문용 폴더 하나).
#  2 혼자 떠 있는 Pod 를 같은 이미지·환경 변수의 Deployment 로 옮기고 원래 Pod 지우기(948:3 은 주인 없는 Pod 가려내기만).
#  3 Deployment 에 라벨을 붙여도 Pod 에는 안 붙는다: Pod 템플릿의 라벨을 고쳐 새 Pod 까지 붙게 하기(336:6~8 은 오브젝트에 직접 label).
#  4 Pod 네 개를 하나씩 exec 해 파일이 다른 하나 찾기(1104:1 은 Pod 하나의 환경 변수, 824:4·1104:2 는 cp).
#  5 이미 지워진 Pod 의 이름을 Events 에서 찾기(798:2 는 살아 있는 Pod 의 이벤트에서 이유 읽기).
# 기대값은 setup 이 /var/tmp/.lab1426 에 남기고 체크가 비교한다(학습자가 고치는 /tmp 에서 계산하지 않는다).
# 샌드박스 사실(측정, 이 클러스터 kubectl v1.36.2·k3s v1.36.2): 지운 Pod 의 이벤트(Scheduled·Pulled·Created·Started·Killing)가 Pod 가 사라진 뒤에도 조회된다,
#   학습 계정은 자기 네임스페이스의 events 를 지울 수 있다(5번 setup 이 앞선 nightly- 이벤트만 지운다).
# 이미지는 busybox:1.36, nginx:1.27-alpine 만 쓴다. 모든 Pod 는 terminationGracePeriodSeconds 1, 작은 requests·limits.

N = '-n "$NS"'
LAB = '/var/tmp/.lab1426'
CLEAN = ("rm -rf /tmp/*.txt /tmp/*.yaml /tmp/shop; rm -rf " + LAB + "; mkdir -p " + LAB + "; "
         "kubectl delete cm shop-config " + N + " --ignore-not-found >/dev/null 2>&1; "
         "kubectl delete deploy,svc,pod --all " + N + " --ignore-not-found --grace-period=1 --wait=true --timeout=90s >/dev/null 2>&1")
RES = 'resources: {requests: {cpu: 5m, memory: 8Mi}, limits: {cpu: 50m, memory: 32Mi}}'
HEX = "$(head -c 3 /dev/urandom | od -An -tx1 | tr -d ' \\n')"
DOCS = [{"title": "kubectl apply 로 오브젝트 관리하기", "url": "https://kubernetes.io/docs/tasks/manage-kubernetes-objects/declarative-config/"},
        {"title": "Deployment", "url": "https://kubernetes.io/docs/concepts/workloads/controllers/deployment/"},
        {"title": "라벨과 셀렉터", "url": "https://kubernetes.io/docs/concepts/overview/working-with-objects/labels/"},
        {"title": "kubectl events·get events", "url": "https://kubernetes.io/docs/reference/kubectl/generated/kubectl_events/"}]


def deploy(name, replicas, image='nginx:1.27-alpine', extra=''):
    return f"""cat <<EOF | kubectl apply {N} -f - >/dev/null
apiVersion: apps/v1
kind: Deployment
metadata:
  name: {name}
  labels: {{app: {name}}}
spec:
  replicas: {replicas}
  selector:
    matchLabels: {{app: {name}}}
  template:
    metadata:
      labels: {{app: {name}}}
    spec:
      terminationGracePeriodSeconds: 1
      containers:
      - name: main
        image: {image}
        {RES}{extra}
EOF
kubectl rollout status deploy/{name} {N} --timeout=120s >/dev/null 2>&1"""


b = SetBuilder(1426, 'k8s 기초 손연습 5: 폴더째 적용, Pod 를 Deployment 로 옮기기, 새 Pod 에도 붙는 라벨, Pod 마다 확인하기, 사라진 Pod 의 흔적',
               '파일과 Deployment 로 일하는 기본기를 쉬운 실습으로 익힙니다. YAML 폴더를 한 번에 적용하고, 혼자 떠 있는 Pod 를 Deployment 로 옮기고, '
               'Deployment 가 만드는 Pod 에 라벨을 붙이고, 여러 Pod 를 하나씩 들여다보고, 이미 지워진 Pod 의 이름을 이벤트에서 찾습니다.',
               'k8s', 'k8s', 6, 48, '🧰', DOCS, 1426)
b.use_case = '받은 YAML 묶음을 적용하고, 손으로 띄운 Pod 를 Deployment 로 옮기고, Pod 마다 다른 상태와 사라진 Pod 를 kubectl 로 추적하는 일을 손에 익혀요.'

# ---------- 1. 폴더째 적용 ----------
FOLDER = CLEAN + "\nmsg=welcome-" + HEX + "\necho \"$msg\" > " + LAB + "/msg\nmkdir -p /tmp/shop\n" + """cat > /tmp/shop/10-config.yaml <<EOF
apiVersion: v1
kind: ConfigMap
metadata: {name: shop-config}
data:
  GREETING: $msg
EOF
cat > /tmp/shop/20-deploy.yaml <<'EOF'
apiVersion: apps/v1
kind: Deployment
metadata: {name: shop, labels: {app: shop}}
spec:
  replicas: 1
  selector: {matchLabels: {app: shop}}
  template:
    metadata: {labels: {app: shop}}
    spec:
      terminationGracePeriodSeconds: 1
      containers:
      - name: main
        image: nginx:1.27-alpine
        """ + RES + """
        envFrom: [{configMapRef: {name: shop-config}}]
EOF
cat > /tmp/shop/30-service.yaml <<'EOF'
apiVersion: v1
kind: Service
metadata: {name: shop}
spec:
  selector: {app: shop}
  ports: [{port: 80}]
EOF"""
b.nt('YAML 폴더를 한 번에 적용하고 그 오브젝트만 보기',
     '`/tmp/shop` 폴더에 ConfigMap·Deployment·Service YAML 이 파일 세 개로 나뉘어 있습니다. 파일마다 따로 적용하지 말고 **폴더째 한 번에** 적용하세요. '
     '적용한 뒤 Deployment 의 Pod 가 준비될 때까지 기다리고, 그 폴더에 적힌 오브젝트들만 골라 상태를 확인해 보세요.',
     '`kubectl apply -f` 에는 파일 대신 폴더를 줄 수 있습니다. `kubectl get -f 폴더` 도 같은 방식으로 그 파일들에 적힌 오브젝트만 보여 줍니다.',
     "ls /tmp/shop\n"
     "kubectl apply -f /tmp/shop/\n"
     "kubectl rollout status deploy/shop --timeout=90s\n"
     "kubectl get -f /tmp/shop/\n"
     "kubectl exec deploy/shop -- printenv GREETING\n\n"
     "# 폴더 안의 .yaml·.yml·.json 파일을 이름순으로 적용한다. 하위 폴더까지 넣으려면 -R(--recursive)\n"
     "# 파일 이름 앞 번호(10-, 20-)로 ConfigMap 이 먼저 만들어지게 해 두는 경우가 많다\n"
     "# 지울 때도 kubectl delete -f /tmp/shop/ 으로 그 폴더에 적힌 것만 지운다",
     FOLDER,
     [chk('폴더의 세 오브젝트가 모두 만들어졌다',
          'kubectl get cm shop-config ' + N + ' >/dev/null 2>&1 && kubectl get deploy shop ' + N + ' >/dev/null 2>&1 && '
          '[ "$(kubectl get svc shop ' + N + ' -o jsonpath=\'{.spec.selector.app}\' 2>/dev/null)" = shop ]'),
      chk('shop Pod 가 준비됐고 설정 값을 받았다',
          '[ "$(kubectl get deploy shop ' + N + ' -o jsonpath=\'{.status.readyReplicas}\' 2>/dev/null)" = 1 ] && '
          '[ "$(kubectl exec deploy/shop ' + N + ' -- printenv GREETING 2>/dev/null)" = "$(cat ' + LAB + '/msg)" ]')])

# ---------- 2. Pod 를 Deployment 로 옮기기 ----------
MOVE = CLEAN + "\nsite=site-" + HEX + "\necho \"$site\" > " + LAB + "/site\n" + """cat <<EOF | kubectl apply """ + N + """ -f - >/dev/null
apiVersion: v1
kind: Pod
metadata: {name: legacy, labels: {app: legacy}}
spec:
  terminationGracePeriodSeconds: 1
  containers:
  - name: main
    image: nginx:1.27-alpine
    """ + RES + """
    env: [{name: SITE_ID, value: $site}]
EOF
kubectl wait --for=condition=ready pod/legacy """ + N + """ --timeout=90s >/dev/null 2>&1"""
b.nt('혼자 떠 있는 Pod 를 Deployment 로 옮기기',
     'Pod `legacy` 는 누군가 `kubectl run` 처럼 직접 띄운 Pod 라서, 지워지거나 노드가 죽으면 아무도 다시 띄우지 않습니다. '
     '같은 이미지와 같은 환경 변수(`SITE_ID`)를 쓰는 Deployment `legacy` 를 **Pod 2개**로 만들고, 다 뜨면 원래 Pod `legacy` 는 지우세요.',
     '먼저 `kubectl get pod legacy -o yaml` 로 이미지와 환경 변수를 확인하세요. `kubectl create deployment` 에는 이미지와 복제 수 옵션이 있고, 환경 변수는 만든 뒤 `kubectl set env` 로 넣을 수 있습니다.',
     "kubectl get pod legacy -o jsonpath='{.spec.containers[0].image}{\"\\n\"}{.spec.containers[0].env}{\"\\n\"}'\n"
     "site=$(kubectl get pod legacy -o jsonpath='{.spec.containers[0].env[?(@.name==\"SITE_ID\")].value}')\n"
     "kubectl create deployment legacy --image=nginx:1.27-alpine --replicas=2\n"
     "kubectl set env deploy/legacy SITE_ID=$site\n"
     "kubectl rollout status deploy/legacy --timeout=90s\n"
     "kubectl delete pod legacy\n"
     "kubectl get pods -l app=legacy\n\n"
     "# create deployment 는 라벨 app=legacy 를 붙이지만, 셀렉터에 pod-template-hash 가 더해지는 ReplicaSet 은 원래 Pod 를 데려가지 않는다\n"
     "# 그래서 원래 Pod 는 직접 지워야 한다. 지운 뒤에는 Deployment 의 Pod 만 남는다\n"
     "# YAML 로 하려면: kubectl create deployment legacy --image=nginx:1.27-alpine --replicas=2 --dry-run=client -o yaml > /tmp/legacy.yaml 에 env 를 넣고 apply",
     MOVE,
     [chk('Deployment legacy 가 같은 이미지·환경 변수로 Pod 2개를 띄웠다',
          '[ "$(kubectl get deploy legacy ' + N + ' -o jsonpath=\'{.spec.template.spec.containers[0].image} {.status.readyReplicas}\' 2>/dev/null)" = "nginx:1.27-alpine 2" ] && '
          '[ "$(kubectl get deploy legacy ' + N + ' -o jsonpath=\'{.spec.template.spec.containers[0].env[?(@.name=="SITE_ID")].value}\' 2>/dev/null)" = "$(cat ' + LAB + '/site)" ]'),
      chk('원래 Pod 는 지워졌고 주인 없는 Pod 가 없다',
          '! kubectl get pod legacy ' + N + ' >/dev/null 2>&1 && '
          '[ "$(kubectl get pods ' + N + ' -o jsonpath=\'{range .items[*]}{.metadata.name}:{.metadata.ownerReferences[0].kind}{"\\n"}{end}\' 2>/dev/null | grep -v ":ReplicaSet$" | grep -c .)" = 0 ]')])

# ---------- 3. 새 Pod 에도 붙는 라벨 ----------
TPL = CLEAN + "\n" + deploy('web', 3)
b.nt('Deployment 가 만드는 Pod 에 라벨 붙이기',
     '비용 집계 도구가 라벨 `team=storefront` 가 붙은 Pod 만 셉니다. Deployment `web` 의 Pod 셋 모두에 이 라벨이 있어야 하고, **앞으로 새로 생기는 Pod 에도** 붙어 있어야 합니다.\n\n'
     '`kubectl label deploy web team=storefront` 를 실행해 보고 Pod 의 라벨(`kubectl get pods --show-labels`)이 바뀌었는지 먼저 확인해 보세요.',
     'Deployment 오브젝트 자신의 라벨과, Pod 를 만들 때 쓰는 틀(`spec.template.metadata.labels`)의 라벨은 다른 곳입니다. 틀을 고치는 데는 `kubectl edit` 이나 `kubectl patch` 를 씁니다.',
     "kubectl label deploy web team=storefront     # Deployment 자신에게만 붙는다\n"
     "kubectl get pods --show-labels               # Pod 에는 없다\n"
     "kubectl patch deploy web -p '{\"spec\":{\"template\":{\"metadata\":{\"labels\":{\"team\":\"storefront\"}}}}}'\n"
     "kubectl rollout status deploy/web --timeout=90s\n"
     "kubectl get pods -l team=storefront\n\n"
     "# 틀(template)을 바꾸면 Deployment 는 새 Pod 를 만들어 하나씩 바꾼다(롤링 업데이트)\n"
     "# kubectl label pods -l app=web team=storefront 는 지금 Pod 에만 붙고, 다시 만들어지는 Pod 에는 없다\n"
     "# 셀렉터(spec.selector)는 바꿀 수 없다. 라벨을 더하는 것은 셀렉터와 상관없다",
     TPL,
     [chk('Pod 템플릿에 라벨이 들어 있다',
          '[ "$(kubectl get deploy web ' + N + ' -o jsonpath=\'{.spec.template.metadata.labels.team}\' 2>/dev/null)" = storefront ]'),
      chk('지금 web Pod 셋 모두에 라벨이 있다',
          'ok=1; for i in 1 2 3 4 5 6 7 8; do '
          'l=$(kubectl get pods ' + N + ' -l app=web -o jsonpath=\'{range .items[*]}{.metadata.deletionTimestamp}|{.metadata.labels.team}|{.status.containerStatuses[0].ready}{"\\n"}{end}\' 2>/dev/null | grep "^|"); '
          '[ "$(echo "$l" | grep -c .)" = 3 ] && [ "$(echo "$l" | grep -c "^|storefront|true$")" = 3 ] && { ok=0; break; }; sleep 1; done; [ $ok = 0 ]')])

# ---------- 4. Pod 마다 확인하기 ----------
ODD = CLEAN + "\n" + deploy('cache', 4, image='busybox:1.36', extra='\n        command: [sleep, "7200"]') + """
v=$(( $(od -An -N1 -tu1 /dev/urandom) % 50 + 10 ))
odd=$(kubectl get pods """ + N + """ -l app=cache -o jsonpath='{range .items[*]}{.metadata.name}{"\\n"}{end}' | shuf -n 1)
echo "$odd" > """ + LAB + """/odd
for p in $(kubectl get pods """ + N + """ -l app=cache -o jsonpath='{.items[*].metadata.name}'); do
  if [ "$p" = "$odd" ]; then x="2.$((v - 1)).0-hotfix"; else x="2.$v.0"; fi
  kubectl exec $p """ + N + """ -- sh -c "mkdir -p /srv/app && echo $x > /srv/app/version"
done"""
b.nt('Pod 마다 들어가 보고 다른 하나 찾기',
     'Deployment `cache` 의 Pod 넷은 같은 틀로 만들어졌지만, 누군가 Pod 하나에 들어가 `/srv/app/version` 파일을 손으로 고쳤다는 제보가 있습니다. '
     'Pod 넷의 그 파일을 모두 확인해 **내용이 다른 Pod 하나**의 이름을 `/tmp/odd.txt` 에 쓰세요.',
     'Pod 이름 목록은 `kubectl get pods -l app=cache -o name` 으로 받을 수 있습니다. 셸의 `for` 로 Pod 마다 `kubectl exec Pod -- cat 파일` 을 돌려 이름과 내용을 함께 찍어 보세요.',
     "for p in $(kubectl get pods -l app=cache -o name); do echo \"$p $(kubectl exec $p -- cat /srv/app/version)\"; done | tee /tmp/versions.txt\n"
     "# 내용별로 세어 한 번만 나온 줄을 고른다\n"
     "awk '{n[$2]++; p[$2]=$1} END {for (v in n) if (n[v] == 1) print p[v]}' /tmp/versions.txt | sed 's|^pod/||' > /tmp/odd.txt\n"
     "cat /tmp/odd.txt\n\n"
     "# -o name 은 pod/이름 꼴이라 exec 에 그대로 줄 수 있다\n"
     "# Pod 안에서 손으로 고친 파일은 그 Pod 를 다시 만들면 사라진다. 고칠 것은 이미지나 ConfigMap 에 넣는다",
     ODD,
     [chk('내용이 다른 Pod 를 찾았다',
          '[ -s ' + LAB + '/odd ] && [ "$(grep . /tmp/odd.txt 2>/dev/null | tr -d "[:blank:]\\r" | sed "s|^pod/||")" = "$(cat ' + LAB + '/odd)" ]')])

# ---------- 5. 사라진 Pod 의 흔적 ----------
GONE = CLEAN + """
for e in $(kubectl get events """ + N + """ -o jsonpath='{range .items[*]}{.metadata.name} {.involvedObject.name}{"\\n"}{end}' 2>/dev/null | awk '$2 ~ /^nightly-/ {print $1}'); do kubectl delete event "$e" """ + N + """ >/dev/null 2>&1; done
gone=nightly-""" + HEX + """
echo "$gone" > """ + LAB + """/gone
for p in api worker $gone; do
cat <<EOF | kubectl apply """ + N + """ -f - >/dev/null
apiVersion: v1
kind: Pod
metadata: {name: $p, labels: {app: $p}}
spec:
  terminationGracePeriodSeconds: 1
  containers:
  - name: main
    image: busybox:1.36
    command: [sleep, "7200"]
    """ + RES + """
EOF
done
kubectl wait --for=condition=ready pod/api pod/worker pod/$gone """ + N + """ --timeout=90s >/dev/null 2>&1
kubectl delete pod $gone """ + N + """ --grace-period=1 --wait=true >/dev/null 2>&1
for i in $(seq 20); do kubectl get events """ + N + """ --field-selector involvedObject.name=$gone -o name 2>/dev/null | grep -q . && break; sleep 1; done"""
b.nt('이미 지워진 Pod 의 이름을 이벤트에서 찾기',
     '방금 전까지 이 네임스페이스에 이름이 `nightly-` 로 시작하는 Pod 가 하나 더 있었는데, 누군가 지웠습니다. 지금 `kubectl get pods` 에는 `api`, `worker` 둘만 보입니다. '
     '보고서에 쓸 수 있게 지워진 Pod 의 **정확한 이름**을 찾아 `/tmp/gone.txt` 에 쓰세요.',
     'Pod 가 사라져도 그 Pod 에 대해 남은 이벤트는 한동안 조회됩니다. `kubectl get events` 의 OBJECT 칸을 보세요.',
     "kubectl get pods\n"
     "kubectl get events --sort-by=.lastTimestamp | grep nightly-\n"
     "kubectl get events -o jsonpath='{range .items[*]}{.involvedObject.name}{\"\\n\"}{end}' | grep '^nightly-' | sort -u > /tmp/gone.txt\n"
     "cat /tmp/gone.txt\n\n"
     "# 이벤트에는 Scheduled·Pulled·Created·Started 와, 지울 때 남는 Killing 이 보인다\n"
     "# 이벤트는 오래 남지 않는다(API 서버 기본 보관 시간 1시간). 오래 남길 기록은 로그 수집 시스템으로 보낸다",
     GONE,
     [chk('지워진 Pod 의 이름이 맞다',
          '[ -s ' + LAB + '/gone ] && [ "$(grep . /tmp/gone.txt 2>/dev/null | tr -d "[:blank:]\\r" | sed "s|^pod/||")" = "$(cat ' + LAB + '/gone)" ]')])

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    4: EX + '''# Pod 마다 이름과 파일 내용을 함께 찍는다
for p in $(kubectl get pods -l app=cache -o name); do echo "$p $(kubectl exec $p -- cat /srv/app/version)"; done

# 셋은 같고 하나만 다르다. 그 Pod 의 이름(pod/ 뒤)을 적는다
echo cache-5d8f7c9b6-x7k2p > /tmp/odd.txt

# -o name 은 pod/이름 꼴이라 exec 에 그대로 줄 수 있다
# Pod 안에서 손으로 고친 파일은 그 Pod 를 다시 만들면 사라진다. 고칠 것은 이미지나 ConfigMap 에 넣는다''',
})

if __name__ == '__main__':
    preview(b)
