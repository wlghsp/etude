import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 630: 이름이 안 풀리고 Ingress 가 응답하지 않을 때 상황집. 근거: docs/research/content_gap_2026-11-19/gap_k8s.md 필수(클러스터·노드 상황집: DNS·Ingress 불통)
# 노드 장애는 121(퀴즈), Service 엔드포인트는 227(실습)이 다루므로 DNS 실패와 Ingress 설정 오류에 집중한다.
# 운영 k8s 실습은 vcluster 위에서 돌아 Ingress 컨트롤러로 실제 요청을 보내는 것은 환경마다 다를 수 있다. 그래서 Ingress 는 설정을 고치고 응답은 샘플로 읽는다.
# DNS 조회는 학습자 네임스페이스의 임시 Pod(busybox nslookup)로 실제로 한다.

CLEAN = ("rm -rf /tmp/*.txt /tmp/*.log; "
         "kubectl delete deployment web client -n $NS --ignore-not-found --wait=true --timeout=90s >/dev/null 2>&1; "
         "kubectl delete service web -n $NS --ignore-not-found >/dev/null 2>&1; "
         "kubectl delete ingress web-ing api-ing -n $NS --ignore-not-found >/dev/null 2>&1; "
         "kubectl delete pod dns -n $NS --ignore-not-found --grace-period=1 --wait=true >/dev/null 2>&1")

WEB = ("kubectl create deployment web -n $NS --image=nginx >/dev/null && "
       "kubectl create service clusterip web -n $NS --tcp=80:80 >/dev/null && "
       "kubectl rollout status deployment/web -n $NS --timeout=120s >/dev/null")

CLIENT = """kubectl apply -n $NS -f - <<EOF
apiVersion: apps/v1
kind: Deployment
metadata:
  name: client
spec:
  replicas: 1
  selector:
    matchLabels: {app: client}
  template:
    metadata:
      labels: {app: client}
    spec:
      containers:
      - name: client
        image: busybox
        env:
        - name: TARGET
          value: webb
        command: ["sh", "-c", "while true; do wget -q --spider -T 3 http://\\$TARGET/ >/dev/null 2>&1 && echo ok || echo request-failed; sleep 5; done"]
EOF
kubectl rollout status deployment/client -n $NS --timeout=120s >/dev/null"""

ING_PORT = """kubectl apply -n $NS -f - <<EOF
apiVersion: networking.k8s.io/v1
kind: Ingress
metadata:
  name: web-ing
spec:
  rules:
  - host: shop.example.com
    http:
      paths:
      - path: /
        pathType: Prefix
        backend:
          service:
            name: web
            port:
              number: 8080
EOF"""

ING_EXACT = """kubectl apply -n $NS -f - <<EOF
apiVersion: networking.k8s.io/v1
kind: Ingress
metadata:
  name: api-ing
spec:
  rules:
  - host: shop.example.com
    http:
      paths:
      - path: /api
        pathType: Exact
        backend:
          service:
            name: web
            port:
              number: 80
EOF"""

CURL = """cat > /tmp/curl.log <<'EOF'
$ curl -s -o /dev/null -w '%{http_code} %{url_effective}\\n' -H 'Host: shop.example.com' http://192.0.2.80/
200 http://192.0.2.80/
$ curl -s -o /dev/null -w '%{http_code} %{url_effective}\\n' -H 'Host: admin.example.com' http://192.0.2.80/
503 http://192.0.2.80/
$ curl -s -o /dev/null -w '%{http_code} %{url_effective}\\n' -H 'Host: blog.example.com' http://192.0.2.80/
404 http://192.0.2.80/
EOF
cat > /tmp/ingress.log <<'EOF'
NAME        CLASS   HOSTS               ADDRESS      PORTS   AGE
shop-ing    nginx   shop.example.com    192.0.2.80   80      12d
admin-ing   nginx   admin.example.com   192.0.2.80   80      3d
EOF
cat > /tmp/endpoints.log <<'EOF'
NAME    ENDPOINTS                     AGE
shop    10.42.1.15:80,10.42.2.9:80    12d
admin   <none>                        3d
EOF
true"""

