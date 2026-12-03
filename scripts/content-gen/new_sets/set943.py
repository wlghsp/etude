import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 943: k8s 단원 61 실습. 배포 전략 퀴즈 157·296(롤링·Recreate) 과 설정 주입 실습 236 뒤에 둔다.
# 근거: docs/research/k8s_books_2026-12-03.md 후보 4 (KP 3장 Declarative Deployment 의 블루-그린·카나리, KBP 6장 롤아웃 관점 참고, 문장은 새로 씀).
#   사용자(2026-12-03) "깊지만 실습이 없다면 실습을 추가". 블루-그린 전환은 지금 실습이 없고, 카나리는 702:7(selector 에서 version 을 빼 두 버전 묶기)뿐이다.
# 비교한 세트: 702:7(카나리를 selector 로 묶기), 345·230(롤링 업데이트), 783(무중단 롤아웃), 227(Service 셀렉터 진단).
# 새 각도: 두 벌을 띄워 두고 Service selector 하나로 한 번에 넘기기(블루-그린), 같은 라벨을 공유한 카나리의 몫을 복제본 수로 정하기,
#   카나리가 괜찮으면 본 배포를 새 버전으로 올리고 카나리를 내리기(승격). 응답은 클러스터 안 client Pod 에서 wget 으로 실제로 확인한다.
# 2번 채점은 40번 불러 v2 가 한 번도 안 나올 확률이 0.8^40(약 0.01%)이다. 쿼터: Pod 최대 7개(롤링 중 하나 더)(blue 2·green 2·client 1, 또는 stable 4·canary 1·client 1), 각 limits cpu 50m.
# 이미지는 quest-images.txt 의 busybox:1.36 만 쓴다(httpd 로 응답). 모든 Pod 는 terminationGracePeriodSeconds 1, CPU 요청 5m.

N = '-n "$NS"'
CLEAN = ("rm -f /tmp/*.txt; "
         "kubectl delete deploy,svc,pod --all " + N + " --ignore-not-found --grace-period=1 --wait=true --timeout=90s >/dev/null 2>&1")
RES = 'resources: {requests: {cpu: 5m, memory: 8Mi}, limits: {cpu: 50m, memory: 32Mi}}'

def web(name, labels, replicas, version):
    """busybox httpd Deployment. 응답 본문은 VERSION 환경 변수 값."""
    return f"""cat <<'EOF' | kubectl apply {N} -f - >/dev/null
apiVersion: apps/v1
kind: Deployment
metadata: {{name: {name}}}
spec:
  replicas: {replicas}
  selector: {{matchLabels: {{{labels}}}}}
  template:
    metadata: {{labels: {{{labels}}}}}
    spec:
      terminationGracePeriodSeconds: 1
      containers:
      - name: web
        image: busybox:1.36
        {RES}
        env: [{{name: VERSION, value: {version}}}]
        command: [sh, -c, 'mkdir -p /www; echo $VERSION > /www/index.html; exec httpd -f -p 8080 -h /www']
        readinessProbe: {{httpGet: {{path: /, port: 8080}}, periodSeconds: 2}}
EOF"""

def svc(name, selector):
    return f"""cat <<'EOF' | kubectl apply {N} -f - >/dev/null
apiVersion: v1
kind: Service
metadata: {{name: {name}}}
spec:
  selector: {{{selector}}}
  ports: [{{port: 80, targetPort: 8080}}]
EOF"""

CLIENT = f"""cat <<'EOF' | kubectl apply {N} -f - >/dev/null
apiVersion: v1
kind: Pod
metadata: {{name: client}}
spec:
  terminationGracePeriodSeconds: 1
  containers:
  - name: main
    image: busybox:1.36
    {RES}
    command: [sleep, '7200']
EOF"""

def ready(*deploys):
    return "\n".join(f"kubectl rollout status deploy/{d} {N} --timeout=120s >/dev/null 2>&1" for d in deploys) + \
        f"\nkubectl wait --for=condition=Ready pod/client {N} --timeout=90s >/dev/null 2>&1"

# client Pod 에서 Service 를 n 번 불러 응답을 한 줄씩 모은다
def ask(svcname, n):
    return f"kubectl exec client {N} -- sh -c 'for i in $(seq {n}); do wget -qO- -T 2 http://{svcname} 2>/dev/null; done'"

# 1: 블루-그린. Service 는 blue 를 가리킨다
BG = (CLEAN + "\n" + web('shop-blue', 'app: shop, version: blue', 2, 'blue') + "\n" + web('shop-green', 'app: shop, version: green', 2, 'green')
      + "\n" + svc('shop', 'app: shop, version: blue') + "\n" + CLIENT + "\n" + ready('shop-blue', 'shop-green'))

