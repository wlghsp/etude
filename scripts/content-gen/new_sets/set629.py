import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 629: 볼륨 때문에 Pod 가 안 뜰 때 상황집. 근거: docs/research/content_gap_2026-11-19/gap_k8s.md 필수(스토리지 상황집: PVC Pending·마운트 실패)
# PVC Pending·접근 모드·StorageClass 는 512 가 다루므로, 여기서는 마운트 단계의 실패(FailedMount, 읽기 전용, subPath, Multi-Attach)를 다룬다.
# 학습자는 자기 네임스페이스($NS)에서만 일한다. Multi-Attach 는 노드 두 개와 RWO 블록 볼륨이 필요해 이벤트 샘플을 읽는다.

CLEAN = ("rm -rf /tmp/*.txt /tmp/*.log /tmp/*.yaml; "
         "kubectl delete deployment web -n $NS --ignore-not-found --wait=true --timeout=90s >/dev/null 2>&1; "
         "kubectl delete pod web api writer -n $NS --ignore-not-found --grace-period=1 --wait=true --timeout=90s >/dev/null 2>&1; "
         "kubectl delete configmap app-config site -n $NS --ignore-not-found >/dev/null 2>&1; "
         "kubectl delete secret db-cred -n $NS --ignore-not-found >/dev/null 2>&1")

WEB_POD = """kubectl apply -n $NS -f - <<EOF
apiVersion: v1
kind: Pod
metadata:
  name: web
spec:
  containers:
  - name: nginx
    image: nginx
    volumeMounts:
    - name: cfg
      mountPath: /etc/app
  volumes:
  - name: cfg
    configMap:
      name: app-config
EOF"""

API_POD = """kubectl create secret generic db-cred -n $NS --from-literal=user=app >/dev/null
kubectl apply -n $NS -f - <<EOF
apiVersion: v1
kind: Pod
metadata:
  name: api
spec:
  containers:
  - name: api
    image: busybox
    command: ["sh", "-c", "sleep 3600"]
    volumeMounts:
    - name: cred
      mountPath: /etc/cred
      readOnly: true
  volumes:
  - name: cred
    secret:
      secretName: db-cred
      items:
      - key: password
        path: password
EOF"""

WRITER = """cat > /tmp/writer.yaml <<'EOF'
apiVersion: v1
kind: Pod
metadata:
  name: writer
spec:
  containers:
  - name: writer
    image: busybox
    command: ["sh", "-c", "echo ok > /data/out.txt && sleep 3600"]
    volumeMounts:
    - name: data
      mountPath: /data
      readOnly: true
  volumes:
  - name: data
    emptyDir: {}
EOF
kubectl apply -n $NS -f /tmp/writer.yaml"""

SITE = """kubectl create configmap site -n $NS --from-literal=index.html=v1 >/dev/null
kubectl apply -n $NS -f - <<EOF
apiVersion: apps/v1
kind: Deployment
metadata:
  name: web
spec:
  replicas: 1
  selector:
    matchLabels: {app: web}
  template:
    metadata:
      labels: {app: web}
    spec:
      containers:
      - name: nginx
        image: nginx
        volumeMounts:
        - name: site
          mountPath: /usr/share/nginx/html/index.html
          subPath: index.html
      volumes:
      - name: site
        configMap:
          name: site
EOF
kubectl rollout status deployment/web -n $NS --timeout=120s >/dev/null
kubectl create configmap site -n $NS --from-literal=index.html=v2 --dry-run=client -o yaml | kubectl apply -n $NS -f - >/dev/null"""

MULTI = """cat > /tmp/describe.log <<'EOF'
Name:             web-7c9d8f6b5-x2k4p
Namespace:        shop
Node:             node-b/192.0.2.12
Status:           Pending
Containers:
  web:
    State:          Waiting
      Reason:       ContainerCreating
Volumes:
  data:
    Type:       PersistentVolumeClaim (a reference to a PersistentVolumeClaim in the same namespace)
    ClaimName:  web-data
    ReadOnly:   false
Events:
  Type     Reason              Age   From                     Message
  ----     ------              ----  ----                     -------
  Normal   Scheduled           3m    default-scheduler        Successfully assigned shop/web-7c9d8f6b5-x2k4p to node-b
  Warning  FailedAttachVolume  3m    attachdetach-controller  Multi-Attach error for volume "pvc-3f2a1b7c-9d4e-4f6a-8b1c-2d3e4f5a6b7c" Volume is already used by pod(s) web-5b8c7d9e4-q8r2t
  Warning  FailedMount         1m    kubelet                  Unable to attach or mount volumes: unmounted volumes=[data], unattached volumes=[data]: timed out waiting for the condition
EOF
true"""

