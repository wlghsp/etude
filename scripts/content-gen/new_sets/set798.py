import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 798: k8s 기초(단원 6)의 첫 손연습 — 클러스터에 처음 들어간 첫 15분. 읽기만 하다가 작은 고침으로 넘어간다.
# 비교한 기존 세트: 6(기초 명령), 20(일상 운영 기본기), 33(쉬운 장애 고치기), 23(트러블슈팅), 19(kubectl 속도), 13(describe·로그), 37(통신), 791·792(고급 장애).
# 겹치는 주제(Pod IP·라벨 조회·이미지 태그 고치기·scale)는 입문 단원이라 허용하되, 각도를 바꿨다:
#  1 -o wide 로 Pod 이름·IP 짝짓기(IP 는 클러스터가 정한 값이라 손으로 만들 수 없음)  2 Events 메시지에만 나오는 이미지 전체 주소 읽기
#  3 같은 Pod 를 고쳐 Ready 로  4 죽은 컨테이너의 마지막 로그(재시작해도 유지되는 Pod 별 번호가 로그에만 있음)  5 exec 로 Pod 안 파일 읽기(실행 때 만든 무작위 값)
#  6 --dry-run 출력을 증거로 남기고 같은 파일을 apply (YAML 이름은 실행마다 무작위. 기대 이름은 학습자가 고칠 수 있는 파일이 아니라 지금 클러스터에 생긴 hello-xxxxxx Deployment 에서 읽는다. 출력에 'created (dry run)' 이 있으면 만들기 전에 실행한 것)
#    남는 허점(받아들임): 입문 과제라서 Deployment 가 만들어진 뒤에 그 이름을 알아내 dry.txt 를 손으로 쓰면 통과한다. 완전히 막을 수 없다.
#  7 scale 로 늘리기  8 Pod 를 지우면 Deployment 가 되살리는 것 확인(지운 Pod 는 kubelet 의 Killing 이벤트로 확인)
#  9 라벨 두 개 AND 조회(이름이 속이는 Pod 들, 기대 답은 setup 이 고정한 batch-1·batch-2·queue 3개를 코드에 적어 두고 비교)
# 4번의 fatal 줄은 로그를 읽고 손으로 쓸 수도 있다(id 는 로그의 시작 줄에도 있다). 정확한 줄을 요구하는 데서 멈춘다.
# 모든 이미지는 quest-images.txt 에 있는 nginx:1.27-alpine, busybox:1.36 만 쓴다. 학습자 셸의 기본 네임스페이스는 $NS 이고 체크는 -n "$NS" 를 붙인다.

N = '-n "$NS"'
CLEAN = ("rm -rf /tmp/*.txt /tmp/*.yaml; "
         "kubectl delete deploy,pod " + N + " -l etude-lab=first --ignore-not-found --grace-period=1 --wait=true --timeout=60s >/dev/null 2>&1")

def deploy(name, image, replicas, extra=''):
    return f"""cat <<'EOF' | kubectl apply {N} -f - >/dev/null
apiVersion: apps/v1
kind: Deployment
metadata:
  name: {name}
  labels: {{etude-lab: first}}
spec:
  replicas: {replicas}
  selector:
    matchLabels: {{app: {name}}}
  template:
    metadata:
      labels: {{app: {name}, etude-lab: first}}
    spec:
      terminationGracePeriodSeconds: 1
      containers:
      - name: main
        image: {image}
        resources: {{requests: {{cpu: 5m, memory: 8Mi}}, limits: {{cpu: 50m, memory: 32Mi}}}}
{extra}EOF"""

