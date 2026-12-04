import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 948: k8s 기초(단원 6) 쉬운 실습 — 구조와 선언형 모델을 손으로. 퀴즈 41·78·46(개념·구조·YAML 해부) 뒤, 79 앞에 둔다.
# 근거: 2026-12-04 실습 비중 측정에서 단원 6 이 실습 12%(퀴즈 8세트, 실습 2세트)로 공개 단원 중 가장 낮았다.
#   Jiho(2026-12-04) "실습 세트가 많아져야 하는건 맞음". 한 문제에 명령 하나 정도의 쉬운 형태.
# 비교한 세트: 6·20(기초 명령, get nodes), 342(dry-run·diff·apply 흐름), 483·487·666(ownerReferences·ReplicaSet 입양, 심화),
#   798·823(단원 6 형제: Events, 로그, run, scale, Deployment 삭제), 19·671(explain·api-resources).
# 새 각도: kubelet 버전을 노드에서 읽기, 지운 Pod 가 새 이름으로 돌아오는 것 보기(컨트롤러), 주인 없는 Pod 가려내기(ownerReferences),
#   apply 로 바꾸기(last-applied 로 확인), 손으로 바꾼 상태를 파일 기준으로 되돌리기, strict 검증 오류를 explain 으로 고치기.
# 학습 계정은 자기 네임스페이스에 edit 권한, 노드는 읽기만 된다(docs/specs/spec_k8s_session_permissions.md).
# 이미지는 quest-images.txt 의 nginx:1.27-alpine, busybox:1.36 만 쓴다. 모든 Pod 는 terminationGracePeriodSeconds 1, CPU 요청 5m.

N = '-n "$NS"'
CLEAN = ("rm -f /tmp/*.txt /tmp/*.yaml; "
         "kubectl delete cm marker settings expected " + N + " --ignore-not-found >/dev/null 2>&1; kubectl delete deploy,pod --all " + N + " --ignore-not-found --grace-period=1 --wait=true --timeout=90s >/dev/null 2>&1")
RES = 'resources: {requests: {cpu: 5m, memory: 8Mi}, limits: {cpu: 50m, memory: 32Mi}}'

def deploy_yaml(name, replicas):
    return f"""apiVersion: apps/v1
kind: Deployment
metadata:
  name: {name}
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
        image: nginx:1.27-alpine
        {RES}"""

def wait_deploy(name):
    return "kubectl rollout status deploy/" + name + " " + N + " --timeout=120s >/dev/null 2>&1"

def strip(f):
    return 'sed "s#^pod/##" ' + f + ' | tr -d "[:space:]"'

# 2: web 3개, 다 뜬 뒤 표시용 ConfigMap 을 만든다. 이 뒤에 생긴 Pod 만 '새로 생긴 Pod' 로 본다
WEB3 = ("cat <<'EOF' | kubectl apply " + N + " -f - >/dev/null\n" + deploy_yaml('web', 3) + "\nEOF\n" + wait_deploy('web') + "\n"
        "kubectl create configmap marker " + N + " --from-literal=pods=\"$(kubectl get pods -l app=web " + N + " -o name | tr '\\n' ' ')\" >/dev/null\nsleep 1")
ORIG = "kubectl get cm marker " + N + " -o jsonpath='{.data.pods}' 2>/dev/null"
MARK = "kubectl get cm marker " + N + " -o jsonpath='{.metadata.creationTimestamp}' 2>/dev/null"

# 3: web 2개 + 이름만 비슷한 단독 Pod 하나(이름은 매번 무작위)
ORPHAN = ("cat <<'EOF' | kubectl apply " + N + " -f - >/dev/null\n" + deploy_yaml('web', 2) + "\nEOF\n" + wait_deploy('web') + """
h=$(head -c 5 /dev/urandom | od -An -tx1 | tr -d ' \\n'); t=$(head -c 3 /dev/urandom | od -An -tx1 | tr -d ' \\n' | cut -c1-5)
cat <<EOF | kubectl apply """ + N + """ -f - >/dev/null
apiVersion: v1
kind: Pod
metadata:
  name: web-$h-$t
  labels: {app: web-debug}
spec:
  terminationGracePeriodSeconds: 1
  containers:
  - name: main
    image: nginx:1.27-alpine
    """ + RES + """
EOF
kubectl wait --for=condition=ready pod/web-$h-$t """ + N + """ --timeout=120s >/dev/null 2>&1""")
NOOWNER = ("kubectl get pods " + N + " -o jsonpath='{range .items[*]}{.metadata.name} {.metadata.ownerReferences[0].kind}{\"\\n\"}{end}' 2>/dev/null"
           " | awk 'NF==1 && $1 ~ /^web-/ {print $1}'")