# 이벤트가 생길 때까지 최대 60초 기다린다
def WAIT_EVENT(pod, reason):
    return (f"for i in $(seq 1 60); do kubectl get events -n $NS --field-selector involvedObject.name={pod},reason={reason} -o name 2>/dev/null | grep -q . && break; sleep 1; done")

WAIT_CRASH = "for i in $(seq 1 60); do kubectl logs writer -n $NS 2>/dev/null | grep -q 'Read-only' && break; sleep 1; done"

READY = lambda pod: f'[ "$(kubectl get pod {pod} -n $NS -o jsonpath=\'{{.status.conditions[?(@.type=="Ready")].status}}\' 2>/dev/null)" = True ]'

S1 = CLEAN + "\n" + WEB_POD + "\n" + WAIT_EVENT('web', 'FailedMount')
S3 = CLEAN + "\n" + API_POD + "\n" + WAIT_EVENT('api', 'FailedMount')
S4 = CLEAN + "\n" + WRITER + "\n" + WAIT_CRASH
S5 = CLEAN + "\n" + SITE
S6 = CLEAN + "\n" + MULTI

b = SetBuilder(629, '볼륨 때문에 Pod 가 안 뜰 때 상황집: ContainerCreating 멈춤, 없는 ConfigMap·Secret 키, 읽기 전용 마운트, subPath 미갱신, Multi-Attach',
               'Pod 가 `ContainerCreating` 에서 멈추거나 앱이 파일을 못 쓰는 문제는 대부분 볼륨을 붙이는(마운트) 단계에서 생깁니다. 이벤트에서 이유를 찾고, 없는 ConfigMap 과 Secret 키를 채워 Pod 를 살리고, 읽기 전용으로 붙은 볼륨을 고치고, subPath 로 붙인 파일이 ConfigMap 을 바꿔도 그대로인 이유를 겪고, 노드가 바뀌며 생기는 Multi-Attach 오류를 읽습니다. 모든 작업은 `$NS` 네임스페이스에서 합니다.',
               'k8s', 'k8s', 9, 994, '🧷',
               [{"title": "Kubernetes 볼륨", "url": "https://kubernetes.io/docs/concepts/storage/volumes/"}, {"title": "Pod 디버깅", "url": "https://kubernetes.io/docs/tasks/debug/debug-application/debug-pods/"}, {"title": "ConfigMap 을 볼륨으로 쓰기", "url": "https://kubernetes.io/docs/concepts/configuration/configmap/"}], 2)

b.nt('ContainerCreating 에서 멈춘 이유', '`$NS` 의 Pod `web` 이 몇 분째 `ContainerCreating` 입니다. 컨테이너가 시작되기 전 단계에서 막힌 것이므로 로그는 아직 없습니다. Pod 의 **이벤트**에서 경고(Warning)의 **Reason** 값을 찾아 `/tmp/reason.txt` 에 저장하세요. (값만)',
     '컨테이너가 시작되기 전의 문제는 Pod 를 자세히 보는 명령의 맨 아래 Events 에 남습니다.',
     "kubectl get pod web -n $NS\nkubectl describe pod web -n $NS | tail -5\nkubectl get events -n $NS --field-selector involvedObject.name=web,type=Warning -o jsonpath='{.items[0].reason}' > /tmp/reason.txt\ncat /tmp/reason.txt\n\n# 메시지에 configmap \"app-config\" not found 가 보인다. 마운트할 볼륨의 원본이 없어 컨테이너를 만들지 못한 것이다",
     S1, [chk('저장한 값이 맞다', '[ "$(tr -d "[:space:]" < /tmp/reason.txt)" = FailedMount ]')])

