import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 824: kubectl 실습 기초(단원 60) 초보 라운드 — 작은 명령 하나씩 직접 쳐 보기. 표시 순서 90, pos_seed 824.
# 비교한 기존 세트: 6·19·20·33(기초 명령), 12·236·499·694(ConfigMap/환경 변수), 230·33(set image·rollout), 484·756(kubectl cp), 13·348·489(Service·expose),
#   798(첫 15분), 811~823(같은 라운드 형제 세트), 202·287·211(quiz). 초보 단원이라 "쓰는 명령"은 겹쳐도 되지만 각도를 바꿨다.
#  1 ConfigMap 을 literal 두 개로 만들고 키 하나를 jsonpath 로 읽어 파일에 저장(236:1 은 만들기만, 224 는 Secret 디코딩). 채점은 클러스터의 실제 값과 파일을 대조한다.
#  2 Deployment 의 환경 변수 하나를 `KEY-` 로 지우기(484:4 는 넣기, 305 는 fill 퀴즈뿐). 나머지 변수는 그대로, 새 Pod 안에서도 사라졌는지 본다.
#  3 임시 Pod(--rm)로 Service 이름에 접속해 응답을 받기(6:9 는 expose 만 한다). 응답은 실행마다 다른 값이라 지어낼 수 없고, nginx 접속 기록에 다른 Pod 의 요청이 남았는지도 본다.
#  4 로컬 파일을 Pod 로 올리기(484:7 은 꺼내 오기, 756:5 는 컨테이너 둘). 원본의 sha256 은 setup 이 Pod 어노테이션에 적어 두고 채점이 Pod 안 파일과 비교한다.
#  5 이미지를 바꾸고 rollout status 로 끝까지 기다린 출력 저장(230:3 은 set image 만). 새 이미지로 Pod 둘이 모두 준비된 상태도 본다.
#  6 Service 의 ClusterIP:포트 읽어 적기(IP 는 클러스터가 정해서 지어낼 수 없다).
#  퀴즈: busybox 에는 curl 이 없고 wget 이 있다(측정), ConfigMap 키를 읽는 jsonpath 첫 칸, 파일을 Pod 로 보내고 확인하는 순서. 202·211·287 의 apply/--rm/cp tar 문제와 다르다.
# 샌드박스 사실(측정): busybox:1.36 에 wget 있고 curl 없음, nginx:1.27-alpine 에는 curl 있음. kubectl cp 는 컨테이너 안에 tar 가 있어야 한다(busybox 에 있음).
# 이미지는 busybox:1.36, nginx:1.26-alpine, nginx:1.27-alpine 만 쓴다(모두 quest-images.txt 에 있음). 모든 Pod 는 terminationGracePeriodSeconds 1, CPU 요청 5m.

DOCS = [{"title": "kubectl 치트 시트", "url": "https://kubernetes.io/docs/reference/kubectl/quick-reference/"},
        {"title": "ConfigMap", "url": "https://kubernetes.io/docs/concepts/configuration/configmap/"},
        {"title": "Service", "url": "https://kubernetes.io/docs/concepts/services-networking/service/"}]

b = SetBuilder(824, 'kubectl 손풀기: 작은 명령 여섯 개',
               '명령 하나씩 직접 쳐 보는 가벼운 실습이에요. ConfigMap 을 만들어 값을 읽고, 환경 변수를 지우고, 임시 Pod 로 Service 에 접속하고, 파일을 Pod 로 보내고, 이미지를 바꿔 롤아웃을 기다리고, Service 주소를 읽어 봅니다. 막히면 힌트와 풀이를 보며 따라 해도 괜찮아요.',
               'k8s', 'k8s', 60, 90, '🛠️', DOCS, 824)

N = '-n "$NS"'
CLEAN = ("rm -f /tmp/*.txt /tmp/*.yaml; "
         "kubectl delete deploy,svc,pod,job --all " + N + " --grace-period=1 --wait=true --timeout=60s >/dev/null 2>&1; "
         "kubectl delete cm shop-settings " + N + " --ignore-not-found >/dev/null 2>&1")
RES = '{requests: {cpu: 5m, memory: 8Mi}, limits: {cpu: 50m, memory: 64Mi}}'

