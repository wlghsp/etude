import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 823: k8s 기초(단원 6) 쉬운 손연습 — kubectl 첫걸음. 한 문제에 명령 하나.
# 비교한 기존 세트: 6(기초 명령), 20, 33(이미지 오타·scale), 230(get pods 로 이미지 오류), 287·288(kubectl 한 줄씩), 339(logs --previous),
#   695(run 설정), 798(첫 15분: -o wide, Events, 죽은 컨테이너 로그, exec, dry-run, scale, Pod 삭제, 라벨), 821~825(같은 라운드 형제).
# 새 각도(798 과 겹치는 scale 은 사용자가 요청한 기본 명령이라 쉬운 형태로만 한 번 넣었다):
#  1 STATUS 가 Running 이 아닌 Pod 하나를 목록에서 찾기(이름은 매번 무작위, 고장 원인은 이미지가 아니라 시작 직후 종료)
#  2 Pod 의 이미지를 jsonpath/describe 로 읽기(이미지는 실행마다 무작위로 섞임)
#  3 Pod 이름 모른 채 deploy/이름 으로 로그 읽기(코드는 시작 때 무작위로 찍힘)
#  4 kubectl run 으로 이미지에서 Pod 하나 띄우기  5 scale 로 3개  6 Deployment 를 지우면 Pod 도 사라지고 다른 Deployment 는 남는다
# 이미지는 quest-images.txt 의 nginx:1.27-alpine, busybox:1.36, busybox:1.35, busybox:1.37, alpine:3.19, alpine:3.20 만 쓴다.
# 허점(받아들임): 2번은 5가지 중 하나라 손으로 추측해도 확률 1/5 이다. 입문 과제라 더 막지 않는다.

N = '-n "$NS"'
CLEAN = ("rm -f /tmp/*.txt; "
         "kubectl delete deploy,pod --all " + N + " --ignore-not-found --grace-period=1 --wait=true --timeout=90s >/dev/null 2>&1")
RES = 'resources: {requests: {cpu: 5m, memory: 8Mi}, limits: {cpu: 50m, memory: 32Mi}}'

def deploy(name, image, replicas, cmd=''):
    c = ("        command: [sh, -c, '" + cmd + "']\n") if cmd else ''
    return f"""cat <<'EOF' | kubectl apply {N} -f - >/dev/null
apiVersion: apps/v1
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
        image: {image}
        {RES}
{c}EOF"""

def wait_deploy(name):
    return "kubectl rollout status deploy/" + name + " " + N + " --timeout=120s >/dev/null 2>&1"

# 1: web·api Deployment 와 시작하자마자 죽는 Pod 하나
BROKEN = (deploy('web', 'nginx:1.27-alpine', 1) + "\n" + deploy('api', 'nginx:1.27-alpine', 1) + "\n" + wait_deploy('web') + "\n" + wait_deploy('api') + """
s=$(head -c 3 /dev/urandom | od -An -tx1 | tr -d ' \\n')
cat <<EOF | kubectl apply """ + N + """ -f - >/dev/null
apiVersion: v1
kind: Pod
metadata:
  name: report-$s
spec:
  terminationGracePeriodSeconds: 1
  containers:
  - name: main
    image: busybox:1.36
    """ + RES + """
    command: [sh, -c, 'echo "config missing"; exit 1']
EOF
for i in $(seq 1 90); do
  c=$(kubectl get pod report-$s """ + N + """ -o jsonpath='{.status.containerStatuses[0].restartCount}' 2>/dev/null)
  [ "${c:-0}" -ge 1 ] && break
  sleep 1
done""")
NOTRUN = ("kubectl get pods " + N + " -o jsonpath='{range .items[*]}{.metadata.name} {.status.containerStatuses[0].ready}{\"\\n\"}{end}' 2>/dev/null | grep ' false$' | cut -d' ' -f1")