WEB = lambda n: deploy('web', 'nginx:1.27-alpine', n) + "\nkubectl rollout status deploy/web " + N + " --timeout=120s >/dev/null 2>&1"
SITE = deploy('site', 'nginx:1.27-alpne', 1) + """
for i in $(seq 1 90); do
  r=$(kubectl get pods """ + N + """ -l app=site -o jsonpath='{.items[0].status.containerStatuses[0].state.waiting.reason}' 2>/dev/null)
  case "$r" in ErrImagePull|ImagePullBackOff) break;; esac
  sleep 1
done"""
WORKER = """cat <<'EOF' | kubectl apply """ + N + """ -f - >/dev/null
apiVersion: v1
kind: Pod
metadata:
  name: worker
  labels: {etude-lab: first}
spec:
  terminationGracePeriodSeconds: 1
  volumes: [{name: state, emptyDir: {}}]
  containers:
  - name: main
    image: busybox:1.36
    resources: {requests: {cpu: 5m, memory: 8Mi}, limits: {cpu: 50m, memory: 32Mi}}
    volumeMounts: [{name: state, mountPath: /state}]
    command:
    - sh
    - -c
    - '[ -s /state/id ] || head -c 6 /dev/urandom | od -An -tx1 | tr -d " \\n" > /state/id; echo "worker start id=$(cat /state/id)"; sleep 8; echo "fatal: cannot open /etc/worker/app.conf id=$(cat /state/id)"; exit 1'
EOF
for i in $(seq 1 90); do
  c=$(kubectl get pod worker """ + N + """ -o jsonpath='{.status.containerStatuses[0].restartCount}' 2>/dev/null)
  [ "${c:-0}" -ge 1 ] && break
  sleep 1
done"""
NOTES = """cat <<'EOF' | kubectl apply """ + N + """ -f - >/dev/null
apiVersion: v1
kind: Pod
metadata:
  name: notes
  labels: {etude-lab: first}
spec:
  terminationGracePeriodSeconds: 1
  containers:
  - name: main
    image: busybox:1.36
    resources: {requests: {cpu: 5m, memory: 8Mi}, limits: {cpu: 50m, memory: 32Mi}}
    command:
    - sh
    - -c
    - 'mkdir -p /data; echo "ticket=$(head -c 8 /dev/urandom | od -An -tx1 | tr -d " \\n")" > /data/ticket.txt; exec sleep 7200'
EOF
kubectl wait --for=condition=ready pod/notes """ + N + """ --timeout=120s >/dev/null 2>&1"""
HELLO = """s=$(head -c 3 /dev/urandom | od -An -tx1 | tr -d ' \\n')
cat > /tmp/hello.yaml <<EOF
apiVersion: apps/v1
kind: Deployment
metadata:
  name: hello-$s
  labels: {etude-lab: first}
spec:
  replicas: 2
  selector:
    matchLabels: {app: hello-$s}
  template:
    metadata:
      labels: {app: hello-$s, etude-lab: first}
    spec:
      terminationGracePeriodSeconds: 1
      containers:
      - name: main
        image: nginx:1.27-alpine
        resources: {requests: {cpu: 5m, memory: 8Mi}, limits: {cpu: 50m, memory: 32Mi}}
EOF"""
PODS = """mk() { printf 'apiVersion: v1\\nkind: Pod\\nmetadata:\\n  name: %s\\n  labels: {etude-lab: first, env: %s, team: %s}\\nspec:\\n  terminationGracePeriodSeconds: 1\\n  containers:\\n  - {name: main, image: "busybox:1.36", command: ["sleep","7200"], resources: {requests: {cpu: 5m, memory: 8Mi}, limits: {cpu: 50m, memory: 32Mi}}}\\n---\\n' "$1" "$2" "$3"; }
{ mk prod-api dev beta; mk beta-web prod alpha; mk batch-1 prod beta; mk queue prod beta; mk cache dev alpha; mk report prod alpha; mk beta-prod dev beta; mk batch-2 prod beta; } | kubectl apply """ + N + """ -f - >/dev/null"""

WEBPODS = "kubectl get pods " + N + " -l app=web -o jsonpath='{range .items[*]}{.metadata.name} {.status.podIP}{\"\\n\"}{end}' 2>/dev/null"
SELECT = "kubectl get pods " + N + " -l env=prod,team=beta -o jsonpath='{range .items[*]}{.metadata.name}{\"\\n\"}{end}' 2>/dev/null | sort"

