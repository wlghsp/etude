import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1104: k8s 기초(단원 6) 쉬운 실습 3 — Pod 안팎을 오가는 kubectl 기본기. 1103 뒤에 둔다. 실습 6개(퀴즈 없음).
# 근거: 2026-12-07 Jiho "좋습니다. 진행"(약한 단원부터 실습 채우기). 단원 6 은 실습 15%.
# 퀴즈 128·287(용어와 kubectl 기본 명령)을 손으로 한다. exec·cp·port-forward·jsonpath·expose·임시 Pod 로 DNS 확인.
# 비교한 세트: 948, 1103(상태 가리기·선택자·dry-run·--previous·-c·선택자로 지우기), 798, 823, 단원 7(Deployment)·8(Service) 실습.
#   Service 단원(8)의 깊은 내용(타입·세션 고정·헤드리스)은 다루지 않고, expose 로 만들고 Endpoints 개수를 보는 첫걸음만 둔다.
# 학습 계정은 자기 네임스페이스에 edit 권한(pods/exec·pods/portforward 포함). 이미지는 nginx:1.27-alpine, busybox:1.36.
# 정답은 ConfigMap expected 에 둔다(948·1103 과 같음).

N = '-n "$NS"'
CLEAN = ("rm -f /tmp/*.txt /tmp/*.yaml /tmp/*.conf /tmp/*.out; pkill -f '^kubectl port-forward' 2>/dev/null; "
         "kubectl delete cm expected site " + N + " --ignore-not-found >/dev/null 2>&1; kubectl delete svc --all " + N + " --ignore-not-found >/dev/null 2>&1; "
         "kubectl delete deploy,pod --all " + N + " --ignore-not-found --grace-period=1 --wait=true --timeout=90s >/dev/null 2>&1")
RES = 'resources: {requests: {cpu: 5m, memory: 8Mi}, limits: {cpu: 50m, memory: 32Mi}}'
EXP = "kubectl get cm expected " + N + " -o jsonpath='{.data.v}' 2>/dev/null"
TOK = "t=$(head -c 6 /dev/urandom | od -An -tx1 | tr -d ' \\n')\nkubectl create configmap expected " + N + " --from-literal=v=$t >/dev/null\n"

def deploy(name, replicas, extra=''):
    return f"""cat <<EOF | kubectl apply {N} -f - >/dev/null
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
        image: nginx:1.27-alpine
        {RES}{extra}
EOF
kubectl rollout status deploy/{name} {N} --timeout=120s >/dev/null 2>&1"""

# 1: 환경 변수에 든 값
ENV = TOK + deploy('api', 1, "\n        env: [{name: DB_HOST, value: db.internal}, {name: API_KEY_ID, value: \"$t\"}]")
# 2: Pod 안의 설정 파일(이미지에 없는, 시작할 때 만든 파일)
CP = TOK + ("cat <<EOF | kubectl apply " + N + " -f - >/dev/null\napiVersion: v1\nkind: Pod\nmetadata:\n  name: legacy\nspec:\n  terminationGracePeriodSeconds: 1\n  containers:\n"
            "  - name: main\n    image: busybox:1.36\n    " + RES + "\n    command: [sh, -c, 'mkdir -p /etc/legacy; printf \"listen=8080\\\\nlicense=$t\\\\n\" > /etc/legacy/app.conf; sleep 3600']\nEOF\n"
            "kubectl wait --for=condition=ready pod/legacy " + N + " --timeout=90s >/dev/null 2>&1")
# 3: nginx 가 토큰 페이지를 준다
PF = TOK + "kubectl create configmap site " + N + " --from-literal=index.html=\"build $t\" >/dev/null\n" + deploy('site', 1,
     "\n        volumeMounts: [{name: html, mountPath: /usr/share/nginx/html}]\n      volumes: [{name: html, configMap: {name: site}}]")
# 4: Pod 셋
THREE = deploy('web', 3)
# 5: Service 없는 Deployment
NOSVC = deploy('shop', 2)
# 6: Service 가 있는 Deployment
WITHSVC = deploy('catalog', 1) + "\nkubectl expose deploy/catalog " + N + " --port 80 >/dev/null"