# 4: apply 로 만든 ConfigMap 과 그 파일
SETTINGS = """cat > /tmp/settings.yaml <<'EOF'
apiVersion: v1
kind: ConfigMap
metadata:
  name: settings
data:
  color: blue
  mode: test
EOF
kubectl apply """ + N + """ -f /tmp/settings.yaml >/dev/null"""

# 5: 파일의 replicas(2 또는 3)로 apply 한 뒤 누군가 손으로 5개로 늘렸다. 기대값은 ConfigMap expected 에 둔다
DRIFT = ("r=$(( $(date +%s) % 2 + 2 ))\ncat > /tmp/shop.yaml <<EOF\n" + deploy_yaml('shop', '$r') + "\nEOF\n"
         "kubectl apply " + N + " -f /tmp/shop.yaml >/dev/null\n" + wait_deploy('shop') + "\n"
         "kubectl create configmap expected " + N + " --from-literal=replicas=$r >/dev/null\n"
         "kubectl scale deploy/shop " + N + " --replicas=5 >/dev/null\n" + wait_deploy('shop'))
EXP = "kubectl get cm expected " + N + " -o jsonpath='{.data.replicas}' 2>/dev/null"

# 6: 필드 이름이 틀려 apply 가 거부되는 파일
ONCE = """cat > /tmp/once.yaml <<'EOF'
apiVersion: v1
kind: Pod
metadata:
  name: once
spec:
  terminationGracePeriodSeconds: 1
  restartPolice: Never
  containers:
  - name: main
    image: busybox:1.36
    """ + RES + """
    command: [sh, -c, 'echo report done']
EOF"""

b = SetBuilder(948, 'k8s 구조와 선언형 모델 손으로 보기: 노드, 되살아나는 Pod, 주인 없는 Pod, apply 와 되돌리기, 필드 이름 고치기',
               '개념 퀴즈에서 본 "원하는 상태를 적어 두면 컨트롤러가 맞춘다"를 직접 확인하는 쉬운 실습입니다. 노드에서 kubelet 버전 읽기, Pod 를 지워서 컨트롤러가 다시 만드는 것 보기, 누가 관리하지 않는 Pod 가려내기, 파일을 고쳐 apply 하기, 손으로 바꾼 상태를 파일 기준으로 되돌리기, 틀린 필드 이름을 kubectl explain 으로 찾아 고치기를 해 봅니다.',
               'k8s', 'k8s', 6, 48, '🧭',
               [{"title": "쿠버네티스 구성 요소", "url": "https://kubernetes.io/docs/concepts/overview/components/"}, {"title": "컨트롤러", "url": "https://kubernetes.io/docs/concepts/architecture/controller/"}, {"title": "오브젝트 소유자와 종속", "url": "https://kubernetes.io/docs/concepts/overview/working-with-objects/owners-dependents/"}, {"title": "선언형 오브젝트 관리(apply)", "url": "https://kubernetes.io/docs/tasks/manage-kubernetes-objects/declarative-config/"}], 948)
b.use_case = 'Pod 가 왜 지워도 다시 생기는지, 누가 만든 Pod 인지, 누군가 손으로 바꾼 설정을 파일대로 되돌려야 할 때 써요.'

# 1
b.nt('노드에서 kubelet 버전 읽기',
     '노드마다 kubelet 이 돌면서 Pod 를 실제로 띄웁니다. 이 클러스터 노드의 kubelet 버전(`kubectl get nodes` 의 VERSION 열, 예: `v1.30.1`)을 `/tmp/kubelet.txt` 에 적으세요. 노드가 여러 대면 모두 같은 버전이니 하나만 적으면 됩니다.',
     '`kubectl get nodes` 의 VERSION 열을 보세요. `-o jsonpath` 로 `.status.nodeInfo.kubeletVersion` 만 뽑을 수도 있습니다.',
     "kubectl get nodes\nkubectl get nodes -o jsonpath='{.items[0].status.nodeInfo.kubeletVersion}' > /tmp/kubelet.txt\ncat /tmp/kubelet.txt\n\n# 노드는 클러스터 전체 리소스라 네임스페이스 없이 읽는다. 학습 계정은 노드를 읽을 수만 있다",
     CLEAN,
     [chk('버전을 저장했다', '[ -s /tmp/kubelet.txt ]'),
      chk('노드의 kubelet 버전과 같다',
          'e=$(kubectl get nodes -o jsonpath=\'{.items[0].status.nodeInfo.kubeletVersion}\' 2>/dev/null); [ -n "$e" ] && [ "$(tr -d "[:space:]" < /tmp/kubelet.txt)" = "$e" ]')])