b = SetBuilder(798, 'k8s 첫 15분: 둘러보기, Events 로 원인 읽기, 죽은 컨테이너 로그, Pod 안 파일 읽기, YAML 적용, 라벨로 찾기',
               '클러스터에 처음 들어가서 하는 일을 순서대로 해 봅니다. 먼저 읽기만 하는 명령으로 Pod 의 IP·상태를 보고, 안 뜨는 Pod 는 Events 에서 이유를 읽어 고치고, 죽는 컨테이너는 직전 로그를 보고, Pod 안에 들어가 파일을 읽고, YAML 을 미리 확인한 뒤 적용하고, Pod 를 지워도 Deployment 가 되살리는 것을 눈으로 확인하고, 라벨로 원하는 Pod 만 찾습니다. 한 문제에 새로운 것은 하나씩입니다.',
               'k8s', 'k8s', 6, 90, '🧭',
               [{"title": "kubectl 치트 시트", "url": "https://kubernetes.io/docs/reference/kubectl/quick-reference/"}, {"title": "Pod 디버깅", "url": "https://kubernetes.io/docs/tasks/debug/debug-application/debug-pods/"}, {"title": "라벨과 셀렉터", "url": "https://kubernetes.io/docs/concepts/overview/working-with-objects/labels/"}], 798)

# 1
b.nt('Pod 마다 IP 가 무엇인지 표로 보기',
     '이 네임스페이스에는 `web` 이라는 Deployment 가 Pod 2개를 띄우고 있습니다. 먼저 Pod 목록을 보고, **`web` Pod 마다 이름과 IP** 를 한 줄에 `이름 IP` 형태로 `/tmp/web_pods.txt` 에 저장하세요. (예: `web-abc-xyz 10.42.0.5`)\n\n기본 목록에는 IP 가 나오지 않습니다. 목록을 더 자세히 보여 주는 출력 형식을 찾아보세요. 열을 골라 내기 어려우면 표 전체를 저장해도 됩니다(그 안에 이름과 IP 가 같은 줄에 있으면 됩니다).',
     '`kubectl get pods` 에 출력 형식 옵션(`-o`)을 주면 열이 늘어납니다. 그중 IP 가 나오는 형식을 찾고, 출력을 `> /tmp/web_pods.txt` 로 파일에 저장하세요(표 전체를 저장해도 됩니다).',
     "kubectl get pods\nkubectl get pods -o wide\nkubectl get pods -o wide > /tmp/web_pods.txt\ncat /tmp/web_pods.txt\n\n# 표 전체를 저장해도 된다. -o wide 는 IP·노드 열을 더해 준다. Pod 이름은 Deployment 이름 + 해시 + 임의 문자라 직접 지어낼 수 없고, IP 는 클러스터가 정해 준다",
     CLEAN + "\n" + WEB(2),
     [chk('Pod 이름과 IP 가 저장돼 있다', '[ -s /tmp/web_pods.txt ]'),
      chk('모든 web Pod 의 이름과 IP 가 같은 줄에 있다',
          'n=0; for p in $(kubectl get pods ' + N + ' -l app=web -o jsonpath=\'{.items[*].metadata.name}\' 2>/dev/null); do ip=$(kubectl get pod "$p" ' + N + ' -o jsonpath=\'{.status.podIP}\'); grep -Eq "^$p[[:space:]]+(.*[[:space:]])?$ip([[:space:]]|$)" /tmp/web_pods.txt || exit 1; n=$((n+1)); done; [ "$n" -eq 2 ]')])