# 2·3: 카나리. stable 과 canary 가 app=api 를 함께 갖고 Service 는 app=api 만 본다. canary 는 0 개로 시작
CAN = (CLEAN + "\n" + web('api-stable', 'app: api, track: stable', 4, 'v1') + "\n" + web('api-canary', 'app: api, track: canary', 0, 'v2')
       + "\n" + svc('api', 'app: api') + "\n" + CLIENT + "\n" + ready('api-stable'))
CAN_ON = CAN + f"\nkubectl scale deploy/api-canary {N} --replicas=1 >/dev/null\n" + ready('api-canary')

REP = lambda d: "kubectl get deploy " + d + " " + N + " -o jsonpath='{.spec.replicas}' 2>/dev/null"
READYREP = lambda d: "kubectl get deploy " + d + " " + N + " -o jsonpath='{.status.readyReplicas}' 2>/dev/null"

b = SetBuilder(943, '배포 전략 실습: 블루-그린 전환, 카나리 몫 정하기, 카나리 승격',
               '롤링 업데이트 말고도 새 버전을 내보내는 방법이 있습니다. 두 벌을 띄워 놓고 Service 가 가리키는 쪽을 한 번에 바꾸는 **블루-그린**, 새 버전 Pod 몇 개에만 요청 일부를 보내 보는 **카나리**를 직접 해 봅니다. 응답은 클러스터 안의 `client` Pod 에서 실제로 불러 확인해요.',
               'k8s', 'k8s', 61, 0, '🚦',
               [{"title": "Deployment", "url": "https://kubernetes.io/docs/concepts/workloads/controllers/deployment/"},
                {"title": "Service", "url": "https://kubernetes.io/docs/concepts/services-networking/service/"},
                {"title": "라벨과 셀렉터", "url": "https://kubernetes.io/docs/concepts/overview/working-with-objects/labels/"}], 943)
b.use_case = '새 버전을 한 번에 넘기고 문제가 생기면 바로 되돌리거나, 일부 사용자에게만 먼저 내보내 볼 때 써요.'

# 1
b.nt('블루-그린으로 한 번에 넘기기',
     'Service `shop` 이 `green` 버전 Pod 만 가리키게 바꾸세요. 지금은 `blue`(옛 버전)만 가리킵니다. 두 Deployment `shop-blue`·`shop-green` 은 이미 모두 떠 있으니 건드리지 않습니다.\n\n바꾼 뒤 `kubectl exec client -- wget -qO- http://shop` 으로 불러 `green` 이 나오는지 확인하세요.',
     'Service 의 `spec.selector` 에서 `version` 값만 바꾸면 됩니다. `kubectl patch service shop -p \'{"spec":{"selector":{"version":"green"}}}\'` 처럼 쓰거나 `kubectl edit` 로 고치세요.',
     "kubectl patch service shop -p '{\"spec\":{\"selector\":{\"version\":\"green\"}}}'\n"
     "kubectl exec client -- wget -qO- http://shop\n\n"
     "# 새 버전이 미리 다 떠 있으니 전환은 selector 한 줄로 순식간에 끝난다. 문제가 생기면 같은 명령에 blue 를 주면 바로 되돌아간다. 대신 잠시 두 벌의 자원을 쓴다",
     BG,
     [chk('Service 가 green 을 고른다', '[ "$(kubectl get svc shop ' + N + ' -o jsonpath=\'{.spec.selector.version}\' 2>/dev/null)" = green ]'),
      chk('불러 보면 모두 green 이 온다', 'sleep 2; r=$(' + ask('shop', 4) + ' | sort -u); [ "$r" = green ]'),
      chk('두 버전이 모두 그대로 떠 있다', '[ "$(' + READYREP('shop-blue') + ')" = 2 ] && [ "$(' + READYREP('shop-green') + ')" = 2 ]')])