COREDNS = """cat > /tmp/coredns.log <<'EOF'
$ kubectl get pods -n kube-system -l k8s-app=kube-dns
NAME                       READY   STATUS             RESTARTS      AGE
coredns-5d78c9869d-7xkqp   0/1     CrashLoopBackOff   6 (2m ago)    9m
coredns-5d78c9869d-r2m8v   0/1     CrashLoopBackOff   6 (2m ago)    9m
$ kubectl logs -n kube-system coredns-5d78c9869d-7xkqp --previous
.:53
[INFO] plugin/reload: Running configuration SHA512 = 591cf328cccc12bc490481273e738df59329c62c0b729d94e8b61db9961c2fa5
CoreDNS-1.10.1
linux/amd64, go1.20, 055b2c3
[FATAL] plugin/loop: Loop (127.0.0.1:41258 -> :53) detected for zone ".", see https://coredns.io/plugins/loop#troubleshooting. Query: "HINFO 4547991504243258144.3688648895315093531."
EOF
true"""

S1 = CLEAN + "\n" + WEB
S3 = CLEAN + "\n" + WEB + "\n" + CLIENT
S4 = CLEAN + "\n" + WEB + "\n" + ING_PORT
S5 = CLEAN + "\n" + WEB + "\n" + ING_EXACT
S6 = CLEAN + "\n" + CURL
S7 = CLEAN + "\n" + COREDNS

READY_DEP = lambda d: f'[ "$(kubectl get deployment {d} -n $NS -o jsonpath=\'{{.status.readyReplicas}}\' 2>/dev/null)" = 1 ]'

b = SetBuilder(630, '이름이 안 풀리고 Ingress 가 응답하지 않을 때: Service 이름 조회, NXDOMAIN, 잘못된 대상 이름, Ingress 포트·경로 오류, 503 과 404, CoreDNS 장애',
               'Service 에 접속이 안 될 때는 이름이 풀리는지, Ingress 규칙이 맞는지를 차례로 봐야 합니다. 임시 Pod 로 Service 이름을 직접 조회하고, 오타 난 이름이 어떤 오류를 내는지 보고, 잘못된 대상 이름을 쓰는 앱을 고치고, Ingress 의 백엔드 포트와 경로 규칙을 바로잡습니다. 그리고 Ingress 의 503·404 응답과 CoreDNS 장애 로그를 읽어 원인을 가립니다. 실습은 `$NS` 네임스페이스에서 합니다.',
               'k8s', 'k8s', 9, 995, '🧭',
               [{"title": "Service 와 Pod 의 DNS", "url": "https://kubernetes.io/docs/concepts/services-networking/dns-pod-service/"}, {"title": "DNS 문제 해결", "url": "https://kubernetes.io/docs/tasks/administer-cluster/dns-debugging-resolution/"}, {"title": "Ingress", "url": "https://kubernetes.io/docs/concepts/services-networking/ingress/"}], 7)

b.nt('Service 이름을 직접 조회하기', '`$NS` 에 Service `web` 이 있습니다. 앱이 이 이름으로 접속할 수 있는지 보려면 클러스터 **안에서** 이름을 조회해 봐야 합니다. `busybox` 이미지로 잠깐 쓰고 지워지는 Pod 를 띄워 `web.$NS.svc.cluster.local` 을 `nslookup` 으로 조회하고, 그 이름이 가리키는 **IP 주소**를 `/tmp/ip.txt` 에 저장하세요. (주소만)',
     '한 번 실행하고 끝나는 Pod 를 띄워 명령의 출력을 바로 받는 방법이 있습니다(`-i` 로 입출력을 연결해야 출력이 돌아옵니다). 출력에서 DNS 서버의 주소(포트 53)가 아닌 쪽을 고르세요.',
     "kubectl run dns -n $NS --image=busybox --restart=Never --rm -i --quiet -- nslookup web.$NS.svc.cluster.local > /tmp/dns_out.txt\ncat /tmp/dns_out.txt\nawk '/^Address/ && !/:53$/ {print $2}' /tmp/dns_out.txt | tail -1 > /tmp/ip.txt\ncat /tmp/ip.txt\nkubectl get svc web -n $NS\n\n# 조회 결과는 Service 의 ClusterIP 다. 앱(wget·curl 등)은 /etc/resolv.conf 의 search 도메인을 붙여 web 만으로도 푼다. busybox nslookup 은 search 를 쓰지 않으므로 조회할 때는 전체 이름을 쓴다",
     S1, [chk('저장한 주소가 맞다', '[ -n "$(kubectl get svc web -n $NS -o jsonpath=\'{.spec.clusterIP}\')" ] && [ "$(tr -d "[:space:]" < /tmp/ip.txt)" = "$(kubectl get svc web -n $NS -o jsonpath=\'{.spec.clusterIP}\')" ]')])