# 2
b.nt('이미지를 받지 못하는 Pod: Events 에서 이유 읽기',
     '`site` 라는 Deployment 의 Pod 가 `Running` 이 되지 못하고 STATUS 에 `ErrImagePull` 또는 `ImagePullBackOff` 라고 나옵니다. 이럴 때는 Pod 를 자세히 보여 주는 명령의 맨 아래 **Events** 에 이유가 적혀 있습니다.\n\nEvents 의 경고 메시지에서 **이미지를 내려받는 프로그램(컨테이너 런타임)이 "받지 못했다"고 적은 이미지 주소 전체**를 찾아 `/tmp/pulled.txt` 에 저장하세요. YAML 에 줄여 적은 것이 아니라 메시지에 나온 그대로 적습니다. (주소만)',
     '`kubectl get pods` 로 Pod 이름을 알아낸 뒤, 그 Pod 의 자세한 정보를 보는 명령을 쓰세요(`kubectl describe`). 맨 아래 Events 표의 Warning 줄을 읽고, 찾은 주소는 `echo 주소 > /tmp/pulled.txt` 로 저장합니다.',
     "kubectl get pods\nkubectl describe pods -l app=site\necho docker.io/library/nginx:1.27-alpne > /tmp/pulled.txt\n\n# Events 의 'failed to pull and unpack image \"docker.io/library/nginx:1.27-alpne\" ... not found' — 태그(1.27-alpne)가 레지스트리에 없다는 뜻이다. YAML 에는 nginx:1.27-alpne 로만 적혀 있고, docker.io/library/ 는 런타임이 붙여 준 것이다",
     CLEAN + "\n" + SITE,
     [chk('주소를 저장했다', '[ -s /tmp/pulled.txt ]'),
      chk('Events 에 나온 이미지 주소와 같다',
          'a=$(tr -d "[:space:]" < /tmp/pulled.txt); case "$a" in docker.io/*) true;; *) false;; esac && kubectl get events ' + N + ' --field-selector reason=Failed -o jsonpath=\'{range .items[*]}{.message}{"\\n"}{end}\' 2>/dev/null | grep -F "\\"$a\\"" | grep -q "not found"')])

# 3
b.nt('이미지 태그를 고쳐 Pod 를 띄우기',
     '앞 문제의 이유는 태그 오타(`1.27-alpne`)였습니다. 올바른 태그는 `1.27-alpine` 입니다. Deployment `site` 가 정상적으로 Pod 1개를 띄우도록 **고치세요.** 이미지 이름(`nginx`)은 그대로 두고 태그만 바꿉니다.\n\n고친 뒤에는 새 Pod 가 `Running` 이 될 때까지 기다려 확인하세요.',
     'Deployment 의 컨테이너 이미지를 바꾸는 방법은 여러 가지입니다(전용 명령, 직접 편집, 파일 수정 후 적용). 바꾸면 새 Pod 가 만들어집니다. 진행 상황을 기다려 주는 명령은 `kubectl rollout -h` 로 찾아볼 수 있습니다.',
     "kubectl set image deployment/site main=nginx:1.27-alpine\nkubectl rollout status deployment/site\nkubectl get pods\n\n# 컨테이너 이름(main)=새 이미지 형태다. 이미지가 바뀌면 Deployment 가 새 Pod 를 띄우고, 새 Pod 가 준비된 뒤 오타가 있던 Pod 를 치운다",
     CLEAN + "\n" + SITE,
     [chk('Deployment 의 이미지 태그가 올바르다', 'i=$(kubectl get deploy site ' + N + ' -o jsonpath=\'{.spec.template.spec.containers[0].image}\' 2>/dev/null); case "$i" in nginx:1.27-alpine|docker.io/library/nginx:1.27-alpine) true;; *) false;; esac'),
      chk('Pod 가 준비됐다', '[ "$(kubectl get deploy site ' + N + ' -o jsonpath=\'{.status.readyReplicas}\' 2>/dev/null)" = 1 ] && [ "$(kubectl get deploy site ' + N + ' -o jsonpath=\'{.spec.replicas}\')" = 1 ]'),
      chk('이미지를 못 받는 Pod 가 남지 않았다', '! kubectl get pods ' + N + ' -l app=site -o jsonpath=\'{range .items[*]}{.status.containerStatuses[0].state.waiting.reason}{"\\n"}{end}\' 2>/dev/null | grep -Eq "ErrImagePull|ImagePullBackOff"')])