# ---------- 1. ConfigMap 만들고 키 하나 읽기 ----------
b.nt('ConfigMap 을 만들고 값 하나 읽어 오기',
     'ConfigMap `shop-settings` 를 만들고 `color` 에는 `green`, `size` 에는 `large` 를 넣으세요. 그다음 `size` 의 값을 클러스터에서 읽어 `/tmp/size.txt` 에 저장하세요.\n\nConfigMap 은 앱 설정을 "이름 = 값" 으로 담아 두는 오브젝트입니다.',
     '`kubectl create configmap 이름 --from-literal=키=값` 을 키마다 한 번씩 씁니다. 값을 읽을 때는 `kubectl get configmap 이름 -o jsonpath=\'{.data.키}\'` 처럼 출력 형식을 정하세요.',
     "kubectl create configmap shop-settings --from-literal=color=green --from-literal=size=large\n"
     "kubectl get configmap shop-settings -o jsonpath='{.data.size}' > /tmp/size.txt\n"
     "cat /tmp/size.txt",
     CLEAN,
     [chk('ConfigMap 에 color 와 size 값이 들어 있다',
          '[ "$(kubectl get cm shop-settings ' + N + ' -o jsonpath=\'{.data.color}\' 2>/dev/null)" = green ] && [ "$(kubectl get cm shop-settings ' + N + ' -o jsonpath=\'{.data.size}\' 2>/dev/null)" = large ]'),
      chk('/tmp/size.txt 에 size 의 값이 저장돼 있다',
          'v=$(kubectl get cm shop-settings ' + N + ' -o jsonpath=\'{.data.size}\' 2>/dev/null); [ -n "$v" ] && [ "$(tr -d "[:space:]" < /tmp/size.txt 2>/dev/null)" = "$v" ]')])

# ---------- 2. 환경 변수 하나 지우기 ----------
APP = CLEAN + """
cat <<'EOF' | kubectl apply """ + N + """ -f - >/dev/null
apiVersion: apps/v1
kind: Deployment
metadata: {name: app}
spec:
  replicas: 1
  selector: {matchLabels: {app: app}}
  template:
    metadata: {labels: {app: app}}
    spec:
      terminationGracePeriodSeconds: 1
      containers:
      - name: main
        image: busybox:1.36
        command: ["sleep","7200"]
        env:
        - {name: APP_MODE, value: prod}
        - {name: DEBUG, value: "true"}
        - {name: REGION, value: seoul-1}
        resources: """ + RES + """
EOF
kubectl rollout status deploy/app """ + N + """ --timeout=120s >/dev/null 2>&1"""
b.nt('Deployment 의 환경 변수 하나 지우기',
     'Deployment `app` 에서 환경 변수 `DEBUG` 를 지우세요. 나머지 환경 변수(`APP_MODE`, `REGION`)는 그대로 둡니다.\n\n운영에서 디버그 설정이 켜져 있으면 곤란해서 끄려는 상황입니다. 바꾸면 새 Pod 가 만들어지니, 끝난 뒤 새 Pod 가 준비될 때까지 기다려 주세요.',
     '`kubectl set env deployment/이름 ...` 으로 환경 변수를 바꿉니다. 변수를 지울 때는 값 대신 이름 바로 뒤에 `-` 를 붙입니다. 기다리는 명령은 `kubectl rollout status` 입니다.',
     "kubectl set env deployment/app DEBUG-\nkubectl rollout status deployment/app\nkubectl exec deploy/app -- printenv",
     APP,
     [chk('Deployment 에서 DEBUG 가 없어졌다',
          '! kubectl get deploy app ' + N + ' -o jsonpath=\'{range .spec.template.spec.containers[0].env[*]}{.name}{"\\n"}{end}\' 2>/dev/null | grep -qx DEBUG && kubectl get deploy app ' + N + ' >/dev/null 2>&1'),
      chk('나머지 두 환경 변수는 그대로다',
          'e=$(kubectl get deploy app ' + N + ' -o jsonpath=\'{range .spec.template.spec.containers[0].env[*]}{.name}={.value}{"\\n"}{end}\' 2>/dev/null); echo "$e" | grep -qx "APP_MODE=prod" && echo "$e" | grep -qx "REGION=seoul-1"'),
      chk('새 Pod 가 준비됐고 Pod 안에도 DEBUG 가 없다',
          'kubectl rollout status deploy/app ' + N + ' --timeout=10s >/dev/null 2>&1 || exit 1; '
          'for i in 1 2 3 4 5 6 7 8; do [ "$(kubectl get pods ' + N + ' -l app=app --no-headers 2>/dev/null | wc -l)" = 1 ] && break; sleep 1; done; '
          'p=$(kubectl get pods ' + N + ' -l app=app -o jsonpath=\'{.items[0].metadata.name}\' 2>/dev/null); [ -n "$p" ] && kubectl exec "$p" ' + N + ' -- printenv >/tmp/.s824_env 2>/dev/null; '
          'r=1; grep -qx "APP_MODE=prod" /tmp/.s824_env && ! grep -q "^DEBUG=" /tmp/.s824_env && r=0; rm -f /tmp/.s824_env; exit $r')])