# 2
b.nt('지운 Pod 가 새 이름으로 돌아온다',
     'Deployment `web` 은 Pod 3개를 원합니다. `web` 의 Pod 하나를 지운 뒤, 그 자리를 채우려고 새로 생긴 Pod 의 이름을 `/tmp/newpod.txt` 에 적으세요. 끝나면 다시 3개가 모두 준비돼 있어야 합니다.',
     '`kubectl delete pod 이름` 으로 하나를 지우고 `kubectl get pods -l app=web` 을 다시 보세요. AGE 가 가장 짧은 Pod 가 새로 생긴 Pod 입니다. `--sort-by=.metadata.creationTimestamp` 로 만든 시각 순으로 줄 세울 수 있습니다.',
     "kubectl get pods -l app=web\nkubectl delete pod $(kubectl get pods -l app=web -o name | head -1)\nkubectl get pods -l app=web --sort-by=.metadata.creationTimestamp -o name | tail -1 | cut -d/ -f2 > /tmp/newpod.txt\ncat /tmp/newpod.txt\n\n# Pod 를 지우면 ReplicaSet 컨트롤러가 '원하는 3개 > 실제 2개' 를 알아채고 이름이 다른 새 Pod 를 만든다",
     CLEAN + "\n" + WEB3,
     [chk('이름을 저장했다', '[ -s /tmp/newpod.txt ]'),
      chk('적은 Pod 는 web 의 Pod 이고 Pod 를 지운 뒤에 생겼다',
          'p=$(' + strip('/tmp/newpod.txt') + '); m=$(' + MARK + '); c=$(kubectl get pod "$p" ' + N + ' -o jsonpath=\'{.metadata.creationTimestamp}\' 2>/dev/null); '
          '[ "$(kubectl get pod "$p" ' + N + ' -o jsonpath=\'{.metadata.labels.app}\' 2>/dev/null)" = web ] && [ -n "$m" ] && [ "$c" \\> "$m" ]'),
      chk('원래 있던 web Pod 중 하나가 지워졌다',
          'o=$(' + ORIG + '); [ -n "$o" ] && for x in $o; do kubectl get "$x" ' + N + ' >/dev/null 2>&1 || exit 0; done; exit 1'),
      chk('적은 Pod 는 컨트롤러가 만든 Pod 다',
          '[ "$(kubectl get pod "$(' + strip('/tmp/newpod.txt') + ')" ' + N + ' -o jsonpath=\'{.metadata.ownerReferences[0].kind}\' 2>/dev/null)" = ReplicaSet ]'),
      chk('web 은 다시 3개가 준비됐다',
          'kubectl rollout status deploy/web ' + N + ' --timeout=8s >/dev/null 2>&1; [ "$(kubectl get deploy web ' + N + ' -o jsonpath=\'{.status.readyReplicas}\' 2>/dev/null)" = 3 ]')])

# 3
b.nt('누가 관리하지 않는 Pod 가려내기',
     '`web-` 으로 시작하는 Pod 가 셋 있습니다. 둘은 Deployment `web` 이 만든 Pod 이고, 하나는 누군가 이름만 비슷하게 따로 만든 Pod 라 지우면 다시 생기지 않습니다. 이 따로 만든 Pod 의 이름을 `/tmp/orphan.txt` 에 적으세요. Pod 는 지우지 마세요.',
     '이름으로는 가릴 수 없습니다. Pod 의 `.metadata.ownerReferences` 에 누가 이 Pod 를 관리하는지(ReplicaSet 등)가 적혀 있습니다. `-o custom-columns` 로 이름과 주인 종류를 나란히 보세요.',
     "kubectl get pods -o custom-columns=NAME:.metadata.name,OWNER:.metadata.ownerReferences[0].kind\nkubectl get pods -o custom-columns=NAME:.metadata.name,OWNER:.metadata.ownerReferences[0].kind --no-headers | awk '$2==\"<none>\" {print $1}' > /tmp/orphan.txt\ncat /tmp/orphan.txt\n\n# Deployment 가 만든 Pod 는 주인이 ReplicaSet 이고, 따로 만든 Pod 는 주인이 없다(<none>)",
     CLEAN + "\n" + ORPHAN,
     [chk('이름을 저장했다', '[ -s /tmp/orphan.txt ]'),
      chk('주인이 없는 Pod 의 이름과 같다',
          'a=$(' + strip('/tmp/orphan.txt') + '); w=$(' + NOOWNER + '); [ "$(echo "$w" | grep -c .)" = 1 ] && [ "$a" = "$w" ]')])