# 4
b.nt('계속 죽는 컨테이너의 마지막 로그 읽기',
     'Pod `worker` 는 시작하고 몇 초 뒤 죽기를 반복합니다(`kubectl get pods` 에서 RESTARTS 가 늘어납니다). 컨테이너는 죽기 직전에 `fatal:` 로 시작하는 줄을 남깁니다. 이 줄은 죽은 뒤에도 남아 있는 로그에 있고, 지금 막 다시 시작한 컨테이너의 로그에는 아직 없을 수도 있습니다.\n\n`fatal:` 로 시작하는 **그 줄**을 `/tmp/fatal.txt` 에 저장하세요.',
     '`kubectl logs` 는 지금 실행 중인 컨테이너의 로그를 보여 줍니다. 재시작되기 전, 직전 실행의 로그를 보는 옵션이 있습니다(`kubectl logs --help` 참고). 긴 로그에서 원하는 줄만 고를 때는 `grep` 을 이어 붙여요. 예: `... | grep \'^fatal:\'` 은 fatal: 로 시작하는 줄만 보여 줍니다.',
     "kubectl get pods\nkubectl logs worker --previous\nkubectl logs worker --previous | grep '^fatal:' > /tmp/fatal.txt\ncat /tmp/fatal.txt\n\n# 로그에는 Pod 별 id 가 함께 찍혀 있다(재시작해도 같다). --previous 가 없으면 방금 시작한 실행의 로그만 나와 fatal 줄이 비어 있을 수 있다. 컨테이너가 죽은 뒤 다음 시작을 기다리는 동안에는 일반 logs 도 직전 실행을 보여 준다",
     CLEAN + "\n" + WORKER,
     [chk('줄을 저장했다', '[ -s /tmp/fatal.txt ]'),
      chk('이 Pod 의 로그에 있는 fatal 줄이다',
          'id=$( (kubectl logs worker ' + N + ' --previous 2>/dev/null; kubectl logs worker ' + N + ' 2>/dev/null) | sed -n \'s/^worker start id=//p\' | head -1); [ -n "$id" ] && grep -Fxq "fatal: cannot open /etc/worker/app.conf id=$id" /tmp/fatal.txt')])

# 5
b.nt('Pod 안에 들어가 파일 읽기',
     'Pod `notes` 안의 `/data/ticket.txt` 에 `ticket=` 으로 시작하는 한 줄이 적혀 있습니다. 이 파일은 Pod 가 시작할 때 만들어졌고, 값은 Pod 밖에서는 알 수 없습니다.\n\nPod 안에서 파일을 읽어 `ticket=` 뒤의 **값만** `/tmp/ticket.txt` 에 저장하세요.',
     '`kubectl exec Pod이름 -- 실행할 명령` 형태로, 실행하고 싶은 명령 앞에 `--` 를 둡니다. 파일 내용을 보는 가장 단순한 명령을 쓰세요. 줄 앞의 `ticket=` 을 지울 때는 `sed \'s/^ticket=//\'` 를 이어 붙이면 됩니다(앞의 ticket= 을 빈 글자로 바꿔요). 눈으로 보고 값만 `echo 값 > /tmp/ticket.txt` 로 적어도 됩니다.',
     "kubectl exec notes -- cat /data/ticket.txt\nkubectl exec notes -- cat /data/ticket.txt | sed 's/^ticket=//' > /tmp/ticket.txt\ncat /tmp/ticket.txt\n\n# exec 는 컨테이너 안에서 명령을 한 번 실행하고 결과를 돌려준다. -- 뒤는 kubectl 옵션이 아니라 컨테이너 안에서 실행할 명령이다",
     CLEAN + "\n" + NOTES,
     [chk('값을 저장했다', '[ -s /tmp/ticket.txt ]'),
      chk('Pod 안 파일의 값과 같다', 'v=$(kubectl exec notes ' + N + ' -- cat /data/ticket.txt 2>/dev/null | sed \'s/^ticket=//\' | tr -d "[:space:]"); [ -n "$v" ] && [ "$(tr -d "[:space:]" < /tmp/ticket.txt)" = "$v" ]')])