b.nt('없는 ConfigMap 만들어 살리기', '앞 문제의 Pod `web` 은 볼륨의 원본인 ConfigMap 이 없어 멈춰 있습니다. Pod 는 그대로 두고, 이벤트 메시지에 나온 이름으로 ConfigMap 을 만들어 Pod 를 살리세요. ConfigMap 에는 키 `app.conf`, 값 `port=8080` 을 넣습니다. Pod 가 Ready 가 되면 `/etc/app/app.conf` 에 그 내용이 보여야 합니다.',
     '이름은 이벤트 메시지에 있습니다. kubelet 은 마운트를 계속 다시 시도하므로 원본이 생기면 Pod 를 다시 만들지 않아도 됩니다.',
     "kubectl create configmap app-config -n $NS --from-literal=app.conf=port=8080\nkubectl wait --for=condition=ready pod/web -n $NS --timeout=180s\nkubectl exec web -n $NS -- cat /etc/app/app.conf\n\n# 다시 시도하는 간격이 점점 길어지므로 1~2분 걸릴 수 있다. 급하면 Pod 를 지우고 다시 만든다",
     S1, [chk('Pod 가 Ready 다', READY('web')),
          chk('설정 파일 내용이 맞다', '[ "$(kubectl exec web -n $NS -- cat /etc/app/app.conf 2>/dev/null)" = port=8080 ]')])

b.nt('Secret 에 없는 키', '`$NS` 의 Pod `api` 가 `ContainerCreating` 에서 멈췄습니다. Secret `db-cred` 의 키 일부만 파일로 붙이도록(`items`) 설정했는데, 그 키가 Secret 에 없습니다. Pod 는 그대로 두고 **Secret 에 빠진 키를 값 `s3cret` 으로 추가**해 Pod 를 살리세요. (기존 키 `user` 는 그대로 둡니다)',
     '이벤트 메시지에 찾지 못한 키 이름이 나옵니다. Secret 을 기존 키와 새 키를 모두 담아 다시 적용하거나, 데이터에 키를 하나 더하는 방법이 있습니다.',
     "kubectl describe pod api -n $NS | tail -3\nkubectl create secret generic db-cred -n $NS --from-literal=user=app --from-literal=password=s3cret --dry-run=client -o yaml | kubectl apply -n $NS -f -\nkubectl wait --for=condition=ready pod/api -n $NS --timeout=180s\nkubectl exec api -n $NS -- cat /etc/cred/password\n\n# items 에 적은 키가 원본에 없으면 마운트가 실패한다. secret 에 optional: true 를 주면 키가 없어도 마운트는 되지만 그 파일은 생기지 않는다",
     S3, [chk('Pod 가 Ready 다', READY('api')),
          chk('붙은 파일 내용이 맞다', '[ "$(kubectl exec api -n $NS -- cat /etc/cred/password 2>/dev/null)" = s3cret ]'),
          chk('기존 키가 그대로다', '[ "$(kubectl get secret db-cred -n $NS -o jsonpath=\'{.data.user}\' | base64 -d)" = app ]')])

b.nt('읽기 전용으로 붙은 볼륨', '`/tmp/writer.yaml` 로 만든 Pod `writer` 가 계속 재시작합니다. 로그를 보면 파일을 쓰다 실패합니다. 원인을 찾아 `/tmp/writer.yaml` 을 고치고 **Pod 를 다시 만들어** `writer` 가 Ready 가 되고 `/data/out.txt` 에 `ok` 가 써지게 하세요. (컨테이너의 명령과 이미지는 바꾸지 않습니다)',
     '로그의 오류 문구를 보고, YAML 에서 그 경로를 붙이는 부분의 옵션을 확인하세요. Pod 의 볼륨 마운트 설정은 실행 중에 바꿀 수 없어 지우고 다시 만들어야 합니다.',
     "kubectl logs writer -n $NS\nsed -i '/readOnly: true/d' /tmp/writer.yaml\nkubectl delete pod writer -n $NS --wait=true\nkubectl apply -n $NS -f /tmp/writer.yaml\nkubectl wait --for=condition=ready pod/writer -n $NS --timeout=120s\nkubectl exec writer -n $NS -- cat /data/out.txt\n\n# 로그의 Read-only file system 은 볼륨이 readOnly 로 붙었거나 원본 자체가 읽기 전용(ConfigMap·Secret)일 때 나온다",
     S4, [chk('Pod 가 Ready 다', READY('writer')),
          chk('파일이 써졌다', '[ "$(kubectl exec writer -n $NS -- cat /data/out.txt 2>/dev/null)" = ok ]'),
          chk('컨테이너 명령이 그대로다', '[ "$(kubectl get pod writer -n $NS -o jsonpath=\'{.spec.containers[0].command[2]}\')" = "echo ok > /data/out.txt && sleep 3600" ]'),
          chk('볼륨 마운트 설정이 맞다', '[ "$(kubectl get pod writer -n $NS -o jsonpath=\'{.spec.containers[0].volumeMounts[?(@.mountPath=="/data")].name}\')" = data ] && [ "$(kubectl get pod writer -n $NS -o jsonpath=\'{.spec.containers[0].volumeMounts[?(@.name=="data")].readOnly}\')" != true ]')])