# 4
b.nt('파일을 고쳐 apply 로 반영하기',
     'ConfigMap `settings` 는 `/tmp/settings.yaml` 을 `kubectl apply` 해서 만들었습니다. 이 파일에서 `color` 를 `green` 으로 바꾸고, 다시 `kubectl apply` 로 클러스터에 반영하세요. `kubectl edit` 로 클러스터만 바꾸면 파일과 클러스터가 어긋나니, 파일을 고친 뒤 apply 해야 합니다.',
     '`vi /tmp/settings.yaml` 이나 `sed -i` 로 파일을 고치고 `kubectl apply -f /tmp/settings.yaml` 을 실행하세요. 반영됐는지는 `kubectl get cm settings -o yaml` 로 봅니다.',
     "sed -i 's/color: blue/color: green/' /tmp/settings.yaml\nkubectl apply -f /tmp/settings.yaml\nkubectl get cm settings -o yaml\n\n# apply 는 마지막으로 적용한 파일 내용을 last-applied-configuration 어노테이션에 남겨, 다음 apply 때 무엇이 바뀌었는지 비교한다",
     CLEAN + "\n" + SETTINGS,
     [chk('파일의 color 가 green 이다', 'grep -Eq "^ +color: \\"?green\\"?$" /tmp/settings.yaml'),
      chk('클러스터의 color 가 green 이다', '[ "$(kubectl get cm settings ' + N + ' -o jsonpath=\'{.data.color}\' 2>/dev/null)" = green ]'),
      chk('apply 로 반영했다(마지막 apply 기록이 green)',
          'kubectl get cm settings ' + N + ' -o jsonpath=\'{.metadata.annotations.kubectl\\.kubernetes\\.io/last-applied-configuration}\' 2>/dev/null | grep -q \'"color":"green"\'')])

# 5
b.nt('손으로 바꾼 상태를 파일대로 되돌리기',
     'Deployment `shop` 은 `/tmp/shop.yaml` 로 만들었는데, 누군가 `kubectl scale` 로 Pod 수를 손으로 바꿔서 지금 클러스터가 파일과 다릅니다. `kubectl diff -f /tmp/shop.yaml` 로 무엇이 다른지 확인하고, 파일이 기준이 되게 되돌리세요. 파일은 고치지 마세요.',
     '`kubectl diff -f 파일` 은 파일을 적용하면 무엇이 바뀌는지 보여 줍니다(`-` 가 지금 클러스터, `+` 가 파일). 파일을 그대로 다시 `kubectl apply -f` 하면 파일 내용으로 맞춰집니다.',
     "kubectl diff -f /tmp/shop.yaml\nkubectl apply -f /tmp/shop.yaml\nkubectl get deploy shop\n\n# diff 에 replicas 5 → 파일 값이 보인다. 선언형에서는 파일(저장소)이 기준이고, 손으로 한 변경은 다음 apply 때 덮인다",
     CLEAN + "\n" + DRIFT,
     [chk('파일은 고치지 않았다', 'e=$(' + EXP + '); [ -n "$e" ] && grep -Eq "^  replicas: $e$" /tmp/shop.yaml'),
      chk('원하는 Pod 수가 파일과 같다', 'e=$(' + EXP + '); [ -n "$e" ] && [ "$(kubectl get deploy shop ' + N + ' -o jsonpath=\'{.spec.replicas}\' 2>/dev/null)" = "$e" ]'),
      chk('파일의 개수만큼 준비됐다',
          'e=$(' + EXP + '); kubectl rollout status deploy/shop ' + N + ' --timeout=8s >/dev/null 2>&1; [ -n "$e" ] && [ "$(kubectl get deploy shop ' + N + ' -o jsonpath=\'{.status.replicas}\' 2>/dev/null)" = "$e" ]')])