# ---------- 3. 임시 Pod 에서 Service 로 접속 ----------
SITE = CLEAN + """
t=$(head -c 5 /dev/urandom | od -An -tx1 | tr -d ' \\n')
cat <<EOF | kubectl apply """ + N + """ -f - >/dev/null
apiVersion: apps/v1
kind: Deployment
metadata: {name: site}
spec:
  replicas: 1
  selector: {matchLabels: {app: site}}
  template:
    metadata: {labels: {app: site}}
    spec:
      terminationGracePeriodSeconds: 1
      containers:
      - name: web
        image: nginx:1.27-alpine
        command: ["sh","-c"]
        args: ['echo "welcome-$t" > /usr/share/nginx/html/index.html; exec nginx -g "daemon off;"']
        resources: """ + RES + """
EOF
kubectl rollout status deploy/site """ + N + """ --timeout=120s >/dev/null 2>&1
kubectl expose deployment site """ + N + """ --port=80 >/dev/null 2>&1
for i in $(seq 1 30); do [ -n "$(kubectl get endpoints site """ + N + """ -o jsonpath='{.subsets[0].addresses[0].ip}' 2>/dev/null)" ] && break; sleep 1; done
sleep 4"""
b.nt('임시 Pod 에서 Service 로 접속해 응답 받기',
     '임시 Pod 를 하나 띄워 Service `site` 에 접속하고, 받은 웹 페이지 내용을 `/tmp/page.txt` 에 저장하세요. 일이 끝나면 임시 Pod 는 저절로 지워지게 하세요.\n\nService 는 이미 만들어져 있고, 클러스터 안에서는 이름 `site` 로 접속됩니다. (내 터미널에서는 이 이름이 풀리지 않아요.)',
     '`kubectl run 이름 --rm -i --restart=Never --image=이미지 -- 명령` 모양입니다. `busybox:1.36` 에는 `wget -qO- 주소` 가, `nginx:1.27-alpine` 에는 `curl` 이 들어 있어요. 출력은 `>` 로 파일에 저장합니다.',
     "kubectl run tmp --rm -i --restart=Never --image=busybox:1.36 -- wget -qO- http://site > /tmp/page.txt\ncat /tmp/page.txt",
     SITE,
     [chk('/tmp/page.txt 에 Service 가 돌려준 페이지가 들어 있다',
          't=$(kubectl exec deploy/site ' + N + ' -- cat /usr/share/nginx/html/index.html 2>/dev/null | tr -d "[:space:]"); [ -n "$t" ] && grep -Fq "$t" /tmp/page.txt 2>/dev/null'),
      chk('다른 Pod 에서 Service 를 거쳐 접속한 기록이 있다',
          'kubectl logs deploy/site ' + N + ' 2>/dev/null | grep -v "^127\\.0\\.0\\.1" | grep -q "\\"GET / HTTP"'),
      chk('임시 Pod 가 남아 있지 않다',
          'for i in 1 2 3 4 5 6; do [ "$(kubectl get pods ' + N + ' --no-headers 2>/dev/null | grep -vc "^site-")" = 0 ] && exit 0; sleep 1; done; exit 1')])

# ---------- 4. 파일을 Pod 로 보내기 ----------
BOX = CLEAN + """
t=$(head -c 6 /dev/urandom | od -An -tx1 | tr -d ' \\n')
printf 'report=%s\\nrows=42\\n' "$t" > /tmp/report.txt
s=$(sha256sum /tmp/report.txt | cut -d' ' -f1)
cat <<EOF | kubectl apply """ + N + """ -f - >/dev/null
apiVersion: v1
kind: Pod
metadata:
  name: box
  annotations: {lab-sum: "$s"}
spec:
  terminationGracePeriodSeconds: 1
  volumes: [{name: data, emptyDir: {}}]
  containers:
  - name: main
    image: busybox:1.36
    command: ["sleep","7200"]
    volumeMounts: [{name: data, mountPath: /data}]
    resources: """ + RES + """
EOF
kubectl wait --for=condition=ready pod/box """ + N + """ --timeout=120s >/dev/null 2>&1"""
b.nt('내 파일을 Pod 안으로 보내기',
     '`/tmp/report.txt` 파일을 Pod `box` 안의 `/data/report.txt` 로 복사해 넣으세요. 내용은 바꾸지 않고 그대로 옮깁니다.\n\n(Pod 에서 내 쪽으로 가져오는 것이 아니라, 내 쪽에서 Pod 로 보내는 방향입니다.)',
     '`kubectl cp 보낼파일 Pod이름:Pod안경로` 모양입니다. 앞뒤를 바꾸면 반대로 가져오기가 돼요. 잘 들어갔는지는 `kubectl exec` 로 읽어 보면 됩니다.',
     "kubectl cp /tmp/report.txt box:/data/report.txt\nkubectl exec box -- cat /data/report.txt",
     BOX,
     [chk('Pod 안에 /data/report.txt 가 있다', 'kubectl exec box ' + N + ' -- test -s /data/report.txt 2>/dev/null'),
      chk('Pod 안 파일의 내용이 원본과 똑같다',
          's=$(kubectl get pod box ' + N + ' -o jsonpath=\'{.metadata.annotations.lab-sum}\' 2>/dev/null); [ -n "$s" ] && [ "$(kubectl exec box ' + N + ' -- sha256sum /data/report.txt 2>/dev/null | cut -d" " -f1)" = "$s" ]')])