# 2
b.nt('카나리에 요청 몫 나눠 주기',
     '새 버전 `api-canary` 가 요청의 **약 20%** 를 받게 복제본 수를 정하세요. `api-stable`(v1, 4개)과 `api-canary`(v2, 지금 0개)는 같은 라벨 `app=api` 를 갖고 있어서, Service `api` 는 두 쪽 Pod 에 요청을 고르게 나눕니다. stable 은 4개 그대로 둡니다.',
     'Service 는 Pod 마다 고르게 나누므로 몫은 Pod 수의 비율입니다. stable 4개에 canary 몇 개를 더하면 5개 중 1개가 될까요? `kubectl scale deploy/api-canary --replicas=…` 를 쓰고 `rollout status` 로 기다리세요.',
     "kubectl scale deploy/api-canary --replicas=1\n"
     "kubectl rollout status deploy/api-canary\n"
     "sleep 3   # 새 Pod 가 Service 대상에 반영될 때까지 잠깐\n"
     "kubectl exec client -- sh -c 'for i in $(seq 40); do wget -qO- http://api; done' | sort | uniq -c\n\n"
     "# 4:1 이라 v2 는 대략 다섯 번에 한 번 나온다(정확히 20% 는 아니다). 더 잘게 나누려면 Pod 수를 늘리거나 Ingress·서비스 메시의 가중치 기능을 쓴다",
     CAN,
     [chk('canary 복제본 수를 정했다', '[ "$(' + REP('api-canary') + ')" = 1 ] && [ "$(' + READYREP('api-canary') + ')" = 1 ]'),
      chk('stable 은 4개 그대로다', '[ "$(' + REP('api-stable') + ')" = 4 ]'),
      chk('Service 뒤에 v2 가 섞여 있다', 'sleep 2; r=$(' + ask('api', 40) + ' | sort -u | tr "\\n" " " | xargs); [ "$r" = "v1 v2" ]')])

# 3
b.nt('카나리를 본 배포로 올리기',
     '카나리 `v2` 에 문제가 없었으니 승격하세요. `api-stable` 이 `v2` 로 돌게 하고(Pod 4개 유지), 할 일을 마친 `api-canary` 는 0개로 내립니다. 끝나면 Service `api` 를 불렀을 때 `v2` 만 나와야 합니다.',
     '버전은 컨테이너의 환경 변수 `VERSION` 이 정합니다. `kubectl set env deploy/api-stable VERSION=v2` 로 롤링 업데이트하고 `rollout status` 로 기다린 뒤 canary 를 `scale` 로 0 으로 내리세요.',
     "kubectl set env deploy/api-stable VERSION=v2\n"
     "kubectl rollout status deploy/api-stable\n"
     "kubectl scale deploy/api-canary --replicas=0\n\n"
     "# 실제로는 이미지 태그를 올린다(kubectl set image). canary 부터 내리면 롤링이 끝나기 전 v2 를 받던 몫이 잠깐 사라지고, stable 을 먼저 올리면 canary 의 v2 가 계속 받쳐 줘 v2 가 끊기지 않는다",
     CAN_ON,
     [chk('stable 이 v2 로 돈다', '[ "$(kubectl get deploy api-stable ' + N + ' -o jsonpath=\'{.spec.template.spec.containers[0].env[?(@.name=="VERSION")].value}\' 2>/dev/null)" = v2 ] && [ "$(' + READYREP('api-stable') + ')" = 4 ]'),
      chk('canary 를 내렸다', '[ "$(' + REP('api-canary') + ')" = 0 ]'),
      chk('불러 보면 모두 v2 가 온다', 'sleep 2; r=$(' + ask('api', 8) + ' | sort -u); [ "$r" = v2 ]')])

b.choice('블루-그린의 값',
         '롤링 업데이트 대신 블루-그린을 고를 때 **치르는 값**으로 알맞은 것은?',
         '1번에서 전환하기 전에 무엇이 떠 있었는지 떠올려 보세요.',
         ['전환하는 동안 두 버전을 모두 띄우느라 자원이 두 배로 든다', '전환할 때 모든 요청이 잠깐 끊긴다', '되돌리려면 옛 버전을 처음부터 다시 배포해야 한다', 'Service 를 지우고 다시 만들어야 해서 주소가 바뀐다'], 0,
         '블루-그린은 새 벌을 미리 다 띄워 두고 selector 만 바꾸므로 전환이 빠르고 끊김이 거의 없으며, 옛 벌이 남아 있어 되돌리기도 selector 한 줄입니다. 대신 그동안 같은 크기의 두 벌을 유지해야 합니다. Service 는 그대로라 주소도 바뀌지 않습니다.')

b.fill('카나리 몫 계산', 'stable 이 Pod 9개입니다. 같은 Service 뒤의 canary 가 요청의 약 10% 를 받게 하려면 canary 를 몇 개로 둘까요?', '전체 중 canary 의 비율은 canary ÷ (stable + canary) 입니다.',
       "kubectl scale deploy/api-canary --replicas={0}", ['1', '2', '9', '10'], [0],
       '1 ÷ (9 + 1) = 10% 입니다. 2개면 2/11 ≈ 18%, 9개면 50% 가 됩니다. Pod 수로 나누므로 비율을 잘게 정하려면 stable 쪽 Pod 도 많아야 합니다.')

if __name__ == '__main__':
    preview(b)