# 6
HELLO_NAME = ("kubectl get deploy " + N + " -o name 2>/dev/null | sed 's#^deployment.apps/##' | grep -E '^hello-[0-9a-f]{6}$'")
b.nt('YAML 은 미리 확인하고 적용하기',
     '`/tmp/hello.yaml` 은 Deployment 하나를 만드는 파일입니다. 파일을 적용하기 전에 **실제로 만들지 않고 어떻게 될지만** 보여 주는 실행을 먼저 하고, 그 출력을 `/tmp/dry.txt` 에 저장하세요. 그다음 같은 파일을 **실제로 적용**해 Pod 2개가 준비되게 하세요.\n\n(미리 보기만 했을 때는 클러스터에 아무것도 생기지 않습니다.)',
     '`kubectl apply -f 파일` 에 "실행 흉내만 내라"는 옵션(`--dry-run`)을 붙일 수 있고, 값으로 `client` 를 줍니다. 출력은 `> /tmp/dry.txt` 로 파일에 저장합니다. 적용한 뒤 기다릴 때는 `kubectl rollout status -f /tmp/hello.yaml` 처럼 파일을 그대로 줘도 됩니다.',
     "cat /tmp/hello.yaml\nkubectl apply -f /tmp/hello.yaml --dry-run=client > /tmp/dry.txt\ncat /tmp/dry.txt\nkubectl get deploy\nkubectl apply -f /tmp/hello.yaml\nkubectl rollout status -f /tmp/hello.yaml\n\n# 미리 보기 출력 끝에 (dry run) 이 붙는다. 이때는 get deploy 에 아무것도 없다. 실제로 적용해야 만들어진다",
     CLEAN + "\n" + HELLO,
     [chk('미리 보기 출력을 저장했다', '[ -s /tmp/dry.txt ]'),
      chk('만들기 전에 실행한 미리 보기 출력이다', 'n=$(' + HELLO_NAME + '); [ "$(echo "$n" | grep -c .)" = 1 ] && grep -Eqx "deployment.apps/$n created \\((server )?dry run\\)" /tmp/dry.txt'),
      chk('실제로 만들어져 Pod 2개가 준비됐다', 'n=$(' + HELLO_NAME + '); [ "$(echo "$n" | grep -c .)" = 1 ] && [ "$(kubectl get deploy "$n" ' + N + ' -o jsonpath=\'{.status.readyReplicas}\' 2>/dev/null)" = 2 ]')])

# 7
b.nt('Pod 를 3개로 늘리기',
     'Deployment `web` 은 지금 Pod 2개입니다. 트래픽이 늘어서 **Pod 를 3개**로 늘려야 합니다. 늘린 뒤 새 Pod 가 준비될 때까지 기다리고, **Pod 3개의 이름**을 한 줄에 하나씩 `/tmp/three.txt` 에 저장하세요.',
     'Pod 개수는 Deployment 에 원하는 복제본 수를 알려 주면 바뀝니다. 어떤 명령이 있는지 `kubectl -h` 에서 찾아보세요. 기다리는 명령은 `kubectl rollout -h` 에 있습니다. 이름만 뽑을 때는 `kubectl get pods -l app=web -o name` 을 쓰면 `pod/이름` 꼴로 나오는데, 그대로 저장해도 됩니다.',
     "kubectl scale deployment/web --replicas=3\nkubectl rollout status deployment/web\nkubectl get pods -l app=web -o name > /tmp/three.txt\ncat /tmp/three.txt\n\n# 원하는 개수를 3 으로 바꾸면 Deployment 가 부족한 Pod 를 새로 만든다. 기존 2개는 그대로 있다",
     CLEAN + "\n" + WEB(2),
     [chk('Deployment 의 원하는 Pod 수가 3이고 모두 준비됐다', '[ "$(kubectl get deploy web ' + N + ' -o jsonpath=\'{.spec.replicas}\' 2>/dev/null)" = 3 ] && [ "$(kubectl get deploy web ' + N + ' -o jsonpath=\'{.status.readyReplicas}\' 2>/dev/null)" = 3 ]'),
      chk('Pod 3개의 이름을 저장했다', '[ "$(sed \'/^[[:space:]]*$/d; s#^pod/##\' /tmp/three.txt 2>/dev/null | tr -d "[:blank:]" | sort)" = "$(kubectl get pods ' + N + ' -l app=web -o jsonpath=\'{range .items[*]}{.metadata.name}{"\\n"}{end}\' 2>/dev/null | sort)" ]')])