b.nt('오타 난 이름의 오류', '같은 방법으로 없는 이름 `webb.$NS.svc.cluster.local` 을 조회하고, 그 출력 **전체**를 `/tmp/nx.txt` 에 저장하세요. 출력에 "그런 이름이 없다"는 DNS 응답 코드가 보여야 합니다.',
     '1번과 같은 방법으로 조회하고, 표준 출력과 표준 오류를 모두 파일에 담으세요.',
     "kubectl run dns -n $NS --image=busybox --restart=Never --rm -i --quiet -- nslookup webb.$NS.svc.cluster.local > /tmp/nx.txt 2>&1\ncat /tmp/nx.txt\n\n# NXDOMAIN 은 그 이름이 존재하지 않는다는 응답이다. DNS 서버는 동작하고 있다는 뜻이기도 하다(서버가 죽었으면 timed out)",
     S1, [chk('조회한 이름이 파일에 있다', 'grep -q "webb" /tmp/nx.txt'),
          chk('이름이 없다는 응답이 있다', 'grep -q "NXDOMAIN" /tmp/nx.txt')])

b.nt('잘못된 대상 이름 고치기', '`$NS` 의 Deployment `client` 는 환경 변수 `TARGET` 의 이름으로 5초마다 HTTP 요청을 보내고, 결과를 로그에 `ok` 또는 `request-failed` 로 남깁니다. 지금 로그가 계속 `request-failed` 입니다. 원인을 찾아 **환경 변수만 고쳐** 로그에 `ok` 가 나오게 하세요. (Service `web` 이 대상입니다)',
     '로그와 Deployment 의 환경 변수 값을 비교해 보세요. Deployment 의 환경 변수를 바꾸는 하위 명령이 있고, 바꾸면 Pod 가 새로 만들어집니다.',
     "kubectl logs deploy/client -n $NS --tail=2\nkubectl get deploy client -n $NS -o jsonpath='{.spec.template.spec.containers[0].env}'; echo\nkubectl set env deployment/client -n $NS TARGET=web\nkubectl rollout status deployment/client -n $NS --timeout=120s\nsleep 8\nkubectl logs deploy/client -n $NS --tail=2\n\n# 다른 네임스페이스의 Service 라면 web.다른네임스페이스 처럼 네임스페이스까지 적어야 한다",
     S3, [chk('대상 이름이 맞다', 'kubectl get deployment client -n $NS -o jsonpath=\'{.spec.template.spec.containers[0].env[?(@.name=="TARGET")].value}\' | grep -Eq "^web([.:]|$)"'),
          chk('새 Pod 가 준비됐다', READY_DEP('client')),
          chk('로그에 조회 성공이 나온다', 'for i in $(seq 1 40); do kubectl logs -l app=client -n $NS --tail=1 2>/dev/null | grep -qx ok && exit 0; sleep 1; done; exit 1')])

b.nt('Ingress 의 백엔드 포트', '`$NS` 의 Ingress `web-ing` 이 Service `web` 으로 요청을 넘기는데, 사용자에게는 오류가 납니다. Ingress 가 가리키는 **Service 포트**가 Service 에 실제로 있는 포트와 다릅니다. Service 는 그대로 두고 **Ingress 의 백엔드 포트만** Service 의 포트로 고치세요.',
     'Service 의 포트 목록과 Ingress 의 backend 설정을 나란히 보세요. 실행 중에 Ingress 를 고치는 방법은 여러 가지(편집, 패치, 다시 적용)가 있습니다.',
     "kubectl get svc web -n $NS -o jsonpath='{.spec.ports[0].port}'; echo\nkubectl get ingress web-ing -n $NS -o jsonpath='{.spec.rules[0].http.paths[0].backend.service.port.number}'; echo\nkubectl patch ingress web-ing -n $NS --type=json -p='[{\"op\":\"replace\",\"path\":\"/spec/rules/0/http/paths/0/backend/service/port/number\",\"value\":80}]'\nkubectl describe ingress web-ing -n $NS | grep -A2 Rules\n\n# Ingress 의 port 는 컨테이너 포트가 아니라 Service 의 port 다. 컨트롤러는 그 Service 포트의 엔드포인트로 요청을 넘긴다",
     S4, [chk('백엔드 포트가 Service 포트와 같다', '[ "$(kubectl get ingress web-ing -n $NS -o jsonpath=\'{.spec.rules[0].http.paths[0].backend.service.port.number}\')" = "$(kubectl get svc web -n $NS -o jsonpath=\'{.spec.ports[0].port}\')" ]'),
          chk('백엔드 Service 와 호스트는 그대로다', '[ "$(kubectl get ingress web-ing -n $NS -o jsonpath=\'{.spec.rules[0].http.paths[0].backend.service.name} {.spec.rules[0].host}\')" = "web shop.example.com" ]'),
          chk('Service 는 바꾸지 않았다', '[ "$(kubectl get svc web -n $NS -o jsonpath=\'{.spec.ports[0].port}\')" = 80 ]')])