b = SetBuilder(1104, 'k8s 기초 손연습 3: Pod 안의 환경 변수, 파일 꺼내기, 포트 포워딩, IP 목록, Service 만들기, 임시 Pod 로 이름 풀기',
               'Pod 안팎을 오가는 kubectl 기본 명령을 쉬운 실습으로 익힙니다. exec 로 환경 변수를 읽고, cp 로 Pod 안 파일을 꺼내고, port-forward 로 내 터미널에서 Pod 웹 페이지를 받고, '
               'jsonpath 로 Pod 이름과 IP 를 뽑고, expose 로 Service 를 만들어 Endpoints 를 보고, 임시 Pod 로 Service 이름을 주소로 풉니다.',
               'k8s', 'k8s', 6, 48, '🧰',
               [{"title": "kubectl exec", "url": "https://kubernetes.io/docs/reference/kubectl/generated/kubectl_exec/"},
                {"title": "kubectl port-forward", "url": "https://kubernetes.io/docs/tasks/access-application-cluster/port-forward-access-application-cluster/"},
                {"title": "JSONPath 지원", "url": "https://kubernetes.io/docs/reference/kubectl/jsonpath/"},
                {"title": "Service 와 Pod 의 DNS", "url": "https://kubernetes.io/docs/concepts/services-networking/dns-pod-service/"}], 1104)
b.use_case = 'Pod 안을 들여다보고, 파일을 꺼내고, 내 터미널에서 Pod 에 접속하고, Service 이름이 잘 풀리는지 확인하는 기본기를 손에 익혀요.'

b.nt('Pod 안의 환경 변수 읽기',
     'Deployment `api` 의 Pod 는 환경 변수 `API_KEY_ID` 로 키 ID 를 받습니다. 실제 돌고 있는 컨테이너 안에서 그 값을 읽어 `/tmp/keyid.txt` 에 쓰세요.',
     '`kubectl exec deploy/api -- env` 는 Deployment 의 Pod 하나에서 명령을 실행합니다. `printenv API_KEY_ID` 로 하나만 볼 수도 있습니다.',
     "kubectl exec deploy/api -- printenv API_KEY_ID > /tmp/keyid.txt\ncat /tmp/keyid.txt\n\n"
     "# Pod 이름을 몰라도 deploy/이름 으로 exec·logs 를 할 수 있다\n"
     "# YAML(kubectl get deploy api -o yaml)에서도 보이지만, 실제 값은 컨테이너 안에서 확인하는 것이 정확하다(ConfigMap·Secret 에서 올 때)",
     CLEAN + "\n" + ENV,
     [chk('키 ID 를 찾았다', '[ "$(tr -d "[:space:]" < /tmp/keyid.txt)" = "$(' + EXP + ')" ]')])

b.nt('Pod 안의 파일을 내 터미널로 꺼내기',
     'Pod `legacy` 는 시작할 때 `/etc/legacy/app.conf` 를 만들어 씁니다. 이 파일을 그대로 내 터미널의 `/tmp/app.conf` 로 꺼내 오세요.',
     '`kubectl cp Pod이름:/경로 /tmp/파일` 로 Pod 안 파일을 복사합니다(컨테이너에 tar 가 있어야 합니다. busybox 에는 있습니다).',
     "kubectl cp legacy:/etc/legacy/app.conf /tmp/app.conf\ncat /tmp/app.conf\n\n"
     "# 반대 방향(내 파일 → Pod)도 kubectl cp /tmp/파일 Pod:/경로 로 한다\n"
     "# Pod 를 다시 만들면 컨테이너 안 파일은 사라진다. 남겨야 할 파일은 볼륨에 둔다",
     CLEAN + "\n" + CP,
     [chk('꺼낸 파일이 Pod 안 파일과 같다',
          'grep -qx "license=$(' + EXP + ')" /tmp/app.conf && [ "$(cat /tmp/app.conf)" = "$(kubectl exec legacy ' + N + ' -- cat /etc/legacy/app.conf 2>/dev/null)" ]')])