# 2: frontend·backend·worker 가 서로 다른 이미지(5개 중 3개, 실행마다 섞임)
IMGS = """set -- busybox:1.35 busybox:1.36 busybox:1.37 alpine:3.19 alpine:3.20
r=$(( $(date +%s) % 5 ))
for pair in "frontend 0" "backend 1" "worker 2"; do
  n=${pair% *}; k=${pair#* }
  eval img=\\${$(( (r + k) % 5 + 1 ))}
  cat <<EOF | kubectl apply """ + N + """ -f - >/dev/null
apiVersion: v1
kind: Pod
metadata:
  name: $n
spec:
  terminationGracePeriodSeconds: 1
  containers:
  - name: main
    image: $img
    """ + RES + """
    command: [sleep, "7200"]
EOF
done
kubectl wait --for=condition=ready pod/frontend pod/backend pod/worker """ + N + """ --timeout=120s >/dev/null 2>&1"""

# 3: billing 이 시작 때 무작위 코드를 찍는다
BILLING = deploy('billing', 'busybox:1.36', 1,
                 'echo "billing starting"; echo "code=$(od -An -tx4 -N4 /dev/urandom | tr -d [:space:])"; echo "billing ready"; exec sleep 7200') + "\n" + wait_deploy('billing')

# 5·6
SHOP = deploy('shop', 'nginx:1.27-alpine', 1) + "\n" + wait_deploy('shop')
TWO = deploy('temp-api', 'nginx:1.27-alpine', 2) + "\n" + deploy('keep', 'nginx:1.27-alpine', 1) + "\n" + wait_deploy('temp-api') + "\n" + wait_deploy('keep')

b = SetBuilder(823, 'kubectl 첫걸음: 찾기, 읽기, 띄우기',
               'kubectl 을 처음 쓰는 분을 위한 쉬운 연습입니다. 한 문제에 명령 하나씩, Pod 목록에서 문제 있는 Pod 찾기, Pod 의 이미지와 로그 읽기, kubectl run 으로 Pod 띄우기, Pod 개수 늘리기, Deployment 지우기를 차례로 해 봅니다.',
               'k8s', 'k8s', 6, 90, '🚀',
               [{"title": "kubectl 치트 시트", "url": "https://kubernetes.io/docs/reference/kubectl/quick-reference/"}, {"title": "Pod 개념", "url": "https://kubernetes.io/docs/concepts/workloads/pods/"}, {"title": "Deployment 개념", "url": "https://kubernetes.io/docs/concepts/workloads/controllers/deployment/"}], 823)

# 1
b.nt('Pod 목록에서 문제 있는 Pod 찾기',
     '`kubectl get pods` 로 Pod 목록을 보고, 정상이 아닌 Pod 한 개의 이름을 `/tmp/notrunning.txt` 에 적으세요. 대부분은 `Running` 인데 하나만 STATUS 가 다릅니다.',
     '`kubectl get pods` 를 실행하면 NAME 과 STATUS 열이 나옵니다. STATUS 가 Running 이 아닌 줄의 NAME 을 `echo 이름 > 파일` 로 저장하세요.',
     "kubectl get pods\nkubectl get pods --no-headers | grep -v Running | cut -d' ' -f1 > /tmp/notrunning.txt\ncat /tmp/notrunning.txt\n\n# 첫 줄은 목록을 눈으로 보는 것이다. 둘째 줄은 STATUS 에 Running 이 없는 줄에서 NAME 열만 잘라 저장한다",
     CLEAN + "\n" + BROKEN,
     [chk('이름을 저장했다', '[ -s /tmp/notrunning.txt ]'),
      chk('정상이 아닌 Pod 의 이름과 같다',
          'a=$(sed "s#^pod/##" /tmp/notrunning.txt | tr -d "[:space:]"); w=$(' + NOTRUN + '); [ "$(echo "$w" | grep -c .)" = 1 ] && [ "$a" = "$w" ]')])