b.nt('하위 경로가 404 일 때', '`$NS` 의 Ingress `api-ing` 은 `/api` 로 들어온 요청을 `web` 으로 넘깁니다. 그런데 `/api` 는 되고 `/api/v1/items` 같은 하위 경로는 404 입니다. 경로 규칙의 **일치 방식**을 고쳐 `/api` 아래의 하위 경로(`/api/v1/items` 등)도 넘어가게 하세요. (컨트롤러마다 해석이 다른 방식이 아니라 표준 방식으로 정합니다) (경로 `/api` 와 백엔드는 그대로)',
     '경로 규칙에는 정확히 같을 때만 맞는 방식과 앞부분이 같으면 맞는 방식이 있습니다.',
     "kubectl get ingress api-ing -n $NS -o jsonpath='{.spec.rules[0].http.paths[0].pathType}'; echo\nkubectl patch ingress api-ing -n $NS --type=json -p='[{\"op\":\"replace\",\"path\":\"/spec/rules/0/http/paths/0/pathType\",\"value\":\"Prefix\"}]'\n\n# Prefix 는 / 로 나뉜 경로 단위로 비교한다. /api 는 /api/v1 과 맞지만 /apix 와는 맞지 않는다",
     S5, [chk('일치 방식이 바뀌었다', '[ "$(kubectl get ingress api-ing -n $NS -o jsonpath=\'{.spec.rules[0].http.paths[0].pathType}\')" = Prefix ]'),
          chk('경로와 백엔드는 그대로다', '[ "$(kubectl get ingress api-ing -n $NS -o jsonpath=\'{.spec.rules[0].http.paths[0].path} {.spec.rules[0].http.paths[0].backend.service.name}\')" = "/api web" ]')])

b.nt('503 과 404 가리기', '다른 클러스터(ingress-nginx 사용)에서 받은 기록입니다. `/tmp/curl.log` 는 호스트별 응답 코드, `/tmp/ingress.log` 는 Ingress 목록, `/tmp/endpoints.log` 는 Service 의 엔드포인트입니다. **Ingress 규칙은 있지만 뒤의 Pod 가 하나도 준비되지 않아 실패한 호스트**를 `/tmp/no_pods.txt` 에, **맞는 Ingress 규칙이 아예 없는 호스트**를 `/tmp/no_rule.txt` 에 저장하세요. (호스트 이름만)',
     '세 파일을 이어 보세요. 응답 코드와 Ingress 목록에 있는지, 엔드포인트가 있는지를 함께 따집니다.',
     "cat /tmp/curl.log /tmp/ingress.log /tmp/endpoints.log\necho admin.example.com > /tmp/no_pods.txt\necho blog.example.com > /tmp/no_rule.txt\n\n# ingress-nginx 는 규칙은 맞는데 엔드포인트가 없으면 503, 맞는 규칙이 없으면 기본 백엔드의 404 를 돌려준다",
     S6, [chk('Pod 가 없는 호스트가 맞다', '[ "$(tr -d "[:space:]" < /tmp/no_pods.txt)" = admin.example.com ]'),
          chk('규칙이 없는 호스트가 맞다', '[ "$(tr -d "[:space:]" < /tmp/no_rule.txt)" = blog.example.com ]')])

b.nt('CoreDNS 가 죽었을 때', '어느 클러스터에서 모든 Pod 의 이름 조회가 실패합니다. `/tmp/coredns.log` 는 CoreDNS Pod 상태와 직전 로그입니다. CoreDNS 를 멈추게 한 **플러그인 이름**을 `/tmp/plugin.txt` 에 저장하세요. (`plugin/` 뒤의 이름만)',
     '치명적 오류(FATAL) 줄을 찾으세요.',
     "grep FATAL /tmp/coredns.log\nsed -n 's/.*\\[FATAL\\] plugin\\/\\([a-z]*\\):.*/\\1/p' /tmp/coredns.log > /tmp/plugin.txt\ncat /tmp/plugin.txt\n\n# loop 는 CoreDNS 가 위로 넘긴 질의가 자기에게 되돌아온다는 뜻이다. 노드의 /etc/resolv.conf 가 127.0.0.53 같은 로컬 주소를 가리킬 때 흔하다. 실제 상위 DNS 를 가리키게 고친다",
     S7, [chk('저장한 이름이 맞다', '[ "$(tr -d "[:space:]" < /tmp/plugin.txt)" = loop ]')])