b.nt('포트 포워딩으로 Pod 웹 페이지 받기',
     'Deployment `site` 의 nginx 가 80 포트로 빌드 번호 페이지를 보여 줍니다. Service 는 없습니다. `kubectl port-forward` 로 내 터미널의 포트를 열어 `curl` 로 페이지를 받아 `/tmp/page.txt` 에 저장하세요. 끝나면 포워딩은 멈춰 두세요.',
     '`kubectl port-forward deploy/site 8080:80 &` 로 뒤에서 돌리고, 잠깐 기다린 뒤 `curl -s localhost:8080 > /tmp/page.txt`. 끝나면 `kill %1`(또는 `kill $!`).',
     "kubectl port-forward deploy/site 8080:80 >/dev/null 2>&1 &\npf=$!\nfor i in 1 2 3 4 5 6 7 8 9 10; do curl -sf localhost:8080 > /tmp/page.txt && break; sleep 1; done\nkill $pf\ncat /tmp/page.txt\n\n"
     "# port-forward 는 API 서버를 거쳐 Pod 의 포트로 이어 준다. Service·Ingress 없이 디버깅할 때 쓴다\n"
     "# 명령을 끝내면 연결도 닫힌다. 운영 트래픽용이 아니다",
     CLEAN + "\n" + PF,
     [chk('받은 페이지가 그 Pod 의 페이지다', '[ "$(tr -d "\\r\\n" < /tmp/page.txt)" = "build $(' + EXP + ')" ]'),
      chk('포워딩이 남아 있지 않다', '! pgrep -f "^kubectl port-forward" >/dev/null')])

b.nt('jsonpath 로 Pod 이름과 IP 목록 뽑기',
     'Deployment `web` 의 Pod 세 개의 이름과 Pod IP 를 `이름 IP` 꼴로 한 줄씩, 이름순으로 `/tmp/ips.txt` 에 쓰세요. `kubectl get pods -o wide` 표를 잘라 쓰지 말고 `-o jsonpath` 로 뽑아 보세요.',
     '`kubectl get pods -l app=web -o jsonpath=\'{range .items[*]}{.metadata.name} {.status.podIP}{"\\n"}{end}\'` 처럼 `range` 로 줄마다 찍습니다.',
     "kubectl get pods -l app=web -o jsonpath='{range .items[*]}{.metadata.name} {.status.podIP}{\"\\n\"}{end}' | sort > /tmp/ips.txt\ncat /tmp/ips.txt\n\n"
     "# 표 출력(-o wide)은 칸 순서·너비가 버전마다 바뀔 수 있다. 스크립트에서는 jsonpath·custom-columns·-o json 을 쓴다\n"
     "# Pod IP 는 Pod 를 다시 만들면 바뀐다. 고정 주소가 필요하면 Service 를 쓴다",
     CLEAN + "\n" + THREE,
     [chk('세 Pod 의 이름과 IP 가 맞다',
          'w=$(kubectl get pods ' + N + ' -l app=web -o jsonpath=\'{range .items[*]}{.metadata.name} {.status.podIP}{"\\n"}{end}\' 2>/dev/null | sort); '
          '[ "$(echo "$w" | grep -c .)" = 3 ] && [ "$(grep . /tmp/ips.txt 2>/dev/null | tr -s " " | sort)" = "$w" ]')])