# 6
b.nt('틀린 필드 이름을 explain 으로 찾아 고치기',
     '`kubectl apply -f /tmp/once.yaml` 이 오류로 거부됩니다. 오류 메시지에서 문제가 된 필드를 찾고, `kubectl explain pod.spec` 으로 올바른 필드 이름을 확인해 파일을 고친 뒤 Pod `once` 를 만드세요. 이 Pod 는 한 번 돌고 끝나야 하므로 다시 시작하지 않는 설정(`Never`)은 그대로 살려야 합니다.',
     '오류에 `unknown field` 와 필드 경로가 나옵니다. `kubectl explain pod.spec | grep -i restart` 로 비슷한 이름을 찾아보세요.',
     "kubectl apply -f /tmp/once.yaml\nkubectl explain pod.spec | grep -i restart\nsed -i 's/restartPolice:/restartPolicy:/' /tmp/once.yaml\nkubectl apply -f /tmp/once.yaml\nkubectl get pod once\n\n# kubectl 은 모르는 필드가 있으면 strict decoding error 로 거부한다. 줄을 지우면 만들어지긴 하지만 기본값 Always 가 되어 끝난 뒤 계속 다시 시작한다",
     CLEAN + "\n" + ONCE,
     [chk('Pod once 가 있다', 'kubectl get pod once ' + N + ' >/dev/null 2>&1'),
      chk('파일의 필드 이름을 고쳤다', '! grep -q restartPolice: /tmp/once.yaml && grep -Eq "^  restartPolicy: \"?Never\"?$" /tmp/once.yaml'),
      chk('다시 시작하지 않는다(restartPolicy Never)', '[ "$(kubectl get pod once ' + N + ' -o jsonpath=\'{.spec.restartPolicy}\' 2>/dev/null)" = Never ]')])

b.choice('손으로 늘린 뒤 다시 apply 하면',
         'Deployment 파일에는 `replicas: 2` 가 적혀 있습니다. 누군가 `kubectl scale --replicas=5` 로 5개로 늘렸습니다. 이제 같은 파일로 `kubectl apply -f` 를 하면 Pod 수는 어떻게 될까요?',
         '파일에 replicas 가 적혀 있다는 점이 중요합니다.',
         ['파일대로 2개로 줄어든다', '5개 그대로 남는다', '2와 5를 더해 7개가 된다', '어긋났다며 apply 가 거부된다'], 0,
         '파일에 적힌 필드는 apply 할 때 파일 값으로 맞춰집니다. 그래서 손으로 바꾼 값은 다음 apply 때 덮입니다. HPA 처럼 다른 주체가 개수를 바꾸게 하려면 파일에서 replicas 를 빼 두는 것이 보통입니다.')

b.fill('Pod 의 주인 보기',
       'Pod 이름 옆에 그 Pod 를 관리하는 오브젝트의 종류를 함께 보는 명령입니다. 빈칸에 들어갈 필드를 고르세요.',
       '주인(소유자)을 가리키는 메타데이터 필드입니다.',
       'kubectl get pods -o custom-columns=NAME:.metadata.name,OWNER:.metadata.{0}[0].kind',
       ['ownerReferences', 'managedBy', 'controllerRef', 'parent'], [0],
       '`.metadata.ownerReferences` 에 주인 오브젝트의 종류·이름·uid 가 들어 있습니다. Deployment 가 만든 Pod 의 주인은 ReplicaSet 이고, 그 ReplicaSet 의 주인이 Deployment 입니다. 나머지 이름의 필드는 없습니다.')

b.order('Pod 를 지웠을 때 일어나는 일',
        'Deployment 가 관리하는 Pod 하나를 `kubectl delete pod` 로 지웠습니다. 다시 Pod 가 돌기까지 일어나는 일을 순서대로 놓으세요.',
        '누가 알아채고, 누가 자리를 정하고, 누가 실제로 띄우는지 생각해 보세요.',
        ['스케줄러가 새 Pod 를 놓을 노드를 정한다', 'API 서버가 Pod 삭제를 기록한다', '그 노드의 kubelet 이 컨테이너를 띄운다', 'ReplicaSet 컨트롤러가 개수가 모자란 것을 알아채고 새 Pod 를 만든다'], [1, 3, 0, 2],
        '모든 변경은 API 서버를 거쳐 저장됩니다. 컨트롤러(ReplicaSet)는 원하는 개수와 실제 개수를 계속 비교해 모자라면 새 Pod 오브젝트를 만들고, 스케줄러가 노드를 정한 뒤, 그 노드의 kubelet 이 컨테이너를 실제로 실행합니다.')

if __name__ == '__main__':
    preview(b)