b.choice('다른 네임스페이스의 Service', '네임스페이스 `shop` 의 Pod 가 네임스페이스 `db` 의 Service `mysql` 에 접속하려 합니다. 접속 주소로 쓸 이름으로 알맞은 것은?', '짧은 이름은 Pod 자신의 네임스페이스를 기준으로 풀립니다.',
         ['mysql.db', 'mysql', 'db.mysql', 'mysql.shop'], 0,
         '짧은 이름 `mysql` 은 Pod 의 네임스페이스(`shop`)에서 찾으므로 실패합니다. `mysql.db`(또는 `mysql.db.svc.cluster.local`)처럼 서비스 이름 뒤에 네임스페이스를 붙입니다.')

b.choice('IP 로는 되는데 이름으로는 안 될 때', 'Pod 안에서 Service 의 ClusterIP 로는 접속되는데, 같은 Service 를 이름으로 부르면 모두 실패합니다. 가장 먼저 의심할 곳은?', '이름을 IP 로 바꿔 주는 구성 요소를 생각해 보세요.',
         ['클러스터 DNS(CoreDNS) Pod 의 상태', 'Service 뒤 Pod 의 readinessProbe', 'Ingress 의 경로 규칙과 일치 방식', 'Deployment 의 replicas 수'], 0,
         'IP 로 되면 Service·엔드포인트·Pod 는 정상입니다. 이름만 안 되면 DNS 문제이므로 kube-system 의 CoreDNS Pod 상태와 로그부터 봅니다.')

b.choice('ingress-nginx 의 503', 'ingress-nginx 를 거쳐 접속하면 503 이 나옵니다(앱에 직접 접속한 적은 없음). 가장 먼저 확인할 것은?', '응답 코드가 요청 경로의 어느 단계에서 나오는지 생각해 보세요.',
         ['백엔드 Service 에 준비된 엔드포인트가 있는지', 'Ingress 에 해당 호스트 규칙이 있는지', '클라이언트 PC 의 DNS 캐시가 오래됐는지', 'Ingress 컨트롤러의 이미지 버전이 최신인지'], 0,
         'ingress-nginx 는 규칙에 맞는 Service 의 엔드포인트가 없으면 503 을 돌려줍니다. `kubectl get endpoints`(또는 endpointslices)로 준비된 Pod 가 있는지, 셀렉터가 맞는지 봅니다. 규칙이 없으면 404 입니다.')

b.fill('한 번만 쓰고 지우는 Pod', '조회용 임시 Pod 를 띄워 명령을 **성공하든 실패하든 한 번만** 실행하고, 끝나면 다시 시작하지 않고 지워지게 하려 합니다. 빈칸을 채우세요.', '컨테이너가 끝났을 때 다시 시작할지를 정하는 옵션의 값입니다.',
       'kubectl run dns --image=busybox --restart={0} --rm -i -- nslookup web.default.svc.cluster.local', ['Never', 'Always', 'OnFailure', 'Once'], [0],
       '`--restart=Never` 는 Pod 하나만 만들고 끝나도 다시 시작하지 않습니다. `--rm -i` 와 함께 쓰면 출력을 받은 뒤 Pod 가 지워집니다. `Always` 는 계속 다시 시작하고, `OnFailure` 는 실패하면 다시 시작해 조회가 실패할 때 계속 반복되고, `Once` 는 없는 값입니다.')

b.order('Ingress 로 접속이 안 될 때', '사용자가 `shop.example.com` 접속이 안 된다고 합니다. **뒤쪽(Pod)부터 앞쪽(Ingress)으로** 하나씩 확인하는 순서로 놓으세요.', '요청은 Ingress → Service → 엔드포인트 → Pod 로 지나갑니다. 그 길을 반대로 거슬러 올라가 보세요.',
        ['Ingress 규칙의 호스트·경로·백엔드 포트를 본다', 'Pod 가 Ready 인지 본다', 'Service 의 포트가 Pod 의 포트와 맞는지 본다', 'Service 의 엔드포인트에 Pod 가 잡혔는지 본다'], [1, 3, 2, 0],
        'Pod 가 Ready 인지 → 엔드포인트에 잡혔는지 → Service 포트가 맞는지 → Ingress 규칙이 맞는지 순서로 거슬러 올라가면 어느 구간에서 끊겼는지 빨리 찾습니다. Ingress 컨트롤러는 DNS 를 거치지 않고 엔드포인트로 바로 넘깁니다.')

if __name__ == '__main__':
    preview(b)