b.nt('Service 를 만들고 Endpoints 확인하기',
     'Deployment `shop`(Pod 2개, nginx 80 포트)에 Service 가 없어 다른 Pod 가 이름으로 접근하지 못합니다. `kubectl expose` 로 이름 `shop`, 포트 `80` 인 Service 를 만들고, Service 가 고른 Pod 주소(Endpoints) 개수를 `/tmp/endpoints.txt` 에 숫자로 쓰세요.',
     '`kubectl expose deploy/shop --port 80` 은 Deployment 의 선택자를 그대로 쓰는 Service 를 만듭니다. 고른 주소는 `kubectl get endpoints shop` 이나 `kubectl get endpoints shop -o jsonpath=\'{.subsets[*].addresses[*].ip}\'` 로 봅니다.',
     "kubectl expose deploy/shop --port 80\nkubectl get svc shop\nkubectl get endpoints shop\n"
     "kubectl get endpoints shop -o jsonpath='{.subsets[*].addresses[*].ip}' | wc -w > /tmp/endpoints.txt\ncat /tmp/endpoints.txt\n\n"
     "# Endpoints 가 비어 있으면 선택자가 Pod 레이블과 안 맞거나 Pod 가 준비(ready)되지 않은 것이다. Service 문제를 볼 때 가장 먼저 본다",
     CLEAN + "\n" + NOSVC,
     [chk('Service shop 이 80 포트로 shop Pod 를 고른다',
          '[ "$(kubectl get svc shop ' + N + ' -o jsonpath="{.spec.ports[0].port} {.spec.selector.app}" 2>/dev/null)" = "80 shop" ]'),
      chk('Endpoints 개수를 맞게 적었다',
          'n=$(kubectl get endpoints shop ' + N + ' -o jsonpath="{.subsets[*].addresses[*].ip}" 2>/dev/null | wc -w); [ "$n" = 2 ] && [ "$(tr -d "[:space:]" < /tmp/endpoints.txt)" = "$n" ]')])

b.nt('임시 Pod 로 Service 이름 풀어 보기',
     'Service `catalog` 가 있습니다. 클러스터 **안에서** 이 이름이 어떤 주소로 풀리는지 확인하려 합니다. `busybox:1.36` 임시 Pod 를 띄워 `nslookup catalog` 을 실행하고, 풀린 주소(Service 의 ClusterIP)를 `/tmp/catalog-ip.txt` 에 쓰세요. 임시 Pod 는 끝나면 지워지게 하세요.',
     '`kubectl run tmp --rm -i --restart=Never --image=busybox:1.36 -- nslookup catalog` 은 명령이 끝나면 Pod 를 지웁니다. 비교용 ClusterIP 는 `kubectl get svc catalog`.',
     "kubectl run tmp --rm -i --restart=Never --image=busybox:1.36 -- nslookup catalog 2>/dev/null | tee /tmp/nslookup.out\n"
     "awk '/^Name:/{f=1} f && /^Address/{print $NF; exit}' /tmp/nslookup.out > /tmp/catalog-ip.txt\n"
     "cat /tmp/catalog-ip.txt; kubectl get svc catalog\n\n"
     "# 같은 네임스페이스 안에서는 짧은 이름(catalog)으로, 다른 네임스페이스에서는 catalog.네임스페이스 로 부른다\n"
     "# 내 터미널은 클러스터 밖이라 이 이름을 못 푼다. 그래서 클러스터 안에 임시 Pod 를 띄워 확인한다",
     CLEAN + "\n" + WITHSVC,
     [chk('적은 주소가 catalog 의 ClusterIP 다',
          'c=$(kubectl get svc catalog ' + N + ' -o jsonpath="{.spec.clusterIP}" 2>/dev/null); [ -n "$c" ] && [ "$(tr -d "[:space:]" < /tmp/catalog-ip.txt)" = "$c" ]'),
      chk('임시 Pod 가 남아 있지 않다',
          '[ "$(kubectl get pods ' + N + ' --no-headers 2>/dev/null | grep -vc "^catalog-")" = 0 ]')])

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    6: EX + '''# 임시 Pod 에서 이름을 풀어 본다. Name: 아래의 Address 가 답이다 (맨 위 Server: 의 주소는 DNS 서버다)
kubectl run tmp --rm -i --restart=Never --image=busybox:1.36 -- nslookup catalog

# Service 의 CLUSTER-IP 와 같은지 견준다
kubectl get svc catalog

echo 10.43.112.7 > /tmp/catalog-ip.txt

# 같은 네임스페이스 안에서는 짧은 이름(catalog)으로, 다른 네임스페이스에서는 catalog.네임스페이스 로 부른다
# 내 터미널은 클러스터 밖이라 이 이름을 못 푼다. 그래서 클러스터 안에 임시 Pod 를 띄워 확인한다''',
})

if __name__ == '__main__':
    preview(b)