# ---------- 5. 이미지를 바꾸고 롤아웃 기다리기 ----------
WEB = CLEAN + """
cat <<'EOF' | kubectl apply """ + N + """ -f - >/dev/null
apiVersion: apps/v1
kind: Deployment
metadata: {name: web}
spec:
  replicas: 2
  selector: {matchLabels: {app: web}}
  template:
    metadata: {labels: {app: web}}
    spec:
      terminationGracePeriodSeconds: 1
      containers:
      - name: nginx
        image: nginx:1.26-alpine
        resources: """ + RES + """
EOF
kubectl rollout status deploy/web """ + N + """ --timeout=120s >/dev/null 2>&1"""
b.nt('이미지를 바꾸고 롤아웃이 끝날 때까지 기다리기',
     'Deployment `web` 의 이미지를 `nginx:1.27-alpine` 으로 바꾸고, 새 Pod 가 모두 뜰 때까지 기다리세요. `kubectl rollout status` 의 출력을 `/tmp/rollout.txt` 에 저장합니다.\n\n지금 이미지는 `nginx:1.26-alpine` 이고 컨테이너 이름은 `nginx` 입니다.',
     '`kubectl set image deployment/이름 컨테이너=이미지` 로 바꾸고, `kubectl rollout status deployment/이름` 으로 기다립니다. 기다리는 명령의 출력을 `>` 로 저장하세요.',
     "kubectl set image deployment/web nginx=nginx:1.27-alpine\nkubectl rollout status deployment/web > /tmp/rollout.txt\ncat /tmp/rollout.txt",
     WEB,
     [chk('Deployment 의 이미지가 새 이미지로 바뀌었다',
          'case "$(kubectl get deploy web ' + N + ' -o jsonpath=\'{.spec.template.spec.containers[0].image}\' 2>/dev/null)" in nginx:1.27-alpine|docker.io/library/nginx:1.27-alpine) true;; *) false;; esac'),
      chk('Pod 두 개가 모두 새 이미지로 떠서 준비됐다',
          'kubectl rollout status deploy/web ' + N + ' --timeout=10s >/dev/null 2>&1 || exit 1; '
          'for i in 1 2 3 4 5 6 7 8; do [ "$(kubectl get pods ' + N + ' -l app=web --no-headers 2>/dev/null | wc -l)" = 2 ] && break; sleep 1; done; '
          '[ "$(kubectl get deploy web ' + N + ' -o jsonpath=\'{.status.updatedReplicas}/{.status.readyReplicas}/{.status.replicas}\' 2>/dev/null)" = 2/2/2 ] && '
          '[ "$(kubectl get pods ' + N + ' -l app=web --no-headers 2>/dev/null | wc -l)" = 2 ] && '
          '[ "$(kubectl get pods ' + N + ' -l app=web -o jsonpath=\'{range .items[*]}{.spec.containers[0].image}{"\\n"}{end}\' 2>/dev/null | grep -c "^nginx:1.27-alpine$")" = 2 ]'),
      chk('/tmp/rollout.txt 에 롤아웃이 끝났다는 출력이 있다',
          'grep -q "successfully rolled out" /tmp/rollout.txt 2>/dev/null && grep -q "web" /tmp/rollout.txt')])