# 2
b.nt('Pod 하나의 이미지 읽기',
     '`frontend` Pod 가 쓰는 이미지(이름:태그)를 `/tmp/image.txt` 에 적으세요. 예: `nginx:1.27-alpine` 처럼 콜론 뒤의 태그까지 적습니다.',
     '`kubectl describe pod frontend` 의 Image 줄에서 읽거나, `kubectl get pod frontend -o jsonpath=...` 로 이미지만 뽑을 수 있습니다.',
     "kubectl describe pod frontend | grep Image:\nkubectl get pod frontend -o jsonpath='{.spec.containers[0].image}' > /tmp/image.txt\ncat /tmp/image.txt\n\n# describe 는 사람이 읽기 좋게, jsonpath 는 값만 뽑아 파일로 저장하기 좋다",
     CLEAN + "\n" + IMGS,
     [chk('이미지를 저장했다', '[ -s /tmp/image.txt ]'),
      chk('frontend Pod 의 이미지와 같다',
          'e=$(kubectl get pod frontend ' + N + ' -o jsonpath=\'{.spec.containers[0].image}\' 2>/dev/null | sed "s#^docker.io/library/##"); a=$(sed "s#^docker.io/library/##" /tmp/image.txt | tr -d "[:space:]"); [ -n "$e" ] && [ "$a" = "$e" ]')])

# 3
b.nt('Deployment 의 로그에서 코드 읽기',
     '`billing` Deployment 의 로그에서 `code=` 뒤의 값만 `/tmp/code.txt` 에 적으세요. Pod 가 시작할 때 이 코드를 한 줄 출력했습니다.',
     '로그는 `kubectl logs` 로 봅니다. Pod 이름을 몰라도 `deploy/billing` 처럼 Deployment 이름을 줄 수 있습니다.',
     "kubectl logs deploy/billing\nkubectl logs deploy/billing | sed -n 's/^code=//p' > /tmp/code.txt\ncat /tmp/code.txt\n\n# 로그에 code=1a2b3c4d 가 있으면 1a2b3c4d 만 남긴다",
     CLEAN + "\n" + BILLING,
     [chk('코드를 저장했다', '[ -s /tmp/code.txt ]'),
      chk('로그에 찍힌 코드와 같다',
          'c=$(kubectl logs -l app=billing ' + N + ' 2>/dev/null | sed -n \'s/^code=//p\' | head -1); [ -n "$c" ] && [ "$(tr -d "[:space:]" < /tmp/code.txt)" = "$c" ]')])

# 4
b.nt('이미지로 Pod 하나 띄우기',
     '`nginx:1.27-alpine` 이미지로 이름이 `hello` 인 Pod 를 만들고 `Running` 이 되게 하세요.',
     '`kubectl run 이름 --image=이미지` 한 줄이면 Pod 가 만들어집니다. 만든 뒤 `kubectl get pods` 로 STATUS 를 확인하세요.',
     "kubectl run hello --image=nginx:1.27-alpine\nkubectl get pods\n\n# STATUS 가 ContainerCreating 이면 잠시 뒤 다시 get pods 로 확인한다",
     CLEAN,
     [chk('hello Pod 가 있다', 'kubectl get pod hello ' + N + ' >/dev/null 2>&1'),
      chk('이미지가 nginx:1.27-alpine 이다', 'i=$(kubectl get pod hello ' + N + ' -o jsonpath=\'{.spec.containers[0].image}\' 2>/dev/null); case "$i" in nginx:1.27-alpine|docker.io/library/nginx:1.27-alpine) true;; *) false;; esac'),
      chk('Running 이다', 'kubectl wait --for=condition=ready pod/hello ' + N + ' --timeout=8s >/dev/null 2>&1')])

# 5
b.nt('Deployment 의 Pod 를 3개로 늘리기',
     'Deployment `shop` 의 Pod 를 3개로 늘리세요. 지금은 1개입니다. 3개가 모두 `Running` 이 되면 끝입니다.',
     '`kubectl scale deployment 이름 --replicas=개수` 로 늘립니다. 끝난 뒤 `kubectl get pods` 로 3개가 보이는지 확인하세요.',
     "kubectl scale deployment shop --replicas=3\nkubectl get pods\n\n# 새 Pod 둘이 ContainerCreating 에서 Running 으로 바뀔 때까지 get pods 를 다시 실행해 본다",
     CLEAN + "\n" + SHOP,
     [chk('원하는 개수가 3이다', '[ "$(kubectl get deploy shop ' + N + ' -o jsonpath=\'{.spec.replicas}\' 2>/dev/null)" = 3 ]'),
      chk('Pod 3개가 준비됐다', 'kubectl rollout status deploy/shop ' + N + ' --timeout=8s >/dev/null 2>&1; [ "$(kubectl get deploy shop ' + N + ' -o jsonpath=\'{.status.readyReplicas}\' 2>/dev/null)" = 3 ]')])