b.nt('ConfigMap 을 바꿨는데 그대로인 파일', '`$NS` 의 Deployment `web` 은 ConfigMap `site` 의 `index.html` 을 **subPath** 로 nginx 의 첫 화면 파일에 붙입니다. 방금 ConfigMap 의 내용을 `v1` 에서 `v2` 로 바꿨는데, Pod 안의 파일은 몇 분이 지나도 `v1` 입니다. subPath 로 붙인 파일은 자동으로 갱신되지 않기 때문입니다. **Deployment 설정은 바꾸지 말고**, Pod 가 새 내용을 보도록 하세요.',
     'subPath 파일은 Pod 가 새로 만들어질 때 내용을 다시 읽습니다. Deployment 의 Pod 를 새로 띄우는 명령을 찾아보세요.',
     "kubectl exec deploy/web -n $NS -- cat /usr/share/nginx/html/index.html\nkubectl rollout restart deployment/web -n $NS\nkubectl rollout status deployment/web -n $NS --timeout=120s\nkubectl exec deploy/web -n $NS -- cat /usr/share/nginx/html/index.html\n\n# subPath 없이 폴더째 붙이면 kubelet 이 1분 안팎으로 파일을 바꿔 준다(앱이 다시 읽어야 반영). 설정을 바꾸면 재시작하는 습관이 안전하다",
     S5, [chk('Pod 가 새 내용을 본다', '[ "$(kubectl exec deploy/web -n $NS -- cat /usr/share/nginx/html/index.html 2>/dev/null)" = v2 ]'),
          chk('Deployment 의 볼륨 설정이 그대로다', '[ "$(kubectl get deployment web -n $NS -o jsonpath=\'{.spec.template.spec.containers[0].volumeMounts[0].subPath}\')" = index.html ]')])

b.nt('Multi-Attach 오류 읽기', '`/tmp/describe.log` 는 다른 클러스터에서 Deployment 를 업데이트한 뒤 새 Pod 가 `ContainerCreating` 에서 멈췄을 때의 `kubectl describe pod` 출력입니다. 새 Pod 는 노드 `node-b` 에 배정됐는데, 그 볼륨(ReadWriteOnce)을 **아직 붙잡고 있는 Pod 의 이름**을 `/tmp/holder.txt` 에 저장하세요. (이름만)',
     '경고 이벤트 중 볼륨을 붙이지(attach) 못했다는 줄에, 그 볼륨을 이미 쓰는 Pod 가 적혀 있습니다.',
     "grep 'Multi-Attach' /tmp/describe.log\nsed -n 's/.*already used by pod(s) \\([^ ,]*\\).*/\\1/p' /tmp/describe.log > /tmp/holder.txt\ncat /tmp/holder.txt\n\n# 롤링 업데이트에서 옛 Pod(다른 노드)가 아직 볼륨을 붙잡고 있어 새 Pod 가 붙이지 못했다. 옛 Pod 는 새 Pod 가 Ready 가 돼야 내려가므로 서로 기다리며 멈춘다. 같은 RWO PVC 를 쓰는 Deployment 는 전략을 Recreate 로 둔다",
     S6, [chk('저장한 이름이 맞다', '[ "$(tr -d "[:space:]" < /tmp/holder.txt)" = web-5b8c7d9e4-q8r2t ]')])

b.choice('Multi-Attach 를 막는 방법', 'ReadWriteOnce PVC 하나를 쓰는 Deployment(replicas 1)를 업데이트할 때 새 Pod 가 다른 노드에 배정되면 Multi-Attach 오류로 계속 멈춥니다. 가장 알맞은 해결은?', '롤링 업데이트는 옛 Pod 를 지우기 전에 새 Pod 를 먼저 띄웁니다.',
         ['배포 전략을 Recreate 로 바꿔 옛 Pod 를 먼저 끝낸다', 'replicas 를 2로 늘려 두 Pod 가 볼륨을 나눠 쓴다', 'PVC 의 용량을 두 배로 늘려 두 Pod 를 수용한다', '새 Pod 의 이미지를 더 작은 것으로 바꿔 빨리 뜨게 한다'], 0,
         'RWO 볼륨은 한 노드에만 붙습니다. 롤링 업데이트에서 옛 Pod 는 새 Pod 가 Ready 가 돼야 내려가는데, 새 Pod 는 옛 Pod 가 볼륨을 놓아야 뜨므로 서로 기다립니다(replicas 1 이면 maxUnavailable 이 0). Recreate 전략은 옛 Pod 를 먼저 지워 이 겹침을 없앱니다(대신 잠깐 중단). 여러 Pod 가 함께 써야 하면 RWX 를 지원하는 스토리지를 씁니다.')