# ---------- 6. Service 의 ClusterIP 와 포트 ----------
INV = CLEAN + """
kubectl create service clusterip inventory --tcp=8080:80 """ + N + """ >/dev/null 2>&1"""
b.nt('Service 의 주소와 포트 읽어 적기',
     'Service `inventory` 의 ClusterIP 와 서비스 포트(`get svc` 의 PORT(S) 앞쪽 번호)를 `IP:포트` 한 줄로 `/tmp/svc.txt` 에 저장하세요. (예: `10.43.0.9:80`)\n\nClusterIP 는 클러스터 안에서만 쓰는 Service 의 가상 주소입니다.',
     '`kubectl get svc inventory` 를 보면 CLUSTER-IP 와 PORT(S) 열이 있습니다. 한 번에 뽑으려면 `-o jsonpath=\'{.spec.clusterIP}\'` 와 `{.spec.ports[0].port}` 를 이어 쓸 수 있어요.',
     "kubectl get svc inventory\nkubectl get svc inventory -o jsonpath='{.spec.clusterIP}:{.spec.ports[0].port}' > /tmp/svc.txt\ncat /tmp/svc.txt",
     INV,
     [chk('/tmp/svc.txt 에 IP:포트 한 줄이 있다', '[ "$(grep -c . /tmp/svc.txt 2>/dev/null)" = 1 ]'),
      chk('저장한 값이 Service 의 주소와 포트와 같다',
          'v=$(kubectl get svc inventory ' + N + ' -o jsonpath=\'{.spec.clusterIP}:{.spec.ports[0].port}\' 2>/dev/null); [ -n "$v" ] && [ "$(tr -d "[:space:]" < /tmp/svc.txt 2>/dev/null)" = "$v" ]')])

# ---------- 퀴즈 ----------
b.choice('busybox 임시 Pod 에서 웹 페이지 받기',
         '`busybox:1.36` 이미지로 임시 Pod 를 띄워 Service 주소(`http://site`)의 웹 페이지를 받아 오려고 합니다. 이 이미지 안에서 쓸 수 있는 명령은 무엇일까요?',
         '이 이미지는 아주 작아서 자주 쓰는 도구 몇 개만 들어 있습니다.',
         ['wget -qO- http://site', 'curl -sf http://site', 'fetch -qO http://site', 'http get -q http://site'], 0,
         '`busybox` 이미지에는 작은 명령 모음이 들어 있고 `wget` 은 있지만 `curl` 은 없습니다(`sh: curl: not found`). `-q` 는 진행 표시를 끄고 `-O-` 는 받은 내용을 파일 대신 화면(표준 출력)에 내보냅니다. `curl` 이 필요하면 `nginx:1.27-alpine` 처럼 `curl` 이 들어 있는 이미지를 쓰면 됩니다. `fetch`, `http` 라는 명령은 없습니다.')

b.fill('ConfigMap 에서 값 하나 꺼내기', 'ConfigMap `shop-settings` 에서 키 `size` 의 값만 꺼내는 명령입니다. 빈칸을 채우세요.', '키와 값은 ConfigMap 의 한 필드 아래에 모여 있습니다.',
       "kubectl get configmap shop-settings -o jsonpath='{.{0}.size}'", ['data', 'spec', 'items', 'values'], [0],
       'ConfigMap 의 키와 값은 `data` 아래에 있습니다. 그래서 `size` 키의 값은 `{.data.size}` 로 읽습니다. `spec` 은 ConfigMap 에 없는 필드이고, `items` 는 목록(`get cm` 여러 개)을 받았을 때의 바깥 필드, `values` 라는 필드는 없습니다.')

b.order('내 파일을 Pod 로 보내고 확인하는 순서',
        '내 쪽에서 만든 파일을 Pod `box` 로 보내고 잘 들어갔는지 확인하는 순서를 놓으세요. 보낼 파일은 Pod 가 `Running` 인 것을 본 뒤에 만들고, 확인은 맨 마지막에 합니다.',
        '각 단계가 언제 의미가 있는지 생각해 보세요.',
        ['kubectl cp /tmp/note.txt box:/data/note.txt 로 Pod 에 보낸다', 'kubectl exec box -- cat /data/note.txt 로 도착한 내용을 확인한다', 'kubectl get pod box 로 Pod 가 Running 인지 본다', 'echo 로 /tmp/note.txt 파일을 만든다'], [2, 3, 0, 1],
        '먼저 Pod 가 `Running` 인지 보고, 보낼 파일을 만든 뒤, `kubectl cp` 로 보내고, 마지막에 `kubectl exec` 로 Pod 안에서 읽어 확인합니다. 파일이 없으면 보낼 수 없고, 보내기 전에는 확인할 것이 없습니다. `cp` 는 컨테이너 안의 `tar` 로 동작하므로 `tar` 가 없는 이미지에서는 실패합니다.')

if __name__ == '__main__':
    preview(b)