# 6
b.nt('Deployment 를 지우면 Pod 도 사라진다',
     'Deployment `temp-api` 를 지우세요. Pod 만 지우면 Deployment 가 다시 만들어 버리니, Deployment 자체를 지워야 합니다. 다른 Deployment `keep` 은 그대로 두세요.',
     '`kubectl delete deployment 이름` 으로 지웁니다. 지운 뒤 `kubectl get deploy` 와 `kubectl get pods` 로 확인하세요.',
     "kubectl delete deployment temp-api\nkubectl get deploy\nkubectl get pods\n\n# Pod 는 몇 초 뒤 Terminating 을 거쳐 사라지고, keep 은 그대로 남는다",
     CLEAN + "\n" + TWO,
     [chk('temp-api Deployment 가 없다', '! kubectl get deploy temp-api ' + N + ' >/dev/null 2>&1'),
      chk('temp-api 의 Pod 도 사라졌다', 'for i in 1 2 3 4 5 6 7 8; do [ -z "$(kubectl get pods ' + N + ' -l app=temp-api -o name 2>/dev/null)" ] && exit 0; sleep 1; done; exit 1'),
      chk('keep 은 그대로 돌고 있다', '[ "$(kubectl get deploy keep ' + N + ' -o jsonpath=\'{.status.readyReplicas}\' 2>/dev/null)" = 1 ]')])

b.choice('Deployment 를 지우면 Pod 는',
         'Deployment 하나를 `kubectl delete deployment` 로 지웠습니다. 그 Deployment 가 만들었던 Pod 는 어떻게 될까요?',
         'Pod 를 누가 관리하고 있었는지 생각해 보세요.',
         ['Pod 들도 함께 지워지고 하나도 안 남는다', 'Pod 가 그대로 남아 단독 Pod 가 된다', 'Pod 가 0개로 줄고 이름만 남는다', 'Pod 를 먼저 지우라며 명령이 거부된다'], 0,
         'Deployment 가 Pod 를 관리하므로 Deployment 를 지우면 그 Pod 들도 함께 정리됩니다. 반대로 Pod 만 지우면 Deployment 가 원하는 개수를 맞추려고 새 Pod 를 만듭니다.')

b.fill('kubectl run 의 이미지 옵션', '이미지 `nginx:1.27-alpine` 으로 Pod `hello` 를 만드는 명령입니다. 빈칸에 들어갈 옵션을 고르세요.', '이미지를 알려 주는 옵션입니다.',
       'kubectl run hello {0}=nginx:1.27-alpine', ['--image', '--from', '--using', '--base'], [0],
       '`kubectl run 이름 --image=이미지` 가 Pod 하나를 만드는 가장 짧은 명령입니다. 나머지 옵션 이름은 `kubectl run` 에 없습니다.')

b.order('Pod 를 띄워 보고 정리하는 순서',
        '새 이미지를 시험해 보려고 Pod 하나를 띄웁니다. 먼저 Pod 를 만들고, 목록에서 Running 이 되는 것을 확인하고, 그다음 로그를 읽고, 다 봤으면 마지막에 Pod 를 지웁니다.',
        '설명에 적힌 순서대로 카드를 놓으세요.',
        ['kubectl logs hello 로 로그를 읽는다', 'kubectl delete pod hello 로 정리한다', 'kubectl run hello --image=nginx:1.27-alpine 로 만든다', 'kubectl get pods 로 STATUS 가 Running 인지 본다'], [2, 3, 0, 1],
        '먼저 `run` 으로 만들고, `get pods` 로 Running 을 확인하고, 뜬 뒤에 `logs` 로 로그를 읽고, 끝나면 `delete pod` 로 정리합니다. 아직 Running 이 아닌 컨테이너는 읽을 로그가 없을 수 있어서 확인이 먼저입니다.')

if __name__ == '__main__':
    preview(b)