b.choice('ContainerCreating 과 CrashLoopBackOff', 'Pod 상태가 `ContainerCreating` 에서 멈춘 경우와 `CrashLoopBackOff` 인 경우의 차이로 알맞은 것은?', '컨테이너가 한 번이라도 실행됐는지 생각해 보세요.',
         ['앞은 시작 전 준비(볼륨·이미지)에서, 뒤는 실행 뒤 종료에서 막혔다', '앞은 실행 뒤 종료에서, 뒤는 시작 전 준비(볼륨·이미지)에서 막혔다', '둘 다 이미지를 받지 못했다는 같은 뜻이다', '둘 다 노드가 없어 스케줄되지 못했다는 같은 뜻이다'], 0,
         '`ContainerCreating` 은 컨테이너를 만들기 전 단계(볼륨 마운트, 네트워크)에서 멈춘 것이라 로그가 없고 이벤트를 봅니다. `CrashLoopBackOff` 는 컨테이너가 실행됐다가 계속 끝나는 것이라 `kubectl logs --previous` 로 원인을 봅니다.')

b.choice('subPath 와 갱신', 'ConfigMap 을 볼륨으로 붙인 두 Pod 가 있습니다. A 는 폴더째, B 는 `subPath` 로 파일 하나만 붙였습니다. ConfigMap 을 바꾸면 어떻게 될까요?', 'kubelet 이 파일을 바꿔 줄 수 있는 방식은 하나뿐입니다.',
         ['A 의 파일은 잠시 뒤 바뀌고, B 는 Pod 를 새로 만들어야 바뀐다', 'A 와 B 모두 즉시 바뀌고 앱도 자동으로 다시 읽는다', 'A 와 B 모두 Pod 를 새로 만들기 전까지 절대 바뀌지 않는다', 'B 의 파일은 잠시 뒤 바뀌고, A 는 Pod 를 새로 만들어야 바뀐다'], 0,
         '폴더째 붙인 ConfigMap 은 kubelet 이 주기적으로 갱신해 잠시 뒤 바뀝니다(앱이 다시 읽어야 반영). subPath 로 붙인 파일은 갱신되지 않아 Pod 를 새로 만들어야 합니다. 환경 변수로 넣은 값도 마찬가지로 재시작해야 바뀝니다.')

b.fill('Deployment 의 Pod 다시 띄우기', '설정은 그대로 두고 Deployment `web` 의 Pod 를 롤링 방식으로 새로 띄우려 합니다. 빈칸을 채우세요.', '5번 실습에서 쓴 하위 명령입니다.',
       'kubectl rollout {0} deployment/web', ['restart', 'undo', 'pause', 'history'], [0],
       '`rollout restart` 는 템플릿에 재시작 시각 주석을 넣어 Pod 를 롤링으로 새로 만듭니다. `undo` 는 이전 버전으로 되돌리기, `pause` 는 롤아웃 멈추기, `history` 는 이력 보기입니다.')

b.order('볼륨 때문에 멈춘 Pod 살피기', 'Pod 가 `ContainerCreating` 에서 멈췄습니다. **증상 확인 → 원인 확인 → 원인 대상 확인 → 조치 → 결과 확인** 흐름으로 올바른 순서로 놓으세요.', '각 단계가 앞 단계에서 얻은 정보를 쓰는지 따져 보세요.',
        ['이벤트 메시지에 나온 ConfigMap·Secret·PVC 가 있는지 본다', 'kubectl get pod 로 상태와 재시작 수를 본다', '없는 것을 만들거나 설정을 고친다', 'kubectl describe pod 의 Events 에서 경고를 찾는다', 'Pod 가 Ready 가 됐는지 다시 본다'], [1, 3, 0, 2, 4],
        '상태로 증상을 확인하고, describe 의 이벤트로 이유를 찾고, 메시지에 나온 원본 리소스를 확인한 뒤, 만들거나 고치고, Ready 가 됐는지 확인합니다.')

if __name__ == '__main__':
    preview(b)