# 8
b.nt('Pod 를 지워도 Deployment 가 다시 만든다',
     'Deployment `web` 은 Pod 3개로 운영 중입니다. 그중 **Pod 하나를 직접 지우세요.** 지우기 전에 그 Pod 의 이름을 `/tmp/deleted.txt` 에 저장합니다. 지운 뒤에는 Deployment 가 빈자리를 채워 새 Pod 를 만드는 것을 목록으로 보고, 새 Pod 가 준비될 때까지 기다린 뒤 끝내세요. (Pod 3개가 모두 준비된 상태여야 합니다)',
     'Pod 지우기는 Pod 이름을 지정해 `delete` 합니다. 새 Pod 가 생기는 모습은 목록을 다시 조회해 보세요. 목록에서 이름 하나를 골라 `echo 이름 > /tmp/deleted.txt` 로 적은 뒤 지우면 됩니다(`... -o name | head -1` 은 첫 줄 하나만 꺼내요). 다 뜰 때까지 기다리는 건 3번에서 쓴 `kubectl rollout status` 로 합니다.',
     "kubectl get pods\np=$(kubectl get pods -l app=web -o name | head -1)\necho \"${p#pod/}\" > /tmp/deleted.txt\nkubectl delete $p\nsleep 3\nkubectl rollout status deployment/web\nkubectl get pods\n\n# 지운 Pod 이름은 목록에서 사라지고 새 이름의 Pod 가 생긴다. Deployment 는 '원하는 개수'를 지키려고 부족하면 새로 만든다",
     CLEAN + "\n" + WEB(3),
     [chk('지운 Pod 의 이름을 저장했다', '[ -s /tmp/deleted.txt ]'),
      chk('그 Pod 는 실제로 지워졌다',
          'p=$(tr -d "[:space:]" < /tmp/deleted.txt); case "$p" in web-*) true;; *) false;; esac && ! kubectl get pod "$p" ' + N + ' >/dev/null 2>&1 && kubectl get events ' + N + ' --field-selector involvedObject.name="$p",reason=Killing -o name 2>/dev/null | grep -q .'),
      chk('Pod 3개가 모두 준비됐다', '[ "$(kubectl get deploy web ' + N + ' -o jsonpath=\'{.status.readyReplicas}\' 2>/dev/null)" = 3 ] && [ "$(kubectl get pods ' + N + ' -l app=web --no-headers 2>/dev/null | grep -c Running)" = 3 ]')])

# 9-label
b.nt('라벨 두 개로 Pod 골라내기',
     '이 네임스페이스에는 Pod 가 여러 개 있습니다. 이름은 아무 의미가 없을 수 있으니 **라벨**로 찾아야 합니다. 라벨 `env` 의 값이 `prod` **이고** 동시에 `team` 의 값이 `beta` 인 Pod 의 이름을 한 줄에 하나씩 `/tmp/found.txt` 에 저장하세요.\n\n먼저 Pod 에 어떤 라벨이 붙어 있는지 목록에서 볼 수 있는지 찾아보세요.',
     '목록에 라벨 열을 더하는 옵션은 `kubectl get -h` 에서 찾을 수 있습니다. 조건으로 고를 때는 `-l` 에 `키=값` 을 쓰고, 두 조건을 모두 만족하게 하려면 쉼표로 잇습니다.',
     "kubectl get pods --show-labels\nkubectl get pods -l env=prod,team=beta\nkubectl get pods -l env=prod,team=beta -o name > /tmp/found.txt\ncat /tmp/found.txt\n\n# 쉼표는 AND 다. -l env=prod 만 쓰면 team 이 alpha 인 Pod 도 섞인다. 이름에 prod·beta 가 들어 있어도 라벨은 다를 수 있다",
     CLEAN + "\n" + PODS,
     [chk('목록을 저장했다', '[ -s /tmp/found.txt ]'),
      chk('조건에 맞는 Pod 만 정확히 담겼다',
          '[ "$(sed \'/^[[:space:]]*$/d; s#^pod/##\' /tmp/found.txt | tr -d "[:blank:]" | sort | tr "\\n" " ")" = "batch-1 batch-2 queue " ]'),
      chk('Pod 의 라벨은 그대로다', '[ "$(' + SELECT + ' | tr "\\n" " ")" = "batch-1 batch-2 queue " ]')])

# 9
b.choice('STATUS 가 ImagePullBackOff 인 Pod 에 logs 를 쓰면',
         'Pod 의 STATUS 가 `ImagePullBackOff` 입니다. 이 Pod 에 `kubectl logs` 를 실행하면 어떻게 될까요?',
         '컨테이너가 한 번이라도 시작했어야 남는 것이 무엇인지 생각해 보세요.',
         ['아직 시작된 적이 없어 로그가 없고, 이유는 Events 에 있다', '이미지를 받으려던 시도와 실패 기록이 로그에 시간순으로 남는다', '바로 앞 버전 이미지로 돌던 컨테이너의 마지막 로그가 나온다', '이미지가 없다는 오류가 로그 첫 줄에 남고 나머지는 모두 비어 있다'], 0,
         '`logs` 는 컨테이너가 쓴 표준 출력을 보여 줍니다. 이미지를 받지 못하면 컨테이너가 시작조차 못 해서 보여 줄 로그가 없고, "waiting to start" 같은 오류가 나옵니다. 이미지 오류의 이유는 Pod 의 Events(`describe`)에 있습니다. 반대로 컨테이너가 시작된 뒤 죽는 경우에는 `logs --previous` 로 직전 실행의 로그를 봅니다.')

# 10
b.fill('적용하기 전에 흉내만 내기', '`kubectl apply` 를 **서버에 보내지도 않고, kubectl 이 자기 쪽에서만 확인하게** 하는 값을 고르세요.', '이 세트 6번에서 쓴 옵션의 값입니다.',
       'kubectl apply -f hello.yaml --dry-run={0}', ['client', 'preview', 'plan', 'dryrun'], [0],
       '`--dry-run=client` 는 kubectl 이 파일을 읽고 결과만 출력하며 서버에는 보내지 않습니다. 출력 끝에 `(dry run)` 이 붙습니다. 값으로는 `none`(실제 실행), `client`, `server`(서버가 검사하되 저장은 안 함)를 쓰며, 그 밖의 값은 `Invalid dry-run value ... Must be "none", "server", or "client"` 오류가 납니다. `preview`·`plan`·`dryrun` 이 그런 값입니다.')

# 11
b.order('안 뜨는 Pod 를 다루는 순서',
        '새 버전을 배포했는데 Pod 가 `Running` 이 되지 않습니다. 다음 다섯 단계를 놓으세요. 어떤 Pod 가 안 되는지 보기 전에는 아무것도 하지 않고, 이유를 읽기 전에는 고치지 않으며, 고친 뒤에는 새 Pod 가 뜰 때까지 지켜본 다음 마지막으로 팀에 알립니다.',
        '증상을 보는 일, 이유를 읽는 일, 고치는 일, 지켜보는 일, 알리는 일이 각각 언제 의미가 있는지 생각해 보세요.',
        ['고친 뒤 rollout status 로 새 Pod 가 준비될 때까지 지켜본다', 'describe 로 Events 의 Warning 을 읽어 이유를 찾는다', 'get pods 로 STATUS 와 RESTARTS 를 봐서 어느 Pod 가 안 되는지 확인한다', '이유에 맞게 이미지 태그나 설정을 고쳐 적용한다', '정상으로 돌아왔다고 팀 채널에 알린다'], [2, 1, 3, 0, 4],
        '목록으로 어느 Pod 가 어떤 상태인지 먼저 확인하고(`get pods`), 그 Pod 의 Events 에서 이유를 읽은 다음(`describe`), 이유에 맞게 고쳐 적용합니다. 고친 뒤에는 `rollout status` 로 새 Pod 가 준비될 때까지 확인하고, 정상이 확인된 뒤에 알립니다. 이유를 모른 채 고치면 같은 문제를 반복하기 쉽습니다.')

if __name__ == '__main__':
    preview(b)
